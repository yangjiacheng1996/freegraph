# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · async 并发执行器测试（I-26 / I-27 / I-28 · D-02 / D-03 单元侧）。"""

from __future__ import annotations

import asyncio
from typing import Annotated, TypedDict
import operator

import pytest

from freegraph.graph import END, START, StateGraph


class S(TypedDict):
    n: Annotated[int, operator.add]


async def _run_concurrent_graph(max_concurrency=None):
    active = 0
    peak = 0
    lock = asyncio.Lock()

    async def node(x):
        nonlocal active, peak
        async with lock:
            active += 1
            peak = max(peak, active)
        await asyncio.sleep(0.05)
        async with lock:
            active -= 1
        return {"n": 1}

    g = StateGraph(S)
    for i in range(4):
        g.add_node(f"n{i}", node)
        g.add_edge(START, f"n{i}")
        g.add_edge(f"n{i}", END)
    app = g.compile()
    cfg = {"max_concurrency": max_concurrency} if max_concurrency else None
    await app.ainvoke({"n": 0}, cfg)
    return peak


def test_async_nodes_run_concurrently_on_loop() -> None:
    peak = asyncio.run(_run_concurrent_graph(None))
    assert peak == 4


def test_max_concurrency_caps_peak() -> None:
    peak = asyncio.run(_run_concurrent_graph(2))
    assert peak <= 2
    assert peak >= 1


def test_first_failure_cancels_queued_siblings_and_is_deterministic() -> None:
    started: list[str] = []

    async def boom(x):
        await asyncio.sleep(0.02)
        raise ValueError("boom")

    async def ok(x):
        started.append("ok")
        await asyncio.sleep(0.05)
        return {"n": 1}

    g = StateGraph(S)
    g.add_node("a_boom", boom)
    g.add_node("b_ok", ok)
    g.add_edge(START, "a_boom")
    g.add_edge(START, "b_ok")
    g.add_edge("a_boom", END)
    g.add_edge("b_ok", END)
    with pytest.raises(ValueError, match="boom"):
        asyncio.run(g.compile().ainvoke({"n": 0}, {"max_concurrency": 1}))
    # 先启动的失败任务取消排队中的未启动兄弟（取决于节点名序：a_boom 先）
    assert started == []


def test_deterministic_exception_by_node_name_order_with_notes() -> None:
    async def a_fail(x):
        await asyncio.sleep(0.05)
        raise ValueError("from a")

    async def b_fail(x):
        await asyncio.sleep(0.01)
        raise ValueError("from b")

    g = StateGraph(S)
    g.add_node("a_fail", a_fail)
    g.add_node("b_fail", b_fail)
    g.add_edge(START, "a_fail")
    g.add_edge(START, "b_fail")
    g.add_edge("a_fail", END)
    g.add_edge("b_fail", END)
    with pytest.raises(ValueError) as exc_info:
        asyncio.run(g.compile().ainvoke({"n": 0}))
    assert str(exc_info.value) == "from a"
    notes = getattr(exc_info.value, "__notes__", [])
    assert any("b_fail" in n and "from b" in n for n in notes)


def test_no_dangling_tasks_after_async_run() -> None:
    async def main():
        async def a(x):
            await asyncio.sleep(0.01)
            return {"n": 1}

        g = StateGraph(S)
        g.add_node("a", a)
        g.add_edge(START, "a")
        g.add_edge("a", END)
        await g.compile().ainvoke({"n": 0})
        current = asyncio.current_task()
        pending = [t for t in asyncio.all_tasks() if t is not current and not t.done()]
        assert pending == []

    asyncio.run(main())
