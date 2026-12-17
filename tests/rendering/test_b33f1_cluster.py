# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B23F1 增量（T-2 · 裁定 12）· 簇盒布局：派生 / 几何 / 绘制 / 回归锚 / G1 惰性。

判据权威 = spec 增量节 FR-023 + renderer-contract §12（T-2 修订节）。
"""

from __future__ import annotations

import os
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

from freegraph.contracts.graph import Edge, Graph, Node
from freegraph.rendering import render_png, render_svg
from freegraph.rendering._layout import build_layout
from freegraph.rendering._font import load_atlas
from freegraph.rendering._options import RenderOptions

FIXTURES = Path(__file__).parent / "fixtures_b23f1_baseline"


def _layout(graph: Graph):
    return build_layout(graph, RenderOptions(), load_atlas())


def _clustered_graph() -> Graph:
    """xray 形态：前缀节点 + 平铺节点 + 条件边（跨簇）。"""
    return Graph(
        nodes=(
            Node(id="__start__"),
            Node(id="sub:inner_a", name="智能体"),
            Node(id="sub:inner_b"),
            Node(id="outer:mid:leaf"),
            Node(id="__end__"),
        ),
        edges=(
            Edge(source="__start__", target="sub:inner_a"),
            Edge(source="sub:inner_a", target="sub:inner_b", conditional=True, data="route"),
            Edge(source="sub:inner_b", target="outer:mid:leaf"),
            Edge(source="outer:mid:leaf", target="__end__"),
        ),
    )


# ── 1. 簇派生（D-14 · 复用 L1 `_cluster_ancestors` · 同构口径）──────────────


def test_cluster_derivation_prefix_chain() -> None:
    """前缀链派生：`outer:mid:leaf` ⇒ 簇 `outer` 与 `outer:mid`（嵌套）。"""
    layout = _layout(_clustered_graph())
    prefixes = [cluster.prefix for cluster in layout.clusters]
    assert prefixes == ["sub", "outer", "outer:mid"]  # 首现顺序 · 确定性


def test_cluster_members_relative_order() -> None:
    """成员 = nodes 相对序；父簇 members 含全部后代前缀节点。"""
    layout = _layout(_clustered_graph())
    by_prefix = {cluster.prefix: cluster for cluster in layout.clusters}
    assert by_prefix["sub"].members == ("sub:inner_a", "sub:inner_b")
    assert by_prefix["outer"].members == ("outer:mid:leaf",)
    assert by_prefix["outer:mid"].members == ("outer:mid:leaf",)
    assert by_prefix["outer"].parent is None
    assert by_prefix["outer:mid"].parent == "outer"
    assert by_prefix["sub"].label == "sub"
    assert by_prefix["outer:mid"].label == "mid"  # 末段


def test_user_id_with_colon_clusters_without_xray() -> None:
    """同构口径（FR-023 analyze 轮订正）：用户 id 自带 `:`（非 xray 派生）同样成簇。"""
    graph = Graph(nodes=(Node(id="a:b"), Node(id="c"), Node(id="a:d")))
    layout = _layout(graph)
    prefixes = [cluster.prefix for cluster in layout.clusters]
    assert prefixes == ["a"]
    assert by_prefix_members(layout, "a") == ("a:b", "a:d")


def by_prefix_members(layout, prefix: str) -> tuple[str, ...]:
    for cluster in layout.clusters:
        if cluster.prefix == prefix:
            return cluster.members
    raise AssertionError(f"cluster {prefix!r} not found")


def test_duplicate_cluster_tail_raises_value_error() -> None:
    """末段重名 ⇒ ValueError（与 draw_mermaid 同判词口径 · FR-026）。

    冲突形态 = 两个**不同多层前缀**的末段相同（`m:n:x` / `k:n:y` ⇒ 前缀
    `m:n` 与 `k:n` 都叫 `n`，对应 mermaid subgraph 名唯一性；注意
    `_cluster_ancestors` 不含完整 id——`a:shared` 只产簇 `a`）；
    单层 id（`x:a` / `y:a` ⇒ 簇 `x` / `y`）末段不同 ⇒ **不**冲突。
    """
    graph = Graph(nodes=(Node(id="m:n:x"), Node(id="k:n:y"), Node(id="z")))
    with pytest.raises(ValueError, match="cluster name"):
        _layout(graph)
    # 非冲突对照：末段不同的同形 id 正常渲染
    ok = Graph(nodes=(Node(id="x:a"), Node(id="y:a"), Node(id="z")))
    assert render_png(ok)


def test_cjk_cluster_label_renders() -> None:
    """CJK 簇标签：图集渲染 + fallback 兜底 ⇒ 成功不抛。"""
    graph = Graph(nodes=(Node(id="簇:成员"), Node(id="簇:其它")))
    data = render_png(graph)
    assert data.startswith(b"\x89PNG")


# ── 2. 回归锚（T049⓪ 基线夹具 · 无 `:` 前缀图逐字节相同）──────────────────


@pytest.mark.parametrize("name", ["empty", "single_meta", "chain_cjk"])
def test_no_prefix_graphs_are_pixel_identical_to_baseline(name: str) -> None:
    """无 `:` 前缀图 ⇒ 输出与改前基线**像素级相同**（D-15 回归锚）。

    ⚠️ 判据口径（2026-12-17 CI 修复 · renderer-contract §9）：SVG = 全文逐字节
    （文本确定性跨平台成立）；PNG = **IHDR 尺寸 + IDAT 解压后扫描行**逐字节——
    **不**比对压缩字节（zlib 压缩字节差异 = 跨平台已登记差异 · 金帧压缩字节
    测试违反该纪律）。同运行内的 PNG 压缩字节确定性由
    `test_clustered_png_deterministic_and_content_dependent` 等用例承接。
    """
    graphs = {
        "empty": Graph(),
        "single_meta": Graph(
            nodes=(Node(id="a", name="alpha", metadata={"k": "v", "n": 3}),)
        ),
        "chain_cjk": Graph(
            nodes=(
                Node(id="__start__"),
                Node(id="agent", name="智能体", metadata={"model": "qwen"}),
                Node(id="tools"),
                Node(id="__end__"),
            ),
            edges=(
                Edge(source="__start__", target="agent"),
                Edge(source="agent", target="tools", conditional=True, data="route"),
                Edge(source="tools", target="__end__"),
            ),
        ),
    }
    graph = graphs[name]
    assert render_svg(graph) == (FIXTURES / f"{name}.svg").read_text(encoding="utf-8")
    assert _png_pixels(render_png(graph)) == _png_pixels(
        (FIXTURES / f"{name}.png").read_bytes()
    )


def _png_pixels(data: bytes) -> tuple[tuple[int, int], bytes]:
    """提取 (IHDR 宽高, IDAT 解压后扫描行)——跨平台像素判据。"""
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    pos = 8
    width = height = 0
    idat = bytearray()
    while pos + 12 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        kind = data[pos + 4 : pos + 8]
        payload = data[pos + 8 : pos + 8 + length]
        if kind == b"IHDR":
            width, height = struct.unpack(">II", payload[:8])
        elif kind == b"IDAT":
            idat.extend(payload)
        pos += 12 + length
    return (width, height), zlib.decompress(bytes(idat))


def test_empty_graph_is_32x32() -> None:
    """空图 32×32 合法 PNG（FR-027 · 内核既有判据）。"""
    import struct

    data = render_png(Graph())
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (32, 32)


# ── 3. 绘制契约（D-16）────────────────────────────────────────────────────


def test_svg_clusters_group_before_edges_with_data_ids() -> None:
    """SVG：`clusters` 组在 `edges` 组之前；每簇 `data-cluster-id`（原始前缀）。"""
    svg = render_svg(_clustered_graph())
    assert 'id="clusters"' in svg
    assert svg.index('id="clusters"') < svg.index('id="edges"')
    assert svg.index('id="clusters"') < svg.index('id="nodes"')
    for prefix in ("sub", "outer", "outer:mid"):
        assert f'data-cluster-id="{prefix}"' in svg


def test_svg_no_clusters_group_without_prefix() -> None:
    """无 `:` 前缀图 ⇒ 无 clusters 组（输出与基线逐字节相同已另证）。"""
    svg = render_svg(Graph(nodes=(Node(id="a"),)))
    assert 'id="clusters"' not in svg


def test_clustered_png_deterministic_and_content_dependent() -> None:
    """簇图确定性：同图同字节；与无簇图不同字节（FR-025 双面）。"""
    graph = _clustered_graph()
    assert render_png(graph) == render_png(graph)
    plain = Graph(
        nodes=tuple(Node(id=node.id.split(":")[-1]) for node in graph.nodes),
    )
    assert render_png(graph) != render_png(plain)


def test_cluster_boxes_contain_members() -> None:
    """几何判据：每个成员节点盒 ⊆ 其**直接簇**盒（containment）。"""
    layout = _layout(_clustered_graph())
    node_boxes = {node.id: node for node in layout.nodes}
    for cluster in layout.clusters:
        box = cluster.box
        for member_id in cluster.members:
            node = node_boxes[member_id]
            assert box.x <= node.x, (cluster.prefix, member_id)
            assert box.y <= node.y, (cluster.prefix, member_id)
            assert box.x + box.width >= node.x + node.width, (cluster.prefix, member_id)
            assert box.y + box.height >= node.y + node.height, (cluster.prefix, member_id)
        # 父簇盒包含子簇盒
        if cluster.parent is not None:
            parent = next(c for c in layout.clusters if c.prefix == cluster.parent)
            assert parent.box.x <= box.x
            assert parent.box.y <= box.y
            assert parent.box.x + parent.box.width >= box.x + box.width
            assert parent.box.y + parent.box.height >= box.y + box.height


# ── 4. G1 惰性（SC-022 · 接线后仍成立）────────────────────────────────────


def test_importing_contracts_does_not_load_rendering() -> None:
    """子进程：`import freegraph.contracts` 后 `freegraph.rendering` MUST NOT 在
    `sys.modules`（G1 惰性 · SC-022 · 接线为函数级惰性 import）。

    ⚠️ 环境继承自 `os.environ`（仅覆盖 `PYTHONPATH`）——**MUST NOT** 清空环境：
    Windows 的 Python 启动依赖 `SystemRoot` 定位 DLL（先例 =
    `tests/runtime/test_graph_offline.py::test_png_runtime_does_not_load_langchain_family`）。
    """
    repo_root = Path(__file__).resolve().parents[2]
    code = (
        "import sys\n"
        "import freegraph.contracts\n"
        "print(','.join(sorted(n for n in sys.modules if n.split('.')[0] == 'freegraph')))\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(repo_root),
        env={**os.environ, "PYTHONPATH": str(repo_root / "src")},
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    modules = proc.stdout.strip().split(",")
    assert "freegraph.rendering" not in modules, modules
