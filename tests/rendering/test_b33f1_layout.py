# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · 确定性布局 / 边界 / 性能 smoke。"""

from __future__ import annotations

import time

from freegraph.contracts.graph import Edge, Graph, Node
from freegraph.rendering import RenderOptions, render_png, render_svg
from freegraph.rendering._font import load_atlas
from freegraph.rendering._layout import build_layout


def _layout(graph: Graph):
    return build_layout(graph, RenderOptions(), load_atlas())


def test_empty_layout() -> None:
    layout = _layout(Graph())
    assert layout.nodes == ()
    assert layout.edges == ()
    assert (layout.width, layout.height) == (32, 32)


def test_full_layout_keeps_all_nodes_and_edges(full_graph: Graph) -> None:
    layout = _layout(full_graph)
    assert len(layout.nodes) == 4
    assert len(layout.edges) == 4
    assert {node.id for node in layout.nodes} == {"__start__", "a", "b", "__end__"}
    assert any(edge.conditional for edge in layout.edges)


def test_no_node_overlap_and_arrows_on_boundary() -> None:
    graph = Graph(
        nodes=(Node(id="a"), Node(id="b"), Node(id="c")),
        edges=(Edge(source="a", target="b"), Edge(source="a", target="c")),
    )
    layout = _layout(graph)
    for index, left in enumerate(layout.nodes):
        for right in layout.nodes[index + 1 :]:
            assert not (
                left.x < right.x + right.width
                and right.x < left.x + left.width
                and left.y < right.y + right.height
                and right.y < left.y + left.height
            )
    by_id = {node.id: node for node in layout.nodes}
    for edge in layout.edges:
        tip = edge.arrow[0]
        target = by_id[edge.target]
        assert (
            target.x <= tip.x <= target.x + target.width
            and target.y <= tip.y <= target.y + target.height
        )


def test_self_loop_parallel_and_cycle_are_deterministic(
    self_loop_graph: Graph, parallel_graph: Graph, cycle_graph: Graph
) -> None:
    for graph in (self_loop_graph, parallel_graph, cycle_graph):
        first = _layout(graph)
        second = _layout(graph)
        assert first == second
        assert first.nodes
        assert first.edges
        assert all(edge.points for edge in first.edges)


def test_empty_name_and_metadata_wrap() -> None:
    graph = Graph(
        nodes=(Node(id="a", metadata={"key": "值" * 40}),),
        edges=(),
    )
    layout = _layout(graph)
    assert layout.nodes[0].height > 40


def test_performance_smoke_100_nodes_200_edges() -> None:
    nodes = tuple(Node(id=f"n{i}") for i in range(100))
    edges = tuple(
        Edge(source=f"n{i}", target=f"n{i + 1}")
        for i in range(99)
    ) + tuple(
        Edge(source=f"n{i}", target=f"n{i + 2}", conditional=True, data="x")
        for i in range(98)
    )
    graph = Graph(nodes=nodes, edges=edges[:200])
    start = time.monotonic()
    assert render_svg(graph)
    assert render_png(graph)
    elapsed = time.monotonic() - start
    # 软目标 = 2 秒；这里只防挂死，CI 慢档不因性能软目标判失败。
    assert elapsed < 10.0
