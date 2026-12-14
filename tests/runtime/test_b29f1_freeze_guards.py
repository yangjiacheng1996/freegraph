# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · 冻结面负向守卫（T003 · FR-011 / I-20 / data-model §4）。

**恒绿守卫**（断言「现状不变」· 实现前后均绿 · B28F1 RED-3 同款口径）——
本文件**不在**先红清单；任何一项转红 = 冻结面被破（MUST 停下走承接/追认流程，
MUST NOT 顺手改断言）。

覆盖项（tasks T003 枚举）：

* F-7 · ``freegraph.runtime.__all__`` == 32 且集合逐字不变；
* F-8 · 门面 ``freegraph.graph.__all__`` == 10 逐字不变；
* F-6 · ``TimeoutPolicy`` 三字段形状 + ``coerce`` 行为抽样；
* F-4 · ``Send.timeout`` 字段形状 + 可哈希 + 构造期 coerce；
* F-5 · B18F1 payload 键集 == 14 键（``build_trace_payload`` 实测口径）；
* F-9 · ``NodeSpec`` 前两位置参数 ``(subscribes, run)`` 顺序不变；
* F-11 · B28F1 defer 门行为抽样（静默后恰好一次）；
* F-12 · ``SchedulerState.to_checkpoint`` 键集 == 5 键 + JSON 可序列化；
* F-1 · B7F1 轮原子性抽样（无策略图失败轮不落回 · 前轮保持）。

G2 纪律：涉 ``freegraph.runtime`` / ``freegraph.graph`` 导入的守卫落
``tests/runtime/``（B28F1 T003 迁移先例）。
"""

from __future__ import annotations

import inspect
import json
from datetime import timedelta
from typing import Annotated, TypedDict

import operator

import pytest

import freegraph.contracts as contracts
import freegraph.graph as facade
import freegraph.runtime as runtime
from freegraph.contracts import Send, TimeoutPolicy
from freegraph.persistence import MemorySaver
from freegraph.runtime import NodeSpec, SchedulerState
from freegraph.runtime._span_hook import build_trace_payload
from freegraph.runtime.superstep import TaskTraceMeta

# ── F-7 · runtime.__all__ == 32 且集合逐字不变 ─────────────────────────────

_RUNTIME_FROZEN_32 = frozenset(
    {
        "AnyValue",
        "BinaryOperatorAggregate",
        "Channel",
        "ChannelSpec",
        "DeltaChannel",
        "EmptyChannelError",
        "EphemeralValue",
        "GraphSpec",
        "InterruptError",
        "InterruptResult",
        "InvalidChannelUpdateError",
        "InvalidSchemaError",
        "InvalidUpdateValueError",
        "LastValue",
        "LastValueAfterFinish",
        "NamedBarrierValue",
        "NamedBarrierValueAfterFinish",
        "NodeSpec",
        "Overwrite",
        "SchedulerState",
        "SchemaSpec",
        "SuperStepResult",
        "Topic",
        "UntrackedValue",
        "build_channel",
        "build_channels",
        "local_read",
        "parse_state_schema",
        "read_channels",
        "run_graph",
        "run_super_step",
        "run_super_steps",
    }
)


def test_f7_runtime_all_frozen_at_32() -> None:
    assert len(runtime.__all__) == 32
    assert frozenset(runtime.__all__) == _RUNTIME_FROZEN_32


# ── F-8 · 门面 == 10 逐字不变 ───────────────────────────────────────────────

_FACADE_FROZEN_10 = frozenset(
    {
        "StateGraph",
        "START",
        "END",
        "Send",
        "interrupt",
        "Command",
        "RunConfig",
        "get_stream_writer",
        "MessagesState",
        "add_messages",
        # ⚠️ 2026-12-13 B31F1 增量基线更新：+get_store（门面 10 → 11 ·
        # Q4 代决 + 追认 X-03 · 只增不删 · 变量名为历史标签）
        "get_store",
    }
)


def test_f8_facade_all_frozen_at_10() -> None:
    # ⚠️ 2026-12-13 B31F1 增量基线更新：10 → 11（+get_store · 函数名为历史标签）
    assert len(facade.__all__) == 11
    assert frozenset(facade.__all__) == _FACADE_FROZEN_10


# ── F-6 · TimeoutPolicy 载体形状 + coerce 抽样 ─────────────────────────────


def test_f6_timeout_policy_shape_and_coerce() -> None:
    fields = [f.name for f in __import__("dataclasses").fields(TimeoutPolicy)]
    assert fields == ["run_timeout", "idle_timeout", "refresh_on"]
    p = TimeoutPolicy()
    assert p.run_timeout is None and p.idle_timeout is None and p.refresh_on == "auto"
    # coerce 行为抽样（B1F1 冻结口径）
    assert TimeoutPolicy.coerce(5) == TimeoutPolicy(run_timeout=5.0)
    assert TimeoutPolicy.coerce(timedelta(seconds=2)) == TimeoutPolicy(run_timeout=2.0)
    assert TimeoutPolicy.coerce(None) is None
    with pytest.raises(ValueError, match="must be greater than 0"):
        TimeoutPolicy.coerce(0)
    # 构造期不校验（冻结口径）⇒ 非法 refresh_on 的拒绝发生在 coerce
    with pytest.raises(ValueError, match="refresh_on"):
        TimeoutPolicy.coerce(
            TimeoutPolicy(run_timeout=1, refresh_on="bogus")  # type: ignore[arg-type]
        )


# ── F-4 · Send.timeout 字段形状（B11F1 冻结） ──────────────────────────────


def test_f4_send_timeout_shape() -> None:
    s = Send("n", ("a", 1))  # arg 用可哈希形态（__hash__ = hash((node, arg, timeout))）
    assert s.node == "n" and s.timeout is None
    assert hash(s) == hash(Send("n", ("a", 1)))  # 可哈希（B1F1 撤销 Y-03 后）
    with pytest.raises(ValueError, match="must be greater than 0"):
        Send("n", {}, timeout=-1)  # 构造期 coerce（B1F1 口径）


# ── F-5 · B18F1 payload 键集 == 14 键（实测口径） ──────────────────────────


def test_f5_trace_payload_keyset() -> None:
    meta = TaskTraceMeta(
        node="n",
        task_key="n",
        superstep=0,
        triggers=((),),
        concurrency_group=(),
        barrier_groups=(),
    )

    class _Start:
        id = "s"
        run_id = "r"
        thread_id = "t"
        checkpoint_id = "c"

    payload = build_trace_payload(meta, _Start(), {"x": 1}, {"y": 2}, None)  # type: ignore[arg-type]
    assert list(payload) == [
        "span_id",
        "task_id",
        "run_id",
        "thread_id",
        "checkpoint_id",
        "node",
        "superstep",
        "triggers",
        "concurrency_group",
        "barrier_groups",
        "input_state",
        "output_state",
        "error",
        "fanout",
    ]


# ── F-9 · NodeSpec 前两位置参数不变（加性字段读法） ────────────────────────


def test_f9_node_spec_positional_signature() -> None:
    params = list(inspect.signature(NodeSpec).parameters)
    assert params[:2] == ["subscribes", "run"]
    sig = inspect.signature(NodeSpec)
    assert sig.parameters["subscribes"].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    assert sig.parameters["run"].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    # B29F1 读法：既有新增字段（defer 及 B29F1 六字段）MUST 带缺省（判据只可更严）
    for name in params[2:]:
        assert sig.parameters[name].default is not inspect.Parameter.empty, name


# ── F-11 · B28F1 defer 门行为抽样 ──────────────────────────────────────────


class _DeferState(TypedDict):
    log: Annotated[list, operator.add]


def test_f11_defer_gate_sampling() -> None:
    events: list[str] = []

    def a(s: _DeferState) -> dict:
        events.append("a")
        return {"log": ["a"]}

    def d(s: _DeferState) -> dict:
        events.append("d")
        return {}

    b = facade.StateGraph(_DeferState)
    b.add_node("a", a)
    b.add_node("d", d, defer=True)
    b.add_edge(facade.START, "a")
    b.add_edge("a", "d")
    b.compile().invoke({"log": []})
    assert events == ["a", "d"]  # defer 节点 = 静默后恰好一次（B28F1 口径）


# ── F-12 · SchedulerState.to_checkpoint 键集 + JSON 可序列化 ───────────────


def test_f12_scheduler_checkpoint_keys() -> None:
    state = SchedulerState()
    payload = state.to_checkpoint()
    # ⚠️ 2026-12-15 B27F1 增量基线更新：+``delta_channels``（**additive 键** ·
    # FR-029 · F-11 · prune 读侧对位 —— 账本键**恒在**（空表 ⇒ verdict False ⇒
    # prune 放行）· spec b27f1-subgraph T043/T044 · 既有 5 键零改动）
    assert set(payload) == {
        "versions_seen",
        "channel_versions",
        "node_versions",
        "dynamic_edges",
        "fanout",
        "delta_channels",
    }
    json.dumps(payload)  # 纯数据 · JSON 可序列化（C19 ③）


# ── F-1 · B7F1 轮原子性抽样（无策略图失败轮不落回） ────────────────────────


class _AtomicState(TypedDict):
    log: Annotated[list, operator.add]


def test_f1_round_atomicity_sampling() -> None:
    def a(s: _AtomicState) -> dict:
        return {"log": ["a"]}

    def bad(s: _AtomicState) -> dict:
        raise RuntimeError("boom")

    b = facade.StateGraph(_AtomicState)
    b.add_node("a", a)
    b.add_node("bad", bad)
    b.add_edge(facade.START, "a")
    b.add_edge("a", "bad")
    saver = MemorySaver()
    app = b.compile(checkpointer=saver)
    config = {"configurable": {"thread_id": "t-atomic"}}
    with pytest.raises(RuntimeError, match="boom"):
        app.invoke({"log": []}, config)
    snap = app.get_state(config)
    # 失败轮一个都不落回 · 前轮（a）保持（B7F1 §5.4 口径）
    assert snap.values.get("log") == ["a"]
