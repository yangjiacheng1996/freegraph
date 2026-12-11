# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B35F1 · D-3501…D-3508 差分场景（上游缺席 ⇒ skip）。

判词逐字按 `contracts/upstream-parity.md` §2：上游 `langgraph` 内核无 OTLP 对应物
（LangSmith 专有 SaaS）⇒ D-3501 / D-3502 / D-3508 的上游侧是**能力说明**（不实测）；
差分用例只对 freegraph 侧做可执行断言（沿用 B21F1 §3 口径）。本 feature **不新增
上游行为断言**；P-03 / P-04 的上游结论沿用 B21F1 实测基线（E-1 / E-3 · 2026-11-21）。
"""

from __future__ import annotations

import importlib.metadata
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, TypedDict

import pytest

pytest.importorskip("langgraph")
pytest.importorskip("langchain_core")
pytest.importorskip("opentelemetry")

from freegraph.contracts.trace import Span  # noqa: E402
from freegraph.graph import END, START, Send, StateGraph  # noqa: E402
from freegraph.observability import OtlpExporter  # noqa: E402

_REPO_ROOT = Path(__file__).resolve().parents[2]


class _State(TypedDict, total=False):
    x: int


class _RecordingExporter:
    def __init__(self) -> None:
        self.spans: list[Any] = []
        self.calls = 0

    def export(self, spans: Any) -> None:
        self.calls += 1
        self.spans.extend(spans)
        return None


def _fanout_graph(tracer: Any = None) -> Any:
    builder = StateGraph(_State)
    builder.add_node(
        "fan",
        lambda state: [Send("worker", {"x": value}) for value in (1, 2, 3)],
    )
    builder.add_node("worker", lambda state: {})
    builder.add_edge(START, "fan")
    builder.add_edge("fan", "worker")
    builder.add_edge("worker", END)
    return builder.compile(tracer=tracer)


def _python(code: str, extra_env: dict[str, str] | None = None) -> str:
    env = {**os.environ, "PYTHONPATH": str(_REPO_ROOT / "src"), "PYTHONUTF8": "1"}
    env.pop("LANGSMITH_TRACING", None)
    if extra_env:
        env.update(extra_env)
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


# ── D-3501 · stub 接收端实跑 span 正确性（DIFF · 自研区 ③）────────────


def test_d3501_stub_receiver_span_correctness_freegraph_side() -> None:
    """上游：无 OTLP 对应物（能力说明 · 不实测）。freegraph：实跑 span 正确可断言。

    （wire 真 protobuf 形态见 `test_b35f1_receiver.py` · 此处为差分级进程内断言。）
    """
    recording = _RecordingExporter()
    _fanout_graph(OtlpExporter(exporter=recording)).invoke({"x": 0})
    spans = recording.spans
    assert len(spans) == 7  # fan 1 + worker 3 + fanout 3
    names = sorted(span.name for span in spans)
    assert names == [
        "fan",
        "fanout worker",
        "fanout worker",
        "fanout worker",
        "worker",
        "worker",
        "worker",
    ]
    ids = {format(span.context.span_id, "016x") for span in spans}
    trace_ids = {format(span.context.trace_id, "032x") for span in spans}
    assert len(trace_ids) == 1 and int(trace_ids.pop(), 16) != 0
    for span in spans:
        assert span.start_time > 0 and span.end_time >= span.start_time
        if span.parent is not None:
            assert format(span.parent.span_id, "016x") in ids
    fanouts = [span for span in spans if span.name.startswith("fanout ")]
    worker_ids = {
        format(span.context.span_id, "016x") for span in spans if span.name == "worker"
    }
    assert {format(span.parent.span_id, "016x") for span in fanouts} == worker_ids


# ── D-3502 · fan-out 5 必需键可见（DIFF · 自研区 ③）──────────────────


def test_d3502_fanout_five_required_keys_visible() -> None:
    """上游：无描述符对应物（B11F1 D.3 · 数据面可一一对应）。freegraph：5 键可见率 100%。"""
    recording = _RecordingExporter()
    _fanout_graph(OtlpExporter(exporter=recording)).invoke({"x": 0})
    fanouts = [span for span in recording.spans if span.name.startswith("fanout ")]
    assert len(fanouts) == 3
    required = {
        "freegraph.fanout.producer_task_id",
        "freegraph.fanout.target",
        "freegraph.fanout.send_index",
        "freegraph.fanout.timeout",
        "freegraph.fanout.arg",
    }
    for span in fanouts:
        assert required <= set(span.attributes), span.attributes.keys()
        assert span.attributes["freegraph.fanout.target"] == "worker"
        assert isinstance(span.attributes["freegraph.fanout.send_index"], int)


# ── D-3503 · producer_node 省略纪律（DIFF · 冻结契约纪律）────────────


def test_d3503_producer_node_omission_discipline() -> None:
    """producer_node 未带 ⇒ 属性省略（MUST NOT 伪造 · SC-002 省略率 100%）。"""
    from freegraph.observability._otlp_fanout import map_fanout_span
    from freegraph.observability._otlp_mapping import map_span

    span = Span(
        id="node-span-1",
        name="worker",
        attributes={},
        parent=None,
        start_time="2026-12-11T00:00:00.000000000+00:00",
        end_time="2026-12-11T00:00:01.000000000+00:00",
        context={},
        thread_id=None,
        run_id="run-1",
        node="worker",
        checkpoint_id=None,
    )
    node_readable = map_span(span).readable
    assert node_readable is not None
    fanout = {
        "producer_task_id": "fan",
        "target": "worker",
        "send_index": 0,
        "timeout": None,
        "arg": {},
    }  # 无 producer_node
    result = map_fanout_span(
        fanout,
        run_id="run-1",
        task_id="worker:0",
        node_span_id="node-span-1",
        node_readable=node_readable,
    )
    assert result.readable is not None
    assert "freegraph.fanout.producer_node" not in result.readable.attributes
    assert len(result.readable.attributes) == 5


# ── D-3504 · 默认关闭复验（SAME · STRICTER）──────────────────────────


def test_d3504_default_off_with_fanout_graph() -> None:
    """两侧不启用都正常完成；freegraph 额外断言 OTel import == 0 / 出站 == 0。"""
    output = _python(
        """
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
assert b.compile().invoke({'x': 0})['x'] == 0
import sys
assert 'opentelemetry' not in sys.modules
assert 'grpc' not in sys.modules
print('ok')
"""
    )
    assert output == "ok"


# ── D-3505 · env 无影响（STRICTER）───────────────────────────────────


def test_d3505_env_noise_does_not_change_behavior() -> None:
    output = _python(
        """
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
assert b.compile().invoke({'x': 0})['x'] == 0
print('ok')
""",
        {
            "OTEL_EXPORTER_OTLP_ENDPOINT": "http://127.0.0.1:4318",
            "OTEL_SERVICE_NAME": "should-not-be-read",
            "LANGSMITH_TRACING": "true",
        },
    )
    assert output == "ok"


# ── D-3506 · 失败隔离（SAME · STRICTER · 形态覆盖）───────────────────


def test_d3506_failure_isolation_graph_completes() -> None:
    """wire 级四形态见 `test_b35f1_failure.py`；此处为差分级隔离语义（unreachable + 进程内全失败）。"""
    exporter = OtlpExporter(endpoint="127.0.0.1:1", insecure=True, timeout=0.05)
    assert _fanout_graph(exporter).invoke({"x": 0}) == {"x": 0}
    assert exporter.export_errors > 0
    assert exporter.last_error is not None

    class _AlwaysFailing:
        def export(self, spans: Any) -> Any:
            raise RuntimeError("injected")

    exporter2 = OtlpExporter(exporter=_AlwaysFailing())
    assert _fanout_graph(exporter2).invoke({"x": 0}) == {"x": 0}
    assert exporter2.export_errors > 0


# ── D-3507 · 依赖闭包零变化（STRICTER）───────────────────────────────


def test_d3507_dependency_closure_zero_change() -> None:
    requires = importlib.metadata.requires("freegraph") or []
    non_extra = [item for item in requires if "extra ==" not in item]
    assert non_extra == []  # 基础闭包空集
    otlp = [item for item in requires if "otlp" in item]
    assert len(otlp) == 3  # [otlp] 声明零变化（B21F1 锁定 · B35F1 零新增）
    assert all("opentelemetry" in item for item in otlp)


# ── D-3508 · 三后端 / 第四方摄取兼容（DIFF · 自研区 ③）───────────────


def test_d3508_ingestion_compatibility_standard_otlp_shape() -> None:
    """上游：无对应物。freegraph：导出形态满足三后端文档化摄取要求公分母。

    （逐后端剖面断言见 `test_b35f1_receiver.py` + `_b35f1_receiver.py` 剖面函数。）
    """
    recording = _RecordingExporter()
    _fanout_graph(OtlpExporter(exporter=recording)).invoke({"x": 0})
    scalars = (str, bool, int, float, bytes)
    for span in recording.spans:
        # 完整时间戳（Langfuse「Send both fields on every span」公分母）
        assert span.start_time > 0 and span.end_time > 0
        for key, value in span.attributes.items():
            assert isinstance(value, scalars) or (
                isinstance(value, list) and all(isinstance(item, scalars) for item in value)
            ), (key, value)
    fanouts = [span for span in recording.spans if span.name.startswith("fanout ")]
    assert len(fanouts) == 3  # fan-out span 存在且携带 5+1 键（D-3502）
