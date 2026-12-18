# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **async 重试与超时引擎**（B30F1 · 内部模块 · 不进 ``__all__``）。

* ``arun_with_retry`` —— 同步 ``run_with_retry`` 的 async 对位（``asyncio.sleep``
  退避 · 加性 jitter 怪癖照抄 · ``on_attempt`` 无条件推进 · ``GraphInterrupt`` /
  ``ParentCommand`` 直通 · 多策略首中即停）；
* ``_arun_with_timeout`` —— 上游 ``_retry.py:422-517`` 对位：进度账本
  （``_last_progress`` monotonic + ``touch``）+ run/idle 双 watchdog +
  ``asyncio.wait(FIRST_COMPLETED)`` + 超时清 writes + cancel + ``NodeTimeoutError``；
* ``_is_user_raised_cancelled`` —— 上游 ``:315-334`` 逐字（``task.cancelling() == 0``
  ⇒ 用户自抛 ⇒ ``NodeCancelledError`` 转换）；
* seam：``_asleep`` / ``_uniform`` 模块级可 monkeypatch（生产语义零变化）。
"""

from __future__ import annotations

import asyncio
import random
import time
from collections.abc import Awaitable, Callable, Sequence
from typing import Any

from freegraph.contracts.errors import (
    GraphInterrupt,
    NodeCancelledError,
    NodeTimeoutError,
    ParentCommand,
)
from freegraph.contracts.types import RetryPolicy, TimeoutPolicy

from ._retry import should_retry_on

__all__: list[str] = []

# ── seam 注入面（调用时解析 · monkeypatch 可替换）──────────────────────
_asleep: Callable[[float], Awaitable[None]] = asyncio.sleep
_uniform: Callable[[float, float], float] = random.uniform


def _is_user_raised_cancelled() -> bool:
    """上游 ``_is_user_raised_cancelled``（``_retry.py:315-334``）逐字对位。"""
    task = asyncio.current_task()
    if task is None:
        return False
    return task.cancelling() == 0


class _ProgressScope:
    """idle 超时进度账本（上游 ``_TimedAttemptScope`` 最小对位）。"""

    __slots__ = ("_last_progress", "_touch_enabled")

    def __init__(self, *, touch_enabled: bool = True) -> None:
        self._last_progress = time.monotonic()
        self._touch_enabled = touch_enabled

    def touch(self) -> None:
        self._last_progress = time.monotonic()

    def remaining(self, idle_timeout: float) -> float:
        return self._last_progress + idle_timeout - time.monotonic()


async def _idle_watchdog(scope: _ProgressScope, idle_timeout: float) -> None:
    while True:
        remaining = scope.remaining(idle_timeout)
        if remaining <= 0:
            raise asyncio.TimeoutError
        await _asleep(remaining)


async def _run_watchdog(run_timeout: float) -> None:
    await _asleep(run_timeout)
    raise asyncio.TimeoutError


async def _attempt_with_timeout(
    fn: Callable[[], Awaitable[Any]],
    timeout: TimeoutPolicy,
    *,
    name: str,
) -> Any:
    """按 ``TimeoutPolicy`` 真计时执行一次尝试（超时 ⇒ 取消 + ``NodeTimeoutError``）。"""
    if timeout.run_timeout is None and timeout.idle_timeout is None:
        return await fn()
    scope = _ProgressScope()
    # 进度信号（auto：stream-writer 调用；heartbeat：manual 由 Runtime.heartbeat 提供）
    from ._execution_info import bind_heartbeat

    started = time.monotonic()
    watchdogs: dict[asyncio.Task[Any], str] = {}

    def _bind_heartbeat() -> Any:
        return bind_heartbeat(scope.touch)

    with _bind_heartbeat():
        # 任务在心跳绑定之后创建 ⇒ 子任务上下文继承 heartbeat（IC-2 裁决 A）
        bg = asyncio.ensure_future(fn())
        if timeout.idle_timeout is not None:
            watchdogs[asyncio.ensure_future(_idle_watchdog(scope, timeout.idle_timeout))] = "idle"
        if timeout.run_timeout is not None:
            watchdogs[asyncio.ensure_future(_run_watchdog(timeout.run_timeout))] = "run"
        try:
            done, pending = await asyncio.wait(
                {bg, *watchdogs}, return_when=asyncio.FIRST_COMPLETED
            )
        except asyncio.CancelledError:
            bg.cancel()
            for w in watchdogs:
                w.cancel()
            await asyncio.gather(bg, *watchdogs, return_exceptions=True)
            raise
    if bg in done:
        for w in watchdogs:
            w.cancel()
        await asyncio.gather(*watchdogs, return_exceptions=True)
        if bg.cancelled():
            # 节点体内自抛 CancelledError（任务体主动 raise）⇒ 按上游转换
            raise NodeCancelledError(name)
        exc = bg.exception()
        if exc is not None:
            raise exc
        return bg.result()
    # 某 watchdog 先完成
    kind = next(v for k, v in watchdogs.items() if k in done)
    # 清理：取消 bg 与其余 watchdog 并等待收尾（无悬挂 task）
    if not bg.done():
        bg.cancel()
    for w in watchdogs:
        w.cancel()
    await asyncio.gather(bg, *watchdogs, return_exceptions=True)
    elapsed = time.monotonic() - started
    raise NodeTimeoutError(
        name,
        elapsed,
        kind=kind,  # type: ignore[arg-type]
        idle_timeout=timeout.idle_timeout,
        run_timeout=timeout.run_timeout,
    )


async def arun_with_retry(
    fn: Callable[[], Awaitable[Any]],
    policies: Sequence[RetryPolicy] | None,
    *,
    name: str,
    on_attempt: Callable[[int, float], None] | None = None,
    timeout: TimeoutPolicy | None = None,
) -> Any:
    """**async 重试引擎** —— 同步 ``run_with_retry`` 的 async 对位。"""
    attempts = 0
    node_first_attempt_time = time.time()
    while True:
        if on_attempt is not None:
            on_attempt(attempts + 1, node_first_attempt_time)
        try:
            if timeout is not None:
                return await _attempt_with_timeout(fn, timeout, name=name)
            return await fn()
        except GraphInterrupt:
            raise
        except ParentCommand:
            raise
        except NodeCancelledError:
            # 用户自抛取消 = 节点失败 · 可进重试判定
            exc: BaseException = NodeCancelledError(name)
        except asyncio.CancelledError as raw_cancel:
            if _is_user_raised_cancelled():
                # 用户节点体自抛 CancelledError（cancelling()==0）⇒ 转换（上游 :315-334）
                exc = NodeCancelledError(name)
                exc.__cause__ = raw_cancel
            else:
                # 框架取消（兄弟失败 / 超时取消 / 外部 cancel）⇒ 原样传播
                raise
        except Exception as raw_exc:  # noqa: BLE001
            exc = raw_exc
        if not policies:
            raise exc
        matching_policy = None
        for policy in policies:
            if should_retry_on(policy, exc):
                matching_policy = policy
                break
        if matching_policy is None:
            raise exc
        attempts += 1
        if attempts >= matching_policy.max_attempts:
            raise exc
        interval = matching_policy.initial_interval
        interval = min(
            matching_policy.max_interval,
            interval * (matching_policy.backoff_factor ** (attempts - 1)),
        )
        sleep_time = (
            interval + _uniform(0, 1) if matching_policy.jitter else interval
        )
        await _asleep(sleep_time)
