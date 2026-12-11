# Contract: 三后端生产级对接与文档（FR-004 / FR-008）

**Feature**: B35F1 · **Date**: 2026-12-11 · **Spec**: [../spec.md](../spec.md)

> 本契约锁定 `harness/examples/B21F1/` 三示例的**生产级升级范围**、fan-out 场景、
> 对接文档内容与 as-of 口径。共同约束（B21F1 锁定）逐字沿用：**并列、无默认推荐**；
> 端点 / 认证从 CLI 读；**不读 env**；不内置默认端点；HTTP exporter 惰性导入（缺包提示 + 非零退出）。

---

## 1. 三后端口径（as-of · 原则 XI「永远跟踪」）

| 后端 | 协议 / 端点 | 认证 | 接入方式 | 文档锚点 + as-of |
|---|---|---|---|---|
| **Phoenix** | OTLP gRPC · 默认 `4317` | 无（本地） | `endpoint=`（freegraph 自有 wire 路径 · gRPC stub 真 wire 验证） | `https://arize.com/docs/phoenix` · as-of 2026-11-24（B21F1 README） |
| **OpenLIT** | OTLP/HTTP · 默认 `4318` | 无（本地默认） | `exporter=` + 用户自装 HTTP exporter | `https://docs.openlit.io/latest/overview`（旧路径 `openlit.io/docs` 404 · X-1）· as-of 2026-11-24 |
| **Langfuse** | OTLP/HTTP（JSON + protobuf · **不支持 gRPC** · 2026-12-11 取证）· 自托管默认 `3000` | `Authorization: Basic base64(public:secret)` | `exporter=` + 用户自装 HTTP exporter | `https://langfuse.com/integrations/native/opentelemetry` · as-of 2026-11-24（B21F1）+ 2026-12-11（clarify 轮补充：仅 HTTP · 无 span-event 摄取面 · root span 要求 · 标量属性要求） |

**实现轮 MUST 重核**上表并更新 as-of（原则 XI）；漂移 ⇒ 文档记新 as-of + 风险表增行（拆分而不删）。

## 2. 示例升级范围（`harness/examples/B21F1/{langfuse,phoenix,openlit}.py`）

| 项 | 升级内容 | 不变项 |
|---|---|---|
| 图场景 | += **fan-out 场景**（1 生产者节点 → N 个 `Send` → 目标节点）：用户在自己后端可见 fan-out span 与 5+1 键 ⇒ GAP-5 用户侧自验路径 | 既有最小场景保留（`--help` / 干跑不依赖用户侧依赖 · B21F1 纪律） |
| 端点 / 认证 | CLI 参数（现有形态保留）；`--help` 文案含端点形态 + 凭证占位 + 协议说明 | CLI only · 不读 env · 无默认端点 |
| HTTP exporter | 惰性导入 + 缺包安装提示 + 非零退出（现有形态保留） | freegraph 声明零变化 |
| 生产级打磨 | 错误处理 / 退出码语义化 / 输出提示（导出计数、失败诊断可见） | 并列 · 无默认推荐措辞 |
| fan-out 演示判据 | 示例跑完后打印「fan-out span 数 / 5 键可见性自检」类摘要（stub 口径同源） | 不引入新依赖 |

## 3. 对接文档（FR-008 ① · 落 `harness/examples/B21F1/README.md` 增量节）

**新增内容**（拆分而不删 · B21F1 既有节保留）：

1. **fan-out 5+1 键字段清单**：键名 / 必需性 / 值类型 / OTLP 归一口径（`timeout`·`arg` = JSON 字符串 · `send_index` = int · `producer_node` 可选省略纪律）——与 `fanout-otlp-mapping-contract.md` §2 同源。
2. **第四方通用口径**：任何 OTel 兼容后端 = 标准 OTLP（gRPC `endpoint=` 或用户侧 HTTP exporter `exporter=`）；属性键冻结清单（B18F1 `gen_ai.*` + `freegraph.fanout.*` 5+1）；不依赖三后端私有口径。
3. **三后端摄取剖面摘要**：各后端文档化摄取要求（时间戳完整 / root span / 标量属性）与对应验证落点（`receiver-stub-contract.md` §4）。
4. **as-of 与重核条款**：上表 as-of + 「实现轮重核」+ 已知失效风险沿用 B21F1 X-1…X-6 口径。
5. **Langfuse 特别说明**：仅 OTLP/HTTP（不支持 gRPC）⇒ 接入走 `exporter=`；其数据模型无 span-event 摄取面（载体 = 专用 fan-out span 的原因 · clarify Q3）。

## 4. 真实后端冒烟（Q4 · 默认口径）

- **默认 = 可选人工证据**：本地起服务（任一后端）→ 跑示例 → 记录端点 / 次数 / 零出站归因于 `harness/verification/B35F1/manual-verification.md`。
- **不入 CI**（spec Out of Scope）；不纳入时 manual-verification 写明原因 + 替代证据（stub 剖面转录 · B21F1 X-4 先例）。
- **MUST NOT**：内嵌 Phoenix（Elastic-2.0 · 只连不嵌）· pip 后端 SDK 进任何声明 · 为冒烟引入新依赖。

## 5. 验收映射

| 判据 | 断言落点 |
|---|---|
| A3 / SC-003（三后端剖面各 ≥ 1 + 第四方 ≥ 1） | `test_b35f1_receiver.py` + `acceptance.py` A3 |
| 示例存在 / `--help` / fan-out 场景 / 共同约束 | `test_b21f1_examples.py` 兼容更新（B-10 · 既有断言原文保留） |
| 文档（5+1 键清单 / 第四方口径 / as-of / 风险） | `test_b35f1_manual_record_guard.py`（文档守卫 · 记录写就后加入）+ manual-verification |
