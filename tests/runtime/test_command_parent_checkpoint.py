# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B9F1 增量 · US-C —— checkpoint 父层归属（T056 · FR-026 · I-18）。

**判据权威**：spec 增量节 FR-026 · 契约 §11 I-18 · 上游探针 P5
（投递值写**父层 ns** 快照 · 子层 ns 快照保持子图自身状态 · 不含投递值）。
ns 维度 = B27F1 已交付的 ``(thread_id, ns)`` 键（复用零重造 · W1 红线）。
"""

from __future__ import annotations

import operator
from typing import Annotated

from typing_extensions import TypedDict

from freegraph.graph import END, START, Command, StateGraph
from freegraph.persistence import MemorySaver


class S(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def test_delivery_value_in_parent_ns_checkpoint_not_child() -> None:
    """FR-026 / SC-027：挂 checkpointer ⇒ 投递值写**父层 ns**（根快照可见）·
    子层 ns 快照**不含**投递值（保持子图自身状态）。"""

    def cn(state: S) -> Command:
        return Command(graph=Command.PARENT, update={"x": 7, "log": ["cp"]})

    sub = StateGraph(S)
    sub.add_node("cn", cn)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    saver = MemorySaver()
    compiled = par.compile(checkpointer=saver)

    out = compiled.invoke({"x": 0, "log": []}, {"thread_id": "t-cp"})
    assert out["x"] == 7
    assert "cp" in out["log"]

    # 父层（根 ns ""）快照含投递值
    root_snap = compiled.get_state({"thread_id": "t-cp"})
    assert root_snap is not None
    assert root_snap.values["x"] == 7
    assert "cp" in root_snap.values["log"]

    # 子层 ns 快照不含投递值（保持子图自身状态）
    child_nss = [ns for (t, ns) in saver._threads if t == "t-cp" and ns]
    assert child_nss, "应存在子层 ns"
    child_snap = compiled.get_state(
        {
            "configurable": {
                "thread_id": "t-cp",
                "checkpoint_ns": child_nss[0],
            }
        }
    )
    assert child_snap is not None
    assert child_snap.values.get("x") != 7
    assert "cp" not in child_snap.values.get("log", [])