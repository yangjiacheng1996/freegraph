# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B15F1 · ``SqliteSaver`` 的 JSON 编解码 / 冻结字段重建 / 原子性。"""

from __future__ import annotations

import sqlite3

import pytest

from freegraph.contracts import RunConfig
from freegraph.contracts.types import Interrupt, PregelTask
from freegraph.persistence import SqliteSaver


def _saver() -> SqliteSaver:
    return SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))


def _metadata(**overrides):
    base = {"next": (), "interrupts": (), "tasks": (), "scheduler": {"fanout": {}}}
    base.update(overrides)
    return base


def test_values_tuple_becomes_list_and_frozen_fields_rebuilt() -> None:
    saver = _saver()
    interrupt = Interrupt(value={"ask": True}, id="i1")
    task = PregelTask(
        id="a", name="a", path=("a",), interrupts=(interrupt,), result={"x": 1}
    )
    c = saver.put(
        RunConfig(thread_id="t"),
        values={"user": (1, 2)},
        metadata=_metadata(next=("a",), interrupts=(interrupt,), tasks=(task,)),
    )
    t = saver.get_tuple(c)
    assert t is not None
    # X-05: user tuple -> list
    assert t.snapshot.values["user"] == [1, 2]
    # frozen fields rebuilt
    assert t.snapshot.next == ("a",)
    assert isinstance(t.snapshot.interrupts, tuple)
    assert isinstance(t.snapshot.interrupts[0], Interrupt)
    assert t.snapshot.interrupts[0].id == "i1"
    assert isinstance(t.snapshot.tasks, tuple)
    rebuilt = t.snapshot.tasks[0]
    assert isinstance(rebuilt, PregelTask)
    assert rebuilt.path == ("a",)
    assert isinstance(rebuilt.interrupts, tuple)
    assert isinstance(rebuilt.interrupts[0], Interrupt)


def test_pending_interrupt_channel_roundtrip() -> None:
    saver = _saver()
    c = saver.put(RunConfig(thread_id="t"), values={}, metadata=_metadata(next=("a",)))
    payload = (Interrupt(value={"q": 1}, id="i1"),)
    saver.put_writes(c, writes=[("__interrupt__", payload)], task_id="a")
    t = saver.get_tuple(c)
    assert t is not None
    by_channel = {channel: value for _task, channel, value in t.pending_writes}
    assert isinstance(by_channel["__interrupt__"], tuple)
    assert isinstance(by_channel["__interrupt__"][0], Interrupt)
    assert by_channel["__interrupt__"][0].id == "i1"


def test_task_error_or_state_non_none_raises_type_error() -> None:
    saver = _saver()
    bad_error = PregelTask(id="a", name="a", path=(), error=ValueError("x"))
    with pytest.raises(TypeError):
        saver.put(
            RunConfig(thread_id="t"),
            values={},
            metadata=_metadata(tasks=(bad_error,)),
        )
    bad_state = PregelTask(id="a", name="a", path=(), state=RunConfig(thread_id="t"))
    with pytest.raises(TypeError):
        saver.put(
            RunConfig(thread_id="t"),
            values={},
            metadata=_metadata(tasks=(bad_state,)),
        )


def test_non_serializable_payload_raises_and_writes_nothing() -> None:
    saver = _saver()
    with pytest.raises(TypeError):
        saver.put(
            RunConfig(thread_id="t"),
            values={"bad": object()},
            metadata=_metadata(),
        )
    # zero write
    assert saver.get_tuple(RunConfig(thread_id="t")) is None
    assert list(saver.list(RunConfig(thread_id="t"))) == []


def test_bad_interrupt_payload_raises() -> None:
    saver = _saver()
    c = saver.put(RunConfig(thread_id="t"), values={}, metadata=_metadata())
    with pytest.raises(TypeError):
        saver.put_writes(c, writes=[("__interrupt__", "not-an-interrupt")], task_id="a")
    # zero write on failure
    t = saver.get_tuple(c)
    assert t is not None
    assert all(channel != "__interrupt__" for _t, channel, _v in t.pending_writes)


# ── 2026-12-08 B15F1 增量 · `_DeltaSnapshot` 判别键编码 + 序列化门禁 ──
# （spec 裁定 16 / 17 · FR-109 / FR-110 · SC-106 / SC-107 · research D-21 / D-22）


def test_delta_snapshot_roundtrip_via_saver() -> None:
    """判别键编码往返：清单内 ⇒ 落盘 + 读回重建为 ``_DeltaSnapshot`` 实例。"""
    from freegraph.contracts._delta import _DeltaSnapshot

    saver = _saver().with_allowlist([("freegraph.contracts._delta._DeltaSnapshot",)])
    payload = {"d": _DeltaSnapshot(value={"k": [1, 2]})}
    c = saver.put(RunConfig(thread_id="t"), values=payload, metadata=_metadata())
    back = saver.get_tuple(c).snapshot.values["d"]
    assert isinstance(back, _DeltaSnapshot)
    assert back == _DeltaSnapshot(value={"k": [1, 2]})
    # 嵌套形态（list / dict 内）同样往返（tuple 内值按 FR-111 归一口径 ⇒ list）
    payload2 = {"outer": [_DeltaSnapshot(value=[1]), {"inner": _DeltaSnapshot(value="s")}]}
    c2 = saver.put(RunConfig(thread_id="t"), values=payload2, metadata=_metadata())
    back2 = saver.get_tuple(c2).snapshot.values["outer"]
    assert back2[0] == _DeltaSnapshot(value=[1])
    assert back2[1]["inner"] == _DeltaSnapshot(value="s")


def test_delta_snapshot_outside_allowlist_raises_and_writes_nothing() -> None:
    """门禁：清单外的 ``_DeltaSnapshot``（JSON 不可原生表达）⇒ ``TypeError``
    + **零写入**（编码先于任何 SQL）。"""
    from freegraph.contracts._delta import _DeltaSnapshot

    saver = _saver()  # 缺省空清单
    with pytest.raises(TypeError):
        saver.put(
            RunConfig(thread_id="t"),
            values={"d": _DeltaSnapshot(value=1)},
            metadata=_metadata(),
        )
    assert saver.get_tuple(RunConfig(thread_id="t")) is None
    assert list(saver.list(RunConfig(thread_id="t"))) == []
    # writes 通道同样受门禁约束（零写入）
    c = saver.put(RunConfig(thread_id="t"), values={}, metadata=_metadata())
    with pytest.raises(TypeError):
        saver.put_writes(
            c, writes=[("ch", _DeltaSnapshot(value=1))], task_id="a"
        )
    t = saver.get_tuple(c)
    assert t is not None and all(channel != "ch" for _tid, channel, _v in t.pending_writes)


def test_delta_snapshot_write_channel_roundtrip() -> None:
    """pending write 通道的判别键往返（清单内）。"""
    from freegraph.contracts._delta import _DeltaSnapshot

    saver = _saver().with_allowlist([("freegraph.",)])
    c = saver.put(RunConfig(thread_id="t"), values={}, metadata=_metadata())
    snapshot_value = _DeltaSnapshot(value={"z": 9})
    saver.put_writes(c, writes=[("ch", snapshot_value)], task_id="a")
    t = saver.get_tuple(c)
    assert t is not None
    assert any(
        channel == "ch" and value == snapshot_value
        for _tid, channel, value in t.pending_writes
    )


def test_pure_json_set_always_serializable_regardless_of_allowlist() -> None:
    """纯 JSON 可表达集**恒可序列化**（MUST NOT 因清单收窄 · K-16）——
    空清单 / 非空清单 / 未知条目三态行为一致。"""
    pure = {
        "s": "x",
        "i": 1,
        "f": 1.5,
        "b": True,
        "n": None,
        "list": [1, {"a": (2, 3)}],  # tuple → list（X-05 既有口径）
    }
    for allowlist in ([], [("no.such.shape",)], [("freegraph.",)]):
        saver = _saver().with_allowlist(allowlist) if allowlist else _saver()
        c = saver.put(RunConfig(thread_id="t"), values=pure, metadata=_metadata())
        back = saver.get_tuple(c).snapshot.values
        assert back["s"] == "x" and back["i"] == 1 and back["n"] is None
        assert back["list"] == [1, {"a": [2, 3]}]


def test_unknown_allowlist_entries_ignored() -> None:
    """未知条目**忽略**（research D-22 · PD-2）：不报错；清单外形态仍显式失败。"""
    from freegraph.contracts._delta import _DeltaSnapshot

    saver = _saver().with_allowlist([("no.such.shape",), ("also.unknown.",)])
    with pytest.raises(TypeError):
        saver.put(
            RunConfig(thread_id="t"),
            values={"d": _DeltaSnapshot(value=1)},
            metadata=_metadata(),
        )
    # 已知形态的前缀条目仍然命中（PD-1 · 前缀 / 全等语义）
    saver2 = _saver().with_allowlist([("freegraph.contracts",)])
    c = saver2.put(
        RunConfig(thread_id="t"),
        values={"d": _DeltaSnapshot(value=1)},
        metadata=_metadata(),
    )
    assert saver2.get_tuple(c).snapshot.values["d"] == _DeltaSnapshot(value=1)


def test_delta_snapshot_not_in_any_all() -> None:
    """``_DeltaSnapshot`` 不进任何公开面（B14F1 FR-113 纪律不变 · SC-107）。"""
    import freegraph
    import freegraph.contracts
    import freegraph.persistence

    for module in (freegraph, freegraph.contracts, freegraph.persistence):
        assert "_DeltaSnapshot" not in getattr(module, "__all__", [])
