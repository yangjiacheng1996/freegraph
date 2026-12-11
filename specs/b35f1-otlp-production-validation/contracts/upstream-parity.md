# Contract: 上游对标（langgraph）与差分（B35F1）

**Feature**: B35F1 · **Date**: 2026-12-11 · **Spec**: [../spec.md](../spec.md)

**Upstream version**: `langgraph` **1.2.11** · `langchain-core` **1.9.1** · `langsmith` **0.16.8** · OTel Python **1.46.1**
（取证于 2026-12-11 · 本仓库 `.venv` 实际安装版本；`langgraph` 与 B21F1 时代钉住一致；`langchain-core` /
`langsmith` 相对 B21F1 时代的 1.7.6 / 0.14.17 **已漂移** ⇒ 按原则 XI「换版本 MUST 重新核实全部锚点」，
本文件引用 B21F1 时代上游行号锚点处**只沿用结论、不重新取证**——本 feature 不新增上游行为断言；
锚点重核归下一个触碰该条的轮次。）

> **口径**：上游 `langgraph` 内核**无 OTLP 对应物**（沿用 B21F1 P-01：可观测出口 = LangSmith 专有 SaaS ·
> 需账号）。LangSmith 侧存在 OTel 摄取文档索引（`harness/docs/_official/_llms/_llms/agent-development-lifecycle/monitor.txt:49`），
> 但那是 **LangSmith 产品的摄取口径**，不是内核能力。fan-out 描述符上游无对应物（PUSH 路径体系结构不同 ·
> B11F1 D.3 ⇒ 数据面 `producer_task_id` + `send_index` 与上游 `parent task path` + `idx` 可一一对应）。
> ⇒ 本 feature 主体 = 原则 XI **必须自研区 ③ + ①**；功能对标基准 = LangSmith 能力面（Q1 报告）+
> OTel GenAI semconv + 三后端 OTLP 摄取口径（公开文档 + as-of）。

---

## 1. 逐条对照（P-01…P-06 · 与 spec Upstream Parity 同源）

| # | 语义点 | 上游实现 | freegraph 口径 | 关系 |
|---|---|---|---|---|
| **P-01** | OTLP 导出的生产验证 | 内核无 exporter（沿用 B21F1 P-01） | 源码内置接收端实跑 + span 正确性断言 + 三后端 / 第四方摄取验证 | **DIFF**（自研区 ③） |
| **P-02** | fan-out 数据的 OTLP 导出（GAP-5） | 无对应物（B11F1 D.3 · 数据面可一一对应） | `freegraph.fanout.*` 5+1 键 · 载体 = 专用 fan-out span（clarify Q3） | **DIFF**（自研区 ③） |
| **P-03** | 默认关闭 / 零 env / 零出站 | 沿用 B21F1 P-02（上游 `LANGSMITH_*` 可影响开关 = 反面教材） | 仅显式端点激活；不读 env；无默认端点 | **SAME**（默认关闭）· **STRICTER**（零 env） |
| **P-04** | 失败隔离 | 沿用 B21F1 P-03（handler 异常捕获 · 1.7.6 时代锚点 · 本轮不重取证） | 四形态实跑复验；失败仅记录；`BaseException` 不吞 | **SAME** · **STRICTER**（形态覆盖 + wire 级） |
| **P-05** | 依赖闭包 | 沿用 B21F1 P-07 | 零新增依赖声明；`dependencies == []` 不变 | **STRICTER** |
| **P-06** | 第三方后端对接口径 | LangSmith 专有 SaaS；其 OTel 摄取为 LangSmith 侧文档口径（`monitor.txt:49`） | OTLP 开放标准 + 用户自接三后端（不内嵌 / 不 pip）+ `exporter=` 接入 | **DIFF**（自研区 ③） |

## 2. 差分场景组（D-3501…D-3508 · 落 `tests/differential/test_b35f1_otlp_parity.py`）

| # | 场景 | 断言 | 判词 |
|---|---|---|---|
| **D-3501** | stub 接收端实跑 span 正确性 | freegraph：实收 span 名称 / kind / 时间 / 必带四项对应物 / 父子序列逐项正确（差异 0）；上游：无对应物（能力说明 · 不实测） | DIFF（P-01） |
| **D-3502** | fan-out 5 必需键可见 | freegraph：实收**专用 fan-out span** 属性中 5 必需键可见率 100%；上游：无描述符对应物 | DIFF（P-02） |
| **D-3503** | `producer_node` 省略纪律 | freegraph：未带 ⇒ 省略 · 伪造次数 0（负向） | DIFF（自研区 · 冻结契约纪律） |
| **D-3504** | 默认关闭复验 | 两侧不启用都正常完成；freegraph 额外断言 OTel import 0 / 出站 0（沿用 D-602） | SAME · STRICTER |
| **D-3505** | env 无影响 | freegraph：`OTEL_*` / `LANGSMITH_*` 设置不改变导出行为 | STRICTER（P-03） |
| **D-3506** | 失败隔离四形态 | freegraph：不可达 / 超时 / 半程拒绝 / 中途异常下成功率 100% · 终态差异 0；上游：handler 异常捕获（沿用结论） | SAME · STRICTER（P-04） |
| **D-3507** | 依赖闭包零变化 | freegraph：基础闭包空集 + `[otlp]` 声明 diff 0 + `THIRD_PARTY_NOTICES` 不变 | STRICTER（P-05） |
| **D-3508** | 三后端 / 第四方摄取兼容 | freegraph：各后端口径 ≥ 1 例实收 + 第四方 ≥ 1 例；上游：无对应物 | DIFF（P-06） |

**证据口径**：D-3501 / D-3502 / D-3508 的上游侧是能力说明（无 OTLP 对应物 · 不需实测）；差分用例只对
freegraph 侧做可执行断言（沿用 B21F1 §3 口径）。本 feature **不新增上游行为断言**；P-03 / P-04 的上游结论
沿用 B21F1 实测基线（E-1 / E-3 · 2026-11-21）。

**落点**：`tests/differential/test_b35f1_otlp_parity.py` ⇒ CI Linux 全量档真跑（上游缺席即 skip · B5F2 纪律）。

## 3. 偏离登记（X-35-1…X-35-3 · 仅限三类）

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| **X-35-1** | 自研区 ③ | OTLP 生产验证 / fan-out OTLP 导出 / 第三方对接口径上游均无对应物（P-01 / P-02 / P-06） | 宪法原则 IV；B11F1 §C.4 owner 授权 | 本 feature |
| **X-35-2** | 自研区 ①（更严） | 零 env / 零默认端点 / 依赖零新增（P-03 / P-05） | 宪法原则 I / IX；G28 | 本 feature |
| **X-35-3** | 自研区 ③（沿用） | OTLP 导出本体即自研集成 | 沿用 B21F1 偏离登记 X-1…X-5 · 本 feature 不新开设、不改写 | B21F1 |

**三态一致性**（宪法 v1.9.0 原则 XI 补）：P ↔ X ↔ D 三表逐条对应——P-01/P-02/P-06（DIFF）↔ X-35-1 ↔ D-3501/D-3502/D-3503/D-3508；P-03/P-05（STRICTER 半段）↔ X-35-2 ↔ D-3504…D-3507；P-04（SAME+STRICTER）↔ X-35-2/X-35-3 ↔ D-3506。

## 4. as-of 与重核条款

| 基准 | as-of | 重核时机 |
|---|---|---|
| 三后端摄取口径（Langfuse 仅 HTTP / 无 event 摄取面 / root span 要求；Phoenix gRPC 4317；OpenLIT HTTP 4318） | 2026-11-24（B21F1 README）+ **2026-12-11**（clarify 轮 web 取证） | 实现轮（FR-004 文档落盘前）+ 此后按原则 XI「永远跟踪」 |
| OTel GenAI semconv（`gen_ai.*` 命名） | B18F1 口径（冻结） | 上游 semconv 演进时重核（「永远跟踪」）；本 feature 只核对 B18F1 既有命名 |
| 上游版本锚点（langgraph 1.2.11 等） | 2026-12-11（`.venv` 实测） | 换版本时全量重核（原则 XI） |
