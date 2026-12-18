# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · 边缘语义矩阵（WP-6 · 调用方取消 / 递归上限 / checkpoint 缺失 / 并发）。"""

from __future__ import annotations

import asyncio
from typing import Annotated, TypedDict
import operator

import pytest

from freegraph.contracts.errors import GraphRecursionError
from freegraph.persistence import InMemoryStore, MemorySaver
from freegraph.graph import END, START, StateGraph


class S(TypedDict):
    n: Annotated[int, operator.add]


def test_async_recursion_limit_raises() -> None:
    async def inc(state):
        return {"n": 1}

    g = StateGraph(S)
    g.add_node("a", inc)
    g.add_edge(START, "a")
    g.add_conditional_edges("a", lambda s: "a")
    with pytest.raises(GraphRecursionError):
        asyncio.run(
            g.compile().ainvoke(
                {"n": 0}, {"configurable": {"thread_id": "t"}, "recursion_limit": 3}
            )
        )


def test_aget_state_missing_returns_none() -> None:
    async def inc(state):
        return {"n": 1}

    g = StateGraph(S)
    g.add_node("a", inc)
    g.add_edge(START, "a")
    g.add_edge("a", END)
    app = g.compile(checkpointer=MemorySaver())

    async def main():
        return await app.aget_state({"configurable": {"thread_id": "missing"}})

    assert asyncio.run(main()) is None


def test_async_stream_break_closes_generator_without_dangling_tasks() -> None:
    async def inc(state):
        return {"n": 1}

    g = StateGraph(S)
    g.add_node("a", inc)
    g.add_edge(START, "a")
    g.add_edge("a", END)
    app = g.compile()

    async def main():
        gen = app.astream({"n": 0}, stream_mode="values")
        first = await gen.__anext__()
        assert first["stream_mode"] == "values"
        await gen.aclose()
        current = asyncio.current_task()
        pending = [t for t in asyncio.all_tasks() if t is not current and not t.done()]
        assert pending == []

    asyncio.run(main())


def test_async_stream_tasks_mode_does_not_inline_fanout_descriptor() -> None:
    from freegraph.graph import Send

    async def route(state):
        return [Send("w", {"n": 0}), Send("w", {"n": 1})]

    async def w(state):
        return {"n": 1}

    g = StateGraph(S)
    g.add_node("w", w)
    g.add_conditional_edges(START, route, ["w"])
    g.add_edge("w", END)
    app = g.compile()

    async def main():
        return [e async for e in app.astream({"n": 0}, stream_mode="tasks")]

    events = asyncio.run(main())
    assert events
    assert "fanout" not in str(events[0]["payload"]) or "descriptor" not in str(events[0])
