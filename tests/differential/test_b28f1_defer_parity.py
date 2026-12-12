# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B28F1 · **上游差分**（D-01 / D-09 · 后续阶段按 tasks 追加 D-02…D-12）。

上游 ``langgraph 1.2.11`` 缺席 ⇒ 整文件 skip（不是 fail · B5F2 纪律照旧）。
差分只比较**行为面**：节点执行序列（``log`` 记录）、执行次数、最终状态、
异常与否；两侧一律 ``max_concurrency=1`` 串行化 ⇒ 轮内顺序确定。

⚠️ **载体差异注记**（R-7 · 只登记不改判据）：freegraph 版本门接线**不实例化**
``LastValueAfterFinish`` / ``NamedBarrierValueAfterFinish`` 载体（并存登记与
B7F4 同款）；上游以 branch/join 通道表达 defer 就绪。差分比较面 = 两侧
**可观察行为**（序列 / 次数 / 状态）—— 等价映射见
``specs/b28f1-defer-global-finalizer/contracts/defer-gate-contract.md`` §3。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import operator
from typing import Annotated

import pytest
from typing_extensions import TypedDict

from freegraph.graph import START, Command, Send
from freegraph.graph import StateGraph as FGStateGraph

lg_graph = pytest.importorskip("langgraph.graph")
lg_types = pytest.importorskip("langgraph.types")

LGStateGraph = lg_graph.StateGraph
LGSTART = lg_graph.START
LGEND = lg_graph.END
LGSend = lg_types.Send
LGCommand = lg_types.Command


class _State(TypedDict):
    log: Annotated[list, operator.add]


#: 两侧一律串行 ⇒ 轮内顺序确定（差分可逐项比较）。
_CONFIG = {"max_concurrency": 1}


def _mk(name: str):
    def fn(state: dict) -> dict:
        return {"log": [name]}

    return fn


def _assert_parity(fg_result: dict, up_result: dict, label: str) -> None:
    """行为面对拍：执行序列逐项一致（差异 == 0）。"""
    assert fg_result["log"] == up_result["log"], (
        f"{label}: 序列分叉 fg={fg_result['log']} up={up_result['log']}"
    )


# ── D-01 · fan → a/b 独立边 → defer 节点（全分支选中）────────────────


def test_d01_defer_runs_once_after_quiet() -> None:
    """D-01 · d 全图静默后恰好执行一次；序列 / 次数 / 最终状态与上游逐项一致。"""
    fg = FGStateGraph(_State)
    fg.add_node("fan", _mk("fan"))
    fg.add_node("a", _mk("a"))
    fg.add_node("b", _mk("b"))
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_edge(START, "fan")
    fg.add_conditional_edges("fan", lambda s: ["a", "b"], ["a", "b"])
    fg.add_edge("a", "d")
    fg.add_edge("b", "d")

    up = LGStateGraph(_State)
    up.add_node("fan", _mk("fan"))
    up.add_node("a", _mk("a"))
    up.add_node("b", _mk("b"))
    up.add_node("d", _mk("d"), defer=True)
    up.add_edge(LGSTART, "fan")
    up.add_conditional_edges("fan", lambda s: ["a", "b"], ["a", "b"])
    up.add_edge("a", "d")
    up.add_edge("b", "d")

    r_fg = fg.compile().invoke({"log": []}, _CONFIG)
    r_up = up.compile().invoke({"log": []}, _CONFIG)
    _assert_parity(r_fg, r_up, "D-01")
    assert r_fg["log"].count("d") == 1, r_fg["log"]


# ── D-09 · defer 节点入边通道从未写入（源未被选中）──────────────────


def test_d09_defer_source_never_ran() -> None:
    """D-09 · d 永不执行且不报错；最终状态与上游一致（E1 同款）。"""
    fg = FGStateGraph(_State)
    fg.add_node("x", _mk("x"))
    fg.add_node("b", _mk("b"))
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_conditional_edges(START, lambda s: "x", {"x": "x", "b": "b"})
    fg.add_edge("b", "d")

    up = LGStateGraph(_State)
    up.add_node("x", _mk("x"))
    up.add_node("b", _mk("b"))
    up.add_node("d", _mk("d"), defer=True)
    up.add_conditional_edges(LGSTART, lambda s: "x", {"x": "x", "b": "b"})
    up.add_edge("b", "d")

    r_fg = fg.compile().invoke({"log": []}, _CONFIG)
    r_up = up.compile().invoke({"log": []}, _CONFIG)
    _assert_parity(r_fg, r_up, "D-09")
    assert "d" not in r_fg["log"]
    assert "b" not in r_fg["log"]


# ── D-02 · 部分分支：列表边（屏障）vs defer 两写法对比 ───────────────


def test_d02_list_edge_barrier_partial_never_runs() -> None:
    """D-02 半句 ① · 列表边 + 部分分支 ⇒ 屏障 d 永不执行且不报错。"""
    fg = FGStateGraph(_State)
    fg.add_node("fan", _mk("fan"))
    fg.add_node("a", _mk("a"))
    fg.add_node("b", _mk("b"))
    fg.add_node("d", _mk("d"))
    fg.add_edge(START, "fan")
    fg.add_conditional_edges("fan", lambda s: ["b"], ["a", "b"])
    fg.add_edge(["a", "b"], "d")

    up = LGStateGraph(_State)
    up.add_node("fan", _mk("fan"))
    up.add_node("a", _mk("a"))
    up.add_node("b", _mk("b"))
    up.add_node("d", _mk("d"))
    up.add_edge(LGSTART, "fan")
    up.add_conditional_edges("fan", lambda s: ["b"], ["a", "b"])
    up.add_edge(["a", "b"], "d")

    r_fg = fg.compile().invoke({"log": []}, _CONFIG)
    r_up = up.compile().invoke({"log": []}, _CONFIG)
    _assert_parity(r_fg, r_up, "D-02-屏障")
    assert "d" not in r_fg["log"]


def test_d02_defer_partial_still_runs_once() -> None:
    """D-02 半句 ② · 同拓扑改 defer（独立边）⇒ d 恰好执行一次。"""
    fg = FGStateGraph(_State)
    fg.add_node("fan", _mk("fan"))
    fg.add_node("a", _mk("a"))
    fg.add_node("b", _mk("b"))
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_edge(START, "fan")
    fg.add_conditional_edges("fan", lambda s: ["b"], ["a", "b"])
    fg.add_edge("a", "d")
    fg.add_edge("b", "d")

    up = LGStateGraph(_State)
    up.add_node("fan", _mk("fan"))
    up.add_node("a", _mk("a"))
    up.add_node("b", _mk("b"))
    up.add_node("d", _mk("d"), defer=True)
    up.add_edge(LGSTART, "fan")
    up.add_conditional_edges("fan", lambda s: ["b"], ["a", "b"])
    up.add_edge("a", "d")
    up.add_edge("b", "d")

    r_fg = fg.compile().invoke({"log": []}, _CONFIG)
    r_up = up.compile().invoke({"log": []}, _CONFIG)
    _assert_parity(r_fg, r_up, "D-02-defer")
    assert r_fg["log"].count("d") == 1, r_fg["log"]


# ── D-12 · 列表边 + defer 同施于同一目标 ─────────────────────────────


def test_d12_list_edge_with_defer_full_runs_once() -> None:
    """D-12 · 全源执行 + 列表边 + defer ⇒ 恰好一次（E9 · 屏障语义生效不叠加）。"""
    fg = FGStateGraph(_State)
    fg.add_node("a", _mk("a"))
    fg.add_node("b", _mk("b"))
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_edge(START, "a")
    fg.add_edge(START, "b")
    fg.add_edge(["a", "b"], "d")

    up = LGStateGraph(_State)
    up.add_node("a", _mk("a"))
    up.add_node("b", _mk("b"))
    up.add_node("d", _mk("d"), defer=True)
    up.add_edge(LGSTART, "a")
    up.add_edge(LGSTART, "b")
    up.add_edge(["a", "b"], "d")

    r_fg = fg.compile().invoke({"log": []}, _CONFIG)
    r_up = up.compile().invoke({"log": []}, _CONFIG)
    _assert_parity(r_fg, r_up, "D-12-全源")
    assert r_fg["log"].count("d") == 1, r_fg["log"]


def test_d12_list_edge_with_defer_partial_never_runs() -> None:
    """D-12 对偶 · 某源未执行 ⇒ 屏障组不满足 ⇒ defer 也不放行（永不执行）。"""
    fg = FGStateGraph(_State)
    fg.add_node("fan", _mk("fan"))
    fg.add_node("a", _mk("a"))
    fg.add_node("b", _mk("b"))
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_edge(START, "fan")
    fg.add_conditional_edges("fan", lambda s: ["b"], ["a", "b"])
    fg.add_edge(["a", "b"], "d")

    up = LGStateGraph(_State)
    up.add_node("fan", _mk("fan"))
    up.add_node("a", _mk("a"))
    up.add_node("b", _mk("b"))
    up.add_node("d", _mk("d"), defer=True)
    up.add_edge(LGSTART, "fan")
    up.add_conditional_edges("fan", lambda s: ["b"], ["a", "b"])
    up.add_edge(["a", "b"], "d")

    r_fg = fg.compile().invoke({"log": []}, _CONFIG)
    r_up = up.compile().invoke({"log": []}, _CONFIG)
    _assert_parity(r_fg, r_up, "D-12-部分")
    assert "d" not in r_fg["log"]


# ── D-03 · Send(d) 指向 defer 节点 ───────────────────────────────────


def test_d03_send_to_defer_node() -> None:
    """D-03 · d 被单独触发；次数 / 序列与上游一致（P2：立即触发）。"""
    fg = FGStateGraph(_State)
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_conditional_edges(START, lambda s: [Send("d", {"log": ["payload"]})], ["d"])

    up = LGStateGraph(_State)
    up.add_node("d", _mk("d"), defer=True)
    up.add_conditional_edges(LGSTART, lambda s: [LGSend("d", {"log": ["payload"]})], ["d"])

    r_fg = fg.compile().invoke({"log": []}, _CONFIG)
    r_up = up.compile().invoke({"log": []}, _CONFIG)
    _assert_parity(r_fg, r_up, "D-03")
    assert r_fg["log"].count("d") == 1, r_fg["log"]


# ── D-10 · Send + 普通边同指同一 defer 节点（E4 · 两次）──────────────


def test_d10_send_plus_edge_defer_runs_twice() -> None:
    """D-10 · d 执行两次（各触发源独立计数）；序列 / 最终状态与上游一致。"""
    fg = FGStateGraph(_State)
    fg.add_node("a", _mk("a"))
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_edge(START, "a")
    fg.add_edge("a", "d")
    fg.add_conditional_edges(START, lambda s: [Send("d", {"log": ["send"]})], ["d"])

    up = LGStateGraph(_State)
    up.add_node("a", _mk("a"))
    up.add_node("d", _mk("d"), defer=True)
    up.add_edge(LGSTART, "a")
    up.add_edge("a", "d")
    up.add_conditional_edges(LGSTART, lambda s: [LGSend("d", {"log": ["send"]})], ["d"])

    r_fg = fg.compile().invoke({"log": []}, _CONFIG)
    r_up = up.compile().invoke({"log": []}, _CONFIG)
    _assert_parity(r_fg, r_up, "D-10")
    assert r_fg["log"].count("d") == 2, r_fg["log"]


# ── D-11 · Command(goto=<defer节点>) 被静默门推迟（P3 判别拓扑）──────


def test_d11_goto_defer_node_postponed() -> None:
    """D-11 · goto + 并行长分支 ⇒ d 最后执行（P3）；与上游一致。"""
    def _r_fg(state: dict) -> object:
        return Command(goto="d", update={"log": ["r"]})

    def _r_up(state: dict) -> object:
        return LGCommand(goto="d", update={"log": ["r"]})

    fg = FGStateGraph(_State)
    fg.add_node("r", _r_fg, destinations=("d",))
    fg.add_node("b1", _mk("b1"))
    fg.add_node("b2", _mk("b2"))
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_edge(START, "r")
    fg.add_edge(START, "b1")
    fg.add_edge("b1", "b2")

    up = LGStateGraph(_State)
    up.add_node("r", _r_up, destinations=("d",))
    up.add_node("b1", _mk("b1"))
    up.add_node("b2", _mk("b2"))
    up.add_node("d", _mk("d"), defer=True)
    up.add_edge(LGSTART, "r")
    up.add_edge(LGSTART, "b1")
    up.add_edge("b1", "b2")

    r_fg = fg.compile().invoke({"log": []}, _CONFIG)
    r_up = up.compile().invoke({"log": []}, _CONFIG)
    _assert_parity(r_fg, r_up, "D-11")
    assert r_fg["log"].count("d") == 1, r_fg["log"]
    assert r_fg["log"].index("d") > r_fg["log"].index("b2"), r_fg["log"]


# ── D-04 · 多源汇合 defer 目标（+ 非 defer 对照组）───────────────────


def test_d04_multisource_convergence_defer_target() -> None:
    """D-04 半句 ① · 多条独立边汇入 defer 节点 ⇒ 时机 / 次数与上游一致。

    R-7 等价映射注记：freegraph 版本门**不实例化** ``NamedBarrierValueAfterFinish``
    载体（并存登记与 B7F4 同款 · 迁移候选归后续治理）；join 语义由
    「触发层屏障组（组内全）∧ 全图静默」承接 ≡ 载体语义（契约 §3）。
    """
    fg = FGStateGraph(_State)
    fg.add_node("a", _mk("a"))
    fg.add_node("b", _mk("b"))
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_edge(START, "a")
    fg.add_edge(START, "b")
    fg.add_edge("a", "d")
    fg.add_edge("b", "d")

    up = LGStateGraph(_State)
    up.add_node("a", _mk("a"))
    up.add_node("b", _mk("b"))
    up.add_node("d", _mk("d"), defer=True)
    up.add_edge(LGSTART, "a")
    up.add_edge(LGSTART, "b")
    up.add_edge("a", "d")
    up.add_edge("b", "d")

    r_fg = fg.compile().invoke({"log": []}, _CONFIG)
    r_up = up.compile().invoke({"log": []}, _CONFIG)
    _assert_parity(r_fg, r_up, "D-04-defer")
    assert r_fg["log"].count("d") == 1, r_fg["log"]


def test_d04_non_defer_target_control_group() -> None:
    """D-04 半句 ② · 同拓扑**非 defer** 对照组 ⇒ join / 触发行为不变。"""
    fg = FGStateGraph(_State)
    fg.add_node("a", _mk("a"))
    fg.add_node("b", _mk("b"))
    fg.add_node("d", _mk("d"))
    fg.add_edge(START, "a")
    fg.add_edge(START, "b")
    fg.add_edge("a", "d")
    fg.add_edge("b", "d")

    up = LGStateGraph(_State)
    up.add_node("a", _mk("a"))
    up.add_node("b", _mk("b"))
    up.add_node("d", _mk("d"))
    up.add_edge(LGSTART, "a")
    up.add_edge(LGSTART, "b")
    up.add_edge("a", "d")
    up.add_edge("b", "d")

    r_fg = fg.compile().invoke({"log": []}, _CONFIG)
    r_up = up.compile().invoke({"log": []}, _CONFIG)
    _assert_parity(r_fg, r_up, "D-04-对照")


# ── D-05 · defer × interrupt / resume（MemorySaver 对拍）─────────────


def test_d05_defer_interrupt_resume_parity() -> None:
    """D-05 · defer 行为正确 + resume 后执行 ⇒ 与上游一致。

    ⚠️ **双后端登记**（FR-008 · 显式登记 · MUST NOT 静默择一）：上游侧
    SqliteSaver（``langgraph-checkpoint-sqlite``）**缺席**（.venv 未装）⇒
    对拍仅 MemorySaver 侧；SqliteSaver 侧由 freegraph 单测
    ``test_b28f1_defer_edge.py::test_defer_interrupt_resume_sqlite_saver``
    承载（E6 语义同款）。
    """
    from freegraph.graph import Command as FGCommand
    from freegraph.persistence import MemorySaver as FGMemSaver
    from langgraph.checkpoint.memory import InMemorySaver as LGMemSaver
    from langgraph.types import Command as LGCommand, interrupt as lg_interrupt

    def _fg_x(state: dict) -> dict:
        from freegraph.graph import interrupt as fg_interrupt

        v = fg_interrupt("need-input")
        return {"log": ["x:" + str(v)]}

    def _up_x(state: dict) -> dict:
        v = lg_interrupt("need-input")
        return {"log": ["x:" + str(v)]}

    fg = FGStateGraph(_State)
    fg.add_node("x", _fg_x)
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_edge(START, "x")
    fg.add_edge("x", "d")

    up = LGStateGraph(_State)
    up.add_node("x", _up_x)
    up.add_node("d", _mk("d"), defer=True)
    up.add_edge(LGSTART, "x")
    up.add_edge("x", "d")

    fg_app = fg.compile(checkpointer=FGMemSaver())
    up_app = up.compile(checkpointer=LGMemSaver())
    fg_cfg = {"configurable": {"thread_id": "d05"}}
    up_cfg = {"configurable": {"thread_id": "d05"}}

    fg_first = fg_app.invoke({"log": []}, fg_cfg)
    up_first = up_app.invoke({"log": []}, up_cfg)
    assert "__interrupt__" in fg_first
    assert "__interrupt__" in up_first
    fg_second = fg_app.invoke(FGCommand(resume="go"), fg_cfg)
    up_second = up_app.invoke(LGCommand(resume="go"), up_cfg)
    _assert_parity(fg_second, up_second, "D-05")
    assert fg_second["log"].count("d") == 1, fg_second["log"]


# ── D-06 · defer × time-travel 回放 ──────────────────────────────────


def test_d06_defer_time_travel_parity() -> None:
    """D-06 · 从「源已跑、defer 未跑」checkpoint 续跑 ⇒ 与上游一致（E11）。"""
    from freegraph.contracts.types import RunConfig as FGRc
    from freegraph.persistence import MemorySaver as FGMemSaver
    from langgraph.checkpoint.memory import InMemorySaver as LGMemSaver

    fg = FGStateGraph(_State)
    fg.add_node("a", _mk("a"))
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_edge(START, "a")
    fg.add_edge("a", "d")
    fg_app = fg.compile(checkpointer=FGMemSaver())
    fg_cfg = FGRc(thread_id="d06")
    fg_app.invoke({"log": []}, fg_cfg)
    fg_pending = [
        s for s in fg_app.get_state_history(fg_cfg) if s.next == ("d",)
    ]
    assert fg_pending, "R-6：next 应含 defer 节点"
    fg_replay = fg_app.invoke(None, fg_pending[0].config)

    up = LGStateGraph(_State)
    up.add_node("a", _mk("a"))
    up.add_node("d", _mk("d"), defer=True)
    up.add_edge(LGSTART, "a")
    up.add_edge("a", "d")
    up_app = up.compile(checkpointer=LGMemSaver())
    up_cfg = {"configurable": {"thread_id": "d06"}}
    up_app.invoke({"log": []}, up_cfg)
    up_history = list(up_app.get_state_history(up_cfg))
    up_pending = [s for s in up_history if s.next == ("d",)]
    assert up_pending, "上游同款：next 应含 ('d',)（E11 实测）"
    up_replay = up_app.invoke(None, up_pending[0].config)

    _assert_parity(fg_replay, up_replay, "D-06")
    assert fg_replay["log"] == ["a", "d"]


# ── D-07 · defer × recursion_limit（R-3 冻结口径）────────────────────


def test_d07_recursion_limit_parity() -> None:
    """D-07 · limit=1 两侧同抛 ``GraphRecursionError``；limit=10 同完成。

    ⚠️ **R-3 既有分叉显式登记**：线性图边界值**上游 3 / freegraph 2**
    （无 defer 亦分叉 · 上游入口 tick 计入 superstep vs freegraph B7F1 §6
    「上限计执行轮」冻结口径）⇒ 边界值 limit=2 **不做**对拍（必然分叉 ·
    非 defer 引入）；freegraph 冻结口径由单测
    ``test_b28f1_defer_edge.py::test_recursion_limit_gate_round_counts``
    承载。判词：SAME（可比口径内）· 分叉显式登记（MUST NOT 静默择一）。
    """
    from freegraph.contracts.errors import GraphRecursionError as FGRecErr
    from langgraph.errors import GraphRecursionError as LGRecErr

    def _build(graph_cls, start):
        g = graph_cls(_State)
        g.add_node("a", _mk("a"))
        g.add_node("d", _mk("d"), defer=True)
        g.add_edge(start, "a")
        g.add_edge("a", "d")
        return g.compile()

    fg_app = _build(FGStateGraph, START)
    up_app = _build(LGStateGraph, LGSTART)

    # limit=1 ⇒ 两侧同抛
    with pytest.raises(FGRecErr):
        fg_app.invoke({"log": []}, {"recursion_limit": 1})
    with pytest.raises(LGRecErr):
        up_app.invoke({"log": []}, {"recursion_limit": 1})

    # limit=10 ⇒ 两侧同完成 + 序列一致
    fg_r = fg_app.invoke({"log": []}, {"recursion_limit": 10})
    up_r = up_app.invoke({"log": []}, {"recursion_limit": 10})
    _assert_parity(fg_r, up_r, "D-07")


# ── D-08 · defer × streaming（updates 档）────────────────────────────


def test_d08_streaming_updates_parity() -> None:
    """D-08 · defer 节点在 updates 事件流中的可见性与上游一致（E7）。"""
    fg = FGStateGraph(_State)
    fg.add_node("a", _mk("a"))
    fg.add_node("d", _mk("d"), defer=True)
    fg.add_edge(START, "a")
    fg.add_edge("a", "d")

    up = LGStateGraph(_State)
    up.add_node("a", _mk("a"))
    up.add_node("d", _mk("d"), defer=True)
    up.add_edge(LGSTART, "a")
    up.add_edge("a", "d")

    fg_names = [
        tuple(chunk["payload"].keys())
        for chunk in fg_app_chunks(fg.compile(), {"log": []})
    ]
    up_names = [tuple(event.keys()) for event in up_app_chunks(up.compile())]
    assert fg_names == up_names, f"事件流分叉 fg={fg_names} up={up_names}"
    assert ("d",) in fg_names


def fg_app_chunks(app, input_value):
    """freegraph stream 信封流 ⇒ 仅 updates 档信封。"""
    for chunk in app.stream(input_value, stream_mode="updates"):
        if chunk["stream_mode"] == "updates":
            yield chunk


def up_app_chunks(app):
    """上游 stream updates ⇒ 逐事件 dict。"""
    for event in app.stream({"log": []}, stream_mode="updates"):
        yield event
