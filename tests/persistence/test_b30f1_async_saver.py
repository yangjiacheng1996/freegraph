# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · 异步 checkpointer 十法真实现 + 状态四法 async saver spy。"""

from __future__ import annotations

import asyncio
import sqlite3
from typing import Annotated, TypedDict
import operator

import pytest

from freegraph.contracts import Checkpointer, RunConfig
from freegraph.graph import END, START, StateGraph
from freegraph.persistence import AsyncSqliteSaver, MemorySaver, SqliteSaver


class S(TypedDict):
    n: Annotated[int, operator.add]


def _cfg(thread="t1", cid=None):
    conf = {"thread_id": thread}
    if cid is not None:
        conf["checkpoint_id"] = cid
    return RunConfig(thread_id=thread, configurable=conf)


def test_memory_saver_ten_async_methods() -> None:
    saver = MemorySaver()
    assert isinstance(saver, Checkpointer)
    cfg = _cfg()

    async def main():
        r1 = await saver.aput(cfg, values={"n": 1}, metadata={"run_id": "r1"})
        cid1 = r1.configurable["checkpoint_id"]
        r2 = await saver.aput(cfg, values={"n": 2}, metadata={"run_id": "r2"})
        cid2 = r2.configurable["checkpoint_id"]
        await saver.aput_writes(r2, writes=[("n", 2)], task_id="tk", task_path="tk")

        tup = await saver.aget_tuple(cfg)
        assert tup is not None and tup.snapshot.values == {"n": 2}
        snap = await saver.aget(cfg)
        assert snap is not None and snap.values == {"n": 2}
        hist = [item async for item in saver.alist(cfg)]
        assert len(hist) == 2
        assert [h.snapshot.values for h in hist] == [{"n": 2}, {"n": 1}]
        limited = [h async for h in saver.alist(cfg, limit=1)]
        assert len(limited) == 1

        await saver.acopy_thread("t1", "t1b")
        assert (await saver.aget_tuple(_cfg("t1b"))) is not None
        await saver.adelete_for_runs(["r1"])
        assert len([h async for h in saver.alist(cfg)]) == 1
        await saver.aprune(["t1b"], strategy="keep_latest")
        assert (await saver.aget_tuple(_cfg("t1b"))) is not None
        delta = await saver.aget_delta_channel_history(config=cfg, channels=["n"])
        assert "n" in delta and isinstance(delta["n"]["writes"], list)
        await saver.adelete_thread("t1")
        assert (await saver.aget_tuple(cfg)) is None
        await saver.adelete_thread("t1b")

    asyncio.run(main())


def test_async_sqlite_saver_ten_methods_through_from_conn_string() -> None:
    async def main():
        async with AsyncSqliteSaver.from_conn_string(":memory:") as saver:
            assert isinstance(saver, Checkpointer)
            assert isinstance(saver, SqliteSaver)
            cfg = _cfg("ts")
            r = await saver.aput(cfg, values={"n": 5}, metadata={"run_id": "rr"})
            await saver.aput_writes(r, writes=[("x", 1)], task_id="k", task_path="k")
            assert (await saver.aget(cfg)).values == {"n": 5}
            assert len([h async for h in saver.alist(cfg)]) == 1
            await saver.acopy_thread("ts", "ts2")
            assert (await saver.aget_tuple(_cfg("ts2"))) is not None
            await saver.adelete_for_runs(["rr"])
            await saver.aprune(["ts2"])
            hist = await saver.aget_delta_channel_history(config=cfg, channels=["n"])
            assert "n" in hist
            await saver.adelete_thread("ts")
            await saver.adelete_thread("ts2")
            assert (await saver.aget_tuple(cfg)) is None

    asyncio.run(main())


def test_ic1_sync_saver_still_satisfies_protocol_and_compile() -> None:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    saver = SqliteSaver(conn)
    assert isinstance(saver, Checkpointer)
    g = StateGraph(S)
    g.add_node("a", lambda s: {"n": 1})
    g.add_edge(START, "a")
    g.add_edge("a", END)
    app = g.compile(checkpointer=saver)
    assert app.invoke({"n": 0}, {"configurable": {"thread_id": "t"}}) == {"n": 1}


class _StrictAsyncOnlySaver(MemorySaver):
    """spy：strict 模式下同步 saver 方法一律不得被调用（FR-017）。"""

    strict = False

    def _forbid(self, name):
        if self.strict:
            raise AssertionError(f"sync saver method called: {name}")

    def get_tuple(self, config):
        self._forbid("get_tuple")
        return super().get_tuple(config)

    def list(self, config=None, *, filter=None, before=None, limit=None):
        self._forbid("list")
        return super().list(config, filter=filter, before=before, limit=limit)

    def put(self, config, *, values, metadata):
        self._forbid("put")
        return super().put(config, values=values, metadata=metadata)

    def put_writes(self, config, *, writes, task_id, task_path=""):
        self._forbid("put_writes")
        return super().put_writes(config, writes=writes, task_id=task_id, task_path=task_path)

    async def aget(self, config):
        hit = await self.aget_tuple(config)
        return hit.snapshot if hit is not None else None

    async def aget_tuple(self, config):
        return MemorySaver.get_tuple(self, config)

    async def alist(self, config=None, *, filter=None, before=None, limit=None):
        for item in MemorySaver.list(self, config, filter=filter, before=before, limit=limit):
            yield item

    async def aput(self, config, *, values, metadata):
        return MemorySaver.put(self, config, values=values, metadata=metadata)

    async def aput_writes(self, config, *, writes, task_id, task_path=""):
        return MemorySaver.put_writes(self, config, writes=writes, task_id=task_id, task_path=task_path)


def test_state_four_async_go_through_async_saver_only() -> None:
    saver = _StrictAsyncOnlySaver()
    g = StateGraph(S)
    g.add_node("a", lambda s: {"n": 1})
    g.add_edge(START, "a")
    g.add_edge("a", END)
    app = g.compile(checkpointer=saver)
    cfg = {"configurable": {"thread_id": "t-state"}}
    app.invoke({"n": 0}, cfg)  # 同步路径先写入
    saver.strict = True

    async def main():
        st = await app.aget_state(cfg)
        assert st.values == {"n": 1}
        hist = [h async for h in app.aget_state_history(cfg)]
        assert len(hist) >= 1
        newcfg = await app.aupdate_state(cfg, {"n": 10})
        assert newcfg is not None
        from freegraph.contracts import StateUpdate
        newcfg2 = await app.abulk_update_state(cfg, [[StateUpdate({"n": 20}, "a", None)]])
        assert newcfg2 is not None

    asyncio.run(main())
