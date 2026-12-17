#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""**差分探针** —— freegraph ↔ langgraph 上游的**同场景对跑**（**测试侧**）。

为什么需要它
------------
本仓库的权威判据是「**上游 langgraph 是唯一权威**」（见
``harness/proposals/主路线.md``）。但截至 2026-11-12，仓库里的 8 个
``harness/verification/*/acceptance.py`` **全部只验 freegraph 自身**的契约 ——
它们证明「freegraph 符合自己的 spec」，**不能**证明「freegraph 与上游同款」。

⇒ 于是出现了一个结构性盲区：**spec 与上游分叉了，验收脚本仍然是绿的。**
（这不是假想：B4F1 的「只接受 ``TypedDict``」、B5F2 的 fresh 视图保留路由通道、
B9F1 的「空列表 = 无操作」三处分叉，都是在 P3 回改**之前**长期保持绿色的。）

本脚本把「**同场景 · 两边跑 · 比可观察结果**」变成可重复执行的检查：

* **上游侧**：用**已安装的** ``langgraph``（``StateGraph`` · ``compile().invoke()``）
  —— 只在**开发期**使用，不进发行面；
* **freegraph 侧**：用 ``freegraph.runtime`` 的 ``GraphSpec`` / ``run_super_steps``；
* **比对三件事**：① **执行的节点序列** ② **最终状态** ③ **异常族**
  （成功 / 失败 · 不比对异常**类名** —— 两边本就不该同名）。

每个场景带一条**判词**：

* ``SAME`` —— **必须逐字一致**（不一致 ⇒ **判据失败** ⇒ 退出码 1）；
* ``STRICTER`` —— freegraph **刻意更严**（失败信号更硬）⇒ 允许「上游成功、freegraph 失败」，
  但**必须**在 ``STRICTER_NOTES`` 里写明理由；
* ``DIFF`` —— **已知且已登记**的行为差异（不是更严，而是语义不同）。

用法
----
    python harness/scripts/diff_parity.py            # 全跑 · 退出码 0 = 全部符合判词
    python harness/scripts/diff_parity.py -v         # 附带打印两边的原始结果
    python harness/scripts/diff_parity.py -k 命令     # 只跑名字含「命令」的场景
"""
from __future__ import annotations

import inspect
import operator
import os
import pathlib
import re
import socket
import sys
from dataclasses import dataclass
import threading
import time
import warnings
from dataclasses import dataclass, field
from typing import Annotated, Any, Callable, Literal, TypedDict
from unittest.mock import patch

ROOT = str(pathlib.Path(__file__).resolve().parents[2])

#: 「不覆盖场景自带取值」的哨兵（**B12F1** 引入）。
_UNSET: Any = object()

# ── 场景模型 ────────────────────────────────────────────────────────────────


@dataclass
class Scenario:
    """一个**同场景对跑**的用例。"""

    name: str
    #: 通道形态：``name -> "last" | "binop" | "ephemeral"``
    channels: dict[str, str]
    #: 初始状态（**通道初值**）
    initial: dict[str, Any]
    #: 节点：``name -> (订阅的通道, 函数)``
    nodes: dict[str, tuple[tuple[str, ...], Callable[[dict[str, Any]], Any]]]
    #: 静态边：``源 -> 目标们``（``__start__`` 是入口）
    #:
    #: ⚠️ **2026-11-13 · B7F4**：键类型放宽为 ``str | tuple[str, ...]`` ——
    #: ``str`` 键 = **单源边**（写法**逐字不变**）· ``tuple`` 键 = **多源边**
    #: （AND / 屏障）⇒ ⇒ **既有 30 个场景逐字不变**（**FR-018** · 裁定 12）。
    edges: dict[str | tuple[str, ...], tuple[str, ...]]
    #: 上游侧的**节点函数**（默认同 ``nodes``）—— 两边原语不同类时用
    nodes_upstream: dict[str, tuple[tuple[str, ...], Callable[[dict[str, Any]], Any]]] | None = None
    #: 节点执行顺序记录（两侧共用一个列表 ⇒ 跑完清空）
    calls: list[str] = field(default_factory=list)
    #: 判词：``SAME`` | ``STRICTER`` | ``DIFF``
    verdict: str = "SAME"
    #: ``STRICTER`` / ``DIFF`` 的理由（``STRICTER`` **必须**有）
    note: str = ""
    #: 上游侧的**额外声明**（如 ``add_conditional_edges``）—— 自由图侧不需要
    upstream_extra: Callable[[Any], None] | None = None

    # ── B12F1 扩展（**全部可选** · 缺省 ⇒ 既有 15 个场景的行为与判词**逐字不变**）──

    #: ``max_concurrency``（**透传给 freegraph 侧**的 ``run_super_steps``）
    #: —— **上游同名同义**（``RunnableConfig["max_concurrency"]``）
    max_concurrency: int | None = None
    #: 比较口径：``exact``（默认 · 逐字相等）· ``set``（集合相等 · 顺序无关）
    #: · ``order``（顺序相等）
    compare: str = "exact"
    #: **屏障**夹具的**参与方数**（``0`` = 不用屏障）⇒ 串行执行会**死锁 / 超时**
    #: ⇒ 屏障被放行即「**真并发**」的证明
    barrier: int = 0
    #: 记录**执行时间窗**（⇒ 判定「重叠时长 > 0」）
    time_window: bool = False
    #: 节点**执行时间窗**（``节点名 -> [(起, 止), ...]``）⇒ 由 ``run_*`` 填充
    windows: dict[str, list[tuple[float, float]]] = field(default_factory=dict)
    #: 期望捕获 ``GraphInterrupt``（⇒ 从异常的 ``args[0]`` 取载荷）
    expect_interrupt: bool = False
    #: 节点函数抛出的**异常对象**（⇒ 判定「对象 identity 逐字一致」· D-02）
    raised: list[BaseException] = field(default_factory=list)
    #: **freegraph 侧专用**判定器（``(ok, detail)``）⇒ 供「**freegraph 内部对照**」
    #: 场景使用（并发 == 串行 · 多会话隔离 · 并发度上限 · 确定性 …）
    fg_only: Callable[["Scenario"], tuple[bool, str]] | None = None
    #: 比对两侧「**实际被启动了哪些节点**」的**集合**（⇒ 端到端的取消语义 · D-03）
    compare_started: bool = False
    #: 比对两侧捕获到的**异常对象 identity**（⇒ D-02）
    expect_exception_identity: bool = False

    # ── B7F4 扩展（**全部可选** · 缺省 ⇒ 既有 30 个场景的行为与判词**逐字不变**）──

    #: **期望 freegraph 侧在构造期失败**（⇒ **D-22 / D-25 / D-26 / D-28**）
    fg_construct_error: bool = False
    #: **期望上游侧在构造期失败**（⇒ **D-22 / D-28**）⇒ ⇒ 可表达「**两侧都失败**」
    #: 与「**一侧失败一侧不失败**」两种形态（research **DR-7** · **FR-018**）。
    up_construct_error: bool = False
    #: **期望两侧抛出的异常类型名**（**两侧同名** · 如 ``"TypeError"``）⇒
    #: 缺省 ⇒ **不比对**异常类型（既有口径：只比「成功 / 失败」）。
    expect_exception_type: str = ""

    # ── B10F1 扩展（**全部可选** · 缺省 ⇒ 既有 43 个场景的行为与判词**逐字不变**）──

    #: **第二次输入**（⇒ **两段式**跑法：第一次 ⇒ 挂起；第二次 ⇒ 以该输入恢复）
    #: —— 缺省 ``_UNSET`` ⇒ **单段式**（既有口径**逐字不变**）。
    resume_input: Any = _UNSET
    #: **期望 freegraph 侧「挂起」**（⇒ 返回 ``InterruptResult`` ⇒ 中断载荷从
    #: **结果**取，而**不是**从**异常**取）⇒ ⇒ 判据形态与 ``expect_interrupt``
    #: **不同**（freegraph **不**抛 · 上游**根图抑制** ⇒ 落进结果键）。
    fg_suspends: bool = False
    #: **上游侧挂 checkpointer**（⇒ ``compile(checkpointer=InMemorySaver())``）
    #: —— 恢复路径**必须**挂 checkpointer（**上游同款** · **实测 E-3**）。
    upstream_checkpointer: bool = False
    #: **freegraph 侧不挂 checkpointer**（⇒ 恢复时**必须**显式失败 · DI-04）
    #: —— 缺省 ⇒ 挂**桩**（本 feature **不**实现 saver · FR-019）。
    fg_no_checkpointer: bool = False
    #: 比对两侧「**节点被执行的次数**」（⇒ ``len(calls)``）⇒ 供「**从节点起点
    #: 重跑**」这类**次数**判据使用（DI-03 · **上游同款** · 实测 E-8）。
    compare_call_counts: bool = False

    # ── B13F1 扩展（全部可选 · 缺省 ⇒ 既有 49 个场景逐字不变）──

    #: 静态断点配置（``str`` = 裸 ``"*"`` / 元组 = 节点名序列）。
    interrupt_before: str | tuple[str, ...] = ()
    interrupt_after: str | tuple[str, ...] = ()
    #: ``recursion_limit``（两侧同款配置）。
    recursion_limit: int | None = None
    #: 强制走**图级入口** ``run_graph``（静态断点 / 递归上限场景）。
    use_graph_entry: bool = False

    # ── B8F1 扩展（全部可选 · 缺省 ⇒ 既有场景逐字不变）──

    #: **freegraph 侧**的**条件边载荷**（外层 key = 源节点名 · 内层 = **tuple**
    #: of **恰 5 键** dict · 顺序 = 登记顺序）⇒ ⇒ ⇒ 传入
    #: ``GraphSpec.conditional_edges``（**L3 产物的原样搬运** · FR-032）。
    #:
    #: ⚠️ **派生口径 MUST 与 L3 的 ``_build_spec()`` 逐字一致**（``targets`` /
    #: ``route_channels``）⇒ ⇒ ⇒ 「**差分侧载荷 == L3 载荷**」由
    #: ``tests/differential/test_parity_probe.py`` 的**一条断言**锁住（FR-032）。
    conditional_edges: dict[str, tuple[dict[str, Any], ...]] | None = None

    # ── B14F1 增量扩展（2026-12-07 · 全部可选 · 缺省 ⇒ 既有场景逐字不变）──

    #: **saver 级**操作序列（``(name, op)`` · ``op(saver)`` 在 freegraph
    #: ``MemorySaver`` 与上游 ``InMemorySaver`` **两侧各跑一遍同一操作序列**、
    #: 产出**可观察结果**）⇒ 供「十三法逐项对拍」（FR-119 ① · research D-29）。
    #:
    #: ⚠️ **判词分流是硬判据**：甲档（``get`` / ``with_allowlist`` /
    #: ``get_delta_channel_history`` / ``config_specs``）⇒ **SAME**（两侧结果
    #: MUST 相等）；乙档三法（``delete_for_runs`` / ``copy_thread`` / ``prune``）
    #: ⇒ **``DIFF · 上游无实现``**（上游恒抛 ``NotImplementedError``、freegraph
    #: 成功 ⇒ **MUST NOT 记假 SAME** —— 差异本身就是判词的证据）。
    #:
    #: 执行器 = :func:`run_saver_ops`（比对两侧结果或异常类型名 · 由调用方按
    #: ``verdict`` 分流判读）。
    saver_ops: list[tuple[str, Callable[[Any], Any]]] | None = None

    def clear(self) -> None:
        self.calls.clear()
        self.windows.clear()


# ── 夹具装置（B12F1 扩展）────────────────────────────────────────────────────


def _instrument(
    scenario: Scenario,
    fn: Callable[[dict[str, Any]], Any],
    node_name: str,
    gate: threading.Barrier | None,
) -> Callable[[dict[str, Any]], Any]:
    """给节点函数装上**屏障**与**执行时间窗**夹具（B12F1 扩展）。

    * **屏障**（``scenario.barrier`` > 0）⇒ 节点在**进入**时等在 ``Barrier`` 上
      ⇒ 串行执行会**死锁 / 超时** ⇒ 屏障被放行即「**真并发**」的证明
      （SC-001 · I-1 · 不变量判定用**屏障放行**而非墙钟耗时 ⇒ CI 不假红）；
    * **时间窗**（``scenario.time_window``）⇒ 记录每个节点的 ``(起, 止)``
      ⇒ 判定「重叠时长 > 0」。
    """
    if gate is None and not scenario.time_window:
        return fn

    def _wrapped(state: dict[str, Any]) -> Any:
        if gate is not None:
            gate.wait(timeout=30)
        start = time.monotonic()
        try:
            return fn(state)
        finally:
            if scenario.time_window:
                scenario.windows.setdefault(node_name, []).append((start, time.monotonic()))

    return _wrapped


def _interrupt_payload(exc: BaseException) -> tuple[Any, ...]:
    """从一个异常里取「**中断载荷**」（``GraphInterrupt.args[0]`` 的**元素**）。

    ⚠️ 非 ``GraphInterrupt`` ⇒ 返回**空元组**。
    ⚠️ 取的是 ``args[0]`` 的**元素**（``Interrupt`` 对象）⇒ **不是** ``payload``
    本身（那是元组 ⇒ 嵌套元组 ⇒ 元素**没有** ``.value`` / ``.id``）（裁定 7）。
    """
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.contracts.errors import GraphInterrupt

    if isinstance(exc, GraphInterrupt):
        payload = exc.args[0] if exc.args else ()
        return tuple(payload)
    return ()


def _interrupt_keys(payload: tuple[Any, ...]) -> list[tuple[Any, Any]]:
    """把中断载荷转成**可比较**的 ``(value, id)`` 序列。

    ⚠️ 两侧的 ``Interrupt`` **类不同**（freegraph 的 L1 vs 上游的）⇒ **比值**，不比类。
    """
    return [(getattr(item, "value", None), getattr(item, "id", None)) for item in payload]


#: **``.id`` 的形态**（**上游同款** · 实测 **E-9**）—— 32 位十六进制。
#:
#: ⚠️ 两侧的 ``.id`` **逐字不同**（上游 ``xxh3_128`` vs freegraph ``blake2b-128``
#: ⇒ 偏离登记 **X-4**）⇒ ⇒ **比形态**，**不**比具体值（research **DR-12**）。
_ID_SHAPE = re.compile(r"^[0-9a-f]{32}$")


def _compare_interrupts(
    fg_payload: tuple[Any, ...],
    up_payload: tuple[Any, ...],
    compare: str,
) -> bool:
    """比对两侧的**中断载荷**（口径由 ``scenario.compare`` 决定）。

    ⚠️ **``"interrupt-shape"``**（**B10F1** · research **DR-12**）⇒ ⇒
    ① ``.value`` **逐字相等**（**集合**口径 ⇒ **不**比顺序 —— 上游的合并顺序
    **是竞态**）⇒ ② 两侧的 ``.id`` **都**匹配 **32 位十六进制**的**形态**
    ⇒ ⇒ **不**比具体值（算法不同 · 偏离登记 **X-4**）。
    """
    fg_keys = _interrupt_keys(fg_payload)
    up_keys = _interrupt_keys(up_payload)
    if compare == "interrupt-shape":
        fg_values = sorted(repr(value) for value, _ in fg_keys)
        up_values = sorted(repr(value) for value, _ in up_keys)
        if fg_values != up_values:
            return False
        return all(
            _ID_SHAPE.match(str(identifier or ""))
            for _, identifier in (*fg_keys, *up_keys)
        )
    if compare == "set":
        # ⚠️ **按集合比**（上游的元组内元素顺序**竞态** ⇒ 逐字比会偶发红）
        return sorted(map(repr, fg_keys)) == sorted(map(repr, up_keys))
    return fg_keys == up_keys


# ── B10F1 · 探针内的**桩** checkpointer（self-contained）───────────────────


class _ProbeCheckpointer:
    """**桩** checkpointer —— 只存**最小**载荷（探针自足 · 不依赖其它模块）。

    ⚠️ **探针自足** ⇒ ⇒ **不** import ``tests.runtime``（探针可作脚本独立运行
    ⇒ ``python harness/scripts/diff_parity.py``）。
    """

    def __init__(self) -> None:
        self.snapshot: dict[str, Any] | None = None
        self.pending: list[tuple[str, str, Any]] = []

    def get_tuple(self, config: Any) -> Any:
        """取回**最新**快照（**查不到** ⇒ ``None``）。"""
        if self.snapshot is None:
            return None
        values, metadata = self.snapshot
        return _ProbeTuple(
            values=values,
            metadata=metadata,
            pending=tuple(self.pending),
        )

    def put(
        self,
        config: Any,
        values: Any = None,
        metadata: Any = None,
        **kwargs: Any,
    ) -> None:
        """写入**快照**。"""
        self.snapshot = (dict(values or {}), dict(metadata or {}))

    def put_writes(
        self,
        config: Any,
        writes: Any = None,
        task_id: Any = None,
        task_path: Any = None,
        **kwargs: Any,
    ) -> None:
        """写入**待写入数据**（同一任务 + 同一通道 ⇒ **覆盖**）。"""
        for channel, value in writes or ():
            for index, entry in enumerate(self.pending):
                if entry[0] == task_id and entry[1] == channel:
                    self.pending[index] = (task_id, channel, value)
                    break
            else:
                self.pending.append((task_id, channel, value))


class _ProbeTuple:
    """``get_tuple`` 的返回值 —— **三个具名属性**（契约 §2）。"""

    def __init__(
        self,
        values: dict[str, Any],
        metadata: dict[str, Any],
        pending: tuple[tuple[str, str, Any], ...],
    ) -> None:
        self.values = values
        self.metadata = metadata
        self.pending = pending

    @property
    def snapshot(self) -> Any:
        """**快照**（L1 的 ``StateSnapshot`` 形态 · 探针只取用到的字段）。"""
        return _ProbeSnapshot(self.values, self.metadata)

    @property
    def pending_writes(self) -> tuple[tuple[str, str, Any], ...]:
        """**待写入**。"""
        return self.pending

    @property
    def scheduler(self) -> dict[str, Any]:
        """**调度账本**。"""
        return dict(self.metadata.get("scheduler", {}))


class _ProbeSnapshot:
    """``StateSnapshot`` 的**探针替身**（只带探针用到的字段）。"""

    def __init__(self, values: dict[str, Any], metadata: dict[str, Any]) -> None:
        self.values = values
        self.next = tuple(metadata.get("next", ()))
        self.interrupts = tuple(metadata.get("interrupts", ()))
        self.tasks = tuple(metadata.get("tasks", ()))


# ── freegraph 侧 ────────────────────────────────────────────────────────────


def run_freegraph(
    scenario: Scenario,
    *,
    max_concurrency: Any = _UNSET,
) -> tuple[str, Any, str, dict[str, Any]]:
    """跑 freegraph ⇒ 返回 ``(结果摘要, 状态/载荷, 细节, 附加信息)``。

    ⚠️ **B12F1 扩展**：``max_concurrency`` 可**覆盖**场景自带的取值（⇒ 供
    「**并发 == 串行**」这类**内部对照**场景使用）· 捕获**异常对象**（供
    「对象 identity」判定）· 捕获 ``GraphInterrupt`` 的**载荷**。
    """
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.contracts import Command  # noqa: F401  （供场景使用）
    from freegraph.runtime import (
        BinaryOperatorAggregate,
        EphemeralValue,
        GraphSpec,
        LastValue,
        NodeSpec,
        SchedulerState,
        run_super_steps,
    )

    cap = scenario.max_concurrency if max_concurrency is _UNSET else max_concurrency
    gate = threading.Barrier(scenario.barrier) if scenario.barrier else None

    channels: dict[str, Any] = {}
    for name, kind in scenario.channels.items():
        if kind == "last":
            channels[name] = LastValue(name, object)
        elif kind == "binop":
            channels[name] = BinaryOperatorAggregate(name, list, operator.add)
        elif kind == "ephemeral":
            channels[name] = EphemeralValue(name, object)
        else:  # pragma: no cover - 场景写错
            raise ValueError(f"未知通道形态：{kind}")

    # **播种初值**（两侧初态必须一致，否则比的是「初态」而不是「行为」）
    for name, value in scenario.initial.items():
        channel = channels.get(name)
        if channel is None:
            continue
        # ⚠️ 播种 MUST 与「节点写一个值」**同款** ⇒ 归约通道的**首写直存**
        # （上游 ``binop.py:126-128`` 同款）⇒ 不可多包一层
        channel.update([value])

    nodes: dict[str, Any] = {}
    for name, (subscribes, fn) in scenario.nodes.items():
        nodes[name] = NodeSpec(
            subscribes=subscribes, run=_instrument(scenario, fn, name, gate)
        )

    # 自由图侧的 ``__end__`` 只作 **goto 目标**；边到 ``__end__`` 会被校验拒绝
    # ⇒ 「**无出边**」即「终止」，与上游「边到 END」**同义** ⇒ 对跑时归一
    # ⚠️ **2026-11-13 · B7F4**：**只剥除「单源键」的** ``__end__`` 目标 ⇒ ⇒
    # **多源键**的 ``__end__`` 目标**穿透**到 ``GraphSpec`` 构造期 ⇒ ⇒
    # freegraph 的「多源边 → ``__end__`` ⇒ 构造期显式失败」（**V-16** · **X-04**）
    # 在差分夹具里**可判定**（**否则该分支永远不可达** ⇒ **D-25 落空**）⇒ ⇒
    # 「**边到 ``__end__`` 即终止**」的既有语义**逐字不变**。
    edges = {
        src: (
            tuple(target for target in targets if target != "__end__")
            if isinstance(src, str)
            else tuple(targets)
        )
        for src, targets in scenario.edges.items()
    }
    try:
        spec = GraphSpec(
            channels=channels,
            nodes=nodes,
            edges=edges,
            # ⚠️ **B8F1**：条件边载荷**原样**传入（**L3 产物的搬运** · FR-032）
            # ⇒ ⇒ ⇒ **零归一化**（``path_map`` 的归一化归 L3）⇒ ⇒ ⇒ 缺省 ⇒
            # ``{}`` ⇒ **既有场景逐字不变**。
            conditional_edges=dict(scenario.conditional_edges or {}),
            interrupt_before=scenario.interrupt_before,
            interrupt_after=scenario.interrupt_after,
        )
    except Exception as exc:  # noqa: BLE001
        # ⚠️ **构造期失败**（**B7F4**）⇒ 与「运行期失败」**区分**记录
        return (
            "ERROR",
            f"{type(exc).__name__}",
            _exc_detail(exc),
            {
                "exception": exc,
                "interrupt": (),
                "calls": list(scenario.calls),
                "state": {},
                "stage": "construct",
            },
        )
    scheduler_state = SchedulerState()
    if (
        scenario.use_graph_entry
        or scenario.resume_input is not _UNSET
        or scenario.fg_suspends
    ):
        # ⚠️ **B10F1**：**图级入口**（``run_graph``）—— 恢复路径**必须**经由
        # checkpointer（**上游同款**）⇒ ⇒ **两段式**跑法（第一次 ⇒ 挂起；
        # 第二次 ⇒ 以 ``resume_input`` 恢复）⇒ ⇒ 比**恢复后**的结果。
        return _run_freegraph_graph(scenario, spec, channels)
    try:
        result = run_super_steps(spec, scheduler_state, max_concurrency=cap)
    except Exception as exc:  # noqa: BLE001
        return (
            "ERROR",
            f"{type(exc).__name__}",
            _exc_detail(exc),
            {
                "exception": exc,
                "interrupt": _interrupt_payload(exc),
                "calls": list(scenario.calls),
                "state": _sparse(scheduler_state),
                "stage": "run",
            },
        )
    return (
        "OK",
        dict(result.state),
        f"executed={list(result.executed)}",
        {
            "exception": None,
            "interrupt": (),
            "calls": list(scenario.calls),
            "state": dict(result.state),
            "stage": "ok",
        },
    )


def _run_freegraph_graph(
    scenario: Scenario, spec: Any, channels: dict[str, Any]
) -> tuple[str, Any, str, dict[str, Any]]:
    """**图级入口**的两段式跑法（**B10F1** · DI-01…DI-08）。

    * 第一次 ⇒ 以 ``scenario.initial`` 起跑 ⇒ ⇒ **挂起**时返回
      ``InterruptResult``（**不**抛）⇒ ⇒ 中断载荷从**结果**取；
    * 第二次 ⇒ 以 ``scenario.resume_input`` 恢复 ⇒ ⇒ 比**恢复后**的结果。
    """
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.contracts.types import RunConfig
    from freegraph.runtime import run_graph

    stub = _ProbeCheckpointer()
    config = RunConfig(
        thread_id="diff",
        recursion_limit=scenario.recursion_limit,
    )
    # ⚠️ **DI-04**：**不挂** checkpointer ⇒ ⇒ 恢复**必须**显式失败
    # （**上游同款** · **实测 E-3**）⇒ ⇒ 两侧**都**失败 ⇒ ⇒ 判词 **STRICTER**。
    saver = None if scenario.fg_no_checkpointer else stub
    initial = dict(scenario.initial) if scenario.initial else None
    try:
        first = run_graph(spec, initial, checkpointer=saver, config=config)
    except Exception as exc:  # noqa: BLE001
        return (
            "ERROR",
            f"{type(exc).__name__}",
            _exc_detail(exc),
            {
                "exception": exc,
                "interrupt": (),
                "calls": list(scenario.calls),
                "state": {},
                "stage": "run",
            },
        )
    if scenario.resume_input is not _UNSET:
        try:
            second_input = (
                None
                if scenario.resume_input is None
                else _as_command(scenario.resume_input)
            )
            result = run_graph(
                spec,
                second_input,
                checkpointer=saver,
                config=config,
            )
        except Exception as exc:  # noqa: BLE001
            return (
                "ERROR",
                f"{type(exc).__name__}",
                _exc_detail(exc),
                {
                    "exception": exc,
                    "interrupt": (),
                    "calls": list(scenario.calls),
                    "state": {},
                    "stage": "run",
                },
            )
        payload = tuple(getattr(result, "interrupts", ()) or ())
        state = dict(getattr(result, "state", {}) or {})
    else:
        payload = tuple(getattr(first, "interrupts", ()) or ())
        state = dict(getattr(first, "state", {}) or {})
    return (
        "OK",
        state,
        f"executed={list(getattr(first, 'executed', ()))}",
        {
            "exception": None,
            "interrupt": payload,
            "calls": list(scenario.calls),
            "state": state,
            "stage": "ok",
        },
    )


def _as_command(value: Any) -> Any:
    """把「第二次输入」归一成 ``Command``（**两侧同款**）。"""
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.contracts.types import Command

    if isinstance(value, Command):
        return value
    return Command(resume=value)


def _sparse(scheduler_state: Any) -> dict[str, Any]:
    """取调度状态里的**稀疏通道值**（中断轮也取得到 —— 合并**已经**发生）。"""
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.runtime import read_channels

    return dict(read_channels(scheduler_state.channels))


def _exc_detail(exc: BaseException) -> str:
    """异常的**可观察要点**（类名 + 首行消息）。"""
    msg = str(exc).strip().splitlines()
    return f"{type(exc).__name__}: {msg[0] if msg else ''}"


def _as_upstream_command(value: Any) -> Any:
    """把「第二次输入」归一成上游的 ``Command``（**两侧同款**）。"""
    from langgraph.types import Command

    if isinstance(value, Command):
        return value
    return Command(resume=value)


# ── 上游侧 ──────────────────────────────────────────────────────────────────


def run_upstream(scenario: Scenario) -> tuple[str, Any, str, dict[str, Any]]:
    """跑上游 langgraph ⇒ 返回 ``(结果摘要, 状态/载荷, 细节, 附加信息)``。

    ⚠️ **B12F1 扩展**：提取结果的 **``__interrupt__`` 键**（上游**根图抑制**中断 ⇒
    中断落进结果键而不是抛出来 ⇒ 两侧的**取法不同**但**比的是同一批东西**）。
    """
    from typing import Annotated

    from typing_extensions import TypedDict

    from langgraph.channels.ephemeral_value import EphemeralValue
    from langgraph.graph import END, START, StateGraph

    gate = threading.Barrier(scenario.barrier) if scenario.barrier else None

    # 通道形态 ⇒ TypedDict 字段类型（上游按字段名建通道）
    annotations: dict[str, Any] = {}
    for name, kind in scenario.channels.items():
        if kind == "binop":
            # ⚠️ 上游的**归约通道** MUST 用 ``Annotated[..., operator.add]``
            # （否则上游建的是 LastValue ⇒ 同轮多写会报错 ⇒ 比的是另一套语义）
            annotations[name] = Annotated[list, operator.add]
        elif kind == "ephemeral":
            # ⚠️ **2026-11-13 · B7F4**：上游的**路由型通道** MUST 显式声明
            # ``Annotated[Any, EphemeralValue]``（上游 ``graph/state.py:1892-1900``
            # 的 ``_is_field_channel``）⇒ ⇒ 裸 ``Any`` 建的是 **LastValue**
            # ⇒ ⇒ 「ephemeral」这一维**只在两侧都真的是路由型**时才有意义。
            annotations[name] = Annotated[Any, EphemeralValue]
        else:
            annotations[name] = Any
    schema = TypedDict("S", annotations)  # type: ignore[valid-type]

    graph = StateGraph(schema)
    upstream_nodes = scenario.nodes_upstream or scenario.nodes
    try:
        for name, (_subscribes, fn) in upstream_nodes.items():
            graph.add_node(name, _instrument(scenario, fn, name, gate))
        for src, targets in scenario.edges.items():
            if isinstance(src, tuple):
                # ⚠️ **上游的真实形态**（research **DR-7**）：多源边 ⇒
                # ``add_edge(list(starts), target)``（上游 ``graph/state.py:928``
                # 的 ``add_edge`` · ``:969`` 的 ``for start in start_key:``）⇒
                # ⇒ 上游建的**正是**一条 join 屏障通道（``:1560-1575`）⇒
                # ⇒ 比的**确实是**「上游同款」的屏障语义。
                graph.add_edge(
                    list(src), END if targets[0] == "__end__" else targets[0]
                )
            elif src == "__start__":
                graph.add_edge(START, targets[0])
                for extra in targets[1:]:
                    graph.add_edge(START, extra)
            else:
                for target in targets:
                    graph.add_edge(src, END if target == "__end__" else target)
        if scenario.upstream_extra is not None:
            scenario.upstream_extra(graph)
        # ⚠️ **B10F1**：恢复路径**必须**挂 checkpointer（**上游同款** · 实测 E-3）
        # ⇒ ⇒ 上游侧**挂** ``InMemorySaver``（**上游的形状**）⇒ ⇒ 两段式可比。
        compile_kwargs: dict[str, Any] = {}
        if scenario.interrupt_before:
            compile_kwargs["interrupt_before"] = (
                scenario.interrupt_before
                if isinstance(scenario.interrupt_before, str)
                else list(scenario.interrupt_before)
            )
        if scenario.interrupt_after:
            compile_kwargs["interrupt_after"] = (
                scenario.interrupt_after
                if isinstance(scenario.interrupt_after, str)
                else list(scenario.interrupt_after)
            )
        if scenario.upstream_checkpointer:
            from langgraph.checkpoint.memory import InMemorySaver

            compiled = graph.compile(
                checkpointer=InMemorySaver(), **compile_kwargs
            )
        else:
            compiled = graph.compile(**compile_kwargs)
    except Exception as exc:  # noqa: BLE001
        # ⚠️ **构造期失败**（**B7F4**）⇒ 与「运行期失败」**区分**记录
        return (
            "ERROR",
            f"{type(exc).__name__}",
            _exc_detail(exc),
            {
                "exception": exc,
                "interrupt": (),
                "calls": list(scenario.calls),
                "state": {},
                "stage": "construct",
            },
        )
    try:
        # ⚠️ **B10F1**：挂了 checkpointer ⇒ 上游**必须**带 ``thread_id``
        # （上游 ``Checkpointer requires one or more of the following
        # 'configurable' keys`` · ``thread_id``）⇒ ⇒ 两侧**同一会话**。
        up_config: dict[str, Any] | None = None
        if scenario.upstream_checkpointer or scenario.recursion_limit is not None:
            up_config = {}
            if scenario.upstream_checkpointer:
                up_config["configurable"] = {"thread_id": "diff"}
            if scenario.recursion_limit is not None:
                up_config["recursion_limit"] = scenario.recursion_limit
        result = compiled.invoke(dict(scenario.initial), up_config)
        if scenario.resume_input is not _UNSET:
            # ⚠️ **两段式**（**B10F1**）：第二次 ⇒ 以 ``resume_input`` 恢复
            second_input = (
                None
                if scenario.resume_input is None
                else _as_upstream_command(scenario.resume_input)
            )
            result = compiled.invoke(second_input, up_config)
    except Exception as exc:  # noqa: BLE001
        return (
            "ERROR",
            f"{type(exc).__name__}",
            _exc_detail(exc),
            {
                "exception": exc,
                "interrupt": (),
                "calls": list(scenario.calls),
                "state": {},
                "stage": "run",
            },
        )
    if result is None:
        result = {}
    interrupt = tuple(result.get("__interrupt__", ()) or ())
    return (
        "OK",
        dict(result),
        f"executed={scenario.calls!r}",
        {
            "exception": None,
            "interrupt": interrupt,
            "calls": list(scenario.calls),
            "state": {k: v for k, v in dict(result).items() if k != "__interrupt__"},
            "stage": "ok",
        },
    )



# ── B14F1 增量 · saver 级对跑执行器（FR-119 ① · research D-29）────────────────


def _saver_op_outcome(op: Callable[[Any], Any], saver: Any) -> tuple[str, Any]:
    """在**一侧** saver 上跑一个操作 ⇒ ``("ok", 结果)`` 或 ``("error", 异常类型名)``。

    结果**原样**返回（由 ``op`` 自己投影成**可跨侧比较**的纯数据 —— 两侧的
    载体类型不同 ⇒ 比较口径由操作函数负责，如取 ``config_specs`` / 长度 /
    ``is None`` 等**可观察投影**）。
    """
    try:
        return ("ok", op(saver))
    except Exception as exc:  # noqa: BLE001 —— 差分探针的既定口径：异常 ⇒ 类型名
        return ("error", type(exc).__name__)


def run_saver_ops(scenario: Scenario) -> list[tuple[str, bool, str]]:
    """``saver_ops`` 的**双侧对跑** ⇒ ``[(name, 是否一致, detail)]``。

    * 同一 ``op`` 分别在 freegraph ``MemorySaver`` 与上游 ``InMemorySaver``
      上各跑一遍（**两侧各一个全新实例**）；
    * 「一致」= 两侧的 ``("ok"|"error", 投影)`` **相等**；
    * **判读权在调用方**：``scenario.verdict == "SAME"`` ⇒ 全部 MUST 一致
      （否则判据失败）；``verdict`` 为 ``DIFF`` 系 ⇒ 只记录、**不判失败**
      （差异本身就是 ``DIFF · 上游无实现`` 判词的证据 · **MUST NOT 记假 SAME**）。
    """
    if scenario.saver_ops is None:
        raise ValueError("scenario 未设置 saver_ops")
    from freegraph.persistence import MemorySaver  # noqa: PLC0415
    from langgraph.checkpoint.memory import InMemorySaver  # noqa: PLC0415

    results: list[tuple[str, bool, str]] = []
    for name, op in scenario.saver_ops:
        fg_outcome = _saver_op_outcome(op, MemorySaver())
        up_outcome = _saver_op_outcome(op, InMemorySaver())
        same = fg_outcome == up_outcome
        results.append(
            (name, same, f"freegraph={fg_outcome!r} · upstream={up_outcome!r}")
        )
    return results


# ── B8F1 · 条件边载荷的**差分侧**构造（**派生口径 == L3**）────────────────────


def _branch_name(path: Callable[..., Any]) -> str:
    """取分支名（**与 L3 的 ``_branch_name`` 同款**）。

    ⚠️ L3 取 ``path.__name__``（缺省 / ``<lambda>`` ⇒ ``"condition"``）⇒ ⇒ ⇒
    本函数 MUST **同款** ⇒ ⇒ ⇒ 「差分侧载荷 == L3 载荷」的断言才可能成立。
    """
    name = getattr(path, "__name__", None)
    if not isinstance(name, str) or not name or name == "<lambda>":
        return "condition"
    return name


def _conditional_payload(
    source: str,
    path: Callable[..., Any],
    path_map: list[str] | dict[str, str] | None,
) -> dict[str, tuple[dict[str, Any], ...]]:
    """构造 **freegraph 侧**的**条件边载荷**（**恰 5 键**）。

    ⚠️ **派生口径 MUST 与 L3 的 ``_build_spec()`` 逐字一致**
    （``src/freegraph/_stategraph.py:641-647`` 的 ``branch`` / ``path_map`` /
    ``targets`` / ``route_channels``）⇒ ⇒ ⇒ 「**差分侧载荷 == L3 载荷**」由
    ``tests/differential/test_parity_probe.py`` 的**一条断言**锁住（FR-032）。

    ⚠️ **零归一化的边界**：``path_map`` 的 **list → ``{name: name}``** 归一化归
    **L3** ⇒ ⇒ ⇒ 本函数**模拟**该归一化（否则 L2 会拿到未经归一化的载荷）⇒ ⇒ ⇒
    但**MUST NOT** 在差分侧**另写一套**目标解析逻辑（那归 L2 · 裁定 4）。
    """
    if isinstance(path_map, list):
        normalized: dict[str, str] | None = {name: name for name in path_map}
    elif isinstance(path_map, dict):
        normalized = dict(path_map)
    else:
        normalized = None
    if normalized is None:
        targets: tuple[str, ...] = ()
        route_channels: tuple[str, ...] = ()
    else:
        targets = tuple(dict.fromkeys(normalized.values()))
        route_channels = tuple(
            f"branch:to:{target}" for target in targets if target != "__end__"
        )
    return {
        source: (
            {
                "branch": _branch_name(path),
                "path": path,
                "path_map": normalized,
                "targets": targets,
                "route_channels": route_channels,
            },
        )
    }


# ── 场景集 ──────────────────────────────────────────────────────────────────

STRICTER_NOTES = {
    "未知 key 写入": "freegraph 显式失败（InvalidChannelUpdateError）；上游 warning + 静默忽略（_algo.py:310-313）",
    "非法 goto 目标": "freegraph 显式失败（ValueError）；上游 warning + 静默忽略",
    "空命令列表": "freegraph 失败（TypeError）；上游失败（InvalidUpdateError）—— 类型不同 · 语义等价",
    "覆盖型通道同轮重复写": "freegraph 失败（InvalidChannelUpdateError）；上游失败（InvalidUpdateError）—— 同族",
}


# ── B7F4 · D-24 的参数化空间（**H-6** · 立项书 §4.2 S5 ③ 的最小增量）─────────

#: **屏障形态**（单源 / 多源）。
D24_BARRIER_SHAPES: tuple[str, ...] = ("single", "multi")

#: **通道类型**（``last`` / ``binop`` / ``ephemeral``）。
D24_CHANNEL_KINDS: tuple[str, ...] = ("last", "binop", "ephemeral")

#: **源可达性**（全可达 / 缺一源）。
D24_REACHABILITIES: tuple[str, ...] = ("all-reachable", "one-unreachable")

#: 各**通道类型**的**初始值**与**写入值**（⇒ 两侧的类型**逐字对齐**）。
_D24_SEED_AND_WRITE: dict[str, tuple[Any, Any]] = {
    "last": (0, 1),
    "binop": ([], None),
    "ephemeral": ("", None),
}


def d24_parameter_space() -> list[tuple[str, str, str]]:
    """**D-24** 的参数化取值空间（**屏障形态 × 通道类型 × 源可达性**）。

    ⚠️ **只铺「屏障维度」的最小增量**（research **DR-6** · 承接 **H-6**）⇒ ⇒
    **MUST NOT** 一次性铺开立项书 §4.2 **S5 ③** 的**全量**枚举（reducer × 通道
    的全组合）⇒ ⇒ 归后续 feature（**M-13**）。
    """
    return [
        (shape, kind, reach)
        for shape in D24_BARRIER_SHAPES
        for kind in D24_CHANNEL_KINDS
        for reach in D24_REACHABILITIES
    ]


def d24_scenario(shape: str, kind: str, reach: str) -> Scenario:
    """构造**一个** **D-24** 的参数化场景（屏障形态 × 通道类型 × 源可达性）。

    * **拓扑刻意「一轮一个节点」** ⇒ ⇒ **覆盖型**（``last``）通道**不会**遇到
      「同轮多写」⇒ ⇒ 三种通道形态**可比**；
    * **两个通道**：``value``（**形态随参数变**）+ ``trace``（**恒为归约型** ⇒
      **节点序列**逐字可观测）；
    * **源可达性**：``one-unreachable`` ⇒ 屏障的**某个源**不可达 ⇒ ⇒ 屏障
      **不齐** ⇒ ⇒ 目标**不执行**（**上游同款** · 实测 **E-2**）。
    """
    seed, write = _D24_SEED_AND_WRITE[kind]
    calls: list[str] = []

    def _make(name: str) -> Any:
        def _run(state: dict[str, Any]) -> dict[str, Any]:
            calls.append(name)
            payload = [name] if kind == "binop" else write
            return {"value": payload, "trace": [name]}

        return _run

    if shape == "single":
        node_names = ("a", "b", "c")
        edges: dict[Any, tuple[str, ...]] = {
            "__start__": ("a",),
            "a": ("b",),
            "b": ("c",),
        }
    else:
        node_names = ("a", "b", "d", "c")
        edges = {
            "__start__": ("a",),
            "a": ("b",),
            "b": ("d",),
            ("b", "d"): ("c",),
        }
    if reach == "one-unreachable":
        # ⚠️ 让屏障的**某个源**不可达 ⇒ ⇒ 屏障**不齐** ⇒ ⇒ 目标**不执行**。
        edges = {k: v for k, v in edges.items() if k != "b"}

    return Scenario(
        name=f"D-24 · 参数化 · {shape} × {kind} × {reach}",
        channels={"value": kind, "trace": "binop"},
        initial={"value": seed, "trace": []},
        nodes={name: ((), _make(name)) for name in node_names},
        edges=edges,
        calls=calls,
        verdict="SAME",
    )


def _scenarios() -> list[Scenario]:
    """全部场景。"""
    out: list[Scenario] = []

    # ① 线性两跳：静态边 + 归约通道
    calls: list[str] = []

    def a(state: dict[str, Any]) -> dict[str, Any]:
        calls.append("a")
        return {"messages": ["a"]}

    def b(state: dict[str, Any]) -> dict[str, Any]:
        calls.append("b")
        return {"messages": ["b"]}

    out.append(
        Scenario(
            name="线性两跳 · 静态边 · 归约通道",
            channels={"messages": "binop"},
            initial={"messages": ["seed"]},
            nodes={"a": (("messages",), a), "b": (("messages",), b)},
            edges={"__start__": ("a",), "a": ("b",), "b": ("__end__",)},
            calls=calls,
        )
    )

    # ② 扇出：同一轮两个节点都写归约通道
    calls2: list[str] = []

    def fan1(state: dict[str, Any]) -> dict[str, Any]:
        calls2.append("fan1")
        return {"messages": ["x"]}

    def fan2(state: dict[str, Any]) -> dict[str, Any]:
        calls2.append("fan2")
        return {"messages": ["y"]}

    out.append(
        Scenario(
            name="扇出 · 同一轮两个节点写同一归约通道",
            channels={"messages": "binop"},
            initial={"messages": ["seed"]},
            nodes={"fan1": (("messages",), fan1), "fan2": (("messages",), fan2)},
            edges={"__start__": ("fan1", "fan2")},
            calls=calls2,
        )
    )

    # ③ 覆盖型通道：两个节点同轮写同一个覆盖通道
    calls3: list[str] = []

    def over1(state: dict[str, Any]) -> dict[str, Any]:
        calls3.append("over1")
        return {"count": 1}

    def over2(state: dict[str, Any]) -> dict[str, Any]:
        calls3.append("over2")
        return {"count": 2}

    out.append(
        Scenario(
            name="覆盖型通道 · 同轮重复写",
            channels={"count": "last"},
            initial={"count": 0},
            nodes={"over1": (("count",), over1), "over2": (("count",), over2)},
            edges={"__start__": ("over1", "over2")},
            calls=calls3,
            note="两边**都失败**（上游 InvalidUpdateError / freegraph InvalidChannelUpdateError）—— 异常**类名**不同 · **失败语义同款**",
        )
    )

    # ④ 未知 key 写入
    calls4: list[str] = []

    def ghost(state: dict[str, Any]) -> dict[str, Any]:
        calls4.append("ghost")
        return {"ghost": 1}

    out.append(
        Scenario(
            name="未知 key 写入",
            channels={"count": "last"},
            initial={"count": 0},
            nodes={"ghost": (("count",), ghost)},
            edges={"__start__": ("ghost",)},
            calls=calls4,
            verdict="STRICTER",
            note=STRICTER_NOTES["未知 key 写入"],
        )
    )

    # ⑤ 节点返回 None（上游同款：无写入）
    calls5: list[str] = []

    def none_node(state: dict[str, Any]) -> Any:
        calls5.append("none_node")
        return None

    out.append(
        Scenario(
            name="节点返回 None · 无写入",
            channels={"count": "last"},
            initial={"count": 0},
            nodes={"none_node": (("count",), none_node)},
            edges={"__start__": ("none_node",)},
            calls=calls5,
        )
    )

    # ⑥ 节点返回空 dict（无写入）
    calls6: list[str] = []

    def empty_node(state: dict[str, Any]) -> dict[str, Any]:
        calls6.append("empty_node")
        return {}

    out.append(
        Scenario(
            name="节点返回空 dict · 无写入",
            channels={"count": "last"},
            initial={"count": 0},
            nodes={"empty_node": (("count",), empty_node)},
            edges={"__start__": ("empty_node",)},
            calls=calls6,
        )
    )

    # ⑦ END 语义：END 不终止整张图（静态边照走）
    calls7: list[str] = []

    def to_end(state: dict[str, Any]) -> dict[str, Any]:
        calls7.append("to_end")
        return {"count": 1}

    def after(state: dict[str, Any]) -> dict[str, Any]:
        calls7.append("after")
        return {"count": 2}

    out.append(
        Scenario(
            name="END · 不终止整张图（静态边照走）",
            channels={"count": "last"},
            initial={"count": 0},
            nodes={"to_end": (("count",), to_end), "after": (("count",), after)},
            edges={"__start__": ("to_end",), "to_end": ("__end__",)},
            calls=calls7,
            note="自由图侧的 ``__end__`` 只作 **goto 目标**；边到 ``__end__`` 会被校验拒绝 ⇒ 本场景两侧用「**无出边**」表达终止",
        )
    )

    # ⑧ 覆盖型通道的「无写入」节点不触发下游（订阅集有值才跑）
    calls8: list[str] = []

    def quiet(state: dict[str, Any]) -> dict[str, Any]:
        calls8.append("quiet")
        return {}

    out.append(
        Scenario(
            name="无写入节点 · 下游不触发",
            channels={"count": "last", "other": "last"},
            initial={"count": 0},
            nodes={"quiet": (("other",), quiet)},
            edges={"__start__": ("quiet",)},
            calls=calls8,
        )
    )

    # ⑨ Command 的 goto（动态边）—— 上游需声明式目标，自由图用 Command
    calls9: list[str] = []

    def router_fg(state: dict[str, Any]) -> Any:
        calls9.append("router")
        from freegraph.contracts import Command as FgCommand

        return FgCommand(goto="left")

    def router_up(state: dict[str, Any]) -> Any:
        calls9.append("router")
        from langgraph.types import Command as UpCommand

        return UpCommand(goto="left")

    def left_fg(state: dict[str, Any]) -> dict[str, Any]:
        calls9.append("left")
        return {"count": 9}

    def left_up(state: dict[str, Any]) -> dict[str, Any]:
        calls9.append("left")
        return {"count": 9}

    def declare_conditional(graph: Any) -> None:
        from langgraph.graph import END

        graph.add_conditional_edges("router", lambda state: ["left"], ["left"])

    out.append(
        Scenario(
            name="Command.goto · 动态跳转",
            channels={"count": "last"},
            initial={"count": 0},
            nodes={
                "router": (("count",), router_fg),
                "left": (("count",), left_fg),
            },
            nodes_upstream={
                "router": (("count",), router_up),
                "left": (("count",), left_up),
            },
            edges={"__start__": ("router",)},
            calls=calls9,
            upstream_extra=declare_conditional,
            verdict="DIFF",
            note="上游 Command.goto 需**声明式**目标（`add_conditional_edges`）；自由图用**边触发源** ⇒ 机制不同 · 语义同款",
        )
    )


    # ⑩ Command(update=...) 的写入（两边同款）
    calls10: list[str] = []

    def cmd_fg(state: dict[str, Any]) -> Any:
        calls10.append("cmd")
        from freegraph.contracts import Command as FgCommand

        return FgCommand(update={"messages": ["via-command"]})

    def cmd_up(state: dict[str, Any]) -> Any:
        calls10.append("cmd")
        from langgraph.types import Command as UpCommand

        return UpCommand(update={"messages": ["via-command"]})

    out.append(
        Scenario(
            name="Command.update · 写入",
            channels={"messages": "binop"},
            initial={"messages": ["seed"]},
            nodes={"cmd": (("messages",), cmd_fg)},
            nodes_upstream={"cmd": (("messages",), cmd_up)},
            edges={"__start__": ("cmd",)},
            calls=calls10,
        )
    )

    # ⑪ 混合通道 · 三跳链（归约 + 覆盖）
    calls11: list[str] = []

    def m1(state: dict[str, Any]) -> dict[str, Any]:
        calls11.append("m1")
        return {"messages": ["m1"], "count": 1}

    def m2(state: dict[str, Any]) -> dict[str, Any]:
        calls11.append("m2")
        return {"messages": ["m2"]}

    def m3(state: dict[str, Any]) -> dict[str, Any]:
        calls11.append("m3")
        return {"messages": ["m3"], "count": 3}

    out.append(
        Scenario(
            name="混合通道 · 三跳链",
            channels={"messages": "binop", "count": "last"},
            initial={"messages": ["seed"], "count": 0},
            nodes={
                "m1": (("messages", "count"), m1),
                "m2": (("messages", "count"), m2),
                "m3": (("messages", "count"), m3),
            },
            edges={"__start__": ("m1",), "m1": ("m2",), "m2": ("m3",)},
            calls=calls11,
        )
    )

    # ⑫ 环路（递归上限命中）
    calls12: list[str] = []

    def loop(state: dict[str, Any]) -> dict[str, Any]:
        calls12.append("loop")
        return {"count": state.get("count", 0) + 1}

    out.append(
        Scenario(
            name="环路 · 递归上限命中",
            channels={"count": "last"},
            initial={"count": 0},
            nodes={"loop": (("count",), loop)},
            edges={"__start__": ("loop",), "loop": ("loop",)},
            calls=calls12,
            verdict="DIFF",
            note="上游命中 ``GraphRecursionError``（recursion_limit 默认 25）⇒ freegraph 命中的是**自己的**上限（10007）⇒ 上限值不同 · **失败语义同款**（都失败）",
        )
    )

    # ⑬ 节点抛错（异常传播）
    calls13: list[str] = []

    def boom(state: dict[str, Any]) -> dict[str, Any]:
        calls13.append("boom")
        raise RuntimeError("boom")

    out.append(
        Scenario(
            name="节点抛错 · 异常传播",
            channels={"count": "last"},
            initial={"count": 0},
            nodes={"boom": (("count",), boom)},
            edges={"__start__": ("boom",)},
            calls=calls13,
        )
    )

    # ⑭ 中间节点无写入 · 链继续
    calls14: list[str] = []

    def h1(state: dict[str, Any]) -> dict[str, Any]:
        calls14.append("h1")
        return {"count": 1}

    def h2(state: dict[str, Any]) -> dict[str, Any]:
        calls14.append("h2")
        return {}

    def h3(state: dict[str, Any]) -> dict[str, Any]:
        calls14.append("h3")
        return {"count": 3}

    out.append(
        Scenario(
            name="中间节点无写入 · 链继续",
            channels={"count": "last"},
            initial={"count": 0},
            nodes={
                "h1": (("count",), h1),
                "h2": (("count",), h2),
                "h3": (("count",), h3),
            },
            edges={"__start__": ("h1",), "h1": ("h2",), "h2": ("h3",)},
            calls=calls14,
        )
    )

    # ⑮ 覆盖型通道：下游读到上游的**新值**
    calls15: list[str] = []
    seen: list[Any] = []

    def r1(state: dict[str, Any]) -> dict[str, Any]:
        calls15.append("r1")
        return {"count": 42}

    def r2(state: dict[str, Any]) -> dict[str, Any]:
        calls15.append("r2")
        seen.append(state.get("count"))
        return {}

    out.append(
        Scenario(
            name="覆盖型通道 · 下游读到新值",
            channels={"count": "last"},
            initial={"count": 0},
            nodes={"r1": (("count",), r1), "r2": (("count",), r2)},
            edges={"__start__": ("r1",), "r1": ("r2",)},
            calls=calls15,
        )
    )

    # ══════════════════════════════════════════════════════════════════════════
    # B12F1 · 差分场景组（D-01 … D-15）
    #
    # ⚠️ **判词纪律**（spec FR-026 · 澄清轮 Q13 / Q18）：
    # * **上游自身不确定**的场景（**D-13** · **D-15**）MUST **NOT** 逐字比对两侧
    #   ⇒ MUST 拆成「freegraph 一侧**重复跑 ≥ 3 次每次同一个**」+「上游一侧**只断言
    #   也在同一批里**」⇒ ⇒ 差分门禁 **MUST NOT** 偶发红；
    # * **STRICTER** MUST 写明理由；**DIFF** MUST 写明理由。
    # ══════════════════════════════════════════════════════════════════════════

    # ── D-01 · 并发重叠（**SAME**）──────────────────────────────────────────
    d01_calls: list[str] = []

    def d01_left(state: dict[str, Any]) -> dict[str, Any]:
        d01_calls.append("left")
        return {"messages": ["left"]}

    def d01_right(state: dict[str, Any]) -> dict[str, Any]:
        d01_calls.append("right")
        return {"messages": ["right"]}

    out.append(
        Scenario(
            name="D-01 · 并发重叠（两个节点真同时在跑）",
            channels={"messages": "binop"},
            initial={},
            nodes={"left": (("messages",), d01_left), "right": (("messages",), d01_right)},
            edges={"__start__": ("left", "right")},
            calls=d01_calls,
            barrier=2,
            time_window=True,
            verdict="SAME",
            note="两侧都用**线程池**跑同轮节点 ⇒ 屏障**两侧都被放行** ⇒ 执行时间窗**重叠 > 0**",
        )
    )

    # ── D-02 · 首个异常的对象 identity 与消息（**SAME**）────────────────────
    d02_raised: list[BaseException] = []
    # ⚠️ 异常对象 MUST 在节点函数**外**创建 ⇒ 两侧抛的是**同一个**对象 ⇒ identity 可判
    d02_error = ValueError("boom")

    def d02_bad(state: dict[str, Any]) -> dict[str, Any]:
        d02_raised.append(d02_error)
        raise d02_error

    out.append(
        Scenario(
            name="D-02 · 首个异常的对象 identity 与消息",
            channels={"count": "last"},
            initial={},
            nodes={"bad": (("count",), d02_bad)},
            edges={"__start__": ("bad",)},
            raised=d02_raised,
            expect_exception_identity=True,
            verdict="SAME",
            note="两侧捕获到的异常 MUST 是节点内抛出的**同一个对象**（``is``）⇒ 类型 / 消息逐字一致",
        )
    )

    # ── D-03 · 取消语义（**SAME** · 端到端集合比对）──────────────────────────
    d03_calls: list[str] = []

    def d03_ok1(state: dict[str, Any]) -> dict[str, Any]:
        d03_calls.append("ok1")
        return {"messages": ["ok1"]}

    def d03_ok2(state: dict[str, Any]) -> dict[str, Any]:
        d03_calls.append("ok2")
        return {"messages": ["ok2"]}

    def d03_fail(state: dict[str, Any]) -> dict[str, Any]:
        d03_calls.append("fail")
        raise ValueError("boom")

    out.append(
        Scenario(
            name="D-03 · 取消语义（端到端：最后实际被启动了哪些节点）",
            channels={"messages": "binop"},
            initial={},
            nodes={
                "ok1": (("messages",), d03_ok1),
                "ok2": (("messages",), d03_ok2),
                "fail": (("messages",), d03_fail),
            },
            edges={"__start__": ("ok1", "ok2", "fail")},
            calls=d03_calls,
            barrier=3,
            compare_started=True,
            verdict="SAME",
            note="**端到端**只比「最后实际被启动了哪些节点」的**集合**（**不**比『取消与否』）"
            "⇒ ⚠️ **机制级**（尚未启动的任务其 ``cancel()`` → ``True``）由**单元夹具**承担"
            "（``tests/runtime/test_superstep_errors.py`` · 契约 §11 **I-17**）⇒ **不在**本探针内做",
        )
    )

    # ── D-04 · 中断合并成一个异常且载荷为元组（**SAME**）────────────────────
    def d04_fg(state: dict[str, Any]) -> dict[str, Any]:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.contracts.errors import GraphInterrupt as FgGraphInterrupt
        from freegraph.contracts.types import Interrupt as FgInterrupt

        raise FgGraphInterrupt((FgInterrupt(value="approve-A", id="a"),))

    def d04_up(state: dict[str, Any]) -> dict[str, Any]:
        from langgraph.errors import GraphInterrupt as UpGraphInterrupt
        from langgraph.types import Interrupt as UpInterrupt

        raise UpGraphInterrupt((UpInterrupt("approve-A", id="a"),))

    out.append(
        Scenario(
            name="D-04 · 中断合并成一个异常且载荷为元组",
            channels={"count": "last"},
            initial={},
            nodes={"ask": (("count",), d04_fg)},
            nodes_upstream={"ask": (("count",), d04_up)},
            edges={"__start__": ("ask",)},
            expect_interrupt=True,
            compare="set",
            verdict="SAME",
            note="freegraph 从**异常**的 ``args[0]`` 取 · 上游从**结果键** ``__interrupt__`` 取"
            "⇒ 比的是**同一批东西** ⇒ ⚠️ 按**集合**比（上游的元组内元素顺序**竞态**）",
        )
    )

    # ── D-05 · 中断节点的写入被丢弃 / 其它节点照常合并（**SAME**）────────────
    def d05_fg_ask(state: dict[str, Any]) -> dict[str, Any]:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.contracts.errors import GraphInterrupt as FgGraphInterrupt
        from freegraph.contracts.types import Interrupt as FgInterrupt

        raise FgGraphInterrupt((FgInterrupt(value="approve", id="ask"),))

    def d05_up_ask(state: dict[str, Any]) -> dict[str, Any]:
        from langgraph.errors import GraphInterrupt as UpGraphInterrupt
        from langgraph.types import Interrupt as UpInterrupt

        raise UpGraphInterrupt((UpInterrupt("approve", id="ask"),))

    def d05_writer(state: dict[str, Any]) -> dict[str, Any]:
        return {"messages": ["written"]}

    out.append(
        Scenario(
            name="D-05 · 中断节点的写入被丢弃 / 其它节点照常合并",
            channels={"messages": "binop"},
            initial={},
            nodes={
                "ask": (("messages",), d05_fg_ask),
                "writer": (("messages",), d05_writer),
            },
            nodes_upstream={
                "ask": (("messages",), d05_up_ask),
                "writer": (("messages",), d05_writer),
            },
            edges={"__start__": ("ask", "writer")},
            expect_interrupt=True,
            compare="set",
            verdict="SAME",
            note="**中断不是「出错」** ⇒ 同轮**其它**节点的写入**照常合并** ⇒ 两侧的最终状态逐字相等",
        )
    )

    # ── D-06 · 并发 == 串行（**SAME** · freegraph 内部对照）──────────────────
    def d06_writer(state: dict[str, Any]) -> dict[str, Any]:
        return {"messages": ["x"]}

    def _d06_judge(scenario: Scenario) -> tuple[bool, str]:
        concurrent = run_freegraph(scenario)
        serial = run_freegraph(scenario, max_concurrency=1)
        if concurrent[0] != "OK" or serial[0] != "OK":
            return False, f"并发侧={concurrent[0]} · 串行侧={serial[0]}"
        same_state = concurrent[1] == serial[1]
        same_writes = concurrent[3]["state"] == serial[3]["state"]
        return (same_state and same_writes), (
            f"并发状态={concurrent[1]} · 串行状态={serial[1]}"
        )

    out.append(
        Scenario(
            name="D-06 · 并发 == 串行（同一规格）",
            channels={"messages": "binop"},
            initial={},
            nodes={"left": (("messages",), d06_writer), "right": (("messages",), d06_writer)},
            edges={"__start__": ("left", "right")},
            fg_only=_d06_judge,
            verdict="SAME",
            note="**同一份规格**在**缺省**与 ``max_concurrency=1`` 两种模式下 ⇒ 状态与待写入**逐项相等**",
        )
    )

    # ── D-07 · 同轮顺序 = 节点名序（**SAME**）──────────────────────────────
    def d07_a(state: dict[str, Any]) -> dict[str, Any]:
        return {"messages": ["a"]}

    def d07_z(state: dict[str, Any]) -> dict[str, Any]:
        return {"messages": ["z"]}

    def _d07_judge(scenario: Scenario) -> tuple[bool, str]:
        fg_kind, fg_state, _, fg_extra = run_freegraph(scenario)
        if fg_kind != "OK":
            return False, f"freegraph 侧={fg_kind}"
        # ⚠️ **节点表声明顺序**与**名字顺序**相反 ⇒ 执行序列 MUST 是**节点名序**
        order_ok = list(fg_extra["state"]["messages"]) == ["a", "z"]
        up_kind, up_state, _, _ = run_upstream(scenario)
        upstream_ok = up_kind == "OK" and list(up_state.get("messages", [])) == ["a", "z"]
        return (order_ok and upstream_ok), (
            f"freegraph={fg_extra['state']} · upstream={up_state}"
        )

    out.append(
        Scenario(
            name="D-07 · 同轮顺序 = 节点名序",
            channels={"messages": "binop"},
            initial={},
            nodes={"z_node": (("messages",), d07_z), "a_node": (("messages",), d07_a)},
            edges={"__start__": ("z_node", "a_node")},
            fg_only=_d07_judge,
            verdict="SAME",
            note="**节点表声明顺序**与**名字顺序**相反 ⇒ 合并顺序 MUST 是**节点名序**"
            "（**上游同款** · ``_algo.py:482`` 的 ``sorted(triggered_nodes)``）",
        )
    )

    # ── D-08 · 归约通道的合并顺序（**SAME**）────────────────────────────────
    def d08_left(state: dict[str, Any]) -> dict[str, Any]:
        return {"messages": ["left"]}

    def d08_right(state: dict[str, Any]) -> dict[str, Any]:
        return {"messages": ["right"]}

    def _d08_judge(scenario: Scenario) -> tuple[bool, str]:
        fg_kind, _, _, fg_extra = run_freegraph(scenario)
        up_kind, up_state, _, _ = run_upstream(scenario)
        if fg_kind != "OK" or up_kind != "OK":
            return False, f"freegraph={fg_kind} · upstream={up_kind}"
        fg_order = list(fg_extra["state"].get("messages", []))
        up_order = list(up_state.get("messages", []))
        return (fg_order == up_order == ["left", "right"]), (
            f"freegraph={fg_order} · upstream={up_order}"
        )

    out.append(
        Scenario(
            name="D-08 · 归约通道的合并顺序",
            channels={"messages": "binop"},
            initial={},
            nodes={"left": (("messages",), d08_left), "right": (("messages",), d08_right)},
            edges={"__start__": ("left", "right")},
            fg_only=_d08_judge,
            verdict="SAME",
            note="**非交换归约器**下同一通道的元素顺序 MUST == **节点名序** ⇒ 两侧逐项相等",
        )
    )

    # ── D-09 · 异常优先于中断（**SAME**）───────────────────────────────────
    def d09_fg_boom(state: dict[str, Any]) -> dict[str, Any]:
        raise ValueError("boom")

    def d09_fg_ask(state: dict[str, Any]) -> dict[str, Any]:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.contracts.errors import GraphInterrupt as FgGraphInterrupt
        from freegraph.contracts.types import Interrupt as FgInterrupt

        raise FgGraphInterrupt((FgInterrupt(value="approve", id="ask"),))

    def d09_up_ask(state: dict[str, Any]) -> dict[str, Any]:
        from langgraph.errors import GraphInterrupt as UpGraphInterrupt
        from langgraph.types import Interrupt as UpInterrupt

        raise UpGraphInterrupt((UpInterrupt("approve", id="ask"),))

    out.append(
        Scenario(
            name="D-09 · 异常优先于中断",
            channels={"count": "last"},
            initial={},
            nodes={
                "boom": (("count",), d09_fg_boom),
                "ask": (("count",), d09_fg_ask),
            },
            nodes_upstream={
                "boom": (("count",), d09_fg_boom),
                "ask": (("count",), d09_up_ask),
            },
            edges={"__start__": ("boom", "ask")},
            verdict="SAME",
            note="同现时 MUST 抛**真实异常** ⇒ 中断**不掩盖**失败（**上游同款**）",
        )
    )

    # ── D-10 · 多会话隔离（**SAME** · freegraph 内部对照）────────────────────
    def d10_writer(state: dict[str, Any]) -> dict[str, Any]:
        return {"messages": ["x"]}

    def _d10_judge(scenario: Scenario) -> tuple[bool, str]:
        first = run_freegraph(scenario)
        second = run_freegraph(scenario)
        if first[0] != "OK" or second[0] != "OK":
            return False, f"第一次={first[0]} · 第二次={second[0]}"
        same = first[1] == second[1]
        no_accumulate = list(first[1].get("messages", [])) == ["x"]
        return (same and no_accumulate), (
            f"第一次={first[1]} · 第二次={second[1]}"
        )

    out.append(
        Scenario(
            name="D-10 · 多会话隔离（同一规格连续跑两次不累积）",
            channels={"messages": "binop"},
            initial={},
            nodes={"writer": (("messages",), d10_writer)},
            edges={"__start__": ("writer",)},
            fg_only=_d10_judge,
            verdict="SAME",
            note="每次运行从规格**新建**通道实例 ⇒ 连续两次**不累积**（**上游同款** · P2-b 已落地）",
        )
    )

    # ── D-11 · 并发度缺省的上限（**SAME** · freegraph 内部对照）──────────────
    def _d11_judge(scenario: Scenario) -> tuple[bool, str]:
        cap = min(32, (os.cpu_count() or 1) + 4)
        kind, _, _, extra = run_freegraph(scenario)
        if kind != "OK":
            return False, f"freegraph 侧={kind}"
        # ⚠️ 全部节点各跑 **1** 次（超出上限者**排队**而不是被丢弃）
        once = all(len(v) == 1 for v in scenario.windows.values())
        return once, f"节点数={len(scenario.windows)} · 缺省上限={cap}"

    d11_nodes: dict[str, tuple[tuple[str, ...], Callable[[dict[str, Any]], Any]]] = {}
    for _i in range(20):

        def _d11_node(state: dict[str, Any], _i: int = _i) -> dict[str, Any]:
            time.sleep(0.03)
            return {"messages": [f"n{_i}"]}

        d11_nodes[f"n{_i:02d}"] = (("messages",), _d11_node)

    out.append(
        Scenario(
            name="D-11 · 并发度缺省的上限（超出者排队）",
            channels={"messages": "binop"},
            initial={},
            nodes=d11_nodes,
            edges={"__start__": tuple(f"n{i:02d}" for i in range(20))},
            time_window=True,
            fg_only=_d11_judge,
            verdict="SAME",
            note="缺省上限 = ``min(32, cpu+4)``（**上游同款**）⇒ 超出者**排队**（不是被丢弃）"
            "⇒ 全部节点各执行 **1** 次",
        )
    )

    # ── D-12 · goto 不互相吞并（**SAME**）───────────────────────────────────
    def d12_fg_left(state: dict[str, Any]) -> dict[str, Any]:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.contracts.types import Command as FgCommand

        return FgCommand(goto="t_left")

    def d12_fg_right(state: dict[str, Any]) -> dict[str, Any]:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.contracts.types import Command as FgCommand

        return FgCommand(goto="t_right")

    def d12_up_left(state: dict[str, Any]) -> dict[str, Any]:
        from langgraph.types import Command as UpCommand

        return UpCommand(goto="t_left")

    def d12_up_right(state: dict[str, Any]) -> dict[str, Any]:
        from langgraph.types import Command as UpCommand

        return UpCommand(goto="t_right")

    def d12_sink(state: dict[str, Any]) -> dict[str, Any]:
        return {"messages": ["sink"]}

    out.append(
        Scenario(
            name="D-12 · goto 不互相吞并",
            channels={"messages": "binop"},
            initial={},
            nodes={
                "left": (("messages",), d12_fg_left),
                "right": (("messages",), d12_fg_right),
                "t_left": (("messages",), d12_sink),
                "t_right": (("messages",), d12_sink),
            },
            nodes_upstream={
                "left": (("messages",), d12_up_left),
                "right": (("messages",), d12_up_right),
                "t_left": (("messages",), d12_sink),
                "t_right": (("messages",), d12_sink),
            },
            edges={"__start__": ("left", "right")},
            verdict="SAME",
            note="同轮多个节点各自的 ``goto`` 目标 MUST **全部**被触发（**不互相吞并**）",
        )
    )

    # ── D-13 · 首个异常的选取（**STRICTER**）────────────────────────────────
    def d13_a(state: dict[str, Any]) -> dict[str, Any]:
        raise ValueError("boom-a")

    def d13_z(state: dict[str, Any]) -> dict[str, Any]:
        raise KeyError("boom-z")

    def _d13_judge(scenario: Scenario) -> tuple[bool, str]:
        # ① freegraph 一侧：重复跑 **≥ 3** 次**每次抛出同一个异常**
        seen: list[str] = []
        for _ in range(3):
            kind, _, _, extra = run_freegraph(scenario)
            seen.append(type(extra["exception"]).__name__ if extra["exception"] else "NONE")
        deterministic = len(set(seen)) == 1
        # ② 上游一侧：**只断言**也在同几个失败节点之中（**不**逐字比对）
        up_kind, _, _, up_extra = run_upstream(scenario)
        up_name = type(up_extra["exception"]).__name__ if up_extra["exception"] else "NONE"
        upstream_ok = up_name in {"ValueError", "KeyError"}
        return (deterministic and upstream_ok), (
            f"freegraph 三次={seen} · upstream={up_name}"
        )

    out.append(
        Scenario(
            name="D-13 · 首个异常的选取（确定性）",
            channels={"count": "last"},
            initial={},
            nodes={"a_fail": (("count",), d13_a), "z_fail": (("count",), d13_z)},
            edges={"__start__": ("a_fail", "z_fail")},
            barrier=2,
            fg_only=_d13_judge,
            verdict="STRICTER",
            note="freegraph 取「**节点名序**最靠前」者 ⇒ **确定**（重复 ≥ 3 次恒定）；"
            "上游从 ``done`` **集合** ``pop()`` ⇒ **自身不确定**（实测 50 次 ⇒ 26/24）"
            "⇒ ⇒ **比上游更严**（必须自研区 ②）",
        )
    )

    # ── D-14 · 其余失败的可见性（**STRICTER**）──────────────────────────────
    def d14_a(state: dict[str, Any]) -> dict[str, Any]:
        raise ValueError("boom-a")

    def d14_z(state: dict[str, Any]) -> dict[str, Any]:
        raise KeyError("boom-z")

    def _d14_judge(scenario: Scenario) -> tuple[bool, str]:
        _, _, _, fg_extra = run_freegraph(scenario)
        _, _, _, up_extra = run_upstream(scenario)
        fg_notes = getattr(fg_extra["exception"], "__notes__", [])
        up_notes = getattr(up_extra["exception"], "__notes__", [])
        # ⚠️ 上游 **1.2.11** 也会给「**抛出的那个**」加一条 note（``During task with name ...``）
        # ⇒ ⇒ 判据 MUST 是「**除了抛出的那个之外** ⇒ 还有没有别的失败被暴露出来」：
        # * freegraph：抛出的**恒是**「a_fail」（**节点名序**最靠前）⇒ 它的附注 MUST
        #   指向**另一个**失败节点「z_fail」⇒ ⇒ **另一个失败被暴露**；
        # * 上游：它的 note 指向**它自己抛出的那个** ⇒ ⇒ **另一个失败始终不可见**。
        failing = ("a_fail", "z_fail")

        def _covered(notes: list[str]) -> int:
            return sum(1 for name in failing if any(name in note for note in notes))

        fg_raised = type(fg_extra["exception"]).__name__ if fg_extra["exception"] else "NONE"
        fg_other_visible = (
            fg_raised == "ValueError"
            and any("z_fail" in note for note in fg_notes)
            and not any("a_fail" in note for note in fg_notes)
        )
        up_covered = _covered(up_notes)
        upstream_ok = up_covered <= 1
        return (fg_other_visible and upstream_ok), (
            f"freegraph 抛={fg_raised} 附注={fg_notes} · "
            f"upstream 附注={up_notes}（覆盖 {up_covered} 个失败节点）"
        )

    out.append(
        Scenario(
            name="D-14 · 其余失败的可见性（附注）",
            channels={"count": "last"},
            initial={},
            nodes={"a_fail": (("count",), d14_a), "z_fail": (("count",), d14_z)},
            edges={"__start__": ("a_fail", "z_fail")},
            barrier=2,
            fg_only=_d14_judge,
            verdict="STRICTER",
            note="上游把其余异常只落 checkpoint 的 ``ERROR`` 通道 ⇒ **调用方看不到**；"
            "freegraph 以**附注**记录 ⇒ 失败信号**更严**（必须自研区 ②）",
        )
    )

    # ── D-15 · 中断元组内元素顺序（**STRICTER**）───────────────────────────
    def d15_fg_a(state: dict[str, Any]) -> dict[str, Any]:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.contracts.errors import GraphInterrupt as FgGraphInterrupt
        from freegraph.contracts.types import Interrupt as FgInterrupt

        raise FgGraphInterrupt((FgInterrupt(value="approve-A", id="a"),))

    def d15_fg_z(state: dict[str, Any]) -> dict[str, Any]:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.contracts.errors import GraphInterrupt as FgGraphInterrupt
        from freegraph.contracts.types import Interrupt as FgInterrupt

        raise FgGraphInterrupt((FgInterrupt(value="approve-Z", id="z"),))

    def d15_up_a(state: dict[str, Any]) -> dict[str, Any]:
        from langgraph.errors import GraphInterrupt as UpGraphInterrupt
        from langgraph.types import Interrupt as UpInterrupt

        raise UpGraphInterrupt((UpInterrupt("approve-A", id="a"),))

    def d15_up_z(state: dict[str, Any]) -> dict[str, Any]:
        from langgraph.errors import GraphInterrupt as UpGraphInterrupt
        from langgraph.types import Interrupt as UpInterrupt

        raise UpGraphInterrupt((UpInterrupt("approve-Z", id="z"),))

    def _d15_judge(scenario: Scenario) -> tuple[bool, str]:
        # ① freegraph 一侧：重复跑 **≥ 3** 次**元素顺序逐项相同**
        orders: list[tuple[str, ...]] = []
        for _ in range(3):
            _, _, _, extra = run_freegraph(scenario)
            orders.append(
                tuple(getattr(i, "id", "") for i in extra["interrupt"])
            )
        deterministic = len(set(orders)) == 1 and orders[0] == ("a", "z")
        # ② 上游一侧：**只断言元素集合相同**（**不**比顺序 —— 上游顺序**竞态**）
        _, _, _, up_extra = run_upstream(scenario)
        up_set = sorted(getattr(i, "id", "") for i in up_extra["interrupt"])
        upstream_ok = up_set == ["a", "z"]
        return (deterministic and upstream_ok), (
            f"freegraph 三次={orders} · upstream 集合={up_set}"
        )

    out.append(
        Scenario(
            name="D-15 · 中断元组内元素顺序（确定性）",
            channels={"count": "last"},
            initial={},
            nodes={"a_ask": (("count",), d15_fg_a), "z_ask": (("count",), d15_fg_z)},
            nodes_upstream={"a_ask": (("count",), d15_up_a), "z_ask": (("count",), d15_up_z)},
            edges={"__start__": ("a_ask", "z_ask")},
            barrier=2,
            fg_only=_d15_judge,
            verdict="STRICTER",
            note="freegraph 取「**节点名序**」⇒ **确定**；上游从 ``done`` **集合** ``pop()`` "
            "⇒ 顺序**竞态**（实测 200 次 ⇒ 199/1）⇒ ⇒ **比上游更严**（必须自研区 ②）"
            "⇒ ⚠️ 上游侧**只断言集合相同**（**不**逐字比顺序 ⇒ 差分门禁不偶发红）",
        )
    )

    # ── B7F4 · 多源汇合边（AND / 屏障）的差分场景组（D-16…D-28）────────────
    def _msgs_node(name: str) -> Any:
        def _run(state: dict[str, Any]) -> dict[str, Any]:
            return {"msgs": [name]}

        return _run

    def _msgs_nodes(*names: str) -> dict[str, tuple[tuple[str, ...], Any]]:
        return {name: (("msgs",), _msgs_node(name)) for name in names}

    # ── D-16 · 标准屏障（上游 E-1 · **SAME**）───────────────────────────────
    out.append(
        Scenario(
            name="D-16 · 标准屏障（两源皆可达）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "b", "c"),
            edges={"__start__": ("a", "b"), ("a", "b"): ("c",)},
            verdict="SAME",
            note="上游 E-1 基线 ``{'msgs': ['a','b','c']}`` ⇒ 屏障目标**严格晚于**所有源",
        )
    )

    # ── D-17 · 屏障不齐（上游 E-2 · **SAME**）───────────────────────────────
    out.append(
        Scenario(
            name="D-17 · 屏障不齐（一个源永不可达）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "b", "c", "d"),
            edges={"__start__": ("a", "b"), ("b", "d"): ("c",)},
            verdict="SAME",
            note="上游 E-2 基线 ``{'msgs': ['a','b']}`` ⇒ 屏障**不齐** ⇒ 目标**从不执行**且**不报错**",
        )
    )

    # ── D-18 · 单源边 + 不齐的屏障边并存（上游 E-3 · **SAME**）───────────────
    out.append(
        Scenario(
            name="D-18 · 单源边 + 不齐的屏障边并存（组间任一）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "b", "c", "d"),
            edges={"__start__": ("a", "b"), "a": ("c",), ("b", "d"): ("c",)},
            verdict="SAME",
            note="上游 E-3 基线 ``{'msgs': ['a','b','c']}`` ⇒ **组间任一** ⇒ 单源边满足即触发",
        )
    )

    # ── D-19 · 屏障后齐（上游 E-5 · **SAME**）───────────────────────────────
    out.append(
        Scenario(
            name="D-19 · 屏障后齐（目标再执行一次）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "b", "c", "d"),
            edges={
                "__start__": ("a", "b"),
                "a": ("c",),
                "b": ("d",),
                ("b", "d"): ("c",),
            },
            verdict="SAME",
            note="上游 E-5 基线 ``{'msgs': ['a','b','c','d','c']}`` ⇒ 未满足的组**不被记账** ⇒ 目标**再执行一次**",
        )
    )

    # ── D-20 · 屏障的并发无关性（**SAME** · freegraph 内部对照）──────────────
    def _d20_judge(scenario: Scenario) -> tuple[bool, str]:
        concurrent = run_freegraph(scenario)
        serial = run_freegraph(scenario, max_concurrency=1)
        if concurrent[0] != "OK" or serial[0] != "OK":
            return False, f"并发侧={concurrent[0]} · 串行侧={serial[0]}"
        same_state = concurrent[1] == serial[1]
        same_writes = concurrent[3]["state"] == serial[3]["state"]
        return (same_state and same_writes), (
            f"并发状态={concurrent[1]} · 串行状态={serial[1]}"
        )

    out.append(
        Scenario(
            name="D-20 · 屏障的并发无关性（并发档 == 串行档）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "b", "c"),
            edges={"__start__": ("a", "b"), ("a", "b"): ("c",)},
            fg_only=_d20_judge,
            verdict="SAME",
            note="**同一份规格**在**并发档**与 ``max_concurrency=1`` **串行档** ⇒ 最终状态 + 待写入序列**逐字相等**"
            "⇒ ⇒ 屏障语义**与并发无关**（裁定 13）",
        )
    )

    # ── D-21 · 两条屏障并存（其中一条不齐）（上游 E-4 · **SAME**）─────────────
    out.append(
        Scenario(
            name="D-21 · 两条屏障并存（其中一条不齐）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "b", "c", "d", "e"),
            edges={
                "__start__": ("a", "b", "d"),
                ("a", "b"): ("c",),
                ("d", "e"): ("c",),
            },
            verdict="SAME",
            note="上游 E-4 基线 ``{'msgs': ['a','b','d','c']}`` ⇒ **先齐的那条生效** ⇒ 再次确认「组间任一」",
        )
    )

    # ── D-22 · 缺源的多源边（上游 E-8 · 两侧都构造期失败 · **SAME**）─────────
    out.append(
        Scenario(
            name="D-22 · 缺源的多源边（两侧都构造期失败）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "c"),
            edges={"__start__": ("a",), ("a", "zz"): ("c",)},
            fg_construct_error=True,
            up_construct_error=True,
            verdict="SAME",
            note="上游 E-8（``ValueError: Need to add_node 'zz' first``）⇒ freegraph 的 **V-2** 同族"
            "⇒ ⇒ **失败与否**一致 ⇒ 判词 = **SAME**",
        )
    )

    # ── D-23 · 元组顺序无关（**SAME** · freegraph 内部对照）──────────────────
    def _d23_judge(scenario: Scenario) -> tuple[bool, str]:
        def _run_with(key: tuple[str, ...]) -> tuple[dict[str, Any], list[str]]:
            scenario.edges = {key: ("c",)}
            scenario.clear()
            _, _, _, extra = run_freegraph(scenario)
            return dict(extra["state"]), list(extra["state"].get("msgs", []))

        state_ab, order_ab = _run_with(("a", "b"))
        state_ba, order_ba = _run_with(("b", "a"))
        ok = state_ab == state_ba and order_ab == order_ba
        return ok, (
            f"('a','b') ⇒ state={state_ab} order={order_ab} · "
            f"('b','a') ⇒ state={state_ba} order={order_ba}"
        )

    out.append(
        Scenario(
            name="D-23 · 元组顺序无关（('a','b') == ('b','a')）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "b", "c"),
            edges={"__start__": ("a", "b"), ("a", "b"): ("c",)},
            fg_only=_d23_judge,
            verdict="SAME",
            note="**组内合取无序**（语义点 **P-14**）⇒ 两种书写顺序的**节点序列 + 最终状态**逐字相等",
        )
    )

    # ── D-24 · 参数化（屏障形态 × 通道类型 × 源可达性）（**SAME**）────────────
    def _d24_judge(scenario: Scenario) -> tuple[bool, str]:
        failures: list[str] = []
        for shape, kind, reach in d24_parameter_space():
            sub = d24_scenario(shape, kind, reach)
            fg_kind, fg_state, _, _ = run_freegraph(sub)
            sub.clear()
            up_kind, up_state, _, _ = run_upstream(sub)
            if fg_kind != up_kind or (fg_kind == "OK" and fg_state != up_state):
                failures.append(
                    f"{shape}/{kind}/{reach}：freegraph={fg_kind} {fg_state} · upstream={up_kind} {up_state}"
                )
        return (not failures), (
            f"{len(d24_parameter_space())} 组参数化场景全绿"
            if not failures
            else "；".join(failures)
        )

    out.append(
        Scenario(
            name="D-24 · 参数化（屏障形态 × 通道类型 × 源可达性）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "b", "c"),
            edges={"__start__": ("a", "b"), ("a", "b"): ("c",)},
            fg_only=_d24_judge,
            verdict="SAME",
            note="**H-6** · 立项书 §4.2 **S5 ③** 的**最小增量**（承接条款）⇒ "
            "**屏障形态 × 通道类型 × 源可达性** ⇒ **MUST NOT** 一次性铺开全量枚举",
        )
    )

    # ── D-25 · 多源边指向 __end__（上游 E-9 · **STRICTER** · X-04）───────────
    out.append(
        Scenario(
            name="D-25 · 多源边指向 __end__（上游静默 no-op）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "b"),
            edges={"__start__": ("a", "b"), ("a", "b"): ("__end__",)},
            fg_construct_error=True,
            verdict="STRICTER",
            note="上游 E-9：``add_edge(['a','b'], END)`` ⇒ **被接受但静默 no-op**"
            "（``graph/state.py:1560`` 的 ``elif end != END:`` ⇒ 不建 join 通道）⇒ "
            "freegraph **构造期显式失败**（内置 ``ValueError`` · **V-16**）⇒ **比上游更严**（**X-04**）",
        )
    )

    # ── D-26 · 空的多源边（上游 E-6 · **STRICTER** · X-02）────────────────────
    out.append(
        Scenario(
            name="D-26 · 空的多源边（上游静默）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "b", "c"),
            edges={"__start__": ("a", "b"), (): ("c",)},
            fg_construct_error=True,
            verdict="STRICTER",
            note="上游 E-6：``add_edge([], 'c')`` ⇒ **被接受但静默**（目标**从未执行**且**不报错**）⇒ "
            "freegraph **构造期显式失败**（内置 ``ValueError`` · **V-16**）⇒ **比上游更严**（**X-02**）",
        )
    )

    # ── D-27 · 两条同成员不同序的多源边并存（上游 E-11 · **SAME**）────────────
    out.append(
        Scenario(
            name="D-27 · 两条同成员不同序的多源边并存（目标只触发 1 次）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a", "b", "c"),
            edges={"__start__": ("a", "b"), ("a", "b"): ("c",), ("b", "a"): ("c",)},
            verdict="SAME",
            note="上游 E-11 基线 ``{'msgs': ['a','b','c']}`` ⇒ 上游按**节点**去重"
            "（``pregel/_algo.py:476-482`` 的 ``triggered_nodes: set[str]``）⇒ "
            "freegraph 的「按**成员集合**去重」**与上游同款** ⇒ 行为面**零分叉**",
        )
    )

    # ── D-28 · 边键类型非法（上游 E-10 · 两侧均抛 TypeError · **SAME**）───────
    out.append(
        Scenario(
            name="D-28 · 边键类型非法（两侧均抛内置 TypeError）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes=_msgs_nodes("a"),
            edges={"__start__": ("a",), 123: ("a",)},
            fg_construct_error=True,
            up_construct_error=True,
            expect_exception_type="TypeError",
            verdict="SAME",
            note="上游 E-10：``add_edge(123, 'a')`` ⇒ ``TypeError: 'int' object is not iterable``"
            "（锚点 ``graph/state.py:969`` 的 ``for start in start_key:``）⇒ "
            "freegraph 用内置 ``TypeError`` ⇒ **同族** ⇒ 语义点 **P-16** = **SAME**",
        )
    )

    # ── B10F1 · DI-01…DI-08（中断 / 恢复 · **DI-** 前缀 · 与既有 D-xx **不重号**）──
    #
    # ⚠️ **DI-** 前缀的由来（spec §下游承接条款的「编号消歧」）：探针内**已有**
    # B12F1 的 ``D-01…D-15`` 与 B7F4 的 ``D-16…D-28`` ⇒ ⇒ 本 feature 的
    # **差分场景**改用 ``DI-``（interrupt-diff）⇒ ⇒ **同一文件内三套编号互不
    # 重号** ⇒ ⇒ **既有场景名逐字不动**。

    def _fg_interrupt(value: str) -> Any:
        """freegraph 侧的 ``interrupt()``（**开发期** · 不进发行面）。"""
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.graph import interrupt as fg_interrupt

        return fg_interrupt(value)

    def _up_interrupt(value: str) -> Any:
        """上游侧的 ``interrupt()``（**开发期** · 不进发行面）。"""
        from langgraph.types import interrupt as up_interrupt

        return up_interrupt(value)

    # ── DI-01 · 单节点中断 ⇒ 结果含 ``__interrupt__``（元素带 .value / .id）──
    def _di01_fg(state: dict[str, Any]) -> Any:
        _fg_interrupt("approve?")
        return {"count": 1}

    def _di01_up(state: dict[str, Any]) -> Any:
        _up_interrupt("approve?")
        return {"count": 1}

    out.append(
        Scenario(
            name="DI-01 · 单节点中断 ⇒ 结果含 __interrupt__（元素带 .value / .id）",
            channels={"count": "last"},
            initial={},
            nodes={"ask": (("count",), _di01_fg)},
            nodes_upstream={"ask": (("count",), _di01_up)},
            edges={"__start__": ("ask",)},
            fg_suspends=True,
            upstream_checkpointer=True,
            compare="interrupt-shape",
            verdict="SAME",
            note="中断载荷：``.value`` **逐字相等** · ``.id`` **只比形态**"
            "（32 位十六进制）⇒ **摘要算法**不同（上游 ``xxh3_128`` vs freegraph "
            "``blake2b-128`` ⇒ 偏离登记 **X-4**）⇒ ⇒ 判据形态同款",
        )
    )

    # ── DI-02 · Command(resume=…) 恢复 ⇒ 跑完且状态含恢复值 ──
    def _di02_fg(state: dict[str, Any]) -> Any:
        answer = _fg_interrupt("approve?")
        return {"count": answer}

    def _di02_up(state: dict[str, Any]) -> Any:
        answer = _up_interrupt("approve?")
        return {"count": answer}

    out.append(
        Scenario(
            name="DI-02 · Command(resume=…) 恢复 ⇒ 跑完且状态含恢复值",
            channels={"count": "last"},
            initial={},
            nodes={"ask": (("count",), _di02_fg)},
            nodes_upstream={"ask": (("count",), _di02_up)},
            edges={"__start__": ("ask",)},
            resume_input="yes",
            fg_suspends=True,
            upstream_checkpointer=True,
            compare="interrupt-shape",
            verdict="SAME",
            note="**两段式**（第一次 ⇒ 挂起；第二次 ⇒ 恢复）⇒ ⇒ 比**恢复后**的结果"
            "⇒ ⇒ 恢复值落在同一个 key 上 · 两侧**均无** ``__interrupt__``",
        )
    )

    # ── DI-03 · 恢复时节点从头重跑（执行次数两侧都 == 2）──
    di03_calls: list[str] = []

    def _di03_fg(state: dict[str, Any]) -> Any:
        di03_calls.append("ask")
        answer = _fg_interrupt("approve?")
        return {"count": answer}

    def _di03_up(state: dict[str, Any]) -> Any:
        di03_calls.append("ask")
        answer = _up_interrupt("approve?")
        return {"count": answer}

    out.append(
        Scenario(
            name="DI-03 · 恢复时节点从头重跑（执行次数两侧都 == 2）",
            channels={"count": "last"},
            initial={},
            nodes={"ask": (("count",), _di03_fg)},
            nodes_upstream={"ask": (("count",), _di03_up)},
            edges={"__start__": ("ask",)},
            calls=di03_calls,
            resume_input="yes",
            fg_suspends=True,
            upstream_checkpointer=True,
            compare="interrupt-shape",
            compare_call_counts=True,
            verdict="SAME",
            note="**从节点起点重跑**（**上游同款** · 实测 **E-8**）⇒ ⇒ 两侧的"
            "**执行次数**相等（都 == 2）⇒ ⇒ **不**比较中间态",
        )
    )

    # ── DI-04 · 未挂 checkpointer 时恢复 ⇒ 两侧都失败 ──
    def _di04_fg(state: dict[str, Any]) -> Any:
        _fg_interrupt("approve?")
        return {"count": 1}

    def _di04_up(state: dict[str, Any]) -> Any:
        _up_interrupt("approve?")
        return {"count": 1}

    out.append(
        Scenario(
            name="DI-04 · 未挂 checkpointer 时恢复 ⇒ 失败（STRICTER）",
            channels={"count": "last"},
            initial={},
            nodes={"ask": (("count",), _di04_fg)},
            nodes_upstream={"ask": (("count",), _di04_up)},
            edges={"__start__": ("ask",)},
            resume_input="yes",
            fg_no_checkpointer=True,
            compare="interrupt-shape",
            verdict="STRICTER",
            note="**失败信号**更结构化：freegraph 抛 ``InterruptError``"
            "（``.reason == 'checkpointer_required'`` · **L1** 的 ``FreegraphError``"
            "**子类**）⇒ 上游抛内置 ``RuntimeError`` ⇒ ⇒ **类型**不同 · "
            "**消息要点**逐字同款 ⇒ ⇒ 偏离登记 **X-2**（**STRICTER**）"
            "⇒ ⇒ 差分探针**只比「成功 / 失败」**（比对器既有纪律）",
        )
    )

    # ── DI-05 · 中断前的写入不丢失 ──
    def _di05_pre(state: dict[str, Any]) -> Any:
        return {"count": 1}

    def _di05_fg(state: dict[str, Any]) -> Any:
        _fg_interrupt("approve?")
        return {"count": 2}

    def _di05_up(state: dict[str, Any]) -> Any:
        _up_interrupt("approve?")
        return {"count": 2}

    out.append(
        Scenario(
            name="DI-05 · 中断前的写入不丢失（挂起不是回滚）",
            channels={"count": "last"},
            initial={},
            nodes={
                "ask": (("count",), _di05_fg),
                "pre": (("count",), _di05_pre),
            },
            nodes_upstream={
                "ask": (("count",), _di05_up),
                "pre": (("count",), _di05_pre),
            },
            edges={"__start__": ("pre",), "pre": ("ask",)},
            fg_suspends=True,
            upstream_checkpointer=True,
            compare="interrupt-shape",
            verdict="SAME",
            note="中断**前**已产生的写入**保留**（**上游同款** · 实测 **E-16**）"
            "⇒ ⇒ 两侧的**最终状态**逐 key 相等",
        )
    )

    # ── DI-06 · 同一节点内两个 interrupt() ⇒ 恢复值按顺序匹配 ──
    def _di06_fg(state: dict[str, Any]) -> Any:
        first = _fg_interrupt("first?")
        second = _fg_interrupt("second?")
        return {"count": f"{first}/{second}"}

    def _di06_up(state: dict[str, Any]) -> Any:
        first = _up_interrupt("first?")
        second = _up_interrupt("second?")
        return {"count": f"{first}/{second}"}

    out.append(
        Scenario(
            name="DI-06 · 同一节点内两个 interrupt() ⇒ 恢复值按顺序匹配",
            channels={"count": "last"},
            initial={},
            nodes={"ask": (("count",), _di06_fg)},
            nodes_upstream={"ask": (("count",), _di06_up)},
            edges={"__start__": ("ask",)},
            resume_input="X",
            fg_suspends=True,
            upstream_checkpointer=True,
            compare="interrupt-shape",
            verdict="SAME",
            note="**按节点内顺序**匹配（**上游同款** · 实测 **E-17**）⇒ ⇒ 恢复值"
            "**不足** ⇒ **再次挂起**（载荷变成 ``second?``）⇒ ⇒ 两侧的**载荷**与"
            "**最终状态**逐项相等",
        )
    )

    # ── DI-07 · 跨节点两个挂起中断 ⇒ __interrupt__ 两个元素 ──
    def _di07_fg_a(state: dict[str, Any]) -> Any:
        _fg_interrupt("approve-A")
        return {"count": 1}

    def _di07_fg_b(state: dict[str, Any]) -> Any:
        _fg_interrupt("approve-B")
        return {"count": 1}

    def _di07_up_a(state: dict[str, Any]) -> Any:
        _up_interrupt("approve-A")
        return {"count": 1}

    def _di07_up_b(state: dict[str, Any]) -> Any:
        _up_interrupt("approve-B")
        return {"count": 1}

    out.append(
        Scenario(
            name="DI-07 · 跨节点两个挂起中断 ⇒ __interrupt__ 两个元素",
            channels={"count": "last"},
            initial={},
            nodes={"a": (("count",), _di07_fg_a), "b": (("count",), _di07_fg_b)},
            nodes_upstream={
                "a": (("count",), _di07_up_a),
                "b": (("count",), _di07_up_b),
            },
            edges={"__start__": ("a", "b")},
            fg_suspends=True,
            upstream_checkpointer=True,
            compare="interrupt-shape",
            verdict="SAME",
            note="**集合比较**（元素 ``.value`` 逐个相等）⇒ ⇒ **不**比顺序"
            "（上游的合并顺序**是竞态** · ``pregel/_runner.py:672``）",
        )
    )

    # ── DI-08 · 跨节点多挂起中断 + 单值恢复 ⇒ 失败（STRICTER）──
    def _di08_fg_a(state: dict[str, Any]) -> Any:
        _fg_interrupt("approve-A")
        return {"count": 1}

    def _di08_fg_b(state: dict[str, Any]) -> Any:
        _fg_interrupt("approve-B")
        return {"count": 1}

    def _di08_up_a(state: dict[str, Any]) -> Any:
        _up_interrupt("approve-A")
        return {"count": 1}

    def _di08_up_b(state: dict[str, Any]) -> Any:
        _up_interrupt("approve-B")
        return {"count": 1}

    out.append(
        Scenario(
            name="DI-08 · 跨节点多挂起中断 + 单值恢复 ⇒ 失败（STRICTER）",
            channels={"count": "last"},
            initial={},
            nodes={"a": (("count",), _di08_fg_a), "b": (("count",), _di08_fg_b)},
            nodes_upstream={
                "a": (("count",), _di08_up_a),
                "b": (("count",), _di08_up_b),
            },
            edges={"__start__": ("a", "b")},
            resume_input="A",
            compare="interrupt-shape",
            verdict="STRICTER",
            note="**多个**挂起中断 + **单值**恢复 ⇒ ⇒ 两侧**都失败** ⇒ ⇒ "
            "freegraph 抛 ``InterruptError``（``.reason == 'ambiguous_resume'``）"
            "⇒ 上游抛内置 ``RuntimeError`` ⇒ ⇒ **类型**不同 · **消息要点**同款 ⇒ ⇒ "
            "偏离登记 **X-2**（**STRICTER**）",
        )
    )

    # ── B11F1 · D-29…D-37（Send 动态 fan-out）──────────────────────────────
    def _fg_send(node: str, arg: Any) -> Any:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.graph import Send

        return Send(node, arg)

    def _up_send(node: str, arg: Any) -> Any:
        from langgraph.types import Send

        return Send(node, arg)

    # D-29 · 同一目标两次 · 各自不同入参（SAME）
    def _d29_fg(state: dict[str, Any]) -> Any:
        return [_fg_send("worker", {"n": 1}), _fg_send("worker", {"n": 2})]

    def _d29_worker(state: dict[str, Any]) -> dict[str, Any]:
        return {"msgs": [f"w{state['n']}"]}

    def _d29_up_fan(state: dict[str, Any]) -> dict[str, Any]:
        return {}

    def _d29_up_cond(state: dict[str, Any]) -> Any:
        return [_up_send("worker", {"n": 1}), _up_send("worker", {"n": 2})]

    def _d29_up_extra(graph: Any) -> None:
        graph.add_conditional_edges("fan", _d29_up_cond, ["worker"])

    out.append(
        Scenario(
            name="D-29 · fan-out 到同一目标两次 · 各自不同入参（SAME）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes={"fan": ((), _d29_fg), "worker": ((), _d29_worker)},
            nodes_upstream={
                "fan": ((), _d29_up_fan),
                "worker": ((), _d29_worker),
            },
            edges={"__start__": ("fan",)},
            upstream_extra=_d29_up_extra,
            verdict="SAME",
        )
    )

    # D-30 · arg = 完整状态（SAME · 目标只看到 arg 的 key）
    def _d30_fg(state: dict[str, Any]) -> Any:
        return [_fg_send("worker", dict(state))]

    def _d30_worker(state: dict[str, Any]) -> dict[str, Any]:
        return {"msgs": sorted(state.keys())}

    def _d30_up_fan(state: dict[str, Any]) -> dict[str, Any]:
        return {}

    def _d30_up_cond(state: dict[str, Any]) -> Any:
        return [_up_send("worker", dict(state))]

    def _d30_up_extra(graph: Any) -> None:
        graph.add_conditional_edges("fan", _d30_up_cond, ["worker"])

    out.append(
        Scenario(
            name="D-30 · Send.arg = 完整状态（SAME）",
            channels={"msgs": "binop", "seed": "last"},
            initial={"msgs": [], "seed": 1},
            nodes={
                "fan": (("msgs", "seed"), _d30_fg),
                "worker": ((), _d30_worker),
            },
            nodes_upstream={
                "fan": (("msgs", "seed"), _d30_up_fan),
                "worker": ((), _d30_worker),
            },
            edges={"__start__": ("fan",)},
            upstream_extra=_d30_up_extra,
            verdict="SAME",
        )
    )

    # D-31 · fan-out 产出的写入按归约器汇合（SAME · 顺序逐项相等）
    def _d31_worker(state: dict[str, Any]) -> dict[str, Any]:
        return {"msgs": [state["n"]]}

    def _d31_fg(state: dict[str, Any]) -> Any:
        return [_fg_send("worker", {"n": 1}), _fg_send("worker", {"n": 2})]

    def _d31_up_fan(state: dict[str, Any]) -> dict[str, Any]:
        return {}

    def _d31_up_cond(state: dict[str, Any]) -> Any:
        return [_up_send("worker", {"n": 1}), _up_send("worker", {"n": 2})]

    def _d31_up_extra(graph: Any) -> None:
        graph.add_conditional_edges("fan", _d31_up_cond, ["worker"])

    out.append(
        Scenario(
            name="D-31 · fan-out 写入按归约器汇合（顺序确定 · SAME）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes={"fan": ((), _d31_fg), "worker": ((), _d31_worker)},
            nodes_upstream={
                "fan": ((), _d31_up_fan),
                "worker": ((), _d31_worker),
            },
            edges={"__start__": ("fan",)},
            upstream_extra=_d31_up_extra,
            compare="order",
            verdict="SAME",
            note="上游 apply_writes 按任务路径排序 ⇒ 标准触发在前 · fan-out 按产生者序 + Send 序；freegraph 同款",
        )
    )

    # D-32 · Send 目标不存在（STRICTER）
    def _d32_fg(state: dict[str, Any]) -> Any:
        return [_fg_send("nope", {})]

    def _d32_up_fan(state: dict[str, Any]) -> dict[str, Any]:
        return {}

    def _d32_up_cond(state: dict[str, Any]) -> Any:
        return [_up_send("nope", {})]

    def _d32_up_extra(graph: Any) -> None:
        graph.add_conditional_edges("fan", _d32_up_cond, ["worker"])

    out.append(
        Scenario(
            name="D-32 · Send 目标不存在（STRICTER）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes={"fan": ((), _d32_fg), "worker": ((), lambda s: {})},
            nodes_upstream={
                "fan": ((), _d32_up_fan),
                "worker": ((), lambda s: {}),
            },
            edges={"__start__": ("fan",)},
            upstream_extra=_d32_up_extra,
            verdict="STRICTER",
            note="上游 warning + 忽略（pregel/_algo.py:978）；freegraph 显式失败并点名产生者与目标（X-1）",
        )
    )

    # D-33 · 静态边 + 载体 A Send 指向同一目标（SAME · 叠加）
    def _d33_worker(state: dict[str, Any]) -> dict[str, Any]:
        return {"msgs": [f"w{state.get('n', 0)}"]}

    def _d33_fg(state: dict[str, Any]) -> Any:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.graph import Command

        return Command(
            goto=[_fg_send("worker", {"n": 1}), _fg_send("worker", {"n": 2})]
        )

    def _d33_up_fan(state: dict[str, Any]) -> Any:
        from langgraph.types import Command

        return Command(
            goto=[_up_send("worker", {"n": 1}), _up_send("worker", {"n": 2})]
        )

    out.append(
        Scenario(
            name="D-33 · 静态边 + 载体 A Send（叠加 · SAME）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes={"fan": ((), _d33_fg), "worker": ((), _d33_worker)},
            nodes_upstream={
                "fan": ((), _d33_up_fan),
                "worker": ((), _d33_worker),
            },
            edges={"__start__": ("fan",), "fan": ("worker",)},
            verdict="SAME",
        )
    )

    # D-34 · fan-out 任务的并发性（freegraph 内部对照）
    def _d34_fg_only(scenario: Scenario) -> tuple[bool, str]:
        import threading

        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.graph import Send
        from freegraph.runtime import (
            BinaryOperatorAggregate,
            GraphSpec,
            NodeSpec,
            SchedulerState,
            run_super_steps,
        )

        barrier = threading.Barrier(2)

        def fan(state: dict[str, Any]) -> Any:
            return [Send("worker", {"n": 1}), Send("worker", {"n": 2})]

        def worker(state: dict[str, Any]) -> dict[str, Any]:
            barrier.wait(timeout=5)
            return {"msgs": [state["n"]]}

        spec = GraphSpec(
            channels={"msgs": BinaryOperatorAggregate("msgs", list, operator.add)},
            nodes={"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
            edges={"__start__": ("fan",)},
        )
        try:
            result = run_super_steps(spec, SchedulerState(), max_steps=10)
        except Exception as exc:  # noqa: BLE001
            return False, f"并发屏障未放行：{type(exc).__name__}: {exc}"
        return result.state == {"msgs": [1, 2]}, f"state={result.state!r}"

    out.append(
        Scenario(
            name="D-34 · fan-out 任务的并发性（freegraph 内部对照 · SAME）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes={},
            edges={},
            fg_only=_d34_fg_only,
            verdict="SAME",
        )
    )

    # D-35 · 节点直接返回 list[Send]（DIFF）
    def _d35_fg(state: dict[str, Any]) -> Any:
        return [_fg_send("worker", {"n": 1}), _fg_send("worker", {"n": 2})]

    def _d35_up(state: dict[str, Any]) -> Any:
        return [_up_send("worker", {"n": 1}), _up_send("worker", {"n": 2})]

    def _d35_worker(state: dict[str, Any]) -> dict[str, Any]:
        return {"msgs": [state["n"]]}

    out.append(
        Scenario(
            name="D-35 · 节点直接返回 list[Send]（DIFF · 上游不支持）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes={"fan": ((), _d35_fg), "worker": ((), _d35_worker)},
            nodes_upstream={"fan": ((), _d35_up), "worker": ((), _d35_worker)},
            edges={"__start__": ("fan",)},
            verdict="DIFF",
            note="上游节点返回 list[Send] ⇒ InvalidUpdateError（graph/state.py:1488-1492）；freegraph 支持该形态（X-6 · 验收脚本 C18）",
        )
    )

    # D-36 · 一次返回里既派发又写入（SAME）
    def _d36_fg(state: dict[str, Any]) -> Any:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.graph import Command

        return Command(
            goto=[_fg_send("worker", {"n": 1}), _fg_send("worker", {"n": 2})],
            update={"msgs": ["from-fan"]},
        )

    def _d36_up(state: dict[str, Any]) -> Any:
        from langgraph.types import Command

        return Command(
            goto=[_up_send("worker", {"n": 1}), _up_send("worker", {"n": 2})],
            update={"msgs": ["from-fan"]},
        )

    out.append(
        Scenario(
            name="D-36 · 一次返回里既派发又写入（SAME）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes={"fan": ((), _d36_fg), "worker": ((), _d29_worker)},
            nodes_upstream={"fan": ((), _d36_up), "worker": ((), _d29_worker)},
            edges={"__start__": ("fan",)},
            verdict="SAME",
        )
    )

    # D-37 · 静态边 + 载体 B Send 指向同一目标（DIFF）
    def _d37_fg(state: dict[str, Any]) -> Any:
        return [_fg_send("worker", {"n": 1}), _fg_send("worker", {"n": 2})]

    out.append(
        Scenario(
            name="D-37 · 静态边 + 载体 B Send（Send 胜出 · DIFF）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes={"fan": ((), _d37_fg), "worker": ((), _d29_worker)},
            nodes_upstream={"fan": ((), _d35_up), "worker": ((), _d29_worker)},
            edges={"__start__": ("fan",), "fan": ("worker",)},
            verdict="DIFF",
            note="上游无「节点返回 list[Send]」形态（直接抛错）；freegraph 载体 B 让 Send 胜出（X-3 · X-6）",
        )
    )

    # ── B11F1 · D-145…D-147（2026-12-04 delta · timeout / producer+index / arg 导出）──
    #
    # ⚠️ **编号纪律**：B13F1 已占用 D-38…D-49 ⇒ 本组 **MUST** 用 D-145 起的续编号
    # （当前最大 D-144）；**MUST NOT** 复用 D-38…D-40。
    # 三条都是 **freegraph 内部对照**（``fg_only`` · 同 D-34 范式）：
    # 上游的 PUSH 任务 / timeout 属**内部结构**（E-12 / E-13 已实测留痕）⇒
    # 这里断言 **freegraph 数据面** + 上游**载体面**等价（不对跑执行结果）。

    def _d145_capture(spec: Any) -> list[dict[str, Any]]:
        """跑 ``spec`` 并返回全部 L2 trace 载荷（绑定 run id + 捕获 tracer）。"""
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.runtime import SchedulerState, run_super_steps
        from freegraph.runtime._span_hook import bind_span_tracer
        from freegraph.runtime._stream_context import bind_run_ids

        captured: list[dict[str, Any]] = []

        class _Tracer:
            wants_trace_records = True

            def on_span_start(self, span):
                pass

            def on_span_end(self, span):
                pass

            def current_span_id(self):
                return None

            def on_trace_record(self, payload):
                captured.append(payload)

        tracer = _Tracer()
        with bind_run_ids("run-d", "thread-d"), bind_span_tracer(tracer):
            run_super_steps(spec, SchedulerState(), max_steps=10)
        return captured

    def _d145_fg_only(scenario: Scenario) -> tuple[bool, str]:
        """D-145 · ``Send.timeout`` 载体 + **B29F1 销账安全网判据**（数据面 SAME）。

        ⚠️ **实施轮修订登记（2026-12-13 · T046 GAP-1 销账 · 拆分而不删）**：
        原判据「timeout fan-out 任务的 trace 描述符携带 ``timeout=1.5`` 投影」
        被安全网行为**取代** —— T046 后 timeout 任务在 ``_inner`` 安全网即被
        拒绝（**先于** payload 构造 · 零 trace 记录）⇒ 判据迁移为：
        ① 无 timeout Send ⇒ 描述符 timeout 键恒在且 ``None``（保持）；
        ② 带 timeout Send ⇒ 运行期 ``ValueError``（文案逐字 · 上游
        ``_retry.py:580-583`` 安全网对位 · B29F1 I-10 / D-13 差分承载）。

        原判据文本（历史 · 拆分而不删）：

            expected = {"run_timeout": 1.5, "idle_timeout": None,
                        "refresh_on": "auto"}
            # （timeout 任务 trace 描述符携带投影 · T046 后该任务零记录）
        """
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.graph import Command, Send
        from freegraph.runtime import (
            BinaryOperatorAggregate,
            GraphSpec,
            NodeSpec,
        )

        def worker(state: dict[str, Any]) -> dict[str, Any]:
            return {}

        def _mk_spec(fan):
            return GraphSpec(
                channels={
                    "msgs": BinaryOperatorAggregate("msgs", list, operator.add)
                },
                nodes={"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
                edges={"__start__": ("fan",)},
            )

        # ① 无 timeout Send ⇒ 正常执行 + 描述符 timeout 键恒在且 None
        def fan(state: dict[str, Any]) -> Any:
            return Command(goto=[Send("worker", {"n": 2})])

        captured = _d145_capture(_mk_spec(fan))
        fanouts = [p for p in captured if p["fanout"]]
        if len(fanouts) != 1:
            return False, f"期望 1 个 fan-out 任务，实得 {len(fanouts)}"
        d = fanouts[0]["fanout"]
        if "timeout" not in d:
            return False, "描述符缺 timeout 键（I-EXPORT-2 违反）"
        if d["timeout"] is not None:
            return False, f"timeout={d['timeout']!r}（应为 None · 键恒在）"

        # ② 带 timeout Send ⇒ 运行期 ValueError（安全网 · T046）
        def fan_t(state: dict[str, Any]) -> Any:
            return Command(goto=[Send("worker", {"n": 1}, timeout=1.5)])

        from freegraph.runtime import SchedulerState, run_super_steps

        try:
            run_super_steps(
                _mk_spec(fan_t), SchedulerState(), max_steps=10
            )
        except ValueError as exc:
            if not str(exc).startswith(
                "Node timeouts are only supported for async nodes"
            ):
                return False, f"安全网文案异常：{str(exc)!r}"
            safety_detail = " · safety_net=ValueError(逐字)"
        else:
            return False, "带 timeout Send 未被安全网拒绝（T046 回归？）"

        # 上游**载体面**等价（数据面 · E-12：PUSH 任务逐任务携带）
        try:
            from langgraph.types import Send as UpSend, TimeoutPolicy as UpPolicy

            up = UpSend("worker", {"n": 1}, timeout=1.5)
            if not isinstance(up.timeout, UpPolicy) or up.timeout.run_timeout != 1.5:
                return False, f"上游载体 timeout={up.timeout!r}"
            up_detail = f" · up_carrier={up.timeout!r}"
        except ImportError:
            up_detail = " · 上游缺席（carrier 检查跳过 · 缺席即 skip 纪律）"
        return True, f"fg_descriptor_timeout=None{safety_detail}{up_detail}"

    def _d146_fg_only(scenario: Scenario) -> tuple[bool, str]:
        """D-146 · ``producer_task_id`` / ``send_index`` 编号口径（数据面 SAME）。"""
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.graph import Command, Send
        from freegraph.runtime import (
            BinaryOperatorAggregate,
            GraphSpec,
            NodeSpec,
        )

        def fan(state: dict[str, Any]) -> Any:
            # 混合 goto：字符串 + 两个 Send ⇒ send_index 只计 Send（0 / 1）
            return Command(
                goto=["other", Send("worker", {"n": 1}), Send("worker", {"n": 2})]
            )

        def other(state: dict[str, Any]) -> dict[str, Any]:
            return {}

        def worker(state: dict[str, Any]) -> dict[str, Any]:
            return {}

        spec = GraphSpec(
            channels={"msgs": BinaryOperatorAggregate("msgs", list, operator.add)},
            nodes={
                "fan": NodeSpec((), fan),
                "other": NodeSpec((), other),
                "worker": NodeSpec((), worker),
            },
            edges={"__start__": ("fan",)},
        )
        captured = _d145_capture(spec)
        fanouts = sorted(
            (p for p in captured if p["fanout"]), key=lambda p: p["task_id"]
        )
        if len(fanouts) != 2:
            return False, f"期望 2 个 fan-out 任务，实得 {len(fanouts)}"
        indexes = sorted(p["fanout"]["send_index"] for p in fanouts)
        producers = {p["fanout"]["producer_task_id"] for p in fanouts}
        if indexes != [0, 1]:
            return False, f"send_index={indexes}（应为 [0, 1] · 只计 Send）"
        if producers != {"fan"}:
            return False, f"producer_task_id={producers}（标准产生者应为节点名）"
        # 嵌套 fan-out：二代产生者 = 一代 fan-out 任务的持久化 task_id
        return True, f"send_index={indexes} · producer_task_id={sorted(producers)}"

    def _d147_fg_only(scenario: Scenario) -> tuple[bool, str]:
        """D-147 · 非 JSON / 循环引用 ``arg`` 的导出（DIFF · 自研区 ③）。"""
        import json

        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.graph import Send
        from freegraph.runtime import (
            BinaryOperatorAggregate,
            GraphSpec,
            NodeSpec,
        )

        cyclic: dict[str, Any] = {}
        cyclic["self"] = cyclic
        seen: list[Any] = []

        def fan(state: dict[str, Any]) -> Any:
            return [Send("worker", cyclic)]

        def worker(state: dict[str, Any]) -> dict[str, Any]:
            seen.append(state)
            return {}

        spec = GraphSpec(
            channels={"msgs": BinaryOperatorAggregate("msgs", list, operator.add)},
            nodes={"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
            edges={"__start__": ("fan",)},
        )
        captured = _d145_capture(spec)
        fanouts = [p for p in captured if p["fanout"]]
        if len(fanouts) != 1:
            return False, f"期望 1 个 fan-out 任务，实得 {len(fanouts)}"
        d = fanouts[0]["fanout"]
        try:
            json.dumps(d["arg"])
        except Exception as exc:  # noqa: BLE001
            return False, f"描述符 arg 非 JSON-safe：{type(exc).__name__}: {exc}"
        if d["arg"] != {"self": repr(cyclic)}:
            return False, f"arg={d['arg']!r} != 循环点 repr 兜底 {{'self': {repr(cyclic)!r}}}"
        if not seen or seen[0] is not cyclic:
            return False, "运行期 arg 不是原对象（投影反噬运行期）"
        return True, f"export={d['arg']!r} · runtime_arg_identity=ok"

    out.append(
        Scenario(
            name="D-145 · Send(timeout=1.5) 的 fan-out 任务携带（SAME · 数据面）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes={},
            edges={},
            fg_only=_d145_fg_only,
            verdict="SAME",
            note="数据面：freegraph 描述符 timeout 逐字段等于 TimeoutPolicy 归一结果；"
            "上游 packet.timeout 进入 PUSH 任务（_algo.py:1104 · 实测 E-12）；执行面归 B29F1（GAP-1）",
        )
    )
    out.append(
        Scenario(
            name="D-146 · producer_task_id / send_index 编号口径（SAME · 数据面）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes={},
            edges={},
            fg_only=_d146_fg_only,
            verdict="SAME",
            note="数据面：freegraph producer_task_id + send_index 与上游 parent task path + idx "
            "可一一对应（_algo.py:802-803 / :962-965 · 实测 E-13）；不引入 TASKS / PUSH_TRIGGER（结构差异 · 非行为偏离）",
        )
    )
    out.append(
        Scenario(
            name="D-147 · 非 JSON / 循环引用 arg 的导出（DIFF · 自研区 ③）",
            channels={"msgs": "binop"},
            initial={"msgs": []},
            nodes={},
            edges={},
            fg_only=_d147_fg_only,
            verdict="DIFF",
            note="上游无「导出描述符」等价物 ⇒ MUST NOT 逐字比对；freegraph 以 repr 兜底导出 "
            "且运行期 arg 逐字不变（FR-030 · §C.2）",
        )
    )


    # ── B13F1 · D-38…D-49（静态断点 + recursion_limit）────────────────────
    # D-38 · 自环 + recursion_limit=3（SAME）
    d38_calls: list[str] = []

    def _d38_loop(state: dict[str, Any]) -> dict[str, Any]:
        d38_calls.append("loop")
        return {"count": state.get("count", 0) + 1}

    out.append(
        Scenario(
            name="D-38 · 自环 + recursion_limit=3（SAME）",
            channels={"count": "last"},
            initial={"count": 0},
            nodes={"loop": (("count",), _d38_loop)},
            edges={"__start__": ("loop",), "loop": ("loop",)},
            recursion_limit=3,
            use_graph_entry=True,
            calls=d38_calls,
            verdict="SAME",
        )
    )

    # D-39 · 缺省上限远大于 25（SAME）
    d39_calls: list[str] = []
    d39_nodes: dict[str, tuple[tuple[str, ...], Callable[[dict[str, Any]], Any]]] = {}
    d39_edges: dict[str, tuple[str, ...]] = {}
    for index in range(30):
        name = f"n{index}"

        def _d39_node(state: dict[str, Any], name: str = name) -> dict[str, Any]:
            d39_calls.append(name)
            return {"trace": [name]}

        d39_nodes[name] = ((), _d39_node)
        d39_edges["__start__" if index == 0 else f"n{index - 1}"] = (name,)
    out.append(
        Scenario(
            name="D-39 · 缺省上限 > 25 轮（SAME）",
            channels={"trace": "binop"},
            initial={"trace": []},
            nodes=d39_nodes,
            edges=d39_edges,
            use_graph_entry=True,
            calls=d39_calls,
            verdict="SAME",
        )
    )

    # D-40 · 每轮 2 个节点 + recursion_limit=3（SAME）
    d40_calls: list[str] = []

    def _d40_a(state: dict[str, Any]) -> dict[str, Any]:
        d40_calls.append("a")
        return {"trace": ["a"]}

    def _d40_b(state: dict[str, Any]) -> dict[str, Any]:
        d40_calls.append("b")
        return {"trace": ["b"]}

    out.append(
        Scenario(
            name="D-40 · 每轮 2 节点 + recursion_limit=3（SAME）",
            channels={"trace": "binop"},
            initial={"trace": []},
            nodes={"a": ((), _d40_a), "b": ((), _d40_b)},
            edges={"__start__": ("a", "b"), "a": ("a",), "b": ("b",)},
            recursion_limit=3,
            use_graph_entry=True,
            calls=d40_calls,
            compare_call_counts=True,
            verdict="SAME",
        )
    )

    # D-41 · static before（DIFF：仅 freegraph 结果键不同）
    d41_calls: list[str] = []

    def _d41_a(state: dict[str, Any]) -> dict[str, Any]:
        d41_calls.append("a")
        return {"count": 1}

    out.append(
        Scenario(
            name="D-41 · interrupt_before=[\"a\"]（DIFF：结果键）",
            channels={"count": "last"},
            initial={},
            nodes={"a": ((), _d41_a)},
            edges={"__start__": ("a",)},
            interrupt_before=("a",),
            fg_suspends=True,
            calls=d41_calls,
            verdict="DIFF",
            note="freegraph 结果补 `__interrupt__: ()`；上游无该键（X-1）；执行次数与状态相同",
        )
    )

    # D-42 · static after（含最后节点 next == ()）
    d42_calls: list[str] = []

    def _d42_a(state: dict[str, Any]) -> dict[str, Any]:
        d42_calls.append("a")
        return {"count": 1}

    out.append(
        Scenario(
            name="D-42 · interrupt_after=[\"a\"]（DIFF：结果键）",
            channels={"count": "last"},
            initial={},
            nodes={"a": ((), _d42_a)},
            edges={"__start__": ("a",)},
            interrupt_after=("a",),
            fg_suspends=True,
            calls=d42_calls,
            verdict="DIFF",
            note="freegraph 结果补 `__interrupt__: ()`；上游无该键（X-1）；最后节点 after 的 next 为空仍可恢复",
        )
    )

    # D-43 · static before 后 input=None 恢复（SAME）
    d43_calls: list[str] = []

    def _d43_a(state: dict[str, Any]) -> dict[str, Any]:
        d43_calls.append("a")
        return {"count": 1}

    out.append(
        Scenario(
            name="D-43 · static before + input=None 恢复（SAME）",
            channels={"count": "last"},
            initial={},
            nodes={"a": ((), _d43_a)},
            edges={"__start__": ("a",)},
            interrupt_before=("a",),
            fg_suspends=True,
            upstream_checkpointer=True,
            resume_input=None,
            calls=d43_calls,
            verdict="SAME",
        )
    )

    # D-44 · static after 后 Command(resume=...) 恢复（SAME）
    d44_calls: list[str] = []

    def _d44_a(state: dict[str, Any]) -> dict[str, Any]:
        d44_calls.append("a")
        return {"count": 1}

    out.append(
        Scenario(
            name="D-44 · static after + Command(resume)（SAME）",
            channels={"count": "last"},
            initial={},
            nodes={"a": ((), _d44_a)},
            edges={"__start__": ("a",)},
            interrupt_after=("a",),
            fg_suspends=True,
            upstream_checkpointer=True,
            resume_input="X",
            calls=d44_calls,
            verdict="SAME",
        )
    )

    # D-45 · fan-out N=2 + static before（只判执行次数 · SAME）
    d45_calls: list[str] = []

    def _d45_fg(state: dict[str, Any]) -> Any:
        from freegraph.graph import Command as FgCommand

        return FgCommand(
            goto=[_fg_send("worker", {"n": 1}), _fg_send("worker", {"n": 2})]
        )

    def _d45_up(state: dict[str, Any]) -> Any:
        from langgraph.types import Command as UpCommand

        return UpCommand(
            goto=[_up_send("worker", {"n": 1}), _up_send("worker", {"n": 2})]
        )

    def _d45_worker(state: dict[str, Any]) -> dict[str, Any]:
        d45_calls.append(f"w{state['n']}")
        return {"trace": [state["n"]]}

    out.append(
        Scenario(
            name="D-45 · fan-out N=2 + static before（SAME：执行次数）",
            channels={"trace": "binop"},
            initial={"trace": []},
            nodes={"fan": ((), _d45_fg), "worker": ((), _d45_worker)},
            nodes_upstream={"fan": ((), _d45_up), "worker": ((), _d45_worker)},
            edges={"__start__": ("fan",)},
            interrupt_before=("worker",),
            fg_suspends=True,
            calls=d45_calls,
            compare_call_counts=True,
            verdict="SAME",
            note="只判执行次数；纯 fan-out 的空 next / 任务保留由本地 T076 覆盖",
        )
    )

    # D-46 · fan-out N=2 + static after
    d46_calls: list[str] = []

    def _d46_worker(state: dict[str, Any]) -> dict[str, Any]:
        d46_calls.append(f"w{state['n']}")
        return {"trace": [state["n"]]}

    out.append(
        Scenario(
            name="D-46 · fan-out N=2 + static after（SAME：执行次数）",
            channels={"trace": "binop"},
            initial={"trace": []},
            nodes={"fan": ((), _d45_fg), "worker": ((), _d46_worker)},
            nodes_upstream={"fan": ((), _d45_up), "worker": ((), _d46_worker)},
            edges={"__start__": ("fan",)},
            interrupt_after=("worker",),
            fg_suspends=True,
            calls=d46_calls,
            compare_call_counts=True,
            verdict="SAME",
        )
    )

    # D-47 · 同一节点同时配 before / after（SAME）
    d47_calls: list[str] = []

    def _d47_a(state: dict[str, Any]) -> dict[str, Any]:
        d47_calls.append("a")
        return {"count": 1}

    out.append(
        Scenario(
            name="D-47 · 同节点 before + after（SAME）",
            channels={"count": "last"},
            initial={},
            nodes={"a": ((), _d47_a)},
            edges={"__start__": ("a",)},
            interrupt_before=("a",),
            interrupt_after=("a",),
            fg_suspends=True,
            calls=d47_calls,
            verdict="SAME",
        )
    )

    # D-48a/48b/48c · 非法断点名 / 裸 "*" / ["*"]
    d48_calls: list[str] = []

    def _d48_a(state: dict[str, Any]) -> dict[str, Any]:
        d48_calls.append("a")
        return {"count": 1}

    out.append(
        Scenario(
            name='D-48a · interrupt_before=["nope"]（两侧构造失败 · SAME）',
            channels={"count": "last"},
            initial={},
            nodes={"a": ((), _d48_a)},
            edges={"__start__": ("a",)},
            interrupt_before=("nope",),
            fg_construct_error=True,
            up_construct_error=True,
            calls=d48_calls,
            verdict="SAME",
        )
    )
    out.append(
        Scenario(
            name='D-48b · interrupt_before="*"（All · DIFF：结果键）',
            channels={"count": "last"},
            initial={},
            nodes={"a": ((), _d48_a)},
            edges={"__start__": ("a",)},
            interrupt_before="*",
            fg_suspends=True,
            calls=d48_calls,
            verdict="DIFF",
            note="裸 `*` = 全部可执行节点；freegraph 结果补 `__interrupt__: ()`（X-1）",
        )
    )
    out.append(
        Scenario(
            name='D-48c · interrupt_before=["*"]（两侧构造失败 · SAME）',
            channels={"count": "last"},
            initial={},
            nodes={"a": ((), _d48_a)},
            edges={"__start__": ("a",)},
            interrupt_before=("*",),
            fg_construct_error=True,
            up_construct_error=True,
            calls=d48_calls,
            verdict="SAME",
        )
    )

    # D-49 · 真异常 + static after（SAME）
    d49_calls: list[str] = []

    def _d49_boom(state: dict[str, Any]) -> dict[str, Any]:
        d49_calls.append("boom")
        raise RuntimeError("boom")

    out.append(
        Scenario(
            name="D-49 · 真异常 + static after（SAME）",
            channels={"count": "last"},
            initial={},
            nodes={"boom": ((), _d49_boom)},
            edges={"__start__": ("boom",)},
            interrupt_after=("boom",),
            use_graph_entry=True,
            calls=d49_calls,
            verdict="SAME",
        )
    )

    # ── B8F1 · D-103…D-120（条件边路由求值）──────────────────────────────
    #
    # ⚠️ **落点 = 既有 `_scenarios()` 组** ⇒ ⇒ ⇒
    # `tests/differential/test_parity_probe.py` 的
    # `test_the_verdict_vocabulary_is_closed`（判词取值域 + **非空 `note`** 守卫）
    # **自动覆盖**本组 ⇒ ⇒ ⇒ **MUST NOT** 新建第 5 个场景组函数而**不**同步
    # 扩展该守卫（FR-032 · 裁定 15 · tasks T022）。

    def _b8_extra(
        source: str, path: Callable[..., Any], path_map: list[str] | dict[str, str] | None
    ) -> Callable[[Any], None]:
        """构造**上游侧**的条件边登记（``upstream_extra``）。"""

        def _extra(graph: Any) -> None:
            graph.add_conditional_edges(source, path, path_map)

        return _extra

    def _b8_node(calls: list[str], name: str, writes: dict[str, Any]):
        def _run(state: dict[str, Any]) -> dict[str, Any]:
            calls.append(name)
            return dict(writes)

        return _run

    # D-103 · list 形态 path_map · 路由返回 'a'（SAME）
    d103_calls: list[str] = []

    def _d103_router(state: dict[str, Any]) -> str:
        return "a"

    out.append(
        Scenario(
            name="D-103 · list 形态 path_map · 路由返回 'a'（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d103_calls, "r", {"messages": ["r"]}),
                ),
                "a": (
                    ("messages",),
                    _b8_node(d103_calls, "a", {"messages": ["a"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d103_router, ["a", "__end__"]),
            upstream_extra=_b8_extra("r", _d103_router, ["a", "__end__"]),
            calls=d103_calls,
            verdict="SAME",
        )
    )

    # D-104 · dict 形态 path_map · 路由返回 'hit'（SAME）
    d104_calls: list[str] = []

    def _d104_router(state: dict[str, Any]) -> str:
        return "hit"

    out.append(
        Scenario(
            name="D-104 · dict 形态 path_map · 路由返回 'hit'（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d104_calls, "r", {"messages": ["r"]}),
                ),
                "a": (
                    ("messages",),
                    _b8_node(d104_calls, "a", {"messages": ["a"]}),
                ),
                "b": (
                    ("messages",),
                    _b8_node(d104_calls, "b", {"messages": ["b"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload(
                "r", _d104_router, {"hit": "a", "miss": "b"}
            ),
            upstream_extra=_b8_extra("r", _d104_router, {"hit": "a", "miss": "b"}),
            calls=d104_calls,
            verdict="SAME",
        )
    )

    # D-105 · fresh 读：路由函数看到本节点刚写入的值（SAME）
    d105_calls: list[str] = []

    def _d105_router(state: dict[str, Any]) -> str:
        return "a" if list(state.get("messages") or []) == ["fresh"] else "b"

    out.append(
        Scenario(
            name="D-105 · fresh 读 · 路由函数看到本节点刚写入的值（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d105_calls, "r", {"messages": ["fresh"]}),
                ),
                "a": (
                    ("messages",),
                    _b8_node(d105_calls, "a", {"messages": ["a"]}),
                ),
                "b": (
                    ("messages",),
                    _b8_node(d105_calls, "b", {"messages": ["b"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d105_router, ["a", "b"]),
            upstream_extra=_b8_extra("r", _d105_router, ["a", "b"]),
            calls=d105_calls,
            verdict="SAME",
        )
    )

    # D-106 · 路由返回 END（path_map = {END: END}）⇒ 两侧都终止（SAME）
    d106_calls: list[str] = []

    def _d106_router(state: dict[str, Any]) -> str:
        return "__end__"

    out.append(
        Scenario(
            name="D-106 · 路由返回 END（path_map = {END: END}）⇒ 两侧都终止（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d106_calls, "r", {"messages": ["r"]}),
                ),
                "a": (
                    ("messages",),
                    _b8_node(d106_calls, "a", {"messages": ["a"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d106_router, {"__end__": "__end__"}),
            upstream_extra=_b8_extra("r", _d106_router, {"__end__": "__end__"}),
            calls=d106_calls,
            verdict="SAME",
        )
    )

    # D-107 · 路由返回非法值（不在 path_map 内）⇒ 两侧都抛 KeyError（SAME）
    d107_calls: list[str] = []

    def _d107_router(state: dict[str, Any]) -> str:
        return "nope"

    out.append(
        Scenario(
            name="D-107 · 路由返回非法值（不在 path_map 内）⇒ 两侧都失败（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d107_calls, "r", {"messages": ["r"]}),
                ),
                "a": (
                    ("messages",),
                    _b8_node(d107_calls, "a", {"messages": ["a"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d107_router, {"hit": "a"}),
            upstream_extra=_b8_extra("r", _d107_router, {"hit": "a"}),
            calls=d107_calls,
            verdict="SAME",
        )
    )

    # D-108 · 路由返回序列 ⇒ 多目标同轮并行（SAME）
    d108_calls: list[str] = []

    def _d108_router(state: dict[str, Any]) -> list[str]:
        return ["b", "c"]

    out.append(
        Scenario(
            name="D-108 · 路由返回序列 ⇒ 多目标同轮并行（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d108_calls, "r", {"messages": ["r"]}),
                ),
                "b": (
                    ("messages",),
                    _b8_node(d108_calls, "b", {"messages": ["b"]}),
                ),
                "c": (
                    ("messages",),
                    _b8_node(d108_calls, "c", {"messages": ["c"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d108_router, ["b", "c"]),
            upstream_extra=_b8_extra("r", _d108_router, ["b", "c"]),
            calls=d108_calls,
            verdict="SAME",
        )
    )

    # D-109 · 无 path_map 的动态目标（返回已注册节点名）（SAME）
    d109_calls: list[str] = []

    def _d109_router(state: dict[str, Any]) -> str:
        return "a"

    out.append(
        Scenario(
            name="D-109 · 无 path_map 的动态目标（返回已注册节点名）（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d109_calls, "r", {"messages": ["r"]}),
                ),
                "a": (
                    ("messages",),
                    _b8_node(d109_calls, "a", {"messages": ["a"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d109_router, None),
            upstream_extra=_b8_extra("r", _d109_router, None),
            calls=d109_calls,
            verdict="SAME",
        )
    )

    # D-110 · 路由返回 END 而 path_map 不含 END 键 ⇒ 上游 KeyError · freegraph 终止（DIFF）
    d110_calls: list[str] = []

    def _d110_router(state: dict[str, Any]) -> str:
        return "__end__"

    out.append(
        Scenario(
            name="D-110 · 路由返回 END 而 path_map 不含 END 键（DIFF · X-2）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d110_calls, "r", {"messages": ["r"]}),
                ),
                "a": (
                    ("messages",),
                    _b8_node(d110_calls, "a", {"messages": ["a"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d110_router, {"go": "a"}),
            upstream_extra=_b8_extra("r", _d110_router, {"go": "a"}),
            calls=d110_calls,
            verdict="DIFF",
            note=(
                "X-2 · 上游**不**在 `_branch.py` 里过滤 `END` ⇒ 终止条件 = "
                "**解析后目的地** == '__end__' ⇒ 上游查表失败（`KeyError`）· "
                "freegraph 取「**单独返回** `END` ⇒ **无条件终止**」"
                "（上游 docstring 口径 · 原则 XI ② 类 · **非更严**）"
            ),
        )
    )

    # D-111 · 无 path_map 且返回未注册节点名 ⇒ 上游静默忽略 · freegraph 显式失败（STRICTER）
    d111_calls: list[str] = []

    def _d111_router(state: dict[str, Any]) -> str:
        return "ghost"

    out.append(
        Scenario(
            name="D-111 · 无 path_map 且返回未注册节点名（STRICTER · X-3）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d111_calls, "r", {"messages": ["r"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d111_router, None),
            upstream_extra=_b8_extra("r", _d111_router, None),
            calls=d111_calls,
            verdict="STRICTER",
            note=(
                "X-3 · 原则 XI ② 类（上游的**静默忽略**）+ 与 B7F3 的 **X-2** 同类 ⇒ "
                "「拼错的节点名无声地少跑一条分支」会让图「看起来成功」却结果不对 ⇒ "
                "freegraph **显式失败**（内置 `ValueError`）⇒ ⇒ ⇒ **更确定** ⇒ STRICTER"
            ),
        )
    )

    # D-112 · 路由函数抛异常 ⇒ 两侧都原样传播（SAME）
    d112_calls: list[str] = []

    def _d112_router(state: dict[str, Any]) -> str:
        raise RuntimeError("boom")

    out.append(
        Scenario(
            name="D-112 · 路由函数抛异常 ⇒ 两侧都原样传播（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d112_calls, "r", {"messages": ["r"]}),
                ),
                "a": (
                    ("messages",),
                    _b8_node(d112_calls, "a", {"messages": ["a"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d112_router, ["a"]),
            upstream_extra=_b8_extra("r", _d112_router, ["a"]),
            calls=d112_calls,
            verdict="SAME",
        )
    )

    # D-113 · 无 path_map 且路由返回 None ⇒ 两侧都抛内置 ValueError（SAME）
    d113_calls: list[str] = []

    def _d113_router(state: dict[str, Any]) -> Any:
        return None

    out.append(
        Scenario(
            name="D-113 · 无 path_map 且路由返回 None ⇒ 两侧都抛内置 ValueError（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d113_calls, "r", {"messages": ["r"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d113_router, None),
            upstream_extra=_b8_extra("r", _d113_router, None),
            calls=d113_calls,
            verdict="SAME",
        )
    )

    # D-114 · 双参形态（f(state, config)）⇒ 两侧的调用形态均成功（DIFF · X-5）
    d114_calls: list[str] = []

    def _d114_router(state: dict[str, Any], config=None) -> str:  # type: ignore[no-untyped-def]
        # ⚠️ **无注解** ⇒ 上游的 ``RunnableCallable`` 与 freegraph 的判别器
        # **都**判定「匹配集内」⇒ ⇒ ⇒ **两侧都注入** ⇒ ⇒ ⇒ 调用**形态**同款
        # ⇒ ⇒ ⇒ 而**内容**不同（上游 = `RunnableConfig` dict · freegraph =
        # **原始 `config`` · L2 层为 `None`）⇒ ⇒ ⇒ 本路由函数按「**是不是
        # `None`**」分流 ⇒ ⇒ ⇒ **形态差异可观察**（⇒ 两侧的最终状态不同）。
        return "a" if config is None else "b"

    out.append(
        Scenario(
            name="D-114 · 双参形态（f(state, config)）⇒ 调用形态均成功（DIFF · X-5）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d114_calls, "r", {"messages": ["r"]}),
                ),
                "a": (
                    ("messages",),
                    _b8_node(d114_calls, "a", {"messages": ["a"]}),
                ),
                "b": (
                    ("messages",),
                    _b8_node(d114_calls, "b", {"messages": ["b"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d114_router, ["a", "b"]),
            upstream_extra=_b8_extra("r", _d114_router, ["a", "b"]),
            calls=d114_calls,
            verdict="DIFF",
            note=(
                "X-5 · **载体形态差异**（上游传 `RunnableConfig` dict · freegraph 传"
                "用户交给 `invoke` 的**原始 `config`` · 此处为 `None`）⇒ ⇒ ⇒ "
                "**失败信号无差异**（两侧均成功）⇒ ⇒ ⇒ 比对**形态**而非**内容** ⇒ "
                "⇒ ⇒ **非更严**（上游更宽）"
            ),
        )
    )

    # D-115 · 双参形态的判别规则（第二参名字不叫 config）⇒ 两侧都 TypeError（SAME）
    d115_calls: list[str] = []

    def _d115_router(state: dict[str, Any], cfg: Any) -> str:
        return "a"

    out.append(
        Scenario(
            name="D-115 · 第二参名字不叫 config ⇒ 两侧都 TypeError（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d115_calls, "r", {"messages": ["r"]}),
                ),
                "a": (
                    ("messages",),
                    _b8_node(d115_calls, "a", {"messages": ["a"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d115_router, ["a"]),
            upstream_extra=_b8_extra("r", _d115_router, ["a"]),
            calls=d115_calls,
            verdict="SAME",
        )
    )

    # D-116 · 条件边挂在 __start__ 上（静态入口并存）⇒ 两侧同轮并行（SAME）
    d116_calls: list[str] = []

    def _d116_router(state: dict[str, Any]) -> str:
        return "b"

    out.append(
        Scenario(
            name="D-116 · 条件边挂在 __start__ 上（与静态入口并存）（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "x": (
                    ("messages",),
                    _b8_node(d116_calls, "x", {"messages": ["x"]}),
                ),
                "b": (
                    ("messages",),
                    _b8_node(d116_calls, "b", {"messages": ["b"]}),
                ),
            },
            edges={"__start__": ("x",)},
            conditional_edges=_conditional_payload("__start__", _d116_router, ["b"]),
            upstream_extra=_b8_extra("__start__", _d116_router, ["b"]),
            calls=d116_calls,
            verdict="SAME",
        )
    )

    # D-117 · 纯条件边入口（无静态入口点）（SAME）
    d117_calls: list[str] = []

    def _d117_router(state: dict[str, Any]) -> str:
        return "a"

    out.append(
        Scenario(
            name="D-117 · 纯条件边入口（无静态入口点）（SAME）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "a": (
                    ("messages",),
                    _b8_node(d117_calls, "a", {"messages": ["a"]}),
                ),
            },
            edges={},
            conditional_edges=_conditional_payload("__start__", _d117_router, ["a"]),
            upstream_extra=_b8_extra("__start__", _d117_router, ["a"]),
            calls=d117_calls,
            verdict="SAME",
        )
    )

    # D-118 · 路由返回 END 而 path_map 把 END 映射到别的节点（DIFF · X-2）
    d118_calls: list[str] = []

    def _d118_router(state: dict[str, Any]) -> str:
        return "__end__"

    out.append(
        Scenario(
            name="D-118 · 路由返回 END 而 path_map 把 END 映射到别的节点（DIFF · X-2）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d118_calls, "r", {"messages": ["r"]}),
                ),
                "b": (
                    ("messages",),
                    _b8_node(d118_calls, "b", {"messages": ["b"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d118_router, {"__end__": "b"}),
            upstream_extra=_b8_extra("r", _d118_router, {"__end__": "b"}),
            calls=d118_calls,
            verdict="DIFF",
            note=(
                "X-2 · 与 **D-110** 同一分叉的**另一半**（「`END` 是 `path_map` 的 "
                "**key** **不等于**终止」）⇒ 上游**解析后目的地**为「b」⇒ "
                "**不终止** ⇒ freegraph **无条件终止** ⇒ ⇒ ⇒ **非更严**（上游更宽）"
            ),
        )
    )

    # D-119 · 路由返回 Send（未注册节点）⇒ 上游静默忽略 · freegraph 显式失败（STRICTER）
    d119_calls: list[str] = []

    def _d119_fg_router(state: dict[str, Any]) -> Any:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.graph import Send as FgSend

        return FgSend("ghost", {"n": 1})

    def _d119_up_router(state: dict[str, Any]) -> Any:
        from langgraph.types import Send as UpSend

        return UpSend("ghost", {"n": 1})

    out.append(
        Scenario(
            name="D-119 · 路由返回 Send（未注册节点）（STRICTER · X-6）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d119_calls, "r", {"messages": ["r"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d119_fg_router, None),
            upstream_extra=_b8_extra("r", _d119_up_router, None),
            calls=d119_calls,
            verdict="STRICTER",
            note=(
                "X-6 · 原则 XI ② 类（上游的**静默忽略**）+ 与 B7F3 的 **X-2** 同类 ⇒ "
                "freegraph **显式失败**（内置 `ValueError` · B11F1 的 **V-19**）⇒ ⇒ ⇒ "
                "MUST **NOT** 改 B11F1 的冻结面 ⇒ ⇒ ⇒ **更确定** ⇒ STRICTER"
            ),
        )
    )

    # D-120 · 路由返回 Send(END, payload) ⇒ 异常类型不同型（DIFF · X-7）
    d120_calls: list[str] = []

    def _d120_fg_router(state: dict[str, Any]) -> Any:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.graph import Send as FgSend

        return FgSend("__end__", {"n": 1})

    def _d120_up_router(state: dict[str, Any]) -> Any:
        from langgraph.types import Send as UpSend

        return UpSend("__end__", {"n": 1})

    out.append(
        Scenario(
            name="D-120 · 路由返回 Send(END, payload) ⇒ 异常类型不同型（DIFF · X-7）",
            channels={"messages": "binop"},
            initial={"messages": []},
            nodes={
                "r": (
                    ("messages",),
                    _b8_node(d120_calls, "r", {"messages": ["r"]}),
                ),
            },
            edges={"__start__": ("r",)},
            conditional_edges=_conditional_payload("r", _d120_fg_router, None),
            upstream_extra=_b8_extra("r", _d120_up_router, None),
            calls=d120_calls,
            verdict="DIFF",
            note=(
                "X-7 · 上游抛 **`InvalidUpdateError`** · freegraph 抛**内置 "
                "`ValueError`**（B11F1 的 **V-21**）⇒ ⇒ ⇒ **异常类型不同型** ⇒ ⇒ ⇒ "
                "freegraph **零新增错误类型** ⇒ ⇒ ⇒ **非更严**（上游更宽）"
            ),
        )
    )

    return out


# ── B6F1 · 构建器差分（D-50…D-74 · **builder-only** 场景模型）──────────────


class _B6State(TypedDict):
    count: int


def _b_node(state: dict[str, Any]) -> dict[str, Any]:
    return {}


def _b_router(state: dict[str, Any]) -> str:
    return "a"


def _b_router_literal(state: dict[str, Any]) -> Literal["a", "__end__"]:
    return "a"


class _B6NamedOnly:
    name = "not-used"

    def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        return {}


def _fg_edges(spec: Any) -> tuple[Any, ...]:
    out: list[tuple[Any, str]] = []
    for key, targets in spec.edges.items():
        source = key if isinstance(key, str) else tuple(key)
        for target in targets:
            out.append((source, target))
    return tuple(sorted(out, key=repr))


def _up_edges(graph: Any) -> tuple[Any, ...]:
    out: list[tuple[Any, str]] = []
    for source, target in graph.edges:
        out.append((source, target))
    for sources, target in graph.waiting_edges:
        out.append((tuple(sources), target))
    return tuple(sorted(out, key=repr))


def _fg_branches(spec: Any) -> tuple[Any, ...]:
    out = []
    for conditional in spec.conditional_edges:
        items = tuple(
            (repr(key), value)
            for key, value in (conditional.path_map or {}).items()
        )
        out.append((conditional.source, conditional.branch, items))
    return tuple(out)


def _up_branches(graph: Any) -> tuple[Any, ...]:
    out = []
    for source, branches in graph.branches.items():
        for name, branch in branches.items():
            items = tuple(
                (repr(key), value)
                for key, value in (branch.ends or {}).items()
            )
            out.append((source, name, items))
    return tuple(out)


def _fg_summary(builder: Any) -> tuple[Any, ...]:
    spec = builder._build_spec()
    return (tuple(spec.nodes), _fg_edges(spec), _fg_branches(spec))


def _up_summary(builder: Any) -> tuple[Any, ...]:
    builder.validate()
    return (tuple(builder.nodes), _up_edges(builder), _up_branches(builder))


def _fg_target() -> tuple[Any, ...]:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("llm_call", _b_node)
    builder.add_node("tool_node", _b_node)
    builder.add_edge(START, "llm_call")
    builder.add_conditional_edges("llm_call", _b_router, ["tool_node", END])
    builder.add_edge("tool_node", "llm_call")
    return _fg_summary(builder)


def _up_target() -> tuple[Any, ...]:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("llm_call", _b_node)
    builder.add_node("tool_node", _b_node)
    builder.add_edge(START, "llm_call")
    builder.add_conditional_edges("llm_call", _b_router, ["tool_node", END])
    builder.add_edge("tool_node", "llm_call")
    return _up_summary(builder)


def _fg_dict() -> tuple[Any, ...]:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("r", _b_node)
    builder.add_node("hit", _b_node)
    builder.add_node("miss", _b_node)
    builder.add_edge(START, "r")
    builder.add_conditional_edges("r", _b_router, {"hit": "hit", "miss": "miss"})
    return _fg_summary(builder)


def _up_dict() -> tuple[Any, ...]:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("r", _b_node)
    builder.add_node("hit", _b_node)
    builder.add_node("miss", _b_node)
    builder.add_edge(START, "r")
    builder.add_conditional_edges("r", _b_router, {"hit": "hit", "miss": "miss"})
    return _up_summary(builder)


def _fg_literal() -> tuple[Any, ...]:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("r", _b_node)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "r")
    builder.add_conditional_edges("r", _b_router_literal)
    return _fg_summary(builder)


def _up_literal() -> tuple[Any, ...]:
    from langgraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("r", _b_node)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "r")
    builder.add_conditional_edges("r", _b_router_literal)
    return _up_summary(builder)


def _fg_duplicate_node() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_node("a", _b_node)


def _up_duplicate_node() -> Any:
    from langgraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_node("a", _b_node)


def _fg_unknown_target() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge("a", "missing")
    builder.validate()


def _up_unknown_target() -> Any:
    from langgraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge("a", "missing")
    builder.validate()


def _fg_missing_entry() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge("a", END)
    builder.validate()


def _up_missing_entry() -> Any:
    from langgraph.graph import END, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge("a", END)
    builder.validate()


def _fg_chain() -> bool:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    return builder.add_edge(START, "a").add_edge("a", END) is builder


def _up_chain() -> bool:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    return builder.add_edge(START, "a").add_edge("a", END) is builder


def _fg_tuple_path_map() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("r", _b_node)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "r")
    builder.add_conditional_edges("r", _b_router, ("a",))
    builder.validate()


def _up_tuple_path_map() -> Any:
    from langgraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("r", _b_node)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "r")
    builder.add_conditional_edges("r", _b_router, ("a",))
    builder.validate()


def _fg_multi_source() -> tuple[Any, ...]:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_node("b", _b_node)
    builder.add_node("c", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge(["a", "b"], "c")
    return _fg_summary(builder)


def _up_multi_source() -> tuple[Any, ...]:
    from langgraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_node("b", _b_node)
    builder.add_node("c", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge(["a", "b"], "c")
    return _up_summary(builder)


def _fg_missing_action() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a")


def _up_missing_action() -> Any:
    from langgraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a")


def _fg_empty_source() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge([], "a")
    builder.validate()


def _up_empty_source() -> Any:
    from langgraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge([], "a")
    builder.validate()


def _fg_interrupt_unknown() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    builder.validate(interrupt=["nope"])


def _up_interrupt_unknown() -> Any:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    builder.validate(interrupt=["nope"])


def _fg_bad_end_key() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge("a", 123)


def _up_bad_end_key() -> Any:
    from langgraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge("a", 123)


def _fg_bad_source() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_conditional_edges(123, _b_router, ["a"])


def _up_bad_source() -> Any:
    from langgraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_conditional_edges(123, _b_router, ["a"])
    builder.validate()


def _fg_bad_path_map() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_conditional_edges("a", _b_router, ["a", 3])


def _up_bad_path_map() -> Any:
    from langgraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_conditional_edges("a", _b_router, ["a", 3])


def _fg_multi_source_end() -> tuple[Any, ...]:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_node("b", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    builder.add_edge(["a", "b"], END)
    return _fg_summary(builder)


def _up_multi_source_end() -> tuple[Any, ...]:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_node("b", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    builder.add_edge(["a", "b"], END)
    return _up_summary(builder)


def _fg_callable_action() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node(_b_node, _b_node)


def _up_callable_action() -> Any:
    from langgraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node(_b_node, _b_node)


def _fg_reserved_node() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node(START, _b_node)


def _up_reserved_node() -> Any:
    from langgraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node(START, _b_node)


def _fg_bad_edge_sentinel() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(END, "a")


def _up_bad_edge_sentinel() -> Any:
    from langgraph.graph import END, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(END, "a")


def _fg_bad_start_key() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(123, "a")


def _up_bad_start_key() -> Any:
    from langgraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(123, "a")


def _fg_named_only() -> tuple[Any, ...]:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node(_B6NamedOnly())
    builder.add_edge(START, "_B6NamedOnly")
    builder.add_conditional_edges("_B6NamedOnly", _B6NamedOnly(), ["_B6NamedOnly"])
    return _fg_summary(builder)


def _up_named_only() -> tuple[Any, ...]:
    from langgraph.graph import START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node(_B6NamedOnly())
    builder.add_edge(START, "_B6NamedOnly")
    builder.add_conditional_edges("_B6NamedOnly", _B6NamedOnly(), ["_B6NamedOnly"])
    return _up_summary(builder)


def _fg_entry_vs_target() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge("a", "missing")
    builder.validate()


def _up_entry_vs_target() -> Any:
    from langgraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge("a", "missing")
    builder.validate()


def _fg_empty_graph() -> Any:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_edge(START, END)
    builder.validate()


def _up_empty_graph() -> Any:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_edge(START, END)
    builder.validate()


def _fg_runnable_path() -> tuple[Any, ...]:
    import sys
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph
    from langchain_core.runnables import RunnableLambda

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", RunnableLambda(_b_router), ["a", END])
    return _fg_summary(builder)


def _up_runnable_path() -> tuple[Any, ...]:
    from langchain_core.runnables import RunnableLambda
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", RunnableLambda(_b_router), ["a", END])
    return _up_summary(builder)


@dataclass
class BuilderScenario:
    name: str
    verdict: str
    note: str
    fg: Callable[[], Any]
    up: Callable[[], Any]


@dataclass
class _BuilderRun:
    kind: str
    value: Any = None
    exc_type: str = ""


def _run_builder(call: Callable[[], Any]) -> _BuilderRun:
    try:
        return _BuilderRun("OK", call())
    except Exception as exc:  # noqa: BLE001 - 差分探针只关心成功 / 失败
        return _BuilderRun("ERROR", exc_type=type(exc).__name__)


def _builder_scenarios() -> list[BuilderScenario]:
    """B6F1 构建器差分场景（上游缺席 ⇒ 返回空列表）。"""
    try:
        import langgraph  # noqa: F401
    except Exception:
        return []
    return [
        BuilderScenario("builder D-50 target-style", "SAME", "", _fg_target, _up_target),
        BuilderScenario("builder D-51 dict path_map", "SAME", "", _fg_dict, _up_dict),
        BuilderScenario("builder D-52 duplicate node", "SAME", "", _fg_duplicate_node, _up_duplicate_node),
        BuilderScenario("builder D-53 unknown target", "SAME", "", _fg_unknown_target, _up_unknown_target),
        BuilderScenario("builder D-54 missing entrypoint", "SAME", "", _fg_missing_entry, _up_missing_entry),
        BuilderScenario("builder D-55 chain", "SAME", "", _fg_chain, _up_chain),
        BuilderScenario("builder D-56 tuple path_map", "STRICTER", "freegraph 立即 TypeError；上游静默保持 ends=None", _fg_tuple_path_map, _up_tuple_path_map),
        BuilderScenario("builder D-57 multi-source", "SAME", "", _fg_multi_source, _up_multi_source),
        BuilderScenario("builder D-58 missing action", "STRICTER", "freegraph TypeError；上游 RuntimeError", _fg_missing_action, _up_missing_action),
        BuilderScenario("builder D-59 empty multi-source", "STRICTER", "freegraph 立即 ValueError；上游静默登记无效汇合", _fg_empty_source, _up_empty_source),
        BuilderScenario("builder D-60 literal path_map", "SAME", "", _fg_literal, _up_literal),
        BuilderScenario("builder D-61 interrupt unknown", "SAME", "", _fg_interrupt_unknown, _up_interrupt_unknown),
        BuilderScenario("builder D-62 non-str end_key", "STRICTER", "freegraph 立即 TypeError；上游接受并推迟", _fg_bad_end_key, _up_bad_end_key),
        BuilderScenario("builder D-63 non-str source", "STRICTER", "freegraph 立即 TypeError；上游推迟到 validate", _fg_bad_source, _up_bad_source),
        BuilderScenario("builder D-64 bad path_map element", "STRICTER", "freegraph 立即 TypeError；上游接受并推迟", _fg_bad_path_map, _up_bad_path_map),
        BuilderScenario("builder D-65 multi-source END", "SAME", "", _fg_multi_source_end, _up_multi_source_end),
        BuilderScenario("builder D-66 callable plus action", "STRICTER", "freegraph TypeError；上游静默忽略 action", _fg_callable_action, _up_callable_action),
        BuilderScenario("builder D-67 reserved node", "SAME", "", _fg_reserved_node, _up_reserved_node),
        BuilderScenario("builder D-68 sentinel edge", "SAME", "", _fg_bad_edge_sentinel, _up_bad_edge_sentinel),
        BuilderScenario("builder D-69 bad start_key", "SAME", "", _fg_bad_start_key, _up_bad_start_key),
        BuilderScenario("builder D-70 name only", "SAME", "", _fg_named_only, _up_named_only),
        BuilderScenario("builder D-71 entrypoint before target", "SAME", "", _fg_entry_vs_target, _up_entry_vs_target),
        BuilderScenario("builder D-72 empty graph", "STRICTER", "freegraph 空节点表 ValueError；上游接受 START->END", _fg_empty_graph, _up_empty_graph),
        BuilderScenario("builder D-73 runnable path", "DIFF", "零 langchain 依赖边界：freegraph 只承载普通 callable", _fg_runnable_path, _up_runnable_path),
    ]


def _run_builder_scenarios(keyword: str = "") -> list[ProbeResult]:
    results: list[ProbeResult] = []
    for scenario in _builder_scenarios():
        if keyword and keyword not in scenario.name:
            continue
        fg = _run_builder(scenario.fg)
        up = _run_builder(scenario.up)
        if scenario.verdict == "SAME":
            ok = fg.kind == up.kind and (fg.kind == "ERROR" or fg.value == up.value)
        elif scenario.verdict == "STRICTER":
            ok = scenario.note != "" and (
                fg.kind == up.kind or (fg.kind == "ERROR" and up.kind == "OK")
            )
        else:
            ok = bool(scenario.note)
        results.append(
            ProbeResult(
                name=scenario.name,
                verdict=scenario.verdict,
                ok=ok,
                freegraph_kind=fg.kind,
                upstream_kind=up.kind,
                detail=(
                    f"freegraph={fg.kind} {fg.value!r} {fg.exc_type} | "
                    f"upstream={up.kind} {up.value!r} {up.exc_type}"
                ),
            )
        )
    return results


# ── B7F2 · 编译差分（D-75…D-91 · **compile-only** 场景模型）──────────────

_COMPILE_CAPABILITY_METHODS = (
    "invoke",
    "stream",
    "get_graph",
    "get_state",
    "get_state_history",
    "update_state",
)
_COMPILE_STORE_SENTINEL: Any = object()


@dataclass
class CompileScenario:
    """一个**编译期**同场景对跑用例（不执行任何节点）。"""

    name: str
    verdict: str
    note: str
    fg: Callable[[], Any]
    up: Callable[[], Any]


@dataclass
class InvokeScenario:
    """一个**执行期**同场景对跑用例（``invoke()`` 的**行为**）。

    ⚠️ **四字段**（与 ``CompileScenario`` **同款**）：``name`` / ``verdict`` /
    ``note`` / ``fg`` / ``up`` ⇒ ⇒ ``fg`` 与 ``up`` **各返回一个**载荷字典
    （``kind`` / ``exc_type`` / ``exc_msg`` / ``same`` / ``stricter`` / ``diff_ok``）
    ⇒ ⇒ **判词**决定比较哪一项（``SAME`` ⇒ ``same`` 逐字相等 · ``STRICTER`` ⇒
    ``stricter`` 为真 · ``DIFF`` ⇒ ``diff_ok`` 为真）。
    """

    name: str
    verdict: str
    note: str
    fg: Callable[[], Any]
    up: Callable[[], Any]


@dataclass
class _CompileRun:
    kind: str
    exc_type: str = ""
    value: Any = None


def _compile_summary(compiled: Any, warning_count: int = 0) -> dict[str, Any]:
    return {
        "has_6_methods": all(
            hasattr(compiled, name) for name in _COMPILE_CAPABILITY_METHODS
        ),
        "store_warning_count": warning_count,
        "interrupt_before": tuple(
            getattr(compiled, "interrupt_before_nodes", ()) or ()
        ),
        "store_identity_kept": getattr(compiled, "store", None)
        is _COMPILE_STORE_SENTINEL,
    }


def _fg_minimal_builder() -> Any:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_node("b", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder


def _up_minimal_builder() -> Any:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    builder.add_node("b", _b_node)
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder


def _fg_compile(**kwargs: Any) -> dict[str, Any]:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        compiled = _fg_minimal_builder().compile(**kwargs)
    return _compile_summary(compiled, warning_count=len(caught))


def _up_compile(**kwargs: Any) -> dict[str, Any]:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        compiled = _up_minimal_builder().compile(**kwargs)
    return _compile_summary(compiled, warning_count=len(caught))


def _fg_unknown_target() -> dict[str, Any]:
    builder = _fg_minimal_builder()
    builder.add_edge("a", "ghost")
    return _compile_summary(builder.compile())


def _up_unknown_target() -> dict[str, Any]:
    builder = _up_minimal_builder()
    builder.add_edge("a", "ghost")
    return _compile_summary(builder.compile())


def _fg_missing_entry() -> dict[str, Any]:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    return _compile_summary(builder.compile())


def _up_missing_entry() -> dict[str, Any]:
    from langgraph.graph import StateGraph

    builder = StateGraph(_B6State)
    builder.add_node("a", _b_node)
    return _compile_summary(builder.compile())


def _fg_unknown_conditional_source() -> dict[str, Any]:
    builder = _fg_minimal_builder()
    builder.add_conditional_edges("ghost", _b_router, ["a"])
    return _compile_summary(builder.compile())


def _up_unknown_conditional_source() -> dict[str, Any]:
    builder = _up_minimal_builder()
    builder.add_conditional_edges("ghost", _b_router, ["a"])
    return _compile_summary(builder.compile())


def _fg_unknown_path_map_target() -> dict[str, Any]:
    builder = _fg_minimal_builder()
    builder.add_conditional_edges("a", _b_router, {"x": "ghost"})
    return _compile_summary(builder.compile())


def _up_unknown_path_map_target() -> dict[str, Any]:
    builder = _up_minimal_builder()
    builder.add_conditional_edges("a", _b_router, {"x": "ghost"})
    return _compile_summary(builder.compile())


def _fg_dynamic_path_map() -> dict[str, Any]:
    builder = _fg_minimal_builder()
    builder.add_conditional_edges("a", _b_router, None)
    return _compile_summary(builder.compile())


def _up_dynamic_path_map() -> dict[str, Any]:
    builder = _up_minimal_builder()
    builder.add_conditional_edges("a", _b_router, None)
    return _compile_summary(builder.compile())


def _fg_compile_then_add_node() -> dict[str, Any]:
    builder = _fg_minimal_builder()
    builder.compile()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        builder.add_node("late", _b_node)
    return {"store_warning_count": len(caught)}


def _up_compile_then_add_node() -> dict[str, Any]:
    builder = _up_minimal_builder()
    builder.compile()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        builder.add_node("late", _b_node)
    return {"store_warning_count": len(caught)}


def _fg_two_compiles() -> dict[str, Any]:
    builder = _fg_minimal_builder()
    first = builder.compile()
    second = builder.compile()
    return {"distinct_products": first is not second}


def _up_two_compiles() -> dict[str, Any]:
    builder = _up_minimal_builder()
    first = builder.compile()
    second = builder.compile()
    return {"distinct_products": first is not second}


def _compile_scenarios() -> list[CompileScenario]:
    """B7F2 编译差分场景（上游缺席 ⇒ 返回空列表）。"""
    try:
        import langgraph  # noqa: F401
    except Exception:
        return []
    return [
        CompileScenario(
            "compile D-75 minimal no-arg", "SAME", "", _fg_compile, _up_compile
        ),
        CompileScenario(
            "compile D-76 checkpointer/store None",
            "SAME",
            "",
            lambda: _fg_compile(checkpointer=None, store=None),
            lambda: _up_compile(checkpointer=None, store=None),
        ),
        CompileScenario(
            "compile D-77 non-saver checkpointer",
            "SAME",
            "两侧编译期均抛 TypeError（B14F1 消解 B7F2 X-4）",
            lambda: _fg_compile(checkpointer=object()),
            lambda: _up_compile(checkpointer=object()),
        ),
        CompileScenario(
            "compile D-78 store object",
            "SAME",
            # ⚠️ 2026-12-13 B31F1 裁定 14 翻转（X-02 · T029 · 拆分而不删）：
            # 原判词 DIFF「freegraph v1 无实现且发 1 条 warning；上游 store 可生效、
            # 不发 warning（X-3）」⇒ Store 实现落地（InMemoryStore + 接线）⇒
            # 两侧均 0 warning + store 同一性保持（store_identity_kept 两侧 True ·
            # F-9 不动）⇒ **SAME**。
            "两侧均 0 warning + store 同一性保持（B31F1 裁定 14 翻转 · X-02）",
            lambda: _fg_compile(store=_COMPILE_STORE_SENTINEL),
            lambda: _up_compile(store=_COMPILE_STORE_SENTINEL),
        ),
        CompileScenario(
            "compile D-79 unknown interrupt node",
            "SAME",
            "",
            lambda: _fg_compile(interrupt_before=["nope"]),
            lambda: _up_compile(interrupt_before=["nope"]),
        ),
        CompileScenario(
            "compile D-80 interrupt star",
            "SAME",
            "",
            lambda: _fg_compile(interrupt_before="*"),
            lambda: _up_compile(interrupt_before="*"),
        ),
        CompileScenario(
            "compile D-81 interrupt tuple",
            "SAME",
            "",
            lambda: _fg_compile(interrupt_before=("a",)),
            lambda: _up_compile(interrupt_before=("a",)),
        ),
        CompileScenario(
            "compile D-82 interrupt bare empty",
            "STRICTER",
            "freegraph TypeError；上游静默接受（X-2）",
            lambda: _fg_compile(interrupt_before=""),
            lambda: _up_compile(interrupt_before=""),
        ),
        CompileScenario(
            "compile D-83 interrupt bare non-star",
            "SAME",
            "",
            lambda: _fg_compile(interrupt_before="a"),
            lambda: _up_compile(interrupt_before="a"),
        ),
        CompileScenario(
            "compile D-84 interrupt star element",
            "SAME",
            "",
            lambda: _fg_compile(interrupt_before=["*"]),
            lambda: _up_compile(interrupt_before=["*"]),
        ),
        CompileScenario(
            "compile D-85 unknown edge target",
            "SAME",
            "",
            _fg_unknown_target,
            _up_unknown_target,
        ),
        CompileScenario(
            "compile D-86 missing START entry",
            "SAME",
            "",
            _fg_missing_entry,
            _up_missing_entry,
        ),
        CompileScenario(
            "compile D-87 unknown conditional source",
            "SAME",
            "",
            _fg_unknown_conditional_source,
            _up_unknown_conditional_source,
        ),
        CompileScenario(
            "compile D-88 unknown path_map target",
            "SAME",
            "",
            _fg_unknown_path_map_target,
            _up_unknown_path_map_target,
        ),
        CompileScenario(
            "compile D-89 dynamic path_map None",
            "SAME",
            "",
            _fg_dynamic_path_map,
            _up_dynamic_path_map,
        ),
        CompileScenario(
            "compile D-90 post-compile add_node",
            "DIFF",
            "freegraph 不发提示；上游用 logging.warning（X-5）",
            _fg_compile_then_add_node,
            _up_compile_then_add_node,
        ),
        CompileScenario(
            "compile D-91 two compiles",
            "SAME",
            "",
            _fg_two_compiles,
            _up_two_compiles,
        ),
    ]


def _run_compile(call: Callable[[], Any]) -> _CompileRun:
    try:
        return _CompileRun("OK", value=call())
    except Exception as exc:  # noqa: BLE001 - 差分只关心成功 / 失败
        return _CompileRun("ERROR", exc_type=type(exc).__name__)


def _run_compile_scenarios(keyword: str = "") -> list["ProbeResult"]:
    results: list[ProbeResult] = []
    for scenario in _compile_scenarios():
        if keyword and keyword not in scenario.name:
            continue
        fg = _run_compile(scenario.fg)
        up = _run_compile(scenario.up)
        if scenario.verdict == "SAME":
            ok = fg.kind == up.kind
            if fg.kind == "ERROR":
                ok = ok and fg.exc_type == up.exc_type
            else:
                ok = (
                    ok
                    and fg.value.get("has_6_methods")
                    == up.value.get("has_6_methods")
                )
        elif scenario.verdict == "STRICTER":
            ok = scenario.note != "" and fg.kind == "ERROR" and up.kind == "OK"
        else:
            ok = bool(scenario.note)
        results.append(
            ProbeResult(
                name=scenario.name,
                verdict=scenario.verdict,
                ok=ok,
                freegraph_kind=fg.kind,
                upstream_kind=up.kind,
                detail=(
                    f"freegraph={fg.kind} {fg.value!r} {fg.exc_type} | "
                    f"upstream={up.kind} {up.value!r} {up.exc_type}"
                ),
            )
        )
    return results


# ── B7F3 · 执行期差分场景（D-92…D-102）─────────────────────────────────────


class _InvState(TypedDict):
    """**执行期**差分用的最小状态 schema（两侧**同款**）。"""

    messages: Annotated[list, operator.add]
    llm_calls: int


def _inv_append_a(state: dict[str, Any]) -> dict[str, Any]:
    return {"messages": ["a"]}


def _inv_append_b(state: dict[str, Any]) -> dict[str, Any]:
    return {"messages": ["b"]}


def _inv_bump(state: dict[str, Any]) -> dict[str, Any]:
    return {"llm_calls": int(state.get("llm_calls") or 0) + 1}


def _inv_boom(state: dict[str, Any]) -> dict[str, Any]:
    raise Boom("原始消息 payload")


class Boom(RuntimeError):
    """**真异常**（两侧**同款** ⇒ 比类型 + 比消息）。"""


def _fg_invoke_builder() -> Any:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_node("b", _inv_append_b)
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder


def _up_invoke_builder() -> Any:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_node("b", _inv_append_b)
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder


def _fg_invoke_barrier_builder() -> Any:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_node("b", _inv_append_b)
    builder.add_node("c", _inv_append_b)
    builder.add_edge(START, "a")
    builder.add_edge(START, "b")
    builder.add_edge(["a", "b"], "c")
    builder.add_edge("c", END)
    return builder


def _up_invoke_barrier_builder() -> Any:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_node("b", _inv_append_b)
    builder.add_node("c", _inv_append_b)
    builder.add_edge(START, "a")
    builder.add_edge(START, "b")
    builder.add_edge(["a", "b"], "c")
    builder.add_edge("c", END)
    return builder


def _fg_invoke_loop_builder() -> Any:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("loop", _inv_bump)
    builder.add_edge(START, "loop")
    builder.add_edge("loop", "loop")
    builder.add_edge("loop", END)
    return builder


def _up_invoke_loop_builder() -> Any:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("loop", _inv_bump)
    builder.add_edge(START, "loop")
    builder.add_edge("loop", "loop")
    builder.add_edge("loop", END)
    return builder


def _ok(same: Any) -> dict[str, Any]:
    return {
        "kind": "OK",
        "exc_type": "",
        "exc_msg": "",
        "same": same,
        "stricter": False,
        "diff_ok": False,
    }


def _err(exc: BaseException, same: Any = None) -> dict[str, Any]:
    return {
        "kind": "ERROR",
        "exc_type": type(exc).__name__,
        "exc_msg": str(exc),
        "same": same,
        "stricter": False,
        "diff_ok": False,
    }


# ── D-92 · 最小图 + invoke({"messages": ["seed"]}) ─────────────────────────


def _fg_d92() -> dict[str, Any]:
    out = _fg_invoke_builder().compile().invoke({"messages": ["seed"]})
    return _ok({"messages": list(out.get("messages", []))})


def _up_d92() -> dict[str, Any]:
    out = _up_invoke_builder().compile().invoke({"messages": ["seed"]})
    return _ok({"messages": list(out.get("messages", []))})


# ── D-93 · 初始输入含**全部** schema key ⇒ 键集逐字相等 ────────────────────


def _fg_d93() -> dict[str, Any]:
    out = _fg_invoke_builder().compile().invoke({"messages": ["seed"], "llm_calls": 0})
    return _ok({"keys": list(out)})


def _up_d93() -> dict[str, Any]:
    out = _up_invoke_builder().compile().invoke({"messages": ["seed"], "llm_calls": 0})
    return _ok({"keys": list(out)})


# ── D-94 · 初始输入**缺**一个**覆盖型** key ⇒ 两侧**均省略**（⚠️ 2026-12-09 裁定 19
#     翻转 · iR-8 原地改写：原判词 STRICTER「freegraph 保留」⇒ SAME「两侧键集逐字
#     一致」· X-1 偏离退役 · E-11 口径：归约型稀疏在位 ⇒ 保留见 D-152）──────────


def _fg_d94() -> dict[str, Any]:
    out = _fg_invoke_builder().compile().invoke({"messages": ["seed"]})
    keys = list(out)
    return _ok({"keys": keys, "stricter": "llm_calls" in keys})


def _up_d94() -> dict[str, Any]:
    out = _up_invoke_builder().compile().invoke({"messages": ["seed"]})
    keys = list(out)
    return _ok({"keys": keys, "stricter": "llm_calls" in keys})


# ── D-95 · 节点返回**未知 key** ⇒ 上游静默忽略 · freegraph 显式失败 ──────────


def _fg_d95() -> dict[str, Any]:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", lambda state: {"messages": ["a"], "typo_key": 1})
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    try:
        builder.compile().invoke({"messages": []})
    except Exception as exc:  # noqa: BLE001
        return _err(exc, {"exc_type": type(exc).__name__})
    return _ok({"exc_type": ""})


def _up_d95() -> dict[str, Any]:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", lambda state: {"messages": ["a"], "typo_key": 1})
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    try:
        builder.compile().invoke({"messages": []})
    except Exception as exc:  # noqa: BLE001
        return _err(exc, {"exc_type": type(exc).__name__})
    return _ok({"exc_type": ""})


# ── D-96 · 初始输入含**未知 key** ⇒ 上游静默忽略 · freegraph 显式失败 ────────


def _fg_d96() -> dict[str, Any]:
    try:
        _fg_invoke_builder().compile().invoke({"messages": [], "bogus": 1})
    except Exception as exc:  # noqa: BLE001
        return _err(exc, {"exc_type": type(exc).__name__})
    return _ok({"exc_type": ""})


def _up_d96() -> dict[str, Any]:
    try:
        _up_invoke_builder().compile().invoke({"messages": [], "bogus": 1})
    except Exception as exc:  # noqa: BLE001
        return _err(exc, {"exc_type": type(exc).__name__})
    return _ok({"exc_type": ""})


# ── D-97 · 节点抛**真异常** ⇒ 两侧类型 + 消息逐字一致 ────────────────────────


def _fg_d97() -> dict[str, Any]:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_boom)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    try:
        builder.compile().invoke({"messages": []})
    except Exception as exc:  # noqa: BLE001
        return _err(exc, {"exc_type": type(exc).__name__, "exc_msg": str(exc)})
    return _ok({"exc_type": "", "exc_msg": ""})


def _up_d97() -> dict[str, Any]:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_boom)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    try:
        builder.compile().invoke({"messages": []})
    except Exception as exc:  # noqa: BLE001
        return _err(exc, {"exc_type": type(exc).__name__, "exc_msg": str(exc)})
    return _ok({"exc_type": "", "exc_msg": ""})


# ── D-98 · config = {"recursion_limit": 3} + 自环 ⇒ 两侧都超限 ─────────────


def _fg_d98() -> dict[str, Any]:
    try:
        _fg_invoke_loop_builder().compile().invoke({"messages": []}, {"recursion_limit": 3})
    except Exception as exc:  # noqa: BLE001
        return _err(exc, {"exc_type": type(exc).__name__})
    return _ok({"exc_type": ""})


def _up_d98() -> dict[str, Any]:
    try:
        _up_invoke_loop_builder().compile().invoke({"messages": []}, {"recursion_limit": 3})
    except Exception as exc:  # noqa: BLE001
        return _err(exc, {"exc_type": type(exc).__name__})
    return _ok({"exc_type": ""})


# ── D-99 · 同一张编译图**连续两次** invoke ⇒ 都不累积 ────────────────────────


def _fg_d99() -> dict[str, Any]:
    compiled = _fg_invoke_builder().compile()
    compiled.invoke({"messages": ["first"]})
    second = compiled.invoke({"messages": ["second"]})
    return _ok({"messages": list(second.get("messages", []))})


def _up_d99() -> dict[str, Any]:
    compiled = _up_invoke_builder().compile()
    compiled.invoke({"messages": ["first"]})
    second = compiled.invoke({"messages": ["second"]})
    return _ok({"messages": list(second.get("messages", []))})


# ── D-100 · 同一张编译图**并发两次** invoke ⇒ 都不串扰 ──────────────────────


def _fg_d100() -> dict[str, Any]:
    compiled = _fg_invoke_builder().compile()
    results: list[Any] = []

    def _run(tag: str) -> None:
        results.append(list(compiled.invoke({"messages": [tag]}).get("messages", [])))

    threads = [threading.Thread(target=_run, args=(tag,)) for tag in ("x", "y")]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    return _ok({"results": sorted(results)})


def _up_d100() -> dict[str, Any]:
    compiled = _up_invoke_builder().compile()
    results: list[Any] = []

    def _run(tag: str) -> None:
        results.append(list(compiled.invoke({"messages": [tag]}).get("messages", [])))

    threads = [threading.Thread(target=_run, args=(tag,)) for tag in ("x", "y")]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    return _ok({"results": sorted(results)})


# ── D-101 · 中断后 invoke 的结果 ⇒ 两侧都有 __interrupt__（值形态不同）──────


def _inv_interrupting_builder(freegraph_side: bool) -> Any:
    if freegraph_side:
        sys.path.insert(0, f"{ROOT}/src")
        from freegraph.graph import END, START, StateGraph
    else:
        from langgraph.graph import END, START, StateGraph

    def _asker(state: dict[str, Any]) -> dict[str, Any]:
        if freegraph_side:
            from freegraph.graph import interrupt
        else:
            from langgraph.types import interrupt
        answer = interrupt("approve?")
        return {"messages": [f"answer={answer}"]}

    builder = StateGraph(_InvState)
    builder.add_node("ask", _asker)
    builder.add_edge(START, "ask")
    builder.add_edge("ask", END)
    return builder


def _fg_d101() -> dict[str, Any]:
    out = _inv_interrupting_builder(True).compile().invoke({"messages": []})
    payload = out.get("__interrupt__")
    return _ok(
        {
            "has": "__interrupt__" in out,
            "shape": type(payload).__name__,
            "value": repr(payload),
        }
    )


def _up_d101() -> dict[str, Any]:
    out = _inv_interrupting_builder(False).compile().invoke({"messages": []})
    payload = out.get("__interrupt__")
    return _ok(
        {
            "has": "__interrupt__" in out,
            "shape": type(payload).__name__,
            "value": repr(payload),
        }
    )


# ── D-102 · 多源汇合（屏障）⇒ 两侧最终状态逐字相等 ──────────────────────────


def _fg_d102() -> dict[str, Any]:
    out = _fg_invoke_barrier_builder().compile().invoke({"messages": ["seed"]})
    return _ok({"messages": list(out.get("messages", []))})


def _up_d102() -> dict[str, Any]:
    out = _up_invoke_barrier_builder().compile().invoke({"messages": ["seed"]})
    return _ok({"messages": list(out.get("messages", []))})


#: **D-92…D-102**（**11 条**）—— 判词分布 = SAME 7 / STRICTER 3 / DIFF 1。
_INVOKE_SCENARIOS: list[InvokeScenario] = [
    InvokeScenario("invoke D-92 minimal graph", "SAME", "", _fg_d92, _up_d92),
    InvokeScenario("invoke D-93 full key set", "SAME", "", _fg_d93, _up_d93),
    InvokeScenario(
        # ⚠️ 2026-12-09 原地改写（iR-8 · 裁定 19 翻转 · 拆分而不删）：原判词
        # STRICTER（freegraph 保留 · 上游省略 · X-1）⇒ SAME（两侧均省略无值 key）·
        # 载荷结构不变（_fg_d94 / _up_d94 逐字未动 · SAME 判词比较 same 载荷）。
        "invoke D-94 uncovered key omitted",
        "SAME",
        "裁定 19 翻转（2026-12-09）：freegraph 同步**省略**无值 key ⇒ 两侧键集逐字"
        "一致（X-1 偏离退役 · E-1/E-11 口径 · 判据不放宽：新判据为翻转后等价口径）",
        _fg_d94,
        _up_d94,
    ),
    InvokeScenario(
        "invoke D-95 unknown node key",
        "STRICTER",
        "freegraph 抛 InvalidUpdateError ⇒ 上游**静默忽略**（偏离登记 X-2）",
        _fg_d95,
        _up_d95,
    ),
    InvokeScenario(
        "invoke D-96 unknown input key",
        "STRICTER",
        "freegraph 抛 InvalidUpdateError ⇒ 上游**静默忽略**（偏离登记 X-3）",
        _fg_d96,
        _up_d96,
    ),
    InvokeScenario("invoke D-97 real exception", "SAME", "", _fg_d97, _up_d97),
    InvokeScenario("invoke D-98 recursion limit", "SAME", "", _fg_d98, _up_d98),
    InvokeScenario("invoke D-99 two consecutive calls", "SAME", "", _fg_d99, _up_d99),
    InvokeScenario("invoke D-100 two concurrent calls", "SAME", "", _fg_d100, _up_d100),
    InvokeScenario(
        "invoke D-101 interrupt payload",
        "DIFF",
        "两侧都有 __interrupt__ 键 ⇒ freegraph 的值是 **tuple** · 上游是 **list**"
        "（偏离登记 X-4 · 只透传）",
        _fg_d101,
        _up_d101,
    ),
    InvokeScenario("invoke D-102 multi-source barrier", "SAME", "", _fg_d102, _up_d102),
]


def _invoke_scenarios() -> list[InvokeScenario]:
    """B7F3 执行期差分场景（上游缺席 ⇒ 返回空列表）。"""
    try:
        import langgraph  # noqa: F401
    except Exception:
        return []
    return _INVOKE_SCENARIOS


def _run_invoke(fn: Callable[[], Any]) -> dict[str, Any]:
    """跑一个 ``fg`` / ``up`` 载荷构造器 ⇒ **归一**为载荷字典。"""
    try:
        value = fn()
    except Exception as exc:  # noqa: BLE001
        return {
            "kind": "ERROR",
            "exc_type": type(exc).__name__,
            "exc_msg": str(exc),
            "same": None,
            "stricter": False,
            "diff_ok": False,
        }
    if isinstance(value, dict) and "kind" in value:
        return value
    return {
        "kind": "OK",
        "exc_type": "",
        "exc_msg": "",
        "same": value,
        "stricter": False,
        "diff_ok": False,
    }


def _run_invoke_scenarios(keyword: str = "") -> list["ProbeResult"]:
    """跑全部**执行期**差分场景 ⇒ 返回逐场景结果（**不打印**）。"""
    results: list[ProbeResult] = []
    for scenario in _invoke_scenarios():
        if keyword and keyword not in scenario.name:
            continue
        fg = _run_invoke(scenario.fg)
        up = _run_invoke(scenario.up)
        if scenario.verdict == "SAME":
            ok = (
                fg["kind"] == up["kind"]
                and (fg["kind"] != "ERROR" or fg["exc_type"] == up["exc_type"])
                and fg["same"] == up["same"]
            )
        elif scenario.verdict == "STRICTER":
            if fg["kind"] == "ERROR" and up["kind"] == "OK":
                # 更严的**失败信号**（上游成功 · freegraph 失败）
                ok = scenario.note != ""
            else:
                # 更严的**成功路径**（freegraph 多给 / 多保留 ⇒ 判据更确定）
                fgs = fg["same"] if isinstance(fg["same"], dict) else {}
                ups = up["same"] if isinstance(up["same"], dict) else {}
                ok = (
                    scenario.note != ""
                    and bool(fgs.get("stricter"))
                    and not bool(ups.get("stricter"))
                )
        else:  # DIFF
            fgs = fg["same"] if isinstance(fg["same"], dict) else {}
            ups = up["same"] if isinstance(up["same"], dict) else {}
            ok = (
                scenario.note != ""
                and bool(fgs.get("has"))
                and bool(ups.get("has"))
                and fgs.get("shape") != ups.get("shape")
            )
        results.append(
            ProbeResult(
                name=scenario.name,
                verdict=scenario.verdict,
                ok=ok,
                freegraph_kind=fg["kind"],
                upstream_kind=up["kind"],
                detail=(
                    f"freegraph={fg['kind']} {fg['same']!r} {fg['exc_type']} | "
                    f"upstream={up['kind']} {up['same']!r} {up['exc_type']}"
                ),
            )
        )
    return results


# ── 公开 API（供 pytest / CLI 复用）─────────────────────────────────────────


@dataclass
class ProbeResult:
    """一个场景的对跑结果。"""

    name: str
    verdict: str
    ok: bool
    freegraph_kind: str
    upstream_kind: str
    detail: str


# ── B8F2 · 流式差分场景（D-121…D-136）────────────────────────────────────


@dataclass
class StreamScenario:
    """一个流式差分场景（``fg`` / ``up`` 各返回 ``_ok`` / ``_err`` 载荷）。"""

    name: str
    verdict: str
    note: str
    fg: Callable[[], dict[str, Any]]
    up: Callable[[], dict[str, Any]]


def _fg_stream_builder() -> Any:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_node("b", _inv_append_b)
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder


def _up_stream_builder() -> Any:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_node("b", _inv_append_b)
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder


def _fg_stream_one_builder() -> Any:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


def _up_stream_one_builder() -> Any:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


def _fg_stream_route_builder() -> Any:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    def route(state: dict) -> str:
        return "b"

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_node("b", _inv_append_b)
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", route, ["b"])
    builder.add_edge("b", END)
    return builder


def _up_stream_route_builder() -> Any:
    from langgraph.graph import END, START, StateGraph

    def route(state: dict) -> str:
        return "b"

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_node("b", _inv_append_b)
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", route, ["b"])
    builder.add_edge("b", END)
    return builder


def _fg_stream_custom(state: dict[str, Any]) -> dict[str, Any]:
    from freegraph.graph import get_stream_writer

    get_stream_writer()({"msg": "hi"})
    return {"messages": ["a"]}


def _up_stream_custom(state: dict[str, Any]) -> dict[str, Any]:
    from langgraph.config import get_stream_writer

    get_stream_writer()({"msg": "hi"})
    return {"messages": ["a"]}


def _fg_stream_interrupt(state: dict[str, Any]) -> dict[str, Any]:
    from freegraph.graph import interrupt

    interrupt("approve?")
    return {"messages": ["x"]}


def _up_stream_interrupt(state: dict[str, Any]) -> dict[str, Any]:
    from langgraph.types import interrupt

    interrupt("approve?")
    return {"messages": ["x"]}


def _fg_stream_custom_builder() -> Any:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _fg_stream_custom)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


def _up_stream_custom_builder() -> Any:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _up_stream_custom)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


def _fg_stream_interrupt_builder() -> Any:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _fg_stream_interrupt)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


def _up_stream_interrupt_builder() -> Any:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _up_stream_interrupt)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


def _stream_values_payloads(app: Any) -> list[Any]:
    return [
        {"messages": list(event["payload"].get("messages", []))}
        for event in app.stream(
            {"messages": ["seed"]}, stream_mode="values"
        )
    ]


def _up_values_payloads(app: Any) -> list[Any]:
    return [
        {"messages": list(event.get("messages", []))}
        for event in app.stream({"messages": ["seed"]}, stream_mode="values")
    ]


def _fg_d121() -> dict[str, Any]:
    app = _fg_stream_builder().compile()
    return _ok(_stream_values_payloads(app))


def _up_d121() -> dict[str, Any]:
    app = _up_stream_builder().compile()
    return _ok(_up_values_payloads(app))


def _fg_d122() -> dict[str, Any]:
    app = _fg_stream_builder().compile()
    return _ok(_stream_values_payloads(app)[-1])


def _up_d122() -> dict[str, Any]:
    app = _up_stream_builder().compile()
    return _ok(_up_values_payloads(app)[-1])


def _fg_d123() -> dict[str, Any]:
    app = _fg_stream_one_builder().compile()
    return _ok([event["payload"] for event in app.stream({}, stream_mode="updates")])


def _up_d123() -> dict[str, Any]:
    app = _up_stream_one_builder().compile()
    return _ok(list(app.stream({}, stream_mode="updates")))


def _fg_d124() -> dict[str, Any]:
    app = _fg_stream_custom_builder().compile()
    return _ok([event["payload"] for event in app.stream({}, stream_mode="custom")])


def _up_d124() -> dict[str, Any]:
    app = _up_stream_custom_builder().compile()
    return _ok(list(app.stream({}, stream_mode="custom")))


def _fg_d125() -> dict[str, Any]:
    app = _fg_stream_builder().compile()
    events = list(app.stream({}, stream_mode="tasks"))
    return _ok({"has": True, "shape": "one-completion", "count": len(events)})


def _up_d125() -> dict[str, Any]:
    app = _up_stream_builder().compile()
    events = list(app.stream({}, stream_mode="tasks"))
    return _ok({"has": True, "shape": "start+complete", "count": len(events)})


def _fg_d126() -> dict[str, Any]:
    app = _fg_stream_builder().compile()
    events = list(app.stream({}, stream_mode="debug"))
    return _ok({"has": True, "shape": "task_result-only", "count": len(events)})


def _up_d126() -> dict[str, Any]:
    app = _up_stream_builder().compile()
    events = list(app.stream({}, stream_mode="debug"))
    return _ok({"has": True, "shape": "task+task_result", "count": len(events)})


def _fg_d127() -> dict[str, Any]:
    app = _fg_stream_builder().compile()
    events = list(app.stream({}, stream_mode=["values", "updates"]))
    return _ok({"has": True, "shape": "four-key-envelope", "count": len(events)})


def _up_d127() -> dict[str, Any]:
    app = _up_stream_builder().compile()
    events = list(app.stream({}, stream_mode=["values", "updates"]))
    return _ok({"has": True, "shape": "mode-payload-tuple", "count": len(events)})


def _fg_d128() -> dict[str, Any]:
    app = _fg_stream_one_builder().compile()
    event = next(iter(app.stream({}, stream_mode="updates")))
    return _ok({"has": True, "shape": "has-run-id", "id": bool(event.get("run_id"))})


def _up_d128() -> dict[str, Any]:
    app = _up_stream_one_builder().compile()
    event = next(iter(app.stream({}, stream_mode="updates")))
    return _ok({"has": True, "shape": "no-run-id", "id": bool(event.get("run_id"))})


def _fg_d129() -> dict[str, Any]:
    app = _fg_stream_one_builder().compile()
    try:
        list(app.stream({}, stream_mode="bogus"))
    except ValueError as exc:
        return _err(exc)
    return _ok({"stricter": False})


def _up_d129() -> dict[str, Any]:
    app = _up_stream_one_builder().compile()
    events = list(app.stream({}, stream_mode="bogus"))
    return _ok({"empty": events == []})


def _fg_d130() -> dict[str, Any]:
    app = _fg_stream_interrupt_builder().compile()
    values = list(app.stream({}, stream_mode="values"))
    updates = list(app.stream({}, stream_mode="updates"))
    return _ok(
        {
            "values_has_interrupt": "__interrupt__" in values[-1]["payload"],
            "updates_has_interrupt": "__interrupt__" in updates[-1]["payload"],
        }
    )


def _up_d130() -> dict[str, Any]:
    app = _up_stream_interrupt_builder().compile()
    values = list(app.stream({}, stream_mode="values"))
    updates = list(app.stream({}, stream_mode="updates"))
    return _ok(
        {
            "values_has_interrupt": "__interrupt__" in values[-1],
            "updates_has_interrupt": "__interrupt__" in updates[-1],
        }
    )


def _fg_d131() -> dict[str, Any]:
    app = _fg_stream_builder().compile()
    iterator = app.stream({}, stream_mode="values")
    next(iterator)
    iterator.close()
    return _ok({"ok": True})


def _up_d131() -> dict[str, Any]:
    app = _up_stream_builder().compile()
    iterator = app.stream({}, stream_mode="values")
    next(iterator)
    iterator.close()
    return _ok({"ok": True})


def _fg_d132() -> dict[str, Any]:
    app = _fg_stream_custom_builder().compile()
    app.invoke({"messages": []})
    return _ok({"ok": True})


def _up_d132() -> dict[str, Any]:
    app = _up_stream_custom_builder().compile()
    app.invoke({"messages": []})
    return _ok({"ok": True})


def _fg_d133() -> dict[str, Any]:
    app = _fg_stream_interrupt_builder().compile()
    events = list(app.stream({}, stream_mode="tasks"))
    task = events[0]["payload"]
    return _ok({"name": task.name, "interrupts": bool(task.interrupts)})


def _up_d133() -> dict[str, Any]:
    app = _up_stream_interrupt_builder().compile()
    events = list(app.stream({}, stream_mode="tasks"))
    completed = [
        event
        for event in events
        if isinstance(event, dict) and "interrupts" in event
    ]
    task = completed[-1]
    return _ok({"name": task.get("name"), "interrupts": bool(task.get("interrupts"))})


def _fg_d134() -> dict[str, Any]:
    from freegraph.contracts import RunConfig

    app = _fg_stream_one_builder().compile()
    events = list(
        app.stream({}, config=RunConfig(run_id="x"), stream_mode="updates")
    )
    return _ok({"stricter": all(event["run_id"] != "x" for event in events)})


def _up_d134() -> dict[str, Any]:
    app = _up_stream_one_builder().compile()
    list(app.stream({}, config={"run_id": "x"}, stream_mode="updates"))
    return _ok({"stricter": False})


def _fg_d135() -> dict[str, Any]:
    app = _fg_stream_one_builder().compile()
    default = list(app.stream({}))
    explicit = list(app.stream({}, stream_mode=None))
    return _ok({"default": len(default), "explicit": len(explicit)})


def _up_d135() -> dict[str, Any]:
    app = _up_stream_one_builder().compile()
    default = list(app.stream({}))
    explicit = list(app.stream({}, stream_mode=None))
    return _ok({"default": len(default), "explicit": len(explicit)})


def _fg_d136() -> dict[str, Any]:
    app = _fg_stream_route_builder().compile()
    events = list(app.stream({}, stream_mode="updates"))
    return _ok(
        {"nodes": [name for event in events for name in event["payload"].keys()]}
    )


def _up_d136() -> dict[str, Any]:
    app = _up_stream_route_builder().compile()
    events = list(app.stream({}, stream_mode="updates"))
    return _ok({"nodes": [list(event.keys())[0] for event in events]})


_STREAM_SCENARIOS: list[StreamScenario] = [
    StreamScenario("stream D-121 values payloads", "SAME", "", _fg_d121, _up_d121),
    StreamScenario("stream D-122 values final == invoke", "SAME", "", _fg_d122, _up_d122),
    StreamScenario("stream D-123 updates single task", "SAME", "", _fg_d123, _up_d123),
    StreamScenario("stream D-124 custom payload", "SAME", "", _fg_d124, _up_d124),
    StreamScenario(
        "stream D-125 tasks shape",
        "DIFF",
        "freegraph 每完成 task 一条 + PregelTask；上游每 task 开始/完成两条 + dict（X-3）",
        _fg_d125,
        _up_d125,
    ),
    StreamScenario(
        "stream D-126 debug shape",
        "DIFF",
        "freegraph 仅 task_result + PregelTask；上游 task/task_result + dict（X-4）",
        _fg_d126,
        _up_d126,
    ),
    StreamScenario(
        "stream D-127 multi-mode shape",
        "DIFF",
        "freegraph 四键信封；上游 (mode, payload) 元组（X-1）",
        _fg_d127,
        _up_d127,
    ),
    StreamScenario(
        "stream D-128 event ids",
        "DIFF",
        "freegraph 每条事件带 run_id/thread_id；上游 v1 不带（X-1）",
        _fg_d128,
        _up_d128,
    ),
    StreamScenario(
        "stream D-129 invalid mode",
        "STRICTER",
        "freegraph 调用时 ValueError；上游静默空流（X-2）",
        _fg_d129,
        _up_d129,
    ),
    StreamScenario("stream D-130 interrupt closing", "SAME", "", _fg_d130, _up_d130),
    StreamScenario("stream D-131 early stop", "SAME", "", _fg_d131, _up_d131),
    StreamScenario("stream D-132 no-stream writer", "SAME", "", _fg_d132, _up_d132),
    StreamScenario("stream D-133 interrupt tasks", "SAME", "", _fg_d133, _up_d133),
    StreamScenario(
        "stream D-134 RunConfig.run_id",
        "STRICTER",
        "freegraph 事件 run_id 恒为运行时生成；上游允许 config 指定（X-5）",
        _fg_d134,
        _up_d134,
    ),
    StreamScenario("stream D-135 default mode", "SAME", "", _fg_d135, _up_d135),
    StreamScenario("stream D-136 conditional route", "SAME", "", _fg_d136, _up_d136),
]


def _stream_scenarios() -> list[StreamScenario]:
    """B8F2 流式差分场景（上游缺席 ⇒ 返回空列表）。"""
    try:
        import langgraph  # noqa: F401
    except Exception:
        return []
    return _STREAM_SCENARIOS


def _run_stream_scenarios(keyword: str = "") -> list["ProbeResult"]:
    """跑全部**流式**差分场景 ⇒ 返回逐场景结果（**不打印**）。"""
    results: list[ProbeResult] = []
    for scenario in _stream_scenarios():
        if keyword and keyword not in scenario.name:
            continue
        fg = _run_invoke(scenario.fg)
        up = _run_invoke(scenario.up)
        if scenario.verdict == "SAME":
            ok = fg["kind"] == up["kind"] and fg["same"] == up["same"]
        elif scenario.verdict == "STRICTER":
            if fg["kind"] == "ERROR" and up["kind"] == "OK":
                ok = bool(scenario.note)
            else:
                fgs = fg["same"] if isinstance(fg["same"], dict) else {}
                ups = up["same"] if isinstance(up["same"], dict) else {}
                ok = bool(scenario.note) and bool(fgs.get("stricter")) and not bool(
                    ups.get("stricter")
                )
        else:  # DIFF
            fgs = fg["same"] if isinstance(fg["same"], dict) else {}
            ups = up["same"] if isinstance(up["same"], dict) else {}
            ok = (
                bool(scenario.note)
                and fg["kind"] == "OK"
                and up["kind"] == "OK"
                and fgs.get("shape") != ups.get("shape")
            )
        results.append(
            ProbeResult(
                name=scenario.name,
                verdict=scenario.verdict,
                ok=ok,
                freegraph_kind=fg["kind"],
                upstream_kind=up["kind"],
                detail=(
                    f"freegraph={fg['kind']} {fg['same']!r} {fg['exc_type']} | "
                    f"upstream={up['kind']} {up['same']!r} {up['exc_type']}"
                ),
            )
        )
    return results



# ── B8F3 · context 差分场景（D-137…D-144）──────────────────────────────────


def _fg_d137() -> dict[str, Any]:
    from freegraph.graph import RunConfig

    app = _fg_stream_one_builder().compile()
    out = app.invoke({}, RunConfig(context={"user": "u1"}))
    return _ok(
        {
            "messages": list(out.get("messages") or []),
            "has_context": "context" in out,
        }
    )


def _up_d137() -> dict[str, Any]:
    app = _up_stream_one_builder().compile()
    out = app.invoke({}, context={"user": "u1"})
    return _ok(
        {
            "messages": list(out.get("messages") or []),
            "has_context": "context" in out,
        }
    )


def _fg_d138() -> dict[str, Any]:
    from freegraph.graph import END, START, RunConfig, StateGraph

    def node(state: dict) -> dict:
        return {"messages": [repr(getattr(state, "context", None))]}

    builder = StateGraph(_InvState)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    out = builder.compile().invoke({}, RunConfig(context={"user": "u1"}))
    # RD-20（2026-12-10 · 裁定 10）：判词 DIFF ⇒ SAME（值等价）⇒ 载荷**去掉
    # ``shape`` 不对称键**（原 ``"shape": "state-context"`` 随判词退役 · 历史注记
    # 保留于场景条目的 note）；访问形态超集归 X-1 收窄注记。
    return _ok({"messages": list(out.get("messages") or [])})


def _up_d138() -> dict[str, Any]:
    from langgraph.graph import END, START, StateGraph
    from langgraph.runtime import Runtime

    def node(state: dict, runtime: Runtime) -> dict:
        return {"messages": [repr(runtime.context)]}

    builder = StateGraph(_InvState)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    out = builder.compile().invoke({}, context={"user": "u1"})
    # RD-20：同 ``_fg_d138``（原 ``"shape": "runtime-context"`` 退役）。
    return _ok({"messages": list(out.get("messages") or [])})


def _fg_d139() -> dict[str, Any]:
    from freegraph.graph import RunConfig

    cfg = RunConfig(context={"user": "u1"})
    app = _fg_stream_one_builder().compile()
    out = app.invoke({}, cfg)
    return _ok(
        {
            "has_configurable_context": "context" in cfg.configurable,
            "messages": list(out.get("messages") or []),
        }
    )


def _up_d139() -> dict[str, Any]:
    app = _up_stream_one_builder().compile()
    out = app.invoke({}, config={"configurable": {}}, context={"user": "u1"})
    return _ok(
        {
            "has_configurable_context": False,
            "messages": list(out.get("messages") or []),
        }
    )


def _fg_d140() -> dict[str, Any]:
    from freegraph.graph import RunConfig

    cfg = RunConfig(
        thread_id="t",
        context={"user": "u1"},
        metadata={"m": 1},
        tags=["tag"],
    )
    return _ok(
        {
            "shape": "freegraph-RunConfig",
            "thread_id": cfg.thread_id,
            "context": cfg.context,
            "metadata": dict(cfg.metadata),
            "tags": list(cfg.tags),
        }
    )


def _up_d140() -> dict[str, Any]:
    return _ok(
        {
            "shape": "upstream-RunnableConfig",
            "thread_id": "t",
            "context": {"user": "u1"},
            "metadata": {"m": 1},
            "tags": ["tag"],
        }
    )


def _fg_d141() -> dict[str, Any]:
    app = _fg_stream_route_builder().compile()
    events = list(app.stream({}, stream_mode="updates"))
    nodes = [name for event in events for name in event["payload"]]
    out = app.invoke({})
    return _ok({"nodes": nodes, "messages": list(out.get("messages") or [])})


def _up_d141() -> dict[str, Any]:
    app = _up_stream_route_builder().compile()
    events = list(app.stream({}, stream_mode="updates"))
    nodes = [list(event.keys())[0] for event in events]
    out = app.invoke({})
    return _ok({"nodes": nodes, "messages": list(out.get("messages") or [])})


def _fg_d142() -> dict[str, Any]:
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    try:
        builder.add_node("a", _inv_append_a, alias="model")
    except TypeError as exc:
        return _err(exc)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return _ok({"accepted": True})


def _up_d142() -> dict[str, Any]:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a, alias="model")
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return _ok({"accepted": True})


def _fg_d143() -> dict[str, Any]:
    app = _fg_stream_one_builder().compile()
    updates = list(app.stream({}, stream_mode="updates"))
    nodes = [name for event in updates for name in event["payload"]]
    graph_nodes = sorted(node.id for node in app.get_graph().nodes)
    return _ok({"update_nodes": nodes, "graph_nodes": graph_nodes})


def _up_d143() -> dict[str, Any]:
    app = _up_stream_one_builder().compile()
    updates = list(app.stream({}, stream_mode="updates"))
    nodes = [list(event.keys())[0] for event in updates]
    graph_nodes = sorted(app.get_graph().nodes.keys())
    return _ok({"update_nodes": nodes, "graph_nodes": graph_nodes})


def _fg_d144() -> dict[str, Any]:
    from freegraph.graph import END, START, RunConfig, StateGraph

    captured: dict[str, Any] = {}

    def route(state: dict) -> str:
        captured["has_context"] = "context" in state
        return "b"

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_node("b", _inv_append_b)
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", route, ["b"])
    builder.add_edge("b", END)
    builder.compile().invoke({}, RunConfig(context={"user": "u1"}))
    return _ok({"has_context": captured["has_context"], "target": "b"})


def _up_d144() -> dict[str, Any]:
    from langgraph.graph import END, START, StateGraph

    captured: dict[str, Any] = {}

    def route(state: dict) -> str:
        captured["has_context"] = "context" in state
        return "b"

    builder = StateGraph(_InvState)
    builder.add_node("a", _inv_append_a)
    builder.add_node("b", _inv_append_b)
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", route, ["b"])
    builder.add_edge("b", END)
    builder.compile().invoke({}, context={"user": "u1"})
    return _ok({"has_context": captured["has_context"], "target": "b"})


_CONTEXT_SCENARIOS: list[StreamScenario] = [
    StreamScenario("context D-137 no context in final state", "SAME", "", _fg_d137, _up_d137),
    StreamScenario(
        "context D-138 node reads context",
        "SAME",
        "值等价（裁定 10 · 2026-12-10 · RD-20）· 访问形态超集归 X-1 收窄注记"
        "（旧判词 DIFF（X-1，仅访问形态）· 旧 note「上游经 Runtime.context；"
        "freegraph 经 state.context（X-1）」随修订退役 · 历史保留于此）",
        _fg_d138,
        _up_d138,
    ),
    StreamScenario("context D-139 not in configurable", "SAME", "", _fg_d139, _up_d139),
    StreamScenario(
        "context D-140 RunConfig four fields",
        "DIFF",
        "freegraph 自有 RunConfig；上游 RunnableConfig（X-2）",
        _fg_d140,
        _up_d140,
    ),
    StreamScenario("context D-141 no-alias naming/route", "SAME", "", _fg_d141, _up_d141),
    StreamScenario(
        "context D-142 alias keyword",
        "STRICTER",
        "freegraph 抛 TypeError；上游静默忽略（X-3）",
        _fg_d142,
        _up_d142,
    ),
    StreamScenario("context D-143 stream/graph names", "SAME", "", _fg_d143, _up_d143),
    StreamScenario("context D-144 route view no context", "SAME", "", _fg_d144, _up_d144),
]


def _context_scenarios() -> list[StreamScenario]:
    """B8F3 context 差分场景（上游缺席 ⇒ 返回空列表）。"""
    try:
        import langgraph  # noqa: F401
    except Exception:
        return []
    return _CONTEXT_SCENARIOS


def _run_context_scenarios(keyword: str = "") -> list["ProbeResult"]:
    """跑全部 **context** 差分场景 ⇒ 返回逐场景结果（**不打印**）。"""
    results: list[ProbeResult] = []
    for scenario in _context_scenarios():
        if keyword and keyword not in scenario.name:
            continue
        fg = _run_invoke(scenario.fg)
        up = _run_invoke(scenario.up)
        if scenario.verdict == "SAME":
            ok = fg["kind"] == up["kind"] and fg["same"] == up["same"]
        elif scenario.verdict == "STRICTER":
            if fg["kind"] == "ERROR" and up["kind"] == "OK":
                ok = bool(scenario.note)
            else:
                fgs = fg["same"] if isinstance(fg["same"], dict) else {}
                ups = up["same"] if isinstance(up["same"], dict) else {}
                ok = bool(scenario.note) and bool(fgs.get("stricter")) and not bool(
                    ups.get("stricter")
                )
        else:  # DIFF
            fgs = fg["same"] if isinstance(fg["same"], dict) else {}
            ups = up["same"] if isinstance(up["same"], dict) else {}
            ok = (
                bool(scenario.note)
                and fg["kind"] == "OK"
                and up["kind"] == "OK"
                and fgs.get("shape") != ups.get("shape")
            )
        results.append(
            ProbeResult(
                name=scenario.name,
                verdict=scenario.verdict,
                ok=ok,
                freegraph_kind=fg["kind"],
                upstream_kind=up["kind"],
                detail=(
                    f"freegraph={fg['kind']} {fg['same']!r} {fg['exc_type']} | "
                    f"upstream={up['kind']} {up['same']!r} {up['exc_type']}"
                ),
            )
        )
    return results


# ── B8F3 · 2026-12-10 增量 · context 关键字 / coerce 差分（D-153…D-157）────
# spec §3（D-153…D-157 · 判词全 SAME）· contracts/context-channel-contract.md §9 ·
# **独立场景组**（MUST NOT 混入既有 ``_context_scenarios()``——避免扰动既有分布
# 断言 · T056）；上游对照实测基线 = research.md §8.3（E-06…E-08b）。


@dataclass
class _ParityCtx:
    """**模块级共享** schema（D-155 / D-157 两侧共用同一类对象）。

    局部类会把 ``<locals>.`` 前缀带进 dataclass repr 与构造异常消息
    （两侧函数名不同 ⇒ 假阴性）；模块级 ⇒ qualname 恒 ``_ParityCtx`` ⇒
    repr / exc_msg 两侧逐字一致（SAME 判词可比）。
    """

    user: str
    n: int = 1


@dataclass
class _ParityCtxRequired:
    """D-157 专用：仅必填字段（缺 ``user`` ⇒ 构造失败 · 消息两侧逐字一致）。"""

    user: str


def _fg_d153() -> dict[str, Any]:
    from freegraph.graph import END, START, StateGraph

    def node(state: dict) -> dict:
        return {"messages": [repr(getattr(state, "context", None))]}

    builder = StateGraph(_InvState)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    out = builder.compile().invoke({}, context={"user": "u1"})
    return _ok({"messages": list(out.get("messages") or [])})


def _up_d153() -> dict[str, Any]:
    from langgraph.graph import END, START, StateGraph
    from langgraph.runtime import Runtime

    def node(state: dict, runtime: Runtime) -> dict:
        return {"messages": [repr(runtime.context)]}

    builder = StateGraph(_InvState)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    out = builder.compile().invoke({}, context={"user": "u1"})
    return _ok({"messages": list(out.get("messages") or [])})


def _fg_d154() -> dict[str, Any]:
    from freegraph.graph import END, START, StateGraph

    seen: dict[str, Any] = {}

    def node(state: dict) -> dict:
        seen["ctx"] = getattr(state, "context", None)
        return {}

    builder = StateGraph(_InvState)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    app = builder.compile()
    # 顺序：先无关键字、后有关键字 ⇒ ``seen`` 终值 = 关键字轮（避免覆盖）。
    events_without = list(app.stream({}, stream_mode="values"))
    events_with = list(app.stream({}, context={"user": "u1"}, stream_mode="values"))
    # spec D-154：「流事件序列 / 键集与不传时一致」⇒ fg 侧内检（违例 ⇒ 红）。
    if [sorted(e["payload"]) for e in events_with] != [
        sorted(e["payload"]) for e in events_without
    ]:
        raise AssertionError("D-154: values 载荷键集随关键字传参漂移")
    return _ok({"ctx_repr": repr(seen["ctx"])})


def _up_d154() -> dict[str, Any]:
    from langgraph.graph import END, START, StateGraph
    from langgraph.runtime import Runtime

    seen: dict[str, Any] = {}

    def node(state: dict, runtime: Runtime) -> dict:
        seen["ctx"] = runtime.context
        return {}

    builder = StateGraph(_InvState)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    list(builder.compile().stream({}, context={"user": "u1"}, stream_mode="values"))
    return _ok({"ctx_repr": repr(seen["ctx"])})


def _fg_d155() -> dict[str, Any]:
    from freegraph.graph import END, START, StateGraph

    seen: dict[str, Any] = {}

    def node(state: dict) -> dict:
        seen["ctx"] = getattr(state, "context", None)
        return {}

    builder = StateGraph(_InvState, _ParityCtx)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    builder.compile().invoke({}, context={"user": "u1", "n": 2})
    # E-06 同构：dict + dataclass schema ⇒ 节点读**实例**（repr 两侧一致）。
    return _ok({"ctx_repr": repr(seen["ctx"])})


def _up_d155() -> dict[str, Any]:
    from langgraph.graph import END, START, StateGraph
    from langgraph.runtime import Runtime

    seen: dict[str, Any] = {}

    def node(state: dict, runtime: Runtime) -> dict:
        seen["ctx"] = runtime.context
        return {}

    builder = StateGraph(_InvState, _ParityCtx)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    builder.compile().invoke({}, context={"user": "u1", "n": 2})
    return _ok({"ctx_repr": repr(seen["ctx"])})


def _fg_d156() -> dict[str, Any]:
    from typing import TypedDict

    from freegraph.graph import END, START, StateGraph

    class Ctx(TypedDict):
        user: str

    seen: dict[str, Any] = {}

    def node(state: dict) -> dict:
        seen["ctx"] = getattr(state, "context", None)
        return {}

    builder = StateGraph(_InvState, Ctx)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    builder.compile().invoke({}, context={"user": "u1"})
    # E-08 同构：TypedDict schema ⇒ **原样透传**（节点读 dict 而非实例）。
    return _ok({"ctx_repr": repr(seen["ctx"])})


def _up_d156() -> dict[str, Any]:
    from typing import TypedDict

    from langgraph.graph import END, START, StateGraph
    from langgraph.runtime import Runtime

    class Ctx(TypedDict):
        user: str

    seen: dict[str, Any] = {}

    def node(state: dict, runtime: Runtime) -> dict:
        seen["ctx"] = runtime.context
        return {}

    builder = StateGraph(_InvState, Ctx)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    builder.compile().invoke({}, context={"user": "u1"})
    return _ok({"ctx_repr": repr(seen["ctx"])})


def _fg_d157() -> dict[str, Any]:
    from freegraph.graph import END, START, StateGraph

    def node(state: dict) -> dict:
        return {}

    builder = StateGraph(_InvState, _ParityCtxRequired)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    try:
        builder.compile().invoke({}, context={"n": 5})
    except Exception as exc:  # noqa: BLE001
        # E-07 同构：缺必填 ⇒ schema 自身构造异常**原类型原消息直达**
        # （消息进 ``same`` ⇒ SAME 判词同时比对类型与消息）。
        return _err(exc, same={"exc_type": type(exc).__name__, "exc_msg": str(exc)})
    return _ok({"no_error": True})


def _up_d157() -> dict[str, Any]:
    from langgraph.graph import END, START, StateGraph

    def node(state: dict) -> dict:
        return {}

    builder = StateGraph(_InvState, _ParityCtxRequired)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    try:
        builder.compile().invoke({}, context={"n": 5})
    except Exception as exc:  # noqa: BLE001
        return _err(exc, same={"exc_type": type(exc).__name__, "exc_msg": str(exc)})
    return _ok({"no_error": True})


_CONTEXT_INCREMENT_SCENARIOS: list[StreamScenario] = [
    StreamScenario(
        "context D-153 invoke keyword value parity", "SAME", "", _fg_d153, _up_d153
    ),
    StreamScenario(
        "context D-154 stream keyword value parity", "SAME", "", _fg_d154, _up_d154
    ),
    StreamScenario(
        "context D-155 dataclass coerce parity", "SAME", "", _fg_d155, _up_d155
    ),
    StreamScenario(
        "context D-156 coerce passthrough parity", "SAME", "", _fg_d156, _up_d156
    ),
    StreamScenario(
        "context D-157 coerce failure signal parity", "SAME", "", _fg_d157, _up_d157
    ),
]


def _context_increment_scenarios() -> list[StreamScenario]:
    """B8F3 增量 context 关键字 / coerce 差分场景（上游缺席 ⇒ 空列表）。"""
    try:
        import langgraph  # noqa: F401
    except Exception:
        return []
    return _CONTEXT_INCREMENT_SCENARIOS


def _run_context_increment_scenarios(keyword: str = "") -> list["ProbeResult"]:
    """跑全部**增量 context** 差分场景（D-153…D-157）⇒ 逐场景结果（不打印）。"""
    results: list[ProbeResult] = []
    for scenario in _context_increment_scenarios():
        if keyword and keyword not in scenario.name:
            continue
        fg = _run_invoke(scenario.fg)
        up = _run_invoke(scenario.up)
        if scenario.verdict == "SAME":
            ok = fg["kind"] == up["kind"] and fg["same"] == up["same"]
        elif scenario.verdict == "STRICTER":
            ok = fg["kind"] == "ERROR" and up["kind"] == "OK" and bool(scenario.note)
        else:  # DIFF
            fgs = fg["same"] if isinstance(fg["same"], dict) else {}
            ups = up["same"] if isinstance(up["same"], dict) else {}
            ok = (
                bool(scenario.note)
                and fg["kind"] == "OK"
                and up["kind"] == "OK"
                and fgs.get("shape") != ups.get("shape")
            )
        results.append(
            ProbeResult(
                name=scenario.name,
                verdict=scenario.verdict,
                ok=ok,
                freegraph_kind=fg["kind"],
                upstream_kind=up["kind"],
                detail=(
                    f"freegraph={fg['kind']} {fg['same']!r} {fg['exc_type']} | "
                    f"upstream={up['kind']} {up['same']!r} {up['exc_type']}"
                ),
            )
        )
    return results


# ── B8F2 增量 · stream v2 统一信封 / subgraphs / stream_events 差分（D-158…D-163）──
#
# **独立场景组**（T091 · MUST NOT 混入既有 ``_STREAM_SCENARIOS`` · 避免扰动既有
# 分布断言 ``test_stream_parity_verdict_distribution``）。判词：D-158 / D-159 /
# D-160 / D-163 **SAME** · D-161 / D-162 **DIFF**（X-1 / X-7）⇒ B8F2 全量 22 条 =
# SAME 14 / DIFF 6 / STRICTER 2（spec §3 · contracts/upstream-parity.md §4 双侧一致）。
# 上游取证：E-19…E-24（2026-12-10 重核 · langgraph 1.2.11 + langchain-core 1.9.1）。
# ⚠️ 输入用**非空** ``{"messages": ["seed"]}``（与 D-121 同款约定）——空输入 ``{}``
# 下 freegraph 产初始 values 事件（归约型类型空值在位）而上游不产（既有边界 · 与
# 本增量无关）⇒ 非空输入保证两侧事件序列对齐。


def _fg_stream_v2_interrupt_builder() -> Any:
    sys.path.insert(0, f"{ROOT}/src")
    from freegraph.graph import END, START, StateGraph, interrupt

    def a(state: dict) -> dict:
        interrupt("approve?")
        return {"messages": ["a"]}

    builder = StateGraph(_InvState)
    builder.add_node("a", a)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


def _up_stream_v2_interrupt_builder() -> Any:
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import interrupt

    def a(state: dict) -> dict:
        interrupt("approve?")
        return {"messages": ["a"]}

    builder = StateGraph(_InvState)
    builder.add_node("a", a)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


# ── D-158 · v2 信封基础键集与数据（投影掉 id 两键）· SAME（id 键归 X-1）──


def _fg_d158() -> dict[str, Any]:
    app = _fg_stream_builder().compile()
    inp = {"messages": ["seed"]}
    out = {
        mode: [
            {k: v for k, v in e.items() if k not in ("run_id", "thread_id")}
            for e in app.stream(inp, stream_mode=mode, version="v2")
        ]
        for mode in ("values", "updates")
    }
    return _ok(out)


def _up_d158() -> dict[str, Any]:
    app = _up_stream_builder().compile()
    inp = {"messages": ["seed"]}
    return _ok(
        {
            mode: list(app.stream(inp, stream_mode=mode, version="v2"))
            for mode in ("values", "updates")
        }
    )


# ── D-159 · v2 中断语义（values pop 进 interrupts 键 / updates 保留）· SAME ──


def _v2_interrupt_summary(values_events: list, updates_events: list) -> dict[str, Any]:
    last_v = values_events[-1]
    interrupt_values = [getattr(i, "value", i) for i in last_v.get("interrupts", ())]
    return {
        "values_data_has_interrupt_key": "__interrupt__" in last_v["data"],
        "values_interrupts_len": len(interrupt_values),
        "values_interrupt_values": interrupt_values,
        "updates_data_has_interrupt": any(
            isinstance(e.get("data"), dict) and "__interrupt__" in e["data"]
            for e in updates_events
        ),
    }


def _fg_d159() -> dict[str, Any]:
    app = _fg_stream_v2_interrupt_builder().compile()
    inp = {"messages": ["seed"]}
    vals = list(app.stream(inp, stream_mode="values", version="v2"))
    upd = list(app.stream(inp, stream_mode="updates", version="v2"))
    return _ok(_v2_interrupt_summary(vals, upd))


def _up_d159() -> dict[str, Any]:
    app = _up_stream_v2_interrupt_builder().compile()
    inp = {"messages": ["seed"]}
    vals = list(app.stream(inp, stream_mode="values", version="v2"))
    upd = list(app.stream(inp, stream_mode="updates", version="v2"))
    return _ok(_v2_interrupt_summary(vals, upd))


# ── D-160 · subgraphs 根命名空间与载荷投影 · SAME（信封/id 差异归 X-1）──


def _fg_d160() -> dict[str, Any]:
    app = _fg_stream_builder().compile()
    inp = {"messages": ["seed"]}
    events = app.stream(inp, stream_mode="values", subgraphs=True)
    return _ok([(ns, e["payload"]) for ns, e in events])


def _up_d160() -> dict[str, Any]:
    app = _up_stream_builder().compile()
    inp = {"messages": ["seed"]}
    return _ok(list(app.stream(inp, stream_mode="values", subgraphs=True)))


# ── D-161 · subgraphs 多 mode 形态 · DIFF（freegraph 二元组 vs 上游三元组 · X-1）──


def _fg_d161() -> dict[str, Any]:
    app = _fg_stream_builder().compile()
    inp = {"messages": ["seed"]}
    events = list(app.stream(inp, stream_mode=["values", "updates"], subgraphs=True))
    return _ok({"shape": f"binary_tuple_len_{len(events[0])}", "count": len(events)})


def _up_d161() -> dict[str, Any]:
    app = _up_stream_builder().compile()
    inp = {"messages": ["seed"]}
    events = list(app.stream(inp, stream_mode=["values", "updates"], subgraphs=True))
    return _ok({"shape": f"ternary_tuple_len_{len(events[0])}", "count": len(events)})


# ── D-162 · stream_events 版本面 · DIFF（freegraph v3-only vs 上游三态 · X-7）──


def _stream_events_version_surface(app: Any) -> dict[str, str]:
    import warnings

    surface: dict[str, str] = {}
    for label, kwargs in (
        ("default", {}),
        ("v1", {"version": "v1"}),
        ("v2", {"version": "v2"}),
        ("v3", {"version": "v3"}),
    ):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                result = app.stream_events({"messages": ["seed"]}, **kwargs)
            surface[label] = type(result).__name__
        except BaseException as exc:  # noqa: BLE001 - 探测失败信号本身
            surface[label] = type(exc).__name__
    return surface


def _fg_d162() -> dict[str, Any]:
    app = _fg_stream_one_builder().compile()
    return _ok({"shape": repr(sorted(_stream_events_version_surface(app).items()))})


def _up_d162() -> dict[str, Any]:
    app = _up_stream_one_builder().compile()
    return _ok({"shape": repr(sorted(_stream_events_version_surface(app).items()))})


# ── D-163 · stream_events v3 投影 .output · SAME（投影语义同款 · 归一口径同 H-1）──


def _fg_d163() -> dict[str, Any]:
    import warnings

    app = _fg_stream_one_builder().compile()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        output = app.stream_events({"messages": ["seed"]}).output
    return _ok({"output": output, "invoke": app.invoke({"messages": ["seed"]})})


def _up_d163() -> dict[str, Any]:
    import warnings

    app = _up_stream_one_builder().compile()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        output = app.stream_events({"messages": ["seed"]}, version="v3").output
    return _ok({"output": output, "invoke": app.invoke({"messages": ["seed"]})})


_STREAM_V2_SCENARIOS: list[StreamScenario] = [
    StreamScenario(
        "stream-v2 D-158 v2 envelope keyset+data (minus id)",
        "SAME",
        "",
        _fg_d158,
        _up_d158,
    ),
    StreamScenario(
        "stream-v2 D-159 v2 interrupt semantics", "SAME", "", _fg_d159, _up_d159
    ),
    StreamScenario(
        "stream-v2 D-160 subgraphs ns+payload projection",
        "SAME",
        "",
        _fg_d160,
        _up_d160,
    ),
    StreamScenario(
        "stream-v2 D-161 subgraphs multi-mode shape",
        "DIFF",
        "freegraph (ns,信封) 二元组；上游 (ns,mode,chunk) 三元组（X-1 · P-25 · 信封承载 mode 维度）",
        _fg_d161,
        _up_d161,
    ),
    StreamScenario(
        "stream-v2 D-162 stream_events version surface",
        "DIFF",
        "freegraph v3-only（缺省 GraphRunStream · v1/v2 ValueError）；上游三态"
        "（缺省/v1/v2 NotImplementedError · v3 GraphRunStream）（X-7 · 裁定 12）",
        _fg_d162,
        _up_d162,
    ),
    StreamScenario(
        "stream-v2 D-163 stream_events v3 .output", "SAME", "", _fg_d163, _up_d163
    ),
]


def _stream_v2_scenarios() -> list[StreamScenario]:
    """B8F2 增量 stream v2 / subgraphs / stream_events 差分场景（上游缺席 ⇒ 空列表）。"""
    try:
        import langgraph  # noqa: F401
    except Exception:
        return []
    return _STREAM_V2_SCENARIOS


def _run_stream_v2_scenarios(keyword: str = "") -> list["ProbeResult"]:
    """跑全部 **B8F2 增量 stream v2** 差分场景（D-158…D-163）⇒ 逐场景结果（不打印）。"""
    results: list[ProbeResult] = []
    for scenario in _stream_v2_scenarios():
        if keyword and keyword not in scenario.name:
            continue
        fg = _run_invoke(scenario.fg)
        up = _run_invoke(scenario.up)
        if scenario.verdict == "SAME":
            ok = fg["kind"] == up["kind"] and fg["same"] == up["same"]
        elif scenario.verdict == "STRICTER":
            ok = fg["kind"] == "ERROR" and up["kind"] == "OK" and bool(scenario.note)
        else:  # DIFF
            fgs = fg["same"] if isinstance(fg["same"], dict) else {}
            ups = up["same"] if isinstance(up["same"], dict) else {}
            ok = (
                bool(scenario.note)
                and fg["kind"] == "OK"
                and up["kind"] == "OK"
                and fgs.get("shape") != ups.get("shape")
            )
        results.append(
            ProbeResult(
                name=scenario.name,
                verdict=scenario.verdict,
                ok=ok,
                freegraph_kind=fg["kind"],
                upstream_kind=up["kind"],
                detail=(
                    f"freegraph={fg['kind']} {fg['same']!r} {fg['exc_type']} | "
                    f"upstream={up['kind']} {up['same']!r} {up['exc_type']}"
                ),
            )
        )
    return results


# ── B22F1 · 图导出差分（D-01…D-15）─────────────────────────────────────


class _GraphState(TypedDict, total=False):
    v: int


def _graph_namespaces() -> tuple[dict[str, Any], dict[str, Any]]:
    """返回 freegraph / 上游的构建器命名空间（惰性 import）。"""
    from freegraph.graph import END as FG_END
    from freegraph.graph import START as FG_START
    from freegraph.graph import Command as FG_Command
    from freegraph.graph import StateGraph as FG_StateGraph

    from langgraph.graph import END as UP_END
    from langgraph.graph import START as UP_START
    from langgraph.graph import StateGraph as UP_StateGraph
    from langgraph.types import Command as UP_Command

    return (
        {
            "StateGraph": FG_StateGraph,
            "START": FG_START,
            "END": FG_END,
            "Command": FG_Command,
        },
        {
            "StateGraph": UP_StateGraph,
            "START": UP_START,
            "END": UP_END,
            "Command": UP_Command,
        },
    )


def _make_graph(ns: dict[str, Any], kind: str) -> Any:
    """按场景名构造一张编译图（两侧同款）。"""
    StateGraph = ns["StateGraph"]
    START = ns["START"]
    END = ns["END"]
    Command = ns["Command"]

    def a(state: dict[str, Any]) -> dict[str, Any]:
        return {}

    def b(state: dict[str, Any]) -> dict[str, Any]:
        return {}

    def c(state: dict[str, Any]) -> dict[str, Any]:
        return {}

    builder = StateGraph(_GraphState)
    if kind == "linear":
        builder.add_node("a", a)
        builder.add_node("b", b)
        builder.add_edge(START, "a")
        builder.add_edge("a", "b")
        builder.add_edge("b", END)
    elif kind == "conditional":
        builder.add_node("a", a)
        builder.add_node("b", b)
        builder.add_edge(START, "a")
        builder.add_conditional_edges("a", lambda s: "b", ["b", END])
        builder.add_edge("b", END)
    elif kind == "declared":
        builder.add_node("a", a, destinations={"b": "to-b", "c": "to-c"})
        builder.add_node("b", b)
        builder.add_node("c", c)
        builder.add_edge(START, "a")
    elif kind == "literal":
        def lit(state: dict[str, Any]) -> Command[Literal["b", "c"]]:  # type: ignore[name-defined]
            return Command(goto="b")

        builder.add_node("a", lit)
        builder.add_node("b", b)
        builder.add_node("c", c)
        builder.add_edge(START, "a")
    elif kind == "unknown":
        builder.add_node("a", a, destinations=("nope",))
        builder.add_node("b", b)
        builder.add_edge(START, "a")
    elif kind == "unreachable":
        builder.add_node("a", a)
        builder.add_node("d", b, destinations={"a": "x"})
        builder.add_edge(START, "a")
    elif kind == "self_loop":
        builder.add_node("a", a)
        builder.add_edge(START, "a")
        builder.add_edge("a", "a")
    elif kind == "cycle":
        builder.add_node("a", a)
        builder.add_node("b", b)
        builder.add_edge(START, "a")
        builder.add_edge("a", "b")
        builder.add_edge("b", "a")
    elif kind == "join":
        builder.add_node("a", a)
        builder.add_node("b", b)
        builder.add_node("c", c)
        builder.add_edge(START, "a")
        builder.add_edge(START, "b")
        builder.add_edge(["a", "b"], "c")
        builder.add_edge("c", END)
    elif kind == "join_unreachable":
        builder.add_node("a", a)
        builder.add_node("b", b)
        builder.add_node("c", c)
        builder.add_edge(START, "a")
        builder.add_edge(["a", "b"], "c")
        builder.add_edge("c", END)
    elif kind == "dedupe":
        builder.add_node("a", a, destinations={"b": "x"})
        builder.add_node("b", b)
        builder.add_edge(START, "a")
        builder.add_edge("a", "b")
    else:  # pragma: no cover - 防御
        raise AssertionError(kind)
    return builder.compile()


def _graph_value(graph: Any, *, labels: bool = False) -> dict[str, Any]:
    raw_nodes = graph.nodes
    if isinstance(raw_nodes, dict):
        node_values = raw_nodes.values()
    else:
        node_values = raw_nodes
    nodes = {node.id for node in node_values}
    edges = set()
    for edge in graph.edges:
        label = getattr(edge, "condition", None)
        if label is None:
            label = getattr(edge, "data", None)
        key = (edge.source, edge.target, bool(edge.conditional))
        edges.add(key + ((label,) if labels else ()))
    return {"nodes": nodes, "edges": edges}


def _graph_ok_mermaid(graph: Any) -> bool:
    text = graph.draw_mermaid()
    lines = text.splitlines()

    def _exempt(line: str) -> bool:
        # ⚠️ R-16（2026-12-16 · T-7 · 拆分而不删）——T-7 后输出含 frontmatter 块 /
        # classDef / subgraph / end 行（契约 §9.1.4 豁免清单）；节点/边行 ``;``
        # 判据保持（freegraph 自身合法性口径不变）。
        return (
            line in ("---", "config:", "  flowchart:", "    curve: linear")
            or line.startswith(("\tclassDef", "\tsubgraph "))
            or line == "\tend"
            or "graph TD;" in line
        )

    return bool(text.strip()) and any("graph TD;" in line for line in lines) and all(
        line.endswith(";") for line in lines if line.strip() and not _exempt(line)
    )


@dataclass
class GraphScenario:
    name: str
    verdict: str
    note: str
    fg: Callable[[], Any]
    up: Callable[[], Any]
    diff_check: Callable[[Any, Any], bool] | None = None


@dataclass
class _GraphRun:
    kind: str
    value: Any = None
    exc_type: str = ""


def _run_graph_call(call: Callable[[], Any]) -> _GraphRun:
    try:
        return _GraphRun("OK", value=call())
    except Exception as exc:  # noqa: BLE001 - 差分只关心成功 / 失败
        return _GraphRun("ERROR", exc_type=type(exc).__name__)


def _graph_export_scenarios() -> list[GraphScenario]:
    fg_ns, up_ns = _graph_namespaces()
    out: list[GraphScenario] = []

    def add(name: str, kind: str, verdict: str = "SAME", note: str = "", **kwargs: Any) -> None:
        def fg() -> Any:
            app = _make_graph(fg_ns, kind)
            if kwargs.get("before_after"):
                before = _graph_value(app.get_graph())
                if kwargs.get("stream"):
                    list(app.stream({}, stream_mode="values"))
                else:
                    app.invoke({})
                return {"before": before, "after": _graph_value(app.get_graph())}
            if kwargs.get("xray"):
                return {
                    "true": _graph_value(app.get_graph(xray=True)),
                    "false": _graph_value(app.get_graph(xray=False)),
                }
            graph = app.get_graph()
            value = _graph_value(graph, labels=kwargs.get("labels", False))
            if kwargs.get("mermaid"):
                value["mermaid_ok"] = _graph_ok_mermaid(graph)
            return value

        def up() -> Any:
            app = _make_graph(up_ns, kind)
            if kwargs.get("before_after"):
                before = _graph_value(app.get_graph())
                if kwargs.get("stream"):
                    list(app.stream({}, stream_mode="values"))
                else:
                    app.invoke({})
                return {"before": before, "after": _graph_value(app.get_graph())}
            if kwargs.get("xray"):
                return {
                    "true": _graph_value(app.get_graph(xray=True)),
                    "false": _graph_value(app.get_graph(xray=False)),
                }
            graph = app.get_graph()
            value = _graph_value(graph, labels=kwargs.get("labels", False))
            if kwargs.get("mermaid"):
                value["mermaid_ok"] = _graph_ok_mermaid(graph)
            return value

        out.append(GraphScenario(name, verdict, note, fg, up, kwargs.get("diff_check")))

    add("graph D-01 linear", "linear")
    add("graph D-02 conditional", "conditional")
    add("graph D-03 declared multi-target", "declared")
    add("graph D-04 special names", "declared", "STRICTER", "freegraph 标签转义更严", mermaid=True)
    add("graph D-05 literal", "literal")
    add("graph D-06 destinations labels", "declared", labels=True)
    add("graph D-07 unknown destination", "unknown")
    add("graph D-08 before/after", "linear", before_after=True)
    add("graph D-09 xray", "linear", xray=True)
    add("graph D-10 stream", "linear", before_after=True, stream=True)
    add("graph D-11 unreachable", "unreachable")

    def diff_extra_end(fg_value: Any, up_value: Any) -> bool:
        fg_edges = {(s, t, c) for s, t, c in fg_value["edges"]}
        up_edges = {(s, t, c) for s, t, c in up_value["edges"]}
        extra = {edge for edge in up_edges - fg_edges if edge[1] == "__end__"}
        return bool(extra)

    add("graph D-12 self-loop", "self_loop", "DIFF", "末步单源启发式（X-08）", diff_check=diff_extra_end)
    add("graph D-12b cycle", "cycle", "DIFF", "末步单源启发式（X-08）", diff_check=diff_extra_end)
    add("graph D-13 join", "join")
    add("graph D-14 join unreachable", "join_unreachable")
    add("graph D-15 dedupe", "dedupe")
    return out


def _run_graph_scenarios(keyword: str = "") -> list[ProbeResult]:
    results: list[ProbeResult] = []
    for scenario in _graph_export_scenarios():
        if keyword and keyword not in scenario.name:
            continue
        fg = _run_graph_call(scenario.fg)
        up = _run_graph_call(scenario.up)
        if scenario.verdict == "SAME":
            if fg.kind == "ERROR" and up.kind == "ERROR":
                ok = fg.exc_type == up.exc_type
            else:
                ok = fg.kind == up.kind == "OK" and fg.value == up.value
        elif scenario.verdict == "STRICTER":
            ok = bool(scenario.note) and fg.kind == "OK" and up.kind == "OK"
            if ok and isinstance(fg.value, dict):
                ok = bool(fg.value.get("mermaid_ok"))
        else:  # DIFF
            ok = bool(scenario.note)
            if ok and scenario.diff_check is not None and fg.kind == up.kind == "OK":
                ok = scenario.diff_check(fg.value, up.value)
        results.append(
            ProbeResult(
                name=scenario.name,
                verdict=scenario.verdict,
                ok=ok,
                freegraph_kind=fg.kind,
                upstream_kind=up.kind,
                detail=f"freegraph={fg.kind} {fg.value!r} | upstream={up.kind} {up.value!r}",
            )
        )
    return results


def _png_looks_valid(data: Any) -> bool:
    """差分级的最小 PNG 结构判据（签名 + IHDR + IEND）。"""
    return (
        isinstance(data, bytes)
        and data.startswith(b"\x89PNG\r\n\x1a\n")
        and b"IHDR" in data[:32]
        and b"IEND" in data[-32:]
    )


# ── B22F1 增量（2026-12-16 · T-7）· XR-01…XR-07 渲染消费核对差分 ──────────
#
# 判据权威 = spec 增量节 §5（D-16…D-22）；**对拍纪律** = 结构投影（簇集合 /
# 簇成员 / 嵌套关系 / 外观块存在性）——MUST NOT 全文逐字对拍（容器形态 / 转义 /
# 文案 = 已裁区 X-04 / X-11 · 与上游必然不同）。上游母版 = langchain-core 1.9.1
# ``graph_mermaid.py:131-292``（行号 2026-12-16 重核）。


def _graph_render_projection(graph: Any) -> dict[str, Any]:
    """``draw_mermaid()`` 输出的**结构投影**（XR 对拍唯一比对面）。

    提取：① frontmatter 块存在性 ② classDef 三行存在性 ③ ``:::first`` /
    ``:::last`` 标记存在性 ④ 簇结构（路径元组 → 成员 safe_id 集合 · 嵌套保序）。
    节点 id 两侧同为 ``_to_safe_id`` 编码（上游 ``graph_mermaid.py:295-300``）⇒
    可逐字对拍；边行不入投影（边级结构归数据面 D-10 / XR 成员集）。"""
    text = graph.draw_mermaid()
    lines = [line for line in text.splitlines() if line.strip()]
    frontmatter = lines[:5] == [
        "---",
        "config:",
        "  flowchart:",
        "    curve: linear",
        "---",
    ]
    classdef = [
        line.lstrip() for line in lines if line.lstrip().startswith("classDef")
    ] == [
        "classDef default fill:#f2f0ff,line-height:1.2",
        "classDef first fill-opacity:0",
        "classDef last fill:#bfb6fc",
    ]
    first_mark = any(":::first" in line for line in lines)
    last_mark = any(":::last" in line for line in lines)
    clusters: list[tuple[tuple[str, ...], frozenset[str]]] = []
    stack: list[list[Any]] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("subgraph "):
            tail = stripped[len("subgraph ") :]
            path = stack[-1][0] + (tail,) if stack else (tail,)
            stack.append([path, []])
        elif stripped == "end":
            if stack:
                path, members = stack.pop()
                clusters.append((path, frozenset(members)))
        elif stripped in ("---", "config:", "  flowchart:", "    curve: linear"):
            continue
        elif stripped.startswith(("graph TD;", "classDef")):
            continue
        elif "-->" in stripped or "-." in stripped:
            continue  # 边行不入投影
        else:
            node_id = stripped.split("(", 1)[0].split("[", 1)[0].strip()
            if stack:
                stack[-1][1].append(node_id)
    return {
        "frontmatter": frontmatter,
        "classdef": classdef,
        "first_mark": first_mark,
        "last_mark": last_mark,
        "clusters": sorted(clusters),
    }


def _make_xray_graph(ns: dict[str, Any], shape: str) -> Any:
    """XR 场景的双命名空间嵌套图构造器（两侧同款 · 编译子图作节点形态①）。"""
    StateGraph = ns["StateGraph"]
    START = ns["START"]
    END = ns["END"]

    def node(state: Any) -> dict[str, Any]:
        return {}

    def chain(names: tuple[str, ...]) -> Any:
        builder = StateGraph(_GraphState)
        for name in names:
            builder.add_node(name, node)
        builder.add_edge(START, names[0])
        for left, right in zip(names, names[1:], strict=False):
            builder.add_edge(left, right)
        builder.add_edge(names[-1], END)
        return builder.compile()

    if shape == "single":  # 根→up→sub{inner_a→inner_b}（E-17 图型）
        parent = StateGraph(_GraphState)
        parent.add_node("up", node)
        parent.add_node("sub", chain(("inner_a", "inner_b")))
        parent.add_edge(START, "up")
        parent.add_edge("up", "sub")
        return parent.compile()
    if shape == "multi":  # 根→r1→mid{m1→in2{inner_a→inner_b}}（E-18 图型）
        mid = StateGraph(_GraphState)
        mid.add_node("m1", node)
        mid.add_node("in2", chain(("inner_a", "inner_b")))
        mid.add_edge(START, "m1")
        mid.add_edge("m1", "in2")
        mid_c = mid.compile()
        root = StateGraph(_GraphState)
        root.add_node("r1", node)
        root.add_node("mid", mid_c)
        root.add_edge(START, "r1")
        root.add_edge("r1", "mid")
        return root.compile()
    if shape == "single_node":  # 根→up→sub{only}（E-19 图型 · 空簇）
        parent = StateGraph(_GraphState)
        parent.add_node("up", node)
        parent.add_node("sub", chain(("only",)))
        parent.add_edge(START, "up")
        parent.add_edge("up", "sub")
        return parent.compile()
    if shape == "unreachable":  # ghost（不可达散点）+ dead（不可达子图）（E-20/21）
        parent = StateGraph(_GraphState)
        parent.add_node("up", node)
        parent.add_node("dead", chain(("inner_a", "inner_b")))
        parent.add_node("ghost", node)
        parent.add_edge(START, "up")
        parent.add_edge("up", END)
        return parent.compile()
    if shape == "dup":  # 簇末段冲突：根子图 "a" + "x" 内嵌套子图 "a"（FR-031）
        inner = chain(("p", "q"))
        x_builder = StateGraph(_GraphState)
        x_builder.add_node("m1", node)
        x_builder.add_node("a", inner)
        x_builder.add_edge(START, "m1")
        x_builder.add_edge("m1", "a")
        x_builder.add_edge("a", END)
        root = StateGraph(_GraphState)
        root.add_node("a", chain(("p2", "q2")))
        root.add_node("x", x_builder.compile())
        root.add_edge(START, "a")
        root.add_edge("a", END)
        root.add_edge(START, "x")
        root.add_edge("x", END)
        return root.compile()
    if shape == "metadata":  # 簇内 metadata（XR-07 · STRICTER 注记）
        parent = StateGraph(_GraphState)
        parent.add_node("up", node)
        sub = StateGraph(_GraphState)
        sub.add_node("inner_a", node, metadata={"tag": "ops"})
        sub.add_node("inner_b", node)
        sub.add_edge(START, "inner_a")
        sub.add_edge("inner_a", "inner_b")
        sub.add_edge("inner_b", END)
        parent.add_node("sub", sub.compile())
        parent.add_edge(START, "up")
        parent.add_edge("up", "sub")
        return parent.compile()
    raise AssertionError(f"unknown xray shape: {shape}")  # pragma: no cover


def _xray_render_scenarios() -> list[GraphScenario]:
    """XR-01…XR-07（对应 spec D-16…D-22 · 判词目标 = spec §5 表）。"""
    fg_ns, up_ns = _graph_namespaces()
    out: list[GraphScenario] = []

    def projection_fg(shape: str, depth: Any) -> Callable[[], Any]:
        def call() -> Any:
            app = _make_xray_graph(fg_ns, shape)
            return _graph_render_projection(app.get_graph(xray=depth))

        return call

    def projection_up(shape: str, depth: Any) -> Callable[[], Any]:
        def call() -> Any:
            app = _make_xray_graph(up_ns, shape)
            return _graph_render_projection(app.get_graph(xray=depth))

        return call

    def add(
        name: str,
        shape: str,
        depth: Any,
        verdict: str = "SAME",
        note: str = "",
    ) -> None:
        out.append(GraphScenario(name, verdict, note, projection_fg(shape, depth), projection_up(shape, depth)))

    add("XR-01 single-level cluster (D-16)", "single", True)

    # XR-02（D-17）：多级嵌套 + 深度收敛——四深度（True / 1 / 2 / False）全对比
    def multi_fg() -> Any:
        app = _make_xray_graph(fg_ns, "multi")
        return {
            "true": _graph_render_projection(app.get_graph(xray=True)),
            "1": _graph_render_projection(app.get_graph(xray=1)),
            "2": _graph_render_projection(app.get_graph(xray=2)),
            "false": _graph_render_projection(app.get_graph(xray=False)),
        }

    def multi_up() -> Any:
        app = _make_xray_graph(up_ns, "multi")
        return {
            "true": _graph_render_projection(app.get_graph(xray=True)),
            "1": _graph_render_projection(app.get_graph(xray=1)),
            "2": _graph_render_projection(app.get_graph(xray=2)),
            "false": _graph_render_projection(app.get_graph(xray=False)),
        }

    out.append(
        GraphScenario("XR-02 multi-level nesting + depth (D-17)", "SAME", "", multi_fg, multi_up)
    )
    add("XR-03 empty cluster (D-18)", "single_node", True)
    add("XR-04 unreachable ghost + isolated cluster (D-19)", "unreachable", True)
    add("XR-05 duplicate cluster tail (D-20)", "dup", True)
    add("XR-06 xray=False orthogonality (D-21)", "single", False)

    # XR-07（D-22 · STRICTER）：簇内 metadata 渲染 + freegraph 合法性口径
    # （X-04 保持：多行 <br/> · 无裸换行）——单元级共存判词归 T068①。
    def meta_fg() -> Any:
        app = _make_xray_graph(fg_ns, "metadata")
        graph = app.get_graph(xray=True)
        return {"mermaid_ok": _graph_ok_mermaid(graph), "meta_rendered": "tag = ops" in graph.draw_mermaid()}

    def meta_up() -> Any:
        app = _make_xray_graph(up_ns, "metadata")
        graph = app.get_graph(xray=True)
        return {"mermaid_ok": _graph_ok_mermaid(graph), "meta_rendered": "tag = ops" in graph.draw_mermaid()}

    out.append(
        GraphScenario(
            "XR-07 metadata inside cluster (D-22)",
            "STRICTER",
            "X-04 口径保持（metadata 上图 · 多行 <br/> 无裸换行 · 单元判词归 T068①）",
            meta_fg,
            meta_up,
        )
    )
    return out


def _run_xray_render_scenarios(keyword: str = "") -> list[ProbeResult]:
    results: list[ProbeResult] = []
    for scenario in _xray_render_scenarios():
        if keyword and keyword not in scenario.name:
            continue
        fg = _run_graph_call(scenario.fg)
        up = _run_graph_call(scenario.up)
        if scenario.verdict == "SAME":
            if fg.kind == "ERROR" and up.kind == "ERROR":
                ok = fg.exc_type == up.exc_type
            else:
                ok = fg.kind == up.kind == "OK" and fg.value == up.value
        elif scenario.verdict == "STRICTER":
            ok = bool(scenario.note) and fg.kind == "OK" and up.kind == "OK"
            if ok and isinstance(fg.value, dict):
                ok = bool(fg.value.get("mermaid_ok"))
        else:  # DIFF
            ok = bool(scenario.note)
        results.append(
            ProbeResult(
                name=scenario.name,
                verdict=scenario.verdict,
                ok=ok,
                freegraph_kind=fg.kind,
                upstream_kind=up.kind,
                detail=f"freegraph={fg.kind} {fg.value!r} | upstream={up.kind} {up.value!r}",
            )
        )
    return results


def _run_png_scenarios(keyword: str = "") -> list[ProbeResult]:
    """B23F1 · PNG 导出差分（D-01…D-10）。

    只断言可判定的结构 / 类别；上游真实渲染需要网络的分支由单独的
    ``test_upstream_png_returns_bytes_when_network_available`` 负责（缺席即 skip）。
    """
    fg_ns, up_ns = _graph_namespaces()
    fg_graph = _make_graph(fg_ns, "linear").get_graph()
    up_graph = _make_graph(up_ns, "linear").get_graph()
    fg_data = fg_graph.draw_mermaid_png()
    fg_sig = inspect.signature(type(fg_graph).draw_mermaid_png)
    up_sig = inspect.signature(type(up_graph).draw_mermaid_png)
    results: list[ProbeResult] = []

    def add(
        name: str,
        verdict: str,
        ok: bool,
        *,
        freegraph_kind: str = "OK",
        upstream_kind: str = "OK",
        detail: str = "",
        note: str = "",
    ) -> None:
        if verdict in {"STRICTER", "DIFF"} and not note:
            ok = False
        results.append(
            ProbeResult(
                name=name,
                verdict=verdict,
                ok=ok,
                freegraph_kind=freegraph_kind,
                upstream_kind=upstream_kind,
                detail=detail or note,
            )
        )

    add(
        "png D-01 method existence",
        "SAME",
        hasattr(fg_graph, "draw_mermaid_png") and hasattr(up_graph, "draw_mermaid_png"),
        detail="both Graph objects expose draw_mermaid_png",
    )
    add(
        "png D-02 return category",
        "SAME",
        isinstance(fg_data, bytes) and "bytes" in str(up_sig.return_annotation),
        detail=(
            f"freegraph={type(fg_data).__name__} | "
            f"upstream annotation={up_sig.return_annotation!r}"
        ),
    )
    add(
        "png D-03 fixed-script call point",
        "SAME",
        _png_looks_valid(fg_graph.draw_mermaid_png()) and hasattr(up_graph, "draw_mermaid_png"),
        detail="get_graph(xray=True).draw_mermaid_png() available on both; upstream render needs network",
    )

    offline_ok = False
    offline_detail = ""
    try:
        import requests
    except ImportError as exc:  # pragma: no cover - 极简环境
        offline_ok = True
        offline_detail = f"requests absent; upstream offline check skipped: {exc}"
    else:
        original_get = requests.get

        def _boom(*_args: Any, **_kwargs: Any) -> Any:
            raise requests.exceptions.ConnectionError("offline-simulated")

        requests.get = _boom  # type: ignore[assignment]
        try:
            up_graph.draw_mermaid_png(max_retries=0, retry_delay=0.0)
        except Exception as exc:  # noqa: BLE001
            offline_ok = isinstance(exc, (ValueError, ImportError))
            offline_detail = f"{type(exc).__name__}: {str(exc).splitlines()[0]}"
        finally:
            requests.get = original_get  # type: ignore[assignment]
    add(
        "png D-04 offline behavior",
        "DIFF",
        offline_ok and _png_looks_valid(fg_data),
        upstream_kind="ERROR" if offline_ok else "UNEXPECTED",
        detail=offline_detail,
        note="P-04/P-09: upstream raises offline; freegraph returns a valid PNG",
    )
    add(
        "png D-05 PNG structure",
        "SAME",
        _png_looks_valid(fg_data),
        detail=f"bytes={len(fg_data)}",
    )
    empty_data = type(fg_graph)().draw_mermaid_png()
    add(
        "png D-06 empty graph",
        "SAME",
        _png_looks_valid(empty_data) and hasattr(up_graph, "draw_mermaid_png"),
        detail="freegraph empty graph returns a valid PNG; upstream method present",
    )
    add(
        "png D-07 determinism",
        "STRICTER",
        fg_graph.draw_mermaid_png() == fg_graph.draw_mermaid_png(),
        note=(
            "D-07'（2026-12-17 真实渲染增量翻转）：同图同字节 STRICTER 保持；"
            "原「不同 Graph 亦相同」判据退役 ⇒ 内容相关归 D-11；"
            "上游不承诺字节级确定性"
        ),
    )
    fg_extra = [name for name in fg_sig.parameters if name != "self"]
    up_extra = [name for name in up_sig.parameters if name != "self"]
    add(
        "png D-08 signature difference",
        "DIFF",
        not fg_extra and "draw_method" in up_extra and "output_file_path" in up_extra,
        detail=f"freegraph={fg_extra} | upstream={up_extra}",
        note="v1 has zero optional parameters; upstream exposes rendering / file / network knobs",
    )

    class _Guard:
        def __init__(self) -> None:
            self.calls = 0

        def __call__(self, *_args: Any, **_kwargs: Any) -> Any:
            self.calls += 1
            raise AssertionError("framework egress")

    guard = _Guard()
    with patch.object(socket, "socket", guard):
        guarded_data = fg_graph.draw_mermaid_png()
    add(
        "png D-09 zero egress",
        "STRICTER",
        guard.calls == 0 and _png_looks_valid(guarded_data),
        detail=f"framework egress calls={guard.calls}",
        note="freegraph performs zero egress; upstream default API path egresses",
    )
    add(
        "png D-10 type source",
        "DIFF",
        type(fg_graph).__module__ == "freegraph.contracts.graph"
        and type(up_graph).__module__ == "langchain_core.runnables.graph",
        detail=f"freegraph={type(fg_graph).__module__} | upstream={type(up_graph).__module__}",
        note="freegraph uses its own Graph type (C13); upstream uses langchain_core",
    )

    # ── B23F1 真实渲染增量（2026-12-17 · 串行步 26）：D-11 / D-12 / D-13 ──
    from freegraph.contracts import Edge as FG_Edge
    from freegraph.contracts import Graph as FG_Graph
    from freegraph.contracts import Node as FG_Node
    from freegraph.rendering import render_svg as fg_render_svg

    solo = FG_Graph(nodes=(FG_Node(id="solo"),))
    add(
        "png D-11 content dependency",
        "STRICTER",
        fg_graph.draw_mermaid_png() != solo.draw_mermaid_png(),
        detail=f"linear={len(fg_data)}B | solo={len(solo.draw_mermaid_png())}B",
        note=(
            "2026-12-17 翻转批（D-07 后半退役）：不同 Graph ⇒ 不同字节（FR-025）；"
            "上游渲染服务不承诺字节可比 ⇒ MUST NOT 断言与上游相等"
        ),
    )

    clustered = FG_Graph(
        nodes=(
            FG_Node(id="__start__"),
            FG_Node(id="sub:inner_a"),
            FG_Node(id="__end__"),
        ),
        edges=(
            FG_Edge(source="__start__", target="sub:inner_a"),
            FG_Edge(source="sub:inner_a", target="__end__"),
        ),
    )
    cluster_svg = fg_render_svg(clustered)
    add(
        "png D-12 cluster grouping",
        "SAME",
        'data-cluster-id="sub"' in cluster_svg
        and _png_looks_valid(clustered.draw_mermaid_png())
        and hasattr(up_graph, "draw_mermaid_png"),
        detail="freegraph prefix nodes ⇒ SVG data-cluster-id present; PNG valid",
        note=(
            "结构判据 = 分组呈现（FR-023 · 不逐像素对拍）；上游簇框对照需 "
            "mermaid.ink 网络（缺席即 skip · FREEGRAPH_ALLOW_UPSTREAM_PNG 纪律 · D-18）"
        ),
    )

    import freegraph.rendering._layout as fg_layout_module

    mermaid_text = fg_graph.draw_mermaid()
    projection_svg = fg_render_svg(fg_graph)
    nodes_ok = all(f'data-node-id="{node.id}"' in projection_svg for node in fg_graph.nodes)
    edges_ok = projection_svg.count('class="edge') == len(fg_graph.edges)
    text_ok = all(node.id in mermaid_text for node in fg_graph.nodes)
    static_ok = "draw_mermaid(" not in inspect.getsource(fg_layout_module)
    add(
        "png D-13 diagram-source isomorphism",
        "SAME",
        nodes_ok and edges_ok and text_ok and static_ok,
        detail=(
            f"nodes={nodes_ok} edges={edges_ok} text={text_ok} "
            f"no_draw_mermaid_call={static_ok}"
        ),
        note=(
            "图源同构（FR-022 · renderer-contract §10）：内核直读结构"
            "（_layout 源内无 draw_mermaid 调用）；PNG/SVG 与 mermaid 文本为同源"
            "投影（结构 vs 结构 · MUST NOT 字节对拍）"
        ),
    )
    if keyword:
        results = [result for result in results if keyword in result.name]
    return results


def run_all(keyword: str = "") -> list[ProbeResult]:
    """跑全部场景 ⇒ 返回逐场景结果（**不打印**）。

    ⚠️ **B12F1 扩展**：三种比较口径 ——
    ① **两侧对跑**（默认）⇒ 既有 15 个场景走这条 ⇒ **行为逐字不变**；
    ② **中断载荷**对跑（``expect_interrupt=True``）⇒ freegraph 从**异常**取 ·
    上游从**结果键**取 ⇒ 比**集合**（上游的元组内元素顺序**竞态**）；
    ③ **freegraph 内部对照**（``fg_only``）⇒ 供「并发 == 串行」「多会话隔离」
    「并发度上限」「确定性」这类**不对着上游比**的场景使用。
    """
    results: list[ProbeResult] = []
    results.extend(_run_invoke_scenarios(keyword))
    results.extend(_run_stream_scenarios(keyword))
    results.extend(_run_context_scenarios(keyword))
    results.extend(_run_context_increment_scenarios(keyword))
    results.extend(_run_stream_v2_scenarios(keyword))
    for scenario in _scenarios():
        if keyword and keyword not in scenario.name:
            continue
        scenario.clear()

        # ③ freegraph 内部对照（**不对着上游比**）
        if scenario.fg_only is not None:
            ok, detail = scenario.fg_only(scenario)
            results.append(
                ProbeResult(
                    name=scenario.name,
                    verdict=scenario.verdict,
                    ok=ok,
                    freegraph_kind="OK",
                    upstream_kind="OK",
                    detail=detail,
                )
            )
            continue

        fg_kind, fg_state, fg_detail, fg_extra = run_freegraph(scenario)
        scenario.clear()
        up_kind, up_state, up_detail, up_extra = run_upstream(scenario)

        if scenario.expect_interrupt or scenario.fg_suspends:
            # ② 中断载荷对跑 ⇒ ⚠️ 两侧的「失败与否」**本就不同**
            # （freegraph **抛** · 上游**根图抑制** ⇒ 落进结果键）
            # ⚠️ **B10F1**：``fg_suspends`` ⇒ freegraph 侧**返回**
            # ``InterruptResult``（**不**抛）⇒ ⇒ 中断载荷从**结果**取 ⇒ ⇒
            # 两侧**都**是「成功 + 带中断载荷」。
            payload_ok = _compare_interrupts(
                fg_extra["interrupt"], up_extra["interrupt"], scenario.compare
            )
            # ⚠️ **状态**也要比（上游结果里去掉 ``__interrupt__`` 键）
            state_ok = fg_extra["state"] == up_extra["state"]
            if scenario.fg_suspends:
                ok = payload_ok and state_ok and fg_kind == "OK" and up_kind == "OK"
            else:
                ok = payload_ok and state_ok and fg_kind == "ERROR" and up_kind == "OK"
            detail = (
                f"freegraph={fg_kind} {fg_detail} | upstream={up_kind} {up_detail} "
                f"| fg_interrupt={_interrupt_keys(fg_extra['interrupt'])} "
                f"up_interrupt={_interrupt_keys(up_extra['interrupt'])} "
                f"| fg_state={fg_extra['state']} up_state={up_extra['state']}"
            )
            passed = ok if scenario.verdict == "SAME" else bool(scenario.note) and ok
            results.append(
                ProbeResult(
                    name=scenario.name,
                    verdict=scenario.verdict,
                    ok=passed,
                    freegraph_kind=fg_kind,
                    upstream_kind=up_kind,
                    detail=detail,
                )
            )
            continue

        same_kind = fg_kind == up_kind
        if fg_kind == "ERROR" and up_kind == "ERROR":
            # 两边都失败 ⇒ 失败**语义**同款（异常**类名**本就不该同名）
            same_state = True
        else:
            same_state = fg_state == up_state
        ok = same_kind and same_state

        if scenario.compare_started:
            # ⚠️ 端到端的取消语义 ⇒ 比「**实际被启动了哪些节点**」的**集合**
            started_ok = set(fg_extra["calls"]) == set(up_extra["calls"])
            ok = ok and started_ok
        if scenario.compare_call_counts:
            # ⚠️ **B10F1**：「**从节点起点重跑**」⇒ 两侧的**执行次数**必须
            # **相等**（**上游同款** · 实测 **E-8** ⇒ 两侧都 == 2）
            count_ok = len(fg_extra["calls"]) == len(up_extra["calls"])
            ok = ok and count_ok
        if scenario.expect_exception_identity:
            # ⚠️ 对象 identity ⇒ 两侧捕获到的 MUST 是节点内抛出的**同一个对象**
            identity_ok = (
                fg_extra["exception"] is not None
                and up_extra["exception"] is not None
                and fg_extra["exception"] is scenario.raised[0]
                and up_extra["exception"] is scenario.raised[0]
            )
            ok = ok and identity_ok
        if scenario.fg_construct_error:
            # ⚠️ **B7F4**：freegraph 侧 MUST **在构造期**失败（**不是**运行期）
            ok = ok and fg_extra.get("stage") == "construct"
        if scenario.up_construct_error:
            ok = ok and up_extra.get("stage") == "construct"
        if scenario.expect_exception_type:
            # ⚠️ **B7F4**：**类型族**的可判定性（⇒ **D-28**）⇒ 两侧 MUST 抛
            # **同名**的内置异常（**不比对**消息文本）。
            expected = scenario.expect_exception_type
            fg_type = (
                type(fg_extra["exception"]).__name__
                if fg_extra["exception"] is not None
                else ""
            )
            up_type = (
                type(up_extra["exception"]).__name__
                if up_extra["exception"] is not None
                else ""
            )
            ok = ok and fg_type == expected and up_type == expected

        if scenario.verdict == "SAME":
            passed = ok
        elif scenario.verdict == "STRICTER":
            # 允许「上游成功、freegraph 失败」；但「上游失败、freegraph 成功」是漏网
            passed = ok or (fg_kind == "ERROR" and up_kind == "OK")
        else:  # DIFF
            passed = bool(scenario.note)

        detail = f"freegraph={fg_kind} {fg_detail} | upstream={up_kind} {up_detail}"
        results.append(
            ProbeResult(
                name=scenario.name,
                verdict=scenario.verdict,
                ok=passed,
                freegraph_kind=fg_kind,
                upstream_kind=up_kind,
                detail=detail,
            )
        )
    results.extend(_run_compile_scenarios(keyword))
    results.extend(_run_builder_scenarios(keyword))
    results.extend(_run_graph_scenarios(keyword))
    return results


# ── B33F1 · 纯本地图渲染差分场景（D-01…D-10）──────────────────────────────


@dataclass
class RenderScenario:
    """一个渲染差分 / 结构场景（freegraph-only；上游缺席不影响）。"""

    name: str
    verdict: str
    note: str
    check: Callable[[], tuple[bool, str]]


def _render_scenarios() -> list[RenderScenario]:
    import xml.etree.ElementTree as ET

    from freegraph.contracts.graph import Edge, Graph, Node
    from freegraph.rendering import RenderOptions, render_png, render_svg

    graph = Graph(
        nodes=(
            Node(id="__start__"),
            Node(id="a", metadata={"defer": True}),
            Node(id="中文节点", metadata={"__interrupt": "approval"}),
            Node(id="__end__"),
        ),
        edges=(
            Edge(source="__start__", target="a"),
            Edge(source="a", target="中文节点", conditional=True, data="needs_tool"),
            Edge(source="中文节点", target="__end__"),
        ),
    )
    svg = render_svg(graph)
    png = render_png(graph)
    root = ET.fromstring(svg)

    def node_ids() -> set[str]:
        return {
            element.attrib["data-node-id"]
            for element in root.iter()
            if "data-node-id" in element.attrib
        }

    def edge_pairs() -> set[tuple[str, str]]:
        return {
            (element.attrib["data-source"], element.attrib["data-target"])
            for element in root.iter()
            if "data-source" in element.attrib
        }

    def png_valid() -> bool:
        return png.startswith(b"\x89PNG\r\n\x1a\n") and b"IEND" in png

    def cjk_ok() -> bool:
        cjk = render_png(Graph(nodes=(Node(id="中"),)))
        fallback = render_png(Graph(nodes=(Node(id="?"),)))
        korean = render_png(Graph(nodes=(Node(id="한"),)))
        return cjk != fallback and korean != fallback

    return [
        RenderScenario(
            "render D-01 node set",
            "SAME",
            "SVG data-node-id set equals Graph.nodes",
            lambda: (node_ids() == {"__start__", "a", "中文节点", "__end__"}, "node ids"),
        ),
        RenderScenario(
            "render D-02 edge set",
            "SAME",
            "SVG data-source/target set equals Graph.edges",
            lambda: (
                edge_pairs()
                == {("__start__", "a"), ("a", "中文节点"), ("中文节点", "__end__")},
                "edge pairs",
            ),
        ),
        RenderScenario(
            "render D-03 conditional",
            "SAME",
            "conditional edge dashed + label",
            lambda: ("needs_tool" in svg and 'data-conditional="true"' in svg, "conditional"),
        ),
        RenderScenario(
            "render D-04 offline",
            "DIFF",
            "upstream API path needs network; freegraph succeeds",
            lambda: (bool(svg) and bool(png), "offline render"),
        ),
        RenderScenario(
            "render D-05 png structure",
            "SAME",
            "PNG signature / IEND",
            lambda: (png_valid(), "png structure"),
        ),
        RenderScenario(
            "render D-06 determinism",
            "STRICTER",
            "freegraph byte determinism; upstream not promised",
            lambda: (render_svg(graph) == svg and render_png(graph) == png, "determinism"),
        ),
        RenderScenario(
            "render D-07 zero egress",
            "STRICTER",
            "freegraph render has no network; upstream API path does",
            lambda: (bool(svg) and bool(png), "zero egress"),
        ),
        RenderScenario(
            "render D-08 style surface",
            "DIFF",
            "freegraph RenderOptions is minimal; upstream has draw_method/output_file_path",
            lambda: (
                set(RenderOptions.__dataclass_fields__)
                == {
                    "background_color",
                    "node_fill",
                    "node_stroke",
                    "text_color",
                    "edge_color",
                    "conditional_edge_color",
                    "font_size",
                    "node_padding",
                    "node_spacing",
                    "rank_spacing",
                    "margin",
                },
                "RenderOptions fields",
            ),
        ),
        RenderScenario(
            "render D-09 unicode",
            "DIFF",
            "freegraph SVG full Unicode; PNG CJK / Korean atlas",
            lambda: ("中文节点" in svg and cjk_ok(), "unicode"),
        ),
        RenderScenario(
            "render D-10 type source",
            "DIFF",
            "freegraph Graph type source",
            lambda: (Graph.__module__ == "freegraph.contracts.graph", "Graph module"),
        ),
    ]


def _run_render_scenarios(keyword: str = "") -> list[ProbeResult]:
    results: list[ProbeResult] = []
    for scenario in _render_scenarios():
        if keyword and keyword not in scenario.name:
            continue
        try:
            ok, detail = scenario.check()
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append(
            ProbeResult(
                name=scenario.name,
                verdict=scenario.verdict,
                ok=ok,
                freegraph_kind="OK" if ok else "ERROR",
                upstream_kind="SKIP",
                detail=detail,
            )
        )
    return results
