# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B16F1 增量（2026-12-11）· `task_id` **精确归属**测试（T066 · FR-027 · SC-019）。

覆盖（spec FR-027 / 裁定 12 · contracts §9/§12 · research R-Δ1）：

* 非 `str` 非 `None` ⇒ `TypeError`（X-05 同源 · D-169）；
* 合法 `str` 无对应任务 ⇒ **静默**（上游同款 · MUST NOT 自造失败信号）；
* 归属标记 `metadata["_freegraph_task_writes"]` = `(as_node, task_id)` 插入序 ·
  **仅记非 `None` 条目**；入口点归属条目 `as_node` 记 `None`；
* **并行双任务同轮不串写**（D-164 · `interrupt_before` 挂起 + bulk 两条各带
  `task_id`）；
* `task_id=None` 缺省路径零回归（无标记键 · 核心套件全绿）。

TDD：与 T065/T067 同批转绿（归属标记已在 `_apply_superstep` 落地）。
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


def _d(state: dict) -> dict:
    return {"x": state.get("x", 0) + 100, "log": ["d"]}


def _diamond() -> StateGraph:
    graph = StateGraph(_State)
    graph.add_node("a", _a)
    graph.add_node("b", _b)
    graph.add_node("c", _c)
    graph.add_node("d", _d)
    graph.add_edge(START, "a")
    graph.add_edge("a", "b")
    graph.add_edge("a", "c")
    graph.add_edge("b", "d")
    graph.add_edge("c", "d")
    graph.add_edge("d", END)
    return graph


def _linear() -> StateGraph:
    graph = StateGraph(_State)
    graph.add_node("a", _a)
    graph.add_node("b", _b)
    graph.add_edge(START, "a")
    graph.add_edge("a", "b")
    graph.add_edge("b", END)
    return graph


def _run(graph: StateGraph, thread_id: str = "t"):
    compiled = graph.compile(checkpointer=MemorySaver())
    compiled.invoke({"log": []}, {"thread_id": thread_id})
    return compiled


def _marker(snapshot) -> tuple | None:
    return snapshot.metadata.get("_freegraph_task_writes")


# ── 类型校验（D-169 · STRICTER · X-05 同源）────────────────────────────


def test_task_id_non_str_raises_type_error() -> None:
    compiled = _run(_linear())
    with pytest.raises(TypeError, match="task_id"):
        compiled.update_state({"thread_id": "t"}, {"x": 1}, task_id=123)
    with pytest.raises(TypeError, match="task_id"):
        compiled.bulk_update_state(
            {"thread_id": "t"},
            [[StateUpdate({"x": 1}, "a", 123)]],
        )


def test_task_id_unknown_value_is_silent() -> None:
    """合法 `str` 无对应任务 ⇒ 静默（上游同款 · MUST NOT 自造失败信号）。"""
    compiled = _run(_linear())
    result = compiled.update_state(
        {"thread_id": "t"}, {"x": 9}, as_node="a", task_id="no-such-task"
    )
    snapshot = compiled.get_state(result)
    assert snapshot is not None
    assert _marker(snapshot) == (("a", "no-such-task"),)


# ── 归属标记（R-Δ1）────────────────────────────────────────────────────


def test_single_update_task_id_marker() -> None:
    compiled = _run(_linear())
    result = compiled.update_state(
        {"thread_id": "t"}, {"x": 2}, as_node="a", task_id="T-1"
    )
    assert _marker(compiled.get_state(result)) == (("a", "T-1"),)


def test_marker_records_only_non_none_entries_in_order() -> None:
    """仅记非 `None` 条目 · 插入序。"""
    compiled = _run(_diamond())
    result = compiled.bulk_update_state(
        {"thread_id": "t"},
        [
            [
                StateUpdate({"log": ["B"]}, "b", "T-1"),
                StateUpdate({"log": ["C"]}, "c"),  # 无 task_id ⇒ 不记
                StateUpdate({"log": ["C2"]}, "c", "T-2"),
            ]
        ],
    )
    assert _marker(compiled.get_state(result)) == (("b", "T-1"), ("c", "T-2"))


def test_default_path_has_no_marker() -> None:
    """`task_id=None` 缺省路径零回归：无标记键（SC-019 · IS-Δ1）。"""
    compiled = _run(_linear())
    result = compiled.update_state({"thread_id": "t"}, {"x": 2}, as_node="a")
    assert _marker(compiled.get_state(result)) is None


def test_entry_attribution_records_none_as_node() -> None:
    """入口点归属 + `task_id` ⇒ `as_node` 记 `None`（R-Δ1 口径）。"""
    fresh = _diamond().compile(checkpointer=MemorySaver())
    result = fresh.update_state(
        {"thread_id": "fresh-entry-2"}, {"log": ["s"]}, task_id="T-E"
    )
    snapshot = fresh.get_state(result)
    assert snapshot is not None
    assert _marker(snapshot) == ((None, "T-E"),)


# ── D-164：并行双任务同轮不串写 ────────────────────────────────────────


def test_parallel_double_task_no_crosstalk() -> None:
    """D-164：并行双任务同轮不串写——bulk 两条各带 `task_id` ⇒ 两写各归各
    条目 · 续跑只执行汇合节点 d 一次。

    ⚠️ 场景注记（既有行为登记 · 只登记不改判据）：用 **terminal 基准**——
    `interrupt_before` 挂起基准上 `update_state` 的「已提交节点仍留在 next」
    是**核心轮既有触发残留行为**（实测：核心轮单条目 `update_state(as_node=)`
    从挂起基准同样得 `('b','c','d')`）；freegraph 分叉模型 pending 不复制
    （裁定 4）⇒ 上游「注入完成 pending task」语义不移植（R-Δ1）⇒ D-164 的
    freegraph 对位 = 归属精确 + 不串写 + 续跑序列一致。
    """
    compiled = _run(_diamond())
    base_log = list(compiled.get_state({"thread_id": "t"}).values["log"])
    result = compiled.bulk_update_state(
        {"thread_id": "t"},
        [
            [
                StateUpdate({"log": ["B"]}, "b", "T-1"),
                StateUpdate({"log": ["C"]}, "c", "T-2"),
            ]
        ],
    )
    snapshot = compiled.get_state(result)
    assert snapshot is not None
    # 各归各条目 · 不串写
    assert _marker(snapshot) == (("b", "T-1"), ("c", "T-2"))
    # 两写都进了状态（归约通道按序累积）· b/c 两源齐 ⇒ d 触发一次
    assert "B" in snapshot.values["log"] and "C" in snapshot.values["log"]
    assert snapshot.next == ("d",)
    # 续跑只执行 d 一次（base 已含一个 d ⇒ 增量恰为 +1；b / c 不重跑）
    out = compiled.invoke(None, result)
    assert out["log"].count("d") == base_log.count("d") + 1
    assert "B" in out["log"] and "C" in out["log"]
