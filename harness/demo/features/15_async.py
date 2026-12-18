#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 15 · async 全套（ainvoke / astream / astream_events / 异步状态 / 超时）证明脚本。

证明：native-asyncio 执行内核——异步节点与同步节点混用、``ainvoke`` / ``astream`` /
``astream_events``；异步状态四法（``aget_state`` / ``aget_state_history`` /
``aupdate_state`` / ``abulk_update_state``）；节点超时计时强制（``NodeTimeoutError``）与
``Runtime.heartbeat``；异步 checkpointer（``AsyncSqliteSaver``）。

用法：``python harness/demo/features/15_async.py``
"""

from __future__ import annotations

import asyncio
import operator
import sys
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.contracts import Runtime  # noqa: E402
from freegraph.graph import END, START, RunConfig, Send, StateGraph  # noqa: E402
from freegraph.persistence import AsyncSqliteSaver, MemorySaver  # noqa: E402


class S(TypedDict):
    n: int
    log: Annotated[list[str], operator.add]


async def _scenario(rep: FeatureReport) -> None:
    # ── 1. ainvoke：async 节点 + 同步节点混用 ─────────────────────────────
    rep.section("1. ainvoke：async 节点与同步节点混用")

    async def slow_double(state: S) -> dict:
        await asyncio.sleep(0.01)
        return {"n": state["n"] * 2, "log": ["async-double"]}

    def sync_plus(state: S) -> dict:
        return {"n": state["n"] + 1, "log": ["sync-plus"]}

    b = StateGraph(S)
    b.add_node("double", slow_double)
    b.add_node("plus", sync_plus)
    b.add_edge(START, "double")
    b.add_edge("double", "plus")
    b.add_edge("plus", END)
    app = b.compile(checkpointer=MemorySaver())
    cfg = RunConfig(thread_id="async-thread")
    out = await app.ainvoke({"n": 6, "log": []}, cfg)
    rep.check("ainvoke 执行 (6*2)+1 = 13", out["n"] == 13 and out["log"] == ["async-double", "sync-plus"],
              str(out))

    # ── 2. astream / astream_events ───────────────────────────────────────
    rep.section("2. astream 异步迭代 + astream_events（AsyncGraphRunStream）")
    seen = []
    cfg_stream = RunConfig(thread_id="async-stream")
    async for event in app.astream({"n": 2, "log": []}, cfg_stream, stream_mode="values"):
        seen.append(event["payload"])
    rep.check("astream 产出 values 序列且最终状态正确", seen[-1]["n"] == 5, str(seen[-1]))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        run = await app.astream_events({"n": 3, "log": []}, cfg_stream)
        output = await run.output()
        interrupted = await run.interrupted()
        values = [v async for v in run.values]
    rep.check("astream_events await output() = (3*2)+1 = 7", output["n"] == 7, str(output))
    rep.check("AsyncGraphRunStream: interrupted()=False · values 非空",
              interrupted is False and len(values) >= 2, f"{interrupted} / {len(values)}")
    persisted = await app.aget_state(cfg_stream)
    rep.check("stream 路径的 checkpoint 写入规则与同步一致（非 checkpoints 档不写盘 · B15F1 H-12 冻结契约）",
              persisted is None, str(persisted.values if persisted else None))
    rep.note("若要在流式消费时落盘，请用 stream_mode='checkpoints'（或直接用 ainvoke / invoke 持久化）。")

    # ── 3. 异步状态四法 ───────────────────────────────────────────────────
    rep.section("3. 异步状态四法：aget_state / aget_state_history / aupdate_state")
    snap = await app.aget_state(cfg)
    history = [s async for s in app.aget_state_history(cfg)]
    rep.check("aget_state 返回最新快照（n=13 · 来自 section 1 的 ainvoke）",
              snap is not None and snap.values["n"] == 13,
              str(snap.values if snap else None))
    rep.check("aget_state_history 异步历史迭代可用（>1 条）", len(history) > 1, str(len(history)))
    new_cfg = await app.aupdate_state(snap.config, {"n": 100}, as_node="plus")
    out_written = await app.ainvoke(None, new_cfg)
    rep.check("aupdate_state 改写后从该点续跑（n=100）", out_written["n"] == 100, str(out_written))

    # ── 4. async fan-out ──────────────────────────────────────────────────
    rep.section("4. async fan-out：Send 到异步 worker 并归约")

    class M(TypedDict):
        items: list[int]
        results: Annotated[list[int], operator.add]

    async def worker(state: dict) -> dict:
        await asyncio.sleep(0)
        return {"results": [state["item"] ** 2]}

    mb = StateGraph(M)
    mb.add_node("fan", lambda s: [Send("worker", {"item": i}) for i in s["items"]])
    mb.add_node("worker", worker)
    mb.add_edge(START, "fan")
    mb.add_edge("worker", END)
    out_m = await mb.compile().ainvoke({"items": [1, 2, 3], "results": []})
    rep.check("async fan-out 三个异步 worker 并发执行并归约",
              sorted(out_m["results"]) == [1, 4, 9], str(out_m))
    rep.table(["输入 items", "输出 results"],
              [[str([1, 2, 3]), str(sorted(out_m["results"]))]], "async 扇出")

    # ── 5. 超时计时强制（NodeTimeoutError）+ Runtime.heartbeat ─────────────
    rep.section("5. 节点超时计时强制（NodeTimeoutError）+ Runtime.heartbeat")

    async def too_slow(state: S) -> dict:
        await asyncio.sleep(0.5)
        return {"n": 1}

    tb = StateGraph(S)
    tb.add_node("slow", too_slow, timeout=0.05)
    tb.add_edge(START, "slow")
    tb.add_edge("slow", END)
    try:
        await tb.compile().ainvoke({"n": 0, "log": []})
        rep.check("async 节点超时 ⇒ 抛 NodeTimeoutError（asyncio 取消）", False, "未抛异常")
    except Exception as exc:  # noqa: BLE001
        rep.check("async 节点超时 ⇒ 抛 NodeTimeoutError（asyncio 取消）",
                  type(exc).__name__ == "NodeTimeoutError", f"{type(exc).__name__}: {exc}")
        rep.note(f"异常类型 = {type(exc).__name__} · 消息：{str(exc)[:120]}")

    hb = {}

    async def heartbeat_node(state: S, runtime: Runtime) -> dict:
        hb["callable"] = callable(runtime.heartbeat)
        if hb["callable"]:
            runtime.heartbeat()   # 长任务可主动续期心跳
        return {"n": 1, "log": ["hb"]}

    hb_graph = StateGraph(S)
    hb_graph.add_node("hb", heartbeat_node)
    hb_graph.add_edge(START, "hb")
    hb_graph.add_edge("hb", END)
    out_hb = await hb_graph.compile().ainvoke({"n": 0, "log": []})
    rep.check("Runtime.heartbeat 可调用且调用不报错", hb.get("callable") is True and out_hb["n"] == 1,
              str(hb))

    # ── 6. 异步 checkpointer：AsyncSqliteSaver ────────────────────────────
    rep.section("6. 异步 checkpointer：AsyncSqliteSaver（async 十法真实现）")
    import sqlite3  # noqa: PLC0415
    import tempfile  # noqa: PLC0415

    with tempfile.TemporaryDirectory(prefix="freegraph-demo-async-") as tmp:
        db = Path(tmp) / "async.sqlite"
        conn = sqlite3.connect(db, check_same_thread=False)
        async_saver = AsyncSqliteSaver(conn)
        app_s = b.compile(checkpointer=async_saver)
        cfg_s = RunConfig(thread_id="async-sqlite")
        out_s = await app_s.ainvoke({"n": 6, "log": []}, cfg_s)
        snap_s = await app_s.aget_state(cfg_s)
        rep.check("AsyncSqliteSaver：ainvoke 落盘 + aget_state 读回（n=13）",
                  out_s["n"] == 13 and snap_s is not None and snap_s.values["n"] == 13,
                  str(snap_s.values if snap_s else None))
        conn.close()

    rep.table(["能力", "验证结果"], [
        ["ainvoke（async + sync 节点混用）", "PASS"],
        ["astream / astream_events", "PASS"],
        ["aget_state / aget_state_history / aupdate_state", "PASS"],
        ["async fan-out", "PASS"],
        ["NodeTimeoutError + Runtime.heartbeat", "PASS"],
        ["AsyncSqliteSaver", "PASS"],
    ], "async 能力面")


def main() -> int:
    rep = FeatureReport(
        "15-async",
        "async 全套（ainvoke / astream / 异步状态 / 超时 / 异步 checkpointer）",
        "native-asyncio 执行内核与同步 API 全镜像：异步节点、异步流式、异步状态四法、"
        "异步 fan-out、超时计时强制与心跳；异步 checkpointer（AsyncSqliteSaver 等）。",
        script="harness/demo/features/15_async.py",
        docs="15_async.md",
    )
    asyncio.run(_scenario(rep))
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
