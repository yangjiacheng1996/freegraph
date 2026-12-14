# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B27F1 · FR-029 DeltaChannel 写侧红测试（T042 · **先红** · TDD · Q6 = A）。

**判据权威**：``contracts/subgraph-runtime-contract.md`` I-11 ·
data-model §1.8（实体表）· 上游母版（``_loop.py:1111-1124/1154-1155`` 增量
规则 · ``_checkpoint.py:50-71`` 双触发谓词 · :180-201 blob 写位）。

⚠️ TDD：T043/T044 落地前必红。
"""

from __future__ import annotations

from typing import Any

import pytest

from freegraph.contracts._delta import _DeltaSnapshot
from freegraph.persistence import MemorySaver
from freegraph.runtime import GraphSpec, NodeSpec, SchedulerState, run_graph
from freegraph.runtime.optional_channels import (
    DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT,
    DeltaChannel,
    delta_channels_to_snapshot,
)

_START = "__start__"


def _reducer(base: Any, writes: Any) -> list:
    """批式归约（上游 ``delta.py:181-183`` 形态）：base + 展开各写入。"""
    out = list(base or [])
    for item in writes or []:
        if isinstance(item, (list, tuple)):
            out.extend(item)
        else:
            out.append(item)
    return out


def _delta_spec(freq: int = 2, seq: tuple[str, ...] = ("a1", "a2", "a3")) -> GraphSpec:
    """链式图：每节点写 ``{"d": ["x"]}``（freq=2 ⇒ 第 2 轮触发快照）。"""
    channels: dict[str, Any] = {"d": DeltaChannel("d", list, _reducer, snapshot_frequency=freq)}
    nodes: dict[str, NodeSpec] = {}
    for name in seq:
        nodes[name] = NodeSpec(
            subscribes=(),
            run=(lambda n: (lambda state: {"d": ["x"]})(name)),
        )
    # L2 GraphSpec 约定：终态 = 无出边（无 END 边 · V-2 校验）
    edges: dict[Any, tuple[str, ...]] = {_START: (seq[0],)}
    for src, dst in zip(seq, seq[1:]):
        edges[src] = (dst,)
    return GraphSpec(channels=channels, nodes=nodes, edges=edges)


# ── ① 触发常量（源码内置 · 零 env）────────────────────────────────────


def test_delta_max_supersteps_constant_builtin() -> None:
    """I-11：``DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT`` = **5000 源码内置常量**
    （上游 getenv 不照抄 · 零 env 红线 · ``recursion_limit=10007`` 先例同款）。"""
    assert DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT == 5000
    assert isinstance(DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT, int)


def test_snapshot_predicate_dual_trigger() -> None:
    """I-11：双触发谓词（纯函数）—— ``updates >= snapshot_frequency``
    **或** ``supersteps >= 5000``；不可用通道不触发。"""
    ch = DeltaChannel("d", list, _reducer, snapshot_frequency=3)
    ch.update([["x"]])  # 置为有值（is_available）
    empty = DeltaChannel("e", list, _reducer, snapshot_frequency=3)  # 无值
    channels = {"d": ch, "e": empty}
    # updates 触发
    assert delta_channels_to_snapshot(channels, {"d": (3, 1)}) == {"d"}
    assert delta_channels_to_snapshot(channels, {"d": (2, 1)}) == set()
    # supersteps 触发
    assert delta_channels_to_snapshot(
        channels, {"d": (0, DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT)}
    ) == {"d"}
    # 无值通道不触发
    assert delta_channels_to_snapshot(channels, {"e": (99, 99)}) == set()


# ── ② 端到端：blob 落位 + 计数器账本 + 快照后归零 ─────────────────────


def test_delta_blob_lands_and_counters_track() -> None:
    """I-11 / FR-029：双触发 ⇒ blob 落位 ``_DeltaSnapshot(value)`` ·
    计数器 s 恒 +1 / u 仅写入轮 +1 · 快照后归零（上游 :1154-1155 同款）。"""
    saver = MemorySaver()
    spec = _delta_spec(freq=2)
    result = run_graph(spec, {}, checkpointer=saver, config={"thread_id": "t-delta"})
    assert result is not None

    # 逐快照检查（put_initial 之后每轮一张）
    tuples = list(saver.list(_cfg("t-delta")))
    assert tuples, "应有快照"
    blob_found = False
    for tup in tuples:
        values = tup.snapshot.values
        if "d" in values and isinstance(values["d"], _DeltaSnapshot):
            blob_found = True
            # blob 值 = 快照时刻的通道累积值（freq=2 ⇒ 第 2 轮 ⇒ ["x","x"]）
            assert values["d"].value == ["x", "x"]
    assert blob_found, "应有一张快照携带 _DeltaSnapshot blob"

    # 账本键（prune 读侧对位 · F-11 additive）
    latest = tuples[0]
    scheduler = latest.scheduler
    assert scheduler.get("delta_channels") == ["d"], (
        f"账本键应恒在（含空）: {scheduler.get('delta_channels')!r}"
    )


def _cfg(thread: str):
    from freegraph.contracts.types import RunConfig

    return RunConfig(thread_id=thread)


def test_delta_counters_zero_after_snapshot() -> None:
    """计数器增量规则：快照轮后归零 ⇒ 后续快照的 ``delta_counters``
    重新从 0 起算（s 恒 +1 · u 仅写入轮）。"""
    saver = MemorySaver()
    spec = _delta_spec(freq=2, seq=("a1", "a2", "a3", "a4"))
    run_graph(spec, {}, checkpointer=saver, config={"thread_id": "t-zero"})
    tuples = list(saver.list(_cfg("t-zero")))
    # 快照按 id 倒序 ⇒ 反转 = 时间序
    chronological = list(reversed(tuples))
    counter_seen: list[dict] = []
    for tup in chronological:
        sched = tup.scheduler
        counter_seen.append(dict(sched.get("delta_counters") or {}))
    # 时间序快照 = [C0 初始（账本空）, C1 轮1, C2 轮2（快照轮·归零）,
    #              C3 轮3, C4 轮4（快照轮·归零）]
    assert counter_seen[0] == {}, counter_seen  # C0：尚无轮次
    assert counter_seen[1].get("d") == [1, 1], counter_seen  # C1：s=1,u=1
    assert "d" not in counter_seen[2], counter_seen  # C2：快照后归零
    assert counter_seen[3].get("d") == [1, 1], counter_seen  # C3：重新起算


# ── ③ seed 真实可读（b14f1 第二轮 Q4 生效条件兑现）────────────────────


def test_delta_seed_truly_readable() -> None:
    """I-11 生效判据：``get_delta_channel_history`` 的 seed 从恒缺省变
    **真实可读**（= 快照 blob · b14f1 第二轮 Q4 兑现）。"""
    saver = MemorySaver()
    spec = _delta_spec(freq=2)
    run_graph(spec, {}, checkpointer=saver, config={"thread_id": "t-seed"})
    history = saver.get_delta_channel_history(
        config=_cfg("t-seed"), channels=["d"]
    )
    assert "d" in history
    assert "seed" in history["d"], (
        f"seed 应真实可读（blob 命中最近有值祖先）: {history['d']}"
    )
    assert isinstance(history["d"]["seed"], _DeltaSnapshot)


# ── ④ 计数器 serde 往返（2 元 list · Sqlite 通道）──────────────────────


def test_delta_counters_serde_roundtrip() -> None:
    """data-model §1.8：计数器 ``dict[通道, (u, s)]`` 经 metadata 通用通道
    持久化 ⇒ 编码 = tuple→list · 解码 = list 原样（消费侧归一 2 元 tuple）。"""
    import sqlite3

    from freegraph.persistence import _json
    from freegraph.persistence.sqlite import SqliteSaver

    metadata = {
        "next": (),
        "scheduler": {
            "delta_counters": {"d": [2, 5]},
            "delta_channels": ["d"],
        },
    }
    raw = _json.encode_metadata(metadata)
    back = _json.decode_metadata(raw)
    assert back["scheduler"]["delta_counters"] == {"d": [2, 5]}
    assert back["scheduler"]["delta_channels"] == ["d"]

    # Sqlite 全链往返（仅 metadata 计数器 · 无 blob ⇒ 不触门禁）
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    saver = SqliteSaver(conn)
    state = SchedulerState()
    state.delta_counters["d"] = (2, 5)
    written = saver.put(
        _cfg("t-serde"),
        values={"d": ["x"]},
        metadata={"next": (), "scheduler": state.to_checkpoint()},
    )
    found = saver.get_tuple(_cfg("t-serde"))
    assert found is not None
    assert found.scheduler.get("delta_counters") == {"d": [2, 5]}
    assert found.scheduler.get("delta_channels") == ["d"]


# ── ⑤ prune 跳过判定生效（T044 · 读侧零改动）──────────────────────────


def test_prune_skips_delta_thread() -> None:
    """F-11 / T044：``metadata["scheduler"]["delta_channels"]`` 非空 ⇒
    ``prune`` **跳过**该线程（保守缺省生效 · 读侧零改动）。"""
    saver = MemorySaver()
    spec = _delta_spec(freq=2)
    run_graph(spec, {}, checkpointer=saver, config={"thread_id": "t-prune-d"})
    before = len(list(saver.list(_cfg("t-prune-d"))))
    saver.prune(["t-prune-d"], strategy="keep_latest")
    after = len(list(saver.list(_cfg("t-prune-d"))))
    assert after == before, "delta 线程应被 prune 跳过"


def test_prune_proceeds_non_delta_thread() -> None:
    """F-11 反面：无 delta 通道的线程 ⇒ 账本键在位且为空 ⇒ verdict False
    ⇒ prune **照常执行**（判定机制激活的完整判据）。"""
    saver = MemorySaver()

    def a(state: dict) -> dict:
        return {"d": ["x"]}

    spec = GraphSpec(
        channels={"d": _plain_last_value()},
        nodes={"a": NodeSpec(subscribes=(), run=a)},
        edges={_START: ("a",)},
    )
    run_graph(spec, {}, checkpointer=saver, config={"thread_id": "t-prune-n"})
    saver.prune(["t-prune-n"], strategy="keep_latest")
    # keep_latest ⇒ 恰余 1 张（判定 False ⇒ 执行）
    remaining = list(saver.list(_cfg("t-prune-n")))
    assert len(remaining) == 1


def _plain_last_value():
    from freegraph.runtime.channel import LastValue

    return LastValue("d", list)
