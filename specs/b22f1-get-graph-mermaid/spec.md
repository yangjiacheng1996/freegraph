> **2026-11-20 后续修订（C25 正式作废）**：节点别名不再属于 v1；图导出继续使用内部节点名（`name == id`）。本 spec 中 alias 相关文字保留为历史。

# Feature Specification: B22F1 · `get_graph(xray=)` + 自有 `Graph` 类型 + `draw_mermaid()`

**Feature Branch**: `b22f1-get-graph-mermaid`

**Created**: 2026-11-20

**Status**: **Delivered（M2 · 2026-11-20 · tasks 69/69 [X]）+ 增量已交付（2026-12-16 · xray 渲染消费核对 · W3 · 串行步 25 · T063–T079 [X] · T-7 追认已签署）**——原状态行「Draft」为历史遗留（M2 早已交付），2026-12-16 clarify 轮订正（拆分而不删：~~Draft~~）。

**Input**: User description: "B22F1 · `get_graph(xray=)` + 自有 `Graph` 类型 + `draw_mermaid()` —— 交付**图结构导出**能力：编译产物能通过 `get_graph(xray=...)` 返回一个**自有类型**的图结构对象（含节点与边），该对象能通过 `draw_mermaid()` 输出 **mermaid 文本**——**纯本地、离线必然成功、零出站**。前置依赖 **B7F2**。"

> **MVP 定位**：本 feature 是固定脚本 `harness/demo/target.py` 所需 6 项之一，且 `target.py:163`
> 的 `get_graph(xray=True).draw_mermaid_png()` 在 `target.py:168` 的 `invoke()` **之前**
> ⇒ 本 feature（与 B23F1）MUST 先于固定脚本端到端轮（登记项 **EV-4**）落地。
> **本 feature 只交付 mermaid 文本**；`draw_mermaid_png()` 归 **B23F1**。

> **设计更新（2026-11-20 · 发起者裁定 · 优先于本文件旧版与 B9F1 D-8）**：
> 原方案「运行期跳转记录（DR-1）」**作废**。经核实上游 `langgraph 1.2.11` 在「图渲染」维度
> **更优**（静态声明、不依赖运行），发起者决定**勇于打破冻结面、按最优设计执行**：
> 采用上游的**完整静态声明机制**——① `Command` 泛型化 + 返回注解 `Command[Literal[...]]`
> 的**类型推断**；② `add_node(..., destinations=...)` 的**显式声明**。二者并存，
> `destinations` 优先。图导出 MUST NOT 依赖任何运行期跳转记录。
> 该决定按宪法「破冻结面的三条」登记：**偏离登记 + 发起者追认 + 具名承接方 B22F1**。

---

## 承接条款（上游 feature → 本 feature）

> 宪法「跨 feature 承接的接线通则」：上游 feature 指名本 feature 的跨 feature 义务
> MUST 在本 spec 落成 **FR + 裁定**。本 feature 经发起者 2026-11-20 授权，
> **破冻结面**改为上游最优设计（见下 **H-2** 与「破冻结面的回溯修订清单」）。

| # | 承接方 | 里程碑 | 动作 | 来源 | 本 spec 落点 |
|---|---|---|---|---|---|
| **H-1** | **B7F2 → B22F1** | **M2** | **图结构导出的数据来源**：`CompiledGraph.get_graph(*, xray=False)` MUST 从 B7F2 交付的 `_spec`（`GraphSpec`：节点表 / 边表 / 通道表）、`_conditional_edges`（plain mapping）与 `_builder_spec`（**冻结快照**：`node_records` 的 `metadata` / `defer` / `destinations`，以及含 `END` 目标的完整边表）导出；MUST NOT 重新解析构建器状态、MUST NOT 重跑 `_build_spec()`；公开属性面**不包含** `nodes` / `channels` / `builder`（X-10）。 | `specs/b7f2-compile/spec.md` **下游承接 D-5** · `contracts/compile-contract.md` §2.1 / §8 | FR-008 · FR-009 · FR-025 · 裁定 6 |
| **H-2** | **B9F1 → B22F1** | **M3** | **`goto` 可为序列 ⇒ 渲染须画多条边**：B9F1 已冻结 `Command.goto` 可为**节点名序列**（多目标 ⇒ 各自成边）⇒ 本 feature MUST 画出**多条**边（MUST NOT 只画一条）。⚠️ **2026-11-20 发起者裁定**：原「目标只能来自运行期跳转记录（DR-1）」**作废**；改为**上游同款静态声明**——`Command[Literal[...]]` 类型推断 + `add_node(destinations=...)`。**本 feature 承接破冻结面**：`Command` 泛型化（B1F1）· `add_node` 增 `destinations`（B6F1）· 编译快照携带声明（B7F2）。 | `specs/b9f1-command-primitive/spec.md` **裁定 1** / **裁定 9** / **引文差异 ⑩** · **下游承接 D-8（已被本裁定取代）** · `contracts/command-contract.md` | FR-010 · FR-011 · FR-026 · 裁定 2 |
| **H-3** | **B8F1 → B22F1** | **M2** | **图导出里的条件边**：`get_graph()` MUST 能表达**条件边**（源节点 → 可能的多个目标）⇒ MUST **复用** B8F1 的 `targets` / `route_channels` 口径（条件边载荷的**恰 5 键**）⇒ **MUST NOT** 另算一份目标集合；条件边的**路由通道**（`branch:to:<target>`）**只作声明载体**（**从不被写入**）⇒ 图导出 MUST NOT 把它当成「已写入的通道」。 | `specs/b8f1-conditional-edges-fresh-read/spec.md` **下游承接 D-4** · `contracts/conditional-edge-contract.md` §2.1 / §5（I-1） | FR-005 · FR-024 · 裁定 4 |
| **H-4** | **B8F2 → B22F1** | **M2** | **图导出与流式互不影响**：`get_graph` / `draw_mermaid` MUST NOT 依赖 `stream()` 的副作用；`stream()` MUST NOT 调用图导出。二者只在「同一张编译产物」上共享**只读静态规格**。 | `specs/b8f2-stream-modes/spec.md` **下游承接 D-4** | FR-009 · FR-012 · 裁定 3 |
| **H-5** | **B7F3 → B22F1** | **M3** | **就绪顺序**：只读基准脚本的调用顺序是「先 `get_graph(...).draw_mermaid_png()`，后 `invoke(...)`」⇒ B22F1 / B23F1 MUST 先于固定脚本端到端轮（EV-4）就绪；B7F3 MUST NOT 越界实现 `get_graph` / `draw_mermaid_png`。本 feature MUST 做到**任何运行之前** `get_graph()` 即可用（静态声明天然满足）。 | `specs/b7f3-invoke-full-state/spec.md` **下游承接 D-3** · 契约 **CF-03** | FR-019 · SC-009 |
| **H-6** | **B7F1 → B22F1** | **M2** | **门禁 3 的固定脚本**：宪法质量门禁 3「`harness/demo/target.py` 原样可跑」在本 feature 与 B23F1 齐备前物理不可达成 ⇒ 本 feature MUST 交付其中的「图导出」环节（`get_graph()` / `draw_mermaid()`），**MUST NOT** 改动固定脚本的**任何一行**（`target.py` 是**只读基准**）。 | `specs/b3f1-scaffold-ci-gates/spec.md` **裁定 22** · `harness/proposals/立项书.md` §6.2 | Assumptions · SC-009 |
| **H-7** | **B2F1 / B2F2 / B8F2 → B22F1** | **M1** | **自有类型与门面冻结**：`Graph` / `Node` / `Edge` 的类型名与导入路径已在 B2F1 冻结（`freegraph.contracts.graph`）；`freegraph.graph` 的 **8** 个公开符号是 B2F2 + B8F2 冻结面（`StateGraph` / `START` / `END` / `Send` / `interrupt` / `Command` / `RunConfig` / `get_stream_writer`）⇒ 本 feature MUST NOT 改名 / 迁移 / 新增公开顶层导出；B2F1 的 research 已指认「mermaid 文本导出」由本 feature 交付。⚠️ **本 feature 经发起者追认，修订 B2F1 的 `Edge` 不变式**：节点声明的动态边在无显式标签时 `data` 可为 `None`（见 X-07）。 | `specs/b2f1-contracts-protocols/spec.md` · `research.md`（`B22F1 只碰 graph.py`）· `contracts/public-api.md` §6 / §8 | FR-001 · FR-016 · FR-017 · SC-004 · 破冻结面 **T-6** |
| **H-8** | **B6F1 → B22F1** | **M2** | **节点名口径**：图结构里的节点名 MUST 与构建器 / `invoke` / `stream` 使用**同一套节点名口径**（业务节点名；**C25 已正式作废**）⇒ MUST NOT 为图导出自造命名映射。 | `specs/b6f1-stategraph-builder/spec.md` · `specs/b7f2-compile/spec.md` 裁定 12 / 13 | FR-002 · FR-012 |
| **H-9** | **B1F1 / B6F1 / B7F2 → B22F1** | **M2** | **上游最优设计的破冻结面承接**：`Command` MUST 泛型化以支持 `Command[Literal[...]]`；`add_node` MUST 接受 `destinations`（`tuple[str, ...]` 或 `dict[str, str]`，仅用于图渲染、不影响执行）；B7F2 的 `_NodeRecord` / 编译快照 MUST 携带该声明。三者 MUST 按上游 `langgraph/graph/state.py:810-861` 同款实现。发起者已追认（2026-11-20）；承接方 = **B22F1**。 | `langgraph/graph/state.py:810-861` · `:1780-1788`（`_control_static`）· 本 spec 裁定 2 | FR-010 · FR-011 · FR-026 · 破冻结面 **T-1 / T-2 / T-3** |

---

## 下游承接条款（本 feature → 下一棒）

> 本 feature 冻结「图结构对象 + mermaid 文本导出」这组跨 feature 接口。**只接线 · 逐条最小改动**。

| # | 承接方 | 里程碑 | 动作 | 本 spec 落点 |
|---|---|---|---|---|
| **D-1** | **B22F1 → B23F1** | **M2** | **PNG 的文本前置**：`Graph.draw_mermaid()` 返回的**合法 mermaid 文本**是 B23F1 `draw_mermaid_png()` 的**唯一输入**；B23F1 MUST 复用本 feature 的转义口径与确定性输出，MUST NOT 另写一套 mermaid 生成器。**PNG 渲染 MUST NOT 访问 `mermaid.ink` 或任何外部域名**（宪法原则 I / III）。 | FR-013 · FR-016 · SC-001 / SC-005 · 裁定 5 |
| **D-2** | **B22F1 → B23F1** | **M2** | **条件边与节点声明边的可见性**：B23F1 渲染 PNG 时 MUST 保留本 feature 已画出的**全部条件边**（`add_conditional_edges` 的分支）与**节点声明的动态目标边**（`Command[Literal[...]]` / `destinations`，可多目标）⇒ MUST NOT 只渲染静态边。 | FR-005 · FR-010 · 裁定 2 / 4 |

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 导出图结构做断言 (Priority: P1)

作为用户，我想在 CI 里拿到节点与边的清单，从而对图结构做自动化断言（例如「有 3 个节点、2 条边」），
并且这个导出**不执行图、不产生副作用**。

**Why this priority**: 这是 C13 的最小价值面——没有可枚举的节点 / 边，后续断言、可视化与
人工评审都无从谈起；它也是 P2 / P3 的数据前提。

**Independent Test**: 编译一张含业务节点、静态边、条件边与节点声明动态目标的图；调用
`get_graph()`；逐项断言节点名集合、边起止、条件边标记与非空性；全程不调用 `invoke()`。

**Acceptance Scenarios**:

1. **Given** 一张已编译的图（含 2 个业务节点 `a` / `b`、入口边、静态边与 1 条条件边），
   **When** 调用 `get_graph()`，**Then** 返回自有 `Graph`，其 `nodes` / `edges` 均可枚举，
   含全部业务节点名，且 `edges` 非空。
2. **Given** 同一张已编译的图，**When** 在**任何运行之前**调用 `get_graph()`，
   **Then** 调用成功且图结构与运行后**完全一致**（静态声明，不随运行变化）。
3. **Given** 一张含条件边的图，**When** 枚举 `edges`，**Then** 条件边以
   `conditional=True`（且带条件名）出现，每个可能目标各成一条边。
4. **Given** 节点 `a` 的返回注解为 `Command[Literal["b","c"]]`（或 `add_node(..., destinations=...)`），
   **When** 调用 `get_graph()`，**Then** `a→b` 与 `a→c` **各成一条**边，MUST NOT 只画一条，
   且**无需运行**即可见。

---

### User Story 2 - 生成 mermaid 文本用于评审 (Priority: P2)

作为用户，我想把图导出成 mermaid 文本，贴到评审文档里，且文本包含全部节点名与边的方向。

**Why this priority**: C14 是可视化与人工评审的交付面；它是 B23F1 PNG 的文本前置。

**Independent Test**: 对 `get_graph()` 的返回值调用 `draw_mermaid()`，断言返回 `str`、
非空、包含全部节点名、普通边与条件边使用不同箭头。

**Acceptance Scenarios**:

1. **Given** 一张已编译的图，**When** 调用 `graph.draw_mermaid()`，**Then** 返回非空 `str`，
   含全部业务节点名。
2. **Given** 含条件边 / 节点声明边的图，**When** 调用 `draw_mermaid()`，**Then** 它们以
   **虚线**表达；有标签时带标签，无标签时仅虚线（与上游 `data=None` 同款）。
3. **Given** 同一张图重复调用 `draw_mermaid()`，**Then** 两次输出**逐字相同**（确定性）。

---

### User Story 3 - 断网也能出图 (Priority: P3)

作为内网 / 断网环境的用户，我希望生成 mermaid 文本**不需要任何外网**，且框架自身零出站。

**Why this priority**: 宪法原则 I 的硬约束；LangGraph 的默认 PNG 路径会外呼 `mermaid.ink`，
本 feature MUST 完全本地化文本导出。

**Independent Test**: 在禁止出站的 socket 监测夹具下调用 `draw_mermaid()`，断言成功且
框架出站计数为 0。

**Acceptance Scenarios**:

1. **Given** 网络被监测 / 阻断，**When** 调用 `draw_mermaid()`，**Then** 调用成功（退出码 0）。
2. **Given** 同一断网环境，**When** 观测 socket 活动，**Then** 「框架出站 = 0」。

---

### Edge Cases

- **节点名含引号 / 换行 / 反斜杠 / 花括号 / 中文 / emoji**：mermaid 文本仍 MUST 是合法语法；
  节点 id 使用**确定性安全编码**，标签使用**转义**（裁定 5）。
- **节点名重复**：由生产者保证唯一（B2F1 契约）；本 feature MUST NOT 静默去重成「一个节点」。
- **节点名含 `|` / `:`**：构建器已拒绝（B6F1）；本 feature 不改变该行为。
- **空图**：`Graph()` 无节点无边时 `draw_mermaid()` MUST 仍返回合法（非空）文本。
- **`get_graph(xray=True)` 无子图**：结果 MUST 与 `xray=False` **一致**，无副作用。
  ⚠️ **2026-12-16 注记**：本条对**无子图图**仍为现行判据（D-09 保持）；子图场景见下条。
- **`get_graph(xray=True)` 在子图场景（v1 不存在）**：不实现穿透；MUST NOT 抛异常。
  ⚠️ **历史口径（2026-12-16 注记 · 拆分而不删）**：「v1 不存在子图」前提已失效——
  **B27F1 已交付递归数据面**（FR-015 · D-10 · 2026-12-15）；**本增量（串行步 25）兑现
  渲染消费**（簇框 + 默认渲染外观 · 裁定 9）；「v2」措辞随 COMPAT 2026-11-26 裁定作废。
- **条件边的目标为 `END`**：MUST 以指向 `__end__` 的条件边表达。
- **条件边目标集合为空**：不产生边，MUST NOT 抛异常。
- **静态边目标被编译期过滤（`END`）**：图导出仍 MUST 能表达该边（裁定 6）。
- **节点声明目标为序列**（`Command[Literal["b","c"]]` 或 `destinations=("b","c")`）：
  每个目标各一条边；`END` 落 `__end__`；MUST NOT 合并成一条。
- **`destinations` 与返回注解同时存在**：**`destinations` 优先**，MUST NOT 叠加两份。
- **`destinations` 为 `dict`**：键 = 目标，值 = 边标签；MUST 原样成为 `Edge.data`。
- **`destinations` 为 `tuple`**：目标无标签 ⇒ `Edge.data is None`（与上游 `data=None` 同款）。
- **返回注解不可解析**（前向引用 / `NameError` / 非函数对象）：MUST **静默降级为「无声明」**
  （上游 `state.py:857-858` 同款），MUST NOT 让 `add_node` / `compile()` 失败。
- **声明了未登记目标**（既不是节点也不是 `END`）：**编译期**显式失败（内置 `ValueError`），
  消息点名该目标（上游 `state.py:1155-1160` 同款）。
- **`destinations` 形态**：签名按上游写 `dict[str, str] | tuple[str, ...] | None`；
  **运行期接受任何非 `str` 的 `Sequence[str]`**（列表亦接受 · 上游实测同款）；
  非 `Sequence[str]` / 非 `dict[str, str]` ⇒ **登记期**显式失败（内置 `TypeError`）。
- **多次 `invoke()` / `stream()` 后导出**：图结构 MUST **不随运行变化**（静态声明；无运行期记录）。
- **`stream()` 之后调用 `get_graph()`**：结果 MUST 与调用 `stream()` 之前**逐项相等**（H-4）。
- **终结点**（无任何出边的**可达**业务节点）：MUST 自动补一条普通边到 `__end__`（上游同款）。
- **不可达节点**：节点 MUST 仍出现在 `Graph.nodes`，但其出边 MUST **不导出**（上游模拟只发现
  可达边 · FR-028）。
- **多源汇合边**（`add_edge(["a","b"], "c")`）：拆成 `a→c` 与 `b→c` 两条普通边；
  若 `b` 不可达 ⇒ 该组不可满足 ⇒ **两条都不导出**，且可达的 `a` 因无出边补 `a→__end__`
  （上游实测同款 · FR-029）。
- **多源边源元组顺序**：不影响可观察图结构；导出顺序按元组顺序（确定性）。
- **「末步单源」场景（含单节点自环）且无显式 `END`**：上游会补一条 `源→__end__` 条件边；
  freegraph **不补**（登记 **X-08**，理由：不模拟执行）。
- **节点 `metadata`**：MUST 从登记项拷贝；`defer=True` 追加 `defer: True`；
  `interrupt_before` / `interrupt_after` 追加 `__interrupt` 标记（上游同款）。

---

## Upstream Parity *(mandatory — 宪法原则 XI「上游优先」)*

**Upstream version**: `langgraph` **1.2.11**（取证于 2026-11-20 · 用户 site-packages · 非仓库依赖）
· 参照 `langchain-core` 的 `runnables/graph_mermaid.py` 与 `runnables/graph.py`
（同批取证）。换上游版本后 MUST 重新核实全部行号。

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | `get_graph` 入口 | `langgraph/pregel/main.py:845-870`：`get_graph(config=None, *, xray=False)`；`xray` 为真时收集子图（本仓库 v1 无子图）；返回 `draw_graph(...)` | `get_graph(*, xray=False)`；v1 无子图 ⇒ `xray=True` 与 `False` 同结果；返回自有 `Graph` | **DIFF** | freegraph 无子图（C26 v1）；`config` 参数 v1 不暴露（裁定 7） ⚠️ **2026-12-16 注记（拆分而不删）**：「v1 无子图」为历史口径——B27F1 已交付递归数据面（clarify 轮重核：`:850-857` 递归 · `:861-871` `draw_graph(…, subgraphs=)` · 提示词初值 :859-870 订正）；`config` 不暴露**保持**（X-10 保持部分）；渲染消费核对 = 本增量（P-20…P-22） |
| P-02 | 图结构的节点集合 | `_draw.py:225-236`：业务节点 + 合成 `START`（`__start__`）；`:292-293` 在需要时补 `END`（`__end__`） | 业务节点 + 合成 `__start__` / `__end__`；节点顺序 = `__start__` → 业务节点声明序 → `__end__` | **SAME** | 语义同款；ID 沿用 `__start__` / `__end__`（`langgraph/constants.py:28-30`）；顺序差异不影响集合语义 |
| P-03 | 静态边的表达 | `_draw.py:236`（START → 入口）、`:247-256`（终结节点 → END）；普通边实线 | 静态边逐条表达；含 START → 入口、业务边、终结边 → END；普通边实线 | **SAME** | 语义同款 |
| P-04 | `add_conditional_edges` 条件边 | `_draw.py:138-151` 静态写 → 边；`:256` `conditional=True`；渲染侧虚线（`graph_mermaid.py:159-164`） | 条件边**逐目标**成边、`conditional=True`、带条件名（`branch`）；渲染为虚线 + 标签 | **SAME（结构）/ DIFF（标签）** | 复用 B8F1 的 `targets`（H-3）；上游 `data` 为 `None`，freegraph 用 `branch` 作 **`data`**（**与上游同槽位同名** · X-09） |
| P-05 | `draw_mermaid` 入口 | `langchain_core/runnables/graph_mermaid.py:45`：`draw_mermaid(nodes, edges, …) -> str` | `Graph.draw_mermaid() -> str`（无参数） | **DIFF** | 自有 `Graph` 已持有节点 / 边（C13）；MUST NOT 引入上游样式参数族 ⚠️ **2026-12-16 注记**：裁定 9 **保持本行**（无参签名 + 参数族不开放）；行号 clarify 轮重核 = `graph_mermaid.py:86`（langchain-core 1.9.1 · 旧 :45 为当时版本口径）；默认渲染**外观输出**对齐见 P-21（X-05 翻转部分） |
| P-06 | mermaid 节点 id 安全化 | `graph_mermaid.py:255-266`：保留 `[A-Za-z0-9_-]`，其余字符 → `\` + 小写十六进制码点 | **逐字同款**的安全编码 | **SAME** | 保证特殊字符节点名仍产合法 id，且不同名字不碰撞 |
| P-07 | mermaid 默认头部 / 样式 | `graph_mermaid.py` 的 `draw_mermaid` 默认 `with_styles=True` ⇒ YAML frontmatter + `graph TD;` | v1 输出**不含** YAML frontmatter，仅合法 `graph TD;` 文本 | **DIFF** | 零依赖 / 确定性 / 最小文本；不影响「合法 mermaid」判据（裁定 5） ⚠️ **2026-12-16 注记（拆分而不删 · 判词翻转）**：本行 DIFF 已被**裁定 9（Q1 = B 零依赖版）**翻转——frontmatter / classDef / 形状对齐上游默认渲染（**零新增依赖**：内容均为常量或纯语法）；「零依赖 / 确定性」理由**保持**；新判词 = **P-21**（增量节）；X-05 同步翻转登记 |
| P-08 | 标签转义 | 上游仅安全化 id；标签内的引号 / 换行未被系统转义 | **STRICTER**：标签额外转义引号、换行、`<` / `>` / `&` / `|` / `\` / `#` | **STRICTER** | 宪法原则 XI 允许更严；产出 MUST 始终合法（FR-016） |
| P-09 | 动态 `goto` 目标的图渲染来源 | `graph/state.py:810-861`：`Command[Literal[...]]` 返回注解推断；`destinations=` 显式声明（`:860-861` 覆盖推断）；`_control_static`（`:1780-1788`）转为条件写 | **逐字同款**：`Command` 泛型 + 类型推断 + `add_node(destinations=...)`；`destinations` 优先；无运行期记录 | **SAME** | 2026-11-20 发起者裁定按最优设计改回上游（旧 DR-1 作废） |
| P-10 | 图导出是否执行图 | 上游 `_draw.py:42` 以受限轮次**模拟** Pregel 循环来发现边（不执行节点函数） | freegraph MUST NOT 模拟执行 / MUST NOT 调用节点；从编译期**静态声明**导出 | **DIFF** | 上游的模拟会带入大量运行时语义；freegraph 只读快照、零执行、零副作用（H-1 / H-4） |
| P-11 | PNG 外呼 | `graph_mermaid.py:277`（`draw_mermaid_png`）；`:422-423` 默认 `https://mermaid.ink` | **本 feature 不交付 PNG**；文本导出 MUST NOT 访问任何域名 | **STRICTER** | 宪法原则 I：`mermaid.ink` 网络层黑名单；C15 归 B23F1 |
| P-12 | 节点 / 边类型 | `langchain_core/runnables/graph.py:65`（`Edge`）/ `:95`（`Node`）/ `:255`（`Graph`） | **同名自有实现**（`freegraph.contracts.graph`）；不复用、不复制上游代码 | **DIFF** | 原则 I / IX；复用即拖回 `langchain-core` → `langsmith` |
| P-13 | 节点 `metadata` 的图渲染 | `_draw.py:221-229`：拷贝节点 metadata；`defer` → `defer: True`；断点 → `__interrupt` = `before` / `after` / `before,after` | **逐字同款** | **SAME** | 上游同款；可观察性一致 |
| P-14 | 终结节点自动连 `END` | `_draw.py:247-257`：`termini`（只入不出）→ 普通 `END` 边；无边且**末步单源**时补条件 `END` 边 | 可达业务节点无任何出边 ⇒ 自动补普通边到 `__end__`；**不**复制「末步单源」启发式 | **SAME（常规）/ DIFF（末步单源：自环 / 循环）** | 静态导出不模拟执行；边界登记 **X-08** |
| P-15 | 边去重 | `_draw.py:286-288`：`add_edge` 按 `(source, target)` 去重；实测**条件 / 声明边优先于普通静态边**（E-13 / E-15） | **逐字同款**：按 `(source, target)` 去重；`conditional=True` 优先，其余先出现者优先 | **SAME** | 避免同一端点的静态边与声明边重复渲染 |
| P-16 | `destinations` 的标签与执行影响 | `state.py:404-410`：`dict` 键 = 目标、值 = 标签；`tuple` = 目标（运行期亦接受列表）；**仅影响图渲染，不影响执行** | **逐字同款**；`dict` 的标签 → `Edge.data`；`tuple` / 列表 → `data=None` | **SAME** | 上游同款（`:1780-1788`；列表接受为实测） |
| P-17 | 声明目标的存在性校验 | `state.py:1150-1162`：`destinations` / 推断目标不在 `nodes` 且非 `END` ⇒ `ValueError` 点名目标 | **逐字同款**（编译期） | **SAME** | 早失败且异常类型一致 |
| P-18 | 边的可达性 | `_draw.py:42-214`：从 START 的模拟只发现**可达**边；不可达节点只进节点表、不产生边 | 从 `__start__` 按**边组**做**静态可达闭包**，只导出可满足组的边；节点表含全部业务节点 | **SAME** | 静态闭包等价于上游的「只发现可达边」；无需执行模拟（X-08） |
| P-19 | 多源汇合边的渲染 | `graph/state.py:1551-1561` 建 join 屏障；`_draw.py` 的模拟为每个可达源各发现一条 `源→目标` 普通边（实测：`a→c` / `b→c`，`conditional=False`） | **逐字同款**：每个源各一条普通 `Edge`；组内全部源可达才导出 | **SAME** | 上游同款；`Edge` 是单起点，不造 n 元边 |

### 差分场景组 *(mandatory)*

> **落点**：`tests/differential/parity_probe.py` ⇒ **CI 的 Linux 全量档真跑**
> （上游缺席即 skip · 沿用 B5F2 的「缺席即 skip」纪律）。
> 上游对照只断言**结构语义**（节点名集合 / 边端点 / 条件标记）；MUST NOT 断言 mermaid 文本逐字相等。

| # | 场景 | 断言（可判定） | 判词 |
|---|---|---|---|
| D-01 | 线性图 `START→a→b→END` | 业务节点集合 == `{a,b}`；存在 `__start__→a`、`a→b`、`b→__end__` | SAME |
| D-02 | 条件边 `a --route--> {b, END}` | `a→b` 与 `a→__end__` 两条边均 `conditional=True`；freegraph 的条件名 == `route`（上游 `data` 不参与对照） | SAME |
| D-03 | 同一源多条条件边（不同 branch） | 每条分支的每个目标各自成边；条件名分别正确 | SAME |
| D-04 | 特殊字符节点名 `a"b` / `x\ny` / `{p}` | 所有节点都可判定地出现在图中；`draw_mermaid()` 返回合法结构（id 安全编码 + 标签转义） | STRICTER |
| D-05 | `Command[Literal["b","c"]]`（**不运行**即导出） | 存在 `a→b` 与 `a→c` 两条 `conditional=True` 边；`condition is None` | SAME |
| D-06 | `add_node(a, destinations={"b":"to-b","c":"to-c"})` | `a→b` / `a→c` 两条边；`data` 分别为 `to-b` / `to-c`；`destinations` 覆盖返回注解 | SAME |
| D-07 | 声明未知目标 `destinations=("nope",)` | 两侧均在编译期失败（`ValueError`，消息含目标名） | SAME |
| D-08 | 运行前导出 vs 运行后导出 | `nodes` / `edges` **逐项相等**（无运行期记录） | SAME |
| D-09 | `get_graph(xray=True)` vs `xray=False`（无子图） | `nodes` / `edges` 逐项相等 | SAME |
| D-10 | `stream()` 后导出 | 与 `stream()` 前逐项相等（H-4） | SAME |
| D-11 | 不可达节点 `d`（登记但无入边） | 两侧节点表都含 `d`；`d` 的出边两侧都不出现 | SAME |
| D-12 | 「末步单源」场景（**单节点自环** `START→a→a` **或**两节点循环 `START→a→b→a`）且无显式 `END` | 上游多一条末步源 `→__end__` 条件边（自环 = `a`；循环 = `b`）；freegraph 无此边 | DIFF（X-08） |
| D-13 | 多源汇合边 `add_edge(["a","b"], "c")`（两源均可达） | 两侧都有 `a→c` 与 `b→c` 两条普通边 | SAME |
| D-14 | 多源汇合边其一源不可达 | 两侧都不出现该组的边；可达源 `a` 补 `a→__end__` | SAME |
| D-15 | 同一端点同时有静态边与条件 / 声明边（`a→b` 两种） | 两侧只出现一条，且为**条件 / 声明边**（`conditional=True`） | SAME |

### 偏离登记 *(仅限三类 · 其余一律照抄)*

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| **X-01** | 破冻结面 | B1F1「`Command` 非泛型」 | 上游最优设计需要 `Command[Literal[...]]` 类型推断；发起者 2026-11-20 追认 | B22F1 · M2 |
| **X-02** | 破冻结面 | B6F1 `add_node` 签名（无 `destinations`） | 上游最优设计需要显式声明（`tuple` / `dict`）；发起者 2026-11-20 追认 | B22F1 · M2 |
| **X-03** | 自研区 / 破冻结面 | 图导出的数据来源 | B7F2 的 `_spec` 不含 `END` 边、`metadata`、`defer`、`destinations`；这些只在 `_builder_spec`（冻结快照）中。读取它**不构成**重跑 `_build_spec()`；B7F2 的 `_NodeRecord` 需追加 `destinations` 字段 | B22F1 · M2 |
| **X-04** | 更严的失败信号 / 输出约束（STRICTER） | mermaid 标签转义（P-08）；⚠️ **2026-11-26 · P4 扩展**：节点 `metadata` 多行用 `<br/>` 连接（上游用裸换行） | 上游未系统转义标签且 metadata 多行用裸换行；freegraph 要求「任何节点名 / metadata ⇒ 始终合法 mermaid（**无裸换行**）」 | B22F1 · M2 · **P4** ⚠️ **2026-12-16 注记（裁定 9 复核）**：本条**保持不翻转**——上游节点标签为裸括号**不转义**（缺陷源 · P-08）；`["..."]` 引号容器 + 转义纪律保持 ⇒ D-04 / SC-005 合法性判据零回归；体育场形只改容器语法（`([ … ])`），标签内容仍走本条转义 |
| **X-05** | 自研区 | mermaid 头部与样式参数（P-07） | v1 零依赖、确定性、最小文本；不实现上游 frontmatter / 样式参数族 | B22F1 · M2 ⚠️ **2026-12-16 翻转（拆分而不删 · 裁定 9 · 破冻结面三条）**：「不实现上游 frontmatter / **样式输出**」部分**退役**——frontmatter 常量块 + classDef 常量块 + first/last 体育场形对齐上游默认渲染（发起者 2026-12-16 追认 = Clarifications Session 2026-12-16 · 具名承接 = 本增量 · 偏离登记 = 本节 + 增量节 §7）；「**样式参数族**（`with_styles` / `curve_style` / `node_styles` / `frontmatter_config` 参数开放）」部分**保持不开放**（X-11 无参判词）；零依赖 / 确定性理由经依赖审计**保持**（E-25） |
| **X-06** | 自研区 | 子图穿透（C26 / `xray`） | v1 不实现子图；`xray` 只保签名兼容与无副作用 | B22F1 · M2（v2 / C26） ⚠️ **历史口径（2026-12-16 注记 · 拆分而不删）**：已被 B27F1 取代（FR-015 递归数据面 · D-10 · 2026-12-15 交付）；「v2」措辞作废（COMPAT 2026-11-26）；**本增量兑现渲染消费**（簇框 · 裁定 9）⇒ 本条偏离**整体退役** |
| **X-07** | 破冻结面 | B2F1 `Edge` 不变式「条件边 `data` MUST 非空」（⚠️ **2026-11-26 上游对齐 P4**：原写作 `condition`，字段**改名**为上游同槽位同名的 `data`） | 节点声明的动态边在无标签时 MUST 与上游 `data=None` 同款 ⇒ `data=None`；发起者 2026-11-20 追认 | B22F1 · M2 |
| **X-08** | 自研区 / DIFF | 图导出不模拟执行（P-10 / P-14 边界） | 上游 `_draw.py` 的受限模拟会带入运行时语义，并带有「末步单源补条件 END」与 `limit=250` 截断；freegraph 只读静态声明快照 + 静态可达闭包，保证零执行 / 零副作用 ⇒ **不复制**该两处模拟性行为 | B22F1 · M2 |
| **X-09** | 自研区 / DIFF（标签） | `add_conditional_edges` 边的标签（P-04） | 上游 `Edge.data` 为 `None`；freegraph 的 **`Edge.data`**（**与上游同槽位同名** · ⚠️ 2026-11-26 上游对齐 P4：原名 `condition`）用分支名（B8F1 的 `branch`），与 prompt 的「条件边虚线 + 标签」一致 | B22F1 · M2 |
| **X-10** | 自研区（DIFF） | `get_graph` 的 `config` 参数 / 子图入口（P-01） | v1 不暴露 `config`；C26 子图不实现 ⇒ 仅保 `xray` 签名与无副作用 | B22F1 · M2（C26 → v2） ⚠️ **2026-12-16 注记（拆分而不删）**：「C26 子图不实现 / → v2」为**历史口径**（B27F1 已交付 · v2 已取消 · 本增量兑现渲染消费）；「不暴露 `config`」为**保持部分**（上游 `get_graph(config=)` 的 config 注入面 freegraph 仍不暴露 · X-10 残留 DIFF 不变）；`xray` 签名已由 B27F1 加宽为 `int \| bool`（FR-015 · 非本条范围） |
| **X-11** | 自研区（DIFF） | `draw_mermaid` 的入口形态（P-05） | 自有 `Graph` 已持有节点 / 边（C13）⇒ `Graph.draw_mermaid()` 无参；不引入上游样式参数族 | B22F1 · M2 ⚠️ **2026-12-16 注记（裁定 9 复核）**：本条**整体保持**——无参签名 + 样式参数族不开放均不翻转（裁定 9 只对齐**默认渲染的输出外观**，不开放任何参数）；被翻转的是 X-05 的「样式输出」部分 |
| **X-12** | 自研区（DIFF · C13 强制重写） | 节点 / 边类型（P-12） | 原则 I 要求不得复用 `langchain_core.runnables.graph`；自有类型是 C13 的硬约束，不是可选优化 | B22F1 · M2 |
| **X-13** | 更严的失败信号 / 输出约束（STRICTER） | PNG 外呼（P-11） | 本 feature 不交付 PNG；文本导出 MUST NOT 访问 `mermaid.ink` 或任何域名；PNG 归 B23F1 且同样零出站 | B22F1 · M2（B23F1） |
| **X-14** | 自研区 / DIFF（**类型收窄** · 非更严） | `Edge.data` 的**类型**（P-16 / 上游 `langchain_core/runnables/graph.py:75`） | ⚠️ **2026-11-26 · 上游对齐批次 P4**（发起者裁定）：字段**改名**为上游同槽位同名的 `data` + 顺序对齐上游 ⇒ 上游对齐审计 B2F1 **P-14** 的 **① 类已消除**；但上游 `data: Stringifiable \| None`（任意可字符串化对象）⇒ 本版**收窄**为 `str \| None`（只装**标签**）⇒ 残留 **DIFF**（**非更严**） | B2F1（类型冻结面）· B22F1（消费侧） |

**X ↔ P 对应（三表一致的可判定锚点）**：X-01↔P-09 · X-02↔P-16 · X-03↔P-10/P-13 ·
X-04↔P-08 · X-05↔P-07 · X-06↔P-01 · X-07↔P-04/P-16 · X-08↔P-10/P-14 ·
X-09↔P-04 · X-10↔P-01 · X-11↔P-05 · X-12↔P-12 · X-13↔P-11 · X-14↔P-16。
⚠️ **2026-12-16 增补**：本增量新增 **P-20（簇框）/ P-21（默认渲染外观）/ P-22（重名
失败信号）**（增量节 §6）——三条均为 **SAME（目标）**、无对应 X（对齐即兑现 · 非偏离）；
X-05 翻转后对应 P-07（历史）→ **P-21**（现行）。

### 破冻结面的回溯修订清单 *(发起者 2026-11-20 追认)*

| # | 冻结面 | 回溯修订位置 | 冻结断言处置 | 追认 / 承接方 |
|---|---|---|---|---|
| **T-1** | B1F1：`Command` 非泛型（`contracts/types.py`） | `Command` 改为泛型（`Generic[N]`，运行期语义不变）；同步 API 兼容矩阵与公开快照 | **拆分而不删**：`goto` / `update` / `resume` / `graph` / `PARENT` 的既有断言逐条保留；新增 `Command[...]` 下标与推断断言 | 发起者 2026-11-20 · B22F1 |
| **T-2** | B6F1：`add_node` 签名（`_stategraph.py`） | 增加关键字 `destinations: dict[str, str] \| tuple[str, ...] \| None = None` | **拆分而不删**：既有参数 / 失败信号断言保留；新增 `destinations` 形态与校验断言 | 发起者 2026-11-20 · B22F1 |
| **T-3** | B7F2：`_NodeRecord` / 编译快照 | `_NodeRecord` 追加 `destinations` 字段；`_BuilderSpec` / 编译产物沿用 | **拆分而不删**：既有字段与快照断言保留；新增字段为追加 | 发起者 2026-11-20 · B22F1 |
| **T-4** | B9F1：下游承接 D-8「目标只能来自运行期跳转记录」 | 本 spec 裁定 2 取代；B9F1 的 `goto` 运行期语义**不变** | **拆分而不删**：运行期 `goto` / `update` 断言全部保留；仅图渲染来源改变 | 发起者 2026-11-20 · B22F1 |
| **T-5** | B2F1：`Graph`（2 字段 · 不可哈希） | `Graph` 追加 `draw_mermaid()` 方法（**不改字段 / 构造签名 / `__all__`**） | **拆分而不删**：字段形态 / 不可哈希 / 浅不可变断言保留；新增方法断言为追加 | B2F1 `research.md` 已指认 mermaid 归 B22F1 · 发起者 2026-11-20 |
| **T-6** | B2F1：`Edge` 不变式（条件边 `condition` 非空） | 放宽为「`add_conditional_edges` 分支边 MUST 非空；节点声明的无标签动态边 MAY 为 `None`」 | **拆分而不删**：既有分支边断言保留；新增 `None` 用例 | 发起者 2026-11-20 · B22F1 |

> **不新增公开顶层符号**：`draw_mermaid` 是 `Graph` 的实例方法；`destinations` 是 `add_node`
> 的关键字；`Command` 仍是原符号（仅泛型化）。`freegraph.__all__` /
> `freegraph.graph.__all__` / `freegraph.contracts.graph.__all__` 均不变。

---

## Clarifications

### Session 2026-11-20（设计裁定 · spec 阶段写死，plan 不得再翻）

> **背景**：提示词初稿已写死「自有 `Graph` / `Node` / `Edge` · `get_graph(xray=)` 签名 ·
> `draw_mermaid()` 零出站 · 条件边可表达 · 转义必须进判据」，并经 **2026-11-20 发起者裁定**
> 改为上游最优的**静态声明**机制。本节给出唯一口径。
>
> 纪律：宪法原则 XI「上游有答案 ⇒ 照抄」；上游无答案处（自有类型 / 零出站文本）由本节裁定。

#### Q1（`get_graph` 的签名与返回类型）

→ **A：`get_graph(self, *, xray: bool = False) -> Graph`**，`xray` **仅关键字**、缺省 `False`；
返回 `freegraph.contracts.graph.Graph`（自有类型）。MUST NOT 增加 `config` 参数；
MUST NOT 返回 `langchain_core` 的类型。签名以 `contracts/protocols.py` 的 `CompiledGraph` 冻结面为准。

#### Q2（`Command[Literal[...]]` + `destinations`：上游静态声明）

→ **A：逐字照抄上游**。

- `Command` MUST 泛型化：`class Command(Generic[N])`；运行期字段 / 校验 / `PARENT` 不变。
- **类型推断**：MUST 在**登记期**（`add_node` 被调用时）对节点函数（含 `__call__`）取 `get_type_hints`；
  推断结果随登记项冻结（上游 `state.py:822-858` 同款；**MUST NOT** 推迟到编译期重算）；
  返回注解若为 `Union`，在其中寻找 `Command`；若 `get_origin(Command[...])` 的首参为
  `Literal[...]`，其值为目标集合。异常（`NameError` / `TypeError` / `StopIteration`）
  MUST **静默忽略**（上游 `state.py:810-858` 同款）。
- **显式声明**：`add_node(..., destinations=...)`：
  - 签名按上游写 `tuple[str, ...]`，但**运行期接受任何非 `str` 的 `Sequence[str]`**（含列表，
    上游实测同款）⇒ 目标集合，标签为 `None`；
  - `dict[str, str]` ⇒ 键 = 目标、值 = 标签；
  - 显式 `destinations` **覆盖**类型推断结果（上游 `:860-861` 同款）；
  - **仅影响图渲染，不影响执行**（上游 `state.py:412-414` 同款）。
- **目标存在性**：声明目标必须是已登记节点或 `END`；否则**编译期** `ValueError` 点名目标。
- **MUST NOT** 引入运行期跳转记录 / 观测字段；**MUST NOT** 从 `invoke()` / `stream()` 捕获动态边。
- 多目标 ⇒ **每个目标各一条** `conditional=True` 边；MUST NOT 只画一条。

#### Q3（导出与执行 / 流式的隔离）

→ **A：`get_graph()` / `draw_mermaid()` 是纯只读静态导出**。

- `get_graph()` MUST NOT 调用 `invoke()` / `stream()` / 节点函数，MUST NOT 运行图；
- 图结构 MUST NOT 依赖任何运行副作用；运行前后**逐项相等**；
- `stream()` MUST NOT 调用 `get_graph()` / `draw_mermaid()`；
- 两扇门只在同一张编译产物上共享**只读静态规格**。

#### Q4（`add_conditional_edges` 条件边的导出口径）

→ **A：逐分支、逐目标**。对 `_conditional_edges[source]` 的每一项：

- 目标集合 = 该项的 `targets`（**逐字复用** B8F1 的五键载荷，MUST NOT 重算 / 重排）；
- 每个目标生成一条 `Edge(source, target, conditional=True, condition=branch)`；
- `targets` 为空 ⇒ 不生成边；`END` ⇒ 目标写 `__end__`；
- `route_channels` MUST NOT 被当成「已写入的通道」，也 MUST NOT 成为图节点。

#### Q5（mermaid 的合法性与转义口径）

→ **A：确定性安全 id + 确定性标签转义 + 最小头部**。

- 头部：输出 MUST 以 `graph TD;` 开头（可含换行 / 缩进）；v1 MUST NOT 输出 YAML frontmatter；
  ⚠️ **2026-12-16 注记（拆分而不删 · 裁定 9 翻转头部段）**：「MUST NOT 输出 YAML
  frontmatter」**退役**——输出改为「固定 frontmatter 常量块 + `graph TD;`」（上游默认
  渲染同款 · 零依赖 · 硬编码文本）；`graph TD;` 仍是图的头部标志（前置 frontmatter 块）；
  本 Q5 其余各条（安全 id / 标签转义 / 边形态 / 确定性 / 空图非空）**全部保持**。
- 节点 id：`[A-Za-z0-9_-]` 原样保留，其余字符 → `\` + 小写十六进制 Unicode 码点
  （**逐字同款**上游 `_to_safe_id` · P-06）⇒ 不同节点名 ⇒ 不同 id；
- 标签：包在双引号内；`"` → `#quot;`、换行 / 回车 → `<br/>`、`<` → `#lt;`、`>` → `#gt;`、
  `&` → `#amp;`、`|` → `#124;`、`\` → `#92;`、`#` → `#35;`；其余字符原样
  （`#` 先于其它实体处理，避免二次转义）；
- 边：普通边 `-->`；条件 / 声明边**虚线**；`data` 非 `None` 时带标签，
  `data is None` 时**仅虚线不画标签**（上游 `data=None` 同款）；
  **边标签与节点标签使用同款转义**（`data` 可来自用户 `destinations` 标签）；
- 输出 MUST NOT 依赖随机数 / 时间 / 环境变量 ⇒ 同图同文本；
- 空图 MUST 返回非空合法文本（至少含头部）。

#### Q6（`END` 边、节点 metadata 与声明快照的数据来源）

→ **A：只读 `_builder_spec`（B7F2 保留的完整冻结快照）**。

B7F2 的 `_spec.edges` 在编译期过滤了单源 `END` 目标（H-1 的裁定 5），故以下信息只在
`_builder_spec` 中，读取它**不构成**「重新解析构建器状态 / 重跑 `_build_spec()`」：

- `_builder_spec.edges` ⇒ 恢复 `END` 目标边；
- `_builder_spec.node_records[name].metadata` / `.defer` ⇒ 节点 `metadata` 与 `defer: True`；
- `_builder_spec.node_records[name].destinations` ⇒ 节点声明的动态目标；
- 编译产物的 `interrupt_before_nodes` / `interrupt_after_nodes` ⇒ `__interrupt` 标记。

其余结构 MUST 取自 `_spec` 与 `_conditional_edges`（登记为 **X-03**，属自研区 / 破冻结面）。

#### Q7（节点集合、伪节点、顺序与去重）

→ **A：**

- 节点 = 合成 `__start__` + `spec.nodes` 的**声明顺序** + 合成 `__end__`；
- 边顺序固定为：`START` 入口边 → `_spec.edges` 静态边（声明顺序）→ `_conditional_edges` 条件边
  （登记顺序 × `targets` 顺序）→ 节点声明边（节点声明顺序 × 目标顺序）→ 终结 `END` 边；
- **可达性过滤**：从 `__start__` 出发按**边组**做**静态可达闭包**——单源边 / 条件边目标 /
  节点声明目标各成**大小 1 的组**；多源汇合边的源元组是**一个组**，仅当**组内全部源可达**时
  目标才可达；**只导出可满足组**内的边；节点表仍含**全部**业务节点（上游 `_draw` 的模拟
  只发现可达边，但节点集合含全部登记节点）；
- **去重按 `(source, target)`**（上游 `_draw.py:286-288` 同款）：`conditional=True` 的边
  **优先**保留；同为普通边或同为条件边时**先出现者优先**；忽略 `data` 参与判重；
- `__start__` / `__end__` 的 `Node.id == name`；
- **边界（DIFF · X-08）**：任何「末步单源」场景（含单节点自环）且无显式 `END` 时，上游的模拟
  会补一条 `源→__end__` 条件边；freegraph 的静态导出**不补**。上游 `limit=250` 的模拟截断亦不复现。
- 本 feature MUST NOT 引入业务节点别名解析（**C25 已正式作废**）。

#### Q8（失败信号）

→ **A：上游同款 + 导出本身零新增异常类型**。

- `destinations` 形态非法（既非非 `str` 的 `Sequence[str]`，也非 `dict[str, str]`）⇒ **登记期**
  内置 `TypeError`（上游签名写 `tuple`，但运行期接受列表 · 实测同款）；
- 声明目标不在节点表且非 `END` ⇒ **编译期**内置 `ValueError`，消息点名目标；
- 返回注解不可解析 ⇒ **静默忽略**（无声明，不报错）；
- `get_graph()` 对合法编译产物 MUST 成功；
- `draw_mermaid()` 对任何 `Graph`（含空图、`data=None`）MUST 返回 `str`。

---

### Session 2026-11-20（clarify 轮 · 用户参与）

- Q: 同一张编译产物被多次 `invoke()` 后，`get_graph()` 里的动态 `goto` 边应该保留哪些？
  → A: **原「累积并集」裁定作废**。发起者裁定改回上游最优设计（静态声明）⇒ 图结构
  **与运行次数无关**；运行前后逐项相等。
- Q: 为达成上游最优设计，本 feature 应采用哪一套动态目标声明机制？
  → A: **两者都做（完整上游）**——`Command[Literal[...]]` 类型推断 + `add_node(destinations=...)`，
  `destinations` 优先；并据此破 B1F1 / B6F1 / B7F2 快照的冻结面。
- Q: 节点声明的动态目标没有显式标签时，`Edge.data` 应该填什么？
  → A: **填 `None`（完全照抄上游 `data=None`）**；同步修订 B2F1 的 `Edge` 不变式（T-6），
  mermaid 对 `None` 只画虚线不画标签。

---

### Session 2026-12-16（clarify 轮 · xray 渲染消费核对增量 · W3 · 串行步 25）

- Q: 补全 `get_graph(xray=True).draw_mermaid()` 的子图簇框时，freegraph 应该只补结构簇框
  （`subgraph <载体> ... end` · 照抄上游实测形态），还是连上游的样式面（frontmatter /
  `classDef` / start-end 体育场形）也一并对齐？
  → A: **B（零依赖版 · 发起者 2026-12-16 拍板 · = 裁定 9）**——「图框架服务于可视化 ·
  全对齐上游默认渲染 · 把可视化做到极致」。范围写死：① **结构簇框**（`subgraph ... end` · 上游实测形态
  照抄：嵌套簇 / 空簇也成簇 / 簇 id = 前缀末段 / 簇内显示名 = 裸名 / 重名 `ValueError`
  怪癖照抄）；② **frontmatter 常量块**（默认 `curve: linear` · 硬编码文本 · 零依赖 ·
  不开放 `frontmatter_config` 参数）；③ **classDef 常量块**（`NodeStyles` 缺省三行 ·
  零依赖）；④ **first/last 体育场形**（`([...]):::first` / `([...]):::last` · 检测失败
  回落普通圆形且无类标记 · `<p>` 包裹规则 = 裸名首尾均为 `` * _ ` `` · 复用 B27F1
  `_single_sourceless` / `_single_sinkless`）。**保持项**：X-04 转义 + `["..."]` 标签
  容器（D-04 零回归 · 上游裸括号不转义 = 缺陷不照抄）· `draw_mermaid()` 签名**仍无参**
  （X-11 的参数族部分不开放 · 仅其「无 frontmatter / 无样式输出」判词部分翻转）·
  X-08 / X-09 不动。**代价登记**：X-05 / X-11 的「MUST NOT 输出 YAML frontmatter /
  样式输出」判词按**破冻结面三条**翻转（偏离登记 + 发起者 2026-12-16 追认〔本条即追认
  载体〕+ 具名承接 = 本增量）；M2 既有渲染输出**不再逐字不变**（新判词 = 上游默认渲染
  外观 + freegraph 转义纪律）；D-09 不受影响（数据面判据）。依赖审计：三样均**零新增
  第三方依赖**（内容常量 / 纯语法 / 既有 helper · 证据 = `graph_mermaid.py:144-152,289-291`
  · `NodeStyles` 缺省值 · `graph.py:462-481` · clarify 轮源码 + 实跑双证）。
- Q: 本步是否把 `get_subgraphs(namespace=, recurse=)` 从内部等价物升级为 `CompiledGraph`
  的公开方法（照抄上游签名），还是保持内部、把公开面登记为 B34F1（IDE / SDK）候选？
  → A: **A（本步不公开 · 发起者 2026-12-16 拍板 · = 裁定 10）**——功能本体（xray 递归
  数据面 + 子图结构载体）已由 B27F1 交付、不缺失；本步只做**静态渲染消费核对**（簇框
  派生自 `Graph.nodes` 的 id 前缀链 · 不需要公开方法参与）；`CompiledGraph` 方法面 =
  冻结面，本步公开 +1 = 超 COMPAT :50 范围 ⇒ 公开决策登记为 **B34F1 SDK 候选** +
  生效条件「**B34F1 立项时核对承接**」（B34F1 = v1 串行步 28 · 非「留给 v2」——v2 已
  取消）；本步契约面**零新增公开符号**（门面 11 / 契约层 50 / runtime 32 恒定 ·
  `public-api-snapshot.txt` 零改动）。

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 系统 MUST 提供 `CompiledGraph.get_graph(*, xray: bool = False) -> Graph`，
  返回 **freegraph 自有** `freegraph.contracts.graph.Graph`（**不得**是 `langchain_core` 的类型）。
- **FR-002**: `Graph.nodes` MUST 是可枚举的 `tuple[Node, ...]`，每个 `Node` MUST 含节点名信息
  （`id` / `name`），并 MUST 覆盖**全部**业务节点。
- **FR-003**: `Graph.edges` MUST 是可枚举的 `tuple[Edge, ...]`，每条边 MUST 含起止节点名与
  **边类型**（普通边 / 条件边 / 节点声明边）。
- **FR-004**: 图结构 MUST 表达 `START` 入口与 `END` 终结：含合成节点 `__start__` / `__end__`
  及相应边（当图存在入口 / 终结语义时）。
- **FR-005**: `add_conditional_edges` 的条件边 MUST 逐分支、逐目标表达；目标集合 MUST
  **逐字复用** B8F1 的 `targets`（MUST NOT 另算一份）；每条条件边 MUST `conditional=True`
  且 `data == branch`。
- **FR-006**: `END` 目标的静态边 MUST 可被表达（数据来源见裁定 6）；`END` 在图中 MUST 统一记为
  `__end__`；**可达的终结点**（无任何出边的业务节点）MUST 自动补一条普通边到 `__end__`；
  「末步单源」边界按 **X-08**（不补上游的模拟性条件 `END` 边）。
- **FR-007**: `get_graph(xray=True)` MUST 可调用；在**无子图**时其结果 MUST 与 `xray=False`
  **一致**，且 MUST NOT 产生副作用（C26 的 v1 义务）。
- **FR-008**: 图结构 MUST 从编译期冻结快照导出：`_spec`（节点表 / 边表）、`_conditional_edges`
  （条件边）、`_builder_spec`（`END` 边 / `metadata` / `defer` / `destinations`）。
  MUST NOT 重新解析构建器状态，MUST NOT 重跑 `_build_spec()`，MUST NOT 暴露
  `nodes` / `channels` / `builder` 等公开属性。
- **FR-009**: `get_graph()` MUST 是**纯只读、零执行**导出：MUST NOT 调用 `invoke()` /
  `stream()` / 任何节点函数；`stream()` MUST NOT 调用图导出（H-4）。
- **FR-010**: 节点声明的动态目标 MUST 来自**上游同款静态声明**：
  ① 返回注解 `Command[Literal[...]]` 的**类型推断**；② `add_node(..., destinations=...)`。
  二者并存、`destinations` **覆盖**推断；每个目标 MUST 各成一条 `conditional=True` 边。
- **FR-011**: `Command` MUST 泛型化（`Generic[N]`），运行期字段 / 构造校验 / `PARENT` 语义
  MUST 保持不变；`add_node` MUST 接受 `destinations`（`tuple[str, ...]` / `dict[str, str]` /
  `None`）；`destinations` MUST **仅影响图渲染、不影响执行**。
- **FR-012**: 图导出 MUST NOT 引入运行期跳转记录 / 观测字段，MUST NOT 依赖
  `invoke()` / `stream()` 的任何副作用；运行前后图结构 MUST 逐项相等。
- **FR-013**: `Graph` MUST 提供 `draw_mermaid() -> str`，**纯本地**生成，离线必然成功，
  MUST NOT 发起任何网络请求（尤其 MUST NOT 访问 `mermaid.ink` 或任何外部域名）。
- **FR-014**: mermaid 文本 MUST 含**全部节点名**（普通名字面出现；特殊名以确定性安全形式出现），
  并 MUST 表达每条边的方向。
  ⚠️ **2026-11-26 · 上游对齐批次 P4**：节点标签 MUST **追加渲染 `Node.metadata`**
  （**上游同款** · `graph_mermaid.py:183-188`）——`name<hr/><small><em>k = v</em></small>`；
  可渲染值 = 标量 或 标量组成的 `list`/`tuple`/`set`（`set` 先排序），其余**静默跳过**；
  **多行用 `<br/>` 连接**（上游裸换行 ⇒ 本版更严 · 见 X-04）。
- **FR-015**: mermaid 文本 MUST 区分普通边与条件边：普通边实线；条件边 / 节点声明边**虚线**；
  `data` 非 `None` 时带标签，`None` 时仅虚线。
- **FR-016**: mermaid 文本 MUST 对非法 / 特殊字符做**确定性转义**（引号 / 换行 / `<` / `>` /
  `&` / `|` / 反斜杠 / `#` / 非 ASCII 等），保证输出始终是**合法 mermaid**；节点 id 的编码
  MUST 保证不同节点名不碰撞。
- **FR-017**: 系统 MUST NOT import `langchain` / `langchain-core` / `langgraph` / `langsmith`；
  MUST NOT 读环境变量；MUST NOT 引入 `mermaid-cli` 或任何第三方运行时依赖；
  MUST NOT 新增公开顶层导出符号。
- **FR-018**: `draw_mermaid()` MUST 对**任何** `Graph`（含空图、`data=None`）返回非空 `str`；
  `get_graph()` 对合法编译产物 MUST 不抛异常。
  ⚠️ **2026-12-16 注记（拆分而不删 · 裁定 9 边界增补）**：「任何 `Graph`」收窄为
  「任何**非病态** `Graph`」——**簇末段重名**为病态形态 ⇒ 显式 `ValueError`（FR-031 ·
  上游 `graph_mermaid.py:214-220` 同款失败信号）；空图 / `data=None` 等非病态判词不变
  （空图输出 = frontmatter + `graph TD;` + classDef 块 · 仍非空合法）。
- **FR-019**: `get_graph()` MUST 在**任何运行之前**可用（H-5 / 固定脚本调用顺序）。
- **FR-020**: 重复调用 MUST 幂等：同图多次 `get_graph()` 返回**相等**结构（新对象，不共享可变状态）；
  同图多次 `draw_mermaid()` 返回**逐字相同**文本。
- **FR-021**: `xray` MUST 仅作签名兼容：v1 对任何真值 / 假值均 MUST NOT 改变结果或触发额外行为；
  MUST NOT 抛 `TypeError`。
  ⚠️ **历史口径（2026-12-16 注记 · 拆分而不删 · 已被取代）**：「仅作签名兼容」已被
  **B27F1 FR-015 递归数据面**取代（`xray: int | bool` · 四深度语义 · D-10）；本增量
  （裁定 9）再兑现其**渲染消费**。仍现行部分：MUST NOT 抛 `TypeError`（深度语义对
  `int | bool` 全域接受 · B27F1 判词）。
- **FR-022**: 条件边的路由通道（`branch:to:<target>`）MUST NOT 成为图节点、MUST NOT 被当成
  「已写入的通道」、MUST NOT 出现在 `Graph.nodes`。
- **FR-023**: 边集合 MUST 按 `(source, target)` 去重（上游同款）；同一端点的普通边与条件边
  MUST 只保留一条，且 **`conditional=True` 优先**；同为普通 / 同为条件时先出现者优先。
- **FR-024**: 图导出 MUST NOT 修改 `_spec` / `_builder_spec` / `_conditional_edges`。
- **FR-025**: 业务节点的 `Node.metadata` MUST 从 `_builder_spec.node_records[name].metadata` 拷贝；
  `defer=True` 追加 `defer: True`；`interrupt_before` / `interrupt_after` 追加
  `__interrupt` 标记（`before` / `after` / `before,after`）。
- **FR-026**: 声明目标（推断或显式）MUST 在**编译期**校验存在性：不在节点表且非 `END`
  ⇒ 内置 `ValueError` 点名目标；`destinations` 形态非法 ⇒ 登记期内置 `TypeError`。
- **FR-027**: 返回注解不可解析（前向引用 / `NameError` / `TypeError` / `StopIteration`）
  MUST **静默降级为无声明**（上游同款），MUST NOT 让 `add_node` / `compile()` 失败。
- **FR-028**: 图导出 MUST 做**静态可达性过滤**：从 `__start__` 沿**边组**求可达闭包；
  只导出**可满足组**内的边（静态 / 条件 / 节点声明 / `END`）；节点表 MUST 仍含全部业务节点。
  MUST NOT 用运行期信息求可达性。
- **FR-029**: **多源汇合边**（`_spec.edges` 的 `tuple[str, ...]` 键）MUST 拆成
  **每个源各一条** `Edge(source, target)`（`conditional=False`），按元组顺序导出；
  MUST NOT 造「多起点单条边」；仅当**组内全部源可达**时才导出该组的边
  （上游 `add_edge([a,b], c)` 的渲染同款）。

---

### Key Entities

- **`Graph`**: 图结构（自有类型，C13）。字段：`nodes: tuple[Node, ...]`、`edges: tuple[Edge, ...]`；
  提供 `draw_mermaid() -> str`（C14）。不可变、不可哈希。
- **`Node`**: 图节点元素（自有类型）。字段：`id` / `name` / `metadata`；`name` 缺省归一为 `id`；
  `metadata` 可含 `defer` / `__interrupt`。
- **`Edge`**: 图边元素（自有类型）。字段：`source` / `target` / `conditional` / `condition`；
  `add_conditional_edges` 分支边 `condition == branch`；节点声明边可 `condition=None`。
- **`Command[N]`**: 泛型命令原语。`Command[Literal["b","c"]]` 的返回注解用于图渲染的静态目标推断；
  运行期语义不变。
- **`destinations`**: `add_node` 的图渲染声明——`tuple[str, ...]`（无标签）或
  `dict[str, str]`（目标 → 标签）；覆盖返回注解推断；不影响执行。
- **条件边载荷**: `CompiledGraph._conditional_edges`（B8F1 五键：`branch` / `path` / `path_map` /
  `targets` / `route_channels`）；图导出只读 `branch` 与 `targets`。
- **伪节点**: `__start__` / `__end__`（与上游 `langgraph/constants.py:28-30` 同 ID）。

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 在禁止出站的监测夹具下，调用 `draw_mermaid()` **必然成功**，且「框架出站 = 0」。
- **SC-002**: `draw_mermaid()` 返回的文本对**每一个**节点名都可判定地包含（逐名断言）。
- **SC-003**: `get_graph(xray=True)` 与 `get_graph(xray=False)` 在无子图时，
  `nodes` 与 `edges` **逐项相等**。
- **SC-004**: `get_graph()` 返回值的类型模块路径为 `freegraph.contracts.graph`，
  类型名为 `Graph`；`Graph` / `Node` / `Edge` 均为自有类型；CI 依赖门禁确认无
  `langchain_core` / `langchain` / `langgraph` / `langsmith`。
- **SC-005**: 节点名含引号 / 换行 / 反斜杠 / `#` / mermaid 特殊字符时，`draw_mermaid()` 输出
  仍通过**合法性结构断言**（安全 id 编码 + 标签转义 + 箭头语法可解析）。
- **SC-006**: `add_conditional_edges` 条件边在 `Graph.edges` 中逐目标出现
  （`conditional=True`、条件名正确），并在 mermaid 文本中以虚线表达。
- **SC-007**: 节点声明目标为序列（`Command[Literal["b","c"]]` 或 `destinations=("b","c")`）时，
  **不运行**图即可导出 `a→b` 与 `a→c` **两条**边，MUST NOT 只有一条。
- **SC-008**: `get_graph()` 在从未运行过的编译产物上可用，且运行前后 `nodes` / `edges`
  **逐项相等**（静态声明，无运行期记录）。
- **SC-009**: 固定脚本所需环节可达成：`compile()` 后、`invoke()` 前，
  `get_graph(xray=True)` 与 `draw_mermaid()` 均成功（不要求本 feature 交付 PNG）。
- **SC-010**: `stream()` 调用前后，同一编译产物的图结构**逐项相等**；`stream()` MUST NOT 调用图导出。
- **SC-011**: 重复调用 `get_graph()` / `draw_mermaid()` 输出稳定（结构相等 / 文本逐字相等）。
- **SC-012**: 图导出不修改任何编译期快照（前后快照比较相等）。
- **SC-013**: `Command[Literal[...]]` 与 `destinations` **各自**都能产生声明边；
  两者同时存在时以 `destinations` 为准（不叠加）。
- **SC-014**: 声明未知目标时，`compile()`/`validate()` 抛 `ValueError` 且消息含目标名。
- **SC-015**: `destinations={"b":"to-b"}` 的边 `data == "to-b"`；`destinations=("b",)`
  或类型推断的边 `data is None`；mermaid 对 `None` 仅画虚线。
- **SC-016**: 不可达节点只出现在 `Graph.nodes`、不产生任何出边（静态可达闭包）。
- **SC-017**: 多源汇合边 `["a","b"]→c` 在两侧都是 `a→c` + `b→c` 两条普通边；
  若一源不可达，则该组两条边都不出现（FR-029）。
- **SC-018**: 同一端点同时有静态边与条件 / 声明边时，只保留一条且 `conditional=True`
  （上游 E-13 / E-15 同款）。

### 验收判据（= 立项书 §5.2 B22F1 小目标，逐条可判定）

> 小目标原文：`draw_mermaid()` 离线必然成功、零出站

| # | 判据 | 判定方式 | 覆盖 |
|---|---|---|---|
| A1 | `draw_mermaid()` 离线必然成功 | 断网任务中调用成功（退出码 0） | SC-001 / SC-009 |
| A2 | 零出站 | socket 监测夹具「框架出站 = 0」 | SC-001 |
| A3 | `get_graph(xray=)` 可用 | `xray=True` / `xray=False` 各一例 | SC-003 / SC-008 |
| A4 | 自有 `Graph` 类型 | 类型断言 + 依赖门禁 | SC-004 |

---

## Out of Scope

- **`draw_mermaid_png()`**（C15 · 属 **B23F1**）——本 feature MUST NOT 实现，也 MUST NOT 让
  文本导出依赖任何网络。
- **子图渲染 / `xray` 穿透**（C26 · v2）——v1 只保签名兼容与无副作用。
  ⚠️ **历史口径（2026-12-16 注记 · 拆分而不删）**：已被 B27F1（数据面 · 2026-12-15）
  + 本增量（渲染消费核对 · 裁定 9）取代；「v2」作废（COMPAT 2026-11-26）。
- **前端 / UI**（v2 / B26）。
- **`get_state` / `get_state_history` / `update_state`**（B14F1 / B15F1 / B16F1）。
- **trace / span**（B18F1 / B19F1 / B20F1）。
- **mermaid 渲染工具链**（`mermaid-cli` / Playwright 等）——v1 零依赖、零出站。
- ~~节点别名解析~~（**C25 已正式作废**）——图导出只用构建期 / 运行期同一套内部节点名。
- **上游 `draw_mermaid` 的样式参数族**（`with_styles` / `curve_style` / `node_styles` /
  `frontmatter_config` 等）——v1 只交付确定性文本。
  ⚠️ **2026-12-16 注记（拆分而不删 · 裁定 9 部分翻转）**：**参数族开放**部分保持
  （`draw_mermaid()` 仍无参 · X-11）；**默认渲染输出外观**（frontmatter 常量块 /
  classDef 常量块 / first-last 体育场形 / `<p>` 规则 / 簇框）已对齐（X-05 翻转登记 ·
  零新增依赖 · E-25）；「确定性文本」判词保持（同图同文本）。
- **运行期跳转记录（原 DR-1）**——已由 2026-11-20 发起者裁定作废，改为上游静态声明。

---

## Assumptions

- **上游版本**：以 `langgraph 1.2.11` + 对应 `langchain-core` 为唯一对照；换版本 MUST 重新核实
  全部行号与差分断言（宪法原则 XI）。
- **图结构的冻结面**：`Node` / `Edge` / `Graph` 的字段、构造签名、不可哈希、元组容器保持不变；
  本 feature 仅**追加** `Graph.draw_mermaid()` 方法，并**经发起者追认**放宽 `Edge.data`
  对节点声明边的非空要求（T-6）。
- **mermaid 消费方**：文本输出不需要上游的样式 / 主题参数；只要合法、确定、含节点名，
  即可被评审工具与 B23F1 消费。
- **动态目标的可见性**：完全由**静态声明**决定；运行 `invoke()` / `stream()` 不改变图。
  无声明 ⇒ 无节点声明边（与上游一致）。
- **零第三方运行时依赖**：mermaid 文本生成只用标准库；类型推断只用标准库
  `typing.get_type_hints` / `typing.get_origin` / `typing.get_args`。
- **固定脚本只读**：`harness/demo/target.py` MUST NOT 被本 feature 改动；本 feature 只保证其
  「图导出」环节可用；PNG 环节由 B23F1 闭环。
- **证据门禁**：与上游的每条语义对应 MUST 在 `research.md` / `contracts/upstream-parity.md` 标注
  版本 + `路径:行号`；行为断言 MUST 有实测支撑（禁止只读源码下断言）。

---

## 2026-12-16 B22F1 xray 渲染消费核对（增量 · W3 · 串行步 25）

> **一句话**：B27F1（串行步 22 ✅ · 2026-12-15）已交付 `xray` **递归数据面**
> （FR-015 · 拍平三条件 + 四深度语义 + `get_subgraphs` 等价物 · D-10）；B10F1 增量
> （串行步 24 ✅ · 2026-12-16）已收口跨层 resume map ⇒ 前置链完整。本增量兑现
> **B27F1 Q3 裁定留给本 feature 的 W3**——**渲染消费核对**：数据面两侧已实证同构，
> 但 freegraph 渲染面缺上游有的**子图簇框**与**默认渲染外观**（2026-12-16 clarify 轮
> 探针复跑实证 · §1）⇒ 本增量按**裁定 9（Q1 = B 零依赖版）**补全「结构簇框 + 外观三件」，
> 按**裁定 10（Q2 = A）**保持 `get_subgraphs` 等价物内部（登记 B34F1 候选）。
> **落点边界（Q3/W3 红线）**：只动**渲染消费面**（`src/freegraph/contracts/graph.py`
> 的 `Graph.draw_mermaid()`）；**数据面零改动**（`_export_graph` / `_flatten_subgraphs`
> / `_replace_subgraph_node` 保持 B27F1 已交付形态 · D-10 判词恒绿）。
> **不重复销账**：B27F1 只销「数据面」；本增量销「**渲染消费核对 + 端到端验收**」。

### §0 依据与权威来源

| # | 来源 | 锚点 |
|---|---|---|
| 1 | `COMPAT.md` B22F1 行 | :50「`xray` 子图穿透（依赖 B27F1 —— ✅ 数据面已交付 · **渲染消费核对仍归本步**（W3 · Q3 渲染面零重造））；样式参数（可选）」 |
| 2 | `COMPAT.md` 串行表 | :110 **步 25**（前置 = 步 22 ✅）· :148 依赖边（B27F1 → B22F1（`xray`）解锁注记） |
| 3 | `COMPAT.md` 机读行 / F 域 | :180 `Graph` 行（B22F1 起 `draw_mermaid()` + P4 metadata 渲染 · 本增量后需回填新外观注记）· :275 F 域「无样式 / 无 `xray`」= **旧口径**（销账批重读） |
| 4 | B27F1 指名承接 | `specs/b27f1-subgraph/tasks.md` **W3**（「MUST 只消费 FR-015/R-7 的 xray 数据面 · 渲染面零重造（Q3）」）· `specs/b27f1-subgraph/spec.md` **Q3 冻结裁定** + FR-015 / FR-016 + P-12 |
| 5 | 上游 | `langgraph 1.2.11` + `langchain-core 1.9.1`（`.venv` · 行号本轮重核 · §1.1） |
| 6 | v1.0 圆满定义 | 发起者：runtime 能力第一目标（不留 v2）；可视化三点 = ① mermaid 导出（**本子图场景收口 = 本增量**）② 事件流导出（B8F2/B35F1 ✅）③ SDK/钩子（B34F1） |

### §1 clarify 轮探针记录（2026-12-16 复跑 · 行为断言全部实跑支撑 · 环境 = `.venv`）

#### §1.1 上游行号重核（宪法原则 XI「版本重核实」）

| 锚点 | 重核结果 |
|---|---|
| `langgraph/pregel/main.py:845-871`（`get_graph`） | ✅ :845 def · :846 `xray: int \| bool = False` · **:850-857 递归**（`xray - 1` · bool/负 int 不限深 · `0` falsy 不穿透）· **`:861-871` `draw_graph(…, subgraphs=)`**（⚠️ 提示词初值 :859-870 **订正**：实际 861-871） |
| `langgraph/pregel/main.py:1076-1113`（`get_subgraphs`） | ✅ `namespace=` / `recurse=` · :1096 `node.subgraphs[0]` |
| `langchain_core/runnables/graph_mermaid.py:86`（`draw_mermaid` 签名） | ✅ `with_styles: bool = True` · `curve_style=LINEAR` · `node_styles=None` · `wrap_label_n_words=9` · `frontmatter_config=None`（⚠️ 旧锚 :45 = 当时 langchain-core 版本口径） |
| `langchain_core/runnables/graph.py:580`（`Graph.draw_mermaid`） | ✅ :619-633（`reid()` + `first_node()`/`last_node()` + 委托）· :462-481（`first_node`/`last_node`：唯一无入/ outgoing 边节点 · 多或缺 ⇒ `None`） |
| 簇框机制 `graph_mermaid.py:131-292` | `:144-152` frontmatter（`with_styles` 门控）· `:153-163` 节点按 `:` 前缀分组 · `:166-171` 形状模板（默认 `{0}({1})` · first/last `{0}([{1}]):::first/last`）· `:173-190` `render_node`（**:175 显示名 = `name.split(":")[-1]` 裸名** · :176-181 `<p>` 包裹 · :182-186 metadata 拼接）· `:197-205` 边按公共前缀分组 · `:209-264` `add_subgraph`（:211-212 单边自环例外 · **:213 簇 id = `prefix.rsplit(":",1)[-1]` 末段** · **:214-220 重名 ⇒ `ValueError`** · :223 `subgraph <末段>` 发出（**不受 `with_styles` 门控 ⇒ 簇框 = 结构面**）· :226-228 簇内节点行 · :233-242 边标签 >9 词 `&nbsp<br>&nbsp` 折行 · :254-261 只展开一级 ⇒ 递归嵌套 · :263-264 `end`）· `:266-274` 顶层边 + 剩余前缀 · **:276-287 空簇（无内部边的子图）也成簇**（`with_styles` 门控）· `:289-291` classDef |
| `NodeStyles` / `CurveStyle` / `MARKDOWN_SPECIAL_CHARS` | `NodeStyles` 缺省三字段固定（`default: fill:#f2f0ff,line-height:1.2` / `first: fill-opacity:0` / `last: fill:#bfb6fc`）· `CurveStyle.LINEAR` 缺省 · `MARKDOWN_SPECIAL_CHARS` = 星号 / 下划线 / 反引号三字符 |

#### §1.2 编号续接复核（提示词初值 vs 实测 · 以实测为准）

| 序列 | 提示词初值 | **实测最大** | 增量续接 |
|---|---|---|---|
| FR | FR-029 | FR-029 ✓ | **FR-030** 起 |
| SC | SC-018 | SC-018 ✓ | **SC-019** 起 |
| 差分 D | D-15 | D-15 ✓ | **D-16** 起 |
| P | P-19 | P-19 ✓ | **P-20** 起 |
| X | X-12 | **X-14**（初值过期） | 本增量**无新增 X**（如需 ⇒ X-15 起） |
| E | E-15 | **E-16**（research.md §2 · 初值过期） | **E-17** 起 |
| 裁定 | — | 本 feature 自有最大 = 8（Q1…Q8 设计裁定；裁定 9/12/22 系外部 feature 引用） | **裁定 9 / 裁定 10** |
| T（破冻结面） | T-6 | T-6 ✓ | **T-7** |

#### §1.3 探针判词表（E-17…E-25 · 上游 = 母版 · 图型 = 编译子图作节点形态①）

| # | 场景 | 实测结果（上游 / freegraph） |
|---|---|---|
| **E-17** | 单层嵌套 根→up→sub{inner_a→inner_b} · `xray=True` | 上游：节点集合 `['__end__','__start__','sub:inner_a','sub:inner_b','up']` · mermaid = frontmatter（`curve: linear`）+ 平铺 + **`subgraph sub … end` 簇框**（内部 id = `sub\3ainner_a` 转义形 · 显示名 = 裸名 `inner_a`）+ classDef 3 行 + `__start__([<p>__start__</p>]):::first` / `__end__([…]…):::last`。**freegraph：节点集合逐字同形 ✓；edges 同形 ✓；渲染 = 平铺 `sub\3ainner_a["inner_a"]` 形 · 无簇框 · 无 frontmatter/classDef ⇒ 缺口 = 结构 + 外观** |
| **E-18** | 多级嵌套 根→r1→mid{m1→in2{inner_a→inner_b}} · 深度四形态 | 上游：`xray=True`（=2 层全穿透）节点 `mid:in2:inner_a/inner_b · mid:m1 · r1` · **嵌套簇** `subgraph mid … subgraph in2 … end … end`（**嵌套簇而非逐层平铺** · 只展开一级 · 递归）；`xray=1` ⇒ `mid:in2` 占位保前缀**照常入 `mid` 簇**（簇成员 = 数据面前缀的函数）；`xray=2` ≡ True；`xray=0` ≡ `False` 不穿透（`mid` 占位）。**freegraph 数据面四形态与上游逐字同形 ✓（B27F1 D-10 恒绿复证）** |
| **E-19** | 单子图（1 业务节点 `only`） | 两侧数据面同形 ✓（`sub:only`）；上游渲染 = **空簇也成簇**：`subgraph sub` + 节点行 + `end`（无内部边 · `:276-287`）⇒ freegraph 簇派生 MUST 基于**节点 id 前缀分组**（而非仅边分组）才能同形 |
| **E-20** | 不可达**非子图**节点 `ghost`（登记无入边） | 上游：`ghost` 入节点表 · 无出边 · **不入任何簇**；FR-028 静态可达过滤口径与簇框**无冲突**（可达子图照常拍平入簇 · 不可达业务节点保持散节点） |
| **E-21** | 不可达**子图**节点 `dead`（登记无入边） | 上游：占位**照常拍平**（`dead:inner_a/inner_b` · 拍平不看可达性）· 渲染 = **孤立簇** `subgraph dead … end`（含内部边 · 与父图无边相连）⇒ 与 E-19 同理：前缀分组派生天然覆盖 |
| **E-22** | first/last 检测失败回落 | 上游：`ghost`（E-20）或 `dead`（E-21）场景下无入边节点 >1 ⇒ `first_node()=None` ⇒ `__start__` 回落**普通圆形** `(<p>__start__</p>)` 且**无** `:::first`；`:::last` 同理（`graph.py:462-481` + `graph_mermaid.py:166-171`） |
| **E-23** | 渲染引擎现状核对 | freegraph `draw_mermaid()`（`contracts/graph.py:293` 起）：单流程「节点行（`_safe_id` + `_escape_label` + metadata `<hr/><small><em>`）→ 边行（实线/虚线/`&nbsp` 标签）」；`draw_mermaid_png()`（B23F1）只调 `draw_mermaid` 不解析文本 ⇒ 占位字节恒定 |
| **E-24** | PNG 面核对 | 实测：`draw_mermaid_png()` 返回 173 字节占位 PNG · **与 mermaid 内容无关** ⇒ 本增量对 B23F1 占位语义**零影响**（核对注记 · B23F1 零改动）。⚠️ **2026-12-17 回填（拆分而不删）**：B23F1 真实渲染增量（串行步 26）已交付 ⇒ 占位退役 · PNG **内容相关**（FR-025 翻转）——本注记的「与内容无关」为**历史时点事实**（B22F1 增量核对时点成立） |
| **E-25** | 依赖审计（裁定 9 前提） | frontmatter：默认渲染下内容**恒为常量**（`curve_style=LINEAR` 缺省 + `frontmatter_config=None` ⇒ 固定 5 行文本）⇒ 硬编码即可 · **不需 PyYAML**；classDef：`NodeStyles` dataclass 缺省三字段固定 + 逐字段 f-string ⇒ **常量**；体育场形：纯语法模板 + first/last 检测——freegraph **已有同构私有 helper** `_single_sourceless` / `_single_sinkless`（`_stategraph.py:947-963` · B27F1 照抄上游 `first_node()/last_node()`）；`<p>` 规则 = 裸名首尾字符属星号 / 下划线 / 反引号三字符之一的单字符检查 ⇒ **三样全部零新增第三方依赖**。唯一会引依赖的形态 =「开放 `frontmatter_config=` 参数让用户自配」（需 YAML 序列化）= X-11 关闭区 · **不在本增量范围** |

> **§1.3 补遗（同轮自我审计复跑 · 三条）**：
> ① **`xray=False` 渲染外观复核（实跑）**：frontmatter ✓ + classDef ✓ + 体育场形 ✓ +
> 无簇框 ⇒ 「外观与 xray 正交」（§2 派生点 6 · D-21）由**实跑**而非纯源码推断支撑；
> ② **`reid()` 复核（源码）**：上游 `Graph.draw_mermaid` 先 `reid()`（`graph.py` ·
> 仅对 UUID 形 id 改用 name · 重名加 `_i` 后缀）——langgraph 导出图 `id == name` ⇒
> **恒等映射**；freegraph `id == name`（H-8 口径）⇒ 无需对位物；
> ③ **「嵌套空子图节点蒸发」假设证伪（实跑）**：构造「root→r1→mid{m1, in2=不可达
> 单子图}」· `xray=True`——上游节点集合 = `['__end__','__start__','mid','r1']`，
> **`mid` 整体未拍平**（其内层图因 in2 孤立 ⇒ 无入边节点 >1 ⇒ `first_node()=None` ⇒
> 替换三条件不满足 ⇒ 保留占位）⇒ 渲染无簇框、**无节点蒸发**；freegraph 数据面同构
> 复证（`_replace_subgraph_node` 的 `_single_sourceless` 同检查 ⇒ 同保留占位）。
> **结论**：「零边前缀节点」形态被替换三条件 + trim 唯一性检查**双侧结构性排除** ⇒
> FR-030 的节点前缀分组派生与上游无发散可能，且天然满足 SC-002（全节点必现）⇒
> **无缺口、无新 DIFF、无需登记**。

### §2 裁定（续接裁定编号 · 完整问答 = Clarifications Session 2026-12-16）

- **裁定 9（= clarify Q1 · B 零依赖版 · 发起者 2026-12-16 拍板）**：`draw_mermaid()`
  全对齐上游**默认渲染**——① 结构簇框（§3 FR-030/031）；② frontmatter 常量块（FR-032）；
  ③ classDef 常量块（FR-033）；④ first/last 体育场形 + `<p>` 规则 + 检测失败回落
  （FR-034）。**保持项**：X-04 转义 + `["..."]` 标签容器（D-04 零回归 · 上游裸括号
  不转义 = 缺陷**不**照抄）· `draw_mermaid()` **签名仍无参**（X-11 · 样式参数族不开放）·
  X-08 / X-09 / X-12 / X-13 / X-14 不动。**翻转项**：X-05「无 frontmatter / 无样式输出」
  （破冻结面三条 · T-7 · 追认载体 = Clarifications Session 2026-12-16）。
  **动机**（发起者原话要旨）：「图框架除了 runtime 功能，本身服务于可视化——全对齐
  上游默认渲染，把可视化做到极致」；前提 = 依赖审计零新增依赖（E-25）。
- **裁定 10（= clarify Q2 · A · 发起者 2026-12-16 拍板）**：`get_subgraphs` 等价物
  **保持内部**（B27F1 R-7 载体 · 本步渲染簇框派生自 `Graph.nodes` id 前缀链 · 不需要
  公开方法）；公开决策登记为 **B34F1（IDE / SDK · v1 串行步 28）候选** + 生效条件
  「**B34F1 立项时核对承接**」；本步契约面**零新增公开符号**（门面 11 / 契约层 50 /
  runtime 32 恒定 · `public-api-snapshot.txt` 零改动）。
- **派生执行点写死**（照抄上游实测 · 非决策点 · 不问）：
  1. **簇成员派生 = `Node.id` 的 `:` 前缀链分组**（上游双通道：边分组 `:197-205` +
     节点分组 `:153-163`/`:276-287`；freegraph 取节点分组 ⇒ 空簇（E-19）/ 孤立簇（E-21）
     与上游默认渲染**实见形态**一致）；
  2. 簇 id = 前缀**末段**（`:213`）；簇内显示标签 = 现有 name/转义逻辑（B27F1 数据面
     `name` = 裸名 ⇒ 与上游 `:175` 同形）；节点 id = 拍平全名经 `_safe_id`（`:251` 同款）；
  3. **重名怪癖照抄**：簇末段冲突 ⇒ 内置 `ValueError`（`:214-220` **类型同款**；文案
     freegraph 风但点名重复簇名——先例 B15F1 `get_state_history`「类型同款 / 文案不同」）；
  4. 上游 `:211-212`「单边自环不成簇」例外：freegraph 数据面
     `_replace_subgraph_node` 的 `part_first`/`part_last` 唯一性检查**已排除**自环-only
     形态（不满足 ⇒ 保留占位 ⇒ 无前缀 ⇒ 自然无簇）⇒ 渲染面**无需复制**该检查
     （结构后果等价 · 登记为边界而非偏离）；
  5. `<p>` 包裹（裸名首尾字符属星号 / 下划线 / 反引号三字符之一）、first/last 体育场形与回落（E-22）、边标签
     >9 词 `&nbsp<br>&nbsp` 折行（`:233-242`）——全部照抄；
  6. **外观与 xray 正交**：frontmatter/classDef/形状与穿透深度无关（`xray=False` 的图
     同样输出 · 上游 `with_styles` 与 `xray` 无耦合）；
  7. **输出顺序确定性**：簇输出顺序 = 前缀在既有 `nodes` 元组中**首现顺序**；簇内节点
     行 / 边行沿用既有元组序 ⇒ 同图同文本（FR-020 扩展）。

### §3 新增功能要求（续接 FR-029）

- **FR-030（结构簇框 · 本增量主体）**: 对含 `:` 前缀节点 id 的 `Graph`，`draw_mermaid()`
  MUST 将子图内部节点 / 边以 `subgraph <前缀末段> … end` **簇框成组渲染**：簇成员 =
  `Node.id` 前缀链分组（多级前缀 ⇒ **嵌套簇** · 只展开一级递归）；**无内部边的簇
  （空簇）与与父图无边相连的簇（孤立簇）MUST 同样成簇**（E-19 / E-21 同形）；无 `:`
  前缀的节点 MUST 保持在簇外平铺区（⚠️ **2026-12-16 analyze 轮注记（拆分而不删）**：
  位置与顺序以**契约 §9.1 布局**为准——平铺区节点行在前 → 边区与簇块按前缀首现序
  交错 → classDef 块尾 · plan D-21 · 原「簇前 / 簇后分区」措辞以此为准）。
- **FR-031（簇重名显式失败 · 怪癖照抄）**: 两个及以上簇的**末段名冲突**时，`draw_mermaid()`
  MUST 抛内置 `ValueError` 且消息点名重复簇名（上游 `graph_mermaid.py:214-220` 类型同款）。
  ⚠️ FR-018 的「任何 `Graph` 返回非空 `str`」相应收窄为「**任何非病态 `Graph`**」——
  重名簇 = 病态形态（上游同样失败 · 拆分而不删：空图 / `data=None` 等非病态判词不变）。
- **FR-032（frontmatter 常量块）**: 输出 MUST 以下游兼容的**固定 YAML frontmatter 块**
  开头（`---\nconfig:\n  flowchart:\n    curve: linear\n---\ngraph TD;`——上游默认渲染
  同款 · `graph_mermaid.py:144-152` 实跑形态 · **硬编码文本** · MUST NOT 引入 YAML 序列化
  依赖）。本条**翻转** 2026-11-20 裁定 5 的「MUST NOT 输出 YAML frontmatter」头部段与
  X-05（T-7 登记）。
- **FR-033（classDef 常量块）**: 输出 MUST 含上游 `NodeStyles` 缺省三行 classDef
  （`default fill:#f2f0ff,line-height:1.2` / `first fill-opacity:0` / `last fill:#bfb6fc`
  · `graph_mermaid.py:289-291` 实跑形态 · 常量文本 · 无条件输出——含空图）。
- **FR-034（first/last 体育场形 + `<p>` 规则 + 回落）**: ① **唯一**无入边节点（first）
  MUST 渲染为体育场形并挂 `:::first` 类（`id(["<label>"]):::first` 语义容器 · 标签内容
  仍走 FR-035 转义）；唯一无出边节点（last）同理 `:::last`；检测 MUST 复用
  `_single_sourceless` / `_single_sinkless`（B27F1 同构 helper · 多或缺 ⇒ `None`）；
  ⚠️ **2026-12-16 plan 轮注记（拆分而不删）**：该两 helper 住 L3 `_stategraph.py`，
  L1 `contracts/graph.py` **不得**跨层 import（ARCH-1）⇒「复用」判据 = **同算法同语义**
  的 L1 私有谓词实现（plan 决策 D-18 · 6 行纯谓词 · 非重复载体）；
  ② 检测失败 MUST 回落 **M2 普通格式**（`\t{id}["{label}"];` 方形容器 · **不挂**类标记
  · 回落**行为**与 E-22 同形（无形状装饰无类标记）· 容器保持方形见 FR-035 / plan
  D-17——E-22 的上游回落为圆形 `(...)`，freegraph 不照抄容器）；③ 裸名首尾字符均属
  `` * _ ` `` ⇒ 标签 MUST 以 `<p>…</p>` 包裹（`graph_mermaid.py:176-181` 同款）。
- **FR-035（X-04 保持边界 · STRICTER 不翻转）**: 标签转义（`_escape_label`）与
  `["..."]` 引号容器 MUST 原样保持（D-04 / SC-005 合法性判据**零回归**）；上游裸括号
  不转义形态（P-08 缺陷源）MUST NOT 照抄；簇框 / 形状装饰 MUST NOT 削弱转义（容器语法
  变化不改变标签内容的转义纪律）。
- **FR-036（渲染引擎零重造 · W3/Q3 红线 · 结构断言）**: 簇框与外观三件 MUST 是既有
  `Graph.draw_mermaid()` **单一渲染流程内的增量输出**（节点行 / 边行 / 簇块 / 头尾块
  同一函数产出）；MUST NOT 出现第二个平行 mermaid 生成器；`draw_mermaid()` 签名 MUST
  保持**无参**（X-11）；`Graph` / `Node` / `Edge` 字段与构造签名 MUST NOT 变化；
  MUST NOT 新增任何公开符号（裁定 10）。
  ⚠️ **2026-12-16 analyze 轮注记（拆分而不删）**：「无平行生成器」的**可判定守卫** =
  AST 单一事实源断言（`src/freegraph/contracts/graph.py` 的**代码**字符串字面量中含
  `graph TD;` 者**恰 1 处** · 排除 docstring · 实现后该 1 处 = frontmatter 常量块）+
  签名无参断言（`inspect.signature(Graph.draw_mermaid)` 无参数）——落点 = tasks
  **T064⑥ 守卫件**（预期即绿 · 先例 B10F1 I-19 结构断言）；公开面不变由 T079 快照
  核对承担。
- **FR-037（零依赖红线）**: frontmatter / classDef / 形状 / `<p>` / 折行 MUST 全部以
  常量文本 + 标准库字符串处理实现；MUST NOT 引入 PyYAML 或任何第三方 import；
  `dependencies = []` 不变；渲染路径零出站判词（SC-001 / A2）不变。
- **FR-038（配套面零回归与共存）**: ① **数据面零改动**：`xray=False` / 无子图图的
  `nodes`/`edges` 逐项相等判词（D-09 / SC-003）**逐字不变**；B27F1 数据面判词（D-10 ·
  四深度语义）**恒绿**；② **metadata / `defer` / `__interrupt` 与簇框共存**：簇内节点行
  MUST 沿用既有 metadata 渲染（X-04 / P4 口径 · `<br/>` 连接 STRICTER 保持）；③ **静态
  可达性过滤（FR-028）不变**：不可达业务节点不入簇不出边（E-20）；不可达子图占位照抄
  上游拍平成孤立簇（E-21 · 数据面 B27F1 已定 · 渲染面跟随）；④ **PNG 面零影响**：
  B23F1 占位语义不变（E-24 · 核对注记 · B23F1 零改动）；⑤ **确定性**：同图多次
  `draw_mermaid()` 逐字相同（FR-020 / SC-011 扩展到新输出）。
- **FR-039（裁定 10 处置）**: `get_subgraphs` 等价物 MUST 保持内部（不新增公开方法 /
  公开符号）；B34F1 候选登记 + 生效条件「B34F1 立项时核对」MUST 落入
  `harness/features/README.md` 承接注记（§9 义务表）。

### §4 新增成功判据（续接 SC-018）

- **SC-019**: 嵌套图 `get_graph(xray=True).draw_mermaid()` 输出含簇框，且**簇集合 +
  簇成员 + 嵌套形态**与上游实跑一致（结构投影值对拍 · 上游缺席即 skip · 假 SAME == 0 ·
  判词三态）。
- **SC-020**: 多级嵌套 = 嵌套簇形态（E-18 同形）；深度收敛（`xray=1/2`）与单子图空簇
  （E-19）形态同上游。
- **SC-021**: `xray=False` 与无子图图的数据面 D-09 / SC-003 判据**回归恒绿**（逐字不变）。
- **SC-022**: 簇末段重名 ⇒ `ValueError`（类型同款 · 消息点名重复名）。
- **SC-023**: first/last 唯一 ⇒ 体育场形 + `:::first` / `:::last`；多源 / 无源 ⇒ 回落
  普通形状无类标记（E-22）。
- **SC-024**: `metadata` / `defer` / `__interrupt` 标记在簇内节点行照常出现（X-04 / P4
  口径）。
- **SC-025**: 特殊字符节点名（D-04 场景）在新输出下合法性判据**零回归**（转义 + 容器
  保持）。
- **SC-026**: 零依赖门禁恒绿：渲染路径零第三方 import · `dependencies = []` · 断网
  必然成功 · 出站 = 0。
- **SC-027**: 确定性：同图多次导出逐字相同（含 frontmatter / classDef / 簇序）。

### §5 差分场景组续接（D-16 起 · 判词目标）

> **对拍纪律（沿用既有 + 明确投影口径）**：上游缺席即 skip · **结构投影值对拍**——
> 比对项 = ① 簇集合（末段名）② 簇成员（拍平节点 id 集合）③ 嵌套关系 ④ frontmatter /
> classDef / 形状标记（`:::first` / `:::last` / `<p>`）**存在性**；MUST NOT 断言全文逐字
> 相等（容器形态 / 转义 / 文案 = 已裁区 X-04 / X-11 · 与上游必然不同）。

| # | 场景 | 断言（可判定） | 判词 |
|---|---|---|---|
| D-16 | 单层嵌套 `xray=True`（E-17 图型） | 簇集合 = `{sub}`；`sub` 成员 = `{sub:inner_a, sub:inner_b}`；frontmatter/classDef/`:::first`/`:::last` 存在 | SAME（目标） |
| D-17 | 多级嵌套 + 深度收敛（E-18 图型 · `xray=True/1/2/0`） | `True`/`2`：嵌套簇 `mid > in2`；`1`：`mid` 簇含占位 `mid:in2`；`0`：无簇（占位 `mid`） | SAME（目标） |
| D-18 | 单子图空簇（E-19） | 簇 `sub` 存在且成员 = `{sub:only}`（无内部边） | SAME（目标） |
| D-19 | 不可达 ghost + 不可达子图 dead（E-20/21） | ghost 不入簇；`dead` 成孤立簇（成员 = 拍平节点）；first/last 回落形态一致 | SAME（目标） |
| D-20 | 簇重名（父图子图 `a` + 嵌套子图内同名 `a`） | 两侧均 `ValueError`（类型同款 · 文案不参与对拍） | SAME（目标） |
| D-21 | `xray=False` 渲染（⚠️ 实证来源 = **§1.3 补遗①**（2026-12-16 analyze 轮订正 · 原引 E-23 系「现状核对」条目）· 图型同 D-09） | 数据面与 D-09 复证一致；渲染含 frontmatter/classDef（外观与 xray 正交 · §2 派生点 6） | SAME（目标） |
| D-22 | 簇内 metadata / defer（`add_node(…, metadata=…, defer=True)`） | 簇内节点行含 metadata 渲染；多行 `<br/>`（freegraph STRICTER 注记） | STRICTER（X-04 口径保持） |

### §6 Upstream Parity 续接（P-20 起）

| # | 语义点 | 上游实现（版本 + `路径:行号` · 2026-12-16 重核） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-20 | 子图簇框渲染 | `langchain-core 1.9.1 graph_mermaid.py:153-163,197-287`：节点/边按 `:` 前缀分组 ⇒ `subgraph <末段> … end`（:213 末段 id · :254-261 一级展开递归 · :276-287 空簇）· 重名 `ValueError`（:214-220） | 簇成员 = `Node.id` 前缀链分组（§2 派生点 1）· 末段 id / 嵌套 / 空簇 / 孤立簇 / 重名失败全照抄 | **SAME（目标）** | 结构面（:223 发出不受 `with_styles` 门控）；v1 圆满① 的层级还原依据 |
| P-21 | 默认渲染外观三件 | `graph_mermaid.py:144-152`（frontmatter 常量）/ `:289-291` + `NodeStyles` 缺省（classDef 常量）/ `:166-171` + `graph.py:462-481`（first/last 体育场形 + 回落）/ `:176-181`（`<p>` 规则）/ `:233-242`（边标签折行） | 常量文本 + 纯语法 + 既有**同算法**谓词（L1 私有 · plan D-18 · ARCH-1 ⇒ 非跨层复用 · E-25 零依赖审计）；**例外**：标签容器保持 `["..."]` + 转义（X-04 STRICTER · 视觉等价 · D-04 零回归） | **SAME（目标 · 容器例外注记）** | 裁定 9 = 发起者「可视化做到极致」；容器例外非偏离（等价渲染 + 更稳输出） |
| P-22 | 簇重名失败信号 | `graph_mermaid.py:214-220`：`ValueError`（消息点名重复子图名） | `ValueError` 类型同款 · 文案 freegraph 风点名重复簇名 | **SAME（类型）/ 文案不同** | 先例 B15F1 `get_state_history`「类型同款 / 文案不同」判词口径 |

### §7 破冻结面登记（裁定 9 · T-7 · 宪法「破冻结面的三条」）

| # | 冻结面 | 回溯修订位置 | 冻结断言处置 | 追认 / 承接方 |
|---|---|---|---|---|
| **T-7** | B22F1 M2 渲染判词：「输出以 `graph TD;` 开头 · MUST NOT 输出 YAML frontmatter / 样式输出」（裁定 5 头部段 + X-05 + P-07） | `src/freegraph/contracts/graph.py` `draw_mermaid()`（簇框 + 外观三件）· 本 spec 注记批（已完成）· `contracts/graph-export-contract.md` / `contracts/upstream-parity.md`（plan 轮回填） | **拆分而不删**：转义 / 容器 / 确定性 / 空图非空断言**保留**；「无 frontmatter」「以 `graph TD;` 起始」断言**翻转为新判词**（FR-032/033）；会变红的既有断言清单 MUST **沙箱实测列全**（候选：M2 渲染文本断言前缀位 / frontmatter 缺席断言 / SC-002 逐名断言复核 / acceptance 脚本 / freeze guards——**MUST NOT 只凭推理** · 宪法 v1.11.0 · 义务 ①） | 发起者 **2026-12-16 追认**（载体 = Clarifications Session 2026-12-16 · 依赖审计 E-25 前提成立）· 具名承接 = **本增量（串行步 25）** |

### §8 v1.0 完整性审计（可视化三点镜头 · 发起者定义）

| 点 | 定义 | owner | 状态 |
|---|---|---|---|
| ① | 图可以导出 **mermaid**（嵌套图导出完整 = 子图场景收口） | **本增量**（基础面 M2 已交付 · 本子图场景交付后 ① 完整） | 交付中（本增量） |
| ② | **运行时事件流数据可导出**（可加载第三方平台 · 如 LangFuse） | B8F2 / B35F1 | ✅ 已交付 |
| ③ | **不亲自做交互式 IDE** · 留下可调用钩子 / 接口 / SDK | B34F1（v1 串行步 28） | 待立项；**裁定 10 登记**：`get_subgraphs` 公开面 = B34F1 SDK 候选 + 生效条件「立项时核对」 |

**纪律**：本节**无**任何「留给 v2」的 runtime 项（v2 已取消 · COMPAT 2026-11-26）；
上表全部缺口均有 **v1 owner**。旧报告 `harness/reports/图框架的行业定位.md` 的
「③ 推到 v2」定位已被 v1 圆满清单取代（仅取分析框架）。

### §9 回溯修订义务表（本增量交付批 · 本轮只改 spec · 其余登记如下）

| 文件 / 目录 | 动作 | 批次 |
|---|---|---|
| `specs/b22f1-get-graph-mermaid/spec.md` | 本轮落点 ✅（增量节 + 注记批 + 裁定 9/10） | **本轮已完成** |
| `COMPAT.md` | :50 行销账「数据面 + **渲染消费核对**均已交付」· :110 步 25 状态 · :180 `Graph` 机读行回填新外观注记（frontmatter/classDef/簇框/体育场形 + X-04 容器例外）· :275 F 域「无样式 / 无 `xray`」旧口径重读 | implement 批 |
| `specs/b27f1-subgraph/` | **W3 状态回填**「已兑现」（spec 承接节 + `tasks.md` W3 注记 · 不重复销账：B27F1 只销数据面） | implement 批 |
| `specs/b22f1-get-graph-mermaid/contracts/` | `graph-export-contract.md`（渲染契约：簇框 + 外观 + 重名失败）/ `upstream-parity.md`（P-20…P-22 锚点回填）/ research.md（E-17…E-25 回填 §2） | plan / implement 批 |
| `src/freegraph/contracts/graph.py` | `draw_mermaid()` 簇框 + 外观三件接线（**渲染引擎零重造** FR-036 · 数据面 `_stategraph.py` **零改动**） | implement 批 |
| `tests/` | xray 渲染单测（FR-030…039 逐条）+ 差分 D-16…D-22（`tests/differential/` · 缺席即 skip）+ **既有冻结断言扫描清单（沙箱实测 · v1.11.0）**——候选红点：M2 渲染文本前缀断言 / 「无 frontmatter」断言 / 容器形态断言 / SC-002 复核 / acceptance 脚本 / freeze guards / 计数断言（Q2=A ⇒ 计数应零变）——**MUST 实测列全 · MUST NOT 只凭推理** | plan（清单）+ implement（翻转批） |
| `harness/verification/B22F1/` | 若存在验收面则同批同步（承接义务 ②）；否则在 **B25F1 终验登记**（子图 xray 渲染覆盖） | implement 批 |
| `harness/demo/` | 嵌套图 xray 导出用例扩展（`target.py` 只读基准 **不动** · 扩展落 demo 自有工件） | implement 批 |
| `harness/features/README.md` + 下游提示词初稿 | **B25F1** 承接注记（终验覆盖子图 xray 渲染 · 已有 B10F1/B27F1/B9F1 先例 · 只接线）；**B34F1** SDK 候选登记（`get_subgraphs` + 生效条件「立项时核对」） | implement 批 |
| `plan.md` / `tasks.md`（本 feature） | 增量任务化（本增量节 → 任务分解 · 含扫描清单任务） | **✅ 已完成（plan 轮 + tasks 轮 · 2026-12-16 · 拆分而不删：原「下一步（plan 轮）」为 clarify 轮时点口径）** |
| `public-api-snapshot.txt` | **零改动**（裁定 10 = A · 零新增公开符号） | ——（核对项） |
| `specs/b30f1-*`（步 29 · async） | **核对结论（clarify 轮已完成）**：上游 `get_graph` / `Graph.draw_mermaid` 均**同步静态面**（无 async 变体）⇒ freegraph 无 async 镜像义务 · B30F1 立项时注记即可 | ——（已核对） |

### §10 承接义务三条（现行）

1. **既有冻结断言扫描清单**（义务 ① · 宪法 v1.11.0）：T-7 涉判词翻转 ⇒ plan 轮 MUST
   **沙箱实测**列全会变红的断言点（§9 `tests/` 行候选清单为初值 · 非定稿）；
2. **验收面同批同步**（义务 ②）：`harness/verification/B22F1/`（或 B25F1 登记）；
3. **现行口径重读**（义务 ③）：门面 **11** / 契约层 **50** / runtime **32** / COMPAT
   机读段 **57** 行——裁定 10 = A ⇒ 四项**恒定**（任何 +1 即越界信号）。

### §11 W3 边界守卫 + B27F1 已签判词处置

| B27F1 资产 | 本增量处置 |
|---|---|
| Q3 冻结裁定「数据面 = B27F1 · 渲染/样式/PNG 消费面 = B22F1/B23F1 既有能力（零改动或仅消费核对）」 | **遵守**：本增量 = 「消费核对 + 渲染面增量输出」· 数据面零改动 · 渲染引擎零重造（FR-036 结构断言） |
| FR-015（xray 递归数据面 · 四深度语义）/ D-10（两侧同构判词） | **逐字不变 · 恒绿**（E-17/E-18 复证；渲染面只消费其产物） |
| FR-016（渲染面零改动归 B27F1 自身） | 边界如实：B27F1 自身零改动 ✓；本增量在 B22F1 名下改渲染面 = Q3 指定的消费面 owner |
| W3 承接条目 | 交付后**回填「已兑现」**（§9 义务表 · implement 批） |
| `get_subgraphs` 等价物（内部载体） | 保持内部（裁定 10）· B34F1 候选登记 |

### §12 下一棒

1. **本轮只改 spec · 尚未实现**（`src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`
   零改动 · §9 义务表登记）；
   ⚠️ **时点注记（拆分而不删 · 2026-12-16 analyze 轮）**：本条为 **clarify 轮口径**——
   plan 轮 / tasks 轮已完成 `plan.md` / `tasks.md` 增量节（✅）；`src/` / `tests/` /
   `COMPAT.md` 仍零改动（实现归 `/speckit.implement`）；
2. 下一步 = **`/speckit.plan`**（或先更新本 feature `plan.md` / `tasks.md` 做增量任务化）
   ——plan 轮 MUST 产出：冻结断言扫描清单（沙箱实测 · 义务 ①）+ D-16…D-22 差分设计 +
   FR-030…039 任务化（✅ **已完成** · 扫描清单 = plan 增量节 R-09…R-19 沙箱实测）；
3. 后继链：步 26 B23F1（PNG · 预期零影响 · E-24 注记）—— ✅ **2026-12-17 已交付**
   （真实渲染增量 · 串行步 26 · 裁定 11/12/13：内核接线 + 簇盒 + 占位退役；
   E-24 判据已按 FR-025 翻转为内容相关 · 见 B23F1 spec 增量节）→ 步 28 B34F1（SDK · 裁定 10
   候选生效点）→ 步 29 B30F1（async · 已核对无镜像义务）→ 步 30 **B25F1 终验**
   （覆盖子图 xray 渲染）。
