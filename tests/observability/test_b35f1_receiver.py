# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B35F1 · FR-001/002/004 stub 接收端实跑 + 剖面（SC-001 / SC-002 / SC-003）。

判据（tasks T013）：gRPC wire 实收 span 正确性五项断言 + fan-out 5 必需键可见率
100% + 进程内 ``exporter=`` 数据契约 + 三后端剖面各 ≥ 1 例 + 负向（标准任务零
fan-out span · checkpoint_id 不导出 · 节点 span 空属性口径）+ 多 run 不串号。

契约：`contracts/receiver-stub-contract.md` §2–§5 · `contracts/fanout-otlp-mapping-contract.md`。
wire 用例标 ``linux_only`` + ``full_install``（B21F1 transport 先例）；``[otlp]``
缺席即 skip（不把 extra 变必需）。
"""

from __future__ import annotations

import json
from typing import Any, TypedDict

import pytest

pytest.importorskip("grpc")
pytest.importorskip("opentelemetry")

from freegraph.graph import END, START, Send, StateGraph  # noqa: E402
from freegraph.observability import OtlpExporter  # noqa: E402

from ._b35f1_receiver import (  # noqa: E402
    GrpcStubReceiver,
    InProcessStubExporter,
    assert_fourth_party_profile,
    assert_langfuse_profile,
    assert_openlit_profile,
    assert_phoenix_profile,
    fanout_spans_of,
    normalize_readable_span,
)

SpanKind_INTERNAL = 0  # opentelemetry.trace.SpanKind.INTERNAL


class _State(TypedDict, total=False):
    x: int


def _fanout_graph(tracer: Any) -> Any:
    """1 生产者（fan）→ 3 个 Send → worker（worker 返回 {} · B18F1 并发先例）。"""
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


def _standard_graph(tracer: Any) -> Any:
    builder = StateGraph(_State)
    builder.add_node("a", lambda state: {"x": state.get("x", 0) + 1})
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder.compile(tracer=tracer)


# ── ① gRPC wire 实收（主力 · 真 OTLP protobuf）────────────────────────


@pytest.mark.linux_only
@pytest.mark.full_install
def test_grpc_wire_fanout_export_and_span_correctness() -> None:
    receiver = GrpcStubReceiver()
    receiver.start()
    try:
        exporter = OtlpExporter(endpoint=receiver.endpoint, insecure=True, timeout=5.0)
        _fanout_graph(exporter).invoke({"x": 0})
    finally:
        receiver.stop()

    views = receiver.views()
    # ① name / kind / 时间结构：fan ×1 + worker ×3 + fanout worker ×3 = 7
    names = sorted(view.name for view in views)
    assert names == ["fan", "fanout worker", "fanout worker", "fanout worker",
                     "worker", "worker", "worker"]
    for view in views:
        assert view.kind == SpanKind_INTERNAL, view.name
        assert view.start_ns > 0 and view.end_ns >= view.start_ns, view.name
    # ② run_id ⇒ trace_id：同 run 同 trace（非零 · 稳定派生）
    trace_ids = {view.trace_id_hex for view in views}
    assert len(trace_ids) == 1
    assert int(trace_ids.pop(), 16) != 0
    # ③ 空属性口径（节点 span 零改动）+ checkpoint_id 不导出（负向守卫）
    for view in views:
        if not view.name.startswith("fanout "):
            assert view.attributes == {}, f"节点 span 应为空属性: {view.name}"
        assert not any("checkpoint" in key for key in view.attributes), view.name
    # ④ 父子：fan-out span 父 = 该任务节点 span（1:1）· 全部父链可解析
    all_ids = {view.span_id_hex for view in views}
    worker_ids = {view.span_id_hex for view in views if view.name == "worker"}
    fanouts = fanout_spans_of(views)
    assert len(fanouts) == 3
    assert {view.parent_id_hex for view in fanouts} == worker_ids
    for view in views:
        if view.parent_id_hex:
            assert view.parent_id_hex in all_ids, view.name
    # ⑤ fan-out 5 必需键可见率 100% + 值正确（SC-002）
    by_index: dict[int, Any] = {}
    for view in fanouts:
        attrs = view.attributes
        assert attrs["freegraph.fanout.producer_task_id"] == "fan"
        assert attrs["freegraph.fanout.target"] == "worker"
        assert attrs["freegraph.fanout.producer_node"] == "fan"
        assert attrs["freegraph.fanout.timeout"] == "null"
        by_index[attrs["freegraph.fanout.send_index"]] = json.loads(
            attrs["freegraph.fanout.arg"]
        )
    assert by_index == {0: {"x": 1}, 1: {"x": 2}, 2: {"x": 3}}
    # 诊断面干净（零失败）
    assert exporter.export_errors == 0
    assert exporter.last_error is None
    # Phoenix 剖面（gRPC 真 wire 实收 · SC-003 例 1/3）
    assert assert_phoenix_profile(views) == 3


# ── ② 进程内 stub（exporter= 模式数据契约 · Langfuse/OpenLIT 路径）───


def test_inprocess_exporter_mode_fanout_contract() -> None:
    stub = InProcessStubExporter()
    exporter = OtlpExporter(exporter=stub)
    _fanout_graph(exporter).invoke({"x": 0})
    views = [normalize_readable_span(span) for span in stub.spans]
    assert len(views) == 7
    fanouts = fanout_spans_of(views)
    assert len(fanouts) == 3
    for view in fanouts:
        assert view.attributes["freegraph.fanout.target"] == "worker"
        assert view.parent_id_hex  # 父 = 节点 span
    for view in views:
        if not view.name.startswith("fanout "):
            assert view.attributes == {}, view.name
    assert exporter.export_errors == 0
    # Langfuse 剖面（SC-003 例 2/3）· OpenLIT 剖面（例 3/3）· 第四方剖面（≥ 1）
    assert assert_langfuse_profile(views) == 3
    assert assert_openlit_profile(views) == 3
    assert assert_fourth_party_profile(views) == 3


def test_fourth_party_profile_compatibility() -> None:
    """T022 · 第四方通用剖面独立例（SC-003「第四方 ≥ 1」· 纯 OTLP 标准口径）。

    非三后端口径：任何 OTel 兼容后端都能收到 freegraph 的标准 OTLP 数据——
    id 有效 / 父上下文一致 / KV 类型合规 / 5+1 键可见（``receiver-stub-contract.md`` §4）。
    """
    stub = InProcessStubExporter()
    _fanout_graph(OtlpExporter(exporter=stub)).invoke({"x": 0})
    views = [normalize_readable_span(span) for span in stub.spans]
    assert assert_fourth_party_profile(views) == 3
    # 标准 OTLP 基线附证：同 run 同 trace · 节点 span 空属性口径
    assert len({view.trace_id_hex for view in views}) == 1
    for view in views:
        if not view.name.startswith("fanout "):
            assert view.attributes == {}


def test_standard_graph_produces_zero_fanout_spans() -> None:
    """负向：标准任务图 ⇒ 零 fan-out span · 零 freegraph.fanout.* 属性。"""
    stub = InProcessStubExporter()
    _standard_graph(OtlpExporter(exporter=stub)).invoke({"x": 0})
    views = [normalize_readable_span(span) for span in stub.spans]
    assert not fanout_spans_of(views)
    for view in views:
        assert not any(key.startswith("freegraph.fanout.") for key in view.attributes)


def test_multiple_runs_do_not_mix_trace_ids() -> None:
    """Edge Cases：多 run 并存 ⇒ 各自独立 trace_id · 不串号（缓冲按 run 内配对消费）。"""
    stub = InProcessStubExporter()
    exporter = OtlpExporter(exporter=stub)
    graph = _fanout_graph(exporter)
    graph.invoke({"x": 0})
    first = {normalize_readable_span(span).trace_id_hex for span in stub.spans}
    stub.spans.clear()
    stub.calls = 0
    graph.invoke({"x": 0})
    second = {normalize_readable_span(span).trace_id_hex for span in stub.spans}
    assert len(first) == 1 and len(second) == 1
    assert first != second
    assert exporter.export_errors == 0
