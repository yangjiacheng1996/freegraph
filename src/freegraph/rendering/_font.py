# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 PNG 字体集：16px 字体、1-bit 位图 atlas 的解析与文本度量。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from importlib.resources import files
import struct
import unicodedata

__all__ = [
    "FontAtlas",
    "Glyph",
    "load_atlas",
    "parse_atlas",
    "glyph_for",
    "text_width",
    "wrap_text",
]

_MAGIC = b"FGFA"
_FORMAT_VERSION = 1
_HEADER = struct.Struct("<4sHBBBBHI")
_ENTRY = struct.Struct("<IBBBBII")
_BASE_FONT_SIZE = 16


@dataclass(frozen=True, slots=True)
class Glyph:
    """一个 1-bit 字形单元。"""

    codepoint: int
    width: int
    height: int
    advance: int
    bitmap: bytes


@dataclass(frozen=True, slots=True)
class FontAtlas:
    """只读字体集；`glyphs` 的键是 Unicode codepoint。"""

    cell_height: int
    baseline: int
    line_height: int
    glyphs: Mapping[int, Glyph]
    fallback: Glyph


def parse_atlas(raw: bytes) -> FontAtlas:
    """解析 `contracts/font-atlas-contract.md` 的二进制格式。"""
    if len(raw) < _HEADER.size:
        raise ValueError("font atlas 太短")
    magic, version, cell_height, baseline, line_height, _r0, _r1, count = _HEADER.unpack_from(
        raw, 0
    )
    if magic != _MAGIC:
        raise ValueError(f"font atlas magic 非法：{magic!r}")
    if version != _FORMAT_VERSION:
        raise ValueError(f"font atlas version 不支持：{version}")
    entries_start = _HEADER.size
    entries_end = entries_start + count * _ENTRY.size
    if len(raw) < entries_end:
        raise ValueError("font atlas 条目区截断")
    bitmap_start = entries_end
    glyphs: dict[int, Glyph] = {}
    last_codepoint = -1
    for index in range(count):
        codepoint, width, height, advance, _reserved, offset, _reserved2 = _ENTRY.unpack_from(
            raw, entries_start + index * _ENTRY.size
        )
        if codepoint <= last_codepoint:
            raise ValueError("font atlas codepoint 未按升序排列")
        last_codepoint = codepoint
        if width <= 0 or height <= 0 or width > 64 or height > 64:
            raise ValueError(f"font atlas 字形尺寸非法：{codepoint:#x} {width}x{height}")
        row_bytes = (width + 7) // 8
        size = row_bytes * height
        start = bitmap_start + offset
        end = start + size
        if offset < 0 or start < bitmap_start or end > len(raw):
            raise ValueError(f"font atlas 字形偏移越界：{codepoint:#x}")
        glyphs[codepoint] = Glyph(
            codepoint=codepoint,
            width=width,
            height=height,
            advance=advance,
            bitmap=raw[start:end],
        )
    if count and not glyphs:
        raise ValueError("font atlas 条目为空")
    fallback = glyphs.get(0x3F) or glyphs.get(0x25A1)
    if fallback is None and glyphs:
        fallback = glyphs[min(glyphs)]
    if fallback is None:
        raise ValueError("font atlas 没有可用 fallback")
    return FontAtlas(
        cell_height=cell_height,
        baseline=baseline,
        line_height=line_height,
        glyphs=glyphs,
        fallback=fallback,
    )


def load_atlas() -> FontAtlas:
    """读取包内 `_assets/font_atlas.bin`；只读包资产，不读系统字体。"""
    raw = files("freegraph.rendering._assets").joinpath("font_atlas.bin").read_bytes()
    return parse_atlas(raw)


def glyph_for(atlas: FontAtlas, codepoint: int) -> Glyph:
    """取字形；未覆盖 codepoint 使用 fallback。"""
    return atlas.glyphs.get(codepoint, atlas.fallback)


def _scale(font_size: int) -> float:
    return font_size / _BASE_FONT_SIZE


def _scaled_advance(glyph: Glyph, font_size: int) -> int:
    return max(1, round(glyph.advance * _scale(font_size)))


def text_width(atlas: FontAtlas, text: str, font_size: int) -> int:
    """按 atlas advance 计算一行文本的像素宽度。"""
    return sum(_scaled_advance(glyph_for(atlas, ord(char)), font_size) for char in text)


def wrap_text(
    atlas: FontAtlas,
    text: str,
    font_size: int,
    max_width: int,
) -> list[str]:
    """按像素宽度贪心换行；保留显式换行，不裁剪、不省略。"""
    lines: list[str] = []
    for paragraph in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if paragraph == "":
            lines.append("")
            continue
        current = ""
        current_width = 0
        for char in paragraph:
            char_width = _scaled_advance(glyph_for(atlas, ord(char)), font_size)
            if current and current_width + char_width > max_width:
                lines.append(current)
                current = ""
                current_width = 0
            current += char
            current_width += char_width
        lines.append(current)
    return lines or [""]


def _display_width(text: str) -> int:
    """仅用于 fallback / 调试的可读宽度（非渲染度量）。"""
    return sum(2 if unicodedata.east_asian_width(char) in {"W", "F"} else 1 for char in text)
