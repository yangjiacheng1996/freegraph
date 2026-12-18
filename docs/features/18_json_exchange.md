# 特性 18 · 图描述 JSON 交换格式（可编辑 JSON + 示例级反向构建）

> **证明脚本**：[`harness/demo/features/18_json_exchange.py`](../../harness/demo/features/18_json_exchange.py)
> → 报告 `out/18-json-exchange.html` · **特性表** #18 · [总览](../OverView.md) / [快速上手](../QuickStart.md)
> · 完整规范：[`docs/schemas/graph-exchange.md`](../schemas/graph-exchange.md)

## 能做什么

- 把 `get_graph()` 的图结构导出为**编辑器友好的可编辑 JSON**（节点 / 静态边 / 条件边标签 /
  节点 metadata）；`json.dumps` 直接可序列化；
- 从 JSON **反向构建**回 `StateGraph` 并编译执行（节点函数体由代码侧注册表提供）；
- 编辑 JSON（增删节点 / 改边 / 改 metadata）后重建即生效；
- **示例级能力**：导出 / 重建函数住在证明脚本里（`export_graph_json` / `build_from_exchange`），
  **不是核心 API**；规范见 [graph-exchange.md](../schemas/graph-exchange.md)。

## 交换 JSON 结构

```json
{
  "format": "freegraph.graph-exchange",
  "version": 1,
  "name": "exchange-demo",
  "nodes": [
    {"name": "__start__"},
    {"name": "prepare", "metadata": {"label": "准备", "owner": "team-a"}},
    {"name": "triage"},
    {"name": "big"},
    {"name": "small"},
    {"name": "__end__"}
  ],
  "edges": [
    {"source": "__start__", "target": "prepare", "conditional": false},
    {"source": "prepare", "target": "triage", "conditional": false},
    {"source": "triage", "target": "big", "conditional": true, "label": "route"},
    {"source": "triage", "target": "small", "conditional": true, "label": "route"},
    {"source": "big", "target": "__end__", "conditional": false},
    {"source": "small", "target": "__end__", "conditional": false}
  ]
}
```

- 哨兵节点名：`"__start__"` / `"__end__"`（对应 `START` / `END`）；
- `conditional: true` 的边来自 `add_conditional_edges`（或节点 `destinations` 声明），
  `label` 是分支名（路由函数 `__name__`；lambda 为 `"condition"`）；
- 特殊 metadata 键：`defer: true`（defer 节点）、`__interrupt: "before" / "after" / "before,after"`
  （静态断点展示标记）。

## 最小示例（导出 → 反向构建 → 等价）

```python
import json
from typing import TypedDict
from freegraph.graph import END, START, StateGraph

class S(TypedDict):
    value: int
    log: list[str]

def prepare(state): return {"value": state["value"] + 1, "log": ["prepare"]}
def triage(state):  return {"log": ["triage"]}
def big(state):     return {"value": state["value"] * 10, "log": ["big"]}
def small(state):   return {"value": state["value"] + 100, "log": ["small"]}
def route(state):   return "big" if state["value"] >= 10 else "small"

b = StateGraph(S)
b.add_node("prepare", prepare, metadata={"label": "准备", "owner": "team-a"})
b.add_node("triage", triage)
b.add_node("big", big)
b.add_node("small", small)
b.add_edge(START, "prepare")
b.add_edge("prepare", "triage")
b.add_conditional_edges("triage", route, {"big": "big", "small": "small"})
b.add_edge("big", END)
b.add_edge("small", END)
original = b.compile()

# 示例级导出/重建函数见 harness/demo/features/18_json_exchange.py
# （export_graph_json / build_from_exchange —— 复制到你的工具代码中使用）：
#   exchange = export_graph_json(original.get_graph(), name="exchange-demo")
#   rebuilt  = build_from_exchange(exchange, S,
#                                  funcs={"prepare": prepare, "triage": triage,
#                                         "big": big, "small": small},
#                                  routers={"triage": route})
# original.invoke({"value": 2, "log": []}) == rebuilt.invoke({"value": 2, "log": []})
```

## 反向构建规则（`build_from_exchange`）

1. 校验 `format == "freegraph.graph-exchange"` 与 `version == 1`，否则 `ValueError`；
2. 对 `nodes`（除哨兵）从 `funcs[name]`（或条件源占位）取节点可调用体；`metadata` 中的
   `defer: true` 转 `add_node(..., defer=True)`；
3. 静态边：`__start__` → `START`，`__end__` → `END`，其余 `add_edge(source, target)`；
4. 条件边：按 `source` 分组目标，`add_conditional_edges(source, routers[source], {t: t ...})`；
5. `builder.compile()` 返回可执行图。

## 注意事项

- JSON **不承载 Python 函数体**：节点函数 / 路由函数必须由调用方注册表提供；
- `metadata` 中 `__interrupt` 只是展示标记：重建静态断点请在 `compile()` 显式传
  `interrupt_before` / `interrupt_after`；
- 往返稳定：相同注册表重建后再导出与首次导出结构相等；
- 本格式是文档化约束（v1），未来演进需递增 `version`；
- 运行时 fan-out 描述符不在本格式内（见 [event-stream.md](../schemas/event-stream.md)）。

## 相关

- [schemas/graph-exchange.md](../schemas/graph-exchange.md) · [特性 01 图构建](01_graph_building.md) ·
  [特性 17 可视化](17_visualization.md) · [RPA 指南](../guides/rpa-tooling.md) ·
  [IDE 指南](../guides/workflow-ide.md)
