#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B21F1 · 一键验收（OTLP 导出插件 + 三后端示例）。

覆盖 A1–A5：
- A1 可选 extra + 不自研 OTLP 编码；
- A2 三个后端最小对接示例；
- A3 已知失效风险说明；
- A4 默认关闭 / 零出站；
- A5 可导出到 OTel 后端（桩 + 最小 gRPC 接收端）。
- A5+ SC-016 Phoenix wire 级真跑（环境门控 · 不可达 ⇒ ``[SKIP]`` 登记 · 裁定 22 ·
  2026-12-17 增量 · tasks T062）。

只依赖标准库 + freegraph（[otlp] 已安装）。退出码 0 = PASS · 1 = FAIL ·
2 = 环境未就绪。最后一行 MUST 打印 ``B21F1 acceptance: PASS|FAIL``。
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import tomllib
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, TypedDict

REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPO_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

try:
    from freegraph.contracts import RunConfig
    from freegraph.graph import END, START, Send, StateGraph
    from freegraph.observability import OtlpExporter, invoke_model, invoke_tool
except ImportError as exc:  # pragma: no cover - 环境未就绪路径
    print(f"B21F1 acceptance: FAIL (environment: {exc})")
    raise SystemExit(2) from exc

_FAILURES: list[str] = []
_CHECKS = 0


def check(condition: Any, label: str) -> bool:
    global _CHECKS
    _CHECKS += 1
    if condition:
        print(f"[PASS] {label}")
        return True
    print(f"[FAIL] {label}")
    _FAILURES.append(label)
    return False


def run(name: str, fn: Any) -> None:
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - 单组失败不中断其余检查
        print(f"[FAIL] {name}: {type(exc).__name__}: {exc}")
        _FAILURES.append(name)


class _State(TypedDict, total=False):
    x: int


class _Fake:
    def invoke(self, value: Any) -> Any:
        return value


def _graph(tracer: Any = None) -> Any:
    builder = StateGraph(_State)
    builder.add_node("a", lambda state: {"x": state.get("x", 0) + 1})
    builder.add_node("b", lambda state: {"x": state.get("x", 0) + 1})
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder.compile(tracer=tracer)


class _RecordingExporter:
    def __init__(self) -> None:
        self.spans: list[Any] = []
        self.calls = 0

    def export(self, spans: Any) -> None:
        self.calls += 1
        self.spans.extend(spans)
        return None


def _a1() -> None:
    project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    check(project["dependencies"] == [], "A1 基础依赖为空")
    otlp = project["optional-dependencies"]["otlp"]
    check(
        otlp
        == [
            "opentelemetry-api>=1.20",
            "opentelemetry-sdk>=1.20",
            "opentelemetry-exporter-otlp-proto-grpc>=1.20",
        ],
        "A1 [otlp] 仅 gRPC 协议实现 + OTel SDK",
    )
    check(not any("certifi" in item or "proto-http" in item for item in otlp), "A1 无 certifi / HTTP exporter")
    violations: list[str] = []
    for path in sorted((SRC_DIR / "freegraph").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if "OTLPSpanExporter" in text:
            violations.append(f"{path.name}: OTLPSpanExporter")
        tree = ast.parse(text, filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("google.protobuf"):
                        violations.append(f"{path.name}: {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                if node.module.startswith("google.protobuf"):
                    violations.append(f"{path.name}: {node.module}")
            elif isinstance(node, ast.Attribute) and node.attr == "SerializeToString":
                violations.append(f"{path.name}: SerializeToString")
    check(violations == [], "A1 无自研 protobuf / wire 编码 / OTLPSpanExporter 门面")


def _a2() -> None:
    examples = REPO_ROOT / "harness" / "examples" / "B21F1"
    for name in ("phoenix.py", "openlit.py", "langfuse.py", "README.md"):
        check((examples / name).is_file(), f"A2 示例存在：{name}")
    env = {**os.environ, "PYTHONPATH": str(SRC_DIR), "PYTHONUTF8": "1"}
    for name in ("phoenix.py", "openlit.py", "langfuse.py"):
        proc = subprocess.run(
            [sys.executable, str(examples / name), "--help"],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        check(proc.returncode == 0 and "--endpoint" in proc.stdout, f"A2 --help 成功：{name}")


def _a3() -> None:
    text = (REPO_ROOT / "harness" / "examples" / "B21F1" / "README.md").read_text(encoding="utf-8")
    for marker in (
        "OpenLIT 旧路径 404",
        "https://docs.openlit.io/latest/overview",
        "as-of",
        "能力分工 / 重叠",
        "无默认推荐",
        "HTTP exporter 是**用户侧依赖**",
        "只连不嵌",
    ):
        check(marker in text, f"A3 文档标记：{marker}")


def _a4() -> None:
    code = """
from typing import TypedDict
from freegraph.graph import END, START, StateGraph
import sys
class S(TypedDict, total=False):
    x: int
b = StateGraph(S)
b.add_node('a', lambda s: {'x': 1})
b.add_edge(START, 'a')
b.add_edge('a', END)
assert b.compile().invoke({'x': 0})['x'] == 1
assert 'opentelemetry' not in sys.modules
assert 'grpc' not in sys.modules
print('ok')
"""
    env = {
        **os.environ,
        "PYTHONPATH": str(SRC_DIR),
        "PYTHONUTF8": "1",
        "OTEL_EXPORTER_OTLP_ENDPOINT": "http://127.0.0.1:4318",
        "LANGSMITH_TRACING": "true",
    }
    proc = subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    check(proc.returncode == 0 and proc.stdout.strip() == "ok", "A4 默认关闭 / 零 OTel import / 忽略 env")

    egress: list[Any] = []
    original_connect = socket.socket.connect
    original_create = socket.create_connection

    def connect(self: Any, address: Any, *args: Any, **kwargs: Any) -> Any:
        egress.append(address)
        return original_connect(self, address, *args, **kwargs)

    def create(address: Any, *args: Any, **kwargs: Any) -> Any:
        egress.append(address)
        return original_create(address, *args, **kwargs)

    socket.socket.connect = connect  # type: ignore[method-assign]
    socket.create_connection = create  # type: ignore[assignment]
    try:
        _graph().invoke({"x": 0})
    finally:
        socket.socket.connect = original_connect  # type: ignore[method-assign]
        socket.create_connection = original_create  # type: ignore[assignment]
    check(egress == [], "A4 默认路径框架出站 == 0")


def _a5_stub() -> None:
    recording = _RecordingExporter()
    exporter = OtlpExporter(exporter=recording)
    check(_graph(exporter).invoke({"x": 0}) == {"x": 2}, "A5 桩 exporter：图结果不变")
    check(recording.calls == 2 and len(recording.spans) == 2, "A5 桩 exporter：2 个完整 span")


def _a5_grpc() -> None:
    try:
        import grpc
        from opentelemetry.proto.collector.trace.v1 import (
            trace_service_pb2,
            trace_service_pb2_grpc,
        )
    except ImportError as exc:  # pragma: no cover - 环境未就绪
        raise RuntimeError(f"gRPC / OTel proto unavailable: {exc}") from exc

    class Servicer(trace_service_pb2_grpc.TraceServiceServicer):
        def __init__(self) -> None:
            self.requests: list[Any] = []

        def Export(self, request: Any, context: Any) -> Any:  # noqa: N802
            self.requests.append(request)
            return trace_service_pb2.ExportTraceServiceResponse()

    servicer = Servicer()
    server = grpc.server(ThreadPoolExecutor(max_workers=4))
    trace_service_pb2_grpc.add_TraceServiceServicer_to_server(servicer, server)
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    try:
        exporter = OtlpExporter(endpoint=f"127.0.0.1:{port}", insecure=True)
        check(_graph(exporter).invoke({"x": 0}) == {"x": 2}, "A5 最小 gRPC：图结果不变")
    finally:
        server.stop(0).wait()
    spans = [
        span
        for request in servicer.requests
        for resource in request.resource_spans
        for scope in resource.scope_spans
        for span in scope.spans
    ]
    check(len(servicer.requests) == 2 and len(spans) == 2, "A5 最小 gRPC：每 span 一次 Export")
    check(all(span.trace_id for span in spans), "A5 最小 gRPC：trace_id 非空")


# ── A5+ · SC-016 Phoenix wire 级真跑（2026-12-17 增量 · 裁定 22 · T062）──────

_PHOENIX_GRPC = ("127.0.0.1", 4317)
_PHOENIX_GRAPHQL = "http://127.0.0.1:6006/graphql"
_POLL_TIMEOUT = 30.0
_POLL_INTERVAL = 0.25
#: Phoenix 摄取时自行附加的派生观测键（非 freegraph 映射表产物 · 实测 2026-12-17）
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


class _PhoenixFakeModel:
    def invoke(self, value: Any) -> Any:
        return value


class _PhoenixFakeTool:
    name = "add"
    description = "add two numbers"

    def invoke(self, value: Any) -> Any:
        return value


class _DelegatingRecorder:
    """记录 Span / TraceRecord 并原样转发给 OtlpExporter（含 on_trace_record 鸭子扩展）。"""

    def __init__(self, inner: Any) -> None:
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


def _phoenix_graph(tracer: Any, token: str) -> Any:
    """普通节点 + 模型 / 工具 span + fan-out 双形态图（节点名带唯一 token）。"""
    fan = f"fan_{token}"
    worker = f"worker_{token}"

    def node_a(state: _State) -> dict[str, int]:
        invoke_model(_PhoenixFakeModel(), "hello")
        invoke_tool(_PhoenixFakeTool(), "hello")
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


def _phoenix_reachable() -> bool:
    try:
        socket.create_connection(_PHOENIX_GRPC, timeout=1).close()
    except OSError:
        return False
    return True


def _phoenix_gql(query: str, variables: dict[str, Any]) -> dict[str, Any]:
    req = urllib.request.Request(
        _PHOENIX_GRAPHQL,
        data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _phoenix_wait_trace(trace_id: str, expected_spans: int) -> dict[str, Any] | None:
    """轮询 Phoenix GraphQL 直到 trace 可见且 span 数齐全（摄取提交延迟实测 ~0.35s ·
    首查可能部分可见 ⇒ 等 ``numSpans >= expected_spans``；超时返回最后状态）。"""
    query = """
    query GetTrace($traceId: String!) {
      getTraceByOtelId(traceId: $traceId) {
        traceId
        numSpans
        spans(first: 100) { edges { node { spanId name parentId attributes } } }
      }
    }
    """
    deadline = time.monotonic() + _POLL_TIMEOUT
    last: dict[str, Any] | None = None
    while True:
        try:
            data = _phoenix_gql(query, {"traceId": trace_id})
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


def _flatten_attrs(raw: str | None) -> dict[str, Any]:
    """Phoenix GraphQL 的 attributes 为嵌套 JSON（点号键展开）⇒ 展平回点号键。"""
    if not raw:
        return {}
    flat: dict[str, Any] = {}

    def walk(prefix: str, obj: Any) -> None:
        if isinstance(obj, dict):
            for key, value in obj.items():
                child = f"{prefix}.{key}" if prefix else str(key)
                walk(child, value)
        else:
            flat[prefix] = obj

    walk("", json.loads(raw))
    return flat


def _span_id_hex(span_id: str) -> str:
    return hashlib.sha256(b"freegraph:span:" + span_id.encode("utf-8")).digest()[:8].hex()


def _fanout_id_hex(task_id: str) -> str:
    return hashlib.sha256(b"freegraph:fanout:" + task_id.encode("utf-8")).digest()[:8].hex()


def _a5_plus() -> None:
    """SC-016 · Phoenix wire 级验收（裁定 22 = A · 环境门控 · D-16）。

    不可达 ⇒ ``[SKIP]`` 登记（不计 failures · 总 rc 仍 0 · 末行 PASS 不变 ·
    MUST NOT 静默降级）；可达 ⇒ 真跑 + GraphQL 回读机读断言。
    """
    if not _phoenix_reachable():
        print(
            "[SKIP] SC-016 Phoenix 不可达（127.0.0.1:4317）· 登记待补项（manual-verification §6-4）"
        )
        return

    token = uuid.uuid4().hex[:8]
    thread_id = f"t-sc016-{token}"
    baseline = _phoenix_graph(None, token).invoke(
        {"x": 0}, config=RunConfig(thread_id=thread_id)
    )
    exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
    recorder = _DelegatingRecorder(exporter)
    result = _phoenix_graph(recorder, token).invoke(
        {"x": 0}, config=RunConfig(thread_id=thread_id)
    )

    check(result == baseline == {"x": 1}, "A5+ Phoenix：图结果不变")
    check(
        exporter.export_errors == 0 and exporter.last_error is None,
        "A5+ Phoenix：export_errors == 0",
    )

    run_ids = {span.run_id for span in recorder.spans}
    check(len(run_ids) == 1, "A5+ Phoenix：单一 run_id")
    if len(run_ids) != 1:
        return
    run_id = next(iter(run_ids))
    expected_trace_id = (
        hashlib.sha256(b"freegraph:run:" + run_id.encode("utf-8")).digest()[:16].hex()
    )
    trace = _phoenix_wait_trace(expected_trace_id, expected_spans=10)
    check(trace is not None, "A5+ Phoenix：trace 落 Phoenix（GraphQL 可见）")
    if trace is None:
        return
    check(trace["traceId"] == expected_trace_id, "A5+ Phoenix：trace_id == 预期派生值")
    check(
        trace["numSpans"] == 10,
        "A5+ Phoenix：numSpans == 10（7 节点/模型/工具 + 3 fan-out）",
    )

    actual = {edge["node"]["spanId"]: edge["node"] for edge in trace["spans"]["edges"]}
    expected: dict[str, dict[str, Any]] = {}
    for span in recorder.spans:
        expected[_span_id_hex(span.id)] = {
            "name": span.name,
            "parent": _span_id_hex(span.parent) if span.parent else None,
        }
    fanout_records = [
        r for r in recorder.records if getattr(r, "fanout", None) is not None
    ]
    for record in fanout_records:
        expected[_fanout_id_hex(record.task_id)] = {
            "name": f"fanout {record.fanout['target']}",
            "parent": _span_id_hex(record.span_id),
        }
    check(
        set(actual) == set(expected)
        and all(
            actual[sid]["name"] == exp["name"]
            and actual[sid]["parentId"] == exp["parent"]
            for sid, exp in expected.items()
        ),
        "A5+ Phoenix：父子树与执行一致（差异 == 0）",
    )

    attrs_ok = True
    for span in recorder.spans:
        flat = _flatten_attrs(actual.get(_span_id_hex(span.id), {}).get("attributes"))
        exp_attrs = dict(span.attributes)
        if isinstance(span.thread_id, str) and "gen_ai.conversation.id" not in exp_attrs:
            exp_attrs["gen_ai.conversation.id"] = span.thread_id
        if any(flat.get(key) != value for key, value in exp_attrs.items()):
            attrs_ok = False
        if not (set(flat) - set(exp_attrs)) <= _PHOENIX_ENRICHED_KEYS:
            attrs_ok = False
        if any(key.startswith("freegraph.") for key in flat):
            attrs_ok = False
    check(attrs_ok, "A5+ Phoenix：属性面 = 逐键直映射 + gen_ai.conversation.id 派生")

    fanout_ok = len(fanout_records) == 3
    for record in fanout_records:
        node = actual.get(_fanout_id_hex(record.task_id))
        flat = _flatten_attrs(node.get("attributes") if node else None)
        desc = record.fanout
        if not all(f"freegraph.fanout.{key}" in flat for key in _FANOUT_REQUIRED_KEYS):
            fanout_ok = False
            continue
        if flat["freegraph.fanout.producer_task_id"] != desc["producer_task_id"]:
            fanout_ok = False
        if flat["freegraph.fanout.target"] != desc["target"]:
            fanout_ok = False
        if flat["freegraph.fanout.send_index"] != desc["send_index"]:
            fanout_ok = False
        if flat["freegraph.fanout.timeout"] != json.dumps(
            desc["timeout"], ensure_ascii=False, sort_keys=True
        ):
            fanout_ok = False
        if flat["freegraph.fanout.arg"] != json.dumps(
            desc["arg"], ensure_ascii=False, sort_keys=True
        ):
            fanout_ok = False
        if desc.get("producer_node") is not None and (
            flat.get("freegraph.fanout.producer_node") != desc["producer_node"]
        ):
            fanout_ok = False
    check(fanout_ok, "A5+ Phoenix：fan-out span freegraph.fanout.* 5+1 键可见")


def main() -> int:
    run("A1", _a1)
    run("A2", _a2)
    run("A3", _a3)
    run("A4", _a4)
    run("A5-stub", _a5_stub)
    run("A5-grpc", _a5_grpc)
    run("A5+", _a5_plus)
    print(f"checks = {_CHECKS}, failures = {len(_FAILURES)}")
    if _FAILURES:
        print("B21F1 acceptance: FAIL")
        return 1
    print("B21F1 acceptance: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
