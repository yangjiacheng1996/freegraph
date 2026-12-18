# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""B8F2 增量 · `stream_events` 进入方法集（6 → 7）· 只承载 v3（T082 · FR-040 · SC-026 · D-18 / D-19）。

判据来源：spec FR-040 / SC-026 · 契约 §11.3 · data-model §9.2（IS-30）· 上游实测
E-22 / E-23（`langgraph 1.2.11` + `langchain-core 1.9.1` · 2026-12-10 重核）。

**只承载 v3**（裁定 12 · X-7）：缺省 `"v3"` · 唯一合法值；v3 = `GraphRunStream` 等价
类型化投影（内容照抄上游 · 形态去版本 baggage）。
"""

from __future__ import annotations

import warnings
from typing import Annotated, TypedDict

import pytest

from freegraph.contracts import Command
from freegraph.graph import END, START, StateGraph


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


_EXPECTED_METHODS = {
    "invoke",
    "stream",
    "stream_events",
    "get_graph",
    "get_state",
    "get_state_history",
    "update_state",
    # ⚠️ 2026-12-11 B16F1 增量（T-2 · Q2=A · 拆分而不删）：方法集 7 → 8
    "bulk_update_state",
    # ── 2026-12-18 B30F1 增量：+ async 七法（方法集 8 → 15）──
    "ainvoke",
    "astream",
    "astream_events",
    "aget_state",
    "aget_state_history",
    "aupdate_state",
    "abulk_update_state",
}


class TestVersionSurface:
    """① 版本面：缺省 == v3 · v1/v2/其他 ⇒ ValueError · 非 str ⇒ TypeError（VS-14 / VS-15 · V25）。"""

    def test_default_equals_explicit_v3(self) -> None:
        compiled = _linear()
        default_run = compiled.stream_events({"x": 0})
        explicit_run = compiled.stream_events({"x": 0}, version="v3")
        # 两者都可用且 .output 一致（各驱动一次）
        assert default_run.output == explicit_run.output

    @pytest.mark.parametrize("bad", ["v1", "v2", "v4", "V3", "", "v3x"])
    def test_str_not_v3_raises_value_error(self, bad: str) -> None:
        compiled = _linear()
        with pytest.raises(ValueError) as exc_info:
            compiled.stream_events({"x": 0}, version=bad)
        assert "v3" in str(exc_info.value), "错误消息应点名 v3"

    @pytest.mark.parametrize("bad", [3, None, ["v3"], {"v": "3"}])
    def test_non_str_raises_type_error(self, bad: object) -> None:
        compiled = _linear()
        with pytest.raises(TypeError):
            compiled.stream_events({"x": 0}, version=bad)


class TestProjections:
    """② 投影面（IS-30 · V26 · data-model §9.2）。"""

    def test_output_equals_invoke_final_state(self) -> None:
        compiled = _linear()
        run = compiled.stream_events({"x": 0})
        assert run.output == compiled.invoke({"x": 0})

    def test_values_yields_state_snapshots(self) -> None:
        compiled = _linear()
        run = compiled.stream_events({"x": 0})
        snapshots = list(run.values)
        # values 档：初始 + 每完成步一条（与 stream(values, v2) 同数）
        ref = list(compiled.stream({"x": 0}, stream_mode="values", version="v2"))
        assert len(snapshots) == len(ref)
        assert snapshots[-1] == compiled.invoke({"x": 0})

    def test_messages_always_empty(self) -> None:
        compiled = _linear()
        run = compiled.stream_events({"x": 0})
        assert list(run.messages) == []

    def test_subgraphs_always_empty(self) -> None:
        compiled = _linear()
        run = compiled.stream_events({"x": 0})
        assert list(run.subgraphs) == []

    def test_extensions_always_empty(self) -> None:
        compiled = _linear()
        run = compiled.stream_events({"x": 0})
        assert dict(run.extensions) == {}

    def test_no_interrupt_projections_empty(self) -> None:
        compiled = _linear()
        run = compiled.stream_events({"x": 0})
        assert run.interrupts == ()
        assert run.interrupted is False

    def test_interrupt_projections_populated(self) -> None:
        from freegraph.graph import interrupt

        def a(state: _State) -> dict:
            interrupt("approve?")
            return {"x": 1}

        builder = StateGraph(_State)
        builder.add_node("a", a)
        builder.add_edge(START, "a")
        builder.add_edge("a", END)
        compiled = builder.compile()
        run = compiled.stream_events({"x": 0})
        assert run.interrupted is True
        assert run.interrupts, "中断运行的 .interrupts 应非空"

    def test_projections_do_not_consume_each_other(self) -> None:
        """多投影互不消耗：读 .messages 不吃 .values / .output 的事件。"""
        compiled = _linear()
        run = compiled.stream_events({"x": 0})
        _ = list(run.messages)  # 先读 messages
        assert list(run.values), "读 messages 后 values 仍可完整读"
        assert run.output == compiled.invoke({"x": 0})

    def test_values_single_consumer_raises_on_second_iter(self) -> None:
        compiled = _linear()
        run = compiled.stream_events({"x": 0})
        list(run.values)  # 第一次 OK
        with pytest.raises(RuntimeError):
            list(run.values)  # 第二次 ⇒ 单消费者抛异常

    def test_output_idempotent(self) -> None:
        """值投影幂等：.output 可多次读（与迭代器投影的单消费者不同）。"""
        compiled = _linear()
        run = compiled.stream_events({"x": 0})
        first = run.output
        second = run.output
        assert first == second


class TestRawIteration:
    """⑤ 原始迭代 = v2 统一信封事件（values 档）。"""

    def test_raw_iter_yields_v2_envelopes(self) -> None:
        compiled = _linear()
        run = compiled.stream_events({"x": 0})
        events = list(run)
        assert events
        for e in events:
            assert isinstance(e, dict)
            assert e["type"] == "values"
            assert set(e) == {"type", "ns", "data", "interrupts", "run_id", "thread_id"}

    def test_raw_iter_single_consumer(self) -> None:
        compiled = _linear()
        run = compiled.stream_events({"x": 0})
        list(run)
        with pytest.raises(RuntimeError):
            list(run)


class TestBetaWarning:
    """③ beta 警告 = UserWarning 子类（私有 · 调用时发出）。"""

    def test_beta_warning_is_user_warning(self) -> None:
        compiled = _linear()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            compiled.stream_events({"x": 0})
        user_warnings = [w for w in caught if issubclass(w.category, UserWarning)]
        assert user_warnings, "应发出 UserWarning 子类的 beta 警告"

    def test_beta_warning_not_required_to_be_in_all(self) -> None:
        """beta 警告类型私有（不进 contracts.__all__）；GraphRunStream 公开。"""
        import freegraph.contracts as contracts

        assert "GraphRunStream" in contracts.__all__


class TestMethodSet:
    """④ CompiledGraph 公开方法数 == 8（⚠️ 2026-12-11 B16F1 增量 T-2 · 原 7 · T-7）。"""

    def test_seven_public_methods(self) -> None:
        compiled = _linear()
        methods = {
            n
            for n in vars(type(compiled))
            if not n.startswith("_") and callable(getattr(type(compiled), n, None))
        }
        assert methods == _EXPECTED_METHODS, f"公开方法集不符：{methods}"


class TestUnsupportedParams:
    """⑥ 不承载参数（interrupt_before / control / transformers 等）⇒ TypeError。"""

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"interrupt_before": ["a"]},
            {"interrupt_after": ["a"]},
            {"control": object()},
            {"transformers": []},
        ],
    )
    def test_unsupported_kwargs_raise_type_error(self, kwargs: dict) -> None:
        compiled = _linear()
        with pytest.raises(TypeError):
            compiled.stream_events({"x": 0}, **kwargs)


class TestCommandRejection:
    """⑦ stream_events(Command(...)) 首次驱动 ⇒ TypeError（FR-040 input 口径同 stream）。"""

    def test_command_raises_on_first_drive(self) -> None:
        compiled = _linear()
        run = compiled.stream_events(Command(resume="x"))  # 惰性：构造不抛
        with pytest.raises(TypeError):
            run.output  # 首次驱动 ⇒ StreamSession 拒 Command


class TestLaziness:
    """惰性：构造 GraphRunStream 不执行图（首次投影访问 / 迭代才驱动）。"""

    def test_construction_does_not_run_graph(self) -> None:
        calls = {"n": 0}

        def a(state: _State) -> dict:
            calls["n"] += 1
            return {"x": 1}

        builder = StateGraph(_State)
        builder.add_node("a", a)
        builder.add_edge(START, "a")
        builder.add_edge("a", END)
        compiled = builder.compile()
        run = compiled.stream_events({"x": 0})
        assert calls["n"] == 0, "构造时不应执行节点"
        _ = run.output
        assert calls["n"] == 1, "首次投影访问才驱动"