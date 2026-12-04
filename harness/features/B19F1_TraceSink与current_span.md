# B19F1 · `TraceSink` 接入 + `current_span()` + 默认关闭

> **本文件是 `/speckit.specify` 的提示词初稿。** 执行 `/speckit.specify` 时，
> 把下方「提示词正文」整段作为特性描述传入。
>
> | 项 | 值 |
> |---|---|
> | feature ID | `B19F1` |
> | 所属 功能块 | B19（`TraceSink` + `current_span`） |
> | 架构层 | L5 可观测层 |
> | 里程碑 | M3 可诊断（第 24 个） |
> | 前置依赖 | **B18F1** |
> | 规模 | 原估算 840 行（实现 380 / 测试 460）；承接义务上浮，实施实测回填 · 3 人日 |
> | 建议 short-name | `b19f1-tracesink-current-span` |
> | MVP 必需（★） | 否 |

---

## 提示词正文

### 1. 目标

把 B18F1 生产的 span **推送给用户注入的接收端**：提供 `TraceSink` 协议接入点与
`current_span()` 上下文 API，使「当前 span」在嵌套调用中可被访问；并交付**逐节点补充
trace 记录**（`TraceRecord` / 可选 `on_trace_record` / 触发源 / 并发组 / 屏障组 / JSON 降级），
承接 B9F1 / B11F1 / B12F1 / B7F4 / B18F1 的只接线条款。
本 feature 的判定是：**嵌套 span 父子关系正确；不注入 tracer 时零副作用；补充记录与节点 span 一一对齐**。

### 2. 背景与上下文

- **C23（可观测挂钩）**：`tracer` / callback 接口——**默认关闭**；用户**显式传入**
  才生效。freegraph **不用 `RunnableConfig` 的 `callbacks`**（那是 `langchain-core`
  类型，复用即破红线），而是自有 `TraceSink` 协议。
- **C24（当前 span 上下文）**：`current_span()`（对标 LangSmith 的
  `get_current_run_tree`）——**LangSmith 特有 → freegraph 自有协议**；是多 agent
  嵌套 trace 的基础。
- **默认关闭的含义**：**没有注入 `TraceSink` 时，freegraph 的行为与没有可观测层
  完全一致**——不推送、不分配、不出站。这与 LangChain 形成鲜明对照（LangChain 在
  `LANGSMITH_API_KEY` 存在时**自动开 tracing**，Q3 实测）。
- ✅ **缺口 3 已关闭（D11 批准 2026-11-05）**：`stream()` 与 `TraceSink` 仍是**两条
  事件通道**，但**共享同一 `run_id` / `thread_id`**（关联约定已冻结，见 §7）。
- **承接条款（B9F1 → B19F1 · M3 · `Command` 跳转的触发源暴露口径）**：B9F1 已交付 `Command`
  原语的**运行期语义**（`goto` / `update` / `Command.PARENT`）并**冻结**了跨 feature 的接口口径
  ⇒ **本 feature MUST** 照它写：
  - **触发源同源口径**：B9F1 已把 `Command.goto` 落在 B7F1 的**边触发源**空间
    （标识 `("e", 源节点名)`）⇒ `goto` 与**静态边**的触发源**同源** ⇒ 若 span 要展示
    「这个节点是被什么触发的」，**MUST** 由本 feature 在**触发判定层统一暴露**
    （静态边与 `goto` **一起**给）⇒ **MUST NOT** 只暴露 `goto` 一类（否则可观测面只剩一半）；
  - **不预留口径**：B9F1 **刻意未**在结果对象/调度状态里新增任何「跳转观测字段」
    （B7F1 的 `SuperStepResult` **四字段冻结面**不动 · 跳转的可观察证据 = 下一轮 `executed` +
    L1 的 `StateSnapshot.next`）⇒ 本 feature **MUST NOT** 期待 B9F1 预先提供跳转记录
    ⇒ 触发源信息 **MUST** 由本 feature 自行在**调度层**取得。
  该口径由 B9F1 的 `specs/b9f1-command-primitive/spec.md`（FR-002 / FR-022 / 裁定 1 / 裁定 18 /
  裁定 19）落成。

- **承接条款（B12F1 → B19F1 · M3 · 并发语义的可观测出口）**：B12F1 已交付**并发执行内核**
  （同一 super-step 内多节点并发 · 错误传播 · `GraphInterrupt` 收集）并**冻结**了跨 feature 的
  接口口径 ⇒ **本 feature MUST** 照它写：
  - **并发分组口径**：B12F1 已把「同一 super-step 内的**全部**被触发的节点任务**并发**执行」
    落成（并发度 = `min(本轮任务数, max_concurrency)` · **缺省上限 `min(32, cpu+4)`** · 上游同款 ·
    **线程**实现 · 执行期**零共享状态写**）⇒
    若 span 要展示「这个节点与哪些节点**同轮并发**」，**MUST** 由本 feature 在**调度层统一暴露**
    ⇒ **MUST NOT** 只暴露「这个节点跑了多久」而漏掉「它与谁并发」；
  - **不预留口径**：B12F1 **刻意未**新增任何 span / trace / 结果字段（`SuperStepResult`
    **四字段冻结面**不动 · `freegraph.runtime` 的导出面**仍 20**）⇒ 本 feature **MUST NOT**
    期待 B12F1 预先提供并发分组信息 ⇒ 并发分组信息 **MUST** 由本 feature 自行在**调度层**取得；
  - **确定性口径**：B12F1 的「**完成时刻**」在并发下**不确定**，但「**合并顺序** / **报告顺序**」
    恒为**节点名序**（**上游同款** · `langgraph/pregel/_algo.py:482` 的 `sorted(triggered_nodes)`）
    ⇒ 若 span 需要「执行次序」，**MUST** 采用**节点名序**这一**确定性**口径
    ⇒ **MUST NOT** 用「完成时刻」排序（那在并发下是**竞态**）⇒
    ⇒ **MUST NOT** 用「节点表（声明）顺序」（初版口径 · 已被 **2026-11-12 P2-c** 取代）。
  该口径由 B12F1 的 `specs/b12f1-concurrency-errors/spec.md`（**FR-009 / FR-016** · 裁定 3 / 4 / 12 ·
  上游对照 **P-17**）落成。

### 3. 用户场景

**P1 — 把运行轨迹接到我自己的系统**
作为用户，我实现一个 `TraceSink`（收 `on_span_start` / `on_span_end`）并传给 freegraph，
从而在**自己的**日志系统里看到每次运行的轨迹——不需要任何 SaaS 账号。

- **独立验收**：注入 sink 后，节点执行触发 `on_span_start` / `on_span_end` 配对调用。

**P2 — 嵌套调用能还原调用树**
作为用户，我的节点里调用了另一个「子任务」，我希望 span 呈父子结构而非平铺。

- **独立验收**：嵌套场景下子 span 的 `parent` == 父 span。

**P3 — 不注入就完全没这回事**
作为用户，我不诊断时，希望 freegraph **完全静默**（无推送、无开销、不读环境变量）。

- **独立验收**：未注入 sink 时，`on_span_start` 调用数 == 0；依赖闭包无变化。

### 4. 功能需求

- **FR-001**：系统 MUST 支持把 `TraceSink` 实例注入运行时（注入点形态 MUST 在 spec 中
  写死：编译期关键字或运行配置，两者择一并说明理由）。
- **FR-002**：注入生效时，每个 span 的开始 MUST 触发 `on_span_start`、结束 MUST 触发
  `on_span_end`，且**成对**（异常路径下也 MUST 成对）。
- **FR-003**：系统 MUST 提供 `current_span()`：返回**当前** span（无当前 span 时
  返回空值语义，MUST NOT 抛异常）。
- **FR-004**：`current_span()` MUST 支持**嵌套**语义（内层结束后外层恢复为当前 span）。
- **FR-005**：**未注入 sink 时 MUST 零副作用、零开销**——MUST NOT 创建 span、
  MUST NOT 触发任何回调、MUST NOT 读环境变量。
- **FR-006**：`TraceSink` MUST 是**协议**（`typing.Protocol`），用户无需继承基类
  （B2F1 已冻结）。
- **FR-007**：系统 MUST NOT 引入 OTel SDK 运行时依赖（v1 硬约束；OTLP 属 B21F1）。
- **FR-008**：系统 MUST NOT import `langchain` / `langchain-core`；MUST NOT 读环境变量。

### 5. 成功标准

- **SC-001**：嵌套 span 的父子关系正确（子 span `parent` == 父 span，100%）。
- **SC-002**：不注入 tracer 时零副作用（回调调用数 == 0；span 创建数 == 0）。
- **SC-003**：`on_span_start` / `on_span_end` 在正常与异常路径下均**成对**。
- **SC-004**：`current_span()` 在嵌套内返回内层 span、退出后恢复外层。
- **SC-005**：freegraph 运行时依赖闭包**仍为空集**（零第三方运行时依赖）。

### 6. 验收判据（= 立项书 §5.2 B19F1 小目标，逐条可判定）

> 小目标原文：嵌套 span 父子关系正确；不注入 tracer 时零副作用；补充记录与节点 span 一一对齐

| # | 判据 | 判定方式 |
|---|---|---|
| A1 | 嵌套 span 父子关系正确 | 父子断言（`parent` 引用相等） |
| A2 | 不注入 tracer 时零副作用 | 回调计数 == 0 且 span 创建计数 == 0 |
| A3 | `current_span()` 可用 | 嵌套场景断言 + 空上下文行为断言 |
| A4 | 注入即推送、成败皆成对 | start / end 计数相等、按 `id` 配对；异常原样重抛 |
| A5 | 与 `stream()` 同源同 id | 同一次运行的 `run_id` / `thread_id` 逐字相同 |
| A6 | 补充记录与 span 对齐 | `record 数 == 节点 span 数`；触发源 / 并发组 / 屏障组可判定 |

### 7. 关键实体与契约

| 实体 | 语义 | 对应契约 |
|---|---|---|
| `TraceSink`（协议） | `on_span_start` / `on_span_end` / `current_span` | **C23** |
| `current_span()` | 当前 span 上下文 | **C24** |
| `TraceRecord` / 可选 `on_trace_record` | 每节点任务一条补充 trace 记录（触发源 / 并发组 / 屏障组 / input-output / error；与 `Span` 分离） | **B9F1 / B11F1 / B12F1 / B7F4 / B18F1 承接** |
| 两通道关联 | `stream()` 与 `TraceSink` 共享 `run_id` / `thread_id` | **✅ 已冻结（D11，2026-11-05）** |

> ✅ **口径（已冻结 · D11 批准 2026-11-05）**：立项书 §5.8.3 的**缺口 3** 已关闭——
> `stream()` 产出的事件与 `TraceSink` 收到的 span **共享同一 `run_id` / `thread_id`**，
> MAY 按 id 合并为一条时间线（Q8 §3.4.1 / 立项书 §5.3.1 / 宪法原则 VII）。
> - `run_id` 由运行时在每次运行开始时生成（**用户不设置**）；`thread_id` 由 `RunConfig`
  承载；
> - **本 feature 的义务**：`TraceSink` 收到的每个 span MUST 带 `run_id` / `thread_id` /
>   节点名 / `checkpoint_id`（与 `stream()` 事件同源同 id）。

### 8. 边界（本 feature 明确不做）

- 不实现本地 trace 存储与查询（属 B20F1 / B20F2）。
- 不实现 OTLP 导出（属 B21F1）。
- 不实现 `compile(tracer=)` 之外的注入形态（若选运行配置注入，则本 feature 只提供该形态）。
- 不实现前端 UI（v2 / B26）。
- 不实现评测 / 数据集（永不做）。
- 不自研 OTLP 编码（v2 / B21F1 明确不采用）。

### 9. 红线与质量门禁

- **依赖门禁（阻断，红线）**：无 `langsmith` / `langchain*` / `langgraph*`；
  v1 不引入 `opentelemetry-*` 运行时。
- **零出站 / 零环境变量**：**环境变量存在也不得改变任何行为**（宪法原则 I 的
  「反着做」要求——只有用户显式注入才生效）。
- **ARCH-1 / ARCH-3**：L5 只依赖 L1；跨层只经由协议 + 纯数据。**已登记例外**：**R-1**
  （`_stategraph.py` → `observability/_inject.py`，已批准）· **R-2**（`_inject.py` **仅**绑定
  `runtime._span_hook.bind_span_tracer`，**不读** `_stream_context`；ARCH-3 已登记）。
- **人工门禁**：`harness/verification/<feature>/manual-verification.md`。
- **证据门禁**：与 LangSmith `get_current_run_tree` 的对应关系须标注来源。

### 10. 交付物与后续

- **交付物**：`TraceSink` 接入点、`current_span()`、默认关闭机制、嵌套父子关系测试、
  **逐节点补充 trace 记录（`TraceRecord` / 可选 `on_trace_record` / 触发源 / 并发组 /
  屏障组 / JSON 安全降级）**、人工验证记录。
- **后续解锁**：**B20F1**（本地 Trace 存储：JSONL 后端）→ **B20F2**（查询 API +
  SQLite 后端）→ **B21F1**（OTLP 导出）。
- **形态联动（必读）**：`harness/demo/README.md` 明确列出「`compile(tracer=)` 注入
  `TraceSink` 的载体」是**待锁定的形态**，随 **M3 各 feature 的 spec** 一同锁定。
  本 feature 正是锁定它的时点——spec 必须在「编译期关键字」与「运行配置」之间**择一**，
  并写明理由；锁定后 `harness/demo/README.md` 的对应条目应更新。

---

## 下游承接（**B7F4** · 2026-11-13 · **只接线 · 逐条最小改动**）

- **D-7 · 「屏障的触发」这一可观测事实的出口**：本 feature **零新增** span / trace /
  结果字段 ⇒ ⇒ 「**某个节点是被哪个（组）触发的**」这一可观察事实 **MUST** 由 **B19F1**
  在 **trace 层统一暴露**（与 **B12F1 的下游承接 D-3**（并发分组口径）**同款**）⇒ ⇒
  ⇒ **B19F1 MUST NOT** 期待本 feature **预先提供屏障分组信息** ⇒ ⇒
  ⇒ 本 feature **MUST NOT** 自造可观测字段（**零新增导出符号**）⇒ ⇒ 判据 **FR-022** / 裁定 18。
  ⇒ 落点：`specs/b7f4-multisource-join/spec.md` 的**承接条款 D-7** · 登记项 **PR-4**。

## 依据

- 立项书 §5.2（B19F1 行）、§5.3（C23 / C24）、§5.4（P3 `TraceSink` 协议）、
  §5.8.1（可视化 12 项之「Trace · span 推送」）、§5.8.3（缺口 3 / D11）、
  §9.2（验收脚本形态与 API 形态一并确定的约定）、§9.1（门禁）。
- 契约权威：`harness/reports/Q8-图运行时最小契约.md` §3.4（C23 / C24）。
- 验收脚本约定：`harness/demo/README.md`（M3 待锁定形态清单）。
- 宪法 `.specify/memory/constitution.md`：原则 I（环境变量存在也不得改变行为）、
  原则 IV（可观测性 · 默认关闭）。

## 下游承接（B11F1 · 2026-11-14 · 只接线 · 逐条最小改动）

- **D-5（B11F1 → B19F1 · M3 · 触发源暴露）**：fan-out 任务与静态边 / `goto` 同为下一轮任务，但它是**派发任务**（不是边触发源）⇒ B19F1 在调度层统一暴露时 MUST 把 fan-out 任务一并纳入（静态边 + `goto` + fan-out 一起给）⇒ MUST NOT 只暴露静态边一类。

## 下游承接（B8F2 → 本 feature · 2026-11-20 · 只接线）

- **D-3（B8F2 → B19F1 · M3 · 两条事件通道独立、按 id 合并）**：`stream()` 事件与 `TraceSink` span **不互为前置**；二者 MUST 共享同一 `run_id` / `thread_id`（D11 已冻结）。
- **载体 = L2 私有 contextvar** `_STREAM_RUN_ID` / `_STREAM_THREAD_ID`（由 `StreamSession` 绑定）；**L2 `_run_round` 读取同一对值并写入节点 start `Span`**；B19F1 从该 span 继承 `run_id` / `thread_id`，**不直接读取** `_stream_context`。
- **ARCH-3 例外（plan R-6，已收窄）**：B18F1 / L2 只读取运行期 `str | None` 元数据；B19F1 **不使用**该 L5 读取例外；MUST NOT 反向要求 `stream()` 先落地，亦 MUST NOT 把 trace 数据塞进 `stream()` 信封。

## 下游承接（B8F3 → 本 feature · 2026-11-20 · 只接线）

- **D-2 / D-3（B8F3 → B19F1 · M3 · `context` 与 trace 的关系 / 不得回退）**：C21 的 `context` 是节点只读运行期上下文，**不是** `TraceSink` / `Span.context` 的字段；本 feature MUST NOT 复用 `Span.context` 承载 C21 的 `context`（`Span.context` 仍按 C23 / B2F1 冻结面定义）。MUST 以「`context` 已接线、alias 已移除」为前提；MUST NOT 回退到 `configurable` 承载 `context`，MUST NOT 重新引入节点别名。

## 下游承接（B18F1 → 本 feature · 2026-11-21 · 只接线）

- **D-1（B18F1 → B19F1 · M3 · 生产接缝可消费 + 双绑定）**：B18F1 的 span 生产结果（开始 / 结束两个同 id 快照）MUST 被本 feature 原样消费；本 feature **MUST NOT** 重新实现 span 生产、MUST NOT 改 `Span` 的 11 字段。本 feature 的公开注入点 MUST 构造 `SpanProducer`（接收端 = 用户 `TraceSink`），并把**同一个 `SpanProducer`** 同时绑定 L2 `runtime._span_hook.bind_span_tracer` 与 L5 `observability._producer.bind_tracer`（双绑定）。B18F1 不代做公开注入。绑定 MUST 是 run-scoped（作用域结束即失效；同一作用域内所有 span 共享一个 `run_id`，FR-003 / T059）。
- **D-6（B18F1 → B19F1 / B20 · M3 · invoke 路径逐节点记录）**：`invoke()` 路径的逐节点输入状态 / 输出状态 / 错误 MUST 由本 feature（`TraceSink` / `current_span`）或 B20（trace 存储 / 查询）提供等价记录；**承接机制 MUST 在本 feature / B20 的 spec 写死**：本 feature MUST 通过 L2 既有节点接缝（或其扩展 hook）捕获 `(node, input_state, output_state, error)` 并转换为 `TraceSink` / record，或 B20 MUST 从 `PregelTask` / `SuperStepResult` 快照取等价记录；**错误载体 = 原样抛出的异常（+ `add_note`）**（节点名 / 耗时已由 B18F1 节点 span 承担）。
- 落点：`specs/b18f1-span-production/spec.md` 的 **D-1 / D-6** · plan **R-4 / R-7** · tasks **T057**。

> **2026-12-03 B1F1 载体对齐**：`RunConfig.run_id` 注解已对齐 `uuid.UUID | None`；运行时仍用字符串 `run_id`；本 feature 的 trace 行为不变。

## 下游承接（B11F1 → 本 feature · 2026-12-04 delta · 只接线）

- **D-9（B11F1 → B19F1 · M3 · `TraceRecord.fanout` fan-out 描述符）**：B11F1 delta 登记了 fan-out 任务的导出描述符。本 feature MUST **只增**一个可选字段 `fanout: Mapping[str, Any] | None = None`（**13 → 14** · 位置在既有 13 字段之后 · 缺省 `None`；标准任务 = `None` · I-EXPORT-1）；`to_jsonable()` **原样输出**；`_producer.py` 从 L2 payload 读取 `fanout` 传入 `TraceRecord`；fan-out 任务的 `input_state` 按 B11F1 **FR-030** 投影（运行期 `arg` 不变 · I-EXPORT-6）。**`Span` 11 字段不动**；节点 span `attributes` 仍空。**冻结面实测 / 追认归 B19F1**（F-15 / F-28 · B11F1 只登记 · 不发起第二次追认）。
- **落点**：`specs/b11f1-send-fanout/spec.md` §C（描述符）/ F-28 · 本 feature `contracts/trace-record-contract.md`（已登记 fanout）。
