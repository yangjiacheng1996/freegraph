# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B8F3 · US1 / US2 —— ``context`` 独立通道与 ``RunConfig`` 运行期接线。

契约权威：``specs/b8f3-node-alias-context/contracts/context-channel-contract.md``。

* US1：节点经 ``getattr(state, "context", None)`` 读到 ``RunConfig.context``；
  ``invoke`` 终态 / ``values`` 载荷无 ``context``；``context is None`` ⇒ 精确 ``dict``。
* US2：``RunConfig`` 九字段不变；``context`` 不塞进 ``configurable``。
"""

from __future__ import annotations

import dataclasses
from typing import TypedDict

import pytest

from freegraph.contracts import RunConfig
from freegraph.graph import END, START, StateGraph


class _State(TypedDict):
    x: int


def _single_node_graph(seen: dict) -> object:
    def node(state: dict) -> dict:
        seen["state"] = state
        seen["context"] = getattr(state, "context", None)
        return {"x": 1}

    builder = StateGraph(_State)
    builder.add_node("n", node)
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    return builder.compile()


# ── US1 · 运行时上下文独立传递 ───────────────────────────────────────────────


class TestContextChannel:
    def test_node_reads_context_and_state_has_no_context_key(self) -> None:
        seen: dict = {}
        compiled = _single_node_graph(seen)
        ctx = {"user": "u1"}

        out = compiled.invoke({"x": 0}, RunConfig(context=ctx))

        assert seen["context"] is ctx
        assert list(out) == ["x"]
        assert "context" not in out

    def test_values_stream_payload_has_no_context_key(self) -> None:
        seen: dict = {}
        compiled = _single_node_graph(seen)
        ctx = {"user": "u1"}

        events = list(
            compiled.stream(
                {"x": 0},
                RunConfig(context=ctx),
                stream_mode="values",
            )
        )

        assert seen["context"] is ctx
        assert events
        assert all("context" not in event["payload"] for event in events)

    def test_context_none_keeps_exact_dict_and_reads_none(self) -> None:
        seen: dict = {}
        compiled = _single_node_graph(seen)

        compiled.invoke({"x": 0})

        assert seen["context"] is None
        assert type(seen["state"]) is dict

    @pytest.mark.parametrize("context", [{}, 0, ""])
    def test_non_none_context_uses_dict_subclass_view(self, context: object) -> None:
        seen: dict = {}
        compiled = _single_node_graph(seen)

        compiled.invoke({"x": 0}, RunConfig(context=context))

        assert seen["context"] is context
        assert isinstance(seen["state"], dict)
        assert type(seen["state"]) is not dict

    def test_mapping_config_form_resolves_context(self) -> None:
        seen: dict = {}
        compiled = _single_node_graph(seen)

        compiled.invoke({"x": 0}, {"context": {"user": "u1"}})

        assert seen["context"] == {"user": "u1"}
        assert seen["context"] is not None

    def test_context_keyword_is_reachable_on_invoke_and_stream(self) -> None:
        """2026-12-10 增量翻转（裁定 7 · FR-023 / FR-024 · RD-13 · 拆分而不删）。

        旧断言 ``invoke/stream(context=...) ⇒ TypeError``（2026-11-20 基线 ·
        原测试名 ``test_context_keyword_is_not_an_invoke_or_stream_parameter``）
        随本翻转退役；关键字现为 keyword-only additive 参数（上游同款 ·
        ``langgraph/pregel/main.py:3783-3843`` / ``:2616-2660``）。
        """
        seen: dict = {}
        compiled = _single_node_graph(seen)

        compiled.invoke({"x": 0}, context={"user": "u1"})
        assert seen["context"] == {"user": "u1"}

        seen.clear()
        list(compiled.stream({"x": 0}, context={"user": "u2"}, stream_mode="values"))
        assert seen["context"] == {"user": "u2"}


# ── US2 · context 与 configurable 的职责分离 ────────────────────────────────


class TestRunConfigBoundary:
    def test_run_config_keeps_exactly_nine_fields_in_order(self) -> None:
        names = tuple(field.name for field in dataclasses.fields(RunConfig))
        assert names == (
            "thread_id",
            "context",
            "metadata",
            "tags",
            "configurable",
            "max_concurrency",
            "recursion_limit",
            "run_name",
            "run_id",
        )

    def test_four_core_fields_are_readable_and_tags_is_tuple(self) -> None:
        cfg = RunConfig(
            thread_id="thread-1",
            context={"user": "u1"},
            metadata={"m": 1},
            tags=["t1"],
        )
        assert cfg.thread_id == "thread-1"
        assert cfg.context == {"user": "u1"}
        assert cfg.metadata == {"m": 1}
        assert cfg.tags == ("t1",)
        assert type(cfg.tags) is tuple

    def test_configurable_is_independent_and_never_carries_context(self) -> None:
        cfg = RunConfig(context={"user": "u1"})
        assert cfg.configurable == {}
        assert "context" not in cfg.configurable

    def test_node_view_has_no_injected_configurable_key(self) -> None:
        seen: dict = {}
        compiled = _single_node_graph(seen)

        compiled.invoke(
            {"x": 0},
            RunConfig(thread_id="t", context={"u": 1}, metadata={"m": 1}, tags=["a"]),
        )

        assert "configurable" not in seen["state"]
        assert not hasattr(seen["state"], "configurable")
        assert "thread_id" not in seen["state"]
        assert "metadata" not in seen["state"]
        assert "tags" not in seen["state"]
        assert seen["context"] == {"u": 1}

    def test_only_configurable_context_is_not_treated_as_context(self) -> None:
        seen: dict = {}
        compiled = _single_node_graph(seen)

        compiled.invoke({"x": 0}, {"configurable": {"context": {"user": "u1"}}})

        assert seen["context"] is None
        assert type(seen["state"]) is dict

    def test_context_schema_is_accepted_but_unused(self) -> None:
        seen: dict = {}

        def node(state: dict) -> dict:
            seen["context"] = getattr(state, "context", None)
            return {"x": 1}

        builder = StateGraph(_State, context_schema=dict)
        builder.add_node("n", node)
        builder.add_edge(START, "n")
        builder.add_edge("n", END)
        builder.compile().invoke({"x": 0}, RunConfig(context={"u": 1}))

        assert seen["context"] == {"u": 1}


# ── 2026-12-10 增量 · 关键字接线 / 数据源合并 / coerce 联动（FR-023…FR-027）──
# 契约权威：contracts/context-channel-contract.md §9 · spec Session 2026-12-10
# 裁定 7…9（关键字优先 · RunConfig.context 兜底 · 不报错）· T050（先写先失败）。


@dataclasses.dataclass
class _KwCtx:
    user: str
    n: int = 1


def _schema_node_graph(seen: dict, schema: object = _KwCtx) -> object:
    def node(state: dict) -> dict:
        seen["state"] = state
        seen["context"] = getattr(state, "context", None)
        return {"x": 1}

    builder = StateGraph(_State, schema)
    builder.add_node("n", node)
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    return builder.compile()


class TestContextKeywordIncrement:
    def test_invoke_keyword_context_reaches_node(self) -> None:
        # SC-013（invoke 侧）：关键字值到达节点（同一对象）。
        seen: dict = {}
        compiled = _single_node_graph(seen)
        ctx = {"user": "u1"}

        out = compiled.invoke({"x": 0}, context=ctx)

        assert seen["context"] is ctx
        assert list(out) == ["x"]
        assert "context" not in out

    def test_stream_keyword_context_reaches_node(self) -> None:
        # SC-013（stream 侧）：关键字值到达节点；values 载荷仍无 context。
        seen: dict = {}
        compiled = _single_node_graph(seen)
        ctx = {"user": "u1"}

        events = list(compiled.stream({"x": 0}, context=ctx, stream_mode="values"))

        assert seen["context"] is ctx
        assert events
        assert all("context" not in event["payload"] for event in events)

    def test_keyword_wins_over_run_config_context_without_error(self) -> None:
        # SC-015 / 裁定 9：同提供且不等 ⇒ 关键字胜出 · 不报错。
        seen: dict = {}
        compiled = _single_node_graph(seen)
        kw = {"user": "kw"}

        compiled.invoke(
            {"x": 0}, RunConfig(context={"user": "cfg"}), context=kw
        )

        assert seen["context"] is kw

    def test_keyword_wins_over_mapping_config_context_without_error(self) -> None:
        # SC-015：mapping 形态 config（经 from_dict 也落 RunConfig.context）同规则。
        seen: dict = {}
        compiled = _single_node_graph(seen)
        kw = {"user": "kw"}

        compiled.invoke({"x": 0}, {"context": {"user": "cfg"}}, context=kw)

        assert seen["context"] is kw

    def test_run_config_context_is_fallback_when_keyword_omitted(self) -> None:
        # SC-015：仅 RunConfig.context ⇒ 兜底到达（FR-002 旧口径回归 · 无 schema）。
        seen: dict = {}
        compiled = _single_node_graph(seen)
        ctx = {"user": "cfg"}

        compiled.invoke({"x": 0}, RunConfig(context=ctx))

        assert seen["context"] is ctx

    def test_explicit_keyword_none_falls_back_to_run_config(self) -> None:
        # 关键字显式 None ≡ 未提供（不可区分 ⇒ 兜底）。
        seen: dict = {}
        compiled = _single_node_graph(seen)
        ctx = {"user": "cfg"}

        compiled.invoke({"x": 0}, RunConfig(context=ctx), context=None)

        assert seen["context"] is ctx

    def test_schema_coerces_keyword_dict_to_instance(self) -> None:
        # SC-014 联动：schema + 关键字 dict ⇒ 节点读实例（E-06 同构）。
        seen: dict = {}
        compiled = _schema_node_graph(seen)

        compiled.invoke({"x": 0}, context={"user": "u1", "n": 2})

        assert isinstance(seen["context"], _KwCtx)
        assert seen["context"].user == "u1"
        assert seen["context"].n == 2

    def test_schema_coerces_fallback_run_config_dict_to_instance(self) -> None:
        # 接管条件含「schema 非 None」⇒ 兜底源同样过 coerce（合并结果统一 coerce）。
        seen: dict = {}
        compiled = _schema_node_graph(seen)

        compiled.invoke({"x": 0}, RunConfig(context={"user": "u1"}))

        assert isinstance(seen["context"], _KwCtx)
        assert seen["context"].user == "u1"

    def test_stream_schema_coerces_keyword_dict_to_instance(self) -> None:
        seen: dict = {}
        compiled = _schema_node_graph(seen)

        list(compiled.stream({"x": 0}, context={"user": "u1"}, stream_mode="values"))

        assert isinstance(seen["context"], _KwCtx)
        assert seen["context"].user == "u1"

    def test_schema_failure_raises_original_and_carrier_restored(self) -> None:
        # IR-4 / E-07：缺必填 ⇒ schema 原 TypeError 直达；失败后载体复原
        # （连续两次运行不泄漏 · FR-008）。
        seen: dict = {}
        compiled = _schema_node_graph(seen)

        with pytest.raises(TypeError) as excinfo:
            compiled.invoke({"x": 0}, context={"n": 5})
        assert "user" in str(excinfo.value)

        compiled.invoke({"x": 0})
        assert seen["context"] is None
        assert type(seen["state"]) is dict

    def test_zero_regression_without_keyword_and_schema(self) -> None:
        # SC-013 零回归：不传 context= 且无 schema ⇒ 接管条件皆假 ⇒
        # config 逐字节原样（精确 dict · 键集 / 路由 / 载荷口径不变）。
        seen: dict = {}
        compiled = _single_node_graph(seen)

        out = compiled.invoke({"x": 0})

        assert type(seen["state"]) is dict
        assert seen["context"] is None
        assert list(out) == ["x"]
        assert "context" not in out
