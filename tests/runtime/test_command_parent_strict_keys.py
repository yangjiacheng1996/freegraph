# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B9F1 增量 · US-D —— 跨图键过滤更严（T059/T060 · FR-029 · X-6 · 裁定 31）。

**判据权威**：spec 增量节 FR-029 · 契约 §11 I-21 · 裁定 31（发起者：「否则
用户以为程序跑着跑着卡住了，数据被卡没了」）。上游探针 P3/P3b：投递未知 key
= **完全静默**（零信号）⇒ freegraph **更严**（X-6 STRICTER 登记）。

**实现锚点（D-15 · 零新增校验代码）**：认领写入复用父图**既有合并路径**
（H-2 同一条）⇒ C6 校验（``InvalidUpdateError`` + ``invalid_keys``）天然适用。
"""

from __future__ import annotations

import operator
from typing import Annotated

import pytest
from typing_extensions import TypedDict

from freegraph.contracts import InvalidUpdateError
from freegraph.graph import END, START, Command, StateGraph


class S(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _delivery_graph(child_update: dict) -> object:
    def cn(state: S) -> Command:
        return Command(graph=Command.PARENT, update=child_update)

    sub = StateGraph(S)
    sub.add_node("cn", cn)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    return par.compile()


# ── T059：投递未知 key ⇒ InvalidUpdateError（零静默）────────────────────


def test_delivery_unknown_key_raises_invalid_update_error() -> None:
    """FR-029 / SC-028 / X-6：投递 update 含父图 schema 未知 key ⇒
    ``InvalidUpdateError``（``invalid_keys`` 全列）· MUST NOT 静默丢弃。"""
    compiled = _delivery_graph({"no_such_key": 1, "log": ["uk"]})
    with pytest.raises(InvalidUpdateError) as excinfo:
        compiled.invoke({"x": 0, "log": []})
    assert set(excinfo.value.invalid_keys) == {"no_such_key"}


def test_delivery_multiple_unknown_keys_all_listed() -> None:
    """FR-029：多个未知 key ⇒ ``invalid_keys`` 列出**全部**（C6 同形）。"""
    compiled = _delivery_graph({"bad_a": 1, "bad_b": 2, "log": ["uk"]})
    with pytest.raises(InvalidUpdateError) as excinfo:
        compiled.invoke({"x": 0, "log": []})
    assert set(excinfo.value.invalid_keys) == {"bad_a", "bad_b"}


# ── T060：图内路径逐字不变（SC-004 守卫）+ 复用同一路径（行为证据）────────


def test_in_graph_unknown_key_unchanged() -> None:
    """FR-029 末注 / H-2：图内路径（非投递）未知 key ⇒ ``InvalidUpdateError``
    判据**逐字不变**（SC-004 守卫）。"""

    def bad(state: S) -> dict:
        return {"no_such_key": 1}

    par = StateGraph(S)
    par.add_node("a", bad)
    par.add_edge(START, "a")
    par.add_edge("a", END)
    with pytest.raises(InvalidUpdateError) as excinfo:
        par.compile().invoke({"x": 0, "log": []})
    assert set(excinfo.value.invalid_keys) == {"no_such_key"}


def test_delivery_error_same_type_as_in_graph() -> None:
    """T060 结构核验（行为证据）：投递路径与图内路径的未知 key 失败信号
    **同型**（同一异常类 + 同一结构化字段）⇒ 复用同一条合并路径（D-15 ·
    「跨图另写一条合并」出现次数 == 0）。"""
    in_graph_error = None
    try:
        par = StateGraph(S)
        par.add_node("a", lambda s: {"no_such_key": 1})
        par.add_edge(START, "a")
        par.add_edge("a", END)
        par.compile().invoke({"x": 0, "log": []})
    except InvalidUpdateError as exc:
        in_graph_error = exc
    delivery_error = None
    try:
        _delivery_graph({"no_such_key": 1}).invoke({"x": 0, "log": []})
    except InvalidUpdateError as exc:
        delivery_error = exc
    assert in_graph_error is not None and delivery_error is not None
    assert type(in_graph_error) is type(delivery_error)
    assert in_graph_error.invalid_keys == delivery_error.invalid_keys