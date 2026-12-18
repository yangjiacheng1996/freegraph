# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · L1 async 契约面红/绿测试（G2 纪律：仅 import freegraph.contracts）。"""

from __future__ import annotations

import inspect
from typing import get_type_hints

import freegraph.contracts as contracts
from freegraph.contracts import (
    AsyncGraphRunStream,
    Checkpointer,
    CompiledGraph,
    FreegraphError,
    NodeCancelledError,
    Runtime,
    Store,
)


def _async_members(proto: type) -> set[str]:
    attrs = getattr(proto, "__protocol_attrs__", set(vars(proto)))
    out = set()
    for name in attrs:
        if name.startswith("_"):
            continue
        attr = inspect.getattr_static(proto, name)
        func = attr.fget if isinstance(attr, property) else attr
        if inspect.iscoroutinefunction(func):
            out.add(name)
    return out


def test_contract_symbol_count_is_52() -> None:
    assert len(contracts.__all__) == 52
    assert "AsyncGraphRunStream" in contracts.__all__
    assert "NodeCancelledError" in contracts.__all__


def test_checkpointer_exactly_ten_async_members() -> None:
    expected = {
        "aget", "aget_tuple", "alist", "aput", "aput_writes",
        "adelete_thread", "adelete_for_runs", "acopy_thread", "aprune",
        "aget_delta_channel_history",
    }
    assert _async_members(Checkpointer) == expected
    for name in ("aconfig_specs", "aget_next_version", "awith_allowlist"):
        assert not hasattr(Checkpointer, name)


def test_store_async_six_members() -> None:
    assert _async_members(Store) == {
        "aget", "asearch", "aput", "adelete", "alist_namespaces", "abatch"
    }


def test_compiled_graph_async_methods() -> None:
    for name in (
        "ainvoke", "astream", "astream_events", "aget_state",
        "aget_state_history", "aupdate_state", "abulk_update_state",
    ):
        assert hasattr(CompiledGraph, name), name
    assert inspect.iscoroutinefunction(CompiledGraph.ainvoke)
    assert inspect.iscoroutinefunction(CompiledGraph.aget_state)
    assert inspect.iscoroutinefunction(CompiledGraph.aupdate_state)
    assert inspect.iscoroutinefunction(CompiledGraph.abulk_update_state)


def test_runtime_six_fields_with_heartbeat_noop_default() -> None:
    import dataclasses

    fields = [f.name for f in dataclasses.fields(Runtime)]
    assert len(fields) == 6 and "heartbeat" in fields
    rt = Runtime()
    assert callable(rt.heartbeat)
    assert rt.heartbeat() is None


def test_node_cancelled_error_shape() -> None:
    err = NodeCancelledError("n1")
    assert isinstance(err, FreegraphError)
    assert err.node == "n1"
    assert "n1" in str(err)


def test_async_graph_run_stream_public_surface() -> None:
    async def _src():
        yield {"type": "values", "data": {"n": 1}, "interrupts": ()}
        yield {"type": "values", "data": {"n": 2}, "interrupts": ()}

    async def _run() -> None:
        stream = AsyncGraphRunStream(_src())
        async with stream:
            assert stream.extensions == {}
            assert [x async for x in stream.messages] == []
            assert [x async for x in stream.subgraphs] == []
            values = [x async for x in stream.values]
            assert values == [{"n": 1}, {"n": 2}]
            try:
                _ = [x async for x in stream.values]
            except RuntimeError:
                pass
            else:  # pragma: no cover
                raise AssertionError("values single-consumer not enforced")
            assert await stream.output() == {"n": 2}
            assert await stream.interrupted() is False
            assert await stream.interrupts() == ()

    import asyncio

    asyncio.run(_run())


def test_async_graph_run_stream_single_consumer_raw_aiter() -> None:
    import asyncio

    async def _src():
        yield {"type": "values", "data": {}, "interrupts": ()}

    async def _run() -> None:
        stream = AsyncGraphRunStream(_src())
        items = [e async for e in stream]
        assert len(items) == 1
        try:
            [e async for e in stream]
        except RuntimeError:
            pass
        else:  # pragma: no cover
            raise AssertionError("raw single-consumer not enforced")

    asyncio.run(_run())


def test_compiled_graph_async_signature_frozen() -> None:
    sig = inspect.signature(CompiledGraph.ainvoke)
    assert list(sig.parameters) == ["self", "input", "config", "context"]
    assert sig.parameters["context"].kind is inspect.Parameter.KEYWORD_ONLY
    sig2 = inspect.signature(CompiledGraph.aget_state)
    assert sig2.parameters["subgraphs"].default is False
    sig3 = inspect.signature(CompiledGraph.aget_state_history)
    assert set(sig3.parameters) == {"self", "config", "filter", "before", "limit"}
