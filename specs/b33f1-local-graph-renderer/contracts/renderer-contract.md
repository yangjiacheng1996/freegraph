# Renderer Contract · B33F1 纯本地图渲染器

**Feature**: B33F1 · V1-UP · 串行第 1 步
**Status**: Frozen by this feature（Phase 1）
**Spec**: [../spec.md](../spec.md) · **Plan**: [../plan.md](../plan.md)

> 本契约是 `render_svg()` / `render_png()` / `RenderOptions` 的**唯一权威**口径。
> B23F1 与 B34F1 MUST 复用，MUST NOT 另造第二套路布局 / SVG 标识 / PNG 编码。

---

## 1. 模块与公开面

```text
src/freegraph/rendering/
├── __init__.py      # public: RenderOptions, render_png, render_svg
├── _options.py
├── _layout.py
├── _svg.py
├── _png.py
├── _font.py
└── _assets/
    ├── __init__.py
    ├── font_atlas.bin
    ├── LICENSE-DroidSans.txt
    ├── LICENSE-DroidSansFallback.txt
    └── LICENSE-Baekmuk.txt
```

**公开导入面**：

```python
from freegraph.rendering import RenderOptions, render_png, render_svg
```

- `__all__ = ["RenderOptions", "render_png", "render_svg"]`（顺序固定）。
- **不新增** `freegraph.__all__` / `freegraph.graph.__all__` /
  `freegraph.contracts.__all__` / `freegraph.contracts.graph.__all__` 的符号。
- **不新增** `Graph.draw_svg()` / `Graph.draw_png()`（B33F1 不破 `Graph` 方法面）。
- `import freegraph` / `import freegraph.graph` MUST NOT 连带加载 `freegraph.rendering`。

**层归属**：`freegraph.rendering` = **L3**；只 import 标准库 + `freegraph.contracts.graph`
（L1）。MUST NOT import L2 / L4 / L5。

---

## 2. 函数签名

```python
def render_svg(graph: Graph, *, options: RenderOptions | None = None) -> str: ...
def render_png(graph: Graph, *, options: RenderOptions | None = None) -> bytes: ...
```

| 参数 | 类型 | 规则 |
|---|---|---|
| `graph` | `freegraph.contracts.graph.Graph` | 唯一输入；`None` / 非 `Graph` ⇒ `TypeError` |
| `options` | `RenderOptions \| None` | `None` ⇒ `RenderOptions()`；非 `RenderOptions` ⇒ `TypeError` |
| 返回（SVG） | `str` | 合法 XML；UTF-8 文本；非空 |
| 返回（PNG） | `bytes` | 合法 RGB8 PNG；长度 > 0 |

- 两个入口都是**纯函数**：无文件写入 / 无网络 / 无环境变量 / 无全局可变状态。
- `render_svg` / `render_png` MUST 共用 `_layout.layout_graph()` 的同一份 `Layout`。

---

## 3. `RenderOptions`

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

**校验**：

| 字段 | 规则 | 失败 |
|---|---|---|
| 所有 `*_color` | 正则 `^#[0-9A-Fa-f]{6}$` | `ValueError` |
| `font_size` | `> 0` | `ValueError` |
| `node_padding` / `node_spacing` / `rank_spacing` / `margin` | `>= 0` | `ValueError` |
| 其它类型（如 `True` 当 int） | `bool` MUST NOT 冒充 int | `TypeError` / `ValueError` |

- 颜色**不支持**命名色 / 3 位缩写 / 8 位 alpha；只接受 `#RRGGBB`。
- `options=None` 与 `RenderOptions()` 必须产生**完全相同**的输出。

---

## 4. 输入校验

| 规则 | 失败 |
|---|---|
| `graph` 是 `freegraph.contracts.graph.Graph` | `TypeError` |
| `Node.id` 非空 `str` | `ValueError` |
| `Node.id` 唯一 | `ValueError` |
| `Edge.source` / `Edge.target` 是存在的 `Node.id` | `ValueError` |
| `Edge.source` / `Edge.target` 是 `str` | `ValueError` |
| `Edge.conditional` 是 `bool` | `ValueError` |
| `Node.metadata` 是 `Mapping` | `ValueError` |
| `Node.name` 是 `str \| None` | `ValueError` |

- 合法图（空图 / 孤立节点 / 自环 / 平行边 / 环 / 特殊字符）MUST 成功返回。
- 不合法图 MUST 显式失败；MUST NOT 静默丢节点 / 边 / 图元。
- 不写 catch-all；未预期内部异常 MUST 暴露。

---

## 5. 布局契约

> ⚠️ **2026-12-17 增量注记（T-2 · B23F1 裁定 12）**：本节自本注记起被 **§12 增量修订节**
> 增补**簇盒布局语义**（簇归属 / 簇盒几何 / 标签行 / 嵌套序 / 画布并集）；本节原条款
> **逐字保留**（拆分而不删）· 与 §12 冲突处以 §12 为准。

### 5.1 回边识别

- 按 `Graph.nodes` 顺序、`Graph.edges` 顺序做**迭代 DFS**；
- `target` 在当前 DFS 栈上 ⇒ **回边**；`source == target` ⇒ **自环**；
- 回边 / 自环不参与分层；仍逐条渲染。

### 5.2 分层

- 在去掉回边 / 自环的 DAG 上做 Kahn 最长路径：
  `rank[v] = max(rank[v], rank[u] + 1)`；
- 队列键 = `(input_index, id)` 最小堆；孤立节点 `rank = 0`；
- 环上剩余节点按输入序处理；不允许死循环 / 递归溢出。

### 5.3 节点盒

- 标签 = `Node.name or Node.id`；按 `\n` 分行；metadata 追加 `key = value` 行；
- metadata 标量口径由 L1 私有 `_metadata_entries()` 提供（`draw_mermaid` 共用；
  渲染器不复制标量 / 排序规则）；
- 长行在**最大文本宽度 480px** 处换行（按字形 advance 贪心；CJK / Latin 同法）；
- `width = max(line_width) + 2 * node_padding`；`height = len(lines) * line_height +
  2 * node_padding`；`line_height = round(26 * font_size / 16)`；最小 64×40；
- 同层按 `(input_index, id)` 排序，水平居中；层间 Y 累加「本层最大高度 + rank_spacing」。

### 5.4 边路由 / 箭头

| 类型 | 路径 |
|---|---|
| 前向（target rank > source rank） | `source.bottom_center → (sx, midY) → (tx, midY) → target.top_center` |
| 同层 / 回边 | 源右侧 → `max(源右, 目标右)+offset` 竖线 → 目标右侧 / 顶侧 |
| 自环 | 源右侧回环；箭头回源右侧 / 顶侧 |
| 平行边 | 第 n 条偏移 `n*8px`（正交段 / 竖线） |
| 条件边 | 虚线 `6 4`；`Edge.data` 非 None 时标签 |
| 箭头 | 填充三角形；尖端落目标节点边界 |
| 标签 | 路径中点附近；带背景矩形；画布边界包含标签盒 |

### 5.5 画布

- `width/height` = 节点盒 ∪ 边路径点 ∪ 标签盒 的包围盒 + `margin`；
- 空图：`32×32`；
- 所有坐标整数；不产生负坐标 / 无限画布 / 整数溢出。

---

## 6. SVG 契约

### 6.1 根与结构

```xml
<svg xmlns="http://www.w3.org/2000/svg" width="W" height="H"
     viewBox="0 0 W H" role="img" aria-label="freegraph graph">
  <defs>...</defs>
  <rect id="background" .../>
  <g id="edges">...</g>
  <g id="nodes">...</g>
</svg>
```

- 边先于节点绘制（节点覆盖边）。
- 节点顺序 = `Graph.nodes` 顺序；边顺序 = `Graph.edges` 顺序。
- 不使用 `<script>` / `<foreignObject>` / `<image>` / 外部 `href` / 远程字体 / `@import`。

### 6.2 节点组

```xml
<g id="node-0" class="node" data-node-id="...">
  <rect x="..." y="..." width="..." height="..." rx="4"
        fill="..." stroke="..." stroke-width="1.5"/>
  <text x="..." y="..." text-anchor="middle" font-family="sans-serif"
        font-size="16" fill="...">
    <tspan x="..." dy="0">label</tspan>
    <tspan x="..." dy="20">key = value</tspan>
  </text>
</g>
```

### 6.3 边组

```xml
<g id="edge-0" class="edge edge--conditional"
   data-source="..." data-target="..." data-conditional="true">
  <path d="M ... L ..." fill="none" stroke="..." stroke-width="1.5"
        stroke-dasharray="6 4" marker-end="url(#arrow-conditional)"/>
  <rect .../> <text ...>label</text>
</g>
```

- `data-conditional` 只能是 `"true"` / `"false"`。
- `data-source` / `data-target` / `data-node-id` 保存**原始字符串**（XML 转义后）。
- 条件边用 `arrow-conditional` marker；普通边用 `arrow`。

### 6.4 转义

- 文本 / 属性统一 `_escape_xml`：`&` → `&amp;`、`<` → `&lt;`、`>` → `&gt;`、
  `"` → `&quot;`、`'` → `&apos;`；
- 移除 XML 1.0 非法控制字符（保留 `\t` / `\n` / `\r`；换行在文本中拆成 `tspan`）；
- 不使用未转义的 `data-*` / `<title>` / `aria-label` 内容。

---

## 7. PNG 契约

- 颜色类型 RGB8（`bit_depth=8` / `color_type=2`）；背景不透明。
- PNG 结构：8 字节签名 + `IHDR`（13 字节）+ `IDAT` + `IEND`；每块 CRC-32 自洽。
- 每行 filter 固定 `0`；`zlib.compress(..., 9)`；无 `tEXt` / `tIME` / 随机块。
- PNG MUST 与 SVG 使用同一 `Layout`；不允许独立布局 / 独立 canvas 尺寸逻辑。
- 文本使用 `_font.py` 的内置 atlas；不读系统字体。
- `font_size != 16` 时按 `font_size/16` 做确定性最近邻缩放。
- 未覆盖 codepoint ⇒ 内置 `?` / 方块字形；保持节点框 / 边不丢失。

---

## 8. 字体资产契约

详见 [font-atlas-contract.md](./font-atlas-contract.md)。

- 源字体：Droid Sans + Droid Sans Fallback（Apache-2.0，Android / Google）+ Baekmuk-dotum（BSD-3-Clause，韩文补充）。
- 包内只有 16px 字体 / 18×22 1-bit `font_atlas.bin` + 三份 license；源 TTF 在 `harness/assets/fonts/`，
  不进发行包。
- `THIRD_PARTY_NOTICES` §1 登记；包内 license 文件随 wheel / sdist。
- 不读系统字体 / 不读环境变量 / 不下载字体。

---

## 9. 确定性与失败信号

| 项 | 契约 |
|---|---|
| 同 `Graph` + 同 `RenderOptions` | SVG / PNG 字节一致（同 Python / zlib 版本） |
| `PYTHONHASHSEED` 不同 | 输出一致 |
| 时间 / 进程 id / locale | MUST NOT 影响输出 |
| 跨平台 | 布局 / 像素语义一致；zlib 压缩字节差异登记 |
| 非法 options / 图 | `ValueError` / `TypeError`，不静默 |
| 合法图 | 永不抛 |
| 并发 / 重入 | 成功；无模块级可变缓存 / 临时文件 |

---

## 10. 与 B23F1 / B34F1 的边界

- **B33F1**：只交付 `freegraph.rendering`；`Graph.draw_mermaid_png()` 保持占位；
  `Graph.draw_mermaid()` 字节不变。
- **B23F1**：`Graph.draw_mermaid_png(self) -> bytes` MUST 调用
  `freegraph.rendering.render_png(self)`；默认 `RenderOptions()`；MUST NOT 重新实现布局 /
  PNG 编码 / 字体；旧 spec 的「以 `draw_mermaid()` 文本为唯一图源」由本契约取代。
  > ✅ **2026-12-17 接线兑现注记（B23F1 增量 · 串行步 26）**：本条已由 B23F1 真实渲染
  > 增量兑现——`draw_mermaid_png` 方法体内**函数级惰性** `from freegraph.rendering
  > import render_png`（调用时加载 · G1 惰性不变量保持）；L1 → L3 的层例外 =
  > `png-wiring-L1-L3`（层注册表 + G2 `PNG_WIRING_EXCEPTED` 同口径 · 裁定 13 · T-3）。
- **B34F1**：若复用 SVG 静态视图，MUST 使用本契约 §6.3 的 `data-*` 标识；
  MUST NOT 另造私有 JSON 或改 SVG 结构。

---

## 11. 明确不做

- 不改 `Graph.draw_mermaid()` / `Graph.draw_mermaid_png()`。
  > ⚠️ **2026-12-17 边界注记**：本条约束的是 **B33F1 自身不改**这两个方法；
  > B23F1 增量（串行步 26）对 `draw_mermaid_png` 的接线改动归 B23F1（§10 · T-3）。
- 不加 `Graph.draw_svg()` / `Graph.draw_png()`。
- 不做子图 `xray` 展开 / 折叠（B27F1）。
  > ⚠️ **2026-12-17 边界注记**：**簇盒布局（§12）≠ 子图展开 / 折叠**——簇盒只是
  > 把「已有 `:` 前缀节点的分组」**可视化**（背景盒 + 标签），不改变节点的展开语义、
  > 不提供展开 / 折叠交互（那仍归 B27F1 / B34F1 边界）。
- 不做交互式 IDE / 前端（B34F1）。
- 不做上游完整样式参数族（`curve_style` / `node_colors` / `frontmatter_config` /
  `proxies` / `draw_method` / `output_file_path` / `base_url` / `max_retries` 等）。
- 不做 PDF / JPEG / WebP / GIF。
- 不落盘 / 不写临时文件 / 不读系统字体 / 不读环境变量 / 不联网。

---

## 12. 2026-12-17 增量修订节：簇盒布局（T-2 · B23F1 裁定 12 · 拆分而不删）

> 权威 = `specs/b23f1-draw-mermaid-png-offline/spec.md` 增量节（裁定 12 · FR-023）+
> `plan.md` 增量节 D-14…D-16 + `research.md` §4。**本节增补 §5 / §6 / §7**；
> 原条款逐字保留，冲突处以本节为准。

### 12.1 簇归属（D-14 · 图源同构）

- 簇 = 节点 id 的 **`:` 前缀链**（复用 L1 私有 `_cluster_ancestors` ·
  `contracts/graph.py`——与 `Graph.draw_mermaid()` 的结构簇框**同一算法**）；
- **无 xray 特判**：用户自定义 id 自带 `:` 同样成簇（= `draw_mermaid` 既有口径）；
  **无 `:` 前缀节点的图 MUST 无簇**（`clusters = ()` ⇒ 输出与本修订前**逐字节相同**）；
- 簇序 = 前缀在 `Graph.nodes` 中的**首现顺序**（确定性 · 与 `draw_mermaid` D-21 同款）；
- **末段重名** ⇒ `_validate` 预扫描抛 `ValueError`（文案与 `draw_mermaid` 同判词
  `Duplicate subgraph cluster name ...`）——失败信号与文本面一致（FR-026）。

### 12.2 簇盒几何（D-15）

- **层内排序键** = `(簇首现序 or -1, input_index, id)`（同簇成员同层相邻 ⇒
  兄弟簇盒不交叠；无簇图排序键退化为 `(−1, input_index, id)` = 原序）；
- **簇盒** = 成员节点盒并集包围盒 + `cluster_padding`（**模块级私有常量** ·
  MUST NOT 新增 `RenderOptions` 字段——公开快照零改动）+ **顶部标签行**
  （标签 = `prefix.rsplit(":", 1)[-1]` · 字体图集渲染 · 未覆盖 codepoint 走
  fallback 字形）；
- **嵌套簇** = 父盒先算 / 先画，子盒后算 / 后画（painter 序 外→内）；
- **边路由不变**（§5.4 逐字有效）：边仍按节点盒路由，簇盒 = **背景层**
  （绘制在边与节点之下）；
- **画布** = 节点 ∪ 簇盒 ∪ 边路径 ∪ 标签盒 的并集 + `margin`（§5.5 的扩展 ·
  空图 32×32 不变）。

### 12.3 SVG / PNG 绘制契约（D-16）

- **绘制序**（两出口一致 · 同一 `Layout`）：背景 → **簇盒（外→内）** → 边 → 节点；
- SVG：新增 `<g id="clusters">`（插在 `<g id="edges">` **之前**）；每簇
  `<g data-cluster-id="<原始前缀>">`（XML 转义照 §6.4）+ `<rect>` + 标签 `<text>`；
  `data-cluster-id` 保存**原始字符串**（B34F1 消费口径 · §6.3 `data-*` 纪律同款）；
- PNG：簇盒 = 矩形填充 + 描边（直角 · 位图无圆角原语）+ 标签位图文本；
  RGB8 / filter 0 / `zlib.compress(...,9)` / 块序 `IHDR`+`IDAT`+`IEND` / 无附属块
  （§7 逐字不变）。

### 12.4 不变量增补

| 项 | 契约 |
|---|---|
| 无 `:` 前缀图 | `clusters = ()` ⇒ SVG / PNG 与本修订前**逐字节相同**（回归锚 · B23F1 T049⓪ 夹具） |
| 确定性 | 簇序 / 成员序 / 盒坐标全部由输入序决定（§9 不变量对簇盒同样成立） |
| 纯函数 | 簇派生无全局状态 / 无缓存（`_cluster_groups` 为纯函数） |
| 零新增公开符号 | `ClusterBox` / `clusters` 均为 `_layout` 内部符号；`rendering/__init__.py` 公开面不变 |
