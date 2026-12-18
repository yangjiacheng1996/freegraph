#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 11 · defer 全局 finalizer（全图静默后执行一次）证明脚本。

证明：``add_node(..., defer=True)`` 的节点不在每轮普通路由中触发，而是等全图
静默（无其它可执行任务）后执行一次；与普通节点形成对比。

用法：``python harness/demo/features/11_defer.py``
"""

from __future__ import annotations

import operator
import sys
from pathlib import Path
from typing import Annotated, TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import END, START, Send, StateGraph  # noqa: E402


class S(TypedDict):
    events: Annotated[list[str], operator.add]
    items: list[int]
    results: Annotated[list[int], operator.add]


def main() -> int:
    rep = FeatureReport(
        "11-defer",
        "defer 全局 finalizer（全图静默后执行一次）",
        "add_node(..., defer=True) 的节点由全局静默门驱动：所有普通任务结束后才"
        "执行一次（可看到全图最终汇合状态），适合「汇总 / 清理 / 通知」类收尾节点。",
        script="harness/demo/features/11_defer.py",
        docs="11_defer.md",
    )

    # ── 1. 普通节点 vs defer 节点 ─────────────────────────────────────────
    rep.section("1. 普通节点每轮触发 vs defer 节点全图静默后只执行一次")
    order: list[str] = []

    def a(state: S) -> dict:
        order.append("a")
        return {"events": ["a"]}

    def b(state: S) -> dict:
        order.append("b")
        return {"events": ["b"]}

    def finalize(state: S) -> dict:
        order.append("finalize")
        return {"events": [f"finalize(saw={state['events']})"]}

    builder = StateGraph(S)
    builder.add_node("a", a)
    builder.add_node("b", b)
    builder.add_node("finalize", finalize, defer=True)
    builder.add_edge(START, "a")
    builder.add_edge(START, "b")
    builder.add_edge("a", "finalize")
    builder.add_edge("b", "finalize")
    builder.add_edge("finalize", END)
    out = builder.compile().invoke(
        {"events": [], "items": [], "results": []}
    )
    rep.check("a / b 先执行，finalize 最后执行且只执行一次",
              order.count("finalize") == 1 and order[-1] == "finalize"
              and sorted(order[:2]) == ["a", "b"], str(order))
    rep.check("finalize 看到全图最终事件（events 含 a / b / finalize）",
              any(e.startswith("finalize(saw=") and "a" in e and "b" in e for e in out["events"]),
              str(out["events"]))
    rep.table(["执行顺序"], [[f"{i + 1}. {name}"] for i, name in enumerate(order)], "节点执行时间线")

    # ── 2. defer 与 fan-out 协同：等待全部扇出结束 ────────────────────────
    rep.section("2. defer + Send fan-out：等待全部并行分支结束后汇总")

    def fan(state: S) -> list[Send]:
        return [Send("work", {"item": n}) for n in state["items"]]

    def work(state: dict) -> dict:
        return {"results": [state["item"] * 10], "events": [f"work:{state['item']}"]}

    def summarize(state: S) -> dict:
        return {"events": [f"sum={sorted(state['results'])}"]}

    b2 = StateGraph(S)
    b2.add_node("fan", fan)
    b2.add_node("work", work)
    b2.add_node("summarize", summarize, defer=True)
    b2.add_edge(START, "fan")
    b2.add_edge("fan", "summarize")
    b2.add_edge("work", "summarize")
    b2.add_edge("work", END)
    out2 = b2.compile().invoke(
        {"events": [], "items": [1, 2, 3], "results": []}
    )
    rep.check("summarize 在所有 work 扇出结束后执行（看到 3 个结果）",
              "sum=[10, 20, 30]" in out2["events"], str(out2["events"]))
    rep.check("defer 节点只出现一次", sum(1 for e in out2["events"] if e.startswith("sum=")) == 1)
    rep.table(["最终 events"], [[e] for e in out2["events"]], "事件流")
    rep.note("无告警：defer=True 自 B28F1 起语义兑现，add_node 不再 warnings.warn。")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
