# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **async 并发执行器**（B30F1 · 内部模块 · 不进 ``__all__``）。

`arun_tasks_concurrently` 是同步 `_concurrency.run_tasks_concurrently` 的
native-asyncio 对位：

* 每任务一个 ``asyncio.Task`` · ``asyncio.Semaphore(cap)`` 控制并发上限
  （``cap`` 由同步 ``_resolve_cap`` 算 → 缺省 ``min(32, cpu+4)`` · 显式 N 不被 32 夹）；
* **确定性失败语义（Q5=A·STRICTER）**：首个真实失败（非 routable 中断）⇒ 取消全部
  未完兄弟任务 → 等待全部收尾 → 已产出结果的 outcomes 交回轮级 ⑥ 抛出点（按
  TaskId 序选首异常 · 复用同步同一选择函数 · 与上游 FIRST_COMPLETED 不确定性
  的差异登记 P-25）；
* 返回 ``dict[TaskId, _TaskOutcome]``（只含有结果的已启动任务 · 被取消的兄弟不入表）；
* ``GraphInterrupt`` 原样收集进 outcomes（不即时抛 · 同步 ``_worker`` 对位）；
* 异常原对象不包装（``BaseException`` 由 ``task.result()`` 重抛中止整轮）。
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable
from typing import Any

from freegraph.contracts.errors import GraphInterrupt

from ._concurrency import _TaskOutcome
from ._fanout import TaskId

__all__: list[str] = []


async def _aworker(
    task_id: TaskId,
    fn: Callable[[], Awaitable[dict[str, Any]]],
    semaphore: asyncio.Semaphore,
    started: set[TaskId],
    failure_flag: list[bool],
    routable_task_ids: frozenset[int],
) -> _TaskOutcome:
    """单任务协程：先取得并发槽，再执行任务闭包并归一结果（异常原样保留）。

    ``failure_flag`` —— 首败后排队任务在取得并发槽的一刻即退场（排队未启动
    兄弟取消 · 同步引擎 ``Future.cancel()`` 对位 ⇒ 顺序确定）。
    """
    async with semaphore:
        if failure_flag[0] and task_id not in routable_task_ids:
            raise asyncio.CancelledError
        started.add(task_id)
        try:
            normalized = await fn()
        except GraphInterrupt as exc:
            payload = exc.args[0] if exc.args else ()
            return _TaskOutcome(
                writes={}, gotos=(), error=None, interrupts=tuple(payload)
            )
        except Exception as exc:  # noqa: BLE001 - 原对象原样上抛（不包装）
            if task_id not in routable_task_ids:
                failure_flag[0] = True
            return _TaskOutcome(writes={}, gotos=(), error=exc, interrupts=())
        return _TaskOutcome(
            writes=dict(normalized["writes"]),
            gotos=tuple(normalized["gotos"]),
            error=None,
            interrupts=(),
            fanout=tuple(normalized.get("fanout", ())),
        )


async def arun_tasks_concurrently(
    tasks: Iterable[tuple[TaskId, Callable[[], Awaitable[dict[str, Any]]]]],
    *,
    cap: int,
    routable_task_ids: frozenset[int] = frozenset(),
) -> dict[TaskId, _TaskOutcome]:
    """并发跑一批异步任务 ⇒ 返回 ``{TaskId: _TaskOutcome}``（Q5=A 确定性口径）。"""
    materialized = list(tasks)
    if not materialized:
        return {}  # 零节点不建并发原语

    semaphore = asyncio.Semaphore(max(1, cap))
    started: set[TaskId] = set()
    failure_flag: list[bool] = [False]
    task_objs: dict[asyncio.Task[_TaskOutcome], TaskId] = {}
    for task_id, fn in materialized:
        task_objs[
            asyncio.ensure_future(
                _aworker(
                    task_id, fn, semaphore, started, failure_flag, routable_task_ids
                )
            )
        ] = task_id

    outcomes: dict[TaskId, _TaskOutcome] = {}
    pending: set[asyncio.Task[_TaskOutcome]] = set(task_objs)
    try:
        while pending:
            done, pending = await asyncio.wait(
                pending, return_when=asyncio.FIRST_COMPLETED
            )
            failed = False
            for task in done:
                if task.cancelled():
                    continue
                outcome = task.result()  # BaseException 在此重抛（中止整轮）
                tid = task_objs[task]
                outcomes[tid] = outcome
                if outcome.error is not None and tid not in routable_task_ids:
                    failed = True
            if failed:
                # 只取消「排队未启动」兄弟（运行中任务等待自然收尾 · 同步引擎同款 ·
                # 随后由轮级 ⑥ 按 TaskId（节点名）序选首异常 —— Q5=A 确定性）
                for task in list(pending):
                    if task_objs[task] not in started:
                        task.cancel()
    except BaseException:
        # 调用方取消 / BaseException：取消全部未完成子任务并等待收尾（零悬挂 task）
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        raise
    return outcomes
