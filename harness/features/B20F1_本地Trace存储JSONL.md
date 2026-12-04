# B20F1 · 本地 Trace 存储：JSONL 文件后端（零依赖）

> **本文件是 `/speckit.specify` 的提示词初稿。** 执行 `/speckit.specify` 时，
> 把下方「提示词正文」整段作为特性描述传入。
>
> | 项 | 值 |
> |---|---|
> | feature ID | `B20F1` |
> | 所属 功能块 | B20（本地 Trace 存储） |
> | 架构层 | L5 可观测层 |
> | 里程碑 | M3 可诊断（第 25 个） |
> | 前置依赖 | **B19F1** |
> | 规模 | 820 行（实现 420 / 测试 400）· 3 人日 |
> | 建议 short-name | `b20f1-local-trace-jsonl` |
> | MVP 必需（★） | 否（**三件套之「trace 时间线 / 详情」的第一段**） |

---

## 提示词正文

### 1. 目标

交付**本地 trace 存储**的第一段：一个**零依赖**的 **JSONL 文件后端**——把运行中产生的
span 落盘成一行一条的 JSON 记录。本 feature 的判定是：**trace 落盘，零出站**。

### 2. 背景与上下文

- **v1 可视化三件套**（宪法原则 IV / 立项书 §5.6）：① 图视图（mermaid，纯本地零出站）
  ② **trace 时间线 / 详情（本地存储）** ③ 状态快照 + checkpoint 历史 + 回放入口。
  本 feature 是第 ② 件的**存储底座**。
- **零依赖是硬约束**：基础安装**零**第三方依赖——因此后端 MUST 只用**标准库**
  （`json` + `os` / `pathlib`），**MUST NOT** 引入 SQLite 绑定等第三方依赖
  （SQLite 后端在 **B20F2**，用标准库 `sqlite3`——它属于标准库，不是第三方依赖）。
- **零出站**：本地存储不得触发任何网络行为。
- **形态待锁定**：`harness/demo/README.md` 列出「本地 trace 目录的**参数名**」是
  **未锁定的形态**，随 M3 各 feature 一同锁定。本 feature 正是锁定它的时点。
- ✅ **缺口 1 已关闭（D11 批准 2026-11-05）**：**「本地 trace 存储与查询」已增补为
  契约条目 C27**（请求 / 返回结构、JSON 可序列化，见 Q8 §3.4.1 / 立项书 §5.3.1）。

### 3. 用户场景

**P1 — 运行轨迹留在本机**
作为用户，我跑完一次图后，希望在**本地目录**里能看到这次运行的完整 span 记录，
以便事后排查（不依赖任何云服务、不需要账号）。

- **独立验收**：注入 trace 存储后运行一次，目录中生成 JSONL 文件且含 span 记录。

**P2 — 记录可被人与机器读取**
作为用户，我希望记录是**每行一条 JSON**（可直接 `jq` 过滤、可用文本编辑器查看）。

- **独立验收**：每行可被 `json.loads` 解析为 dict。

**P3 — 不启用时不留痕迹**
作为用户，我不启用 trace 存储时，希望**不产生任何文件**。

- **独立验收**：未启用时目标目录不存在 / 无新增文件。

### 4. 功能需求

- **FR-001**：系统 MUST 提供**本地 trace 存储后端**，默认实现为 **JSONL 文件后端**
  （零第三方依赖，只用标准库）。
- **FR-002**：每条 span 记录 MUST 序列化为**一行一个 JSON 对象**（JSONL），
  可被 `json.loads` 独立解析。
- **FR-003**：记录内容 MUST 至少包含：`Span` 的全部字段（`name` / `attributes` /
  `parent` / `start_time` / `end_time` / `context`）+ 关联键
  （`thread_id` / `run_id` / 节点名，⚠️ 关联键字段约定见 §7）。
- **FR-004**：存储 MUST **零出站**；MUST NOT 访问任何外部服务。
- **FR-005**：未启用存储时，MUST **不创建任何文件、不产生任何副作用**。
- **FR-006**：系统 MUST 提供**存储目录/路径的注入形态**（参数名 MUST 在本 feature
  锁定，见 §7 与 §10）。
- **FR-007**：写入失败（如目录不可写）时，MUST **不使运行失败**——可诊断能力不得
  阻断核心执行（宪法原则 IV：可视化层 MUST NOT 阻断执行）。失败 MUST 可被感知
  （如记录诊断信息或回调）。
- **FR-008**：系统 MUST NOT import `langchain` / `langchain-core`；MUST NOT 读环境变量。

### 5. 成功标准

- **SC-001**：启用后每次运行生成 JSONL 文件，**每行可被 `json.loads` 解析**。
- **SC-002**：记录中包含 span 的全部字段 + 关联键（逐字段断言）。
- **SC-003**：未启用时**零文件产生**（目录快照比对）。
- **SC-004**：写入路径不可写时，运行**仍然成功**（核心执行不被阻断）。
- **SC-005**：零出站（socket 监测夹具「框架出站 = 0」）。

### 6. 验收判据（= 立项书 §5.2 B20F1 小目标，逐条可判定）

> 小目标原文：trace 落盘，零出站

| # | 判据 | 判定方式 |
|---|---|---|
| A1 | trace 落盘 | 启用后目录中生成 JSONL，含 span 记录 |
| A2 | 零出站 | socket 夹具断言「框架出站 = 0」 |
| A3 | 每行可独立解析 + 含关联键 | 逐行 `json.loads` 成功；记录含 `thread_id` / `run_id` / 节点名 / `checkpoint_id`（C23 字段约定） |

### 7. 关键实体与契约

| 实体 | 语义 | 对应契约 |
|---|---|---|
| trace 记录 | span 的 JSONL 序列化 | **✅ C27**（缺口 1 已关闭，2026-11-05 · D11） |
| 关联键 | `thread_id` / `run_id` / 节点名 / `checkpoint_id` | **✅ C23 字段约定**（缺口 2 已关闭，同日） |

> ✅ **口径（已冻结 · D11 批准 2026-11-05）**：立项书 §5.8.3 的**缺口 1** 已关闭——
> **C27 = 本地 trace 存储与查询**已冻结：① 写入接收自有 `Span` 的序列化记录并落本地存储
> （**零出站**）；② 查询按 **`run_id` / `thread_id` / 时间范围 / 节点名**检索（**四者可组合**）；
> ③ **请求与返回结构 MUST JSON 可序列化**；④ 存储与查询同一协议、后端可替换；
> ⑤ 表结构 / 文件格式属**内部实现细节**（对外只暴露查询 API）。
> → **本 feature 的义务**：记录内容 MUST 含 `Span` 全部字段 + 关联键
> （`thread_id` / `run_id` / 节点名 / `checkpoint_id`），并逐字段对齐 C27。
> **注意**：本 feature 只负责**写入**（记录里必须带上 `run_id`，否则后续无法按运行检索）；
> **查询侧**（含 `run_id` 过滤器）属 B20F2。

### 8. 边界（本 feature 明确不做）

- 不实现 **查询 API** 与 **SQLite 后端**（属 B20F2）——本 feature 只写不读
  （可写一个最小「读回自己写的文件」的校验用于测试）。
- 不实现 OTLP 导出（属 B21F1）。
- 不实现前端 / UI（v2 / B26）。
- 不实现 trace 的**保留期 / 清理策略**（v1 不做；若纳入须写明默认行为）。
- 不实现评测 / 数据集（永不做）。

### 9. 红线与质量门禁

- **依赖门禁（阻断，红线）**：零第三方依赖（只用标准库）。
- **零出站 / 零环境变量**。
- **可视化不阻断执行**（宪法原则 IV）：写入失败 MUST NOT 使运行失败。
- **ARCH-1 / ARCH-3**：L5 只依赖 L1；跨层只经由协议 + 纯数据。
- **人工门禁**：`harness/verification/<feature>/manual-verification.md`。
- **证据门禁**：JSONL 记录结构的字段清单须与 §7 的契约状态一致标注。

### 10. 交付物与后续

- **交付物**：JSONL 文件后端（写入路径注入形态 + 记录结构）、记录结构说明、
  单元测试 + 人工验证记录。
- **形态锁定（本 feature 必办）**：锁定「本地 trace 目录/路径的注入形态与参数名」，
  并更新 `harness/demo/README.md` 的「待锁定形态」清单（该项从待锁定清单移除）。
- **后续解锁**：**B20F2**（Trace 查询 API + SQLite 后端）→ **B21F1**（OTLP 导出）。
- **风险提示**：写入失败「不阻断运行」的取舍要写清楚——静默吞掉错误会让用户以为
  trace 已记录。spec 阶段须决定**失败如何被感知**（诊断输出 / 回调 / 计数），
  并把它写成可判定条目。

---

## 依据

- 立项书 §5.2（B20F1 行）、§5.5（依赖策略）、§5.6（路线 B 与三件套）、
  §5.8.1（可视化 12 项之「Trace · 本地存储与检索」）、§5.8.3（缺口 1 / 2 / D11）、
  §9.2（验收脚本形态一并确定的约定）、§9.1（门禁）。
- 契约权威：`harness/reports/Q8-图运行时最小契约.md` §3.4。
- 验收脚本约定：`harness/demo/README.md`（M3 待锁定形态清单 + 「M3 可诊断性脚本暂缺」说明）。
- 宪法 `.specify/memory/constitution.md`：原则 IV（可诊断性 · 可视化不阻断执行）。

## 下游承接（B18F1 → 本 feature · 2026-11-21 · 只接线）

- **D-2（B18F1 → B20F1 · M3 · JSON 记录）**：B18F1 产出的 span 字段经 `dataclasses.asdict(span)` 后 100% 可被标准库 `json.dumps` 序列化；本 feature 的 JSONL 记录 MUST 原样包含 `run_id` / `thread_id` / `node` / `checkpoint_id`（C23），MUST NOT 要求 B18F1 重新定义 span 字段。
- **D-6（B18F1 → B19F1 / B20 · M3 · invoke 路径逐节点记录）**：B19F1 **已交付** `invoke()` + `stream()` 的逐节点 `TraceRecord`（`(node, input_state, output_state, error)` + 触发源 / 并发组 / 屏障组）；本 feature MUST 消费 B19F1 的 `record.to_jsonable()` 落 JSONL，MUST NOT 从 `PregelTask` / `SuperStepResult` 重新猜（`PregelTask` 无 input 字段）。**错误载体**：内存中为原异常对象；JSONL 视图为 `{"type", "message"}`（由 `to_jsonable()` 提供）。
- 落点：`specs/b18f1-span-production/spec.md` 的 **D-2 / D-6** · tasks **T057**。

## 下游承接（B19F1 → 本 feature · 2026-11-21 · 只接线）

- **D-1（B19F1 → B20F1 · M3 · `TraceRecord` 消费）**：B19F1 已交付 L5 `freegraph.observability.TraceRecord` 与 `to_jsonable()`。**承接机制** = 以 `span_id` 关联 Span ↔ record，并直接持久化 `to_jsonable()` 的 JSON 视图。本 feature MUST 原样消费该 JSON 视图，字段至少含 `span_id` / `task_id` / `run_id` / `thread_id` / `checkpoint_id` / `node` / `superstep` / `triggers` / `concurrency_group` / `barrier_groups` / `input_state` / `output_state` / `error`；MUST NOT 重新定义 / 改名字段。
- **D-2（B19F1 → B20F1 · M3 · 写入入口）**：写作入口 = 用户 sink 的可选鸭子类型方法 `on_trace_record(record)`（**不是** `TraceSink` 三方法协议成员）。本 feature 可实现一个 sink，在 `on_trace_record` 内调用 `record.to_jsonable()` 落 JSONL；MUST NOT 要求 B19F1 新增公开符号或改变 `TraceSink` 协议。
- **D-3（B19F1 → B20F1 · M3 · span / record 关系）**：`TraceRecord` 与 `Span` 通过 `span_id` 关联，**不是** `Span` 字段；本 feature 可同时落 B18F1 `Span` 与 B19F1 `TraceRecord`（文件布局 / `kind` 字段由本 feature 的 spec 锁定），MUST NOT 把 record 塞进 `Span.attributes` / `Span.context`。
- **D-4**：默认关闭；未注入 sink ⇒ 零文件 / 零目录；写入失败 MUST NOT 阻断图执行（原则 IV）。

## 下游承接（B16F1 → 本 feature · 2026-11-23 · 只接线）

- **D-05（B16F1 → B20F1 · M3 · 两套存储）**：checkpoint 与 trace 是两套存储；时间旅行 / `update_state` MUST NOT 写 trace 存储；重放产生的 trace 由既有 tracer 记录，与 checkpoint 历史互不影响。
- **落点**：`specs/b16f1-update-state-time-travel/spec.md` 的「下游承接」D-05。

> **2026-12-03 B1F1 载体对齐**：`RunConfig.run_id` 注解已对齐 `uuid.UUID | None`；运行时仍用字符串 `run_id`；JSONL 格式不变。

## 下游承接（B11F1 → 本 feature · 2026-12-04 delta · 只接线）

- **B11F1 → B20F1（fan-out JSONL · F-29）**：JSONL `kind="trace_record"` 行 **原样含 `fanout`**；「13 字段 / 13/13」计数改为 **14**（既有 13 个名字不改 · I-EXPORT-5）；`kind` 不改 · MUST NOT 改名 / 重定义 / 丢弃；不可序列化的 fan-out `input_state` 按 B11F1 **FR-030** best-effort 投影后落盘（字段名不变；标准任务 `input_state` 行为不变）。
- **落点**：`specs/b11f1-send-fanout/spec.md` §C.4 / F-29 · 本 feature `contracts/jsonl-record-contract.md`（已标注 fanout）。
