# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B15F1 增量（2026-12-08）· **层 ① Sqlite vs Memory 同契约对跑**（D-22…D-27）。

规范性来源：spec 增量节「增量差分场景」+ 裁定 19（三层差分）+ research D-23
（比较投影）。**主判据**：同一操作序列在 ``SqliteSaver`` / ``MemorySaver`` 两侧
各跑一遍 ⇒ 十三法**可观察行为逐项同构**（含怪癖：幂等 / ``source == target``
无操作 / 键缺席跳过 / ``TypeError`` / ``ValueError`` / ``seed`` 缺省形态）。

⚠️ **已知跨后端差异**（登记 · 非缺陷）：

* **门禁作用域**（research D-26 · FR-109）：序列化门禁**仅 Sqlite 侧**——
  ``MemorySaver`` 无 JSON 序列化面（B14F1 裁定 8 深拷贝原样存取 · H-8 零改动）
  ⇒ 「清单外不可表达形态显式失败」只在 Sqlite 侧成立；Memory 侧存任意对象。
  两后端的**方法面**（``self`` 早退 / 浅克隆 / 携带清单）逐项同构。
* **tuple/list 归一**（FR-111 · X-05）：Sqlite 侧 JSON 往返后 tuple ⇒ list；
  Memory 侧保持 tuple ⇒ 比较一律经 :func:`_normalize_for_parity` 投影
  （**两侧同投影** · 递归 tuple→list · 只用于本文件场景）。
"""

from __future__ import annotations

import sqlite3
from typing import Any

import pytest

from freegraph.contracts import RunConfig
from freegraph.contracts._delta import _DeltaSnapshot
from freegraph.persistence import MemorySaver, SqliteSaver

# ══════════════════════════════════════════════════════════════════
# 比较投影（research D-23 · PD-3 · MUST NOT 进 src）
# ══════════════════════════════════════════════════════════════════


def _normalize_for_parity(value: Any) -> Any:
    """递归 tuple→list 归一（所有层级）⇒ 两侧可 ``==`` 比较。"""
    if isinstance(value, tuple):
        return [_normalize_for_parity(item) for item in value]
    if isinstance(value, list):
        return [_normalize_for_parity(item) for item in value]
    if isinstance(value, dict):
        return {key: _normalize_for_parity(item) for key, item in value.items()}
    return value


def _assert_parity(left: Any, right: Any, *, path: str = "root") -> None:
    """断言两侧观察值在归一投影后相等（失败时给出路径）。"""
    assert _normalize_for_parity(left) == _normalize_for_parity(right), (
        f"parity mismatch at {path}: "
        f"sqlite={left!r} memory={right!r}"
    )


def _sqlite() -> SqliteSaver:
    return SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))


def _seed(saver: Any, thread: str, count: int = 3, *, with_writes: bool = True) -> list[Any]:
    """在两后端各铺 ``count`` 个快照（部分带 writes · 元数据带显式空
    ``delta_channels`` 键 ⇒ ``prune`` 可裁）。返回 put 配置列表。"""
    configs = []
    for i in range(1, count + 1):
        cfg = saver.put(
            RunConfig(thread_id=thread),
            values={"n": i, "pair": (i, i + 1)},  # tuple ⇒ 归一投影比较
            metadata={"scheduler": {"delta_channels": []}},
        )
        if with_writes:
            saver.put_writes(cfg, writes=[("ch", f"v{i}")], task_id=f"task-{i}")
        configs.append(cfg)
    return configs


# ══════════════════════════════════════════════════════════════════
# D-22 · 乙档三法同构（delete_for_runs / copy_thread / prune）
# ══════════════════════════════════════════════════════════════════


def test_d22_delete_for_runs_parity() -> None:
    """同一操作序列 ⇒ 存活快照的 ``run_id`` 集合 / 行数逐项一致。"""
    results = {}
    for name, saver in (("sqlite", _sqlite()), ("memory", MemorySaver())):
        s = saver
        s.put(RunConfig(thread_id="t1"), values={"n": 1}, metadata={"run_id": "r1"})
        c2 = s.put(
            RunConfig(thread_id="t1"), values={"n": 2}, metadata={"run_id": "r2"}
        )
        s.put(RunConfig(thread_id="t2"), values={"n": 3}, metadata={"run_id": "r1"})
        s.put_writes(c2, writes=[("ch", "v")], task_id="a")
        s.delete_for_runs(["r1"])
        results[name] = sorted(
            t.snapshot.metadata.get("run_id")
            for t in s.list(RunConfig(thread_id="t1"))
        )
        # 幂等：重复调用不抛
        assert s.delete_for_runs(["r1"]) is None
        # 失败信号同构
        with pytest.raises(TypeError):
            s.delete_for_runs(["ok", 1])  # type: ignore[list-item]
    _assert_parity(results["sqlite"], results["memory"], path="surviving run_ids")
    assert results["sqlite"] == ["r2"]


def test_d22_copy_thread_parity() -> None:
    """复制后两侧的行数 / 父链 / 可续写性逐项一致（归一投影比较快照值）。"""
    results = {}
    for name, saver in (("sqlite", _sqlite()), ("memory", MemorySaver())):
        s = saver
        _seed(s, "src")
        s.copy_thread("src", "dst")
        s.copy_thread("src", "src")  # X-13 · 无操作
        s.copy_thread("nope", "other")  # 幂等
        dst = list(s.list(RunConfig(thread_id="dst")))
        new_cfg = s.put(
            RunConfig(thread_id="dst"), values={"n": 99}, metadata={}
        )
        results[name] = {
            "dst_count": len(dst),
            "src_count": len(list(s.list(RunConfig(thread_id="src")))),
            "ids": sorted(
                t.snapshot.config.configurable["checkpoint_id"] for t in dst
            ),
            "after_put": s.get(new_cfg).values,
            "nope": _count(s, "other"),
        }
    _assert_parity(results["sqlite"], results["memory"], path="copy_thread")
    assert results["sqlite"]["dst_count"] == 3
    assert results["sqlite"]["nope"] == 0


def _count(saver: Any, thread: str) -> int:
    return len(list(saver.list(RunConfig(thread_id=thread))))


def test_d22_prune_parity() -> None:
    """两策略 + 键缺席跳过 + 非法 strategy ⇒ 两侧逐项一致。"""
    results = {}
    for name, saver in (("sqlite", _sqlite()), ("memory", MemorySaver())):
        s = saver
        _seed(s, "t")  # 显式空 delta_channels 键 ⇒ 可裁
        s.put(RunConfig(thread_id="skip"), values={"n": 1}, metadata={})  # 键缺席
        s.put(RunConfig(thread_id="skip"), values={"n": 2}, metadata={})
        _seed(s, "delta", 2)  # 占位（不裁剪）
        # 把 delta 线程改成「在用」形态
        s.put(
            RunConfig(thread_id="delta2"),
            values={"n": 1},
            metadata={"scheduler": {"delta_channels": ["ch"]}},
        )
        s.put(
            RunConfig(thread_id="delta2"),
            values={"n": 2},
            metadata={"scheduler": {"delta_channels": ["ch"]}},
        )
        s.prune(["t", "skip", "delta2"], strategy="keep_latest")
        after_keep = {
            "t": _count(s, "t"),
            "skip": _count(s, "skip"),
            "delta2": _count(s, "delta2"),
        }
        s.prune(["t", "skip", "delta2"], strategy="delete")
        after_delete = {th: _count(s, th) for th in ("t", "skip", "delta2")}
        with pytest.raises(ValueError):
            s.prune(["t"], strategy="bogus")
        results[name] = {"keep": after_keep, "delete": after_delete}
    _assert_parity(results["sqlite"], results["memory"], path="prune")
    # 语义断言：可裁线程只留最新；键缺席 / 在用线程整体跳过
    assert results["sqlite"]["keep"] == {"t": 1, "skip": 2, "delta2": 2}
    assert results["sqlite"]["delete"] == {"t": 0, "skip": 2, "delta2": 2}


# ══════════════════════════════════════════════════════════════════
# D-22′ · copy_thread(source, source) 同线程分支（X-13 口径）
# ══════════════════════════════════════════════════════════════════


def test_d22s_copy_thread_same_thread_noop_parity() -> None:
    results = {}
    for name, saver in (("sqlite", _sqlite()), ("memory", MemorySaver())):
        s = saver
        _seed(s, "t", 2)
        before = _count(s, "t")
        assert s.copy_thread("t", "t") is None  # 不抛
        results[name] = {"before": before, "after": _count(s, "t")}
    _assert_parity(results["sqlite"], results["memory"], path="same-thread noop")
    assert results["sqlite"]["after"] == results["sqlite"]["before"] == 2


# ══════════════════════════════════════════════════════════════════
# D-23 · get 命中 / 未命中
# ══════════════════════════════════════════════════════════════════


def test_d23_get_parity() -> None:
    results = {}
    for name, saver in (("sqlite", _sqlite()), ("memory", MemorySaver())):
        s = saver
        assert s.get(RunConfig(thread_id="t")) is None
        cfg = s.put(RunConfig(thread_id="t"), values={"n": 5}, metadata={})
        snap = s.get(cfg)
        results[name] = {
            "miss": None,
            "hit_values": snap.values,
            "hit_id": snap.config.configurable["checkpoint_id"],
        }
    _assert_parity(results["sqlite"], results["memory"], path="get")


# ══════════════════════════════════════════════════════════════════
# D-24 · get_delta_channel_history 形状对拍（L-1 · 形状非值）
# ══════════════════════════════════════════════════════════════════


def test_d24_delta_history_shape_parity() -> None:
    results = {}
    for name, saver in (("sqlite", _sqlite()), ("memory", MemorySaver())):
        s = saver
        c1 = s.put(RunConfig(thread_id="t"), values={"n": 1}, metadata={})
        c2 = s.put(RunConfig(thread_id="t"), values={"n": 2}, metadata={})
        c3 = s.put(RunConfig(thread_id="t"), values={"n": 3}, metadata={})
        s.put_writes(c1, writes=[("ch", "a")], task_id="x")
        s.put_writes(c2, writes=[("ch", "b")], task_id="y")
        assert s.get_delta_channel_history(config=c3, channels=()) == {}
        history = s.get_delta_channel_history(config=c3, channels=("ch", "none"))
        results[name] = {
            ch: {
                "keys": sorted(entry.keys()),
                "writes_values": [w[2] for w in entry["writes"]],
            }
            for ch, entry in history.items()
        }
    _assert_parity(results["sqlite"], results["memory"], path="delta history")
    # L-1：写侧未接线 ⇒ seed 恒缺省（两侧均不出现 seed 键）
    assert results["sqlite"]["ch"]["keys"] == ["writes"]
    assert results["sqlite"]["ch"]["writes_values"] == ["a", "b"]  # 旧→新


# ══════════════════════════════════════════════════════════════════
# D-25 · with_allowlist（方法面同构 + 门禁 Sqlite 侧 · D-26 差异登记）
# ══════════════════════════════════════════════════════════════════


def test_d25_with_allowlist_method_face_parity() -> None:
    """方法面逐项同构：空清单 ⇒ ``self``；非空 ⇒ 不同对象（浅克隆）。"""
    for name, saver in (("sqlite", _sqlite()), ("memory", MemorySaver())):
        assert saver.with_allowlist(()) is saver
        clone = saver.with_allowlist([("freegraph.",)])
        assert clone is not saver


def test_d25_gate_sqlite_side_roundtrip() -> None:
    """门禁（仅 Sqlite 侧 · research D-26）：清单内往返相等；清单外显式失败。
    ⚠️ Memory 侧无序列化面（H-8 · D-26 登记差异 · MUST NOT 回改）。"""
    saver = _sqlite().with_allowlist([("freegraph.contracts._delta._DeltaSnapshot",)])
    payload = _DeltaSnapshot(value={"k": [1, 2]})
    cfg = saver.put(RunConfig(thread_id="t"), values={"d": payload}, metadata={})
    back = saver.get_tuple(cfg).snapshot.values["d"]
    assert back == payload
    plain = _sqlite()
    with pytest.raises(TypeError):
        plain.put(
            RunConfig(thread_id="t"), values={"d": _DeltaSnapshot(value=1)}, metadata={}
        )
    # Memory 侧对照：同载荷**成功**（无序列化面 · 差异登记 · 非缺陷）
    mem = MemorySaver().with_allowlist([("freegraph.",)])
    mc = mem.put(RunConfig(thread_id="t"), values={"d": payload}, metadata={})
    assert mem.get(mc).values["d"] == payload


# ══════════════════════════════════════════════════════════════════
# D-26 · finished 二元组 / 调度账本 JSON 往返（tuple/list 归一口径）
# ══════════════════════════════════════════════════════════════════


def test_d26_finished_payload_roundtrip_parity() -> None:
    """``(value, finished)`` / ``(seen, finished)`` 二元组经两后端存取后
    **归一投影相等**（Sqlite 侧 tuple → list · FR-111 口径写死）。"""
    results = {}
    for name, saver in (("sqlite", _sqlite()), ("memory", MemorySaver())):
        s = saver
        payload = {
            "last_value": ("v", True),  # (value, finished)
            "barrier": (("s1", "s2"), False),  # (seen, finished)
        }
        cfg = s.put(RunConfig(thread_id="t"), values=payload, metadata={})
        back = s.get(cfg).values
        results[name] = {
            "last_value": back["last_value"],
            "barrier": back["barrier"],
            "types": [type(back["last_value"]).__name__, type(back["barrier"]).__name__],
        }
    # 归一投影后逐项相等（主判据）
    for key in ("last_value", "barrier"):
        assert _normalize_for_parity(results["sqlite"][key]) == _normalize_for_parity(
            results["memory"][key]
        ), key
    # Sqlite 侧读回为 list（JSON 原生）· Memory 侧保持 tuple（既有口径）
    assert results["sqlite"]["types"] == ["list", "list"]
    assert results["memory"]["types"] == ["tuple", "tuple"]


def test_d26_scheduler_ledger_roundtrip_parity() -> None:
    """调度账本逐 key 相等（沿用 SC-004 口径 · MUST NOT 第二套版本口径）。"""
    results = {}
    for name, saver in (("sqlite", _sqlite()), ("memory", MemorySaver())):
        s = saver
        ledger = {
            "channel_versions": {"a": 3},
            "versions_seen": {"a": {"n": 2}},
            "node_versions": {"a": "v1"},
            "dynamic_edges": {},
            "fanout": {},
            "delta_channels": [],
        }
        cfg = s.put(
            RunConfig(thread_id="t"),
            values={},
            metadata={"scheduler": ledger},
        )
        tup = s.get_tuple(cfg)
        assert tup is not None
        results[name] = tup.scheduler
    assert _normalize_for_parity(results["sqlite"]) == _normalize_for_parity(
        results["memory"]
    )
    assert results["sqlite"]["channel_versions"] == {"a": 3}  # 逐 key 相等


# ══════════════════════════════════════════════════════════════════
# D-27 · _DeltaSnapshot 判别键往返（Sqlite 编码 · Memory 直存）
# ══════════════════════════════════════════════════════════════════


def test_d27_delta_snapshot_roundtrip_parity() -> None:
    payload = _DeltaSnapshot(value={"steps": [1, 2]})
    # Sqlite 侧：判别键编码 ⇒ 读回重建实例
    saver = _sqlite().with_allowlist([("freegraph.contracts._delta._DeltaSnapshot",)])
    cfg = saver.put(RunConfig(thread_id="t"), values={"d": payload}, metadata={})
    back = saver.get_tuple(cfg).snapshot.values["d"]
    assert isinstance(back, _DeltaSnapshot)
    assert back == payload
    # Memory 侧：原样存取（无序列化面）
    mem = MemorySaver()
    mc = mem.put(RunConfig(thread_id="t"), values={"d": payload}, metadata={})
    mback = mem.get(mc).values["d"]
    assert isinstance(mback, _DeltaSnapshot)
    # 两侧观察值归一投影相等（主判据）
    _assert_parity(back.value, mback.value, path="delta snapshot value")
    # 不进公开面（SC-107）
    import freegraph.contracts
    import freegraph.persistence

    assert "_DeltaSnapshot" not in freegraph.contracts.__all__
    assert "_DeltaSnapshot" not in freegraph.persistence.__all__