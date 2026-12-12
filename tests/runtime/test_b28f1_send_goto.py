# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B28F1 · **Send / Command 直触发**（T015 · US3 · I-4 / I-5 · R-2）。

上游判别探针（research §8 · langgraph 1.2.11 · 2026-12-12）：

* **P2**：``Send(d)`` 指向 defer 节点 ⇒ **立即**触发（d 先于并行分支）；
* **P3**：``Command(goto=d)`` ⇒ **被静默门推迟**（判别拓扑事件序
  ``[b1, r, b2, d]`` —— d 在全部常规分支完成后才执行）；
* **E4**：Send + 普通边同指 d ⇒ 共执行 **2 次**（各触发源独立计数）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import operator
from typing import Annotated

from typing_extensions import TypedDict

from freegraph.graph import START, Command, Send, StateGraph


class State(TypedDict):
    log: Annotated[list, operator.add]


def _mk(name: str):
    def fn(state: dict) -> dict:
        return {"log": [name]}

    return fn


# ── I-4 · Send 直触发（立即 · 独立计数）──────────────────────────────


def test_send_to_defer_node_invokes_it() -> None:
    """I-4 半句 ① · ``Send(d)`` 指向 defer 节点 ⇒ 照常单独触发（E2）。"""
    b = StateGraph(State)
    b.add_node("d", _mk("d"), defer=True)
    b.add_conditional_edges(START, lambda s: [Send("d", {"log": ["payload"]})], ["d"])
    r = b.compile().invoke({"log": []})
    assert r["log"].count("d") == 1, r["log"]


def test_send_plus_edge_defer_runs_twice() -> None:
    """I-4 半句 ② · E4 · Send + 普通边同指 d ⇒ 共执行 **2 次**。

    fanout 不消费触发源版本 ⇒ 静默门对普通边**再放行一次**（独立计数）。
    """
    b = StateGraph(State)
    b.add_node("a", _mk("a"))
    b.add_node("d", _mk("d"), defer=True)
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    b.add_conditional_edges(START, lambda s: [Send("d", {"log": ["send"]})], ["d"])
    r = b.compile().invoke({"log": []})
    assert r["log"].count("d") == 2, r["log"]


def test_multiple_sends_to_defer_each_invoke() -> None:
    """I-4 半句 ③ · 多 Send 同指 d ⇒ 各执行（fanout N 次口径不受门控影响）。"""
    b = StateGraph(State)
    b.add_node("d", _mk("d"), defer=True)
    b.add_conditional_edges(
        START,
        lambda s: [Send("d", {"log": ["s1"]}), Send("d", {"log": ["s2"]})],
        ["d"],
    )
    r = b.compile().invoke({"log": []})
    assert r["log"].count("d") == 2, r["log"]


# ── I-5 · Command(goto) 被静默门推迟（P3 判别）───────────────────────


def test_goto_defer_node_is_postponed_to_quiet() -> None:
    """I-5 · ``Command(goto=d)`` ⇒ d 在**全部常规分支完成后**执行（P3）。

    拓扑：START→r(goto d) + START→b1→b2 · d defer。
    判别判词：``log.index("d") > log.index("b2")``（d 最后）。
    """
    b = StateGraph(State)
    b.add_node("r", lambda s: Command(goto="d", update={"log": ["r"]}), destinations=("d",))
    b.add_node("b1", _mk("b1"))
    b.add_node("b2", _mk("b2"))
    b.add_node("d", _mk("d"), defer=True)
    b.add_edge(START, "r")
    b.add_edge(START, "b1")
    b.add_edge("b1", "b2")
    r = b.compile().invoke({"log": []})
    assert r["log"].count("d") == 1, r["log"]
    assert r["log"].index("d") > r["log"].index("b2"), r["log"]


def test_goto_defer_without_other_branch_runs_at_quiet() -> None:
    """I-5 对偶 · 无并行分支时 goto-defer 亦经静默门执行恰好一次（E10 原拓扑）。"""
    b = StateGraph(State)
    b.add_node("r", lambda s: Command(goto="d", update={"log": ["r"]}), destinations=("d",))
    b.add_node("d", _mk("d"), defer=True)
    b.add_edge(START, "r")
    r = b.compile().invoke({"log": []})
    assert r["log"].count("d") == 1, r["log"]
