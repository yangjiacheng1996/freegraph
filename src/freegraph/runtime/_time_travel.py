# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **时间旅行 / update_state 私有助手** —— 属 **B16F1**。

本模块实现 `CompiledGraph.update_state` / `bulk_update_state` 的 L2 行为：

* 基准 checkpoint 定位（显式 ``configurable["checkpoint_id"]`` 或 thread 最新）；
* ``as_node`` 显式 / 单节点兜底 / ``versions_seen`` 推断 / **入口点归属**（增量）；
* 与普通节点写入**完全相同**的 C6 合并 / 条件边 / fan-out 求值；
* 通过同一 ``put`` 渠道追加新分支快照，并返回新 ``RunConfig``。

⚠️ **2026-12-11 增量（FR-027…FR-031 · Q1=A 同批 · 拆分而不删）**：本模块由
「单条目 ``update_state`` 实现」**升级**为「**``bulk_update_state`` 核心**」——
委托关系冻结 ``update_state ≡ bulk_update_state(config, [[StateUpdate(values,
as_node, task_id)]])``（上游 ``langgraph 1.2.11`` · ``pregel/main.py:2526``
逐字同款 · R-Δ9）。新增语义：

* **静态预校验**（IS-Δ3 · 整批先于循环 ⇒ 静态失败零写入 · R-Δ4）；
* **外层 superstep 顺序链**（第 i 个基准 = 第 i-1 个结果 · N superstep ⇒ N 快照 ·
  上游 ``main.py:1607-1614`` 同款 · R-Δ4）；
* **内层同轮多条目**（``as_node`` 必填 · 顺序 commit + 批量 merge ·
  ``next`` = 应用后触发判定一次 · 上游 ``:1941-1944`` 同款）；
* ``values=None + as_node=END`` **清空任务**（FR-030 · R-Δ6 · 上游
  ``:1668-1730`` 同款 · ``task_id`` 在该路径忽略）；
* **fresh-thread 初始化**（FR-031 · R-Δ5 · 空基准 + ``_apply_input_writes``
  复用 · 省略 ``as_node`` ⇒ 入口点归属 = 上游 ``input_channels`` 兜底对位
  ``main.py:1909-1919`` · **单节点兜底优先** F2）；
* ``task_id`` **归属标记**（FR-027 · R-Δ1 · metadata 内部键
  ``_freegraph_task_writes`` = ``(as_node, task_id)`` 插入序 · 仅非 ``None`` 条目 ·
  ``BRANCH_ANCHOR_KEY`` 同款「不新增公开面」纪律）。

**依赖纪律**（L2）：只依赖 L1 ``freegraph.contracts`` + 同层 runtime；
MUST NOT import ``freegraph.persistence``（L4）；零第三方、零环境变量、零出站。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from freegraph.contracts.errors import InvalidUpdateError
from freegraph.contracts.types import RunConfig, StateDict, StateUpdate

from ._checkpoint import _metadata, checkpoint_id_of, config_for_checkpoint
from ._concurrency import _TaskOutcome
from ._state_read import resolve_read_config
from .superstep import (
    GraphSpec,
    SchedulerState,
    _EDGE_SOURCE,
    _START_MARKER,
    _TERMINAL_MARKER,
    _apply_input_writes,
    _clear_step_end,
    _commit_outcome,
    _consume_versions,
    _evaluate_source_routes,
    _merge_writes,
    _pending_next,
    _reject_unknown_keys,
    _restore_channels,
    _restore_scheduler,
    _run_channels,
    _sparse_state,
)

__all__: list[str] = []

#: 分支快照的内部标记（**不新增公开面**；仅用于：
#: ``update_state`` 分支快照兼任 branch anchor ⇒ 后续 ``invoke`` 不再写额外 anchor）。
BRANCH_ANCHOR_KEY = "_freegraph_branch_anchor"

#: ``task_id`` 归属标记键（2026-12-11 增量 · FR-027 · R-Δ1 · **内部标记**：
#: 下划线前缀 · ``BRANCH_ANCHOR_KEY`` 同款纪律；值 = ``(as_node, task_id)``
#: 二元组 tuple · 插入序 · 仅记 ``task_id`` 非 ``None`` 的条目；
#: 入口点归属条目的 ``as_node`` 记 ``None``）。
TASK_WRITES_KEY = "_freegraph_task_writes"


def bulk_update_state(
    spec: GraphSpec,
    checkpointer: Any,
    config: RunConfig | Mapping[str, Any] | None,
    supersteps: Sequence[Sequence[StateUpdate]],
) -> RunConfig:
    """``bulk_update_state`` 的 L2 实现体（FR-028 · 上游 ``main.py:1590`` 同款）。

    * **外层 superstep 顺序链**：第 i 个 superstep 的基准 = 第 i-1 次 ``put``
      返回的 config（首个 = 入参 config）⇒ **N 个 superstep ⇒ N 条新快照**、
      父链逐条接续（上游 ``main.py:1607-1614`` 同款循环）；
    * **静态预校验**（IS-Δ3）：结构 / 类型 / ``as_node`` 存在 / 未知 key /
      ``None+END`` 规则**整批先于循环** ⇒ 静态失败**零写入**；
    * **原子性边界**（IS-Δ4）：单 superstep 内失败 ⇒ 该 superstep 存储零变化；
      **跨 superstep 非原子**（已提交保留 · 上游同款）。
    """
    if checkpointer is None or isinstance(checkpointer, bool):
        raise ValueError(
            "No checkpointer set: update_state() / bulk_update_state() requires "
            "compile(checkpointer=...)"
        )
    coerced = _coerce_supersteps(spec, supersteps)
    current: RunConfig | Mapping[str, Any] | None = config
    route_config: Any = config
    for updates in coerced:
        current = _apply_superstep(
            spec, checkpointer, current, updates, route_config=route_config
        )
        route_config = current
    assert isinstance(current, RunConfig)
    return current


def update_state(
    spec: GraphSpec,
    checkpointer: Any,
    config: RunConfig | Mapping[str, Any] | None,
    values: StateDict | None,
    as_node: str | None = None,
) -> RunConfig:
    """基于历史 checkpoint 修改状态并开新分支（L2 实现体 · **历史包装**）。

    ⚠️ **2026-12-11 增量（拆分而不删）**：单条目实现已**重构为**
    :func:`bulk_update_state`（委托同款 · 上游 ``main.py:2526``）；本包装保留给
    历史调用方 / 测试——**委托**到 bulk 单条目（MUST NOT 另写第二套语义）。
    """
    return bulk_update_state(
        spec, checkpointer, config, [[StateUpdate(values, as_node, None)]]
    )


def _coerce_supersteps(
    spec: GraphSpec,
    supersteps: Sequence[Sequence[StateUpdate]],
) -> list[list[StateUpdate]]:
    """**静态预校验**（整批 · IS-Δ3）：结构 → 元素转换 → 字段 → 未知 key。

    任何失败都发生在**任何 ``put`` 之前** ⇒ 静态失败零写入（历史快照数不变）。
    """
    if isinstance(supersteps, (str, bytes)) or not isinstance(
        supersteps, Sequence
    ):
        raise TypeError(
            "supersteps must be a sequence of supersteps, got "
            f"{type(supersteps).__name__}"
        )
    if len(supersteps) == 0:
        raise ValueError(
            "supersteps must not be empty: at least one superstep is required"
        )
    coerced: list[list[StateUpdate]] = []
    for index, inner in enumerate(supersteps):
        if isinstance(inner, (str, bytes)) or not isinstance(inner, Sequence):
            raise TypeError(
                f"supersteps[{index}] must be a sequence of StateUpdate, got "
                f"{type(inner).__name__}"
            )
        if len(inner) == 0:
            raise ValueError(
                f"supersteps[{index}] must not be empty: each superstep needs "
                "at least one update"
            )
        entries: list[StateUpdate] = []
        for pos, element in enumerate(inner):
            if isinstance(element, StateUpdate):
                entries.append(element)
            elif (
                isinstance(element, Sequence)
                and not isinstance(element, (str, bytes))
                and len(element) == 3
            ):
                # 3 元序列鸭子兼容（R-Δ4 · NamedTuple 结构兼容 · 上游仅类型注解）
                entries.append(StateUpdate(*element))  # type: ignore[arg-type]
            else:
                raise TypeError(
                    f"supersteps[{index}][{pos}] must be a StateUpdate or a "
                    f"3-element sequence, got {type(element).__name__}"
                )
        # None+END 只允许作为该 superstep 的**唯一**条目（FR-030 ·
        # 上游 :1673-1676「Cannot apply multiple updates when clearing state」同款）
        if len(entries) > 1 and any(entry.values is None for entry in entries):
            raise InvalidUpdateError(
                (),
                message=(
                    "Cannot apply multiple updates when clearing state "
                    f"(supersteps[{index}])"
                ),
            )
        multi = len(entries) > 1
        for pos, entry in enumerate(entries):
            _validate_update(spec, entry, index, pos, multi=multi)
        coerced.append(entries)
    # 未知 key（静态 · IS-Δ3 · V-5 同款校验）——探针 state 只为取通道映射
    probe = SchedulerState()
    channels = _run_channels(spec, probe)
    for entries in coerced:
        for entry in entries:
            if isinstance(entry.values, Mapping):
                _reject_unknown_keys(
                    {key: [None] for key in entry.values}, channels
                )
    return coerced


def _validate_update(
    spec: GraphSpec,
    entry: StateUpdate,
    index: int,
    pos: int,
    *,
    multi: bool,
) -> None:
    """单条目字段校验（裁定 8 家族 · MUST NOT 新增 L1 异常类型）。"""
    if entry.task_id is not None and not isinstance(entry.task_id, str):
        raise TypeError(
            "task_id must be a str or None, got "
            f"{type(entry.task_id).__name__} (supersteps[{index}][{pos}])"
        )
    if entry.as_node is not None and not isinstance(entry.as_node, str):
        raise TypeError(
            "as_node must be a str or None, got "
            f"{type(entry.as_node).__name__} (supersteps[{index}][{pos}])"
        )
    if multi and entry.as_node is None:
        # 上游 main.py:1941-1944 同款（消息要点 "as_node is required"）
        raise InvalidUpdateError(
            (),
            message=(
                "as_node is required when applying multiple updates "
                f"(supersteps[{index}][{pos}])"
            ),
        )
    if entry.values is None:
        if entry.as_node != _TERMINAL_MARKER:
            raise TypeError("values must be a Mapping, got NoneType")
        # None+END：END 不在节点表（intentional）⇒ 跳过存在性校验（R-Δ6）
    else:
        if not isinstance(entry.values, Mapping):
            raise TypeError(
                "values must be a Mapping, got "
                f"{type(entry.values).__name__}"
            )
        if entry.as_node is not None and entry.as_node not in spec.nodes:
            raise InvalidUpdateError(
                (), message=f"Node {entry.as_node} does not exist"
            )


def _apply_superstep(
    spec: GraphSpec,
    checkpointer: Any,
    base_config: RunConfig | Mapping[str, Any] | None,
    updates: list[StateUpdate],
    *,
    route_config: Any,
) -> RunConfig:
    """应用**一个 superstep**（内层多条目顺序作用于同一 state 副本 · R-Δ4）。

    分派（预校验后）：

    1. ``values=None``（⇒ ``as_node=END`` · 单条目）⇒ **清空任务**（FR-030）；
    2. 单条目 + ``as_node`` 省略 + ``versions_seen`` 为空 + 多节点 ⇒
       **入口点归属**（FR-031 行④ · R-Δ5/F2 · 上游 ``input_channels`` 兜底
       对位 · **单节点兜底优先**——单节点图走路径 3 的既有一档）；
    3. **节点路径**（单 / 多条目）：逐条目 ``_commit_outcome`` + 批量
       ``_merge_writes`` + 一次触发判定。
    """
    run_config = resolve_read_config(base_config)
    explicit_id = checkpoint_id_of(run_config)
    base = checkpointer.get_tuple(run_config)
    if base is None:
        if explicit_id:
            raise ValueError(
                f"checkpoint_id {explicit_id!r} does not exist for "
                f"thread_id {run_config.resolved_thread_id()!r}"
            )
        # fresh-thread（FR-031 · R-Δ5）：空基准 · put 用入参 config（无 id ⇒ 首条）
        state = SchedulerState()
        put_config: RunConfig = run_config
    else:
        state = SchedulerState()
        _restore_scheduler(state, base.scheduler)
        _restore_channels(spec, state, base.snapshot.values)
        base_snap_config = getattr(base.snapshot, "config", None) or run_config
        base_id = checkpoint_id_of(base_snap_config)
        if base_id is None:
            raise ValueError("base snapshot has no checkpoint_id")
        put_config = config_for_checkpoint(run_config, base_id)
    state.fanout.clear()

    head = updates[0]
    # ── 路径 1：None+END 清空任务（FR-030 · R-Δ6）
    if head.values is None:
        metadata = _metadata(
            state,
            (),
            tasks=(),
            interrupts=(),
            suspension_kind=None,
            static_ack=None,
        )
        metadata[BRANCH_ANCHOR_KEY] = True
        return checkpointer.put(
            put_config,
            values=_sparse_state(spec, state),
            metadata=metadata,
        )

    # ── 路径 2：入口点归属（FR-031 行④ · R-Δ5/F2 · 上游 :1909-1919 对位）
    if (
        len(updates) == 1
        and head.as_node is None
        and len(spec.nodes) > 1
        and not any(
            version
            for seen in state.versions_seen.values()
            for version in seen.values()
        )
    ):
        _apply_input_writes(spec, state, head.values)
        # B28F1 · next 口径含 defer 门控到期集（R-6 · 本路径版本恒零 ⇒ 等价）
        next_nodes = tuple(_pending_next(spec, state))
        metadata = _metadata(
            state,
            next_nodes,
            tasks=(),
            interrupts=(),
            suspension_kind=None,
            static_ack=None,
        )
        metadata[BRANCH_ANCHOR_KEY] = True
        if head.task_id is not None:
            # 入口点归属无节点名 ⇒ as_node 记 None（R-Δ1 口径）
            metadata[TASK_WRITES_KEY] = ((None, head.task_id),)
        return checkpointer.put(
            put_config,
            values=_sparse_state(spec, state),
            metadata=metadata,
        )

    # ── 路径 3：节点路径（单 / 多条目 · 顺序 commit + 批量 merge）
    resolved: list[tuple[str, dict[str, tuple[Any, ...]], str | None]] = []
    for index, entry in enumerate(updates):
        node = _resolve_as_node(spec, state, entry.as_node)
        writes = {key: (value,) for key, value in entry.values.items()}
        channels = _run_channels(spec, state)
        gotos, fanout = _evaluate_source_routes(
            spec,
            state,
            node,
            writes,
            channels=channels,
            route_config=route_config,
        )
        outcome = _TaskOutcome(
            writes=writes,
            gotos=(),
            error=None,
            interrupts=(),
            fanout=(),
        )
        _commit_outcome(
            spec,
            state,
            index,
            node,
            outcome,
            task_key=node,
            extra_gotos=gotos,
            extra_fanout=fanout,
        )
        resolved.append((node, writes, entry.task_id))
    if base is None:
        # fresh-thread 节点路径（FR-031 · R-Δ5）：消费入口（START）触发——
        # 否则未消费的入口边会让入口节点重复进 `next`（上游语义：从
        # as_node 的**后继**继续 · use-time-travel.md:104）。入口哨兵版本恒 1
        # （`_source_version`）⇒ 消费后 `version > seen` 不成立 ⇒ 不再触发。
        # ⚠️ 入口点归属（路径 2）**不**消费——那正是「从入口继续」的语义。
        for entry_target in spec.edges.get(_START_MARKER, ()):
            _consume_versions(
                state,
                entry_target,
                [( (_EDGE_SOURCE, _START_MARKER), )],
            )
    ordered = [(node, node, writes) for node, writes, _ in resolved]
    written = _merge_writes(spec, state, ordered)
    _clear_step_end(spec, state, written)
    # B28F1 · next 口径含 defer 门控到期集（R-6 · 回放续跑 defer 节点正确）
    next_nodes = tuple(_pending_next(spec, state))

    metadata = _metadata(
        state,
        next_nodes,
        tasks=(),
        interrupts=(),
        suspension_kind=None,
        static_ack=None,
    )
    metadata[BRANCH_ANCHOR_KEY] = True
    attribution = tuple(
        (node, tid) for node, _, tid in resolved if tid is not None
    )
    if attribution:
        metadata[TASK_WRITES_KEY] = attribution
    return checkpointer.put(
        put_config,
        values=_sparse_state(spec, state),
        metadata=metadata,
    )


def _resolve_as_node(
    spec: GraphSpec,
    state: SchedulerState,
    as_node: str | None,
) -> str:
    """解析 / 推断 ``as_node``（镜像上游 ``main.py:1875-1935``）。

    ⚠️ 2026-12-11 增量注记：入口点归属（``versions_seen`` 为空 + 多节点 +
    省略）在 :func:`_apply_superstep` 路径 2 **先行分派**（R-Δ5/F2）⇒
    本函数的判定档（显式 / 单节点兜底 / ``versions_seen`` 推断 / Ambiguous）
    **逐字不变**；「MUST NOT 回退 ``node_versions`` / 入口节点」的禁令对
    **既有基准**继续有效（spec 裁定 11 行④）。
    """
    if as_node is not None:
        if as_node not in spec.nodes:
            raise InvalidUpdateError(
                (), message=f"Node {as_node} does not exist"
            )
        return as_node

    if len(spec.nodes) == 1:
        return next(iter(spec.nodes))

    last_seen_by_node = sorted(
        (version, node_name)
        for node_name, seen in state.versions_seen.items()
        if node_name in spec.nodes
        for version in seen.values()
    )
    if last_seen_by_node:
        if len(last_seen_by_node) == 1:
            return last_seen_by_node[0][1]
        if last_seen_by_node[-1][0] != last_seen_by_node[-2][0]:
            return last_seen_by_node[-1][1]

    raise InvalidUpdateError(
        (), message="Ambiguous update, specify as_node"
    )


# ── B30F1 增量（2026-12-18 · 状态时间旅行 async 镜像 · 经 saver a* 法 · FR-017）──


async def abulk_update_state(
    spec: GraphSpec,
    checkpointer: Any,
    config: RunConfig | Mapping[str, Any] | None,
    supersteps: Sequence[Sequence[StateUpdate]],
) -> RunConfig:
    """``bulk_update_state`` 的 L2 实现体（FR-028 · 上游 ``main.py:1590`` 同款）。

    * **外层 superstep 顺序链**：第 i 个 superstep 的基准 = 第 i-1 次 ``put``
      返回的 config（首个 = 入参 config）⇒ **N 个 superstep ⇒ N 条新快照**、
      父链逐条接续（上游 ``main.py:1607-1614`` 同款循环）；
    * **静态预校验**（IS-Δ3）：结构 / 类型 / ``as_node`` 存在 / 未知 key /
      ``None+END`` 规则**整批先于循环** ⇒ 静态失败**零写入**；
    * **原子性边界**（IS-Δ4）：单 superstep 内失败 ⇒ 该 superstep 存储零变化；
      **跨 superstep 非原子**（已提交保留 · 上游同款）。
    """
    if checkpointer is None or isinstance(checkpointer, bool):
        raise ValueError(
            "No checkpointer set: update_state() / bulk_update_state() requires "
            "compile(checkpointer=...)"
        )
    coerced = _coerce_supersteps(spec, supersteps)
    current: RunConfig | Mapping[str, Any] | None = config
    route_config: Any = config
    for updates in coerced:
        current = await _aapply_superstep(
            spec, checkpointer, current, updates, route_config=route_config
        )
        route_config = current
    assert isinstance(current, RunConfig)
    return current


async def _aapply_superstep(
    spec: GraphSpec,
    checkpointer: Any,
    base_config: RunConfig | Mapping[str, Any] | None,
    updates: list[StateUpdate],
    *,
    route_config: Any,
) -> RunConfig:
    """应用**一个 superstep**（内层多条目顺序作用于同一 state 副本 · R-Δ4）。

    分派（预校验后）：

    1. ``values=None``（⇒ ``as_node=END`` · 单条目）⇒ **清空任务**（FR-030）；
    2. 单条目 + ``as_node`` 省略 + ``versions_seen`` 为空 + 多节点 ⇒
       **入口点归属**（FR-031 行④ · R-Δ5/F2 · 上游 ``input_channels`` 兜底
       对位 · **单节点兜底优先**——单节点图走路径 3 的既有一档）；
    3. **节点路径**（单 / 多条目）：逐条目 ``_commit_outcome`` + 批量
       ``_merge_writes`` + 一次触发判定。
    """
    run_config = resolve_read_config(base_config)
    explicit_id = checkpoint_id_of(run_config)
    base = await checkpointer.aget_tuple(run_config)
    if base is None:
        if explicit_id:
            raise ValueError(
                f"checkpoint_id {explicit_id!r} does not exist for "
                f"thread_id {run_config.resolved_thread_id()!r}"
            )
        # fresh-thread（FR-031 · R-Δ5）：空基准 · put 用入参 config（无 id ⇒ 首条）
        state = SchedulerState()
        put_config: RunConfig = run_config
    else:
        state = SchedulerState()
        _restore_scheduler(state, base.scheduler)
        _restore_channels(spec, state, base.snapshot.values)
        base_snap_config = getattr(base.snapshot, "config", None) or run_config
        base_id = checkpoint_id_of(base_snap_config)
        if base_id is None:
            raise ValueError("base snapshot has no checkpoint_id")
        put_config = config_for_checkpoint(run_config, base_id)
    state.fanout.clear()

    head = updates[0]
    # ── 路径 1：None+END 清空任务（FR-030 · R-Δ6）
    if head.values is None:
        metadata = _metadata(
            state,
            (),
            tasks=(),
            interrupts=(),
            suspension_kind=None,
            static_ack=None,
        )
        metadata[BRANCH_ANCHOR_KEY] = True
        return await checkpointer.aput(
            put_config,
            values=_sparse_state(spec, state),
            metadata=metadata,
        )

    # ── 路径 2：入口点归属（FR-031 行④ · R-Δ5/F2 · 上游 :1909-1919 对位）
    if (
        len(updates) == 1
        and head.as_node is None
        and len(spec.nodes) > 1
        and not any(
            version
            for seen in state.versions_seen.values()
            for version in seen.values()
        )
    ):
        _apply_input_writes(spec, state, head.values)
        # B28F1 · next 口径含 defer 门控到期集（R-6 · 本路径版本恒零 ⇒ 等价）
        next_nodes = tuple(_pending_next(spec, state))
        metadata = _metadata(
            state,
            next_nodes,
            tasks=(),
            interrupts=(),
            suspension_kind=None,
            static_ack=None,
        )
        metadata[BRANCH_ANCHOR_KEY] = True
        if head.task_id is not None:
            # 入口点归属无节点名 ⇒ as_node 记 None（R-Δ1 口径）
            metadata[TASK_WRITES_KEY] = ((None, head.task_id),)
        return await checkpointer.aput(
            put_config,
            values=_sparse_state(spec, state),
            metadata=metadata,
        )

    # ── 路径 3：节点路径（单 / 多条目 · 顺序 commit + 批量 merge）
    resolved: list[tuple[str, dict[str, tuple[Any, ...]], str | None]] = []
    for index, entry in enumerate(updates):
        node = _resolve_as_node(spec, state, entry.as_node)
        writes = {key: (value,) for key, value in entry.values.items()}
        channels = _run_channels(spec, state)
        gotos, fanout = _evaluate_source_routes(
            spec,
            state,
            node,
            writes,
            channels=channels,
            route_config=route_config,
        )
        outcome = _TaskOutcome(
            writes=writes,
            gotos=(),
            error=None,
            interrupts=(),
            fanout=(),
        )
        _commit_outcome(
            spec,
            state,
            index,
            node,
            outcome,
            task_key=node,
            extra_gotos=gotos,
            extra_fanout=fanout,
        )
        resolved.append((node, writes, entry.task_id))
    if base is None:
        # fresh-thread 节点路径（FR-031 · R-Δ5）：消费入口（START）触发——
        # 否则未消费的入口边会让入口节点重复进 `next`（上游语义：从
        # as_node 的**后继**继续 · use-time-travel.md:104）。入口哨兵版本恒 1
        # （`_source_version`）⇒ 消费后 `version > seen` 不成立 ⇒ 不再触发。
        # ⚠️ 入口点归属（路径 2）**不**消费——那正是「从入口继续」的语义。
        for entry_target in spec.edges.get(_START_MARKER, ()):
            _consume_versions(
                state,
                entry_target,
                [( (_EDGE_SOURCE, _START_MARKER), )],
            )
    ordered = [(node, node, writes) for node, writes, _ in resolved]
    written = _merge_writes(spec, state, ordered)
    _clear_step_end(spec, state, written)
    # B28F1 · next 口径含 defer 门控到期集（R-6 · 回放续跑 defer 节点正确）
    next_nodes = tuple(_pending_next(spec, state))

    metadata = _metadata(
        state,
        next_nodes,
        tasks=(),
        interrupts=(),
        suspension_kind=None,
        static_ack=None,
    )
    metadata[BRANCH_ANCHOR_KEY] = True
    attribution = tuple(
        (node, tid) for node, _, tid in resolved if tid is not None
    )
    if attribution:
        metadata[TASK_WRITES_KEY] = attribution
    return await checkpointer.aput(
        put_config,
        values=_sparse_state(spec, state),
        metadata=metadata,
    )
