# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B31F1 · US1 红测试（T010）—— 跨会话长期记忆端到端（compile(store=) 全链）。

判据：spec US1 四场景 · SC-002 · C-4（Runtime.store 注入）。
⚠️ warning 翻转归 US5（T027/T028）⇒ 本文件对 ``compile(store=...)`` 的既有 warning
**显式忽略**（US1 独立可测性 · 翻转判据由 T027 承载）。
"""

from __future__ import annotations

import warnings
from typing import TypedDict

import pytest

from freegraph.graph import END, START, StateGraph


class State(TypedDict, total=False):
    n: int
    seen: str


def _compile(builder_store):
    """编译最小双节点图（write → read）；忽略既有 store warning（US5 承载翻转）。"""
    builder = StateGraph(State)
    builder.add_node("write", _write_node)
    builder.add_node("read", _read_node)
    builder.add_edge(START, "write")
    builder.add_edge("write", "read")
    builder.add_edge("read", END)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return builder.compile(store=builder_store)


def _write_node(state: State, runtime=None):
    runtime.store.put(("users",), "u1", {"name": "x"})
    return {}


def _read_node(state: State, runtime=None):
    item = runtime.store.get(("users",), "u1")
    return {"seen": item.value["name"] if item else "<missing>"}


class TestUS1EndToEnd:
    """US1 验收场景 1–4。"""

    def test_scenario_1_node_a_put_node_b_get(self) -> None:
        """场景 1：节点 A put → 节点 B get 同值 Item。"""
        from freegraph.persistence import InMemoryStore

        store = InMemoryStore()
        graph = _compile(store)
        out = graph.invoke({})
        assert out["seen"] == "x"
        item = store.get(("users",), "u1")
        assert item is not None
        assert item.value == {"name": "x"}
        assert item.key == "u1"
        assert item.namespace == ("users",)

    def test_scenario_2_second_invocation_still_readable(self) -> None:
        """场景 2：第二次 invocation 仍可读（跨 invocation 持久 · 实例作用域）。"""
        from freegraph.persistence import InMemoryStore

        store = InMemoryStore()
        graph = _compile(store)
        graph.invoke({})
        store2_probe = store.get(("users",), "u1")
        assert store2_probe is not None  # 第一次写入仍在
        out = graph.invoke({})
        assert out["seen"] == "x"

    def test_scenario_3_distinct_instances_isolated(self) -> None:
        """场景 3：两个独立 store 实例互不可见。"""
        from freegraph.persistence import InMemoryStore

        store_a = InMemoryStore()
        store_a.put(("users",), "u1", {"name": "a"})
        store_b = InMemoryStore()
        assert store_b.get(("users",), "u1") is None

    def test_scenario_4_no_store_runtime_store_is_none(self) -> None:
        """场景 4：未传 store ⇒ ``runtime.store is None``（既有代码零破坏）。"""

        def read_only(state: State, runtime=None):
            assert runtime.store is None
            return {"seen": "none"}

        builder = StateGraph(State)
        builder.add_node("r", read_only)
        builder.add_edge(START, "r")
        builder.add_edge("r", END)
        graph = builder.compile()
        out = graph.invoke({})
        assert out["seen"] == "none"

    def test_runtime_store_is_the_same_instance(self) -> None:
        """附加判据：``runtime.store is store``（C-4 · 同一实例）。"""
        from freegraph.persistence import InMemoryStore

        store = InMemoryStore()

        def probe(state: State, runtime=None):
            assert runtime.store is store
            return {}

        builder = StateGraph(State)
        builder.add_node("p", probe)
        builder.add_edge(START, "p")
        builder.add_edge("p", END)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            graph = builder.compile(store=store)
        graph.invoke({})
