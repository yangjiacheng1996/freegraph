# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**跨层多中断 `resume` map（by id）** —— B10F1 增量（W2 · 串行步 24）· TDD 主战场。

**判据**：spec 增量节 **FR-027…FR-030** · **SC-023…SC-026** · 契约 §10 的
**I-16…I-19** · data-model **V-15…V-17** · 上游母版 **E-27…E-36**
（`langgraph 1.2.11` · 2026-12-15/16 实跑）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from freegraph.graph import START, END, Command, Send, StateGraph, interrupt
from freegraph.persistence import MemorySaver


class S(TypedDict):
    log: Annotated[list, operator.add]


def _leaf(name: str):
    """子图叶子节点：一次 `interrupt` ⇒ 恢复值落 log（形态 = `f"{name}={v}"`）。"""

    def node(state: S) -> dict:
        value = interrupt(f"ask-{name}")
        return {"log": [f"{name}={value}"]}

    return node


def _two_level_graph():
    """根 → sub（子图内 a、b **并行**各中断一次）· 挂真实 `MemorySaver`。"""
    sub = StateGraph(S)
    sub.add_node("a", _leaf("a"))
    sub.add_node("b", _leaf("b"))
    sub.add_edge(START, "a")
    sub.add_edge(START, "b")
    sub.add_edge("a", END)
    sub.add_edge("b", END)
    root = StateGraph(S)
    root.add_node("sub", sub.compile())
    root.add_edge(START, "sub")
    root.add_edge("sub", END)
    return root.compile(checkpointer=MemorySaver())


def _suspend(g, cfg) -> dict:
    result = g.invoke({"log": []}, cfg)
    assert "__interrupt__" in result, f"预期挂起 ⇒ 实际 {result!r}"
    return {item.value: item.id for item in result["__interrupt__"]}


# ─────────────────────────────────────────────────────────────────────────
# US-A · SC-023 / I-17 / V-16 · 上游母版 E-27（T061 · MUST 先红）
# ─────────────────────────────────────────────────────────────────────────


def test_crosslayer_two_interrupts_full_map_resume() -> None:
    """**SC-023**：子图双中断 + **全量 map** ⇒ 各节点**各拿各值** · 无残留挂起。

    上游母版（E-27 · `langgraph 1.2.11` 实跑）：`log` 含 `a=A` 与 `b=B` ·
    结果无 `__interrupt__`。freegraph 现状（E-32①）：map **不路由** ⇒ 双双
    仍挂起 ⇒ ⇒ 本用例**先红**（TDD）⇒ T062/T063 落地后转绿。
    """
    g = _two_level_graph()
    cfg = {"configurable": {"thread_id": "xl-map-full"}}
    ids = _suspend(g, cfg)
    assert set(ids) == {"ask-a", "ask-b"}, f"预期双中断 ⇒ 实际 {ids!r}"
    assert ids["ask-a"] != ids["ask-b"], "两个中断的 .id 必须互不相同（I-5）"

    result = g.invoke(Command(resume={ids["ask-a"]: "A", ids["ask-b"]: "B"}), cfg)

    assert "__interrupt__" not in result, (
        f"全量 map 恢复后不得有残留挂起 ⇒ 实际 {result!r}"
    )
    assert sorted(result["log"]) == ["a=A", "b=B"], (
        f"各节点必须各拿各值（值不串扰）⇒ 实际 {result['log']!r}"
    )

# ─────────────────────────────────────────────────────────────────────────
# US-B · SC-024 · 配套面五件 + E-34 并存复核（T065 / T066）
# ─────────────────────────────────────────────────────────────────────────


def test_crosslayer_partial_map_then_complete_with_old_id() -> None:
    """**SC-024①/SC-026**（E-28 母版）：部分 map ⇒ 未指定**仍挂起**且
    `.id` **逐字稳定** ⇒ 第二段用**旧 id** 补全 ⇒ 终态值不串扰。
    """
    g = _two_level_graph()
    cfg = {"configurable": {"thread_id": "xl-partial"}}
    ids = _suspend(g, cfg)

    first = g.invoke(Command(resume={ids["ask-a"]: "A"}), cfg)
    assert "__interrupt__" in first, "部分 map 后 ask-b 必须仍挂起"
    remaining = {item.value: item.id for item in first["__interrupt__"]}
    assert remaining == {"ask-b": ids["ask-b"]}, (
        f"未指定的仍挂起且 .id 逐字稳定（I-18）⇒ 实际 {remaining!r}"
    )
    assert first.get("log", []) == [], "子图未完结 ⇒ 父层 log 不可见（预期形态）"

    final = g.invoke(Command(resume={ids["ask-b"]: "B"}), cfg)
    assert "__interrupt__" not in final
    assert sorted(final["log"]) == ["a=A", "b=B"], (
        f"二段补全后值不串扰 ⇒ 实际 {final['log']!r}"
    )


def _three_level_graph():
    """根 → mid（子图：y 叶子 + inner 子子图）→ inner（子子图：x 叶子）。"""
    inner = StateGraph(S)
    inner.add_node("x", _leaf("x"))
    inner.add_edge(START, "x")
    inner.add_edge("x", END)
    mid = StateGraph(S)
    mid.add_node("y", _leaf("y"))
    mid.add_node("inner", inner.compile())
    mid.add_edge(START, "y")
    mid.add_edge(START, "inner")
    mid.add_edge("y", END)
    mid.add_edge("inner", END)
    root = StateGraph(S)
    root.add_node("mid", mid.compile())
    root.add_edge(START, "mid")
    root.add_edge("mid", END)
    return root.compile(checkpointer=MemorySaver())


def test_three_level_nested_map_resume() -> None:
    """**SC-024②**（E-29① 母版）：三层嵌套 ⇒ 中层 y 与内层 x 的中断
    在**同一 map** 内各自路由。
    """
    g = _three_level_graph()
    cfg = {"configurable": {"thread_id": "xl-3level"}}
    ids = _suspend(g, cfg)
    assert set(ids) == {"ask-y", "ask-x"}

    result = g.invoke(Command(resume={ids["ask-y"]: "Y", ids["ask-x"]: "X"}), cfg)
    assert "__interrupt__" not in result
    assert sorted(result["log"]) == ["x=X", "y=Y"]


def _root_sub_mixed_graph():
    """根层 r 叶子 + 子图层 a（同一 super-step 并行挂起）。"""
    sub = StateGraph(S)
    sub.add_node("a", _leaf("a"))
    sub.add_edge(START, "a")
    sub.add_edge("a", END)
    root = StateGraph(S)
    root.add_node("r", _leaf("r"))
    root.add_node("sub", sub.compile())
    root.add_edge(START, "r")
    root.add_edge(START, "sub")
    root.add_edge("r", END)
    root.add_edge("sub", END)
    return root.compile(checkpointer=MemorySaver())


def test_root_sub_mixed_map_resume() -> None:
    """**SC-024③**（E-29② 母版）：根+子同轮混合中断 ⇒ 同一 map 各自路由。"""
    g = _root_sub_mixed_graph()
    cfg = {"configurable": {"thread_id": "xl-mixed"}}
    ids = _suspend(g, cfg)
    assert set(ids) == {"ask-r", "ask-a"}

    result = g.invoke(Command(resume={ids["ask-r"]: "R", ids["ask-a"]: "AA"}), cfg)
    assert "__interrupt__" not in result
    assert sorted(result["log"]) == ["a=AA", "r=R"]


def test_empty_dict_keeps_everything_pending_crosslayer_and_root() -> None:
    """**SC-024④**（E-30 / E-33① 母版）：空 dict ⇒ 全部仍挂起 · 不报错
    · 不触 `EmptyInputError` —— **跨层**与**根级**两语境。
    """
    g = _two_level_graph()
    cfg = {"configurable": {"thread_id": "xl-empty-sub"}}
    ids = _suspend(g, cfg)
    result = g.invoke(Command(resume={}), cfg)
    assert "__interrupt__" in result, "跨层空 dict ⇒ 全部仍挂起"
    again = {item.value: item.id for item in result["__interrupt__"]}
    assert again == ids, f"空 dict 后 .id 逐字不变 ⇒ 实际 {again!r}"

    def plain_leaf(name: str):
        return _leaf(name)

    root = StateGraph(S)
    root.add_node("a", plain_leaf("a"))
    root.add_node("b", plain_leaf("b"))
    root.add_edge(START, "a")
    root.add_edge(START, "b")
    root.add_edge("a", END)
    root.add_edge("b", END)
    g2 = root.compile(checkpointer=MemorySaver())
    cfg2 = {"configurable": {"thread_id": "xl-empty-root"}}
    ids2 = _suspend(g2, cfg2)
    result2 = g2.invoke(Command(resume={}), cfg2)
    assert "__interrupt__" in result2, "根级空 dict ⇒ 全部仍挂起"
    assert {item.value: item.id for item in result2["__interrupt__"]} == ids2


def test_map_values_passthrough_and_update_coexistence() -> None:
    """**SC-024⑤ + E-34**：map 的「值」**原样投递**（dict / `None`）·
    map × update **并存**（update 走通道 · map 按 id 路由 · 互不排斥）。
    """
    g = _two_level_graph()
    cfg = {"configurable": {"thread_id": "xl-passthrough"}}
    ids = _suspend(g, cfg)
    result = g.invoke(
        Command(resume={ids["ask-a"]: {"k": 1}, ids["ask-b"]: None}), cfg
    )
    assert "__interrupt__" not in result
    assert sorted(result["log"]) == ["a={'k': 1}", "b=None"], (
        f"值必须原样投递 ⇒ 实际 {result['log']!r}"
    )

    g2 = _two_level_graph()
    cfg2 = {"configurable": {"thread_id": "xl-map-update"}}
    ids2 = _suspend(g2, cfg2)
    result2 = g2.invoke(
        Command(
            resume={ids2["ask-a"]: "A", ids2["ask-b"]: "B"},
            update={"log": ["upd"]},
        ),
        cfg2,
    )
    assert "__interrupt__" not in result2
    assert "upd" in result2["log"], f"update 必须走通道写入（E-34）⇒ {result2['log']!r}"
    assert sorted(result2["log"]) == ["a=A", "b=B", "upd"]


# ─────────────────────────────────────────────────────────────────────────
# US-C · SC-025 / SC-026 · 失败信号 + id 稳定 + fan-out（T068 / T069 / T070）
# ─────────────────────────────────────────────────────────────────────────


def _assert_ambiguous(g, cfg, resume_value) -> None:
    from freegraph.runtime.errors import InterruptError

    try:
        g.invoke(Command(resume=resume_value), cfg)
    except InterruptError as exc:
        assert exc.reason == "ambiguous_resume", f"reason 必须 = ambiguous_resume ⇒ {exc.reason!r}"
        return
    raise AssertionError("预期 InterruptError(ambiguous_resume) ⇒ 实际未抛")


def test_crosslayer_non_id_key_raises_ambiguous_resume() -> None:
    """**SC-025**（裁定 14 · E-31 母版）：跨层挂起 > 1 + 非 map dict ⇒
    `ambiguous_resume`（FS-3 复用 · **零新增 reason 码**）——三形态：
    ① fake 键独苗 ② 真 id + fake 键混合 ③ 32-hex **形似**键（X-3 跨层复核）。

    ⚠️ 上游的**静默投喂怪癖不复制**（E-31①②：上游把 dict 静默投给子图内
    某一个任务 —— 竞态不可判定 ⇒ freegraph 显式失败 = STRICTER）。
    """
    from freegraph.runtime.errors import InterruptError

    ids_holder: dict[str, str] = {}

    g = _two_level_graph()
    cfg = {"configurable": {"thread_id": "xl-fake"}}
    ids = _suspend(g, cfg)
    ids_holder.update(ids)
    _assert_ambiguous(g, cfg, {"not-an-id": "X"})

    g2 = _two_level_graph()
    cfg2 = {"configurable": {"thread_id": "xl-real-fake"}}
    ids2 = _suspend(g2, cfg2)
    _assert_ambiguous(g2, cfg2, {ids2["ask-a"]: "A", "not-an-id": "X"})

    g3 = _two_level_graph()
    cfg3 = {"configurable": {"thread_id": "xl-hexlook"}}
    _suspend(g3, cfg3)
    _assert_ambiguous(g3, cfg3, {"0" * 32: "X"})

    # 类型断言（InterruptError · 非 RuntimeError · 裁定 3 / Q3 拍板保持）
    assert issubclass(InterruptError, Exception)


def test_crosslayer_id_stable_across_resume_attempts() -> None:
    """**SC-026 / V-17 / I-18**（E-32③ 回归）：跨层多中断语境下**未消费**
    中断的 `.id` 跨恢复**逐字稳定**（含失败路由尝试之后 —— E-32③ 的原红点
    是恢复尝试后 id **变化**）。
    """
    g = _two_level_graph()
    cfg = {"configurable": {"thread_id": "xl-idstable"}}
    ids = _suspend(g, cfg)

    # 一次「不消费任何中断」的恢复尝试（空 dict · 真空为真 ⇒ 零恢复）
    result = g.invoke(Command(resume={}), cfg)
    again = {item.value: item.id for item in result["__interrupt__"]}
    assert again == ids, f".id 必须跨恢复逐字稳定（I-18）⇒ 实际 {again!r}"

    # 部分消费后未消费者仍稳定（与 T065 互补：这里断言**两个**都未动的场景）
    final = g.invoke(Command(resume={ids["ask-a"]: "A", ids["ask-b"]: "B"}), cfg)
    assert "__interrupt__" not in final
    assert sorted(final["log"]) == ["a=A", "b=B"], "旧 id 二段提交必须成功"


def _fanout_graph():
    """根级 fan-out：`Command(goto=[Send("t",…), Send("t",…)])` ⇒ 同名双实例。"""

    def fan(state: S) -> Command:
        return Command(
            goto=[Send("t", {"log": ["x1"]}), Send("t", {"log": ["x2"]})]
        )

    g = StateGraph(S)
    g.add_node("fan", fan)
    g.add_node("t", _leaf("t"))
    g.add_edge(START, "fan")
    g.add_edge("t", END)
    return g.compile(checkpointer=MemorySaver())


def test_root_fanout_same_name_two_instances_map_resume() -> None:
    """**FR-027 fan-out 覆盖**（E-35 母版 · T069①）：fan-out 同名双实例
    各中断 ⇒ map 恢复 ⇒ **不再** `KeyError`（原红点 = `spec.nodes["t:0"]`）
    ⇒ 两实例**各拿各值**。
    """
    g = _fanout_graph()
    cfg = {"configurable": {"thread_id": "xl-fanout"}}
    result = g.invoke({"log": []}, cfg)
    assert "__interrupt__" in result
    items = list(result["__interrupt__"])
    assert len(items) == 2, f"双实例双中断 ⇒ 实际 {items!r}"
    id_a, id_b = items[0].id, items[1].id
    assert id_a != id_b

    final = g.invoke(Command(resume={id_a: "V1", id_b: "V2"}), cfg)
    assert "__interrupt__" not in final, f"fan-out map 恢复后不得残留 ⇒ {final!r}"
    assert sorted(final["log"]) == ["t=V1", "t=V2"], (
        f"两实例各拿各值 ⇒ 实际 {final['log']!r}"
    )


def _fanout_crosslayer_graph():
    """fan-out × 跨层：`Send`→**子图载体** ×2 · 各子图实例内部各中断一次。"""

    def fan(state: S) -> Command:
        return Command(
            goto=[Send("sub", {"log": []}), Send("sub", {"log": []})]
        )

    sub = StateGraph(S)
    sub.add_node("a", _leaf("a"))
    sub.add_edge(START, "a")
    sub.add_edge("a", END)
    root = StateGraph(S)
    root.add_node("fan", fan)
    root.add_node("sub", sub.compile())
    root.add_edge(START, "fan")
    root.add_edge("sub", END)
    return root.compile(checkpointer=MemorySaver())


def test_fanout_crosslayer_combined_map_resume() -> None:
    """**SC-024 增补 / 拍板 C-1**（E-36 母版 · T069②）：fan-out × 跨层组合
    —— `Send`→子图载体 ×2 · 各实例内部各中断 ⇒ 同一 map 逐实例逐任务路由。
    """
    g = _fanout_crosslayer_graph()
    cfg = {"configurable": {"thread_id": "xl-fanout-sub"}}
    result = g.invoke({"log": []}, cfg)
    assert "__interrupt__" in result
    items = list(result["__interrupt__"])
    assert len(items) == 2, f"两实例子图各中断一次 ⇒ 实际 {items!r}"
    assert len({item.id for item in items}) == 2, "两实例的中断 id 必须互不相同"
    id_a, id_b = items[0].id, items[1].id

    final = g.invoke(Command(resume={id_a: "V1", id_b: "V2"}), cfg)
    assert "__interrupt__" not in final, f"恢复后不得残留 ⇒ {final!r}"
    assert sorted(final["log"]) == ["a=V1", "a=V2"], (
        f"逐实例各拿各值 ⇒ 实际 {final['log']!r}"
    )
