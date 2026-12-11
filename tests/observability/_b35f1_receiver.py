# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B35F1 · 共享验证接收端基础设施（FR-001 / FR-004 / FR-005 · 非 test_ 前缀 helper）。

契约：`specs/b35f1-otlp-production-validation/contracts/receiver-stub-contract.md`。

组件：

1. :class:`GrpcStubReceiver` —— gRPC stub server（B21F1 ``test_b21f1_transport.py``
   servicer 模式 · 真 OTLP wire · 故障注入四模式 · 只绑定 ``127.0.0.1``）；
2. :class:`InProcessStubExporter` —— 进程内假用户 exporter（``exporter=`` 模式
   数据契约 · B21F1 ``RecordingSpanExporter`` 先例）；
3. :func:`normalize_wire_span` / :func:`normalize_readable_span` —— wire（protobuf）
   与 SDK 对象（``ReadableSpan``）两种实收形态的统一视图 :class:`ViewSpan`；
4. 剖面断言 ×4（Phoenix / Langfuse / OpenLIT / 第四方 · §4 表）。

**缺组件不 pip**：``grpcio`` / ``opentelemetry-proto`` 均已在 ``[otlp]`` 闭包内；
本模块由测试文件在 ``pytest.importorskip`` 之后 import（缺席即 skip · 不把
extra 变必需）。验证代码不进发行包。
"""

from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

import grpc
from opentelemetry.proto.collector.trace.v1 import (
    trace_service_pb2,
    trace_service_pb2_grpc,
)

__all__ = [
    "GrpcStubReceiver",
    "InProcessStubExporter",
    "ViewSpan",
    "assert_fourth_party_profile",
    "assert_fanout_key_shape",
    "assert_langfuse_profile",
    "assert_openlit_profile",
    "assert_phoenix_profile",
    "fanout_spans_of",
    "normalize_readable_span",
    "normalize_wire_span",
]

#: fan-out 5 必需键（B11F1 §C.4 冻结 · 不得增删改名）
FANOUT_REQUIRED_KEYS = (
    "freegraph.fanout.producer_task_id",
    "freegraph.fanout.target",
    "freegraph.fanout.send_index",
    "freegraph.fanout.timeout",
    "freegraph.fanout.arg",
)
FANOUT_OPTIONAL_KEY = "freegraph.fanout.producer_node"
FANOUT_NAME_PREFIX = "fanout "

#: OTLP wire ``SPAN_KIND_*`` → OTel SDK ``SpanKind.*`` 值（两枚举偏移不同 · 归一用）
_PB_KIND_TO_SDK = {0: 0, 1: 0, 2: 1, 3: 2, 4: 3, 5: 4}


# ── 统一视图（wire protobuf ↔ ReadableSpan 双形态归一）────────────────


@dataclass(frozen=True, slots=True)
class ViewSpan:
    """剖面断言用的统一 span 视图（hex 字符串身份 · 纳秒时间 · 标量属性）。"""

    name: str
    kind: int
    trace_id_hex: str
    span_id_hex: str
    parent_id_hex: str
    start_ns: int
    end_ns: int
    attributes: dict[str, Any]


def _kv_value(value: Any) -> Any:
    """OTLP KVAny → Python 标量 / 标量数组（wire 侧属性提取）。"""
    kind = value.WhichOneof("value")
    if kind == "string_value":
        return value.string_value
    if kind == "int_value":
        return value.int_value
    if kind == "bool_value":
        return value.bool_value
    if kind == "double_value":
        return value.double_value
    if kind == "bytes_value":
        return value.bytes_value
    if kind == "array_value":
        return [_kv_value(item) for item in value.array_value.values]
    return None


def normalize_wire_span(pb_span: Any) -> ViewSpan:
    """protobuf wire span → :class:`ViewSpan`。

    ``kind`` 归一为 **OTel SDK 枚举值**（与 :func:`normalize_readable_span` 同语义）：
    OTLP ``SPAN_KIND_*``（UNSPECIFIED=0 / INTERNAL=1 / SERVER=2 / CLIENT=3 /
    PRODUCER=4 / CONSUMER=5）→ SDK ``SpanKind.*``（INTERNAL=0 / SERVER=1 /
    CLIENT=2 / PRODUCER=3 / CONSUMER=4）。
    """
    return ViewSpan(
        name=pb_span.name,
        kind=_PB_KIND_TO_SDK.get(int(pb_span.kind), 0),
        trace_id_hex=pb_span.trace_id.hex(),
        span_id_hex=pb_span.span_id.hex(),
        parent_id_hex=pb_span.parent_span_id.hex(),
        start_ns=int(pb_span.start_time_unix_nano),
        end_ns=int(pb_span.end_time_unix_nano),
        attributes={kv.key: _kv_value(kv.value) for kv in pb_span.attributes},
    )


def normalize_readable_span(readable: Any) -> ViewSpan:
    """OTel SDK ``ReadableSpan`` → :class:`ViewSpan`（进程内实收）。"""
    kind = readable.kind
    return ViewSpan(
        name=readable.name,
        kind=kind.value if hasattr(kind, "value") else int(kind),
        trace_id_hex=format(readable.context.trace_id, "032x"),
        span_id_hex=format(readable.context.span_id, "016x"),
        parent_id_hex=(
            format(readable.parent.span_id, "016x") if readable.parent is not None else ""
        ),
        start_ns=int(readable.start_time),
        end_ns=int(readable.end_time),
        attributes=dict(readable.attributes),
    )


# ── 剖面断言（FR-004 · 数据级 · as-of 见 backend-integration-contract §1）──


def _is_scalar_or_scalar_array(value: Any) -> bool:
    if isinstance(value, (str, bool, int, float, bytes)):
        return True
    if isinstance(value, list):
        return all(isinstance(item, (str, bool, int, float, bytes)) for item in value)
    return False


def fanout_spans_of(views: list[ViewSpan]) -> list[ViewSpan]:
    """筛选 fan-out span（name 前缀 ``"fanout "`` · B35F1 载体命名）。"""
    return [view for view in views if view.name.startswith(FANOUT_NAME_PREFIX)]


def assert_fanout_key_shape(view: ViewSpan) -> None:
    """5 必需键可见 + 值类型 / JSON 口径合规 + ``producer_node`` 省略纪律。"""
    attrs = view.attributes
    for key in FANOUT_REQUIRED_KEYS:
        assert key in attrs, f"{view.name}: 缺必需键 {key}"
    assert isinstance(attrs["freegraph.fanout.producer_task_id"], str)
    assert isinstance(attrs["freegraph.fanout.target"], str)
    send_index = attrs["freegraph.fanout.send_index"]
    assert isinstance(send_index, int) and not isinstance(send_index, bool)
    # timeout / arg = 强制 JSON 字符串（D-05）· 可解析
    timeout_text = attrs["freegraph.fanout.timeout"]
    assert isinstance(timeout_text, str)
    json.loads(timeout_text)
    arg_text = attrs["freegraph.fanout.arg"]
    assert isinstance(arg_text, str)
    json.loads(arg_text)
    # producer_node：缺 ⇒ 属性不出现（MUST NOT 伪造）；有 ⇒ str
    if FANOUT_OPTIONAL_KEY in attrs:
        assert isinstance(attrs[FANOUT_OPTIONAL_KEY], str)


def _assert_valid_ids(views: list[ViewSpan]) -> None:
    for view in views:
        assert len(view.trace_id_hex) == 32 and int(view.trace_id_hex, 16) != 0
        assert len(view.span_id_hex) == 16 and int(view.span_id_hex, 16) != 0


def assert_phoenix_profile(views: list[ViewSpan]) -> int:
    """Phoenix（``endpoint=`` gRPC 真 wire）：5+1 键 + id 有效 + 父链可解析 + 时间完整。"""
    assert views, "Phoenix 剖面：无实收 span"
    _assert_valid_ids(views)
    ids = {view.span_id_hex for view in views}
    for view in views:
        assert view.start_ns > 0 and view.end_ns >= view.start_ns, f"时间不完整: {view.name}"
        if view.parent_id_hex:
            assert view.parent_id_hex in ids, f"父链不可解析: {view.name}"
    fanouts = fanout_spans_of(views)
    assert fanouts, "Phoenix 剖面：无 fan-out span"
    for view in fanouts:
        assert_fanout_key_shape(view)
    return len(fanouts)


def assert_langfuse_profile(views: list[ViewSpan]) -> int:
    """Langfuse（``exporter=`` 进程内）：每 span 完整时间戳 + root span 存在 + 标量属性 + 5+1 键。

    依据（as-of 2026-12-11 · langfuse.com/integrations/native/opentelemetry）：
    「Send both fields on every span」·「requires that a root span is sent」·
    「OTEL attributes support scalar values and arrays of scalar values」。
    """
    assert views, "Langfuse 剖面：无实收 span"
    assert any(not view.parent_id_hex for view in views), "Langfuse 剖面：缺 root span"
    for view in views:
        assert view.start_ns > 0 and view.end_ns > 0, f"时间戳不齐全: {view.name}"
        for key, value in view.attributes.items():
            assert _is_scalar_or_scalar_array(value), f"非标量属性: {view.name}.{key}"
    fanouts = fanout_spans_of(views)
    assert fanouts, "Langfuse 剖面：无 fan-out span"
    for view in fanouts:
        assert_fanout_key_shape(view)
    return len(fanouts)


def assert_openlit_profile(views: list[ViewSpan]) -> int:
    """OpenLIT（``exporter=`` 进程内）：OTLP 标准形态（完整时间戳 + 标量属性）+ 5+1 键。"""
    assert views, "OpenLIT 剖面：无实收 span"
    for view in views:
        assert view.start_ns > 0 and view.end_ns >= view.start_ns, f"时间不完整: {view.name}"
        for key, value in view.attributes.items():
            assert _is_scalar_or_scalar_array(value), f"非标量属性: {view.name}.{key}"
    fanouts = fanout_spans_of(views)
    assert fanouts, "OpenLIT 剖面：无 fan-out span"
    for view in fanouts:
        assert_fanout_key_shape(view)
    return len(fanouts)


def assert_fourth_party_profile(views: list[ViewSpan]) -> int:
    """第四方（纯 OTLP 标准基线）：id 有效 + 父上下文一致 + KV 类型合规 + 5+1 键。"""
    assert views, "第四方剖面：无实收 span"
    _assert_valid_ids(views)
    ids = {view.span_id_hex for view in views}
    for view in views:
        if view.parent_id_hex:
            assert view.parent_id_hex in ids, f"父上下文不一致: {view.name}"
        for key, value in view.attributes.items():
            assert _is_scalar_or_scalar_array(value), f"KV 类型不合规: {view.name}.{key}"
    fanouts = fanout_spans_of(views)
    assert fanouts, "第四方剖面：无 fan-out span"
    for view in fanouts:
        assert_fanout_key_shape(view)
    return len(fanouts)


# ── gRPC stub server（主力 · 故障注入四模式）──────────────────────────


class _Servicer(trace_service_pb2_grpc.TraceServiceServicer):
    def __init__(self, receiver: GrpcStubReceiver) -> None:
        self._receiver = receiver

    def Export(self, request: Any, context: Any) -> Any:  # noqa: N802 - gRPC API
        self._receiver._handle(request, context)  # noqa: SLF001 - 同模块协作
        return trace_service_pb2.ExportTraceServiceResponse()


class GrpcStubReceiver:
    """源码内置 gRPC stub 接收端（真 OTLP wire · 只绑定 ``127.0.0.1``）。

    故障注入（``fault`` 属性 · FR-005 四形态）：

    - ``"none"``（默认）：全部请求成功记录；
    - ``"timeout"``：handler 阻塞于内部 ``Event``（``stop()`` 必释放）——
      客户端 deadline（``OtlpExporter(timeout=...)``）先行触发；
    - ``"reject_after:N"``：前 N 个请求成功，第 N+1 个起返
      ``RESOURCE_EXHAUSTED``；
    - ``"raise_midway"``：handler 内 raise ⇒ gRPC ``UNKNOWN``；
    - ``unreachable`` 形态**无需本类**：exporter 指向未监听端口即可。
    """

    def __init__(self) -> None:
        self.requests: list[Any] = []
        self.fault: str = "none"
        self._gate = threading.Event()
        self._server: Any = None
        self.port: int = 0

    @property
    def endpoint(self) -> str:
        return f"127.0.0.1:{self.port}"

    def start(self) -> int:
        self._server = grpc.server(ThreadPoolExecutor(max_workers=4))
        trace_service_pb2_grpc.add_TraceServiceServicer_to_server(
            _Servicer(self), self._server
        )
        self.port = self._server.add_insecure_port("127.0.0.1:0")
        self._server.start()
        return self.port

    def stop(self) -> None:
        """必调（finally）：释放阻塞 handler + 停 server（资源不泄漏）。"""
        self._gate.set()
        if self._server is not None:
            self._server.stop(0).wait()
            self._server = None

    def spans(self) -> list[Any]:
        """requests 逐层展平（resource_spans → scope_spans → spans）。"""
        out: list[Any] = []
        for request in self.requests:
            for resource_spans in request.resource_spans:
                for scope_spans in resource_spans.scope_spans:
                    out.extend(scope_spans.spans)
        return out

    def views(self) -> list[ViewSpan]:
        return [normalize_wire_span(span) for span in self.spans()]

    def _handle(self, request: Any, context: Any) -> None:  # noqa: SLF001
        if self.fault == "timeout":
            self._gate.wait(timeout=60)
            return
        self.requests.append(request)
        if self.fault == "raise_midway":
            raise RuntimeError("b35f1 injected: mid-export failure")
        if self.fault.startswith("reject_after:"):
            limit = int(self.fault.split(":", 1)[1])
            if len(self.requests) > limit:
                context.abort(
                    grpc.StatusCode.RESOURCE_EXHAUSTED,
                    "b35f1 injected: rejection",
                )


# ── 进程内 stub exporter（补充 · exporter= 模式数据契约）──────────────


class InProcessStubExporter:
    """假用户 exporter（B21F1 ``RecordingSpanExporter`` 先例 · 可注入失败）。

    ``export()`` 返回 ``None`` = 成功（B21F1 口径：``None != SpanExportResult.FAILURE``）；
    ``result=SpanExportResult.FAILURE`` 或 ``raise_on=...`` 注入失败。
    """

    def __init__(self, *, result: Any = None, raise_on: BaseException | None = None) -> None:
        self.spans: list[Any] = []
        self.calls = 0
        self._result = result
        self._raise_on = raise_on

    def export(self, spans: Any) -> Any:
        self.calls += 1
        if self._raise_on is not None:
            raise self._raise_on
        self.spans.extend(spans)
        return self._result
