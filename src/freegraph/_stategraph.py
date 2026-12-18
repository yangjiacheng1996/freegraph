# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""``StateGraph`` 的构建器实现 + ``compile()`` 产物（B6F1 / B7F2 · L3 图定义层）。

本模块是门面 ``freegraph.graph.StateGraph`` 的实现体。

**B6F1 交付声明式建图**：

* 构造期只保存 ``state_schema`` 并初始化空私有容器（零 schema 解析 / 零校验 / 零 I/O）；
* :meth:`StateGraph.add_node` / :meth:`StateGraph.add_edge` /
  :meth:`StateGraph.add_conditional_edges` 只**登记并立即校验**；
* :meth:`StateGraph.validate` / :meth:`StateGraph._build_spec` 在**构建期末**执行
  完整校验并产出冻结的 :class:`_BuilderSpec`，供 ``compile()`` 消费。

**B7F2 交付 ``compile()``**：

* 把 :class:`_BuilderSpec` **适配**为 L2 的 :class:`GraphSpec`（单源 ``END`` 过滤 ·
  新 channels 映射 · **B8F1 起** ``conditional_edges`` **填入** L3 产出的
  plain mapping（**恰 5 键** · 零归一化））；
* 条件边 plain mapping 与注入项挂到 :class:`CompiledGraph` 上；
* 尚未就绪的能力面方法抛内置 ``NotImplementedError``（点名归属 feature）。

**B8F2 交付 ``stream()``**：L3 持有主循环（反复驱动 L2 私有 ``_stream_tick``），
事件信封 / ``values`` 归一 / ``custom`` 轮末批量的组装均在本模块；``checkpointer``
与静态断点在 v1 分别被忽略 / 显式拒绝。

**B22F1 交付 ``get_graph()``**：从编译期冻结快照导出自有 ``Graph``（零执行 / 零副作用）；
checkpointer / store 的**行为**仍不在本模块。

**B7F2 增量交付 · 注入面生效（2026-12-13/14 · FR-026…FR-032 · DD-19…DD-25）**：

* ``checkpointer=True/False`` 的**运行期**语义逐字对齐上游
  （:func:`_resolve_run_checkpointer` · 顺序怪癖：``False`` 最优先 > config 覆盖
  ``__pregel_checkpointer`` > 根图 ``True`` ⇒ ``RuntimeError`` > 透传 · E-56）；
* ``compile(cache=)`` = 缓存后端注入点（:meth:`CompiledGraph._effective_node_cache`
  两级回落：注入优先 · ``None`` ⇒ B29F1 缺省后端 · X-02 判据保持 · DD-21）；
* ``transformers`` 只做**持有面**（实证 = 纯流式消费 · E-61 · 消费 owner =
  B8F2 sync v3 / B30F1 async · DD-23）；注解收紧为上游形态（纯 typing · DD-24）；
* ``store=`` 生效归 **B31F1**（0 warning + ``Runtime.store`` 注入）；``debug=``
  （B19F1+）与 async 面（B30F1）**范围外**。

**上游对齐**（``langgraph 1.2.11`` · 原则 XI）：``StateGraph.__init__`` /
``add_node`` / ``add_edge`` / ``add_conditional_edges`` / ``validate`` / ``compile``
的方法名与必填位置参数与上游同款；更严失败信号与 defer 差异见 spec 的偏离登记
X-1…X-12。
"""

from __future__ import annotations

import inspect
import types
import uuid
import warnings
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping, Sequence
from contextlib import nullcontext
from dataclasses import dataclass, replace
from datetime import timedelta
from typing import Any, Literal, Self, Union, get_args, get_origin, get_type_hints

from .contracts import (
    CachePolicy,
    Checkpointer,
    Command,
    NodeError,
    Edge,
    Graph,
    Node,
    CompiledGraph as CompiledGraphProtocol,
    GraphInterrupt,
    GraphRunStream,
    RetryPolicy,
    RunConfig,
    Runtime,
    StateDict,
    StateSnapshot,
    StateUpdate,
    Store,
    StreamWriter,
    TimeoutPolicy,
    TracePolicy,
)
from .contracts.run_stream import AsyncGraphRunStream, GraphRunStreamBetaWarning
from .contracts.types import DeprecatedNodeKwargWarning
from .runtime import (
    Channel,
    EphemeralValue,
    GraphSpec,
    InterruptResult,
    NodeSpec,
    SuperStepResult,
    build_channels,
    parse_state_schema,
    run_graph,
)
from .runtime import _state_read
from .runtime import _time_travel
from .runtime._checkpoint import bind_error_interrupts, reset_error_interrupts
# B29F1 · T024：NodeError 注解读取（L2 私有模块 · :82-84 同款先例纪律）
from .runtime._execution_info import get_node_error
from .runtime._node_cache import _InProcessNodeCache
from .runtime._retry import sync_timeout_unsupported
from .runtime._context import _is_coercible_schema, coerce_context, get_context
from .runtime._execution_info import get_execution_info, get_heartbeat
from .runtime._stream import StreamSession
from .runtime._stream_checkpoint import StreamCheckpointWriter
from .runtime._recursion import resolve_config
from .runtime._span_hook import current_span_tracer
from .runtime._stream_context import (
    bind_run_ids,
    bind_sub_modes,
    bind_subgraph_fanout,
    current_sub_modes,
    current_subgraph_streaming,
    get_stream_writer,
    push_subgraph_event,
    take_subgraph_events,
)
from .runtime._store_context import _get_store_or_none, bind_store
from .runtime._interrupt import current_scratchpad
from .runtime._ns import (
    CHECKPOINT_NS_KEY,
    RESUME_SEED_KEY,
    RESUMING_KEY,
    assemble_task_ns,
    bind_nested,
    current_run_config,
    current_run_saver,
    current_task_ns,
    ns_to_stream_tuple,
    task_ns_segment,
)
from .runtime.superstep import _stream_tick
from .runtime._async_loop import (
    _afirst_graph,
    _aresume_graph,
    _astream_tick,
    arun_graph,
)

_START = "__start__"
_END = "__end__"

#: B29F1 · T035：共享缺省错误处理节点名（上游 ``state.py:99`` 逐字对位）。
_DEFAULT_ERROR_HANDLER_NODE = "__default_error_handler__"


def _get_node_name(node: Any) -> str:
    """节点名字推断 —— 上游 ``_get_node_name``（``state.py:124-128``）**逐字对位**。"""
    try:
        return getattr(node, "__name__", node.__class__.__name__)
    except AttributeError:
        raise TypeError(f"Unsupported node type: {type(node)}")


_RESERVED_CHARS = ("|", ":")


def _validate_checkpointer(checkpointer: Any) -> None:
    """**编译期**校验 ``checkpointer=``（B14F1 · 消解 B7F2 X-4）。

    接受 ``None`` / ``True`` / ``False`` / 满足 L1 ``Checkpointer`` 协议的
    鸭子类型对象；其它抛 ``TypeError``。布尔判定 MUST 用 ``isinstance(x, bool)``
    —— **MUST NOT** 用 ``x in (None, True, False)``（否则 ``0`` / ``1`` 会被
    ``==`` 误接受）。
    """
    if checkpointer is None or isinstance(checkpointer, bool):
        return
    if isinstance(checkpointer, Checkpointer):
        return
    raise TypeError(
        "Invalid checkpointer provided. Expected a BaseCheckpointSaver equivalent "
        "(an object satisfying freegraph.contracts.Checkpointer), True, False, or None. "
        f"Received {type(checkpointer).__name__}."
    )


#: 上游 config 覆盖键的**字面值**（B7F2 增量 · FR-026 · DD-19）。
#: 锚点：``langgraph/_internal/_constants.py:39`` ``CONFIG_KEY_CHECKPOINTER``
#: （research E-57 · 2026-12-14 探针实测）—— 零 langgraph import ⇒ 落字面量。
_CHECKPOINTER_CONFIG_KEY = "__pregel_checkpointer"


def _configurable_mapping(config: Any) -> Mapping[str, Any]:
    """从 ``RunConfig`` / 普通 mapping / ``None`` 提取 ``configurable`` 映射。"""
    configurable = getattr(config, "configurable", None)
    if isinstance(configurable, Mapping):
        return configurable
    if isinstance(config, Mapping):
        raw = config.get("configurable")
        if isinstance(raw, Mapping):
            return raw
    return {}


def _resolve_run_checkpointer(compiled_checkpointer: Any, config: Any) -> Any:
    """运行入口解析 ``CompiledGraph.checkpointer``（B7F2 增量 · FR-026 · DD-19）。

    **四分支顺序逐字 = 上游**（``langgraph/pregel/main.py:2579-2586`` ·
    research E-56 · 怪癖照抄 · 原则 XI）：

    ① ``compiled_checkpointer is False`` ⇒ ``None``（**最优先** · 压过 config 覆盖）；
    ② config 的 ``configurable`` 含字面键 ``"__pregel_checkpointer"`` ⇒ 用 config 值；
    ③ ``compiled_checkpointer is True`` ⇒ **根图** ``RuntimeError``（文案逐字）；
    ④ 否则透传。

    ⚠️ 上游 ``True`` + 覆盖还会走 ``stream()`` 的**子图设置路径**
    （``main.py:2807-2809`` · 裸 config ⇒ ``KeyError('checkpoint_ns')`` · E-56b）；
    freegraph v1 **无子图**（B27F1）⇒ **不复制**该路径（差分 D-03 note · owner
    B27F1）。状态读取 / 时间旅行入口保持既有 ``require_saver`` 口径（bool ⇒ 显式
    ``ValueError`` · R-20 · 零改动）；L2 ``effective_checkpointer`` 的 bool→None
    保留为直调兜底（零改动 · DR-18）。

    ⚠️ **2026-12-15 B27F1 增量（T028 · E-56b 复核结论 · 拆分而不删）**：
    子图已交付 ⇒ 上段「freegraph v1 无子图」为**历史口径**。E-56b 复核
    （FR-021 · Q4 二分支 · 探针 D-17 实证）：freegraph 的子图语境**恒**补丁
    ``checkpoint_ns`` + ``__pregel_checkpointer``（wrapper · data-model §1.3）
    ⇒ 子图 ``True`` 旗标经**分支②** 命中（父 saver 覆盖 · 继承合法）⇒
    **不触达分支③**（根图判词不受波及）；上游 ``KeyError('checkpoint_ns')``
    路径的触发前提（裸 config 无 ns）在 freegraph 子图语境**不存在** ⇒
    **复核结论 = 上游同款行为自然成立**（继承合法 · 正常完成）·
    「KeyError 不复制」注记语义**保持为真** · **X-01 无需偏离登记**
    （行为面对位 · 载体差异登记于追认包 · D-17 判词 = SAME）。
    """
    if compiled_checkpointer is False:
        return None
    configurable = _configurable_mapping(config)
    if _CHECKPOINTER_CONFIG_KEY in configurable:
        return configurable[_CHECKPOINTER_CONFIG_KEY]
    if compiled_checkpointer is True:
        raise RuntimeError("checkpointer=True cannot be used for root graphs.")
    return compiled_checkpointer


# ── B27F1 · T012：子图 wrapper（R-1「节点 wrapper 调子图自有执行入口」·
# 形态① 核心 · 契约 I-3「父循环零感知」—— L2 调度核心零子图分支 ·
# ns / checkpointer 继承 / stream 扇出全部经**补丁 config + contextvar** 注入）──


def _state_channel_keys(channels: Mapping[str, Any]) -> tuple[str, ...]:
    """非路由通道键集（输入 / 输出过滤判据 · ``_full_state`` 的
    ``EphemeralValue`` 扣除同款口径 · B27F1）。"""
    return tuple(
        key
        for key, channel in channels.items()
        if not isinstance(channel, EphemeralValue)
    )


def _drive_child_streamed(
    child_graph: "CompiledGraph",
    child_input: StateDict | None,
    patched: RunConfig,
    task_ns: str,
) -> dict[str, Any]:
    """**stream 父会话下**的子图驱动（R-9 · DuplexStream 等价物）。

    * 驱动路径 = 子图自有 ``_stream_main_loop``（**不持久化** = stream v1
      语义 · ``StreamSession`` 边界）；模式 = 父模式 ∪ ``{"updates",
      "values"}``（updates ⇒ 中断信封探测 · values ⇒ 终值捕获）；
    * 事件**双落**：父模式内的事件 ``push_subgraph_event`` 进收集器（父内环
      每轮 tick 后排空 · **子层先于父层** · P-hitl / D-09）；收集器未绑定
      （``subgraphs=False``）⇒ no-op 弃置（I-10「非 subgraphs 路径零改动」）；
    * 中断信封（updates 档 ``{"__interrupt__": …}``）⇒ **重抬**
      ``GraphInterrupt``（子层 ``_stream_main_loop`` 把中断转成事件后 break
      —— wrapper 据此恢复「挂起向上传播」语义 · 根层捕获/抑制零改动 F-9）。
    """
    ns_tuple = ns_to_stream_tuple(task_ns)
    parent_modes = current_sub_modes()
    modes = tuple(dict.fromkeys((*parent_modes, "updates", "values")))
    run_id = uuid.uuid4().hex
    interrupts: tuple[Any, ...] | None = None
    final: dict[str, Any] | None = None
    for envelope in child_graph._stream_main_loop(
        child_input, patched, modes, run_id
    ):
        mode = envelope["stream_mode"]
        payload = envelope["payload"]
        if (
            mode == "updates"
            and isinstance(payload, dict)
            and "__interrupt__" in payload
        ):
            interrupts = tuple(payload["__interrupt__"])
        elif (
            mode == "values"
            and isinstance(payload, dict)
            and "__interrupt__" not in payload
        ):
            final = dict(payload)
        if mode in parent_modes:
            push_subgraph_event(ns_tuple, envelope)
    if interrupts is not None:
        raise GraphInterrupt(interrupts)
    return final if final is not None else {}


def _make_subgraph_runner(
    child_graph: "CompiledGraph",
    *,
    parent_keys: tuple[str, ...],
    child_keys: tuple[str, ...],
) -> Callable[[dict[str, Any]], dict[str, Any]]:
    """**子图 wrapper 工厂**（T012 · data-model §1.2 六职责逐条落地）。

    返回的 ``NodeSpec.run`` 载体（``run`` callable 语义不变 · 零新增字段）：

    ① 父任务 ns → 子 loop ns（= 本任务 ``task_checkpoint_ns`` ·
       :func:`~freegraph.runtime._ns.current_task_ns` · T007 绑定）；
    ② 父已解析 saver → ``__pregel_checkpointer`` 补丁（R-3 · 子图侧
       :func:`_resolve_run_checkpointer` **分支②** 命中 · 四分支判据零改动
       F-7 —— 子图 ``True`` 旗标 = 合法继承 · 不触根图失败路径）；
    ③ stream 扇出（``_drive_child_streamed`` · R-9）；
    ④ 嵌套旗标置位（:func:`bind_nested` · R-4① 抑制门消费）；
    ⑤ 调子图自有执行入口（invoke 形态 = L2 ``run_graph`` 持久化谱系 ·
       stream 形态 = 子图 ``_stream_main_loop`` 不持久化）；
    ⑥ 子图终值 → 节点结果（**父键过滤** · 上游探针 B 实证：子额外键丢弃 ·
       既有合并路径零改动）。

    **resume 种子**（R-5）：本任务现场带 ``existing`` 且 ``resume`` 非空
    ⇒ pinned 模式（输入 ``None`` + ``__pregel_resume_seed__`` /
    ``__pregel_resuming__`` 补丁键）；成功后**消费**现场 resume
    （上游 ``get_null_resume(consume=True)`` 先例 · 环回新鲜度）。

    **冒泡写回**：``GraphInterrupt`` 穿透 ⇒ 载荷写回本任务现场
    ``existing``（根层 ``_produced_interrupts`` 身份判定 / ``_write_suspend``
    写侧的零改动前提）⇒ 重抬。

    ⚠️ **每次调用独立构造补丁 config**（KR-8 无共享可变态 · 复用安全）。
    """

    def _subgraph_run(node_input: dict[str, Any]) -> dict[str, Any]:
        # ⓪ 现场读取（R-1 contextvar 注入 · 每任务 copy_context 继承）
        run_config = current_run_config()
        parent_saver = current_run_saver()
        scratchpad = current_scratchpad()
        task_ns = current_task_ns()
        seed = list(scratchpad.resume) if scratchpad is not None else []
        pinned = (
            bool(seed)
            and scratchpad is not None
            and scratchpad.existing is not None
        )
        # ① 补丁 config（data-model §1.3 键表 · thread_id / recursion_limit
        # **继承不扣减**（上游 merge_configs :711-714 对位 · R-11））
        configurable = (
            dict(run_config.configurable) if run_config is not None else {}
        )
        configurable.pop("checkpoint_id", None)  # 上游 CHECKPOINT_ID: None 对位
        configurable[CHECKPOINT_NS_KEY] = task_ns
        if parent_saver is not None:
            configurable[_CHECKPOINTER_CONFIG_KEY] = parent_saver
        if pinned:
            configurable[RESUME_SEED_KEY] = seed
            configurable[RESUMING_KEY] = True
        patched = RunConfig(
            thread_id=(
                run_config.resolved_thread_id() if run_config is not None else None
            ),
            context=(run_config.context if run_config is not None else None),
            metadata=(run_config.metadata if run_config is not None else {}),
            tags=(run_config.tags if run_config is not None else ()),
            configurable=configurable,
            max_concurrency=(
                run_config.max_concurrency if run_config is not None else None
            ),
            recursion_limit=(
                run_config.recursion_limit if run_config is not None else 10007
            ),
        )
        # ② 输入过滤（共享键交集 · 上游探针 B 实证：子只见共享键 ·
        # pinned ⇒ None = 会话连续 / 恢复重入）
        child_input: StateDict | None = (
            None
            if pinned
            else {key: node_input[key] for key in child_keys if key in node_input}
        )
        # ⑤ 驱动（双路径 · I-3 父循环零感知）
        try:
            with bind_nested():
                if current_subgraph_streaming():
                    final_state = _drive_child_streamed(
                        child_graph, child_input, patched, task_ns
                    )
                else:
                    child_saver = _resolve_run_checkpointer(
                        child_graph.checkpointer, patched
                    )
                    result = run_graph(
                        child_graph._spec,
                        child_input,
                        checkpointer=child_saver,
                        config=patched,
                        node_cache=child_graph._effective_node_cache(),
                    )
                    final_state = dict(result.state)
        except GraphInterrupt as exc:
            # 冒泡载荷写回（根层 _produced_interrupts / _write_suspend 的
            # 零改动前提 · I-5）⇒ 重抬（根层捕获/抑制/挂起路径零改动 F-9）
            if scratchpad is not None and exc.args and exc.args[0]:
                scratchpad.existing = exc.args[0][0]
                # ── 2026-12-16 增量（FR-027 / DR-15 · 拆分而不删）：**完整**
                # 冒泡元组写回 ⇒ 根层 _produced_interrupts 据 bubbled 如实产出
                # 逐载荷条目（跨层挂起计数如实化 I-16 · E-32① 根因修复）；
                # existing = 首载荷的既有口径**不变**（pinned 判据 / I-5 前提）。──
                scratchpad.bubbled = tuple(exc.args[0])
            raise
        # resume 消费语义（上游 get_null_resume(consume=True) 先例 ·
        # 环回新鲜度：成功交付后清空现场 resume ⇒ 下次触发 = 新鲜会话）
        if scratchpad is not None and seed:
            scratchpad.resume = []
        # ⑥ 输出过滤（父键过滤 · 上游探针 B 实证：子额外键丢弃 · MUST NOT
        # 触发未知键失败）
        return {
            key: final_state[key] for key in parent_keys if key in final_state
        }

    # ── B9F1 增量 · T051：认领判据标记 —— 本闭包即子图节点的 ``NodeSpec.run``
    # 载体（:2603 装配点）⇒ 父图任务执行现场（superstep ``_guarded``）以本标记
    # 识别「wrapper 任务」（认领判据 = PARENT 哨兵 + wrapper 任务 · research
    # D-11 · 上游 ``pregel/_retry.py:622`` 认领对位）。──
    _subgraph_run.__freegraph_subgraph__ = True
    _subgraph_run.__freegraph_async_capable__ = True
    return _subgraph_run


def _aggregate_subgraph_states(
    graph: "CompiledGraph",
    snapshot: StateSnapshot,
    saver: Any,
    cfg: RunConfig,
) -> StateSnapshot:
    """**B27F1 · T020**：``get_state(subgraphs=True)`` 的子图聚合
    （上游 ``main.py:1392-1466`` 母版对位 · 探针 C 2026-12-15 实证形状）。

    * 子图节点（发现面 = ``NodeRecord.action`` 为 ``CompiledGraph`` 直接检查 ·
      R-7⑤）的 task ``.state`` 挂**子图最新快照**（递归聚合）；
    * 子层 ns = ``assemble_task_ns(loop_ns, task.name, seg(thread, task_key))``
      —— task_key 权威 = ``task.id``（next 来源 · ``_state_read`` 头注）；
    * fan-out 来源 task 的 id 域差异 ⇒ 子层查无 ⇒ ``state=None``（graceful ·
      登记边界）；
    * 无子图节点 / 子层查无 ⇒ **原快照逐字返回**（零开销路径）。
    """
    thread_id = cfg.resolved_thread_id()
    loop_ns = cfg.configurable.get("checkpoint_ns") or ""
    new_tasks: list[Any] = []
    changed = False
    for task in snapshot.tasks:
        record = graph._builder_spec.node_records.get(task.name)
        child_graph = (
            record.action
            if record is not None and isinstance(record.action, CompiledGraph)
            else None
        )
        if child_graph is None:
            new_tasks.append(task)
            continue
        task_key = task.id
        child_ns = assemble_task_ns(
            loop_ns, task.name, task_ns_segment(thread_id, task_key)
        )
        child_cfg = RunConfig(
            thread_id=thread_id,
            configurable={"checkpoint_ns": child_ns},
        )
        child_tuple = saver.get_tuple(child_cfg)
        if child_tuple is None:
            new_tasks.append(task)
            continue
        child_snapshot = _state_read.assemble_snapshot(
            child_tuple.snapshot,
            child_tuple.scheduler,
            child_tuple.pending_writes,
            apply_values=True,
            spec=child_graph._spec,
        )
        child_snapshot = _aggregate_subgraph_states(
            child_graph, child_snapshot, saver, child_cfg
        )
        new_tasks.append(task._replace(state=child_snapshot))
        changed = True
    if not changed:
        return snapshot
    return replace(snapshot, tasks=tuple(new_tasks))


_TRACE_OWN = "OWN"
_TRACE_MASK = "MASK"
_TRACE_LEGACY_DIRECT = "LEGACY_DIRECT"
_TRACE_NONE = "NONE"


def _trace_mode(tracer: Any) -> str:
    """单一共享守卫：OWN / MASK / LEGACY_DIRECT / NONE（B19F1 · T031）。"""
    if tracer is not None:
        return _TRACE_OWN
    if current_span_tracer() is None:
        return _TRACE_NONE
    from .observability._inject import b19f1_scope_active

    return _TRACE_MASK if b19f1_scope_active() else _TRACE_LEGACY_DIRECT

#: L1 协议别名（仅用于静态检查 / 文档；实现体类同名但**不继承**它 ⇒ 结构化子类型）。
_COMPILED_GRAPH_PROTOCOL = CompiledGraphProtocol


@dataclass(frozen=True)
class _NodeRecord:
    """一个节点登记项（构建期持有，不调用其 ``action``）。"""

    name: str
    action: Callable[..., Any]
    defer: bool = False
    metadata: Mapping[str, Any] | None = None
    destinations: tuple[tuple[str, str | None], ...] = ()
    # ── B29F1 节点策略字段（2026-12-12 · **加性扩展** · 带缺省 · data-model §1.2 ·
    #    research R-1 · ``defer`` 先例同款读法）──────────────────────────────────
    #: 每节点输入收窄声明（``_build_spec`` 消费 · ``parse_state_schema`` 通用判据 ·
    #: B4F1 FR-104 承接 · 无 schema 形态特判）。
    input_schema: Any = None
    retry_policy: RetryPolicy | Sequence[RetryPolicy] | None = None
    cache_policy: CachePolicy | None = None
    error_handler: Callable[..., Any] | None = None
    error_handler_node: str | None = None
    #: **调用时已 coerce**（``add_node`` 即校验 · 上游 ``state.py:776`` 时机对位）。
    timeout: TimeoutPolicy | None = None
    trace_policy: TracePolicy | None = None
    #: 错误处理隐藏节点标志（``__error_handler__{name}`` /
    #: ``__default_error_handler__``）。
    is_error_handler: bool = False


@dataclass(frozen=True)
class _ConditionalEdgeDraft:
    """一条条件边的构建期草稿。"""

    source: str
    path: Callable[..., Any]
    path_map: dict[Hashable, str] | None
    branch_name: str


@dataclass(frozen=True)
class _ConditionalEdgeSpec:
    """冻结的条件边规格（``_BuilderSpec.conditional_edges`` 的元素）。"""

    source: str
    branch: str
    path: Callable[..., Any]
    path_map: dict[Hashable, str] | None
    targets: tuple[str, ...]
    route_channels: tuple[str, ...]


@dataclass(frozen=True)
class _BuilderSpec:
    """构建器 → B7F2 的唯一冻结内部规格。"""

    channels: dict[str, Channel]
    nodes: dict[str, NodeSpec]
    node_records: dict[str, _NodeRecord]
    edges: dict[str | tuple[str, ...], tuple[str, ...]]
    conditional_edges: tuple[_ConditionalEdgeSpec, ...]
    # 2026-12-10 增量（L-8 · FR-025 · D-13）：``context_schema`` 的传输位
    # （additive 带缺省 ⇒ 既有构造调用点零改动；``CompiledGraph`` 持有面
    # 12 键冻结不动——schema 经本字段而非新实例属性到达运行入口）。
    context_schema: Any = None


@dataclass(frozen=True)
class _EdgeGroup:
    """图导出中间体：一条「边组」（B22F1 · 仅 L3 内部）。"""

    sources: tuple[str, ...]
    target: str
    data: str | None = None
    conditional: bool = False


def _branch_name(path: Callable[..., Any]) -> str:
    """按上游同款规则取分支名（普通 callable 的 ``.name`` **不参与**）。"""
    name = getattr(path, "__name__", None)
    if not isinstance(name, str) or not name or name == "<lambda>":
        return "condition"
    return name


def _infer_command_destinations(action: Callable[..., Any]) -> tuple[str, ...]:
    """从节点返回注解推断 ``Command[Literal[...]]`` 的目标（B22F1）。

    与上游 ``langgraph/graph/state.py:810-858`` 同款：仅函数 / 方法 / 有方法
    ``__call__`` 的可调用对象参与；先取 ``__call__`` 的 hints，再回退 action 本身；
    任何解析异常都**静默降级为无声明**（MUST NOT 让登记失败）。
    """
    call = getattr(action, "__call__", None)
    if not (
        inspect.isfunction(action)
        or inspect.ismethod(action)
        or inspect.ismethod(call)
    ):
        return ()
    try:
        hints = (get_type_hints(call) if call is not None else None) or get_type_hints(
            action
        )
    except (NameError, TypeError, StopIteration):
        return ()

    rtn = hints.get("return")
    if rtn is None:
        return ()
    origin = get_origin(rtn)
    if origin in (Union, types.UnionType):
        for arg in get_args(rtn):
            if get_origin(arg) is Command:
                rtn = arg
                origin = get_origin(rtn)
                break
    if origin is not Command:
        return ()
    args = get_args(rtn)
    if not args:
        return ()
    literal = args[0]
    if get_origin(literal) is not Literal:
        return ()
    return tuple(get_args(literal))


def _normalize_destinations(
    value: Mapping[str, str] | Sequence[str],
) -> tuple[tuple[str, str | None], ...]:
    """把**显式** ``destinations`` 归一为 ``(target, label | None)``（B22F1）。

    ``None`` 不在此处理——``add_node`` 必须先判 ``destinations is None`` 再决定
    是否调用推断（否则「未提供」与「显式空」不可区分）。
    """
    if isinstance(value, Mapping):
        normalized: list[tuple[str, str | None]] = []
        for target, label in value.items():
            if not isinstance(target, str) or not isinstance(label, str):
                raise TypeError("destinations mapping must be dict[str, str]")
            normalized.append((target, label))
        return tuple(normalized)
    if isinstance(value, (str, bytes)):
        raise TypeError("destinations must be a non-str sequence or a dict[str, str]")
    if isinstance(value, Sequence):
        normalized = []
        for target in value:
            if not isinstance(target, str):
                raise TypeError("destinations sequence elements must be str")
            normalized.append((target, None))
        return tuple(normalized)
    raise TypeError("destinations must be a non-str sequence or a dict[str, str]")


def _normalize_path_map(
    path: Callable[..., Any],
    path_map: Any,
) -> dict[Hashable, str] | None:
    """把 ``path_map`` 归一化为 ``dict[Hashable, str] | None``。

    * ``dict`` ⇒ 校验 value 全为 ``str`` 后**浅拷贝**；
    * ``list`` ⇒ 校验元素全为 ``str`` 后归一化为 ``{name: name}``；
    * ``None`` ⇒ 仅当 ``path`` 的返回注解为 ``Literal[...]`` 时推断；
    * 其它类型 / 非法元素 / 非法 value ⇒ 立即 ``TypeError``。
    """
    if isinstance(path_map, dict):
        if any(not isinstance(value, str) for value in path_map.values()):
            raise TypeError("path_map dict values must be str")
        return dict(path_map)
    if isinstance(path_map, list):
        if any(not isinstance(value, str) for value in path_map):
            raise TypeError("path_map list elements must be str")
        return {name: name for name in path_map}
    if path_map is not None:
        raise TypeError(
            "path_map must be list[str], dict[Hashable, str] or None, "
            f"got {type(path_map).__name__}"
        )
    try:
        return_type = get_type_hints(path).get("return")
    except Exception:
        return None
    if get_origin(return_type) is not Literal:
        return None
    names = get_args(return_type)
    if not names or any(not isinstance(name, str) for name in names):
        return None
    return {name: name for name in names}


def _static_points(value: Any, field_name: str) -> Any:
    """静态断点入口层**容器形态门**（B7F2 · CV-11 · DR-5）。

    * ``None`` ⇒ ``()``（关闭）；
    * ``str`` / ``list`` ⇒ **原样透传**（元素级与裸字符串失败信号由
      :class:`GraphSpec` 的归一函数产出 ⇒ B13F1 D-2 的「逐字同款」）；
    * 其它容器（``tuple`` / ``set`` / ``dict`` / 数值 …）⇒ 内置 ``TypeError``。

    这是 ``compile()`` 内**唯一**自写的图结构判定；其余校验全部委托
    ``_build_spec()`` / ``GraphSpec.__post_init__``（单一真源）。
    """
    if value is None:
        return ()
    if isinstance(value, (str, list)):
        return value
    raise TypeError(
        f"{field_name} must be '*' or a list of node names, "
        f"got {type(value).__name__} (V-22)"
    )


def _graph_spec_from(
    builder_spec: _BuilderSpec,
    interrupt_before: Any,
    interrupt_after: Any,
    conditional_edges: dict[str, tuple[dict[str, Any], ...]] | None = None,
) -> GraphSpec:
    """把 :class:`_BuilderSpec` 适配为 L2 的 :class:`GraphSpec`（B7F2 · DD-04/05）。

    * ``channels`` 用**新映射**（同一批模板对象 ⇒ 运行期增补不污染构建器快照）；
    * ``nodes`` 原样搬运（``NodeSpec`` 同构）；
    * ``edges`` **仅**对 ``str``（单源）键过滤 ``END`` 目标；过滤后目标元组为空
      的源键**整体移除**；``tuple``（多源）键**原样透传**（交 V-16 显式失败）；
    * ``conditional_edges`` —— **B8F1**（裁定 14 · 承接条款 **H-3**）⇒ **填入**
      ``_conditional_mapping()`` 的结果（plain mapping · 外层 key = 源节点名 ·
      内层 = **tuple** of **恰 5 键** dict）⇒ ⇒ ⇒ **零新增编译产物私有字段**
      ⇒ ⇒ ⇒ **V-8 已放宽**（该字段**非空**不再��构造期失败）⇒ ⇒ ⇒
      **零重新归一化**（L2 MUST NOT 重新归一化 ``path_map``）。
    """
    edges: dict[str | tuple[str, ...], tuple[str, ...]] = {}
    for key, targets in builder_spec.edges.items():
        if isinstance(key, str):
            kept = tuple(target for target in targets if target != _END)
            if kept:
                edges[key] = kept
            continue
        edges[key] = targets
    return GraphSpec(
        channels=dict(builder_spec.channels),
        nodes=dict(builder_spec.nodes),
        edges=edges,
        conditional_edges=dict(conditional_edges or {}),
        interrupt_before=interrupt_before,
        interrupt_after=interrupt_after,
    )


def _conditional_mapping(
    builder_spec: _BuilderSpec,
) -> dict[str, tuple[dict[str, Any], ...]]:
    """把条件边机械翻译为 plain mapping（B7F2 · B6F1 D-2 形状逐字）。

    外层 key = 源节点名（首次出现顺序）；内层每项**恰 5 键**、顺序 = 登记顺序；
    ``branch`` 取自 :attr:`_ConditionalEdgeSpec.branch`（**MUST NOT** 重新推断）；
    ``path_map`` / ``targets`` / ``route_channels`` 原样搬运（零归一化、零过滤）。
    """
    grouped: dict[str, list[dict[str, Any]]] = {}
    for spec in builder_spec.conditional_edges:
        grouped.setdefault(spec.source, []).append(
            {
                "branch": spec.branch,
                "path": spec.path,
                "path_map": spec.path_map,
                "targets": spec.targets,
                "route_channels": spec.route_channels,
            }
        )
    return {source: tuple(items) for source, items in grouped.items()}


def _full_state(spec: GraphSpec, sparse: Mapping[str, Any]) -> dict[str, Any]:
    """**「完整状态」的归一** —— 稀疏视图 ⇒ 键集 == **有值 key 集**的普通 ``dict``。

    **单一实现点**（契约 **CF-01** / R-10 · B7F3 增量 **FR-111**）⇒ ⇒ 下游
    **B8F2** 的 ``stream(values)`` MUST **复用**它 ⇒ ⇒ **MUST NOT** 另写一份
    补齐 / 省略逻辑（values 档口径同步为「省略无值 key」· 与上游同款）。

    * **「有值」的判定 = 稀疏视图在位**（上游实测 **E-11** 定案）：从未被写的
      **归约型**通道的类型空值（``[]`` / ``0``）在稀疏视图里**在位** ⇒ **原样保留**
      （契约 R-06 · **MUST NOT** 省略 · **MUST NOT** 改写成 ``None``）；**缺席**于
      稀疏视图的 key（未写的覆盖型 / LastValue）⇒ **省略**（与上游同款 · 取代旧
      口径的「填 ``None`` 补齐」· 裁定 19）；
    * 键集 = ``spec.channels`` **扣除**路由型通道 ∩ **有值 key 集** ⇒ ⇒ 路由通道的
      判定 MUST 沿用 **B7F1 的冻结口径**（``isinstance(channel, EphemeralValue)``）
      ⇒ ⇒ **MUST NOT** 用「``branch:to:`` 前缀」之类**名称启发式** ⇒ ⇒
      **MUST NOT** 依赖「节点订阅集」（间接口径）；
    * 顺序 = 通道表的键顺序（= **schema 声明顺序** + 路由通道）⇒ ⇒ 扣除后
      **自然**得到 schema 声明顺序（**不重排** · 上游同款）；
    * **「值为 ``None``」** ≠ 「无值」⇒ 被写成 ``None`` 的通道在稀疏视图里**在位**
      ⇒ **原样保留**（上游同款：``None`` ≠ ``MISSING``）；
    * ``"__interrupt__"`` 键（挂起时）⇒ ⇒ **保留**（追加在末尾 · **不覆盖** ·
      **不重排**）⇒ ⇒ **无挂起**时**不出现**。

    ⚠️ **返回值可安全回喂**（B7F3 增量 **FR-112**）：省略无值 key ⇒ 回喂**不注入**
    ``None`` ⇒ **与上游同款**（实测 E-5）⇒ 可**原样**作为下一次 ``invoke`` 的输入。
    """
    out: dict[str, Any] = {}
    for key, channel in spec.channels.items():
        if isinstance(channel, EphemeralValue):
            continue
        if key in sparse:
            out[key] = sparse[key]
    if "__interrupt__" in sparse:
        out["__interrupt__"] = sparse["__interrupt__"]
    return out


def _export_nodes(
    spec: GraphSpec,
    builder_spec: _BuilderSpec,
    interrupt_before: Sequence[str],
    interrupt_after: Sequence[str],
) -> list[Node]:
    """构造 ``Graph.nodes``（B22F1 · 上游 ``_draw.py:221-236`` 同款）。"""
    before = set(interrupt_before)
    after = set(interrupt_after)
    nodes: list[Node] = [Node(id=_START)]
    for name in spec.nodes:
        record = builder_spec.node_records[name]
        metadata = dict(record.metadata or {})
        if record.defer:
            metadata["defer"] = True
        if name in before and name in after:
            metadata["__interrupt"] = "before,after"
        elif name in before:
            metadata["__interrupt"] = "before"
        elif name in after:
            metadata["__interrupt"] = "after"
        nodes.append(Node(id=name, name=name, metadata=metadata))
    nodes.append(Node(id=_END))
    return nodes


def _export_groups(
    spec: GraphSpec,
    builder_spec: _BuilderSpec,
    conditional_edges: Mapping[str, tuple[dict[str, Any], ...]],
) -> list[_EdgeGroup]:
    """把静态 / 条件 / 节点声明边归一为 ``_EdgeGroup``（保序）。"""
    groups: list[_EdgeGroup] = []
    for key, targets in spec.edges.items():
        sources = (key,) if isinstance(key, str) else tuple(key)
        for target in targets:
            groups.append(_EdgeGroup(sources=sources, target=target))
    # ``_spec.edges`` 过滤了单源 END ⇒ 从完整冻结快照恢复。
    for key, targets in builder_spec.edges.items():
        if not isinstance(key, str):
            continue
        for target in targets:
            if target == _END:
                groups.append(_EdgeGroup(sources=(key,), target=target))
    for source, items in conditional_edges.items():
        for item in items:
            branch = item["branch"]
            for target in item["targets"]:
                groups.append(
                    _EdgeGroup(
                        sources=(source,),
                        target=target,
                        data=branch,
                        conditional=True,
                    )
                )
    for name in spec.nodes:
        for target, label in builder_spec.node_records[name].destinations:
            groups.append(
                _EdgeGroup(
                    sources=(name,),
                    target=target,
                    data=label,
                    conditional=True,
                )
            )
    return groups


def _export_edges(groups: Sequence[_EdgeGroup], spec: GraphSpec) -> tuple[Edge, ...]:
    """静态可达闭包 + 终结补边 + 去重（B22F1 契约 §3）。"""
    reachable = {_START}
    changed = True
    while changed:
        changed = False
        for group in groups:
            if group.target in reachable:
                continue
            if all(source in reachable for source in group.sources):
                reachable.add(group.target)
                changed = True

    edges: list[Edge] = []
    for group in groups:
        if not all(source in reachable for source in group.sources):
            continue
        for source in group.sources:
            if source == _END:
                continue
            edges.append(
                Edge(
                    source=source,
                    target=group.target,
                    data=group.data,
                    conditional=group.conditional,
                )
            )

    outgoing = {edge.source for edge in edges}
    for name in spec.nodes:
        if name in reachable and name not in outgoing:
            edges.append(Edge(source=name, target=_END))

    deduped: dict[tuple[str, str], Edge] = {}
    order: list[tuple[str, str]] = []
    for edge in edges:
        key = (edge.source, edge.target)
        if key not in deduped:
            deduped[key] = edge
            order.append(key)
        elif edge.conditional and not deduped[key].conditional:
            deduped[key] = edge
    return tuple(deduped[key] for key in order)


def _export_graph(
    spec: GraphSpec,
    builder_spec: _BuilderSpec,
    conditional_edges: Mapping[str, tuple[dict[str, Any], ...]],
    interrupt_before: Sequence[str],
    interrupt_after: Sequence[str],
    *,
    xray: int | bool = False,
) -> Graph:
    """从编译期冻结快照导出自有 ``Graph``（B22F1 · 零执行）。

    ⚠️ **2026-12-15 B27F1 增量（T031/T032 · 拆分而不删）**：``xray`` 由
    「仅签名兼容（值被忽略）」升级为**递归数据面**（R-7 · I-8）——
    ``bool(xray)`` 为真 ⇒ 子图占位节点按上游 ``_draw.py:257-275`` 同构
    **拍平/替换**（:func:`_flatten_subgraphs`）；深度语义 =
    ``child_xray = xray if (isinstance(xray, bool) or xray <= 0) else
    xray - 1``（data-model §2.5 逐字 · P-xray/B3 探针实证：正 int 递减 ·
    ``True``/负 int 不限 · ``0``/``False`` falsy 不穿透）。缺省路径
    （``xray=False``）**逐字不变**（KEEP-3）。
    """
    nodes = _export_nodes(spec, builder_spec, interrupt_before, interrupt_after)
    groups = _export_groups(spec, builder_spec, conditional_edges)
    graph = Graph(nodes=tuple(nodes), edges=_export_edges(groups, spec))
    if not xray:
        return graph
    child_xray: int | bool = (
        xray if (isinstance(xray, bool) or xray <= 0) else xray - 1
    )
    return _flatten_subgraphs(graph, builder_spec, child_xray)


def _single_sourceless(
    node_ids: Iterable[str], edges: Sequence[Edge]
) -> str | None:
    """唯一**无入边**节点（上游 ``first_node()`` 语义 ·
    ``langchain_core/runnables/graph.py:459-469``：多于一个或零个 ⇒
    ``None``）。"""
    targets = {edge.target for edge in edges}
    candidates = [nid for nid in node_ids if nid not in targets]
    return candidates[0] if len(candidates) == 1 else None


def _single_sinkless(
    node_ids: Iterable[str], edges: Sequence[Edge]
) -> str | None:
    """唯一**无出边**节点（上游 ``last_node()`` 语义 · :471-481）。"""
    sources = {edge.source for edge in edges}
    candidates = [nid for nid in node_ids if nid not in sources]
    return candidates[0] if len(candidates) == 1 else None


def _replace_subgraph_node(
    name: str,
    nodes: dict[str, Node],
    edges: list[Edge],
    child_graph: Graph,
) -> bool:
    """**替换三条件**（上游 ``_draw.py:257-275`` 同构 · data-model §1.6）：
    子图节点数 > 1 ∧ 占位存在 ∧ trim 首尾后首尾唯一；满足 ⇒ 哨兵按需
    trim（上游 ``trim_first_node``/``trim_last_node`` 同构：首/尾节点
    出/入边恰一 ∧ 排除后首/尾仍在）⇒ 前缀拍平 + 占位边重指；否则
    **保留占位**（MUST NOT 强行拍平 · KR-4）。

    返回是否发生替换。⚠️ 多入口/多出口子图 ⇒ trim 不生效 ⇒ 哨兵**保留**
    并前缀（上游 B2 探针 2026-12-15 实证同款）。
    """
    if len(child_graph.nodes) <= 1:  # 条件①
        return False
    c_nodes: dict[str, Node] = {node.id: node for node in child_graph.nodes}
    c_edges: list[Edge] = list(child_graph.edges)
    # 条件③：first/last 唯一（含哨兵 —— 上游 first_node/last_node 同语义）
    first = _single_sourceless(c_nodes, c_edges)
    last = _single_sinkless(c_nodes, c_edges)
    if first is None or last is None:
        return False
    # trim_first（上游 :483-494 同构：出边恰一 ∧ 排除后仍有唯一无入边）
    if sum(1 for e in c_edges if e.source == first) == 1:
        rest_ids = [nid for nid in c_nodes if nid != first]
        rest_edges = [
            e
            for e in c_edges
            if e.source != first and e.target != first
        ]
        if _single_sourceless(rest_ids, rest_edges) is not None:
            del c_nodes[first]
            c_edges = rest_edges
    # trim_last（上游 :496-507 同构）
    if sum(1 for e in c_edges if e.target == last) == 1:
        rest_ids = [nid for nid in c_nodes if nid != last]
        rest_edges = [
            e for e in c_edges if e.source != last and e.target != last
        ]
        if _single_sinkless(rest_ids, rest_edges) is not None:
            del c_nodes[last]
            c_edges = rest_edges
    # 前缀拍平（id = ``f"{name}:{child_id}"`` · name = 末段 · metadata 搬运）
    prefixed_nodes: dict[str, Node] = {}
    for child_id, child_node in c_nodes.items():
        new_id = f"{name}:{child_id}"
        prefixed_nodes[new_id] = Node(
            id=new_id,
            name=new_id.rsplit(":", 1)[-1],
            metadata=dict(child_node.metadata or {}),
        )
    prefixed_edges = [
        Edge(
            source=f"{name}:{edge.source}",
            target=f"{name}:{edge.target}",
            data=edge.data,
            conditional=edge.conditional,
        )
        for edge in c_edges
    ]
    # 占位边重指（上游 :269-275 同款：source==占位 ⇒ 尾 · target==占位 ⇒ 首）
    part_first = _single_sourceless(prefixed_nodes, prefixed_edges)
    part_last = _single_sinkless(prefixed_nodes, prefixed_edges)
    if part_first is None or part_last is None:
        return False  # 环等病态形态 ⇒ 保留占位（graceful）
    for index, edge in enumerate(edges):
        source, target = edge.source, edge.target
        if source == name:
            source = part_last
        if target == name:
            target = part_first
        if (source, target) != (edge.source, edge.target):
            edges[index] = Edge(
                source=source,
                target=target,
                data=edge.data,
                conditional=edge.conditional,
            )
    # 子图内部边入列（上游 extend 同款 · 父边重指在前 · B2 探针序对位）
    edges.extend(prefixed_edges)
    del nodes[name]
    nodes.update(prefixed_nodes)
    return True


def _flatten_subgraphs(
    graph: Graph, builder_spec: _BuilderSpec, child_xray: int | bool
) -> Graph:
    """**xray 拍平入口**（T032 · R-7）：发现面 = ``NodeRecord.action`` 为
    ``CompiledGraph`` 的**直接检查**（结构 DIFF ③ 登记 · 上游深 BFS
    ``find_subgraph_pregel`` 不复制）；wrapper 形态（form②）子图**不进**
    （用户自管语义 · R-7⑤）。子图导出 = ``child.get_graph(xray=
    child_xray)``（**递归** · 深度语义逐层递减）。"""
    nodes = {node.id: node for node in graph.nodes}
    edges = list(graph.edges)
    changed = False
    for name in list(nodes):
        record = builder_spec.node_records.get(name)
        if record is None or not isinstance(record.action, CompiledGraph):
            continue
        child_graph = record.action.get_graph(xray=child_xray)
        if _replace_subgraph_node(name, nodes, edges, child_graph):
            changed = True
    if not changed:
        return graph
    return Graph(nodes=tuple(nodes.values()), edges=tuple(edges))


_STREAM_MODES: frozenset[str] = frozenset(
    {"values", "updates", "checkpoints", "tasks", "debug", "messages", "custom"}
)


def _normalize_stream_modes(
    stream_mode: str | Sequence[str] | None,
) -> tuple[str, ...]:
    """校验并归一 ``stream_mode``（调用时完成 · 契约 §7）。"""
    if stream_mode is None:
        return ("updates",)
    if isinstance(stream_mode, str):
        values = (stream_mode,)
    elif isinstance(stream_mode, Sequence):
        values = tuple(stream_mode)
    else:
        raise TypeError(
            "stream_mode must be a str, a sequence of str, or None, "
            f"got {type(stream_mode).__name__}"
        )
    if not values:
        raise ValueError(
            "stream_mode must not be an empty sequence; "
            f"legal values: {sorted(_STREAM_MODES)}"
        )
    for value in values:
        if not isinstance(value, str):
            raise TypeError(
                "stream_mode sequence items must be str, "
                f"got {type(value).__name__}"
            )
        if value not in _STREAM_MODES:
            raise ValueError(
                f"invalid stream_mode {value!r}; legal values: {sorted(_STREAM_MODES)}"
            )
    return tuple(dict.fromkeys(values))


def _event(
    stream_mode: str,
    payload: Any,
    run_id: str,
    thread_id: str | None,
) -> dict[str, Any]:
    """构造四键事件信封（唯一形态 · 契约 §2）。"""
    return {
        "stream_mode": stream_mode,
        "payload": payload,
        "run_id": run_id,
        "thread_id": thread_id,
    }


def _v2_envelope(
    event: dict[str, Any], ns: tuple[str, ...] = ()
) -> dict[str, Any]:
    """把 v1 四键信封转换为 **v2 统一信封**（FR-038 · D-16 · 契约 §11.1）。

    键集以 **E-19 实测为准**（2026-12-10 · `langgraph 1.2.11`）：

    * ``values`` ⇒ ``{type, ns, data, interrupts}`` + ``run_id`` + ``thread_id``（六键）；
      收尾 ``__interrupt__`` 从 ``data`` **pop 进 ``interrupts`` 键**（上游同款
      ``main.py:4221-4227`` · E-24）——``payload`` 是 ``_full_state`` 的新 dict，pop 安全；
    * 其余六档 ⇒ ``{type, ns, data}`` + ``run_id`` + ``thread_id``（五键）；``updates`` 档
      ``data`` **保留** ``__interrupt__``（上游同款 · 不 pop）。

    ⚠️ **2026-12-15 B27F1 增量（T013 · 拆分而不删）**：``ns`` 原在 v1 恒
    ``()``（根图 · 子图命名空间归 B27F1 · FR-204 ④）——现经 **additive 参数**
    承载真实层级 ns（``subgraphs=True`` 穿透管道 · 根 = ``()`` 语义保持 ·
    F-6 形状零破：键集 / 顺序 / 缺省值均不变）。**按 ``version`` 切换形态 ·
    不混用**（上游同款）；本函数只改信封形态，**不改事件产生顺序**（FR-014）。
    """
    mode = event["stream_mode"]
    data = event["payload"]
    out: dict[str, Any] = {"type": mode, "ns": ns, "data": data}
    if mode == "values":
        if isinstance(data, dict) and "__interrupt__" in data:
            out["interrupts"] = data.pop("__interrupt__")
        else:
            out["interrupts"] = ()
    out["run_id"] = event["run_id"]
    out["thread_id"] = event["thread_id"]
    return out


def _debug_event(
    step: int,
    task: Any,
    run_id: str,
    thread_id: str | None,
) -> dict[str, Any]:
    """构造 ``debug`` 的包裹载荷（契约 §3.4）。"""
    from datetime import datetime, timezone

    return _event(
        "debug",
        {
            "step": step,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "type": "task_result",
            "payload": task,
        },
        run_id,
        thread_id,
    )


def _wrap_node_action(
    action: Callable[..., Any],
    *,
    mapper: Callable[[Any], Any] | None = None,
) -> Callable[..., Any]:
    """按上游同款规则注入 ``writer`` / ``runtime`` 关键字（FR-036 · P-20 ·
    **B7F3 增量 FR-107** · DD-14 加性扩展）。

    * ``writer``（B8F2）—— 参数名 + 形态 ∈ ``VALID_KINDS`` + **注解集匹配**
      （既有行为 · **逐字不变**）；
    * ``runtime``（B7F3 增量）—— 参数名 + 形态 ∈ ``VALID_KINDS``；
      ⚠️ **类型注解不参与匹配**（上游 ``runtime`` 条目注解集 = ``ANY_TYPE`` 怪癖
      照抄 · ``langgraph/_internal/_runnable.py:214-218``「we never hit this block,
      we just inject runtime directly」· U-8）⇒ 有无注解 / 注解为何类型**一律注入**
      （测试锁住 · SC-021）；``POSITIONAL_ONLY`` / ``*args`` 形态**不注入**
      （``VALID_KINDS`` 同款 · ``:248``）。
    * ``mapper``（**B29F1 增量 · T014 机制槽**）—— 编译期折入的输入变换
      （effective schema 的 ``schema(**input)`` coerce · 上游 ``_pick_mapper`` /
      ``_coerce_state`` 对位 · ``state.py:1732-1745``）；**消费方 = US7/T043**
      （``input_schema`` 收窄接线）；缺省 ``None`` ⇒ 恒等（无策略图逐字不变）。
      ⚠️ **实施轮修订登记**：``NodeError`` 注解注入点**随 T023/T024 落**（与
      ``_NODE_ERROR`` contextvar 同一原子单元 · 避免死代码）。

    编译期包装（调用点 = ``NodeSpec.run`` 构造）⇒ ``invoke`` 与 ``stream`` **自动**
    获得注入（DD-15 · **MUST NOT** 为 stream 另立接线）；未声明 ``runtime`` 且
    ``mapper`` 为 ``None`` 的节点 ⇒ 返回**原 action**（逐字不变 · 回归恒绿的
    结构性保证）。
    """
    try:
        signature = inspect.signature(action)
    except (TypeError, ValueError):
        return action if mapper is None else _mapper_only_wrap(action, mapper)

    valid_kinds = (
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
        inspect.Parameter.KEYWORD_ONLY,
    )

    inject_writer = False
    parameter = signature.parameters.get("writer")
    if parameter is not None and parameter.kind in valid_kinds:
        annotation = parameter.annotation
        inject_writer = annotation in (
            inspect.Parameter.empty,
            StreamWriter,
            "StreamWriter",
        )

    # ⚠️ B7F3 增量（FR-107 · U-6/U-8）：runtime 检测 = 参数名 + 形态 · **注解不参与**。
    inject_runtime = False
    runtime_parameter = signature.parameters.get("runtime")
    if runtime_parameter is not None and runtime_parameter.kind in valid_kinds:
        inject_runtime = True

    # ⚠️ B29F1 · T024：``error``（NodeError）注入 —— handler 签名**注解匹配**
    # （上游「injected by type annotation」对位 · fault-tolerance.md:349-368 ·
    # **opt-in** 语义：无注解 ⇒ 不注入 · 文档 :368 逐字）。注解面 =
    # {empty, NodeError, "NodeError"}（writer 注解集匹配先例同款）。
    inject_node_error = False
    error_parameter = signature.parameters.get("error")
    if error_parameter is not None and error_parameter.kind in valid_kinds:
        _error_annotation = error_parameter.annotation
        inject_node_error = _error_annotation in (
            inspect.Parameter.empty,
            NodeError,
            "NodeError",
        )

    if (
        not inject_writer
        and not inject_runtime
        and mapper is None
        and not inject_node_error
    ):
        return action

    def wrapped(state: Any) -> Any:
        kwargs: dict[str, Any] = {}
        if inject_writer:
            kwargs["writer"] = get_stream_writer()
        if inject_runtime:
            # 惰性构造（KR-3 · 仅声明 runtime 的节点）—— Runtime 为 L1 冻结数据类
            # （T056 · 零第三方 import · MUST NOT import BaseStore · FR-106）；
            # context = RunConfig.context 透传（C21 · 裁定 20 ③）；
            # stream_writer 复用 get_stream_writer() 同一载体（FR-103 · 无第二流路径）；
            # execution_info 来自 L2 任务执行现场绑定的 _EXECUTION_INFO（T058 · DD-16）；
            # store / previous 恒 None（FR-104 / FR-105 · 假效果 == 0）。
            # ⚠️ **B31F1 回溯（2026-12-13 · 拆分而不删）**：``store`` 已激活 ——
            # 调用期读 ``_get_store_or_none()``（``compile(store=)`` 经
            # ``bind_store`` 绑定 · 与 stream_writer / execution_info 同构三访问器 ·
            # FR-106 照常：L2 私有模块 · 零第三方 import）；未绑定 / 未传 ⇒ None。
            kwargs["runtime"] = Runtime(
                context=get_context(),
                store=_get_store_or_none(),
                stream_writer=get_stream_writer(),
                previous=None,
                execution_info=get_execution_info(),
                heartbeat=get_heartbeat(),
            )
        if inject_node_error:
            # B29F1 · T024：运行期读 contextvar（③″ handler 批绑定 · T023）；
            # 未绑定 ⇒ 不注入（签名缺参 ⇒ TypeError 显式失败 · 不静默）
            _node_error = get_node_error()
            if _node_error is not None:
                kwargs["error"] = _node_error
        return action(mapper(state) if mapper is not None else state, **kwargs)

    wrapped._freegraph_async_capable = _is_async_callable_action(action)  # type: ignore[attr-defined]
    return wrapped


def _mapper_only_wrap(
    action: Callable[..., Any], mapper: Callable[[Any], Any]
) -> Callable[..., Any]:
    """仅 mapper 的包装（签名不可内省时的 B29F1 加性路径 · 恒等注入面）。"""

    def wrapped(state: Any) -> Any:
        return action(mapper(state))

    return wrapped


def _pick_mapper(schema: Any) -> Callable[[Any], Any] | None:
    """**输入 coerce mapper 选择** —— 上游 ``_pick_mapper``
    （``state.py:1732-1740``）对位（B29F1 · T043）。

    * coercible（dataclass / pydantic 鸭子 · :func:`_is_coercible_schema`
      复用 ``_context.py:104-116``）⇒ ``schema(**input)``（上游
      ``_coerce_state`` · ``state.py:1744-1746`` 同款）；
    * 其余（TypedDict / 普通类 / dict 实例 …）⇒ ``None``（dict 原样）。

    ⚠️ **无 schema 形态特判**（I-17）：上游签名 ``(state_keys, schema)`` 的
    ``__root__`` 短路（``state_keys == ["__root__"]`` ⇒ ``None``）**不搬**——
    freegraph 不实现 ``__root__``（B4F1 Q6 原样）⇒ 无该分支。
    """
    if _is_coercible_schema(schema):

        def coerce(input_dict: Any) -> Any:
            return schema(**input_dict)

        return coerce
    return None


def _normalize_retry_policy(
    policy: "RetryPolicy | Sequence[RetryPolicy] | None",
) -> "tuple[RetryPolicy, ...] | None":
    """**重试策略归一** —— 单策略 ⇒ 1-元组（上游 ``PregelNode`` 同款归一 ·
    ``langgraph/pregel/_read.py:190-193`` 的 ``isinstance(retry_policy,
    RetryPolicy)`` 分支）；``None`` ⇒ ``None``；序列 ⇒ ``tuple(...)``
    （B29F1 · T014 · 载体零逻辑纪律）。"""
    if policy is None:
        return None
    if isinstance(policy, RetryPolicy):
        return (policy,)
    return tuple(policy)


class CompiledGraph:
    """``compile()`` 的编译产物（B7F2 · L3 私有实现体 · **不进**门面导出面）。

    **持有面**（冻结 · DD-13）：

    * 私有：``_spec``（L2 ``GraphSpec``）/ ``_builder_spec``（完整
      ``_BuilderSpec``，含 ``node_records``）/ ``_conditional_edges``（plain
      mapping）；
    * 公开：6 个注入项 + 2 个归一后的断点元组（上游 ``Pregel`` 同款；
      ``transformers`` 命名差异见 X-12）。

    ``invoke`` / ``stream`` 已交付；其余能力面方法仍抛内置
    ``NotImplementedError``（点名归属 feature）；MUST NOT 抛 ``AttributeError``。
    """

    def __init__(
        self,
        spec: GraphSpec,
        builder_spec: _BuilderSpec,
        conditional_edges: dict[str, tuple[dict[str, Any], ...]],
        checkpointer: Checkpointer | None,
        store: Store | None,
        cache: Any,
        debug: bool,
        name: str | None,
        transformers: Any,
        interrupt_before_nodes: tuple[str, ...],
        interrupt_after_nodes: tuple[str, ...],
        tracer: Any = None,
    ) -> None:
        self._spec = spec
        self._builder_spec = builder_spec
        self._conditional_edges = conditional_edges
        self.checkpointer = checkpointer
        self.store = store
        self.cache = cache
        self.debug = debug
        self.name = name
        self.transformers = transformers
        self.interrupt_before_nodes = interrupt_before_nodes
        self.interrupt_after_nodes = interrupt_after_nodes
        self._tracer = tracer
        # ── B29F1 · T032：缺省进程内缓存后端（**第 13 私有键** · 每编译图实例 ·
        #    与 ``self.cache``（compile(cache=) 注入槽）**零交叉** —— B7F2 接管
        #    生效面 · X-02 边界注记 · 持面守卫 12→13 = 测试级快照加性更新 ·
        #    发起者 2026-12-12 拍板选项 A · 非 E-6 破冻结面 · N-12）──
        # ⚠️ **B7F2 增量注记（2026-12-14 · FR-027 · DD-21 · 拆分而不删）**：
        #    「零交叉」的**生效面**已由本增量接线 —— ``compile(cache=)`` 注入的
        #    后端经 :meth:`_effective_node_cache` **两级回落**成为运行期有效后端
        #    （注入优先 · 缺省回落本后端 · X-02 判据保持）。
        self._node_cache = _InProcessNodeCache()

    def _effective_node_cache(self) -> Any:
        """运行期**有效缓存后端**（B7F2 增量 · FR-027 · DD-21 · 两级回落）。

        ``self.cache``（``compile(cache=)`` 注入 · **优先**）否则
        ``self._node_cache``（B29F1 缺省进程内后端 · X-02 判据保持：
        ``cache=None`` ⇒ 缺省行为**逐字不变**）。

        结构化契约（对位上游 ``BaseCache`` 同步面 ·
        ``langgraph/cache/base/__init__.py:15-48``）：``get`` / ``set`` /
        ``clear`` 三方法；freegraph 后端 = **引用存储无 serde**（E-63 · B29F1
        KR-5 已登记结构差异 ⇒ 验收只比可观察行为）。**零新增实例键** ⇒
        ``vars(compiled)`` 恒 13 键。
        """
        if self.cache is not None:
            return self.cache
        return self._node_cache

    def _takeover_context_config(self, config: Any, context: Any) -> Any:
        """**2026-12-10 增量**（L-7 / L-8 · 裁定 7…9 · research D-12 / D-15 / D-16）。

        数据源合并 + coerce + config 替换（门面层单点 · **L2 零改动**）：

        * **接管条件**（D-15）= ``context is not None or schema is not None``；
          皆假 ⇒ 返回 config **逐字节原样**（SC-013 零回归的构造性证明）；
        * 接管时：``resolve_config(config)``（只读合并 · D-16：与 L2 同一函数 ⇒
          失败信号同类型同消息）→ **关键字优先 · ``RunConfig.context`` 兜底 ·
          不报错**（裁定 9）→ ``coerce_context(schema, merged)``（FR-026 四分支）
          → ``dataclasses.replace`` 替换 config；
        * 之后 L2 既有的 ``bind_context(run_config.context)``（``run_graph`` /
          ``StreamSession``）**自动拾取合并值** ⇒ MUST NOT 新增第二条运行期通道、
          MUST NOT 改 ``run_graph`` / ``run_super_step*`` 签名（FR-010 延续）。
        """
        schema = self._builder_spec.context_schema
        if context is None and schema is None:
            return config
        run_config = resolve_config(config)
        merged = context if context is not None else run_config.context
        coerced = coerce_context(schema, merged)
        return replace(run_config, context=coerced)

    def invoke(
        self,
        input: StateDict | Command | None,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        context: Any = None,
    ) -> StateDict:
        """执行整张图并返回**完整状态**（**B7F3 已交付** · 契约 §1 / §3）。

        **签名**（**逐字冻结** · 契约 §1）::

            invoke(self, input: StateDict | Command | None,
                   config: RunConfig | Mapping[str, Any] | None = None) -> StateDict

        ⚠️ **2026-12-10 增量扩展（L-7 · FR-023 · 裁定 11 追认 · 拆分而不删）**::

            invoke(self, input, config=None, *, context: Any = None) -> StateDict

        keyword-only ``context`` 为 **additive** 扩展（上游同款
        ``langgraph/pregel/main.py:3783-3843``）——上方冻结签名的**既有参数与
        终态形状逐字不变**；``context`` 经接管路径（``_takeover_context_config`` ·
        关键字优先 · ``RunConfig.context`` 兜底 · coerce）落既有 run-scoped 载体。
        因此下方「MUST NOT 在门面层把映射翻译成 ``RunConfig``」的既有纪律**仅约束
        缺省路径**（接管条件皆假时 config 仍逐字节原样下传）；接管路径的
        ``resolve_config`` + ``replace`` 是 L-7 的**已追认例外**（契约 §9）。

        * ``input`` —— **状态字典**（**部分**键值对即可）/ ``Command``（恢复路径）
          / ``None``（会话连续 · 照常跑 · **不**写任何通道）⇒ ⇒ **上游同款**
          （``langgraph/pregel/main.py:3836-3838``）；
        * ``config`` —— ``RunConfig``（会话面 + ``max_concurrency``）**或**普通
          映射（运行期参数 · 如 ``{"recursion_limit": 3}``）**或** ``None``
          ⇒ ⇒ **原样**交给 L2（**MUST NOT** 在门面层把映射翻译成 ``RunConfig``）；
        * 返回 —— **普通 ``dict``**（``type(out) is dict``）· 键集 == **有值
          key 集**（**按 schema 声明顺序** · **无值 key 省略** · B7F3 增量
          **FR-111** · 与上游同款）⇒ ⇒ 归约型通道的**类型空值**（``[]`` /
          ``0``）在稀疏视图**在位** ⇒ **原样保留**（实测 E-11 · 契约 R-06）
          ⇒ ⇒ 路由通道**不进**键集
          ⇒ ⇒ **挂起**时额外含 ``"__interrupt__"``（**元组**）。

        ⚠️ **返回值可安全回喂**（B7F3 增量 **FR-112**）：省略无值 key ⇒ 回喂**不注入**
        ``None`` ⇒ **与上游同款**（实测 E-5）⇒ 可**原样**作为下一次 ``invoke`` 的输入。

        ⚠️ **零捕获** ⇒ 失败信号（``InvalidUpdateError`` / ``GraphRecursionError``
        / ``InterruptError`` / 节点的真异常）**原类型 + 原消息**直达调用方 ⇒ ⇒
        **MUST NOT** 包装 / 吞掉（契约 §4）。
        """
        # 2026-12-10 增量（L-7 · FR-023）：keyword-only ``context`` 的接管路径
        # （皆缺省 ⇒ 逐字节原样 · 零回归；细节见 ``_takeover_context_config``）。
        config = self._takeover_context_config(config, context)
        mode = _trace_mode(self._tracer)
        if mode == _TRACE_OWN:
            run_id = uuid.uuid4().hex
            thread_id = resolve_config(config).resolved_thread_id()
            id_cm: Any = bind_run_ids(run_id, thread_id)
            from .observability._inject import trace_run_scope

            scope_cm: Any = trace_run_scope(self._tracer)
        elif mode == _TRACE_MASK:
            id_cm = nullcontext()
            from .observability._inject import trace_run_scope

            scope_cm = trace_run_scope(None)
        else:
            id_cm = nullcontext()
            scope_cm = nullcontext()
        # ⚠️ B31F1（2026-12-13 · FR-006 · P-16 流向）：store 绑定于 L3 运行入口 ——
        # 与 bind_run_ids / trace_run_scope 同层 with 块；未传 store ⇒ 绑定 None
        # （三态语义 C-3：图内 get_store() ⇒ None · 上下文外 ⇒ RuntimeError）。
        store_cm = bind_store(self.store)
        with id_cm, scope_cm, store_cm:
            result = run_graph(
                self._spec,
                input,
                # B7F2 增量（FR-026 · DD-19）：运行期 bool / config 覆盖解析
                # （顺序逐字 = 上游 · research E-56）。
                checkpointer=_resolve_run_checkpointer(self.checkpointer, config),
                config=config,
                # B7F2 增量（FR-027 · DD-21）：有效缓存后端两级回落
                # （``compile(cache=)`` 注入优先 · 缺省回落 B29F1 后端）。
                node_cache=self._effective_node_cache(),
            )
        if isinstance(result, InterruptResult):
            # ⚠️ **唯一**转成路径 = ``as_result_dict()``（B10F1 独占）⇒ ⇒
            # 「补齐」是其**之后**的**独立**一步（对两条路径**同款**）。
            return _full_state(self._spec, result.as_result_dict())
        return _full_state(self._spec, result.state)

    def stream(
        self,
        input: StateDict,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        stream_mode: str | Sequence[str] | None = None,
        version: str = "v1",
        subgraphs: bool = False,
        context: Any = None,
    ) -> Iterator[dict[str, Any]]:
        """流式执行（**B8F2**）—— 惰性返回事件迭代器。

        ⚠️ **2026-12-04 增量参数（spec FR-204 · research D-27）**：``version`` /
        ``subgraphs`` 为 **additive 关键字参数**（协议 ≡ 运行期一致）——
        **缺省调用行为零变化**。

        ⚠️ **2026-12-10 增量实现（FR-038 · 裁定 11 · T-6 兑现）**：``version="v2"``
        **已实现**——事件切换为统一信封 ``{type, ns, data[, interrupts]} + run_id +
        thread_id``（键集以 E-19 实测为准 · **按 ``version`` 切换 · 不混用** · D-16）；
        ``version`` **两级校验**（非 ``str`` ⇒ ``TypeError`` · ``str`` ∉ {``v1``,``v2``}
        ⇒ ``ValueError`` · VS-12 / VS-13）。

        ⚠️ **2026-12-10 增量实现（FR-039 · 裁定 13 · 机制就绪）**：``subgraphs=True``
        **已实现穿透管道**——v1 事件包成 ``(ns, 四键信封)`` 二元组（根图 ``ns = ()`` ·
        单/多 mode 统一 · 上游多 mode 三元组差异归 X-1）；v2 ``ns`` 在信封键内（不包裹）。
        **子图运行期本体（``checkpoint_ns``）归 B27F1**——子图落地时穿透自动生效；
        v1 无子图 ⇒ 无子图事件。**L1 返回注解保持 ``Iterator[dict[str, Any]]``**
        （B2F1 冻结面 · 有意保守 · FR-023 先例 · S-4）。

        ⚠️ **2026-12-10 增量参数（L-7 · FR-024 · 裁定 7）**：``context`` 为
        **keyword-only** additive 参数（上游同款 ``main.py:2616-2660``）——
        缺省调用行为零变化；接管路径见 ``_takeover_context_config``。
        """
        # 2026-12-10 增量（FR-038 · VS-12 / VS-13 · S-3）：version 两级校验（调用时）。
        if not isinstance(version, str):
            raise TypeError(
                f"stream(version=...) must be str; got {type(version).__name__}"
            )
        if version not in ("v1", "v2"):
            raise ValueError(
                f"invalid version {version!r}; legal values: ['v1', 'v2']"
            )
        # 2026-12-10 增量（L-7 · FR-024）：接管在 ``StreamSession`` 构造之前完成
        # ⇒ coerce 失败先于任何运行现场（IR-4 · 无绑定残留）。
        config = self._takeover_context_config(config, context)
        modes = _normalize_stream_modes(stream_mode)
        run_id = uuid.uuid4().hex
        if version == "v2":
            if subgraphs:
                # ── B27F1 · T013（拆分而不删）：v2 + subgraphs ⇒ 信封 ``ns`` 键
                # **真实层级值**（原恒 ``()`` · 键集 / 顺序 / 缺省零变 · F-6）。──
                return (
                    _v2_envelope(e, ns)
                    for ns, e in self._stream_main_loop_tagged(
                        input, config, modes, run_id
                    )
                )
            inner = self._stream_main_loop(input, config, modes, run_id)
            # FR-038 · D-16：统一信封（ns 在信封键内 · subgraphs 不包裹 · 上游同款
            # E-21 · 只改信封形态、不改事件产生顺序 · FR-014）。
            return (_v2_envelope(e) for e in inner)
        if subgraphs:
            # ── B27F1 · T013（拆分而不删）：原 ``(((), e) for e in inner)``
            # **常量 ns** ⇒ 真实层级（根 = ``()`` 语义保持 · F-6 / KEEP-1 ·
            # 形状零破：仍 ``(ns, 四键信封)`` 二元组 · 单/多 mode 统一 ·
            # 上游多 mode 三元组差异归 X-1 · P-25 · 子层事件双落 R-9）。──
            return self._stream_main_loop_tagged(input, config, modes, run_id)
        return self._stream_main_loop(input, config, modes, run_id)

    def _stream_main_loop_tagged(
        self,
        input: StateDict,
        config: RunConfig | Mapping[str, Any] | None,
        modes: tuple[str, ...],
        run_id: str,
    ) -> Iterator[tuple[tuple[str, ...], dict[str, Any]]]:
        """**B27F1 · T013**：``subgraphs=True`` 穿透管道（R-9 / I-10）。

        产出 ``(ns, 四键信封)`` 二元组：**根事件** ns =
        ``ns_to_stream_tuple(本 loop ns)``（普通根 = ``()`` · F-6 / KEEP-1）；
        **子层事件**来自扇出收集器（wrapper ``push_subgraph_event`` ·
        每轮 tick 后**先排空收集器再发本层事件** ⇒ 子层先于父层 ·
        P-hitl / D-09 顺序判词）。

        ``bind_subgraph_fanout`` / ``bind_sub_modes`` 在本生成器体绑定
        （worker 线程经 ``copy_context()`` 继承 ⇒ wrapper 可写 · 父内环可读）；
        ``run_config`` / stream 驱动形态由 ``StreamSession`` 绑定（单点）。

        ⚠️ 错误路径：内环异常 ⇒ 收集器残留**弃置**（异常原样传播 · 事件
        顺序判词不适用）。
        """
        run_config = resolve_config(config)
        root_ns = ns_to_stream_tuple(
            run_config.configurable.get("checkpoint_ns") or ""
        )
        collector: list[tuple[tuple[str, ...], dict[str, Any]]] = []
        with bind_subgraph_fanout(collector), bind_sub_modes(modes):
            for envelope in self._stream_main_loop(input, config, modes, run_id):
                for ns, child_envelope in take_subgraph_events():
                    yield (ns, child_envelope)
                yield (root_ns, envelope)
            for ns, child_envelope in take_subgraph_events():
                yield (ns, child_envelope)

    def stream_events(
        self,
        input: StateDict,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        version: str = "v3",
        **kwargs: Any,
    ) -> GraphRunStream:
        """事件流式（**B8F2 增量** · FR-040 · 裁定 12）—— **只承载 v3**（X-7）。

        ⚠️ **2026-12-10 增量（FR-040 · 裁定 12 · T-7 · 方法集 6 → 7）**：
        ``stream_events`` 进入 ``CompiledGraph`` 方法集。**只承载 v3**：缺省
        ``version="v3"`` 且为**唯一合法值**（``"v1"`` / ``"v2"`` / 其他 ⇒ **调用时**
        ``ValueError`` 点名「只承载 v3」· 非 ``str`` ⇒ ``TypeError`` · VS-14 / VS-15 ·
        S-2）；返回 :class:`GraphRunStream` 类型化投影（``contracts/run_stream.py`` ·
        上游 ``GraphRunStream`` 同款命名 · 内容照抄 + 形态去版本 baggage · 原则 XII）。

        上游 v3 的其余参数（``interrupt_before`` / ``interrupt_after`` / ``control`` /
        ``transformers``）与转发 kwargs **v1 不承载**——传入 ⇒ 显式 ``TypeError``
        （MUST NOT 静默接受；扩签名须走**契约修订**）。``input`` 口径同 ``stream``
        （``StateDict``；``Command`` ⇒ **首次驱动** ``TypeError`` · B14F1 / B15F1 承接）。

        **内部复用** ``_stream_main_loop``（``modes=("values",)`` · ``version="v2"``
        统一信封 · D-18 · 零重复载体）；``run_id`` 每次调用生成（与 ``stream()`` 同款 ·
        FR-204 ② 对 stream_events 运行同样适用）。**惰性**（构造不执行图 · 首次投影
        访问 / 迭代才驱动 · 无后台线程）。beta 警告在**调用时**发出
        （``GraphRunStreamBetaWarning`` · freegraph 自有等价物 · MUST NOT import
        langchain-core）。``astream_events`` ⇒ **B30F1**（登记不实现）。

        ⚠️ **命名撞车**：本公开方法与 L3 私有 ``_stream_main_loop``（原 ``_stream_events``
        · ``stream`` 主循环实现）是两回事（D-18 改名消歧）。
        """
        # version 两级校验（VS-14 / VS-15 · S-2 · 调用时）。
        if not isinstance(version, str):
            raise TypeError(
                f"stream_events(version=...) must be str; got {type(version).__name__}"
            )
        if version != "v3":
            raise ValueError(
                "stream_events only carries version='v3' "
                f"(freegraph v1 只承载 v3 协议 · 裁定 12); got {version!r}"
            )
        # 不承载参数显式拒绝（MUST NOT 静默接受 · 扩签名走契约修订）。
        if kwargs:
            unsupported = ", ".join(sorted(kwargs))
            raise TypeError(
                f"stream_events() v1 does not carry the parameter(s) {unsupported} "
                "(上游 v3 的 interrupt_before / interrupt_after / control / "
                "transformers 等 v1 不承载 · 扩签名须走契约修订)"
            )
        # beta 警告（调用时发出 · 对齐上游 E-23 · freegraph 自有等价物 · X-7）。
        warnings.warn(
            "The v3 streaming protocol (stream_events) on freegraph is experimental "
            "(beta); 投影面是契约面，原始事件流为 v2 统一信封（freegraph 自有载体 · "
            "与上游 v3 wire 协议不同）。",
            GraphRunStreamBetaWarning,
            stacklevel=2,
        )
        # context 接管（与 stream() 同款 · 无 context 关键字 ⇒ RunConfig.context 兜底）。
        config = self._takeover_context_config(config, None)
        run_id = uuid.uuid4().hex
        # 内部驱动 values 档 · v2 统一信封（D-18 · 支撑全部 v1 投影的最小集）。
        inner = self._stream_main_loop(input, config, ("values",), run_id)
        v2_events = (_v2_envelope(e) for e in inner)
        return GraphRunStream(v2_events)

    def _stream_main_loop(
        self,
        input: StateDict,
        config: RunConfig | Mapping[str, Any] | None,
        modes: tuple[str, ...],
        run_id: str,
    ) -> Iterator[dict[str, Any]]:
        """L3 主循环：反复驱动 L2 私有单轮入口（与上游 ``while loop.tick()`` 同构）。"""
        spec = self._spec
        mode = _trace_mode(self._tracer)
        if mode == _TRACE_OWN:
            from .observability._inject import trace_run_scope

            trace_cm: Any = trace_run_scope(self._tracer)
        elif mode == _TRACE_MASK:
            from .observability._inject import trace_run_scope

            trace_cm = trace_run_scope(None)
        else:
            trace_cm = nullcontext()
        # ⚠️ B31F1（2026-12-13 · FR-006）：store 绑定于 stream 共同内环 ——
        # stream / stream_events / v3 投影三入口共环（research 遗留项 4 闭环：
        # 三入口均经本方法 ⇒ 单点绑定全覆盖）。
        # B7F2 增量（FR-026 · DD-19）：运行期 bool / config 覆盖解析同落本内环
        # （单点 ⇒ stream / stream_events / v3 投影三入口全覆盖）。
        checkpointer = _resolve_run_checkpointer(self.checkpointer, config)
        # B7F2 增量（FR-027 · DD-21）：有效缓存后端两级回落（单点解析一次）。
        node_cache = self._effective_node_cache()
        with (
            trace_cm,
            bind_store(self.store),
            StreamSession(spec, input, config, run_id=run_id) as session,
        ):
            thread_id = session.thread_id
            run_config = resolve_config(config)
            # B27F1 · T020 补漏：stream 路径的 loop ns（任务 ns 装配式的
            # parent_ns 输入 · 与 _run_graph_loop 同款口径 · D-07 探针实证）
            loop_ns = run_config.configurable.get("checkpoint_ns") or ""
            writer: StreamCheckpointWriter | None = None
            if (
                "checkpoints" in modes
                and checkpointer is not None
                and not isinstance(checkpointer, bool)
                and thread_id
            ):
                writer = StreamCheckpointWriter(spec, checkpointer, run_config)
                written = writer.prepare(session.state)
                if written is not None:
                    yield _event(
                        "checkpoints",
                        writer.snapshot_of(written),
                        run_id,
                        thread_id,
                    )
            if "values" in modes:
                yield _event(
                    "values",
                    _full_state(spec, session.initial_sparse),
                    run_id,
                    thread_id,
                )

            round_index = 1
            while True:
                step = round_index
                round_index += 1
                if writer is not None:
                    collector, token = bind_error_interrupts()
                else:
                    collector, token = [], None
                try:
                    result = _stream_tick(
                        spec,
                        session.state,
                        max_steps=session.max_steps,
                        max_concurrency=session.max_concurrency,
                        route_config=session.route_config,
                        node_cache=node_cache,
                        loop_ns=loop_ns,  # B27F1 · T020 补漏
                    )
                except GraphInterrupt as exc:
                    if token is not None:
                        reset_error_interrupts(token)
                    interrupts = tuple(exc.args[0]) if exc.args else ()
                    for value in session.take_custom():
                        if "custom" in modes:
                            yield _event("custom", value, run_id, thread_id)
                    if "updates" in modes:
                        yield _event(
                            "updates",
                            {"__interrupt__": interrupts},
                            run_id,
                            thread_id,
                        )
                    captured = session.take_round_tasks()
                    if "tasks" in modes:
                        for task in captured:
                            yield _event("tasks", task, run_id, thread_id)
                    if "debug" in modes:
                        for task in captured:
                            yield _debug_event(step, task, run_id, thread_id)
                    if "values" in modes:
                        sparse = dict(session.sparse_state())
                        sparse["__interrupt__"] = interrupts
                        yield _event(
                            "values",
                            _full_state(spec, sparse),
                            run_id,
                            thread_id,
                        )
                    if writer is not None:
                        written = writer.on_interrupt(
                            session.state, captured, interrupts
                        )
                        yield _event(
                            "checkpoints",
                            writer.snapshot_of(written),
                            run_id,
                            thread_id,
                        )
                    break
                except BaseException:
                    if token is not None:
                        reset_error_interrupts(token)
                    for value in session.take_custom():
                        if "custom" in modes:
                            yield _event("custom", value, run_id, thread_id)
                    if writer is not None:
                        writer.on_error(collector)
                    raise
                else:
                    if token is not None:
                        reset_error_interrupts(token)

                if result is None:
                    break

                for value in session.take_custom():
                    if "custom" in modes:
                        yield _event("custom", value, run_id, thread_id)
                if "updates" in modes:
                    for task in result.tasks:
                        yield _event(
                            "updates",
                            {task.name: task.result},
                            run_id,
                            thread_id,
                        )
                if "tasks" in modes:
                    for task in result.tasks:
                        yield _event("tasks", task, run_id, thread_id)
                if "debug" in modes:
                    for task in result.tasks:
                        yield _debug_event(step, task, run_id, thread_id)
                if "values" in modes:
                    yield _event(
                        "values",
                        _full_state(spec, result.state),
                        run_id,
                        thread_id,
                    )
                if writer is not None:
                    written = writer.after_result(session.state, result)
                    yield _event(
                        "checkpoints",
                        writer.snapshot_of(written),
                        run_id,
                        thread_id,
                    )

    def get_graph(self, *, xray: int | bool = False) -> Graph:
        """图结构导出（**B22F1 已交付** · C13）。

        ⚠️ **2026-12-15 B27F1 增量（T031 · 拆分而不删）**：``xray`` 原
        「仅作签名兼容（无子图 ⇒ ``True`` 与 ``False`` 结果一致）」——
        子图已交付 ⇒ **递归数据面**（I-8 · R-7）：``bool(xray)`` ⇒ 拍平
        （:func:`_export_graph` · 深度语义 ``int|bool`` · P-xray 判词）；
        无子图图**逐字不变**（值仍被忽略 · KEEP-3）。

        导出只读编译期冻结快照，**零执行 / 零副作用**，运行前后逐项相等
        （拍平面同为编译期快照递归 · 该判据保持）。
        """
        return _export_graph(
            self._spec,
            self._builder_spec,
            self._conditional_edges,
            self.interrupt_before_nodes,
            self.interrupt_after_nodes,
            xray=xray,
        )

    def get_state(
        self, config: RunConfig | Mapping[str, Any] | None, *, subgraphs: bool = False
    ) -> StateSnapshot | None:
        """状态查询（**B15F1**）—— 返回 8 字段 ``StateSnapshot`` 或 ``None``。

        未指定 ``configurable["checkpoint_id"]``（含 ``None`` / 空串）⇒ 把 pending
        writes 合并进 ``values`` 的副本；指定非空 id ⇒ 不合并。``tasks`` / ``interrupts``
        按上游 **next-tasks** 语义重建（不使用存储的完成态 ``snapshot.tasks``）。

        ⚠️ **2026-12-04 增量参数（spec FR-204 · research D-27）**：``subgraphs`` 为
        **additive 关键字参数**——缺省调用行为零变化。

        ⚠️ **2026-12-15 B27F1 增量（T020 · 拆分而不删）**：原「传 ``True`` 显式
        ``NotImplementedError``（owner: B15F1 / B27F1）」守卫**已退役** ⇒
        **真实行为**（上游 ``main.py:1392-1466`` 母版对位）：子图节点的 task
        ``.state`` 挂**子图聚合快照**（递归 · 发现面 = ``CompiledGraph`` 直接
        检查 · R-7⑤）；子层 ns = 任务级全链装配式（``_ns.assemble_task_ns`` ·
        task_key 权威 = ``task.id``）。fan-out 来源 task 的 id 域差异
        （``_state_read`` 头注）⇒ 子层查无 ⇒ ``state=None``（graceful ·
        登记边界）。COMPAT :179 机读行同批销账（FR-022）。
        """
        cfg = _state_read.resolve_read_config(config)
        saver = _state_read.require_saver(self.checkpointer)
        checkpoint_tuple = saver.get_tuple(cfg)
        if checkpoint_tuple is None:
            return None
        configurable = cfg.configurable
        has_id = bool(
            isinstance(configurable, Mapping)
            and configurable.get("checkpoint_id")
        )
        snapshot = _state_read.assemble_snapshot(
            checkpoint_tuple.snapshot,
            checkpoint_tuple.scheduler,
            checkpoint_tuple.pending_writes,
            apply_values=not has_id,
            spec=self._spec,
        )
        if not subgraphs:
            return snapshot
        # ── B27F1 · T020：subgraphs=True ⇒ 子图聚合（task.state 挂载 · 递归）──
        return _aggregate_subgraph_states(self, snapshot, saver, cfg)

    def get_state_history(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        *,
        filter: Mapping[str, Any] | None = None,
        before: RunConfig | Mapping[str, Any] | None = None,
        limit: int | None = None,
    ) -> Iterator[StateSnapshot]:
        """状态历史（**B15F1**）—— 按 ``checkpoint_id`` 倒序返回快照迭代器。

        ``filter`` / ``before`` / ``limit`` 是 L3 实现体的 keyword-only 扩展（L1 协议
        保持 ``config`` 单参数）；``values`` 不合并 pending writes。
        """
        cfg = _state_read.resolve_read_config(config)
        saver = _state_read.require_saver(self.checkpointer)
        tuples = list(
            saver.list(cfg, filter=filter, before=before, limit=limit)
        )
        snapshots = [
            _state_read.assemble_snapshot(
                item.snapshot,
                item.scheduler,
                item.pending_writes,
                apply_values=False,
                spec=self._spec,
            )
            for item in tuples
        ]
        return iter(snapshots)

    def update_state(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        values: StateDict | None,
        as_node: str | None = None,
        *,
        task_id: str | None = None,
    ) -> RunConfig:
        """基于历史 checkpoint 修改状态并返回新分支的 ``RunConfig``（B16F1）。

        * ``config`` —— ``RunConfig`` / 普通映射 / ``None``（``None`` 仅类型层接受；
          解析后缺 ``thread_id`` ⇒ ``ValueError``）；
        * ``values`` —— 状态写入映射（按 C6 归约 / 覆盖）；⚠️ **2026-12-11 增量
          （FR-030）**：``None`` **仅**与 ``as_node=END`` 搭配（清空任务）；其余
          ``None`` ⇒ ``TypeError``（L2 预校验）；
        * ``as_node`` —— 记录归属节点；省略时单节点兜底 / 从 ``versions_seen``
          推断 / **入口点归属**（fresh · FR-031）；
        * ``task_id`` —— ⚠️ **2026-12-11 增量兑现（FR-027 · B2F1 FR-204 行为位 ·
          拆分而不删）**：原「传非 ``None`` 显式 ``NotImplementedError``」守卫已
          **替换**为真实行为——不透明 ``str`` 归属键（上游同款 · 无存在性校验 ·
          ``main.py:1963-1969``）；非 ``str`` 非 ``None`` ⇒ ``TypeError``；归属落
          metadata 内部键 ``_freegraph_task_writes``（R-Δ1）。

        **委托同款**（上游 ``main.py:2526`` 逐字）：本方法 ≡
        ``bulk_update_state(config, [[StateUpdate(values, as_node, task_id)]])``
        —— 真正的基准定位 / 合并 / 后继 / 写入全在 L2 ``runtime/_time_travel``；
        本方法**不在门面层翻译 config**。
        """
        return _time_travel.bulk_update_state(
            self._spec,
            self.checkpointer,
            config,
            [[StateUpdate(values, as_node, task_id)]],
        )

    def bulk_update_state(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        supersteps: Sequence[Sequence[StateUpdate]],
    ) -> RunConfig:
        """多 superstep 批量更新（B16F1 增量 · FR-028 · 第 **8** 方法 · T-2）。

        * 外层 ``supersteps`` **顺序生效**（第 i 个基准 = 第 i-1 个结果 ·
          N superstep ⇒ N 条新快照 · 父链接续 · 上游 ``main.py:1607-1614``）；
        * 内层同轮多条目（``as_node`` 必填 · 上游 ``:1941-1944``）；
        * 静态预校验整批先于循环（IS-Δ3）；``StateUpdate`` 或 3 元序列鸭子兼容。

        **薄委托**（不做 config 翻译 · H-6 / CF-05 纪律）；实现全在 L2。
        """
        return _time_travel.bulk_update_state(
            self._spec,
            self.checkpointer,
            config,
            supersteps,
        )


    # ── B30F1 增量（2026-12-18 · CompiledGraph 异步门面 · +8 方法）──

    async def ainvoke(
        self,
        input: StateDict | Command | None,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        context: Any = None,
    ) -> StateDict:
        """``invoke`` 的异步对位（同参同终态 / 同异常 / 同 ``__interrupt__`` 形态）。"""
        config = self._takeover_context_config(config, context)
        mode = _trace_mode(self._tracer)
        if mode == _TRACE_OWN:
            run_id = uuid.uuid4().hex
            thread_id = resolve_config(config).resolved_thread_id()
            id_cm: Any = bind_run_ids(run_id, thread_id)
            from .observability._inject import trace_run_scope

            scope_cm: Any = trace_run_scope(self._tracer)
        elif mode == _TRACE_MASK:
            id_cm = nullcontext()
            from .observability._inject import trace_run_scope

            scope_cm = trace_run_scope(None)
        else:
            id_cm = nullcontext()
            scope_cm = nullcontext()
        store_cm = bind_store(self.store)
        with id_cm, scope_cm, store_cm:
            result = await arun_graph(
                self._spec,
                input,
                checkpointer=_resolve_run_checkpointer(self.checkpointer, config),
                config=config,
                node_cache=self._effective_node_cache(),
            )
        if isinstance(result, InterruptResult):
            return _full_state(self._spec, result.as_result_dict())
        return _full_state(self._spec, result.state)

    def astream(
        self,
        input: StateDict,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        stream_mode: str | Sequence[str] | None = None,
        version: str = "v1",
        subgraphs: bool = False,
        context: Any = None,
    ) -> Any:
        """``stream`` 的异步对位（async generator；调用即返回 · 校验立即）。"""
        if not isinstance(version, str):
            raise TypeError(
                f"astream(version=...) must be str; got {type(version).__name__}"
            )
        if version not in ("v1", "v2"):
            raise ValueError(
                f"invalid version {version!r}; legal values: ['v1', 'v2']"
            )
        config = self._takeover_context_config(config, context)
        modes = _normalize_stream_modes(stream_mode)
        run_id = uuid.uuid4().hex
        return self._astream_iter(input, config, modes, run_id, version, subgraphs)

    async def _astream_iter(self, input, config, modes, run_id, version, subgraphs):
        if version == "v2":
            if subgraphs:
                async for ns, event in _astream_main_loop_tagged(
                    self, input, config, modes, run_id
                ):
                    yield _v2_envelope(event, ns)
                return
            async for event in _astream_main_loop(
                self, input, config, modes, run_id
            ):
                yield _v2_envelope(event)
            return
        if subgraphs:
            async for item in _astream_main_loop_tagged(
                self, input, config, modes, run_id
            ):
                yield item
            return
        async for event in _astream_main_loop(self, input, config, modes, run_id):
            yield event

    def astream_events(
        self,
        input: StateDict,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        version: str = "v3",
        **kwargs: Any,
    ) -> Any:
        """``stream_events`` 的异步对位 —— 普通 def 返回 awaitable（IC-3 裁决 A）。"""
        if not isinstance(version, str):
            raise TypeError(
                f"astream_events(version=...) must be str; got {type(version).__name__}"
            )
        if version != "v3":
            raise ValueError(
                "astream_events only carries version='v3' "
                f"(freegraph v1 只承载 v3 协议 · 裁定 12); got {version!r}"
            )
        if kwargs:
            unsupported = ", ".join(sorted(kwargs))
            raise TypeError(
                f"stream_events() v1 does not carry the parameter(s) {unsupported} "
                "(上游 v3 的 interrupt_before / interrupt_after / control / "
                "transformers 等 v1 不承载 · 扩签名须走契约修订)"
            )
        warnings.warn(
            "The v3 streaming protocol (stream_events) on freegraph is experimental "
            "(beta); 投影面是契约面，原始事件流为 v2 统一信封（freegraph 自有载体 · "
            "与上游 v3 wire 协议不同）。",
            GraphRunStreamBetaWarning,
            stacklevel=2,
        )
        config = self._takeover_context_config(config, None)
        run_id = uuid.uuid4().hex
        return self._aevents_result(input, config, run_id)

    async def _aevents_result(self, input, config, run_id):
        async def _events():
            async for event in _astream_main_loop(
                self, input, config, ("values",), run_id
            ):
                yield _v2_envelope(event)

        return AsyncGraphRunStream(_events())

    async def aget_state(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        *,
        subgraphs: bool = False,
    ) -> StateSnapshot | None:
        """``get_state`` 异步对位（经 ``saver.aget_tuple`` · FR-017）。"""
        cfg = _state_read.resolve_read_config(config)
        saver = _state_read.require_saver(self.checkpointer)
        checkpoint_tuple = await saver.aget_tuple(cfg)
        if checkpoint_tuple is None:
            return None
        configurable = cfg.configurable
        has_id = bool(
            isinstance(configurable, Mapping)
            and configurable.get("checkpoint_id")
        )
        snapshot = _state_read.assemble_snapshot(
            checkpoint_tuple.snapshot,
            checkpoint_tuple.scheduler,
            checkpoint_tuple.pending_writes,
            apply_values=not has_id,
            spec=self._spec,
        )
        if not subgraphs:
            return snapshot
        return await _aggregate_subgraph_states_async(self, snapshot, saver, cfg)

    def aget_state_history(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        *,
        filter: Mapping[str, Any] | None = None,
        before: RunConfig | Mapping[str, Any] | None = None,
        limit: int | None = None,
    ) -> Any:
        """``get_state_history`` 异步对位（异步迭代器 · 经 ``saver.alist``）。"""
        cfg = _state_read.resolve_read_config(config)
        saver = _state_read.require_saver(self.checkpointer)

        async def _agen():
            async for item in saver.alist(
                cfg, filter=filter, before=before, limit=limit
            ):
                yield _state_read.assemble_snapshot(
                    item.snapshot,
                    item.scheduler,
                    item.pending_writes,
                    apply_values=False,
                    spec=self._spec,
                )

        return _agen()

    async def aupdate_state(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        values: StateDict | None,
        as_node: str | None = None,
        *,
        task_id: str | None = None,
    ) -> RunConfig:
        """``update_state`` 异步对位（≡ ``abulk_update_state`` 单条目）。"""
        return await _time_travel.abulk_update_state(
            self._spec,
            self.checkpointer,
            config,
            [[StateUpdate(values, as_node, task_id)]],
        )

    async def abulk_update_state(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        supersteps: Sequence[Sequence[StateUpdate]],
    ) -> RunConfig:
        """``bulk_update_state`` 异步对位（经 saver a* 法 · FR-017）。"""
        return await _time_travel.abulk_update_state(
            self._spec,
            self.checkpointer,
            config,
            supersteps,
        )


def _is_async_callable_action(action: Any) -> bool:
    """B30F1：节点 action 是否为 async 可调用体（或编译子图 = async 能力）。"""
    if isinstance(action, CompiledGraph):
        return True
    import inspect as _inspect

    if _inspect.iscoroutinefunction(action):
        return True
    call = getattr(action, "__call__", None)
    return (
        call is not None
        and not _inspect.isfunction(action)
        and _inspect.iscoroutinefunction(call)
    )



class StateGraph:
    """**图构建器**——用户从门面取到的建图入口（B6F1 已接线建图环节）。

    构造只保存 ``state_schema`` 并初始化空私有登记容器；**不解析 schema、不校验、
    不调用用户函数、不做 I/O**。``compile()`` 由 **B7F2** 交付。
    """

    def __init__(
        self,
        state_schema: Any,
        context_schema: Any = None,
        *,
        input_schema: Any = None,
        output_schema: Any = None,
    ) -> None:
        """只保存 ``state_schema`` 并初始化空容器（零 schema 解析 / 零副作用）。"""
        self._schema = state_schema
        # 2026-12-10 增量（L-8 · FR-025）：``context_schema`` 从「接受即丢弃」变
        # **active**——保存后经 ``_BuilderSpec`` 传输至运行入口（coerce 用）。
        self._context_schema = context_schema
        self._nodes: dict[str, _NodeRecord] = {}
        self._edges: dict[str | tuple[str, ...], list[str]] = {}
        self._conditional_edges: list[_ConditionalEdgeDraft] = []
        self._branch_names: dict[str, set[str]] = {}
        # B29F1（2026-12-12）：``set_node_defaults`` 存储容器（compile 时应用 ·
        # US5/T035 消费 · 本任务仅建容器 · data-model §1.2 · 上游 ``_node_defaults``
        # 对位）。
        self._node_defaults: dict[str, Any] = {
            "retry_policy": None,
            "cache_policy": None,
            "error_handler": None,
            "timeout": None,
        }

    def add_node(
        self,
        node: str | Callable[..., Any],
        action: Callable[..., Any] | None = None,
        *,
        defer: bool = False,
        metadata: Mapping[str, Any] | None = None,
        input_schema: Any = None,
        retry_policy: RetryPolicy | Sequence[RetryPolicy] | None = None,
        cache_policy: CachePolicy | None = None,
        error_handler: Callable[..., Any] | None = None,
        destinations: dict[str, str] | tuple[str, ...] | None = None,
        timeout: float | timedelta | TimeoutPolicy | None = None,
        trace_policy: TracePolicy | None = None,
        **kwargs: Any,
    ) -> Self:
        """登记一个节点（``str + action`` 或单 callable 形态），返回 ``self``。

        ``destinations`` 仅用于**图渲染**（`get_graph`），不影响执行；显式值覆盖
        返回注解推断（含空序列 / 空 dict）。形态 / 目标校验见 B22F1 契约。

        ⚠️ **B29F1 增量（2026-12-12）**：六关键字 ``input_schema`` /
        ``retry_policy`` / ``cache_policy`` / ``error_handler`` / ``timeout`` /
        ``trace_policy``（上游 ``state.py:667-682`` 形态对位 · 候选 ① 裁决 A：
        完整链在本 feature）+ 废弃别名 ``retry=`` / ``input=``（warning + 映射 ·
        上游 ``state.py:762-775`` 同款）+ **未知关键字显式 ``TypeError``**
        （S-01 STRICTER · 上游运行期静默忽略 ⇒ freegraph「非法输入显式失败」基线）。
        ``error_handler=fn`` ⇒ 同步创建隐藏节点 ``__error_handler__{name}``
        （上游 ``state.py:866-880`` 同款 · 冲突 ``ValueError`` 文案逐字）。
        ``timeout`` **调用时 coerce**（≤0 ⇒ ``ValueError`` 文案逐字 · 上游
        ``state.py:776`` 时机）。
        """
        # ── B29F1 · 废弃关键字处置（上游 state.py:762-775 对位）────────────────
        if "retry" in kwargs:
            warnings.warn(
                "`retry` is deprecated and will be removed. "
                "Please use `retry_policy` instead.",
                category=DeprecatedNodeKwargWarning,
                stacklevel=2,
            )
            if retry_policy is None:
                retry_policy = kwargs["retry"]
        if "input" in kwargs:
            warnings.warn(
                "`input` is deprecated and will be removed. "
                "Please use `input_schema` instead.",
                category=DeprecatedNodeKwargWarning,
                stacklevel=2,
            )
            if input_schema is None:
                input_schema = kwargs["input"]
        unknown = sorted(k for k in kwargs if k not in ("retry", "input"))
        if unknown:
            raise TypeError(
                "add_node() got unexpected keyword argument(s): "
                + ", ".join(repr(k) for k in unknown)
            )
        # ── B29F1 · timeout **调用时** coerce（上游 state.py:776 同款时机 ·
        #    ≤0 ⇒ ValueError 文案逐字 "{field} must be greater than 0"）─────────
        timeout = TimeoutPolicy.coerce(timeout)

        if isinstance(node, str):
            name = node
            # ── B27F1 · T011（拆分而不删）：``action`` 接受面加宽 —— 可调用
            # **或编译产物**（``CompiledGraph`` · 形态① · 上游
            # ``graph/state.py:1404-1406`` ``CompiledStateGraph`` = ``Pregel``
            # 子类 ⇒ 上游按 Runnable 接受 · 探针 A1：``add_node("x", 42)`` ⇒
            # ``TypeError``（**类型一致** · freegraph 自有文案 = 既有签制口径 ·
            # 差异登记 D-01 note）。──
            if action is None or (
                not callable(action) and not isinstance(action, CompiledGraph)
            ):
                raise TypeError("add_node(str_node, action) requires a callable action")
        elif isinstance(node, CompiledGraph):
            # ── B27F1 · T011：单形态编译产物（上游探针 A3 **接受** ⇒ 同接受 ·
            # 名字推断走既有链：``CompiledGraph`` 无 ``__name__`` ⇒ 类型名）。──
            if action is not None:
                raise TypeError("add_node(fn) does not accept an explicit action")
            name = type(node).__name__
            action = node
        elif callable(node):
            if action is not None:
                raise TypeError("add_node(fn) does not accept an explicit action")
            name = getattr(node, "__name__", None)
            if not isinstance(name, str) or not name:
                name = type(node).__name__
            if not name:
                raise ValueError("cannot infer a node name from the callable")
            action = node
        else:
            raise TypeError("add_node node must be a str or a callable")

        if name == _START or name == _END:
            raise ValueError(f"Node `{name}` is reserved")
        for character in _RESERVED_CHARS:
            if character in name:
                raise ValueError(
                    f"'{character}' is a reserved character and is not allowed "
                    "in node names"
                )
        if name in self._nodes:
            raise ValueError(f"Node `{name}` already present")

        # ── B29F1 · error_handler 隐藏节点注册（上游 state.py:866-880 对位 ·
        #    冲突文案逐字 · handler 先于主记录创建 = 上游时序同款）──────────────
        handler_node_name: str | None = None
        if error_handler is not None:
            if not callable(error_handler):
                raise TypeError(
                    "add_node error_handler must be callable, got "
                    f"{type(error_handler).__name__}"
                )
            handler_node_name = f"__error_handler__{name}"
            if handler_node_name in self._nodes:
                raise ValueError(
                    f"Auto-generated error handler node `{handler_node_name}` "
                    "already exists."
                )
            self._nodes[handler_node_name] = _NodeRecord(
                name=handler_node_name,
                action=error_handler,
                # handler 的 effective schema = 主节点同款（keyword or state_schema
                # · 上游 ``resolved_input_schema`` 对位 · 收窄面等价）
                input_schema=input_schema,
                is_error_handler=True,
            )

        if metadata is not None and isinstance(metadata, Mapping):
            metadata = dict(metadata)
        if destinations is None:
            effective_destinations = tuple(
                (target, None) for target in _infer_command_destinations(action)
            )
        else:
            effective_destinations = _normalize_destinations(destinations)
        self._nodes[name] = _NodeRecord(
            name=name,
            action=action,
            defer=defer,
            metadata=metadata,
            destinations=effective_destinations,
            # ── B29F1 策略字段搬运（US5 的 defaults 应用在 _build_spec · T014）──
            input_schema=input_schema,
            retry_policy=retry_policy,
            cache_policy=cache_policy,
            error_handler=error_handler,
            error_handler_node=handler_node_name,
            timeout=timeout,
            trace_policy=trace_policy,
        )
        # ✅ **2026-12-12 · B28F1 已兑现**（COMPAT 串行步 16 · v1 圆满清单）：
        # `defer=True` 的运行期语义已兑现（**全局静默门** · 版本门接线 ·
        # 发起者 2026-12-12 拍板 · `specs/b28f1-defer-global-finalizer/`）
        # ⇒ 「不兑现才告警」的前提消失 ⇒ **移除** `warnings.warn`。
        #
        # 替代依据：COMPAT **设计决定 1**（2026-11-26「取消原 v2 范围、
        # 扩建 v1」· 发起者裁定）+ COMPAT **B28F1 行**（已排期兑现 ·
        # 非 v2）⇒ 原前提「属 v2」**已被取代**。
        #
        # ⚠️ 历史依据（2026-11-26 · 上游对齐批次 P4 · 原文保留 · 拆分而不删）：
        # 「`defer=True` 在 v1 **只接受并记录**（签名兼容 + `get_graph()` 的
        # metadata 标记），**运行期语义不兑现**（上游的「全局 finalizer」属
        # v2）⇒ MUST **显式告警**，MUST NOT 静默。依据：B6F1 **X-7** ·
        # B7F4 **X-03** · 立项书 §4.6（v2 候选）· COMPAT.md 的 `StateGraph`
        # 行。」—— 上述登记已随本 feature **销账**（B6F1 X-7 / B7F4 X-03 /
        # 立项书 §4.6 行 / COMPAT `StateGraph` 行 · 均为增量注记）。
        return self

    def add_edge(self, start_key: str | list[str], end_key: str) -> Self:
        """登记静态边（单源或多源），返回 ``self``。"""
        if not isinstance(end_key, str):
            raise TypeError(
                f"add_edge end_key must be str, got {type(end_key).__name__}"
            )

        if isinstance(start_key, str):
            if start_key == _END:
                raise ValueError("END cannot be a start node")
            if end_key == _START:
                raise ValueError("START cannot be an end node")
            self._record_edge(start_key, end_key)
            return self

        if isinstance(start_key, (list, tuple)):
            if not start_key:
                raise ValueError("multi-source edge must have at least one source")
            sources: list[str] = []
            for source in start_key:
                if not isinstance(source, str):
                    raise ValueError(f"multi-source edge source {source!r} is not a node")
                if source == _END:
                    raise ValueError("END cannot be a start node")
                if source not in self._nodes:
                    raise ValueError(f"Need to add_node `{source}` first")
                sources.append(source)
            if end_key == _START:
                raise ValueError("START cannot be an end node")
            if end_key != _END and end_key not in self._nodes:
                raise ValueError(f"Need to add_node `{end_key}` first")
            key = tuple(dict.fromkeys(sources))
            self._record_edge(key, end_key)
            return self

        raise TypeError(
            "add_edge start_key must be str, list[str] or tuple[str, ...], "
            f"got {type(start_key).__name__}"
        )

    def _record_edge(self, key: str | tuple[str, ...], target: str) -> None:
        targets = self._edges.setdefault(key, [])
        if target not in targets:
            targets.append(target)

    def add_conditional_edges(
        self,
        source: str,
        path: Callable[..., str | list[str]],
        path_map: list[str] | dict[str, str] | None = None,
    ) -> Self:
        """登记条件边（``path_map`` 支持 list / dict / None），返回 ``self``。"""
        if not isinstance(source, str):
            raise TypeError(
                f"add_conditional_edges source must be str, got {type(source).__name__}"
            )
        if not callable(path) and not (
            hasattr(path, "invoke") and callable(getattr(path, "invoke"))
        ):
            raise TypeError("add_conditional_edges path must be callable")

        normalized = _normalize_path_map(path, path_map)
        branch = _branch_name(path)
        used = self._branch_names.setdefault(source, set())
        if branch in used:
            raise ValueError(
                f"Branch with name `{branch}` already exists at `{source}`"
            )
        used.add(branch)
        self._conditional_edges.append(
            _ConditionalEdgeDraft(
                source=source,
                path=path,
                path_map=normalized,
                branch_name=branch,
            )
        )
        return self

    def add_sequence(self, nodes: Sequence[Any]) -> Self:
        """按**给定顺序**执行的一组节点（上游同款 · ``state.py:1032-1077`` 逐字对位）。

        ⚠️ **2026-12-12 B29F1 桩退役**（拆分而不删 · 原桩判词「**本版本不交付**
        （上游同款方法 · 另行立项）」保留为历史）。

        * ``nodes`` —— ``Callable`` 或 ``(name, Callable)`` 二元元组序列；无名 ⇒
          节点对象推断（``__name__`` → 类名 · 上游 ``_get_node_name`` 对位）；
        * 相邻节点自动登记顺序边 ``add_edge(previous, name)``；
        * 空序列 ⇒ ``ValueError("Sequence requires at least one node.")``；
          重名 ⇒ ``ValueError`` **文案逐字**（重名检查**先于** ``add_node`` ⇒
          上游文案优先于 freegraph 既有 "already present"）；
        * 链式返回 ``self``。
        """
        if len(nodes) < 1:
            raise ValueError("Sequence requires at least one node.")

        previous_name: str | None = None
        for node in nodes:
            if isinstance(node, tuple) and len(node) == 2:
                name, node = node
            else:
                name = _get_node_name(node)

            if name in self._nodes:
                raise ValueError(
                    f"Node names must be unique: node with the name '{name}' "
                    "already exists. "
                    "If you need to use two different runnables/callables with the "
                    "same name (for example, using `lambda`), please provide them "
                    "as tuples (name, runnable/callable)."
                )

            self.add_node(name, node)
            if previous_name is not None:
                self.add_edge(previous_name, name)

            previous_name = name

        return self

    def set_entry_point(self, key: str) -> Self:
        """指定**入口节点** —— **上游同款糖**：等价于 ``add_edge(START, key)``。

        上游 ``langgraph/graph/state.py:1079-1090``：``return self.add_edge(START, key)``。

        ⚠️ **2026-11-26 · 上游对齐批次 P4（发起者裁定）**：本方法原为「本版本不交付」
        的显式桩（B6F1 裁定 9）⇒ 因它只是**对已有 ``add_edge`` 的一行转发**（补齐零风险、
        且能消除上游经验用户的迁移坑）⇒ **已交付**；`add_sequence` / `set_node_defaults`
        仍为显式桩（底层能力不存在）。
        """
        return self.add_edge(_START, key)

    def set_conditional_entry_point(
        self,
        path: Callable[..., str | list[str]],
        path_map: list[str] | dict[str, str] | None = None,
    ) -> Self:
        """指定**条件入口** —— **上游同款糖**：等价于 ``add_conditional_edges(START, path, path_map)``。

        上游 ``langgraph/graph/state.py:1092-1114``：
        ``return self.add_conditional_edges(START, path, path_map)``。

        ⚠️ **2026-11-26 · 上游对齐批次 P4（发起者裁定）**：原为显式桩 ⇒ **已交付**
        （理由同 :meth:`set_entry_point`）。
        """
        return self.add_conditional_edges(_START, path, path_map)

    def set_finish_point(self, key: str) -> Self:
        """指定**结束节点** —— **上游同款糖**：等价于 ``add_edge(key, END)``。

        上游 ``langgraph/graph/state.py:1116-1127``：``return self.add_edge(key, END)``。

        ⚠️ **2026-11-26 · 上游对齐批次 P4（发起者裁定）**：原为显式桩 ⇒ **已交付**
        （理由同 :meth:`set_entry_point`）。
        """
        return self.add_edge(key, _END)

    def _validate_timeouts(self) -> None:
        """B29F1 · T027：sync 节点 + timeout ⇒ **compile 时** ``ValueError`` 拒绝。

        上游对位（2026-12-12 探针实测 · 候选 ④ 裁决 A）：``Pregel.validate()``
        （``main.py:933-936``）逐节点检查 timeout ⇒ ``validate_timeout_supported``
        （无 native async ⇒ 拒绝）· 文案逐字（``_internal/_timeout.py:7-27``）。
        本版无 native async ⇒ 拒绝面 = 全面（B30F1 接 native-async 检测）。

        ⚠️ **上游探针实测（2026-12-12）**：``StateGraph.validate()``（builder 级）
        **不**拒绝 timeout（timeout 检查属 compile 路径 / Pregel.validate）⇒ 本
        方法**只**由 ``compile()`` 调用 · **不**接入 ``validate()``（同构登记 ·
        契约 I-9「双入口同拒」表述经探针订正 · 拆分而不删）。

        ⚠️ US5/T035 扩展点：``set_node_defaults`` 实装后缺省 timeout 适用于
        **全部节点（含 handler）**⇒ 届时本方法需同时覆盖 defaults 面（当前
        defaults 槽恒 ``None`` · 桩未退役）。

        ⚠️ **2026-12-12 B29F1 · T035 已兑现**：桩已退役 ⇒ 下方循环同时覆盖
        defaults 面（``defaults_timeout`` 非 ``None`` ⇒ 同拒 · 上游同序：
        defaults 先应用 · ``Pregel.validate`` 检查应用后值 · ``main.py:933-936``
        + ``state.py:1288-1343``）。
        """
        defaults_timeout = self._node_defaults.get("timeout")
        for name, record in self._nodes.items():
            if record.timeout is not None or defaults_timeout is not None:
                if _is_async_callable_action(record.action):
                    continue  # B30F1：async 节点支持超时（native-asyncio 计时强制）
                raise sync_timeout_unsupported(name)

    def validate(self, interrupt: Sequence[str] | None = None) -> Self:
        """构建期校验入口；成功返回 ``self``，失败不修改构建器状态。"""
        self._build_spec()
        if interrupt is not None:
            self._validate_interrupt(interrupt)
        return self

    def set_node_defaults(
        self,
        *,
        retry_policy: RetryPolicy | Sequence[RetryPolicy] | None = None,
        cache_policy: CachePolicy | None = None,
        error_handler: Callable[..., Any] | None = None,
        timeout: float | timedelta | TimeoutPolicy | None = None,
    ) -> Self:
        """设置**图级节点策略缺省**（上游同款 · ``state.py:272-335`` 对位）。

        ⚠️ **2026-12-12 B29F1 桩退役**（拆分而不删 · 原桩判词保留为历史，见下）。

        语义（上游 docstring + ``fault-tolerance.md:468-481,553-562`` 逐字对位）：

        * **per-node 值恒优先**于这些缺省；
        * 缺省在 **``compile()`` 时应用** ⇒ 调用顺序任意（文档 :470）；
        * 适用矩阵（文档 :553-558）：``retry_policy`` / ``timeout`` ⇒ **全部节点**
          （含错误处理节点 —— 「handlers should be retried on transient
          failures」）；``cache_policy`` / ``error_handler`` ⇒ **仅普通节点**
          （缓存 handler 结果不安全 · 处理器不得自捕）；
        * ``timeout`` **调用时 coerce**（≤0 ⇒ ``ValueError`` · 上游 ``:334`` 同款）；
        * 「not inherited by subgraphs」（上游 ``state.py:281-282`` 逐字 ·
          B27F1 缺席下如实登记）。

        ⚠️ 历史依据（2026-11-26 · 上游对齐批次 P4 · 原文保留 · 拆分而不删）：
        「本方法**保持显式桩**……它设的是 ``retry_policy`` / ``cache_policy`` /
        ``error_handler`` / ``timeout`` 这些**节点策略**，而 freegraph 的
        ``add_node`` **本就没有这些关键字**（见 `COMPAT.md` 的 ``StateGraph`` 行）
        ⇒ 底层能力不存在 ⇒ **不得**假装实现。」—— 该登记已随本 feature **销账**
        （六关键字 + 策略引擎已交付 · COMPAT 步 18 · 增量注记）。
        """
        defaults = self._node_defaults
        if retry_policy is not None:
            defaults["retry_policy"] = retry_policy
        if cache_policy is not None:
            defaults["cache_policy"] = cache_policy
        if error_handler is not None:
            defaults["error_handler"] = error_handler
        if timeout is not None:
            defaults["timeout"] = TimeoutPolicy.coerce(timeout)
        return self

    def _validate_sources(self) -> None:
        for key in self._edges:
            if isinstance(key, str):
                if key != _START and key not in self._nodes:
                    raise ValueError(f"Found edge starting at unknown node '{key}'")
                continue
            for source in key:
                if source != _START and source not in self._nodes:
                    raise ValueError(f"Found edge starting at unknown node '{source}'")
        for draft in self._conditional_edges:
            if draft.source != _START and draft.source not in self._nodes:
                raise ValueError(
                    f"Found edge starting at unknown node '{draft.source}'"
                )

    def _validate_entrypoint(self) -> None:
        static_entry = any(
            (isinstance(key, str) and key == _START)
            or (isinstance(key, tuple) and _START in key)
            for key in self._edges
        )
        conditional_entry = any(
            draft.source == _START for draft in self._conditional_edges
        )
        if not static_entry and not conditional_entry:
            raise ValueError(
                "Graph must have an entrypoint: add at least one edge from START "
                "to another node"
            )

    def _validate_targets(self) -> None:
        for targets in self._edges.values():
            for target in targets:
                if target != _END and target not in self._nodes:
                    raise ValueError(f"Found edge ending at unknown node `{target}`")
        for draft in self._conditional_edges:
            if draft.path_map is None:
                continue
            for target in draft.path_map.values():
                if target != _END and target not in self._nodes:
                    raise ValueError(
                        f"At '{draft.source}' node, '{draft.branch_name}' branch "
                        f"found unknown target '{target}'"
                    )
        for name, record in self._nodes.items():
            for target, _label in record.destinations:
                if target != _END and target not in self._nodes:
                    raise ValueError(
                        f"At '{name}' node, destinations found unknown target "
                        f"'{target}'"
                    )

    def _validate_nodes(self) -> None:
        if not self._nodes:
            raise ValueError("Graph must have at least one node (node table is empty)")

    def _validate_interrupt(self, interrupt: Sequence[str]) -> None:
        for name in interrupt:
            if name not in self._nodes:
                raise ValueError(f"Interrupt node `{name}` not found")

    def _build_spec(self) -> _BuilderSpec:
        """执行构建期末校验并返回**新快照**（调用方修改不影响构建器）。"""
        schema_spec = parse_state_schema(self._schema)
        self._validate_sources()
        self._validate_entrypoint()
        self._validate_targets()
        self._validate_nodes()

        channels = build_channels(schema_spec)
        route_channel_names: dict[str, str] = {}
        for draft in self._conditional_edges:
            if draft.path_map is None:
                continue
            for target in draft.path_map.values():
                if target == _END or target in route_channel_names:
                    continue
                route_channel_names[target] = f"branch:to:{target}"
        for target, key in route_channel_names.items():
            channels[key] = EphemeralValue(key, Any, guard=False)

        state_channels = tuple(schema_spec.keys)
        # ── B29F1 · T035：set_node_defaults **compile 时应用**（上游
        #    state.py:1288-1343 结构对位 · per-node 恒优先 · 适用矩阵 ·
        #    **快照语义**（``replace`` 派生 · 构建器不可变 · 上游原地改 spec 的
        #    差异为结构映射 · 可观察等价：``compile()`` 两次同效）────────────
        defaults = self._node_defaults
        default_handler: Callable[..., Any] | None = defaults.get("error_handler")
        if default_handler is not None:
            if not callable(default_handler):
                raise TypeError(
                    "set_node_defaults error_handler must be callable, got "
                    f"{type(default_handler).__name__}"
                )
            if _DEFAULT_ERROR_HANDLER_NODE in self._nodes:
                raise ValueError(
                    f"Auto-generated default error handler node "
                    f"`{_DEFAULT_ERROR_HANDLER_NODE}` already exists."
                )
        effective: dict[str, _NodeRecord] = {}
        if default_handler is not None:
            # 共享缺省 handler 节点（上游 :1299-1310 对位：先以 retry/cache/
            # timeout 全 None 创建 · defaults 由下方循环套用 —— 矩阵行 1/2 ⇒
            # retry/timeout 适用 · 行 3/4 ⇒ cache/error_handler 不适用）
            effective[_DEFAULT_ERROR_HANDLER_NODE] = _NodeRecord(
                name=_DEFAULT_ERROR_HANDLER_NODE,
                action=default_handler,
                is_error_handler=True,
            )
        for name, record in self._nodes.items():
            effective[name] = replace(
                record,
                # retry / timeout ⇒ **全部节点**（含 handler）· per-node 恒优先
                #（上游 :1322-1324,1335-1337 同款条件）
                retry_policy=(
                    record.retry_policy
                    if record.retry_policy is not None
                    else defaults.get("retry_policy")
                ),
                timeout=(
                    record.timeout
                    if record.timeout is not None
                    else defaults.get("timeout")
                ),
                # cache / error_handler ⇒ **仅普通节点** · per-node 恒优先
                #（上游 :1313-1320,1326-1333 同款 ``not is_error_handler`` 条件）
                cache_policy=(
                    record.cache_policy
                    if record.cache_policy is not None or record.is_error_handler
                    else defaults.get("cache_policy")
                ),
                error_handler_node=(
                    record.error_handler_node
                    if record.error_handler_node is not None or record.is_error_handler
                    else (
                        _DEFAULT_ERROR_HANDLER_NODE
                        if default_handler is not None
                        else None
                    )
                ),
            )
        # ── B29F1 · T043：``input_schema`` 收窄 + mapper 折入（上游
        #    ``state.py:1516-1524`` 结构对位：effective schema =
        #    ``record.input_schema or 图级 schema``；subscribes 收窄 =
        #    ``parse_state_schema(X).keys`` · 否则全键逐字不变；mapper =
        #    ``_pick_mapper(effective)``（coercible ⇒ ``schema(**input)`` ·
        #    ⑥ 图级 dataclass/pydantic 承接 = plan 登记项 2 · FR-104 缺口）──
        per_node_subs: dict[str, tuple[str, ...]] = {}
        per_node_mappers: dict[str, Callable[[Any], Any] | None] = {}
        for _name, _record in effective.items():
            if _record.input_schema is not None:
                per_node_subs[_name] = tuple(
                    parse_state_schema(_record.input_schema).keys
                )
            else:
                per_node_subs[_name] = state_channels
            per_node_mappers[_name] = _pick_mapper(
                _record.input_schema
                if _record.input_schema is not None
                else self._schema
            )
        # ── B27F1 · T012：形态① 接线 —— ``_NodeRecord.action`` 为编译产物的
        # 节点 ⇒ ``NodeSpec.run`` = 子图 wrapper（:func:`_make_subgraph_runner`
        # · R-1）；其余节点 ⇒ 既有 ``_wrap_node_action`` 路径**逐字不变**。
        # 输入 / 输出过滤键集 = 编译期冻结（父 / 子非路由通道键）。──
        parent_state_keys = _state_channel_keys(channels)
        nodes: dict[str, NodeSpec] = {}
        for name, record in effective.items():
            if isinstance(record.action, CompiledGraph):
                run: Callable[..., Any] = _make_subgraph_runner(
                    record.action,
                    parent_keys=parent_state_keys,
                    child_keys=_state_channel_keys(record.action._spec.channels),
                )
                run._freegraph_async_runner = _make_async_subgraph_runner(  # type: ignore[attr-defined]
                    record.action,
                    parent_keys=parent_state_keys,
                    child_keys=_state_channel_keys(record.action._spec.channels),
                )
            else:
                run = _wrap_node_action(
                    record.action, mapper=per_node_mappers[name]
                )
            nodes[name] = NodeSpec(
                subscribes=per_node_subs[name],
                run=run,
                # B28F1 · defer 搬运（_NodeRecord.defer 已存在 · 仅搬运 · T006）
                defer=record.defer,
                # ── B29F1 · 策略字段搬运（T014 · data-model §1.3 · 隐藏 handler
                #    记录经同一推导自动注册 NodeSpec（is_error_handler=True）·
                #    defaults 应用 = T035（上方 effective 派生）────────────────
                retry_policy=_normalize_retry_policy(record.retry_policy),
                cache_policy=record.cache_policy,
                timeout=record.timeout,
                trace_policy=record.trace_policy,
                is_error_handler=record.is_error_handler,
                error_handler_node=record.error_handler_node,
            )
        edges = {key: tuple(targets) for key, targets in self._edges.items()}
        node_records = effective
        conditional_edges: list[_ConditionalEdgeSpec] = []
        for draft in self._conditional_edges:
            if draft.path_map is None:
                targets: tuple[str, ...] = ()
                route_channels: tuple[str, ...] = ()
                path_map = None
            else:
                targets = tuple(dict.fromkeys(draft.path_map.values()))
                route_channels = tuple(
                    f"branch:to:{target}" for target in targets if target != _END
                )
                path_map = dict(draft.path_map)
            conditional_edges.append(
                _ConditionalEdgeSpec(
                    source=draft.source,
                    branch=draft.branch_name,
                    path=draft.path,
                    path_map=path_map,
                    targets=targets,
                    route_channels=route_channels,
                )
            )

        return _BuilderSpec(
            channels=channels,
            nodes=nodes,
            node_records=node_records,
            edges=edges,
            conditional_edges=tuple(conditional_edges),
            context_schema=self._context_schema,
        )

    def compile(
        self,
        checkpointer: Checkpointer | None = None,
        *,
        cache: Any = None,
        store: Store | None = None,
        interrupt_before: Any = None,
        interrupt_after: Any = None,
        debug: bool = False,
        name: str | None = None,
        transformers: Sequence[Callable[[tuple[str, ...]], Any]] | None = None,
        tracer: Any = None,
    ) -> CompiledGraph:
        """编译成可执行产物（B7F2）。

        **顺序**：入口容器门（CV-11）→ ``_build_spec()``（构建期末校验）→
        ``GraphSpec`` 适配（构造期校验）→ 条件边 plain mapping → 注入项记录
        （``store`` 告警已由 B31F1 移除 · 拆分而不删）→ 返回**新**
        :class:`CompiledGraph`。

        本方法**不执行**任何节点 / 路由 / 归约器，不读环境变量，不做 I/O，
        每次调用取**独立快照**（可重复编译；不设 ``compiled`` 标志）。

        ⚠️ **2026-12-13/14 增量注记（注入面生效 · FR-026…FR-032 · DD-19…DD-25）**：

        * ``checkpointer=True/False``：编译期接受并记录；**运行期**语义逐字对齐
          上游（:func:`_resolve_run_checkpointer` · ``False`` 最优先 > config 覆盖
          ``__pregel_checkpointer`` > 根图 ``True`` ⇒ ``RuntimeError`` > 透传）；
        * ``cache``：**保持 ``Any``**（DD-24 · 生效不需要命名类型）；**结构化契约**
          = ``get`` / ``set`` / ``clear`` 三方法（对位上游 ``BaseCache`` 同步面
          ``langgraph/cache/base/__init__.py:15-48``）；注入后端经
          :meth:`CompiledGraph._effective_node_cache` 两级回落生效（注入优先 ·
          ``None`` ⇒ B29F1 缺省 ``_InProcessNodeCache`` · X-02 判据保持）；
          freegraph 后端 = **引用存储无 serde**（E-63 · B29F1 KR-5 已登记结构
          差异 ⇒ 只比可观察行为）；
        * ``transformers``：注解收紧为上游形态（纯 typing · 零新符号）；实证 =
          **纯流式消费**（E-61 · DR-17）⇒ 本层只做**持有面**（``CompiledGraph``
          公开属性 · X-12 命名差异维持）；消费 owner = B8F2（sync v3 StreamMux）/
          B30F1（async）；
        * ``store=``：B31F1 已交付生效（0 warning + ``Runtime.store`` 注入）；
          ``debug=`` / async 面范围外（B19F1+ / B30F1）。
        """
        before = _static_points(interrupt_before, "interrupt_before")
        after = _static_points(interrupt_after, "interrupt_after")

        # ── B29F1 · T027：timeout 拒绝（**_build_spec 之前** · 上游同序：
        #    Pregel.validate 的 timeout 检查先于结构校验 · main.py:933-936；
        #    ⚠️ validate() **不接**（上游探针实测 NO RAISE · 同构登记）──
        self._validate_timeouts()

        builder_spec = self._build_spec()
        # ⚠️ **B8F1**（裁定 14 · 承接条款 **H-3**）⇒ 条件边的 plain mapping
        # **由 L3 产出**（`_conditional_mapping()` · **恰 5 键** · 零归一化）
        # ⇒ ⇒ ⇒ **一次求值**（**MUST NOT** 在 `_graph_spec_from()` **内部**再调
        # 一次 ⇒ 同一载荷**两处派生** ⇒ 漂移风险）。
        conditional_edges = _conditional_mapping(builder_spec)
        spec = _graph_spec_from(builder_spec, before, after, conditional_edges)

        # ⚠️ **B31F1 裁定 14 翻转（2026-12-13 · X-02 · 拆分而不删）**：原此处有
        # 「compile(store=...) 已接受并记录，但 v1 不支持 Store」的 warnings.warn
        # （B7F2 裁定 14 ·「恰好 1 条」）—— v2 已取消（COMPAT v1 圆满清单设计决定 1）
        # 且 Store 实现已落地（B31F1：InMemoryStore + SqliteStore + get_store() +
        # Runtime.store 注入）⇒ warning 语义过期 ⇒ **移除**；store 经下方
        # CompiledGraph(store=store) 持面 → 运行入口 bind_store → Runtime.store
        # **真实生效**（P-16 流向同款）。其余五注入项「只记录不警告」口径不变。

        _validate_checkpointer(checkpointer)

        return CompiledGraph(
            spec=spec,
            builder_spec=builder_spec,
            conditional_edges=conditional_edges,
            checkpointer=checkpointer,
            store=store,
            cache=cache,
            debug=debug,
            name=name,
            transformers=transformers,
            interrupt_before_nodes=spec.interrupt_before,
            interrupt_after_nodes=spec.interrupt_after,
            tracer=tracer,
        )


# ── B30F1 增量（2026-12-18 · async 子图 wrapper / 状态聚合 / 流式孪生）──


async def _adrive_child_streamed_async(
    child_graph: "CompiledGraph",
    child_input: StateDict | None,
    patched: RunConfig,
    task_ns: str,
) -> dict[str, Any]:
    """stream 父会话下的 async 子图驱动（同步 ``_drive_child_streamed`` 对位）。"""
    ns_tuple = ns_to_stream_tuple(task_ns)
    parent_modes = current_sub_modes()
    modes = tuple(dict.fromkeys((*parent_modes, "updates", "values")))
    run_id = uuid.uuid4().hex
    interrupts: tuple[Any, ...] | None = None
    final: dict[str, Any] | None = None
    async for envelope in _astream_main_loop(
        child_graph, child_input, patched, modes, run_id
    ):
        mode = envelope["stream_mode"]
        payload = envelope["payload"]
        if (
            mode == "updates"
            and isinstance(payload, dict)
            and "__interrupt__" in payload
        ):
            interrupts = tuple(payload["__interrupt__"])
        elif (
            mode == "values"
            and isinstance(payload, dict)
            and "__interrupt__" not in payload
        ):
            final = dict(payload)
        if mode in parent_modes:
            push_subgraph_event(ns_tuple, envelope)
    if interrupts is not None:
        raise GraphInterrupt(interrupts)
    return final if final is not None else {}


def _make_async_subgraph_runner(
    child_graph: "CompiledGraph",
    *,
    parent_keys: tuple[str, ...],
    child_keys: tuple[str, ...],
):
    """async 子图 wrapper 工厂（W4 镜像 · B27F1 同步面为母版）。"""

    async def _asubgraph_run(node_input: dict[str, Any]) -> dict[str, Any]:
        run_config = current_run_config()
        parent_saver = current_run_saver()
        scratchpad = current_scratchpad()
        task_ns = current_task_ns()
        seed = list(scratchpad.resume) if scratchpad is not None else []
        pinned = (
            bool(seed)
            and scratchpad is not None
            and scratchpad.existing is not None
        )
        configurable = (
            dict(run_config.configurable) if run_config is not None else {}
        )
        configurable.pop("checkpoint_id", None)
        configurable[CHECKPOINT_NS_KEY] = task_ns
        if parent_saver is not None:
            configurable[_CHECKPOINTER_CONFIG_KEY] = parent_saver
        if pinned:
            configurable[RESUME_SEED_KEY] = seed
            configurable[RESUMING_KEY] = True
        patched = RunConfig(
            thread_id=(
                run_config.resolved_thread_id() if run_config is not None else None
            ),
            context=(run_config.context if run_config is not None else None),
            metadata=(run_config.metadata if run_config is not None else {}),
            tags=(run_config.tags if run_config is not None else ()),
            configurable=configurable,
            max_concurrency=(
                run_config.max_concurrency if run_config is not None else None
            ),
            recursion_limit=(
                run_config.recursion_limit if run_config is not None else 10007
            ),
        )
        child_input: StateDict | None = (
            None
            if pinned
            else {key: node_input[key] for key in child_keys if key in node_input}
        )
        try:
            with bind_nested():
                if current_subgraph_streaming():
                    final_state = await _adrive_child_streamed_async(
                        child_graph, child_input, patched, task_ns
                    )
                else:
                    child_saver = _resolve_run_checkpointer(
                        child_graph.checkpointer, patched
                    )
                    result = await arun_graph(
                        child_graph._spec,
                        child_input,
                        checkpointer=child_saver,
                        config=patched,
                        node_cache=child_graph._effective_node_cache(),
                    )
                    final_state = dict(result.state)
        except GraphInterrupt as exc:
            if scratchpad is not None and exc.args and exc.args[0]:
                scratchpad.existing = exc.args[0][0]
                scratchpad.bubbled = tuple(exc.args[0])
            raise
        if scratchpad is not None and seed:
            scratchpad.resume = []
        return {key: final_state[key] for key in parent_keys if key in final_state}

    _asubgraph_run.__freegraph_subgraph__ = True
    _asubgraph_run.__freegraph_async_capable__ = True
    return _asubgraph_run


def _aggregate_subgraph_states_async(
    graph: "CompiledGraph",
    snapshot: StateSnapshot,
    saver: Any,
    cfg: RunConfig,
) -> Any:
    """async ``get_state(subgraphs=True)`` 的子图聚合（经 ``saver.aget_tuple``）。"""

    async def _run() -> StateSnapshot:
        thread_id = cfg.resolved_thread_id()
        loop_ns = cfg.configurable.get("checkpoint_ns") or ""
        new_tasks: list[Any] = []
        changed = False
        for task in snapshot.tasks:
            record = graph._builder_spec.node_records.get(task.name)
            child_graph = (
                record.action
                if record is not None and isinstance(record.action, CompiledGraph)
                else None
            )
            if child_graph is None:
                new_tasks.append(task)
                continue
            task_key = task.id
            child_ns = assemble_task_ns(
                loop_ns, task.name, task_ns_segment(thread_id, task_key)
            )
            child_cfg = RunConfig(
                thread_id=thread_id,
                configurable={"checkpoint_ns": child_ns},
            )
            child_tuple = await saver.aget_tuple(child_cfg)
            if child_tuple is None:
                new_tasks.append(task)
                continue
            child_snapshot = _state_read.assemble_snapshot(
                child_tuple.snapshot,
                child_tuple.scheduler,
                child_tuple.pending_writes,
                apply_values=True,
                spec=child_graph._spec,
            )
            child_snapshot = await _aggregate_subgraph_states_async(
                child_graph, child_snapshot, saver, child_cfg
            )
            new_tasks.append(task._replace(state=child_snapshot))
            changed = True
        if not changed:
            return snapshot
        return snapshot._replace(tasks=tuple(new_tasks))

    return _run()

async def _astream_main_loop(
    graph,
    input: StateDict,
    config: RunConfig | Mapping[str, Any] | None,
    modes: tuple[str, ...],
    run_id: str,
) -> Iterator[dict[str, Any]]:
    """L3 主循环：反复驱动 L2 私有单轮入口（与上游 ``while loop.tick()`` 同构）。"""
    spec = graph._spec
    mode = _trace_mode(graph._tracer)
    if mode == _TRACE_OWN:
        from .observability._inject import trace_run_scope

        trace_cm: Any = trace_run_scope(graph._tracer)
    elif mode == _TRACE_MASK:
        from .observability._inject import trace_run_scope

        trace_cm = trace_run_scope(None)
    else:
        trace_cm = nullcontext()
    # ⚠️ B31F1（2026-12-13 · FR-006）：store 绑定于 stream 共同内环 ——
    # stream / stream_events / v3 投影三入口共环（research 遗留项 4 闭环：
    # 三入口均经本方法 ⇒ 单点绑定全覆盖）。
    # B7F2 增量（FR-026 · DD-19）：运行期 bool / config 覆盖解析同落本内环
    # （单点 ⇒ stream / stream_events / v3 投影三入口全覆盖）。
    checkpointer = _resolve_run_checkpointer(graph.checkpointer, config)
    # B7F2 增量（FR-027 · DD-21）：有效缓存后端两级回落（单点解析一次）。
    node_cache = graph._effective_node_cache()
    with (
        trace_cm,
        bind_store(graph.store),
        StreamSession(spec, input, config, run_id=run_id) as session,
    ):
        thread_id = session.thread_id
        run_config = resolve_config(config)
        # B27F1 · T020 补漏：stream 路径的 loop ns（任务 ns 装配式的
        # parent_ns 输入 · 与 _run_graph_loop 同款口径 · D-07 探针实证）
        loop_ns = run_config.configurable.get("checkpoint_ns") or ""
        writer: StreamCheckpointWriter | None = None
        if (
            "checkpoints" in modes
            and checkpointer is not None
            and not isinstance(checkpointer, bool)
            and thread_id
        ):
            writer = StreamCheckpointWriter(spec, checkpointer, run_config)
            written = writer.prepare(session.state)
            if written is not None:
                yield _event(
                    "checkpoints",
                    writer.snapshot_of(written),
                    run_id,
                    thread_id,
                )
        if "values" in modes:
            yield _event(
                "values",
                _full_state(spec, session.initial_sparse),
                run_id,
                thread_id,
            )

        round_index = 1
        while True:
            step = round_index
            round_index += 1
            if writer is not None:
                collector, token = bind_error_interrupts()
            else:
                collector, token = [], None
            try:
                result = await _astream_tick(
                    spec,
                    session.state,
                    max_steps=session.max_steps,
                    max_concurrency=session.max_concurrency,
                    route_config=session.route_config,
                    node_cache=node_cache,
                    loop_ns=loop_ns,  # B27F1 · T020 补漏
                )
            except GraphInterrupt as exc:
                if token is not None:
                    reset_error_interrupts(token)
                interrupts = tuple(exc.args[0]) if exc.args else ()
                for value in session.take_custom():
                    if "custom" in modes:
                        yield _event("custom", value, run_id, thread_id)
                if "updates" in modes:
                    yield _event(
                        "updates",
                        {"__interrupt__": interrupts},
                        run_id,
                        thread_id,
                    )
                captured = session.take_round_tasks()
                if "tasks" in modes:
                    for task in captured:
                        yield _event("tasks", task, run_id, thread_id)
                if "debug" in modes:
                    for task in captured:
                        yield _debug_event(step, task, run_id, thread_id)
                if "values" in modes:
                    sparse = dict(session.sparse_state())
                    sparse["__interrupt__"] = interrupts
                    yield _event(
                        "values",
                        _full_state(spec, sparse),
                        run_id,
                        thread_id,
                    )
                if writer is not None:
                    written = writer.on_interrupt(
                        session.state, captured, interrupts
                    )
                    yield _event(
                        "checkpoints",
                        writer.snapshot_of(written),
                        run_id,
                        thread_id,
                    )
                break
            except BaseException:
                if token is not None:
                    reset_error_interrupts(token)
                for value in session.take_custom():
                    if "custom" in modes:
                        yield _event("custom", value, run_id, thread_id)
                if writer is not None:
                    writer.on_error(collector)
                raise
            else:
                if token is not None:
                    reset_error_interrupts(token)

            if result is None:
                break

            for value in session.take_custom():
                if "custom" in modes:
                    yield _event("custom", value, run_id, thread_id)
            if "updates" in modes:
                for task in result.tasks:
                    yield _event(
                        "updates",
                        {task.name: task.result},
                        run_id,
                        thread_id,
                    )
            if "tasks" in modes:
                for task in result.tasks:
                    yield _event("tasks", task, run_id, thread_id)
            if "debug" in modes:
                for task in result.tasks:
                    yield _debug_event(step, task, run_id, thread_id)
            if "values" in modes:
                yield _event(
                    "values",
                    _full_state(spec, result.state),
                    run_id,
                    thread_id,
                )
            if writer is not None:
                written = writer.after_result(session.state, result)
                yield _event(
                    "checkpoints",
                    writer.snapshot_of(written),
                    run_id,
                    thread_id,
                )


async def _astream_main_loop_tagged(
    graph,
    input: StateDict,
    config: RunConfig | Mapping[str, Any] | None,
    modes: tuple[str, ...],
    run_id: str,
) -> Iterator[tuple[tuple[str, ...], dict[str, Any]]]:
    """**B27F1 · T013**：``subgraphs=True`` 穿透管道（R-9 / I-10）。

    产出 ``(ns, 四键信封)`` 二元组：**根事件** ns =
    ``ns_to_stream_tuple(本 loop ns)``（普通根 = ``()`` · F-6 / KEEP-1）；
    **子层事件**来自扇出收集器（wrapper ``push_subgraph_event`` ·
    每轮 tick 后**先排空收集器再发本层事件** ⇒ 子层先于父层 ·
    P-hitl / D-09 顺序判词）。

    ``bind_subgraph_fanout`` / ``bind_sub_modes`` 在本生成器体绑定
    （worker 线程经 ``copy_context()`` 继承 ⇒ wrapper 可写 · 父内环可读）；
    ``run_config`` / stream 驱动形态由 ``StreamSession`` 绑定（单点）。

    ⚠️ 错误路径：内环异常 ⇒ 收集器残留**弃置**（异常原样传播 · 事件
    顺序判词不适用）。
    """
    run_config = resolve_config(config)
    root_ns = ns_to_stream_tuple(
        run_config.configurable.get("checkpoint_ns") or ""
    )
    collector: list[tuple[tuple[str, ...], dict[str, Any]]] = []
    with bind_subgraph_fanout(collector), bind_sub_modes(modes):
        async for envelope in _astream_main_loop(graph, input, config, modes, run_id):
            for ns, child_envelope in take_subgraph_events():
                yield (ns, child_envelope)
            yield (root_ns, envelope)
        for ns, child_envelope in take_subgraph_events():
            yield (ns, child_envelope)
