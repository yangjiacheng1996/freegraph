# B7F3 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B7F3 spec（`invoke` 返回完整状态 · 已交付 · 2026-11-15/16 基线 ·
> FR-001…FR-028 · SC-001…SC-020 · 承接条款 H-1…H-9 · 裁定 1…16 · X-1 偏离登记 ·
> 文末已有 B13F1 / B6F1 / B7F2 承接节 + 2026-12-07 B14F1 承接注记）做
> 「**节点签名注入 `Runtime` + `invoke` 键集口径收口 · v1.0 runtime 完整性**」的
> 增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B7F3**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b7f3-invoke-full-state` 结尾。
> `.specify/feature.json` 已切到 B7F3；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B7F3（`invoke` 返回完整状态 · 已交付 · 前置 B7F1 / B7F2 / B10F1 等 ·
后继 B8F3）** 的现有 spec 做一次**增量修订**：让门面执行层对齐上游 LangGraph 的
**节点签名 `Runtime` 注入能力**，并按 **v1.0 圆满定义**收口 `invoke` 键集口径。
依据：

- **`COMPAT.md` 的 B7F3 行**（:38 ·「**补**：节点签名注入 **`Runtime`**
  （`context` / `store` / `stream_writer` / `previous` / `execution_info`）；
  `invoke` 返回键集口径（X-1 裁定：对齐上游「省略无值 key」或保留更严并文档化）」
  · 锚点 `runtime.py:114-119` · `pregel/main.py:3783`）；
- **串行步 11**（:96 ·「节点注入 `Runtime`」· 前置 = 步 10 **B15F1 ✅ 已交付**
  （2026-12-08 · 十三法真实现 + 序列化面增量）· 后继 = 步 12 **B8F3**）；
- **B8F3 行**（:41 ·「**补**：落地 **`Runtime`** 对象；`context_schema` 校验 / coerce」
  · 锚点 `runtime.py:114-119,198-219`）——**B7F3 / B8F3 的边界必须划清**（Q1）；
- **B14F1 增量对本 feature 的指名承接**（`specs/b14f1-checkpointer-memory-saver/spec.md`
  增量节 **I-9** · 已落 `harness/features/B7F3_invoke返回完整状态.md` 文末
  「2026-12-07 承接注记」）：「**I-9**：`consume()` 的**运行期消费**归本 feature
  （DR-3 余量 · B14F1 增量只登记 owner、未实现）」；
- **v1.0 圆满定义**（发起者 · 见 §2）。

即：

1. **`Runtime` 对象 + 节点签名注入**——上游 `langgraph/runtime.py` 的
   `Runtime`（`:125` 类 · `Generic[ContextT]` · 字段 `context` / `store` /
   `stream_writer` / `heartbeat` / `previous` / `execution_info` / `server_info` /
   `control` · `:198-219`；docstring 明写 5 个访问器
   `context` / `store` / `stream_writer` / `previous` / `execution_info`）；
   注入机制 = **签名检测**（上游 `_internal/_runnable.py:166` 的
   `KWARGS_CONFIG_KEYS`「运行期可注入 kwarg 清单」+ `:363`「函数接受该 kwarg ⇒
   记录注入键」——**节点声明 `runtime` 参数才注入** · 既有节点零改动）；
   freegraph 现状**无 `Runtime` 类型**（实测 · `src/freegraph/` 零命中）；
   `stream_writer` 载体**已有**（`runtime/_stream_context.py:116`
   `get_stream_writer()` · contextvar · 无流 no-op · B8F2 交付）⇒ MUST 复用
   同一载体、MUST NOT 另立第二条流路径；
2. **`invoke` 返回键集口径收口（X-1 再裁定）**——现状 X-1 = **STRICTER**
   （返回全 schema key 集 · 未写者填 `None` · 上游省略；裁定 3 · 附「返回值是
   只读快照 · MUST NOT 原样回喂」禁令）；COMPAT 行明示**两个选项**：「对齐上游
   『省略无值 key』**或**保留更严并文档化」⇒ 本增量必须**拍板其一并写死**（Q3）；
3. **`consume()` 运行期消费（I-9）的处置**——B14F1 指名 owner = 本 feature；
   纳入本增量 or 登记余量 + 生效条件（Q1 · **不留死账**）；
4. **与 B8F3 的边界**——`context_schema` 校验 / coerce **不属本增量**
   （owner = B8F3 · 步 12 · COMPAT :41/:97）；`Runtime.context` 字段**先交付
   透传**（值从哪来 = `invoke(..., context=?)` 的入参形态是 Q1/Q4 的子决策）；
5. **v1.0 完整性审计**——按 §2 定义审计 B7F3 的 runtime 缺口；**不允许**把任何
   runtime 项写成「留给 v2」；每条缺口给 **v1 owner**。

本次**只在 spec 层面工作**：

- 修改 `specs/b7f3-invoke-full-state/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B7F3 行 :38 状态 · 串行步 11 :96 · `CompiledGraph`
  机读行 :178 的 `invoke` 口径注记）/ 上游与下游 feature spec
  （**B8F3**（`context_schema` 校验 · 步 12 · 边界注记）/ **B28F1**（`finished`
  语义消费 · 与 `consume()` 的关系核对）/ **B16F1**（`run_id` 运行期填充 ⇒
  `execution_info.run_id` 的数据源）/ **B14F1**（I-9 承接注记回填））/
  `harness/verification/B7F3/acceptance.py`（**同批同步 —— 承接义务 ②**）/
  `plan.md` / `tasks.md` 的后续回溯修订义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；项目完结后若发现更优秀
   的 runtime 设计，应积极更新本项目（治理机制 = 宪法原则 XI「上游版本变化重新
   核实」+ 原则 XII「最优设计优先 · 破冻结面三条」+ COMPAT 维护规则——**机制已在，
   照章执行**）。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**（B22F1 已交付）；
   ② **运行时事件流数据可导出**，能加载到第三方平台（如 **LangFuse**）；③ 图框架
   **不亲自实现交互式调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，让后续
   开发者基于图框架开发出自己的 IDE / RPA 工具。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B7F3 在其中的位置**：`Runtime` 注入是「**可被调用**」的**SDK 钩子层**核心件——
> ① 节点签名获得 `runtime` 参数（`stream_writer` / `execution_info` / `context`）
> = 可视化三点中 **②事件流导出** 与 **③IDE/RPA 钩子** 的运行期接口（上游同款：
> 第三方平台经 `stream_writer` 消费事件流、经 `execution_info` 关联 run / task）；
> ② `invoke` 键集口径（X-1）决定「**数据可导出**」的门面返回形态（导出到第三方
> 的状态字典键集必须确定）；③ runtime 能力跟踪（定义 1）⇒ 本增量是「对齐上游
> 全部 runtime 能力」的串行一步（步 11），后续步 12 B8F3 接 `context_schema`。
> **参考** `harness/reports/图框架的行业定位.md`（§2.1 可视化三层 / §2.3 freegraph v1
> 取证 / §3 图框架提供哪一层 / §4 RPA 增益——IDE 边界与「数据面优先」的论据）。
> ⚠️ 该报告的旧定位已被 **COMPAT.md 的 v1 圆满清单**
> （2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 + 发起者本定义为准；报告仅取
> 分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B7F3 行**（:38）、**B8F3 行**（:41 · 边界参照）、§4.1
   **串行步 11**（:96 · 前置步 10 ✅）与**步 12**（:97）、**`CompiledGraph` 机读行**
   （:178 · `invoke` 返回口径 + X-1 现状 + B2F1 additive 签名冻结）、**覆盖表**
   （:142 · 「B7F3 + B8F3 → B31F1 · B34F1」）、§0 已对齐基线、
   `## v1 圆满清单` 的设计决定（v2 取消 / runtime 第一目标 / 可视化三点 /
   **缺组件不 pip** / 数据可导出可被调用 = 圆满）
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净 /
   V 人工验收 / VII 契约冻结（v1.8.0 破冻结面三条 + 跨 feature 承接接线通则）/
   VIII 证据与术语纪律 / X 兼容矩阵 + 署名头 / XI 上游优先（逐字 · 含怪癖 ·
   不抄依赖 · 版本重核实）/ XII 最优设计**；尤其 **v1.7.0 / v1.17.0**（零依赖发行
   元数据 · **缺组件不 pip**）· **v1.11.0**（判据级追溯 + 冻结断言清单实测化）·
   **v1.12.0**（三态标注一致））
3. `specs/b7f3-invoke-full-state/spec.md`（**旧基线** · 974 行 · FR-001…FR-028 ·
   SC-001…SC-020 · 承接条款 H-1…H-9 · 裁定 1…16（10 设计 + 6 承接落成）·
   **X-1**（键集 STRICTER · 裁定 3 · 「只读快照 · MUST NOT 回喂」禁令）·
   Session 2026-11-16 ×2）+ `contracts/` + `data-model.md` +
   `checklists/requirements.md`
4. **B14F1 增量节**（承接母版参照）：`specs/b14f1-checkpointer-memory-saver/spec.md`
   的 `## 2026-12-07 B14F1 十三法真实现 + finished 载荷（增量）`——**I-9**
   （`consume()` 运行期消费 → 本 feature · DR-3 余量）· 裁定 18（余量表格式 ·
   「每条都有 v1 owner · 不留 v2」）· L 表格式（「当前限制与判据生效条件」·
   本增量照此格式登记）
5. `specs/b8f3-node-alias-context/spec.md`（**边界参照**：`context_schema` 校验 /
   coerce 的基线现状 + 步 12 的增量预期）
6. 上游源码（**行号 MUST 在 clarify 轮重新核实** · 2026-12-08 已重核的初值如下）：
   - `langgraph/runtime.py`（`ExecutionInfo` `:26-52`（frozen dataclass ·
     `checkpoint_id` / `checkpoint_ns` / `task_id` / `thread_id` / `run_id` /
     `node_attempt` / `node_first_attempt_time`）· `_RuntimeOverrides` `:113` ·
     `Runtime` 类 `:125`（`Generic[ContextT]`）· 字段 `:198-219`（`context` :198 /
     `store` / `stream_writer` / `heartbeat` / `previous` / `execution_info` /
     `server_info` / `control`）· docstring 5 访问器 :127-129）
   - `langgraph/_internal/_runnable.py`（**注入机制**：`KWARGS_CONFIG_KEYS` :166
     「运行期可注入 kwarg 清单（参数名 + 类型注解检测）」· `:363`「函数接受该
     kwarg ⇒ 记录注入键（`func_accepts`）」——clarify 轮 MUST 重读注入判定全逻辑）
   - `langgraph/pregel/main.py:3783`（`invoke` 锚点 · COMPAT :38 引）
   - **上游 `Runtime` 是否进 `langgraph.__init__` / 顶层导出**（MUST 实证——
     决定 freegraph 的导出面对位）
7. `harness/proposals/立项书.md`：**§3.5 支持矩阵** · §4.6（defer / Postgres 行 ·
   与 `consume()` / `finished` 语义的关系）· §5.2 B7F3 行（M2 ·「一次调用跑完
   整张图」）
8. `harness/reports/图框架的行业定位.md`（可视化三层 / 数据面 / IDE 边界 ——
   圆满定义镜头的分析框架；**旧定位已被 COMPAT v1 清单取代**）
9. 当前代码 / 工件（只读）：`src/freegraph/runtime/_stream_context.py`
   （`get_stream_writer()` :116 · contextvar 载体）· `src/freegraph/runtime/`
   节点调用路径（superstep / `_run_graph_loop` —— 注入接线落点参照）·
   `src/freegraph/contracts/`（`RunConfig` / `StateSnapshot` / 协议面）·
   `tests/facade/test_b15f1_state_read.py` 等既有 invoke 测试 ·
   `harness/verification/B7F3/acceptance.py` + `manual-verification.md` ·
   `harness/features/B7F3_invoke返回完整状态.md`（文末 2026-12-07 承接注记 I-9）·
   `harness/features/README.md`（状态块）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 代码 / 文档现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11 / B14F1·B15F1 增量） | 处置 |
|---|---|---|
| spec Status「Draft」+ 基线只做「invoke 返回完整状态」 | COMPAT B7F3 行 :38 =「**补**」⇒ `Runtime` 注入**未做** · 串行步 11 待销账 | 本增量销账（范围按 Q1） |
| X-1「返回全 schema key 集 · STRICTER · 只读快照禁回喂」 | COMPAT 行明示**再裁定空间**：「对齐上游『省略无值 key』**或**保留更严并文档化」 | Q3 拍板写死；若保留 STRICTER ⇒ 文档化义务 + X-1 注记更新 |
| `Runtime.store` 字段（上游有） | **B17 `Store` 已砍**（2026-11-05 · C20 冻结 · `compile(store=)` 接受但背后无实现）⇒ freegraph **无 store 载体** | 字段保留恒 `None`（上游形状兼容 · 节点 `if runtime.store:` 安全）——MUST NOT 实现 store（越界 B31F1 之外 / 已砍）；MUST NOT import `BaseStore`（零依赖） |
| `execution_info` 各字段 | 载体盘点：`checkpoint_id` / `checkpoint_ns`（恒 `""`）/ `task_id` / `thread_id` **有载体**；`run_id` **运行期被忽略**（`contracts/types.py:358` · 填充归 **B16F1** · B15F1 L-2 同款）；`node_attempt` / `node_first_attempt_time` **无重试载体**（`retry_policy` 是能力缺口 · B2F1 登记） | 有载体字段真实填充；无载体字段按**常量 / `None`** + 能力边界登记（不留 v2 · 给 v1 owner 或登记「填充条件」） |
| `heartbeat` / `server_info` / `control` 字段（上游 `:117/:120/:121` 有） | **平台向字段**（LangGraph Server / 平台调度用）；freegraph v1 无平台层 | Q2 拍板：不交付（能力边界登记 · 覆盖表 :142「B7F3 + B8F3 → B31F1 / B34F1」参照）or 全形状占位 |
| 「`stream_writer` 是新概念」 | **已有载体**：`get_stream_writer()`（`_stream_context.py:116` · contextvar · 无流 no-op · B8F2 交付）· `StreamWriter` 类型已有（`contracts/types.py:56` 注记） | `Runtime.stream_writer` **复用同一载体**；MUST NOT 另立第二条流路径 |
| 「v2 再说」类措辞（若 spec 残留） | **v2 已取消**（COMPAT 设计决定 1 · 2026-11-26）⇒ 一律按 v1 圆满清单重读；平台向项给 v1 owner 或登记生效条件 | 增量节写死 |
| B14F1 I-9「`consume()` 运行期消费归 B7F3（只登记 owner）」 | 本增量是兑现窗口；但 `consume()` 语义与 **B28F1**（`finished` 语义消费 · 步 16）耦合（B5F1 DR-3 余量） | Q1 拍板：纳入 or 登记余量 + 生效条件（**不留死账**） |
| 旧版本口径计数 | **承接义务 ③ 现行口径**：门面 **10** / 契约层 **27** / runtime **32** / COMPAT 机读段 **33** 行 · L1 协议**十三法**；若 `Runtime` 进契约层 ⇒ **27 → 28** 属「只增不改」· 须登记 + COMPAT 口径回填 | 增量节按现行口径重读 |

### 5. B7F3 本次要覆盖的改动面

来自 `COMPAT.md` 的 B7F3 行（:38 · 串行步 11）与 v1.0 圆满定义：

1. **`Runtime` 对象**（落点层按 Q4）：字段集按 Q2（推荐 = COMPAT 点名的 5 个：
   `context` / `store`（恒 `None`）/ `stream_writer`（复用 `get_stream_writer()`
   载体）/ `previous` / `execution_info`）；`ExecutionInfo` 对位物（冻结数据类 ·
   字段载体盘点见 §4）；**零第三方 import**（MUST NOT import `BaseStore` 等上游
   类型 ⇒ 类型注解用 `Any` / `None` 形态 · 上游形状兼容优先）；
2. **节点签名注入**：签名检测同款上游（`_runnable.py:166/:363` 口径 · 节点声明
   `runtime` 参数才注入 · **既有节点零改动**）；注入值构造（`execution_info` 从
   运行现场取 · `stream_writer` 从 contextvar · `previous` 语义 **clarify 轮对上游
   实证**——`previous` 在上游节点侧的含义 MUST 重读源码写死 · 不得猜）；
   挂起 / 恢复轮（`Command(resume=)`）的注入行为 MUST 判定；
3. **`invoke` 键集口径收口**（Q3）：若保留 STRICTER ⇒ X-1 注记更新 + 用户文档
   禁令保留；若对齐上游 ⇒ 破 X-1 冻结判据全程序（登记 + 回溯 + 追认）；
4. **`consume()` 运行期消费处置**（Q1）：纳入 or 余量 + 生效条件；
5. **`context` 入参形态**：`Runtime.context` 的值来源——`invoke(input, config,
   context=...)`? `config.configurable`? B8F3 的 `context_schema` 未落地前
   `context` 的合法形态（Q4 子决策 · 推荐 = 最简透传形态 + B8F3 落地后接
   schema 校验的接线注记）；
6. **差分与回归**：注入行为对上游（源码参照 + 可跑则实跑 · 缺席即 skip）；
   既有 invoke / stream / acceptance 判据**逐字不变**（回归恒绿）；零依赖门禁；
7. **下游承接登记**：**B8F3**（`context_schema` 校验 · 步 12 · `Runtime.context`
   接线注记）· **B28F1**（`finished` / `consume()` 语义关系核对）· **B16F1**
   （`run_id` ⇒ `execution_info.run_id` 数据源 · 填充后自动生效）· **B14F1**
   （I-9 承接注记回填）· **B31F1 / B34F1**（覆盖表 :142 · 平台向字段 owner
   参照）⇒ 「立项 / 补做时核对承接」注记 + `harness/features/README.md` 登记 +
   对应提示词初稿承接注记。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点；只问下面这些「上游有多个可选形态 / 与现有冻结面或宪法
冲突 / v1.0 圆满定义需要拍板」的点。

#### Q1. 范围边界（B7F3 / B8F3 划线 + `consume()` 处置）

COMPAT 把「落地 `Runtime` 对象」写在 **B8F3 行**（:41）、把「节点签名注入
`Runtime`」写在 **B7F3 行**（:38），而串行步 11（B7F3）**先于**步 12（B8F3）——
若 B7F3 不交付 `Runtime` 类本体，注入无从谈起；若全交付，B8F3 行只剩
`context_schema` 校验。另：B14F1 I-9 把 `consume()` 运行期消费指名给本 feature，
但其语义与 B28F1（`finished` 消费）耦合。

- **A（推荐）**：**本增量交付「`Runtime` 类本体（L1 · 只增不改）+ 节点签名注入
  全链路 + 5 字段（含 `execution_info` 对位）+ `invoke` 键集口径收口（Q3）」**
  （可独立验收）；**B8F3 只加 `context_schema` 校验 / coerce**（步 12 · 本增量
  不销账 · 边界注记回填 B8F3 spec）；`consume()` 运行期消费（I-9）**登记余量 +
  v1 生效条件**（owner 保持 B7F3 的**后续增量**或经核对后clarify 归 B28F1 ——
  MUST 二选一写死 · **不留死账**）。理由：① 与 B14F1 / B15F1 增量的「每步独立
  可验收」同款；② `context_schema` 校验依赖 B8F3 的 context 通道基线 · 硬做越界；
  ③ `consume()` 与 `finished` 语义耦合（B28F1 步 16 在后）· 强行纳入 = 范围爆炸
  风险。
- **B**：本增量连 `consume()` 一起兑现（I-9 一次做完）——与 B28F1 的 `finished`
  消费边界纠缠 · 返工风险高。
- **C**：`Runtime` 类本体留给 B8F3 · 本增量只做注入机制的**预留**（无类可注入 =
  空转 · 不推荐）。
- **D**：自定义组合（你指定）。

#### Q2. `Runtime` 字段集（5 字段 vs 上游全形状 8 字段）

上游 `Runtime`（`runtime.py:198-219`）有 8 个字段：`context` / `store` /
`stream_writer` / `heartbeat` / `previous` / `execution_info` / `server_info` /
`control`；docstring 只承诺 5 个访问器（COMPAT :38 点名的也是这 5 个）。
`store` 在 freegraph **无载体**（B17 已砍）；`heartbeat` / `server_info` /
`control` 是**平台向**字段。

- **A（推荐）**：**交付 COMPAT 点名的 5 字段**——`context`（透传 · Q4 子决策）/
  `store`（**恒 `None`** · 上游形状兼容 · 节点 `if runtime.store:` 安全 · 零依赖
  ⇒ 类型注解不 import `BaseStore`）/ `stream_writer`（复用 `get_stream_writer()`
  载体）/ `previous`（语义 clarify 轮对上游实证后写死）/ `execution_info`
  （冻结数据类 · 有载体字段真实填充 · 无载体字段常量 / `None` + 登记）；
  `heartbeat` / `server_info` / `control` **不交付**（能力边界登记 · 参照覆盖表
  :142 → B31F1 / B34F1 · **不留 v2** 措辞）。理由：① 与 COMPAT 行逐字对齐；
  ② 不为无载体字段造假效果（B14F1/B15F1 同款纪律）；③ 上游 docstring 本就只
  承诺 5 访问器。
- **B**：全 8 字段形状同构（`heartbeat` no-op / `server_info` `None` / `control`
  `None`）——上游形状全兼容，但为 3 个无语义字段造占位（假效果风险）。
- **C**：自定义组合（你指定）。

#### Q3. `invoke` 返回键集口径（X-1 再裁定 · COMPAT 行明示的二选一）

现状 X-1 = **STRICTER**：`invoke` 返回**全 schema key 集**（未写者填 `None` ·
归约型通道保留类型空值）· 附「返回值是只读快照 · MUST NOT 原样回喂」禁令
（裁定 3 · FR / SC 已冻结）。上游 = **省略无值 key**（回喂安全）。COMPAT :38
给出两个选项：「对齐上游『省略无值 key』**或**保留更严并文档化」。

- **A（推荐）**：**保留 STRICTER + 文档化**——X-1 判据不动（FR / SC 冻结面零
  破坏）；「只读快照 · 禁回喂」禁令保留并写入用户可见文档；X-1 登记补「2026-12
  再裁定：保留更严」注记；理由 = ① 全键集对「**数据可导出**」更友好（导出到
  第三方的状态字典键集确定 · 无缺键歧义）；② 改上游省略 = 破已冻结判据（X-1 ·
  SC-001/SC-003/SC-020）+ 回喂语义连锁改动 · 影响面大收益小；③ COMPAT 行的
  第二选项本来就是合法出口。
- **B**：对齐上游（省略无值 key）——破 X-1 冻结判据全程序（登记 + 回溯 + 追认）；
  回喂禁令可解除（上游回喂安全）；既有 SC 判据重写 · 回归面大。
- **C**：自定义（如双模式关键字）——新公开参数 · 需走契约修订。

#### Q4. `Runtime` 落点层 + 注入检测口径 + `context` 入参形态

上游 `Runtime` 是**公开类型**（`langgraph.runtime.Runtime` · 节点签名
`def node(state, runtime: Runtime[Context])` 可 import）。freegraph 的落点与
导出面涉及「现行口径」（契约层 27 符号 · 门面 10 符号）与 G18（门面不转出
L4 的同款纪律是否适用 L1 公开类型）。

- **A（推荐）**：**`Runtime` / `ExecutionInfo` 住 L1 `freegraph.contracts`**
  （上游同层同位：上游住 `langgraph.runtime`（顶层公开模块）；freegraph 对位 =
  `contracts` 公开类型 · `__all__` **只增不改** 27 → 28 · 登记 + COMPAT 口径
  回填）；**门面 `freegraph.graph` 不转出**（用户 `from freegraph.contracts
  import Runtime` · 与上游「从 runtime 模块 import」的使用形态同款）；注入检测 =
  **签名检测同款上游**（`_runnable.py:166/:363` 口径：节点函数声明 `runtime`
  参数才注入 · 按参数名 + 可选类型注解匹配 · **既有节点零改动** · 不注入的节点
  路径逐字不变）；`context` 入参 = **最简透传形态**（`invoke` 的 `config`
  或显式关键字承载 `context` 值 · clarify 轮定一种写死 · B8F3 落地后接
  `context_schema` 校验的接线注记登记）。理由：① 上游同层同位 + 只增不改；
  ② 签名检测 = 上游逐字同构（含怪癖：类型注解不匹配时的行为 MUST 上游实证）；
  ③ 既有节点零改动 = 回归风险最小。
- **B**：`Runtime` 住 L2 `runtime/`（私有 · 不动契约层口径）——节点签名
  `runtime: Runtime` 的类型注解无处 import（用户侧类型不可见）· 与上游使用形态
  分叉。
- **C**：自定义组合（你指定 —— 例如门面也转出）。

#### Q5. 差分与一致性测试的深度

上游 `Runtime` 注入是**行为级**能力（节点收参）；上游本体已安装（`langgraph
1.2.11`）⇒ 可做**实跑对照**（与 B14F1/B15F1 的「源码参照」不同层）。

- **A（推荐）**：**三层**——① **注入行为实跑对照**（同一「节点声明 runtime
  参数」的图在 freegraph 与上游各跑一遍 ⇒ 注入的字段集 / 值语义逐项对照 ·
  `previous` / `execution_info` 等字段语义以**实跑 + 源码双证**写死 · 缺席即
  skip 纪律保留）；② **回归**（既有 invoke / stream / acceptance / C4 / C8 判据
  **逐字不变**恒绿 + 零依赖门禁：`Runtime` 路径零第三方 import · 不 import
  `BaseStore`）；③ **冻结面审计**（节点调用路径 C4 口径不破 · 既有节点零改动
  · 编译产物持有面「3 私有 + 8 公开」不破 · `persistence.__all__` / 门面符号面
  按 Q4 处置）。判词三态 · **假 SAME == 0**。理由：① 注入是运行期行为 · 源码
  参照不足以定值语义 · 实跑对照是本增量**独有**判据；② 上游已安装 ⇒ 无「缺
  组件」问题（与 B15F1 的 sqlite saver 情形不同）。
- **B**：只做单测（不对上游实跑）——`previous` 等字段语义失去上游锚定
  （违原则 XI 行为断言须实测）。
- **C**：自定义组合（你指定）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B7F3 节点签名注入 Runtime + 键集口径收口（增量）`；旧
   `## Clarifications`（Session 2026-11-16 ×2）/ 承接条款 H-1…H-9 / 裁定 1…16 /
   FR-001…FR-028 / SC-001…SC-020 / 用户故事 / `## Upstream Parity` / X-1 登记
   **保留**，但逐条标注哪些是历史、哪些被本增量替代或**补充注记**（尤其 X-1：
   Q3 若选 A ⇒ 只加「再裁定」注记、判据不动；若选 B ⇒ 走破冻结面全程序）；
   文末既有承接节（B13F1 / B6F1 / B7F2 / 2026-12-07 B14F1 注记）**原样保留**；
   增量 FR 编号**按 B14F1 / B15F1 增量惯例另起 FR-101 段**（FR-029…FR-100 留空
   未用 · clarify 轮写死）；裁定编号续接本 spec 裁定 16；SC 续接 SC-020；
   X 编号续接 X-1；D 编号续接既有差分场景号。
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 对跑场景），至少覆盖：
   - `Runtime` 字段集（按 Q2）与 `ExecutionInfo` 对位物（字段载体盘点逐字段
     写死：真实填充 / 常量 / `None` + 登记）；
   - 节点签名注入（声明 `runtime` 参数的节点收到实例 · 未声明的节点路径零改动 ·
     挂起 / 恢复轮行为判定 · 类型注解不匹配行为按上游实证）；
   - `stream_writer` 复用既有载体（与 `get_stream_writer()` 同一实例语义 ·
     无流 no-op 同款）· `store` 恒 `None`（上游形状兼容）；
   - `invoke` 键集口径（按 Q3 · 判据化）；
   - `consume()` 处置（按 Q1 · 纳入则判据化 / 余量则「当前限制与判据生效条件」
     表登记）；
   - **零依赖红线**（`Runtime` 路径零第三方 import · AST / `sys.modules` 门禁 ·
     `dependencies = []` 不变 · 不 import `BaseStore` / 上游任何类型）；
   - **既有冻结面**：节点调用 C4 口径零改动 · 编译产物持有面零改动 · 既有
     invoke / stream / acceptance 判据逐字不变 · 契约层 `__all__` 只增不改
     （按 Q4）· 门面符号面按 Q4。
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / 平台化再说」；
   每条缺口给 **v1 owner**（本 feature / B8F3 / B28F1 / B16F1 / B31F1 / B34F1 /
   登记生效条件的后续增量）。
4. **上游证据**：每条上游引用标注版本 + `路径:行号`（§3.6 已给 2026-12-08 重核
   初值；clarify 轮 MUST **重新核实**，不得沿用其他补丁版行号；行为断言 MUST 有
   实测支撑——原则 XI「上游锚点纪律」· 尤其 `previous` 字段的节点侧语义 /
   注入检测的类型注解匹配规则 / `Runtime` 的顶层导出形态——**只读源码支撑
   「形态」类断言，行为断言须实跑**）。
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b7f3-invoke-full-state/spec.md`（本轮落点）
   - `COMPAT.md`（B7F3 行 :38 状态 · 串行步 11 :96 · `CompiledGraph` 机读行 :178
     的 `invoke` 口径注记 · 契约层符号口径 27 → 28 若 Q4 = A）
   - `specs/b8f3-node-alias-context/spec.md`（**边界注记**：`Runtime` 本体已由
     B7F3 增量交付 · B8F3 只加 `context_schema` 校验 / coerce + `Runtime.context`
     接线 · 步 12 不重开）
   - `specs/b14f1-checkpointer-memory-saver/spec.md`（**I-9 承接注记回填** ·
     按 Q1 处置结果）
   - `harness/verification/B7F3/acceptance.py` + `manual-verification.md`
     （**同批同步 —— 承接义务 ②** · 新断言 + 覆盖率基线处置）
   - 下游：**B28F1**（`finished` / `consume()` 语义关系）/ **B16F1**（`run_id` ⇒
     `execution_info.run_id`）/ **B31F1 / B34F1**（平台向字段参照）⇒「立项 /
     补做时核对承接」注记 + `harness/features/README.md` 登记 + 对应提示词初稿
     承接注记
   - `src/freegraph/contracts/`（`Runtime` / `ExecutionInfo` 落点 · 若 Q4 = A）·
     `src/freegraph/runtime/`（注入接线落点 · 登记给 tasks · 本轮不动）
   - `tests/`（注入行为单测 + 上游实跑对照 + 零 import 门禁 + **既有冻结断言
     扫描清单** —— 承接义务 ①：既有 invoke / stream / C4 / C8 / 编译产物持有面
     断言等会变红的既有断言 MUST 在 spec 回溯义务表列全 —— 沙箱实测补全 ·
     宪法 v1.11.0 · **MUST NOT 只凭推理**）
   - `specs/b7f3-invoke-full-state/contracts/` + `data-model.md`
     （契约修订 · 实现轮同批）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
7. **澄清完成后**：写回 `specs/b7f3-invoke-full-state/spec.md`；重新校验
   `specs/b7f3-invoke-full-state/checklists/requirements.md`（若存在）；
   在完成报告中列出「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B7F3 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 冲突的「现行」MUST；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：`Runtime` 字段集逐条有上游锚点（`langgraph 1.2.11` +
  `路径:行号` · clarify 轮重核）+ 载体盘点（真实填充 / 常量 / `None` + 登记）；
  `store` / `heartbeat` / `server_info` / `control` / `run_id` / `node_attempt` /
  `context_schema` / `consume()` 的归属在本增量 spec 中写死；**没有「留给 v2」
  的 runtime 项**；
- **注入行为**有可判定判据（声明 / 未声明节点 · 挂起恢复轮 · 类型注解行为）；
  **既有节点零改动**（回归判据逐字不变）；
- **零依赖红线不破**：`Runtime` 路径零第三方 import（不 import `BaseStore`）；
- **承接义务三条已登记**：① 既有冻结断言扫描清单（沙箱实测）② acceptance.py
  同批同步 ③ 现行口径重读（门面 10 / 契约层 27（或 28 · 按 Q4）/ runtime 32 /
  COMPAT 机读段 33 行 · L1 协议十三法）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B7F3，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B7F3 是 COMPAT §4.1 的**第 11 步**（前置 = 第 10 步 **B15F1 ✅
  已交付**（2026-12-08 · 十三法真实现 + 序列化面增量）· 第 9 步 **B14F1 ✅**
  2026-12-07）；**后继**：步 12 **B8F3**（`context_schema` 校验 / coerce ·
  `Runtime` 本体边界注记）→ 步 16 **B28F1**（defer 兑现 · `finished` / `consume()`
  语义消费）。覆盖表（:142）：B7F3 + B8F3 → B31F1 / B34F1。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · 数据面 · IDE
  边界；**注意旧定位已被 COMPAT v1 清单取代**）· `harness/docs/oss/python/langgraph/`
  官方文档（checkpointers / persistence 相关散文对照）· `COMPAT.md` 的 B7F3 /
  B8F3 / B14F1 / B15F1 行 · `CompiledGraph` 机读行 · 覆盖表。
- **承接义务（现行）**：① 破冻结面的 feature MUST **同批扫描既有冻结断言**
  （B5F1 教训 15 处 / 11 文件 · B7F1 教训 acceptance 腐烂 7 类 · B14F1 教训
  RED-16 漏检五新方法 · B15F1 教训：沙箱伪影须与真实变红分离归类）；② MUST
  **同批同步对应 `harness/verification/<feature>/acceptance.py`**；③ 引用公开面时按
  **现行口径**重读 —— 门面 **10** / 契约层 **27** / runtime **32** / COMPAT
  机读段 **33** 行 · L1 协议**十三法**（返回类型已收紧）。
- **B7F3 增量的既有承接**（已落 `harness/features/B7F3_invoke返回完整状态.md`
  文末「2026-12-07 承接注记」）：**I-9**（`consume()` 运行期消费 · DR-3 余量 ·
  B14F1 只登记 owner 未实现）；核对表 = B14F1 spec 增量节「当前限制与判据生效
  条件」（L-1…L-4）。