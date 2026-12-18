# 场景指南 · Agent Loop 开发

> 用 freegraph 搭一个带工具调用、人工审批、会话持久化与可观测的 Agent 循环。
> 对应证明脚本：[`harness/demo/features/19_agent_loop.py`](../../harness/demo/features/19_agent_loop.py)
> （HTML 报告 `out/19-agent-loop.html`）。

## 1. 循环结构

Agent Loop 是一张经典的两节点环图：

```
START → llm ──(有 tool_calls)→ tools ──┐
          ↑                            │
          └────────────────────────────┘
          └──(无 tool_calls)→ END
```

- **llm 节点**：读消息历史，返回一条带 `tool_calls` 的 assistant 消息或最终答案；
- **tools 节点**：执行最后一条 assistant 消息的 `tool_calls`，回填 tool 消息；
- **条件边**：看最后一条消息有没有 `tool_calls`，决定去 `tools` 还是 `END`；
- **状态**：`MessagesState`（`messages: Annotated[list[Message], add_messages]`）。

完整可运行代码见 `19_agent_loop.py`。核心骨架：

```python
from freegraph.graph import END, START, MessagesState, StateGraph

def fake_llm(state: MessagesState) -> dict:
    # 真实场景：调用你的模型对象，把 tool_calls 映射成消息载体
    ...
    return {"messages": [assistant_msg]}

def tools_node(state: MessagesState) -> dict:
    last = state["messages"][-1]
    out = []
    for call in last.tool_calls:
        result = TOOLS[call["name"]](call["args"])
        out.append(tool_msg(content=str(result), tool_call_id=call["id"]))
    return {"messages": out}

def route_after_llm(state: MessagesState) -> str:
    return "tools" if state["messages"][-1].tool_calls else END

builder = StateGraph(MessagesState)
builder.add_node("llm", fake_llm)
builder.add_node("tools", tools_node)
builder.add_edge(START, "llm")
builder.add_conditional_edges("llm", route_after_llm, {"tools": "tools", END: END})
builder.add_edge("tools", "llm")
app = builder.compile(checkpointer=MemorySaver())
```

### 消息载体约定（零依赖鸭子弹）

freegraph **不需要懂消息类型**：`add_messages` 只要求每个消息对象有可读的 `.id`
（无 `id` 时会就地赋 `uuid4`）。你可以：

- 用自带最小载体（示例脚本里的 `Msg` 类：`id` / `role` / `content` / `tool_calls` / `tool_call_id`）；
- 或直接传你自己 / 第三方库的消息对象（鸭子兼容 · 原样流转）。

`add_messages` 语义：append-only；同 `id` 原地替换；`RemoveMessage(id=...)` 删除单条；
`RemoveMessage(id=REMOVE_ALL_MESSAGES)` 清空。

## 2. 流式观察每一轮

```python
for event in app.stream(input_state, {"thread_id": "run-1"}, stream_mode="updates"):
    for node, payload in event["payload"].items():
        print(node, payload.get("messages"))
```

- `updates`：逐节点写入（最常用）；`values`：每轮完整状态；`debug`：任务级内部事件；
- 节点内 `get_stream_writer()` 可把 token / 进度作为 `custom` 事件推出；
- `stream_events()` 的 `GraphRunStream` 投影提供 `.output` / `.values` / `.interrupted`。

## 3. 会话持久化

```python
saver = MemorySaver()            # 或 SqliteSaver(conn) / AsyncSqliteSaver(conn)
app = builder.compile(checkpointer=saver)
app.invoke(input_state, RunConfig(thread_id="user-42"))
snap = app.get_state(RunConfig(thread_id="user-42"))
```

> **注意**：`stream()` / `astream()` 的 checkpoint 写入仅在 `stream_mode` 含
> `"checkpoints"` 时发生（冻结语义）；需要持久化的正式执行请用 `invoke` / `ainvoke`
> 或 `stream_mode="checkpoints"`。

同一 `thread_id` 的下一轮把历史消息带回输入即可继续对话；跨线程长期记忆用 Store
（`compile(store=InMemoryStore())` + 节点内 `get_store()` / `runtime.store`）。

## 4. 人工审批 / 工具确认（HITL）

在敏感工具执行前插入审批节点：

```python
from freegraph.graph import interrupt

def approve(state: MessagesState) -> dict:
    decision = interrupt({"tool_calls": state["messages"][-1].tool_calls})
    if decision != "approve":
        return {"messages": [Msg("assistant", "已取消工具执行")]}
    return {}
```

外部审批系统拿到 `snap.interrupts[0]`（`value` 是审批载荷、`id` 可定位）后调用
`app.invoke(Command(resume="approve"), cfg)` 恢复。并行分支多中断可用 resume map
（`{interrupt_id: value}`）。详见 [07_hitl.md](../features/07_hitl.md) 与
[10_subgraphs.md](../features/10_subgraphs.md)（子图内中断跨层冒泡）。

## 5. 可靠性与成本控制

`add_node` 上的策略关键字直接用于 Agent 节点：

```python
builder.add_node("llm", call_model,
                 retry_policy=RetryPolicy(max_attempts=3),          # 可重试异常
                 cache_policy=CachePolicy(ttl=60),                    # 同输入命中缓存
                 error_handler=on_llm_error)                          # 接管失败
```

- `timeout=` 超时计时强制仅 async 支持（同步图会显式拒绝）；
- `TracePolicy(process_inputs=omit_payload, ...)` 可避免把敏感 prompt / 输出写进 trace；
- 递归上限：`RunConfig(recursion_limit=...)` 缺省 10007（循环失控会被 `GraphRecursionError` 拦住）。

完整细节见 [12_node_policies.md](../features/12_node_policies.md)。

## 6. 可观测与调试

```python
from freegraph.observability import FileTraceStore, invoke_model, invoke_tool

store = FileTraceStore("/tmp/freegraph-traces")
app = builder.compile(tracer=store)
# 节点内：
#   result = invoke_model(model_obj, messages)     → chat 子 span（gen_ai.* 属性）
#   result = invoke_tool(tool_obj, args, call_id=id) → execute_tool 子 span
rows = store.query()          # TraceRecord + Span 行（JSON-able dict）
```

- 导出到第三方：`OtlpExporter(endpoint=...)` 或 `OtlpExporter(exporter=...)`
  （`pip install "freegraph[otlp]"`），Langfuse / Phoenix / OpenLIT 示例见
  `harness/examples/B21F1/`；
- 时间旅行回放：`get_state_history` → `invoke(None, snapshot.config)` 或
  `update_state` 改写后分叉（[06_time_travel.md](../features/06_time_travel.md)）。

## 7. 推荐组合清单

| 需求 | 使用的特性 |
|---|---|
| 工具循环 / 多轮对话 | `MessagesState` + `add_messages` + 条件边（本页） |
| 会话记忆 | `MemorySaver` / `SqliteSaver` + `thread_id` |
| 跨会话长期记忆 | Store（`14_store.md`） |
| 审批 / 人工介入 | `interrupt` + `Command(resume=)`（`07_hitl.md`） |
| 多步并行子任务 | `Send` map-reduce（`09_fanout.md`） |
| 模型 / 工具失败重试 | `retry_policy` + `error_handler`（`12_node_policies.md`） |
| 前端展示执行过程 | `stream()` / `stream_events()`（`04_streaming.md`） |
| 排障 / 审计 | `FileTraceStore` / `SqliteTraceStore` + OTLP（`16_observability.md`） |
| 流式异步服务 | `ainvoke` / `astream` / `AsyncSqliteSaver`（`15_async.md`） |
