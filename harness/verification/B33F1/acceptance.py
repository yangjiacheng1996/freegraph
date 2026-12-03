# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 一键验收：A1–A9（离线 SVG / PNG / 结构 / CJK / 确定性）。"""

from __future__ import annotations

import importlib.metadata
import socket
import struct
import sys
import xml.etree.ElementTree as ET
import zlib

from freegraph.contracts.graph import Edge, Graph, Node
from freegraph.rendering import RenderOptions, render_png, render_svg

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_ENV = 2
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class _SocketGuard:
    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, *_args: object, **_kwargs: object) -> object:
        self.calls += 1
        raise AssertionError("框架尝试出站")


def _graph() -> Graph:
    return Graph(
        nodes=(
            Node(id="__start__"),
            Node(id="a", metadata={"defer": True}),
            Node(id="中文节点", metadata={"__interrupt": "approval"}),
            Node(id="__end__"),
        ),
        edges=(
            Edge(source="__start__", target="a"),
            Edge(source="a", target="中文节点", conditional=True, data="needs_tool"),
            Edge(source="中文节点", target="__end__"),
        ),
    )


def _png_info(data: bytes) -> tuple[int, int, bytes]:
    if not data.startswith(PNG_SIGNATURE):
        raise AssertionError("PNG 签名不正确")
    offset = 8
    width = height = 0
    idat = bytearray()
    while offset < len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        kind = data[offset + 4 : offset + 8]
        payload = data[offset + 8 : offset + 8 + length]
        crc = struct.unpack(">I", data[offset + 8 + length : offset + 12 + length])[0]
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != crc:
            raise AssertionError(f"PNG 块 CRC 不正确：{kind!r}")
        if kind == b"IHDR":
            width, height = struct.unpack(">II", payload[:8])
        elif kind == b"IDAT":
            idat.extend(payload)
        offset += 12 + length
    raw = zlib.decompress(bytes(idat))
    if len(raw) != height * (1 + width * 3):
        raise AssertionError("PNG 扫描行长度不匹配")
    return width, height, raw


def main() -> int:
    try:
        graph = _graph()
        guard = _SocketGuard()
        original = socket.socket
        socket.socket = guard  # type: ignore[assignment]
        try:
            svg = render_svg(graph)
            png = render_png(graph, options=RenderOptions())
        finally:
            socket.socket = original  # type: ignore[assignment]
    except Exception as exc:  # noqa: BLE001
        print(f"B33F1 acceptance: FAIL ({type(exc).__name__}: {exc})")
        return EXIT_ENV

    failures: list[str] = []
    if guard.calls != 0:
        failures.append(f"A6 框架出站 != 0（{guard.calls}）")
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as exc:
        failures.append(f"A1 SVG 非法 XML：{exc}")
        root = None
    if root is not None:
        node_ids = {
            element.attrib["data-node-id"]
            for element in root.iter()
            if "data-node-id" in element.attrib
        }
        if not {"__start__", "a", "中文节点", "__end__"} <= node_ids:
            failures.append("A1 SVG 节点集合不完整")
        edges = [element for element in root.iter() if "data-source" in element.attrib]
        if len(edges) != 3:
            failures.append(f"A3 SVG 边数不匹配：{len(edges)}")
        if not any(element.attrib.get("data-conditional") == "true" for element in edges):
            failures.append("A3 条件边缺失")
        for text in ("defer = True", "__interrupt = approval", "needs_tool"):
            if text not in svg:
                failures.append(f"A4/A3 文本缺失：{text}")
    try:
        width, height, raw = _png_info(png)
        if (width, height) == (64, 64):
            failures.append("A2 PNG 仍是 64×64 占位图")
        if not raw:
            failures.append("A2 PNG 无像素")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"A2 PNG 结构非法：{type(exc).__name__}: {exc}")
    if render_svg(graph) != render_svg(graph) or render_png(graph) != render_png(graph):
        failures.append("A5 确定性失败")
    cjk = render_png(Graph(nodes=(Node(id="中"), Node(id="日"), Node(id="한"))))
    fallback = render_png(Graph(nodes=(Node(id="?"),)))
    if cjk == fallback:
        failures.append("A9 CJK 字形未生效（与 ? 相同）")
    try:
        requires = importlib.metadata.requires("freegraph") or []
    except importlib.metadata.PackageNotFoundError:
        requires = []
    if any(any(name in item for name in ("langchain", "langsmith", "langgraph")) for item in requires):
        failures.append("A6 依赖闭包含 langchain/langsmith/langgraph")
    try:
        render_png(graph)
    except Exception as exc:  # noqa: BLE001
        failures.append(f"A8 B23F1 复用入口失败：{type(exc).__name__}: {exc}")

    if failures:
        print("B33F1 acceptance: FAIL")
        for failure in failures:
            print(f"  - {failure}")
        return EXIT_FAIL
    print("B33F1 acceptance: PASS")
    return EXIT_PASS


if __name__ == "__main__":
    sys.exit(main())
