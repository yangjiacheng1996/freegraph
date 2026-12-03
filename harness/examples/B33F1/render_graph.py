# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 最小示例：Graph → SVG / PNG（调用方自行落盘）。"""

from __future__ import annotations

from pathlib import Path

from freegraph.contracts.graph import Edge, Graph, Node
from freegraph.rendering import RenderOptions, render_png, render_svg


def main() -> int:
    graph = Graph(
        nodes=(
            Node(id="__start__"),
            Node(id="llm", metadata={"defer": True}),
            Node(id="中文节点", metadata={"__interrupt": "approval"}),
            Node(id="__end__"),
        ),
        edges=(
            Edge(source="__start__", target="llm"),
            Edge(source="llm", target="中文节点", conditional=True, data="needs_tool"),
            Edge(source="中文节点", target="__end__"),
        ),
    )
    options = RenderOptions(background_color="#F8FAFC")
    svg = render_svg(graph, options=options)
    png = render_png(graph, options=options)

    out = Path("/tmp")
    (out / "b33f1-graph.svg").write_text(svg, encoding="utf-8")
    (out / "b33f1-graph.png").write_bytes(png)
    print(f"svg={len(svg)} bytes · png={len(png)} bytes")
    print("/tmp/b33f1-graph.svg")
    print("/tmp/b33f1-graph.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
