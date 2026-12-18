# 特性 19 · Agent 工具循环（Agent Loop · 核心使用场景）

> **证明脚本**：[`harness/demo/features/19_agent_loop.py`](../../harness/demo/features/19_agent_loop.py)
> → 报告 `out/19-agent-loop.html` · **特性表** #19 · [总览](../OverView.md) / [快速上手](../QuickStart.md)
> · 专题指南：[`guides/agent-loop.md`](../guides/agent-loop.md)

## 能做什么

- 用 `StateGraph` + `MessagesState` + 条件边 + 工具节点搭出完整的工具调用循环：
  模型发出 `tool_calls` → 路由到 tools 节点执行 → 回填 tool 消息 → 回到模型直到最终答案；
- 全程可流式观察（`stream(updates/values/debug)`）、可挂 checkpointer 持久化；
- 零第三方依赖：工具就是普通函数；消息用鸭子载体；模型可用任何对象（或脚本化 fake）。

## 最小示例

```python
import json
from freegraph.graph import END, START, MessagesState, RunConfig, StateGraph
from freegraph.persistence import MemorySaver

class Msg:                      # 最小消息载体（有可读写 .id 即可）
    def __init__(self, role, content="", *, tool_calls=(), tool_call_id=None, id=None):
        import uuid
        self.id = id or uuid.uuid4().hex
        self.role = role
        self.content = content
        self.tool_calls = tuple(tool_calls)
        self.tool_call_id = tool_call_id

TOOLS = {"add": lambda args: args["a"] + args["b"],
         "mul": lambda args: args["a"] * args["b"]}

def llm(state: MessagesState) -> dict:
    msgs = state["messages"]
    results = {getattr(m, "tool_call_id", None): m.content for m in msgs if getattr(m, "tool_call_id", None)}
    if "call_add" not in results:
        return {"messages": [Msg("assistant", "", tool_calls=(
            {"name": "add", "args": {"a": 3, "b": 4}, "id": "call_add"},))]}
    if "call_mul" not in results:
        return {"messages": [Msg("assistant", "", tool_calls=(
            {"name": "mul", "args": {"a": int(results["call_add"]), "b": 6}, "id": "call_mul"},))]}
    return {"messages": [Msg("assistant", f"The answer is {results['call_mul']}.")]}

def tools_node(state: MessagesState) -> dict:
    last = state["messages"][-1]
    out = []
    for call in getattr(last, "tool_calls", ()):
        out.append(Msg("tool", json.dumps(TOOLS[call["name"]](call["args"])),
                       tool_call_id=call["id"]))
    return {"messages": out}

def route(state: MessagesState) -> str:
    return "tools" if getattr(state["messages"][-1], "tool_calls", ()) else END

b = StateGraph(MessagesState)
b.add_node("llm", llm)
b.add_node("tools", tools_node)
b.add_edge(START, "llm")
b.add_conditional_edges("llm", route, {"tools": "tools", END: END})
b.add_edge("tools", "llm")
app = b.compile(checkpointer=MemorySaver())

cfg = RunConfig(thread_id="agent-1")
out = app.invoke({"messages": [Msg("user", "What is (3 + 4) * 6?")]}, cfg)
# 循环：llm → tools → llm → tools → llm → END，最终消息 "The answer is 42."
```

### 流式观察每一轮

```python
for event in app.stream(input_state, {"thread_id": "agent-stream"}, stream_mode="updates"):
    for node, payload in event["payload"].items():
        print(node, payload.get("messages"))
# llm → tools → llm → tools → llm（5 步）
```

### 持久化会话

```python
snap = app.get_state(RunConfig(thread_id="agent-1"))
len(snap.values["messages"])      # 6 条（user + 两次调用/结果 + 最终答案）
```

## 注意事项

- `add_messages` 要求消息有可读写 `.id`（见特性 02）；同 `id` 消息会原地替换；
- 循环必须有终止条件（条件边返回 `END`）——失控会被递归上限（缺省 10007）以
  `GraphRecursionError` 拦住；
- 持久化请用 `invoke` / `ainvoke`（`stream(updates)` 不写 checkpointer · 冻结语义）；
- 工具审批可在 `llm` 与 `tools` 之间插入 `interrupt()` 节点（见 [Agent Loop 指南](../guides/agent-loop.md)）；
- 模型 / 工具调用建议用 `invoke_model` / `invoke_tool` 包一层以获得 trace 子 span。

## 相关

- [Agent Loop 指南](../guides/agent-loop.md) · [特性 02 状态与归约器](02_state_reducers.md) ·
  [特性 03 条件路由](03_conditional_routing.md) · [特性 07 人机协同](07_hitl.md) ·
  [特性 16 可观测性](16_observability.md)
