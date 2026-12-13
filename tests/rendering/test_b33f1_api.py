# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · 公开入口 / 类型 / 编译前渲染 / 惰性。"""

from __future__ import annotations

import subprocess
import sys
from typing import TypedDict

import pytest

import freegraph
import freegraph.graph
from freegraph.contracts.graph import Graph, Node
from freegraph.graph import END, START, StateGraph
from freegraph.rendering import RenderOptions, render_png, render_svg


class _State(TypedDict, total=False):
    value: int


def _node(state: dict) -> dict:
    return {}


def test_public_all_and_types() -> None:
    import freegraph.rendering as rendering

    assert rendering.__all__ == ["RenderOptions", "render_png", "render_svg"]
    assert render_svg(Graph()).startswith("<svg")
    assert render_png(Graph()).startswith(b"\x89PNG")
    assert isinstance(render_svg(Graph()), str)
    assert isinstance(render_png(Graph()), bytes)


def test_options_none() -> None:
    graph = Graph(nodes=(Node(id="a"),))
    assert render_svg(graph) == render_svg(graph, options=None)
    assert render_png(graph) == render_png(graph, options=None)


def test_type_errors() -> None:
    with pytest.raises(TypeError):
        render_svg(object())  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        render_png(Graph(), options=object())  # type: ignore[arg-type]


def test_compile_before_invoke_and_xray() -> None:
    builder = StateGraph(_State)
    builder.add_node("node", _node)
    builder.add_edge(START, "node")
    builder.add_edge("node", END)
    compiled = builder.compile()
    graph_false = compiled.get_graph(xray=False)
    graph_true = compiled.get_graph(xray=True)
    assert render_svg(graph_false)
    assert render_png(graph_false)
    assert render_svg(graph_true)
    assert render_png(graph_true)
    assert (graph_true.nodes, graph_true.edges) == (graph_false.nodes, graph_false.edges)


def test_facade_unchanged_and_no_graph_methods() -> None:
    assert freegraph.graph.__all__ == [
        "StateGraph",
        "START",
        "END",
        "Send",
        "interrupt",
        "Command",
        "RunConfig",
        "get_stream_writer",
        # ── 2026-12-06 B2F2 增量（门面 8 → 10 · R2 · 只增不删）──
        "MessagesState",
        "add_messages",
        # ── 2026-12-13 B31F1 增量（门面 10 → 11 · +get_store · Q4 追认 X-03）──
        "get_store",
    ]
    assert not hasattr(Graph, "draw_svg")
    assert not hasattr(Graph, "draw_png")


def test_import_freegraph_is_lazy() -> None:
    code = (
        "import sys, freegraph\n"
        "print('freegraph.rendering' in sys.modules)\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "False"
