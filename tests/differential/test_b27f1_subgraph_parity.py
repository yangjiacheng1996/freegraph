# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B27F1 · **上游差分**（D-01…D-19 · 按 spec「差分场景组」逐阶段追加）。

上游 ``langgraph 1.2.11`` 缺席 ⇒ 整文件 skip（不是 fail · B5F2 纪律照旧）。
差分只比较**行为面**：节点执行序列（``log`` 记录）、最终状态、失败信号；
两侧一律 ``max_concurrency=1`` 串行化 ⇒ 轮内顺序确定。

**编号纪律**（FR-027）：文件局部编号 D-01…（新独立 parity 文件 · B31F1 /
B33F1 / B7F2 注入差分先例）；全仓碰撞扫描留档 = T049。

⚠️ **已钉死的行为判词**（探针 2026-12-15 · 上游实测）：

* **输入过滤面**（R-1 开放点①）：子图入参 = **共享键交集**（父有子无的键
  不进子图 · 上游探针 B 实证 ``child sees: {'x': 1}``）；
* **终值写回映射**（R-1 开放点②）：子图终值按**父键过滤**（子有父无的键
  丢弃 · 上游 ``output_keys`` 同款 · 探针 B ``z=99`` 不出现）；
* **归约通道怪癖照抄**（原则 XI 纪律②）：共享归约通道 ⇒ 子见父值全量 ⇒
  写回经父 reducer 再归约 ⇒ ``['root','root','child']``（上游同款「重复」·
  MUST NOT 顺手修 · 探针实证）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import operator
from typing import Annotated

import pytest
from typing_extensions import TypedDict

from freegraph.graph import END, START, StateGraph as FGStateGraph

lg_graph = pytest.importorskip("langgraph.graph")

LGStateGraph = lg_graph.StateGraph
LGSTART = lg_graph.START
LGEND = lg_graph.END

#: 两侧一律串行 ⇒ 轮内顺序确定（差分可逐项比较）。
_CONFIG = {"max_concurrency": 1}


class _S(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _child_factory():
    """子图工厂：节点 ``sn`` 记 ``sn`` 并 ``x+1``。"""

    def sn(state: dict) -> dict:
        return {"x": state["x"] + 1, "log": ["sn"]}

    sub = FGStateGraph(_S)
    sub.add_node("sn", sn)
    sub.add_edge(LGSTART, "sn")
    sub.add_edge("sn", LGEND)
    return sub.compile()


def _lg_child_factory():
    def sn(state: dict) -> dict:
        return {"x": state["x"] + 1, "log": ["sn"]}

    sub = LGStateGraph(_S)
    sub.add_node("sn", sn)
    sub.add_edge(LGSTART, "sn")
    sub.add_edge("sn", LGEND)
    return sub.compile()


def _parent_factory(child: Any):
    par = FGStateGraph(_S)
    par.add_node("child", child)
    par.add_edge(LGSTART, "child")
    par.add_edge("child", LGEND)
    return par.compile()


def _lg_parent_factory(child: Any):
    par = LGStateGraph(_S)
    par.add_node("child", child)
    par.add_edge(LGSTART, "child")
    par.add_edge("child", LGEND)
    return par.compile()


# ── D-01 · 编译子图直接作节点（共享键直通）────────────────────────────


def test_d01_compiled_subgraph_as_node() -> None:
    """D-01 · 形态① 共享键直通：节点序列 / 最终状态逐项一致（SAME 目标）。"""
    fg_out = _parent_factory(_child_factory()).invoke(
        {"x": 1, "log": []}, _CONFIG
    )
    up_out = _lg_parent_factory(_lg_child_factory()).invoke(
        {"x": 1, "log": []}, _CONFIG
    )
    assert fg_out == up_out, f"D-01 分叉: fg={fg_out} up={up_out}"
    assert fg_out["x"] == 2
    assert fg_out["log"] == ["sn"]


# ── D-02 · 不同 schema · 节点内 wrapper 调用 ──────────────────────────


def test_d02_in_node_wrapper() -> None:
    """D-02 · 形态② wrapper 映射：映射后最终状态一致（SAME 目标）。"""

    class _P(TypedDict):
        v: str
        log: Annotated[list, operator.add]

    class _C(TypedDict):
        w: str
        log: Annotated[list, operator.add]

    def build(fg: bool):
        SGraph = FGStateGraph if fg else LGStateGraph
        SubSGraph = FGStateGraph if fg else LGStateGraph

        def sn(state: dict) -> dict:
            return {"w": state["w"].upper(), "log": ["sn"]}

        sub = SubSGraph(_C)
        sub.add_node("sn", sn)
        sub.add_edge(LGSTART, "sn")
        sub.add_edge("sn", LGEND)
        subc = sub.compile()

        def wrapper(state: dict) -> dict:
            out = subc.invoke({"w": state["v"], "log": []})
            return {"v": out["w"], "log": out["log"]}

        par = SGraph(_P)
        par.add_node("wrap", wrapper)
        par.add_edge(LGSTART, "wrap")
        par.add_edge("wrap", LGEND)
        return par.compile()

    fg_out = build(True).invoke({"v": "hi", "log": []}, _CONFIG)
    up_out = build(False).invoke({"v": "hi", "log": []}, _CONFIG)
    assert fg_out == up_out, f"D-02 分叉: fg={fg_out} up={up_out}"
    assert fg_out["v"] == "HI"


# ── D-03 · 同一子图实例复用两个父图（隔离边界实测）────────────────────


def test_d03_instance_reuse_two_parents() -> None:
    """D-03 · 复用是上游子图卖点之一：同一编译实例挂两个父图 ⇒ 双跑行为
    一致（KR-8 无共享可变态 · 隔离边界以本探针钉死）。"""
    fg_child = _child_factory()
    fg_a = _parent_factory(fg_child).invoke({"x": 1, "log": []}, _CONFIG)
    fg_b = _parent_factory(fg_child).invoke({"x": 10, "log": []}, _CONFIG)

    up_child = _lg_child_factory()
    up_a = _lg_parent_factory(up_child).invoke({"x": 1, "log": []}, _CONFIG)
    up_b = _lg_parent_factory(up_child).invoke({"x": 10, "log": []}, _CONFIG)

    assert fg_a == up_a, f"D-03a 分叉: fg={fg_a} up={up_a}"
    assert fg_b == up_b, f"D-03b 分叉: fg={fg_b} up={up_b}"
    # 复用不串扰（两次运行相互独立）
    assert fg_a["x"] == 2 and fg_b["x"] == 11


def test_d03_reuse_two_positions_same_parent() -> None:
    """D-03 增强：同一父图两个节点位置复用同一实例（c1 → c2 串行）。"""
    fg_child = _child_factory()
    fg = FGStateGraph(_S)
    fg.add_node("c1", fg_child)
    fg.add_node("c2", fg_child)
    fg.add_edge(LGSTART, "c1")
    fg.add_edge("c1", "c2")
    fg.add_edge("c2", LGEND)

    up_child = _lg_child_factory()
    up = LGStateGraph(_S)
    up.add_node("c1", up_child)
    up.add_node("c2", up_child)
    up.add_edge(LGSTART, "c1")
    up.add_edge("c1", "c2")
    up.add_edge("c2", LGEND)

    fg_out = fg.compile().invoke({"x": 0, "log": []}, _CONFIG)
    up_out = up.compile().invoke({"x": 0, "log": []}, _CONFIG)
    assert fg_out == up_out, f"D-03c 分叉: fg={fg_out} up={up_out}"
    assert fg_out["x"] == 2
    # 归约怪癖同款（模块头注记③）：c2 的输入含父 log 全量 ⇒ 子终值再含之
    # ⇒ 写回三重叠加 = ['sn','sn','sn']（上游同款 · MUST NOT 顺手修）
    assert fg_out["log"] == ["sn", "sn", "sn"]


# ══ T021 · US2 差分（D-04 / D-05 / D-09 / D-11）═══════════════════════


def _interrupt_child_node(state: dict) -> dict:
    from langgraph.types import interrupt as lg_interrupt

    v = lg_interrupt("need")
    return {"x": state["x"] + v}


def _fg_interrupt_child(state: dict) -> dict:
    from freegraph.graph import interrupt as fg_interrupt

    v = fg_interrupt("need")
    return {"x": state["x"] + v}


def _two_layers(fg: bool, saver):
    """双层图中断图（两侧同款结构 · 中断值一致）。"""
    SGraph = FGStateGraph if fg else LGStateGraph
    child_fn = _fg_interrupt_child if fg else _interrupt_child_node
    sub = SGraph(_S)
    sub.add_node("cn", child_fn)
    sub.add_edge(LGSTART, "cn")
    sub.add_edge("cn", LGEND)
    par = SGraph(_S)
    par.add_node("child", sub.compile())
    par.add_edge(LGSTART, "child")
    par.add_edge("child", LGEND)
    return par.compile(checkpointer=saver) if saver is not None else par.compile()


def _ns_keys_of(saver, fg: bool, thread: str) -> set[str]:
    """saver 存储的 ns 键集合（两侧内省结构不同 · 归一为 ns 字符串集）。"""
    if fg:
        return {key[1] for key in saver._threads if key[0] == thread}
    # 上游 InMemorySaver：storage[thread_id][ns]
    return set(saver.storage[thread].keys())


def _assert_ns_shape(pairs: set[str], label: str) -> None:
    """ns 键**段结构**判据（DIFF ④：字节形态差异已登记 —— 上游 uuid vs
    freegraph blake2b 段 · 结构同构 = ``''`` + ``child:<非空段>``）。"""
    assert "" in pairs, f"{label}: 根维度缺失: {pairs}"
    child_keys = pairs - {""}
    assert len(child_keys) == 1, f"{label}: 子层维度应恰一: {pairs}"
    (child_ns,) = child_keys
    name, _, segment = child_ns.partition(":")
    assert name == "child" and segment, f"{label}: 子 ns 段结构: {child_ns!r}"


# ── D-04 · 双层图 MemorySaver 载荷 ns ─────────────────────────────────


def test_d04_saver_payload_ns() -> None:
    """D-04 · HITL 后 saver ns 维度：两侧同款 ``{'' , 'child:<段>'}`` 结构
    （段结构判据 · DIFF ④ 字节形态差异已登记）· 跨挂起→恢复稳定。"""
    from freegraph.persistence import MemorySaver as FGMem

    fg_saver = FGMem()
    fg = _two_layers(True, fg_saver)
    fg_cfg = {"configurable": {"thread_id": "t4"}}
    fg.invoke({"x": 1, "log": []}, fg_cfg)
    fg.invoke(_fg_resume(), fg_cfg)

    up_saver = _lg_memory()
    up = _two_layers(False, up_saver)
    up_cfg = {"configurable": {"thread_id": "t4"}}
    up.invoke({"x": 1, "log": []}, up_cfg)
    up.invoke(_lg_resume(), up_cfg)

    fg_pairs = _ns_keys_of(fg_saver, True, "t4")
    up_pairs = _ns_keys_of(up_saver, False, "t4")
    _assert_ns_shape(fg_pairs, "D-04 fg")
    _assert_ns_shape(up_pairs, "D-04 up")


def _fg_resume():
    from freegraph.graph import Command

    return Command(resume=10)


def _lg_resume():
    from langgraph.types import Command

    return Command(resume=10)


def _lg_memory():
    from langgraph.checkpoint.memory import InMemorySaver

    return InMemorySaver()


# ── D-05 · SqliteSaver ns 载荷 JSON 往返 ──────────────────────────────


def test_d05_sqlite_ns_roundtrip() -> None:
    """D-05 · Sqlite ns 往返不丢（serde 边界表对位 · 上游缺席即 skip）。"""
    pytest.importorskip("langgraph.checkpoint.sqlite")
    import sqlite3

    from freegraph.persistence.sqlite import SqliteSaver as FGSqlite

    fg_conn = sqlite3.connect(":memory:", check_same_thread=False)
    fg_saver = FGSqlite(fg_conn)
    fg = _two_layers(True, fg_saver)
    fg.invoke({"x": 1, "log": []}, {"configurable": {"thread_id": "t5"}})
    fg.invoke(_fg_resume(), {"configurable": {"thread_id": "t5"}})

    from langgraph.checkpoint.sqlite import SqliteSaver as LGSqlite

    with LGSqlite.from_conn_string(":memory:") as up_saver:
        up = _two_layers(False, up_saver)
        up.invoke({"x": 1, "log": []}, {"configurable": {"thread_id": "t5"}})
        up.invoke(_lg_resume(), {"configurable": {"thread_id": "t5"}})
        up_pairs = _sqlite_ns_keys(up_saver, "t5")

    fg_pairs = _sqlite_ns_keys(fg_saver, "t5")
    _assert_ns_shape(fg_pairs, "D-05 fg")
    _assert_ns_shape(up_pairs, "D-05 up")


def _sqlite_ns_keys(saver, thread: str) -> set[str]:
    """Sqlite 双端的 ns 键集合（freegraph：``_threads`` 键；上游：直查连接）。"""
    if hasattr(saver, "_threads"):
        return {key[1] for key in saver._threads if key[0] == thread}
    conn = getattr(saver, "conn", None)
    if conn is None:
        raise AssertionError("无法内省上游 SqliteSaver 连接")
    rows = conn.execute(
        "SELECT DISTINCT checkpoint_ns FROM checkpoints WHERE thread_id=?",
        (thread,),
    ).fetchall()
    return {row[0] for row in rows}


# ── D-09 · stream(subgraphs=True) ns 元组 ─────────────────────────────


def test_d09_stream_ns_tuples() -> None:
    """D-09 · 中断轮事件 ns：两侧同款「子层单元素先 · 根 ``()`` 后」+
    中断值一致（ns 字节形态差异 = DIFF ④ 已登记 · 结构判据）。

    ⚠️ **上游怪癖注记（探针 2026-12-15 实证）**：``langgraph 1.2.11`` 的
    ``stream(subgraphs=True)`` + ``max_concurrency=1`` + 中断 ⇒ 上游
    ``_runner.py:283`` ``concurrent.futures.wait`` **死锁**（无 mc 正常）
    ⇒ 本场景两侧一律**不带** ``max_concurrency``（怪癖照抄纪律不适用于
    上游自身缺陷 · 差分场景规避并在此登记）。
    """
    from freegraph.persistence import MemorySaver as FGMem

    fg_events = list(
        _two_layers(True, FGMem()).stream(
            {"x": 1, "log": []},
            {"configurable": {"thread_id": "t9"}},
            stream_mode="updates",
            subgraphs=True,
        )
    )
    up_events = list(
        _two_layers(False, _lg_memory()).stream(
            {"x": 1, "log": []},
            {"configurable": {"thread_id": "t9"}},
            stream_mode="updates",
            subgraphs=True,
        )
    )

    def interrupt_shape(events, fg: bool):
        shape = []
        for item in events:
            ns, chunk = item
            if fg:
                # freegraph：chunk = 四键信封（updates 档 · F-6 形状）
                if chunk.get("stream_mode") != "updates":
                    continue
                inner = chunk.get("payload")
            else:
                # 上游：chunk = 事件载荷本体（updates 档）
                inner = chunk
            if isinstance(inner, dict) and "__interrupt__" in inner:
                values = tuple(
                    getattr(i, "value", None) for i in inner["__interrupt__"]
                )
                shape.append((len(ns), values))
        return shape

    fg_shape = interrupt_shape(fg_events, True)
    up_shape = interrupt_shape(up_events, False)
    assert fg_shape == up_shape, f"D-09 分叉: fg={fg_shape} up={up_shape}"
    # P-hitl 形状：子层（ns 1 元素）先 · 根（()）后 · 中断值一致
    assert fg_shape, "中断轮应有 __interrupt__ 事件"
    assert fg_shape[0][0] == 1 and fg_shape[-1][0] == 0
    assert all(v == ("need",) for _, v in fg_shape)


# ── D-11 · get_state(subgraphs=True) 聚合 ─────────────────────────────


def test_d11_get_state_subgraphs_aggregation() -> None:
    """D-11 · 聚合快照语义一致：根 values/next + 子层 task.state 的
    values/next/中断值逐项一致（ns 字段 = DIFF ④ 结构判据）。"""
    from freegraph.persistence import MemorySaver as FGMem

    fg_saver = FGMem()
    fg_compiled = _two_layers(True, fg_saver)
    fg_cfg = {"configurable": {"thread_id": "t11"}}
    fg_compiled.invoke({"x": 1, "log": []}, fg_cfg)
    fg_snap = fg_compiled.get_state(fg_cfg, subgraphs=True)

    up_saver = _lg_memory()
    up_compiled = _two_layers(False, up_saver)
    up_cfg = {"configurable": {"thread_id": "t11"}}
    up_compiled.invoke({"x": 1, "log": []}, up_cfg)
    up_snap = up_compiled.get_state(up_cfg, subgraphs=True)

    assert fg_snap is not None and up_snap is not None
    # 根层：values / next 一致
    assert fg_snap.values == up_snap.values, "D-11 根 values 分叉"
    assert tuple(fg_snap.next) == tuple(up_snap.next), "D-11 根 next 分叉"
    # 子层：task.state 挂载（上游探针 C 形状）
    fg_child_tasks = [t for t in fg_snap.tasks if t.name == "child"]
    up_child_tasks = [t for t in up_snap.tasks if t.name == "child"]
    assert fg_child_tasks and up_child_tasks
    fg_state = fg_child_tasks[0].state
    up_state = up_child_tasks[0].state
    assert fg_state is not None and up_state is not None, "D-11 子层快照缺失"
    assert fg_state.values == up_state.values, "D-11 子 values 分叉"
    assert tuple(fg_state.next) == tuple(up_state.next), "D-11 子 next 分叉"
    fg_interrupts = tuple(getattr(i, "value", None) for i in fg_state.interrupts)
    up_interrupts = tuple(getattr(i, "value", None) for i in up_state.interrupts)
    assert fg_interrupts == up_interrupts == ("need",), "D-11 子中断值分叉"
    # 根 interrupts 值一致
    assert tuple(
        getattr(i, "value", None) for i in fg_snap.interrupts
    ) == tuple(getattr(i, "value", None) for i in up_snap.interrupts)


# ══ T026 · US3 差分（D-06 / D-07 / D-08）═════════════════════════════
#
# ⚠️ 上游怪癖注记（D-09 头注同款）：stream + subgraphs + max_concurrency=1
# ⇒ 上游死锁（探针 2026-12-15）⇒ 本组一律不带 max_concurrency。


def _interrupt_events_shape(events, fg: bool):
    """中断轮 ``__interrupt__`` 事件形状序列 ``[(ns 元素数, 中断值…), …]``。"""
    shape = []
    for item in events:
        ns, chunk = item
        if fg:
            if chunk.get("stream_mode") != "updates":
                continue
            inner = chunk.get("payload")
        else:
            inner = chunk
        if isinstance(inner, dict) and "__interrupt__" in inner:
            values = tuple(
                getattr(i, "value", None) for i in inner["__interrupt__"]
            )
            shape.append((len(ns), values))
    return shape


def _two_layer_interrupt(fg: bool, saver):
    SGraph = FGStateGraph if fg else LGStateGraph
    child_fn = _fg_interrupt_child if fg else _interrupt_child_node
    sub = SGraph(_S)
    sub.add_node("cn", child_fn)
    sub.add_edge(LGSTART, "cn")
    sub.add_edge("cn", LGEND)
    par = SGraph(_S)
    par.add_node("child", sub.compile())
    par.add_edge(LGSTART, "child")
    par.add_edge("child", LGEND)
    return par.compile(checkpointer=saver)


def _three_layer_interrupt(fg: bool, saver):
    SGraph = FGStateGraph if fg else LGStateGraph
    leaf_fn = _fg_leaf_interrupt if fg else _lg_leaf_interrupt
    inner = SGraph(_S)
    inner.add_node("leaf", leaf_fn)
    inner.add_edge(LGSTART, "leaf")
    inner.add_edge("leaf", LGEND)
    mid = SGraph(_S)
    mid.add_node("inner", inner.compile())
    mid.add_edge(LGSTART, "inner")
    mid.add_edge("inner", LGEND)
    par = SGraph(_S)
    par.add_node("mid", mid.compile())
    par.add_edge(LGSTART, "mid")
    par.add_edge("mid", LGEND)
    return par.compile(checkpointer=saver)


def _fg_leaf_interrupt(state: dict) -> dict:
    from freegraph.graph import interrupt as fg_interrupt

    v = fg_interrupt("deep")
    return {"x": state["x"] + v}


def _lg_leaf_interrupt(state: dict) -> dict:
    from langgraph.types import interrupt as lg_interrupt

    v = lg_interrupt("deep")
    return {"x": state["x"] + v}


# ── D-06 · 子图内 interrupt 冒泡 + Command(resume) 回投 ────────────────


def test_d06_cross_layer_interrupt_resume() -> None:
    """D-06 · 事件序列 + 最终状态一致：中断轮 = 子层（ns 1 元素）先 ·
    根 ``()`` 后；挂起 invoke 不抛；resume 定向回投 ⇒ 终态一致。"""
    from freegraph.persistence import MemorySaver as FGMem

    # 相位 1（事件形状）
    fg_shape = _interrupt_events_shape(
        list(
            _two_layer_interrupt(True, FGMem()).stream(
                {"x": 1, "log": []},
                {"configurable": {"thread_id": "d6e"}},
                stream_mode="updates",
                subgraphs=True,
            )
        ),
        True,
    )
    up_shape = _interrupt_events_shape(
        list(
            _two_layer_interrupt(False, _lg_memory()).stream(
                {"x": 1, "log": []},
                {"configurable": {"thread_id": "d6e"}},
                stream_mode="updates",
                subgraphs=True,
            )
        ),
        False,
    )
    assert fg_shape == up_shape, f"D-06 事件分叉: fg={fg_shape} up={up_shape}"
    assert fg_shape == [(1, ("need",)), (0, ("need",))], (
        f"D-06 形状应为子先根后: {fg_shape}"
    )

    # 相位 2（挂起不抛 + resume 终态）
    fg_saver = FGMem()
    fg_cfg = {"configurable": {"thread_id": "d6"}}
    fg_compiled = _two_layer_interrupt(True, fg_saver)
    suspended = fg_compiled.invoke({"x": 1, "log": []}, fg_cfg)
    assert "__interrupt__" in suspended, "D-06 fg 挂起应不抛（挂起态返回）"

    up_saver = _lg_memory()
    up_cfg = {"configurable": {"thread_id": "d6"}}
    up_compiled = _two_layer_interrupt(False, up_saver)
    up_suspended = up_compiled.invoke({"x": 1, "log": []}, up_cfg)
    assert "__interrupt__" in up_suspended, "D-06 up 挂起应不抛"

    fg_done = fg_compiled.invoke(_fg_resume(), fg_cfg)
    up_done = up_compiled.invoke(_lg_resume(), up_cfg)
    assert fg_done["x"] == up_done["x"] == 11, (
        f"D-06 终态分叉: fg={fg_done['x']} up={up_done['x']}"
    )


# ── D-07 · 三层嵌套中断 / resume ───────────────────────────────────────


def test_d07_three_layer_interrupt_resume() -> None:
    """D-07 · 逐层 ns 正确（内层 2 元素 → 中层 1 元素 → 根 ``()`` ·
    上游探针 2026-12-15 实证形状）· 完成态一致。"""
    from freegraph.persistence import MemorySaver as FGMem

    fg_shape = _interrupt_events_shape(
        list(
            _three_layer_interrupt(True, FGMem()).stream(
                {"x": 0, "log": []},
                {"configurable": {"thread_id": "d7e"}},
                stream_mode="updates",
                subgraphs=True,
            )
        ),
        True,
    )
    up_shape = _interrupt_events_shape(
        list(
            _three_layer_interrupt(False, _lg_memory()).stream(
                {"x": 0, "log": []},
                {"configurable": {"thread_id": "d7e"}},
                stream_mode="updates",
                subgraphs=True,
            )
        ),
        False,
    )
    assert fg_shape == up_shape, f"D-07 事件分叉: fg={fg_shape} up={up_shape}"
    assert fg_shape == [(2, ("deep",)), (1, ("deep",)), (0, ("deep",))], (
        f"D-07 形状应为内→中→根: {fg_shape}"
    )

    fg_saver = FGMem()
    fg_cfg = {"configurable": {"thread_id": "d7"}}
    fg_compiled = _three_layer_interrupt(True, fg_saver)
    fg_compiled.invoke({"x": 0, "log": []}, fg_cfg)
    fg_done = fg_compiled.invoke(
        _fg_resume_map(5), fg_cfg
    )

    up_saver = _lg_memory()
    up_cfg = {"configurable": {"thread_id": "d7"}}
    up_compiled = _three_layer_interrupt(False, up_saver)
    up_compiled.invoke({"x": 0, "log": []}, up_cfg)
    up_done = up_compiled.invoke(_lg_resume_map(5), up_cfg)

    assert fg_done["x"] == up_done["x"] == 5, (
        f"D-07 终态分叉: fg={fg_done['x']} up={up_done['x']}"
    )


def _fg_resume_map(v):
    from freegraph.graph import Command

    return Command(resume=v)


def _lg_resume_map(v):
    from langgraph.types import Command

    return Command(resume=v)


# ── D-08 · 无 checkpointer + resume（B10F1 既有登记口径）───────────────


def test_d08_no_saver_resume_failure_signal() -> None:
    """D-08 · 失败信号对位（**按既有登记** · 非 SAME）：两侧 resume 均
    失败；freegraph = ``InterruptError``（B10F1 X-2 类型差异已登记）·
    上游 = ``RuntimeError``（``_loop.py:905-908`` 文案母版）；**均不静默
    降级**。"""
    from freegraph.runtime.errors import InterruptError

    fg_compiled = _two_layer_interrupt(True, None)
    suspended = fg_compiled.invoke(
        {"x": 1, "log": []}, {"configurable": {"thread_id": "d8"}}
    )
    assert "__interrupt__" in suspended, "无 saver 挂起本身可用"
    with pytest.raises(InterruptError):
        fg_compiled.invoke(
            _fg_resume(), {"configurable": {"thread_id": "d8"}}
        )

    up_compiled = _two_layer_interrupt(False, None)
    up_suspended = up_compiled.invoke(
        {"x": 1, "log": []}, {"configurable": {"thread_id": "d8"}}
    )
    assert "__interrupt__" in up_suspended
    with pytest.raises(RuntimeError) as excinfo:
        up_compiled.invoke(_lg_resume(), {"configurable": {"thread_id": "d8"}})
    assert "without checkpointer" in str(excinfo.value), (
        f"上游文案母版对位: {excinfo.value}"
    )


# ══ T029 · US4 差分（D-14 / D-15 / D-16 / D-17）═══════════════════════


def _inherit_graph(fg: bool, child_checkpointer: Any, saver: Any):
    """继承语义差分图（子图 checkpointer 形态可变 · 父恒挂 saver）。"""
    SGraph = FGStateGraph if fg else LGStateGraph

    def cn(state: dict) -> dict:
        return {"x": state["x"] + 1}

    sub = SGraph(_S)
    sub.add_node("cn", cn)
    sub.add_edge(LGSTART, "cn")
    sub.add_edge("cn", LGEND)
    par = SGraph(_S)
    par.add_node("child", sub.compile(checkpointer=child_checkpointer))
    par.add_edge(LGSTART, "child")
    par.add_edge("child", LGEND)
    return par.compile(checkpointer=saver)


# ── D-14 · 子图 compile(None) 继承父图 saver ───────────────────────────


def test_d14_none_inherits_parent_saver() -> None:
    """D-14 · None 继承：子层 checkpoint 落**父图 saver**（两侧同款
    ns 维度结构判据 · DIFF ④）。"""
    from freegraph.persistence import MemorySaver as FGMem

    fg_saver = FGMem()
    fg = _inherit_graph(True, None, fg_saver)
    fg.invoke({"x": 1, "log": []}, {"configurable": {"thread_id": "d14"}})
    fg_ns = {key[1] for key in fg_saver._threads}

    up_saver = _lg_memory()
    up = _inherit_graph(False, None, up_saver)
    up.invoke({"x": 1, "log": []}, {"configurable": {"thread_id": "d14"}})
    up_ns = set(up_saver.storage["d14"].keys())

    _assert_ns_shape(fg_ns, "D-14 fg")
    _assert_ns_shape(up_ns, "D-14 up")


# ── D-15 · 子图 compile(True) = 继承旗标合法 ───────────────────────────


def test_d15_child_true_flag_inherits() -> None:
    """D-15 · True 旗标：子图作子图运行 ⇒ 继承合法（两侧均正常完成 ·
    终态一致 · 不触根图失败路径）。"""
    from freegraph.persistence import MemorySaver as FGMem

    fg_saver = FGMem()
    fg_out = _inherit_graph(True, True, fg_saver).invoke(
        {"x": 1, "log": []}, {"configurable": {"thread_id": "d15"}}
    )
    up_saver = _lg_memory()
    up_out = _inherit_graph(False, True, up_saver).invoke(
        {"x": 1, "log": []}, {"configurable": {"thread_id": "d15"}}
    )
    assert fg_out["x"] == up_out["x"] == 2, (
        f"D-15 终态分叉: fg={fg_out['x']} up={up_out['x']}"
    )
    fg_ns = {key[1] for key in fg_saver._threads}
    _assert_ns_shape(fg_ns, "D-15 fg")


# ── D-16 · 根图 compile(True) ⇒ RuntimeError（文案逐字对位）────────────


def test_d16_root_true_runtime_error() -> None:
    """D-16 · 根图 True ⇒ ``RuntimeError`` 文案逐字（B7F2 已签判词 ·
    上游同款 · 两侧对位）。"""
    from freegraph.persistence import MemorySaver as FGMem

    fg_compiled = _inherit_graph(True, None, True)  # 根语境 True（无覆盖）
    with pytest.raises(RuntimeError) as fg_exc:
        fg_compiled.invoke(
            {"x": 1, "log": []}, {"configurable": {"thread_id": "d16"}}
        )

    up_compiled = _inherit_graph(False, None, True)
    with pytest.raises(RuntimeError) as up_exc:
        up_compiled.invoke(
            {"x": 1, "log": []}, {"configurable": {"thread_id": "d16"}}
        )
    assert str(fg_exc.value) == str(up_exc.value), (
        f"D-16 文案分叉: fg={fg_exc.value!r} up={up_exc.value!r}"
    )
    assert "checkpointer=True cannot be used for root graphs" in str(
        fg_exc.value
    )


# ── D-17 · E-56b 路径复测（True + 子图语境 · Q4 复核）──────────────────


def test_d17_e56b_path_recheck() -> None:
    """D-17 · E-56b 复测（FR-021 · Q4 二分支）：``True`` + 子图语境 ⇒
    **上游同款行为自然成立**（继承合法 · 正常完成 · 终态一致）——
    freegraph 的 subgraph 语境恒补丁 ns + ``__pregel_checkpointer`` ⇒
    分支② 命中 ⇒ 上游 ``KeyError('checkpoint_ns')`` 路径（裸 config）
    无对位物 ⇒ **X-01 无需偏离登记**（行为面对位 · T028 复核结论）。"""
    from freegraph.persistence import MemorySaver as FGMem

    fg_saver = FGMem()
    fg_out = _inherit_graph(True, True, fg_saver).invoke(
        {"x": 3, "log": []}, {"configurable": {"thread_id": "d17"}}
    )
    up_saver = _lg_memory()
    up_out = _inherit_graph(False, True, up_saver).invoke(
        {"x": 3, "log": []}, {"configurable": {"thread_id": "d17"}}
    )
    assert fg_out["x"] == up_out["x"] == 4, (
        f"D-17 终态分叉: fg={fg_out['x']} up={up_out['x']}"
    )


# ══ T033 · US5 差分（D-10）═══════════════════════════════════════════


def _xray_graphs(fg: bool):
    """三层图（par→mid→inner→sn）双侧构建 · 返回 compiled。"""
    SGraph = FGStateGraph if fg else LGStateGraph
    inner = SGraph(_S)
    inner.add_node("sn", lambda s: {"x": s["x"]})
    inner.add_edge(LGSTART, "sn")
    inner.add_edge("sn", LGEND)
    mid = SGraph(_S)
    mid.add_node("inner", inner.compile())
    mid.add_edge(LGSTART, "inner")
    mid.add_edge("inner", LGEND)
    par = SGraph(_S)
    par.add_node("mid", mid.compile())
    par.add_edge(LGSTART, "mid")
    par.add_edge("mid", LGEND)
    return par.compile()


def _xray_shape(graph) -> tuple[list[str], list[tuple[str, str]]]:
    nodes = graph.nodes
    ids = sorted(
        n.id for n in (nodes.values() if hasattr(nodes, "values") else nodes)
    )
    edges = sorted((e.source, e.target) for e in graph.edges)
    return ids, edges


def test_d10_xray_depth_parity() -> None:
    """D-10 · 三层图四深度 + 单子图节点 / 首尾歧义边界（KR-4）：
    节点/边集合按深度语义**逐项一致**（B3/B1/B2 探针 2026-12-15 实证）。"""
    fg_compiled = _xray_graphs(True)
    up_compiled = _xray_graphs(False)

    # 四深度形态（True ≡ 2 ≡ -1 不限 · 1 一层 · 0 ≡ False 不穿）
    for fg_xv, up_xv in ((True, True), (2, 2), (-1, -1), (1, 1), (0, 0), (False, False)):
        fg_shape = _xray_shape(fg_compiled.get_graph(xray=fg_xv))
        up_shape = _xray_shape(up_compiled.get_graph(xray=up_xv))
        assert fg_shape == up_shape, (
            f"D-10 xray={fg_xv!r} 分叉:\n fg={fg_shape}\n up={up_shape}"
        )
    # 判词锚点（P-xray/B3 实证形状）
    assert _xray_shape(fg_compiled.get_graph(xray=True))[0] == [
        "__end__", "__start__", "mid:inner:sn",
    ]
    assert _xray_shape(fg_compiled.get_graph(xray=1))[0] == [
        "__end__", "__start__", "mid:inner",
    ]
    assert _xray_shape(fg_compiled.get_graph(xray=0))[0] == [
        "__end__", "__start__", "mid",
    ]

    # 单子图节点（B1：拍平 + 占位边重指）
    fg_sub = FGStateGraph(_S)
    fg_sub.add_node("sn", lambda s: {"x": s["x"]})
    fg_sub.add_edge(LGSTART, "sn")
    fg_sub.add_edge("sn", LGEND)
    fg_par = FGStateGraph(_S)
    fg_par.add_node("child", fg_sub.compile())
    fg_par.add_edge(LGSTART, "child")
    fg_par.add_edge("child", LGEND)

    up_sub = LGStateGraph(_S)
    up_sub.add_node("sn", lambda s: {"x": s["x"]})
    up_sub.add_edge(LGSTART, "sn")
    up_sub.add_edge("sn", LGEND)
    up_par = LGStateGraph(_S)
    up_par.add_node("child", up_sub.compile())
    up_par.add_edge(LGSTART, "child")
    up_par.add_edge("child", LGEND)

    fg_shape = _xray_shape(fg_par.compile().get_graph(xray=True))
    up_shape = _xray_shape(up_par.compile().get_graph(xray=True))
    assert fg_shape == up_shape, f"D-10 单子图分叉:\n fg={fg_shape}\n up={up_shape}"
    assert fg_shape[0] == ["__end__", "__start__", "child:sn"]

    # 首尾歧义（B2：哨兵保留 + 前缀 · trim 不生效）
    fg_sub2 = FGStateGraph(_S)
    fg_sub2.add_node("a", lambda s: {"x": s["x"]})
    fg_sub2.add_node("b", lambda s: {"x": s["x"]})
    fg_sub2.add_edge(LGSTART, "a")
    fg_sub2.add_edge(LGSTART, "b")
    fg_sub2.add_edge("a", LGEND)
    fg_sub2.add_edge("b", LGEND)
    fg_par2 = FGStateGraph(_S)
    fg_par2.add_node("child", fg_sub2.compile())
    fg_par2.add_edge(LGSTART, "child")
    fg_par2.add_edge("child", LGEND)

    up_sub2 = LGStateGraph(_S)
    up_sub2.add_node("a", lambda s: {"x": s["x"]})
    up_sub2.add_node("b", lambda s: {"x": s["x"]})
    up_sub2.add_edge(LGSTART, "a")
    up_sub2.add_edge(LGSTART, "b")
    up_sub2.add_edge("a", LGEND)
    up_sub2.add_edge("b", LGEND)
    up_par2 = LGStateGraph(_S)
    up_par2.add_node("child", up_sub2.compile())
    up_par2.add_edge(LGSTART, "child")
    up_par2.add_edge("child", LGEND)

    fg_shape = _xray_shape(fg_par2.compile().get_graph(xray=True))
    up_shape = _xray_shape(up_par2.compile().get_graph(xray=True))
    assert fg_shape == up_shape, f"D-10 歧义边界分叉:\n fg={fg_shape}\n up={up_shape}"
    assert fg_shape[0] == [
        "__end__", "__start__",
        "child:__end__", "child:__start__", "child:a", "child:b",
    ]


# ══ T037 · US6 差分（D-12 / D-13）══════════════════════════════════════


def _send_parent_graphs(fg: bool):
    """a →(Send("child", arg))→ child（子图 sn）→ END 双侧构建。"""
    SGraph = FGStateGraph if fg else LGStateGraph
    SendT = _fg_send if fg else _lg_send

    def sn(state: dict) -> dict:
        return {"x": state["x"] + 1, "log": ["sn"]}

    sub = SGraph(_S)
    sub.add_node("sn", sn)
    sub.add_edge(LGSTART, "sn")
    sub.add_edge("sn", LGEND)

    par = SGraph(_S)
    par.add_node("a", lambda s: {"log": ["a"]})
    par.add_node("child", sub.compile())
    par.add_conditional_edges(
        "a",
        lambda s: [SendT("child", {"x": 5, "log": ["sent"]})],
        ["child"],
    )
    par.add_edge(LGSTART, "a")
    par.add_edge("child", LGEND)
    return par.compile()


def _fg_send(node, arg):
    from freegraph.graph import Send

    return Send(node, arg)


def _lg_send(node, arg):
    from langgraph.types import Send

    return Send(node, arg)


# ── D-12 · Send 目标 = 子图节点 fan-out ────────────────────────────────


def test_d12_send_to_subgraph_node() -> None:
    """D-12 · fan-out 施于子图节点：执行序列 + 最终状态一致（SAME 目标 ·
    载体级 · B11F1 描述符契约不破）。"""
    fg_out = _send_parent_graphs(True).invoke({"x": 0, "log": []})
    up_out = _send_parent_graphs(False).invoke({"x": 0, "log": []})
    assert fg_out["x"] == up_out["x"], f"D-12 x 分叉: {fg_out} vs {up_out}"
    assert sorted(fg_out["log"]) == sorted(up_out["log"]), (
        f"D-12 log 分叉: {fg_out['log']} vs {up_out['log']}"
    )
    assert fg_out["x"] == 6
    assert {"a", "sn", "sent"} <= set(fg_out["log"])


# ── D-13 · Command(graph=PARENT) 载体行为（Q1 口径判词）────────────────


def _command_parent_graphs(fg: bool):
    """子图节点返回 ``Command(graph=PARENT)`` 的双侧构建（**类各归其主**：
    freegraph 侧用 ``freegraph.graph.Command`` · 上游侧用 ``langgraph.types.Command``）。"""
    SGraph = FGStateGraph if fg else LGStateGraph
    CommandT = _fg_command if fg else _lg_command
    parent_sentinel = "__parent__"

    def child_cmd(state: dict):
        return CommandT(graph=parent_sentinel, update={"log": ["from-child"]})

    sub = SGraph(_S)
    sub.add_node("cc", child_cmd)
    sub.add_edge(LGSTART, "cc")
    sub.add_edge("cc", LGEND)
    par = SGraph(_S)
    par.add_node("child", sub.compile())
    par.add_edge(LGSTART, "child")
    par.add_edge("child", LGEND)
    return par.compile()


def _fg_command(*, graph, update):
    from freegraph.graph import Command

    return Command(graph=graph, update=update)


def _lg_command(*, graph, update):
    from langgraph.types import Command

    return Command(graph=graph, update=update)


def test_d13_command_parent_carrier_parity() -> None:
    """D-13 · **判词 = SAME（B9F1 增量 · 值对拍升级 · 拆分而不删）**：

    * 上游：子图节点 ``Command(graph=PARENT)`` ⇒ **投递**父状态
      （``pregel/_retry.py:618-632`` claim/delivery · 探针 2026-12-15）；
    * freegraph：**同型投递**（B9F1 增量兑现 · 裁定 28 · research D-11 认领
      钩子 · 父终态与上游逐项相等）。

    ⚠️ **2026-12-15 升级记录（拆分而不删 · T047 实测清单）**：原判词 =
    **DIFF（Q1 边界登记）** —— freegraph 侧为**载体级冒泡**（``ParentCommand``
    raise · 无投递 · Q1 = A 冻结裁定「claim/delivery = 步 23 B9F1」）。本增量
    兑现后 ⇒ D-13 从「DIFF 登记」升级为**投递行为值对拍**（裁定 33 ·
    FR-034）。
    """
    # freegraph 侧：投递兑现（父终态含投递值）
    fg_out = _command_parent_graphs(True).invoke({"x": 0, "log": []})
    assert "from-child" in fg_out["log"], f"freegraph 投递: {fg_out}"

    # 上游侧：投递母版（父状态收到 from-child）
    up_out = _command_parent_graphs(False).invoke({"x": 0, "log": []})
    assert "from-child" in up_out["log"], f"上游投递母版: {up_out}"

    # 值对拍：父终态逐项相等（裁定 33 · 假 SAME == 0）
    assert fg_out == up_out, f"值对拍分叉: fg={fg_out} up={up_out}"


# ── D-13b · Send(__parent__) 上游对位（warning + 忽略 vs V-19 显式失败）──


def _send_parent_graphs_nested(fg: bool):
    """子图节点返回 ``Send(node="__parent__")`` 的双侧构建（类各归其主）。"""
    SGraph = FGStateGraph if fg else LGStateGraph
    SendT = _fg_send if fg else _lg_send

    def child_send(state: dict):
        return SendT("__parent__", {"x": state["x"]})

    sub = SGraph(_S)
    sub.add_node("cs", child_send)
    sub.add_edge(LGSTART, "cs")
    sub.add_edge("cs", LGEND)
    par = SGraph(_S)
    par.add_node("child", sub.compile())
    par.add_node("sink", lambda s: {"log": ["sink"]})
    par.add_edge(LGSTART, "child")
    par.add_edge("child", "sink")
    return par.compile()


def test_d13b_send_parent_upstream_counterpart() -> None:
    """D-13b · **判词 = DIFF（登记）**：上游 ``Send(node="__parent__")``
    ⇒ **warning + 忽略**（无认领路径 · 图继续 · 探针 2026-12-15 实证）；
    freegraph ⇒ **V-19 显式失败**（既有更严基线 · 「非法输入显式失败」
    口径保持）。子图语境 V-20 blanket 拒绝已撤（T036 · 通道存在）。"""
    import warnings

    # 上游侧：warning + 忽略（图继续到 sink）
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        up_out = _send_parent_graphs_nested(False).invoke(
            {"x": 0, "log": []}
        )
    assert "sink" in up_out["log"], f"上游应为 warning+忽略: {up_out}"

    # freegraph 侧：V-19 显式失败（V-20 不再触发）
    with pytest.raises(ValueError, match="V-19"):
        _send_parent_graphs_nested(True).invoke({"x": 0, "log": []})


# ══ T045 · Phase 10 差分（D-18 / D-19）══════════════════════════════════


# ── D-18 · recursion_limit 跨层计数（形状对位 · 非边界数值）────────────


def test_d18_recursion_limit_shape() -> None:
    """D-18 · 判词 = **形状对位**（R-11 · I-12）：嵌套图 + 小 limit ⇒
    两侧均 ``GraphRecursionError``（limit 值经 config **继承不扣减** ·
    各 loop **独立计数** · 谁先错 = 触发超限的那个 loop）。

    ⚠️ **边界数值分叉保持**（B28F1 R-3 既有登记：上游 3 / freegraph 2）
    ⇒ MUST NOT 比对边界数值 · MUST NOT 顺手修（冻结口径保持）。
    """
    from freegraph.contracts.errors import GraphRecursionError as FGRecursionError
    from langgraph.errors import GraphRecursionError as LGRecursionError

    def build(fg: bool):
        """子图自环嵌套图（两侧同款结构）。"""
        SGraph = FGStateGraph if fg else LGStateGraph
        sub = SGraph(_S)
        sub.add_node("lp", lambda s: {"log": ["lp"]})
        sub.add_edge(LGSTART, "lp")
        sub.add_conditional_edges("lp", lambda s: ["lp"], ["lp"])
        par = SGraph(_S)
        par.add_node("child", sub.compile())
        par.add_edge(LGSTART, "child")
        par.add_edge("child", LGEND)
        return par.compile()

    cfg = {"configurable": {"thread_id": "d18"}, "recursion_limit": 3}
    with pytest.raises(FGRecursionError):
        build(True).invoke({"x": 0, "log": []}, cfg)

    with pytest.raises(LGRecursionError):
        build(False).invoke({"x": 0, "log": []}, cfg)

    # 形状对位之二：同 limit 下**无环**嵌套图正常完成（limit 不误伤）
    fg_ok = _send_parent_graphs(True).invoke({"x": 0, "log": []}, cfg)
    up_ok = _send_parent_graphs(False).invoke({"x": 0, "log": []}, cfg)
    assert fg_ok["x"] == up_ok["x"] == 6


# ── D-19 · DeltaChannel 写侧（blob + seed + 账本 · Q6 = A）─────────────


def test_d19_delta_write_side_parity() -> None:
    """D-19 · **判词 = 读侧机制对位 SAME + 写侧落位 freegraph 实证**：

    * freegraph 侧（真实场景 · T042 同款）：双触发 ⇒ blob 落位
      ``_DeltaSnapshot`` · ``get_delta_channel_history`` seed **真实可读** ·
      账本键 ``delta_channels`` 在位 ⇒ ``prune`` 跳过判定生效；
    * 上游侧：**seed 缺席形状对拍**（B14F1 D-19 同款判据复确认 —— entry
      键集两侧一致）；
    * ⚠️ **登记（近似判词）**：上游 blob 注入实路径受 Beta serde 面限制
      （``InMemorySaver.put`` 对注入 ``channel_values`` 的丢弃行为 · 探针
      2026-12-15 实证）⇒ 上游真实 blob 对拍不可达 ⇒ 写侧落位以 freegraph
      实证承载 · **MUST NOT 假装做过真实对拍**。
    """
    from freegraph.contracts._delta import _DeltaSnapshot
    from freegraph.persistence import MemorySaver
    from freegraph.runtime import GraphSpec, NodeSpec, run_graph
    from freegraph.runtime.optional_channels import DeltaChannel

    def _reducer(base, writes):
        out = list(base or [])
        for item in writes or []:
            out.extend(item if isinstance(item, (list, tuple)) else [item])
        return out

    # freegraph 侧：真实场景
    fg_saver = MemorySaver()
    channels = {
        "d": DeltaChannel("d", list, _reducer, snapshot_frequency=2)
    }
    nodes = {
        name: NodeSpec(subscribes=(), run=lambda s, _n=name: {"d": ["x"]})
        for name in ("a1", "a2", "a3")
    }
    spec = GraphSpec(
        channels=channels,
        nodes=nodes,
        edges={"__start__": ("a1",), "a1": ("a2",), "a2": ("a3",)},
    )
    run_graph(spec, {}, checkpointer=fg_saver, config={"thread_id": "d19"})

    blobs = [
        tup.snapshot.values["d"]
        for tup in fg_saver.list(
            __import__("freegraph.contracts.types", fromlist=["RunConfig"]).RunConfig(
                thread_id="d19"
            )
        )
        if isinstance(tup.snapshot.values.get("d"), _DeltaSnapshot)
    ]
    assert blobs, "freegraph 侧应有 blob 落位（双触发 · freq=2）"
    history = fg_saver.get_delta_channel_history(
        config=__import__(
            "freegraph.contracts.types", fromlist=["RunConfig"]
        ).RunConfig(thread_id="d19"),
        channels=["d"],
    )
    assert "seed" in history["d"], "freegraph 侧 seed 应真实可读"
    assert isinstance(history["d"]["seed"], _DeltaSnapshot)

    # 上游侧：seed 缺席形状对拍（B14F1 D-19 判据复确认）
    from langgraph.checkpoint.base import empty_checkpoint
    from langgraph.checkpoint.memory import InMemorySaver

    up_saver = InMemorySaver()
    up_cfg = up_saver.put(
        {"configurable": {"thread_id": "d19", "checkpoint_ns": ""}},
        empty_checkpoint(),
        {},
        {},
    )
    fg_entry_keys = {"d"}
    up_result = up_saver.get_delta_channel_history(config=up_cfg, channels=["d"])
    assert set(up_result) == fg_entry_keys
    assert "seed" not in up_result["d"]  # 无祖先值 ⇒ 无 seed（两侧同款）
    assert set(up_result["d"]) == {"writes"}  # entry 键集对拍（B14F1 同款）
