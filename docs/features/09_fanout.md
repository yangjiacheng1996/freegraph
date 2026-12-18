# 特性 09 · Send 动态扇出（map-reduce + 描述符 5 键重建 GAP-4）

> **证明脚本**：[`harness/demo/features/09_fanout.py`](../../harness/demo/features/09_fanout.py)
> → 报告 `out/09-fanout.html` · **特性表** #9 · [总览](../OverView.md) / [快速上手](../QuickStart.md)
> · JSON schema：[`docs/schemas/event-stream.md`](../schemas/event-stream.md) §5

## 能做什么

- 运行期动态决定并行分支数：节点或条件边返回 `Send(target, arg)` / `list[Send]`；
- 每个 `Send` 生成一个独立任务，经 reducer 把各路结果汇总（map-reduce）；
- 每个 fan-out 任务有规范描述符（5 必需键 + 可选 `producer_node`），可从 trace 记录 +
  tasks 流**示例级重建**（GAP-4）；
- `Send.timeout` 可携带超时策略（计时强制仅 async 支持）。

## 最小示例

```python
import operator
from typing import Annotated, TypedDict
from freegraph.graph import END, START, Send, StateGraph

class S(TypedDict):
    items: list[int]
    results: Annotated[list[int], operator.add]
    log: Annotated[list[str], operator.add]

def map_items(state: S) -> list[Send]:
    return [Send("square", {"item": n}) for n in state["items"]]

def square(state: dict) -> dict:
    n = state["item"]                      # Send 的 arg 就是该任务的输入
    return {"results": [n * n], "log": [f"square({n})"]}

b = StateGraph(S)
b.add_node("map", map_items)
b.add_node("square", square)
b.add_edge(START, "map")
b.add_edge("square", END)
out = b.compile().invoke({"items": [1, 2, 3, 4], "results": [], "log": []})
# out["results"] == [1, 4, 9, 16]（顺序 = 并发完成序 · 用 reducer 汇总）
```

### 条件边返回 Send / Command(goto=[Send...])

```python
def route(state): return [Send("worker", {"x": 1}), Send("worker", {"x": 2})]
b.add_conditional_edges("fan", route, ["worker"])

def fan(state): return Command(goto=[Send("worker", {"x": 1}), Send("worker", {"x": 2})])
```

### fan-out 5 键描述符重建（GAP-4 · 示例级）

```python
from freegraph.observability import FileTraceStore
from freegraph.contracts import PregelTask

store = FileTraceStore(tmpdir)
app = b.compile(tracer=store)
events = list(app.stream(input_state, stream_mode="tasks"))
records = store.query()

tasks = [e["payload"] for e in events if isinstance(e["payload"], PregelTask)]
fanout_rows = [r for r in records if r.get("kind") == "trace_record" and r.get("fanout")]
# 每个 fanout 描述符含 5 必需键：
#   producer_task_id / target / send_index / timeout / arg (+ 可选 producer_node)
# 关联公式：
#   row["task_id"] == f"{target}:{send_index}"
#   task.name == target and tuple(task.path) == (target, send_index)
```

## 注意事项

- `stream(mode="tasks")` **不内联**描述符：要 5 键描述符请走上面的 trace + tasks 关联路径；
- `Send` 是**可变 + 可哈希**载体，类型定义在 L1（`freegraph.contracts`）；
- 并行分支写同一普通字段会冲突 ⇒ 必须用 reducer 汇总结果；
- `Send(..., timeout=...)` 在 sync 图上运行期显式拒绝（`ValueError`）；async 图生效；
- 并发失败 / 取消语义与并发上限见 `COMPAT.md`（并发框架与 async 特性）。

## 相关

- [特性 03 条件路由](03_conditional_routing.md) · [特性 10 子图](10_subgraphs.md)（Send 跨层）·
  [特性 16 可观测性](16_observability.md) · [特性 19 Agent 工具循环](19_agent_loop.md)
