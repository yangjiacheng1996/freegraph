# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B14F1 · L4 ``MemorySaver`` 协议 / 存储 / 查询 / 删除 / 并发。"""

from __future__ import annotations

import copy
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from freegraph.contracts import Checkpointer
from freegraph.contracts.types import RunConfig
from freegraph.persistence import (
    CheckpointTuple,
    InMemorySaver,
    MemorySaver,
)


def _cfg(thread_id: str = "t", checkpoint_id: str | None = None) -> RunConfig:
    configurable = {} if checkpoint_id is None else {"checkpoint_id": checkpoint_id}
    return RunConfig(thread_id=thread_id, configurable=configurable)


def _put(saver: MemorySaver, thread_id: str = "t", **metadata):
    return saver.put(
        _cfg(thread_id),
        values={"x": 1},
        metadata=metadata or {"next": ()},
    )


class _Uncopyable:
    def __deepcopy__(self, memo):
        raise RuntimeError("cannot deep copy")


# ── 协议 / 模块面 ───────────────────────────────────────────────────────


def test_memory_saver_satisfies_checkpointer_and_method_surface() -> None:
    saver = MemorySaver()
    assert isinstance(saver, Checkpointer)
    for name in (
        "get_tuple",
        "list",
        "put",
        "put_writes",
        "delete_thread",
        "delete_for_runs",
        "copy_thread",
        "get_next_version",
    ):
        assert callable(getattr(saver, name))
    assert InMemorySaver is MemorySaver


def test_delete_for_runs_and_copy_thread_are_implemented_in_v1() -> None:
    """B14F1 增量（2026-12-07 · **RED-18 拆分而不删** · 裁定 14 · X-09）：
    原判据「抛 ``NotImplementedError``」**作废** ⇒ 改为断言「两方法**成功返回
    ``None``** 且**幂等**」（SC-102 / SC-103）；完整行为套件见下方
    「乙档三法」节（T106）。
    """
    saver = MemorySaver()
    assert saver.delete_for_runs(["r"]) is None
    assert saver.copy_thread("a", "b") is None
    # 幂等（重复调用不抛）
    assert saver.delete_for_runs(["r"]) is None
    assert saver.copy_thread("a", "b") is None



def test_get_next_version_is_int_and_rejects_bool() -> None:
    saver = MemorySaver()
    assert saver.get_next_version(None) == 1
    assert saver.get_next_version(0) == 1
    assert saver.get_next_version(7) == 8
    with pytest.raises(TypeError):
        saver.get_next_version(True)
    with pytest.raises(TypeError):
        saver.get_next_version("1")


# ── put / get_tuple ─────────────────────────────────────────────────────


def test_put_builds_state_snapshot_and_parent_chain() -> None:
    saver = MemorySaver()
    first_cfg = saver.put(
        _cfg(),
        values={"x": 1},
        metadata={"next": ("a",), "tasks": (), "interrupts": ()},
    )
    second_cfg = saver.put(
        _cfg(),
        values={"x": 2},
        metadata={"next": (), "tasks": (), "interrupts": ()},
    )

    first = saver.get_tuple(first_cfg)
    second = saver.get_tuple(second_cfg)
    assert isinstance(first, CheckpointTuple)
    assert first is not None and second is not None
    assert first.snapshot.values == {"x": 1}
    assert first.snapshot.next == ("a",)
    assert first.snapshot.config.context is None
    assert first.snapshot.config.configurable["checkpoint_id"] == (
        first_cfg.configurable["checkpoint_id"]
    )
    assert first.snapshot.parent_config is None
    assert second.snapshot.parent_config == first.snapshot.config
    assert isinstance(second.snapshot.created_at, str)
    assert second.snapshot.metadata["next"] == ()


def test_put_rejects_non_mappings_and_missing_thread_id() -> None:
    saver = MemorySaver()
    with pytest.raises(ValueError):
        saver.put(RunConfig(), values={}, metadata={})
    with pytest.raises(TypeError):
        saver.put(_cfg(), values=[], metadata={})  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        saver.put(_cfg(), values={}, metadata=[])  # type: ignore[arg-type]


def test_put_is_atomic_on_deepcopy_failure() -> None:
    saver = MemorySaver()
    with pytest.raises(RuntimeError):
        saver.put(
            _cfg(),
            values={"x": _Uncopyable()},
            metadata={"next": ()},
        )
    assert list(saver.list(_cfg())) == []


def test_get_tuple_three_states_and_missing_thread_id() -> None:
    saver = MemorySaver()
    assert saver.get_tuple(_cfg()) is None
    cfg = _put(saver)
    assert saver.get_tuple(_cfg("t", "999")) is None
    assert saver.get_tuple(cfg) is not None
    with pytest.raises(ValueError):
        saver.get_tuple(RunConfig())


def test_get_tuple_and_list_return_defensive_copies() -> None:
    saver = MemorySaver()
    cfg = saver.put(
        _cfg(),
        values={"x": {"nested": 1}},
        metadata={"next": (), "scheduler": {"channel_versions": {"x": 1}}},
    )
    saver.put_writes(cfg, writes=[("x", {"nested": 2})], task_id="n")

    first = saver.get_tuple(cfg)
    assert first is not None
    first.snapshot.values["x"]["nested"] = 99
    first.pending_writes[0][2]["nested"] = 99
    first.scheduler["channel_versions"]["x"] = 99

    second = saver.get_tuple(cfg)
    assert second is not None
    assert second.snapshot.values["x"]["nested"] == 1
    assert second.pending_writes[0][2]["nested"] == 2
    assert second.scheduler["channel_versions"]["x"] == 1


def test_metadata_is_deep_copied_on_put() -> None:
    saver = MemorySaver()
    metadata = {"next": (), "scheduler": {"channel_versions": {"x": 1}}}
    cfg = saver.put(_cfg(), values={"x": 1}, metadata=metadata)
    metadata["scheduler"]["channel_versions"]["x"] = 99
    stored = saver.get_tuple(cfg)
    assert stored is not None
    assert stored.scheduler["channel_versions"]["x"] == 1


# ── put_writes ─────────────────────────────────────────────────────────


def test_put_writes_keeps_snapshot_values_unchanged() -> None:
    saver = MemorySaver()
    cfg = saver.put(_cfg(), values={"x": 1}, metadata={"next": ()})
    saver.put_writes(cfg, writes=[("x", 2)], task_id="n", task_path="n")
    stored = saver.get_tuple(cfg)
    assert stored is not None
    assert stored.snapshot.values == {"x": 1}
    assert stored.pending_writes == (("n", "x", 2),)


def test_put_writes_dedup_normal_and_reserved_channels() -> None:
    saver = MemorySaver()
    cfg = saver.put(_cfg(), values={}, metadata={"next": ()})
    saver.put_writes(cfg, writes=[("x", 1)], task_id="n")
    saver.put_writes(cfg, writes=[("x", 2)], task_id="n")
    saver.put_writes(
        cfg,
        writes=[("__interrupt__", ("p1",)), ("__interrupt__", ("p2",))],
        task_id="n",
    )
    stored = saver.get_tuple(cfg)
    assert stored is not None
    assert ("n", "x", 1) in stored.pending_writes
    assert ("n", "x", 2) not in stored.pending_writes
    assert ("n", "__interrupt__", ("p2",)) in stored.pending_writes
    assert ("n", "__interrupt__", ("p1",)) not in stored.pending_writes


def test_put_writes_keeps_distinct_normal_indices_and_sorts() -> None:
    saver = MemorySaver()
    cfg = saver.put(_cfg(), values={}, metadata={"next": ()})
    saver.put_writes(
        cfg,
        writes=[("a", 1), ("b", 2)],
        task_id="z",
        task_path="b",
    )
    saver.put_writes(cfg, writes=[("c", 3)], task_id="a", task_path="a")
    stored = saver.get_tuple(cfg)
    assert stored is not None
    assert stored.pending_writes == (
        ("a", "c", 3),
        ("z", "a", 1),
        ("z", "b", 2),
    )


def test_put_writes_failure_signals() -> None:
    saver = MemorySaver()
    cfg = saver.put(_cfg(), values={}, metadata={"next": ()})
    with pytest.raises(ValueError):
        saver.put_writes(RunConfig(), writes=[], task_id="n")
    with pytest.raises(KeyError):
        saver.put_writes(_cfg(), writes=[], task_id="n")
    with pytest.raises(ValueError):
        saver.put_writes(_cfg("t", "999"), writes=[], task_id="n")
    with pytest.raises(TypeError):
        saver.put_writes(cfg, writes=[], task_id=1)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        saver.put_writes(cfg, writes=[], task_id="")
    with pytest.raises(TypeError):
        saver.put_writes(cfg, writes=[(1, "x")], task_id="n")  # type: ignore[list-item]
    saver.put_writes(cfg, writes=[], task_id="n")
    stored = saver.get_tuple(cfg)
    assert stored is not None and stored.pending_writes == ()


# ── list ───────────────────────────────────────────────────────────────


def test_list_filter_before_limit_and_order() -> None:
    saver = MemorySaver()
    first = saver.put(_cfg(), values={"x": 1}, metadata={"kind": "a"})
    second = saver.put(_cfg(), values={"x": 2}, metadata={"kind": "b"})
    third = saver.put(_cfg(), values={"x": 3}, metadata={"kind": "a"})
    ids = [item.snapshot.config.configurable["checkpoint_id"] for item in saver.list(_cfg())]
    assert ids == [
        third.configurable["checkpoint_id"],
        second.configurable["checkpoint_id"],
        first.configurable["checkpoint_id"],
    ]

    filtered = list(saver.list(_cfg(), filter={"kind": "a"}))
    assert [item.snapshot.values["x"] for item in filtered] == [3, 1]
    before = _cfg("t", second.configurable["checkpoint_id"])
    assert [item.snapshot.values["x"] for item in saver.list(_cfg(), before=before)] == [1]
    assert list(saver.list(_cfg(), limit=2))[0].snapshot.values["x"] == 3
    assert list(saver.list(_cfg(), limit=0)) == []
    assert list(saver.list(_cfg(), limit=-1)) == []


def test_list_none_uses_thread_insertion_order() -> None:
    saver = MemorySaver()
    saver.put(_cfg("thread-b"), values={"x": 1}, metadata={"next": ()})
    saver.put(_cfg("thread-a"), values={"x": 2}, metadata={"next": ()})
    items = list(saver.list(None))
    assert [item.snapshot.config.thread_id for item in items] == [
        "thread-b",
        "thread-a",
    ]


def test_list_and_get_tuple_require_thread_id_but_list_none_is_legal() -> None:
    saver = MemorySaver()
    with pytest.raises(ValueError):
        list(saver.list(RunConfig()))
    assert list(saver.list(None)) == []
    with pytest.raises(ValueError):
        saver.get_tuple(RunConfig())


# ── delete / isolation / concurrency ───────────────────────────────────


def test_delete_thread_is_idempotent_and_isolated() -> None:
    saver = MemorySaver()
    saver.put(_cfg("thread-1"), values={"x": 1}, metadata={"next": ()})
    saver.put(_cfg("thread-2"), values={"x": 2}, metadata={"next": ()})
    saver.delete_thread("thread-1")
    saver.delete_thread("thread-1")
    assert list(saver.list(_cfg("thread-1"))) == []
    assert list(saver.list(_cfg("thread-2")))[0].snapshot.values == {"x": 2}
    with pytest.raises(TypeError):
        saver.delete_thread(1)  # type: ignore[arg-type]


def test_delete_thread_then_recreate_starts_at_one() -> None:
    saver = MemorySaver()
    saver.put(_cfg("t"), values={}, metadata={"next": ()})
    saver.put(_cfg("t"), values={}, metadata={"next": ()})
    saver.delete_thread("t")
    cfg = saver.put(_cfg("t"), values={}, metadata={"next": ()})
    assert cfg.configurable["checkpoint_id"] == "0" * 31 + "1"


def test_two_threads_are_isolated() -> None:
    saver = MemorySaver()
    cfg1 = saver.put(_cfg("thread-1"), values={"x": 1}, metadata={"next": ()})
    cfg2 = saver.put(_cfg("thread-2"), values={"x": 2}, metadata={"next": ()})
    saver.put_writes(cfg1, writes=[("x", 10)], task_id="n")
    saver.put_writes(cfg2, writes=[("x", 20)], task_id="n")
    first = saver.get_tuple(cfg1)
    second = saver.get_tuple(cfg2)
    assert first is not None and second is not None
    assert first.snapshot.values == {"x": 1}
    assert second.snapshot.values == {"x": 2}
    assert first.pending_writes == (("n", "x", 10),)
    assert second.pending_writes == (("n", "x", 20),)


def test_concurrent_puts_on_same_thread_are_serialized() -> None:
    saver = MemorySaver()

    def write(index: int) -> None:
        saver.put(
            _cfg("t"),
            values={"x": index},
            metadata={"next": (), "index": index},
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(write, range(40)))

    items = list(saver.list(_cfg("t")))
    assert len(items) == 40
    ids = [item.snapshot.config.configurable["checkpoint_id"] for item in items]
    assert len(set(ids)) == 40
    assert ids == sorted(ids, reverse=True)


# ── on_checkpoint ──────────────────────────────────────────────────────


def test_on_checkpoint_called_once_per_successful_put_with_deep_copy() -> None:
    seen = []

    def callback(snapshot) -> None:
        snapshot.values["x"] = 999
        seen.append(snapshot)

    saver = MemorySaver(on_checkpoint=callback)
    cfg = saver.put(_cfg(), values={"x": 1}, metadata={"next": ()})
    assert len(seen) == 1
    stored = saver.get_tuple(cfg)
    assert stored is not None and stored.snapshot.values["x"] == 1


def test_on_checkpoint_exception_is_swallowed_and_put_succeeds() -> None:
    def callback(snapshot) -> None:
        raise RuntimeError("observer failed")

    saver = MemorySaver(on_checkpoint=callback)
    cfg = saver.put(_cfg(), values={"x": 1}, metadata={"next": ()})
    assert saver.get_tuple(cfg) is not None


def test_on_checkpoint_may_reenter_saver_without_deadlock() -> None:
    saver: MemorySaver | None = None
    observed = []

    def callback(snapshot) -> None:
        assert saver is not None
        observed.append(saver.get_tuple(_cfg()).snapshot.values)

    saver = MemorySaver(on_checkpoint=callback)
    saver.put(_cfg(), values={"x": 1}, metadata={"next": ()})
    assert observed == [{"x": 1}]


def test_on_checkpoint_must_be_callable_or_none() -> None:
    with pytest.raises(TypeError):
        MemorySaver(on_checkpoint=1)  # type: ignore[arg-type]
    MemorySaver(on_checkpoint=None)


def test_scheduler_is_json_serializable() -> None:
    saver = MemorySaver()
    cfg = saver.put(
        _cfg(),
        values={},
        metadata={"next": (), "scheduler": {"channel_versions": {"x": 1}}},
    )
    stored = saver.get_tuple(cfg)
    assert stored is not None
    json.dumps(stored.scheduler)


# ── 2026-12-07 增量 · 甲档三法（T102 · 裁定 14 · 上游同构 · SC-101/105/106）──


def test_get_three_states() -> None:
    """``get`` 三态：命中 ⇒ ``StateSnapshot`` / 未命中 ⇒ ``None`` 不抛 /
    缺 ``thread_id`` ⇒ ``ValueError``（沿用 ``get_tuple`` 口径 · FR-102）。"""
    saver = MemorySaver()
    cfg = _cfg("t-get")
    # 未命中 ⇒ None（不抛）
    assert saver.get(cfg) is None
    # 命中 ⇒ StateSnapshot（8 字段载体）
    returned = _put(saver, "t-get")
    snapshot = saver.get(returned)
    assert snapshot is not None
    assert snapshot.values == {"x": 1}
    assert len(snapshot.__dataclass_fields__) == 8
    # 缺 thread_id ⇒ ValueError（与 get_tuple 同口径）
    with pytest.raises(ValueError):
        saver.get(RunConfig())


def test_config_specs_is_empty_list_and_isinstance_holds() -> None:
    """``config_specs == []``（上游缺省同构 · 缺省即真实现 · FR-103）且
    ``isinstance(MemorySaver(), Checkpointer) is True``（getter 不炸）。"""
    saver = MemorySaver()
    assert saver.config_specs == []
    assert isinstance(saver, Checkpointer) is True


def test_get_delta_channel_history_empty_channels() -> None:
    """空 ``channels`` ⇒ ``{}``（上游同款早退 · FR-108）。"""
    saver = MemorySaver()
    assert saver.get_delta_channel_history(config=_cfg("t-dh"), channels=()) == {}


def _delta_chain(saver: MemorySaver, thread_id: str = "t-dh2") -> dict[str, str]:
    """构造链 id1 → id2 → id3（无 seed 值）并返回 id 映射。"""
    id1 = saver.put(_cfg(thread_id), values={}, metadata={"next": ()})
    id1 = id1.configurable["checkpoint_id"]
    id2 = saver.put(
        _cfg(thread_id, checkpoint_id=id1), values={}, metadata={"next": ()}
    )
    id2 = id2.configurable["checkpoint_id"]
    id3 = saver.put(
        _cfg(thread_id, checkpoint_id=id2), values={}, metadata={"next": ()}
    )
    id3 = id3.configurable["checkpoint_id"]
    return {"id1": id1, "id2": id2, "id3": id3}


def test_get_delta_channel_history_writes_old_to_new_no_seed_key() -> None:
    """``writes`` **旧→新**；``seed`` 缺省时**不出现该键**（不是 ``None`` ·
    FR-108 · SC-105 · 当前限制 L-1：写侧未接线前 seed 恒缺省）。"""
    saver = MemorySaver()
    ids = _delta_chain(saver)
    saver.put_writes(
        _cfg("t-dh2", checkpoint_id=ids["id1"]),
        writes=[("c", "w1")],
        task_id="n1",
        task_path="n1",
    )
    saver.put_writes(
        _cfg("t-dh2", checkpoint_id=ids["id2"]),
        writes=[("c", "w2")],
        task_id="n2",
        task_path="n2",
    )
    result = saver.get_delta_channel_history(
        config=_cfg("t-dh2", checkpoint_id=ids["id3"]), channels=["c"]
    )
    assert set(result) == {"c"}
    entry = result["c"]
    assert "seed" not in entry, "seed 缺省时 MUST NOT 出现该键（MUST NOT 写 None）"
    assert entry["writes"] == [
        ("n1", "c", "w1"),
        ("n2", "c", "w2"),
    ], "writes MUST 旧→新"


def test_get_delta_channel_history_seed_and_own_writes() -> None:
    """``seed`` 仅在命中最近有值祖先时出现；**seed 祖先自身的 writes 参与收集**
    （上游 ``memory/__init__.py:161-166`` 同款 · FR-108）。

    ⚠️ 走查从**目标的父链**开始（上游同款）：目标自身的 pending writes
    **不**属于祖先历史、不参与收集。
    """
    saver = MemorySaver()
    id1 = saver.put(_cfg("t-dh3"), values={"c": "v0"}, metadata={})
    id1 = id1.configurable["checkpoint_id"]
    id2 = saver.put(
        _cfg("t-dh3", checkpoint_id=id1), values={}, metadata={}
    )
    id2 = id2.configurable["checkpoint_id"]
    # seed 祖先 = id1（最近有值祖先）——它**自己的** writes 必须被收集
    saver.put_writes(
        _cfg("t-dh3", checkpoint_id=id1),
        writes=[("c", "w1")],
        task_id="n1",
        task_path="n1",
    )
    # 目标自身的 writes 不属于祖先历史（走查不访问目标本身）
    saver.put_writes(
        _cfg("t-dh3", checkpoint_id=id2),
        writes=[("c", "w-self")],
        task_id="n-self",
        task_path="n-self",
    )
    result = saver.get_delta_channel_history(
        config=_cfg("t-dh3", checkpoint_id=id2), channels=["c"]
    )
    entry = result["c"]
    assert entry["seed"] == "v0", "seed = 最近有值祖先（id1）的 values['c']"
    assert entry["writes"] == [("n1", "c", "w1")], (
        "seed 祖先（id1）自身的 writes MUST 参与收集；目标自身的不参与"
    )


def test_get_delta_channel_history_fork_only_on_path() -> None:
    """分叉线程只有**在路径上**的祖先参与（走 ``parent_config`` 非
    ``list(before=)`` · 每祖先只访问一次 · FR-108）。"""
    saver = MemorySaver()
    ids = _delta_chain(saver, "t-dh4")
    # 分叉：从 id1 另拉一条支路 idB（不在 id3 的父链上）
    idb = saver.put(
        _cfg("t-dh4", checkpoint_id=ids["id1"]), values={}, metadata={}
    )
    idb = idb.configurable["checkpoint_id"]
    saver.put_writes(
        _cfg("t-dh4", checkpoint_id=idb),
        writes=[("c", "w-branch")],
        task_id="nb",
        task_path="nb",
    )
    saver.put_writes(
        _cfg("t-dh4", checkpoint_id=ids["id2"]),
        writes=[("c", "w2")],
        task_id="n2",
        task_path="n2",
    )
    result = saver.get_delta_channel_history(
        config=_cfg("t-dh4", checkpoint_id=ids["id3"]), channels=["c"]
    )
    values = [w[2] for w in result["c"]["writes"]]
    assert "w-branch" not in values, "分分支路写入 MUST NOT 参与（不在父链路径上）"
    assert values == ["w2"]


def test_with_allowlist_self_and_shallow_clone() -> None:
    """``with_allowlist``：空清单 ⇒ ``self``（``is`` 同一对象）；非空 ⇒
    **不同对象**且存储容器**共享**（浅克隆语义照抄上游 · FR-109 · SC-106 ·
    当前限制 L-2：只交付方法面 · MUST NOT 制造假效果）。"""
    saver = MemorySaver()
    assert saver.with_allowlist(()) is saver
    cfg = _cfg("t-wa")
    saver.put(cfg, values={"x": 1}, metadata={})
    clone = saver.with_allowlist([("x",)])
    assert clone is not saver
    # 浅克隆 ⇒ 共享底层存储容器：clone 可见原实例已写入的数据
    found = clone.get(cfg)
    assert found is not None and found.values == {"x": 1}


# ── 2026-12-07 增量 · 乙档三法（T106 · 裁定 14 · 自研 · SC-102/103/104）──


def test_delete_for_runs_removes_only_matching_run() -> None:
    """``delete_for_runs`` 只删 ``metadata["run_id"]`` 命中的快照 + 空入参幂等
    + 其它 run / 线程不变（FR-104 · SC-102 · L-4：手工构造 metadata）。"""
    saver = MemorySaver()
    saver.put(_cfg("t-dr"), values={"x": 1}, metadata={"run_id": "r1"})
    saver.put(_cfg("t-dr"), values={"x": 2}, metadata={"run_id": "r2"})
    saver.put(_cfg("t-other"), values={"x": 3}, metadata={"run_id": "r9"})
    # 空入参幂等
    assert saver.delete_for_runs([]) is None
    assert len(list(saver.list(_cfg("t-dr")))) == 2
    saver.delete_for_runs(["r1"])
    remaining = list(saver.list(_cfg("t-dr")))
    assert len(remaining) == 1
    assert remaining[0].snapshot.metadata["run_id"] == "r2"
    # 其它线程不变
    assert len(list(saver.list(_cfg("t-other")))) == 1
    # 无命中 ⇒ 无操作
    assert saver.delete_for_runs(["no-such-run"]) is None
    assert len(list(saver.list(_cfg("t-dr")))) == 1


def test_delete_for_runs_rejects_bad_input() -> None:
    """X-10 · STRICTER：``run_ids`` 非序列 / 元素非 ``str`` ⇒ ``TypeError``。"""
    saver = MemorySaver()
    with pytest.raises(TypeError):
        saver.delete_for_runs("r1")  # str 不是合法 run_ids 序列
    with pytest.raises(TypeError):
        saver.delete_for_runs([1])


def test_copy_thread_full_parent_chain() -> None:
    """``copy_thread`` 复制**完整父链**（全部快照 + pending writes · 保留原
    id 与父链指向 · FR-105 · SC-103）。"""
    saver = MemorySaver()
    ids = _delta_chain(saver, "t-cs")
    saver.put_writes(
        _cfg("t-cs", checkpoint_id=ids["id2"]),
        writes=[("c", "w2")],
        task_id="n2",
        task_path="n2",
    )
    saver.copy_thread("t-cs", "t-cd")
    source_ids = {
        t.snapshot.config.configurable["checkpoint_id"]
        for t in saver.list(_cfg("t-cs"))
    }
    target_ids = {
        t.snapshot.config.configurable["checkpoint_id"]
        for t in saver.list(_cfg("t-cd"))
    }
    assert source_ids == target_ids == set(ids.values())
    # 父链逐环相等
    for tid in ("t-cs", "t-cd"):
        chain = {
            t.snapshot.config.configurable["checkpoint_id"]: (
                t.snapshot.parent_config.configurable["checkpoint_id"]
                if t.snapshot.parent_config is not None
                else None
            )
            for t in saver.list(_cfg(tid))
        }
        assert chain[ids["id1"]] is None
        assert chain[ids["id2"]] == ids["id1"]
        assert chain[ids["id3"]] == ids["id2"]
    # pending writes 逐项相等
    src = saver.get_tuple(_cfg("t-cs", checkpoint_id=ids["id2"]))
    dst = saver.get_tuple(_cfg("t-cd", checkpoint_id=ids["id2"]))
    assert src is not None and dst is not None
    assert dst.pending_writes == src.pending_writes == (("n2", "c", "w2"),)
    # 幂等：source 不存在 ⇒ 无操作
    assert saver.copy_thread("no-such", "t-x") is None


def test_copy_thread_same_thread_is_noop() -> None:
    """X-13 · freegraph 自创语义：``source == target`` ⇒ **无操作**
    （快照数变化 == 0 · 不抛 · MUST NOT 字面自复制）。"""
    saver = MemorySaver()
    _delta_chain(saver, "t-same")
    before = len(list(saver.list(_cfg("t-same"))))
    assert saver.copy_thread("t-same", "t-same") is None
    assert len(list(saver.list(_cfg("t-same")))) == before


def test_copy_thread_counter_independent() -> None:
    """复制后 ``source`` / ``target`` 仍可继续写入而**不串扰、不覆盖**
    （target 计数器独立初始化 ≥ 已复制最大 id + 1 · FR-105）。

    ⚠️ checkpoint id 是**每线程**顺位（X-01 · 每线程独立计数器）⇒ 两线程
    出现**同值** id 是合法语义、不构成冲突；判据是「各自追加成功 + 原链
    完好 + 互不可见」。
    """
    saver = MemorySaver()
    _delta_chain(saver, "t-ci-src")
    saver.copy_thread("t-ci-src", "t-ci-dst")
    new_src = saver.put(_cfg("t-ci-src"), values={"x": "s"}, metadata={})
    new_dst = saver.put(_cfg("t-ci-dst"), values={"x": "d"}, metadata={})
    src_id = new_src.configurable["checkpoint_id"]
    dst_id = new_dst.configurable["checkpoint_id"]
    # 各自追加成功（原 3 条 + 新 1 条）、且**不覆盖**已复制的快照
    assert len(list(saver.list(_cfg("t-ci-src")))) == 4
    assert len(list(saver.list(_cfg("t-ci-dst")))) == 4
    # 新快照落在各自线程、值正确（互不串扰）
    assert saver.get_tuple(_cfg("t-ci-src", checkpoint_id=src_id)).snapshot.values == {"x": "s"}
    assert saver.get_tuple(_cfg("t-ci-dst", checkpoint_id=dst_id)).snapshot.values == {"x": "d"}
    # 最新快照 = 各自的新写入（latest_id 正确推进）
    latest_src = next(iter(saver.list(_cfg("t-ci-src"))))
    latest_dst = next(iter(saver.list(_cfg("t-ci-dst"))))
    assert latest_src.snapshot.values == {"x": "s"}
    assert latest_dst.snapshot.values == {"x": "d"}


def test_copy_thread_rejects_bad_input() -> None:
    """X-10：非 ``str`` 参数 ⇒ ``TypeError``。"""
    saver = MemorySaver()
    with pytest.raises(TypeError):
        saver.copy_thread(None, "b")
    with pytest.raises(TypeError):
        saver.copy_thread("a", 1)


def _prune_thread(saver: MemorySaver, thread_id: str, *, delta: object = None) -> None:
    """构造 3 快照线程；``delta`` 非 None 时给每个快照的 scheduler 加该键。"""
    prev = None
    for i in range(3):
        metadata = {"next": ()}
        if delta is not None:
            metadata["scheduler"] = {"delta_channels": delta}
        cfg = _cfg(thread_id) if prev is None else _cfg(thread_id, checkpoint_id=prev)
        returned = saver.put(cfg, values={"i": i}, metadata=metadata)
        prev = returned.configurable["checkpoint_id"]


def test_prune_strategies_and_conservative_default() -> None:
    """``prune`` 两策略 + **保守缺省**（``delta_channels`` 键缺席 ⇒ 跳过该
    线程 · K-11 安全底线 · FR-106 / FR-107 · SC-104）。"""
    saver = MemorySaver()
    # 线程 A：键缺席 ⇒ 跳过（keep_latest 也不动）
    _prune_thread(saver, "t-absent")
    saver.prune(["t-absent"], strategy="keep_latest")
    assert len(list(saver.list(_cfg("t-absent")))) == 3, "键缺席 ⇒ 整体跳过（MUST NOT 静默裁剪）"
    # 线程 B：delta_channels 非空 ⇒ 跳过
    _prune_thread(saver, "t-delta", delta=["ch1"])
    saver.prune(["t-delta"], strategy="keep_latest")
    assert len(list(saver.list(_cfg("t-delta")))) == 3, "delta_channels 非空 ⇒ 跳过"
    # 线程 C：delta_channels 为空集合 ⇒ 明确未用 ⇒ keep_latest 生效
    _prune_thread(saver, "t-clear", delta=[])
    saver.prune(["t-clear"], strategy="keep_latest")
    kept = list(saver.list(_cfg("t-clear")))
    assert len(kept) == 1, "键在且为空 ⇒ keep_latest 只留最新"
    # 线程 D：delete 策略 ⇒ 全删
    _prune_thread(saver, "t-del", delta=[])
    saver.prune(["t-del"], strategy="delete")
    assert len(list(saver.list(_cfg("t-del")))) == 0
    # 未知线程 ⇒ 无操作
    assert saver.prune(("no-such",)) is None


def test_prune_rejects_bad_strategy_and_input() -> None:
    """X-10 · STRICTER：非法 ``strategy`` ⇒ ``ValueError``（点名支持集）；
    ``thread_ids`` 非序列 / 元素非 ``str`` ⇒ ``TypeError``。"""
    saver = MemorySaver()
    with pytest.raises(ValueError, match="keep_latest"):
        saver.prune(["t"], strategy="keep_oldest")
    with pytest.raises(TypeError):
        saver.prune("t")
    with pytest.raises(TypeError):
        saver.prune([1])


def test_prune_keep_latest_leaves_no_dangling_writes() -> None:
    """原子性（FR-031 口径）：``keep_latest`` 后 MUST NOT 留下「有快照无父链」
    的悬挂写入（悬挂写入数 == 0 · SC-104）。"""
    saver = MemorySaver()
    _prune_thread(saver, "t-dw", delta=[])
    # 给每个快照都写一笔 pending write
    for tup in list(saver.list(_cfg("t-dw"))):
        cp_id = tup.snapshot.config.configurable["checkpoint_id"]
        saver.put_writes(
            _cfg("t-dw", checkpoint_id=cp_id),
            writes=[("c", f"w-{cp_id}")],
            task_id="n",
            task_path="n",
        )
    saver.prune(["t-dw"], strategy="keep_latest")
    # B27F1 · T017（拆分而不删）：_threads 键 = (thread_id, checkpoint_ns)
    # —— 原 ``saver._threads["t-dw"]``；根维度 = ``""``（判据不变）。
    store = saver._threads[("t-dw", "")]
    dangling = set(store.writes) - set(store.snapshots)
    assert dangling == set(), f"悬挂写入（有写入无快照）：{dangling}"
    # 最新快照及其写入完好
    latest = next(iter(saver.list(_cfg("t-dw"))))
    assert latest.pending_writes, "最新快照的 pending writes MUST 保留"
