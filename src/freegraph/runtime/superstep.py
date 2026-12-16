# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **调度内核（super-step）** —— 属 **B7F1**。

本模块是 freegraph 的**调度内核**：super-step 循环 —— 每轮「判定哪些节点被触发
→ 准备任务 → 执行任务 → 收集写入 → 按通道语义合并写入 → 进入下一轮」。

**契约权威**：``specs/b7f1-superstep-loop/contracts/superstep-contract.md``
（``<!-- authority: yes -->``）⇒ 本模块 MUST NOT 另立一套口径。

**设计要点**（逐条附来源）：

* **四个类型 + 两个入口**（契约 §1）—— :class:`GraphSpec`（手写图规格）·
  :class:`NodeSpec`（节点规格）· :class:`SchedulerState`（调度状态）·
  :class:`SuperStepResult`（单轮结果）· :func:`run_super_step`（单轮入口）·
  :func:`run_super_steps`（多轮入口）；**名字与语义逐字冻结**（跨 feature 契约）；
* **校验在构造时执行**（裁定 32）—— 图规格的**四条显式失败路径**
  （**V-1** 订阅不存在的通道 · **V-2** 边的端点不在节点表 · **V-3** 节点表为空 ·
  **V-8** 条件边字段非空）MUST **即刻**显式失败，MUST NOT 推迟到运行期；
* **版本由调度器维护**（裁定 21 · research **D-01**）—— 版本记在
  :class:`SchedulerState` 里，通道对象 **MUST NOT** 新增版本属性
  （B5F1 的四个只读属性是**冻结面**）；
* **「有值」即算已写过一次**（裁定 21）—— 调度器**第一次**查看某通道时若它
  **已有值**，该通道的写入版本记为 **1** ⇒ 调用方在**跑之前**预置的初始值
  MUST 能触发其订阅者（**初始化写入豁免** · 裁定 31）⇒ 而**跑之后**的直接写入
  **不**进版本推进路径 ⇒ MUST **不**成为触发依据；
* **节点入参复用 B5F2 的稀疏读**（裁定 2 · research **D-08**）—— 入参 =
  :func:`freegraph.runtime.read_channels` 的结果 ⇒「稀疏语义」在**调度层**
  **不可能**漂移；子映射 MUST 按「**通道映射的顺序**」构造（裁定 26）；
* **写入合并走批量路径**（裁定 5 · research **D-07**）—— 每个通道**一次**
  ``Channel.update(values)`` ⇒ 归约型按序归约（**不**后写覆盖先写）；
* **步末只清「本轮未被写入的」路由型通道**（裁定 10 · research **D-05**）——
  「路由型」MUST 以 ``isinstance(channel, EphemeralValue)`` 判定
  ⇒ MUST NOT 用「``reducer is None``」等**启发式**（覆盖型与路由型**都**无归约器）；
* **一轮 super-step 是原子的**（裁定 22 · 裁定 29）—— 本轮任何环节出错 ⇒
  本轮产生的**全部**待写入**不**合并 ⇒ 通道的正式值 MUST 保持**本轮开始前**
  的样子（合并前**快照** → 出错**逐通道回滚** · **不套**归约器）。

**依赖纪律**（FR-022 · L2）：本模块只依赖**标准库**与**同层 / 下层**的既有
模块（``channel`` / ``read`` / ``errors`` / L1 的 ``contracts.errors``）
⇒ **零第三方依赖**；MUST NOT import ``langchain*`` / ``langgraph*`` /
``langsmith`` / ``pydantic`` / ``typing_extensions``；MUST **零出站**、
零文件 I/O、零环境变量读取。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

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


def _trace_payload(value: Any, transform: Callable[[Any], Any] | None) -> Any:
    """返回要记录在 run 上的 payload —— 上游 ``_trace_payload``（``_runnable.py:70-85``）**逐字对位**。

    * ``transform`` 未设 ⇒ **直通**（未挂 policy 的记录与从前逐字节一致）；
    * 已设 ⇒ **总是执行**（与是否 tracing 无关）· **绝不影响执行**：
      processor 抛错 ⇒ 记录**未变换原值** + ``logger.exception``（上游同款）。
    """
    if transform is None:
        return value
    try:
        return transform(value)
    except Exception:
        logger.exception(
            "trace input/output processor raised; recording untransformed payload"
        )
        return value

__all__ = [
    "GraphSpec",
    "InterruptError",
    "InterruptResult",
    "NodeSpec",
    "SchedulerState",
    "SuperStepResult",
    "run_graph",
    "run_super_step",
    "run_super_steps",
]

#: **触发源标识** = **边触发源**（契约 §3.1 · 裁定 3）—— **唯一**的空间。
#:
#: ⚠️ **2026-11-12 · 上游对齐（P1-0-2）**：原先还有「**通道触发源**」空间（``("c", key)``）
#: ⇒ 已**删除**：上游的触发源**恒为边**（``branch:to:<node>`` · 上游
#: ``langgraph/graph/state.py:1531-1532``）⇒ freegraph 改为**纯边触发** ⇒
#: 「节点订阅的通道」**不再**是触发源（``subscribes`` 只决定「读哪些通道」· 上游
#: ``langgraph/graph/state.py:1534``）⇒ **消除**「节点写自己订阅的通道 ⇒ 自触发循环」。
_EDGE_SOURCE = "e"

#: **入口哨兵**的 fan-out 载荷在 ``SchedulerState.fanout`` 里的键（**B8F1**）。
#:
#: ⚠️ **TaskId 从 0 起** ⇒ ⇒ ⇒ ``-1`` **不与**任何真实 TaskId 冲突 ⇒ ⇒ ⇒
#: 它排在 fan-out 任务序的**最前**（``sorted(state.fanout)``）⇒ ⇒ ⇒ 确定性。
_START_FANOUT_ID = -1

#: **终止标记**（契约 §3 · 裁定 6）—— 字符串字面量。
#:
#: ⚠️ **L2 MUST NOT import 门面**（L3 · ARCH-1）⇒ 终止标记 MUST 以**字面量**
#: 判定 ⇒ 门面 ``END`` 的值 MUST 与本字面量**逐字相等**（**可自动核对** ·
#: SC-008 第三子句）。
_TERMINAL_MARKER = "__end__"

#: **入口标记**（门面 ``START`` 的值）—— **不是**合法跳转目标（契约 §3 · V-13）。
#:
#: ⚠️ 同上：以**字面量**判定（L2 MUST NOT import 门面）。
_START_MARKER = "__start__"

#: **保留节点名**（契约 §7 · V-14）—— ``Command.PARENT`` 的值。
#:
#: 图规格里出现该名字的节点 MUST **构造期**显式失败（内置 ``ValueError``）⇒
#: 杜绝「用户自建一个叫 ``__parent__`` 的节点 ⇒ ``Command.PARENT`` 跳到它」的
#: **语义歧义**（宪法原则 VIII 的术语纪律）。
_RESERVED_NODE_NAME = Command.PARENT


@dataclass(frozen=True)
class NodeSpec:
    """**节点规格** —— 「订阅哪些通道 → 读 → 写」。

    **构造签名**（**逐字冻结** · 契约 §1）::

        NodeSpec(
            subscribes: tuple[str, ...],
            run: Callable[
                [dict[str, Any]],
                dict[str, Any] | Command | list[Command | dict[str, Any]],
            ],
        )

    * ``subscribes`` —— 该节点**订阅**的通道 key：**只管「读哪些通道」（入参内容）** ——
      **不**再是触发源（**上游对齐 P1-0-2 · 2026-11-12**：上游的触发源**恒为边**
      · `langgraph/graph/state.py:1531-1532`；节点读的状态通道在 `channels=` · `:1534`
      ⇒ **不参与触发**）⇒ 节点**没有入边** ⇒ **永不执行**。
      （裁定 2 ⇒ MUST NOT 存在「订阅了某通道却读不到它的值」的情形）；
    * ``run`` —— 节点函数（**C5**：``f(state: dict) -> dict``）⇒ MUST 可调用；
      其返回值 MUST 是 ``dict`` / ``Command`` / ``list[Command | dict]`` 之一
      （**B9F1** · FR-001 · 裁定 15 / 21）。

    **校验**（契约 §2.2）MUST **显式失败**，MUST NOT 静默忽略。

    **不可变**（data-model §1）⇒ 构造后**不可**改写。

    ⚠️ **返回类型注解的放宽**（**B9F1** · 裁定 11 / 15 · 协变放宽）：
    B7F1 冻结的注解是 ``Callable[[dict[str, Any]], dict[str, Any]]`` ⇒ 本 feature
    把**接受面**放宽为「``dict`` / ``Command`` / **命令列表**」三形态 ⇒
    **构造签名与名字逐字不变**（参数名 / 顺序 / 种类 / 个数均未动）⇒
    B7F2 / B7F3 / B8F1 / B12F1 **零改动**。
    """

    subscribes: tuple[str, ...]
    run: Callable[
        [dict[str, Any]],
        dict[str, Any] | Command | list[Command | dict[str, Any]],
    ]
    #: **defer 节点标志**（**B28F1** · 2026-12-12 · **加性扩展** · 带缺省第三字段 ·
    #: 位置签名 ``(subscribes, run)`` 逐字不变 · B9F1/B12F1 先例 · data-model §1.1）：
    #: ``True`` ⇒ 该节点**不经普通边常规触发**，仅当「全图静默 ∧ 门控到期」时执行
    #: （契约 ``specs/b28f1-defer-global-finalizer/contracts/defer-gate-contract.md``
    #: §1 I-1/I-2 · 版本门接线 = research R-1）。
    defer: bool = False
    # ── B29F1 节点策略字段（2026-12-12 · **加性扩展** · 带缺省 · 位置签名逐字不变 ·
    #    ``defer`` 先例同款读法 · data-model §1.3 · research R-1）──────────────────
    #: **重试策略序列**（归一后 · 单策略 ⇒ 1-元组 · 上游 ``PregelNode`` 同款归一
    #: ``_read.py:190-193`` · 归一在搬运层 ``_build_spec`` 做 · 载体零逻辑）。
    retry_policy: tuple[RetryPolicy, ...] | None = None
    #: **缓存策略**（含 ``set_node_defaults`` 缺省应用后 · 矩阵 = 仅普通节点）。
    cache_policy: CachePolicy | None = None
    #: **超时策略**（结构性在位 · ⚠️ 本版 compile 拒绝非 ``None``——sync 拒绝语义 ·
    #: 候选 ④ 裁决 A · 计时强制 = B30F1 async 路径承接）。
    timeout: TimeoutPolicy | None = None
    #: **trace 策略**（span 记录层挂钩 · 只变换该节点自身 payload 记录值）。
    trace_policy: TracePolicy | None = None
    #: **错误处理隐藏节点标志**（``__error_handler__{name}`` /
    #: ``__default_error_handler__`` · 路由排除判据 · 上游 ``is_error_handler`` 对位）。
    is_error_handler: bool = False
    #: **错误处理映射**（失败时路由到的 handler 节点名 · ``None`` = 无 ·
    #: 上游 ``error_handler_node`` 对位 · ``node_error_handler_map`` 派生自本字段）。
    error_handler_node: str | None = None

    def __post_init__(self) -> None:
        """构造期校验（裁定 32）—— ``run`` MUST 可调用（契约 §2.2）。"""
        if not callable(self.run):
            raise TypeError(
                f"NodeSpec.run must be callable, got {type(self.run).__name__}"
            )


@dataclass(frozen=True)
class GraphSpec:
    """**手写图规格** —— 纯数据的图定义（**静态**）。

    **构造签名**（**逐字冻结** · 契约 §1）::

        GraphSpec(
            channels: dict[str, Channel],
            nodes: dict[str, NodeSpec],
            edges: dict[str | tuple[str, ...], tuple[str, ...]],
            *,
            conditional_edges: dict[str, Any] = <空映射>,
        )

    * ``channels`` —— 通道映射（状态本体）· MUST 是**可变** ``dict``
      （FR-034 · **MUST NOT** 用 ``MappingProxyType``）⇒ 调用方 MUST 能在其上
      **增补内部通道**（如路由型通道 · 裁定 23）⇒ 调度器 MUST 在**运行期**
      读取它（MUST NOT 在构造时快照）；
    * ``nodes`` —— **保序**的节点表（``dict`` 的插入顺序 == 同轮执行顺序 ·
      FR-013）· MUST **非空**；
    * ``edges`` —— 边表（源节点名 → 目标节点名序列）· 源 / 目标 MUST **都在**
      ``nodes`` 里；
    * ⚠️ **边表的键类型**（**B7F4** · 兼容扩展 · 契约 §2.1）⇒ ``str``
      （**单源边** · 写法**逐字不变**）**或** ``tuple[str, ...]``
      （**多源边** · AND / 屏障）⇒ ⇒ **单源边的既有调用方零改动**；
    * ``conditional_edges`` —— **预留**的「条件边」字段（裁定 25）·
      本轮**恒为空**；**非空 ⇒ 显式失败**（FR-033）· 缺省值 MUST 用
      **工厂语义**实现（``default_factory``）⇒ MUST NOT 用字面可变默认值。

    **校验**（契约 §2.1 / §2.1.1）MUST 在**构造时**执行 ⇒ 即刻显式失败。

    **不可变**（data-model §1）⇒ **字段**不可改写；但 ``channels`` 的**内容**
    仍可被调用方增补（FR-034）。
    """

    channels: dict[str, Channel]
    nodes: dict[str, NodeSpec]
    edges: dict[str | tuple[str, ...], tuple[str, ...]]
    conditional_edges: dict[str, Any] = field(default_factory=dict, kw_only=True)
    interrupt_before: str | Sequence[str] = field(default=(), kw_only=True)
    interrupt_after: str | Sequence[str] = field(default=(), kw_only=True)

    def __post_init__(self) -> None:
        """构造期校验（裁定 32 · 契约 §2.1.1）—— 四条失败路径逐条唯一。"""
        _validate_graph_spec(self)


@dataclass
class SchedulerState:
    """**调度状态** —— 「已消费版本」+ 轮次计数（**由调用方持有**）。

    **构造签名**（**逐字冻结** · 契约 §1）::

        SchedulerState()

    * ``versions_seen`` —— **节点名 → {触发源 → 已消费版本}**；触发源标识 MUST
      用**两个空间**：``("c", 通道 key)`` / ``("e", 源节点名)``
      ⇒ 避免「通道 key 与节点名同名」时互相覆盖（裁定 3）；
    * ``step`` —— **执行轮**计数（**不含**空轮）—— 即 FR-011 的上限计数口径
      ⇒ MUST NOT 与 :attr:`SuperStepResult.steps`（含空轮）混用（裁定 34）；
    * ``channel_versions`` —— **通道 key → 写入版本**（**每通道独立** ·
      research **D-03**）· 通道**成功写入**时 +1（清空**不是**写入 ⇒ 不推进）；
    * ``node_versions`` —— **节点名 → 执行版本**（边触发源的版本）· 节点
      **执行成功**时 +1；
    * ``dynamic_edges`` —— **动态边表**（**B9F1** · 裁定 12 · 澄清轮第 2 次
      **Q5** 发起者拍板）—— **源节点名 → 其最近一次执行的跳转目标序列**
      （**保序** · 去重）⇒ 源节点**再次执行**时**整体替换**（含**空集**）
      ⇒ 旧的 ``goto`` 目标被清空（FR-009 · 裁定 2）。

    ⚠️ **可变**（data-model §1）—— 调用方持有 ⇒ 同一份图规格可**安全跑多次**
    （FR-004 · 裁定 16）⇒ 两个入口的「已消费版本」**不串扰**。

    ⚠️ **带缺省字段的扩展**（**B9F1** · 登记项 **R-3 ①** · 裁定 12）：
    ``dynamic_edges`` 用**工厂语义**实现（``default_factory=dict``）⇒
    MUST NOT 用字面可变默认值（dataclass 会抛 ``ValueError: mutable default``
    · **实测**）⇒ ``SchedulerState()`` 的**构造签名与名字逐字不变**
    ⇒ B7F2 / B7F3 / B8F1 / B12F1 **零改动**（FR-016 · SC-015）。
    """

    versions_seen: dict[str, dict[tuple[str, str], int]] = field(default_factory=dict)
    step: int = 0
    channel_versions: dict[str, int] = field(default_factory=dict)
    node_versions: dict[str, int] = field(default_factory=dict)
    dynamic_edges: dict[str, tuple[str, ...]] = field(default_factory=dict)
    channels: dict[str, Channel] = field(default_factory=dict)
    fanout: dict[TaskId, _FanOut] = field(default_factory=dict)
    #: **B27F1 · T043**（FR-029 · R-10 · I-11 · **加性扩展** · 带缺省 ⇒
    #: ``SchedulerState()`` 构造签名逐字不变 · B9F1 ``dynamic_edges`` 先例
    #: 同款读法）：DeltaChannel 计数器账本 ``{通道名: (updates,
    #: supersteps)}`` —— 上游 ``CheckpointMetadata.counters_since_delta_snapshot``
    #: （``base/__init__.py:63-86``）对位 · 增量规则 = 上游 ``_loop.py:1111-1124``
    #: （s 恒 +1 · u 仅写入轮 +1 · 快照后归零 :1154-1155）。serde = 2 元
    #: list（data-model §1.8 · T019 预登记）。
    delta_counters: dict[str, tuple[int, int]] = field(default_factory=dict)

    def to_checkpoint(self) -> dict[str, Any]:
        """把**调度账本**编码成**纯数据**（**可 JSON 序列化** · C19 ③）。

        **编码**（契约 §3 · **逐字**）：

        * ``versions_seen`` ⇒ ``{节点名: [[kind, ident, 版本], ...]}``
          （⚠️ 它的 key 是**二元组** ⇒ **JSON 不可直接序列化** ⇒ ⇒ 必须用
          **列表**编码 ⇒ ⇒ 还原时还原成 ``{(kind, ident): 版本}``）；
        * ``channel_versions`` / ``node_versions`` ⇒ **原样**（key 全是字符串）；
        * ``dynamic_edges`` ⇒ ``{节点名: [目标, ...]}``（还原时还原成 **tuple**）。

        ⚠️ ``step`` **不落盘** ⇒ 恢复时**重新计数**（``steps`` 是**本 feature
        产出的结果**的口径 · **不是**持久化状态）⇒ ⇒ **零**「跨运行的步数」
        语义 ⇒ ⇒ 零歧义（契约 §3）。
        ⚠️ ``channels`` **不落盘** ⇒ 通道实例由 ``Channel.from_checkpoint``
        **重建**（现成机制）。

        ⚠️ **只增方法 · 不改字段** ⇒ ⇒ ``SchedulerState()`` 的**构造签名
        逐字不变** ⇒ ⇒ B7F1 冻结面**零破坏**（B12F1 的 ``dynamic_edges`` 就是
        这么加的 · 裁定 12 / R-3 ①）⇒ ⇒ 零 L1 改动。
        """
        counters_out = {
            name: [u, s]
            for name, (u, s) in sorted(self.delta_counters.items())
            if (u, s) != (0, 0)
        }
        payload: dict[str, Any] = {
            "versions_seen": {
                node_name: [
                    [kind, ident, version]
                    for (kind, ident), version in sorted(seen.items())
                ]
                for node_name, seen in self.versions_seen.items()
            },
            "channel_versions": dict(self.channel_versions),
            "node_versions": dict(self.node_versions),
            "dynamic_edges": {
                node_name: list(targets)
                for node_name, targets in self.dynamic_edges.items()
            },
            "fanout": encode_fanout(self.fanout),
            # ── B27F1 · T043/T044（F-11 additive · 既有键零改动）──
            # ``delta_channels`` = 账本键（prune 读侧对位 · **恒在**：空表 ⇒
            # verdict False ⇒ prune 放行；非空 ⇒ 跳过）；``delta_counters`` =
            # 非零过滤器（上游 ``_loop.py:1157-1159`` ``non_zero`` 同款）。
            "delta_channels": sorted(self.delta_counters.keys()),
        }
        if counters_out:
            payload["delta_counters"] = counters_out
        return payload

    @classmethod
    def from_checkpoint(cls, data: Mapping[str, Any]) -> "SchedulerState":
        """按**纯数据**重建**调度账本**（契约 §3 · **逐字**）。

        ⚠️ **还原**与 :meth:`to_checkpoint` **严格互逆**：

        * ``versions_seen`` ⇒ ``{节点名: {(kind, ident): 版本}}``；
        * ``dynamic_edges`` ⇒ ``{节点名: (目标, ...)}``（**tuple**）；
        * ``step`` ⇒ **0**（**不落盘** ⇒ 重新计数）。

        ⚠️ **缺项**（``data`` 里没有某个键）⇒ ⇒ 该项取**空** ⇒ ⇒
        **不**抛异常（**纯数据**载荷的宽容解码 ⇒ ⇒ B14F1 的实现面最小）。
        """
        versions_seen: dict[str, dict[tuple[str, str], int]] = {}
        for node_name, entries in (data.get("versions_seen") or {}).items():
            seen: dict[tuple[str, str], int] = {}
            for entry in entries:
                kind, ident, version = entry
                seen[(kind, ident)] = version
            versions_seen[node_name] = seen
        dynamic_edges: dict[str, tuple[str, ...]] = {
            node_name: tuple(targets)
            for node_name, targets in (data.get("dynamic_edges") or {}).items()
        }
        # B27F1 · T043：计数器账本还原（宽容解码 · 2 元 list ⇒ tuple ·
        # 缺项 ⇒ 空 · 纯数据载荷的宽容解码纪律同款）
        delta_counters: dict[str, tuple[int, int]] = {}
        for name, pair in (data.get("delta_counters") or {}).items():
            if isinstance(pair, (list, tuple)) and len(pair) == 2:
                delta_counters[str(name)] = (int(pair[0]), int(pair[1]))
        return cls(
            versions_seen=versions_seen,
            step=0,
            channel_versions=dict(data.get("channel_versions") or {}),
            node_versions=dict(data.get("node_versions") or {}),
            dynamic_edges=dynamic_edges,
            fanout=decode_fanout(data.get("fanout")),
            delta_counters=delta_counters,
        )


@dataclass(frozen=True)
class SuperStepResult:
    """**单轮结果** —— 五阶段产物的**可观测**载体。

    **构造签名**（**逐字冻结** · 契约 §1；**B8F2 起追加 ``tasks``**）::

        SuperStepResult(
            state: dict[str, Any],
            executed: tuple[str, ...],
            node_writes: dict[str, dict[str, tuple[Any, ...]]],
            steps: int,
            tasks: tuple[PregelTask, ...] = (),
        )

    * ``state`` —— 本轮**结束**时的**稀疏**通道状态（合并 + 步末清空之后）；
    * ``executed`` —— 执行过的节点名（**按执行顺序**）· 单轮入口 = 本轮 ·
      多轮入口 = **累计**（跨轮按轮次先后拼接 · 裁定 34）；
    * ``node_writes`` —— **按节点分组**的待写入（节点名 → 通道 key → 值序列）
      · 单轮入口 = 本轮 · 多轮入口 = **累计**（同名节点的同一通道按**轮次先后**
      拼接 · **不**按通道重排）⇒ B8F1 的 fresh 读复用前提（FR-006）；
    * ``steps`` —— **实际迭代轮数**（**含**那次发现「任务集为空」的**空轮**）·
      单轮入口**恒为 1**（裁定 34）；
    * ``tasks`` —— **B8F2 追加**：本轮完成 task 的定格（单轮 = 本轮 · 多轮 =
      累计 · **中断轮不产出**）；缺省 ``()`` ⇒ 既有按关键字构造的调用方零改动。

    **不可变**（data-model §1）。
    """

    state: dict[str, Any]
    executed: tuple[str, ...]
    node_writes: dict[str, dict[str, tuple[Any, ...]]]
    steps: int
    tasks: tuple[PregelTask, ...] = ()


@dataclass(frozen=True, slots=True)
class InterruptResult:
    """**挂起态**的结果对象 —— **B10F1** · 裁定 2（**四个**字段 · **逐字冻结**）。

    **构造签名**（**逐字冻结** · 契约 §5.1）::

        InterruptResult(
            state: dict[str, Any],
            interrupts: tuple[Interrupt, ...],
            executed: tuple[str, ...],
            steps: int,
        )

    * ``state`` —— **合并后**的稀疏状态（**含**中断前已产生的写入）；
    * ``interrupts`` —— 中断集合（= ``exc.args[0]`` · **元组** · 元素 =
      ``Interrupt``）⇒ ⇒ 元素带 ``.value`` 与 ``.id``（C17 · 裁定 1）；
    * ``executed`` —— **已启动过**的节点名（**含**被中断的 · **节点名序** =
      **升序** · 与 :attr:`SuperStepResult.executed` **同排序口径**）；
    * ``steps`` —— **实际跑过的轮数**（**如实计** · **含**被中断的那轮 ·
      **不含**那个「发现没任务了」的**空轮**）⇒ ⚠️ **与**
      :attr:`SuperStepResult.steps`（**含**空轮 · B7F1 冻结面）**计数口径
      「刻意不同」** ⇒ ⇒ 两者**数值不可直接比较**。

    ⚠️ **MUST NOT** 带「待写入」字段（挂起时那些写入**已合并进** ``state``
    ⇒ 语义不明 · 澄清轮 **Q1**）⇒ ⇒ **四字段**（契约 §5.1）。
    ⚠️ ``__interrupt__`` **不进** ``state``（形态污染 · B12F1 裁定 25 ③）。
    ⚠️ **MUST NOT** 改 :attr:`SuperStepResult` 的**字段数**（**四字段** ·
    B12F1 裁定 25 ②）⇒ ⇒ 挂起态**另立**载体（原则 XII ③ · 既有载体已穷举）。
    """

    state: dict[str, Any]
    interrupts: tuple[Interrupt, ...]
    executed: tuple[str, ...]
    steps: int

    def as_result_dict(self) -> dict[str, Any]:
        """把**挂起态**转成**结果字典**（= ``{**state, "__interrupt__": interrupts}``）。

        ⚠️ **键名逐字** = ``"__interrupt__"``（**上游同款** ·
        ``langgraph/_internal/_constants.py:9``）⇒ ⇒ **同一个常量**既是
        **通道名**又是**结果键名**（原则 XI ②）。
        ⚠️ **值 = 元组**（裁定 1 · 偏离登记 **X-1** · 上游 ``invoke()`` 返回
        **list**）⇒ ⇒ freegraph **统一**为**元组**（与 B12F1 的**中断载荷
        形态**一致 ⇒ **同类项同类承载** · 原则 XII ③）。
        ⚠️ **本 feature 独占**「异常 → ``__interrupt__`` 键」的**转成路径**
        （裁定 10）⇒ ⇒ B7F3 **MUST NOT** 另写（承接 **D-3**）。
        """
        return {**self.state, "__interrupt__": self.interrupts}


def _validate_graph_spec(spec: GraphSpec) -> None:
    """**图规格校验**（契约 §2.1 / §2.1.1）—— 四条失败路径逐条唯一。

    * **V-1**（``subscribes`` 含**不存在**的通道 key）⇒ 内置 ``ValueError``；
    * **V-2**（边的**源 / 目标**不在节点表里）⇒ 内置 ``ValueError``；
    * **V-3**（节点表**为空**）⇒ 内置 ``ValueError``；
    * **V-8**（``conditional_edges`` **非空**）⇒ 内置 ``ValueError``。

    ⚠️ **失败信号 MUST 逐条唯一** ⇒ 「同一场景出现两种异常类型」的出现次数
    MUST == **0**（SC-015）。
    """
    for key, channel in spec.channels.items():
        if not isinstance(key, str):
            raise TypeError(f"GraphSpec channel key must be str, got {type(key).__name__}")
        if not isinstance(channel, Channel):
            raise TypeError(
                f"GraphSpec.channels[{key!r}] must be a Channel instance, "
                f"got {type(channel).__name__}"
            )
    if not spec.nodes:
        raise ValueError("GraphSpec.nodes must not be empty (V-3)")
    for name, node in spec.nodes.items():
        if not isinstance(name, str):
            raise TypeError(f"GraphSpec node name must be str, got {type(name).__name__}")
        if name == _RESERVED_NODE_NAME:
            raise ValueError(
                f"GraphSpec node name {name!r} is reserved for Command.PARENT "
                f"(reserved-name check)"
            )
        if not isinstance(node, NodeSpec):
            raise TypeError(
                f"GraphSpec.nodes[{name!r}] must be a NodeSpec instance, "
                f"got {type(node).__name__}"
            )
        for key in node.subscribes:
            if key not in spec.channels:
                raise ValueError(
                    f"Node {name!r} subscribes to unknown channel {key!r} (V-1)"
                )
    # ⚠️ **V-27**（**B8F1** · 契约 §6.2 · data-model §5）：条件边载荷的**五键**
    # 形态 ⇒ **构造期**逐项核对 ⇒ 缺键 / 多键 / 键名不符 ⇒ 内置 ``ValueError``
    # ⇒ ⇒ ⇒ **MUST NOT** 因形态不符而**静默跳过**该条件边。
    # ⚠️ **V-8 已放宽**（**B8F1** · 裁定 14 · 破冻结面 **T-1**）⇒ 该字段**非空**
    # **不再**是构造期失败 ⇒ 本校验只管**形态**，不管**空与非空**。
    if spec.conditional_edges:
        validate_conditional_payload(spec.conditional_edges)
    for source, targets in spec.edges.items():
        # ⚠️ **边键分流**（**B7F4** · 契约 §2.2）：``str`` ⇒ 单源边（既有语义
        # **逐字不变**）· ``tuple`` ⇒ **多源边**（AND / 屏障）· 其它类型 ⇒
        # 内置 ``TypeError``（**FR-021** · 上游同族 · 实测 **E-10**）。
        if isinstance(source, str):
            # ⚠️ **入口哨兵豁免**（2026-11-12 · 上游对齐 P1-0-1）：`__start__` 是**图的入口**
            # （上游 `START` 伪节点 · `langgraph/constants.py:30`；入口边写法
            # `add_edge(START, "a")` · `langgraph/graph/state.py:321`）⇒ 它**不必**是节点表里的
            # 一个节点 ⇒ 但**必须**是**合法的边源**（否则图无法起跑）。
            if source not in spec.nodes and source != _START_MARKER:
                raise ValueError(f"Edge source {source!r} is not in the node table (V-2)")
            for target in targets:
                if target not in spec.nodes:
                    raise ValueError(
                        f"Edge target {target!r} is not in the node table (V-2)"
                    )
            continue
        if isinstance(source, tuple):
            _validate_multisource_edge(source, targets, spec)
            continue
        raise TypeError(
            f"GraphSpec edge key must be a str or a tuple of str, "
            f"got {type(source).__name__}"
        )
    # ── B13F1 · 静态断点字段归一 / 校验（V-22…V-25 · 单一入口）──
    # ⚠️ 先完成节点表 / 边表校验，再展开 ``"*"`` 与做 V-25（未知节点）。
    object.__setattr__(
        spec,
        "interrupt_before",
        normalize_static_points(spec.interrupt_before, spec.nodes, "interrupt_before"),
    )
    object.__setattr__(
        spec,
        "interrupt_after",
        normalize_static_points(spec.interrupt_after, spec.nodes, "interrupt_after"),
    )


def _reject_static_points_for_low_level(spec: GraphSpec) -> None:
    """**V-26** —— 静态断点只在图级 ``run_graph`` 生效。"""
    if spec.interrupt_before or spec.interrupt_after:
        raise ValueError(
            "静态断点只在图级 run_graph 生效；"
            "run_super_step / run_super_steps 不支持静态断点 (V-26)"
        )


def _validate_multisource_edge(
    source: tuple[str, ...],
    targets: tuple[str, ...],
    spec: GraphSpec,
) -> None:
    """**多源边**的校验（契约 §2.2 · **V-16** 形态 + **V-2** 语义）。

    ⚠️ **校验的优先级**（澄清轮 **C-Q15**）：**形态校验（`V-16`）MUST 先于缺源 /
    缺目标校验（`V-2`）** ⇒ ⇒ 元组同时命中两者时（典型 = 元组含 `__start__`）
    ⇒ **归 `V-16`** ⇒ ⇒ 失败信号仍是内置 `ValueError`（**零新增错误类型**）
    ⇒ ⇒ 差异**只在错误消息**。

    * **V-16**（形态）：元组**非空** · **不含** `__start__` · 目标**恰为一个** ·
      目标 **MUST NOT** 为 `__end__`（**X-04** · 上游静默 no-op · 比上游**更严**）；
    * **V-2**（语义）：**每个**源 MUST 在节点表里（**点名全部**缺失者）·
      **目标** MUST 在节点表里（**点名该目标**）。
    """
    # ── V-16（形态校验 · MUST 先于 V-2）──
    if not source:
        raise ValueError(
            f"Multi-source edge {source!r} must have at least one source (V-16)"
        )
    if _START_MARKER in source:
        raise ValueError(
            f"Multi-source edge {source!r} must not contain the entry marker "
            f"{_START_MARKER!r} (V-16)"
        )
    if len(targets) != 1:
        raise ValueError(
            f"Multi-source edge {source!r} must have exactly one target, "
            f"got {len(targets)} (V-16)"
        )
    target = targets[0]
    if target == _TERMINAL_MARKER:
        raise ValueError(
            f"Multi-source edge {source!r} must not target the terminal marker "
            f"{_TERMINAL_MARKER!r} (V-16)"
        )
    # ── V-2（语义校验族 · 缺源 / 缺目标）──
    missing = [name for name in source if name not in spec.nodes]
    if missing:
        raise ValueError(
            f"Multi-source edge {source!r} has sources not in the node table: "
            f"{missing!r} (V-2)"
        )
    if target not in spec.nodes:
        raise ValueError(
            f"Multi-source edge target {target!r} is not in the node table (V-2)"
        )


def _source_version(state: SchedulerState, ident: str) -> int:
    """一个**边触发源**的版本 = **源节点的执行版本**（每执行成功一次 +1）。

    ⚠️ **入口哨兵**（``__start__``）的版本**恒为 1** —— 它对应上游「入口边只写过一次」
    （上游 ``START`` 常量 · ``langgraph/constants.py:30``；入口边的写法
    ``add_edge(START, "a")`` · ``langgraph/graph/state.py:321``）⇒ 入口节点**只在第 1 轮**
    被触发一次（与上游同款）。
    """
    if ident == _START_MARKER:
        return 1
    return state.node_versions.get(ident, 0)


def _run_channels(spec: GraphSpec, state: SchedulerState) -> dict[str, Channel]:
    """返回**本次运行**使用的通道实例映射（**上游同款** · 2026-11-12 P2-b）。

    ⚠️ **上游模型**（``langgraph/pregel/_checkpoint.py:229-277`` 的
    ``channels_from_checkpoint``）：图规格里的通道是**规格**；**每次运行**从规格**新建**一份
    实例（``channels/base.py:60-65`` 的 ``from_checkpoint``）⇒ 同一张图规格**可并发跑多次**
    而**互不干扰**（多会话隔离 · 上游同款）。

    ⇒ freegraph 的等价落点：**运行期实例由**调度状态**持有**（``SchedulerState.channels``）
    ⇒ **每个调度状态 = 一次运行** ⇒ 不同调度状态之间**完全隔离**
    ⇒ 与 B7F1 的「调度状态**由调用方持有**」（裁定 16）**同源**。
    """
    instances = state.channels
    for key, template in spec.channels.items():
        if key not in instances:
            instances[key] = template.from_checkpoint(template.checkpoint())
    return instances


def _edge_sources(source: str | tuple[str, ...]) -> tuple[str, ...]:
    """一条边的**源节点名序列**（契约 §2.3 · research **DR-4**）。

    * ``str`` ⇒ ``(source,)``（**单源**）；
    * ``tuple`` ⇒ **去重保序**（``("a", "a")`` ⇒ ``("a",)`` ⇒ 等价**单源口径**）⇒
      **不报错**（**上游同款** · 上游 ``NamedBarrierValue(str, set(starts))`` 天然去重）。

    ⚠️ **规范化发生在「触发源枚举」期** ⇒ **不改写**用户的 ``edges``
    ⇒ ``GraphSpec`` 的**字段不可改写**口径（data-model §1）**零破**。
    """
    if isinstance(source, str):
        return (source,)
    sources: list[str] = []
    for item in source:
        if item not in sources:
            sources.append(item)
    return tuple(sources)


def _trigger_groups(
    spec: GraphSpec,
    state: SchedulerState,
    node_name: str,
    node: NodeSpec,
) -> list[tuple[tuple[str, str], ...]]:
    """枚举一个节点的**全部触发源组**（契约 §3.1 · research **DR-3**）。

    * **组** = ``tuple[边触发源, ...]``（成员的元组）⇒ **零新增类型**；
    * **每条入边一个组**（**不是**「每个源一个组」）；
    * **静态边与动态边同处「边」空间**（裁定 1 · FR-002）⇒ 两者**叠加**（FR-008）；
    * **去重**：按**成员集合**（``frozenset``）去重（**保序** ⇒ 先出现者胜出）⇒
      同成员的两条边合成**一组**（research **DR-3**）⇒ ⇒ 与上游「按**节点**去重」
      **同款**（实测 **E-11** · ``_algo.py:476-482``）。

    ⚠️ **动态边的存在性**由**动态边表**决定（源节点 → 其**最近一次执行**给出的
    跳转目标）⇒ 源节点再次执行且**不**给 ``goto`` ⇒ 旧目标**从本枚举中消失**
    ⇒ 该目标**不再**被触发（FR-009 · 裁定 2）⇒ ⇒ **动态边恒为单元素组**
    （**H-3** · B9F1 → B7F4）。
    """
    suppressed: set[tuple[str, str]] = {
        (fanout.producer, task.target)
        for fanout in state.fanout.values()
        if fanout.suppresses_static
        for task in fanout.tasks
    }
    groups: list[tuple[tuple[str, str], ...]] = []
    for source, targets in spec.edges.items():
        if node_name in targets:
            # 载体 B 的抑制只作用于单元素静态边组（多源屏障组不抑制）。
            if isinstance(source, str) and (source, node_name) in suppressed:
                continue
            groups.append(tuple((_EDGE_SOURCE, name) for name in _edge_sources(source)))
    for source, targets in state.dynamic_edges.items():
        if node_name in targets:
            groups.append(((_EDGE_SOURCE, source),))
    deduplicated: list[tuple[tuple[str, str], ...]] = []
    seen_members: set[frozenset[tuple[str, str]]] = set()
    for group in groups:
        members = frozenset(group)
        if members in seen_members:
            continue
        seen_members.add(members)
        deduplicated.append(group)
    return deduplicated


def _satisfied_groups(
    state: SchedulerState,
    node_name: str,
    groups: list[tuple[tuple[str, str], ...]],
) -> list[tuple[tuple[str, str], ...]]:
    """**已满足的组**（契约 §3.2 · research **DR-2**）。

    判定式（**逐字**）::

        ∃ 组 g ∈ groups(N) : ∀ s ∈ g : version(s) > seen(N)[s]

    * **组内全**（AND / 屏障）· **组间任一**（**上游同款** · 实测 **E-3 / E-4**）；
    * **单源口径的退化**：单源边的组是**单元素** ⇒ 上式**逐字退化**为 B7F1 的旧判定式
      「∃ 触发源 s ∈ sources(N) : version(s) > seen(N)[s]」⇒ **既有行为零变化**；
    * **判定与记账共用同一判据**（research **DR-2**）⇒ **不可能漂移**。

    ⚠️ **「无「有值」合取项」**：边触发源**没有**「值」概念（沿用 B7F1 契约 §3.2）⇒
    判定式**只有**版本比较。
    """
    seen = state.versions_seen.get(node_name, {})
    satisfied: list[tuple[tuple[str, str], ...]] = []
    for group in groups:
        if all(
            _source_version(state, ident) > seen.get((kind, ident), 0)
            for kind, ident in group
        ):
            satisfied.append(group)
    return satisfied



def _trace_triggers_from_satisfied(
    satisfied: list[tuple[tuple[str, str], ...]],
) -> tuple[tuple[Any, ...], ...]:
    """把已满足组并集转换为确定性 ``triggers``（标准项 index = -1）。"""
    members: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for group in satisfied:
        for member in group:
            if member in seen:
                continue
            seen.add(member)
            members.append(member)

    def _key(item: tuple[str, str]) -> tuple[str, str, int]:
        kind, source = item
        return kind, source, -1

    return tuple((kind, source) for kind, source in sorted(members, key=_key))


def _trace_barrier_groups(
    satisfied: list[tuple[tuple[str, str], ...]],
) -> tuple[tuple[str, ...], ...]:
    """取已满足的多源组（成员数 > 1），每组转为源节点名元组。"""
    groups: list[tuple[str, ...]] = []
    for group in satisfied:
        if len(group) <= 1:
            continue
        groups.append(tuple(source for _kind, source in group))
    return tuple(sorted(groups))


def _is_triggered(
    spec: GraphSpec,
    state: SchedulerState,
    node_name: str,
    node: NodeSpec,
    groups: list[tuple[tuple[str, str], ...]],
) -> bool:
    """判定一个节点本轮**是否被触发**（契约 §3.2 · 裁定 28）。

    判定式（**逐字**）::

        ∃ 组 g ∈ groups(N) : ∀ s ∈ g : version(s) > seen(N)[s]

    * **触发源恒为边**（**上游对齐 P1-0-2 · 2026-11-12**）：判定式 = ``version > seen``
      ⇒ 边触发源**无「值」概念**（源节点的执行版本本身即「发生过执行」的信号）。
      ⚠️ 原先还有「通道触发源」空间（``("c", key)``）⇒ **已删除**（上游同款 ·
      `langgraph/graph/state.py:1531-1532`）⇒ 节点**订阅**的通道**不再**是触发源
      ⇒ 「节点写自己订阅的通道」**不再**自触发。
    """
    return bool(_satisfied_groups(state, node_name, groups))


def _determine_triggers(spec: GraphSpec, state: SchedulerState) -> list[str]:
    """**触发判定**（阶段 ①）⇒ 被触发的节点名（**按节点名序**）。

    ⚠️ 调度器 MUST NOT 重排节点表（FR-013）⇒ 触发集合 MUST 按**节点名序**
    产出（契约 §4）。
    """
    triggered: list[str] = []
    for node_name, node in spec.nodes.items():
        # ── B28F1 · defer 节点排除出**常规**触发（契约 I-1 · 版本门 R-1）──
        # defer 节点仅经「静默 ∧ 门控到期」放行（_defer_gate_due）或
        # Send / fanout 直触发（_run_round 的 fan-out 路径 · 零改动承载）。
        # 无 defer 节点的图 ⇒ 本分支恒不命中 ⇒ 行为逐字不变。
        if node.defer:
            continue
        groups = _trigger_groups(spec, state, node_name, node)
        if _is_triggered(spec, state, node_name, node, groups):
            triggered.append(node_name)
    # ⚠️ **上游同款**（2026-11-12 · P2-c）：上游把候选节点**按名字排序**
    # （``langgraph/pregel/_algo.py:482`` 的 ``sorted(triggered_nodes)``）⇒
    # 同轮的执行顺序与**同通道的写入顺序**都随之按**节点名**排列
    # （``_algo.py:256`` 的 ``sorted(tasks, key=task_path_str(...))`` ⇒ PULL 路径
    # 即 ``("__pregel_pull", <节点名>)``）⇒ **差分测试**才可能逐项相等。
    # ⇒ 原「节点表（声明）顺序」的承诺（FR-013 · 裁定 9）**已被取代**。
    triggered.sort()
    return triggered


def _defer_gate_due(spec: GraphSpec, state: SchedulerState) -> list[str]:
    """**defer 门控到期判定**（**B28F1** · 契约 §2 · 版本门接线 = research R-1）。

    判定式（**唯一口径** · 复用 B7F1/B7F4 既有两函数 · **零第二套谓词**）::

        GateDue(n) ≡ NodeSpec[n].defer ∧ Satisfied(n) ≠ []

    ``Satisfied(n)`` = ``_satisfied_groups(state, n, _trigger_groups(...))``
    —— **触发组满足** = 某入边源自该节点上次消费后**已执行**（版本账本承载 ·
    上游「branch 通道已写入」的行为等价物 · 契约 §3 等价映射）。

    ⚠️ **调用方 MUST 保证静默前提**（常规触发集为空 ∧ fanout 为空 —— 与
    :func:`_finish_phase` 的静默检测**同一判据**）；本函数**不**复查静默。

    返回 = 到期的 defer 节点（**节点名序升序** · 与 :func:`_determine_triggers`
    同排序口径 · I-12）。**无 defer 节点的图恒返空列表**（行为逐字不变）。
    """
    due: list[str] = []
    for node_name, node in spec.nodes.items():
        if not node.defer:
            continue
        groups = _trigger_groups(spec, state, node_name, node)
        if _satisfied_groups(state, node_name, groups):
            due.append(node_name)
    due.sort()
    return due


def _pending_next(spec: GraphSpec, state: SchedulerState) -> list[str]:
    """**checkpoint 的 next 口径**（**B28F1** · research R-6 · 上游同款）。

    = 常规触发集；**空 ∧ fanout 空** ⇒ **追加** defer 门控到期集 —— 上游
    ``snapshot.next`` 含「已触发但被 defer 门推迟」的节点（实测 E11 ·
    ``next == ('d',)``）⇒ resume / time-travel 回放才能正确续跑 defer 节点。

    **无 defer 节点的图与** :func:`_determine_triggers` **逐字等价**（到期集
    恒空）⇒ B10F1/B13F1/B14F1/B16F1 的 checkpoint 断言零回退（I-11）。
    """
    triggered = _determine_triggers(spec, state)
    if triggered or state.fanout:
        return triggered
    return _defer_gate_due(spec, state)


def _consume_versions(
    state: SchedulerState,
    node_name: str,
    groups: list[tuple[tuple[str, str], ...]],
) -> None:
    """**消费**一个节点的**已满足的组**的当前版本（阶段 ② · 裁定 16 · T056）。

    * 节点被**准备执行**时 ⇒ ``seen(N)[s] = version(s)``（**对已满足的组的
      全部成员** · **逐源各一条**）；
    * ⇒ **同一版本的同一触发源 MUST NOT 重复触发同一节点**（FR-004）；
    * ⇒ 一个触发源的推进 MUST **不**掩盖另一个触发源的推进（FR-003 · SC-003）。

    ⚠️ **范围 = 只消费「已满足的组」**（契约 §3.3 · research **DR-2 / DR-11**）⇒
    **未满足的组不记账** ⇒ 屏障**后来齐了仍能再次触发**（**上游同款** · 实测 **E-5**）
    ⇒ ⇒ **单源口径的等价性**：单源组的「已满足」⟺ ``version > seen`` ⇒ 记账后
    ``seen = version``；**未满足** ⇒ ``version ≤ seen`` ⇒ 版本**只增不减** ⇒
    ``version == seen`` ⇒ 旧口径的「记 ``seen = version``」是**同值记账**
    ⇒ **可观察行为零变化** ⇒ **既有断言一条不删**。

    ⚠️ **消费时点 = plan（任务准备）阶段** —— 与上游的 apply 阶段**不同**
    ⇒ 登记为 **DR-1**（已知边界 · 只登记 · 不改判据）。
    """
    seen = state.versions_seen.setdefault(node_name, {})
    for group in groups:
        for kind, ident in group:
            seen[(kind, ident)] = _source_version(state, ident)


def _node_input(
    spec: GraphSpec, state: SchedulerState, node: NodeSpec
) -> dict[str, Any]:
    """构造一个节点的**入参**（阶段 ② · FR-008 · 裁定 2 · 裁定 26）。

    * 入参 MUST 由 **B5F2 的稀疏读原语**产出 ⇒ 复用
      :func:`freegraph.runtime.read_channels`（MUST NOT 在调度层另写一份）；
    * 子映射 MUST 按「**通道映射的顺序**」构造（**不是**订阅声明的顺序）
      ⇒ 入参的 key 顺序与**整张状态表**的 key 顺序**天然一致**；
    * 结果只含「订阅集 ∩ 有值集」⇒ **无值通道的 key MUST NOT** 出现在入参中
      （**C4**）。
    """
    channels = _run_channels(spec, state)
    subset = {
        key: channel for key, channel in channels.items() if key in node.subscribes
    }
    return with_context(read_channels(subset))


def _normalize_node_result(
    result: Any,
    node_names: Container[str],
    producer: str,
) -> dict[str, Any]:
    """**归一**节点返回值 —— 合法形态 → **一种内部形状**（契约 §2 · B11F1）。

    内部形状 = ``{"writes": ..., "gotos": ..., "fanout": ...}``。
    ``fanout`` 的元素是 :class:`_FanOutTask`（载体 A = ``suppresses_static=False`` ·
    载体 B = ``True``）。其余两键与 B9F1 的既有口径逐字一致。
    """
    if result is None:
        return {"writes": {}, "gotos": (), "fanout": ()}
    if isinstance(result, Send):
        return {
            "writes": {},
            "gotos": (),
            "fanout": make_fanout(
                producer, [result], node_names, suppresses_static=True
            ),
        }
    if isinstance(result, dict):
        return {
            "writes": {key: (value,) for key, value in result.items()},
            "gotos": (),
            "fanout": (),
        }
    if isinstance(result, Command):
        return _normalize_command(result, node_names, producer)
    if isinstance(result, (list, tuple)):
        if result and all(isinstance(item, Send) for item in result):
            return {
                "writes": {},
                "gotos": (),
                "fanout": make_fanout(
                    producer, result, node_names, suppresses_static=True
                ),
            }
        if isinstance(result, tuple):
            raise TypeError(
                "Node result tuple must contain only Send objects, "
                f"got {result!r} (V-15)"
            )
        return _normalize_command_list(result, node_names, producer)
    raise TypeError(
        f"Node result must be a dict, a Command, a Send, a list of them "
        f"or a tuple of Send, got {type(result).__name__} (V-9)"
    )


def _normalize_command(
    command: Command,
    node_names: Container[str],
    producer: str,
) -> dict[str, Any]:
    """**归一**单条命令（契约 §2 · FR-003 · FR-004 · FR-010）。"""
    if command.graph == Command.PARENT:
        # ── B9F1 增量 · T050（裁定 29 · X-5 · 拆分而不删）：**根/子分支统一**
        # —— **无条件**抬 ``ParentCommand``（上游 ``graph/state.py:1761-1762``
        # 对位 · 2026-12-15 重核）：**有父帧**（本任务为子图 wrapper）⇒ 父图
        # 任务执行现场认领投递（T051 · research D-11 · 上游
        # ``pregel/_retry.py:618-632`` 同构）；**无父帧**（根语境）⇒ 冒泡至
        # 调用方（上游 P10 对位 · ``args[0]`` = 原 ``Command``）。
        # ⚠️ 原 V-14 根分支（``NotImplementedError`` · 「语义兑现归 B9F1」文案）
        # **退役** —— X-5 破冻结面（登记项 R-10 · 追认阻断合入 · 发起者论据：
        # ① 子图已交付后 ``NotImplementedError`` 是假信号；② v1.0 圆满定义③
        # 「可调用的钩子」⇒ 用户应用 = 调用方）。不 catch 的用户照样显式失败
        # （⊂ FreegraphError · 「显式失败优于静默」不破）。
        # ⚠️ ``graph=<任意非 PARENT 字符串>`` **不走本分支** —— 上游只检查
        # PARENT 哨兵（实现轮探针订正 2026-12-15 · F1 裁定更新 A）：忽略槽位 ·
        # 图内生效（下方正常归一路径）。
        # ⚠️ ``goto="__parent__"``（V-14-goto · ``_parse_goto_targets``）**一字
        # 不动**（裁定 30）。──
        raise ParentCommand(command)
    update = command.update
    if update is None:
        writes: dict[str, tuple[Any, ...]] = {}
    elif isinstance(update, dict):
        writes = {key: (value,) for key, value in update.items()}
    elif isinstance(update, (list, tuple)) and all(
        isinstance(item, tuple) and len(item) == 2 and isinstance(item[0], str)
        for item in update
    ):
        writes = {key: (value,) for key, value in update}
    else:
        raise TypeError(
            f"Command.update must be a dict or None, got {type(update).__name__} (V-11)"
        )
    gotos, fanout = _parse_goto_targets(command.goto, node_names, producer)
    return {"writes": writes, "gotos": gotos, "fanout": fanout}


def _normalize_command_list(
    commands: list[Any],
    node_names: Container[str],
    producer: str,
) -> dict[str, Any]:
    """**归一**命令列表（契约 §2 · FR-001 · FR-004 · 裁定 15）。"""
    if not commands:
        raise TypeError(
            "Node result must be a dict, a Command or a list of them, "
            "got an empty list (V-9)"
        )
    writes: dict[str, tuple[Any, ...]] = {}
    gotos: list[str] = []
    fanout: list[_FanOutTask] = []
    # ── B9F1 增量 · T054（裁定 32 · Q6 = A · X-7 · 拆分而不删）：PARENT 命令
    # **不中断**列表归一 —— 记录**首条** PARENT（投递由认领钩子承载 · T051），
    # 其余元素**照常归一**（兄弟各自生效 = 裁定 15「列表按序依次生效」的自然
    # 延伸）。上游「遇 PARENT 即 raise · 兄弟丢弃」怪癖**不照抄**（P7 探针 ·
    # ``_write.py:123`` 自证）⇒ 兄弟部分写入随异常实例带出（**实例属性** ·
    # L1 类零改动 · 异常对象同一性保持）⇒ 认领钩子保留为本任务结果
    # （本轮合并 · FR-012 限定注记：控制流信号 ≠ 错误轮）。──
    parent_cmd: Command | None = None
    for element in commands:
        if isinstance(element, Send):
            raise TypeError(
                "Command list elements must be a Command or a dict, "
                f"got Send (V-10)"
            )
        if isinstance(element, Command):
            if element.graph == Command.PARENT:
                if parent_cmd is None:
                    parent_cmd = element
                continue
            part = _normalize_command(element, node_names, producer)
        elif isinstance(element, dict):
            part = {
                "writes": {key: (value,) for key, value in element.items()},
                "gotos": (),
                "fanout": (),
            }
        else:
            raise TypeError(
                f"Command list elements must be a Command or a dict, "
                f"got {type(element).__name__} (V-10)"
            )
        for key, values in part["writes"].items():
            writes[key] = writes.get(key, ()) + tuple(values)
        for target in part["gotos"]:
            if target not in gotos:
                gotos.append(target)
        fanout.extend(part["fanout"])
    if parent_cmd is not None:
        exc = ParentCommand(parent_cmd)
        exc.__freegraph_partial__ = {  # noqa: SLF001 —— 实例属性载体（见上注）
            "writes": writes,
            "gotos": tuple(gotos),
            "fanout": tuple(fanout),
        }
        raise exc
    return {"writes": writes, "gotos": tuple(gotos), "fanout": tuple(fanout)}


def _synthesize_claimed_command(
    spec: GraphSpec,
    producer: str,
    command: Command,
) -> dict[str, Any]:
    """**认领合成** —— 被认领的 PARENT 命令 ⇒ 本任务的归一结果（B9F1 增量 ·
    T051 · research D-11 · 上游 ``pregel/_retry.py:618-632`` 认领对位）。

    * ``update`` ⇒ **与 ``_normalize_command`` 同形**的待写入（C6 校验在
      **合并处**天然适用 ⇒ 跨图未知 key 同信号 ``InvalidUpdateError`` ·
      FR-029 / D-15 **零新增校验代码**）；
    * ``goto`` ⇒ ``_parse_goto_targets``（**父图**节点表 · V-13 校验同形 ⇒
      未知父图目标显式失败 · 与图内判据一致）；
    * producer = **载体节点名** ⇒ stream 父 ns updates 信封键（P4 对位）与
      动态边登记同源（「下一轮」同款 · P2 对位）。

    ⚠️ **W1 红线**：本函数零 ns 装配（ns 载体复用 B27F1 ``_ns.py`` 装配式 ·
    认领发生在父图任务执行现场 ⇒ ns 现场由既有 ``bind_task_ns`` 承载）。
    """
    update = command.update
    if update is None:
        writes: dict[str, tuple[Any, ...]] = {}
    elif isinstance(update, dict):
        writes = {key: (value,) for key, value in update.items()}
    elif isinstance(update, (list, tuple)) and all(
        isinstance(item, tuple) and len(item) == 2 and isinstance(item[0], str)
        for item in update
    ):
        writes = {key: (value,) for key, value in update}
    else:
        raise TypeError(
            f"Command.update must be a dict or None, got {type(update).__name__} (V-11)"
        )
    gotos, fanout = _parse_goto_targets(command.goto, spec.nodes, producer)
    return {"writes": writes, "gotos": gotos, "fanout": fanout}


def _parse_goto_targets(
    goto: Any,
    node_names: Container[str],
    producer: str,
) -> tuple[tuple[str, ...], tuple[_FanOutTask, ...]]:
    """**解析** ``Command.goto`` ⇒ ``(跳转目标, fan-out 任务)``（契约 §3 · B11F1）。"""
    if goto is None:
        return (), ()
    if isinstance(goto, Send):
        tasks = make_fanout(producer, [goto], node_names, suppresses_static=False)
        return (), tasks
    if isinstance(goto, str):
        return _parse_goto_target(goto, node_names), ()
    if isinstance(goto, Sequence):
        items = list(goto)
        for item in items:
            if not isinstance(item, (str, Send)):
                raise TypeError(
                    f"Command.goto sequence items must be str or Send, "
                    f"got {type(item).__name__} (V-12)"
                )
        targets: list[str] = []
        sends: list[Any] = []
        for item in items:
            if isinstance(item, str):
                for target in _parse_goto_target(item, node_names):
                    if target not in targets:
                        targets.append(target)
            else:
                # ⚠️ 2026-12-04 修复（FR-028 · §C.1）：**一次性**归一全部 Send
                # ⇒ send_index 在载荷内 0 起连续编号（旧实现逐元素调用
                # make_fanout ⇒ 每个 Send 的 index 都是 0）。
                sends.append(item)
        tasks = (
            make_fanout(producer, sends, node_names, suppresses_static=False)
            if sends
            else ()
        )
        return tuple(targets), tasks
    raise TypeError(
        f"Command.goto must be a str, Send or a sequence of them, "
        f"got {type(goto).__name__} (V-12)"
    )


def _parse_goto_target(
    target: str,
    node_names: Container[str],
) -> tuple[str, ...]:
    """**解析**单个跳转目标（契约 §3 · FR-007 · V-13 / V-14）。

    * ``Command.PARENT`` ⇒ 内置 ``NotImplementedError``（**V-14**）；
    * 终止标记 ⇒ **无跳转**（该位不产生动作）；
    * 空串 / ``START`` / 不在节点表 ⇒ 内置 ``ValueError``（**V-13** ·
      **点名目标**）。
    """
    if target == _RESERVED_NODE_NAME:
        # ⚠️ **2026-12-15 B27F1 增量（T036 · F2 · 拆分而不删）**：过期文案
        # 「子图属 v2 能力（跨层传播归 C26 · v2）」修正（v2 已取消）——
        # 判词本体（NotImplementedError · V-14 标签）不变；goto 语义兑现
        # = 步 23 B9F1（X-2 · 本步仅 graph=PARENT 载体化 · goto 路径不越界）。
        raise NotImplementedError(
            "Command.goto target '__parent__' (Command.PARENT) is not supported "
            "in this version: Command.PARENT 语义兑现归 B9F1（步 23 · "
            "goto 路径不在 B27F1 载体面内）(V-14)"
        )
    if target == _TERMINAL_MARKER:
        return ()
    if not target or target == _START_MARKER or target not in node_names:
        raise ValueError(
            f"Command.goto target {target!r} is not a node in the graph (V-13)"
        )
    return (target,)


def _execute_node_pure(
    spec: GraphSpec,
    node_name: str,
    node: NodeSpec,
    node_input: Any,
) -> dict[str, Any]:
    """**纯执行**一个节点（阶段 ③ · FR-009 · 执行期零共享状态写）。"""
    result = node.run(node_input)
    return _normalize_node_result(result, spec.nodes, node_name)


def _execute_node_pure_with_raw(
    spec: GraphSpec,
    node_name: str,
    node: NodeSpec,
    node_input: Any,
) -> tuple[dict[str, Any], Any]:
    """纯执行并同时返回 ``(normalized, raw)``（B19F1 记录专用）。"""
    raw = node.run(node_input)
    return _normalize_node_result(raw, spec.nodes, node_name), raw


def _commit_outcome(
    spec: GraphSpec,
    state: SchedulerState,
    task_id: TaskId,
    target: str,
    outcome: _TaskOutcome,
    *,
    task_key: str,
    extra_gotos: tuple[str, ...] = (),
    extra_fanout: tuple[Any, ...] = (),
) -> None:
    """把一个**成功完成**的任务结果**落回**调度状态（阶段 ③′ · TaskId 序）。

    ⚠️ **条件边目标与同轮 ``Command.goto`` 目标取并集**（**去重保序** · 裁定 13
    · FR-031）⇒ ⇒ ⇒ ``extra_gotos`` 是**路由**求值出的目标 ⇒ ⇒ ⇒ 顺序
    **不可观察**（同轮执行顺序 = **节点名序**）⇒ ⇒ ⇒ 只需**确定性**即可。

    ⚠️ ``task_key``（2026-12-04 delta · FR-028）—— **本任务**的持久化
    ``task_id``（标准任务 = 节点名；fan-out 任务 = ``f"{节点名}:{TaskId}"``）
    ⇒ 存入 ``_FanOut.producer_task_id``，供**下一轮**的 fan-out 描述符**直接
    读取**（**MUST NOT** 仅凭 ``producer`` 节点名 + TaskId 重新推导）。
    """
    gotos = _merge_gotos(outcome.gotos, extra_gotos)
    state.dynamic_edges[target] = gotos
    state.node_versions[target] = state.node_versions.get(target, 0) + 1
    if outcome.fanout or extra_fanout:
        # ⚠️ **整个 producer 结果**上统一重编号 send_index（0..N-1 · FR-028 ·
        # 命令列表里多条 Command 各自从 0 起 ⇒ 聚合后必须整体重编号）。
        tasks = renumber_fanout(tuple(outcome.fanout) + tuple(extra_fanout))
        suppresses = all(task.suppresses_static for task in tasks)
        state.fanout[task_id] = _FanOut(
            producer=target,
            tasks=tasks,
            suppresses_static=suppresses,
            producer_task_id=task_key,
        )
        if suppresses:
            # 载体 B：把「产生者 → 目标」的单元素静态边版本消费掉
            # ⇒ 下一轮不会再用标准入参补跑（Send 胜出）。
            # ⚠️ 多源屏障组不抑制 ⇒ 存在屏障组时**不**消费（让屏障照常触发）。
            barrier = any(
                isinstance(source, tuple)
                and target in source
                and any(task.target in targets for task in tasks)
                for source, targets in spec.edges.items()
            )
            if not barrier:
                edge_targets = spec.edges.get(target)
                if isinstance(edge_targets, tuple):
                    for task in tasks:
                        if task.target in edge_targets:
                            state.versions_seen.setdefault(task.target, {})[
                                (_EDGE_SOURCE, target)
                            ] = state.node_versions.get(target, 0)


def _merge_gotos(
    gotos: tuple[str, ...], extra: tuple[str, ...]
) -> tuple[str, ...]:
    """把 ``Command.goto`` 目标与**条件边**目标取**并集**（**去重保序** · 裁定 13）。

    ⚠️ **顺序不可观察**（同轮执行顺序 = **节点名序** · B7F1 §4）⇒ ⇒ ⇒
    这里只需**确定性** ⇒ ⇒ ⇒ 「既有目标在前 · 路由目标在后」即可。
    """
    if not extra:
        return gotos
    merged = list(gotos)
    seen = set(merged)
    for target in extra:
        if target in seen:
            continue
        seen.add(target)
        merged.append(target)
    return tuple(merged)


def _ordered_writes(
    succeeded: Sequence[tuple[TaskId, str, _TaskOutcome]],
) -> list[tuple[TaskId, str, dict[str, tuple[Any, ...]]]]:
    """按 **TaskId 序**产出 ``(task_id, target, writes)``（阶段 ④）。"""
    return [(task_id, target, outcome.writes) for task_id, target, outcome in succeeded]


def _collect_writes(
    ordered: Sequence[tuple[TaskId, str, dict[str, tuple[Any, ...]]]],
) -> dict[str, dict[str, tuple[Any, ...]]]:
    """把有序写入聚合为 ``node_writes``（按目标节点名分组 · 值序 = TaskId 序）。"""
    pending: dict[str, dict[str, tuple[Any, ...]]] = {}
    for _task_id, target, writes in ordered:
        bucket = pending.setdefault(target, {})
        for key, values in writes.items():
            bucket[key] = bucket.get(key, ()) + tuple(values)
    return pending


def _group_writes(
    ordered: Sequence[tuple[TaskId, str, dict[str, tuple[Any, ...]]]],
) -> dict[str, list[Any]]:
    """把有序写入**按通道分组**（值序 = TaskId 序 · 上游任务序）。"""
    grouped: dict[str, list[Any]] = {}
    for _task_id, _target, writes in ordered:
        for key, values in writes.items():
            grouped.setdefault(key, []).extend(values)
    return grouped


def _reject_unknown_keys(grouped: dict[str, list[Any]], channels: dict[str, Channel]) -> None:
    """**未知 key 校验**（FR-007 · C6 · 校验规则 **V-5**）。

    * 待写入中出现**通道映射之外**的 key ⇒ 抛 ``InvalidUpdateError``
      （**L1 契约层已冻结**）；
    * 其 ``invalid_keys`` MUST 列出**全部**未知 key；
    * MUST 在**任何写入被合并之前**完成 ⇒ 一轮内同时命中多类错误时**只抛第一个**
      （契约 §5.1 的固定校验顺序）。
    """
    unknown = [key for key in grouped if key not in channels]
    if unknown:
        raise InvalidUpdateError(unknown)


def _reject_multi_writes(
    channels: dict[str, Channel], grouped: dict[str, list[Any]]
) -> None:
    """**覆盖型多写**校验（FR-005 ② · 校验规则 **V-6**）。

    * 一轮内同一通道收到**多于一个**值且该通道是**单值语义** ⇒ 抛
      ``InvalidChannelUpdateError``（**B5F1 既有类型** · **零新增错误类型**）
      ⇒ 其 ``key`` 字段 MUST 指向该通道；
    * MUST **先检测后写入** ⇒ 抛错时该通道的值**不变**；
    * MUST 在**任何写入被合并之前**完成 ⇒ 整轮原子（契约 §5.1 的固定校验顺序）。

    ⚠️ 「单值语义」的判定 = 该通道**没有归约器**（B5F1 的通道契约：只有
    **归约型**通道能接受一次写入里的多个值）—— 与 FR-014 冻结的**路由型**
    判定（``isinstance(channel, EphemeralValue)``）**是两种不同的判定**。
    """
    for key, values in grouped.items():
        if len(values) > 1 and channels[key].reducer is None:
            raise InvalidChannelUpdateError(
                key, received_count=len(values), expected_count=1
            )


def _snapshot_channel(channel: Channel) -> tuple[bool, Any]:
    """取一个通道的**快照**（值 / 有无值）—— 合并**首次写入之前**（契约 §5.4）。"""
    if channel.is_available():
        return True, channel.get()
    return False, None


def _rollback(
    channels: dict[str, Channel], snapshots: dict[str, tuple[bool, Any]]
) -> None:
    """**逐通道回滚**（契约 §5.4 · 裁定 29）。

    * 回滚顺序 MUST 与合并顺序一致（按**通道映射顺序**）；
    * 快照**有值** ⇒ ``clear()`` + ``update([快照值])``（**不套**归约器
      ⇒ 逐字还原）；
    * 快照**无值** ⇒ **只** ``clear()``（无值快照**不是**一个可写回的值）。
    """
    for key, (has_value, value) in snapshots.items():
        channel = channels[key]
        channel.clear()
        if has_value:
            channel.update([value])


def _merge_writes(
    spec: GraphSpec,
    state: SchedulerState,
    ordered: Sequence[tuple[TaskId, str, dict[str, tuple[Any, ...]]]],
) -> set[str]:
    """**写入合并**（阶段 ⑤ · FR-005 · FR-032 · 契约 §5）。

    * **批量** ⇒ 每个通道**一次** ``Channel.update(values)``（MUST NOT 逐次调用
      ⇒ 归约型**不**退化成「后写覆盖先写」）；
    * 合并顺序 MUST 按**通道映射顺序** ⇒ 合并与回滚**可复现**；
    * **全部合并成功后**才对「写入了值」的通道各 **+1**（FR-002 ⚠️）⇒ 本轮出错
      ⇒ **一个通道的版本都不推进**（与值的回滚**同进同退**）；
    * 返回「本轮写入了值」的通道集合（``update()`` 返回**真**）。
    """
    grouped = _group_writes(ordered)
    channels = _run_channels(spec, state)
    _reject_unknown_keys(grouped, channels)
    _reject_multi_writes(channels, grouped)
    snapshots = {
        key: _snapshot_channel(channels[key])
        for key in channels
        if key in grouped
    }
    written: set[str] = set()
    try:
        for key, channel in channels.items():
            values = grouped.get(key)
            if values is None:
                continue
            if channel.update(values):
                written.add(key)
    except Exception:
        _rollback(channels, snapshots)
        raise
    for key in written:
        state.channel_versions[key] = state.channel_versions.get(key, 0) + 1
    return written


def _clear_step_end(
    spec: GraphSpec, state: SchedulerState, written: set[str]
) -> None:
    """**步末清空**（阶段 ⑤ 的收尾 · FR-014 · 裁定 10 · 裁定 33）。

    * **只**对**路由型**通道调 ``clear()``（覆盖型 / 归约型 MUST **保留**其值）；
    * **且只清「本轮未被写入的」**路由型通道 ⇒ 本轮写过的路由型通道的值
      **存活到下一轮**（⇒ B8F1 的条件边路由读得到「本节点本次写入」）；
    * **清空不是写入** ⇒ 通道版本 MUST **不**推进；
    * 「路由型」MUST 以 ``isinstance(channel, EphemeralValue)`` 判定
      ⇒ MUST NOT 用「``reducer is None``」等**启发式**（FR-014 ⚠️）。
    """
    # ⚠️ **上游同款**（2026-11-12 · P2-a）：上游对「本步**未**更新**且**仍有值**」的通道
    # 调 ``update(EMPTY_SEQ)``（上游 ``langgraph/pregel/_algo.py:326-333``）⇒
    #   * **路由型** ⇒ ``EphemeralValue.update([])`` ⇒ **清空**（上游
    #     ``langgraph/channels/ephemeral_value.py:56-61``）
    #   * **覆盖型 / 归约型** ⇒ ``update([])`` ⇒ **no-op**（值保留；上游
    #     ``last_value.py:57-58`` · ``binop.py:124-125``）
    # ⇒ 与 freegraph 原先「只对路由型调 ``clear()``」的**可观察语义等价**，但**机制**与上游**逐字同款**
    # ⇒ 自研的 ``clear()`` **不再是**调度层的写入口。
    for key, channel in _run_channels(spec, state).items():
        if key in written:
            continue
        if not channel.is_available():
            continue
        channel.update([])


def _finish_phase(spec: GraphSpec, state: SchedulerState) -> None:
    """**收官阶段**（阶段 ⑤ 的尾部子阶段 · 契约 §5.5 · 2026-12-06 增量）。

    **上游同构**（``langgraph 1.2.11`` · 2026-12-06 实测核实 · research D-13）：
    ``pregel/_algo.py:335-343`` 是 ``finish()`` 的**唯一**调用点 ——

    * 静默检测（FR-036 · research D-15）=「本轮是执行轮（调用方已保证）∧
      **dry-run 下一轮触发判定为空**」⇒ 不再产生新任务 ⇒ 收官；
      dry-run **复用** :func:`_determine_triggers`（整集判定 · B7F4 的组口径
      自动继承）且 **MUST NOT** 调 :func:`_consume_versions`（dry-run 不消费
      版本）· **MUST NOT** 字面照抄上游的 ``isdisjoint``（纯边触发模型下
      「触发源通道集」无对应对象 · 裁定 43）；
    * 对**全部通道**（含无覆写者 · 缺省 no-op 返假）按**通道映射顺序**调
      ``finish()``（上游 ``:337`` · 注释「notify **all** channels」）⇒
      MUST NOT 裁剪范围；
    * ``finish()`` 返回真 ⇒ 版本推进 == **FR-002 同一机制**
      （``channel_versions`` +1 · MUST NOT 引入第二套版本口径）；
      推进后 ``is_available()`` 真者入**本轮 updated 集**——updated 集为
      **局部变量**（与上游 ``updated_channels`` 同款 · **零新增字段** ·
      裁定 42）；其可观察代理 = 版本推进 + ``is_available()`` 翻转
      （SC-027 ③ · 「defer 节点真正执行一次」归 **B28F1**）；
    * 任一异常 ⇒ **回滚**本次已推进的版本（**调度器侧** · 通道内部状态不回
      滚 —— B5F1 冻结面零改动 · 上游同样不回滚 ⇒ 机制边界 **DR-4**）并
      **原样**传播异常（FR-015 同款）⇒ MUST NOT 留「值未变、版本前进」的
      幽灵触发（FR-037 ⚠️ · I-20）。

    ⚠️ 与步末清空（:func:`_clear_step_end` · §5.2）是**两个不同操作**：
    收官 MUST NOT 以 ``clear()`` / ``update([])`` 替代 ``finish()``，也
    MUST NOT 借收官清路由值（FR-038 · I-19）。
    """
    # ── 静默检测（dry-run · 不消费版本）──
    if _determine_triggers(spec, state) or state.fanout:
        return
    channels = _run_channels(spec, state)
    updated: set[str] = set()
    advanced: list[tuple[str, int]] = []
    try:
        for key, channel in channels.items():
            if channel.finish():
                old = state.channel_versions.get(key, 0)
                state.channel_versions[key] = old + 1
                advanced.append((key, old))
                if channel.is_available():
                    updated.add(key)
    except BaseException:
        # 收官出错 ⇒ 已推进的版本逐项还原（逆序 · 与推进序互逆）+ 原样传播
        for key, old in reversed(advanced):
            if old:
                state.channel_versions[key] = old
            else:
                state.channel_versions.pop(key, None)
        raise


def _evaluate_source_routes(
    spec: GraphSpec,
    state: SchedulerState,
    source: str,
    writes: Mapping[str, Sequence[Any]],
    *,
    channels: Mapping[str, Channel],
    route_config: Any,
) -> tuple[tuple[str, ...], tuple[Any, ...]]:
    """求值某个源节点名下的**全部**条件边 ⇒ ``(动态边目标, fan-out 任务)``。

    ⚠️ **无**条件边的源节点 ⇒ **零开销**返回（``()`` / ``()``）⇒ ⇒ ⇒
    「**没有**条件边的图」的行为面**逐字不变**。
    """
    entries = spec.conditional_edges.get(source)
    if not entries:
        return (), ()
    return evaluate_routes(
        channels,
        entries,
        writes,
        producer=source,
        node_names=spec.nodes,
        config=route_config,
    )


def _evaluate_start_routes(
    spec: GraphSpec,
    state: SchedulerState,
    *,
    route_config: Any,
) -> None:
    """条件边挂在**入口哨兵** ``__start__`` 上 ⇒ **求值一次**（**幂等**）。

    ⚠️ **「已求值」的判据 = 键存在性**（``"__start__" in state.dynamic_edges``）
    ⇒ ⇒ ⇒ **MUST NOT** 用「值非空」当判据（返回 ``END`` ⇒ 空 tuple ⇒ **同样**
    表示已求值）⇒ ⇒ ⇒ **MUST NOT** 给 ``SchedulerState`` 新增字段（其「构造
    签名与名字逐字不变」是 B7F1 / B9F1 / **B8F1** 的冻结面）⇒ ⇒ ⇒
    **MUST NOT** 用 ``state.step == 0``（``step`` 是「执行轮计数（不含空轮）」）。

    ⚠️ **求值落点 = 阶段 ① 之前**（**仅在第 1 轮**）⇒ ⇒ ⇒ 结果写进
    ``state.dynamic_edges["__start__"]`` ⇒ ⇒ ⇒ 目标在**第 1 轮**被触发
    ⇒ ⇒ ⇒ 与静态入口边**同轮并行**（两者编出的触发组都是 ``("e", "__start__")``
    · 版本恒为 1）。
    """
    entries = spec.conditional_edges.get(_START_MARKER)
    if not entries:
        return
    if _START_MARKER in state.dynamic_edges:
        return  # ⚠️ **幂等**（后续轮次 MUST NOT 再求值）
    channels = _run_channels(spec, state)
    targets, fanout = evaluate_routes(
        channels,
        entries,
        {},
        producer=_START_MARKER,
        node_names=spec.nodes,
        config=route_config,
    )
    state.dynamic_edges[_START_MARKER] = targets
    if fanout:
        state.fanout[_START_FANOUT_ID] = _FanOut(
            producer=_START_MARKER,
            tasks=renumber_fanout(fanout),
            suppresses_static=all(task.suppresses_static for task in fanout),
            # FR-028：START 条件边 fan-out 的产生者 = 入口哨兵 ⇒ 显式 "__start__"
            producer_task_id=_START_MARKER,
        )


def _run_round(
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
    # _run_graph_loop 消费）；缺省 ``None`` ⇒ 本轮合并完成后**直接 re-raise**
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
    # 路径已绑定 current_stream_ids()[1]；**无 tracer 的普通 invoke** ⇒ run_graph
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
        def _inner() -> dict[str, Any]:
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
                if effective_timeout is not None:
                    raise sync_timeout_unsupported(target)

                tracer = current_span_tracer()
                if tracer is None:
                    # B29F1 · T019：重试循环包裹 fn（相位 ③ 窗口 · research R-2 ·
                    # span 在外层 ⇒ 覆盖整个重试序列 = 上游同款）
                    result = run_with_retry(
                        fn_plain,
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
                    result = run_with_retry(
                        fn_plain,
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
                        normalized, output_state = run_with_retry(
                            fn_raw,
                            node.retry_policy,
                            name=target,
                            on_attempt=_on_attempt,
                        )
                    else:
                        normalized = run_with_retry(
                            fn_plain,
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

        def _guarded() -> dict[str, Any]:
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
                return _inner()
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
    outcomes = run_tasks_concurrently(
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
                    partial(_execute_node_pure, spec, target, node, node_input),
                    partial(_execute_node_pure_with_raw, spec, target, node, node_input),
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
    by_id: dict[TaskId, _TaskOutcome] = dict(zip(sorted(started), outcomes))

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
                        partial(_execute_node_pure, spec, h_target, h_spec, h_input),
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
        h_outcomes = run_tasks_concurrently(
            h_tasks, cap=_resolve_cap(len(h_tasks), max_concurrency)
        )
        # ⚠️ handler 批**不消耗 step**（同轮内 · 上游同款 · E-g 登记）
        h_started = sorted(set(started) - set(by_id))
        h_by_id: dict[TaskId, _TaskOutcome] = dict(zip(h_started, h_outcomes))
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
                route_results[task_id] = _evaluate_source_routes(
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
        # 在轮完成 + 持久化之后 re-raise（_run_graph_loop）；缺省 ⇒ 直接 raise。──
        if deferred_out is not None:
            deferred_out.update(deferred)
        else:
            raise deferred[min(deferred)]
    return list(executed), pending, task_snapshot


def _first_error(
    by_id: dict[TaskId, _TaskOutcome],
    *,
    skip: set[TaskId] | frozenset[TaskId] | None = None,
) -> BaseException | None:
    """取 **TaskId 序最靠前**的失败任务的异常（原对象 · 确定性）。

    B29F1 · T024：``skip`` = handled / superseded 的失败任务 id 集合
    （③″ handler 批成功接管 / 失败顶替后排除 · I-7 · 上游
    ``_handled_exception_ids`` 同款语义）。
    """
    for task_id in sorted(by_id):
        if skip is not None and task_id in skip:
            continue
        error = by_id[task_id].error
        if error is not None:
            return error
    return None


def _collect_interrupts(by_id: dict[TaskId, _TaskOutcome]) -> tuple[Interrupt, ...]:
    """收集本轮全部中断（**TaskId 序** · 标准任务在前 · fan-out 任务在后）。"""
    collected: list[Interrupt] = []
    for task_id in sorted(by_id):
        collected.extend(by_id[task_id].interrupts)
    return tuple(collected)


def _restore_scheduler_versions(
    state: SchedulerState,
    snapshot_versions: dict[str, int],
    snapshot_edges: dict[str, tuple[str, ...]],
    snapshot_fanout: dict[TaskId, _FanOut],
) -> None:
    """把本轮已落回的调度状态回退（合并阶段出错时）。"""
    state.node_versions.clear()
    state.node_versions.update(snapshot_versions)
    state.dynamic_edges.clear()
    state.dynamic_edges.update(snapshot_edges)
    state.fanout.clear()
    state.fanout.update(snapshot_fanout)


def _sparse_state(spec: GraphSpec, state: SchedulerState) -> dict[str, Any]:
    """取本轮**结束**时的**稀疏**通道状态（只含**当前有值**的通道）。"""
    return read_channels(_run_channels(spec, state))


def _validate_max_concurrency(max_concurrency: int | None) -> None:
    """校验 ``max_concurrency`` 的取值（**入口即失败** · FR-017 · V-18）。

    * 必须是 ``int`` 或 ``None`` ⇒ 否则内置 ``TypeError``；
    * ``int`` MUST **≥ 1** ⇒ 否则内置 ``ValueError``；
    * 两者都 MUST **点名该参数**；
    * ⚠️ **校验时机 = 入口** ⇒ 即**一进门就报错** ⇒ **哪怕本轮没有任何节点要跑**
      也 MUST 报错（**上游同款** · 标准库线程池在**构造时**校验 ``max_workers``）
      ⇒ ⇒ 「零节点的一轮 MUST NOT 创建任何线程」（FR-001）**与之不冲突**
      （**不建池** ≠ **不校验参数**）；
    * ⚠️ ``bool`` 是 ``int`` 的子类 ⇒ 上游 ``ThreadPoolExecutor(max_workers=True)``
      **照单全收**（当作 1）⇒ freegraph **同款** ⇒ MUST **NOT** 单独把 ``bool``
      拒之门外。
    """
    if max_concurrency is None:
        return
    if not isinstance(max_concurrency, int):
        raise TypeError(
            f"max_concurrency must be an int or None, "
            f"got {type(max_concurrency).__name__}"
        )
    if max_concurrency < 1:
        raise ValueError(f"max_concurrency must be >= 1, got {max_concurrency!r}")


def _run_single_step(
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
    """**唯一单轮实现点** —— ``run_super_step`` 与 ``_stream_tick`` 共用。

    * ``route_config`` —— 原始 ``config``（B8F1 双参路由第二参）；
    * ``max_steps`` —— ``None`` = 不判上限（``run_super_step`` 的既有语义）；
      否则**执行前**判「触发集非空且 ``state.step >= max_steps``」⇒
      ``GraphRecursionError``（恰好收敛不误抛）；
    * ``gate`` —— **B28F1** · defer 门控开关（缺省 ``False``）：``True`` 时
      「触发集空 ∧ fanout 空」不再立即收敛，而是查 defer 门控到期集
      （契约 §2 · 到期 ⇒ 门控轮 · 门控轮计入 ``state.step``）。
      ⚠️ **调用方纪律**：``_stream_tick``（stream 路径）**必须**传 ``True``
      （否则 ``stream()`` 上 defer 语义断裂 · E7/D-08）；``run_super_step``
      **不传**（单轮契约 · R-5/F-8 · steps 恒 1）。
    * 返回 ``None`` = 触发集为空**且门控未到期**（已收敛）；否则返回本轮结果。
    """
    _validate_max_concurrency(max_concurrency)
    _reject_static_points_for_low_level(spec)
    _evaluate_start_routes(spec, state, route_config=route_config)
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
    executed, pending, tasks = _run_round(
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


def _stream_tick(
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
    return _run_single_step(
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


def run_super_step(
    spec: GraphSpec,
    state: SchedulerState,
    *,
    max_concurrency: int | None = None,
) -> SuperStepResult:
    """**单轮入口** —— 跑**一轮** super-step（七个阶段 · 顺序固定）。

    **签名**（**逐字冻结** · 契约 §1）::

        run_super_step(
            spec: GraphSpec, state: SchedulerState, *, max_concurrency: int | None = None
        ) -> SuperStepResult

    * 调度状态 **MUST 显式接收**（裁定 27）⇒ 与多轮入口的「MAY 省略」相对；
    * ``steps`` **恒为 1**（裁定 34 · SC-001 ③）；
    * 跑完一轮后**同样**执行**步末清空**（裁定 33）⇒ 两个入口的语义一致；
    * ``max_concurrency`` —— **keyword-only** · **兼容扩展**（带缺省值 ⇒ 既有调用方
      零改动）· **上游同名同义**（``RunnableConfig["max_concurrency"]``）
      ⇒ 缺省上限 ``min(32, cpu+4)``（**上游同款**）· 显式 ``N`` ⇒ 实际并发度
      ``min(本轮任务数, N)``（**N 不被 32 再夹**）· ``N = 1`` ⇒ **串行基线**
      （FR-017 · 裁定 2 / 18）。
    """
    result = _run_single_step(spec, state, max_concurrency=max_concurrency)
    if result is not None:
        return result
    return SuperStepResult(
        state=_sparse_state(spec, state),
        executed=(),
        node_writes={},
        steps=1,
        tasks=(),
    )


def run_super_steps(
    spec: GraphSpec,
    state: SchedulerState | None = None,
    *,
    max_steps: int = 10007,
    max_concurrency: int | None = None,
) -> SuperStepResult:
    """**多轮入口** —— 反复跑 super-step 直到**收敛**或**触到步数上限**。

    **签名**（**逐字冻结** · 契约 §1）::

        run_super_steps(
            spec: GraphSpec,
            state: SchedulerState | None = None,
            *,
            max_steps: int = 10007,
            max_concurrency: int | None = None,
        ) -> SuperStepResult

    * ``state`` —— 缺省新建一个 ⇒ 该次调用**内部自洽**、**不**继承此前任何
      调用的消费记录（裁定 27 · FR-004）⇒ 两个入口的「已消费版本」**不串扰**；
    * ``max_steps`` —— 步数上限，**缺省 10007**（**上游同款** · 上游
      ``langgraph/_internal/_config.py:32`` 的 ``DEFAULT_RECURSION_LIMIT = 10007``
      —— ⚠️ 上游可由环境变量 ``LANGGRAPH_DEFAULT_RECURSION_LIMIT`` 覆盖，freegraph
      **MUST NOT** 读环境变量（零环境变量红线）⇒ **硬编码** 10007；裁定 24 原写的
      「缺省 25 · 与上游一致」是**事实错误** ⇒ 本次订正）
      ``DEFAULT_RECURSION_LIMIT`` 逐字一致）⇒ 达到上限且仍有待执行任务 ⇒ 抛
      ``GraphRecursionError``（FR-011）；
    * ``max_concurrency`` —— **keyword-only** · 与单轮入口**同名同义**
      （FR-017 · 裁定 2 / 18）。

    ⚠️ **上限计「执行轮」**（真正执行了节点的轮数）⇒ **空轮不计入上限**；
    判定顺序 = ① 先判「任务集合为空 ⇒ 立即终止」② 再判「执行轮数 == 上限
    **且**下一轮任务集非空 ⇒ 抛错」（裁定 30 的判定顺序）。
    """
    _validate_max_concurrency(max_concurrency)
    _reject_static_points_for_low_level(spec)
    scheduler_state = state if state is not None else SchedulerState()
    executed: list[str] = []
    pending: dict[str, dict[str, tuple[Any, ...]]] = {}
    tasks: list[PregelTask] = []
    steps = 0
    while True:
        # ⚠️ **B8F1**：入口哨兵上的条件边 ⇒ **每轮之前**求值（**幂等** ⇒ 只有
        # 第 1 轮真正求值）⇒ ⇒ ⇒ 后续轮次 MUST NOT 再求值（裁定 17）。
        _evaluate_start_routes(spec, scheduler_state, route_config=None)
        triggered = _determine_triggers(spec, scheduler_state)
        steps += 1
        if not triggered and not scheduler_state.fanout:
            # ── B28F1 · defer 门控（与 _run_graph_loop 同一实现点 · I-12）──
            gated = _defer_gate_due(spec, scheduler_state)
            if not gated:
                break
            triggered = gated
        if scheduler_state.step >= max_steps:
            raise GraphRecursionError(
                recursion_limit=max_steps, current_step=scheduler_state.step
            )
        round_executed, round_pending, round_tasks = _run_round(
            spec, scheduler_state, triggered, max_concurrency=max_concurrency
        )
        executed.extend(round_executed)
        tasks.extend(round_tasks)
        for node_name, writes in round_pending.items():
            bucket = pending.setdefault(node_name, {})
            for key, values in writes.items():
                bucket[key] = bucket.get(key, ()) + values
        scheduler_state.step += 1
    return SuperStepResult(
        state=_sparse_state(spec, scheduler_state),
        executed=tuple(executed),
        node_writes=pending,
        steps=steps,
        tasks=tuple(tasks),
    )


# ── B10F1 · 图级入口（``run_graph``）与检查点接缝 ─────────────────────────


#: **保留通道名**（**上游同款 · 逐字**）—— ``__interrupt__``（中断留痕）/
#: ``__resume__``（恢复值）⇒ ⇒ 同一批常量也用作**结果字典的键名**
#: （上游用**同一个**常量 · 原则 XI ②）。
_INTERRUPT_CHANNEL = "__interrupt__"
_RESUME_CHANNEL = "__resume__"


def _pending_interrupts(
    pending_writes: Sequence[Any],
) -> dict[str, tuple[Interrupt, ...]]:
    """从 **pending writes** 里取该会话的**挂起中断集合**（契约 §6.2 第 2 步）。

    * ``pending_writes`` 的元素 = ``(task_id, channel, value)`` **三元组**
      （**上游同款** · DR-09）⇒ ⇒ 只取 ``channel == "__interrupt__"`` 的那些；
    * ⚠️ **2026-12-16 增量（FR-029 / 裁定 14 · 拆分而不删）**：值 = 该任务的
      中断载荷**元组** ⇒ ⇒ **整组如实保留**（原口径「取**首个**元素」⇒ 跨层
      载体条目的多载荷**坍缩为 1** ⇒ 挂起计数失真（E-31④ / E-32④）⇒ 本增量
      改为 ``{task_id: 全量载荷元组}`` ⇒ 计数 = **全部载荷数**（I-16））；
    * ``task_id`` = **任务级键**（标准任务 = 节点名 · fan-out =
      ``f"{节点名}:{TaskId}"``（B11F1 F-13）· 跨层载体 = 载体节点名（其条目
      载荷 = 完整冒泡元组 · EM-12））⇒ ⇒ 返回 ``{任务级键: tuple[Interrupt, ...]}``；
    * 同一任务级键的**多条**留痕 ⇒ **最后一条胜**（saver 覆盖语义 · 与 M1 同款）。
    """
    found: dict[str, tuple[Interrupt, ...]] = {}
    for entry in pending_writes or ():
        task_id, channel, value = entry
        if channel != _INTERRUPT_CHANNEL:
            continue
        items = tuple(value) if isinstance(value, (tuple, list)) else (value,)
        if items:
            found[task_id] = items
    return found


def _pending_resume_values(
    pending_writes: Sequence[Any], node_name: str
) -> list[Any]:
    """取该节点**已累积**的恢复值序列（``__resume__`` 通道 · **上游同款**）。

    * ⚠️ **上游同款**（实测 E-17 / E-18）：任务自己的 ``__resume__`` 待写入
      装的是**累积列表** ⇒ ⇒ 第 ``index`` 次 ``interrupt()`` 取
      ``resume[index]`` ⇒ ⇒ **更早的**恢复值会被**复用**（E-18）；
    * ⚠️ **同一节点的多个** ``__resume__`` 待写入 ⇒ ⇒ **最后一个**胜
      （上游的 saver 对**同一任务 + 同一通道**是**覆盖**语义 ⇒ 只有一条）。
    """
    values: list[Any] = []
    for entry in pending_writes or ():
        task_id, channel, value = entry
        if channel != _RESUME_CHANNEL or task_id != node_name:
            continue
        values = list(value) if isinstance(value, (tuple, list)) else [value]
    return values


def _restore_scheduler(state: SchedulerState, data: Mapping[str, Any]) -> None:
    """按**调度账本****就地**重建调度状态（契约 §6.2 第 4 步 · H-5 ⑤）。

    * ⚠️ **就地**重建 ⇒ ⇒ 调用方持有的那一份 :class:`SchedulerState`
      **就是**本轮真正在用的那一份 ⇒ ⇒ 「调度状态由调用方持有」的既有口径
      **不破**（裁定 27）；
    * ⚠️ ``step`` **重新计数**（**不落盘** · 契约 §3）。
    """
    restored = SchedulerState.from_checkpoint(data or {})
    state.versions_seen.clear()
    state.versions_seen.update(restored.versions_seen)
    state.step = restored.step
    state.channel_versions.clear()
    state.channel_versions.update(restored.channel_versions)
    state.node_versions.clear()
    state.node_versions.update(restored.node_versions)
    state.dynamic_edges.clear()
    state.dynamic_edges.update(restored.dynamic_edges)
    state.fanout.clear()
    state.fanout.update(restored.fanout)


def _restore_channels(
    spec: GraphSpec, state: SchedulerState, values: Mapping[str, Any]
) -> None:
    """按**快照的稀疏状态**重建**通道实例**（契约 §6.2 第 4 步）。

    * **有值**的通道 ⇒ ``template.from_checkpoint(值)``（**现成** · 零新增）；
    * **无值**的通道 ⇒ ``template.from_checkpoint(template.checkpoint())``
      ⇒ ⇒ 保留模板的**初始值**（**不**凭空造值 · 与 B7F1 的
      ``_run_channels`` **同款**）。
    """
    instances: dict[str, Channel] = {}
    for key, template in spec.channels.items():
        if key in values:
            instances[key] = template.from_checkpoint(values[key])
        else:
            instances[key] = template.from_checkpoint(template.checkpoint())
    state.channels = instances


#: **保留 write 通道**（不进入 ``values`` 的待写入）—— 与 B14F1 / 上游逐字一致。
_RESERVED_WRITE_CHANNELS = frozenset(
    ("__error__", "__scheduled__", "__interrupt__", "__resume__")
)


def merge_pending_writes(
    spec: GraphSpec,
    values: Mapping[str, Any],
    pending_writes: Sequence[tuple[str, str, Any]],
) -> dict[str, Any]:
    """把 pending writes **按运行期同款归约语义**合并进 ``values`` 的**副本**。

    * 只读：新建临时 :class:`SchedulerState`，**不**推进版本 / **不**写存储；
    * 跳过保留通道（``__error__`` / ``__scheduled__`` / ``__interrupt__`` / ``__resume__``）；
    * 普通通道的值**按给定顺序逐条** ``Channel.update([value])``（与运行期单写一致）；
    * 未知 key ⇒ ``InvalidUpdateError``（与运行期同款）。

    ``pending_writes`` 的给定顺序 MUST 已是 ``(task_path, task_id, idx)`` 升序
    （由 ``CheckpointTuple`` 保证）。
    """
    state = SchedulerState()
    _restore_channels(spec, state, values)
    channels = _run_channels(spec, state)

    grouped: dict[str, list[Any]] = {}
    for _task_id, channel, value in pending_writes:
        if channel in _RESERVED_WRITE_CHANNELS:
            continue
        grouped.setdefault(channel, []).append(value)
    _reject_unknown_keys(grouped, channels)
    for channel, pending in grouped.items():
        target = channels[channel]
        for value in pending:
            target.update([value])
    return read_channels(channels)



def _apply_input_writes(
    spec: GraphSpec, state: SchedulerState, values: Mapping[str, Any]
) -> set[str]:
    """把**图输入**按**通道写入**叠加上去（spec FR-013 末两行）。

    * **覆盖型通道 ⇒ 覆盖** · **归约型通道 ⇒ 追加** ⇒ ⇒ **复用** B5F1 的
      ``Channel.update``（每通道**一次** · 值序列 = **单元素**）
      ⇒ ⇒ **MUST NOT** 另写一条叠加路径（spec FR-013 末行）；
    * ⚠️ **未知 key** ⇒ 抛 ``InvalidUpdateError``（**L1 契约层已冻结** ·
      C6）⇒ ⇒ 与节点写入的失败信号**同款**；
    * ⚠️ **通道版本推进**（写入成功者 +1）⇒ ⇒ **下游**的**边触发**据此推进
      ⇒ ⇒ 触发判定与首次运行**同款**。
    """
    channels = _run_channels(spec, state)
    grouped = {key: [value] for key, value in values.items()}
    _reject_unknown_keys(grouped, channels)
    written: set[str] = set()
    for key, channel in channels.items():
        if key not in grouped:
            continue
        if channel.update(grouped[key]):
            written.add(key)
    for key in written:
        state.channel_versions[key] = state.channel_versions.get(key, 0) + 1
    return written


def _reset_entry_triggers(spec: GraphSpec, state: SchedulerState) -> None:
    """让**入口节点**在「会话连续 + 状态字典输入」时**重新触发**（上游同款）。

    ⚠️ **上游的机制**（**实测 E-26 ②**）：输入写入 ⇒ 上游的 ``__input__``
    通道版本推进 ⇒ ``__start__`` 节点**重跑** ⇒ 它**重写**各入口节点的
    ``branch:to:<节点>`` 通道 ⇒ ⇒ 入口节点的「已消费版本」**落后** ⇒ ⇒
    **重新触发** ⇒ ⇒ 其后继**级联**重跑。

    ⇒ freegraph 的等价落点（**纯边触发**模型 · **上游同款**）：把入口边
    （``__start__``）的**已消费版本**归零 ⇒ ⇒ 入口节点**重新触发**
    （``version > seen``）⇒ ⇒ 入口节点的**执行版本**推进 ⇒ ⇒ 其后继
    （**边**触发）**级联**重跑。

    ⇒ ⚠️ **只**归零**入口边**的已消费版本 ⇒ ⇒ **其它**触发源**不受影响**
    ⇒ ⇒ **与上游同款**（上游也只重写入口节点的 branch 通道）。
    """
    for source, targets in spec.edges.items():
        if source != _START_MARKER:
            continue
        for target in targets:
            seen = state.versions_seen.get(target)
            if seen is None:
                continue
            seen.pop((_EDGE_SOURCE, _START_MARKER), None)


def _suspend_metadata(
    next_nodes: Sequence[str],
    interrupts: Sequence[Interrupt],
    scheduler: Mapping[str, Any],
    *,
    suspension_kind: str | None = None,
    static_ack: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """产出**挂起时**写给 checkpointer 的 **metadata**（契约 §4 的写侧载荷）。

    * ``next`` —— **下一步要执行的节点名**（= 被中断的节点）⇒ ⇒ B14F1 据此
      复原 ``StateSnapshot.next``；
    * ``interrupts`` —— **本步**的中断集合 ⇒ ⇒ B14F1 据此复原
      ``StateSnapshot.interrupts``；
    * ``tasks`` —— **本步**的任务列表（v1 **恒空** · B15F1 之前无任务对象）；
    * ``scheduler`` —— **调度账本**（纯数据）⇒ ⇒ B14F1 据此复原
      ``get_tuple`` 返回值的 ``.scheduler``（契约 §2 / §3）。

    ⚠️ **纯数据**（可 JSON 序列化 · C19 ③）⇒ ⇒ B14F1 **只**需原样存取
    ⇒ ⇒ **零**耦合（契约 §3 末尾）。
    """
    return {
        "next": tuple(next_nodes),
        "interrupts": tuple(interrupts),
        "tasks": (),
        "suspension_kind": suspension_kind,
        "static_ack": static_ack,
        "scheduler": dict(scheduler),
    }


def _resume_target_nodes(
    snapshot: Any, interrupts: Mapping[str, Interrupt]
) -> tuple[str, ...]:
    """取**恢复轮**要**显式**跑的节点名（契约 §6.2 第 4 步 ④a）。

    * 优先取 ``StateSnapshot.next``（**上游同款** · 按 checkpoint 的 ``next``
      重建 · **不走**触发判定）⇒ ⇒ **不**重复触发；
    * **兜底**：快照没有 ``next`` ⇒ ⇒ 取**挂起中断**的节点名（**升序**）。
    """
    declared = tuple(getattr(snapshot, "next", ()) or ())
    if declared:
        return declared
    return tuple(sorted(interrupts))


def _is_subgraph_entry(spec: "GraphSpec", task_key: str) -> bool:
    """该**任务级键**的目标节点是否**子图载体**（wrapper 形态 · 2026-12-16 增量）。

    * fan-out 任务级键 ``f"{节点名}:{TaskId}"``（B11F1 F-13 · TaskId 为数字）
      ⇒ 归一到裸节点名再判定；
    * 判据 = ``NodeSpec.run`` 带 ``__freegraph_subgraph__`` 标记（B27F1 的
      wrapper 闭包标记 · 装配点唯一）⇒ ⇒ **只读标记 · 零新机制**（W2）。
    """
    name = task_key
    if ":" in task_key:
        head, _, tail = task_key.rpartition(":")
        if tail.isdigit():
            name = head
    node = spec.nodes.get(name)
    if node is None:
        return False
    return getattr(getattr(node, "run", None), "__freegraph_subgraph__", False)


def _is_fanout_task_key(spec: "GraphSpec", task_key: str) -> bool:
    """该键是否为 **fan-out 任务级键**（不在节点表 · 尾段为数字 TaskId）。

    ⇒ 恢复轮的 ``first_round`` **过滤**用（任务级键不进标准触发路径 ——
    由调度账本的 fan-out 载荷驱动 · 2026-12-16 增量 / FR-027 / E-35）。
    """
    if task_key in spec.nodes:
        return False
    if ":" not in task_key:
        return False
    _, _, tail = task_key.rpartition(":")
    return tail.isdigit()


def _fanout_targets(state: SchedulerState) -> list[str]:
    """本轮已派发、待下一轮执行的 fan-out 任务目标。"""
    return [
        task.target
        for payload in state.fanout.values()
        for task in payload.tasks
    ]


def _bump_delta_counters(
    spec: GraphSpec,
    state: SchedulerState,
    round_pending: dict[str, dict[str, tuple[Any, ...]]],
) -> None:
    """**B27F1 · T043**：DeltaChannel 计数器增量（上游 ``_loop.py:1111-1124``
    逐字对位）—— **s 恒 +1**（每 superstep）· **u 仅写入轮 +1**（本轮有该
    通道写入）· **exiting 防双计的对位映射** = 挂起/中断轮不写 step 快照
    ⇒ 不经本函数（计数与 ``put_step`` 对齐）。

    ⚠️ 调用点 = ``_run_graph_loop`` 的 ``put_step`` 前（checkpoint 驱动计数 ·
    无 checkpointer ⇒ 不计 —— 计数器仅服务持久化判面）。
    """
    delta_names = [
        name
        for name, channel in spec.channels.items()
        if isinstance(channel, DeltaChannel)
    ]
    if not delta_names:
        return
    updated = {
        key for writes in round_pending.values() for key in writes
    }
    for name in delta_names:
        updates, supersteps = state.delta_counters.get(name, (0, 0))
        state.delta_counters[name] = (
            updates + (1 if name in updated else 0),
            supersteps + 1,
        )


def _delta_blob_values(
    spec: GraphSpec,
    state: SchedulerState,
    values: dict[str, Any],
) -> dict[str, Any]:
    """**B27F1 · T043**：双触发谓词（上游 ``_checkpoint.py:50-71`` 纯函数）
    ⇒ **blob 写位**（上游 :180-201 对位 · ``values[k] =
    _DeltaSnapshot(ch.get())``）⇒ **快照后归零**（上游 :1154-1155）。

    ⚠️ **channel-version bump 不复现**（偏离登记 · 追认包列明）：freegraph
    的 ``channel_versions`` 参与触发判定（bump ⇒ 订阅者再触发）· 上游版本
    机制（``get_next_version``）无 freegraph 对位物 · bump 无可观察判据面。

    ⚠️ **Sqlite serde 门禁边界**（登记 · manual-verification 遗留问题节）：
    blob = ``_DeltaSnapshot`` 实例 ⇒ SqliteSaver 的 B15F1 裁定 16 门禁
    （清单外 ⇒ ``TypeError``）**签制面保持不变** ⇒ delta 通道达触发阈值且
    后端为 Sqlite 时 ⇒ 显式失败（消息点名 ``with_allowlist``）· MemorySaver
    全链可用（B27F1 判据面全承载）· 门禁放宽归后续增量（发起者决策）。

    ⚠️ **通道实例 = 运行期实例**（``_run_channels(spec, state)`` · P2-b 模型
    —— ``spec.channels`` 是**模板**不承载写入 ⇒ 谓词与 ``.get()`` 必须取
    调度状态持有的实例）。
    """
    channels = _run_channels(spec, state)
    keys = delta_channels_to_snapshot(channels, state.delta_counters)
    if not keys:
        return values
    out = dict(values)
    for key in sorted(keys):
        out[key] = _DeltaSnapshot(value=channels[key].get())
        state.delta_counters[key] = (0, 0)
    return out


def _run_graph_loop(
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
    * ``is_fresh`` —— **全新会话** ⇒ 在第一个 ``_run_round`` 之前写惰性初始快照；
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
        _evaluate_start_routes(spec, state, route_config=route_config)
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
            round_executed, round_pending, round_tasks = _run_round(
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


def _suspend(
    spec: GraphSpec,
    state: SchedulerState,
    table: Mapping[str, Any],
    exc: GraphInterrupt,
    *,
    steps: int,
) -> InterruptResult:
    """把**接住的** ``GraphInterrupt`` 转成**挂起态**结果（裁定 1 / 裁定 2）。

    * ``exc.args[0]`` = **元组**（上游同款）⇒ ⇒ 元素 = ``Interrupt``；
    * ⚠️ **真异常优先**（裁定 11）—— 真异常**在** ``_run_round`` 的阶段 ⑥
      **先于**中断抛出 ⇒ ⇒ 中断元组**被丢弃** ⇒ ⇒ 本函数**只**在
      **没有**真异常时被调用；
    * ⚠️ **MUST NOT** 另写一条中断收集路径（FR-004）⇒ ⇒ 直接复用 B12F1 的
      **合并抛出**语义。
    """
    interrupts = tuple(exc.args[0]) if exc.args else ()
    return InterruptResult(
        state=_sparse_state(spec, state),
        interrupts=interrupts,
        executed=tuple(sorted(table)),
        steps=steps,
    )


def _produced_interrupts(
    table: Mapping[str, Any], interrupts: Sequence[Interrupt]
) -> dict[str, tuple[Interrupt, ...]]:
    """取「**本轮**产生的」中断（按任务级键 · 契约 §6.2 写侧的粒度）。

    * ⚠️ **身份判定**（``is``）—— 运行级现场表里每个节点的 ``existing``
      **要么**是「**先前**挂起时的中断载荷」（**恢复路径**预置）**要么**是
      「**本轮**产生的载荷」（``interrupt()`` 挂起时写回）⇒ ⇒ 只有后者在
      **本轮**的合并元组里 ⇒ ⇒ 用**身份**判定**零歧义**；
    * ⇒ ⇒ **被恢复但**未**再次挂起**的节点**不**出现在写侧 ⇒ ⇒ 它的
      「先前载荷」**不**被当成新留痕 ✓；
    * ⚠️ **2026-12-16 增量（FR-027 / DR-15 · 拆分而不删）**：跨层**载体**任务
      的现场带 ``bubbled``（wrapper 冒泡写回的**完整**元组）⇒ ⇒ 该条目 =
      ``bubbled`` 里**身份命中**本轮合并元组的全部载荷（原口径只产**首**载荷
      ⇒ 跨层多中断坍缩（E-32① 根因））；标准任务 ``bubbled is None`` ⇒
      行为**逐字不变**（单载荷元组）。
    """
    produced: dict[str, tuple[Interrupt, ...]] = {}
    for node_name, scratchpad in table.items():
        bubbled = getattr(scratchpad, "bubbled", None)
        if bubbled:
            candidates: tuple[Interrupt, ...] = tuple(bubbled)
        else:
            existing = getattr(scratchpad, "existing", None)
            candidates = () if existing is None else (existing,)
        kept = tuple(
            item for item in candidates if any(item is other for other in interrupts)
        )
        if kept:
            produced[node_name] = kept
    return produced


def _refill_interrupted_fanout(
    state: SchedulerState,
    fanout_pending: Sequence[
        tuple[Any, str, str, int, str, Any, TimeoutPolicy | None, bool, str | None]
    ],
    fanout_index_by_task_id: Mapping[TaskId, int],
    interrupted: Iterable[TaskId],
) -> None:
    """挂起时把**被中断的** fan-out 实例**回填**调度账本（2026-12-16 增量）。

    **为什么**（FR-027 · E-35 根因之二）：``state.fanout.clear()`` 在任务
    构造时立即执行（B11F1「一次性」语义 · **保持不变**）⇒ ``Send`` 的 ``arg``
    **不进**挂起快照 ⇒ 恢复轮无法重建实例输入。⇒ 本 helper 在**轮末挂起
    路径**（``_run_round`` 的 ``raise GraphInterrupt`` 之前）把**被中断的**
    实例（携**原任务级键** + 原 ``arg`` / ``timeout`` / ``suppresses_static``）
    回填 ``state.fanout`` ⇒ 挂起快照的 ``scheduler.fanout``（``encode_fanout``
    已携带 ``task_key``）跨轮保存 ⇒ 恢复轮 ②′ 按**显式键**重建。

    **边界**（判据级）：
    * **只回填被中断的实例**（已完成的兄弟**不**重触发 · 上游同款）；
    * 非挂起轮**零改动**（clear 时机 / 一次性语义 / 位置式键全保持 ·
      B11F1 冻结语义不破）；
    * 零存量（v1 未发布）⇒ ``task_key`` 编解码自由扩展（拍板 A-1 同款逻辑）。
    """
    refill: dict[Any, _FanOut] = {}
    for task_id in sorted(interrupted):
        idx = fanout_index_by_task_id.get(task_id)
        if idx is None:
            continue
        (
            producer_id,
            producer_task_id,
            producer,
            index,
            target,
            arg,
            timeout,
            suppresses_static,
            task_key,
        ) = fanout_pending[idx]
        task = _FanOutTask(
            target=target,
            arg=arg,
            index=index,
            suppresses_static=suppresses_static,
            timeout=timeout,
            task_key=task_key,
        )
        payload = refill.get(producer_id)
        if payload is None:
            refill[producer_id] = _FanOut(
                producer=producer,
                tasks=(task,),
                suppresses_static=suppresses_static,
                producer_task_id=producer_task_id,
            )
        else:
            refill[producer_id] = replace(payload, tasks=payload.tasks + (task,))
    if refill:
        state.fanout.update(refill)


def _write_suspend(
    run_config: RunConfig,
    checkpointer: Any,
    state: SchedulerState,
    values: Mapping[str, Any],
    produced: Mapping[str, Sequence[Interrupt]],
    all_interrupts: Sequence[Interrupt],
    *,
    suspension_kind: str | None = None,
    static_ack: Mapping[str, Any] | None = None,
    next_nodes: Sequence[str] | None = None,
) -> Any:
    """**挂起时**的**写侧**（契约 §4 · FR-012 · T041）。

    * ``put`` 写**快照**（``values`` = 该步合并后的**稀疏状态**）⇒
      ``metadata`` 携带「下一步要执行的节点名 / 本步的中断 / 调度账本」
      ⇒ ⇒ B14F1 据此复原 ``StateSnapshot`` 与 ``.scheduler``（契约 §2 / §3）；
    * ``put_writes`` 逐任务级键写**中断留痕**（通道名 ``__interrupt__`` ·
      载荷 = 该任务的**中断载荷元组**）⇒ ⇒ 挂起态**可被再次恢复**
      （闭环**可重复** · FR-012 / SC-013）；
    * ⚠️ **2026-12-16 增量（EM-12 · 拆分而不删）**：``produced`` 的值 =
      **载荷元组**（原口径单载荷 ⇒ 包装 `` ``(payload,)`` ``）⇒ 跨层载体条目
      如实携带**完整**冒泡元组（读侧 ``_pending_interrupts`` 整组保留）；
    * ⚠️ **关键字名逐字**：``values`` / ``metadata`` / ``writes`` /
      ``task_id`` / ``task_path``（契约 §4 冻结）。
    """
    scheduler = state.to_checkpoint()
    scheduler["suspension_kind"] = suspension_kind
    scheduler["static_ack"] = static_ack
    if next_nodes is None:
        next_nodes = tuple(sorted(produced))
    written = checkpointer.put(
        run_config,
        values=dict(values),
        metadata=_suspend_metadata(
            tuple(next_nodes),
            all_interrupts,
            scheduler,
            suspension_kind=suspension_kind,
            static_ack=static_ack,
        ),
    )
    write_config = written if written is not None else run_config
    for node_name, payloads in produced.items():
        checkpointer.put_writes(
            write_config,
            writes=[(_INTERRUPT_CHANNEL, tuple(payloads))],
            task_id=node_name,
            task_path=node_name,
        )
    return written


def _clear_static_suspension(
    run_config: RunConfig,
    checkpointer: Any,
    state: SchedulerState,
    values: Mapping[str, Any],
) -> None:
    """静态恢复完成时写一次**完成快照**（F-10 · 不是每轮末快照）。"""
    scheduler = state.to_checkpoint()
    scheduler["suspension_kind"] = None
    scheduler["static_ack"] = None
    scheduler["fanout"] = {}
    checkpointer.put(
        run_config,
        values=dict(values),
        metadata={
            "next": (),
            "interrupts": (),
            "tasks": (),
            "suspension_kind": None,
            "static_ack": None,
            "scheduler": scheduler,
        },
    )


def run_graph(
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

        run_graph(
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
    # ⚠️ **config 兜底值**的校验点 = ``resolve_config`` **之后**、``_first_graph``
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
            return _resume_graph(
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
        return _first_graph(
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


def _write_branch_anchor(
    run_config: RunConfig,
    checkpointer: Any,
    base_snapshot: Any,
    base_id: str,
    scheduler: Mapping[str, Any],
) -> str:
    """写一条 branch anchor（父链 = 基准；pending 不复制）。"""
    anchor_metadata = {
        "next": tuple(getattr(base_snapshot, "next", ()) or ()),
        "interrupts": (),
        "tasks": (),
        "suspension_kind": scheduler.get("suspension_kind"),
        "static_ack": scheduler.get("static_ack"),
        "scheduler": dict(scheduler),
    }
    written = checkpointer.put(
        config_for_checkpoint(run_config, base_id),
        values=dict(base_snapshot.values),
        metadata=anchor_metadata,
    )
    return checkpoint_id_of(written) or base_id


def _first_graph(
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
        return _run_graph_loop(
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
        return _run_graph_loop(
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
    return _run_graph_loop(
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


def _resume_graph(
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
        return _run_graph_loop(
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
    return _run_graph_loop(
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
