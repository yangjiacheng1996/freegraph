# Feature Specification: B9F1 · `Command` 原语（`goto` / `update` + `Command.PARENT`）

**Feature Branch**: `b9f1-command-primitive`

**Created**: 2026-11-11

**Status**: Draft

**Input**: User description: "B9F1 · `Command` 原语（`goto` / `update` + `Command.PARENT`）—— 交付 `Command` 原语的**运行期语义**：节点可以返回一个 `Command`，同时表达「**跳转到哪个节点**」与「**更新哪些状态**」两件事；并支持 `Command.PARENT`（向父图跳转）。本 feature 的判定是：**跳转与状态更新必须同时生效**。"

---

## 承接条款（上游 feature → 本 feature）

> **宪法 v1.8.0「跨 feature 承接的接线通则」**：某个 feature 的规格中出现了**指名下一棒
> feature（ID + 里程碑）**的跨 feature 义务时，该条款 MUST 写入目标 feature 的提示词初稿
> ⇒ 由目标 feature 的 spec 落成 **FR + 裁定** ⇒ 其 tasks 与契约同步接线。
> **只接线 · MUST NOT 新增门禁编号 · MUST NOT 放宽任何门禁判据。**

| # | 承接方 | 里程碑 | 动作 | 来源 | 本 spec 落点 |
|---|---|---|---|---|---|
| **H-1** | **B7F1 → B9F1** | **M1** | **`Command.goto` MUST 落在 B7F1 已冻结的「边触发源」空间**（标识 `("e", 源节点名)`）⇒ **MUST NOT** 另造第三种跳转语义 / 第三类触发源标识 | 提示词初稿 **§2**（承接条款 · 跳转语义的落点）· `specs/b7f1-superstep-loop/spec.md` **FR-003** / **裁定 3**（两类触发源 · 两个标识空间）· `specs/b7f1-superstep-loop/contracts/superstep-contract.md` **§3.1** | **FR-002** · **裁定 1** · SC-001 / SC-007 |
| **H-2** | **B7F1 → B9F1** | **M1** | **`Command.update` MUST 与节点的普通 `dict` 返回值走「同一条写入路径」**（逐 key 应用归约器 · 未知 key ⇒ `InvalidUpdateError`）⇒ **MUST NOT** 绕过通道语义、**MUST NOT** 另写一条合并实现 | 提示词初稿 **§2**（更新语义的落点）· **§10**（风险提示：「两条合并路径迟早分叉」）· `specs/b7f1-superstep-loop/spec.md` **FR-005** / **FR-007** / **FR-032** · 契约 **§5.1** / **§5.4** | **FR-004** · **裁定 4** · SC-003 / SC-004 / SC-013 |
| **H-3** | **B7F1 → B9F1** | **M1** | **节点入参口径（裁定 26）与调度状态口径（裁定 27）MUST 照写**：入参 MUST 等于 `read_channels(子映射)` 的结果、子映射按「通道映射的顺序」构造；多轮入口的 `state` **MAY** 省略 ⇒ 本 feature **MUST NOT** 依赖「调用方复用同一个调度状态」 | `specs/b7f1-superstep-loop/spec.md` **FR-008** / **裁定 26** / **裁定 27** · 契约 **§1** | **FR-013** · SC-019 |
| **H-4** | **B1F1 → B9F1** | **M1** | **`Command` 的「类型」已在 L1 冻结**（`goto` / `update` / `resume` 三槽位 + `PARENT` 哨兵）⇒ 本 feature 只交付**运行期语义** ⇒ **MUST NOT** 改 `Command` 的字段与构造校验；⚠️ **唯一例外**（裁定 21 · 发起者特批）：**`NodeFunc.__call__` 的返回联合**放宽出「**命令列表**」⇒ **L1 符号集合与数量不变**（18 个 · G7 恒绿） | `src/freegraph/contracts/types.py:32-83`（`Command` · `PARENT` 在 `:64` · 构造期校验在 `:72-83`）· `harness/reports/Q8-图运行时最小契约.md:258`（**C16**） | **FR-006** · **FR-011** · **FR-015** · **FR-016** · SC-012 / SC-015 |

---

## 下游承接条款（本 feature → 下一棒）

> **宪法 v1.8.0**：本 feature 的规格中出现了**指名下一棒 feature（ID + 里程碑）**的跨 feature 义务时，
> 该条款 MUST 写入**目标 feature 的提示词初稿**（`harness/features/<目标 feature>.md`）
> ⇒ 由目标 feature 的 spec 落成 **FR + 裁定** ⇒ 其 tasks 与契约同步接线。
> **只接线 · MUST NOT 新增门禁编号 · MUST NOT 放宽任何门禁判据。**

| # | 承接方 | 里程碑 | 动作 | 本 spec 落点 | 接线状态 |
|---|---|---|---|---|---|
| **D-1** | **B9F1 → B12F1** | **M1** | 并发下 **`Command` 的语义 MUST 保持可判定**：① 同一 super-step 内多个节点并发执行时，**每个节点各自的 `goto` 目标 MUST NOT** 互相吞并（多目标的合并口径由 **B12F1** 拍板 —— freegraph v1 的并发合并顺序另议）；② **命令列表的并发维度**（补充 · 2026-11-11）：节点返回值已放宽出「**命令列表**」⇒ **多节点 × 多命令**的归并顺序 MUST 由 **B12F1** 一并拍板（可复现 · 不受完成时刻竞态影响）；③ **`Command.update` MUST 继续走 B7F1 的「批量合并路径」**（每通道**一次** `Channel.update(values)`）⇒ **MUST NOT** 为 `Command` 另写一条并发合并路径 | **FR-004** · **FR-008** · **FR-022**（不越界）· 裁定 3 | ✅ **已接线**：`harness/features/B12F1_并发执行与错误传播.md` **§2**「承接条款（B7F1 → B12F1）」块内追加 **B9F1 → B12F1** 一条（**只接线 · 逐条最小改动** · 未动其余内容） |
| **D-2** | **B9F1 → B10F1** | **M1** | **`Command.resume` 的「运行期行为」归 B10F1** ⇒ 本 feature 只承诺「`Command(resume=...)` **被接受**」（不抛错 · 不写入 · 不跳转）⇒ B10F1 MUST 在此基础上实现恢复闭环，且 **MUST NOT** 改写本 feature 的 `goto` / `update` 语义 | **FR-011** · **FR-022** · SC-012 | ✅ **已接线**（既有）：`harness/features/B10F1_interrupt与resume.md` **§7** 逐字「`Command` 的类型在 B1F1、`goto`/`update` 语义在 **B9F1**」· **§4** FR-003 已把 `Command(resume=...)` 作为恢复输入 ⇒ **无需改动** |
| **D-3** | **B9F1 → B19F1** | **M3** | **触发源暴露口径**：`Command.goto` 的触发源与**静态边同源**（`("e", 源节点名)` · 裁定 1）⇒ 若 span 要展示「被什么触发」，MUST 由 **B19F1** 在**触发判定层统一暴露**（静态边与 `goto` **一起**给）⇒ **MUST NOT** 只暴露 `goto` 一类（可观测面只剩一半）；且 **B9F1 刻意未**新增任何「跳转观测字段」（四字段冻结面不动）⇒ B19F1 **MUST NOT** 期待B9F1 预先提供跳转记录 | **FR-002** · **FR-022** · SC-025 · 裁定 1 / 裁定 18 / **裁定 19** | ✅ **已接线**：`harness/features/B19F1_TraceSink与current_span.md` **§2**「背景与上下文」末尾追加**B9F1 → B19F1** 一条（**只接线 · 逐条最小改动** · 未动其余内容） |
| **D-4** | **B9F1 → B6F1** | **M2** | **节点函数的返回形态**：`NodeFunc.__call__` 已放宽出「**命令列表**」⇒ `add_node(name, fn)` MUST 接受该形态（**透传** ⇒ **零代码改动**）⇒ **MUST NOT** 在构建层另行拒绝「列表返回」的节点函数 · **FR-001** · **裁定 21**| SC-015 | ✅ **已接线**：`harness/features/B6F1_StateGraph构建器.md` **§2.1** |
| **D-5** | **B9F1 → B8F1** | **M2** | **`node_writes` 的归属口径**：`Command.update` 的写入**归源节点** ⇒ B8F1 的 fresh 读（「本节点**本次**写入」）**读得到**；分组维度**不变** ⇒ **零改动** · **FR-004** · **裁定 16**| SC-022 | ✅ **已接线**：`harness/features/B8F1_条件边路由与fresh读.md` **§2.1** |
| **D-6** | **B9F1 → B10F1** | **M1** | **`Command` 的两条路径的边界**：`Command` 作为**图的输入**（`invoke(Command(resume=...))`）**不属** B9F1（归 **B7F3 / B10F1**）；L1 允许 `None` 而 B7F1 运行时拒绝它 ⇒ **既有偏差**（已登记）⇒ `resume` 语义**不受**影响 · **FR-011** · **裁定 7** / **裁定 21**| SC-012 | ✅ **已接线**：`harness/features/B10F1_interrupt与resume.md` **§2.1** |
| **D-7** | **B9F1 → B11F1** | **M1** | **`Send` 的落点**：MUST 与 B9F1 的「`goto` 落点 = **边触发源**空间」**同族**（MUST NOT 另造第三种跳转语义）；上游的 fan-out 是**一条** `Command` 的 `goto` 里放**多个 `Send`** ⇒ **不需要**「命令列表」形态 ⇒ **MUST NOT** 把「命令列表」当作 fan-out 的必需载体 · **FR-002** · **裁定 1** / **裁定 9** / **裁定 15**| SC-001 / SC-021 | ✅ **已接线**：`harness/features/B11F1_Send动态fan-out.md` **§2.1** |
| **D-8** | **B9F1 → B22F1** | **M3** | **`goto` 可为序列 ⇒ 渲染须画多条边**；且 freegraph 的 `Command` **非泛型** ⇒ 渲染侧**无法**从类型标注取目标 ⇒ 目标只能来自**运行期**的跳转记录 ⇒ **B22F1 MUST 自行设计**该来源（**DR-1**） · **FR-002** · **裁定 9** · 引文差异 **⑩**| SC-001 | ✅ **已接线**：`harness/features/B22F1_get_graph与draw_mermaid.md` **§2.1**。⚠️ **2026-11-20 注记**：本条的运行期记录方案已被 **B22F1 的静态声明**取代（`Command` 泛型化 + `destinations`，T-4）；B9F1 的 `goto` 运行期语义**不变**。 |
| **D-9** | **B9F1 → B24F1** | **M4** | **兼容矩阵的定稿**：MUST 保留 B9F1 对 `Command` / `NodeFunc` 两行的更新（**零新增行** · **等价程度 MUST NOT 变**）⇒ **MUST NOT** 按旧措辞回退 · **FR-016** · **裁定 20** / **裁定 21**| SC-015 | ✅ **已接线**：`harness/features/B24F1_打包分发与兼容矩阵.md` **§2.1** |

---

## Clarifications

### Session 2026-11-11（澄清轮 · **发起者拍板**）

- **Q1**：节点既有**静态边**（固定下一站）又返回 `Command(goto=...)`（临时改道）时，两条路应该
  **都走**、还是 `goto` 把固定下一站**顶掉**？
  → A: **叠加** —— 静态边目标与 `goto` 目标**都**在下一轮被触发（与上游 LangGraph 1.2.11
  **实测同款**）。
  发起者的**概念锚点**（逐字）：「**Edge 是给框架和人看的，节点本身不知道 Edge 的存在**；
  而 `goto` 相当于 **Edge 在节点中的一个标签**，让节点能获取下一站 Edge 信息」
  ⇒ 静态边 = **框架层写死**的边 · `goto` = **节点层自己声明**的边 ⇒ **两者同类**
  ⇒ 节点**没有**「取消框架那条边」的语义 ⇒ **叠加**是自洽的（不是"顶掉"那种特批）。
  ⇒ 落点：**裁定 3**（已按此改写）· **FR-008** · SC-007 · Edge Cases（`goto` 与静态边并存）。
- **Q2**：节点声明了一条 `goto` 边、但目标**在本图里不存在**（拼错名字、或跳向 `Command.PARENT`
  这个 v1 还没有的父图）时，应该**当场报错**还是**悄悄跳过继续跑**？
  → C: **分开报错** —— 节点名不存在 ⇒ **`ValueError`**（写错了）；`Command.PARENT` ⇒
  **`NotImplementedError`**（"子图属 v2 能力"· 沿用仓库 `interrupt()` 未接线的**同款用法**：
  `src/freegraph/_primitives.py` 的 `interrupt()` 与 `StateGraph` 的方法在未接线时都抛
  `NotImplementedError` 并**点名归属的 feature**）。
  ⇒ 理由：`Command.PARENT` **不是写错了** —— 它是**合法常量**、只是**本版本还没实现子图**
  ⇒ 与「拼错名字」**语义不同** ⇒ 分开报错，用户（及下游 freechain）可分别捕获
  「还没做」与「写错了」。
  ⇒ 落点：**裁定 7**（已按此改写）· **裁定 8**（保持 `ValueError`）· **FR-005** / **FR-007** ·
  SC-005 / SC-009 · Edge Cases。
  ⚠️ **对 B7F1 不变量的刻意偏离（登记）**：B7F1 的「一个 feature 只用**两种**内置异常
  （`ValueError` / `TypeError`）」⇒ B9F1 引入**第三种**（`NotImplementedError`）⇒
  **刻意偏离 · 已登记**（理由 = 「合法常量但能力未实现」与「值写错了」是**两种**语义，
  且仓库已有 `NotImplementedError` 的既有用法）⇒ MUST NOT 被当成实现漂移。
  **2026-12-15 增量注记（理由已变 · 拆分而不删）**：本裁定的**理由**「本版本还没实现
  子图」已失效（子图 = B27F1 已交付）；`Command(graph=PARENT)` 的**根语境** `NotImplementedError`
  判词已被**裁定 29 替换**为 `ParentCommand` 冒泡（X-5 · 破冻结面 · 发起者拍板 2026-12-15）；
  **`goto="__parent__"` 路径**的 `NotImplementedError` 判词由**裁定 30 保持**（V-14-goto）。
- **Q3**：节点返回 `Command(goto=END)` 时，`END` 应该表示「这一轮之后不再往下走、整张图就此结束」，
  还是「这个槽位不产生动作、不影响别的触发源继续推进」？
  → A: **不产生动作** —— `END` 只是「**这一位没有下一站**」（**空动作**）⇒ 不影响别的触发源
  （静态边 / 条件边）照常推进；**图是否结束由「收敛」决定**（没有任何触发源了自然就停）。
  ⇒ 理由：与上游 LangGraph 1.2.11 **实测同款**（上游把 `END` 特判成「不是节点、不需要分支过去」·
  `graph/state.py:1771-1774` · 实测静态边照走）；且语义更干净 —— **终止是「收敛」的结果**，
  不是某一条 `goto` 强行掐断的结果（否则「是谁终止的」在 trace 里说不清）。
  ⇒ 落点：**裁定 5**（已按此改写）· **FR-007** · SC-008 · Edge Cases。
- **Q4**：节点能不能一次性 `goto` **多个**目标（例如 `Command(goto=["a", "b"])`，下一轮两个节点都跑）？
  → A: **支持多目标** —— 序列里的每个目标**各自**成为下一轮的一条边（上游同款 · 已实测）。
  ⇒ 理由：① L1 冻结的 `goto` 类型本来就含「目标名序列」⇒ 契约层的类型面**言而有信**；
  ② 「一条边可以有多个目标」与静态边**完全同款** ⇒ 零新概念；③ **与 B11F1 的 `Send` 不重叠** ——
  `Send` 是「带**自定义入参**地分发到某个节点」，`goto` 是「跳到某个节点、沿用它自己的入参」
  ⇒ 两者是**两件事**，不因本条而混淆。
  ⇒ 落点：**裁定 9**（已按此改写）· **FR-007** · SC-011 · Out of Scope（`Send`）。
- **Q5**：`goto` 的目标必须被**记住**（直到源节点下次执行）⇒ 这处「运行期」存储**放在哪里**？
  → A: **放调度状态对象里**（B7F1 的 `SchedulerState` **增一个带缺省值的字段**）⇒
  `SchedulerState()` 的**构造签名与名字逐字不变** ⇒ 现有调用方（**B7F2 / B7F3 / B8F1 / B12F1**）
  **零改动**。
  ⇒ 理由：① B7F1 已把「已消费版本 / 轮次计数 / 各通道版本」这些**运行期记录**统一放在调度状态里
  （那是它的既定归属 · 裁定 16 / 21）⇒ `goto` 目标**同址**才不出现第二套状态；② B（另建状态对象）
  要改 B7F1 已冻结的**入口签名** ⇒ 四个下游 feature 全要改；③ C（放进图规格）破坏「同一份规格可
  安全跑多次」的可重复性承诺；④ 只**增一个带缺省值的字段** ⇒ **不改变任何构造签名与名字**
  ⇒ B7F1 的**跨 feature 冻结面不破**。
  ⇒ 落点：**裁定 12**（已按此改写）· **FR-002** · SC-015 / SC-019 · plan 阶段的**登记项**
  （字段名由 plan **冻结**）。

### Session 2026-11-11（澄清轮 · **第 2 次** · 发起者拍板）

- **Q1**：节点能不能返回**一个命令列表**（例如 `return [Command(goto="a"), Command(update={...})]`），
  让一个节点同时发出多条命令？
  → B: **支持列表**（**上游同款**）—— 可返回 `list[Command | dict]`，多条命令按**列表顺序**依次生效；
  V-4 的返回值口径**一并放宽**。
  ⇒ **评估结论（发起者要求先评估兼容性）**：
  ① **对 `harness/demo/target.py`（MVP 验收契约 · 原则 III）零影响** —— 它**完全没用 `Command`**
  （节点一律返回普通 dict）⇒ 原则 III 冻结的 7 项同名同签名里也**不含** `Command`；
  ② **对 `harness/demo/acceptance.py` / `graph_core.py` 零影响** —— C16 只查门面**导出了** `Command`，
  用例是**单个** `Command(goto=END, update={...})`；
  ③ **对契约 C16 零影响** —— Q8 `:258` 逐字是 `Command(goto=..., update=..., resume=...)`，
  **不含**「列表返回」；
  ④ **对官方文档口径零影响** —— `harness/docs/oss/python/langgraph/use-graph-api.md:2122-2199`
  的公开用法是**返回单个 Command**；`Command[Literal["node_b", "node_c"]]` 是**类型参数**（给图渲染用），
  **不是**运行时列表 ⇒ 文档**未**把「返回命令列表」列为公开写法；
  ⇒ **真正受影响的只有一种写法**：照搬上游、节点 `return [Command(...), ...]` —— 而上游**支持**它
  （`graph/state.py:1456-1484` 的 `_get_updates` + `:1752-1758` 的 `_control_branch`）。
  ⇒ **「上游久经测试」这条在列表上成立一半**：上游**自己的高层代码**把「多个命令」**归一**成
  「一条命令 + 拼接的 goto」（`prebuilt/tool_node.py:895-910` 的
  `replace(parent_command, goto=... + output.goto)`）⇒ 上游也认为「多条命令」≡「一条命令、多目标、
  多 key 写入」⇒ 列表是**实现层的便利形态**、不是独立语义 ⇒ freegraph 支持它**不引入新语义概念**。
  ⇒ **发起者的偏好**（逐字）：「**LangGraph 上游是经过大量测试的，被证明是安全的，能与上游保持一致
  是我个人的偏好**」+「**多条命令按列表顺序依次生效，在一定程度上保持了串行，也是安全的**」
  ⇒ **判定**：与上游保持一致 ⇒ 选 **B**。
  ⇒ **成本可控**：只需**放宽** V-4 的返回值口径（`dict` / `Command` / `list[Command | dict]`）
  —— 属**协变放宽**（**接受面**变大 ⇒ 对既有调用方**零破坏** · 与**裁定 11** 同款）
  ⇒ 唯一**新写死**的口径 = 「多条命令写同一个 key ⇒ 按**列表顺序**合并」（串行 ⇒ 与上游
  `_get_updates` 的 `updates.extend(...)` 顺序**逐字一致**）。
  ⇒ 落点：**裁定 15**（新增）· **FR-001** · **FR-004** · **SC-021**（新增）· Edge Cases
  · Key Entities。
  ⚠️ **顺带登记两处与上游的既有差异**（不影响本决定 · 供 **B22F1** 图渲染侧参考）：
  ① 上游 `Command` 是**泛型** `Command[Literal[...]]`（类型参数用于**图渲染**）⇒ freegraph 的
  `Command`（**B1F1 冻结**）**非泛型** ⇒ 图渲染侧**无法逐字照抄**上游写法；
  ② 上游另有 `graph=` 字段承载 `Command.PARENT` ⇒ freegraph **无此字段**（`PARENT` 只能作
  `goto` 目标）⇒ 已在**裁定 7** 登记。
  **2026-12-15 增量注记**：本行为 **P3 对齐前历史口径** —— 2026-11-12 P3 已交付四语义槽
  `goto`/`update`/`resume`/`graph` **同名同义**（COMPAT :164 · freegraph `Command` 已有
  `graph` 字段）；`graph=Command.PARENT` 的运行期语义由本 spec 增量节兑现（裁定 28–31）。
- **Q2**：节点返回 `Command(update=...)` 时，这次写入在「**按节点分组的待写入**」（`node_writes`）里
  应该**记在谁名下**？
  → A: **归到返回该命令的节点名下**（上游同款 · 写入挂在产生它的那个节点上）
  ⇒ 理由：① **上游同款** —— 上游的写入按「**任务**」归属（`local_read` 读的正是
  「当前值 + **本任务**本次写入」）⇒ 归给**源节点**；② **B7F1 FR-006** 的「待写入**按节点分组**保留」
  本就是**为 B8F1 预留的复用前提** ⇒ 归给源节点才自洽（归到合成节点 ⇒ 与真实节点分家；
  不进 `node_writes` ⇒ 直接废掉 FR-006 的复用前提、B8F1 的 fresh 读读不到本次写入）；
  ③ 归属与「归一为同一份待写入」（裁定 4）**正交**：前者管「记在谁名下」· 后者管「怎么合并」
  ⇒ 两者 MUST NOT 互相替代。
  ⇒ 落点：**裁定 16**（新增）· **FR-004** · **SC-022**（新增）· 下游承接（**B8F1** 的复用前提）。
- **Q3**：节点用 `goto` 把流程送到某个目标节点时，那个目标节点如果**订阅的通道都没有值**
  （拿到的入参是空的），它还会照跑吗？它的入参又是从哪一刻的状态读的？
  → A: **照跑**（与静态边同款 · 上游实测同款）—— 目标在下一轮一定执行；入参 = 正常稀疏读，
  读的是**上一轮合并后**的状态（含源节点这次 `update` 的内容）。
  ⇒ **上游实测结论**（`langgraph 1.2.11` · 四组对照）：「静态边 + 目标关心的通道无值」⇒ **照跑**；
  「`Command(goto=...)` + 目标关心的通道无值」⇒ **照跑**（无值的 key **不出现** ⇒ 稀疏读同款）；
  「`Command(goto=..., update=...)`」⇒ 目标**读得到**源节点这次 `update` 的内容 ⇒ 与 A **逐字一致**。
  ⇒ **freegraph 的同款依据**：`goto` = 一条边（**裁定 1**）⇒ **边触发源本就没有「有值」门槛**
  （B7F1 FR-003 · 契约 §3.2「边触发源无值概念」）⇒ 既是边，就该享受边的**同款**待遇；
  另 B 会让 `goto` 长出**第二套触发规则**（违反 **H-1**）· C 等于塞进「自定义入参」语义
  （那是 **`Send`** 的活 · B11F1）⇒ 均排除。
  ⚠️ **如实登记的一处差异（非触发语义）**：上游节点默认读**整个 input schema**（稀疏），
  而 freegraph 的入参是「**订阅集 ∩ 有值集**」（B7F1 裁定 2 的**更窄**口径）⇒
  **入参的「范围」两者不同**，但**「跳过去就跑」这个触发语义完全一致**。
  ⇒ 落点：**裁定 17**（新增）· **FR-002** · **FR-008** · **SC-023**（新增）。
- **Q4**：`goto` 跳到哪里去了这件事，**要不要在执行结果里直接看得见**（比如结果对象里多一个字段记
  "谁跳到了哪"）？
  → A: **不加字段** —— 跳转的可观察证据 = 下一轮 `executed` 里出现目标节点 +
  **L1 的 `StateSnapshot.next`**（逐字对应上游 `types.py:688-689`）⇒ 已有现成出口。
  ⇒ **上游的设计（实测 + 源码）**：上游**没有**在「每步结果」里放「源 → 目标」的跳转映射 ⇒
  ① 上游把它记在**快照层**：`StateSnapshot.next` = 「**下一轮要执行的节点名**」（实测
  `get_state_history()`：第 1 步 `next=('a',)`、**第 2 步 `next=('z',)`** ← `a` 的 `goto="z"` 的落点）；
  ② 上游 debug 流的 task 块里，跳转痕迹是**通道名**（`payload.triggers = ('branch:to:a',)`）
  ⇒ 上游**没有**独立的「跳转记录」字段；
  ⇒ 而 **freegraph 的 L1 契约层已逐字冻结**了同款字段（`StateSnapshot.next` · B1F1）⇒ **现成出口已存在**；
  ⇒ 加字段会**破** B7F1 的**四字段冻结面**（四个下游 feature 都要跟进）；「只放内部」则判据
  **不可自动核对** ⇒ 易漂移。
  ⇒ 落点：**裁定 18**（新增）· **FR-002** · **FR-016** · **SC-024**（新增）。
- **Q5**：`goto` 这种「跳转」信息，**要不要在本 feature 就为将来的 trace（可观测层，B18F1 / B19F1）
  预留**一个出口？
  → B: **不预留代码、但接线** —— 在 `harness/features/B19F1_TraceSink与current_span.md` 里写明
  「`goto` 的触发源与静态边**同源**，属 B19F1 的**统一暴露口径**」⇒ 零代码预留 + 有据可查。
  ⇒ 理由：① **B7F1 的调度层同样没有**把触发源暴露到结果对象里（**静态边**也一样没暴露）⇒
  「trace 要看到触发源」是 **B19F1 的统一口径**问题（静态边 + `goto` **一起**解决）
  ⇒ 本 feature 单独只暴露 `goto` 会造成**一半的可观测面**；② 但按宪法 **v1.8.0**，这条跨 feature
  义务 **MUST** 写入**目标 feature 的提示词初稿** ⇒ 接线成本近乎为零、却让这条义务**有据可查**；
  ③ 上游的 debug payload 把触发源记作**通道名**（`triggers = ('branch:to:a',)`）
  ⇒ freegraph 侧的对应物是**边触发源** ⇒ 口径由 B19F1 统一拍板。
  ⇒ 落点：**裁定 19**（新增）· **FR-022** · **SC-025**（新增）· **下游承接 D-3**（B19F1 · M3）·
  `harness/features/B19F1_TraceSink与current_span.md` **§2**（**已接线**）。

### Session 2026-11-11（分析轮 · **发起者拍板** · 三件套一致性核验）

> **背景**：对 **spec / plan / tasks** 三件套做的一致性核验（FR **23/23** · SC **25/25** 双覆盖 ·
> 追溯表 **40** 行双向无空缺 · 任务格式 **40/40** 合规 · 宪法**无 MUST 冲突**）⇒
> 产出 **2 条 HIGH + 3 条 MEDIUM + 6 条 LOW**；其中 **3 条**属「**判据不可实现 / 不可判定**」⇒
> 由发起者逐条拍板（**只消除冲突 · 只补断言 · FR / SC 的编号与总数零变动**）。

- **Q1**：归一形状的 `writes` 用 `dict[str, Any]` ⇒ 命令列表里**两条命令写同一个 key** 时
  **后者覆盖前者** ⇒ 与 FR-004 / 裁定 15 的「不覆盖」「按列表顺序归约」**冲突** ⇒ **SC-021① 不可实现**。
  → A: 改为**每 key 一个值序列**（`dict[str, tuple[Any, ...]]`）⇒ 与 B7F1 的 `node_writes`
  （节点 → 通道 key → **值序列**）**天然同构** ⇒ **合并路径零改动**、**FR / SC 零变动**。
  ⇒ 落点：**data-model §2** · **contract §2** · tasks **T007 / T018** · **裁定 20**。
- **Q2**：FR-016 的「MUST NOT **触碰** API 兼容矩阵」与宪法原则 X 的「MUST 在**扩展 API 兼容面**的特性中
  **更新**清单」**字面互斥**。
  → A: 收敛为「**MUST NOT 新增行**；既有 `Command` / `NodeFunc` 两行的**措辞更新 MAY**（仅限事实性更新）
  ⇒ 其余行 MUST 一字不动」⇒ **只消除字面冲突 · 不放宽判据**。
  ⇒ 落点：**FR-016** · **SC-015** · plan 的 Constraints 表 · tasks **T012** · **裁定 20**。
- **Q3**：**SC-008** 的第三子句（门面 `END` 值 == L2 终止标记字面量）与 **SC-015** 的两个
  「**构造签名逐字不变**」子句**无任务承载** ⇒ 「断言成立率 == 100%」不可满足。
  → A: **并入 T030**（纯净性 / 结构纪律）**新增三条断言** ⇒ **不新增任务 · 不新增判据**。
  ⇒ 落点：tasks **T030** · 追溯表 · 判据总表 · **裁定 20**。

### Session 2026-11-11（分析轮 · **第 2 次** · 发起者拍板 · **破 L1 冻结面**）

> **背景**：上一轮（分析轮第 1 次）修完三处收敛后，**新发现**「L1 协议与运行时的返回形态**双向偏差**」：
> ① 协议允许 `None`（= 不写状态 · **忠实镜像上游** `graph/state.py:1459-1460`）而 **B7F1 的运行时
> V-4 拒绝它**（**既有偏差** · B7F1 的 parity 表未登记）；② **B9F1 新引入**：运行时接受**协议未声明**的
> `list[Command | dict]` ⇒ **协议与运行时分歧**（类型层不能标注列表返回）。
> ⇒ 发起者要求**先调研「L1 的设计是否周全」再决策**。

- **Q4**：L1 的 `StateDict | Command | None` 是否因为「当时没考虑并行模式」而留下了漏洞？
  → **调研结论（发起者认可）**：**L1 的设计在其目标内周全** —— ① `Command` 形态在 **B2F1 FR-001**
  就被明确列入（**控制原语在 L1 阶段即已规划**）；② `None`（空值 = 不写状态）**忠实镜像上游**
  （实测 `graph/state.py:1459-1460`：`if input is None: return None`）；③ **「多目标并行」在 L1 已覆盖**
  （B1F1 冻结的 `Command.goto: str | Sequence[str] | None`）⇒ **不是** L1 的漏洞；
  ④ 真正未被讨论的是**「一个节点发出多条命令」**这一维度 ⇒ **不是「考虑后否决」，是「未讨论」**。
  → **发起者的推论成立**：「命令列表」是**一个节点**的产出 ⇒ **不新增写者** ⇒ **无争抢**；
  **待写入隔离**（B7F1 FR-006）⇒ **无「谁先写谁赢」的顺序依赖**；**覆盖型通道同轮重复写 ⇒ 显式失败**
  （上游同款：`last_value.py:56-64` 的 `INVALID_CONCURRENT_GRAPH_UPDATE`）⇒ **不静默覆盖**；
  列表内部**按列表顺序**生效 ⇒ **可复现** ⇒ **上游设计经得起推敲**。
  → **B（破 L1 冻结面 · 返工）**：**同步放宽** `NodeFunc.__call__`（**符号集合与数量不变** ⇒ G7/G8 恒绿）
  + **回溯修订** B2F1 / B7F1 的文档 + **登记 + 追认** ⇒ **协议与运行时一致**。
  ⇒ 落点：**裁定 21** · **FR-001** · **FR-016** · **H-4** · 引文差异 **⑩** · plan 登记项 **R-7**
  · tasks **T041** · `src/freegraph/contracts/protocols.py` · B2F1 / B7F1 的文档回溯修订。
  ⚠️ **附带登记（既有偏差 · 不在本 feature 修）**：L1 允许 `None` 而 B7F1 运行时拒绝它 ⇒ 登记为遗留
  （**MUST NOT** 顺带放宽 B7F1 的 V-4 判据）。

### Session 2026-12-15（澄清轮 · 增量：`Command.PARENT` claim/delivery 兑现 · W1 · 串行步 23 · 发起者拍板）

> **证据基座**：本轮上游探针实跑（`langgraph 1.2.11` · P1…P12 · 详见增量节「上游证据」）+
> 源码重核。**订正**：claim/delivery 母版 = **`langgraph/pregel/_retry.py:618-632`（sync）/
> `:753-777`（async）**（提示词初值 `_internal/_retry.py:618-631` 有误 · `_internal/_retry.py`
> 仅 29 行为废弃 shim）；`pregel/_io.py:56-59` = **图输入侧** `InvalidUpdateError("There is no
> parent graph")` 母版（**不是** `ParentCommand` 冒泡母版 · 冒泡母版 = `graph/state.py:1761-1762`）。

- **Q1**：claim/delivery 兑现的范围边界——「单跳投递全链」还是「只做 invoke 路径 + 配套面余量」？
  → **A：单跳投递全链**（发起者拍板 2026-12-15）——claim/delivery 主体 + 配套面（stream 父 ns
  updates 信封 / checkpoint 父层归属 / 命令列表共存 / resume 交互判定）**一次做完**、每面独立
  可验收；**多层嵌套 = 单跳逐层合成**（上游实测：孙子图 PARENT 只投**直接父图** · 无远程跳转 ·
  `pregel/_retry.py:622-631` 逐层认领）；远程跳转不做（上游无对位物 · 违 H-1）。
  ⇒ 理由：① 悬空的 stream/checkpoint 面 = 死账（违「不留死账」纪律）；② 配套面形态已全部上游
  实测钉死（P4 父 ns 信封归**载体节点名** / P5 投递值归**父层 ns** 快照 / P7 命令列表兄弟元素
  丢失怪癖 / P12 与 resume 无冲突）⇒ 增量成本可控；③ 单跳合成与上游逐字对位。
  ⇒ 落点：增量节 FR 段（本轮续接编号）· 裁定 28。
- **Q2**：根图语境判词（V-14 保持 vs 对齐上游 `ParentCommand` 冒泡）？
  → **B：对齐上游冒泡**（发起者拍板 2026-12-15 · **破已签冻结面** · 发起者论据驱动）——
  节点返回 `Command(graph=Command.PARENT)` **一律抬 `ParentCommand`**（根图/子图分支统一 ·
  `superstep.py` 根语境 V-14 分支退役）；**有父帧 ⇒ 运行期认领投递**（Q1 = A）；**无父帧
  （根语境）⇒ 冒泡至调用方**（上游母版 `graph/state.py:1761-1762` + `pregel/_retry.py:628-631` ·
  本轮 P10 实证 `args=(Command,)`）。
  ⇒ **发起者论据（逐条采纳）**：① `NotImplementedError` 在 B27F1 已交付子图后是**假信号**
  （宣告「能力缺失」已不成立 · 类型级契约撒谎）；② freegraph **有消费方**——v1.0 圆满定义
  第③点「留下可调用的钩子 / SDK · 让用户开发自己的 IDE / RPA 工具」⇒ 用户的上游应用 =
  调用方 = 冒泡的承接面（上游 `remote.py:828-830` 同款靠重抬 `ParentCommand` 实现远程协同）。
  ⇒ **不变量保持**：不 catch 的用户 `invoke` 照样抛 `ParentCommand`（⊂ `FreegraphError`）⇒
  「显式失败优于静默」不破；「都失败」对普通用户依然成立（判词从「异常类型不同、语义等价」
  升级为「**同类对齐**」· 只换不放宽）。
  ⇒ **边界**：`goto="__parent__"`（V-14 goto 路径）与 `Send` 的 V-19/V-20 判词**不在本裁定**
  （归 Q3）；`__parent__` 保留名构造期 `ValueError` 不变；图输入侧 `invoke(Command(PARENT))`
  归 **B7F3 / B10F1**（上游对位 = `InvalidUpdateError("There is no parent graph")` ·
  `pregel/_io.py:58-59` · 本轮 P11 实证）⇒ 本 feature MUST NOT 越界。
  ⇒ **破冻结面程序**：COMPAT :164 段① 措辞替换（拆分而不删）· 既有断言翻转清单
  （至少 `test_b27f1_send_parent.py::test_root_command_parent_verdict_not_flipped` · 沙箱实测
  列全）· 追认文字落 `harness/verification/B9F1/manual-verification.md`（tasks 登记阻断合入项）。
  ⇒ 落点：增量节 FR 段 · 裁定 29。
- **Q3**：`Send(node="__parent__")` / `goto="__parent__"` 的失败信号（STRICTER 保持 vs 怪癖照抄）？
  → **A：保持两条显式失败**（发起者拍板 2026-12-15 · V-19 + V-14-goto 判词**一字不改**）——
  上游实测（本轮 P8/P9）：`Command(goto=Send("__parent__",...))` ⇒ 仅 `logger.warning`
  「Ignoring unknown node name __parent__ in pending sends」（`pregel/_algo.py:977-979`）
  + 忽略；`goto="__parent__"` ⇒ 仅 `logger.warning`「Task … wrote to unknown channel
  `branch:to:__parent__`, ignoring it.」（`pregel/_algo.py:311-313`）+ 忽略 · 图照常跑完。
  ⇒ **怪癖不照抄的理由（登记 · 原则 XI 例外通道 = 已签更严判词优先）**：
  ① 上游两条忽略均为**通用容错路径的副产品**（「未知通道」/「未知节点名」通用消息 ·
  无 PARENT 专属认领逻辑 · 上游未设计「忽略 `__parent__`」语义）⇒ 属怪癖而非设计意图；
  ② 照抄 = **静默数据丢失**进入内核（用户写了 PARENT 意图、图正常返回、什么都没发生 ·
  必现编程错误被藏起来 · 最难排查）；③ **同族一致性**：裁定 8（M1 已签：`goto` 指向不存在
  节点 ⇒ `ValueError` 而非上游的 warning+忽略）· US3（「静默失效」红线）· B27F1 D-13b
  （更严基线保持）三条已签判词同族 ⇒ 照抄将自相矛盾（同一图内「拼错的名字」报错、
  「`__parent__`」静默）；④ 与 Q2 = B **不矛盾**：Q2 对齐的 `graph=` 槽位在上游有真认领
  路径（可对齐语义）；本两条上游**无语义只有丢弃** ⇒ 为它们发明投递 = 另造第三种跳转
  语义（违 H-1）。
  ⇒ 落点：增量节 FR 段 · 裁定 30 · 负向判据逐字不动（既有测试零翻转）。
- **Q4**：投递 update 的键过滤与未知 key 口径？
  → **B：更严口径**（发起者拍板 2026-12-15）——投递给父图的 `update` 含**父图 schema 不存在**
  的 key ⇒ MUST 抛 **`InvalidUpdateError`**（`invalid_keys` 列出全部 · 与图内 C6 / H-2 **同型**）；
  **MUST NOT** 静默丢弃。上游实测（本轮 P3/P3b + 开 WARNING 级日志复跑）= **完全静默**（不抛错 ·
  连 `logger.warning` 都无 · key 凭空消失）⇒ 登记 **STRICTER DIFF（X-6）**。
  ⇒ 发起者理由（逐字）：「**否则用户以为程序跑着跑着卡住了，数据被卡没了**」——与 Q3 = A
  同一条哲学（静默丢失 = 必拦的 bug）；图内路径（H-2 / FR-004）**逐字不动**（跨图口径 = 新增
  更严判据 · 判据只可更严）。
  ⇒ 落点：增量节 FR-029 · 裁定 31 · SC-028。
- **Q5**：命令列表中含 PARENT 命令时，**兄弟命令**（普通 update / goto）如何处置？
  → **B：各自生效**（发起者拍板 2026-12-15）——兄弟命令照常走图内写入路径（裁定 15「列表按序
  依次生效」的**自然延伸** · 零新概念）+ PARENT 命令兑现投递；上游实测（本轮 P7 两组对照）=
  **兄弟元素静默丢失**（`_control_branch` 遇 PARENT 即 raise · `graph/state.py:1760-1762` ·
  `_write.py:123` 注释自证上游主动选择不持久化）⇒ **不照抄** · 登记 **DIFF（X-7）**。
  ⇒ 理由：① 裁定 15 已签「每条命令按列表顺序生效」⇒ 照抄丢弃会让「列表依次生效」与「含
  PARENT 时兄弟蒸发」自相矛盾；② 与 Q4 = B 哲学一致（零静默丢失）；③ 值对拍时该场景按
  「已登记分叉」判词处理（不算假 SAME）。
  ⇒ 落点：增量节 FR-028 · 裁定 32 · SC-029。
- **Q6**（补充拍板 · 发起者复核轮 2026-12-15 · 残留点①）：命令列表含 PARENT 时，兄弟命令
  「生效」的**可观察判据**定为哪种？（Q5 = B 未写死判据 ⇒ SC-029 原不可测）
  → **A：子图层生效 + 中断**（发起者拍板）——兄弟写入 MUST 在**本轮照常合并进子图状态**
  （子图层 checkpoint / `get_state(ns=...)` 可观察 · 非静默丢失）；`ParentCommand` 冒泡是
  **控制流信号、不是错误轮** ⇒ FR-012 原子性（「一轮出错 ⇒ 整轮写入不合并」）**不适用于本
  组合**（限定注记 · 只限定不放宽）；随后子图执行**按 bubble-up 中断**（与上游 P6 机制同形）
  ⇒ 兄弟写入 MUST NOT 被期待回传父图终态；PARENT 投递照常完成。
  ⇒ 落点：增量节 FR-028（判据写死）· FR-012（限定注记）· SC-029（可测化）· Edge Cases。

> **验收深度（发起者原提示词 Q5 · 项目管理面 · 按收窄纪律直接采纳推荐 A · 未占提问配额）**：
> **三层验收**——① 投递行为**值对拍**（同一「子图节点返回 `Command(PARENT)`」图在
> freegraph / 上游各跑一遍 ⇒ 父终态 / stream 信封 / checkpoint 归属逐项值对拍 · D-13 从
> 「DIFF 登记」升级为值对拍 · 缺席即 skip 纪律保留 · **假 SAME == 0**）；② **回归恒绿**
> （既有 goto/update/命令列表/resume 判据逐字不变 + 负向守卫按裁定 29/30 处置 + 零依赖门禁）；
> ③ **冻结面审计**（ns 载体零重造 · V-14/V-19/V-20 判词按裁定处置 · 契约层 50 恒定论证）。
> ⇒ 落点：增量节 FR-034 · 裁定 33。

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 节点同时跳转与更新状态（Priority: P1）

作为用户，我希望我的节点**一边跳到下一个节点、一边把状态更新写进去** —— 两者**必须同时生效**，
不能只生效其一（更不能「跳转把更新吞掉」或「更新把跳转吞掉」）。

**Why this priority**: 这是本 feature 的**全部存在理由**（立项书 §5.2 B9F1 行的小目标逐字：
「`Command` 跳转 + 状态更新同时生效」）—— 没有它，`Command` 只是一个数据类型。

**Independent Test**: 一个节点返回 `Command(goto=END, update={"messages": [...]})` ⇒ 断言两条**同时**成立：
① 流程**按 `goto` 终止**（不再有新节点被触发）；② 最终状态**包含**该更新（且按归约器合并）。

**Acceptance Scenarios**:

1. **Given** 一个节点返回 `Command(goto=END, update={"messages": ["via-command"]})`，
   **When** 执行该图，**Then** 最终状态**包含** `"via-command"`，且流程**按 `goto` 终止**
   （`goto` 之后没有任何节点被执行）。
2. **Given** 一个节点返回 `Command(goto="next", update={"count": 1})`，**When** 执行该图，
   **Then** 节点 `"next"` **被执行**（跳转生效）**且** 状态里 `count` **被写入**（更新生效）
   —— 两条断言**同时**成立。

---

### User Story 2 - `Command` 的更新走归约器（Priority: P2）

作为用户，`Command.update` 里写的 `messages` 应与普通节点返回一样**按归约器合并**，
而不是**覆盖** —— 而且两种写法 MUST **逐项一致**（否则我会遇到「换个写法行为就变」的坑）。

**Why this priority**: 提示词 **§10** 的风险提示点名：若 `Command` 与普通返回值走**两条**合并路径，
迟早出现行为分叉（如「未知 key 报错」只对 `dict` 生效）。这条故事是那条风险的**正面防线**。

**Independent Test**: 同一份图规格、同一个 key，分别用「返回 `dict`」与「返回 `Command(update=)`」
写入 ⇒ 两者的**合并结果逐项相等**；再用一个 schema 外的 key ⇒ 两者**都**抛 `InvalidUpdateError`。

**Acceptance Scenarios**:

1. **Given** 一个归约型通道已有 `["a"]`，**When** 节点分别以「返回 `dict`」与
   「返回 `Command(update=)`」写入 `["b"]`，**Then** 两次的合并结果**逐项相等**（`["a", "b"]`）。
2. **Given** 同一个图规格，**When** 节点以两种写法写入一个**未知 key**，**Then** 两者**都**抛
   `InvalidUpdateError`，且 `invalid_keys` **一致**。

---

### User Story 3 - `Command.PARENT` 被识别但不越界（Priority: P3）

> ⚠️ **2026-12-15 增量注记（拆分而不删）**：本故事是 **v1 无子图时代的旧判词**。现状：子图已由
> **B27F1 交付**、`Command.PARENT` 的 **`graph=` 槽位语义**由本 spec 增量节兑现
> （子图语境 = claim/delivery 投递 · 根语境 = `ParentCommand` 冒泡 · 裁定 28–31）；
> **`goto` 路径**的显式失败判词（`NotImplementedError`）由**裁定 30 保持**；
> `__parent__` **保留名**构造期 `ValueError` 不变。本故事全文保留为历史记录。

作为实现者，我希望 `Command.PARENT` 在 v1（**无子图**）时被**明确处理** —— 要么按普通跳转处理并给出
**可判定结果**，要么抛**明确异常** —— 而不是**静默失效**（流程悄悄跑偏、用户无从察觉）。

**Why this priority**: 提示词 **§3 P3** 逐字要求「行为可判定且有测试覆盖」；且 `__parent__` 与
用户自建的节点名可能**同名** ⇒ 不明确处理就会出现「跳到一个叫 `__parent__` 的用户节点」这种
**语义歧义**（宪法原则 VIII 的术语纪律）。

**Independent Test**: 传入 `Command(goto=Command.PARENT)` ⇒ 断言**显式失败**（点名 `__parent__`），
而不是「静默跑完」；再让图规格里出现一个名为 `__parent__` 的节点 ⇒ 断言**构造期即失败**。

**Acceptance Scenarios**:

1. **Given** 一个节点返回 `Command(goto=Command.PARENT)`，**When** 执行该图，
   **Then** 系统**显式失败**（`NotImplementedError`）并点名 `__parent__` 与「子图属 v2 能力」，
   **MUST NOT** 静默忽略。
2. **Given** 一份**含**名为 `__parent__` 的节点的图规格，**When** 构造该规格，
   **Then** **构造期即显式失败**（`ValueError` · `__parent__` 是**保留名**）。

---

### User Story 4 - 跳转目标写错时立刻报错（Priority: P4）

作为用户，我如果把 `goto` 写成了一个**不存在的节点名**，我希望**立刻得到明确的报错**，
而不是流程悄悄少跑一段、最后给我一个「看起来正常但少了一半」的结果。

**Why this priority**: 上游 LangGraph 对「跳到不存在的节点」是 **warning + 忽略**
（实测：`wrote to unknown channel branch:to:nope, ignoring it`）⇒ **静默失效**。
freegraph 的红线是「显式失败优于静默」⇒ 这条故事把上游的静默改成**可判定**。

**Independent Test**: 让一个节点返回 `Command(goto="不存在的节点")` ⇒ 断言**显式失败**且错误消息
**点名**该目标名。

**Acceptance Scenarios**:

1. **Given** 一个节点返回 `Command(goto="no-such-node")`，**When** 执行该图，
   **Then** 系统**显式失败**（消息点名 `"no-such-node"`），**MUST NOT** 静默忽略。
2. **Given** 一个节点返回 `Command(goto=123)`（既非 `str` 也非序列），**When** 执行该图，
   **Then** 系统**显式失败**（类型错误），**MUST NOT** 把 `123` 当成字符序列拆开。

---

### User Story 5 - 跳转与既有边并存时两边都不丢（Priority: P5）

作为用户，我的节点既有**既定的下一站**、又想临时**改道**时，我希望两件事**叠加**而不是互相取消 ——
`goto` **不吞掉**原有边，原有边也**不吞掉** `goto`。

**Why this priority**: 这是「跳转语义落点」最容易走偏的一处：`goto` 若被实现成「覆盖静态边」，
就会与上游**实测**行为分叉；反之若被实现成「另造第三种触发源」，就会违反 H-1 的承接条款。

**Independent Test**: 节点 X 有静态边 X→Y，且 X 返回 `Command(goto="Z")` ⇒ 断言 **Y 与 Z**
在**下一轮**都被执行。

**Acceptance Scenarios**:

1. **Given** 节点 X 有静态边 X→Y 且返回 `Command(goto="Z")`，**When** 执行该图，
   **Then** **Y 与 Z** 在下一轮**都被执行**（叠加）。
2. **Given** 节点 X 在第 1 轮返回 `Command(goto="Z")`、第 2 轮返回普通 `dict`，
   **When** 执行该图，**Then** 第 2 轮之后 **Z 不再**因 X 被触发（`goto` 只对**最近一次执行**有效）。

---

### User Story 6 - 空命令是「无操作」而不是「报错」或「乱跳」（Priority: P6）

作为用户，我写了一个**什么都没干**的命令（两个槽位都是空的），我希望它**什么都不做** ——
既不报错、也不乱跳、也不写脏状态 —— 但这个节点**仍然算跑过了**。

**Why this priority**: L1 契约层已把「显式给了但内容为空」（`update={}` / `goto=()`）冻结为
「**该位不产生动作**」⇒ 运行期 MUST 照此执行；否则会出现「契约层说合法、运行期却抛错」的**分层分叉**。

**Independent Test**: 让一个节点返回「`goto` 与 `update` 均为空」的 `Command` ⇒ 断言
「零写入 + 零跳转 + 节点计入执行记录」三条同时成立。

**Acceptance Scenarios**:

1. **Given** 一个节点返回 `Command(update={})`，**When** 执行该图，**Then** 状态**无任何新增写入**，
   且该节点**计入执行记录**。
2. **Given** 一个节点返回 `Command(goto=(), update={})`，**When** 执行该图，**Then** 状态**无任何新增写入**
   且**无任何跳转**（流程按其余触发源继续）。

---

### Edge Cases

- **节点返回 `None`**（而非 `dict` / `Command`）⇒ MUST 视为**无写入**（零写入 + 零跳转）
  ⇒ **上游同款**（**2026-11-12 上游对齐 P3** · 上游 `langgraph/graph/state.py:1459-1460`
  的 `if input is None: return None`）⇒ 原「MUST 显式失败」的条款**已回溯修订**。
- **节点返回 `list` / `str` / 其它类型** ⇒ MUST **显式失败**（类型错误）。
- **节点返回 `Command()`**（三槽位全未提供）⇒ L1 构造期即抛 `FreegraphError` ⇒ **运行期不可达**
  （MUST NOT 由运行期另造一条失败路径）。
- **`Command(update={})`** ⇒ **无写入**（该位不产生动作），节点仍计入执行记录。
- **`Command(goto=())`** ⇒ **无跳转**（该位不产生动作）。
- **`Command(goto=(), update={})`** ⇒ **无操作**（零写入 + 零跳转）。
- **`goto` 的目标订阅的通道都没值**（入参为空）⇒ MUST **照跑**（与静态边同款）⇒ 其入参为空 `dict`、但**不**因此被跳过（上游实测同款）。
- **`Command(goto="", ...)`**（空串）⇒ MUST **显式失败**（空串不是合法节点名，也不是终止标记）。
- **`Command(goto=Command.PARENT)`** ⇒ MUST **显式失败**（`NotImplementedError` · 子图属 v2 能力）。
  （⚠️ 与「目标名不存在」的 `ValueError` **可区分** · 澄清轮 Q2。）
- **`Command(goto="__start__")`** ⇒ MUST **显式失败**（`START` 不是合法跳转目标）。
- **`Command(goto="不存在的节点")`** ⇒ MUST **显式失败**（点名该目标）。
- **`Command(goto=123)` / `Command(goto=(x, 1))`**（非 `str` / 序列含非 `str`）⇒ MUST **显式失败**（类型错误）。
- **`Command(goto="a", goto="b")` 的多目标形态 `goto=("a", "b")`** ⇒ 两个目标**各自**成为下一轮的边触发源。
- **节点返回 `list[Command | dict]`**（命令列表）⇒ MUST **被接受**（上游同款）；各条命令按**列表顺序**依次生效（写入按序合并 · `goto` 各自成边）。
- **命令列表里混入 `dict` 元素** ⇒ MUST **被接受**（上游同款 · `_get_updates` 的 `else` 分支）⇒ 其写入按**所在位置**生效。
- **命令列表的元素类型非法**（如 `[1, 2]`）⇒ MUST **显式失败**（内置 `TypeError`）。
- **空命令列表**（`[]`）⇒ **明确无操作**（零写入 + 零跳转 · 节点仍计入执行记录）。
- **命令列表里含 `Command.PARENT`** ⇒ 与单条命令**同款**（`NotImplementedError` · 子图属 v2 能力）。
  ⚠️ **2026-12-15 增量替代**：子图语境下命令列表含 PARENT 命令 ⇒ **PARENT 兑现投递 + 兄弟命令
  各自生效**（FR-028 · 裁定 32 · 上游 = 兄弟丢弃 · DIFF X-7 登记）；根语境 ⇒ `ParentCommand`
  冒泡（FR-030 · 裁定 29）。原句保留为历史记录。
- **`Command(graph=<非 PARENT 的任意字符串>)`**（2026-12-15 · **实现轮探针订正** · F1 裁定更新）：
  L1 `graph: str | None` 无构造期校验 ⇒ 任意字符串可构造。上游实测（2026-12-15 实现轮 ·
  `graph/state.py:1761` 只检查 `== Command.PARENT` 哨兵）= **忽略槽位 · `goto`/`update`
  照常图内生效 · 不抛错**（根图与子图语境同形 · 两组探针实证）⇒ freegraph **跟随上游**
  （现行代码已同形 · **零代码改动**）；上游的「`cmd.graph` 匹配 ns / 任务名 ⇒ 本地认领」
  路径（`pregel/_retry.py:622` · 平台向 / 远程图用）MUST NOT 复制（freegraph 无对位物）。
  ⚠️ **订正记录（拆分而不删）**：clarify 轮初版派生「一律抬 `ParentCommand` 冒泡至调用方」
  系**误派生**（当时未探此 case · 「上游同形」声称不成立）⇒ 2026-12-15 实现轮探针发现后
  经发起者复拍板（选项 A · 跟随上游）订正；**F1 认领判据冲突由此自动消解**（只有 PARENT
  哨兵会产生 `ParentCommand` 异常 · 认领判据 = 哨兵 + wrapper 任务 · 见契约 I-16）。
- **命令列表「兄弟 + PARENT」的生效判据**（2026-12-15 · Q6 = A）：兄弟写入本轮合并进**子图
  状态**（子层 checkpoint 可观察）· 子图按 bubble-up **中断**（不回传父图终态 · 上游 P6 同形）·
  PARENT 照常投递；`ParentCommand` 抬升 = 控制流信号 ≠ 错误轮（FR-012 限定注记）。
- **`Command(update=["a"])`**（`update` 非 `dict`）⇒ MUST **显式失败**（类型错误）。
- **`Command(update={"未知 key": 1})`** ⇒ MUST 抛 `InvalidUpdateError`，`invalid_keys` 列出**全部**未知 key。
- **`Command.update` 与同轮**其它**节点写同一个覆盖型通道** ⇒ MUST 抛 `InvalidChannelUpdateError`
  （与普通返回值**同款**）。
- **`Command.update` 的归约器抛错** ⇒ 异常 MUST **向上传播**，且**整轮**写入不合并（原子性）。
- **同一轮内两个节点都 `goto` 同一个目标** ⇒ 该目标在下一轮**只执行一次**（一个节点一轮内至多一次）。
- **`goto` 目标在下一轮已被别的触发源触发** ⇒ 仍**只执行一次**（两个触发源合流）。
- **`goto` 指向节点自身**（自跳）⇒ 下一轮再次被触发 ⇒ 由步数上限兜底。
- **`goto` 的目标名与某个通道 key 同名** ⇒ MUST NOT 混淆（触发源的**两个标识空间**分离 · 裁定 1）。
- **图规格里出现名为 `__parent__` 的节点** ⇒ **构造期**即 MUST 显式失败（保留名）。
- **`Command(resume="x")`** ⇒ MUST 被**接受**，且本 feature **不产生**任何恢复效果（写入 0 次、跳转 0 次）。
- **节点返回 `Command` 但同轮合并出错** ⇒ `goto` **不生效**（整轮失败 ⇒ 流程终止）。
- **`Command` 的 `update` 与节点的普通返回值在**同一轮**混用** ⇒ MUST 走同一条合并路径（顺序按节点表顺序）。
- **门面 `END` 的值与 L2 的终止标记字面量不一致** ⇒ MUST 被判据**自动核对**（SC-008）⇒ 不一致即判失败。
- **上游版本漂移** ⇒ 已核实的行号 MUST 在换版本后重新核实（宪法原则 VIII）。

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001（节点返回值：`dict` / `Command` / 命令列表，并列）**：系统 MUST 支持节点函数返回 `Command`
  （与返回 `dict` **并列**）；返回值 MUST 是 `dict`、`Command` 或 `list[Command | dict]` 之一；
  其它类型⇒ MUST **显式失败**（内置 `TypeError` · 与 B7F1 的校验规则 **V-4** **同族**
  ⇒ 既有失败信号口径**不变**）。
  ⚠️ **2026-11-12 上游对齐 P3**：**`None` 也是合法返回值** ⇒ **无写入**（**上游同款** ·
  上游 `graph/state.py:1459-1460`）⇒ 原「其它类型（含 `None`）⇒ 显式失败」**已回溯修订**。
  ⚠️ **`NodeSpec.run` 的返回类型注解 MUST 由 `Callable[[dict[str, Any]], dict[str, Any]]`
  放宽为「`dict[str, Any]` 或 `Command` 或 `list[Command | dict]`」** —— **只放宽「接受面」**
  ⇒ B7F1 契约 **§1** 的**构造签名与名字逐字不变** ⇒ B7F2 / B7F3 / B8F1 / B12F1 **零改动**。
  ⚠️ **命令列表**（澄清轮第 2 次 Q1 · 发起者拍板 · **上游同款**）：`list` 的元素 MUST 是
  `Command` 或 `dict`；元素为其它类型 ⇒ MUST **显式失败**（内置 `TypeError`）；
  **空列表** ⇒ **显式失败**（内置 `TypeError`）—— **上游同款**（**2026-11-12 上游对齐 P3** ·
  上游的判据 `isinstance(input,(list,tuple)) and input and any(...)` ⇒ **空列表落 `else`**
  ⇒ 抛 `InvalidUpdateError("Expected dict, got []")` · 上游 `graph/state.py:1488-1492`
  ⇒ **类型不同 · 语义等价（都失败）**）⇒ 原「空列表 ⇒ 明确无操作」**已回溯修订**。
  ⚠️ **V-4 的返回值口径随本条放宽**（`dict` / `Command` / `list`）—— 属**协变放宽**
  （**接受面**变大 ⇒ 对既有调用方**零破坏** · 与**裁定 11** 同款）。
  ⚠️ **L1 协议 MUST 与运行时一致**（**裁定 21** · 2026-11-11 分析轮 · **发起者特批**）：
  `freegraph.contracts.protocols.NodeFunc.__call__` 的返回联合 MUST **同步**放宽为
  `StateDict | Command | list[Command | StateDict] | None`（`StateDict` 即 `dict[str, Any]`
  ⇒ 与本条的 `list[Command | dict]` **逐字等价**）⇒ 否则「用 `NodeFunc` 标注的节点」在**类型层**
  无法表达列表返回 ⇒ **协议与运行时**出现分歧。
  ⇒ **L1 的符号集合与数量不变**（**18** 个 ⇒ **G7 恒绿**）· **MUST NOT** 改动其余任何 L1 符号的签名。

- **FR-002（`goto` 的落点 = B7F1 的「边触发源」空间 · 承接 H-1）**：`Command.goto` 表达的是
  「**下一个要执行的节点**」⇒ MUST 落在 B7F1 已冻结的**边触发源**空间（标识 `("e", 源节点名)`）
  ⇒ MUST **NOT** 另造第三种跳转语义、**MUST NOT** 引入第三类触发源标识。
  ⚠️ **落地口径**：执行 `goto` 的节点 X ⇒ 其**执行版本** +1（与普通执行同款）⇒ `goto` 的目标节点
  在**下一轮**以 `("e", X)` 这一**边触发源**被触发 ⇒ 与静态边 X→Y **同构**
  ⇒ 同一对 (X, Y) 在一轮内**至多触发一次**。
  ⚠️ **2026-11-14 · B11F1 回溯修订 F-14（拆分而不删）**：`goto` 槽位里的 **`Send` 元素**是
  **例外** —— 它产生 **fan-out 任务**（B11F1 · **不是**边触发源 · 不消费触发源版本）；
  `str` 元素与纯 `goto` 的上述语义**逐字不变**。
  ⚠️ **`goto` 目标的存储落点**（澄清轮 Q5 · 发起者拍板）：**调度状态对象**内的一个**带缺省值**的字段
  （B7F1 的 `SchedulerState`）⇒ `SchedulerState()` 的**构造签名与名字逐字不变**
  ⇒ **B7F2 / B7F3 / B8F1 / B12F1 零改动**（详见裁定 12）。
  ⚠️ **目标的触发与入参口径**（澄清轮第 2 次 Q3 · 发起者拍板 · 上游实测同款）：`goto` 的目标 MUST 在**下一轮**被触发（**无「有值」门槛** —— 与静态边**同款**：边触发源只比「源节点跑过没有」的版本号）⇒ 即使它订阅的通道**都没值**、入参为空，它**照跑**；其入参 MUST 是**正常稀疏读**的结果，读的是**上一轮合并后**的状态 ⇒ **读得到源节点本次 `update` 的内容**（详见裁定 17）。
  ⚠️ **与上游的一处差异（如实登记 · 非触发语义）**：上游节点默认读**整个 input schema**（稀疏），而 freegraph 的入参是「**订阅集 ∩ 有值集**」（B7F1 裁定 2 已冻结的**更窄**口径）⇒ **入参的「范围」两者不同**，但**「跳过去就跑」这个触发语义完全一致**。
  ⚠️ **跳转的「可观察出口」**（澄清轮第 2 次 Q4 · 发起者拍板 · 上游同款）：「跳到哪里去了」MUST **可观察**，但**MUST NOT** 为此给 `SuperStepResult` **增字段**（B7F1 的**四字段冻结面**）⇒ 证据 = ① **下一轮 `executed`** 里出现该目标节点 · ② **L1 的 `StateSnapshot.next`**（「下一轮要执行的节点名」· **逐字对应**上游 `types.py:688-689`）⇒ **两处已足**（详见裁定 18）。
  ⚠️ **`goto` 目标 MUST NOT 在同一轮内执行**（与静态边同款：下一轮才跑）。

- **FR-003（`goto` 与 `update` MUST 同时生效）**：`Command.goto` 与 `Command.update` MUST
  **同时生效**（跳转不吞掉更新、更新不吞掉跳转）；二者**互不排斥**、**无先后依赖**
  ⇒ 判定口径 = 一轮结束时「**跳转已登记为下一轮的边触发源**」与「**更新已按通道语义合并进状态**」
  两条断言**同时成立**（缺任何一条即判失败）。

- **FR-004（`Command.update` MUST 与普通返回值共用同一条合并路径 · 承接 H-2）**：`Command.update`
  的内容 MUST 与节点的普通 `dict` 返回值走**同一条写入路径**：逐 key 应用该通道的归约器；
  无归约器则**覆盖**；**未知 key ⇒ `InvalidUpdateError`**（**C6** · L1 已冻结 ·
  `invalid_keys` MUST 列出**全部**未知 key）。
  ⚠️ **「一条路径」是结构性的**：两种返回值 MUST 先被**归一**为同一份「待写入」，再交给**同一个**合并实现
  ⇒ MUST NOT 为 `Command.update` 另写一条合并实现 ⇒ MUST NOT 出现「未知 key 只对 `dict` 报错」
  「归约器只对 `dict` 生效」这类**分叉**。
  ⚠️ B7F1 的**批量**合并口径（每通道**一次** `Channel.update(values)`）与**原子性**口径
  （一轮要么全成、要么全不成）MUST **一并适用**于 `Command.update`。
  ⚠️ **多条命令的生效顺序 = 列表顺序**（澄清轮第 2 次 Q1 · 上游同款）：节点返回
  `list[Command | dict]` 时，MUST 按**列表顺序**把各条命令的 `update` 归入**同一份**待写入
  （⇒ 归约型通道按**列表顺序**归约 ⇒ 与上游 `_get_updates` 的 `updates.extend(...)` 顺序**逐字一致**）
  ⇒ **MUST NOT** 按 key 聚合后打乱顺序、**MUST NOT** 让「后一条命令覆盖前一条」。
  ⚠️ **多条命令的 `goto` 各自成边**：列表里**每条**命令的 `goto` MUST 各自成为下一轮的一条边
  ⇒ 目标**全部**在下一轮被触发（与「单条命令 + 多目标 `goto`」**同款**）。
  ⚠️ **写入的归属口径 = 源节点**（澄清轮第 2 次 Q2 · 发起者拍板 · 上游同款）：`Command.update`（及命令列表里的每条命令）的写入 MUST 归到**返回该命令的那个节点**名下（`node_writes` 的**按节点分组**）⇒ **B8F1** 的「本节点**本次**写入」fresh 读**读得到** ⇒ MUST NOT 归到合成节点、MUST NOT 只进最终状态（详见裁定 16）。

- **FR-005（`Command.PARENT` MUST 存在且被识别 · v1 行为可判定）**：系统 MUST 提供 `Command.PARENT`
  常量（L1 已冻结 · 值 = `"__parent__"`）；在 v1（**无子图**）其行为 MUST **可判定**：
  `goto=Command.PARENT` ⇒ MUST **显式失败**（**`NotImplementedError`** · 消息 MUST 点名
  `__parent__` 与「子图属 v2 能力」）⇒ MUST **NOT** 静默失效。
  ⚠️ **失败信号按「语义分类」分开**（澄清轮 Q2 · 发起者拍板）：**目标名不存在** ⇒
  **`ValueError`**（写错了 · FR-007）· **`Command.PARENT`** ⇒ **`NotImplementedError`**
  （**合法常量**、本版本**未实现子图**）⇒ 二者**语义不同** ⇒ 用户与下游 freechain 可分别捕获。
  ⚠️ **仓库同款用法**：`interrupt()`（`src/freegraph/_primitives.py`）与 `StateGraph` 的方法在
  **未接线**时都抛 `NotImplementedError` 并**点名归属的 feature** ⇒ 本条与之一致。
  ⚠️ **对 B7F1「一个 feature 只用两种内置异常（`ValueError` / `TypeError`）」不变量的刻意偏离**
  （第三种 = `NotImplementedError`）⇒ **已登记**（澄清轮 Q2 · 裁定 7）⇒ MUST NOT 被当成实现漂移。
  ⚠️ **`__parent__` 是「保留节点名」**：图规格里出现名为 `__parent__` 的节点 MUST **构造期显式失败**
  （内置 **`ValueError`** —— 属「规格写错了」· 与 B7F1 的 V-1 / V-2 / V-3 同族）
  ⇒ 杜绝「用户自建一个叫 `__parent__` 的节点 ⇒ `Command.PARENT` 跳到它」的歧义。
  ⚠️ **跨层传播（子图 → 父图）属 v2**（C26）⇒ 本 feature **MUST NOT** 实现它。
  ⚠️ **2026-12-15 增量注记（拆分而不删）**：「跨层传播属 v2」已作废（v2 取消 · 子图 = B27F1
  已交付 · 本增量兑现 claim/delivery）；本条的 **`goto` 路径**显式失败判词由**裁定 30 保持**；
  **`graph=` 槽位**语义由增量节 FR-024（子图投递）/ FR-030（根语境冒泡 · 裁定 29）接管。

- **FR-006（「`Command` 但 `goto` 与 `update` 均为空」⇒ 明确无操作）**：节点返回 `Command` 而
  `goto` 与 `update` **均为空**（`goto` 为 `None` / 空序列 · `update` 为 `None` / 空映射）⇒
  MUST 是**明确无操作**：**零写入**、**零跳转**；该节点**仍计入执行记录**、其**执行版本**照常 +1；
  流程按其余触发源继续。
  ⚠️ 「未提供」（`None`）与「显式给了但内容为空」（`update={}` / `goto=()`）**严格区分**
  （L1 `Command` docstring 逐字）—— 两者在本条下**同归「无操作」**。
  ⚠️ 三个槽位**全**未提供（`Command()`）⇒ L1 构造期即抛 `FreegraphError`（**已冻结**）
  ⇒ 运行期**不可达**（MUST NOT 由运行期另造失败路径）。

- **FR-007（`goto` 的目标 MUST 可判定）**：`goto` 的目标 MUST 是「**节点表中存在的节点名**」
  或「**终止标记**」。
  ⚠️ **`str` MUST 先判 `isinstance(x, str)`**（`str` 本身也是 `Sequence[str]`
  ⇒ 顺序判断会把它拆成字符序列 —— L1 docstring 逐字点名）。
  ⚠️ **`Sequence[str]`** ⇒ **多个目标**（各自成为下一轮的边触发源 —— 澄清轮 Q4 · 发起者拍板；
  上游同款 · 已实测）；**空序列** ⇒ **无跳转**；
  非 `str` 元素 ⇒ MUST **显式失败**（内置 `TypeError`）。
  ⚠️ **目标不在节点表** ⇒ MUST **显式失败**（内置 **`ValueError`** · 消息 MUST 点名该目标
  —— 属「名字写错了」）⇒ MUST **NOT** 静默忽略。
  ⚠️ **与 `Command.PARENT` 的失败信号分开**（澄清轮 Q2）：本条是 `ValueError`（写错了）·
  `Command.PARENT` 是 `NotImplementedError`（合法常量 · 能力未实现）⇒ 见 FR-005。

  > ⚠️ **2026-11-26 · 上游对齐批次 P4（三段语义 · 实测 `langgraph 1.2.11`）**：
  > ① **根图**：`graph=Command.PARENT` ⇒ 本版 `NotImplementedError`（V-14），而**上游也失败**
  >    （抛 `ParentCommand`）⇒ **异常类型不同 · 语义等价（都失败）**；
  > ② **子图**：`graph=Command.PARENT` 是**上游的真能力**（实测：子图内节点可跳回父图指定节点），
  >    本版**无子图**（**C26 · v2** · `harness/proposals/立项书.md` **§4.6**）⇒ **能力缺口**；
  > ③ `goto="__parent__"`：上游 **warning + 静默忽略**（图正常返回），本版**显式失败** ⇒ **STRICTER**。
  > ⇒ 可判定落点：`tests/differential/test_b24f1_matrix_parity.py::test_b24f1_d04_command_parent_semantics_are_three_way`；
  > ⇒ **实现 C26（子图）即同时兑现 `Command.PARENT`**。
  > **2026-12-15 增量注记**：① 已被**裁定 29 替换**（根语境改抬 `ParentCommand` 冒泡 ·
  > X-5 破冻结面 · 发起者拍板）；② 能力缺口已由**本增量兑现**（FR-024 投递 · B27F1 载体 +
  > 步 23 语义 · COMPAT :42 销账）。
  ⚠️ **终止标记** = 字符串 `"__end__"`（与门面 `END` **逐字相等**）⇒ `goto=END` ⇒ **不产生跳转**
  （该位不产生动作 = 「**这一位没有下一站**」）；**更新照常生效**。
  ⚠️ **`END` 不终止整张图**（澄清轮 Q3 · 发起者拍板）：其它触发源（静态边 / 条件边）照常推进
  ⇒ **图是否结束由「收敛」决定**（没有任何触发源了就停）⇒ 与上游同款（`graph/state.py:1771-1774`）。
  ⚠️ L2 **MUST NOT** import 门面（L3 · ARCH-1）⇒ 终止标记 MUST 以**字面量**判定
  ⇒ MUST **NOT** 自造新的终止标记值；门面 `END` 的值 MUST 与该字面量**逐字相等**（可自动核对）。

- **FR-008（`goto` 与静态边并存 ⇒ 叠加，不覆盖）**：节点 X 同时存在静态边 X→Y 且返回
  `Command(goto="Z")` ⇒ **Y 与 Z** MUST 都在**下一轮**被触发（**叠加**）；MUST **NOT** 让 `goto`
  取消静态边，亦 MUST **NOT** 让静态边取消 `goto`。
  ⚠️ **上游同款**（实测：`langgraph 1.2.11` 下静态边目标与 `goto` 目标**都**被执行）。
  ⚠️ **概念锚点（澄清轮 Q1 · 发起者拍板）**：「**Edge 是给框架和人看的，节点本身不知道 Edge 的存在**；
  而 `goto` 相当于 **Edge 在节点中的一个标签**」⇒ 静态边 = **框架层写死**的边 ·
  `goto` = **节点层自己声明**的边 ⇒ **两者同类** ⇒ 节点**没有**「取消框架那条边」的语义
  ⇒ **叠加**是自洽的（"顶掉"属特批语义 · freegraph 不自造）。

- **FR-009（`goto` 目标的生命周期 = 最近一次执行）**：节点 X 的 `goto` 目标 MUST 由 X 的
  **最近一次执行**决定；X 再次执行且**不**返回 `goto` ⇒ X 的 `goto` 目标 MUST 被**清空**
  ⇒ MUST **NOT** 留下上一次的残影；`goto` 只影响**下一轮**（MUST NOT 跨轮持续触发）。

- **FR-010（`Command.update` 的形态 MUST 合法）**：`Command.update` MUST 是 `dict`
  （L1 冻结的 `StateDict`）**或** **list/tuple of 2-tuples**（**上游同款** ·
  **2026-11-12 上游对齐 P3** · 上游 `langgraph/types.py:836-840` —— 元素**必须是 tuple** ·
  键**必须是 str**）；既非 `dict` 又非 2-tuples ⇒ MUST **显式失败**（内置 `TypeError`）。
  ⚠️ `update=None` ⇒ 该位**未提供** ⇒ **无写入**（合法）。
  ⚠️ **上游的「其它形态 ⇒ 塞进 `__root__` 通道 ⇒ 静默丢弃」freegraph 不采纳**
  ⇒ **比上游更严**（**已登记** · parity **P-14** / **X-4**）。

- **FR-011（`resume` 本轮只被接受）**：`Command(resume=...)` MUST 被**接受**（不抛错）；
  本 feature MUST **NOT** 产生任何恢复效果（**不**写入任何通道、**不**产生跳转、**不**改变流程）
  ⇒ 恢复语义归 **B10F1**（下游承接 **D-2**）。
  ⚠️ **本条只管「节点返回值」这条路径**：把 `Command` 当作**图的输入**
  （`invoke(Command(resume=...))`）属 **B7F3 / B10F1**（上游的 `map_command` 是**输入**路径）
  ⇒ 本 feature **MUST NOT** 顺手实现输入路径。

- **FR-012（一轮 super-step 的原子性 MUST 覆盖 `Command` 路径）**：`Command.update` 引发的错误
  （未知 key · 覆盖型多写 · 归约器抛错）⇒ 与普通返回值**同款**处置：一轮 super-step MUST **原子**
  （本轮产生的**全部**待写入不合并 · 通道的正式值 MUST 保持**本轮开始前**的样子 ·
  通道的**写入版本 MUST NOT** 推进）⇒ MUST NOT 出现「一半更新、一半没更新」的中间态。
  ⚠️ **2026-12-15 限定注记（Q6 = A · 只限定不放宽）**：`ParentCommand` 的抬升是**控制流信号、
  不是错误** ⇒ 命令列表「兄弟写入 + PARENT 命令」并存时，兄弟写入 MUST 照常合并（FR-028）；
  本条「出错轮不合并」判据仅适用于**真错误**（未知 key / 覆盖型多写 / 归约器抛错）。

- **FR-013（节点入参与调度状态口径 MUST 照写 · 承接 H-3）**：本 feature MUST **NOT** 改写节点入参的
  构造口径（入参 MUST 等于 `read_channels(子映射)` 的结果；子映射 MUST 按「**通道映射的顺序**」构造
  —— B7F1 裁定 26）；MUST **NOT** 依赖「调用方复用同一个调度状态」（多轮入口的 `state` **MAY** 省略
  ⇒ 缺省新建 —— B7F1 裁定 27）⇒ 本 feature 的用例 MUST 在**各自独立**的调度状态下可独立通过。

- **FR-014（依赖隔离 · 零出站 · 零环境变量）**：内核路径 `src/freegraph/**` MUST **NOT** import
  `langchain` / `langchain-core` / `langchain-*` / `langgraph*` / `langsmith`；MUST **NOT** 读取
  环境变量；MUST **零出站**、零文件 I/O。

- **FR-015（层纪律 · ARCH-1）**：本 feature 的代码 MUST 落在 **L2**（`src/freegraph/runtime/`
  —— 既有**目录条目** ⇒ **层注册表零改动**）；MUST 只向下依赖 **L1**（`freegraph.contracts`）；
  MUST **NOT** import 门面（L3）/ L4 / L5。
  ⚠️ `Command` MUST 取自 **L1**（`freegraph.contracts.types.Command`）⇒ 合法；
  MUST **NOT** 从门面取（门面是跨层单元 · 只能 import L1–L3）。
  ⚠️ 终止标记因此 MUST 以**字面量**判定（FR-007）。

- **FR-016（导出面零改动）**：本 feature MUST **NOT** 新增 `freegraph.runtime.__all__` 的符号
  （**仍为 20**）⇒ MUST **NOT** 触碰 L1 的 **18** 符号面、门面的 **7** 符号面、
  `THIRD_PARTY_NOTICES`。
  ⚠️ **经特批的**唯一例外**（**裁定 21** · 2026-11-11 分析轮 · **发起者本人拍板**）：
  本 feature MUST 放宽 **L1 的 `NodeFunc.__call__` 返回联合**（增 `list[Command | StateDict]`）
  ⇒ **L1 的符号集合与数量不变**（**仍 18** 个 ⇒ **G7 恒绿**）· **MUST NOT** 改动其余任何
  L1 符号的签名 · **MUST NOT** 新增 / 删除 L1 符号（**零新增符号**）。
  ⇒ **理由**：上游 LangGraph 的 `ToolNode` **自身即返回命令列表**
  （`prebuilt/tool_node.py:890-920` 实测）⇒ **协议与运行时 MUST 一致** ⇒ 详见**裁定 21**。
  ⚠️ **API 兼容矩阵的口径（2026-11-11 分析轮 · 发起者拍板 · Q2）**：MUST **NOT 新增行**；
  既有 **`Command`** 与 **`NodeFunc`** 两行的**措辞更新 MAY**（仅限「运行期语义由 B9F1 交付」与
  「挂起项已落地」两类**事实**更新）⇒ **其余行 MUST 一字不动**。
  ⇒ **理由**：宪法原则 X 的「MUST 在**扩展 API 兼容面**的特性中**更新**清单」与原措辞
  「MUST NOT **触碰** API 兼容矩阵」**字面互斥** ⇒ 本条收敛为「**零新增行 + 既有两行措辞更新 MAY**」
  ⇒ **只消除字面冲突 · 不放宽判据**（与 B5F1 / B5F2 / B7F1 的「零新增行 + 人工记录显式记无新增」实践一致）。
  ⚠️ 若实现需要**内部**辅助模块 ⇒ MUST 落在 `src/freegraph/runtime/` 目录条目**之内**
  （**同一注册表条目** ⇒ 单元内部引用 ⇒ 不产生层边 ⇒ 门禁实现零改动）。
  ⚠️ `Command` 的对外导出沿用 **L1（18 符号面）** 与 **门面（7 符号面）** 的既有位置
  ⇒ 本 feature **MUST NOT** 新增导出名。

- **FR-017（上游取证的行号纪律）**：与 LangGraph `Command` 语义的对应 MUST 标注**版本 + `路径:行号`**
  （核实版本 `langgraph 1.2.11`：`types.py:798-848`（`Command` 定义 · `PARENT` 在 `:848`）·
  `graph/state.py:1498-1504`（`mapper=_control_branch` + `static=_control_static`）·
  `graph/state.py:1749-1775`（`_control_branch` · `goto` → 分支写 · **`END` 特判** 在 `:1771-1774`）·
  `graph/state.py:1778-1789`（`_control_static`）· `graph/state.py:1525-1530`（分支通道是
  `EphemeralValue`）· `pregel/_io.py:56-78`（`map_command` · **父图缺失** 在 `:58-59`）·
  `pregel/_write.py:172-192`（`_assemble_writes`））；换版本 MUST **重新核实**全部行号
  （宪法原则 VIII）。

- **FR-018（人工验证记录）**：人工验证记录 MUST 落在 `harness/verification/B9F1/manual-verification.md`
  （**五段式**：环境 / 步骤 / 实际输出 / 结论 / 遗留问题）+ **来源覆盖表**
  （判据 / SC / FR 各一张 · 覆盖率 == **100%**）；未实跑的项 MUST 显式记入「遗留问题」
  （MUST NOT 伪造输出）。

- **FR-019（偏离登记 + 发起者追认 · 宪法 v1.6.0）**：本 feature **不交付** `compile()` / `invoke()`
  ⇒ 宪法质量门禁第 **3 / 4 / 5** 项中「固定脚本原样可跑」「fake 模型跑通验收基线」「真实模型一轮」
  在本 feature **物理不可达成**（根因 = 按里程碑不交付其前置能力）⇒ MUST 走宪法 v1.6.0 的通则：
  ① 在 `plan.md` 落**偏离登记项**（被偏离的门禁项 + 不可达成的根因 + 判据未被放宽的论证 +
  承接方与里程碑 + 落点）；② 在 `tasks.md` 落一条**阻断合入**的**发起者追认**任务；
  ③ 追认文字 MUST 落在 `harness/verification/B9F1/manual-verification.md`。
  ⚠️ MUST **NOT** 以此放宽或稀释任何门禁判据；依赖 / 许可证 / 商标 / 零出站四条红线在本 feature
  **照常执行**。

- **FR-020（纯单元可测 · 覆盖率）**：本 feature 的用例 MUST 可**不经由** `StateGraph` /
  `compile()` / `invoke()` 直接测试（手写图规格 + 手写通道状态即可）；新增代码的
  **行 / 分支覆盖率 == 100%**。
  ⚠️ 「新增代码」的范围 = 本 feature 在 `src/freegraph/runtime/` 下**新增 / 修改**的代码
  （**测试代码本身不计入**该判据）。

- **FR-021（署名头与文档纪律）**：本 feature 的**每个**新源文件 MUST 带**署名头**
  （`# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph`，
  逐字）且模块 docstring 是**首个语句**（宪法原则 X）。

- **FR-022（不越界）**：本 feature MUST **NOT** 实现：**可观测层（trace / span）的任何观测面**（含「把跳转信息暴露给 span」）—— 触发源的暴露口径归 **B19F1**（裁定 19 · 下游承接 **D-3**）⇒ 本 feature **MUST NOT** 新增任何跳转观测字段；以及：子图与 `Command.PARENT` 的**跨层传播**
  （**C26** · v2）· `Command(resume=)` 的**恢复效果**（**B10F1**）· `Send`（**B11F1**）·
  `invoke()` / `stream()` 的对外 API（**B7F3 / B8F2**）· `compile()`（**B7F2**）·
  `StateGraph` 构建器（**B6F1**）· **并发**节点执行（**B12F1**）· checkpoint 中 pending writes 的
  持久化（**B14F1**）· `interrupt`（**B10F1**）· 条件边路由（**B8F1**）· async。
  ⚠️ **2026-12-15 增量注记**：「子图与 `Command.PARENT` 的跨层传播（C26 · v2）」一项**已被本
  增量承接**（见增量节）· 其余不越界项**不变**（async 镜像仍归 B30F1 · resume 语义仍归 B10F1）。

- **FR-023（零新增门禁编号）**：本 feature MUST **NOT** 新增门禁编号（**G1–G30** 恒成立 ·
  编号连续是不变量）；新增代码 MUST 被既有门禁**自动覆盖**。

---

### 澄清与裁定（21 条）

> **记注**：本节是 `/speckit.specify` 阶段就**引文与上位文档之间的冲突**、**多解择一**、
> **未指明处的合理默认**所做出的**裁定**。每条含「背景与候选 / 选定 / 理由 / 落点」。
> **全部裁定均已闭合，正文无未闭合的澄清标记残留。**
> ⚠️ **本表的裁定内容是唯一权威落点**；修改任一条裁定时 MUST 回写对应条目。
> ⚠️ **2026-12-15 增量注记**：本表（裁定 1–27）之后的**裁定 28–33** 落在文末增量节
> §2（`Command.PARENT` claim/delivery 兑现）；其中**裁定 7** 的「`graph=` 槽位」部分被
> 裁定 29/31 接管（`goto` 路径部分由裁定 30 保持）——拆分而不删。

| # | 主题 | 背景与候选 | 选定 | 理由 | 落点 |
|---|---|---|---|---|---|
| **裁定 1** | **`goto` 的落点（承接 H-1）** | 提示词 §2 要求 `goto` MUST 落在 B7F1 的触发源体系内、**MUST NOT** 另造第三种跳转语义；B7F1 冻结了**通道触发源** `("c", key)` 与**边触发源** `("e", 源节点名)` 两个空间。候选：A 落在**边触发源**空间（`goto` = 一条**动态边**）；B 落在**通道触发源**空间（新增一个内部控制通道）；C 另立第三类触发源 | **A** | ① 「下一个要执行的节点」在语义上就是**一条边** ⇒ 与静态边**同构** ⇒ 触发判定、版本消费、`seen` 记录**全部复用**B7F1 的既有机制 ⇒ 零新概念；② B 需要为目标节点**动态订阅**一个通道，而节点的订阅集在规格构造时即固定 ⇒ **不可实现**；C 直接违反 H-1 ⇒ 不可选；③ 与上游同构：上游把 `goto` 写成 `branch:to:<目标>` 通道（`graph/state.py:1768-1774`）⇒ 语义上就是「边」 | FR-002 · 裁定 1 · SC-001 / SC-007 · Key Entities「边触发源」 |
| **裁定 2** | **`goto` 目标的生命周期** | 节点 X 可以多次执行；X 某次返回 `goto="Z"`、下次返回普通 `dict` ⇒ 「Z 还要不要被触发」？候选：A **只对最近一次执行有效**（X 再次执行且不给 `goto` ⇒ 清空）；B **永久登记**（X 一旦 `goto` 过就一直有效）；C 每轮**累加** | **A** | ① 上游同款：分支通道是 `EphemeralValue`（`graph/state.py:1525-1530`）⇒ **步末即清** ⇒ `goto` 只对**下一步**有效；② B 会让「X 后来不再 `goto` 了，Z 却一直被触发」成为**幽灵触发**；③ C 会让重复 `goto` 的目标越积越多；④ A 的判定口径**可观察**：X 的最近一次执行返回了什么，就决定了下一轮谁能被 X 触发 | FR-009 · SC-010 |
| **裁定 3** | **`goto` 与静态边并存** | 节点 X 既有静态边 X→Y 又返回 `Command(goto="Z")` ⇒ Y 与 Z 谁跑？候选：A **叠加**（都跑）；B **`goto` 覆盖**静态边；C 静态边覆盖 `goto` | **A**（**澄清轮 Q1 · 发起者拍板**） | ① **上游实测**（`langgraph 1.2.11`）：静态边目标与 `goto` 目标**都**被执行 ⇒ 与上游**同款**；② 上游的静态边写（`graph/state.py:1551-1558`）与 `goto` 写（`:1768-1774`）落在**不同的分支通道**上 ⇒ 互不覆盖；③ **发起者的概念锚点**（澄清轮 Q1 逐字）：「**Edge 是给框架和人看的，节点本身不知道 Edge 的存在**；而 `goto` 相当于 **Edge 在节点中的一个标签**，让节点能获取下一站 Edge 信息」⇒ 静态边 = **框架层写死**的边 · `goto` = **节点层自己声明**的边 ⇒ **两者同类** ⇒ 节点**没有**「取消框架那条边」的语义 ⇒ **叠加**自洽（"顶掉"是特批语义，freegraph 不自造）；④ B 会让「我的节点想临时改道，结果原定的下一站也丢了」；C 会让 `goto` 形同虚设 | FR-008 · SC-007 · 澄清轮 Q1 · 下游承接 D-1 |
| **裁定 4** | **`update` 与 `dict` 返回的合并路径** | 提示词 §10 点名风险：「两条合并路径迟早分叉」。候选：A 两条返回值**先归一为同一份待写入**、再走**同一个**合并实现；B 为 `Command.update` 另写一条合并实现 | **A** | ① 「共用同一条合并路径」必须是**结构性**的（同一份数据 + 同一个实现）⇒ 才有「未知 key 只对 `dict` 报错」这类分叉**物理不可发生**；② B 正是提示词点名要避免的形态；③ 归一发生在**执行阶段**（产出「待写入 + `goto` 目标」两件事），**合并阶段一字不改** ⇒ B7F1 的批量合并 / 原子性 / 未知 key 校验**全部原样适用** | FR-004 · 裁定 4 · SC-003 / SC-004 / SC-013 |
| **裁定 5** | **`goto=END` 的语义** | 候选：A **不产生跳转**（该位不产生动作 = 「这一位没有下一站」），更新照常生效；B 终止整张图（连静态边也不走）；C 视该节点有无静态边而定 | **A**（**澄清轮 Q3 · 发起者拍板**） | ① **上游逐字**：`graph/state.py:1771-1774` 对 `END` 特判 —— 「END is a special case, it's not actually a node in a practical sense but rather a special terminal node that we don't need to branch to」（⇒ **不产生分支写**）；② 上游实测：`goto=END` 与静态边并存时**静态边照走** ⇒ 与 A 一致；③ **发起者的概念锚点**（澄清轮 Q3）：`END` 只是「**这一位没有下一站**」（**空动作**）⇒ **终止是「收敛」的结果**（没有任何触发源了就停），而不是某一条 `goto` 强行掐断的结果 ⇒ 语义更干净、trace 里也说得清「是谁终止的」；④ B 会与「静态边仍然生效」相矛盾 ⇒ 反而制造第三种语义 | FR-007 · SC-008 · 澄清轮 Q3 |
| **裁定 6** | **终止标记的判定方式（层纪律）** | L2 **MUST NOT** import 门面（L3 · ARCH-1）⇒ 门面的 `END`（`"__end__"`）在 L2 **不可 import**。候选：A L2 以**字面量** `"__end__"` 判定；B 把终止标记**下沉**到 L1（改 L1 的 18 符号面）；C L2 不认识终止标记 | **A** | ① B 触碰 L1 的**冻结面**（B7F1 FR-024 / 本 spec FR-016）⇒ 不可选；② C 与「`Command.goto` 可指定 `END`」（提示词 FR-002）**直接冲突**；③ A 只需一条**可自动核对**的断言（门面 `END` 的值 MUST 与 L2 字面量**逐字相等**）⇒ 分层不破、可判定性不丢 | FR-007 · SC-008 · FR-015 |
| **裁定 7** | **`Command.PARENT` 在 v1 的行为** | 提示词 §3 P3：「要么按普通跳转处理并给出可判定结果，要么抛明确异常」。候选：A **显式失败**（`NotImplementedError` · 点名 `__parent__` 与「子图属 v2 能力」）+ `__parent__` 为**保留节点名**（构造期 `ValueError`）；B 当作普通节点名（不在节点表 ⇒ 也失败，但消息不含「v2 能力」）；C 静默忽略（上游 `goto="__parent__"` 的实际行为） | **A**（**澄清轮 Q2 · 发起者拍板**） | ① C 是提示词**点名要避免**的「静默失效」（上游实测：warning + ignoring it）；② `Command.PARENT` **不是写错了** —— 它是**合法常量**、只是**本版本还没实现子图** ⇒ 与「拼错名字」**语义不同** ⇒ 用**不同的异常类型**分开表达（发起者拍板 · 澄清轮 Q2）；③ **仓库已有同款用法**：`interrupt()`（`src/freegraph/_primitives.py`）与 `StateGraph` 的方法在**未接线**时都抛 `NotImplementedError` 并**点名归属的 feature** ⇒ 本条与之一致；④ 保留名规则消解「用户自建 `__parent__` 节点 ⇒ `Command.PARENT` 跳到它」的**语义歧义**（L1 docstring 逐字把该校验指派给 B7F2 / **B9F1**）⇒ 该条是**规格写错** ⇒ 用 `ValueError`（构造期）；⑤ **上游对照**（机制差异 · 已登记）：上游对「无父图」抛 `InvalidUpdateError("There is no parent graph")`（`pregel/_io.py:58-59`）⇒ freegraph 取**不同类型**但**同为显式失败**；⑥ ⚠️ **对 B7F1「只用两种内置异常」不变量的刻意偏离**（第三种 = `NotImplementedError`）⇒ **已登记**（澄清轮 Q2） | FR-005 · SC-005 · 澄清轮 Q2 · Edge Cases |
| **裁定 8** | **`goto` 指向不存在的节点** | 上游实测：**warning + 忽略**。候选：A **显式失败**（`ValueError`，点名目标）；B 照抄上游的 warning + 忽略 | **A** | ① 上游的静默忽略会让流程「悄悄少跑一段」⇒ 最后的产出看起来正常、实则缺了一半 ⇒ 极难排查；② 仓库既有范式是「显式失败优于静默」（B7F1 的 V-1 / V-2 / V-3 全部显式失败）；③ A 与 B7F1 的「边的端点不在节点表 ⇒ 显式失败」**同款** | FR-007 · SC-009 · Edge Cases |
| **裁定 9** | **多目标 `goto`** | L1 冻结的 `goto` 类型是 `str` / `Sequence[str]` / `None` 三者之一；上游亦支持序列（`types.py:816`）。候选：A **支持**多目标（各自成为下一轮的边触发源）；B v1 只支持单个 `str`（序列 ⇒ 显式失败）；C 序列留待 `Send`（B11F1） | **A**（**澄清轮 Q4 · 发起者拍板**） | ① L1 的**类型面**已含 `Sequence[str]` ⇒ B 会让契约层的类型面**言而无信**；② **上游实测**：多目标**全部**被执行；③ 多目标是「静态边可以有多个目标」的**同款**表达 ⇒ 零新概念；④ **与 B11F1 的 `Send` 不重叠**（发起者拍板 · 澄清轮 Q4）：`Send` = 「带**自定义入参**地分发到某个节点」· `goto` = 「跳到某个节点、沿用它自己的入参」⇒ 两者是**两件事**，不因本条而混淆 | FR-007 · SC-011 · 澄清轮 Q4 · Out of Scope（`Send`） |
| **裁定 10** | **两个槽位都为空的行为（FR-006）** | 提示词 FR-006 要求「明确异常或明确无操作」并写死。候选：A **明确无操作**（零写入 + 零跳转，节点仍计入执行记录）；B 明确异常 | **A** | ① L1 docstring 逐字：「某位**显式给了但内容为空**（`update={}` / `goto=()`）亦合法，语义为「该位不产生动作**」⇒ 运行期 MUST 照此执行 ⇒ B 会造成「契约层说合法、运行期抛错」的**分层分叉**；② A 的判定口径**可观察**（零写入 + 零跳转 + 计入执行记录）；③ 异常化会把「节点只想读不写」这一常见写法变成错误 | FR-006 · SC-006 · Edge Cases |
| **裁定 11** | **`NodeSpec.run` 的返回类型注解** | B7F1 契约 §1 冻结了 `run: Callable[[dict[str, Any]], dict[str, Any]]`。候选：A **放宽**为「`dict[str, Any]` 或 `Command`」的联合（**只放宽接受面**，构造签名与名字不变）；B 不改注解（类型与实现不符） | **A** | ① B 让**类型注解与实际行为不一致** ⇒ 下游（B7F2 / B7F3 / B12F1）的类型检查会说谎；② A 是**协变放宽**（接受面变大）⇒ 对既有调用方**零破坏**、**零改动** ⇒ 不违反 B7F1 的冻结面；③ 契约 §1 的**构造签名与名字逐字不变** ⇒ 跨 feature 冻结面不破 | FR-001 · SC-003 · SC-015 |
| **裁定 12** | **「动态边」的落点（跨 feature 的数据结构扩展）** | `goto` 目标必须被**记住**（直到源节点再次执行）⇒ 需要一处**运行期**存储。候选：A **调度状态**对象新增一个**带缺省值**的字段（`SchedulerState()` 的**构造签名逐字不变** ⇒ 调用方零改动）；B 图规格（`GraphSpec`）新增字段（但它是**静态**的）；C 模块级全局变量；D 另建 B9F1 专属状态对象（要改**入口签名** ⇒ 四个下游 feature 全要改） | **A**（**澄清轮 Q5 · 发起者拍板**） | ① B7F1 已把「已消费版本 / 轮次计数 / 版本」等**运行期**记录**全部**放在调度状态里（裁定 16 / 21）⇒ `goto` 目标同属运行期记录 ⇒ **同址**才不出现第二套状态；② B 与「图规格是静态的、同一份规格可安全跑多次」（FR-004）**冲突**；③ C 引入**跨运行串扰**（同一进程跑两张图 ⇒ 互相污染）⇒ 直接违反 B7F1 的可重复性承诺；④ D 要改 B7F1 已冻结的**入口签名**（`run_super_step(spec, state)`）⇒ **B7F2 / B7F3 / B8F1 / B12F1 四个下游 feature 全要改**；⑤ A **只增一个带缺省值的字段** ⇒ `SchedulerState()` 的构造签名与既有字段**一字不动** ⇒ 四个下游 feature **零改动** | FR-002 · FR-013 · SC-015 / SC-019 · 澄清轮 Q5 |
| **裁定 13** | **导出面** | 本 feature 需要新增运行时符号吗？候选：A **零新增**（`freegraph.runtime.__all__` 仍 **20**）；B 新增 `Command` 或解释辅助函数到 `freegraph.runtime.__all__` | **A** | ① `Command` 的对外导出**早已就位**（L1 的 18 符号面 + 门面的 7 符号面）⇒ B 是重复导出；② `freegraph.runtime` 是 **L2 内部 API**（不进兼容矩阵）⇒ 新增导出名没有对外价值，却要动既有断言（`tests/runtime/test_read_contract.py` 的符号数断言）；③ A 使本 feature 的**导出面零改动** ⇒ 冻结面风险最小 | FR-016 · SC-015 |
| **裁定 14** | **下游接线的落点（并发与恢复）** | 本 feature 产生两条跨 feature 义务。候选：A 按宪法 v1.8.0 把**承接条款**写入**目标 feature 的提示词初稿**（B12F1 追加一条；B10F1 既有措辞已覆盖 ⇒ 不改）；B 只在本 spec 记录、不改上游文档 | **A** | ① 宪法 v1.8.0 的**接线动作 MUST**：承接条款 MUST 写入目标 feature 的提示词初稿 ⇒ 由其 spec 落成 FR + 裁定；② B10F1 的提示词初稿**已逐字**写明「`goto`/`update` 语义在 **B9F1**」⇒ **无需改动**（改动反而是多余）；③ 对 B12F1 只做**一条**最小追加（`Command` 的并发语义）⇒ **不动**其余内容 | 下游承接 **D-1** / **D-2** · FR-004 · FR-008 · FR-011 · FR-022 |
| **裁定 15** | **节点能否返回「命令列表」** | 上游**支持**（`graph/state.py:1456-1484` 的 `_get_updates` + `:1752-1758` 的 `_control_branch`），但官方文档**未**把它列为公开写法（`use-graph-api.md:2122-2199` 公开的是**返回单个 Command**；`Command[Literal[...]]` 是**类型参数**、不是运行时列表）。候选：A v1 **不支持**（显式失败 · 与上游的一处刻意分歧）；B **支持**（上游同款 · `list[Command \| dict]` · 按**列表顺序**依次生效）；C 支持但只允许 `Command` 元素 | **B**（**澄清轮第 2 次 Q1 · 发起者拍板**） | ① **兼容性评估（发起者要求）**：对 **`harness/demo/target.py`（MVP 验收契约）零影响**（它**完全没用 `Command`** · 原则 III 的 7 项同名同签名也**不含**它）· 对 **`acceptance.py` / `graph_core.py` 零影响**（C16 只查门面**导出** · 用例是**单个** Command）· 对 **C16 契约零影响**（Q8 `:258` 逐字不含「列表返回」）· 对**官方文档口径零影响** ⇒ **真正受影响的只有一种写法**（照搬上游 `return [Command(...), ...]`）—— 而上游**支持**它 ⇒ 跟随时**零兼容代价**；② **「上游久经测试」这条成立一半**：上游**自己的高层代码**把「多个命令」**归一**成「一条命令 + 拼接的 goto」（`prebuilt/tool_node.py:895-910`）⇒ 上游也认为「多条命令」≡「一条命令、多目标、多 key 写入」⇒ 列表是**实现层的便利形态**、**不引入新语义概念**；③ **发起者的偏好**（逐字）：「**能与上游保持一致是我个人的偏好**」+「**多条命令按列表顺序依次生效，在一定程度上保持了串行，也是安全的**」⇒ 选 **B**；④ **成本可控**：只需**放宽** V-4 的返回值口径 —— 属**协变放宽**（**接受面**变大 ⇒ 既有调用方**零破坏** · 与**裁定 11** 同款）⇒ 唯一**新写死**的口径 = 「多条命令写同一 key ⇒ 按**列表顺序**合并」（串行 ⇒ 与上游 `updates.extend(...)` 顺序**逐字一致**）；⑤ **C 排除**：上游**允许**列表里混入 `dict`（`_get_updates` 的 `else` 分支）⇒ C 会**自造**一处与上游的分歧 ⇒ 无收益 | FR-001 · FR-004 · SC-021 · 澄清轮第 2 次 Q1 · Edge Cases |
| **裁定 16** | **`Command.update` 的写入在「按节点分组的待写入」里归谁名下** | B7F1 的 `node_writes` 是「**节点名 → 通道 key → 值序列**」（**按节点分组**）⇒ **B8F1** 要据此实现「本节点**本次**写入」的 fresh 读（C8）⇒ 归属口径错了，下游就读不到。候选：A 归到**返回该命令的节点**名下（上游同款）；B 归到合成的**伪节点**名下；C **不进** `node_writes`（只进最终状态） | **A**（**澄清轮第 2 次 Q2 · 发起者拍板**） | ① **上游同款**：上游的写入按「**任务**」归属（写入挂在产生它的那个节点上 · `local_read` 读的正是「当前值 + **本任务**本次写入」）⇒ 归给**源节点**；② B7F1 **FR-006** 的「待写入**按节点分组**保留」本就是**为 B8F1 预留的复用前提** ⇒ 归给源节点才自洽（B 会把写入与真实节点分家 · C 会直接废掉 FR-006 的复用前提 ⇒ B8F1 的 fresh 读读不到本次写入）；③ 归属与「归一为同一份待写入」（裁定 4）**正交**：前者管「记在谁名下」· 后者管「怎么合并」⇒ 两者 MUST NOT 互相替代 | FR-004 · SC-022 · 澄清轮第 2 次 Q2 · 下游承接（B8F1 的复用前提） |
| **裁定 17** | **`goto` 目标的触发与入参口径** | 节点用 `goto` 把流程送到目标节点时，目标若**订阅的通道都没值**（入参为空）⇒ 还跑不跑？入参从哪一刻的状态读？候选：A **照跑**（与静态边同款 · 入参 = 正常稀疏读 · 读**上一轮合并后**的状态）；B **等数据齐了才跑**（`goto` 当成条件触发）；C **照跑但入参只含源节点这次写的**内容 | **A**（**澄清轮第 2 次 Q3 · 发起者拍板**） | ① **上游实测**（`langgraph 1.2.11` · 四组对照）：「静态边 + 目标关心的通道无值」⇒ **照跑**；「`Command(goto=...)` + 目标关心的通道无值」⇒ **照跑**（且无值的 key **不出现** ⇒ 稀疏读同款）；「`Command(goto=..., update=...)`」⇒ 目标**读得到**源节点这次 `update` 的内容 ⇒ 与 A **逐字一致**；② **freegraph 的同款依据**：`goto` = 一条边（**裁定 1**）⇒ **边触发源本就没有「有值」门槛**（B7F1 FR-003 · 契约 §3.2「边触发源无值概念」· 只比「源节点跑过没有」的版本号）⇒ 既是边，就该享受边的**同款**待遇；③ B 会让 `goto` 长出**第二套触发规则**（与静态边不同款）⇒ 直接违反 **H-1**「不另造第三种跳转语义」；④ C 等于给 `goto` 塞进一个「**自定义入参**」语义 ⇒ 那是 **`Send`** 的活（**B11F1**）⇒ 不与本条混淆 | FR-002 · FR-008 · SC-023 · 澄清轮第 2 次 Q3 |
| **裁定 18** | **「跳转跳到哪里去了」要不要在执行结果里直接看得见** | 候选：A **不加字段**（证据 = 下一轮 `executed` + **L1 的 `StateSnapshot.next`**）；B 加字段（如 `gotos` 映射）；C 加字段但只放在内部 | **A**（**澄清轮第 2 次 Q4 · 发起者拍板**） | ① **上游的设计（实测 + 源码）**：上游**没有**在「每步结果」里放「源 → 目标」的跳转映射 ⇒ ① **上游把这件事记在「快照层」**：`StateSnapshot.next` = 「**下一轮要执行的节点名**」（`types.py:688-689`；实测 `get_state_history()`：第 1 步 `next=('a',)`、**第 2 步 `next=('z',)`** ← `a` 的 `goto="z"` 落点就在这）⇒ 而 **freegraph 的 L1 契约层已逐字冻结**了同款字段（`StateSnapshot.next` · B1F1）⇒ **现成出口已存在**；② 上游的 debug 流的 task 块里，跳转痕迹是**通道名**（`payload.triggers = ('branch:to:a',)`）⇒ 上游**没有**独立的「跳转记录」字段；③ B 会**破** B7F1 的**四字段冻结面**（`SuperStepResult` 的 `state` / `executed` / `node_writes` / `steps` · B7F2 / B7F3 / B8F1 / B12F1 全照它写）⇒ 四个下游 feature 都要跟进；④ C 的「只放内部」判据**不可自动核对** ⇒ 易漂移；⑤ freegraph 与上游的**机制差异**（上游用 `branch:to:<目标>` 通道 · freegraph 用**边触发源** `("e", 源节点名)` · 裁定 1）⇒ freegraph 的跳转痕迹落在「下一轮 `executed`」+「快照 `next`」**两处** ⇒ **不需要第三处** | FR-002 · FR-016 · SC-024 · 澄清轮第 2 次 Q4 |
| **裁定 19** | **要不要为 trace（可观测层）预留跳转信息** | 上游在 debug 流里能看到「这个节点被什么触发」（`payload.triggers`）；freegraph 的触发源是**边触发源** `("e", 源节点名)`（内部可见）。候选：A 既不预留、也不接线；B **不预留代码、但接线**（写进 B19F1 的提示词初稿）；C 在本 feature 就**记录**跳转（供 span 直接消费） | **B**（**澄清轮第 2 次 Q5 · 发起者拍板**） | ① **B7F1 的调度层同样没有**把触发源暴露到结果对象里（**静态边**也一样没暴露）⇒ 「trace 要看到触发源」是 **B19F1 的统一口径**问题（静态边 + `goto` **一起**解决）⇒ 本 feature 单独只暴露 `goto` 会造成**一半的可观测面** ⇒ **C 排除**；② 但按宪法 **v1.8.0**，这条跨 feature 义务 **MUST** 写入**目标 feature 的提示词初稿** ⇒ **B**（零代码预留 + 有据可查）；③ 上游的 debug payload 把触发源记作**通道名**（`triggers = ('branch:to:a',)`）⇒ freegraph 侧的对应物是**边触发源** ⇒ 口径由 B19F1 统一拍板 | FR-002 · FR-022 · SC-025 · 下游承接 **D-3** · 澄清轮第 2 次 Q5 |
| **裁定 20** | **分析轮的三处收敛（2026-11-11 · 发起者拍板）** | ① **归一形状**：命令列表里**两条命令写同一个 key** 时，`dict[str, Any]` 会**后者覆盖前者** ⇒ 与 FR-004 / 裁定 15 的「**MUST NOT** 让后一条命令覆盖前一条」「按**列表顺序**归约」**冲突** ⇒ **SC-021① 不可实现**；② **兼容矩阵口径**：FR-016 的「MUST NOT **触碰**」与宪法原则 X 的「MUST **更新**清单」**字面互斥**；③ **三条子判据无断言承载**（SC-008 第三子句 + SC-015 的两个构造签名子句）⇒ 「断言成立率 == 100%」不可满足。候选：A 形状改**值序列** + FR-016 收敛为「零新增行 + 两行措辞 MAY」+ 断言并入 T030；B 形状保持 dict + 列表另走一条路径；C 明确「同 key 后者覆盖」 | **A**（**分析轮 · 发起者拍板**） | ① **值序列**形态 ⇒ 列表内同 key 的多个值**按列表顺序**入列 ⇒ 归约型通道按该顺序归约（与上游 `_get_updates` 的 `updates.extend(...)` **逐字一致**）⇒ 且与 B7F1 的 `node_writes` **同构** ⇒ **合并路径零改动**；② FR-016 的收敛**只消除字面冲突**、**不放宽判据**（仍 MUST NOT 新增行 · 其余行一字不动）⇒ 与原则 X 的「MUST 更新清单」**并存**；③ 三条断言**并入已有的 T030** ⇒ **不新增任务 · 不新增判据**（判据**只收紧、不放宽**）⇒ **FR / SC 的编号与总数零变动**（FR 23 · SC 25） | FR-004 · FR-016 · SC-015 · SC-021 · data-model §2 · contract §2 · tasks T007 / T012 / T018 / T030 |
| **裁定 21** | **破 L1 冻结面：`NodeFunc.__call__` 增补「命令列表」形态** | L1 的 `NodeFunc`（B2F1 FR-001 冻结）返回联合 = `StateDict \| Command \| None`（**三形态**）⇒ **「命令列表」（一个节点发出多条命令）从未被讨论**（B1F1 / B2F1 / Q8 全文**零命中**）⇒ B9F1 若只让**运行时**接受列表 ⇒ **协议与运行时分歧**（类型层不能标注列表返回）。候选：A 登记分歧（L1 不动）；B **破 L1 冻结面**（同步放宽协议 + 回溯修订 B2F1 / B7F1 文档） | **B**（**2026-11-11 分析轮 · 发起者本人拍板 · 破冻结面**） | ① **用户的推论成立**：「命令列表」是**一个节点**的产出 ⇒ **不新增写者** ⇒ **无争抢**；**待写入隔离**（B7F1 FR-006）⇒ 同轮写入**统一在轮末合并**、节点**读不到**同轮别人的写 ⇒ **无「谁先写谁赢」的顺序依赖**；**覆盖型通道的同轮重复写 ⇒ 显式失败**（freegraph `InvalidChannelUpdateError` · **上游同款**：`last_value.py:56-64` 的 `INVALID_CONCURRENT_GRAPH_UPDATE`）⇒ **不静默覆盖**；且列表内部**按列表顺序**生效 ⇒ **可复现**（与上游 `_get_updates` 的 `updates.extend(...)` **逐字一致**）；② **上游自己就这么用**：`ToolNode` **自身即返回命令列表**（`prebuilt/tool_node.py:890-920`）⇒ **协议 MUST 与运行时一致**；③ **门禁零影响**：**G7** 判「契约层公开符号面**恰为 18 个** · `__all__` **集合相等**」⇒ 改**注解**（**不新增符号**）⇒ **恒绿**；**G8** 判「矩阵逐符号覆盖 + 4 列」⇒ **恒绿**；④ **C5 / C6 的条目本身一字未动**（Q8 §3.4 仍为唯一权威）⇒ 变更的只是 `NodeFunc.__call__` 的**承载签名** ⇒ 需**发起者特批 + 登记 + 追认**（plan 登记项 **R-7**）⇒ **回溯修订**：`src/freegraph/contracts/protocols.py` · B2F1 的 `contracts/public-api.md`（**5** 处）与 `spec.md`（FR-001）· B7F1 的 `contracts/superstep-contract.md`（**V-4**）与 `spec.md`（**FR-009**）· **两处冻结断言**：`tests/contracts/test_protocols.py`（**冻结签名断言**）与 `tests/facade/test_facade_gates.py`（**G8 的「既有 18 行逐字未改」判据** ⇒ `Command` / `NodeFunc` 两行进**白名单** + **新增「等价程度 MUST NOT 变」断言**）· **已落地 feature 的「执行记录」回溯注记**（B2F1 的 `tasks.md` / `research.md` · B7F1 的 `plan.md` / `tasks.md` ⇒ **只加注记 · 不改历史记录**）· **提示词初稿接线**（B2F1 / B7F1 各一条 · 宪法 v1.8.0）· **人工验收记录须由发起者复跑并签字**（L1 的公开签名已变 ⇒ 旧记录失效）⇒ **MUST NOT** 改动其余任何 L1 符号 | FR-001 · FR-016 · SC-015 · H-4 · 裁定 21 · plan 登记项 **R-7** |

#### 引文差异（提示词初稿 vs 上位文档 / 仓库现状）

| # | 差异 | 处置 |
|---|---|---|
| **差异 ①** | 提示词 §7 说 `Command.PARENT` 的语义对应 **C16 / C26（v2 语义）**，而 L1 冻结的 `Command` **没有** `graph` 字段（上游有）⇒ freegraph 的 `PARENT` 只能作为 **`goto` 目标**使用 | **裁定 7**：v1 的 `goto=Command.PARENT` ⇒ **显式失败**；跨层传播属 v2（C26）⇒ 本 feature **MUST NOT** 实现 |
| **差异 ②** | 提示词 §5 说「未知 key 的 `update` 抛出契约层已定义的 `InvalidUpdateError`（C6）」 | **核实通过**：`src/freegraph/contracts/errors.py:35-63` 确有该类型（带 `invalid_keys`）⇒ 无需差异处理（FR-004 / SC-004） |
| **差异 ③** | 提示词 §3 P1 的验收场景写「`Command(goto=END, update={...})` → 流程按 `goto` 终止」；而上游 `goto=END` **不产生跳转**、静态边**照走** | **裁定 5**：`goto=END` ⇒ **不产生跳转**（该位不产生动作）+ 更新照常生效；「流程终止」在本 feature 的口径 = **不再有新的触发源** ⇒ 收敛（B7F1 FR-010） |
| **差异 ④** | 提示词 §9「人工门禁：`harness/verification/<feature>/manual-verification.md`」 | 落到 `harness/verification/B9F1/manual-verification.md`（`<feature>` = **feature ID** · 宪法「目录约定」表） |
| **差异 ⑤** | 提示词 §4 FR-007 只说「MUST NOT import langchain / MUST NOT 读环境变量」，未提「零出站」与「只依赖标准库」 | **补齐**为 FR-014（对齐 B7F1 FR-021 / FR-022 的口径 ⇒ 门禁口径一致） |
| **差异 ⑥** | 提示词全文**未提**「`goto` 与静态边并存」的处置 | **裁定 3**：**叠加**（上游实测同款）⇒ FR-008 |
| **差异 ⑦** | 提示词全文**未提**「`goto` 目标不存在」「`goto` 指向自身」「多目标 `goto`」的处置 | **裁定 8 / 裁定 9** + Edge Cases ⇒ FR-007 / FR-009 |
| **差异 ⑨** | 提示词 §4 FR-001 只说「节点函数返回 `Command`（与返回 `dict` 并列）」，**未提**「命令列表」；而上游**支持**节点返回 `list[Command \| dict]`（`graph/state.py:1456-1484` / `:1752-1758`） | **裁定 15**（澄清轮第 2 次 Q1 · 发起者拍板）：**补入命令列表**（上游同款 · 按列表顺序依次生效）⇒ 对 `target.py` / C16 契约 / 官方文档口径**零影响**（评估结论见裁定 15） |
| **差异 ⑩** | L1 的 `NodeFunc`（B2F1 FR-001 冻结）返回联合 = `StateDict \| Command \| None`（**三形态**）⇒ **「命令列表」从未被讨论**（B1F1 / B2F1 / Q8 零命中）⇒ 而 B9F1 采纳了上游的「命令列表」形态 ⇒ **协议与运行时一度分歧** | **裁定 21**（发起者特批 · **破 L1 冻结面**）：**同步放宽** `NodeFunc.__call__`（**符号集合与数量不变** ⇒ G7 恒绿）+ **回溯修订** B2F1 / B7F1 的文档 ⇒ **协议与运行时一致** |
| **差异 ⑧** | 提示词 §2 要求「MUST NOT 另造第三种跳转语义」，但**未指明** `goto` 的具体落点与「与静态边并存」的处置 | **裁定 1 / 裁定 3** ⇒ FR-002 / FR-008（并落成上游同款的触发源复用） |

---

### 需求 ↔ 成功标准 追溯表

> 判据编号沿用提示词 §6（**A1–A3**）；既有门禁编号沿用 **G1–G30**（**勿与 A 编号混义**）。

| FR | 主题 | 对应 SC | 主要判据 |
|---|---|---|---|
| FR-001 | 节点返回值 `dict` / `Command` / 命令列表 并列 | SC-003 / SC-021 | 三种返回值都被接受 |
| FR-002 | `goto` 落点 = 边触发源空间 | SC-001 / SC-007 / SC-023 / SC-024 | 目标在下一轮被执行 · 入参按稀疏读 · 跳转可观察 |
| FR-003 | `goto` 与 `update` 同时生效 | SC-002 | 两条断言同时成立 |
| FR-004 | `update` 与 `dict` 共用同一条合并路径 | SC-003 / SC-004 / SC-021 / SC-022 | 逐项一致 · 未知 key 都报错 · 列表按顺序合并 · 归源节点 |
| FR-005 | `Command.PARENT` 存在且可判定 | SC-005 | 显式失败率 == 100% |
| FR-006 | 空槽位 = 明确无操作 | SC-006 / SC-012 | 零写入 + 零跳转 |
| FR-007 | `goto` 目标可判定（形态 / 终止标记 / 未知目标） | SC-008 / SC-009 / SC-011 | 显式失败率 == 100% |
| FR-008 | `goto` 与静态边叠加 | SC-007 | 两边都被触发 |
| FR-009 | `goto` 目标生命周期 = 最近一次执行 | SC-010 | 残留触发 == 0 |
| FR-010 | `update` 形态合法 | SC-003 | 非 `dict` ⇒ 显式失败 |
| FR-011 | `resume` 只被接受 | SC-012 | 写入 0 次 · 跳转 0 次 · 抛错 0 次 |
| FR-012 | 原子性覆盖 `Command` 路径 | SC-013 | 出错后逐字相等 · 版本不推进 |
| FR-013 | 入参与调度状态口径照写 | SC-019 | 两次运行互不串扰 |
| FR-014 | 依赖隔离 · 零出站 | SC-014 | 上游导入 == 0 · 出站 == 0 |
| FR-015 | 层纪律（ARCH-1） | SC-015 | L2 → L3/L4/L5 边数 == 0 |
| FR-016 | 导出面零改动 | SC-015 | 符号面差异 == 0 |
| FR-017 | 上游行号纪律 | SC-020 | 带版本 + 行号的比例 == 100% |
| FR-018 | 人工验证记录 | SC-017 | 五段式齐全 · 来源覆盖 == 100% |
| FR-019 | 偏离登记 + 发起者追认 | SC-018 | 登记项 + 追认文字落盘 |
| FR-020 | 纯单元可测 · 覆盖率 | SC-016 | 行 / 分支覆盖率 == 100% |
| FR-021 | 署名头与文档纪律 | SC-020 | 署名头覆盖率 == 100% |
| FR-022 | 不越界 | SC-015 / SC-025 | 越界实现数 == 0 · 无跳转观测字段 · B19F1 已接线 |
| FR-023 | 零新增门禁编号 | SC-015 | 门禁总数 == 30 且连续 |

> **反向覆盖**：SC-004 只挂 FR-004 · SC-005 只挂 FR-005 · SC-010 只挂 FR-009 · SC-013 只挂 FR-012 ·
> SC-014 只挂 FR-014 · SC-016 只挂 FR-020 · SC-017 只挂 FR-018 · SC-018 只挂 FR-019 · SC-020 只挂
> FR-017 / FR-021 · SC-021 只挂 FR-001 / FR-004 —— 无空缺；
> **每条 FR 至少挂 1 条 SC · 每条 SC 至少挂 1 条 FR**（**FR 23 条 · SC 25 条**）。

---

### Key Entities

- **`Command`（命令原语）**：节点可以返回的命令，承载三个语义位（`goto` / `update` / `resume`）——
  **类型**在 L1 冻结（`freegraph.contracts.types.Command`），
  **运行期语义**由本 feature 交付（`goto` = 跳转 · `update` = 状态更新 · `resume` = 本轮只被接受）。
- **`Command.PARENT`（保留标记）**：「跳向最近的父图」的字符串哨兵（`"__parent__"`）——
  v1 **无子图** ⇒ 显式失败；`__parent__` 同时是**保留节点名**。
  ⚠️ **2026-12-15 增量注记**：「v1 无子图 ⇒ 显式失败」为历史口径——`graph=` 槽位语义 =
  子图语境投递（FR-024）/ 根语境 `ParentCommand` 冒泡（FR-030）；`goto` 路径显式失败保持
  （裁定 30）；保留名规则不变。
- **节点返回值**：节点的产出，合法形态 = **`dict`（部分状态）**、**`Command`**（命令）或
  **`list[Command | dict]`**（命令列表 · 上游同款）—— 三者**并列**，且**共用同一条写入路径**；
  命令列表按**列表顺序**依次生效（写入按序合并 · `goto` 各自成边）。
- **待写入（pending writes）**：节点产出、**轮末统一合并**的写入；**按节点分组**保留
  （B7F1 FR-006）⇒ **`dict` 返回与 `Command.update` 在此归一为同一份数据**。
- **边触发源**：使节点被触发的东西之一（标识 `("e", 源节点名)` · 版本 = 源节点的**执行版本**）——
  **静态边**与 **`Command.goto`（动态边）**在触发源层面**完全同构**（裁定 1）。
- **动态边表（`dynamic_edges`）**：源节点 → 其**最近一次执行**给出的跳转目标；
  由源节点**再次执行**即刷新（无 `goto` ⇒ 清空）⇒ 运行期状态（落在调度状态对象内 · 裁定 12）。
- **终止标记**：字符串 `"__end__"`（与门面 `END` 逐字相等）⇒ `goto=END` ⇒ **不产生跳转**。
- **通道写入语义**：状态写入的唯一路径（逐 key 应用归约器 · 无归约器则覆盖 · 未知 key ⇒
  `InvalidUpdateError`）—— **`Command.update` MUST 走这一条**。
- **无效更新错误（`InvalidUpdateError`）**：**L1 契约层**冻结的**显式失败**信号 ——
  节点返回了状态 schema 中不存在的 key（**C6** · 结构化字段 `invalid_keys`）。

---

### Out of Scope

- **子图与 `Command.PARENT` 的跨层传播** —— 属 **v2**（**C26**）；本 feature 只保证常量**存在且被识别**、
  行为**可判定**（显式失败）。
  ⚠️ **2026-12-15 增量注记（历史口径 · 拆分而不删）**：v2 已取消（2026-11-26）；子图 = **B27F1
  已交付**、`Command.PARENT` 跨层传播的 claim/delivery 语义 = **本增量兑现**（FR-024…FR-030）
  ⇒ 本条不再是 Out of Scope。
- **`Command(resume=...)` 的恢复效果** —— 属 **B10F1**；本 feature 只承诺「被接受」。
- **`Send` 动态 fan-out（带自定义入参）** —— 属 **B11F1**。
- **`invoke()` / `stream()` 的对外 API** —— 属 **B7F3 / B8F2**。
- **`Command` 作为「图的输入」**（如 `invoke(Command(resume=...))`）—— 属 **B7F3**（对外 API）+
  **B10F1**（恢复输入路径）⇒ 上游的 `map_command`（`pregel/_io.py:56-78`）是**输入**路径，
  而本 feature 只交付**节点返回值**这条路径（**两者 MUST NOT 混谈**）。
- **`compile()`** —— 属 **B7F2**；本 feature 的图规格仍是**手写**的。
- **`StateGraph` 构建器** —— 属 **B6F1**。
- **并发节点执行** —— 属 **B12F1**（下游承接 **D-1**）；本 feature 先把**单任务串行**的语义做正确。
- **条件边路由与 C8 独立回归测试** —— 属 **B8F1**。
- **checkpoint 中 pending writes 的持久化 / 状态历史** —— 属 **B14F1 / B15F1 / B16F1**。
- **`interrupt()`** —— 属 **B10F1**。
- **静态中断点与 `recursion_limit` 的对外载体** —— 属 **B13F1**。
- **API 兼容矩阵新增行 / `THIRD_PARTY_NOTICES` 变更** —— 属 **B24F1**；本 feature 零新增行。
- **新增门禁编号** —— 既有 **G1–G30** 恒成立。

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001（验收判据 A1 · 跳转生效）**：返回 `Command(goto=Y)` 的用例中，Y 在**下一轮**被执行的
  断言成立率 == **100%**；「`goto` 目标在**同一轮**内被执行」的现象出现次数 == **0**；
  「`goto` 目标**未**被触发」的现象出现次数 == **0**。
- **SC-002（验收判据 A2 · 跳转与更新同时生效）**：`Command(goto=..., update=...)` 的用例中，
  「跳转已登记为下一轮的边触发源」与「更新已按通道语义合并进状态」两条断言**同时**成立的比率
  == **100%**；「只生效其一」的现象出现次数 == **0**。
- **SC-003（验收判据 A3 · 归约行为与普通返回值逐项一致）**：同一 key 分别以「返回 `dict`」与
  「返回 `Command(update=)`」写入时，合并结果**逐项一致**（含归约器的拼接顺序）的比率 == **100%**；
  同一 key 以两种写法写入**未知 key** 时，**都**抛 `InvalidUpdateError` 且 `invalid_keys` **一致**的
  比率 == **100%**；「行为分叉」的现象出现次数 == **0**（**分叉** = 任一方未报错 / 归约结果不同 /
  报错类型不同）。
- **SC-004（未知 key · C6）**：`Command.update` 含未知 key 时抛 `InvalidUpdateError` 的比率
  == **100%**；其 `invalid_keys` 与**实际未知 key 集合**一致（顺序保持）的比率 == **100%**；
  静默丢弃未知 key 的出现次数 == **0**。
- **SC-005（`Command.PARENT` 的 v1 行为可判定）**：`goto=Command.PARENT` ⇒ **显式失败**
  （**`NotImplementedError`**，消息点名 `__parent__` 与「子图属 v2 能力」）的比率 == **100%**；
  「静默失效」的现象出现次数 == **0**；图规格含名为 `__parent__` 的节点 ⇒ **构造期显式失败**
  （`ValueError`）的比率 == **100%**；该行为的**测试覆盖率 == 100%**（`goto=PARENT` 与
  「保留名节点」两条各 ≥ **1** 个用例）；**失败信号与「目标名不存在」可区分**
  （前者 `NotImplementedError` · 后者 `ValueError`）的比率 == **100%**。
- **SC-006（空槽位 = 明确无操作）**：返回「`goto` 与 `update` 均为空」的 `Command` 的用例中，
  产生写入的次数 == **0**、产生跳转的次数 == **0**；该节点**仍计入执行记录**（执行版本 +1）的
  比率 == **100%**；「因空命令而报错」的现象出现次数 == **0**。
- **SC-007（`goto` 与静态边叠加）**：静态边目标与 `goto` 目标**都**在下一轮被执行的比率 == **100%**；
  「`goto` 取消静态边」或「静态边取消 `goto`」的现象出现次数 == **0**；
  同一对 (源, 目标) 在一轮内被触发**两次**的次数 == **0**。
- **SC-008（终止标记）**：`goto=END` ⇒ **不产生跳转**（下一轮没有因该节点产生的新触发源）的比率
  == **100%**；同时**更新照常生效**（状态含该更新）的比率 == **100%**；
  门面 `END` 的值与 L2 终止标记字面量**逐字相等**的断言成立率 == **100%**。
- **SC-009（跳转目标不存在 ⇒ 显式失败）**：`goto` 指向**不在节点表**中的名字 ⇒ **显式失败**
  （`ValueError` · 消息点名该目标）的比率 == **100%**；「静默忽略 / warning 后继续」的现象出现次数
  == **0**；`goto` 的形态非法（非 `str` / 序列含非 `str` / 空串）⇒ 显式失败的比率 == **100%**。
- **SC-010（`goto` 目标的生命周期）**：源节点再次执行且**不**返回 `goto` ⇒ 该目标**不再**被触发的
  比率 == **100%**；「残留触发（幽灵触发）」的现象出现次数 == **0**。
- **SC-011（多目标与空序列）**：`goto` 为**多元素**序列 ⇒ **全部**目标在下一轮被执行的比率 == **100%**；
  `goto` 为**空序列** ⇒ 不产生跳转的比率 == **100%**。
- **SC-012（`resume` 只被接受）**：返回 `Command(resume=...)` 的用例中，产生写入的次数 == **0**、
  产生跳转的次数 == **0**、抛错的次数 == **0**。
- **SC-013（原子性覆盖 `Command` 路径）**：`Command.update` 引发的四类错误
  （未知 key · 覆盖型多写 · 归约器抛错 · 与同轮其它节点的冲突）中，出错后**全部**通道的值与
  **本轮开始前**逐字相等的比率 == **100%**；通道的**写入版本未推进**的比率 == **100%**；
  「一部分通道已更新、一部分没更新」的用例数 == **0**。
- **SC-014（依赖隔离 · 零出站）**：内核路径 `src/freegraph/**` 对 `langgraph` / `langchain*` /
  `langsmith` 的导入次数 == **0**；环境变量读取次数 == **0**；出站次数 == **0**；零文件 I/O。
- **SC-015（结构纪律）**：L1 契约层 **18** 符号面 / 门面 **7** 符号面 /
  `freegraph.runtime.__all__` **20** 个符号 / `THIRD_PARTY_NOTICES` 的差异 == **0**；
  API 兼容矩阵**零新增行**且**除 `Command` / `NodeFunc` 两行外**其余行的差异 == **0**
  （两行的**措辞更新** MAY · FR-016 的口径）；
  L2 → L3 / L4 / L5 的依赖边数 == **0**；**越界实现数 == 0**；既有门禁编号总数 == **30** 且
  **连续无跳号**；`NodeSpec.run` 的**构造签名与名字**与 B7F1 契约 §1 **逐字相同**（只允许返回类型
  注解**放宽**）；`SchedulerState()` 的**构造签名**与 B7F1 契约 §1 **逐字相同**。
- **SC-016（可测性 · 覆盖率）**：新增代码的**行 / 分支覆盖率 == 100%**；
  「不经由 `StateGraph` / `compile()` / `invoke()`」的纯单元用例数 ≥ **1**。
- **SC-017（人工验证记录）**：`harness/verification/B9F1/manual-verification.md` **存在**且
  **五段式**小节齐全；**来源覆盖表**对全部判据（**A1–A3** + SC + FR）的覆盖率 == **100%**
  （无来源项数 == **0**）。
- **SC-018（偏离登记 + 发起者追认）**：本 feature 的 `plan.md` **偏离登记项存在率 == 100%**；
  `tasks.md` 的**发起者追认任务**存在率 == **100%**；追认文字落在
  `harness/verification/B9F1/manual-verification.md` 的存在率 == **100%**。
- **SC-019（确定性 · 调度状态不串扰）**：同一份规格重复执行 **≥ 3** 次，合并后状态与执行序列
  **逐项相等**（差异 == **0**）；两次**独立**的运行（各自新建调度状态）之间**互不影响**的比率
  == **100%**（承接 H-3 · 裁定 27）。
- **SC-020（文档纪律）**：本 feature 的新源文件**署名头覆盖率 == 100%**；
  上游引用标注**版本 + `路径:行号`**的比例 == **100%**（凭记忆沿用的引用数 == **0**）。
- **SC-025（可观测层不越界 + 接线）**：本 feature 的结果对象 / 调度状态中新增的「跳转观测字段」数 == **0**；`SuperStepResult` 的字段数 == **4**；**B19F1** 的提示词初稿中「B9F1 → B19F1」承接条款的**存在率 == 100%**（且 MUST 写明「静态边与 `goto` **同源**、**一起**暴露」）；「只暴露 `goto` 一类触发源」的写法出现次数 == **0**。
- **SC-024（跳转的「可观察出口」· 上游同款）**：`goto` 目标在下一轮 `executed` 中**出现**的比率 == **100%**；`SuperStepResult` 的字段数 == **4**（`state` / `executed` / `node_writes` / `steps`）且**无**新增跳转字段；**L1 的 `StateSnapshot.next`** 能给出「下一轮要执行的节点名」的断言成立率 == **100%**（与上游 `types.py:688-689` **同款**）；「为记录跳转而新增字段」的次数 == **0**。
- **SC-023（`goto` 目标的触发与入参 · 上游实测同款）**：`goto` 目标的节点在**下一轮****一定被执行**（哪怕它订阅的通道**都没值**）的比率 == **100%**；「目标因为入参为空而**没跑**」的现象出现次数 == **0**；目标的入参 MUST 等于「**正常稀疏读**」的结果（无值通道的 key **不出现**）的比率 == **100%**；源节点返回 `Command(goto=..., update=...)` 时，**目标读得到这次 `update` 的内容**的比率 == **100%**；「`goto` 与静态边的触发口径**不同款**」的现象出现次数 == **0**。
- **SC-022（写入归属 · B8F1 的复用前提）**：`Command.update`（含命令列表里每条命令）的写入在 `node_writes` 里归到**返回该命令的节点**名下的比率 == **100%**；「写入落在合成节点名下」或「写入只进最终状态、不进 `node_writes`」的现象出现次数 == **0**；**B8F1 的复用前提成立**：某节点返回 `Command(update=...)` 时，该节点在 `node_writes` 里**能看到自己这次写入**的断言成立率 == **100%**。
- **SC-021（命令列表 · 上游同款）**：节点返回 `list[Command | dict]` 的用例中，
  ① **多条命令的 `update` 按「列表顺序」合并**（归约型通道的结果与「按列表顺序逐条写入」**逐元素相等**）
  的比率 == **100%**；② **列表里每条命令的 `goto` 目标全部**在下一轮被触发的比率 == **100%**；
  ③ 列表内**混入 `dict`** 元素时其写入**按其所在位置**生效（与「单独返回该 dict」**逐项一致**）的比率
  == **100%**；④ **空列表** ⇒ 零写入 + 零跳转（且节点仍计入执行记录）的比率 == **100%**；
  ⑤ 列表元素**类型非法** ⇒ **显式失败**（`TypeError`）的比率 == **100%**；
  ⑥ 「命令列表」与「单条命令」**行为分叉**的现象出现次数 == **0**
  （同一组写入分别以两种形态给出 ⇒ 合并结果**逐项一致**）。

---

## Assumptions

- **权威顺序**：宪法 > 立项书 > 本 feature 提示词初稿 > 仓库现状；本 spec 的裁定 1–21
  按此顺序解决引文与上位文档的冲突。
- **规模参考**：880 行（实现 420 / 测试 460）· 3 人日（提示词表格值 · 立项书 §5.2），
  作为 plan 的输入而非本 spec 的约束。
- **spec 目录命名**：沿用仓库既有的「**feature ID 前缀**」约定 ⇒ `specs/b9f1-command-primitive`
  （**偏离登记**：speckit 的通用规则是 `NNN-<short-name>`；本仓库既有 **8** 个 feature 全部采用
  `<b<N>f<M>-<slug>` 形态，宪法 v1.4.2 已把目录约定更正为「**直接用规划 ID，不带三位序号**」，
  提示词本身建议的 short-name 就是 `b9f1-command-primitive`）。
- **分支**：本仓库**无** `.specify/extensions.yml` ⇒ 无 `before_specify` 钩子 ⇒ 本次**不创建
  git 分支**，与既有 8 个 feature 一致。
- **Python 基线**：`>= 3.11`；typing 构件上限 = **3.11**（禁用 `TypeAliasType` / `override` /
  `ReadOnly` / `TypeIs` / PEP 695 `type` 语句）。
- **内核依赖面**：**零第三方依赖**（`dependencies = []`）；`langgraph` **仅**以 PEP 735 依赖组
  出现在**测试侧**（`differential` 组）⇒ 本 feature **MUST NOT** 让内核依赖它。
- **上游取证环境**：本机**已安装** `langgraph 1.2.11`（`~/.local/lib/python3.12/site-packages/`）
  ⇒ 本 spec 引用的行号（`types.py:798-848` · `graph/state.py:1498-1504` / `:1525-1530` /
  `:1749-1775` / `:1778-1789` · `pregel/_io.py:56-78` · `pregel/_write.py:172-192`）
  均为**本轮实际核对**所得；换版本 MUST 重新核实（宪法原则 VIII · FR-017）。
  ⚠️ **上游实测**（本轮在 `langgraph 1.2.11` 上跑通的行为用例）已作为裁定 3 / 5 / 7 / 8 / 9 的
  证据来源；实测脚本**不进仓库**（不进依赖声明）。
- **代码落位**：L2 = `src/freegraph/runtime/`（层注册表**已登记为目录条目**）⇒ 新增 / 修改的模块
  **自动**被该条目覆盖 ⇒ **层注册表零改动**、门禁实现零改动（⚠️ **MUST NOT** 为 `runtime/` 下的
  新模块单独立注册表条目 —— 那会造成 L2 → L2 的横向依赖误判）。
- **既有冻结面零改动**：L1 **18** 符号面 · 门面 **7** 符号面 · `freegraph.runtime.__all__` **20** 个符号 ·
  API 兼容矩阵 · `THIRD_PARTY_NOTICES` · 门禁编号与判定口径 —— 本 feature **一字不动**
  （FR-016 / SC-015）；**唯一**两处**放宽**（`NodeSpec.run` 的返回类型注解、`SchedulerState` 的
  带缺省字段）已在裁定 11 / 裁定 12 逐条登记，且**不改变任何构造签名与名字**。
- **`Command` 的来源**：MUST 取自 **L1**（`freegraph.contracts.types.Command`）⇒ 门面的
  `freegraph.graph.Command` 是**同一对象**（门面只是再导出）⇒ 用户从任一入口拿到的 `Command`
  行为**完全一致**。
- **人工验证记录**：采用仓库既有的**五段式** + **来源覆盖表**；未实跑的项 MUST 显式记入
  「遗留问题」（MUST NOT 伪造输出）。
- **覆盖率取证**：v1.0 依赖面为零 ⇒ 覆盖率工具**不进仓库依赖**；实测输出记入人工验证记录即可。
- **前置依赖**：**B7F1**（调度内核 · 触发源体系 · 合并路径 · 原子性）· **B1F1**（`Command` 的类型）。
- **后续解锁**：**B12F1**（并发与错误传播 · 下游承接 **D-1**）→ **B10F1**（`interrupt` + `resume` ·
  下游承接 **D-2**）；**B7F3**（`invoke()` 对外 API）。

---

## 依据

- **立项书**：`harness/proposals/立项书.md` **§5.2**（**B9F1 行**：层 L2 · 里程碑 M1 · 依赖 B7F1 ·
  **880** 行 · 小目标「`Command` 跳转 + 状态更新同时生效」· 3 人日）· **§5.3**（**C16 / C6** 行）·
  **§6.3**（关键路径含 B9F1）· **§9.1**（门禁）。
- **提示词初稿**：`harness/features/B9F1_Command原语.md` **§1–§10**（目标 / 背景与上下文 /
  用户场景 P1–P3 / 功能需求 FR-001–FR-007 / 成功标准 SC-001–SC-004 / 验收判据 A1–A3 /
  关键实体与契约 / 边界 / 红线与质量门禁 / 交付物与后续）；导航文件 `harness/features/README.md:36`。
  ⚠️ **行号会随文件追加而漂移** ⇒ 本 spec 一律以**小节号**为准（行号仅供定位）。
- **契约权威**：`harness/reports/Q8-图运行时最小契约.md:258`（**C16** 逐字 · 标注「🟢 **通用语义**」·
  证据 `types.py:799`）· `:248`（**C6** 逐字「逐 key 应用 reducer；未知 key 报错」）· `:268`（**C26** 子图）。
- **上游源码参照**（**已核实** · `langgraph 1.2.11` · 行号本轮实际核对）：
  `langgraph/types.py:798-848`（`Command` 定义 · `goto` 的类型与语义说明在 `:813-818` ·
  `PARENT` 在 `:848`）· `langgraph/graph/state.py:1498-1504`（节点写出项：`mapper=_control_branch`
  + `static=_control_static`）· `:1525-1530`（分支通道 = `EphemeralValue` ⇒ 步末清 ⇒ `goto` 只对下一步有效）·
  `:1551-1558`（静态边的写出）· `:1749-1775`（`_control_branch` · `goto` → `branch:to:<目标>` 写 ·
  **`END` 特判** 在 `:1771-1774`）· `:1778-1789`（`_control_static`）·
  `langgraph/pregel/_io.py:56-78`（`map_command` · **父图缺失 ⇒ `InvalidUpdateError`** 在 `:58-59` ·
  `goto` 的类型校验在 `:65-73`）· `langgraph/pregel/_write.py:172-192`（`_assemble_writes`）·
  `langgraph/types.py:683-701`（`StateSnapshot` 的**七字段** · **`next` 的语义**在 `:688-689`
  「The name of the node to execute in each task for this step」）·
  `langgraph/pregel/main.py:1379-1390`（快照的 `next` = `tuple(t.name for t in next_tasks.values() ...)`）·
  `langgraph/prebuilt/tool_node.py:895-910`（上游把「多个命令」**归一**成「一条命令 + 拼接的 goto」）。
- **上游行为实测**（`langgraph 1.2.11` · 本轮在临时脚本上跑通 · 脚本**不进仓库**）：
  ① `Command(goto="c")` 与静态边 a→b 并存 ⇒ **b 与 c 都执行**（⇒ 裁定 3）；
  ② `Command(goto=END)` 与静态边 a→b 并存 ⇒ **b 仍执行**、`END` 不产生分支（⇒ 裁定 5）；
  ③ `Command(goto=Command.PARENT)` ⇒ 上游仅 **warning + 忽略**（`wrote to unknown channel
  branch:to:__parent__, ignoring it`）⇒ freegraph 取**显式失败**（⇒ 裁定 7）；
  ④ `Command(goto="nope")` ⇒ 上游 **warning + 忽略** ⇒ freegraph 取**显式失败**（⇒ 裁定 8）；
  ⑤ `Command(update={})` ⇒ **无写入**、节点照常执行、静态边照走（⇒ 裁定 10）；
  ⑥ `Command(goto=["b","c"])` ⇒ **两个目标都执行**（⇒ 裁定 9）；⑦ `Command(update=)` 与普通返回
  **同走归约器**（⇒ 裁定 4）；⑧ **「`goto` 的目标关心的通道没值」** ⇒ 目标**照跑**、入参按稀疏读
  （无值 key 不出现）、且**读得到源节点这次 `update` 的内容**（⇒ 裁定 17）；
  ⑨ **「跳到哪里去了」在上游被记在哪** ⇒ 记在**快照层**：`get_state_history()` 实测
  第 1 步 `next=('a',)`、**第 2 步 `next=('z',)`**（= `a` 的 `goto="z"` 的落点）；
  debug 流的 task 块里跳转痕迹是**通道名**（`payload.triggers = ('branch:to:a',)`）⇒
  上游**无**独立的「跳转记录」字段（⇒ 裁定 18）。
- **前置 feature 的规格与契约**：`specs/b7f1-superstep-loop/spec.md` **FR-002 / FR-003 / FR-005 /
  FR-007 / FR-008 / FR-013 / FR-032** · **裁定 3 / 26 / 27** ·
  `specs/b7f1-superstep-loop/contracts/superstep-contract.md` **§1 / §3.1 / §3.2 / §3.3 / §5.1 / §5.4 / §7**；
  `src/freegraph/contracts/types.py:32-83`（`Command` · `PARENT` · 构造期校验）；
  `src/freegraph/contracts/errors.py:35-63`（`InvalidUpdateError` · `invalid_keys`）。
- **仓库现状**：`src/freegraph/runtime/superstep.py`（调度内核 · 触发判定 / 任务准备 / 任务执行 /
  写入收集 / 写入合并五阶段）· `src/freegraph/runtime/__init__.py`（**20** 个导出符号）·
  `src/freegraph/graph.py:34-35`（`START` / `END` 的定义处 · 门面 · 跨层单元）·
  `harness/demo/graph_core.py:317-335`（**C16** 的验收用例：`Command(goto=END, update=...)`）。
- **宪法**（`.specify/memory/constitution.md`）：原则 **I**（零 LangSmith 依赖）· **II**（内核纯净）·
  **III**（验收契约优先）· **V**（人工验收是最终验收标准 · 五段式）· **VI**（规格驱动开发）·
  **VII**（职责边界与内核契约 · C1–C27 为唯一权威）· **VIII**（证据与术语纪律）· **IX**（依赖许可证
  与商标红线）· **X**（署名头 + 文档合规）· **v1.6.0**（质量门禁的分阶段落地与发起者追认 ——
  FR-019）· **v1.8.0**（跨 feature 承接的接线通则 —— 本 spec 抬头的四条承接条款 + 三条下游承接）
  · 「运行时环境基线」（typing 构件上限 3.11）· 「术语约定 · 参考」（`specs/<feature-id>-<short-name>/`）。

---

## 2026-12-03 B1F1 载体对齐（承接登记）

> B1F1 的载体变更已完成；本 feature 的运行期语义**不变**。

`Command.goto` 的缺省值已由 `None` 改为 **`()`**（B1F1 2026-12-03 · 撤销 Y-01）；
`Command()` 合法、无构造期校验；显式 `goto=None` 仍容忍。
运行期 `_parse_goto_targets` / `goto` 语义**不变**（B9F1 实现无需改动）。

---

## 2026-12-15 B9F1 `Command.PARENT` claim/delivery 兑现（增量 · W1 · 串行步 23）

> **Status**: 澄清完成 · 6 个决策点全部拍板（Q1 = A · Q2 = B · Q3 = A · Q4 = B · Q5 = B ·
> Q6 = A · 2026-12-15 · 发起者）· `/speckit.plan` 与 `/speckit.tasks` 已完成（2026-12-15 ·
> 增量任务 T047–T070 · 闸口 A11–A17）· **实现已完成并闭合（2026-12-15 · T047–T070 全部 24 项 ·
> 全量回归 3862 passed / 0 failed · acceptance 完整版 100/100 PASS · 差分覆盖率 100% ·
> T065 X-5 发起者追认已签署 ⇒ 可合入）**。
> **依据**：`COMPAT.md` B9F1 行（:42 ·「claim/delivery 语义与端到端验收仍归本步」· 不重复销账
> 纪律）· 串行步 23（:108）· 依赖边（:148 · B27F1 → B9F1 解锁）· `Command` 机读行（:164 语义段）·
> **B27F1 W1 指名承接**（`specs/b27f1-subgraph/tasks.md` W1 · Q1 = A 冻结裁定 ·
> `contracts/subgraph-runtime-contract.md` I-7 · FR-018/R-6 载体口径 · **MUST NOT 重造 ns 载体**）·
> **v1.0 圆满定义**（发起者：runtime 第一目标 · 不允许留给 v2 · 数据可导出、可被调用）。
> **本轮只改 spec**（`src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md` 未动 · 后续义务见 §10）。

### 0. 增量定位与编号纪律（clarify 轮写死）

- **定位**：B27F1（2026-12-15 · 步 22 ✅）已交付**载体**（`ParentCommand` 符号 · 契约层 49 → 50 ·
  子图语境冒泡 · `parent_frame_ns` · `runtime/_ns.py`）；**本增量兑现语义**（claim/delivery）
  并做端到端验收（**不重复销账**：B27F1 只销「载体」）。
- **编号续接（实测本 spec 现状后写死 · 订正提示词初值）**：
  - 本 spec 自身 FR 最大 = **FR-023**（提示词「FR 至 FR-032」系误记 —— FR-032 是 **B7F1** 的 FR ·
    见承接条款 H-2 引文）⇒ 增量 FR 自 **FR-024** 起续接（不跳号）；
  - 裁定续接 **27** ⇒ 本增量新增**裁定 28–33**；SC 续接 **SC-025** ⇒ 新增 **SC-026–SC-032**；
  - 偏离/差异编号 X 现最大 = **X-4** ⇒ 本增量新增 **X-5 / X-6 / X-7**（见 §7）。
- **上游锚点订正（2026-12-15 clarify 轮重核 · `langgraph 1.2.11`）**：
  - claim/delivery 母版 = **`langgraph/pregel/_retry.py:618-632`（sync）/ `:753-777`（async）**
    —— 提示词初值 `langgraph/_internal/_retry.py:618-631` **有误**（`_internal/_retry.py` 全文件
    仅 29 行 · 是废弃 shim · 无任何 ParentCommand 逻辑）；
  - 父 ns 计算 = `pregel/_retry.py:544-570`（`_checkpoint_ns_for_parent_command` · 剥数字段 →
    剥当前帧段 → 剥尾数字）；
  - raise 点 = `graph/state.py:1761-1762`（`_control_branch` 内 `if command.graph ==
    Command.PARENT: raise ParentCommand(command)`）；
  - `pregel/_io.py:56-59` = **图输入侧**母版：`map_command` 的
    `if cmd.graph == Command.PARENT: raise InvalidUpdateError("There is no parent graph")`
    （:58-59）—— **不是** `ParentCommand` 冒泡母版（根语境节点返回侧的冒泡 = §1 P10 ·
    归 B7F3 / B10F1 的输入路径锚点另计）。

### 1. 上游证据（2026-12-15 clarify 轮 · 源码重核 + 实跑双证 · `langgraph 1.2.11`）

> 探针脚本**不进仓库**（Assumptions「上游取证环境」同款纪律）；下表 = 本轮实测事实全集。

| # | 探针 | 上游实测行为 | 源码锚点（重核） |
|---|---|---|---|
| P1 | 子图节点 `Command(graph=PARENT, update=...)` | **投递父图通道**（父终态含子图 update · 按父图通道语义归约） | `pregel/_retry.py:618-632`（认领判据 `cmd.graph in (ns, recast(ns), task.name)` ⇒ `task.writers` 本地认领）· `graph/state.py:1761-1762`（raise） |
| P2 | `Command(graph=PARENT, goto="pn")` | 投递命令的 `goto` **作用于父图**（父节点 pn 被触发） | 同上（认领后命令经父图写入通道全语义生效） |
| P3 | 投递 update 含父图**未知 key** | **完全静默丢弃**（不抛错 · 开 WARNING 级日志复跑亦**零告警** · key 凭空消失） | 通用「未知通道」容错路径（对照 `pregel/_algo.py:311-313`） |
| P4 | stream（`updates` · `subgraphs=True`） | 投递产物出现在**父 ns 的 updates 信封**、键 = **父图载体节点名**（`ns=(), {'child': {...}}`）；子层 ns **无**该命令的 updates 事件 | — |
| P5 | checkpoint 归属 | 投递值写**父层 ns** 快照（root `values` 含投递值）；子层 ns 快照保持子图自身状态（**不含**投递值） | — |
| P6 | 多层嵌套（三层） | 孙子图 PARENT **只投直接父图**（spy 实证进入中层状态 · goto 亦作用于中层节点）；**无远程跳转**；⚠️ 怪癖：中层节点再投顶层时**穿透中层循环**（bubble-up 中断中层正常收官）⇒ 中层本地状态**不回传顶层** | `pregel/_retry.py:628-631`（逐层重写 + re-raise）· `pregel/_write.py:123-125`（注释自证「命中 ParentCommand 前发现的写入不持久化」） |
| P7 | 命令列表含 PARENT 命令 | ⚠️ 怪癖：**兄弟元素写入全部静默丢失**（PARENT 在前在后皆然 · 仅 PARENT 命令本身被投递） | `graph/state.py:1760-1762`（遇 PARENT 即 raise · 先前累积丢弃）· `_write.py:123` |
| P8 | `Command(goto=Send("__parent__",...))`（子图内） | `logger.warning`「**Ignoring unknown node name __parent__ in pending sends**」+ 忽略 · 图照常跑完 · 零投递 | `pregel/_algo.py:977-979` |
| P9 | 子图内 `goto="__parent__"` | `logger.warning`「Task … wrote to unknown channel `branch:to:__parent__`, ignoring it.」+ 忽略 · 图照常跑完 | `pregel/_algo.py:311-313` |
| P10 | **根图节点返回** `Command(graph=PARENT)` | `ParentCommand` **冒泡至调用方**（`args = (Command,)`） | `graph/state.py:1761-1762` + `pregel/_retry.py:628-631`（根语境无认领方 ⇒ re-raise 逃逸至调用方）· `errors.py:129-133`（`ParentCommand(GraphBubbleUp)` · `args: tuple[Command]`） |
| P11 | **根图输入侧** `invoke(Command(graph=PARENT))` | `InvalidUpdateError("There is no parent graph")` | `pregel/_io.py:58-59`（`map_command`） |
| P12 | 投递 × interrupt/resume | 投递在父图 interrupt **之前**完成、随父层 checkpoint 落盘；`Command(resume=...)` 流程不受影响、恢复后节点**读得到**投递值 | — |

### 2. 裁定（续接 27 · 全部发起者拍板 2026-12-15）

| # | 主题 | 选定 | 理由（摘要 · 全文见 Clarifications Session 2026-12-15） |
|---|---|---|---|
| **裁定 28** | 范围边界（Q1） | **A · 单跳投递全链**：claim/delivery 主体 + stream 父 ns 信封 + checkpoint 父层归属 + 命令列表共存 + resume 交互判定一次做完；**多层嵌套 = 单跳逐层合成**（只投直接父图 · MUST NOT 远程跳转） | 悬空配套面 = 死账；四配套面已全部上游实测钉死；远程跳转上游无对位物（违 H-1） |
| **裁定 29** | 根图语境判词（Q2 · **破已签冻结面**） | **B · 对齐上游冒泡**：节点返回 `Command(graph=PARENT)` **一律抬 `ParentCommand`**（根/子分支统一 · V-14 根图分支退役）；有父帧 ⇒ 认领投递；无父帧 ⇒ **冒泡至调用方** | 发起者论据：① `NotImplementedError` 在子图已交付后是假信号；② v1.0 圆满定义第③点「可调用的钩子」⇒ 用户应用 = 调用方。不 catch 的用户照样显式失败（⊂ `FreegraphError`）⇒「显式失败优于静默」不破；判词从「类型不同、语义等价」升级为「**同类对齐**」（只换不放宽） |
| **裁定 30** | `Send` / `goto` 的 `__parent__`（Q3） | **A · 保持两条显式失败**（V-19 + V-14-goto 判词**一字不改** · 负向判据零翻转） | 上游两条忽略均为通用容错副产品（怪癖非设计）；照抄 = 静默丢失入内核；裁定 8 / US3 / D-13b 三条已签同族判词优先（原则 XI 例外通道 = 判据只可更严） |
| **裁定 31** | 投递未知 key（Q4） | **B · 更严口径**：父图 schema 未知 key ⇒ `InvalidUpdateError`（含 `invalid_keys`）+ 登记 STRICTER（X-6）；图内路径（H-2）逐字不动 | 发起者：「否则用户以为程序跑着跑着卡住了，数据被卡没了」；与 Q3 同哲学、与 C6/H-2 同族 |
| **裁定 32** | 命令列表兄弟处置（Q5） | **B · 各自生效**：兄弟照常图内写入 + PARENT 投递；登记 DIFF（X-7 · 上游 = 丢弃） | 裁定 15「列表按序依次生效」的自然延伸；零静默丢失；照抄会与裁定 15 自相矛盾 |
| **裁定 33** | 验收深度（发起者原 Q5 · 项目管理面 · 直接采纳推荐） | **三层**：① D-13 升级**值对拍**（缺席即 skip · 假 SAME == 0）② 回归恒绿 ③ 冻结面审计 | 投递是运行期行为 · 源码参照不足以定值语义（B7F3 Q5 同款论证） |

### 3. 增量功能需求（FR-024 起续接 · 全部可测试）

- **FR-024（claim/delivery 主体 · 单跳投递）**：子图语境节点返回
  `Command(graph=Command.PARENT, update=...)` ⇒ 其 `update` MUST 投递**直接父图**的通道
  （按**父图通道语义**归约：有归约器走归约器 · 无则覆盖）；投递命令的 `goto` MUST 作用于
  **父图**（父图节点被触发 · 与图内 `goto` 同款「下一轮」口径）；多层嵌套 MUST 为**单跳逐层
  合成**（孙子图 PARENT 只投直接父图 · MUST NOT 远程跳转 —— H-1 同款纪律）。
  ⚠️ **载体零重造（W1 红线）**：MUST 复用 B27F1 已交付的 `ParentCommand`（L1 · 契约层第 50
  符号）/ `parent_frame_ns` / `runtime/_ns.py` 装配式 ⇒ 结构断言：**零新增 ns 装配路径**。
  上游锚点：`pregel/_retry.py:618-632` / `:753-777` · `graph/state.py:1761-1762` ·
  `_retry.py:544-570`（`langgraph 1.2.11` · 2026-12-15 重核）。
- **FR-025（stream 信封 · v1.0 圆满定义②数据面）**：投递产物 MUST 出现在**父 ns** 的
  updates 信封 · 键 = **父图载体节点名**；子层 ns MUST NOT 因该命令产生 updates 事件
  （上游实测 P4）。此信封 = 第三方平台（如 LangFuse）消费父子协同的**唯一窗口** ⇒
  MUST 可被事件流导出链（B8F2 v2 信封 / B34F1 SDK）原样消费。
- **FR-026（checkpoint 归属）**：投递值 MUST 写入**父层 ns** 的 checkpoint；子层 ns 的
  checkpoint MUST 保持子图自身状态、MUST NOT 含投递值（上游实测 P5）。ns 维度 = B27F1
  已交付的 `(thread_id, ns)` 键（**复用零重造**）。
- **FR-027（resume 交互判定 · D-2 边界不越界）**：投递 MUST 在父图 interrupt **之前**完成并
  随父层 checkpoint 落盘；恢复流程不受影响（恢复后被触发的节点 MUST 读得到投递值 · 上游实测
  P12）；`Command.resume` 槽位本身的语义 MUST 仍归 **B10F1**（本增量 MUST NOT 改写 ·
  下游承接 D-2 边界复核注记落 `specs/b10f1-interrupt-resume/spec.md`）。
- **FR-028（命令列表共存 · 裁定 32）**：命令列表中含 PARENT 命令 ⇒ PARENT 命令 MUST 兑现
  投递（FR-024）· 兄弟命令（普通 update / goto / dict）MUST **照常生效**（图内写入路径 ·
  裁定 15 延伸）；MUST NOT 照抄上游「兄弟丢弃」怪癖（DIFF 登记 X-7 · 值对拍该场景按已登记
  分叉判词处理）。
  ⚠️ **「生效」的可观察判据**（2026-12-15 补充拍板 Q6 = A · 残留点①闭合）：兄弟写入 MUST 在
  **本轮照常合并进子图状态**（子图层 checkpoint / `get_state(ns=...)` 可观察）；`ParentCommand`
  的抬升是**控制流信号、不是错误轮** ⇒ FR-012 原子性**不适用于本组合**（限定注记见 FR-012）；
  随后子图执行 MUST 按 **bubble-up 中断**（与上游 P6 机制同形 · MUST NOT 发明「子图跑完再
  投递」的新时序）⇒ 兄弟写入 MUST NOT 被期待回传父图终态；PARENT 投递照常完成。
  `goto` 兄弟 = 照常登记（图内判据同款）· 其是否触发由子图收敛决定（子图已中断 · 无特判）。
- **FR-029（投递键过滤 · 跨图更严 · 裁定 31）**：投递 `update` 含**父图 schema 不存在**的
  key ⇒ MUST 抛 **`InvalidUpdateError`**（`invalid_keys` 列出全部未知 key · 与图内 C6 同型）；
  MUST NOT 静默丢弃（上游 = 完全静默 · STRICTER 登记 X-6）；**图内路径（H-2 / FR-004）
  逐字不动**（本条只约束跨图投递路径）。
- **FR-030（根图语境冒泡 · 裁定 29 · 破冻结面）**：节点返回 `Command(graph=Command.PARENT)`
  MUST **一律抬 `ParentCommand`**（根图/子图语境分支统一 · 现 `superstep.py` 根语境 V-14
  `NotImplementedError` 分支**退役**）；**有父帧** ⇒ 运行期认领投递（FR-024）；**无父帧**
  （根语境）⇒ MUST **冒泡至调用方**（`args[0]` = 原 `Command` · 上游 P10 对位）；调用方未
  catch ⇒ `invoke` MUST 显式失败（`ParentCommand` ⊂ `FreegraphError` · 「显式失败优于静默」
  保持）。⚠️ **破冻结面程序**：X-5 登记 + 既有断言翻转清单（**沙箱实测列全** · 至少含
  `tests/facade/test_b27f1_send_parent.py::test_root_command_parent_verdict_not_flipped`）+
  追认文字落 `harness/verification/B9F1/manual-verification.md`（tasks 登记**阻断合入**项）+
  `COMPAT.md` :164 段① 措辞替换（拆分而不删）。⚠️ 图输入侧 `invoke(Command(PARENT))` 归
  **B7F3 / B10F1**（上游对位 `InvalidUpdateError("There is no parent graph")` ·
  `pregel/_io.py:58-59` · P11）⇒ 本 feature MUST NOT 越界。
- **FR-031（`Send` / `goto` 的 `__parent__` 判词保持 · 裁定 30）**：子图语境
  `Send(node="__parent__")` ⇒ V-19 显式失败**一字不改**；`goto="__parent__"` ⇒ V-14-goto
  显式失败**一字不改**；`__parent__` 保留名构造期 `ValueError` 不变 ⇒ 相关负向判据与测试
  **逐字不动**（零翻转）。B27F1 已撤的「子图语境 V-20 blanket 拒绝」MUST NOT 回退。
- **FR-032（零依赖红线）**：投递路径（claim/delivery 接线全部代码）MUST **零第三方 import**
  · `dependencies = []` 不变 · 零出站、零环境变量（FR-014 同款 · 门禁照旧）。
- **FR-033（既有冻结面零破）**：图内 `goto` / `update` / `resume` 判据**逐字不变**；
  承接条款 **H-1…H-4 不破**（`goto` 仍落边触发源空间 · 图内写入路径不动 · 入参/调度口径照写 ·
  L1 `Command` 类型面不动）；契约层 `__all__` **恒 50**（`ParentCommand` 已就位 ⇒ **零新增**
  L1 符号）· 门面 **11** / runtime **32** 不变 · 门禁 **G1–G30** 编号与判据不变（FR-023 同款）。
- **FR-034（验收三层 · 裁定 33）**：① **D-13 升级为值对拍**——同一「子图节点返回
  `Command(PARENT)`」图在 freegraph / 上游（`langgraph 1.2.11` · 缺席即 skip）各跑一遍 ⇒
  父终态 / stream 信封 / checkpoint 归属**逐项值对拍** · 判词三态 · **假 SAME == 0**；
  ② **回归恒绿**——既有 goto/update/命令列表/resume 判据逐字不变 + 负向守卫按裁定 29/30
  处置（裁定 30 面零翻转 · 裁定 29 面按翻转清单）+ 零依赖门禁；③ **冻结面审计**——ns 载体
  零重造（结构断言）· V-14/V-19/V-20 判词处置逐条列明 · 契约层 50 恒定。
- **FR-035（v1.0 完整性审计）**：本 spec MUST NOT 把任何 runtime 缺口写成「留给 v2 / 平台化
  再说」；每条缺口 MUST 给 **v1 owner**（本 feature / B10F1 / B30F1 / B25F1 / 登记生效条件的
  后续增量）——审计表见 §8。
- **FR-036（回溯修订义务 · 承接义务三条已登记）**：① **既有冻结断言扫描清单** MUST 沙箱实测
  补全（MUST NOT 只凭推理 · 宪法 v1.11.0）——扫描面至少含 `test_b27f1_send_parent.py` /
  freeze guards / 计数断言 / 三个 acceptance 脚本；② **`harness/verification/B9F1/acceptance.py`
  + `manual-verification.md` 同批同步**（新闸口/断言 + 覆盖率基线处置）；③ 引用公开面按
  **现行口径**重读（门面 **11** / 契约层 **50** / runtime **32** / COMPAT 机读段 **57** 行 ·
  差分基线 3835 passed / 17 skipped）。清单见 §10。

### 4. 增量成功标准（SC-026 起续接）

- **SC-026（投递生效 · 值对拍）**：子图节点 `Command(graph=PARENT, update=...)` 的用例中，
  「父终态与上游值对拍逐项相等」的比率 == **100%**；「投递未生效（父终态缺投递值）」的现象
  出现次数 == **0**；投递命令 `goto` 作用于父图（父节点被执行）的比率 == **100%**；
  多层嵌套「只投直接父图」（远程跳出现象 == **0** · 逐层合成逐跳相等）的比率 == **100%**。
- **SC-027（配套面三件）**：stream 信封断言（父 ns · 键 = 载体节点名 · 子层无该命令 updates
  事件）成立率 == **100%**；checkpoint 归属断言（投递值在父层 ns 快照 · 子层 ns 快照不含）
  成立率 == **100%**；resume 交互断言（恢复后节点读得到投递值 · resume 流程无扰动）成立率
  == **100%**。
- **SC-028（跨图未知 key 更严）**：投递 `update` 含父图未知 key ⇒ 抛 `InvalidUpdateError`
  且 `invalid_keys` 与实际未知集合一致的比率 == **100%**；「静默丢弃」的出现次数 == **0**；
  图内路径未知 key 判据（SC-004）逐字不变恒绿。
- **SC-029（列表兄弟各自生效）**：命令列表含 PARENT 命令时，兄弟命令写入照常生效的比率 ==
  **100%**；「兄弟静默丢失」的出现次数 == **0**；PARENT 命令投递兑现的比率 == **100%**。
  ⚠️ **判据（2026-12-15 · Q6 = A 写死）**：「生效」= 兄弟写入在**子图层 checkpoint / 子图状态
  可观察**（`get_state(ns=...)` 可查）；「子图被 bubble-up 中断」与「兄弟写入可观察」两条
  **同时成立**的比率 == **100%**；「子图跑完才投递」的新时序出现次数 == **0**；「兄弟写入
  未合并（静默丢失）」的出现次数 == **0**。
- **SC-030（根图冒泡）**：根语境节点返回 `Command(graph=PARENT)` ⇒ 抛 `ParentCommand`
  （`args[0]` = 原 `Command`）的比率 == **100%**；根语境出现 `NotImplementedError` 的次数
  == **0**（裁定 29 翻转后）；调用方未 catch 时 `invoke` 显式失败的比率 == **100%**；
  翻转清单内断言全部按清单处置（清单外翻转 == **0**）。
- **SC-031（负向守卫零翻转 · 裁定 30 面）**：`Send("__parent__")` / `goto="__parent__"` /
  `__parent__` 保留名三面既有判据与测试**逐字不动**（扫描 diff == **0**）；显式失败率
  （V-19 / V-14-goto / 构造期 `ValueError`）各 == **100%**。
- **SC-032（载体零重造 + 零依赖 + 计数恒定）**：新增 ns 装配路径数 == **0**（结构断言：
  复用 `ParentCommand` / `parent_frame_ns` / `_ns.py`）；投递路径第三方 import 数 == **0**；
  契约层 `__all__` == **50** · 门面 == **11** · runtime == **32** · 门禁编号 == **30** 且连续。

### 5. 增量追溯表（FR ↔ SC · 续接）

| FR | 主题 | 对应 SC | 主要判据 |
|---|---|---|---|
| FR-024 | claim/delivery 主体 · 单跳投递 · 载体零重造 | SC-026 / SC-032 | 父终态值对拍 · 零新增 ns 装配路径 |
| FR-025 | stream 父 ns 信封 | SC-027 | 信封三断言 |
| FR-026 | checkpoint 父层归属 | SC-027 | 归属两断言 |
| FR-027 | resume 交互判定（D-2 边界） | SC-027 | 恢复后读到投递值 |
| FR-028 | 命令列表兄弟各自生效 | SC-029 | 兄弟生效 + 零丢失 |
| FR-029 | 跨图未知 key 更严 | SC-028 | `InvalidUpdateError` + 零静默 |
| FR-030 | 根图语境冒泡（破冻结面） | SC-030 | `ParentCommand` 冒泡 + 翻转清单 |
| FR-031 | Send / goto `__parent__` 判词保持 | SC-031 | 负向判据零翻转 |
| FR-032 | 零依赖红线 | SC-032 | 第三方 import == 0 |
| FR-033 | 既有冻结面零破 | SC-032 | 计数恒定 · H-1…H-4 不破 |
| FR-034 | 验收三层 · D-13 值对拍 | SC-026 / SC-027 | 假 SAME == 0 |
| FR-035 | v1.0 完整性审计 | （审计表 §8） | 零「留给 v2」项 |
| FR-036 | 回溯修订义务三条 | （义务表 §10） | 清单落盘率 == 100% |

> **总计数（本增量后）**：**FR 36 条**（FR-001…FR-036 连续）· **SC 32 条**
> （SC-001…SC-032 连续）· **裁定 33 条**（1…33 连续）· 双向覆盖无空缺。

### 6. 三条 PARENT 系失败信号处置总表（写死）

| 输入形态 | 上游（实测） | freegraph（本增量后） | 处置 |
|---|---|---|---|
| 节点返回 `Command(graph=PARENT)` · **子图语境** | 投递父图（P1/P2） | **投递直接父图**（FR-024 · 认领判据对位 `pregel/_retry.py:622`） | 语义兑现 |
| 节点返回 `Command(graph=PARENT)` · **根语境** | `ParentCommand` 冒泡至调用方（P10） | **同型冒泡**（FR-030 · 裁定 29 · X-5 破冻结面登记） | 对齐（判词替换） |
| `Command(goto=Send("__parent__",...))` | warning + 忽略（P8 · `_algo.py:977-979`） | **V-19 显式失败**（FR-031 · 裁定 30 · D-13b 保持） | STRICTER 保持 |
| `goto="__parent__"`（字符串） | warning + 忽略（P9 · `_algo.py:311-313`） | **V-14-goto 显式失败**（FR-031 · 裁定 30 · COMPAT :164 段③ 保持） | STRICTER 保持 |
| `__parent__` 作为用户节点名 | —（上游无保留名概念） | **构造期 `ValueError`**（保留名 · 不变） | 不变 |
| 图输入侧 `invoke(Command(graph=PARENT))` | `InvalidUpdateError("There is no parent graph")`（P11 · `_io.py:58-59`） | 归 **B7F3 / B10F1**（本 feature MUST NOT 越界 · 锚点已登记） | 边界注记 |

### 7. 怪癖 / 差异登记（X 编号续接 X-4）

| # | 类型 | 内容 | 处置 |
|---|---|---|---|
| **X-5** | **破冻结面（裁定 29）** | 根语境 `Command(graph=PARENT)` 判词从 V-14 `NotImplementedError` 替换为 `ParentCommand` 冒泡（原签「异常类型不同、语义等价（都失败）」升级为「同类对齐」） | 发起者拍板 2026-12-15 · 翻转清单沙箱实测 · 追认落 manual-verification · COMPAT :164 段① 措辞替换（拆分而不删） |
| **X-6** | **STRICTER（裁定 31）** | 跨图投递未知 key：freegraph `InvalidUpdateError` vs 上游完全静默（P3 · 零信号） | 登记差异 · 图内路径不动 · 值对拍该场景按已登记分叉判词 |
| **X-7** | **DIFF（裁定 32）** | 命令列表含 PARENT：freegraph 兄弟各自生效 vs 上游兄弟静默丢弃（P7 · `_write.py:123` 自证） | 登记差异 · 裁定 15 延伸 · 值对拍按已登记分叉判词 |
| （登记 · 不占 X） | **机制怪癖对位** | 多层嵌套：中层节点向顶层投递时 bubble-up 穿透中层循环 ⇒ 中层本地状态不回传顶层（P6） | freegraph 实现若因 bubble-up 机制**自然得出同形** ⇒ 值对拍 SAME；若形状分叉 ⇒ 增量内登记并给 owner（**本 feature**）· MUST NOT 顺手「修」成与上游不同且未登记的形状 |

### 8. v1.0 完整性审计（零「留给 v2」项）

| runtime 能力 | 状态 / owner |
|---|---|
| `Command.PARENT` claim/delivery 主体 + 配套面（stream / checkpoint / 列表 / resume 交互） | **本 feature**（步 23 · FR-024…FR-029） |
| 根图语境 `ParentCommand` 冒泡（可被调用面） | **本 feature**（FR-030 · 裁定 29） |
| 多中断 `resume` map（by id） | **B10F1**（步 24 · W2 · 复用 ns 机制 · D-2 边界注记同批落） |
| `xray` 渲染消费 PARENT 数据 | **B22F1**（步 25 · W3 · 无直接耦合 · 核对） |
| async 子图变体镜像（投递路径的 async 面） | **B30F1**（步 29 · W4 · 本步同步面为母版） |
| 最终验收覆盖子图 + PARENT 端到端 | **B25F1**（步 30 · W5） |
| v3 `.subgraphs` 投影 | **B8F2 后续增量**（B27F1 Q7 = A 裁定保持 · 本增量不承接、不重开） |
| 图输入侧 `Command`（`invoke(Command(...))` 全形态） | **B7F3 / B10F1**（P11 锚点已登记） |

⇒ **无任何项写「留给 v2」**（v2 已取消 · 2026-11-26）；治理机制（原则 XI 版本重核实 / 原则 XII
最优设计 / COMPAT 维护规则）已在 · 照章执行。

### 9. 历史判词处置清单（拆分而不删 · 本轮已在正文就地标注）

| 旧口径位置 | 处置 |
|---|---|
| **US3**「`Command.PARENT` 被识别但不越界」（v1 无子图时代） | **标注历史**（判词对 `goto` 路径仍有效 · 子图语境投递语义由本增量替代 · 已就地加注） |
| Session 2026-11-11 **Q2 裁定**（:63-77 ·「子图属 v2 能力」理由） | **理由注记更新**（理由失效：子图已有 + 根语境判词被裁定 29 替换 · 判词演进链已就地加注） |
| **FR-005**（v1 无子图行为可判定 · 「跨层传播属 v2」） | **增量替代注记**（`goto` 路径判词保持 · `graph=` 槽位由裁定 28–31 接管） |
| **FR-007 P4 注记①②**（根图 V-14 / 子图能力缺口） | **注记更新**（① 被裁定 29 替换 · ② 由本增量兑现 · 已就地加注） |
| spec **:139-140**「freegraph 无 `graph=` 字段」 | **P3 前历史口径注记**（P3 已对齐四语义槽 · COMPAT :164） |
| **裁定 7**（`Command.PARENT` v1 行为 = 显式失败） | **注记**：其「`graph=` 槽位」部分被裁定 29/31 接管；`goto` 路径部分由裁定 30 保持 |
| **Edge Cases**「命令列表里含 `Command.PARENT` ⇒ 同款 `NotImplementedError`」 | **增量替代**（子图语境 = 投递 + 兄弟各自生效 · FR-028 · 已就地加注） |
| **Out of Scope**「子图与 `Command.PARENT` 跨层传播属 v2（C26）」 | **历史注记**（v2 已取消 · 本子图 + 本增量兑现） |
| **FR-022**（「子图与 `Command.PARENT` 跨层传播（C26 · v2）」不越界清单） | **注记**：该项已被本增量承接 · 其余不越界项不变 |
| **Key Entities**「`Command.PARENT`：v1 无子图 ⇒ 显式失败」 | **注记**（`goto` 路径保持 · `graph=` 槽位语义见增量节） |

### 10. 回溯修订义务表（登记给 plan / tasks · 本轮不动）

| 文件 | 义务 |
|---|---|
| `specs/b9f1-command-primitive/spec.md` | **本轮落点**（已完成） |
| `COMPAT.md` | B9F1 行 :42 状态销账（「claim/delivery 已兑现」· 不重复销账纪律）· 串行步 23 :108 · `Command` 机读行 :164 段①（X-5 措辞替换 · 拆分而不删）/ 段②（兑现措辞）· 功能域 C 行 |
| `specs/b27f1-subgraph/` | **W1 状态回填**（spec 承接节 + tasks W1 注记「语义已兑现」） |
| `specs/b10f1-interrupt-resume/spec.md` | **D-2 边界复核注记**（投递 × resume 交互归属写死：投递语义归 B9F1 已兑现 · resume 语义仍归 B10F1） |
| `harness/verification/B9F1/acceptance.py` + `manual-verification.md` | **同批同步（承接义务 ②）**：新闸口/断言（值对拍 D-13 升级版）+ 覆盖率基线处置 + X-5 追认文字（**阻断合入**） |
| `harness/features/README.md` + 下游提示词初稿 | B9F1 行状态 + **B10F1 W2 / B22F1 W3 / B30F1 W4 / B25F1 W5** 承接注记（只接线 · 逐条最小改动） |
| `src/freegraph/runtime/`（`superstep.py` / `_fanout.py` / `_ns.py` 等） | claim/delivery 接线落点（**登记给 tasks · 本轮不动** · W1 红线：复用 `_ns.py` 装配式零重造） |
| `tests/` | 投递行为单测 + 上游实跑对照（D-13 值对拍）+ **既有冻结断言扫描清单**（承接义务 ① · **沙箱实测补全 · MUST NOT 只凭推理** · 扫描面至少：`test_b27f1_send_parent.py` / freeze guards / 计数断言 / 三个 acceptance 脚本 · 预期翻转项 = X-5 面 · 零翻转项 = 裁定 30 面） |
| `plan.md` / `tasks.md`（本 feature） | 增量任务化（FR-024…FR-036 / SC-026…SC-032 / 裁定 28–33 落任务 + X-5 追认任务阻断合入） |
