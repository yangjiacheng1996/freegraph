# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 确定性布局：校验 → 回边 → 分层 → 节点盒 → 边路径 → 画布。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import heapq

from freegraph.contracts.graph import Edge, Graph, Node, _metadata_entries

from ._font import FontAtlas, text_width, wrap_text
from ._options import RenderOptions

__all__ = [
    "Box",
    "Layout",
    "LayoutEdge",
    "LayoutNode",
    "Point",
    "TextLine",
    "build_layout",
]

_MAX_TEXT_WIDTH = 480


@dataclass(frozen=True, slots=True)
class Point:
    x: int
    y: int


@dataclass(frozen=True, slots=True)
class Box:
    x: int
    y: int
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class TextLine:
    text: str
    width: int
    kind: str = "label"


@dataclass(frozen=True, slots=True)
class LayoutNode:
    id: str
    name: str
    lines: tuple[TextLine, ...]
    rank: int
    x: int
    y: int
    width: int
    height: int
    input_index: int


@dataclass(frozen=True, slots=True)
class LayoutEdge:
    source: str
    target: str
    conditional: bool
    label: str | None
    points: tuple[Point, ...]
    arrow: tuple[Point, Point, Point]
    label_box: Box | None
    input_index: int


@dataclass(frozen=True, slots=True)
class Layout:
    nodes: tuple[LayoutNode, ...]
    edges: tuple[LayoutEdge, ...]
    width: int
    height: int
    margin: int


def _validate(graph: Graph) -> tuple[tuple[Node, ...], tuple[Edge, ...]]:
    if not isinstance(graph, Graph):
        raise TypeError(f"graph 必须是 freegraph.contracts.graph.Graph，收到 {type(graph)!r}")
    nodes = tuple(graph.nodes)
    edges = tuple(graph.edges)
    ids: set[str] = set()
    for node in nodes:
        if not isinstance(node, Node):
            raise ValueError(f"Graph.nodes 含非 Node 元素：{node!r}")
        if not isinstance(node.id, str) or not node.id:
            raise ValueError(f"Node.id 必须是非空 str，收到 {node.id!r}")
        if node.id in ids:
            raise ValueError(f"Node.id 重复：{node.id!r}")
        if node.name is not None and not isinstance(node.name, str):
            raise ValueError(f"Node.name 必须是 str | None：{node.name!r}")
        if not isinstance(node.metadata, Mapping):
            raise ValueError(f"Node.metadata 必须是 Mapping：{node.metadata!r}")
        ids.add(node.id)
    for edge in edges:
        if not isinstance(edge, Edge):
            raise ValueError(f"Graph.edges 含非 Edge 元素：{edge!r}")
        if not isinstance(edge.source, str) or edge.source not in ids:
            raise ValueError(f"Edge.source 指向不存在的节点：{edge.source!r}")
        if not isinstance(edge.target, str) or edge.target not in ids:
            raise ValueError(f"Edge.target 指向不存在的节点：{edge.target!r}")
        if edge.data is not None and not isinstance(edge.data, str):
            raise ValueError(f"Edge.data 必须是 str | None：{edge.data!r}")
        if not isinstance(edge.conditional, bool):
            raise ValueError(f"Edge.conditional 必须是 bool：{edge.conditional!r}")
    return nodes, edges


def _back_edges(
    nodes: tuple[Node, ...], edges: tuple[Edge, ...]
) -> set[int]:
    """按节点 / 边输入序做迭代 DFS，返回回边索引（自环另行处理）。"""
    adjacency: dict[str, list[tuple[str, int]]] = {node.id: [] for node in nodes}
    for index, edge in enumerate(edges):
        adjacency[edge.source].append((edge.target, index))
    color: dict[str, int] = {node.id: 0 for node in nodes}
    back: set[int] = set()
    for start in nodes:
        if color[start.id] != 0:
            continue
        color[start.id] = 1
        stack: list[tuple[str, int]] = [(start.id, 0)]
        while stack:
            current, cursor = stack[-1]
            neighbours = adjacency[current]
            if cursor >= len(neighbours):
                color[current] = 2
                stack.pop()
                continue
            target, edge_index = neighbours[cursor]
            stack[-1] = (current, cursor + 1)
            if edge_index in back:
                continue
            if color[target] == 1:
                back.add(edge_index)
            elif color[target] == 0:
                color[target] = 1
                stack.append((target, 0))
    return back


def _ranks(
    nodes: tuple[Node, ...],
    edges: tuple[Edge, ...],
    excluded: set[int],
) -> dict[str, int]:
    node_index = {node.id: index for index, node in enumerate(nodes)}
    adjacency: dict[str, list[tuple[str, int]]] = {node.id: [] for node in nodes}
    indegree = {node.id: 0 for node in nodes}
    for index, edge in enumerate(edges):
        if index in excluded:
            continue
        adjacency[edge.source].append((edge.target, index))
        indegree[edge.target] += 1
    rank = {node.id: 0 for node in nodes}
    ready: list[tuple[int, str]] = [
        (node_index[node.id], node.id) for node in nodes if indegree[node.id] == 0
    ]
    heapq.heapify(ready)
    processed: set[str] = set()
    while ready:
        _, current = heapq.heappop(ready)
        processed.add(current)
        for target, _ in adjacency[current]:
            rank[target] = max(rank[target], rank[current] + 1)
            indegree[target] -= 1
            if indegree[target] == 0:
                heapq.heappush(ready, (node_index[target], target))
    # 理论上排除回边后必为 DAG；为防御性处理，剩余节点按输入序保持 rank 0。
    for node in nodes:
        rank.setdefault(node.id, 0)
    return rank


def _node_lines(
    node: Node, atlas: FontAtlas, options: RenderOptions
) -> tuple[TextLine, ...]:
    label = node.name if node.name is not None else node.id
    lines: list[TextLine] = []
    for raw in label.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        for text in wrap_text(atlas, raw, options.font_size, _MAX_TEXT_WIDTH):
            lines.append(TextLine(text=text, width=text_width(atlas, text, options.font_size)))
    for key, value in _metadata_entries(node.metadata):
        for text in wrap_text(
            atlas, f"{key} = {value}", options.font_size, _MAX_TEXT_WIDTH
        ):
            lines.append(
                TextLine(
                    text=text,
                    width=text_width(atlas, text, options.font_size),
                    kind="metadata",
                )
            )
    if not lines:
        lines.append(TextLine(text="", width=0))
    return tuple(lines)


def _line_height(atlas: FontAtlas, font_size: int) -> int:
    return max(1, round(atlas.line_height * font_size / 16))


def _node_size(
    lines: tuple[TextLine, ...], atlas: FontAtlas, options: RenderOptions
) -> tuple[int, int]:
    line_height = _line_height(atlas, options.font_size)
    width = max(line.width for line in lines) + 2 * options.node_padding
    height = len(lines) * line_height + 2 * options.node_padding
    return max(64, width), max(40, height)


def _arrow_forward(target: LayoutNode) -> tuple[Point, Point, Point]:
    x = target.x + target.width // 2
    y = target.y
    return (Point(x, y), Point(x - 5, y - 8), Point(x + 5, y - 8))


def _arrow_left(x: int, y: int) -> tuple[Point, Point, Point]:
    return (Point(x, y), Point(x + 8, y - 5), Point(x + 8, y + 5))


def build_layout(graph: Graph, options: RenderOptions, atlas: FontAtlas) -> Layout:
    """把 `Graph` 转成确定性几何；SVG 与 PNG 共用本结果。"""
    nodes, edges = _validate(graph)
    if not nodes:
        return Layout(nodes=(), edges=(), width=32, height=32, margin=options.margin)

    self_loops = {index for index, edge in enumerate(edges) if edge.source == edge.target}
    back = _back_edges(nodes, edges)
    excluded = back | self_loops
    rank = _ranks(nodes, edges, excluded)

    line_height = _line_height(atlas, options.font_size)
    sized: list[LayoutNode] = []
    for index, node in enumerate(nodes):
        lines = _node_lines(node, atlas, options)
        width, height = _node_size(lines, atlas, options)
        sized.append(
            LayoutNode(
                id=node.id,
                name=node.name if node.name is not None else node.id,
                lines=lines,
                rank=rank[node.id],
                x=0,
                y=0,
                width=width,
                height=height,
                input_index=index,
            )
        )

    by_rank: dict[int, list[LayoutNode]] = {}
    for node in sized:
        by_rank.setdefault(node.rank, []).append(node)
    rank_orders: dict[int, tuple[LayoutNode, ...]] = {}
    rank_widths: dict[int, int] = {}
    for value, group in by_rank.items():
        ordered = tuple(sorted(group, key=lambda item: (item.input_index, item.id)))
        rank_orders[value] = ordered
        rank_widths[value] = sum(item.width for item in ordered) + options.node_spacing * (
            len(ordered) - 1
        )
    max_rank_width = max(rank_widths.values(), default=0)
    canvas_width = max(32, max_rank_width + 2 * options.margin)

    placed: list[LayoutNode] = []
    y = options.margin
    for value in sorted(rank_orders):
        ordered = rank_orders[value]
        rank_height = max(item.height for item in ordered)
        x = options.margin + (max_rank_width - rank_widths[value]) // 2
        for item in ordered:
            placed.append(
                LayoutNode(
                    id=item.id,
                    name=item.name,
                    lines=item.lines,
                    rank=item.rank,
                    x=x,
                    y=y,
                    width=item.width,
                    height=item.height,
                    input_index=item.input_index,
                )
            )
            x += item.width + options.node_spacing
        y += rank_height + options.rank_spacing

    laid_nodes = tuple(sorted(placed, key=lambda item: item.input_index))
    node_map = {node.id: node for node in laid_nodes}
    pair_counts: dict[tuple[str, str], int] = {}
    laid_edges: list[LayoutEdge] = []
    max_x = max((node.x + node.width for node in laid_nodes), default=0)
    max_y = max((node.y + node.height for node in laid_nodes), default=0)
    min_x = min((node.x for node in laid_nodes), default=0)
    min_y = min((node.y for node in laid_nodes), default=0)

    for index, edge in enumerate(edges):
        source = node_map[edge.source]
        target = node_map[edge.target]
        pair = (edge.source, edge.target)
        parallel_index = pair_counts.get(pair, 0)
        pair_counts[pair] = parallel_index + 1
        label = edge.data if edge.conditional and edge.data is not None else None
        points: tuple[Point, ...]
        arrow: tuple[Point, Point, Point]
        label_box: Box | None = None

        if edge.source == edge.target:
            sx = source.x + source.width
            y1 = source.y + source.height // 3
            y2 = source.y + 2 * source.height // 3
            x2 = sx + 24 + parallel_index * 8
            points = (Point(sx, y1), Point(x2, y1), Point(x2, y2), Point(sx, y2))
            arrow = _arrow_left(sx, y2)
            if label is not None:
                width = text_width(atlas, label, options.font_size) + 8
                label_box = Box(x2 + 4, (y1 + y2) // 2 - line_height // 2, width, line_height)
        elif target.rank <= source.rank:
            sx = source.x + source.width
            sy = source.y + source.height // 2
            tx = target.x + target.width
            ty = target.y + target.height // 2
            x2 = max(sx, tx) + 24 + parallel_index * 8
            points = (Point(sx, sy), Point(x2, sy), Point(x2, ty), Point(tx, ty))
            arrow = _arrow_left(tx, ty)
            if label is not None:
                width = text_width(atlas, label, options.font_size) + 8
                label_box = Box(x2 + 4, (sy + ty) // 2 - line_height // 2, width, line_height)
        else:
            sx = source.x + source.width // 2
            sy = source.y + source.height
            tx = target.x + target.width // 2
            ty = target.y
            middle = (sy + ty) // 2 + parallel_index * 8
            points = (Point(sx, sy), Point(sx, middle), Point(tx, middle), Point(tx, ty))
            arrow = _arrow_forward(target)
            if label is not None:
                width = text_width(atlas, label, options.font_size) + 8
                label_box = Box(
                    (sx + tx) // 2 - width // 2,
                    middle - line_height // 2,
                    width,
                    line_height,
                )

        laid_edges.append(
            LayoutEdge(
                source=edge.source,
                target=edge.target,
                conditional=edge.conditional,
                label=label,
                points=points,
                arrow=arrow,
                label_box=label_box,
                input_index=index,
            )
        )
        for point in points:
            max_x = max(max_x, point.x)
            max_y = max(max_y, point.y)
            min_x = min(min_x, point.x)
            min_y = min(min_y, point.y)
        for point in arrow:
            max_x = max(max_x, point.x)
            max_y = max(max_y, point.y)
            min_x = min(min_x, point.x)
            min_y = min(min_y, point.y)
        if label_box is not None:
            max_x = max(max_x, label_box.x + label_box.width)
            max_y = max(max_y, label_box.y + label_box.height)
            min_x = min(min_x, label_box.x)
            min_y = min(min_y, label_box.y)

    width = max(32, max_x + options.margin, canvas_width)
    height = max(32, max_y + options.margin)
    # 防御性：如果边 / 标签向左 / 上越过 margin，则整体平移。
    if min_x < 0 or min_y < 0:
        dx = -min_x + options.margin if min_x < 0 else 0
        dy = -min_y + options.margin if min_y < 0 else 0
        laid_nodes = tuple(
            LayoutNode(
                id=node.id,
                name=node.name,
                lines=node.lines,
                rank=node.rank,
                x=node.x + dx,
                y=node.y + dy,
                width=node.width,
                height=node.height,
                input_index=node.input_index,
            )
            for node in laid_nodes
        )
        laid_edges = tuple(
            LayoutEdge(
                source=edge.source,
                target=edge.target,
                conditional=edge.conditional,
                label=edge.label,
                points=tuple(Point(point.x + dx, point.y + dy) for point in edge.points),
                arrow=tuple(Point(point.x + dx, point.y + dy) for point in edge.arrow),  # type: ignore[arg-type]
                label_box=(
                    Box(
                        edge.label_box.x + dx,
                        edge.label_box.y + dy,
                        edge.label_box.width,
                        edge.label_box.height,
                    )
                    if edge.label_box is not None
                    else None
                ),
                input_index=edge.input_index,
            )
            for edge in laid_edges
        )
        width += dx
        height += dy

    return Layout(
        nodes=laid_nodes,
        edges=laid_edges,
        width=int(width),
        height=int(height),
        margin=options.margin,
    )
