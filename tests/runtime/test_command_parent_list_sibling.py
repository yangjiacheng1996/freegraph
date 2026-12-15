# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B9F1 增量 · US-B —— 命令列表兄弟各自生效（T053 · Q6 = A · X-7）。

**判据权威**：spec 增量节 FR-028 · 契约 §11 I-20 · 裁定 32 + Q6 = A
（2026-12-15 发起者拍板）。上游锚点：P7 探针（兄弟丢弃怪癖 · **不照抄**）·
``graph/state.py:1760-1762`` · ``_write.py:123``。

**Q6 = A 可观察判据**：兄弟写入在**子图层 checkpoint** 可观察（本文件以
``MemorySaver._threads`` 定位子层 ns + ``get_state(checkpoint_ns=...)`` 观测
—— 测试侧 introspection · 不进内核）；「子图被 bubble-up 中断」与「兄弟
写入可观察」**同时成立**；MUST NOT 出现「子图跑完才投递」时序。
"""

from __future__ import annotations

import operator
from typing import Annotated, Any

from typing_extensions import TypedDict

from freegraph.graph import END, START, Command, StateGraph
from freegraph.persistence import MemorySaver


class S(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _child_ns(saver: MemorySaver, thread: str) -> str:
    """从 saver 内部结构定位子层 ns（测试侧 introspection）。"""
    nss = [ns for (t, ns) in saver._threads if t == thread and ns]
    assert nss, "应存在子层 ns"
    return nss[0]


# ── ①②③ [兄弟, PARENT]：兄弟子层可观察 + 子图中断 + PARENT 投递 ──────────


def test_sibling_before_parent_both_observable() -> None:
    """FR-028 / SC-029①②③：``[Command(update=兄弟), Command(graph=PARENT)]``
    ⇒ 兄弟写入在**子图层 checkpoint** 可观察 · 子图被中断（spy 不跑）·
    PARENT 投递兑现（父终态含投递值 · 父图继续）。"""

    def cn(state: S) -> list:
        return [
            Command(update={"log": ["sibling"]}),
            Command(
                graph=Command.PARENT,
                update={"log": ["parent-delivered"], "x": 55},
            ),
        ]

    # 子图含 spy 节点（cn 之后）⇒ 子图若继续跑则 spy 写 spy-ran；
    # 子图被 bubble-up 中断 ⇒ spy 不跑（判据②）。
    sub = StateGraph(S)
    sub.add_node("cn", cn)
    sub.add_edge(START, "cn")
    sub.add_node("spy", lambda s: {"log": ["spy-ran"]})
    sub.add_edge("cn", "spy")
    sub.add_edge("spy", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_node("after", lambda s: {"log": ["after"]})
    par.add_edge(START, "child")
    par.add_edge("child", "after")
    par.add_edge("after", END)
    saver = MemorySaver()
    compiled = par.compile(checkpointer=saver)

    out = compiled.invoke({"x": 0, "log": []}, {"thread_id": "t-sib"})

    # ③ PARENT 投递兑现（父终态）
    assert out["x"] == 55
    assert "parent-delivered" in out["log"]
    assert "after" in out["log"]  # 父图继续（投递 ≠ 中断父图）
    # ① 兄弟写入子图层可观察（Q6 = A 判据）
    child_snap = compiled.get_state(
        {
            "configurable": {
                "thread_id": "t-sib",
                "checkpoint_ns": _child_ns(saver, "t-sib"),
            }
        }
    )
    assert child_snap is not None
    assert "sibling" in child_snap.values["log"]
    # ② 子图被 bubble-up 中断 ⇒ spy 不跑（「跑完才投递」时序 == 0）
    assert "spy-ran" not in child_snap.values["log"]
    assert "spy-ran" not in out["log"]
    # 兄弟写入 MUST NOT 回传父图终态（Q6 = A：子图状态不回传）
    assert "sibling" not in out["log"]


# ── ⑤ [PARENT, 兄弟]：PARENT 在前 / 在后**同款** ─────────────────────────


def test_sibling_after_parent_same_shape() -> None:
    """SC-029⑤：PARENT 在前（``[PARENT, 兄弟]``）与在后（见上一用例）**同款**
    —— 兄弟照常子层可观察 + PARENT 投递（列表全元素归一 · T054）。"""

    def cn(state: S) -> list:
        return [
            Command(
                graph=Command.PARENT,
                update={"log": ["parent-delivered"], "x": 66},
            ),
            Command(update={"log": ["sibling"]}),
        ]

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

    out = compiled.invoke({"x": 0, "log": []}, {"thread_id": "t-sib2"})
    assert out["x"] == 66
    assert "parent-delivered" in out["log"]
    child_snap = compiled.get_state(
        {
            "configurable": {
                "thread_id": "t-sib2",
                "checkpoint_ns": _child_ns(saver, "t-sib2"),
            }
        }
    )
    assert child_snap is not None
    assert "sibling" in child_snap.values["log"]


# ── ⑥ goto 兄弟：照常归一（子图已中断 ⇒ 不触发 · 无特判）─────────────────


def test_goto_sibling_registered_child_interrupted() -> None:
    """FR-028 末注：``goto`` 兄弟照常登记（无特判）· 子图已中断 ⇒ 不触发。"""
    seen: list[str] = []

    def cn(state: S) -> list:
        return [
            Command(goto="cn2"),
            Command(graph=Command.PARENT, update={"log": ["parent-delivered"]}),
        ]

    sub = StateGraph(S)
    sub.add_node("cn", cn)
    sub.add_node(
        "cn2", lambda s: (seen.append("cn2"), {"log": ["cn2-run"]})[1]
    )
    sub.add_edge(START, "cn")
    sub.add_edge("cn2", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    out = par.compile().invoke({"x": 0, "log": []})
    assert seen == []  # 子图已中断 ⇒ cn2 不触发
    assert "parent-delivered" in out["log"]


# ── ⑦ dict 兄弟：照常生效（上游同款混入形态）────────────────────────────


def test_dict_sibling_preserved() -> None:
    """FR-028：dict 元素兄弟照常保留（子图层可观察）。"""

    def cn(state: S) -> list:
        return [
            {"log": ["dict-sib"]},
            Command(graph=Command.PARENT, update={"log": ["parent-delivered"]}),
        ]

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

    out = compiled.invoke({"x": 0, "log": []}, {"thread_id": "t-sib3"})
    assert "parent-delivered" in out["log"]
    child_snap = compiled.get_state(
        {
            "configurable": {
                "thread_id": "t-sib3",
                "checkpoint_ns": _child_ns(saver, "t-sib3"),
            }
        }
    )
    assert child_snap is not None
    assert "dict-sib" in child_snap.values["log"]

def test_double_parent_in_list_first_wins() -> None:
    """确定性边界：列表含**两条** PARENT 命令 ⇒ **首条**被投递（后续忽略 ·
    登记口径）· 兄弟照常（T064 覆盖率补全）。"""

    def cn(state: S) -> list:
        return [
            Command(update={"log": ["sib"]}),
            Command(graph=Command.PARENT, update={"log": ["first-parent"]}),
            Command(graph=Command.PARENT, update={"log": ["second-parent"]}),
        ]

    sub = StateGraph(S)
    sub.add_node("cn", cn)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    out = par.compile().invoke({"x": 0, "log": []})
    assert "first-parent" in out["log"]
    assert "second-parent" not in out["log"]
    assert "sib" not in out["log"]  # 兄弟留在子图（子图已中断）
