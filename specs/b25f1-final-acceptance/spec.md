# Feature Specification: B25F1 · 双跑验收（fake CI + 真实模型人工）+ 迁移说明 + README 收口

**Feature Branch**: `b25f1-final-acceptance`（**未创建分支** —— 本仓库无 `.specify/extensions.yml`，无 `before_specify` 钩子；既有 feature 同样在 `main` 上开发）

**Created**: 2026-11-25

**Status**: Accepted（人工验收通过 2026-11-26）· **增量轮（2026-12-18）：实现落地——A6–A9 确定性档 PASS；A10 增量真实模型轮 PASS（MiniMax-M4 兼容网关 · 四段实测 · 框架出站 0）⇒ 增量终验闭合（发起者人工验收通过并签署 2026-12-18 · manual 增量新节 §9）**

**Input**: User description: `harness/features/B25F1_双跑验收与迁移说明.md` —— 完成 **v1.0 的最终验收**：让固定脚本 `harness/demo/target.py` **原样**跑通两轮（① fake 模型 · CI 可自动化；② 真实模型 · 人工验收），并产出《人工验收记录》、**迁移说明**与最终 **README**。判定：**双跑通过；框架零出站断言通过**。

> **范围提醒**：本 feature 是**交付 / 验收单元**（跨层 · 层 =「—」），**不新增运行时能力**，
> **不新增契约条目**，**不新增门禁编号**。它**只**兑现立项书 §4.2 的 S4 / S6 与 §4.3 的 18 项裁定：
> ① 用**外部注入**让固定脚本原样跑 fake 轮（CI）；② 人工跑**真实模型轮**并留证据；
> ③ 提供**只观测不阻断**的零出站监测与本 feature 的断网等价性验证；
> ④ 补齐 M3 的 `harness/demo/diagnostics.py`；⑤ 交付迁移说明与最终 README。
> **MUST NOT** 修改 `harness/demo/target.py`（宪法原则 III 的只读基准，diff 必须为空）；
> **MUST NOT** 修改 `src/freegraph/` 的任何运行时 / 契约 / 持久化 / 可观测语义；
> **MUST NOT** 放宽任何既有判据。
> **不实现**：真实模型之外的 provider 矩阵（属 freechain）、异步调用（v2）、前端 UI（v2 / B26）、
> 评测 / 数据集（永不做）、Postgres / 子图 / 完整 Studio（v2）。
> ⚠️ **历史口径注记（2026-12-18 · 拆分而不删 · 原文保留）**：上行为 2026-11-25 基线口径；
> **v2 已于 2026-11-26 由发起者裁定取消**——async = B30F1 已交付（2026-12-18）·
> 子图 = B27F1 已交付（2026-12-15）· Store = B31F1 已交付（2026-12-13）。上行仅作历史事实保留，
> **MUST NOT** 再作现行 MUST 引用；仍不实现的仅余：provider 矩阵（属 freechain）·
> 评测 / 数据集 / Prompt Hub（永不做）· 交互式 IDE 前端本体（只留可调用钩子 · 文档 owner = B34F1）·
> PostgreSQL 后端 / Studio SaaS。全部 v1 能力已纳入终验覆盖，见文末增量节。

---

## 承接条款（上游 feature → 本 feature）

> 宪法「跨 feature 承接的接线通则」：上游 feature 指名本 feature 的跨 feature 义务
> MUST 在本 spec 落成 **FR + 裁定**；**只接线 · MUST NOT 新增门禁编号 · MUST NOT 放宽判据**。

| # | 承接方 | 里程碑 | 动作 | 来源 | 本 spec 落点 |
|---|---|---|---|---|---|
| **H-1** | **B8F1 → B25F1** | **M4** | **fake 注入与路由函数正交**：路由函数是**用户函数**；注入机制 MUST NOT 让注入只对节点生效而对路由函数失效；**MUST NOT** 在注入层**改写**路由函数的返回值语义。 | `specs/b8f1-conditional-edges-fresh-read/spec.md` 下游承接 **D-5** | FR-001 · FR-002 · Assumption A-04 |
| **H-2** | **B23F1 → B25F1** | **M4** | **PNG 实测记录**：fake 轮与真实轮 MUST 记录 `draw_mermaid_png()` 的实际输出（字节数 / PNG 结构判据结果 / 框架出站 = 0）；MUST NOT 用「符合预期」替代实测；真实轮受环境限制时 MUST 登记**环境偏离**，MUST NOT 用「未验证」替代。`target.py` 仍为只读基准。 | `specs/b23f1-draw-mermaid-png-offline/spec.md` 下游承接 **D-1** · `contracts/png-contract.md` §9.2 | FR-012 · FR-016 · SC-004 |
| **H-3** | **B20F1 → B25F1** | **M4** | **本地 JSONL trace 真实轮**：真实模型轮 MUST 在至少一次调用中注入 `FileTraceStore(directory=...)`；记录 `trace-<run_id>.jsonl` 实测证据（文件数 / `kind="span"` 行 / `kind="trace_record"` 行 / 模型 span 的 `parent` 指向节点 span / C23 四项关联键）；记录「框架出站 == 0」。 | `specs/b20f1-local-trace-jsonl/spec.md` 质量门禁 5 偏离登记 | FR-012 · FR-013 · SC-004 |
| **H-4** | **B20F2 → B25F1** | **M4** | **trace 查询双后端真实轮**：真实模型轮 MUST **分别（两次独立运行）**注入 `FileTraceStore(directory=...)` 与 `SqliteTraceStore(database=...)`；记录两者 `query()` 的四类过滤 / 组合 / 空过滤器的**实际输出**（含结果条数与 `json.dumps` 证据）。两次运行 MUST 使用同一真实模型接入，并捕获 `run_id` / `thread_id` / 时间窗。 | `specs/b20f2-trace-query-sqlite/spec.md` 质量门禁 5 偏离登记 | FR-012 · FR-013 · SC-004 |
| **H-5** | **B21F1 → B25F1** | **M4** | **OTLP 真实轮**：真实模型轮 MUST 显式构造并注入 `OtlpExporter`（`endpoint=` 或 `exporter=` 模式）；记录实际 OTLP 导出证据（接收端 / 收到的 span 数 / `name` / `trace_id` / `parent` / `gen_ai.*` 属性）；用户显式启用的 OTLP 端点不计入框架出站。 | `specs/b21f1-otlp-export/spec.md` 质量门禁 5 偏离登记 | FR-012 · FR-014 · SC-002 · SC-004 |
| **H-6** | **B15F1 → B25F1** | **M4** | **SQLite 检查点真实轮复验**：真实模型轮 MUST 注入 `SqliteSaver.from_conn_string(path)`；记录 `get_tuple` / `get_state` / `get_state_history` / `stream(checkpoints)` 的**实际输出**（持久化往返、历史数量 / 倒序、`tasks` / `interrupts`、事件数与 payload）。本 feature 做**跨 feature 复验（不是替代）**。 | `specs/b15f1-sqlite-saver-state-history/spec.md` 质量门禁 5 合规 | FR-012 · FR-015 · SC-004 |
| **H-7** | **B14F1 → B25F1** | **M4** | **发布前人工验收清单**：B14F1 的 `harness/verification/B14F1/manual-verification.md`（含真实 `MemorySaver` 恢复侧实测）与 `harness/verification/B14F1/acceptance.py` MUST 纳入本 feature 的发布前人工验收清单；**MUST NOT** 回改 B14F1 记录，**MUST NOT** 把「自动验收通过」冒充人工验收。 | `specs/b14f1-checkpointer-memory-saver/spec.md` 下游承接 **D-07** | FR-008 · FR-019 · SC-004 |
| **H-8** | **B16F1 → B25F1** | **M4** | **时间旅行覆盖 + 复验**：专用探针 / 诊断验收脚本 MUST 覆盖历史点重放、`update_state` 覆盖 / 归约、分叉后原历史不变、中断组合；MUST 对 B16F1 的真实模型轮做**跨 feature 复验（不是替代）**；MUST NOT 修改 `target.py`。 | `specs/b16f1-update-state-time-travel/spec.md` 下游承接 **D-02** | FR-015 · SC-003 · SC-004 |
| **H-9** | **B24F1 → B25F1** | **M4** | **发行产物 / 矩阵真实轮 + Y-01 文档记录**：真实模型轮 MUST 覆盖 B24F1 的发行产物与 `COMPAT.md` 声明；迁移说明 / 验收记录 MUST 保留 `Command.goto` 缺省 `()` vs `None` 的既有 **DIFF（Y-01）** 并提示 v1 行为；运行时对齐归 **v2 独立契约修订**。 | `specs/b24f1-packaging-compat-matrix/spec.md` 质量门禁偏离 · **Y-01** | FR-009 · FR-012 · FR-017 · SC-005 |
| **H-10** | **B5F2 → B25F1** | **M4** | **模型工厂钩子**：B5F2 的差分夹具预留「模型工厂」钩子（恒空；非空即显式失败；图规格恒为纯本地节点）⇒ 本 feature MUST 提供 **fake 模型工厂**，并让差分夹具能跑**模型形状**的图规格。本 feature **只新增模型形状入口** `build_model_graph_spec`，**MUST NOT** 放宽 B5F2 既有钩子的拒绝语义。 | `specs/b5f2-sparse-state-read/spec.md` **FR-036 / 裁定 26** | FR-001 · FR-018 · SC-006 |
| **H-11** | **B7F1 → B25F1** | **M4** | **质量门禁 3 / 5 的固定脚本承接**：`target.py` **原样可跑**与**真实模型一轮**在本 feature 前的里程碑物理不可达成 ⇒ 本 feature MUST 承接**双跑验收**（① fake 轮 + ② 真实模型轮），并另做 freegraph 与 LangGraph 的**上游差分跑**（差分佐证，不替代双跑），**MUST NOT** 改动固定脚本任何一行。 | B3F1 **裁定 22** · `specs/b7f1-superstep-loop/spec.md` | FR-001 · FR-011 · FR-018 · FR-020 · SC-001 · SC-005 |

---

## Clarifications

### Session 2026-11-25

- Q: CI 轮如何在不改 `target.py` 的前提下替换模型？ → A: **测试层猴补** `langchain.chat_models.init_chat_model`（返回实现 `invoke()` 的 `FakeModel`），并同时提供等价的外部注入入口（如 `sitecustomize.py`）供固定脚本子进程使用；`import` 后替换 `target.model` / `target.model_with_tools` 仅作**备选**，不作主路径。注入代码 **MUST 只存在于测试 / 验收层**，MUST NOT 成为 `freegraph` 运行时依赖。
- Q: 「双跑」到底指哪两轮？ → A: **① fake 轮（CI 自动化）** 与 **② 真实模型轮（人工）**；此外，为证明「只换包名即可跑通」，本 feature MUST 用同一 fake 输入在 freegraph 与上游 LangGraph 上**同跑并比对**（差分佐证，**不替代**双跑）。
- Q: 退出码如何区分「环境未就绪」与「断言失败」？ → A: **`0 = PASS` / `1 = 断言失败` / `2 = 环境未就绪`**。缺 `freegraph` / 缺 `langchain` / 缺 `IPython` / 缺真实模型凭据或网络均归 **2**；只有「能力已就绪但契约未兑现」才归 **1**。
- Q: 真实模型轮使用哪个厂商 / 端点？ → A: 由**环境显式配置**且仅用于人工轮；本 feature **不实现 provider 矩阵**。验收记录 MUST 写明厂商 / 端点 / 模型标识；凭据缺失或网络受限时 MUST 登记**环境偏离**（继续记录已能实测的部分），**MUST NOT** 用「未验证」替代。
- Q: 零出站如何归因？ → A: socket 夹具只包装 `socket.connect` / `socket.create_connection`，**只记录不阻断**；按 **G27「第一个非标准库帧」** 归因（裁定 19）：从栈顶跳过全部标准库帧，第一个非标准库帧在 `freegraph/` 包内 ⇒ 判「框架出站」，否则判「用户出站」。**只对框架出站断言 = 0**；模型厂商端点、用户显式启用的 OTLP 端点等属**用户出站**，**记录在案但不判失败、不设目标白名单**。
- Q: README 与 `COMPAT.md` 的分工？ → A: **`COMPAT.md` 是唯一权威**的逐符号矩阵；README **只保留**能力处置表、三条承诺、独立实现声明与指向 `COMPAT.md` 的**绝对链接**，**MUST NOT** 复制第二份完整矩阵。
- Q: `diagnostics.py` 的 API 形态以谁为准？ → A: 以 M3 各 feature 已锁定的形态为准：`compile(tracer=TraceSink)`（B19F1）、`FileTraceStore(directory=...)` / `SqliteTraceStore(database=...)` 与 `query(TraceQuery | None) -> list[dict]`（B20F1 / B20F2）、`freegraph.persistence.MemorySaver`（B14F1）、`update_state(config, values, as_node=None) -> RunConfig`（B16F1）、`SqliteSaver.from_conn_string(path)`（B15F1）、`OtlpExporter(endpoint=/exporter=)`（B21F1）。
- Q: 真实模型轮的多个观测 / 持久化组件应如何组织？ → A: **选项 A（混合）**——固定脚本**原样**真实跑一轮，承担 A2 / 零出站 / PNG；另用一份**专用探针脚本**（同一 agent 循环形状、真实模型）承担 trace / OTLP / checkpoint / 时间旅行 / query 过滤证据。这样不改 `target.py`，也避免猴补 `compile` / `invoke` 造成「表面没改、实际改了」的争议。
- Q: 真实模型轮的「用户出站」允许口径应如何判定？ → A: **选项 C（宽松白名单）**——freegraph 是**通用型图框架**，不限定只用于智能体开发；因此**只对框架出站断言 = 0**，用户出站**逐条记录但不判失败**，**MUST NOT** 对用户出站的目标做白名单校验。人工轮仍**记录**实际发生的大模型端点 / OTLP 端点等信息，供追溯，但不作为通过条件。
- Q: 「断网等价性」验证轮应如何实现？ → A: **选项 A（双层）**——默认在进程内禁用 `socket` 连接（可移植、无特权）；Linux CI 若具备 `unshare -n` / 容器网络隔离能力，再加跑一次 OS 级断网作为**增强证据**；不具备时登记**环境偏离**，不判失败。
- Q: 真实模型轮应通过哪种接入方式调用固定脚本硬编码的模型？ → A: **选项 D（环境自适应）**——优先**官方直连**（官方 SDK + 官方环境变量）；受限时允许操作者使用**兼容网关**。验收记录 MUST 写明**实际路径**与原因，**MUST NOT** 把网关写成官方直连；本 feature **不**扩大 provider 矩阵。
- Q: `target.py` 的「只读基准 diff 断言」以什么为基线？ → A: **选项 A（双重基线）**——① 仓库内固定 `target.py` 的 **SHA-256**（测试常量或 `.sha256` 文件），逐内容比对；② CI 再与**基线 ref**（如 `origin/main`）做 `git diff`。两者都过才算；**MUST NOT** 只依赖 `git diff HEAD`（无法发现已提交篡改）。
- Q: 立项书 §4.2 S4 / §9.2 原写 `messages` 长度 = 3，与固定脚本实际行为不符，如何处理？ → A: **以 4 为准**（`HumanMessage` + `AIMessage(tool_call)` + `ToolMessage` + 最终 `AIMessage`；`SystemMessage` 不进入状态）。**立项书 §4.2 S4 / §9.2 已事实性更正为 4**，并注明「3 只是 System + AI + Tool 的三点投影」；本决策由发起者 2026-11-25 确认。
- Q: 两个 `acceptance.py` 的职责如何区分？ → A: `harness/demo/acceptance.py` = **四组验收脚本（graph_core / agent_loop / visualization / diagnostics）的编排器**；`harness/verification/B25F1/acceptance.py` = **B25F1 一键验收**（A1/A3/A4/A5，`--real` 跑 A2）。spec / plan / tasks MUST 使用全路径，MUST NOT 用裸 `acceptance.py` 指代。
- Q: 零出站的发起方归因以哪条规则为准？ → A: **G27 的「第一个非标准库帧」规则**（裁定 19）：从栈顶向下跳过全部标准库帧，第一个非标准库帧在 `freegraph/` 包内 ⇒ 框架出站；否则用户出站。spec / plan / tasks MUST 统一该口径。
- Q: `diagnostics.py` 与立项书「验收脚本集四组」如何对齐？ → A: **四组 = graph_core / agent_loop / visualization / diagnostics**；`diagnostics.py` 是其中**第四组**（不另计为「四组之外」），`harness/demo/acceptance.py` 是编排器、自身检查计入退出码。立项书 / README 的旧表述按本 spec 落成此定义（立项书已于 B25F1 同批修订；README 由 T039 修订）。
- Q: 立项书原写「人工轮允许模型厂商端点一条，断言除该条外为空」，与已定的用户出站口径冲突，如何处理？ → A: **以本 spec 的 C 口径为准**——freegraph 是通用型图框架；只断言**框架出站 = 0**，用户出站**逐条记录、不判失败、不设目标白名单**。**立项书 §9.2 / D12 与宪法 v1.18.0 已同步更新**，把「允许一条」改为「记录在案、不作为通过条件」。

### Session 2026-12-18

- Q: 最终验收载体的落点形态与 CI 接线——在既有 `harness/verification/B25F1/acceptance.py` 上增量扩展，还是新增独立脚本，还是只做文档层闭合？(Q1) → A: **选项 A（既有入口增量扩展）**——保留 DEP / A1–A5 既有含义与退出码 `0/1/2`，新增终验闸口（A6… 或 V 系列 · 编号在增量节写死）：① 最终 API 面矩阵核验（同步 + async + 计数/冻结面）；② 既有各 feature 验收资产聚合复验（按可用性 skip / 环境偏离纪律）；③ GAP-1…GAP-5 闭合项；④ 证据/文档守卫。CI 走 `--skip-real` 快速档，人工/发布走完整档；`harness/demo/acceptance.py` 四组编排器职责保持不变（是否增组留给 plan 定）。不新增正式 G 门禁编号；`target.py` 零改动。
- Q: 最终 API 面覆盖口径怎么定——分层覆盖、统合大探针重写全覆盖，还是只补 async 与新 feature？(Q2) → A: **选项 A（分层覆盖）**——① 全量 pytest + 差分 + 既有 per-feature acceptance（B30F1 A1…A10 / B31F1 / B27F1 / B29F1 / B35F1 等）作为能力证据（直接消费，不重写）；② 新增一份最终面矩阵测试/探针（同步 + async 关键 API 冒烟 + 公开计数/冻结面 + 文档 marker）；③ GAP-1…GAP-5 闭合表逐条复验；不为每个 API 重写实现级测试。与上游 owner 的验收资产零重复、宽度够且成本可控。
- Q: 增量终验的真实模型轮口径——保留历史签字不强制新跑、必须重新跑一轮真实模型覆盖新 API，还是仅复用历史不设扩展？(Q3) → A: **选项 B（强制新真实模型轮 · 发起者拍板「必须真实，不要偷懒」）**：增量终验 MUST 重新执行一轮真实模型轮，覆盖新交付 API 面（async / 子图 / Store / 节点策略 / OTLP 等中模型相关路径）；**无可复用的本轮实测证据即不得宣布增量验收通过**（既有 2026-11-26 A2 签字仅作历史事实保留、不豁免本增量）。真实轮组织沿用 FR-012 两段式纪律（固定脚本段不改 `target.py` + 专用探针段注入新能力组件）；无凭据 / 网络受限时 MUST 登记**环境偏离**（写明已完成与未完成范围），且**偏离即阻断增量验收通过**（区别于条件增强项的豁免）；上游已显式登记「真实模型轮不适用（无模型依赖）」的能力（B27F1/B28F1/B29F1/B30F1 等）仍逐项引用该登记 + 消费其既有证据，不重复造轮。B21F1 / B35F1 的 OTLP 真实轮义务按 H-5 既有承接消费并在本轮真实轮中一并覆盖。
- Q: GAP-4（IDE / RPA 可调用钩子）与 B34F1 文档 Feature 的边界怎么划？(Q4) → A: **选项 A（只验运行期可调用面证据）**——B25F1 终验只验「运行期可调用面 + 事件流 + fan-out 5 键可重建证据」的既有证据消费 + 矩阵断言（`stream` 7 mode / `stream_events` / `astream` / `astream_events` / `stream(mode="tasks")` 不内联描述符 / `PregelTask.id`/`path` ↔ `TraceRecord.task_id` 的 `fanout` 关联公式 / `TraceRecord.fanout` 必填 5 键 + 可选 `producer_node`）；**文档 / JSON schema / 示例 / B34F1 本体判据留给 B34F1（步 30）**；GAP-4 在 B25F1 记「运行期可调用面已闭合 · 文档级 owner = B34F1」。不在 B25F1 写 B34F1 实现义务，不从闭合表移除 GAP-4。
- Q: 分析轮 IN-04——A10 在 `--real` 档未就绪（rc=2 · 无凭据/断网）时，`acceptance.py` 整体退出码怎么定？ → A: **选项 A**：`--real` 档 A10 rc=2 ⇒ 整体退出码 **2**（环境未就绪，非 0）且不折叠为 0/PASS（A10 单列特判，区别于既有 `main()` 的 `env_only` 聚合）；`--skip-real` 档 A10 不计入判定；A10 rc=1 ⇒ 整体退出码 1（§5.1 第 5 条）。
- Q: 分析轮 IN-05——A7 聚合复验时上游 acceptance 输出含 SKIP 如何判定？ → A: **选项 A**：解析 SKIP / 跳过计数记入 skip / 环境偏离台账并写入聚合表；**通过 = 退出码 0 + 无 FAIL + 总判词 PASS**；SKIP 不算失败但 MUST 显式可见（MUST NOT 被 PASS 子串掩盖）。
- Q: 分析轮 IN-06——A6「边界登记 marker 核对」的权威落点？ → A: **选项 A**：`final_surface.py` 内置 6 条边界常量，核对 `src/freegraph/contracts/runtime.py` · `src/freegraph/contracts/run_stream.py` · `COMPAT.md` 既有注记（缺失 ⇒ A6 失败 · 见 §3.3 marker 锚点）。
- Q: 分析轮 IN-07——plan 零改动清单含「其他 feature 的 spec」与 T077 消费注记冲突怎么定？ → A: **选项 A**：保留 T077「视需要」终验消费注记（只增不改判据、不重复销账），从 plan I-2 零改动清单移除「其他 feature 的 spec」。

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - CI 自动跑通验收基线 (Priority: P1)

作为项目发起者，我希望每次提交 CI 都自动用 **fake 模型**原样跑一遍固定脚本，从而**回归不退化**。

**Why this priority**: 这是 MVP 的**最终自动化判据**（A1 / A5）。它同时守住「固定脚本零修改」与
「工具循环 / C4 / C8 语义不被静默破坏」，是 v1.0 收口的基石。

**Independent Test**: 在干净环境执行 CI 验收任务 → 固定脚本退出码 0 →
断言 `messages` 长度 == 4、`llm_calls == 2`、工具结果 == 7、返回状态含 `messages` 与 `llm_calls`
两个键；再断言 `target.py` 的双重基线通过（SHA-256 一致 + 基线 ref diff 为空）。

**Acceptance Scenarios**:

1. **Given** 干净环境与已安装的 `freegraph` / `langchain`，**When** CI 用 fake 注入原样执行
   `harness/demo/target.py`，**Then** 脚本退出码为 0，且四条固定断言点全部成立。
2. **Given** 同一 fake 注入，**When** 检查导入链，**Then** `freegraph` 运行时从未 import
   `langchain` / `langchain_core`（注入只发生在测试 / 验收层）。
3. **Given** 仓库工作树，**When** 按双重基线检查 `harness/demo/target.py`（SHA-256 + 基线 ref diff），
   **Then** 两者均一致 / 为空。

---

### User Story 2 - 人工用真实模型跑一遍 (Priority: P1)

作为项目发起者，我希望在**真实模型**上再跑一遍，确认端到端真实行为（不只是 fake）。

**Why this priority**: 宪法原则 V 规定人工验收是**最终验收标准**；fake 只能证明契约形状，
不能证明真实 provider 的端到端行为。

**Independent Test**: 在登记的环境（OS / Python / 依赖 / 环境变量清理方式）里配置真实模型凭据，
**两段式**组织：① 原样执行固定脚本（A2 / 零出站 / **B23F1 PNG 实测**）；② 用专用探针脚本
（同一 agent 循环形状、真实模型）注入 B15F1 / B16F1 / B20F1 / B20F2 / B21F1 要求的可观测 /
持久化组件，并记录各自实测证据。两段均在同一个登记环境内完成。

**Acceptance Scenarios**:

1. **Given** 一个可用的真实模型端点，**When** 原样执行固定脚本，**Then** 脚本退出码 0，
   `messages` / `llm_calls` / 工具结果与 fake 轮的契约断言一致，且**实际输出非空**并写入验收记录。
2. **Given** 真实模型轮，**When** 查看验收记录，**Then** 「框架出站」为 **0**，用户出站逐条记录；
   记录**写明**实际发生的大模型端点（以及用户启用的 OTLP 端点，若启用），但不以其目标作为通过条件。
3. **Given** 真实模型凭据缺失或网络受限，**When** 执行人工轮，**Then** 记录登记**环境偏离**
   （含已完成与未完成的范围），**MUST NOT** 写「未验证」或「符合预期」替代实测。
4. **Given** 真实模型轮注入 `FileTraceStore` / `SqliteTraceStore`（**两次独立运行**）/
   `OtlpExporter` / `SqliteSaver`，**When** 查看记录，**Then** 各组件均附**非空实测输出**
   （文件数 / 行数 / `query()` 结果条数与 `json.dumps` / span 数 / 历史条目等），并注明来源。

---

### User Story 3 - 能证明 freegraph 自己没有偷偷联网 (Priority: P1)

作为用户，我希望能拿到「框架出站 = 0」的可判定证据。

**Why this priority**: 「零出站」是三条对外承诺之一；没有可判定证据，它就只是口号。

**Independent Test**: 运行**只观测不阻断**的 socket 监测夹具，按 G27「第一个非标准库帧」归因；
断言「框架出站」计数 == 0；用户出站逐条记录但不判失败。

**Acceptance Scenarios**:

1. **Given** fake 轮与依赖断言轮，**When** 查看监测记录，**Then** 「框架出站」条目数为 **0**。
2. **Given** 真实模型轮，**When** 查看监测记录，**Then** 「框架出站」为 **0**；用户出站**逐条记录**
   且可以指向任意目标（freegraph 是通用型图框架，**MUST NOT** 对用户出站设目标白名单），
   记录中写明实际发生的大模型端点 / OTLP 端点等信息。
3. **Given** 监测夹具运行期间，**When** 用户节点发起连接，**Then** 连接被**放行**（夹具不阻断），
   仅被记为用户出站，且**不判失败**。

---

### User Story 4 - 从 LangGraph 迁过来的人知道要改什么 (Priority: P2)

作为 LangGraph 用户，我需要一份迁移说明（哪些 API 同名、哪些要改、差异在哪）。

**Why this priority**: 迁移说明是 v1.0 对外可用性的最后一公里；缺失会让「兼容目标」无法落地。

**Independent Test**: 打开 `harness/proposals/更名与迁移说明.md` 的迁移章节与最终 README，
逐项核对同名 API、需改 API、已知差异（含 `Command.goto` 的 **Y-01**）、`COMPAT.md` 链接。

**Acceptance Scenarios**:

1. **Given** 一位 LangGraph 用户，**When** 阅读迁移说明，**Then** 能区分「同名直接可用」、
   「同名但行为有差异」、「需改写」三类，并知道去 `COMPAT.md` 查逐符号细节。
2. **Given** 迁移说明与验收记录，**When** 搜索 `Command.goto`，**Then** 能找到
   `()` vs `None` 的既有 **DIFF（Y-01）** 及 v1 行为提示。
3. **Given** 最终 README，**When** 查找兼容矩阵，**Then** 只看到能力处置表与
   `COMPAT.md` 的**绝对链接**，没有第二份完整逐符号矩阵。

---

### Edge Cases

- **`target.py` 含 `IPython.display` 导入**：缺 `IPython` 时属**环境未就绪（退出码 2）**，
  MUST NOT 判断言失败，也 MUST NOT 修改脚本规避。
- **`init_chat_model` 注入时机**：固定脚本在导入期即解析 `langchain.chat_models`；
  注入 MUST 在其导入前生效（子进程 / `sitecustomize` / conftest 顺序），否则会退化为真实网络调用。
- **fake 只产出文本、不产出 `tool_calls`**：判失败——验收基线会退化为「单轮无工具」，
  无法覆盖工具循环 / C4 / C8。
- **fake 输出序列不足 2 轮**：判失败（第 1 轮 `tool_call` → 第 2 轮最终答案，缺一不可）。
- **fake 的 `tool_call.id` 缺失或与 `ToolMessage.tool_call_id` 不匹配**：判失败。
- **工具结果不是 7**：判失败（`add(3, 4)` 的期望值）。
- **`messages` 长度不是 4**：判失败（初始 HumanMessage + AIMessage(tool_call) + ToolMessage + 最终 AIMessage）。
  **口径自查（上游已定）**：`SystemMessage` 只进入模型输入、**不进入状态**（固定脚本的
  `MessagesState.messages` 用 `operator.add` 累积）⇒ 简报中的「3（System + AIMessage(tool_call) +
  ToolMessage）」是**三点投影**，不是最终状态长度；长度断言 MUST 以上游实测的 **4** 为准。
- **`invoke()` 只返回 `messages` 而缺 `llm_calls`（或反之）**：判失败（完整状态契约）。
- **注入顺带替换路由函数 / 改写其返回值**：判失败（违反 H-1 正交性）。
- **监测夹具改成「拦截」**：判失败——宪法原则 V 要求**只观测不阻断**；用户节点正常出网不得被阻断。
- **把模型厂商端点误判为框架出站**：MUST 按 G27「第一个非标准库帧」归因；误判会导致真实轮假红。
- **对用户出站目标做白名单校验**（只要不是大模型端点就判失败）：违反 A3 口径 ⇒ 判实现错误；
  freegraph 是通用型图框架，用户出站只记录、不判失败、不设目标白名单。
- **真实轮无凭据 / 断网**：登记**环境偏离**；不得把「未跑到」写成「通过」。
  若真实模型轮**完全无法执行**（既无官方直连凭据、也无可用兼容网关），本 feature **MUST NOT**
  宣布完成——A2 是硬判据。环境偏离只豁免**条件增强项**（如 OS 级断网）或**已完成的子项**，
  **不豁免真实模型轮本身**（宪法原则 V）。
- **`LANGSMITH_*` 残留**：三轮（⓪ 依赖断言 / ① CI / ② 人工）MUST 在**清空全部 `LANGSMITH_*`**
  的干净环境下进行；未清空判环境未就绪。
- **断网等价性轮**：进程内禁用 `socket` 连接时核心用例 MUST 全绿；若某用例偷偷出网 ⇒ 暴露为失败。
  OS 级断网（`unshare -n` / 容器网络隔离）属**条件增强**：环境不具备时登记环境偏离，
  MUST NOT 把「跑不了 OS 级」写成「没验证」，也 MUST NOT 因此判失败。
- **`harness/demo/acceptance.py` 缺 `diagnostics.py`**：编排器 MUST 将 diagnostics 纳入并通过；
  缺失判失败而非跳过。
- **单组脚本能跑、编排器不能跑**：判失败——验收以编排器退出码为准。
- **退出码把「环境未就绪」压成「断言失败」**：判失败（0 / 1 / 2 必须可区分）。
- **`target.py` 被格式化 / 换行 / 注释改动**：即使语义不变，SHA-256 或基线 ref diff 不一致 ⇒
  判失败（只读基准）。
- **只靠 `git diff HEAD` 检测 `target.py`**：只能发现未提交改动，已提交篡改会漏检 ⇒ 判实现错误；
  MUST 使用「SHA-256 + 基线 ref diff」双重基线。
- **基线 ref 不可用**（浅克隆 / 无 `origin/main`）：MUST 明确登记环境偏离并保留 SHA-256 断言，
  MUST NOT 静默跳过或把「无法比较」当成「通过」。
- **README 重新引入完整兼容矩阵**：判失败（`COMPAT.md` 唯一权威）。
- **README 的 `COMPAT.md` 用相对路径**：判失败（PyPI 落地页会 404，必须绝对 URL）。
- **验收记录用「符合预期」替代实测输出**：判失败（证据门禁）。
- **把兼容网关写成官方直连**：判失败（证据门禁）；记录 MUST 写明实际接入路径与原因。
- **真实轮顺带扩大 provider 矩阵**（例如声称支持多家后端）：判失败；本 feature 只验证**一条**
  环境显式配置的接入路径。
- **把自动 acceptance 通过冒充人工验收**：判失败（原则 V；B14F1 记录不可回改）。

---

## Upstream Parity *(mandatory — 宪法 v1.9.0 原则 XI「上游优先」)*

**Upstream version**: `langgraph` **1.2.11**（`pyproject.toml` 钉死 · 差分夹具核实版本）·
`langgraph` **1.2.19**（兼容矩阵既有行引用版本，仅复述）·
`langchain-core` **1.6.3 / 1.7.6** · `langchain` v1（固定脚本自身依赖，测试 / 人工轮使用）
（取证于 2026-11-05 / 2026-11-06 / 2026-11-24 / 2026-11-25）

> **版本口径（MUST）**：差分测试与新增行统一以 **`langgraph==1.2.11`** 为准；换版本 MUST
> 重新核实全部锚点。本 feature **不新增运行时行为**，因此本节聚焦于**固定脚本所依赖的
> 上游语义**与**验收方法**是否忠实；每行锚点以本仓库 `harness/demo/target.py` 的实际行号为准。

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | 固定脚本 18 项 API 元素 | `harness/demo/target.py` 第 22-23 / 26-29 / 33-63 / 69 / 73-80 / 86-101 / 109-117 / 126-137 / 142-158 / 163 / 166-170 行；裁定见 `harness/reports/Q3-LangGraph的开源边界.md` §3.4 | 7 项同名同签名 + 1 项方法名同名（PNG 占位）+ 10 项行为等价 / 原样承载（逐项见 B24F1 的 18 项覆盖表） | SAME / DIFF | #13 PNG 占位为 DIFF（B23F1）；#14–#18 不属 freegraph 范围，原样承载 |
| P-02 | 工具调用循环语义（`llm_calls` / 工具结果 / 消息累积） | 上游 Quickstart 同款循环；`langgraph/graph/state.py:131` / `:928` / `:1177-1188`；`langgraph/pregel/main.py:3783` | B7F3 / B8F1 / B9F1 已交付；`state.get('llm_calls', 0)` 为普通 dict 读取 | SAME | — |
| P-03 | 条件边 fresh 读（C8） | `langgraph/graph/state.py:982-989` | 条件边路由对最新 state 求值；`tool_calls` 真值判定为鸭子类型 | SAME | H-1：fake 注入 MUST 与路由函数正交 |
| P-04 | `get_graph(xray=True).draw_mermaid_png()` | `langgraph/pregel/main.py:845`；上游默认经 `langchain_core` 请求 `mermaid.ink` | v1.0 返回合法占位 PNG（零出站、离线不阻断）；真实渲染归 v2.0 | DIFF | 零出站硬约束；B23F1 已登记（本 feature 只实测记录） ⚠️ **2026-12-18 增量替代（拆分而不删）**：B23F1 已于 2026-12-17 交付**真实 PNG**（`draw_mermaid_png()` 内容相关 · 零参 · 占位退役 · B33F1 渲染内核）⇒ 本行「占位 PNG / 真实渲染归 v2.0」保留为**历史口径**，现行口径按增量节 **H-17 / FR-028** 实测 |
| P-05 | 模型工厂 / fake 注入 | **无上游同名物**（验收方法自研） | 测试层猴补 `init_chat_model` + `FakeModel`；仅测试 / 人工轮使用 | SAME（对脚本兼容性）/ DIFF（方法自研） | 不改变上游脚本；注入不改运行时 |
| P-06 | 零出站观测方法 | **无上游同名物**（宪法原则 V 自研） | socket 只观测不阻断 + **G27「第一个非标准库帧」归因**；仅对框架出站断言 0 | DIFF（方法自研） | 属原则 XI「必须自研区」③「上游没有的能力」 |
| P-07 | `Command.goto` 缺省值（迁移文档事实） | `langgraph/types.py:821-840` | freegraph `None`（上游 `()`） | DIFF（**Y-01**） | 既有成功路径差异；B24F1 已登记，本 feature 在迁移说明 / 验收记录**保留**并提示 v1 行为；对齐归 v2 |

### 差分场景组 *(mandatory)*

> 本 feature **不新增运行时行为**，但宪法原则 XI 的可验证出口仍是**差分场景组**。
> 本组用于证明「固定脚本只换包名即可跑通」与「fake 轮 / 真实轮的契约断言成立」。
> `B25F1-D-01…D-04` 默认落在 `tests/differential/test_b25f1_final_acceptance.py`；
> **D-04 的模型工厂断言**落在 `tests/differential/test_b25f1_model_factory.py`；
> **D-03 是只读基准守卫**（非上游差分场景，可复用 T010 的断言）。
> 上游缺席即 `pytest.skip`，沿用 B5F2「缺席即 skip」纪律。

| # | 场景 | 断言（节点序列 / 最终状态 / 失败与否） | 判词 |
|---|---|---|---|
| **B25F1-D-01** | 同一 fake 输入在 freegraph 与 LangGraph 上跑固定脚本 | 节点序列 / `messages` 长度 == 4 / `llm_calls` == 2 / 工具结果 == 7 / 最终状态键集一致 | SAME |
| **B25F1-D-02** | 工具循环 · C4 · C8 回归 | 第 1 轮产生 `tool_calls` → 工具节点执行 → 第 2 轮文本答案；`state.get('llm_calls', 0)` 与条件边 fresh 读均正确 | SAME |
| **B25F1-D-03** | 固定脚本只读基准（守卫） | `harness/demo/target.py` 双重基线通过（SHA-256 一致 + 基线 ref diff 为空） | SAME（零改动） |
| **B25F1-D-04** | 新增模型形状入口（`build_model_graph_spec`） | 经 `build_model_graph_spec(..., model_factory=fake_factory)` 注入后，差分夹具能跑**模型形状**的图规格；`build_graph_spec` 的纯本地规格在 `model_factory` 非空时仍 `GraphSpecError` | SAME |

> **B5F2 钩子口径（H-10）**：B5F2 交付时模型工厂钩子恒空 ⇒ 非空即**显式失败**；
> 本 feature **不改该旧钩子**，而是新增 `build_model_graph_spec` 承载模型形状规格 ⇒
> MUST NOT 让旧钩子在模型形状下重新变成「恒空即通过」。

### 偏离登记 *(仅限三类 · 其余一律照抄)*

> **本 feature 不新增任何运行时 / 契约 / 持久化 / 可观测偏离**（不修改 `src/freegraph/`）。
> 下表登记的是**验收方法层**的自研点与**既有**成功路径差异的记录义务；后者不属三类，
> 仅因本 feature 被具名承接而**复述**（不占新编号、不改判据）。

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| X-01 | 必须自研区（上游没有的能力） | 零出站观测夹具 / fake 注入机制（仅测试与验收层，非运行时） | 上游无同名物；`target.py` 只读，只能靠外部注入；观测必须「只观测不阻断」 | 本 feature（B25F1）· 不新增门禁编号 |
| — | 既有成功路径差异（非「更严」· 仅复述） | **Y-01** `Command.goto` 缺省 `()` vs `None` | B24F1 已登记；本 feature **只记录 Y-01、不改运行时** | 运行时对齐归 **v2 独立契约修订**；**Y-01 的文档承接 = 本 feature** |

> **Y-02 / Y-03** 由 **B24F1 自登记**，本 feature **不承接、不复述**；仅 **Y-01** 的文档记录由本 feature 承接。

### 破冻结面的回溯修订清单 *(若有)*

| 冻结面 | 回溯修订位置 | 冻结断言处置 | 追认 |
|---|---|---|---|
| `tests/differential/spec_builder.py`（B5F2 / B8F1 差分夹具） | **只增** `build_model_graph_spec(...)`（FR-018 / SC-006，H-10）；`build_graph_spec` 的纯本地 `model_factory` 非空拒绝语义**不变** | B8F1 A10「零改动清单」把 `spec_builder.py` 从零改动文件移出，改由 `tests/differential/test_differential.py` 的既有拒绝语义测试保护（**只增不改**） | B25F1（H-10）· 发起者 2026-11-25 |
| 其余冻结面 | `src/freegraph/**` / `harness/demo/target.py` / 契约 / 门禁判据**零改动** | — | — |

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001（fake 模型注入）**：系统 MUST 提供 **fake 模型注入**（猴补
  `langchain.chat_models.init_chat_model` 并返回实现 `invoke()` 的 `FakeModel`），且注入只存在于
  测试 / 验收层；**MUST NOT** 修改 `harness/demo/target.py`；注入机制 MUST 与路由函数**正交**
  （MUST NOT 只对节点生效、MUST NOT 改写路由函数返回值语义）。
- **FR-002（fake 能力与固定输出序列）**：fake MUST 能产生 `tool_calls`，并按固定 **2 轮**序列返回：
  ① 第 1 轮 `tool_calls=[{name:'add', args:{'a':3,'b':4}, id:'call_1'}]`；
  ② 第 2 轮最终文本答案（与脚本的「Add 3 and 4.」对齐）。
- **FR-003（固定断言点）**：CI 验收 MUST 断言：`messages` 长度 == 4（初始 HumanMessage +
  AIMessage(tool_call) + ToolMessage + 最终 AIMessage；`SystemMessage` 只进入模型输入、不进入状态）、
  `llm_calls` == 2、
  工具结果 == 7、`invoke()` 返回完整状态（含 `messages` 与 `llm_calls` 两个键）。
  任一不成立 ⇒ 退出码 1。
- **FR-004（零出站监测夹具）**：系统 MUST 提供**只观测、不阻断**的零出站夹具：
  包装 `socket.connect` / `socket.create_connection` 以记录目标与调用栈，**放行**所有连接；
  按 **G27「第一个非标准库帧」** 归因（裁定 19）：从栈顶跳过全部标准库帧，第一个非标准库帧
  在 `freegraph/` 包内 ⇒ 「框架出站」，否则「用户出站」；**只对框架出站断言 = 0**；
  用户出站**逐条记录但不判失败**，且 **MUST NOT** 对其目标做白名单校验
  （freegraph 是**通用型图框架**，不限定只用于智能体开发）。
- **FR-005（断网等价性）**：系统 MUST 提供**断网等价性**验证轮，采用**双层**实现：
  ① **进程内层（必做）**——在进程内禁用 `socket` 连接，核心用例（fake 轮 / `graph_core` /
  `agent_loop` / `visualization` / `diagnostics`）MUST 全绿；
  ② **OS 级（条件增强）**——Linux CI 若具备 `unshare -n` / 容器网络隔离能力，MUST 再加跑一次
  OS 级断网并记录结果；不具备该能力时 MUST 登记**环境偏离**，MUST NOT 因此判失败。
- **FR-006（diagnostics.py）**：系统 MUST 补齐 `harness/demo/diagnostics.py`，覆盖
  trace / checkpoint / 时间旅行的可诊断性验收，并纳入 `harness/demo/acceptance.py` 编排。
- **FR-007（退出码与编排）**：`harness/demo/acceptance.py` MUST 编排**四组验收脚本**
  （`graph_core` / `agent_loop` / `visualization` / `diagnostics`）并全绿；target fake 步作为
  **A1 独立步骤**运行，**不计入四组**。`harness/verification/B25F1/acceptance.py` 是
  **B25F1 一键验收入口**（A1/A3/A4/A5，
  `--real` 跑 A2），**不替代**前者。两者退出码约定 **`0 = PASS` / `1 = 断言失败` /
  `2 = 环境未就绪`**，三者 MUST 可区分。
- **FR-008（人工验收记录）**：系统 MUST 产出
  `harness/verification/B25F1/manual-verification.md`，含五要素：验证环境（OS / Python / 依赖 /
  环境变量清理方式）、验证步骤、**实际输出**、结论、遗留问题；并附三项附件：
  ① 依赖断言轮输出；②「框架出站 = 0」监测记录；③ 反向断言结果。
  记录中的事实 MUST 带来源；遗留问题 MUST 逐条列出。
- **FR-009（迁移说明）**：系统 MUST 交付**迁移说明**（LangGraph → freegraph 的差异清单），
  至少区分「同名直接可用 / 同名但行为有差异 / 需改写」三类，并保留 **Y-01** 的 v1 行为提示；
  逐符号细节 MUST 指向 `COMPAT.md`，MUST NOT 复制完整矩阵。
- **FR-010（最终 README）**：系统 MUST 交付最终 README：快速上手 + 三条对外承诺
  （零账号（含零 license key） / 零出站 / 零第三方运行时依赖）+ 能力处置表 + 独立实现声明；
  README MUST 保留 **`COMPAT.md` 唯一权威矩阵的绝对链接**
  （`https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md`），
  **MUST NOT** 重新引入完整兼容矩阵。
- **FR-011（固定脚本零改动 · 双重基线）**：CI MUST 以**双重基线**断言 `harness/demo/target.py`
  未被修改：① **内容真值**——仓库内固定其 **SHA-256**（测试常量或 `.sha256` 文件），逐内容比对；
  ② **历史真值**——与**基线 ref**（如 `origin/main`）做 `git diff`，结果 MUST 为空。
  两者都过才算通过；**MUST NOT** 只依赖 `git diff HEAD`（无法发现已提交篡改）。
  任何格式化 / 换行 / 注释改动同样判失败。
- **FR-012（真实模型轮证据与组织形态）**：真实模型轮 MUST 采用**两段式**组织：
  ① **固定脚本段**——原样跑通 `target.py`，承担 A2 / 零出站 / PNG 证据；
  ② **专用探针段**——用一个同一 agent 循环形状、真实模型的专用脚本，注入 B15F1 / B16F1 /
  B20F1 / B20F2 / B21F1 要求的可观测 / 持久化组件并产出对应证据。
  **MUST NOT** 通过猴补 `compile` / `invoke` 把组件塞进固定脚本段（避免「表面没改、实际改了」）。
  两段均 MUST 记录**实际输出**（非「符合预期」）：模型标识 / 端点、**接入路径**（官方直连 /
  兼容网关）、最终消息、工具结果、结论；框架出站 MUST == 0，用户出站**逐条记录但不判失败**。
  接入方式 MUST **优先官方直连**；受限时 MAY 使用兼容网关，但记录 MUST 写明实际路径与原因，
  **MUST NOT** 把网关写成官方直连，也 **MUST NOT** 因此扩大 provider 矩阵。
  若兼容网关需要 `base_url`，MAY 在真实轮**外部包装** `init_chat_model` 仅做接线；
  该包装 MUST NOT 伪造模型输出，且 MUST 在验收记录中写明（`target.py` 仍零改动）。
  凭据 / 网络受限时 MUST 登记**环境偏离**，MUST NOT 用「未验证」替代；
  环境偏离 MUST 写明已完成与未完成范围。
- **FR-013（承接 B20F1 / B20F2 · trace 实测）**：真实模型轮 MUST **分别（两次独立运行）**注入
  `FileTraceStore(directory=...)` 与 `SqliteTraceStore(database=...)`，记录 JSONL 证据
  （文件数 / `kind="span"` 行 / `kind="trace_record"` 行 / 模型 span `parent` 指向节点 span /
  C23 四项关联键）与两者 `query()` 的四类过滤 / 组合 / 空过滤器实际输出
  （结果条数 + `json.dumps` 证据）。
- **FR-014（承接 B21F1 · OTLP 实测）**：真实模型轮 MUST 显式构造并注入 `OtlpExporter`
  （`endpoint=` 或 `exporter=`），记录实际导出证据（接收端 / span 数 / `name` / `trace_id` /
  `parent` / `gen_ai.*` 属性）；用户显式启用的 OTLP 端点**不计入框架出站**。
- **FR-015（承接 B15F1 / B16F1 · 持久化与时间旅行）**：真实模型轮 MUST 在**专用探针段**注入
  `SqliteSaver.from_conn_string(path)` 并记录 `get_tuple` / `get_state` / `get_state_history` /
  `stream(checkpoints)` 的实际输出；专用探针 / 诊断验收脚本 MUST 覆盖历史点重放、
  `update_state` 覆盖 / 归约、分叉后原历史不变、中断组合；对 B15F1 / B16F1 的真实轮做
  **跨 feature 复验（不是替代）**。上述覆盖 MUST NOT 通过猴补 `compile` / `invoke` 塞进固定脚本段。
- **FR-016（承接 B23F1 · PNG 实测）**：fake 轮与真实轮 MUST 记录 `draw_mermaid_png()` 的实际输出
  （返回类型 / 字节数 / PNG 结构判据结果 / 框架出站 = 0），MUST NOT 写「符合预期」替代实测。
  **增量注记（2026-12-18）**：现行 `draw_mermaid_png()` 为**真实渲染**（B23F1 2026-12-17 交付 ·
  占位退役）⇒ 实测按真实 PNG 口径（内容相关 · 零出站仍成立）；旧记录中 173 字节占位输出为
  **历史事实**（A-10 保留 · MUST NOT 回改）。
- **FR-017（承接 B24F1 · 发行产物与 Y-01）**：真实模型轮 MUST 覆盖 B24F1 的发行产物与
  `COMPAT.md` 声明（基础安装零依赖、`[otlp]` 唯一 extra、纯度门禁通过等）；迁移说明与验收记录
  MUST 保留 **Y-01**（`Command.goto` 缺省 `()` vs `None`）并提示 v1 行为；运行时对齐归 v2。
- **FR-018（承接 B5F2 / B7F1 · 模型工厂与上游差分跑）**：系统 MUST 提供 fake 模型工厂，
  并**经新增入口** `tests/differential/spec_builder.py::build_model_graph_spec(..., model_factory=...)`
  让差分夹具能跑**模型形状**的图规格；**MUST NOT** 放宽 `build_graph_spec` 的纯本地
  `model_factory` 非空拒绝语义（B5F2 FR-036 / 裁定 26 保持不变）。
  系统 MUST 在 freegraph 与 LangGraph 上**同跑并比对**固定脚本（**上游差分跑**；节点序列 /
  最终状态），证明「只换包名即可跑通」；MUST NOT 修改仓库内固定脚本。
  **LangGraph 侧的运行方式** MUST 在验收记录中注明，且 MUST 属于以下两类之一：
  ① 在**临时目录**生成只替换包名的副本后执行；② 用**运行时模块别名**把 `freegraph` 指向
  `langgraph` 后执行。两类都 MUST 保证仓库内 `target.py` 零改动。
- **FR-019（承接 B14F1 · 发布前人工验收清单）**：发布前人工验收清单 MUST 纳入
  B14F1 的 `harness/verification/B14F1/manual-verification.md`（含真实 `MemorySaver` 恢复侧实测）
  与 `harness/verification/B14F1/acceptance.py`；**MUST NOT** 回改 B14F1 记录，
  **MUST NOT** 把自动验收通过冒充人工验收。
- **FR-020（依赖红线与反向断言）**：freegraph 自身依赖闭包 MUST NOT 含 `langsmith` /
  `langchain*` / `langgraph*`；运行期 `sys.modules` MUST NOT 出现 `langchain` / `langchain_core`
  （CI 静态扫描 + 运行时检查）；该反向断言 MUST 作为交付证据写入验收记录。
- **FR-021（干净环境）**：三轮验收（⓪ 依赖断言轮 / ① CI 轮 / ② 人工轮）MUST 在
  **清空全部 `LANGSMITH_*`** 的干净环境下进行；验收记录 MUST 写明清空方式。
- **FR-022（不新增运行时改动）**：本 feature MUST NOT 修改 `src/freegraph/` 的运行时 / 契约 /
  持久化 / 可观测语义；MUST NOT 新增门禁编号；MUST NOT 放宽任何既有判据。

### Key Entities *(include if feature involves data)*

- **固定脚本（只读基准）**：`harness/demo/target.py`；LangGraph Quickstart 的机械替换版，
  动它即违反宪法原则 III；验收以**双重基线**为准（SHA-256 一致 + 基线 ref diff 为空）。
- **Fake 模型**：测试 / 验收层的模型替身；必须实现 `invoke()`、能产生 `tool_calls`，
  并按固定 2 轮序列返回；不得成为运行时依赖。
- **固定输出序列**：第 1 轮 tool_call（`add(3, 4)`，`id='call_1'`）→ 第 2 轮最终文本答案。
- **固定断言点**：`messages` 长度 == 4（System 不进入状态）、`llm_calls` == 2、工具结果 == 7、完整状态含两键。
- **零出站监测记录**：按「框架出站 / 用户出站」归因的连接记录；只对框架出站断言 0。
- **人工验收记录**：`harness/verification/B25F1/manual-verification.md`；五要素 + 三附件。
- **迁移说明**：LangGraph → freegraph 的迁移差异清单；指向 `COMPAT.md` 作为唯一权威。
- **最终 README**：快速上手 + 三条承诺 + 能力处置表 + 独立实现声明 + `COMPAT.md` 绝对链接。
- **diagnostics 验收脚本**：`harness/demo/diagnostics.py`；覆盖 trace / checkpoint / 时间旅行。

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001（双跑通过）**：fake 轮（CI 自动化）与真实模型轮（人工）均**原样**跑通固定脚本，
  四条固定断言点全部成立。
- **SC-002（零出站断言通过）**：「框架出站」计数 == **0**；用户出站**逐条记录但不判失败**，
  且**不按目标设白名单**（freegraph 是通用型图框架）；记录中写明实际发生的大模型端点 /
  OTLP 端点等信息。
- **SC-003（验收脚本集全绿）**：四组验收脚本（`graph_core` / `agent_loop` / `visualization` /
  `diagnostics`）经 `harness/demo/acceptance.py` 编排后退出码 **0**；断网等价性轮的
  **进程内层**同样全绿，OS 级增强层按环境条件记录。
- **SC-004（人工验收记录完整）**：五要素（环境 / 步骤 / 实际输出 / 结论 / 遗留问题）齐备 +
  三项附件（依赖断言输出 / 出站监测 / 反向断言）齐备；含 B15F1 / B16F1 / B20F1 / B20F2 /
  B21F1 / B23F1 / B24F1 要求的**非空实测证据**；含 **B14F1 的 `manual-verification.md` 与
  `harness/verification/B14F1/acceptance.py` 引用**；含**接入路径**（官方直连 / 兼容网关，
  gateway 不得写成官方直连）；
  环境受限处已登记**环境偏离**而非「未验证」。
- **SC-005（文档与只读基准）**：迁移说明与最终 README 齐备；README 保留 `COMPAT.md`
  **绝对链接**且**不复制**完整兼容矩阵；`target.py` 的**双重基线**均通过（SHA-256 一致 +
  基线 ref diff 为空）；迁移说明与验收记录保留 **Y-01** 的 v1 行为提示。
- **SC-006（模型工厂与差分佐证）**：**新增的模型形状入口** `build_model_graph_spec`
  能注入 fake 模型工厂并跑通**模型形状**图规格；B5F2 的 `build_graph_spec` 对**非空**
  `model_factory` 仍显式失败；同一 fake 输入在 freegraph 与 LangGraph 上的**上游差分跑**
  比对通过（上游缺席即 skip，不判失败）。

### Acceptance Criteria（= 立项书 §5.2 B25F1 小目标）

> 小目标原文：MVP 完成：双跑通过（**CI 轮经 `conftest.py` 猴补 `init_chat_model` 注入 fake，
> 固定输出序列 + 断言点见 §9.2**），框架零出站断言通过（只观测归因）。

| # | 判据 | 判定方式 | 对应需求 |
|---|---|---|---|
| **A1** | **fake 轮通过** | CI 任务：固定脚本原样跑通，断言点全成立 | FR-001 / FR-002 / FR-003 |
| **A2** | **真实模型轮通过** | 人工验收记录（含实际输出） | FR-008 / FR-012 |
| **A3** | **框架零出站断言通过** | 监测记录「框架出站 = 0」；用户出站逐条记录、不判失败、不设目标白名单 | FR-004 / FR-012 / FR-021 |
| **A4** | **验收脚本集全绿** | `harness/demo/acceptance.py` 退出码 0（含 diagnostics） | FR-006 / FR-007 |
| **A5** | **`target.py` 未被修改** | **双重基线**：SHA-256 一致 + 基线 ref diff 为空 | FR-011 / FR-022 |

> **A2 的严格判定属发布 / 人工门禁**：常驻 CI 采用 T019 的 skip 规则（记录未就绪或仅有环境偏离时
> skip），避免永久红 CI（宪法 v1.13.0）；发布门禁以**真实轮证据存在性**独立阻断，**MUST NOT**
> 用空记录冒充绿。真实模型轮未完成 ⇒ 仍不得宣布 v1.0 收口。

---

## Assumptions

- **A-01（环境）**：CI 与人工轮均具备 CPython `>=3.11`；**CI 的 Linux x86 全量档**
  （`ubuntu-24.04` 3.11/3.14）装有 `langchain` / 上游 `langgraph==1.2.11`（差分组）与 `IPython`；
  其余档不安装这三者 ⇒ 相关用例 `importorskip`（skip，非失败）。真实轮另有可用的模型凭据与网络。
  缺任一项 ⇒ 退出码 2 或环境偏离登记。OS 级断网（`unshare -n` / 容器网络隔离）属**条件增强**，
  不具备时只登记环境偏离。
- **A-02（注入层）**：fake 注入与零出站夹具只存在于 `tests/` / `harness/`，**不进入发行包**；
  `freegraph` 运行时的第三方依赖闭包保持为空。
- **A-03（fake 消息对象）**：fake 返回的消息对象具备固定脚本所需的鸭子类型字段
  （`tool_calls`、`content`、`pretty_print()` 等）；实现可复用 `langchain` 的消息类。
- **A-04（路由正交）**：固定脚本的 `should_continue` 是用户函数；注入不改变其输入 / 返回值语义，
  也不改变条件边对最新 state 的求值方式（B8F1 D-5）。
- **A-05（零出站观测）**：「框架出站」按 **G27「第一个非标准库帧」** 归因（裁定 19），
  已由宪法 **v1.18.0** 的原则 V 锁定；**只观测不阻断**，不阻断用户代码出网。
- **A-06（真实模型来源）**：真实模型轮由环境显式配置的**单一**接入执行，**优先官方直连**；
  受限时 MAY 使用兼容网关，但记录 MUST 写明实际路径与原因。本 feature **不**实现 provider 矩阵
  （属 freechain），也不承诺多后端一致性；**MUST NOT** 把网关写成官方直连。
- **A-07（文档权威）**：`COMPAT.md` 是逐符号兼容性的**唯一权威**；README 与迁移说明只做摘要与链接。
  B24F1 已迁源完成，本 feature 不回退该结构。
- **A-08（无新增契约 / 门禁）**：本 feature 不新增契约条目、不新增门禁编号；所有断言都是对
  既有 S4 / S6 与 18 项裁定的**兑现**，失败即表示既有能力未达成，而非新增要求。
- **A-09（诊断 API 形态）**：`diagnostics.py` 只使用 M3 各 feature 已锁定的 API 形态；
  若某形态与实现不符，按「契约优先」修正实现而非绕过脚本。
- **A-10（记录不可回改）**：既有 `harness/verification/<feature>/manual-verification.md` 为历史事实，
  本 feature 只新增自己的记录并引用它们，**MUST NOT** 回改（原则 VIII）。
- **A-11（消息长度口径 · 上游已定）**：固定脚本的最终 `messages` 长度 = **4**
  （Human + AI(tool_call) + ToolMessage + AI 最终答案）；`SystemMessage` 不进入状态。
  **立项书 §4.2 S4 / §9.2** 与简报中的「3（System + AI + Tool）」仅是三点投影，
  **不**作为长度断言；立项书已事实性更正为 4。该口径由 `operator.add` 归约与
  上游同款 Quickstart 行为直接决定，**不需再澄清、只照抄**。

---

## B30F1 → B25F1 承接注记（2026-12-18 · 只接线）

- **B30F1 async 全套已交付**（COMPAT 串行步 28 · 2026-12-18 人工验收通过）：终验 MUST
  覆盖 async 最终 API 面——
  - `ainvoke` / `astream`（7 mode · v2 信封 · `subgraphs=True` 元组）/
    `astream_events(version="v3")` → `AsyncGraphRunStream`（`.output()` / `.values` /
    `.interrupted()` / `.interrupts()` · `.messages` / `.subgraphs` 恒空 · `.extensions` 空
    Mapping）；
  - 异步状态四法 `aget_state` / `aget_state_history` / `aupdate_state` /
    `abulk_update_state`；
  - 超时计时强制（`TimeoutPolicy` · `NodeTimeoutError`）· `NodeCancelledError` 转换 ·
    `Runtime.heartbeat`（缺省 no-op · 字段 5→6）· 重试 / 缓存 / handler async 路径 ·
    异步并发确定性失败（Q5=A STRICTER）· 异步子图 / 跨层中断 / async fan-out（GAP-3）·
    条件边 async callable + 同步鸭子 `Runnable`；
  - `Checkpointer` 十法 async + `Store` 六法 async（`MemorySaver` / `AsyncSqliteSaver` /
    `InMemoryStore` / `AsyncSqliteStore`）；
  - 计数：契约层 52 · persistence 8 符号 · `runtime.__all__` 32 · 门面 11 · COMPAT 机读段
    59 行；全量回归 4022 passed / 21 skipped（对照 Green Baseline 3922/21 零回退）。
- 可消费验收资产：`harness/verification/B30F1/acceptance.py`（A1…A10）·
  `harness/verification/B30F1/manual-verification.md` · 差分
  `tests/differential/test_b30f1_async_parity.py`。
- 本注记只追加覆盖义务，不改变本 spec 既有 A1–A5 / FR / SC 编号（拆分而不删）。

---

## 2026-12-18 B25F1 v1.0 最终验收扩展（增量 · 串行步 29 · post-B30F1）

> **本节性质**：把 B25F1 从「2026-11-26 老 MVP 双跑收口」升级为「**v1.0 最终能力面与
> GAP-1…GAP-5 的终验闭合**」。依据：`COMPAT.md` B25F1 行（:53）· 串行步 29（:114）·
> 重排注记（:117）· 依赖边表（:132-145）· `## v1 圆满清单` · 发起者 v1.0 圆满定义（§2）。
> **旧条款全部保留**（H-1…H-11 / Clarifications 17 条 / US1–US4 / Edge Cases / P-01…P-07 /
> D-01…D-04 / X-01 / Y-01 / FR-001…FR-022 / SC-001…SC-006 / A1–A5 / Assumptions /
> B30F1 承接注记）；本节仅**增量续接**（拆分而不删）。
> **红线继承（不重复声明处一律适用 FR-022）**：`src/freegraph/` 零改动 ·
> `dependencies == []` · 零新增公开符号 · 零出站 · `target.py` 双重基线零 diff ·
> 零新增正式门禁编号（`harness/scripts/gates/` 不新增 G 编号）· 旧判据只增不放宽 ·
> 本 feature 不新增 runtime 行为。

### 0. 编号续接声明（clarify 轮实测 · 2026-12-18）

| 序列 | 既有最大 | 本节续接 | 实测依据 |
|---|---|---|---|
| 承接 H | H-11 | **H-12…H-24** | 本节 §1 |
| 功能需求 FR | FR-022 | **FR-023…FR-031** | 本节 §7 |
| 成功判据 SC | SC-006 | **SC-007…SC-011** | 本节 §7 |
| 差分场景 D | B25F1-D-04 | **B25F1-D-05 / D-06** | 本节 §6 |
| 验收步骤 A | A5 | **A6…A10**（`harness/verification/B25F1/acceptance.py` 内部步骤 · **非正式 G 门禁**） | 本节 §5 |
| Clarifications | Session 2026-11-25（17 条） | **Session 2026-12-18（4 条 · Q1…Q4）** | Clarifications 节 |
| 计数（实测复核 · 不接受旧值） | — | 门面 **11**（`freegraph.graph.__all__`）/ 契约层 **52** / runtime **32** / observability **8** / persistence **8** / COMPAT 机读段（API 兼容矩阵）**59** 行 | 2026-12-18 沙箱实测 |

**Q5 处置（不提问 · 裁定为执行点）**：旧记录 / 旧契约处置已由既有先例唯一确定——
B21F1 增量先例（在**自己的** `manual-verification.md` 追加 §6 · 旧节一字不改）+
A-10「记录不可回改」+ 宪法 v1.14.0「拆分而不删」⇒ **选项 A**：旧记录保持原样，增量证据
追加到同一记录的新节并新增基线留痕；过时口径在增量节历史化 + 当前文档 / 契约由本 feature
的 plan/tasks 同批修订（§8）。无实质语义选择残留，属执行点。

### 1. 承接条款续接（H-12…H-24 · grep 全量实测）

> 来源 = `grep -l B25F1 specs/*/spec.md`（23 文件）+ `grep -l B25F1 harness/features/*.md`
> （20 文件）的 2026-12-18 全量实测。H-1…H-11 已覆盖的承接（B8F1 D-5 / B23F1 旧 D-1 /
> B20F1 / B20F2 / B21F1 旧 D-1 / B15F1 / B14F1 D-07 / B16F1 D-02 / B24F1 D-1 / B5F2 裁定 26 /
> B7F1 裁定 22）**保留不删、判据不放宽**；下表只**接线新增承接**。每条格式：
> **本 feature 做什么 · 不做什么**（不重做实现 / 不回改上游记录 / 不改上游 spec 判据）。

| # | 承接方 | 动作（做什么 · 不做什么） | 来源 | 本 spec 落点 |
|---|---|---|---|---|
| **H-12** | **B9F1 增量（W5）→ B25F1** | 终验覆盖子图 + `Command.PARENT` 端到端（claim/delivery · 根语境冒泡 · stream 父 ns 信封 · checkpoint 父层归属 · 列表兄弟各自生效 · 跨图未知 key 更严）。做：消费其差分/验收资产 + 最终面矩阵断言；不做：不重做实现、不改其裁定 28–33。 | `specs/b9f1-command-primitive/spec.md` :1321（W5 行） | FR-023 · A6/A7 |
| **H-13** | **B10F1 增量（W5）→ B25F1** | 终验覆盖跨层多中断 `resume` map（by id）/ 失败信号跨层口径 / 跨层 id 稳定 / fan-out 挂起→恢复基础件。⚠️ **fan-out × 跨层中断组合已由 B10F1 增量本体覆盖**（其 :1131「不留给 B25F1」· T069②）⇒ 本 feature 只消费证据。 | `specs/b10f1-interrupt-resume/spec.md` :1127 / :1131 | FR-023 · A7 |
| **H-14** | **B11F1（F-34）→ B25F1** | GAP-1…GAP-5 的 v1 验收承接：**最终验收覆盖 fan-out 导出描述符**（COMPAT B25F1 行 :53 · F-34 行 :1629）。做：GAP 闭合表逐条复验（§4）；不做：不重复 B11F1 登记。 | `specs/b11f1-send-fanout/spec.md` :1629 | FR-025 · A8 |
| **H-15** | **B21F1 增量 → B25F1** | 消费 **SC-016 Phoenix wire 级验收 + SC-017 LangFuse 真实例证据**（`harness/verification/B21F1/manual-verification.md` §6 · 不重复销账）；**GAP-5 销账归属 = B25F1**（B35F1 :15 已裁定）；B35F1 fan-out span_id 碰撞风险登记核对。 | `specs/b21f1-otlp-export/spec.md` :989 / :1077 / :1243 | FR-023 · FR-025 · A8 |
| **H-16** | **B22F1 增量 → B25F1** | 终验覆盖**子图 xray 渲染**：XR-01…XR-07 结构投影差分 + acceptance A5–A8 消费（B22F1 :872 指明「否则在 B25F1 终验登记」）。 | `specs/b22f1-get-graph-mermaid/spec.md` :872-874 | FR-023 · A7 |
| **H-17** | **B23F1 增量 → B25F1** | 终验按**真实 PNG** 口径实测 `draw_mermaid_png()`（2026-12-17 交付 · 占位退役 · P-04 已增量替代）；旧记录 173 字节占位输出为历史事实（A-10 保留）。 | `specs/b23f1-draw-mermaid-png-offline/spec.md` :811 | FR-023 · FR-028 |
| **H-18** | **B27F1（W5）→ B25F1** | 终验覆盖子图：两形态 / ns 全链 / 跨层 HITL / checkpointer 继承 / `Send` 跨层 / `Command.PARENT` / delta 写侧；**项目级真实模型面由本 feature 终验覆盖**（Q3=B 增量真实轮含子图 × 真实模型路径）。v3 `.subgraphs` 投影恒空 = 已登记能力边界（owner B8F2 后续增量），**不是缺口、不写 v2**。 | `specs/b27f1-subgraph/spec.md` :620 · `harness/features/B25F1_双跑验收与迁移说明.md` W5 注记 | FR-023 · A6/A7/A10 |
| **H-19** | **B28F1 → B25F1** | 终验覆盖 `defer` 全局 finalizer：全图静默门 / `finished` 位 / `Send`/`Command` 直触发语义；只做跨 feature 复验。 | `specs/b28f1-defer-global-finalizer/spec.md` :378 | FR-023 · A7 |
| **H-20** | **B29F1 → B25F1** | 终验覆盖节点策略六能力（retry / cache / error_handler / timeout / trace_policy / input_schema）+ `set_node_defaults` / `add_sequence` + **GAP-1 拒绝面**；X-04 graceful shutdown（`RunControl` / `GraphDrained`）**不交付**——在边界登记（§3.3）如实登记，MUST NOT 静默吸收亦 MUST NOT 漏登。 | `specs/b29f1-node-policies/spec.md` :485 / :638 | FR-023 · FR-024 |
| **H-21** | **B30F1（FR-043 / SC-013）→ B25F1** | 终验覆盖 **async 最终 API 面**（§3.3）并消费其验收资产（`harness/verification/B30F1/acceptance.py` A1…A10 · `manual-verification.md` · 差分 `tests/differential/test_b30f1_async_parity.py` D-01…D-22）。B30F1 已于 2026-12-18 销账 ⇒ **只做终验覆盖，MUST NOT 重复销账**。 | `specs/b30f1-async/spec.md` :436 / :466 | FR-023 · FR-024 · A6/A7 |
| **H-22** | **B31F1 → B25F1** | Store 面终验覆盖：**D-1** 复验 A1…A8 资产（`InMemoryStore` / `SqliteStore` / `get_store()` / `Runtime.store` / `compile(store=)` / batch ops）；**D-2** SqliteStore 真实 db 文件轮（Q3=B 增量真实轮含持久化侧）。 | `harness/features/B31F1_Store实现与Runtime_store.md` D-1 / D-2 注记 | FR-023 · A7/A10 |
| **H-23** | **B35F1 → B25F1** | OTLP 终验消费：**D-1** 真实模型轮 OTLP 证据（随 Q3=B 增量真实轮覆盖）；**D-2** GAP-1…GAP-5 跨 feature 复验（复用 A1–A6 51 项 + 测试 + 差分）；**D-3** 可选真实后端冒烟登记（环境偏离纪律 · 缺凭据登记不判失败）。 | `specs/b35f1-otlp-production-validation/spec.md` :15 / :269 / :291 | FR-023 · FR-025 · A8/A10 |
| **H-24** | **B3F1 / B7F4（门禁 3/4/5 偏离承接）→ B25F1** | 历史承接闭环重读：B3F1（:642）/ B7F4（FR-019 · :688）把门禁 3/4/5 物理不可达成登记为偏离、承接方含 B25F1 ⇒ 已由 A1（fake 轮）/ A2（真实轮）/ H-11 兑现。本增量只**重读承接闭环状态**并在增量记录中登记；不重复接线、不新增判据。 | `specs/b3f1-scaffold-ci-gates/spec.md` :642 · `specs/b7f4-multisource-join/spec.md` :688 | FR-023 |

> 其余 grep 命中（`specs/b14f1` / `b15f1` / `b16f1` / `b20f1` / `b20f2` / `b24f1` / `b5f2` /
> `b8f1` / `b8f3` 等）均已被 H-1…H-11 或本节覆盖；`specs/b25f1-final-acceptance/spec.md`
> 自身命中不计。**承接全量 = 无遗漏**（完成标准 §8 之 grep 全量口径）。

### 2. 最终验收载体（Q1 = A · Q2 = A · 已拍板）

- **载体**：在既有 `harness/verification/B25F1/acceptance.py` 上**增量扩展**——保留
  DEP / A1–A5 既有含义与退出码 `0 = PASS / 1 = 断言失败 / 2 = 环境未就绪`，新增终验闸口
  **A6…A10**（§5）。`harness/demo/acceptance.py` 四组编排器**职责不变**（是否增组留给 plan）。
- **覆盖口径（分层）**：① 全量 pytest + 差分 + 既有 per-feature acceptance 作为能力证据
  （**直接消费，不重写**）；② 新增一份**最终面矩阵测试/探针**（同步 + async 关键 API 冒烟 +
  公开计数/冻结面 + 文档 marker）；③ GAP-1…GAP-5 闭合表逐条复验；**不为每个 API 重写
  实现级测试**。
- **CI 接线**：CI 走 `--skip-real` 快速档（A10 真实轮同 A2 规则 skip · 宪法 v1.13.0 不写
  永久红 CI）；人工 / 发布走完整档。**零新增正式 G 门禁编号**。
- **`target.py` 零改动**：新覆盖一律走矩阵 / 探针 / 既有资产，MUST NOT 塞进只读基准
  （A5 双重基线不变）。
- 新增资产命名（`tests/runtime/test_b25f1_final_surface.py` / 探针脚本名等）由 plan/tasks 定；
  spec 只写要什么。

### 3. 最终 API 验收面矩阵（逐项 owner + 证据资产 + B25F1 验证动作）

#### 3.1 计数 / 冻结面（A6 断言 · 2026-12-18 实测值）

| 面 | 现值 | owner | 证据资产 | B25F1 动作 |
|---|---|---|---|---|
| 门面符号（`freegraph.graph.__all__`） | **11** | B2F1 / B24F1 / B31F1 | `tests/facade/test_api_snapshot.py` · `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` | A6 计数 + 快照断言 |
| 契约层（`freegraph.contracts.__all__`） | **52**（+`AsyncGraphRunStream` / `NodeCancelledError`） | B1F1…B30F1 | 同上 + import 断言 | A6 |
| runtime（`freegraph.runtime.__all__`） | **32** | B5F1 等 | 同上 | A6 |
| observability | **8** | B18F1–B21F1 | 同上 | A6 |
| persistence | **8**（+`AsyncSqliteSaver` / `AsyncSqliteStore`） | B14F1 / B15F1 / B31F1 / B30F1 | 同上 | A6 |
| COMPAT 机读段（API 兼容矩阵行） | **59** | B24F1 | `tests/contracts/test_b24f1_compat.py`（:63 行数断言）· `tests/runtime/test_parse_contract.py`（符号集合）· `tests/facade/test_facade_gates.py`（门面门禁 · COMPAT 行断言） | A6 行数核对 |
| `dependencies == []` / 零出站 / 纯度 | 恒定 | B24F1 / 宪法 I | FR-020 既有守卫 | A6 复验 |

#### 3.2 同步最终面

| 能力 | v1 owner / 状态 | 证据资产（可执行来源） | B25F1 验证动作 |
|---|---|---|---|
| `invoke` / `stream`（7 mode · v2 信封 · `subgraphs=True` 元组）/ `stream_events`(v3) → `GraphRunStream` | B7F3 ✅ · B8F2 增量 ✅ | 既有 pytest + 差分 + `harness/verification/B8F2/` | A6 矩阵冒烟 + A7 聚合复验 |
| 状态四法 `get_state` / `get_state_history` / `update_state`（含 `task_id`）/ `bulk_update_state` + `StateUpdate` | B15F1 ✅ · B16F1 增量 ✅ | `harness/verification/B16F1/` · 差分 | A7 |
| `interrupt` / `Command` / `Command.PARENT` / `Send` fan-out（GAP-1/2） | B9F1 增量 ✅ · B10F1 增量 ✅ · B11F1 ✅ | `harness/verification/B9F1/` · `B10F1/` · 差分 | A7 + A8（GAP 表） |
| 子图两形态 + ns 全链 + 跨层 HITL + checkpointer 继承 + delta 写侧 | B27F1 ✅ | `harness/verification/B27F1/`（A1…A8）· 差分 D-01…D-19 | A7 |
| `defer` 全局 finalizer（静默门 / `finished` 位 / `Send`/`Command` 直触发） | B28F1 ✅ | `harness/verification/B28F1/` · 差分 D-01…D-12 | A7 |
| 节点策略六能力 + `set_node_defaults` / `add_sequence` | B29F1 ✅ | `harness/verification/B29F1/`（A1…A7）· 差分 D-01…D-26 | A7 |
| `get_graph(xray=…)` / `draw_mermaid()` / `draw_mermaid_png()` **真实渲染** | B22F1 增量 ✅ · B23F1 增量 ✅ · B33F1 ✅ | `harness/verification/B22F1/`（A5–A8 · XR-01…XR-07）· `B23F1/` | A7 + H-17 实测记录 |
| trace / span / JSONL / SQLite / `query()` | B18F1–B20F2 ✅ | `harness/verification/B19F1/` `B20F1/` `B20F2/` | A7 |
| OTLP 导出（可选 extra `[otlp]` · 缺席 skip · 宪法 v1.17.0） | B21F1 增量 ✅ · B35F1 ✅ | `harness/verification/B21F1/` · `B35F1/`（A1–A6 · 51 项） | A7 + A8（GAP-5） |
| `MemorySaver` / `SqliteSaver` / `InMemoryStore` / `SqliteStore` / `get_store()` / `Runtime.store` / `compile(store=)` | B14F1 ✅ · B15F1 ✅ · B31F1 ✅ | `harness/verification/B31F1/`（A1…A8）等 | A7 |
| `Runtime` 6 字段（含 `heartbeat`）/ `ExecutionInfo` | B7F3 增量 ✅ · B30F1 ✅ | 既有 pytest · B30F1 acceptance | A6 矩阵 |

#### 3.3 异步最终面（B30F1 · 2026-12-18 交付）与边界登记

| 能力 | owner | 证据资产 | B25F1 动作 |
|---|---|---|---|
| `ainvoke` / `astream`（7 mode · v2 信封 · `subgraphs=True` 元组）/ `astream_events(version="v3")` → `AsyncGraphRunStream`（`.output()` / `.values` / `.interrupted()` / `.interrupts()` · `.messages` / `.subgraphs` 恒空 · `.extensions` 空 Mapping） | B30F1 ✅ | `harness/verification/B30F1/acceptance.py`（A1…A10）· `tests/differential/test_b30f1_async_parity.py`（D-01…D-22） | A6 矩阵 + A7 聚合 |
| 异步状态四法 `aget_state` / `aget_state_history` / `aupdate_state` / `abulk_update_state` | B16F1 + B30F1 ✅ | 同上 | A7 |
| `Checkpointer` 十法 async + `Store` 六法 async · `AsyncSqliteSaver` / `AsyncSqliteStore` | B14F1 / B15F1 / B31F1 + B30F1 ✅ | 同上 | A7 |
| `NodeCancelledError` · 超时计时强制（`NodeTimeoutError` · GAP-1 计时）· 重试 / 缓存 / handler async 路径 · `Runtime.heartbeat` | B29F1 + B30F1 ✅ | B29F1 / B30F1 acceptance + 差分 | A7 + A8 |
| 异步并发确定性失败（Q5=A STRICTER）· 首败取消排队兄弟 | B30F1 ✅ | `test_b30f1_async_parity.py` | A7 |
| 异步子图 / 跨层中断 / **async fan-out（GAP-3）** | B27F1 + B30F1 ✅ | 同上 | A7 + A8 |
| 条件边 async callable + 同步鸭子 `Runnable` | B8F1 余量 + B30F1 ✅ | 同上 | A7 |

**边界登记（不是缺口 · MUST NOT 写 v2 · A6 文档 marker 核对）**：

> **A6 marker 锚点（2026-12-18 拍板 A）**：`final_surface.py` 内置 6 条边界常量，逐项核对
> `src/freegraph/contracts/runtime.py`（X-7 三字段不交付）· `src/freegraph/contracts/run_stream.py`
> （`.subgraphs` 恒空）· `COMPAT.md` 既有注记（B7F3 X-7 / B8F2 Q7/C1 / B22F1 裁定 10 /
> B29F1 X-04 等）；任一缺失 ⇒ A6 失败（不静默）。

- `Runtime.server_info` / `control` **不交付**（B7F3 增量 X-7 收窄 · 平台化立项时核对 · 不留 v2 措辞）；
- `.subgraphs` 投影**恒空**（`GraphRunStream` / `AsyncGraphRunStream` · owner = B8F2 后续增量 sync v3 StreamMux · 具名在册）；
- `[otlp]` 为可选 extra · 缺席即 skip（宪法 v1.17.0 唯一例外）；
- `get_subgraphs` 保持内部**不公开**（B22F1 裁定 10 · B34F1 SDK 候选 · 立项时核对）；
- 条件边 `Runnable` 为**同步鸭子**而非 langchain 本体（零依赖红线）；
- graceful shutdown（`RunControl` / `GraphDrained`）**不交付**（B29F1 X-04 · COMPAT 维护轮核对归属）。

### 4. GAP-1…GAP-5 最终验收闭合表（H-14 / H-15 · A8 判定）

| GAP | 内容 | 上游 owner 已交付事实 | 证据资产路径 | B25F1 终验判定点 |
|---|---|---|---|---|
| **GAP-1** | `Send.timeout` fan-out 超时执行 | B29F1 ✅ 拒绝面收口（compile 拒绝 + 运行期安全网）+ B30F1 ✅ 计时强制（asyncio 取消 · `NodeTimeoutError` · writes 清除 · 2026-12-18 销账注记「GAP-1 已交付」） | `harness/verification/B29F1/`（超时差分组）· `harness/verification/B30F1/` · 差分 | A8：同步 + async 超时执行断言各 ≥1 · 拒绝面断言 |
| **GAP-2** | 跨子图 `Send` / `Command.PARENT` | B27F1 ✅ 载体级传播通道（`ParentCommand`）+ B9F1 增量 ✅ claim/delivery 端到端 | `harness/verification/B27F1/` · `harness/verification/B9F1/` · 差分 D-13 等 | A8：`Send`→子图 + `PARENT` 跨层端到端断言 |
| **GAP-3** | async fan-out | B30F1 ✅（并发 / 顺序 / 错误 / 中断与同步等价 · 描述符同构 · 2026-12-18 销账） | `tests/differential/test_b30f1_async_parity.py` · `harness/verification/B30F1/` | A8：async fan-out 描述符同构断言 |
| **GAP-4** | 交互式 IDE / RPA 可调用钩子（**Q4 = A**） | 运行期可调用面已由 B1F1–B31F1 交付：`stream` 7 mode / `stream_events` / `astream` / `astream_events` / `stream(mode="tasks")` **不内联描述符** / `PregelTask.id`/`path` ↔ `TraceRecord.task_id` 的 `fanout` 关联公式 / `TraceRecord.fanout` 必填 5 键 + 可选 `producer_node`。**文档 / JSON schema / 示例 / B34F1 本体判据 = B34F1（步 30）** | `harness/verification/B35F1/`（GAP-5 映射同源证据）· B8F2 / B30F1 acceptance · D-06（本节 §6） | A6/D-06：fan-out 5 键**可重建**证据断言；GAP-4 在 B25F1 记「**运行期可调用面已闭合 · 文档级 owner = B34F1（步 30）**」；MUST NOT 在 B25F1 写 B34F1 实现义务 |
| **GAP-5** | OTLP / LangFuse 第三方对接映射 | B35F1 ✅ fan-out 映射（`freegraph.fanout.*` 5 必需键 + 可选 `producer_node` · 专用 fan-out span 载体）+ B21F1 增量 ✅ SC-016 Phoenix wire 级 + SC-017 LangFuse 真实例证据。**销账归属 = B25F1**（B35F1 :15 已裁定） | `harness/verification/B35F1/`（A1–A6 · 51 项）· `harness/verification/B21F1/manual-verification.md` §6 | A8 + manual 新节：**B25F1 在此完成 GAP-5 销账记录**；消费上游证据、**不重复上游销账**、不回改上游记录 |

> 每条均「不重做实现」；上游已销账项（B30F1 各行 / B35F1 本体）MUST NOT 二次销账。

### 5. 验收步骤扩展（A6…A10 · 写入 `harness/verification/B25F1/acceptance.py`）

> DEP / A1 / A3 / A4 / A5 含义与退出码 `0/1/2` **不变**；A2 规则不变（CI skip · 发布门禁按
> 真实轮证据存在性独立阻断）。**A6…A10 为本 feature 内部验收步骤，非正式 G 门禁编号。**

| # | 步骤 | 内容 | 档位 |
|---|---|---|---|
| **A6** | 最终 API 面矩阵核验 | §3.1 计数/冻结面断言（11 / 52 / 32 / 8 / 8 / 59 · `dependencies == []`）+ §3.2/§3.3 同步与 async 关键 API 冒烟 + §3.3 边界登记文档 marker 核对（按 §3.3 marker 锚点：6 常量 → `contracts/runtime.py` · `contracts/run_stream.py` · `COMPAT.md`） | CI 快速档可跑 |
| **A7** | 既有 feature 验收资产聚合复验 | 按可用性调用/聚合：B30F1 A1…A10 · B31F1 A1…A8 · B27F1 A1…A8 · B29F1 A1…A7 · B28F1 · B35F1 A1–A6 · B21F1 A1–A5 + manual §6 · B22F1 A5–A8 · B23F1 · B14F1/B15F1/B16F1/B19F1/B20F1/B20F2/B24F1 既有资产 · 差分（D-01…D-04 + B30F1 D-01…D-22 等）；缺席 = skip、环境受限 = 环境偏离登记（MUST NOT 冒充通过）；**SKIP 判定（2026-12-18 拍板 A）**：解析各资产输出中的 SKIP / 跳过计数记入 skip / 环境偏离台账并写入聚合表，**通过 = 退出码 0 + 无 FAIL + 总判词 PASS**；SKIP 不算失败但 MUST 显式可见（MUST NOT 被 PASS 子串掩盖） | CI 快速档可跑（`--skip-real` 语义不变） |
| **A8** | GAP-1…GAP-5 闭合项 | §4 表逐条判定；**GAP-5 销账记录**在此步产出（写入 manual 增量新节） | CI 快速档可跑 |
| **A9** | 证据 / 文档守卫 | 旧口径历史化标注在位（Status / :19-20 / P-04 / FR-016）· 迁移说明 / README / `contracts/docs-migration-contract.md` 旧口径重读结果登记 · COMPAT 计数核对（59 行） | CI 快速档可跑 |
| **A10** | **增量真实模型轮（Q3 = B · 硬判据）** | 见 §5.1（含退出码语义：`--real` 档未就绪 rc=2 ⇒ 整体退出码 **2** · 不折叠为 0/PASS）；人工档专属（`--real`）；CI 快速档同 A2 规则 skip | 人工 / 发布档 |

#### 5.1 增量真实模型轮口径（Q3 = B · 发起者拍板「必须真实，不要偷懒」）

1. **强制**：增量终验 MUST 重新执行一轮真实模型轮，覆盖新交付能力面的**模型相关路径**
   （至少：子图 × 真实模型 agent 循环 · Store 持久化 × 真实轮（含 SqliteStore 真实 db 文件轮 ·
   H-22 D-2）· OTLP 导出 × 真实轮（H-5 / H-23 D-1 一并覆盖）· 节点策略（retry/timeout 等）
   × 真实模型组合路径）；沿用 FR-012 **两段式**组织（固定脚本段 `target.py` 零改动 +
   专用探针段注入新能力组件）。
2. **不得偷懒条款**：本轮真实模型轮未跑 ⇒ **增量验收不得通过**（既有 2026-11-26 A2 签字
   仅作历史事实保留 · MUST NOT 豁免本增量）。无凭据 / 网络受限 ⇒ 登记**环境偏离**
   （写明已完成与未完成范围 · MUST NOT 用「未验证 / 符合预期」替代实测），且**偏离即阻断
   增量验收通过**——区别于条件增强项（OS 级断网等）的豁免口径。
3. **模型无关能力**：上游已显式登记「真实模型轮不适用（无模型依赖）」的能力
   （B27F1 / B28F1 / B29F1 / B30F1 等）逐项引用该登记 + 消费其既有确定性证据，
   MUST NOT 重复造轮（此不违反第 1 条：第 1 条约束的是「模型相关路径」的端到端真实性）。
4. **记录**：证据以**新增节**追加到 `harness/verification/B25F1/manual-verification.md`
   （先例 = B21F1 §6），旧节一字不改（A-10）；新增基线留痕（环境 / 凭据来源 / 接入路径 /
   时间 / 输出摘录）。
5. **退出码语义（2026-12-18 拍板 A）**：`--real` 档 A10 未就绪（rc = 2 · 无凭据 / 断网）
   ⇒ 整体退出码 **2**（环境未就绪）且 **MUST NOT** 折叠为 0 / PASS（区别于既有 `main()` 的
   `env_only` 聚合——A10 单列特判）；`--skip-real` 档 A10 不计入判定（同 A2 规则 skip）；
   A10 rc = 1 ⇒ 整体退出码 1。保留 `0 = PASS / 1 = 断言失败 / 2 = 环境未就绪` 语义。

### 6. 差分场景组续接（B25F1-D-05 / D-06）

> **skip 纪律（2026-12-18 修订）**：「上游缺席即 `pytest.skip`」纪律**只适用于引用上游
> 的场景**；**D-05 / D-06 为纯本地断言**（freegraph 自有面，无上游对应物）⇒ **不适用**
> 缺席 skip，MUST NOT 加 skip（否则冻结守卫会静默失效）。落点文件名由 plan 定
> （已定：`tests/differential/test_b25f1_final_surface.py`）。

| # | 场景 | 断言 | 判词 |
|---|---|---|---|
| **B25F1-D-05** | 最终面冻结守卫（非上游差分 · 守卫场景） | 门面 11 / 契约 52 / runtime 32 / observability 8 / persistence 8 / 机读段 59 与 `public-api-snapshot.txt` 一致；`dependencies == []`；`src/freegraph/` 相对基线零 diff | SAME（零改动） |
| **B25F1-D-06** | fan-out 5 键可重建（GAP-4 运行期证据） | 事件流可重建 fan-out 5 键描述符：`PregelTask.id`/`path` ↔ `TraceRecord.task_id` 关联公式成立 · `TraceRecord.fanout` 必填 5 键 + 可选 `producer_node`（消费 B35F1 GAP-5 映射证据 + 新增聚合断言） | SAME（复用既有 + 聚合） |

### 7. 增量功能需求与成功判据（FR-023…FR-031 / SC-007…SC-011）

- **FR-023（承接扩编落地）**：H-12…H-24 每条 MUST 落成可执行验收动作（复验 / 消费 / 引用），
  并附「不越界声明」（不重做实现 / 不回改上游记录 / 不改上游 spec 判据 / 不重复销账）。
- **FR-024（最终 API 面矩阵）**：系统 MUST 提供最终面矩阵断言（§3.1 计数/冻结面 +
  §3.2 同步 + §3.3 async + 边界登记 marker）；每项给 owner + 证据来源；计数以
  **clarify 实测值（11 / 52 / 32 / 8 / 8 / 59）** 为准，MUST NOT 沿用旧值。
- **FR-025（GAP 闭合）**：GAP-1…GAP-5 MUST 按 §4 表逐条闭合判定；GAP-5 销账记录 MUST 由
  本 feature 产出；MUST NOT 重复上游销账、MUST NOT 回改上游记录。
- **FR-026（验收载体扩展）**：A6…A10 MUST 落在既有 `harness/verification/B25F1/acceptance.py`
  （Q1 = A），退出码 `0/1/2` 语义不变，CI `--skip-real` 快速档可跑，零新增正式 G 门禁编号，
  `target.py` 零改动；覆盖口径 = 分层（Q2 = A · §2）。
- **FR-027（增量真实模型轮）**：按 §5.1（Q3 = B）执行；未跑 ⇒ 增量验收不通过；
  环境偏离阻断口径同 §5.1 第 2 条；退出码语义同 §5.1 第 5 条（`--real` 档 rc=2 ⇒ 整体
  退出码 2 · 不折叠为 0/PASS）；记录追加不回改（A-10）。
- **FR-028（旧口径历史化与文档重读）**：本 spec 旧口径已完成历史化标注（Status / :19-20 /
  P-04 / FR-016 · 拆分而不删）；后续 MUST 同批重读并修订（经 plan/tasks）：
  `contracts/docs-migration-contract.md`（「占位 PNG」「`Store` v1 不实现（v2）」
  「`update_state` 不支持 `task_id`」等过时行）· `harness/proposals/更名与迁移说明.md` ·
  `README.md`（若残留过时措辞）；**历史记录正文不改**；Y-01 仍为已登记 DIFF（本 feature
  不改运行时），但 MUST NOT 把已交付能力再写成「v2」。
- **FR-029（v1.0 完整性审计）**：§9 审计表 MUST 落表并可核对：定义①（v1 对齐上游全部
  runtime 能力 · 无一项「留给 v2」）+ 定义②三点（① mermaid + PNG 含 xray；② 事件流 +
  trace/span + 本地 + OTLP 含真实后端证据；③ 可调用钩子/SDK——运行期面归本 feature 终验 ·
  文档化/示例归 B34F1 步 30）。
- **FR-030（红线继承）**：`src/freegraph/` 零改动 · `dependencies == []` · 零新增公开符号 ·
  零出站 · `target.py` 双重基线零 diff · `[otlp]` 缺席即 skip · 旧 A1–A5 / H-1…H-11 /
  FR-001…FR-022 / SC-001…SC-006 判据**只增不放宽**。
- **FR-031（下游与回溯义务登记）**：B34F1 边界（Q4 = A · §4 GAP-4 行）· `COMPAT.md` 终验
  销账行（:53 / 步 29 :114 / 机读段核对）**待 implement 轮更新**（本轮只登记义务）·
  上游 spec 终验消费注记（消费不销账 · 视需要 plan 落）。

- **SC-007（最终 API 面矩阵全绿）**：A6 通过——计数/冻结面（11 / 52 / 32 / 8 / 8 / 59）
  与快照一致，同步 + async 关键 API 冒烟全绿，边界登记 marker 齐备。
- **SC-008（GAP-1…GAP-5 闭合）**：A8 通过——§4 表逐条判定；GAP-4 记「运行期可调用面已
  闭合 · 文档级 owner = B34F1」；GAP-5 销账记录写入 manual 增量新节。
- **SC-009（增量真实模型轮通过）**：§5.1 真实轮执行且证据齐备（子图 / Store 含真实 db /
  OTLP / 策略组合 × 真实模型路径）；环境偏离 ⇒ 本 SC 不通过（Q3 = B 硬判据）。
- **SC-010（增量终验一键可复现）**：`harness/verification/B25F1/acceptance.py` 在 CI
  `--skip-real` 快速档退出码 0；完整档（含 A10）人工/发布可一键复现；退出码 `0/1/2` 可区分。
- **SC-011（旧口径零现行冲突）**：本 spec 不存在与 2026-12-18 交付事实 / v1.0 圆满定义 /
  COMPAT 重排后序冲突的**现行** MUST；旧口径全部完成历史标注或增量替代（A9 守卫核对）。

### 8. 旧口径历史化与冻结面 / 回溯修订登记（交 plan / tasks / implement）

**本节只登记义务 · 本轮不改下列文件**（`src/` · `tests/` · `COMPAT.md` · `plan.md` /
`tasks.md` · 其他 feature 的 spec · `harness/demo/target.py`）：

| 文件 | 义务 | 原因 |
|---|---|---|
| `specs/b25f1-final-acceptance/spec.md` | 本轮落点（已完成增量修订） | — |
| `specs/b25f1-final-acceptance/plan.md` / `tasks.md` | 增量计划与任务化；**旧 `[X]` 不回退**，增量另立阶段/任务 | 硬性要求 |
| `specs/b25f1-final-acceptance/checklists/requirements.md` | 复验 / 补注（不删历史） | 本轮已复验（见完成报告） |
| `contracts/acceptance-egress-contract.md` | **已增节（plan 轮 §9）**；implement 轮随 A6…A10 实现核对 / 同步文字 | Q1 = A |
| `contracts/docs-migration-contract.md` | **已增「增量重读」节（plan 轮）**；implement 轮仅执行旧表 stale 行替换（T066） | FR-028 |
| `contracts/`（其余三份） | 视增量影响核对 | FR-026…FR-031 |
| `quickstart.md` / `data-model.md` | 若受影响则修订 | — |
| `COMPAT.md`（:53 / 步 29 :114 / 机读段 59 行核对 / 终验销账行） | **implement 轮**更新（本轮不改） | FR-031 |
| `harness/verification/B25F1/acceptance.py` | 新增 A6…A10 | FR-026 |
| `harness/verification/B25F1/manual-verification.md` | 增量证据**新节追加**（旧节一字不改）+ 基线留痕 + GAP-5 销账记录 | §5.1 / A-10 |
| `harness/verification/B25F1/`（可能新增脚本） | 真实轮扩展探针等（命名 plan 定） | FR-027 |
| `harness/demo/acceptance.py` | 职责不变（Q1 = A）；是否增组 plan 定 | §2 |
| `harness/demo/target.py` | **零改动**（双重基线） | 红线 |
| `tests/runtime/test_b25f1_*.py` | 增量守卫（final_surface / manual record guard 追加后仍过 / acceptance 输出 / docs guard） | §10 |
| `tests/differential/test_b25f1_*.py` | D-05 / D-06 落点（命名 plan 定） | §6 |
| `harness/proposals/更名与迁移说明.md` / `README.md` | 旧口径重读（if stale 则同批修订） | FR-028 |
| `specs/b35f1…` / `b30f1…` / `b27f1…` 等上游 spec | **终验消费注记**（消费不重复销账 · 不改上游判据 · 视需要 plan 落） | FR-031 |
| `harness/features/README.md` / `harness/features/B34F1_*` | 承接注记接线（B25F1 终验结论消费方 · 只接线） | FR-031 |
| `src/freegraph/` | **预期零改动**——若发现必须的 runtime bug，MUST 单独证明归属并走破冻结面程序（登记给 tasks · 本轮不动） | 红线 |

### 9. v1.0 完整性审计（发起者定义 · FR-029 落表）

#### 定义①：v1 对齐上游全部 runtime 能力（无一项「留给 v2」）

| 功能域 | v1 owner | 状态 | 验收资产 |
|---|---|---|---|
| 契约 / 载体 | B1F1 / B2F1 | ✅ | 契约 52 · 快照守卫 |
| schema / reducer | B4F1（B32F1 并入） | ✅ | 差分 |
| 通道 | B5F1 | ✅ | runtime 32 |
| superstep / 收官 / Runtime 注入 | B7F1 / B7F3 / B7F4 | ✅ | 差分 · acceptance |
| compile | B7F2 | ✅ | 差分 D-01…D-08 |
| context / 节点别名 | B8F3 | ✅ | acceptance A8 |
| stream / 事件流 | B8F2（余量 `.subgraphs` 投影 = B8F2 后续增量 · 具名在册） | ✅ | 差分 · acceptance |
| 条件边 | B8F1（async callable + Runnable 余量 = B30F1 ✅） | ✅ | 差分 |
| Command / PARENT | B9F1 增量 | ✅ | `B9F1/` |
| interrupt / resume map | B10F1 增量 | ✅ | `B10F1/` |
| Send / fan-out 描述符 | B11F1（GAP-1/2/3 执行面 = B29F1/B30F1） | ✅ | `B11F1/` |
| checkpoint 持久化 | B14F1 / B15F1（async = B30F1 ✅） | ✅ | `B14F1/` `B15F1/` |
| 时间旅行 | B16F1 增量（async 四法 = B30F1 ✅） | ✅ | `B16F1/` |
| trace / span / JSONL / SQLite / query | B18F1 / B19F1 / B20F1 / B20F2 | ✅ | 各 acceptance |
| OTLP | B21F1 增量 + B35F1 | ✅ | `B21F1/` `B35F1/` |
| mermaid / xray | B22F1 增量 | ✅ | `B22F1/` XR-01…XR-07 |
| 真实 PNG / 渲染器 | B33F1 + B23F1 增量 | ✅ | `B23F1/` |
| 打包 / 兼容矩阵 | B24F1 | ✅ | 纯度门禁 |
| 子图 | B27F1 | ✅ | `B27F1/` |
| defer | B28F1 | ✅ | `B28F1/` |
| 节点策略 | B29F1（计时 = B30F1 ✅） | ✅ | `B29F1/` |
| Store | B31F1（async = B30F1 ✅） | ✅ | `B31F1/` |
| async 全套 | B30F1 | ✅ | `B30F1/` + D-01…D-22 |
| 最终验收 | **B25F1（本 feature · 步 29）** | 进行中 | 本节 + A6…A10 |
| 文档 / 示例 / JSON schema | B34F1（步 30 · 终验之后） | 待开工 | — |

⇒ **审计结论**：无任何 v1 runtime 项「留给 v2」；边界登记项（§3.3）均为**具名在册的能力
边界**（owner 明确），非 v2 延后。

#### 定义②：可视化三点

| 点 | 要求 | v1 落点 | 状态 |
|---|---|---|---|
| ① | 图可导出 mermaid | B22F1 基础面 + 增量簇框 + xray ✅ · B33F1 渲染器 + B23F1 真实 PNG ✅ | A7 复验 |
| ② | 运行时事件流可导出、可加载第三方平台 | B8F2 stream 7 mode + v2 信封 ✅ · B18F1–B20F2 trace/span/本地/查询 ✅ · B21F1 OTLP + 增量验收 ✅ · B35F1 生产验证 + GAP-5 映射 ✅ | A7/A8 复验 + §5.1 真实轮 OTLP 证据 |
| ③ | 留下可调用钩子 / 接口 / SDK（不做 IDE 本体） | 运行期可调用面 B1F1–B31F1 ✅（本 feature 终验消费 · GAP-4）· 文档 / 示例 / 稳定 JSON schema owner = **B34F1（步 30）** | A6/D-06 复验；文档级不在本 feature |

> `harness/reports/图框架的行业定位.md` 仅取分析框架（§2 / §6）；其 2026-11-26 旧定位已被
> COMPAT v1 圆满清单 + 交付事实取代，MUST NOT 引用其旧口径。

### 10. 既有冻结断言扫描清单（沙箱实测 · 宪法 v1.11.0 · implement 轮 MUST 复扫）

候选（以沙箱实测为准 · MUST NOT 只凭推理）：

- 计数断言：门面 11 / 契约 52 / runtime 32 / observability 8 / persistence 8（`tests/facade/`）；
- 机读段 59 行：`tests/contracts/test_b24f1_compat.py`（:63 行数断言）·
  `tests/runtime/test_parse_contract.py`（符号集合）· `tests/facade/test_facade_gates.py`（门面门禁 · COMPAT 行断言）；
- `tests/runtime/test_b25f1_manual_record_guard.py`（记录追加后仍需过）；
- `tests/runtime/test_b25f1_acceptance.py`（acceptance 输出 / 退出码——A6…A10 扩展后）；
- `tests/runtime/test_b25f1_docs_guard.py` · `test_b25f1_target_guard.py`（双重基线）·
  `test_b25f1_zero_egress.py` · `test_b25f1_offline_equivalence.py` · `test_b25f1_target_fake.py` ·
  `test_b25f1_diagnostics.py`；
- `tests/differential/test_b25f1_final_acceptance.py` / `test_b25f1_model_factory.py`；
- `tests/runtime/test_b24f1_manual_record_guard.py`（B24F1 记录守卫 · 迁移说明联动）。

### 11. 下游承接登记

- **B34F1（步 30）**：以 B25F1 终验结论 + 最终 API 面（§3）为准；GAP-4 文档级 owner；
  **B25F1 不反向替 B34F1 写文档 / 新 API / 判据**（Q4 = A）。
- **`COMPAT.md`**：终验销账行（B25F1 :53 / 步 29 :114）待 implement 轮更新；本轮只登记义务。
- **上游 spec 消费注记**：B30F1 / B35F1 / B27F1 等「终验消费注记」视需要 plan 落
  （消费不重复销账 · 不改上游判据）。
