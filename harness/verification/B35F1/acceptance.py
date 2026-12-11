#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B35F1 · 一键验收（OTLP 生产验证与第三方对接）。

覆盖 A1–A6（= COMPAT B35F1 行小目标 + GAP-5 行）：

- A1 本地 stub 接收端实跑（gRPC 真 wire + 进程内）；
- A2 导出 span 正确（必带四项导出对应物 / semconv / 序列 / 空属性口径负向）；
- A3 三后端对接（示例生产级 + 数据级剖面形态）；
- A4 失败隔离四形态；
- A5 GAP-5 映射（5 必需键可见率 100% + producer_node 省略纪律 + 链路通）；
- A6 零出站 / 冻结面不变。

只依赖标准库 + freegraph（[otlp] 已安装）。退出码 0 = PASS · 1 = FAIL ·
2 = 环境未就绪。最后一行 MUST 打印 ``B35F1 acceptance: PASS|FAIL``。

完整判据套件见 ``tests/observability/test_b35f1_*.py``（本脚本是一键证明，
不是全量测试的替代）。
"""

from __future__ import annotations

import ast
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import tomllib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import fields as dataclass_fields
from pathlib import Path
from typing import Any, TypedDict

REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPO_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

try:
    from freegraph.contracts import PregelTask, TraceSink
    from freegraph.graph import END, START, Send, StateGraph
    from freegraph.observability import FileTraceStore, OtlpExporter, TraceRecord
    from freegraph.observability import invoke_model, invoke_tool
except ImportError as exc:  # pragma: no cover - 环境未就绪路径
    print(f"B35F1 acceptance: FAIL (environment: {exc})")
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


class _FakeTool:
    name = "add"
    description = "add two numbers"

    def invoke(self, value: Any) -> Any:
        return value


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


def _model_tool_graph(tracer: Any = None) -> Any:
    def node(state: _State) -> dict[str, int]:
        invoke_model(_Fake(), "hello")
        invoke_tool(_FakeTool(), "hello")
        return {"x": state.get("x", 0) + 1}

    builder = StateGraph(_State)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder.compile(tracer=tracer)


class _RecordingExporter:
    """进程内 stub exporter（exporter= 模式数据契约）。"""

    def __init__(self) -> None:
        self.spans: list[Any] = []
        self.calls = 0

    def export(self, spans: Any) -> None:
        self.calls += 1
        self.spans.extend(spans)
        return None


class _StubServicer:
    """内联故障注入逻辑（B21F1 先例 · servicer 注册在 `_start_server` 内完成）。"""

    def __init__(self, fault: str = "none") -> None:
        self.requests: list[Any] = []
        self.fault = fault
        self.gate = threading.Event()

    def handle(self, request: Any, context: Any) -> Any:  # noqa: N802
        from opentelemetry.proto.collector.trace.v1 import trace_service_pb2

        if self.fault == "timeout":
            self.gate.wait(timeout=60)
            return trace_service_pb2.ExportTraceServiceResponse()
        self.requests.append(request)
        if self.fault == "raise_midway":
            raise RuntimeError("b35f1 acceptance injected failure")
        if self.fault.startswith("reject_after:"):
            limit = int(self.fault.split(":", 1)[1])
            if len(self.requests) > limit:
                import grpc

                context.abort(grpc.StatusCode.RESOURCE_EXHAUSTED, "injected")
        return trace_service_pb2.ExportTraceServiceResponse()


def _start_server(stub: _StubServicer) -> tuple[Any, int]:
    import grpc
    from opentelemetry.proto.collector.trace.v1 import trace_service_pb2_grpc

    class Servicer(trace_service_pb2_grpc.TraceServiceServicer):
        def Export(self, request: Any, context: Any) -> Any:  # noqa: N802
            return stub.handle(request, context)

    server = grpc.server(ThreadPoolExecutor(max_workers=4))
    trace_service_pb2_grpc.add_TraceServiceServicer_to_server(Servicer(), server)
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    return server, port


def _wire_spans(requests: list[Any]) -> list[Any]:
    return [
        span
        for request in requests
        for resource in request.resource_spans
        for scope in resource.scope_spans
        for span in scope.spans
    ]


def _wire_attrs(span: Any) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for kv in span.attributes:
        value = kv.value
        kind = value.WhichOneof("value")
        out[kv.key] = (
            value.string_value
            if kind == "string_value"
            else value.int_value
            if kind == "int_value"
            else value.bool_value
            if kind == "bool_value"
            else value.double_value
            if kind == "double_value"
            else None
        )
    return out


# ── A1 · stub 接收端实跑 ──────────────────────────────────────────────


def _a1() -> None:
    # gRPC 真 wire（主力）
    servicer = _StubServicer()
    server, port = _start_server(servicer)
    try:
        exporter = OtlpExporter(endpoint=f"127.0.0.1:{port}", insecure=True, timeout=5.0)
        result = _fanout_graph(exporter).invoke({"x": 0})
        check(result == {"x": 0}, "A1 gRPC：图结果不变")
    finally:
        servicer.gate.set()
        server.stop(0).wait()
    spans = _wire_spans(servicer.requests)
    check(len(spans) == 7, "A1 gRPC：实收 7 个 span（4 节点 + 3 fan-out）")
    check(all(span.trace_id for span in spans), "A1 gRPC：trace_id 非空")
    names = sorted(span.name for span in spans)
    check(
        names == ["fan", "fanout worker", "fanout worker", "fanout worker",
                  "worker", "worker", "worker"],
        "A1 gRPC：span 名称序列正确",
    )
    # 进程内（补充 · exporter= 数据契约）
    recording = _RecordingExporter()
    exporter2 = OtlpExporter(exporter=recording)
    check(_fanout_graph(exporter2).invoke({"x": 0}) == {"x": 0}, "A1 进程内：图结果不变")
    check(len(recording.spans) == 7, "A1 进程内：实收 7 个 span")


# ── A2 · 导出 span 正确 ───────────────────────────────────────────────


def _a2() -> None:
    recording = _RecordingExporter()
    _fanout_graph(OtlpExporter(exporter=recording)).invoke({"x": 0})
    spans = recording.spans
    ids = {format(span.context.span_id, "016x") for span in spans}
    trace_ids = {format(span.context.trace_id, "032x") for span in spans}
    check(len(trace_ids) == 1 and int(trace_ids.pop(), 16) != 0,
          "A2 必带四项对应物：run_id ⇒ 同 run 同 trace_id（非零）")
    ok_times = all(
        span.start_time > 0 and span.end_time >= span.start_time for span in spans
    )
    check(ok_times, "A2 时间结构：start > 0 · end >= start（纳秒）")
    fanouts = [span for span in spans if span.name.startswith("fanout ")]
    worker_ids = {
        format(span.context.span_id, "016x") for span in spans if span.name == "worker"
    }
    check(
        len(fanouts) == 3
        and {format(span.parent.span_id, "016x") for span in fanouts} == worker_ids,
        "A2 父子：fan-out span 父 = 该任务节点 span（1:1）",
    )
    check(all(span.parent is None or format(span.parent.span_id, "016x") in ids
              for span in spans), "A2 父链全部可解析")
    # semconv + 空属性口径 + checkpoint_id 负向（模型/工具图）
    recording2 = _RecordingExporter()
    _model_tool_graph(OtlpExporter(exporter=recording2)).invoke({"x": 0})
    spans2 = recording2.spans
    check(len(spans2) == 3, "A2 模型/工具图：3 个 span（节点 + chat + execute_tool）")
    node_span = next(span for span in spans2 if span.name == "a")
    check(node_span.attributes == {}, "A2 空属性口径：节点 span attributes == {}")
    chat = next(span for span in spans2 if span.name.startswith("chat"))
    check(
        chat.attributes.get("gen_ai.operation.name") == "chat",
        "A2 semconv：gen_ai.operation.name 原样保留",
    )
    all_attrs = {key for span in spans2 + spans for key in span.attributes}
    check(not any("checkpoint" in key for key in all_attrs),
          "A2 负向：checkpoint_id 类私有属性不出现（B21F1 锁定）")
    check(not any(key.startswith("freegraph.") for key in
                  {k for span in spans2 for k in span.attributes}),
          "A2 负向：节点/模型/工具 span 无 freegraph.* 私有前缀")


# ── A3 · 三后端对接（示例生产级 + 数据级剖面形态）────────────────────


def _a3() -> None:
    examples = REPO_ROOT / "harness" / "examples" / "B21F1"
    env = {**os.environ, "PYTHONPATH": str(SRC_DIR), "PYTHONUTF8": "1"}
    for name in ("phoenix.py", "openlit.py", "langfuse.py"):
        proc = subprocess.run(
            [sys.executable, str(examples / name), "--help"],
            cwd=str(REPO_ROOT), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=120,
        )
        check(proc.returncode == 0 and "--endpoint" in proc.stdout,
              f"A3 示例 --help 成功：{name}")
        text = (examples / name).read_text(encoding="utf-8")
        check("Send(" in text and "freegraph.fanout" in text,
              f"A3 示例含 fan-out 场景：{name}")
    readme = (examples / "README.md").read_text(encoding="utf-8")
    for marker in (
        "freegraph.fanout.producer_task_id",
        "第四方通用口径",
        "as-of 2026-12-11",
        "不支持 gRPC",
        "5+1 键字段清单",
    ):
        check(marker in readme, f"A3 README 标记：{marker}")
    # 数据级剖面形态（Langfuse/OpenLIT/第四方公分母：完整时间戳 + 标量属性 + 5 键）
    recording = _RecordingExporter()
    _fanout_graph(OtlpExporter(exporter=recording)).invoke({"x": 0})
    scalars = (str, bool, int, float, bytes)
    shape_ok = True
    for span in recording.spans:
        if not (span.start_time > 0 and span.end_time > 0):
            shape_ok = False
        for value in span.attributes.values():
            if not (isinstance(value, scalars)
                    or (isinstance(value, list)
                        and all(isinstance(item, scalars) for item in value))):
                shape_ok = False
    check(shape_ok, "A3 剖面形态：完整时间戳 + 标量属性（三后端摄取公分母）")


# ── A4 · 失败隔离四形态 ───────────────────────────────────────────────


def _a4() -> None:
    # 形态 1：端点不可达
    exporter = OtlpExporter(endpoint="127.0.0.1:1", insecure=True, timeout=0.5)
    check(_fanout_graph(exporter).invoke({"x": 0}) == {"x": 0},
          "A4 不可达：图照常跑完")
    check(exporter.export_errors > 0 and exporter.last_error is not None,
          "A4 不可达：失败仅记录（诊断面）")
    # 形态 2：超时（servicer 阻塞 + 短 timeout）
    servicer = _StubServicer(fault="timeout")
    server, port = _start_server(servicer)
    try:
        exporter2 = OtlpExporter(
            endpoint=f"127.0.0.1:{port}", insecure=True, timeout=0.1
        )
        check(_fanout_graph(exporter2).invoke({"x": 0}) == {"x": 0},
              "A4 超时：图照常跑完")
        check(exporter2.export_errors > 0, "A4 超时：失败仅记录")
    finally:
        servicer.gate.set()
        server.stop(0).wait()
    # 形态 3：半程拒绝（reject_after:1 · fan 成功 · worker 全拒 ⇒ fan-out 孤儿门控）
    servicer3 = _StubServicer(fault="reject_after:1")
    server3, port3 = _start_server(servicer3)
    try:
        exporter3 = OtlpExporter(
            endpoint=f"127.0.0.1:{port3}", insecure=True, timeout=5.0
        )
        check(_fanout_graph(exporter3).invoke({"x": 0}) == {"x": 0},
              "A4 半程拒绝：图照常跑完")
        check(exporter3.export_errors == 3, "A4 半程拒绝：3 个 worker 失败被记录")
        names = sorted(span.name for span in _wire_spans(servicer3.requests))
        check(not any(name.startswith("fanout ") for name in names),
              "A4 半程拒绝：fan-out 孤儿门控（节点失败 ⇒ 不尝试）")
    finally:
        servicer3.gate.set()
        server3.stop(0).wait()
    # 形态 4：导出中途异常（servicer raise ⇒ UNKNOWN）
    servicer4 = _StubServicer(fault="raise_midway")
    server4, port4 = _start_server(servicer4)
    try:
        exporter4 = OtlpExporter(
            endpoint=f"127.0.0.1:{port4}", insecure=True, timeout=5.0
        )
        check(_fanout_graph(exporter4).invoke({"x": 0}) == {"x": 0},
              "A4 中途异常：图照常跑完")
        check(exporter4.export_errors == 4, "A4 中途异常：4 个节点失败被记录")
    finally:
        servicer4.gate.set()
        server4.stop(0).wait()
    # 进程内隔离：fan-out 失败不影响节点 span（逐 span 隔离）
    class _FanoutFailing:
        def __init__(self) -> None:
            self.spans: list[Any] = []
            self.failures = 0

        def export(self, spans: Any) -> Any:
            if any(span.name.startswith("fanout ") for span in spans):
                self.failures += 1
                raise RuntimeError("injected fan-out failure")
            self.spans.extend(spans)
            return None

    stub = _FanoutFailing()
    exporter5 = OtlpExporter(exporter=stub)
    check(_fanout_graph(exporter5).invoke({"x": 0}) == {"x": 0},
          "A4 fan-out 失败：图照常跑完")
    check(stub.failures == 3 and len(stub.spans) == 4,
          "A4 fan-out 失败：3 次 fan-out 失败 · 4 个节点 span 不受影响")


# ── A5 · GAP-5 映射（5 键可见 + 省略纪律 + 链路通）───────────────────


def _a5() -> None:
    # wire 级 5 必需键可见率 100%
    servicer = _StubServicer()
    server, port = _start_server(servicer)
    try:
        exporter = OtlpExporter(endpoint=f"127.0.0.1:{port}", insecure=True, timeout=5.0)
        _fanout_graph(exporter).invoke({"x": 0})
    finally:
        servicer.gate.set()
        server.stop(0).wait()
    fanout_wire = [
        span for span in _wire_spans(servicer.requests)
        if span.name.startswith("fanout ")
    ]
    required = {
        "freegraph.fanout.producer_task_id",
        "freegraph.fanout.target",
        "freegraph.fanout.send_index",
        "freegraph.fanout.timeout",
        "freegraph.fanout.arg",
    }
    visible = all(required <= set(_wire_attrs(span)) for span in fanout_wire)
    check(len(fanout_wire) == 3 and visible,
          "A5 wire 级：3 个 fan-out span · 5 必需键可见率 100%")
    # producer_node 省略纪律（映射级 · L2 描述符恒带 producer_node ⇒ 省略走防御路径）
    from freegraph.contracts.trace import Span
    from freegraph.observability._otlp_fanout import map_fanout_span
    from freegraph.observability._otlp_mapping import map_span

    span = Span(
        id="acc-node-1", name="worker", attributes={}, parent=None,
        start_time="2026-12-11T00:00:00.000000000+00:00",
        end_time="2026-12-11T00:00:01.000000000+00:00",
        context={}, thread_id=None, run_id="acc-run", node="worker",
        checkpoint_id=None,
    )
    node_readable = map_span(span).readable
    result = map_fanout_span(
        {"producer_task_id": "fan", "target": "worker", "send_index": 0,
         "timeout": None, "arg": {}},
        run_id="acc-run", task_id="worker:0", node_span_id="acc-node-1",
        node_readable=node_readable,
    )
    check(
        result.readable is not None
        and "freegraph.fanout.producer_node" not in result.readable.attributes
        and len(result.readable.attributes) == 5,
        "A5 producer_node 省略纪律（未带 ⇒ 省略 · 不伪造）",
    )
    # 链路通（SC-000）：JSONL + 查询结果原样含 fanout
    with tempfile.TemporaryDirectory() as tmp:
        store = FileTraceStore(Path(tmp) / "traces")
        _fanout_graph(store).invoke({"x": 0})
        rows: list[dict[str, Any]] = []
        for path in sorted((Path(tmp) / "traces").glob("trace-*.jsonl")):
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    rows.append(json.loads(line))
        records = [row for row in rows if row.get("kind") == "trace_record"]
        fanout_rows = [row for row in records if row.get("fanout") is not None]
        check(
            len(records) == 4 and len(fanout_rows) == 3,
            "A5 链路通：JSONL 4 条记录 · 3 条 fan-out 原样含 fanout",
        )
        query_rows = [
            row for row in store.query() if row.get("kind") == "trace_record"
        ]
        check(
            len([row for row in query_rows if row.get("fanout") is not None]) == 3,
            "A5 链路通：查询结果原样含 fanout（3 条）",
        )


# ── A6 · 零出站 / 冻结面不变 ──────────────────────────────────────────


def _a6() -> None:
    # 默认关闭（subprocess · fan-out 图 + env 噪声）
    code = """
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
    env = {
        **os.environ,
        "PYTHONPATH": str(SRC_DIR),
        "PYTHONUTF8": "1",
        "OTEL_EXPORTER_OTLP_ENDPOINT": "http://127.0.0.1:4318",
        "LANGSMITH_TRACING": "true",
    }
    proc = subprocess.run(
        [sys.executable, "-c", code],
        env=env, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=120,
    )
    check(proc.returncode == 0 and proc.stdout.strip() == "ok",
          "A6 默认关闭：fan-out 图零 OTel import / 忽略 env")
    # 默认路径框架出站 == 0（socket spy）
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
        _fanout_graph().invoke({"x": 0})
    finally:
        socket.socket.connect = original_connect  # type: ignore[method-assign]
        socket.create_connection = original_create  # type: ignore[assignment]
    check(egress == [], "A6 默认路径（含 fan-out 图）框架出站 == 0")
    # 冻结面抽验
    check(len(dataclass_fields(TraceRecord)) == 14, "A6 冻结面：TraceRecord 14 字段")
    import freegraph.observability as observability

    check(
        set(observability.__all__) == {
            "FileTraceStore", "OtlpExporter", "SpanProducer", "SqliteTraceStore",
            "TraceRecord", "current_span", "invoke_model", "invoke_tool",
        },
        "A6 冻结面：observability.__all__ 不变（无新公开符号）",
    )
    check(
        sorted(name for name in vars(TraceSink) if not name.startswith("_"))
        == ["current_span", "on_span_end", "on_span_start"],
        "A6 冻结面：TraceSink 协议仍 3 方法",
    )
    check(len(PregelTask._fields) == 7, "A6 冻结面：PregelTask 7 字段")
    project = tomllib.loads(
        (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    )["project"]
    check(project["dependencies"] == [], "A6 依赖面：基础安装 dependencies == []")
    check(
        set(project["optional-dependencies"]) == {"otlp"},
        "A6 依赖面：无新 extra（仍只有 otlp）",
    )
    # 无自研编码（全 src AST）
    violations: list[str] = []
    for path in sorted((SRC_DIR / "freegraph").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if "SerializeToString" in text or "OTLPSpanExporter" in text:
            violations.append(path.name)
        tree = ast.parse(text, filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("google.protobuf"):
                        violations.append(f"{path.name}: {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                if node.module.startswith("google.protobuf"):
                    violations.append(f"{path.name}: {node.module}")
    check(violations == [], "A6 无自研 protobuf / wire 编码")


def main() -> int:
    run("A1", _a1)
    run("A2", _a2)
    run("A3", _a3)
    run("A4", _a4)
    run("A5", _a5)
    run("A6", _a6)
    print(f"checks = {_CHECKS}, failures = {len(_FAILURES)}")
    if _FAILURES:
        print("B35F1 acceptance: FAIL")
        return 1
    print("B35F1 acceptance: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
