# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **重试引擎**（B29F1 · 私有模块 · 不进 ``runtime.__all__``）。

上游对位：``langgraph/pregel/_retry.py`` 的 ``run_with_retry``（:573-682 ·
同步路径）与 ``_should_retry_on``（:841-856）——**语义逐条对位**（research R-2）：

* ``attempts`` **只计失败** · 先 ``+=1`` 再判 ``attempts >= max_attempts``
  （⇒ 总尝试次数含首次 == ``max_attempts`` · 上游 ``:658-662``）；
* 退避间隔 = ``min(max_interval, initial_interval × backoff_factor^(attempts-1))``
  （上游 ``:663-668``）；
* **jitter 怪癖逐字照抄** = ``interval + uniform(0, 1)``（**加性** 0–1 秒 ·
  上游 ``:671-673`` · MUST NOT「修正」为乘性 / full jitter）；
* 多策略按序**首中即停**（上游 ``:648-656``）；
* 不可重试 / 无策略 ⇒ **立即透传不包装**（上游 ``:644-645,654-655``）；
* ``GraphInterrupt`` **直通**（re-raise 不进重试判定 · 上游 ``GraphBubbleUp``
  ``:632-633`` 对位 · 文档 ``fault-tolerance.md:422-426`` 逐字）。

**seam 注入面**（research R-10 · 全仓首个 clock/rng seam）：模块级
:func:`_sleep` / :data:`_uniform`（**调用时解析** ⇒ ``monkeypatch.setattr``
可注入 · 测试不真等 · 生产缺省 = ``time.sleep`` / ``random.uniform``
**零变化**）。

⚠️ **登记项**（行为面差异 · 均非语义偏离）：

* 「清除失败尝试 writes」（上游 ``task.writes.clear()``）= freegraph **自然满足**
  —— 任务结果是纯函数返回值 · ③′/⑤ 提交以 ``error is None`` 为门（B7F1 §5.4
  轮次原子性）⇒ 重试间无任何落地状态可清（可观察等价）；
* 上游 ``exc.add_note("During task with name ...")`` 诊断附注**不加** ——
  freegraph 的异常附注面 = ``attach_failure_notes``（轮中止时 · B12F1 既有）·
  重试路径异常**原对象透传**（I-2 判据 = 身份同一性）；
* 上游 ``CONFIG_KEY_RESUMING`` patch / ``ParentCommand`` / ``asyncio.CancelledError``
  转换 = async / 子图路径专属（B30F1 / B27F1 承接 · sync 现状如实登记）。

**依赖纪律**：只用标准库（``random`` / ``time``）+ L1 契约 ⇒ 零第三方依赖
（MUST NOT 引入 tenacity / 任何第三方重试库 · 宪法原则 II）。
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable, Sequence
from typing import Any

from freegraph.contracts.errors import GraphInterrupt, ParentCommand
from freegraph.contracts.types import RetryPolicy

__all__: list[str] = []

# ── seam 注入面（调用时解析 · monkeypatch 可替换 · 生产语义零变化）──────────
_sleep: Callable[[float], None] = time.sleep
_uniform: Callable[[float, float], float] = random.uniform


def sync_timeout_unsupported(name: str, *, kind: str = "Node") -> ValueError:
    """**超时安全网 / 拒绝文案构造器** —— 上游逐字对位
    （``langgraph/_internal/_timeout.py:7-27`` · B29F1）。

    文案逐字："Node timeouts are only supported for async nodes because sync
    Python execution cannot be safely cancelled in-process. {kind} {name!r} is
    sync."（候选 ④ 裁决 A：sync 拒绝语义照抄 · 消费方 = T027 compile 拒绝 ·
    T046 fan-out 运行期安全网）。
    """
    return ValueError(
        "Node timeouts are only supported for async nodes because sync Python "
        f"execution cannot be safely cancelled in-process. {kind} {name!r} is sync."
    )


def should_retry_on(policy: RetryPolicy, exc: BaseException) -> bool:
    """``retry_on`` 三形态判定 —— 上游 ``_should_retry_on``（``_retry.py:841-856``）
    **同构**（含非法形态 ``TypeError`` 文案逐字）。

    * ``Sequence`` ⇒ ``isinstance(exc, tuple(retry_on))``；
    * ``Exception`` 子类 ⇒ ``isinstance(exc, retry_on)``；
    * callable ⇒ ``retry_on(exc)``；
    * 其余 ⇒ ``TypeError``（文案逐字）。
    """
    retry_on = policy.retry_on
    if isinstance(retry_on, Sequence):
        return isinstance(exc, tuple(retry_on))
    elif isinstance(retry_on, type) and issubclass(retry_on, Exception):
        return isinstance(exc, retry_on)
    elif callable(retry_on):
        return retry_on(exc)  # type: ignore[call-arg]
    else:
        raise TypeError(
            "retry_on must be an Exception class, a list or tuple of Exception "
            "classes, or a callable"
        )


def run_with_retry(
    fn: Callable[[], Any],
    policies: Sequence[RetryPolicy] | None,
    *,
    name: str,
    on_attempt: Callable[[int, float], None] | None = None,
) -> Any:
    """**重试执行引擎** —— 上游 ``run_with_retry``（``_retry.py:573-682``）同构。

    * ``fn`` —— 无参调用（节点执行闭包 · 入参已绑定）；
    * ``policies`` —— 归一后策略序列（``None`` / 空 ⇒ 无重试 · 首败透传）；
    * ``name`` —— 节点名（诊断位 · 现仅透传用途）；
    * ``on_attempt`` —— 逐尝试钩子 ``(attempt_number, node_first_attempt_time)``
      （1-indexed · ``node_first_attempt_time`` = 循环起始 ``time.time()`` 恒定 ·
      上游 ``:585-612`` ``execution_info`` patch 对位 · freegraph = contextvar
      重绑由调用方经本钩子落 · **无策略亦触发**（上游同款无条件））。

    ⚠️ **接线点 = ``_bind._inner``**（相位 ③ 窗口 · 轮次原子性唯一安全窗口 ·
    research R-2）：span 生命周期在引擎外层 ⇒ span 覆盖整个重试序列（上游同款 ·
    单 run 多 attempt）。
    """
    attempts = 0
    node_first_attempt_time = time.time()
    while True:
        if on_attempt is not None:
            on_attempt(attempts + 1, node_first_attempt_time)
        try:
            return fn()
        except GraphInterrupt:
            # 中断直通（上游 GraphBubbleUp :632-633 对位 · 文档 :422-426 逐字：
            # interrupt 绕过重试与错误处理 · 图照常暂停）
            raise
        except ParentCommand:
            # ── B9F1 增量 · T051（G2 · 拆分而不删）：PARENT **控制流信号直通**
            # （上游 ``pregel/_retry.py:618`` 对位 —— 认领**先于**重试 · 不消耗
            # attempts · 与 GraphInterrupt 直通同款）。本模块 :32 docstring 登记
            # 的「上游 ParentCommand 处理未复制」缺口**在此兑现**：带
            # retry_policy 的节点返回 ``Command(graph=PARENT)`` ⇒ 异常直达认领
            # 钩子（superstep ``_guarded``）· attempt 数 == 1（T049⑦ 判据）。──
            raise
        except Exception as exc:
            if not policies:
                raise
            # 多策略按序**首中即停**（上游 :648-656）
            matching_policy = None
            for policy in policies:
                if should_retry_on(policy, exc):
                    matching_policy = policy
                    break
            if matching_policy is None:
                # 不可重试 ⇒ 立即透传（不消耗重试 · 不包装 · 上游 :654-655）
                raise
            attempts += 1
            # 耗尽判定（attempts 只计失败 · 上游 :658-662）
            if attempts >= matching_policy.max_attempts:
                raise
            # 退避间隔（夹取面 · 上游 :663-668）
            interval = matching_policy.initial_interval
            interval = min(
                matching_policy.max_interval,
                interval * (matching_policy.backoff_factor ** (attempts - 1)),
            )
            # jitter 怪癖**加性** uniform(0,1)（上游 :671-673 · MUST NOT「修正」）
            sleep_time = (
                interval + _uniform(0, 1) if matching_policy.jitter else interval
            )
            _sleep(sleep_time)
