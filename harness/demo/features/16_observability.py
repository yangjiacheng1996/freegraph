#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 16 · 可观测性（trace / span / 本地存储 / 查询 / 模型工具 span / OTLP 出口）证明脚本。

证明：``compile(tracer=FileTraceStore(dir))`` 记录每步 TraceRecord + Span；``query()``
按 TraceQuery 过滤；``SqliteTraceStore`` 同一查询 API；``invoke_model`` / ``invoke_tool``
生成符合 OTel GenAI semconv 的模型 / 工具子 span；OTLP 导出走 ``OtlpExporter``
（可选 ``[otlp]`` extra · 零默认出站）。

用法：``python harness/demo/features/16_observability.py``
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.contracts import Span, TraceQuery  # noqa: E402
from freegraph.graph import END, START, RunConfig, StateGraph  # noqa: E402
from freegraph.observability import (  # noqa: E402
    FileTraceStore,
    SqliteTraceStore,
    invoke_model,
    invoke_tool,
)


class S(TypedDict):
    n: int


class _FakeModel:
    """鸭子模型对象（只需 ``invoke`` 可调用；``model_name`` 可读时写入属性）。"""

    model_name = "demo-model"

    def invoke(self, payload: dict) -> str:
        return f"answer:{payload['q']}"


class _FakeTool:
    name = "lookup"
    description = "fake lookup tool"
    invoke = staticmethod(lambda args: {"ok": True, "args": args})


def _build_app(tracer: object):
    def plan(state: S) -> dict:
        return {"n": state["n"] + 1}

    def model_call(state: S) -> dict:
        invoke_model(_FakeModel(), {"q": state["n"]})
        invoke_tool(_FakeTool(), {"id": state["n"]}, call_id="call_1")
        return {"n": state["n"] + 1}

    b = StateGraph(S)
    b.add_node("plan", plan)
    b.add_node("model_call", model_call)
    b.add_edge(START, "plan")
    b.add_edge("plan", "model_call")
    b.add_edge("model_call", END)
    return b.compile(tracer=tracer)


def main() -> int:
    rep = FeatureReport(
        "16-observability",
        "可观测性（trace / span / 本地存储与查询 / 模型与工具 span / OTLP）",
        "无需账号的本地可观测面：FileTraceStore / SqliteTraceStore 记录每步 TraceRecord 与 "
        "Span，TraceQuery 可过滤查询；invoke_model/invoke_tool 生成 GenAI semconv 子 span；"
        "需要导出到第三方平台时接 OtlpExporter（Langfuse / Phoenix / OpenLIT）。",
        script="harness/demo/features/16_observability.py",
        docs="16_observability.md",
    )

    # ── 1. FileTraceStore：记录 trace_record + span ───────────────────────
    rep.section("1. FileTraceStore：compile(tracer=...) 记录每步 TraceRecord + Span")
    with tempfile.TemporaryDirectory(prefix="freegraph-demo-trace-") as tmp:
        store = FileTraceStore(tmp)
        app = _build_app(store)
        cfg = RunConfig(thread_id="trace-thread")
        out = app.invoke({"n": 10}, cfg)
        rows = store.query()
    trace_rows = [r for r in rows if r.get("kind") == "trace_record"]
    span_rows = [r for r in rows if r.get("kind") == "span"]
    rep.check("每步节点产生 TraceRecord（plan / model_call 各 1 条）",
              sorted(r["node"] for r in trace_rows if r.get("node") in ("plan", "model_call"))
              == ["model_call", "plan"],
              str([r.get("node") for r in trace_rows]))
    rep.check("TraceRecord 携带 11 字段（DF4 契约面）",
              {"span_id", "task_id", "run_id", "thread_id", "checkpoint_id", "node", "superstep",
               "triggers", "concurrency_group", "barrier_groups", "input_state", "output_state",
               "error", "fanout"} <= set(rows[0]), str(sorted(trace_rows[0])))
    rep.check("Span 记录字段 = Span 载体 11 字段 + kind 判别键",
              len(span_rows) >= 3 and {"id", "name", "attributes", "parent", "start_time",
                                       "end_time", "context", "thread_id", "run_id", "node",
                                       "checkpoint_id"} == set(span_rows[0].keys()) - {"kind"},
              str(sorted(span_rows[0])))
    rep.table(
        ["kind", "name / node", "attributes / 关键字段"],
        [[r["kind"], str(r.get("name") or r.get("node")),
          str(r.get("attributes") if r["kind"] == "span" else {
              "input": r.get("input_state"), "output": r.get("output_state")})]
         for r in rows if r.get("kind") in ("trace_record", "span")],
        "query() 原始行",
    )

    # ── 2. TraceQuery 过滤查询 ────────────────────────────────────────────
    rep.section("2. TraceQuery：按 node / thread_id / run_id 过滤查询")
    with tempfile.TemporaryDirectory(prefix="freegraph-demo-trace2-") as tmp:
        store = FileTraceStore(tmp)
        app = _build_app(store)
        app.invoke({"n": 10}, RunConfig(thread_id="trace-thread"))
        by_node = store.query(TraceQuery(node="model_call"))
        by_thread = store.query(TraceQuery(thread_id="trace-thread"))
        by_nonexistent = store.query(TraceQuery(thread_id="nope"))
        all_rows = store.query(None)
    rep.check("TraceQuery(node='model_call') 只返回该节点的记录与 span（node 全部匹配）",
              len(by_node) >= 1 and all(r.get("node") == "model_call" for r in by_node)
              and any(r["kind"] == "trace_record" for r in by_node), str(by_node))
    rep.check("TraceQuery(thread_id=...) 命中该线程全部记录，未命中线程为空列表",
              len(by_thread) >= 2 and by_nonexistent == [], f"{len(by_thread)} / {len(by_nonexistent)}")
    rep.check("TraceQuery 全空（None）⇒ 取全部", len(all_rows) > len(by_node))
    rep.table(["查询", "结果行数"],
              [["node='model_call'", str(len(by_node))],
               ["thread_id='trace-thread'", str(len(by_thread))],
               ["thread_id='nope'", str(len(by_nonexistent))],
               ["None（全部）", str(len(all_rows))]], "过滤查询")

    # ── 3. invoke_model / invoke_tool 子 span（OTel GenAI semconv）────────
    rep.section("3. invoke_model / invoke_tool：模型 / 工具子 span 属性")
    with tempfile.TemporaryDirectory(prefix="freegraph-demo-trace3-") as tmp:
        store = FileTraceStore(tmp)
        _build_app(store).invoke({"n": 1})
        spans = [r for r in store.query() if r.get("kind") == "span"]
    model_spans = [s for s in spans if s.get("attributes", {}).get("gen_ai.operation.name") == "chat"]
    tool_spans = [s for s in spans if s.get("attributes", {}).get("gen_ai.operation.name") == "execute_tool"]
    rep.check("模型 span：gen_ai.operation.name=chat + gen_ai.request.model=demo-model",
              len(model_spans) == 1
              and model_spans[0]["attributes"].get("gen_ai.request.model") == "demo-model",
              str(model_spans))
    rep.check("工具 span：execute_tool + gen_ai.tool.name=lookup + gen_ai.tool.call.id=call_1",
              len(tool_spans) == 1
              and tool_spans[0]["attributes"].get("gen_ai.tool.name") == "lookup"
              and tool_spans[0]["attributes"].get("gen_ai.tool.call.id") == "call_1",
              str(tool_spans))
    rep.table(["span 名称", "OTel GenAI semconv 属性"],
              [[f"chat {'demo-model'}", str(model_spans[0]["attributes"])],
               ["execute_tool lookup", str(tool_spans[0]["attributes"])]], "子 span 属性")

    # ── 4. SqliteTraceStore：同一查询 API ─────────────────────────────────
    rep.section("4. SqliteTraceStore：本地 SQLite 后端与 FileTraceStore 同一 query() 签名")
    with tempfile.TemporaryDirectory(prefix="freegraph-demo-trace4-") as tmp:
        db = Path(tmp) / "traces.sqlite"
        store_sql = SqliteTraceStore(database=db)
        _build_app(store_sql).invoke({"n": 5}, RunConfig(thread_id="sql-thread"))
        rows_sql = store_sql.query(TraceQuery(thread_id="sql-thread"))
        db_exists = db.exists() and db.stat().st_size > 0
    rep.check("SqliteTraceStore 落盘到 sqlite 文件并可 query 过滤",
              len(rows_sql) >= 1 and db_exists, f"rows={len(rows_sql)} db_exists={db_exists}")
    rep.check("SqliteTraceStore.query 与 FileTraceStore 同签名（list[dict]）",
              isinstance(rows_sql, list) and all(isinstance(r, dict) for r in rows_sql))

    # ── 5. OTLP 导出（可选 [otlp] extra）──────────────────────────────────
    rep.section("5. OTLP 导出出口（可选 [otlp] extra · 默认关闭 · 零默认出站）")
    rep.code(
        "from freegraph.observability import OtlpExporter\n\n"
        "# ① 端点模式（gRPC · 本地明文示例）\n"
        "exporter = OtlpExporter(endpoint=\"127.0.0.1:4317\", insecure=True)\n"
        "graph = builder.compile(tracer=exporter)\n\n"
        "# ② 导出器模式（用户自装官方 HTTP exporter）\n"
        "from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter\n"
        "exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint=\"http://127.0.0.1:4318/v1/traces\"))",
        "OTLP 接线（pip install \"freegraph[otlp]\"）",
        light=True,
    )
    rep.note("三个第三方后端示例（Langfuse / Phoenix / OpenLIT）：harness/examples/B21F1/ —— "
             "无默认推荐；导出失败不阻断图执行；freegraph 自身不主动发起任何出站连接。")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
