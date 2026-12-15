# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B9F1 增量 · US-C —— 投递 × interrupt/resume 交互（T057 · FR-027 · I-19）。

**判据权威**：spec 增量节 FR-027 · 契约 §11 I-19 · 上游探针 P12
（投递在父图 interrupt **之前**完成并随父层 checkpoint 落盘 · 恢复流程不受
扰动 · 恢复后节点读得到投递值）。

⚠️ **D-2 边界**：``Command.resume`` 槽位语义仍归 **B10F1** —— 本文件只断言
「投递 × resume 交互」· MUST NOT 触碰恢复语义实现。
"""

from __future__ import annotations

import operator
from typing import Annotated, Any

from typing_extensions import TypedDict

from freegraph.graph import END, START, Command, StateGraph, interrupt
from freegraph.persistence import MemorySaver


class S(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def test_delivery_before_interrupt_visible_after_resume() -> None:
    """FR-027 / SC-027：子图投递 x=42 ⇒ 父图 gate 节点 interrupt 挂起 ⇒
    挂起结果已含投递值（P12：投递先于中断）⇒ resume 后 gate 重跑**读得到**
    x=42（恢复流程无扰动）。"""
    seen: list[Any] = []

    def cn(state: S) -> Command:
        return Command(graph=Command.PARENT, update={"x": 42, "log": ["p12"]})

    def gate(state: S) -> dict:
        answer = interrupt("approve?")
        seen.append((answer, state.get("x")))
        return {"log": [f"gate-after:x={state.get('x')}"]}

    sub = StateGraph(S)
    sub.add_node("cn", cn)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_node("gate", gate)
    par.add_edge(START, "child")
    par.add_edge("child", "gate")
    par.add_edge("gate", END)
    saver = MemorySaver()
    compiled = par.compile(checkpointer=saver)
    config = {"thread_id": "t-resume"}

    first = compiled.invoke({"x": 0, "log": []}, config)
    # P12：挂起结果已含投递值（投递先于中断完成）
    assert "__interrupt__" in first
    assert first.get("x") == 42
    assert "p12" in first.get("log", [])

    second = compiled.invoke(Command(resume="yes"), config)
    # 恢复后 gate 重跑读到投递值（恢复流程无扰动）
    assert seen == [("yes", 42)]
    assert "gate-after:x=42" in second["log"]