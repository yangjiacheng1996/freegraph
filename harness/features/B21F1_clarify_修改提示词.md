# B21F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B21F1 spec（`[otlp]` OTLP 导出插件与后端对接 · **已交付** ·
> 2026-11-24 基线 · FR 至 FR-041 · SC 至 SC-015 · D-601…D-608 · X-1…X-5 ·
> 验收 A1–A5 · 裁定至 21 / Q 至 Q6 · 实测基线 E-1…E-3）做「**OTLP 验收落地 ·
> 真实后端验收闭合 · 串行步 27 · v1.0 可视化圆满镜头 ②**」的增量修订。本文件不是
> 新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **背景一句话**：B35F1（2026-12-11 · 串行步 15 ✅）已交付 **OTLP 生产级验证**
> （gRPC stub 真 wire + 进程内双接收端实跑 + span 正确性五项断言 + 三后端**数据级剖面**
> + 失败隔离四形态 + **GAP-5 fan-out 映射落地** · 一键验收 A1–A6 全绿 51 项），
> 但其三后端对接止于**数据级剖面**（Langfuse 仅 HTTP · as-of 2026-12-11），
> **真实后端实例级验收仍是缺口**；COMPAT 串行步 27 =「**B21F1 OTLP · 补 · 前置 15 ·
> OTLP 验收落地**」（:112）+ 依赖边「B35F1 → B21F1（验收）」（:150）⇒ 本增量兑现
> **验收落地与闭合**：SC-015「真实后端冒烟」（现口径 = **可选**）的实现或登记 +
> COMPAT 销账与旧口径重读 + 上游锚点重核（B35F1 :129 登记「锚点重核归下一个触碰
> 该条的轮次」⇒ **本步即该轮**）+ 下游承接注记——**不是**重做 exporter
> （`OtlpExporter` 公开形态 / `[otlp]` 闭包 / 默认关闭 / 零 env / 失败隔离 / 同步语义
> 全部由 **B21F1 spec「形态锁定裁定 §1–§7」+ B35F1 spec :13 范围提醒**锁定 · plan 不得再翻）。
>
> **执行前必须确认 active feature 是 B21F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b21f1-otlp-export` 结尾。
> `.specify/feature.json` 已切到 B21F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B21F1（`[otlp]` OTLP 导出插件与后端对接 ★ · 已交付（2026-11-24 · M4）·
前置 B18F1 / B19F1 / B20F2 / B14F1 / B11F1（承接）· 后继 B25F1 终验（:849 承接）·
本增量对应 COMPAT 串行步 27 · 依赖边 B35F1 → B21F1（验收））** 的现有 spec 做一次
**增量修订**：让「OTLP 导出」从「**stub 级生产验证 + 三后端数据级剖面**」走到
「**真实后端验收闭合**」——兑现 v1.0 圆满定义镜头 ② 的最后一环
（**运行时事件流数据可导出、可被加载到第三方平台例如 LangFuse** · 见 §2），
且**导出器形态零重开**（`OtlpExporter` / `[otlp]` 闭包 / 映射表 / 失败隔离全部沿用
形态锁定裁定 · **零新增依赖** · `dependencies = []` 不变 · 零出站红线不破）。依据：

- **`COMPAT.md` 的串行步 27 行**（:112 ·「B21F1 OTLP | 补 | 前置 15 | OTLP 验收落地」）；
  **依赖边**（:150 · B35F1 → B21F1（验收））；**B18F1–B21F1 可观测组行**（:49 ·
  「OTLP 真部署验证 + 第三方后端对接」——注记已挂 B35F1 交付 · **本步销账不重复**：
  B35F1 销「生产验证 + GAP-5 映射 + 三后端剖面」· 本步销「**验收落地 + 真实后端证据
  + 旧口径重读**」）；`OtlpExporter` 机读行（**:261** ·「不支持（无上游对应 /
  自由设计 · DIFF）· B21F1 D-1」= 重读核对项）；**E 域行**（:274 ·「**OTLP 未真部署
  验证**」= **旧口径待重读**——B35F1 已交付 stub 级生产验证 ·「真部署」若指真实后端
  实例则仍是缺口 ⇒ 决策点 Q1）；§0 已对齐基线、`## v1 圆满清单`；
- **B35F1 的承接事实**（2026-12-11 · 串行步 15 ✅）：`specs/b35f1-otlp-production-validation/spec.md`
  —— :13 **范围提醒**（本 feature 是生产验证 + 映射落地 · 不是重做 exporter ·
  形态由 B21F1 锁定）· :15 **后继指名**（「步 27 **B21F1 OTLP 验收落地**（依赖边
  B35F1 → B21F1（验收））+ B25F1（GAP-1…GAP-5 最终验收闭合 · GAP-5 销账）」）·
  :129 **版本漂移登记**（langchain-core 1.7.6→1.9.1 / langsmith 0.14.17→0.16.8 ·
  「锚点重核归下一个触碰该条的轮次」⇒ **本步触碰 P-01…P-07 ⇒ 本步兑现重核**）·
  P-01…P-05（上游内核无 OTLP exporter · 自研区 ③/①）；
- **v1.0 圆满定义**（发起者 · 2026-12-17 · 见 §2）——镜头 ② 的「可被加载到第三方
  平台」需要**真实后端级证据**；B21F1 的 **SC-015（真实后端冒烟 · 现口径 = 可选** ·
  「优先 Phoenix / OpenLIT · Langfuse 亦可 · 不可得 ⇒ 桩证据 + 发起者追认 ·
  **MUST NOT 静默降级**」· spec :778-782）是本增量的天然锚点。

即：

1. **验收落地主体**——SC-015 的实现或登记（**决策点 Q1** · 真实后端 wire 级验收的
   形态与后端选择）；B21F1 自身验收 **A1–A5 在当前状态复验**（post-B35F1 / B27F1 /
   B23F1 · `harness/verification/B21F1/acceptance.py` 实跑 + 记录）；三后端示例
   （`harness/examples/B21F1/{langfuse,phoenix,openlit}.py` · B35F1 已升级生产级）
   与 README「可观测 / OTLP 导出」章节（FR-041）现状核对；
2. **COMPAT 销账与旧口径重读批**（执行点 · clarify 轮实跑 + 源码双证后写死）：
   :112 步 27 状态销账 · :274 E 域行「OTLP 未真部署验证」重读注记 · :261
   `OtlpExporter` 机读行核对 · :49 组行**承接注记**（不重复销账 · 见上）·
   B21F1 spec **Status 行「Draft」订正**（M4 已交付 · 历史遗留）·
   行业定位报告旧定位注记（§3-7 · 只注记不改正文）；
3. **上游锚点重核**（执行点 · B35F1 :129 登记已把义务交给本步）：B21F1 时代锚点
   （langchain-core 1.7.6 / langsmith 0.14.17 · P-01…P-07 / E-1…E-3 所引）按当前
   `.venv`（langgraph 1.2.11 + langchain-core **1.9.1** + langsmith **0.16.8** ·
   OTel Python 1.46.1 时代）重核；**重核范围 = 本增量触碰的锚点**；漂移大则登记
   （原则 XI「换版本 MUST 重新核实」）；
4. **GAP-5 边界**（执行点 · **B35F1 spec :15 已裁定** · **不问**）：GAP-5 销账归
   **B25F1 终验**（步 30）——本步只做**验收侧准备与承接注记**（B25F1 承接条款 :849
   「真实模型轮含 OTLP 导出证据」+ GAP-1…5 最终验收闭合），MUST NOT 重复销账；
5. **两个决策点拍板**（Q1 真实后端验收形态 · Q2 LangFuse 专项——见 §6 · 均须走完整
   程序）；
6. **验收载体**——`harness/verification/B21F1/`（acceptance 扩展 + manual-verification
   增量节 · 同批 · 已有目录则扩展）+ 示例现状核对 + **冻结断言扫描清单（沙箱实测 ·
   宪法 v1.11.0）**——候选红点：`harness/verification/B21F1/acceptance.py`（A1–A5
   判据现状）· `harness/verification/B35F1/acceptance.py`（A1–A6 · **不重复销账**
   核对）· `tests/` 中 OTLP 相关用例（`[otlp]` extra 缺席即 skip 纪律 · MUST NOT
   把 extra 变必需）· freeze guards / 计数断言（门面 11 / 契约层 50 / runtime 32 /
   机读段 57 行恒定 · `OtlpExporter` 在 `freegraph.observability.__all__` 只增面）——
   **MUST 实测列全 · MUST NOT 只凭推理**；
7. **v1.0 完整性审计**——按 §2 定义审计 B21F1 在「可视化三点」中的位置：镜头 ②
   事件流导出链的**闭环表**（见 §5-6）；镜头 ①（runtime 对齐）对本 feature 的审计 =
   「上游内核无 OTLP exporter（P-01 · LangSmith SaaS 需账号）⇒ 本步**无新增对齐项**」
   的复核（clarify 轮按原则 XI 重核上游可观测出口面是否演进）；镜头 ③ = B34F1
   （SDK 钩子 · 与本 feature 无直接关系 · 注记即可）。

本次**只在 spec 层面工作**：

- 修改 `specs/b21f1-otlp-export/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（:112 步 27 销账 · :274 E 域重读 · :261 机读行核对 ·
  :49 组行承接注记）/ `specs/b35f1-otlp-production-validation/`（**验收落地兑现注记** ·
  拆分而不删）/ 下游 feature（**B25F1**（GAP-1…5 终验 + 真实模型轮 OTLP 证据承接 ·
  :849）/ **B34F1**（无直接关系 · 注记））/ `harness/verification/` + `harness/examples/`
  的同批同步义务 / `plan.md` / `tasks.md` 的后续回溯修订义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（发起者定义 · 2026-12-17 · 本次审计的镜头）

1. **runtime 能力是第一目标**。80% 价值是 runtime ⇒ 本项目**永远跟踪** LangGraph /
   其他同类图框架的 runtime 能力；项目完结后若发现更优秀的 runtime 设计，应**积极
   更新**本项目。**v1 阶段 freegraph 就应对齐上游 LangGraph 的全部 runtime 能力，
   不允许留给后续 v2**（治理机制 = 宪法原则 XI「上游版本变化重新核实」+ 原则 XII
   「最优设计优先」+ COMPAT 维护规则——机制已在，照章执行）。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**（B22F1 基础面 +
   增量簇框 ✅ · PNG 真实渲染 B23F1 增量 ✅）；② **运行时事件流数据可导出**，
   **能加载到第三方平台（如 LangFuse）**（B8F2 stream ✅ + B18F1–B21F1 trace/span/
   本地存储/OTLP ✅ + B35F1 生产验证 ✅ + **本步验收落地**）；③ 图框架**不亲自实现
   交互式调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，让后续开发者基于图框架
   开发出自己的 IDE / RPA 工具（B34F1 · 步 28）。
   一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B21F1 在其中的位置**：镜头 ② 的**标准协议出口侧**——OTLP 是「可被加载到第三方
> 平台（LangFuse / Phoenix / OpenLIT / 任意 OTel 后端）」的**标准化通道**（B35F1
> P-01：上游对应物是 LangSmith 私有 SaaS · 需账号 ⇒ freegraph 以 OTLP 标准协议 +
> 本地 trace 实现同能力且零账号）。本增量 = 镜头 ② 闭环表的**最后一环**（真实后端
> 验收）。**参考** `harness/reports/图框架的行业定位.md`（§2.1 三层 / §2.2 上游取证 /
> §2.3 freegraph 现状 / §6.4 定位结论）。⚠️ 该报告的旧定位（§2.3「占位 PNG / 仅
> xray 签名兼容」等）已被 **B23F1 / B27F1 交付事实 + COMPAT v1 圆满清单**取代——
> 以 COMPAT v1 清单 + 发起者本定义为准；报告仅取分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**串行步 27 行**（:112 ·「B21F1 OTLP | 补 | 15 | OTLP 验收落地」）、
   **B18F1–B21F1 可观测组行**（:49 ·「OTLP 真部署验证 + 第三方后端对接；
   Runtime.execution_info；trace 字段对齐 OTel GenAI semconv」+ B35F1 交付注记）、
   **B35F1 行**（:67 · 2026-12-11 已交付销账注记）、**步 15**（:100 · B35F1）、
   **依赖边**（:148-150 · B35F1 → B21F1（验收））、`OtlpExporter` 机读行（**:261**）、
   **E 域行**（:274 ·「OTLP 未真部署验证」= 旧口径）、§0 已对齐基线、
   `## v1 圆满清单`
2. `.specify/memory/constitution.md`（原则 **I 零出站 / IV 可诊断性（OTLP 标准协议
   输出）/ V 人工验收 / VI 规格驱动（判据级追溯 v1.11.0）/ VII 契约冻结 / VIII 证据
   与术语 / X 兼容矩阵 + 署名头 / XI 上游优先（逐字 · 版本重核实）/ XII 最优设计**；
   尤其 **v1.17.0**（`[otlp]` = v1.0 唯一具名 extra 例外 · 2026-11-24）· **v1.14.0**
   （拆分而不删））
3. `specs/b21f1-otlp-export/spec.md`（**旧基线** · **形态锁定裁定 §1–§7**（:60-230 ·
   plan 不得再翻）· FR-001…FR-041 · SC-001…SC-015（**SC-015 真实后端冒烟 · 可选**
   · :778-782）· 验收判据 A1–A5（:783-800 · = 立项书 §5.2 B21F1 小目标）·
   D-601…D-608 · X-1…X-5 · P-01…P-07 · 实测基线 E-1…E-3（2026-11-21）·
   裁定至 21 / Q 至 Q6 · ⚠️ **Status 行「Draft」= 历史遗留**（M4 已交付）·
   ⚠️ **:849 下游承接**（B25F1 真实模型轮含 OTLP 导出证据 · 本增量承接注记核对）·
   §5 破冻结面清单（:548-560 · `[otlp]` 唯一例外 / G3 白名单 / G26 例外 /
   `observability.__all__` 只增）+ `contracts/`（otlp-exporter-contract ·
   span-to-otlp-mapping-contract · backend-examples-contract ·
   dependency-and-gate-contract · upstream-parity）+ `research.md` + `data-model.md`
   + `quickstart.md` + `checklists/`
4. **B35F1 承接母版**（本增量的权威输入）：`specs/b35f1-otlp-production-validation/spec.md`
   （:13 范围提醒 · :15 后继指名 · :129 版本漂移登记「锚点重核归下一个触碰该条的
   轮次」· P-01…P-05 · GAP-5 映射落地 + 销账归 B25F1）+
   `harness/verification/B35F1/{acceptance.py,manual-verification.md}`（A1–A6 · 51 项）
5. 上游源码与文档（**行号 MUST 在 clarify 轮重新核实** · 当前 `.venv`：
   `langgraph 1.2.11` + `langchain-core 1.9.1` + `langsmith 0.16.8` · OTel Python
   1.46.1 时代）：
   - **上游内核无 OTLP exporter**（B21F1 P-01 取证 · B35F1 P-01 沿用——其可观测出口
     = LangSmith 专有 SaaS · 需账号）⇒ 本 feature 主体落原则 XI **自研区 ③**；
   - LangSmith 侧 OTel 摄取口径（`harness/docs/_official/_llms/_llms/agent-development-lifecycle/monitor.txt:49`
     「Trace with OpenTelemetry」· `LANGSMITH_OTEL_ENABLED` + OTEL fanout via
     Collector——**产品摄取口径 · 非 langgraph 内核能力** · B35F1 :131 已锁定此解读）；
   - OTel GenAI semconv（B18F1 属性面 allowlist 的对标基准）+ 三后端 OTLP 摄取公开
     文档（as-of 日期纪律）
6. **探针初值**（2026-12-11 / 12-17 已取证 · clarify 轮 MUST 重跑复核）：
   - **B21F1 现状**：`[otlp]` extra（`opentelemetry-api` + `opentelemetry-sdk` +
     `opentelemetry-exporter-otlp-proto-grpc` · gRPC-only · 无元包 / 无 HTTP exporter /
     无 `requests` / `certifi`）；`OtlpExporter`（`endpoint=` / `exporter=` 双模式 ·
     恰好传一个 · `insecure` 默认 False · 同步导出 · `TraceSink` 三方法 ·
     `export_errors` / `last_error` 诊断面）；三示例
     `harness/examples/B21F1/{langfuse,phoenix,openlit}.py`（B35F1 已升级生产级 ·
     `--help` / 干跑不要求用户侧依赖 · 真实导出才惰性导入）；验收 A1–A5；
   - **B35F1 现状**：stub 真 wire + span 正确性五项断言 + 三后端**数据级剖面**
     （Langfuse 仅 HTTP · as-of 2026-12-11）+ 失败隔离四形态 + GAP-5 fan-out 映射
     （载体 = 专用 fan-out span · `freegraph.fanout.*` 5 必需键 + 可选
     `producer_node`）；`src/freegraph/observability/_otlp_{mapping,exporter,transport,fanout}.py`；
   - **SC-015 现状 = 可选冒烟**（spec :778-782 · 优先 Phoenix / OpenLIT · Langfuse
     亦可 · 不可得 ⇒ 最小/桩接收端证据 + manual-verification 写明未验证项 + 发起者
     追认 · **MUST NOT 静默降级**）；
   - **COMPAT :274「OTLP 未真部署验证」= 旧口径**（B35F1 已交付 stub 级生产验证；
     「真部署」若指**真实后端实例**则仍是缺口 ⇒ 决策点 Q1）；
   - **上游**：langgraph 内核零 OTLP exporter（P-01）；langchain-core 1.7.6→**1.9.1** /
     langsmith 0.14.17→**0.16.8** 漂移（B35F1 :129 登记 · 本步重核）；
   - ⇒ **缺口 = 真实后端验收落地（Q1/Q2）+ 销账/重读批 + 锚点重核**；导出器本体
     **零工作**（形态锁定 · 除非 Q1/Q2 拍板出例外）。
7. `harness/reports/图框架的行业定位.md`（§2.1 可视化三层 / §2.2 上游取证 /
   §2.3 freegraph 现状 / §6.4 定位结论——镜头 ② 的分析框架；**旧定位已被 COMPAT v1
   清单 + B23F1/B27F1 交付事实取代**）
8. 当前代码 / 工件（只读）：`src/freegraph/observability/_otlp_mapping.py`（Span→OTLP
   映射 · 只读 11 字段）· `_otlp_exporter.py` / `_otlp_transport.py` / `_otlp_fanout.py`
   · `harness/examples/B21F1/`（含 README.md）· `harness/verification/B21F1/` ·
   `harness/verification/B35F1/` · B21F1 feature 提示词初稿
   `harness/features/B21F1_OTLP导出插件与后端对接.md`（含「下游承接」各节 · :160-181）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 代码 / 文档现状） | 当前权威（v1 圆满定义 / B35F1 交付事实 / 上游现状） | 处置 |
|---|---|---|
| **SC-015 真实后端冒烟 = 可选**（不可得 ⇒ 桩证据 + 追认） | v1 圆满定义镜头 ②「**能加载到第三方平台（如 LangFuse）**」要求真实后端级证据；B35F1 已把 stub 级做到生产验证 ⇒ 真实后端实例级是**最后缺口** | **决策点 Q1/Q2 拍板**（实现 or 登记 or 交 B25F1）；拍板后 SC-015 判据化 |
| **COMPAT :274 E 域行「OTLP 未真部署验证」** | B35F1 已交付 stub 级生产验证（2026-12-11）；「真部署」语义需重读（真实后端实例 = Q1 对象） | 重读注记（拆分而不删 · 指向本增量结论） |
| **COMPAT :49 组行注记「见 B35F1 · 已交付」** | 步 27 仍需销账（验收落地）——**不重复销账**：B35F1 销「生产验证 + 映射 + 剖面」· 本步销「验收落地 + 真实后端证据 + 重读」 | :112 步 27 销账 + :49 承接注记 |
| **B21F1 spec Status「Draft」** | M4 已交付（2026-11-24 · A1–A5 全绿） | 增量节顺手订正（拆分而不删） |
| **B21F1 时代上游锚点**（langchain-core 1.7.6 / langsmith 0.14.17 · P-01…P-07 / E-1…E-3 所引） | B35F1 :129 登记漂移（1.9.1 / 0.16.8）+「锚点重核归下一个触碰该条的轮次」 | **本步兑现重核**（范围 = 本增量触碰的锚点 · 漂移大则登记） |
| **行业定位报告 §2.3**（「占位 PNG / 仅 xray 签名」等） | B23F1 / B27F1 已交付真实渲染与 xray 数据面 | 只注记不改正文（spec 内注记 · 报告 = 分析框架） |
| **GAP-5 销账归属** | B35F1 spec :15 已裁定：销账归 **B25F1 终验**（步 30） | 本步**不重复销账** · 只做验收侧准备 + 承接注记（:849） |
| **`[otlp]` extra 缺席纪律**（B35F1 :122） | 缺席即 skip · MUST NOT 把 extra 变必需 | 增量用例 MUST 沿用（Q1 实现时尤其） |

### 5. B21F1 本次要覆盖的改动面

来自 `COMPAT.md` 的步 27 行（:112）与 v1.0 圆满定义：

1. **验收落地主体**：SC-015 实现或登记（按 Q1/Q2 拍板判据化）；A1–A5 现状复验
   （`harness/verification/B21F1/acceptance.py` 实跑 + 记录）；三示例 + README OTLP
   章节现状核对（B35F1 升级后形态 · OpenLIT 旧路径 404 风险说明 as-of 更新 · SC-009）；
2. **销账 / 重读批**（逐项上游实跑 + 源码双证）：COMPAT :112 / :274 / :261 / :49 ·
   spec Status · 行业定位报告注记（见 §4 表）；
3. **上游锚点重核**（B35F1 :129 义务 · 范围 = 本增量触碰的 P-01…P-07 / E-1…E-3
   锚点 · 当前版本 1.9.1 / 0.16.8 / OTel 1.46.1 时代）；
4. **两个决策点处置写死**（Q1 真实后端验收形态 · Q2 LangFuse 专项——见 §6）；
5. **契约面预期**：**零新增依赖**（`[otlp]` 闭包不变 · `dependencies = []` 不变 ·
   G21/G23 恒绿）· **零新增公开符号**（`OtlpExporter` 已在 `observability.__all__` ·
   门面 11 / 契约层 50 / runtime 32 / 机读段 57 行恒定）· 导出器形态零重开
   （形态锁定裁定 §1–§7 · 除非 Q1/Q2 拍板出例外并走破冻结面全程序）；
6. **v1.0 完整性审计 · 镜头 ② 闭环表**（spec 增量节内落表 · 逐环给 owner + 状态）：

   | 环节 | owner | 状态 |
   |---|---|---|
   | 运行时事件流（7 mode + 信封） | B8F2 | ✅ |
   | trace / span 生产（三级 span + 必带四项） | B18F1 | ✅ |
   | 本地存储 + 查询（JSONL / SQLite） | B20F1 / B20F2 | ✅ |
   | OTLP 标准协议导出（gRPC-only + `exporter=` HTTP 模式） | B21F1 | ✅ |
   | 生产级验证（stub wire + GAP-5 映射 + 三后端剖面 + 失败隔离） | B35F1 | ✅ |
   | **真实后端验收（可被加载到第三方平台）** | **本步（步 27）** | **Q1/Q2 拍板** |
   | 终验闭合（GAP-1…5 + 真实模型轮 OTLP 证据） | B25F1（步 30） | 承接登记（:849） |
   | SDK 钩子（IDE / RPA 可调用） | B34F1（步 28） | 镜头 ③ · 注记 |

   **镜头 ① 审计**：上游内核无 OTLP exporter（P-01）⇒ 本步无新增 runtime 对齐项
   （clarify 轮按原则 XI 复核上游可观测出口面是否演进）；**不允许**把任何 runtime 项
   写成「留给 v2」。
7. **下游承接登记**：**B25F1**（GAP-1…5 最终验收 + 真实模型轮含 OTLP 导出证据 ·
   :849 承接条款核对 + 本步验收证据的消费方）；**B34F1**（无直接关系 · 注记）；
   **B30F1**（async · OTLP 导出为同步语义 FR-013 · 预期无镜像义务 · clarify 轮核对）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点（GAP-5 边界（B35F1 :15 已裁定）/ 销账不重复（:49 注记
已挂）/ Status 订正 / 锚点重核义务（B35F1 :129 已登记）/ extra 缺席 skip 纪律等
**行为形态 = 执行点**：clarify 轮实跑后**照抄钉死**，MUST NOT 拿来问）；
只问下面这些「上游有多个可选形态 / 与现有冻结面或宪法冲突 / v1.0 圆满定义需要
拍板」的点。

#### Q1. 真实后端验收的形态（SC-015 从「可选」走到哪里）

SC-015 现口径 = **可选冒烟**（优先 Phoenix / OpenLIT · Langfuse 亦可 · 不可得 ⇒
桩证据 + 发起者追认 · MUST NOT 静默降级）。B35F1 已把 **stub 级**做到生产验证
（真 wire + 五项断言）⇒「真实后端**实例**级验收」是镜头 ② 的最后缺口。零出站红线
约束：**用户显式启用的本地后端（loopback）= 用户发起的合法出站**（FR-010 口径 ·
不计入框架零出站违例 · SC-002 / A4 判据不变）。

- **A（推荐）**：**本步实现真实后端 wire 级验收**——本地 **Phoenix**（gRPC 原生 ·
  与 `[otlp]` gRPC-only 闭包最贴合 · 本地实例 / docker · loopback）跑一次真实导出 +
  span 落地断言（trace_id / span 树 / 属性面可机读判定）；**环境不可得 ⇒ skip +
  登记**（缺席即 skip 纪律 · manual-verification 写明待补项 · MUST NOT 静默降级）。
  理由：① 镜头 ②「可被加载到第三方平台」需要**真实实例级**证据（stub ≠ 真实后端）；
  ② Phoenix 是最轻且最合规的路径（gRPC 原生 · 无需用户侧额外包 · `[otlp]` 闭包内）；
  ③ skip 纪律保住 CI 确定性（不在 CI 强依赖 docker）。
- **B**：**维持 B35F1 stub + 数据级剖面口径**——SC-015 保持「可选」，本步只做验收
  闭合（A1–A5 复验 + 销账重读批），真实后端证据走 manual-verification 追认路线。
  代价：镜头 ② 的「可被加载」停在「剖面 + stub」证据级。
- **C**：**全部交 B25F1**（步 30 终验 · 真实模型轮含 OTLP 导出证据 · :849 承接）——
  本步只销账 + 重读。代价：步 27 空心化（COMPAT 该行无实质交付）。

#### Q2. LangFuse 专项验收（发起者点名的平台）

发起者圆满定义点名「加载到第三方平台**例如 LangFuse**」。LangFuse 现状：**仅 HTTP**
（B35F1 剖面 · as-of 2026-12-11）⇒ 接入需用户侧自装官方 HTTP exporter +
`exporter=` 模式（B21F1 FR-002 锁定 · `[otlp]` 不含 HTTP exporter）；真实实例验收
还需本地 LangFuse 容器（较重）。**若 Q1 = B / C，本题自动作废。**

- **A（推荐）**：**Phoenix wire 级（Q1=A）为唯一真实实例证据 + LangFuse 走
  「示例 + 数据级剖面 + 文档」闭合**——B35F1 剖面已存在 ⇒ 本步做 as-of 更新 +
  README / 示例重读 + `exporter=` 接入说明核对。理由：LangFuse 真实实例验收的
  环境依赖（用户侧包 + 容器）最重且 CI 不可保证；Phoenix wire 级已足以证明
  「OTLP 标准协议 → 第三方平台可加载」的命题成立。
- **B**：**LangFuse 本地实例真实验收**（langfuse SDK / HTTP exporter + 本地容器 ·
  wire 级证据落 LangFuse）——证据最贴合发起者点名 · 但环境依赖最重。
- **C**：**两者都做**（Phoenix wire 级进自动化 + LangFuse 本地实例**人工冒烟** ·
  manual-verification 五段式 · 原则 V 人工门禁 · 不进 CI）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B21F1 OTLP 验收落地（增量 · 串行步 27）`；
   旧条款（形态锁定裁定 §1–§7 / FR-001…FR-041 / SC-001…SC-015 / 用户故事 /
   `## Upstream Parity`（P-01…P-07 · D-601…D-608 · X-1…X-5）/ 验收判据 A1–A5）
   **保留**，但逐条标注哪些是历史、哪些被本增量替代或**补充注记**（SC-015：注记
   「按 Q1/Q2 处置」；Status 行：订正；A5：注记「真实后端证据按 Q1 落地」）；
   增量 FR 编号**续接 FR-041**、SC **续接 SC-015**、D **续接 D-608**、X **续接 X-5**、
   E **续接 E-3**（clarify 轮复核写死）、裁定编号**续接 22**、Q **续接 Q7**、T
   续接既有最大（若无则 T-1 起 · 复核写死）。
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 对跑场景），至少覆盖：
   - 验收落地主体（Q1/Q2 拍板后的判据：真实后端导出 + span 落地断言 or 登记口径；
     A1–A5 复验；示例 + README 现状）；
   - **零依赖红线**（`[otlp]` 闭包不变 · `dependencies = []` 不变 · 零新增公开符号 ·
     G21/G23/G26 恒绿）；
   - **零出站红线**（SC-002 / A4 判据不变 · 本地后端 = 用户显式启用的合法出站 ·
     FR-010 口径 · 默认路径框架出站 == 0）；
   - **既有冻结面逐字不破**：`OtlpExporter` 公开形态（`endpoint` / `exporter` /
     `insecure` / `headers` / `timeout` / `on_error`）· `TraceSink` 三方法 ·
     `Span` 11 字段 · B11F1 §C.4 fan-out 字段名 · 同步语义（FR-013）·
     extra 缺席即 skip 纪律（MUST NOT 把 extra 变必需）；
   - **销账 / 重读批清单**（COMPAT 四处 + Status + 报告注记 · 逐条给处置）。
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / 平台化再说」；
   每条缺口给 **v1 owner**（本 feature / B25F1 / B34F1 / 登记生效条件的后续增量）；
   镜头 ② 闭环表（§5-6）落进增量节。
4. **上游证据**：每条上游引用标注版本 + `路径:行号`（§3-6 已给初值；clarify 轮
   MUST **重新核实** · 含 1.9.1 / 0.16.8 漂移登记）；行为断言 MUST 有实测支撑
   （尤其：本地后端可用性探针 · 三示例 `--help` / 干跑 · acceptance 实跑）。
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b21f1-otlp-export/spec.md`（本轮落点）
   - `COMPAT.md`（:112 步 27 销账 · :274 E 域重读 · :261 机读行核对 · :49 组行
     承接注记；机读段 57 行恒定）
   - `specs/b35f1-otlp-production-validation/`（**验收落地兑现注记** · 拆分而不删 ·
     :15 后继指名的兑现回填）
   - 下游承接注记（**B25F1**（GAP-1…5 终验 + 真实模型轮 OTLP 证据 + 本步证据消费 ·
     :849 承接条款）/ **B34F1**（注记）/ **B30F1**（同步语义 · 预期无镜像义务 ·
     clarify 轮核对））
   - `harness/verification/B21F1/`（acceptance 扩展 + manual-verification 增量节 ·
     五段式）+ `harness/examples/B21F1/`（README / 示例现状 · 按 Q1/Q2）
   - `harness/features/README.md` + 下游提示词初稿承接注记
   - `src/freegraph/`（**预期零改动**——除非 Q1/Q2 拍板出例外；登记给 tasks ·
     本轮不动）
   - `tests/`（验收落地用例 + **既有冻结断言扫描清单**——承接义务 ①：会变红的既有
     断言 MUST 在 spec 回溯义务表列全 · **沙箱实测补全 · MUST NOT 只凭推理** ·
     宪法 v1.11.0）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化）
   - `specs/b21f1-otlp-export/contracts/`（按 Q1/Q2 处置：otlp-exporter-contract /
     backend-examples-contract / upstream-parity 的增量修订节 · 拆分而不删）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
7. **澄清完成后**：写回 `specs/b21f1-otlp-export/spec.md`；重新校验
   `specs/b21f1-otlp-export/checklists/`（若存在）；在完成报告中列出
   「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B21F1 spec 不再包含与 v1 圆满定义 / B35F1 交付事实 / 上游当前版本冲突的「现行」
  MUST（Status 行「Draft」/ SC-015 可选口径 / COMPAT :274 关联表述 / A5 补充）全部
  完成历史标注或增量替代；
- 2 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：验收落地主体与配套面逐条有上游锚点（版本 + `路径:行号` ·
  clarify 轮重核 + 实跑）；Q1/Q2 处置写死；**没有「留给 v2」的 runtime 项**；
  镜头 ② 闭环表落表；
- **零依赖 / 零出站红线不破**：`[otlp]` 闭包不变 · `dependencies = []` 不变 ·
  SC-002 / A4 判据在册 · 本地后端 = 用户显式启用的合法出站（FR-010 口径）；
- **承接义务三条已登记**：① 既有冻结断言扫描清单（沙箱实测）② 验收面同批同步
  （`harness/verification/B21F1/` + examples）③ 现行口径重读（门面 11 / 契约层 50 /
  runtime 32 / 矩阵 57 行）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B21F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B21F1 本增量是 COMPAT §4.1 的**第 27 步**（前置 = 第 15 步 B35F1 ✅）；
  **后继**：步 28 **B34F1**（IDE SDK）→ 步 29 **B30F1**（async · OTLP 同步语义 ·
  预期无镜像义务 · clarify 轮核对）→ 步 30 **B25F1**（终验 · GAP-1…5 闭合 +
  真实模型轮 OTLP 证据 + 本步验收证据消费）。
- **承接义务（现行）**：① 破冻结面的 feature MUST **同批扫描既有冻结断言**（先例：
  B5F1 教训 15 处 / B27F1 教训 16 处 / B9F1 增量 7 处 / B10F1 增量零红 / B22F1 增量
  R-09…R-19 / B23F1 增量 9 红点 + R-12/R-13 —— 本轮扫描面含
  `harness/verification/B21F1/acceptance.py` 判据 / `harness/verification/B35F1/`
  A1–A6（不重复销账核对）/ OTLP 相关测试用例（extra 缺席 skip 纪律）/ freeze guards /
  计数断言）；② MUST **同批同步**对应 `harness/verification/<feature>/`；③ 引用公开面
  时按**现行口径**重读 —— 门面 **11** / 契约层 **50** / runtime **32** / COMPAT 机读段
  **57** 行。
- **探针基线**（2026-12-11 / 12-17 取证 · clarify 轮 MUST 重跑复核）：
  - B21F1：`[otlp]` gRPC-only + `OtlpExporter` 双模式 + 三示例（B35F1 升级）+
    A1–A5 验收 + SC-015 可选冒烟；
  - B35F1：stub 真 wire + 五项断言 + 三后端数据级剖面（Langfuse 仅 HTTP ·
    as-of 2026-12-11）+ 失败隔离四形态 + GAP-5 映射（销账归 B25F1）；
  - 上游：langgraph 1.2.11 内核零 OTLP exporter（P-01）；langchain-core 1.9.1 /
    langsmith 0.16.8 漂移（B35F1 :129 登记 · 本步重核）；OTel Python 1.46.1；
  - ⇒ **缺口 = 真实后端验收落地（Q1/Q2）+ 销账/重读批 + 锚点重核**；导出器本体零工作。
- 参考资料：`harness/reports/图框架的行业定位.md`（§2 可视化三层 · **旧定位已被
  COMPAT v1 清单 + B23F1/B27F1 交付事实取代**）· `harness/docs/` 官方文档镜像 ·
  `COMPAT.md` 的 B18F1–B21F1 / B35F1 行 · `OtlpExporter` 机读行 · 依赖边表。