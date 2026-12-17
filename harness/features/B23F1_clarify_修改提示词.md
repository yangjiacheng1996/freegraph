# B23F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B23F1 spec（`draw_mermaid_png()`：离线不阻断 · **占位版已交付** ·
> 2026-11-26 基线 · FR 至 FR-020 · SC 至 SC-016 · P 至 P-14 · D 至 D-10 · X-01…X-05 ·
> T-1 · Clarifications Q1…Q10）做「**真实渲染（B33F1 内核接线）· 占位退役 ·
> 串行步 26 · v1.0 可视化圆满镜头**」的增量修订。本文件不是新 feature 的
> `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **背景一句话**：B33F1（2026-12-03 · 串行步 1 ✅）已交付**自研零依赖渲染内核**
> （`freegraph.rendering`：`Graph` → SVG/PNG · 直接读结构**不解析 mermaid 文本** ·
> 内置 Apache-2.0 CJK 位图字体集 · 确定性）；B22F1 增量（2026-12-16 · 串行步 25 ✅）
> 已交付 `draw_mermaid()` 默认渲染对齐（簇框 + 外观三件 · T-7），其 E-24 注记已实证
> 「**占位 PNG 与 mermaid 内容无关**（173 字节恒定）」⇒ **本增量兑现 COMPAT :51 行
> 「真实渲染（依赖 B33F1）」+ 串行步 26**——`draw_mermaid_png()` 从占位升级为
> **真实图形渲染**（B33F1 内核接线 · 渲染器契约 §10 已给出唯一接线路径）+ 占位退役
> （FR-009/010/014 后半/D-07/X-03 翻转批）+ 冻结断言扫描 + COMPAT 销账 +
> B22F1 增量承接注记回填（**不重复销账**：B22F1 增量只销「mermaid 文本渲染面」·
> 本步销「**PNG 真实渲染 + 端到端验收**」）。
>
> **执行前必须确认 active feature 是 B23F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b23f1-draw-mermaid-png-offline` 结尾。
> `.specify/feature.json` 已切到 B23F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B23F1（`draw_mermaid_png()`：离线不阻断 ★ · 占位版已交付 · 前置 B22F1 ·
后继 B25F1 终验 · 本增量对应 COMPAT 串行步 26 · 依赖边 B33F1 → B23F1）** 的现有
spec 做一次**增量修订**：让「PNG 导出」从「**固定示意图标占位**」走到「**真实图形
渲染**」——`Graph.draw_mermaid_png()` MUST 经 **B33F1 内核**（`freegraph.rendering.
render_png(self)` · 渲染器契约 §10 唯一接线路径）返回**反映真实图拓扑**的合法 PNG
字节（全节点 / 全边 / 名称 / metadata 上图 · 确定性 · 零出站 · 离线必然成功），
且**渲染内核零重造**（布局 / PNG 编码 / 字体全部复用 B33F1 已交付实现）。依据：

- **`COMPAT.md` 的 B23F1 行**（:51 ·「真实渲染（依赖 **B33F1**）」）；**串行步 26**
  （:111 · 前置 = 步 1 B33F1 ✅）；**依赖边**（:149 · B33F1 → B23F1）；`Graph` 机读行
  （**:180** ·「B23F1 起提供 `draw_mermaid_png()`（v1 固定示意图标占位 PNG…）；
  v2.0 `[png]` 真实渲染升级路径」= **旧口径待重读**）；#13 覆盖表行（**:239** ·
  「v1.0 占位 PNG…v2.0 `[png]` 真实渲染（DIFF 已登记 · X-01）」= 旧口径）；
  **F 域行**（:275 ·「`draw_mermaid_png` 仍占位」= 旧口径）；`Graph`/`Node`/`Edge`
  机读行与 §0 已对齐基线、`## v1 圆满清单`；
- **B33F1 的指名接线（本增量的权威母版）**：`specs/b33f1-local-graph-renderer/
  contracts/renderer-contract.md` **§10「与 B23F1 / B34F1 的边界」**——
  「**B23F1**：`Graph.draw_mermaid_png(self) -> bytes` MUST 调用
  `freegraph.rendering.render_png(self)`；默认 `RenderOptions()`；MUST NOT 重新
  实现布局 / PNG 编码 / 字体；**旧 spec 的『以 `draw_mermaid()` 文本为唯一图源』
  由本契约取代**」+ **§11「明确不做」**（不改 `draw_mermaid()` / 不加 `draw_svg()` /
  不做样式参数族 / 不落盘）+ §5 布局契约 / §9 确定性与失败信号；
- **B22F1 增量的承接事实**（2026-12-16 · 串行步 25 ✅）：`draw_mermaid()` 已对齐
  默认渲染（簇框 + 外观 · T-7）；其增量节 §12 下一棒 =「步 26 B23F1（PNG ·
  预期零影响 · E-24 注记）」+ `harness/features/README.md` / B23F1 提示词初稿的
  **承接注记已接线**（占位面零影响双侧实证 · 本增量落地后回填）；
- **v1.0 圆满定义**（发起者 · 见 §2）。

即：

1. **真实渲染主体**——`draw_mermaid_png()` 内部接线 `render_png(self)`
   （渲染器契约 §10 · 默认 `RenderOptions()`）：返回字节**反映真实拓扑**（全节点 /
   全边含条件边与声明边 / 节点名 / metadata 上图——内核 `_layout.py:190` 已渲染
   metadata · 与 mermaid 文本同源）；**渲染内核零重造**（MUST NOT 重新实现布局 /
   PNG 编码 / 字体 · MUST NOT 另写渲染路径）；
2. **占位退役与判词翻转批**（clarify 轮对上游**实跑 + 源码双证**后写死 · 均为
   **执行点**）：**FR-009/FR-010**（占位图判据）退役注记 · **FR-014 后半**
   「不同 `Graph` 亦返回相同占位字节」**翻转**为内容相关（确定性核心「同图同字节」
   保持 · X-04 核心判据不翻）· **D-07** 判词翻转 · **X-03**（真实渲染归 v2）**退役**
   （v2 已取消 · B33F1 零依赖内核 ⇒ H-8「真实渲染需依赖」前提被证伪）· 占位编码器
   死代码退役（`_encode_placeholder_png` / `_placeholder_rgb_rows` · 拆分而不删）·
   **空图**（内核 32×32 合法 PNG · `test_b33f1_png.py` 既有判据）· **失败信号**
   （内核 §9 直通 · FR-011「不抛异常 / 不 catch-all」口径保持）· **零出站 / 离线**
   （G27 / G28 · FR-017 保持）· **CJK 字体**（内核字体图集 · B33F1 已交付判据）·
   **并发**（FR-019 · 内核纯函数）· **`xray` 两值**（FR-016 · 拍平图 / 占位图均可渲染）；
3. **图源口径重读登记**（执行点 · B33F1 契约已裁定 · **不问**）：FR-012 / H-2 /
   D-1 的「以 `draw_mermaid()` 文本为唯一图源」由 **renderer-contract §10 明文取代**
   （内核读 `Graph` 结构 · 不解析文本）⇒ 重读为「**图源同构**：`Graph` 结构与
   mermaid 文本互为同构投影 · 内核消费结构 = 消费同源 · MUST NOT 另写 mermaid 生成器
   的纪律保持」；「v2 真实渲染 MUST 保留全部条件边 / 声明边 / join 边 / `END` 边」
   （H-2 / FR-012 后半）⇒ 本增量**兑现判据**（内核渲染 `Graph.edges` 全集 = 实证项）；
4. **两个决策点拍板**（Q1 签名口径 · Q2 PNG 簇框可视化——见 §6 · 均须走完整程序）；
5. **验收载体**——差分对上游**结构 / 类别判据**（D-11+ · **MUST NOT 断言 PNG 像素 /
   字节与上游相等** = 既有 D 表纪律 · 缺席即 skip · 假 SAME == 0 · 判词三态）+
   `harness/verification/B23F1/`（同批 · 已有目录则扩展）+ demo 扩展（真实 PNG 用例）+
   **冻结断言扫描清单（沙箱实测 · 宪法 v1.11.0）**——候选红点：
   `tests/contracts/test_graph_png.py`（占位断言群 · 含 :202「must not be rendered」）·
   `tests/facade/test_get_graph.py::test_png_placeholder_is_content_independent`
   （**B22F1 增量 T067③ 守卫** · 本增量翻转为内容相关）· `test_graph_png_offline.py` ·
   `test_graph_offline.py` / `test_conditional_edge_surface.py`（PNG 相关用例）·
   `tests/facade/test_facade_gates.py` · `tests/differential/parity_probe.py`（PNG 场景）·
   `test_b25f1_final_acceptance.py` · `harness/verification/B22F1/acceptance.py`（PNG 相关
   判据）· `harness/demo/visualization.py`（`case_draw_mermaid_png` / V6 · `looks_like_png`
   判据预期恒绿——真实 PNG 亦合法）——**MUST 实测列全 · MUST NOT 只凭推理**；
6. **v1.0 完整性审计**——按 §2 定义审计 B23F1 在「可视化三点」中的位置：① mermaid
   导出（B22F1 基础面 + 增量簇框 ✅ · 本子场景 PNG 真实渲染 = 本增量）；② 事件流导出
   （B8F2/B35F1 ✅）；③ SDK 钩子（B34F1 · renderer-contract §10 的 B34F1 边界 =
   SVG `data-*` 复用纪律）——**不允许**把任何 runtime 项写成「留给 v2」。

本次**只在 spec 层面工作**：

- 修改 `specs/b23f1-draw-mermaid-png-offline/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（:51 行销账 · :111 步 26 状态 · :180 `Graph` 机读行
  注记 · :239 #13 行重读 · :275 F 域重读）/ `specs/b33f1-local-graph-renderer/`
  （**契约 §10 接线兑现注记**）/ B22F1 增量（**承接注记回填**：E-24 占位注记 →
  内容相关 · README / B23F1 提示词注记「已兑现」）/ 下游 feature（**B25F1**（终验覆盖
  真实 PNG）/ **B34F1**（SVG `data-*` 复用纪律 · 若 Q2 = B 则簇框 owner 登记）/
  **B30F1**（同步静态面 · 预期无镜像义务 · clarify 轮核对））/ `harness/verification/`
  + `harness/demo/` 的同批同步义务 / `plan.md` / `tasks.md` 的后续回溯修订义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；项目完结后若发现更优秀
   的 runtime 设计，应积极更新本项目（治理机制 = 宪法原则 XI「上游版本变化重新
   核实」+ 原则 XII「最优设计优先 · 破冻结面三条」+ COMPAT 维护规则——**机制已在，
   照章执行**）。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**（B22F1 已交付
   基础面 + 增量簇框）；② **运行时事件流数据可导出**，能加载到第三方平台（如
   **LangFuse**）（B8F2 / B35F1 已交付）；③ 图框架**不亲自实现交互式调试 IDE**，
   但必须留下**可调用的钩子 / 接口 / SDK**，让后续开发者基于图框架开发出自己的
   IDE / RPA 工具（B34F1）。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B23F1 在其中的位置**：可视化三点之 ① 的**图形侧收口**——mermaid 文本是「可被
> 第三方工具消费」的导出（③ 的消费方之一），PNG 是「人眼直接可读」的导出（固定
> 脚本 `target.py:163` 的展示面）。占位 PNG 对「图长什么样」**失真**（固定图标不
> 反映拓扑）⇒ 真实渲染才能让 ① 在图形侧完整。**参考**
> `harness/reports/图框架的行业定位.md`（§2.1 三个层次 / §2.2 上游取证 / §2.3
> freegraph 现状 / §2.4 上限与误区）。⚠️ 该报告的旧定位已被 **COMPAT.md 的 v1 圆满
> 清单**（2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 + 发起者本定义为准；报告
> 仅取分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B23F1 行**（:51 ·「真实渲染（依赖 B33F1）」+ 锚点
   `graph_mermaid.py` / `use-graph-api.md:2422-2464`）、**B33F1 行**（:65 ·「已交付
   （2026-12-03）· 自研零依赖渲染器…`draw_mermaid_png` 仍占位至 B23F1」）、**串行
   步 1**（:86 · B33F1 · 无前置）与**步 26**（:111 · 前置 = 1）、**依赖边**（:149 ·
   B33F1 → B23F1）、`Graph` 机读行（**:180** · 占位口径 + B22F1 增量注记）、#13 覆盖
   表行（**:239**）、**F 域行**（:275）、§0 已对齐基线、`## v1 圆满清单`
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / 网络层黑名单（`mermaid.ink`）/
   II 内核纯净 / V 人工验收 / VII 契约冻结（v1.8.0 破冻结面三条 + 跨 feature 承接
   接线通则）/ VIII 证据与术语纪律 / X 兼容矩阵 + 署名头 / XI 上游优先（逐字 · 含
   怪癖 · 不抄依赖 · 版本重核实）/ XII 最优设计**；尤其 **v1.11.0**（判据级追溯 +
   冻结断言清单实测化）· **v1.14.0**（拆分而不删））
3. `specs/b23f1-draw-mermaid-png-offline/spec.md`（**旧基线** · H-1…H-8 承接 ·
   FR-001…FR-020 · SC-001…SC-016 · P-01…P-14 · D-01…D-10 · X-01…X-05 · T-1 ·
   Clarifications Q1…Q10 · ⚠️ **Status 行「Draft」**= 历史遗留（M2 已交付）·
   ⚠️ **Out of Scope「真实图形渲染（方案 D）——v2.0 / 可选 `[png]` extra；本 feature
   MUST NOT 实现」+「按真实 Graph 的节点/边绘制拓扑…真实拓扑归 v2」+「上游参数族…
   v2 再评估」+「PNG 文件落盘…归 v2」**= **历史口径**（v2 已取消 · B33F1 已交付 ⇒
   本增量重读）· **FR-009/FR-010**（占位判据）· **FR-012**（文本唯一图源 · 被
   renderer-contract §10 取代）· **FR-014 后半**（不同 Graph 同字节）· **D-07**
   （不同 Graph 相等 STRICTER）· **X-01/X-02/X-03**（参数族 / 落盘 / 真实渲染归 v2）
   + `contracts/png-contract.md`（§1 签名冻结 · §2 唯一图源 · §3 固定图标 · §5 失败
   信号）+ `contracts/upstream-parity.md` + `research.md`（E-1…E-8）+ `data-model.md`
   + `quickstart.md` + `checklists/`
4. **B33F1 承接母版**（本增量权威输入）：`specs/b33f1-local-graph-renderer/spec.md`
   （FR 至 FR-024 · SC 至 SC-011 · X-01…X-10）· **`contracts/renderer-contract.md`**
   （**§10 B23F1 接线口径 = 本增量唯一权威** · §5 布局契约 · §9 确定性与失败信号 ·
   §11 明确不做）· `contracts/font-atlas-contract.md` · `contracts/upstream-parity.md`
   · `tests/rendering/test_b33f1_png.py`（内核既有判据：结构 / 非占位 / 空图 32×32 /
   不同图不同字节 / CJK 与 fallback 不同）
5. 上游源码（**行号 MUST 在 clarify 轮重新核实**）：
   - `langchain_core/runnables/graph.py` 的 `Graph.draw_mermaid_png`（**12 个
     keyword-only 参数**：`curve_style` / `node_colors` / `wrap_label_n_words` /
     `output_file_path` / `draw_method=MermaidDrawMethod.API` / `background_color` /
     `padding` / `max_retries` / `retry_delay` / `frontmatter_config` / `base_url` /
     `proxies` → `bytes`；`MermaidDrawMethod` = `API`（mermaid.ink 外呼）/
     `PYPPETEER`（浏览器后端 = `[png]` extra 领地））——**渲染行为实测项 MUST 实跑**
     （不得只读源码）：上游离线行为（D-04 既有判词：抛 `ValueError` · DIFF 已登记）
   - `harness/docs/oss/python/langgraph/use-graph-api.md:2422-2464`（PNG 可视化节 ·
     `draw_mermaid_png` 文档锚点）
6. **探针初值**（2026-12-16/17 已实跑 · clarify 轮 MUST 重跑复核）：
   - **freegraph 内核**（B33F1 已交付 · `.venv` 实跑）：`render_png(Graph)` = RGB8
     确定 PNG · 空图 32×32 合法 · 不同 Graph 不同字节 · CJK 节点名可渲染（字体图集
     `_assets/font_atlas.bin` · 不读系统字体）· metadata 上图（`_layout.py:190`
     `_metadata_entries`）· 布局 = 分层平铺（**无簇框布局**——`_layout.py` 无
     cluster/subgraph 逻辑 · 前缀节点按裸名渲染）；
   - **freegraph 占位现状**（本增量退役对象）：`draw_mermaid_png()` = 173 字节固定
     示意图标（64×64 · 3 方框 2 连线 · 与图内容无关 · B22F1 E-24 实证）；
   - **上游**：`draw_mermaid_png()` 默认 `draw_method=API` ⇒ **必外呼 mermaid.ink**
     （宪法原则 I 网络层黑名单 ⇒ 永久排除）；离线抛 `ValueError`（D-04 DIFF 在册）；
     xray=True 的 mermaid 文本含 `subgraph` 簇 ⇒ 上游 PNG（经 mermaid.ink）**显示
     簇框**；freegraph 内核 xray=True 渲染 = **平铺**（无簇框）⇒ 差异面（Q2 对象）；
   - ⇒ **缺口 = 接线（占位 → 内核）+ 判词翻转批**；簇框可视化差异 = **决策点**（Q2）。
7. `harness/reports/图框架的行业定位.md`（§2 可视化三层 / §2.2 上游取证 / §2.3
   freegraph 现状 / §2.4 上限与误区——圆满定义镜头的分析框架；**旧定位已被 COMPAT
   v1 清单取代**）
8. 当前代码 / 工件（只读）：`src/freegraph/contracts/graph.py` 的 `draw_mermaid_png`
   （占位实现 + `_encode_placeholder_png` / `_placeholder_rgb_rows`）·
   `src/freegraph/rendering/__init__.py`（公开面恰 `RenderOptions` / `render_png` /
   `render_svg`）· `harness/demo/target.py:163`（`display(Image(agent.get_graph(
   xray=True).draw_mermaid_png()))` · 只读基准）· `harness/demo/visualization.py`
   （`case_draw_mermaid_png` + V6）· `harness/verification/B23F1/` · B22F1 增量承接
   注记（`harness/features/README.md` :170 段 + B23F1 提示词初稿「下游承接（B22F1
   增量 → 本 feature）」节）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 代码 / 文档现状） | 当前权威（COMPAT v1 清单 / B33F1 交付事实 / 上游实测） | 处置 |
|---|---|---|
| spec Out of Scope「真实图形渲染（方案 D）——v2.0 / `[png]` extra；MUST NOT 实现」+「真实拓扑归 v2，MUST NOT 提前实现」+ **FR-009 / FR-010**（占位判据）+ **X-03**（真实渲染归 v2/B26） | **v2 已取消**（COMPAT 2026-11-26）+ **B33F1 已交付**（2026-12-03 · 自研零依赖内核 ⇒ H-8「真实渲染需依赖（playwright 等）」前提**被证伪**）+ COMPAT :51「真实渲染（依赖 B33F1）」+ 步 26 | 历史注记 + 本增量翻转（FR-009/010 退役 · X-03 退役 · T-2+ 登记） |
| **FR-012 / H-2 / D-1**「以 `draw_mermaid()` 文本为唯一图源」 | **renderer-contract §10 明文取代**：「MUST 调用 `render_png(self)`…旧 spec 的『以文本为唯一图源』由本契约取代」（内核读结构 · 不解析文本 · `rendering/__init__.py` 模块注释同款） | 重读登记：「图源同构」口径（§1-3）·「MUST NOT 另写 mermaid 生成器」纪律保持 · **不问**（契约已裁定） |
| **FR-014 后半**「不同 `Graph` 之间亦 MUST 返回相同占位字节」+ **D-07**（不同 Graph 相等 STRICTER）+ X-04 后半 | 真实渲染 = **内容相关**（内核判据：不同 Graph 不同字节 · `test_b33f1_png.py` 在册） | 翻转批（确定性核心「同图同字节」保持 · X-04 核心不翻） |
| **X-01**「v1 零参；v2 追加可选参数」 | v2 已取消 ⇒ **参数族重裁到期**（上游 12 参数解剖：网络族 ×5 零出站下无意义 / 样式族 ×4 = X-11 关闭族 + 内核 `RenderOptions` 逃生口 / `output_file_path` = 落盘） | **Q1 拍板** |
| COMPAT :180「v1.0 PNG = 合法占位图（非真实图形渲染）；v2.0 `[png]` 升级路径（B23F1 D-3 / FR-018）」+ :239 #13 行 + :275「`draw_mermaid_png` 仍占位」 | 本增量后 = 真实渲染 | 销账批重读 |
| spec Status 行「**Draft**」 | M2 已交付（占位版 · 2026-11-26） | 增量节顺手订正（拆分而不删） |
| B22F1 增量 **E-24 注记**（占位与内容无关 · 173 字节恒定）+ `test_get_graph.py::test_png_placeholder_is_content_independent`（T067③ 守卫）+ B23F1 提示词承接注记（「占位面零影响」） | 本增量后占位退役 ⇒ **内容相关** | 翻转批 + 承接注记回填（「已兑现」· 不重复销账） |
| **H-8**（立项书 §5.5 方案 C · v1 只交付占位） | B33F1 自研内核 = 零依赖真实渲染 ⇒ 方案 C 的「依赖」前提消解 | 历史注记（立项书原文不改 · spec 内注记） |

### 5. B23F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B23F1 行（:51 · 串行步 26）与 v1.0 圆满定义：

1. **真实渲染主体**：`draw_mermaid_png()` 接线 `freegraph.rendering.render_png(self)`
   （渲染器契约 §10 · 默认 `RenderOptions()` · **渲染内核零重造**：布局 / PNG 编码 /
   字体全复用 · MUST NOT 重新实现 · MUST NOT 另写渲染路径）；
2. **配套面写死**（逐项上游实跑 + 源码双证）：图源同构重读（§1-3）/ 边全集保留
   （H-2 兑现判据：条件边 / 声明边 / join / `END` 全上图——内核渲染 `Graph.edges`
   全集）/ metadata 上图（`_layout.py:190` · 与 mermaid 文本同源）/ 空图（32×32 合法）
   / 确定性（同图同字节保持 · 不同图不同字节 = 内容相关）/ 失败信号（内核 §9 直通 ·
   FR-011 不 catch-all 保持）/ 零出站与离线（FR-017 · G27/G28 · `mermaid.ink` 黑名单
   红线不破）/ CJK 字体（内核图集判据）/ 并发（FR-019 · 内核纯函数）/ `xray` 两值
   （FR-016 · 拍平图与占位图均可渲染）；
3. **两个决策点处置写死**（Q1 签名口径 · Q2 PNG 簇框可视化——见 §6 · 均须走完整
   程序 + 追认若涉破冻结面）；
4. **契约面预期**：签名按 Q1（A ⇒ 零新增改动；B/C ⇒ 签名冻结面破全程序）·
   **零新增公开符号**（`rendering` 公开面 = B33F1 已交付的 `RenderOptions` /
   `render_png` / `render_svg` · 本增量零新增 ⇒ 门面 11 / 契约层 50 / runtime 32 /
   机读段 57 行恒定）· `public-api-snapshot.txt` 预期零改动（Q1 = A 时）；
5. **差分与验收**：D-11+ 差分（**结构 / 类别判据**——方法存在性 / 返回 bytes /
   PNG 结构判据 / 空图 / 确定性 / 离线行为 DIFF 在册复核 / 零出站 STRICTER；
   **MUST NOT 断言 PNG 像素或字节与上游相等** = 既有 D 表纪律 · 上游缺席即 skip ·
   假 SAME == 0 · 判词三态）+ `harness/verification/B23F1/` 同批（承接义务 ②）+
   demo 扩展（真实 PNG 用例 · `target.py` 只读不动）；
6. **下游承接登记**：**B25F1**（终验覆盖真实 PNG · 承接注记「立项 / 补做时核对」）；
   **B34F1**（renderer-contract §10 边界：SVG 静态视图复用 MUST 用 §6.3 `data-*`
   标识 · 若 Q2 = B 则 **PNG 簇框 owner 登记**于此）；**B30F1**（`draw_mermaid_png`
   = 同步静态面 ⇒ 预期无 async 镜像义务 · clarify 轮核对）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点（图源口径（renderer-contract §10 已裁定）/ 占位退役方式
（FR-011 排除 catch-all 兜底 ⇒ 退役 = 唯一合规解）/ metadata 上图 / 空图判据 /
失败信号等**行为形态** = 执行点：clarify 轮实跑后**照抄钉死**，MUST NOT 拿来问）；
只问下面这些「上游有多个可选形态 / 与现有冻结面或宪法冲突 / v1.0 圆满定义需要
拍板」的点。

#### Q1. `draw_mermaid_png()` 的签名口径（本步是否开放参数）

上游 `Graph.draw_mermaid_png` 是 **12 个 keyword-only 参数**（`curve_style` /
`node_colors` / `wrap_label_n_words` / `output_file_path` / `draw_method` /
`background_color` / `padding` / `max_retries` / `retry_delay` / `frontmatter_config` /
`base_url` / `proxies`）；B23F1 现状 = **零参**（X-01 登记 DIFF ·「v2 追加可选参数」
——v2 已取消 ⇒ **重裁到期**）。参数解剖：网络族 ×5（`base_url` / `proxies` /
`max_retries` / `retry_delay` / `draw_method`）在**零出站 + `mermaid.ink` 黑名单**下
无意义；样式族 ×4（`curve_style` / `node_colors` / `frontmatter_config` /
`wrap_label_n_words`）= **X-11 关闭族**（B22F1 裁定 9 先例：默认渲染对齐但参数族
不开放）；`output_file_path` = 落盘（X-02 · 现口径排除）；`background_color` /
`padding` = 内核 `RenderOptions` 已有同款能力（**逃生口已存在**：直接调
`freegraph.rendering.render_png(graph, options=...)` —— B33F1 公开面）。

- **A（推荐）**：**保持零参**——`draw_mermaid_png() -> bytes` 签名不动（FR-002 /
  png-contract §1 签名冻结保持 · D-08 DIFF 在册保持）。理由：① 网络族参数与零出站
  承诺直接冲突（宪法原则 I）；② 样式族 = X-11 先例已裁的关闭区（B22F1 裁定 9 同构：
  「默认渲染对齐 · 参数族不开放」）；③ **定制需求已有合规逃生口**（`render_png` +
  `RenderOptions` 直调 · B33F1 公开面 · 零新增符号）；④ 固定脚本 `target.py:163`
  无参调用原样可用（FR-002）；⑤ 零破冻结（签名 / 快照 / 计数全不动）。
- **B**：**开放子集**（如 `background_color` / `padding` 转发 `RenderOptions`）⇒
  签名冻结面破（png-contract §1 + FR-002 注记 + 上游参数族部分对齐）+ 与 X-11
  先例分裂（同一 codebase 两个「参数族不开放」判词不一致）+ 快照 / 计数联动。
- **C**：**全对齐上游 12 参数**——网络族参数在零出站下是**死参数**（接受即欺骗：
  用户传 `base_url` 无效）；`draw_method=PYPPETEER` 需浏览器依赖（破零依赖红线）；
  代价最大且违「不留死账 / 不欺骗接口」纪律。

#### Q2. PNG 的簇框可视化（xray=True 场景 · 内核平铺 vs 上游有簇）

上游 xray=True 的 mermaid 文本含 `subgraph` 簇 ⇒ 经 mermaid.ink 渲染的 PNG **显示
子图簇框**；freegraph B33F1 内核 = **分层平铺布局**（`_layout.py` 无 cluster/subgraph
逻辑 · renderer-contract §5 布局契约冻结 · §11「不做子图 xray 展开/折叠」）⇒ xray=True
的 PNG 显示**全部节点 / 边 / 裸名 / metadata 平铺**（结构完整 · 无簇框）。**旗舰场景
`target.py:163` 恰是 `get_graph(xray=True)`**。差异定性：**视觉分组增强**差异（结构
完整性两侧均满足），非结构缺口。

- **A**：**本增量给内核补簇框布局**——渲染器契约 §5 修订（**破 B33F1 冻结面全程序**
  + 追认）+ 分层引擎新增簇盒布局（工作量显著：簇盒嵌套 / 边跨簇路由 / 既有内核测试
  全批核对）。契合发起者「可视化做到极致」立场（B22F1 裁定 9 先例），但令本增量从
  「接线 + 退役」膨胀为「接线 + 退役 + 布局引擎扩展」。
- **B（推荐）**：**平铺渲染 + DIFF 登记 + v1 owner**——本增量只接线（内核零改动 ⇒
  零破 B33F1 冻结面）；簇框差异登记为新 DIFF（X-06 或 P 表注记）+ **v1 owner =
  B34F1**（IDE/SDK 消费 SVG/PNG 时簇框显示是其自然需求 · renderer-contract §10 已
  预留 B34F1 边界）或 B33F1 后续增量。理由：① PNG 结构完整性已满足（全节点/边/名/
  metadata——实证项），簇框是视觉增强；② **主导出面（mermaid 文本）已有簇框**
  （B22F1 增量 · 第三方工具消费方不受影响）；③ 范围纪律：本增量定位 = 接线 + 退役
  + 判词翻转（已是完整交付）；④「不留死账」满足（DIFF 登记 + 具名 v1 owner ·
  非「留给 v2」——v2 已取消）。
- **C**：自定义（你指定）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B23F1 真实渲染（增量 · 串行步 26）`；
   旧承接条款 H-1…H-8 / FR-001…FR-020 / SC-001…SC-016 / 用户故事 /
   `## Upstream Parity`（P-01…P-14 · D-01…D-10 · X-01…X-05）**保留**，但逐条
   标注哪些是历史、哪些被本增量替代或**补充注记**（Out of Scope「真实渲染归 v2」
   两条 + FR-009/FR-010：注记「v2 已取消 · B33F1 已交付 · 本增量兑现」；FR-012/H-2：
   注记「图源口径由 renderer-contract §10 取代 · 重读为图源同构」；FR-014 后半 /
   D-07 / X-04 后半：注记「按本增量翻转（内容相关）」；X-01/X-02：注记「按 Q1 处置」；
   X-03：注记「退役」）；增量 FR 编号**续接 FR-020**、SC **续接 SC-016**、X **续接
   X-05**（若 Q2 = B 登记簇框 DIFF）、差分 **续接 D-10**、P **续接 P-14**、E **续接
   E-8**、T **续接 T-1**（以上为 2026-12-17 实测口径 · clarify 轮复核写死）；裁定
   编号续接既有最大（本 spec Clarifications Q1…Q10 ⇒ 续 **11**）；
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 对跑场景），至少覆盖：
   - 真实渲染主体（接线 `render_png(self)` · 内核零重造结构断言 · 全节点/边/名/
     metadata 上图 · 边全集保留（H-2 兑现判据））；
   - 配套面（空图 / 确定性双面判据 / 失败信号直通 / 零出站 / CJK / 并发 / `xray`
     两值——按 clarify 轮实跑结果逐面判据化）；
   - Q1/Q2 处置（保持 ⇒ 判据逐字不动；开放/扩内核 ⇒ 破冻结面全程序 + 既有断言
     翻转清单）；
   - **占位退役**（FR-009/010 退役注记 + 死代码退役 + 翻转批清单）；
   - **零依赖红线**（`dependencies = []` 不变 · 渲染路径零第三方 import ·
     `mermaid.ink` / 浏览器 / Node 工具链红线不破）；
   - **既有冻结面**：FR-001…FR-008 / FR-011 / FR-013 / FR-015…FR-020 逐字不破 ·
     T-1（方法追加）处置注记 · 契约层 `__all__` 恒 50（零新增公开符号）。
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / 平台化再说」；
   每条缺口给 **v1 owner**（本 feature / B34F1 / B25F1 / 登记生效条件的后续增量）。
4. **上游证据**：每条上游引用标注版本 + `路径:行号`（§3-5 已给 2026-12-16/17 初值；
   clarify 轮 MUST **重新核实**）；行为断言 MUST 有实测支撑——尤其上游
   `draw_mermaid_png` 的 12 参数签名与离线 `ValueError` 行为（D-04/D-08 复核）/
   内核 xray 平铺形态 / 空图 32×32 / metadata 上图（只读源码支撑「形态」类断言，
   行为断言须实跑）。
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b23f1-draw-mermaid-png-offline/spec.md`（本轮落点）
   - `COMPAT.md`（:51 行销账「真实渲染已交付」· :111 步 26 状态 · :180 `Graph`
     机读行注记（占位口径 → 真实渲染 + B22F1 增量注记衔接）· :239 #13 行重读 ·
     :275 F 域重读）
   - `specs/b33f1-local-graph-renderer/`（**renderer-contract §10 接线兑现注记** ·
     拆分而不删）
   - B22F1 增量承接注记回填（`harness/features/README.md` :170 段 +
     `harness/features/B23F1_draw_mermaid_png离线不阻断.md`「下游承接（B22F1 增量）」
     节 →「已兑现」· B22F1 spec 增量节 §12 下一棒注记 · **不重复销账**）
   - `harness/verification/B23F1/`（acceptance 扩展 + manual-verification 增量节）+
     `harness/demo/`（真实 PNG 用例 · `target.py` 只读不动）
   - `harness/features/README.md` + 下游提示词初稿承接注记（**B25F1** 终验覆盖真实
     PNG · **B34F1** SVG `data-*` 复用纪律 + 若 Q2 = B 的簇框 owner 登记）
   - `src/freegraph/`（接线落点：`contracts/graph.py` 的 `draw_mermaid_png` 内部改
     调 `render_png(self)` + 占位编码器死代码退役 · **登记给 tasks · 本轮不动** ·
     **渲染内核零重造**：`src/freegraph/rendering/**` 预期零改动（Q2 = A 时除外））
   - `tests/`（真实渲染单测 + 差分 D-11+ + **既有冻结断言扫描清单** —— 承接义务 ①：
     会变红的既有断言（尤其 `test_graph_png.py` 占位断言群 / T067③ 内容无关守卫 /
     PNG 离线用例 / acceptance 判据 / freeze guards / 计数断言）MUST 在 spec 回溯
     义务表列全 —— **沙箱实测补全 · MUST NOT 只凭推理** · 宪法 v1.11.0）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化）
   - `specs/b23f1-draw-mermaid-png-offline/contracts/png-contract.md`（§1 签名（按
     Q1）/ §2 调用流（图源同构）/ §3 固定图标（退役）/ §5 失败信号（内核直通）
     —— 增量修订节 · 拆分而不删）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
7. **澄清完成后**：写回 `specs/b23f1-draw-mermaid-png-offline/spec.md`；重新校验
   `specs/b23f1-draw-mermaid-png-offline/checklists/`（若存在）；在完成报告中列出
   「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B23F1 spec 不再包含与 COMPAT v1 圆满清单 / B33F1 交付事实 / 上游 1.2.11 冲突的
  「现行」MUST（Status 行「Draft」/ Out of Scope「真实渲染归 v2」两条 / FR-009/010 /
  X-03 全部完成历史标注或增量替代）；
- 2 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：真实渲染主体与配套面逐条有上游锚点（`langgraph 1.2.11` +
  `路径:行号` · clarify 轮重核 + 实跑）；Q1/Q2 处置写死；
  **没有「留给 v2」的 runtime 项**；
- **图源口径守卫**：renderer-contract §10 接线路径唯一（FR 判据化）· 内核零重造
  （结构断言）· H-2 边全集兑现判据在册；
- **零依赖红线不破**：渲染路径零第三方 import；`mermaid.ink` / 浏览器 / Node 红线
  在册；`dependencies = []` 不变；
- **承接义务三条已登记**：① 既有冻结断言扫描清单（沙箱实测）② 验收面同批同步
  ③ 现行口径重读（门面 11 / 契约层 50 / runtime 32 / 矩阵 57 行）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B23F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B23F1 本增量是 COMPAT §4.1 的**第 26 步**（前置 = 第 1 步 B33F1 ✅
  + 第 25 步 B22F1 增量 ✅）；**后继**：步 28 **B34F1**（IDE SDK · renderer-contract
  §10 边界 + 若 Q2 = B 的簇框 owner）→ 步 29 **B30F1**（async · `draw_mermaid_png`
  为同步静态面 ⇒ 预期无镜像义务 · clarify 轮核对）→ 步 30 **B25F1**（终验覆盖真实
  PNG）。
- 参考资料：`harness/reports/图框架的行业定位.md`（§2 可视化三层 · **旧定位已被
  COMPAT v1 清单取代**）· `harness/docs/oss/python/langgraph/` 官方文档
  （`use-graph-api.md:2422-2464` PNG 节）· `COMPAT.md` 的 B23F1 / B33F1 行 ·
  `Graph` 机读行 · 依赖边表。
- **承接义务（现行）**：① 破冻结面的 feature MUST **同批扫描既有冻结断言**（先例：
  B5F1 教训 15 处 / B27F1 教训 16 处 / B9F1 增量 7 处 / B10F1 增量零红 / B22F1 增量
  R-09…R-19 —— 本轮扫描面含 `test_graph_png.py` 占位断言群 / T067③ 内容无关守卫 /
  PNG 离线用例 / acceptance 判据 / freeze guards / 计数断言）；② MUST **同批同步
  对应 `harness/verification/<feature>/`**；③ 引用公开面时按**现行口径**重读 ——
  门面 **11** / 契约层 **50** / runtime **32** / COMPAT 机读段 **57** 行。
- **2026-12-16/17 探针基线**（已实跑 · clarify 轮 MUST 重跑复核）：
  - freegraph 内核：`render_png` = RGB8 确定 PNG · 空图 32×32 · 不同图不同字节 ·
    CJK 可渲染 · metadata 上图（`_layout.py:190`）· 布局平铺无簇框；
  - freegraph 占位：`draw_mermaid_png()` = 173 字节固定图标（64×64 · 内容无关 ·
    B22F1 E-24）；
  - 上游：`draw_mermaid_png` = 12 keyword 参数 · 默认 API 外呼 mermaid.ink · 离线抛
    `ValueError`（D-04 DIFF 在册）· xray PNG 显示簇框（mermaid subgraph）；
  - ⇒ **缺口 = 接线 + 判词翻转批**；簇框差异 = Q2 决策点。