# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · SVG 合法性 / 图结构 / 转义 / 稳定标识。"""

from __future__ import annotations

import xml.etree.ElementTree as ET

from freegraph.contracts.graph import Edge, Graph, Node
from freegraph.rendering import render_svg

SVG = "{http://www.w3.org/2000/svg}"


def _root(text: str) -> ET.Element:
    return ET.fromstring(text)


def test_basic_svg_and_empty(empty_graph: Graph, chain_graph: Graph) -> None:
    root = _root(render_svg(empty_graph))
    assert root.tag == f"{SVG}svg"
    assert root.find(f"{SVG}rect") is not None
    root = _root(render_svg(chain_graph))
    ids = [g.attrib["data-node-id"] for g in root.iter(f"{SVG}g") if "data-node-id" in g.attrib]
    assert "a" in ids and "b" in ids
    assert any("data-source" in g.attrib for g in root.iter(f"{SVG}g"))


def test_conditional_edges_and_metadata(full_graph: Graph) -> None:
    text = render_svg(full_graph)
    root = _root(text)
    edges = [g for g in root.iter(f"{SVG}g") if "data-source" in g.attrib]
    conditional = [g for g in edges if g.attrib["data-conditional"] == "true"]
    assert len(conditional) == 1
    assert "needs_tool" in text
    assert "defer = True" in text
    assert "__interrupt = approval" in text
    paths = conditional[0].findall(f"{SVG}path")
    assert paths and paths[0].attrib.get("stroke-dasharray") == "6 4"


def test_stable_identifiers(chain_graph: Graph) -> None:
    root = _root(render_svg(chain_graph))
    nodes = [g for g in root.iter(f"{SVG}g") if g.attrib.get("class") == "node"]
    edges = [g for g in root.iter(f"{SVG}g") if g.attrib.get("class") == "edge"]
    assert [g.attrib["id"] for g in nodes] == ["node-0", "node-1"]
    assert edges[0].attrib["id"] == "edge-0"
    assert edges[0].attrib["data-source"] == "a"
    assert edges[0].attrib["data-target"] == "b"
    assert edges[0].attrib["data-conditional"] == "false"


def test_escaping_and_unusual_names() -> None:
    graph = Graph(
        nodes=(Node(id='a<&"'), Node(id="x\ny")),
        edges=(Edge(source='a<&"', target="x\ny", conditional=True, data="<&\""),),
    )
    text = render_svg(graph)
    root = _root(text)
    assert "a&lt;&amp;&quot;" in text or "a&lt;&amp;&quot;" in ET.tostring(root, encoding="unicode")
    assert "<script" not in text and "<foreignObject" not in text and "<image" not in text


def test_self_loop_and_cycle_render(self_loop_graph: Graph, cycle_graph: Graph) -> None:
    self_text = render_svg(self_loop_graph)
    cycle_text = render_svg(cycle_graph)
    assert self_text.count("<path") >= 2
    assert cycle_text.count("data-source") >= 3
