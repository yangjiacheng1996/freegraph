# B33F1 示例：纯本地图渲染

```bash
.venv/bin/python harness/examples/B33F1/render_graph.py
```

输出：

- `/tmp/b33f1-graph.svg`
- `/tmp/b33f1-graph.png`

示例演示：

- `Graph` → `render_svg()` / `render_png()`；
- 条件边标签 `needs_tool`；
- metadata：`defer = True` / `__interrupt = approval`；
- 中文节点名在 PNG 中可读（Droid Sans Fallback + Baekmuk-dotum 字体集）。

渲染器本身**不写文件**；落盘由示例（调用方）完成。
