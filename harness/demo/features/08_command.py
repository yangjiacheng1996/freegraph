#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 08 · Command 原语（update / goto / 命令列表）证明脚本。

证明：节点返回 ``Command(update=..., goto=...)`` 同时改写状态并动态路由；
可返回命令列表；``update`` 经 reducer 归约；非法 goto 目标显式失败（更严）。

用法：``python harness/demo/features/08_command.py``
"""

from __future__ import annotations

import operator
import sys
from pathlib import Path
from typing import Annotated, TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import END, START, Command, StateGraph  # noqa: E402


class S(TypedDict):
    value: int
    log: Annotated[list[str], operator.add]


def main() -> int:
    rep = FeatureReport(
        "08-command",
        "Command 原语（update + goto + 命令列表）",
        "节点以返回值表达「写状态 + 决定下一步」：Command(update=..., goto=...) "
        "同时完成归约与动态路由；支持返回命令列表；非法目标显式失败。",
        script="harness/demo/features/08_command.py",
        docs="08_command.md",
    )

    # ── 1. Command(update=, goto=)：更新 + 路由一步完成 ───────────────────
    rep.section("1. Command(update=..., goto=...) 同时更新状态与路由")

    def triage(state: S) -> Command:
        if state["value"] >= 10:
            return Command(update={"log": ["route:big"]}, goto="big")
        return Command(update={"log": ["route:small"]}, goto="small")

    def big(state: S) -> dict:
        return {"value": state["value"] * 2, "log": ["big"]}

    def small(state: S) -> dict:
        return {"value": state["value"] + 1, "log": ["small"]}

    b = StateGraph(S)
    b.add_node("triage", triage)
    b.add_node("big", big)
    b.add_node("small", small)
    b.add_edge(START, "triage")
    b.add_edge("big", END)
    b.add_edge("small", END)
    app = b.compile()

    out_small = app.invoke({"value": 3, "log": []})
    out_big = app.invoke({"value": 20, "log": []})
    rep.check("goto='small' 分支被选中（3 → 4 · log 含 route:small + small）",
              out_small["value"] == 4 and out_small["log"] == ["route:small", "small"], str(out_small))
    rep.check("goto='big' 分支被选中（20 → 40 · log 含 route:big + big）",
              out_big["value"] == 40 and out_big["log"] == ["route:big", "big"], str(out_big))
    rep.table(["输入 value", "路径", "最终 value"],
              [["3", str(out_small["log"]), str(out_small["value"])],
               ["20", str(out_big["log"]), str(out_big["value"])]], "Command 路由")

    # ── 2. update 走 reducer（与普通返回值同一合并路径）───────────────────
    rep.section("2. Command.update 与普通返回值共用同一条归约路径")

    def emit_both(state: S) -> Command:
        return Command(update={"log": ["from-command"], "value": state["value"] + 5})

    def emit_plain(state: S) -> dict:
        return {"log": ["from-plain"]}

    b2 = StateGraph(S)
    b2.add_node("cmd", emit_both)
    b2.add_node("plain", emit_plain)
    b2.add_edge(START, "cmd")
    b2.add_edge("cmd", "plain")
    b2.add_edge("plain", END)
    out2 = b2.compile().invoke({"value": 0, "log": ["start"]})
    rep.check("Command.update 的 log 与普通节点写入一起被 reducer 累加",
              out2["log"] == ["start", "from-command", "from-plain"], str(out2))
    rep.check("Command.update 的普通字段 value 生效（0 → 5）", out2["value"] == 5, str(out2))

    # ── 3. 命令列表：一次返回多条 Command ─────────────────────────────────
    rep.section("3. 命令列表（一次返回多条 Command）")

    def multi(state: S) -> list[Command]:
        return [
            Command(update={"log": ["c1"]}, goto="branch_a"),
            Command(update={"log": ["c2"]}, goto="branch_b"),
        ]

    def branch_a(state: S) -> dict:
        return {"log": ["a"], "value": state["value"] + 1}

    def branch_b(state: S) -> dict:
        return {"log": ["b"], "value": state["value"] + 10}

    # 两支并行写同一普通字段会冲突 ⇒ 这里 value 用 reducer（累加）演示并行合并
    class P(TypedDict):
        value: Annotated[int, operator.add]
        log: Annotated[list[str], operator.add]

    def multi_p(state: P) -> list[Command]:
        return [
            Command(update={"log": ["c1"]}, goto="branch_a"),
            Command(update={"log": ["c2"]}, goto="branch_b"),
        ]

    def branch_a_p(state: P) -> dict:
        return {"log": ["a"], "value": 1}

    def branch_b_p(state: P) -> dict:
        return {"log": ["b"], "value": 10}

    b3 = StateGraph(P)
    b3.add_node("multi", multi_p)
    b3.add_node("branch_a", branch_a_p)
    b3.add_node("branch_b", branch_b_p)
    b3.add_edge(START, "multi")
    b3.add_edge("branch_a", END)
    b3.add_edge("branch_b", END)
    out3 = b3.compile().invoke({"value": 0, "log": []})
    rep.check("两条 Command 各自 goto 一个分支，同轮并行执行并归约",
              sorted(out3["log"]) == ["a", "b", "c1", "c2"] and out3["value"] == 11, str(out3))
    rep.table(["最终 log", "最终 value"],
              [[str(out3["log"]), str(out3["value"])]], "命令列表结果")

    # ── 4. 仅 update（不指定 goto）：顺序走到静态边 ───────────────────────
    rep.section("4. Command(goto=()) 只更新不路由：按静态边继续")

    def only_update(state: S) -> Command:
        return Command(update={"log": ["only-update"]})

    def after(state: S) -> dict:
        return {"log": ["after"]}

    b4 = StateGraph(S)
    b4.add_node("u", only_update)
    b4.add_node("after", after)
    b4.add_edge(START, "u")
    b4.add_edge("u", "after")
    b4.add_edge("after", END)
    out4 = b4.compile().invoke({"value": 0, "log": []})
    rep.check("Command() 缺省 goto=() ⇒ 走静态边到 after",
              out4["log"] == ["only-update", "after"], str(out4))

    # ── 5. 非法 goto 目标 ⇒ 显式失败（更严）────────────────────────────────
    rep.section("5. 非法 goto 目标 ⇒ 显式失败（更严 · X-06）")
    b5 = StateGraph(S)
    b5.add_node("bad", lambda s: Command(update={"log": ["x"]}, goto="ghost"))
    b5.add_edge(START, "bad")
    b5.add_edge("bad", END)
    try:
        b5.compile().invoke({"value": 0, "log": []})
        rep.check("goto 未知目标 ⇒ 显式失败", False, "未抛异常")
    except Exception as exc:  # noqa: BLE001
        rep.check("goto 未知目标 ⇒ 显式失败", True)
        rep.note(f"异常类型：{type(exc).__name__} · 消息：{exc}")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
