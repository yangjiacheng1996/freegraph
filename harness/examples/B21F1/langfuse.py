#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""Langfuse 生产级对接示例（OTLP/HTTP + Basic auth · 用户侧 HTTP exporter）。

B35F1 升级（2026-12-11）：图含 **fan-out 场景**（1 生产者 → 3 个 `Send` → worker）
——fan-out span 携带冻结的 `freegraph.fanout.*` 5+1 键（B35F1 GAP-5），可在 Langfuse
里直接查看（span 名 ``fanout <target>``）。

**Langfuse 仅支持 OTLP/HTTP（HTTP/JSON + HTTP/protobuf · 不支持 gRPC ·
as-of 2026-12-11）** ⇒ 本示例经 `exporter=` 接入用户自装的官方 HTTP exporter；
Langfuse 数据模型无 span-event 摄取面，故 freegraph 的 fan-out 载体 = 专用
fan-out span（span 属性是三后端唯一的公分母摄取面 · B35F1 clarify 拍板）。
Langfuse 摄取要求（as-of 2026-12-11）：每 span 完整时间戳 · 存在 root span ·
属性值为标量或标量数组——freegraph 导出形态全部满足（B35F1 剖面验证）。

退出码：``0`` = 成功（零导出错误）· ``1`` = 图成功但导出有错误 · ``2`` = 缺用户侧依赖。

纪律（B21F1 锁定）：端点 / 凭证从 CLI 读 · **不读环境变量** · 无默认端点 ·
并列无默认推荐。协议口径 as-of 2026-11-24（实现轮按原则 XI 重核）。
"""

from __future__ import annotations

import argparse
import base64
import sys
from typing import TypedDict

from freegraph.graph import END, START, Send, StateGraph
from freegraph.observability import OtlpExporter, invoke_model, invoke_tool

_INSTALL_HINT = 'pip install "opentelemetry-exporter-otlp-proto-http>=1.20"'


class _State(TypedDict, total=False):
    x: int


class _FakeModel:
    def invoke(self, value: object) -> object:
        return value


class _FakeTool:
    name = "add"
    description = "add two numbers"

    def invoke(self, value: object) -> object:
        return value


def _load_http_exporter() -> object | None:
    try:
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
            OTLPSpanExporter,
        )
    except ImportError:
        print(f"Langfuse example requires the user-side HTTP exporter: {_INSTALL_HINT}", file=sys.stderr)
        return None
    return OTLPSpanExporter


def _auth_header(public_key: str, secret_key: str) -> dict[str, str]:
    token = base64.b64encode(f"{public_key}:{secret_key}".encode("utf-8")).decode("ascii")
    return {"Authorization": f"Basic {token}"}


def _run(endpoint: str, public_key: str, secret_key: str) -> int:
    http_exporter = _load_http_exporter()
    if http_exporter is None:
        return 2
    exporter = OtlpExporter(
        exporter=http_exporter(
            endpoint=endpoint,
            headers=_auth_header(public_key, secret_key),
        )
    )

    def node_a(state: _State) -> dict[str, int]:
        invoke_model(_FakeModel(), "hello")
        invoke_tool(_FakeTool(), "hello")
        return {"x": state.get("x", 0) + 1}

    def fan(state: _State) -> list[Send]:
        # B35F1 fan-out 场景：3 个 Send ⇒ 3 个 fan-out 任务（worker:0/1/2）
        return [Send("worker", {"x": value}) for value in (1, 2, 3)]

    def worker(state: _State) -> dict[str, int]:
        return {}

    builder = StateGraph(_State)
    builder.add_node("a", node_a)
    builder.add_node("fan", fan)
    builder.add_node("worker", worker)
    builder.add_edge(START, "a")
    builder.add_edge("a", "fan")
    builder.add_edge("fan", "worker")
    builder.add_edge("worker", END)
    result = builder.compile(tracer=exporter).invoke({"x": 0})

    print(f"graph ok: result={result}")
    print(
        f"export_errors={exporter.export_errors} · "
        "fan-out spans carry freegraph.fanout.* (5 required keys + optional "
        "producer_node) — search 'fanout' in your backend"
    )
    return 1 if exporter.export_errors else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Langfuse OTLP/HTTP example (B35F1 production-grade · fan-out scenario · "
            "Langfuse supports OTLP/HTTP only — gRPC NOT supported · as-of 2026-12-11 · "
            "endpoint form: OTLP/HTTP URL · Basic auth via CLI credentials)"
        )
    )
    parser.add_argument(
        "--endpoint",
        required=True,
        help=(
            "OTLP/HTTP endpoint (Langfuse: OTLP/HTTP only · no gRPC), e.g. "
            "http://localhost:3000/api/public/otel/v1/traces"
        ),
    )
    parser.add_argument(
        "--public-key",
        required=True,
        help="Langfuse public key (placeholder — pass your real key via CLI; not read from env)",
    )
    parser.add_argument(
        "--secret-key",
        required=True,
        help="Langfuse secret key (placeholder — pass your real key via CLI; not read from env)",
    )
    args = parser.parse_args(argv)
    return _run(args.endpoint, args.public_key, args.secret_key)


if __name__ == "__main__":
    raise SystemExit(main())
