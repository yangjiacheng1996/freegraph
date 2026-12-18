#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 13 · Runtime 注入与上下文（Runtime / context / context_schema）证明脚本。

证明：节点签名声明 ``runtime: Runtime`` 即获注入（不声明则签名不变）；
``context=`` 关键字 + ``context_schema`` 鸭子 coerce（dataclass）；节点内可读
``runtime.execution_info`` / ``runtime.store`` / ``runtime.stream_writer``；
``get_store()`` / ``get_stream_writer()`` 上下文访问器。

用法：``python harness/demo/features/13_runtime_context.py``
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.contracts import Runtime  # noqa: E402
from freegraph.graph import (  # noqa: E402
    END,
    START,
    RunConfig,
    StateGraph,
    get_store,
    get_stream_writer,
)
from freegraph.persistence import InMemoryStore, MemorySaver  # noqa: E402


class S(TypedDict):
    x: int


@dataclass
class UserContext:
    user: str
    role: str = "guest"


def main() -> int:
    rep = FeatureReport(
        "13-runtime-context",
        "Runtime 注入与上下文（Runtime / context= / context_schema）",
        "节点通过声明 runtime: Runtime 取得运行时能力：本次调用的 context（经 "
        "context_schema 鸭子 coerce）、execution_info（任务 / 检查点 / 线程 id）、"
        "store 与 stream_writer；不声明则保持普通签名零影响。",
        script="harness/demo/features/13_runtime_context.py",
        docs="13_runtime_context.md",
    )

    # ── 1. Runtime 注入 + context_schema coerce ───────────────────────────
    rep.section("1. 节点声明 runtime: Runtime ⇒ 注入；context_schema 鸭子 coerce")
    captured: dict = {}

    def inspect_node(state: S, runtime: Runtime) -> dict:
        captured["context"] = runtime.context
        captured["execution_info"] = runtime.execution_info
        captured["previous"] = runtime.previous
        captured["has_heartbeat"] = callable(getattr(runtime, "heartbeat", None))
        return {"x": state["x"] + 1}

    def plain_node(state: S) -> dict:      # 不声明 runtime ⇒ 不注入（零影响）
        return {"x": state["x"] + 10}

    b = StateGraph(S, context_schema=UserContext)
    b.add_node("inspect", inspect_node)
    b.add_node("plain", plain_node)
    b.add_edge(START, "inspect")
    b.add_edge("inspect", "plain")
    b.add_edge("plain", END)
    saver = MemorySaver()
    app = b.compile(checkpointer=saver)
    cfg = RunConfig(thread_id="ctx-thread")
    out = app.invoke({"x": 1}, cfg, context={"user": "alice", "role": "admin"})
    ctx = captured["context"]
    rep.check("context= 经 context_schema coerce 为 UserContext 实例（默认值补齐）",
              isinstance(ctx, UserContext) and ctx.user == "alice" and ctx.role == "admin", repr(ctx))
    rep.check("未声明 runtime 的节点不受影响（正常执行 x+10）", out["x"] == 12, str(out))
    ei = captured["execution_info"]
    rep.table(["Runtime 字段", "值"], [
        ["context", repr(ctx)],
        ["execution_info.task_id", str(ei.task_id)],
        ["execution_info.checkpoint_id", str(ei.checkpoint_id)],
        ["execution_info.checkpoint_ns（含节点 ns）", str(ei.checkpoint_ns)[:40]],
        ["execution_info.thread_id", str(ei.thread_id)],
        ["execution_info.node_attempt", str(ei.node_attempt)],
        ["previous（function API 专用 · 恒 None）", str(captured["previous"])],
        ["heartbeat callable（B30F1）", str(captured["has_heartbeat"])],
    ], "节点内可见的 Runtime 面")

    # ── 2. RunConfig(context=...) 兜底 + 关键字优先 ────────────────────────
    rep.section("2. 优先级：invoke(context=...) 关键字 > RunConfig.context 兜底")
    app.invoke({"x": 0}, RunConfig(thread_id="ctx-thread", context={"user": "bob"}))
    rep.check("仅 RunConfig(context=...) 也到达节点（coerce 补齐 role=guest）",
              captured["context"].user == "bob" and captured["context"].role == "guest",
              repr(captured["context"]))
    app.invoke({"x": 0}, RunConfig(thread_id="ctx-thread", context={"user": "bob"}), context={"user": "carol"})
    rep.check("同名关键字优先（context= 覆盖 RunConfig.context）",
              captured["context"].user == "carol", repr(captured["context"]))

    # ── 3. 节点内访问 store / stream_writer ───────────────────────────────
    rep.section("3. 节点内访问 store（get_store / runtime.store）与 stream_writer")

    class T(TypedDict):
        result: str

    store = InMemoryStore()
    store.put(("demo", "cfg"), "greeting", {"text": "hello from store"})
    observed = {}

    def reader(state: T, runtime: Runtime) -> dict:
        from_store_ctx = get_store()
        observed["same_store"] = from_store_ctx is store
        observed["runtime_store_is_store"] = runtime.store is store
        item = runtime.store.get(("demo", "cfg"), "greeting")
        writer = runtime.stream_writer      # 与 get_stream_writer() 同一载体
        writer({"stage": "read", "found": item.value["text"]})
        return {"result": item.value["text"]}

    b2 = StateGraph(T)
    b2.add_node("reader", reader)
    b2.add_edge(START, "reader")
    b2.add_edge("reader", END)
    app2 = b2.compile(store=store)
    events = list(app2.stream({"result": ""}, stream_mode="custom"))
    rep.check("compile(store=...) 后 runtime.store 与 get_store() 指向同一 store",
              observed["same_store"] and observed["runtime_store_is_store"], str(observed))
    rep.check("节点内 runtime.stream_writer 推送 custom 事件",
              events and events[0]["payload"]["stage"] == "read", str(events))
    rep.note("图外直接调用 get_store() ⇒ RuntimeError（上下文外无 store）；"
             "图内未 compile(store=...) ⇒ 返回 None（与上游一致）。")
    try:
        get_store()
        rep.check("图外 get_store() ⇒ 显式失败（RuntimeError）", False, "未抛异常")
    except RuntimeError as exc:
        rep.check("图外 get_store() ⇒ 显式失败（RuntimeError）", True)
        rep.note(f"消息：{exc}")

    # ── 4. get_stream_writer() ────────────────────────────────────────────
    rep.section("4. get_stream_writer()：无流时 no-op · 有流时推送 custom 事件")
    b3 = StateGraph(T)
    b3.add_node("push", lambda s: (get_stream_writer()({"tick": 1}), {"result": "ok"})[1])
    b3.add_edge(START, "push")
    b3.add_edge("push", END)
    app3 = b3.compile()
    out3 = app3.invoke({"result": ""})          # 无流：no-op 不报错
    events3 = list(app3.stream({"result": ""}, stream_mode="custom"))
    rep.check("invoke 场景 get_stream_writer() 为 no-op（不报错）", out3["result"] == "ok")
    rep.check("stream 场景推送出 custom 事件", len(events3) == 1 and events3[0]["payload"] == {"tick": 1},
              str(events3))

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
