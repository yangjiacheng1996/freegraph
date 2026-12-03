# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · PNG 结构 / 非占位 / CJK / metadata。"""

from __future__ import annotations

import struct
import zlib

from freegraph.contracts.graph import Graph, Node
from freegraph.rendering import render_png

PNG = b"\x89PNG\r\n\x1a\n"


def _decode(data: bytes) -> tuple[int, int, bytes]:
    assert data.startswith(PNG)
    offset = 8
    width = height = 0
    idat = bytearray()
    while offset < len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        kind = data[offset + 4 : offset + 8]
        payload = data[offset + 8 : offset + 8 + length]
        crc = struct.unpack(">I", data[offset + 8 + length : offset + 12 + length])[0]
        assert zlib.crc32(kind + payload) & 0xFFFFFFFF == crc
        if kind == b"IHDR":
            width, height = struct.unpack(">II", payload[:8])
        elif kind == b"IDAT":
            idat.extend(payload)
        offset += 12 + length
    raw = zlib.decompress(bytes(idat))
    assert len(raw) == height * (1 + width * 3)
    for row in range(height):
        assert raw[row * (1 + width * 3)] == 0
    return width, height, raw


def test_png_structure_and_non_placeholder(chain_graph: Graph) -> None:
    data = render_png(chain_graph)
    width, height, _ = _decode(data)
    assert width > 64 and height > 0
    assert data != Graph(nodes=(Node(id="a"),)).draw_mermaid_png()


def test_empty_png_is_valid(empty_graph: Graph) -> None:
    width, height, _ = _decode(render_png(empty_graph))
    assert (width, height) == (32, 32)


def test_different_graphs_differ() -> None:
    one = render_png(Graph(nodes=(Node(id="a"),)))
    two = render_png(Graph(nodes=(Node(id="a"), Node(id="b")), edges=()))
    assert one != two


def test_cjk_and_fallback_differ() -> None:
    cjk = render_png(Graph(nodes=(Node(id="中文节点"),)))
    fallback = render_png(Graph(nodes=(Node(id="?"),)))
    assert cjk != fallback
    _, _, cjk_pixels = _decode(cjk)
    _, _, fallback_pixels = _decode(fallback)
    assert cjk_pixels != fallback_pixels


def test_metadata_changes_pixels() -> None:
    with_meta = render_png(
        Graph(nodes=(Node(id="a", metadata={"defer": True, "owner": "张三"}),))
    )
    without_meta = render_png(Graph(nodes=(Node(id="a"),)))
    assert with_meta != without_meta
