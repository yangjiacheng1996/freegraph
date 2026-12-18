# 特性 17 · 图可视化（mermaid / 本地 PNG / xray / metadata）

> **证明脚本**：[`harness/demo/features/17_visualization.py`](../../harness/demo/features/17_visualization.py)
> → 报告 `out/17-visualization.html` · **特性表** #17 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

- `get_graph().draw_mermaid()`：纯文本 mermaid 导出（**零出站** · 可贴 mermaid.live）；
- `get_graph().draw_mermaid_png()`：**纯本地真实渲染** PNG（内置零依赖渲染器 · 不走在线 API ·
  无需浏览器）；
- `get_graph(xray=True)`：子图展开为 `child:node`（mermaid 用 `subgraph` 簇框）；
- 节点 `metadata`（自定义键 + `defer` / `__interrupt` 标记）渲染进标签；
- `freegraph.rendering.render_png(graph, options=RenderOptions(...))`：自定义配色 / 间距。

## 最小示例

```python
from typing import TypedDict
from freegraph.graph import END, START, StateGraph

class S(TypedDict):
    x: int

def prepare(state: S) -> dict: return {"x": state["x"] + 1}
def finish(state: S) -> dict: return {"x": state["x"] * 2}

b = StateGraph(S)
b.add_node("prepare", prepare, metadata={"owner": "team-a", "desc": "first step"})
b.add_node("finish", finish)
b.add_edge(START, "prepare")
b.add_edge("prepare", "finish")
b.add_edge("finish", END)
app = b.compile(interrupt_after=["finish"])

graph = app.get_graph()
mermaid_text = graph.draw_mermaid()      # mermaid 文本
png_bytes = graph.draw_mermaid_png()     # PNG 字节（b"\x89PNG\r\n\x1a\n"...）
```

### 子图 xray

```python
flat = app.get_graph(xray=True)
[n.id for n in flat.nodes]     # 含 'child:child_step' 等展平节点
flat.draw_mermaid()            # subgraph child 簇框 + 转义节点 id
```

### 自定义样式

```python
from freegraph.rendering import RenderOptions, render_png

png = render_png(
    app.get_graph(),
    options=RenderOptions(background_color="#F8FAFC", node_fill="#FDE68A",
                          node_stroke="#B45309", conditional_edge_color="#DC2626"),
)
```

## 渲染内容

- `draw_mermaid()` 输出：frontmatter（`config.flowchart.curve`）+ `graph TD` + 节点 / 边 +
  classDef（first / last / default）；`START` / `END` 为体育场形（`(["<p>...</p>"])`）；
- 节点标签含 metadata：`<hr/><small><em>owner = team-a<br/>desc = first step</em></small>`；
- 条件边虚线带分支标签（`-. &nbsp;route&nbsp; .->`）；
- `defer=True` ⇒ metadata `defer = True`；`compile(interrupt_after=[...])` ⇒
  `__interrupt = after`；
- 编译子图默认显示为单个节点；`xray=True` 才展开成簇框。

## API 速查

| API | 说明 |
|---|---|
| `Graph.draw_mermaid()` | 无参（签名零参 · X-11）→ mermaid 文本 |
| `Graph.draw_mermaid_png()` | 无参 → PNG 字节（`freegraph.rendering.render_png(self)`） |
| `Graph.nodes` / `Graph.edges` | 不可变元组：`Node(id, name, metadata)` / `Edge(source, target, data, conditional)` |
| `get_graph(xray=False)` | `xray=True` / 正整数深度 / `0`（不穿透） |
| `render_svg(graph, options=...)` / `render_png(graph, options=...)` | 底层渲染器（可绕开零参限制做定制） |
| `RenderOptions` | 配色 / 字号 / 间距等样式选项 |

## 注意事项

- **零出站**：渲染全程本地进行，不访问任何在线服务；
- 样式**参数族**不在 `draw_mermaid()` / `draw_mermaid_png()` 上开放（与上游 params 族差异登记）；
  需要定制走 `render_png` / `render_svg` + `RenderOptions`；
- 标签容器用 `["..."]` 并对特殊字符转义（与上游视觉等价 · STRICTER）；
- mermaid 节点 id 中 `:` 等特殊字符被转义为 `\3a`（如 `child\3achild_step`）。

## 相关

- [特性 10 子图](10_subgraphs.md) · [特性 18 JSON 交换格式](18_json_exchange.md) ·
  [工作流 IDE 指南](../guides/workflow-ide.md)
