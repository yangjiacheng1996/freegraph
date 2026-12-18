# 特性 13 · Runtime 注入与上下文（Runtime / context= / context_schema）

> **证明脚本**：[`harness/demo/features/13_runtime_context.py`](../../harness/demo/features/13_runtime_context.py)
> → 报告 `out/13-runtime-context.html` · **特性表** #13 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

- 节点签名声明 `runtime: Runtime` 即被注入（不声明则签名完全不变）；
- `invoke(..., context=...)` / `stream(..., context=...)` 传本轮上下文；`context_schema`
  按鸭子类型 coerce 成 dataclass / pydantic 风格实例；
- 节点内可读 `runtime.context` / `runtime.execution_info` / `runtime.store` /
  `runtime.stream_writer` / `runtime.previous` / `runtime.heartbeat`；
- 上下文访问器：`get_store()`（图内 store 同实例 / 无 store ⇒ `None` / 图外 ⇒ `RuntimeError`）
  与 `get_stream_writer()`（无流时 no-op）。

## 最小示例

```python
from dataclasses import dataclass
from typing import TypedDict
from freegraph.contracts import Runtime
from freegraph.graph import END, START, RunConfig, StateGraph

class S(TypedDict):
    x: int

@dataclass
class UserContext:
    user: str
    role: str = "guest"

seen = {}
def inspect_node(state: S, runtime: Runtime) -> dict:
    seen["ctx"] = runtime.context               # UserContext(user='alice', role='admin')
    seen["ei"] = runtime.execution_info         # ExecutionInfo(...)
    return {"x": state["x"] + 1}

b = StateGraph(S, context_schema=UserContext)
b.add_node("inspect", inspect_node)
b.add_edge(START, "inspect")
b.add_edge("inspect", END)
app = b.compile()
app.invoke({"x": 1}, context={"user": "alice", "role": "admin"})
```

优先级：`invoke(..., context=...)` 关键字 > `RunConfig(context=...)` 兜底。
`RunConfig(thread_id=..., context=..., metadata=..., tags=...)` 均可在节点内读到。

### 节点内访问 store 与 writer

```python
from freegraph.contracts import Runtime
from freegraph.graph import get_store
from freegraph.graph import END, START, StateGraph
from freegraph.persistence import InMemoryStore

store = InMemoryStore()
store.put(("demo", "cfg"), "greeting", {"text": "hello"})

def reader(state, runtime: Runtime) -> dict:
    assert get_store() is store and runtime.store is store
    item = runtime.store.get(("demo", "cfg"), "greeting")
    runtime.stream_writer({"stage": "read"})     # 与 get_stream_writer() 同一载体
    return {"result": item.value["text"]}

from typing import TypedDict

class T(TypedDict):
    result: str

b2 = StateGraph(T)
b2.add_node("reader", reader)
b2.add_edge(START, "reader"); b2.add_edge("reader", END)
app2 = b2.compile(store=store)
for ev in app2.stream({"result": ""}, stream_mode="custom"):
    print(ev["payload"])                         # {'stage': 'read'}
```

### `ExecutionInfo` 字段

`checkpoint_id`（可空）· `checkpoint_ns`（子图形如 `child:<段>`，根为 `""`）· `task_id`（int）·
`thread_id` · `run_id` · `node_attempt` · `node_first_attempt_time`。

## 注意事项

- `context` **不持久化**：后续 invoke 不传时节点看到 `None`（上游同款）；
- 图外直接 `get_store()` ⇒ `RuntimeError`；图内未 `compile(store=...)` ⇒ `get_store()` 返回 `None`；
- `Runtime.heartbeat()` 可调用（async 续期用，见特性 15）；`server_info` / `control` 不交付
  （平台向 / 付费专用字段，全免费宗旨）；
- `runtime.previous` 恒 `None`（上游 functional API 专用）。

## 相关

- [特性 14 Store](14_store.md) · [特性 04 流式输出](04_streaming.md) ·
  [特性 15 async 全套](15_async.md) · 兼容矩阵：`Runtime` / `ExecutionInfo` / `get_store` 行
