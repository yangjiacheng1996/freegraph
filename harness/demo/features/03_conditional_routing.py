#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 03 · 条件路由（Conditional Edges / 路由函数 / 多目标）证明脚本。

证明：路由函数在源节点落回后求值（fresh 读）；``path_map`` 三形态
（``None`` / ``dict`` / ``list``）；返回 ``END`` 终止；返回序列 ⇒ 同轮多目标并行。

用法：``python harness/demo/features/03_conditional_routing.py``
"""

from __future__ import annotations

import operator
import sys
from pathlib import Path
from typing import Annotated, TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import END, START, StateGraph  # noqa: E402


class Ticket(TypedDict):
    text: str
    score: int
    route: str
    handled_by: str


def main() -> int:
    rep = FeatureReport(
        "03-conditional-routing",
        "条件路由（path 函数 / path_map / END / 多目标）",
        "按运行时状态动态决定下一步：路由函数看到源节点本次写入（fresh 读），"
        "支持 path_map 三形态、END 终止与同轮多目标并行分支。",
        script="harness/demo/features/03_conditional_routing.py",
        docs="03_conditional_routing.md",
    )

    # ── 1. 路由函数 fresh 读 + path_map dict ──────────────────────────────
    rep.section("1. 路由函数 fresh 读（看到源节点本次写入）+ path_map=dict")

    def classify(state: Ticket) -> dict:
        score = len(state["text"])
        return {"score": score, "route": "urgent" if score >= 10 else "normal"}

    def route(state: Ticket) -> str:
        # 这里读到的 score 已是 classify 本次写入后的值（fresh 读）
        return "urgent" if state["score"] >= 10 else "normal"

    def urgent(state: Ticket) -> dict:
        return {"handled_by": "oncall"}

    def normal(state: Ticket) -> dict:
        return {"handled_by": "queue"}

    b = StateGraph(Ticket)
    b.add_node("classify", classify)
    b.add_node("urgent", urgent)
    b.add_node("normal", normal)
    b.add_edge(START, "classify")
    b.add_conditional_edges("classify", route, {"urgent": "urgent", "normal": "normal"})
    b.add_edge("urgent", END)
    b.add_edge("normal", END)
    app = b.compile()

    short = app.invoke({"text": "hi", "score": 0, "route": "", "handled_by": ""})
    long_text = app.invoke({"text": "this is a long ticket", "score": 0, "route": "", "handled_by": ""})
    rep.check("短文本 ⇒ normal 分支（handled_by=queue）", short["handled_by"] == "queue", str(short))
    rep.check("长文本 ⇒ urgent 分支（handled_by=oncall）", long_text["handled_by"] == "oncall", str(long_text))
    rep.table(
        ["输入文本", "score（fresh 读）", "route", "handled_by"],
        [
            ["hi", str(short["score"]), short["route"], short["handled_by"]],
            ["this is a long ticket", str(long_text["score"]), long_text["route"], long_text["handled_by"]],
        ],
        "路由结果",
    )

    # ── 2. path_map=list 形态 + 返回 END ──────────────────────────────────
    rep.section("2. path_map=list 形态 + 路由函数返回 END 终止")

    def route_list(state: Ticket) -> str:
        return "urgent" if state["score"] >= 10 else END

    b2 = StateGraph(Ticket)
    b2.add_node("classify", classify)
    b2.add_node("urgent", urgent)
    b2.add_edge(START, "classify")
    b2.add_conditional_edges("classify", route_list, ["urgent", END])
    b2.add_edge("urgent", END)
    app2 = b2.compile()

    out_end = app2.invoke({"text": "short", "score": 0, "route": "", "handled_by": "unchanged"})
    rep.check("路由返回 END ⇒ 图直接结束，不进入任何节点",
              out_end["handled_by"] == "unchanged", str(out_end))
    out_go = app2.invoke({"text": "long enough text", "score": 0, "route": "", "handled_by": ""})
    rep.check("路由返回列表内节点名 ⇒ 进入 urgent", out_go["handled_by"] == "oncall", str(out_go))

    # ── 3. 多目标并行分支（返回序列）──────────────────────────────────────
    rep.section("3. 返回序列 ⇒ 同轮多目标并行")

    class Fan(TypedDict):
        log: Annotated[list[str], operator.add]

    def dispatch(state: Fan) -> list[str]:
        return ["alpha", "beta"]

    def alpha(state: Fan) -> dict:
        return {"log": ["alpha"]}

    def beta(state: Fan) -> dict:
        return {"log": ["beta"]}

    b3 = StateGraph(Fan)
    b3.add_node("dispatch", lambda s: {})
    b3.add_node("alpha", alpha)
    b3.add_node("beta", beta)
    b3.add_edge(START, "dispatch")
    b3.add_conditional_edges("dispatch", dispatch, ["alpha", "beta"])
    b3.add_edge("alpha", END)
    b3.add_edge("beta", END)
    out3 = b3.compile().invoke({"log": []})
    rep.check("两个目标节点在同轮都执行（log 含 alpha 与 beta）",
              sorted(out3["log"]) == ["alpha", "beta"], str(out3))

    # ── 4. 未知路由目标 ⇒ 显式失败 ────────────────────────────────────────
    rep.section("4. 非法路由目标 ⇒ 显式失败（更严）")

    b4 = StateGraph(Fan)
    b4.add_node("dispatch", lambda s: {})
    b4.add_conditional_edges("dispatch", lambda s: "ghost", ["alpha"])
    b4.add_edge(START, "dispatch")
    b4.add_edge("dispatch", END)
    try:
        b4.compile().invoke({"log": []})
        rep.check("路由返回未知目标 ⇒ 显式失败", False, "未抛异常")
    except Exception as exc:  # noqa: BLE001
        rep.check("路由返回未知目标 ⇒ 显式失败", True)
        rep.note(f"异常类型：{type(exc).__name__} · 消息：{exc}")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
