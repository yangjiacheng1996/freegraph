# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B24F1 · 宪法原则 XI 最小差分组 B24F1-D-01…D-03。

只断言 COMPAT.md 所陈述的**既有差异**；上游缺席 ⇒ ``pytest.skip``。
"""

from __future__ import annotations

from typing import TypedDict

import pytest


class _State(TypedDict, total=False):
    x: int


def _compat_rows() -> dict[str, list[str]]:
    from pathlib import Path

    import sys

    facade = Path(__file__).resolve().parents[1] / "facade"
    if str(facade) not in sys.path:
        sys.path.insert(0, str(facade))
    import _gatesupport  # noqa: PLC0415

    text = (Path(__file__).resolve().parents[2] / "COMPAT.md").read_text(encoding="utf-8")
    return dict(_gatesupport.compat_matrix_rows(text))


def test_b24f1_d01_command_goto_default_is_aligned() -> None:
    pytest.importorskip("langgraph")
    from freegraph.contracts import Command as FreeCommand
    from langgraph.types import Command as UpstreamCommand

    assert UpstreamCommand().goto == ()
    assert FreeCommand().goto == ()
    assert "Y-01 已撤销" in _compat_rows()["Command"][3]


def test_b24f1_d02_send_mutability_is_aligned() -> None:
    pytest.importorskip("langgraph")
    from freegraph.contracts import Send as FreeSend
    from langgraph.types import Send as UpstreamSend

    upstream = UpstreamSend("node", 1)
    upstream.node = "other"
    assert upstream.node == "other"

    free = FreeSend("node", 1)
    free.node = "other"
    assert free.node == "other"
    assert "Y-03 已撤销" in _compat_rows()["Send"][3]


def test_b24f1_d03_get_state_without_snapshot_is_diff() -> None:
    pytest.importorskip("langgraph")
    from freegraph.graph import END as FEND
    from freegraph.graph import START as FSTART
    from freegraph.graph import StateGraph as FreeStateGraph
    from freegraph.persistence import MemorySaver as FreeMemorySaver
    from langgraph.checkpoint.memory import MemorySaver as UpstreamMemorySaver
    from langgraph.graph import END as UEND
    from langgraph.graph import START as USTART
    from langgraph.graph import StateGraph as UpstreamStateGraph

    def build(builder: type, start: str, end: str, saver: type):
        graph = builder(_State)
        graph.add_node("a", lambda state: {"x": 1})
        graph.add_edge(start, "a")
        graph.add_edge("a", end)
        return graph.compile(checkpointer=saver())

    config = {"configurable": {"thread_id": "missing"}}
    upstream = build(UpstreamStateGraph, USTART, UEND, UpstreamMemorySaver).get_state(config)
    free = build(FreeStateGraph, FSTART, FEND, FreeMemorySaver).get_state(config)
    assert upstream.values == {} and upstream.next == ()
    assert free is None
    assert "Y-02" in _compat_rows()["CompiledGraph"][3]


def test_b24f1_d04_command_parent_semantics_are_three_way() -> None:
    """**A5**：`Command.PARENT` / `goto="__parent__"` 的三段语义（与矩阵行一致）。

    ① **根图** `graph=PARENT` ⇒ 本版 `NotImplementedError`；**上游亦失败**（`ParentCommand`）
       ⇒ 异常类型不同 · 语义等价（都失败）；
    ② **子图** `graph=PARENT` 才是上游真能力（本版无子图 · **C26 v2**）；
    ③ `goto="__parent__"` ⇒ 上游 **warning + 静默忽略**，本版**显式失败** ⇒ **STRICTER**。

    ⚠️ **2026-12-15 B9F1 增量注记（拆分而不删）**：段① 的 freegraph 侧判词已按
    **裁定 29（X-5）** 翻转为 `ParentCommand`（同类对齐 · 本文件断言已同步）；
    段② 子图能力已由 B27F1 交付 + 本增量兑现 claim/delivery；段③ **保持** STRICTER
    （裁定 30 · 零翻转）。
    """
    pytest.importorskip("langgraph")
    from typing import TypedDict

    from freegraph.contracts import Command as FreeCommand
    from langgraph.errors import ParentCommand
    from langgraph.graph import END as UEND
    from langgraph.graph import START as USTART
    from langgraph.graph import StateGraph as USG
    from langgraph.types import Command as UCommand

    cells = _compat_rows()["Command"][3]
    assert "ParentCommand" in cells and "C26" in cells and "STRICTER" in cells

    class _S(TypedDict, total=False):
        x: int

    def _graph(parent: bool, goto_parent: bool):
        builder = USG(_S)

        def node(state):
            if goto_parent:
                return UCommand(goto="__parent__")
            return UCommand(graph=UCommand.PARENT, goto="b")

        builder.add_node("a", node)
        builder.add_node("b", lambda state: {"x": 2})
        builder.add_edge(USTART, "a")
        builder.add_edge("b", UEND)
        return builder.compile()

    # ① 根图 graph=PARENT ⇒ 上游 ParentCommand（硬失败）
    with pytest.raises(ParentCommand):
        _graph(False, False).invoke({"x": 0})

    # ③ 根图 goto="__parent__" ⇒ 上游 warning + 忽略（正常返回）
    import warnings

    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        assert _graph(False, True).invoke({"x": 0}) == {"x": 0}

    # freegraph 侧：两者都显式失败（NotImplementedError）
    from freegraph.graph import END as FEND
    from freegraph.graph import START as FSTART
    from freegraph.graph import StateGraph as FSG

    def fg_graph(goto_parent: bool):
        builder = FSG(_S)

        def node(state):
            if goto_parent:
                return FreeCommand(goto="__parent__")
            return FreeCommand(graph=FreeCommand.PARENT, goto="b")

        builder.add_node("a", node)
        builder.add_node("b", lambda state: {"x": 2})
        builder.add_edge(FSTART, "a")
        builder.add_edge("b", FEND)
        return builder.compile()

    # ⚠️ **2026-12-15 B9F1 增量（X-5 · 裁定 29 · 拆分而不删）**：段① 根图
    # ``graph=PARENT`` 的 freegraph 侧判词 ``NotImplementedError`` →
    # **``ParentCommand``**（与上游同类对齐 · T047 实测清单 · R-10 追认）；
    # 段③ ``goto="__parent__"`` 判词**保持** ``NotImplementedError``
    # （裁定 30 · STRICTER 零翻转）。
    from freegraph.contracts import ParentCommand as _FGParentCommand

    with pytest.raises(_FGParentCommand):
        fg_graph(False).invoke({"x": 0})
    with pytest.raises(NotImplementedError):
        fg_graph(True).invoke({"x": 0})
