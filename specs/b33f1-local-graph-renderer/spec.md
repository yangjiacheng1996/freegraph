# Feature Specification: B33F1 · 纯本地图渲染器（SVG / PNG）

**Feature Branch**: `b33f1-local-graph-renderer`

**Created**: 2026-12-03

**Status**: Draft

**Input**: User description: "B33F1 · 纯本地图渲染器（SVG / PNG）—— 交付一个完全本地、零第三方依赖、源码内置的图渲染器：直接读取 freegraph 自有的 `Graph`（节点 / 边 / 条件边 / 节点 metadata），先用确定性布局算出几何，再分别输出 SVG 文本与合法 PNG 字节。它不解析 mermaid 文本，不引入 mermaid.js，不启动浏览器 / Node / Graphviz，不访问任何网络。本 feature 只交付渲染内核；把 `Graph.draw_mermaid_png()` 从占位图升级为真实图，仍由 B23F1 接线。"

> **定位**：本 feature 是 `COMPAT.md` 串行实施顺序的**第 1 步（V1-UP · 可视化快赢）**，
> 无硬前置。它是 freegraph 的**渲染内核**，不是公开门面的一部分；`Graph.draw_mermaid_png()`
> 的真实渲染接线归 **B23F1**（串行第 26 步）。本 feature **MUST NOT** 改动
> `Graph.draw_mermaid()` 的文本输出，也 **MUST NOT** 改动 `Graph.draw_mermaid_png()` 的
> 现有占位语义。

> **上游版本钉住**：`langgraph` **1.2.11** + `langchain-core` **1.8.4**（取证于 2026-12-03 ·
> 仓库 `.venv`）。换版本 MUST 重新核实全部 `路径:行号` 与差分断言（宪法原则 XI）。

---

## 承接条款（上游 feature / 裁定 → 本 feature）

> 宪法「跨 feature 承接的接线通则」：上游 feature 指名本 feature 的跨 feature 义务
> MUST 在本 spec 落成 **FR + 裁定**；**只接线 · MUST NOT 新增门禁编号 · MUST NOT 放宽判据**。

| # | 承接方 | 里程碑 | 动作 | 来源 | 本 spec 落点 |
|---|---|---|---|---|---|
| **H-1** | **COMPAT.md → B33F1** | **V1-UP** | **新增纯本地渲染器**：`Graph` → SVG / PNG；源码内置、零第三方依赖、**不引 mermaid.js / 浏览器 / Graphviz**；`B23F1` 的真实渲染依赖本 feature。 | `COMPAT.md` 的 **B33F1** 行 · `## 4. 串行实施顺序` 第 **1** 步 · `## 4.3 依赖边` 的 `B33F1 → B23F1` | FR-001 … FR-024 · SC-001 … SC-011 |
| **H-2** | **B22F1 → B33F1** | **M2** | **图数据与 metadata 口径**：渲染器 MUST 复用 `Graph` / `Node` / `Edge` 的既有语义与 `draw_mermaid()` 的 metadata 标量格式（`defer` / `__interrupt` / 自定义标量行）；MUST NOT 另造节点名映射；MUST NOT 改动 `draw_mermaid()` 的字节输出。 | `specs/b22f1-get-graph-mermaid/` · `src/freegraph/contracts/graph.py` 的 `draw_mermaid()` | FR-007 · FR-008 · FR-020 |
| **H-3** | **B2F1 / B2F2 → B33F1** | **M1** | **公开面冻结**：`freegraph.graph` 仍恰 **8** 个符号；本 feature MUST NOT 改字段 / 构造签名 / 不可哈希 / `__all__`；渲染器作为**独立 L3 模块**追加，MUST NOT 塞进顶层门面或 `freegraph/__init__.py`。 | `specs/b2f1-contracts-protocols/contracts/public-api.md` · `specs/b2f2-public-api-facade/` | FR-006 · FR-020 · SC-009 |
| **H-4** | **B3F1 / 宪法 → B33F1** | **V1-UP** | **零出站 / 零依赖 / 零环境变量**：基础安装零第三方依赖；`mermaid.ink` 在网络层黑名单；渲染路径 MUST NOT 存在网络代码、环境变量读取、临时文件或系统字体发现。 | 宪法原则 I / III / IX · 立项书 §9.1 · `harness/prompts/图框架终点.md` 第 3 条 | FR-016 · FR-017 · FR-021 · FR-022 · SC-004 |

---

## 下游承接条款（本 feature → 下一棒）

> 本 feature 冻结「布局 + SVG / PNG 渲染 + `RenderOptions` + 稳定 SVG 标识」这组跨 feature
> 接口。**只接线 · 逐条最小改动**。

| # | 承接方 | 里程碑 | 动作 | 本 spec 落点 |
|---|---|---|---|---|
| **D-1** | **B33F1 → B23F1** | **U4（步 26）** | B23F1 MUST 调用本 feature 的 `render_png()` 生成真实 PNG；MUST NOT 重新实现布局 / 光栅化 / PNG 编码；MUST NOT 改回 `mermaid.ink` / 浏览器 / Graphviz。 | FR-003 · FR-004 · SC-008 |
| **D-2** | **B33F1 → B23F1** | **U4（步 26）** | B23F1 的真实渲染 MUST 以 `Graph` 为输入；B23F1 旧 spec 中「以 `draw_mermaid()` 文本为唯一图源」的口径由本 feature **取代**，B23F1 落地时 MUST 回溯修订该条。 | FR-007 · FR-020 |
| **D-3** | **B33F1 → B23F1** | **U4（步 26）** | B23F1 MUST 保持 `draw_mermaid_png()` 的无参调用点兼容与离线不阻断；默认使用 `RenderOptions()`；上游样式参数族仍不在本期范围。 | FR-005 · FR-019 |
| **D-4** | **B33F1 → B34F1** | **U4（步 28）** | B34F1 若复用 SVG 静态视图，MUST 依赖本 feature 冻结的 `data-node-id` / `data-source` / `data-target` / `data-conditional` 标识，MUST NOT 另造一套私有 JSON 或改 SVG 结构。 | FR-013 · SC-001 |

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 断网也能把图渲染成图片 (Priority: P1)

作为内网 / 断网环境的用户，我想对任意一张 `Graph` 调用渲染器得到 SVG 或 PNG，
而不是看到 `ValueError: Failed to reach https://mermaid.ink API`，也不需要安装浏览器 /
Node / Graphviz。

**Why this priority**: 这是「可视化快赢」的最小价值面，也是零出站承诺最直接的体现。
没有 P1，后续「真实图结构」「确定性」「可被 IDE 复用」都无从谈起。

**Independent Test**: 在**禁止出站**的环境（断网 CI 任务 / socket 监测夹具）中，对一张
含业务节点、普通边、条件边的 `Graph` 分别调用 `render_svg()` 与 `render_png()`，断言：
调用不抛异常、返回类型分别为 `str` / `bytes`、长度 > 0，且「框架出站 = 0」。

**Acceptance Scenarios**:

1. **Given** 一张含业务节点与条件边的 `Graph`，**When** 在全部网络接口不可用的环境中调用
   `render_svg()`，**Then** 返回可被 XML 解析器解析的 SVG 文本，且调用成功。
2. **Given** 同一张 `Graph`，**When** 在全部网络接口不可用的环境中调用 `render_png()`，
   **Then** 返回非空、结构合法的 PNG 字节。
3. **Given** socket 监测夹具（只观测、不阻断），**When** 调用任一渲染入口，**Then**
   「框架出站 = 0」，且不产生临时文件 / 不读取环境变量。

---

### User Story 2 - 图片必须真实反映图结构 (Priority: P2)

作为维护者 / 评审者，我希望看到的是**这张图本身**：全部业务节点、`__start__` / `__end__`、
普通边、条件边、节点声明的多目标边、节点 `metadata`（`defer` / `__interrupt` / 自定义）
都在图上，而不是一张固定的示意图标。

**Why this priority**: 只有「真实反映图结构」，渲染器才对评审、文档、排障和后续 IDE
有实际价值；否则只是把 B23F1 的占位图换了一个画法。

**Independent Test**: 构造一张同时含普通边、条件边、多目标边、自环、`__start__` / `__end__`
与 metadata 的图；渲染 SVG 后逐项断言节点名、边端点、条件边标签、metadata 行均存在；
渲染 PNG 后断言其尺寸 / 像素内容会随图结构变化。

**Acceptance Scenarios**:

1. **Given** 一张图含业务节点 `a` / `b`、`__start__` / `__end__`，**When** 调用 `render_svg()`，
   **Then** SVG 中能找到全部节点名与 `__start__` / `__end__` 的可判定标识。
2. **Given** 一张图含普通边与条件边（`Edge.conditional=True`，`Edge.data` 非空），
   **When** 调用 `render_svg()`，**Then** 普通边为实线、条件边为虚线且标签可见。
3. **Given** 一张图含节点声明的多目标边（`a→b`、`a→c`）与 join 边，**When** 渲染，
   **Then** 每条边都单独出现，MUST NOT 合并成一条。
4. **Given** 节点 metadata 含 `defer=True` / `__interrupt` / 自定义标量值，**When** 渲染 SVG，
   **Then** 这些 `key = value` 行可见；不可渲染的映射 / 对象 / 嵌套容器被跳过。
5. **Given** 同一张含中文节点名与 metadata 的图，**When** 调用 `render_png()`，
   **Then** 节点名与 metadata 以内置 CJK 字体渲染为可读字形，MUST NOT 默认退化为 `?`。

---

### User Story 3 - 输出可复现、可测试、可被下游消费 (Priority: P3)

作为测试 / IDE 开发者，我希望同一张图得到**字节完全相同**的 SVG / PNG，且 SVG 带有
稳定的节点 / 边标识，便于断言、缓存和后续可交互 UI 复用。

**Why this priority**: 不可复现的输出无法做快照测试；没有稳定标识，B34F1 只能重新解析
渲染结果，违背「渲染器是唯一几何来源」的分层设计。

**Independent Test**: 同一张图连续渲染两次、在新进程中用不同 `PYTHONHASHSEED` 渲染，
断言 SVG / PNG 字节相等；解析 SVG，断言每个节点 / 边都有稳定的 `data-*` 标识。

**Acceptance Scenarios**:

1. **Given** 同一张图与同一 `RenderOptions`，**When** 连续两次调用 `render_svg()` /
   `render_png()`，**Then** 两次输出逐字节相等。
2. **Given** 同一张图，**When** 在 `PYTHONHASHSEED` 不同的两个子进程中渲染，**Then** 输出相等。
3. **Given** 任意 SVG 输出，**When** 检查节点 / 边组，**Then** 每个节点带 `data-node-id`，
   每条边带 `data-source` / `data-target` / `data-conditional`，且组的 `class` / `id` 稳定。
4. **Given** 同一张图，**When** 以不同 `RenderOptions`（如背景色 / 节点填充色）渲染，
   **Then** 输出按选项变化，但节点 / 边集合不变。

---

### Edge Cases

- **空图**：`Graph()` 无节点无边时，MUST 产出合法 SVG / PNG（最小画布），MUST NOT 抛异常。
- **仅含 `__start__` / `__end__` 的退化图**：MUST 正常渲染，MUST NOT 因特殊节点名而失败。
- **自环**：节点 `a` 有 `a→a` 的边；MUST 以可见回环渲染，MUST NOT 退化成点或消失。
- **平行边**：`a→b` 有两条边（含条件边 / 普通边混合）；MUST 逐条可见、错开，MUST NOT 合并。
- **环**：`a→b→c→a`；布局 MUST 确定性完成，MUST NOT 死循环或溢出。
- **孤立节点**：无任何入边 / 出边的节点 MUST 仍出现在图上。
- **条件边无标签**：`Edge.conditional=True` 且 `Edge.data is None`；MUST 画虚线，MUST NOT 抛异常。
- **条件边有标签**：标签 MUST 显示，标签不得被画布裁掉。
- **多目标边 / join 边 / 终结 `END` 边**：MUST 逐条保留，MUST NOT 只画静态边。
- **metadata 不可渲染值**：映射 / 对象 / 嵌套容器 MUST 静默跳过，MUST NOT 让整张图失败。
- **特殊字符 / 换行 / 控制字符**：节点名 / 边标签含 `& < > " '`、换行、控制字符时，
  SVG MUST 合法且不注入标签，PNG MUST 不崩溃。
- **中文 / emoji**：SVG MUST 输出完整文本；PNG MUST 使用内置 Droid Sans + Droid Sans Fallback（Apache-2.0）与 Baekmuk-dotum（BSD-3，韩文补充）把
  中文 / 日文 / 韩文 + 拉丁 + 常用符号渲染为可读字形，MUST NOT 默认退化为 `?`；
  emoji / 极罕见字按契约回退，MUST NOT 抛异常，MUST NOT 静默删掉整个节点。
- **超长标签 / 大图**：100 节点 / 200 边 MUST 在软目标时间内完成；超长标签不得导致
  无限画布或整数溢出。
- **非法 `RenderOptions`**：非法颜色（非 `#RRGGBB`）、负数间距 / 字号 MUST 显式抛
  `ValueError`，MUST NOT 静默回退。
- **不一致图数据**：悬空边（端点不存在）、重复节点 id MUST 显式抛 `ValueError`，
  MUST NOT 静默丢图元。
- **并发 / 重入调用**：MUST 成功，MUST NOT 使用模块级可变缓存或写临时文件。
- **B23F1 尚未接线**：本 feature 交付后，`Graph.draw_mermaid_png()` MUST 仍保持原占位行为；
  真实渲染只在 B23F1 落地后改变。

---

## Upstream Parity *(mandatory — 宪法原则 XI「上游优先」)*

**Upstream version**: `langgraph` **1.2.11** + `langchain-core` **1.8.4**
（取证于 2026-12-03 · 仓库 `.venv`）。换版本 MUST 重新核实全部 `路径:行号` 与差分断言。

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | PNG 渲染的挂载位置 | `langchain_core/runnables/graph.py:635`（1.8.4）`Graph.draw_mermaid_png` | B33F1 交付**模块级** `render_png()`；B23F1 再把它接到 `Graph.draw_mermaid_png()` | **DIFF（形态）** | 本 feature 只做渲染内核；公开方法接线归 B23F1，避免提前破公开面 |
| P-02 | 渲染输入 | `graph.py:689-695` 先把 `draw_mermaid()` 文本交给渲染器；`graph_mermaid.py:317` 接收 `mermaid_syntax` | 直接读取 `Graph.nodes` / `Graph.edges`；MUST NOT 解析 mermaid 文本 | **DIFF（自研区）** | mermaid 文本是给人和第三方工具看的；解析它会把渲染器绑死在一种文本方言上 |
| P-03 | 默认渲染路径 | `graph_mermaid.py:463` 默认 `https://mermaid.ink`；`:494-505` 用 `requests.get` 取图 | 纯本地布局 + 光栅化；零网络代码、零出站 | **STRICTER** | 宪法原则 I / III；`mermaid.ink` 是网络层黑名单 |
| P-04 | 本地浏览器路径 | `graph_mermaid.py:374-443`（Pyppeteer + 浏览器 + CDN mermaid.js） | MUST NOT 使用浏览器 / Node / CDN；只用标准库 | **DIFF（自研区）** | 零第三方运行时依赖；浏览器二进制不可接受 |
| P-05 | Graphviz 路径 | `graph.py:531-578`（`draw_png` · 可选 Graphviz） | 不实现 `draw_png` 依赖；B33F1 直接自研渲染 | **DIFF（自研区）** | Graphviz 是系统二进制依赖，破坏零依赖承诺 |
| P-06 | 上游样式参数 | `graph.py:635-650`：`curve_style` / `node_colors` / `wrap_label_n_words` / `output_file_path` / `draw_method` / `background_color` / `padding` / `max_retries` / `retry_delay` / `frontmatter_config` / `base_url` / `proxies` | 只提供最小 `RenderOptions`（颜色 / 字号 / 间距 / margin）；不实现上游完整参数族 | **DIFF（范围）** | 本期目标是真实、确定、零出站的渲染内核；样式参数族归后续 B23F1 / B22F1 的样式补 |
| P-07 | 文件输出 | `graph_mermaid.py:437-439`（Pyppeteer 写文件）、`:504-505`（API 写文件）、`graph.py:641`（`output_file_path`） | 只通过返回值交付；MUST NOT 写文件 / 临时文件 | **DIFF（范围）** | 零文件副作用；调用方自行决定是否落盘 |
| P-08 | PNG 返回类别 | `graph.py:635` 注解 `-> bytes`（1.8.4） | `render_png()` 返回内置 `bytes` | **SAME** | PNG 与上游调用面一致 |
| P-08b | SVG 输出 | 上游无 `Graph.draw_svg` / `render_svg` 公开输出 | `render_svg()` 返回 `str` | **DIFF（新增能力）** | SVG 是本 feature 的追加输出，供 B34F1 / 人类评审使用 |
| P-09 | 节点 / 边语义 | `graph_mermaid.py:86` 的 `draw_mermaid(nodes, edges, …)` 消费完整节点 / 边集合 | 直接消费 `Graph.nodes` / `Graph.edges`；全部节点、边、条件边、多目标边 MUST 保留 | **SAME（语义）** | 渲染结果必须真实反映图结构 |
| P-10 | 字节级确定性 | 上游经外部 API / 浏览器渲染，**不承诺**字节级确定性 | 同图同选项 MUST 字节一致（同一 Python / zlib 版本） | **STRICTER** | 可复现、可快照、可缓存；外部服务 / 浏览器不可控 |
| P-11 | PNG 结构合法性 | 上游返回浏览器 / 服务生成的 PNG（通常合法） | MUST 满足 PNG 规范（签名 + `IHDR` + `IDAT` + `IEND` + CRC） | **SAME（判据）** | 下游需要可解码的图片 |
| P-12 | 文本 / 字体能力 | 上游浏览器 / Mermaid 使用系统 / 浏览器字体，支持 Unicode | SVG 完整支持 Unicode；PNG **MUST 支持 UTF-8**：内置 **Droid Sans + Droid Sans Fallback（Apache-2.0）** 与 **Baekmuk-dotum（BSD-3，韩文补充）** 字体资产，保证中文 / 日文 / 韩文 + 拉丁 + 常用符号可读；emoji / 极罕见字按契约回退；MUST NOT 以「仅 ASCII + `?`」交付 | **DIFF（字体资产形态）** | 用户 2026-12-03 裁定 PNG 必须支持 UTF-8；零第三方 Python 依赖、零系统字体发现；字体资产登记 `THIRD_PARTY_NOTICES` |
| P-13 | 子图 / `xray` 布局 | `get_graph(xray=True)` 可展开子图（子图渲染归 B27F1） | 只渲染 `Graph` 中实际存在的节点与边；不做子图专门展开 / 折叠 | **DIFF（范围）** | 子图属 B27F1；渲染器不越界实现子图布局 |
| P-14 | 依赖与类型来源 | 上游依赖 `langchain-core`（PNG 路径还依赖 `requests` / 可选 `pyppeteer`） | 自有 `Graph`；只用标准库；MUST NOT import `langchain*` / `langgraph*` / `langsmith*` | **DIFF** | 原则 I / II / IX；基础安装零第三方依赖 |

### 差分场景组 *(mandatory)*

> **落点**：`tests/differential/parity_probe.py`（新用例）⇒ **CI 的 Linux 全量档真跑**
> （上游缺席即 skip · 上游或网络缺席时对应断言 skip · 沿用 B5F2 的「缺席即 skip」纪律）。
> 上游对照只断言**可判定的结构 / 语义集合**；MUST NOT 断言 PNG 像素或字节与上游相等。

| # | 场景 | 断言（节点序列 / 最终状态 / 失败与否） | 判词 |
|---|---|---|---|
| D-01 | 节点集合语义 | 同一张图归一化 `__start__` / `__end__` 后，freegraph SVG `data-node-id` 集合 == 上游 `Graph.nodes` 节点名集合（仅在上游可用时对照） | SAME |
| D-02 | 边集合语义 | 同一张图归一化后，freegraph SVG 的 `data-source` / `data-target` 对集合 == 上游 `Graph.edges` 的端点集合（含条件边 / 多目标边） | SAME |
| D-03 | 条件边可见性 | 两侧都保留条件边；freegraph 用虚线 + 标签表达 | SAME（语义） |
| D-04 | 离线行为 | 网络不可用时：上游 API 路径失败（文档化 DIFF）；freegraph 成功 | DIFF（P-03） |
| D-05 | PNG 合法性 | freegraph 字节通过 PNG 结构判据；上游字节（若可得）亦通过 | SAME（判据） |
| D-06 | 确定性 | freegraph 连续两次 / 不同 `PYTHONHASHSEED` 子进程输出逐字节相等；上游不要求 | STRICTER |
| D-07 | 零出站 | freegraph 调用全过程框架出站 = 0；上游默认 API 路径出站 ≥ 1 | STRICTER / DIFF |
| D-08 | 样式参数面 | 上游接受 `draw_method` / `output_file_path` / `curve_style` 等；freegraph 只接受最小 `RenderOptions` | DIFF（P-06） |
| D-09 | 字体 / Unicode | freegraph SVG 保留完整 Unicode；PNG MUST 支持 UTF-8，内置 Droid Sans + Droid Sans Fallback（Apache-2.0）与 Baekmuk-dotum（BSD-3，韩文补充）保证中文 / 日文 / 韩文可读；emoji / 极罕见字按契约回退；上游浏览器字体无此限制 | DIFF（P-12） |
| D-10 | 类型来源 | freegraph 的 `Graph` 模块路径为 `freegraph.contracts.graph`；上游为 `langchain_core.runnables.graph` | DIFF（P-14） |

### 偏离登记 *(仅限三类 · 其余一律照抄)*

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| **X-01** | 自研区（DIFF） | 渲染输入 = 直接 `Graph`，而非 mermaid 文本（P-02） | 避免把渲染器绑死在 mermaid 方言；mermaid 文本仍由 B22F1 独立维护 | B33F1 · V1-UP |
| **X-02** | 自研区（DIFF） | 纯标准库布局 + 光栅化，替代 Pyppeteer / Graphviz / 上游依赖（P-04 / P-05 / P-14） | 零第三方依赖 + 源码内置的硬约束 | B33F1 · V1-UP |
| **X-03** | 自研区（DIFF） | 只提供最小 `RenderOptions`（P-06） | 上游参数族包含网络 / 文件 / 主题语义；本期只做渲染内核 | B33F1 · V1-UP；B23F1 再评估样式 |
| **X-04** | 更严（STRICTER） | 零出站（P-03） | 宪法原则 I；防止「捕获网络异常后返回占位」的伪合规；零环境变量 / 零文件副作用同样照常执行 | B33F1 · V1-UP |
| **X-05** | 更严（STRICTER） | 字节级确定性（P-10） | 可复现 / 可快照 / 可缓存；外部服务与浏览器不可控 | B33F1 · V1-UP |
| **X-06** | 自研区（DIFF） | PNG 使用源码内置的 Droid Sans + Droid Sans Fallback（Apache-2.0）+ Baekmuk-dotum（BSD-3，韩文补充）字体资产支持 UTF-8（P-12） | 用户 2026-12-03 裁定 PNG 必须支持 UTF-8，不接受仅 ASCII + `?`；覆盖中日韩 + 拉丁 + 常用符号，emoji / 极罕见字按契约回退；字体资产登记 `THIRD_PARTY_NOTICES`；SVG 仍保留完整文本 | B33F1 · V1-UP |
| **X-07** | 自研区（DIFF） | 不做子图 `xray` 的专门展开 / 折叠布局（P-13） | 子图属 B27F1；渲染器只画 `Graph` 实际内容 | B27F1 · U3 |
| **X-08** | 自研区（DIFF） | 不写文件、不提供 `output_file_path`（P-07） | 零文件副作用；落盘由调用方自行完成 | B33F1 · V1-UP |
| **X-09** | 自研区（DIFF） | 本 feature 只提供模块级入口，`Graph.draw_mermaid_png()` 的接线归 B23F1（P-01） | 公开面冻结 / 分工：B33F1 不提前破 `Graph` 方法面 | B23F1 · U4 |
| **X-10** | 自研区（DIFF） | 追加 SVG 输出（P-08b） | 上游没有 SVG 方法；SVG 是 freegraph 的可调用数据面 | B33F1 · V1-UP |

**X ↔ P 对应（三表一致的可判定锚点）**：X-01↔P-02 · X-02↔P-04/P-05/P-14 ·
X-03↔P-06 · X-04↔P-03 · X-05↔P-10 · X-06↔P-12 · X-07↔P-13 · X-08↔P-07 ·
X-09↔P-01 · X-10↔P-08b。

### 破冻结面的回溯修订清单 *(若有)*

| # | 冻结面 | 回溯修订位置 | 冻结断言处置 | 追认 / 承接方 |
|---|---|---|---|---|
| **T-1** | B2F1 / B2F2：`Graph` 类型面与 `freegraph.graph` 的 **8** 符号门面 | 本 feature **不新增** `Graph` 方法、**不改** `freegraph.graph` / `freegraph.__init__`；仅新增独立 L3 模块 `freegraph.rendering` | 既有字段 / 构造签名 / 不可哈希 / `draw_mermaid` / `draw_mermaid_png` / 8 符号断言**全部保留**；新模块为**追加**，不进入顶层门面 | 无需破面追认；若后续要给 `Graph` 加 `draw_svg` / `draw_png`，另走「登记 + 回溯修订 + 发起者追认」 |

> **公开面口径**：本 feature 只新增**独立模块导入面**（`freegraph.rendering`），
> 不新增 `freegraph.__all__` / `freegraph.graph.__all__` / `freegraph.contracts.__all__` /
> `freegraph.contracts.graph.__all__` 的符号。

---

## Clarifications

### Session 2026-12-03

- Q: PNG 里的中文（以及其它非 ASCII）节点名应该怎么处理？ → A: **PNG 必须支持 UTF-8**；
  不接受「仅 ASCII 可读、非 ASCII 退化为 `?`」的方案。中文等非 ASCII 节点名 MUST 以可读
  字形渲染；具体字集覆盖范围与字体资产形态由本轮后续问题确定（用户 2026-12-03 明确）。
- Q: 为了 PNG 支持 UTF-8，字体资产和字形覆盖采用哪种方案？ → A: **内置 Apache-2.0
  CJK 字体资产（Droid Sans + Droid Sans Fallback）+ BSD-3 韩文补充字体（Baekmuk-dotum）**
  （选 A）。PNG 保证中文 / 日文 / 韩文 + 拉丁 + 常用符号可读；
  emoji / 极罕见字按契约回退；字体资产源码内置并登记 `THIRD_PARTY_NOTICES`，
  **不新增 Python 依赖**（用户 2026-12-03 确认）。

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 系统 MUST 新增一个独立的 **L3 渲染模块**（建议 `freegraph.rendering`），
  只依赖 Python 标准库与 L1 契约层（`freegraph.contracts.graph` 的 `Graph` / `Node` / `Edge`）；
  MUST NOT import 运行时 / 持久化 / 可观测层；MUST NOT import 任何第三方包。
- **FR-002**: 模块 MUST 提供 `render_svg(graph, *, options=None) -> str`，返回合法 XML / SVG
  文本，包含全部节点、边、条件边与 metadata 标签。
- **FR-003**: 模块 MUST 提供 `render_png(graph, *, options=None) -> bytes`，返回结构合法的
  PNG（RGB8；签名 + `IHDR` + `IDAT` + `IEND`；各块 CRC 自洽）。
- **FR-004**: `render_svg()` 与 `render_png()` MUST 共用**同一套布局结果**（同一函数产出
  几何，不允许两套独立布局）；PNG **MUST NOT** 退回固定占位图。
- **FR-005**: `RenderOptions` MUST 是纯数据类（建议 frozen + slots + kw_only），至少支持：
  背景色、节点填充色、节点边框色、文字色、普通边色、条件边色、字号、节点内边距、节点间距、
  层间距、外边距。颜色只接受 `#RRGGBB`；非法值 MUST 显式抛 `ValueError`，MUST NOT 静默回退。
- **FR-006**: 本 feature MUST NOT 把渲染入口塞进 `freegraph.graph` 的 8 符号门面，
  MUST NOT 修改 `freegraph/__init__.py` 的惰性 / 空壳形态；模块级入口即可满足 B23F1。
  `Graph.draw_svg()` / `Graph.draw_png()` 属**可选便捷方法**，只有完成公开符号面登记与
  追认后才可添加。
- **FR-007**: 渲染器 MUST 直接读取 `Graph.nodes` / `Graph.edges`，MUST NOT 解析
  `draw_mermaid()` 的文本，MUST NOT 过滤任何节点或边。
- **FR-008**: 节点标签 MUST 使用 `Node.name`（`None` 时回落 `Node.id`）；MUST 同时渲染
  `Node.metadata` 中可渲染的标量行，格式与 `draw_mermaid()` 的 metadata 口径一致
  （`str` / `int` / `float` / `bool`，以及由标量组成的 `list` / `tuple` / `set`；
  映射 / 对象 / 嵌套容器静默跳过）。`defer` 与 `__interrupt` 标记 MUST 可见；
  这些 metadata 行 MUST 同时出现在 SVG 与 PNG（PNG 使用同一字体资产）。
- **FR-009**: `Edge.source` / `Edge.target` / `Edge.data` / `Edge.conditional` MUST 全部参与
  渲染：普通边实线；条件边虚线并显示 `data` 标签（`None` 时虚线无标签）；
  `__start__` / `__end__` 与业务节点同等对待；节点声明的多目标边 MUST 逐条画出，MUST NOT 合并。
- **FR-010**: 空图 MUST 产出合法 SVG / PNG（最小画布），MUST NOT 抛异常；自环、平行边、
  环、孤立节点 MUST 可渲染（自环用回环；平行边错开；环以确定性的回边方式布局）。
- **FR-011**: 布局 MUST 是确定性的：节点分层（建议按最长路径 / 拓扑层级；环上的边作为回边
  处理），同层节点按「输入顺序 → 节点 id」稳定排序；坐标使用整数或确定性舍入；
  MUST NOT 使用 `hash()` 顺序、随机数、时间戳、进程 id 或 locale。
- **FR-012**: 布局 MUST 保证：节点矩形不重叠；边箭头落在目标节点边界；画布尺寸覆盖全部
  图元并留出外边距；条件边标签 / 边标签不被画布裁掉。不要求「最小边交叉」，但 MUST 对常见
  DAG / 扇出 / 汇合 / 自环给出可读结果。
- **FR-013**: SVG MUST 使用 XML 转义与稳定 `data-*` 标识：节点 `data-node-id`，
  边 `data-source` / `data-target` / `data-conditional`；节点 / 边组带稳定 `class` 与
  确定性 `id`。MUST NOT 输出 `<script>` / `<foreignObject>` / `<image>` / 外部 `href` /
  远程字体 / `@import`。
- **FR-014**: PNG MUST 由同一几何光栅化：标准库 `zlib` + `struct` 编码；固定压缩级别；
  逐行 filter 固定；MUST NOT 产生时间戳 / 随机块 / 非确定性元数据。字形 MUST 支持 UTF-8
  文本：中文 / 日文 / 韩文 + 拉丁 + 常用符号 MUST 以可读字形渲染，MUST NOT 默认退化为
  `?` / 方块；字体 MUST 是源码内置的 **Droid Sans + Droid Sans Fallback（Apache-2.0）**
  与 **Baekmuk-dotum（BSD-3-Clause，韩文补充）**（或同许可等级的等价字体资产），MUST NOT 引入第三方 Python 依赖；emoji / 极罕见字按契约回退并保持节点框 / 边
  不丢失。MUST NOT 抛异常，MUST NOT 静默删掉整个节点。
- **FR-015**: SVG 是完整 Unicode 文本的权威输出（中文 / emoji / 特殊字符都按文本输出）；
  PNG MUST 支持 UTF-8（不得仅 ASCII），至少覆盖中文 / 日文 / 韩文 + 拉丁 + 常用符号；
  其字形覆盖范围、字体资产、未覆盖字符的最终处置 MUST 写入契约与文档；MUST NOT 把
  「中文在 PNG 中显示为 `?`」当作默认交付。**覆盖边界的唯一判据 = `font_atlas.bin`
  实际包含的 codepoint 集合**；集合外的字符按契约 fallback，MUST NOT 把「常用符号 /
  极罕见字」当作未定义的口头边界。
- **FR-016**: 渲染器 MUST 零出站：不得 import / 调用 `socket`、`requests`、`httpx`、
  `urllib.request` 等网络客户端；MUST NOT 请求 `mermaid.ink` 或任何远程字体 / CDN / 图片。
- **FR-017**: 渲染器 MUST 零环境变量、零文件副作用：不读取 `LANG` / `FONTCONFIG_*` /
  `HOME` 等环境变量，不写临时文件，不读系统字体，所有输出只通过返回值交付。
- **FR-018**: 节点名 / 边标签中的 XML 特殊字符（`& < > " '`）、换行、控制字符 MUST 被安全
  处理：SVG 合法、不注入标签；PNG 不崩溃。非法 / 不一致输入（悬空边、重复节点 id）MUST 显式
  抛 `ValueError`，MUST NOT 静默丢图元。
- **FR-019**: 同一 `Graph` + 同一 `RenderOptions` MUST 产生字节完全相同的 SVG / PNG
  （跨进程、跨 `PYTHONHASHSEED`、相同 Python / zlib 版本一致）；跨平台 MUST 保持布局与像素
  语义一致；PNG 压缩字节若因 zlib 版本差异而不同，MUST 在验证记录中登记，MUST NOT 用
  「跨平台字节不同」作为放弃确定性的理由。
- **FR-020**: 本 feature MUST NOT 改动 `Graph.draw_mermaid()` 的任何输出（现有快照 / 测试
  必须保持绿）；MUST NOT 改动 `Graph.draw_mermaid_png()` 的占位语义（B23F1 才替换）。
- **FR-021**: 本 feature MUST NOT 引入 `mermaid.js` / Node / `mermaid-cli` / Graphviz /
  `playwright` / `pyppeteer` / `pillow` / `cairosvg` / `svglib` / `resvg` / 任何浏览器或
  渲染库；发行依赖闭包 MUST 仍为空集。
- **FR-022**: 渲染器 MUST 是本仓库源码内置；字体资产 MUST 源码内置、许可证符合项目白名单
  （本期选定 **Apache-2.0 CJK 字体 + BSD-3 韩文补充字体**）或经发起者追认，并登记 `THIRD_PARTY_NOTICES`；
  MUST NOT 引入第三方 Python 依赖；MUST NOT 复制上游 `langchain_core` / `langgraph` 的
  渲染实现。
- **FR-023**: 本 feature MUST 更新 `COMPAT.md` 的 B33F1 行（状态 / 交付面 / 已知限制），
  并在 `harness/verification/B33F1/` 留下人工验证记录；MUST NOT 改 `harness/demo/target.py`。
- **FR-024**: 渲染器 MUST 在 `compile()` 之后、`invoke()` / `stream()` 之前即可使用；
  MUST NOT 依赖任何运行时副作用；`get_graph(xray=True/False)` 返回的 `Graph` 都 MUST 可渲染。

### Key Entities

- **`Graph` / `Node` / `Edge`**：渲染输入，L1 自有类型（C13）；`Node` 提供 `id` / `name` /
  `metadata`，`Edge` 提供 `source` / `target` / `data` / `conditional`。
- **`RenderOptions`**：最小样式集（颜色 / 字号 / 间距 / 外边距）；纯数据、确定性、可校验；
  非法值显式失败。
- **`render_svg()`**：SVG 文本输出入口；返回合法 XML，节点 / 边带稳定 `data-*` 标识。
- **`render_png()`**：PNG 字节输出入口；返回 RGB8 合法 PNG，供 B23F1 直接消费。
- **布局结果（内部）**：节点坐标 / 节点尺寸 / 边路径 / 箭头位置 / 画布尺寸；SVG 与 PNG
  共用同一份几何，不允许两套布局。
- **内置 UTF-8 字体资产**：源码内置的 **Droid Sans + Droid Sans Fallback（Apache-2.0）**
  与 **Baekmuk-dotum（BSD-3-Clause，韩文补充）**；覆盖中文 / 日文 / 韩文 + 拉丁 + 常用符号；emoji / 极罕见字按契约回退；字体资产登记 `THIRD_PARTY_NOTICES`。
- **PNG 编码器**：标准库 `zlib` + `struct`；签名 + `IHDR` + `IDAT` + `IEND`；CRC 自洽。
- **稳定 SVG 标识**：`data-node-id` / `data-source` / `data-target` / `data-conditional`；
  供测试与 B34F1 复用。
- **B23F1 接线点**：`Graph.draw_mermaid_png()` 在 B23F1 中调用 `render_png()`；B33F1
  不改变该方法的现有占位行为。

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 对含业务节点、`__start__` / `__end__`、普通边、条件边、多目标边的测试图，
  `render_svg()` 返回可被 XML 解析器解析的合法 SVG 的**成功率 == 100%**；
  全部节点名 / 边端点可判定（逐项断言）。
- **SC-002**: `render_png()` 返回合法 PNG 的**成功率 == 100%**；不同结构的图产生不同尺寸或
  不同像素内容；输出**不是** B23F1 的 64×64 固定占位图。
- **SC-003**: 同一输入连续两次渲染、以及不同 `PYTHONHASHSEED` 子进程渲染，SVG / PNG
  **逐字节相等率 == 100%**。
- **SC-004**: 断网任务中两种渲染入口成功率 == 100%；socket 监测「框架出站 = 0」；
  运行时依赖闭包仍为空集；静态扫描的环境变量读取 / 系统字体读取次数 == 0。
- **SC-005**: 空图、自环、平行边、环、条件边（有 / 无标签）、metadata 标记、特殊字符 /
  中文 / emoji 输入全部通过，成功率 == 100%。
- **SC-006**: `Graph.draw_mermaid()` 的既有快照与全部既有测试保持通过；
  `Graph.draw_mermaid_png()` 的占位行为在本 feature 交付后与本 feature 交付前一致
  （回归失败数 == 0）。
- **SC-007**: 在 CI 参考环境，100 节点 / 200 边的图渲染 SVG 与 PNG 均不超过 2 秒
  （软目标；超出需在验证记录中说明原因，不作为唯一失败判据）。
- **SC-008**: B23F1 可直接复用：`render_png(graph)` 一行可调用；B23F1 无需解析 mermaid、
  无需新增依赖即可替换占位图。
- **SC-009**: `freegraph.__all__` / `freegraph.graph.__all__` /
  `freegraph.contracts.__all__` / `freegraph.contracts.graph.__all__` 的符号集合不变；
  `Graph` 的字段数 / 构造签名 / 不可哈希断言不变；API 快照通过。
- **SC-010**: 本 feature 的渲染调用不产生文件 / 临时文件；不读取环境变量；不发起网络请求。
- **SC-011**: PNG 对常用中文 / 日文 / 韩文节点名渲染为可读字形（与 `?` 回退字形不同，
  像素非空）的成功率 == 100%；emoji / 极罕见字按契约回退，且不会导致整个节点丢失。

### 验收判据

| # | 判据 | 判定方式 | 覆盖 |
|---|---|---|---|
| A1 | SVG 合法且信息完整 | XML 解析成功；逐节点名 / 逐边端点断言存在；条件边标签存在 | SC-001 |
| A2 | PNG 合法且非占位 | PNG 签名 + 块结构 + CRC 校验；与 64×64 占位图字节 / 尺寸不同；两个不同图输出不同 | SC-002 |
| A3 | 全部边都被渲染 | 对每条 `Edge`（含条件边 / 多目标边 / `__end__` 边）断言 SVG 中存在对应 `data-source` / `data-target` | SC-001 · FR-009 |
| A4 | metadata 标记可见 | `defer` / `__interrupt` / 自定义标量 metadata 出现在 SVG 文本中；不可渲染值被跳过 | SC-005 · FR-008 |
| A5 | 确定性 | 同图两次 `render_svg()` / `render_png()` 字节相等；不同 `PYTHONHASHSEED` 子进程结果相等 | SC-003 |
| A6 | 零出站 / 零依赖 / 零环境 | 断网用例 + socket 夹具 + 依赖门禁 + 静态扫描 | SC-004 · SC-010 |
| A7 | 边界用例 | 空图、自环、平行边、环、特殊字符、中文 / emoji、非法选项各有测试 | SC-005 |
| A8 | B23F1 可直接复用 | `render_png(graph)` 一行可调用；B23F1 无需解析 mermaid、无需新依赖即可替换占位图 | SC-008 |
| A9 | PNG 中文字形可读 | 对含常用中文 / 日文 / 韩文节点名的图，PNG 字形与 `?` 回退字形不同且像素非空；emoji / 极罕见字按契约回退 | SC-011 |

---

## Out of Scope

- **不改** `Graph.draw_mermaid_png()` 的真实渲染 —— 属 **B23F1**（串行第 26 步）。
- **不改** `Graph.draw_mermaid()` 的任何字节 / 格式 / 转义规则。
- **不做** 子图 `xray` 的专门展开 / 折叠布局 —— 子图属 **B27F1**；本渲染器只渲染 `Graph`
  里实际存在的节点与边（B27F1 / B22F1 提供什么就画什么）。
- **不做** 交互式 IDE / 前端 / 拖拽画布 / 点击节点 —— 属 **B34F1**；本 feature 只提供静态
  SVG / PNG 与稳定 `data-*` 标识。
- **不做** 上游完整样式参数族（`curve_style` / `node_colors` / `frontmatter_config` /
  `proxies` / `draw_method` / `output_file_path` / `base_url` / `max_retries` /
  `retry_delay` / `wrap_label_n_words` 等）——只做最小样式集。
- **不做** PDF / JPEG / WebP / GIF 等其他格式。
- **不做** 读取系统字体 / 引入第三方 Python 字体库；PNG MUST 支持 UTF-8，使用源码内置的
  **Droid Sans + Droid Sans Fallback（Apache-2.0）+ Baekmuk-dotum（BSD-3，韩文补充）** 字体资产覆盖中文 / 日文 / 韩文 + 拉丁 + 常用符号；emoji / 极罕见字
  按契约回退。完整 Unicode 文本仍以 SVG 为权威输出。
- **不做** 把渲染器写进 `freegraph.graph` 8 符号门面或 `freegraph/__init__.py` 的顶层导出。
- **不做** 文件落盘 / 临时文件 / 环境变量 / 系统字体发现。
- **不做** 与上游 PNG 的像素 / 字节级对照；只承诺可判定的语义一致（节点 / 边 / 条件边 /
  metadata 不丢失）。

---

## Assumptions

- **目标用户**：freegraph 的使用者（要导出图做评审 / 文档 / 排障）、B23F1 的接线者、
  B34F1 的 IDE 开发者；不假设用户安装浏览器、Node、Graphviz 或任何渲染库。
- **输入合法性的边界**：`Graph` 的生产者（B6F1 / B7F2 / B22F1）保证节点 id 唯一、
  边端点存在；渲染器仍 MUST 对悬空边 / 重复 id 显式失败，不静默丢图元。
- **布局默认**：确定性分层布局（最长路径 / 拓扑层级；环按回边处理）；不承诺最小边交叉；
  同一输入在相同 Python / zlib 版本下字节一致。跨平台若 zlib 压缩字节不同，只登记差异，
  不改变布局 / 像素语义。
- **PNG 字形 / UTF-8**：用户 2026-12-03 已裁定 PNG 必须支持 UTF-8，不接受仅 ASCII + `?`
  回退；选定方案为**内置 Droid Sans + Droid Sans Fallback（Apache-2.0）+ Baekmuk-dotum（BSD-3，韩文补充）** 字体资产，覆盖中文 / 日文 / 韩文 + 拉丁 + 常用符号，emoji / 极罕见字按契约回退。字体资产随源码内置并登记 `THIRD_PARTY_NOTICES`；
  完整 Unicode 文本仍以 SVG 为权威输出；不读取系统字体、不引入第三方 Python 字体库。
- **样式默认**：只做最小 `RenderOptions`；上游完整样式参数族不在本期，后续由 B23F1 /
  B22F1 的样式补评估。
- **接线默认**：B33F1 只交付渲染器；`Graph.draw_mermaid_png()` 由 B23F1 接线；B33F1
  交付后占位行为不变。
- **零依赖 / 零出站 / 零环境变量**：由宪法原则 I / IX 与 `COMPAT.md` 裁定；渲染路径不存在
  网络代码、临时文件、系统字体发现或环境变量读取。
- **上游取证**：`langgraph 1.2.11` + `langchain-core 1.8.4`；行号与差分断言换版本 MUST 重新核实。
- **验证环境**：CI 可提供「全部网络接口不可用」的任务；socket 夹具只观测、不阻断、按调用栈
  归因；人工验证记录落 `harness/verification/B33F1/manual-verification.md`。
