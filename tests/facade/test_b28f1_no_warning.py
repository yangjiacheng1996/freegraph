# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B28F1 · **去告警 + metadata 保持**（T018 · US4 · SC-004 · I-10）。

判据：

* ① ``add_node(..., defer=True)`` **零告警**（``warnings.catch_warnings``
  捕获数 == 0 · 构建 + 编译 + 运行全程）；
* ② ``defer=False`` 同样零告警（双态）；
* ③ ``get_graph()`` 的 ``metadata["defer"]`` 保持 ``True``（FR-007 ·
  上游 ``_draw.py:223-224`` 同款）；
* ④ mermaid 渲染含 defer 标记（L1 结构图渲染面 · 行业定位 §2.1 回归守卫）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import operator
import warnings
from typing import Annotated, Any

from typing_extensions import TypedDict

from freegraph.graph import START, StateGraph


class _State(TypedDict):
    log: Annotated[list, operator.add]


def _mk(name: str):
    def fn(state: dict[str, Any]) -> dict[str, Any]:
        return {"log": [name]}

    return fn


def _build(defer: bool):
    b = StateGraph(_State)
    b.add_node("a", _mk("a"))
    b.add_node("d", _mk("d"), defer=defer)
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    return b


def test_defer_true_emits_no_warning() -> None:
    """SC-004 ① · ``defer=True`` 全程零告警（构建 + 编译 + 运行）。"""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        app = _build(True).compile()
        app.invoke({"log": []})
    defer_warnings = [
        w for w in caught if "defer" in str(w.message)
    ]
    assert defer_warnings == [], [str(w.message) for w in defer_warnings]


def test_defer_false_emits_no_warning() -> None:
    """SC-004 ② · ``defer=False`` 零告警（双态守卫）。"""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        app = _build(False).compile()
        app.invoke({"log": []})
    assert [w for w in caught if "defer" in str(w.message)] == []


def test_metadata_defer_preserved() -> None:
    """FR-007 · ``get_graph()`` 的 ``metadata["defer"]`` 保持 True。"""
    app = _build(True).compile()
    graph = app.get_graph()
    node = next(n for n in graph.nodes if n.id == "d")
    assert node.metadata["defer"] is True
    node_a = next(n for n in graph.nodes if n.id == "a")
    assert node_a.metadata.get("defer", False) is not True


def test_mermaid_contains_defer_marker() -> None:
    """FR-007 · mermaid 渲染含 defer 标记（回归守卫 · KEEP-1 同源）。"""
    app = _build(True).compile()
    text = app.get_graph().draw_mermaid()
    assert "defer" in text
