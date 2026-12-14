# B9F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B9F1 spec（`Command` 原语 · M1 已交付 · 2026-11-11 基线 ·
> `goto` / `update` / 命令列表运行期语义 · 承接条款 H-1…H-4 · 下游承接 D-1…D-3 ·
> 裁定 1…27 · FR 至 FR-032 · SC 至 SC-025 · US3「`Command.PARENT` 被识别但不越界」
> 为 **v1 无子图时代旧判词**）做「**`Command.PARENT` claim/delivery 语义兑现
> （W1 · 串行步 23）· v1.0 runtime 完整性**」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **背景一句话**：B27F1（2026-12-15 · 串行步 22 ✅）已交付 **载体**——
> `ParentCommand` 符号（契约层 49 → 50）+ 子图语境冒泡 + `parent_frame_ns` +
> ns 载体（`runtime/_ns.py`）；**本增量兑现语义**（claim/delivery · 上游
> `_retry.py:618-631` 母版）并销 COMPAT :42 行（Q1 = A · **不重复销账**纪律：
> B27F1 只销「载体」· 本步销「语义兑现与端到端验收」）。
>
> **执行前必须确认 active feature 是 B9F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b9f1-command-primitive` 结尾。
> `.specify/feature.json` 已切到 B9F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B9F1（`Command` 原语 · M1 已交付 · 前置 B7F1 / B1F1 · 后继 B12F1 / B10F1
等 · 本增量对应 COMPAT 串行步 23）** 的现有 spec 做一次**增量修订**：让
`Command.PARENT` 从「载体已就位」走到「**语义兑现**」——子图语境节点返回
`Command(graph=Command.PARENT)` 时，其 `update` **投递到父图状态**（上游真能力 ·
B27F1 差分 D-13 上游投递母版已实证），并按 **v1.0 圆满定义**收口三条 PARENT 系
失败信号判词。依据：

- **`COMPAT.md` 的 B9F1 行**（:42 ·「`Command.PARENT` 兑现（依赖 B27F1）」+
  2026-12-15 B27F1 载体注记 ·「**claim/delivery 语义与端到端验收仍归本步**」）；
- **串行步 23**（:108 · 前置 = 步 22 **B27F1 ✅ 已交付**（2026-12-15））·
  **依赖边**（:148 · B27F1 → B9F1/B10F1/B22F1 三下游解锁注记）；
- **`Command` 机读行**（:164 · 语义段三段：① 根图 V-14（已签「异常类型不同、
  语义等价（都失败）」）② 子图 = 上游真能力（B27F1 已销「能力缺口」为
  **载体级**）③ `goto="__parent__"` STRICTER）· 功能域 C 行（「PARENT 语义
  兑现归 B9F1」）；
- **B27F1 的指名承接（W1）**（`specs/b27f1-subgraph/tasks.md` W1 ·
  `harness/features/B9F1_Command原语.md` 文末「下游承接（B27F1 → 本
  feature · 2026-12-15 · 只接线）」节 · `specs/b27f1-subgraph/spec.md`
  **Q1 = A 冻结裁定** · `contracts/subgraph-runtime-contract.md` I-7）：
  「MUST 按 FR-018/R-6 载体口径兑现 `Command.PARENT` **claim/delivery 语义**
  （`ParentCommand` 符号 + `parent_frame_ns` + 冒泡通道已就位 · **MUST NOT
  重造 ns 载体**）」；
- **v1.0 圆满定义**（发起者 · 见 §2）。

即：

1. **claim/delivery 主体**——子图语境 `Command(graph=Command.PARENT)` 的
   `update` **投递父图状态**（上游母版 `langgraph/_internal/_retry.py:618-631`
   · clarify 轮 MUST 重核行号 + 实跑钉死行为）；**载体零重造**（`ParentCommand`
   / `parent_frame_ns` / `runtime/_ns.py` 装配式直接复用）；
2. **配套面判定**（clarify 轮对上游**实跑 + 源码双证**后写死 · 不得猜）：
   投递 update 的**键过滤口径**（父图 schema 过滤 vs `InvalidUpdateError` 同路径
   ——H-2「同一条写入路径」纪律的跨图延伸）· 投递产物在 **stream 事件流**中的
   形态（父 ns updates 信封？）· 投递写入的 **checkpoint ns 归属**（父层快照）·
   与 **interrupt/resume** 的交互（D-2 边界：`Command.resume` 运行期行为归
   B10F1 · 本增量 MUST NOT 改写）· **多层嵌套**（孙子图 PARENT ⇒ 只投**直接
   父图** · 逐跳合成 · MUST NOT 造远程跳转）· 与**命令列表**形态的共存；
3. **三条 PARENT 系失败信号判词的处置**（Q2/Q3 · 均为**已签判词**——保持 or
   对齐须走完整程序）：根图语境 V-14 / `Send(node="__parent__")` V-19（B27F1
   已撤子图语境 V-20 blanket 拒绝）/ `goto="__parent__"` STRICTER；
4. **验收载体**——差分对上游**投递行为实跑对照**（D-13 从「DIFF 登记」升级为
   **值对拍**的窗口）+ e2e + `harness/verification/B9F1/` 同批 + demo B 组扩展；
5. **v1.0 完整性审计**——按 §2 定义审计 B9F1 的 runtime 缺口；**不允许**把任何
   runtime 项写成「留给 v2」；每条缺口给 **v1 owner**。

本次**只在 spec 层面工作**：

- 修改 `specs/b9f1-command-primitive/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B9F1 行 :42 状态 · 串行步 23 :108 · `Command`
  机读行 :164 语义段② 销账措辞 · 功能域 C 行）/ 上游与下游 feature spec
  （**B10F1**（D-2 `resume` 边界复核 · W2）/ **B22F1**（W3 · 无直接耦合 · 核对）
  / **B30F1**（W4 · async 子图变体镜像面）/ **B25F1**（W5 · 最终验收覆盖子图））/
  `specs/b27f1-subgraph/`（W1 状态回填）/ `harness/verification/B9F1/acceptance.py`
  + `manual-verification.md`（**同批同步 —— 承接义务 ②**）/ `plan.md` /
  `tasks.md` 的后续回溯修订义务；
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

> **B9F1 在其中的位置**：`Command.PARENT` 是「**可被调用**」的**图间协同原语**
> ——父子图（multi-agent / 分层编排）是上游 runtime 的核心形态（durable execution
> + HITL 的跨图延伸）；没有 claim/delivery，子图只是**只进不回**的黑盒（B27F1
> 载体级 = 半程）。同时投递产物进入 **stream 事件流**（可视化三点中 **②事件流
> 导出** 的数据面：父 ns 的 updates 信封是第三方平台消费父子协同的唯一窗口）。
> runtime 能力跟踪（定义 1）⇒ 本增量是「对齐上游全部 runtime 能力」的串行一步
> （步 23），后继步 24 B10F1（W2 · resume map）接多中断。
> **参考** `harness/reports/图框架的行业定位.md`（§0-1「80% 价值在运行时」/
> §2.1 可视化三层 / §3 图框架提供哪一层——IDE 边界与「数据面优先」的论据）。
> ⚠️ 该报告的旧定位已被 **COMPAT.md 的 v1 圆满清单**
> （2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 + 发起者本定义为准；报告仅取
> 分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B9F1 行**（:42 · 含 2026-12-15 载体注记）、**B27F1 行**（:59 ·
   交付全集）、§4.1 **串行步 22**（✅）与**步 23**（:108）、**依赖边**（:148）、
   **`Command` 机读行**（:164 · 语义段三段 + B27F1 补注）、**功能域 C 行**、
   §0 已对齐基线、`## v1 圆满清单` 的设计决定（v2 取消 / runtime 第一目标 /
   可视化三点 / **缺组件不 pip** / 数据可导出可被调用 = 圆满）
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净 /
   V 人工验收 / VII 契约冻结（v1.8.0 破冻结面三条 + 跨 feature 承接接线通则）/
   VIII 证据与术语纪律 / X 兼容矩阵 + 署名头 / XI 上游优先（逐字 · 含怪癖 ·
   不抄依赖 · 版本重核实）/ XII 最优设计**；尤其 **v1.11.0**（判据级追溯 +
   冻结断言清单实测化）· **v1.14.0**（拆分而不删）· **v1.18.x**（追认计数口径））
3. `specs/b9f1-command-primitive/spec.md`（**旧基线** · 958 行 · 承接条款
   H-1…H-4 · 下游承接 D-1…D-3 · 裁定 1…27 · FR 至 FR-032 · SC 至 SC-025 ·
   **US3「`Command.PARENT` 被识别但不越界」= v1 无子图时代旧判词** · Session
   Q2「分开报错」裁定（:63-69 · V-14 文案诞生处）· :139「freegraph 无 `graph=`
   字段」= **P3 对齐前旧口径**）+ `contracts/` + `checklists/`
4. **B27F1 承接母版**（本轮直接输入）：`specs/b27f1-subgraph/spec.md`（**Q1 = A
   冻结裁定** + FR-018/R-6 载体口径）· `contracts/subgraph-runtime-contract.md`
   （I-7 载体契约）· `tasks.md`（**W1** 条目）·
   `harness/verification/B27F1/manual-verification.md`（**§6.1-②** `ParentCommand`
   结构 DIFF（⊂ `FreegraphError` vs 上游 ⊂ `GraphBubbleUp`）· **§6.5** V-20
   处置（子图语境 blanket 拒绝已撤 ⇒ V-19 面）· §5.3 差分 D-13/D-13b 判词）·
   `tests/differential/test_b27f1_subgraph_parity.py`（D-13 上游投递母版断言）
5. `specs/b10f1-interrupt-resume/spec.md`（**边界参照**：D-2 `Command.resume`
   运行期行为归 B10F1 · 本增量投递与 resume 的交互 MUST NOT 越界改写）
6. 上游源码（**行号 MUST 在 clarify 轮重新核实** · 2026-12-15 B27F1 探针轮已核
   的初值如下）：
   - `langgraph/_internal/_retry.py:618-631`（**claim/delivery 母版**——子图节点
     `Command(graph=PARENT)` 的投递路径；clarify 轮 MUST 重读全逻辑 + 实跑钉死）
   - `langgraph/graph/state.py:1761`（`_normalize_command` 对位——freegraph
     B27F1 已在同位抬 `ParentCommand`）
   - `langgraph/pregel/_io.py:56-59`（**根图输入侧 `Command(PARENT)` 母版**——
     上游 = `ParentCommand` 冒泡至调用方；B27F1 探针 2026-12-15 实证）
   - `langgraph/errors.py:129-134`（`ParentCommand(GraphBubbleUp)` · `args` =
     `tuple[Command]`）
   - **`Send(node="__parent__")` 上游路径**（= warning + 忽略 · 无 claim 路径 ·
     B27F1 探针实证；clarify 轮重核 warning 文案与落点行号）
   - **投递行为的实测项**（MUST 实跑 · 不得只读源码）：投递 update 的键过滤
     形态 / 未知 key 行为 / stream 事件流形态 / checkpoint 归属 / 多层嵌套逐跳
7. `harness/proposals/立项书.md`：**§4.6 子图行**（:343 · 「PARENT 语义兑现 =
   步 23 B9F1 · Q1 边界 · C26 运行期载体 = B27F1」注记）· §5.2 B9F1 行
8. `harness/reports/图框架的行业定位.md`（可视化三层 / 数据面 / IDE 边界 ——
   圆满定义镜头的分析框架；**旧定位已被 COMPAT v1 清单取代**）
9. 当前代码 / 工件（只读）：`src/freegraph/runtime/superstep.py`
   （`_normalize_command` · V-14 raise 点 · 子图语境 `ParentCommand` 抬升点）·
   `src/freegraph/runtime/_fanout.py`（`validate_send` V-19/V-20 现状）·
   `src/freegraph/runtime/_ns.py`（`parent_frame_ns` · ns 装配式 —— **W1 红线：
   复用零重造**）· `src/freegraph/contracts/errors.py`（`ParentCommand`）·
   `tests/facade/test_b27f1_send_parent.py`（**负向守卫**：根图 V-14/V-20 判词
   不翻转 · 本轮改动若触这些判词 = 破已签冻结面）·
   `harness/verification/B9F1/`（既有验收面）· `harness/verification/B27F1/`
   （acceptance A1…A8 母版）· `harness/features/B9F1_Command原语.md`（文末
   「下游承接（B27F1 → 本 feature）」节）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 代码 / 文档现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11 / B27F1 增量） | 处置 |
|---|---|---|
| US3「`Command.PARENT` 被识别但不越界」（v1 无子图时代：显式失败点名 `__parent__`） | B27F1 已交付**载体**（子图语境 `ParentCommand` 冒泡 · 契约层 50）· 本增量兑现**语义**（claim/delivery） | US3 标注历史 + 增量节重写 PARENT 语义（拆分而不删） |
| spec :139「上游另有 `graph=` 字段 ⇒ freegraph **无此字段**」 | **2026-11-12 P3 对齐已交付**四语义槽 `goto`/`update`/`resume`/`graph` 同名同义（COMPAT :164） | 该行标注 P3 前历史口径 |
| spec Q2 裁定（:63-69）「`Command.PARENT` ⇒ 单独报错（『本版本还没实现子图』）」 | 报错**形态**保留与否 = Q2 决策点；**理由已变**（不是「没实现子图」——子图已有；根图语境 = 无承接方 + 已签判词） | Q2 拍板写死；若保持 V-14 ⇒ 理由注记更新 |
| 「无子图 / 子图属 v2」类措辞（若 spec 残留） | **v2 已取消**（2026-11-26）· 子图 = **B27F1 已交付**（2026-12-15） | 增量节按 v1 圆满清单重读 |
| V-20「PARENT 载体一律拒绝」（B9F1 M1 时点判词） | **B27F1 已撤子图语境 blanket 拒绝**（⇒ V-19 显式失败面 · manual-verification §6.5 已签署） | 本增量 **MUST NOT 回退**该撤销；根语境 V-20 raise 保持 |
| 旧版本口径计数 | **现行口径**：门面 **11** / 契约层 **50** / runtime **32** / COMPAT 机读段 **57** 行 · 差分基线 3835 passed / 17 skipped | 增量节按现行口径重读 |
| 「载体已就位 = PARENT 完成」误读 | **Q1 = A 冻结裁定**：B27F1 只交付载体级（冒泡信号）· **claim/delivery 与端到端验收 = 本步**（COMPAT :42 不重复销账纪律） | 本增量的存在意义即此 |

### 5. B9F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B9F1 行（:42 · 串行步 23）与 v1.0 圆满定义：

1. **claim/delivery 主体**：子图语境 `Command(graph=Command.PARENT, update=...)`
   ⇒ `update` 投递**直接父图**状态（上游母版 `_retry.py:618-631` · 实跑钉死）；
   **载体零重造**（`ParentCommand` / `parent_frame_ns` / `_ns.py` 复用 · W1 红线）；
2. **配套面写死**（逐项上游实跑 + 源码双证）：键过滤口径（H-2「同一条写入
   路径」纪律的跨图延伸 vs 上游实际形态 · Q4）/ stream 父 ns updates 信封形态 /
   checkpoint 写入归属父层 ns / 与 interrupt·resume 交互（D-2 边界不越界）/
   多层嵌套 = **单跳逐层合成**（MUST NOT 造远程跳转 · H-1「MUST NOT 另造第三种
   跳转语义」同款纪律）/ 命令列表中含 PARENT 命令的归并；
3. **三条失败信号判词处置**（Q2/Q3 · 已签判词——保持 or 对齐须走破冻结面全
   程序 + 追认）；
4. **契约面预期 = 零新增**（`ParentCommand` 已就位 · G7 恒 50；若实现需要新
   L1 符号 ⇒ 只增不改 + 登记 + COMPAT 口径回填 · 尽量论证为零）；
5. **差分与验收**：D-13 从「DIFF 登记（上游投递 vs freegraph 载体）」升级为
   **投递行为值对拍**（上游实跑 · 缺席即 skip 纪律）；根图负向守卫
   （`test_b27f1_send_parent.py` 判词按 Q2/Q3 处置——若保持 ⇒ 逐字不动）；
   demo B 组扩展（PARENT 端到端用例）；`harness/verification/B9F1/` 同批；
6. **下游承接登记**：**B10F1**（W2 · resume map 与投递交互的边界复核）·
   **B30F1**（W4 · async 子图变体镜像面）· **B25F1**（W5 · 最终验收覆盖子图）
   ⇒ 「立项 / 补做时核对承接」注记 + `harness/features/README.md` 登记 +
   对应提示词初稿承接注记。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点；只问下面这些「上游有多个可选形态 / 与现有冻结面或
宪法冲突 / v1.0 圆满定义需要拍板」的点。

#### Q1. 范围边界（claim/delivery 主体 + 配套面 + 多层嵌套）

上游 claim/delivery 是**单跳**语义（子图 ⇒ 直接父图）。配套面（stream 信封 /
checkpoint 归属 / resume 交互 / 命令列表共存）若全部纳入，本增量范围较大；若
只交付「invoke 路径投递」，stream/持久化面会留悬空账。

- **A（推荐）**：**单跳投递全链**——claim/delivery 主体 + 配套面（stream 父 ns
  updates 信封 / checkpoint 写父层 ns / resume 交互判定 / 命令列表共存）**一次
  做完**（每面独立可验收 · 配套面形态全部上游实跑钉死）；**多层嵌套 = 单跳
  逐层合成**（孙子图 PARENT 只投直接父图 · MUST NOT 造远程跳转）；**根图语境
  判词不在本问**（Q2）。理由：① 悬空的 stream/checkpoint 面 = 死账（违
  「不留死账」纪律）；② 单跳合成与上游行为逐字对位；③ 远程跳转上游无对位物
  （H-1 纪律：MUST NOT 另造第三种跳转语义）。
- **B**：只做 invoke 路径投递 + 登记配套面余量（生效条件表）——「每步独立可
  验收」但留下 stream/checkpoint 悬空账 · 不推荐。
- **C**：连远程跳转（跨多层直达根）一起做——上游无对位物 · 违 H-1 · 不推荐。
- **D**：自定义组合（你指定）。

#### Q2. 根图语境判词（V-14 保持 vs 对齐上游 `ParentCommand` 冒泡）

上游根语境 = `ParentCommand` **冒泡至调用方**（`_io.py:56-59` 母版 · 消费方 =
LangGraph Server 平台层）；freegraph = `NotImplementedError`（V-14 · 已签
「**异常类型不同、语义等价（都失败）**」· COMPAT :164 段①）。

- **A（推荐）**：**保持 V-14 一字不改**——① 已签判词「都失败、语义等价」成立
  · 翻转 = 破冻结面全程序（登记 + 回溯 + 追认）收益仅「异常类型对齐」；
  ② freegraph 无 `GraphBubbleUp` 家族（结构 DIFF ② 已签）· 无平台层消费方
  （上游冒泡的下游 = LangGraph Server · 平台向 · 全免费宗旨对位 B7F3 X-7 同款
  纪律）；③ 根图 `PARENT` 在 freegraph 语义 = **编程错误**（无承接方）· 显式
  失败更利于排错。若选 A ⇒ spec 只更新 V-14 的**理由注记**（「没实现子图」→
  「根语境无承接方 + 已签判词」· 判词本体不动）。
- **B**：对齐上游（根语境改抬 `ParentCommand`）——用户/外部编排器可 catch 做
  处理（「可被调用」的一点价值）；但破 V-14 已签判词 + 既有负向测试全批翻转 +
  追认包扩容。
- **C**：自定义（你指定）。

#### Q3. `Send(node="__parent__")` 与 `goto="__parent__"` 的失败信号（STRICTER 保持 vs 上游怪癖照抄）

上游两条都是 **warning + 静默忽略**（Send：无 claim 路径 · goto：静默忽略 ·
B27F1 探针 2026-12-15 实证 · D-13b / COMPAT :164 段③）；freegraph 两条都是
**显式失败**（V-19 / STRICTER · 已签判词）。⚠️ 此处存在原则 XI「怪癖照抄」与
「已签更严判词」的**张力**——已签判词优先（判据只可更严）。

- **A（推荐）**：**保持两条显式失败**（V-19 + STRICTER 判词一字不改）——
  上游「忽略」= **静默数据丢失**（用户写了 PARENT 意图、图照常跑完、什么都没
  发生）· freegraph「非法输入显式失败」口径 = X-1/X-4 先例同款纪律；spec 登记
  「怪癖不照抄的理由 = 已签更严判词 + 静默丢失风险」（原则 XI 的例外通道 =
  判据只可更严）。
- **B**：照抄上游怪癖（warning + 忽略）——破两条已签 STRICTER 判词 + 静默
  丢失语义进入内核 · 不推荐。
- **C**：自定义（你指定）。

#### Q4. 投递 update 的键过滤与未知 key 口径

H-2 承接条款（B7F1）冻结了「`Command.update` 与普通返回值走**同一条写入路径**
（逐 key 归约 · 未知 key ⇒ `InvalidUpdateError`）」——但那是**图内**语义；
**跨图**投递（子 → 父）时父图 schema 的过滤形态上游须实证（父图无该 key 时：
过滤丢弃？`InvalidUpdateError`？父通道 reducer 直用？）。

- **A（推荐）**：**clarify 轮以上游实跑为准钉死**（不预设）——预期形态 = 投递
  update 经**父图通道语义**归约（父图无该通道 ⇒ 按上游实测写死 · 若上游 =
  静默过滤则登记 DIFF 或按已签更严口径处置，二选一在 clarify 轮定）；同时
  **图内路径（H-2）逐字不动**。理由：① 原则 XI「行为断言 MUST 实测」；
  ② H-2 冻结面不破；③ 跨图口径无先例 · 预设 = 猜。
- **B**：直接套用图内口径（未知 key ⇒ `InvalidUpdateError`）——与上游可能
  分叉（须实跑后确认 · 若分叉则违上游对位）。
- **C**：自定义（你指定）。

#### Q5. 差分与验收的深度

上游投递行为**可实跑**（B27F1 探针已实证投递母版 · `langgraph 1.2.11` 已装）。

- **A（推荐）**：**三层**——① **投递行为实跑对照**（同一「子图节点返回
  `Command(PARENT)`」图在两侧各跑一遍 ⇒ 父终态 / stream 信封 / checkpoint 归属
  逐项值对拍 · D-13 升级为值对拍 · 缺席即 skip 纪律保留）；② **回归**（既有
  goto/update/命令列表/resume 判据**逐字不变**恒绿 + 负向守卫按 Q2/Q3 处置 +
  零依赖门禁）；③ **冻结面审计**（ns 载体零重造 · V-14/V-19/V-20 判词按裁定
  处置 · 契约层 50 恒定论证）。判词三态 · **假 SAME == 0**。理由：投递是运行期
  行为 · 源码参照不足以定值语义（B7F3 Q5 同款论证）。
- **B**：只做单测（不对上游实跑）——投递语义失去上游锚定（违原则 XI）。
- **C**：自定义组合（你指定）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B9F1 Command.PARENT claim/delivery 兑现（增量 · W1 · 串行步 23）`；
   旧 `## Clarifications` / 承接条款 H-1…H-4 / 下游承接 D-1…D-3 / 裁定 1…27 /
   FR-001…FR-032 / SC-001…SC-025 / 用户故事（尤其 **US3**）/ `## Upstream
   Parity` **保留**，但逐条标注哪些是历史、哪些被本增量替代或**补充注记**
   （US3 与 :63-69 Q2 裁定：判词处置按 Q2/Q3 · 理由注记更新）；增量 FR 编号
   **续接 FR-032**（或按 B14F1/B15F1/B7F3 增量段惯例另起 —— clarify 轮写死）；
   裁定编号续接 27；SC 续接 SC-025；X 编号续接本 spec 既有最大；
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 对跑场景），至少覆盖：
   - 子图语境 `Command(graph=PARENT)` 投递父状态（父终态值对拍 · 多层嵌套
     单跳合成 · 命令列表共存）；
   - 配套面（stream 父 ns 信封 / checkpoint 父层归属 / resume 交互判定 ——
     按 clarify 轮实跑结果逐面判据化）；
   - 三条失败信号判词处置（按 Q2/Q3 · 保持 ⇒ 负向判据逐字不动；对齐 ⇒ 破
     冻结面全程序 + 既有断言翻转清单）；
   - **载体零重造**（`ParentCommand` / `parent_frame_ns` / `_ns.py` 复用 ——
     结构断言：零新增 ns 装配路径）；
   - **零依赖红线**（投递路径零第三方 import · `dependencies = []` 不变）；
   - **既有冻结面**：图内 goto/update/resume 判据逐字不变 · H-1…H-4 承接条款
     不破 · 契约层 `__all__` 恒 50（或按 §5-4 论证的只增不改）。
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / 平台化再说」；
   每条缺口给 **v1 owner**（本 feature / B10F1 / B30F1 / B25F1 / 登记生效条件的
   后续增量）。
4. **上游证据**：每条上游引用标注版本 + `路径:行号`（§3-6 已给 2026-12-15 探针
   轮初值；clarify 轮 MUST **重新核实**）；行为断言 MUST 有实测支撑——尤其
   `_retry.py:618-631` 的 claim 全逻辑 / `Send(__parent__)` warning 路径 /
   投递键过滤形态（只读源码支撑「形态」类断言，行为断言须实跑）。
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b9f1-command-primitive/spec.md`（本轮落点）
   - `COMPAT.md`（B9F1 行 :42 状态 · 串行步 23 :108 · `Command` 机读行 :164
     语义段② 销账措辞「claim/delivery 已兑现」· 功能域 C 行）
   - `specs/b27f1-subgraph/`（**W1 状态回填** · spec/tasks 承接节）
   - `specs/b10f1-interrupt-resume/spec.md`（D-2 边界复核注记 · 投递 × resume
     交互的归属写死）
   - `harness/verification/B9F1/acceptance.py` + `manual-verification.md`
     （**同批同步 —— 承接义务 ②** · 新闸口/断言 + 覆盖率基线处置）
   - `harness/features/README.md`（B9F1 行状态）+ 下游提示词初稿承接注记
     （B10F1 W2 / B30F1 W4 / B25F1 W5）
   - `src/freegraph/runtime/`（claim/delivery 接线落点 · `superstep.py` /
     `_fanout.py` / `_ns.py` —— 登记给 tasks · 本轮不动）
   - `tests/`（投递行为单测 + 上游实跑对照 + **既有冻结断言扫描清单** ——
     承接义务 ①：会变红的既有断言（尤其 `test_b27f1_send_parent.py` 负向守卫 /
     freeze guards / 计数断言）MUST 在 spec 回溯义务表列全 —— 沙箱实测补全 ·
     宪法 v1.11.0 · **MUST NOT 只凭推理**）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
7. **澄清完成后**：写回 `specs/b9f1-command-primitive/spec.md`；重新校验
   `specs/b9f1-command-primitive/checklists/`（若存在）；在完成报告中列出
   「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B9F1 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 / B27F1 交付事实冲突的
  「现行」MUST（US3 / :139 / :63-69 等旧口径全部完成历史标注或增量替代）；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：claim/delivery 与配套面逐条有上游锚点（`langgraph 1.2.11` +
  `路径:行号` · clarify 轮重核 + 实跑）；三条失败信号判词处置写死；
  **没有「留给 v2」的 runtime 项**；
- **W1 边界守卫**：ns 载体零重造（复用断言判据化）· B27F1 已签判词
  （V-14 / V-20 撤销面 / `ParentCommand` 结构 DIFF ②）处置逐条列明；
- **零依赖红线不破**：投递路径零第三方 import；
- **承接义务三条已登记**：① 既有冻结断言扫描清单（沙箱实测）② acceptance.py
  同批同步 ③ 现行口径重读（门面 11 / 契约层 50 / runtime 32 / 矩阵 57 行）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B9F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B9F1 本增量是 COMPAT §4.1 的**第 23 步**（前置 = 第 22 步
  **B27F1 ✅ 已交付**（2026-12-15 · 载体级））；**后继**：步 24 **B10F1**（W2 ·
  多中断 resume map）→ 步 25 **B22F1**（W3 · xray 渲染消费）→ 步 29 **B30F1**
  （W4 · async 镜像）→ 步 30 **B25F1**（W5 · 最终验收覆盖子图）。
- 参考资料：`harness/reports/图框架的行业定位.md`（运行时 80% / 可视化三层 /
  数据面 / IDE 边界；**注意旧定位已被 COMPAT v1 清单取代**）·
  `harness/docs/oss/python/langgraph/` 官方文档（**subgraphs / multi-agent /
  parent-child 相关散文对照**——尤其 PARENT 语义的用户文档口径）· `COMPAT.md`
  的 B9F1 / B27F1 / B10F1 / B22F1 行 · `Command` 机读行 · 依赖边表。
- **承接义务（现行）**：① 破冻结面的 feature MUST **同批扫描既有冻结断言**
  （B5F1 教训 15 处 / 11 文件 · B27F1 教训：`ParentCommand` 入册牵动 16 处基线
  ——本轮若动判词，扫描面含 `test_b27f1_send_parent.py` / freeze guards /
  计数断言 / 三个 acceptance 脚本）；② MUST **同批同步对应
  `harness/verification/<feature>/acceptance.py`**；③ 引用公开面时按**现行
  口径**重读 —— 门面 **11** / 契约层 **50** / runtime **32** / COMPAT 机读段
  **57** 行。
- **B9F1 增量的既有承接**（已落 `harness/features/B9F1_Command原语.md` 文末
  「下游承接（B27F1 → 本 feature · 2026-12-15 · 只接线）」节）：W1 =
  claim/delivery 语义兑现 · MUST NOT 重造 ns 载体 · 根图 V-14 判词已钉死；
  核对表 = `specs/b27f1-subgraph/` 的 Q1 冻结裁定 + `contracts/subgraph-runtime-
  contract.md` I-7 + manual-verification §6.1-②/§6.5。
