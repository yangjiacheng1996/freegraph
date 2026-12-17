# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B22F1 · 门面 ``get_graph`` 行为（C13 / C26）。"""

from __future__ import annotations

from typing import Any

from freegraph.contracts.graph import Graph

from ._builder_support import State, node_a
from ._compiled_support import build_minimal_graph


def _nodes_and_edges(graph: Graph) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    return graph.nodes, graph.edges


def test_get_graph_returns_own_graph_type() -> None:
    compiled = build_minimal_graph().compile()
    graph = compiled.get_graph()
    assert type(graph).__module__ == "freegraph.contracts.graph"
    assert type(graph).__name__ == "Graph"


def test_xray_true_and_false_are_identical_in_v1() -> None:
    compiled = build_minimal_graph(conditional=True).compile()
    assert _nodes_and_edges(compiled.get_graph(xray=True)) == _nodes_and_edges(
        compiled.get_graph(xray=False)
    )


def test_xray_accepts_non_bool_truthy_and_falsy() -> None:
    compiled = build_minimal_graph().compile()
    expected = _nodes_and_edges(compiled.get_graph(xray=False))
    assert _nodes_and_edges(compiled.get_graph(xray=1)) == expected
    assert _nodes_and_edges(compiled.get_graph(xray=0)) == expected


def test_graph_is_stable_before_and_after_runs() -> None:
    compiled = build_minimal_graph().compile()
    before = compiled.get_graph()
    compiled.invoke({})
    after = compiled.get_graph()
    assert _nodes_and_edges(before) == _nodes_and_edges(after)


def test_graph_is_stable_before_and_after_stream() -> None:
    compiled = build_minimal_graph().compile()
    before = compiled.get_graph()
    list(compiled.stream({}, stream_mode="updates"))
    after = compiled.get_graph()
    assert _nodes_and_edges(before) == _nodes_and_edges(after)


def test_get_graph_does_not_execute_nodes() -> None:
    calls = {"n": 0}

    def counted(state: dict[str, Any]) -> dict[str, Any]:
        calls["n"] += 1
        return {}

    from freegraph.graph import START, StateGraph

    builder = StateGraph(State)
    builder.add_node("a", counted)
    builder.add_edge(START, "a")
    compiled = builder.compile()
    compiled.get_graph()
    assert calls["n"] == 0


def test_get_graph_is_repeatable_and_equal() -> None:
    compiled = build_minimal_graph().compile()
    first = compiled.get_graph()
    second = compiled.get_graph()
    assert first == second
    assert first is not second


def test_graph_has_draw_mermaid_png() -> None:
    compiled = build_minimal_graph().compile()
    assert hasattr(compiled.get_graph(), "draw_mermaid_png")


def test_draw_mermaid_png_returns_bytes_before_invoke() -> None:
    compiled = build_minimal_graph(conditional=True).compile()
    data = compiled.get_graph().draw_mermaid_png()
    assert type(data) is bytes
    assert data


def test_draw_mermaid_png_available_on_xray_true_and_false() -> None:
    compiled = build_minimal_graph().compile()
    assert compiled.get_graph(xray=True).draw_mermaid_png()
    assert compiled.get_graph(xray=False).draw_mermaid_png()


def test_draw_mermaid_png_does_not_execute_nodes() -> None:
    calls = {"n": 0}

    def counted(state: dict[str, Any]) -> dict[str, Any]:
        calls["n"] += 1
        return {}

    from freegraph.graph import START, StateGraph

    builder = StateGraph(State)
    builder.add_node("a", counted)
    builder.add_edge(START, "a")
    compiled = builder.compile()
    assert compiled.get_graph(xray=True).draw_mermaid_png()
    assert calls["n"] == 0


# ── B22F1 增量（2026-12-16 · T-7）· US-B 配套面与零回归（T067）──────────


def test_xray_false_keeps_placeholder_and_deterministic() -> None:
    """**守卫件**（SC-021 · D-09/D-10 口径 · 数据面零改动的门面级守卫）。

    ``xray=False`` ⇒ 子图占位**保留**（不拍平 · 无 ``:`` 前缀节点）且两次导出
    结构逐项相等；``xray=True`` 才拍平（B27F1 数据面判词保持）。"""
    from freegraph.graph import END, START, StateGraph

    inner = StateGraph(State)
    inner.add_node("inner_a", node_a)
    inner.add_edge(START, "inner_a")
    inner.add_edge("inner_a", END)
    parent = StateGraph(State)
    parent.add_node("sub", inner.compile())
    parent.add_edge(START, "sub")
    parent.add_edge("sub", END)
    compiled = parent.compile()

    false_graph = compiled.get_graph(xray=False)
    assert all(":" not in node.id for node in false_graph.nodes)  # 占位保留
    assert {node.id for node in false_graph.nodes} == {
        "__start__",
        "sub",
        "__end__",
    }
    again = compiled.get_graph(xray=False)
    assert _nodes_and_edges(false_graph) == _nodes_and_edges(again)
    # xray=True ⇒ 拍平（前缀节点出现）——B27F1 D-10 判词在门面侧的轻核对
    true_ids = {node.id for node in compiled.get_graph(xray=True).nodes}
    assert "sub:inner_a" in true_ids


def test_nested_graph_mermaid_consumption_via_facade() -> None:
    """**新增判词**（FR-030 门面侧轻核对 · 重判词归 T064 单测 + XR 差分）。"""
    from freegraph.graph import END, START, StateGraph

    inner = StateGraph(State)
    inner.add_node("inner_a", node_a)
    inner.add_edge(START, "inner_a")
    inner.add_edge("inner_a", END)
    parent = StateGraph(State)
    parent.add_node("sub", inner.compile())
    parent.add_edge(START, "sub")
    parent.add_edge("sub", END)
    text = parent.compile().get_graph(xray=True).draw_mermaid()
    assert isinstance(text, str) and text
    assert "subgraph sub" in text  # 簇框出现
    assert text.startswith("---\n")  # frontmatter 起始（T-7）


def test_png_is_content_dependent() -> None:
    """**守卫件翻转**（红点⑦ · 2026-12-17 真实渲染增量）：原 E-24/T067③
    「占位字节与内容无关」判据退役 ⇒ 内容相关（FR-025 · D-11）——
    不同图 ⇒ 不同字节；同图 ⇒ 同字节（确定性保持）。"""
    from freegraph.graph import END, START, StateGraph

    builder_a = StateGraph(State)
    builder_a.add_node("a", node_a)
    builder_a.add_edge(START, "a")
    builder_a.add_edge("a", END)
    data_a = builder_a.compile().get_graph().draw_mermaid_png()
    data_empty = Graph().draw_mermaid_png()
    assert data_a != data_empty  # 内容相关（真实渲染）
    graph = builder_a.compile().get_graph()
    assert graph.draw_mermaid_png() == data_a  # 同图同字节（FR-025 核心保持）


def test_png_cluster_boxes_via_facade() -> None:
    """簇框门面对照（FR-023 · 裁定 12 · 同构口径）：嵌套子图 xray=True ⇒
    图形含簇标识；xray=False（无前缀节点）⇒ 无簇盒。"""
    from freegraph.graph import END, START, StateGraph
    from freegraph.rendering import render_svg

    inner = StateGraph(State)
    inner.add_node("inner_a", node_a)
    inner.add_edge(START, "inner_a")
    inner.add_edge("inner_a", END)
    parent = StateGraph(State)
    parent.add_node("sub", inner.compile())
    parent.add_edge(START, "sub")
    parent.add_edge("sub", END)
    compiled = parent.compile()

    # xray=True ⇒ 前缀节点 ⇒ SVG 含 data-cluster-id（B34F1 消费口径）
    true_graph = compiled.get_graph(xray=True)
    svg = render_svg(true_graph)
    assert 'data-cluster-id="sub"' in svg
    assert true_graph.draw_mermaid_png()  # PNG 同 Layout 消费

    # xray=False ⇒ 无前缀节点 ⇒ 无 clusters 组（同构口径：判据 = 前缀存在性）
    false_graph = compiled.get_graph(xray=False)
    assert 'id="clusters"' not in render_svg(false_graph)
    assert false_graph.draw_mermaid_png()
