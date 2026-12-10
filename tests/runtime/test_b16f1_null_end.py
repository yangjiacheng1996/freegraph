# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B16F1 增量（2026-12-11）· `values=None + as_node=END` **清空任务**测试
（T068 · FR-030 · SC-021）。

覆盖（spec FR-030 / 裁定 11 行② · contracts §11 · research R-Δ6）：

* 清空任务 ⇒ 新快照 `next == ()` · `tasks == ()` · `interrupts == ()` ·
  基准 `values` **原样透传** · 静态标记清空 · **只追加不回滚**；
* `values=None` + `as_node` 省略 / ≠END ⇒ `TypeError`（既有信号保留）；
* 同 superstep 多条含 `None+END` ⇒ `InvalidUpdateError`（上游 `:1673-1676` 同款）；
* `None+END` 携带 `task_id` ⇒ **静默忽略**（不写归属标记 · 上游同款）；
* fresh thread + `None+END` ⇒ 首条空快照（上游 `saved is None` 守卫同款）。

TDD：与 T065 同批转绿（路径 1 已在 `_apply_superstep` 落地）。
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

import pytest

from freegraph.contracts import InvalidUpdateError, StateUpdate
from freegraph.graph import END, START, StateGraph
from freegraph.persistence import MemorySaver


class _State(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _a(state: dict) -> dict:
    return {"x": 1, "log": ["a"]}


def _b(state: dict) -> dict:
    return {"log": ["b"]}


def _c(state: dict) -> dict:
    return {"log": ["c"]}


def _diamond() -> StateGraph:
    graph = StateGraph(_State)
    graph.add_node("a", _a)
    graph.add_node("b", _b)
    graph.add_node("c", _c)
    graph.add_edge(START, "a")
    graph.add_edge("a", "b")
    graph.add_edge("a", "c")
    graph.add_edge("b", END)
    graph.add_edge("c", END)
    return graph


def _paused():
    """跑到 b / c 挂起前（pending 工作非空）。"""
    compiled = _diamond().compile(
        checkpointer=MemorySaver(), interrupt_before=["b", "c"]
    )
    compiled.invoke({"log": []}, {"thread_id": "t"})
    return compiled


# ── 清空任务主判据 ─────────────────────────────────────────────────────


def test_none_end_clears_tasks_and_passthrough_values() -> None:
    compiled = _paused()
    base = compiled.get_state({"thread_id": "t"})
    assert base is not None and set(base.next) == {"b", "c"}
    history_before = list(compiled.get_state_history({"thread_id": "t"}))

    result = compiled.update_state({"thread_id": "t"}, None, as_node=END)
    snapshot = compiled.get_state(result)
    assert snapshot is not None
    # 清空任务
    assert snapshot.next == ()
    assert snapshot.tasks == ()
    assert snapshot.interrupts == ()
    # 基准 values 原样透传（无值写入）
    assert snapshot.values == base.values
    # 静态标记清空（suspension_kind / static_ack 不进 metadata 投影 ⇒ 只查键存在）
    assert snapshot.metadata.get("suspension_kind") is None
    assert snapshot.metadata.get("static_ack") is None
    # 只追加不回滚：原快照逐项不变
    history_after = list(compiled.get_state_history({"thread_id": "t"}))
    assert len(history_after) == len(history_before) + 1
    for before in history_before:
        after = next(
            s for s in history_after if s.config.configurable["checkpoint_id"]
            == before.config.configurable["checkpoint_id"]
        )
        assert after.values == before.values
        assert after.next == before.next


def test_none_end_with_task_id_is_silently_ignored() -> None:
    """`task_id` 在清空路径被忽略（上游同款：不走任务归属 · 不写标记）。"""
    compiled = _paused()
    result = compiled.update_state(
        {"thread_id": "t"}, None, as_node=END, task_id="T-ignored"
    )
    snapshot = compiled.get_state(result)
    assert snapshot is not None
    assert snapshot.next == ()
    assert "_freegraph_task_writes" not in snapshot.metadata


# ── 失败信号 ───────────────────────────────────────────────────────────


def test_none_values_without_end_raises_type_error() -> None:
    compiled = _paused()
    with pytest.raises(TypeError):
        compiled.update_state({"thread_id": "t"}, None)  # as_node 省略
    with pytest.raises(TypeError):
        compiled.update_state({"thread_id": "t"}, None, as_node="b")
    # bulk 路径同款
    with pytest.raises(TypeError):
        compiled.bulk_update_state(
            {"thread_id": "t"}, [[StateUpdate(None, "b")]]
        )


def test_multiple_updates_containing_none_end_raises() -> None:
    compiled = _paused()
    with pytest.raises(InvalidUpdateError, match="multiple"):
        compiled.bulk_update_state(
            {"thread_id": "t"},
            [
                [
                    StateUpdate(None, END),
                    StateUpdate({"log": ["x"]}, "b"),
                ]
            ],
        )
    with pytest.raises(InvalidUpdateError, match="multiple"):
        compiled.bulk_update_state(
            {"thread_id": "t"},
            [
                [
                    StateUpdate({"log": ["x"]}, "b"),
                    StateUpdate(None, END),
                ]
            ],
        )


# ── fresh + None+END ⇒ 首条空快照 ──────────────────────────────────────


def test_fresh_none_end_creates_empty_first_snapshot() -> None:
    compiled = _diamond().compile(checkpointer=MemorySaver())
    result = compiled.update_state({"thread_id": "fresh"}, None, as_node=END)
    snapshot = compiled.get_state(result)
    assert snapshot is not None
    assert snapshot.next == ()
    assert snapshot.tasks == ()
    # 空快照：无实质状态（稀疏 state 可含通道缺省 · 不得有业务写入）
    assert snapshot.values.get("x") is None
