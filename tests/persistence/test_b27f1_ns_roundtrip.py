# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B27F1 · US2 persistence 红测试（T016 · **先红** · TDD · spec US2-1 / FR-007）。

**判据权威**：``contracts/subgraph-runtime-contract.md`` I-9 ·
``data-model.md`` §1.7（saver ns 维度）· B15F1 X-05 纪律（serde 边界表同批）。

⚠️ TDD：T017（MemorySaver）/ T018（SqliteSaver 开列）落地前必红。
"""

from __future__ import annotations

import sqlite3
from typing import Any

from freegraph.contracts.types import RunConfig
from freegraph.persistence import MemorySaver
from freegraph.persistence.sqlite import SqliteSaver


def _cfg(thread: str, ns: str, cid: str | None = None) -> RunConfig:
    configurable: dict[str, Any] = {"checkpoint_ns": ns}
    if cid is not None:
        configurable["checkpoint_id"] = cid
    return RunConfig(thread_id=thread, configurable=configurable)


def _meta() -> dict[str, Any]:
    return {"next": ("a",), "interrupts": (), "tasks": (), "scheduler": {}}


def _savers(tmp_path: Any) -> list[Any]:
    """双后端实例集（Memory + Sqlite 内存库）。"""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    return [MemorySaver(), SqliteSaver(conn)]


# ── ① (thread, ns) 寻址：put → get_tuple 命中同 ns · 异 ns 不可见 ──────


def test_ns_addressing_roundtrip(tmp_path: Any) -> None:
    """I-9：checkpoint 以 ``(thread_id, ns)`` 寻址 —— 同 ns 命中 · 异 ns /
    异 thread 不可见（缺省 ``''`` = 既有行为逐字）。"""
    for saver in _savers(tmp_path):
        written = saver.put(
            _cfg("t1", "child:seg"), values={"x": 1}, metadata=_meta()
        )
        cid = written.configurable["checkpoint_id"]
        # 同 ns 命中
        found = saver.get_tuple(_cfg("t1", "child:seg", cid))
        assert found is not None
        assert found.snapshot.values == {"x": 1}
        # 异 ns 不可见
        assert saver.get_tuple(_cfg("t1", "", cid)) is None
        # 异 thread 不可见
        assert saver.get_tuple(_cfg("t2", "child:seg", cid)) is None
        # 缺省 ns（键缺席）⇒ '' 维度 ⇒ 不可见子层数据
        assert saver.get_tuple(RunConfig(thread_id="t1")) is None


def test_ns_snapshot_config_carries_ns(tmp_path: Any) -> None:
    """I-9：``put`` 合成的 ``snapshot.config`` 携带 ``checkpoint_ns`` 键
    （T017「:280-283 位」· 子层快照自描述）。"""
    for saver in _savers(tmp_path):
        written = saver.put(
            _cfg("t1", "child:seg"), values={"x": 1}, metadata=_meta()
        )
        assert written.configurable.get("checkpoint_ns") == "child:seg"
        found = saver.get_tuple(
            _cfg("t1", "child:seg", written.configurable["checkpoint_id"])
        )
        assert found is not None
        assert found.snapshot.config.configurable.get("checkpoint_ns") == (
            "child:seg"
        )


def test_root_ns_zero_regression(tmp_path: Any) -> None:
    """I-9 / KEEP-4：缺省 ``''`` 维度 = 既有行为逐字（存量零回归）——
    无 ns 键的 config 读写落在 ``''`` 维度且互相可见。"""
    for saver in _savers(tmp_path):
        written = saver.put(
            RunConfig(thread_id="t1", configurable={}),
            values={"x": 0},
            metadata=_meta(),
        )
        cid = written.configurable["checkpoint_id"]
        found = saver.get_tuple(RunConfig(thread_id="t1"))
        assert found is not None
        assert found.snapshot.values == {"x": 0}
        # list（无 ns 键）⇒ '' 维度
        listed = list(saver.list(RunConfig(thread_id="t1")))
        assert [item.snapshot.config.configurable["checkpoint_id"] for item in listed] == [cid]


def test_put_writes_ns_scoped(tmp_path: Any) -> None:
    """I-9：``put_writes`` 落 ns 维度（子层 ``__interrupt__`` 留痕的基础）。"""
    for saver in _savers(tmp_path):
        written = saver.put(
            _cfg("t1", "child:seg"), values={"x": 1}, metadata=_meta()
        )
        cid = written.configurable["checkpoint_id"]
        from freegraph.contracts.types import Interrupt

        saver.put_writes(
            _cfg("t1", "child:seg", cid),
            writes=[("__interrupt__", (Interrupt(value="v", id="i1"),))],
            task_id="cn",
            task_path="cn",
        )
        found = saver.get_tuple(_cfg("t1", "child:seg", cid))
        assert found is not None
        assert len(found.pending_writes) == 1
        assert found.pending_writes[0][1] == "__interrupt__"


# ── ② Sqlite 开列：跨实例（新连接）ns 往返不丢 ─────────────────────────


def test_sqlite_ns_persistence_across_connections(tmp_path: Any) -> None:
    """US2-1 / D-05：Sqlite JSON 往返不丢 ns —— 新连接重开 ⇒ ns 维度仍可
    寻址（``_snapshot_from_row`` 从行列重建 config 含 ns）。"""
    db = tmp_path / "ns.db"
    conn1 = sqlite3.connect(str(db), check_same_thread=False)
    saver1 = SqliteSaver(conn1)
    written = saver1.put(
        _cfg("t1", "child:seg"), values={"x": 7}, metadata=_meta()
    )
    cid = written.configurable["checkpoint_id"]
    conn1.close()

    conn2 = sqlite3.connect(str(db), check_same_thread=False)
    saver2 = SqliteSaver(conn2)
    found = saver2.get_tuple(_cfg("t1", "child:seg", cid))
    assert found is not None
    assert found.snapshot.values == {"x": 7}
    assert found.snapshot.config.configurable.get("checkpoint_ns") == "child:seg"
    # 异 ns 不可见
    assert saver2.get_tuple(_cfg("t1", "", cid)) is None
    conn2.close()


def test_sqlite_legacy_rows_readable_without_ns(tmp_path: Any) -> None:
    """F-10 / 存量零回归：ns 列缺省 ``''`` 的既有行 ⇒ 无 ns 键 config 可读。"""
    db = tmp_path / "legacy.db"
    conn = sqlite3.connect(str(db), check_same_thread=False)
    saver = SqliteSaver(conn)
    written = saver.put(
        RunConfig(thread_id="t1", configurable={}),
        values={"x": 3},
        metadata=_meta(),
    )
    cid = written.configurable["checkpoint_id"]
    found = saver.get_tuple(RunConfig(thread_id="t1"))
    assert found is not None
    assert found.snapshot.values == {"x": 3}
    assert found.snapshot.config.configurable.get("checkpoint_ns") == ""
    conn.close()
