# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B16F1 增量（2026-12-11）· `bulk_update_state` **运行期行为**测试（T064 · FR-028 · SC-020）。

覆盖（spec FR-028 / SC-020 · contracts §12 · research R-Δ4 · data-model §11.4）：

* **预校验组**：外层空 / 内层空 ⇒ `ValueError`（点名）；非 `StateUpdate` / 非 3 元
  序列 ⇒ `TypeError`；内层多条缺 `as_node` ⇒ `InvalidUpdateError`；未知 key ⇒
  `InvalidUpdateError` 且**零写入**（IS-Δ3 · 整批静态预校验先于循环）；
* **顺序链组**：N 个 superstep ⇒ N 条新快照、父链接续（第 i 条基准 = 第 i-1 条结果）、
  值按序累积（上游 `main.py:1607-1614` 同款）；
* **委托组**：`update_state(...) ≡ bulk_update_state(config, [[StateUpdate(...)]])`
  可观察行为逐项相等（IS-Δ2 · 上游 `main.py:2526` 同款）；
* **原子性组**：单 superstep 内失败 ⇒ 该 superstep 零变化；**跨 superstep 非原子**
  （已提交保留 · IS-Δ4 · 上游同款）。

TDD：本文件先写（红 · `bulk_update_state` 尚未实现）→ T065 实现后转绿。
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

import pytest

from freegraph.contracts import InvalidUpdateError, RunConfig, StateUpdate
from freegraph.graph import END, START, StateGraph
from freegraph.persistence import MemorySaver


class _State(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _a(state: dict) -> dict:
    return {"x": 1, "log": ["a"]}


def _b(state: dict) -> dict:
    # ⚠️ 只写归约通道：菱形图 b / c **同轮并行**——同写单值通道 x 会命中
    # FR-005 ② 并行写冲突（InvalidChannelUpdateError · 既有冻结行为）
    return {"log": ["b"]}


def _c(state: dict) -> dict:
    return {"log": ["c"]}


def _d(state: dict) -> dict:
    return {"x": state.get("x", 0) + 100, "log": ["d"]}


def _linear() -> StateGraph:
    graph = StateGraph(_State)
    graph.add_node("a", _a)
    graph.add_node("b", _b)
    graph.add_node("c", _c)
    graph.add_edge(START, "a")
    graph.add_edge("a", "b")
    graph.add_edge("b", "c")
    graph.add_edge("c", END)
    return graph


def _diamond() -> StateGraph:
    """a → [b, c] → d（同轮双任务 + 汇合屏障）。"""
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


def _run(graph: StateGraph, thread_id: str = "t"):
    compiled = graph.compile(checkpointer=MemorySaver())
    compiled.invoke({"log": []}, {"thread_id": thread_id})
    return compiled


def _history(compiled, thread_id: str = "t") -> list:
    return list(compiled.get_state_history({"thread_id": thread_id}))


def _id(config) -> str:
    value = config.configurable["checkpoint_id"]
    assert isinstance(value, str)
    return value


# ── 预校验组 ────────────────────────────────────────────────────────────


def test_bulk_empty_outer_raises_value_error() -> None:
    compiled = _run(_linear())
    with pytest.raises(ValueError, match="superstep"):
        compiled.bulk_update_state({"thread_id": "t"}, [])


def test_bulk_empty_inner_raises_value_error() -> None:
    compiled = _run(_linear())
    with pytest.raises(ValueError):
        compiled.bulk_update_state({"thread_id": "t"}, [[]])
    with pytest.raises(ValueError):
        compiled.bulk_update_state(
            {"thread_id": "t"},
            [[StateUpdate({"log": ["s"]}, "a")], []],
        )


def test_bulk_bad_element_raises_type_error() -> None:
    compiled = _run(_linear())
    # 2 元序列 / 4 元序列 / 标量 / 字符串 ⇒ TypeError（R-Δ4 转换判据）
    for bad in ([(1, 2)], [(1, 2, 3, 4)], [42], ["abc"], [{"log": ["s"]}]):
        with pytest.raises(TypeError):
            compiled.bulk_update_state({"thread_id": "t"}, [bad])


def test_bulk_multi_entry_requires_as_node() -> None:
    compiled = _run(_linear())
    with pytest.raises(InvalidUpdateError, match="as_node"):
        compiled.bulk_update_state(
            {"thread_id": "t"},
            [[StateUpdate({"log": ["s1"]}), StateUpdate({"log": ["s2"]})]],
        )


def test_bulk_unknown_key_zero_writes() -> None:
    """IS-Δ3：静态可判定失败（未知 key）⇒ 整批预校验先于循环 ⇒ 零写入。"""
    compiled = _run(_linear())
    before = len(_history(compiled))
    with pytest.raises(InvalidUpdateError):
        compiled.bulk_update_state(
            {"thread_id": "t"},
            [[StateUpdate({"missing": 1}, "a")]],
        )
    assert len(_history(compiled)) == before


def test_bulk_static_failure_in_later_superstep_zero_writes() -> None:
    """IS-Δ3：第 2 个 superstep 的静态错误 ⇒ **整批**零写入（预校验先于循环）。"""
    compiled = _run(_linear())
    before = len(_history(compiled))
    with pytest.raises(InvalidUpdateError):
        compiled.bulk_update_state(
            {"thread_id": "t"},
            [
                [StateUpdate({"log": ["ok"]}, "a")],
                [StateUpdate({"missing": 1}, "b")],
            ],
        )
    assert len(_history(compiled)) == before


# ── 顺序链组 ────────────────────────────────────────────────────────────


def test_bulk_two_supersteps_sequential_chain() -> None:
    compiled = _run(_linear())
    base_history = _history(compiled)
    base_log = list(compiled.get_state({"thread_id": "t"}).values["log"])
    result = compiled.bulk_update_state(
        {"thread_id": "t"},
        [
            [StateUpdate({"log": ["s1"]}, "a")],
            [StateUpdate({"log": ["s2"]}, "b")],
        ],
    )
    assert isinstance(result, RunConfig)
    # N 个 superstep ⇒ N 条新快照
    assert len(_history(compiled)) == len(base_history) + 2
    final = compiled.get_state(result)
    assert final is not None
    # 值按序累积（归约通道）
    assert final.values["log"] == base_log + ["s1", "s2"]
    # 父链接续：最新快照（= result）的 parent = 第 1 个 superstep 的快照；
    # 第 1 个 superstep 的快照的 parent = 基准最新快照
    history = _history(compiled)
    newest = history[0]
    first_superstep = history[1]
    assert _id(newest.config) == _id(result)
    assert _id(newest.parent_config) == _id(first_superstep.config)
    assert _id(first_superstep.parent_config) == _id(base_history[0].config)


def test_bulk_single_superstep_multi_entry_union_next() -> None:
    """内层同轮多条目：顺序作用于同一 state 副本 · next = 应用后触发判定一次。"""
    compiled = _run(_diamond())
    base_log = list(compiled.get_state({"thread_id": "t"}).values["log"])
    result = compiled.bulk_update_state(
        {"thread_id": "t"},
        [
            [
                StateUpdate({"log": ["B"]}, "b"),
                StateUpdate({"log": ["C"]}, "c"),
            ]
        ],
    )
    final = compiled.get_state(result)
    assert final is not None
    # b / c 两源都已提交 ⇒ 汇合节点 d 触发一次
    assert final.next == ("d",)
    assert "B" in final.values["log"] and "C" in final.values["log"]
    # 续跑只执行 d 一次（base 已含一个 d ⇒ 增量恰为 +1）
    out = compiled.invoke(None, result)
    assert out["log"].count("d") == base_log.count("d") + 1


# ── 委托组（IS-Δ2）─────────────────────────────────────────────────────


def test_bulk_delegation_matches_update_state() -> None:
    compiled = _run(_linear(), thread_id="t-single")
    compiled2 = _run(_linear(), thread_id="t-bulk")
    single = compiled.update_state({"thread_id": "t-single"}, {"log": ["z"]}, as_node="a")
    bulked = compiled2.bulk_update_state(
        {"thread_id": "t-bulk"},
        [[StateUpdate({"log": ["z"]}, "a")]],
    )
    s1 = compiled.get_state(single)
    s2 = compiled2.get_state(bulked)
    assert s1 is not None and s2 is not None
    assert s1.values == s2.values
    assert s1.next == s2.next
    # 父链语义一致：都指向各自 thread 的基准快照
    h1 = _history(compiled, "t-single")
    h2 = _history(compiled2, "t-bulk")
    assert len(h1) == len(h2)
    assert _id(h1[0].parent_config) == _id(h1[1].config)
    assert _id(h2[0].parent_config) == _id(h2[1].config)


# ── 原子性组（IS-Δ4 · 跨 superstep 非原子 · 上游同款）────────────────


def test_bulk_cross_superstep_non_atomic() -> None:
    """状态依赖失败（归约不兼容）只影响**本 superstep**；已提交的保留。"""
    compiled = _run(_linear())
    base_history = _history(compiled)
    with pytest.raises(Exception):
        compiled.bulk_update_state(
            {"thread_id": "t"},
            [
                [StateUpdate({"log": ["ok"]}, "a")],
                [StateUpdate({"log": 5}, "b")],  # operator.add(list, int) ⇒ 合并失败
            ],
        )
    history = _history(compiled)
    # superstep 1 已提交（非原子）· superstep 2 零写入
    assert len(history) == len(base_history) + 1
    latest = history[0]
    assert "ok" in latest.values["log"]
