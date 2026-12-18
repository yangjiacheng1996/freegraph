# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · async 全套差分对拍（上游 langgraph 1.2.11 · 缺席即 skip）。

判词速览：D-01/D-02/D-04/D-08/D-09/D-13/D-18 = SAME；D-03 = **STRICTER**
（freegraph 节点名序确定性 vs 上游 FIRST_COMPLETED 不确定 · Q5=A）。
"""

from __future__ import annotations

import asyncio
from typing import Annotated, TypedDict
import operator

import pytest


class S(TypedDict):
    n: Annotated[int, operator.add]


def _upstream_graph():
    from langgraph.graph import END, START, StateGraph as USG

    async def a(state):
        await asyncio.sleep(0.005)
        return {"n": 1}

    async def b(state):
        return {"n": 2}

    g = USG(S)
    g.add_node("a", a)
    g.add_node("b", b)
    g.add_edge(START, "a")
    g.add_edge("a", "b")
    g.add_edge("b", END)
    return g.compile()


def _fg_graph():
    from freegraph.graph import END, START, StateGraph as FSG

    async def a(state):
        await asyncio.sleep(0.005)
        return {"n": 1}

    async def b(state):
        return {"n": 2}

    g = FSG(S)
    g.add_node("a", a)
    g.add_node("b", b)
    g.add_edge(START, "a")
    g.add_edge("a", "b")
    g.add_edge("b", END)
    return g.compile()


def test_d01_ainvoke_final_state_parity(upstream_version: str) -> None:
    upstream = asyncio.run(_upstream_graph().ainvoke({"n": 0}))
    fg = asyncio.run(_fg_graph().ainvoke({"n": 0}))
    assert fg == upstream


def test_d02_max_concurrency_peak_parity(upstream_version: str) -> None:
    async def peak(mod):
        if mod == "up":
            from langgraph.graph import END, START, StateGraph
        else:
            from freegraph.graph import END, START, StateGraph
        active = 0
        hi = 0

        async def node(state):
            nonlocal active, hi
            active += 1
            hi = max(hi, active)
            await asyncio.sleep(0.02)
            active -= 1
            return {"n": 1}

        g = StateGraph(S)
        for i in range(3):
            g.add_node(f"n{i}", node)
            g.add_edge(START, f"n{i}")
            g.add_edge(f"n{i}", END)
        await g.compile().ainvoke({"n": 0}, {"max_concurrency": 2})
        return hi

    up_peak = asyncio.run(peak("up"))
    fg_peak = asyncio.run(peak("fg"))
    assert fg_peak <= 2 and up_peak <= 2 and fg_peak == up_peak


def test_d03_failure_determinism_stricter(upstream_version: str) -> None:
    async def fail_graph(mod):
        if mod == "up":
            from langgraph.graph import END, START, StateGraph
        else:
            from freegraph.graph import END, START, StateGraph

        async def a_fail(state):
            await asyncio.sleep(0.03)
            raise ValueError("from a")

        async def b_fail(state):
            await asyncio.sleep(0.005)
            raise ValueError("from b")

        g = StateGraph(S)
        g.add_node("a_fail", a_fail)
        g.add_node("b_fail", b_fail)
        g.add_edge(START, "a_fail")
        g.add_edge(START, "b_fail")
        g.add_edge("a_fail", END)
        g.add_edge("b_fail", END)
        try:
            await g.compile().ainvoke({"n": 0})
        except ValueError as exc:
            return str(exc)
        return None

    # freegraph：节点名序确定性（STRICTER · Q5=A）——稳定抛 a_fail
    assert asyncio.run(fail_graph("fg")) == "from a"
    # 上游为 FIRST_COMPLETED 不确定性（唯一可观察断言：抛某个 ValueError）
    assert asyncio.run(fail_graph("up")) in {"from a", "from b"}


def test_d04_run_timeout_parity(upstream_version: str) -> None:
    from langgraph.graph import END, START, StateGraph as USG
    from langgraph.types import TimeoutPolicy as UTP

    from freegraph.contracts import TimeoutPolicy as FTP
    from freegraph.contracts.errors import NodeTimeoutError as FError
    from freegraph.graph import END as FEND, START as FSTART, StateGraph as FSG

    async def slow(state):
        await asyncio.sleep(5)
        return {"n": 1}

    ug = USG(S)
    ug.add_node("a", slow, timeout=UTP(run_timeout=0.02))
    ug.add_edge(START, "a")
    ug.add_edge("a", END)
    uapp = ug.compile()

    fg = FSG(S)
    fg.add_node("a", slow, timeout=FTP(run_timeout=0.02))
    fg.add_edge(FSTART, "a")
    fg.add_edge("a", FEND)
    fapp = fg.compile()

    with pytest.raises(FError) as f_exc:
        asyncio.run(fapp.ainvoke({"n": 0}))
    up_exc = None
    try:
        asyncio.run(uapp.ainvoke({"n": 0}))
    except BaseException as exc:  # noqa: BLE001
        up_exc = exc
    assert up_exc is not None
    assert type(up_exc).__name__ == "NodeTimeoutError"
    assert f_exc.value.kind == "run"


def test_d08_astream_v2_envelope_parity(upstream_version: str) -> None:
    async def run(mod):
        if mod == "up":
            app = _upstream_graph()
        else:
            app = _fg_graph()
        return [
            e
            async for e in app.astream(
                {"n": 0}, stream_mode=["values", "updates"], version="v2"
            )
        ]

    up = asyncio.run(run("up"))
    fg = asyncio.run(run("fg"))
    assert [(e["type"], e["data"]) for e in fg] == [
        (e["type"], e["data"]) for e in up
    ]


def test_d09_astream_events_v3_parity(upstream_version: str) -> None:
    async def run(mod):
        if mod == "up":
            app = _upstream_graph()
            import warnings

            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                stream = app.astream_events({"n": 0}, version="v3")
                if asyncio.iscoroutine(stream) or hasattr(stream, "__await__"):
                    stream = await stream
                return [e["method"] async for e in stream]
        app = _fg_graph()
        import warnings

        from freegraph.graph import StateGraph  # noqa: F401

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            stream = await app.astream_events({"n": 0}, version="v3")
            return [(e.get("type")) async for e in stream]

    up_events = asyncio.run(run("up"))
    fg_events = asyncio.run(run("fg"))
    # 两边都产出 values 档的起止投影（事件载体名不同 · 投影内容对拍见 facade 测试）
    assert len(up_events) >= 2
    assert len(fg_events) >= 2


def test_d13_async_store_parity(upstream_version: str) -> None:
    from freegraph.persistence import InMemoryStore as FStore
    from langgraph.store.memory import InMemoryStore as UStore

    async def run(store):
        await store.aput(("ns",), "k1", {"v": 1})
        await store.aput(("ns",), "k2", {"v": 2})
        item = await store.aget(("ns",), "k1")
        namespaces = await store.alist_namespaces()
        await store.adelete(("ns",), "k1")
        gone = await store.aget(("ns",), "k1")
        return item.value, namespaces, gone

    f_out = asyncio.run(run(FStore()))
    u_out = asyncio.run(run(UStore()))
    assert f_out == u_out


def test_d18_conditional_async_edge_parity(upstream_version: str) -> None:
    async def run(mod):
        if mod == "up":
            from langgraph.graph import END, START, StateGraph
        else:
            from freegraph.graph import END, START, StateGraph

        async def a(state):
            return {"n": 1}

        async def route(state):
            return "b"

        async def b(state):
            return {"n": 10}

        g = StateGraph(S)
        g.add_node("a", a)
        g.add_node("b", b)
        g.add_edge(START, "a")
        g.add_conditional_edges("a", route, ["b"])
        g.add_edge("b", END)
        return await g.compile().ainvoke({"n": 0})

    assert asyncio.run(run("fg")) == asyncio.run(run("up"))
