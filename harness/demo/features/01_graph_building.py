#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 01 · 图构建与校验（StateGraph 构建器）证明脚本。

证明：同名同签名的 ``StateGraph`` 构建器——``add_node``（两种形态）/
``add_edge``（单源 + 多源汇合）/ ``add_conditional_edges`` / 一行糖 /
``add_sequence`` / ``validate`` / ``compile``；非法输入显式失败；构建期不执行。

用法：``python harness/demo/features/01_graph_building.py``
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import END, START, StateGraph  # noqa: E402


class State(TypedDict):
    text: str
    step: int


def main() -> int:
    rep = FeatureReport(
        "01-graph-building",
        "图构建与校验（StateGraph）",
        "用 LangGraph 同名的 StateGraph 构建器定义流程：节点、静态边、条件边、"
        "多源汇合边、糖方法、序列；构建期校验 + 显式失败；构建不执行任何节点。",
        script="harness/demo/features/01_graph_building.py",
        docs="01_graph_building.md",
    )

    # ── 1. 基本建图：add_node 两种形态 + 单源边 ─────────────────────────────
    rep.section("1. 基本建图：add_node（两种形态）+ add_edge + compile")
    executed: list[str] = []

    def prepare(state: State) -> dict:
        executed.append("prepare")
        return {"text": (state.get("text") or "") + " hello", "step": state.get("step", 0) + 1}

    def upper(state: State) -> dict:
        executed.append("upper")
        return {"text": state["text"].upper()}

    def finish(state: State) -> dict:
        executed.append("finish")
        return {"step": state["step"] + 100}

    # 单 callable 形态（节点名由函数名派生）
    builder = StateGraph(State)
    builder.add_node("prepare", prepare)
    builder.add_node(upper)               # ← 单 callable 形态：节点名 = "upper"
    builder.add_node("finish", finish)
    builder.add_edge(START, "prepare")
    builder.add_edge("prepare", "upper")
    builder.add_edge("upper", "finish")
    builder.add_edge("finish", END)
    rep.check("add_node 接受 (name, fn) 与单 callable 两种形态", True)

    compiled = builder.compile()
    rep.check("构建期不执行任何节点（compile 后 executed 为空）", executed == [], str(executed))
    result = compiled.invoke({"text": "world", "step": 0})
    rep.check("invoke 后依次执行 prepare → upper → finish", executed == ["prepare", "upper", "finish"])
    rep.check("状态按期望归约", result == {"text": "WORLD HELLO", "step": 101}, str(result))
    rep.code(str(result), "最终状态")

    # ── 2. 多源汇合边（AND / 屏障）──────────────────────────────────────────
    rep.section("2. 多源汇合边 add_edge([a, b], c)")

    class JoinState(TypedDict):
        left: int
        right: int
        joined: str

    join_events: list[str] = []

    def left(state: JoinState) -> dict:
        join_events.append("left")
        return {"left": 1}

    def right(state: JoinState) -> dict:
        join_events.append("right")
        return {"right": 10}

    def join(state: JoinState) -> dict:
        join_events.append("join")
        return {"joined": f"joined@{state['left'] + state['right']}"}

    b2 = StateGraph(JoinState)
    b2.add_node("left", left)
    b2.add_node("right", right)
    b2.add_node("join", join)
    b2.add_edge(START, "left")
    b2.add_edge(START, "right")
    b2.add_edge(["left", "right"], "join")      # 多源汇合（AND）
    b2.add_edge("join", END)
    out = b2.compile().invoke({"left": 0, "right": 0, "joined": ""})
    rep.check("多源汇合：join 在两个上游都完成后才执行（最后一个事件是 join）",
              join_events[-1] == "join" and sorted(join_events[:2]) == ["left", "right"], str(join_events))
    rep.check("汇合节点看到两路写入（joined=joined@11）", out["joined"] == "joined@11", str(out))
    rep.note("同一轮并行写同一个无 reducer 的字段会显式失败（InvalidChannelUpdateError）——"
             "并行写入请用 reducer 或各自字段。")
    rep.table(["事件序"], [[f"{i + 1}. {name}"] for i, name in enumerate(join_events)], "执行顺序")

    # ── 3. 条件边（path_map 三形态）─────────────────────────────────────────
    rep.section("3. 条件边 add_conditional_edges（path_map: None / dict / list）")
    def route_none(state: State) -> str:
        return "prepare" if state["step"] % 2 == 0 else "finish"

    def route_dict(state: State) -> str:
        return "odd" if state["step"] % 2 else "even"

    def route_list(state: State) -> str:
        return "prepare" if state["step"] < 5 else "finish"

    b3 = StateGraph(State)
    b3.add_node("prepare", prepare)
    b3.add_node("finish", finish)
    b3.add_conditional_edges(START, route_none, {"prepare": "prepare", "finish": "finish"})
    b3.add_edge("prepare", END)
    b3.add_edge("finish", END)
    c3 = b3.compile()
    out_dict = c3.invoke({"text": "x", "step": 1})
    rep.check("path_map=dict 选择 finish 分支（step=101）", out_dict["step"] == 101, str(out_dict))

    b4 = StateGraph(State)
    b4.add_node("odd", lambda s: {"step": 1})
    b4.add_node("even", lambda s: {"step": 2})
    b4.add_conditional_edges(START, route_dict, {"odd": "odd", "even": "even"})
    b4.add_edge("odd", END)
    b4.add_edge("even", END)
    rep.check("path_map=dict 奇偶路由（step=1 ⇒ odd）", b4.compile().invoke({"text": "", "step": 1})["step"] == 1)

    b5 = StateGraph(State)
    b5.add_node("prepare", prepare)
    b5.add_node("finish", finish)
    b5.add_conditional_edges(START, route_list, ["prepare", "finish"])
    b5.add_edge("prepare", END)
    b5.add_edge("finish", END)
    out_list = b5.compile().invoke({"text": "y", "step": 3})
    rep.check("path_map=list：返回值必须落在列表内（step=3 ⇒ prepare）",
              out_list["text"].endswith(" hello") and out_list["step"] == 4, str(out_list))

    # ── 4. 一行糖 + add_sequence ───────────────────────────────────────────
    rep.section("4. 一行糖（set_entry_point / set_finish_point）+ add_sequence")
    b6 = StateGraph(State)
    b6.add_node("prepare", prepare)
    b6.set_entry_point("prepare")
    b6.set_finish_point("prepare")
    out_sugar = b6.compile().invoke({"text": "sugar", "step": 0})
    rep.check("set_entry_point + set_finish_point 等价于显式 START/END 边",
              out_sugar["text"] == "sugar hello" and out_sugar["step"] == 1, str(out_sugar))

    def seq_a(state: State) -> dict:
        return {"text": state["text"] + "-a", "step": state["step"] + 1}

    def seq_b(state: State) -> dict:
        return {"text": state["text"] + "-b", "step": state["step"] + 1}

    b7 = StateGraph(State)
    b7.add_node("prep", prepare)
    b7.add_sequence([seq_a, seq_b])   # 自动登记 seq_a / seq_b 并串接 seq_a → seq_b
    b7.add_edge(START, "prep")
    b7.add_edge("prep", "seq_a")
    b7.add_edge("seq_b", END)
    out_seq = b7.compile().invoke({"text": "seq", "step": 0})
    rep.check("add_sequence 自动串接节点（seq_a → seq_b）",
              out_seq["text"] == "seq hello-a-b", str(out_seq))

    # ── 5. 构建期校验：非法输入显式失败 ─────────────────────────────────────
    rep.section("5. 构建期校验与显式失败")
    bad = StateGraph(State)
    bad.add_node("only", prepare)
    bad.add_edge(START, "only")
    bad.add_edge("only", "missing-node")
    try:
        bad.compile()
        rep.check("边指向不存在的节点 ⇒ 显式失败", False, "未抛异常")
    except Exception as exc:  # noqa: BLE001
        rep.check("边指向不存在的节点 ⇒ 显式失败", True)
        rep.note(f"异常类型：{type(exc).__name__} · 消息：{exc}")

    empty = StateGraph(State)
    try:
        empty.compile()
        rep.check("空图 compile ⇒ 显式失败（更严：上游空图可通过 validate）", False, "未抛异常")
    except Exception as exc:  # noqa: BLE001
        rep.check("空图 compile ⇒ 显式失败（更严）", True)
        rep.note(f"异常类型：{type(exc).__name__} · 消息：{exc}")

    try:
        StateGraph(State).add_node("no_action")
        rep.check("add_node(name) 缺 action ⇒ 显式失败", False, "未抛异常")
    except Exception as exc:  # noqa: BLE001
        rep.check("add_node(name) 缺 action ⇒ 显式失败", True)
        rep.note(f"异常类型：{type(exc).__name__} · 消息：{exc}")

    # ── 6. 图结构可导出（mermaid 文本）──────────────────────────────────────
    rep.section("6. 图结构可导出（get_graph().draw_mermaid()）")
    mermaid = builder.compile().get_graph().draw_mermaid()
    rep.check("draw_mermaid() 返回含节点名的 mermaid 文本",
              "prepare" in mermaid and "finish" in mermaid)
    rep.code(mermaid, "mermaid（可粘贴到 mermaid.live 查看）", light=True)

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
