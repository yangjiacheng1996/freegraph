# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B9F1 增量 · US-A —— `Command.PARENT` claim/delivery 主体 + 根语境冒泡（T049）。

**判据权威**：spec 增量节 FR-024 / FR-030 · 契约 §11 I-15 / I-16 ·
裁定 28 / 29（2026-12-15 发起者拍板）· F1 裁定更新（实现轮探针订正：
`graph=<任意非 PARENT 字符串>` ⇒ 跟随上游忽略槽位 · 图内生效）。

**TDD 纪律**：本文件先写 · MUST 先失败（红）—— 实现 = T050（统一抬升）
+ T051（认领钩子 + `_retry.py` 直通分支）。上游锚点（`langgraph 1.2.11` ·
2026-12-15 重核）：`pregel/_retry.py:618-632`（认领）· `graph/state.py:1761-1762`
（raise）· 探针 P1 / P2 / P6 / P10（spec 增量节 §1）。
"""

from __future__ import annotations

import operator
from typing import Annotated, Any

import pytest
from typing_extensions import TypedDict

from freegraph.contracts import ParentCommand, RetryPolicy
from freegraph.graph import END, START, Command, StateGraph


class S(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _two_layer(child_node: Any) -> Any:
    """START → child（子图）→ after → END 的父图（P1 探针同构）。"""
    sub = StateGraph(S)
    sub.add_node("cn", child_node)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_node("after", lambda s: {"log": ["after"]})
    par.add_edge(START, "child")
    par.add_edge("child", "after")
    par.add_edge("after", END)
    return par.compile()


# ── ① 投递主体：update 投递父图（父图通道语义归约 · P1 对位）──────────────


def test_delivery_update_reaches_parent_state() -> None:
    """FR-024 / SC-026：子图节点 `Command(graph=PARENT, update=...)` ⇒
    父终态含投递值（归约型通道按**父图**归约器合并）· 父图继续（投递 ≠ 中断）。"""

    def child_cmd(state: S) -> Command:
        return Command(
            graph=Command.PARENT, update={"x": 99, "log": ["from-child"]}
        )

    out = _two_layer(child_cmd).invoke({"x": 0, "log": []})
    assert out["x"] == 99
    assert "from-child" in out["log"]
    assert "after" in out["log"]


# ── ② goto 作用于父图（父节点下一轮被触发 · P2 对位）──────────────────────


def test_delivery_goto_triggers_parent_node() -> None:
    """FR-024：投递命令的 `goto` ⇒ 作用于**父图**（pn 被触发 · 与图内
    `goto` 同款「下一轮」口径）。上游 P2 同构（child 无静态边 · 仅投递边）。"""
    seen: list[str] = []

    def child_goto(state: S) -> Command:
        return Command(
            graph=Command.PARENT, goto="pn", update={"log": ["goto-child"]}
        )

    sub = StateGraph(S)
    sub.add_node("cn", child_goto)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_node(
        "pn", lambda s: (seen.append("pn"), {"log": ["pn-run"]})[1]
    )
    par.add_edge(START, "child")
    par.add_edge("pn", END)
    out = par.compile().invoke({"x": 0, "log": []})
    assert seen == ["pn"]
    assert "goto-child" in out["log"]
    assert "pn-run" in out["log"]


# ── ③ 三层嵌套 = 单跳逐层合成（孙子图只投直接父图 · P6 对位）──────────────


def test_three_level_nesting_single_hop() -> None:
    """FR-024 / SC-026：孙子图 PARENT ⇒ 触发**中层**节点（单跳）·
    「直达顶层」现象 == 0（mspy 是中层节点 · 顶层无此节点 ⇒ 远程跳转
    物理不可能）。上游 P6c 同构。"""
    seen: list[str] = []

    def gc_goto(state: S) -> Command:
        return Command(
            graph=Command.PARENT, goto="mspy", update={"log": ["gc-goto"]}
        )

    gc = StateGraph(S)
    gc.add_node("gcn", gc_goto)
    gc.add_edge(START, "gcn")
    gc.add_edge("gcn", END)

    mid = StateGraph(S)
    mid.add_node("gchild", gc.compile())
    mid.add_node(
        "mspy", lambda s: (seen.append("mspy"), {"log": ["mspy-run"]})[1]
    )
    mid.add_edge(START, "gchild")
    mid.add_edge("mspy", END)

    top = StateGraph(S)
    top.add_node("mchild", mid.compile())
    top.add_edge(START, "mchild")
    top.add_edge("mchild", END)

    out = top.compile().invoke({"x": 0, "log": []})
    assert seen == ["mspy"]
    assert "gc-goto" in out["log"]
    assert "mspy-run" in out["log"]


# ── ④ 根语境 ⇒ ParentCommand 冒泡至调用方（X-5 · 裁定 29 · P10 对位）──────


def test_root_context_raises_parent_command_to_caller() -> None:
    """FR-030 / SC-030：根图节点返回 `Command(graph=PARENT)` ⇒
    `ParentCommand`（`args[0]` = 原 `Command`）；`NotImplementedError`
    出现次数 == 0（V-14 根分支退役 · X-5）。"""
    par = StateGraph(S)
    par.add_node(
        "r", lambda s: Command(graph=Command.PARENT, update={"log": ["x"]})
    )
    par.add_edge(START, "r")
    par.add_edge("r", END)

    with pytest.raises(ParentCommand) as excinfo:
        par.compile().invoke({"x": 0, "log": []})
    carried = excinfo.value.command
    assert isinstance(carried, Command)
    assert carried.graph == Command.PARENT
    assert not isinstance(excinfo.value, NotImplementedError)


# ── ⑤⑥ graph=<任意非 PARENT 字符串> ⇒ 跟随上游：忽略槽位 · 图内生效 ────────


def test_arbitrary_graph_string_ignored_in_graph() -> None:
    """⑤ F1 裁定更新（实现轮探针订正）：上游只检查 PARENT 哨兵
    （`graph/state.py:1761`）⇒ 任意图值被忽略 · goto/update 照常**图内**
    生效 · 不抛错。"""
    seen: list[str] = []

    def a_node(state: S) -> Command:
        return Command(graph="foo", goto="b", update={"log": ["a-cmd"]})

    par = StateGraph(S)
    par.add_node("a", a_node)
    par.add_node(
        "b", lambda s: (seen.append("b"), {"log": ["b-run"]})[1]
    )
    par.add_edge(START, "a")
    par.add_edge("b", END)
    out = par.compile().invoke({"x": 0, "log": []})
    assert seen == ["b"]
    assert "a-cmd" in out["log"]
    assert "b-run" in out["log"]


def test_arbitrary_graph_string_ignored_in_subgraph() -> None:
    """⑥ 子图语境内同样**图内生效**（不抛错 · 不投递 · 上游 P 探针②同构）。"""

    def cn(state: S) -> Command:
        return Command(graph="foo", update={"log": ["in-child"]})

    sub = StateGraph(S)
    sub.add_node("cn", cn)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    out = par.compile().invoke({"x": 0, "log": []})
    assert "in-child" in out["log"]


# ── ⑦ ParentCommand 不消耗重试尝试（G2 · `_retry.py` 直通分支）────────────


def test_parent_command_not_retried_with_retry_policy() -> None:
    """G2：带 `retry_policy` 的节点返回 `Command(graph=PARENT)` ⇒ 异常
    **不被重试**（attempt 数 == 1）—— 上游同款：认领先于重试
    （`_retry.py:32` docstring 登记的缺口 = 本项兑现）。"""
    calls: list[int] = []

    def r_node(state: S) -> Command:
        calls.append(1)
        return Command(graph=Command.PARENT, update={"log": ["x"]})

    par = StateGraph(S)
    par.add_node(
        "r",
        r_node,
        retry_policy=RetryPolicy(
            initial_interval=0.0,
            backoff_factor=1.0,
            max_attempts=3,
            jitter=False,
            retry_on=(Exception,),
        ),
    )
    par.add_edge(START, "r")
    par.add_edge("r", END)

    with pytest.raises(ParentCommand):
        par.compile().invoke({"x": 0, "log": []})
    assert len(calls) == 1

# ── ⑧ 认领合成边界（T064 覆盖率补全 · 2026-12-15）────────────────────────


def test_claimed_command_tuple_update_form() -> None:
    """认领合成的 2-tuple update 形态（与图内 FR-010 同形）⇒ 照常投递。"""

    def child_tuple(state: S) -> Command:
        return Command(graph=Command.PARENT, update=[("log", ["tup-form"])])

    out = _two_layer(child_tuple).invoke({"x": 0, "log": []})
    assert "tup-form" in out["log"]


def test_claimed_command_invalid_update_form_raises_v11() -> None:
    """认领命令的非法 update 形态 ⇒ ``TypeError``（V-11 同形 · 认领处失败）。"""

    def child_bad(state: S) -> Command:
        return Command(graph=Command.PARENT, update=123)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="V-11"):
        _two_layer(child_bad).invoke({"x": 0, "log": []})


def test_claimed_command_goto_only_no_update() -> None:
    """认领命令**无 update**（仅 goto）⇒ ``update is None`` 分支（T064 覆盖率
    补全 · 上游 P2 母版的纯 goto 形态）。"""
    seen: list[str] = []

    def child_goto_only(state: S) -> Command:
        return Command(graph=Command.PARENT, goto="pn")

    sub = StateGraph(S)
    sub.add_node("cn", child_goto_only)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_node("pn", lambda s: (seen.append("pn"), {"log": ["pn-run"]})[1])
    par.add_edge(START, "child")
    par.add_edge("pn", END)
    par.compile().invoke({"x": 0, "log": []})
    assert seen == ["pn"]
