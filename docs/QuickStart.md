# 快速上手（QuickStart）

> 10 分钟内从安装跑到第一个带持久化 / 流式 / 可视化的图。全部示例只依赖
> `freegraph` 与 Python 标准库（Python ≥ 3.11）。

## 1. 安装

```bash
pip install freegraph              # 基础安装：零第三方运行时依赖
pip install "freegraph[otlp]"      # 可选：OTLP gRPC 导出（默认不装）
```

开发仓库内可用 `.venv`：

```bash
.venv/bin/python -c "import freegraph; print(freegraph.__version__)"
```

## 2. 最小图：3 行构建 + 1 行执行

```python
from typing import TypedDict
from freegraph.graph import END, START, StateGraph

class State(TypedDict):
    value: int

def add_one(state: State) -> dict:
    return {"value": state.get("value", 0) + 1}

graph = StateGraph(State)
graph.add_node("add_one", add_one)
graph.add_edge(START, "add_one")
graph.add_edge("add_one", END)
print(graph.compile().invoke({"value": 0}))   # {'value': 1}
```

> schema 必须是 TypedDict / dataclass / 带 `__annotations__` 的类——**不接受裸 dict 作 schema**。

## 3. 状态 schema 与归约器

```python
import operator
from typing import Annotated, TypedDict
from freegraph.graph import END, START, StateGraph

class State(TypedDict):
    log: Annotated[list[str], operator.add]   # reducer 累加
    count: int                                 # 普通字段：覆盖

def step(state: State) -> dict:
    return {"log": ["step"], "count": state.get("count", 0) + 1}

b = StateGraph(State)
b.add_node("step", step)
b.add_edge(START, "step")
b.add_edge("step", END)
print(b.compile().invoke({"log": ["init"], "count": 0}))
# {'log': ['init', 'step'], 'count': 1}
```

- schema 形态：TypedDict / dataclass / 带 `__annotations__` 的鸭子类（pydantic 风格）；
- 消息对话：`MessagesState` + `add_messages`（按 `.id` 归约 / 替换 / `RemoveMessage` 删除）。

## 4. 条件路由

```python
from typing import TypedDict
from freegraph.graph import END, START, StateGraph

class RouteState(TypedDict):
    n: int

def route(state: RouteState) -> str:
    return "big" if state["n"] >= 10 else "small"

b = StateGraph(RouteState)
b.add_node("big", lambda s: {"n": s["n"] * 2})
b.add_node("small", lambda s: {"n": s["n"] + 1})
b.add_conditional_edges(START, route, {"big": "big", "small": "small"})
b.add_edge("big", END)
b.add_edge("small", END)
print(b.compile().invoke({"n": 20}))   # {'n': 40}
```

`path_map` 支持 dict / list / `None`；路由函数返回节点名、节点名列表（同轮多目标）
或 `END`；路由函数看到源节点本次写入后的状态（fresh 读）。

## 5. 持久化 + 人机协同 interrupt / resume

```python
from typing import TypedDict
from freegraph.graph import END, START, Command, RunConfig, StateGraph, interrupt
from freegraph.persistence import MemorySaver

class S(TypedDict):
    question: str
    answer: str

def ask(state: S) -> dict:
    answer = interrupt({"question": state["question"]})
    return {"answer": f"approved:{answer}"}

b = StateGraph(S)
b.add_node("ask", ask)
b.add_edge(START, "ask")
b.add_edge("ask", END)
app = b.compile(checkpointer=MemorySaver())
cfg = RunConfig(thread_id="demo")

app.invoke({"question": "deploy?", "answer": ""}, cfg)
snap = app.get_state(cfg)
print(snap.next, snap.interrupts[0].value)      # ('ask',) {'question': 'deploy?'}
print(app.invoke(Command(resume="yes"), cfg))   # {'question': 'deploy?', 'answer': 'approved:yes'}
```

持久化后端：`MemorySaver`（内存）· `SqliteSaver`（磁盘）· `AsyncSqliteSaver`（异步）。
多会话隔离依据 `RunConfig(thread_id=...)`（顶层或 `configurable["thread_id"]` 均可）。

## 6. 时间旅行

```python
history = list(app.get_state_history(cfg))      # 倒序（最新在前）
# 从任意历史快照重放：
#   app.invoke(None, history[i].config)
# 改写历史状态并分叉：
#   new_cfg = app.update_state(history[i].config, {"answer": "edited"}, as_node="ask")
#   app.invoke(None, new_cfg)
```

## 7. 流式输出

```python
for event in app.stream({"question": "q", "answer": ""}, cfg, stream_mode="updates"):
    print(event["payload"])
```

- 7 种 `stream_mode`：`values` / `updates` / `checkpoints` / `tasks` / `debug` /
  `messages` / `custom`（可传列表同时订阅多种）；
- `version="v2"` 统一信封：`{type, ns, data, ...}`；`subgraphs=True` 产出 `(ns, event)`；
- 节点内 `get_stream_writer()` 推送 `custom` 事件；`stream_events()` 返回 `GraphRunStream`
  （v3 投影：`.output` / `.values` / `.interrupted` …）；
- **注意**：`stream()` 的 checkpoint 写入仅在 `stream_mode` 含 `"checkpoints"` 时发生
  （B8F2 FR-028 / B15F1 H-12 冻结语义）；需要持久化请用 `invoke` / `ainvoke`。

## 8. 可视化与导出

```python
graph_view = app.get_graph()
print(graph_view.draw_mermaid())          # mermaid 文本（零出站）
png = graph_view.draw_mermaid_png()       # 本地真实 PNG 字节（零依赖 · 零出站）
print(app.get_graph(xray=True).draw_mermaid())   # 展开子图
```

渲染样式定制：`from freegraph.rendering import render_png, RenderOptions`。

## 9. 可观测（本地 trace / span + OTLP）

```python
import tempfile
from freegraph.contracts import TraceQuery
from freegraph.observability import FileTraceStore

with tempfile.TemporaryDirectory() as d:
    store = FileTraceStore(d)
    traced = b.compile(tracer=store)
    traced.invoke({"question": "q", "answer": ""}, {"thread_id": "t"})
    rows = store.query(TraceQuery(node="ask"))
```

导出到第三方（需 `pip install "freegraph[otlp]"`）：

```python
from freegraph.observability import OtlpExporter
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)   # 本地明文 gRPC
traced = b.compile(tracer=exporter)
```

后端示例（Langfuse / Phoenix / OpenLIT）见 `harness/examples/B21F1/`。

## 10. async 用法

```python
import asyncio

async def main():
    out = await app.ainvoke({"question": "q", "answer": ""}, {"thread_id": "a1"})
    async for event in app.astream({"question": "q", "answer": ""}, stream_mode="values"):
        print(event["payload"])
    snap = await app.aget_state({"thread_id": "a1"})

# asyncio.run(main())
```

同步图同样可直接 `ainvoke` / `astream`（同步节点在线程与事件循环中均可运行）；
异步节点 / 超时 / 心跳 / `AsyncSqliteSaver` 等见 `docs/features/15_async.md`。

## 11. 下一步

- 按场景读指南：[Agent Loop](guides/agent-loop.md) · [RPA 工具](guides/rpa-tooling.md) ·
  [工作流 IDE](guides/workflow-ide.md)；
- 按特性读文档：[`docs/features/`](README.md#特性文档与特性表--证明脚本一一对应)；
- 跑特性证明脚本看实际效果：`python harness/demo/features/run_all.py`；
- 需要逐符号兼容性 / 差异边界：看 [`COMPAT.md`](../COMPAT.md)。
