# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B16F1 增量（2026-12-11）· **契约面**测试（T061 · FR-028 / FR-029 · SC-020）。

覆盖（spec「2026-12-11 增量修订总纲」· contracts §9…§14 · data-model §11.1）：

* `StateUpdate` = 上游同款 `NamedTuple`（`values` / `as_node` / `task_id` ·
  **同名同序同缺省** · 上游 `langgraph 1.2.11` · `types.py:631-634`）；
* 契约层公开面 **30 → 31**（G7 清单驱动 · T-1）；门面 **10 不变**
  （`REMOVE_ALL_MESSAGES` 先例：契约层出口 · 门面不转出）；
* `CompiledGraph` 协议第 **8** 方法 `bulk_update_state`（T-2 · 上游 `main.py:1590`）；
* `update_state` 签名零破（`task_id` 关键字参数在位 · B2F1 冻结）。

TDD：本文件先写（红）→ T062 / T063 实现后转绿。
"""

from __future__ import annotations

import inspect
import typing

import pytest

import freegraph.contracts as contracts_pkg
from freegraph.contracts import CompiledGraph, StateUpdate
from freegraph.contracts import types as contracts_types


class TestStateUpdateShape:
    """`StateUpdate` 形状冻结（上游 `types.py:631-634` 逐字同款 · FR-029）。"""

    def test_is_named_tuple_with_exact_fields(self) -> None:
        assert issubclass(StateUpdate, tuple)
        assert StateUpdate._fields == ("values", "as_node", "task_id")

    def test_defaults_match_upstream(self) -> None:
        su = StateUpdate({"x": 1})
        assert su.values == {"x": 1}
        assert su.as_node is None
        assert su.task_id is None

    def test_positional_and_keyword_construction_and_unpack(self) -> None:
        su = StateUpdate({"x": 1}, "a", "t-1")
        assert tuple(su) == ({"x": 1}, "a", "t-1")
        values, as_node, task_id = su
        assert (values, as_node, task_id) == ({"x": 1}, "a", "t-1")
        su2 = StateUpdate(values=None, as_node="__end__", task_id=None)
        assert su2.values is None and su2.as_node == "__end__"

    def test_three_tuple_is_structurally_compatible(self) -> None:
        """3 元序列鸭子兼容（R-Δ4 转换判据的结构基础）。"""
        su = StateUpdate(*({"x": 1}, "a", "t"))
        assert su.task_id == "t"

    def test_values_field_annotation_allows_none(self) -> None:
        hints = typing.get_type_hints(StateUpdate)
        # values: StateDict | None（None 仅与 as_node=END 搭配 · FR-030）
        assert "None" in repr(hints["values"])

    def test_defined_in_contracts_types_module(self) -> None:
        assert StateUpdate is contracts_types.StateUpdate


class TestPublicSurfaceCounts:
    """公开面计数（G7 清单驱动 · T-1 / T-2 · SC-206 同批口径）。

    门面 **10 不变**（`REMOVE_ALL_MESSAGES` 先例：契约层出口 · 门面不转出）由
    `tests/facade/test_facade_gates.py` 的 SC-206 ①（`expected_facade_10` 精确集合）
    守卫——契约层测试**不 import 门面**（层守卫 `scan_internal_imports` 纪律）。
    """

    def test_contracts_all_is_31_with_state_update(self) -> None:
        assert "StateUpdate" in contracts_pkg.__all__
        assert len(contracts_pkg.__all__) == 52  # ⚠️ 2026-12-18 B30F1 增量：50 → 52（+AsyncGraphRunStream / NodeCancelledError） · ⚠️ 2026-12-13 B31F1 增量：38 → 49（+Store 载体 11） · ⚠️ 2026-12-12 B29F1 增量：31 → 38（+节点策略载体 7）


class TestCompiledGraphProtocol:
    """`CompiledGraph` 协议第 8 方法（T-2 · 上游 `main.py:1590`）。"""

    def test_method_set_is_eight(self) -> None:
        public = {
            name
            for name in dir(CompiledGraph)
            if not name.startswith("_")
            and callable(getattr(CompiledGraph, name))
        }
        assert public == {
            "invoke",
            "stream",
            "stream_events",
            "get_graph",
            "get_state",
            "get_state_history",
            "update_state",
            # ── 2026-12-18 B30F1 增量：+ async 七法 ──
            "ainvoke",
            "astream",
            "astream_events",
            "aget_state",
            "aget_state_history",
            "aupdate_state",
            "abulk_update_state",
            "bulk_update_state",
        }

    def test_bulk_update_state_signature(self) -> None:
        params = inspect.signature(CompiledGraph.bulk_update_state).parameters
        assert list(params) == ["self", "config", "supersteps"]
        assert params["supersteps"].default is inspect.Parameter.empty

    def test_update_state_signature_unchanged(self) -> None:
        """签名零破（B2F1 冻结 · 本轮只兑现行为位 · FR-027）。"""
        params = inspect.signature(CompiledGraph.update_state).parameters
        assert list(params) == ["self", "config", "values", "as_node", "task_id"]
        assert params["task_id"].kind is inspect.Parameter.KEYWORD_ONLY
        assert params["task_id"].default is None

    def test_state_update_importable_from_package_root(self) -> None:
        assert contracts_pkg.StateUpdate is StateUpdate
