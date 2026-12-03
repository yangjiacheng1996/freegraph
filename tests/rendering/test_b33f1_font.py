# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · 字体集解析 / 覆盖 / 回退。"""

from __future__ import annotations

import pytest

from freegraph.rendering._font import load_atlas, parse_atlas, text_width, wrap_text


def test_real_atlas_header_and_metrics() -> None:
    atlas = load_atlas()
    assert atlas.cell_height == 22
    assert atlas.line_height == 26
    assert atlas.baseline == 18
    assert len(atlas.glyphs) > 1000
    assert atlas.fallback.codepoint == 0x3F


def test_cjk_and_korean_coverage() -> None:
    atlas = load_atlas()
    for char in ("中", "日", "한", "A", "?"):
        glyph = atlas.glyphs[ord(char)]
        assert glyph.width > 0
        assert glyph.height > 0
        assert glyph.advance > 0
        assert any(glyph.bitmap)


def test_fallback_for_missing_codepoint() -> None:
    atlas = load_atlas()
    # 一个 Droid Sans Fallback / Baekmuk 都不覆盖的 codepoint。
    assert ord("\U0010FFFD") not in atlas.glyphs


def test_text_width_and_wrap() -> None:
    atlas = load_atlas()
    assert text_width(atlas, "ABC", 16) > 0
    assert text_width(atlas, "中文", 16) > 0
    lines = wrap_text(atlas, "中文" * 30, 16, 64)
    assert len(lines) > 1
    assert "".join(lines) == "中文" * 30


def test_bad_atlas_rejected() -> None:
    raw = b"not-an-atlas"
    with pytest.raises(ValueError):
        parse_atlas(raw)
    atlas = load_atlas()
    raw = b"FGFA" + b"\x00" * 12
    with pytest.raises(ValueError):
        parse_atlas(raw)
    assert atlas.glyphs
