# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **async 轮次 / 循环执行**（B30F1 · 内部模块 · 不进 ``__all__``）。

同步 `superstep` 的轮次/循环主线 copy-adapt 异步孪生（X-07）：`arun_round` /
`arun_graph_loop` / `arun_graph` / `_afirst_graph` / `_aresume_graph` /
`_arun_single_step` / `_astream_tick` —— 通道 / 触发 / 归约 / 选择函数 / 账本 / 门控
等纯逻辑直接复用 ``superstep``；任务执行走 native-asyncio（``_async_concurrency``）·
重试/超时走 ``_async_retry`` · 条件边走 async 路由（``_routing.acall_route_function``）。
"""

from __future__ import annotations
from __future__ import annotations

from collections.abc import Callable, Container, Iterable, Mapping, Sequence
from contextlib import nullcontext
from dataclasses import dataclass, field, replace
from functools import partial
import logging
from typing import Any
import uuid

from freegraph.contracts._delta import _DeltaSnapshot
from freegraph.contracts.errors import (
    GraphInterrupt,
    GraphRecursionError,
    InvalidUpdateError,
    ParentCommand,
)
from freegraph.contracts.runtime import ExecutionInfo
from freegraph.contracts.types import (
    CachePolicy,
    Command,
    NodeError,
    Interrupt,
    PregelTask,
    RetryPolicy,
    RunConfig,
    Send,
    StateDict,
    TimeoutPolicy,
    TracePolicy,
)

from ._concurrency import (
    _TaskOutcome,
    _resolve_cap,
    attach_failure_notes,
    run_tasks_concurrently,
)
from ._checkpoint import (
    bind_error_interrupts,
    checkpoint_id_of,
    config_for_checkpoint,
    effective_checkpointer,
    put_error_interrupts,
    put_initial,
    put_step,
    record_error_interrupts,
    reset_error_interrupts,
)
from ._context import bind_context, with_context, with_context_arg
from ._execution_info import (
    bind_execution_info,
    bind_node_error,
    set_execution_info,
)
from ._interrupt import (
    bind_run,
    bind_task,
    current_run_table,
    new_run_table,
    prepare_task,
)
from ._fanout import (
    TaskId,
    _FanOut,
    _FanOutTask,
    _describe_fanout,
    decode_fanout,
    encode_fanout,
    make_fanout,
    renumber_fanout,
)
from ._node_cache import make_cache_key
from ._ns import (
    RESUME_SEED_KEY,
    assemble_task_ns_for,
    bind_run_config,
    bind_run_saver,
    bind_task_ns,
    is_nested,
)
from ._recursion import resolve_config, resolve_limit
from ._retry import run_with_retry, sync_timeout_unsupported
from ._stream_context import (
    bind_current_task,
    bind_run_ids,
    bind_subgraph_streaming,
    current_stream_ids,
    record_round_tasks,
)
from ._routing import evaluate_routes, validate_conditional_payload
from ._span_hook import (
    TaskTraceMeta,
    build_trace_payload,
    current_span_tracer,
    end_node_span,
    start_node_span,
)
from ._static import (
    STATIC_AFTER,
    STATIC_BEFORE,
    build_static_ack,
    normalize_static_points,
    static_allowed,
    static_hit,
)
from .channel import Channel, EphemeralValue
from .errors import InterruptError, InvalidChannelUpdateError
from .optional_channels import DeltaChannel, delta_channels_to_snapshot
from .read import read_channels

logger = logging.getLogger(__name__)

import inspect, time, asyncio

from ._async_concurrency import arun_tasks_concurrently
from ._async_retry import _attempt_with_timeout, arun_with_retry
from ._routing import (
    _dedupe,
    acall_route_function,
    resolve_route_result,
)
from .read import local_read
from .superstep import (  # 同步纯逻辑复用（X-07）
    _START_FANOUT_ID,
    _START_MARKER,
    Any,
    Callable,
    Command,
    DeltaChannel,
    ExecutionInfo,
    GraphInterrupt,
    GraphRecursionError,
    GraphSpec,
    InterruptError,
    InterruptResult,
    Mapping,
    NodeError,
    NodeSpec,
    ParentCommand,
    PregelTask,
    RESUME_SEED_KEY,
    RunConfig,
    STATIC_AFTER,
    STATIC_BEFORE,
    SchedulerState,
    Send,
    Sequence,
    StateDict,
    SuperStepResult,
    TaskId,
    TaskTraceMeta,
    TimeoutPolicy,
    _RESUME_CHANNEL,
    _TaskOutcome,
    _apply_input_writes,
    _bump_delta_counters,
    _clear_static_suspension,
    _clear_step_end,
    _collect_interrupts,
    _collect_writes,
    _commit_outcome,
    _consume_versions,
    _defer_gate_due,
    _delta_blob_values,
    _describe_fanout,
    _determine_triggers,
    _evaluate_start_routes,
    _execute_node_pure_with_raw,
    _fanout_targets,
    _finish_phase,
    _first_error,
    _is_fanout_task_key,
    _is_subgraph_entry,
    _merge_writes,
    _node_input,
    _normalize_node_result,
    _ordered_writes,
    _pending_interrupts,
    _pending_next,
    _pending_resume_values,
    _produced_interrupts,
    _refill_interrupted_fanout,
    _reject_static_points_for_low_level,
    _reset_entry_triggers,
    _resolve_cap,
    _restore_channels,
    _restore_scheduler,
    _restore_scheduler_versions,
    _resume_target_nodes,
    _run_channels,
    _satisfied_groups,
    _sparse_state,
    _suspend,
    _synthesize_claimed_command,
    _trace_barrier_groups,
    _trace_payload,
    _trace_triggers_from_satisfied,
    _trigger_groups,
    _validate_max_concurrency,
    _write_branch_anchor,
    _write_suspend,
    assemble_task_ns_for,
    attach_failure_notes,
    bind_context,
    bind_current_task,
    bind_error_interrupts,
    bind_execution_info,
    bind_node_error,
    bind_run,
    bind_run_config,
    bind_run_ids,
    bind_run_saver,
    bind_subgraph_streaming,
    bind_task,
    bind_task_ns,
    build_static_ack,
    build_trace_payload,
    checkpoint_id_of,
    config_for_checkpoint,
    current_run_table,
    current_span_tracer,
    current_stream_ids,
    effective_checkpointer,
    end_node_span,
    is_nested,
    logger,
    make_cache_key,
    new_run_table,
    nullcontext,
    partial,
    prepare_task,
    put_error_interrupts,
    put_initial,
    put_step,
    record_error_interrupts,
    record_round_tasks,
    replace,
    reset_error_interrupts,
    resolve_config,
    resolve_limit,
    run_super_step,
    run_super_steps,
    set_execution_info,
    start_node_span,
    static_allowed,
    static_hit,
    sync_timeout_unsupported,
    uuid,
    with_context_arg,
)

__all__: list[str] = []


def _node_is_async(node: Any) -> bool:
    """节点是否为 async 可调用体（或 async 能力子图包装）。"""
    run = node.run
    if inspect.iscoroutinefunction(run):
        return True
    if getattr(run, "_freegraph_async_capable", False):
        return True
    if getattr(run, "_freegraph_async_runner", None) is not None:
        return True
    call = getattr(run, "__call__", None)
    return call is not None and not inspect.isfunction(run) and inspect.iscoroutinefunction(call)


async def _aexecute_node_pure(
    spec: GraphSpec,
    node_name: str,
    node: NodeSpec,
    node_input: Any,
) -> dict[str, Any]:
    """节点执行 async 对位：单次调用 + awaitable 检查（同步可调用体直调 · FR-003）。"""
    async_runner = getattr(node.run, "_freegraph_async_runner", None)
    if async_runner is not None:
        result = await async_runner(node_input)
    else:
        result = node.run(node_input)
        if inspect.isawaitable(result):
            result = await result
    return _normalize_node_result(result, spec.nodes, node_name)


async def _aexecute_node_pure_with_raw(
    spec: GraphSpec,
    node_name: str,
    node: NodeSpec,
    node_input: Any,
) -> tuple[dict[str, Any], Any]:
    async_runner = getattr(node.run, "_freegraph_async_runner", None)
    if async_runner is not None:
        raw = await async_runner(node_input)
    else:
        raw = node.run(node_input)
        if inspect.isawaitable(raw):
            raw = await raw
    return _normalize_node_result(raw, spec.nodes, node_name), raw


async def _aevaluate_start_routes(
    spec: GraphSpec,
    state: SchedulerState,
    *,
    route_config: Any,
) -> None:
    """入口哨兵条件边的 async 求值（``_evaluate_start_routes`` 对位 · 幂等）。"""
    entries = spec.conditional_edges.get(_START_MARKER)
    if not entries:
        return
    if _START_MARKER in state.dynamic_edges:
        return
    channels = _run_channels(spec, state)
    fresh = local_read(channels, {}, fresh=True)
    targets: list[str] = []
    fanout: list[Any] = []
    for entry in entries:
        resolved, sends = resolve_route_result(
            await acall_route_function(entry["path"], fresh, route_config),
            entry["path_map"],
            producer=_START_MARKER,
            node_names=spec.nodes,
        )
        targets.extend(resolved)
        fanout.extend(sends)
    state.dynamic_edges[_START_MARKER] = tuple(_dedupe(targets))
    if fanout:
        state.fanout[_START_FANOUT_ID] = _FanOut(
            producer=_START_MARKER,
            tasks=renumber_fanout(fanout),
            suppresses_static=all(task.suppresses_static for task in fanout),
            producer_task_id=_START_MARKER,
        )


async def _aevaluate_source_routes(
    spec: GraphSpec,
    state: SchedulerState,
    source: str,
    writes: Mapping[str, Sequence[Any]],
    *,
    channels: Mapping[str, Channel],
    route_config: Any,
) -> tuple[tuple[str, ...], tuple[Any, ...]]:
    """async 条件边求值（对位同步 ``_evaluate_source_routes``）。"""
    entries = spec.conditional_edges.get(source)
    if not entries:
        return (), ()
    known_writes = {key: values for key, values in writes.items() if key in channels}
    fresh = local_read(channels, known_writes, fresh=True)
    targets: list[str] = []
    fanout: list[Any] = []
    for entry in entries:
        resolved, sends = resolve_route_result(
            await acall_route_function(entry["path"], fresh, route_config),
            entry["path_map"],
            producer=source,
            node_names=spec.nodes,
        )
        targets.extend(resolved)
        fanout.extend(sends)
    return tuple(_dedupe(targets)), tuple(fanout)


async def arun_round(
    spec: GraphSpec,
    state: SchedulerState,
    triggered: list[str],
    *,
    max_concurrency: int | None = None,
    route_config: Any = None,
    checkpoint_id: str | None = None,
    node_cache: Any = None,  # B29F1 · T015 贯穿（消费 = T031 · _inner 缓存检查）
    loop_ns: str = "",  # B27F1 · T007：本 loop 的 ns（根 = "" · 子 = 父任务全链）
    deferred_out: dict[TaskId, BaseException] | None = None,
    # ↑ B9F1 增量 · T051（Q6 = A · FR-012 限定注记）：``ParentCommand`` =
    # **控制流信号 ≠ 错误轮** —— 给定 dict ⇒ 延迟异常**记入**（本轮写入含
    # 兄弟部分写入照常合并 + 持久化后，由调用方在**轮完成之后** re-raise ·
    # arun_graph_loop 消费）；缺省 ``None`` ⇒ 本轮合并完成后**直接 re-raise**
    # （run_super_step / run_super_steps / stream 路径 · 无持久化关注点）。
) -> tuple[
    list[str],
    dict[str, dict[str, tuple[Any, ...]]],
    tuple[PregelTask, ...],
]:
    """跑**一轮** super-step（阶段 ② · ②′ · ③ · ③′ · ④ · ⑤ · ⑥）。

    * **标准触发任务**：按**目标节点名序**分配 TaskId（0 起）；
    * **fan-out 任务**：在全部标准任务之后，按**产生者 TaskId 序 + 载荷内
      ``Send`` 序号**分配 TaskId；
    * fan-out 载荷在**构造任务后清空**（一次性 · 上游 ``TASKS`` 每步清空）；
    * ``route_config`` —— 用户交给 ``invoke`` 的**原始** ``config``
      （**B8F1** · 双参路由函数的第二参 · **逐字** ⇒ **MUST NOT** 归一化）。
    """
    snapshot_fanout = dict(state.fanout)

    # ── ② 标准触发任务准备 ──
    standard: list[
        tuple[str, NodeSpec, dict[str, Any], list[tuple[tuple[str, str], ...]]]
    ] = []
    for node_name in sorted(triggered):
        node = spec.nodes[node_name]
        groups = _trigger_groups(spec, state, node_name, node)
        satisfied = _satisfied_groups(state, node_name, groups)
        node_input = _node_input(spec, state, node)
        _consume_versions(state, node_name, satisfied)
        standard.append((node_name, node, node_input, satisfied))

    # ── ②′ fan-out 任务准备（不消费触发源版本） ──
    # ⚠️ 2026-12-04 delta（FR-028 / FR-029）：逐任务携带**产生者持久化 task_id**
    # 与 **timeout**（原样 · 不静默丢）⇒ 下一轮的导出描述符**直接读取** ·
    # **MUST NOT** 仅凭 producer 节点名 + TaskId 重新推导。
    fanout_pending: list[
        tuple[Any, str, str, int, str, Any, TimeoutPolicy | None, bool, str | None]
    ] = []
    # ⚠️ 2026-12-16 增量（FR-027 · 拆分而不删）：元组扩形 —— 追加**产生者
    # 账本键**（producer_id · 挂起回填的对位键）+ **suppresses_static**
    # （回填重建载荷用）+ **resumed_task_key**（挂起轮回填的显式任务级键 ·
    # ``None`` = 常规在途 ⇒ 位置式键 · 既有语义逐字不变）。
    for producer_id in sorted(state.fanout):
        payload = state.fanout[producer_id]
        for task in payload.tasks:
            fanout_pending.append(
                (
                    producer_id,
                    payload.producer_task_id,
                    payload.producer,
                    task.index,
                    task.target,
                    task.arg,
                    task.timeout,
                    task.suppresses_static,
                    task.task_key,
                )
            )
    state.fanout.clear()

    records: list[tuple[TaskId, str, str, NodeSpec, Any]] = []
    trace_meta: list[
        tuple[tuple[tuple[Any, ...], ...], tuple[tuple[str, ...], ...]]
    ] = []
    # ── B29F1 · T046：``task_timeouts`` **平行数组**（与 ``records`` 逐任务
    #    对齐 · ``trace_meta`` 先例 · 五元组不扩）—— 标准任务 =
    #    ``node.timeout``（上游 ``_algo.py:758`` ``timeout=proc.timeout``）；
    #    fan-out 任务 = **Send > 节点**（上游 ``_algo.py:1104``
    #    ``packet.timeout if not None else proc.timeout`` 同款解析）──
    task_timeouts: list[TimeoutPolicy | None] = []
    for node_name, node, node_input, satisfied in standard:
        records.append((len(records), node_name, node_name, node, node_input))
        task_timeouts.append(node.timeout)
        trace_meta.append(
            (
                _trace_triggers_from_satisfied(satisfied),
                _trace_barrier_groups(satisfied),
            )
        )
    # ⚠️ 与 ``records`` **逐任务对齐**：标准任务 ⇒ ``None``（I-EXPORT-1）；
    # fan-out 任务 ⇒ 规范描述符（spec §C.1 · 5 必需键 + 可选 producer_node）。
    fanout_descriptors: list[dict[str, Any] | None] = [None] * len(records)
    # 2026-12-16 增量（FR-027）：TaskId ⇒ fanout_pending 下标（挂起回填的对位表）
    fanout_index_by_task_id: dict[TaskId, int] = {}
    for (
        producer_id,
        producer_task_id,
        producer,
        index,
        target,
        arg,
        timeout,
        _suppresses_static,
        resumed_task_key,
    ) in fanout_pending:
        task_id = len(records)
        # ⚠️ 2026-12-16 增量：**显式键优先**（挂起轮回填的实例 ⇒ 与 pending
        # 留痕的 task_id 对位 · E-35 修复）；``None`` ⇒ 位置式键（既有语义）。
        task_key = (
            resumed_task_key if resumed_task_key is not None else f"{target}:{task_id}"
        )
        fanout_index_by_task_id[task_id] = len(fanout_index_by_task_id)
        records.append(
            (
                task_id,
                task_key,
                target,
                spec.nodes[target],
                with_context_arg(arg),
            )
        )
        # 生效解析 = Send > 节点（上游 _algo.py:1104 同款 · T046）
        task_timeouts.append(
            timeout if timeout is not None else spec.nodes[target].timeout
        )
        trace_meta.append(((("send", producer, index),), ()))
        fanout_descriptors.append(
            _describe_fanout(
                producer_task_id=producer_task_id,
                producer_node=producer,
                target=target,
                send_index=index,
                timeout=timeout,
                arg=arg,
            )
        )

    concurrency_group = tuple(task_key for _tid, task_key, _target, _node, _arg in records)
    metas: dict[TaskId, TaskTraceMeta] = {
        task_id: TaskTraceMeta(
            node=target,
            task_key=task_key,
            superstep=state.step,
            triggers=triggers,
            concurrency_group=concurrency_group,
            barrier_groups=barriers,
            fanout=descriptor,
        )
        for (task_id, task_key, target, _node, _input), (triggers, barriers), descriptor in zip(
            records, trace_meta, fanout_descriptors
        )
    }

    # ── ③ 并发执行（TaskId 为提交序 · 结果槽键 = TaskId） ──
    started: list[TaskId] = []
    run_table = current_run_table()

    # ── B7F3 增量（T058 · DD-16 · spec FR-102）：thread_id 载体 —— stream / tracer
    # 路径已绑定 current_stream_ids()[1]；**无 tracer 的普通 invoke** ⇒ arun_graph
    # 不调 bind_run_ids（:2648 条件不成立）⇒ 未绑定 ⇒ 回落 **resolved_thread_id
    # 口径**（FR-102「真实填充（resolved_thread_id 口径 · 无会话时 None）」· DD-16
    # 的「或 RunConfig.resolved_thread_id」分支）。每轮解析一次（非每任务）。
    _thread_id = current_stream_ids()[1]
    if _thread_id is None:
        _thread_id = resolve_config(route_config).resolved_thread_id()

    # ── B9F1 增量 · T051：轮级延迟异常账本（Q6 = A · 认领钩子写 · ⑥ 消费）──
    deferred: dict[TaskId, BaseException] = {}

    def _bind(
        task_id: TaskId,
        task_key: str,
        target: str,
        meta: TaskTraceMeta,
        node: NodeSpec,
        node_input: Any,
        fn_plain: Callable[[], dict[str, Any]],
        fn_raw: Callable[[], tuple[dict[str, Any], Any]],
        node_error: NodeError | None = None,
        effective_timeout: TimeoutPolicy | None = None,
    ) -> Callable[[], dict[str, Any]]:
        async def _timed_plain() -> dict[str, Any]:
            if effective_timeout is not None:
                return await _attempt_with_timeout(fn_plain, effective_timeout, name=target)
            return await fn_plain()

        async def _timed_raw() -> tuple[dict[str, Any], Any]:
            if effective_timeout is not None:
                return await _attempt_with_timeout(fn_raw, effective_timeout, name=target)
            return await fn_raw()

        async def _inner() -> dict[str, Any]:
            started.append(task_id)
            # ── B27F1 · T007：任务级全链 ns（L-1 生效 · P-EI 形状：根节点亦非空
            # = ``'节点名:task-id段'`` · 子图节点 = ``NS_SEP`` 连接全链）——
            # task-id 段载体 = ``_ns.task_ns_segment``（结构 DIFF ④ · 跨轮稳定 ·
            # MUST NOT 用轮内 TaskId · 见 _ns.py docstring）。段结构同构判据
            # （上游 uuid 字节形态差异已登记 · R-2）。──
            task_ns = assemble_task_ns_for(_thread_id, loop_ns, target, task_key)
            # B7F3 增量（T058 · DD-16）：运行现场信息 —— 任务执行现场绑定；
            # _stategraph 的 wrapper 在调用时惰性构造 Runtime（重跑轮同一注入点 · FR-109）。
            # task_id 取本地参数（与 _CURRENT_TASK 同值）；thread_id 取 current_stream_ids()[1]；
            # ⚠️ 2026-12-11 B16F1 增量（FR-032 · L-2 兑现 · 拆分而不删）：run_id 原恒
            # None（B7F3 登记「L-2 → B16F1」）——现取 current_stream_ids()[0]（stream 层
            # per-call 自生成 · 与信封 / span / 快照 metadata 同源单 join 键 · 裁定 13）；
            # 无 run 上下文 ⇒ None；node_attempt / node_first_attempt_time（L-3）；
            # ⚠️ **2026-12-15 B27F1 增量（L-1 兑现 · 拆分而不删）**：checkpoint_ns 原恒
            # 常量 ""（B7F3 登记「L-1 → B27F1」）——现为**任务级全链 ns**（P-EI 实测 ·
            # 根节点 = '节点名:task-id段' 非空 · 子图节点 = 全链）。C4 入参构造点零改动（FR-110）。
            execution_site = ExecutionInfo(
                checkpoint_id=checkpoint_id,
                checkpoint_ns=task_ns,
                task_id=task_id,
                thread_id=_thread_id,
                run_id=current_stream_ids()[0],
                node_attempt=1,
                node_first_attempt_time=None,
            )
            # ── B29F1 · T019：逐尝试重绑 execution_info（node_attempt 1-indexed
            #    推进 + node_first_attempt_time 恒定 · 上游 _retry.py:585-612 patch
            #    同构 · L-3 销账）—— 裸置不取 token · 外层 CM 退出复原原值。──
            def _on_attempt(attempt: int, first_time: float) -> None:
                set_execution_info(
                    replace(
                        execution_site,
                        node_attempt=attempt,
                        node_first_attempt_time=first_time,
                    )
                )

            # B29F1 · T024：③″ handler 任务绑定失败上下文（上游
            # CONFIG_KEY_NODE_ERROR 对位 · nullcontext = 标准任务零开销）
            error_cm = (
                bind_node_error(node_error)
                if node_error is not None
                else nullcontext()
            )
            with bind_current_task(task_id), bind_task(
                task_key, run_table, node_name=target
            ), bind_execution_info(execution_site), bind_task_ns(
                task_ns
            ), error_cm:  # B27F1 · T007/T024：任务 ns 现场（EI 已填 · interrupt
                # id 派生消费同一载体 · T024 激活）
                # ── B29F1 · T031：缓存检查（**重试循环之前** · 命中 ⇒ 节点体
                #    零执行 · 上游 match_cached_writes 先于首尝试同款 ·
                #    _loop.py:1549-1561 · 值为归一三元组引用 · KR-5 登记）──
                cache_key = None
                if node_cache is not None and node.cache_policy is not None:
                    cache_key = make_cache_key(node.cache_policy, target, node_input)
                if cache_key is not None:
                    _hit = node_cache.get([cache_key])
                    if cache_key in _hit:
                        return _hit[cache_key]

                # ── B29F1 · T046：timeout **安全网**（上游 ``_retry.py:580-583``
                #    代码序同款：``validate_timeout_supported`` compile 拦截之外
                #    的绕过路径兜底 · **先于重试循环**）—— 生效解析已在
                #    ``task_timeouts`` 构建处完成（Send > 节点 · 上游
                #    ``_algo.py:1104``）；缓存命中**先于**安全网（上游
                #    match_cached_writes 于准备期跳过 ⇒ 安全网不触发 · 同序）。──
                if effective_timeout is not None and not _node_is_async(node):
                    raise sync_timeout_unsupported(target)

                tracer = current_span_tracer()
                if tracer is None:
                    # B29F1 · T019：重试循环包裹 fn（相位 ③ 窗口 · research R-2 ·
                    # span 在外层 ⇒ 覆盖整个重试序列 = 上游同款）
                    result = await arun_with_retry(
                        _timed_plain,
                        node.retry_policy,
                        name=target,
                        on_attempt=_on_attempt,
                    )
                    if cache_key is not None:
                        # 成功才写（失败/中断不写 · 上游 put_writes⇒cache.set 同款）
                        node_cache.set({cache_key: (result, node.cache_policy.ttl)})
                    return result
                run_id, thread_id = current_stream_ids()
                start = start_node_span(
                    tracer, target, run_id, thread_id, checkpoint_id
                )
                if start is None:
                    result = await arun_with_retry(
                        _timed_plain,
                        node.retry_policy,
                        name=target,
                        on_attempt=_on_attempt,
                    )
                    if cache_key is not None:
                        node_cache.set({cache_key: (result, node.cache_policy.ttl)})
                    return result
                needs_records = bool(getattr(tracer, "wants_trace_records", False))
                output_state: Any = None
                error: BaseException | None = None
                try:
                    if needs_records:
                        normalized, output_state = await arun_with_retry(
                            _timed_raw,
                            node.retry_policy,
                            name=target,
                            on_attempt=_on_attempt,
                        )
                    else:
                        normalized = await arun_with_retry(
                            _timed_plain,
                            node.retry_policy,
                            name=target,
                            on_attempt=_on_attempt,
                        )
                except BaseException as exc:
                    error = exc
                    normalized = {}
                if needs_records:
                    payload = build_trace_payload(
                        meta, start, node_input, output_state, error
                    )
                    # ── B29F1 · T040：``trace_policy`` 后处理（上游
                    #    ``RunnableSeq(trace_inputs=…, trace_outputs=…)`` ·
                    #    ``_read.py:230-245`` 对位）—— 只换**自身 payload 二键**
                    #    的**值**（不增删键 · None ⇒ 原值 · 运行期实值不变 ·
                    #    异常安全 = ``_trace_payload`` 逐字 · ``_runnable.py:70-85``）；
                    #    fan-out 投影已在 ``build_trace_payload`` 内完成 ⇒ 次序
                    #    = 先投影后 processors（I-EXPORT-6 不变量优先）──
                    if node.trace_policy is not None:
                        payload["input_state"] = _trace_payload(
                            payload["input_state"], node.trace_policy.process_inputs
                        )
                        payload["output_state"] = _trace_payload(
                            payload["output_state"], node.trace_policy.process_outputs
                        )
                    callback = getattr(tracer, "on_trace_record", None)
                    if callback is not None:
                        try:
                            callback(payload)
                        except Exception:
                            logger.warning(
                                "trace record receiver failed; write dropped",
                                exc_info=True,
                            )
                end_node_span(tracer, start)
                if error is not None:
                    raise error
                if cache_key is not None:
                    # B29F1 · T031：成功才写缓存（失败/中断不写 · 上游同款）
                    node_cache.set({cache_key: (normalized, node.cache_policy.ttl)})
                return normalized

        async def _guarded() -> dict[str, Any]:
            """B9F1 增量 · T051：**认领钩子**（research D-11 · 上游
            ``pregel/_retry.py:618-632`` 任务执行现场认领对位）。

            认领判据 = **``cmd.graph == Command.PARENT`` 哨兵 且 本任务为子图
            wrapper 任务**（``__freegraph_subgraph__`` 标记 · _stategraph 装配）：

            * **认领**（判据命中）⇒ 命令交本图：``update``/``goto`` 经
              :func:`_synthesize_claimed_command` 合成本任务归一结果（producer =
              载体节点名 · C6/V-13 校验在合并/解析处天然适用）⇒ **不 re-raise**
              ⇒ 本图循环继续（上游 ``task.writers`` 认领同构）；
            * **不认领**（根语境 / 非 wrapper 任务）⇒ 兄弟部分写入（若列表归一
              带出 · T054）保留为**本任务结果**（本轮照常合并 · Q6 = A）⇒ 异常
              记入 ``deferred``（轮合并 + 持久化完成后 re-raise ⇒ 子图被
              bubble-up 中断 · 上游 P6 同形）。

            ⚠️ ``graph=<任意非 PARENT 字符串>`` **不会到达此处**（归一只对
            PARENT 哨兵抬 ``ParentCommand`` · F1 裁定更新 A · 上游同形）。
            """
            try:
                return await _inner()
            except ParentCommand as exc:
                cmd = exc.args[0]
                if cmd.graph == Command.PARENT and getattr(
                    node.run, "__freegraph_subgraph__", False
                ):
                    return _synthesize_claimed_command(spec, target, cmd)
                deferred[task_id] = exc
                partial = getattr(exc, "__freegraph_partial__", None)
                if partial is not None:
                    return dict(partial)
                return {"writes": {}, "gotos": (), "fanout": ()}

        return _guarded

    cap = _resolve_cap(len(records), max_concurrency)
    # ── B29F1 · 2026-12-13（发起者拍板选项 A · X-06 关联）：handler **可达**
    #    任务（``error_handler_node`` 非 ``None``）的失败**不取消**排队兄弟
    #    （③″ 批接管 · handled ⇒ I-7「⑥ 不重抛」⇒ 兄弟存续 = 上游
    #    ``_should_stop_others`` 豁免同款 · ``_runner.py:330-333``）──
    routable_ids = frozenset(
        task_id
        for task_id, _key, _target, node, _input in records
        if node.error_handler_node is not None
    )
    outcomes = await arun_tasks_concurrently(
        [
            (
                task_id,
                _bind(
                    task_id,
                    task_key,
                    target,
                    metas[task_id],
                    node,
                    node_input,
                    partial(_aexecute_node_pure, spec, target, node, node_input),
                    partial(_aexecute_node_pure_with_raw, spec, target, node, node_input),
                    effective_timeout=task_timeouts[task_id],
                ),
            )
            for task_id, task_key, target, node, node_input in records
        ],
        cap=cap,
        routable_task_ids=routable_ids,
    )
    target_by_id: dict[TaskId, str] = {
        task_id: target for task_id, _key, target, _node, _input in records
    }
    task_key_by_id: dict[TaskId, str] = {
        task_id: task_key for task_id, task_key, _target, _node, _input in records
    }
    by_id: dict[TaskId, _TaskOutcome] = outcomes

    # ── B29F1 · 相位 ③″：错误处理批（T024 · research R-3 · 上游
    #    ``schedule_error_handler`` / ``prepare_node_error_handler_task`` 同构 ·
    #    契约 node-policy-contract §3）──────────────────────────────────────
    # 触发判据：``outcome.error`` 非 None ∧ 非中断 ∧ ``error_handler_node``
    # 非 None（I-6/I-7 · handler 节点**不自路由**：其 ``error_handler_node``
    # 恒 None）。位置：相位 ③ 返回后、快照之前 ⇒ **任何调度器/通道变更之前**
    # （F-1 轮次原子性结构保证 · 契约 §5.4）。
    handled_ids: set[TaskId] = set()  # handler 成功 ⇒ 失败任务排除出错误选择
    superseded_ids: set[TaskId] = set()  # handler 失败 ⇒ 其异常接管轮错误
    record_by_id = {r[0]: r for r in records}
    handler_specs: list[
        tuple[TaskId, str, str, NodeSpec, Any, NodeError, TaskId]
    ] = []
    _next_tid = len(records)
    for _tid in sorted(by_id):
        _outcome = by_id[_tid]
        if _outcome.error is None or _outcome.interrupts:
            continue
        _rec = record_by_id.get(_tid)
        if _rec is None:
            continue
        _handler_name = _rec[3].error_handler_node
        if _handler_name is None or _handler_name not in spec.nodes:
            continue
        handler_specs.append(
            (
                _next_tid,
                _handler_name,
                _handler_name,
                spec.nodes[_handler_name],
                _rec[4],  # handler input = **失败任务的 input**（上游 _algo.py:1201 同款）
                NodeError(node=_rec[2], error=_outcome.error),
                _tid,
            )
        )
        _next_tid += 1
    if handler_specs:
        metas_h: dict[TaskId, TaskTraceMeta] = {}
        h_tasks: list[tuple[TaskId, Callable[[], Any]]] = []
        for h_tid, h_key, h_target, h_spec, h_input, h_error, _src in handler_specs:
            # ⚠️ 登记：handler 任务触发面 = 空元组（上游 PUSH_TRIGGER 对位为
            # 结构差异登记 · span triggers 字段非判据面）
            metas_h[h_tid] = TaskTraceMeta(
                node=h_target,
                task_key=h_key,
                superstep=state.step,
                triggers=((),),
                concurrency_group=(),
                barrier_groups=(),
            )
            h_tasks.append(
                (
                    h_tid,
                    _bind(
                        h_tid,
                        h_key,
                        h_target,
                        metas_h[h_tid],
                        h_spec,
                        h_input,
                        partial(_aexecute_node_pure, spec, h_target, h_spec, h_input),
                        partial(
                            _execute_node_pure_with_raw,
                            spec,
                            h_target,
                            h_spec,
                            h_input,
                        ),
                        node_error=h_error,
                        # B29F1 · T046③：handler 任务 ``task_timeouts`` 顺延
                        # 同步 —— 上游 ``prepare_node_error_handler_task`` 构造
                        # ``PregelExecutableTask`` **不传** timeout（构造缺省
                        # ``None`` · ``_algo.py``）⇒ handler 恒不触发安全网
                        # （T024 占位落实）
                        effective_timeout=None,
                    ),
                )
            )
        h_outcomes = await arun_tasks_concurrently(
            h_tasks, cap=_resolve_cap(len(h_tasks), max_concurrency)
        )
        # ⚠️ handler 批**不消耗 step**（同轮内 · 上游同款 · E-g 登记）
        h_started = sorted(set(started) - set(by_id))
        h_by_id: dict[TaskId, _TaskOutcome] = h_outcomes
        by_id.update(h_by_id)
        for h_tid, _h_key, h_target, _h_spec, _h_input, _h_error, src_tid in handler_specs:
            if h_tid not in h_by_id:
                # handler 被取消（批内首败取消排队者 · 罕见面）⇒ 原异常照旧
                # surfacing（确定性处置 · E-j 登记）
                continue
            target_by_id[h_tid] = h_target
            task_key_by_id[h_tid] = h_target  # task_key = handler 节点名
            _hout = h_by_id[h_tid]
            if _hout.error is None and not _hout.interrupts:
                handled_ids.add(src_tid)
            else:
                superseded_ids.add(src_tid)
    _skip_ids = handled_ids | superseded_ids

    # ── B8F2 · task 定格（task 级事件 / SuperStepResult.tasks 的单一来源） ──
    def _task_result(outcome: _TaskOutcome) -> dict[str, Any]:
        return {
            channel: values[0] if len(values) == 1 else tuple(values)
            for channel, values in outcome.writes.items()
        }

    task_snapshot = tuple(
        PregelTask(
            id=f"{state.step}:{task_id}",
            name=target_by_id[task_id],
            path=(
                (target_by_id[task_id],)
                if task_key_by_id.get(task_id) == target_by_id[task_id]
                else (target_by_id[task_id], task_id)
            ),
            error=by_id[task_id].error,
            interrupts=by_id[task_id].interrupts,
            state=None,
            result=_task_result(by_id[task_id]),
        )
        for task_id in sorted(by_id)
    )

    # ── ③′ 判定与落回（TaskId 序） ──
    # B29F1 · T024：handled / superseded 失败任务排除出错误选择（I-7）
    error = _first_error(by_id, skip=_skip_ids)
    interrupts = _collect_interrupts(by_id)
    interrupted = {
        task_id for task_id, outcome in by_id.items() if outcome.interrupts
    }
    snapshot_versions = dict(state.node_versions)
    snapshot_edges = dict(state.dynamic_edges)
    # ── ③′ 条件边求值（**B8F1** · 与「判定与落回」同一条执行路径）──
    # ⚠️ **求值时机** = 源节点任务**成功落回**之后（阶段 ③′）· 写入合并
    # （阶段 ⑤）**之前** ⇒ ⇒ ⇒ 路由函数读到的是「轮次开始前的通道值 +
    # 本节点本次写入」（**fresh 读** · C8）。
    # ⚠️ **节点挂起**（``interrupt()``）⇒ 该任务**不成功落回** ⇒ ⇒ ⇒ 路由函数
    # **不被求值**（承接条款 **H-10** · 中断路径与路由路径**互斥**）。
    route_results: dict[TaskId, tuple[tuple[str, ...], tuple[Any, ...]]] = {}
    if error is None:
        channels = _run_channels(spec, state)
        for task_id in sorted(by_id):
            if task_id in interrupted or task_id in _skip_ids:
                # B29F1 · T024：handled/superseded 失败任务**不求值路由**
                # （上游：失败任务不落回 ⇒ 路由由 handler 的 Command 接管）
                continue
            source = target_by_id[task_id]
            try:
                route_results[task_id] = await _aevaluate_source_routes(
                    spec,
                    state,
                    source,
                    by_id[task_id].writes,
                    channels=channels,
                    route_config=route_config,
                )
            except BaseException as exc:  # noqa: BLE001 —— 原对象传播（不包装）
                # ⚠️ **整轮原子**（B7F1 裁定 22 · 裁定 29）⇒ 路由失败 ⇒ 本轮
                # **一个目标都不落回** ⇒ ⇒ ⇒ 与「节点失败」**同款**处置。
                error = exc
                break
    if error is None:
        for task_id in sorted(by_id):
            if task_id in interrupted or task_id in _skip_ids:
                # B29F1 · T024：handled/superseded 失败任务**不落回**
                # （handler 任务以独立 TaskId 正常提交）
                continue
            gotos, fanout = route_results.get(task_id, ((), ()))
            _commit_outcome(
                spec,
                state,
                task_id,
                target_by_id[task_id],
                by_id[task_id],
                task_key=task_key_by_id[task_id],
                extra_gotos=gotos,
                extra_fanout=fanout,
            )

    # ── ④ 写入收集（TaskId 序） ──
    succeeded = [
        (task_id, target_by_id[task_id], by_id[task_id])
        for task_id in sorted(by_id)
        if task_id not in interrupted and by_id[task_id].error is None
    ]
    ordered = _ordered_writes(succeeded)
    pending = _collect_writes(ordered)

    # ── ⑤ 写入合并（出错轮不进入本阶段） ──
    if error is None:
        try:
            written = _merge_writes(spec, state, ordered)
        except BaseException:
            _restore_scheduler_versions(
                state, snapshot_versions, snapshot_edges, snapshot_fanout
            )
            raise
        _clear_step_end(spec, state, written)
        # ── ⑤ 尾部 · 收官阶段（2026-12-06 `finish()` 收官增量 · 契约 §5.5）──
        # ⚠️ **中断轮不收官**（运行**挂起** ≠ **完成** · 恢复后仍有后续轮 ⇒
        # 收官必须在真正的最后一次执行轮之后 —— B10F1 的中断路径与收官互斥）。
        if not interrupts:
            _finish_phase(spec, state)

    # ── ⑥ 收尾（唯一抛出点） ──
    executed = tuple(target_by_id[task_id] for task_id in sorted(by_id))
    if error is not None:
        if interrupts:
            record_error_interrupts(
                (
                    task_key_by_id[task_id],
                    payload,
                )
                for task_id in sorted(by_id)
                for payload in by_id[task_id].interrupts
            )
        attach_failure_notes(
            error,
            [(target_by_id[task_id], by_id[task_id]) for task_id in sorted(by_id)],
        )
        raise error
    if interrupts:
        # ── 2026-12-16 增量（FR-027 / 裁定 12 · T071）：被中断的 fan-out
        # 实例**回填**调度账本（携**原任务级键** + 原 arg）⇒ 挂起快照的
        # scheduler.fanout 携带它们 ⇒ 恢复轮 ②′ 按**显式键**重建（与 pending
        # 留痕的 task_id 对位 ⇒ E-35 的 KeyError 与 **Send 参数丢失**双修复）。
        # ⚠️ **只回填被中断的实例**（已完成的兄弟**不**重触发 · 上游同款）；
        # 非挂起轮**零改动**（clear 时机 / 一次性语义 / 位置式键全保持）。──
        _refill_interrupted_fanout(
            state,
            fanout_pending,
            fanout_index_by_task_id,
            interrupted,
        )
        record_round_tasks(task_snapshot)
        raise GraphInterrupt(interrupts)
    if deferred:
        # ── B9F1 增量 · T051（Q6 = A · FR-012 限定注记）：``ParentCommand`` =
        # 控制流信号 ≠ 错误轮 ⇒ 本轮写入（含兄弟部分写入 · T054）已在 ⑤ 照常
        # 合并；此处按 **TaskId 序**移交延迟异常。⚠️ 优先级 = **真错误 > 中断 >
        # 控制流信号**（确定性处置 · 登记）。``deferred_out`` 给定 ⇒ 交调用方
        # 在轮完成 + 持久化之后 re-raise（arun_graph_loop）；缺省 ⇒ 直接 raise。──
        if deferred_out is not None:
            deferred_out.update(deferred)
        else:
            raise deferred[min(deferred)]
    return list(executed), pending, task_snapshot


async def _arun_single_step(
    spec: GraphSpec,
    state: SchedulerState,
    *,
    max_concurrency: int | None = None,
    route_config: Any = None,
    max_steps: int | None = None,
    gate: bool = False,
    node_cache: Any = None,  # B29F1 · T015 贯穿（消费 = T031 · _inner 缓存检查）
    loop_ns: str = "",  # B27F1 · T020 补漏：stream 路径的 loop ns（D-07 探针实证）
) -> SuperStepResult | None:
    """**唯一单轮实现点** —— ``run_super_step`` 与 ``_astream_tick`` 共用。

    * ``route_config`` —— 原始 ``config``（B8F1 双参路由第二参）；
    * ``max_steps`` —— ``None`` = 不判上限（``run_super_step`` 的既有语义）；
      否则**执行前**判「触发集非空且 ``state.step >= max_steps``」⇒
      ``GraphRecursionError``（恰好收敛不误抛）；
    * ``gate`` —— **B28F1** · defer 门控开关（缺省 ``False``）：``True`` 时
      「触发集空 ∧ fanout 空」不再立即收敛，而是查 defer 门控到期集
      （契约 §2 · 到期 ⇒ 门控轮 · 门控轮计入 ``state.step``）。
      ⚠️ **调用方纪律**：``_astream_tick``（stream 路径）**必须**传 ``True``
      （否则 ``stream()`` 上 defer 语义断裂 · E7/D-08）；``run_super_step``
      **不传**（单轮契约 · R-5/F-8 · steps 恒 1）。
    * 返回 ``None`` = 触发集为空**且门控未到期**（已收敛）；否则返回本轮结果。
    """
    _validate_max_concurrency(max_concurrency)
    _reject_static_points_for_low_level(spec)
    await _aevaluate_start_routes(spec, state, route_config=route_config)
    triggered = _determine_triggers(spec, state)
    if not triggered and not state.fanout:
        if not gate:
            return None
        # ── B28F1 · defer 门控（stream 路径 · 与两循环同一实现点 · I-12）──
        triggered = _defer_gate_due(spec, state)
        if not triggered:
            return None
    if max_steps is not None and state.step >= max_steps:
        raise GraphRecursionError(recursion_limit=max_steps, current_step=state.step)
    executed, pending, tasks = await arun_round(
        spec,
        state,
        triggered,
        max_concurrency=max_concurrency,
        route_config=route_config,
        node_cache=node_cache,
        # B27F1 · T020 补漏：stream 路径同样携带 loop ns（任务 ns 装配式
        # 的 parent_ns 输入 · D-07 三层探针实证缺此 ⇒ 内层 ns 丢父帧）
        loop_ns=loop_ns,
    )
    state.step += 1
    return SuperStepResult(
        state=_sparse_state(spec, state),
        executed=tuple(executed),
        node_writes=pending,
        steps=1,
        tasks=tasks,
    )


async def _astream_tick(
    spec: GraphSpec,
    state: SchedulerState,
    *,
    max_steps: int,
    max_concurrency: int | None = None,
    route_config: Any = None,
    node_cache: Any = None,  # B29F1 · T015 贯穿（消费 = T031 · _inner 缓存检查）
    loop_ns: str = "",  # B27F1 · T020 补漏（同上 · _stream_main_loop 传入）
) -> SuperStepResult | None:
    """L2 私有流式单轮入口（不进 ``__all__``）。"""
    return await _arun_single_step(
        spec,
        state,
        max_concurrency=max_concurrency,
        route_config=route_config,
        max_steps=max_steps,
        node_cache=node_cache,
        loop_ns=loop_ns,
        # ── B28F1 · stream 路径**必须**接 defer 门控（E7/D-08 · R-5 注记）──
        gate=True,
    )


async def arun_graph_loop(
    spec: GraphSpec,
    state: SchedulerState,
    table: Mapping[str, Any],
    run_config: RunConfig,
    *,
    checkpointer: Any | None,
    first_round: Sequence[str] | None,
    max_steps: int,
    max_concurrency: int | None,
    route_config: Any = None,
    static_ack: Mapping[str, Any] | None = None,
    static_resume: bool = False,
    is_fresh: bool = False,
    current_checkpoint_id: str | None = None,
    node_cache: Any = None,  # B29F1 · T015 贯穿（消费 = T031 · _inner 缓存检查）
) -> SuperStepResult | InterruptResult:
    """跑**多轮** ⇒ **完成**（``SuperStepResult``）或**挂起**（``InterruptResult``）。

    * ``first_round`` —— **显式**指定的首轮节点（**不走**触发判定）⇒ ⇒
      恢复轮（``.snapshot.next``）与会话连续轮（``input=None``）**同款**；
    * ``is_fresh`` —— **全新会话** ⇒ 在第一个 ``arun_round`` 之前写惰性初始快照；
    * ``current_checkpoint_id`` —— 本轮起点所用的 checkpoint id（供节点 span 与
      错误轮 pending writes）；
    * ⚠️ **轮数口径**：``SuperStepResult.steps`` **含**那个「发现没任务了」的
      **空轮**（B7F1 冻结面）⇒ ⇒ 挂起时**没有**空轮 ⇒ ⇒ 两者的 ``steps``
      **计数口径刻意不同**（裁定 2 ③ · 不可直接比较）。
    """
    executed: list[str] = []
    pending: dict[str, dict[str, tuple[Any, ...]]] = {}
    tasks: list[PregelTask] = []
    steps = 0
    initial_pending = bool(
        is_fresh and checkpointer is not None and current_checkpoint_id is None
    )

    def _put_config() -> RunConfig:
        if current_checkpoint_id:
            return config_for_checkpoint(run_config, current_checkpoint_id)
        return run_config

    # ── B27F1 · T007：本 loop 的 ns（I-1/I-2）—— 根 = ""（缺键 / 空键同款）·
    # 子 loop = 补丁 config 携带的父任务 task_checkpoint_ns（wrapper 注入）⇒
    # 任务级全链 ns 装配的 ``parent_ns`` 输入。──
    _loop_ns: str = run_config.configurable.get("checkpoint_ns") or ""

    triggered: list[str] | None = list(first_round) if first_round is not None else None
    while True:
        # ⚠️ **B8F1**：入口哨兵上的条件边 ⇒ **每轮之前**求值（**幂等**）。
        await _aevaluate_start_routes(spec, state, route_config=route_config)
        if triggered is None:
            triggered = _determine_triggers(spec, state)
        steps += 1
        if not triggered and not state.fanout:
            # ── B28F1 · defer 门控（版本门 · 契约 §2 / research R-1）──
            # 静默（常规触发空 ∧ fanout 空）∧ 门控到期 ⇒ 追加一轮**门控轮**
            # （标准任务轮 · 版本消费 / 稀疏读 / 写回合并全走既有路径 · I-2/I-9）；
            # 未到期 ⇒ 既有收敛出口（逐字不变）。门控轮计入 state.step（I-7）。
            gated = _defer_gate_due(spec, state)
            if not gated:
                break
            triggered = gated
        if state.step >= max_steps:
            raise GraphRecursionError(
                recursion_limit=max_steps, current_step=state.step
            )
        if (
            spec.interrupt_before
            and static_allowed(static_ack, state)
            and static_hit(
                (*triggered, *_fanout_targets(state)), spec.interrupt_before
            )
        ):
            result = InterruptResult(
                state=_sparse_state(spec, state),
                interrupts=(),
                executed=tuple(executed),
                steps=steps - 1,
            )
            if checkpointer is not None:
                written = _write_suspend(
                    _put_config(),
                    checkpointer,
                    state,
                    result.state,
                    {},
                    (),
                    suspension_kind=STATIC_BEFORE,
                    static_ack=build_static_ack(state),
                    next_nodes=tuple(triggered),
                )
                current_checkpoint_id = (
                    checkpoint_id_of(written) or current_checkpoint_id
                )
            return result
        if initial_pending and checkpointer is not None:
            written = put_initial(
                _put_config(),
                checkpointer,
                state,
                _sparse_state(spec, state),
                tuple(triggered),
            )
            initial_pending = False
            current_checkpoint_id = (
                checkpoint_id_of(written) or current_checkpoint_id
            )
        collector, token = bind_error_interrupts()
        # ── B9F1 增量 · T051（Q6 = A）：轮级延迟异常账本 —— ``ParentCommand``
        # 不在轮内直接抛（兄弟部分写入须先合并 + 持久化）⇒ 轮完成 + checkpoint
        # 之后在本层 re-raise（下方 put_step 之后）。──
        round_deferred: dict[TaskId, BaseException] = {}
        try:
            round_executed, round_pending, round_tasks = await arun_round(
                spec,
                state,
                triggered,
                max_concurrency=max_concurrency,
                route_config=route_config,
                checkpoint_id=current_checkpoint_id,
                node_cache=node_cache,
                # B27F1 · T007：本 loop 的 ns（经补丁 config 流入 · I-1/I-2）
                loop_ns=_loop_ns,
                deferred_out=round_deferred,
            )
        except GraphInterrupt as exc:
            reset_error_interrupts(token)
            result = _suspend(spec, state, table, exc, steps=steps)
            if checkpointer is not None:
                # ⚠️ **挂起时** MUST **写**快照 + **待写入**（FR-012）⇒ ⇒
                # 挂起态**可被再次恢复**（闭环**可重复** · SC-013）。
                written = _write_suspend(
                    _put_config(),
                    checkpointer,
                    state,
                    result.state,
                    _produced_interrupts(table, result.interrupts),
                    result.interrupts,
                )
                current_checkpoint_id = (
                    checkpoint_id_of(written) or current_checkpoint_id
                )
            if is_nested():
                # ── B27F1 · T024（R-4② · I-5.2）：嵌套 ⇒ 子层 `__interrupt__`
                # 已按**子层 ns** 持久化（上方 `_write_suspend` 经 `_put_config()`
                # 落子层 ns · 挂起态可恢复的基础）⇒ **重抬**（不抑制 · 交根层
                # 捕获 · 上游 `is_nested` 门 `_loop.py:314/1336` 同构 · 结构
                # DIFF ① 登记：旗标载体 vs TASK_ID 派生）。根层捕获/抑制/挂起
                # 路径**零改动**（F-9 · 非嵌套分支逐字不变）。──
                raise
            return result
        except BaseException:
            pending_interrupts = tuple(collector)
            reset_error_interrupts(token)
            if (
                checkpointer is not None
                and pending_interrupts
                and current_checkpoint_id
            ):
                try:
                    put_error_interrupts(
                        config_for_checkpoint(
                            run_config, current_checkpoint_id
                        ),
                        checkpointer,
                        pending_interrupts,
                    )
                except Exception:
                    logger.warning(
                        "failed to write error-round interrupts",
                        exc_info=True,
                    )
            raise
        else:
            reset_error_interrupts(token)
        executed.extend(round_executed)
        tasks.extend(round_tasks)
        for node_name, writes in round_pending.items():
            bucket = pending.setdefault(node_name, {})
            for key, values in writes.items():
                bucket[key] = bucket.get(key, ()) + tuple(values)
        state.step += 1
        if (
            spec.interrupt_after
            and static_allowed(static_ack, state)
            and static_hit(round_executed, spec.interrupt_after)
        ):
            result = InterruptResult(
                state=_sparse_state(spec, state),
                interrupts=(),
                executed=tuple(executed),
                steps=steps,
            )
            if checkpointer is not None:
                written = _write_suspend(
                    _put_config(),
                    checkpointer,
                    state,
                    result.state,
                    {},
                    (),
                    suspension_kind=STATIC_AFTER,
                    static_ack=build_static_ack(state),
                    # B28F1 · next 口径含 defer 门控到期集（R-6 · _pending_next）
                    next_nodes=tuple(_pending_next(spec, state)),
                )
                current_checkpoint_id = (
                    checkpoint_id_of(written) or current_checkpoint_id
                )
            return result
        if checkpointer is not None:
            # B28F1 · next 口径含 defer 门控到期集（R-6 · 上游同款 E11）
            next_nodes = tuple(_pending_next(spec, state))
            skip_step_snapshot = bool(
                static_resume and not next_nodes and not state.fanout
            )
            if not skip_step_snapshot:
                # ── B27F1 · T043：DeltaChannel 写侧（R-10 · FR-029 · Q6 = A ·
                # I-11）—— 计数增量（与 put_step 对齐 · 挂起/中断轮不计）⇒
                # 双触发谓词 ⇒ blob 写位 ⇒ 快照后归零（helper 内注释 = 上游
                # 锚点逐条）──
                _bump_delta_counters(spec, state, round_pending)
                _snapshot_values = _delta_blob_values(
                    spec, state, _sparse_state(spec, state)
                )
                written = put_step(
                    _put_config(),
                    checkpointer,
                    state,
                    _snapshot_values,
                    next_nodes,
                    round_tasks,
                )
                current_checkpoint_id = (
                    checkpoint_id_of(written) or current_checkpoint_id
                )
        if round_deferred:
            # ── B9F1 增量 · T051（Q6 = A · 拆分而不删）：控制流信号 —— 本轮
            # 写入（含兄弟部分写入 · T054）已经**普通轮路径**合并 + 持久化
            # （上方 put_step · 子层 checkpoint 可观察 = Q6 = A 判据）⇒ 此处按
            # TaskId 序 re-raise ⇒ 子图被 bubble-up 中断（上游 P6 同形 ·
            # ``_write.py:123`` 注释自证的「不持久化」怪癖**不照抄** · X-7）。──
            raise round_deferred[min(round_deferred)]
        triggered = None
    result = SuperStepResult(
        state=_sparse_state(spec, state),
        executed=tuple(executed),
        node_writes=pending,
        steps=steps,
        tasks=tuple(tasks),
    )
    if static_resume and checkpointer is not None:
        _clear_static_suspension(
            _put_config(), checkpointer, state, result.state
        )
    return result


async def arun_graph(
    spec: GraphSpec,
    input: StateDict | Command | None = None,
    *,
    state: SchedulerState | None = None,
    checkpointer: Any | None = None,
    config: RunConfig | Mapping[str, Any] | None = None,
    max_steps: int = 10007,
    max_concurrency: int | None = None,
    node_cache: Any = None,  # B29F1 · T015 贯穿（消费 = T031 · _inner 缓存检查）
) -> SuperStepResult | InterruptResult:
    """**图级入口** —— 首次运行 / 恢复（B10F1 · 裁定 10 · 契约 §2）。

    **签名**（**逐字冻结** · 契约 §2）::

        arun_graph(
            spec: GraphSpec,
            input: StateDict | Command | None = None,
            *,
            state: SchedulerState | None = None,
            checkpointer: Checkpointer | None = None,
            config: RunConfig | Mapping[str, Any] | None = None,
            max_steps: int = 10007,
            max_concurrency: int | None = None,
        ) -> SuperStepResult | InterruptResult

    * ⚠️ **既有入口一字不动**（B7F1 冻结面）⇒ ⇒ ``run_super_step`` /
      ``run_super_steps`` 的**签名与返回类型零改动**⇒ ⇒ 本入口是**图级**的
      **另立**入口（**不是**替代关系）；
    * ⚠️ **返回联合类型** ⇒ 「挂起」与「跑完」**两种结束方式可区分**
      （B12F1 裁定 24 ②）⇒ ⇒ 门面层再归一成 dict（B7F3 · 承接 **D-3**）。

    **两条路径**（spec FR-013 · 裁定 4）：

    ① **输入是 ``Command``** ⇒ **恢复**路径 ⇒ 判定顺序逐字见 **裁定 4**：
    ② ``resume`` 未提供 ⇒ ``resume_value_required`` · ③ 未挂 checkpointer ⇒
    ``checkpointer_required`` · ④ 该会话没有挂起中断 ⇒
    ``no_pending_interrupt`` · ⑤ 单值 + 多挂起 ⇒ ``ambiguous_resume`` ·
    ⑥ 「按 id 的映射」⇒ 逐个恢复 · ⑦ 「非 map 的 dict」⇒ 普通恢复值（**多挂起**
    ⇒ 回到 ⑤）· ⑧ ``resume`` 与 ``update`` **并存** ⇒ 两者各走各的通道；
    ② **输入不是 ``Command``** ⇒ **首次运行**路径（**不**要求 checkpointer、
    **不**触发恢复）⇒ ⚠️ 该 ``thread_id`` **已有历史快照** ⇒ ⇒ **会话连续**
    （**续跑** · **上游同款** · 实测 E-26）⇒ ⇒ ``input=None`` ⇒ **不**写任何
    通道 ⇒ **只有被中断的节点**重跑 ⇒ ``.id`` **逐字不变**；``input=StateDict``
    ⇒ 先读 ``.snapshot.values``、再把 ``input`` **按通道写入**叠加上去 ⇒ ⇒
    **``.id`` 可变**。
    """
    # ⚠️ **关键字形态**的失败顺序**逐字不变**（既有顺序 · B12F1 FR-017 / V-18）。
    _validate_max_concurrency(max_concurrency)
    scheduler_state = state if state is not None else SchedulerState()
    # ⚠️ **B8F1**（FR-003）：双参路由函数的第二参 = 用户交给 ``invoke`` 的
    # **原始** ``config`` ⇒ ⇒ ⇒ **MUST NOT** 用 ``resolve_config`` 的结果
    # （那会把 mapping **归一**成 ``RunConfig``）⇒ ⇒ ⇒ **逐字**保留原对象。
    route_config = config
    run_config = resolve_config(config)
    checkpointer = effective_checkpointer(checkpointer, run_config)
    # ⚠️ **旋钮的读取点**（**自 B7F3 起 · 关键字优先 · config 兜底** · 裁定 13 /
    # FR-023）⇒ ⇒ **``None`` ≡ 未指定** ⇒ ⇒ 「显式 ``None`` 覆盖 config」的
    # 第三种语义**不存在** ⇒ ⇒ ⇒ **兼容扩展**（既有调用方零改动）。
    effective_concurrency = (
        max_concurrency if max_concurrency is not None else run_config.max_concurrency
    )
    # ⚠️ **config 兜底值**的校验点 = ``resolve_config`` **之后**、``_afirst_graph``
    # **之前**（它只能在 resolve 之后才读到）⇒ ⇒ 失败信号与关键字形态**同款**
    # （``TypeError`` / ``ValueError`` · 均**点名该参数**）。
    _validate_max_concurrency(effective_concurrency)
    effective_limit = resolve_limit(run_config.recursion_limit, max_steps)
    table = new_run_table()
    if current_span_tracer() is not None and current_stream_ids()[0] is None:
        run_ids_cm = bind_run_ids(uuid.uuid4().hex, run_config.resolved_thread_id())
    else:
        run_ids_cm = nullcontext()
    # ── B27F1 · T007/T012：运行现场载体绑定（R-1「补丁 config + contextvar
    # 注入」的 invoke 侧）—— wrapper 经 ``current_run_config`` /
    # ``current_run_saver`` 读父现场；``streaming=False`` **显式遮蔽**（form②
    # 用户在 stream 父会话内 ``invoke`` 子图 ⇒ 孙层走持久化谱系 · 与父驱动
    # 形态一致）。──
    with (
        run_ids_cm,
        bind_run(table),
        bind_context(run_config.context),
        bind_run_config(run_config),
        bind_run_saver(checkpointer),
        bind_subgraph_streaming(False),
    ):
        if isinstance(input, Command):
            return await _aresume_graph(
                spec,
                input,
                scheduler_state,
                run_config,
                table,
                checkpointer=checkpointer,
                max_steps=effective_limit,
                max_concurrency=effective_concurrency,
                route_config=route_config,
                node_cache=node_cache,
            )
        return await _afirst_graph(
            spec,
            input,
            scheduler_state,
            run_config,
            table,
            checkpointer=checkpointer,
            max_steps=effective_limit,
            max_concurrency=effective_concurrency,
            route_config=route_config,
            node_cache=node_cache,
        )


async def _afirst_graph(
    spec: GraphSpec,
    input: StateDict | None,
    state: SchedulerState,
    run_config: RunConfig,
    table: Mapping[str, Any],
    *,
    checkpointer: Any | None,
    max_steps: int,
    max_concurrency: int | None,
    route_config: Any = None,
    node_cache: Any = None,  # B29F1 · T015 贯穿（消费 = T031 · _inner 缓存检查）
) -> SuperStepResult | InterruptResult:
    """**首次运行路径**（输入**不是** ``Command`` · spec FR-013 末两行）。"""
    explicit_id = checkpoint_id_of(run_config)
    if explicit_id:
        # ── B27F1 · T007（拆分而不删）：此处原有 ns 守卫 ——「显式重放 + 非空
        # ``checkpoint_ns`` ⇒ 显式失败（v1 无子图文案）」（B2F1 增量 D-27 家族 ·
        # RED-2/RED-6 联动）。**已退役**：ns 载体就位（T006/T008）⇒ 显式重放
        # 按 ns 感知读取（``get_tuple`` 落 ``(thread, ns)`` 维度 · 查无 ⇒ 既有
        # "does not exist" ValueError · 真实行为更强）。──
        if checkpointer is None:
            raise ValueError(
                "No checkpointer set: replay from checkpoint_id "
                f"{explicit_id!r} requires compile(checkpointer=...)"
            )
        history = checkpointer.get_tuple(run_config)
        if history is None:
            raise ValueError(
                f"checkpoint_id {explicit_id!r} does not exist for "
                f"thread_id {run_config.resolved_thread_id()!r}"
            )
    else:
        history = (
            checkpointer.get_tuple(run_config)
            if checkpointer is not None
            else None
        )
    if history is None:
        # ⚠️ **全新会话** ⇒ 直接按输入写入通道 ⇒ ⇒ 入口节点由 ``__start__``
        # 边触发（**纯边触发**模型 · 上游同款）。
        if isinstance(input, dict):
            _apply_input_writes(spec, state, input)
        return await arun_graph_loop(
            spec,
            state,
            table,
            run_config,
            checkpointer=checkpointer,
            first_round=None,
            max_steps=max_steps,
            max_concurrency=max_concurrency,
            route_config=route_config,
            is_fresh=True,
            node_cache=node_cache,
        )

    # ⚠️ **会话连续**（**续跑** · **上游同款** · 实测 E-26）
    snapshot = history.snapshot
    pending_writes = history.pending_writes
    scheduler_data = history.scheduler
    snapshot_config = getattr(snapshot, "config", None) or run_config
    current_checkpoint_id = checkpoint_id_of(snapshot_config)
    static_kind = scheduler_data.get("suspension_kind")
    static_ack = scheduler_data.get("static_ack")
    snapshot_next = tuple(getattr(snapshot, "next", ()) or ())
    scheduler_fanout = scheduler_data.get("fanout") or {}
    snapshot_metadata = getattr(snapshot, "metadata", None)
    is_branch_anchor = bool(
        isinstance(snapshot_metadata, Mapping)
        and snapshot_metadata.get(
            "_freegraph_branch_anchor"
        )
    )

    # **正常终态** replay 是 no-op：不执行节点、零新快照（SC-016）。
    normal_terminal = bool(
        not snapshot_next
        and not scheduler_fanout
        and static_kind not in (STATIC_BEFORE, STATIC_AFTER)
        and not pending_writes
    )
    if normal_terminal and (
        input is None or (isinstance(input, dict) and not input)
    ):
        _restore_scheduler(state, scheduler_data)
        _restore_channels(spec, state, snapshot.values)
        return SuperStepResult(
            state=_sparse_state(spec, state),
            executed=(),
            node_writes={},
            steps=0,
            tasks=(),
        )

    _restore_scheduler(state, scheduler_data)
    _restore_channels(spec, state, snapshot.values)

    if explicit_id and not is_branch_anchor:
        base_id = current_checkpoint_id or explicit_id
        current_checkpoint_id = _write_branch_anchor(
            run_config,
            checkpointer,
            snapshot,
            base_id,
            scheduler_data,
        )

    interrupts = _pending_interrupts(pending_writes)
    is_static = static_kind in (STATIC_BEFORE, STATIC_AFTER) and not interrupts
    if input is None or (is_static and isinstance(input, dict) and not input):
        # ⚠️ **不**写任何通道 ⇒ ⇒ **只有被中断的节点**重跑（其它节点**不**重跑）
        # ⇒ ⇒ 结果与挂起时**完全相同** ⇒ ⇒ `.id` **逐字不变**（**上游同款** ·
        # 实测 E-15 / E-26 ① · 补记 **F-1**）⇒ ⇒ **不**消费 `__resume__`。
        # ⚠️ B13F1：空 ``StateDict`` 与 ``input=None`` 同款（静态挂起时）。
        # ── B27F1 · T025（R-5② · I-6 · 拆分而不删）：**resume 种子** ——
        # 子图 wrapper 经补丁 config 注入（``__pregel_resume_seed__`` ·
        # pinned 模式）⇒ 本路径以种子喂 ``prepare_task``（``interrupt()``
        # 消费 ⇒ **从节点起点重跑**）。⚠️ **单中断判据**（I-6）：多中断
        # ⇒ 种子不分发（维持挂起 · Q2 边界 = B10F1 余量 · map-by-id
        # :3295-3310 既有路径**零改动**）。载体注记：freegraph 的种子通道
        # = config（上游 = 跨 ns pending writes 的 NULL_TASK_ID RESUME 写
        # · 探针 2026-12-15 实证）—— 可观察行为同构（D-06/D-07 钉死）。
        # ⚠️ **2026-12-16 增量（FR-028 / 裁定 12 · 拆分而不删）**：上面的
        # 「单中断判据」接缝在**本增量打开** —— 种子元素若为 **id 路由
        # bundle**（dict 且全部键 ⊆ 本层挂起 id 集）⇒ **逐条目按 id 分发**
        # （叶子 = 裸值 · 子图载体 = 再 bundle 嵌套）；未命中条目 ⇒ 空恢复
        # ⇒ **仍挂起**（``existing`` 读回 ⇒ id 稳定 · E-28）。裸种子 + 单
        # 载荷 ⇒ **既有 I-6 判据逐字不变**（D-06 基线）；裸种子 + 多载荷 ⇒
        # 不分发（维持挂起 · 与 M1 同款）。──
        _seed_raw = run_config.configurable.get(RESUME_SEED_KEY)
        _seed_list = (
            list(_seed_raw) if isinstance(_seed_raw, (list, tuple)) else []
        )
        _pending_ids = {
            payload.id
            for payloads in interrupts.values()
            for payload in payloads
        }
        _bundle = next(
            (
                item
                for item in _seed_list
                if isinstance(item, dict) and all(key in _pending_ids for key in item)
            ),
            None,
        )
        if _bundle is not None:
            # id 路由分发（跨层多中断 · 2026-12-16 增量）
            for node_name, payloads in interrupts.items():
                matched = [p for p in payloads if p.id in _bundle]
                if _is_subgraph_entry(spec, node_name):
                    # 子图载体 ⇒ 恒 bundle（可为空 ⇒ pinned 重挂起 · 无副作用）
                    _sub = {p.id: _bundle[p.id] for p in matched}
                    prepare_task(
                        table, node_name, resume=[_sub], existing=payloads[0]
                    )
                else:
                    prepare_task(
                        table,
                        node_name,
                        resume=[_bundle[p.id] for p in matched],
                        existing=payloads[0],
                    )
        elif _seed_list and sum(len(ps) for ps in interrupts.values()) == 1:
            # 既有单中断判据（I-6 · D-06 基线**逐字不变**）
            for node_name, payloads in interrupts.items():
                prepare_task(table, node_name, resume=_seed_list, existing=payloads[0])
        else:
            for node_name, payloads in interrupts.items():
                prepare_task(table, node_name, resume=[], existing=payloads[0])
        return await arun_graph_loop(
            spec,
            state,
            table,
            run_config,
            checkpointer=checkpointer,
            first_round=_resume_target_nodes(snapshot, interrupts),
            max_steps=max_steps,
            max_concurrency=max_concurrency,
            route_config=route_config,
            static_ack=static_ack,
            static_resume=is_static,
            current_checkpoint_id=current_checkpoint_id,
            node_cache=node_cache,
        )
    # ⚠️ **状态字典**输入 ⇒ 先读 `.snapshot.values`（已恢复）⇒ 再把 `input`
    # **按通道写入**叠加上去 ⇒ ⇒ 写通道 ⇒ 通道版本推进 ⇒ **订阅节点重新触发**
    # ⇒ ⇒ 被触及的节点**重跑**（**上游同款** · 实测 E-26 ②）⇒ ⇒ `.id` **可变**。
    _apply_input_writes(spec, state, input)
    _reset_entry_triggers(spec, state)
    return await arun_graph_loop(
        spec,
        state,
        table,
        run_config,
        checkpointer=checkpointer,
        first_round=None,
        max_steps=max_steps,
        max_concurrency=max_concurrency,
        route_config=route_config,
        static_ack=static_ack,
        static_resume=is_static,
        current_checkpoint_id=current_checkpoint_id,
        node_cache=node_cache,
    )


async def _aresume_graph(
    spec: GraphSpec,
    input: Command,
    state: SchedulerState,
    run_config: RunConfig,
    table: Mapping[str, Any],
    *,
    checkpointer: Any | None,
    max_steps: int,
    max_concurrency: int | None,
    route_config: Any = None,
    node_cache: Any = None,  # B29F1 · T015 贯穿（消费 = T031 · _inner 缓存检查）
) -> SuperStepResult | InterruptResult:
    """**恢复路径**（输入**是** ``Command`` · spec FR-013 / 裁定 4）。"""
    resume_value = input.resume
    # ⚠️ **② 先于 ③**（**上游同款** · 实测 E-25a / E-25b）—— 上游的
    # checkpointer 检查**在** `if resume is not None` **之内** ⇒ ⇒
    # `resume=None` 时**根本不触达** ⇒ ⇒ 先判「未提供恢复值」。
    if resume_value is None:
        raise InterruptError(reason=InterruptError.REASON_RESUME_VALUE_REQUIRED)
    if checkpointer is None:
        raise InterruptError(reason=InterruptError.REASON_CHECKPOINTER_REQUIRED)
    # B16F1 X-04：恢复**只读该 thread 的最新快照**（忽略旧 checkpoint_id）。
    latest_config = RunConfig(thread_id=run_config.resolved_thread_id())
    history = checkpointer.get_tuple(latest_config)
    if history is None:
        raise InterruptError(reason=InterruptError.REASON_NO_PENDING_INTERRUPT)
    snapshot = history.snapshot
    pending_writes = history.pending_writes
    scheduler_data = history.scheduler
    snapshot_config = getattr(snapshot, "config", None) or run_config
    current_checkpoint_id = checkpoint_id_of(snapshot_config)
    static_kind = scheduler_data.get("suspension_kind")
    static_ack = scheduler_data.get("static_ack")
    interrupts = _pending_interrupts(pending_writes)
    is_static = static_kind in (STATIC_BEFORE, STATIC_AFTER) and not interrupts
    if not interrupts and not is_static:
        raise InterruptError(reason=InterruptError.REASON_NO_PENDING_INTERRUPT)

    if is_static:
        # B13F1 · 静态恢复：值**不投递**给任何节点；按 snapshot.next 继续。
        _restore_scheduler(state, scheduler_data)
        _restore_channels(spec, state, snapshot.values)
        if input.update:
            _apply_input_writes(spec, state, input.update)
        targets = _resume_target_nodes(snapshot, interrupts)
        return await arun_graph_loop(
            spec,
            state,
            table,
            run_config,
            checkpointer=checkpointer,
            first_round=targets,
            max_steps=max_steps,
            max_concurrency=max_concurrency,
            route_config=route_config,
            static_ack=static_ack,
            static_resume=True,
            current_checkpoint_id=current_checkpoint_id,
            node_cache=node_cache,
        )

    # ⚠️ **2026-12-16 增量（FR-027 / 裁定 12·14）**：挂起计数 = **全部载荷数**
    # （跨层载体条目的完整冒泡元组如实计入 · I-16 · E-32④ 计数失真修复）。
    _total_pending = sum(len(payloads) for payloads in interrupts.values())
    interrupt_ids = {
        payload.id for payloads in interrupts.values() for payload in payloads
    }
    per_node: dict[str, Any] = {}
    if isinstance(resume_value, dict) and all(
        key in interrupt_ids for key in resume_value
    ):
        # ⚠️ **⑥「按 id 的映射」**（**上游同款** · 偏离登记 **X-3**）——
        # 「全部 key 都是**当前挂起中断的 id**」⇒ ⇒ 命中即按 id 逐个恢复
        # （**未被指定的仍挂起**）⇒ ⇒ **map 的「值」原样投递**（**标量即可** ·
        # 上游 `_algo.py:1313-1314`）⇒ ⇒ 该值 = 该节点**下一个**
        # `interrupt()` 的恢复值（**不是**「节点内全部中断值的列表」）。
        # ⚠️ **空 dict** ⇒ 「全部 key 都是 id」**真空为真** ⇒ 归本分支 ⇒
        # 恢复**零个** ⇒ 全部**仍挂起**（**不**报错 · spec FR-013 的空 dict 行）。
        # ⚠️ **2026-12-16 增量（裁定 12 · 跨层路由）**：按**任务级条目**归组
        # （上游母版 = `_algo.py:1312-1314` 的 `resume_map[namespace_hash]`
        # **逐任务**路由）—— **子图载体**条目 = `{id: 值}` **bundle**（含空
        # bundle ⇒ pinned 重挂起 · 无副作用）；**叶子 / fan-out** 条目 = **裸值**
        # （原样投递 · interrupt() 直接消费）。
        _hits: dict[str, dict[str, Any]] = {}
        for key, value in resume_value.items():
            for node_name, payloads in interrupts.items():
                if any(payload.id == key for payload in payloads):
                    _hits.setdefault(node_name, {})[key] = value
        for node_name, bundle in _hits.items():
            if _is_subgraph_entry(spec, node_name) or len(bundle) >= 2:
                per_node[node_name] = bundle
            else:
                per_node[node_name] = next(iter(bundle.values()))
        # 零命中的**子图载体**条目 ⇒ 空 bundle（pinned 重挂起 · 不落盘）
        for node_name in interrupts:
            if node_name not in per_node and _is_subgraph_entry(spec, node_name):
                per_node[node_name] = {}
    elif _total_pending > 1:
        # ⚠️ **⑤ / ⑦** —— 单值（或「非 map 的 dict」）+ **多个**挂起中断 ⇒
        # **无法确定恢复哪一个** ⇒ ⇒ `ambiguous_resume`（**上游同款** ·
        # 实测 E-12 / E-19 / E-20 · ⚠️ 跨层语境按**如实计数**判定
        # （裁定 14 · 上游 `_loop.py:818-838` 只取 `value[0].id` 的静默
        # 怪癖**不复制** · E-31））。
        raise InterruptError(reason=InterruptError.REASON_AMBIGUOUS_RESUME)
    else:
        # ⚠️ **普通恢复值**（**仅当**挂起中断总数 == 1 时有效）⇒ ⇒ 用它恢复
        # 那**一个**挂起中断。
        per_node[next(iter(interrupts))] = resume_value

    # ⚠️ **⑧「resume 与 update 并存」** ⇒ ⇒ 两者**各走各的通道**
    # （**上游同款** · 补记 **F-2**）⇒ ⇒ `update` 走**通道写入**、
    # `resume` 走**恢复通道**⇒ ⇒ 两者**互不排斥**。
    # ⚠️ **顺序**：**先**恢复调度状态 + 通道实例 ⇒ ⇒ **再**写 `update`
    # ⇒ ⇒ 否则写入会被「按快照重建通道」**覆盖掉**。
    _restore_scheduler(state, history.scheduler)
    _restore_channels(spec, state, snapshot.values)
    if input.update:
        _apply_input_writes(spec, state, input.update)

    targets = _resume_target_nodes(snapshot, interrupts)
    for node_name in targets:
        previous = _pending_resume_values(pending_writes, node_name)
        accumulated = list(previous)
        if node_name in per_node:
            accumulated.append(per_node[node_name])
            # ⚠️ **恢复值先落 pending writes 再执行**（**上游同款** · DR-10 ②）
            # ⇒ ⇒ 「恢复」与「首次运行」**共用同一条执行路径** ⇒ ⇒ 零分支。
            # ⚠️ **空 bundle 不落盘**（2026-12-16 增量）：零命中的子图载体
            # ⇒ 仅内存预置（pinned 重挂起）⇒ 避免 `{}` 累积进下一轮种子。
            if per_node[node_name]:
                checkpointer.put_writes(
                    snapshot_config,
                    writes=[(_RESUME_CHANNEL, accumulated)],
                    task_id=node_name,
                    task_path=node_name,
                )
        _payloads = interrupts.get(node_name)
        prepare_task(
            table,
            node_name,
            resume=accumulated,
            existing=_payloads[0] if _payloads else None,
        )
    # ⚠️ **2026-12-16 增量（FR-027 · E-35 修复）**：fan-out **任务级键**
    # （``f"{节点名}:{TaskId}"`` · 不在节点表）**不进标准触发路径** —— 它们
    # 由调度账本的 fan-out 载荷驱动（挂起轮已回填 · 携显式键 · 见
    # ``_refill_interrupted_fanout``）⇒ 直查 ``spec.nodes`` 必 ``KeyError``。
    # 交付环（上方 for）仍对**全部** targets 预置现场（``prepare_task``）
    # ⇒ 恢复值按任务级键对位消费。
    _run_targets = tuple(
        t for t in targets if not _is_fanout_task_key(spec, t)
    )
    return await arun_graph_loop(
        spec,
        state,
        table,
        run_config,
        checkpointer=checkpointer,
        first_round=_run_targets,
        max_steps=max_steps,
        max_concurrency=max_concurrency,
        route_config=route_config,
        current_checkpoint_id=current_checkpoint_id,
        node_cache=node_cache,
    )

