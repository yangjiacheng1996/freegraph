# B28F1 · `defer` 全局 finalizer（`defer=True` 兑现 · 去告警）

> **本文件是 `/speckit.specify` 的提示词初稿。** 执行 `/speckit.specify` 时，
> 把下方「提示词正文」整段作为特性描述传入。
>
> | 项 | 值 |
> |---|---|
> | feature ID | `B28F1` |
> | 所属 功能块 | B28（`defer` 全局 finalizer · v1 圆满清单新增） |
> | 架构层 | L2 执行内核层（defer 静默门 / join 通道接线）+ L3 构建器（去告警 / metadata 保持）+ L4 承接核验（`finished` 位） |
> | 里程碑 | v1 圆满清单 · **COMPAT 串行步 16**（U3 批次标签 · 前置步 7/8/9/10 **全部已交付**） |
> | 前置依赖 | 步 7 **B5F1**（✅ defer 通道载体已交付 · 增量 2026-12-06）+ 步 8 **B7F1**（✅ `finish()` 收官地基已交付 · 收官增量 2026-12-06）+ 步 9 **B14F1**（✅ `finished` 位存取侧已交付 · 裁定 15）+ 步 10 **B15F1**（✅ 已交付 · `finished` 位**立项时核对**）+ B7F4（屏障并存 · 不迁移） |
> | 后继 | 步 19 **B6F1**（其「`defer=True` 兑现（去告警）」项由本 feature **提前销账**）· **B25F1**（最终验收覆盖 defer · COMPAT B25F1 行）· **B30F1**（defer × async） |
> | 规模 | 建议 ~900 行（实现 ~300 / 测试 ~450 / 文档与示例 ~150）· 2–3 人日（**建议值 · 立项核实**） |
> | 建议 short-name | `b28f1-defer-global-finalizer` |
> | MVP 必需（★） | **不可砍** —— 发起者 v1.0 定义①「v1 阶段对齐上游 LangGraph 的**全部 runtime 能力**，不允许留给后续 v2」的直接判据；且立项书 §4.6 已裁定「**留着接受却沉默是三者中最差的**」⇒ 现状（接受 + 告警 + 不兑现）不可长期存续 |

---

## 提示词正文

### 0. 治理语境（发起者 v1.0 大圆满定义 · 2026-12-11 · 本 feature 的定位镜头）

发起者对 freegraph v1.0「大圆满」的定义（原文要点）：

1. **runtime 能力是第一目标**（80% 价值）：v1 阶段就必须对齐上游 LangGraph 的
   **全部 runtime 能力**，不允许留给后续 v2；并且**永远跟踪**上游与同类图框架——
   若本项目完结，日后发现更优秀的 runtime 设计，应积极更新本项目。
2. **可视化能力三点**：① 图可导出 mermaid；② 运行时事件流数据可导出、能加载到
   第三方平台（例如 LangFuse）；③ 不亲自实现交互式调试 IDE，但必须留下可调用的
   钩子 / 接口 / SDK。一句话：**数据可导出、可被调用，图框架就算圆满。**

**B28F1 = 定义①的收口 feature 之一**：`defer=True` 是上游 LangGraph 的 runtime 能力
（`add_node` 关键字 + 全局 finalizer 语义）。COMPAT v1 圆满清单把它排为**串行步 16**
（设计决定 1「取消原 v2 范围，扩建 v1」· 2026-11-26 发起者裁定），立项书 §4.6 的 defer 行
已经历两次历史注记更新（2026-12-06 B5F1 承接 / 2026-12-07 B14F1），现行口径明确：
「**B28F1 已按 COMPAT 排期（串行步 16 · 非 v2）**」。

**现状 = 立项书点名的「三者中最差」**：`add_node(..., defer=True)` 当前**只接受并记录**
（签名兼容 + `get_graph()` 的 `metadata["defer"]` 标记），运行期语义**不兑现** + 发
`warnings.warn`（`src/freegraph/_stategraph.py:1358-1370` · 其前提注释引用「属 v2」——
**该前提已被 COMPAT 设计决定 1 + B28F1 行取代**）。立项书 §4.6 原文裁定：
「若最终决定永不兑现，正确做法是从签名删除 `defer`（让 `TypeError` 早炸）——
**留着接受却沉默是三者中最差的**」。⇒ 本 feature = **兑现路径**（COMPAT 已排期兑现）。

**语义权威来源**（specify 轮 MUST 先读 · 行业定位报告 `:215` 转引）：
`harness/docs/oss/python/langgraph/use-graph-api.md:1408-1418`（上游文档镜像）——
defer 的五条语义（详见 §2.2）；行业定位报告 §2.1 另登记「`defer` 标记」属 L1 结构图
渲染面（mermaid 渲染 `Node.metadata` 已覆盖 · B22F1/B33F1 已交付 · 本 feature 保持）。

**上游 Parity 主调**：与 B35F1（自研区）不同，defer 是**上游有完整实现的 runtime 能力**
⇒ 原则 XI「上游有 ⇒ 照抄」——**SAME 是主调**，本 feature 不新设语义；所有语义断言
MUST 有上游实测支撑（只读源码不足以支撑行为断言 · 原则 XI）。

### 1. 目标

交付 **`defer=True` 的端到端兑现**（COMPAT B28F1 行四件套的**其余三件** + 兑现本体）：

1. **defer 全局静默门**：defer 节点**不经普通边常规触发**；语义 =「**全图无 pending
   task 才执行一次**」（≠ 列表边屏障：屏障要求**列出的源全跑**，某个没跑则节点**永不执行**
   且不报错；defer = 所有**被选中**分支完成后执行一次，**无论 fan-out 选中全部还是部分
   分支**——上游文档锚点 `use-graph-api.md:1412-1418` 逐字）；
2. **Send 直触发例外**：「**A `Send` addressed to the node still invokes it separately**」
   （同锚点 `:1418` 逐字）——指向 defer 节点的 `Send` **照常单独触发**该节点（绕过静默门；
   精确时序 = specify 轮上游实测钉死）；
3. **多源汇合 + defer 目标**：join 通道 = `NamedBarrierValueAfterFinish(str, set(starts))`
   （上游 `graph/state.py:1561-1568` 同款；非 defer 目标 = `NamedBarrierValue` 不变）；
4. **`finished` 位语义消费**：通道级 `finished` 位（B5F1 已交付）+ checkpoint 存取往返
   （B14F1 MemorySaver / B15F1 SqliteSaver 已交付 · **立项时核对承接**）+ defer 门消费
   `finished`（语义消费归本 feature · COMPAT :94「语义消费归 B28F1」）；
5. **去告警**：移除 `_stategraph.py:1358-1370` 的 `warnings.warn` + 前提注记登记
   （「属 v2」依据已被取代 · **拆分而不删**）+ 关联偏离登记销账注记（B6F1 X-7 /
   B7F4 X-03 / 立项书 §4.6 行 / COMPAT `StateGraph` 行——均为增量注记）；
6. **`get_graph()` 的 `metadata["defer"]` 标记保持**（已交付 · 回归守卫；上游
   `_draw.py:223-224` 同款）。

### 2. 背景与上下文

#### 2.1 已交付基线（本 feature 站在什么上 · COMPAT B28F1 行「立项时核对承接」）

- **B5F1 增量（2026-12-06 · 步 7 ✅）**：`src/freegraph/runtime/defer_channels.py`——
  `LastValueAfterFinish`（**defer 必需载体** · :65 · `finished` 位 :84-94 · `update` **复位**
  `finished` :96-101 · `finish()` 置位 :105-108 · `select` 无值或未 finished ⇒
  `EmptyChannelError` :113-117 · `is_available` :119 · 多值**无 guard** 怪癖上游同款）+
  `NamedBarrierValueAfterFinish`（**defer join 载体** · :261 · `update` **不复位** `finished`
  :39）+ 通道契约 `specs/b5f1-channels/contracts/channel-contract.md` §8。**边界登记**
  （`runtime/__init__.py:50` / `defer_channels.py:22`）：「defer 静默门 / `finished` 位 /
  去告警归 **B28F1**（MUST NOT『顺手实现』越界）」——本 feature 即该登记的正主。
- **B7F1 收官增量（2026-12-06 · 步 8 ✅）**：`finish()` **全局接线**已交付——静默检测
  （dry-run 下一轮触发判定为空 · 上游 `_algo.py:336` 语义同构）+ **全部通道** `finish()`
  + 版本推进（FR-002 同一机制 · 异常回滚）+ 三入口一致 · 契约 §5.5 + I-17…I-20 ·
  验收 V13/V14（`specs/b7f1-superstep-loop/`）。`superstep.py:1328-1340` 注记：
  「SC-027 ③ · **『defer 节点真正执行一次』归 B28F1**」——收官机制 = 本 feature 的
  **调度层地基**（COMPAT :93「本步交付其调度层地基」）。
- **B14F1 增量（2026-12-07 · 步 9 ✅）**：`finished` 位**存取侧**已交付（`MemorySaver`
  透明存取 · 往返相等 · 裁定 15 · `specs/b14f1-checkpointer-memory-saver/` 增量节）；
  COMPAT :94 原文：「载荷加 `finished`（✅ 透明存取已交付 · **语义消费归 B28F1**）」。
- **B15F1 增量（2026-12-08 · 步 10 ✅）**：SqliteSaver 侧同款（`finished` / 调度账本
  JSON 往返 + serde 差异边界表收口 · X-05）——立项书 §4.6：「B15F1（`finished` 位 ·
  **立项时核对**）」⇒ specify 轮 MUST 实测核对双后端 `finished` 位往返。
- **B7F4（✅）**：触发层屏障（`NamedBarrierValue` 消费方）——与
  `NamedBarrierValueAfterFinish` **并存**（B5F1 边界注记）；**迁移候选归后续治理**，
  本 feature MUST NOT 迁移。
- **freegraph 现状**：`add_node` 已有 `defer` 关键字（`_stategraph.py:1307` ·
  `record.defer` :137 · `metadata["defer"]` :432-433 · 告警 :1358-1370）；**纯边触发模型**
  （`superstep.py:147-153` · 契约 §3.1 · 裁定 3 · P1-0-2 上游对齐：触发源**恒为边** ·
  通道触发源空间**已删除** · `subscribes` 只决定读哪些通道）——defer 门的接线方式
  MUST 在此模型内落地（MUST NOT 重新引入通道触发源空间）。

#### 2.2 语义权威来源（上游文档镜像锚点 · specify 轮 MUST 先读）

`harness/docs/oss/python/langgraph/use-graph-api.md:1408-1418`（行业定位报告 `:215` 转引）：

1. **列表形边（屏障）**：`add_edge(["b_2", "c"], "d")` ⇒ d 在**列出的全部源**完成后执行
   一次；**某个源没跑（如条件边未选中）⇒ d 永不执行且不报错**（已完成分支的状态更新
   留在 state 但 d 不消费）。
2. **独立边**：每个有任一入边分支完成的 superstep，d 执行一次（等长分支 = 单次；
   不等长 = 多次）。
3. **独立边 + `defer=True`**：d 在**所有被选中的分支**完成后执行一次，**无论 fan-out
   选中全部还是部分分支**。
4. **`defer=True` 推迟节点直到「全图无 pending task」**（not only in the branches that
   feed it）。
5. **指向 defer 节点的 `Send` 仍单独触发它**（`still invokes it separately`）。

上游源码锚点（`langgraph` **1.2.11** · `.venv` 实装 · 2026-12-11 核实）：
`graph/state.py:380/450/525/595/672`（`add_node` 族 `defer` 关键字 · `:667-682` 完整签名）·
`:1526-1530`（**branch 通道**：`defer` ⇒ `LastValueAfterFinish(Any)` · 否则
`EphemeralValue(Any, guard=False)`）· `:1531-1534`（`triggers=[branch_channel]` /
`channels=`）· `:1561-1568`（**join 通道**：`join:<源们>:<目标>` · defer 目标 ⇒
`NamedBarrierValueAfterFinish(str, set(starts))` · 否则 `NamedBarrierValue`）·
`channels/last_value.py:81-150`（`finished` 槽 :87 · `checkpoint()` 返回
`(value, finished)` 二元组 :110-120 · `update` 复位 :123-126 · `finish()` 置位 :138-143 ·
`select` 未 finished 抛 `EmptyChannelError` :145-148）· `channels/named_barrier_value.py:84-167` ·
`pregel/_algo.py:325-343`（`finish()`「notify **all** channels」· :336-338）·
`pregel/_draw.py:192-224`（defer 绘制标记）。

#### 2.3 上位约束

- **原则 XI（上游优先）**：defer 上游有完整实现 ⇒ **照抄（SAME 主调）**；语义断言
  MUST 实测支撑（执行时机 / 次数 / 输入值 / 多源可用性 / Send 直触发 / 与
  interrupt·resume·time-travel·recursion_limit 交互——只读源码不足）。
- **COMPAT 设计决定 1/2**（取消 v2 范围扩建 v1 · runtime 唯一第一目标）+ **B28F1 行**
  （四件套其余三件 + 立项时核对承接）+ **串行步 16**（前置步 7/8/9/10 全交付）。
- **立项书 §4.6 defer 行**：裁定原文（「留着接受却沉默是三者中最差的」）+ 两条历史注记
  （2026-12-06 / 2026-12-07）——本 feature 交付后该行的「未排 feature（v2 候选）」
  表述已被取代（销账注记 = 增量注记 · 拆分而不删）。
- **零依赖 / 零出站 / 零 env**；冻结面：B5F1 通道契约 §8 **零改动** · B7F1 契约 §5.5 +
  I-17…I-20 **零改动** · B14F1/B15F1 序列化面**零改动** · 纯边触发模型（裁定 3）**零改动** ·
  `add_node` 签名 / `metadata["defer"]` 形态**零改动** · `runtime.__all__` **零变化**
  （defer 通道类已公开 · 无新公开符号）。
- **偏离销账**：B6F1 **X-7** / B7F4 **X-03**（defer 不兑现的偏离登记）+ COMPAT
  `StateGraph` 行 + 立项书 §4.6 行——本 feature 兑现后**销账注记**（增量注记 · 拆分而不删）。

### 3. 用户场景

**P1 — defer 节点在全图静默时执行一次（上游同款语义 · 正主场景）**
作为用户，我给一个节点加 `defer=True`（典型：fan-out → 多个分支 → 汇总 defer 节点），
期望它像上游一样：**无论 fan-out 选中全部还是部分分支**，都在所有被选中分支完成后、
全图无 pending task 时**恰好执行一次**（输入 = 其入边通道收到的最后值；消费后清除）。

- **独立验收**：与上游同款 defer 图（fan → a/b 独立边 → defer 节点）双跑对比——
  执行序列 / 次数 / 最终状态逐项一致（差分场景组）。

**P1 — defer ≠ 列表屏障（语义区分 · 立项书 §4.6 原文）**
作为用户，我 MUST 能区分两种「等待」：列表形边 `add_edge(["a","b"], "d")` = **列出的源
全跑才执行**（某个没跑 ⇒ d **永不执行**且不报错）；`defer=True` = **全图静默**才执行
（部分分支未选中 ⇒ d **仍执行**）。

- **独立验收**：同图两种写法对比（条件边只选部分分支）——屏障节点不执行 · defer 节点
  执行一次；判词与上游逐字一致。

**P1 — Send 直触发例外**
作为用户，我对 defer 节点发 `Send(d, ...)`，它**仍被单独触发**（上游锚点 `:1418` 逐字）
——defer 门不拦截 Send 触发。

- **独立验收**：Send(d) 场景双跑对比（触发与否 / 次数 / 时序与上游一致）。

**P2 — 多源汇合 + defer 目标（join 通道）**
作为用户，多条边汇合到一个 defer 节点时，join 屏障应为 `NamedBarrierValueAfterFinish`
（上游 `state.py:1563-1566` 同款）——可用性语义（全源 vs 任一源）以**上游实测**为准。

- **独立验收**：多源汇合 defer 图双跑对比。

**P1 — 去告警 + metadata 保持**
作为用户，`add_node(..., defer=True)` **不再发告警**（兑现了就不该再警告「不兑现」）；
`get_graph()` 的 `metadata["defer"]` 标记保持（mermaid 渲染 defer 标记已覆盖 ·
行业定位 §2.1）。

- **独立验收**：`warnings.catch_warnings` 断言零告警 + `get_graph()` metadata 断言 +
  mermaid 渲染回归。

**P2 — defer × checkpoint / resume（`finished` 位承接核验）**
作为用户，带 defer 节点 + checkpointer 的运行中断后恢复，defer 节点行为正确
（`finished` 位往返相等 · B14F1/B15F1 承接核验 · 缺失则补）。

- **独立验收**：双后端（MemorySaver / SqliteSaver）defer + interrupt/resume 场景。

**P2 — defer × interrupt / time-travel / recursion_limit / streaming（边缘语义）**
作为用户，defer 与中断 / 回放 / 递归上限 / 流式事件交互时行为与上游一致
（specify 轮上游实测钉死 · MUST NOT 静默择一）。

- **独立验收**：逐场景双跑对比（或上游无定义处显式登记）。

### 4. 功能需求（FR 骨架 · specify 轮细化为可测试条目）

- **FR-001（defer 全局静默门）**：`defer=True` 节点 MUST NOT 经普通边常规触发；
  触发条件 = **全图无 pending task**（上游 `use-graph-api.md:1418` 逐字）且其入边通道
  收到值且 `finish()` 置位可用（上游 `state.py:1526-1530` branch 通道换
  `LastValueAfterFinish` + `_algo.py:336-343` finish 机制同款）。接线 MUST 在
  **纯边触发模型**（裁定 3）内落地，MUST NOT 重新引入通道触发源空间。
- **FR-002（执行恰好一次）**：defer 节点在同一次运行内**恰好执行一次**（SC-027 ③
  收口）；输入 = 入边通道**最后值**；消费后**清除**（上游 `last_value.py:84-85`
  「Once made available, clears the value」同款）；MUST NOT 重复触发。
- **FR-003（多源汇合 + defer 目标）**：join 通道 = `NamedBarrierValueAfterFinish(str,
  set(starts))`（上游 `state.py:1561-1568` 同款）；非 defer 目标保持 `NamedBarrierValue`
  不变；可用性语义（全源 vs 任一源）以**上游实测**钉死并登记。
- **FR-004（Send 直触发例外）**：指向 defer 节点的 `Send` **照常单独触发**（上游
  `:1418` 逐字）；精确时序（哪一轮 / 与静默门的先后）以**上游实测**钉死。
- **FR-005（`finished` 位语义消费 + 承接核验）**：通道级 `finished` 位（B5F1 已交付 ·
  零改动）；checkpoint 往返（B14F1 MemorySaver / B15F1 SqliteSaver · **立项时核对** ·
  实测双后端 `(value, finished)` 往返相等）；defer 门消费 `finished`；**若核对发现缺口
  ⇒ 补 = 已登记增量**（登记 + 追认 · 拆分而不删）。
- **FR-006（去告警 + 前提登记）**：移除 `_stategraph.py:1358-1370` 告警；前提注释
  「属 v2」的替代依据登记（COMPAT 设计决定 1 + B28F1 行 · 拆分而不删）；关联销账注记：
  B6F1 X-7 / B7F4 X-03 / 立项书 §4.6 行 / COMPAT `StateGraph` 行（均为增量注记）。
- **FR-007（metadata 保持）**：`get_graph()` 的 `metadata["defer"]` 标记保持
  （已交付 · 回归守卫；上游 `_draw.py:223-224` 同款）。
- **FR-008（边缘语义钉死）**：defer × interrupt / resume / time-travel（回放中 defer
  节点）/ recursion_limit（defer 轮次计数）/ streaming（tasks/values 档可见性）——
  逐场景**上游实测**钉死语义并登记；上游无定义处显式登记（MUST NOT 静默择一）。
- **FR-009（冻结面负向守卫）**：B5F1 通道契约 §8 / B7F1 契约 §5.5 + I-17…I-20 /
  B14F1·B15F1 序列化面 / 纯边触发模型（裁定 3）/ `add_node` 签名 / `runtime.__all__` /
  `metadata["defer"]` 形态——**全部不变**（逐项负向断言 · 先行于实现落地）。
- **FR-010（文档与验收登记）**：COMPAT B28F1 行 / 步 16 销账注记 + B6F1 行 defer 项
  提前销账注记（拆分而不删）；`harness/verification/B28F1/`（acceptance.py +
  manual-verification.md 五段式 + fake 轮转录）；对接文档无新增（defer 非第三方面）。

### 5. 成功标准（SC 骨架 · specify 轮细化为可度量条目）

- **SC-001**：defer 节点「全图静默时执行一次」与上游双跑对比——执行序列 / 次数 /
  最终状态**逐项一致**（差异 == 0）。
- **SC-002**：defer ≠ 列表屏障语义区分与上游一致（部分分支未选中：屏障节点永不执行 ·
  defer 节点执行一次）。
- **SC-003**：Send 直触发 defer 节点与上游一致（触发 / 次数 / 时序差异 == 0）。
- **SC-004**：`add_node(defer=True)` 零告警 + `metadata["defer"]` 保持（断言 == 0 / True）。
- **SC-005**：`finished` 位双后端往返相等核验 100%（B14F1/B15F1 承接 · 缺口 == 0 或
  补齐后 == 0）。
- **SC-006**：边缘语义（interrupt / resume / time-travel / recursion_limit / streaming）
  逐场景与上游一致或显式登记（静默择一 == 0）。
- **SC-007**：冻结面负向守卫全绿（FR-009 逐项）+ 全量回归零回退 + 一键验收全过 +
  差分纪律照旧（上游缺席 ⇒ skip）。
- **SC-008**：零依赖变化（`dependencies == []` · 声明 diff == 0）· 零新增公开符号
  （`runtime.__all__` 不变）· 零出站（G28 绿）。

### 6. 验收判据（= COMPAT B28F1 行小目标 · 逐条可判定）

> 小目标原文（COMPAT.md §4.1 步 16）：**兑现 `defer=True`（去掉告警）**。
> §2 B28F1 行四件套：`LastValueAfterFinish` 通道（✅ B5F1 已交付）+ `finish()` 收官阶段
> （✅ B7F1 已交付 · 本 feature 消费）+ checkpoint `finished` 位（承接核验）+ 去告警。

| # | 判据 | 判定方式 |
|---|---|---|
| A1 | defer 全局静默门兑现 | defer 节点全图静默时执行一次（FR-001/002 · SC-001 差分） |
| A2 | 多源汇合 defer 语义 | `NamedBarrierValueAfterFinish` join（FR-003 · SC-002 差分） |
| A3 | Send 直触发例外 | Send(d) 照常触发（FR-004 · SC-003 差分） |
| A4 | `finished` 位承接核验 | 双后端往返相等 + defer 门消费（FR-005 · SC-005） |
| A5 | 去告警 + metadata 保持 | 零告警 + `metadata["defer"]`（FR-006/007 · SC-004） |
| A6 | 边缘语义 + 冻结面 | FR-008 逐场景 + FR-009 负向守卫（SC-006/007/008） |

### 7. 关键实体与契约（冻结面清单 · MUST NOT 改写）

| 实体 / 契约 | 冻结内容 | 来源 |
|---|---|---|
| `LastValueAfterFinish` / `NamedBarrierValueAfterFinish` | 载体 + 通道级语义（`finished` 位 / `update` 复位差异 / `select` 失败信号 / `checkpoint()` 二元组） | B5F1 增量 · 通道契约 §8 · `defer_channels.py` |
| `finish()` 全局接线 | 静默检测 + 全通道 finish + 版本推进（FR-002 同机制）+ 异常回滚 + 三入口一致 | B7F1 收官增量 · 契约 §5.5 + I-17…I-20 |
| checkpoint `finished` 位存取 | MemorySaver / SqliteSaver 透明存取 · 往返相等 | B14F1 裁定 15 / B15F1 X-05 |
| `add_node` `defer` 签名 + `metadata["defer"]` | 已冻结（接受 + 记录） | `_stategraph.py:137/432-433/1307` |
| 纯边触发模型 | 触发源恒为边 · 通道触发源空间已删除 | 契约 §3.1 · 裁定 3 · P1-0-2 |
| B7F4 触发层屏障 | 与 `NamedBarrierValueAfterFinish` 并存 · 迁移归后续治理 | B5F1 边界注记 |
| 上游锚点 | `state.py:380/450/525/595/672` · `:1526-1534` · `:1561-1568` · `last_value.py:81-150` · `named_barrier_value.py:84-167` · `_algo.py:325-343` · `_draw.py:192-224` · 文档 `use-graph-api.md:1408-1418` | langgraph 1.2.11（.venv 实装 · 2026-12-11 核实） |

### 8. 边界（本 feature 明确不做）

- **不改** B5F1 通道契约 §8 / B7F1 契约 §5.5 + I-17…I-20 / B14F1·B15F1 序列化面
  （承接核验 + 缺口补齐 = 已登记增量）；
- **不迁移** B7F4 触发层屏障（并存登记 · 迁移候选归后续治理）；
- **不重新引入**通道触发源空间（裁定 3 零改动）；
- **不新增**公开符号（`runtime.__all__` 零变化）/ 不改 `add_node` 签名 / 不动
  `metadata["defer"]` 形态；
- **不做** defer × async（B30F1）/ defer × 子图（B27F1 及后续）；
- **不动** `finish()` 全局接线本体（B7F1 已交付 · 本 feature 只消费）；
- **不新增**默认端点 / env 读取 / 任何默认出站。

### 9. 红线与质量门禁

- **零出站**：G28 断网门禁全绿；**零依赖变化**：`dependencies == []` · 声明 diff == 0 ·
  `THIRD_PARTY_NOTICES` 不变；**零 env**。
- **冻结面**：拆分而不删——销账注记 / 前提注记均为增量注记；负向守卫**先行**（TDD）。
- **上游取证**：defer 语义 MUST 实测支撑（执行时机 / 次数 / 输入值 / 多源可用性 /
  Send 直触发 / 边缘交互）——只读源码不足以支撑行为断言（原则 XI）。
- **差分纪律**：defer 场景组落 `tests/differential/`（上游缺席 ⇒ skip · B5F2 纪律）。
- **证据门禁**：manual-verification 五段式 + fake 轮转录；B25F1 只做跨 feature 复验。
- **TDD**：先红后绿。

### 10. 交付物与后续

- **交付物**：① defer 全局静默门（纯边触发模型内接线）；② join 通道 defer 变体接线；
  ③ Send 直触发例外；④ 去告警 + 前提/销账注记；⑤ `finished` 位双后端承接核验
  （+ 缺口补齐如需要）；⑥ 边缘语义登记（interrupt/resume/time-travel/recursion/streaming）；
  ⑦ 验收（`harness/verification/B28F1/`）+ 文档 + 差分场景组。
- **解锁**：B6F1（步 19 · 其「`defer=True` 兑现（去告警）」项提前销账）· B25F1
  （最终验收覆盖 defer · COMPAT B25F1 行）· B30F1（defer × async 的地基）。
- **风险**：① defer × interrupt / resume / time-travel 边缘语义复杂（specify 轮上游
  实测钉死 · MUST NOT 静默择一）；② `NamedBarrierValueAfterFinish` 可用性语义
  （全源 vs 任一源）需实测钉死；③ defer 门在纯边触发模型内的接线方式 = plan 决策
  （MUST NOT 破裁定 3）；④ B15F1 `finished` 位承接核验若发现缺口 ⇒ 补齐 = 已登记增量
  （登记 + 追认）；⑤ Send 直触发的精确时序（哪一轮执行）需上游实测。

### 依据

- `COMPAT.md`：§4.1 串行步 **16**（前置步 7,8,9,10 · 全交付）· §2 **B28F1 行**（四件套 +
  2026-12-06 承接注记「立项时核对承接」）· §1 B5F1/B6F1/B7F1/B14F1/B15F1/B25F1 行 ·
  :93-95（步 8/9/10 注记）· 设计决定 1（取消 v2 范围扩建 v1）/ 2（runtime 唯一第一目标）。
- `harness/proposals/立项书.md` §4.6 defer 行（v2 候选 → 两次历史注记 → 「B28F1 已按
  COMPAT 排期 · 非 v2」+ 裁定「留着接受却沉默是三者中最差的」+ defer ≠ 屏障语义区分 +
  「四方回溯」现状表）。
- 上游文档镜像：`harness/docs/oss/python/langgraph/use-graph-api.md:1408-1418`
  （defer 五条语义权威来源 · 行业定位报告 `:215` 转引）。
- `harness/reports/图框架的行业定位.md`：§2.1（L1 结构图含 `defer` 标记 · mermaid 渲染
  `Node.metadata` 已覆盖）· §2.2（上游 L2 能力面）· :215（defer 语义锚点）。
- 已交付工件：`specs/b5f1-channels/contracts/channel-contract.md` §8 ·
  `specs/b7f1-superstep-loop/`（契约 §5.5 + I-17…I-20 · SC-027 ③）·
  `specs/b14f1-checkpointer-memory-saver/`（增量节 · 裁定 15）·
  `specs/b15f1-sqlite-saver-state-history/`（X-05）。
- 源码现状：`src/freegraph/_stategraph.py:137/432-433/1307/1358-1370`（defer 接受 +
  记录 + 告警）· `src/freegraph/runtime/defer_channels.py`（:22 分工登记 · :65/:261 载体 ·
  :84-119 `finished` 通道级语义）· `src/freegraph/runtime/__init__.py:35-55`（分工注释）·
  `src/freegraph/runtime/superstep.py:147-153`（纯边触发 · 裁定 3）/ :1328-1340（SC-027 ③
  注记）· `src/freegraph/runtime/channel.py:176`（ABC `finish()` 钩子）。
- 上游 `langgraph` **1.2.11**（`.venv` 实装 · 2026-12-11 核实）：锚点见 §7。
- 宪法：原则 XI（上游有 ⇒ 照抄 · 实测支撑）· XII（最优设计 / 破冻结面三条）· IV（可诊断性）。
- 发起者 v1.0 大圆满定义（2026-12-11 · 本文件 §0）：定义① runtime 全对齐 = 本 feature 判据。

---

## 给 `/speckit.specify` 的执行提示

1. **先读**：COMPAT B28F1 行 + 步 16/8/9/10 注记 + 立项书 §4.6 defer 行 + 上游文档镜像
   `use-graph-api.md:1400-1430`（defer 语义五条）+ `specs/b5f1-channels/contracts/
   channel-contract.md` §8 + `specs/b7f1-superstep-loop/` 契约 §5.5 +
   `src/freegraph/runtime/defer_channels.py` + `_stategraph.py:1355-1375`（告警段）+
   上游 `state.py:1520-1575` / `last_value.py:81-150` / `_algo.py:325-343`。
2. **上游取证口径**：defer = 「上游有 ⇒ 照抄」（原则 XI **SAME 主调** · 非自研区）；
   语义断言 MUST 实测（执行时机 / 次数 / 输入值 / 多源可用性 / Send 直触发 / 边缘交互）；
   行号锚点以 `.venv` 实装 1.2.11 为准（本提示词锚点已 2026-12-11 核实）。
3. **决策点预登记**（clarify 轮候选）：① defer 门在**纯边触发模型**内的接线方式
   （MUST NOT 破裁定 3）；② `NamedBarrierValueAfterFinish` 可用性语义（全源 vs 任一源 ·
   实测钉死）；③ Send 直触发的精确时序（哪一轮执行）；④ defer × interrupt / resume /
   time-travel / recursion_limit / streaming 边缘语义；⑤ B15F1 `finished` 位承接核验
   缺口的处理方式（补齐 = 已登记增量）。
4. **规模纪律**：行数预算如实登记（建议 ~900 行 · 2–3 人日 · 立项核实）；MUST NOT
   削减判据换行数。
5. **命名**：spec 目录 `specs/b28f1-defer-global-finalizer/`；差分 / 测试文件前缀
   `test_b28f1_*`。
