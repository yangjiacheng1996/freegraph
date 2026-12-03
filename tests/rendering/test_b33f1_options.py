# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · RenderOptions 校验。"""

from __future__ import annotations

import pytest

from freegraph.contracts.graph import Graph, Node
from freegraph.rendering import RenderOptions, render_svg


def test_defaults() -> None:
    options = RenderOptions()
    assert options.background_color == "#FFFFFF"
    assert options.node_fill == "#D9E8FF"
    assert options.font_size == 16
    assert options.margin == 16


def test_options_none_equals_default() -> None:
    graph = Graph(nodes=(Node(id="a"),))
    assert render_svg(graph) == render_svg(graph, options=RenderOptions())


@pytest.mark.parametrize("color", ["#fff", "#GGGGGG", "white", "#1234567"])
def test_invalid_color_rejected(color: str) -> None:
    with pytest.raises(ValueError):
        RenderOptions(background_color=color)


@pytest.mark.parametrize("field", ["node_padding", "node_spacing", "rank_spacing", "margin"])
def test_negative_spacing_rejected(field: str) -> None:
    with pytest.raises(ValueError):
        RenderOptions(**{field: -1})


def test_non_positive_font_size_rejected() -> None:
    with pytest.raises(ValueError):
        RenderOptions(font_size=0)


def test_bool_does_not_masquerade_as_int() -> None:
    with pytest.raises(ValueError):
        RenderOptions(font_size=True)  # type: ignore[arg-type]
