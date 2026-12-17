# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 确定性布局：校验 → 回边 → 分层 → 节点盒 → 边路径 → 画布。

2026-12-17 增量（B23F1 · T-2 · 裁定 12）：**簇盒布局**——按节点 id 的 `:` 前缀链
（复用 L1 `_cluster_ancestors` · 与 `draw_mermaid` 结构簇框同构）派生簇 → 簇盒 =
成员盒并集 + padding + 顶部标签行 → 画布并集扩展。无 `:` 前缀图 ⇒ `clusters = ()`
⇒ 输出与本增量前**逐字节相同**（回归锚）。判据 = renderer-contract §12。
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import heapq

from freegraph.contracts.graph import (
    Edge,
    Graph,
    Node,
    _cluster_ancestors,
    _metadata_entries,
)

from ._font import FontAtlas, text_width, wrap_text
from ._options import RenderOptions

__all__ = [
    "Box",
    "ClusterBox",
    "Layout",
    "LayoutEdge",
    "LayoutNode",
    "Point",
    "TextLine",
    "build_layout",
]

_MAX_TEXT_WIDTH = 480

#: B23F1 簇盒样式 = **模块级私有常量**（D-15⑤ · MUST NOT 新增 `RenderOptions`
#: 字段——公开快照零改动 · SC-020）。色板与 mermaid classDef 同族（#f2f0ff 系）。
_CLUSTER_FILL = "#F2F0FF"
_CLUSTER_STROKE = "#8B7FD4"
_CLUSTER_TEXT = "#4C4390"
_CLUSTER_PADDING = 24
_CLUSTER_LABEL_GAP = 6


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
class ClusterBox:
    """B23F1 簇盒（内部符号 · 非公开面）。字段 = data-model §8.1 逐字。"""

    prefix: str
    label: str
    box: Box
    members: tuple[str, ...]
    parent: str | None


@dataclass(frozen=True, slots=True)
class Layout:
    nodes: tuple[LayoutNode, ...]
    edges: tuple[LayoutEdge, ...]
    width: int
    height: int
    margin: int
    clusters: tuple[ClusterBox, ...] = ()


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
    # ── B23F1（D-14 · FR-026）：簇末段重名预扫描——与 `draw_mermaid`
    #    （contracts/graph.py:407-416）同款失败信号（图源同构）。──
    seen_tails: dict[str, str] = {}
    for node in nodes:
        for prefix in _cluster_ancestors(node.id):
            tail = prefix.rsplit(":", 1)[-1]
            if tail in seen_tails and seen_tails[tail] != prefix:
                raise ValueError(
                    f"Duplicate subgraph cluster name '{tail}': cluster tail segment "
                    f"collision (FR-031 · upstream graph_mermaid.py:214-220 "
                    f"same-type failure signal)"
                )
            seen_tails[tail] = prefix
    return nodes, edges


def _cluster_order(nodes: tuple[Node, ...]) -> list[str]:
    """全部簇前缀 · `nodes` 首现顺序（确定性 · 与 `draw_mermaid` D-21 同款）。"""
    order: list[str] = []
    seen: set[str] = set()
    for node in nodes:
        for prefix in _cluster_ancestors(node.id):
            if prefix not in seen:
                seen.add(prefix)
                order.append(prefix)
    return order


def _cluster_groups(
    nodes: tuple[Node, ...], laid: dict[str, LayoutNode], line_height: int
) -> tuple[ClusterBox, ...]:
    """由已定位节点计算簇盒（首现序 · 外→内 · D-15②③）。纯函数 · 无簇 ⇒ `()`。

    包含性论证（免钳制）：父簇成员集 ⊇ 子簇成员集（前缀链）⇒ 父的扩展盒
    （同 padding + 同标签行高）天然包含子的扩展盒；成员盒 ⊆ 本簇盒（只扩不缩）。
    """
    order = _cluster_order(nodes)
    if not order:
        return ()
    members: dict[str, list[str]] = {prefix: [] for prefix in order}
    for node in nodes:
        for prefix in _cluster_ancestors(node.id):
            members[prefix].append(node.id)
    label_row = line_height + _CLUSTER_LABEL_GAP
    result: list[ClusterBox] = []
    for prefix in order:
        boxes = [laid[node_id] for node_id in members[prefix]]
        min_x = min(node.x for node in boxes)
        min_y = min(node.y for node in boxes)
        max_x = max(node.x + node.width for node in boxes)
        max_y = max(node.y + node.height for node in boxes)
        result.append(
            ClusterBox(
                prefix=prefix,
                label=prefix.rsplit(":", 1)[-1],
                box=Box(
                    min_x - _CLUSTER_PADDING,
                    min_y - _CLUSTER_PADDING - label_row,
                    (max_x - min_x) + 2 * _CLUSTER_PADDING,
                    (max_y - min_y) + 2 * _CLUSTER_PADDING + label_row,
                ),
                members=tuple(members[prefix]),
                parent=prefix.rsplit(":", 1)[0] if ":" in prefix else None,
            )
        )
    return tuple(result)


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
    # ── B23F1（D-15①）：层内排序键 = (最深簇首现序 or -1, input_index, id)
    #    ⇒ 同簇成员同层相邻；无簇图全体 -1 ⇒ 退化为原序（回归锚）。──
    cluster_first_seen = {
        prefix: index for index, prefix in enumerate(_cluster_order(nodes))
    }
    deepest_cluster: dict[str, int] = {}
    for node in nodes:
        ancestors = _cluster_ancestors(node.id)
        deepest_cluster[node.id] = (
            cluster_first_seen[ancestors[-1]] if ancestors else -1
        )
    rank_orders: dict[int, tuple[LayoutNode, ...]] = {}
    rank_widths: dict[int, int] = {}
    for value, group in by_rank.items():
        ordered = tuple(
            sorted(
                group,
                key=lambda item: (
                    deepest_cluster[item.id],
                    item.input_index,
                    item.id,
                ),
            )
        )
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
    # ── B23F1（D-15②③）：簇盒 = 成员盒并集 + padding + 顶部标签行（外→内）。──
    clusters = _cluster_groups(nodes, node_map, line_height)
    pair_counts: dict[tuple[str, str], int] = {}
    laid_edges: list[LayoutEdge] = []
    max_x = max((node.x + node.width for node in laid_nodes), default=0)
    max_y = max((node.y + node.height for node in laid_nodes), default=0)
    min_x = min((node.x for node in laid_nodes), default=0)
    min_y = min((node.y for node in laid_nodes), default=0)
    for cluster in clusters:  # 画布并集含簇盒（D-15④ · §12.2）
        max_x = max(max_x, cluster.box.x + cluster.box.width)
        max_y = max(max_y, cluster.box.y + cluster.box.height)
        min_x = min(min_x, cluster.box.x)
        min_y = min(min_y, cluster.box.y)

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
        clusters = tuple(
            ClusterBox(
                prefix=cluster.prefix,
                label=cluster.label,
                box=Box(
                    cluster.box.x + dx,
                    cluster.box.y + dy,
                    cluster.box.width,
                    cluster.box.height,
                ),
                members=cluster.members,
                parent=cluster.parent,
            )
            for cluster in clusters
        )
        width += dx
        height += dy

    return Layout(
        nodes=laid_nodes,
        edges=laid_edges,
        width=int(width),
        height=int(height),
        margin=options.margin,
        clusters=clusters,
    )
