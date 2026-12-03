# Data Model · B33F1 纯本地图渲染器（SVG / PNG）

**Feature**: B33F1 · V1-UP · 串行第 1 步
**Spec**: [spec.md](./spec.md) · **Plan**: [plan.md](./plan.md)

> 本文件冻结渲染器的**输入 / 中间几何 / 输出**形状。除 `RenderOptions` 与
> `render_svg` / `render_png` 外，其余均为**模块内部**数据类，不进入公开门面。

---

## 1. 输入：`Graph` / `Node` / `Edge`（L1 · 既有）

| 实体 | 字段 | 渲染器用法 |
|---|---|---|
| `Graph` | `nodes: tuple[Node, ...]` · `edges: tuple[Edge, ...]` | 唯一输入；按元组顺序渲染 |
| `Node` | `id: str` · `name: str \| None` · `metadata: Mapping[str, Any]` | `name or id` 作为标签；metadata 追加为 `key = value` 行 |
| `Edge` | `source: str` · `target: str` · `data: str \| None` · `conditional: bool` | 起止节点、条件边标签、虚线；全部逐条渲染 |

**不变式（渲染器校验）**：

| 规则 | 失败信号 |
|---|---|
| `Node.id` 非空、唯一 | `ValueError` |
| `Edge.source` / `Edge.target` 均指向存在的 `Node.id` | `ValueError` |
| `Edge` 允许自环（`source == target`）与平行边（同 `(source,target)` 多条） | 合法 |
| 空 `Graph()` 合法 | 产出最小画布 |
| `Node.metadata` 的可渲染值规则与 `draw_mermaid()` 一致 | 不可渲染值静默跳过，不失败 |

**metadata 标量口径**（与 `contracts/graph.py` 的 `draw_mermaid()` 对齐）：

- 可渲染：`str` / `int` / `float` / `bool`；由标量组成的 `list` / `tuple` / `set`
  （`set` 排序后逗号连接）。
- 不可渲染：映射 / 对象 / 嵌套容器 ⇒ 跳过该行。
- 输出顺序：保持 `metadata` 插入顺序；`defer` / `__interrupt` 等键自然出现。
- 文本行：`key = value`；SVG 与 PNG 都显示。
- **单一来源**：L1 `contracts/graph.py` 追加私有 `_metadata_entries()` 返回原始
  `(key, formatted_value)` 对；`draw_mermaid()` 与渲染器共用该 helper，渲染器不复制
  标量规则，`draw_mermaid()` 输出逐字节不变。

---

## 2. `RenderOptions`（公开纯数据类）

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class RenderOptions:
    background_color: str = "#FFFFFF"
    node_fill: str = "#D9E8FF"
    node_stroke: str = "#336699"
    text_color: str = "#1F2933"
    edge_color: str = "#52606D"
    conditional_edge_color: str = "#7C3AED"
    font_size: int = 16
    node_padding: int = 8
    node_spacing: int = 32
    rank_spacing: int = 56
    margin: int = 16
```

**校验规则（构造 / 渲染前）**：

| 字段 | 规则 | 失败信号 |
|---|---|---|
| 颜色 | `^#[0-9A-Fa-f]{6}$` | `ValueError` |
| `font_size` | `> 0` | `ValueError` |
| `node_padding` / `node_spacing` / `rank_spacing` / `margin` | `>= 0` | `ValueError` |

> `font_size` 同时用于 SVG 的 `font-size` 与 PNG 的字形缩放基准（atlas 基准 16px；
> 非 16 时确定性最近邻缩放）。默认 16。

---

## 3. 布局中间体（模块内部）

### 3.1 `TextLine`

| 字段 | 类型 | 说明 |
|---|---|---|
| `text` | `str` | 已换行的一段文本 |
| `width` | `int` | 像素宽度（由 atlas advance 计算） |
| `kind` | `Literal["label", "metadata"]` | 节点名 / metadata 行 |

### 3.2 `LayoutNode`

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | `str` | 原始节点 id（`data-node-id`） |
| `name` | `str` | `Node.name` 或 `id` |
| `lines` | `tuple[TextLine, ...]` | 标签 + metadata（换行后） |
| `rank` | `int` | 层级 |
| `x` / `y` | `int` | 左上角（整数像素） |
| `width` / `height` | `int` | 节点盒尺寸 |
| `input_index` | `int` | `Graph.nodes` 顺序（稳定排序键） |

**不变式**：同层节点矩形不重叠；`width >= 2*padding + max(line.width)`；
`height >= 2*padding + len(lines)*line_height`。

### 3.3 `Point`

`(x: int, y: int)`；所有路径点整数化。

### 3.4 `LayoutEdge`

| 字段 | 类型 | 说明 |
|---|---|---|
| `source` / `target` | `str` | 原始节点 id |
| `conditional` | `bool` | 虚线 + 条件色 |
| `label` | `str \| None` | `Edge.data` |
| `points` | `tuple[Point, ...]` | 正交路径（至少 2 点） |
| `arrow` | `tuple[Point, Point, Point]` | 箭头三角形三点 |
| `label_box` | `Box \| None` | 标签背景矩形 |
| `input_index` | `int` | `Graph.edges` 顺序 |

**不变式**：箭头尖端落在目标节点边界；`label_box` 完全在画布内；
平行边路径不重合（偏移 ≥ 8px）。

### 3.5 `Box`

`(x: int, y: int, width: int, height: int)`；用于节点 / 标签 / 画布边界。

### 3.6 `Layout`

| 字段 | 类型 | 说明 |
|---|---|---|
| `nodes` | `tuple[LayoutNode, ...]` | 按 `Graph.nodes` 顺序 |
| `edges` | `tuple[LayoutEdge, ...]` | 按 `Graph.edges` 顺序 |
| `width` / `height` | `int` | 画布尺寸（含 margin） |
| `margin` | `int` | 外边距 |

**空图**：`nodes == ()`、`edges == ()`、`width == height == 32`（最小画布）。

---

## 4. 字体模型（包内资产）

### 4.1 `Glyph`

| 字段 | 类型 | 说明 |
|---|---|---|
| `codepoint` | `int` | Unicode 码点 |
| `width` / `height` | `int` | 字形位图尺寸（≤ 18×22） |
| `advance` | `int` | 水平前进像素 |
| `bitmap` | `bytes` | 1-bit 行优先、MSB-first、每行字节对齐 |

### 4.2 `FontAtlas`

| 字段 | 类型 | 说明 |
|---|---|---|
| `cell_height` | `int` | 22 |
| `baseline` | `int` | 基线（相对 cell 顶部） |
| `line_height` | `int` | 行高（默认 26） |
| `glyphs` | `Mapping[int, Glyph]` | codepoint → glyph（只读） |
| `fallback` | `Glyph` | 未覆盖字符的 `?` / 方块 |

**加载**：`importlib.resources.files("freegraph.rendering._assets")` 读取
`font_atlas.bin`；`_assets` 是**普通子包**（含 `__init__.py`），保证 wheel / sdist 资源定位稳定；
纯标准库解析；不读系统字体 / 不读环境变量。
**生命周期**：每次渲染在局部解析，不写模块级可变缓存（满足 spec 的并发 / 重入要求）。

### 4.3 字体来源

| 项 | 值 |
|---|---|
| 字体 | Droid Sans（拉丁）· Droid Sans Fallback Full（中 / 日）· Baekmuk-dotum（韩文） |
| 来源 | Android Open Source Project / Google（Droid）· Baekmuk Project（Baekmuk） |
| 版本 | Droid 65536（本机 `fc-scan`）· Baekmuk 2.x |
| 许可证 | Apache-2.0（Droid）· BSD-3-Clause（Baekmuk） |
| 仓库源文件 | `harness/assets/fonts/DroidSans.ttf` · `DroidSansFallbackFull.ttf` · `Baekmuk-dotum.ttf`（不进发行包） |
| 包内产物 | `src/freegraph/rendering/_assets/font_atlas.bin` |
| 包内许可证 | `LICENSE-DroidSans.txt` · `LICENSE-DroidSansFallback.txt` · `LICENSE-Baekmuk.txt` |
| 覆盖 | 中文 / 日文 / 韩文 + 拉丁 + 常用符号；以 atlas codepoint 集合为准；emoji / 极罕见字回退 |

---

## 5. 输出模型

### 5.1 SVG 文档

| 元素 | 约定 |
|---|---|
| 根 | `<svg xmlns="http://www.w3.org/2000/svg" width height viewBox="0 0 W H" role="img" aria-label="freegraph graph">` |
| 背景 | `<rect id="background" width="W" height="H" fill="...">` |
| 边组 | `<g id="edges">` → `<g id="edge-<i>" class="edge [edge--conditional]" data-source data-target data-conditional>` |
| 节点组 | `<g id="nodes">` → `<g id="node-<i>" class="node" data-node-id>` |
| 边路径 | `<path d="M x y L x y ...">`；条件边 `stroke-dasharray="6 4"`；`marker-end="url(#arrow...)"` |
| 标签 | `<rect>` + `<text>`；背景不透明；文字居中 |
| 节点文本 | `<text>` + 每行 `<tspan x=... dy=...>`；`font-family="sans-serif"` |
| 外部资源 | **无** `<script>` / `<foreignObject>` / `<image>` / 外部 `href` / `@import` |

### 5.2 PNG 文档

| 项 | 约定 |
|---|---|
| 颜色类型 | RGB8（`color_type=2`）；背景不透明 |
| 块 | `IHDR` → `IDAT` → `IEND`；每块 CRC-32 |
| 压缩 | `zlib.compress(scanlines, 9)`；每行 filter 0 |
| 元数据 | 无 `tEXt` / `tIME` / 随机块 |
| 确定性 | 同 Python / zlib 版本字节一致；跨平台布局 / 像素语义一致 |

### 5.3 稳定 SVG 标识

| 标识 | 值 | 用途 |
|---|---|---|
| `data-node-id` | `Node.id` 原始字符串（XML 转义） | 节点断言 / B34F1 |
| `data-source` | `Edge.source` 原始字符串 | 边断言 |
| `data-target` | `Edge.target` 原始字符串 | 边断言 |
| `data-conditional` | `"true"` / `"false"` | 条件边断言 |
| `id="node-<i>"` / `id="edge-<i>"` | 输入索引 | 稳定引用 |
| `class="node"` / `"edge"` / `"edge--conditional"` | 固定 | CSS / 测试选择器 |

---

## 6. 渲染管线（状态转换）

```text
Graph + RenderOptions
  → validate_graph()        # duplicate id / dangling edge -> ValueError
  → validate_options()      # color / non-negative -> ValueError
  → layout_graph()          # back edges -> ranks -> boxes -> routes -> canvas
  → render_svg(layout)      # XML string
  → render_png(layout)      # RGB canvas -> PNG bytes
```

两条输出分支**共享** `layout_graph()` 的结果；不允许 SVG / PNG 各自布局。

---

## 7. 规模 / 性能假设

| 项 | 假设 / 目标 |
|---|---|
| 典型图 | ≤ 100 节点 / 200 边 |
| 性能 | SVG / PNG 均 ≤ 2 秒（CI 参考环境；软目标） |
| 画布 | 由内容包围盒 + margin 决定；空图 32×32 |
| 最大文本宽度 | 480 px（内部常量；超出换行，不裁剪） |
| 并发 | 无模块级可变状态；每次调用局部 atlas / 画布 |
| 内存 | 画布 ≤ 数 MB；atlas 约 2 MB（只读） |

---

## 8. 不做（数据模型边界）

- 不把 `Layout` / `Glyph` / `FontAtlas` 放入公开 `__all__`（仅 `RenderOptions` / 两个入口）。
- 不持久化布局 / 字体 / 渲染结果。
- 不建第二套图模型；`Graph` 是唯一输入。
- 不实现子图 `xray` 展开 / 折叠（B27F1）。
- 不实现上游样式参数族（`curve_style` / `node_colors` / `frontmatter_config` / `proxies` 等）。
