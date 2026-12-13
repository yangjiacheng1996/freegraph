# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B7F2 增量（2026-12-13/14）· `transformers=` 持有面 + 类型收紧（T064 · FR-029 / FR-032 · SC-019）。

判据来源：``specs/b7f2-compile/spec.md`` 增量节 FR-029 / FR-032 / SC-019 ·
plan 增量节 DD-23（实证 = **纯流式消费** ⇒ B7F2 只持有 · 消费 owner = B8F2 /
B30F1）/ DD-24（注解收紧走契约修订 · X-12 命名差异维持）·
research §7 E-61 / E-62 / DR-17。

⚠️ 「传参」口径（spec FR-029）：= 以 ``CompiledGraph.transformers`` **公开属性**为
载体；``stream_events`` 的 ``transformers`` kwarg 扩签名属 **B8F2**，本增量
**拒绝现状不变**（E-62 · ``_stategraph.py`` 的显式 ``TypeError``）。
"""

from __future__ import annotations

import inspect
import types
import typing
from typing import Any, TypedDict

import pytest

from freegraph.graph import END, START, StateGraph


class CounterState(TypedDict):
    count: int


def _graph() -> StateGraph:
    graph = StateGraph(CounterState)
    graph.add_node("a", lambda state: {})
    graph.add_edge(START, "a")
    graph.add_edge("a", END)
    return graph


def _transformer_placeholder(scope: Any = None) -> Any:
    """占位 transformer 形态（持有面不实例化 · 消费属 B8F2）。"""
    return None


# ────────────────────────────────────────────────────────────────────────────
# ① 持有面：compile(transformers=...) ⇒ compiled.transformers 身份保留（X-12）
# ────────────────────────────────────────────────────────────────────────────


def test_transformers_recorded_with_identity() -> None:
    sentinel = [_transformer_placeholder]
    compiled = _graph().compile(transformers=sentinel)
    assert compiled.transformers is sentinel, "X-12：持有面身份保留"


def test_transformers_default_is_none() -> None:
    compiled = _graph().compile()
    assert compiled.transformers is None


# ────────────────────────────────────────────────────────────────────────────
# ② 类型收紧：注解静态可解析（Sequence[Callable[[tuple[str, ...]], Any]] | None）
# ────────────────────────────────────────────────────────────────────────────


def test_transformers_annotation_is_tightened() -> None:
    parameters = inspect.signature(StateGraph.compile).parameters
    annotation = parameters["transformers"].annotation
    text = annotation if isinstance(annotation, str) else repr(annotation)
    assert "Sequence" in text and "Callable" in text, (
        f"transformers 注解应含 Sequence/Callable 形态；实际 = {text!r}"
    )
    # 结构化解析（模块级 ``from __future__ import annotations`` ⇒ 字符串注解）：
    hints = typing.get_type_hints(StateGraph.compile)
    resolved = hints["transformers"]
    origin = typing.get_origin(resolved)
    assert origin in (typing.Union, types.UnionType), (
        f"应为 Union（X | None · 新旧两种形态皆可）；实际 = {resolved!r}"
    )


def test_cache_annotation_stays_any_with_contract_docstring() -> None:
    """DD-24：``cache`` 保持 ``Any`` + docstring 写明结构化契约（get/set/clear）。"""
    parameters = inspect.signature(StateGraph.compile).parameters
    annotation = parameters["cache"].annotation
    text = annotation if isinstance(annotation, str) else repr(annotation)
    assert text.strip() == "Any", f"cache 注解应保持 Any（DD-24）；实际 = {text!r}"
    doc = StateGraph.compile.__doc__ or ""
    for method in ("get", "set", "clear"):
        assert method in doc, f"compile docstring 应写明 cache 结构化契约（{method}）"


# ────────────────────────────────────────────────────────────────────────────
# ③ 消费面边界：stream_events 拒绝 transformers kwarg 的现状不变（E-62）
# ────────────────────────────────────────────────────────────────────────────


def test_stream_events_still_rejects_transformers_kwarg() -> None:
    compiled = _graph().compile(transformers=[_transformer_placeholder])
    with pytest.raises(TypeError, match="does not carry the parameter\\(s\\) transformers"):
        compiled.stream_events({"count": 0}, transformers=[_transformer_placeholder])
