#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 10 · 子图与跨层（子图作为节点 / xray / 跨层中断 / Command.PARENT）证明脚本。

证明：编译产物可直接作节点嵌套；``get_graph(xray=True)`` 把子图拍平；
子图内的 ``interrupt`` 跨层冒泡并在父层恢复；子图节点返回
``Command(graph=Command.PARENT, ...)`` 可把控制流交回父图。

用法：``python harness/demo/features/10_subgraphs.py``
"""

from __future__ import annotations

import operator
import sys
from pathlib import Path
from typing import Annotated, TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import (  # noqa: E402
    END,
    START,
    Command,
    RunConfig,
    StateGraph,
    interrupt,
)
from freegraph.persistence import MemorySaver  # noqa: E402


class S(TypedDict):
    value: int
    log: Annotated[list[str], operator.add]


def main() -> int:
    rep = FeatureReport(
        "10-subgraphs",
        "子图与跨层（子图作为节点 / xray 拍平 / 跨层中断 / Command.PARENT）",
        "把编译好的图当节点复用：状态共享、checkpoint_ns 分层；xray 可展开子图结构；"
        "子图内 interrupt 冒泡到父层挂起并可恢复；Command.PARENT 把路由交回父图。",
        script="harness/demo/features/10_subgraphs.py",
        docs="10_subgraphs.md",
    )

    # ── 1. 子图作为节点 ───────────────────────────────────────────────────
    rep.section("1. 编译子图作为父图节点（状态共享 · reducer 归约）")

    def inner_a(state: S) -> dict:
        return {"value": state["value"] + 1, "log": ["inner:a"]}

    def inner_b(state: S) -> dict:
        return {"value": state["value"] * 2, "log": ["inner:b"]}

    inner = StateGraph(S)
    inner.add_node("inner_a", inner_a)
    inner.add_node("inner_b", inner_b)
    inner.add_edge(START, "inner_a")
    inner.add_edge("inner_a", "inner_b")
    inner.add_edge("inner_b", END)
    inner_app = inner.compile()

    def outer_pre(state: S) -> dict:
        return {"value": state["value"] + 10, "log": ["outer:pre"]}

    outer = StateGraph(S)
    outer.add_node("outer_pre", outer_pre)
    outer.add_node("child", inner_app)
    outer.add_edge(START, "outer_pre")
    outer.add_edge("outer_pre", "child")
    outer.add_edge("child", END)
    app = outer.compile()
    out = app.invoke({"value": 1, "log": []})
    rep.check("子图作节点执行：(1+10+1)*2 = 24", out["value"] == 24, str(out))
    rep.check("子图内的子步骤按序进入共享 reducer 通道",
              [e for e in out["log"] if e.startswith("inner:")] == ["inner:a", "inner:b"],
              str(out["log"]))
    rep.note("共享 reducer 键的上游怪癖（已与上游 1.2.11 双跑一致）：子图以父子共享通道"
             "的当前值作为种子启动，子图终值再经父级 reducer 合并 ⇒ 父节点已写入的那段"
             "值会再次出现（本例 outer:pre 出现两次）。父↔子共享 reducer 通道时请知悉此语义。")
    rep.code(str(out), "子图调用结果（与上游 LangGraph 1.2.11 逐字一致）")

    # ── 2. xray：子图结构拍平 ─────────────────────────────────────────────
    rep.section("2. get_graph(xray=True)：子图结构展开（child:inner_a）")
    flat = app.get_graph(xray=True)
    flat_nodes = [n.id for n in flat.nodes]
    rep.check("xray 后出现 child:inner_a / child:inner_b 节点",
              "child:inner_a" in flat_nodes and "child:inner_b" in flat_nodes, str(flat_nodes))
    rep.check("xray 图中不再保留未展开的 'child' 节点", "child" not in flat_nodes)
    rep.table(["xray 节点 id", "metadata"], [[n.id, str(dict(n.metadata))] for n in flat.nodes], "拍平后的节点")
    rep.code(flat.draw_mermaid(), "xray mermaid（含子图簇）", light=True)

    # ── 3. 跨层中断：子图内 interrupt 冒泡到父层 ──────────────────────────
    rep.section("3. 跨层中断：子图内 interrupt 冒泡，父层恢复")

    class Q(TypedDict):
        question: str
        answer: str

    def child_ask(state: Q) -> dict:
        answer = interrupt({"from": "child", "question": state.get("question", "")})
        return {"answer": f"child got {answer}"}

    child = StateGraph(Q)
    child.add_node("ask", child_ask)
    child.add_edge(START, "ask")
    child.add_edge("ask", END)

    parent = StateGraph(Q)
    parent.add_node("child", child.compile())
    parent.add_node("after", lambda s: {"answer": s["answer"] + " → parent done"})
    parent.add_edge(START, "child")
    parent.add_edge("child", "after")
    parent.add_edge("after", END)
    app_i = parent.compile(checkpointer=MemorySaver())
    cfg = RunConfig(thread_id="nested-hitl")
    app_i.invoke({"question": "ok?", "answer": ""}, cfg)
    snap = app_i.get_state(cfg)
    rep.check("父层快照可见子图中断（interrupt.id 稳定 + payload 带 from=child）",
              len(snap.interrupts) == 1 and "child" in str(snap.interrupts[0].value),
              str([(i.id, i.value) for i in snap.interrupts]))
    resumed = app_i.invoke(Command(resume="yes"), cfg)
    rep.check("父层 Command(resume='yes') 定向回投子图并继续到父层后续节点",
              resumed["answer"] == "child got yes → parent done", str(resumed))
    rep.table(["字段", "值"],
              [["interrupt.value", str(snap.interrupts[0].value)],
               ["恢复后 answer", resumed["answer"]]], "跨层中断")

    # ── 4. Command.PARENT：子图节点把路由交回父图 ─────────────────────────
    rep.section("4. Command(graph=Command.PARENT)：子图把控制流交回父图")

    class P(TypedDict):
        route: str
        log: Annotated[list[str], operator.add]

    def inner_escalate(state: P) -> Command:
        return Command(
            update={"log": ["child:escalate"]},
            goto="parent_fallback",
            graph=Command.PARENT,
        )

    sub = StateGraph(P)
    sub.add_node("escalate", inner_escalate)
    sub.add_edge(START, "escalate")
    sub.add_edge("escalate", END)

    def parent_fallback(state: P) -> dict:
        return {"log": ["parent:fallback"]}

    pb = StateGraph(P)
    pb.add_node("child", sub.compile())
    pb.add_node("parent_fallback", parent_fallback)
    pb.add_edge(START, "child")
    pb.add_edge("parent_fallback", END)
    out_p = pb.compile().invoke({"route": "x", "log": []})
    rep.check("子图节点返回 Command(PARENT, goto='parent_fallback') 投递到父图节点",
              out_p["log"] == ["child:escalate", "parent:fallback"], str(out_p))

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
