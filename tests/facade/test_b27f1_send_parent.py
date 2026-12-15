# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B27F1 · US6 Send 跨层载体 + Command.PARENT 载体通道测试（T034）。

**判据权威**：``contracts/subgraph-runtime-contract.md`` I-7 · spec US6 ·
Q1 = A 冻结裁定（载体级 · claim/delivery = 步 23 B9F1 · 根语境判词不翻转）。

⚠️ 上游对位母版（探针 2026-12-15 · D-13 判词依据）：
* 子图节点 ``Send(node="__parent__")`` ⇒ 上游 **warning + 忽略**（无认领
  路径）· freegraph = V-19 显式失败（既有更严基线 · DIFF 登记）；
* 子图节点 ``Command(graph=PARENT)`` ⇒ 上游**投递**父状态 · freegraph =
  ``ParentCommand`` 冒泡（**载体级** · 投递归 B9F1 · Q1 边界）；
* 根语境 node-return ``Command(PARENT)`` ⇒ 上游 ``ParentCommand`` 冒泡 ·
  freegraph = V-14 ``NotImplementedError``（已签判词不翻转）。

⚠️ **2026-12-15 B9F1 增量注记（拆分而不删）**：上述后两条母版已被本增量
**兑现/翻转** —— ① 子图语境 ``Command(graph=PARENT)`` ⇒ **claim/delivery
兑现**（投递父图 · 裁定 28 · D-13 升级值对拍）；② 根语境 ⇒ **裁定 29
（X-5）翻转**为 ``ParentCommand`` 冒泡（判词「类型不同、语义等价」升级为
「同类对齐」· R-10 追认阻断合入）。V-19 / V-20 / 保留名判词**保持**
（裁定 30 · 零翻转）。
"""

from __future__ import annotations

from typing import Annotated, Any

import operator
import pytest
from typing_extensions import TypedDict

from freegraph.contracts import ParentCommand
from freegraph.graph import END, START, Command, Send, StateGraph


class S(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _sn(state: S) -> S:
    return {"x": state["x"] + 1, "log": ["sn"]}


def _child():
    sub = StateGraph(S)
    sub.add_node("sn", _sn)
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)
    return sub.compile()


# ── ① Send → 子图节点（V-19 成员检查天然通过 · B11F1 契约零破）─────────


def test_send_to_subgraph_node() -> None:
    """FR-017：fan-out ``Send`` 以子图节点为目标 ⇒ 载体级执行（子图以
    Send.arg 为输入 · 终值经父键过滤合并 · B11F1 描述符契约零破）。"""
    par = StateGraph(S)
    par.add_node("a", lambda s: {"log": ["a"]})
    par.add_node("child", _child())

    def route(state: S) -> list:
        return [Send("child", {"x": 5, "log": ["sent"]})]

    par.add_conditional_edges("a", route, ["child"])
    par.add_edge(START, "a")
    par.add_edge("child", END)
    compiled = par.compile()

    out = compiled.invoke({"x": 0, "log": []})
    # 子图以 arg 为输入（x=5）⇒ sn +1 ⇒ x=6 · log 链完整
    assert out["x"] == 6
    assert "sn" in out["log"] and "sent" in out["log"]


# ── ② 子图节点 Command(graph=PARENT) ⇒ 投递父图（B9F1 增量兑现 · D-13 升级）──


def test_subgraph_command_parent_delivers_to_parent() -> None:
    """FR-018 → **B9F1 增量兑现**（裁定 28 · D-13 升级值对拍）：子图语境
    节点返回 ``Command(graph=PARENT, update=...)`` ⇒ ``update`` **投递父图**
    （父终态含投递值 · claim/delivery = 步 23 B9F1 · research D-11）。

    ⚠️ **2026-12-15 翻转记录（拆分而不删 · T047 实测清单 · R-11）**：原测试
    ``test_subgraph_command_parent_bubbles_carrier`` 断言**载体级冒泡**判词
    （``ParentCommand`` raise · **断言不含投递语义** · Q1 = A 边界）—— 本增量
    兑现 claim/delivery 后原判词**翻转**：父图 invoke 不再抛而投递成功。
    """
    def child_cmd(state: S) -> Command:
        return Command(graph=Command.PARENT, update={"log": ["from-child"]})

    sub = StateGraph(S)
    sub.add_node("cc", child_cmd)
    sub.add_edge(START, "cc")
    sub.add_edge("cc", END)

    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    compiled = par.compile()

    out = compiled.invoke({"x": 0, "log": []})
    # 投递兑现（上游 P1 探针母版对位）
    assert "from-child" in out["log"]


# ── ③ 根语境判词（V-14 已按 X-5 翻转 · V-20 保持）────────────────────────


def test_root_command_parent_raises_to_caller() -> None:
    """US6-3 / F-8 → **B9F1 增量裁定 29（X-5）翻转**：根语境节点返回
    ``Command(graph=PARENT)`` ⇒ **``ParentCommand`` 冒泡至调用方**（上游 P10
    对位 · ``args[0]`` = 原 ``Command``）。

    ⚠️ **2026-12-15 翻转记录（拆分而不删 · X-5 · R-10）**：原判词为
    ``NotImplementedError``（V-14 ·「已签判词一字不改 · 不翻转」）—— 发起者
    裁定 29（① 子图已交付后 ``NotImplementedError`` 是假信号；② v1.0 圆满
    定义③「可调用的钩子」⇒ 用户应用 = 调用方）⇒ 判词**升级为同类对齐**
    （不 catch 的用户照样显式失败 · ⊂ FreegraphError · 「显式失败优于静默」
    不破）。**替换不弱于原断言**（宪法 v1.11.0）。
    """
    par = StateGraph(S)
    par.add_node(
        "r",
        lambda s: Command(graph=Command.PARENT, update={"log": ["x"]}),
    )
    par.add_edge(START, "r")
    par.add_edge("r", END)

    with pytest.raises(ParentCommand) as excinfo:
        par.compile().invoke({"x": 0, "log": []})
    carried = excinfo.value.command
    assert isinstance(carried, Command)
    assert carried.graph == Command.PARENT


def test_root_send_parent_verdict_not_flipped() -> None:
    """US6-3 / F-8：根语境 ``Send(node="__parent__")`` ⇒ 仍
    ``NotImplementedError``（V-20 · 判词不翻转）。"""
    par = StateGraph(S)
    par.add_node(
        "rs",
        lambda s: Send(node=Command.PARENT, arg={"x": 1}),
    )
    par.add_edge(START, "rs")
    par.add_edge("rs", END)

    with pytest.raises(NotImplementedError, match="V-20"):
        par.compile().invoke({"x": 0, "log": []})


# ── ④ 子图语境 Send(__parent__) 通道存在（断言不含投递语义）────────────


def test_subgraph_send_parent_channel_exists() -> None:
    """R-6⑥ / Q1 边界守卫：子图语境 ``Send(node="__parent__")`` ⇒
    **V-20 blanket 拒绝不再触发**（通道存在 = 落入 V-19 未知目标显式
    失败 · freegraph 既有更严基线）；**断言不含投递语义**（投递 = B9F1）。"""
    def child_send(state: S) -> Send:
        return Send(node=Command.PARENT, arg={"x": state["x"]})

    sub = StateGraph(S)
    sub.add_node("cs", child_send)
    sub.add_edge(START, "cs")
    sub.add_edge("cs", END)

    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)

    with pytest.raises(ValueError, match="V-19") as excinfo:
        par.compile().invoke({"x": 0, "log": []})
    # V-20 不再触发（判词分界 = 本用例的核心断言）
    assert not isinstance(excinfo.value, NotImplementedError)


# ── ⑤ 两层 fan-out 叠加（Send 施于子图节点 + 子图内部再 fan-out）───────


def test_two_layer_fanout_stacking() -> None:
    """Edge Case：Send → 子图节点 + 子图内部节点再 Send ⇒ 两层 fan-out
    叠加行为实测钉死（内层 fan-out 在子 loop 内常规执行 · 终值逐层回传）。"""
    def cs(state: S) -> Send:
        return Send("cs2", {"x": state["x"] + 10, "log": ["inner-sent"]})

    def cs2(state: S) -> S:
        # 转发内层 Send 携带的 log + 自身标记（终值链完整可断言）
        return {"x": state["x"] + 1, "log": [*state["log"], "cs2"]}

    sub = StateGraph(S)
    sub.add_node("cs", cs)
    sub.add_node("cs2", cs2)
    sub.add_edge(START, "cs")
    # cs 的 Send 目标 = cs2（子 loop 内 fan-out）

    # 外层：Send 施于子图节点（输入 x=100）⇒ 子图 cs 收到 x=100 ⇒
    # 内层 Send x=110 ⇒ cs2 +1 ⇒ x=111
    par2 = StateGraph(S)
    par2.add_node("a", lambda s: {"log": ["a"]})
    par2.add_node("child", sub.compile())
    par2.add_conditional_edges(
        "a", lambda s: [Send("child", {"x": 100, "log": ["outer-sent"]})],
        ["child"],
    )
    par2.add_edge(START, "a")
    par2.add_edge("child", END)

    out = par2.compile().invoke({"x": 0, "log": []})
    assert out["x"] == 111
    assert "outer-sent" in out["log"]
    assert "inner-sent" in out["log"]
    assert "cs2" in out["log"]
