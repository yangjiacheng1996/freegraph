# B16F1 · `update_state` + 时间旅行回放

> **本文件是 `/speckit.specify` 的提示词初稿。** 执行 `/speckit.specify` 时，
> 把下方「提示词正文」整段作为特性描述传入。
>
> | 项 | 值 |
> |---|---|
> | feature ID | `B16F1` |
> | 所属 功能块 | B16（`update_state` + 时间旅行回放） |
> | 架构层 | L4 持久化层 |
> | 里程碑 | M3 可诊断（第 29 个） |
> | 前置依赖 | **B15F1** |
> | 规模 | 1,040 行（实现 480 / 测试 560）· 3 人日 |
> | 建议 short-name | `b16f1-update-state-time-travel` |
> | MVP 必需（★） | 否（**位于关键路径上 · 三件套之 ③ 的完成态**） |

---

## 提示词正文

### 1. 目标

交付**时间旅行**：用户可以**从任意历史 checkpoint 重放**，也可以**分叉**——
基于某个历史快照修改状态后重新继续跑。本 feature 的判定是：
**可从历史 checkpoint 重放**。

### 2. 背景与上下文

- **三件套之第 ③ 件的完成态**：③ 状态快照 + checkpoint 历史 + **回放入口**。
  前两段已在 B14F1 / B15F1 交付，本 feature 补上「回放入口」。
- **用户场景**（立项书 §5.8.2 第 5 项）：从任意 checkpoint 重放 / 分叉——
  **复现 bug、试另一条分支**。
- **与官方 Studio 的差分判定**（立项书 §4.2 S7 差分表）：
  - freegraph v1：`update_state()` → **有**；
  - Agent Chat UI（MIT）：state forking → **有**（可借鉴，但**不计入独占面**）；
  - LangSmith Studio → **有**。
  → 时间旅行**不是** freegraph 的独占面，但**必须交付**（否则 v1 的四类诊断能力
  缺一类，违反宪法原则 IV）。
- **实现参考**：LangGraph 的 `update_state` + time-travel 机制
  （`harness/docs/oss/python/langgraph/use-time-travel.md`）。
- **形态待锁定**：`harness/demo/README.md` 列出「`update_state(...)` 的**签名**」是
  **未锁定的形态**，随 M3 各 feature 一同锁定。本 feature 正是锁定它的时点。

- **承接条款（B10F1 → B16F1 · M3 · 「恢复」与「时间旅行」的边界）**：
  B10F1 已交付**中断 / 恢复**闭环 ⇒ **本 feature MUST** 照它写：
  - B10F1 的**恢复路径**读的是 checkpointer 的**最新快照 + pending writes**
    ⇒ ⇒ **MUST NOT** 改写历史 ⇒ ⇒ 「恢复」与「时间旅行」是**两套并存但独立**的语义
    ⇒ ⇒ `update_state()` / 分叉 **MUST NOT** 与 B10F1 的恢复路径**共用**同一套
    「改写历史」的语义；
  - **B10F1 MUST NOT** 越界实现 `update_state()`（**FR-024** · Out of Scope 第 11 条）。
  该口径由 B10F1 的 `specs/b10f1-interrupt-resume/spec.md`（**FR-010** · **FR-018** ·
  **裁定 9** · 下游承接 **D-7**）落成。

### 3. 用户场景

**P1 — 从历史某一步重放**
作为用户，我跑到第 3 步时结果不对，希望**回到第 2 步的状态重新跑一遍**。

- **独立验收**：指定历史 checkpoint → 重新执行 → 结果与「当时的状态 + 后续逻辑」
  一致。

**P2 — 改状态再继续（分叉）**
作为用户，我回到第 2 步，把某个字段改成我想要的值再继续，得到一条**新分支**。

- **独立验收**：`update_state` 写入的值生效，且**不破坏**原历史快照。

**P3 — 重放不产生历史污染**
作为用户，我重放了很多次，希望原有 checkpoint 历史**仍然完整可枚举**。

- **独立验收**：重放后 `get_state_history` 仍包含全部原有快照。

### 4. 功能需求

- **FR-001**：系统 MUST 提供 `update_state(...)`（对外调用形态 MUST 在本 feature 锁定
  并写死），用于基于某个历史 checkpoint **修改状态**。
- **FR-002**：系统 MUST 支持**从任意历史 checkpoint 重放**（以该快照为起点继续执行）。
- **FR-003**：重放 / 分叉 MUST **不破坏**原有历史快照（原快照仍可取回）。
- **FR-004**：分叉产生的新状态 MUST 走**与普通写入相同的合并语义**（归约器 / 覆盖规则
  一致，C6）。
- **FR-005**：系统 MUST 定义「重放的起点不存在 / thread 不存在」时的明确行为
  （抛明确异常）。
- **FR-006**：系统 MUST 支持**中断恢复**与时间旅行的组合（从中断点的 checkpoint
  重放，`Command(resume=...)` 语义保持可用）。
- **FR-007**：系统 MUST NOT import `langchain` / `langchain-core`；MUST NOT 读环境变量；
  MUST NOT 有任何出站。

### 5. 成功标准

- **SC-001**：从任意历史 checkpoint **可重放**（各历史点各一例）。
- **SC-002**：分叉后原历史快照**完整可枚举**（数量与内容不变）。
- **SC-003**：`update_state` 的写入按归约器 / 覆盖规则合并（与 C6 一致）。
- **SC-004**：起点不存在时抛出明确异常（可由异常类型判定）。
- **SC-005**：零出站、零环境变量读取。

### 6. 验收判据（= 立项书 §5.2 B16F1 小目标，逐条可判定）

> 小目标原文：可从历史 checkpoint 重放

| # | 判据 | 判定方式 |
|---|---|---|
| A1 | 可从历史 checkpoint 重放 | 历史点重放用例（多个历史点各一例） |
| A2 | 分叉不污染原历史 | 重放后历史快照数量与内容不变 |
| A3 | `update_state` 合并语义正确 | 归约器 / 覆盖两例 |

### 7. 关键实体与契约

| 实体 | 语义 | 对应契约 |
|---|---|---|
| `update_state()` | 基于历史 checkpoint 修改状态 | **C19** / C16 |
| 重放（time-travel） | 从历史 checkpoint 继续执行 | C19 |
| `Command(resume=...)` | 与中断恢复的组合 | C16 / C17 |

> **口径提醒**：C19 是「检查点接口」的契约条目；时间旅行的**对外方法名与签名**
> 属本 feature 锁定的形态（此前章程未逐字规定）。

### 8. 边界（本 feature 明确不做）

- 不实现 `Store` / `MemoryStore`（**B17 已砍，2026-11-05**——跨会话 / 跨图能力，
  与「图 = 一个进程」的定位不符；契约 C20 仍冻结，实现后补 v2）。
- 不实现 Postgres 后端（v2 范围）。
- 不实现前端「时间旅行」UI（v2 / B26）——但**回放 API 必须已为 UI 预留**。
- 不实现「并行分支 / 多分支树」的完整语义（v1 只保线性重放；每次 `update_state` 产生一条新分支，同一 thread 可多次分叉；分支结构由 `parent_config` 读取）。
- 不实现 trace 存储与查询（属 B20F1 / B20F2）——checkpoint 与 trace 是两套东西。
- 不实现 async（v2 范围）。

### 9. 红线与质量门禁

- **依赖门禁（阻断，红线）**：无 `langsmith` / `langchain*` / `langgraph*`。
- **零出站 / 零环境变量**。
- **ARCH-1**：L4 只依赖 L1；MUST NOT import L5。
- **契约门禁**：MUST NOT 破坏 C4 / C6 / C8 / C16 / C17。
- **人工门禁**：`harness/verification/<feature>/manual-verification.md`。
- **证据门禁**：与 LangGraph time-travel 语义的对应须标注来源
  （`harness/docs/oss/python/langgraph/use-time-travel.md`）。

### 10. 交付物与后续

- **交付物**：`update_state(...)`（签名锁定）、历史 checkpoint 重放、分叉、
  单元测试 + 人工验证记录。
- **形态锁定（本 feature 必办）**：锁定 `update_state(...)` 的签名，
  并更新 `harness/demo/README.md` 的「待锁定形态」清单（移除对应条目）。
- **后续解锁**：**B21F1**（OTLP 导出）→
  **B24F1**（打包分发，依赖 B23F1 + B16F1）。
- **三件套达成**：本 feature 完成后，v1 可视化三件套**全部交付**——
  ① 图视图（B22F1）、② trace 时间线 / 详情（B20F1 / B20F2）、
  ③ 状态快照 + checkpoint 历史 + 回放入口（B14F1 / B15F1 / **B16F1**）；
  加上中断 / 恢复（B10F1）→ **四类诊断能力（trace / state / interrupt / time-travel）
  全部具备最小可用实现**（宪法原则 IV 的 v1 交付要求）。
- **风险提示**：「重放」与「分叉」在实现上容易互相污染（分叉写回原 thread 的历史）。
  spec 阶段应把「分叉后原历史完整」写成**独立**的验收场景。

---

## 依据

- 立项书 §4.2（S7 差分表 · time-travel 一行）、§5.2（B16F1 行）、§5.3（C19 / C16 /
  C17）、§5.6（三件套）、§5.8.1（可视化 12 项之「状态 · 回放与分叉」）、
  §5.8.2（第 5 项）、§6.3（关键路径）、§9.1（门禁）。
- 官方文档镜像：`harness/docs/oss/python/langgraph/use-time-travel.md`。
- 契约权威：`harness/reports/Q8-图运行时最小契约.md` §3.4（C19）。
- 验收脚本约定：`harness/demo/README.md`（M3 待锁定形态清单）。
- 宪法 `.specify/memory/constitution.md`：原则 IV（trace / state / interrupt /
  time-travel 四类能力 MUST 有最小可用实现）。

## 下游承接（**B7F3** · 2026-11-16 · **只接线 · 逐条最小改动**）

- **D-5（B7F3 → B16F1 · M3 · `config` 注解放宽的归属）**：L1 `CompiledGraph.update_state` 的
  `config` 注解仍写 `RunConfig | None` ⇒ ⇒ 它的放宽归 **B16F1 自己**走「登记 + 回溯修订 +
  发起者追认」⇒ ⇒ MUST 复用 B7F3 已定的**载体边界**（`RunConfig` = 会话面 + `max_concurrency`；
  普通映射 = 运行期参数 ⇒ **原样**交给 L2）。
  ⇒ ⚠️ **状态更新（2026-11-17）**：**B7F3 已交付** ⇒ ⇒ 「`config` 的**双形态载体边界**」**已冻结**（`RunConfig` = 会话面 + `max_concurrency`；普通映射 = 运行期参数 ⇒ **原样**交给 L2 ⇒ **MUST NOT** 在门面层翻译成 `RunConfig`）⇒ ⇒ 本 feature 放开本方法的 `config` 注解时 MUST **原样**沿用该边界。
  ⇒ 落点：`specs/b7f3-invoke-full-state/spec.md` 的**下游承接 D-5** · 契约 **CF-05**。

## 下游承接（B13F1 · 2026-11-15 · 只接线 · 逐条最小改动）

- **D-6（B13F1 → B16F1 · M3 · 时间旅行）**：历史快照 MUST 能把「静态挂起」表示为 `interrupts == ()` 且 `suspension_kind` / `static_ack` 为静态值（`next` 允许为空）；从历史静态快照恢复 MUST 不要求动态中断载荷；MUST NOT 继续假设「`next` 非空 ⇒ 必有中断」。

## 下游承接（B8F3 → 本 feature · 2026-11-20 · 只接线）

- **D-1 / D-3（B8F3 → B16F1 · M3 · `context` 不持久化 / 不得回退）**：`update_state` 与时间旅行回放 MUST NOT 把 `context` 写入 checkpoint 或从历史快照恢复 `context`；`context` 仍只来自本次运行的 `RunConfig.context`。本 feature MUST 以「`context` 已接线、alias 已移除」为前提；MUST NOT 回退到 `configurable` 承载 `context`，MUST NOT 重新引入节点别名。
  ⚠️ **2026-12-10 增量更新（B8F3 增量轮 · 裁定 9）**：`context` 数据源已扩为「**关键字 `context=` 优先 · `RunConfig.context` 兜底**」（`invoke` / `stream` keyword-only · 上游同款）——上句「仍只来自本次运行的 `RunConfig.context`」按此重读；**「不持久化 / 不得回退 / 不得 reintroduce alias」三条禁令逐字不变**（checkpoint 仍不承载 `context` · 上游亦不持久化）。

## 下游承接（B14F1 → 本 feature · 2026-11-22 · 只接线 · 逐条最小改动）

- **D-03（B14F1 → B16F1 · M3 · checkpoint 定位）**：`update_state` / 时间旅行 MUST 以 B14F1 的 checkpoint 顺位 id 与 `StateSnapshot.parent_config` 父链为定位依据；MUST NOT 另造 id 空间或重排父链。
- **D-08（B14F1 → B16F1 · M3 · `NotImplementedError` 边界）**：B14F1 的 `MemorySaver.delete_for_runs` / `copy_thread` 在 v1 抛 `NotImplementedError`；本 feature 实现运行级删除 / 线程复制时 MUST 重新评估该边界，且 MUST NOT 回改 B14F1 的 `MemorySaver` 行为。
- **落点**：`specs/b14f1-checkpointer-memory-saver/spec.md` 的「下游承接」D-03 / D-08。

## 下游承接（B15F1 → 本 feature · 2026-11-23 · 只接线 · 逐条最小改动）

- **D-01（B15F1 → B16F1 · M3 · checkpoint 顺位 id / 父链）**：`update_state` / 时间旅行 MUST 以 B15F1 的 checkpoint 顺位 id 与 `StateSnapshot.parent_config` 父链为定位依据；MUST NOT 另造 id 空间；新快照 MUST 通过同一 `put` 渠道追加，`get_state_history` 继续可枚举且倒序。
- **D-02（B15F1 → B16F1 · M3 · 组装口径复用）**：`update_state` / 分叉 MUST NOT 破坏原历史快照；`get_state` / `get_state_history` 的组装口径（含 `interrupts` 投影；`get_state` 无 id 时合并 pending、历史不合并）MUST 保持一致；MUST NOT 另写第二套快照组装路径。
- **D-03（B15F1 → B16F1 · M3 · 静态快照可作重放起点）**：从历史静态快照恢复 MUST NOT 要求动态中断载荷；`interrupts == ()` + `suspension_kind` / `static_ack` 的历史快照 MUST 可直接作为重放起点。
- **落点**：`specs/b15f1-sqlite-saver-state-history/spec.md` 的「下游承接」D-01 / D-02 / D-03。

## 承接注记（2026-12-07 · B14F1 十三法真实现增量 · 只接线不改判据）

- **I-6 / L-4 生效**：`run_id` 的**运行期填充**归本 feature（B14F1 的
  `delete_for_runs` 当前只交付**能力面**——freegraph 运行期不写
  `metadata["run_id"]` · `contracts/types.py:358`；填充落地后 B14F1 SC-102 的
  **真实运行数据删除**判据自动生效）。
- **`update_state(task_id=)` 行为**归本 feature（签名已由 B2F1 冻结 · COMPAT 功能域
  D 行「缺 `task_id`」**不由 B14F1 增量销账**）。
- 核对表：`specs/b14f1-checkpointer-memory-saver/spec.md` 增量节「当前限制与判据
  生效条件」（L-1…L-4）。

> **承接注记（2026-12-08 · B15F1 SqliteSaver 增量 · 只接线不改判据）**：
> `SqliteSaver` 侧的 `delete_for_runs` **能力面已交付**（按 `metadata["run_id"]` 删行 ·
> 幂等 · 隔离 · `TypeError` · 与 `MemorySaver` 逐法同款 · 两后端对跑 D-22 同构）——
> 本 feature 填充 `run_id` 运行期后，**Sqlite 侧真实运行数据删除**判据自动生效
> （B15F1 spec L-2 · 对应 B14F1 spec L-4）。
> 核对表：`specs/b15f1-sqlite-saver-state-history/spec.md` 增量节「增量当前限制与
> 判据生效条件」（L-1…L-4）。
