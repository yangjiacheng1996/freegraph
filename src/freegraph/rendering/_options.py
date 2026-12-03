# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 渲染选项（纯数据 + 显式校验）。"""

from __future__ import annotations

from dataclasses import dataclass
import re

__all__ = ["RenderOptions"]

_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _check_color(name: str, value: str) -> None:
    if not isinstance(value, str) or _COLOR_RE.fullmatch(value) is None:
        raise ValueError(f"{name} 必须是 #RRGGBB 颜色，收到 {value!r}")


def _check_int(name: str, value: int, *, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} 必须是整数，收到 {value!r}")
    if value < minimum:
        raise ValueError(f"{name} 必须 >= {minimum}，收到 {value!r}")


@dataclass(frozen=True, slots=True, kw_only=True)
class RenderOptions:
    """最小样式集；非法值在构造期显式失败。"""

    background_color: str = "#FFFFFF"
    node_fill: str = "#D9E8FF"
    node_stroke: str = "#336699"
    text_color: str = "#1F2933"
    edge_color: str = "#52606D"
    conditional_edge_color: str = "#7C3AED"
    font_size: int = 16
    node_padding: int = 8
    node_spacing: int = 32
    rank_spacing: int = 56
    margin: int = 16

    def __post_init__(self) -> None:
        for name in (
            "background_color",
            "node_fill",
            "node_stroke",
            "text_color",
            "edge_color",
            "conditional_edge_color",
        ):
            _check_color(name, getattr(self, name))
        _check_int("font_size", self.font_size, minimum=1)
        _check_int("node_padding", self.node_padding, minimum=0)
        _check_int("node_spacing", self.node_spacing, minimum=0)
        _check_int("rank_spacing", self.rank_spacing, minimum=0)
        _check_int("margin", self.margin, minimum=0)
