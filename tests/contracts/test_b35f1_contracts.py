# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B35F1 · FR-007 冻结面负向守卫 G-1…G-10（守卫先行 · spec §9 TDD）。

契约：`contracts/gate-and-frozen-surface-contract.md` §1。
本文件落地时点（Foundational · US1 实现前）应**全绿**；后续任务 MUST 保持绿。

⚠️ **tests/contracts 导入纪律**（G2 扫描器 `scan_internal_imports`）：模块层
**只允许** import `freegraph.contracts` + stdlib；内部层（observability / graph /
runtime）断言一律走 `_python()` 子进程模式（B21F1 / B20F1 契约测试同款）。
"""

from __future__ import annotations

import ast
import dataclasses
import os
import subprocess
import sys
import tomllib
from pathlib import Path

from freegraph.contracts import PregelTask, Span, TraceSink

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC = _REPO_ROOT / "src"
_SRC_OBSERVABILITY = _SRC / "freegraph" / "observability"


def _python(code: str) -> str:
    env = {**os.environ, "PYTHONPATH": str(_SRC), "PYTHONUTF8": "1"}
    proc = subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


# ── G-1 · B8F2 stream 信封（freegraph 自有四键 · 与上游 v2 形态不同 = COMPAT 已登记）──


def test_g1_stream_envelope_four_keys_unchanged() -> None:
    output = _python(
        """
from typing import TypedDict
from freegraph.graph import END, START, StateGraph
class S(TypedDict, total=False):
    x: int
b = StateGraph(S)
b.add_node('a', lambda s: {'x': s.get('x', 0) + 1})
b.add_edge(START, 'a')
b.add_edge('a', END)
events = list(b.compile().stream({}, stream_mode='updates'))
assert events
assert all(set(e) == {'stream_mode', 'payload', 'run_id', 'thread_id'} for e in events)
print('ok')
"""
    )
    assert output == "ok"


# ── G-2 · PregelTask 七字段（模块层合法 import：freegraph.contracts）────────


def test_g2_pregel_task_seven_fields_unchanged() -> None:
    assert len(PregelTask._fields) == 7


# ── G-3 / G-4 · TraceRecord 14 字段 + kind 不改名 + 行结构（子进程）────


def test_g3_g4_trace_record_fourteen_fields_kind_and_row_structure() -> None:
    output = _python(
        """
import dataclasses
from freegraph.observability._record import TraceRecord
from freegraph.observability._payloads import record_to_dict
fields = [f.name for f in dataclasses.fields(TraceRecord)]
assert len(fields) == 14, fields
assert fields[-1] == 'fanout'
legacy = {
    'span_id', 'task_id', 'run_id', 'thread_id', 'checkpoint_id', 'node',
    'superstep', 'triggers', 'concurrency_group', 'barrier_groups',
    'input_state', 'output_state', 'error',
}
assert legacy <= set(fields)
record = TraceRecord(
    span_id='s1', task_id='a', run_id='r1', thread_id=None, checkpoint_id=None,
    node='a', superstep=0, triggers=(), concurrency_group=(), barrier_groups=(),
    input_state={}, output_state={}, error=None,
)
row = record_to_dict(record)
assert row['kind'] == 'trace_record'
assert set(row) == {'kind', *fields}
print('ok')
"""
    )
    assert output == "ok"


# ── G-5 · Span 11 字段（模块层合法 import）─────────────────────────────


def test_g5_span_eleven_fields_unchanged() -> None:
    assert len(dataclasses.fields(Span)) == 11


# ── G-6 · OtlpExporter 构造签名 / 诊断只读 / 无生命周期 API（子进程）──


def test_g6_otlp_exporter_public_surface_unchanged() -> None:
    output = _python(
        """
import inspect
from freegraph.observability import OtlpExporter
params = inspect.signature(OtlpExporter.__init__).parameters
assert list(params) == [
    'self', 'endpoint', 'exporter', 'insecure', 'headers', 'timeout', 'on_error',
]
assert all(
    p.kind == inspect.Parameter.KEYWORD_ONLY for p in list(params.values())[1:]
)
assert isinstance(OtlpExporter.export_errors, property)
assert isinstance(OtlpExporter.last_error, property)
assert OtlpExporter.export_errors.fset is None
assert OtlpExporter.last_error.fset is None
for forbidden in ('close', '__enter__', '__exit__'):
    assert not hasattr(OtlpExporter, forbidden)
# B35F1 具名扩展（spec FR-003 预授权 · 追认 A-2）：on_trace_record 现已存在
assert hasattr(OtlpExporter, 'on_trace_record')
print('ok')
"""
    )
    assert output == "ok"


# ── G-7 · TraceSink 协议仍 3 方法（扩展只在实现侧 · 模块层合法 import）──


def test_g7_trace_sink_protocol_still_three_methods() -> None:
    for method in ("on_span_start", "on_span_end", "current_span"):
        assert callable(getattr(TraceSink, method))
    assert not hasattr(TraceSink, "on_trace_record")


# ── G-8 · observability.__all__ 不变（无新公开符号 · 子进程）───────────


def test_g8_observability_all_unchanged() -> None:
    output = _python(
        """
import freegraph.observability as observability
expected = {
    'FileTraceStore', 'OtlpExporter', 'SpanProducer', 'SqliteTraceStore',
    'TraceRecord', 'current_span', 'invoke_model', 'invoke_tool',
}
assert set(observability.__all__) == expected, observability.__all__
print('ok')
"""
    )
    assert output == "ok"


# ── G-9 · stream(mode="tasks") 不内联描述符（B11F1 §C.4 边界 · 子进程）──


def test_g9_tasks_stream_does_not_inline_descriptor() -> None:
    output = _python(
        """
import json
from typing import TypedDict
from freegraph.graph import END, START, Send, StateGraph
class S(TypedDict, total=False):
    x: int
b = StateGraph(S)
b.add_node('fan', lambda s: [Send('worker', {'x': v}) for v in (1, 2, 3)])
b.add_node('worker', lambda s: {})
b.add_edge(START, 'fan')
b.add_edge('fan', 'worker')
b.add_edge('worker', END)
events = list(b.compile().stream({}, stream_mode='tasks'))
assert events
dump = json.dumps(events, ensure_ascii=False, default=str)
assert 'producer_task_id' not in dump
assert 'freegraph.fanout' not in dump
print('ok')
"""
    )
    assert output == "ok"


# ── G-10 · 依赖面零变化 + 新代码无 env 读取（纯文件读取 · 无 freegraph import）──


def test_g10_dependency_surface_and_no_env_reads() -> None:
    with open(_REPO_ROOT / "pyproject.toml", "rb") as handle:
        data = tomllib.load(handle)
    assert data["project"]["dependencies"] == []
    assert data["project"]["optional-dependencies"]["otlp"] == [
        "opentelemetry-api>=1.20",
        "opentelemetry-sdk>=1.20",
        "opentelemetry-exporter-otlp-proto-grpc>=1.20",
    ]
    # 本 feature 触碰的源码文件无 env 读取（environ / getenv）
    touched = (
        "_otlp_fanout.py",
        "_record.py",
        "_producer.py",
        "_query.py",
        "_otlp_exporter.py",
    )
    for name in touched:
        tree = ast.parse(
            (_SRC_OBSERVABILITY / name).read_text(encoding="utf-8"),
            filename=name,
        )
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                assert node.id not in {"environ", "getenv"}, f"{name}: env read"
