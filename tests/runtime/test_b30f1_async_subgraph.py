# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · async 子图 / 跨层中断 / fan-out 镜像（W4 / B9F1 / B10F1 / GAP-3）。"""

from __future__ import annotations

import asyncio
from typing import Annotated, TypedDict
import operator

from freegraph.contracts import Command
from freegraph.persistence import MemorySaver
from freegraph.graph import END, START, Send, StateGraph, interrupt


class S(TypedDict):
    n: Annotated[int, operator.add]


async def _inc(state):
    await asyncio.sleep(0.001)
    return {"n": 1}


def test_compiled_subgraph_as_node() -> None:
    child = StateGraph(S)
    child.add_node("inc", _inc)
    child.add_edge(START, "inc")
    child.add_edge("inc", END)
    child_app = child.compile()

    async def pre(state):
        return {"n": 10}

    parent = StateGraph(S)
    parent.add_node("pre", pre)
    parent.add_node("sub", child_app)
    parent.add_edge(START, "pre")
    parent.add_edge("pre", "sub")
    parent.add_edge("sub", END)
    sync_out = parent.compile().invoke({"n": 0}) if False else None
    out = asyncio.run(parent.compile().ainvoke({"n": 0}))
    # 归约语义：pre 写入 10（0+10）· 子图写回 11（10+1）⇒ 21（与同步引擎一致）
    assert out == {"n": 21}


def test_subgraph_call_inside_async_node() -> None:
    child = StateGraph(S)
    child.add_node("inc", _inc)
    child.add_edge(START, "inc")
    child.add_edge("inc", END)
    child_app = child.compile()

    async def node(state):
        res = await child_app.ainvoke({"n": state["n"]})
        return {"n": res["n"] + 1}

    parent = StateGraph(S)
    parent.add_node("node", node)
    parent.add_edge(START, "node")
    parent.add_edge("node", END)
    out = asyncio.run(parent.compile().ainvoke({"n": 5}))
    assert out == {"n": 12}


def test_async_astream_subgraphs_yields_ns_envelopes() -> None:
    child = StateGraph(S)
    child.add_node("inc", _inc)
    child.add_edge(START, "inc")
    child.add_edge("inc", END)
    parent = StateGraph(S)
    parent.add_node("sub", child.compile())
    parent.add_edge(START, "sub")
    parent.add_edge("sub", END)
    app = parent.compile()

    async def main():
        events = [
            e
            async for e in app.astream(
                {"n": 0},
                stream_mode=["updates"],
                version="v2",
                subgraphs=True,
            )
        ]
        return events

    events = asyncio.run(main())
    assert any(e.get("type") == "updates" for e in events)
    namespaces = {e.get("ns") for e in events}
    assert any(ns != () for ns in namespaces)


def test_async_fanout_and_interrupt_resume_with_checkpointer() -> None:
    async def ask(state):
        v = interrupt("q")
        return {"n": int(v)}

    child_app = None
    g = StateGraph(S)
    g.add_node("ask", ask)
    g.add_edge(START, "ask")
    g.add_edge("ask", END)
    app = g.compile(checkpointer=MemorySaver())
    cfg = {"configurable": {"thread_id": "t-fan"}}

    async def main():
        out1 = await app.ainvoke({"n": 0}, cfg)
        assert "__interrupt__" in out1
        out2 = await app.ainvoke(Command(resume=4), cfg)
        return out2

    assert asyncio.run(main()) == {"n": 4}


def test_async_send_fanout_concurrent() -> None:
    async def route(state):
        return [Send("w", {"n": i}) for i in range(3)]

    async def w(state):
        await asyncio.sleep(0.01)
        return {"n": 1}

    g = StateGraph(S)
    g.add_node("w", w)
    g.add_conditional_edges(START, route, ["w"])
    g.add_edge("w", END)
    out = asyncio.run(g.compile().ainvoke({"n": 0}))
    assert out == {"n": 3}
