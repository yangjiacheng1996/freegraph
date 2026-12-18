#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""B8F2 一键验收 —— ``stream()`` 七种 mode + ``StreamWriter``（A1…A3 / V1…V21）。

退出码：``0`` PASS · ``1`` FAIL · ``2`` 环境未就绪。
最后一行 MUST 打印 ``B8F2 acceptance: PASS|FAIL``。
"""

from __future__ import annotations

import argparse
import sys
import threading
from datetime import datetime, timedelta
from typing import Annotated, TypedDict

try:
    from freegraph.contracts import (
        Command,
        GraphInterrupt,
        GraphRecursionError,
        PregelTask,
        RunConfig,
    )
    from freegraph.graph import (
        END,
        START,
        StateGraph,
        get_stream_writer,
        interrupt,
    )
except Exception as exc:  # pragma: no cover - 环境未就绪
    print(f"B8F2 acceptance: FAIL (environment: {exc})")
    raise SystemExit(2)


class _Append:
    @staticmethod
    def apply(left: list[str], right: list[str]) -> list[str]:
        return [*left, *right]


class State(TypedDict):
    x: int
    llm_calls: int
    messages: Annotated[list[str], _Append.apply]


def _linear():
    def a(state: State) -> dict:
        return {"x": 1, "llm_calls": 1, "messages": ["a"]}

    def b(state: State) -> dict:
        return {"x": 2, "llm_calls": 2, "messages": ["b"]}

    builder = StateGraph(State)
    builder.add_node("a", a)
    builder.add_node("b", b)
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder.compile()


def _one(node):
    builder = StateGraph(State)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder.compile()


def _check(name: str, fn) -> bool:
    try:
        fn()
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] {name}: {type(exc).__name__}: {exc}")
        return False
    print(f"[PASS] {name}")
    return True


def _a1_seven_modes() -> None:
    app = _linear()
    for mode in ["values", "updates", "checkpoints", "tasks", "debug", "messages", "custom"]:
        list(app.stream({"x": 0}, stream_mode=mode))
    assert list(app.stream({"x": 0}, stream_mode="checkpoints")) == []
    assert list(app.stream({"x": 0}, stream_mode="messages")) == []


def _a2_values_equal_invoke() -> None:
    app = _linear()
    events = list(app.stream({"x": 0}, stream_mode="values"))
    assert events[-1]["payload"] == app.invoke({"x": 0})


def _a3_updates_merge() -> None:
    app = _linear()
    merged: dict = {"x": 0, "llm_calls": 0, "messages": []}
    for event in app.stream({"x": 0}, stream_mode="updates"):
        for update in event["payload"].values():
            for key, value in update.items():
                if key == "messages":
                    merged[key] = _Append.apply(merged[key], value)
                else:
                    merged[key] = value
    assert merged == app.invoke({"x": 0})


def _default_none() -> None:
    app = _linear()
    assert [event["stream_mode"] for event in app.stream({"x": 0})] == [
        "updates",
        "updates",
    ]
    assert [event["stream_mode"] for event in app.stream({"x": 0}, stream_mode=None)] == [
        "updates",
        "updates",
    ]


def _custom_and_writer() -> None:
    def node(state: State, writer) -> dict:
        writer({"via": "writer"})
        get_stream_writer()({"via": "getter"})
        return {"x": 1}

    app = _one(node)
    assert [event["payload"] for event in app.stream({}, stream_mode="custom")] == [
        {"via": "writer"},
        {"via": "getter"},
    ]
    assert app.invoke({})["x"] == 1


def _tasks_debug() -> None:
    app = _linear()
    tasks = list(app.stream({}, stream_mode="tasks"))
    assert len(tasks) == 2 and all(isinstance(e["payload"], PregelTask) for e in tasks)
    debug = list(app.stream({}, stream_mode="debug"))
    assert [e["payload"]["step"] for e in debug] == [1, 2]
    for event in debug:
        payload = event["payload"]
        assert set(payload) == {"step", "timestamp", "type", "payload"}
        assert payload["type"] == "task_result"
        assert datetime.fromisoformat(payload["timestamp"]).utcoffset() == timedelta(0)


def _envelope_and_ids() -> None:
    app = _linear()
    events = list(
        app.stream(
            {}, config={"configurable": {"thread_id": "t-1"}}, stream_mode="values"
        )
    )
    assert all(
        set(event) == {"stream_mode", "payload", "run_id", "thread_id"} for event in events
    )
    assert len({event["run_id"] for event in events}) == 1
    assert {event["thread_id"] for event in events} == {"t-1"}
    assert all(event["run_id"] != "user-run" for event in events)


def _run_config_run_id_ignored() -> None:
    app = _linear()
    events = list(
        app.stream({}, config=RunConfig(run_id="user-run"), stream_mode="updates")
    )
    assert all(event["run_id"] != "user-run" for event in events)


def _invalid_modes() -> None:
    app = _linear()
    try:
        app.stream({}, stream_mode="bogus")
    except ValueError:
        pass
    else:
        raise AssertionError("bogus mode did not raise ValueError")
    try:
        app.stream({}, stream_mode=[])
    except ValueError:
        pass
    else:
        raise AssertionError("empty mode sequence did not raise ValueError")
    try:
        app.stream({}, stream_mode=123)
    except TypeError:
        pass
    else:
        raise AssertionError("int mode did not raise TypeError")


def _lazy_and_close() -> None:
    calls = []

    def node(state: State) -> dict:
        calls.append(1)
        return {"x": 1}

    app = _one(node)
    iterator = app.stream({}, stream_mode="values")
    assert calls == []
    next(iterator)
    assert calls == []
    iterator.close()
    assert not [
        thread
        for thread in threading.enumerate()
        if thread.name.startswith("freegraph-node")
    ]


def _stream_none() -> None:
    app = _one(lambda state: {"x": 1})
    assert list(app.stream(None, stream_mode="values"))


def _command_rejected_lazily() -> None:
    app = _one(lambda state: {"x": 1})
    iterator = app.stream(Command(resume=1), stream_mode="values")
    try:
        next(iterator)
    except TypeError:
        return
    raise AssertionError("Command input did not raise TypeError on first next()")


def _static_rejected() -> None:
    builder = StateGraph(State)
    builder.add_node("a", lambda state: {"x": 1})
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    app = builder.compile(interrupt_before=["a"])
    iterator = app.stream({}, stream_mode="values")
    try:
        next(iterator)
    except ValueError:
        return
    raise AssertionError("static interrupt point did not raise ValueError")


def _interrupt_and_failure() -> None:
    def stop(state: State) -> dict:
        interrupt("approve?")
        return {"x": 1}

    app = _one(stop)
    values = list(app.stream({}, stream_mode="values"))
    assert "__interrupt__" in values[-1]["payload"]
    updates = list(app.stream({}, stream_mode="updates"))
    assert "__interrupt__" in updates[-1]["payload"]
    tasks = list(app.stream({}, stream_mode="tasks"))
    assert tasks and tasks[0]["payload"].interrupts

    def boom(state: State) -> dict:
        get_stream_writer()({"m": "before"})
        raise RuntimeError("boom")

    failing = _one(boom)
    seen = []
    try:
        for event in failing.stream({}, stream_mode="custom"):
            seen.append(event["payload"])
    except RuntimeError as exc:
        assert str(exc) == "boom"
    else:
        raise AssertionError("failing node did not re-raise")
    assert seen == [{"m": "before"}]


def _recursion_limit() -> None:
    def node(state: State) -> dict:
        return {"x": int(state.get("x") or 0) + 1}

    builder = StateGraph(State)
    builder.add_node("loop", node)
    builder.add_edge(START, "loop")
    builder.add_edge("loop", "loop")
    app = builder.compile()
    try:
        list(app.stream({}, config={"recursion_limit": 3}, stream_mode="values"))
    except GraphRecursionError as exc:
        assert exc.recursion_limit == 3 and exc.current_step == 3
    else:
        raise AssertionError("recursion limit did not raise")


def _route_raw_config() -> None:
    seen = []

    def route(state: State, config) -> str:
        seen.append(config)
        return "b"

    builder = StateGraph(State)
    builder.add_node("a", lambda state: {"x": 1})
    builder.add_node("b", lambda state: {"x": 2})
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", route, ["b"])
    builder.add_edge("b", END)
    app = builder.compile()
    raw = {"configurable": {"thread_id": "t-1"}, "recursion_limit": 9}
    list(app.stream({}, config=raw, stream_mode="updates"))
    assert seen == [raw] and seen[0] is raw


def _public_surface() -> None:
    import freegraph.contracts as contracts
    import freegraph.graph as graph
    import freegraph.runtime as runtime

    # ⚠️ 2026-12-06 B2F2 增量基线更新：8 → 10 · 23 → 27（R2）
    # ⚠️ 2026-12-06 B5F1 增量基线更新：runtime 23 → 32（通道面扩容 +9 · data-model §7.11）
    # ⚠️ 2026-12-09 B7F3 增量基线更新：contracts 27 → 29（+Runtime / ExecutionInfo · 裁定 20 ① · DD-13）
    # ⚠️ 2026-12-10 B8F2 增量基线更新：contracts 29 → 30（+GraphRunStream · 裁定 14 · T-8 · 门面不转出 ⇒ 门面 10 不变）
    # ⚠️ 2026-12-11 B16F1 增量基线更新：contracts 30 → 31（+StateUpdate · Q2=A / T-1 · 门面不转出 ⇒ 门面 10 不变）
    # ⚠️ 2026-12-12 B29F1 增量基线更新：contracts 31 → 38（+节点策略载体 7 · 门面不转出 ⇒ 门面 10 不变）
    # ⚠️ 2026-12-13 B31F1 增量基线更新：contracts 38 → 49（+Store 载体 11 · 门面不转出 ⇒ 门面 10 不变）
    # ⚠️ 2026-12-15 B27F1 增量基线更新：contracts 49 → 50（+ParentCommand · PARENT 载体 · 门面不转出 ⇒ 门面 11 不变）
    assert len(graph.__all__) == 11  # ⚠️ 2026-12-13 B31F1 增量：10 → 11（+get_store）
    assert len(contracts.__all__) == 52  # 2026-12-18 B30F1 增量：50 → 52
    assert len(runtime.__all__) == 32


def _zero_deps() -> None:
    import pathlib
    import re

    source = pathlib.Path(__file__).resolve().parents[3] / "src" / "freegraph"
    for path in source.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(langchain|langgraph|langsmith)", text, re.M)


# ── B8F2 增量 · 导出链验收判据（FR-204 · T093 · D-20 选项 A）──────────────────
# ① v2 事件 JSON 可序列化 · ② 事件与 TraceSink span 共享 id · ③ fan-out 5 键导出链
# 重建。② / ③ 需 TraceSink 接线：最小接收端 + SpanProducer + L2/L5 双绑定（与
# tests/runtime/_span_support.py 同款 · 验收脚本独立 ⇒ 此处内联 · **不 import tests/**）。
# ⚠️ ③ 捕获口径：fan-out 描述符在 **L2 trace payload**（build_trace_payload · B11F1
# 已交付）；L5 ``TraceRecord.fanout`` 字段是 **B19F1 待落项**（F-15 / F-28）⇒ 此处经
# producer 子类读取 L2 payload（B11F1 交付的「trace 侧」）· 与事件流按 ``run_id`` /
# ``thread_id`` join 重建（D-20 · **零新增公开面** · 事件侧不加键）。


class _ExportReceiver:
    """最小 TraceSink 接收端：捕获 span（② id 对齐）+ 启用 trace record 捕获。"""

    def __init__(self) -> None:
        self.spans: list = []

    def on_span_start(self, span) -> None:
        self.spans.append(span)

    def on_span_end(self, span) -> None:  # noqa: D102 - 接收端最小实现
        pass

    def on_trace_record(self, record) -> None:  # noqa: D102 - 启用 _wants_trace_records
        pass


def _capturing_producer_class():
    """返回 ``SpanProducer`` 子类：在转发 L5 前捕获 **L2 trace payload**（含 fanout）。"""
    from freegraph.observability import SpanProducer

    class _CapturingProducer(SpanProducer):
        def __init__(self, receiver) -> None:
            super().__init__(receiver)
            self.payloads: list[dict] = []

        def on_trace_record(self, payload):  # type: ignore[no-untyped-def]
            self.payloads.append(payload)
            return super().on_trace_record(payload)

    return _CapturingProducer


from contextlib import contextmanager  # noqa: E402


@contextmanager
def _bind_trace(producer):
    """L2（``bind_span_tracer``）+ L5（``bind_tracer``）双绑定（同 _span_support.bind_producer）。"""
    from freegraph.observability._producer import bind_tracer
    from freegraph.runtime._span_hook import bind_span_tracer

    with bind_span_tracer(producer), bind_tracer(producer):
        yield producer


def _v2_envelope_json() -> None:
    """① 无中断运行的 v2 事件 JSON 可序列化（FR-204 ① · tuple → array · D-20）。"""
    import json

    app = _linear()
    events = list(app.stream({}, stream_mode="values", version="v2"))
    assert events, "v2 values 档应产出事件"
    for e in events:
        s = json.dumps(e)  # ns / interrupts 元组按默认口径序列化为 JSON array
        assert isinstance(s, str)


def _export_chain_ids() -> None:
    """② stream / stream_events 事件与 TraceSink span 共享 run_id/thread_id（FR-204 ② · D-3 · D-18）。"""
    from freegraph.observability import SpanProducer

    app = _linear()
    # stream()：事件 id == span id
    receiver = _ExportReceiver()
    with _bind_trace(SpanProducer(receiver)):
        events = list(
            app.stream(
                {}, config=RunConfig(thread_id="t-export"), stream_mode="values"
            )
        )
    event_ids = {(e["run_id"], e["thread_id"]) for e in events}
    span_ids = {(s.run_id, s.thread_id) for s in receiver.spans}
    assert len(event_ids) == 1, "同一流事件共享同一 run_id"
    assert span_ids == event_ids, f"span id {span_ids} != 事件 id {event_ids}"
    # stream_events()：同口径（D-18 · run_id 每次调用生成 · FR-204 ② 适用）
    import warnings

    receiver2 = _ExportReceiver()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # beta 警告（与本判据无关）
        with _bind_trace(SpanProducer(receiver2)):
            run = app.stream_events({}, config=RunConfig(thread_id="t-export-se"))
            raw = list(run)  # 原始迭代 = v2 信封（带 run_id / thread_id）
    se_ids = {(e["run_id"], e["thread_id"]) for e in raw}
    se_span_ids = {(s.run_id, s.thread_id) for s in receiver2.spans}
    assert se_ids, "stream_events 原始迭代应产出 v2 信封事件"
    assert se_span_ids == se_ids, (
        f"stream_events span id {se_span_ids} != 事件 id {se_ids}"
    )


def _fanout_descriptor_export() -> None:
    """③ fan-out 5 键经导出链重建（FR-204 ③ · D-20 · 事件 ⊕ trace 按 id join · 零新增面）。"""
    from freegraph.graph import Send

    class _FanState(TypedDict, total=False):
        messages: Annotated[list[str], _Append.apply]

    def fan(state: dict) -> list:
        return [Send("work", {"messages": [f"w{i}"]}) for i in range(2)]

    def work(state: dict) -> dict:
        return {"messages": ["done"]}

    builder = StateGraph(_FanState)
    builder.add_node("work", work)
    builder.add_conditional_edges(START, fan, ["work"])
    builder.add_edge("work", END)
    app = builder.compile()

    receiver = _ExportReceiver()
    producer = _capturing_producer_class()(receiver)
    with _bind_trace(producer):
        events = list(app.stream({"messages": []}, stream_mode="tasks"))
    assert events, "fan-out 应产出 task 事件"
    # trace 侧：L2 payload 带 fan-out 描述符（B11F1 · 5 必需键齐备）
    fanout_payloads = [p for p in producer.payloads if p.get("fanout") is not None]
    assert fanout_payloads, "fan-out 任务应有 fanout 描述符"
    required = {"producer_task_id", "target", "send_index", "timeout", "arg"}
    for p in fanout_payloads:
        missing = required - set(p["fanout"])
        assert not missing, f"fanout 描述符缺键：{missing}"
    # 事件侧带 join 键 · 与 trace 侧按 run_id/thread_id 可 join（重建 5 键）
    assert all("run_id" in e and "thread_id" in e for e in events)
    trace_ids = {(p["run_id"], p["thread_id"]) for p in fanout_payloads}
    event_ids = {(e["run_id"], e["thread_id"]) for e in events}
    assert trace_ids & event_ids, "事件流与 trace 侧应按 run_id/thread_id 可 join"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-differential", action="store_true")
    parser.parse_args(argv)

    checks = [
        ("A1 · 七种 mode 被接受", _a1_seven_modes),
        ("A2 · values == invoke", _a2_values_equal_invoke),
        ("A3 · updates 可合并", _a3_updates_merge),
        ("V1 · 默认 None ⇒ updates", _default_none),
        ("V4 · custom / writer 注入", _custom_and_writer),
        ("V5 · tasks / debug", _tasks_debug),
        ("V6 · 四键信封 + id", _envelope_and_ids),
        ("V6b · RunConfig.run_id 被忽略", _run_config_run_id_ignored),
        ("V8 · 非法 mode", _invalid_modes),
        ("V9 · 惰性 / 提前停止", _lazy_and_close),
        ("V19 · stream(None)", _stream_none),
        ("V19b · Command 首次迭代拒绝", _command_rejected_lazily),
        ("V19c · 静态断点拒绝", _static_rejected),
        ("V10/V11 · 中断 / 失败", _interrupt_and_failure),
        ("V21 · 递归上限", _recursion_limit),
        ("V20 · 双参路由原始 config", _route_raw_config),
        ("V13 · 公开面 11/50/32（⚠️ 2026-12-15 B27F1 增量基线 · 契约 +ParentCommand；此前 2026-12-13 B31F1 · 门面 +get_store · 契约 +Store 载体 11；此前 2026-12-12 B29F1 · +节点策略载体 7）", _public_surface),
        ("V16 · 零第三方 import", _zero_deps),
        # ── B8F2 增量 · 导出链验收判据（FR-204 · T093）──
        ("V22 · v2 信封 JSON 可序列化（FR-204①）", _v2_envelope_json),
        ("V23 · 导出链 id 共享（FR-204②）", _export_chain_ids),
        ("V24 · fan-out 5 键导出链重建（FR-204③）", _fanout_descriptor_export),
    ]
    ok = True
    for name, fn in checks:
        ok = _check(name, fn) and ok

    print()
    print(f"B8F2 acceptance: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
