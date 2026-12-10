# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""B8F2 增量 · `stream(subgraphs=True)` 事件穿透 · 机制就绪（T080 · FR-039 · SC-025 · D-17）。

判据来源：spec FR-039 / SC-025 · 契约 §11.2 · data-model §9.4（IS-28）· 上游实测
E-21（`langgraph 1.2.11` · 2026-12-10 重核）。

**机制就绪**（裁定 13）：v1 无子图运行期（本体归 B27F1）⇒ 根图 `ns = ()` · 无子图事件；
本轮只验证**穿透管道**形态。子图落地时穿透自动生效（B27F1 承接）。
"""

from __future__ import annotations

from typing import Annotated, TypedDict

import pytest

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


class TestV1SubgraphsTupleForm:
    """① v1 + subgraphs=True：`(ns, 信封)` 二元组 · 根 ns == () · 信封恰四键（IS-28 · V24）。"""

    def test_events_are_ns_envelope_tuples(self) -> None:
        compiled = _linear()
        events = list(compiled.stream({"x": 0}, stream_mode="values", subgraphs=True))
        assert events
        for e in events:
            assert isinstance(e, tuple), f"v1+subgraphs 事件应为二元组，实为 {type(e)}"
            assert len(e) == 2
            ns, env = e
            assert ns == (), "根图命名空间应为空元组"
            assert isinstance(env, dict)
            assert set(env) == {"stream_mode", "payload", "run_id", "thread_id"}, (
                "内层信封应恰为 v1 四键"
            )

    def test_multi_mode_unified_binary_tuple(self) -> None:
        """freegraph 信封自带 stream_mode ⇒ 单/多 mode **统一二元组**（上游多 mode 是
        三元组 `(ns, mode, chunk)` · 差异归 X-1 · P-25）。"""
        compiled = _linear()
        events = list(
            compiled.stream(
                {"x": 0}, stream_mode=["values", "updates"], subgraphs=True
            )
        )
        assert events
        for e in events:
            assert isinstance(e, tuple) and len(e) == 2, "多 mode 也应是统一二元组"
            ns, env = e
            assert ns == ()
            assert "stream_mode" in env

    def test_wrap_preserves_envelope_content(self) -> None:
        """包裹不改信封内容（与缺省 subgraphs=False 的载荷逐字一致 · run_id 因调用而异）。"""
        compiled = _linear()
        plain = list(compiled.stream({"x": 0}, stream_mode="values"))
        wrapped = list(compiled.stream({"x": 0}, stream_mode="values", subgraphs=True))
        assert len(plain) == len(wrapped)
        for p, w in zip(plain, wrapped):
            ns, env = w
            assert ns == ()
            assert env["stream_mode"] == p["stream_mode"]
            assert env["payload"] == p["payload"]
            assert env["thread_id"] == p["thread_id"]


class TestV2SubgraphsPlainEnvelope:
    """② v2 + subgraphs=True：普通 v2 信封（ns 在键内 · 不包裹 · 上游同款 E-21）。"""

    def test_v2_subgraphs_yields_plain_envelope(self) -> None:
        compiled = _linear()
        events = list(
            compiled.stream(
                {"x": 0}, stream_mode="values", subgraphs=True, version="v2"
            )
        )
        assert events
        for e in events:
            assert isinstance(e, dict), "v2+subgraphs 应是普通信封 dict（不包裹二元组）"
            assert e["ns"] == (), "ns 应在信封键内且为根命名空间"
            assert "type" in e
            assert set(e) == {"type", "ns", "data", "interrupts", "run_id", "thread_id"}


class TestDefaultUnchanged:
    """③ 缺省 subgraphs=False：与增量前逐字一致（FR-042 零回归）。"""

    def test_default_yields_dicts_not_tuples(self) -> None:
        compiled = _linear()
        events = list(compiled.stream({"x": 0}, stream_mode="values"))
        assert events
        for e in events:
            assert isinstance(e, dict), "缺省 subgraphs=False 应产出 dict（非二元组）"
            assert "stream_mode" in e
            assert "type" not in e

    def test_v1_default_explicit_false_same_as_omitted(self) -> None:
        compiled = _linear()
        omitted = list(compiled.stream({"x": 0}, stream_mode="values"))
        explicit = list(
            compiled.stream({"x": 0}, stream_mode="values", subgraphs=False)
        )
        assert len(omitted) == len(explicit)
        for o, x in zip(omitted, explicit):
            assert o["stream_mode"] == x["stream_mode"]
            assert o["payload"] == x["payload"]


class TestNoSubgraphEvents:
    """④ 无子图事件（v1 无子图运行期 · 根 ns 恒 () · B27F1 承接子图本体）。"""

    def test_all_ns_empty_no_subgraph_events(self) -> None:
        compiled = _linear()
        events = list(
            compiled.stream({"x": 0}, stream_mode=["values", "updates"], subgraphs=True)
        )
        assert events
        for e in events:
            ns, env = e
            assert ns == (), "v1 无子图 ⇒ 所有事件 ns 恒为根命名空间 ()"


class TestSubgraphsVersionValidation:
    """subgraphs 与 version 正交（v1 / v2 都接受 subgraphs=True · 不再 NotImplementedError）。"""

    def test_subgraphs_true_no_longer_raises(self) -> None:
        compiled = _linear()
        # 增量前：subgraphs=True ⇒ NotImplementedError；增量后：机制就绪
        assert list(compiled.stream({"x": 0}, stream_mode="values", subgraphs=True))
        assert list(
            compiled.stream(
                {"x": 0}, stream_mode="values", subgraphs=True, version="v2"
            )
        )