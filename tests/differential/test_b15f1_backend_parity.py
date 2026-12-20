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

# ══════════════════════════════════════════════════════════════════
# 2026-12-20 B15F1 增量 · 通用 duck-typed 序列化差分（D-31…D-33 · SC-114…SC-119）
# ══════════════════════════════════════════════════════════════════


class _Money:
    """零依赖鸭子替身（to_jsonable / from_jsonable · 不 import pydantic）。"""

    def __init__(self, cents: int = 0) -> None:
        self.cents = cents

    def to_jsonable(self) -> dict[str, Any]:
        return {"cents": self.cents}

    @classmethod
    def from_jsonable(cls, data: dict[str, Any]) -> "_Money":
        return cls(data["cents"])

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Money) and other.cents == self.cents


def _reg_saver() -> SqliteSaver:
    from freegraph.persistence import TypeCodec

    return _sqlite().with_registered_types([TypeCodec(_Money)])


# ── D-31 · 已登记类型往返（sync / async 一致 · Memory 已知跨后端差异）──────


def test_d31_registered_roundtrip_parity() -> None:
    """D-31 · 已登记类型经 Sqlite（sync）往返 ⇒ isinstance + 相等。"""
    saver = _reg_saver()
    cfg = saver.put(RunConfig(thread_id="d31"), values={"m": _Money(199)}, metadata={})
    back = saver.get_tuple(cfg).snapshot.values["m"]
    assert isinstance(back, _Money) and back == _Money(199)
    _assert_parity(back.cents, _Money(199).cents, path="d31 cents")


def test_d31_sync_async_parity() -> None:
    """D-31 · AsyncSqliteSaver 与 SqliteSaver 同一登记表往返一致（SC-119）。"""
    import asyncio

    from freegraph.persistence import AsyncSqliteSaver, TypeCodec

    sync = _reg_saver()
    asaver = AsyncSqliteSaver(sqlite3.connect(":memory:", check_same_thread=False)).with_registered_types(
        [TypeCodec(_Money)]
    )

    async def run() -> Any:
        cfg = await asaver.aput(RunConfig(thread_id="d31a"), values={"m": _Money(7)}, metadata={})
        return await asaver.aget_tuple(cfg)

    got = asyncio.run(run())
    assert got.snapshot.values["m"] == _Money(7)
    assert isinstance(got.snapshot.values["m"], _Money)
    # sync 侧同款
    scfg = sync.put(RunConfig(thread_id="d31s"), values={"m": _Money(7)}, metadata={})
    assert sync.get_tuple(scfg).snapshot.values["m"] == got.snapshot.values["m"]


def test_d31_memory_backend_known_diff() -> None:
    """D-31 · MemorySaver 仍 deepcopy（无需登记即可存）= 已知跨后端差异（沿 D-25 口径）。"""
    mem = MemorySaver()
    # Memory 侧无登记入口（H-8 零改动）⇒ 直接存 _Money（deepcopy 原样）
    cfg = mem.put(RunConfig(thread_id="d31m"), values={"m": _Money(3)}, metadata={})
    back = mem.get(cfg).values["m"]
    assert isinstance(back, _Money) and back == _Money(3)
    # Sqlite 侧**必须登记**才能存（受控序列化）⇒ 未登记 TypeError（已知跨后端差异）
    plain = _sqlite()
    with pytest.raises(TypeError):
        plain.put(RunConfig(thread_id="d31x"), values={"m": _Money(3)}, metadata={})


def test_d31_readside_unregistered_explicit_failure() -> None:
    """D-31 · 读侧未登记 ⇒ 显式 ValueError（L-5 · 不静默返回 dict）。"""
    import tempfile
    from pathlib import Path

    writer = _reg_saver()
    cfg = writer.put(RunConfig(thread_id="d31r"), values={"m": _Money(9)}, metadata={})
    raw = writer.conn.execute(
        "SELECT state_values FROM checkpoints WHERE thread_id='d31r'"
    ).fetchone()[0]
    from freegraph.persistence import _json

    reader = _sqlite()  # 未登记
    with pytest.raises(ValueError):
        _json.decode_values(raw)


def test_d31_cross_process_registered_roundtrip() -> None:
    """D-31 · 跨进程：子进程登记同 type_id 后读回（SC-119 · 沿 acceptance V4 手法）。

    缺省 ``type_id`` = ``module.qualname`` ⇒ 跨进程需**显式 ``type_id``** 稳定标识
    （L-6 · 受控反序列化：读侧登记表的 ``type_id`` 必须与写侧一致）。
    """
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    from freegraph.persistence import TypeCodec

    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "d31.db")
        saver = SqliteSaver(
            __import__("sqlite3").connect(db, check_same_thread=False)
        ).with_registered_types([TypeCodec(_Money, type_id="parity.money.v1")])
        saver.put(RunConfig(thread_id="d31cp"), values={"m": _Money(11)}, metadata={})
        saver.conn.close()
        script = (
            "import sqlite3\n"
            "from freegraph.persistence import SqliteSaver, TypeCodec\n"
            "from freegraph.contracts import RunConfig\n"
            "class _Money:\n"
            "    def __init__(self, c=0): self.cents = c\n"
            "    def to_jsonable(self): return {'cents': self.cents}\n"
            "    @classmethod\n"
            "    def from_jsonable(cls, d): return cls(d['cents'])\n"
            f"s = SqliteSaver(sqlite3.connect({db!r}, check_same_thread=False))\n"
            "s = s.with_registered_types([TypeCodec(_Money, type_id='parity.money.v1')])\n"
            "v = s.get_tuple(RunConfig(thread_id='d31cp')).snapshot.values['m']\n"
            "print(type(v).__name__, v.cents)\n"
        )
        completed = subprocess.run(
            [sys.executable, "-c", script], capture_output=True, text=True, check=False
        )
        assert completed.returncode == 0, completed.stderr
        assert completed.stdout.strip().endswith("_Money 11"), completed.stdout


# ── D-32 · 嵌套载荷 + 既有编码不变 ──────────────────────────────────────


def test_d32_nested_payloads_roundtrip() -> None:
    """D-32 · Interrupt.value / PregelTask.result 嵌套已登记载荷往返（裁定 22）。"""
    from freegraph.contracts.types import Interrupt, PregelTask

    saver = _reg_saver()
    interrupt = Interrupt(value=_Money(5), id="i1")
    task = PregelTask(
        id="t1", name="n", path=("n",), error=None, interrupts=(), state=None, result=_Money(7)
    )
    cfg = saver.put(
        RunConfig(thread_id="d32"),
        values={},
        metadata={"next": (), "interrupts": (interrupt,), "tasks": (task,)},
    )
    got = saver.get_tuple(cfg)
    # Interrupt.value 嵌套载荷重建
    assert len(got.snapshot.interrupts) == 1
    assert isinstance(got.snapshot.interrupts[0].value, _Money)
    assert got.snapshot.interrupts[0].value == _Money(5)
    assert got.snapshot.interrupts[0].id == "i1"
    # PregelTask.result 嵌套载荷重建
    assert len(got.snapshot.tasks) == 1
    assert isinstance(got.snapshot.tasks[0].result, _Money)
    assert got.snapshot.tasks[0].result == _Money(7)


def test_d32_existing_encodings_unchanged() -> None:
    """D-32 · 既有 _DeltaSnapshot / Interrupt / 纯 JSON 编码逐字不变（FR-119）。"""
    # _DeltaSnapshot 判别键编码（allowlist 通道 · 裁定 17 不变）
    payload = _DeltaSnapshot(value={"steps": [1, 2]})
    saver = _sqlite().with_allowlist([("freegraph.contracts._delta._DeltaSnapshot",)])
    cfg = saver.put(RunConfig(thread_id="d32d"), values={"d": payload}, metadata={})
    back = saver.get_tuple(cfg).snapshot.values["d"]
    assert isinstance(back, _DeltaSnapshot) and back == payload
    # 纯 JSON 不受影响
    plain = _sqlite()
    pcfg = plain.put(RunConfig(thread_id="d32p"), values={"n": 1, "t": (1, 2)}, metadata={"k": "v"})
    pgot = plain.get_tuple(pcfg)
    assert pgot.snapshot.values == {"n": 1, "t": [1, 2]}
    assert pgot.snapshot.metadata["k"] == "v"


# ── D-33 · 层 ③ 上游 serde 参照（缺席即 skip · MUST NOT pip · 假 SAME == 0）──


def test_d33_upstream_serde_reference() -> None:
    """D-33 · 上游 JsonPlusSerializer / dumps_typed 行为面参照（P-31 / P-32）。

    上游 ``langgraph-checkpoint-sqlite`` **未安装**（uv 缓存只读 · MUST NOT pip）⇒
    ``importorskip`` 缺席即 skip（非失败）。锚点（``JsonPlusSerializer`` · msgpack 基 ·
    sqlite ``__init__.py:387-445`` ``dumps_typed``）已在 spec §0 / P-11 / P-31 锁定；
    freegraph 侧为**自研标准库 JSON 判别包装 + 显式登记**⇒ 判词 ``DIFF``（X-10）·
    **MUST NOT** 记假 SAME。
    """
    pytest.importorskip("langgraph.checkpoint.sqlite")
    # 若上游可用：核对 serde 锚点（JsonPlusSerializer · dumps_typed）与 spec P-11 一致。
    # 本环境缺席 ⇒ 上行 skip；判词 DIFF（X-10）由 spec P-31 / P-32 承载（非本断言）。
