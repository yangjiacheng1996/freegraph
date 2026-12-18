#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 12 · 节点策略（重试 / 缓存 / 错误钩子 / 超时 / 输入收窄 / trace 策略）证明脚本。

证明：``add_node`` 的六关键字策略——``retry_policy``（重试引擎）、``cache_policy``
（节点结果缓存）、``error_handler``（异常钩子 + ``NodeError`` 注入）、``timeout``
（能力边界：sync 显式拒绝 · 计时归 async）、``input_schema``（输入通道收窄）、
``trace_policy``（记录脱敏）；``set_node_defaults`` 默认策略。

用法：``python harness/demo/features/12_node_policies.py``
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

from freegraph.contracts import (  # noqa: E402
    CachePolicy,
    NodeError,
    RetryPolicy,
    TracePolicy,
    omit_payload,
)
from freegraph.graph import END, START, Command, StateGraph  # noqa: E402
from freegraph.observability import FileTraceStore  # noqa: E402


class S(TypedDict):
    n: int
    log: Annotated[list[str], operator.add]


def main() -> int:
    rep = FeatureReport(
        "12-node-policies",
        "节点策略（重试 / 缓存 / 错误钩子 / 超时 / 输入收窄 / trace 策略）",
        "在 add_node 上声明可靠性策略：可重试异常自动重试、成功结果缓存、失败交由 "
        "error_handler 补偿路由、input_schema 收窄节点输入、trace_policy 裁剪记录载荷。",
        script="harness/demo/features/12_node_policies.py",
        docs="12_node_policies.md",
    )

    # ── 1. retry_policy：可重试异常自动重试 ───────────────────────────────
    rep.section("1. retry_policy：ConnectionError 自动重试至成功")
    attempts: list[str] = []

    def flaky(state: S) -> dict:
        attempts.append("try")
        if len(attempts) < 3:
            raise ConnectionError("transient failure")
        return {"n": state["n"] + 1, "log": ["ok"]}

    b = StateGraph(S)
    b.add_node("flaky", flaky, retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.001))
    b.add_edge(START, "flaky")
    b.add_edge("flaky", END)
    out = b.compile().invoke({"n": 0, "log": []})
    rep.check("两次失败后第 3 次成功（attempts=3 · max_attempts=3）",
              len(attempts) == 3 and out["n"] == 1, f"attempts={len(attempts)} out={out}")
    rep.table(["策略", "值", "实际尝试次数", "结果"],
              [["RetryPolicy", "max_attempts=3", str(len(attempts)), str(out["n"])]], "重试")

    # ── 2. error_handler：失败后交给 NodeError 钩子补偿路由 ────────────────
    rep.section("2. error_handler：失败交由 handler（注入 NodeError）返回 Command 补偿路由")
    events: list[str] = []

    def always_fail(state: S) -> dict:
        events.append("attempt")
        raise ValueError("non-retryable boom")

    def handler(state: S, error: NodeError) -> Command:
        events.append(f"handler:{error.node}:{type(error.error).__name__}")
        return Command(update={"log": ["recovered"]}, goto="finish")

    def finish(state: S) -> dict:
        events.append("finish")
        return {"n": 99, "log": ["finished"]}

    b2 = StateGraph(S)
    b2.add_node("fail", always_fail, error_handler=handler)
    b2.add_node("finish", finish)
    b2.add_edge(START, "fail")
    b2.add_edge("fail", END)
    b2.add_edge("finish", END)
    out2 = b2.compile().invoke({"n": 0, "log": []})
    rep.check("handler 收到 NodeError（node=fail · error=ValueError）并路由到 finish",
              events == ["attempt", "handler:fail:ValueError", "finish"] and out2["n"] == 99,
              f"events={events} out={out2}")
    rep.table(["事件序"], [[f"{i + 1}. {e}"] for i, e in enumerate(events)], "错误处理时间线")

    # ── 3. cache_policy：相同输入命中缓存 ─────────────────────────────────
    rep.section("3. cache_policy：相同输入命中缓存（节点体只执行一次）")
    calls = {"n": 0}

    def counted(state: S) -> dict:
        calls["n"] += 1
        return {"n": calls["n"], "log": ["computed"]}

    b3 = StateGraph(S)
    b3.add_node("counted", counted, cache_policy=CachePolicy(ttl=60))
    b3.add_edge(START, "counted")
    b3.add_edge("counted", END)
    app3 = b3.compile()
    first = app3.invoke({"n": 0, "log": []})
    second = app3.invoke({"n": 0, "log": []})
    rep.check("两次相同输入的 invoke 只执行一次节点体（calls=1）", calls["n"] == 1, str(calls))
    rep.check("第二次命中的是同一缓存结果", first == second, f"{first} vs {second}")
    rep.table(["调用", "节点体执行次数", "n 结果"], [["1", "1", str(first["n"])], ["2", str(calls["n"]), str(second["n"])]], "缓存")

    # ── 4. timeout：sync 显式拒绝 · 计时归 async（能力边界）───────────────
    rep.section("4. timeout：同步图显式拒绝（计时 / 取消仅 async 支持）")
    b4 = StateGraph(S)
    b4.add_node("slow", lambda s: {"n": 1}, timeout=0.01)
    b4.add_edge(START, "slow")
    b4.add_edge("slow", END)
    try:
        b4.compile().invoke({"n": 0, "log": []})
        rep.check("sync 图 + timeout ⇒ 显式失败（提示改用 async 节点）", False, "未抛异常")
    except Exception as exc:  # noqa: BLE001
        rep.check("sync 图 + timeout ⇒ 显式失败（提示改用 async 节点）", True)
        rep.note(f"异常类型：{type(exc).__name__} · 消息：{exc}")
    rep.note("async 节点的超时计时强制见 Feature 15（asancio 取消 · NodeTimeoutError）。")

    # ── 5. input_schema：每节点输入通道收窄 ───────────────────────────────
    rep.section("5. input_schema：节点只接收声明的字段子集")

    class Full(TypedDict):
        a: int
        b: int
        secret: str

    class Narrow(TypedDict):
        a: int

    seen: dict = {}

    def narrow_node(state: dict) -> dict:
        seen.update(state)
        return {"b": state["a"] * 2}

    b5 = StateGraph(Full)
    b5.add_node("narrow", narrow_node, input_schema=Narrow)
    b5.add_edge(START, "narrow")
    b5.add_edge("narrow", END)
    out5 = b5.compile().invoke({"a": 5, "b": 0, "secret": "do-not-leak"})
    rep.check("节点收到的输入仅含 input_schema 声明的 a（看不到 b / secret）",
              seen == {"a": 5}, str(seen))
    rep.check("节点写入 b=10 并进入最终状态", out5["b"] == 10, str(out5))

    # ── 6. trace_policy + omit_payload：记录载荷脱敏 ──────────────────────
    rep.section("6. trace_policy：把含敏感值的节点记录载荷整体置空（omit_payload）")
    with tempfile.TemporaryDirectory(prefix="freegraph-demo-policy-") as tmp:
        store = FileTraceStore(tmp)
        b6 = StateGraph(Full)
        b6.add_node(
            "secret_node",
            lambda s: {"secret": "NEW-SECRET"},
            trace_policy=TracePolicy(process_inputs=omit_payload, process_outputs=omit_payload),
        )
        b6.add_node("plain", lambda s: {"b": 1})
        b6.add_edge(START, "secret_node")
        b6.add_edge("secret_node", "plain")
        b6.add_edge("plain", END)
        b6.compile(tracer=store).invoke({"a": 1, "b": 0, "secret": "OLD-SECRET"})
        rows = [r for r in store.query() if r.get("kind") == "trace_record"]
    secret_rows = [r for r in rows if r.get("node") == "secret_node"]
    rep.check("带 omit_payload 的节点 trace 记录输入/输出为空（{ }）",
              len(secret_rows) == 1
              and secret_rows[0].get("input_state") in ({}, None)
              and secret_rows[0].get("output_state") in ({}, None),
              str(secret_rows))
    rep.check("未加策略的普通节点仍正常记录载荷",
              any(r.get("node") == "plain" and r.get("output_state") == {"b": 1} for r in rows),
              str(rows))

    # ── 7. set_node_defaults：统一默认策略 ────────────────────────────────
    rep.section("7. set_node_defaults：统一默认策略（retry 等）")
    b7 = StateGraph(S)
    b7.set_node_defaults(retry_policy=RetryPolicy(max_attempts=2, initial_interval=0.001))
    attempts7: list[str] = []

    def flaky7(state: S) -> dict:
        attempts7.append("try")
        if len(attempts7) < 2:
            raise ConnectionError("transient")
        return {"n": 7, "log": ["ok"]}

    b7.add_node("flaky", flaky7)
    b7.add_edge(START, "flaky")
    b7.add_edge("flaky", END)
    out7 = b7.compile().invoke({"n": 0, "log": []})
    rep.check("set_node_defaults(retry_policy) 对未显式声明策略的节点生效（attempts=2）",
              len(attempts7) == 2 and out7["n"] == 7, f"attempts={len(attempts7)} out={out7}")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
