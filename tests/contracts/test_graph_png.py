# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B23F1 · ``Graph.draw_mermaid_png()`` 的 PNG 契约（C15）。

2026-12-17 增量（真实渲染 · 串行步 26）：占位判据红点 ①–⑥ 按 spec §8 翻转
（内容相关 / 尺寸随布局 / 不再消费 mermaid 文本）；结构 / CRC / IEND / 零参
等恒绿判据**逐字保留**（拆分而不删）。
"""

from __future__ import annotations

import struct
import zlib

import pytest

from freegraph.contracts import Edge, Graph, Node

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _ihdr(data: bytes) -> tuple[int, int, int, int, int, int, int]:
    """首块 IHDR 的 (width, height, bit_depth, color_type, comp, filter, interlace)。"""
    chunks = _parse_chunks(data)
    assert chunks[0][0] == b"IHDR" and chunks[0][2] == 13
    return struct.unpack(">IIBBBBB", chunks[0][1])


def _parse_chunks(data: bytes) -> list[tuple[bytes, bytes, int]]:
    """按 PNG 规范逐块解析并校验长度 / CRC；返回 ``(type, data, length)``。"""
    assert isinstance(data, bytes)
    assert data.startswith(PNG_SIGNATURE)
    pos = 8
    chunks: list[tuple[bytes, bytes, int]] = []
    while pos < len(data):
        assert pos + 12 <= len(data)
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        chunk_type = data[pos + 4 : pos + 8]
        body = data[pos + 8 : pos + 8 + length]
        crc = struct.unpack(">I", data[pos + 8 + length : pos + 12 + length])[0]
        assert len(body) == length
        assert (zlib.crc32(chunk_type + body) & 0xFFFFFFFF) == crc
        chunks.append((chunk_type, body, length))
        pos += 12 + length
    assert pos == len(data)
    return chunks


def _decompress_idat(data: bytes) -> bytes:
    chunks = _parse_chunks(data)
    idat = b"".join(body for chunk_type, body, _ in chunks if chunk_type == b"IDAT")
    assert idat
    return zlib.decompress(idat)


def _decode_colors(data: bytes) -> set[tuple[int, int, int]]:
    width, height = _ihdr(data)[:2]
    raw = _decompress_idat(data)
    assert len(raw) == height * (1 + width * 3)
    colors: set[tuple[int, int, int]] = set()
    for y in range(height):
        row = raw[y * (1 + width * 3) : (y + 1) * (1 + width * 3)]
        assert row[0] == 0
        for x in range(width):
            colors.add(tuple(row[1 + x * 3 : 4 + x * 3]))
    return colors


def _conditional_graph() -> Graph:
    return Graph(
        nodes=(Node(id="a"), Node(id="b"), Node(id="c")),
        edges=(
            Edge(source="a", target="b", conditional=True, data="route"),
            Edge(source="a", target="c", conditional=True, data=None),
        ),
    )


def test_returns_bytes_for_graph() -> None:
    data = _conditional_graph().draw_mermaid_png()
    assert type(data) is bytes
    assert data


def test_empty_graph_returns_bytes() -> None:
    data = Graph().draw_mermaid_png()
    assert type(data) is bytes
    assert data


def test_degenerate_graph_returns_bytes() -> None:
    graph = Graph(
        nodes=(Node(id="__start__"), Node(id="__end__")),
        edges=(Edge(source="__start__", target="__end__"),),
    )
    assert graph.draw_mermaid_png()


def test_return_type_is_exactly_bytes() -> None:
    assert type(Graph().draw_mermaid_png()) is bytes


def test_length_is_positive() -> None:
    assert len(Graph().draw_mermaid_png()) > 0


def test_extra_arguments_raise_typeerror() -> None:
    with pytest.raises(TypeError):
        Graph().draw_mermaid_png("unexpected")  # type: ignore[call-arg]


def test_signature_and_first_chunk_is_ihdr() -> None:
    chunks = _parse_chunks(Graph().draw_mermaid_png())
    assert chunks[0][0] == b"IHDR"
    assert chunks[0][2] == 13


def test_ihdr_is_rgb8_and_size_follows_layout() -> None:
    """红点①翻转（2026-12-17 · spec §8）：占位「固定 64×64」判据退役 ⇒
    RGB8 不变 · 尺寸 = 布局输出（空图 32×32 另立判据见下 · FR-027）。"""
    for graph in (Graph(), _conditional_graph()):
        width, height, bit_depth, color_type, compression, filter_method, interlace = (
            _ihdr(graph.draw_mermaid_png())
        )
        assert width >= 1 and height >= 1
        assert (bit_depth, color_type) == (8, 2)
        assert (compression, filter_method, interlace) == (0, 0, 0)
    # 空图 32×32（FR-027 · 内核判据 E-09）
    assert _ihdr(Graph().draw_mermaid_png())[:2] == (32, 32)


def test_all_chunk_crcs_are_valid() -> None:
    data = Graph().draw_mermaid_png()
    for chunk_type, body, length in _parse_chunks(data):
        assert chunk_type
        assert len(chunk_type) == 4
        assert length == len(body)


def test_idat_scanlines_match_ihdr_dimensions() -> None:
    """红点②翻转：12,352 常量（64×64 占位专属）退役 ⇒ 扫描行长按 IHDR 宽高计算。"""
    data = _conditional_graph().draw_mermaid_png()
    width, height = _ihdr(data)[:2]
    raw = _decompress_idat(data)
    assert len(raw) == height * (1 + width * 3)
    for y in range(height):
        assert raw[y * (1 + width * 3)] == 0


def test_iend_is_last_and_no_trailing_bytes() -> None:
    chunks = _parse_chunks(Graph().draw_mermaid_png())
    assert chunks[-1][0] == b"IEND"
    assert chunks[-1][2] == 0


def test_chunk_sequence_is_exactly_ihdr_idat_iend() -> None:
    assert [chunk_type for chunk_type, _, _ in _parse_chunks(Graph().draw_mermaid_png())] == [
        b"IHDR",
        b"IDAT",
        b"IEND",
    ]


def test_real_graph_png_has_multiple_colors() -> None:
    """红点③翻转：占位三色断言（BACKGROUND/BOX_FILL/INK）退役 ⇒ 真实图多色
    （节点填充 / 描边 / 文本 / 边）。"""
    colors = _decode_colors(_conditional_graph().draw_mermaid_png())
    assert len(colors) >= 3


def test_non_empty_graph_is_not_monochrome() -> None:
    """红点④翻转：非空图非单色；**空图单色白**（内核判据 E-09 · FR-027）。"""
    assert len(_decode_colors(_conditional_graph().draw_mermaid_png())) > 1
    assert _decode_colors(Graph().draw_mermaid_png()) == {(255, 255, 255)}


def test_two_calls_are_byte_identical() -> None:
    graph = Graph()
    assert graph.draw_mermaid_png() == graph.draw_mermaid_png()


def test_different_graphs_are_byte_distinct() -> None:
    """红点⑤翻转（FR-025 · D-11 · 2026-12-17）：内容相关——
    不同 ``Graph`` ⇒ **不同**字节（原「相同占位字节」判据退役）。"""
    assert Graph().draw_mermaid_png() != _conditional_graph().draw_mermaid_png()


def test_special_character_node_names_return_png() -> None:
    graph = Graph(
        nodes=(
            Node(id='a"b'),
            Node(id="x\ny"),
            Node(id="中文"),
            Node(id="🙂"),
        )
    )
    assert graph.draw_mermaid_png()


def test_graph_with_conditional_and_declared_edges_returns_png() -> None:
    assert _conditional_graph().draw_mermaid_png()


def test_graph_with_join_edge_returns_png() -> None:
    graph = Graph(
        nodes=(Node(id="a"), Node(id="b"), Node(id="c")),
        edges=(Edge(source="a", target="c"), Edge(source="b", target="c")),
    )
    assert graph.draw_mermaid_png()


def test_png_does_not_call_draw_mermaid(monkeypatch: pytest.MonkeyPatch) -> None:
    """红点⑥翻转（FR-022 · 图源同构 · 2026-12-17）：内核直读 ``Graph`` 结构 ⇒
    ``draw_mermaid()`` 调用次数 == **0**（原「恰 1 次且文本被忽略」判据退役）。"""
    graph = Graph(nodes=(Node(id="a"),))
    graph.draw_mermaid_png()
    calls = {"n": 0}

    def fake_draw_mermaid(self: Graph) -> str:
        calls["n"] += 1
        return 'graph TD;\n\tzzz["unused"];'

    monkeypatch.setattr(Graph, "draw_mermaid", fake_draw_mermaid)
    graph.draw_mermaid_png()
    assert calls["n"] == 0


def test_draw_mermaid_output_is_unchanged_by_png() -> None:
    graph = _conditional_graph()
    before = graph.draw_mermaid()
    graph.draw_mermaid_png()
    assert graph.draw_mermaid() == before


def test_ipython_image_accepts_when_available() -> None:
    pytest.importorskip("IPython")
    from IPython.display import Image

    image = Image(Graph().draw_mermaid_png())
    assert image is not None
