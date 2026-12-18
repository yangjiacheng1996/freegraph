#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 09 · Send 动态 fan-out（map-reduce + 描述符 5 键重建 GAP-4）证明脚本。

证明：节点 / 条件边返回 ``Send`` 或 ``list[Send]`` 做运行期动态并行（map-reduce）；
fan-out 任务可从运行期数据重建 5 键描述符（``producer_task_id`` / ``target`` /
``send_index`` / ``timeout`` / ``arg`` + 可选 ``producer_node``）——**示例级重建**
（``stream(mode="tasks")`` 不内联描述符）。

用法：``python harness/demo/features/09_fanout.py``
"""

from __future__ import annotations

import operator
import sys
import tempfile
from pathlib import Path
from typing import Annotated, TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.contracts import PregelTask  # noqa: E402
from freegraph.graph import END, START, Command, Send, StateGraph  # noqa: E402
from freegraph.observability import FileTraceStore  # noqa: E402


class S(TypedDict):
    items: list[int]
    results: Annotated[list[int], operator.add]
    log: Annotated[list[str], operator.add]


class FanState(TypedDict):
    x: int
    log: Annotated[list[str], operator.add]


def main() -> int:
    rep = FeatureReport(
        "09-fanout",
        "Send 动态 fan-out（map-reduce + 描述符 5 键重建）",
        "运行期动态决定并行分支数：节点返回 Send(target, arg) 列表把每个元素派给"
        "目标节点并行处理，结果经 reducer 归约；fan-out 任务的 5 键描述符可由"
        "trace 记录 + tasks 流示例级重建（GAP-4）。",
        script="harness/demo/features/09_fanout.py",
        docs="09_fanout.md",
    )

    # ── 1. map-reduce：Send 列表动态扇出 ──────────────────────────────────
    rep.section("1. map-reduce：Send 列表动态扇出 + reducer 汇总")

    def map_items(state: S) -> list[Send]:
        return [Send("square", {"item": n}) for n in state["items"]]

    def square(state: dict) -> dict:
        n = state["item"]
        return {"results": [n * n], "log": [f"square({n})"]}

    b = StateGraph(S)
    b.add_node("map", map_items)
    b.add_node("square", square)
    b.add_edge(START, "map")
    b.add_edge("square", END)
    out = b.compile().invoke({"items": [1, 2, 3, 4], "results": [], "log": []})
    rep.check("4 个 Send 扇出：每个元素被独立处理（results 长度 4）",
              len(out["results"]) == 4 and sorted(out["results"]) == [1, 4, 9, 16], str(out))
    rep.check("reducer 把并行结果合并（不丢写）", sorted(out["results"]) == [1, 4, 9, 16])
    rep.table(["fan-out 任务", "输入 item", "输出平方"],
              [[str(i + 1), str(n), str(n * n)] for i, n in enumerate([1, 2, 3, 4])], "map 阶段")

    # ── 2. Command(goto=[Send, ...]) 形态 + Send.timeout 携带 ─────────────
    rep.section("2. Command(goto=[Send, ...]) fan-out + Send.timeout 能力边界")

    def fan(state: FanState) -> Command:
        return Command(goto=[
            Send("worker", {"x": 1}),
            Send("worker", {"x": 2}),
        ])

    def worker(state: FanState) -> dict:
        return {"log": [f"worker:{state.get('x')}"]}

    fb = StateGraph(FanState)
    fb.add_node("fan", fan)
    fb.add_node("worker", worker)
    fb.add_edge(START, "fan")
    fb.add_edge("worker", END)
    app = fb.compile()
    out_f = app.invoke({"x": 0, "log": []})
    rep.check("Command(goto=[Send, Send]) 两个 worker 各执行一次",
              sorted(out_f["log"]) == ["worker:1", "worker:2"], str(out_f))

    from freegraph.contracts import TimeoutPolicy  # noqa: PLC0415

    fb_to = StateGraph(FanState)
    fb_to.add_node("fan", lambda s: Command(goto=[
        Send("worker", {"x": 1}, timeout=TimeoutPolicy(run_timeout=30.0)),
    ]))
    fb_to.add_node("worker", worker)
    fb_to.add_edge(START, "fan")
    fb_to.add_edge("worker", END)
    try:
        fb_to.compile().invoke({"x": 0, "log": []})
        rep.check("sync 图 + Send.timeout ⇒ 显式失败（计时仅 async 支持 · 能力边界）", False, "未抛异常")
    except Exception as exc:  # noqa: BLE001
        rep.check("sync 图 + Send.timeout ⇒ 显式失败（计时仅 async 支持 · 能力边界）", True)
        rep.note(f"异常类型：{type(exc).__name__} · 消息：{exc}")

    # ── 3. GAP-4：示例级重建 fan-out 5 键描述符 ──────────────────────────
    rep.section("3. GAP-4：从 trace 记录 + tasks 流重建 fan-out 5 键描述符（示例级）")
    with tempfile.TemporaryDirectory(prefix="freegraph-demo-fanout-") as tmp:
        store = FileTraceStore(tmp)
        app_t = fb.compile(tracer=store)
        events = list(app_t.stream({"x": 0, "log": []}, stream_mode="tasks"))
        records = store.query()
    tasks = [e["payload"] for e in events if isinstance(e.get("payload"), PregelTask)]
    trace_rows = [r for r in records if r.get("kind") == "trace_record"]
    fanout_rows = [r for r in trace_rows if r.get("fanout") is not None]
    base_rows = [r for r in trace_rows if r.get("fanout") is None]

    REQUIRED = ("producer_task_id", "target", "send_index", "timeout", "arg")
    reconstructed = []
    associated = []
    for row in fanout_rows:
        desc = row["fanout"]
        ok_keys = all(k in desc for k in REQUIRED)
        target, send_index = desc.get("target"), desc.get("send_index")
        task_id = row.get("task_id")
        formula = (task_id == f"{target}:{send_index}")
        matched = [t for t in tasks if t.name == target and tuple(t.path) == (target, send_index)]
        reconstructed.append([str(ok_keys), str(target), str(send_index),
                              str(desc.get("producer_task_id"))[:12], str(desc.get("producer_node")),
                              str(desc.get("timeout")), str(desc.get("arg"))])
        associated.append([str(task_id), str(formula), str(bool(matched)), str(matched[0].id if matched else "-")])

    rep.check("fan-out 任务各有一条 trace_record（2 条）", len(fanout_rows) == 2, str(len(fanout_rows)))
    rep.check("5 必需键（producer_task_id/target/send_index/timeout/arg）全部齐备",
              all(r[0] == "True" for r in reconstructed), str(reconstructed))
    rep.check("关联公式成立：TraceRecord.task_id == f'{target}:{send_index}' 且 PregelTask.path == (target, send_index)",
              all(r[1] == "True" and r[2] == "True" for r in associated), str(associated))
    rep.check("标准（非 fan-out）任务 fanout=None", len(base_rows) >= 1 and all(r.get("fanout") is None for r in base_rows))
    rep.check("stream(mode='tasks') 不内联描述符（GAP-4 边界保持）",
              not any("freegraph.fanout" in repr(e) or "producer_task_id" in repr(e) for e in events))
    rep.table(
        ["5 键齐备", "target", "send_index", "producer_task_id", "producer_node", "timeout", "arg 投影"],
        reconstructed, "重建出的 fan-out 描述符",
    )
    rep.table(
        ["TraceRecord.task_id", "公式成立", "匹配到 PregelTask", "匹配任务 id"],
        associated, "与 tasks 流的关联",
    )
    rep.note("示例级重建：第三方 IDE / RPA 工具读取 FileTraceStore 记录即可还原 fan-out 描述符；"
             "core stream(mode='tasks') 保持无描述符内联。")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
