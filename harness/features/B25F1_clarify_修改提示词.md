# B25F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B25F1 spec（`双跑验收（fake CI + 真实模型人工）+ 迁移说明 + README 收口` ·
> 已交付基线 2026-11-26 · 现有 H-1…H-11 / FR-001…FR-022 / SC-001…SC-006 / D-01…D-04 / A1–A5）
> 做「**v1.0 最终验收扩展 · post-B30F1 · 串行步 29**」的增量修订。本文件不是新 feature 的
> `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **背景一句话**：2026-12-17 重排后的串行序 = `… 27 B21F1 → 28 B30F1 → **29 B25F1 终验** →
> 30 B34F1（文档 / 示例）`。**步 28 B30F1 async 全套已于 2026-12-18 交付并人工验收通过**
> （A1…A10 全 PASS · 全量回归 4022 passed / 21 skipped · 契约层 52 / persistence 8 /
> COMPAT 机读段 59）；此前的 B27F1（子图）/ B28F1（defer）/ B29F1（节点策略）/ B31F1（Store）/
> B21F1 增量（OTLP 验收落地）/ B35F1（OTLP 生产验证）/ B22F1 增量（xray 渲染）/ B23F1 增量
> （真实 PNG）等也已交付。**但 B25F1 现有 spec 仍是 2026-11-25 的基线**：
> 只承接 H-1…H-11 与老的双跑验收；仍写着「不实现…异步调用（v2）…子图（v2）…Store（v2）」；
> `Upstream Parity` 的 P-04 仍写「PNG 占位 / 真实渲染归 v2.0」；A1–A5 只覆盖 `target.py` 双跑 +
> 旧四组，未覆盖全部新能力。COMPAT 串行步 29（:114）要求「**扩展验收覆盖全部新能力
> （同步 + async 最终面）**」，B25F1 行（:53）仍要求「最终验收覆盖 fan-out 导出描述符
> （GAP-1…GAP-5）」。本次增量修订 = 把 B25F1 从「老 MVP 双跑收口」升级为
> 「**v1.0 最终能力面与 GAP-1…GAP-5 的终验闭合**」——**不是**重做已交付能力，**不是**写
> B34F1 文档 Feature，**不是**给运行期加新功能。
>
> **执行前必须确认 active feature 是 B25F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b25f1-final-acceptance` 结尾。
> `.specify/feature.json` 已切到 `specs/b25f1-final-acceptance`；**如果仍指向其他 feature，
> 请先停止，让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B25F1（`双跑验收（fake CI + 真实模型人工）+ 迁移说明 + README 收口` · 已交付
2026-11-26 · COMPAT 串行步 29 · 前置含步 28 B30F1 async · 后继步 30 B34F1 文档 / 示例）**
的现有 spec 做一次**增量修订**：让 B25F1 成为 **v1.0 真正的最终验收门**，覆盖步 1–28 的
**全部最终能力面**（同步 + async）与 **GAP-1…GAP-5 最终验收闭合**，并把过时的 v2 口径
全部历史化（拆分而不删）。依据：

- **`COMPAT.md`**：
  - **B25F1 行（:53）**：「扩展验收覆盖新能力（子图 / defer / async / store / SDK / OTLP）；
    **最终验收覆盖 fan-out 导出描述符（GAP-1…GAP-5）**」；
  - **串行步 29（:114）**：「扩展验收覆盖全部新能力（同步 + async 最终面）· 2026-12-17 重排：
    原步 30 → 步 29（终验仍为 runtime 最终验收 · 不再覆盖其后文档 Feature）」；
  - **串行重排注记（:117）**：步 28 B30F1（async）→ 步 29 B25F1（终验）→ 步 30 B34F1
    （文档 / 示例）——**B34F1 不再是 B25F1 的验收对象**（Q4 边界）；
  - **依赖边表（:132-144）**：B30F1 / B21F1 / B35F1 / B31F1 / B27F1 / B9F1 / B10F1 / B22F1 /
    B28F1 / B29F1 / B23F1 等已交付事项均指向终验承接；
  - **B30F1 行（:62）**：B30F1 本体已于 2026-12-18 销账；**B25F1 只做终验覆盖，不重复销账**；
- **各上游 feature 的 B25F1 承接义务**（**clarify 轮 MUST 用 grep 全量实测列全**，不得只凭
  本提示词列举；候选至少包括）：
  - **B9F1 增量（W5）**：子图 + `Command.PARENT` 端到端；
  - **B10F1 增量（W5）**：跨层多中断 `resume` map（by id）/ 失败信号 / fan-out × 跨层组合；
  - **B21F1 增量**：SC-016 Phoenix wire 级验收 + SC-017 LangFuse 真实例证据 **消费不重复销账**；
    GAP-5 销账归属 = B25F1；B35F1 fan-out span_id 碰撞风险登记核对；
  - **B22F1 增量**：子图 xray 渲染覆盖（XR-01…XR-07 / acceptance A5–A8）；
  - **B23F1 增量**：真实 PNG 渲染实测（替换旧占位口径；B25F1 原记录 173 字节占位为历史事实）；
  - **B27F1（W5）**：子图两形态 / ns 全链 / 跨层 HITL / checkpointer 继承 / `Send` 跨层 /
    `Command.PARENT` / delta 写侧；项目级真实模型面由 B25F1 终验双跑覆盖；
  - **B28F1**：`defer` 全局 finalizer（全图静默门 / `finished` 位 / `Send`/`Command` 直触发）；
  - **B29F1**：节点策略六能力（retry / cache / error_handler / timeout / trace_policy /
    input_schema）+ `set_node_defaults` / `add_sequence` + GAP-1 拒绝面；
  - **B30F1（最新 · 2026-12-18）**：async 最终 API 面与验收资产——`ainvoke` / `astream`
    （7 mode · v2 信封 · `subgraphs=True` 元组）/ `astream_events(version="v3")` →
    `AsyncGraphRunStream`（`.output()` / `.values` / `.interrupted()` / `.interrupts()` ·
    `.messages` / `.subgraphs` 恒空 · `.extensions` 空 Mapping）/ 异步状态四法
    `aget_state` / `aget_state_history` / `aupdate_state` / `abulk_update_state` /
    `Checkpointer` 十法 async + `Store` 六法 async（`MemorySaver` / `AsyncSqliteSaver` /
    `InMemoryStore` / `AsyncSqliteStore`）/ `NodeCancelledError` / `Runtime.heartbeat` /
    重试 / 缓存 / handler async 路径 / 超时计时强制 / 异步子图 + 跨层中断 + async fan-out
    （GAP-3）/ 条件边 async callable + 同步鸭子 `Runnable`；B30F1 验收资产 =
    `harness/verification/B30F1/acceptance.py`（A1…A10）+ `manual-verification.md` +
    `tests/differential/test_b30f1_async_parity.py`（D-01…D-22 场景组）；
  - **B31F1**：Store 面（`InMemoryStore` / `SqliteStore` / `get_store()` / `Runtime.store` /
    `compile(store=)` / `batch` ops 细化）· D-1 复验 A1…A8 资产 · D-2 SqliteStore 真实 db 文件轮；
  - **B35F1**：OTLP 生产验证 + GAP-5 fan-out 映射；D-1 真实模型轮 OTLP 证据 /
    D-2 GAP-1…GAP-5 跨 feature 复验（复用 A1–A6 51 项 + 测试 + 差分）/
    D-3 可选真实后端冒烟登记；
  - **B21F1 / B20F1 / B20F2 / B23F1 / B24F1 / B14F1 / B15F1 / B16F1 / B5F2 / B7F1 / B8F1**
    （既有 H-1…H-11，保留不删）；
- **v1.0 圆满定义**（发起者 · 见 §2）——B25F1 是**步 29 最终验收门**，必须覆盖定义①的
  「v1 对齐上游全部 runtime 能力」与定义②的可视化三点中的已交付数据面 / 钩子面，并把
  **GAP-1…GAP-5** 全部闭合；不得把任何 v1 runtime 项写成「留给 v2」。

本次**只在 spec 层面工作**：

- 修改 `specs/b25f1-final-acceptance/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B25F1 行 :53 / 步 29 :114 / 机读段核对）· `plan.md` /
  `tasks.md`（后续计划与任务化义务）· `contracts/`（增量修订）· `harness/verification/B25F1/`
  · `harness/demo/` · `tests/runtime/test_b25f1_*` / `tests/differential/test_b25f1_*` ·
  `harness/proposals/更名与迁移说明.md` / `README.md`（旧口径重读）的同批同步义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md` / 其他 feature 的
  spec；**不要**进入 `/speckit.implement`；
- **不要**修改 `harness/demo/target.py`（只读基准 · 双重基线不变）。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**。80% 价值是 runtime ⇒ 本项目**永远跟踪** LangGraph / 其他同类
   图框架的 runtime 能力；项目完结后若发现更优秀的 runtime 设计，应**积极更新**本项目。
   **v1 阶段 freegraph 就应对齐上游 LangGraph 的全部 runtime 能力，不允许留给后续 v2**
   （治理机制 = 宪法原则 XI「上游版本变化重新核实」+ 原则 XII「最优设计优先」+ COMPAT 维护
   规则——机制已在，照章执行）。
2. **图框架的可视化能力必须做到三点**：
   ① 图可以导出 **mermaid**（B22F1 基础面 + 增量簇框 + xray 渲染 ✅ · B33F1 渲染器 +
   B23F1 真实 PNG ✅）；
   ② **运行时事件流数据可导出，能加载到第三方平台（如 LangFuse）**（B8F2 stream 7 mode +
   v2 信封 ✅ · B18F1–B20F2 trace/span/本地存储/查询 ✅ · B21F1 OTLP + 增量验收 ✅ ·
   B35F1 生产验证 + GAP-5 映射 ✅）；
   ③ 图框架**不亲自实现交互式调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，让后续
   开发者基于图框架开发出自己的 IDE / RPA 工具（**运行期可调用面已由 B1F1–B31F1 交付；
   文档 / 示例 / 稳定 JSON schema 的文档化 owner = B34F1（步 30 · 终验之后）**）。
   一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B25F1 在其中的位置**：**步 29 最终验收门**（v1 最后一个验收步骤，先终验后文档）。
> 它不是新功能，也不是 B34F1 文档本体；它必须把步 1–28 的最终能力面（同步 + async）、
> 验收资产、冻结面与 GAP-1…GAP-5 做成**可重现、可判定、可追溯的终验闭合**。
> **参考** `harness/reports/图框架的行业定位.md`（§2.1 可视化三层 / §2.2 上游取证 /
> §2.3 freegraph 现状 / §6.4 定位结论）。⚠️ 报告写于 2026-11-26，其**旧定位**
> （「占位 PNG / 仅 xray 签名兼容 / async 归 v2 / Store v2 / 子图 v2 / IDE SDK 推到 v2」等）
> 已被 **B23F1 / B27F1 / B30F1 / B31F1 / 2026-12-17 重排 + COMPAT v1 圆满清单**取代——
> 以 COMPAT v1 清单 + 发起者本定义为准；报告只取分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B25F1 行**（:53）· **串行步 29**（:114）+ **重排注记**（:117）·
   **步 28 B30F1**（:113）· **步 30 B34F1**（:115）· **依赖边表**（:132-145）·
   B30F1 / B31F1 / B27F1 / B28F1 / B29F1 / B21F1 / B35F1 / B9F1 / B10F1 / B11F1 /
   B22F1 / B23F1 / B24F1 行 · 机读段（**当前 59 行**）· `## v1 圆满清单`。
2. `.specify/memory/constitution.md`（原则 I 零出站 / II 零 LangChain / III 验收契约优先与
   `target.py` 只读 / IV 可诊断性 / V 人工验收 / VI 规格驱动与判据级追溯 v1.11.0 / VII 契约冻结 /
   VIII 证据与术语 / IX 许可证 / X 文档合规与署名头 / XI 上游优先（逐字 · 版本重核实）/
   XII 最优设计；尤其 **v1.8.0 承接接线通则** · **v1.11.0 冻结断言扫描** · **v1.13.0 常驻 CI
   与人工门禁** · **v1.14.0 拆分而不删** · **v1.17.0 `[otlp]` 例外** · **v1.18.0 零出站归因**）。
3. `specs/b25f1-final-acceptance/` 全套（**旧基线 · 2026-11-25/26**）：
   - `spec.md`（H-1…H-11 · Clarifications 17 条 · US1–US4 · Edge Cases · Upstream Parity
     P-01…P-07 · D-01…D-04 · X-01/Y-01 · FR-001…FR-022 · SC-001…SC-006 · A1–A5 ·
     Assumptions · 文末 **B30F1 承接注记**；
     ⚠️ 旧口径：Status「Accepted 2026-11-26」/ :19-20「不实现异步（v2）…子图（v2）…Postgres /
     Studio（v2）」/ P-04「PNG 占位 / 真实渲染归 v2.0」/ docs-migration-contract 的
     「`Store` v1 不实现（v2）」「Postgres / 子图 / async / 完整 Studio = v2 范围」）；
   - `plan.md` / `tasks.md`（**已全部 `[X]` 的基线** · 不得回退旧勾选；增量扩展另立阶段/任务）·
     `research.md` / `data-model.md` / `quickstart.md`；
   - `contracts/`（`acceptance-egress-contract.md` · `diagnostics-contract.md` ·
     `docs-migration-contract.md` · `fake-injection-contract.md` ·
     `target-baseline-contract.md`）——增量修订义务清单在 spec 登记，本轮不改。
4. `harness/features/B25F1_双跑验收与迁移说明.md`：**完整承接注记**（含 B9F1 / B10F1 /
   B21F1 增量 / B22F1 增量 / B23F1 / B31F1 / B27F1 / B35F1 **后追加的注记** +
   文末 **B30F1 → B25F1 承接注记（2026-12-18）**）；`harness/features/B30F1_async全套.md` 的
   文末下游承接；`harness/features/B34F1_IDE接口文档与示例.md` 的「重排后序 / B30F1 →
   B34F1 / B25F1 边界」。
5. 上游已交付 feature 的承接条款与验收资产（**clarify 轮只读核对**）：
   - `specs/b30f1-async/`（spec / plan / tasks / contracts / manual-verification）与
     `harness/verification/B30F1/`；
   - `specs/b27f1-subgraph/` + `harness/verification/B27F1/`、
     `specs/b9f1-command-primitive/` + `harness/verification/B9F1/`、
     `specs/b10f1-interrupt-resume/` + `harness/verification/B10F1/`、
     `specs/b22f1-get-graph-mermaid/` + `harness/verification/B22F1/`、
     `specs/b23f1-draw-mermaid-png-offline/` + `harness/verification/B23F1/`、
     `specs/b28f1-defer-global-finalizer/` + `harness/verification/B28F1/`、
     `specs/b29f1-node-policies/` + `harness/verification/B29F1/`、
     `specs/b31f1-store/` + `harness/verification/B31F1/`、
     `specs/b21f1-otlp-export/` + `harness/verification/B21F1/`、
     `specs/b35f1-otlp-production-validation/` + `harness/verification/B35F1/`；
   - 上游所有 `specs/*/spec.md` 与 `harness/features/*.md` 中含 `B25F1` 的承接条款（**全量
     grep 实测列全**，包括 `B25F1` 行的 W5 / D-1 / D-2 / D-3 等）。
6. 当前工件与代码（**只读**）：
   - `harness/verification/B25F1/{acceptance.py,fake_round.py,real_round.py,manual-verification.md}`；
   - `harness/demo/{acceptance.py,diagnostics.py,graph_core.py,agent_loop.py,visualization.py,target.py}`；
   - `harness/verification/B30F1/acceptance.py`（A1…A10）与其余 `harness/verification/*/acceptance.py`；
   - `tests/runtime/test_b25f1_*.py`（8 个）· `tests/differential/test_b25f1_*.py` ·
     `tests/differential/test_b30f1_async_parity.py`；
   - `src/freegraph/graph.py`（门面 11）· `src/freegraph/contracts/`（契约 52）·
     `src/freegraph/runtime/__init__.py`（runtime 32）· `src/freegraph/observability/`（8）·
     `src/freegraph/persistence/__init__.py`（**8**）· `tests/facade/test_api_snapshot.py` /
     `public-api-snapshot.txt` · `COMPAT.md` 机读段（59 行）。
7. `harness/reports/图框架的行业定位.md`（§2 可视化三层 / §6 定位结论 · **旧定位已被
   COMPAT v1 清单 + 交付事实取代**，仅取分析框架）。

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（现有 spec / contracts / 记录） | 当前权威（COMPAT v1 清单 / 交付事实 / 发起者定义） | 处置 |
|---|---|---|
| **Status: Accepted（2026-11-26）**，仅覆盖老 MVP 收口 | B25F1 在步 29 还需要**增量终验**（post-B30F1） | spec 增补增量状态 / 增量节；保留 2026-11-26 基线事实（拆分而不删） |
| **「不实现：异步调用（v2）、Postgres / 子图 / 完整 Studio（v2）」**（spec :19-20） | async = B30F1 已交付（2026-12-18）· 子图 = B27F1 已交付 · Store = B31F1 已交付 · v2 已于 2026-11-26 取消；仅 PostgreSQL 后端 / provider 矩阵 / IDE 前端本体 / 评测数据集 / Studio SaaS 等仍不做 | 逐条标为**历史口径**；v1 能力全部纳入终验；**不得**把已交付 v1 能力写成「v2」 |
| **P-04**「v1 返回占位 PNG，真实渲染归 v2.0」 | B23F1（2026-12-17）已交付**真实 PNG**（`draw_mermaid_png()` 内容相关 · 零参 · 去占位） | P-04 增量注记 / 替代；H-2 / FR-016 按当前真实 PNG 实测（旧记录 173 字节仅历史） |
| **docs-migration-contract** 表内「`draw_mermaid_png` 固定占位 PNG」「`Store` v1 不实现（v2）」「`Command.goto` 缺省对齐归 v2」「`update_state` 不支持 `task_id` 等」 | 真实 PNG 已交付 · Store 已交付（B31F1）· `task_id` / `bulk_update_state` / `StateUpdate` 已交付（B16F1 增量）· async 已交付（B30F1）· 仅 Y-01 仍为已登记 DIFF | spec 登记**旧文档面重读义务**（`harness/proposals/更名与迁移说明.md` / `README.md` / contracts）→ 由 plan/tasks 同批修订；不静默改历史记录 |
| **承接表 H-1…H-11** 只覆盖到 B5F2 / B7F1 / B8F1 / B14F1 / B15F1 / B16F1 / B20F1 / B20F2 / B21F1 / B23F1 / B24F1 | 步 15–28 又交付了 B35F1 / B27F1 / B9F1 增量 / B10F1 增量 / B22F1 增量 / B28F1 / B29F1 / B31F1 / B30F1 等，均具名 B25F1 终验承接 | 续编 **H-12…**（编号在 clarify 轮实测现有最大编号后确定），只接线不改旧 H 的判据 |
| **A1–A5 / 四组 / `harness/verification/B25F1/acceptance.py`** 仅老双跑 + 老四组 | 最终验收需覆盖同步 + async 最终 API 面 + 子图 / defer / 策略 / Store / OTLP / xray / 真实 PNG + GAP-1…GAP-5 | 设计决定 **Q1/Q2**：扩展验收入口形态与覆盖口径；老 A1–A5 判据**只增不放宽** |
| **COMPAT B25F1 行（:53）** 仍含「SDK」与「GAP-1…GAP-5」 | 2026-12-17 重排：B34F1 文档 / 示例 Feature 在终验**之后**（步 30），GAP-4 文档级 owner = B34F1；但运行期可调用面 / 事件流 / fan-out 5 键重建证据已可被终验 | 设计决定 **Q4**：区分「B25F1 终验可调用面证据」与「B34F1 文档 / JSON schema 交付」；不在 B25F1 写 B34F1 实现义务 |
| **真实模型轮 A2（2026-11-26 已签署）** 仅覆盖 `target.py` 双跑 + 旧探针 | B27F1/B28F1/B29F1/B30F1 等已显式登记「真实模型轮不适用」（无模型依赖）；B25F1 W5 注记说项目级真实模型面由 B25F1 覆盖；B21F1/B35F1 仍有 OTLP/真实轮承接 | 设计决定 **Q3**：增量终验的真实模型轮口径（复用历史证据 / 可选补跑 / 强制新跑） |
| **`target.py` 只读基准**（只含同步 Quickstart） | 不能把 async / 子图 / Store / defer 等塞进 `target.py`；新能力验收须另走矩阵 / 探针 / 复用既有验收资产 | A5 双重基线保持不变（SHA-256 + 基线 ref diff = 空）；新覆盖不得修改 `target.py` |
| **`manual-verification.md` 已于 2026-11-26 签字** | 历史事实不可回改（A-10）；B21F1 增量的先例 = 在**自己的**记录追加新节（§6）并保留旧节 | 增量证据以**新增节 / 新附件**追加，旧节一字不改；A2 旧签字保留为历史；同步加固守卫测试 |
| **「不新增门禁编号」**（A-08 / FR-022） | 终验扩展仍**不得**新增正式门禁编号（`harness/scripts/gates/` 不新增 G 编号）；验收步骤可扩（A6… / V 内部闸口） | 明确「零新增正式门禁编号」；内部验收步骤变化在 spec / tasks 登记 |

### 5. B25F1 本次要覆盖的改动面

来自 `COMPAT.md` 步 29（:114）与 v1.0 圆满定义：

1. **承接条款扩编（H-12…）**：从所有上游 spec / feature 提示词 grep 实测列全 `B25F1`
   承接义务：B35F1（真实轮 OTLP / GAP-5 复验 / 可选真实后端）/ B31F1（Store 复验 +
   SqliteStore 真实 db 轮）/ B27F1（W5 子图）+ B9F1 增量（`Command.PARENT` 端到端）+
   B10F1 增量（跨层多中断 resume map / 失败信号 / fan-out×跨层）+ B22F1 增量（xray 渲染）/
   B23F1（真实 PNG）/ B28F1（defer）/ B29F1（六策略 + defaults/sequence + GAP-1 拒绝面）/
   B30F1（async 最终 API 面 + 验收资产）/ B21F1 增量（SC-016 / SC-017 消费不重复销账 +
   GAP-5 归属）/ B11F1 GAP-3 等；**编号续接**，每条写清「本 feature 做什么（复验 / 消费 /
   引用）· 不做什么（不重做实现 / 不回改上游记录 / 不改上游 spec 判据）」；
2. **最终 API 验收面矩阵**（spec 增量节内落表 · 逐项给 owner + 证据资产 + B25F1 验证动作）：
   - 门面 11 符号 / 契约层 52 符号 / runtime 32 / observability 8 / persistence 8 /
     COMPAT 机读段 59 行（clarify 轮 MUST 实测复核，不接受旧值 50/57/6）；
   - 同步最终面：`invoke` / `stream`（7 mode · v2 信封 · `subgraphs=True` 元组）/
     `stream_events` v3 → `GraphRunStream` / 状态四法（`get_state` / `get_state_history` /
     `update_state` / `bulk_update_state` + `StateUpdate` + `task_id`）/
     `interrupt` / `Command` / `Command.PARENT` / `Send` fan-out（GAP-1/2/3）/
     子图两形态 + ns + 跨层 HITL + delta 写侧 / `defer` / 节点策略六能力 /
     `get_graph(xray=…)` / `draw_mermaid()` / `draw_mermaid_png()` 真实渲染 /
     trace/span/JSONL/SQLite/查询 / OTLP 导出（可选项 `[otlp]` · 缺席 skip）/
     `MemorySaver` / `SqliteSaver` / `InMemoryStore` / `SqliteStore` / `get_store()` /
     `Runtime` 6 字段（含 `heartbeat`）/ `ExecutionInfo`；
   - 异步最终面（B30F1）：`ainvoke` / `astream` / `astream_events` →
     `AsyncGraphRunStream` / 异步状态四法 / `Checkpointer` 十法 async / `Store` 六法 async /
     `AsyncSqliteSaver` / `AsyncSqliteStore` / `NodeCancelledError` / 超时计时强制 /
     异步并发确定性失败（Q5=A STRICTER）/ 异步子图 / 跨层中断 / async fan-out（GAP-3）/
     条件边 async callable + 同步鸭子 `Runnable`；
   - **边界登记**（不是缺口、不写 v2）：`Runtime.server_info` / `control` 不交付（X-7 收窄）·
     `.subgraphs` 投影恒空（`GraphRunStream` / `AsyncGraphRunStream` · owner B8F2 后续增量）·
     `[otlp]` 可选 extra / 缺席 skip · `get_subgraphs` 保持内部不公开 · 条件边 `Runnable`
     为同步鸭子而非 langchain 本体；
   - **真实覆盖判据**：不是只列名字——每项必须给「可执行证据来源」（既有 acceptance /
     pytest / differential / demo / 五段式记录）与 B25F1 终验动作（直接复用 /
     聚合调用 / 新增最终面矩阵断言 / 文档核对）；
3. **GAP-1…GAP-5 最终验收闭合表**（spec 增量节内落表）：
   - GAP-1 `Send.timeout` fan-out 超时执行（B29F1 拒绝面 + B30F1 计时强制）→ 证据资产与复验动作；
   - GAP-2 跨子图 `Send` / `Command.PARENT`（B27F1 + B9F1 增量）→ 证据资产；
   - GAP-3 async fan-out（B30F1）→ 证据资产；
   - GAP-4 交互式 IDE / RPA 可调用钩子（运行期可调用面 / 事件流 / fan-out 5 键可重建证据 =
     B25F1 复验范围；**文档 / JSON schema / 示例 = B34F1 步 30**，见 Q4）；
   - GAP-5 OTLP / LangFuse 第三方对接映射（B35F1 映射 + B21F1 增量验收证据；**销账归属 =
     B25F1**）→ 证据资产与最终验收消费动作；**不重复上游销账**、不回改上游记录；
   - 每条给「上游 owner 已交付事实 + 证据资产路径 + B25F1 终验判定点」；**不重做实现**；
4. **验收载体扩展**（按 Q1/Q2 拍板）：
   - `harness/verification/B25F1/acceptance.py` 扩展（新步骤/闸口 A6… 或 V 系列 · 保留
     DEP/A1/A3/A4/A5 含义与退出码 0/1/2；CI `--skip-real` 可跑）；
   - `harness/demo/acceptance.py` 四组编排器的增量义务（是否新增核心组 / 或保持四组 +
     外部矩阵，按 Q1/Q2）；
   - 新验收脚本 / 测试 / 差分资产登记（如 `tests/runtime/test_b25f1_final_surface.py`、
     `harness/verification/B25F1/final_surface.py` 等命名由 plan/tasks 定；spec 只写要什么）；
   - **既有验收资产消费清单**：`harness/verification/B30F1/acceptance.py`（A1…A10）·
     B31F1 A1…A8 · B27F1 A1…A8 · B29F1 A1…A7 · B28F1 6/6 · B35F1 A1–A6 51 项 ·
     B21F1 A1–A5 + manual §6 SC-016/SC-017 · B22F1 A5–A8 · B23F1 验收 · B14F1/B15F1/B16F1/
     B20F1/B20F2/B24F1 既有资产 · 差分（D-01…D-04 + B30F1 D-01…D-22 等）；
   - 续接判据编号：FR-023… / SC-007… / D-05… / A6…（或 V 系列）——**clarify 轮实测当前最大编号
     后写死**，不得与旧编号冲突；
5. **旧口径历史化与文档重读义务**（拆分而不删）：
   - Status 增量状态；旧「不实现 async/子图/Store(v2)」注记历史；P-04 真实 PNG；
     docs-migration-contract 表重读；迁移说明 / README 中过时 `Store v1 不实现` /
     `子图/async v2` / `update_state 不支持 task_id` 等条目——在 spec 登记同批修订义务；
   - Y-01 / Y-02 / Y-03：保留既有登记与 v1 行为提示；Y-01 仍属 DIFF（本 feature 不改运行时）；
     但不得把已交付能力再写成「v2」；
6. **v1.0 完整性审计**（spec 增量节落表）：
   - 定义①：逐功能域列出 v1 owner + 交付状态 + 验收资产；确认**无 v1 runtime 项留给 v2**；
   - 定义②三点：① mermaid + PNG（含 xray）；② 事件流 + trace/span + 本地 + OTLP（含真实
     后端证据）；③ 可调用钩子/SDK（运行期可调用面归 B25F1 终验；文档化/示例归 B34F1 步 30）；
   - 计数 / 冻结面：门面 11 / 契约 52 / runtime 32 / observability 8 / persistence 8 /
     机读段 59；`dependencies == []`；`src/freegraph/` 零改动；`target.py` 零 diff；
7. **真实模型轮与记录**（按 Q3 拍板 + A-10）：
   - 既有 2026-11-26 A2 签字不可回改；增量证据以新节 / 新附件追加到
     `harness/verification/B25F1/manual-verification.md`（保留旧节）；或按 Q3 结论登记
     真实轮扩展口径；
   - 无凭据 / 环境受限 ⇒ 写明**环境偏离**（已完成 / 未完成范围），不得写「未验证 / 符合预期」
     替代实测；真实模型轮未跑不得宣布增量验收通过（若 Q3 要求）；
8. **下游承接 / 后续义务登记**：**B34F1**（文档 / 示例以 B25F1 终验结论 + 最终 API 面为准 ·
   不反向要求 B25F1 覆盖文档交付）· 其他后续维护义务登记；`COMPAT.md` 终验销账行待
   implement 轮更新（本轮只写入 spec 回溯义务表）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
**不要问**上游已有明确答案 / 已交付事实 / 执行点（例如：真实 API 形状、计数（clarify 轮
实测）、GAP-5 销账归属 = B25F1（B35F1 :15 已裁定）、不重复销账、`target.py` 只读、A-10 记录
不可回改、拆分而不删、零依赖 / 零出站红线、旧口径历史化义务等——这些照抄 / 实测即答案）。
只问下面这些「有多种可行验收形态 / 与现有冻结面或人工门禁冲突 / 需要发起者拍板」的点。

#### Q1. 最终验收载体的落点形态与 CI 接线

B25F1 现有 `harness/verification/B25F1/acceptance.py` 只有 DEP / A1 / A2 / A3 / A4 / A5；
新增最终能力面覆盖需要决定落点（仍不得新增正式 G 门禁编号、不得修改 `target.py`）。

- **A（推荐）**：**在既有 `harness/verification/B25F1/acceptance.py` 上增量扩展**——保留
  DEP / A1–A5 既有含义与 0/1/2 退出码，新增终验闸口（A6… 或 V 系列）：① 最终 API 面矩阵
  核验（同步 + async + 计数/冻结面）；② 既有各 feature 验收资产聚合复验（按可用性 skip /
  环境偏离纪律）；③ GAP-1…GAP-5 闭合项；④ 证据/文档守卫；CI 走 `--skip-real` 快速档，
  人工/发布走完整档。`harness/demo/acceptance.py` 四组编排器**可保持职责不变**或仅在需要时
  增组（plan 落）。理由：单一终验入口不分裂、复用既有 A-gate 语义、CI 可直接跑。
- **B**：**新增独立脚本**（如 `harness/verification/B25F1/final_surface.py`），
  `acceptance.py` 只做编排调用，旧 A1–A5 完全不动。代价：入口碎片化 / 需额外守卫对齐。
- **C**：**只做文档与记录层闭合**（spec/验收记录引用各 feature acceptance，不新增可执行
  终验码）。代价：终验不可一键复现（原则 V / VI 弱化）。

#### Q2. 最终 API 面覆盖口径（深度 vs 广度）

- **A（推荐）**：**分层覆盖**——① 全量 pytest + 差分 + 既有 per-feature acceptance
  （B30F1 A1…A10 / B31F1 / B27F1 / B29F1 / B35F1 等）作为能力证据；② 新增一份**最终面
  矩阵测试/探针**（同步 + async 关键 API 冒烟 + 公开计数/冻结面 + 文档 marker）；
  ③ GAP-1…GAP-5 闭合表逐条复验；不要求为每个 API 重写一套实现级测试。理由：与上游 owner
  的验收资产不重复、宽度够且成本可控。
- **B**：**统合大探针重写全覆盖**（把全部 API 场景集中到一个新脚本逐一重测）。代价：大量
  重复载体、与既有 acceptance/差分易漂移。
- **C**：**只补 B25F1 老基线缺的 async + 新 feature**（旧同步 API 只用老测试证明，不列
  最终矩阵）。代价：终验无法一眼核对「最终 API 面 = 已交付」完整清单。

#### Q3. 增量终验的真实模型轮口径

既有 2026-11-26 的 A2 真实模型轮签字仍有效（固定脚本 `target.py` 同步双跑）；新交付的
B27F1/B28F1/B29F1/B30F1 等多已显式登记「真实模型轮不适用（无模型依赖）」，B21F1/B35F1
有 OTLP 真实轮/消费义务。

- **A（推荐）**：**保留 2026-11-26 A2 历史签字 + 增量不强制新真实模型调用**：新能力按
  上游各自的真实轮处置（显式「不适用」登记 / B21F1/B35F1 证据消费 / 既有五段式记录引用）
  逐项列表；可选提供 `--real` 扩展探针，有凭据才跑、缺凭据登记环境偏离；终验以 fake +
  确定性 + 全量回归 + 既有真实轮证据闭合。理由：新增能力均模型无关（除非用户额外验证），
  避免把终验绑死在付费凭据上，且与 B29F1/B30F1 先例一致。
- **B**：**必须重新跑一轮真实模型**覆盖新 API（async/subgraph/store/OTLP/policies…），
  无可复用证据即不得完成；必要时多段专用探针。代价：需要真实凭据与网络，人工成本高。
- **C**：**仅复用 B25F1 历史真实轮，不设增量真实轮选项**（连 `--real` 扩展也不做）。
  代价：未来有凭据也无法一键补跑新面。

#### Q4. GAP-4 / B34F1 文档 Feature 的边界

2026-12-17 重排后 B34F1（文档 / 示例 / 文档化 JSON schema / 示例级图描述交换格式 /
GAP-4 文档化）位于 B25F1 终验**之后**（步 30）；但 COMPAT B25F1 行仍写「SDK」且要求
GAP-1…GAP-5 最终验收闭合。B25F1 不应反向替 B34F1 写文档或新 API。

- **A（推荐）**：**B25F1 终验只验「运行期可调用面 + 事件流 + fan-out 5 键可重建证据」**
  （`stream` 7 mode / `stream_events` / `astream` / `astream_events` / `stream(mode="tasks")`
  不内联描述符 / `PregelTask.id`/`path` ↔ `TraceRecord.task_id` 的 `fanout` 关联公式 /
  `TraceRecord.fanout` 必填 5 键 + 可选 `producer_node` 的**既有证据**），**文档 / JSON
  schema / 示例 / B34F1 本体判据留给 B34F1**；GAP-4 在 B25F1 记「运行期可调用面已闭合 ·
  文档级 owner = B34F1（步 30）」。理由：符合重排后序，避免终验与文档 Feature 互相阻塞。
- **B**：**B25F1 也覆盖 GAP-4 的文档 / JSON schema 验收**（把 B34F1 部分判据提前）。代价：
  违反 2026-12-17 重排「先终验、后文档」并造成返工。
- **C**：**B25F1 完全不提 GAP-4**（从 GAP-1…5 闭合表移除，交 B34F1 唯一承接）。代价：
  GAP-1…5 闭合表不完整，且运行期可调用面证据已存在却未消费。

#### Q5. 旧口径 / 旧契约与已签署记录的处置边界

B25F1 自己的 2026-11-26 `manual-verification.md` 已签字；`contracts/docs-migration-contract.md`
仍写占位 PNG / Store 不实现 / async/子图 v2；迁移说明 / README 也可能残留旧措辞。

- **A（推荐）**：**旧记录保持原样（A-10）· 增量证据追加到同一记录的新节（如 `## 6.`）并
  新增基线留痕**；旧 spec/contracts/文档中的过时口径在**增量节历史化 + 在 spec 登记同批
  重读/修订义务**（plan/tasks 改当前文档与契约，迁移说明/README 若过时则同批修订；不改
  旧记录正文）。理由：与 B21F1 增量先例一致、历史可追溯、避免篡改记录。
- **B**：**新开一份独立增量记录文件**（如 `manual-verification-increment.md`），旧记录
  完全不动，当前迁移说明/契约全部重写为最终面口径。代价：多一份记录载体，与既有守卫/
  路径可能分裂。
- **C**：**就地更新 B25F1 旧记录/契约/迁移说明为最终面**（只保留关键历史句）。代价：与
  原则 VIII / A-10「既有记录不可回改」及既有签字事实冲突（不推荐）。

> 若你觉得 Q5 已由既有先例（B21F1 增量追加 §6 / 拆分而不删）确定，可将其视为执行点不提问；
> 但若存在「旧记录是否追改 / 迁移说明由谁改」的实质语义选择，则 MUST 提问。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-18 B25F1 v1.0 最终验收扩展（增量 · 串行步 29 · post-B30F1）`（日期按实际）；
   旧条款（H-1…H-11 / Clarifications 17 条 / US1–US4 / Edge Cases / Upstream Parity
   P-01…P-07 / D-01…D-04 / X-01 / Y-01 / FR-001…FR-022 / SC-001…SC-006 / A1–A5 /
   Assumptions / B30F1 note）**保留**；仅对与当前事实冲突的旧口径逐条标注历史 / 替代 /
   增量注记（拆分而不删 · 原值保留）；增量编号**续接**（H-12…、FR-023…、SC-007…、D-05…、
   A6… 或 V 系列 · 裁定 / Q 续接 · clarify 轮实测最大编号写死，不得冲突）。
2. **新增 / 修订的 FR 与 SC 必须可测试**，至少覆盖：
   - 全部上游 B25F1 承接义务（H-12… · 逐项有 FR / 验收动作 / 证据资产 / 不越界声明）；
   - 最终 API 面矩阵（同步 + async · 计数 / 冻结面 · 每项有 owner + 证据来源）；
   - GAP-1…GAP-5 最终验收闭合（逐条 owner / 证据 / B25F1 复验动作 / 不重复销账）；
   - 验收载体扩展（按 Q1/Q2 · 退出码 0/1/2 · CI `--skip-real` 可跑 · 无正式新 G 编号）；
   - 真实模型轮 / 环境偏离 / 记录追加（按 Q3 + 原则 V + A-10）；
   - 红线：`src/freegraph/` 零改动 · `dependencies == []` · 无新公开符号 · 零出站 ·
     `target.py` 双重基线零 diff · `[otlp]` 缺席即 skip · 旧判据只增不放宽；
   - 旧口径历史化与文档重读义务（迁移说明 / README / contracts）；
   - 下游登记：B34F1 边界（Q4）· COMPAT 终验销账义务；
3. **v1.0 完整性**：spec 中不得把任何 v1 runtime 能力写成「留给 v2 / 后续再说」；每条能力
   给 v1 owner + 交付状态 + 证据资产；GAP-1…GAP-5 逐条有闭合判据；定义②三点逐条落表；
   明确 B25F1 只做终验不新增 runtime 行为；
4. **冻结面 / 回溯修订登记**：在 spec 中列出需要后续（plan/tasks/implement）回溯修订的
   文件与原因，至少：
   - `specs/b25f1-final-acceptance/spec.md`（本轮落点）· `plan.md` / `tasks.md`（增量计划与
     任务化 · 旧 `[X]` 不回退）· `checklists/requirements.md`（复验 / 补注）·
     `contracts/`（`acceptance-egress-contract.md` 新步骤 / `docs-migration-contract.md`
     旧表重读 / 其余按增量）· `quickstart.md` / `data-model.md`（若受影响）；
   - `COMPAT.md`（B25F1 行 :53 销账措辞 / 步 29 :114 状态 / 机读段计数核对 · **本轮不改**）;
   - `harness/verification/B25F1/{acceptance.py, manual-verification.md, 可能新增脚本}` ·
     `harness/demo/acceptance.py`（若 Q1/Q2 改）· `harness/demo/target.py`（**零改动**）；
   - `tests/runtime/test_b25f1_*.py` / `tests/differential/test_b25f1_*.py`（增量守卫 +
     **既有冻结断言扫描清单 · 沙箱实测补全 · 宪法 v1.11.0**）·
     `harness/proposals/更名与迁移说明.md` / `README.md`（旧口径重读 if stale）；
   - `specs/b35f1-otlp-production-validation/` / `specs/b30f1-async/` / `specs/b27f1-subgraph/` 等
     上游 spec 的**终验消费注记**（消费不重复销账 · 不改上游判据 · 视需要 plan 落）；
   - `harness/features/README.md` / `harness/features/B34F1_*` 承接注记（B25F1 终验结论
     消费方 · 只接线）；
   - `src/freegraph/`（**预期零改动**——除非发现必须的 runtime bug，但必须单独证明归属并走
     破冻结面程序；登记给 tasks · 本轮不动）；
   - **既有冻结断言扫描清单（沙箱实测 · MUST NOT 只凭推理）**：候选包括
     计数断言（门面 11 / 契约 52 / runtime 32 / observability 8 / persistence 8 /
     机读段 59）· `tests/runtime/test_b25f1_manual_record_guard.py`（记录追加后仍需过）·
     `tests/runtime/test_b25f1_acceptance.py`（acceptance 输出 / 退出码）·
     `tests/runtime/test_b25f1_docs_guard.py` · B25F1 既有 A1–A5 守卫等；
5. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`、其他 feature 的
   spec；本轮只产出 **spec 修订**（其余在 spec 中登记为后续义务）；
6. **澄清完成后**：写回 `specs/b25f1-final-acceptance/spec.md`；重新校验
   `specs/b25f1-final-acceptance/checklists/`（若存在，补注不删历史）；在完成报告中列出
   「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史 / 哪些是执行点」。

### 8. 完成标准

- B25F1 spec 不再包含与 2026-12-18 交付事实 / v1.0 圆满定义 / COMPAT 重排后序冲突的
  **现行** MUST：Status 增量状态 / 旧「不实现 async·子图·Store（v2）」/ P-04 占位 PNG /
  docs-migration-contract 旧表 / 旧承接口径全部完成历史标注或增量替代；
- 决策点 Q1…Q4（+ 必要时 Q5）都有明确答案并写进 Clarifications 新 Session + 增量节；
- **承接全量**：grep `B25F1` 于 `specs/*/spec.md` 与 `harness/features/*.md` 的全部承接
  义务均在 H-12… 或增量 FR 表落点（无遗漏）；
- **v1.0 完整性**：最终 API 面矩阵（同步 + async + 计数/冻结面）· GAP-1…GAP-5 闭合表 ·
  可视化三点 / 定义①审计落表；无「留给 v2」的 v1 runtime 项；记录每项证据资产与验证动作；
- **红线不破**：`src/freegraph/` 零改动 · `dependencies == []` · 零新增公开符号 ·
  零出站 · `target.py` 双重基线零 diff · 旧 A1–A5 / H-1…H-11 / FR-001…FR-022 /
  SC-001…SC-006 判据只增不放宽 · 不新增正式门禁编号；
- 列出下一棒要更新的文件与 feature（plan / tasks / 验收脚本 / 守卫 / COMPAT / 文档面）；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks / checklists**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT/代码，这是预期行为：
  本轮只把「终验要覆盖什么、怎么判定、边界在哪」定清楚；同步与实现放到后续步骤。
- 如果当前 active feature 不是 B25F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B25F1 是 COMPAT §4.1 的**第 29 步**（2026-12-17 重排后序；前置 = 步 28
  B30F1 ✅ 已于 2026-12-18 交付并人工验收通过；再往前步 1–27 同步面全部已交付）；
  **后继** = 步 30 **B34F1**（文档 / 示例 Feature · 以 B25F1 终验结论 + 最终 API 面为准）。
- **承接义务（现行）**：① 破冻结面的 feature MUST **同批扫描既有冻结断言**（沙箱实测 ·
  宪法 v1.11.0）；② MUST **同批同步**对应 `harness/verification/<feature>/` 与文档；③ 引用
  公开面时按**现行口径**重读 —— 门面 **11** / 契约层 **52** / runtime **32** /
  observability **8** / persistence **8** / COMPAT 机读段 **59** 行；④ 既有
  `manual-verification.md` / 其他 feature 记录**不可回改**（A-10 · 只追加新节 / 引用）。
- **探针基线**（2026-12-18 取证 · clarify 轮 MUST 重跑复核）：
  - B25F1 现状：Accepted 2026-11-26 · H-1…H-11 · FR-001…FR-022 · SC-001…SC-006 ·
    A1–A5 · `harness/verification/B25F1/acceptance.py` DEP/A1/A2/A3/A4/A5 ·
    `harness/demo/` 四组（graph_core / agent_loop / visualization / diagnostics）+
    target fake 旁路 · 8 个 B25F1 runtime 测试 + 差分测试；
  - B30F1 现状：A1…A10 全 PASS · 全量回归 **4022 passed / 21 skipped**（对照 Green
    Baseline 3922/21）· 契约 50→52（+`AsyncGraphRunStream` / `NodeCancelledError`）·
    persistence 6→8（+`AsyncSqliteSaver` / `AsyncSqliteStore`）· `Runtime` 5→6（+`heartbeat`）·
    COMPAT 机读段 57→59 · 差分 D-01…D-22 场景组 · manual §2.5 真实模型轮「不适用」显式登记；
  - 其他上游已交付：B27F1 子图/ns/跨层 HITL/xray/PARENT/delta · B28F1 defer · B29F1 节点策略
    六能力 + GAP-1 拒绝面 · B31F1 Store 全套 · B21F1 OTLP 增量 + B35F1 GAP-5 映射 ·
    B22F1 xray 渲染 · B23F1 真实 PNG · B33F1 渲染器；
  - 上游：`langgraph 1.2.11`（`pyproject.toml` 钉死）· 本 feature 零运行时行为改动 ⇒
    Upstream Parity 旧 P-01…P-07 保留 + 增量注记（P-04 真实 PNG 已交付等）；
  - ⇒ **缺口 = 终验扩面与判定方式（Q1/Q2）· 真实模型扩展口径（Q3）· GAP-4/B34F1 边界（Q4）·
    记录/旧口径处置（Q5）**；不是重做任何运行时能力。
- 参考资料：`harness/reports/图框架的行业定位.md`（§2 可视化三层 · 旧定位已被 COMPAT v1
  清单 + 交付事实取代）· `harness/docs/` 官方文档镜像 · `COMPAT.md` B25F1 行 / 步 29 /
  依赖边表 · `harness/features/B25F1_双跑验收与迁移说明.md` 全部承接注记 ·
  `specs/b30f1-async/`。
