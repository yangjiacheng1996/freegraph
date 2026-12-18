# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · CompiledGraph 异步门面（ainvoke / astream / astream_events / 状态四法）。"""

from __future__ import annotations

import asyncio
import warnings
from typing import Annotated, TypedDict
import operator

import pytest

from freegraph.contracts import Command, StateUpdate
from freegraph.persistence import MemorySaver
from freegraph.graph import END, START, StateGraph, get_stream_writer, interrupt


class S(TypedDict):
    n: Annotated[int, operator.add]


def _build(asyncio_graph: bool, checkpointer=None):
    if asyncio_graph:
        async def a(state):
            await asyncio.sleep(0.002)
            return {"n": 1}

        async def b(state):
            get_stream_writer()({"step": "b"})
            return {"n": 2}
    else:
        def a(state):
            return {"n": 1}

        def b(state):
            get_stream_writer()({"step": "b"})
            return {"n": 2}

    g = StateGraph(S)
    g.add_node("a", a)
    g.add_node("b", b)
    g.add_edge(START, "a")
    g.add_edge("a", "b")
    g.add_edge("b", END)
    return g.compile(checkpointer=checkpointer)


def test_ainvoke_equals_sync_invoke() -> None:
    sync_out = _build(False).invoke({"n": 0})
    async_out = asyncio.run(_build(True).ainvoke({"n": 0}))
    assert async_out == sync_out == {"n": 3}


def test_ainvoke_interrupt_and_resume() -> None:
    async def ask(state):
        val = interrupt("q")
        return {"n": int(val)}

    g = StateGraph(S)
    g.add_node("ask", ask)
    g.add_edge(START, "ask")
    g.add_edge("ask", END)
    app = g.compile(checkpointer=MemorySaver())
    cfg = {"configurable": {"thread_id": "t-int"}}

    async def main():
        out1 = await app.ainvoke({"n": 0}, cfg)
        assert "__interrupt__" in out1
        out2 = await app.ainvoke(Command(resume=3), cfg)
        return out2

    assert asyncio.run(main()) == {"n": 3}


def test_astream_matches_sync_stream_v1_and_v2() -> None:
    sync_events = list(
        _build(False).stream(
            {"n": 0}, stream_mode=["values", "updates", "custom", "tasks", "debug"]
        )
    )

    async def main():
        return [
            e
            async for e in _build(True).astream(
                {"n": 0},
                stream_mode=["values", "updates", "custom", "tasks", "debug"],
            )
        ]

    async_events = asyncio.run(main())
    assert len(async_events) == len(sync_events)
    for se, ae in zip(sync_events, async_events):
        assert se["stream_mode"] == ae["stream_mode"]
        if se["stream_mode"] == "debug":
            sp = {k: v for k, v in se["payload"].items() if k != "timestamp"}
            ap = {k: v for k, v in ae["payload"].items() if k != "timestamp"}
            assert sp == ap
        else:
            assert se["payload"] == ae["payload"]

    async def main_v2():
        return [e async for e in _build(True).astream({"n": 0}, version="v2")]

    v2 = asyncio.run(main_v2())
    assert all("run_id" in e and "thread_id" in e for e in v2)


def test_astream_subgraphs_returns_ns_envelope_tuples() -> None:
    async def a(state):
        return {"n": 1}

    child = StateGraph(S)
    child.add_node("a", a)
    child.add_edge(START, "a")
    child.add_edge("a", END)
    parent = StateGraph(S)
    parent.add_node("sub", child.compile())
    parent.add_edge(START, "sub")
    parent.add_edge("sub", END)
    app = parent.compile()

    async def main():
        return [
            e
            async for e in app.astream({"n": 0}, stream_mode="updates", subgraphs=True)
        ]

    events = asyncio.run(main())
    assert events
    assert all(isinstance(e, tuple) and len(e) == 2 for e in events)


def test_astream_events_v3_projection() -> None:
    app = _build(True)

    async def main():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            stream = await app.astream_events({"n": 0}, version="v3")
        assert stream.extensions == {}
        async with stream:
            values = [v async for v in stream.values]
        assert values[-1] == {"n": 3}
        with pytest.raises(RuntimeError):
            [v async for v in stream.values]
        return stream

    stream = asyncio.run(main())
    assert asyncio.run(stream.output()) == {"n": 3}
    assert asyncio.run(stream.interrupted()) is False


def test_astream_events_rejects_bad_version_and_kwargs() -> None:
    app = _build(True)
    with pytest.raises(ValueError):
        app.astream_events({"n": 0}, version="v2")
    with pytest.raises(TypeError):
        app.astream_events({"n": 0}, version="v3", control="x")


def test_state_four_async_match_sync() -> None:
    saver = MemorySaver()
    app = _build(False, checkpointer=saver)
    cfg = {"configurable": {"thread_id": "t-state"}}
    app.invoke({"n": 0}, cfg)

    st_sync = app.get_state(cfg)
    hist_sync = list(app.get_state_history(cfg))

    async def main():
        st_async = await app.aget_state(cfg, subgraphs=True)
        hist_async = [h async for h in app.aget_state_history(cfg, limit=2)]
        return st_async, hist_async

    st_async, hist_async = asyncio.run(main())
    assert st_async is not None
    assert st_async.values == st_sync.values
    assert st_async.next == st_sync.next
    assert [h.values for h in hist_async] == [h.values for h in hist_sync[:2]]

    async def main_update():
        new_cfg = await app.aupdate_state(cfg, {"n": 10}, as_node="a")
        new_cfg2 = await app.abulk_update_state(
            cfg, [[StateUpdate({"n": 20}, "a", None)]]
        )
        return new_cfg, new_cfg2

    new_cfg, new_cfg2 = asyncio.run(main_update())
    assert new_cfg is not None and new_cfg2 is not None
