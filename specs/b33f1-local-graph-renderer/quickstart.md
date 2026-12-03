# Quickstart · B33F1 纯本地图渲染器（SVG / PNG）

**Feature**: B33F1 · V1-UP · 串行第 1 步
**Spec**: [spec.md](./spec.md) · **Plan**: [plan.md](./plan.md)
**Contracts**: [renderer-contract.md](./contracts/renderer-contract.md) ·
[font-atlas-contract.md](./contracts/font-atlas-contract.md)

> 本文件只给**可运行验证步骤**；完整实现细节见 `contracts/` 与 `tasks.md`。

---

## 1. 前置

```bash
cd /path/to/freegraph
uv venv --python 3.11
uv pip install --python .venv --group dev
uv pip install --python .venv -e .
```

- Python ≥ 3.11
- 运行时零第三方依赖
- 字体 atlas 已随包（`freegraph/rendering/_assets/font_atlas.bin`）
- 不需要浏览器 / Node / Graphviz / 网络

---

## 2. 最小示例：直接构造 `Graph`

```python
from freegraph.contracts.graph import Edge, Graph, Node
from freegraph.rendering import RenderOptions, render_png, render_svg

graph = Graph(
    nodes=(
        Node(id="__start__"),
        Node(id="llm", metadata={"defer": True}),
        Node(id="tool", metadata={"__interrupt": "approval"}),
        Node(id="__end__"),
    ),
    edges=(
        Edge(source="__start__", target="llm"),
        Edge(source="llm", target="tool", conditional=True, data="needs_tool"),
        Edge(source="tool", target="__end__"),
    ),
)

svg = render_svg(graph)
png = render_png(graph, options=RenderOptions(background_color="#F8FAFC"))

assert svg.startswith("<svg")
assert png.startswith(b"\x89PNG\r\n\x1a\n")

# 调用方自行决定是否落盘；渲染器本身不写文件
open("/tmp/b33f1-graph.svg", "w", encoding="utf-8").write(svg)
open("/tmp/b33f1-graph.png", "wb").write(png)
```

**预期**：

- `/tmp/b33f1-graph.svg` 可被浏览器 / XML 解析器打开；
- `/tmp/b33f1-graph.png` 可被图片查看器打开；
- 图中含 `__start__` / `llm` / `tool` / `__end__`，条件边为虚线并显示 `needs_tool`；
- `llm` 节点显示 `defer = True`，`tool` 节点显示 `__interrupt = approval`；
- 中文节点名在 PNG 中可读（不是 `?`）。

---

## 3. 从编译图导出

```python
from freegraph.graph import END, START, StateGraph
from freegraph.rendering import render_png, render_svg

def node(state: dict) -> dict:
    return {}

builder = StateGraph({"value": int})
builder.add_node("node", node)
builder.add_edge(START, "node")
builder.add_edge("node", END)
graph = builder.compile().get_graph()

svg = render_svg(graph)
png = render_png(graph)
```

**注意**：

- `render_svg` / `render_png` 在 `compile()` 之后、`invoke()` / `stream()` 之前即可调用；
- 不依赖运行时副作用；
- `get_graph(xray=True/False)` 返回值都可渲染。

---

## 4. 中文 / UTF-8 验证

```python
from freegraph.contracts.graph import Graph, Node
from freegraph.rendering import render_png

graph = Graph(nodes=(Node(id="中文节点"), Node(id="日本語ノード"), Node(id="한국어")))
png = render_png(graph)
```

**预期**：

- PNG 中三个节点名均可见，不是 `?` / 方块；
- emoji / 极罕见字允许回退，但节点框 / 边不丢失；
- SVG 保留完整原始文本。

**判据**：`SC-011` / `A9` —— 与 `?` 回退字形不同且像素非空。

---

## 5. 确定性验证

```bash
PYTHONHASHSEED=0 .venv/bin/python - <<'PY'
from freegraph.contracts.graph import Edge, Graph, Node
from freegraph.rendering import render_png, render_svg

g = Graph(
    nodes=(Node(id="a"), Node(id="b")),
    edges=(Edge(source="a", target="b"),),
)
print(render_svg(g) == render_svg(g))
print(render_png(g) == render_png(g))
PY

PYTHONHASHSEED=12345 .venv/bin/python - <<'PY'
# 同上，输出应与 PYTHONHASHSEED=0 的 SVG / PNG 相同（同 Python / zlib 版本）
PY
```

**预期**：两次均为 `True`；跨进程字节一致。

---

## 6. 断网 / 零出站验证

```bash
# 在无网络命名空间 / 防火墙环境中运行
.venv/bin/python - <<'PY'
from freegraph.contracts.graph import Edge, Graph, Node
from freegraph.rendering import render_png, render_svg

g = Graph(nodes=(Node(id="a"), Node(id="b")), edges=(Edge(source="a", target="b"),))
render_svg(g)
render_png(g)
print("offline render: OK")
PY
```

**预期**：输出 `offline render: OK`；无 `mermaid.ink` / 无网络请求 / 无浏览器。

---

## 7. 运行测试

```bash
# 渲染器单元测试
.venv/bin/python -m pytest tests/rendering -q

# 打包 / 字体资产 / notices
.venv/bin/python -m pytest tests/contracts/test_b33f1_package.py tests/contracts/test_b33f1_notices.py -q

# 差分（未装 langgraph 时 skip）
.venv/bin/python -m pytest tests/differential/test_parity_probe.py -q

# 全量回归
.venv/bin/python -m pytest -q
```

**预期**：

- 渲染器测试全绿；
- 中文 / PNG 结构 / SVG `data-*` / 确定性 / 边界用例全绿；
- 差分在上游缺席时 skip，不失败；
- 全量回归不低于基线 **2507 passed / 9 skipped / 0 failed**。

---

## 8. 一键验收

```bash
.venv/bin/python harness/verification/B33F1/acceptance.py
```

**退出码**：

| 码 | 含义 |
|---|---|
| `0` | PASS |
| `1` | 断言失败 |
| `2` | 环境未就绪（缺少 `freegraph` / 字体资产 / Python 版本） |

**预期**：`B33F1 acceptance: PASS`。

---

## 9. 人工验证记录

```bash
# 实施后由发起者 / 验收人填写
harness/verification/B33F1/manual-verification.md
```

五段式：

1. 验证环境（OS / Python / 命令）；
2. 验证步骤（SVG / PNG / 中文 / 断网 / 确定性）；
3. 实际输出（SVG 解析结果 / PNG 尺寸与字节数 / 中文字形结果 / 出站计数）；
4. 结论（PASS / FAIL）；
5. 遗留问题 / 备注。

---

## 10. 常见问题

| 现象 | 检查 |
|---|---|
| `ModuleNotFoundError: freegraph.rendering` | 是否 `uv pip install -e .`；包内 `_assets/font_atlas.bin` 是否存在 |
| PNG 中文全是 `?` | 字体 atlas 是否被 wheel 包含；`font_atlas.bin` 是否损坏；codepoint 是否超出覆盖范围 |
| `ValueError: duplicate node id` | `Graph.nodes` 有重复 `id`；生产者应保证唯一 |
| `ValueError: dangling edge` | `Edge.source/target` 指向不存在的节点 |
| SVG 在浏览器中空白 | 检查是否有未转义字符 / `<script>` / 外部资源；用 XML 解析器验证 |
| 两次 PNG 字节不同 | 检查是否跨 zlib 版本；同版本应一致 |
| 测试变红 | 先看是否改动了 `draw_mermaid` / `draw_mermaid_png` / 8 符号门面 / `target.py` |
