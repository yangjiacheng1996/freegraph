# B34F1 · IDE 接口文档与可运行示例（文档 / 示例 Feature · 终验后收口 · GAP-4 · 图描述交换格式）

> **本文件是 `/speckit.specify` 的提示词初稿。** 执行 `/speckit.specify` 时，
> 把下方「提示词正文」整段作为特性描述传入。
>
> | 项 | 值 |
> |---|---|
> | feature ID | `B34F1` |
> | 所属 功能块 | B34（IDE 接口 / 钩子 / SDK · v1 圆满清单新增 · COMPAT §2 新 feature 表 · **立项书 §5.2 无本行** ⇒ COMPAT v1 圆满清单 = 唯一权威） |
> | 架构层 | **文档 / 示例 Feature**（零 `src/` 改动 · 不新增公开符号 · 消费既有公开 API 面；文档守卫 + 示例验收落 `harness/` 与 `tests/`） |
> | 里程碑 | v1 圆满清单 · **COMPAT 串行步 30**（**2026-12-17 发起者重排**：从步 28 移至**终验之后** · 前置步 = **29 B25F1 终验** + 步 1–28 全部 v1 feature 已交付） |
> | 前置依赖 | **B25F1 终验已通过**（步 29 · **已人工验收通过并签署 2026-12-18**：A6–A9 确定性档 PASS + A10 增量真实模型轮 PASS · 增量终验闭合 · 先终验、后写文档 ⇒ 不返工）+ 全部 v1 feature（最终 API 面冻结：步 1–27 同步面 + **28 B30F1 async**）+ 承接面：B6F1 · B22F1 · B23F1 · B16F1 · B11F1 · B10F1 · B8F2 · B21F1 · B35F1 等（详见 §4） |
> | 后继 | **无**（v1 串行**最后一步** · v1.0 圆满收口文档） |
> | 规模 | 建议 ~600–1,000 行（文档 + 示例 + 文档守卫 · **`src/` 零改动**）· 1–2 人日（**建议值 · 立项核实**） |
> | 建议 short-name | `b34f1-ide-docs-examples` |
> | MVP 必需（★） | **不可砍** —— v1.0 圆满定义「可视化三点」第 **③** 点（「不亲自实现交互式调试 IDE，但必须留下可调用的钩子 / 接口 / SDK」）的**文档化 + 示例化收口**；**GAP-4** 的文档级 owner；**图描述交换格式**的归并 owner；「数据可导出、可被调用 = 圆满」的最后一块拼图 |

---

## 提示词正文

### 0. 治理语境（发起者 v1.0 大圆满定义 · 2026-12-17 重定性决定）

**发起者 v1.0「大圆满」定义（原文要点）**：

1. **runtime 能力是第一目标**（80% 价值）：v1 阶段就必须对齐上游 LangGraph 的**全部
   runtime 能力**，不允许留给后续 v2；并**永远跟踪**上游与同类图框架。
2. **可视化能力三点**：① 图可以导出 mermaid（B22F1 基础面 + 增量簇框 ✅ · PNG 真实
   渲染 B23F1 ✅）；② 运行时事件流数据可导出、能加载到第三方平台（B8F2 + B18F1–B21F1 +
   B35F1 ✅）；③ **不亲自实现交互式调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，
   让后续开发者基于图框架开发出自己的 IDE / RPA 工具。一句话：**数据可导出、可被调用**，
   图框架就算圆满。

**2026-12-17 发起者重定性（本提示词的权威前提 · 拆分而不删）**：

- **B34F1 改为「文档 / 示例 Feature」**：**不新写 SDK 代码**——freegraph 本身就是一个
  图框架 / SDK，**既有公开 API 面已经可被调用**（见 §2 清单）；本 feature 只交付
  **开发者文档 + 可运行示例 + 文档化 JSON schema + 示例级交换格式/重建演示**。
  **`src/` 零改动 · 不新增公开符号 · 不新增依赖**。
- **串行重排至最后一步（步 30）**：从原步 28 移至 **B25F1 终验（重排后步 29）之后**——
  理由 = **先终验、后写文档**：若先写文档，终验发现的问题可能造成文档返工。
  新串行序：… 27 B21F1 → **28 B30F1（async）** → **29 B25F1（终验）** → **30 B34F1
  （文档 / 示例）**。
- **承接口径降读登记**（文档契约 + 示例级闭环 · 详见 §4）：B6F1 裁定 15 的「图描述
  交换格式」以**文档化 JSON schema + 示例级反向构建**闭合（不进入核心 API）；
  B22F1 裁定 10 的 `get_subgraphs` 公开面 = **不公开**（保持内部 · 文档说明）；
  B11F1 GAP-4 以**稳定 JSON schema 文档 + 示例重建 fan-out 5 键**闭合（仍零出站 ·
  `stream(mode="tasks")` 不内联描述符边界保持）。
- **不做边界（永不做）**：交互式 IDE **前端本体**、SaaS / 账号 / 云 UI / 托管 / 多租户
  （COMPAT §3 · 立项书 §12 D2）· 本地 Agent Server（`langgraph-api` Elastic-2.0 不可
  引入 · 立项书 §5.7 · 原则 IX）。
- ⚠️ **行业定位报告旧定位注记**：`harness/reports/图框架的行业定位.md` §2.3 / §6 的
  「交互式 IDE 属 v2（B26）」「占位 PNG / 无子图穿透」等为 2026-11-26 时点取证，已被
  COMPAT v1 圆满清单 + B27F1 / B22F1 / B23F1 / B21F1 交付事实取代——报告仅取**分析
  框架**（§2.1 三层 / §2.2 上游取证 / §3.2 图框架提供哪层 / §4.2 RPA 增益 / §6 结论），
  现状以 COMPAT + 本提示词为准。

### 1. 目标

交付 **v1.0 圆满定义第 ③ 点的文档化 + 示例化收口**（终验通过后以**最终交付面**为准）：

1. **开发者文档**（第三方 IDE / RPA 开发者的接入指南与参考）：
   - **可调用 API 面清单**（最终 API 面 · 含 async）：`freegraph.graph` 门面 ·
     `freegraph.contracts` · `freegraph.observability` · runtime 等——符号数**以终验后实测为准**
     （2026-12-18 B30F1 交付后参考值：门面 11 / 契约层 **52** / runtime 32 / observability 8 / 机读段 **59** 行）；
   - **稳定 JSON schema 文档**：图结构（`Graph` / `Node` / `Edge`）、状态快照/历史
     （`StateSnapshot` / `PregelTask` / `StateUpdate`）、运行时事件（`stream()` 7 mode
     v2 信封 · `stream(subgraphs=True)` · `stream_events()` / `GraphRunStream`）、
     trace 记录与查询（`Span` / `TraceRecord` / `TraceQuery` 结果）——**文档化**（不新增
     代码 API）；
   - **图描述交换格式**（归并自 B6F1 余量 · 裁定 15）：**编辑器友好的可编辑 JSON
     schema 文档 + 反向构建示例**（可编辑 JSON ⇄ 图；节点 callable 由用户以名称映射表
     提供 · 校验失败显式失败）——以**文档化 schema + 可运行示例**闭合（不进入核心 API）；
   - **GAP-4 文档化**：fan-out 任务 **5 必需键**（`producer_task_id` / `target` /
     `send_index` / `timeout` / `arg`）+ 可选 `producer_node` 的**重建公式**
     （`PregelTask.id` / `path` ↔ `TraceRecord.task_id` 的 `fanout` · I-EXPORT-4 关联
     公式）与示例；**不内联 `stream(mode="tasks")`**（B11F1 §C.4 边界保持）；
   - 接入指南：中断 / 恢复（`interrupt` · `Command(resume=)` · 跨层多中断 resume map）·
     时间旅行 / 分叉（`update_state(task_id=)` / `bulk_update_state` / `StateUpdate` /
     `parent_config`）· 本地 trace 查询（`query(TraceQuery)` · 只经公开/查询 API 取数，
     **不得**直连 SQLite / JSONL 文件格式）· OTLP 可选导出（B21F1，注记无直接关系）·
     async 面（B30F1 最终面）；
   - **现状说明**：`get_subgraphs` 保持内部（不公开 · 文档说明上游差异 · B22F1 裁定 10
     生效条件核对结论）；`Runtime` 平台向三字段中 **`heartbeat` 已交付**（B30F1 · 缺省
     no-op），`server_info` / `control` 不交付（X-7 收窄 · 全免费宗旨）；不做 IDE 前端本体 / SaaS。
2. **可运行示例**（候选落点 `harness/examples/B34F1/` · 只依赖标准库 + freegraph ·
   真的能跑）：
   - 第三方 IDE 订阅事件流（`stream` / `stream_events` · 含 async 示例）·
   - 图 JSON 导出 → 编辑 → 反向构建（示例级 · 交换格式）·
   - fan-out 5 键重建（GAP-4）·
   - 状态快照 / 历史 / 时间旅行 / 中断恢复 ·
   - trace 查询（`query(TraceQuery)`）。
3. **文档守卫 / 验收**（`harness/verification/B34F1/` + `tests/` 文档守卫）：
   - 文档存在 / 关键 marker 非空 · 示例 `--help` / 干跑 / 运行通过 ·
     **JSON schema 与实际数据形状对拍**（100% 一致）· 示例不引入禁包 / 不读 env ·
     零出站 · 计数不变（门面 11 / 契约层 **52** / runtime 32 / observability 8 / 机读段 **59**）。
4. **`src/` 零改动**（红线）：不新增公开符号 · 不改冻结面 · 不新增依赖
   （`dependencies = []` · 无新 extra）· `harness/demo/target.py` 零改动。

### 2. 背景与上下文

- **为什么改为文档 Feature**：发起者 2026-12-17 判定「**freegraph 本身就是图框架 = SDK
  类的东西**」——第三方 IDE / RPA 开发者需要的可调用面**已经存在**（公开 API + 7 mode
  事件流 + 状态历史 / 时间旅行 / 中断恢复 + trace 查询 + OTLP 可选面）；缺的是**面向
  开发者的文档与示例**（以及 JSON 数据形状的文档化），不是再造一套新 API。
- **为什么排在终验之后**：先终验（B25F1）确认最终交付面与结论，再按其结果写文档 ⇒
  避免终验发现问题导致文档返工；同时可把 **B30F1 async 最终面**纳入文档。
- **既有公开面（可被调用面 · 终验后口径 · 实测 2026-12-18 B30F1 交付后参考值）**：
  - 门面 `freegraph.graph` **11** 符号（`StateGraph` / `START` / `END` / `Send` /
    `interrupt` / `Command` / `RunConfig` / `get_stream_writer` / `MessagesState` /
    `add_messages` / `get_store`）· 契约层 `freegraph.contracts` **52** 符号 ·
    runtime **32** · `freegraph.observability` **8** 符号（`FileTraceStore` /
    `OtlpExporter` / `SpanProducer` / `SqliteTraceStore` / `TraceRecord` /
    `current_span` / `invoke_model` / `invoke_tool`）· COMPAT 机读段 **59** 行。
  - 图 / 渲染：`get_graph(xray=…)` → `Graph` / `Node` / `Edge` · `draw_mermaid()` ·
    `draw_mermaid_png()`（B23F1 真实渲染 · 内容相关）· `get_subgraphs` 等价物（内部 ·
    不公开）。
  - 事件流：`stream()` 7 mode（`values` / `updates` / `messages` / `custom` /
    `checkpoints` / `tasks` / `debug`）· v2 统一信封（`values` 四键含 `interrupts`，
    其余六档三键 · 全部档另带 `run_id` / `thread_id`）· `stream(subgraphs=True)` 二元
    元组 `(ns, 信封)` · `stream_events(version="v3")` → `GraphRunStream`（`.output` /
    `.values` / `.messages` / `.interrupts` / `.interrupted` / `.subgraphs` /
    `.extensions` · `.subgraphs` 恒空 = B8F2 后续增量 · 文档说明现状）。
  - 状态 / 时间旅行：`get_state` → `StateSnapshot`（8 字段）· `get_state_history` ·
    `update_state` / `bulk_update_state` / `StateUpdate` · `Command(resume=)` ·
    `interrupt`（跨层多中断 resume map by id）· 分支树经 `parent_config` 读取。
  - trace：`Span` 11 字段 · `TraceSink` 3 方法 · `TraceRecord` **14 字段（含 `fanout`）** ·
    `FileTraceStore` / `SqliteTraceStore` / `query(TraceQuery)` · `SpanProducer` ·
    `OtlpExporter`（可选 `[otlp]`）。
  - 持久化：`MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` ·
    `InMemoryStore` / `SqliteStore` / `AsyncSqliteStore` · `Runtime` / `ExecutionInfo`。
  - 异步面（B30F1 · 2026-12-18 已交付）：`ainvoke` · `astream`（7 mode · v2 信封 ·
    `subgraphs=True` 元组）· `astream_events(version="v3")` → `AsyncGraphRunStream`
    （`.output()` / `.values` / `.interrupted()` / `.interrupts()` · `.messages` /
    `.subgraphs` 恒空 · `.extensions` 空 Mapping）· 异步状态四法 `aget_state` /
    `aget_state_history` / `aupdate_state` / `abulk_update_state` · `Checkpointer` 十法
    async（`MemorySaver` / `AsyncSqliteSaver`）· `Store` 六法 async（`InMemoryStore` /
    `AsyncSqliteStore`）· `NodeCancelledError` · `Runtime.heartbeat` · 条件边 async
    callable / 同步鸭子 `Runnable`。
- **JSON 序列化现状**：仅 `TraceRecord.to_jsonable()` 等局部有 JSON 形状；`Graph` /
  `StateSnapshot` / 事件信封 / 查询结果等**没有统一的公开 JSON schema** ⇒ 本 feature
  以**文档化 JSON schema**（从实际数据形状提炼 + 文档守卫对拍）补上；
  **不新增代码 API**。
- **立项书 §5.8**（v1 可视化能力与 Studio 子包接口预留）：§5.8.1 12 项接口 / §5.8.2
  9 项用户可做 / §5.8.3 三缺口已关闭 / **§5.8.4 边界**（v1 不写 UI 代码 · 数据访问边界
  = 只经查询 API / 公开接口取数 · 零出站与本地回环 · 内核不感知 UI）。
- **行业定位报告 §2.1 三层（L1 静态 / L2 运行时可视化 / L3 交互式 IDE）· §2.4 静态图
  不是调试器 · §3.2 图描述交换格式 ⚠️ 部分（归并本 feature · 文档化闭合）· §4.2 RPA
  6 个增益 · §6 定位结论**。
- **GAP-4（B11F1 FR-032）**：交互式 IDE / RPA 工具的可调用钩子 / SDK · owner = B34F1 ·
  判据 = 稳定 JSON schema + 迭代器 / SSE 事件流零出站；第三方进程能订阅任务事件并
  重建 fan-out 任务（5 键齐备）⇒ 本 feature 以**文档 + 示例**闭合（不新增代码面）。
- **上游现状（取证）**：LangSmith Studio 是**需账号 + API key** 的**云端 UI**（本地
  Agent Server 回连 · `studio.md:7,17-18,63`）；`langgraph` 包内零前端资产（立项书 E12）；
  上游无 OSS SDK / IDE 接口文档可照抄 ⇒ 文档以 **freegraph 既有公开 API 实测**为准
  （原则 XI：公开 API 签名能对齐上游的已对齐，文档不得虚构未实现能力）。

### 3. 用户场景

**P1 — 第三方 IDE 开发者照着文档 / 示例接入事件流**
作为 IDE 开发者，我按开发者文档 + 可运行示例，用 `stream()` / `stream_events()`（含
async 面）订阅运行时事件，实时展示执行进度 / 状态变化 / checkpoint / 中断。
- 独立验收：示例脚本 `--help` / 干跑 / 实际运行通过（标准库 + freegraph · 零第三方依赖）。

**P2 — 前端 / 低代码编辑器开发者照 JSON schema 读图 + 编辑 + 反向构建**
作为编辑器开发者，我按**文档化 JSON schema** 读取图结构，修改 JSON 后按**示例级反向
构建**恢复为图（节点 callable 用我自己的名称映射表）。
- 独立验收：文档 schema 与真实数据形状**对拍一致**；示例往返 / 校验失败显式失败。

**P3 — RPA 工具开发者照示例用状态 / 中断 / trace 面并重建 fan-out 5 键**
作为 RPA 工具开发者，我按文档 + 示例调用 `update_state(task_id=)` /
`bulk_update_state` / `StateUpdate` / `Command(resume=)` / `query(TraceQuery)`，并按
**GAP-4 公式**从事件 + `TraceRecord.fanout` 重建 5 必需键 + 可选 `producer_node`。
- 独立验收：示例可复现重建 5 键（100%）；不内联 `stream(mode="tasks")`。

**P4 — 维护者：文档守卫防漂移**
作为维护者，我希望文档 / 示例与最终 API 面一致（终验后冻结），由自动守卫核验。
- 独立验收：文档守卫（存在 + 非空 + marker）· 示例可跑 · schema 对拍 · 计数 / 冻结面 /
  `src/` diff 断言全绿。

**P5 — 可发现性**
作为新用户，我从 `README.md` 能找到 IDE / RPA / SDK 开发者文档与示例入口。
- 独立验收：README 入口链接存在（文档索引可达）。

### 4. 现状与承接核对清单（重排后逐条核对 · 宪法 v1.8.0 承接通则）

| # | 来源 | 登记内容 | 2026-12-17 重定性核对结论 |
|---|---|---|---|
| 1 | COMPAT :66（B34F1 行 · §2 新 feature） | 原：候选 `GraphIntrospection` 协议 + 稳定 JSON schema + SSE / 迭代器事件流 + `get_state_history` / `update_state` 稳定 API；零出站、可被第三方进程调用；事件流可重建 fan-out 5 键（GAP-4）；图描述交换格式归并（B6F1 余量） | **= 文档 / 示例 Feature**（零 `src/` 改动 · 不新增公开符号）· 重排至**步 30（终验后）**· 原「新协议 / SSE / 新 API」候选**不采用** |
| 2 | COMPAT §4.1（重排后 步 28/29/30） | 步 28 B30F1（async）· 步 29 B25F1（终验）· 步 30 B34F1（文档 / 示例 · 最后一步） | 以重排后序为准；旧步号按 COMPAT 重排注记历史重读 |
| 3 | COMPAT :142-144（依赖边） | `B7F3 + B8F3 → B31F1 · B34F1`（X-7 参照）· `B8F2 → B34F1` · `B16F1 → B34F1` | 保持（文档消费这些公开面）；另增 `B30F1 · B25F1 → B34F1`（终验后 · 吸收最终 API 面 + 终验结论） |
| 4 | **B6F1 增量 §4 / 裁定 15**（2026-12-13） | 图描述交换格式（可编辑 JSON schema + 反向构建 · 行业报告 §3.2 缺口）= owner = B34F1 归并 · 立项时闭环 · 不留 v2 | **文档化闭合**：文档化可编辑 JSON schema + 示例级反向构建（不进入核心 API）· 拆分而不删重读 |
| 5 | **B22F1 增量 / 裁定 10**（2026-12-16） | `get_subgraphs` 公开面 = B34F1 SDK 候选 + 生效条件「B34F1 立项时核对承接」· 上游签名母版 `langgraph/pregel/main.py:1076-1113` | **生效条件已核对 = 不公开**（保持内部 · 文档说明上游差异 · 不新增公开符号） |
| 6 | **B23F1 真实渲染增量**（2026-12-17 · 串行步 26） | 若复用 SVG 静态视图 MUST 用 renderer-contract §6.3 `data-*` 标识 · `data-cluster-id` 消费口径 · `draw_mermaid_png()` 真实渲染（内容相关 · 零参保持） | **文档化**：接入指南写明 `data-*` / `data-cluster-id` 消费口径（示例/文档不另造私有 JSON · 不改 SVG 结构）· 无代码消费方 |
| 7 | **B16F1 D-07**（2026-12-11） | SDK / IDE 接口面 MUST 消费 `bulk_update_state` / `StateUpdate` / `update_state(task_id=)` 公开面；MUST NOT 要求私有接口；分支树经 `parent_config` | **文档化**：文档与示例只使用公开面（禁止私有接口）；分支树说明 |
| 8 | **B11F1 GAP-4（:1410）/ §C.4 边界** | 稳定 JSON schema + 迭代器 / SSE 事件流零出站；第三方进程能订阅任务事件并重建 fan-out 任务（5 键齐备）；`stream(mode="tasks")` 不内联描述符；完整重建 = `PregelTask.id` / `path` join `TraceRecord.task_id` 的 `fanout` | **文档 + 示例闭合**（稳定 JSON schema 文档化 + 示例重建 5 键 · 不内联 · 零出站保持） |
| 9 | **B10F1 增量**（2026-12-16 · 串行步 24） | `interrupt` / `Command(resume=)` / 跨层多中断 resume map（by id）= 可调用原语 | **文档化**（接入指南 + 示例） |
| 10 | **B7F3 / B8F3 · X-7** | `Runtime` 平台向三字段：`heartbeat` 已交付（B30F1 · 缺省 no-op）· `server_info` / `control` 仍不交付 · 平台化立项时核对 · 不留 v2 措辞 | 文档说明现状（`heartbeat` 如实文档化 · 不承诺 `server_info` / `control` · 不留 v2 措辞） |
| 11 | **B8F2** | `stream_events` 只承载 v3 · `GraphRunStream.subgraphs` 恒空（owner = B8F2 后续增量）· `.messages` 恒空 | 文档说明现状（不承诺填补） |
| 12 | **B21F1 增量 §9**（2026-12-17） | B34F1（步 28 · IDE SDK）与 OTLP 导出无直接关系 · 注记即可 | **无直接关系**注记（OTLP 文档已有 README 章节 · 本 feature 仅交叉链接） |
| 13 | **B25F1 终验**（重排后步 29） | 终验通过 ⇒ 其结论 / 最终交付面 = 文档的权威输入 | 终验结果先行（先终验、后写文档 · 不返工） |
| 14 | **B30F1 async**（重排后步 28 · ✅ 2026-12-18 已交付） | 异步最终 API 面：`ainvoke` / `astream` / `astream_events`（`AsyncGraphRunStream`）/ 异步状态四法 / `Checkpointer` 十法 async / `Store` 六法 async / `NodeCancelledError` / `Runtime.heartbeat` / 条件边 async callable + 同步鸭子 `Runnable` | 文档覆盖 async 最终 API 面（以实际交付为准 · 未交付项不写入 · `aget_subgraphs` 不属 freegraph 公开面） |
| 15 | 立项书 §5.8.4 + COMPAT §3 | v1 不写 UI 代码 · 不做前端本体 / SaaS / 账号 / 云 UI；数据访问边界 = 只经公开 / 查询 API 取数；内核不感知 UI | 文档 Feature 遵守同一红线 |

### 5. 上游锚点候选（`langgraph 1.2.11` · ⚠️ specify 轮 MUST 逐条重核 · 不得沿用）

| 语义点 | 候选锚点（重核后写入 spec） |
|---|---|
| `get_subgraphs`（**不公开** · 仅文档说明差异） | `langgraph/pregel/main.py:1076-1113`（2026-12-17 重核：`get_subgraphs(*, namespace=None, recurse=False)`；`aget_subgraphs` 紧随其后） |
| `get_graph(xray=...)` / `draw_mermaid()` / `draw_mermaid_png()` | `langgraph/pregel/main.py:845` 区段 · `use-graph-api.md:2316-2464`（B22F1/B23F1 既有锚点 · 重核） |
| `stream` / stream modes / v2 信封 | `B8F2` spec · `pregel/main.py:2655` 区段 · `streaming.md:88-100` · `types.py`（`StreamPart`） |
| `stream_events` / `GraphRunStream`（v3 投影） | B8F2 增量 · 上游 `langgraph/stream/run_stream.py:37`（`@beta`）· `.subgraphs` 恒空现状 |
| `get_state` / `get_state_history` / `update_state` / `bulk_update_state` | `langgraph/pregel/main.py:1392` / `:1480` / `:2515` / `:1590` · `StateUpdate` `types.py:631-634` · `StateSnapshot` `types.py:683-701` · `PregelTask` `types.py:637-646` |
| `interrupt` / `Command(resume=)` | `langgraph/types.py:851` · `types.py:821-824` · `pregel/_loop.py:910-919` |
| Studio（SaaS · 需账号 + API key） | `harness/docs/oss/python/langgraph/studio.md:7,17-18,63` · `立项书.md` E12（langgraph 包内零前端资产） |
| 上游**无** IDE / SDK 接口文档对应物 | 属**必须自研区 ③**（文档 / 示例面自由设计 · 但引用的公开 API 形状 MUST 与 freegraph 实测一致） |

### 6. 硬性约束（继承仓库现行纪律 · 逐条 MUST）

- **零 `src/` 改动（核心红线）**：本 feature 是文档 / 示例 Feature ⇒ **MUST NOT** 修改
  `src/freegraph/**`；**不新增公开符号**（门面 11 / 契约层 **52** / runtime 32 /
  `observability.__all__` 8 / COMPAT 机读段 **59** 行 = 2026-12-18 B30F1 交付后参考值 · **以终验后实测为基准 · 本 feature 零改动 ⇒ 计数与终验时点一致**）；**MUST NOT** 改冻结面
  （`Span` 11 / `TraceSink` 3 / `TraceRecord` 14 / `TraceQuery` 5 / `RunConfig` 9 /
  `PregelTask` 7 / `StateSnapshot` 8 / `StateUpdate` 3 / `Command` / `Send` / `interrupt` 等）。
- **零依赖红线**：`dependencies = []` 不变 · **零新增依赖** · 零新增 extra（`[otlp]`
  仍是 v1.0 唯一具名例外 · 宪法 v1.17.0）；示例只用标准库 + freegraph；不得 import
  `langchain*` / `langsmith` / `langgraph*`。
- **零出站红线**：示例 / 文档演示不得引发框架出站（G27/G28 保持）；用户显式 loopback
  后端（如示例 OTLP 导出）须显式标注「用户显式启用的合法出站」（FR-010 口径）。
- **不写前端 / 不内嵌 UI**：**不做交互式 IDE 前端本体**（永不做）· 不引入前端框架 /
  组件 / CDN · 文档不内嵌可执行前端代码 · 不内嵌 LangSmith / Studio。
- **数据访问边界**（立项书 §5.8.4）：文档与示例 **只经公开 API / 查询 API 取数**，
  **不得**直连 SQLite 表或 JSONL 文件格式（示例不得演示私有文件访问）。
- **文档内容纪律**：
  - 以**终验后最终交付面**为准（不得虚构未实现能力 · 不得写「留给 v2」）·
    公开 API 名称 / 签名 / 计数以**实测**为准（specify / plan 轮实核）·
    每条文档结论带来源/实测依据（原则 VIII）· as-of 纪律标注（若引用后端/上游文档）。
  - **文档守卫**（原则 VI / 宪法 v1.13.0）：文档存在 + marker 非空 + 示例可跑 +
    schema 对拍（守卫安排在文档 / 示例写就之后 · 不造成永久红 CI）。
  - 不修改 `harness/demo/target.py`（只读基准）；既有测试断言只增不改（新增文档 / 示例
    守卫测试可落 `tests/` 新文件）。
- **拆分而不删 + 判据不弱于原判据（宪法 v1.14.0）** + **追认纪律（v1.18.x）**：
  重定性只做「文档化降读」登记（不改写历史文本）· 若触碰任何冻结面 / 公开面 ⇒ 停下
  登记（本 feature 预期零触碰）。
- **只读基准**：`harness/demo/target.py` 零改动 · 既有门禁 G1–G30 全绿。
- **上游优先（原则 XI）**：引用的公开 API 名称 / 签名与上游已对齐处按现状文档化；
  上游无对应（索引 / JSON schema 文档 / 交换格式文档）⇒ 自研区 ③ 登记；换版本
  （langgraph 1.2.11 / langchain-core 1.9.1 / langsmith 0.16.8）MUST 重新核实。

### 7. 决策点候选（≤5 · specify / clarify 轮拍板）

- **Q1（文档载体 / 目录落点 · MUST 问）**：开发者文档放哪？**推荐**：
  `README.md` 增「开发者 / 集成（IDE · RPA · SDK 文档入口）」章节 + `harness/examples/
  B34F1/README.md`（示例与 schema 文档正文）+ 可选 `docs/sdk/`（若新增顶层目录须
  确认与“纯库发行包不含仓库文档”门禁不冲突 · 发行包纯度门禁保持）；具体文件拆分归
  plan。备选：全放 `harness/verification/B34F1/`（仅验收用途 · 不推荐）。
- **Q2（图描述交换格式文档化边界 · B6F1 裁定 15 归并 · MUST 问）**：**推荐**：
  **文档化可编辑 JSON schema**（节点 / 边 / 条件边 / metadata / `defer` 等静态结构）+
  **示例脚本**（`harness/examples/B34F1/` 内 → JSON → 修改 → 反向构建 → 校验）·
  callable 以节点名映射表（不序列化函数体）· **不新增核心 API**；若要求代码级 API ⇒
  另起增量 / 不在本 feature（写死边界）。
- **Q3（GAP-4 文档化口径 · MUST 问）**：**推荐**：文档写明 fan-out 5 必需键 + 可选
  `producer_node` 的重建公式（`PregelTask.id`/`path` ↔ `TraceRecord.task_id` 的
  `fanout`）+ 示例脚本演示重建；**不在 `stream(mode="tasks")` 内联描述符**（B11F1
  §C.4 冻结口径保持 · 不破冻结面）。
- **Q4（`get_subgraphs` 公开面 · B22F1 裁定 10 生效条件 · MUST 问）**：**推荐**：
  **不公开**（文档说明等价能力与现状差异 · 保持内部载体）；备选：公开（那将是代码
  feature · 需计数/快照/追认 · 不符合本次重定性 · 不推荐）。
- **Q5（文档守卫 / 验收强度 · 项目管理类可代决）**：**推荐**：`harness/verification/
  B34F1/{acceptance.py, manual-verification.md}` + `tests/` 文档守卫（存在性 + marker
  非空 + 示例跑通 + JSON schema 对拍 + 计数 / 零 src 改动 / 零出站 / 零依赖）· 人工
  验收（原则 V · 五段式）。

### 8. 验收判据（= COMPAT B34F1 行重定性后小目标 · 逐条可判定）

| # | 判据 | 判定方式 |
|---|---|---|
| **A1** | **开发者文档**（API 清单 / 稳定 JSON schema 文档 / 接入指南 / 交换格式 / GAP-4 / 示例索引）存在且覆盖最终 API 面（含 async） | 文档守卫（marker 非空 + 章节清单）· 内容与实测 API 对齐 |
| **A2** | **可运行示例**（IDE 事件订阅 / 图 JSON 往返 / fan-out 5 键重建 / 状态时间旅行 / trace 查询） | 示例 `--help` / 干跑 / 运行通过（零第三方依赖 · 不读 env · 不内置默认端点） |
| **A3** | **JSON schema 与真实数据形状对拍一致**（文档契约不虚） | 测试断言 schema 字段 ↔ 实际对象字段一致（100%）· 交换格式示例往返闭环 / 非法显式失败 |
| **A4** | **零 `src/` 改动 / 零新公开符号 / 零新依赖 / 零出站** | `git diff src/` 空 · 公开面计数与终验时点一致（不增不减 · 2026-12-18 参考 11/52/32/8/59）· G28/G27（框架出站 0）· G21/G23 绿 · `dependencies == []` |
| **A5** | **文档守卫 + 人工验收** | `harness/verification/B34F1/{acceptance.py, manual-verification.md}` 五段式 · 文档守卫测试 · 人工验收通过 |
| **A6** | **边界与术语** | 不承诺 IDE 前端本体 / SaaS / Agent Server / 未实现能力 / v2 措辞 · 不内嵌 UI · 不直连 SQLite/JSONL · `target.py` 零改动 |

### 9. 边界（本 feature 明确不做）

- **不写 `src/` 代码** · 不新增公开符号 / 不新增契约符号 / 不改计数 / 不改冻结面。
- **不做交互式 IDE 前端本体**（永不做 · COMPAT §3 · 立项书 D2）· 不做 SaaS / 账号 /
  云 UI / 托管 / 多租户。
- **不做本地 Agent Server / `langgraph-api`**（Elastic-2.0 不可引入 · 立项书 §5.7）
  · 不引入第三方 Web / 前端 / 文档站依赖。
- **不重做**既有能力：不重写 stream / 时间旅行 / trace 查询 / 渲染 / OTLP（只文档化 +
  示例消费）· 不承接 `.subgraphs` 恒空（owner B8F2 后续增量）· 不做 async 新能力（B30F1
  已交付面只做文档）。
- 不修改 `harness/demo/target.py`；不修改既有测试断言（只新增文档/示例守卫测试）。
- 不写「留给 v2」的 runtime 项；文档不承诺「未来会做」的未实现 API。

### 10. 先读这些文件（按顺序）

1. `COMPAT.md`：**B34F1 行**（:66）· **步 28–30 重排后序**（步 28 B30F1 / 步 29 B25F1 /
   步 30 B34F1）+ 重排注记 · 依赖边（:142-144）· F 域行（:275）· `## v1 圆满清单`
   设计决定（v2 取消 / runtime 第一目标 / 可视化三点 / 缺组件不 pip）· 相关行：B8F2 ·
   B22F1 · B23F1 · B16F1 · B11F1 · B10F1 · B27F1 · B7F3 · B8F3 · B6F1 · B30F1 ·
   B25F1。
2. `.specify/memory/constitution.md`（原则 I / II / IV / V / VI / VII / VIII / IX / X /
   XI / XII）。
3. `harness/proposals/立项书.md`：**§5.8**（5.8.1–5.8.4 边界）· §5.6 · §5.5 · §9.2 ·
   §12 D2 · E12。
4. `harness/reports/图框架的行业定位.md`：§2.1–§2.4 · §3.2 · §4.2 · §6（⚠️ 旧定位以
   COMPAT v1 清单为准 · 仅取分析框架）。
5. `harness/docs/oss/python/langgraph/`：`studio.md`（SaaS 需账号）· `use-graph-api.md` ·
   `streaming.md` · 其它相关上游文档。
6. 既有交付/承接 spec：B6F1 增量 §4 / 裁定 15 · B22F1 增量 §9 / 裁定 10 · B23F1 增量
   §7/§10 + `renderer-contract.md` §6.3/§10 · B16F1 D-07 · B11F1 §C.4 / GAP-4 ·
   B10F1 增量 · B8F2 spec · B21F1 增量 §9 · **B25F1 终验结论** · **B30F1 async 最终面**。
7. 当前公开面与数据类：`src/freegraph/graph.py`（门面 11）· `src/freegraph/contracts/`
   （契约层 52）· `src/freegraph/_stategraph.py` · `src/freegraph/observability/` ·
   `tests/facade/test_api_snapshot.py` / `public-api-snapshot.txt` · `README.md` ·
   `harness/examples/`（既有示例）· `harness/verification/README.md`。
8. 上游源码（`langgraph 1.2.11` · §5 锚点重核 · 不沿用旧行号）。

### 11. 使用备注

- **执行 `/speckit.specify` 时**：把「提示词正文」整段作为特性描述传入；把
  `.specify/feature.json` 的 `feature_directory` 切换为 `specs/b34f1-ide-docs-examples`。
- 上游行号 / 公开面计数 **MUST 在 specify 轮重新核实**（本提示词锚点 = 2026-12-17 仓库
  现状 · 不得沿用为 spec 判据）。
- **串行位置**：**步 30（最后一步）**——**终验（步 29 B25F1）之后**；前置全部已交付
  （含步 28 B30F1 async）⇒ 文档以**终验后最终交付面**为准。
- 本 feature **零 `src/` 改动 + 零新增公开符号 + 零新增依赖 + 零出站**是红线；文档 /
  示例验收走**文档守卫 + 人工验收**（原则 V / VI · v1.13.0）。
- 参考资料：`harness/reports/图框架的行业定位.md`（分析框架）· `harness/docs/oss/python/
  langgraph/` 官方文档。

---

## 下游承接（B6F1 增量 → 本 feature · 2026-12-13 · 只接线）

- **图描述交换格式归并（裁定 15 · §4）**：B6F1 审计确认「行业报告 §3.2 图描述交换格式
  （编辑器友好的可编辑 JSON schema + 反向构建）」= 新契约面 ⇒ 本增量不做，owner =
  **B34F1 归并**（2026-12-13 拍板）· 立项时闭环 · 不留 v2。
- **2026-12-17 重定性重读**：B34F1 = 文档 / 示例 Feature ⇒ 以**文档化可编辑 JSON schema
  + 示例级反向构建**闭合（不进入核心 API · 拆分而不删）· 见 B34F1 提示词 §7 Q2。
- 落点：`specs/b6f1-stategraph-builder/spec.md` 增量节 §4 / 裁定 15 · `COMPAT.md` :66。

## 下游承接（B22F1 增量 → 本 feature · 2026-12-16 · 只接线）

- **`get_subgraphs` 公开面 = B34F1 SDK 候选（裁定 10）** + 生效条件「B34F1 立项时核对
  承接」· 上游签名母版 `langgraph/pregel/main.py:1076-1113`。
- **2026-12-17 重定性核对结论**：B34F1 = 文档 / 示例 Feature ⇒ **`get_subgraphs` 不公开**
  （保持内部 · 文档说明上游差异 · 不新增公开符号）· 生效条件已兑现。
- 落点：`specs/b22f1-get-graph-mermaid/spec.md` 增量节 §9 / 裁定 10。

## 下游承接（B23F1 真实渲染增量 → 本 feature · 2026-12-17 · 只接线）

- **SVG 静态视图复用纪律**：若复用 SVG 静态视图 MUST 使用 renderer-contract §6.3 的
  `data-*` 标识 · **MUST NOT** 另造私有 JSON 或改 SVG 结构；**`data-cluster-id` 消费
  口径**（簇盒已由 B23F1 增量交付 · 无遗留簇框 owner）· `draw_mermaid_png()` 现为真实
  渲染（内容相关 · 零参保持）。
- **2026-12-17 重定性重读**：文档 Feature ⇒ 接入指南**文档化**这些消费口径（无代码
  消费方）。
- 落点：`specs/b33f1-local-graph-renderer/contracts/renderer-contract.md` §10 / §6.3 /
  §12 · `specs/b23f1-draw-mermaid-png-offline/spec.md` 增量节 §7/§10。

## 下游承接（B16F1 → 本 feature · 2026-12-11 · 只接线）

- **D-07**：SDK / IDE 接口面 MUST 消费 `bulk_update_state` / `StateUpdate` /
  `update_state(task_id=)` 公开面；MUST NOT 要求私有接口；分支树经 `parent_config`。
- **2026-12-17 重定性重读**：文档 + 示例只使用公开面（不演示私有接口）。
- 落点：`specs/b16f1-update-state-time-travel/spec.md` D-07 / FR-028 / FR-029。

## 下游承接（B11F1 → 本 feature · 2026-12-04 · 只接线）

- **GAP-4**：owner = B34F1 · 判据 = 稳定 JSON schema + 迭代器 / SSE 事件流零出站；
  第三方进程能订阅任务事件并**重建 fan-out 任务（5 键齐备）**；`stream(mode="tasks")`
  不内联描述符；完整重建 = `PregelTask.id` / `path` join `TraceRecord.task_id` 的
  `fanout`（I-EXPORT-4 关联公式）。
- **2026-12-17 重定性重读**：以**文档化 JSON schema + 示例重建 5 键**闭合（不内联 ·
  零出站保持）。
- 落点：`specs/b11f1-send-fanout/spec.md` FR-032 GAP-4 / §C.4。

## 下游承接（B10F1 增量 → 本 feature · 2026-12-16 · 只接线）

- **可调用原语**：`interrupt` / `Command(resume=)` / 跨层多中断 resume map（by id）⇒
  文档 / 示例消费面。
- 落点：`specs/b10f1-interrupt-resume/spec.md` 增量节 · :1129。

## 下游承接（B21F1 增量 → 本 feature · 2026-12-17 · 只接线）

- **注记（无直接关系）**：B21F1 OTLP 验收落地与本 feature 无直接关系 · 文档仅交叉链接
  README 的 OTLP 章节（不重复接入）。

## 下游承接（B7F3 / B8F3 → 本 feature · X-7 参照 · 只接线）

- `Runtime` 平台向三字段：`heartbeat` 已由 B30F1 交付（缺省 no-op · 6 字段）；
  `server_info` / `control` 仍不交付（全免费宗旨 · X-7 收窄）· 文档说明现状 · 不留 v2
  措辞；`Runtime` 公开访问器可作上下文面文档化。

## 下游承接（B8F2 → 本 feature · 只接线）

- 事件流面（`stream()` 7 mode / v2 信封 / `subgraphs=True` 元组 / `stream_events` →
  `GraphRunStream`）文档化；边界：`.subgraphs` 恒空（owner = B8F2 后续增量）·
  `.messages` 恒空 · X-7 只承载 v3。

## 下游承接（B30F1 / B25F1 → 本 feature · 2026-12-17 重排后 · 只接线）

- **重排后序**：步 28 **B30F1**（async）→ 步 29 **B25F1**（终验）→ 步 30 **本 feature**
  （文档 / 示例）。文档以 B25F1 终验结论 + B30F1 最终 async 面为准；本 feature 不反向
  要求 B25F1 覆盖文档交付。

## 下游承接（B30F1 → 本 feature · 2026-12-18 · 只接线 · B30F1 已交付）

- **B30F1 async 全套已交付**（步 28 · 2026-12-18 人工验收通过 · 契约层 50→52 ·
  persistence 6→8 · `Runtime` 字段 5→6 +`heartbeat` · COMPAT 机读段 57→59）：最终 async
  API 面 = `ainvoke` / `astream` / `astream_events`（`AsyncGraphRunStream` · v3-only）/
  异步状态四法 / `Checkpointer` 十法 async + `Store` 六法 async（`MemorySaver` /
  `AsyncSqliteSaver` / `InMemoryStore` / `AsyncSqliteStore`）/ `NodeCancelledError` /
  `Runtime.heartbeat` / 条件边 async callable + 同步鸭子 `Runnable` / 异步子图 + 跨层中断 +
  async fan-out（GAP-3）。
- **文档消费注意**：上游 `aget_subgraphs` 未进入 freegraph 公开面（`get_subgraphs` 保持
  内部不公开）；`server_info` / `control` 仍不交付（X-7 收窄）；`.subgraphs` 投影恒空
  （`AsyncGraphRunStream` 同款边界）。验收资产可交叉引用
  `harness/verification/B30F1/acceptance.py`（A1…A10）+ `manual-verification.md` +
  差分 `tests/differential/test_b30f1_async_parity.py`。

## 依据

- `COMPAT.md`：:66（B34F1 行 · 重定性注记）· 步 28–30（重排注记）· :142-144（依赖边）·
  :275（F 域行）· `## v1 圆满清单`。
- `harness/proposals/立项书.md`：§5.8（5.8.1–5.8.4）· §5.6 · §5.5 · §9.2 · §12 D2 · E12。
- `harness/reports/图框架的行业定位.md`：§2.1–§2.4 · §3.2 · §4.2 · §6。
- `harness/docs/oss/python/langgraph/studio.md:7,17-18,63` · `use-graph-api.md:2316-2464`
  · `streaming.md:88-100`。
- 宪法 `.specify/memory/constitution.md`：原则 I / II / IV / V / VI / VII / VIII / IX /
  X / XI / XII。

## 上游终验消费注记（B25F1 → 本 feature · 2026-12-18 · 只接线）

- **B25F1 终验扩展已落地**（步 29 · 增量 · 零 `src/` 改动）：最终 API 验收面矩阵（同步 + async
  + 计数/冻结面 11/52/32/8/8/59）· GAP-1…GAP-5 闭合表（GAP-4 = 运行期可调用面已闭合 ·
  **文档级 owner = 本 feature（步 30）**）· A6–A10 验收步骤（`acceptance.py`）·
  `final_surface.py` / `gap_closure.py` / `real_round_increment.py` · 差分 D-05/D-06。
- **本 feature 的边界（Q4 = A）**：B25F1 不反向实现文档 / JSON schema / 示例 / GAP-4 文档化；
  这些仍归 B34F1。文档与示例以 B25F1 最终 API 面（`specs/b25f1-final-acceptance/spec.md` §3
  矩阵）与终验结论为准；**终验状态**：A6–A9 确定性档 PASS，A10 增量真实模型轮 PASS
  （2026-12-18 补跑 · MiniMax-M4 兼容网关四段实测 · 框架出站 0）⇒ **增量终验闭合**
  （见 `harness/verification/B25F1/manual-verification.md`「增量轮」新节）。
- **可交叉引用**：`harness/verification/B25F1/final_surface.py` · `gap_closure.py` ·
  `tests/differential/test_b25f1_final_surface.py`（D-05 / D-06）· `manual-verification.md`
  增量节（§9 人工验收签署 2026-12-18）。**只增消费注记 · 不改上游判据。**

> **启动状态（2026-12-18）**：B25F1 已人工验收通过并签署 2026-12-18（增量终验闭合）⇒ 本
> feature 的前置依赖已满足，**可按本提示词执行 `/speckit.specify` 立项**（建议 short-name
> `b34f1-ide-docs-examples` · COMPAT 串行步 30 · 最后一步）。文档 / 示例 / 文档化 JSON
> schema / GAP-4 示例级重建以 B25F1 最终 API 面（spec §3 矩阵）与 manual §9 签署结论为准；
> `src/` 零改动 · 不新增公开符号 · 不新增依赖。
