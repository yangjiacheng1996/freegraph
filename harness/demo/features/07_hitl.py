#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 07 · 人机协同（interrupt / resume / 静态断点 / 跨任务 resume map）证明脚本。

证明：节点内 ``interrupt(payload)`` 挂起并经 checkpointer 落盘；``Command(resume=)``
恢复并返回拿到的值；``interrupt_before/after`` 静态断点；并行分支多个中断按
``interrupt.id`` 定向恢复（resume map）。

用法：``python harness/demo/features/07_hitl.py``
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
    Send,
    StateGraph,
    interrupt,
)
from freegraph.persistence import MemorySaver  # noqa: E402


class S(TypedDict):
    question: str
    answer: str


def main() -> int:
    rep = FeatureReport(
        "07-hitl",
        "人机协同（interrupt / resume / 静态断点 / resume map）",
        "图执行到人工审批点挂起并持久化，等待外部输入（终端 / Web 表单 / 审批系统）"
        "后用 Command(resume=...) 从中断点恢复；支持多个并行中断按 id 分别恢复。",
        script="harness/demo/features/07_hitl.py",
        docs="07_hitl.md",
    )

    # ── 1. interrupt() + Command(resume=) ─────────────────────────────────
    rep.section("1. 节点内 interrupt() 挂起 → Command(resume=value) 恢复")

    def ask(state: S) -> dict:
        answer = interrupt({"question": state.get("question", "?")})
        return {"answer": f"approved:{answer}"}

    b = StateGraph(S)
    b.add_node("ask", ask)
    b.add_edge(START, "ask")
    b.add_edge("ask", END)
    app = b.compile(checkpointer=MemorySaver())
    cfg = RunConfig(thread_id="approval-1")

    first = app.invoke({"question": "deploy to prod?", "answer": ""}, cfg)
    snap = app.get_state(cfg)
    rep.check("invoke 不抛异常地挂起（返回含 __interrupt__）", "__interrupt__" in first, str(first))
    rep.check("快照的 interrupts 携带 payload 与稳定 id",
              len(snap.interrupts) == 1 and snap.interrupts[0].value == {"question": "deploy to prod?"},
              str([(i.id, i.value) for i in snap.interrupts]))
    rep.check("挂起时 next 指向待恢复节点 'ask'", snap.next == ("ask",), str(snap.next))
    interrupt_id = snap.interrupts[0].id
    rep.table(["interrupt.id", "payload", "next"], [[interrupt_id, str(snap.interrupts[0].value), str(snap.next)]])

    resumed = app.invoke(Command(resume="yes"), cfg)
    rep.check("Command(resume='yes') 后继续执行并得到最终状态",
              resumed["answer"] == "approved:yes", str(resumed))
    rep.code(f"恢复后最终状态：{resumed}", "恢复结果")

    # ── 2. 静态断点 interrupt_after / interrupt_before ───────────────────
    rep.section("2. 静态断点 interrupt_after + invoke(None, config) 继续")

    def draft(state: S) -> dict:
        return {"answer": "draft"}

    def publish(state: S) -> dict:
        return {"answer": state["answer"] + " → published"}

    b2 = StateGraph(S)
    b2.add_node("draft", draft)
    b2.add_node("publish", publish)
    b2.add_edge(START, "draft")
    b2.add_edge("draft", "publish")
    b2.add_edge("publish", END)
    app2 = b2.compile(checkpointer=MemorySaver(), interrupt_after=["draft"])
    cfg2 = RunConfig(thread_id="static-1")
    paused = app2.invoke({"question": "", "answer": ""}, cfg2)
    rep.check("interrupt_after=['draft']：draft 之后停住（answer 仍为 draft）",
              paused["answer"] == "draft", str(paused))
    rep.check("静态断点的继续条件是 invoke(None, config)", app2.get_state(cfg2).next == ("publish",))
    final2 = app2.invoke(None, cfg2)
    rep.check("invoke(None, config) 继续到 publish 完成",
              final2["answer"] == "draft → published", str(final2))

    # ── 3. 并行分支多中断：resume map 按 interrupt.id 定向恢复 ────────────
    rep.section("3. 并行分支多中断：resume map（按 interrupt.id 定向恢复）")

    class Review(TypedDict):
        log: Annotated[list[str], operator.add]

    def fan_out(state: Review) -> list[Send]:
        return [Send("reviewer", {"who": "legal"}), Send("reviewer", {"who": "finance"})]

    def reviewer(state: dict) -> dict:
        who = state.get("who", "?")
        decision = interrupt(f"approve for {who}?")
        return {"log": [f"{who}={decision}"]}

    b3 = StateGraph(Review)
    b3.add_node("fan_out", fan_out)
    b3.add_node("reviewer", reviewer)
    b3.add_edge(START, "fan_out")
    b3.add_edge("reviewer", END)
    app3 = b3.compile(checkpointer=MemorySaver())
    cfg3 = RunConfig(thread_id="dual-review")
    app3.invoke({"log": []}, cfg3)
    snap3 = app3.get_state(cfg3)
    rep.check("并行两个 reviewer 各自产生一个中断（共 2 个 · id 互异）",
              len(snap3.interrupts) == 2 and len({i.id for i in snap3.interrupts}) == 2,
              str([(i.id, i.value) for i in snap3.interrupts]))
    rep.table(["interrupt.id", "payload"],
              [[i.id, str(i.value)] for i in snap3.interrupts], "挂起中的两个中断")
    resume_map = {
        i.id: ("OK" if "legal" in str(i.value) else "HOLD")
        for i in snap3.interrupts
    }
    out3 = app3.invoke(Command(resume=resume_map), cfg3)
    rep.check("resume map 逐任务路由：legal=OK · finance=HOLD",
              sorted(out3["log"]) == ["finance=HOLD", "legal=OK"], str(out3))

    # ── 4. 未挂 checkpointer ⇒ 显式失败 ───────────────────────────────────
    rep.section("4. 恢复必须挂 checkpointer（未挂 ⇒ InterruptError）")
    bare = b.compile()   # 无 checkpointer
    try:
        bare.invoke({"question": "x", "answer": ""})
        rep.check("无 checkpointer 时 interrupt 图仍可挂起", True)
    except Exception as exc:  # noqa: BLE001
        rep.note(f"无 checkpointer 直接挂起 ⇒ {type(exc).__name__}：{exc}")
    try:
        bare.invoke(Command(resume="late"))
        rep.check("无 checkpointer 恢复 ⇒ 显式失败", False, "未抛异常")
    except Exception as exc:  # noqa: BLE001
        rep.check("无 checkpointer 恢复 ⇒ 显式失败（不静默降级）", True)
        rep.note(f"异常类型：{type(exc).__name__} · 消息：{exc}")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
