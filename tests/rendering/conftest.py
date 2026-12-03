# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 渲染器测试夹具。"""

from __future__ import annotations

import pytest

from freegraph.contracts.graph import Edge, Graph, Node


@pytest.fixture
def empty_graph() -> Graph:
    return Graph()


@pytest.fixture
def chain_graph() -> Graph:
    return Graph(
        nodes=(Node(id="a"), Node(id="b")),
        edges=(Edge(source="a", target="b"),),
    )


@pytest.fixture
def full_graph() -> Graph:
    return Graph(
        nodes=(
            Node(id="__start__"),
            Node(id="a", metadata={"defer": True}),
            Node(id="b", metadata={"__interrupt": "approval"}),
            Node(id="__end__"),
        ),
        edges=(
            Edge(source="__start__", target="a"),
            Edge(source="a", target="b", conditional=True, data="needs_tool"),
            Edge(source="a", target="b"),
            Edge(source="b", target="__end__"),
        ),
    )


@pytest.fixture
def cjk_graph() -> Graph:
    return Graph(
        nodes=(Node(id="中文节点"), Node(id="日本語ノード"), Node(id="한국어")),
        edges=(Edge(source="中文节点", target="日本語ノード"),),
    )


@pytest.fixture
def self_loop_graph() -> Graph:
    return Graph(nodes=(Node(id="a"),), edges=(Edge(source="a", target="a"),))


@pytest.fixture
def parallel_graph() -> Graph:
    return Graph(
        nodes=(Node(id="a"), Node(id="b")),
        edges=(
            Edge(source="a", target="b"),
            Edge(source="a", target="b", conditional=True, data="again"),
        ),
    )


@pytest.fixture
def cycle_graph() -> Graph:
    return Graph(
        nodes=(Node(id="a"), Node(id="b"), Node(id="c")),
        edges=(
            Edge(source="a", target="b"),
            Edge(source="b", target="c"),
            Edge(source="c", target="a"),
        ),
    )
