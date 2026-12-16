# B22F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B22F1 spec（`get_graph(xray=)` + 自有 `Graph` 类型 +
> `draw_mermaid()` · M2 已交付 · 2026-11-20 基线 · tasks 69/69 [X] ·
> FR 至 FR-029 · SC 至 SC-018 · X-1…X-12 · 差分 D-01…D-15）做
> 「**`xray` 子图穿透 · 渲染消费核对（W3 · 串行步 25）· v1.0 可视化圆满镜头**」
> 的增量修订。本文件不是新 feature 的 `/speckit.specify` 初稿，而是给
> `/speckit.clarify` 的输入。
>
> **背景一句话**：B27F1（2026-12-15 · 串行步 22 ✅）已交付 `xray` **递归数据面**
> （FR-015：拍平三条件 + 四深度语义（正 int 递减 / `True`/负 int 不限深 / `0`/`False`
> 不穿透）+ `get_subgraphs` 等价物 · D-10）；B10F1 增量（2026-12-16 · 串行步 24 ✅）
> 已收口跨层 resume map；**本增量兑现 B27F1 Q3 裁定留给本 feature 的 W3**——
> **渲染消费核对**：2026-12-16 探针已实证「**数据面两侧同构**（freegraph 与上游的
> `get_graph(xray=True)` 节点集合逐字同形：`sub:inner_a` / `sub:inner_b` / `up`）
> 但 **freegraph 渲染面缺上游有的子图簇框**（上游 `draw_mermaid()` 输出含
> `subgraph <载体> ... end` 簇 · 见 §四探针初值）⇒ 本步 = 核对 + 簇框补全（候选 ·
> Q1 拍板）+ COMPAT :50/:110/:275 销账 + B27F1 W3 回填（**不重复销账**：B27F1 只销
> 「数据面」· 本步销「**渲染消费核对 + 端到端验收**」）。
>
> **执行前必须确认 active feature 是 B22F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b22f1-get-graph-mermaid` 结尾。
> `.specify/feature.json` 已切到 B22F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B22F1（`get_graph(xray=)` + 自有 `Graph` + `draw_mermaid()` · M2 已交付 ·
前置 B7F2 / B8F1 / B8F2 / B9F1 / B1F1 / B2F1 · 后继 B25F1 终验 · 本增量对应
COMPAT 串行步 25）** 的现有 spec 做一次**增量修订**：让「`xray` 子图穿透」从
「**数据面已同构 · 渲染面缺簇框**」走到「**渲染消费核对通过**」——
`get_graph(xray=True).draw_mermaid()` 对嵌套图 MUST 渲染出与上游同形的**子图簇框**
（上游真能力 · 2026-12-16 探针实证），且**渲染引擎零重造**（B27F1 Q3 红线：
「渲染 / 样式 / PNG 消费面 = B22F1 / B23F1 既有能力 · 零改动或仅消费核对」）。
依据：

- **`COMPAT.md` 的 B22F1 行**（:50 ·「`xray` 子图穿透（依赖 B27F1 —— ✅ B27F1
  数据面已交付 · **渲染消费核对仍归本步**（W3 · Q3 渲染面零重造））；样式参数
  （可选）」）；**串行步 25**（:110 · 前置 = 步 22 ✅）· **依赖边**（:148 ·
  B27F1 → B22F1（`xray`）解锁注记）· **F 域行**（:275 ·「无样式 / 无 `xray`」=
  **旧口径**待重读）· `Graph` 机读行（:180）；
- **B27F1 的指名承接（W3）**（`specs/b27f1-subgraph/tasks.md` **W3 条目**：
  「MUST 只消费 FR-015/R-7 的 xray 数据面（拍平结构 · `get_subgraphs` 等价物）·
  渲染面零重造（Q3）」· `specs/b27f1-subgraph/spec.md` **Q3 冻结裁定** +
  **FR-015 / FR-016** + **P-12**）；
- **B10F1 增量收尾事实**（2026-12-16 · 串行步 24 ✅ · `specs/b10f1-interrupt-resume/spec.md`
  增量节 · CI run #111/#112 全绿）——本步的前置链完整；
- **v1.0 圆满定义**（发起者 · 见 §2）。

即：

1. **渲染消费核对主体**——`get_graph(xray=True)` 的拍平结构进 `draw_mermaid()`
   ⇒ 子图内部节点/边以**簇框**（`subgraph <载体> ... end`）成组渲染（上游母版
   = 2026-12-16 实跑输出 · clarify 轮 MUST 重跑钉死 + 多级嵌套形态实测）；
   **渲染引擎零重造**（只在既有渲染流程上**增簇框输出** · Q3 红线）；
2. **配套面判定**（clarify 轮对上游**实跑 + 源码双证**后写死 · 不得猜 · 均为
   **执行点**）：**多级嵌套**（根→中→内）的簇框形态（嵌套簇 vs 逐层平铺——
   上游实测）· **`xray=False` 零回归**（M2 既有输出逐字不变 · D-09 口径保持）·
   **metadata / `defer` 标记与簇框共存**（M2 已上图面 · X-04/P4 口径不变）·
   **静态可达性过滤**（FR-028）与簇框的交互（不可达子图节点是否成簇）·
   **PNG 面**（B23F1 `draw_mermaid_png` 占位语义）核对注记（占位不解析 mermaid
   结构 ⇒ 预期零影响 · 实测确认）；
3. **两个决策点拍板**（Q1 簇框补全与判词归属 · Q2 `get_subgraphs` 公开面——
   见 §6 · 均须走完整程序）；
4. **验收载体**——xray 渲染**差分对上游实跑对照**（文本值对拍 · 缺席即 skip 纪律）+
   `harness/verification/B22F1/`（若存在则同批 · 否则登记）+ demo 扩展；
5. **v1.0 完整性审计**——按 §2 定义审计 B22F1 在「可视化三点」中的位置：
   ① mermaid 导出**本子图场景成立**（嵌套图导出完整）；②③ 归 B8F2/B35F1（已交付）
   与 B34F1（SDK 钩子）——**不允许**把任何 runtime 项写成「留给 v2」。

本次**只在 spec 层面工作**：

- 修改 `specs/b22f1-get-graph-mermaid/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（:50 行销账 · :110 步 25 状态 · :180 `Graph`
  机读行注记 · :275 F 域「无 xray」旧口径重读）/ `specs/b27f1-subgraph/`
  （**W3 状态回填**）/ 下游 feature（**B25F1**（终验覆盖子图 xray 渲染）/
  **B34F1**（若 Q2 = A ⇒ `get_subgraphs` 公开面登记为 SDK 候选））/
  `harness/verification/` + `harness/demo/` 的同批同步义务 / `plan.md` /
  `tasks.md` 的后续回溯修订义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；项目完结后若发现更优秀
   的 runtime 设计，应积极更新本项目（治理机制 = 宪法原则 XI「上游版本变化重新
   核实」+ 原则 XII「最优设计优先 · 破冻结面三条」+ COMPAT 维护规则——**机制已在，
   照章执行**）。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**（B22F1 已交付
   基础面）；② **运行时事件流数据可导出**，能加载到第三方平台（如 **LangFuse**）
   （B8F2 / B35F1 已交付）；③ 图框架**不亲自实现交互式调试 IDE**，但必须留下
   **可调用的钩子 / 接口 / SDK**，让后续开发者基于图框架开发出自己的 IDE / RPA
   工具（B34F1）。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B22F1 在其中的位置**：可视化三点之 ① 的**子图场景收口**——嵌套图的
> mermaid 导出若缺子图簇框，导出的文本对「图长什么样」的表达**失真**（子图内部
> 结构与父图平铺混排）⇒ 第三方工具（③ 的消费方）无法从导出文本还原层级。
> **参考** `harness/reports/图框架的行业定位.md`（§2.1 三个层次 / §2.2 上游取证 /
> §2.3 freegraph 现状）。⚠️ 该报告的旧定位（「③ 推到 v2」）已被 **COMPAT.md 的
> v1 圆满清单**（2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 + 发起者本定义
> 为准；报告仅取分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B22F1 行**（:50 · 含 2026-12-15 B27F1 数据面交付注记 +
   「渲染消费核对仍归本步」）、**串行步 25**（:110）、**依赖边**（:148）、
   `Graph` 机读行（**:180** · B22F1 起 `draw_mermaid()` + P4 metadata 渲染）、
   **F 域行**（:275 ·「无样式 / 无 `xray`」旧口径）、§0 已对齐基线、
   `## v1 圆满清单`
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净 /
   V 人工验收 / VII 契约冻结（v1.8.0 破冻结面三条 + 跨 feature 承接接线通则）/
   VIII 证据与术语纪律 / X 兼容矩阵 + 署名头 / XI 上游优先（逐字 · 含怪癖 ·
   不抄依赖 · 版本重核实）/ XII 最优设计**；尤其 **v1.11.0**（判据级追溯 +
   冻结断言清单实测化）· **v1.14.0**（拆分而不删））
3. `specs/b22f1-get-graph-mermaid/spec.md`（**旧基线** · H-1…H-5 承接 ·
   X-01…X-12 偏离登记 · D-01…D-15 差分 · FR-001…FR-029 · SC-001…SC-018 ·
   ⚠️ **Out of Scope :130/:131**「`get_graph(xray=True)` 无子图 ⇒ 与 `xray=False`
   一致」+「子图场景（v1 不存在）不实现穿透」= **历史口径**（已被 B27F1 取代）·
   **X-06 / X-10**「v1 不实现子图 · C26 → v2」= **历史口径**（v2 已取消）·
   ⚠️ **spec 状态行「Draft」vs M2 已交付（tasks 69/69 [X]）**——状态行属历史遗留，
   增量节顺手订正（拆分而不删）
   + `contracts/` + `checklists/`
4. **B27F1 承接母版**（本轮直接输入）：`specs/b27f1-subgraph/spec.md`
   （**Q3 冻结裁定** + **FR-015 / FR-016** + **P-12** + 范围边界节）·
   `tasks.md`（**W3** 条目）· `contracts/subgraph-runtime-contract.md` ·
   `harness/verification/B27F1/manual-verification.md`（**D-10** xray 判词）·
   `tests/differential/test_b27f1_subgraph_parity.py`（xray 数据面断言）
5. 上游源码（**行号 MUST 在 clarify 轮重新核实** · 2026-12-16 已核初值如下）：
   - `langgraph/pregel/main.py:845-871`（`get_graph(config=None, *, xray=False)` ·
     `:850-857` 递归（`xray - 1` · bool/负 int 不限深 · `0` falsy 不穿透）·
     `:859-870` `draw_graph(…, subgraphs=)` —— **簇框的数据从哪来**的关键段）
   - `langgraph/pregel/main.py:1076-1113`（`get_subgraphs(namespace=, recurse=)` ·
     `:1096` `node.subgraphs[0]`）
   - `langchain_core/runnables/graph_mermaid.py:86-110`（`draw_mermaid` 签名：
     `with_styles: bool = True` · `curve_style` · `node_styles` · `configuration`
     —— ⚠️ 样式参数族 = **X-05 / X-11 已裁「不实现」区**（保持 · 不再重裁 ·
     除非发起者要在 Q1 翻转））
   - `langchain_core/runnables/graph.py:580`（`Graph.draw_mermaid`）
   - **渲染行为的实测项**（MUST 实跑 · 不得只读源码）：上游
     `get_graph(xray=True).draw_mermaid()` 的**簇框形态**（单层 / 多级嵌套 /
     不可达子图 / `xray` 深度语义各形态）
6. **2026-12-16 探针初值**（本提示词编写轮实跑 · clarify 轮 MUST 重跑复核）：
   - **上游**（嵌套图 根→up→sub{inner_a→inner_b} · `get_graph(xray=True)`）：
     节点集合 = `['__end__', '__start__', 'sub:inner_a', 'sub:inner_b', 'up']` ·
     `draw_mermaid()` 输出 = 平铺节点 + **`subgraph sub ... end` 簇框**（内部节点
     显示名为裸名 `inner_a` / `inner_b` · id 为 `sub\3ainner_a` 转义形）+
     `classDef` 样式块 + frontmatter（`curve: linear`）+ start/end 体育场形
     （`([<p>__start__</p>]):::first`）；
   - **freegraph**（同图型）：节点集合**逐字同形** ✓（B27F1 D-10 数据面兑现）·
     `draw_mermaid()` 输出 = 平铺节点（`sub\3ainner_a["inner_a"]` 形）·
     **无簇框** · 无 classDef/frontmatter（X-05/X-11 已裁区）· start/end 为
     `["__start__"]` 形（M2 既有判词区）；
   - ⇒ **缺口 = 簇框（结构面）**；classDef/frontmatter/形状 = **已裁区**（非缺口）。
7. `harness/reports/图框架的行业定位.md`（§2 可视化三层 / §2.2 上游取证 /
   §2.3 freegraph 现状 —— 圆满定义镜头的分析框架；**旧定位已被 COMPAT v1 清单
   取代**）
8. 当前代码 / 工件（只读）：`src/freegraph/_stategraph.py:1860`（`get_graph(*,
   xray: int | bool = False)` —— B27F1 已交付四深度语义）·
   `src/freegraph/contracts/graph.py:293`（`Graph.draw_mermaid()` —— **渲染实现
   就在 L1 契约文件内**：`_safe_id` / `_escape_label` / 实线虚线 / P4 metadata
   渲染 · X-04 STRICTER 区）· `harness/demo/target.py:144`（C13 证据
   `get_graph(xray=True)`）· `harness/verification/B27F1/`（D-10 母版）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 代码 / 文档现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11 / 探针实证） | 处置 |
|---|---|---|
| spec Out of Scope :130/:131「`xray=True` 与 `False` 一致 · 子图场景不实现穿透」+ **X-06 / X-10**「v1 不实现子图（C26 → v2）」 | **B27F1 已交付递归数据面**（FR-015 · D-10 · 2026-12-15/16 探针实证两侧同构）+ **v2 已取消**（COMPAT 2026-11-26） | 增量节订正（拆分而不删 · 原文保留为历史） |
| COMPAT :275 F 域「无样式 / 无 `xray`」 | **旧口径**（B27F1 前时点）：数据面已交付 · 渲染核对归本步 | 销账批重读 |
| COMPAT :50「样式参数（可选）」 | **X-05 / X-11 已裁**（M2 · 自研区 DIFF）：「不实现上游 frontmatter / 样式参数族」· `draw_mermaid()` 无参 | **保持 · 不再重裁**（除非发起者在 Q1 明确翻转） |
| 上游 `draw_mermaid()` 有**簇框**（`subgraph ... end` · 结构面）+ classDef/frontmatter（样式面） | 簇框 = **上游真能力缺口**（freegraph 渲染面缺）；样式面 = 已裁区 | **Q1 拍板**（推荐：只补簇框） |
| B27F1 W3「消费 `get_subgraphs` 等价物」 | freegraph **无公开** `get_subgraphs`（grep 零命中 · 等价物 = B27F1 内部载体） | **Q2 拍板**（推荐：不公开 · 登记 B34F1 候选） |
| spec 状态行「**Draft**」 | M2 已交付（tasks 69/69 [X] · 2026-11-20） | 增量节顺手订正状态行（拆分而不删） |

### 5. B22F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B22F1 行（:50 · 串行步 25）与 v1.0 圆满定义：

1. **渲染消费核对主体**：`get_graph(xray=True)` 拍平结构 ⇒ `draw_mermaid()`
   渲染出子图簇框（上游母版 · 实跑钉死）· **渲染引擎零重造**（Q3 红线：只在
   既有渲染流程上增簇框输出 · MUST NOT 重写 mermaid 生成器）；
2. **配套面写死**（逐项上游实跑 + 源码双证）：多级嵌套簇框形态 / `xray=False`
   零回归（M2 输出逐字不变）/ metadata·defer 标记与簇框共存 / 静态可达性过滤
   （FR-028）与簇框交互 / PNG 面（B23F1 占位语义）核对注记；
3. **两个决策点处置写死**（Q1 簇框判词归属 · Q2 `get_subgraphs` 公开面——
   均须走完整程序 + 追认若涉破冻结面）；
4. **契约面预期 = 零新增公开符号**（Q2 = A 时：`Graph` / `Node` / `Edge` /
   `get_graph` 签名全部不动 ⇒ 门面 11 / 契约层 50 / runtime 32 恒定；
   Q2 = B 时 ⇒ `CompiledGraph` 方法面 +1 = **破冻结面全程序** + 追认 + COMPAT
   机读行回填）；
5. **差分与验收**：xray 渲染**值对拍**（上游实跑 · 缺席即 skip · 假 SAME == 0 ·
   判词三态）+ 回归恒绿（M2 既有 D-01…D-15 判据逐字不变 + B27F1 D-10 数据面
   判词恒绿 + 零依赖门禁）+ `harness/verification/` 同批（承接义务 ②）+ demo
   扩展（嵌套图 xray 导出用例）；
6. **下游承接登记**：**B25F1**（终验覆盖子图 xray 渲染）⇒「立项 / 补做时核对
   承接」注记（落 `harness/features/README.md` + B25F1 提示词初稿——该文件已有
   B10F1/B27F1/B9F1 承接注记先例 · 只接线）；**B34F1**（若 Q2 = A ⇒
   `get_subgraphs` 公开面登记为 SDK 候选 + 生效条件）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点（多级嵌套簇框形态 / `xray=False` 回归 / metadata 共存
等**行为形态** = 执行点：clarify 轮实跑上游后**照抄钉死**，MUST NOT 拿来问）；
只问下面这些「上游有多个可选形态 / 与现有冻结面或宪法冲突 / v1.0 圆满定义需要
拍板」的点。

#### Q1. 子图簇框的补全范围与判词归属

上游 `get_graph(xray=True).draw_mermaid()` 的输出 = 平铺节点 + **`subgraph <载体>
... end` 簇框**（结构面）+ `classDef` 样式块 + frontmatter（样式面 · **X-05/X-11
已裁「不实现」区**）。freegraph 现状：数据面同构 ✓ · 渲染面**缺簇框**。

- **A（推荐）**：**只补结构簇框**——`subgraph ... end` 成组渲染照抄上游实测形态
  （含多级嵌套形态实测）· **X-05 / X-11 样式面裁定保持不动**（classDef /
  frontmatter / `node_styles` 不引入）· 簇框补全登记为「**消费核对后的兑现**」
  （上游有此物 ⇒ 原则 XI ① 照抄 · **不是**偏离）。理由：① 簇框是**结构**不是
  样式 ⇒ 与 X-05（样式参数族）无冲突；② v1 圆满定义① = 「图可以导出 mermaid」
  ——嵌套图导出无簇框 = 表达失真 ⇒ 补全才能让①成立；③ 不动 M2 已签判词
  （start/end 形状 / 无 frontmatter 等保持）。
- **B**：**全对齐上游默认渲染**——簇框 + `classDef` + frontmatter + start/end
  体育场形 ⇒ **翻转 X-05 / X-11**（破冻结面全程序 + 发起者追认 + 既有渲染断言
  全批核对）。代价大且样式面对 v1 圆满三点**无必要**。
- **C**：**零改动 + 缺口登记 DIFF**——簇框缺位如实登记为 DIFF 不补。⇒ 留渲染
  缺口 = 死账（违「不留死账」纪律）· 不推荐。

#### Q2. `get_subgraphs` 公开面（本步是否暴露）

上游 `Pregel.get_subgraphs(namespace=, recurse=)` 是**公开方法**
（`main.py:1076-1113`）；freegraph 的 `get_subgraphs` 等价物 = B27F1 交付的
**内部载体**（grep 证实无公开方法）· COMPAT B22F1 行**未列**此项。

- **A（推荐）**：**本步不公开**——等价物保持内部 · 本步只做渲染消费核对 ·
  公开面登记为 **B34F1（IDE 接口 / SDK）候选** + 生效条件（「B34F1 立项时核对」）。
  理由：① COMPAT :50 行是本步范围权威 · 未列此项 ⇒ 公开 = 超范围；②
  `CompiledGraph` 方法面 = **冻结面**（公开 +1 = 破冻结面全程序 + 追认 +
  机读行回填）；③ v1 圆满定义③ 的消费方（SDK/IDE）归 B34F1 · 那里才是
  「可被调用」的正面落点。
- **B**：**本步公开** `get_subgraphs`（照抄上游签名）⇒ 破 `CompiledGraph`
  方法面冻结（全程序 + 追认）+ COMPAT 机读行 + `public-api-snapshot` 同批。
- **C**：自定义（你指定）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B22F1 xray 渲染消费核对（增量 · W3 · 串行步 25）`；
   旧承接条款 H-1…H-5 / FR-001…FR-029 / SC-001…SC-018 / 用户故事 /
   `## Upstream Parity`（P-01…P-19 · D-01…D-15 · X-01…X-12）**保留**，但逐条
   标注哪些是历史、哪些被本增量替代或**补充注记**（Out of Scope :130/:131 与
   X-06/X-10：注记「已被 B27F1 取代 · 本增量兑现渲染消费」；X-05/X-11：注记
   「按 Q1 处置保持/翻转」）；增量 FR 编号**续接 FR-029**、SC **续接 SC-018**、
   X **续接 X-12**、差分 **续接 D-15**、P **续接 P-19**、E **续接 E-15**
   （以上为 2026-12-16 实测口径 · clarify 轮复核写死）；裁定编号续接既有最大；
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 对跑场景），至少覆盖：
   - 渲染消费核对主体（嵌套图 xray 导出含簇框 · 值对拍上游 · 多级嵌套形态）；
   - 配套面（`xray=False` 零回归 / metadata·defer 共存 / 可达性过滤交互 /
     PNG 核对注记——按 clarify 轮实跑结果逐面判据化）；
   - Q1/Q2 处置（保持 ⇒ 判据逐字不动；翻转/公开 ⇒ 破冻结面全程序 + 既有断言
     翻转清单）；
   - **渲染引擎零重造**（结构断言：既有渲染流程唯一 · 簇框为增量输出而非平行
     生成器）；
   - **零依赖红线**（渲染路径零第三方 import · `dependencies = []` 不变）；
   - **既有冻结面**：M2 判词（X-04 转义 STRICTER / X-08 零模拟 / X-09 标签 /
     X-11 无参）逐字不破（除 Q1 = B 的显式翻转）· 契约层 `__all__` 恒 50
     （或按 Q2 = B 论证的只增不改）。
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / 平台化再说」；
   每条缺口给 **v1 owner**（本 feature / B34F1 / B25F1 / 登记生效条件的后续增量）。
4. **上游证据**：每条上游引用标注版本 + `路径:行号`（§3-5 已给 2026-12-16
   初值；clarify 轮 MUST **重新核实**）；行为断言 MUST 有实测支撑——尤其
   `main.py:859-870` 的 `draw_graph(…, subgraphs=)` 簇框数据来源 /
   `graph_mermaid.py:86-110` 的样式参数族边界（只读源码支撑「形态」类断言，
   行为断言须实跑）。
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b22f1-get-graph-mermaid/spec.md`（本轮落点）
   - `COMPAT.md`（:50 行销账「数据面 + 渲染消费核对均已交付」· :110 步 25 状态 ·
     :180 `Graph` 机读行注记 · :275 F 域旧口径重读）
   - `specs/b27f1-subgraph/`（**W3 状态回填**「已兑现」· spec 承接节 + tasks W3 注记）
   - `harness/verification/`（B22F1 若有验收面则同批 · 否则在 B25F1 终验登记）+
     `harness/demo/`（嵌套图 xray 导出用例）
   - `harness/features/README.md` + 下游提示词初稿承接注记（**B25F1** 终验覆盖
     子图 xray 渲染 · **B34F1** 若 Q2 = A 的 SDK 候选登记）
   - `src/freegraph/`（渲染消费接线落点：`contracts/graph.py` 的 `draw_mermaid`
     + 可能的簇框数据携带 · 登记给 tasks · **本轮不动** · **Q3 红线：渲染引擎
     零重造**）
   - `tests/`（xray 渲染单测 + 上游实跑对照差分 + **既有冻结断言扫描清单** ——
     承接义务 ①：会变红的既有断言（尤其 M2 渲染断言 D 系列 / B27F1 D-10 /
     计数断言 / acceptance 脚本）MUST 在 spec 回溯义务表列全 —— **沙箱实测补全 ·
     MUST NOT 只凭推理** · 宪法 v1.11.0）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
7. **澄清完成后**：写回 `specs/b22f1-get-graph-mermaid/spec.md`；重新校验
   `specs/b22f1-get-graph-mermaid/checklists/`（若存在）；在完成报告中列出
   「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B22F1 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 / B27F1 交付事实
  冲突的「现行」MUST（状态行「Draft」/ Out of Scope :130/:131 / X-06/X-10
  全部完成历史标注或增量替代）；
- 2 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：渲染消费核对与配套面逐条有上游锚点（`langgraph 1.2.11` +
  `路径:行号` · clarify 轮重核 + 实跑）；Q1/Q2 处置写死；
  **没有「留给 v2」的 runtime 项**；
- **W3 边界守卫**：渲染引擎零重造（复用断言判据化）· B27F1 已签判词（D-10 ·
  Q3 裁定「数据面 = B27F1」）处置逐条列明；
- **零依赖红线不破**：渲染路径零第三方 import；
- **承接义务三条已登记**：① 既有冻结断言扫描清单（沙箱实测）② 验收面同批同步
  ③ 现行口径重读（门面 11 / 契约层 50 / runtime 32 / 矩阵 57 行）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B22F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B22F1 本增量是 COMPAT §4.1 的**第 25 步**（前置 = 第 22 步 B27F1 ✅
  + 第 23 步 B9F1 ✅ + 第 24 步 B10F1 ✅）；**后继**：步 29 **B30F1**（async ·
  `get_graph` 为同步静态面 ⇒ 预期无镜像义务 · clarify 轮核对）→ 步 30 **B25F1**
  （终验覆盖子图 xray 渲染）。
- 参考资料：`harness/reports/图框架的行业定位.md`（§2 可视化三层 · **旧定位已被
  COMPAT v1 清单取代**）· `harness/docs/oss/python/langgraph/` 官方文档
  （`use-graph-api.md:2316+` 可视化节 —— ⚠️ B27F1 plan 轮已证实该文档副本**无
  "xray" 字面** ⇒ `xray` 语义锚点 = 源码 + C13 证据 `target.py:144`）·
  `COMPAT.md` 的 B22F1 / `Graph` 机读行 · 依赖边表。
- **承接义务（现行）**：① 破冻结面的 feature MUST **同批扫描既有冻结断言**
  （先例：B5F1 教训 15 处 / B27F1 教训 16 处 / B9F1 增量 7 处 / B10F1 增量零红 ——
  本轮若动判词（Q1 = B 时），扫描面含 M2 渲染断言 D 系列 / B27F1 D-10 /
  freeze guards / 计数断言 / acceptance 脚本）；② MUST **同批同步对应
  `harness/verification/<feature>/`**；③ 引用公开面时按**现行口径**重读 ——
  门面 **11** / 契约层 **50** / runtime **32** / COMPAT 机读段 **57** 行。
- **2026-12-16 探针基线**（本提示词编写轮实跑 · clarify 轮 MUST 重跑复核）：
  - 上游嵌套图 `get_graph(xray=True)` 节点集合 =
    `['__end__', '__start__', 'sub:inner_a', 'sub:inner_b', 'up']` ·
    `draw_mermaid()` = 平铺节点 + **`subgraph sub ... end` 簇框** + `classDef`
    + frontmatter + start/end 体育场形；
  - freegraph 同图型：节点集合**逐字同形** ✓ · `draw_mermaid()` = 平铺节点 ·
    **无簇框**（classDef/frontmatter = X-05/X-11 已裁区 · start/end 形状 = M2
    既有判词区）；
  - ⇒ **缺口 = 簇框（结构面）** ⇒ Q1 拍板对象。