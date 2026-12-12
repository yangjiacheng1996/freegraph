# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · US6 `trace_policy` 判据测试（T039 · FR-005 · I-18）。

**TDD 先红**：本文件在 T040（`_inner` payload 构造点后处理）落地前为红
（processors 未应用）。

判据来源：上游 ``langgraph`` 1.2.11 实测（``types.py:533-569`` ·
``_read.py:230-245`` ``RunnableSeq(trace_inputs=…, trace_outputs=…)``）。

tracer 捕获 = B19F1 先例（``compile(tracer=RecordingSink)`` ·
``wants_trace_records`` 鸭子面 · ``conftest.RecordingSink.records``）。

⚠️ ⑦「非脱敏」措辞核对 = 上游 docstring 逐字（``Not intended to redact
secrets``）—— freegraph ``TracePolicy`` docstring 三点对位（T004 已落）的
**守卫级**核对（防未来加脱敏语义漂移 · spec FR-005）。
"""

from __future__ import annotations

from dataclasses import fields
from typing import Any, TypedDict

from freegraph.contracts import Command, Send, TracePolicy, omit_payload
from freegraph.graph import END, START, StateGraph

from .conftest import RecordingSink

#: ``build_trace_payload`` 的**完整键集**（I-EXPORT · 只换值不增删键判据用）。
_PAYLOAD_KEYS = {
    "span_id",
    "task_id",
    "run_id",
    "thread_id",
    "checkpoint_id",
    "node",
    "superstep",
    "triggers",
    "concurrency_group",
    "barrier_groups",
    "input_state",
    "output_state",
    "error",
    "fanout",
}


class _S(TypedDict, total=False):
    x: int


def _run_two_node(with_policy: bool, sink: RecordingSink, node_fn=None):
    """a → b 双节点图 · a 挂 policy（可选）· b 恒无 policy（对照记录）。"""
    seen: dict[str, Any] = {}

    def a(state):
        seen["input"] = state
        return {"x": 1}

    def b(state):
        seen["b_input"] = state
        return {"x": 2}

    builder = StateGraph(_S)
    policy = (
        TracePolicy(
            process_inputs=lambda s: {"masked": True},
            process_outputs=lambda o: {"omitted": True},
        )
        if with_policy
        else None
    )
    builder.add_node("a", node_fn or a, **({"trace_policy": policy} if policy else {}))
    builder.add_node("b", b)
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    result = builder.compile(tracer=sink).invoke({"x": 0})
    return result, seen


class TestPayloadTransform:
    """I-18 · ①②③ 变换仅自身 payload 二键 · 实值不变 · 键集/他记录不变。"""

    def test_processors_transform_only_own_payload_keys(self) -> None:
        sink = RecordingSink()
        result, seen = _run_two_node(True, sink)
        rec_a = next(r for r in sink.records if r.node == "a")
        # ① 二键被变换（值替换 · 非增删键）
        assert rec_a.input_state == {"masked": True}
        assert rec_a.output_state == {"omitted": True}
        # ② 节点**实际**输入输出不变（运行期断言）
        assert seen["input"] == {"x": 0}
        assert result == {"x": 2}  # b 收到 a 的**真实**输出
        # ③ 键集不变（完整 14 字段 · TraceRecord 面）
        assert {f.name for f in fields(rec_a)} == _PAYLOAD_KEYS
        assert {f.name for f in fields(rec_a)} == {
            f.name for f in fields(next(r for r in sink.records if r.node == "b"))
        }

    def test_other_task_and_root_records_unchanged(self) -> None:
        sink = RecordingSink()
        result, seen = _run_two_node(True, sink)
        rec_b = next(r for r in sink.records if r.node == "b")
        # ③ 其它任务记录**原值**（a 的变换不外溢）
        assert rec_b.input_state == {"x": 1}  # a 真实输出（非 {"masked": …}）
        assert rec_b.output_state == {"x": 2}
        assert seen["b_input"] == {"x": 1}

    def test_no_policy_payload_verbatim(self) -> None:
        # ④ 无 policy ⇒ 记录原值（B18F1 字节级守卫的 US6 侧对照）
        sink = RecordingSink()
        result, seen = _run_two_node(False, sink)
        rec_a = next(r for r in sink.records if r.node == "a")
        assert rec_a.input_state == {"x": 0}
        assert rec_a.output_state == {"x": 1}
        assert {f.name for f in fields(rec_a)} == _PAYLOAD_KEYS
        assert result == {"x": 2}


class TestOmitPayload:
    """⑤ ``omit_payload`` ⇒ 空载荷 · span 与时序保留。"""

    def test_omit_payload_keeps_span_and_timing(self) -> None:
        sink = RecordingSink()
        builder = StateGraph(_S)
        builder.add_node(
            "a",
            lambda state: {"x": 1},
            trace_policy=TracePolicy(process_inputs=omit_payload),
        )
        builder.add_edge(START, "a")
        builder.add_edge("a", END)
        result = builder.compile(tracer=sink).invoke({"x": 0})

        rec_a = next(r for r in sink.records if r.node == "a")
        assert rec_a.input_state == {}  # omit_payload 语义
        assert rec_a.output_state == {"x": 1}  # 未挂 outputs ⇒ 原值
        # span 与时序保留（start/end 照常 · 记录照常产出）
        assert len(sink.started) >= 1
        assert len(sink.ended) == len(sink.started)
        assert result == {"x": 1}


class TestFanoutProjectionOrder:
    """⑥ fan-out 次序 = 先 ``_project_arg`` 后 processors（I-EXPORT-6 优先）。"""

    def test_projection_runs_before_processors(self) -> None:
        sink = RecordingSink()

        def fan(state):
            # tuple arg ⇒ 投影后 = list（tuple→list · FR-030 投影优先级 ⑤）
            return Command(goto=[Send("n", ("t", 1))])

        def n(state):
            return {"x": 1}

        builder = StateGraph(_S)
        builder.add_node("fan", fan)
        builder.add_node(
            "n",
            n,
            trace_policy=TracePolicy(process_inputs=lambda v: f"proc:{v!r}"),
        )
        builder.add_edge(START, "fan")
        builder.compile(tracer=sink).invoke({"x": 0})

        rec_n = next(r for r in sink.records if r.node == "n")
        # 投影先行 ⇒ processor 收到 list（非 tuple）⇒ repr 含 ['t', 1]
        # （次序反转 ⇒ "proc:('t', 1)" ⇒ 本断言必红）
        assert rec_n.input_state == "proc:['t', 1]", rec_n.input_state


class TestDocstringWording:
    """⑦「非脱敏」措辞核对（上游逐字 · 防脱敏语义漂移）。"""

    def test_upstream_wording_verbatim(self) -> None:
        # 上游 types.py:541-543 逐字短语在 freegraph docstring 对位在案
        doc = TracePolicy.__doc__ or ""
        assert "Not intended to redact secrets" in doc
        assert "非脱敏" in doc  # freegraph 对位注记（T004）
        # omit_payload：span + timing 保留语义（上游 types.py:563-566 逐字）
        omit_doc = omit_payload.__doc__ or ""
        assert "span and its timing" in omit_doc

class TestProcessorExceptionFallback:
    """上游 ``_trace_payload`` 异常安全语义（``_runnable.py:70-85`` 逐字）。

    「When set it always runs (regardless of tracing), but never affects
    execution: **if it raises, the untransformed value is recorded instead**.」
    ⇒ processor 抛错 ⇒ 记录**原值** · 执行不受影响 · 零冒泡。
    """

    def test_processor_exception_records_untransformed(self) -> None:
        def boom(_value):
            raise ValueError("processor boom")

        sink = RecordingSink()
        builder = StateGraph(_S)
        builder.add_node(
            "a",
            lambda state: {"x": 1},
            trace_policy=TracePolicy(process_inputs=boom, process_outputs=boom),
        )
        builder.add_edge(START, "a")
        builder.add_edge("a", END)
        result = builder.compile(tracer=sink).invoke({"x": 0})

        rec_a = next(r for r in sink.records if r.node == "a")
        # 双 processor 均抛 ⇒ 双键记录**原值**（未变换）· 执行零影响
        assert rec_a.input_state == {"x": 0}
        assert rec_a.output_state == {"x": 1}
        assert result == {"x": 1}
