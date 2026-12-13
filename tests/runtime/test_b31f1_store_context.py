# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B31F1 · US2 测试（T015）—— ``get_store()`` 三态 + ``bind_store`` 生命周期。

判据：spec US2 三场景 · SC-003 · C-3（三态契约）· 上游 ``config.py:29/123`` 对位。
"""

from __future__ import annotations

import threading
import warnings
from contextvars import copy_context
from typing import TypedDict

import pytest

from freegraph.graph import END, START, StateGraph
from freegraph.runtime._store_context import (
    _get_store_or_none,
    bind_store,
    get_store,
)


class State(TypedDict, total=False):
    n: int


class TestGetStoreThreeStates:
    """C-3 三态（D-09 双跑终判的同款单测面）。"""

    def test_state_1_in_graph_same_instance(self) -> None:
        """态 1：图内 ``get_store()`` 返回该 store（与 ``runtime.store`` 同一对象）。"""
        from freegraph.persistence import InMemoryStore

        store = InMemoryStore()
        seen: list[object] = []

        def node(state: State, runtime=None):
            seen.append(get_store())
            seen.append(runtime.store)
            return {}

        builder = StateGraph(State)
        builder.add_node("n", node)
        builder.add_edge(START, "n")
        builder.add_edge("n", END)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            graph = builder.compile(store=store)
        graph.invoke({})
        assert seen[0] is store
        assert seen[0] is seen[1]

    def test_state_2_no_store_graph_returns_none(self) -> None:
        """态 2：无 store 图内 ⇒ ``None``（**MUST NOT** 抛错 —— 上游字段 None 同款）。"""

        def node(state: State, runtime=None):
            assert get_store() is None
            return {}

        builder = StateGraph(State)
        builder.add_node("n", node)
        builder.add_edge(START, "n")
        builder.add_edge("n", END)
        graph = builder.compile()
        graph.invoke({})

    def test_state_3_outside_context_raises_runtime_error(self) -> None:
        """态 3：上下文外 ⇒ ``RuntimeError``（文案上游 ``config.py:29`` 同款）。"""
        with pytest.raises(RuntimeError) as excinfo:
            get_store()
        assert "outside of a runnable context" in str(excinfo.value)

    def test_internal_read_outside_returns_none(self) -> None:
        """内部读 ``_get_store_or_none()`` 上下文外 ⇒ ``None``（不抛 · 直调单测零破坏）。"""
        assert _get_store_or_none() is None


class TestBindStoreLifecycle:
    """``bind_store`` token 复原（嵌套 / 异常路径）。"""

    def test_bind_then_restore(self) -> None:
        sentinel = object()
        assert _get_store_or_none() is None
        with bind_store(sentinel):
            assert get_store() is sentinel
        assert _get_store_or_none() is None

    def test_nested_bind_restores_outer(self) -> None:
        outer = object()
        inner = object()
        with bind_store(outer):
            assert get_store() is outer
            with bind_store(inner):
                assert get_store() is inner
            assert get_store() is outer
        assert _get_store_or_none() is None

    def test_exception_path_restores(self) -> None:
        sentinel = object()
        try:
            with bind_store(sentinel):
                raise ValueError("boom")
        except ValueError:
            pass
        assert _get_store_or_none() is None

    def test_bind_none_is_distinct_from_unbound(self) -> None:
        """绑定 ``None``（图无 store）≠ 未绑定（上下文外）—— 三态区分的根基。"""
        with bind_store(None):
            assert get_store() is None  # 绑定 None ⇒ None（不抛）
        with pytest.raises(RuntimeError):
            get_store()  # 未绑定 ⇒ RuntimeError


class TestCrossThreadVisibility:
    """子线程可见性（执行器 ``copy_context`` 同款手工复现）。"""

    def test_copy_context_visible_in_thread(self) -> None:
        sentinel = object()
        results: list[object] = []

        def run_in_thread() -> None:
            results.append(get_store())

        with bind_store(sentinel):
            ctx = copy_context()
            thread = threading.Thread(target=lambda: ctx.run(run_in_thread))
            thread.start()
            thread.join()
        assert results == [sentinel]
