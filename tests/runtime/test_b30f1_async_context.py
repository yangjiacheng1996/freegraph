# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · contextvars / 注入面 / 可观测上下文（I-36 / I-37 · D-20 单元侧）。"""

from __future__ import annotations

import asyncio
import contextvars
from typing import Annotated, TypedDict
import operator

from freegraph.contracts import Runtime
from freegraph.graph import END, START, StateGraph


class S(TypedDict):
    n: Annotated[int, operator.add]


def test_runtime_injection_in_async_node() -> None:
    seen = {}

    async def node(state, runtime: Runtime):
        seen["ctx"] = runtime.context
        seen["info"] = runtime.execution_info
        seen["hb"] = runtime.heartbeat
        return {"n": 1}

    g = StateGraph(S)
    g.add_node("a", node)
    g.add_edge(START, "a")
    g.add_edge("a", END)
    out = asyncio.run(g.compile().ainvoke({"n": 0}, context={"k": "v"}))
    assert out == {"n": 1}
    assert seen["ctx"] == {"k": "v"}
    info = seen["info"]
    assert info is not None and info.node_attempt == 1
    assert info.node_first_attempt_time is not None
    assert info.checkpoint_ns  # 任务级全链 ns 非空
    assert callable(seen["hb"])


def test_contextvar_propagates_into_async_tasks_and_isolated_between_runs() -> None:
    cv = contextvars.ContextVar("b30f1_test_cv", default="missing")
    seen = []

    async def node(state):
        seen.append(cv.get())
        cv.set("mutated-in-node")
        return {"n": 1}

    g = StateGraph(S)
    g.add_node("a", node)
    g.add_edge(START, "a")
    g.add_edge("a", END)
    app = g.compile()

    async def main():
        cv.set("caller")
        await app.ainvoke({"n": 0})
        assert cv.get() == "caller"  # 任务内修改不泄漏回调用方
        return await app.ainvoke({"n": 0})

    asyncio.run(main())
    assert seen == ["caller", "caller"]


def test_task_level_bindings_do_not_leak_between_siblings() -> None:
    async def a(state):
        await asyncio.sleep(0.01)
        return {"n": 1}

    async def b(state):
        await asyncio.sleep(0.01)
        return {"n": 2}

    g = StateGraph(S)
    g.add_node("a", a)
    g.add_node("b", b)
    g.add_edge(START, "a")
    g.add_edge(START, "b")
    g.add_edge("a", END)
    g.add_edge("b", END)
    out = asyncio.run(g.compile().ainvoke({"n": 0}))
    assert out == {"n": 3}
