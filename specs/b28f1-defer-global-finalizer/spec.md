# Feature Specification: B28F1 · `defer` 全局 finalizer（`defer=True` 兑现 · 去告警）

**Feature Branch**: `b28f1-defer-global-finalizer`（无 before_specify 钩子 · `.specify/extensions.yml` 未注册 ⇒ 未创建分支）

**Created**: 2026-12-12

**Status**: Accepted（人工验收通过 2026-12-12 · 一键验收 6/6 PASS · 全量回归 3364 passed 零回退）

**Input**: User description: "B28F1 · `defer` 全局 finalizer —— 兑现 `add_node(..., defer=True)` 的端到端语义（全局静默门 / join 通道 defer 变体 / Send 直触发例外 / `finished` 位语义消费与双后端承接核验 / 去告警 / metadata 保持），COMPAT 串行步 16 · v1 圆满清单"

## Clarifications

### Session 2026-12-12

按收窄纪律（宪法原则 XI：**先自查上游 ⇒ 上游有答案 ⇒ 照抄 ⇒ 不许问**），本轮对上游
`langgraph` 1.2.11（`.venv` 实装）直接执行 11 项实测探针，spec 预登记的 5 个决策点
**全部由上游实测裁决** ⇒ **本轮零提问**。探针结论已集成入 Edge Cases / Upstream Parity /
差分场景组 / FR 条目；探针场景将在 plan/tasks 轮固化为 `tests/differential/` 的
`test_b28f1_*` 差分用例（CI 真跑 · 上游缺席即 skip）。

| 探针 | 场景 | 上游实测结论（langgraph 1.2.11 · 2026-12-12） |
|---|---|---|
| E1 | defer 节点的入边通道从未被写入（条件边未选中其源） | d **永不执行且不报错** |
| E2 | `Send` 直触发 defer 节点（无其他分支） | 照常执行 |
| E3 | 部分分支未选中 + 独立边 + defer | d 恰好执行一次 |
| E4 | `Send` + 普通边同时指向同一 defer 节点 | d 执行 **2 次**（各触发源独立计数 ⇒「恰好一次」仅约束静默门触发） |
| E5 | `recursion_limit` 计数 | defer 轮次计入 superstep（START→a→d 需 limit=3；limit≤2 抛 `GraphRecursionError`） |
| E6 | interrupt / resume | resume 后 defer 节点正常执行 |
| E7 | streaming（updates 档） | defer 节点产生独立 update 事件 |
| E8 | 同一 defer 节点多条独立入边 | 执行 **1 次**（非逐 superstep 多次） |
| E9 | 列表形边 + `defer=True` 同施于同一目标 | 执行 1 次（屏障语义生效 · defer 不叠加重复触发） |
| E10 | `Command(goto=<defer节点>)` | ~~与 `Send` 同款**直触发**（执行 1 次 · 不被静默门推迟）~~ ⚠️ **2026-12-12 plan 轮判别探针 P3 订正**：goto **被静默门推迟**——拓扑「START→r(goto d) + START→b1→b2」实测事件序 `[b1, r, b2, d]`（d 在全部常规分支完成后才执行）；上游机制 = goto 经 `_control_branch` 写入 branch 通道（`state.py:1497-1505`）⇒ defer 目标 = `LastValueAfterFinish` ⇒ 静默后才可用。**执行 1 次**的结论不变；「直触发」的时序解读作废 |
| E11 | time-travel 回放（从「a 已跑、d 未跑」的 checkpoint 续跑） | 回放中 defer 节点正确执行一次 |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - defer 节点在全图静默时执行一次（Priority: P1）

作为用户，我给一个节点加 `defer=True`（典型：fan-out → 多个分支 → 汇总 defer 节点），
期望它像上游 LangGraph 一样：无论 fan-out 选中全部还是部分分支，都在所有被选中分支完成后、
全图无 pending task 时**恰好执行一次**（输入 = 其入边通道收到的最后值；消费后清除），
且不再收到「运行期语义不兑现」的告警。

**Why this priority**: 这是 `defer=True` 的正主语义与 COMPAT 步 16 小目标本体
（「兑现 `defer=True`（去掉告警）」）；立项书 §4.6 已裁定「接受 + 告警 + 不兑现」
是三者中最差状态，不可长期存续；发起者 v1.0 定义①要求 v1 对齐上游全部 runtime 能力。

**Independent Test**: 与上游同款 defer 图（fan → a/b 独立边 → defer 节点）双跑对比
——执行序列 / 次数 / 最终状态逐项一致；即可独立交付与验收（MVP 切片）。

**Acceptance Scenarios**:

1. **Given** fan-out 图（fan → a、b 独立边 → defer 节点 d）与 checkpointer 缺省，
   **When** invoke 运行且全部分支完成，**Then** d 恰好执行一次，执行时点在全图无 pending task 之后，
   输入为入边通道最后值，消费后通道值清除，且与上游同场景对跑逐项一致（差异 == 0）。
2. **Given** fan-out 只选中部分分支（条件边只走 b），**When** 运行完成，
   **Then** d 仍恰好执行一次（无论选中全部还是部分分支）。
3. **Given** defer 节点 d 与 `add_node(..., defer=True)`，**When** 构建图，
   **Then** 零告警（`warnings.catch_warnings` 捕获数 == 0）。

---

### User Story 2 - defer ≠ 列表屏障的语义区分（Priority: P1）

作为用户，我 MUST 能区分两种「等待」：`add_edge(["a","b"], "d")` = 列出的源**全跑**才执行
（某个没跑 ⇒ d **永不执行**且不报错）；`defer=True` = **全图静默**才执行（部分分支未选中
⇒ d **仍执行**）。两种写法的差异与上游文档判词逐字一致。

**Why this priority**: 立项书 §4.6 点名的语义区分是本 feature 的判词基础；
若混淆两者，兑现即错误兑现。

**Independent Test**: 同图两种写法对比（条件边只选部分分支）——屏障节点不执行、
defer 节点执行一次；与上游双跑判词一致。

**Acceptance Scenarios**:

1. **Given** 条件边只选中分支 b（a 未运行），**When** 分别以列表边 `add_edge(["a","b"],"d")`
   与 `defer=True` 两种写法构建同图并运行，**Then** 前者 d 永不执行且不报错；后者 d 恰好执行一次；
   两种结果与上游对应场景逐字一致。

---

### User Story 3 - Send 直触发例外（Priority: P1）

作为用户，我对 defer 节点发 `Send(d, ...)`，它**仍被单独触发**（上游文档锚点
`use-graph-api.md:1418` 逐字「A `Send` addressed to the node still invokes it separately」）
——全局静默门不拦截 Send 触发。

**Why this priority**: 上游文档五条语义之一；漏掉则 defer 兑现不完整且与上游行为分叉。

**Independent Test**: Send(d) 场景双跑对比（触发与否 / 次数 / 时序与上游一致）。

**Acceptance Scenarios**:

1. **Given** defer 节点 d，**When** 经 `Send(d, ...)` 定向触发运行，**Then** d 被单独触发，
   触发次数与时序与上游同场景一致（差异 == 0）；精确时序已由上游实测钉死
   （2026-12-12 · 探针 E2/E4/E10 · 见 Clarifications 节）。

---

### User Story 4 - 去告警 + metadata 保持（Priority: P1）

作为用户，`add_node(..., defer=True)` 兑现后**不再发告警**；
`get_graph()` 的 `metadata["defer"]` 标记保持（mermaid 渲染 defer 标记已覆盖）。

**Why this priority**: 「不兑现才告警」；兑现后告警即误导。metadata 是 L1 结构图渲染面
（行业定位 §2.1），已交付、须回归守卫。

**Independent Test**: `warnings.catch_warnings` 断言零告警 + `get_graph()` metadata 断言
+ mermaid 渲染回归。

**Acceptance Scenarios**:

1. **Given** `add_node(..., defer=True)`，**When** 构建图，**Then** 零告警。
2. **Given** 含 defer 节点的图，**When** `get_graph()`，**Then** 该节点 `metadata["defer"]` 为 True，
   mermaid 渲染含 defer 标记（回归守卫）。

---

### User Story 5 - 多源汇合 + defer 目标（join 通道）（Priority: P2）

作为用户，多条边汇合到一个 defer 节点时，join 屏障应为 `NamedBarrierValueAfterFinish`
（上游 `graph/state.py:1561-1568` 同款）；非 defer 目标保持 `NamedBarrierValue` 不变。
可用性语义（全源 vs 任一源）以上游实测为准。

**Why this priority**: 多源汇合是 defer 的常见拓扑；join 通道选错会静默改变可用性语义。

**Independent Test**: 多源汇合 defer 图与上游双跑对比。

**Acceptance Scenarios**:

1. **Given** 两条边汇入 defer 节点 d，**When** 运行，**Then** d 的执行时机与输入值和上游一致；
   join 通道为 `NamedBarrierValueAfterFinish(str, set(starts))`；非 defer 目标不受影响。
   （**版本门等价口径** · 2026-12-12 plan 轮：join 屏障由「触发层屏障组（组内全）∧ 全图
   静默」承接 ≡ `NamedBarrierValueAfterFinish` 语义 · 载体类运行期不实例化 · 等价映射见
   `contracts/defer-gate-contract.md` §3 / research R-7；差分判词 D-04 按行为面判定。）

---

### User Story 6 - defer × checkpoint / resume（`finished` 位承接核验）（Priority: P2）

作为用户，带 defer 节点 + checkpointer 的运行中断后恢复，defer 节点行为正确：
`(value, finished)` 载荷在 MemorySaver / SqliteSaver 双后端透明存取、往返相等
（B14F1 / B15F1 承接核验 · 立项时核对）。

**Why this priority**: 前置步 9/10 已交付存取侧，本 feature 负责语义消费与承接核验；
核验发现缺口 ⇒ 补齐 = 已登记增量。

**Independent Test**: 双后端 defer + interrupt/resume 场景；`(value, finished)` 往返相等断言。

**Acceptance Scenarios**:

1. **Given** MemorySaver 后端 + 含 defer 节点的图，**When** interrupt 后 resume，
   **Then** defer 节点行为正确且 `finished` 位往返相等。
2. **Given** SqliteSaver 后端同款场景，**When** 运行与恢复，**Then** 结果与 MemorySaver 侧一致。

---

### User Story 7 - defer × 边缘语义（interrupt / time-travel / recursion_limit / streaming）（Priority: P2）

作为用户，defer 与中断 / 回放 / 递归上限 / 流式事件交互时行为与上游一致；
上游无定义处**显式登记**，MUST NOT 静默择一。

**Why this priority**: 边缘交互是风险最高的区域（提示词 §10 风险①），但主语义
（US1–US4）不依赖它 ⇒ 可独立交付。

**Independent Test**: 逐场景与上游双跑对比，或上游无定义处显式登记（静默择一 == 0）。

**Acceptance Scenarios**:

1. **Given** defer 节点 + interrupt，**When** 中断并恢复，**Then** defer 节点执行行为与上游一致。
2. **Given** defer 节点 + time-travel 回放，**When** 回放到 defer 节点所在 checkpoint，
   **Then** 回放中 defer 节点行为与上游一致。
3. **Given** `recursion_limit` 收紧至 defer 轮次附近，**When** 运行，**Then** defer 轮次计数
   与上游一致。
4. **Given** `stream(mode=...)` 各档（tasks/values 等），**When** 运行含 defer 节点的图，
   **Then** defer 节点在事件流中的可见性与上游一致。

---

### Edge Cases

- fan-out 只选中部分分支时 defer 节点是否执行？——**必须执行恰好一次**（与列表屏障相反）。
- 同一 defer 节点在同一次运行内收到多次入边更新？——输入为**最后值**，仍恰好执行一次，不重复触发。
- 指向 defer 节点的 `Send` 与全局静默门同时可达？——Send 照常单独触发，且与静默门
  触发**独立计数**（实测 E4：可各执行一次 ⇒ 合计两次）。
- defer 节点入边通道**从未被写入**（其源未被选中 / 无触发源）？——**永不执行且不报错**
  （上游实测 E1 · 2026-12-12）；通道级 `select` 遇无值/未 finished 抛 `EmptyChannelError`
  （B5F1 已交付语义 · 仅在直接读取通道时可见），两层口径 MUST NOT 混淆。
- `defer=True` 节点经普通边常规触发？——MUST NOT 触发（静默门拦截）；仅全图静默或 Send 直触发时执行。
- 中断恢复后 defer 节点的 `finished` 位丢失？——双后端承接核验 MUST 往返相等；发现缺口 = 已登记增量补齐。
- **`Send` 直触发与普通边/静默门触发独立计数**：两者同时指向同一 defer 节点时它可执行
  两次（上游实测 E4）⇒ FR-002 的「恰好一次」**仅约束全局静默门触发**，不封顶
  `Send` 直触发的次数（`Command(goto)` 经静默门推迟 · 不构成独立触发 · P3）。
- `Command(goto=<defer节点>)` 与 `Send` 的时序**不同**（plan 轮判别探针 · 2026-12-12）：
  **Send = 立即触发**（P2：d 先于并行分支）；**goto = 被静默门推迟**（P3：d 在全部常规
  分支完成后执行 · 上游机制 = goto 写 branch 通道 ⇒ defer 目标静默后才可用）。
- 列表形边与 `defer=True` 同施于同一目标？——执行一次，屏障语义生效、defer 不叠加
  （上游实测 E9）。
- defer 节点 × time-travel 回放？——回放中照常正确执行（上游实测 E11）。
- 上游对某边缘场景无明确定义？——显式登记「上游无定义」，MUST NOT 静默择一
  （本轮 11 项探针均探得上游定义 ⇒ 无此情形）。

## Upstream Parity *(mandatory — 宪法 v1.9.0 原则 XI「上游优先」)*

**Upstream version**: `langgraph` **1.2.11**（`.venv` 实装 · 2026-12-12 复核实装存在；锚点经 2026-12-11 核实）

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | `add_node` 族接受 `defer` 关键字 | `langgraph/graph/state.py:380/450/525/595/672` · 完整签名 `:667-682`（1.2.11） | 签名已接受并记录（`_stategraph.py:137/1307` · 冻结面零改动） | SAME | 签名不变，仅兑现语义 |
| P-02 | branch 通道按 defer 换载体 | `graph/state.py:1526-1530`（defer ⇒ `LastValueAfterFinish(Any)` · 否则 `EphemeralValue(Any, guard=False)`）`:1531-1534` | 行为等价承接：defer 排除出常规触发 + 静默门放行（版本门 · 载体类运行期不实例化 · 见 FR-003 注记 / 契约 §3） | SAME | 照抄（行为面 · 内部接线差异见结构差异说明） |
| P-03 | defer 全局静默语义 | 文档镜像 `use-graph-api.md:1412-1418`（「postpones the node until no tasks are pending anywhere in the graph」） | defer 节点不经普通边常规触发；全图无 pending task 才执行一次 | SAME | 接线方式（纯边触发模型内）属 plan 决策 · 可观察行为逐字照抄 |
| P-04 | join 通道 defer 变体 | `graph/state.py:1561-1568`（defer 目标 ⇒ `NamedBarrierValueAfterFinish(str, set(starts))` · 否则 `NamedBarrierValue`） | defer 目标 join 通道换 `NamedBarrierValueAfterFinish`；非 defer 目标不变；可用性语义以实测钉死 | SAME | 照抄；全源 vs 任一源**已钉死 = 全源**（E9/D-12 · research R-7 · 版本门等价承接见 FR-003 注记） |
| P-05 | Send 直触发例外 | `use-graph-api.md:1418`（「A `Send` addressed to the node still invokes it separately」） | 指向 defer 节点的 `Send` 照常单独触发；精确时序实测钉死 | SAME | 照抄 |
| P-06 | `finished` 位通道语义 | `channels/last_value.py:81-150`（finished 槽 :87 · `checkpoint()` 二元组 :110-120 · update 复位 :123-126 · finish 置位 :138-143 · select 未 finished 抛 `EmptyChannelError` :145-148） | B5F1 `defer_channels.py:65-119` 已同款交付（零改动）· 本 feature 消费 `finished` 于 defer 门 | SAME | 承接 · 语义消费归本 feature |
| P-07 | `finish()` 全通道收官 | `pregel/_algo.py:325-343`（notify **all** channels · :336-338） | B7F1 收官增量已同款交付（契约 §5.5 + I-17…I-20 · 零改动）· 本 feature 消费 | SAME | 承接 |
| P-08 | defer 绘制标记 | `pregel/_draw.py:192-224`（:223-224 defer 标记） | `get_graph()` 的 `metadata["defer"]` 已交付（`_stategraph.py:432-433`）· 回归守卫 | SAME | 保持 |
| P-09 | defer 节点入边通道从未写入 | 实测（1.2.11 · 2026-12-12 · 探针 E1）：永不执行且不报错 | 同口径：无触发源 ⇒ 不执行 · 不报错 | SAME | 照抄 |
| P-10 | `Command(goto=<defer节点>)` 时序 | 实测（1.2.11 · 探针 E10 + plan 轮 P3 判别）：**被静默门推迟**——goto 写 branch 通道（`state.py:1497-1505`）⇒ defer 目标静默后才执行（事件序 `[b1, r, b2, d]`）；对照 `Send` = **立即触发**（探针 P2：d 先于 b） | 同口径：goto 经动态边 + 静默门；Send 经 fanout 直触发 | SAME | 照抄（2026-12-12 plan 轮订正时序解读） |
| P-11 | 多直触发源并存（Send + 普通边指向同一 defer 节点） | 实测（1.2.11 · 探针 E4）：各触发源独立计数 ⇒ 执行两次 | 同口径：「恰好一次」仅约束静默门触发 | SAME | 照抄 |

> **结构差异说明（非语义偏离）**：freegraph 采用纯边触发模型（裁定 3 · 契约 §3.1 ·
> 触发源恒为边 · 通道触发源空间已删除），上游以 channel triggers 表达 defer 就绪。
> 此为**内部接线差异**，MUST NOT 重新引入通道触发源空间；defer 的**可观察行为**
> （执行时机 / 次数 / 输入值 / Send 例外）与上游逐字一致 ⇒ 对照表关系仍标 SAME。

> **版本门等价注记（2026-12-12 plan 轮裁决 · research R-1 · 发起者拍板选项 A）**：
> 本 feature 接线 = **版本门**——零新增通道，门控复用既有边触发源版本账本
> （`SchedulerState.versions_seen` / `node_versions`）。上表及 FR / Key Entities 中的
> 「入边通道 / join 通道 / `finished` 位」为**上游结构口径**；freegraph 的等价承接口径 =
> 「触发组满足 ∧ 全图静默」（≡ 通道 `is_available()`）与「版本消费」（≡ 消费后清除）。
> 载体类（`LastValueAfterFinish` / `NamedBarrierValueAfterFinish`）**已交付、运行期不
> 实例化**（与 B7F4 屏障载体并存先例同款 · 迁移候选归后续治理）。逐项等价映射见
> `contracts/defer-gate-contract.md` §3 · 裁决理由见 `research.md` R-1/R-7。
> **可观察行为判据（US 验收 / D-01…D-12 / SC-001…SC-008）不受本注记影响**——全部按
> 上游行为面判定。

### 差分场景组 *(mandatory)*

| # | 场景 | 断言（节点序列 / 最终状态 / 失败与否） | 判词 |
|---|---|---|---|
| D-01 | fan → a/b 独立边 → defer 节点 d | d 全图静默后恰好执行一次；节点序列 / 次数 / 最终状态与上游逐项一致 | SAME |
| D-02 | 条件边只选部分分支 · 列表边 `["a","b"]→d` vs `defer=True` 两写法对比 | 屏障 d 永不执行且不报错；defer d 恰好执行一次；与上游逐字一致 | SAME |
| D-03 | `Send(d, ...)` 指向 defer 节点 | d 被单独触发；次数 / 时序与上游一致 | SAME |
| D-04 | 多源汇合 defer 目标（join 通道变体） | 执行时机 / 输入值与上游一致；非 defer 目标 join 不变 | SAME |
| D-05 | defer × interrupt / resume（双后端 checkpointer） | defer 行为正确；`(value, finished)` 往返相等；与上游一致 | SAME |
| D-06 | defer × time-travel 回放 | 回放中 defer 节点行为与上游一致（或上游无定义处显式登记） | SAME |
| D-07 | defer × recursion_limit（收紧至 defer 轮次附近） | defer 轮次计数与上游一致；⚠️ **既有分叉提示（R-3）**：线性图边界值上游 3 / freegraph 2（**无 defer 亦分叉** · B7F1 §6「上限计执行轮」冻结口径）⇒ 按 freegraph 冻结口径断言 + defer 门控轮消耗配额 · 显式登记 · MUST NOT 静默择一 | SAME（附 R-3 登记） |
| D-08 | defer × streaming（tasks/values 等档） | defer 节点事件流可见性与上游一致 | SAME |
| D-09 | defer 节点入边通道从未写入（源未被选中） | d 永不执行且不报错；最终状态与上游一致 | SAME |
| D-10 | Send + 普通边同时指向同一 defer 节点 | d 执行两次（各触发源独立计数）；顺序 / 最终状态与上游一致 | SAME |
| D-11 | `Command(goto=<defer节点>)` | d **被静默门推迟**、全图静默后恰好执行一次（判别拓扑：goto + 并行长分支 ⇒ d 最后执行 · plan 轮 P3）；与上游一致 | SAME |
| D-12 | 列表形边 + `defer=True` 同施于同一目标 | d 执行一次（屏障语义生效）；与上游一致 | SAME |

⇒ **落点**：`tests/differential/`（文件前缀 `test_b28f1_*`）⇒ **CI 的 Linux 全量档真跑**
（上游缺席即 skip · 沿用 B5F2 的「缺席即 skip」纪律）。

### 偏离登记 *(仅限三类 · 其余一律照抄)*

无。本 feature 为上游有完整实现的 runtime 能力 ⇒ 原则 XI「上游有 ⇒ 照抄」·
**SAME 是主调**，不新设语义；纯边触发模型内的接线属内部实现（plan 决策），
不产生可观察语义偏离。

### 破冻结面的回溯修订清单 *(若有)*

无。FR-009 冻结面负向守卫要求 B5F1 通道契约 §8 / B7F1 契约 §5.5 + I-17…I-20 /
B14F1·B15F1 序列化面 / 纯边触发模型（裁定 3）/ `add_node` 签名 / `runtime.__all__` /
`metadata["defer"]` 形态**全部不变**（逐项负向断言 · 先行于实现落地 · TDD）。

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001（defer 全局静默门）**: 标记 `defer=True` 的节点 MUST NOT 经普通边常规触发；
  其触发条件 MUST 为「全图无 pending task」且其入边通道收到值且收官置位可用
  （上游 `use-graph-api.md:1418` 逐字 + `state.py:1526-1530` + `_algo.py:336-343` 同款 ·
  **版本门等价口径**：「收到值且收官置位可用」≡「触发组满足 ∧ 全图静默」· 契约 §3）。
  接线 MUST 在纯边触发模型（裁定 3）内落地，MUST NOT 重新引入通道触发源空间。
- **FR-002（执行恰好一次）**: defer 节点在同一次运行内、**就全局静默门触发而言** MUST
  恰好执行一次（SC-027 ③ 收口）；输入 MUST 为入边通道**最后值**；消费后 MUST 清除
  （上游 `last_value.py:84-85` 同款 · 版本门等价：输入 = 状态稀疏读 ·「最后值/消费后清除」
  ≡ 版本账本消费 · 契约 §3）；静默门 MUST NOT 重复触发。⚠️「恰好一次」**不封顶**
  `Send` 直触发的独立次数（上游实测 E4 · 2026-12-12：Send + 普通边并存 ⇒ 执行两次；
  `Command(goto)` 经静默门推迟 · 不构成独立直触发 · P3）。
- **FR-003（多源汇合 + defer 目标）**: defer 目标的 join 通道 MUST 为
  `NamedBarrierValueAfterFinish(str, set(starts))`（上游 `state.py:1561-1568` 同款）；
  非 defer 目标 MUST 保持 `NamedBarrierValue` 不变；可用性语义（全源 vs 任一源）
  MUST 以上游实测钉死并登记（**已钉死 = 全源** · E9/D-12）。⚠️ **版本门等价口径**
  （R-1/R-7）：join 语义由「触发层屏障组（组内全）∧ 全图静默」承接——载体类
  `NamedBarrierValueAfterFinish` 已交付、运行期不实例化（并存登记与 B7F4 同款）·
  等价映射见 `contracts/defer-gate-contract.md` §3。
- **FR-004（Send / Command 直触发例外）**: 指向 defer 节点的 `Send` MUST 照常单独触发
  （上游 `:1418` 逐字 · **立即触发** · 探针 P2 判别：d 先于并行分支）；
  `Command(goto=<defer节点>)` MUST **经静默门推迟**、全图静默后执行（plan 轮探针 P3 判别 ·
  2026-12-12 订正：goto 写 branch 通道 ⇒ defer 目标静默后才可用 · 事件序 `[b1, r, b2, d]`）；
  直触发与静默门触发独立计数（实测 E4）；各触发源的精确时序 MUST 以上游实测钉死
  （差分场景 D-10/D-11 承载）。
- **FR-005（`finished` 位语义消费 + 承接核验）**: 通道级 `finished` 位 MUST 零改动消费
  （B5F1 已交付）；checkpoint 往返 MUST 实测核对双后端（MemorySaver / SqliteSaver ·
  `(value, finished)` 往返相等）；defer 门 MUST 消费 `finished`（**版本门口径** = 门控
  消费版本账本 · 载体层 `finished` 语义经 R-4 双层承接核验复核）；
  若核对发现缺口 ⇒ 补齐 MUST 走「登记 + 追认」的已登记增量（拆分而不删）。
- **FR-006（去告警 + 前提登记）**: MUST 移除 `_stategraph.py:1358-1370` 的 `warnings.warn`；
  前提注释「属 v2」的替代依据（COMPAT 设计决定 1 + B28F1 行）MUST 登记（拆分而不删）；
  关联销账注记 MUST 覆盖：B6F1 X-7 / B7F4 X-03 / 立项书 §4.6 行 / COMPAT `StateGraph` 行
  （均为增量注记）。

  > **双向锚点（2026-12-13 · B6F1 增量轮 · tasks T065 / IF-4）**：上述销账注记**已闭环并复核**——B6F1 侧登记 = `specs/b6f1-stategraph-builder/spec.md` 增量节 **§1.4 / §3**（X-7 = **已销账** · `defer-gate-contract.md` §3 等价映射双向闭合 · 去告警判据 = **FR-026** · 回归守卫 = `tests/facade/test_b28f1_no_warning.py` 4 项 + `tests/facade/test_stategraph_audit.py::test_defer_no_warning_and_recorded`）。
- **FR-007（metadata 保持）**: `get_graph()` 的 `metadata["defer"]` 标记 MUST 保持不变
  （已交付 · 回归守卫；上游 `_draw.py:223-224` 同款）。
- **FR-008（边缘语义钉死）**: defer × interrupt / resume / time-travel / recursion_limit /
  streaming MUST 逐场景经上游实测钉死语义并登记；上游无定义处 MUST 显式登记
  （MUST NOT 静默择一）。
- **FR-009（冻结面负向守卫）**: B5F1 通道契约 §8 / B7F1 契约 §5.5 + I-17…I-20 /
  B14F1·B15F1 序列化面 / 纯边触发模型（裁定 3）/ `add_node` 签名 / `runtime.__all__` /
  `metadata["defer"]` 形态 MUST 全部不变（逐项负向断言 · 先行于实现落地 · TDD 先红）。
- **FR-010（文档与验收登记）**: MUST 交付 COMPAT B28F1 行 / 步 16 销账注记 + B6F1 行 defer 项
  提前销账注记（拆分而不删）；`harness/verification/B28F1/`（acceptance.py +
  manual-verification.md 五段式 + fake 轮转录）；对接文档无新增（defer 非第三方面）。

### Key Entities

- **defer 节点记录**: 图构建期登记的节点属性（`defer: bool` + `metadata`），
  经 `get_graph()` 以 `metadata["defer"]` 对外可见（L1 结构图渲染面）。
- **defer 入边通道载体（`LastValueAfterFinish`）**: B5F1 已交付 · 零改动消费；
  承载「最后值 + finished 位」，收官置位后才可被 defer 门读取，消费后清除。
  （**版本门**：运行期不实例化 · 等价映射契约 §3 · 并存登记与 B7F4 同款。）
- **defer join 通道载体（`NamedBarrierValueAfterFinish`）**: B5F1 已交付 · 零改动消费；
  defer 目标多源汇合时的 join 屏障（与 B7F4 `NamedBarrierValue` 并存 · 不迁移）。
  （**版本门**：运行期不实例化 · 等价映射契约 §3。）
- **`finished` 位**: 通道级收官标志 + checkpoint 载荷字段
  （`(value, finished)` 二元组 · 双后端透明存取 · B14F1 / B15F1 承接）。
- **收官机制（`finish()` 全局接线）**: B7F1 已交付 · 零改动消费；本 feature 只消费不改动。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: defer 节点「全图静默时执行一次」与上游双跑对比——执行序列 / 次数 /
  最终状态逐项一致（差异 == 0）。
- **SC-002**: defer ≠ 列表屏障语义区分与上游一致（部分分支未选中：屏障节点永不执行 ·
  defer 节点执行一次）。
- **SC-003**: Send 直触发 defer 节点与上游一致（触发 / 次数 / 时序差异 == 0）。
- **SC-004**: `add_node(defer=True)` 零告警（捕获数 == 0）+ `metadata["defer"]` 保持
  （断言 == True）。
- **SC-005**: `finished` 位双后端（MemorySaver / SqliteSaver）往返相等核验 100%
  （承接缺口 == 0 或补齐后 == 0）。
- **SC-006**: 边缘语义（interrupt / resume / time-travel / recursion_limit / streaming）
  逐场景与上游一致或显式登记（静默择一 == 0）。
- **SC-007**: 冻结面负向守卫全绿（FR-009 逐项）+ 全量回归零回退 + 一键验收全过 +
  差分纪律照旧（上游缺席 ⇒ skip）。
- **SC-008**: 零依赖变化（`dependencies == []` · 声明 diff == 0 · `THIRD_PARTY_NOTICES` 不变）·
  零新增公开符号（`runtime.__all__` 不变）· 零出站（G28 绿）· 零 env。

## Assumptions

- **上游版本钉住**: `langgraph` 1.2.11（`.venv` 实装 · 2026-12-12 复核）；换版本 MUST
  重新核实全部锚点（原则 XI 照抄纪律③）。
- **前置依赖全部已交付**: 步 7 B5F1（defer 通道载体）/ 步 8 B7F1（`finish()` 收官地基）/
  步 9 B14F1（`finished` 位 MemorySaver 侧）/ 步 10 B15F1（SqliteSaver 侧 · 立项时核对）/
  B7F4（触发层屏障 · 并存不迁移）——specify 轮以仓库现状与实测复核，不假设记忆。
- **语义权威来源**: 上游文档镜像 `use-graph-api.md:1408-1418`（defer 五条语义）+
  上游源码锚点（§Upstream Parity 表）；行为断言 MUST 实测支撑（只读源码不足 · 原则 XI）。
- **接线方式为 plan 决策**: defer 门在纯边触发模型内的具体接线（MUST NOT 破裁定 3）留待
  `/speckit.plan` 决策，不约束本规格的可观察行为判据。
- **clarify 轮候选决策点处置（2026-12-12 clarify 轮已裁决 · 见 Clarifications 节）**:
  ① defer 门接线方式——**2026-12-12 plan 轮已裁决 = 选项 A「版本门接线」**（发起者拍板 ·
  详版见 `plan.md` Design Decisions + `research.md` R-1：零新增通道 · 门控复用既有边触发源
  版本账本 · 冻结面零改动 · B5F1 载体与 B7F4 屏障载体同样并存）；② join / 可用性语义、
  ③ Send 直触发时序、④ 边缘语义（recursion_limit / interrupt / resume / time-travel /
  streaming）——**已由上游实测钉死**（探针 E1–E11 + plan 轮 P1–P3 判别 ·
  结论入 Upstream Parity P-09…P-11 + 差分场景 D-09…D-12）；⑤ B15F1 `finished` 位承接
  缺口处理——不变（补齐 = 已登记增量）。
- **规模预算为建议值**: ~900 行（实现 ~300 / 测试 ~450 / 文档与示例 ~150）· 2–3 人日 ·
  立项核实；MUST NOT 削减判据换行数。
- **边界外事项**: defer × async（B30F1）/ defer × 子图（B27F1 及后续）/ B7F4 屏障迁移 /
  `finish()` 全局接线本体改动 / 任何默认端点·env·出站——均明确不做。
- **后继解锁**: B6F1（步 19 · defer 项提前销账）· B25F1（最终验收覆盖 defer · 只做跨
  feature 复验）· B30F1（defer × async 地基）。
