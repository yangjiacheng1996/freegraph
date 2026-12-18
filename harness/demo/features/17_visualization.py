#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 17 · 图可视化（mermaid 文本 / 本地真实 PNG / xray / metadata）证明脚本。

证明：``get_graph().draw_mermaid()`` 纯文本零出站导出；``draw_mermaid_png()``
纯本地真实渲染（零依赖、不走在线 API）；``get_graph(xray=True)`` 展开子图；
``add_node(metadata=...)`` / ``defer`` / 静态中断点上图上标记。

用法：``python harness/demo/features/17_visualization.py``
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import END, START, StateGraph  # noqa: E402
from freegraph.rendering import RenderOptions, render_png  # noqa: E402

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class S(TypedDict):
    x: int


def _child_compiled():
    """内部子图（用于 xray 展开演示）。"""

    def child_step(state: S) -> dict:
        return {"x": state["x"] + 1}

    cb = StateGraph(S)
    cb.add_node("child_step", child_step, metadata={"owner": "sub-team", "purpose": "demo"})
    cb.add_edge(START, "child_step")
    cb.add_edge("child_step", END)
    return cb.compile()


def _build_app(*, interrupt_after=None):
    """主演示图：metadata / 条件边 / 子图节点 / defer / 静态断点。"""

    def prepare(state: S) -> dict:
        return {"x": state["x"] + 1}

    def finish(state: S) -> dict:
        return {"x": state["x"] * 2}

    def route(state: S) -> str:
        return "finish" if state["x"] > 5 else "finalize"

    def finalize(state: S) -> dict:
        return {"x": state["x"] + 100}

    b = StateGraph(S)
    b.add_node("prepare", prepare, metadata={"owner": "team-a", "desc": "first step"})
    b.add_node("child", _child_compiled())
    b.add_conditional_edges("prepare", route, {"finish": "finish", "finalize": "finalize"})
    b.add_node("finish", finish)
    b.add_node("finalize", finalize, defer=True)
    b.add_edge(START, "prepare")
    b.add_edge("prepare", "child")
    b.add_edge("child", "finish")
    b.add_edge("finish", END)
    b.add_edge("finalize", END)
    return b.compile(interrupt_after=interrupt_after)


def main() -> int:
    rep = FeatureReport(
        "17-visualization",
        "图可视化（mermaid 文本 / 本地 PNG / xray / metadata 标记）",
        "把图结构导出给人看：draw_mermaid() 返回纯文本（可贴 mermaid.live）；"
        "draw_mermaid_png() 在本地用内置渲染器真实绘制 PNG（零出站、无需浏览器）；"
        "xray=True 展开子图；节点 metadata / defer 标记会渲染到图上。",
        script="harness/demo/features/17_visualization.py",
        docs="17_visualization.md",
    )
    app = _build_app(interrupt_after=["finish"])

    # ── 1. draw_mermaid 文本 ──────────────────────────────────────────────
    rep.section("1. draw_mermaid()：纯文本导出（零出站 · 可贴 mermaid.live）")
    mermaid = app.get_graph().draw_mermaid()
    rep.check("返回 mermaid 文本且含全部节点名",
              all(name in mermaid for name in ("prepare", "finish", "finalize")), "缺节点名")
    rep.check("编译子图默认作单个节点（child）显示（xray 才展开）",
              'child["child"]' in mermaid and "subgraph" not in mermaid)
    rep.code(mermaid, "draw_mermaid() 输出", light=True)

    # ── 2. 本地真实 PNG（写入 out/ 并嵌入 HTML）───────────────────────────
    rep.section("2. draw_mermaid_png()：本地真实 PNG 渲染（零依赖 / 零出站）")
    png_bytes = app.get_graph().draw_mermaid_png()
    out_dir = Path(__file__).resolve().parent / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / "17-visualization.png"
    png_path.write_bytes(png_bytes)
    rep.check("PNG 魔数合法（真实 PNG 字节流）", png_bytes.startswith(_PNG_MAGIC),
              f"bytes={len(png_bytes)}")
    import struct  # noqa: PLC0415

    width, height = struct.unpack(">II", png_bytes[16:24])
    rep.check("PNG IHDR 尺寸合理（非占位小图 · 宽高 > 100px）",
              width > 100 and height > 100 and len(png_bytes) > 1000,
              f"{width}x{height} · {len(png_bytes)} bytes")
    rep.raw_html(
        f'<img class="report" src="17-visualization.png" alt="freegraph PNG rendering">'
        f'<p class="note">↑ draw_mermaid_png() 生成的 PNG（{len(png_bytes)} bytes · '
        f'文件 out/17-visualization.png）</p>',
        "渲染结果（浏览器打开本页可见）",
    )

    # ── 3. RenderOptions 定制样式 ─────────────────────────────────────────
    rep.section("3. render_png(graph, options=RenderOptions(...))：自定义样式")
    custom = render_png(
        app.get_graph(),
        options=RenderOptions(background_color="#F8FAFC", node_fill="#FDE68A",
                              node_stroke="#B45309", conditional_edge_color="#DC2626"),
    )
    custom_path = out_dir / "17-visualization-custom.png"
    custom_path.write_bytes(custom)
    rep.check("定制样式 PNG 同样合法", custom.startswith(_PNG_MAGIC) and len(custom) > 1000, str(len(custom)))
    rep.raw_html(
        f'<img class="report" src="17-visualization-custom.png" alt="freegraph custom PNG">'
        f'<p class="note">↑ RenderOptions 定制配色（out/17-visualization-custom.png）</p>',
        "定制样式",
    )

    # ── 4. xray：子图展开 ────────────────────────────────────────────────
    rep.section("4. get_graph(xray=True)：子图展开（child:child_step）")
    xray = app.get_graph(xray=True)
    xray_mermaid = xray.draw_mermaid()
    xray_nodes = [n.id for n in xray.nodes]
    rep.check("xray 展开后出现 child:child_step 节点", "child:child_step" in xray_nodes, str(xray_nodes))
    rep.check("xray mermaid 用 subgraph 簇框 + 转义节点 id 表达子图（child\\3achild_step）",
              "subgraph child" in xray_mermaid and "child\\3achild_step" in xray_mermaid)
    rep.code(xray_mermaid, "xray mermaid", light=True)

    # ── 5. metadata / 标记渲染 ────────────────────────────────────────────
    rep.section("5. 节点 metadata 渲染（自定义 metadata + defer / static interrupt 标记）")
    prepare_node = next(n for n in app.get_graph().nodes if n.id == "prepare")
    finalize_node = next(n for n in app.get_graph().nodes if n.id == "finalize")
    rep.check("prepare 节点 metadata 含自定义键（owner / desc）",
              dict(prepare_node.metadata) == {"owner": "team-a", "desc": "first step"},
              str(dict(prepare_node.metadata)))
    rep.check("defer=True 节点在 metadata 中带 defer 标记",
              dict(finalize_node.metadata).get("defer") is True, str(dict(finalize_node.metadata)))
    rep.check("metadata 值渲染进 mermaid 标签（team-a / first step）",
              "team-a" in mermaid and "first step" in mermaid,
              "mermaid 标签中缺 metadata 文本")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
