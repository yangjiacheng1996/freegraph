# 特性 11 · defer 全局收尾节点（全局 finalizer）

> **证明脚本**：[`harness/demo/features/11_defer.py`](../../harness/demo/features/11_defer.py)
> → 报告 `out/11-defer.html` · **特性表** #11 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

- `add_node(..., defer=True)` 的节点不在每轮普通路由中触发，而是等**全图静默**（再没有其它
  可执行任务）后**执行一次**；
- 可以在 defer 节点里看到全图最终汇合状态——适合「汇总 / 清理 / 通知 / 落库」类收尾；
- `defer` 与 fan-out、并行分支、普通节点协同；语义与上游一致（无告警）。

## 最小示例

```python
import operator
from typing import Annotated, TypedDict
from freegraph.graph import END, START, StateGraph

class S(TypedDict):
    events: Annotated[list[str], operator.add]

def a(state: S) -> dict: return {"events": ["a"]}
def b(state: S) -> dict: return {"events": ["b"]}
def finalize(state: S) -> dict:
    return {"events": [f"finalize(saw={state['events']})"]}

builder = StateGraph(S)
builder.add_node("a", a)
builder.add_node("b", b)
builder.add_node("finalize", finalize, defer=True)
builder.add_edge(START, "a")
builder.add_edge(START, "b")
builder.add_edge("a", "finalize")
builder.add_edge("b", "finalize")
builder.add_edge("finalize", END)
out = builder.compile().invoke({"events": []})
# 执行顺序：a / b（同轮）→ finalize 只一次，且看到 a、b 的最终事件
```

### 与 Send fan-out 协同

```python
b2.add_node("summarize", summarize, defer=True)
b2.add_edge("fan", "summarize")
b2.add_edge("work", "summarize")      # fan 扇出到多个 work；summarize 等全部 work 结束
```

## 注意事项

- defer 节点由**全图静默门**驱动：只要还有任何普通任务可执行，它就不会触发；
- 全图静默后最多执行一次；在 `get_graph()` 中该节点 metadata 带 `{"defer": True}`（见特性 17）；
- 在 `add_node(..., defer=True)` 上不再有告警（B28F1 起语义已兑现）；
- defer 节点触发的边 / 返回值照常遵循 reducer 与路由语义。

## 相关

- [特性 01 图构建](01_graph_building.md)（`add_node(..., defer=True)`） ·
  [特性 09 Send 扇出](09_fanout.md) · [特性 17 图可视化](17_visualization.md)
