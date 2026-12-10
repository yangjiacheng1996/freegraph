# B8F3 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B8F3 spec（`context` 独立通道 + `RunConfig` 运行期接线 ·
> **核心部分已交付**——C21 / C22 接线 + alias 彻底移除 · tasks 43/43 `[X]` ·
> T-1…T-7 追认已由发起者本人签署 2026-11-20 · 2026-11-26 追加追认 ·
> FR-001…FR-022 · SC-001…SC-012 · 承接条款 H-1…H-5 / D-1…D-4 · 裁定 1…6 ·
> X-1 / X-2 / X-3 · 文末已有 2026-12-09 边界注记（B7F3 spec §9 R-3 回填））做
> 「**`context=` 关键字接线 + `context_schema` 校验 / coerce · v1.0 runtime 完整性**」
> 的**增量修订**（B7F3 增量 §6 **L-7 / L-8** 的 owner 落地 · 串行步 12）。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B8F3**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b8f3-node-alias-context` 结尾。
> `.specify/feature.json` 已切到 B8F3；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B8F3（`context` 独立通道 + `RunConfig` 运行期接线 · 核心已交付 · 前置
B7F3 / B8F1 / B8F2 等 · 后继按 COMPAT 串行步 = B8F2 余量 / B16F1）** 的现有 spec
做一次**增量修订**：把上游 LangGraph 的 **`invoke(..., context=)` /
`stream(..., context=)` 关键字入口**与 **`context_schema` 校验 / coerce**
接线落地（B7F3 增量余量 **L-7 / L-8**），并按「`Runtime` 已存在」重读旧条目。
依据：

- **`specs/b7f3-invoke-full-state/spec.md` §6 L-7 / L-8**（余量表 · 2026-12-09）：
  - **L-7**：`invoke(..., context=...)` 关键字未提供（`Runtime.context` 现走
    `RunConfig.context` 透传 · 裁定 20 ③）⇒ owner = **B8F3**（additive 签名扩展 +
    `context_schema` 校验 / coerce 同批接线）；**接线后自动生效判据** =
    「`Runtime.context` 数据源自动扩为『**关键字优先 · `RunConfig.context` 兜底**』」。
  - **L-8**：`context_schema` 校验 / coerce 不在 B7F3 增量（越界步 12）⇒ owner =
    **B8F3**（COMPAT :41 / :97 · 边界注记已回填其 spec）。
- **`specs/b8f3-node-alias-context/spec.md` 文末边界注记（2026-12-09）**：
  `Runtime` 类本体已由 B7F3 增量交付 ⇒ 本 feature（串行步 12）**剩余范围** =
  `context_schema` 校验 / coerce + `invoke(..., context=)` 关键字接线 ·
  **不重开**已交付的注入机制。
- **`COMPAT.md` :41（B8F3 行）**：「落地 **`Runtime`** 对象；`context_schema`
  校验 / coerce」——`Runtime` 对象部分已随 B7F3 增量交付，**余量即本轮范围**。
- 上游锚点（`langgraph 1.2.11` · `.venv` 实测 · 2026-12-10 重核，行号以实测为准）：
  - `pregel/main.py:3783-3843`：compiled `invoke` 重载组——`context: ContextT | None
    = None` 为 **keyword-only** 参数（`*` 之后）；`stream` 同款（实测参数表含
    `context`）；
  - `pregel/main.py:4337`：`_coerce_context(context_schema, context)`——
    `context is None` ⇒ `None`；`context_schema is None` ⇒ **原样透传**；
    `context` 是 `dict` 且 schema 是 **BaseModel 或 dataclass** ⇒
    `context_schema(**context)`；**其余（含 TypedDict / 非 dict）一律原样透传**；
    调用点 `pregel/main.py:2873`（invoke 路径）/ `:3316`（stream 路径）——
    即 coerce 发生在**运行入口**，不是构建期；
  - `graph/state.py:212-264`：`StateGraph.__init__(state_schema,
    context_schema=None, *, input_schema, output_schema, **kwargs)`——
    `context_schema` 是**第二位置参数**；旧名 `config_schema` 已 deprecated
    （`LangGraphDeprecatedSinceV10` 警告）；
  - `langgraph/runtime.py:198`：`Runtime.context`（B7F3 增量已交付 · 本轮不重开）。
- freegraph 现状（实测 · 2026-12-10）：
  - `src/freegraph/_stategraph.py:1096`：`StateGraph.__init__` 已有
    `context_schema: Any = None` 形参——**接受但不使用**（spec Assumptions 原文）；
  - `src/freegraph/_stategraph.py:727`：`CompiledGraph.invoke(input, config=None)`
    ——docstring 明示「**签名（逐字冻结 · 契约 §1）**」⇒ 本轮 additive 扩展
    **破该冻结面**；
  - `src/freegraph/_stategraph.py:788`：`CompiledGraph.stream(input, config=None,
    *, stream_mode, version, subgraphs)`——additive 关键字先例 = B8F2 的
    `version` / `subgraphs`；
  - C21 通道已交付：`RunConfig.context` 唯一来源 + run-scoped contextvar 载体
    （`src/freegraph/runtime/_context.py`）+ 节点侧 `state.context` 视图（裁定 2）
    + `Runtime.context` 透传（B7F3 裁定 20 ③）。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就必须对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；治理机制 = 宪法原则 XI
   「上游版本变化重新核实」+ 原则 XII「最优设计优先 · 破冻结面三条」+ COMPAT
   维护规则——**机制已在，照章执行**。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**（B22F1 已交付）；
   ② **运行时事件流数据可导出**，能加载到第三方平台（如 **LangFuse**）；③ 图框架
   **不亲自实现交互式调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，让后续
   开发者基于图框架开发出自己的 IDE / RPA 工具。一句话：**数据可导出、可被调用**，
   图框架就算圆满。
3. **B8F3 在其中的位置**：`context=` 关键字是「**可被调用**」SDK 钩子层的**入口侧
   收口**——上游生态的调用方（IDE / RPA / 平台侧工具）以最熟悉的
   `invoke(graph, input, config, context=...)` 形态传入 run-scoped 业务上下文；
   `context_schema` 把这个钩子变成**声明式、机器可读的契约**（类型化的运行期
   上下文 = 事件流关联数据的一部分，服务可视化三要素 ② / ③）。本轮增量是
   「对齐上游全部 runtime 能力」串行清单的**步 12**（步 11 B7F3 ✅ 2026-12-09
   增量已交付）。**参考** `harness/reports/图框架的行业定位.md`（§0 TL;DR /
   §2.1 可视化三层 / §2.3 freegraph v1 取证 / §3 图框架提供哪一层 / §4 RPA 增益
   ——IDE 边界与「数据面优先」的论据）。
   ⚠️ 该报告的旧定位已被 **COMPAT.md 的 v1 圆满清单**（2026-11-26 · v2 取消）
   取代——以 COMPAT v1 清单 + 发起者本定义为准；报告仅取分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：:41（B8F3 行）· :97（串行步 12 行）· v1 圆满清单 · 覆盖表 :142
   （「B7F3 + B8F3 → B31F1 / B34F1」）· 机读段（`CompiledGraph.<method>` 行名口径）。
2. `specs/b8f3-node-alias-context/spec.md` **全文**——尤其：「范围变更」（C25 作废
   的权威声明）· 承接条款 H-1…H-5 与撤回承接 W-1…W-4 · **2026-12-09 边界注记** ·
   Q1…Q4 裁定原文 · 裁定 1…6 · FR-001…FR-022 · SC-001…SC-012 · Edge Cases ·
   Upstream Parity §1（P-01…P-11）/ §2（E-01…E-05）/ §3（D-137…D-144）/ §4
   （X-1…X-3）/ §5（T-1…T-7）· Assumptions · Out of Scope。
3. `specs/b7f3-invoke-full-state/spec.md`：增量节 §6（L-1…L-8 · 尤其 **L-7 / L-8**）·
   裁定 17–21（尤其 **裁定 20 ③**「`Runtime.context` = `RunConfig.context` 透传 ·
   关键字属 additive 签名扩展 ⇒ 登记给 B8F3」）· §9 承接表 **R-3**（边界注记的
   出处）。
4. `harness/verification/B8F3/manual-verification.md`：§3.5 T-1…T-7 追认（发起者
   2026-11-20 签署 · 唯一一次额度）· 2026-11-26 追加追认——确认**已交付部分的
   验收边界**，本轮增量是**新的追认议题**（见 §6 Q5）。
5. `specs/b8f3-node-alias-context/contracts/`：`context-channel-contract.md` ·
   `upstream-parity.md`（三态标注的**第二份**——修订时必须双侧同改）·
   `alias-removal-contract.md`（历史 · 不重开）。
6. `harness/features/B7F3_clarify_修改提示词.md`：**模板先例**（本轮提示词的
   结构 / 纪律口径与其一致；其中「使用备注」的承接义务三条同样适用）。
7. `harness/features/B8F3_节点别名与context通道.md`：初稿提示词——**C25 段落只作
   历史事实**，MUST NOT 作为本轮交付要求（spec「范围变更」已声明取代）。
8. `harness/reports/图框架的行业定位.md`（§2 / §3 / §4 / §6 · 分析框架 · 注意旧
   定位已被 COMPAT v1 清单取代）。
9. 上游锚点重核（`.venv` · `langgraph 1.2.11`）：`pregel/main.py:3783-3843` ·
   `:4337`（`_coerce_context`）· `:2873` / `:3316`（调用点）· `graph/state.py:212-264`
   · `langgraph/runtime.py:198`。**clarify 轮 MUST 重核行号与语义**（宪法原则 XI）。
10. 现行代码：`src/freegraph/_stategraph.py:727 / :788 / :1096` ·
    `src/freegraph/runtime/_context.py`（C21 载体）·
    `src/freegraph/contracts/types.py`（`RunConfig.context` · `Runtime` 消费面）。

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

1. **FR-002 现行文**：「本 feature MUST NOT 新增 `invoke(..., context=...)` /
   `stream(..., context=...)` 关键字；`context` 只经 `RunConfig` / mapping 提供」
   ——这是 **2026-11-20 的范围裁定**，已被 **B7F3 增量（2026-12-09）L-7 重新指派
   给本 feature**。本轮 MUST **显式翻转**：原文保留 + 追加修订注记（拆分而不删 ·
   原则 VIII），新 FR 续接编号。
2. **FR-009 / Assumptions / Out of Scope**：「MUST NOT 实现 `context_schema`
   （不校验 / 不 coerce）」「`context_schema` 参数保持『接受但本 feature 不使用』」
   「Out of Scope：`context_schema` 的声明式 schema、校验、coerce」——同上，已被
   **L-8** 重新指派。同样 MUST 显式翻转 + 修订注记。
3. **承接条款 H-1 现行文**：「B8F3 MUST 在不改变 `invoke` 签名与终态形状的前提下
   完成 `context` 接线」——「核心接线」部分已交付成立；但本轮 L-7 **恰要扩展
   `invoke` 签名**（keyword-only additive）。H-1 的措辞 MUST 加注记收窄：
   「不改变**既有参数与终态形状**；additive keyword-only 扩展归增量轮（L-7 ·
   破冻结面走追认）」。
4. **spec Status 行 = "Draft" 已过期**：tasks 43/43 `[X]` · 追认已签署 ·
   `harness/verification/B8F3/` 验收记录在案 ⇒ 本轮 MUST 把 Status 更新为
   「已交付 + 增量修订中」（或仓库现行等价口径）。
5. **B7F3 契约 §1「invoke 签名逐字冻结」**（`src/freegraph/_stategraph.py:727`
   docstring 自证）⇒ L-7 落地即**破冻结面**，必须进本轮的破面清单 + 追认包
   （见 §6 Q5 · §7 硬性要求）。
6. **X-1 的访问形态分叉已收窄**：B7F3 增量后 freegraph 节点**同时**可经
   `Runtime.context`（上游同款 · 裁定 20 ③）与 `state.context`（freegraph 自有 ·
   裁定 2）读到同一 context ⇒ P-03 / D-138 / X-1 的三态判词按「`Runtime` 已存在 +
   关键字将落地」重读（见 §6 Q4），MUST NOT 沿用 2026-11-20 的「仅 RunConfig
   单形态」旧表述。
7. **上游版本注记漂移**：spec 取证行写 `langchain-core 1.7.6`，`.venv` 现为
   **1.9.1**（`langgraph` 仍 1.2.11）——B8F3 行为锚点均不涉 langchain-core API，
   预期零影响，但 clarify 轮 MUST 重核并在 spec 注记漂移事实（宪法原则 XI）。

### 5. B8F3 本次要覆盖的改动面（增量修订范围）

1. **L-7 · `context=` 关键字接线**（additive · 上游同款）：
   - `CompiledGraph.invoke(input, config=None, *, context=None)` 与
     `CompiledGraph.stream(input, config=None, *, ..., context=None)`——
     **keyword-only**、默认 `None`、既有调用零变化（上游同款形态：
     `pregel/main.py:3783-3843`）；
   - 数据源优先级 = **关键字优先 · `RunConfig.context` 兜底**（L-7 生效条件原文）；
     落到既有 run-scoped contextvar 载体（`runtime/_context.py`），**MUST NOT**
     新增第二条运行期通道、MUST NOT 改动 `run_graph` / `run_super_step*` 签名
     （FR-010 口径延续）；
   - `context` 仍然：不进状态 / 归约 / 终态 / `values` 载荷 / checkpoint（FR-003
     逐字不变）· 不塞 `configurable`（FR-007 逐字不变）· 不跨运行泄漏（FR-008
     逐字不变）；
   - `Send` / `Command` 路径不受影响（context 是 **run-scoped** 不是 task-scoped；
     Edge Cases 的 `Send.arg` 边界口径不变）。
2. **L-8 · `context_schema` 校验 / coerce**（上游同款 `_coerce_context` 语义）：
   - 构建期：`StateGraph(state_schema, context_schema=...)` 形参**从「接受但不
     使用」变 active**（第二位置参数 · 上游同款；`config_schema` 弃用警告是否
     需要 = 决策点之外的实现细节，freegraph 无 `config_schema` 历史 ⇒ 预期不接）；
   - 运行期：coerce 发生在**运行入口**（上游位置 = `pregel/main.py:2873 / :3316`），
     语义逐条对齐 `_coerce_context`（`:4337`）：`None` ⇒ `None` · schema `None`
     ⇒ 透传 · `dict` + BaseModel/dataclass ⇒ `schema(**context)` · 其余（含
     TypedDict / 非 dict）⇒ 透传；
   - **零依赖红线**：freegraph MUST NOT import pydantic / langchain-core ⇒
     BaseModel 分支的实现形态（鸭子类型检测等）= 决策点 **Q2**；
   - 失败信号：`schema(**context)` 构造失败（缺必填 / 类型不符）时的信号形态
     （原异常直达 vs 包装）——上游行为 = **原异常直达**（`context_schema(**context)`
     裸调用）⇒ 按上游优先照抄，clarify 轮实测确认后写死。
3. **旧条目重读与翻转**（拆分而不删）：FR-002 / FR-009 / H-1 / Assumptions /
   Out of Scope 的对应句加修订注记；E-02 / E-05 / P-03 / X-1 / D-138 / D-140 按
   「`Runtime` 已存在 + 关键字将落地」重读并更新三态判词（双侧同改：spec §1/§3/§4
   表 + `contracts/upstream-parity.md`）。
4. **编号续接**（现行最大值之后）：FR-023… · 裁定 7… · SC-013… · 差分场景
   **D-153…**（现最大 D-152 · B7F3 增量已占用 D-148…D-152）· X-4…（如需新偏离）·
   T-8…（破冻结面回溯清单 · 如需）。**MUST NOT** 复用已作废编号（C25 教训）。
5. **冻结面扫描与承接义务三条**（宪法现行 · B15F1 教训起）：① 破冻结面的
   feature MUST **同批扫描既有冻结断言**（至少：B7F3 契约 §1 签名冻结 docstring +
   对应签名断言测试 · facade API 契约 · `tests/facade/test_invoke_purity.py` 类
   守卫）；② MUST **同批同步** `harness/verification/B8F3/acceptance.py`；
   ③ 引用公开面按**现行口径**——门面 **10** / 契约层 **29** / runtime **32** /
   compiled 持有面 **12 键** / COMPAT 机读段 **35** 行（clarify 轮重核）。
6. **登记不实现**（MUST NOT 越界）：checkpoint 持久化 context（B14F1 及以后 ·
   D-1 不变）· `Runtime` 五字段任何改动（B7F3 已交付 · 不重开）· Store /
   平台向字段（X-7 / B31F1 / B34F1）· `stream` v2 信封余量（COMPAT 步 13）·
   alias（C25 墓碑）。

### 6. 必须先问我的决策点（最多 5 个）

> 纪律：宪法原则 XI「上游有答案 ⇒ 照抄 ⇒ 不问用户」。**只问上游没有答案的**；
> 每个问题给推荐项 + 理由，我拍板后写进「Clarifications」新会话节。

#### Q1. 范围：`stream(..., context=)` 是否同批接线？

- **A（推荐）**：`invoke` 与 `stream` **同批**接 keyword-only `context=`——上游
  `stream` 实测同款有 `context` 参数；发起者总纲①「v1 对齐上游全部 runtime
  能力」；L-7 文字虽只点名 `invoke`，但其「上游同款」依据（`main.py:3783-3843`）
  覆盖两入口。
- B：只接 `invoke`，`stream` 登记余量给后续——违背总纲①，且 `stream` 侧余量会
  再造一条 L 账。

#### Q2. 零依赖红线下 BaseModel coerce 分支的实现形态？

上游 `_coerce_context` 的 `issubclass(context_schema, BaseModel)` 依赖
langchain-core / pydantic；freegraph 零依赖（FR-017 / P-11 红线）。

- **A（推荐）**：**鸭子类型检测**——检测 `context_schema` 类上存在 pydantic v2
  特征属性（如 `model_fields`）且可 `**dict` 构造 ⇒ 走 `context_schema(**context)`；
  freegraph 自身 **MUST NOT import pydantic**（守卫测试按源码 import 扫描）；
  dataclass 分支 `is_dataclass` 同款；TypedDict / 其余透传（上游同款）。行为对
  「用户环境恰有 pydantic」的场景与上游一致，差分探针用 **dataclass 分支**做
  两侧可比断言（零依赖可复现）。
- B：只支持 dataclass / TypedDict，BaseModel 传入 ⇒ 按「非 BaseModel/dataclass」
  透传 + 登记 X-#（STRICTER/DIFF）——功能弱于上游，违背总纲①，仅作兜底选项。

#### Q3. 关键字 `context=` 与 `RunConfig.context` 同时提供时的优先级？

- **A（推荐）**：**关键字优先 · `RunConfig.context` 兜底**（L-7 生效条件原文已
  如此承诺）；**不报错**——上游无 `RunConfig.context` 概念、无冲突语义可抄，
  这是 freegraph 自有面的合并规则，需要发起者拍板。
- B：两者同时提供且不相等 ⇒ 抛错（更严但上游无此行为，且 mapping 形态 config
  经 `from_dict` 也落 `RunConfig.context`，误报面大）。

#### Q4. P-03 / D-138 / X-1 的三态判词如何更新？

关键字落地后，context 的**输入侧**与上游同款（`invoke(..., context=...)`）；
**访问侧** freegraph 是双形态超集（`Runtime.context` 上游同款 + `state.context`
自有冻结形态并存）。

- **A（推荐）**：拆分两子面更新——输入侧 P-03 判词 **DIFF → SAME**（关键字接线
  后）；访问侧 X-1 **收窄**为「`state.context` 为 freegraph 超集能力」（保留
  X-1 编号 + 修订注记，MUST NOT 删除历史）；D-138 判词修订为「值 SAME +
  访问形态超集登记」。双侧（spec + `contracts/upstream-parity.md`）同批改。
- B：整体维持 DIFF 只加注记——判词与实况不符（假 DIFF 同样是三态标注失真）。

#### Q5. 本轮增量是否构成新的追认包？

L-7 的 additive 签名扩展**破** B7F3 契约 §1「invoke 签名逐字冻结」+ 可能的
facade 签名断言；L-8 把 `context_schema` 从「不使用」变 active（能力激活）。

- **A（推荐）**：构成——按「**增量轮 = 独立闭环 = 独立额度**」先例（B7F3
  2026-12-09 · 方案A · 已登记 §9.5.3 待宪法修订）⇒ 本轮追认包 = 破面清单
  （T-8… 续接）+ 发起者本人签署一次；clarify 轮只列清单，签署留在验收轮。
- B：论证 additive 不破冻结面、仅登记——与 B7F3 增量轮先例不一致，MUST NOT
  未经发起者同意走此路径。

### 7. 修改 spec 的硬性要求

1. **拆分而不删**（原则 VIII）：所有被翻转的旧 MUST NOT（FR-002 / FR-009 / H-1 /
   Assumptions / Out of Scope 对应句）**原文保留** + 追加「增量修订（日期）：
   由 L-7 / L-8 翻转 ⇒ 见 FR-023…」式注记；历史事实 MUST NOT 重写。
2. **三态标注一致**：spec 的 Upstream Parity 表与 `contracts/upstream-parity.md`
   是**双份维护**——任何判词（SAME / STRICTER / DIFF）变更 MUST 双侧同改、逐字
   一致；上游锚点 MUST 带 `路径:行号` 且 clarify 轮重核（版本 1.2.11）。
3. **判据只可更严不可放宽**：C4 / I-1（`context is None` ⇒ 精确 `dict`）、
   FR-003 / FR-007 / FR-008 / FR-010 / FR-017…FR-019 的既有判据逐字不变；
   新增判据（关键字 / coerce / 优先级）不得弱化任何既有断言。
4. **编号纪律**：FR / 裁定 / SC / D / X / T 一律**续接**现行最大值；C25 类作废
   编号 MUST NOT 复用；差分场景续接 **D-153…** 并保持「判词分布」小结同步。
5. **上游优先**：每个新 FR 的语义点先对上游取证（`_coerce_context` 四分支 /
   keyword-only 形态 / coerce 调用位置）；上游没有答案的才进 §6 决策点。
6. **冻结面盘点（现行口径 · clarify 轮重核）**：门面 **10** / 契约层 **29** /
   runtime **32** / compiled 持有面 **12 键** / COMPAT 机读段 **35** 行 /
   L1 协议十三法；本轮预期**符号集零变化**（`context=` 是参数不是符号 ·
   `context_schema` 是既有形参激活）——若发现需要新增公开符号，MUST 在决策点
   升级问我。
7. **承接义务三条同批登记**：① 冻结断言扫描清单（沙箱实测 · B7F3 契约 §1 +
   facade 签名断言 + acceptance 守卫）② `harness/verification/B8F3/acceptance.py`
   同批同步义务 ③ 现行口径重读结果。
8. **登记不实现**：checkpoint 持久化（B14F1）· Store / 平台向（X-7 · B31F1 /
   B34F1）· v2 信封余量——Out of Scope 节按现状保留 + 追加本轮新 Out of Scope
   （如有）。

### 8. 完成标准

- B8F3 spec 不再包含与 L-7 / L-8 冲突的「现行」MUST NOT（FR-002 / FR-009 /
  H-1 / Assumptions / Out of Scope 全部有修订注记且指向新 FR）；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **上游完整性**：`context=` 关键字形态 / coerce 四分支 / 优先级 / 失败信号
  逐条有上游锚点（`langgraph 1.2.11` + `路径:行号` · clarify 轮重核）；
  **没有「留给 v2」的 runtime 项**（总纲①）；
- **P-03 / D-138 / X-1 判词更新**且 spec 与 `contracts/upstream-parity.md`
  双侧逐字一致；
- **既有行为零回归**的判据写明：缺省调用（不传 `context=` / 无 `context_schema`）
  的全部可观察行为逐字不变（C4 / 终态键集 / 路由 / 流式）；
- **破冻结面清单 + 追认包**列出（T-8… 续接 · Q5 裁定形态）；
- **编号续接表**（FR-023… / 裁定 7… / SC-013… / D-153…）与判词分布小结列出；
- 列出下一棒要更新的文件与 feature（plan / tasks / COMPAT :41 / :97 /
  verification README / acceptance.py）；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先
  更新 plan / tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan / tasks / COMPAT，这是
  预期行为：本轮只把「要什么」定清楚；**plan / tasks / COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B8F3，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B8F3 是 COMPAT §4.1 的**第 12 步**（前置 = 第 11 步 **B7F3 ✅**
  2026-12-09 增量已交付 · run #86 7/7 绿）；B8F3 **核心部分已交付**（C21 / C22 +
  alias 移除 · 追认 2026-11-20 / 2026-11-26 已签署）——**本轮是增量修订，不是
  greenfield**；后继按串行表 = 步 13 **B8F2**（v2 信封余量）→ 步 14 **B16F1**
  （时间旅行 · L-2 `run_id` owner）。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · 数据面 · IDE
  边界；**注意旧定位已被 COMPAT v1 清单取代**）· `harness/docs/oss/python/
  langgraph/` 官方文档（context 相关散文对照：`graph-api.md:999-1035`）·
  `COMPAT.md` 的 B8F3 / B7F3 行 · 机读段 · 覆盖表 :142。
- **承接义务（现行）**：① 破冻结面的 feature MUST 同批扫描既有冻结断言；
  ② MUST 同批同步 `harness/verification/B8F3/acceptance.py`；③ 引用公开面按
  现行口径重读——门面 **10** / 契约层 **29** / runtime **32** / 持有面 **12 键** /
  机读段 **35** 行。
- **B8F3 增量的既有承接**（已在 spec 文末边界注记）：`Runtime` 本体不重开；
  L-7 落地后 `Runtime.context` 数据源自动扩为「关键字优先 · `RunConfig.context`
  兜底」（B7F3 §6 L-7 生效条件原文）；L-8 落地后接线注记回登 B7F3 §6。
- **敏感数据红线**：本轮任何提交 MUST NOT 含密钥 / token；`.env` / `.venv` 已被
  `.gitignore` 覆盖。
