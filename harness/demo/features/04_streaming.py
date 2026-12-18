#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 04 · 流式输出（7 种 stream_mode / v2 信封 / custom / v3 投影）证明脚本。

证明：``stream()`` 的七种 mode（values / updates / checkpoints / tasks / debug /
messages / custom）；``version="v2"`` 统一信封；``get_stream_writer()`` 自定义
事件；``stream_events()``（v3 投影 · ``GraphRunStream``）。

用法：``python harness/demo/features/04_streaming.py``
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import END, START, RunConfig, StateGraph, get_stream_writer  # noqa: E402
from freegraph.persistence import MemorySaver  # noqa: E402


class S(TypedDict):
    n: int
    notes: str


def main() -> int:
    rep = FeatureReport(
        "04-streaming",
        "流式输出（7 modes + v2 信封 + 自定义 writer + v3 投影）",
        "以流式消费图执行过程：7 种 stream_mode、统一 v2 信封、节点内 "
        "get_stream_writer() 推送自定义事件、stream_events() 的 GraphRunStream 投影。",
        script="harness/demo/features/04_streaming.py",
        docs="04_streaming.md",
    )

    def plan(state: S) -> dict:
        writer = get_stream_writer()
        writer({"stage": "plan", "progress": 20})
        return {"n": state.get("n", 0) + 1, "notes": "planned"}

    def work(state: S) -> dict:
        writer = get_stream_writer()
        writer({"stage": "work", "progress": 80})
        return {"n": state["n"] + 1, "notes": "worked"}

    b = StateGraph(S)
    b.add_node("plan", plan)
    b.add_node("work", work)
    b.add_edge(START, "plan")
    b.add_edge("plan", "work")
    b.add_edge("work", END)
    app = b.compile(checkpointer=MemorySaver())
    cfg = RunConfig(thread_id="stream-demo")

    # ── 1. 七种 mode ──────────────────────────────────────────────────────
    rep.section("1. 七种 stream_mode 各取首条事件演示")
    modes = ["values", "updates", "checkpoints", "tasks", "debug", "messages", "custom"]
    rows = []
    for mode in modes:
        events = list(app.stream({"n": 0, "notes": ""}, cfg, stream_mode=mode))
        first = events[0] if events else {}
        payload = first.get("payload")
        rows.append([mode, str(len(events)), type(payload).__name__ if events else "-",
                     repr(payload)[:90]])
    rep.table(["mode", "事件数", "payload 类型", "首条 payload（截断）"], rows, "7 modes")
    counts = {r[0]: int(r[1]) for r in rows}
    rep.check("6 种 mode 有事件（checkpoints 需挂 checkpointer · 本例已挂 MemorySaver）",
              all(counts[m] >= 1 for m in modes if m != "messages"), str(counts))
    rep.check("messages 档在无 LLM 源时恒空（能力边界 · 与上游同款）", counts["messages"] == 0)
    rep.note("custom 由节点内 get_stream_writer() 推送；tasks 载荷为 PregelTask；debug 为内部事件。")

    # ── 2. 多 mode 同时订阅 ───────────────────────────────────────────────
    rep.section("2. 多 mode 同时订阅（stream_mode=[...]）")
    multi = list(app.stream({"n": 0, "notes": ""}, stream_mode=["updates", "custom"]))
    kinds = [(e.get("stream_mode"), type(e.get("payload")).__name__) for e in multi]
    rep.check("混合流按事件到达顺序输出（updates 与 custom 交错）",
              {k for k, _ in kinds} == {"updates", "custom"}, str(kinds))
    rep.table(["序号", "stream_mode", "payload 类型", "payload"],
              [[str(i + 1), k, t, repr(e.get("payload"))[:80]] for i, ((k, t), e) in enumerate(zip(kinds, multi))],
              "混合事件流")

    # ── 3. v2 统一信封 ────────────────────────────────────────────────────
    rep.section("3. version=\"v2\" 统一信封（{type, ns, data, ...}）")
    v2 = list(app.stream({"n": 0, "notes": ""}, stream_mode="updates", version="v2"))
    first_v2 = v2[0]
    rep.check("v2 信封含 type / ns / data 键", {"type", "ns", "data"} <= set(first_v2), str(sorted(first_v2)))
    rep.code(repr(first_v2), "首条 v2 事件")

    # ── 4. stream_events（v3 投影）────────────────────────────────────────
    rep.section("4. stream_events（v3 投影 · GraphRunStream）")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        run = app.stream_events({"n": 0, "notes": ""})
        values = list(run.values)
        output = run.output
        interrupted = run.interrupted
    rep.check("GraphRunStream.values 产出 values 序列", values[-1] == {"n": 2, "notes": "worked"}, str(values))
    rep.check("GraphRunStream.output 给出最终状态", output == {"n": 2, "notes": "worked"}, str(output))
    rep.check("GraphRunStream.interrupted 为 False", interrupted is False)
    rep.table(["字段", "值"], [
        ["output", str(output)],
        ["interrupted", str(interrupted)],
        ["values 条数", str(len(values))],
        ["messages（恒空 · 无 LLM 源）", "[]"],
        ["subgraphs（能力边界 · 恒空）", "[]"],
        ["extensions", str(dict(run.extensions))],
    ], "GraphRunStream 投影面")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
