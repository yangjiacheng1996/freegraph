# B2F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B2F1 spec 做「**v1.0 runtime/export 完整性 · 契约层补全**」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B2F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b2f1-contracts-protocols` 结尾。
> `.specify/feature.json` 已切到 B2F1；**如果仍指向 B11F1 / 其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B2F1（5 个协议 `NodeFunc` / `Checkpointer` / `TraceSink` / `Store` / `CompiledGraph`
+ 5 个纯数据类 `Graph` / `Node` / `Edge` / `Span` / `TraceQuery` · 契约层「接口契约冻结」落点）**
的现有 spec 做一次**增量修订**。B2F1 **已经交付**（协议已冻结 · L1 公开符号面 23），本次不是
重写，而是让**协议签名**对齐上游 LangGraph 的**完整 runtime 能力面**（COMPAT.md 的 B2F1 行 ·
串行第 4 步 · 前置第 2 步 B1F1），并按 **v1.0 圆满定义**审计它的契约完整性与「数据可导出 /
可被调用」的**契约支撑面**。

本次 **只在 spec 层面工作**：

- 修改 `specs/b2f1-contracts-protocols/spec.md`；
- 在 spec 中登记对 `contracts/public-api.md` / `contracts/architecture-gates.md` /
  `data-model.md` / `COMPAT.md` / 下游 spec（B8F2 / B14F1 / B15F1 / B16F1 / B27F1 / B30F1 /
  B31F1 / B35F1）的后续回溯修订义务；
- **不要**本轮直接改 `contracts/` / `data-model.md` / `src/` / `tests/` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（本次审计的镜头）

发起者的定义（逐条作为审计判据）：

1. **runtime 是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游 LangGraph 的全部
   runtime 能力**，**不允许留给后续 v2**；日后发现更优秀的 runtime 设计，应积极更新本项目。
2. **可视化必须做到三点**：
   - 图可以导出 **mermaid**；
   - **运行时事件流数据可导出**，能加载到第三方平台（如 **LangFuse**）；
   - 图框架**不亲自实现交互式调试 IDE**，但**必须留下可调用的钩子 / 接口 / SDK**，让后续
     开发者基于图框架开发自己的 IDE / RPA 工具。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B2F1 的边界（关键）**：B2F1 是**契约层**——「只有类型、没有行为」。它**不实现**任何
> runtime / 可视化行为；它的职责是**把「让 runtime 完整、让数据可导出 / 可被调用」所需的
> 协议签名冻结下来**，使后续 feature（B8F2 stream / B14F1·B15F1 Checkpointer 实现 /
> B16F1 时间旅行 / B30F1 async / B31F1 Store 实现 / B27F1 子图 / B35F1 OTLP）能**对着已冻结
> 的契约**实现。任何 runtime 缺口必须登记到 **v1 owner**，**不得写成「v2」**。
>
> **参考** `harness/reports/图框架的行业定位.md`：§2.1 可视化三层（L1 结构图 / L2 运行时
> 可视化 / L3 交互式 IDE）、§2.3 freegraph v1 做到了哪、§6 定位结论。⚠️ **注意**：该报告
> §6.3「跨会话能力（`Store`）不进 v1」「交互式 IDE 属 v2（B26）」是**旧定位**，已被
> **COMPAT.md 的 v1 圆满清单**（2026-11-26 v2 取消）取代——**`Store` 实现归 B31F1（v1）**、
> **IDE 只留 SDK 归 B34F1（v1）**。以 COMPAT v1 清单 + 发起者本定义为**准**；报告仅取
> 「可视化三层」与「数据面」的分析框架。

### 3. 先读这些文件（按顺序）

1. `harness/proposals/立项书.md`（定位 / 范围 / §5.3 契约 C1–C27 / §9 验收）
2. `.specify/memory/constitution.md`（原则 **VII 契约冻结** / **III 验收契约优先** /
   **XI 上游优先** / **VIII 证据与术语纪律** / **XII 最优设计**；尤其原则 VII「active 清单
   C1–C24 + C26–C27」与「破冻结面的三条」）
3. `COMPAT.md`：**B2F1 行**（v1 圆满清单 · 串行第 4 步）、`## 4.1 串行顺序表`、
   `## 4.3 依赖边`（`B2F1 → B8F2 / B14F1 / B15F1 / B16F1`）、API 兼容矩阵的
   **`Checkpointer` / `Store` / `CompiledGraph`** 三行、`## v1 圆满清单` 的 B14F1 / B16F1 /
   B30F1 / B31F1 / B8F2 / B27F1 / B35F1 行
4. `harness/reports/图框架的行业定位.md`（§2.1 三层 · §2.3 v1 取证 · §6 结论；**Store/IDE
   旧定位已被 COMPAT 取代**，见 §2 注记）
5. `specs/b2f1-contracts-protocols/spec.md`（**旧基线 2026-11-06**；重点 **FR-002 Checkpointer**
   / **FR-004 Store** / **FR-005 CompiledGraph** / 澄清 **Q5（Checkpointer 冻结粒度）·
   Q7（Store 寻址与 batch）· Q8（CompiledGraph 返回类别）** / Key Entities / Out of Scope）
6. `specs/b2f1-contracts-protocols/contracts/public-api.md`（**现行协议签名** + L1 **23** 符号
   + C1–C27 对照表 + G7/G12 门禁）与 `contracts/architecture-gates.md`、`data-model.md` §2.2 /
   §2.4 / §2.5
7. `specs/b1f1-contracts-core/spec.md` 的 `## 2026-12-03 B1F1 载体对齐（增量）`
   （`Send` / `Command.goto` / `RunConfig` / `Interrupt` / `PregelTask` / `TimeoutPolicy`——
   B2F1 的补充**不得与这些已对齐载体冲突**）
8. `specs/b11f1-send-fanout/spec.md`（B11F1 的 **fan-out 导出描述符 / `Send.timeout` 携带**
   契约——理解「数据可导出」在 runtime 侧已落到哪，B2F1 的 `CompiledGraph.stream` 补充如何
   与之衔接）
9. 当前代码 / 契约（只读）：
   - `src/freegraph/contracts/protocols.py`（`NodeFunc` / `Checkpointer` / `TraceSink` /
     `Store` / `CompiledGraph` 的**现行签名**）
   - `src/freegraph/contracts/types.py` / `trace.py`（`PregelTask` / `Span` / `TraceQuery` 等）
   - `tests/contracts/test_architecture.py`（**G7 · L1 = 23 符号**的清单驱动断言）
10. 下游 / 相邻 spec（只读其承接条款与实现归属）：
    - **B8F2**（`stream(version=)` / `stream(subgraphs=)` / `stream_events` · v2 信封）
    - **B14F1 / B15F1**（`Checkpointer` 的 `delete_for_runs` / `copy_thread` / `prune` /
      `config_specs` / `with_allowlist` / `get_delta_channel_history` **实现**）
    - **B16F1**（`update_state(task_id=)` / `bulk_update_state` / `StateUpdate`）
    - **B30F1**（async 全套 · `ainvoke` / `astream` / `aput` / … · v1 第 29 步 · 同步 API 冻结后）
    - **B31F1**（`Store` 实现 `MemoryStore` / `Runtime.store` / `compile(store=)` 生效 · `batch`）
    - **B27F1**（子图 · `checkpoint_ns` · `get_state(subgraphs=)` 的运行期）
    - **B35F1 / B21F1**（OTLP / LangFuse · 事件流导出的第三方对接）
11. 上游源码：`langgraph 1.2.11`（核实环境同 `research.md` 头部）
    - `langgraph/checkpoint/base/__init__.py`（`BaseCheckpointSaver` 全方法：
      `config_specs` / `get` / `prune` / `get_delta_channel_history` / `with_allowlist` +
      **async 变体**；COMPAT 引 `:242,250,398,607,742`）
    - `langgraph/store/base/__init__.py`（`BaseStore` 的 `batch` `:733` + async 变体）
    - `langgraph/pregel/main.py`（`Pregel` 的 `stream(version=, subgraphs=)` `:2655` /
      `get_state(subgraphs=)` `:1392` / `get_state_history` `:1480` / `update_state(task_id=)`
      `:2515`）
    - 行号必须标注版本；**不得用其他补丁版的行号冒充 1.2.11**。

### 4. 必须知道的现状冲突（不要沿用旧 spec）

旧 B2F1 spec 是 **2026-11-06** 的冻结记录；v1.0 圆满 pass（COMPAT v1 清单 · 2026-11-26 v2
取消）要求契约层补全。至少有以下冲突 / 漂移：

| 旧 B2F1 spec / 契约的口径 | 当前权威（COMPAT v1 清单 / 上游 1.2.11） |
|---|---|
| **spec FR-002 写「Checkpointer 方法集合恰为六方法」**（`get_tuple`/`list`/`put`/`put_writes`/`delete_thread`/`get_next_version`） | **契约 `public-api.md` 与 COMPAT 均为八方法**（P3 2026-11-12 增 `delete_for_runs`/`copy_thread`）⇒ **spec FR-002 已落后于契约**，本次必须对齐（并补 v1 新增方法） |
| Checkpointer **无 async** · 「纯抽象、无默认实现」 | COMPAT：Checkpointer **全方法 + 全部 async**；上游 `BaseCheckpointSaver` 有 async 变体 |
| Store `batch` **「操作表示挂起 v2 细化」** | **v2 已取消**；`batch` 实现归 **B31F1（v1）**；B2F1 应冻结 `batch` **签名**（操作表示类型按 Q3 决定） |
| CompiledGraph **无 `version` / `subgraphs` / `task_id` 参数** | COMPAT：`stream(version=, subgraphs=)` / `get_state(subgraphs=)` / `update_state(task_id=)`；上游 `Pregel` 有这些参数 |
| 任何「async 属 v2」/「Store 不进 v1」/「IDE 属 v2」措辞 | async 属 **B30F1（v1）** · Store 实现属 **B31F1（v1）** · IDE SDK 属 **B34F1（v1）**；**不得写 v2** |
| L1 公开符号面（若新增数据类会动 **23**） | **G7 断言 L1 = 23 符号**（清单驱动）；补协议方法**不增符号**，但**新增数据类会破 23 冻结面**（按 Q5 决定） |

**因此本次不是重写历史，而是「增量修订」**：

- 保留旧内容并标注「历史基线（2026-11-06）」；
- 新增「2026-12-04 B2F1 v1.0 契约完整性（增量）」章节；
- 任何旧断言与新结论冲突时，**替换该条为历史注记 + 新口径**，不要留下两套互相矛盾的 MUST；
- **特别地**：FR-002 的「六方法」必须更正为与契约一致的「八方法 + v1 新增」，不要留矛盾的
  方法集。

### 5. B2F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B2F1 行（串行第 4 步）与 v1.0 圆满定义：

1. **Checkpointer 协议补全**：冻结上游全方法签名——在现有八方法之外，补
   `config_specs` / `get` / `prune` / `get_delta_channel_history` / `with_allowlist`；
   决定**签名粒度**（严格 vs `*args, **kwargs` 占位 · 同现有 4 个非逐字方法）与**是否本轮冻结
   async 变体**（实现归 B14F1 / B15F1 / B30F1）。**先对齐 FR-002 与契约的「六 vs 八」漂移。**
2. **Store 协议补全**：冻结 `batch` 的**方法签名 + 操作表示类型**（现 `Any` 占位 · 按 Q3
   决定是否细化）+ **async 变体**（实现归 B31F1 / B30F1）。
3. **CompiledGraph 协议补全**：冻结 `stream(version=, subgraphs=)` / `get_state(subgraphs=)` /
   `update_state(task_id=)` 的**参数签名**（**additive 关键字参数 · 带缺省 · 不破既有调用方**；
   实现归 B8F2 / B15F1 / B16F1；`subgraphs=` 关联 B27F1）。
4. **async 契约决策**：本轮是否冻结 async 协议签名（`aput` / `aget` / `alist` / `astream` /
   `ainvoke` / …），还是整体留 B30F1（见 Q1）。
5. **L1 符号冻结面（G7 / 23）**：决定补充是否**需要新增公开符号**（新数据类，如 `StateUpdate`
   / `ChannelHistory` / batch ops 类型）；若新增 ⇒ 「破 23 符号冻结面 + 发起者追认」；若复用
   `Any` 占位 / 既有类型 ⇒ 不破 G7（见 Q5）。
6. **下游回溯登记**：B8F2 / B14F1 / B15F1 / B16F1 / B27F1 / B30F1 / B31F1 / B35F1 的承接条款
   （本轮冻结的签名 → 各实现 owner + 验收）。
7. **与 B1F1 / B11F1 的兼容**：B1F1 已对齐载体（`Send` / `Command.goto` / `RunConfig` /
   `Interrupt` / `PregelTask` / `TimeoutPolicy`）；B11F1 已登记 fan-out 导出描述符。B2F1 的
   补充**不得与这些冲突**（`PregelTask` 已是 B1F1 载体；`CompiledGraph` 的注解放宽先例见
   `public-api.md`）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点；只问下面这些「上游有多个可选形态 / 与现有冻结面冲突 /
v1.0 圆满定义需要拍板」的点。

#### Q1. async 契约签名的冻结范围

上游 `Checkpointer` / `Store` / `CompiledGraph` 都有 async 变体（`aput` / `aget` / `astream` /
`ainvoke` / …）；COMPAT 把 async **实现**放在 **B30F1（v1 第 29 步 · 「同步 API 冻结后」）**。
B2F1（契约层 · 第 4 步）本轮是否冻结 async **协议签名**？

- **A（推荐）**：B2F1 本轮只冻结 **sync** 协议签名（Checkpointer 全方法 / Store batch /
  CompiledGraph 新参数）；**async 签名留 B30F1**（同步 API 定稿后随实现一起冻结，避免「现在
  冻结、25 步后大改」）；B2F1 在 spec 中**登记 B30F1 为 async 契约 owner** 并写明验收。
- B：B2F1 本轮把 sync + async 签名**一起**冻结（彻底契约先行；但 async 面大、B30F1 在很后面，
  「先冻后改」风险高，且 async 形态依赖同步 API 的最终定稿）。
- C：B2F1 完全不碰 async、也不登记 owner（不推荐——留缺口，违反「v1 对齐全部 runtime」）。

#### Q2. Checkpointer 新增方法的签名粒度

上游 `BaseCheckpointSaver` 的 `config_specs` / `get` / `prune` / `get_delta_channel_history` /
`with_allowlist` 有具体签名 + 实现；freegraph 现有八方法里 **4 个逐字 + 4 个 `*args, **kwargs`
占位**（`list`/`put`/`put_writes`/`get_next_version`）。新增 5 方法用什么粒度？

- **A（推荐）**：5 个都纳入协议；**方法名 + 关键参数名逐字对齐上游**，载荷 / 返回类型用
  `Any` 占位（**同现有 4 个非逐字方法的做法**）；**纯抽象、无默认实现**（freegraph 既有取舍）；
  实现归 B14F1 / B15F1。⇒ 不破 23 符号面（`Checkpointer` 已是符号，只增方法）。
- B：严格签名（本轮就冻结载荷类型）⇒ 需要**新数据类** ⇒ 破 23 符号冻结面 + 追认（扩大范围，
  不推荐）。
- C：全留 B14F1、B2F1 本轮不冻结（不推荐——违反契约先行，下游无法对着稳定契约实现）。

#### Q3. Store `batch` 的操作表示

现 Store spec 把 `batch` 列为六方法之一，但「操作表示（ops）**挂起 v2**」；v2 已取消，
`batch` 实现归 **B31F1（v1）**。B2F1 本轮如何处理 `batch` 契约？

- **A（推荐）**：B2F1 冻结 `batch` 的**方法签名**（方法名 + `ops` 参数名逐字对齐上游）；
  **操作表示继续用 `Any` 占位**（细化归 B31F1）；登记 B31F1 为 owner。⇒ 不破符号面。
- B：B2F1 本轮就细化 `batch` 的 ops 类型（需要新数据类 ⇒ 破 23 符号面 + 追认，不推荐）。
- C：把 `batch` 从 Store 协议移除（与上游六方法冲突，不推荐）。

#### Q4. CompiledGraph 的新参数

上游 `Pregel` 有 `stream(version=, subgraphs=)` / `get_state(subgraphs=)` /
`update_state(task_id=)`；freegraph `CompiledGraph` 现无这些参数。B2F1 如何冻结？

- **A（推荐）**：冻结为 **additive 关键字参数**（带缺省 · **不破既有调用方**）；实现归
  **B8F2**（`version` / `subgraphs` / `stream_events`）/ **B15F1**（`get_state(subgraphs=)`）/
  **B16F1**（`update_state(task_id=)`）；`subgraphs=` 的运行期关联 **B27F1**；逐条登记 owner。
- B：参数冻结推迟到各实现 feature（违反契约先行；下游 B8F2/B16F1 无法依赖稳定契约）。
- C：本轮冻结并**同时实现**行为（范围失控，不推荐——B2F1 是契约层「只有类型没有行为」）。

#### Q5. L1 符号冻结面（G7 / 23 符号）

本轮契约补全**是否需要新增公开符号**（新数据类）？

- **A（推荐）**：**零新增公开符号**——全部补充是「既有协议（`Checkpointer` / `Store` /
  `CompiledGraph` 都已在 23 符号内）**增方法 / 增参数**」，载荷类型用 `Any` 占位；若实现
  feature（B14F1 / B16F1 / B31F1）届时确需新数据类，由**那个 feature** 自行「破 23 符号冻结面
  + 发起者追认」。⇒ B2F1 本轮 **G7 = 23 不变**，`test_architecture.py` 零改动。
- B：B2F1 本轮就新增数据类（如 `StateUpdate` / `ChannelHistory` / batch ops 类型）⇒ 破 23
  符号冻结面 + 发起者追认（扩大范围；且这些类型本属实现 feature 的载荷，不推荐）。
- C：不决策、留 plan 阶段（不推荐——冻结面是硬约束，必须在 spec 定清）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-04 B2F1 v1.0 契约完整性（增量）`；旧 `## Requirements`（FR-001…）/
   `Key Entities` / `Out of Scope` / 澄清 Q1–Q8 保留，但逐条标注哪些是历史、哪些被本增量
   替代（**尤其 FR-002 的「六方法」要更正为与契约一致**）。
2. **新增 / 修订的 FR 必须可测试**（契约级断言），至少覆盖：
   - `Checkpointer` 方法集**恰为**「现有八 + `config_specs` / `get` / `prune` /
     `get_delta_channel_history` / `with_allowlist`」（或按 Q2 的最终粒度），方法名 + 关键
     参数名逐字对齐上游 1.2.11；
   - `Store` 六方法含 `batch`（签名按 Q3）；
   - `CompiledGraph` 的 `stream(version=, subgraphs=)` / `get_state(subgraphs=)` /
     `update_state(task_id=)` 为 **additive 关键字参数**（按 Q4）；
   - （按 Q1）sync 签名本轮冻结、async 登记 B30F1；
   - （按 Q5）L1 符号面 **G7 = 23 不变**（或明确「破面 + 追认」）。
3. **不得新增未批准公开符号**（G7 = 23 不变）；若确需新增 ⇒ 在 spec 中明确
   「**破 23 符号冻结面 + 发起者追认**」（按 Q5 决定）。
4. **不得改已冻结的载体语义**：B1F1 2026-12-03 已对齐的 `Send` / `Command.goto` / `RunConfig` /
   `Interrupt` / `PregelTask` / `TimeoutPolicy` **保持现状**；B2F1 的补充是协议**只增**，
   **不得与 B1F1 / B11F1 的契约冲突**。
5. **v1.0 完整性**：spec 中不得再把 runtime 能力写成「v2」；Checkpointer 实现（B14F1 /
   B15F1）、Store 实现（B31F1）、async（B30F1）、子图（B27F1）、stream v2 信封（B8F2）、
   `update_state(task_id=)`（B16F1）、OTLP / LangFuse（B35F1 / B21F1）必须分别落到
   **v1 owner** 并写明验收判据。
6. **数据可导出 / 可被调用（契约支撑）**：`CompiledGraph.stream` 的 `version=` /
   `subgraphs=` 与 `stream_events` 是「运行时事件流可导出到 LangFuse」的**契约入口**——spec
   必须写清这些参数如何支撑 B8F2 → B19F1/B20F1/B20F2/B35F1 的导出链（不得只写「归 B8F2」
   而不给契约字段）。
7. **上游证据**：每条上游引用标注 `langgraph 1.2.11` + `路径:行号`
   （`checkpoint/base/__init__.py` · `store/base/__init__.py` · `pregel/main.py`）；更新
   C1–C27 对照表时给出对应契约条目。
8. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b2f1-contracts-protocols/spec.md`（本轮落点）
   - `specs/b2f1-contracts-protocols/contracts/public-api.md`（协议签名 + C1–C27 对照 + 23 符号）
   - `specs/b2f1-contracts-protocols/contracts/architecture-gates.md`（G7 / G12 断言，若受影响）
   - `specs/b2f1-contracts-protocols/data-model.md`（§2.2 / §2.4 / §2.5 协议形状）
   - `COMPAT.md`（`Checkpointer` / `Store` / `CompiledGraph` 行 · B2F1 行状态）
   - 下游 spec 承接条款：B8F2 / B14F1 / B15F1 / B16F1 / B27F1 / B30F1 / B31F1 / B35F1
   - `specs/b2f2-public-api-facade/contracts/facade-api.md`（若门面导出面受影响）
   - `tests/contracts/test_architecture.py`（L1 = 23 · 若符号不变则零改动）
   - `plan.md` / `tasks.md`
9. **不要**修改 `src/`、`tests/`、`contracts/`、`data-model.md` 或 `plan.md` / `tasks.md`；
   本轮只产出 **spec 修订**（其余在 spec 中登记为后续义务）。
10. **澄清完成后**：
    - 写回 `specs/b2f1-contracts-protocols/spec.md`；
    - 重新校验 `specs/b2f1-contracts-protocols/checklists/requirements.md`；
    - 在完成报告中列出「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B2F1 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 冲突的「现行」MUST；
- **FR-002 的「六方法」漂移已更正**（与契约八方法 + v1 新增一致）；
- 旧口径以历史注记保留，新口径有明确来源（COMPAT / 上游行号 / 当前契约）；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：Checkpointer / Store / CompiledGraph 的契约补全逐条有 **v1 owner**
  （B14F1 / B15F1 / B31F1 / B30F1 / B27F1 / B8F2 / B16F1 / B35F1 或本 feature），
  **没有「留给 v2」的 runtime 项**；
- **契约先行**：本轮只冻结签名；实现 owner 与验收判据写清；
- **G7 = 23 不变**（或按 Q5 明确「破面 + 追认」）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/contracts，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/contracts 的同步放到下一步**。
- 如果当前 active feature 不是 B2F1，先停止并告知我，不要动其他 feature 的 spec。
- 本提示词只用于 B2F1；不要把它当 B1F1 / B11F1 或后续 feature 的通用提示词。
- **串行位置**：B2F1 是 COMPAT §4.1 的**第 4 步**（前置 = 第 2 步 B1F1，已交付）；其关键路径
  地位见 COMPAT「`2 B1F1 → 4 B2F1 → 7 B5F1 → 8 B7F1 → 9 B14F1 → 10 B15F1 → 22 B27F1`」。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · 数据面 · IDE 边界；**注意
  Store/IDE 旧定位已被 COMPAT v1 清单取代**）· `COMPAT.md` 的 B2F1 行 / 串行第 4 步 /
  v1 圆满清单 / `Checkpointer`·`Store`·`CompiledGraph` 三行。
