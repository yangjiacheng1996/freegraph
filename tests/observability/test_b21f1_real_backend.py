# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B21F1 增量 · SC-016 Phoenix wire 级验收（真实例 · 环境门控 · T061）。

判据（spec 增量节 FR-042 / SC-016 · plan D-16 · tasks T061）：
- 本地 Phoenix 真实例（loopback · gRPC 4317 · ``endpoint=`` 真 wire · ``insecure=True``）
  ≥ 1 轮真实导出；
- 机读断言：① ``trace_id == sha256("freegraph:run:" + run_id)[:16]`` hex（稳定派生）；
  ② 父子树与执行一致（差异 == 0）；③ 属性面键集合 == 映射表（modulo Phoenix 注入的
  派生观测键）；④ fan-out span ``freegraph.fanout.*`` 5+1 键可见；
  ⑤ 图结果与不导出基线逐字相等；⑥ ``export_errors == 0``；
- 回读通道 = Phoenix GraphQL（``http://127.0.0.1:6006/graphql`` · 标准库
  ``urllib.request`` · **零新增依赖**）；
- 环境门控：``127.0.0.1:4317`` 不可达 ⇒ ``pytest.skip``（缺席即 skip 纪律 ·
  MUST NOT 把 ``[otlp]`` / Phoenix 变必需）；``[otlp]`` extra 缺席 ⇒ ``importorskip``。

**载体图**（普通节点 span + 模型 / 工具 span + fan-out 双形态 · 唯一 token 节点名）：
``a``（调用 ``invoke_model`` / ``invoke_tool``）→ ``fan_<token>``（3 个 ``Send``）→
``worker_<token>`` ×3 → END；``thread_id`` 经 ``RunConfig`` 注入 ⇒ 覆盖
``gen_ai.conversation.id`` 派生。节点名带唯一 token 以避开 fan-out span_id 的跨 run
确定性哈希碰撞（B35F1 映射口径：``sha256("freegraph:fanout:" + task_id)[:8]`` ·
Phoenix 以 span_id 去重 · 见 manual-verification §6-3 实测注记）。
"""

from __future__ import annotations

import hashlib
import json
import socket
import time
import urllib.request
import uuid
from typing import Any, TypedDict

import pytest

pytest.importorskip("grpc")
pytest.importorskip("opentelemetry")

from freegraph.contracts import RunConfig  # noqa: E402
from freegraph.graph import END, START, Send, StateGraph  # noqa: E402
from freegraph.observability import OtlpExporter, invoke_model, invoke_tool  # noqa: E402

_PHOENIX_GRPC = ("127.0.0.1", 4317)
_PHOENIX_GRAPHQL = "http://127.0.0.1:6006/graphql"
_POLL_TIMEOUT = 30.0
_POLL_INTERVAL = 0.25

#: Phoenix 在摄取时自行附加的派生观测键（非 freegraph 映射表产物 · 实测 2026-12-17）：
#: - ``openinference.span.kind``：Phoenix 按 semconv 推断的 OpenInference span kind
#: - ``tool.name``：Phoenix 为 gen_ai.tool.name 生成的 OpenInference 兼容别名
#: - ``session.id``：Phoenix 由会话标识派生的 session 别名
_PHOENIX_ENRICHED_KEYS = frozenset(
    {"openinference.span.kind", "tool.name", "session.id"}
)

_FANOUT_REQUIRED_KEYS = (
    "producer_task_id",
    "target",
    "send_index",
    "timeout",
    "arg",
)


class _State(TypedDict, total=False):
    x: int


class _FakeModel:
    def invoke(self, value: Any) -> Any:
        return value


class _FakeTool:
    name = "add"
    description = "add two numbers"

    def invoke(self, value: Any) -> Any:
        return value


class _DelegatingRecorder:
    """记录 Span / TraceRecord 并原样转发给内部 OtlpExporter（含 on_trace_record 鸭子扩展）。"""

    def __init__(self, inner: OtlpExporter) -> None:
        self.inner = inner
        self.spans: list[Any] = []
        self.records: list[Any] = []

    def on_span_start(self, span: Any) -> None:
        return self.inner.on_span_start(span)

    def on_span_end(self, span: Any) -> None:
        self.spans.append(span)
        return self.inner.on_span_end(span)

    def current_span(self) -> Any:
        return self.inner.current_span()

    def on_trace_record(self, record: Any) -> None:
        self.records.append(record)
        return self.inner.on_trace_record(record)


def _build_graph(tracer: Any, token: str) -> Any:
    """普通节点 + 模型 / 工具 span + fan-out 任务双形态图（节点名带唯一 token）。"""

    fan = f"fan_{token}"
    worker = f"worker_{token}"

    def node_a(state: _State) -> dict[str, int]:
        invoke_model(_FakeModel(), "hello")
        invoke_tool(_FakeTool(), "hello")
        return {"x": state.get("x", 0) + 1}

    builder = StateGraph(_State)
    builder.add_node("a", node_a)
    builder.add_node(fan, lambda state: [Send(worker, {"x": v}) for v in (1, 2, 3)])
    builder.add_node(worker, lambda state: {})
    builder.add_edge(START, "a")
    builder.add_edge("a", fan)
    builder.add_edge(fan, worker)
    builder.add_edge(worker, END)
    return builder.compile(tracer=tracer)


def _reachable() -> bool:
    try:
        socket.create_connection(_PHOENIX_GRPC, timeout=1).close()
    except OSError:
        return False
    return True


def _gql(query: str, variables: dict[str, Any]) -> dict[str, Any]:
    req = urllib.request.Request(
        _PHOENIX_GRAPHQL,
        data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _wait_trace(trace_id: str, expected_spans: int = 10) -> dict[str, Any] | None:
    """轮询 Phoenix GraphQL 直到 trace 可见且 span 数齐全（摄取提交延迟实测 ~0.35s ·
    首查可能部分可见 ⇒ 等 ``numSpans >= expected_spans``；超时返回最后状态）。"""
    query = """
    query GetTrace($traceId: String!) {
      getTraceByOtelId(traceId: $traceId) {
        traceId
        numSpans
        spans(first: 100) {
          edges { node { spanId name parentId spanKind statusCode attributes } }
        }
      }
    }
    """
    deadline = time.monotonic() + _POLL_TIMEOUT
    last: dict[str, Any] | None = None
    while True:
        try:
            data = _gql(query, {"traceId": trace_id})
            trace = (data.get("data") or {}).get("getTraceByOtelId")
            if trace:
                last = trace
                if trace.get("numSpans", 0) >= expected_spans:
                    return trace
        except Exception:  # noqa: BLE001 - 瞬态网络 / 服务错误 ⇒ 继续轮询
            pass
        if time.monotonic() >= deadline:
            return last
        time.sleep(_POLL_INTERVAL)


def _flatten_attributes(raw: str | None) -> dict[str, Any]:
    """Phoenix GraphQL 的 attributes 为嵌套 JSON（点号键展开）⇒ 展平回点号键。"""
    if not raw:
        return {}
    flat: dict[str, Any] = {}

    def _walk(prefix: str, obj: Any) -> None:
        if isinstance(obj, dict):
            for key, value in obj.items():
                child = f"{prefix}.{key}" if prefix else str(key)
                _walk(child, value)
        else:
            flat[prefix] = obj

    _walk("", json.loads(raw))
    return flat


def _span_id_hex(span_id: str) -> str:
    return hashlib.sha256(b"freegraph:span:" + span_id.encode("utf-8")).digest()[:8].hex()


def _fanout_id_hex(task_id: str) -> str:
    return hashlib.sha256(
        b"freegraph:fanout:" + task_id.encode("utf-8")
    ).digest()[:8].hex()


@pytest.fixture(scope="module")
def phoenix_round() -> dict[str, Any]:
    """SC-016 一轮真实导出 + 记录面（模块内共享一次运行 · 环境门控）。"""
    if not _reachable():
        pytest.skip(
            "SC-016 environment gate: Phoenix 127.0.0.1:4317 unreachable "
            "(skip + register · MUST NOT silently downgrade)"
        )
    token = uuid.uuid4().hex[:8]
    thread_id = f"t-sc016-{token}"

    baseline = _build_graph(None, token).invoke(
        {"x": 0}, config=RunConfig(thread_id=thread_id)
    )

    exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
    recorder = _DelegatingRecorder(exporter)
    result = _build_graph(recorder, token).invoke(
        {"x": 0}, config=RunConfig(thread_id=thread_id)
    )

    run_ids = {span.run_id for span in recorder.spans}
    assert len(run_ids) == 1, f"expected single run_id, got {run_ids}"
    run_id = next(iter(run_ids))
    expected_trace_id = (
        hashlib.sha256(b"freegraph:run:" + run_id.encode("utf-8")).digest()[:16].hex()
    )
    trace = _wait_trace(expected_trace_id)
    assert trace is not None, (
        "trace not visible in Phoenix GraphQL within poll timeout "
        f"({_POLL_TIMEOUT}s) — trace_id={expected_trace_id}"
    )
    return {
        "token": token,
        "thread_id": thread_id,
        "baseline": baseline,
        "result": result,
        "exporter": exporter,
        "recorder": recorder,
        "expected_trace_id": expected_trace_id,
        "trace": trace,
    }


def _actual_spans(round_data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    trace = round_data["trace"]
    actual: dict[str, dict[str, Any]] = {}
    for edge in trace["spans"]["edges"]:
        node = edge["node"]
        actual[node["spanId"]] = node
    return actual


def test_graph_result_equals_baseline_and_no_export_errors(
    phoenix_round: dict[str, Any],
) -> None:
    """⑤ 图结果与不导出基线逐字相等 + ⑥ export_errors == 0。"""
    assert phoenix_round["result"] == phoenix_round["baseline"] == {"x": 1}
    exporter = phoenix_round["exporter"]
    assert exporter.export_errors == 0
    assert exporter.last_error is None


def test_trace_id_stable_derivation_and_span_tree(phoenix_round: dict[str, Any]) -> None:
    """① trace_id 稳定派生 + ② 父子树与执行一致（差异 == 0）。"""
    recorder: _DelegatingRecorder = phoenix_round["recorder"]
    trace = phoenix_round["trace"]

    assert trace["traceId"] == phoenix_round["expected_trace_id"]
    assert trace["numSpans"] == 10  # 7 on_span_end（含 chat / tool）+ 3 fan-out span

    expected: dict[str, dict[str, Any]] = {}
    for span in recorder.spans:
        expected[_span_id_hex(span.id)] = {
            "name": span.name,
            "parent": _span_id_hex(span.parent) if span.parent else None,
        }
    fanout_records = [r for r in recorder.records if r.fanout is not None]
    assert len(fanout_records) == 3
    for record in fanout_records:
        expected[_fanout_id_hex(record.task_id)] = {
            "name": f"fanout {record.fanout['target']}",
            "parent": _span_id_hex(record.span_id),
        }

    actual = _actual_spans(phoenix_round)
    assert set(actual) == set(expected), "span_id 集合与记录面不一致"
    for span_id, exp in expected.items():
        assert actual[span_id]["name"] == exp["name"]
        assert actual[span_id]["parentId"] == exp["parent"], (
            span_id, exp["name"], actual[span_id]["parentId"], exp["parent"]
        )


def test_attribute_surface_matches_mapping(phoenix_round: dict[str, Any]) -> None:
    """③ 属性面 = 逐键直映射 + gen_ai.conversation.id 派生（modulo Phoenix 注入键）。"""
    recorder: _DelegatingRecorder = phoenix_round["recorder"]
    thread_id: str = phoenix_round["thread_id"]
    actual = _actual_spans(phoenix_round)

    for span in recorder.spans:
        flat = _flatten_attributes(actual[_span_id_hex(span.id)]["attributes"])
        expected = dict(span.attributes)
        if (
            isinstance(span.thread_id, str)
            and "gen_ai.conversation.id" not in expected
        ):
            expected["gen_ai.conversation.id"] = span.thread_id
        assert expected.get("gen_ai.conversation.id") == thread_id or span.thread_id is None
        for key, value in expected.items():
            assert flat.get(key) == value, (span.name, key, flat.get(key), value)
        extras = set(flat) - set(expected)
        assert extras <= _PHOENIX_ENRICHED_KEYS, (span.name, extras)
        # 负向守卫：节点 / 模型 / 工具 span 本体不得出现 freegraph.* 私有属性
        assert not any(key.startswith("freegraph.") for key in flat), span.name


def test_fanout_span_five_plus_one_keys(phoenix_round: dict[str, Any]) -> None:
    """④ fan-out span freegraph.fanout.* 5 必需键 + 可选 producer_node 可见。"""
    recorder: _DelegatingRecorder = phoenix_round["recorder"]
    actual = _actual_spans(phoenix_round)
    fanout_records = [r for r in recorder.records if r.fanout is not None]
    assert len(fanout_records) == 3

    for record in fanout_records:
        flat = _flatten_attributes(
            actual[_fanout_id_hex(record.task_id)]["attributes"]
        )
        descriptor = record.fanout
        for key in _FANOUT_REQUIRED_KEYS:
            assert f"freegraph.fanout.{key}" in flat, (record.task_id, key)
        assert flat["freegraph.fanout.producer_task_id"] == descriptor["producer_task_id"]
        assert flat["freegraph.fanout.target"] == descriptor["target"]
        assert flat["freegraph.fanout.send_index"] == descriptor["send_index"]
        assert flat["freegraph.fanout.timeout"] == json.dumps(
            descriptor["timeout"], ensure_ascii=False, sort_keys=True
        )
        assert flat["freegraph.fanout.arg"] == json.dumps(
            descriptor["arg"], ensure_ascii=False, sort_keys=True
        )
        if descriptor.get("producer_node") is not None:
            assert flat["freegraph.fanout.producer_node"] == descriptor["producer_node"]
        else:
            assert "freegraph.fanout.producer_node" not in flat
