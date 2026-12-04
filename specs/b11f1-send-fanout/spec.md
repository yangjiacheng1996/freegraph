# Feature Specification: B11F1 · `Send`：动态 fan-out / map-reduce

**Feature Branch**: `b11f1-send-fanout`

**Created**: 2026-11-14

**Status**: Implemented（baseline **95/95** + delta **T096–T107 全部完成** · 2026-12-04 实现轮收口）

> **现行基线（2026-12-04 实现轮收口）**：历史任务 **95/95** + delta **T096–T107 全部完成**；
> L1 = **23**；差分场景 = **D-29…D-37 + D-145…D-147**。
> 下文出现的「20→21」「95/95」等历史数字仅作**留痕**；现行口径以本块为准。

**Input**: User description: "B11F1 · `Send`：动态 fan-out / map-reduce —— 交付 `Send` 原语的**运行期语义**：条件边（或节点）可以返回一个 `Send` 列表，每个 `Send` 指定「调用哪个节点」与「**用自定义入参**调用它」——从而实现 map-reduce 模式：同一个目标节点被并发调用多次，每次拿到不同的输入。本 feature 的判定是：**map-reduce 模式可运行**。"

> **📌 历史基线声明（2026-12-04 补记）**
>
> 本文件自 `## 承接条款` 至 `## 2026-12-03 B1F1 载体对齐（承接登记）` 的正文是
> **2026-11-14 的冻结记录**，现保留为**历史基线**。自 **2026-12-04** 起，凡与
> `src/freegraph/contracts/types.py` 当前代码、`specs/b1f1-contracts-core/spec.md` 的
> `## 2026-12-03 B1F1 载体对齐（增量）`、`COMPAT.md` 的 B11F1 / `Send` / `TimeoutPolicy` 行、
> 或 `harness/reports/图框架的行业定位.md` 的 v1 定位冲突的旧 MUST，均**已被**文末的
> `## 2026-12-04 B11F1 载体对齐与 v1.0 runtime/export 补全（增量）` **取代**；
> 旧条只作历史注记，**不再具规范性**。
>
> **现行权威优先级**（冲突时从高到低）：
> **COMPAT.md（v1 清单 / B11F1 行）> B1F1 2026-12-03 增量 > 本文件 2026-12-04 增量 >
> 当前代码 / 测试 > 2026-11-14 旧基线**。
> ⚠️ **与下方「单一规范源」的关系**：COMPAT / B1F1 是**上位产品级依据**；在本 feature 的
> **spec / plan / data-model / contracts / quickstart 之间**，以本文件的 **FR / SC / §C** 为唯一规范源。
> 若 COMPAT 与本文件冲突 ⇒ 先按 COMPAT 修正**本文件**，再让派生视图回链；**MUST NOT** 让派生视图
> 反过来覆盖本文件。
>
> **版本口径**：上游引用统一为 **`langgraph 1.2.11`**（核实环境
> `/home/ctyun/.local/lib/python3.12/site-packages/langgraph`）；旧基线里标注 1.2.11 但
> 内容已随 B1F1 变化的行（P-01 / P-02 / X-5 / F-5 / F-7）已在原处改为「历史注记 + 新口径」。
>
> **📌 历史边界（2026-12-04 spec 修订轮）**：当时只改本 spec；`plan.md` / `tasks.md` /
> `src/**` / `tests/**` / `contracts/**` 的更新**不属于该轮**。后续 `plan/tasks/contracts` 的更新
> 由 `/speckit.plan`、`/speckit.tasks` 与实现轮承接（见增量 §F / §H）。
>
> **📌 单一规范源**：本文件的 **FR-001…FR-033 / SC-001…SC-029 / §C** 是唯一规范源；
> `plan.md` / `data-model.md` / `contracts/**` / `quickstart.md` 是派生视图，数值或判据冲突时
> **以本文件为准**；修改任一侧 MUST 同步回链，避免再次漂移。

---

## 承接条款（上游 feature → 本 feature）

> **宪法 v1.8.0「跨 feature 承接的接线通则」**：某个 feature 的规格中出现了**指名下一棒
> feature（ID + 里程碑）**的跨 feature 义务时，该条款 MUST 写入目标 feature 的提示词初稿
> ⇒ 由目标 feature 的 spec 落成 **FR + 裁定** ⇒ 其 tasks 与契约同步接线。
> **只接线 · MUST NOT 新增门禁编号 · MUST NOT 放宽任何门禁判据。**

| # | 承接方 | 里程碑 | 动作 | 来源 | 本 spec 落点 |
|---|---|---|---|---|---|
| **H-1** | **B9F1 → B11F1** | **M1** | **`Send` 的落点 MUST 与 B9F1 的「`goto` 落点 = 下一轮任务」同族**（MUST NOT 另造第三种跳转语义；fan-out 是**派发任务**，不登记为边触发源）；**上游的 fan-out 是「一条 `Command` 的 `goto` 里放多个 `Send`」⇒ 「命令列表」形态 NOT 必需** ⇒ 本 feature **MUST NOT** 把「命令列表」当作 fan-out 的必需载体 | 提示词初稿 **§2.1**（承接条款 · B9F1 → B11F1）· `specs/b9f1-command-primitive/spec.md` **裁定 1** · **裁定 9** · **裁定 15** | **FR-002** · **裁定 1** · **裁定 2** · SC-007 / SC-002 |
| **H-2** | **B7F1 → B11F1** | **M1** | **触发源体系 / 写入合并路径 / 轮次原子性 MUST 照写**：`Send` 产生的任务 MUST 与静态边 / `goto` **同为下一轮任务**· MUST **共用同一条**写入合并路径（**C6**）· MUST 复用**整轮原子**语义（出错轮一个都不合并）⇒ **MUST NOT** 另写一条合并实现、**MUST NOT** 另造第三类触发源。⚠️ **2026-11-14 口径澄清**：fan-out 任务是「**派发任务**」，**不占用 / 不消费**边触发源版本 ⇒ 它只是与 `goto` 的**下一轮落点**同族，**不是**第三种触发源（见 FR-002） | 提示词初稿 **§4 FR-003 / FR-004 / FR-006** · `specs/b7f1-superstep-loop/spec.md` **FR-005 / FR-007 / FR-032** · 契约 **§3.1 / §5.1 / §5.4** | **FR-002** · **FR-005** · **FR-011** · **裁定 2** · **裁定 6** · SC-005 / SC-008 / SC-011 |
| **H-3** | **B1F1 → B11F1** | **M1** | **`Send` 的载体已由 B1F1 2026-12-03 对齐上游**（**可变 + 可哈希 + `timeout: TimeoutPolicy \| None`** · 三字段 `node` / `arg` / `timeout` · `TimeoutPolicy` 已公开）⇒ 本 feature 只交付**运行期 fan-out 语义 + 导出数据契约** ⇒ **MUST NOT** 再改 `Send` 的字段、构造签名与哈希形态；⚠️ **历史基线（2026-11-14）**：旧口径为「`Send` 是 frozen dataclass · 不可哈希 · 无 `timeout`」——**已被 B1F1 2026-12-03 取代**（COMPAT 的 `Send` 行 · B1F1 FR-101），仅作历史注记；⚠️ **唯一例外**（裁定 11 · **澄清轮第 2 次 Q1 拍板 B** · 层纪律 + **照抄上游**）：**类型定义的落位**从「L2 单文件条目」迁入「**L1**（与 `Command` 同模块 · `freegraph/contracts/types.py`）」⇒ ⇒ 门面的**导出名**不变，且 `freegraph.graph.Send is freegraph.contracts.Send`（**同一类对象**）；字段 / 构造 / 哈希形态**逐字不变** ⇒ ⇒ `Command.goto` 的注解**一并放宽**（**破 L1 冻结面** ⇒ 回溯修订 **F-1…F-14** + 发起者追认） | 提示词初稿 **§7**（口径提醒）· ⚠️ **历史文件** `src/freegraph/_primitives.py`（**已删除**；`Send` 现住 L1 `contracts/types.py`）· `harness/proposals/上游对齐审计.md` 第 13 行 · **§2.1 P-05**（上游可装 `Send` ⇒ 归 B11F1） | **FR-012** · **FR-014** · **裁定 11** · SC-014 / SC-015 · 回溯修订清单 **F-1…F-14** |
| **H-4** | **B12F1 → B11F1** | **M1** | **并发语义 MUST 与 B12F1 同款**：fan-out 任务 MUST 复用**同一个并发器**（线程池 · `max_concurrency` 上限）· 失败传播（**原对象**抛出 · 其余失败作附注）· 中断收集 · **首个异常 = 任务顺序最靠前**（**不依赖完成时刻的竞态**）⇒ 本 feature **MUST NOT** 自造第二套并发口径 | 提示词初稿 **§9**（契约门禁：「与 B12F1 的并发语义共同决定 fan-out 的并发行为」）· `specs/b12f1-concurrency-errors/spec.md` **裁定 1 / 2 / 5 / 6 / 15 / 16 / 17 / 18** | **FR-009** · **裁定 8** · SC-010 / SC-011 |

---

## 下游承接条款（本 feature → 下一棒）

> **宪法 v1.8.0**：本 feature 的规格中出现了**指名下一棒 feature（ID + 里程碑）**的跨 feature 义务时，
> 该条款 MUST 写入**目标 feature 的提示词初稿** ⇒ 由目标 feature 的 spec 落成 **FR + 裁定** ⇒ 其 tasks 与契约同步接线。
> **只接线 · MUST NOT 新增门禁编号 · MUST NOT 放宽任何门禁判据。**

| # | 承接方 | 里程碑 | 动作 | 本 spec 落点 | 接线状态 |
|---|---|---|---|---|---|
| **D-1** | **B11F1 → B8F1** | **M2** | **条件边返回 `Send` 的运行期语义**：本 feature 只交付**节点返回**形态（B11F1 交付时 `GraphSpec.conditional_edges` 恒空 · **V-8 历史口径**）；B8F1 已交付 ⇒ **条件边函数**返回 `Send` / `list[Send]` 时**产生同款 fan-out 任务**（同一套落点 · 同一套入参形态 · 同一套失败信号）⇒ **MUST NOT** 另写一条条件边专属的 fan-out 路径 | **FR-001** · **裁定 12** · SC-002 | ✅ **已接线（B8F1 已交付）**：`harness/features/B8F1_条件边路由与fresh读.md` **§2.1** 已含 B11F1 → B8F1 承接条款 · **只接线 · 逐条最小改动** |
| **D-2** | **B11F1 → B13F1** | **M1** | **递归上限与 fan-out 的关系**：fan-out 任务占用**轮次**（`Send` 任务在**下一轮**执行 ⇒ 一轮 fan-out 至少多花一轮）⇒ B13F1 的 `recursion_limit` MUST 把 **fan-out 轮**计入步数（**上游同款** · fan-out 的轮次照常计入）⇒ **MUST NOT** 让 fan-out 绕过上限 | **FR-002** · **FR-020** · SC-007 | ✅ **已接线**：`harness/features/B13F1_静态中断点与递归上限.md`（该文件**既无 §2.1、也无 `## 下游承接` 块** ⇒ **新建 `## 下游承接` 块**并追加一条 · **只接线 · 逐条最小改动**） |
| **D-3** | **B11F1 → B14F1** | **M3** | **checkpoint 与 pending writes**：由 `Send` 产生的调用 MUST 与普通调用**同款**地进入 pending writes（**标准任务仍归节点名** · **fan-out 任务的持久化 `task_id` 按 F-13 的约定** · 值序列按 **TaskId 序**）⇒ B14F1 持久化 pending writes 时 MUST **NOT** 为 fan-out 另立载体，且 MUST 同步修订其提示词里的「`task_id` = 节点名 · 一轮一个节点一个任务」假设 ⇒ 本 feature **MUST NOT** 实现任何持久化；⚠️ **2026-11-15 · B13F1 F-3**：`to_checkpoint` 的 `fanout` 键**编码**由 B13F1 接管，实际**存储 / 序列化协议**仍归 B14F1 | **FR-005** · **FR-009** · **FR-020** · SC-008 / SC-011 | ✅ **已接线**：`harness/features/B14F1_Checkpointer协议与MemorySaver.md` 的 **`## 下游承接`** 块内追加一条 |
| **D-4** | **B11F1 → B24F1** | **M4** | **兼容矩阵的 `Send` / `Command` / `NodeFunc` 三行**：本 feature 使 `Send` 的**运行期语义**落地（**fan-out 行为**）⇒ `Send` 行的「等价程度」**措辞更新 MAY**（仅限事实性更新 · **零新增行**）；`Send` 的**类型定义落位**变更（裁定 11）⇒ 该行 MUST 注明「类型定义现住在 **L1**（`freegraph/contracts/types.py` · 与 `Command` 同模块）」；`Command` 行删去过时的「`goto` 只能是节点名」；`NodeFunc` 行增补返回形态 `Send` / `list[Send]` / `tuple[Send, ...]` | **FR-012** · **FR-014** · **裁定 11** · SC-015 | ✅ **已接线**：`harness/features/B24F1_打包分发与兼容矩阵.md` **§2.1** 追加一条 |
| **D-5** | **B11F1 → B19F1** | **M3** | **触发源 / 派发任务的暴露口径**：fan-out 任务与静态边 / `goto` **同为下一轮任务**，但它是**派发任务**（不是边触发源）⇒ B19F1 在**调度层统一暴露**时，MUST 把 fan-out 任务一并纳入（**静态边 + `goto` + fan-out 一起给**）⇒ **MUST NOT** 只暴露静态边一类 | **FR-002** · **FR-020** · SC-007 | ✅ **已接线**：`harness/features/B19F1_TraceSink与current_span.md` 的 **`## 下游承接`** 块内追加一条 |
| **D-7** | **B11F1 → B13F1** | **M1** | **静态中断点与 fan-out 的交互**：`interrupt_before` / `interrupt_after` 挂在**目标节点**上时，fan-out 的 **N 次调用**各自**独立**命中该断点 ⇒ **N 次中断**按 B12F1 裁定 7 的口径**收集并合并抛出**（每个被中断的调用各贡献一条 · **上游同款**）⇒ **MUST NOT** 让 N 次调用**共享**一条中断记录 ⇒ 本 feature **MUST NOT** 实现静态断点 | **FR-009** · **FR-010** · **FR-020** · SC-011 | ✅ **已接线**：`harness/features/B13F1_静态中断点与递归上限.md`（该文件**既无 §2.1、也无 `## 下游承接` 块** ⇒ **新建 `## 下游承接` 块**并追加一条） |
| **D-6** | **B11F1 → B6F1** | **M2** | **构建器层**：`add_node` / `add_conditional_edges` MUST 接受「返回 `Send` / `list[Send]`」的节点函数与条件边函数（**透传** ⇒ 零代码改动）⇒ **MUST NOT** 在构建层另行拒绝「返回 `Send` 列表」的节点函数 | **FR-001** · **裁定 12** · SC-002 | ✅ **已接线**：`harness/features/B6F1_StateGraph构建器.md` **§2.1** 追加一条 |
| **D-8** | **B11F1 → B15F1** | **M3** | **`task_id` 与中断现场**：B11F1 允许同一节点在一轮内被 N 次调用 ⇒ B15F1 的 `SqliteSaver` / 状态历史 MUST 接受 **F-13 约定的持久化 `task_id`**（标准任务 = 节点名；fan-out 任务 = `f"{节点名}:{TaskId}"`），且 `.pending_writes` MUST 能把 N 个同节点任务的中断记录区分开 ⇒ **MUST NOT** 继续假设「一轮一个节点一个任务」 | **FR-009** · **FR-010** · SC-011 / SC-022 | ✅ **已接线**：`harness/features/B15F1_SqliteSaver与状态历史.md`（该文件**既无 §2.1、也无 `## 下游承接` 块** ⇒ **新建 `## 下游承接` 块**并追加一条） |

---

## Clarifications

### Session 2026-11-14（澄清轮 · **发起者提示词初稿已拍板** · 本 spec 落成裁定）

> **背景**：B11F1 的提示词初稿（`harness/features/B11F1_Send动态fan-out.md`）**已把大部分决策写死**
> （`Send` 的落点同族 · 不需要「命令列表」形态 · fan-out 的三项验收判据 A1–A3），
> 但**仍有四处「会外溢到用户代码」的接口决策**在提示词里被**显式点名**为「spec 阶段必须写死」：
> ① **入参形态**（§10 风险提示）；② **「`Send` 的目标节点不存在」时的行为**（FR-005）；
> ③ **「普通边与 `Send` 混合」时的调度语义**（FR-006）；④ **载体的落点**（§2.1 承接条款的推论）。
> ⇒ 本节把这四条**逐条拍板**（裁定 1–14）⇒ **plan 阶段不得再翻**。

- **Q1（入参形态 · §10 风险提示）**：`Send` 的自定义入参是「**替代**目标节点的完整状态」，
  还是「与完整状态**合并**」？
  → **替代**（arg **逐字**作为目标节点的入参 · **不**与状态合并 · **不**按订阅集过滤）——
  **上游同款**（实测 **E-03 / E-04**：目标节点只看到 arg 的 key）。
  ⇒ 落点：**裁定 3** · FR-003 · SC-006。
- **Q2（目标节点不存在）**：静默丢弃（上游同款）还是显式失败？
  → **显式失败**（`ValueError` · 消息**点名**目标节点名）⇒ **比上游更严**。
  ⇒ 落点：**裁定 7** · FR-007 · SC-003。
- **Q3（普通边与 `Send` 混合）**：同一 super-step 内既有静态边触发又有 `Send` 任务 ⇒ 怎么算？
  → **同一对（产生节点, 目标节点）在一轮内至多触发一次 · `Send` 胜出**（用自定义入参调用）；
  **其它**目标照常**叠加**（B9F1 裁定 3 同族）。
  ⇒ 落点：**裁定 5** · FR-006 · SC-005。
- **Q4（载体）**：fan-out 由「`Command.goto` 里装 `Send`」承载，还是由「节点 / 条件边**直接返回** `Send`」承载？
  → ~~**后者**（节点 / 条件边**直接返回** `Send` / `list[Send]`）⇒ 前者**显式失败**。~~
  ⚠️ **已被澄清轮第 2 次的 Q1 拍板**（**B**）**取代** ⇒ 载体改为**双载体**（见下）⇒ 本条**留痕**以保持
  历史可追溯（**不删除** · 只标注取代关系）。
  ⇒ 理由（**已被取代**）：**L1 的 `Command.goto` 注解无法引用 `Send`**（`Send` 属 L2 · L1 MUST NOT
  import L2 · ARCH-1）⇒ 支持前者会造成「**协议层无法表达 · 运行期却能跑**」的**协议 / 运行时分歧**
  （B9F1 裁定 21 的反面）。
  ⇒ 落点：**裁定 1**（已按澄清轮第 2 次改写）· FR-001 · SC-002。

### Session 2026-11-14（澄清轮 · **第 2 次** · 发起者拍板）

> **背景**：澄清轮第 1 次把「载体」定为「节点直接返回 `Send`」⇒ 其**代价**是 freegraph **无法**
> 在一次返回里「既派发又写入」⇒ 而上游 1.2.11 **能**（`Command(goto=[Send…], update={…])`）⇒
> ⇒ 第 2 轮请发起者拍板 —— **Q1** = 上游有答案、但 freegraph 的分层约束挡住了照抄（唯一一处）
> · **Q2** = 上游**有确定答案**（`apply_writes` 按任务路径排序 ⇒ **照抄**；**2026-11-14 复核更正**
> 原「上游竞态」描述不成立）· **Q3** = 上游**无**失败消息可抄（warning + 忽略 ⇒ **必须自研区 ③**）
> · **Q4** = **2026-11-14 三件套分析轮**发现 spec 的一处**留白**（归并顺序对「标准触发任务」未定义；
> **复核更正**为「标准触发任务全部在前」）
> ⇒ ⇒ **本会话共 4 问**，全部闭合。

- **Q1**：用 `Send` 派发一批任务的那个节点，能否在**同一次返回里顺便写入状态**（比如记录「本次派发了 3 个任务」）？
  → **A：B（能 · 照抄上游）** —— 把 `Send` 提到**契约层（L1）** ⇒ 允许
  `Command(goto=[Send(...), ...], update={...})` ⇒ 与上游 `langgraph 1.2.11` **逐字同款**。
  ⇒ **上游自查（收窄纪律 · 先查上游）**：上游**有答案** ⇒ 照抄 ⇒ 上游实测 **E-08**：
  `Command(goto=[Send("worker", {"n": 1}), Send("worker", {"n": 2})], update={"messages": ["from-fan"]})`
  ⇒ 产出 `{'messages': ['from-fan', 'w1', 'w2']}` ⇒ **派发与写入同时生效**（上游 `graph/state.py:1749-1775`
  的 `_control_branch` · `Send` → `TASKS` 写 `:1750-1751` · `goto` 里的 `Send` → `:1768-1770`）。
  ⇒ **连带决策（同一决策的必然推论 · 非新增提问）**：`Send` 的**类型定义**归 **L1**
  （`freegraph/contracts/types.py` · 与 `Command` **同模块** ⇒ 与上游同款）⇒ 其**运行期语义**仍归 **L2**
  （B11F1）⇒ ⇒ **修订立项书 §5.1 的分层裁定**（`Send` 从 L2 归 L1）⇒ ⇒ **破 L1 冻结面**
  （`Command.goto` 的注解 · `contracts.__all__` **20 → 21** · G7 冻结断言）⇒ 走 v1.8.0
  「破冻结面的三条」（回溯修订 **F-1…F-14** + 对照表 **P-04 / P-11 / P-12** + **发起者追认**）。
  ⇒ **连带消解两条偏离登记**：**X-2**（载体 DIFF）与 **X-4**（类型落位 DIFF）⇒ 相应分叉**不再存在**
  ⇒ 编号**留空**（保持历史引用可追溯）。
  ⇒ 落点：**裁定 1**（双载体）· **裁定 5**（按载体分列）· **裁定 11**（类型落位 = L1）·
  **裁定 14**（派发 + 写入同款）· **FR-001 / FR-005 / FR-012 / FR-014** ·
  **P-04 / P-11 / P-12** · **D-36 / D-37** · 回溯修订清单 **F-1…F-14** · SC-002 / SC-008 / SC-012 / SC-014 / SC-015。
- **Q2**：一次 fan-out 里，同一个目标节点被调用多次时，这几次调用的写入按什么顺序合并进归约通道？
  → **A：按上游任务序**（拍板 **A** 的语义不变：**载荷里的 `Send` 顺序**先归约）——
  **2026-11-14 复核更正**：上游**不是**按完成时刻竞态；`langgraph/pregel/_algo.py:253-256`
  逐字「**sort tasks on path, to ensure deterministic order for update application**」⇒
  写入顺序**确定**：**标准触发任务（PULL）先按目标节点名序**；**fan-out 任务（PUSH）再按
  产生者任务序 · 载荷内 `Send` 序号**（PUSH 的 `idx` 顺序 = 前一超步 `TASKS` 的写入顺序
  = 产生者任务序 + 载荷内 `Send` 序号）⇒ ⇒ **照抄上游**（原则 XI ①），**不是**自研区 ②。
  ⇒ **上游实测**：**E-11**（两个产生者 + 目标乱序 + 完成顺序颠倒 ⇒ 10 次运行最终值恒为
  `['w1','w2','w3','w4']` = 产生者序 + `Send` 序）。
  ⇒ **落地口径（逐字）**：**（标准触发任务按目标节点名序）→（fan-out 任务按产生者任务序 ·
  载荷内的 `Send` 序号）** · **标准触发任务全部先于 fan-out 任务**（PULL 路径先于 PUSH 路径）。
  ⇒ 落点：**FR-005**（归并顺序逐字写死）· **裁定 6** · **P-13** · SC-008 / SC-009 · Key Entities「归并顺序」。
- **Q3**：当 `Send` 指向一个不存在的节点时，报错信息里应该写些什么？
  → **A：同时点名「产生者节点」与「目标节点」**（如：节点 `'fan'` 的 `Send` 指向了不存在的节点 `'nope'`）
  —— 定位最快。
  ⇒ **上游自查（收窄纪律）**：上游在该场景**只 warning + 忽略**（`pregel/_algo.py:978`）⇒
  **没有失败消息可抄** ⇒ 落在**必须自研区 ③**（上游没有的能力）⇒ ⇒ 消息内容属 freegraph 自研
  ⇒ 请发起者拍板 ⇒ 拍板结果 = **A**。
  ⇒ 落点：**FR-007**（消息 MUST **同时**点名两处）· **裁定 7** · SC-003 · Edge Cases。
- **Q4**（**分析轮补问** · 2026-11-14）：同一个目标节点在同一轮里**既被静态边触发**、**又被 `Send`
  派发**时，这两种调用的写入**谁先归约**？
  → **A：标准触发在前**（标准触发任务没有产生者 ⇒ 它**排在所有 fan-out 调用之前** ——
  **上游 PULL 路径先于 PUSH 路径**）—— 按**推荐项**落定（**经发起者授权**：「授权按推荐项修复上述问题」）
  ⇒ ⇒ **回写进 spec 的 FR-005**（该口径**用户可见** ⇒ MUST 住在 spec 层而非只活在 plan 层）。
  ⇒ **上游自查（2026-11-14 复核更正）**：上游 `apply_writes` 按任务路径排序 ⇒ **PULL（标准触发）
  路径先于 PUSH（fan-out）路径** ⇒ **所有标准触发任务先于所有 fan-out 任务**（不只是同一目标内）
  ⇒ ⇒ 与 Q4 的推荐项**同向且更强** ⇒ **照抄上游**（原则 XI ①），**不是**自研区 ②。
  ⇒ 落点：**FR-005** · **裁定 6** · **P-13** · SC-008 / SC-009 · plan **D-01** · data-model §3.3。
  ⚠️ **本轮**除 Q4 外未新增其它提问 ⇒ 澄清轮第 1 次的 **Q1–Q3**（入参形态 / 目标不存在 / 混合调度）
  **全部保持**。

### Session 2026-12-04（B11F1 载体对齐与 v1.0 runtime/export 补全 · 增量修订）

> **背景**：B11F1 的 2026-11-14 基线早于 B1F1 2026-12-03 的载体对齐；旧 spec 仍写
> 「`Send` frozen / 不可哈希 / 无 `timeout`」「L1 符号面 20 → 21」「子图 / async 属 v2」
> 等口径。本轮按 COMPAT.md 的 B11F1 行（串行第 3 步）与发起者 2026-12-04 的 v1.0 圆满定义
> 做**增量修订**，逐条拍板 5 个决策点（Q1–Q5）。**运行期 fan-out 语义不变**。

- Q: `Send.timeout` 在 B11F1 的运行期应如何处置？ → A: **A（推荐）** B11F1 把 `timeout` **带入 fan-out 任务元数据 / 导出数据**；实际超时执行归 **B29F1（v1 第 18 步）**；B11F1 加「timeout 不被静默丢弃」断言，并把 B29F1 登记为 v1 承接方。
- Q: fan-out 任务与事件的导出数据契约应包含哪些字段、由谁承接落盘与第三方对接？ → A: **A（推荐）** B11F1 增补一个 **fan-out 描述符**（`producer_task_id` / `target` / `send_index` / `timeout` / `arg` 的 JSON-safe 投影），由 **B19F1 / B20F1 / B20F2 / B35F1** 承接落盘与第三方对接；只增字段、不改既有行为。
- Q: `Send.arg` 可以是任意对象，导出到 trace / JSONL / LangFuse 时应采用哪种 JSON-safe 投影策略？ → A: **A（推荐）** **best-effort** 投影（优先 `to_jsonable()` / `dict` / 基本类型；否则 `repr` 兜底），并保留**可替换的内部序列化钩子**；运行期 `arg` 仍**逐字传递**。
- Q: 跨子图 `Send` 与 `Send.node == Command.PARENT` 的缺口应由哪个 feature 承接？ → A: **A（推荐）** B11F1 只登记缺口，**B27F1（v1）**承接跨子图 `Send` / `PARENT`；把「v2」措辞改为「**B27F1（v1）**」。
- Q: B11F1 应承担多少 v1.0 runtime / 导出缺口，其余缺口如何登记 owner？ → A: **A（推荐）** B11F1 只补齐自己的 fan-out 运行期 / 导出；async / 子图 / 节点 timeout / IDE SDK / OTLP 第三方对接分别登记到 **B30F1 / B27F1 / B29F1 / B34F1 / B35F1（均为 v1）**，并逐条写明 owner 与验收判据。

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 同一个节点被多次调用，每次拿到不同的任务（Priority: P1）

作为用户，我有一个 `worker` 节点要处理 2 个不同的任务，我希望它**被调用两次**，
每次拿到**自己的**任务参数（而不是「同一份状态跑两遍」）。

**Why this priority**: 这是本 feature 的**全部存在理由**（立项书 §5.2 B11F1 行的小目标逐字：
「map-reduce 模式可运行」）—— 没有它，`Send` 只是一个数据类型。

**Independent Test**: 一个节点返回 `[Send("worker", {"n": 1}), Send("worker", {"n": 2})]`
⇒ 断言 ① `worker` 的副作用计数 == **2**；② 两次收到的入参**分别逐字等于** `{"n": 1}` 与 `{"n": 2}`。

**Acceptance Scenarios**:

1. **Given** 一个节点返回两个指向同一目标的 `Send`（各自的 arg 不同），
   **When** 执行该图，**Then** 目标节点**被调用两次**，两次的入参**分别逐字等于**各自的 arg。
2. **Given** 一个节点返回两个指向**不同**目标的 `Send`，
   **When** 执行该图，**Then** 两个目标**各被调用一次**，各自拿到自己的 arg。
3. **Given** 一个节点返回**单个** `Send`（非列表），
   **When** 执行该图，**Then** 目标节点**被调用一次**（与返回单元素列表**同款**）。

---

### User Story 2 - fan-out 的产出按归约器汇合（Priority: P2）

作为用户，多个 worker 的产出应当**按归约器汇合到同一状态 key**，
从而得到汇总结果 —— 而且汇合的**顺序是确定的**（同一份图跑两次，结果必须逐项相等）。

**Why this priority**: 提示词 **§5 SC-002** 与 **§6 A2** 的逐字要求；且「顺序不确定」会让
map-reduce 的结果**不可复现** ⇒ 下游 freechain 无法对结果做断言。

**Independent Test**: 两个 worker 各写一条消息到同一个**归约型**通道 ⇒ 断言最终值
== 两次产出的**归约结果**；同一份规格重复跑 **≥ 3** 次 ⇒ 结果**逐项相等**。

**Acceptance Scenarios**:

1. **Given** 两个 `Send` 指向同一目标、目标各写一条消息到同一归约型通道，
   **When** 执行该图，**Then** 汇合通道的最终值 == 两次产出的归约结果（**顺序确定**）。
2. **Given** 同一份图规格，**When** 重复执行 **≥ 3** 次，**Then** 最终状态与执行序列**逐项相等**。

---

### User Story 3 - `Send` 的目标写错了要立刻报错（Priority: P3）

作为用户，如果我把 `Send` 的目标节点名**写错了**，我希望**立刻得到明确的报错**，
而不是「这次 fan-out 被悄悄丢掉、结果少了一半」。

**Why this priority**: 上游对「`Send` 目标不存在」是 **warning + 忽略**
（实测：`Ignoring unknown node name nope in pending sends`）⇒ freegraph 的红线是
「**显式失败优于静默**」⇒ 这条故事把上游的静默改成**可判定**。

**Independent Test**: 让一个节点返回 `Send("no-such-node", {...})` ⇒ 断言**显式失败**，
且异常消息**点名** `"no-such-node"`。

**Acceptance Scenarios**:

1. **Given** 一个节点返回 `Send("no-such-node", {...})`，**When** 执行该图，
   **Then** 系统**显式失败**，异常消息**点名**该目标节点名，**MUST NOT** 静默丢弃该 `Send`。
2. **Given** 一个节点返回 `Send(Command.PARENT, {...})`（目标 = 保留名），
   **When** 执行该图，**Then** 系统**显式失败**（`NotImplementedError` · 点名 `__parent__`
   与「跨子图 `Send` 归 **B27F1（v1）** · 当前未实现」）⇒ 与「名字写错了」（`ValueError`）**可区分**。

---

### User Story 4 - 没有 `Send` 时行为一字不变（Priority: P4）

作为用户，普通静态边的执行行为 MUST 与引入 `Send` 之前**完全一致** —— 我已有的图不该被影响。

**Why this priority**: 提示词 **§3 P3** / **§5 SC-003** 的逐字要求；且 `Send` 是「**新增**的
返回形态」⇒ 若它污染了既有路径，既有断言会偶发红。

**Independent Test**: 静态边用例**全量回归**（既有测试套件零改动通过）⇒ 断言通过率 == **100%**。

**Acceptance Scenarios**:

1. **Given** 一张只用静态边的图，**When** 执行该图，
   **Then** 行为与引入 `Send` 之前**逐项一致**（既有断言一条不删、零改动通过）。
2. **Given** 一个节点返回普通 `dict`（非 `Send`），**When** 执行该图，
   **Then** 其写入路径与归约行为**一字不变**。

---

### User Story 5 - fan-out 与普通边混在一张图里也能判清（Priority: P5）

作为用户，一张图里可能**既有**静态边触发、**又有** `Send` 任务；
我希望「谁被调用了几次、每次拿到什么」**说得清**，而不是含糊。

**Why this priority**: 提示词 **FR-006** 逐字要求「明确『普通边与 `Send` 混合』时的调度语义
⇒ 并在 spec 中写死」；且这是最容易实现走偏的一处（叠加 vs 取代）。

**Independent Test**: 同一节点既有静态边（指向**另一个**目标）、又返回指向第三个目标的 `Send`
⇒ 断言 ① 两个目标**都被调用**；② 同一个目标**不会**既被标准入参调用、又被 `Send` 调用。

**Acceptance Scenarios**:

1. **Given** 节点 X 既有静态边 X→Y、又返回 `Send("Z", ...)`，
   **When** 执行该图，**Then** **Y 与 Z 都被调用**（叠加）。
2. **Given** 节点 X 既有静态边 X→Z、又返回 `Send("Z", ...)`，
   **When** 执行该图，**Then** **Z 只被 `Send` 调用**（标准入参的那次**不发生**）
   ⇒ 总调用次数 == `Send` 的条数。

---

### User Story 6 - 一次返回里既派发又写入（Priority: P6）

作为用户，我希望派发任务的那个节点在**同一次返回**里**顺便写一点状态**
（比如记录「本次派发了 3 个任务」），而不是被迫拆成两个节点。

**Why this priority**: 上游 1.2.11 的 `Command` 允许 `goto` 与 `update` **同时**生效
（实测 **E-08**）⇒ 澄清轮第 2 次（发起者拍板 **B**）要求**照抄上游** ⇒ 缺了它，
freegraph 的 map-reduce 写法与上游**能力不对等**（用户在 freechain 里照搬上游写法会撞墙）。

**Independent Test**: 一个节点返回
`Command(goto=[Send("worker", {"n": 1}), Send("worker", {"n": 2})], update={"messages": ["from-fan"]})`
⇒ 断言 ① 最终状态**含** `"from-fan"`；② `worker` **被调用两次**（各自入参正确）⇒ **两条断言同时成立**。

**Acceptance Scenarios**:

1. **Given** 一个节点返回「`goto` 里放两个 `Send` + `update` 写一条消息」，
   **When** 执行该图，**Then** 该消息出现在最终状态里，**且** `worker` 被调用两次
   （两条断言**同时**成立 —— 写入不吞派发、派发不吞写入）。
2. **Given** 一个节点返回 `Command(goto="worker")`（纯跳转 · **不含** `Send`），
   **When** 执行该图，**Then** 行为与引入 `Send` 之前**逐字一致**
   （既有 `goto` 语义**不受影响** · B9F1 的回归不破）。

---

### Edge Cases

- **节点返回 `Send`（单个）** ⇒ 产生 **1** 个 fan-out 任务（与单元素列表**同款**）。
- **节点返回 `list[Send]` / `tuple[Send, ...]`** ⇒ 产生 **N** 个 fan-out 任务（**保序**）。
- **节点返回空列表 `[]`** ⇒ **显式失败**（内置 `TypeError` · 与 B9F1 的 **V-9** 同款
  ⇒ 空列表的语义**无歧义**：不可能既「空命令列表」又「空 fan-out 载荷」）。
- **节点返回混合列表**（`Send` 与 `dict` / `Command` 混装）⇒ **显式失败**（内置 `TypeError`）。
- **命令列表里混入 `Send`**（`[Send(...), Command(...)]`）⇒ **显式失败**（内置 `TypeError` ·
  B9F1 **V-10** 同族）⇒ 「命令列表」与「fan-out 载荷」**两种列表语义不得混谈**。
- **`Command(goto=Send(...))` / `Command(goto=[Send(...)])`** ⇒ **支持**（上游同款 · 澄清轮第 2 次
  Q1 拍板 **B**）⇒ `goto` 槽位里的每个 `Send` 各自成为**一个 fan-out 任务**（下一轮 · arg 逐字）。
  ⚠️ **`goto` 槽位可**混装**节点名与 `Send`**（`Command(goto=["a", Send("b", {...})])`）
  ⇒ **上游同款**（上游 `graph/state.py:1768-1774` 逐个元素分派：节点名 → 分支写 · `Send` → `TASKS` 写）
  ⇒ **MUST NOT** 把整个序列当同一种东西处理。
  ⚠️ **`Command(goto=Send(...), update={...})`** ⇒ **派发与写入同时生效**（上游同款 · 实测 **E-08**）
  ⇒ 写入归**产生节点**名下（B9F1 裁定 16）· 派发任务在**下一轮**执行。
- **`Command.goto` 里出现非法元素**（非 `str` / 非 `Send`）⇒ **显式失败**（内置 `TypeError` ·
  B9F1 **V-12** 同族）。
- **`Send` 的 `node` 不是 `str`** ⇒ **显式失败**（内置 `TypeError`）。
- **失败消息的形态** ⇒ 目标不存在时 MUST **同时点名产生者节点与目标节点**
  （澄清轮第 2 次 Q3 拍板 **A**）⇒ 其余 `Send` 相关的失败（保留名 / 哨兵 / 形态非法）
  MUST **点名出错的槽位与取值**（原则 VIII 术语纪律）。
- **`Send` 的 `node` 是空串** ⇒ **显式失败**（内置 `ValueError`）。
- **`Send` 的 `node` 是 `Command.PARENT`（`"__parent__"`）** ⇒ **显式失败**
  （`NotImplementedError` · 点名 `__parent__` 与「跨子图 `Send` 归 **B27F1（v1）** · 当前未实现」·
  与 B9F1 裁定 7 **同款**；**MUST NOT** 再写「v2」）。
- **`Send` 的 `node` 是 `START`（`"__start__"`）/ `END`（`"__end__"`）** ⇒ **显式失败**
  （内置 `ValueError` · 两者**都不是**可被调用的节点）。
- **`Send` 的 `arg` 是任意对象（含 `None`）** ⇒ **不校验**（**逐字**传给目标节点）⇒
  目标节点**自己**负责解释。
- **fan-out 目标节点**在下一轮**同时**被别的节点静态触发 ⇒ **叠加**（标准入参那一次**照常发生**）。
- **fan-out 目标节点**就是**产生者自己**（自投）⇒ 允许（下一轮以 arg 再跑一次）⇒
  由 `run_super_steps` 的 **`max_steps`** 兜底（**公开 `recursion_limit` 归 B13F1**；本 feature 的用例 MUST 显式传小 `max_steps` 或构造终止图，MUST NOT 依赖「无限跑」）。
- **同一份载荷里 `Send` 重复指向同一目标、arg 相同** ⇒ **N 次独立调用**（**MUST NOT** 去重）。
- **fan-out 轮里某个调用抛异常** ⇒ 异常**原对象**向上抛出 · **整轮不合并**（B7F1 的整轮原子性）。
- **fan-out 轮里某个调用中断** ⇒ 中断按 **B12F1** 的口径**收集并合并抛出**；⚠️ **同一节点被 N 次调用**时，
  每次调用的**任务级现场 MUST 相互独立**（中断 id / 恢复值**不串扰** · `DR-01` · T027/T034）。
- **产生 `Send` 的节点本轮还有其它写入** ⇒ **载体 A（`Command.goto=Send(...)` + `update=`）支持**
  （上游同款 · 实测 **E-08** · 澄清轮第 2 次 Q1 拍板 **B**）；**载体 B（节点直接返回 `list[Send]`）**
  **不支持**（一个返回值只能是一种形态）⇒ 需要「既 fan-out 又写状态」的用户**MUST** 用载体 A
  （`Command(goto=[Send(...), ...], update={...})`）或拆成两个节点。
- **同一节点在**同一轮**内既被 `Command.goto` 装 `Send` 派发、又有静态边指向同一目标**
  ⇒ **叠加**（上游同款 · 实测 **E-02** · 目标被调用 **2** 次：一次标准入参 · 一次自定义）
  ⇒ 与**载体 B** 的口径**不同**（载体 B 是「`Send` 胜出」）⇒ 详见 **裁定 5** 的**按载体分列表**。
- **上一轮产生过 `Send`、本轮不再产生** ⇒ 旧的 fan-out **不残留**（下一轮不再有那些任务）。
- **fan-out 目标同时是「多源屏障组（B7F4）」的目标** ⇒ **屏障组不抑制**（屏障语义优先）⇒
  该目标的标准入参那次**照常发生**（**MUST NOT** 因 `Send` 拆掉屏障）⇒ 见 FR-006 / SC-005 的例外。
- **上游缺席**（差分场景）⇒ 差分用例 **skip**（沿用 B5F2 的「缺席即 skip」纪律）。

---

## Upstream Parity *(mandatory — 宪法 v1.9.0 原则 XI「上游优先」)*

> **2026-12-04 增量标注**：P-01 / P-02 已在原处改为「历史注记 + 现行口径」；
> **P-15 / P-16** 是 2026-12-04 新增（`Send.timeout` 进入 PUSH 任务 · PUSH 任务路径 /
> `send_index` / `PUSH_TRIGGER` 审计）。旧基线中 P-02 的 `DIFF` 结论**不再现行**。

**Upstream version**: `langgraph` **1.2.11**（取证于 **2026-11-14** ·
核实环境 `/home/ctyun/.local/lib/python3.12/site-packages/langgraph`）

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | `Send` 的**形状**（`node` / `arg` / `timeout` 三字段 · `timeout` keyword-only） | `langgraph/types.py:704-792`（类定义 `:704` · `__init__` `:757-776` · docstring `:711-718`） | `node` / `arg` / `timeout` 三字段 · 位置构造 `node, arg` + keyword-only `timeout`（**上游同款** · B1F1 2026-12-03） | SAME | 上游 docstring 逐字：「The name of the target node…」/「The state or message to send…」/「Optional timeout policy for this specific pushed task」⇒ 字段语义逐字对应；⚠️ **历史基线**：旧 P-01 只列两字段（2026-11-14），已由 B1F1 取代 |
| P-02 | `Send` 的**可变性 / 哈希性 / `timeout`** | 上游**可变** + **可哈希** + 有 `timeout` · `langgraph/types.py:704-792`（`__hash__` `:778-779` · `__eq__` `:786-792`） | **可变 + 可哈希 + `timeout: TimeoutPolicy \| None`**（**上游同款** · B1F1 2026-12-03）：`hash(send) == hash((node, arg, timeout))`；`arg` 不可哈希 ⇒ `hash` 抛 `TypeError`；`TimeoutPolicy.coerce` 归一 | **SAME** | **X-5 已关闭**（B1F1 2026-12-03 · COMPAT 的 `Send` 行 · B1F1 FR-101 / FR-107）⇒ 旧 `DIFF` 仅作历史注记；B1F1 对应位置 = `specs/b1f1-contracts-core/spec.md` 的 `## 2026-12-03 B1F1 载体对齐（增量）` §A Q3 / §B FR-101，代码 `src/freegraph/contracts/types.py:136-174` |
| P-03 | `Send` 的**落点** = 下一轮执行 | `langgraph/pregel/_algo.py:962-965`（逐字注释「SEND tasks, executed in superstep n+1」· `PUSH` 任务在 `:986` 起用 `PUSH_TRIGGER`） | fan-out 任务在**下一轮**执行（与 `goto` 同族） | SAME | 与 B9F1 裁定 1（`goto` 落**下一轮**）同族；fan-out 是派发任务、不作为边触发源 ⇒ 且满足 H-1「落点 MUST 同族」 |
| P-04 | `Send` 的**载体（上游形态）** | 上游把 `Send` 装在 **`Command.goto`** 里 · `langgraph/graph/state.py:1749-1775`（`_control_branch`：`Send` → `TASKS` 写 `:1750-1751` · `goto` 里的 `Send` → `:1768-1770`）· 写装配 `langgraph/pregel/_write.py:172-192`（`:178-179`）· `Command.goto` 的注解 = `Send \| Sequence[Send \| N] \| N`（`langgraph/types.py:824`） | **照抄**：`Command.goto` **可装 `Send`**（单个 / 序列 / 与节点名**混装**）⇒ 解析规则与上游**逐字同款** | SAME | **澄清轮第 2 次 Q1 拍板 B**（发起者）⇒ 上游有答案 ⇒ 照抄（原则 XI）⇒ 原「载体 DIFF」的偏离（**X-2**）**已消解** ⇒ ⚠️ freegraph **额外**支持「节点直接返回 `list[Send]`」（上游**无**该形态 ⇒ 见 **P-09**） |
| P-05 | **入参形态**（自定义 arg 是否替代完整状态） | 上游：**替代**（不合并）· 实测 **E-03**（arg = 完整状态 ⇒ 目标只看到 arg 的 key）· 实测 **E-04**（arg = `{"n": 1}` ⇒ 目标只看到 `["n"]`） | **替代**（arg **逐字**作为入参 · 不合并 · 不按订阅过滤） | SAME | 上游同款 ⇒ 提示词 §10 风险项在此**写死** |
| P-06 | **多次调用**（同一目标被多次调用） | 实测 **E-01**：两个 `Send` 指向同一目标 ⇒ 目标**被调用两次**，各自拿到自己的 arg | 同款（**N 次独立调用**） | SAME | map-reduce 的核心语义 |
| P-07 | **目标节点不存在** | 上游：**warning + 忽略** · `langgraph/pregel/_algo.py:978`（逐字「Ignoring unknown node name {packet.node} in pending sends」）· 实测 **E-05**（流程照跑完 · 目标没跑） | **显式失败**（`ValueError` · 点名目标） | **STRICTER** | 原则 XI ②（上游自身的「静默忽略」⇒ 保留**更严格**的口径）· 提示词 **A3** 逐字要求「不静默丢弃该 `Send`」 |
| P-08 | **fan-out 任务的并发** | 实测 **E-06**：两个 `Send` ⇒ 同轮**并发**（各 sleep 0.3s ⇒ 总耗时 0.308s） | 同轮并发（复用 B12F1 的并发器与上限） | SAME | 上游同款 |
| P-09 | **节点直接返回 `list[Send]`** | 上游**不支持**（实测 **E-07**：抛 `InvalidUpdateError("Expected dict, got [Send(...), Send(...)]")` · `langgraph/graph/state.py:1488-1492`） | **支持**（本 feature 的交付形态 · 载体 B） | DIFF | **自研区 ③**（上游无该形态）· 理由 = **验收契约优先**（原则 III）：`harness/demo/graph_core.py` 的 **C18** 用例逐字采用该形态 ⇒ **偏离登记 X-6** |
| P-10 | **静态边 + `Send` 指向同一目标**（**载体 A**） | 上游（`Command(goto=Send)` + 静态边 ⇒ **两者都跑**）· 实测 **E-02**：worker 被调用 **2** 次（一次标准入参 · 一次自定义） | **叠加**（与上游**逐字同款** · 目标被调用 **2** 次：标准入参 + 自定义） | SAME | **澄清轮第 2 次 Q1 拍板 B** ⇒ 上游有答案 ⇒ 照抄 ⇒ 载体 A 的这一角落**无分叉** ⇒ ⚠️ **载体 B** 的同一角落口径**不同**（`Send` 胜出）⇒ 见 **P-10b** · 裁定 5 的**按载体分列表** |
| P-10b | **静态边 + `Send` 指向同一目标**（**载体 B** · 节点直接返回 `list[Send]`） | 上游**无此形态**（节点返回 `list[Send]` ⇒ 上游抛错 · 见 **P-09**）⇒ **无上游同场景** | **同一对（产生者, 目标）的标准触发在一轮内至多一次 · `Send` 胜出** ⇒ 该目标**只**被 `Send` 调用（**N** 次 · 全部自定义入参） | DIFF | **自研区 ③**（上游无该形态）· 由**验收脚本**判定（C18 用例的 `worker` 以 `state['n']` 取值 ⇒ 标准入参那一次会失败 ⇒ **必须**被取代）⇒ **偏离登记 X-3** |
| P-11 | `Send` 的**类型落位** | 上游与 `Command` **同模块**（`langgraph/types.py`）⇒ 运行期可对具体类做类型判定 | **照抄**：与 `Command` **同模块**（`freegraph/contracts/types.py` · L1）⇒ 运行期语义仍归 L2 | SAME | **澄清轮第 2 次 Q1 拍板 B** ⇒ 上游有答案 ⇒ 照抄（原则 XI）⇒ 原「落位 DIFF」的偏离（**X-4**）**已消解** ⇒ ⚠️ 连带**修订立项书 §5.1 的分层裁定**（`Send` 从 L2 归 L1）· 破 L1 冻结面 ⇒ 回溯修订 **F-5…F-8** + **发起者追认** |
| P-12 | **一次返回里「既派发又写入」** | 上游：**能**（`Command(goto=[Send…], update={…})` · 实测 **E-08** ⇒ 产出 `{'messages': ['from-fan', 'w1', 'w2']}` ⇒ 派发与写入**同时生效**） | **能**（载体 A · 与上游**逐字同款** · 写入归产生节点名下 · 派发在下一轮） | SAME | **澄清轮第 2 次 Q1 拍板 B** ⇒ 上游有答案 ⇒ 照抄 ⇒ 至此 freegraph 的 map-reduce 写法与上游**同款** |
| P-13 | **写入归并顺序**（fan-out 的多次写入按什么顺序进入归约通道） | 上游**确定**：`langgraph/pregel/_algo.py:253-256` 逐字「sort tasks on path, to ensure deterministic order for update application」⇒ **标准触发任务（PULL）先按目标节点名序** · **fan-out 任务（PUSH）再按 `TASKS` 序号（= 产生者任务序 + 载荷内 `Send` 序号）** · 实测 **E-11** | **照抄**：**标准触发任务按目标节点名序 → fan-out 任务按产生者任务序 · 载荷内 `Send` 序号** · 标准任务全部在前 | SAME | 原则 XI ①（上游有确定答案 ⇒ 照抄）· **2026-11-14 复核更正**：原稿「上游按完成时刻竞态」不成立 |
| P-14 | **fan-out 任务的任务标识 / 中断现场** | 上游每个 PUSH 任务有**独立的任务路径 / task id**（`pregel/_algo.py:962-986`）⇒ freegraph 照抄「按任务区分」：标准任务 `task_id` = 节点名 · fan-out 任务 `task_id` = `f"{节点名}:{TaskId}"`；任务级中断现场按任务标识隔离 | 上游**有**「按任务区分」⇒ freegraph 原先的「一轮一个节点一个任务」是**缺项** ⇒ **F-13** 补齐 | SAME（行为面） | 原则 XI ①（上游有同款 ⇒ 照抄行为面；标识字符串不对外可见，形态差异不影响行为）· **B10F1 契约按 F-13 拆分** |
| P-15 | **`Send.timeout` 进入 PUSH 任务** | **上游实测 E-12**：上游把 `Send.timeout` 带进 PUSH 任务的可执行任务：`pregel/_algo.py:1104` 逐字 `timeout=packet.timeout if packet.timeout is not None else proc.timeout`（缺省回退**节点策略**）；`pregel/_algo.py:1460` 重建 `Send` 时保留 `timeout`；`types.py:711-718` 的 docstring 逐字「If omitted, the target node's timeout policy is used」 | B11F1 **把 `timeout` 带入 fan-out 任务元数据 / 导出描述符**（`null` = 未提供，显式保留）；**实际超时计时 / 取消执行归 B29F1（v1）** | **SAME（数据面）/ GAP-1（执行面）** | 上游有同款「携带」⇒ 照抄数据面（原则 XI ①）；执行面是 v1 缺口，owner = B29F1 ⇒ 由 **FR-032 GAP-1** 登记（**不是 X 类偏离**，不新增破冻面追认）；⚠️ 旧基线「fan-out 任务不携带 timeout」不再现行 |
| P-16 | **PUSH 任务的路径 / `send_index` / `PUSH_TRIGGER`** | **上游实测 E-13**：上游 PUSH 任务路径 = `(PUSH, parent task path, idx, id of parent task, Call)`（`pregel/_algo.py:802-803`）；函数式 API 的 `prepare_push_task` 用 `(PUSH, idx)`（`pregel/_algo.py:962-965`）；`PUSH_TRIGGER` 定义于 `:516`、装配于 `:986`；`TASKS` 为 `Topic(Send, accumulate=False)`（`pregel/main.py:809`） | freegraph **不引入** `TASKS` 通道 / `PUSH_TRIGGER`（**结构差异 · 非行为偏离**，已在 `contracts/upstream-parity.md` §5 登记）；但**数据面**必须保留 `producer_task_id` + `send_index`（来源 = 产生者 `task_key` + 载荷内 0 起序号）⇒ 与上游的 `parent task path` + `idx` **可一一对应** | **SAME（数据面）· 结构差异（非行为偏离：无 `TASKS` / `PUSH_TRIGGER`）** | 数据面照抄上游语义（产生者任务 + 序号）；结构差异不影响可观察行为（P-03 / P-13 / P-14 已覆盖），**不构成偏离登记** |

### 差分场景组 *(mandatory)*

> **编号沿用全局序列**：**B12F1 = D-01…D-15** · **B7F4 = D-16…D-28** ·
> **本 feature 历史 = D-29…D-37** · **B13F1 = D-38…D-49**（已交付，**不得重编号**）·
> 其余 feature 已占至 **D-144** ⇒ ⇒ **2026-12-04 delta 从 D-145 续编**（**D-145…D-147**）⇒
> **MUST NOT** 复用既有编号（同一 `tests/differential/parity_probe.py` 内的场景名会失去唯一性）。
> ⚠️ **2026-12-04 修复**：delta 原稿曾用 **D-38…D-40**，与 B13F1 的 `D-38…D-49` **重号**；现改为
> **D-145…D-147**（当前最大 D-144 之后），B13F1 的编号**一字不动**。

| # | 场景 | 断言（节点序列 / 最终状态 / 失败与否） | 判词 |
|---|---|---|---|
| D-29 | **fan-out 到同一目标两次 · 各自不同入参** | 目标被执行 **2** 次 · 两次的入参**分别逐字等于**各自的 arg · 汇合通道的归约结果**逐项相等** | SAME |
| D-30 | **`Send` 的 arg = 完整状态** | 目标节点看到的入参 **只有 arg 的 key**（**不**与图状态合并） | SAME |
| D-31 | **fan-out 产出的写入按归约器汇合** | 两侧的汇合通道最终值**逐字相等**，且**顺序逐项相等**（上游 `apply_writes` 按任务路径排序 ⇒ 确定性 · 实测 **E-11**） | SAME |
| D-32 | **`Send` 的目标节点不存在** | 上游侧：流程**照跑完** · 目标**没跑**（warning + 忽略）· freegraph 侧：**抛错**（消息点名目标）⇒ **MUST NOT** 逐字比对两侧 ⇒ 拆成「上游侧断言不抛错」+「freegraph 侧断言抛错且消息点名目标」 | **STRICTER** |
| D-33 | **静态边 + `Send` 指向同一目标（载体 A · `Command.goto` 装 `Send`）** | 两侧的目标节点**都被调用 2 次**（一次标准入参 · 一次自定义）⇒ 逐字相等 | SAME |
| D-34 | **fan-out 任务的并发性** | 两侧的 N 次调用**重叠发生**（屏障 / 计时断言）⇒ 逐字相等 | SAME |
| D-35 | **节点直接返回 `list[Send]`** | 上游侧：**抛错**（`InvalidUpdateError`）· freegraph 侧：**正常 fan-out** ⇒ 拆成两侧各自的断言 | **DIFF** |
| D-36 | **一次返回里「既派发又写入」（载体 A · `Command(goto=[Send…], update={…})`）** | 两侧的最终状态**逐字相等**（写入生效 **且** 两次 fan-out 调用生效） | SAME |
| D-37 | **静态边 + `Send` 指向同一目标（载体 B · 节点直接返回 `list[Send]`）** | 上游侧：**无此形态**（抛错）· freegraph 侧：目标被调用 **N** 次（**全部**自定义入参 · **无**标准入参那次）⇒ 拆成两侧各自的断言 | **DIFF** |
| D-145 | **`Send(timeout=1.5)` 的 fan-out 任务携带（2026-12-04 delta）** | freegraph：任务元数据 / 描述符的 `timeout` **逐字段等于** `TimeoutPolicy(run_timeout=1.5)`；上游：`packet.timeout` 进入 PUSH 任务（`pregel/_algo.py:1104`）⇒ 两侧**数据面**逐字相等 | **SAME（数据面）**· 执行面归 **B29F1** |
| D-146 | **`producer_task_id` / `send_index` 与上游 `parent task path` + `idx`（2026-12-04 delta）** | freegraph：标准产生者 = 节点名；fan-out 产生者 = `f"{节点名}:{TaskId}"`；`send_index` 只计 `Send` 元素；上游：`(PUSH, parent task path, idx, …)` ⇒ 可一一对应 | **SAME（数据面）** |
| D-147 | **非 JSON / 循环引用 `arg` 的导出（2026-12-04 delta）** | freegraph：导出描述符**成功**（`repr` 兜底），运行期 `arg` 仍逐字；上游：**无**「导出描述符」等价物 ⇒ **MUST NOT** 逐字比对 | **DIFF（自研区 ③：描述符导出）** |

> ⚠️ **D-145…D-147 的编号纪律**：B13F1 已使用 **D-38…D-49**；B6F1 / B7F2 / B7F3 / B8F1 / B8F2 / B8F3
> 已使用 **D-50…D-144** ⇒ 本 feature delta **MUST** 使用 **D-145…D-147**；**MUST NOT** 改回 D-38…D-40。

⇒ **落点**：`tests/differential/parity_probe.py` ⇒ **CI 的 Linux 全量档真跑**
（上游缺席即 skip · 沿用 B5F2 的「缺席即 skip」纪律）。

### 偏离登记 *(仅限三类 · 其余一律照抄)*

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| X-1 | **更严的失败信号** | P-07 · `Send` 目标不存在 ⇒ 上游 **warning + 忽略** · freegraph **显式失败** | 原则 XI ②（上游自身的静默忽略 ⇒ 更严）· 提示词 **§6 A3** 逐字要求「不静默丢弃该 `Send`」 | 追认文字落 `harness/verification/B11F1/manual-verification.md` |
| X-3 | **自研区 ③（上游没有的能力）** | P-10b · 静态边与 `Send` 指向同一目标时的**调用次数口径**（**载体 B**） | 上游**无**「节点直接返回 `list[Send]`」这一形态 ⇒ **无上游同场景** ⇒ 由**验收脚本**判定（C18 用例的 worker 以 `state['n']` 取值 ⇒ 标准入参那次**必须**被取代）⇒ ⚠️ **载体 A 的同一角落照抄上游（叠加）⇒ 无分叉**（见 **P-10**） | 追认文字落 `harness/verification/B11F1/manual-verification.md` |
| X-5 | **自研区 ③（结构差异）** | P-02 · `Send` 的**可变性 / 哈希性 / `timeout`** | ⚠️ **已关闭（2026-12-03 · B1F1）**：`Send` 已改为可变 + 可哈希 + `timeout`；`TimeoutPolicy` 已公开。旧口径「归上游对齐批次 P3-8 · 不属本 feature」仅作**历史注记** | 承接方 = **B1F1 2026-12-03**（已交付）；B11F1 只承接运行期 / 导出 |
| X-6 | **自研区 ③（上游没有的能力）** | P-09 · **节点直接返回 `list[Send]`** 这一形态（**载体 B**） | 验收契约优先（原则 III）· `harness/demo/graph_core.py` 的 C18 用例逐字采用该形态 ⇒ freegraph 必须支持（上游不支持 ⇒ 上游侧抛错） | 追认文字落 `harness/verification/B11F1/manual-verification.md` |

> ⚠️ **编号留空（保持历史引用可追溯）**：**X-2**（载体 DIFF）与 **X-4**（类型落位 DIFF）**已于
> 2026-11-14 澄清轮第 2 次（发起者拍板 **B**）消解** ⇒ 相应分叉**不再存在** ⇒ 两行**已删除**
> （宪法 v1.12.0：偏离登记的每一条 MUST 有对照表的**对应行** ⇒ 分叉消失 ⇒ 两表**同步**删行）。
> ⇒ 引用过 **X-2 / X-4** 的旧文本已在同轮**改写**为对应的新口径（**P-04 / P-11 / P-12 / F-5…F-8**）。

### 破冻结面的回溯修订清单 *(若有)*

| 冻结面 | 回溯修订位置 | 冻结断言处置 | 追认 |
|---|---|---|---|
| **F-1 · 层注册表**（`specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md` §1 条目表） | 删除**陈旧条目** `src/freegraph/_primitives.py`（L2 单文件条目）—— 该文件随 `Send` 的迁出而**删除** ⇒ 其条目不再指向任何现存文件 | **拆分而不删**（条目表的其余 **11** 条**一字不动** · G25 的**判定规则**（§0.2）**一字不动**）⇒ ⚠️ **MUST NOT** 为迁入后的模块**新增注册表条目**（那会造成 L2 → L2 的横向依赖误判 · 同 B9F1 裁定 12 的先例） | 追认文字落 `harness/verification/B11F1/manual-verification.md`（**未追认前 MUST NOT 合入**） |
| **F-2 · 冻结断言**（`tests/runtime/test_superstep_concurrency.py` 的「`_primitives.py` 只留 `Send`」断言） | 该断言的前提（文件存在且只含 `Send`）**不成立** ⇒ 改为「`Send` 的类型定义住在 **L1**（`freegraph/contracts/types.py`）· 与 `Command` **同模块**」的**等价强度**断言 | **拆分而不删**（原断言的**意图** = 「`interrupt` 的实现体不在门面私有模块里」⇒ 该意图**保留** · 改为对 `runtime/_interrupt.py` 的断言） | 同上 |
| **F-3 · 冻结断言**（`tests/facade/_gatesupport.py` 的 `SIGNED_SOURCE_FILES` / `FACADE_MODULES` 清单含 `src/freegraph/_primitives.py`） | 清单项**移除**（文件已删）⇒ 门禁 G20（署名头）/ G14（门面零实现体）的**扫描范围**同步 | **拆分而不删**（G20 / G14 的**判据本身一字不动** · 只更新**扫描清单**） | 同上 |
| **F-4 · API 兼容矩阵**（README「兼容矩阵」章节的 **`Send` 行 + `Command` 行 + `NodeFunc` 行**） | `Send` 行**措辞更新 MAY**（「fan-out 行为**已落地**」+「`Command.goto` **可装** `Send`」+「类型定义在 **L1** · 与 `Command` 同模块」）⇒ **零新增行**；`Command` 行 MUST 删去「`goto` 目标**只能是节点名**（上游可混入 `Send` —— 归 v2 / B11F1）」这句**已过时**的措辞 ⇒ 改为「`goto` 目标**可以是节点名或 `Send`**（上游同款 · B11F1）」；`NodeFunc` 行 MUST 在「返回形态」中增补 `Send` / `list[Send]` / `tuple[Send, ...]`（否则与 F-11 的协议放宽矛盾） | **拆分而不删**（矩阵的**逐符号覆盖**判据不动 · 只更新**事实性措辞**） | 同上 |
| **F-5 · L1 冻结断言（G7）**（`tests/contracts/test_architecture.py` 的「L1 公开符号面**恰为 23 个**」断言） | `Send` 进入 **`freegraph.contracts.__all__`**；⚠️ **历史基线（2026-11-14）**：本 feature 当时使 **20 → 21**；**现行（2026-12-04）** 基线为 **23**（B8F2 的 `StreamWriter` + B1F1 2026-12-03 的 `TimeoutPolicy` / 载体对齐）⇒ G7 的清单驱动判定**一字不动**，期望值随 `public-api.md` §0 为 **23** | **拆分而不删**（断言的**判据形态**不变 · 只更新**基线数字** + 增加「`Send` ∈ L1 符号面」的**集合成员**断言） | 同上 |
| **F-6 · 立项书 §5.1 / §5.2 / §5.3 的分层、依赖与 C18 口径**（`harness/proposals/立项书.md` §5.1 的 **4 处**（L2 层描述 / L1 层描述 / 公开 API 行 / ARCH-1 行）+ §5.2 的 B11F1 依赖列 + **§5.3 的 C18 行**） | `Send` 归 **L1**（纯数据类 · 与 `Command` 同款）· 其**运行期语义**归 L2（B11F1）⇒ §5.1 的 4 处**逐处改为**「`Send` 属 L1（纯数据类）· `interrupt` 属 L2」；§5.2 的 B11F1 依赖列补 `B1F1,B9F1,B12F1,B10F1`；**§5.3 的 C18 行**「对上承诺 = `v2 提供`」⇒ **`v1 提供（B11F1）`**（消除与 B11F1 在 v1/M1 交付 C18 的冲突） | **拆分而不删**（§5.1 / §5.3 的**其余行一字不动**）⇒ ⚠️ **本项须由发起者本人拍板**（澄清轮第 2 次 **B** 已拍板 · **plan / tasks 阶段执行**） | 同上 |
| **F-7 · 上游对齐审计**（`harness/proposals/上游对齐审计.md` §2.1 **P-05** 与 §3 第 13 行） | **P-05**（「上游可装 `Send`」）**已由 B11F1 关闭**；第 13 行（`Send` 的 4 处不同款）⇒ **落位**一项已消解；⚠️ **其余 3 处（可变性 / 哈希性 / `timeout`）已于 2026-12-03 由 B1F1 关闭**（P3-8 结项）⇒ 该行 MUST 标注「✅ 已关闭（B1F1 2026-12-03）」；**2026-12-04 修复轮已落地**（第 13 行 + P-05 的「缺省 `()` vs `None`」旧差异一并清理） | **拆分而不删**（审计表的**逐行结构**不动 · 只更新**状态标注**） | 同上；**B1F1 2026-12-03 已交付** · ✅ **2026-12-04 修复轮已更新** |
| **F-8 · 契约文档**（`specs/b2f1-contracts-protocols/contracts/public-api.md` 与 `specs/b2f2-public-api-facade/contracts/facade-api.md`） | 两处 `Send` 的**层级归属**与 `Command.goto` 的**注解**逐字更新（`Send` 归 L1 · `goto` 可装 `Send`）⇒ **零新增符号**（`Send` 早已是门面导出面的一员） | **拆分而不删**（两份契约的**其余条目一字不动**） | 同上 |
| **F-9 · B1F1 冻结文档**（`specs/b1f1-contracts-core/data-model.md` 与 `specs/b1f1-contracts-core/contracts/public-api.md` 的 `goto` 字段行） | 两处的「目标**只能是节点名**」已**过时**（B1F1 当时的理由是「本 feature 不导出 `Send`」）⇒ 逐字改为「目标**可以是节点名或 `Send`**（`Send` 归 L1 · B11F1 接线）」 | **拆分而不删**（两份文档的**其余条目一字不动** · 只更新该**字段行**的描述） | 同上 |
| **F-10 · B9F1 契约**（`specs/b9f1-command-primitive/contracts/command-contract.md` 的「`goto` 的形态解析」节 · **V-12 / V-13 / V-14** 与 **I-5**） | MUST 增补「`goto` 槽位里的 **`Send` 元素**」的解析口径（**逐元素分派** · 上游同款）与对应的失败信号 ⇒ **拆分而不删**（V-12…V-14 / I-5 **逐条保留** ⇒ 只**增补** `Send` 分支）⇒ 或由 B11F1 自己的契约文件承接并**回链**到本节 | **拆分而不删**（既有断言**一条不删**） | 同上 |
| **F-11 · L1 协议面**（`src/freegraph/contracts/protocols.py` 的 `NodeFunc.__call__` 注解与 docstring · `tests/contracts/test_protocols.py` 的返回联合断言） | `NodeFunc.__call__` 的返回联合 MUST **增补** `Send` / `list[Send]` / `tuple[Send, ...]` ⇒ **七形态**（协议 MUST 与运行时**一致**）⇒ **拆分而不删**（四形态的既有断言**保留**）。⚠️ **H3 补**：docstring MUST 增补「经 `Send` 调用的目标节点入参是 `arg` 原样（可为非 `dict` / `None`）⇒ C5 / `NodeFunc` 的稀疏 `dict` 注记只适用于标准触发 / `goto`」；C5 契约注记同步。⚠️ **2026-12-04 修复**：当前 `protocols.py` / `test_protocols.py` / B2F1 `public-api.md` 仍写 `list[Command | StateDict | Send]`（六成员，且允许运行时必拒绝的混合列表）；**七形态由 T096 / T107 落地**（`list[Command | StateDict]` 与 `list[Send]` 分开）。 | **拆分而不删**（既有断言**一条不删** · 只**增补**三形态 + 入参例外注记） | 同上 |
| **F-12 · B12F1 契约**（`specs/b12f1-concurrency-errors/contracts/concurrency-contract.md` §4 的结果槽形状） | 并发执行器的结果槽 MUST **增补** fan-out 字段 ⇒ 且其**键** MUST 由「节点名」改为「**任务标识**」（同一节点在一轮内**可有多个任务**）⇒ **拆分而不删**（既有断言**一条不删**） | **拆分而不删**（既有断言**一条不删** · 只**增补**字段与键的口径） | 同上 |
| **F-13 · B10F1 契约（任务标识 / 中断现场）**（`specs/b10f1-interrupt-resume/contracts/checkpoint-contract.md` §5 · `interrupt-resume-contract.md` §3 / §4.1） | `task_id` 的口径 MUST 从「节点名 · 一轮一个节点一个任务」**拆分**为：**标准任务 = 节点名**；**fan-out 任务 = `f"{节点名}:{TaskId}"`**（一轮内唯一）。**任务级现场表**的键 MUST 从「节点名」改为「**任务标识**（标准任务 = 节点名 · fan-out 任务 = `f"{节点名}:{TaskId}"`）」⇒ 同一节点 N 次 fan-out 各自独立（中断 id / 恢复值不串扰）⇒ **拆分而不删**（原「节点名足够唯一定位」的**单任务场景**断言保留）；`namespace` 仍为 `f"{节点名}:{uuid4().hex}"`（随机量不变）⇒ **上游对照 P-14**。 | **拆分而不删**（原断言**一条不删** · 只**增补**多任务分支） | 同上（**未追认前 MUST NOT 合入**） |
| **F-14 · B7F1 / B9F1 / B12F1 / B10F1 契约（顺序 / 阶段模型 / 执行次数）**（`specs/b7f1-superstep-loop/contracts/superstep-contract.md` I-1 / I-2 / I-3 / I-4 / I-12 / §4 / §5 · `specs/b9f1-command-primitive/contracts/command-contract.md` I-5 / I-6 · `specs/b12f1-concurrency-errors/contracts/concurrency-contract.md` §3 / §4 / §5 / §6 / I-2 / I-3 / I-8 / I-12 / V-15 · `specs/b10f1-interrupt-resume/contracts/interrupt-resume-contract.md` 的 `.executed` 顺序） | 在**含 fan-out 任务的轮**里：**阶段模型增补 ②′**；**提交 / 首个异常 / 落回 / 合并 / `executed` / `dynamic_edges` 的顺序键 = TaskId**（标准触发任务在前 · fan-out 任务在后）；**标准触发任务之间仍按节点名序**；**B7F1 I-1 / I-2** 的「dict 入参 + 稀疏读」只约束标准触发 / `goto`（fan-out 入参 = `arg` 原样）· **I-3** 拆为「标准触发 ≤ 1 · fan-out 可 N 次」· **I-4** 的「无入边不执行」只约束标准触发；**B9F1 I-5** 增补「`Send` 元素 ⇒ fan-out 任务（不是边）」；**B9F1 I-6 / B7F1 多任务 `dynamic_edges`** 取 TaskId 最后任务 ⇒ **拆分而不删**（原单任务 / 标准任务断言保留）⇒ **上游对照 P-13 / P-14**。 | **拆分而不删**（原断言**一条不删** · 只**增补** fan-out 分支与 TaskId 次序键） | 同上（**未追认前 MUST NOT 合入**） |
| **F-15 · 可观测导出面（2026-12-04 新增 · 父项）**（`src/freegraph/observability/_record.py` 的 `TraceRecord` · `to_jsonable()` · `src/freegraph/contracts/trace.py` 的 `Span.attributes`） | `TraceRecord` MUST **只增**一个 `fanout: Mapping[str, Any] \| None` 字段（**位置在现有 13 字段之后、缺省 `None`**；标准任务 = `None`）⇒ 字段数 **13 → 14**，既有 13 个名字不动；`to_jsonable()` MUST 原样输出该字段；`Span` **11 字段不动**——若 B35F1 需要 OTLP / LangFuse 路径，MUST 使用**专用 fan-out span / OTel event** 或经 B35F1 契约修订，**MUST NOT** 改写 B18F1 的「节点 span `attributes` 恒为空」口径 | **拆分而不删**（既有 13 字段 / 11 字段**一条不删** · 只**增补**一个可选字段 / 专用导出物） | 下游 owner：**B18F1 / B19F1 / B20F1 / B20F2 / B35F1**（各自由其 spec 追认；**具体落地见 F-28…F-31**）· B11F1 **只登记** |
| **F-16 · COMPAT / B24F1 的陈旧口径（2026-12-04 新增 · 父项）**（`COMPAT.md` 的 `Send` 行 / `TimeoutPolicy` 行 / B11F1 行 · **`StateGraph` 行的 `defer`、`Command` 行的 `PARENT` 与 `Store` 行的 `batch` v2 措辞** · `specs/b24f1-packaging-compat-matrix/spec.md` 的 H-3 / Y-03 / P-04 / G-03 / 22 符号口径） | `Send` 行 MUST 记录「可变 / 可哈希 / 三字段 / `timeout` 执行归 B29F1」；B24F1 的「不可变 / Y-03 / 归 v2 / 22 符号」MUST 改为**现行 23 符号 + B1F1 已关闭**；`StateGraph.defer` / `Command.PARENT` / `Store.batch` 的「v2」MUST 改为 **B28F1 / B27F1 / B31F1（v1）**；**零新增行**（只改事实性措辞） | **拆分而不删**（矩阵逐符号覆盖判据不动） | 下游 owner：**B24F1**（M4）· 本 feature 只登记；**2026-12-04 修复轮经发起者授权代落地事实性措辞**；**具体落地见 F-32** |

> ⚠️ **2026-11-14 回溯修订收口**：**F-6 / F-10 / F-12 / F-13 / F-14** 的目标文档已在工作区**提前落地**
> （F-6 / F-13 / F-14 全量；F-10 / F-12 的剩余项已随本轮补齐）⇒ ⇒ tasks 中对应任务
> **T068 / T072 / T074 / T093 / T094** 改为“核验 + 补齐剩余 + 记录签字”
> ⇒ **MUST NOT 回退已落地修订**；发现差异才最小补齐。

---

## Requirements *(mandatory)*

> **2026-12-04 增量标注**：FR-001…FR-024 是 **2026-11-14 历史基线**；凡与文末增量 §B 的
> FR-025…FR-033 冲突处，**以后者为准**。FR-001…FR-024 中未被增量点名的运行期语义
> （落点 / 入参替代 / N 次调用 / 并发 / 写入归并 / `task_id` / pending writes / 中断）
> **保持现行有效**。

### Functional Requirements

- **FR-001（fan-out 的载体 = **双载体** · 澄清轮第 2 次 Q1 拍板 B）**：系统 MUST 支持**两种**载体，
  二者**共用同一套** fan-out 语义（落点 · 入参形态 · 次数 · 失败信号 · 并发）：
  ⚠️ **载体 A（上游同款）**：`Command(goto=Send(...))` / `Command(goto=[Send(...), ...])` ⇒
  `goto` 槽位里的每个 `Send` 各自成为**一个 fan-out 任务**；`goto` 槽位**可**与**节点名混装**
  （`Command(goto=["a", Send("b", {...})])` ⇒ 节点名 → 分支写 · `Send` → fan-out 任务 ·
  **上游同款** · `langgraph/graph/state.py:1768-1774` 逐个元素分派）⇒ **MUST NOT** 把整个序列
  当同一种东西处理；`Command(goto=Send(...), update={...})` ⇒ **派发与写入同时生效**（上游同款 ·
  实测 **E-08**）；
  ⚠️ **载体 B（验收脚本锁定）**：节点函数 **直接返回** `Send` 或 `list[Send]` / `tuple[Send, ...]`
  ⇒ 每个 `Send` 产生**一个独立的 fan-out 任务**；**载体 B 不承载写入**（一个返回值只能是一种形态）。
  ⚠️ **条件边形态的运行期语义归 B8F1**（`GraphSpec.conditional_edges` 在 **2026-11-14 基线**恒空 ·
  B7F1 的 **V-8** 是**历史口径**；**B8F1 已交付**，当前代码已支持条件边 ⇒ 本 feature **MUST NOT**
  实现条件边路由）⇒ 本 feature **接线**（下游承接 **D-1** / **D-6**）· **MUST NOT** 越界实现。
  ⚠️ **本 feature 的 SC 不覆盖「条件边返回 `Send`」的运行期语义**（SC-001…SC-022 只覆盖**载体 A** +
  **节点返回的载体 B**）⇒ 条件边运行期语义由 **B8F1** 的独立判据判定
  （**避免把未交付项算进本 feature 的覆盖率** · 宪法原则 VI）。⚠️ **例外**：delta 的
  `START` 条件边 **描述符导出**（`producer_task_id = "__start__"`）属 §C 的导出契约，
  由 **SC-026 / SC-027** 覆盖（**不含**条件边路由本体）。
  ⚠️ **两种列表语义不得混谈**：载体 B 的载荷元素 MUST **全部**是 `Send`；混入 `dict` / `Command`
  ⇒ 内置 **`TypeError`**；命令列表（B9F1）里混入 `Send` ⇒ 内置 **`TypeError`**（B9F1 **V-10** 同族）。
  ⚠️ **空列表 `[]`** ⇒ 内置 **`TypeError`**（与 B9F1 的 **V-9** 同款 ⇒ 空列表**无歧义**）。
  ⚠️ **`goto` 槽位里的非法元素**（非 `str` / 非 `Send`）⇒ 内置 **`TypeError`**（B9F1 **V-12** 同族）。

- **FR-002（`Send` 的落点 = 与静态边 / `goto` 同族的**下一轮任务** · 承接 H-1 / H-2）**：fan-out 任务 MUST
  与静态边 / `goto` **同为下一轮任务** ⇒ MUST **NOT** 另造第三类触发源标识、**NOT** 另造第三种跳转语义。
  ⚠️ **口径澄清（2026-11-14 · 修复分析轮 M1）**：fan-out 任务是「**派发任务**」⇒ **不占用 / 不消费**
  任何**边触发源版本**（它是「派发」不是「触发」）⇒ ⇒ 因此它**不是**第三类触发源；「同族」指的是
  **落点（下一轮）与触发判定之外的任务构造路径**，**不是**「必须登记为 `("e", 源节点名)` 边触发源」。
  ⚠️ **落地口径**：产生 `Send` 的节点 X 在**本轮**执行 ⇒ 其 fan-out 任务在**下一轮**执行
  （**不在本轮内执行** · 上游同款：SEND tasks 在 superstep n+1）⇒ 与 `goto`（B9F1 裁定 1）**同族**。
  ⚠️ **生命周期（一次性载荷 · 上游同款）**：fan-out 载荷在**下一轮被消费后 MUST 清空**
  （上游 `TASKS` 通道 = `Topic(Send, accumulate=False)` · `pregel/main.py:809` ⇒ 每步清空）
  ⇒ **MUST NOT** 在再下一轮重复触发；X **再次执行** ⇒ 以**新载荷替换**（含空集 ⇒ 旧的被清空）
  ⇒ MUST NOT 留下「幽灵 fan-out」。
  ⚠️ **fan-out 任务 MUST NOT 触发「有值」门槛**（与静态边**同款** · B9F1 裁定 17）
  ⇒ 目标节点**照跑**（哪怕它订阅的通道都没值）。

- **FR-003（入参形态 = 自定义 arg **逐字替代**标准入参 · 提示词 §10 风险项 · **写死**）**：
  fan-out 任务的入参 MUST **逐字等于**该 `Send` 的 `arg` ⇒ MUST **NOT** 与图状态合并、
  MUST **NOT** 经稀疏读过滤、**MUST NOT** 按目标节点的订阅集裁剪。
  ⚠️ **上游同款**（实测 **E-03 / E-04**：目标节点只看到 arg 的 key）。
  ⚠️ **与 C4 的关系**：C4 管的是「**从通道读**」；fan-out 的 arg 是**外部给定**的入参 ⇒
  **不经过**稀疏读路径 ⇒ **不是** C4 的例外，而是 C4 的**适用范围之外**。
  ⚠️ **与 C8 的关系**：fan-out 任务**不读**通道 ⇒ **fresh 读**对它**无意义**。
  ⚠️ **与 C5 / `NodeFunc` 入参注解的关系（2026-11-14 · 修复分析轮 H3）**：**C5** 的
  「`f(state: dict) -> dict`」与 **`NodeFunc.__call__(state: StateDict)`** 的**稀疏 dict 入参**
  只适用于**标准触发 / `goto`** 调用；经 `Send` 调用的目标节点入参 MUST 是 **`arg` 原样**
  （可为非 `dict` / `None` · 上游实测 **E-10**）⇒ ⇒ `NodeFunc` 的 docstring / C5 的**契约注记**
  MUST 显式写明这一例外（**不改 `Send` 的字段 / 构造 / 校验** · 见 **F-11**）。

- **FR-004（多次调用 = N 次独立调用）**：载荷里的 **N** 个 `Send` MUST 产生 **N** 次**独立**调用
  ⇒ 指向**同一**目标的多个 `Send` MUST **各自**调用一次（**MUST NOT** 去重）。
  ⚠️ **N 次调用 MUST 是 N 个独立任务**（各自的入参、各自的写入、各自的成功 / 失败）
  ⇒ 某一个失败**不**影响其它 N−1 次的**入参**（但**整轮不合并** · FR-011）。

- **FR-005（写入路径 = 共用同一条合并路径 · 承接 H-2）**：fan-out 调用产生的写入 MUST 与普通节点调用
  **共用同一条状态写入合并路径**（**C6**）：逐 key 应用该通道的归约器 · 无归约器则**覆盖** ·
  **未知 key ⇒ `InvalidUpdateError`**（**C6** · L1 已冻结）· **覆盖型通道同轮多写 ⇒ 显式失败**
  ⇒ MUST **NOT** 为 fan-out 另写一条合并实现。
  ⚠️ **归属**：fan-out 调用的写入 MUST 归到**目标节点名**名下（`node_writes` 的**按节点分组**）
  ⇒ 与普通调用**同款** ⇒ B8F1 的 fresh 读复用前提**不被破坏**。
  ⚠️ **归并顺序（确定性 · 上游同款 · 澄清轮第 2 次 Q2 拍板 A · 分析轮补问 Q4（2026-11-14）补齐 · 2026-11-14
  复核更正 · 逐字）**：一轮内的任务顺序 MUST 为**上游任务序**：
  ① **标准触发任务**（由边触发源触发）⇒ 按**目标节点名序**（上游 PULL 路径 `(PULL, 节点名)`）；
  ② **fan-out 任务**（`Send` 派发）⇒ 在**全部标准触发任务之后**，按**产生者任务序 · 载荷内的
  `Send` 序号**（上游 PUSH 路径 `(PUSH, idx)`；`idx` 顺序 = 前一超步 `TASKS` 的写入顺序 =
  产生者任务序 + 载荷内 `Send` 序号）⇒ **MUST NOT** 以**目标节点名**为 fan-out 的首要键
  （上游不是这样）；
  ③ **MUST NOT** 让完成时刻的竞态决定顺序（提示词 §10 · B12F1 裁定 3 / 15 · 上游
  `pregel/_algo.py:253-256` 的路径排序）⇒ **MUST NOT** 按「谁先派发」跨产生者交错。
  ⚠️ **对 B7F1 / B12F1 既有「节点名序」断言的取代范围（2026-11-14 · 修复分析轮 C2 · F-14）**：
  本条的「TaskId 归并序」在**含 fan-out 任务的轮**里**取代** B7F1 契约 **I-12**（报告 / 写入顺序 =
  节点名序）与 B12F1 契约 **§6 / I-8**（合并顺序 = 节点名序）的**字面口径**；**标准触发任务之间**
  仍按节点名序（与旧断言一致）⇒ ⇒ 该取代 MUST 走 **F-14 / T-15** 的**拆分而不删**回溯修订。
  ⚠️ **口径的来历（**留白已闭合 + 事实更正**）**：初版 spec 的第二级键写作「产生**该任务**的节点名序」
  ⇒ 对**标准触发任务**（由**别的**节点经边触发）**无定义** ⇒ 该留白由 plan 的 **D-01** 冻结为「空标签 ⇒
  标准在前」⇒ **2026-11-14 分析轮发现 ⇒ 经发起者授权按推荐项落定并回写本条**（分析轮补问 **Q4** · 2026-11-14）
  ⇒ ⇒ 该口径**用户可见**（汇合结果的顺序）⇒ 故 MUST 住在 spec 层而非只活在 plan 层。
  ⚠️ **2026-11-14 复核更正**：原稿称「上游按完成时刻竞态」不成立（上游 `apply_writes` 明确按任务路径
  排序）⇒ 现口径**照抄上游**；「产生者任务序」= 产生该 `Send` 的**任务**在产生轮的 TaskId 序
  （同一节点在一轮内执行多次时，**各次任务**分别排序 ⇒ MUST NOT 只用节点名做产生者标识）。
  ⚠️ **派发与写入同时生效（载体 A · 澄清轮第 2 次 Q1 拍板 B）**：`Command(goto=[Send(...), ...],
  update={...})` ⇒ **本节点的写入照常合并**（归**产生节点**名下 · B9F1 裁定 16）**且** fan-out
  任务照常在**下一轮**执行 ⇒ 二者**互不排斥**（上游同款 · 实测 **E-08**）
  ⇒ MUST NOT 因「这一轮在派发」而吞掉写入，或因「这一轮在写」而吞掉派发。

- **FR-006（普通边与 `Send` 混合 ⇒ **按载体分列**）**：同一 super-step 内**既有**静态边触发、
  **又有** fan-out 任务时，MUST 按**载体**分别处置（详见 **裁定 5** 的分列表）：
  ⚠️ **载体 A（`Command.goto` 装 `Send`）⇒ 叠加**（**上游同款** · 实测 **E-02**）⇒ 目标被调用
  **N+1** 次（一次标准入参 · N 次自定义；单 `Send` 时 = **2** 次）⇒ 与上游**逐字一致**
  （**P-10** · 差分 **D-33** 判词 SAME）；
  ⚠️ **载体 B（节点直接返回 `list[Send]`）⇒ 同一对（产生节点, 目标节点）的**标准触发**在一轮内
  至多一次 · `Send` 胜出**（用自定义入参调用）⇒ 该目标**不**再额外产生一次**标准入参**的调用
  ⇒ 该目标本轮的 **fan-out 调用次数 == 该对 `Send` 的条数**（标准入参那次 == **0**；fan-out 调用
  **不受「至多一次」限制**）⇒（**P-10b** · 差分 **D-37** 判词 DIFF · **偏离登记 X-3**）；
  ⚠️ **其它目标照常叠加**（B9F1 裁定 3 同族）：产生节点 X 的静态边指向的**未被 `Send` 覆盖**的目标
  ⇒ **照常**在下一轮被触发；
  ⚠️ **别的产生者**的 fan-out 指向同一目标 ⇒ **叠加**（标准入参那一次**照常发生**）；
  ⚠️ **别的产生者**用**节点名**（`goto="w"` 或静态边）指向同一目标 ⇒ **叠加**（B9F1 裁定 3 同族
  ⇒ 标准入参那一次**照常发生**）。
  ⚠️ **同一产生者节点一轮内执行多次且载体混合**（部分执行返回载体 B、部分返回普通 `dict`，
  **或同时出现载体 A / 载体 B**）⇒ 抑制按 **`(producer, target)` 聚合**（静态边源只认**节点名**）
  ⇒ **只要有任何一次载体 B 执行覆盖该对 ⇒ 该单元素边触发组即抑制**；**若没有任何载体 B 执行
  ⇒ 不抑制**（标准入参照常发生）⇒ 该口径属**载体 B 自研区**（上游无此形态 · **X-3**）· 由 **T052** 的用例判定。
  ⚠️ **载体 A 的 fan-out 任务本身不因上述抑制而消失**：抑制只作用于**静态边那一次标准入参**；
  载体 A 的 `Send` 任务照常派发（因此混合场景下目标被调用 `N_A + N_B` 次自定义入参 + **0** 次标准入参）。
  ⚠️ **多源屏障组（B7F4）不抑制（屏障语义优先）**：载体 B 的抑制**只作用于单元素边触发组**
  （`("e", producer)` 且 `producer == 该 fan-out 的产生者`）⇒ 若目标同时是**多源屏障组**的目标
  ⇒ 该屏障组的**标准入参那次照常发生**（**MUST NOT** 因 `Send` 而拆掉屏障）⇒ 该例外
  **用户可见** ⇒ 一并约束 **SC-005 ①**（屏障场景不受「标准入参调用 == 0」约束）。

- **FR-007（`Send` 的目标 MUST 可判定）**：`Send` 的 `node` MUST 是**节点表中存在的节点名**：
  ⚠️ **不在节点表** ⇒ 内置 **`ValueError`** · 消息 MUST **同时点名「产生者节点」与「目标节点」**
  （澄清轮第 2 次 Q3 拍板 **A** · 如「节点 `'fan'` 的 `Send` 指向了不存在的节点 `'nope'`」）
  ⇒ **点名目标**是验收判据 **A3** 的**硬要求**（点名产生者是可诊断性的**增强** · 原则 IV）
  ⇒ **MUST NOT** 静默丢弃（**比上游更严** · 上游是 warning + 忽略 · 偏离登记 **X-1**）；
  ⚠️ **`Command.PARENT`（`"__parent__"`）** ⇒ **`NotImplementedError`**（点名 `__parent__` 与
  「跨子图 `Send` 归 **B27F1（v1）** · 当前未实现」· 与 B9F1 裁定 7 **同款** · 与「名字写错了」**可区分**）；
  ⚠️ **`START`（`"__start__"`）/ `END`（`"__end__"`）** ⇒ 内置 **`ValueError`**
  （两者**都不是**可被调用的节点）；
  ⚠️ **空串** ⇒ 内置 **`ValueError`**；**非 `str`** ⇒ 内置 **`TypeError`**。
  ⚠️ **校验时机 = 产生该 `Send` 的那一轮**（**立即**）⇒ 不产生「一半执行」的中间态。
  ⚠️ **时机口径与仓库既有范式同款**：B9F1 裁定 8（`goto` 目标不存在 ⇒ 在**产生该 `goto` 的那一轮**
  显式失败）⇒ 本条**照此** ⇒ **MUST NOT** 推迟到下一轮才报错（那会让产生节点的本轮写入先合并
  ⇒ 用户看到「一半成功」的结果）。

- **FR-008（载荷形态 MUST 合法）**：载荷 MUST 是 `Send` / `list[Send]` / `tuple[Send, ...]`：
  ⚠️ **空列表 / 空元组** ⇒ 内置 **`TypeError`**（与 B9F1 **V-9** 同款）；
  ⚠️ **元素非 `Send`** ⇒ 内置 **`TypeError`**；
  ⚠️ **`arg` MUST NOT 被校验**（任意对象 ⇒ **逐字**传递 · 含 `None`）。
  ⚠️ `Send` **本身**的构造 / 哈希形态 **MUST NOT** 再变更（**H-3 · 2026-12-04 现行口径**：
     `Send` 已由 B1F1 2026-12-03 对齐为**可变 + 可哈希 + `timeout`**；本 feature 只承接运行期与导出，
     见增量 §B FR-025）。⚠️ **历史基线（2026-11-14）**「类型在门面已冻结 · 不可哈希」不再现行。

- **FR-009（并发语义 MUST 与 B12F1 同款 · 承接 H-4）**：fan-out 任务 MUST 复用 **B12F1** 的
  **同一个并发器**（线程池 · `max_concurrency` 上限 · 缺省 = `min(32, cpu+4)`）
  ⇒ MUST **NOT** 自造第二套并发口径；**失败传播**（**原对象**抛出 · 其余失败以**附注**记录）·
  **中断收集** · **首个异常 = 任务顺序最靠前**（**不**依赖完成时刻的竞态）· **被取消**的任务
  **不**计入执行记录 —— 全部**沿用** B12F1 的既有口径。
  ⚠️ **同一节点 N 次 fan-out 调用**的任务级现场 MUST **相互独立**（中断 id / 恢复值**不串扰** ·
  `DR-01` · T027/T034）⇒ **MUST NOT** 以节点名为唯一键共享 interrupt scratchpad。
  ⚠️ **持久化 `task_id` 的口径（2026-11-14 · 修复分析轮 C1 · F-13）**：标准任务的持久化
  `task_id` = **节点名**；fan-out 任务的持久化 `task_id` = **`f"{节点名}:{TaskId}"`**（同一节点
  一轮内 N 个任务**各自唯一**）⇒ B10F1 契约与 B14F1 / B15F1 的「`task_id` = 节点名 · 一轮一个
  节点一个任务」假设 MUST 按 **F-13 / D-3 / D-8** 回溯修订 / 接线。
  ⚠️ **首个异常的顺序（2026-11-14 · 修复分析轮 C2 · F-14）**：本 feature 的「任务顺序最靠前」
  在**含 fan-out 任务的轮**里**取代** B12F1 契约 **§5 / I-3** 的字面「节点名序最靠前」；
  **标准触发任务之间**仍按节点名序。该取代 MUST 走 **F-14 / T-15**。
  ⚠️ **用户节点函数的线程安全**归**用户**（B12F1 裁定 16）⇒ fan-out **不**改变该责任分配。

- **FR-010（执行记录与版本口径 MUST 可判定）**：fan-out 轮里：
  ⚠️ **`executed` MUST 逐次列出**（同一节点名**可重复出现** · 顺序 = 任务顺序）⇒
  与上游「任务清单」同款（上游 `snapshot.tasks` 每个 PUSH 任务各一条）；
  ⚠️ **`node_writes` MUST 归到目标节点名下**（同一目标的 N 次调用的写入**合并为一条值序列** ·
  顺序 = **TaskId 序**（标准触发任务按目标节点名序 → fan-out 任务按产生者任务序 · `Send` 序号））；
  ⚠️ **节点的执行版本 MUST 按「成功执行次数」递增**（N 次调用 ⇒ **+N**）
  ⇒ 边触发源的「一轮内至多触发一次」不变量**不被破坏**（⚠️ **仅对标准触发任务**；
  B7F1 契约 **I-3** 的字面「节点执行次数 ≤ 1」按 **F-14** 拆分：**标准触发 ≤ 1 · fan-out 可 N 次**）。
  ⚠️ **`dynamic_edges` 的多任务口径**：同一节点一轮内 N 个任务各自产出 `gotos` ⇒
  `dynamic_edges[目标]` MUST 取 **TaskId 序最后一个**任务的产出（**可复现** · 该口径按
  **F-14** 写入 B9F1 / B7F1 契约）。

- **FR-011（轮次原子性 MUST 覆盖 fan-out 路径）**：fan-out 轮里的任何错误（未知 key · 覆盖型多写 ·
  归约器抛错 · 节点抛错）⇒ 与普通轮**同款**：整轮 super-step MUST **原子**
  （本轮产生的**全部**待写入不合并 · 通道的正式值 MUST 保持**本轮开始前**的样子 ·
  通道的**写入版本 MUST NOT** 推进）⇒ MUST NOT 出现「一半更新、一半没更新」的中间态。

- **FR-012（层纪律与 `Send` 的类型落位 = **L1** · 承接 H-3 · 澄清轮第 2 次 Q1 拍板 B）**：
  本 feature 的**运行期语义** MUST 落在 **L2**（`src/freegraph/runtime/`）⇒ MUST 只向下依赖 **L1**；
  MUST **NOT** import 门面（L3）/ L4 / L5。
  ⚠️ **`Send` 的类型定义 MUST 迁入 L1**（`freegraph/contracts/types.py` · **与 `Command` 同模块**）
  ⇒ ⇒ **照抄上游**（上游的 `Send` 与 `Command` 同在 `langgraph/types.py`）⇒ ⇒ 与上游**逐字同款**
  ⇒ ⇒ 运行期（L2）MUST 从 **L1** 取 `Send`（ARCH-1 合法）⇒ ⇒ `Send` 的**运行期语义**仍归 **L2**
  （B11F1）⇒ 契约层与运行期的分工**与 `Command` 同款**（`Command` 的类型在 L1 · 运行期语义在 L2 · B9F1）。
  ⚠️ **门面 MUST 从 L1 转出 `Send`**（`from .contracts import Send` ⇒ 门面是跨层单元 · 合法）⇒
  门面的**导出名**（`freegraph.graph.Send`）MUST **逐字不变**，且
  **`freegraph.graph.Send is freegraph.contracts.Send`**（**同一类对象**）⇒ 用户的代码**零改动**。
  ⚠️ **identity 的可判定口径**：不是「与迁入前的旧类对象跨版本比较」（那不可判定），
  而是「门面与 L1 的**同一类对象** + 导出名不变 + 字段 / 构造 / 哈希形态逐字不变」。
  ⚠️ **`src/freegraph/_primitives.py` MUST 删除**（**只留 `Send`** 的前提消失）⇒ 层注册表的**陈旧条目**
  一并删除（回溯修订 **F-1**）。
  ⚠️ **`Command.goto` 的注解 MUST 为**「`str` | `Send` | `Sequence[str | Send]` | `None`」，
  且**缺省值 MUST 为 `()`**（B1F1 2026-12-03 · 撤销 Y-01；上游同款 · `langgraph/types.py:824`）
  ⇒ **破 L1 冻结面** ⇒ MUST 走 v1.8.0「破冻结面的三条」
  （回溯修订 **F-1…F-14** + 对照表 **P-04 / P-11 / P-12** + **发起者追认**）。
  ⚠️ **三种载体值必须可区分**：`Command()` / 未给 `goto` ⇒ `()`；显式 `goto=None` ⇒ `None`；
  显式 `goto=()` ⇒ `()`。运行期三者同为「不跳转」，但**载体值可区分**（B1F1 FR-102 ·
  现行代码 `src/freegraph/contracts/types.py:209`）。
  ⚠️ **立项书 §5.1 的分层裁定 MUST 修订**（`Send` 从 L2 归 L1 · 回溯修订 **F-6**）⇒ **本项须由发起者
  本人拍板**（澄清轮第 2 次 **B** 已拍板 · **plan / tasks 阶段执行**）。

- **FR-013（依赖隔离 · 零出站 · 零环境变量）**：内核路径 `src/freegraph/**` MUST **NOT** import
  `langchain` / `langchain-core` / `langchain-*` / `langgraph*` / `langsmith`；MUST **NOT** 读取
  环境变量；MUST **零出站**、零文件 I/O。

- **FR-014（导出面：三处**经特批**的 L1 变更）**：本 feature MUST **NOT** 新增
  `freegraph.runtime.__all__` 的符号（**仍为 23**）⇒ MUST **NOT** 触碰门面的 **8** 符号面
  （`Send` **早已**是门面导出面的一员 ⇒ 只是**来源**从 L2 私有模块改为 L1）·
  MUST **NOT** 触碰 `THIRD_PARTY_NOTICES`。
  ⚠️ **三处经特批的 L1 变更**（**澄清轮第 2 次 Q1 拍板 B** · **发起者特批** · 修复分析轮 H2；
  ⚠️ **2026-12-04 现行基线 = 23 符号**）：
  ① **L1 的符号面 20 → 23**（本 feature 当步为 **20 → 21**（`Send`）；其后 B8F2 增 `StreamWriter`、
  B1F1 2026-12-03 增 `TimeoutPolicy` ⇒ **现行 23**）⇒ **G7 的冻结断言 MUST 回溯修订**
  （**F-5** · **拆分而不删** · 集合相等的判定逻辑**一字不动**）；
  ② **`Command.goto` 的注解 / 缺省**（`str | Send | Sequence[str | Send] | None = ()`）；
  ③ **`NodeFunc.__call__` 的返回联合放宽**（增补 `Send` / `list[Send]` / `tuple[Send, ...]`）。
  ⇒ ⇒ **除上述三处外**，MUST **NOT** 改动其余任何 L1 符号的签名
  ⇒ ⇒ **2026-12-04 起**：本 feature **MUST NOT 新增任何公开符号**（冻结细节见 **FR-027**）；`TimeoutPolicy` 已由 B1F1 新增
  （不是本轮新增）；若确需新增其它公开符号 ⇒ **破 23 符号冻结面 + 发起者追认**（增量 §B FR-027）。
  ⚠️ **API 兼容矩阵**：MUST **NOT 新增行**；既有 **`Send` / `Command` / `NodeFunc`** 三行的**措辞更新 MAY**
  （`Send`：仅限「fan-out 行为已落地」与「`Command.goto` 可装 `Send`」与「类型定义在 L1」三类**事实**更新；
  `Command`：删除「`goto` 目标**只能是节点名**」的**过时**措辞 ⇒ 改为「可以是节点名或 `Send`」；
  `NodeFunc`：返回形态增补 `Send` / `list[Send]` / `tuple[Send, ...]`）；
  另 **`TimeoutPolicy` 行**与 **F-16 点名的陈旧口径行**（`StateGraph` 的 `defer`、`Store` 的 `batch`）
  的事实性更新 MAY（**F-16 / F-21**：仅补「B11F1 导出引用」「v1 owner」与「执行归 B29F1」，
  **不改等价程度**）⇒ 除上述**三行 + 点名行**外其余行 MUST 一字不动（**F-4**）。

- **FR-015（上游取证的行号纪律）**：与 LangGraph `Send` 语义的对应 MUST 标注**版本 + `路径:行号`**
  （核实版本 `langgraph 1.2.11`：`types.py:704-792`（`Send` 定义 · `__init__` `:757-776`）·
  `graph/state.py:1749-1775`（`_control_branch` · `Send` → `TASKS` 写 `:1750-1751` ·
  `goto` 里的 `Send` → `:1768-1770`）· `graph/state.py:1488-1492`（**节点返回非 dict** ⇒ 抛错）·
  `pregel/_algo.py:962-965`（SEND 任务在 superstep n+1）· `pregel/_algo.py:978`
  （**目标不存在 ⇒ warning + 忽略**）· `pregel/_algo.py:253-256`
  （**写入顺序**：`sort tasks on path`）· `pregel/main.py:809`
  （`TASKS` = `Topic(..., accumulate=False)`）· `pregel/_write.py:172-192`（`_assemble_writes` · `Send` → `TASKS`））；
  换版本 MUST **重新核实**全部行号（宪法原则 VIII）。

- **FR-016（人工验证记录）**：人工验证记录 MUST 落在 `harness/verification/B11F1/manual-verification.md`
  （**五段式**：环境 / 步骤 / 实际输出 / 结论 / 遗留问题）+ **来源覆盖表**
  （判据 / SC / FR 各一张 · **MUST 逐项一行**：A1–A3 + SC-001…SC-029 + FR-001…FR-033 ·
  覆盖率 == **100%**；按区间概括视为不合格）；未实跑的项 MUST 显式记入「遗留问题」
  （MUST NOT 伪造输出）。
  ⚠️ **发起者追认文字 MUST 落在同一文件**（偏离登记 **X-1 / X-3 / X-6** + 破冻结面 **F-1…F-14**）；
  **F-1…F-14 已由 2026-11-15 追认覆盖**（本 feature **唯一一次**破冻面追认）。
  ⚠️ **F-15 / F-16**（`TraceRecord` 13→14 · COMPAT / B24F1）虽在 2026-12-04 delta 登记，
  但其冻结面**分别归下游 B19F1 / B24F1**（F-28 / F-32）；**B11F1 只登记字段契约与矩阵口径，
  不发起第二次破冻面追认**（宪法 v1.9.0 ③：追认次数每 feature MUST ≤ 1 次）。
  ⇒ **未追认前 MUST NOT 合入**（历史 F-1…F-14 已追认；下游字段在其 owner 追认前不得合入）。

- **FR-017（纯单元可测 · 覆盖率）**：本 feature 的用例 MUST 可**不经由** `StateGraph` /
  `compile()` / `invoke()` 直接测试（手写图规格 + 手写通道状态即可）；新增代码的
  **行 / 分支覆盖率 == 100%**。
  ⚠️ 「新增代码」的范围 = 本 feature 在 `src/freegraph/runtime/` 下**新增 / 修改**的代码
  （**测试代码本身不计入**该判据）。

- **FR-018（署名头与文档纪律）**：本 feature 的**每个**新源文件 MUST 带**署名头**
  （`# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph`，
  逐字）且模块 docstring 是**首个语句**（宪法原则 X）。

- **FR-019（差分场景组 MUST 落地）**：本 feature MUST 交付**差分场景组**
  （**D-29…D-37 + D-145…D-147**）到 `tests/differential/parity_probe.py`
  ⇒ **CI 的 Linux 全量档真跑**（上游缺席即 skip）⇒ 这是「与上游同款」的**唯一可自动化判据**
  （宪法原则 XI）。

- **FR-020（不越界 · 2026-12-04 现行口径）**：本 feature MUST **NOT** 实现：**条件边路由**（**B8F1**）·
  **跨子图 `Send` / `Command.PARENT`**（**B27F1 · v1 第 22 步**；⚠️ **不写 v2**）·
  **async**（**B30F1 · v1 第 29 步**；⚠️ **不写 v2**）· **`recursion_limit`**（**B13F1**）·
  **checkpoint** 与 **pending writes 持久化**（**B14F1**）· LangChain 的 **`defer` / `task`** 机制
  （`defer` 归 **B28F1 · v1**）· **`Send` 的载体再变更**（可变性 / 哈希性 / `timeout` —— ⚠️ **已由
  B1F1 2026-12-03 关闭**，本 feature 只承接运行期 / 导出）· **fan-out 任务 / 事件的落盘与第三方对接**
  （归 **B18F1 / B19F1 / B20F1 / B20F2 / B21F1 / B35F1**；⚠️ **但导出字段契约 MUST 由本 feature 给出**，
  见增量 §C）· **超时计时 / 取消执行**（**B29F1 · v1 第 18 步**）· **IDE / SDK 本体**
  （**B34F1 · v1 第 28 步**）· **`compile()` / `invoke()` / `stream()` 的对外 API**
  （**B7F2 / B7F3 / B8F2**）· **`StateGraph` 构建器**（**B6F1**）。
  ⚠️ **MUST NOT** 在任何现行条款中把上述 runtime 能力写成「留给 v2」（发起者 2026-12-04 定义）。

- **FR-021（零新增门禁编号）**：本 feature MUST **NOT** 新增门禁编号（**G1–G30** 恒成立 ·
  编号连续是不变量）；新增代码 MUST 被既有门禁**自动覆盖**。

- **FR-022（破冻结面的回溯修订 MUST 依规）**：FR-012 / FR-014 的破冻结面 MUST 走宪法 v1.8.0 的三条：
  ① **回溯修订**（**拆分而不删** · **F-1…F-34**：层注册表条目 **F-1** · 三处冻结断言 **F-2 / F-3 / F-5** ·
  兼容矩阵措辞 **F-4** · 立项书 §5.1 / §5.2 分层与依赖裁定 **F-6** · 上游对齐审计 **F-7** ·
  两份契约文档 **F-8** · **B1F1 冻结文档 F-9** · **B9F1 契约 F-10** ·
  **L1 协议面 F-11** · **B12F1 契约 F-12** · **B10F1 契约（任务标识 / 中断现场）F-13** ·
  **B7F1 / B9F1 / B12F1 / B10F1 契约（顺序 / 阶段模型 / 执行次数）F-14** ·
  **可观测导出面 F-15**（`TraceRecord` 13→14）· **COMPAT / B24F1 F-16** ·
  delta 登记 **F-17…F-34**）；
  ⚠️ **归属**：**F-1…F-14** 由本 feature 的 2026-11-15 追认覆盖；**F-15 / F-16** 的冻结面
  分别归 **B19F1 / B24F1**（子项 **F-28 / F-32**）；**F-17…F-26 中由 B11F1 自闭合的
  合同 / manual / tests / plan-tasks 项**（F-17 / F-18 / F-22 / F-23 / F-24 / F-25 / F-26；F-19 / F-20 由 B2F1 / B2F2 owner 收口，B11F1 只核验）
  由 **T102 / T103 / T104 / T105 / T107** 收口；**F-27…F-34** 的冻结面实测 / 落地 / 追认
  归各 owner（B18F1 / B19F1 / B20F1 / B20F2 / B21F1 / B24F1 / B35F1 / B27F1 / B29F1 /
  B30F1 / B34F1 / B25F1 等，**含 F-27 → B18F1 / B35F1**）；
  B11F1 只完成**契约 / 登记 / 接线**，对应代码 / 矩阵落地后转绿（T102 / T103 / T104 / T105）；
  ② **上游对照表** MUST 写明「上游与 `Command` 同模块 ⇒ freegraph **照抄**」
  （**P-04 / P-11 / P-12** · **F-13 → P-14** · **F-14 → P-13 / P-14**）；
  ③ **发起者追认**（**F-1…F-14** 的追认文字 MUST 落在 `harness/verification/B11F1/manual-verification.md`
  ⇒ **未追认前 MUST NOT 合入**；**追认次数每 feature MUST ≤ 1 次**；本 feature **不再发起第二次追认**）。
  ⚠️ **基线义务**：实施**开始前** MUST 先跑一遍既有测试套件并**记录绿基线**（计数）⇒
  变红才可归因到本 feature ⇒ **MUST NOT** 以「实现期再说」放过。

- **FR-023（确定性 · 可复现）**：同一份图规格重复执行 **≥ 3** 次 ⇒ 最终状态、执行序列与写入归并顺序
  MUST **逐项相等**（差异 == **0**）；两次**独立**的运行（各自新建调度状态）之间 MUST **互不影响**。

- **FR-024（条件边形态的接线）**：本 feature MUST 在 `harness/features/B8F1_条件边路由与fresh读.md`
  **§2.1**（背景与上下文 · 补充）**追加一条**「B11F1 → B8F1」的承接条款；若目标文件**无 §2.1**
  ⇒ MUST 在其 **`## 下游承接`** 块内追加一条（**只接线 · 逐条最小改动 · 未动其余内容**）
  ⇒ 并在下游承接 **D-1 / D-6** 记录接线状态（**MUST NOT** 越界实现条件边路由本身）。
  ⚠️ **本任务只交付「接线」**：条件边返回 `Send` 的**运行期语义与判据**归 **B8F1**
  ⇒ **不进入**本 feature 的 SC 覆盖（见 FR-001 的相应说明）。

### 澄清与裁定（14 条）

> **记注**：本节是 `/speckit.specify` 阶段就**引文与上位文档之间的冲突**、**多解择一**、
> **未指明处的合理默认**所做出的**裁定**。每条含「背景与候选 / 选定 / 理由 / 落点」。
> **全部裁定均已闭合，正文无未闭合的澄清标记残留。**
> ⚠️ **本表的裁定内容是唯一权威落点**；修改任一条裁定时 MUST 回写对应条目。

| # | 主题 | 背景与候选 | 选定 | 理由 | 落点 |
|---|---|---|---|---|---|
| **裁定 1** | **fan-out 的载体 = 双载体（澄清轮第 2 次 Q1 拍板 B）** | 上游把 `Send` 装在 `Command.goto` 里（`graph/state.py:1749-1775`）⇒ 照抄还是换载体？澄清轮第 1 次选「换载体」；澄清轮第 2 次（**上游实测 E-08 证明上游「既派发又写入」**）**改判**。候选：A **只照抄上游**（`Command.goto` 装 `Send` · 放弃节点返回形态）；B **只保留节点返回形态**；C **双载体**（上游形态 + 节点返回形态 · 各司其职） | **C** | ① **上游有答案 ⇒ 照抄**（原则 XI）：上游的 `Command.goto` 可装 `Send`（`types.py:824` 的注解 `Send \| Sequence[Send \| N] \| N`）且能「**既派发又写入**」（实测 **E-08**）⇒ ⇒ **载体 A 必须支持**（否则 freegraph 的 map-reduce 写法与上游**能力不对等**）⇒ 澄清轮第 1 次的「B」被**取代**；② **验收脚本逐字锁定**（原则 III）：`harness/demo/graph_core.py` 的 C18 用例采用「节点返回 `list[Send]`」⇒ ⇒ **载体 B 必须保留** ⇒ A 与 B **都不可排除** ⇒ 选 **C**；③ 二者**共用同一套** fan-out 语义（落点 · 入参形态 · 次数 · 失败信号 · 并发）⇒ **零新概念**；④ 载体 B 的「与静态边并存」口径与载体 A **不同**（见**裁定 5** 的**按载体分列表**）⇒ **MUST 在文档与错误提示里显著说明**（同一张图换一种写法 ⇒ 调用次数可能不同）；⑤ 提示词 §2.1「MUST NOT 把『命令列表』当作 fan-out 的必需载体」⇒ 两条载体**都不是**命令列表 ⇒ 不违反 | FR-001 · 裁定 1 · SC-002 / SC-008 / SC-012 · 上游对照 **P-04 / P-09 / P-12** · 澄清轮第 2 次 Q1 |
| **裁定 2** | **`Send` 的落点** | 候选：A **下一轮**执行（与 `goto` 同族）；B **本轮**内立即执行；C 另立第三类触发源 | **A** | ① 上游同款：`pregel/_algo.py:962-965` 逐字「SEND tasks, executed in superstep n+1」⇒ 与 `goto`（B9F1 裁定 1：下一轮）**同族** ⇒ 满足 H-1「MUST NOT 另造第三种跳转语义」；② B 会让 fan-out 任务的入参**读不到**产生节点本轮的写入（与静态边 / `goto` 的口径**不一致**）⇒ 破坏「触发判定与任务准备在轮内固定」的不变量（B7F1 契约 §4）；③ C 直接违反 H-1 / H-2 ⇒ 不可选 | FR-002 · 裁定 2 · SC-007 · 上游对照 **P-03** |
| **裁定 3** | **入参形态（提示词 §10 的风险项）** | 候选：A **arg 逐字替代**完整状态（不合并 · 不过滤）；B arg 与完整状态**合并**；C arg 与完整状态**并存**（节点收到两个来源） | **A** | ① **上游同款**（实测 **E-03 / E-04**：目标只看到 arg 的 key ⇒ 上游是**替代**不是合并）⇒ 原则 XI「上游有同款实现 ⇒ 照抄」；② B 会让「同一目标被调用 N 次」时每次都**掺进**同一份状态 ⇒ N 次调用的入参**不再相异** ⇒ map-reduce 的前提（每次不同输入）被削弱；③ C 需要**两个入参通道**（协议层新增）⇒ 零收益 + 破面；④ 提示词 §10 逐字要求「spec 阶段必须把它**写死**」⇒ 此处**写死** | FR-003 · 裁定 3 · SC-006 · 上游对照 **P-05** · 澄清轮 Q1 |
| **裁定 4** | **多次调用的粒度** | 候选：A **N 次独立调用**（N = `Send` 条数）；B 同一目标**合并成一次**（去重）；C 同一目标**串行**依次调用 | **A** | ① 上游同款（实测 **E-01**：两次调用 · 各自入参）⇒ 照抄；② B 会**丢掉**调用次数 ⇒ 「N 个任务 ⇒ N 次处理」这一 map-reduce 前提消失；③ C 与上游的**同轮并发**（实测 **E-06**）分叉 ⇒ 且会让「N 个任务」被串行化 ⇒ 与 B12F1 的并发口径分叉 | FR-004 · 裁定 4 · SC-005 · 上游对照 **P-06** / **P-08** |
| **裁定 5** | **普通边与 `Send` 混合 ⇒ 按载体分列（载体 A 叠加 · 载体 B `Send` 胜出）** | 候选：A **同一对（产生者, 目标）至多触发一次 · `Send` 胜出**（全体载体）；B **叠加**（全体载体 · 上游 E-02 同款）；C **全取代**（产生节点的**全部**静态出边**都**不触发）；D **按载体分列**（A = 上游叠加 · B = `Send` 胜出） | **D** | ① **上游有答案 ⇒ 照抄**（原则 XI）：**载体 A**（`Command.goto` 装 `Send`）在上游是**叠加**（实测 **E-02**：目标被调用 2 次 · 一次标准入参 · 一次自定义）⇒ ⇒ 载体 A MUST 叠加（**P-10** · 差分 **D-33** 判词 SAME）；② **载体 B 在上游不存在**（节点返回 `list[Send]` ⇒ 上游抛错 · 实测 **E-07**）⇒ ⇒ **无上游同场景** ⇒ 落到**必须自研区 ③** ⇒ 由**验收脚本**判定：C18 用例里 `fan` **既有**静态边 `fan→worker`、**又**返回两个 `Send("worker", …)` ⇒ 而 `worker` 以 `state['n']` 取值 ⇒ 标准入参那次**必然** `KeyError` ⇒ ⇒ 载体 B MUST 是「`Send` 胜出」（**P-10b** · 差分 **D-37** 判词 DIFF · 偏离 **X-3**）；③ C（**全取代**）会让「产生者的其它静态目标」**静默不跑**（例如 `fan→join`）⇒ 失败形态**不可见** ⇒ **排除**；④ 两条载体在同一角落口径**不同** ⇒ **MUST 显著写进文档 / 人工验证记录**（用户在两种写法间迁移时须复查调用次数）；⑤ **多源屏障组（B7F4）不抑制**（**屏障语义优先**：抑制仅作用于 `(producer, target)` 的**单元素**静态边组；把屏障组一并抑制会让其它源**静默不跑**）⇒ **该例外已回写给 FR-006 / SC-005**（用户可见语义 MUST 住在 spec） | FR-006 · 裁定 5 · SC-005 · 澄清轮 Q3 · 上游对照 **P-10 / P-10b** · 偏离登记 **X-3** |
| **裁定 6** | **写入路径与归并顺序** | 候选：A **共用同一条合并路径**（C6）· 归到**目标节点名**名下 · 归并顺序 = **上游任务序**（标准触发任务按目标节点名序 → fan-out 任务按产生者任务序 · `Send` 序号 · **澄清轮第 2 次 Q2 拍板 A** · **分析轮补问 Q4 补齐：标准触发全部在前** · **2026-11-14 复核更正**）；B 为 fan-out 另写一条合并路径；C 归到一个「合成节点」名下 | **A** | ① 提示词 FR-004 逐字要求「共用**同一条**状态写入合并路径（C6）」⇒ B 直接违反（且 B9F1 裁定 4 的教训：「两条合并路径迟早分叉」）；② C 会让 fan-out 的写入与真实节点**分家** ⇒ B8F1 的 fresh 读复用前提**被破坏**（B9F1 裁定 16 同款理由）⇒ **排除**；③ 顺序 MUST **确定**且**与上游同款**（提示词 §10 · B12F1 裁定 3 / 15 · **P-13**）⇒ 上游 `apply_writes` 按任务路径排序（`_algo.py:253-256`）⇒ **标准触发任务（PULL）先按目标节点名序；fan-out 任务（PUSH）再按产生者任务序 + `Send` 序号** ⇒ **MUST NOT** 让完成时刻的竞态决定顺序 · **MUST NOT** 以目标节点名作为 fan-out 的首要键 | FR-005 · 裁定 6 · SC-008 / SC-009 · **P-13** |
| **裁定 7** | **`Send` 目标不存在** | 上游：**warning + 忽略**（`pregel/_algo.py:978` · 实测 **E-05**）。候选：A **显式失败**（`ValueError` · **同时点名产生者与目标** · 澄清轮第 2 次 Q3 拍板 **A**）；B 照抄上游的静默忽略 | **A** | ① 提示词 **§6 A3** 逐字要求「断言抛出异常且消息指明目标节点名（**不静默丢弃**该 `Send`）」⇒ B 直接违反；② 原则 XI ②（上游自身的静默忽略 ⇒ freegraph 保留**更严**的口径）⇒ **STRICTER** · **偏离登记 X-1**；③ 仓库既有范式是「显式失败优于静默」（B7F1 的 V-1 / V-2 / V-3 · B9F1 裁定 8）⇒ 一致；④ **消息内容属自研面**（上游**没有**失败消息可抄 ⇒ 必须自研区 ③）⇒ 由发起者拍板 ⇒ **同时点名产生者与目标**（原则 IV 可诊断性） | FR-007 · 裁定 7 · SC-003 · 澄清轮 Q2 · 澄清轮第 2 次 Q3 · 偏离登记 **X-1** |
| **裁定 8** | **并发与错误传播** | 候选：A **完全复用 B12F1** 的并发器 / 上限 / 首个异常 / 中断收集口径；B 自造一套「fan-out 专用」的并发与错误口径 | **A** | ① 提示词 §9 逐字要求「本 feature 与 B12F1 的并发语义**共同决定** fan-out 的并发行为（spec 中须写明二者关系）」⇒ 本条就是那处关系；② B 会产生**第二套**并发语义（「同名节点在不同轮里并发度不同」之类）⇒ 与 B12F1 的确定性承诺分叉；③ 上游同款（fan-out 任务与普通任务**同一个**线程池 · 实测 E-06）⇒ 照抄 | FR-009 · 裁定 8 · SC-010 / SC-011 · 上游对照 **P-08** |
| **裁定 9** | **载荷形态的失败信号** | 候选：A 空列表 ⇒ `TypeError` · 混合列表 ⇒ `TypeError` · 元素非 `Send` ⇒ `TypeError`；B 空列表 ⇒ **无操作**；C 混合列表 ⇒ 逐元素各按各的语义处理 | **A** | ① **空列表的语义必须无歧义**：`[]` 既可能是「空命令列表」（B9F1）也可能是「空 fan-out 载荷」⇒ 若两者都是「无操作」则**无法区分**；B9F1 已把空命令列表定为**失败**（**V-9** · 上游同款：`graph/state.py:1488-1492`）⇒ 保持一致 ⇒ **A**；② 混合列表的两种语义**互相矛盾**（一个元素「写状态」、另一个「派发任务」）⇒ C 会产生「一半执行」的中间态 ⇒ **排除**；③ 元素类型非法 ⇒ `TypeError`（B9F1 **V-10** 同族）⇒ 一致 | FR-008 · 裁定 9 · SC-012 |
| **裁定 10** | **保留名与哨兵目标** | `Send` 的 `node` 指向 `Command.PARENT` / `START` / `END` / 空串 ⇒ 行为？候选：A 分别按「v1 未实现（B27F1）/ 非法目标 / 非法目标 / 非法目标」**分开报错**；B 统一按「不在节点表」处理 | **A** | ① B9F1 裁定 7 已把「**写错了**（`ValueError`）」与「**合法但本版未实现**（`NotImplementedError`）」**分开** ⇒ 保持一致（可捕获性）；② `START` / `END` / 空串**都不是**可被调用的节点 ⇒ `ValueError`（与 B9F1 **V-13** 同族）；③ `__parent__` ⇒ **跨子图 `Send` 归 B27F1（v1）**（**C26**）⇒ `NotImplementedError`（点名 `__parent__` + 「B27F1（v1）· 当前未实现」）⇒ 与仓库既有用法同款（`interrupt()` 未接线时的 `NotImplementedError`）；⚠️ **历史基线**：旧措辞「子图属 v2」已被 2026-12-04 增量取代 | FR-007 · 裁定 10 · SC-013 · 增量 §B FR-031 |
| **裁定 11** | **`Send` 的类型落位 = L1（与 `Command` 同模块）· 澄清轮第 2 次 Q1 拍板 B** | `Send` 现在住在 `src/freegraph/_primitives.py`（**L2 单文件条目**），而运行期在 `src/freegraph/runtime/`（**L2 目录条目**）⇒ 跨条目同层 import ⇒ **G25 判红**（实测两个方向都 FAIL · 惰性 import 同样判红）。候选：A 迁入 `runtime/`（L2 目录条目内）；B 在 L1 加 `SendLike` **协议**（结构化判定）；C 运行时**鸭子类型**判定；D **迁入 L1**（`freegraph/contracts/types.py` · 与 `Command` 同模块） | **D** | ① **上游有答案 ⇒ 照抄**（原则 XI）：上游的 `Send` 与 `Command` **同在** `langgraph/types.py`（`:704`）且**公开** ⇒ ⇒ 选 D；② D 顺带**关闭上游对齐审计 P-05 的缺口**（「上游可装 `Send`」⇒ freegraph 不可）⇒ 并使 **`Command.goto` 能装 `Send`**（L1 的注解**可以**引用同模块的 `Send` ⇒ 不再有「协议层无法表达 · 运行期却能跑」的**协议 / 运行时分歧**）；③ B 会让运行期用**结构**判定而非**具体类**判定 ⇒ 任何带 `node` / `arg` 属性的对象都会被当成 `Send` ⇒ **术语纪律**受损（原则 VIII）⇒ **排除**；④ C 更弱 ⇒ **排除**；⑤ A（L2 目录条目内）虽能解决 G25，但与上游**分层不同款** ⇒ 在 D 被拍板后**不再需要**；⑥ 代价 = **破冻结面**（L1 符号面 **20 → 21** · `Command.goto` 注解 · 层注册表条目 · 立项书 §5.1 分层裁定）⇒ 走 v1.8.0「破冻结面的三条」（回溯修订 **F-1…F-14** + 对照表 **P-04 / P-11 / P-12** + **发起者追认**）| FR-012 · FR-014 · 裁定 11 · SC-014 / SC-015 · 回溯修订清单 **F-1…F-14** · 澄清轮第 2 次 Q1 |
| **裁定 12** | **条件边形态的交付边界** | 提示词 FR-001 逐字要求「MUST 支持**条件边**（及节点）返回 `Send`」⇒ 但 **B11F1 交付时** L2 的 `GraphSpec.conditional_edges` **恒空**（B7F1 的 **V-8** · **历史口径**）；B8F1 已交付（M2），条件边路由归 **B8F1**。候选：A 本 feature **实现**条件边路由；B 本 feature 只交付**节点返回**形态 + **接线**给 B8F1 | **B** | ① A **越界**（提示词 §8 与 B9F1 FR-022 的纪律：MUST NOT 越界实现下一棒）⇒ **不可选**；② 验收脚本的 C18 用例用的是**节点返回**形态 ⇒ 本 feature 的交付物**已能**满足「map-reduce 模式可运行」的小目标；③ 条件边形态 MUST 与节点形态**同款**（同一套落点 / 入参形态 / 失败信号）⇒ 由 B8F1 **接线**实现（宪法 v1.8.0）⇒ 本 feature 落**下游承接 D-1 / D-6** + FR-024；④ delta 仅补 `START` 条件边的**描述符导出**（§C.1），不含路由本体 | FR-001 · 裁定 12 · SC-002 · 下游承接 **D-1 / D-6** |
| **裁定 13** | **执行记录与版本口径** | fan-out 轮里同一节点被调用 N 次 ⇒ `executed` / `node_writes` / 执行版本怎么记？候选：A `executed` **逐次列出**（可重复）· `node_writes` 归目标节点名下（值序列按 **TaskId 序**）· 执行版本按**成功执行次数**递增（+N）；B `executed` **去重**（节点名各一次）· 版本 +1 | **A** | ① 上游同款：`snapshot.tasks` **每个 PUSH 任务各一条** ⇒ 「执行了几次」在上游是**可数**的 ⇒ B 会把「N 次调用」压成「1 次」⇒ 判据不可判定；② `SuperStepResult` 的**字段数与类型**（四字段）**零改动** ⇒ 只是**口径补充**（B12F1 裁定 22 的「成员口径」同理）⇒ **不破冻结面**；③ 版本 +N ⇒ 边触发源的「一轮内至多触发一次」不变量**不受影响**（消费时取当时的版本）⇒ 可判定 | FR-010 · 裁定 13 · SC-005 / SC-009 |
| **裁定 14** | **「一次返回里既 fan-out 又写状态」** | 候选：A **不支持**（一个返回值只能是一种形态）；B 支持「`Send` 与 dict 混合的列表」（载体 B 内混装）；C **照抄上游**（载体 A：`Command(goto=[Send…], update={…})`） | **C** | ① **上游有答案 ⇒ 照抄**（原则 XI）：上游**能**在一次返回里既派发又写入（实测 **E-08** ⇒ 产出 `{'messages': ['from-fan', 'w1', 'w2']}`）⇒ ⇒ 载体 A MUST 支持（**P-12** · 差分 **D-36** 判词 SAME）；② B 的混合列表**语义互相矛盾**（裁定 9 已排除）⇒ **排除**；③ A 在澄清轮第 2 次被**取代**；④ **载体 B 仍不支持**（一个返回值只能是一种形态）⇒ 需要「既 fan-out 又写状态」的用户 MUST 用**载体 A**（上游同款）或拆成两个节点 ⇒ **文档 MUST 显著说明**（两载体的这一差别）| FR-001 · FR-005 · 裁定 14 · SC-008 · 上游对照 **P-12** · 澄清轮第 2 次 Q1 |

#### 引文差异（提示词初稿 vs 上位文档 / 仓库现状）

| # | 差异 | 处置 |
|---|---|---|
| **差异 ①** | 提示词 §3 P1 / §6 A1 逐字说「**条件边**返回 2 个 `Send`」；而验收脚本 `harness/demo/graph_core.py` 的 C18 用例是「**节点** `fan` 返回 `list[Send]`」+ 一条静态边 `fan→worker` | **裁定 5 / 裁定 12**：以**验收脚本**为准（原则 III）⇒ 本 feature 交付**节点返回**形态；「条件边返回」由 **B8F1** 承接（**D-1**）⇒ FR-001 / 裁定 12 |
| **差异 ②** | 提示词 §2 说「`Send` 与静态边的区别：静态边总是用**同一份状态**调用 `dst`」；而上游的 `Send` 是**替代**状态（实测 E-03 / E-04）⇒ 「替代」比「不同份」更强 | **裁定 3**：入参形态**写死**为「arg 逐字替代标准入参」⇒ FR-003 |
| **差异 ③** | 提示词 §2.1 逐字说「上游的 fan-out 是**一条** `Command` 的 `goto` 里放**多个** `Send`」⇒ 而 freegraph 初版的 `Command.goto` **不能**装 `Send`（L1 无法引用 L2 的类型）⇒ **初版判为「换载体 + 显式失败」** | **裁定 1（澄清轮第 2 次改判）**：**双载体** ⇒ 上游写法**照抄支持**（`Command.goto` 可装 `Send`）· 节点返回形态**同时保留**（验收脚本锁定）⇒ FR-001 · 上游对照 **P-04 / P-12** · 偏离 **X-2 已消解** |
| **差异 ④** | 提示词 §7 逐字说「`Send` 的**类型**在 B1F1 冻结（`freegraph.graph` 门面导出）」；而类型定义住在 `src/freegraph/_primitives.py`（**L2 单文件条目**）⇒ 运行期**无法** import 它（G25）⇒ 初版判为「迁入 `runtime/`（L2 目录条目内）」 | **裁定 11（澄清轮第 2 次改判）**：类型定义**迁入 L1**（`freegraph/contracts/types.py` · 与 `Command` **同模块** ⇒ 照抄上游）· 门面从 L1 转出 ⇒ **导出名不变 + `graph.Send is contracts.Send`（同一类对象）**；字段 / 构造 / 哈希形态逐字不变 ⇒ FR-012 / FR-014 · 破冻结面 **F-1…F-14** · 偏离 **X-4 已消解** |
| **差异 ⑤** | 提示词 §9 说「证据门禁：与 LangGraph `Send` 的对应须标注源码行号（`langgraph/types.py:704-720`）」；而实测的 `Send` **类定义**在 `:704`、**类体**到 `:792` ⇒ `:704-720` 只是类定义的**前段** | **FR-015**：逐条标注**实际**行号（`types.py:704-792` · `__init__` `:757-776` · `_control_branch` `graph/state.py:1749-1775` · PUSH 任务 `pregel/_algo.py:962-965` · 静默忽略 `:978`）⇒ 换版本 MUST 重新核实 |
| **差异 ⑥** | 提示词 §4 FR-001 逐字说「MUST 支持**条件边**（及节点）返回 `Send`」；而条件边路由**尚未实现**（`GraphSpec.conditional_edges` 恒空 · **V-8** · 归 B8F1 / M2） | **裁定 12**：本 feature 交付节点形态 + **接线**给 B8F1 ⇒ FR-001 / FR-024 · 下游承接 **D-1 / D-6** |
| **差异 ⑦** | 提示词 §4 FR-005 / FR-006 要求「明确『目标不存在』与『普通边与 `Send` 混合』的行为并写死」；提示词未给出候选 | **裁定 5 / 裁定 7**（分别给出候选与理由）⇒ FR-006 / FR-007 |
| **差异 ⑧** | 提示词 §8 说「不实现 `Send` 与 checkpoint 的 pending writes 持久化（属 B14F1）」；但本 feature **产出**的 pending writes **归属与顺序**必须**先定死**（否则 B14F1 持久化的是未定义序） | **FR-005**（归属 + 归并顺序**写死**）⇒ 下游承接 **D-3**（B14F1 MUST NOT 另立载体） |
| **差异 ⑨** | **分析轮（2026-11-14）发现**：初版 spec 的归并顺序第二级键写作「产生**该任务**的节点名序」⇒ 对**标准触发任务**（由**别的**节点经边触发）**无定义** ⇒ 该留白由 plan 的 **D-01** 单方面冻结为「空标签 ⇒ 标准在前」 | **分析轮补问 Q4（2026-11-14）落定**（**推荐项** · 经发起者授权）⇒ **回写 FR-005**（该口径**用户可见** ⇒ MUST 住在 spec 层）⇒ **2026-11-14 复核更正**为**上游任务序**（标准触发任务**全部**在前 · `_algo.py:253-256` · **P-13**）⇒ plan **D-01** / data-model §3.3 随之对齐 |

---

### 需求 ↔ 成功标准 追溯表

> 判据编号沿用提示词 §6（**A1–A3**）；既有门禁编号沿用 **G1–G30**（**勿与 A 编号混义**）。

| FR | 主题 | 对应 SC | 主要判据 |
|---|---|---|---|
| FR-001 | fan-out 载体（**双载体**：`Command.goto` 装 `Send` + 节点返回 `list[Send]`） | SC-002 / SC-004 / SC-012 / SC-008 | 两种载体都被接受 · 非法形态显式失败 · 既有形态零影响 |
| FR-002 | `Send` 的落点 = 与静态边 / `goto` 同族的下一轮任务（派发任务，不消费触发源版本） | SC-007 | 下一轮被执行 · 本轮内执行 == 0 |
| FR-003 | 入参形态 = arg 逐字替代 | SC-001 / SC-006 | 入参逐字相等 · 合并出现 == 0 |
| FR-004 | N 次独立调用 | SC-001 / SC-005 | 次数 == `Send` 条数 · 各次入参正确 |
| FR-005 | 共用合并路径 + 归属 + 归并顺序 + 派发与写入同时生效 | SC-008 / SC-009 | 未知 key 报错 · 顺序确定 · `goto`+`update` 同时生效 |
| FR-006 | 混合调度语义（**按载体分列**：B 抑制标准触发 · A 叠加） | SC-005 | 标准触发至多一次 · fan-out 次数 == `Send` 条数 · 其它目标叠加 |
| FR-007 | 目标可判定（不存在 / 保留名 / 哨兵） | SC-003 / SC-013 | 显式失败率 == 100% · 消息点名 |
| FR-008 | 载荷形态合法 | SC-012 | 空列表 / 混合 / 非 `Send` ⇒ `TypeError` |
| FR-009 | 并发语义同 B12F1 | SC-010 / SC-011 | 上限生效 · 首个异常口径一致 |
| FR-010 | 执行记录与版本口径 | SC-005 / SC-009 / SC-022 | `executed` 逐次列出 · 版本 +N |
| FR-011 | 轮次原子性覆盖 fan-out | SC-011 | 出错后逐字相等 · 版本不推进 |
| FR-012 | 层纪律 + `Send` 的类型落位 = **L1** | SC-014 / SC-015 | L2 → L3/L4/L5 边数 == 0 · 门面导出不变 · 类型与 `Command` 同模块 |
| FR-013 | 依赖隔离 · 零出站 | SC-021 | 上游导入 == 0 · 出站 == 0 |
| FR-014 | 导出面（**三处经特批的 L1 变更**：`Send` 符号面 / `Command.goto` 注解 / `NodeFunc` 返回联合） | SC-015 | 符号面差异 == 0（除已特批的 L1 变更）· 矩阵零新增行 |
| FR-015 | 上游行号纪律 | SC-018 | 带版本 + 行号的比例 == 100% |
| FR-016 | 人工验证记录（含追认文字） | SC-017 / SC-020 | 五段式齐全 · 来源覆盖 == 100% |
| FR-017 | 纯单元可测 · 覆盖率 | SC-016 | 行 / 分支覆盖率 == 100% |
| FR-018 | 署名头与文档纪律 | SC-018 | 署名头覆盖率 == 100% |
| FR-019 | 差分场景组落地 | SC-019 | **D-29…D-37 + D-145…D-147** 落盘 · CI 真跑 |
| FR-020 | 不越界 | SC-015 / SC-007 | 越界实现数 == 0 |
| FR-021 | 零新增门禁编号 | SC-015 | 门禁总数 == 30 且连续 |
| FR-022 | 破冻结面的回溯修订（**F-1…F-34**；F-1…F-14 由本 feature 追认；F-15…F-34 的下游落地/追认归各 owner） | SC-020 | 清单齐全 · 追认/登记分工明确 |
| FR-023 | 确定性 · 可复现 | SC-009 | 重复 ≥ 3 次逐项相等 |
| FR-024 | 条件边形态的接线 | SC-002 | B8F1 提示词初稿命中 == 1 条 |

**2026-12-04 增量追溯（FR-025…FR-033 ↔ SC-023…SC-029）**

| FR | 主题 | 对应 SC | 主要判据 |
|---|---|---|---|
| FR-025 | `Send` 载体（可变 / 可哈希 / 三字段 / `timeout`） | SC-023 | 载体断言 100% · `arg` 不可哈希 ⇒ `hash` 抛 `TypeError` |
| FR-026 | `Command.goto` 缺省 `()` 与三值区分 | SC-024 | 四写法载体值 · 运行期同义 · `Command()` 合法 |
| FR-027 | 公开符号面冻结 23 · 本轮零新增符号 | SC-025 | 集合相等 == 23 · 新增数 == 0 |
| FR-028 | fan-out 任务元数据（`producer_task_id` / `send_index` / `timeout`） | SC-026 | 三键恒在 · timeout 不静默丢 |
| FR-029 | fan-out 描述符导出契约（5 键 · 多路径） | SC-027 | 本地段 T100 / 跨 feature 段 T107 · 字段齐备 · JSON-safe · 运行期 arg 不变 |
| FR-030 | `arg` 的 best-effort JSON-safe 投影 | SC-027 | 非 JSON / 循环引用也导出 · `repr` 兜底 |
| FR-031 | `Send.node == PARENT` 归 B27F1（v1） | SC-028 | 消息点名 B27F1 · 无 v2 |
| FR-032 | v1 runtime / export 缺口 owner 与验收 | SC-028 | 逐条 owner · 无 v2 |
| FR-033 | 回溯修订登记（2026-12-04 spec 轮历史边界） | SC-029 | 文件逐项登记 · 该历史轮源码 / 测试 / plan 改动 == 0 |

> **反向覆盖（增量）**：SC-023 只挂 FR-025 · SC-024 只挂 FR-026 · SC-025 只挂 FR-027 ·
> SC-026 只挂 FR-028 · SC-027 只挂 FR-029 / FR-030（本地段 T100 · 跨 feature 段 T107）· SC-028 只挂 FR-031 / FR-032 ·
> SC-029 只挂 FR-033 —— 无空缺；**每条 FR 至少挂 1 条 SC · 每条 SC 至少挂 1 条 FR**
> （**FR 33 条 · SC 29 条**）。

> **反向覆盖（历史基线）**：SC-001 只挂 FR-003 / FR-004 · SC-003 只挂 FR-007 · SC-004 只挂 FR-001 ·
> SC-006 只挂 FR-003 · SC-010 只挂 FR-009 · SC-012 只挂 FR-008 / FR-001 · SC-013 只挂 FR-007 ·
> SC-014 只挂 FR-012 · SC-016 只挂 FR-017 · SC-018 只挂 FR-015 / FR-018 · SC-020 只挂 FR-016 /
> FR-022 · SC-021 只挂 FR-013 · SC-022 只挂 FR-010 —— 无空缺；
> **每条 FR 至少挂 1 条 SC · 每条 SC 至少挂 1 条 FR**（**FR 24 条 · SC 22 条** · 2026-11-14 口径）。

---

### Key Entities

> **2026-12-04 增量标注**：`Send` 的实体定义已按 B1F1 2026-12-03 改为**可变 + 可哈希 + 三字段**；
> 下文该条已改为「历史注记 + 现行口径」。新增的 **fan-out 描述符**见增量 §C。

- **`Send`（fan-out 载荷）**：**可变 + 可哈希**的记录（`node` / `arg` / `timeout` **三字段**；
  `timeout: TimeoutPolicy | None` 为 **keyword-only**）——⚠️ **历史基线（2026-11-14）**：旧口径为
  「不可变记录（`node` / `arg` 两字段）」⇒ **已被 B1F1 2026-12-03 取代**（见增量 §B FR-025）。
  **类型**在 **L1**（与 `Command` 同模块 ·
  `freegraph/contracts/types.py` · 门面再导出为 `freegraph.graph.Send`），**运行期语义**由本 feature 交付
  （`node` = 目标节点名 · `arg` = **逐字**传给目标节点的入参）。
- **fan-out 载荷**：节点（或条件边）返回的 `Send` / `list[Send]` / `tuple[Send, ...]` —— **N 个 `Send` ⇒ N 个
  fan-out 任务**（保序）；**MUST NOT** 与「命令列表」混谈。
- **fan-out 任务**：由一个 `Send` 产生的**独立**节点调用 —— 在**下一轮**执行 · 入参 = arg 逐字 ·
  写入归**目标节点名**名下 · 与普通调用**共用同一条**合并路径（C6）。
  **内部 / 持久化标识**：结果槽与次序键用 **TaskId（`int`）**；持久化 `task_id` = **节点名**（标准任务）或
  **`f"{节点名}:{TaskId}"`**（fan-out 任务 · **F-13**）⇒ 同一节点 N 个任务**各自唯一**。
- **边触发源**：使节点被触发的东西（标识 `("e", 源节点名)`）—— **静态边** · **`Command.goto`**
  （B9F1）。⚠️ **fan-out 任务不是边触发源**：它是**派发任务**（下一轮落点与 `goto` 同族 ·
  **不消费触发源版本**）⇒ **MUST NOT** 登记为 `("e", 源节点名)`（**F-14 / M1**）。
- **动态边表（`dynamic_edges`）**与**fan-out 表**：调度状态里的两处**运行期**记录 ——
  前者记「源节点最近一次执行的跳转目标」（B9F1 · 裁定 12）· 后者记「**产生者任务**最近一次执行
  产生的 fan-out 载荷」（键 = **TaskId**，同一节点在一轮内执行多次时**各次任务分别记录**；
  载荷**另带 `producer` = 产生者节点名** ⇒ 载体 B 抑制按 `(producer, target)` 匹配）⇒
  两者**同生命周期**（产生者任务**再次执行**即**整体替换**；fan-out 载荷在下一轮**消费后清空**）。
- **归约器（reducer）**：通道的合并语义 —— fan-out 的 N 次写入按**归并顺序**逐条归约（C2 / C6）。
- **归并顺序（写入合并的次序键 · 澄清轮第 2 次 Q2 拍板 A · 2026-11-14 复核更正）**：
  **上游任务序** = **（标准触发任务按目标节点名序）→（fan-out 任务按产生者任务序 · 载荷内的
  `Send` 序号）** —— **标准触发任务全部先于 fan-out 任务** ⇒ **可复现**（**MUST NOT** 由
  完成时刻的竞态决定；**MUST NOT** 以目标节点名作为 fan-out 的首要键）。
- **无效更新错误（`InvalidUpdateError`）**：**L1 契约层**冻结的**显式失败**信号 ——
  节点写入了状态 schema 中不存在的 key（**C6** · 结构化字段 `invalid_keys`）。

---

### Out of Scope

> **2026-12-04 增量标注**：下列 ① `Send` 类型变更、② 子图 / `PARENT`、③ async、④ 可观测面
> 四条旧口径**已被本增量替代**（见增量 §B / §E）。当前口径：`Send` 载体**已由 B1F1 关闭**；
> 子图 / `PARENT` 归 **B27F1（v1）**；async 归 **B30F1（v1）**；B11F1 **必须**给出 fan-out
> 任务 / 事件的**导出数据契约**，落盘与第三方对接由 **B18F1 / B19F1 / B20F1 / B20F2 / B35F1**
> 承接。**v1 spec 中不得再把 runtime 能力写成「v2」。**

- **条件边路由** —— 属 **B8F1**（M2）；本 feature 只交付**节点返回**形态 + 接线（**D-1 / D-6**）。
- **`Send` 的类型变更**（可变性 / 哈希性 / `timeout`）—— ⚠️ **历史基线（2026-11-14）**：旧口径为
  「属上游对齐批次 P3-8」；**已于 2026-12-03 由 B1F1 关闭**（`Send` 已可变 / 可哈希 / 带 `timeout`；
  `TimeoutPolicy` 已公开）。本轮**不再重复改载体**。
- **子图与 `Command.PARENT` 的跨层 fan-out** —— 归 **B27F1（v1 · 第 22 步）**（**C26**）；本 feature 对
  `Send(Command.PARENT, …)` **显式失败**并**点名 B27F1（v1）**；⚠️ **不得写 v2**。
- **async** —— 归 **B30F1（v1 · 第 29 步）**；⚠️ **不得写 v2**。
- **`recursion_limit`** —— 属 **B13F1**（下游承接 **D-2**）。
- **checkpoint 与 pending writes 的持久化** —— 属 **B14F1**（下游承接 **D-3**）。
- **LangChain 的 `defer` / `task` 机制** —— 归 **B28F1（v1）** / 不引入上游私有机制。
- **可观测面的落盘与第三方对接**（OTLP / LangFuse / trace 存储）—— 归 **B19F1 / B20F1 / B20F2 /
  B21F1 / B35F1**；⚠️ **但 B11F1 MUST 给出 fan-out 描述符的字段契约与 JSON-safe 投影**（增量 §C），
  **MUST NOT** 只写「归 B19F1」而不给字段。
- **`compile()` / `invoke()` / `stream()` 的对外 API** —— 属 **B7F2 / B7F3 / B8F2**。
- **`StateGraph` 构建器** —— 属 **B6F1**（下游承接 **D-6**）。
- **「载体 B（节点直接返回 `list[Send]`）既 fan-out 又写状态」** —— **不支持**（一个返回值只能是一种形态）⇒
  需要该能力的用户 MUST 用**载体 A**（`Command(goto=[Send…], update={…})` · 上游同款 · 裁定 14）。
- **API 兼容矩阵新增行 / `THIRD_PARTY_NOTICES` 变更** —— 属 **B24F1**；本 feature 零新增行。
- **新增门禁编号** —— 既有 **G1–G30** 恒成立。

---

## Success Criteria *(mandatory)*

> **2026-12-04 增量标注**：SC-001…SC-022 是 **2026-11-14 历史基线**；**SC-014 / SC-015**
> 已在原处按 B1F1 2026-12-03 改为现行口径；新增判据 **SC-023…SC-029** 见增量 §B。

### Measurable Outcomes

- **SC-001（验收判据 A1 · map-reduce 模式可运行）**：在**纯 fan-out 用例（不含静态边叠加）**中，
  目标节点的执行次数 == **`Send` 的条数**的比率 == **100%**；各次收到的入参**逐字等于**各自 `arg`
  的比率 == **100%**；「载荷里指向同一目标的多个 `Send` 被**合并成一次**调用」的现象出现次数 == **0**。
  ⚠️ **含静态边叠加**时以 **SC-005** 为准（载体 A 为 N+1 次），本项**不覆盖**该混合场景。
- **SC-002（验收判据 A2 · 产出按归约器汇合）**：fan-out 产出的状态按归约器汇合后，最终值
  == **两次产出的归约结果**的比率 == **100%**；「产出丢失」的现象出现次数 == **0**；
  「同一份图重复执行 **≥ 3** 次 ⇒ 汇合结果**逐项相等**」的断言成立率 == **100%**；
  **两种载体**（`Command.goto` 装 `Send` / 节点返回 `list[Send]`）产出的汇合结果**逐项相等**的比率 == **100%**。
- **SC-003（验收判据 A3 · 目标不存在 ⇒ 明确报错）**：`Send` 的目标不在节点表时**显式失败**
  （异常类型可判定 + 消息**点名**该目标节点名）的比率 == **100%**；消息**同时点名产生者节点**的
  比率 == **100%**（澄清轮第 2 次 Q3 拍板 **A**）；「静默丢弃该 `Send`」的
  现象出现次数 == **0**；「流程照跑完但目标没跑」的用例数 == **0**。
- **SC-004（无 `Send` 时行为不变）**：既有静态边 / `Command` 用例在引入 `Send` 之后的
  **零改动**通过率 == **100%**（既有断言**一条不删**）；因本 feature 导致既有断言变红的条数 == **0**。
- **SC-005（混合调度语义可判定 · **按载体分列**）**：
  ① **载体 B**：同一对（产生节点, 目标节点）的**单元素静态边**标准触发在一轮内发生次数 **≤ 1**；
  被 `Send` 覆盖的目标其**标准入参**调用次数 == **0**（**fan-out 调用次数仍 == 该对 `Send` 的条数**，
  **不受「至多一次」限制**）—— ⚠️ **例外：多源屏障组（B7F4）的目标不受本项约束**
  （屏障组的标准入参那次**照常发生** · 见 FR-006 的屏障例外）；
  ② **载体 A**：同一对的**标准触发 + 自定义 fan-out 调用**同时发生（目标被调用 **N+1** 次：
  一次标准入参 · N 次自定义；单 `Send` 时 = **2** 次）的比率 == **100%**；
  ③「产生节点的**其它**静态目标未被触发」的现象出现次数 == **0**（叠加**未被破坏**）；
  ④「其它 producer 的静态边被误抑制」的现象出现次数 == **0**（抑制按 `(producer, target)` 精确匹配）；
  ⑤ **同一产生者一轮内多次执行且载体混合**（部分载体 B、部分普通 `dict`，**或 A / B 同时出现**）
  ⇒「任一载体 B 执行即抑制该 `(producer, target)` 单元素边组」的判定成立率 == **100%**；
  「全部为标准执行却被抑制」的现象出现次数 == **0**；载体 A 的 `Send` 任务仍全部派发
  （见 FR-006 · T052）。
- **SC-006（入参形态写死）**：**fan-out 调用**的目标收到的入参**逐字等于**其 `arg` 的比率 == **100%**；
  「入参与图状态**合并**」的现象出现次数 == **0**；「入参被按订阅集**过滤**」的现象出现次数 == **0**。
  ⚠️ **标准触发调用**（载体 A 的静态边那次）**不计入本项**；其入参按 FR-003 / C5 的稀疏状态口径。
- **SC-007（落点 = 下一轮 · 一次性载荷）**：fan-out 任务在**产生它的下一轮**被执行比率 == **100%**；
  「fan-out 任务在产生它的那**同一轮**内被执行」的现象出现次数 == **0**；
  「fan-out 任务在**再下一轮**被**重复触发**」的现象出现次数 == **0**（载荷消费后清空）；
  「产生者再次执行且不再产生 `Send` ⇒ 旧 fan-out 仍触发」的现象出现次数 == **0**；
  「fan-out 任务因目标订阅的通道**都无值**而不执行」的现象出现次数 == **0**
  （**不触发有值门槛** · 与静态边同款 · FR-002）。
- **SC-008（写入路径共用 + 派发与写入同时生效）**：fan-out 的写入与普通写入**走同一条合并路径**的比率 == **100%**；
  fan-out 写入含**未知 key** 时抛 `InvalidUpdateError` 的比率 == **100%**（与普通写入**同款**）；
  **覆盖型通道同轮多写** ⇒ **显式失败**的比率 == **100%**（与普通写入**同款** · FR-005）；
  fan-out 的写入在 `node_writes` 里归到**目标节点名**名下的比率 == **100%**；
  归约型通道的归约顺序 == **上游任务序**（**标准触发任务按目标节点名序 → fan-out 任务按
  产生者任务序 · 载荷内 `Send` 序号**）的比率 == **100%**
  （**标准触发任务全部排在 fan-out 任务之前** · 上游 `pregel/_algo.py:253-256` 的路径排序）；
  「以目标节点名作为 fan-out 首要排序键」的现象出现次数 == **0**；
  `Command(goto=[Send(...), ...], update={...})` ⇒ **写入生效**与**派发生效**两条断言**同时**成立的比率 == **100%**
  （上游同款 · 实测 **E-08**）；「因派发而吞掉写入」或「因写入而吞掉派发」的现象出现次数 == **0**。
- **SC-009（确定性 · 可复现）**：同一份规格重复执行 **≥ 3** 次 ⇒ 最终状态、执行序列与写入归并顺序
  **逐项相等**（差异 == **0**）；两次**独立**运行之间**互不影响**的比率 == **100%**。
- **SC-010（并发语义同 B12F1）**：fan-out 的 N 次调用与同轮其它任务**共享**并发上限的比率 == **100%**
  （`max_concurrency=1` ⇒ N 次调用**全部发生**且**不重叠**；`max_concurrency=N` ⇒ N 次调用
  **可重叠**）；fan-out 轮**另立**并发口径的实现数 == **0**。
- **SC-011（失败传播与原子性）**：fan-out 轮里某个调用抛错 ⇒ 抛出的异常**是原对象**
  （`caught is raised_by_node`）的比率 == **100%**；**多个任务同时失败**时，抛出的是
  **TaskId 序最靠前**者的原对象的比率 == **100%**（标准任务在前 · fan-out 任务在后 · **F-14**）；
  出错后**全部**通道的值与**本轮开始前**逐字相等的比率 == **100%**；通道的**写入版本未推进**
  的比率 == **100%**；「一部分通道已更新、一部分没更新」的用例数 == **0**；
  **N 个同节点中断记录可区分、恢复值按任务匹配**的比率 == **100%**（**F-13**）。
- **SC-012（载荷形态非法 ⇒ 显式失败）**：载体 B 的空列表 / 空元组 / 混合列表 / 元素非 `Send`，以及载体 A 的
  `goto` 槽位里的非法元素（非 `str` / 非 `Send`）⇒ **显式失败**（内置 `TypeError`）的比率 == **100%**；
  「静默忽略」的用例数 == **0**；
  **合法**的载体（`Command(goto=Send(...))` / `Command(goto=[Send(...), ...])` / 节点返回
  `Send` / `list[Send]` / `tuple[Send, ...]`）⇒ **被接受**且产出 fan-out 任务的比率 == **100%**。
- **SC-013（保留名与哨兵目标）**：`Send(Command.PARENT, …)` ⇒ `NotImplementedError`
  （消息点名 `__parent__` 与「跨子图 `Send` 归 **B27F1（v1）** · 当前未实现」；**MUST NOT** 出现「v2」）的比率 == **100%**；
  `Send` 指向 `START` / `END` / 空串 ⇒ `ValueError` 的比率 == **100%**；
  保留名 / 哨兵 / 形态非法的失败消息 MUST **点名出错槽位与取值**（如 `node` / `__parent__` / `__start__` / `__end__` / 空串 / 类型名）的比率 == **100%**；
  「与『目标名不存在』的失败信号**不可区分**」的现象出现次数 == **0**。
- **SC-014（层纪律 · 2026-12-04 现行）**：L2 → L3 / L4 / L5 的依赖边数 == **0**；
  L2 → `freegraph._primitives` 的 import 次数 == **0**（该模块已删除）；
  L2 → `freegraph.contracts`（L1）的 import **方向合法**（L2 → L1 允许）的断言成立率 == **100%**；
  `Send` 的类型定义住在 **L1**（`freegraph/contracts/types.py`）且**与 `Command` 同模块**的断言成立率 == **100%**；
  **`freegraph.graph.Send is freegraph.contracts.Send`**（**同一类对象**）且门面**导出名不变**的断言成立率 == **100%**；
  **（载体字段 / 哈希细节见 SC-023）**。
- **SC-015（结构纪律 · 2026-12-04 现行）**：L1 符号集细节见 **SC-025**；门面 **8** 符号面 / `freegraph.runtime.__all__` **23** 个符号 /
  `THIRD_PARTY_NOTICES` 的差异 == **0**；**L1 符号集 / 三处特批变更的集合相等断言见 SC-025**；
  API 兼容矩阵**零新增行**且**除 `Send` / `Command` / `NodeFunc` / `TimeoutPolicy` 及 F-16 点名的陈旧口径行外**其余行的差异 == **0**
  （上述行的**事实性措辞更新** MAY；`TimeoutPolicy` 行仅补「B11F1 导出引用 / 执行归 B29F1」· 等价程度不变）；
  既有门禁编号总数 == **30** 且**连续无跳号**；**越界实现数 == 0**；**本轮新增公开符号数 == 0**。
- **SC-016（可测性 · 覆盖率）**：新增代码的**行 / 分支覆盖率 == 100%**；
  「不经由 `StateGraph` / `compile()` / `invoke()`」的纯单元用例数 ≥ **1**。
- **SC-017（人工验证记录）**：`harness/verification/B11F1/manual-verification.md` **存在**且
  **五段式**小节齐全；**来源覆盖表 MUST 逐项**：`A1–A3` + `SC-001…SC-029` + `FR-001…FR-033` **每项一行**，
  每行 MUST 给出**来源任务 / 测试 / 实测输出**（按区间概括 `SC-001…SC-022` 视为**不合格**）；
  覆盖率 == **100%**（无来源项数 == **0**）；未实跑的项 MUST 显式记入「遗留问题」（伪造输出数 == **0**）。
  ⚠️ **判定覆盖偏离（宪法 v1.13.0 迁移条款）**：本 feature 为 2026-11-14 已实现历史特性，当轮未建立
  `test_b11f1_manual_record_guard.py`；按迁移条款「已实现特性 MUST NOT 因本条被回溯改写、同类缺口 MUST 以
  偏离登记补齐」，该缺口 MUST 在 `manual-verification.md` 的「判定覆盖偏离登记」显式留痕（**不重写历史任务**）。
  **消除落点**：T107 MUST 创建并运行 `tests/runtime/test_b11f1_manual_record_guard.py`（五段式 + **逐项**来源覆盖表 +
  判定覆盖偏离登记 + 追认文字，且不含「待填」；守卫 MUST 断言表行覆盖 33 FR / 29 SC / A1–A3）。
- **SC-018（文档纪律）**：本 feature 的新源文件**署名头覆盖率 == 100%**；
  上游引用标注**版本 + `路径:行号`**的比例 == **100%**（凭记忆沿用的引用数 == **0**）。
- **SC-019（差分场景组）**：`tests/differential/parity_probe.py` 中本 feature 的差分场景
  （**D-29…D-37 + D-145…D-147**）**全部存在**且**判词齐备**
  （SAME / STRICTER / DIFF）的比率 == **100%**；
  CI 的 Linux 全量档**真跑**该探针（上游缺席 ⇒ **skip**，**MUST NOT** 判失败）。
- **SC-020（破冻结面 + 发起者追认 · 2026-12-04 归属修正）**：回溯修订清单（**F-1…F-34**）**逐条登记 / 落地**的比率 == **100%**；
  其中 **F-1…F-14** 由本 feature **2026-11-15 的唯一一次破冻面追认**覆盖；
  **F-17…F-26** 中由本 feature **自闭合**的合同 / manual / tests / plan-tasks 项（F-17 / F-18 / F-22 / F-23 / F-24 / F-25 / F-26；
  F-19 / F-20 由 B2F1 / B2F2 owner 收口，B11F1 只核验）由 **T102 / T103 / T104 / T105 / T107** 收口；**F-15 / F-16 / F-21 / F-27…F-34**
  的冻结面实测 / 落地 / 追认分别归对应 owner
  （F-15 → B18F1 / B19F1 / B20F1 / B20F2 / B35F1；F-16 / F-21 / F-32 → B24F1；
  **F-27 → B18F1 / B35F1**；F-28…F-31 → B19F1 / B20F1 / B20F2 / B21F1 / B35F1；
  F-33 → B8F1 / B13F1 / B14F1 / B15F1；F-34 → B27F1 / B29F1 / B30F1 / B34F1 / B35F1 / B25F1），
  B11F1 只负责**契约 / 登记 / 接线**；「本 feature 第二次追认」的发生次数 == **0**；
  追认文字落在 `harness/verification/B11F1/manual-verification.md` 的存在率 == **100%**；
  「未追认即合入」的发生次数 == **0**。
  ⚠️ **判定覆盖偏离（宪法 v1.13.0 迁移条款）**：同 SC-017，历史人工门禁类判据未建自动守卫；该缺口
  MUST 在 `manual-verification.md` 的「判定覆盖偏离登记」显式留痕，**不回溯改写历史任务**。
  **消除落点**：T107 MUST 创建并运行 `tests/runtime/test_b11f1_manual_record_guard.py`（覆盖 SC-017 / SC-020）。
- **SC-021（依赖隔离 · 零出站）**：内核路径 `src/freegraph/**` 对 `langgraph` / `langchain*` /
  `langsmith` 的导入次数 == **0**；环境变量读取次数 == **0**；出站次数 == **0**；零文件 I/O。
- **SC-022（执行记录口径）**：fan-out 轮的 `executed` **逐次列出**目标节点名（重复出现**可判定**）的
  比率 == **100%**；同一目标的 N 次调用在 `node_writes` 里**合并为一条值序列**（顺序 = **TaskId 序**）
  的比率 == **100%**；目标节点的执行版本按**成功执行次数**递增（+N）的比率 == **100%**。

### 2026-12-04 增量判据（SC-023…SC-029）

- **SC-023（`Send` 载体 · 现行）**：`Send` 可**字段赋值**（可变）且不抛 `FrozenInstanceError` 的比率 == **100%**；
  `Send("w", 1, timeout=1.5).timeout == TimeoutPolicy(run_timeout=1.5)` 的比率 == **100%**；
  `hash(Send("w", 1)) == hash(Send("w", 1))` 的比率 == **100%**；`hash(Send("w", [1]))` **抛 `TypeError`**
  的比率 == **100%**；`timeout is None` 时 `repr` **不含** `timeout=` 的比率 == **100%**。
- **SC-024（`Command.goto` 缺省与区分）**：`Command().goto == ()`、`Command(update={}).goto == ()`、
  `Command(goto=None).goto is None`、`Command(goto=()).goto == ()` 四条断言成立率 == **100%**；
  四者在运行期同为「不跳转」的比率 == **100%**；`Command()` 抛错的次数 == **0**。
- **SC-025（公开符号面 23）**：`freegraph.contracts.__all__` 的符号集合 == `public-api.md` §0 的 **23** 个的比率 == **100%**；
  `TimeoutPolicy` 在集合内的比率 == **100%**；本轮**新增公开符号数 == 0**；若新增则「破 23 冻结面 + 发起者追认」缺失次数 == **0**。
- **SC-026（fan-out 任务元数据 · timeout 不静默丢）**：fan-out 任务描述符的 `producer_task_id` / `target` /
  `send_index` 三键**始终存在**（**新生成描述符 / 导出副本**；旧快照解码规则见 FR-028）的比率 == **100%**；`Send(timeout=...)` 产生的任务其描述符 `timeout` **非 `null`**
  且逐字段等于 `TimeoutPolicy` 归一结果的比率 == **100%**；`Send` 未给 timeout 时描述符 `timeout == null`
  （键仍在）的比率 == **100%**；「timeout 被静默丢弃 / 键缺失」的现象次数 == **0**。
- **SC-027（导出描述符 JSON-safe · 本地 / 跨 feature 两段判据）**：
  **本地段（B11F1 判定 · T100 · L2 侧）**：fan-out 任务在 **L2** 的
  `TaskTraceMeta.fanout` / `build_trace_payload` 中带齐
  `producer_task_id` / `target` / `send_index` / `timeout` / `arg` 五键的比率 == **100%**；
  `_describe_fanout(...)`（内部实现）的输出**可被标准库 `json.dumps` 序列化**的比率 == **100%**；
  对含不可哈希 / 非 JSON 对象（含循环引用）的 `arg`，投影**成功**且以 `repr` 兜底的比率 == **100%**；
  运行期目标节点收到的 `arg` **仍是原对象、逐字未被投影替换**的比率 == **100%**；
  `stream(mode="tasks")` 的 fan-out 任务能按 **I-EXPORT-4 的 L2 侧公式**（`PregelTask.name` +
  `PregelTask.path` ↔ 本地任务标识：标准 = `name == path[0]`，fan-out = `f"{name}:{path[-1]}"`）
  **1:1** 关联的比率 == **100%**；「把 `PregelTask.id` 直接当作持久化 `task_id`」的用例数 == **0**。
  ⚠️ **本地段 MUST NOT 断言 `TraceRecord.fanout` / `TraceRecord.to_jsonable()`**：该字段的代码 /
  测试归 **B19F1**（T104 只做契约层）；B11F1 的本地段只到 **L2 描述符 / `TaskTraceMeta` / `PregelTask`**。
  **跨 feature 段（T107 集成测试）**：`TraceRecord.fanout`（B19F1 **13 → 14**）与
  `TraceRecord.to_jsonable()` **原样输出**；B20F1 JSONL 行内 `fanout` **原样**且可 `json.dumps`；B20F2 查询结果
  **原样返回** `fanout`；B35F1 / B21F1 的 OTLP / LangFuse 映射可见 `freegraph.fanout.*` **5 个必需键**
  （`producer_node` 可选）的比率 == **100%**。⚠️ 该段由 **B19F1 / B20F1 / B20F2 / B21F1 / B35F1** 落地；
  T107 MUST 创建并运行 `tests/runtime/test_b11f1_export_integration.py`：**下游未落地 ⇒ `pytest.skip` 并登记 owner，
  落地后转绿**；B11F1 只对**L2 描述符生成、JSON-safe 投影、运行期 `arg` 不变、L2 侧 join 公式**负责
  （T104 / T105 契约登记已完成；`TraceRecord` 字段行为由 B19F1 负责）。
- **SC-028（PARENT 与 v1 owner 完整）**：`Send(Command.PARENT, …)` 的失败消息**点名 B27F1（v1）**且
  **不含「v2」**的比率 == **100%**；**本 spec 的「现行 norm 条款」**（`§A` Q1–Q5 · `FR-020` · `FR-031` ·
  `FR-032` · `§E`）中「runtime 能力留给 v2」的出现次数 == **0**
  （⚠️ **历史基线 / 历史注记 / 「不得写 v2」的告诫句不计**；判定以 `§H` 的现行判据与 `§G` 的冲突对照表为准）；
  v1 缺口（`Send.timeout` 执行 / 跨子图 `Send` / async fan-out / IDE SDK / OTLP-LangFuse）**逐条有 owner
  与验收判据**的比率 == **100%**。
- **SC-029（回溯修订登记）**：增量 §F 列出的文件（`contracts/send-contract.md` §6.2 / §6.4 / §6.5 ·
  `contracts/upstream-parity.md` P-02 / P-09 · B2F1 `public-api.md` · B2F2 `facade-api.md` ·
  `COMPAT.md` · `harness/verification/B11F1/manual-verification.md` · `tests/runtime/test_send_fanout.py` /
  `test_send_contract.py` · `tests/differential/parity_probe.py` D-29…D-37 + D-145…D-147 · `tests/contracts/test_architecture.py` ·
  `plan.md` / `tasks.md` · `data-model.md` / `quickstart.md` · 下游 B8F1 / B13F1 / B14F1 / B15F1 / B18F1 / B19F1 / B20F1 / B20F2 / B24F1 /
  B27F1 / B29F1 / B30F1 / B34F1 / B35F1）**逐项登记**的比率 == **100%**；
  **判定覆盖 MUST 可执行**：T107 MUST 创建并运行 `tests/runtime/test_b11f1_delta_guard.py`，断言上述文件存在且
  含必需内容（Q1–Q8、PR-15 owner、GAP-1…GAP-5、T096–T107 状态）；**「状态」= 逐行解析 `tasks.md` 的
  `[X]` / `[ ]`：T096–T106 MUST 为 `[X]`，T107 自身运行中不判红**；**MUST NOT** 以审计 / 写记录任务代替。
  **历史边界（仅 2026-12-04 spec 修订轮）**：该轮对 `src/**` / `tests/**` / `plan.md` / `tasks.md`
  的改动数 == **0**；**后续 plan/tasks/contracts/实现轮的改动按 T096–T107 记录**，不受该历史边界约束。

---

## Assumptions

- **权威顺序**：宪法 > 立项书 > 本 feature 提示词初稿 > 仓库现状；本 spec 的裁定 1–14
  按此顺序解决引文与上位文档的冲突。
- **规模参考**：980 行（实现 460 / 测试 520）· 3 人日（提示词表格值 · 立项书 §5.2），
  作为 plan 的输入而非本 spec 的约束。
- **spec 目录命名**：沿用仓库既有的「**feature ID 前缀**」约定 ⇒ `specs/b11f1-send-fanout`
  （宪法 §「术语约定 · 参考」：`specs/<feature-id>-<short-name>/` · **不带**三位序号）。
- **分支**：本仓库**无** `.specify/extensions.yml` ⇒ 无 `before_specify` 钩子 ⇒ 本次**不创建
  git 分支**，与既有 12 个 feature 一致。
- **Python 基线**：`>= 3.11`；typing 构件上限 = **3.11**（禁用 `TypeAliasType` / `override` /
  `ReadOnly` / `TypeIs` / PEP 695 `type` 语句）。
- **内核依赖面**：**零第三方依赖**（`dependencies = []`）；`langgraph` **仅**以 PEP 735 依赖组
  出现在**测试侧**（`differential` 组）⇒ 本 feature **MUST NOT** 让内核依赖它。
- **上游取证环境**：本机**已安装** `langgraph 1.2.11`
  （`/home/ctyun/.local/lib/python3.12/site-packages/langgraph`）⇒ 本 spec 引用的行号
  （`types.py:704-792` · `graph/state.py:1488-1492` / `:1749-1775` ·
  `pregel/_algo.py:253-256` / `:962-965` / `:978` · `pregel/main.py:809` ·
  `pregel/_write.py:172-192`）均为**本轮实际核对**所得；
  换版本 MUST 重新核实（宪法原则 VIII · FR-015）。
  ⚠️ **上游实测**（本轮在 `langgraph 1.2.11` 上跑通的行为用例 · 脚本**不进仓库**）：
  **E-01** 条件边返回两个 `Send` ⇒ 目标**被调用两次** · 各自入参**逐字** = `{"n":1}` / `{"n":2}`
  ⇒ **E-02** `Command(goto=[Send])` + 静态边 ⇒ 目标**被调用两次**（标准入参 + 自定义）
  ⇒ **E-03** arg = 完整状态 ⇒ 目标**只**看到 arg 的 key ⇒ **E-04** arg = `{"n":1}` ⇒ 目标
  **只**看到 `["n"]` ⇒ **E-05** 目标不存在 ⇒ 上游 **warning + 忽略** · 流程照跑完
  ⇒ **E-06** 两个 `Send` ⇒ 同轮**并发**（各 sleep 0.3s ⇒ 总耗时 **0.308s**）
  ⇒ **E-07** 节点返回 `list[Send]` ⇒ 上游**抛错**（`InvalidUpdateError` · 「Expected dict, got …」）
  ⇒ **E-08**（澄清轮第 2 次 · 发起者拍板 B 的依据）`Command(goto=[Send("worker", {"n": 1}),
  Send("worker", {"n": 2})], update={"messages": ["from-fan"]})` ⇒ 产出
  `{'messages': ['from-fan', 'w1', 'w2']}` ⇒ **派发与写入同时生效**（上游 `graph/state.py:1749-1775`）
  ⇒ **E-09** `Command.goto` 的注解 == `Send | Sequence[Send | N] | N`（`types.py:824`）
  ⇒ **E-10** `Send("worker", "not-a-dict")` ⇒ 目标节点**逐字**收到 `"not-a-dict"`
  ⇒ 非 dict 入参**不被校验 / 不被转换**（上游同款）
  ⇒ **E-11**（2026-11-14 复核）两个产生者 + 目标乱序 + 完成顺序颠倒 ⇒ **10 次运行**最终归约值
  恒为 `['w1','w2','w3','w4']` ⇒ 写入顺序**确定**（产生者序 + `Send` 序 · `pregel/_algo.py:253-256`）
   ⇒ **E-12**（2026-12-04 实测 · P-15 的行为证据）`Command(goto=[Send("worker", {"n":1}, timeout=1.5),
   Send("worker", {"n":2})])` 的 PUSH 任务：第一条 `PregelExecutableTask.timeout ==
   TimeoutPolicy(run_timeout=1.5)`，第二条 `timeout is None` ⇒ `Send.timeout` **逐任务携带**；
   同一探针中**同步**节点带 `timeout` 执行时上游抛
   `ValueError: Node timeouts are only supported for async nodes because sync Python execution cannot
   be safely cancelled in-process.`（执行面归 **B29F1**，见 GAP-1）
   ⇒ **E-13**（2026-12-04 实测 · P-16 的行为证据）上述 PUSH 任务的
   `PregelExecutableTask.path == ("__pregel_push", 0, False)` / `("__pregel_push", 1, False)` ⇒
   `idx` = 载荷内 `Send` 序号（与 `send_index` 的 0 起口径一致）；
   `PregelExecutableTask.id` 为上游内部 UUID / 哈希（**不是** `superstep:TaskId` 形态；
   freegraph 的 I-EXPORT-4 是**独立**口径）。
- **代码落位**：L2 = `src/freegraph/runtime/`（层注册表**已登记为目录条目**）⇒ 新增 / 修改的模块
  **自动**被该条目覆盖 ⇒ **层注册表零改动**（**唯一**例外 = 裁定 11 的陈旧条目删除 · **F-1**）。
  ⚠️ **MUST NOT** 为 `runtime/` 下的新模块单独立注册表条目 —— 那会造成 L2 → L2 的横向依赖误判。
- **立项书 §5.1 的分层裁定**：本 feature **按发起者 2026-11-14 的拍板（澄清轮第 2 次 Q1 = B）**
  把 `Send` 从 **L2** 改归 **L1**（纯数据类 · 与 `Command` 同款 · 其**运行期语义**仍归 L2 · B11F1）⇒
  ⇒ **F-6 / T-6 的修订落点 MUST 逐一覆盖**：① §5.1 的 **L2 层描述行**（从 `Command/interrupt/Send`
  改为 `Command/interrupt`）② §5.1 的 **L1 层描述行**（增补 `Send`）③ §5.1 的**公开 API 行**
  （`Send` 改属 L1）④ §5.1 的 **ARCH-1 例外行**（`Send` 改属 L1）⑤ §5.2 的 **B11F1 依赖列**
  （`B7F1` ⇒ 补 `B1F1,B9F1,B12F1,B10F1`）⑥ §5.3 的 **C18 行**（对上承诺 `v2 提供` ⇒
  **`v1 提供（B11F1）`**）⇒ ⇒ **该修订须由发起者本人签字**
  （追认文字落 `harness/verification/B11F1/manual-verification.md`）。
- **既有冻结面零改动（2026-12-04 现行口径）**：门面 **8** 符号面 · `freegraph.runtime.__all__` **23** 个符号 ·
  API 兼容矩阵（除 `Send` / `Command` / `NodeFunc` 三行的**事实性措辞**）· `THIRD_PARTY_NOTICES` · 门禁编号与判定口径 —— 本 feature **一字不动**
  （FR-014 / SC-015）；**破面** = ① 裁定 11 / 裁定 14 的「`Send` 归 L1 + `Command.goto` 可装 `Send`」
  （⚠️ **历史基线（2026-11-14）** 记为 L1 符号面 **20 → 21**；**现行（2026-12-04）为 23**，见增量 §B FR-027 ·
  `Command.goto` 注解 / 缺省 `()` · `NodeFunc` 返回联合 · 层注册表条目 · 立项书 §5.1/§5.2
  分层与依赖裁定 · 三处冻结断言 + 兼容矩阵**措辞**）· ② **F-13**（B10F1 任务标识 / 中断现场）·
  ③ **F-14**（B7F1 / B9F1 / B12F1 顺序 / 阶段模型 / 执行次数）· ④ **F-15 / F-16**（2026-12-04 新增：
  `TraceRecord` 导出字段 + COMPAT / B24F1 陈旧口径）
  ⇒ 已逐条登记于回溯修订清单 **F-1…F-34**（F-15/F-16 及 delta 下游项见 §F）⇒ 走 v1.8.0「破冻结面的三条」。
- **`Send` 的载体（2026-12-04 现行）**：`Send` 已由 **B1F1 2026-12-03** 对齐为**可变 + 可哈希 +
  `timeout: TimeoutPolicy | None`**（三字段）；`freegraph.graph.Send is freegraph.contracts.Send`
  仍成立 ⇒ 用户从任一入口拿到的 `Send` 行为**完全一致**；本 feature **MUST NOT** 再改载体。
- **人工验证记录**：采用仓库既有的**五段式** + **来源覆盖表**；未实跑的项 MUST 显式记入
  「遗留问题」（MUST NOT 伪造输出）。
- **覆盖率取证**：v1.0 依赖面为零 ⇒ 覆盖率工具**不进仓库依赖**；实测输出记入人工验证记录即可。
- **前置依赖**：**B7F1**（调度内核 · 触发源体系 · 合并路径 · 原子性）· **B1F1**（`Command` 的类型 +
  **2026-12-03 的 `Send` 载体 / `TimeoutPolicy` / `Command.goto` 缺省 `()`**）·
  **B9F1**（`goto` 的落点与动态边表）· **B12F1**（并发器 · 错误传播 · 归并顺序）·
  **B10F1**（中断 / 恢复 · 任务级现场 · **F-13** 的修订对象）。
- **后续解锁**：**B13F1**（递归上限 · 承接 **D-2 / D-7**）· **B8F1**（条件边 · 承接 **D-1**）·
  **B14F1**（checkpoint · 承接 **D-3**）· **B19F1**（trace · 承接 **D-5**）· **B6F1**（构建器 · 承接 **D-6**）·
  **B24F1**（兼容矩阵 · 承接 **D-4**）· **B15F1**（`task_id` / 中断现场 · 承接 **D-8**）。

---

## 依据

- **立项书**：`harness/proposals/立项书.md` **§5.2**（**B11F1 行**：层 L2 · 里程碑 M1 ·
  依赖 **`B7F1,B1F1,B9F1,B12F1,B10F1`** · **980** 行 · 小目标「map-reduce 模式可运行」· 3 人日）·
  **§5.3**（**C18** 行）· **§5.4**（DF1 /
  协议纪律）· **§5.1**（分层图 · **`Send` 属 L1（纯数据类）· `Command` 属 L1 · 运行期语义归 L2**）·
  **§6.3**（关键路径含 B11F1）· **§9.1**（门禁）。
- **提示词初稿**：`harness/features/B11F1_Send动态fan-out.md` **§1–§10**（目标 / 背景与上下文 /
  §2.1 承接条款 / 用户场景 P1–P3 / 功能需求 FR-001–FR-007 / 成功标准 SC-001–SC-004 /
  验收判据 A1–A3 / 关键实体与契约 / 边界 / 红线与质量门禁 / 交付物与后续）；
  导航文件 `harness/features/README.md`。
  ⚠️ **行号会随文件追加而漂移** ⇒ 本 spec 一律以**小节号**为准（行号仅供定位）。
- **契约权威**：`harness/reports/Q8-图运行时最小契约.md:260`（**C18** 逐字「动态 fan-out ·
  `Send(node, arg)`：以自定义 arg 调用目标节点」· 标注「🟢 通用语义」· 证据 `types.py:704-720`）·
  `:248`（**C6** 逐字「逐 key 应用 reducer；未知 key 报错」）· `:190`（`Send` 的语义行）。
- **上游源码参照**（**已核实** · `langgraph 1.2.11` · 行号本轮实际核对）：
  `langgraph/types.py:704-792`（`Send` 类定义 · `__init__` `:757-776` · docstring 逐字
  「the same node multiple times in parallel with different states」）·
  `langgraph/types.py:798-848`（`Command` 定义 · **`goto` 的注解 = `Send | Sequence[Send | N] | N`
  在 `:824`** ⇒ 节点名与 `Send` 可混装）·
  `langgraph/graph/state.py:1749-1775`（`_control_branch` · `Send` → `TASKS` 写 `:1750-1751` ·
  `Command.goto` 里的 `Send` → `:1768-1770` · **逐元素分派** `:1768-1774`）·
  `langgraph/graph/state.py:1488-1492`
  （节点返回**非 dict** ⇒ 抛 `InvalidUpdateError`）· `langgraph/pregel/_algo.py:962-965`
  （SEND 任务在 superstep n+1 · `PUSH_TRIGGER` 在 `:986`）· `langgraph/pregel/_algo.py:978`
  （**目标不存在 ⇒ warning + 忽略**）· `langgraph/pregel/_algo.py:253-256`
  （**写入顺序**：`sort tasks on path, to ensure deterministic order for update application`）·
  `langgraph/pregel/main.py:809`（`TASKS` = `Topic(Send, accumulate=False)`）·
  `langgraph/pregel/_write.py:172-192`（`_assemble_writes` · `Send` → `TASKS` 在 `:178-179`）。
- **上游对齐审计**：`harness/proposals/上游对齐审计.md` §2.1 **P-05**（上游 `Command.goto` 可装 `Send`
  ⇒ freegraph **不可** ⇒ 本 feature 的载体裁定 1）· §3 **第 13 行**（`Send` 的 4 处不同款 ⇒
  归上游对齐批次 **P3-8**）· **上游对齐审计 §3 的 P-16**（上游 `goto` 元素类型的判定口径 · **外部编号**）。
- **验收脚本**：`harness/demo/graph_core.py` 的 **C18** 用例（**C16 / C17 / C18** 控制原语组）——
  节点 `fan` 返回 `[Send("worker", {"n": 1}), Send("worker", {"n": 2})]` · `worker` 以
  `state['n']` 取值 · 断言 `sorted(messages) == ["w1", "w2"]` ⇒ **锁定了调用形态与调用次数**
  （原则 III · 验收契约优先）。✅ **2026-12-04 复核**：B6F1 / B7F2 / B7F3 已交付，`graph_core.py` 已可跑
  ⇒ 实测 **38/38 PASS**（退出码 0）；历史 2026-11-14 的「未接线」记录已关闭。
  ⇒ 本 feature 的用例仍 MUST 在**手写图规格**上直接验证同一形态（FR-017）。
- **前置 feature 的规格与契约**：`specs/b7f1-superstep-loop/spec.md` 的 **FR-003 / FR-005 / FR-007 /
  FR-032**（**外部编号**）· 裁定 2 / 3 / 16 / 21 / 26 / 27 · `specs/b7f1-superstep-loop/contracts/superstep-contract.md`
  **§1 / §3.1 / §3.2 / §4 / §5.1 / §5.4 / I-3 / I-12** · `specs/b9f1-command-primitive/spec.md`
  **裁定 1 / 2 / 3 / 7 / 8 / 9 / 15 / 16 / 17** · `specs/b9f1-command-primitive/contracts/command-contract.md`
  **I-5 / I-6** · **FR-002**（同一对 (X, Y) 在一轮内至多触发一次）·
  `specs/b12f1-concurrency-errors/spec.md` **裁定 1 / 2 / 3 / 5 / 6 / 11 / 15 / 16 / 17 / 18** ·
  `specs/b10f1-interrupt-resume/contracts/{checkpoint-contract.md, interrupt-resume-contract.md}`
  （**F-13** 的修订对象）· `specs/b12f1-concurrency-errors/contracts/concurrency-contract.md`
  **§3 / §4 / §5 / §6 / I-3 / I-8 / I-12**（**F-14** 的修订对象）。
- **仓库现状**：`src/freegraph/runtime/superstep.py`（调度内核 · 触发判定 / 任务准备 / 并发执行 /
  写入收集 / 写入合并五阶段 · `_normalize_node_result` 的三种返回值形态 · `dynamic_edges` 的
  动态边表）· `src/freegraph/runtime/_concurrency.py`（B12F1 的并发器）·
  `src/freegraph/runtime/__init__.py`（**23** 个导出符号）· ⚠️ **历史基线**：旧稿列
  `src/freegraph/_primitives.py`（`Send` 的类型定义）—— 该文件**已删除**，`Send` 现住
  `src/freegraph/contracts/types.py`（见增量 §A / §B）· `src/freegraph/graph.py`（门面的 **8** 个导出 ·
  `interrupt` 的转出先例）·
  `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md` §1（层注册表 · L2 的两个条目）。
- **澄清记录**：**2026-11-14** 的 `/speckit.clarify` 轮（**第 1 次** = 入参形态 / 目标不存在 /
  混合调度 / 载体；**第 2 次** = 「能否一次返回里既派发又写入」⇒ **发起者拍板 B** ⇒ 照抄上游 ⇒
  `Send` 归 L1 + `Command.goto` 可装 `Send`）⇒ 落点：本 spec 的 **Clarifications · Session 2026-11-14**
  两条会话 · **裁定 1 / 5 / 11 / 14**（已按拍板改写）· **FR-001 / FR-005 / FR-012 / FR-014** ·
  **P-04 / P-10 / P-10b / P-11 / P-12**（**本 feature 自己的上游对照编号**）· **D-33 / D-36 / D-37** ·
  回溯修订清单 **F-1…F-14**。
  ⚠️ **编号的命名空间（术语纪律 · 避免与外部编号混淆）**：本 feature 内部用 **FR-xxx**（需求）·
  **SC-xxx**（判据）· **P-xx**（上游对照 · 含 **P-10b**）· **X-x**（偏离登记）· **D-xx**（下游承接 **D-1…D-8**
  vs 差分场景 **D-29…D-37 + D-145…D-147** vs research 设计决策 **D-12…D-17**）· **Δ-x**（plan 的 delta **触及文件**编号 **Δ-1…Δ-12**）· **F-x**（回溯修订）·
  **T-x**（plan 侧回溯修订 / 任务）· **V-x**（校验规则）·
  **I-x**（不变量）⇒ ⇒ **凡引用外部文档的同名编号 MUST 带限定词**（如「**B7F1 的** FR-032」·
  「**上游对齐审计 §3 的** P-16」）⇒ ⇒ 自动化追溯 MUST NOT 把它们误当本 feature 的编号。
- **宪法**（`.specify/memory/constitution.md`）：原则 **I**（零 LangSmith 依赖）· **II**（内核纯净）·
  **III**（验收契约优先）· **V**（人工验收是最终验收标准 · 五段式）· **VI**（规格驱动开发）·
  **VII**（职责边界与内核契约 · active 清单 **C1–C24 + C26–C27** 为唯一权威；C25 已作废）· **VIII**（证据与术语纪律）· **IX**（依赖许可证
  与商标红线）· **X**（署名头 + 文档合规）· **XI**（上游优先 · 三态标注一致 · v1.12.0）·
  **XII**（最优设计优先）· **v1.6.0**（质量门禁的分阶段落地与发起者追认）· **v1.8.0**（跨 feature
  承接的接线通则 + 破冻结面的三条）· 「运行时环境基线」（typing 构件上限 3.11）· 「术语约定 · 参考」。

---

## 2026-12-03 B1F1 载体对齐（承接登记）

> B1F1 的载体变更已完成；本 feature 的运行期语义**不变**。

`Send` 已改为**可变 + 可哈希 + `timeout`**（`TimeoutPolicy.coerce` 归一）；
fan-out 运行期语义**不变**（B11F1 只补运行期，不重复改载体）；`Send.timeout` 执行归 B29F1。

---

## 2026-12-04 B11F1 载体对齐与 v1.0 runtime/export 补全（增量）

**性质**：对 **2026-11-14 基线**的**增量修订**（非重写）。B11F1 **基线已交付**
（`tasks.md` **95/95** 已完成；delta **T096–T107 全部完成** · 2026-12-04 实现轮收口；fan-out 运行期已落地）；本次只让 spec 与当前代码 / B1F1 2026-12-03 载体对齐 /
COMPAT 的 B11F1 行一致，并审计 v1.0 runtime / export 完整性。本节任何与旧 MUST 冲突处，**以本节为准**；
旧条保留为历史注记，**不再具规范性**。

**来源**：`COMPAT.md` 的 **B11F1 行**（串行第 **3** 步 · 前置 B1F1）· `COMPAT.md` §4.3 的 `B1F1 → B11F1`
· `COMPAT.md` 的 `Send` / `TimeoutPolicy` 行 · B1F1 的 `## 2026-12-03 B1F1 载体对齐（增量）` ·
`langgraph 1.2.11` 源码 · 当前代码 / 测试 · `harness/reports/图框架的行业定位.md` 的 L1/L2/L3 与「数据面」结论 ·
发起者 2026-12-04 的 v1.0 圆满定义。

**红线**：
1. **运行期 fan-out 语义不变**（落点 / 入参替代 / N 次调用 / 并发 / 错误 / 写入归并 / `task_id` /
   pending writes / 中断）——新增的 timeout / 导出字段**只增、不改变既有行为**；
2. **不新增公开符号**（L1 仍为 **23**；`TimeoutPolicy` 已由 B1F1 新增）；
3. **历史边界（2026-12-04 spec 轮）**：当时只改本 spec；`plan.md` / `tasks.md` / `src/**` /
   `tests/**` / `contracts/**` 由后续 plan/tasks/实现轮更新（**不属该历史轮**）；
4. **不得把 runtime 能力写成「留给 v2」**；跨 feature 缺口逐条落 **v1 owner**。

---

### A. 本轮澄清决策（Q1–Q5 · 2026-12-04）

| # | 决策点 | 结论（发起者拍板） | 依据 / 影响 |
|---|---|---|---|
| **Q1** | `Send.timeout` 的运行期归属 | **A**：B11F1 把 `timeout` **带入 fan-out 任务元数据 / 导出数据**；实际执行归 **B29F1（v1 第 18 步）**；B11F1 加「timeout 不被静默丢弃」断言 | 上游 `_algo.py:1104`（`packet.timeout` ⇒ PUSH 任务 · 缺省回退 `proc.timeout`）· `_algo.py:1460`（重建 `Send` 保留 `timeout`）；不扩大本 feature 的执行面 |
| **Q2** | fan-out 任务 / 事件的导出数据契约 | **A**：增补 **fan-out 描述符**（`producer_task_id` / `target` / `send_index` / `timeout` / `arg` 的 **JSON-safe** 投影）；由 **B19F1 / B20F1 / B20F2 / B35F1** 承接落盘与第三方对接 | 当前 `TraceRecord` 只有 `task_id` / `triggers`（含 `("send", producer, index)`），无独立 `producer_task_id` / `timeout` / JSON-safe `arg` 投影 ⇒ 第三方无法完整重建 |
| **Q3** | `Send.arg` 的 JSON-safe 投影策略 | **A**：**best-effort** 投影（优先 `to_jsonable()` / `Mapping` / 基本类型；否则 `repr` 兜底）+ **可替换的内部序列化钩子**；运行期 `arg` **逐字传递** | 任意对象是现有 fan-out 的接受面（不得收紧）；导出失败不得反噬运行期 |
| **Q4** | 跨子图 `Send` / `Command.PARENT` 的归属 | **A**：B11F1 只登记缺口，**B27F1（v1 第 22 步）**承接跨子图 `Send` / `PARENT`；把旧「v2」措辞改为「**B27F1（v1）**」 | `COMPAT.md` 的 B27F1 是 **v1 新 feature**（`checkpoint_ns` / 跨层中断 / `Command.PARENT`） |
| **Q5** | v1.0 runtime 缺口的边界 | **A**：B11F1 只补自己的 fan-out 运行期 / 导出；async / 子图 / 节点 timeout / IDE SDK / OTLP 第三方对接分别登记到 **B30F1 / B27F1 / B29F1 / B34F1 / B35F1（均为 v1）**，逐条写 owner 与验收 | 发起者定义：**runtime 是第一目标 · 不允许留给 v2**；但 B11F1 范围不得失控 |

---

### B. 现行 Functional Requirements（FR-025…FR-033）

> 编号自 **FR-025** 起，避免与 2026-11-14 的 FR-001…FR-024 混淆。与旧条冲突处**以本节为准**。

- **FR-025（`Send` 载体 · 现行 · 撤销 H-3 / P-02 / X-5 旧口径）**：`Send` MUST 为**可变**类
  （非 frozen）、**可哈希**，字段为 `node: str` / `arg: Any` / `timeout: TimeoutPolicy | None = None`
  （`timeout` **keyword-only**）。构造 MUST 接受位置 `node, arg` 与关键字写法；`timeout` MUST 接受
  `float | timedelta | TimeoutPolicy | None` 并经 `TimeoutPolicy.coerce` 归一。
  `hash(send)` MUST 等于 `hash((node, arg, timeout))`；**`arg` 不可哈希时 `hash(send)` MUST 抛
  `TypeError`**（上游同款 · `langgraph/types.py:778-779`）。相等语义 MUST 逐字段比较（含 `timeout`）；
  `timeout is None` 时 `repr` MUST NOT 显示 `timeout`。
  **运行期承接**：fan-out 落点 / 入参 / 次数 / 并发 / 写入 / 中断**保持现状**；**超时执行归 B29F1**。
  **来源**：B1F1 FR-101 · 当前代码 `src/freegraph/contracts/types.py:136-174` · `COMPAT.md` 的 `Send` 行。

- **FR-026（`Command.goto` 缺省与三值区分 · 现行）**：`goto` 的缺省值 MUST 为 **`()`**，注解冻结为
  `goto: str | Send | Sequence[str | Send] | None = ()`。`Command()` MUST 合法（上游同款 · 无构造期校验）。
  **三种载体值 MUST 可区分**：未给 `goto` ⇒ `()`；显式 `goto=None` ⇒ `None`；显式 `goto=()` ⇒ `()`。
  三者在运行期**同为「不跳转」**，但载体值不同。**运行期承接方**：B9F1 的 `_parse_goto_targets` 已同时
  处理 `None` 与空序列，本 feature **MUST NOT** 改它。
  **来源**：B1F1 FR-102 · 当前代码 `src/freegraph/contracts/types.py:209` · `COMPAT.md` 的 `Command` 行。

- **FR-027（公开符号面冻结 23 · 本轮零新增符号）**：`freegraph.contracts.__all__` MUST 保持
  **23** 个符号（权威 = `specs/b2f1-contracts-protocols/contracts/public-api.md` §0）；
  `TimeoutPolicy` MUST 已在其中（B1F1 2026-12-03 新增，**不是本轮新增**）。
  本 feature **MUST NOT** 新增任何公开符号；若确需新增 ⇒ MUST 走「**破 23 符号冻结面 + 发起者追认**」，
  并在 `public-api.md` §0、`COMPAT.md`、门面 / 运行时 `__all__`、G7 断言四处同步。
  `freegraph.runtime.__all__` MUST 仍为 **23**；门面 **8** 符号面 MUST 不变；`THIRD_PARTY_NOTICES` MUST 不变。

- **FR-028（fan-out 任务元数据 MUST 携带 `producer_task_id` / `send_index` / `timeout`）**：
  每一个 fan-out 任务 MUST 携带以下元数据（**只增**；字段名 / 必填性以 **§C.1** 为唯一权威）：
  - `producer_task_id: str` —— 产生该 `Send` 的**任务**的持久化 `task_id`（标准任务 = 节点名；
    fan-out 任务 = `f"{节点名}:{TaskId}"` · F-13）；**MUST NOT** 只记节点名而丢失多任务区分；
    **实现来源**：产生轮由 `_commit_outcome` **接收并捕获**产生者的 `task_key`（该函数 MUST 显式接收
    `task_key` 参数；`superstep.py` 的正常落回与 `_time_travel.py` 的 `update_state` 调用点均 MUST 同步传入）
    并存入 `_FanOut.producer_task_id`（`START` = `"__start__"`）；下一轮 MUST 直接读取，
    **MUST NOT** 仅凭 `producer` 节点名 + `TaskId` 重新推导（那无法区分标准 / fan-out 产生者）；
    ⚠️ **旧快照解码宽容**：`decode_fanout` 对缺失 `producer_task_id` 的**旧载荷** MUST **跳过该 `_FanOut` 条目（其全部 tasks 不恢复）并通过 `warnings.warn` 记录诊断**；**MUST NOT** 因旧快照阻断恢复，**MUST NOT** 伪造新值。该宽容**只限解码**；新生成描述符 / 导出副本 MUST 携带该键（V-23）；
  - `target: str` —— 目标节点名（与 `Send.node` 逐字一致）；
  - `send_index: int` —— 该 `Send` 在产生者本次载荷内的 **0 起序号**（对应上游 `idx` ·
    `langgraph/pregel/_algo.py:802-803` / `:962-965`）；
  - `timeout: TimeoutPolicy | None` —— **MUST 原样携带** `Send.timeout`；未提供时 MUST 为 `None`
    （**键必须存在**，不得省略）；**MUST NOT 静默丢弃**；
  - `arg` —— 运行期**原对象、逐字**；导出时按 FR-030 投影。
  **运行期承接方**：`Send.timeout` 的 `run_timeout` / `idle_timeout` / `refresh_on` **执行**归
  **B29F1（v1）**；B29F1 MUST 实现「`Send.timeout` 优先、缺省回退目标节点的策略」（上游同款 ·
  `_algo.py:1104`）。本 feature MUST NOT 实现任何计时 / 取消；**且 MUST 在 `Send` docstring / quickstart
  显式说明「本版仅携带 `timeout`，执行归 B29F1」**，不得让用户误以为超时已生效。
  **不改既有语义**：落点、入参替代、N 次调用、并发、错误传播、写入归并、`task_id`、pending writes、
  中断现场**保持 2026-11-14 基线的现行行为**。

- **FR-029（fan-out 描述符的数据契约 · 可导出 / 可被调用）**：每一个 fan-out 任务 MUST 有一个
  **JSON-safe 描述符**，至少含 **5 个语义键**：`producer_task_id` / `target` / `send_index` /
  `timeout` / `arg`（可选 **`producer_node`** 便于可视化）。字段语义与 JSON 形状见 **§C.1**；
  `arg` 的投影见 **FR-030 / §C.2**。⚠️ **字段表以 §C.1 为唯一权威**：FR-028 / FR-029 / SC-026 / SC-027
  只引用语义，若字段名 / 必填性与 §C.1 冲突 ⇒ 以 §C.1 为准并回修本条。
  **导出路径 MUST 齐全**（见 **§C.4**）：
  ① `TraceSink.on_trace_record` / `TraceRecord.fanout`（B19F1 只增一个可选字段；标准任务 = `None`）；
  ② `TraceRecord.to_jsonable()` 与 B20F1 的 JSONL `kind="trace_record"` 行**原样包含**该描述符；
  ③ B20F2 的查询结果**原样返回**该描述符（不重命名、不丢弃）；
  ④ B35F1（+ B21F1）把描述符映射到 OTLP / LangFuse（推荐**专用 fan-out span / OTel event**，
  以保住 B18F1 的「节点 span `attributes` 恒为空」口径）；
  ⑤ `stream(mode="tasks")` 的 `PregelTask` **7 字段 / 四键信封冻结面不变**；fan-out 任务 MUST 按
  **I-EXPORT-4 的关联公式**（`PregelTask.name` + `PregelTask.path` ↔ `TraceRecord.task_id`）**1:1 关联**；
  完整描述符经 ①/② 获取；⚠️ `PregelTask.id` 含 `superstep:` 前缀，**不是**持久化 `task_id`，不得直接比较。
  **MUST NOT** 只写「归 B19F1」而不给字段；**MUST NOT** 重命名 / 丢弃既有 13 个 `TraceRecord` 字段或
  `Span` 的 11 个字段（新增 `fanout` 后 `TraceRecord` 为 **14** 字段，只增不改）。

- **FR-030（`Send.arg` 的 best-effort JSON-safe 投影）**：导出副本的 `arg` MUST 按以下**确定性优先级**投影：
  ① `None` / `bool` / `int` / `str` ⇒ 原值；**有限 `float` ⇒ 原值**；② 非有限 `float` ⇒ 字符串（`"NaN"` / `"Infinity"` /
  `"-Infinity"`）；③ 有可调用 `to_jsonable()` 的对象 ⇒ 调用后递归投影；④ `Mapping` ⇒ `dict`（键转 `str`，
  值递归投影）；⑤ `list` / `tuple` ⇒ 保序 `list`；`set` / `frozenset` ⇒ 按 `(type 名, repr)` 排序的 `list`；
  ⑥ 其余对象（含 dataclass / bytes / 自定义对象）⇒ `repr(value)` 兜底。
  MUST 处理**循环引用**与深度上限 **32（MUST）**；超限 / 异常 ⇒ `repr` 兜底，**MUST NOT** 抛错中断导出。
  **运行期 `arg` MUST 仍是原对象、逐字传给目标节点**；投影**只作用于导出副本**，MUST NOT 修改 / 替换 /
  深拷贝运行期 `arg`。**可替换钩子** MUST 为**内部**（下划线命名）可替换函数（实现名：`_project_arg` /
  `_describe_fanout`），**MUST NOT** 新增公开符号；
  若日后要公开 ⇒ 走 FR-027 的「破 23 冻结面 + 追认」。

- **FR-031（`Send.node == Command.PARENT` 的归属 · 现行）**：本 feature MUST 继续**显式失败**
  （`NotImplementedError`），消息 MUST 点名 `__parent__` 与「跨子图 `Send` 归 **B27F1（v1）** · 当前未实现」；
  **MUST NOT** 再出现「v2」。**跨子图 `Send` / `Command.PARENT` 的运行期语义归 B27F1（v1）**；
  B9F1 的 `Command.PARENT` 兑现同样依赖 B27F1。本 feature MUST NOT 现在实现跨子图 fan-out
  （依赖 `checkpoint_ns` / 跨层中断 / 父子状态映射）。

- **FR-032（v1 runtime / export 缺口 · 逐条 owner）**：下表每个缺口 MUST 有 **v1 owner**、**验收判据**，
  且**不得写成 v2**；B11F1 只负责「fan-out 自身」的闭合项：

  | GAP | 缺口 | v1 owner（步） | 验收判据 | B11F1 的衔接 |
  |---|---|---|---|---|
  | **GAP-1** | `Send.timeout` 的 fan-out 超时**执行**（`run_timeout` / `idle_timeout` / `refresh_on`） | **B29F1**（第 18 步） | fan-out 任务 `Send(timeout=0.1)` ⇒ 约 0.1s 显式中断 / 取消；`Send.timeout is None` ⇒ 回退目标节点策略（上游 `_algo.py:1104`）；与并发 / 整轮原子交互有测试；⚠️ **E-12 实测**：上游**同步**节点 + `timeout` 抛 `ValueError: Node timeouts are only supported for async nodes…` ⇒ B29F1 MUST 明确同步 / 异步边界（MUST NOT 静默忽略） | 已把 `timeout` 带入任务元数据 / 描述符（FR-028/029） |
  | **GAP-2** | 跨子图 `Send` / `Command.PARENT` | **B27F1**（第 22 步） | `Send(Command.PARENT, …)` 跳到父图节点；`checkpoint_ns` 贯穿；跨层中断 / 恢复；`xray` 正确 | 现行显式失败并**点名 B27F1**（FR-031） |
  | **GAP-3** | async fan-out（`ainvoke` / `astream`） | **B30F1**（第 29 步） | 异步下 N 个 fan-out 并发、顺序 / 错误 / 中断与同步**逐项等价**；异步任务的描述符与同步同构 | 描述符契约与同步共用（FR-029） |
  | **GAP-4** | 交互式 IDE / RPA 工具的**可调用钩子 / SDK**（不做前端本体） | **B34F1**（第 28 步） | 稳定 JSON schema + 迭代器 / SSE 事件流**零出站**；第三方进程能订阅任务事件并**重建 fan-out 任务（5 键齐备）** | 描述符即 SDK 的事件载荷字段（FR-029） |
  | **GAP-5** | OTLP / LangFuse（Phoenix / OpenLIT）第三方对接 | **B35F1**（第 15 步）+ **B21F1**（第 27 步验收） | 本地 collector 实收 span / event，LangFuse 可见 **5 个 fan-out 字段**；失败隔离；MUST NOT 改写节点 span 空属性口径 | 描述符的 OTLP 映射字段（§C.4） |
  | **—（已具备）** | mermaid 结构图 | **B22F1 / B33F1**（已交付） | `draw_mermaid()` 零出站；B11F1 不承担图渲染 | 无需 B11F1 动作 |
  | **—（B11F1 自闭合）** | fan-out 运行期 / 描述符 / 投影 / PARENT 归属 | **B11F1（本 feature）** | 本 spec FR-025…FR-031 + SC-023…SC-028 | — |

- **FR-033（回溯修订登记 · 2026-12-04 spec 修订轮的历史边界）**：本节 MUST 登记 §F 列出的全部
  回溯修订文件与义务。**历史边界（仅约束 2026-12-04 spec 修订轮）**：该轮 **MUST NOT** 修改
  `src/**` / `tests/**` / `plan.md` / `tasks.md` / `contracts/**`；**该边界不约束后续 plan / tasks /
  contracts 更新**（已由 `/speckit.plan`、`/speckit.tasks` 与实现轮承接）。**不得**把本节当成已实现。

---

### C. 数据可导出 / 可被调用：fan-out 描述符数据契约

> **一句话**：fan-out 任务不是「只活在调度器内部」；它 MUST 能以**稳定字段名**出现在 trace / JSONL /
> OTLP / LangFuse，且 `arg` 的导出**永不反噬运行期**。

#### C.1 规范描述符（canonical descriptor）

```json
{
  "producer_task_id": "fan",
  "producer_node": "fan",
  "target": "worker",
  "send_index": 0,
  "timeout": null,
  "arg": {"n": 1}
}
```

| 键 | 类型 | 必填 | 语义 |
|---|---|---|---|
| `producer_task_id` | `str` | ✅ | 产生该 `Send` 的**任务** `task_id`：节点任务 = 节点名；fan-out 任务 = `f"{节点名}:{TaskId}"`（F-13）；**`START` 条件边** = `"__start__"`（入口哨兵；`superstep.py` 的 `_START_FANOUT_ID = -1` 仅内部键，**不得**作为 `producer_task_id`）。**存储来源** = `_FanOut.producer_task_id`（产生轮由 `task_key` 捕获，下一轮直接读；**不得**重新推导） |
| `producer_node` | `str` | 可选（建议） | 产生者节点名（便于可视化 / 分组） |
| `target` | `str` | ✅ | 目标节点名（`Send.node` 逐字） |
| `send_index` | `int` | ✅ | 产生者本次载荷内的 **0 起序号**（上游 `idx`）；若产生者返回命令列表，在**整个 producer 结果的全部 `Send`** 上统一编号 0..N-1 |
| `timeout` | `object \| null` | ✅（**键必须存在**） | `null` = 未提供；否则 `{"run_timeout": float \| null, "idle_timeout": float \| null, "refresh_on": "auto" \| "heartbeat"}`（`TimeoutPolicy.coerce` 归一后的秒） |
| `arg` | 任意 JSON 值 | ✅ | `Send.arg` 的 **best-effort 投影**（§C.2）；**不是**运行期原对象 |

**示例（带 timeout）**：

```json
{
  "producer_task_id": "fan",
  "producer_node": "fan",
  "target": "worker",
  "send_index": 1,
  "timeout": {"run_timeout": 1.5, "idle_timeout": null, "refresh_on": "auto"},
  "arg": {"n": 2}
}
```

> **产生者口径（条件边 / 混合 `goto`）**：
> - 节点返回 / 节点的条件边 ⇒ `producer_task_id` = 该**源节点任务**的持久化 `task_id`（多任务时按 F-13）；
> - `START` 条件边（B8F1）⇒ `producer_task_id = "__start__"`、`producer_node = "__start__"`；
> - `send_index` **只计 `Send` 元素**（不含 `goto` 里的节点名）；即 `Command(goto=["a", Send(...), Send(...)])`
>   的两个 `Send` 分别为 `0` / `1`（对应上游 `TASKS` 的 `idx`，不是 `goto` 序列位置）。
> - **命令列表**：若产生者返回 `[Command(goto=[Send(...), Send(...)]), Command(goto=[Send(...)])]`，
>   则 `send_index` 在**整个 producer 结果的全部 `Send`** 上统一编号（0..N-1），**不是**按单个
>   `Command` 重新从 0 开始。

**不变量**：
- **I-EXPORT-1**：每个 fan-out 任务**恰有 1 条**描述符；标准触发任务 `TraceRecord.fanout is None`。
- **I-EXPORT-2**：`timeout` **键恒在**；`null` 表示未提供（**不得**用缺键表示）。
- **I-EXPORT-3**：`target` / `send_index` / `producer_task_id` **恒在**且与调度内部一致。
- **I-EXPORT-4（关联公式）**：同一次运行、同一 superstep 内：
  - 标准任务：`TraceRecord.task_id == PregelTask.name == PregelTask.path[0]`；
  - fan-out 任务：`TraceRecord.task_id == f"{PregelTask.name}:{PregelTask.path[-1]}"`，且
    `PregelTask.id == f"{TraceRecord.superstep}:{PregelTask.path[-1]}"`。
  ⚠️ `PregelTask.id` **不是**持久化 `task_id`（它含 `superstep:` 前缀）；**MUST NOT** 直接把
  `PregelTask.id` 当作 `TraceRecord.task_id` 比较。
- **I-EXPORT-5**：描述符**只增**；既有 `TraceRecord` **13 个字段名** / `Span` **11 个字段名**
  **不改名、不丢弃**（新增 `fanout` 后 `TraceRecord` 共 **14** 字段）。
- **I-EXPORT-6**：fan-out 任务的 `input_state`（= `arg` 原样）在**导出时** MUST 与描述符 `arg` 使用
  **同一投影结果**（运行期对象不变）；标准任务的 `input_state` 既有行为**不变**。

#### C.2 `arg` 的 JSON-safe 投影（Q3 = A）

| 输入 | 导出值 |
|---|---|
| `None` / `bool` / `int` / `str` | 原值 |
| 有限 `float` | 原值 |
| `NaN` / `Infinity` / `-Infinity` | `"NaN"` / `"Infinity"` / `"-Infinity"` |
| 有 `to_jsonable()` 的对象 | `to_jsonable()` 的递归投影；异常 ⇒ `repr` |
| `Mapping` | `dict[str, projected]`（键 `str()`；**键冲突时按插入序后者覆盖前者**，仅影响诊断视图） |
| `list` / `tuple` | 保序 `list` |
| `set` / `frozenset` | 按 `(type 名, repr)` 排序的 `list` |
| 其它（dataclass / bytes / 自定义对象 / 循环引用 / 超深） | `repr(value)` |

- **确定性边界**：JSON 原生值 / `Mapping` / `Sequence` 的投影**逐项确定**；`repr` 兜底仅保证
  「同一进程内同一对象稳定」，**不承诺**跨进程 / 跨版本的字节级一致（自定义对象的 `repr` 可能含地址 /
  版本信息）⇒ 第三方对 `repr` 兜底值 MUST 视为**诊断信息**，不得作为业务键。
- **深度上限 32**；循环检测；任何异常 ⇒ `repr` 兜底；若 `repr` 本身抛错 ⇒ `<类型名>` 兜底；
  **MUST NOT** 因导出失败中断任务 / 运行。
- **运行期 `arg` 不变**：目标节点收到的仍是**原对象**（含不可哈希 / 非 JSON / 循环引用）。
- **钩子**：内部可替换函数（`_project_arg` / `_describe_fanout`；下划线命名），默认实现即上表；**不新增公开符号**。

#### C.3 `timeout` 的投影

`TimeoutPolicy` → 纯 dict（`run_timeout` / `idle_timeout` 为 **float 秒或 `null`**，`refresh_on` 为
`"auto"` / `"heartbeat"`）；`None` → JSON `null`。**MUST NOT** 省略 `timeout` 键。
执行语义（何时触发 / 如何取消）**不在本 feature**：归 **B29F1**；B11F1 只保证**携带与导出**。

#### C.4 各导出路径的字段契约

| 路径 | 载体 | fan-out 字段 | 约束 / owner |
|---|---|---|---|
| **`stream(mode="tasks")`** | `PregelTask`（**7 字段冻结**） | 按 **I-EXPORT-4 的关联公式**（`name` + `path`）与 `TraceRecord.task_id` **1:1 关联**；**不内联**完整描述符 | B8F2 的四键信封 / `PregelTask` 冻结面**不变**；若未来要单路内联，须 B8F2 自身增量 + 追认 |
| **`TraceSink.on_trace_record`** | `TraceRecord`（B19F1） | **`fanout: Mapping[str, Any] \| None`**（5 键 + 可选 `producer_node`） | B19F1 **只增**一个可选字段；标准任务 = `None`；每任务 1 条记录 |
| **`TraceRecord.to_jsonable()`** | 纯 dict | `fanout` **原样**出现（已 JSON-safe） | B19F1；既有 13 字段名不变 |
| **JSONL（B20F1）** | `kind="trace_record"` 行 | `fanout` 原样；`kind` 不改 | B20F1；MUST NOT 改名 / 重定义 / 丢弃；⚠️ fan-out 任务的 `input_state` **就是 `arg` 原样** ⇒ 若它不可 JSON 序列化，B20F1 MUST 对 `input_state` 采用与 FR-030 **同款**的 best-effort 投影（字段名不变；标准任务的 `input_state` 行为不变） |
| **查询（B20F2）** | 结果元素 | `fanout` 原样返回 | B20F2；未知额外字段的既有丢弃规则不变 |
| **OTLP（B21F1 / B35F1）** | 专用 fan-out span / OTel event | `freegraph.fanout.producer_task_id` / `.producer_node` / `.target` / `.send_index` / `.timeout`（JSON 字符串）/ `.arg`（JSON 字符串） | B35F1 定义映射；B21F1 逐键直映射 `attributes`；**不得**改写 B18F1 的节点 span 空属性口径 |
| **LangFuse / Phoenix / OpenLIT（B35F1）** | OTLP | **5 个必需属性键 + 可选 `producer_node`** 可见 / 可查询 | B35F1 验收：本地 collector 实收 + 三后端示例 + 失败隔离 |

> **实现链路**：L2 `TaskTraceMeta.fanout` / `build_trace_payload`（`_span_hook.py`）→ L5
> `_producer.py` → `TraceRecord.fanout`（`_record.py`）。**B11F1** 负责 L2 侧描述符生成；
> **B19F1** 负责 L5 字段与构造（T104 / Δ-3）。
>
> **零副作用**：未注入 `TraceSink` / 未请求 `stream(mode="tasks")` 时，描述符**不产生额外 I/O、不改变
> 运行期行为**（沿用 B18F1 / B19F1 的既有零副作用口径）；「数据可导出」不等于「默认出站」。

> **OTLP 载体的拍板层级（明确标注）**：`freegraph.fanout.*` 的**字段名与语义已冻结**（上表）；
> 「专用 fan-out span」还是「OTel event」由 **B35F1 的 plan 决策**拍板（两者都可保住 B18F1 的节点 span
> 空属性口径）。B11F1 只要求：**LangFuse / Phoenix / OpenLIT 必须能收到并查询** 5 个**必需**键
> （`producer_node` 为可选；描述符未带时 OTLP 侧 MUST 省略该属性，不得伪造）。

> ⚠️ **`stream` 单路重建的边界（有意取舍）**：为保住 B8F2 的四键信封与 `PregelTask` 七字段冻结面，
> `stream(mode="tasks")` **不内联**描述符；完整重建 = `PregelTask.id`/`path` **join** `TraceRecord.task_id`
> 的 `fanout`。若发起者要求「单看 `tasks` 事件即可重建」，那是 **B8F2 的增量**（需破信封 / `PregelTask`
> 冻结面并追认），**不属于本轮 B11F1 spec 的现行 MUST**。

---

### D. 上游对齐审计（`langgraph 1.2.11`）

#### D.1 `P-02` 更新为 SAME（关闭 `X-5` / `F-7` 的 P3-8）

| 项 | 上游（1.2.11） | freegraph 现行 | 关系 |
|---|---|---|---|
| `Send` 可变性 / 哈希性 / `timeout` | `types.py:704-792`：`__slots__ = ("node","arg","timeout")` · `__init__` `:757-776`（`timeout` keyword-only）· `__hash__` `:778-779` · `__eq__` `:786-792` | `src/freegraph/contracts/types.py:136-174`：可变 + 可哈希 + `timeout: TimeoutPolicy \| None`；`hash == hash((node,arg,timeout))`；`arg` 不可哈希 ⇒ `TypeError` | **SAME** |

- **B1F1 2026-12-03 对应位置**：`specs/b1f1-contracts-core/spec.md` 的
  `## 2026-12-03 B1F1 载体对齐（增量）` §A Q3 / §B FR-101 / §C SC-106；
  `COMPAT.md` 的 `Send` 行与 `Y-03 已撤销` 注记。
- **X-5**：**已关闭**（旧 DIFF 仅历史注记）。
- **F-7**：`上游对齐审计.md` §3 第 13 行的「可变性 / 哈希性 / `timeout`」三项 **已由 B1F1 关闭**
  （P3-8 结项）；`P-05`（`Command.goto` 可装 `Send`）早已由 B11F1 关闭。

#### D.2 `P-15`：`Send.timeout` 进入 PUSH 任务（数据面 SAME）

- 上游：`pregel/_algo.py:1104`
  `timeout=packet.timeout if packet.timeout is not None else proc.timeout` ⇒ **`Send.timeout` 优先，
  缺省回退目标节点策略**；`pregel/_algo.py:1460` 重建 `Send` 时保留 `timeout`；
  `types.py:711-718` 的 docstring 逐字「If omitted, the target node's timeout policy is used」。
- **实测 E-12（2026-12-04）**：PUSH 任务 `PregelExecutableTask.timeout` 逐任务携带
  `TimeoutPolicy(run_timeout=1.5)` / `None`；**同步**节点 + `timeout` 执行时上游抛
  `ValueError: Node timeouts are only supported for async nodes…`（执行面边界，B29F1 必读）。
- freegraph：B11F1 **携带并导出** `timeout`（FR-028 / §C.1）；**执行归 B29F1（GAP-1）**。
- 关系：**数据面 SAME**；执行面 = **v1 缺口（GAP-1）**，不是「故意 DIFF」。

#### D.3 `P-16`：PUSH 任务路径 / `send_index` / `PUSH_TRIGGER`

- 上游 PUSH 任务路径 = `(PUSH, parent task path, idx, id of parent task, Call)`（`_algo.py:802-803`）；
  函数式 API 用 `(PUSH, idx)`（`:962-965`）；`PUSH_TRIGGER` 定义 `:516`、装配 `:986`；
  `TASKS` = `Topic(Send, accumulate=False)`（`pregel/main.py:809`）。
- **实测 E-13（2026-12-04）**：`Command.goto` 的 Send 形态 PUSH 任务
  `path == ("__pregel_push", 0, False)` / `("__pregel_push", 1, False)` ⇒ `idx` = 载荷内 `Send` 序号；
  `id` 为上游内部 UUID / 哈希（不是 `superstep:TaskId`；freegraph 的 I-EXPORT-4 是独立口径）。
- freegraph：**不引入** `TASKS` / `PUSH_TRIGGER` / 路径体系（**结构差异 · 非行为偏离**，已在
  `contracts/upstream-parity.md` §5 登记）；但**数据面**保留 `producer_task_id` + `send_index`
  ⇒ 与上游的 `parent task path` + `idx` **可一一对应**。
- 顺序审计：上游 `_algo.py:253-256` 的「sort tasks on path」⇒ 标准触发（PULL）先按目标节点名序，
  fan-out（PUSH）按 `TASKS` 序号；freegraph 现行实现 `superstep.py:1404-1408`（`sorted(state.fanout)`
  + 载荷内 `task.index`）与 `:1422-1437` 的 TaskId 分配、`:1544-1550` 的 `PregelTask.path` 与此**同序**。
- 结论：**任务路径 / 顺序 / `PUSH_TRIGGER` 审计通过**；结构差异**不影响可观察行为**。

---

### E. v1.0 runtime / export 缺口与 owner（无 v2）

见 **FR-032** 的表。补充说明：

- **B11F1 自身闭合**：fan-out 落点 / 入参替代 / N 次调用 / 并发 / 错误 / 写入归并 / `task_id` /
  pending writes / 中断（沿用 2026-11-14 基线）；**描述符 + JSON-safe 投影 + 5 个导出路径**（§C）；
  **PARENT 归属消息**（FR-031）；**零新增公开符号**（FR-027）。
- **不属 B11F1、但必须在 v1 闭合**：GAP-1…GAP-5 全部有 **v1 owner**（B29F1 / B27F1 / B30F1 / B34F1 /
  B35F1+B21F1）；**没有任何一项写「v2」**。
- **mermaid**：`draw_mermaid()` 已由 B22F1 / B33F1 交付；B11F1 **不**承担图渲染，但 fan-out 的
  **运行时数据面**必须可导出——这正是 §C 的职责。
- **IDE 边界**：freegraph **不做前端本体**；B34F1 只留**可调用钩子 / SDK**；B11F1 的描述符即其事件载荷字段。

---

### F. 回溯修订登记（**只登记 · 2026-12-04 spec 轮不改**）

> **纪律**：以下文件在 **2026-12-04 spec 修订轮**不动；后续 `/speckit.plan`、`/speckit.tasks` 与
> 实现轮逐项落地。**该历史边界不约束后续 plan/tasks/contracts 更新**（已发生）。
> 「拆分而不删」：既有断言 / 字段**一条不删**，只增补 / 改事实性措辞。

| # | 文件 / feature | 需回溯的内容 | owner | 状态 |
|---|---|---|---|---|
| F-17 | `specs/b11f1-send-fanout/contracts/send-contract.md` **§6.2 / §6.4 / §6.5** | §6.2 `goto` 缺省改 `()`；§6.4 `contracts.__all__` **23**（不是 20→21）；§6.5 `NodeFunc` 注记保留；新增 §6.6 fan-out 描述符 / timeout 携带 | B11F1（下一棒） | ✅ 已更新 |
| F-18 | `specs/b11f1-send-fanout/contracts/upstream-parity.md` **P-02 / P-09** | P-02 改 **SAME**（B1F1 2026-12-03）；P-09 保持；新增 **P-15 / P-16**；X-5 标「已关闭」 | B11F1（下一棒） | ✅ 已更新 |
| F-19 | `specs/b2f1-contracts-protocols/contracts/public-api.md` | 23 符号面 + `TimeoutPolicy` + `Send` 三字段（B1F1 已落地，核对措辞）；C18 统计 / C22 九字段 / C26 B27F1 / `NodeFunc` 七形态同步 | B2F1 / B24F1 | ✅ 已核对（23；2026-12-04 修复轮同步 C18 / C22 / C26 / NodeFunc） |
| F-20 | `specs/b2f2-public-api-facade/contracts/facade-api.md` | 门面 **8** 符号面不变；`Send` 来源 L1；`Command.goto` 缺省 `()`；`Send` 可变 + 可哈希 + 三字段 | B2F2 | ✅ 已更新（2026-12-04 修复） |
| F-21 | `COMPAT.md`（**B11F1 行 / `Send` 行 / `TimeoutPolicy` 行**） | B11F1 行补「fan-out 导出描述符 + timeout 携带（执行 B29F1）」；`Send` 行补「可变 / 可哈希 / 三字段」；`TimeoutPolicy` 行补「B11F1 导出引用」；`Send` / C 行的「已落地」改为「契约已登记；实现待 T097/T098」 | B24F1 | ✅ 已更新（**2026-12-04 修复轮**；owner B24F1，B11F1 经发起者授权代落地事实性措辞；F-32 为 B24 矩阵落地） |
| F-22 | `harness/verification/B11F1/manual-verification.md` | 2026-12-04 的 Q1–Q8 **决策记录** + 新增 FR-SC + v1 缺口 owner 的**登记**；**不发起第二次破冻面追认**（F-15/F-16 归下游 B19F1/B24F1）；不得伪造输出 | 发起者 / B11F1 | ✅ 已记录（**2026-12-04 修复轮**，非追认） |
| F-23 | `tests/runtime/test_send_fanout.py` / `tests/runtime/test_send_contract.py` | 新增 / 修订：timeout 携带 · 描述符 5 键 · arg 投影 · 运行期 arg 不变 · 三值 `goto` | 实现阶段 | ⏳ 待 |
| F-24 | `tests/differential/parity_probe.py`（**D-29…D-37 + D-145…D-147**） | 新增 fan-out **timeout / producer_task_id / send_index** 的差分（**D-145 起续编** · 不复用旧号）；既有 D-29…D-37 不重编号 | 实现阶段 | ⏳ 待 |
| F-25 | `tests/contracts/test_architecture.py`（**L1 = 23**） | 已为 23（B1F1）；补 `TimeoutPolicy` 成员 / `Send` 三字段断言；**不新增门禁编号** | 实现阶段 | ✅ 已核对（23） |
| F-26 | `plan.md` / `tasks.md` | 新增 FR-025…FR-033 / SC-023…SC-029 的任务与追溯；**2026-12-04 spec 轮不动** | 下一棒 | ✅ 已更新（T096–T107） |
| F-27 | **B18F1**（span 生产） | 节点 span `attributes` 保持空；fan-out 的 OTLP 导出走**专用 span / OTel event**（B35F1 定义），MUST NOT 污染节点 span | B18F1 / B35F1 | ⏳ 待接线（契约注记已加） |
| F-28 | **B19F1**（`TraceSink` / `TraceRecord`） | **只增** `TraceRecord.fanout`（5 键 + 可选 `producer_node`；**位置在现有 13 字段之后、缺省 `None`**）⇒ 字段数 **13 → 14**，既有 13 个名字不动；`to_jsonable()` 原样输出；每任务 1 条；fan-out 任务的 `input_state` 导出时按 FR-030 投影（运行期不变） | B19F1 | ✅ 契约已更新 / ⏳ 代码待 B19F1（**F-15 的子项**；B11F1 只登记） |
| F-29 | **B20F1**（JSONL） | `kind="trace_record"` 行含 `fanout`；「全部 13 字段」计数改为 **14**（既有 13 个名字不改）；`kind` 不改；不可序列化的 fan-out `input_state` 按 FR-030 投影后落盘 | B20F1 | ✅ 契约已标注 / ⏳ 代码待 B20F1 |
| F-30 | **B20F2**（查询） | 结果含 `fanout`；「`TraceRecord.to_jsonable()` 全部 13 字段」计数改为 **14**；不重命名 / 不丢弃；既有未知字段规则不变 | B20F2 | ✅ 契约已标注 / ⏳ 代码待 B20F2 |
| F-31 | **B21F1 / B35F1**（OTLP / LangFuse） | `freegraph.fanout.*` 的 **5 个必需键 + 可选 `producer_node`** 映射（缺省时 OTLP 省略该属性）；本地 collector 实收；三后端示例；失败隔离 | B35F1（+ B21F1） | ✅ 契约已标注 / ⏳ B35F1 实跑 |
| F-32 | **B24F1**（COMPAT 矩阵） | 修 **Y-03 / 不可变 / v2 / 22 符号** 的陈旧口径；`Send` 行事实性更新；零新增行 | B24F1 | ✅ 已落地（**2026-12-04 修复轮**；owner B24F1，B11F1 代落地事实性措辞） |
| F-33 | **B8F1 / B13F1 / B14F1 / B15F1** | B8F1：条件边返回 `Send` 复用同款任务 + 描述符；B13F1：fan-out 轮计入 `recursion_limit`；B14F1 / B15F1：pending writes / `task_id` / 中断现场 | 各 owner | ⏳ T107（下游段 · 非阻塞） |
| F-34 | **B27F1 / B29F1 / B30F1 / B34F1 / B35F1 / B25F1** | GAP-1…GAP-5 的 v1 验收；B25F1 最终验收覆盖 fan-out 导出 | 各 owner | ✅ 登记完成（**2026-12-04 修复轮**）；下游验收归各 owner / T107 |

---

### G. 与旧基线的冲突对照（历史 → 现行）

| 旧口径（2026-11-14 基线） | 现行口径（2026-12-04） | 权威来源 |
|---|---|---|
| H-3 / P-02 / X-5：`Send` **frozen + 不可哈希 + 无 `timeout`**，类型变更「不属本 feature」 | `Send` **可变 + 可哈希 + `timeout: TimeoutPolicy \| None`**；三字段；**B1F1 2026-12-03 已关闭** | COMPAT `Send` 行 · B1F1 FR-101 / FR-107 · `types.py:136-174` |
| `Send` 只有 `node` / `arg` | `node` / `arg` / `timeout`（`timeout` keyword-only） | B1F1 FR-101 · 上游 `types.py:757-776` |
| `Command.goto` 缺省 `None`（send-contract §6.2） | 缺省 **`()`**；`Command()` 合法；显式 `None` 容忍且可区分 | B1F1 FR-102 · `types.py:209` |
| F-5 / send-contract §6.4：`contracts.__all__` **20 → 21** | **23**（B8F2 的 `StreamWriter` + B1F1 的 `TimeoutPolicy`） | `public-api.md` §0 · `test_architecture.py` 23 |
| Key Entities：`Send` = 不可变（`node` / `arg`） | **可变 + 可哈希 + 三字段** | 同 FR-025 |
| SC-014 / SC-015：「不可哈希」/「21 个符号」 | 「可哈希 / `arg` 不可哈希时 `hash` 抛 `TypeError`」/「**23** 个符号」 | SC-023 / SC-025 |
| Out of Scope：载体变更归 P3-8 | **B1F1 2026-12-03 已关闭**；B11F1 不重复改 | COMPAT `Y-03 已撤销` |
| Out of Scope：`async` 属 **v2** | **B30F1（v1 第 29 步）** | COMPAT v1 清单 |
| Out of Scope / 代码：`Send.node == PARENT`「子图属 **v2**」 | **B27F1（v1 第 22 步）**；消息点名 B27F1 | COMPAT v1 清单 · Q4 |
| Out of Scope：可观测面全部归 B19F1 | B11F1 **必须给 fan-out 描述符字段契约**；B18F1 / B19F1 / B20F1 / B20F2 / B21F1 / B35F1 承接落盘与第三方 | §C · Q2/Q3 |
| fan-out 任务不带 `timeout` | 任务元数据 / 描述符**携带** `timeout`（`null` = 未提供）；执行归 B29F1 | Q1 · 上游 `_algo.py:1104` |

---

### H. 验收、完成判据与下一棒

**本轮完成判据**：
1. 现行条款**不再**与当前代码 / B1F1 2026-12-03 / COMPAT 的 B11F1 行冲突；
2. 旧口径以**历史注记**保留，新口径有来源（COMPAT / B1F1 / 上游行号 / 当前代码）；
3. 5 个决策点均有明确答案（Q1–Q5 全部 A）；2026-12-04 修复轮另有 **Q6–Q8**（`send_index` 统一重编号 / 旧快照缺键跳过 / `NodeFunc` 七形态），记录于 `manual-verification.md`；
4. v1 缺口逐条有 owner（GAP-1…GAP-5），**没有「留给 v2」的 runtime 项**；
5. fan-out 描述符的字段、JSON-safe 投影、stream / trace / JSONL / 第三方路径已写清；
6. 回溯修订文件已在 §F 逐项登记。

**验收判据**：SC-023（载体）· SC-024（`goto` 三值）· SC-025（23 符号）· SC-026（任务元数据 / timeout）
· SC-027（描述符 JSON-safe / 运行期 arg 不变）· SC-028（PARENT + v1 owner）· SC-029（回溯登记 / 本轮零源码改动）。

**未决项（明确标注为 plan 级 / 下游 owner，不是本 spec 的歧义）**：

| 项 | 拍板层级 | 现状 |
|---|---|---|
| OTLP carrier = 专用 fan-out span 还是 OTel event | **B35F1 的 plan 决策** | 字段名 / 语义已冻结；两者都满足「LangFuse 可见 5 键」 |
| `stream(mode="tasks")` 是否内联描述符 | **B8F2 的增量决策** | 现行：不内联，按 I-EXPORT-4 join；若内联需破四键信封 / `PregelTask` 冻结面 + 追认 |
| 投影钩子的具体落点 / 函数名 | **B19F1 / B11F1 实现阶段** | 现行已冻结为内部 `_project_arg` / `_describe_fanout`（下划线命名）；只允许替换实现，不新增公开符号 |
| `Send.timeout` 的计时 / 取消机制 | **B29F1** | 现行只要求「携带 + 导出 + 不静默丢」 |
| async fan-out 的调度器接缝 | **B30F1** | 现行要求与同步描述符同构 |
| IDE / SDK 的传输形态（迭代器 / SSE） | **B34F1** | 现行要求「零出站 + 可重建 5 键」 |
| `TraceRecord` 13 → 14 字段的**正式追认** | **下游 B19F1（F-28）** | B11F1 只登记契约；冻结面实测 / 追认归 B19F1，**不触发本 feature 第二次追认** |

**下一棒（明确）**：
- `spec.md` / `plan.md` / `tasks.md` 已同步（FR-025…FR-033 / SC-023…SC-029 · T096–T107）；
  **T096–T107 已全部完成**（2026-12-04 实现轮收口 · 全量 2530 passed / 18 预先存在环境失败 /
  79 skipped · 守卫 G25 / G30 PASS）⇒ 下一步跑 `/speckit.analyze` 复核。
- **实现前** MUST 先完成 §F 的**契约 / 登记**（`contracts/send-contract.md` / `contracts/upstream-parity.md` /
  `COMPAT.md` 已由 2026-12-04 修复轮落地）；**人工验证记录在实现后写就**，并作为合入前门禁
  （记录写就后才能运行 SC-029 的守卫测试）；**F-15 / F-16 / PR-15 的冻结面归下游 B19F1 / B24F1**，
  B11F1 只登记，**不发起第二次追认**（宪法 v1.9.0 ③）。—— **已按此顺序执行**（契约先行 → 实现 →
  人工记录 → 守卫）。
- **2026-12-04 spec 修订轮**对 `src/**` / `tests/**` 零改动；**实现轮**（T096–T101 / T107）已按
  F-23 / F-24 / F-25 增补测试并保持既有 fan-out 用例（历史 95/95 + delta T096–T107）**全绿**
  （全量 2530 passed · 18 条失败均为预先存在环境问题 · 与 HEAD 基线逐一相同）。
