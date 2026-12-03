# Research · B33F1 纯本地图渲染器（SVG / PNG）

**Feature**: B33F1 · V1-UP · 串行第 1 步 · 无硬前置
**Date**: 2026-12-03
**Spec**: [spec.md](./spec.md) · **Plan**: [plan.md](./plan.md)

> **结论**：本 feature 无 `NEEDS CLARIFICATION`。用户已裁定「PNG 必须支持 UTF-8」并选定
> 「内置 Apache-2.0 CJK 字体资产 + BSD-3 韩文补充」；其余为上游无答案的**自研区**，本文逐条给出唯一裁定。

---

## 0. 证据边界

| 类型 | 说明 |
|---|---|
| **本仓库取证** | 既有 `Graph` / `Node` / `Edge` 契约、`draw_mermaid()`、B22F1 / B23F1 spec、基线测试计数 |
| **上游取证** | `langgraph 1.2.11` + `langchain-core 1.8.4`（仓库 `.venv`）；`路径:行号` |
| **字体取证** | 本机 `DroidSans.ttf` / `DroidSansFallbackFull.ttf` / `Baekmuk-dotum.ttf` + 对应许可证文件；外部来源 URL |
| **行业观察** | 仅用于「字体覆盖 / 渲染方案」的背景，不构成兼容性断言 |

---

## D-01 · 模块与入口

**Decision**：新增 L3 子包 `freegraph.rendering`，导出：

```python
from freegraph.rendering import RenderOptions, render_png, render_svg
```

`render_svg(graph, *, options=None) -> str` · `render_png(graph, *, options=None) -> bytes`。
B33F1 **不新增** `Graph.draw_svg()` / `Graph.draw_png()`，也不改 `freegraph.graph` 的
8 符号门面；B23F1 再调用 `render_png()` 接线 `Graph.draw_mermaid_png()`。

**Rationale**：
- 渲染器需要布局 / SVG / PNG / 字体四块实现；放进 L1 `contracts/graph.py` 会让契约层
  反向依赖渲染代码与字体资产，违反 ARCH-1。
- 模块级入口足以让 B23F1 / B34F1 复用；不为「方便」提前破 `Graph` 方法冻结面。
- 现有 `freegraph.observability` / `freegraph.persistence` 已是独立公开子包，形态一致。

**Alternatives considered**：
- 塞进 `contracts/graph.py`：破坏 L1 纯数据 / 零内部 import。
- 塞进 `_stategraph.py`：L3 单文件已经很大，且渲染器与构建器无关。
- 加 `Graph.draw_svg` / `draw_png`：需破冻结面 + 追认，本期无必要。

---

## D-02 · 布局算法：确定性分层

**Decision**：

1. 按 `Graph.nodes` 输入顺序建立节点索引；重复 id / 悬空边 ⇒ `ValueError`。
2. 按 `Graph.edges` 输入顺序建立邻接表；用**迭代 DFS**（节点输入序、边输入序）标记
   **回边**（target 在当前栈上）与**自环**。
3. 在去掉回边 / 自环的 DAG 上做 **Kahn 最长路径分层**：
   `rank[v] = max(rank[v], rank[u] + 1)`；队列用 `(input_index, id)` 最小堆保证稳定。
   孤立节点 `rank = 0`；环上剩余节点按输入序处理，保证不死循环。
4. 同层节点按 `(input_index, id)` 排序；节点盒宽度 = 最长文本行 + `2 * node_padding`，
   高度 = 行数 × 行高 + `2 * node_padding`；长标签在固定最大宽度处换行（不裁剪）。
5. 同层从左到右放置并整体居中；层间 Y 累加「本层最大高度 + `rank_spacing`」。
6. 画布 = 所有节点盒 / 边路径点 / 标签盒的并集 + `margin`；空图最小 32×32。

**Rationale**：
- 分层布局对 DAG / 扇出 / 汇合最直观；回边作为环的「反向边」画在右侧，避免死循环。
- 全部排序键显式（input_index → id），不依赖 `hash()` / dict 顺序 / 集合迭代。
- 不承诺最小边交叉；本期只要求确定性 + 可读，避免把布局器做成大工程。

**Alternatives considered**：
- 力导向：结果好看但非确定、收敛难、性能不稳。
- Graphviz / dagre：需要第三方 / 系统二进制，违反零依赖。
- 简单网格：实现最省，但扇出 / 汇合 / 环的可读性差。

---

## D-03 · 边路由

**Decision**：

| 边类型 | 路径 |
|---|---|
| 前向边（target rank > source rank） | 源节点底边中心 → 中间 Y → 目标节点顶边中心；正交三段 |
| 同层边 / 回边 | 从源右侧出发，绕到 max(源右, 目标右) + loop_offset 的竖线，再进目标右侧 / 顶侧 |
| 自环 | 源右侧小回环；箭头回到源右侧 / 顶侧 |
| 平行边 | 同 `(source, target)` 的第 n 条边在正交段 / 绕行竖线上偏移 `n * 8px` |
| 条件边 | `stroke-dasharray="6 4"`；`Edge.data` 非空时画标签 |
| 标签 | 放在路径中点附近；带背景矩形的文字盒；画布边界包含标签盒 |

**Rationale**：正交路径 + 右侧绕行在纯文本 SVG / 纯像素 PNG 上都容易实现且确定；
箭头始终落在目标节点边界，标签不越界。

**Alternatives considered**：曲线（Bézier）更美观，但纯 Python PNG 的曲线栅格化 / 虚线
采样复杂；本期以正交 + 回环为主，后续样式补再评估。

---

## D-04 · SVG 输出

**Decision**：

- 手动拼 XML 字符串；`_escape_xml` 处理 `& < > " '` 与非法 XML 控制字符；不使用
  `ElementTree` 的命名空间前缀 / 属性顺序不确定性。
- 根：`<svg xmlns="http://www.w3.org/2000/svg" width=... height=... viewBox="0 0 W H"
  role="img" aria-label="freegraph graph">`。
- `<defs>`：普通箭头 / 条件箭头两个 `<marker>`。
- 先画边（`<g id="edges">`），再画节点（`<g id="nodes">`），节点覆盖边。
- 节点组：`id="node-<i>"`、`class="node"`、`data-node-id="<原始 id>"`；
  `<rect rx="4">` + `<text>` / `<tspan>` 多行。
- 边组：`id="edge-<i>"`、`class="edge edge--conditional"`、`data-source` / `data-target` /
  `data-conditional="true|false"`；`<path>` + `marker-end`；条件边虚线；标签 `<rect>` + `<text>`。
- 无 `<script>` / `<foreignObject>` / `<image>` / 外部 `href` / 远程字体 / `@import`。
- 确定性顺序：节点按 `Graph.nodes` 顺序，边按 `Graph.edges` 顺序。

**Rationale**：稳定 `data-*` 是测试与 B34F1 的可判定锚点；手动转义避免 XML 注入；
无外部资源保证 SVG 可离线打开。

**Alternatives considered**：`xml.etree.ElementTree` 可自动转义，但命名空间前缀 /
属性顺序 / 空元素写法会引入版本差异；手动生成更可控。

---

## D-05 · PNG 编码

**Decision**：

- `PngCanvas`：RGB8 字节缓冲；`set_pixel` / `fill_rect` / `stroke_rect` / `line` /
  `dashed_line` / `polygon` / `blit_glyph`。
- 线：Bresenham；虚线：按累计长度开关；箭头：填充三角形。
- 文本：16px 字体 / 18×22 1-bit atlas 字形，按整数坐标 blit；`RenderOptions.font_size != 16` 时用
  确定性最近邻缩放。
- PNG：签名 + `IHDR`（width / height / bit_depth=8 / color_type=2 / 0 / 0 / 0）+
  `IDAT`（`zlib.compress(scanlines, 9)`）+ `IEND`；每行 filter 固定 0；每块 CRC-32。
- 无 `tEXt` / `tIME` / 随机块 / 时间戳。

**Rationale**：标准库即可编码；RGB8 足够（背景不透明）；固定 filter / 压缩级别使同
Python / zlib 版本字节一致。PNG 由与 SVG 相同的 `Layout` 光栅化，避免两套几何漂移。

**Alternatives considered**：RGBA（透明）增加复杂度且无需求；SVG→PNG 需要第三方渲染器；
Pillow / Cairo / resvg 在**运行期**违反零依赖（开发期 atlas 生成器除外）。

---

## D-06 · UTF-8 字体资产（核心决策）

**Decision**：使用 **Droid Sans**（拉丁）· **Droid Sans Fallback Full**（中 / 日）
（Android / Google，**Apache-2.0**）与 **Baekmuk-dotum**（韩文，**BSD-3-Clause**）作为
源字体；用**开发期一次性脚本**生成 **16px 字体 / 18×22 1-bit 位图字体集** `font_atlas.bin`，随包分发；
运行时只读 atlas，不解析 TTF、不读系统字体。

**取证**：

| 项 | 证据 |
|---|---|
| 本机源文件 | `DroidSans.ttf` 186 KB · `DroidSansFallbackFull.ttf` 3.9 MB · `Baekmuk-dotum.ttf` 3.0 MB |
| 字体版本 | Droid 65536（`fc-scan`）· Baekmuk 2.x |
| 许可证 | Droid → **Apache-2.0** · Copyright © Google Corp.；Baekmuk → **BSD-3-Clause** · Copyright © 1986 Kim Jeong-hwan |
| 外部来源 | Android Open Source Project / `frameworks/base`；Baekmuk Project |
| 覆盖 | 中文 / 日文 / 韩文 + 拉丁 + 常用符号；以 `fc-query` cmap 为准 |

**Atlas 格式（详见 `contracts/font-atlas-contract.md`）**：

```text
magic "FGFA" (4) | version u16 | cell_height u8 | baseline u8 | line_height u8 | count u32
entries[count]: codepoint u32 | width u8 | height u8 | advance u8 | reserved u8 | offset u32
bitmap: 1-bit rows, MSB-first, row-padded to byte
```

- 每个字形最大 18×22；Latin / CJK 共用 18×22 单元，advance 由字体决定。
- 未覆盖 codepoint ⇒ 使用内置 `?` 字形（或方块）回退；不抛异常、不丢节点。
- 16px / 18×22 1-bit 估算：约 3.5 MB（含索引），远小于运行时携带 TTF + 自研 TTF 栅格化器。
- `src/freegraph/rendering/_assets/` 是**普通子包**（含 `__init__.py`），以保证
  `importlib.resources.files("freegraph.rendering._assets")` 与 wheel / sdist 资源定位稳定。

**Rationale**：
- 用户明确要求 PNG 支持 UTF-8；ASCII-only 被拒绝。
- 运行时 TTF 解析需要 `cmap` / `glyf` / 复合字形 / 曲线 / 扫描线填充，复杂且易非确定；
  预生成 atlas 把复杂度移到开发期一次性脚本。
- 零第三方 Python 依赖；字体资产是 Apache-2.0，符合许可证白名单；`THIRD_PARTY_NOTICES`
  与包内 license 满足归属义务。
- 不读系统字体 / 不读环境变量 / 不依赖平台字体配置。

**Alternatives considered**：
- 运行时 TTF 解析：代码量 / 风险高；复合字形与 hinting 差异难保证确定性。
- 系统字体：跨平台不可控 + 违反零环境变量 / 零系统字体发现。
- Noto Sans CJK / Source Han Sans：新版本为 OFL，不在项目白名单；旧版 Apache-2.0 体积更大。
- 只做 ASCII：用户明确拒绝。

---

## D-07 · 确定性与字节一致性

**Decision**：

- 布局：显式排序键；无 `hash()` / 随机 / 时间 / 进程 id / locale。
- SVG：字符串顺序固定；无时间戳 / 随机 id。
- PNG：固定 filter / 压缩级别 / 无元数据块；同 Python / zlib 版本字节一致。
- 跨平台：布局与像素语义一致；若 zlib 实现差异导致压缩字节不同，验证记录登记，
  不改变布局 / 像素语义。

**Rationale**：可复现、可快照、可缓存；`PYTHONHASHSEED` 差异不能影响输出。

**Alternatives considered**：只用同进程缓存比较（不可靠）；跨平台强制字节一致（需自研
DEFLATE / 存储块，收益低）。

---

## D-08 · 失败信号

**Decision**：

| 输入 | 行为 |
|---|---|
| 非法 `RenderOptions`（颜色非 `#RRGGBB` / 负数间距 / 字号 ≤ 0） | `ValueError` |
| 重复节点 id / 悬空边 / 非字符串 id | `ValueError` |
| 合法 `Graph`（空图 / 退化图 / 特殊字符 / 环 / 自环） | 成功返回 |
| 未预期内部错误 | 不 catch-all；异常暴露 |

**Rationale**：显式失败优于静默丢图元；合法图必须永不因标签字符 / 环 / 空图失败。

**Alternatives considered**：静默跳过坏边（会隐藏生产者 bug）；catch-all 返回空图
（伪装成功，违反可诊断性）。

---

## D-09 · 打包 / 层注册 / 门禁

**Decision**：

- `layer-registry.md` 追加 `src/freegraph/rendering/` = **L3**（只追加，不改既有条目）。
- 新 `.py` 文件全部带署名头（G30）；新测试文件同样。
- `THIRD_PARTY_NOTICES` §1 追加 Droid Sans / Droid Sans Fallback（Apache-2.0）与 Baekmuk-dotum（BSD-3-Clause）行。
- 包内 `_assets/font_atlas.bin` + `LICENSE-DroidSans.txt` / `LICENSE-DroidSansFallback.txt` / `LICENSE-Baekmuk.txt`；源 TTF 放
  `harness/assets/fonts/`（仓库内，不进发行包）。
- `pyproject.toml` 不新增运行时依赖 / extra；字体资产不是 Python 依赖。
- wheel 纯度门禁允许 `freegraph/**` 内任意包文件；新增 B33F1 专项测试断言 atlas + license
  在 wheel 内，且 sdist 不含 `harness/`。

**Rationale**：G25 要求所有模块登记层归属；G30 要求署名头；Apache-2.0 要求随分发保留
许可声明。

**Alternatives considered**：把字体放 `harness/` 只在仓库、不进 wheel ⇒ 运行时读不到；
把 `THIRD_PARTY_NOTICES` 放进 wheel ⇒ 违反 B24F1 纯度门禁；包内 license 文件是合规折中。

---

## D-10 · metadata 单一来源

**Decision**：在 L1 `contracts/graph.py` 追加**私有** `_metadata_entries(metadata)`，返回
原始 `(key, formatted_value)` 对；`draw_mermaid()` 的 `_metadata_lines()` 与渲染器共用它。
渲染器不复制标量规则；`draw_mermaid()` 输出逐字节不变（既有快照 / 测试守卫）。

**Rationale**：`str` / `int` / `float` / `bool` / 标量 list / tuple / set 的判定与排序规则
有两处实现会漂移；单一 helper 是原则 XII 的最小落点。

**Alternatives considered**：渲染器复制 10 行规则（易漂移）；渲染器 import `_metadata_lines`
（返回 mermaid 转义文本，不能直接用于 SVG / PNG）。

---

## D-11 · B23F1 接线边界

**Decision**：B33F1 只交付渲染器；B23F1 调用 `render_png(self)` 替换
`Graph.draw_mermaid_png()` 的占位实现；B33F1 不改该方法、不改 `draw_mermaid()`。
B23F1 旧 spec 中「以 `draw_mermaid()` 文本为唯一图源」由 B33F1 的「直接读 `Graph`」取代，
B23F1 落地时回溯修订。

**Rationale**：保持公开面冻结；让真实 PNG 的离线 / 无参调用 / 回归验收集中在 B23F1。

**Alternatives considered**：B33F1 顺手接线 `draw_mermaid_png` ⇒ 破坏 B23F1 的
「真实渲染」边界与公开面冻结。

---

## D-12 · 测试与验收

**Decision**：

- 单元：布局 / SVG / PNG / 字体 / 文本 / 离线 / 确定性 / 边界。
- 差分：D-01…D-10（节点 / 边集合、条件边、离线、PNG 合法性、确定性、零出站、样式面、
  Unicode、类型来源）。
- 一键验收：`harness/verification/B33F1/acceptance.py`，退出码 0/1/2。
- 人工：`manual-verification.md` 五段式（环境 / 步骤 / 实际输出 / 结论 / 遗留）。
- 基线：**2507 passed / 9 skipped / 0 failed / 176.20s**（2026-12-03 · `.venv`）。

**Rationale**：每条 FR / SC 有可判定出口；字体 / 中文用「与 `?` 回退字形不同 + 像素非空」
判定，不依赖人眼。

**Alternatives considered**：只做截图人工看 ⇒ 不可自动化；只断言返回非空 ⇒ 无法证明
真实图结构 / 中文字形。

---

## E. 关键实测 / 取证记录

| # | 证据 | 结果 |
|---|---|---|
| E-01 | 基线全量测试 | `2507 passed, 9 skipped` · `176.20s` |
| E-02 | 现有 `Graph.draw_mermaid()` | 纯本地文本；`graph TD;` + 节点 / 边 / 条件边 / metadata |
| E-03 | 现有 `Graph.draw_mermaid_png()` | 64×64 固定占位 PNG；B33F1 不改 |
| E-04 | 源字体文件 | `DroidSans.ttf` 186 KB · `DroidSansFallbackFull.ttf` 3.9 MB · `Baekmuk-dotum.ttf` 3.0 MB |
| E-05 | 字体许可证 | Droid → Apache-2.0 · Google Corp.；Baekmuk → BSD-3-Clause · Kim Jeong-hwan |
| E-06 | 上游 PNG 默认路径 | `graph_mermaid.py:463` `https://mermaid.ink`；`:494-505` `requests.get` |
| E-07 | 上游 Pyppeteer 路径 | `graph_mermaid.py:374-443` 浏览器 + CDN mermaid.js |
| E-08 | 上游 Graphviz 路径 | `graph.py:531-578` `draw_png`（可选 Graphviz） |
| E-09 | 上游样式参数 | `graph.py:635-650` 参数族；B33F1 只做最小 `RenderOptions` |
| E-10 | 现有零依赖承诺 | `pyproject.toml` `dependencies = []`；G3 断言空闭包 |

---

## 结论

所有设计点已关闭；无 `NEEDS CLARIFICATION`。下一步按 `/speckit.tasks` 拆分为可勾选任务，
先落 L3 模块 / 布局 / SVG / PNG / 字体资产，再补差分 / 验收 / 文档 / 基线回归。
