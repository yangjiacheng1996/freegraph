# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B11F1 · **导出集成守卫**（SC-027 跨 feature 段 · T107）。

**判据**：fan-out 描述符经 L2 → L5 链路完整可见：

* ``TraceRecord.fanout``（B19F1 · 13 → 14 字段）存在且**标准任务 = ``None``**；
* ``TraceRecord.to_jsonable()`` **原样输出** ``fanout``（5 必需键 · JSON-safe）；
* fan-out 任务的 ``input_state`` 与描述符 ``arg`` 使用**同一投影**（I-EXPORT-6）。

⚠️ **跨 feature 段纪律**：``TraceRecord.fanout`` 的**代码 / 测试归 B19F1**
（T104 只登记契约 · F-15 / F-28）。**下游未落地 ⇒ ``pytest.skip`` 并登记 owner，
落地后转绿**；B11F1 本地段（L2 描述符 / JSON-safe 投影 / 运行期 ``arg`` 不变 /
L2 侧 join 公式）由 ``tests/runtime/test_send_fanout.py`` 判定，**不在本文件**。
"""

from __future__ import annotations

import dataclasses
import json

import pytest

from freegraph.observability._record import TraceRecord


def _b19f1_landed() -> bool:
    return "fanout" in {f.name for f in dataclasses.fields(TraceRecord)}


@pytest.mark.skipif(
    not _b19f1_landed(),
    reason=(
        "B19F1 尚未落地 TraceRecord.fanout 字段（owner：B19F1 · F-15 / F-28 · "
        "T104 已登记契约）—— 跨 feature 段按「缺席即 skip」纪律跳过，落地后转绿"
    ),
)
def test_trace_record_has_fanout_field_with_default_none() -> None:
    """B19F1 落地后：fanout 字段存在 · 缺省 None · 位置在既有 13 字段之后。"""
    fields = [f.name for f in dataclasses.fields(TraceRecord)]
    assert "fanout" in fields
    assert len(fields) == 14, f"TraceRecord 应为 14 字段（13 + fanout），实得 {fields}"
    # 既有 13 个字段名不改（I-EXPORT-5）
    legacy = {
        "span_id", "task_id", "run_id", "thread_id", "checkpoint_id", "node",
        "superstep", "triggers", "concurrency_group", "barrier_groups",
        "input_state", "output_state", "error",
    }
    assert legacy <= set(fields)


@pytest.mark.skipif(
    not _b19f1_landed(),
    reason="B19F1 尚未落地 TraceRecord.fanout（owner：B19F1）—— 缺席即 skip",
)
def test_to_jsonable_passes_fanout_through_verbatim() -> None:
    """B19F1 落地后：to_jsonable() 原样输出 fanout（5 必需键 · JSON-safe）。"""
    descriptor = {
        "producer_task_id": "fan",
        "producer_node": "fan",
        "target": "worker",
        "send_index": 0,
        "timeout": None,
        "arg": {"n": 1},
    }
    record = TraceRecord(
        span_id="s1", task_id="worker:0", run_id="r1", thread_id="t1",
        checkpoint_id=None, node="worker", superstep=1,
        triggers=(("send", "fan", 0),), concurrency_group=("worker:0",),
        barrier_groups=(), input_state={"n": 1}, output_state=None, error=None,
        fanout=descriptor,
    )
    payload = record.to_jsonable()
    assert payload["fanout"] == descriptor
    json.dumps(payload)


def test_standard_task_fanout_is_none_when_b19f1_lands() -> None:
    """I-EXPORT-1：标准任务 fanout = None（B19F1 落地后判定 · 否则 skip）。"""
    if not _b19f1_landed():
        pytest.skip("B19F1 尚未落地 TraceRecord.fanout（owner：B19F1）—— 缺席即 skip")
    record = TraceRecord(
        span_id="s1", task_id="worker", run_id="r1", thread_id="t1",
        checkpoint_id=None, node="worker", superstep=0,
        triggers=(), concurrency_group=("worker",),
        barrier_groups=(), input_state={}, output_state=None, error=None,
    )
    assert record.to_jsonable()["fanout"] is None
