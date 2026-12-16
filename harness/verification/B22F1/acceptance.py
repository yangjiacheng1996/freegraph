#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""B22F1 一键验收：A1–A8（``draw_mermaid`` 离线 / 零出站 / xray / 自有 Graph
+ **2026-12-16 增量（T-7）**：A5 嵌套簇框+外观三件 / A6 空簇与回落 / A7 重名
``ValueError`` / A8 ``xray=False`` 数据面回归）。"""

from __future__ import annotations

import importlib.metadata
import socket
import sys
from typing import Any, TypedDict

from freegraph.graph import END, START, Command, StateGraph

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_ENV = 2


class State(TypedDict, total=False):
    count: int


def _node(state: dict[str, Any]) -> dict[str, Any]:
    return {}


def _literal(state: dict[str, Any]) -> Command:
    return Command(goto="b")


def _build() -> Any:
    builder = StateGraph(State)
    builder.add_node("a", _literal)
    builder.add_node("b", _node, destinations={"a": "back"})
    builder.add_edge(START, "a")
    builder.add_edge("b", END)
    return builder.compile()


def _build_nested() -> Any:
    """A5–A8 用嵌套图：根→r1→mid{m1→in2{inner_a→inner_b}}（E-18 图型）。"""
    inner = StateGraph(State)
    inner.add_node("inner_a", _node)
    inner.add_node("inner_b", _node)
    inner.add_edge(START, "inner_a")
    inner.add_edge("inner_a", "inner_b")
    inner.add_edge("inner_b", END)
    mid = StateGraph(State)
    mid.add_node("m1", _node)
    mid.add_node("in2", inner.compile())
    mid.add_edge(START, "m1")
    mid.add_edge("m1", "in2")
    root = StateGraph(State)
    root.add_node("r1", _node)
    root.add_node("mid", mid.compile())
    root.add_edge(START, "r1")
    root.add_edge("r1", "mid")
    return root.compile()


def _build_chain2() -> Any:
    """两节点链子图 {p→q}（A6/A7 复用形态 · 每次独立编译）。"""
    builder = StateGraph(State)
    builder.add_node("p", _node)
    builder.add_node("q", _node)
    builder.add_edge(START, "p")
    builder.add_edge("p", "q")
    builder.add_edge("q", END)
    return builder.compile()


class _SocketGuard:
    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, *_args: object, **_kwargs: object) -> object:
        self.calls += 1
        raise AssertionError("框架尝试出站")


def main() -> int:
    try:
        compiled = _build()
        graph = compiled.get_graph()
    except Exception as exc:  # noqa: BLE001
        print(f"B22F1 acceptance: FAIL ({type(exc).__name__}: {exc})")
        return EXIT_ENV

    guard = _SocketGuard()
    original = socket.socket
    socket.socket = guard  # type: ignore[assignment]
    try:
        text = graph.draw_mermaid()
    except Exception as exc:  # noqa: BLE001
        print(f"B22F1 acceptance: FAIL (draw_mermaid: {type(exc).__name__}: {exc})")
        return EXIT_FAIL
    finally:
        socket.socket = original  # type: ignore[assignment]

    failures: list[str] = []
    if not (isinstance(text, str) and text.strip() and "graph TD;" in text):
        failures.append("A1 draw_mermaid 未返回合法非空文本")
    if guard.calls != 0:
        failures.append(f"A2 框架出站 != 0（{guard.calls}）")
    g1 = compiled.get_graph(xray=True)
    g0 = compiled.get_graph(xray=False)
    if (g1.nodes, g1.edges) != (g0.nodes, g0.edges):
        failures.append("A3 xray=True 与 xray=False 不一致")
    if type(graph).__module__ != "freegraph.contracts.graph" or type(graph).__name__ != "Graph":
        failures.append("A4 返回类型不是 freegraph.contracts.graph.Graph")
    try:
        requires = importlib.metadata.requires("freegraph") or []
    except importlib.metadata.PackageNotFoundError:
        requires = []
    forbidden = ("langchain", "langsmith", "langgraph")
    if any(any(name in requirement for name in forbidden) for requirement in requires):
        failures.append("A4 依赖闭包含 langchain/langsmith/langgraph")

    # ── B22F1 增量（2026-12-16 · T-7 · 裁定 9）· A5–A8 ──
    try:
        nested = _build_nested()
        xray_text = nested.get_graph(xray=True).draw_mermaid()
    except Exception as exc:  # noqa: BLE001
        print(f"B22F1 acceptance: FAIL (nested xray: {type(exc).__name__}: {exc})")
        return EXIT_ENV
    # A5 嵌套图 xray 渲染：簇框（嵌套 mid > in2）+ 外观三件
    if not (
        xray_text.startswith("---\nconfig:\n  flowchart:\n    curve: linear\n---\n")
        and "\tsubgraph mid" in xray_text
        and "\tsubgraph in2" in xray_text
        and ":::first" in xray_text
        and xray_text.rstrip().endswith("classDef last fill:#bfb6fc")
    ):
        failures.append("A5 嵌套图 xray 渲染缺簇框或外观三件（FR-030/032/033/034）")
    # A6a 空簇（单子图 · E-19）
    sub1 = StateGraph(State)
    sub1.add_node("only", _node)
    sub1.add_edge(START, "only")
    sub1.add_edge("only", END)
    p1 = StateGraph(State)
    p1.add_node("up", _node)
    p1.add_node("sub", sub1.compile())
    p1.add_edge(START, "up")
    p1.add_edge("up", "sub")
    empty_text = p1.compile().get_graph(xray=True).draw_mermaid()
    if "\tsubgraph sub\n" not in empty_text or "sub\\3aonly" not in empty_text:
        failures.append("A6a 单子图空簇未成簇（FR-030 · E-19）")
    # A6b/A6c 检测失败回落（无类标记）+ 不可达子图孤立簇（E-20/21/22）
    p2 = StateGraph(State)
    p2.add_node("up", _node)
    p2.add_node("dead", _build_chain2())  # 不可达子图
    p2.add_node("ghost", _node)  # 不可达散点
    p2.add_edge(START, "up")
    p2.add_edge("up", END)
    iso_text = p2.compile().get_graph(xray=True).draw_mermaid()
    if ":::first" in iso_text or ":::last" in iso_text:
        failures.append("A6b 检测失败未回落（不应挂类标记 · FR-034②）")
    if "\tsubgraph dead" not in iso_text:
        failures.append("A6c 不可达子图未成孤立簇（E-21）")
    # A7 簇重名 ⇒ ValueError（FR-031 · 根子图 "a" + "x" 内嵌套子图 "a"）
    x3 = StateGraph(State)
    x3.add_node("m1", _node)
    x3.add_node("a", _build_chain2())
    x3.add_edge(START, "m1")
    x3.add_edge("m1", "a")
    x3.add_edge("a", END)
    r3 = StateGraph(State)
    r3.add_node("a", _build_chain2())
    r3.add_node("x", x3.compile())
    r3.add_edge(START, "a")
    r3.add_edge("a", END)
    r3.add_edge(START, "x")
    r3.add_edge("x", END)
    try:
        r3.compile().get_graph(xray=True).draw_mermaid()
        failures.append("A7 簇重名未抛 ValueError（FR-031）")
    except ValueError:
        pass
    except Exception as exc:  # noqa: BLE001
        failures.append(f"A7 簇重名异常类型错误（{type(exc).__name__}）")
    # A8 xray=False 数据面回归（占位保留 + 确定性 · SC-021 / D-09 口径）
    g_false = nested.get_graph(xray=False)
    ids_false = {node.id for node in g_false.nodes}
    if any(":" in node_id for node_id in ids_false) or "mid" not in ids_false:
        failures.append("A8 xray=False 数据面回归（占位应保留 · SC-021）")
    g_again = nested.get_graph(xray=False)
    if (g_false.nodes, g_false.edges) != (g_again.nodes, g_again.edges):
        failures.append("A8b xray=False 导出非确定性")

    if failures:
        print("B22F1 acceptance: FAIL")
        for failure in failures:
            print(f"  - {failure}")
        return EXIT_FAIL
    print("B22F1 acceptance: PASS")
    return EXIT_PASS


if __name__ == "__main__":
    sys.exit(main())
