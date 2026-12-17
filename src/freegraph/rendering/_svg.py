# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 SVG 序列化：手动 XML 生成、稳定 data-*、无外部资源。

2026-12-17 增量（B23F1 · T-2 · D-16）：`clusters` 组先行（背景 → 簇盒 → 边 →
节点）；每簇 `data-cluster-id`（原始前缀 · XML 转义）——B34F1 消费口径。
"""

from __future__ import annotations

from ._font import FontAtlas
from ._layout import (
    _CLUSTER_FILL,
    _CLUSTER_STROKE,
    _CLUSTER_TEXT,
    ClusterBox,
    Layout,
    LayoutEdge,
    LayoutNode,
)
from ._options import RenderOptions

__all__ = ["render_svg"]


def _escape_xml(text: object) -> str:
    value = str(text)
    value = "".join(
        char
        for char in value
        if char in "\t\n\r"
        or 0x20 <= ord(char) <= 0xD7FF
        or 0xE000 <= ord(char) <= 0xFFFD
        or 0x10000 <= ord(char) <= 0x10FFFF
    )
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def _line_height(atlas: FontAtlas, font_size: int) -> int:
    return max(1, round(atlas.line_height * font_size / 16))


def _node_markup(node: LayoutNode, options: RenderOptions, line_height: int) -> list[str]:
    lines = [
        f'  <g id="node-{node.input_index}" class="node" '
        f'data-node-id="{_escape_xml(node.id)}">',
        f'    <rect x="{node.x}" y="{node.y}" width="{node.width}" '
        f'height="{node.height}" rx="4" fill="{_escape_xml(options.node_fill)}" '
        f'stroke="{_escape_xml(options.node_stroke)}" stroke-width="1.5"/>',
        f'    <text x="{node.x + node.width // 2}" '
        f'y="{node.y + options.node_padding + options.font_size}" '
        f'text-anchor="middle" font-family="sans-serif" '
        f'font-size="{options.font_size}" fill="{_escape_xml(options.text_color)}">',
    ]
    for index, line in enumerate(node.lines):
        y = node.y + options.node_padding + options.font_size + index * line_height
        lines.append(
            f'      <tspan x="{node.x + node.width // 2}" y="{y}">'
            f"{_escape_xml(line.text)}</tspan>"
        )
    lines.extend(["    </text>", "  </g>"])
    return lines


def _edge_markup(
    edge: LayoutEdge, options: RenderOptions, line_height: int
) -> list[str]:
    color = options.conditional_edge_color if edge.conditional else options.edge_color
    marker = "arrow-conditional" if edge.conditional else "arrow"
    path = "M " + " L ".join(f"{point.x} {point.y}" for point in edge.points)
    classes = "edge edge--conditional" if edge.conditional else "edge"
    lines = [
        f'  <g id="edge-{edge.input_index}" class="{classes}" '
        f'data-source="{_escape_xml(edge.source)}" '
        f'data-target="{_escape_xml(edge.target)}" '
        f'data-conditional="{"true" if edge.conditional else "false"}">',
        f'    <path d="{path}" fill="none" stroke="{_escape_xml(color)}" '
        f'stroke-width="1.5"'
        + (' stroke-dasharray="6 4"' if edge.conditional else "")
        + f' marker-end="url(#{marker})"/>',
    ]
    if edge.label is not None and edge.label_box is not None:
        box = edge.label_box
        lines.extend(
            [
                f'    <rect x="{box.x}" y="{box.y}" width="{box.width}" '
                f'height="{box.height}" rx="2" '
                f'fill="{_escape_xml(options.background_color)}" '
                f'stroke="{_escape_xml(color)}" stroke-width="1"/>',
                f'    <text x="{box.x + box.width // 2}" '
                f'y="{box.y + line_height - 6}" text-anchor="middle" '
                f'font-family="sans-serif" font-size="{options.font_size}" '
                f'fill="{_escape_xml(color)}">{_escape_xml(edge.label)}</text>',
            ]
        )
    lines.append("  </g>")
    return lines


def _cluster_markup(
    index: int, cluster: ClusterBox, options: RenderOptions, line_height: int
) -> list[str]:
    """B23F1 簇盒（D-16）：`data-cluster-id` = 原始前缀（§6.4 转义）。"""
    box = cluster.box
    return [
        f'    <g id="cluster-{index}" class="cluster" '
        f'data-cluster-id="{_escape_xml(cluster.prefix)}">',
        f'      <rect x="{box.x}" y="{box.y}" width="{box.width}" '
        f'height="{box.height}" rx="6" fill="{_escape_xml(_CLUSTER_FILL)}" '
        f'stroke="{_escape_xml(_CLUSTER_STROKE)}" stroke-width="1.5"/>',
        f'      <text x="{box.x + 8}" y="{box.y + line_height}" '
        f'text-anchor="start" font-family="sans-serif" '
        f'font-size="{options.font_size}" '
        f'fill="{_escape_xml(_CLUSTER_TEXT)}">{_escape_xml(cluster.label)}</text>',
        "    </g>",
    ]


def render_svg(layout: Layout, options: RenderOptions, atlas: FontAtlas) -> str:
    """返回合法、确定、无外部资源的 SVG 文本。"""
    width = layout.width
    height = layout.height
    line_height = _line_height(atlas, options.font_size)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="freegraph graph">',
        "  <defs>",
        '    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="6" markerHeight="6" orient="auto">',
        f'      <path d="M 0 0 L 10 5 L 0 10 z" fill="{_escape_xml(options.edge_color)}"/>',
        "    </marker>",
        '    <marker id="arrow-conditional" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="6" markerHeight="6" orient="auto">',
        f'      <path d="M 0 0 L 10 5 L 0 10 z" '
        f'fill="{_escape_xml(options.conditional_edge_color)}"/>',
        "    </marker>",
        "  </defs>",
        f'  <rect id="background" x="0" y="0" width="{width}" height="{height}" '
        f'fill="{_escape_xml(options.background_color)}"/>',
    ]
    if layout.clusters:  # B23F1：簇盒组在边组之前（背景 → 簇盒 → 边 → 节点）
        lines.append('  <g id="clusters">')
        for index, cluster in enumerate(layout.clusters):
            lines.extend(_cluster_markup(index, cluster, options, line_height))
        lines.append("  </g>")
    lines.append('  <g id="edges">')
    for edge in layout.edges:
        lines.extend(_edge_markup(edge, options, line_height))
    lines.append("  </g>")
    lines.append('  <g id="nodes">')
    for node in layout.nodes:
        lines.extend(_node_markup(node, options, line_height))
    lines.extend(["  </g>", "</svg>"])
    return "\n".join(lines) + "\n"
