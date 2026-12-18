# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B27F1 · 冻结面负向守卫（F-1…F-12 · data-model §5 · WP-0 先行 · **恒绿**）。

**落点纪律**（plan 登记项 6 · b28f1 实施轮教训先例）：``tests/contracts/**``
受 G2 内部 import 档约束（MUST NOT import ``freegraph`` 顶层 / runtime / graph）
⇒ 本文件的冻结面守卫落 ``tests/runtime/``（判据零变化）。

**恒绿语义**（B28F1 RED-3 口径）：实现前后均绿 —— 守卫只断言「冻结面**不变**」；
本 feature 的**唯一**计数变更 = F-3（``contracts.__all__`` 49 → 50 · T035 带追认
同批翻转 · 拆分而不删）。

**判据权威**：``specs/b27f1-subgraph/data-model.md`` §5（F-1…F-12）·
``contracts/subgraph-runtime-contract.md``（I-1…I-13）。
"""

from __future__ import annotations

import dataclasses
import inspect
import sqlite3
from typing import Any

import pytest

import freegraph.contracts as contracts
import freegraph.graph as graph_facade
import freegraph.runtime as runtime_pkg
from freegraph.contracts.errors import FreegraphError
from freegraph.contracts.graph import Edge, Graph, Node
from freegraph.contracts.types import Command, Send
from freegraph.persistence._types import CheckpointTuple

# ── F-1 · runtime.__all__ == 32 且集合逐字不变（_ns.py 私有模块不导出）──

_FROZEN_RUNTIME_ALL = frozenset(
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


def test_f1_runtime_all_frozen() -> None:
    """F-1：``runtime.__all__`` 长度 == 32 且集合逐字不变。"""
    assert len(runtime_pkg.__all__) == 32
    assert frozenset(runtime_pkg.__all__) == _FROZEN_RUNTIME_ALL


# ── F-2 · 门面 __all__ == 11 逐字（零新导出符号）──────────────────────

_FROZEN_FACADE_ALL = [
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
    "get_store",
]


def test_f2_facade_all_frozen() -> None:
    """F-2：门面 ``freegraph.graph.__all__`` == 11 逐字（子图能力全部经既有面表达）。"""
    assert graph_facade.__all__ == _FROZEN_FACADE_ALL


# ── F-3 · contracts.__all__ 计数（唯一计数变更面 · 49 → 50 @ T035）──


def test_f3_contracts_all_count() -> None:
    """F-3：``contracts.__all__`` 计数（⚠️ B27F1 唯一计数变更 = 本项）。

    **拆分而不删**：原断言 49（B31F1 时点）；T035（+``ParentCommand`` · 追认
    逐条列明）**已同批翻转**为 50（2026-12-15 · 本 feature 落地）⇒ 判据
    保持「计数**恰等**」（只可更严）。
    """
    assert len(contracts.__all__) == 52  # ⚠️ 2026-12-18 B30F1 增量：50 → 52（+AsyncGraphRunStream / NodeCancelledError） · 2026-12-15 B27F1：49 → 50（+ParentCommand）
    assert "ParentCommand" in contracts.__all__  # T035 后恒在


# ── F-4 · CheckpointTuple 恰 3 公开字段（ns 住 snapshot.config）──────


def test_f4_checkpoint_tuple_three_fields() -> None:
    """F-4：``CheckpointTuple`` 恰 3 公开字段（B14F1 冻结 · 零改动）。"""
    fields = tuple(CheckpointTuple.__annotations__.keys())
    assert fields == ("snapshot", "pending_writes", "scheduler")


# ── F-5 · Graph / Node / Edge schema 逐字（xray 用显式构造 · 零 schema 变更）──


def test_f5_graph_model_schema_frozen() -> None:
    """F-5：``Graph`` / ``Node`` / ``Edge`` 字段集逐字（B2F1/B22F1 冻结）。"""
    assert tuple(f.name for f in dataclasses.fields(Graph)) == ("nodes", "edges")
    assert tuple(f.name for f in dataclasses.fields(Node)) == (
        "id",
        "name",
        "metadata",
    )
    assert tuple(f.name for f in dataclasses.fields(Edge)) == (
        "source",
        "target",
        "data",
        "conditional",
    )


# ── F-6 · B8F2 (ns, 四键信封) 元组形状 + root ns=()（形状零破）────────


def _tiny_compiled() -> Any:
    from typing_extensions import TypedDict

    class S(TypedDict):
        x: int

    builder = graph_facade.StateGraph(S)
    builder.add_node("a", lambda s: {"x": s["x"] + 1})
    builder.add_edge(graph_facade.START, "a")
    builder.add_edge("a", graph_facade.END)
    return builder.compile()


def test_f6_b8f2_tuple_shape_and_root_ns() -> None:
    """F-6：``subgraphs=True`` ⇒ ``(ns, 四键信封)`` 二元组 · 根 ``ns=()``。

    **形状零破**（ns 常量 ⇒ 真实值只换值不换形 · T013 后根事件仍 ``()``）。
    """
    compiled = _tiny_compiled()
    events = list(compiled.stream({"x": 0}, subgraphs=True))
    assert events, "subgraphs=True 应产出事件"
    for event in events:
        assert isinstance(event, tuple) and len(event) == 2
        ns, envelope = event
        assert ns == (), "根图命名空间应为空元组（root 语义保持）"
        assert set(envelope) == {
            "stream_mode",
            "payload",
            "run_id",
            "thread_id",
        }, "信封应恰为 v1 四键"


def test_f6b_v2_envelope_keys() -> None:
    """F-6 姊妹：v2 统一信封键集（``ns`` 键在位 · 值换真实值不换键）。"""
    compiled = _tiny_compiled()
    events = list(compiled.stream({"x": 0}, version="v2"))
    assert events
    for envelope in events:
        assert "ns" in envelope
        assert envelope["ns"] == ()


# ── F-7 · _resolve_run_checkpointer 四分支判词（B7F2 已签 · 一字不改）──


def test_f7_resolve_run_checkpointer_four_branches() -> None:
    """F-7：四分支顺序与判词逐字（① False 最优先 > ② config 覆盖 >
    ③ 根图 True ⇒ RuntimeError > ④ 透传）。"""
    from freegraph._stategraph import _resolve_run_checkpointer

    sentinel = object()
    # ① False 最优先（压过 config 覆盖）
    assert (
        _resolve_run_checkpointer(
            False, {"configurable": {"__pregel_checkpointer": sentinel}}
        )
        is None
    )
    # ② config 覆盖键命中
    assert (
        _resolve_run_checkpointer(
            None, {"configurable": {"__pregel_checkpointer": sentinel}}
        )
        is sentinel
    )
    # ③ 根图 True ⇒ RuntimeError 文案逐字
    with pytest.raises(
        RuntimeError, match=r"checkpointer=True cannot be used for root graphs\."
    ):
        _resolve_run_checkpointer(True, None)
    # ④ 透传
    assert _resolve_run_checkpointer(sentinel, None) is sentinel


# ── F-8 · 根图语境判词（V-14 已按 B9F1 增量裁定 29 / X-5 翻转 · V-20 保持）──


def test_f8_root_verdict_parent_command() -> None:
    """F-8 → **B9F1 增量裁定 29（X-5）翻转**：根图语境
    ``Command(graph=PARENT)`` ⇒ ``ParentCommand``（上游 P10 对位）。

    ⚠️ **2026-12-15 翻转记录（拆分而不删 · T047 实测清单 · R-10）**：原测试
    ``test_f8_v14_root_verdict_unchanged`` 锁 ``NotImplementedError``（V-14 ·
    「B9F1 已签 · 判词不改」）—— 发起者裁定 29 后判词**升级为同类对齐**
    （替换不弱于原断言 · 宪法 v1.11.0 · 追认阻断合入）。姊妹 V-20 判词
    （``test_f8b_v20_root_verdict_unchanged``）**保持不动**（裁定 30）。
    """
    from freegraph.runtime.superstep import _normalize_command

    with pytest.raises(contracts.ParentCommand):
        _normalize_command(
            Command(graph=Command.PARENT), ("a",), producer="probe"
        )


def test_f8b_v20_root_verdict_unchanged() -> None:
    """F-8 姊妹：``Send.node == __parent__`` ⇒ ``NotImplementedError``（V-20）。"""
    from freegraph.runtime._fanout import validate_send

    with pytest.raises(NotImplementedError, match="V-20"):
        validate_send(Send(node=Command.PARENT, arg=1), ("a",), producer="probe")


# ── F-9 · 根层挂起路径签名冻结（_suspend / _write_suspend 零改动）──────


def test_f9_suspend_signatures_frozen() -> None:
    """F-9：``_suspend`` / ``_write_suspend`` / 图级入口签名逐字冻结。"""
    from freegraph.runtime.superstep import (
        _suspend,
        _write_suspend,
        run_graph,
        run_super_step,
        run_super_steps,
    )

    params = list(inspect.signature(run_graph).parameters)
    assert params[:4] == ["spec", "input", "state", "checkpointer"], params
    assert "config" in params and "max_steps" in params
    assert "_suspend" in str(_suspend)  # 存在性锚
    for func in (_suspend, _write_suspend, run_super_step, run_super_steps):
        assert callable(func)
    # _write_suspend 关键字名逐字（契约 §4 冻结）
    params = set(inspect.signature(_write_suspend).parameters)
    assert {"run_config", "checkpointer", "state", "values", "produced",
            "all_interrupts"} <= params


# ── F-11 · metadata["scheduler"] 账本既有键零改动（additive 纪律）──────


def test_f11_scheduler_ledger_keys_frozen() -> None:
    """F-11：``SchedulerState.to_checkpoint()`` 既有五键在位（B14F1 裁定 9 ·
    T043 只 additive 增键 · 既有键零改动）。"""
    from freegraph.runtime.superstep import SchedulerState

    keys = set(SchedulerState().to_checkpoint().keys())
    assert {
        "versions_seen",
        "channel_versions",
        "node_versions",
        "dynamic_edges",
        "fanout",
    } <= keys


# ── F-10 · Sqlite 表结构（PK 已含 ns 列 · 零 schema 变更）──────────────


def test_f10_sqlite_schema_has_ns_column() -> None:
    """F-10：Sqlite ``checkpoints`` / ``writes`` 表 PK 均含 ``checkpoint_ns``
    （B15F1 冻结 · 本 feature 仅查询开列 · 零 schema 变更）。"""
    from freegraph.persistence.sqlite import SqliteSaver

    conn = sqlite3.connect(":memory:")
    try:
        saver = SqliteSaver(conn)
        saver._ensure_setup()
        rows = {
            row[0]: row[1]
            for row in conn.execute(
                "SELECT name, sql FROM sqlite_master WHERE type='table'"
            )
        }
        assert "PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)" in (
            rows["checkpoints"] or ""
        )
        assert "checkpoint_ns TEXT NOT NULL DEFAULT ''" in (rows["checkpoints"] or "")
        assert "PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)" in (
            rows["writes"] or ""
        )
    finally:
        conn.close()


# ── F-12 · 只读基准在位（target.py 零改动由 T046 git diff 证明）────────


def test_f12_readonly_baseline_present() -> None:
    """F-12：``harness/demo/target.py`` 在位（G29 · 内容零改动 = T046 git 判据）。"""
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[2]
    target = root / "harness" / "demo" / "target.py"
    assert target.is_file()
    assert "freegraph MVP 验收契约" in target.read_text(encoding="utf-8")


# ── 附加 · L1 载体形状（ExecutionInfo 七字段 · Command.PARENT 哨兵）──────


def test_execution_info_seven_fields() -> None:
    """``ExecutionInfo`` 七字段同名（上游对位 · 形状零改 · 注记订正不改形状）。"""
    from freegraph.contracts.runtime import ExecutionInfo

    assert tuple(f.name for f in dataclasses.fields(ExecutionInfo)) == (
        "checkpoint_id",
        "checkpoint_ns",
        "task_id",
        "thread_id",
        "run_id",
        "node_attempt",
        "node_first_attempt_time",
    )


def test_command_parent_sentinel() -> None:
    """``Command.PARENT`` 哨兵值逐字（``__parent__`` · ClassVar 非实例字段）。"""
    assert Command.PARENT == "__parent__"
    assert Command().graph is None  # 缺省不带 graph
    assert issubclass(FreegraphError, Exception)
