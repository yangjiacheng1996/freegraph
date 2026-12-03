# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · RGB 画布与 PNG 编码器。"""

from __future__ import annotations

import struct
import zlib

from freegraph.rendering._png import PngCanvas, encode_png


def _chunks(data: bytes) -> list[tuple[bytes, bytes]]:
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    offset = 8
    chunks: list[tuple[bytes, bytes]] = []
    while offset < len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        kind = data[offset + 4 : offset + 8]
        payload = data[offset + 8 : offset + 8 + length]
        crc = struct.unpack(">I", data[offset + 8 + length : offset + 12 + length])[0]
        assert zlib.crc32(kind + payload) & 0xFFFFFFFF == crc
        chunks.append((kind, payload))
        offset += 12 + length
    return chunks


def test_canvas_primitives() -> None:
    canvas = PngCanvas(4, 4, (255, 255, 255))
    canvas.set_pixel(1, 1, (1, 2, 3))
    canvas.fill_rect(0, 0, 2, 2, (4, 5, 6))
    canvas.stroke_rect(0, 0, 4, 4, (7, 8, 9))
    canvas.line(0, 0, 3, 3, (10, 11, 12))
    canvas.dashed_line(0, 3, 3, 0, (13, 14, 15))
    canvas.triangle((0, 0), (3, 0), (0, 3), (16, 17, 18))
    assert len(canvas.rows) == 4 * 4 * 3


def test_encode_png_structure() -> None:
    rows = b"".join(b"\x00" + b"\xff\x00\x00" * 2 for _ in range(2))
    data = encode_png(2, 2, rows)
    chunks = _chunks(data)
    assert [kind for kind, _ in chunks] == [b"IHDR", b"IDAT", b"IEND"]
    assert struct.unpack(">II", chunks[0][1][:8]) == (2, 2)
    assert zlib.decompress(chunks[1][1]) == rows
    assert chunks[2][1] == b""


def test_encode_png_rejects_bad_rows() -> None:
    try:
        encode_png(2, 2, b"short")
    except ValueError:
        pass
    else:  # pragma: no cover
        raise AssertionError("bad rows accepted")
