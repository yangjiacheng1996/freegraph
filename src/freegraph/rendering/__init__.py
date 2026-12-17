# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 纯本地图渲染：`Graph` → SVG / PNG。

本模块是 L3 图定义层的独立渲染子包，只依赖标准库与 L1 契约层。
公开面恰为 ``RenderOptions`` / ``render_png`` / ``render_svg``；不进入
``freegraph.graph`` 的 11 符号门面（现行口径 · 2026-12-17 订正），也不新增
``Graph`` 方法。

渲染器直接读取 ``Graph.nodes`` / ``Graph.edges``，不解析 mermaid 文本；
SVG 与 PNG 共用同一份确定性布局。PNG 的文本来自包内 Apache-2.0 CJK
位图字体集（``_assets/font_atlas.bin``），不读系统字体 / 环境变量 / 网络。

> 2026-12-17 增量（B23F1 · 串行步 26）：``Graph.draw_mermaid_png()`` 已经
> renderer-contract §10 接线到 :func:`render_png`（具名例外 ``png-wiring-L1-L3``
> · 方法内惰性 import）；本模块自身新增**簇盒布局**（T-2 · renderer-contract §12）。
"""

from __future__ import annotations

from freegraph.contracts.graph import Graph

from ._font import load_atlas
from ._layout import build_layout
from ._options import RenderOptions
from ._png import render_png as _render_png
from ._svg import render_svg as _render_svg

__all__ = ["RenderOptions", "render_png", "render_svg"]


def _prepare(graph: Graph, options: RenderOptions | None) -> tuple[Graph, RenderOptions]:
    if not isinstance(graph, Graph):
        raise TypeError(f"graph 必须是 freegraph.contracts.graph.Graph，收到 {type(graph)!r}")
    if options is None:
        options = RenderOptions()
    elif not isinstance(options, RenderOptions):
        raise TypeError(f"options 必须是 RenderOptions | None，收到 {type(options)!r}")
    return graph, options


def render_svg(graph: Graph, *, options: RenderOptions | None = None) -> str:
    """返回合法、确定、无外部资源的 SVG 文本。"""
    graph, options = _prepare(graph, options)
    atlas = load_atlas()
    layout = build_layout(graph, options, atlas)
    return _render_svg(layout, options, atlas)


def render_png(graph: Graph, *, options: RenderOptions | None = None) -> bytes:
    """返回 RGB8、确定、离线可用的 PNG 字节。"""
    graph, options = _prepare(graph, options)
    atlas = load_atlas()
    layout = build_layout(graph, options, atlas)
    return _render_png(layout, options, atlas)
