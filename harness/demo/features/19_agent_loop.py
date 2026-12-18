#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 19 · Agent 工具循环（Agent Loop · 核心使用场景）证明脚本。

证明：用 StateGraph + MessagesState + add_messages + 条件边 + 工具节点搭出一个
零依赖的工具调用循环：模型节点产出 ``tool_calls`` → 条件边路由到 tools →
工具执行回填 ToolMessage → 回到模型直到给出最终答案；可挂 checkpointer 持久化。

用法：``python harness/demo/features/19_agent_loop.py``
"""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import END, START, MessagesState, RunConfig, StateGraph  # noqa: E402
from freegraph.persistence import MemorySaver  # noqa: E402


class Msg:
    """最小消息载体（鸭子协议：可读写 ``.id``；freegraph 不需要懂消息类型）。"""

    def __init__(
        self,
        role: str,
        content: str = "",
        *,
        tool_calls: tuple[dict[str, Any], ...] = (),
        tool_call_id: str | None = None,
        id: str | None = None,
    ) -> None:
        self.id = id or uuid.uuid4().hex
        self.role = role
        self.content = content
        self.tool_calls = tuple(tool_calls)
        self.tool_call_id = tool_call_id

    def __repr__(self) -> str:
        extra = f" tool_calls={len(self.tool_calls)}" if self.tool_calls else ""
        return f"Msg({self.role}: {self.content[:48]!r}{extra})"


# ── 工具注册表（零依赖：普通函数）─────────────────────────────────────────


def _tool_add(args: dict[str, Any]) -> Any:
    return args["a"] + args["b"]


def _tool_mul(args: dict[str, Any]) -> Any:
    return args["a"] * args["b"]


TOOLS = {
    "add": {"fn": _tool_add, "description": "a + b"},
    "mul": {"fn": _tool_mul, "description": "a * b"},
}


def main() -> int:
    rep = FeatureReport(
        "19-agent-loop",
        "Agent 工具循环（MessagesState + 条件边 + 工具节点）",
        "图框架的经典用法：模型节点按需发出 tool_calls，条件边路由到工具节点执行，"
        "工具结果以 ToolMessage 回填并回到模型，直到模型给出最终答案——"
        "全程可流式观察、可挂 checkpointer 断点续跑。",
        script="harness/demo/features/19_agent_loop.py",
        docs="19_agent_loop.md",
    )

    llm_turns: list[int] = []
    tool_log: list[str] = []

    def fake_llm(state: MessagesState) -> dict:
        """脚本化「模型」：按消息历史决定发工具调用还是给最终答案（无状态 · 可重放）。"""
        messages = state["messages"]
        by_call_id = {
            getattr(m, "tool_call_id", None): m.content
            for m in messages
            if getattr(m, "tool_call_id", None)
        }
        if "call_add" not in by_call_id:
            call = {"name": "add", "args": {"a": 3, "b": 4}, "id": "call_add"}
            return {"messages": [Msg("assistant", "", tool_calls=(call,))]}
        if "call_mul" not in by_call_id:
            call = {"name": "mul", "args": {"a": int(by_call_id["call_add"]), "b": 6}, "id": "call_mul"}
            return {"messages": [Msg("assistant", "", tool_calls=(call,))]}
        answer = int(by_call_id["call_mul"])
        return {"messages": [Msg("assistant", f"The answer is {answer}.")]}

    def tools_node(state: MessagesState) -> dict:
        """执行最后一条 assistant 消息里的全部 tool_calls，回填 ToolMessage。"""
        last = state["messages"][-1]
        out = []
        for call in getattr(last, "tool_calls", ()):
            name = call["name"]
            if name not in TOOLS:
                content = json.dumps({"error": f"unknown tool {name}"})
            else:
                result = TOOLS[name]["fn"](call["args"])
                tool_log.append(f"{name}({call['args']}) -> {result}")
                content = json.dumps(result)
            out.append(Msg("tool", content, tool_call_id=call["id"]))
        return {"messages": out}

    def route_after_llm(state: MessagesState) -> str:
        last = state["messages"][-1]
        return "tools" if getattr(last, "tool_calls", ()) else END

    builder = StateGraph(MessagesState)
    builder.add_node("llm", fake_llm)
    builder.add_node("tools", tools_node)
    builder.add_edge(START, "llm")
    builder.add_conditional_edges("llm", route_after_llm, {"tools": "tools", END: END})
    builder.add_edge("tools", "llm")
    saver = MemorySaver()
    app = builder.compile(checkpointer=saver)

    # ── 1. 运行工具循环（invoke 持久化 + stream 观察）─────────────────────
    rep.section("1. 运行 agent 工具循环（流式观察每一轮）")
    cfg = RunConfig(thread_id="agent-1")
    input_state = {"messages": [Msg("user", "What is (3 + 4) * 6?")]}
    app.invoke(input_state, cfg)     # invoke 路径：执行 + 落 checkpointer
    first_turn_tool_log = list(tool_log)
    round_events = []
    for event in app.stream(input_state, RunConfig(thread_id="agent-stream"), stream_mode="updates"):
        for node_name, payload in event["payload"].items():
            if node_name == "__interrupt__":
                continue
            msgs = payload.get("messages", [])
            round_events.append([node_name, str(msgs[0]) if msgs else "-"])
    rep.table(["轮次", "节点", "产出"], [
        [str(i + 1), node, produced] for i, (node, produced) in enumerate(round_events)
    ], "stream(updates) 观察到的循环轮次")
    rep.check("循环共 5 步：llm → tools → llm → tools → llm",
              [e[0] for e in round_events] == ["llm", "tools", "llm", "tools", "llm"],
              str([e[0] for e in round_events]))
    rep.note("同一循环可用 invoke（落 checkpointer）或 stream（逐轮观察）驱动；"
             "两者共享同一张图与节点函数。")

    # ── 2. 最终状态与消息轨迹 ─────────────────────────────────────────────
    rep.section("2. 最终状态：消息轨迹（user → assistant/tool → … → final answer）")
    snap = app.get_state(cfg)
    final_messages = snap.values["messages"]
    trace = [
        [m.role, m.content if m.content else f"<tool_calls: {[c['name'] for c in m.tool_calls]}>",
         str(getattr(m, "tool_call_id", None) or "-")]
        for m in final_messages
    ]
    rep.table(["role", "content", "tool_call_id"], trace, "消息轨迹")
    rep.check("最终消息为模型答案 'The answer is 42.'",
              final_messages[-1].role == "assistant" and final_messages[-1].content == "The answer is 42.",
              str(final_messages[-1]))
    rep.check("工具按序执行 add(3,4) → mul(7,6)",
              first_turn_tool_log == ["add({'a': 3, 'b': 4}) -> 7", "mul({'a': 7, 'b': 6}) -> 42"],
              str(first_turn_tool_log))

    # ── 3. 流式事件面：updates 之外的 values / tasks 也可以观察 ────────────
    rep.section("3. 其他 stream_mode 观察同一循环（values / debug）")
    values = list(app.stream(input_state, RunConfig(thread_id="agent-2"), stream_mode="values"))
    debug_events = list(app.stream(input_state, RunConfig(thread_id="agent-3"), stream_mode="debug"))
    rep.check("values 档产出完整状态快照（条数 ≥ 5）", len(values) >= 5, str(len(values)))
    types = sorted({e["payload"].get("type", "?") for e in debug_events})
    rep.check("debug 档可观察 task / task_result 等内部事件", "task_result" in types, str(types))
    rep.table(["stream_mode", "事件数", "用途"],
              [["updates", str(len(round_events)), "每节点写入（最常用）"],
               ["values", str(len(values)), "每轮完整状态快照"],
               ["debug", str(len(debug_events)), "任务级内部事件"]], "流式模式对比")

    # ── 4. 持久化与多轮会话 ──────────────────────────────────────────────
    rep.section("4. Checkpointer：会话持久化（同一 thread_id 可继续追问）")
    snap2 = app.get_state(RunConfig(thread_id="agent-1"))
    rep.check("get_state 可回放会话完整消息轨迹（6 条消息：user + 两次调用/结果 + 最终答案）",
              snap2 is not None and len(snap2.values["messages"]) == 6,
              str(len(snap2.values["messages"]) if snap2 else None))
    rep.note("挂上 checkpointer 后，同 thread_id 的下一轮 invoke 可直接带入历史消息继续对话；"
             "失败时也可用 get_state_history / update_state 做时间旅行。")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
