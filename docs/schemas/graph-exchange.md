# JSON Schema · 图描述交换格式（graph-exchange）

> **定位**：编辑器 / IDE / RPA 工具与 freegraph 之间的**图描述交换协议**（文档化规范，
> 不是核心 API；示例级导出 / 重建函数见
> [`harness/demo/features/18_json_exchange.py`](../../harness/demo/features/18_json_exchange.py)）。
> 来源：B6F1 裁定 15 余量归并（B34F1 闭环）。
> 证明脚本：[`18_json_exchange.py`](../../harness/demo/features/18_json_exchange.py)。

## 1. 设计目标

- **编辑器友好**：纯 JSON、无代码 / 函数引用，字段含义直白可编辑；
- **结构完整**：节点、静态边、条件边（含分支标签）、节点 metadata（含 `defer` /
  `__interrupt` 渲染标记）；
- **可反向构建**：按本规范可从 JSON 重建 `StateGraph`；函数体由调用方代码侧注册表提供
  （`funcs` / `routers`）。**不序列化 Python 函数**。

## 2. 顶层结构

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

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `format` | string | 是 | 恒为 `"freegraph.graph-exchange"` |
| `version` | integer | 是 | 当前为 `1` |
| `name` | string | 否 | 图的展示名（缺省为空串） |
| `nodes` | array | 是 | 节点表（保序） |
| `edges` | array | 是 | 边表（保序） |

## 3. nodes[]

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `name` | string | 是 | 节点名（与 `add_node` 的第一参数 / `add_conditional_edges` 的源一致）。哨兵名：`"__start__"`（= `START`）、`"__end__"`（= `END`） |
| `metadata` | object | 否 | 节点 metadata（由 `add_node(..., metadata=...)` 导出；标量 / 标量列表可 JSON 化） |

特殊 metadata 键（由 `compile()` 的静态设置生成，编辑器只读展示）：

| 键 | 值 | 含义 |
|---|---|---|
| `defer` | `true` | 该节点是 `defer=True` 全局收尾节点 |
| `__interrupt` | `"before"` / `"after"` / `"before,after"` | 该节点配置了 `interrupt_before` / `interrupt_after` 静态断点 |

## 4. edges[]

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `source` | string | 是 | 起点节点名（或 `"__start__"`） |
| `target` | string | 是 | 终点节点名（或 `"__end__"`） |
| `conditional` | boolean | 是 | 是否条件边（`false` = 静态边；`true` = 来自 `add_conditional_edges` 或节点 `destinations` 声明） |
| `label` | string 或 null | 否 | 条件边的分支标签（取路由函数名；lambda / 无名函数为 `"condition"`；静态边通常省略 / null） |

> 边表由 `get_graph().edges` 逐条导出：`source` / `target` / `data`（= 本规范的
> `label`）/ `conditional`。

## 5. 导出规则（`Graph` → JSON）

```
for node in graph.nodes:  → {"name": node.id, "metadata": jsonable(node.metadata)?}
for edge in graph.edges:  → {"source", "target", "conditional", "label": edge.data?}
```

`jsonable`：标量 / 空值原样；列表 / 元组递归；其它类型转 `str`（展示兜底）。
`get_graph(xray=True)` 的展平图同样可导出（节点名形如 `child:child_step`）。

## 6. 反向构建规则（JSON → `StateGraph`）

示例级实现（`build_from_exchange`）：

1. 校验 `format` / `version`；不匹配 ⇒ `ValueError`；
2. 创建 `StateGraph(schema)`（schema 由调用方提供）；
3. 对 `nodes` 中除 `__start__` / `__end__` 外每个节点：
   - 从 `funcs[name]`（或条件源节点由 `routers[name]` 接管的占位节点）取可调用体；
   - `metadata` 中的 `"defer": true` 转为 `add_node(..., defer=True)`；其余 metadata 原样传入
     （`__interrupt` 键只是展示标记，重建静态断点应在 `compile()` 时显式传参）；
4. 静态边：`__start__` → `START`，`__end__` → `END`；`add_edge(source, target)`；
5. 条件边：按 `source` 分组目标 `[t1, t2, ...]`，调用
   `add_conditional_edges(source, routers[source], {t: t for t in targets})`；
6. `builder.compile()` 返回可执行图。

## 7. 往返保证与边界

- 用相同函数 / 路由注册表重建后再导出，与首次导出**结构相等**（`18_json_exchange.py`
  的往返断言）；
- 可编辑：增删节点 / 边、改 metadata、改条件分支目标后重建即生效；
- **不承载**：节点函数源码、`Send` 目标（运行时动态）、运行期状态、checkpointer 配置；
- 运行时 fan-out 描述符不在本格式内（见 [event-stream.md](event-stream.md) §5）；
- 本格式是**文档化示例协议**——后续若引入核心 API 需另行立项与版本演进（`version` 递增）。
