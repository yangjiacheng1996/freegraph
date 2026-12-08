# B15F1 · `SqliteSaver` + `get_state` / `get_state_history`

> **本文件是 `/speckit.specify` 的提示词初稿。** 执行 `/speckit.specify` 时，
> 把下方「提示词正文」整段作为特性描述传入。
>
> | 项 | 值 |
> |---|---|
> | feature ID | `B15F1` |
> | 所属 功能块 | B15（`SqliteSaver` + `get_state_history`） |
> | 架构层 | L4 持久化层 |
> | 里程碑 | M3 可诊断（第 28 个，对齐 `harness/features/README.md` 开发序） |
> | 前置依赖 | **B14F1** |
> | 规模 | 1,240 行（实现 620 / 测试 620）· 3 人日 |
> | 建议 short-name | `b15f1-sqlite-saver-state-history` |
> | MVP 必需（★） | 否（**位于关键路径上**） |

---

## 提示词正文

### 1. 目标

交付**磁盘持久化**与**状态查询**：把 B14F1 的 `MemorySaver` 换成可落盘的
`SqliteSaver`（标准库 `sqlite3`，零第三方依赖），并实现对外的
`get_state()` 与 `get_state_history()`——让用户能「看当前状态」与「枚举历史快照」。
本 feature 的判定是：**历史快照可枚举**。

### 2. 背景与上下文

- **三件套之第 ③ 件**（立项书 §5.6）：③ **状态快照 + checkpoint 历史 + 回放入口**。
  本 feature 交付「快照 + 历史」的对外读取面，「回放入口」属 B16F1。
- **为什么用 SQLite**：**唯一免第三方依赖的持久化选项**（`sqlite3` 属标准库）。
  Postgres 后端属 v2（且驱动 `psycopg` 是 LGPL-3.0，不在许可证白名单内）。
- **SQLite 是智能体开发的事实标准**（发起者 2026-11-05 决策的配套理由）：智能体是
  **低并发**应用，用户需要**开箱即用**（不配置额外中间件 / 数据库），故各大智能体都
  采用 SQLite。→ 因此 `SqliteSaver` 是 freegraph **面向真实使用的默认推荐后端**，
  而 B14F1 的 `MemorySaver` 定位为**开发 / 调试**（与 LangGraph 一致：memory saver
  仅限开发调试，不可用于生产）。
- **与「恢复必须挂 checkpointer」的决策配套**（2026-11-05）：`interrupt` 恢复与
  time travel **必须**经由 checkpointer（内存态恢复不可靠；time travel 须跨长时间 /
  跨重启可恢复）→ 用户「第一次用 HITL 就得先建 saver」，而**开箱即用的 saver 就是
  `SqliteSaver`**（零第三方依赖、零配置）。**这一条是本 feature 存在意义的一部分**：
  它让「挂 saver」这一步的成本接近于零，同时保留生产级语义。
- **与 LangGraph 行为对齐**：LangGraph 的 `get_state_history()` 返回按
  `checkpoint_id` 倒序的快照序列（实测 `HISTORY: 6`）；freegraph 的排序语义 MUST
  在 spec 中写死并与之一致。
- **Windows 文件锁差异**（立项书 §3.5）：SQLite 后端在 Windows 上存在文件锁差异
  → **本 feature 必须在 Windows CI 上跑并发写用例**。
- **`StateSnapshot` 组装**：`get_state` / `get_state_history` 返回的是
  `StateSnapshot`（B1F1 冻结的字段集），不是裸 dict。

- **承接条款（B12F1 → B15F1 · M3 · `StateSnapshot.interrupts` 的生产者口径 · 2026-11-13 补记）**：
  B12F1（M1）已交付「同一 super-step 内**多个节点同时中断** ⇒ **完整收集** ⇒ **合并抛出**一个
  `GraphInterrupt`（**载荷 = 元组** · 元素 = `Interrupt` 对象 · 顺序 = **节点名序**）」的**运行期语义**，
  并**冻结**了「结构化中断信息的**同类项同类承载**」这一口径（**裁定 25** · 依宪法
  **v1.10.0 原则 XII「层次对应优先于容器对应**」）⇒ **本 feature MUST** 照它写：
  - **载体已定**：L1 的 **`StateSnapshot.interrupts: tuple[Interrupt, ...]`**（**已存在** ·
    上游同款 · `src/freegraph/contracts/types.py:299` · 上游 `langgraph/types.py:700`）⇒
    ⇒ **本 feature 的 `get_state()` MUST** 把本轮**待审批的中断**写入该字段（元素 = `Interrupt` ·
    顺序 = **节点名序**）⇒ **MUST NOT** 另造形态（**附注** / 字典键 / 裸 `Any`）；
  - **为什么归本 feature**：`StateSnapshot` 的**生产者**就是 `get_state()` ⇒ 由**本 feature** 交付 ⇒
    B12F1 只负责「**抛**合并后的异常」，**MUST NOT** 越界生产 `StateSnapshot`；
  - **本 feature 的义务**：MUST 让「`get_state()` 看到的待审批项」与「B12F1 抛出的那批中断元组」
    **同形同序** ⇒ 用户 `get_state()` 读到的审批列表与 B10F1 的 `__interrupt__` 结果键**逐项一致**；
  - **B12F1 MUST NOT** 越界实现本条。
  该口径由 B12F1 的 `specs/b12f1-concurrency-errors/spec.md`（**FR-013** · **裁定 25 ④** ·
  **SC-019** · 下游承接 **D-7**）落成。

- **承接条款（B10F1 → B15F1 · M3 · 检查点读侧 / 写侧的最小契约 · 与 B14F1 **同款**）**：
  B10F1（M1）已交付**中断 / 恢复**闭环，并**冻结**了「**内核与 saver 的接缝**」
  （`specs/b10f1-interrupt-resume/contracts/checkpoint-contract.md`）⇒ **本 feature MUST**
  照它写（B14F1 的 `MemorySaver` 已先行落地同一份契约 ⇒ 本 feature **MUST NOT** 另立一套）：
  - **① 读侧**：`get_tuple(config)` 的返回值 MUST 暴露**三个**具名属性 ——
    `.snapshot`（**L1 的 `StateSnapshot`**）· `.pending_writes`（`(task_id, channel, value)`
    **三元组**序列）· `.scheduler`（**调度账本** · **纯数据** · 可 JSON 序列化）；
  - **② 写侧**：`put(config, values=..., metadata=...)` 写**快照** ·
    `put_writes(config, writes=..., task_id=..., task_path=...)` 写**待写入**
    ⇒ ⇒ **关键字名逐字**：`values` / `metadata` / `writes` / `task_id` / `task_path`；
  - **③ 保留通道名**：**`__interrupt__`**（中断留痕）· **`__resume__`**（恢复值）
    ⇒ ⇒ **与上游逐字同款**（`langgraph/_internal/_constants.py:9` / `:11`）；
  - **④ `task_id` = 节点名**（**仅标准任务**；fan-out 任务 = `f"{节点名}:{TaskId}"` · B11F1 **F-13**）⇒ 一轮内同一节点**可有多个任务**；
  - **⑤ 挂起时 `put` 的 `metadata` 载荷**（**B10F1 的写侧**给出 ⇒ 本 feature **原样存取**
    ⇒ **零**耦合）：`next` · `interrupts` · `tasks`（v1 **恒空**）· `scheduler`
    ⇒ ⇒ **MUST NOT** 写出「freegraph 读不回来」的私有形状（**D-1** 已为 B14F1 落成同一份
    契约 ⇒ 本 feature **只接线 · 逐条最小改动**）；
  - **⑥ 「真异常 + 中断同现」时的中断留痕**（**B10F1 的 X-5** · **B12F1 记作 X-4** ⇒ ⇒
    **引用时 MUST 写明是哪一个 feature 的哪一个编号**）：中断元组 MUST **随 pending writes
    留痕** ⇒ ⇒ 该**阶段性**差异**自动消解** ⇒ ⇒ **不是**「新功能」，只是**上游本来就这样**；
  - **⑦ 本 feature 的 `StateSnapshot.interrupts` 生产者口径**（**B12F1 的 D-7**）**不变**
    ⇒ ⇒ 与 ① 的 `.snapshot` **同款**（元素 = `Interrupt` · 顺序 = **节点名序**）；
  - **B10F1 MUST NOT** 越界实现 saver（**FR-019**）。
  该口径由 B10F1 的 `specs/b10f1-interrupt-resume/spec.md`（**FR-018** · **裁定 9** ·
  下游承接 **D-1 / D-9**）与 `contracts/checkpoint-contract.md` §2…§6 落成。

### 3. 用户场景

**P1 — 进程重启后状态还在**
作为用户，我的应用重启后，希望上次的运行状态**能从磁盘取回**（而不是丢失）。

- **独立验收**：写入 → 新建 saver 实例 → 快照仍可取回。

**P2 — 看当前状态**
作为用户，我希望随时查看某会话「现在停在哪一步、下一步要干什么」。

- **独立验收**：`get_state` 返回的 `StateSnapshot` 含 `values` / `next` / `config` 等。

**P3 — 枚举历史快照做时间旅行**
作为用户，我希望能列出这次会话的全部历史快照，从而挑一个点回放。

- **独立验收**：`get_state_history` 返回数量与写入轮数一致，且顺序可判定。

**P4 — 删除会话数据**
作为用户，我希望能删掉某个会话的全部持久化数据。

- **独立验收**：`delete_thread` 后该 thread 的快照不可见。

### 4. 功能需求

- **FR-001**：系统 MUST 实现 `SqliteSaver`，满足 B14F1 / B2F1 的 `Checkpointer` 协议。
- **FR-002**：`SqliteSaver` MUST 只使用**标准库 `sqlite3`**，MUST NOT 引入第三方依赖。
- **FR-003**：系统 MUST 提供 `get_state(...)`（当前状态）与 `get_state_history(...)`
  （历史快照序列）两个对外方法，返回 `StateSnapshot` 对象。
- **FR-004**：历史快照的**排序语义 MUST 写死**（默认按时间倒序 / 或按 checkpoint
  版本倒序；二者择一，与 LangGraph 行为对齐）。
- **FR-005**：`SqliteSaver` MUST 支持 `delete_thread` 语义（来自协议）。
- **FR-006**：系统 MUST 处理 SQLite 的**并发访问**（同进程多线程；Windows 文件锁差异
  MUST 有专门用例）。
- **FR-007**：持久化失败（磁盘满 / 权限不足）MUST 有明确行为（抛明确异常），
  且 MUST 在 spec 中写死。
- **FR-008**：系统 MUST NOT import `langchain` / `langchain-core`；MUST NOT 读环境变量；
  MUST NOT 有任何出站。

### 5. 成功标准

- **SC-001**：历史快照**可枚举**（数量与轮数一致、顺序可判定）。
- **SC-002**：`get_state` 返回 `StateSnapshot`，字段完整（`values` / `next` / `config` /
  `metadata` / `created_at` / `tasks` / `interrupts`）。
- **SC-003**：跨进程 / 跨实例持久化生效（新实例可取回旧快照）。
- **SC-004**：Windows CI 上的并发写用例通过（无 `database is locked` 异常泄漏）。
- **SC-005**：freegraph 运行时依赖闭包**仍为空集**（零第三方运行时依赖）。

### 6. 验收判据（= 立项书 §5.2 B15F1 小目标，逐条可判定）

> 小目标原文：历史快照可枚举

| # | 判据 | 判定方式 |
|---|---|---|
| A1 | 历史快照可枚举 | `get_state_history` 数量与顺序断言 |
| A2 | `get_state` 可用 | 返回 `StateSnapshot` 且字段完整 |
| A3 | 磁盘持久化生效 | 跨实例取回用例 |
| A4 | Windows 并发写通过 | Windows CI 任务 |

### 7. 关键实体与契约

| 实体 | 语义 | 对应契约 |
|---|---|---|
| `SqliteSaver` | 磁盘持久化实现 | **C19** |
| `get_state()` / `get_state_history()` | 对外状态读取 | C19 |
| `StateSnapshot` | 快照载体 | C19 / DF3 |
| `RunConfig.thread_id` | 会话标识 | C22 |

> **口径提醒**：C19 的协议方法集在 B2F1 冻结；`get_state` / `get_state_history` 的
> **对外调用形态**（参数是 `thread_id` 字符串还是 `RunConfig`）MUST 在本 feature 锁定
> 并写死。

### 8. 边界（本 feature 明确不做）

- 不实现 `update_state` 与时间旅行回放（属 B16F1）。
- 不实现 `Store` / `MemoryStore`（**B17 已砍，2026-11-05**——跨会话 / 跨图能力，
  与「图 = 一个进程」的定位不符；契约 C20 仍冻结，实现后补 v2）。
- 不实现 Postgres 后端（v2 范围）。
- 不实现「进程崩溃后自动恢复」的完整语义（属 B16F1 的组合能力）。
- 不实现 trace 存储（属 B20F1 / B20F2）——**checkpoint 与 trace 是两套东西**
  （前者管状态，后者管观测）。
- 不实现 async（v2 范围）。

### 9. 红线与质量门禁

- **依赖门禁（阻断，红线）**：零第三方依赖（`sqlite3` 属标准库）。
- **零出站 / 零环境变量**。
- **ARCH-1**：L4 只依赖 L1；MUST NOT import L5。
- **契约门禁**：MUST NOT 改变图执行语义。
- **人工门禁**：`harness/verification/<feature>/manual-verification.md`。
- **证据门禁**：排序语义与 LangGraph 的对应须标注实测依据（`HISTORY: 6`）。

### 10. 交付物与后续

- **交付物**：`SqliteSaver`（含 schema、并发处理）、`get_state` /
  `get_state_history`（含 `StateSnapshot` 组装）、跨平台测试（含 Windows 并发写）
  + 人工验证记录。
- **后续解锁**：**B16F1**（`update_state` + 时间旅行回放）→ **B24F1**（打包分发）。
- **风险提示**：SQLite 的 **Windows 文件锁**与**写事务**语义是本 feature 最可能返工
  的点（立项书 §3.5 已点名）。spec 阶段应把「并发写 + 查询」的用例写成**跨平台**
  验收项，而不是只在 Linux 上跑。

---

## 依据

- 立项书 §3.5（支持矩阵 · Windows 文件锁差异）、§5.2（B15F1 行）、§5.3（C19）、
  §5.4（DF3 `StateSnapshot`）、§5.6（三件套之 ③）、§6.3（关键路径）、§9.1（门禁）。
- 源码参照：`langgraph/checkpoint/sqlite`（645 行）。
- 契约权威：`harness/reports/Q8-图运行时最小契约.md` §3.4（C19）。
- 架构纪律：`harness/prompts/guide.md` §3.5（L4 只依赖 L1 · 持久化层不得 import
  可观测层）。

## 下游承接（**B7F3** · 2026-11-16 · **只接线 · 逐条最小改动**）

- **D-5（B7F3 → B15F1 · M3 · `config` 注解放宽的归属）**：L1 `CompiledGraph.get_state` /
  `get_state_history` 的 `config` 注解仍写 `RunConfig | None` ⇒ ⇒ 它们的放宽归 **B15F1 自己**
  走「登记 + 回溯修订 + 发起者追认」⇒ ⇒ MUST 复用 B7F3 已定的**载体边界**（`RunConfig` = 会话面
  + `max_concurrency`；普通映射 = 运行期参数 ⇒ **原样**交给 L2）。
  ⇒ ⚠️ **状态更新（2026-11-17）**：**B7F3 已交付** ⇒ ⇒ 「`config` 的**双形态载体边界**」**已冻结**（`RunConfig` = 会话面 + `max_concurrency`；普通映射 = 运行期参数 ⇒ **原样**交给 L2 ⇒ **MUST NOT** 在门面层翻译成 `RunConfig`）⇒ ⇒ 本 feature 放开本方法的 `config` 注解时 MUST **原样**沿用该边界。
  ⇒ 落点：`specs/b7f3-invoke-full-state/spec.md` 的**下游承接 D-5** · 契约 **CF-05**。

## 下游承接（B11F1 · 2026-11-14 · 只接线 · 逐条最小改动）

- **D-8（B11F1 → B15F1 · M3 · task_id / 中断现场）**：B11F1 允许同一节点在一轮内被 N 次调用 ⇒ `SqliteSaver` / 状态历史 MUST 接受 F-13 约定的持久化 `task_id`（标准任务 = 节点名；fan-out 任务 = `f"{节点名}:{TaskId}"`），且 `.pending_writes` MUST 能把 N 个同节点任务的中断记录区分开 ⇒ MUST NOT 继续假设"一轮一个节点一个任务"。

## 下游承接（B13F1 · 2026-11-15 · 只接线 · 逐条最小改动）

- **D-6（B13F1 → B15F1 · M3 · 状态历史）**：历史快照 MUST 能把「静态挂起」表示为 `interrupts == ()` 且 `suspension_kind` / `static_ack` 为静态值（`next` 允许为空）；从历史静态快照恢复 MUST 不要求动态中断载荷；MUST NOT 继续假设「`next` 非空 ⇒ 必有中断」。

## 下游承接（B8F3 → 本 feature · 2026-11-20 · 只接线）

- **D-1 / D-3（B8F3 → B15F1 · M3 · `context` 不持久化 / 不得回退）**：历史快照 MUST NOT 包含 `context` 字段；`get_state` / `get_state_history` MUST NOT 从快照还原 `context`。本 feature MUST 以「`context` 已接线、alias 已移除」为前提；MUST NOT 回退到 `configurable` 承载 `context`，MUST NOT 重新引入节点别名。


## 下游承接（B14F1 → 本 feature · 2026-11-22 · 只接线 · 逐条最小改动）

- **D-01（B14F1 → B15F1 · M3 · 读侧 / 写侧最小契约）**：`SqliteSaver` MUST 复用 B14F1 已冻结的读侧载体（`.snapshot` / `.pending_writes` / `.scheduler`）、写侧关键字（`values` / `metadata` / `writes` / `task_id` / `task_path`）、`put_writes` 目标由 `configurable["checkpoint_id"]` 指定（缺 key ⇒ `KeyError`）、pending writes 去重 / 排序（`WRITES_IDX_MAP` + `writes_sort_key`）、checkpoint id 排序语义与 `context` 不持久化口径；`get_state` / `get_state_history` 的对外方法归本 feature。MUST NOT 另立第二套载体或 id 空间。
- **D-02（B14F1 → B15F1 · M3 · `checkpoints` 档消费端）**：`stream(..., stream_mode="checkpoints")` 的消费端接线由本 feature 完成：消费 B14F1 已交付的 `on_checkpoint` / `list()` 数据源，事件与 `get_state()` 同形；MUST NOT 在 `StreamSession` 里另立 checkpoint 路径或伪造事件。
- **D-08（B14F1 → B15F1 · M3 · `NotImplementedError` 边界）**：B14F1 的 `MemorySaver.delete_for_runs` / `copy_thread` 在 v1 抛 `NotImplementedError`；本 feature 实现运行级删除 / 线程复制时 MUST 重新评估该边界，且 MUST NOT 回改 B14F1 的 `MemorySaver` 行为。
- **落点**：`specs/b14f1-checkpointer-memory-saver/spec.md` 的「下游承接」D-01 / D-02 / D-08。

> **2026-12-03 B1F1 载体对齐**：`PregelTask` 现为 `NamedTuple`（`path` 必填）；当前 `persistence/_json.py` 不序列化 `Send`（若将来落盘须处理 `TimeoutPolicy`）。

> **2026-12-05 · B2F1 增量对齐（拆分而不删）**：`Checkpointer` 协议方法集现为**十三**
> （八 + 五 · 2026-12-04 B2F1 v1.0 契约完整性增量 · 上游
> `checkpoint/base/__init__.py:219,227,374,582,713`）；`SqliteSaver` 现有 **5 个过渡 stub**
> （`NotImplementedError("... owner: B15F1")` · research D-26；⚠️ 2026-12-06 CI 修复：
> `config_specs`（property）的 stub 为**上游缺省同款** `return []` · D-26 补记）——COMPAT 串行第 10 步的
> 「补」包括**五法真实现 + 去 stub**。另：`get_state(subgraphs=)` 的**签名**已由增量冻结
> （additive 关键字参数 · 上游 `pregel/main.py:1392`），运行期传 `True` 现**显式
> `NotImplementedError`**（指向 B15F1 / B27F1）——本 feature 的「补」包括**其行为实现**
> （子图运行期关联 **B27F1**）。承接块见本 spec 的「B2F1 增量承接」节；async 归 **B30F1**。


---

> **2026-12-06 B7F1 `finish()` 收官增量承接（只登记不改判据）**：收官机制（通道级 +
> 循环级）已由 B7F1 收官增量交付（`specs/b7f1-superstep-loop/` 增量节 · 契约 §5.5 /
> I-17…I-20）⇒ 本 feature 立项时核对：checkpoint 载荷的 **`finished` 位持久化**
> （Sqlite 侧 · 与 B14F1 同批语义）归本 feature + B14F1（步 9 · COMPAT :60 四件套）；
> 载荷形状已冻结于 `specs/b5f1-channels/contracts/channel-contract.md` §8.1–§8.7。

## 承接注记（2026-12-07 · B14F1 十三法真实现增量 · 只接线不改判据）

- **I-3**：`SqliteSaver` 侧**同款十三法真实现**归本 feature（B14F1 增量对
  `src/freegraph/persistence/sqlite.py` **零改动**）——照 B14F1 增量的裁定 14
  （六法实现来源分档 · 甲档上游同构 / 乙档自研 + X-09 登记）/ 裁定 15（`finished`
  透明存取）/ 裁定 16（DeltaChannel ①②③）实现。
- **I-7 / L-2 生效**：`with_allowlist` 的**实际作用面**（序列化允许清单）属本
  feature 的序列化职责——落地后 B14F1 SC-106 的**语义判据自动生效**（当前只交付
  方法面 · 浅克隆 + `self` 早退）。
- 全量 owner 与判据生效条件核对表：`specs/b14f1-checkpointer-memory-saver/spec.md`
  增量节「当前限制与判据生效条件」（L-1…L-4）。

## 交付注记（2026-12-08 · B15F1 增量已交付 · I-3 / I-7 已兑现）

- **I-3 已兑现**：`SqliteSaver` 侧**同款十三法真实现**已交付（六 stub 全部移除 ·
  乙档三法自研沿 B14F1 X-09 判词 · 语义母版 = `MemorySaver` 逐法同款 · 每方法一事务）。
- **I-7 / L-2 已兑现**：`with_allowlist` 的**实际作用面**（JSON 序列化门禁）已落地 ⇒
  B14F1 **SC-106 语义判据已生效**（B14F1 spec L-2 行已回填 · 2026-12-08）。
- **另交付**：`_DeltaSnapshot` 判别键编码（不加 blobs 表 · 上游 sqlite 亦两表实证）·
  `finished` / 调度账本 JSON 往返（tuple/list 归一口径）· serde 差异边界表收口（X-05）。
- **余量（v1 · 各有 owner · 不留 v2）**：`ns` / `get_state(subgraphs=True)` 行为 →
  **B27F1**（守卫维持现状）· async → **B30F1** · `run_id` 运行期填充 → **B16F1** ·
  DeltaChannel 写侧时机 → **B7F1 余量 / B27F1** · `finished` 语义消费 → **B28F1**。
- 判据与证据：`specs/b15f1-sqlite-saver-state-history/spec.md` 增量节（裁定 14…19 ·
  FR-101…FR-117 · SC-101…SC-112）· `harness/verification/B15F1/`（acceptance
  **92/92 PASS** + manual-verification 增量段 · 发起者 2026-12-08 签署）·
  全量回归 **3046 passed / 12 skipped**。
