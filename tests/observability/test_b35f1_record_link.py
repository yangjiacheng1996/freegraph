# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B35F1 · FR-000 fan-out 数据链路 L5 补齐（SC-000 · A5 前置）。

判据（tasks T004）：fan-out 描述符经 L2 → L5 链路完整可见——
`TraceRecord.fanout` 字段（14 · 缺省 None）· `to_jsonable()` 原样 ·
`_producer` 从 payload 读取 · JSONL / SQLite 行原样含 `fanout` ·
`query()` 结果原样含 `fanout` · fan-out `input_state` 与描述符 `arg` 同投影（I-EXPORT-6）。

契约：`specs/b35f1-otlp-production-validation/contracts/record-link-contract.md`。
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any, TypedDict

from freegraph.graph import END, START, Send, StateGraph
from freegraph.observability import FileTraceStore, SqliteTraceStore
from freegraph.observability._record import TraceRecord

from .conftest import RecordingSink


class _State(TypedDict, total=False):
    x: int


_DESCRIPTOR = {
    "producer_task_id": "fan",
    "producer_node": "fan",
    "target": "worker",
    "send_index": 0,
    "timeout": None,
    "arg": {"x": 1},
}


def _fanout_graph(tracer: Any) -> Any:
    """1 生产者（fan）→ 3 个 `Send` → worker（B11F1 已交付的 fan-out 形态）。

    worker 返回 `{}`（B18F1 并发测试同款）——避免 3 个并发 fan-out 任务
    同轮写同一通道触发 `InvalidChannelUpdateError`；本测试只关心 trace 记录。
    """

    def worker(state: _State) -> dict[str, int]:
        return {}

    builder = StateGraph(_State)
    builder.add_node(
        "fan",
        lambda state: [Send("worker", {"x": value}) for value in (1, 2, 3)],
    )
    builder.add_node("worker", worker)
    builder.add_edge(START, "fan")
    builder.add_edge("fan", "worker")
    builder.add_edge("worker", END)
    return builder.compile(tracer=tracer)


def _make_record(**overrides: Any) -> TraceRecord:
    values: dict[str, Any] = {
        "span_id": "s1",
        "task_id": "worker:0",
        "run_id": "r1",
        "thread_id": "t1",
        "checkpoint_id": None,
        "node": "worker",
        "superstep": 1,
        "triggers": (),
        "concurrency_group": (),
        "barrier_groups": (),
        "input_state": {},
        "output_state": {},
        "error": None,
    }
    values.update(overrides)
    return TraceRecord(**values)


def test_trace_record_has_fanout_field_kwarg_and_default() -> None:
    """① `fanout=` 关键字可构造 · 缺省 `None` · 位置在既有 13 字段之后。"""
    fields = [f.name for f in dataclasses.fields(TraceRecord)]
    assert len(fields) == 14, fields
    assert fields[-1] == "fanout"
    record = _make_record()
    assert record.fanout is None
    assert _make_record(fanout=_DESCRIPTOR).fanout == _DESCRIPTOR


def test_to_jsonable_passes_fanout_verbatim() -> None:
    """② `to_jsonable()` 原样含 `"fanout"` 键（JSON-safe · 标准任务 None）。"""
    payload = _make_record(fanout=_DESCRIPTOR).to_jsonable()
    assert payload["fanout"] == _DESCRIPTOR
    json.dumps(payload)  # 不抛
    assert _make_record().to_jsonable()["fanout"] is None


def test_producer_carries_fanout_from_payload() -> None:
    """③ 真实 fan-out 图 + 记录型 sink ⇒ fan-out 记录携带描述符 · 标准记录 None。"""
    sink = RecordingSink()
    _fanout_graph(sink).invoke({"x": 0})
    records = sink.records
    # 1 个 fan 标准任务 + 3 个 worker fan-out 任务
    assert len(records) == 4
    standard = [r for r in records if r.fanout is None]
    fanouts = [r for r in records if r.fanout is not None]
    assert len(standard) == 1 and standard[0].node == "fan"
    assert len(fanouts) == 3
    by_index = {r.fanout["send_index"]: r for r in fanouts}
    assert set(by_index) == {0, 1, 2}
    for index, record in by_index.items():
        descriptor = record.fanout
        # 5 必需键恒在（I-EXPORT-2/3）· 值与 Send 载荷对应
        assert descriptor["producer_task_id"] == "fan"
        assert descriptor["target"] == "worker"
        assert descriptor["timeout"] is None
        assert descriptor["arg"] == {"x": index + 1}
        assert record.node == "worker"
        assert record.task_id.startswith("worker:")


def test_fanout_input_state_same_projection_as_arg() -> None:
    """⑦ fan-out 任务 `input_state` 与描述符 `arg` 同一投影（I-EXPORT-6）。"""
    sink = RecordingSink()
    _fanout_graph(sink).invoke({"x": 0})
    for record in sink.records:
        if record.fanout is not None:
            assert record.input_state == record.fanout["arg"]


def _jsonl_rows(directory: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(directory.glob("trace-*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def test_jsonl_row_contains_fanout(tmp_path: Path) -> None:
    """④ JSONL 行：`kind="trace_record"` 元素原样含 `fanout`（14/14 字段）。"""
    store = FileTraceStore(tmp_path / "traces")
    _fanout_graph(store).invoke({"x": 0})
    rows = [row for row in _jsonl_rows(tmp_path / "traces") if row["kind"] == "trace_record"]
    assert len(rows) == 4
    fanout_rows = [row for row in rows if row["fanout"] is not None]
    standard_rows = [row for row in rows if row["fanout"] is None]
    assert len(fanout_rows) == 3 and len(standard_rows) == 1
    for row in fanout_rows:
        assert row["fanout"]["target"] == "worker"
        assert set(row["fanout"]) >= {
            "producer_task_id",
            "target",
            "send_index",
            "timeout",
            "arg",
        }


def test_sqlite_row_contains_fanout(tmp_path: Path) -> None:
    """⑤ SQLite 行同款（payload 直通 · 无 schema 变更）。"""
    database = tmp_path / "trace.sqlite3"
    store = SqliteTraceStore(database)
    _fanout_graph(store).invoke({"x": 0})
    rows = [row for row in store.query() if row["kind"] == "trace_record"]
    assert len(rows) == 4
    assert len([row for row in rows if row["fanout"] is not None]) == 3


def test_query_result_contains_fanout(tmp_path: Path) -> None:
    """⑥ `query()` 结果的 `kind="trace_record"` 元素原样含 `fanout`（B20F2 按 14 重读）。"""
    store = FileTraceStore(tmp_path / "traces")
    _fanout_graph(store).invoke({"x": 0})
    rows = [row for row in store.query() if row["kind"] == "trace_record"]
    fanouts = [row["fanout"] for row in rows if row["fanout"] is not None]
    assert len(fanouts) == 3
    by_index = {item["send_index"]: item for item in fanouts}
    assert by_index[0]["arg"] == {"x": 1}
    assert by_index[2]["arg"] == {"x": 3}
