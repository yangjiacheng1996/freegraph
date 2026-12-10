# B35F1 · OTLP 生产验证与第三方对接

> **本文件是 `/speckit.specify` 的提示词初稿。** 执行 `/speckit.specify` 时，
> 把下方「提示词正文」整段作为特性描述传入。
>
> | 项 | 值 |
> |---|---|
> | feature ID | `B35F1` |
> | 所属 功能块 | B35（OTLP 生产验证与第三方对接 · v1 圆满清单新增） |
> | 架构层 | L5 可观测层（+ `tests/` + `harness/`） |
> | 里程碑 | M4 生态 · **COMPAT 串行步 15**（V1-UP 组 · 无硬前置依赖新 feature） |
> | 前置依赖 | 步 11 **B7F3**（✅ 已交付）+ **B18F1–B21F1** 可观测链（✅ 全部已交付）+ **B11F1** fan-out 描述符契约（✅ 已交付 · §C.4 冻结） |
> | 后继 | 步 27 **B21F1 OTLP 验收落地**（依赖边 `B35F1 → B21F1（验收）`）· **B25F1**（GAP-1…GAP-5 最终验收闭合） |
> | 规模 | 建议 ~1,000 行（实现 ~400 / 测试 ~450 / 示例与文档 ~150）· 3 人日（**建议值 · 立项核实**） |
> | 建议 short-name | `b35f1-otlp-production-validation` |
> | MVP 必需（★） | **不可砍** —— v1 大圆满定义②「运行时事件流数据可导出、加载到第三方平台」的**唯一落地载体**（砍掉 = 对 COMPAT 设计决定 3 的静默弱化） |

---

## 提示词正文

### 0. 治理语境（发起者 v1.0 大圆满定义 · 2026-12-11 · 本 feature 的定位镜头）

发起者对 freegraph v1.0「大圆满」的定义（原文要点）：

1. **runtime 能力是第一目标**（80% 价值）：v1 阶段就必须对齐上游 LangGraph 的
   **全部 runtime 能力**，不允许留给后续 v2；并且**永远跟踪**上游与同类图框架——
   若本项目完结后发现更优秀的 runtime 设计，应积极更新本项目。
2. **可视化能力必须做到三点**：① 图可导出 **mermaid**（B22F1 ✅ / B33F1 ✅）；
   ② **运行时事件流数据可导出，能加载到第三方平台（例如 LangFuse）**；
   ③ 图框架**不亲自实现交互式调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**
   （B34F1）。一句话：**数据可导出、可被调用，图框架就算圆满。**

**B35F1 = 定义②的收口 feature**：把「OTLP 导出」从「B21F1 交付了 exporter +
最小示例」推进到「**生产验证**（真 collector / stub server 实跑 + span 正确性断言）
+ **三后端（Langfuse / Phoenix / OpenLIT）对接到位** + **GAP-5 fan-out 5 必需键
OTLP 映射落地**」。定义①对本 feature 的含义：可观测性的**功能对标基准 = LangSmith
能力面**（`harness/reports/Q1-LangSmith的功能全景与卖点.md`）+ **OTel GenAI semconv
标准** + 三后端的 OTLP 摄取口径——上游 LangGraph 自身**无 OTLP 对应物**（其可观测
= LangSmith 专有 SaaS · 需账号）⇒ 本 feature 属**自研区（生态缺口）**，但「永远
跟踪」条款同样适用：OTel semconv 与三后端的 OTLP 摄取口径演进时按宪法原则 XI
重新核实。

**行业定位参照**：`harness/reports/图框架的行业定位.md` —— §2.1「可视化三层次」
（本 feature 服务 **L2 运行时可视化**的「导出到第三方」支线）、§2.2（上游 L2 =
OSS 数据面 + LangSmith 商业 UI ⇒ freegraph 以 OTLP 开放标准替代商业绑定）、
§2.3（freegraph v1 现状取证表：trace/span/回放 = 本地 ✅）、§4.2（RPA 增益——
可观测是 RPA 工具链的地基）、§6（定位结论：与立项书一致）。

### 1. 目标

交付 **OTLP 导出的生产级验证与第三方对接收口**：

1. **本地 collector（或 stub server）实跑**：起一个**源码内置**的 OTLP 接收端
   （形态见 §4 FR-001 · **缺组件不 pip** —— COMPAT 设计决定 4），真实跑图导出
   span，**断言导出 span 正确**（属性 / 必带四项 / semconv 对齐）；
2. **GAP-5 落地**：`freegraph.fanout.*` **5 必需键 + 可选 `producer_node`** 的
   OTLP 映射**实现**并验证（字段名与语义**已冻结**于 B11F1 spec §C.4 · 本 feature
   只定义映射与载体 · MUST NOT 改写冻结面）；
3. **三后端对接到位**：Langfuse / Phoenix / OpenLIT 的**生产级**对接（现有
   `harness/examples/B21F1/{langfuse,phoenix,openlit}.py` 最小示例升级为生产级 +
   **wire 级摄取验证**：stub 按三后端的 OTLP 摄取口径实收并断言 5 键可见 / 可查询）；
4. **失败隔离生产级验证**：端点不可达 / 超时 / 半程故障 ⇒ 图**照常跑完**、
   失败仅被记录（B21F1 已有判据 · 本 feature 做 wire 级实跑验证）。

本 feature 的判定（COMPAT 行原文拆解）：**真 collector 实跑；Langfuse / Phoenix /
OpenLIT 对接；失败隔离；`freegraph.fanout.*` 5 必需键 + 可选 `producer_node`
映射（GAP-5）**。

### 2. 背景与上下文

#### 2.1 已交付基线（本 feature 站在什么上）

- **B18F1（✅ 2026-12-21 前后交付）**：`Span` 数据类生产 —— 11 字段冻结 +
  **必带四项** `thread_id` / `run_id` / `node` / `checkpoint_id`（DF4）+
  **OTel GenAI semconv** 属性命名；节点 span **空属性口径**已冻结
  （⚠️ 本 feature **MUST NOT** 改写 —— B11F1 §C.4 明令）。
- **B19F1（✅）**：`TraceSink` / `current_span` —— L5 `_producer.py` / `_record.py`
  · `TraceRecord.fanout: Mapping[str, Any] | None`（5 键 + 可选 `producer_node` ·
  标准任务 = `None`）已交付。
- **B20F1 / B20F2（✅）**：本地 trace 存储（JSONL + SQLite 查询）—— fan-out
  字段全链路已通（`fanout` 原样出现）。
- **B21F1（✅ 2026-11-24）**：`OtlpExporter`（L5 公开符号 · `TraceSink` 三方法 ·
  `compile(tracer=...)` 注入 · `endpoint` / `exporter=` / `insecure` / `headers` /
  `timeout` / `on_error` 形态已锁定）+ `[otlp]` 可选 extra（`opentelemetry-api` +
  `opentelemetry-sdk` + **`opentelemetry-exporter-otlp-proto-grpc`** —— 只声明 gRPC
  协议实现；HTTP-only 后端由用户自装官方 HTTP exporter 以 `exporter=` 接入 ·
  2026-11-24 用户确认选项 A）+ 三后端**最小**示例（`harness/examples/B21F1/`）+
  默认关闭 / 零 env / 失败隔离（A1–A5 · 25 项 PASS）。
  ⚠️ **实测缺口**：`src/freegraph/observability/_otlp_mapping.py` /
  `_otlp_exporter.py` **无 fan-out 映射代码**（2026-12-11 核实）⇒ GAP-5 的 OTLP
  映射是**未实现的工作**，归本 feature。
- **B11F1（✅）**：fan-out 导出描述符契约（spec §C.4 **冻结**）——
  OTLP 路径字段：`freegraph.fanout.producer_task_id` / `.producer_node` /
  `.target` / `.send_index` / `.timeout`（JSON 字符串）/ `.arg`（JSON 字符串）；
  **5 必需键** = `producer_task_id` / `target` / `send_index` / `timeout` / `arg`
  （`producer_node` **可选**：描述符未带时 OTLP 侧 **MUST 省略该属性 · MUST NOT
  伪造**）。
- **B8F2（✅ 2026-12-10 增量）**：stream 7 mode + v2 统一信封 + `stream_events`
  —— 事件流数据面已圆满（定义②的「事件流数据可导出」中，**trace/span 侧**由本
  feature 收口；stream 事件侧已有 B8F2 导出链 V22/V23/V24 判据）。

#### 2.2 上位约束

- **宪法原则 IV**：freegraph **MUST** 以 OTLP 等标准协议输出，用户 **MAY** 自行
  接入 OpenLIT / Langfuse / Phoenix；**MUST NOT** 内嵌 Phoenix（Elastic-2.0）。
- **宪法原则 IX（NON-NEGOTIABLE）**：`[otlp]` 闭包逐包 ∈ 许可证白名单；
  **MUST NOT** 放宽白名单；`certifi`（MPL-2.0）**不得**进 freegraph 声明
  （B21F1 裁定沿用）。
- **零出站红线**：OTLP 导出**只在用户显式传入端点时生效**；freegraph **不得**有
  默认端点、**不得**读环境变量推断端点（G28 断网门禁继续守卫）；
  「数据可导出」**不等于**「默认出站」（B11F1 §C.4 零副作用口径沿用：未注入
  `TraceSink` / 未请求导出时**零额外 I/O、零行为变化**）。
- **缺组件不 pip**（COMPAT 设计决定 4）：验证所需的 collector / stub **源码内置**；
  Langfuse / Phoenix / OpenLIT 的后端 SDK **不 pip、不进依赖声明**（对接 = OTLP
  wire 口径 + 用户自装说明）。
- **上游优先（原则 XI）的适用口径**：上游 LangGraph 可观测 = LangSmith（专有 SaaS）
  ⇒ **无 OTLP 对应物可抄** ⇒ 本 feature 属自研区；但功能对标基准 = LangSmith 能力面
  （Q1 报告：trace 可见性 / 每步 prompt·工具·结果·token·延迟 / 从任意步重跑的
  **观测侧**）+ OTel GenAI semconv + 三后端公开摄取口径；**永远跟踪**条款适用。

### 3. 用户场景

**P1 — 接进 LangFuse 看我的图（定义②的正主场景）**
作为用户，我把 freegraph 图跑在本地，用 OTLP 把运行时数据导出到 **LangFuse**，
从而在第三方平台里看到每次 run 的 span 树、节点属性、**fan-out 任务的 5 个字段**
（谁发的 / 发到哪 / 第几个 / 超时策略 / 参数投影），与团队共享观测。

- **独立验收**：stub collector（模拟 LangFuse 摄取口径）实收 span + event；
  断言必带四项 + fan-out 5 必需键可见 / 可查询；示例文档给出真实端点与
  凭证配置步骤（用户自装 SDK / 用 OTLP endpoint）。

**P2 — 不导出时零负担、零出站（不变量守卫）**
作为不用 OTel 的用户，我希望**完全不受影响**：不装 extra、不出站、不报错、
不读 env。

- **独立验收**：未装 `[otlp]` / 未传端点时，导出路径完全不激活（import / 出站 /
  行为三面断言 · B21F1 A4 判据在生产验证语境下复验）。

**P3 — 后端挂了图照常跑（失败隔离 · 生产级）**
作为用户，LangFuse / 本地 collector 宕机或超时，我的图**必须**照常跑完。

- **独立验收**：wire 级实跑中断端点 / 注入超时 / 半程拒绝 ⇒ 运行成功、
  失败仅记录（`on_error` 钩子 / 日志）、无异常泄漏到用户面。

**P4 — 第三方开发者接自己的后端（「可被调用」的生态面）**
作为基于 freegraph 开发 IDE / RPA 工具的第三方开发者，我希望导出走**标准 OTLP**，
从而我的后端（任何 OTel 兼容系统）都能收到 freegraph 的数据。

- **独立验收**：导出面只依赖 OTLP 标准口径（wire 格式 / 属性键冻结清单文档化）；
  以「第四方」stub（非三后端口径）验证摄取兼容性。

### 4. 功能需求（FR 骨架 · specify 轮细化为可测试条目）

- **FR-001 stub collector / 接收端（源码内置 · 缺组件不 pip）**：提供**源码内置**
  的 OTLP 接收端用于验证——形态由 plan 拍板（候选：a. 进程内 stub exporter
  （`exporter=` 注入口 · 零 wire · stdlib only）；b. wire 级 stub server
  （stdlib `http.server` 承 OTLP/HTTP-JSON，需用户自装 HTTP exporter 或以
  `exporter=` 适配）；c. gRPC stub（`[otlp]` 闭包内 grpcio · 重））。
  **判据框架**：真实跑图 → 接收端实收 span → 断言正确性；**MUST NOT** pip 安装
  任何后端 SDK / collector 产品；基础安装（`dependencies = []`）零变化。
- **FR-002 导出 span 正确性断言**：实收 span 断言——① 名称 / kind / 时间结构；
  ② **必带四项** `thread_id` / `run_id` / `node` / `checkpoint_id`（DF4 · B18F1）；
  ③ OTel GenAI semconv 属性命名核对（B18F1 口径）；④ 父子关系 / 节点序列与
  实际执行一致（对照 `stream` 事件或 trace 记录）；⑤ **B18F1 节点 span 空属性
  口径不被改写**（负向断言）。
- **FR-003 GAP-5 fan-out OTLP 映射（实现 + 验证）**：`freegraph.fanout.*` 映射
  **落地**——5 必需键（`producer_task_id` / `target` / `send_index` / `timeout`
  （JSON 字符串）/ `arg`（JSON 字符串））+ 可选 `producer_node`（未带 ⇒ **省略**
  · MUST NOT 伪造）；**载体拍板 = 本 feature plan 决策**（B11F1 §C.4 明授权：
  「专用 fan-out span」vs「OTel event」两者都可保住 B18F1 节点 span 空属性口径）；
  字段名与语义**已冻结**（MUST NOT 改名 / 增删必需键）；`timeout` / `arg` 的
  JSON 字符串口径 = B11F1 §C.2/C.3 冻结（best-effort 投影 · 异常兜底 · 深度 32）。
- **FR-004 三后端生产级对接（Langfuse / Phoenix / OpenLIT）**：现有
  `harness/examples/B21F1/{langfuse,phoenix,openlit}.py` 最小示例升级为
  **生产级**——真实端点形态（OTLP endpoint / 凭证占位 / `exporter=` 接入方式）+
  摄取口径说明 + **wire 级摄取验证**（stub 按各后端 OTLP 摄取口径实收并断言
  5 必需键可见 / 可查询）；**MUST NOT** 内嵌 Phoenix（Elastic-2.0）；**MUST NOT**
  pip 后端 SDK；真实后端冒烟 = **可选人工证据**（本地起服务 · 不入 CI · 参照
  B21F1 A5「至少一个真实后端可选冒烟」先例）。
- **FR-005 失败隔离（生产级实跑验证）**：端点不可达 / 连接超时 / 读取超时 /
  半程拒绝 / 导出中途异常 ⇒ 图**照常跑完**、终态不变、失败仅记录
  （`on_error` / 日志）、无异常泄漏；B21F1 判据在 wire 级复验。
- **FR-006 零出站 / 零 env 不变量复验**：默认关闭不变（未传端点零出站 / 零 import
  副作用）；G28 断网门禁全绿；**MUST NOT** 新增任何默认端点 / env 读取。
- **FR-007 冻结面负向守卫**：B8F2 四键信封 / `PregelTask` 七字段 / `TraceRecord`
  13 字段 / JSONL `kind` 口径 / B18F1 节点 span 空属性口径——**全部不变**
  （§C.4 边界：`stream(mode="tasks")` **不内联**描述符；完整重建 = `PregelTask.id`/
  `path` **join** `TraceRecord.task_id` 的 `fanout`——本 feature MUST NOT 打破）。
- **FR-008 文档与验收登记**：对接文档（三后端 + 第四方 OTel 后端通用口径 +
  fan-out 5 键字段清单 + 已知失效风险沿用 B21F1 A3 口径）；
  `harness/verification/B35F1/`（acceptance.py + manual-verification.md 五段式）；
  COMPAT B35F1 行 / 串行步 15 销账注记（拆分而不删）。

### 5. 成功标准（SC 骨架 · specify 轮细化为可度量条目）

- **SC-001**：stub 实跑导出的 span 断言通过率 == 100%（必带四项 / semconv /
  父子关系 / 节点序列 · 差异 == 0）。
- **SC-002**：fan-out 任务导出后，5 必需键在实收数据中可见率 == 100%；
  `producer_node` 未带时省略率 == 100%（伪造次数 == 0）。
- **SC-003**：三后端摄取验证各 ≥ 1 例实收断言（5 键可见 / 可查询）；
  第四方 stub 兼容例 ≥ 1。
- **SC-004**：失败隔离 4 形态（不可达 / 超时 / 半程拒绝 / 中途异常）下运行
  成功率 == 100% · 终态与无故障基线差异 == 0。
- **SC-005**：默认关闭不变量：未装 extra / 未传端点 ⇒ 出站次数 == 0 ·
  import 副作用 == 0 · 行为差异 == 0（G28 绿）。
- **SC-006**：冻结面负向守卫全绿（FR-007 清单逐项）；`[otlp]` 闭包白名单不放宽；
  基础安装 `dependencies == []` 不变。
- **SC-007**：全量回归零回退 + 一键验收全过 + 差分纪律照旧（上游缺席 ⇒ skip）。

### 6. 验收判据（= COMPAT B35F1 行小目标 + GAP-5 行 · 逐条可判定）

> 小目标原文（COMPAT.md v1 圆满清单 §2 B35F1 行）：**起本地 collector（或 stub
> server）实跑；断言导出 span 正确；Langfuse / Phoenix / OpenLIT 三后端示例；
> 失败隔离；`freegraph.fanout.*` 5 必需键 + 可选 `producer_node` 映射（GAP-5）**。
> GAP-5 行原文（B11F1 spec）：**本地 collector 实收 span / event，LangFuse 可见
> 5 个 fan-out 字段；失败隔离；MUST NOT 改写节点 span 空属性口径**。

| # | 判据 | 判定方式 |
|---|---|---|
| A1 | 本地 collector（或 stub server）实跑 | 源码内置接收端真实收 span（FR-001 · 零 pip 核对：依赖声明 diff == 0） |
| A2 | 导出 span 正确 | FR-002 断言套件（必带四项 / semconv / 序列 / 空属性口径负向） |
| A3 | 三后端对接 | FR-004：示例生产级 + wire 级摄取验证各 ≥ 1 例（SC-003）；可选真实后端冒烟 = 人工证据 |
| A4 | 失败隔离 | FR-005 四形态实跑（SC-004） |
| A5 | GAP-5 映射 | FR-003：5 必需键可见率 100% · producer_node 省略纪律 · 载体决策记录在 plan |
| A6 | 零出站 / 冻结面不变 | FR-006 / FR-007（SC-005 / SC-006 · G28 + 负向守卫） |

### 7. 关键实体与契约（冻结面清单 · MUST NOT 改写）

| 实体 / 契约 | 冻结内容 | 来源 |
|---|---|---|
| `freegraph.fanout.*` | 5 必需键 + 可选 `producer_node`；字段名与语义**已冻结**；`timeout`/`arg` = JSON 字符串（best-effort 投影 · 深度 32 · 异常兜底） | B11F1 spec §C.2–C.4 |
| OTLP 映射载体 | 「专用 fan-out span」vs「OTel event」**由本 feature plan 拍板**（两者都可保 B18F1 口径） | B11F1 §C.4 拍板层级注记 |
| B18F1 节点 span | **空属性口径**不得改写；必带四项 + semconv 命名不变 | B18F1 spec / §C.4 |
| `OtlpExporter` | 公开形态（`endpoint` / `exporter=` / `insecure` / `headers` / `timeout` / `on_error`）+ `[otlp]` extra 闭包（gRPC-only 声明） | B21F1 spec 形态锁定 |
| `TraceRecord` / JSONL | 13 字段 + `fanout` 原样 + `kind` 不改名 | B19F1 / B20F1 |
| B8F2 信封 / `PregelTask` | 四键 / v2 信封 / 七字段不变；`stream(mode="tasks")` **不内联**描述符 | B8F2 / B11F1 §C.4 |
| 许可证 | `[otlp]` 闭包白名单不放宽；`certifi` 不进声明；Phoenix 不内嵌 | 宪法 IX / B21F1 / 原则 IV |

### 8. 边界（本 feature 明确不做）

- **不 pip 任何后端 SDK / collector 产品**（缺组件不 pip · 验证用源码内置 stub）；
- **不内嵌 Phoenix**（Elastic-2.0）；**不做 SaaS / 托管 / 账号体系**；
- **不实现交互式 IDE 前端**（B34F1 的钩子 / SDK 面 · 定义③）；
- **不打破 stream 单路边界**（`tasks` 档不内联描述符——要单路内联须 B8F2 自身
  增量 + 追认 · B11F1 §C.4 已裁定不属本轮）；
- **不改写 B18F1 节点 span 空属性口径** / 不动 `PregelTask` / 信封 / `TraceRecord`
  冻结面；
- **不新增默认端点 / env 读取 / 任何默认出站**；
- **不做 fan-out 执行语义**（`Send.timeout` 执行归 B29F1 · 本 feature 只保
  携带与导出映射）；
- **不承接 async 变体**（B30F1）；
- 真实后端（Langfuse / Phoenix / OpenLIT 服务本体）**不入 CI**（可选人工冒烟）。

### 9. 红线与质量门禁

- **零出站**：G28 断网门禁全绿；导出仅显式端点激活；未注入 `TraceSink` /
  未传端点 ⇒ 零额外 I/O（B11F1 §C.4 零副作用口径）。
- **零依赖变化**：基础安装 `dependencies == []`；`[otlp]` 声明零变化
  （本 feature **不新增任何依赖声明**——stub 用 stdlib；若 plan 选型需要
  `[otlp]` 闭包内组件（如 grpcio）做 wire 级验证，验证代码只在 `tests/` /
  `harness/` 且以 extra 可用性为条件 skip——缺席即 skip 纪律照旧）。
- **许可证**：白名单不放宽；THIRD_PARTY_NOTICES 不变（无新依赖 ⇒ 不变）。
- **层纪律**：改动限 L5 `observability`（映射落地）+ `tests/` + `harness/` +
  文档；**L4 persistence 零改动**预期（若有 ⇒ 停下登记）。
- **拆分而不删**：B21F1 / B11F1 / B18F1 的既有判据与文档原文保留 + 增量注记。
- **证据门禁**：manual-verification 五段式 + fake 轮（stub 实跑转录）；真实后端
  冒烟（若做）= 人工证据（端点 / 次数 / 零出站归因）；B25F1 只做跨 feature 复验。
- **TDD**：先红后绿；冻结面负向守卫先行。

### 10. 交付物与后续

- **交付物**：① 源码内置 stub 接收端 + 实跑验证套件；② fan-out OTLP 映射
  （GAP-5 · 含载体决策记录）；③ 三后端生产级示例升级 + wire 级摄取验证；
  ④ 失败隔离生产级验证；⑤ 对接文档（含第四方通用口径 + fan-out 字段清单）；
  ⑥ `harness/verification/B35F1/`（acceptance + manual-verification）；
  ⑦ COMPAT 销账注记。
- **解锁**：步 27 **B21F1 OTLP 验收落地**（依赖边 `B35F1 → B21F1（验收）`）；
  **B25F1** 的 GAP-1…GAP-5 最终验收闭合（GAP-5 销账）。
- **风险**：① stub 形态选型（进程内 vs wire 级）影响验证深度——plan 轮以
  「判据可判定 + 零 pip + 缺席即 skip」三条件拍板；② 三后端 OTLP 摄取口径
  版本漂移——文档记 as-of 日期 + 原则 XI 重核条款；③ wire 级验证若需 `[otlp]`
  extra 在场——以 skip 纪律处理，**不**把 extra 变必需。

### 依据

- `COMPAT.md`：v1 圆满清单 §2 **B35F1 行**（小目标原文）· §1 B18F1–B21F1 行
  （「OTLP 真部署验证 + 第三方对接待办 ⇒ 见 B35F1」）· §4.1 串行步 **15** ·
  依赖边 `B18F1 → B35F1` / `B35F1 → B21F1（验收）` · 设计决定 3（可视化三件事）
  / 4（缺组件不 pip）。
- `specs/b11f1-send-fanout/spec.md` §C.2–C.4（fan-out 字段冻结 · OTLP 映射
  owner · 拍板层级 · 零副作用）· GAP-5 行（本地 collector 实收 / 5 字段可见 /
  失败隔离 / 空属性口径）。
- `specs/b21f1-otlp-export/spec.md`（形态锁定：`[otlp]` gRPC-only / `OtlpExporter`
  形态 / A1–A5）+ `src/freegraph/observability/`（`_otlp_mapping.py` /
  `_otlp_exporter.py` / `_otlp_transport.py` 现状）。
- `harness/reports/图框架的行业定位.md` §2.1 / §2.2 / §2.3 / §4.2 / §6；
  `harness/reports/Q1-LangSmith的功能全景与卖点.md`（功能对标基准）；
  `harness/reports/Q6-可视化与可诊断性的规模与可行性.md`（L2 垂直维度达成度）。
- `harness/examples/B21F1/{langfuse,phoenix,openlit}.py` + `README.md`（现有最小
  示例 · 本 feature 升级对象）；`harness/verification/B21F1/acceptance.py`（A1–A5 先例）。
- 宪法：原则 IV（后端对接政策 / 不内嵌 Phoenix）· IX（许可证白名单）· XI（上游
  优先 / 永远跟踪）· XII（最优设计优先 / 破冻结面三条）。
- 发起者 v1.0 大圆满定义（2026-12-11 · 本文件 §0）：runtime 第一目标 + 可视化
  三点（② = 本 feature）。
- 立项书 §5.6（可观测路线 B）/ §5.8（可视化接口预留）/ §7.2（原则 IV 强制项）。

---

## 给 `/speckit.specify` 的执行提示

1. **先读**：COMPAT B35F1 行 + B11F1 spec §C.2–C.4 + B21F1 spec 形态锁定节 +
   `src/freegraph/observability/_otlp_mapping.py`（确认 fan-out 映射缺口仍在）+
   图框架的行业定位报告 §2。
2. **上游取证口径**：上游 LangGraph **无 OTLP 对应物**（LangSmith = 专有 SaaS）
   ⇒ Upstream Parity 表按「自研区（生态缺口）+ 功能对标 LangSmith（Q1）+
   OTel GenAI semconv + 三后端摄取口径」登记；**行号锚点**引用
   `harness/docs/` 镜像中不存在的内容时，改引 OTel / 三后端公开文档 + as-of 日期。
3. **决策点预登记**（clarify 轮候选）：stub 形态（进程内 / wire-HTTP / gRPC）；
   fan-out 载体（专用 span / OTel event）；真实后端冒烟是否纳入人工证据；
   wire 级验证的 extra 缺席 skip 口径。
4. **规模纪律**：行数预算如实登记；MUST NOT 削减判据换行数。
5. **命名**：spec 目录 `specs/b35f1-otlp-production-validation/`；
   差分 / 测试文件前缀 `test_b35f1_*`。
