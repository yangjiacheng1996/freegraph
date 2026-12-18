# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · 条件边 async / 同步鸭子 Runnable（B8F1 余量 · D-18 单元侧）。"""

from __future__ import annotations

import asyncio
from typing import Annotated, TypedDict
import operator

import pytest

from freegraph.graph import END, START, Send, StateGraph


class S(TypedDict):
    n: Annotated[int, operator.add]


def _inc(name="x"):
    def fn(state):
        return {"n": 1}
    return fn


def test_sync_duck_runnable_on_sync_path() -> None:
    class Duck:
        def invoke(self, state):
            return "b"

    g = StateGraph(S)
    g.add_node("a", _inc())
    g.add_node("b", _inc())
    g.add_edge(START, "a")
    g.add_conditional_edges("a", Duck())
    g.add_edge("a", END)
    g.add_edge("b", END)
    app = g.compile()
    out = app.invoke({"n": 0})
    assert out == {"n": 2}


def test_async_callable_single_and_config_injection_on_async_path() -> None:
    calls = []

    async def route_single(state):
        calls.append("single")
        return "b"

    g = StateGraph(S)
    g.add_node("a", _inc())
    g.add_node("b", _inc())
    g.add_edge(START, "a")
    g.add_conditional_edges("a", route_single)
    g.add_edge("a", END)
    g.add_edge("b", END)
    out = asyncio.run(g.compile().ainvoke({"n": 0}))
    assert out == {"n": 2} and calls == ["single"]

    from freegraph.contracts import RunConfig

    seen = {}

    async def route_cfg(state, config: RunConfig):
        seen["cfg"] = config
        return "b"

    g2 = StateGraph(S)
    g2.add_node("a", _inc())
    g2.add_node("b", _inc())
    g2.add_edge(START, "a")
    g2.add_conditional_edges("a", route_cfg)
    g2.add_edge("a", END)
    g2.add_edge("b", END)
    cfg = {"configurable": {"thread_id": "t"}}
    out = asyncio.run(g2.compile().ainvoke({"n": 0}, cfg))
    assert out == {"n": 2} and seen["cfg"] == cfg


def test_sync_callable_and_duck_on_async_path() -> None:
    class Duck:
        def invoke(self, state):
            return "b"

    def sync_route(state):
        return "b"

    for path in (sync_route, Duck()):
        g = StateGraph(S)
        g.add_node("a", _inc())
        g.add_node("b", _inc())
        g.add_edge(START, "a")
        g.add_conditional_edges("a", path)
        g.add_edge("a", END)
        g.add_edge("b", END)
        assert asyncio.run(g.compile().ainvoke({"n": 0})) == {"n": 2}


def test_route_result_resolution_matrix_and_failures() -> None:
    async def to_end(state):
        return END

    g = StateGraph(S)
    g.add_node("a", _inc())
    g.add_edge(START, "a")
    g.add_conditional_edges("a", to_end)
    assert asyncio.run(g.compile().ainvoke({"n": 0})) == {"n": 1}

    async def bad(state):
        return "missing"

    g2 = StateGraph(S)
    g2.add_node("a", _inc())
    g2.add_edge(START, "a")
    g2.add_conditional_edges("a", bad)
    with pytest.raises(ValueError):
        asyncio.run(g2.compile().ainvoke({"n": 0}))

    def fan(state):
        return [Send("b", {"n": 2}), Send("b", {"n": 3})]

    g3 = StateGraph(S)
    g3.add_node("a", _inc())
    g3.add_node("b", _inc())
    g3.add_edge(START, "a")
    g3.add_conditional_edges("a", fan)
    g3.add_edge("b", END)
    assert asyncio.run(g3.compile().ainvoke({"n": 0})) == {"n": 3}
