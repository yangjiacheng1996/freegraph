# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · metadata 标量口径与文本换行。"""

from __future__ import annotations

from freegraph.contracts.graph import _metadata_entries
from freegraph.rendering._font import load_atlas, text_width, wrap_text


def test_metadata_scalar_rules() -> None:
    entries = _metadata_entries(
        {
            "defer": True,
            "n": 3,
            "f": 1.5,
            "s": "x",
            "items": [2, 1],
            "bag": {"a", "b"},
            "skip": {"nested": 1},
            "obj": object(),
        }
    )
    assert entries == [
        ("defer", "True"),
        ("n", "3"),
        ("f", "1.5"),
        ("s", "x"),
        ("items", "2, 1"),
        ("bag", "a, b"),
    ]


def test_wrap_does_not_lose_text() -> None:
    atlas = load_atlas()
    text = "中文节点 " * 20
    lines = wrap_text(atlas, text, 16, 96)
    assert len(lines) > 1
    assert "".join(lines) == text
    assert text_width(atlas, lines[0], 16) <= 96


def test_font_size_scales_measurement() -> None:
    atlas = load_atlas()
    assert text_width(atlas, "ABC", 32) > text_width(atlas, "ABC", 16)
