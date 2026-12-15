# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B9F1 增量 · `Command.PARENT` 投递行为**值对拍**（T063 · 裁定 33 · FR-034）。

**判据权威**：spec 增量节 FR-034 · 契约 §11 · 裁定 28/31/32/33 · research D-16。

**对拍面**（同一「子图节点返回 ``Command(PARENT)``」图在 freegraph / 上游
各跑一遍）：① 父终态；② stream 信封（父 ns updates · 键 = 载体节点名 ·
**payload 内容**对拍 —— 信封包装差异（freegraph B8F2 信封 vs 上游裸档）
非对判面）；③ checkpoint 归属（父层含投递值 · 子层不含）。

**纪律**：上游缺席即 skip（B5F2 纪律）· 判词三态（SAME / DIFF-已登记 /
新发现）· **假 SAME == 0** · X-6 / X-7 场景的期望值 = 「已登记分叉」判词
（不算假 SAME）。
"""

from __future__ import annotations

import operator
from typing import Annotated, Any

import pytest
from typing_extensions import TypedDict

from freegraph.graph import END, START, StateGraph as FGStateGraph
from freegraph.graph import Command as FGCommand

lg_graph = pytest.importorskip("langgraph.graph")
lg_types = pytest.importorskip("langgraph.types")
lg_checkpoint = pytest.importorskip("langgraph.checkpoint.memory")

LGStateGraph = lg_graph.StateGraph
LGCommand = lg_types.Command
LGMEMORY = lg_checkpoint.MemorySaver
LGSTART = lg_graph.START
LGEND = lg_graph.END


class _S(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _delivery_graphs(fg: bool, *, child_update: dict | None = None, checkpointer: Any = None):
    """投递图双侧构建：START → child(子图 cn 返回 Command(graph=PARENT)) →
    after → END。``child_update`` 可覆写（X-6 场景用）。"""
    SGraph = FGStateGraph if fg else LGStateGraph
    CommandT = FGCommand if fg else LGCommand
    STARTT = START if fg else LGSTART
    ENDT = END if fg else LGEND
    update = child_update if child_update is not None else {
        "x": 9, "log": ["d"],
    }

    def cn(state: dict) -> Any:
        return CommandT(graph=CommandT.PARENT, update=update)

    sub = SGraph(_S)
    sub.add_node("cn", cn)
    sub.add_edge(STARTT, "cn")
    sub.add_edge("cn", ENDT)
    par = SGraph(_S)
    par.add_node("child", sub.compile())
    par.add_node("after", lambda s: {"log": ["after"]})
    par.add_edge(STARTT, "child")
    par.add_edge("child", "after")
    par.add_edge("after", ENDT)
    return par.compile(checkpointer=checkpointer)


def _sibling_graphs(fg: bool):
    """X-7 场景：子图节点返回 ``[兄弟, PARENT]`` 列表。"""
    SGraph = FGStateGraph if fg else LGStateGraph
    CommandT = FGCommand if fg else LGCommand
    STARTT = START if fg else LGSTART
    ENDT = END if fg else LGEND

    def cn(state: dict) -> list:
        return [
            CommandT(update={"log": ["sibling"]}),
            CommandT(graph=CommandT.PARENT, update={"log": ["delivered"]}),
        ]

    sub = SGraph(_S)
    sub.add_node("cn", cn)
    sub.add_edge(STARTT, "cn")
    sub.add_edge("cn", ENDT)
    par = SGraph(_S)
    par.add_node("child", sub.compile())
    par.add_edge(STARTT, "child")
    par.add_edge("child", ENDT)
    return par.compile()


# ── ① 父终态值对拍 ────────────────────────────────────────────────────────


def test_d13p_delivery_final_state_parity() -> None:
    """对拍面①：父终态逐项相等（SAME 判词 · 假 SAME == 0）。"""
    fg_out = _delivery_graphs(True).invoke({"x": 0, "log": []})
    up_out = _delivery_graphs(False).invoke({"x": 0, "log": []})
    assert fg_out == up_out, f"父终态分叉: fg={fg_out} up={up_out}"
    assert fg_out["x"] == 9 and "d" in fg_out["log"]


# ── ② stream 信封值对拍（payload 内容 · 父 ns · 键 = 载体节点名）──────────


def _root_updates(events: list, fg: bool) -> dict:
    """抽取根 ns 的 updates payload（信封包装差异非对判面）。"""
    payload: dict = {}
    for ev in events:
        ns = ev[0]
        body = ev[1]
        if fg:
            body = body.get("payload", body)
        if not ns and isinstance(body, dict) and "child" in body:
            payload = body
    return payload


def test_d13p_stream_envelope_parity() -> None:
    """对拍面②：投递产物出现在**父 ns** updates 信封 · 键 = **载体节点名**
    · 子层 ns 无投递值（P4 对位 · payload 内容逐项相等）。"""
    fg_events = list(
        _delivery_graphs(True).stream(
            {"x": 0, "log": []}, stream_mode="updates", subgraphs=True
        )
    )
    up_events = list(
        _delivery_graphs(False).stream(
            {"x": 0, "log": []}, stream_mode="updates", subgraphs=True
        )
    )
    fg_payload = _root_updates(fg_events, fg=True)
    up_payload = _root_updates(up_events, fg=False)
    assert fg_payload, f"freegraph 根 ns 应有投递信封: {fg_events}"
    assert up_payload, f"上游根 ns 应有投递信封: {up_events}"
    # 键 = 载体节点名 · 值内容对拍
    assert "child" in fg_payload and "child" in up_payload
    assert fg_payload["child"] == up_payload["child"], (
        f"stream payload 分叉: fg={fg_payload['child']} up={up_payload['child']}"
    )
    # 子层 ns 无投递值（两侧同款）
    for events, _fg in ((fg_events, True), (up_events, False)):
        for ns, body in events:
            if ns:
                inner = body.get("payload", body) if _fg else body
                assert "d" not in str(inner), f"子层 ns 不应含投递值: {inner}"


# ── ③ checkpoint 归属值对拍（父层含 · 子层不含）──────────────────────────


def test_d13p_checkpoint_attribution_parity() -> None:
    """对拍面③：投递值写**父层 ns** 快照 · 子层 ns 快照不含（P5 对位）。"""
    # freegraph 侧
    from freegraph.persistence import MemorySaver as FGMEMORY

    fg_saver = FGMEMORY()
    fg_compiled = _delivery_graphs(True, checkpointer=fg_saver)
    fg_out = fg_compiled.invoke({"x": 0, "log": []}, {"thread_id": "pair"})
    fg_root = fg_compiled.get_state({"thread_id": "pair"})
    fg_child_nss = [ns for (t, ns) in fg_saver._threads if t == "pair" and ns]
    assert fg_child_nss
    fg_child = fg_compiled.get_state(
        {"configurable": {"thread_id": "pair", "checkpoint_ns": fg_child_nss[0]}}
    )

    # 上游侧
    up_saver = LGMEMORY()
    up_compiled = _delivery_graphs(False, checkpointer=up_saver)
    up_out = up_compiled.invoke(
        {"x": 0, "log": []}, {"configurable": {"thread_id": "pair"}}
    )
    up_root = up_compiled.get_state({"configurable": {"thread_id": "pair"}})

    # 父终态 + 父层快照值对拍
    assert fg_out == up_out
    assert fg_root.values == up_root.values, (
        f"父层快照分叉: fg={fg_root.values} up={up_root.values}"
    )
    # 子层不含投递值（两侧同款 · P5 判词）
    assert "d" not in str(fg_child.values), "freegraph 子层不应含投递值"
    up_child_nss = [ns for ns in up_saver.storage.get("pair", {}) if ns]
    assert up_child_nss, "上游应存在子层 ns"
    up_child = up_compiled.get_state(
        {"configurable": {"thread_id": "pair", "checkpoint_ns": up_child_nss[0]}}
    )
    assert "d" not in str(up_child.values), "上游子层不应含投递值"


# ── ④ X-6 已登记分叉：跨图未知 key（freegraph 更严 vs 上游静默）──────────


def test_x6_unknown_key_registered_divergence() -> None:
    """X-6 判词（**已登记分叉** · 不算假 SAME）：投递未知 key ⇒
    freegraph ``InvalidUpdateError``（裁定 31 · 更严）vs 上游**完全静默**
    （P3 探针 · key 丢弃 · 图照跑）。"""
    from freegraph.contracts import InvalidUpdateError as FGInvalidUpdateError

    # freegraph 侧：显式失败
    with pytest.raises(FGInvalidUpdateError):
        _delivery_graphs(True, child_update={"no_such_key": 1, "log": ["uk"]}).invoke(
            {"x": 0, "log": []}
        )
    # 上游侧：静默（不抛 · 已知 key 照常）
    up_out = _delivery_graphs(
        False, child_update={"no_such_key": 1, "log": ["uk"]}
    ).invoke({"x": 0, "log": []})
    assert "no_such_key" not in up_out
    assert "uk" in up_out["log"]


# ── ⑤ X-7 已登记分叉：命令列表兄弟（freegraph 各自生效 vs 上游丢弃）──────


def test_x7_list_sibling_registered_divergence() -> None:
    """X-7 判词（**已登记分叉** · 不算假 SAME）：``[兄弟, PARENT]`` ⇒
    freegraph 兄弟子图层可观察（裁定 32 · Q6 = A）vs 上游兄弟**静默丢弃**
    （P7 探针 · ``_write.py:123`` 自证）。"""
    # freegraph 侧：兄弟子层可观察
    from freegraph.persistence import MemorySaver as FGMEMORY

    fg_saver = FGMEMORY()

    def _cn_fg(state: dict) -> list:
        return [
            FGCommand(update={"log": ["sibling"]}),
            FGCommand(graph=FGCommand.PARENT, update={"log": ["delivered"]}),
        ]

    sub = FGStateGraph(_S)
    sub.add_node("cn", _cn_fg)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = FGStateGraph(_S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    fg_compiled = par.compile(checkpointer=fg_saver)
    fg_out = fg_compiled.invoke({"x": 0, "log": []}, {"thread_id": "x7"})
    assert "delivered" in fg_out["log"]
    fg_child_nss = [ns for (t, ns) in fg_saver._threads if t == "x7" and ns]
    fg_child = fg_compiled.get_state(
        {"configurable": {"thread_id": "x7", "checkpoint_ns": fg_child_nss[0]}}
    )
    assert "sibling" in fg_child.values["log"], "freegraph 兄弟应子层可观察"

    # 上游侧：兄弟丢弃（P7 母版）
    up_out = _sibling_graphs(False).invoke({"x": 0, "log": []})
    assert "delivered" in up_out["log"]
    assert "sibling" not in up_out["log"], "上游兄弟应丢弃（P7 母版）"