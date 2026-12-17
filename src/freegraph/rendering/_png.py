# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 PNG 光栅化与编码：RGB8、标准库 zlib/struct、确定性。

2026-12-17 增量（B23F1 · T-2 · D-16）：簇盒填充先行（背景 → 簇盒 → 边 → 节点 ·
与 SVG 同一 `Layout` · painter 序一致）。
"""

from __future__ import annotations

import struct
import zlib

from ._font import FontAtlas, Glyph, glyph_for
from ._layout import (
    _CLUSTER_FILL,
    _CLUSTER_STROKE,
    _CLUSTER_TEXT,
    Box,
    ClusterBox,
    Layout,
    LayoutEdge,
    LayoutNode,
)
from ._options import RenderOptions

__all__ = ["PngCanvas", "encode_png", "render_png"]

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _rgb(color: str) -> tuple[int, int, int]:
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


class PngCanvas:
    """极简 RGB8 画布。"""

    def __init__(self, width: int, height: int, background: tuple[int, int, int]) -> None:
        self.width = width
        self.height = height
        self.rows = bytearray(bytes(background) * (width * height))

    def set_pixel(self, x: int, y: int, color: tuple[int, int, int]) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            offset = (y * self.width + x) * 3
            self.rows[offset : offset + 3] = bytes(color)

    def fill_rect(self, x: int, y: int, width: int, height: int, color: tuple[int, int, int]) -> None:
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + width)
        y1 = min(self.height, y + height)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for py in range(y0, y1):
            offset = (py * self.width + x0) * 3
            self.rows[offset : offset + len(row)] = row

    def stroke_rect(self, x: int, y: int, width: int, height: int, color: tuple[int, int, int]) -> None:
        if width <= 0 or height <= 0:
            return
        self.fill_rect(x, y, width, 1, color)
        self.fill_rect(x, y + height - 1, width, 1, color)
        self.fill_rect(x, y, 1, height, color)
        self.fill_rect(x + width - 1, y, 1, height, color)

    def line(self, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set_pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            err2 = 2 * err
            if err2 >= dy:
                err += dy
                x0 += sx
            if err2 <= dx:
                err += dx
                y0 += sy

    def dashed_line(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        color: tuple[int, int, int],
        dash: int = 6,
        gap: int = 4,
    ) -> None:
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        step = 0
        period = dash + gap
        while True:
            if step % period < dash:
                self.set_pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            err2 = 2 * err
            if err2 >= dy:
                err += dy
                x0 += sx
            if err2 <= dx:
                err += dx
                y0 += sy
            step += 1

    def triangle(
        self,
        p0: tuple[int, int],
        p1: tuple[int, int],
        p2: tuple[int, int],
        color: tuple[int, int, int],
    ) -> None:
        min_x = max(0, min(p0[0], p1[0], p2[0]))
        max_x = min(self.width - 1, max(p0[0], p1[0], p2[0]))
        min_y = max(0, min(p0[1], p1[1], p2[1]))
        max_y = min(self.height - 1, max(p0[1], p1[1], p2[1]))

        def sign(ax: int, ay: int, bx: int, by: int, cx: int, cy: int) -> int:
            return (ax - cx) * (by - cy) - (bx - cx) * (ay - cy)

        area = sign(*p0, *p1, *p2)
        if area == 0:
            return
        for y in range(min_y, max_y + 1):
            for x in range(min_x, max_x + 1):
                s0 = sign(x, y, *p1, *p2)
                s1 = sign(*p0, x, y, *p2)
                s2 = sign(*p0, *p1, x, y)
                if (s0 >= 0 and s1 >= 0 and s2 >= 0) or (s0 <= 0 and s1 <= 0 and s2 <= 0):
                    self.set_pixel(x, y, color)

    def blit_glyph(self, glyph: Glyph, x: int, y: int, scale: float, color: tuple[int, int, int]) -> None:
        target_width = max(1, round(glyph.width * scale))
        target_height = max(1, round(glyph.height * scale))
        row_bytes = (glyph.width + 7) // 8
        for ty in range(target_height):
            source_y = min(glyph.height - 1, int(ty / scale))
            for tx in range(target_width):
                source_x = min(glyph.width - 1, int(tx / scale))
                byte = glyph.bitmap[source_y * row_bytes + source_x // 8]
                if byte & (1 << (7 - (source_x % 8))):
                    self.set_pixel(x + tx, y + ty, color)

    def draw_text(
        self,
        text: str,
        x: int,
        y: int,
        atlas: FontAtlas,
        font_size: int,
        color: tuple[int, int, int],
    ) -> int:
        scale = font_size / 16.0
        cursor = x
        for char in text:
            glyph = glyph_for(atlas, ord(char))
            self.blit_glyph(glyph, cursor, y, scale, color)
            cursor += max(1, round(glyph.advance * scale))
        return cursor - x


def _chunk(kind: bytes, data: bytes) -> bytes:
    body = kind + data
    return (
        struct.pack(">I", len(data))
        + body
        + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    )


def encode_png(width: int, height: int, rows: bytes) -> bytes:
    """把 filter-0 的 RGB 扫描行编码为 PNG。"""
    if width <= 0 or height <= 0:
        raise ValueError("PNG 宽高必须为正")
    expected = height * (1 + width * 3)
    if len(rows) != expected:
        raise ValueError(f"扫描行长度不匹配：{len(rows)} != {expected}")
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        _PNG_SIGNATURE
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(rows, 9))
        + _chunk(b"IEND", b"")
    )


def _line_height(atlas: FontAtlas, font_size: int) -> int:
    return max(1, round(atlas.line_height * font_size / 16))


def _draw_edge(
    canvas: PngCanvas, edge: LayoutEdge, options: RenderOptions, atlas: FontAtlas
) -> None:
    color = _rgb(options.conditional_edge_color if edge.conditional else options.edge_color)
    points = edge.points
    for start, end in zip(points, points[1:]):
        if edge.conditional:
            canvas.dashed_line(start.x, start.y, end.x, end.y, color)
        else:
            canvas.line(start.x, start.y, end.x, end.y, color)
    canvas.triangle(
        (edge.arrow[0].x, edge.arrow[0].y),
        (edge.arrow[1].x, edge.arrow[1].y),
        (edge.arrow[2].x, edge.arrow[2].y),
        color,
    )
    if edge.label is not None and edge.label_box is not None:
        box = edge.label_box
        canvas.fill_rect(box.x, box.y, box.width, box.height, _rgb(options.background_color))
        canvas.stroke_rect(box.x, box.y, box.width, box.height, color)
        canvas.draw_text(
            edge.label,
            box.x + 4,
            box.y + 2,
            atlas,
            options.font_size,
            color,
        )


def _draw_node(
    canvas: PngCanvas, node: LayoutNode, options: RenderOptions, atlas: FontAtlas
) -> None:
    fill = _rgb(options.node_fill)
    stroke = _rgb(options.node_stroke)
    text = _rgb(options.text_color)
    canvas.fill_rect(node.x, node.y, node.width, node.height, fill)
    canvas.stroke_rect(node.x, node.y, node.width, node.height, stroke)
    line_height = _line_height(atlas, options.font_size)
    for index, line in enumerate(node.lines):
        width = line.width
        x = node.x + max(0, (node.width - width) // 2)
        y = node.y + options.node_padding + index * line_height
        canvas.draw_text(line.text, x, y, atlas, options.font_size, text)


def _draw_cluster(
    canvas: PngCanvas, cluster: ClusterBox, options: RenderOptions, atlas: FontAtlas
) -> None:
    """B23F1 簇盒（D-16）：矩形填充 + 描边（直角 · 位图无圆角原语）+ 标签。"""
    box = cluster.box
    canvas.fill_rect(box.x, box.y, box.width, box.height, _rgb(_CLUSTER_FILL))
    canvas.stroke_rect(box.x, box.y, box.width, box.height, _rgb(_CLUSTER_STROKE))
    canvas.draw_text(
        cluster.label,
        box.x + 4,
        box.y + 2,
        atlas,
        options.font_size,
        _rgb(_CLUSTER_TEXT),
    )


def render_png(layout: Layout, options: RenderOptions, atlas: FontAtlas) -> bytes:
    """把同一份 `Layout` 光栅化为 RGB8 PNG。"""
    canvas = PngCanvas(layout.width, layout.height, _rgb(options.background_color))
    for cluster in layout.clusters:  # B23F1：簇盒在边与节点之下（painter 序）
        _draw_cluster(canvas, cluster, options, atlas)
    for edge in layout.edges:
        _draw_edge(canvas, edge, options, atlas)
    for node in layout.nodes:
        _draw_node(canvas, node, options, atlas)
    raw = bytearray()
    for y in range(canvas.height):
        raw.append(0)
        start = y * canvas.width * 3
        raw.extend(canvas.rows[start : start + canvas.width * 3])
    return encode_png(canvas.width, canvas.height, bytes(raw))
