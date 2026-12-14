# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B27F1 · US5 xray 递归数据面红测试（T030 · **先红** · TDD）。

**判据权威**：``contracts/subgraph-runtime-contract.md`` I-8 ·
quickstart §1.5 · 上游探针 2026-12-15 实证（B1 单子图节点拍平 /
B2 多入口保留 sentinel / B3 深度语义 True·2·-1 全穿 · 1 一层 · 0/False 不穿）。

⚠️ TDD：T031（签名加宽）/ T032（拍平实现）落地前必红。
"""

from __future__ import annotations

from typing import Any

from typing_extensions import TypedDict

from freegraph.graph import END, START, StateGraph


class S(TypedDict):
    x: int


def _real_ids(graph: Any) -> list[str]:
    return [n.id for n in graph.nodes if n.id not in (START, END)]


def _edge_pairs(graph: Any) -> list[tuple[str, str]]:
    return [(e.source, e.target) for e in graph.edges]


def _three_layer():
    """par → mid → inner → sn（三层 · 每层单节点子图）。"""
    inner = StateGraph(S)
    inner.add_node("sn", lambda s: {"x": s["x"]})
    inner.add_edge(START, "sn")
    inner.add_edge("sn", END)

    mid = StateGraph(S)
    mid.add_node("inner", inner.compile())
    mid.add_edge(START, "inner")
    mid.add_edge("inner", END)

    par = StateGraph(S)
    par.add_node("mid", mid.compile())
    par.add_edge(START, "mid")
    par.add_edge("mid", END)
    return par.compile()


# ── ① 四深度形态（P-xray 判词 · B3 探针实证）───────────────────────────


def test_xray_depth_forms() -> None:
    """I-8.2：正 int 递减 · ``True``/负 int 不限 · **``0``/``False`` 不穿透**
    （falsy · P-xray 订正）。"""
    compiled = _three_layer()
    # 不限深（True / -1 / 2 同效 —— 三层图深度 2 即到底）
    for xv in (True, -1, 2):
        assert _real_ids(compiled.get_graph(xray=xv)) == ["mid:inner:sn"], xv
    # 一层：mid 拍平 · inner 占位保留（深度尽）
    assert _real_ids(compiled.get_graph(xray=1)) == ["mid:inner"]
    # 不穿透：0 ≡ False（占位原样）
    assert _real_ids(compiled.get_graph(xray=0)) == ["mid"]
    assert _real_ids(compiled.get_graph(xray=False)) == ["mid"]
    assert _real_ids(compiled.get_graph()) == ["mid"]


def test_xray_sentinels_present() -> None:
    """拍平产物保留 ``__start__`` / ``__end__`` 哨兵（上游同款）。"""
    compiled = _three_layer()
    ids = [n.id for n in compiled.get_graph(xray=True).nodes]
    assert START in ids and END in ids


# ── ② 单子图节点拍平 + 占位边重指（quickstart §1.5 · B1 探针）──────────


def test_xray_single_node_child_flattened() -> None:
    """I-8.3/4：单子图节点 ⇒ 拍平为 ``child:sn``（哨兵 trim）· 占位边
    重指到 trim 后首尾。"""
    sub = StateGraph(S)
    sub.add_node("sn", lambda s: {"x": s["x"]})
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    compiled = par.compile()

    g1 = compiled.get_graph(xray=1)
    assert _real_ids(g1) == ["child:sn"]
    assert _edge_pairs(g1) == [(START, "child:sn"), ("child:sn", END)]


# ── ③ 多入口子图（首尾歧义）⇒ 保留 sentinel 全量前缀（B2 探针）─────────


def test_xray_multi_entry_keeps_sentinels() -> None:
    """首尾歧义 ⇒ 上游同款：哨兵**保留**并前缀（``child:__start__`` 等）·
    占位边重指到子图 sentinel（trim 不生效 —— 首节点多出边）。"""
    sub = StateGraph(S)
    sub.add_node("a", lambda s: {"x": s["x"]})
    sub.add_node("b", lambda s: {"x": s["x"]})
    sub.add_edge(START, "a")
    sub.add_edge(START, "b")
    sub.add_edge("a", END)
    sub.add_edge("b", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    compiled = par.compile()

    g = compiled.get_graph(xray=True)
    assert _real_ids(g) == [
        "child:__start__",
        "child:a",
        "child:b",
        "child:__end__",
    ]
    pairs = _edge_pairs(g)
    assert (START, "child:__start__") in pairs
    assert ("child:__end__", END) in pairs
    assert ("child:__start__", "child:a") in pairs
    assert ("child:b", "child:__end__") in pairs


# ── ④ Node 显式构造（name = 末段 · F-5 零破）───────────────────────────


def test_xray_node_name_last_segment() -> None:
    """I-8.4：拍平节点 ``Node(id=路径串, name=末段)``（显式构造 ·
    ``Node.__post_init__`` 仅在 name None 时归一 ⇒ F-5 零破）。"""
    sub = StateGraph(S)
    sub.add_node("sn", lambda s: {"x": s["x"]})
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)

    g = par.compile().get_graph(xray=True)
    by_id = {n.id: n for n in g.nodes}
    assert by_id["child:sn"].name == "sn"
    # metadata 保留（子图节点 metadata 搬运）
    assert isinstance(by_id["child:sn"].metadata, dict)


# ── ⑤ 渲染面零改动消费（Q3 · _safe_id 对 ":" 转义）────────────────────


def test_xray_draw_mermaid_consumption() -> None:
    """I-8.5：``draw_mermaid()`` 对拍平结构**零改动**直接出图
    （``_safe_id`` 转义已覆盖 ``:`` · Q3 = A）。"""
    sub = StateGraph(S)
    sub.add_node("sn", lambda s: {"x": s["x"]})
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)

    g = par.compile().get_graph(xray=True)
    text = g.draw_mermaid()
    assert isinstance(text, str) and text
    # 拍平节点以转义形态进入渲染（非崩溃即判据 · 内容判据归差分 D-10）


# ── ⑥ wrapper 形态子图不进 xray（R-7⑤ 登记语义）───────────────────────


def test_xray_wrapper_form_not_included() -> None:
    """R-7⑤：节点内调用形态（form②）的子图**不进** xray 数据面
    （发现面 = ``NodeRecord.action`` 直接检查 · wrapper 形态用户自管）。"""
    sub = StateGraph(S)
    sub.add_node("sn", lambda s: {"x": s["x"]})
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)
    subc = sub.compile()

    def wrapper(state: S) -> S:
        return subc.invoke(state)

    par = StateGraph(S)
    par.add_node("wrap", wrapper)  # 普通节点（非编译产物）
    par.add_edge(START, "wrap")
    par.add_edge("wrap", END)

    g = par.compile().get_graph(xray=True)
    assert _real_ids(g) == ["wrap"]  # 子图结构不出现


# ── ⑦ 无子图图零变化（KEEP-3 姊妹判据）────────────────────────────────


def test_xray_no_subgraph_unchanged() -> None:
    """无子图 ⇒ ``xray`` 任意值结果一致（值被忽略位 · KEEP-3 同源）。"""
    par = StateGraph(S)
    par.add_node("a", lambda s: {"x": s["x"]})
    par.add_edge(START, "a")
    par.add_edge("a", END)
    compiled = par.compile()
    base = _real_ids(compiled.get_graph())
    assert base == ["a"]
    for xv in (True, False, 0, 1, 2, -1):
        assert _real_ids(compiled.get_graph(xray=xv)) == base
