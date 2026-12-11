# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B35F1 · FR-003 fan-out OTLP 映射单测（SC-002 · A5）。

契约：`contracts/fanout-otlp-mapping-contract.md` §2–§3 · data-model §3 值归一表。
纯映射测试（无 gRPC / 端口）· 需 ``[otlp]``（缺席即 skip）。
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

import pytest

pytest.importorskip("opentelemetry")

from opentelemetry.trace import SpanKind, StatusCode  # noqa: E402

from freegraph.observability._otlp_fanout import (  # noqa: E402
    fanout_span_id_for,
    map_fanout_span,
)
from freegraph.observability._otlp_mapping import map_span, span_id_for  # noqa: E402

from .conftest import make_span  # noqa: E402

_DESCRIPTOR: dict[str, Any] = {
    "producer_task_id": "fan",
    "producer_node": "fan",
    "target": "worker",
    "send_index": 1,
    "timeout": None,
    "arg": {"n": 2},
}


def _node_readable(**overrides: Any) -> Any:
    span = make_span(**overrides)
    result = map_span(span)
    assert result.readable is not None
    return result.readable, span


def _map(fanout: dict[str, Any], **overrides: Any) -> Any:
    readable, span = _node_readable(**overrides)
    result = map_fanout_span(
        fanout,
        run_id=span.run_id,
        task_id=f"{fanout.get('target', 'worker')}:0",
        node_span_id=span.id,
        node_readable=readable,
    )
    return result, readable, span


def test_basic_mapping_shape() -> None:
    """⑥⑦⑧ name / kind / status / 时间 join / 父链 / trace 同源。"""
    result, readable, span = _map(dict(_DESCRIPTOR))
    assert result.skip_reason is None
    r = result.readable
    assert r is not None
    # name = f"fanout {target}"（对齐 B18F1 "chat {model}" 模式）
    assert r.name == "fanout worker"
    # kind INTERNAL · status UNSET
    assert r.kind == SpanKind.INTERNAL
    assert r.status.status_code == StatusCode.UNSET
    # 时间 join 节点 span（纳秒直取）
    assert r.start_time == readable.start_time
    assert r.end_time == readable.end_time
    # 父 = 节点 span context · trace 与节点 span 相同
    assert r.parent is not None
    assert r.parent.span_id == readable.context.span_id
    assert r.context.trace_id == readable.context.trace_id
    # Resource / Scope / flags 复用 B21F1 常量
    assert r.resource.attributes["service.name"] == "freegraph"
    assert r.instrumentation_scope.name == "freegraph"


def test_span_id_derivation_new_prefix() -> None:
    """⑤ span_id = sha256("freegraph:fanout:" + task_id)[:8]（新前缀 · 稳定唯一）。"""
    result, _readable, span = _map(dict(_DESCRIPTOR))
    r = result.readable
    assert r is not None
    expected = int.from_bytes(
        hashlib.sha256(b"freegraph:fanout:worker:0").digest()[:8], "big"
    )
    assert r.context.span_id == expected
    assert r.context.span_id == fanout_span_id_for("worker:0")
    # 与节点 span 的 "freegraph:span:" 域不碰撞
    assert r.context.span_id != span_id_for(span.id)
    # 稳定 + 唯一
    assert fanout_span_id_for("worker:0") == fanout_span_id_for("worker:0")
    assert fanout_span_id_for("worker:0") != fanout_span_id_for("worker:1")


def test_required_keys_and_json_string_values() -> None:
    """①②③ 5 必需键冻结名 + timeout/arg 强制 JSON 字符串 + send_index int。"""
    result, _readable, _span = _map(dict(_DESCRIPTOR))
    r = result.readable
    assert r is not None
    attrs = r.attributes
    assert set(attrs) == {
        "freegraph.fanout.producer_task_id",
        "freegraph.fanout.target",
        "freegraph.fanout.send_index",
        "freegraph.fanout.timeout",
        "freegraph.fanout.arg",
        "freegraph.fanout.producer_node",
    }
    assert attrs["freegraph.fanout.producer_task_id"] == "fan"
    assert attrs["freegraph.fanout.target"] == "worker"
    assert attrs["freegraph.fanout.producer_node"] == "fan"
    # send_index = int 原生
    assert attrs["freegraph.fanout.send_index"] == 1
    assert isinstance(attrs["freegraph.fanout.send_index"], int)
    # timeout None ⇒ "null"（I-EXPORT-2 键恒在）
    assert attrs["freegraph.fanout.timeout"] == "null"
    # arg = 投影值的 JSON 字符串（可解析回原值）
    assert json.loads(attrs["freegraph.fanout.arg"]) == {"n": 2}


def test_timeout_dict_json_string_sorted_keys() -> None:
    """timeout dict ⇒ JSON 字符串（sort_keys 对齐 B21F1 惯例）。"""
    fanout = dict(_DESCRIPTOR)
    fanout["timeout"] = {
        "run_timeout": 1.5,
        "idle_timeout": None,
        "refresh_on": "auto",
    }
    result, _readable, _span = _map(fanout)
    r = result.readable
    assert r is not None
    text = r.attributes["freegraph.fanout.timeout"]
    assert json.loads(text) == fanout["timeout"]
    # sort_keys：键按字典序
    assert text == json.dumps(fanout["timeout"], ensure_ascii=False, sort_keys=True)


def test_arg_scalar_also_json_string() -> None:
    """arg 标量也序列化（统一类型 · 下游单分支解析）："hello" ⇒ '"hello"'。"""
    for value, expected in (
        ("hello", '"hello"'),
        (5, "5"),
        (True, "true"),
        (None, "null"),
    ):
        fanout = dict(_DESCRIPTOR)
        fanout["arg"] = value
        result, _readable, _span = _map(fanout)
        r = result.readable
        assert r is not None
        assert r.attributes["freegraph.fanout.arg"] == expected


def test_producer_node_omitted_when_absent() -> None:
    """④ producer_node 未带 ⇒ 属性省略（MUST NOT 伪造 · SC-002）。"""
    fanout = dict(_DESCRIPTOR)
    del fanout["producer_node"]
    result, _readable, _span = _map(fanout)
    r = result.readable
    assert r is not None
    assert "freegraph.fanout.producer_node" not in r.attributes
    assert len(r.attributes) == 5


def test_missing_required_key_never_raises() -> None:
    """防御：必需键缺失 ⇒ skip_reason（绝不抛出 · B11F1 零副作用口径）。"""
    for missing in ("producer_task_id", "target", "send_index", "timeout", "arg"):
        fanout = dict(_DESCRIPTOR)
        del fanout[missing]
        result, _readable, _span = _map(fanout)
        assert result.readable is None
        assert result.skip_reason is not None
        assert missing in result.skip_reason


def test_bad_types_never_raise() -> None:
    """防御：类型异常 ⇒ skip_reason / str 兜底（绝不抛出）。"""
    # send_index 为 bool（int 子类 · 拒）
    fanout = dict(_DESCRIPTOR)
    fanout["send_index"] = True
    result, _readable, _span = _map(fanout)
    assert result.readable is None
    assert result.skip_reason is not None
    # arg 不可 JSON 序列化 ⇒ str 兜底（不抛出 · 不 skip）
    fanout = dict(_DESCRIPTOR)
    fanout["arg"] = object()
    result, _readable, _span = _map(fanout)
    r = result.readable
    assert r is not None
    assert isinstance(r.attributes["freegraph.fanout.arg"], str)


def test_start_sentinel_producer_task_id_verbatim() -> None:
    """Edge Cases：producer_task_id == "__start__" 逐字映射。"""
    fanout = dict(_DESCRIPTOR)
    fanout["producer_task_id"] = "__start__"
    result, _readable, _span = _map(fanout)
    r = result.readable
    assert r is not None
    assert r.attributes["freegraph.fanout.producer_task_id"] == "__start__"
