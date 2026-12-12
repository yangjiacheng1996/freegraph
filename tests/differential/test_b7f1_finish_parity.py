# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B7F1 收官增量 · **图级差分对跑**（tasks T071 · SC-028 · FR-039 · 裁定 41 / 43）。

与上游 ``langgraph 1.2.11`` **同拓扑对跑**收官语义 · 判词三态 · **判定表固化**
（增删改行 MUST 重新核实上游锚点 · 2026-12-06 档）。

**上游锚点**（``langgraph 1.2.11`` · 2026-12-06 实测 · research D-13 / D-18）：

* 收官块 = ``pregel/_algo.py:335-343``（**唯一**调用点 · ``bump_step`` = ``:259``）；
* defer 构建器侧接线 = ``graph/state.py`` 约 ``:1526-1531``（入边路由通道换
  ``LastValueAfterFinish``）/ 约 ``:1562-1565``（多源 join 换
  ``NamedBarrierValueAfterFinish``）。

**断言面 = 两侧共同可观察面**（裁定 43 的收窄口径）：

* **上游侧**（有 defer 接线 · 原生能力）：defer 目标节点在「全图静默」后
  **恰好执行一次**（且晚于其全部上游）—— 这正是收官块的可观察后果；
* **freegraph 侧**（手写规格**无** defer 接线 —— 归 B6F1 / B28F1）：载体通道的
  **机制层三件事**（版本推进 + ``finished`` 翻转 + ``is_available()``）可观察
  ⇒ MUST NOT 断言「defer 节点真正执行一次」（物理不可构造 · 裁定 43）。

⚠️ **2026-12-12 · B28F1 已兑现注记**（只加注记不改断言 · KEEP-2 · 拆分而不删）：
defer 运行期语义已由 **B28F1** 交付（**版本门接线** · ``NodeSpec.defer`` ·
``specs/b28f1-defer-global-finalizer/``）⇒ 上方「物理不可构造」仅对**本文件
当时的手写规格构造方式**成立；defer 节点现已可经构建器 / ``NodeSpec.defer``
构造，其端到端行为由 ``tests/differential/test_b28f1_defer_parity.py``
（D-01…D-12 · 与上游逐项对拍）承载。本文件的**断言面零变化**。

⇒ 判词的语义 =「**两侧各自呈现收官机制的正确可观察后果**」——
**MUST NOT** 读成「两侧逐字状态相等」（freegraph 无 defer 接线 ⇒ 逐字相等
不在本增量的判据面内 · 裁定 43 · 登记给 B28F1 的端到端差分）。

**纪律**：上游导入 MUST 在**函数体内**（``importorskip`` · conftest 模块级教训）
⇒ **缺席即 skip**（skip ≠ fail）；判定表钉死 ``langgraph 1.2.11``（版本漂移
⇒ skip 并要求重核实 · 原则 XI ③）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

import pytest

from freegraph.runtime import (
    GraphSpec,
    LastValue,
    LastValueAfterFinish,
    NamedBarrierValueAfterFinish,
    NodeSpec,
    SchedulerState,
    run_super_steps,
)

class _UpstreamState(TypedDict):
    """上游侧的共享状态 schema（**模块级** —— ``StateGraph`` 经
    ``get_type_hints`` 解析注解 ⇒ MUST NOT 藏在函数体内 · ``from __future__
    import annotations`` 会把注解字符串化）。"""

    msgs: Annotated[list[str], operator.add]


#: 判定表钉死的上游版本（漂移 ⇒ skip · 原则 XI ③）。
PINNED_VERSION = "1.2.11"

#: **判定表（固化 · 2 场景 · 判词全 SAME）** —— 增删改行 MUST 重新核实上游锚点。
VERDICT_TABLE: tuple[dict[str, str], ...] = (
    {
        "id": "F01",
        "scenario": "defer 入边路由通道（LastValueAfterFinish）",
        "property": "载体经收官置为可用 ⇒ 依赖方在全图静默后恰好执行一次",
        "freegraph_side": "机制层：版本推进 + finished 翻转 + is_available()",
        "upstream_side": "defer 目标节点执行恰好 1 次且晚于其上游",
        "verdict": "SAME",
    },
    {
        "id": "F02",
        "scenario": "多源 join + defer 目标（NamedBarrierValueAfterFinish）",
        "property": "全收 + 收官 ⇒ 屏障可用 ⇒ 目标在静默后恰好执行一次",
        "freegraph_side": "机制层：seen 全收 + finished 翻转 + is_available()",
        "upstream_side": "defer join 目标执行恰好 1 次且晚于全部源",
        "verdict": "SAME",
    },
)


def _require_pinned_version(upstream_version: str) -> None:
    if upstream_version != PINNED_VERSION:
        pytest.skip(
            f"判定表钉死 langgraph {PINNED_VERSION}（当前 {upstream_version}）⇒ "
            "换版本 MUST 重新核实全部上游锚点（原则 XI ③ / FR-029）"
        )


# ── freegraph 侧（机制层 · 裁定 43）──────────────────────────────────


def _freegraph_lAAF_observables() -> dict[str, Any]:
    """场景 F01 的 freegraph 侧：LAFF 载体的机制层三件事。"""
    spec = GraphSpec(
        channels={"carrier": LastValueAfterFinish("carrier", object)},
        nodes={"a": NodeSpec(subscribes=(), run=lambda _s: {"carrier": "v"})},
        edges={"__start__": ("a",)},
    )
    state = SchedulerState()
    run_super_steps(spec, state)
    carrier = state.channels["carrier"]
    return {
        "version": state.channel_versions["carrier"],
        "finished": carrier.finished,
        "available": carrier.is_available(),
    }


def _freegraph_nbaf_observables() -> dict[str, Any]:
    """场景 F02 的 freegraph 侧：NBAF 载体的机制层三件事（分轮写入）。"""
    spec = GraphSpec(
        channels={"join": NamedBarrierValueAfterFinish("join", object, {"a", "b"})},
        nodes={
            "a": NodeSpec(subscribes=(), run=lambda _s: {"join": "a"}),
            "b": NodeSpec(subscribes=("join",), run=lambda _s: {"join": "b"}),
        },
        edges={"__start__": ("a",), "a": ("b",)},
    )
    state = SchedulerState()
    run_super_steps(spec, state)
    join = state.channels["join"]
    return {
        "version": state.channel_versions["join"],
        "finished": join.finished,
        "available": join.is_available(),
        "seen": set(join.seen),
    }


# ── 上游侧（defer 原生接线 · 函数体内导入）───────────────────────────


def _upstream_defer_edge_run() -> tuple[list[str], dict[str, Any]]:
    """场景 F01 的上游侧：``a →(edge) b(defer)`` ⇒ b 在静默后执行一次。"""
    pytest.importorskip("langgraph")
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.graph import START, StateGraph

    ran: list[str] = []

    def node_a(state: _UpstreamState) -> dict[str, Any]:
        ran.append("a")
        return {"msgs": ["x"]}

    def node_b(state: _UpstreamState) -> dict[str, Any]:
        ran.append("b")
        return {"msgs": ["y"]}

    builder = StateGraph(_UpstreamState)
    builder.add_node("a", node_a)
    builder.add_node("b", node_b, defer=True)
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    graph = builder.compile(checkpointer=MemorySaver())
    final = graph.invoke({"msgs": []}, {"configurable": {"thread_id": "f01"}})
    return ran, dict(final)


def _upstream_defer_join_run() -> tuple[list[str], dict[str, Any]]:
    """场景 F02 的上游侧：``a, b →(join) c(defer)`` ⇒ c 在全收+静默后执行一次。"""
    pytest.importorskip("langgraph")
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.graph import START, StateGraph

    ran: list[str] = []

    def node_a(state: _UpstreamState) -> dict[str, Any]:
        ran.append("a")
        return {"msgs": ["x"]}

    def node_b(state: _UpstreamState) -> dict[str, Any]:
        ran.append("b")
        return {"msgs": ["y"]}

    def node_c(state: _UpstreamState) -> dict[str, Any]:
        ran.append("c")
        return {"msgs": ["z"]}

    builder = StateGraph(_UpstreamState)
    builder.add_node("a", node_a)
    builder.add_node("b", node_b)
    builder.add_node("c", node_c, defer=True)
    builder.add_edge(START, "a")
    builder.add_edge(START, "b")
    builder.add_edge("a", "c")
    builder.add_edge("b", "c")
    graph = builder.compile(checkpointer=MemorySaver())
    final = graph.invoke({"msgs": []}, {"configurable": {"thread_id": "f02"}})
    return ran, dict(final)


# ── 对跑（判定表逐行）────────────────────────────────────────────────


def test_f01_defer_edge_lAAF_parity(upstream_version: str) -> None:
    """**F01** · defer 入边路由通道（LAFF）：两侧各自呈现收官的正确后果。"""
    _require_pinned_version(upstream_version)

    fg = _freegraph_lAAF_observables()
    ran, final = _upstream_defer_edge_run()

    # freegraph 侧（机制层 · 裁定 43）：写入 +1 + finish +1 · finished · 可用
    assert fg == {"version": 2, "finished": True, "available": True}
    # 上游侧：defer 目标恰好执行一次 且 晚于其上游（收官块的可观察后果）
    assert ran.count("b") == 1
    assert ran == ["a", "b"]
    assert final["msgs"] == ["x", "y"]
    # 判定表行固化
    row = next(row for row in VERDICT_TABLE if row["id"] == "F01")
    assert row["verdict"] == "SAME"


def test_f02_defer_join_nbAF_parity(upstream_version: str) -> None:
    """**F02** · 多源 join + defer 目标（NBAF）：两侧各自呈现收官的正确后果。"""
    _require_pinned_version(upstream_version)

    fg = _freegraph_nbaf_observables()
    ran, final = _upstream_defer_join_run()

    # freegraph 侧（机制层）：两轮写入 +1 +1 + finish +1 · 全收 · finished · 可用
    assert fg["version"] == 3
    assert fg["finished"] is True
    assert fg["available"] is True
    assert fg["seen"] == {"a", "b"}
    # 上游侧：join 目标恰好执行一次 且 晚于全部源
    assert ran.count("c") == 1
    assert ran.index("c") > max(ran.index("a"), ran.index("b"))
    assert final["msgs"] == ["x", "y", "z"]
    # 判定表行固化
    row = next(row for row in VERDICT_TABLE if row["id"] == "F02")
    assert row["verdict"] == "SAME"


def test_the_verdict_table_is_pinned_and_complete() -> None:
    """判定表固化守卫：**恰好** 2 行 · 编号连续 · 判词 ∈ 三态（SC-028）。"""
    assert [row["id"] for row in VERDICT_TABLE] == ["F01", "F02"]
    assert all(row["verdict"] in {"SAME", "DIFF", "INCONCLUSIVE"} for row in VERDICT_TABLE)
