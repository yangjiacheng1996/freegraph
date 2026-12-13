# B14F1 · Checkpointer 协议 + `MemorySaver`（快照 + pending writes 双层持久化）

> **本文件是 `/speckit.specify` 的提示词初稿。** 执行 `/speckit.specify` 时，
> 把下方「提示词正文」整段作为特性描述传入。
>
> | 项 | 值 |
> |---|---|
> | feature ID | `B14F1` |
> | 所属 功能块 | B14（Checkpointer 协议 + MemorySaver） |
> | 架构层 | L4 持久化层 |
> | 里程碑 | M3 可诊断（第 26 个） |
> | 前置依赖 | **B7F3** |
> | 规模 | 1,200 行（实现 560 / 测试 640）· 3 人日 |
> | 建议 short-name | `b14f1-checkpointer-memory-saver` |
> | MVP 必需（★） | 否（**位于关键路径上**） |

---

## 提示词正文

### 1. 目标

交付**检查点（checkpoint）能力的第一段**：把 C19 协议落成第一个可用实现
`MemorySaver`——在每个 super-step 结束时把**状态快照**与**待写入（pending writes）**
分别持久化，并提供按 `thread_id` 取回的能力。本 feature 的判定是：
**快照 + pending writes 双层持久化**。

### 2. 背景与上下文

- **C19（检查点接口）**：`checkpointer` 提供 `get_tuple` / `list` / `put` /
  `put_writes` / `delete_thread` / `get_next_version` 等方法（快照 + 历史）。
  协议已在 B2F1 冻结；本 feature 交付**实现**。
- **为什么是「双层」**：快照（state snapshot）与 pending writes（单个任务的写入）
  是**两种不同的数据**——快照用于「回到某一步看状态」，pending writes 用于
  「崩溃后重放未落地的写入」。LangGraph 同样区分这两层
  （`langgraph/checkpoint/base` + `memory` 1558 行）。
- **版本号语义**：`get_next_version` 递增 checkpoint 版本——版本号是「谁更新了哪个
  channel」的依据（触发判定依赖它，见 B7F1）。
- **形态待锁定**：`harness/demo/README.md` 列出「`MemorySaver` 的**模块路径**」是
  **未锁定的形态**，随 M3 各 feature 一同锁定。本 feature 正是锁定它的时点。
- ✅ **「interrupt 恢复必须依赖 checkpointer」已由发起者拍板（2026-11-05）**——不再是待锁定
  形态。**理由**（发起者原话要点）：① **内存态恢复不可靠**——LangGraph 的 MemorySaver
  仅限**开发 / 调试**，不可用于生产；而 `interrupt` 的主场景是 **time travel**（可能隔了
  很长时间、甚至**电脑重启之后**，图状态仍须可恢复）；② **SQLite 是智能体开发的事实标准**
  ——智能体是低并发应用，用户需要**开箱即用**（不配置额外中间件 / 数据库），故各大智能体
  都采用 SQLite；面对 SQLite 就**必须**像 LangGraph 那样采用 checkpointer；
  ③ 「用户第一次用 HITL 就得先建 saver」**不是负担，而是选择持久化中间件的过程，不能省略**
  ——LangGraph 有多种 Saver，若开发者连 Saver 都不愿创建，那这套图运行时也就无从谈起。
  → **对本 feature 的直接影响**：`MemorySaver` 从「可选项」变为**恢复路径的必需品**，
  定位明确为**开发 / 调试**（生产 / 长期场景由 B15F1 的 `SqliteSaver` 承担）。

- **承接条款（B12F1 → B14F1 · M2 / M3 · 跨进程 / 跨重启的多会话隔离）**：B12F1 已交付**并发执行
  内核**并**冻结**了跨 feature 的接口口径 ⇒ **本 feature MUST** 照它写：
  - **⚠️ 2026-11-12 修订（承 B12F1 · D-5 / V-7）**：**进程内**的隔离**已由 2026-11-12 P2-b
    在 L2 落地**（**每次运行从规格新建通道实例**）⇒ **实测**：同一份规格**连续两次** ⇒
    **不累积**；**并发两次** ⇒ **不串扰** ⇒ ⇒ **B12F1 已 NOT 把这条列为限制**（初版的
    「X-6 已知限制」**作废**）⇒ ⇒ 下面这条**跨进程 / 跨重启**的隔离**仍然归本 feature**
    （进程内的**门面级**验收归 **B7F2 / B7F3** · 下游承接 **D-4**）；
  - **进程内**的隔离由 **B7F2 / B7F3** 承担（编译产物持**规格**、每次 `invoke` **新建实例** ·
    下游承接 **D-4**）⇒ **跨进程 / 跨重启**的隔离 MUST 由**本 feature** 承担；
  - **本 feature 的义务**：MUST 保证「**同一 `thread_id`** 的连续调用」与「**不同 `thread_id`** 的
    并行调用」**状态互不干扰** ⇒ 会话状态按 `thread_id` 落在 checkpointer 上 ⇒ 与 **D-4** **互补**
    （一个管进程内、一个管跨进程）；
  - **B12F1 MUST NOT** 越界实现本条。
  该口径由 B12F1 的 `specs/b12f1-concurrency-errors/spec.md`（**FR-024** · **裁定 23（已作废）** ·
  下游承接 **D-5** · 回溯修订 **T-7**）落成。

- **承接条款（B12F1 → B14F1 · M3 · 「真异常 + 中断同现」时的中断留痕 · 2026-11-12 澄清轮 Q17）**：
  B12F1 已交付「同一 super-step 内**多个节点同时中断** ⇒ **完整收集** ⇒ **合并抛出**一个
  `GraphInterrupt`（载荷 = **元组**）」的**运行期语义**，并**冻结**了跨 feature 的接口口径 ⇒
  **本 feature MUST** 照它写：
  - **上游同款**：上游把中断元组写进 checkpoint 的 **pending writes**
    （`langgraph/pregel/_runner.py:588-591`）⇒ 即便**真异常**优先抛出（`_runner.py:687`），
    那批**待审批项也留了痕**（用户 `get_state()` 看得到）；
  - **freegraph v1 的现状**：**B12F1 在 M1**、checkpoint 的**实现**（`Checkpointer` 协议 +
    `MemorySaver`）在 **B14F1 / M3** ⇒ ⇒ B12F1 交付时内核**无处写 checkpoint** ⇒ 那批元组
    **丢弃** ⇒ ⇒ 这是**阶段性**差异（**不是**取舍），B12F1 已**如实登记**为 **DIFF**；
  - **本 feature 的义务**：**让中断元组随 pending writes 留痕** ⇒ ⇒ **该差异自动消解 ·
    回归上游同款** ⇒ ⇒ 本条**不是**「新增功能」，只是**上游本来就这样**；
  - **本 feature MUST NOT** 把这件事当成「新能力」来宣传；
  - **B12F1 MUST NOT** 为此**自创**留痕形态（在真异常上加**附注** / 落**调度状态字段**）⇒
    原则 XI ③「自研必须论证」⇒ 而此处**无理由**自创。
  该口径由 B12F1 的 `specs/b12f1-concurrency-errors/spec.md`（**FR-014** · **裁定 10** ·
  **SC-013** · 偏离登记 **X-4** 的**消解条件** · 下游承接 **D-6**）落成。

- **承接条款（B10F1 → B14F1 · M3 · 检查点读侧 / 写侧的最小契约 + V-1 的承接）**：
  B10F1（M1）已交付**中断 / 恢复**闭环并**冻结**了「**本 feature 与 saver 的接缝**」⇒
  **本 feature MUST** 照它写：
  - **① 读侧最小契约**（`get_tuple(config)` 的返回值 MUST 暴露**三个**具名属性）：
    `.snapshot`（**L1 的 `StateSnapshot`** · 8 字段）· `.pending_writes`
    （`(task_id, channel, value)` **三元组**序列）· `.scheduler`（**调度账本** ·
    **纯数据** · 可 JSON 序列化）；
  - **② 写侧最小契约**：`put(config, values=..., metadata=...)` 写**快照** ·
    `put_writes(config, writes=..., task_id=..., task_path=...)` 写**待写入**
    ⇒ ⇒ **关键字名逐字**：`values` / `metadata` / `writes` / `task_id` / `task_path`；
  - **③ 保留通道名**：**`__interrupt__`**（中断留痕）· **`__resume__`**（恢复值）
    ⇒ ⇒ **与上游逐字同款**（`langgraph/_internal/_constants.py:9` / `:11`）；
  - **④ `task_id` = 节点名**（**仅标准任务**；fan-out 任务 = `f"{节点名}:{TaskId}"` · B11F1 **F-13**）⇒ 一轮内同一节点**可有多个任务**；
  - **⑤ 挂起时 `put` 的 `metadata` 载荷**（B10F1 **写侧**给出 ⇒ 本 feature
    **原样存取** ⇒ **零**耦合）：`next`（下一步要执行的节点名）· `interrupts`
    （本步的中断）· `tasks`（本步任务列表 · v1 **恒空**）· `scheduler`（调度账本）
    ⇒ ⇒ **本 feature MUST NOT** 让 `MemorySaver` 写出「freegraph 读不回来」的私有形状；
  - **⑥ 人工验证的承接**（**偏离登记 V-1**）：B10F1 在 **M1** **物理不可达成**
    「恢复侧真跑一轮」（**真实** saver ⇒ 中断 → `Command(resume=…)` → 跑完）
    ⇒ ⇒ **本 feature 的 `manual-verification.md` MUST** 补上那一轮的**实测输出**；
  - **⑦ 「X-5 的消解条件」**（**B10F1 的 X-5** · **B12F1 记作 X-4** ⇒ ⇒ **引用时
    MUST 写明是哪一个 feature 的哪一个编号**）：B10F1 交付时内核**无处**写 checkpoint
    ⇒ 「**真异常 + 中断同现**」时那批中断元组**丢弃** ⇒ ⇒ **本 feature 落地后**
    中断元组 MUST **随 pending writes 留痕** ⇒ ⇒ **X-5 自动消解 · 回归上游同款**
    ⇒ ⇒ 本条**不是**「新功能」，只是**上游本来就这样**（**MUST NOT** 当成新能力宣传）；
  - **B10F1 MUST NOT** 越界实现 saver（**FR-019**）。
  该口径由 B10F1 的 `specs/b10f1-interrupt-resume/spec.md`（**FR-018** · **FR-019** ·
  **裁定 9** · **SC-005 / SC-020** · 偏离登记 **X-5** · 下游承接 **D-1 / D-2**）与
  `specs/b10f1-interrupt-resume/contracts/checkpoint-contract.md` §2…§6 落成。

### 3. 用户场景

**P1 — 每一步的状态都被记下来了**
作为用户，我跑完一张图后，希望能看到它在**每一步**的状态快照，从而复盘状态如何演进。

- **独立验收**：运行结束后，历史快照数量 == 执行的 super-step 轮数 + 1（含初始）。

**P2 — 未落地的写入也被记下来了**
作为实现者，我需要 pending writes 被单独保存，以便崩溃后能重放。

- **独立验收**：`put_writes` 写入的内容可被取回。

**P3 — 按 thread 隔离不同会话**
作为用户，我同时跑两个会话，希望它们的 checkpoint **互不干扰**。

- **独立验收**：`thread-1` 与 `thread-2` 的快照互不可见。

### 4. 功能需求

- **FR-001**：系统 MUST 实现 `MemorySaver`，满足 B2F1 冻结的 `Checkpointer` 协议
  （方法集：`get_tuple` / `list` / `put` / `put_writes` / `delete_thread` /
  `get_next_version`）。
- **FR-002**：系统 MUST 在每个 super-step 结束时写入**状态快照**（含 `values` /
  `next` / `config` / `metadata` / `created_at` / `tasks` / `interrupts` —
  `StateSnapshot` 字段，B1F1 冻结）。
- **FR-003**：系统 MUST 支持把**单个任务的写入**（pending writes）单独持久化，
  与快照分层存储。
- **FR-004**：系统 MUST 按 `thread_id` 隔离快照与写入。
- **FR-005**：系统 MUST 维护 checkpoint **版本号**（`get_next_version` 单调递增），
  且版本号语义 MUST 与触发判定所用的版本语义一致。
- **FR-006**：系统 MUST 支持 `delete_thread`（删除某会话的全部快照与写入）。
- **FR-007**：checkpointer MUST 可通过 `compile(checkpointer=...)` 注入
  （B7F2 已支持该关键字）；未注入时行为 MUST 与注入时**语义一致**（不落盘）。
- **FR-008**：系统 MUST NOT import `langchain` / `langchain-core`；MUST NOT 读环境变量；
  MUST NOT 有任何出站。

### 5. 成功标准

- **SC-001**：快照数量 == super-step 轮数 + 1（可判定）。
- **SC-002**：pending writes 写入后可取回（内容一致）。
- **SC-003**：`thread-1` / `thread-2` 的数据完全隔离。
- **SC-004**：版本号单调递增，且与触发判定使用的版本一致（跨 feature 一致性断言）。
- **SC-005**：注入 checkpointer 前后，图的**执行结果**一致（只影响持久化，不影响语义）。

### 6. 验收判据（= 立项书 §5.2 B14F1 小目标，逐条可判定）

> 小目标原文：快照 + pending writes 双层持久化

| # | 判据 | 判定方式 |
|---|---|---|
| A1 | 快照持久化 | 快照数量 == 轮数 + 1；`values` 内容可校验 |
| A2 | pending writes 持久化 | 写入后可取回（内容一致） |
| A3 | 按 thread 隔离 | 两 thread 互不可见 |
| A4 | `MemorySaver` 满足 `Checkpointer` 协议 | 结构化子类型检查 |

### 7. 关键实体与契约

| 实体 | 语义 | 对应契约 |
|---|---|---|
| `Checkpointer`（协议） | 快照 + 历史持久化接口 | **C19** |
| `MemorySaver` | 内存实现（本 feature） | C19 |
| `StateSnapshot` | 快照载体（B1F1 冻结） | C19 / DF3 |
| `RunConfig.thread_id` | 会话标识 | C22 |

> **口径提醒**：`StateSnapshot` 的字段（`values` / `next` / `config` / `metadata` /
> `created_at` / `tasks` / `interrupts`）在 B1F1 冻结；`get_state` / `get_state_history`
> 的**对外方法**属 B15F1。

### 8. 边界（本 feature 明确不做）

- 不实现 `SqliteSaver`（属 B15F1）——本 feature 只做内存实现。
- 不实现 `get_state` / `get_state_history` 的对外方法（属 B15F1）。
- 不实现 `update_state` 与时间旅行回放（属 B16F1）。
- 不实现 `Store` / `MemoryStore`（**B17 已砍，2026-11-05**——`Store` 是**跨会话 / 跨图**
  能力，而 freegraph 的定位是**通用图框架**（智能体 / RPA 自动化 / 脚本编排 / 在一定程度
  上替代 `main` 函数 / 可视化工作流编排），共同前提是「**图 = 一个进程**」→ 复杂且违背
  初衷。契约 **C20 仍冻结**（freechain 的设计输入不受影响），实现后补（v2））。
- 不实现 Postgres 后端（v2 范围，未排 feature）。
- 不实现跨进程 / 跨机共享 thread（v2 范围——这是 Postgres 的存在理由）。

### 9. 红线与质量门禁

- **依赖门禁（阻断，红线）**：无 `langsmith` / `langchain*` / `langgraph*`；零第三方依赖。
- **零出站 / 零环境变量**。
- **ARCH-1 / ARCH-3**：L4 只依赖 L1（**不得** import L5 可观测层——L2–L5 之间不横向依赖）。
- **契约门禁**：MUST NOT 改变图执行的语义（注入 checkpointer 只影响持久化）。
- **人工门禁**：`harness/verification/<feature>/manual-verification.md`。
- **证据门禁**：与 LangGraph checkpoint 语义的对应须标注源码行号
  （`langgraph/checkpoint/base` + `langgraph/checkpoint/memory`）。

### 10. 交付物与后续

- **交付物**：`MemorySaver` 实现（快照 + pending writes + 版本号 + thread 隔离 +
  `delete_thread`）、单元测试 + 人工验证记录。
- **形态锁定（本 feature 必办）**：锁定 `MemorySaver` 的**模块路径**与
  `compile(checkpointer=...)` 的注入用法，并更新 `harness/demo/README.md` 的
  「待锁定形态」清单（移除对应条目）。
- ✅ **「interrupt 恢复必须依赖 checkpointer」已由发起者拍板（2026-11-05）** → 本 feature 的
  `MemorySaver` 从「可选项」升级为**恢复路径的必需品**：
  - `MemorySaver` 的定位明确为**开发 / 调试**（与 LangGraph 一致）：它不适用于生产，
    但**足以支撑本地开发与单测**；生产 / 长期场景由 **B15F1 的 `SqliteSaver`** 承担；
  - **理由**（发起者原话要点）：① **内存态恢复不可靠**——LangGraph 的 MemorySaver 仅限
    开发 / 调试，而 `interrupt` 的主场景是 time travel（跨长时间、跨重启仍须可恢复）；
    ② **SQLite 是智能体开发的事实标准**（低并发 + 开箱即用），故必须采用 checkpointer；
    ③ 「用户第一次用 HITL 就得先建 saver」是**选择持久化中间件的过程，不能省略**；
  - **本 feature 的义务**：`MemorySaver` MUST 满足 C19 协议，**并能被恢复路径直接消费**
    （`get_tuple` 取回快照 + `put_writes` 取回 pending writes）。
- **⚠️ 软断言升级（本 feature 的强制动作）**：`harness/demo/README.md` 的
  「`interrupt` 恢复是否依赖 checkpointer」软断言**形态已由 2026-11-05 的决策锁定**，
  **本 feature MUST 把它升级为硬断言**——即在 `harness/demo/graph_core.py` 的
  `case_interrupt_resume` 中**挂上真实的 `MemorySaver`**（模块路径由本 feature 锁定），
  并把 `soft(...)` 改为 `check(...)`：断言「从节点起点重跑并拿到 resume 值」**失败即 FAIL**。
- **本 feature 必须锁定的第二个形态**：`MemorySaver` 的**模块路径**
  （`harness/demo/README.md` 的待锁定清单之一）——它同时是「`graph_core.py` 升级硬断言」
  的前置。
- **后续解锁**：**B15F1**（`SqliteSaver` + `get_state` / `get_state_history`）→
  **B16F1**（`update_state` + 时间旅行）→ **B21F1**（OTLP 导出）。
- **关键路径**：本 feature 位于**关键路径**上（15 个 feature / 45 天），
  紧接其后的 B15F1 / B16F1 / B24F1 / B25F1 构成到交付终点的尾链。

---

## 下游承接（**B7F3** · 2026-11-16 · **只接线 · 逐条最小改动**）

- **D-4（B7F3 → B14F1 · M3 · checkpointer 的落盘职责）**：B7F3 只**透传**编译产物持有的
  `checkpointer`（MUST NOT 自己落盘 / 自己实现 saver）⇒ ⇒ 落盘与 `MemorySaver` 归 **B14F1**
  ⇒ ⇒ `invoke()` 的**恢复**语义（MUST 挂 checkpointer）在 B14F1 落地前由 **L2 的既有失败信号**
  承担（`InterruptError(reason="checkpointer_required")`）。
  ⇒ ⚠️ **状态更新（2026-11-17）**：**B7F3 已交付** ⇒ ⇒ 「挂起 → 恢复」路径现在**已可达**（`invoke(Command(resume=...))`）⇒ ⇒ 但**未挂 checkpointer** 时 MUST 抛 `InterruptError`（`reason="checkpointer_required"`）⇒ ⇒ 本 feature 落地后该路径才有**正式载体**。
  ⇒ 落点：`specs/b7f3-invoke-full-state/spec.md` 的**下游承接 D-4** · 契约 **CF-04**。

## 下游承接（**B7F4** · 2026-11-13 · **只接线 · 逐条最小改动**）

- **D-4 · 跨 checkpoint 的屏障状态持久化**：上游的屏障通道把「已收齐的名字」落进
  checkpoint（`langgraph/channels/named_barrier_value.py:52-64` 的 `checkpoint()` /
  `from_checkpoint()`）⇒ ⇒ **B14F1** 落地时 **MUST** 让「屏障的已消费状态」
  **跨 checkpoint 存活**（否则「暂停后恢复 ⇒ 屏障被重放」⇒ 目标被重复触发）⇒ ⇒
  ⇒ 本 feature **MUST NOT** 自创持久化载体（沿用**调度状态**里的 `seen`）⇒ ⇒
  ⇒ 判据 **FR-004** / **FR-016**。
  ⇒ 落点：`specs/b7f4-multisource-join/spec.md` 的**承接条款 D-4** · 登记项 **PR-4**。

## 依据

- 立项书 §5.2（B14F1 行）、§5.3（C19 / C22）、§5.4（P2 `Checkpointer` 协议 +
  DF3 `StateSnapshot`）、§6.3（关键路径）、§9.1（门禁）。
- 源码参照：`langgraph/checkpoint/base` + `langgraph/checkpoint/memory`（1558 行）。
- 契约权威：`harness/reports/Q8-图运行时最小契约.md` §3.4（C19）。
- 验收脚本约定：`harness/demo/README.md`（M3 待锁定形态清单 + 软断言清单）。
- 架构纪律：`harness/prompts/guide.md` §2.3 / §3.5（L4 只依赖 L1）。

## 下游承接（B11F1 · 2026-11-14 · 只接线 · 逐条最小改动）

- **D-3（B11F1 → B14F1 · M3 · pending writes）**：由 `Send` 产生的调用 MUST 与普通调用同款地进入 pending writes（标准任务 task_id = 节点名；fan-out 任务 = `f"{节点名}:{TaskId}"`）⇒ B14F1 MUST NOT 为 fan-out 另立载体，且 MUST 接受"一轮一个节点可有多个任务"。

## 下游承接（B13F1 · 2026-11-15 · 只接线 · 逐条最小改动）

- **D-5（B13F1 → B14F1 · M3 · 静态挂起持久化）**：`MemorySaver` MUST 能原样存取**静态挂起**的快照 + 调度账本（`interrupts = ()` · `suspension_kind` · `static_ack` · `next` 可为空）⇒ MUST NOT 要求「静态挂起也必须有一条动态中断载荷」才能恢复；fan-out 载荷（目标 + 原样入参 + TaskId）MUST 随调度账本一起保存 / 还原；**F-10 的完成快照由 B13F1 写一次**，B14F1 的每轮末快照 MUST NOT 与之重复 / 冲突。

## 下游承接（B7F2 · 2026-11-16 · 只接线 · 逐条最小改动）

- **D-4（B7F2 → B14F1 · M3 · checkpointer 的编译期校验补齐）**：B7F2 在编译期**接受并记录** `checkpointer=`，但**不做类型校验**（v1 的 checkpointer 实现归 B14F1 ⇒ 「尚未就绪」不应被误报为用户错误）。B14F1 MUST 补上上游同款的**编译期类型校验**（上游 `ensure_valid_checkpointer` ⇒ `TypeError` · 实测 E-29）；校验口径由 B14F1 冻结；`CompiledGraph.checkpointer` 是只读交接面，B14F1 MUST NOT 要求 B7F2 改写其记录方式。

## 下游承接（B8F2 → 本 feature · 2026-11-20 · 只接线）

- **D-2（B8F2 → B14F1 · M3 · `checkpoints` 档的真实数据源）**：B8F2 的 `checkpoints` 档在 v1 **恒为空序列**（无伪造事件）⇒ B14F1 交付 `MemorySaver` / checkpointer 后 MUST 提供「每创建一个 checkpoint 一条事件」的数据源，并复用上游 `_loop.py:631-636` / `debug.py:144`（`map_debug_checkpoint`）的「checkpoint 事件 vs `get_state()` 同形」口径。
- 同时注意：B8F2 的 `StreamSession` 在 v1 **忽略** `checkpointer`（不读/写快照、不触发恢复）；真实 checkpoint 语义归本 feature。

## 下游承接（B8F3 → 本 feature · 2026-11-20 · 只接线）

- **D-1（B8F3 → B14F1 · M3 · `context` 不持久化）**：B8F3 已接线 `RunConfig.context`，但 **MUST NOT** 把 `context` 写入 checkpoint、**MUST NOT** 在恢复时从快照还原 `context`；本 feature 的 checkpoint 契约 MUST NOT 为 `context` 预留持久化字段或「内存态恢复」旁路。
- **D-3（B8F3 → M3 · 不得回退）**：本 feature MUST 以「`context` 已接线、alias 已移除」为前提；MUST NOT 回退到 `configurable` 承载 `context`，MUST NOT 重新引入节点别名。

## 下游承接（B18F1 → 本 feature · 2026-11-21 · 只接线）

- **D-4（B18F1 → B14F1 · M3 · `checkpoint_id` 补值）**：B18F1 的节点 span 接受运行期 `checkpoint_id`（v1 `None`），模型 / 工具 span 从节点 span 继承；本 feature 挂接 checkpointer 后 MUST 通过既有运行期接缝把当前 checkpoint 标识填入**节点 span**，**MUST NOT** 回改 `Span` 的 11 字段，MUST NOT 要求 B18F1 重新实现子 span 的继承逻辑。
- 落点：`specs/b18f1-span-production/spec.md` 的下游承接 **D-4** · plan **D-05** · tasks **T057**。

> **2026-12-03 B1F1 载体对齐**：`PregelTask` 现为 `NamedTuple`（`path` 必填）；当前 `persistence/_json.py` 不序列化 `Send`（若将来落盘须处理 `TimeoutPolicy`）。

> **2026-12-05 · B2F1 增量对齐（拆分而不删）**：上文 FR-001 所列方法集（**六**）已两次扩展——
> 2026-11-12 P3 增 `delete_for_runs` / `copy_thread`（→ **八**）；**2026-12-04 B2F1 v1.0
> 契约完整性增量**（spec FR-202）再增 `config_specs`（**property**）/ `get` / `prune` /
> `get_delta_channel_history` / `with_allowlist`（→ **十三** · 上游 `langgraph 1.2.11` ·
> `checkpoint/base/__init__.py:219,227,374,582,713`）。`MemorySaver` 现有 **5 个过渡 stub**
> （`NotImplementedError("... owner: B14F1")` · B2F1 增量同批所加 · research D-26；
> ⚠️ 2026-12-06 CI 修复：`config_specs`（property）的 stub 为**上游缺省同款** `return []`
> · D-26 补记——其余四个显式失败）。
> 本 feature 的 COMPAT 串行第 9 步「补」因此扩展为：**五法真实现 + 去 stub +
> `delete_for_runs` / `copy_thread` 真实现 + 十三法的载荷形状经契约修订冻结**。
> 现行口径以 `specs/b2f1-contracts-protocols/spec.md` 增量章节与本 spec 的
> 「B2F1 增量承接」块为准；async 变体归 **B30F1**（不在本 feature）。

---

> **2026-12-06 B5F1 通道面扩容增量承接（只登记不改判据）**：来源 = `specs/b5f1-channels/contracts/channel-contract.md` §8 / §8.12（I-8-3）+ `upstream-parity.md` N-03 勘正。① **通道侧**协议方法（`copy` / `checkpoint` / `from_checkpoint`）P2-a 已在、随 B5F1 增量对新 7 类交付（`from_checkpoint` 为 ABC **抽象方法** · 调度器 `superstep._run_channels` 已用）⇒ 上游对照表 **N-03「不做」登记已勘正**；② 归本 feature 的是**持久化集成**：saver 存取载荷（新通道载荷形状已冻结 = `(value, finished)` / `seen` / `(seen, finished)` / 恒 `_MISSING` / 值或 `_MISSING` · 契约 §8.1–§8.7）+ `DeltaChannel` **delta 快照集成面**（`_DeltaSnapshot` blob / `replay_writes` / `get_delta_channel_history` 真实现——B2F1 协议 stub 已在 · 上游 `delta.py` 为 **Beta**（DR-7）⇒ 契约冻结与通道侧**同批**设计）；③ defer checkpoint `finished` 位与 **B28F1** 共担（COMPAT :60 四件套）。

> **2026-12-06 B7F1 `finish()` 收官增量承接（只登记不改判据）**：来源 = `specs/b7f1-superstep-loop/spec.md` 增量节 + 契约 §5.5 / I-17…I-20。① **收官机制已交付**（通道级 + 循环级语义：静默检测 + 全部通道 `finish()` + 版本推进 · 异常回滚）⇒ 本 feature 立项时**不得**重复实现收官本身；② 归本 feature（与 B15F1）的是 **checkpoint `finished` 位持久化**：收官产生的通道状态（`finished` / 版本位）写 checkpoint 的**上游形状**已登记（上游 `_algo.py:339` 的 `channel_versions` 推进形状）⇒ 实现归 B14F1 + B15F1（步 9）；③ `consume()` 钩子的运行期消费仍归 B7F3 / B14F1（DR-3 余量）。

> **2026-12-14 B7F2 注入面生效增量承接（W-4 · 只登记不改判据）**：来源 =
> `specs/b7f2-compile/spec.md` 增量节（FR-026 · DD-19 / DD-20）+
> `contracts/compile-contract.md` §11.1。① **D-4 编译期类型校验与本增量的运行期
> bool 解释不同层、不同时序**：编译期校验（`_validate_checkpointer` · bool 放行）先于
> 一切；运行期解释（`_resolve_run_checkpointer`）发生在 `invoke` / `stream` 消费点
> ⇒ 互不替代；② **X-06 的 `True` 半已翻转**（拆分而不删）：上游逐字 ⇒ 根图 `True`
> 运行期 `RuntimeError("checkpointer=True cannot be used for root graphs.")`（`False`
> 半不变：无 saver）；本 feature 旧测试断言（`test_b14f1_step_snapshots.py` 的
> 「True/False 都接受且不持久化」）已同批**拆分修复**（`False` 原样保留 + `True` ⇒
> `RuntimeError` 逐字 · 判据不弱于原判据 · 宪法 v1.14.0）；③ **allowlist 对位**：
> 上游 `_apply_checkpointer_allowlist` 仅 serde 严格模式生效（E-58）⇒ freegraph 对位
> = saver 既有 `with_allowlist`（不新建机制 · DD-20）；④ 上游 `True`+config 覆盖的
> 子图路径 `KeyError('checkpoint_ns')`（E-56b · `main.py:2807-2809`）不复制
> （owner B27F1）。
