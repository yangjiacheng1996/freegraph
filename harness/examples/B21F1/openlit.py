#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""OpenLIT 生产级对接示例（OTLP/HTTP · 用户侧 HTTP exporter）。

B35F1 升级（2026-12-11）：图含 **fan-out 场景**（1 生产者 → 3 个 `Send` → worker）
——fan-out span 携带冻结的 `freegraph.fanout.*` 5+1 键（B35F1 GAP-5），可在 OpenLIT
里直接查看（span 名 ``fanout <target>``）。

freegraph 自有 wire 路径为 gRPC（`endpoint=` 模式）；HTTP 后端经 `exporter=` 接入
用户自装的官方 HTTP exporter（其闭包与 freegraph 声明无关 · 缺包不阻断 `--help`）。

退出码：``0`` = 成功（零导出错误）· ``1`` = 图成功但导出有错误 · ``2`` = 缺用户侧依赖。

纪律（B21F1 锁定）：端点从 CLI 读 · **不读环境变量** · 无默认端点 ·
并列无默认推荐。协议口径 as-of 2026-11-24（旧路径 `openlit.io/docs` 404 ⇒
用 `docs.openlit.io` · 实现轮按原则 XI 重核）。
"""

from __future__ import annotations

import argparse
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
        print(f"OpenLIT example requires the user-side HTTP exporter: {_INSTALL_HINT}", file=sys.stderr)
        return None
    return OTLPSpanExporter


def _run(endpoint: str) -> int:
    http_exporter = _load_http_exporter()
    if http_exporter is None:
        return 2
    exporter = OtlpExporter(exporter=http_exporter(endpoint=endpoint))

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
            "OpenLIT OTLP/HTTP example (B35F1 production-grade · fan-out scenario · "
            "endpoint form: OTLP/HTTP URL e.g. http://127.0.0.1:4318/v1/traces · "
            "user-side HTTP exporter required for real export)"
        )
    )
    parser.add_argument(
        "--endpoint",
        required=True,
        help="OTLP/HTTP endpoint, e.g. http://127.0.0.1:4318/v1/traces",
    )
    args = parser.parse_args(argv)
    return _run(args.endpoint)


if __name__ == "__main__":
    raise SystemExit(main())
