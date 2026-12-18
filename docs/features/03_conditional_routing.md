# 特性 03 · 条件路由（Conditional Edges / 路由函数 / 多目标）

> **证明脚本**：[`harness/demo/features/03_conditional_routing.py`](../../harness/demo/features/03_conditional_routing.py)
> → 报告 `out/03-conditional-routing.html` · **特性表** #3 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

- 按运行时状态动态选择下一步：`add_conditional_edges(source, path, path_map)`；
- 路由函数在源节点任务落回后求值，看到**本次写入后的状态**（fresh 读）；
- `path_map` 支持 `dict` / `list` / `None`；返回 `END` 终止整张图；
- 返回节点名**序列** ⇒ 同轮多目标并行。

## 最小示例

```python
from typing import TypedDict
from freegraph.graph import END, START, StateGraph

class Ticket(TypedDict):
    text: str
    score: int
    route: str
    handled_by: str

def classify(state: Ticket) -> dict:
    score = len(state["text"])
    return {"score": score, "route": "urgent" if score >= 10 else "normal"}

def route(state: Ticket) -> str:
    return "urgent" if state["score"] >= 10 else "normal"   # fresh 读：看到 classify 的写入

def urgent(state: Ticket) -> dict:
    return {"handled_by": "oncall"}

def normal(state: Ticket) -> dict:
    return {"handled_by": "queue"}

b = StateGraph(Ticket)
b.add_node("classify", classify)
b.add_node("urgent", urgent)
b.add_node("normal", normal)
b.add_edge(START, "classify")
b.add_conditional_edges("classify", route, {"urgent": "urgent", "normal": "normal"})
b.add_edge("urgent", END)
b.add_edge("normal", END)
out = b.compile().invoke({"text": "hi", "score": 0, "route": "", "handled_by": ""})
# out["handled_by"] == "queue"
```

### `path_map` 三形态

```python
b.add_conditional_edges("src", route_fn)                          # None：返回值直接当节点名 / END
b.add_conditional_edges("src", route_fn, {"a": "node_a", "b": "node_b"})  # dict：路由键 → 节点名
b.add_conditional_edges("src", route_fn, ["node_a", "node_b"])    # list：返回值必须是列表成员或 END
```

### 返回 END 与多目标

```python
def route_or_end(state): return "urgent" if state["score"] >= 10 else END
b.add_conditional_edges("classify", route_or_end, ["urgent", END])

def fan(state): return ["alpha", "beta"]          # 返回序列 ⇒ 同轮并行进入两节点
b.add_conditional_edges("dispatch", fan, ["alpha", "beta"])
```

## 注意事项

- 路由目标必须是已登记节点名或 `END`，否则运行期显式失败（`ValueError` · 更严于上游部分
  静默路径）；
- 并行目标写同一无 reducer 字段会冲突（用 reducer 或分字段）；
- 路由函数可以返回 `Send` / `list[Send]` 做动态扇出（见 [特性 09](09_fanout.md)）。

## 相关

- [特性 08 Command 原语](08_command.md)（`Command(goto=...)` 动态路由） ·
  [特性 09 Send 动态扇出](09_fanout.md) · [特性 19 Agent 工具循环](19_agent_loop.md)
