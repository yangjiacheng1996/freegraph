# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · 取消语义 · NodeCancelledError 转换（I-19 / I-20 / D-07 / D-21）。"""

from __future__ import annotations

import asyncio
from typing import Annotated, TypedDict
import operator

import pytest

from freegraph.contracts import RetryPolicy
from freegraph.contracts.errors import NodeCancelledError
from freegraph.graph import END, START, StateGraph


class S(TypedDict):
    n: Annotated[int, operator.add]


def test_user_raised_cancelled_error_converts_to_node_cancelled_error() -> None:
    async def cancels(x):
        raise asyncio.CancelledError()

    g = StateGraph(S)
    g.add_node("c", cancels)
    g.add_edge(START, "c")
    g.add_edge("c", END)
    with pytest.raises(NodeCancelledError) as exc:
        asyncio.run(g.compile().ainvoke({"n": 0}))
    assert exc.value.node == "c"


def test_node_cancelled_error_participates_in_retry() -> None:
    calls = {"n": 0}

    async def flaky_cancel(x):
        calls["n"] += 1
        if calls["n"] < 2:
            raise asyncio.CancelledError()
        return {"n": 3}

    g = StateGraph(S)
    g.add_node(
        "c",
        flaky_cancel,
        retry_policy=RetryPolicy(max_attempts=2, initial_interval=0.0, jitter=False),
    )
    g.add_edge(START, "c")
    g.add_edge("c", END)
    out = asyncio.run(g.compile().ainvoke({"n": 0}))
    assert out == {"n": 3} and calls["n"] == 2


def test_caller_cancel_cleans_up_without_dangling_tasks() -> None:
    async def main():
        started = asyncio.Event()

        async def slow(x):
            started.set()
            await asyncio.sleep(10)
            return {"n": 1}

        g = StateGraph(S)
        g.add_node("a", slow)
        g.add_edge(START, "a")
        g.add_edge("a", END)
        app = g.compile()
        task = asyncio.ensure_future(app.ainvoke({"n": 0}))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        current = asyncio.current_task()
        pending = [t for t in asyncio.all_tasks() if t is not current and not t.done()]
        assert pending == []

    asyncio.run(main())
