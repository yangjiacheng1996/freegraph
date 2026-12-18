#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 02 · 状态与归约器（Schema / Reducer / MessagesState）证明脚本。

证明：TypedDict / dataclass / 鸭子 pydantic 类三种 schema 形态；``Annotated``
二元 reducer 与默认覆盖语义；``MessagesState`` / ``add_messages``；稀疏返回值。

用法：``python harness/demo/features/02_state_reducers.py``
"""

from __future__ import annotations

import operator
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import (  # noqa: E402
    END,
    START,
    MessagesState,
    StateGraph,
    add_messages,
)
from freegraph.contracts import RemoveMessage, REMOVE_ALL_MESSAGES  # noqa: E402


class _PydanticLike:
    """纯鸭子 pydantic 风格 schema（零依赖：任何带 __annotations__ 的类均可）。"""

    topic: str
    done: bool


class _Msg:
    """最小消息载体（鸭子协议：只要求可读写 ``.id``；freegraph 不需要懂消息类型）。"""

    def __init__(self, id: str | None, role: str, content: str) -> None:
        self.id = id
        self.role = role
        self.content = content

    def __repr__(self) -> str:
        return f"Msg({self.id!r}, {self.role!r}, {self.content!r})"


@dataclass
class DataclassState:
    x: int
    y: int


def main() -> int:
    rep = FeatureReport(
        "02-state-reducers",
        "状态与归约器（Schema / Reducer / MessagesState）",
        "用 schema 声明图状态：TypedDict / dataclass / 鸭子类；字段带 Annotated "
        "reducer 时做二元归约，否则覆盖；内置 MessagesState + add_messages 按 id 消息归约。",
        script="harness/demo/features/02_state_reducers.py",
        docs="02_state_reducers.md",
    )

    # ── 1. 归约 vs 覆盖 ───────────────────────────────────────────────────
    rep.section("1. Annotated reducer 归约 vs 普通字段覆盖")

    class Acc(TypedDict):
        log: Annotated[list[str], operator.add]
        total: int

    def step_one(state: Acc) -> dict:
        return {"log": ["one"], "total": 1}

    def step_two(state: Acc) -> dict:
        return {"log": ["two"], "total": 2}

    b = StateGraph(Acc)
    b.add_node("one", step_one)
    b.add_node("two", step_two)
    b.add_edge(START, "one")
    b.add_edge("one", "two")
    b.add_edge("two", END)
    out = b.compile().invoke({"log": ["init"], "total": 0})
    rep.check("reducer 字段累加（['init','one','two']）", out["log"] == ["init", "one", "two"], str(out))
    rep.check("普通字段后写覆盖（total=2）", out["total"] == 2, str(out))
    rep.table(["字段", "类型", "语义", "最终值"], [
        ["log", "Annotated[list, operator.add]", "reducer 归约", str(out["log"])],
        ["total", "int", "覆盖", str(out["total"])],
    ])

    # ── 2. MessagesState + add_messages ───────────────────────────────────
    rep.section("2. MessagesState 与 add_messages（按 id 归约 / 替换 / 删除）")

    class Chat(TypedDict):
        messages: Annotated[list, add_messages]
        count: int

    def greet(state: MessagesState) -> dict:
        return {"messages": [_Msg("m2", "assistant", "hi!")]}

    def revise(state: MessagesState) -> dict:
        # 同 id 替换 m2 的内容
        return {"messages": [_Msg("m2", "assistant", "hi! (revised)")]}

    mb = StateGraph(MessagesState)
    mb.add_node("greet", greet)
    mb.add_node("revise", revise)
    mb.add_edge(START, "greet")
    mb.add_edge("greet", "revise")
    mb.add_edge("revise", END)
    initial = {"messages": [_Msg("m1", "user", "hello")]}
    out_m = mb.compile().invoke(initial)
    contents = [(m.id, m.content) for m in out_m["messages"]]
    rep.check("追加新 id 消息（m2 出现）", ("m2", "hi! (revised)") in contents, str(contents))
    rep.check("同 id 消息原地替换（仍只有一条 m2）",
              sum(1 for m in out_m["messages"] if m.id == "m2") == 1)
    rep.table(["message id", "content"], [[str(i), str(c)] for i, c in contents], "最终 messages")

    # RemoveMessage / REMOVE_ALL_MESSAGES
    class M(TypedDict):
        messages: Annotated[list, add_messages]

    def drop_all(state: M) -> dict:
        return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)]}

    rb = StateGraph(M)
    rb.add_node("drop", drop_all)
    rb.add_edge(START, "drop")
    rb.add_edge("drop", END)
    out_r = rb.compile().invoke({"messages": [_Msg("a", "user", "x")]})
    rep.check("RemoveMessage(REMOVE_ALL_MESSAGES) 清空消息列表", out_r["messages"] == [], str(out_r))

    # ── 3. dataclass schema 与鸭子 schema ─────────────────────────────────
    rep.section("3. 非 TypedDict schema（dataclass + 鸭子类）")

    db = StateGraph(DataclassState)
    db.add_node("bump", lambda s: {"x": s.x + 1, "y": s.y + 10})
    db.add_edge(START, "bump")
    db.add_edge("bump", END)
    out_d = db.compile().invoke({"x": 1, "y": 2})
    rep.check("dataclass schema 被接受并归约（节点收 DataclassState 实例）",
              out_d == {"x": 2, "y": 12}, str(out_d))

    pb = StateGraph(_PydanticLike)
    pb.add_node("set", lambda s: {"topic": "runtime", "done": True})
    pb.add_edge(START, "set")
    pb.add_edge("set", END)
    out_p = pb.compile().invoke({"topic": "init", "done": False})
    rep.check("鸭子类 schema（带 __annotations__、零 pydantic 依赖）被接受",
              out_p == {"topic": "runtime", "done": True}, str(out_p))
    rep.note("freegraph 不以 isinstance(..., BaseModel) 判定：纯鸭子判据，零第三方依赖。")

    # ── 4. 稀疏返回值 ─────────────────────────────────────────────────────
    rep.section("4. 稀疏返回值（只输出有值 key · 可安全回喂）")

    class Sparse(TypedDict):
        a: int
        b: int
        c: int

    sb = StateGraph(Sparse)
    sb.add_node("only_a", lambda s: {"a": 1})
    sb.add_edge(START, "only_a")
    sb.add_edge("only_a", END)
    out_s = sb.compile().invoke({"a": 0})
    rep.check("未写且未提供的字段不在返回值中（省略 b / c）", set(out_s) == {"a"}, str(out_s))
    rep.check("返回值可安全回喂（再次 invoke 不注入 None）",
              sb.compile().invoke(out_s) == {"a": 1})

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
