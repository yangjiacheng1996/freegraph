# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 开发期字体集生成器（**运行期不依赖 PIL / fontconfig**）。

输入：`harness/assets/fonts/DroidSansFallbackFull.ttf`（Apache-2.0）。
输出：`src/freegraph/rendering/_assets/font_atlas.bin`。

本脚本只用于开发期一次性生成；运行时只读生成物。使用系统 `fc-query` 枚举
字体覆盖的 codepoint，使用 Pillow 将 16px 字形栅格化为 18×22 的 1-bit 单元。
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:  # pragma: no cover - 开发期工具
    raise SystemExit("需要开发期 Pillow 才能生成 font_atlas.bin") from exc


MAGIC = b"FGFA"
VERSION = 1
CELL_WIDTH = 18
CELL_HEIGHT = 22
BASELINE = 18
LINE_HEIGHT = 26
FONT_SIZE = 16
HEADER = struct.Struct("<4sHBBBBHI")
ENTRY = struct.Struct("<IBBBBII")


def _charset(path: Path) -> list[int]:
    raw = subprocess.check_output(
        ["fc-query", "--format=%{charset}", str(path)], text=True
    ).strip()
    codepoints: set[int] = set()
    for part in raw.split():
        if "-" in part:
            start, end = part.split("-", 1)
            codepoints.update(range(int(start, 16), int(end, 16) + 1))
        else:
            codepoints.add(int(part, 16))
    return sorted(codepoints)


def _glyph(font: ImageFont.FreeTypeFont, codepoint: int) -> tuple[int, bytes]:
    char = chr(codepoint)
    advance = max(1, round(font.getlength(char)))
    image = Image.new("L", (CELL_WIDTH, CELL_HEIGHT), 0)
    draw = ImageDraw.Draw(image)
    draw.text((0, 0), char, font=font, fill=255)
    mask = image.point(lambda value: 255 if value >= 128 else 0, mode="1")
    return advance, mask.tobytes()


def build(primary: Path, fallback: Path, korean: Path, output: Path) -> tuple[int, str]:
    primary_codepoints = set(_charset(primary))
    fallback_codepoints = set(_charset(fallback))
    korean_codepoints = set(_charset(korean))
    codepoints = sorted(primary_codepoints | fallback_codepoints | korean_codepoints)
    primary_font = ImageFont.truetype(str(primary), FONT_SIZE)
    fallback_font = ImageFont.truetype(str(fallback), FONT_SIZE)
    korean_font = ImageFont.truetype(str(korean), FONT_SIZE)
    entries: list[tuple[int, int, bytes]] = []
    for codepoint in codepoints:
        if codepoint in primary_codepoints:
            font = primary_font
        elif codepoint in fallback_codepoints:
            font = fallback_font
        else:
            font = korean_font
        advance, bitmap = _glyph(font, codepoint)
        entries.append((codepoint, advance, bitmap))
    bitmap_start = HEADER.size + len(entries) * ENTRY.size
    offset = 0
    chunks = [HEADER.pack(
        MAGIC,
        VERSION,
        CELL_HEIGHT,
        BASELINE,
        LINE_HEIGHT,
        0,
        0,
        len(entries),
    )]
    payload = bytearray()
    for codepoint, advance, bitmap in entries:
        chunks.append(
            ENTRY.pack(
                codepoint,
                CELL_WIDTH,
                CELL_HEIGHT,
                advance,
                0,
                offset,
                0,
            )
        )
        payload.extend(bitmap)
        offset += len(bitmap)
    raw = b"".join(chunks) + bytes(payload)
    assert bitmap_start == HEADER.size + len(entries) * ENTRY.size
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    return len(entries), digest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="B33F1 font atlas builder")
    parser.add_argument(
        "--primary",
        type=Path,
        default=Path("harness/assets/fonts/DroidSans.ttf"),
    )
    parser.add_argument(
        "--fallback",
        type=Path,
        default=Path("harness/assets/fonts/DroidSansFallbackFull.ttf"),
    )
    parser.add_argument(
        "--korean",
        type=Path,
        default=Path("harness/assets/fonts/Baekmuk-dotum.ttf"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("src/freegraph/rendering/_assets/font_atlas.bin"),
    )
    args = parser.parse_args(argv)
    count, digest = build(args.primary, args.fallback, args.korean, args.output)
    print(f"font_atlas: {args.output} · codepoints={count} · sha256={digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
