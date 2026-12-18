# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · 超时执行（GAP-1 计时强制）· Send.timeout 优先级 · 组合顺序。"""

from __future__ import annotations

import asyncio
from typing import Annotated, TypedDict
import operator

import pytest

from freegraph.contracts import NodeError, RetryPolicy, TimeoutPolicy
from freegraph.contracts.errors import NodeTimeoutError
from freegraph.graph import END, START, Send, StateGraph


class S(TypedDict):
    n: Annotated[int, operator.add]


async def _slow(x):
    await asyncio.sleep(5)
    return {"n": 1}


def test_run_timeout_raises_node_timeout_error_in_invoke() -> None:
    g = StateGraph(S)
    g.add_node("a", _slow, timeout=TimeoutPolicy(run_timeout=0.02))
    g.add_edge(START, "a")
    g.add_edge("a", END)
    with pytest.raises(NodeTimeoutError) as exc:
        asyncio.run(g.compile().ainvoke({"n": 0}))
    assert exc.value.kind == "run" and exc.value.node == "a"
    assert not isinstance(exc.value, TimeoutError)


def test_timeout_with_retry_and_error_handler_order() -> None:
    calls = {"n": 0, "handler": 0}

    async def always_timeout(x):
        calls["n"] += 1
        await asyncio.sleep(5)
        return {"n": 1}

    def handler(state, error: NodeError):
        calls["handler"] += 1
        assert isinstance(error.error, NodeTimeoutError)
        return {"n": 7}

    g = StateGraph(S)
    g.add_node(
        "a",
        always_timeout,
        timeout=TimeoutPolicy(run_timeout=0.02),
        retry_policy=RetryPolicy(max_attempts=2, initial_interval=0.0, jitter=False),
        error_handler=handler,
    )
    g.add_edge(START, "a")
    g.add_edge("a", END)
    out = asyncio.run(g.compile().ainvoke({"n": 0}))
    assert calls == {"n": 2, "handler": 1}
    assert out == {"n": 7}


def test_sync_node_plus_timeout_compile_rejected_same_message() -> None:
    def sync_node(x):
        return {"n": 1}

    g = StateGraph(S)
    g.add_node("a", sync_node, timeout=TimeoutPolicy(run_timeout=0.05))
    g.add_edge(START, "a")
    g.add_edge("a", END)
    with pytest.raises(ValueError, match="Node timeouts are only supported for async nodes"):
        g.compile()


def test_send_timeout_priority_over_node_policy() -> None:
    async def route(x):
        return Send("t", {"n": 0}, timeout=TimeoutPolicy(run_timeout=0.02))

    g = StateGraph(S)
    g.add_node("t", _slow, timeout=TimeoutPolicy(run_timeout=5.0))
    g.add_conditional_edges(START, route, ["t"])
    g.add_edge("t", END)
    with pytest.raises(NodeTimeoutError) as exc:
        asyncio.run(g.compile().ainvoke({"n": 0}))
    assert exc.value.run_timeout == 0.02


def test_send_timeout_to_sync_target_runtime_safety_net() -> None:
    def sync_t(x):
        return {"n": 1}

    def route(x):
        return Send("t", {"n": 0}, timeout=TimeoutPolicy(run_timeout=0.02))

    g = StateGraph(S)
    g.add_node("t", sync_t)
    g.add_conditional_edges(START, route, ["t"])
    g.add_edge("t", END)
    with pytest.raises(ValueError, match="timeouts are only supported for async nodes"):
        asyncio.run(g.compile().ainvoke({"n": 0}))
