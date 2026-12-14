# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B27F1 · US3 跨层中断 / resume 红测试（T023 · **先红** · TDD）。

**判据权威**：``contracts/subgraph-runtime-contract.md`` I-5 / I-6 ·
spec US3 验收场景 1…4 · 探针 P-hitl（2026-12-14 · 上游实测形状）。

⚠️ TDD：T024（from_ns id 派生激活）/ T025（resume 穿透）落地前必红。
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

import pytest
from typing_extensions import TypedDict

from freegraph.graph import END, START, Command, StateGraph, interrupt
from freegraph.persistence import MemorySaver


class S(TypedDict):
    x: int


def _two_layer(saver: Any, child_fn: Any):
    """双层图：START → child（子图节点）→ END。"""
    sub = StateGraph(S)
    sub.add_node("cn", child_fn)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    return par.compile(checkpointer=saver)


def _seg(thread: str, task_key: str) -> str:
    """task-id 段载体（_ns.task_ns_segment 同款 · 测试侧独立复算）。"""
    return hashlib.blake2b(f"{thread}|{task_key}".encode(), digest_size=16).hexdigest()


def _child_ns(thread: str) -> str:
    return f"child:{_seg(thread, 'child')}"


def _cn_ns(thread: str) -> str:
    return f"{_child_ns(thread)}|cn:{_seg(thread, 'cn')}"


def _interrupt_child(state: S) -> S:
    v = interrupt("need")
    return {"x": state["x"] + v}


# ── ②+③ · 挂起不抛 + resume 定向回投（从节点起点重跑）──────────────────


def test_cross_layer_suspend_and_resume() -> None:
    """US3-1/2：子图中断 ⇒ 根 invoke **不抛**（挂起态返回）⇒
    ``Command(resume=v)`` 定向回投 ⇒ 从节点起点重跑 ⇒ 完成。"""
    thread = "t-hitl"
    compiled = _two_layer(MemorySaver(), _interrupt_child)
    cfg = {"configurable": {"thread_id": thread}}

    suspended = compiled.invoke({"x": 1}, cfg)  # ② 不抛
    assert "__interrupt__" in suspended
    items = suspended["__interrupt__"]
    assert len(items) == 1
    assert items[0].value == "need"

    done = compiled.invoke(Command(resume=10), cfg)  # ③ 回投
    assert done["x"] == 11
    assert "__interrupt__" not in done or not done["__interrupt__"]


# ── ① id = ns 派生（from_ns 语义 · blake2b-128 · 子任务全链 ns 为输入）──


def test_interrupt_id_is_ns_derived() -> None:
    """I-5.1：``Interrupt.id`` = **任务级全链 ns + 轮起点 checkpoint_id**
    的 blake2b-128（``Interrupt.from_ns`` 语义 · B1F1 载体激活 · 结构 DIFF
    登记保持 · 轮次判别量对位上游 task_id 哈希的 checkpoint_id 成分）。"""
    thread = "t-id"
    saver = MemorySaver()
    compiled = _two_layer(saver, _interrupt_child)
    suspended = compiled.invoke(
        {"x": 1}, {"configurable": {"thread_id": thread}}
    )
    item = suspended["__interrupt__"][0]
    # 子层首 round 的轮起点 checkpoint = 子 store 的**首个**快照（put_initial
    # 惰性初始快照 · id 零填充 ⇒ min == 首条）
    child_store = saver._threads[(thread, _child_ns(thread))]
    first_cid = min(child_store.snapshots)
    expected = hashlib.blake2b(
        f"{_cn_ns(thread)}|{first_cid}".encode("utf-8"), digest_size=16
    ).hexdigest()
    assert item.id == expected, (
        f"id 应为任务全链 ns+cid 派生: got {item.id} want {expected} "
        f"(ns={_cn_ns(thread)!r} cid={first_cid!r})"
    )
    assert re.fullmatch(r"[0-9a-f]{32}", item.id)


def test_root_interrupt_id_still_ns_derived() -> None:
    """根图（非嵌套）中断 id 同口径 = 任务 ns + 轮起点 cid 派生
    （P-EI 形状对位 · 根节点 ns = ``'节点名:段'`` 非空）。"""
    from freegraph.graph import StateGraph as SG

    def node_a(state: S) -> S:
        v = interrupt("root-need")
        return {"x": state["x"] + v}

    thread = "t-root-id"
    saver = MemorySaver()
    g = SG(S)
    g.add_node("a", node_a)
    g.add_edge(START, "a")
    g.add_edge("a", END)
    compiled = g.compile(checkpointer=saver)
    suspended = compiled.invoke(
        {"x": 0}, {"configurable": {"thread_id": thread}}
    )
    item = suspended["__interrupt__"][0]
    root_store = saver._threads[(thread, "")]
    first_cid = min(root_store.snapshots)
    expected = hashlib.blake2b(
        f"a:{_seg(thread, 'a')}|{first_cid}".encode("utf-8"), digest_size=16
    ).hexdigest()
    assert item.id == expected


# ── ④ 三层嵌套：逐层 ns 正确 ───────────────────────────────────────────


def test_three_layer_interrupt_resume() -> None:
    """US3-4：三层嵌套内层中断 ⇒ 冒泡与回投逐层正确（ns 层级完整）。"""
    thread = "t-3layer"
    saver = MemorySaver()

    def leaf_fn(state: S) -> S:
        v = interrupt("deep")
        return {"x": state["x"] + v}

    inner = StateGraph(S)
    inner.add_node("leaf", leaf_fn)
    inner.add_edge(START, "leaf")
    inner.add_edge("leaf", END)

    mid = StateGraph(S)
    mid.add_node("inner", inner.compile())
    mid.add_edge(START, "inner")
    mid.add_edge("inner", END)

    par = StateGraph(S)
    par.add_node("mid", mid.compile())
    par.add_edge(START, "mid")
    par.add_edge("mid", END)
    compiled = par.compile(checkpointer=saver)
    cfg = {"configurable": {"thread_id": thread}}

    suspended = compiled.invoke({"x": 1}, cfg)
    item = suspended["__interrupt__"][0]
    assert item.value == "deep"
    # 内层任务 ns = 三帧全链 · id 派生输入 = ns + 最内层轮起点 cid
    leaf_ns = (
        f"mid:{_seg(thread, 'mid')}|inner:{_seg(thread, 'inner')}"
        f"|leaf:{_seg(thread, 'leaf')}"
    )
    inner_key = next(
        key
        for key in saver._threads
        if key[0] == thread and "|inner:" in key[1]
    )
    inner_cid = min(saver._threads[inner_key].snapshots)
    expected = hashlib.blake2b(
        f"{leaf_ns}|{inner_cid}".encode("utf-8"), digest_size=16
    ).hexdigest()
    assert item.id == expected

    done = compiled.invoke(Command(resume=5), cfg)
    assert done["x"] == 6


# ── ⑤ 无 saver resume 失败信号（B10F1 既有口径 · 不静默降级）───────────


def test_resume_without_saver_fails_per_b10f1() -> None:
    """US3-3 / D-08：根图未挂 checkpointer ⇒ resume 失败信号与 B10F1
    既有口径一致（``InterruptError`` · checkpointer_required · 不静默降级）。"""
    from freegraph.runtime.errors import InterruptError

    compiled = _two_layer(None, _interrupt_child)  # 无 saver
    cfg = {"configurable": {"thread_id": "t-no-saver"}}
    suspended = compiled.invoke({"x": 1}, cfg)
    assert "__interrupt__" in suspended  # 挂起本身可用（无持久化）
    with pytest.raises(InterruptError):
        compiled.invoke(Command(resume=1), cfg)


# ── ⑥ HITL 后 saver ns 分布（根 ''×N + 子 'child:<seg>'×M · P-hitl）────


def test_saver_ns_distribution_after_hitl() -> None:
    """I-9 / P-hitl：HITL 完成后 saver 维度分布 = 根 ``''`` + 子
    ``'child:<seg>'``（子层挂起态可恢复的基础 · 双后端同款）。"""
    thread = "t-dist"
    saver = MemorySaver()
    compiled = _two_layer(saver, _interrupt_child)
    cfg = {"configurable": {"thread_id": thread}}
    compiled.invoke({"x": 1}, cfg)
    compiled.invoke(Command(resume=10), cfg)

    keys = {key for key in saver._threads if key[0] == thread}
    assert (thread, "") in keys, "根维度必须有快照"
    assert (thread, _child_ns(thread)) in keys, "子层维度必须有快照"
    # 子层快照数 ≥ 1（挂起 + 恢复轮）
    child_store = saver._threads[(thread, _child_ns(thread))]
    assert len(child_store.snapshots) >= 1
    root_store = saver._threads[(thread, "")]
    assert len(root_store.snapshots) >= 1
