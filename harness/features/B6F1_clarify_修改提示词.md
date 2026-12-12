# B6F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B6F1 spec（`StateGraph` 构建器 · 已交付 · 2026-11-15 基线 ·
> 62/62 任务完成 · 6 个用户故事 US1–US6 · 差分 D-50…D-73 active / D-74 墓碑）
> 做「**合并销账 + v1.0 完整性审计**」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **背景一句话**：B6F1 的交付在 2026-11-26 之后被多个批次**接力扩展**——
> 六关键字 / 两桩实装由 **B29F1**（2026-12-13）提前交付 · `defer` 去告警由
> **B28F1**（2026-12-12）交付 · 一行糖三件套 / `validate` 由 **P4 对齐批次**
> （2026-11-26）交付——但 **spec 本体仍停留在 2026-11-15 基线**（不含这些条目）。
> COMPAT 行「步 19 无余量」是**交付级**销账；**spec 级**合并尚未跟上
> （宪法原则 XI：spec = 判据权威 ⇒ 必须追上）。本轮 = 补齐这一步 + 全完整性审计。
>
> **执行前必须确认 active feature 是 B6F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b6f1-stategraph-builder` 结尾。
> `.specify/feature.json` 已切到 B6F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B6F1（`StateGraph` 构建器 · 已交付 · 前置 B4F1 · 后继 B7F2）** 的现有
spec 做一次**增量修订**（合并销账 + 完整性审计 · 按 Q1 裁定范围），即：

1. **合并销账增量节**（拆分而不删）——把已在他 feature 交付的 B6F1 范围条目
   逐条吸收进本 spec（每条 = 「由谁交付 · 判据锚点 · 本 spec FR 映射」）：
   - `add_node` **六关键字**（`input_schema` / `retry_policy` / `cache_policy` /
     `error_handler` / `timeout` / `trace_policy`）+ 废弃别名 `retry=` / `input=`
     ⇒ warning + 映射（**B29F1** T013 · 差分 D-21 · COMPAT `StateGraph` 行
     **N-4 销账注记** :185）；
   - `add_sequence` / `set_node_defaults` **两桩实装**（**B29F1** T035/T036 ·
     矩阵四行 · per-node 恒优先 · 冲突/空序列文案逐字 · D-19/D-20）；
   - **一行糖三件套**（`set_entry_point` / `set_conditional_entry_point` /
     `set_finish_point` ≡ 边糖等价 · **P4 对齐批次** 2026-11-26）+ `validate`
     交付；
   - `defer=True` **去告警**（**B28F1** 2026-12-12 · X-7 同步销账 ·
     `specs/b6f1-stategraph-builder/contracts/upstream-parity.md` §4 已注记）；
   - `path_map` **三形态**（list / dict / None）+ **更严失败信号族**（X-2/X-4/X-5 ·
     本 spec 原基线已含 · 复核锚点即可）；
   - `alias` / **C25 作废**（X-1 tombstone · D-74 迁移 B8F3 D-142 · 原文保留为历史）。
2. **上游全量完整性审计**（`langgraph` 1.2.11 · v1 圆满定义镜头）——对
   `StateGraph` 做**签名级 + 行为级**核对并登记（锚点见 §3.9 · 行号 MUST 重新
   核实）：构造参数（`state_schema` / `context_schema` / `input_schema` /
   `output_schema`）· 10 个公开方法逐一 · `compile()` 关键字面 · `validate()`
   顺序（源→入口→目标）· 保留字符集（`|` / `:`）· 节点名推断（`_get_node_name`
   `state.py:124-128`）。⚠️ **已实测锚点（2026-12-13）**：freegraph 与上游
   `StateGraph` 的**公开方法面差集为空**（双向 · `inspect.getmembers` 实测）——
   审计 = 把该事实展开为**签名级 + 行为级**的逐条登记，不是重新发现。
3. **X-1…X-7 偏离登记复审**（upstream-parity §4 · 按 Q3 裁定）——逐条对
   「v1.0 圆满定义 + 上游 1.2.11 现状」复核并登记结论（维持 / 撤销 / 已销账）。
4. **行业报告镜头对位**（发起者圆满定义第 2 点 · 按 Q4 裁定）——可视化三点
   （mermaid 导出 / 事件流可导出到第三方 / 钩子可被调用）逐条对**构建器侧
   钩子面**核对：`get_graph()` 数据类（B22F1/B33F1 ✓）· 7-mode 事件流（B8F2 ✓）·
   trace/span 本地导出（B18F1–B21F1 ✓）· `trace_policy`（B29F1 ✓）·
   **图描述交换格式**（报告 §3.2「⚠️ 部分」缺口 ⇒ 余量登记 + owner · Q4）。
5. **`MessageGraph` 处置登记**——上游已弃用 ⇒ 「不做」+ 理由锚点
   （`harness/proposals/上游对齐审计.md` P3-7「`MessageGraph` 上游已弃用 ⇒ 不补」
   先例）。
6. **回溯修订义务表**登记（COMPAT / B29F1 / B28F1 spec 承接注记 /
   `checklists/requirements.md` / `harness/verification/B6F1/acceptance.py`
   现状核对——本轮只登记不执行）。

并按 **v1.0 圆满定义**审计它的完整性（构建器 = 用户定义图的**唯一入口** ·
runtime 能力的**声明面**：六关键字 = 节点策略的声明入口）。本次**只在 spec
层面工作**：

- 修改 `specs/b6f1-stategraph-builder/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B6F1 行 :35 · 串行步 19 :104 · `StateGraph` 行
  :185 · 依赖边 :147 · 功能域 A 行 :257）/ 上游 spec（**B29F1**（六关键字 +
  两桩 · 判据锚点回填核对）/ **B28F1**（去告警 + X-7 销账））/
  `contracts/upstream-parity.md`（§1 对照表行号重核实 · §5 换版本复核清单执行
  登记）/ `harness/verification/B6F1/acceptance.py`（**承接义务 ② 同批同步**）
  的后续回溯修订义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；项目完结后若发现更优秀
   的 runtime 设计，应积极更新本项目（治理机制 = 宪法原则 XI「上游版本变化重新
   核实」+ 原则 XII「最优设计优先 · 破冻结面三条」+ COMPAT 维护规则——**机制已在，
   照章执行**）。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**；② **运行时事件流
   数据可导出**，能加载到第三方平台（如 **LangFuse**）；③ 图框架**不亲自实现交互式
   调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，让后续开发者基于图框架开发出
   自己的 IDE / RPA 工具。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B6F1 在其中的位置**：构建器是「用户定义图」的**唯一入口**——同名同签名 =
> 上游图定义代码**零摩擦迁移**（用户资产直接可用）；六关键字 = runtime 节点策略
> （重试/缓存/错误钩子/超时/trace/收窄）的**声明面**；构建器产物（`Graph` 数据类）
> 是 mermaid 导出 / 第三方工具消费的**数据源头**（圆满定义第 2 点的 L1 底座）。
> **参考** `harness/reports/图框架的行业定位.md`（§2.1 可视化三层 / §2.3 freegraph
> v1 取证 / §3.2 「图描述交换格式 ⚠️ 部分」/ §6 定位结论）。⚠️ 该报告的旧定位已被
> **COMPAT.md 的 v1 圆满清单**（2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 +
> 发起者本定义为准；报告仅取分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B6F1 行**（:35 · 含 2026-12-13 B29F1 余量注记 N-3「步 19 无余量」）、
   §4.1 **串行步 19**（:104 · 前置步 18 **B29F1 ✅ 已交付** 2026-12-13）、
   **`StateGraph` 行**（:185 · ⚠️ 中段「能力缺口 / 仍为同名桩」为**历史文字** ·
   段末 **N-4 销账注记**为现行权威）、**依赖边**（:147 · `B29F1 → B6F1 · B7F2` ·
   含 N-6 注记）、**功能域 A 行**（:257 · 缺口已全部销账）、**B29F1 行**（:61 ·
   2026-12-13 交付销账注记）、§0 已对齐基线、`## v1 圆满清单` 的设计决定
   （v2 取消 / runtime 第一目标 / 可视化三点 / **缺组件不 pip** / 数据可导出可被
   调用 = 圆满）
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净（鸭子
   类型 · 零依赖红线）/ V 人工验收 / VII 契约冻结 / VIII 证据与术语纪律 / X 兼容
   矩阵 + 署名头 / XI 上游优先（逐字 · 含怪癖 · 不抄依赖 · 版本重核实）/ XII 最优
   设计**；尤其 **v1.7.0 / v1.17.0**（零依赖发行元数据）· **v1.8.0**（破冻结面三条
   · 跨 feature 承接接线通则）· **v1.11.0**（判据级追溯 + 冻结断言清单实测化））
3. `specs/b6f1-stategraph-builder/spec.md`（**旧基线** · 871 行 · 2026-11-15 ·
   62/62 任务完成 · **Status 仍为 Draft** · 承接条款 H-1…H-7 · 裁定编号映射表 ·
   6 个用户故事 · 差分 D-50…D-73 active / D-74 墓碑）+
   `contracts/upstream-parity.md`（**§1 对照表 P-01…P-14** · §2 实测 E-01…E-24 ·
   §3 差分 D-50…D-74 · **§4 偏离登记 X-1…X-7**（X-7 已销账注记在案）· **§5 换
   版本复核清单**——本轮审计的执行入口）+ `checklists/requirements.md` +
   `data-model.md` + `plan.md` / `tasks.md`（回溯修订义务对象 · 本轮不动）
4. **接力交付面（本增量的合并对象 · 均已交付）**：
   `specs/b29f1-node-policies/spec.md`（六关键字 T013 · 两桩退役 T035/T036 ·
   差分 D-17…D-21 · N-3/N-4/N-6 销账注记 · X-01/X-02）+
   `specs/b28f1-defer-global-finalizer/`（defer 去告警 · X-7 销账 ·
   `contracts/defer-gate-contract.md` §3 等价映射）+
   `harness/proposals/上游对齐审计.md`（**P3-7 / :151-152**（`add_sequence` /
   `set_node_defaults` 缺口行 · 现已闭环）+ P4 批次一行糖）
5. `specs/b4f1-schema-reducer-parse/`（H-1 承接 · schema 解析唯一入口 ·
   **FR-104 承接注记**（2026-12-13 B29F1 T043 已回填））+ `specs/b7f2-*/`
   （X-3 `_BuilderSpec` 冻结内部规格的消费方 · B7F2 `compile()`）
6. `harness/proposals/立项书.md`：**§5.2 B6F1 行**（1,320 行 · 小目标）·
   §4 范围（M2 第 14 个）
7. `harness/reports/图框架的行业定位.md`（**仅取分析框架** · 旧定位已被 COMPAT
   取代 · §2.1 三层 / §2.3 取证表 / §3.2 交换格式行 / §6 定位结论）
8. `harness/features/B6F1_StateGraph构建器.md`（`/speckit.specify` 初稿 ·
   判定 = `harness/demo/target.py` 建图代码原样可用）
9. 上游源码：`langgraph 1.2.11`（`.venv/lib/python3.11/site-packages/langgraph/` ·
   **行号 MUST 在 clarify 轮重新核实**，不得用其他补丁版的行号冒充）：
   - **`graph/state.py:131`**（类本体）/ **`:216-224`**（构造 · 四参数
     `state_schema` / `context_schema` / `input_schema` / `output_schema`）/
     **`:667-682`**（`add_node` · 关键字全签名）/ **`:928`**（`add_edge`）/
     **`:982-989`**（`add_conditional_edges`）/ **`:1032-1077`**（`add_sequence` ·
     空序列/重名文案）/ **`:1079` / `:1092` / `:1116`**（一行糖三件套）/
     **`:1129-1175`**（`validate` · 源→入口→目标顺序）/ **`:272-335`**
     （`set_node_defaults` · 矩阵四行语义）/ **`:1177-1188`**（`compile` 关键字面）/
     **`:124-128`**（`_get_node_name` 推断）
   - `graph/message.py`（`MessageGraph` · **上游已弃用** ⇒ 「不做」登记的理由锚点）
   - ⚠️ **已实测锚点（2026-12-13 · `inspect.getmembers` 双向差集为空）**：
     freegraph 与上游 `StateGraph` 公开方法面 = 同 10 个
     （`add_conditional_edges` / `add_edge` / `add_node` / `add_sequence` /
     `compile` / `set_conditional_entry_point` / `set_entry_point` /
     `set_finish_point` / `set_node_defaults` / `validate`）——审计展开为
     签名级（参数名/缺省/关键字性）+ 行为级（文案/校验顺序/怪癖）逐条登记
10. 当前代码 / 工件（只读）：`src/freegraph/_stategraph.py`（`add_node` 六关键字 +
    废弃别名 · `_NodeRecord` · `_build_spec` · `validate` 族 · `_wrap_node_action`）·
    `src/freegraph/graph/__init__.py`（门面 10）· `tests/runtime/`（构建器判据面 ·
    B29F1 测试族）· `tests/differential/parity_probe.py`（D-50…D-73）·
    `harness/verification/B6F1/acceptance.py` + `manual-verification.md`（现状 ·
    承接义务 ② 核对对象）· `harness/docs/oss/python/langgraph/`（`graph-api.md` 等
    散文对照）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 文档现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11 / 接力交付） |
|---|---|
| spec（2026-11-15）`add_node` 关键字集 = `defer` / `metadata` / `destinations` | **已过时**：六关键字 + 废弃别名已交付（B29F1 T013 · COMPAT :185 段末 **N-4 销账**为现行权威 · 中段「能力缺口」文字 = 历史） |
| spec / COMPAT 中段「`add_sequence` / `set_node_defaults` **仍为同名桩**」 | **已过时**：两桩已实装（B29F1 T035/T036 · D-19/D-20 判词 SAME · N-4 销账） |
| COMPAT 步 19「待补」印象 | **已提前销账**（:104 · 2026-12-12 B28F1 去告警 + 2026-12-13 B29F1 余量注记 N-3「本行条目全部闭环 · 步 19 无余量」）——但 **spec 级合并**正是本轮要补的 |
| X-7「defer 路由通道类型 DIFF」 | **已销账**（2026-12-12 B28F1 · upstream-parity §4 注记 · 等价映射 `defer-gate-contract.md` §3 · 载体并存治理维持登记 = 非语义缺口） |
| `alias` / C25 | **已正式作废**（2026-11-20 B8F3 · 编号不复用 · D-74 墓碑迁 B8F3 D-142 · 原文保留为历史） |
| X-3「`_build_spec()` 私有冻结内部规格」 | **结构映射成立**（Q10 发起者确认 · B7F2 消费方 · 原则 XII 形态最优 · 维持） |
| X-2 / X-4 / X-5「更严失败信号」 | **当时发起者确认（Q12 选项 A）**——本轮按 Q3 复审登记（预计维持 · 不得静默放宽：D-56/D-58/D-59/D-62…66/D-72 既有断言锁住） |
| spec `Status: Draft` | 62/62 任务已完成 + 多轮接力交付 ⇒ 本轮增量后应同步状态口径（Draft → 已交付+增量中 · 措辞 clarify 轮定） |
| 计数旧口径 | **承接义务 ③ 现行口径**：门面 **10** / 契约层 **38**（B29F1 31→38）/ runtime **32**（COMPAT 机读段以实测为准） |

### 5. B6F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B6F1 行（:35 · 串行步 19）与 v1.0 圆满定义（按 Q1/Q2 裁定裁剪）：

1. **合并销账增量节**（§1.1 六条 · 每条 = 交付方 + 判据锚点 + FR 映射 ·
   拆分而不删：旧 FR 保留、逐条标注历史/被替代）；
2. **上游全量完整性审计登记**（§1.2 · 构造四参数 / 10 方法签名级 / `compile()`
   关键字面 / `validate` 顺序 / 保留字符集 / `_get_node_name` · 上游锚点逐条
   `路径:行号` · 差集为空实测锚点展开）；
3. **X-1…X-7 复审结论**（§1.3 · 逐条维持/撤销/已销账 + 理由）；
4. **圆满定义三点 × 构建器侧钩子面对位表**（§1.4 · mermaid / 事件流导出 /
   钩子可调用 逐条给已交付证据锚点；交换格式缺口 = 余量 + owner（Q4））；
5. **`MessageGraph` 「不做」登记**（§1.5 · 上游弃用锚点 + B2F2 先例）；
6. **回溯修订义务表**（§1.6 · COMPAT 各行 / B29F1 / B28F1 spec 承接注记 /
   `checklists/requirements.md` / `harness/verification/B6F1/acceptance.py` /
   `upstream-parity.md` §1 行号重核实 + §5 复核清单执行 / `plan.md` / `tasks.md`
   增量任务化——本轮只登记）；
7. **零依赖红线复核**：构建器实现路径零第三方 import（`X-6` 鸭子边界 = 宪法 II
   的构成面 · 依赖闭包空集恒绿）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点；只问下面这些「范围裁剪 / 与既有冻结面或宪法冲突 /
v1.0 圆满定义需要拍板」的点。

#### Q1. 本轮的范围定位

spec 已 62/62 完成、COMPAT 交付级已销账——本轮做什么？

- **A（推荐）**：**合并销账 + 完整性审计轮**（纯 spec · 无新实现预期）——把
  B28F1/B29F1/P4 接力交付吸收进 spec 增量节 + 上游全量审计登记 + X 偏离复审 +
  行业报告镜头对位 + 余量登记。若审计发现**真实缺口**（签名漂移/行为分叉）⇒
  登记为增量任务（下一轮实现或本 feature 补做按缺口规模另裁）。理由：
  ① spec = 判据权威（原则 XI），交付已跑在前面 ⇒ spec 必须追上，否则后续
  feature 承接无据；② 公开面差集已实测为空 ⇒ 大概率零新实现 ⇒ 风险可控；
  ③ 与 B7F1 clarify 先例同构（对已交付 spec 的增量修订轮）。
- **B**：合并销账 + 发现缺口**当轮直接实现**——范围弹性大；但违反
  「spec 先行 · 判据冻结后实现」纪律，且缺口规模未知。
- **C**：自定义组合（你指定）。

#### Q2. 完整性审计的深度

- **A（推荐）**：**签名级 + 行为级双轨**——签名/参数/缺省/关键字性逐行对上游
  `state.py`（行号重核实）；行为级复跑 D-50…D-73 三态 + 新增取证点（构造四参数
  形态 / `validate` 顺序 / 保留字符 / 名字推断 / 一行糖等价性）。理由：v1 圆满 =
  runtime 能力全对齐（原则 XI 逐字含怪癖）；「方法名对齐」≠「签名对齐」≠
  「行为对齐」，三层都要有登记。
- **B**：仅签名级（轻量）——行为漂移漏网（不推荐 · 除非实证既有测试已全覆盖）。

#### Q3. X-2 / X-4 / X-5「更严失败信号」的复审处置

三条更严项（`path_map` 非法形态 `TypeError` · 缺 `action` 拒绝 · 空节点表拒绝）
当时经发起者 Q12 确认（选项 A）。

- **A（推荐）**：**维持 + 复审登记**——逐条对「上游 1.2.11 现状 + 圆满定义」
  复核并写结论（预计全部维持：更严 = 允许方向 · 宪法「更严」列 + 既有断言
  D-56/D-58/D-59/D-62…66/D-72 锁住）；X-6（零依赖鸭子边界）按宪法 II 维持；
  X-1 tombstone / X-3 结构映射 / X-7 已销账 = 登记复核通过。
- **B**：一律放宽到上游行为——违反「更严允许」原则 + 打破既有断言面（不推荐）。

#### Q4. 图描述交换格式（行业报告 §3.2「⚠️ 部分」缺口）

报告指出：图数据类有（`Graph`/`Node`/`Edge`）但**没有**「编辑器友好的可编辑
JSON schema + 反向构建」。这属于圆满定义第 2 点③「钩子可被调用」的边缘。

- **A（推荐）**：**登记余量 + owner · 本增量不做**——构建器侧钩子面已齐
  （`get_graph()` 数据类 / mermaid / 7-mode 事件流 / trace_policy / OTLP 导出
  均已交付）；「可编辑 JSON + 反向构建」= 新契约面（编辑器交换协议设计）⇒
  登记为后续 feature 候选（owner 由发起者拍板 · 如 B26 系或独立立项）。
  理由：① B6F1 判定 = 同名同签名（初稿锚点）；② 圆满定义③的「钩子/接口/SDK」
  现有面已满足（第三方可基于 `get_graph()` + 事件流 + trace 开发工具）；
  ③ 避免构建器轮范围爆炸。
- **B**：纳入本增量（交换格式契约设计 + 反向构建实现）——范围爆炸 + 偏离
  B6F1 判定锚点（不推荐）。

#### Q5. 差分 / 验收面的同步处置

- **A（推荐）**：**登记同步义务（实现轮同批）**——D-50…D-73 复核（B29F1 签名
  变化后全量回归 3553 绿 = 未破的实证 · 但三态判词与行号锚点需按 §5 复核清单
  重核实）+ `harness/verification/B6F1/acceptance.py` 现状核对（承接义务 ②：
  腐烂即同批修）+ 上游锚点行号重核实清单落 spec。理由：本轮纯 spec ⇒ 同步动作
  登记为义务；B29F1 已示范「acceptance 同批同步」纪律。
- **B**：本轮顺带重建全部差分场景——浪费（D-50…D-73 + B29F1 D-17…D-21 已覆盖
  构建器判据面）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B6F1 合并销账与完整性审计（增量）`；旧
   `## Clarifications and Rulings` / 裁定编号映射 / FR / SC / Key Entities /
   6 个用户故事 / 承接条款 H-1…H-7 / 下游承接条款**保留**，但逐条标注哪些是
   历史、哪些被本增量替代（**不要留下两套互相矛盾的 MUST**）；C25/`alias` 与
   D-74 墓碑原文保留。
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 差分场景锚点），至少覆盖：
   - 六关键字 + 废弃别名的接受面与映射（B29F1 判据锚点回填 · 零 `TypeError` +
     warning 捕获）；
   - `add_sequence` / `set_node_defaults` 的行为判据（矩阵四行 / per-node 恒优先 /
     文案逐字）；
   - 一行糖三件套 ≡ 边糖等价（P4 判据锚点）；
   - `validate` 顺序与保留字符集（上游锚点 + 既有断言映射）；
   - X-1…X-7 复审结论逐条（维持/撤销/已销账 + 理由）；
   - **零依赖红线**（构建器路径零第三方 import · AST / `sys.modules` 门禁 ·
     依赖闭包空集恒绿 · X-6 边界维持）。
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / freechain
   再说」；每条缺口给 **v1 owner**（本 feature / B7F2 / B26 系 / 独立立项——
   按 Q4 裁定）；`MessageGraph` = 「不做」登记（上游弃用锚点）而非「缺口」。
4. **上游证据**：每条上游引用标注 `langgraph 1.2.11` + `路径:行号`（§3.9 已给
   2026-12-13 前锚点；clarify 轮 MUST **重新核实**，不得沿用其他补丁版行号；
   行为断言 MUST 有实测支撑——原则 VIII / XI）。
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b6f1-stategraph-builder/spec.md`（本轮落点）+
     `contracts/upstream-parity.md`（§1 行号重核实 · §5 复核清单执行登记 ·
     §4 X 表复审注记——实现轮同批）
   - `COMPAT.md`（B6F1 行 :35 状态口径 · 串行步 19 :104 · `StateGraph` 行 :185
     中段历史文字与段末 N-4 的一致性复核 · 功能域 A 行 :257——**本轮不动**，
     登记义务）
   - `specs/b29f1-node-policies/` + `specs/b28f1-defer-global-finalizer/`
     （承接注记交叉核对 · 双向锚点）
   - `harness/verification/B6F1/acceptance.py` + `manual-verification.md`
     （**同批同步** —— 承接义务 ②）
   - `checklists/requirements.md`（重新校验）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化 · Status 口径更新）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
7. **澄清完成后**：写回 `specs/b6f1-stategraph-builder/spec.md`；重新校验
   `specs/b6f1-stategraph-builder/checklists/requirements.md`；在完成报告中列出
   「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B6F1 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 / 接力交付现实冲突的
  「现行」MUST（历史文字保留但标注清楚）；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：六关键字 / 两桩 / 一行糖 / 去告警逐条有判据锚点与 FR 映射；
  交换格式余量有 owner；**没有「留给 v2」的 runtime 项**；
- **零依赖红线不破**：与宪法 v1.7.0 / v1.17.0 一致；
- **承接义务三条已登记**：① 既有冻结断言扫描清单（实现轮触碰面）②
  acceptance.py 同批同步 ③ 现行口径重读（门面 10 / 契约层 **38** / runtime 32）；
- 列出下一棒要更新的文件与 feature（**步 20 B31F1 Store** 预告）；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B6F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B6F1 是 COMPAT §4.1 的**第 19 步**（前置 = 第 18 步 **B29F1 ✅
  已交付**（2026-12-13 · 六关键字 + 两桩退役 + GAP-1 拒绝面））；COMPAT 交付级
  已销账（N-3「步 19 无余量」）⇒ 本轮 = **spec 级合并 + 审计**；**后继**：步 20
  **B31F1**（`MemoryStore` · `Runtime.store` · `compile(store=)` 生效）。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · §3.2 交换格式 ·
  IDE 边界；**注意旧定位已被 COMPAT v1 清单取代**）· `harness/docs/oss/python/
  langgraph/` 官方文档（`graph-api.md` 等散文对照）· `COMPAT.md` 的 B6F1 /
  B29F1 / B28F1 / `StateGraph` 行 / 功能域 A 行。
- **承接义务（现行口径）**：① 破冻结面的 feature MUST **同批扫描既有冻结断言**
  （B5F1 增量教训 15 处 / 11 文件 · B29F1 增量 RED-3 五处同批）；② MUST
  **同批同步对应 `harness/verification/<feature>/acceptance.py`**；③ 引用公开面
  时按**现行口径**重读——**门面 10 / 契约层 38（B29F1 31→38）/ runtime 32**。
- **B29F1 轮的直接教训**（本轮审计可引用）：接力交付时「COMPAT 行销账」与
  「spec 判据合并」是两件事——B29F1 已把 N-3/N-4/N-6 销账注记落全，本轮把
  B6F1 spec 本体补齐后，这条链才算闭环。