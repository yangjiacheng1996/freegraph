# Upstream Parity · B33F1 纯本地图渲染器

**Feature**: B33F1 · V1-UP · 串行第 1 步
**Status**: Frozen by this feature（Phase 1）
**Upstream**: `langgraph` **1.2.11** + `langchain-core` **1.8.4**（取证 2026-12-03 · 仓库 `.venv`）
**Spec**: [../spec.md](../spec.md) · **Plan**: [../plan.md](../plan.md)

> 本文件与 spec 的 `## Upstream Parity` 三表一致（P / X / D）。换上游版本 MUST 重新核实
> 全部 `路径:行号` 与差分断言；MUST NOT 沿用旧版本行号（宪法原则 XI）。

---

## 1. P 表（上游语义点 ↔ freegraph 口径）

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | PNG 渲染的挂载位置 | `langchain_core/runnables/graph.py:635`（1.8.4）`Graph.draw_mermaid_png` | B33F1 只交**模块级** `render_png()`；B23F1 再接到 `Graph.draw_mermaid_png()` | **DIFF（形态）** | 本 feature 只做渲染内核；公开方法接线归 B23F1，避免提前破公开面 |
| P-02 | 渲染输入 | `graph.py:692-699` 先把 `draw_mermaid()` 文本交给渲染器；`graph_mermaid.py:317` 接收 `mermaid_syntax` | 直接读 `Graph.nodes` / `Graph.edges`；MUST NOT 解析 mermaid 文本 | **DIFF（自研区）** | mermaid 文本是给人和第三方工具看的；解析它会把渲染器绑死在一种文本方言上 |
| P-03 | 默认渲染路径 | `graph_mermaid.py:463` 默认 `https://mermaid.ink`；`:494-505` 用 `requests.get` 取图 | 纯本地布局 + 光栅化；零网络代码、零出站 | **STRICTER** | 宪法原则 I / III；`mermaid.ink` 是网络层黑名单 |
| P-04 | 本地浏览器路径 | `graph_mermaid.py:374-443`（Pyppeteer + 浏览器 + CDN mermaid.js） | MUST NOT 使用浏览器 / Node / CDN；只用标准库 | **DIFF（自研区）** | 零第三方运行时依赖；浏览器二进制不可接受 |
| P-05 | Graphviz 路径 | `graph.py:531-578`（`draw_png` · 可选 Graphviz） | 不实现 Graphviz 依赖；B33F1 直接自研渲染 | **DIFF（自研区）** | Graphviz 是系统二进制依赖，破坏零依赖承诺 |
| P-06 | 上游样式参数 | `graph.py:635-650`：`curve_style` / `node_colors` / `wrap_label_n_words` / `output_file_path` / `draw_method` / `background_color` / `padding` / `max_retries` / `retry_delay` / `frontmatter_config` / `base_url` / `proxies` | 只提供最小 `RenderOptions`（颜色 / 字号 / 间距 / margin）；不实现上游完整参数族 | **DIFF（范围）** | 本期目标是真实、确定、零出站的渲染内核；样式参数族归后续 B23F1 / B22F1 的样式补 |
| P-07 | 文件输出 | `graph_mermaid.py:437-439`（Pyppeteer 写文件）、`:504-505`（API 写文件）、`graph.py:641`（`output_file_path`） | 只通过返回值交付；MUST NOT 写文件 / 临时文件 | **DIFF（范围）** | 零文件副作用；调用方自行决定是否落盘 |
| P-08 | PNG 返回类别 | `graph.py:635` 注解 `-> bytes`（1.8.4） | `render_png()` 返回内置 `bytes` | **SAME** | PNG 与上游调用面一致 |
| P-08b | SVG 输出 | 上游无 `Graph.draw_svg` / `render_svg` 公开输出 | `render_svg()` 返回 `str` | **DIFF（新增能力）** | SVG 是追加输出，供 B34F1 / 人类评审使用 |
| P-09 | 节点 / 边语义 | `graph_mermaid.py:86` 的 `draw_mermaid(nodes, edges, …)` 消费完整节点 / 边集合 | 直接消费 `Graph.nodes` / `Graph.edges`；全部节点、边、条件边、多目标边 MUST 保留 | **SAME（语义）** | 渲染结果必须真实反映图结构 |
| P-10 | 字节级确定性 | 上游经外部 API / 浏览器渲染，**不承诺**字节级确定性（`graph_mermaid.py:445-505`） | 同图同选项 MUST 字节一致（同一 Python / zlib 版本） | **STRICTER** | 可复现、可快照、可缓存；外部服务 / 浏览器不可控 |
| P-11 | PNG 结构合法性 | 上游返回浏览器 / 服务生成的 PNG（通常合法） | MUST 满足 PNG 规范（签名 + `IHDR` + `IDAT` + `IEND` + CRC） | **SAME（判据）** | 下游需要可解码的图片 |
| P-12 | 文本 / 字体能力 | 上游浏览器 / Mermaid 使用系统 / 浏览器字体，支持 Unicode | SVG 完整支持 Unicode；PNG **MUST 支持 UTF-8**：内置 **Apache-2.0 CJK 字体资产**，保证中文 / 日文 / 韩文 + 拉丁 + 常用符号可读；emoji / 极罕见字按契约回退 | **DIFF（字体资产形态）** | 用户 2026-12-03 裁定 PNG 必须支持 UTF-8；零第三方 Python 依赖、零系统字体发现 |
| P-13 | 子图 / `xray` 布局 | `get_graph(xray=True)` 可展开子图（子图渲染归 B27F1） | 只渲染 `Graph` 中实际存在的节点与边；不做子图专门展开 / 折叠 | **DIFF（范围）** | 子图属 B27F1；渲染器不越界实现子图布局 |
| P-14 | 依赖与类型来源 | 上游依赖 `langchain-core`（PNG 路径还依赖 `requests` / 可选 `pyppeteer`） | 自有 `Graph`；只用标准库；MUST NOT import `langchain*` / `langgraph*` / `langsmith*` | **DIFF** | 原则 I / II / IX；基础安装零第三方依赖 |

---

## 2. D 表（差分场景组）

> **落点**：`tests/differential/parity_probe.py`（新增 `RenderScenario` + `_run_render_scenarios`）
> ⇒ CI 的 Linux 全量档真跑。上游缺席 / 网络缺席 ⇒ skip（沿用 B5F2 的「缺席即 skip」纪律）。
> 只断言**可判定的结构 / 语义集合**；MUST NOT 断言 PNG 像素 / 字节与上游相等。

| # | 场景 | 断言 | 判词 |
|---|---|---|---|
| D-01 | 节点集合语义 | 归一化 `__start__` / `__end__` 后，freegraph SVG `data-node-id` 集合 == 上游 `Graph.nodes` 节点名集合（上游可用时） | SAME |
| D-02 | 边集合语义 | 归一化后，freegraph SVG `data-source` / `data-target` 对集合 == 上游 `Graph.edges` 端点集合（含条件边 / 多目标边） | SAME |
| D-03 | 条件边可见性 | 两侧都保留条件边；freegraph 用虚线 + 标签表达 | SAME（语义） |
| D-04 | 离线行为 | 网络不可用时上游 API 路径失败（文档化 DIFF）；freegraph 成功 | DIFF（P-03） |
| D-05 | PNG 合法性 | freegraph 字节通过 PNG 结构判据；上游字节（若可得）亦通过 | SAME（判据） |
| D-06 | 确定性 | freegraph 连续两次 / 不同 `PYTHONHASHSEED` 子进程输出逐字节相等；上游不要求 | STRICTER |
| D-07 | 零出站 | freegraph 调用全过程框架出站 = 0；上游默认 API 路径出站 ≥ 1 | STRICTER / DIFF |
| D-08 | 样式参数面 | 上游接受 `draw_method` / `output_file_path` / `curve_style` 等；freegraph 只接受最小 `RenderOptions` | DIFF（P-06） |
| D-09 | 字体 / Unicode | freegraph SVG 保留完整 Unicode；PNG MUST 支持 UTF-8，内置 Apache-2.0 CJK 字体保证中文 / 日文 / 韩文可读；emoji / 极罕见字回退；上游浏览器字体无此限制 | DIFF（P-12） |
| D-10 | 类型来源 | freegraph 的 `Graph` 模块路径为 `freegraph.contracts.graph`；上游为 `langchain_core.runnables.graph` | DIFF（P-14） |

---

## 3. X 表（偏离登记 · 仅限三类）

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| **X-01** | 自研区（DIFF） | 渲染输入 = 直接 `Graph`，而非 mermaid 文本（P-02） | 避免把渲染器绑死在 mermaid 方言；mermaid 文本仍由 B22F1 独立维护 | B33F1 · V1-UP |
| **X-02** | 自研区（DIFF） | 纯标准库布局 + 光栅化，替代 Pyppeteer / Graphviz / 上游依赖（P-04 / P-05 / P-14） | 零第三方依赖 + 源码内置的硬约束 | B33F1 · V1-UP |
| **X-03** | 自研区（DIFF） | 只提供最小 `RenderOptions`（P-06） | 上游参数族包含网络 / 文件 / 主题语义；本期只做渲染内核 | B33F1 · V1-UP；B23F1 再评估样式 |
| **X-04** | 更严（STRICTER） | 零出站（P-03） | 宪法原则 I；防止「捕获网络异常后返回占位」的伪合规；零环境变量 / 零文件副作用同样照常执行 | B33F1 · V1-UP |
| **X-05** | 更严（STRICTER） | 字节级确定性（P-10） | 可复现 / 可快照 / 可缓存；外部服务与浏览器不可控 | B33F1 · V1-UP |
| **X-06** | 自研区（DIFF） | PNG 使用源码内置的 Apache-2.0 CJK 字体资产支持 UTF-8（P-12） | 用户 2026-12-03 裁定 PNG 必须支持 UTF-8，不接受仅 ASCII + `?`；覆盖中日韩 + 拉丁 + 常用符号，emoji / 极罕见字按契约回退；字体资产登记 `THIRD_PARTY_NOTICES`；SVG 仍保留完整文本 | B33F1 · V1-UP |
| **X-07** | 自研区（DIFF） | 不做子图 `xray` 的专门展开 / 折叠布局（P-13） | 子图属 B27F1；渲染器只画 `Graph` 实际内容 | B27F1 · U3 |
| **X-08** | 自研区（DIFF） | 不写文件、不提供 `output_file_path`（P-07） | 零文件副作用；落盘由调用方自行完成 | B33F1 · V1-UP |
| **X-09** | 自研区（DIFF） | 本 feature 只提供模块级入口，`Graph.draw_mermaid_png()` 的接线归 B23F1（P-01） | 公开面冻结 / 分工：B33F1 不提前破 `Graph` 方法面 | B23F1 · U4 |
| **X-10** | 自研区（DIFF） | 追加 SVG 输出（P-08b） | 上游没有 SVG 方法；SVG 是 freegraph 的可调用数据面 | B33F1 · V1-UP |

**X ↔ P 对应（三表一致锚点）**：X-01↔P-02 · X-02↔P-04/P-05/P-14 · X-03↔P-06 ·
X-04↔P-03 · X-05↔P-10 · X-06↔P-12 · X-07↔P-13 · X-08↔P-07 · X-09↔P-01 ·
X-10↔P-08b。

> **STRICTER 全覆盖**：P-03 → X-04 · P-10 → X-05。其余 DIFF 均有 X 行；
> P-08 / P-09 / P-11 为 SAME，无 X 行。

---

## 4. 证据锚点

| # | 证据 | 位置 |
|---|---|---|
| E-01 | 上游 PNG 方法 | `langchain_core/runnables/graph.py:635`（1.8.4） |
| E-02 | 上游先文本后渲染 | `graph.py:692-699` |
| E-03 | 上游默认 mermaid.ink | `graph_mermaid.py:463` |
| E-04 | 上游 requests.get | `graph_mermaid.py:494-505` |
| E-05 | 上游 Pyppeteer | `graph_mermaid.py:374-443` |
| E-06 | 上游 Graphviz | `graph.py:531-578` |
| E-07 | 上游样式参数 | `graph.py:635-650` |
| E-08 | 上游文件输出 | `graph.py:641`；`graph_mermaid.py:437-439` / `:504-505` |
| E-09 | 上游返回 bytes | `graph.py:635` |
| E-10 | 上游 mermaid 语义源 | `graph_mermaid.py:86` |
| E-11 | freegraph 基线 | `2507 passed, 9 skipped`（2026-12-03 · `.venv`） |
| E-12 | 现有 `draw_mermaid` | `src/freegraph/contracts/graph.py:280`（纯本地文本） |
| E-13 | 现有占位 PNG | `src/freegraph/contracts/graph.py:324`（B23F1 占位） |
| E-14 | 字体来源 | `harness/assets/fonts/DroidSansFallbackFull.ttf`（Apache-2.0） |
