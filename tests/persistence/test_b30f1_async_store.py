# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · async Store 全套（InMemoryStore / SqliteStore / AsyncSqliteStore）。"""

from __future__ import annotations

import asyncio
from typing import Annotated, TypedDict
import operator

from freegraph.contracts import Runtime, Store
from freegraph.graph import END, START, StateGraph
from freegraph.persistence import (
    AsyncSqliteStore,
    InMemoryStore,
    SqliteStore,
)


class S(TypedDict):
    n: Annotated[int, operator.add]


def test_in_memory_store_async_six_equivalent_to_sync() -> None:
    sync_store = InMemoryStore()
    async_store = InMemoryStore()
    assert isinstance(async_store, Store)

    async def main():
        for i in range(3):
            sync_store.put(("ns", "a"), f"k{i}", {"v": i})
            await async_store.aput(("ns", "a"), f"k{i}", {"v": i})
        a = await async_store.aget(("ns", "a"), "k1")
        b = sync_store.get(("ns", "a"), "k1")
        assert (a.key, a.value, a.namespace) == (b.key, b.value, b.namespace)
        assert [(x.key, x.value) for x in await async_store.asearch(("ns",))] == [
            (x.key, x.value) for x in sync_store.search(("ns",))
        ]
        assert await async_store.alist_namespaces() == sync_store.list_namespaces()
        await async_store.adelete(("ns", "a"), "k1")
        sync_store.delete(("ns", "a"), "k1")
        assert await async_store.aget(("ns", "a"), "k1") is None
        batch = [type(x) for x in await async_store.abatch([])]
        assert batch == []

    asyncio.run(main())


def test_in_memory_store_async_index_search_with_embedding() -> None:
    embed = lambda texts: [[float(len(t)), 1.0] for t in texts]
    index = {"embed": embed, "dims": 2, "fields": ["text"]}
    store = InMemoryStore(index=index)

    async def main():
        await store.aput(("ns",), "a", {"text": "hello"}, index=["text"])
        await store.aput(("ns",), "b", {"text": "hi"}, index=["text"])
        hits = await store.asearch(("ns",), query="hello", limit=2)
        assert len(hits) == 2
        assert hits[0].key == "a"

    asyncio.run(main())


def test_async_sqlite_store_six_methods() -> None:
    async def main():
        async with AsyncSqliteStore.from_conn_string(":memory:") as store:
            assert isinstance(store, Store)
            assert isinstance(store, SqliteStore)
            await store.aput(("ns", "x"), "k1", {"v": 1})
            assert (await store.aget(("ns", "x"), "k1")).value == {"v": 1}
            await store.aput(("ns", "x"), "k2", {"v": 2})
            assert len(await store.asearch(("ns", "x"))) == 2
            assert await store.alist_namespaces() == [("ns", "x")]
            await store.adelete(("ns", "x"), "k1")
            await store.adelete(("ns", "x"), "k2") if False else None
            assert await store.aget(("ns", "x"), "k1") is None
            results = await store.abatch([])
            assert results == []

    asyncio.run(main())


def test_runtime_store_available_inside_async_node() -> None:
    store = InMemoryStore()

    async def node(state, runtime: Runtime):
        await runtime.store.aput(("ns",), "seen", {"n": state["n"]})
        item = await runtime.store.aget(("ns",), "seen")
        assert item.value == {"n": state["n"]}
        return {"n": 1}

    g = StateGraph(S)
    g.add_node("a", node)
    g.add_edge(START, "a")
    g.add_edge("a", END)
    app = g.compile(store=store)
    out = asyncio.run(app.ainvoke({"n": 4}))
    assert out == {"n": 5}  # 4 + 1
    assert store.get(("ns",), "seen").value == {"n": 4}
