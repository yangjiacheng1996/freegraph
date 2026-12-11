# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L5 可观测层 · **fan-out → 专用 fan-out span 映射**（B35F1 · 内部模块）。

纯映射：fan-out 规范描述符（``TraceRecord.fanout`` · B11F1 §C.1 冻结 · 5 必需键 +
可选 ``producer_node``）→ **专用 fan-out span**（``ReadableSpan`` · 载体已拍板
2026-12-11 · Langfuse 数据模型无 span-event 摄取面 ⇒ span 属性是三后端唯一的
公分母摄取面）。

**边界**：本模块是 ``freegraph.fanout.*`` 属性前缀的**唯一**落点（B11F1 §C.4
冻结字段名）；B21F1「Span 映射无私有前缀」纪律对 ``_otlp_mapping.map_span``
继续成立（两个映射面互不渗透 · ``test_b21f1_contracts.py::
test_mapping_does_not_reference_trace_record`` 守卫）。

**身份派生**（沿用 B21F1 D-05 模式）：``trace_id`` 复用 ``trace_id_for(run_id)``
（与节点 span 同 trace）；``span_id`` = SHA-256(``"freegraph:fanout:" + task_id``)
前 8 字节（**新前缀** · 避免与节点 span 的 ``"freegraph:span:"`` 哈希域碰撞）。
时间经 ``TraceRecord.span_id`` 与节点 span join（``TraceRecord`` 无时间戳字段）。

**失败口径**：任何映射失败 ⇒ ``MappingResult(skip_reason=...)`` · **绝不抛出**
（B11F1 零副作用口径 · spec FR-003）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.trace import SpanContext, SpanKind, Status, StatusCode

from ._otlp_mapping import (
    MappingResult,
    _RESOURCE,
    _SCOPE,
    _TRACE_FLAGS,
    trace_id_for,
)

__all__ = ["fanout_span_id_for", "map_fanout_span"]

#: 5 必需键（B11F1 §C.1/I-EXPORT-2/3 冻结 · ``timeout`` 键恒在）
_REQUIRED_KEYS = ("producer_task_id", "target", "send_index", "timeout", "arg")

_PREFIX_FANOUT = "freegraph.fanout."
_FANOUT_NAME_PREFIX = "fanout "


def fanout_span_id_for(task_id: str) -> int:
    """稳定 fan-out ``span_id``：``sha256("freegraph:fanout:" + task_id)`` 前 8 字节。

    新前缀（``"freegraph:fanout:"``）与节点 span 的 ``"freegraph:span:"``（B21F1
    D-05）哈希域分离；``task_id`` 每任务唯一（I-EXPORT-4）⇒ 稳定且唯一。
    """
    digest = hashlib.sha256(b"freegraph:fanout:" + task_id.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def _fanout_json_text(value: Any) -> str:
    """强制 JSON 字符串（D-05）：``json.dumps(ensure_ascii=False, sort_keys=True)``。

    ``None`` ⇒ ``"null"``（``json.dumps`` 天然满足 I-EXPORT-2）；序列化异常 ⇒
    ``str(value)`` 兜底（对齐 B21F1 ``_normalize_value`` 惯例 · **绝不抛出**）。
    """
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    except Exception:  # noqa: BLE001 - 映射失败绝不抛出（B11F1 零副作用）
        return str(value)


def map_fanout_span(
    record_fanout: Mapping[str, Any],
    *,
    run_id: str,
    task_id: str,
    node_span_id: str,
    node_readable: ReadableSpan,
) -> MappingResult:
    """fan-out 描述符 → 专用 fan-out span（纯映射 · 绝不抛出）。

    契约：``contracts/fanout-otlp-mapping-contract.md`` §2–§3 · data-model §3。

    - ``name = f"fanout {target}"``（对齐 B18F1 ``chat {model}`` 模式）；
    - ``kind = INTERNAL`` · ``status = UNSET``（冻结 5+1 键不含 error）；
    - ``trace_id`` 与节点 span 同源（``trace_id_for(run_id)`` · 防御性核对）；
    - ``span_id = fanout_span_id_for(task_id)``；
    - 父 = 节点 span context（``node_readable.context``）；
    - 时间 = 节点 span 的 start/end（纳秒直取 · join）；
    - 属性 = 5 必需键（``timeout``/``arg`` 强制 JSON 字符串 · ``send_index``
      int 原生）+ 可选 ``producer_node``（**未带 ⇒ 省略 · MUST NOT 伪造**）。

    任何必需键缺失 / 类型异常 ⇒ ``MappingResult(skip_reason=...)``。
    """
    if not isinstance(record_fanout, Mapping):
        return MappingResult(skip_reason="fanout descriptor is not a mapping")
    for key in _REQUIRED_KEYS:
        if key not in record_fanout:
            return MappingResult(skip_reason=f"fanout descriptor missing required key: {key}")

    producer_task_id = record_fanout["producer_task_id"]
    target = record_fanout["target"]
    if not isinstance(producer_task_id, str) or not isinstance(target, str):
        return MappingResult(
            skip_reason="fanout descriptor producer_task_id/target must be str"
        )
    send_index = record_fanout["send_index"]
    if isinstance(send_index, bool) or not isinstance(send_index, int):
        return MappingResult(skip_reason="fanout descriptor send_index must be int")

    # trace 同源核对（防御 · 正常链路 run_id 与节点 span 同源 ⇒ 恒等）
    trace_id = trace_id_for(run_id)
    if node_readable.context.trace_id != trace_id:
        return MappingResult(
            skip_reason="fanout run_id does not match node span trace_id"
        )

    attributes: dict[str, Any] = {
        _PREFIX_FANOUT + "producer_task_id": producer_task_id,
        _PREFIX_FANOUT + "target": target,
        _PREFIX_FANOUT + "send_index": send_index,
        # timeout / arg = 强制 JSON 字符串（D-05 · None ⇒ "null" · 键恒在）
        _PREFIX_FANOUT + "timeout": _fanout_json_text(record_fanout["timeout"]),
        _PREFIX_FANOUT + "arg": _fanout_json_text(record_fanout["arg"]),
    }
    producer_node = record_fanout.get("producer_node")
    if producer_node is not None:
        # 可选键：有 ⇒ str 逐字（非 str ⇒ str() 兜底 · 不伪造语义）；未带 ⇒ 省略
        attributes[_PREFIX_FANOUT + "producer_node"] = (
            producer_node if isinstance(producer_node, str) else str(producer_node)
        )

    context = SpanContext(
        trace_id=trace_id,
        span_id=fanout_span_id_for(task_id),
        is_remote=False,
        trace_flags=_TRACE_FLAGS,
    )
    parent = SpanContext(
        trace_id=node_readable.context.trace_id,
        span_id=node_readable.context.span_id,
        is_remote=False,
        trace_flags=_TRACE_FLAGS,
    )
    readable = ReadableSpan(
        name=_FANOUT_NAME_PREFIX + target,
        context=context,
        parent=parent,
        resource=_RESOURCE,
        attributes=attributes,
        kind=SpanKind.INTERNAL,
        status=Status(StatusCode.UNSET),
        start_time=node_readable.start_time,
        end_time=node_readable.end_time,
        instrumentation_scope=_SCOPE,
    )
    return MappingResult(readable=readable)
