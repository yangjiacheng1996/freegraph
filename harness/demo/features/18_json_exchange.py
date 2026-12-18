#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 18 · 图描述 JSON 交换格式（可编辑 JSON + 示例级反向构建）证明脚本。

证明：把 ``get_graph()`` 导出的图结构序列化为**编辑器友好的可编辑 JSON**（节点 /
边 / 条件边标签 / metadata），并能从 JSON **反向构建** 回 ``StateGraph``；
修改 JSON 后重建即可改变图结构。**示例级**能力（B6F1 裁定 15 余量归并）：导出 /
重建函数住在本脚本与 ``docs/schemas/graph-exchange.md``，**不新增核心 API**。

用法：``python harness/demo/features/18_json_exchange.py``
"""

from __future__ import annotations

import json
import operator
import sys
from pathlib import Path
from typing import Annotated, Any, Callable, TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import END, START, StateGraph  # noqa: E402

EXCHANGE_FORMAT = "freegraph.graph-exchange"
EXCHANGE_VERSION = 1
_START = "__start__"
_END = "__end__"


class S(TypedDict):
    value: int
    log: Annotated[list[str], operator.add]


# ── 示例级：导出 Graph → 交换 JSON ────────────────────────────────────────


def export_graph_json(graph: Any, *, name: str = "") -> dict[str, Any]:
    """把 ``get_graph()`` 的 ``Graph`` 数据类导出为可编辑交换 JSON（示例级）。"""

    def _jsonable(value: Any) -> Any:
        if isinstance(value, (str, int, float, bool)) or value is None:
            return value
        if isinstance(value, (list, tuple)):
            return [_jsonable(v) for v in value]
        return str(value)   # 编辑器展示兜底

    nodes = []
    for node in graph.nodes:
        entry: dict[str, Any] = {"name": node.id}
        meta = {k: _jsonable(v) for k, v in node.metadata.items()}
        if meta:
            entry["metadata"] = meta
        nodes.append(entry)
    edges = []
    for edge in graph.edges:
        entry = {
            "source": edge.source,
            "target": edge.target,
            "conditional": bool(getattr(edge, "conditional", False)),
        }
        if edge.data is not None:
            entry["label"] = edge.data
        edges.append(entry)
    return {
        "format": EXCHANGE_FORMAT,
        "version": EXCHANGE_VERSION,
        "name": name,
        "nodes": nodes,
        "edges": edges,
    }


# ── 示例级：交换 JSON → 反向构建 StateGraph ──────────────────────────────


def build_from_exchange(
    exchange: dict[str, Any],
    schema: Any,
    funcs: dict[str, Callable[..., Any]],
    routers: dict[str, Callable[..., Any]] | None = None,
):
    """从交换 JSON 反向构建并编译图（示例级 · 函数体由代码侧注册表提供）。"""
    if exchange.get("format") != EXCHANGE_FORMAT or exchange.get("version") != EXCHANGE_VERSION:
        raise ValueError(f"unsupported exchange format: {exchange.get('format')} v{exchange.get('version')}")
    routers = routers or {}
    builder = StateGraph(schema)

    conditional_sources = {
        edge["source"] for edge in exchange["edges"] if edge.get("conditional")
    }
    for node in exchange["nodes"]:
        name = node["name"]
        if name in (_START, _END):
            continue
        metadata = dict(node.get("metadata") or {})
        defer = bool(metadata.pop("defer", False))
        if name in conditional_sources and name not in funcs:
            # 纯路由节点：提供一个占位动作（条件边由 routers 接管）
            builder.add_node(name, lambda state: {}, metadata=metadata or None, defer=defer)
        else:
            builder.add_node(name, funcs[name], metadata=metadata or None, defer=defer)

    for edge in exchange["edges"]:
        if edge.get("conditional"):
            continue
        source = START if edge["source"] == _START else edge["source"]
        target = END if edge["target"] == _END else edge["target"]
        builder.add_edge(source, target)

    grouped: dict[str, list[str]] = {}
    for edge in exchange["edges"]:
        if edge.get("conditional"):
            grouped.setdefault(edge["source"], []).append(edge["target"])
    for source, targets in grouped.items():
        router = routers[source]
        builder.add_conditional_edges(source, router, {t: t for t in targets})
    return builder.compile()


def main() -> int:
    rep = FeatureReport(
        "18-json-exchange",
        "图描述 JSON 交换格式（可编辑 JSON + 示例级反向构建）",
        "把图结构导出为编辑器友好的 JSON（节点 / 边 / 条件边标签 / metadata），"
        "并能从 JSON 反向构建回 StateGraph。设计工具 / RPA / IDE 可把它当交换协议，"
        "节点函数体留在代码侧注册表。",
        script="harness/demo/features/18_json_exchange.py",
        docs="18_json_exchange.md",
    )

    # ── 0. 原始图：prepare → triage → (big | small) ───────────────────────
    def prepare(state: S) -> dict:
        return {"value": state["value"] + 1, "log": ["prepare"]}

    def triage(state: S) -> dict:
        return {"log": ["triage"]}

    def big(state: S) -> dict:
        return {"value": state["value"] * 10, "log": ["big"]}

    def small(state: S) -> dict:
        return {"value": state["value"] + 100, "log": ["small"]}

    def route(state: S) -> str:
        return "big" if state["value"] >= 10 else "small"

    builder = StateGraph(S)
    builder.add_node("prepare", prepare, metadata={"label": "准备", "owner": "team-a"})
    builder.add_node("triage", triage)
    builder.add_node("big", big)
    builder.add_node("small", small)
    builder.add_edge(START, "prepare")
    builder.add_edge("prepare", "triage")
    builder.add_conditional_edges("triage", route, {"big": "big", "small": "small"})
    builder.add_edge("big", END)
    builder.add_edge("small", END)
    original = builder.compile()

    # ── 1. 导出：Graph → JSON ─────────────────────────────────────────────┐
    rep.section("1. 导出：get_graph() → 交换 JSON（可序列化 · 可编辑）")
    exchange = export_graph_json(original.get_graph(), name="exchange-demo")
    text = json.dumps(exchange, ensure_ascii=False, indent=2)
    rep.check("导出 JSON 可被 json.dumps 序列化，且含 format / version / nodes / edges",
              exchange["format"] == EXCHANGE_FORMAT and exchange["version"] == EXCHANGE_VERSION
              and len(exchange["nodes"]) == 6 and len(exchange["edges"]) >= 6)
    rep.check("条件边带 conditional=true 与分支标签（label）",
              any(e["conditional"] and e.get("label") for e in exchange["edges"]),
              str(exchange["edges"]))
    rep.check("节点 metadata 原样带入 JSON（label / owner）",
              next(n for n in exchange["nodes"] if n["name"] == "prepare").get("metadata")
              == {"label": "准备", "owner": "team-a"})
    rep.code(text, "导出 JSON", light=True)

    # ── 2. 反向构建 + 等价性验证 ──────────────────────────────────────────
    rep.section("2. 反向构建：JSON → StateGraph → 编译 → 与原始图逐项等价")
    funcs = {"prepare": prepare, "triage": triage, "big": big, "small": small}
    routers = {"triage": route}
    rebuilt = build_from_exchange(exchange, S, funcs, routers)
    out_orig_a = original.invoke({"value": 2, "log": []})     # small 分支
    out_rebuilt_a = rebuilt.invoke({"value": 2, "log": []})
    out_orig_b = original.invoke({"value": 20, "log": []})    # big 分支
    out_rebuilt_b = rebuilt.invoke({"value": 20, "log": []})
    rep.check("小分支等价（value=2 ⇒ 103）", out_orig_a == out_rebuilt_a and out_rebuilt_a["value"] == 103,
              f"{out_orig_a} vs {out_rebuilt_a}")
    rep.check("大分支等价（value=20 ⇒ 210）", out_orig_b == out_rebuilt_b and out_rebuilt_b["value"] == 210,
              f"{out_orig_b} vs {out_rebuilt_b}")
    reexported = export_graph_json(rebuilt.get_graph(), name="exchange-demo")
    rep.check("二次导出与首次导出结构相等（往返稳定）", reexported == exchange,
              f"diff nodes/edges: {reexported != exchange}")
    rep.table(["输入", "原始图输出", "重建图输出", "一致"],
              [["value=2", str(out_orig_a), str(out_rebuilt_a), str(out_orig_a == out_rebuilt_a)],
               ["value=20", str(out_orig_b), str(out_rebuilt_b), str(out_orig_b == out_rebuilt_b)]],
              "等价性验证")

    # ── 3. 编辑 JSON → 重建 → 结构变化生效 ────────────────────────────────
    rep.section("3. 编辑 JSON：新增 audit 节点并改接 small 分支（编辑即生效）")
    edited = json.loads(text)
    edited["nodes"].append({"name": "audit", "metadata": {"label": "审计", "owner": "compliance"}})
    for edge in edited["edges"]:
        if edge["source"] == "small" and edge["target"] == _END:
            edge["target"] = "audit"
    edited["edges"].append({"source": "audit", "target": _END})
    funcs2 = dict(funcs)
    funcs2["audit"] = lambda state: {"log": ["audit"]}
    rebuilt2 = build_from_exchange(edited, S, funcs2, routers)
    out_edited = rebuilt2.invoke({"value": 2, "log": []})
    rep.check("编辑后的图在 small 分支后执行新节点 audit",
              out_edited["log"] == ["prepare", "triage", "small", "audit"], str(out_edited))
    rep.check("原图不受 JSON 编辑影响（原始实例保持原样）",
              original.invoke({"value": 2, "log": []})["log"] == ["prepare", "triage", "small"])
    rep.code(json.dumps(export_graph_json(rebuilt2.get_graph(), name="exchange-edited"),
                        ensure_ascii=False, indent=2), "编辑后重建图的导出 JSON", light=True)
    rep.code(rebuilt2.get_graph().draw_mermaid(), "编辑后重建图 mermaid", light=True)
    rep.note("交换格式是示例级协议：导出 / 重建函数属于示范代码（不在 freegraph 核心 API），"
             "schema 见 docs/schemas/graph-exchange.md。")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
