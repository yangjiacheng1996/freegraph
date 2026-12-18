#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
# 凭据通过环境变量 VERIFY_API_KEY 注入；本文件不包含任何硬编码凭据。
"""DeepSeek OpenAI-compatible 端点的 target.py 同款 agent 循环验证。

运行：.venv/bin/python harness/verification/B25F1/verify_deepseek.py

不修改 harness/demo/target.py；用同样的 SystemMessage / 工具循环 / 条件边形状，
只把模型替换为 DeepSeek 的 OpenAI-compatible HTTP 模型。
"""

from __future__ import annotations

import json
import operator
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Annotated, Any, TypedDict

BASE_URL = os.environ.get("VERIFY_BASE_URL", 'https://api.deepseek.com/v1')
API_KEY = os.environ.get("VERIFY_API_KEY", "")
if not API_KEY:
    raise SystemExit("请通过环境变量 VERIFY_API_KEY 提供 DeepSeek 凭据（本脚本不内置任何凭据）")
MODEL = os.environ.get("VERIFY_MODEL", 'deepseek-v4-flash')

REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from freegraph.graph import END, START, StateGraph
from langchain.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain.tools import tool
from langchain_core.utils.function_calling import convert_to_openai_tool


@tool
def multiply(a: int, b: int) -> int:
    """Multiply `a` and `b`."""
    return a * b


@tool
def add(a: int, b: int) -> int:
    """Adds `a` and `b`."""
    return a + b


@tool
def divide(a: int, b: int) -> float:
    """Divide `a` and `b`."""
    return a / b


TOOLS = [add, multiply, divide]
TOOLS_BY_NAME = {item.name: item for item in TOOLS}


def _to_openai(message: Any) -> dict[str, Any]:
    name = type(message).__name__
    if name == "SystemMessage":
        return {"role": "system", "content": message.content}
    if name == "HumanMessage":
        return {"role": "user", "content": message.content}
    if name == "ToolMessage":
        return {
            "role": "tool",
            "tool_call_id": message.tool_call_id,
            "content": str(message.content),
        }
    if name == "AIMessage":
        tool_calls = list(getattr(message, "tool_calls", []) or [])
        if not tool_calls:
            return {"role": "assistant", "content": message.content or ""}
        return {
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [
                {
                    "id": call["id"],
                    "type": "function",
                    "function": {
                        "name": call["name"],
                        "arguments": json.dumps(call["args"], ensure_ascii=False),
                    },
                }
                for call in tool_calls
            ],
        }
    raise TypeError(f"不支持的消息类型：{name}")


def _post(payload: dict[str, Any]) -> dict[str, Any]:
    url = BASE_URL.rstrip("/") + "/chat/completions"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {detail[:2000]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"无法连接 {url}: {exc}") from exc
    data = json.loads(body)
    if "error" in data:
        raise RuntimeError(f"API error: {data['error']}")
    return data


class ProviderModel:
    """把 DeepSeek 的 OpenAI-compatible /chat/completions 包成 langchain 鸭子模型。"""

    def __init__(self) -> None:
        self.tools: list[Any] = []
        self.calls = 0

    def bind_tools(self, tools: Any) -> "ProviderModel":
        self.tools = list(tools)
        return self

    def invoke(self, messages: Any) -> AIMessage:
        self.calls += 1
        payload: dict[str, Any] = {
            "model": MODEL,
            "messages": [_to_openai(message) for message in messages],
            "temperature": 0,
        }
        if self.tools:
            payload["tools"] = [convert_to_openai_tool(item) for item in self.tools]
            payload["tool_choice"] = "auto"
        data = _post(payload)
        choice = (data.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        tool_calls = []
        for call in message.get("tool_calls") or []:
            function = call.get("function") or {}
            arguments = function.get("arguments") or "{}"
            tool_calls.append(
                {
                    "name": function.get("name"),
                    "args": json.loads(arguments),
                    "id": call.get("id") or "call_1",
                    "type": "tool_call",
                }
            )
        return AIMessage(content=message.get("content") or "", tool_calls=tool_calls)


class MessagesState(TypedDict):
    messages: Annotated[list[Any], operator.add]
    llm_calls: int


model = ProviderModel()
model_with_tools = model.bind_tools(TOOLS)


def llm_call(state: MessagesState) -> dict[str, Any]:
    return {
        "messages": [
            model_with_tools.invoke(
                [
                    SystemMessage(
                        content="You are a helpful assistant tasked with performing arithmetic on a set of inputs. Use the provided tools."
                    )
                ]
                + state["messages"]
            )
        ],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


def tool_node(state: MessagesState) -> dict[str, Any]:
    result = []
    for tool_call in state["messages"][-1].tool_calls:
        tool_item = TOOLS_BY_NAME[tool_call["name"]]
        observation = tool_item.invoke(tool_call["args"])
        result.append(ToolMessage(content=observation, tool_call_id=tool_call["id"]))
    return {"messages": result}


def should_continue(state: MessagesState) -> str:
    if state["messages"][-1].tool_calls:
        return "tool_node"
    return END


def main() -> int:
    print(f"[deepseek] endpoint={BASE_URL} model={MODEL}")
    builder = StateGraph(MessagesState)
    builder.add_node("llm_call", llm_call)
    builder.add_node("tool_node", tool_node)
    builder.add_edge(START, "llm_call")
    builder.add_conditional_edges("llm_call", should_continue, ["tool_node", END])
    builder.add_edge("tool_node", "llm_call")
    agent = builder.compile()

    messages = [HumanMessage(content="Add 3 and 4.")]
    try:
        result = agent.invoke({"messages": messages})
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] {type(exc).__name__}: {exc}")
        return 1

    for message in result["messages"]:
        message.pretty_print()

    tool_contents = [m.content for m in result["messages"] if type(m).__name__ == "ToolMessage"]
    failures = []
    if len(result["messages"]) != 4:
        failures.append(f"messages 长度 != 4（实际 {len(result['messages'])}）")
    if result.get("llm_calls") != 2:
        failures.append(f"llm_calls != 2（实际 {result.get('llm_calls')}）")
    if not tool_contents:
        failures.append("模型没有产生 tool_calls / ToolMessage")
    elif int(tool_contents[0]) != 7:
        failures.append(f"工具结果 != 7（实际 {tool_contents[0]!r}）")
    if not {"messages", "llm_calls"}.issubset(result):
        failures.append(f"完整状态缺键：{sorted(result)}")

    if failures:
        for failure in failures:
            print(f"[FAIL] {failure}")
        return 1
    print(f"[PASS] DeepSeek target.py 同款循环通过（messages=4, llm_calls=2, add(3,4)=7）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
