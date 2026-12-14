# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B27F1 · US4 checkpointer 继承语义测试（T027 · spec US4 验收场景 1…4）。

**判据权威**：``contracts/subgraph-runtime-contract.md`` I-4 ·
spec US4 · Q4 = A 冻结裁定（根图判词一字不改 · 子图 None/True = 上游逐字）。
"""

from __future__ import annotations

from typing import Any

import pytest
from typing_extensions import TypedDict

from freegraph.graph import END, START, Command, StateGraph, interrupt
from freegraph.persistence import MemorySaver


class S(TypedDict):
    x: int


def _child_node(state: S) -> S:
    return {"x": state["x"] + 1}


def _two_layer(child_checkpointer: Any = None):
    sub = StateGraph(S)
    sub.add_node("cn", _child_node)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile(checkpointer=child_checkpointer))
    par.add_edge(START, "child")
    par.add_edge("child", END)
    return par


# ── US4-1 · None 继承父图 saver ─────────────────────────────────────────


def test_us4_1_none_inherits_parent_saver() -> None:
    """US4-1：子图 ``compile()``（None）作子图运行 ⇒ 子层 checkpoint 落
    **父图 saver**（继承 · 上游 docstring ``graph/state.py:1200`` 语义 ·
    E-c 同形状）。"""
    saver = MemorySaver()
    compiled = _two_layer(None).compile(checkpointer=saver)
    out = compiled.invoke({"x": 1}, {"configurable": {"thread_id": "t-inh"}})
    assert out["x"] == 2
    # 子层维度必须在**父 saver** 内（继承生效）
    keys = {key[1] for key in saver._threads}
    assert any(ns.startswith("child:") for ns in keys), (
        f"子层 checkpoint 应落父 saver: {keys}"
    )


# ── US4-2 · 子图 True = 继承旗标合法 ───────────────────────────────────


def test_us4_2_child_true_flag_legal() -> None:
    """US4-2：子图 ``compile(checkpointer=True)`` 作子图运行 ⇒ 继承旗标
    **合法**（分支② 被父 saver 覆盖 · 不触根图失败路径 · Q4 = A）。"""
    saver = MemorySaver()
    compiled = _two_layer(True).compile(checkpointer=saver)
    out = compiled.invoke({"x": 1}, {"configurable": {"thread_id": "t-true"}})
    assert out["x"] == 2
    keys = {key[1] for key in saver._threads}
    assert any(ns.startswith("child:") for ns in keys)


def test_us4_2b_child_true_standalone_still_root_error() -> None:
    """US4-2 边界：同一 ``True`` 子图**独立** invoke（根语境）⇒ 仍
    ``RuntimeError``（根图判词一字不改 · F-7 分支③ 保持）。"""
    sub = StateGraph(S)
    sub.add_node("cn", _child_node)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    standalone = sub.compile(checkpointer=True)
    with pytest.raises(
        RuntimeError, match=r"checkpointer=True cannot be used for root graphs\."
    ):
        standalone.invoke({"x": 1}, {"configurable": {"thread_id": "t-solo"}})


# ── US4-3 · 根图 True ⇒ RuntimeError（已签判词回归 · D-16）─────────────


def test_us4_3_root_true_runtime_error_verbatim() -> None:
    """US4-3：**根图** ``compile(checkpointer=True)`` 且无 config 覆盖 ⇒
    ``RuntimeError`` 文案逐字（B7F2 E-56 已签判词保持 · 回归断言同批）。"""
    compiled = _two_layer(None).compile(checkpointer=True)
    with pytest.raises(
        RuntimeError,
        match=r"checkpointer=True cannot be used for root graphs\.",
    ):
        compiled.invoke({"x": 1}, {"configurable": {"thread_id": "t-root"}})


# ── US4-1 递归 · 三层图子中有子均落根 saver ────────────────────────────


def test_us4_1b_recursive_inheritance_three_layers() -> None:
    """US4-1 递归：三层图（子中有子 · 均 ``compile()``）⇒ 全部层级
    checkpoint 落**根 saver**（ns 层级 ``'' ⊂ mid ⊂ mid|inner``）。"""
    saver = MemorySaver()
    inner = StateGraph(S)
    inner.add_node("leaf", _child_node)
    inner.add_edge(START, "leaf")
    inner.add_edge("leaf", END)

    mid = StateGraph(S)
    mid.add_node("inner", inner.compile())  # None · 继承
    mid.add_edge(START, "inner")
    mid.add_edge("inner", END)

    par = StateGraph(S)
    par.add_node("mid", mid.compile())  # None · 继承
    par.add_edge(START, "mid")
    par.add_edge("mid", END)
    compiled = par.compile(checkpointer=saver)

    out = compiled.invoke({"x": 0}, {"configurable": {"thread_id": "t-rec"}})
    assert out["x"] == 1  # leaf +1 一次（mid/inner 为 wrapper 层 · 不加值）
    keys = {key[1] for key in saver._threads}
    assert "" in keys
    assert any(ns.startswith("mid:") for ns in keys), keys
    assert any("|inner:" in ns for ns in keys), keys


# ── 继承 + 跨层中断：子层挂起态落父 saver（恢复闭环）──────────────────


def test_us4_1c_inheritance_with_interrupt_resume() -> None:
    """US4-1 + US3：继承语境下的跨层中断 ⇒ 子层挂起态落父 saver ⇒
    resume 闭环（I-4 × I-5 联动）。"""
    saver = MemorySaver()

    def hitl(state: S) -> S:
        v = interrupt("inherit-hitl")
        return {"x": state["x"] + v}

    sub = StateGraph(S)
    sub.add_node("cn", hitl)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())  # None · 继承
    par.add_edge(START, "child")
    par.add_edge("child", END)
    compiled = par.compile(checkpointer=saver)
    cfg = {"configurable": {"thread_id": "t-inh-hitl"}}

    suspended = compiled.invoke({"x": 1}, cfg)
    assert suspended["__interrupt__"][0].value == "inherit-hitl"
    done = compiled.invoke(Command(resume=9), cfg)
    assert done["x"] == 10
