# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""B8F2 增量 · `stream(version="v2")` 统一信封（T078 · FR-038 · SC-024 · D-16）。

判据来源：spec FR-038 / SC-024 · 契约 §11.1 · data-model §9.1（IS-26 / IS-27）·
上游实测 E-19…E-24（`langgraph 1.2.11` · 2026-12-10 重核）。

**只测 v2 信封**；v1 缺省路径零回归由既有 `test_stream_modes.py` / `test_stream_lifecycle.py`
兜底（FR-042）。
"""

from __future__ import annotations

import json
from typing import Annotated, TypedDict

import pytest

from freegraph.graph import END, START, StateGraph, get_stream_writer


class _Append:
    @staticmethod
    def apply(left: list[str], right: list[str]) -> list[str]:
        return [*left, *right]


class _State(TypedDict):
    x: int
    llm_calls: int
    messages: Annotated[list[str], _Append.apply]


def _linear():
    def a(state: _State) -> dict:
        return {"x": 1, "llm_calls": 1, "messages": ["a"]}

    def b(state: _State) -> dict:
        return {"x": 2, "llm_calls": 2, "messages": ["b"]}

    builder = StateGraph(_State)
    builder.add_node("a", a)
    builder.add_node("b", b)
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder.compile()


def _interrupting():
    from freegraph.graph import interrupt

    def a(state: _State) -> dict:
        interrupt("approve?")
        return {"x": 1}

    builder = StateGraph(_State)
    builder.add_node("a", a)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder.compile()


def _with_writer():
    """单节点图 · 节点写 custom（使 custom 档也有事件）—— 供 JSON / 顺序测试用。"""

    def a(state: _State) -> dict:
        get_stream_writer()({"msg": "hi"})
        return {"x": 1, "llm_calls": 1}

    builder = StateGraph(_State)
    builder.add_node("a", a)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder.compile()


# values 档六键（E-19 实测四键 + run_id / thread_id）；其余五键（三键 + id）。
_V2_VALUES_KEYS = {"type", "ns", "data", "interrupts", "run_id", "thread_id"}
_V2_OTHER_KEYS = {"type", "ns", "data", "run_id", "thread_id"}


class TestV2KeySet:
    """① 七档键集 + ② type / ns（SC-024 · IS-26 · V22）。"""

    @pytest.mark.parametrize(
        "mode",
        ["values", "updates", "custom", "tasks", "debug", "checkpoints", "messages"],
    )
    def test_keyset_per_mode(self, mode: str) -> None:
        compiled = _linear()
        events = list(compiled.stream({"x": 0}, stream_mode=mode, version="v2"))
        expect = _V2_VALUES_KEYS if mode == "values" else _V2_OTHER_KEYS
        for e in events:
            assert isinstance(e, dict)
            assert set(e) == expect, f"mode={mode} keys={set(e)}"

    def test_type_equals_mode_and_ns_empty(self) -> None:
        compiled = _linear()
        events = list(compiled.stream({"x": 0}, stream_mode="values", version="v2"))
        assert events, "values 档应至少产出初始状态事件"
        for e in events:
            assert e["type"] == "values"
            assert e["ns"] == ()

    def test_run_id_shared_and_thread_id(self) -> None:
        compiled = _linear()
        events = list(
            compiled.stream(
                {"x": 0}, {"thread_id": "t1"}, stream_mode="values", version="v2"
            )
        )
        run_ids = {e["run_id"] for e in events}
        assert len(run_ids) == 1, "同一流共享同一 run_id"
        assert run_ids.pop()  # 非空
        for e in events:
            assert e["thread_id"] == "t1"

    def test_values_data_is_full_state(self) -> None:
        """values 档 data == _full_state 归一（H-1 / D-1 单点 · 与 invoke 终态同款）。"""
        compiled = _linear()
        events = list(compiled.stream({"x": 0}, stream_mode="values", version="v2"))
        # 最后一条 values data（无中断）== invoke 终态
        assert events[-1]["data"] == compiled.invoke({"x": 0})
        assert events[-1]["interrupts"] == ()


class TestV2JsonSerializable:
    """③ 无中断运行的全部 v2 事件过 json.dumps（tuple → array · FR-038 JSON 口径）。"""

    @pytest.mark.parametrize("mode", ["values", "updates", "tasks", "debug", "custom"])
    def test_json_dumps_ok(self, mode: str) -> None:
        compiled = _with_writer()
        events = list(compiled.stream({"x": 0}, stream_mode=mode, version="v2"))
        assert events, f"mode={mode} 应有事件"
        for e in events:
            # 不应抛 TypeError（tuple 按默认口径序列化为 array）
            s = json.dumps(e)
            assert isinstance(s, str)

    def test_ns_tuple_serializes_as_array(self) -> None:
        compiled = _with_writer()
        e = next(iter(compiled.stream({"x": 0}, stream_mode="values", version="v2")))
        s = json.dumps(e)
        assert '"ns": []' in s or '"ns":[]' in s, f"ns tuple 应序列化为 array：{s}"


class TestV2InterruptSemantics:
    """④ 中断语义：values pop 进 interrupts 键 · updates 保留 __interrupt__（IS-27 · V23 · E-24）。"""

    def test_values_interrupt_popped_into_key(self) -> None:
        compiled = _interrupting()
        events = list(compiled.stream({"x": 0}, stream_mode="values", version="v2"))
        last = events[-1]
        assert last["type"] == "values"
        # data 不含 __interrupt__（被 pop）
        assert "__interrupt__" not in last["data"]
        # interrupts 键非空
        assert last["interrupts"], "中断收尾 interrupts 键应非空"

    def test_updates_interrupt_retained_in_data(self) -> None:
        compiled = _interrupting()
        events = list(compiled.stream({"x": 0}, stream_mode="updates", version="v2"))
        # updates 中断收尾：data 保留 __interrupt__
        interrupt_events = [e for e in events if "__interrupt__" in e["data"]]
        assert interrupt_events, "updates 档应有一条 data 含 __interrupt__ 的收尾事件"
        assert interrupt_events[-1]["type"] == "updates"

    def test_stream_does_not_raise_on_interrupt(self) -> None:
        compiled = _interrupting()
        # 流正常结束（不把 GraphInterrupt 抛给消费者）
        events = list(compiled.stream({"x": 0}, stream_mode="values", version="v2"))
        assert events


class TestV2VersionValidation:
    """⑤ version 两级信号（VS-12 / VS-13 · S-3）。"""

    def test_non_str_version_raises_type_error(self) -> None:
        compiled = _linear()
        with pytest.raises(TypeError):
            compiled.stream({"x": 0}, version=3)

    @pytest.mark.parametrize("bad", ["v3", "V1", "v1x", "", "v0"])
    def test_str_not_in_v1_v2_raises_value_error(self, bad: str) -> None:
        compiled = _linear()
        with pytest.raises(ValueError):
            compiled.stream({"x": 0}, version=bad)

    def test_v1_and_v2_accepted(self) -> None:
        compiled = _linear()
        assert list(compiled.stream({"x": 0}, stream_mode="values", version="v1"))
        assert list(compiled.stream({"x": 0}, stream_mode="values", version="v2"))


class TestV2NoMixAndOrder:
    """⑥ version 切换不混用 + FR-014 跨档顺序不变。"""

    def test_v2_stream_has_no_v1_shaped_events(self) -> None:
        compiled = _linear()
        events = list(
            compiled.stream({"x": 0}, stream_mode=["values", "updates"], version="v2")
        )
        for e in events:
            # v2 信封：有 type 键、无 stream_mode 键（不混用 v1 四键形态）
            assert "type" in e
            assert "stream_mode" not in e

    def test_v1_stream_has_no_v2_shaped_events(self) -> None:
        compiled = _linear()
        events = list(
            compiled.stream({"x": 0}, stream_mode=["values", "updates"], version="v1")
        )
        for e in events:
            assert "stream_mode" in e
            assert "type" not in e

    def test_fr014_cross_mode_order_preserved_in_v2(self) -> None:
        """FR-014 跨档顺序（custom → updates → tasks → debug → values）在 v2 下不变
        （version 切换只改信封形态、不改事件产生顺序 · FR-042 零回归）。"""
        compiled = _with_writer()
        modes = ["custom", "updates", "tasks", "debug", "values"]
        v1_types = [
            e["stream_mode"]
            for e in compiled.stream({"x": 0}, stream_mode=modes, version="v1")
        ]
        v2_types = [
            e["type"] for e in compiled.stream({"x": 0}, stream_mode=modes, version="v2")
        ]
        # v2 不改变事件产生顺序（与 v1 逐位一致）
        assert v1_types == v2_types, f"v2 改变了事件顺序：v1={v1_types} v2={v2_types}"
        # FR-014 轮内顺序：首事件为初始 values（执行前），其余按 custom→updates→tasks→debug→values
        rank = {m: i for i, m in enumerate(modes)}
        body = v2_types[1:] if v2_types and v2_types[0] == "values" else v2_types
        body_ranks = [rank[t] for t in body]
        assert body_ranks == sorted(body_ranks), f"FR-014 轮内顺序被打乱：{v2_types}"