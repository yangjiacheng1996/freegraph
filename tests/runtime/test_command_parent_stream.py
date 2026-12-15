# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B9F1 增量 · US-C —— stream 父 ns updates 信封（T055 · FR-025 · I-17）。

**判据权威**：spec 增量节 FR-025 · 契约 §11 I-17 · 上游探针 P4
（投递产物出现在**父 ns** updates 信封 · 键 = **载体节点名** · 子层 ns 无该
命令的 updates 事件）。v1.0 圆满定义②数据面：此信封 = 第三方平台（如
LangFuse）消费父子协同的唯一窗口。
"""

from __future__ import annotations

import operator
from typing import Annotated

from typing_extensions import TypedDict

from freegraph.graph import END, START, Command, StateGraph


class S(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _delivery_graph() -> object:
    def cn(state: S) -> Command:
        return Command(graph=Command.PARENT, update={"log": ["st"]})

    sub = StateGraph(S)
    sub.add_node("cn", cn)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    return par.compile()


def test_delivery_appears_in_parent_ns_updates_envelope() -> None:
    """FR-025 / SC-027：``stream(stream_mode="updates", subgraphs=True)`` ⇒
    投递产物出现在**父（根）ns** 的 updates 信封 · 键 = **载体节点名**
    （``child``）；子层 ns 的事件**不含**投递值（P4 对位）。"""
    compiled = _delivery_graph()
    events = list(
        compiled.stream({"x": 0, "log": []}, stream_mode="updates", subgraphs=True)
    )
    root_events = [e for e in events if not e[0]]
    child_events = [e for e in events if e[0]]

    # 父 ns updates 信封：键 = 载体节点名 + 含投递值
    delivered_root = [
        e
        for e in root_events
        if "child" in e[1].get("payload", {})
        and "st" in str(e[1]["payload"].get("child", ""))
    ]
    assert delivered_root, f"父 ns updates 信封应含投递值: {root_events}"

    # 子层 ns：投递值 MUST NOT 出现（该命令在子图内无写入）
    for _ns, envelope in child_events:
        payload = envelope.get("payload", envelope)
        assert "st" not in str(payload), f"子层 ns 不应含投递值: {payload}"