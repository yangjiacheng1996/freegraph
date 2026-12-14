# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B16F1 增量（2026-12-11）· **fresh-thread 初始化**测试（T070 · FR-031 · SC-022）。

覆盖（spec FR-031 / 裁定 11 行③④ · contracts §10 · research R-Δ5 + F2 补钉）：

* 全新 thread（有 saver · 无快照 · 无显式 id）⇒ `update_state` **成功**
  （首条快照 · 随后 `invoke(None, fork)` 可续跑）；
* `as_node` 省略 ⇒ **入口点归属**（`next` = 入口节点集合 · 上游
  `input_channels` 兜底对位）；**单节点兜底优先**（F2 · 单节点图走既有一档）；
* 显式 `as_node` ⇒ 正常校验 / 后继；未知 key ⇒ `InvalidUpdateError`；
* **不变项**：未挂 saver / 显式 id 不存在 / `checkpoint_ns` 非空 ⇒ 仍失败。

TDD：与 T065 同批转绿（路径 2 + fresh 分支已在 `_apply_superstep` 落地）。
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

import pytest

from freegraph.contracts import InvalidUpdateError, RunConfig
from freegraph.graph import END, START, StateGraph
from freegraph.persistence import MemorySaver


class _State(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _a(state: dict) -> dict:
    return {"x": state.get("x", 0) + 1, "log": ["a"]}


def _b(state: dict) -> dict:
    return {"x": state.get("x", 0) + 10, "log": ["b"]}


def _linear() -> StateGraph:
    graph = StateGraph(_State)
    graph.add_node("a", _a)
    graph.add_node("b", _b)
    graph.add_edge(START, "a")
    graph.add_edge("a", "b")
    graph.add_edge("b", END)
    return graph


def _single() -> StateGraph:
    graph = StateGraph(_State)
    graph.add_node("only", _a)
    graph.add_edge(START, "only")
    graph.add_edge("only", END)
    return graph


# ── 主判据：初始化 + 续跑 ──────────────────────────────────────────────


def test_fresh_thread_initializes_and_replays() -> None:
    compiled = _linear().compile(checkpointer=MemorySaver())
    result = compiled.update_state(
        {"thread_id": "fresh"}, {"x": 5, "log": ["init"]}
    )
    assert isinstance(result, RunConfig)
    snapshot = compiled.get_state(result)
    assert snapshot is not None
    # 入口点归属：next = 入口节点集合
    assert snapshot.next == ("a",)
    assert snapshot.values["x"] == 5
    assert snapshot.values["log"] == ["init"]
    # 首条快照：id 为该 thread 首个顺位 · 父链 = 入参（无 id）
    history = list(compiled.get_state_history({"thread_id": "fresh"}))
    assert len(history) == 1
    # 续跑：从入口执行到一致终态（与 invoke(state) 全新会话终态一致）
    out = compiled.invoke(None, result)
    assert out["x"] == 16  # 5 + 1(a) + 10(b)
    assert out["log"] == ["init", "a", "b"]

    # 对照：全新会话 invoke(state) 的终态一致（KR-Δ4）
    other = _linear().compile(checkpointer=MemorySaver())
    out2 = other.invoke({"x": 5, "log": ["init"]}, {"thread_id": "fresh2"})
    assert out2["x"] == out["x"]
    assert out2["log"] == out["log"]


def test_fresh_explicit_as_node_uses_its_successors() -> None:
    compiled = _linear().compile(checkpointer=MemorySaver())
    result = compiled.update_state(
        {"thread_id": "fresh"}, {"x": 1}, as_node="a"
    )
    snapshot = compiled.get_state(result)
    assert snapshot is not None
    assert snapshot.next == ("b",)  # a 的后继
    # 续跑：只执行 b（a 的写入已由 update 归属 ⇒ a 不重跑）
    out = compiled.invoke(None, result)
    assert out["log"] == ["b"]
    assert out["x"] == 11  # 1 + 10(b)


def test_fresh_single_node_uses_single_node_fallback() -> None:
    """F2 补钉：**单节点兜底优先**——单节点图 fresh + 省略 ⇒ 既有一档
    （`next` = 该节点后继 = () ⇒ 续跑为正常终态 no-op · 而非入口点归属的
    `("only",)`）。"""
    compiled = _single().compile(checkpointer=MemorySaver())
    result = compiled.update_state({"thread_id": "fresh"}, {"x": 1})
    snapshot = compiled.get_state(result)
    assert snapshot is not None
    # 入口点归属会给 ("only",)——单节点兜底必须是 ()
    assert snapshot.next == ()
    out = compiled.invoke(None, result)
    # 正常终态 no-op：状态原样（x 仍为初始化值 1 · 节点未重跑）
    assert out["x"] == 1


def test_fresh_then_update_again_still_entry_attribution() -> None:
    """fresh 创建的快照 `versions_seen` 仍空 ⇒ 再次省略 `as_node` 仍走
    入口点归属（上游 `versions_seen` 空 ⇒ 兜底同款 · 非 Ambiguous）。"""
    compiled = _linear().compile(checkpointer=MemorySaver())
    first = compiled.update_state({"thread_id": "fresh"}, {"x": 1})
    second = compiled.update_state(first, {"log": ["again"]})
    snapshot = compiled.get_state(second)
    assert snapshot is not None
    assert snapshot.next == ("a",)


# ── 失败信号 ───────────────────────────────────────────────────────────


def test_fresh_unknown_key_raises() -> None:
    compiled = _linear().compile(checkpointer=MemorySaver())
    with pytest.raises(InvalidUpdateError):
        compiled.update_state({"thread_id": "fresh"}, {"missing": 1})


def test_fresh_unknown_as_node_raises() -> None:
    compiled = _linear().compile(checkpointer=MemorySaver())
    with pytest.raises(InvalidUpdateError, match="missing"):
        compiled.update_state(
            {"thread_id": "fresh"}, {"x": 1}, as_node="missing"
        )


def test_fresh_invariants_unchanged() -> None:
    """不变项：未挂 saver / 显式 id 不存在 ⇒ 仍失败。

    ⚠️ **2026-12-15 B27F1 增量（RED-2 · 拆分而不删）**：原第三分句
    「``checkpoint_ns`` 非空 ⇒ 仍失败」**已删除** —— ns 载体就位（T006/T008 ·
    守卫退役）⇒ 非空 ns 不再失败，而是 **ns 维度真实行为**（读取 / 更新落在
    ``(thread, ns)`` 维度 · B27F1 已支持 · 见差分 D-11 与
    ``tests/persistence/test_b27f1_ns_roundtrip.py``）。前两分句逐字保留。
    """
    no_saver = _linear().compile()
    with pytest.raises(ValueError, match="No checkpointer set"):
        no_saver.update_state({"thread_id": "fresh"}, {"x": 1})

    compiled = _linear().compile(checkpointer=MemorySaver())
    with pytest.raises(ValueError, match="checkpoint_id"):
        compiled.update_state(
            {"thread_id": "fresh", "configurable": {"checkpoint_id": "9" * 32}},
            {"x": 1},
        )
