# 特性 01 · 图构建与校验（StateGraph 构建器）

> **证明脚本**：[`harness/demo/features/01_graph_building.py`](../../harness/demo/features/01_graph_building.py)
> → 报告 `out/01-graph-building.html` · **特性表** #1 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

- 用与 LangGraph 同名的 `StateGraph` 声明图：节点（两种形态）、静态边、**多源汇合边**、
  条件边、一行糖、`add_sequence`；
- 构建期校验 + 非法输入显式失败；`compile()` 之前不执行任何节点。

## 最小示例

```python
from typing import TypedDict
from freegraph.graph import END, START, StateGraph

class State(TypedDict):
    text: str
    step: int

def prepare(state: State) -> dict:
    return {"text": state["text"] + " hello", "step": 1}

def upper(state: State) -> dict:
    return {"text": state["text"].upper()}

b = StateGraph(State)
b.add_node("prepare", prepare)
b.add_node(upper)                 # 单 callable 形态：节点名 = 函数名 "upper"
b.add_edge(START, "prepare")
b.add_edge("prepare", "upper")
b.add_edge("upper", END)
out = b.compile().invoke({"text": "world", "step": 0})
# {'text': 'WORLD HELLO', 'step': 1}
```

多源汇合（AND 屏障）：

```python
b.add_edge(START, "left")
b.add_edge(START, "right")
b.add_edge(["left", "right"], "join")     # join 要等 left 与 right 都完成
```

## API 速查

| API | 说明 |
|---|---|
| `StateGraph(schema, context_schema=None, *, input_schema=None, output_schema=None)` | 构造（不解析 schema · 零副作用） |
| `add_node(node, action=None, *, defer=False, metadata=None, input_schema=..., retry_policy=..., cache_policy=..., error_handler=..., timeout=..., trace_policy=..., destinations=...)` | 登记节点（`(name, fn)` 或单 callable）；无 action 显式失败；未知关键字 `TypeError` |
| `add_edge(start_key, end_key)` | 静态边；`start_key` 可为节点名或列表（多源汇合） |
| `add_conditional_edges(source, path, path_map=None)` | 条件边（见特性 03） |
| `add_sequence(nodes)` | 依次登记并串接多个节点（元素为函数或 `(name, fn)`） |
| `set_entry_point(key)` / `set_finish_point(key)` / `set_conditional_entry_point(path, path_map=None)` | 一行糖（≡ `START`/`END` 边） |
| `set_node_defaults(**defaults)` | 节点默认策略（见特性 12） |
| `validate()` | 提前校验图（无入口 / 未知目标等显式失败） |
| `compile(checkpointer=None, *, cache=None, store=None, interrupt_before=None, interrupt_after=None, debug=False, name=None, transformers=None, tracer=None)` | 编译成 `CompiledGraph`（见特性 05/12/16 等） |

## 注意事项

- 同一轮并行写同一个**无 reducer 字段**会显式失败（`InvalidChannelUpdateError`）——并行写入
  请用 reducer（`Annotated[..., operator.add]`）或各自写不同字段；
- 空图 / 边指向不存在节点 / `add_node(name)` 缺 action 均**显式失败**（更严于上游空图可通过
  `validate()`）；
- 构建器不执行节点：`compile()` 后节点函数一次都不会被调用，直到 `invoke` / `stream`。

## 相关

- [特性 02 状态与归约器](02_state_reducers.md) · [特性 03 条件路由](03_conditional_routing.md) ·
  [特性 17 图可视化](17_visualization.md) · 兼容矩阵：`COMPAT.md` `StateGraph` 行
