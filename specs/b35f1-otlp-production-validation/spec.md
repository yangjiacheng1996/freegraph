# Feature Specification: B35F1 · OTLP 生产验证与第三方对接

**Feature Branch**: `b35f1-otlp-production-validation`（**未创建分支** —— 本仓库无 `.specify/extensions.yml`、无 `before_specify` 钩子；既有 feature 同样在 `main` 上开发）

**Created**: 2026-12-11

**Status**: Draft

**Input**: User description: `harness/features/B35F1_OTLP生产验证与第三方对接.md`（提示词初稿 · commit `3e497c4`）—— 交付 **OTLP 导出的生产级验证与第三方对接收口**：源码内置接收端实跑 + 导出 span 正确性断言 + GAP-5（`freegraph.fanout.*` 5 必需键 + 可选 `producer_node`）OTLP 映射**实现** + Langfuse / Phoenix / OpenLIT 三后端生产级对接 + 失败隔离生产级验证 + 零出站 / 冻结面不变量复验。

> **治理定位**：本 feature = 发起者 v1.0「大圆满」定义②「运行时事件流数据可导出、能加载到第三方平台（例如 LangFuse）」的**收口载体**（COMPAT.md v1 圆满清单 §2 **B35F1 行** · 串行步 **15** · 设计决定 3「可视化三件事」/ 4「缺组件不 pip」）。行业定位参照：`harness/reports/图框架的行业定位.md` §2.1（L2 运行时可视化的「导出到第三方」支线）/ §2.2（上游 L2 = OSS 数据面 + LangSmith 商业 UI ⇒ freegraph 以 OTLP 开放标准替代商业绑定）/ §2.3（现状取证表）/ §4.2（RPA 增益）/ §6（定位结论）。
>
> **范围提醒**：本 feature 是**生产验证 + 映射落地**，不是重做 exporter —— `OtlpExporter` 公开形态（`endpoint` / `exporter=` / `insecure` / `headers` / `timeout` / `on_error`）、`[otlp]` extra 闭包（gRPC-only 声明）、默认关闭 / 零 env / 失败隔离 / 同步语义等全部由 **B21F1 spec「形态锁定裁定 §1–§7」锁定**（plan MUST NOT 再翻）；fan-out 字段名与语义**冻结于 B11F1 spec §C.4**（本 feature 只定义映射与载体 · MUST NOT 改写冻结面）。
>
> **MVP 必需（★ 不可砍）**：砍掉 = 对 COMPAT 设计决定 3 的静默弱化。后继：步 27 **B21F1 OTLP 验收落地**（依赖边 `B35F1 → B21F1（验收）`）+ **B25F1**（GAP-1…GAP-5 最终验收闭合 · GAP-5 销账）。
>
> ✅ **2026-12-17 兑现回填（T069 · 拆分而不删）**：步 27 **B21F1 OTLP 验收落地** 已交付——
> SC-016 Phoenix wire 级真跑 + SC-017 LangFuse 真实例证据 · 零 `src/` 改动 · 详见
> `specs/b21f1-otlp-export/spec.md` 增量节 + `harness/verification/B21F1/manual-verification.md` §6。

---

## Spec 阶段结论（基线核实 · 2026-12-11 取证 · MUST）

> 按执行提示「先读」清单逐项核实：COMPAT B35F1 行 ✅ · B11F1 spec §C.2–C.4 ✅ · B21F1 spec 形态锁定节 ✅ · `src/freegraph/observability/_otlp_mapping.py` 全文 ✅ · 行业定位报告 §2 ✅。以下为取证结论，是本 spec FR / SC 的事实基础。

### V-1 已确认缺口（与提示词前提一致）

- **GAP-5 的 OTLP 映射未实现**：`src/freegraph/observability/_otlp_mapping.py`（全文 178 行 · 只读 L1 `Span` 11 字段）与 `_otlp_exporter.py` / `_otlp_transport.py` **无任何 fan-out 映射代码**；`fanout` 一词在 `src/freegraph/observability/` 全目录 **0 命中**（2026-12-11 grep + 全文核实）。⇒ `freegraph.fanout.*` 映射是**未实现的工作**，归本 feature FR-003。

### V-2 新发现的基线偏差（提示词前提与当前代码不符 · ⚠️ 需发起者拍板）

提示词前提称「**B19F1（✅）** `TraceRecord.fanout: Mapping[str, Any] | None` 已交付」「**B20F1 / B20F2（✅）** fan-out 字段全链路已通（`fanout` 原样出现）」。**当前代码核实不支持该前提**：

| 取证点 | 契约口径（已登记） | 当前代码实况（2026-12-11 · `main` @ `7434105`） |
|---|---|---|
| `TraceRecord` 字段数 | **14**（含 `fanout: Mapping[str, Any] \| None`）· B19F1 spec 2026-12-04 delta 注记 + B11F1 I-EXPORT-5 + B20F1/B20F2 spec「按 14 重读」注记 + B21F1 spec「不破的冻结面」清单 | `src/freegraph/observability/_record.py:82-97` 实为 **13 字段 · 无 `fanout`** |
| `_producer.py` 读取 payload | B11F1 T104：「`_producer.py` 从 payload 读取 `fanout` 传入 `TraceRecord`」 | `src/freegraph/observability/_producer.py:210-228` `on_trace_record` **不读** `payload["fanout"]`（逐键构造 13 字段） |
| `to_jsonable()` | `fanout` 原样输出（B19F1 delta） | `_record.py:100-124` 输出 **13 键 · 无 `fanout`** |
| JSONL / SQLite 行 | `kind="trace_record"` 行原样含 `fanout`（B20F1/B20F2 spec） | `_payloads.py:45-47` `record_to_dict` = `{"kind": …, **record.to_jsonable()}` ⇒ **无 `fanout` 键**；store 侧（`_file_store.py:102-111` / `_sqlite_store.py:143`）消费 `TraceRecord` 对象 ⇒ **断点在 L5** |
| git 证据 | —— | `_record.py` / `_producer.py` 各仅 1 次提交（B19F1 原始交付 `a2b4454` · 2026-11-21 · **早于** 2026-12-04 契约 delta 登记）；仓库中**不存在**「B19F1 后续增量」提交 |

**定性**：契约面（B19F1 spec delta · B11F1 T104「代码实现与 B19F1 测试归 B19F1 后续任务」· B20F1/B20F2 spec 重读注记）已登记但**从未落地** `TraceRecord` 13→14 增量；B19F1 已收官、后续任务未排期。⇒ fan-out 数据链路当前在 **L2→L5 边界断裂**：L2 已产生（V-3）、L5 丢弃、本地存储与 OTLP 均拿不到。

**影响**：GAP-5（FR-003）在 OTLP 侧**没有数据来源**，除非该链路先闭合；且涉及范围与归属变更 ⇒ ✅ **2026-12-11 发起者拍板（Q1 = A）：本 feature 作为前置增量承接**（见 FR-000 / Clarifications）。

### V-3 链路数据源侧已就绪（L2 侧已交付 · 无需返工）

- `src/freegraph/runtime/_span_hook.py`：`TaskTraceMeta.fanout: Mapping[str, Any] | None = None`（:66）+ `build_trace_payload` 产出 payload **恒含** `"fanout"` 键（:82 注释「键恒在」· :100 赋值；B11F1 FR-029 · 2026-12-04 delta · 已交付）。
- ⇒ L5 补齐（若拍板归本 feature）只是 `_record.py` / `_producer.py` 上「**读取 + 携带 + 输出**」的小增量：字段位置（既有 13 字段之后）/ 缺省（`None`）/ 投影口径（fan-out `input_state` 按 B11F1 FR-030 · L2 侧已实现 · L5 原样消费）**全部已冻结**，不涉及 L2 / L3 / L4 改动。

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 接进 LangFuse 看我的图（含 fan-out 5 字段） (Priority: P1)

作为用户，我把 freegraph 图跑在本地，用 OTLP 把运行时数据导出到 **LangFuse**（或本地 stub 接收端模拟其摄取口径），从而在第三方平台里看到每次 run 的 span 树、节点属性、**fan-out 任务的 5 个字段**（谁发的 / 发到哪 / 第几个 / 超时策略 / 参数投影），与团队共享观测。这是 v1 大圆满定义②的正主场景。

**Why this priority**: 定义②的唯一落地载体；COMPAT B35F1 行的主体（stub 实跑 + span 正确 + GAP-5 映射 + 三后端对接）；砍掉即 MVP 不圆满。

**Independent Test**: 起源码内置接收端（形态已拍板 = gRPC stub 主力 + 进程内 stub 补充 · FR-001），真实跑含 fan-out 的图并导出，断言实收数据的必带四项导出对应物、semconv 命名、父子序列与 fan-out span 上 5 必需键可见率——不依赖任何真实后端 / 真实账号。

**Acceptance Scenarios**:

1. **Given** 源码内置 OTLP 接收端已启动、`OtlpExporter` 经 `compile(tracer=...)` 显式注入，**When** 含 fan-out 的图（1 生产者 · N 个 `Send`）真实跑完，**Then** 接收端实收 span，且 `freegraph.fanout.*` **5 必需键**（`producer_task_id` / `target` / `send_index` / `timeout`（JSON 字符串）/ `arg`（JSON 字符串））可见率 == 100%。
2. **Given** 同一次 run 的实收 span 与本地 trace 记录 / `stream` 事件，**When** 对照名称 / kind / 时间结构 / 父子关系 / 节点序列，**Then** 逐项一致（差异 == 0）；必带四项的导出对应物按 FR-002 ② 判定。
3. **Given** 描述符未带 `producer_node`，**When** 导出完成，**Then** OTLP 侧**省略**该属性（伪造次数 == 0 · 负向断言）。
4. **Given** 按三后端（Langfuse / Phoenix / OpenLIT）各自 OTLP 摄取口径配置的 stub，**When** 各实收 ≥ 1 例，**Then** 5 必需键按该后端口径可见 / 可查询；另有「第四方」通用 stub 兼容例 ≥ 1（FR-004 / SC-003）。

---

### User Story 2 - 不导出时零负担、零出站（不变量守卫） (Priority: P1)

作为不用 OTel 的用户，我希望**完全不受影响**：不装 extra、不出站、不报错、不读 env。「数据可导出」**不等于**「默认出站」。

**Why this priority**: 零出站是宪法原则 I / IV 与 G28 断网门禁守卫的红线；B21F1 A4 判据必须在生产验证语境下复验；此故事不依赖 GAP-5 工作，可独立交付价值。

**Independent Test**: 未装 `[otlp]` / 未传端点时跑图，断言 import / 出站 / 行为三面零变化；再设置 `OTEL_*` / `LANGSMITH_*` 环境变量复验零影响。

**Acceptance Scenarios**:

1. **Given** 未安装 `[otlp]` 且未传 `tracer` / 端点，**When** 图运行，**Then** 出站次数 == 0 · OTel import 副作用 == 0 · 行为差异 == 0（G28 绿 · B21F1 A4 复验）。
2. **Given** 环境中设置 `OTEL_EXPORTER_OTLP_ENDPOINT` 等任意 OTel / LangSmith 变量，**When** 图运行，**Then** 导出行为不变（零 env · MUST NOT 推断端点）。

---

### User Story 3 - 后端挂了图照常跑（失败隔离 · 生产级） (Priority: P2)

作为用户，LangFuse / 本地 collector 宕机或超时，我的图**必须**照常跑完；失败只被记录，不泄漏到我的调用面。

**Why this priority**: B21F1 已有失败隔离判据（A4 · 25 项 PASS 之一部），本 feature 做 **wire 级 / 实跑级**四形态复验；属生产验证的必要组成但可基于既有 exporter 独立测试。

**Independent Test**: 对既有 `OtlpExporter` 注入四形态故障（端点不可达 / 超时（连接或读取 · `timeout=` 注入）/ 半程拒绝 / 导出中途异常 · 与 FR-005 分组一致），跑图断言终态与无故障基线一致。

**Acceptance Scenarios**:

1. **Given** 端点不可达 / 超时（连接或读取 · `timeout=` 注入）/ 半程拒绝 / 导出中途异常（四形态 · 与 SC-004 分组一致），**When** 图运行，**Then** 运行成功率 == 100% · 终态与无故障基线差异 == 0 · 无异常泄漏到用户面。
2. **Given** 上述任一失败，**When** 检查诊断面，**Then** 失败仅被记录（`on_error` 钩子 / `export_errors` 计数 / `last_error` / 日志 · B21F1 四路诊断面）；`BaseException` 不被吞（B21F1 锁定）。

---

### User Story 4 - 第三方开发者接自己的后端（「可被调用」的生态面） (Priority: P2)

作为基于 freegraph 开发 IDE / RPA 工具的第三方开发者，我希望导出走**标准 OTLP**，从而我的后端（任何 OTel 兼容系统）都能收到 freegraph 的数据——不依赖三后端的私有口径。

**Why this priority**: 定义②「可被调用」的生态面；以第四方 stub 验证摄取兼容性，防止导出面被三后端口径绑架；文档面向自研后端开发者。

**Independent Test**: 以非三后端口径的通用 stub 实收并断言属性键冻结清单（`freegraph.fanout.*` 5+1 键 + B18F1 semconv 面）全部按文档所述可见。

**Acceptance Scenarios**:

1. **Given** 「第四方」通用 stub（纯 OTLP 标准口径 · 非三后端口径），**When** 实收导出数据，**Then** wire / SDK 对象口径与对接文档的属性键冻结清单一致（文档化 · FR-008）。
2. **Given** 三个生产级示例脚本（`harness/examples/B21F1/{langfuse,phoenix,openlit}.py` 升级），**When** 查看 `--help` / 干跑，**Then** 不要求安装用户侧依赖；真实导出才惰性导入用户侧 HTTP exporter（缺包打印安装提示并以非零退出码结束 · 沿用 B21F1 示例纪律）；端点 / 认证从 CLI 读 · 不读 env。

---

### Edge Cases

- **`timeout = null`**：OTLP 侧 `.timeout` 属性为 JSON 字符串 `"null"`（**键恒在** · B11F1 I-EXPORT-2 · MUST NOT 用缺键表示未提供）。
- **`arg` 不可 JSON 序列化 / 循环引用 / 深度 > 32**：按 B11F1 §C.2 best-effort 投影（`repr` 兜底 · 再兜底 `<类型名>`）⇒ JSON 字符串；**MUST NOT** 因导出失败中断任务 / 运行；运行期 `arg` 原对象不变。
- **标准触发任务（非 fan-out）**：OTLP 侧**不出现任何** `freegraph.fanout.*` 属性（描述符 = `None` · I-EXPORT-1）。
- **`producer_task_id == "__start__"`**（START 条件边）：逐字映射（冻结语义）；内部键 `_START_FANOUT_ID = -1` MUST NOT 出现。
- **B18F1 节点 span 空属性口径**：节点 span 本体**不得**被追加 `freegraph.*` 私有属性；fan-out 载体已拍板 = **专用 fan-out span**（节点 span 零改动 · 该口径最干净保全 · 负向断言）。
- **`checkpoint_id`（必带四项之一）**：v1 **不导出**（B21F1 锁定 · 2026-12-11 拍板确认）——负向断言 wire 上不出现 `checkpoint_id` 类私有属性；四项在 Span 层由 B18F1 DF4 保证恒在，wire 侧断言「导出对应物」（`run_id` / `thread_id` / `node` 三项）。
- **`[otlp]` extra 缺席**：构造 `OtlpExporter(endpoint=...)` 时抛**明确 `ImportError`**（含安装提示）；MUST NOT 静默降级、MUST NOT 在图运行中才报错（B21F1 锁定）；验证用例以 extra 可用性为条件 **skip**（缺席即 skip 纪律 · 不把 extra 变必需）。
- **导出部分失败**：某 span 导出失败、后续 span 成功 ⇒ 逐 span 隔离 · 不重试同一 span（v1 · B21F1 锁定）· `export_errors` 计数准确。
- **`stream(mode="tasks")` 事件流**：**不内联**描述符（B11F1 §C.4 边界）；完整重建 = `PregelTask.id`/`path` **join** `TraceRecord.task_id` 的 `fanout`——本 feature MUST NOT 打破，也 MUST NOT 借验证之名内联。
- **同一 `run_id` 重跑 / 多 run 并存**：`trace_id` 稳定派生（同 `run_id` ⇒ 同 `trace_id` · B21F1 锁定映射），stub 实收不串号。

## Upstream Parity *(mandatory — 宪法原则 XI「上游优先」)*

**Upstream version**: `langgraph` **1.2.11** · `langchain-core` **1.9.1** · `langsmith` **0.16.8** · OTel Python **1.46.1**（取证于 2026-12-11 · 本仓库 `.venv` 实际安装版本；`langgraph` 与 B21F1 时代钉住版本一致；`langchain-core` / `langsmith` 相对 B21F1 时代的 1.7.6 / 0.14.17 **已漂移** ⇒ 按原则 XI「换版本 MUST 重新核实全部锚点」，本表引用 B21F1 时代上游行号锚点处**只沿用结论、不重新取证**（本 feature 不新增上游行为断言 · 见下），锚点重核归下一个触碰该条的轮次）

> **口径说明**：上游 `langgraph` 内核**无 OTLP 对应物**（沿用 B21F1 P-01 取证：其可观测出口 = LangSmith 专有 SaaS · 需账号）。LangSmith 侧存在 **OTel 摄取**文档索引（`harness/docs/_official/_llms/_llms/agent-development-lifecycle/monitor.txt:49` 「Trace with OpenTelemetry」· `LANGSMITH_OTEL_ENABLED` + OTEL fanout via Collector——这是 **LangSmith 产品的摄取口径**，不是 langgraph 内核能力，不改变「内核无 exporter」的事实）。fan-out 描述符上游无对应物（上游 PUSH 任务路径体系结构不同 · 沿用 B11F1 D.3 审计 ⇒ 数据面 `producer_task_id` + `send_index` 与上游 `parent task path` + `idx` **可一一对应**）。⇒ 本 feature 主体落在原则 XI 的**必须自研区 ③（上游没有的能力）+ ①（零账号 / 零主动出站 / 零依赖）**；**功能对标基准** = LangSmith 能力面（`harness/reports/Q1-LangSmith的功能全景与卖点.md`：trace 可见性 / 每步 prompt·工具·结果·token·延迟 / 从任意步重跑的观测侧）+ **OTel GenAI semconv** + 三后端 OTLP 摄取口径（公开文档 · as-of 2026-11-24 · B21F1 README）。`harness/docs/` 镜像无 OTLP / 三后端摄取内容 ⇒ 按执行提示②改引 OTel / 三后端公开文档 + as-of 日期（「永远跟踪」条款：口径演进时按原则 XI 重核）。

| # | 语义点 | 上游实现（版本 + 锚点） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| **P-01** | OTLP 导出的生产验证 | 内核无 exporter（沿用 B21F1 P-01 · LangSmith SaaS · 需账号） | 源码内置接收端实跑 + span 正确性断言 + 三后端 / 第四方摄取验证 | **DIFF**（自研区 ③） | 宪法原则 IV；上游对应物是私有 SaaS |
| **P-02** | fan-out 数据的 OTLP 导出（GAP-5） | 无对应物（PUSH 路径体系结构不同 · B11F1 D.3 · 数据面可一一对应） | `freegraph.fanout.*` 5 必需键 + 可选 `producer_node` 映射（字段名冻结于 B11F1 §C.4 · 载体 = 专用 fan-out span · 2026-12-11 拍板） | **DIFF**（自研区 ③） | B11F1 §C.4 明授权「B35F1 定义映射」 |
| **P-03** | 默认关闭 / 零 env / 零出站 | 沿用 B21F1 P-02（上游 `LANGSMITH_*` 可影响开关 = 反面教材；1.7.6 时代锚点 · 本轮不重取证） | 仅显式端点激活；不读任何 env；无默认端点 | **SAME**（默认关闭）· **STRICTER**（零 env） | 宪法原则 I / IV；G28 |
| **P-04** | 失败隔离 | 沿用 B21F1 P-03（handler 异常被捕获 · `langchain_core/callbacks/manager.py:351-354` · 1.7.6 时代锚点） | 四形态实跑复验；失败仅记录；`BaseException` 不吞 | **SAME**（隔离语义）· **STRICTER**（形态覆盖 + wire 级） | 宪法原则 IV |
| **P-05** | 依赖闭包 | 沿用 B21F1 P-07（上游闭包含 `langsmith` / `certifi` 等） | 本 feature **零新增依赖声明**；`dependencies == []` 不变 | **STRICTER** | 宪法原则 IX；提示词红线 §9 |
| **P-06** | 第三方后端对接口径 | LangSmith 专有 SaaS（账号 + 云端 UI）；其 OTel 摄取为 LangSmith 侧文档口径（`monitor.txt:49`） | OTLP 开放标准 + 用户自接三后端（不内嵌 / 不 pip）+ 用户侧 HTTP exporter 以 `exporter=` 接入 | **DIFF**（自研区 ③） | 宪法原则 IV「MUST NOT 内嵌 Phoenix」；原则 I |

### 差分场景组 *(mandatory)*

> 编号段 **D-3501…D-3508**（B35F1 feature 编号段 · 避开既有 D-1xx…D-6xx 编号段）。

| # | 场景 | 断言（节点序列 / 最终状态 / 失败与否） | 判词 |
|---|---|---|---|
| **D-3501** | stub 接收端实跑 span 正确性 | freegraph：实收 span 的名称 / kind / 时间 / 必带四项对应物 / 父子序列逐项正确（差异 == 0）；上游：无对应物（能力说明 · 不实测） | DIFF（P-01） |
| **D-3502** | fan-out 5 必需键可见 | freegraph：实收**专用 fan-out span** 属性中 5 必需键可见率 100%；上游：无描述符对应物 | DIFF（P-02） |
| **D-3503** | `producer_node` 省略纪律 | freegraph：未带 ⇒ 省略 · 伪造次数 == 0（负向断言） | DIFF（自研区 · 冻结契约纪律） |
| **D-3504** | 默认关闭复验 | 两侧不启用时都正常完成；freegraph 额外断言 OTel import == 0 / 出站 == 0（沿用 D-602） | SAME · STRICTER |
| **D-3505** | env 无影响 | freegraph：设置 `OTEL_*` / `LANGSMITH_*` 不改变导出行为 | STRICTER（P-03） |
| **D-3506** | 失败隔离四形态 | freegraph：不可达 / 超时 / 半程拒绝 / 中途异常下运行成功率 100% · 终态差异 == 0；上游：handler 异常捕获（沿用结论） | SAME · STRICTER（P-04） |
| **D-3507** | 依赖闭包零变化 | freegraph：基础闭包空集 + `[otlp]` 声明 diff == 0 + `THIRD_PARTY_NOTICES` 不变 | STRICTER（P-05） |
| **D-3508** | 三后端 / 第四方摄取兼容 | freegraph：各后端口径 ≥ 1 例实收 + 第四方 stub ≥ 1 例；上游：无对应物 | DIFF（P-06） |

⇒ **证据口径**：D-3501 / D-3502 / D-3508 的上游侧是**能力说明**（无 OTLP 对应物 · 不需实测）；差分用例只对 freegraph 侧做可执行断言（沿用 B21F1 §3 口径）。本 feature **不新增上游行为断言**；P-03 / P-04 的上游结论沿用 B21F1 实测基线（E-1 / E-3 · 2026-11-21）。

⇒ **落点**：`tests/differential/test_b35f1_otlp_parity.py` ⇒ **CI 的 Linux 全量档真跑**（上游缺席即 skip · 沿用 B5F2 的「缺席即 skip」纪律）。测试 / 差分文件前缀 `test_b35f1_*`。

### 偏离登记 *(仅限三类 · 其余一律照抄)*

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| **X-35-1** | 自研区 ③（上游没有的能力） | OTLP 生产验证 / fan-out OTLP 导出 / 第三方对接口径上游均无对应物（P-01 / P-02 / P-06） | 宪法原则 IV；B11F1 §C.4 owner 授权 | 本 feature |
| **X-35-2** | 自研区 ①（更严：零账号 / 零出站 / 零依赖） | 零 env / 零默认端点 / 依赖零新增（P-03 / P-05） | 宪法原则 I / IX；G28 | 本 feature |
| **X-35-3** | 自研区 ③（沿用 B21F1 登记 X-1…X-5） | OTLP 导出本体（exporter / 映射 / 失败隔离）即自研集成 | 沿用 B21F1 偏离登记 · 本 feature 不新开设、不改写 | B21F1 |

### 破冻结面的回溯修订清单 *(若有)*

**预期为无**：本 feature 不改写任何已冻结面。FR-000 已拍板 = A（本 feature 承接 L5 补齐）——该动作是**已登记契约增量的实现**（B19F1 spec 2026-12-04 delta · 13→14 · 契约面**已是** 14 字段口径），**不构成破冻结面**；归属变更（原登记「代码实现归 B19F1 后续任务」）与追认文字 MUST 落 `harness/verification/B35F1/manual-verification.md`（五段式 · 发起者确认 · 2026-12-11 已拍板 · 见 Clarifications）。若核实发现任何「必须破冻结面才能交付」的情形 ⇒ **停下登记**（宪法 XII 三条），MUST NOT 静默改写。

## Requirements *(mandatory)*

### Functional Requirements

- **FR-000（前置 · fan-out 数据链路 L5 补齐 · ✅ 已拍板 = A · 本 feature 承接）**: 系统 MUST 保证 fan-out 规范描述符经**已登记链路**（L2 `build_trace_payload` → L5 载体 → OTLP 映射）到达导出层。现状取证（V-2）：L2 侧已交付、L5 侧未实现（`TraceRecord` 13 字段无 `fanout` · `_producer.py` 丢弃 · JSONL / SQLite 行无该键），契约面已登记 13→14 增量（B19F1 spec 2026-12-04 delta · B11F1 T104「代码实现与 B19F1 测试归 B19F1 后续任务」）但从未排期落地。**2026-12-11 发起者拍板（Q1 = A）**：本 feature 作为**前置增量**承接 L5 `TraceRecord.fanout`（13→14）字段实现（契约已登记 · 最小自洽范围；归属变更与追认文字落 `harness/verification/B35F1/manual-verification.md`）。
  - 本 feature 验收（A5 / SC-002）以「链路通」为**前置条件**：JSONL / 查询结果的 `fanout` 原样出现（fan-out 任务 = 描述符原样 · 标准任务 = `None` / 缺省按 B19F1 口径）。
  - 补齐内容（契约已冻结 · 不得再议）：字段位置在既有 13 字段之后 · 缺省 `None` · `to_jsonable()` 原样输出 · `_producer.py` 从 payload 读取 · fan-out `input_state` 按 B11F1 FR-030 投影（L2 侧已实现 · L5 原样消费）· `TraceRecord` 冻结面 14 字段口径不变。

- **FR-001（stub 接收端 · 源码内置 · 缺组件不 pip · ✅ 形态已拍板 2026-12-11）**: 系统 MUST 提供**源码内置**的 OTLP 接收端用于验证——真实跑图 → 接收端实收 span → 断言正确性。**形态已拍板（clarify 轮）= gRPC stub 主力 + 进程内 stub 补充**：① **gRPC stub 主力**——复用 B21F1 测试已有的最小接收端模式（`[otlp]` 闭包内 `opentelemetry-proto` servicer · 见 `tests/observability/test_b21f1_transport.py` 先例），对 `endpoint=` 模式的**真实 OTLP wire**（protobuf 解码后断言）实收，并承载故障注入四形态（FR-005）；② **进程内 stub 补充**——假用户 exporter（`.export()` 记录式 · B21F1 `RecordingSpanExporter` 先例），覆盖 `exporter=` 模式数据契约（交给用户的 `ReadableSpan` 正确性 · 含 fan-out 场景）；③ **三后端摄取口径 = 接收端上的数据级断言剖面**（按各后端文档化摄取要求断言 · FR-004）。**不采用 wire-HTTP stub**（freegraph 无 HTTP wire 产品代码 · 验证对象将是用户侧 exporter）；**不内置开源软件**（HTTP exporter 闭包含 certifi 违白名单红线 · Collector 为 Go 产品）。验证代码只落 `tests/` / `harness/`，不入发行包；MUST NOT pip 安装任何后端 SDK / collector 产品；基础安装 `dependencies == []` 与 `[otlp]` 声明**零变化**（依赖声明 diff == 0 · SC-006）；`[otlp]` extra 缺席即 skip（不把 extra 变必需）。

- **FR-002（导出 span 正确性断言）**: 实收 span MUST 通过五项断言：① 名称 / kind / 时间结构（kind 规则沿用 B21F1 锁定：`gen_ai.operation.name` ∈ {`chat`, `execute_tool`} ⇒ `CLIENT` · 否则 `INTERNAL`；时间为纳秒精度 · 不截断）；② **必带四项的导出对应物**（B18F1 DF4 · `thread_id` / `run_id` / `node` / `checkpoint_id` · **2026-12-11 拍板确认口径**）：`run_id` ⇒ `trace_id` 稳定派生（同 `run_id` ⇒ 同 `trace_id`）· `thread_id` ⇒ `gen_ai.conversation.id`（仅 `str` 且无同名键时派生 · B21F1 锁定规则）· `node` ⇒ 节点 span 的 `name` 即节点名；`checkpoint_id` ⇒ **维持 B21F1 锁定 · v1 不导出**（负向守卫：wire 上不出现；四项在 Span 层由 B18F1 DF4 保证恒在；未来若需导出走 B21F1 §3 预留通道单独登记，不在本 feature 范围）；③ OTel GenAI semconv 属性命名核对（B18F1 口径：`gen_ai.*` 与 `error.type` 原样保留 · 不增删不改名）；④ 父子关系 / 节点序列与实际执行一致（对照 `stream` 事件或本地 trace 记录 · 差异 == 0）；⑤ **B18F1 节点 span 空属性口径不被改写**（负向断言：节点 span 本体无 `freegraph.*` 私有属性）。

- **FR-003（GAP-5 fan-out OTLP 映射 · 实现 + 验证）**: 系统 MUST 实现 `freegraph.fanout.*` 的 OTLP 映射并验证通过：**5 必需键**（`freegraph.fanout.producer_task_id` / `.target` / `.send_index` / `.timeout`（JSON 字符串）/ `.arg`（JSON 字符串））+ 可选 `producer_node`（`freegraph.fanout.producer_node`）。字段名与语义**已冻结**（B11F1 §C.4 · MUST NOT 改名 / 增删必需键）；`timeout` / `arg` 的 JSON 字符串口径 = B11F1 §C.2/C.3 冻结（best-effort 投影 · 深度 32 · 异常兜底 · `timeout` 键恒在 · `null` ⇒ `"null"`）；`producer_node` 未带 ⇒ OTLP 侧 **MUST 省略该属性 · MUST NOT 伪造**；标准任务 ⇒ **不出现任何** `freegraph.fanout.*` 属性。**载体已拍板（2026-12-11 发起者 · clarify 轮）= 专用 fan-out span**：每个 fan-out 任务导出一个独立 span，父 = 该任务节点 span，5+1 键为该 span 的属性；节点 span 本体零改动（B18F1 空属性口径最干净保全）；fan-out span 的时间经 `TraceRecord.span_id` 与节点 span join 获得（`TraceRecord` 无时间戳字段 · join 实现归 plan）。配套具名扩展：该映射要求 `OtlpExporter` 消费 `TraceRecord`——实现可选 `on_trace_record` 钩子（`SpanProducer` 已有鸭子扩展点 `_wants_trace_records` · B11F1 §C.4 明授权 B35F1 定义 OTLP 映射）；此为 B21F1「TraceSink 三方法」面的具名扩展 · MUST 登记 + 追认（拆分而不删 · 落 manual-verification）。映射失败 MUST NOT 中断图执行（B11F1 零副作用口径）。

- **FR-004（三后端生产级对接 · Langfuse / Phoenix / OpenLIT）**: 系统 MUST 将现有 `harness/examples/B21F1/{langfuse,phoenix,openlit}.py` 最小示例升级为**生产级**：真实端点形态（OTLP endpoint / 凭证占位 / `exporter=` 接入方式）+ 摄取口径说明（公开文档锚点 + as-of 日期 + 漂移重核条款）+ **摄取验证**（形态已拍板 2026-12-11：接收端的**数据级断言剖面**按各后端文档化 OTLP 摄取要求实收并断言 5 必需键可见 / 可查询 · **各 ≥ 1 例**——Phoenix 剖面走 `endpoint=` gRPC 真 wire；Langfuse / OpenLIT 为 HTTP 后端（Langfuse 仅 OTLP/HTTP · 不支持 gRPC · as-of 2026-12-11），其 `exporter=` 路径的 freegraph 侧数据契约由进程内 stub 覆盖，HTTP 端到端证据留给可选人工冒烟）；另有「第四方」通用剖面（非三后端口径 · 纯 OTLP 标准）兼容例 **≥ 1**。MUST NOT 内嵌 Phoenix（Elastic-2.0 · 只连不嵌）；MUST NOT pip 后端 SDK；真实后端冒烟 = **可选人工证据**（本地起服务 · 不入 CI · 参照 B21F1 A5 先例；若做，manual-verification 记端点 / 次数 / 零出站归因）。三示例保持**并列 · 无默认推荐**；端点 / 认证从 CLI 读 · 不读 env · 不内置默认端点（沿用 B21F1 示例共同约束）。

- **FR-005（失败隔离 · 生产级实跑验证）**: 四形态——端点不可达 / 超时（连接超时或读取超时 · `timeout=` 注入）/ 半程拒绝 / 导出中途异常（与 SC-004 分组一致）——下，图 MUST 照常跑完：运行成功率 == 100% · 终态与无故障基线差异 == 0 · 失败仅被记录（`on_error` / `export_errors` / `last_error` / 日志 · B21F1 四路诊断面）· 无异常泄漏到用户面 · `BaseException` 不被吞（B21F1 锁定）。故障注入由已拍板的 **gRPC stub 接收端**承载（FR-001 · 注入形态细节归 plan）。B21F1 A4 判据在实跑级复验。

- **FR-006（零出站 / 零 env 不变量复验）**: 默认关闭不变量 MUST 保持：未装 `[otlp]` / 未传端点 ⇒ 出站次数 == 0 · OTel import 副作用 == 0 · 行为差异 == 0；G28 断网门禁全绿；MUST NOT 新增任何默认端点 / env 读取（`OTEL_*` / `LANGSMITH_*` 设置不改变行为）。

- **FR-007（冻结面负向守卫）**: 以下冻结面 MUST 全部不变（逐项负向断言 · 先行于实现落地）：B8F2 信封（values 档四键 / 其余六档三键 · v2 统一信封）与 `PregelTask` **七字段**；`TraceRecord` 字段面（契约口径 **14 字段含 `fanout`** · 当前代码 13 字段——基线见 V-2 · FR-000（= A）的实现对象）与 `kind="trace_record"` 不改名；JSONL 行结构 / SQLite schema / 查询语义（B20F2）；B18F1 节点 span 空属性口径与 `Span` **11 字段**；`OtlpExporter` 公开形态（B21F1 锁定 · 范围 = 构造签名 / 诊断只读 / 无生命周期 API；`on_trace_record` 为 FR-003 具名扩展 · 已登记追认）；`stream(mode="tasks")` **不内联**描述符（B11F1 §C.4 边界）。

- **FR-008（文档与验收登记）**: 系统 MUST 交付：① 对接文档（三后端 + **第四方 OTel 后端通用口径** + fan-out 5+1 键字段清单 + 已知失效风险 · 沿用 B21F1 A3 口径与 as-of 标注）；② `harness/verification/B35F1/`（`acceptance.py` + `manual-verification.md` 五段式 + fake 轮 stub 实跑转录）；③ COMPAT B35F1 行 / 串行步 15 销账注记（**拆分而不删** · B21F1 / B11F1 / B18F1 既有判据与文档原文保留 + 增量注记）。

### 预登记决策点（clarify / plan 轮候选 · 执行提示③）

| # | 决策点 | 候选 | 现行口径 / 委托 |
|---|---|---|---|
| **Q1** | **L5 fan-out 链路补齐归属**（FR-000 · V-2 基线偏差） | A 本 feature 承接 / B 独立增量 / C 其它 | ✅ **已拍板（2026-12-11 发起者 · Q1 = A）**：本 feature 作为前置增量承接 · 追认落 manual-verification（见 Clarifications） |
| **Q2** | stub 形态（FR-001） | a 进程内 / b wire-HTTP / c gRPC | ✅ **已拍板（2026-12-11 发起者 · clarify 轮 · 经讨论）**：gRPC stub 主力（复用 B21F1 servicer 模式 · 真 wire）+ 进程内 stub 补充（`exporter=` 契约）+ 三后端数据级断言剖面；wire-HTTP 不采用（验的是用户代码）· 缺席即 skip（见 Clarifications） |
| **Q3** | fan-out OTLP 载体（FR-003） | 专用 fan-out span / OTel event | ✅ **已拍板（2026-12-11 发起者 · clarify 轮）**：专用 fan-out span（Langfuse 无 span-event 摄取面 · 取证与配套口径见 Clarifications） |
| **Q4** | 真实后端冒烟 | 纳入 / 不纳入人工证据 | **默认 = 可选人工证据**（不入 CI · 沿用 B21F1 A5 / X-4 先例；不纳入时 manual-verification 写明原因与替代证据） |

### FR ↔ 验收 / SC 映射

| FR | 验收判据 | SC |
|---|---|---|
| FR-000 | A5 前置 | SC-000 / SC-002 |
| FR-001 | A1 | SC-001 |
| FR-002 | A2 | SC-001 |
| FR-003 | A5 | SC-002 |
| FR-004 | A3 | SC-003 |
| FR-005 | A4 | SC-004 |
| FR-006 | A6 | SC-005 |
| FR-007 | A6 | SC-006 |
| FR-008 | A1–A6 登记 | SC-007 |

### Key Entities *(include if feature involves data)*

- **fan-out 规范描述符**（B11F1 §C.1 冻结）：6 键——5 必需（`producer_task_id` / `target` / `send_index` / `timeout` / `arg`）+ 可选 `producer_node`；不变量 I-EXPORT-1…6（每任务恰 1 条 · `timeout` 键恒在 · 关联公式 · `arg` best-effort 投影）。
- **`TraceRecord.fanout`**（L5 载体 · L5 `_record.py`）：契约口径 `Mapping[str, Any] | None`（标准任务 `None`）；**当前代码未实现**（V-2）⇒ FR-000 拍板后落地。
- **`Span`**（B18F1 冻结 · L1 `contracts/trace.py`）：11 字段 · 必带四项 `thread_id` / `run_id` / `node` / `checkpoint_id` · `gen_ai.*` semconv 命名 · 节点 span 空属性口径。
- **`OtlpExporter`**（B21F1 形态锁定 · L5 公开符号）：`endpoint=` / `exporter=` 双模式恰传其一 · 默认关闭 / 零 env / 失败隔离 / 同步语义 / 四路诊断面全部锁定 · 本 feature **不改其既有形态**；唯一具名扩展 = 可选 `on_trace_record` 钩子（FR-003 · 登记 + 追认）。
- **fan-out span**（载体已拍板 = 专用 span · 本 feature 新增的 OTLP 数据形态）：每个 fan-out 任务一个 · 父 = 该任务节点 span · 属性携带 5+1 个 `freegraph.fanout.*` 键 · 时间经 `TraceRecord.span_id` join 节点 span 获得。
- **OTLP 接收端 / stub**（本 feature 新增 · 源码内置 · `tests/` / `harness/`）：**gRPC stub 主力**（复用 B21F1 servicer 模式 · 真 wire + 故障注入）+ **进程内 stub exporter**（假用户 exporter · `exporter=` 数据契约）+ **三后端数据级断言剖面**（形态已拍板 2026-12-11 · FR-001 / FR-004）。
- **三后端摄取口径**（外部 · as-of 2026-11-24）：Langfuse（OTLP/HTTP + Basic auth）/ Phoenix（gRPC · Elastic-2.0 只连不嵌）/ OpenLIT（OTLP/HTTP）；演进按原则 XI 重核。
- **验证资产**：`harness/verification/B35F1/`（acceptance + manual-verification）+ `harness/examples/B21F1/` 升级 + `tests/differential/test_b35f1_otlp_parity.py`。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-000（链路通 · FR-000 前置）**: fan-out 任务的描述符在 JSONL / 查询结果的 `fanout` 中**原样出现**（可见率 == 100%）；标准任务的 `fanout` 为 `None` / 缺省（按 B19F1 口径）；`TraceRecord` 字段数 = 契约口径 **14**。
- **SC-001**: stub 实跑导出的 span 断言通过率 == **100%**（必带四项导出对应物 + `checkpoint_id` 不导出负向守卫 / semconv / 父子关系 / 节点序列 · 差异 == 0）。
- **SC-002**: fan-out 任务导出后，5 必需键在实收数据（**专用 fan-out span** 的属性）中可见率 == **100%**；`producer_node` 未带时省略率 == **100%**（伪造次数 == 0）。
- **SC-003**: 三后端摄取验证**各 ≥ 1 例**实收断言（数据级断言剖面 · 5 键可见 / 可查询）；第四方通用剖面兼容例 **≥ 1**。
- **SC-004**: 失败隔离 4 形态（不可达 / 超时 / 半程拒绝 / 中途异常）下运行成功率 == **100%** · 终态与无故障基线差异 == 0 · 异常泄漏到用户面次数 == 0。
- **SC-005**: 默认关闭不变量：未装 extra / 未传端点 ⇒ 出站次数 == 0 · import 副作用 == 0 · 行为差异 == 0（G28 绿）。
- **SC-006**: 冻结面负向守卫全绿（FR-007 清单逐项）；`[otlp]` 闭包白名单不放宽；基础安装 `dependencies == []` 不变；依赖声明 diff == 0；`THIRD_PARTY_NOTICES` 不变。
- **SC-007**: 全量回归零回退 + 一键验收全过 + 差分纪律照旧（上游缺席 ⇒ skip）。

### 验收判据（= COMPAT B35F1 行小目标 + GAP-5 行 · 逐条可判定）

> 小目标原文（COMPAT.md v1 圆满清单 §2 B35F1 行）：**起本地 collector（或 stub server）实跑；断言导出 span 正确；Langfuse / Phoenix / OpenLIT 三后端示例；失败隔离；`freegraph.fanout.*` 5 必需键 + 可选 `producer_node` 映射（GAP-5）**。
> GAP-5 行原文（B11F1 spec §FR-032 表）：**本地 collector 实收 span / event，LangFuse 可见 5 个 fan-out 字段；失败隔离；MUST NOT 改写节点 span 空属性口径**。

| # | 判据 | 判定方式 |
|---|---|---|
| A1 | 本地 collector（或 stub server）实跑 | 源码内置接收端真实收 span（FR-001 · gRPC stub 真 wire + 进程内 stub 契约 · 零 pip 核对：依赖声明 diff == 0） |
| A2 | 导出 span 正确 | FR-002 断言套件（必带四项对应物 / semconv / 序列 / 空属性口径负向） |
| A3 | 三后端对接 | FR-004：示例生产级 + 摄取验证（**数据级断言剖面** · Phoenix 为 gRPC 真 wire）各 ≥ 1 例（SC-003）；可选真实后端冒烟 = 人工证据 |
| A4 | 失败隔离 | FR-005 四形态实跑（SC-004） |
| A5 | GAP-5 映射 | FR-003：5 必需键可见率 100%（载体 = 专用 fan-out span · 已拍板）· `producer_node` 省略纪律 · **FR-000 链路通前置**（SC-000） |
| A6 | 零出站 / 冻结面不变 | FR-006 / FR-007（SC-005 / SC-006 · G28 + 负向守卫） |

## Dependencies & Out of Scope

### Dependencies

- **已交付基线**：B18F1（`Span` 生产）· B19F1（`TraceSink` / `TraceRecord`）· B20F1 / B20F2（本地 trace 存储 / 查询）· B21F1（`OtlpExporter` + `[otlp]` + 三后端最小示例 · 形态锁定）· B11F1（fan-out 描述符契约 · §C.4 冻结 · L2 侧已交付）· B8F2（stream v2 信封）· B7F3（✅ 串行步 11 前置）。
- **已拍板前置**：FR-000（Q1 = A · 2026-12-11 发起者拍板）——本 feature 作为前置增量承接 L5 链路补齐（无外部依赖边）；SC-000「链路通」为 A5 前置。
- **环境**：`[otlp]` extra（OTel Python 1.46.1 · 当前 `.venv` 已装）；wire 级验证用例以 extra 可用性为条件 skip（缺席即 skip）。
- **后继消费方**：步 27 B21F1 OTLP 验收落地（依赖边 `B35F1 → B21F1（验收）`）；B25F1（GAP-1…GAP-5 最终验收闭合 · 只做跨 feature 复验）。

### Out of Scope（提示词 §8 · 逐条）

- **不 pip** 任何后端 SDK / collector 产品（缺组件不 pip · 验证用源码内置 stub）。
- **不内嵌 Phoenix**（Elastic-2.0）；**不做 SaaS / 托管 / 账号体系**。
- **不实现交互式 IDE 前端**（B34F1 的钩子 / SDK 面 · 定义③）。
- **不打破 stream 单路边界**（`tasks` 档不内联描述符——要单路内联须 B8F2 自身增量 + 追认 · B11F1 §C.4 已裁定不属本轮）。
- **不改写** B18F1 节点 span 空属性口径 / 不动 `PregelTask` / 信封 / `TraceRecord` 冻结面（FR-000 拍板的**已登记契约增量实现**除外）。
- **不新增**默认端点 / env 读取 / 任何默认出站。
- **不做 fan-out 执行语义**（`Send.timeout` 执行归 B29F1 · 本 feature 只保携带与导出映射）。
- **不承接 async 变体**（B30F1）。
- 真实后端（Langfuse / Phoenix / OpenLIT 服务本体）**不入 CI**（可选人工冒烟）。
- **不再议** B21F1 形态锁定裁定 §1–§7 / 不改写 B11F1 §C 冻结字段 / 不重开 B21F1 已关闭的判据。

## 质量门禁 5 偏离登记（沿用 B21F1 先例 · 已追认）

| 项 | 内容 |
|---|---|
| 被偏离门禁 | 质量门禁 5「人工验证记录 · 含真实模型一轮」 |
| 根因 | B35F1 是 L5 可观测生产验证层；验收对象是导出正确性 / 链路通 / GAP-5 映射 / 失败隔离 / 许可证合规 / 示例可用性。真实模型轮不产生本 feature 的新判据，反而引入 provider 依赖。**沿用 B20F1 / B20F2 / B21F1 的同一偏离口径**；判据未放宽。 |
| 判据未放宽 | 本地图 + fake 模型 + stub 接收端（gRPC 真 wire + 进程内）/ 剖面的轮次照常执行；导出、链路通、GAP-5 映射、失败隔离、零出站、三示例、许可证、治理追认等判据**一字未改**；人工记录五段式照常。 |
| 承接方 / 机制 | **B25F1（M4 · 双跑验收）**——与 B21F1 同一 D-1 接线机制（`harness/features/B25F1_双跑验收与迁移说明.md`「下游承接（B21F1）」已含 OTLP 导出证据）；B35F1 真实模型轮随 B25F1 双跑复验，接线注记由 B25F1 轮次按需追加。 |
| 追认 | 沿用发起者对 B21F1 的书面追认（2026-11-24 · `harness/verification/B21F1/manual-verification.md` §4.2）；B35F1 的偏离沿用说明落本 feature manual-verification + `harness/verification/README.md`（tasks T034）。 |

## Assumptions

- **规模预算**（提示词登记 · 立项核实 · 如实记录）：建议 ~1,000 行（实现 ~400 / 测试 ~450 / 示例与文档 ~150）· 3 人日；**MUST NOT 削减判据换行数**。FR-000（= A · 本 feature 承接）增量（契约冻结的「读取 + 携带 + 输出」· 估 ~40–80 行含测试）计入本预算内、不单列。
- 三后端文档锚点 as-of **2026-11-24**（B21F1 README：Phoenix gRPC `4317` / OpenLIT OTLP-HTTP `4318` / Langfuse OTLP-HTTP + Basic auth · 旧路径 404 风险沿用 X-1）；**2026-12-11 clarify 轮补充取证**：Langfuse 仅支持 OTLP/HTTP（**不支持 gRPC** · 且其数据模型无 span-event 摄取面——见 Clarifications Q3 载体条）⇒ Langfuse 真实接入走 `exporter=` + 用户侧 HTTP exporter；实现轮按宪法原则 XI「永远跟踪」重核并更新 as-of；OTel GenAI semconv 同口径。
- `harness/docs/` 镜像无 OTLP / 三后端摄取镜像内容 ⇒ 上游与后端口径锚点改引 OTel / 三后端**公开文档** + as-of 日期（执行提示②）；镜像中唯一相关锚点 = `monitor.txt:49`（LangSmith 侧 OTel 摄取文档索引 · 非内核能力）。
- 真实后端冒烟（若做）= 人工证据 · 不入 CI（B21F1 A5 / X-4 先例）；不纳入时 manual-verification 写明原因与替代证据。
- stub / 验证代码只落 `tests/` / `harness/` · **不进发行包**；层纪律 = 改动限 L5 `observability`（映射落地 · FR-000 若承接则含 `_record.py` / `_producer.py`）+ `tests/` + `harness/` + 文档；**L4 persistence 零改动**预期（若有 ⇒ 停下登记）。
- 上游差分纪律：上游缺席 ⇒ skip（B5F2）；本 feature 不新增上游行为断言（DIFF / 自研区行均为能力说明）。
- 红线沿用：零出站（G28）· `[otlp]` 白名单不放宽 · `certifi` 不进声明 · Phoenix 不内嵌 · `dependencies == []`；TDD 先红后绿 · 冻结面负向守卫先行 · 拆分而不删。

## Clarifications

### Session 2026-12-11（specify 轮 · 已拍板）

- **Q1（FR-000 · L5 fan-out 链路补齐归属）**：✅ **拍板 = A · 本 feature 承接**（发起者 · 2026-12-11 · specify 轮问答会话确认）。背景：基线核实（V-2）发现提示词前提「B19F1 ✅ `TraceRecord.fanout` 已交付 / B20F1·B20F2 ✅ fan-out 全链路已通」**与当前代码不符**——L5 `TraceRecord` 实为 13 字段无 `fanout`（`_record.py:82-97`）· `_producer.py:210-228` 不读 `payload["fanout"]` · JSONL / SQLite 行因此无该键；契约面（B19F1 spec 2026-12-04 delta · B11F1 T104）已登记 13→14 增量但代码从未落地（git：两文件各仅 1 次提交 · 早于 delta 登记）。拍板：B35F1 作为**前置增量**补齐（契约冻结：字段位置在既有 13 字段之后 · 缺省 `None` · `to_jsonable()` 原样输出 · `_producer.py` 从 payload 读取 · fan-out `input_state` 按 B11F1 FR-030 投影 · L2 原样消费）；归属变更（原登记「代码实现归 B19F1 后续任务」）与追认文字落 `harness/verification/B35F1/manual-verification.md`（五段式）；增量估 ~40–80 行含测试 · 计入本 feature 规模预算、不单列。同步更新：FR-000 / 预登记决策点 Q1 / SC-000 / A5 / V-2 / 破冻结面回溯修订清单 / Dependencies / Assumptions。

### Session 2026-12-11（clarify 轮）

- Q（预登记决策点 Q3 · fan-out OTLP 载体）：fan-out 任务的 5 必需键导出到 OTLP 时，用「专用 fan-out span」还是「节点 span 上的 OTel event」作为载体？ → A: **专用 fan-out span**（发起者 · 2026-12-11）。理由（取证 as-of 2026-12-11 · 原则 XI「永远跟踪」）：Langfuse 把 OTel span 映射为 observation，其数据模型**无 span 内嵌 event 的摄取面**（其 "event" observation 类型实为带 `langfuse.observation.type=event` 的 **span**）⇒ event 载体在 Langfuse 有丢字段风险，直接违反 GAP-5 冻结判据「LangFuse 可见 5 个 fan-out 字段」；**span 属性是三后端唯一的公分母摄取面**（Phoenix 两者皆支持 · OpenLIT 以 span 属性为公分母）。配套口径：fan-out span 父 = 该任务节点 span · 5+1 键为其 span 属性 · **节点 span 本体零改动**（B18F1 空属性口径最干净保全）· 时间经 `TraceRecord.span_id` 与节点 span join 获得（`TraceRecord` 无时间戳字段 · join 实现归 plan）· 映射需 `OtlpExporter` 实现可选 `on_trace_record` 钩子（`SpanProducer._wants_trace_records` 鸭子扩展点已存在 · B11F1 §C.4 明授权）——属 B21F1「TraceSink 三方法」面的具名扩展 · 登记 + 追认（拆分而不删）。同步更新：FR-003 / 预登记决策点 Q3 / SC-002 / A5 / D-3502 / Edge Cases / Key Entities / P-02。
- Q（预登记决策点 Q2 · 验证接收端形态）：B35F1 的生产验证接收端用哪种形态——gRPC stub server、进程内 stub exporter、还是 wire-HTTP stub server？ → A: **gRPC stub 主力 + 进程内 stub 补充**（发起者 · 2026-12-11 · 经两轮讨论后拍板）。决策依据：① freegraph 自有 wire 路径**只有 `endpoint=` gRPC 一条**（B21F1 锁定：`[otlp]` 只声明 gRPC；HTTP 编码/传输全在用户侧 exporter）⇒ wire-HTTP stub 验证的是用户代码而非 freegraph 产品代码，**不采用**；② B21F1 测试已有能跑的最小 gRPC 接收端（`tests/observability/test_b21f1_transport.py` · `[otlp]` 闭包内 `opentelemetry-proto` servicer · 真 wire protobuf 断言）⇒ 复用为 B35F1 验证接收端增量成本极低（提示词「gRPC stub 重」的前提已过时）；③ **进程内 stub**（假用户 exporter · B21F1 已有 `RecordingSpanExporter` 先例）覆盖 `exporter=` 模式数据契约（Langfuse/OpenLIT 路径上 freegraph 唯一可验的产品代码段 · 旧单测无 fan-out 场景）；④ 三后端「摄取口径」= stub 上的**数据级断言剖面**（Langfuse 仅 OTLP/HTTP 不支持 gRPC · as-of 2026-12-11 ⇒ 逐后端 wire 模拟无意义；剖面按其文档化数据形态要求断言）；⑤ HTTP 端到端证据留给**可选人工冒烟**（Q4 口径）；⑥ 零 pip（grpcio / opentelemetry-proto 均已在 `[otlp]` 闭包）· 缺席即 skip。**内置开源软件（collector / HTTP exporter）不采用**：HTTP exporter 闭包含 certifi（MPL-2.0 · 违许可证白名单红线）· Collector 为 Go 产品 · 验证接收端按 FR-001 即「源码内置的自研 stub」。同步更新：FR-001 / FR-004 / FR-005 / 预登记决策点 Q2 / SC-003 / A1 / Key Entities / Assumptions。
- Q（FR-002 ② · checkpoint_id 导出）：`checkpoint_id`（B18F1 必带四项之一）要不要随 OTLP 导出到第三方后端？（B21F1 形态锁定映射表明确「v1 不导出」；提示词 FR-002 字面「实收 span 断言必带四项」与之一存在错缝） → A: **维持锁定 · 不导出**（发起者 · 2026-12-11）。口径：A2 按「**必带四项的导出对应物**」断言——`run_id` ⇒ `trace_id`（稳定派生）· `thread_id` ⇒ `gen_ai.conversation.id`（str 时）· `node` ⇒ 节点 span `name`；`checkpoint_id` **负向守卫**（wire 上不出现 · 四项在 Span 层由 B18F1 DF4 保证恒在）。理由：提示词冻结面清单原文「必带四项 + semconv 命名**不变**」指 Span 层面字段不变；导出需同时破 B21F1 映射表锁定 + 影响 B18F1 节点 span 空属性口径（双冻结面 · 追认成本高）；`thread_id` 已提供会话级关联，`checkpoint_id` 为内部 time-travel 键、第三方平台语义弱；未来若需导出走 B21F1 §3 预留通道单独登记。同步更新：FR-002 ② / SC-001 / Edge Cases。
