# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B28F1 · **defer 门控核心**（T004 红测试 · T011 US1 场景 · T013 US2 场景）。

判据来源：``contracts/defer-gate-contract.md`` I-1…I-13 + 上游探针 E1/E3/E8/E9
（research §8 · langgraph 1.2.11 实测）。

**接线方式 = 版本门**（research R-1）：零新增通道 · 门控复用边触发源版本账本 ·
冻结面 F-1…F-9 零改动。

⚠️ **TDD**：标 ``[RED]`` 的用例在实现（T005–T009）前 MUST 为红；
其余为场景守卫（实现前后均绿）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import operator
from typing import Annotated, Any

from typing_extensions import TypedDict

from freegraph.graph import START, StateGraph
from freegraph.runtime import GraphSpec, NodeSpec, SchedulerState, run_super_step, run_super_steps


class State(TypedDict):
    log: Annotated[list, operator.add]


class State3(TypedDict):
    log: Annotated[list, operator.add]
    n: int
    unused: str


def _mk(name: str, calls: list[str] | None = None):
    def fn(state: dict[str, Any]) -> dict[str, Any]:
        if calls is not None:
            calls.append(name)
        return {"log": [name]}

    return fn


# ════════════════════════════════════════════════════════════════════
# T004 · 门控核心（I-1 / I-2 / I-3 / I-11 / R-5）
# ════════════════════════════════════════════════════════════════════


def test_defer_node_runs_only_after_full_quiet() -> None:
    """**[RED]** I-1 · defer 节点等**全图**静默（非仅其直接源）⇒ 在最长分支之后执行。

    拓扑：START→a；a→d(defer)；a→e；e→f。
    上游同构（探针 P3/E3）：d 在 f 之后（全图静默）⇒ 期望 d 最后。
    实现前：d 经普通边在 e 同轮触发 ⇒ ``log.index("d") < log.index("f")`` ⇒ 红。
    """
    calls: list[str] = []
    b = StateGraph(State)
    b.add_node("a", _mk("a", calls))
    b.add_node("d", _mk("d", calls), defer=True)
    b.add_node("e", _mk("e", calls))
    b.add_node("f", _mk("f", calls))
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    b.add_edge("a", "e")
    b.add_edge("e", "f")
    r = b.compile().invoke({"log": []})
    assert r["log"].count("d") == 1
    assert r["log"].index("d") > r["log"].index("f"), r["log"]


def test_defer_exactly_once_after_quiet() -> None:
    """I-2 · 全图静默 ∧ 源已执行 ⇒ 恰好执行一次（二次静默不再放行）。"""
    calls: list[str] = []
    b = StateGraph(State)
    b.add_node("a", _mk("a", calls))
    b.add_node("d", _mk("d", calls), defer=True)
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    r = b.compile().invoke({"log": []})
    assert r["log"].count("d") == 1, r["log"]


def test_defer_never_runs_when_source_never_ran() -> None:
    """I-3 · E1 · 入边源从未执行 ⇒ 永不执行且**不报错**（场景守卫）。

    拓扑：START --cond--> x（选中）；b 不可达；b→d(defer)。
    「零告警」判据由 T018 承载，此处只钉行为（实现前后均绿）。
    """
    calls: list[str] = []
    b = StateGraph(State)
    b.add_node("x", _mk("x", calls))
    b.add_node("b", _mk("b", calls))
    b.add_node("d", _mk("d", calls), defer=True)
    b.add_conditional_edges(START, lambda s: "x", {"x": "x", "b": "b"})
    b.add_edge("b", "d")
    r = b.compile().invoke({"log": []})  # MUST NOT 抛错
    assert "d" not in r["log"]
    assert "b" not in r["log"]
    assert r["log"].count("x") == 1


def test_no_defer_graph_behavior_unchanged() -> None:
    """I-11 · 无 defer 节点的图行为逐字不变（回归守卫 · 实现前后均绿）。"""
    calls: list[str] = []
    b = StateGraph(State)
    b.add_node("a", _mk("a", calls))
    b.add_node("bb", _mk("bb", calls))
    b.add_edge(START, "a")
    b.add_edge("a", "bb")
    r = b.compile().invoke({"log": []})
    assert r["log"] == ["a", "bb"]


def _simple_defer_spec(calls: list[str]) -> GraphSpec:
    """低层规格：__start__→a；a→d(defer)（最小判别拓扑）。"""
    return GraphSpec(
        channels={},
        nodes={
            "__start__": NodeSpec(subscribes=(), run=lambda s: {}),
            "a": NodeSpec(subscribes=(), run=lambda s: (calls.append("a"), {})[1]),
            "d": NodeSpec(
                subscribes=(),
                run=lambda s: (calls.append("d"), {})[1],
                defer=True,
            ),
        },
        edges={"__start__": ("a",), "a": ("d",)},
    )


def test_run_super_step_single_round_does_not_gate() -> None:
    """**[RED]** R-5/F-8 · ``run_super_step`` 单轮入口**不接**门控。

    连跑两轮：第 1 轮 a；第 2 轮实现前 d 经普通边触发（红点）；
    实现后 d 被排除出常规触发且单轮入口不接门控 ⇒ d 恒不执行。
    """
    calls: list[str] = []
    spec = _simple_defer_spec(calls)
    state = SchedulerState()
    run_super_step(spec, state)
    run_super_step(spec, state)
    assert calls == ["a"], calls


def test_gate_round_counts_as_execution_round() -> None:
    """**[RED]** I-7 · 门控轮 = 执行轮 ⇒ 计入 ``SchedulerState.step``。

    拓扑同 I-1（含并行分支）：实现后 step == 4（a / e / f / d-门控）；
    实现前 step == 3（a / {d,e} 同轮 / f）⇒ 红。
    """
    calls: list[str] = []
    spec = GraphSpec(
        channels={},
        nodes={
            "__start__": NodeSpec(subscribes=(), run=lambda s: {}),
            "a": NodeSpec(subscribes=(), run=lambda s: (calls.append("a"), {})[1]),
            "e": NodeSpec(subscribes=(), run=lambda s: (calls.append("e"), {})[1]),
            "f": NodeSpec(subscribes=(), run=lambda s: (calls.append("f"), {})[1]),
            "d": NodeSpec(
                subscribes=(),
                run=lambda s: (calls.append("d"), {})[1],
                defer=True,
            ),
        },
        edges={"__start__": ("a",), "a": ("e", "d"), "e": ("f",)},
    )
    state = SchedulerState()
    run_super_steps(spec, state)
    assert calls.count("d") == 1
    assert state.step == 4, state.step


# ════════════════════════════════════════════════════════════════════
# T011 · US1 场景（部分分支 / 多入边 / 稀疏入参 / 下游触发）
# ════════════════════════════════════════════════════════════════════


def test_partial_branch_defer_still_runs_once() -> None:
    """US1-2 · E3 · fan-out 只选部分分支 ⇒ defer 节点仍恰好一次。"""
    calls: list[str] = []
    b = StateGraph(State)
    b.add_node("fan", _mk("fan", calls))
    b.add_node("a", _mk("a", calls))
    b.add_node("c", _mk("c", calls))
    b.add_node("d", _mk("d", calls), defer=True)
    b.add_edge(START, "fan")
    b.add_conditional_edges("fan", lambda s: ["a"], ["a", "c"])
    b.add_edge("a", "d")
    b.add_edge("c", "d")
    r = b.compile().invoke({"log": []})
    assert r["log"].count("d") == 1, r["log"]
    assert "c" not in r["log"]
    assert r["log"].index("d") > r["log"].index("a"), r["log"]


def test_multiple_independent_edges_defer_runs_once() -> None:
    """E8 · 多条独立入边 ⇒ defer 节点恰好一次（非逐 superstep 多次）。"""
    calls: list[str] = []
    b = StateGraph(State)
    b.add_node("a", _mk("a", calls))
    b.add_node("bb", _mk("bb", calls))
    b.add_node("d", _mk("d", calls), defer=True)
    b.add_edge(START, "a")
    b.add_edge(START, "bb")
    b.add_edge("a", "d")
    b.add_edge("bb", "d")
    r = b.compile().invoke({"log": []})
    assert r["log"].count("d") == 1, r["log"]
    assert r["log"].index("d") > r["log"].index("a")
    assert r["log"].index("d") > r["log"].index("bb")


def test_gate_round_input_is_sparse_read() -> None:
    """I-9 · 门控轮入参 = 稀疏读（``subscribes ∩ 有值`` · 无值 key 缺席）。"""
    seen: dict[str, Any] = {}

    def d_fn(state: dict[str, Any]) -> dict[str, Any]:
        seen.update(state)
        return {"log": ["d"]}

    b = StateGraph(State3)
    b.add_node("a", lambda s: {"log": ["a"], "n": 1})
    b.add_node("d", d_fn, defer=True)
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    b.compile().invoke({"log": []})  # 稀疏输入：n / unused 均不写入
    assert set(seen.keys()) == {"log", "n"}, seen  # unused 无值 ⇒ 缺席


def test_defer_writes_trigger_downstream() -> None:
    """T011 ⑤ · defer 节点写回照常触发下游（d→e ⇒ e 执行且见其写入）。"""
    seen_e: dict[str, Any] = {}
    b = StateGraph(State)
    b.add_node("a", _mk("a"))
    b.add_node("d", _mk("d"), defer=True)
    b.add_node("e", lambda s: (seen_e.update(s), {"log": ["e"]})[1])
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    b.add_edge("d", "e")
    r = b.compile().invoke({"log": []})
    assert "e" in r["log"]
    assert r["log"].index("e") > r["log"].index("d")
    assert "d" in seen_e.get("log", [])


# ════════════════════════════════════════════════════════════════════
# T013 · US2 场景（defer ≠ 列表屏障）
# ════════════════════════════════════════════════════════════════════


def test_list_edge_barrier_partial_never_runs() -> None:
    """US2 · 列表形边：某源没跑 ⇒ 目标永不执行且不报错（既有 B7F4 语义）。"""
    calls: list[str] = []
    b = StateGraph(State)
    b.add_node("a", _mk("a", calls))
    b.add_node("bb", _mk("bb", calls))
    b.add_node("d", _mk("d", calls))
    b.add_edge(START, "fan")
    b.add_node("fan", _mk("fan", calls))
    b.add_conditional_edges("fan", lambda s: ["bb"], ["bb", "a"])
    b.add_edge(["a", "bb"], "d")
    r = b.compile().invoke({"log": []})
    assert "d" not in r["log"], r["log"]  # 不报错 · 永不执行


def test_list_edge_with_defer_partial_never_runs() -> None:
    """US2 · 列表边 + defer 同施：某源没跑 ⇒ 屏障组不满足 ⇒ 仍永不执行。"""
    calls: list[str] = []
    b = StateGraph(State)
    b.add_node("a", _mk("a", calls))
    b.add_node("bb", _mk("bb", calls))
    b.add_node("d", _mk("d", calls), defer=True)
    b.add_edge(START, "fan")
    b.add_node("fan", _mk("fan", calls))
    b.add_conditional_edges("fan", lambda s: ["bb"], ["bb", "a"])
    b.add_edge(["a", "bb"], "d")
    r = b.compile().invoke({"log": []})
    assert "d" not in r["log"], r["log"]


def test_list_edge_with_defer_full_runs_once() -> None:
    """E9 · 列表边 + defer 同施 · 全源执行 ⇒ 恰好一次（屏障语义生效不叠加）。"""
    calls: list[str] = []
    b = StateGraph(State)
    b.add_node("a", _mk("a", calls))
    b.add_node("bb", _mk("bb", calls))
    b.add_node("d", _mk("d", calls), defer=True)
    b.add_edge(START, "a")
    b.add_edge(START, "bb")
    b.add_edge(["a", "bb"], "d")
    r = b.compile().invoke({"log": []})
    assert r["log"].count("d") == 1, r["log"]


def test_defer_vs_list_edge_contrast() -> None:
    """US2 判词 · 同拓扑两写法对比：部分分支 ⇒ 屏障不执行 / defer 执行一次。"""
    # 写法 1：列表边（部分分支 ⇒ 永不执行）
    b1 = StateGraph(State)
    b1.add_node("a", _mk("a"))
    b1.add_node("bb", _mk("bb"))
    b1.add_node("d", _mk("d"))
    b1.add_edge(START, "fan")
    b1.add_node("fan", _mk("fan"))
    b1.add_conditional_edges("fan", lambda s: ["bb"], ["bb", "a"])
    b1.add_edge(["a", "bb"], "d")
    r1 = b1.compile().invoke({"log": []})
    # 写法 2：独立边 + defer（部分分支 ⇒ 仍执行一次）
    b2 = StateGraph(State)
    b2.add_node("a", _mk("a"))
    b2.add_node("bb", _mk("bb"))
    b2.add_node("d", _mk("d"), defer=True)
    b2.add_edge(START, "fan")
    b2.add_node("fan", _mk("fan"))
    b2.add_conditional_edges("fan", lambda s: ["bb"], ["bb", "a"])
    b2.add_edge("bb", "d")
    r2 = b2.compile().invoke({"log": []})
    assert "d" not in r1["log"]
    assert r2["log"].count("d") == 1
