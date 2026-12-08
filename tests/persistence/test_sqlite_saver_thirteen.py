# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B15F1 增量（2026-12-08）· ``SqliteSaver`` **十三法真实现**行为套件。

规范性来源：``specs/b15f1-sqlite-saver-state-history/spec.md`` 增量节
（裁定 15…18 · FR-101…FR-113 · SC-101…SC-109）。语义母版 =
``MemorySaver``（``memory.py`` · 2026-12-07 已交付）——逐法同款（怪癖 / 失败信号 /
幂等），载体换成行 + 事务。

* 一、六法行为套件（T085 · SC-101…SC-105）；
* 二、门禁 + 事务失败注入 + 同进程并发（T086 · SC-106 / SC-109）。
"""

from __future__ import annotations

import dataclasses
import inspect
import sqlite3
import threading
from typing import Any

import pytest

from freegraph.contracts import Checkpointer, RunConfig
from freegraph.contracts._delta import _DeltaSnapshot
from freegraph.persistence import SqliteSaver

_THIRTEEN = (
    "config_specs",
    "get",
    "get_tuple",
    "list",
    "put",
    "put_writes",
    "delete_thread",
    "delete_for_runs",
    "copy_thread",
    "get_next_version",
    "prune",
    "get_delta_channel_history",
    "with_allowlist",
)


def _saver() -> SqliteSaver:
    return SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))


def _put(
    saver: SqliteSaver,
    thread: str,
    value: int,
    *,
    metadata: dict[str, Any] | None = None,
) -> Any:
    return saver.put(
        RunConfig(thread_id=thread),
        values={"n": value},
        metadata=metadata if metadata is not None else {},
    )


def _row_counts(saver: SqliteSaver) -> tuple[int, int]:
    cursor = saver.conn.cursor()
    try:
        checkpoints = cursor.execute("SELECT COUNT(*) FROM checkpoints").fetchone()[0]
        writes = cursor.execute("SELECT COUNT(*) FROM writes").fetchone()[0]
    finally:
        cursor.close()
    return int(checkpoints), int(writes)


def _thread_rows(saver: SqliteSaver, thread: str) -> tuple[int, int]:
    cursor = saver.conn.cursor()
    try:
        checkpoints = cursor.execute(
            "SELECT COUNT(*) FROM checkpoints WHERE thread_id=?", (thread,)
        ).fetchone()[0]
        writes = cursor.execute(
            "SELECT COUNT(*) FROM writes WHERE thread_id=?", (thread,)
        ).fetchone()[0]
    finally:
        cursor.close()
    return int(checkpoints), int(writes)


# ══════════════════════════════════════════════════════════════════
# 一、六法行为套件（T085 · SC-101…SC-105）
# ══════════════════════════════════════════════════════════════════


def test_no_not_implemented_stub_and_protocol_intact() -> None:
    """SC-101：源码文本零 ``NotImplementedError``；十三方法逐个可调用；
    ``isinstance`` 结构判定为真。"""
    source = inspect.getsource(inspect.getmodule(SqliteSaver))
    assert "NotImplementedError" not in source
    saver = _saver()
    assert isinstance(saver, Checkpointer)
    for name in _THIRTEEN:
        assert hasattr(type(saver), name), f"SqliteSaver MUST 有方法：{name}"
        assert callable(getattr(type(saver), name, None)) or name == "config_specs"
    assert saver.config_specs == []  # property 纪律（D-26 · 上游缺省同构）


def test_get_delegates_to_get_tuple() -> None:
    """FR-102 / SC-105：``get`` 委托 ``get_tuple`` ⇒ ``.snapshot`` / 未命中
    ``None``（不抛）· 甲档上游同构（基类 ``:250-258``）。"""
    saver = _saver()
    assert saver.get(RunConfig(thread_id="t")) is None
    c = _put(saver, "t", 7)
    snapshot = saver.get(c)
    assert snapshot is not None
    assert snapshot.values == {"n": 7}
    tup = saver.get_tuple(c)
    assert tup is not None and snapshot == tup.snapshot


def test_delete_for_runs_deletes_hit_rows_and_isolates() -> None:
    """FR-104 / SC-102：按 ``metadata["run_id"]`` 删全部快照行 + writes 行；
    隔离（其它 run / 线程不动）；幂等；``TypeError`` 失败信号。
    ⚠️ 能力面判据：运行期不写 ``run_id``（L-2 · B16F1）⇒ 手工构造验证。"""
    saver = _saver()
    c1 = _put(saver, "t1", 1, metadata={"run_id": "r1"})
    c2 = _put(saver, "t1", 2, metadata={"run_id": "r2"})
    _put(saver, "t2", 3, metadata={"run_id": "r1"})  # 其它线程同 run
    saver.put_writes(c2, writes=[("ch", "v")], task_id="a")
    saver.delete_for_runs(["r1"])
    left = sorted(t.snapshot.metadata.get("run_id") for t in saver.list(RunConfig(thread_id="t1")))
    assert left == ["r2"]
    # 其它线程的 r1 快照也被删（run 维度 = 跨线程）
    assert list(saver.list(RunConfig(thread_id="t2"))) == []
    # r1 的快照行 + writes 行删除；r2 快照行与其 writes 保留（隔离）
    assert _thread_rows(saver, "t1") == (1, 1)
    # r2 快照的 writes 行保留（隔离：只删命中 run 的行）
    tup = saver.get_tuple(c2)
    assert tup is not None and len(tup.pending_writes) == 1
    # 幂等：重复调用 / 空序列 / 无命中 ⇒ 无操作不抛
    assert saver.delete_for_runs(["r1"]) is None
    assert saver.delete_for_runs([]) is None
    assert saver.delete_for_runs(["no-such-run"]) is None
    # 失败信号（沿 B14F1 X-10 STRICTER）
    with pytest.raises(TypeError):
        saver.delete_for_runs("not-a-sequence")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        saver.delete_for_runs(["ok", 1])  # type: ignore[list-item]


def test_delete_for_runs_keeps_writes_of_surviving_snapshots() -> None:
    """SC-102 补强：存活快照（未命中 run）的 writes 行 MUST 保留。"""
    saver = _saver()
    c_r1 = _put(saver, "t", 1, metadata={"run_id": "r1"})
    c_r2 = _put(saver, "t", 2, metadata={"run_id": "r2"})
    saver.put_writes(c_r1, writes=[("ch", "a")], task_id="x")
    saver.put_writes(c_r2, writes=[("ch", "b")], task_id="y")
    saver.delete_for_runs(["r1"])
    tup = saver.get_tuple(c_r2)
    assert tup is not None
    assert [(tid, ch) for tid, ch, _v in tup.pending_writes] == [("y", "ch")]


def test_copy_thread_copies_full_chain_with_writes() -> None:
    """FR-105 / SC-103：完整父链（全部快照行 + writes 行）· 保留原 id 与父链
    指向 · 计数器独立（目标可续写不串扰）。"""
    saver = _saver()
    c1 = _put(saver, "src", 1)
    c2 = _put(saver, "src", 2)
    saver.put_writes(c2, writes=[("ch", "v")], task_id="a")
    saver.copy_thread("src", "dst")
    src_rows = list(saver.list(RunConfig(thread_id="src")))
    dst_rows = list(saver.list(RunConfig(thread_id="dst")))
    assert len(dst_rows) == len(src_rows) == 2
    # 原 checkpoint_id 保留
    assert {t.snapshot.config.configurable["checkpoint_id"] for t in dst_rows} == {
        t.snapshot.config.configurable["checkpoint_id"] for t in src_rows
    }
    # writes 行复制
    dst_tup = saver.get_tuple(c2)
    dst_copy = saver.get_tuple(
        RunConfig(thread_id="dst", configurable={"checkpoint_id": c2.configurable["checkpoint_id"]})
    )
    assert dst_copy is not None and len(dst_copy.pending_writes) == 1
    assert dst_tup is not None  # 源不受影响
    # 计数器独立：目标续写得到新 id（不覆盖 · 不串扰）
    new_cfg = _put(saver, "dst", 9)
    assert new_cfg.configurable["checkpoint_id"] not in {
        t.snapshot.config.configurable["checkpoint_id"] for t in src_rows
    }
    assert saver.get(new_cfg).values == {"n": 9}
    assert len(list(saver.list(RunConfig(thread_id="src")))) == 2  # 源不变


def test_copy_thread_same_thread_and_missing_source_are_noops() -> None:
    """SC-103：``source == target`` ⇒ 无操作（X-13 · 行数不变 · 不抛）；
    source 不存在 ⇒ 无操作（幂等）；非 ``str`` ⇒ ``TypeError``。"""
    saver = _saver()
    _put(saver, "t", 1)
    before = _thread_rows(saver, "t")
    assert saver.copy_thread("t", "t") is None
    assert _thread_rows(saver, "t") == before  # 快照数变化 == 0
    assert saver.copy_thread("nope", "other") is None  # 幂等
    assert _thread_rows(saver, "other") == (0, 0)
    with pytest.raises(TypeError):
        saver.copy_thread(None, "t")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        saver.copy_thread("t", 1)  # type: ignore[arg-type]


def test_prune_two_strategies_and_invalid_strategy() -> None:
    """FR-106 / SC-104：``keep_latest`` 每线程只留最新（含 writes）；
    ``delete`` 全删；非法 ``strategy`` ⇒ ``ValueError``（点名支持集）。"""
    saver = _saver()
    for i in (1, 2, 3):
        _put(saver, "t", i, metadata={"scheduler": {"delta_channels": []}})
    latest = _put(saver, "t", 4, metadata={"scheduler": {"delta_channels": []}})
    saver.put_writes(latest, writes=[("ch", "v")], task_id="a")
    saver.prune(["t"], strategy="keep_latest")
    rows = list(saver.list(RunConfig(thread_id="t")))
    assert len(rows) == 1
    assert rows[0].snapshot.values == {"n": 4}
    assert len(rows[0].pending_writes) == 1  # 最新快照的 writes 保留
    # delete 策略
    saver.prune(["t"], strategy="delete")
    assert list(saver.list(RunConfig(thread_id="t"))) == []
    # 非法 strategy
    with pytest.raises(ValueError, match="keep_latest"):
        saver.prune(["t"], strategy="bogus")
    # 未知线程 / 空序列 ⇒ 无操作（幂等）
    assert saver.prune(("no-such",)) is None
    assert saver.prune(()) is None
    with pytest.raises(TypeError):
        saver.prune("not-a-sequence")  # type: ignore[arg-type]


def test_prune_skips_threads_with_delta_channels_or_missing_key() -> None:
    """FR-107 / SC-104 / K-14：``delta_channels`` **非空**或**键缺席** ⇒ 该
    线程整体跳过（行数不变）；静默丢失事件 == 0。"""
    saver = _saver()
    # 线程 A：delta_channels 非空 ⇒ 跳过
    _put(saver, "a", 1, metadata={"scheduler": {"delta_channels": ["ch"]}})
    _put(saver, "a", 2, metadata={"scheduler": {"delta_channels": ["ch"]}})
    # 线程 B：键缺席（写侧未接线的现实形态 · L-3）⇒ 跳过
    _put(saver, "b", 1)
    _put(saver, "b", 2)
    before = (_thread_rows(saver, "a"), _thread_rows(saver, "b"))
    saver.prune(["a", "b"], strategy="keep_latest")
    assert (_thread_rows(saver, "a"), _thread_rows(saver, "b")) == before
    saver.prune(["a", "b"], strategy="delete")
    assert (_thread_rows(saver, "a"), _thread_rows(saver, "b")) == before
    # 对照：显式空键（明确未用）⇒ 可裁剪
    _put(saver, "c", 1, metadata={"scheduler": {"delta_channels": []}})
    _put(saver, "c", 2, metadata={"scheduler": {"delta_channels": []}})
    saver.prune(["c"], strategy="keep_latest")
    assert _thread_rows(saver, "c") == (1, 0)


def test_prune_leaves_no_dangling_writes() -> None:
    """FR-106 / SC-104：裁剪后 MUST NOT 留下「有快照无父链」的悬挂 writes 行
    （快照与其 writes 同删）。"""
    saver = _saver()
    for i in (1, 2, 3):
        c = _put(saver, "t", i, metadata={"scheduler": {"delta_channels": []}})
        saver.put_writes(c, writes=[("ch", i)], task_id=f"task-{i}")
    saver.prune(["t"], strategy="keep_latest")
    latest = next(iter(saver.list(RunConfig(thread_id="t"))))
    assert len(latest.pending_writes) == 1
    # 全库层面：writes 行数 == 存活快照的 writes 之和（无悬挂）
    total_writes = sum(len(t.pending_writes) for t in saver.list(RunConfig(thread_id="t")))
    assert total_writes == 1
    cursor = saver.conn.cursor()
    try:
        assert cursor.execute("SELECT COUNT(*) FROM writes").fetchone()[0] == 1
    finally:
        cursor.close()


def test_get_delta_channel_history_shape() -> None:
    """FR-108 / SC-105：``{writes, seed?}`` 形状 · ``writes`` 旧→新 · ``seed``
    缺省**不出现键**（非 ``None``）· 空 ``channels`` ⇒ ``{}``（L-1：写侧未接线
    ⇒ ``seed`` 恒缺省 · 只验形状）。"""
    saver = _saver()
    c1 = _put(saver, "t", 1)
    c2 = _put(saver, "t", 2)
    c3 = _put(saver, "t", 3)
    saver.put_writes(c1, writes=[("ch", "a")], task_id="x")
    saver.put_writes(c2, writes=[("ch", "b")], task_id="y")
    assert saver.get_delta_channel_history(config=c3, channels=()) == {}
    history = saver.get_delta_channel_history(config=c3, channels=("ch", "missing"))
    assert set(history) == {"ch", "missing"}
    ch_entry = history["ch"]
    assert "seed" not in ch_entry  # 缺省时不出现键（MUST NOT 写 None · L-1）
    # 父链走查（target 的**祖先**参与 · 旧→新 · 与 MemorySaver 母版同款）
    assert [w[2] for w in ch_entry["writes"]] == ["a", "b"]
    assert history["missing"]["writes"] == []
    # 指定中间快照 ⇒ 只走在路径上的祖先（c2 的祖先 = c1）
    mid = saver.get_delta_channel_history(config=c2, channels=("ch",))
    assert [w[2] for w in mid["ch"]["writes"]] == ["a"]


def test_with_allowlist_self_and_shallow_clone() -> None:
    """FR-109 / SC-106（方法面）：空清单 ⇒ ``self``（``is`` 同一）；非空 ⇒
    不同对象且 ``conn`` / 锁**共享**（浅克隆 · 上游 ``:750`` 同款）。"""
    saver = _saver()
    assert saver.with_allowlist(()) is saver
    clone = saver.with_allowlist([("freegraph.",)])
    assert clone is not saver
    assert clone.conn is saver.conn  # 存储句柄共享（浅克隆语义）
    assert clone._extra_allowlist == (("freegraph.",),)
    assert saver._extra_allowlist == ()  # 原实例不受影响


# ══════════════════════════════════════════════════════════════════
# 二、门禁 + 事务失败注入 + 同进程并发（T086 · SC-106 / SC-109）
# ══════════════════════════════════════════════════════════════════


@dataclasses.dataclass
class _Opaque:
    """清单外的不可 JSON 原生表达形态（门禁靶子）。"""

    x: int = 1


def test_gate_end_to_end_allowlist_then_roundtrip() -> None:
    """SC-106：携带清单的 saver ``put`` ``_DeltaSnapshot`` ⇒ 落盘 + 读回重建
    相等（往返相等率 100%）。"""
    saver = _saver().with_allowlist([("freegraph.contracts._delta._DeltaSnapshot",)])
    payload = _DeltaSnapshot(value={"steps": [1, 2, 3]})
    c = saver.put(RunConfig(thread_id="t"), values={"d": payload}, metadata={})
    back = saver.get_tuple(c).snapshot.values["d"]
    assert back == payload
    assert isinstance(back, _DeltaSnapshot)


def test_gate_rejects_outside_forms_with_zero_writes() -> None:
    """SC-106：清单外不可表达形态（任意 dataclass / 清单外 ``_DeltaSnapshot``）
    ⇒ ``TypeError`` 显式失败率 100% + **每表行数不变**（零写入）。"""
    saver = _saver()
    base = _put(saver, "t", 1)
    before = _row_counts(saver)
    for bad in ({"f": _Opaque()}, {"d": _DeltaSnapshot(value=1)}):
        with pytest.raises(TypeError):
            saver.put(RunConfig(thread_id="t"), values=bad, metadata={})
        assert _row_counts(saver) == before  # 零写入
    # 纯 JSON 集恒可序列化（不因清单收窄 · K-16）
    c = saver.put(RunConfig(thread_id="t"), values={"ok": {"a": [1, 2]}}, metadata={})
    assert saver.get(c).values == {"ok": {"a": [1, 2]}}
    assert _row_counts(saver)[0] == before[0] + 1


class _FailingCommitConnection:
    """事务失败注入靶：``commit()`` 抛 ⇒ 实现 MUST ``rollback``（零残留）。"""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def __getattr__(self, name: str) -> Any:
        return getattr(self._conn, name)

    def commit(self) -> None:
        raise sqlite3.OperationalError("injected commit failure")


@pytest.mark.parametrize("method", ["copy_thread", "prune", "delete_for_runs"])
def test_transaction_failure_rolls_back_without_residue(method: str) -> None:
    """SC-109 / FR-113：失败注入后**每表行数与调用前逐表相等**（无半成品 /
    无悬挂行）。"""
    real = _saver()
    # 预置数据（源线程 2 快照 + writes；prune 靶线程带显式空键）
    for i in (1, 2):
        c = _put(real, "src", i, metadata={"scheduler": {"delta_channels": []}})
        real.put_writes(c, writes=[("ch", i)], task_id=f"task-{i}")
    _put(real, "tgt", 9, metadata={"run_id": "r9"})
    before = _row_counts(real)
    failing = SqliteSaver(_FailingCommitConnection(real.conn))  # type: ignore[arg-type]
    with pytest.raises(sqlite3.OperationalError):
        if method == "copy_thread":
            failing.copy_thread("src", "dst")
        elif method == "prune":
            failing.prune(["src"], strategy="delete")
        else:
            failing.delete_for_runs(["r9"])
    assert _row_counts(real) == before  # 零残留（回滚生效）


def test_concurrent_copy_and_prune_same_process() -> None:
    """SC-109：两线程同时 ``copy_thread``（不同 target）与 ``prune`` ⇒ 不串扰
    （行数 / 父链断言 · 异常数 == 0）。"""
    saver = _saver()
    for i in range(1, 6):
        c = _put(saver, "src", i, metadata={"scheduler": {"delta_channels": []}})
        saver.put_writes(c, writes=[("ch", i)], task_id=f"task-{i}")
    errors: list[BaseException] = []

    def copy_worker(target: str) -> None:
        try:
            for _ in range(5):
                saver.copy_thread("src", target)
        except BaseException as exc:  # pragma: no cover - 失败路径
            errors.append(exc)

    def prune_worker() -> None:
        try:
            for _ in range(5):
                saver.copy_thread("src", "prune-target")
                saver.prune(["prune-target"], strategy="keep_latest")
        except BaseException as exc:  # pragma: no cover - 失败路径
            errors.append(exc)

    threads = [
        threading.Thread(target=copy_worker, args=("dstA",)),
        threading.Thread(target=copy_worker, args=("dstB",)),
        threading.Thread(target=prune_worker),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
        assert not t.is_alive()
    assert errors == []
    # src 完整（5 快照 + 5 writes）
    assert _thread_rows(saver, "src") == (5, 5)
    # dstA / dstB 各得完整父链（幂等复制 ⇒ 行数稳定）
    assert _thread_rows(saver, "dstA") == (5, 5)
    assert _thread_rows(saver, "dstB") == (5, 5)
    # prune-target：keep_latest ⇒ 恰 1 快照 + 其 writes
    checkpoints, writes = _thread_rows(saver, "prune-target")
    assert checkpoints == 1
    assert writes <= 1