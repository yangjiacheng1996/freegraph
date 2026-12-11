# Implementation Plan: B35F1 · OTLP 生产验证与第三方对接

**Branch**: `b35f1-otlp-production-validation`（**未创建分支** —— 本仓库无 `.specify/extensions.yml`，无 `before_plan` 钩子；既有 feature 同样在 `main` 上开发）

**Date**: 2026-12-11 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/b35f1-otlp-production-validation/spec.md`（含 specify 轮 Q1=A 拍板 + clarify 轮三项拍板：载体 = 专用 fan-out span · stub = gRPC 主力 + 进程内补充 · checkpoint_id 维持不导出）

**Feature ID**: `B35F1`（M4 生态 · **COMPAT 串行步 15** · V1-UP 组 · 前置：B7F3（✅）+ B18F1–B21F1 可观测链（✅）+ B11F1 fan-out 描述符契约（✅ §C.4 冻结）；后继：步 27 B21F1 OTLP 验收落地（依赖边 `B35F1 → B21F1（验收）`）+ B25F1（GAP-5 销账））

> **范围提醒**：本 feature 是 **L5 可观测层的生产验证 + GAP-5 映射落地**，不是重做 exporter。`OtlpExporter` 构造签名 / 双模式 / 默认关闭 / 零 env / 失败隔离 / 同步语义 / 生命周期面全部由 **B21F1 形态锁定裁定 §1–§7 锁定**（plan 不再翻）；fan-out 字段名与语义**冻结于 B11F1 §C.4**。本计划的全部「修改」都是**增量接线**：L5 三文件小增量（FR-000 链路补齐 · 契约已登记）+ 一个新内部模块（fan-out 映射）+ `OtlpExporter` 的**一个具名扩展方法**（`on_trace_record` · spec FR-003 已授权 · 追认落 manual-verification）+ `tests/` / `harness/` / 文档。**零新增依赖声明**；L4 persistence 零改动。

---

## Summary

交付 **OTLP 导出的生产级验证与第三方对接收口**（v1 大圆满定义②的唯一落地载体）：

| 交付物 | 语义 | 关键规则 |
|---|---|---|
| **FR-000 · L5 链路补齐**（前置） | `TraceRecord.fanout`（13→14 字段）落地：`_record.py` 字段 + `to_jsonable()` 原样 + `_producer.py` 读 payload + `_query.py` `RECORD_FIELDS` += `fanout` | 契约已登记（B19F1 spec 2026-12-04 delta · B11F1 T104 · B20F1/B20F2 spec「按 14 重读」）；Q1=A 拍板本 feature 承接；`tests/runtime/test_b11f1_export_integration.py` 3 个预写 skip 测试**落地即转绿** |
| **FR-003 · GAP-5 fan-out OTLP 映射** | 新 L5 模块 `_otlp_fanout.py`：描述符 → **专用 fan-out span**（已拍板载体）；`OtlpExporter` 新增可选 `on_trace_record` 钩子 + 缓冲 + `on_span_end` join 导出 | 5 必需键 + 可选 `producer_node`（B11F1 §C.4 冻结名）；`timeout`/`arg` = 强制 JSON 字符串；`producer_node` 未带 ⇒ 省略；节点 span 导出成功才导出 fan-out span（防孤儿）；映射失败不阻断图 |
| **FR-001/002 · stub 实跑 + span 正确性** | 共享 stub 基础设施：gRPC stub（复用 B21F1 servicer 模式 · 真 wire）+ 进程内 stub exporter（`exporter=` 契约）；五项断言套件 | 必带四项**导出对应物**（checkpoint_id 不导出负向守卫 · 已拍板）；semconv 核对；父子/序列对照；节点 span 空属性口径负向 |
| **FR-004 · 三后端生产级对接** | 三示例升级（加 fan-out 场景 + 摄取口径文档）+ **数据级断言剖面**（Phoenix gRPC wire / Langfuse / OpenLIT / 第四方各 ≥ 1 例） | Langfuse 仅 OTLP/HTTP（as-of 2026-12-11）⇒ 其 `exporter=` 路径验数据契约；HTTP 端到端 = 可选人工冒烟（Q4 默认） |
| **FR-005 · 失败隔离四形态** | gRPC stub 承载注入：不可达 / 超时 / 半程拒绝 / 中途异常 | 运行成功率 100% · 终态差异 0 · 四路诊断面 · `BaseException` 不吞 |
| **FR-006 · 零出站复验** | B21F1 default-off 手法（subprocess + `sys.modules`）复验 + G28 | 未装 extra / 未传端点 ⇒ 出站 0 · import 0 · 行为 0；零新增 env 读取 |
| **FR-007 · 冻结面负向守卫** | 契约测试先行：信封 / `PregelTask` 7 字段 / `TraceRecord` 14 / `kind` / B18F1 口径 / exporter 形态 / `tasks` 档不内联 | 既有断言**更新（非放宽）**共 5 处（红名单 B-1…B-5）· 全部登记追认 |
| **FR-008 · 文档与验收登记** | 对接文档（5+1 键清单 + 第四方口径 + as-of）+ `harness/verification/B35F1/`（acceptance A1–A6 + manual-verification 五段式）+ COMPAT 销账注记 | 拆分而不删；真实后端冒烟（若做）= 人工证据 |

**技术方案（关键落点）**：

| 环节 | 落点 |
|---|---|
| L5 链路补齐 | **修改** `_record.py`（+`fanout` 字段 · `to_jsonable` 原样）· `_producer.py`（读 `payload["fanout"]`）· `_query.py`（`RECORD_FIELDS` += `"fanout"`）；store / `_payloads.py` **零改动**（payload 直通） |
| fan-out 映射 | **新增** `_otlp_fanout.py`（纯映射：描述符 → fan-out `ReadableSpan`；复用 `_otlp_mapping` 的 `trace_id_for` / `span_id_for` / `_RESOURCE` / `_SCOPE` / `_TRACE_FLAGS`） |
| exporter 接线 | **修改** `_otlp_exporter.py`：+ `on_trace_record(record)` 钩子（仅缓冲 fan-out 记录）+ `_pending_fanout` 缓冲（实例锁内）+ `on_span_end` join 导出（节点 span 成功 ⇒ 导出 fan-out span · 独立导出调用 · 同款失败隔离） |
| 测试 | `tests/observability/test_b35f1_{record_link,fanout_mapping,receiver,failure,default_off}.py` + `_b35f1_receiver.py`（共享 stub 基础设施）· `tests/contracts/test_b35f1_{contracts,gates}.py` · `tests/differential/test_b35f1_otlp_parity.py` · `tests/runtime/test_b35f1_manual_record_guard.py` + `test_acceptance_script.py` 追加 |
| 既有测试更新 | `test_b21f1_contracts.py`（2 处断言更新）· `test_b21f1_export.py`（1 处）· `test_b20f1_format.py` / `test_b20f2_sqlite_write.py`（`RECORD_FIELDS` 常量 += `fanout`）· `test_b19f1_gates.py` / `test_architecture.py`（例外名单 += `_otlp_fanout.py` · 只增） |
| 示例 | **升级** `harness/examples/B21F1/{langfuse,phoenix,openlit}.py`（fan-out 场景 + 生产级打磨）+ `README.md`（5+1 键清单 + 第四方口径 + as-of） |
| 人工验收 | **新增** `harness/verification/B35F1/acceptance.py`（A1–A6）+ `manual-verification.md`（五段式 + fake 轮转录 + 治理追认） |
| 文档 | `harness/verification/README.md` 追加行 · `COMPAT.md` B35F1 行 / 步 15 销账注记（拆分而不删） |

**关键实现结论（研究阶段实测 · 详见 [research.md](./research.md)）**：

1. **L2 时序保证「先 record 后 span end」**（`superstep.py:1616-1629`：`build_trace_payload` → `on_trace_record` → `end_node_span` 顺序发射）⇒ fan-out span 的 join 是**确定性**的，无需跨 run 状态。
2. **`SpanProducer` 鸭子扩展点已存在**（`_producer.py:93-95` `_wants_trace_records` + `:229` `getattr(receiver, "on_trace_record")`）⇒ `OtlpExporter` 加方法即自动接通，**L2/L5 管道零改动**。
3. **B21F1 守卫测试禁止 `_otlp_mapping.py` 引用 `TraceRecord`**（`test_b21f1_contracts.py:159-166` AST 扫描）⇒ fan-out 映射**必须**独立模块 `_otlp_fanout.py`（不能塞进 `_otlp_mapping.py`）。
4. **`test_b21f1_contracts.py:80` 与 `test_b21f1_export.py:97` 显式断言 `not hasattr(OtlpExporter, 'on_trace_record')`** ⇒ 本 feature 的具名扩展会触碰这两处（红名单 B-2/B-3 · spec FR-003 已预授权「登记 + 追认」）。
5. **`_query.py:47-62` `RECORD_FIELDS` 白名单无 `fanout`** ⇒ 查询侧丢弃该键（SC-000 要求查询结果原样含 `fanout`）⇒ FR-000 必须同时改 `_query.py`（B20F2 spec 已登记「按 14 重读」）。
6. **B21F1 已有能跑的 gRPC 接收端先例**（`test_b21f1_transport.py:35-41` `_Servicer` · `[otlp]` 闭包内 `opentelemetry-proto`）⇒ B35F1 stub 基础设施复用该模式，扩展故障注入；`acceptance.py` 有内联 Servicer 先例（`B21F1/acceptance.py:222-261`）。
7. **`tests/runtime/test_b11f1_export_integration.py` 3 个预写 skip 测试**（字段 14 / `to_jsonable` 原样 / 标准任务 `None`）⇒ FR-000 的验收判据**已存在**，落地即转绿（TDD 先红后绿的「红」已就位）。

---

## Technical Context

**Language/Version**: Python **≥ 3.11**（`requires-python = ">=3.11"`）。MUST NOT 使用 3.12+ 专属语法。

**Primary Dependencies**:
- 基础安装：**零第三方运行时依赖**（`dependencies = []` · **本 feature 零变化**）。
- `[otlp]`：**声明零变化**（B21F1 锁定：`opentelemetry-api` + `opentelemetry-sdk` + `opentelemetry-exporter-otlp-proto-grpc`；当前 `.venv` 实测 OTel Python **1.46.1**）。
- 验证代码使用的 `grpcio` / `opentelemetry-proto` / `protobuf` **均已在 `[otlp]` 闭包内**（B21F1 白名单 19 名）⇒ **零新增 pip**（缺组件不 pip · COMPAT 设计决定 4）。
- **MUST NOT** 声明：后端 SDK（Langfuse / Phoenix / OpenLIT）· collector 产品 · `opentelemetry-exporter-otlp-proto-http` · `requests` · `certifi`。
- 差分：`langgraph==1.2.11`（既有 `differential`；上游缺席即 skip）。

**Storage**: **N/A**（本 feature 不落新盘；FR-000 复用 B20F1/B20F2 既有 JSONL/SQLite 行结构——`fanout` 键**只增**进 `to_jsonable()` 输出与 `RECORD_FIELDS` 白名单，SQLite `payload` TEXT 列直通、**无 schema 变更**）。

**Testing**: pytest ——
`tests/observability/test_b35f1_record_link.py`（FR-000 链路：字段/`to_jsonable`/producer/JSONL 行/查询）·
`test_b35f1_fanout_mapping.py`（FR-003 映射单元：5+1 键/省略纪律/身份/name/kind/时间 join/值归一）·
`test_b35f1_receiver.py`（FR-001/002/003 实跑：gRPC wire + 进程内 + 剖面 · `linux_only`+`full_install` 档）·
`test_b35f1_failure.py`（FR-005 四形态）·
`test_b35f1_default_off.py`（FR-006 零出站/零 env）·
`tests/contracts/test_b35f1_contracts.py`（公开面/14 字段/键冻结清单/模块纪律）·
`test_b35f1_gates.py`（依赖零变化/无 env/无网络/无自研编码）·
`tests/differential/test_b35f1_otlp_parity.py`（D-3501…D-3508）·
`tests/runtime/test_b35f1_manual_record_guard.py` + `test_acceptance_script.py`（追加守卫）·
既有更新：`test_b21f1_contracts.py` / `test_b21f1_export.py` / `test_b20f1_format.py` / `test_b20f2_sqlite_write.py` / `test_b19f1_gates.py` / `test_architecture.py`（红名单 B-1…B-7 · 全部「更新（非放宽）」+ 追认）。

**Target Platform**: Linux / macOS / Windows · CPython 3.11+ · 基础路径零出站。gRPC wire / 故障注入用例标 `linux_only` + `full_install`（B21F1 transport 先例）；FR-000 链路用例（纯 L5 · stdlib）全平台跑。

**Project Type**: library（发行名 = 导入名 = `freegraph`）。

**Performance Goals**: **N/A（不设墙钟预算）**。同步导出、每 span 短生命周期 channel 是 B21F1 既有 v1 取舍（fan-out span 沿用）；`on_trace_record` 接通后 L2 走 `fn_raw` 路径（记录开销）是**用户显式注入导出器时**的既定行为（与 `FileTraceStore` 同款 · 默认路径零变化）。MUST NOT 用耗时做断言。

**Constraints**（主要来自 spec）：

| 约束 | spec 条目 |
|---|---|
| fan-out 字段名与语义冻结（5 必需 + 可选 `producer_node`）；`timeout`/`arg` JSON 字符串口径冻结 | FR-003 · B11F1 §C.2–C.4 |
| 载体 = 专用 fan-out span（已拍板）；节点 span 本体零改动；B18F1 空属性口径不改写 | FR-003 / FR-007 · clarify Q3 |
| `checkpoint_id` v1 不导出（B21F1 锁定 · 已拍板确认）；负向守卫 | FR-002 ② |
| stub 源码内置；零 pip；验证代码只落 `tests/`/`harness/`；`[otlp]` 缺席即 skip | FR-001 |
| 三后端剖面各 ≥ 1 例 + 第四方 ≥ 1 例；真实后端冒烟 = 可选人工证据 | FR-004 · SC-003 · Q4 |
| 失败隔离四形态；终态差异 0；`BaseException` 不吞 | FR-005 · SC-004 |
| 零出站 / 零 env / 零默认端点；G28 绿 | FR-006 · SC-005 |
| 冻结面负向守卫（信封/`PregelTask` 7/`TraceRecord` 14/`kind`/exporter 形态/`tasks` 不内联） | FR-007 · SC-006 |
| 依赖声明 diff == 0；白名单不放宽；`THIRD_PARTY_NOTICES` 不变 | SC-006 |
| L4 persistence 零改动；层纪律 = L5 + tests + harness + 文档 | spec §9 |

> **无未决澄清**：spec 的 specify 轮（Q1=A）+ clarify 轮（载体 / stub 形态 / checkpoint_id）已收敛全部功能决策；本 plan 只落实现方法、门禁变更与证据。

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 宪法条款 | 门禁化落点 | 状态 |
|---|---|---|
| 原则 I（零 LangSmith / 零出站 / 零环境变量） | FR-006 复验；零新增 env 读取；G24 / G26 / G27 照常 | 通过 |
| 原则 II（零 LangChain） | 不 import `langchain*` / `langgraph*` / `langsmith`（`test_b35f1_gates.py` AST 扫描） | 通过 |
| 原则 III（验收契约优先 · `target.py` 只读） | `target.py` **零改动**；`compile(tracer=...)` 形态不变 | 通过 |
| 原则 IV（可诊断性 · 可视化不阻断） | fan-out 导出失败同款四路隔离；映射失败不阻断图（B11F1 零副作用口径） | 通过 |
| 原则 V（人工验收） | `harness/verification/B35F1/manual-verification.md` 五段式 + fake 轮 stub 实跑转录 + Q4 冒烟记录（若做） | 计划交付 |
| 原则 VI（规格驱动 · 判据级覆盖） | spec FR-000…008 / SC-000…007 / A1–A6 全映射（tasks 追溯归 /speckit.tasks） | 通过 |
| 原则 VII（职责边界 · 内核契约） | 不新增 L1 契约条目；不扩门面；`TraceSink` **协议**不加 `on_trace_record`（仍 3 方法 · `test_b21f1_contracts.py:93` 守卫不变）；扩展只在 `OtlpExporter` 实现侧（具名 · 登记） | 通过（追认见下） |
| 原则 VIII（证据与术语） | spec P-01…06 / D-3501…08 + 本 plan 实测取证（research.md）；术语沿用冻结名 | 通过 |
| 原则 IX（许可证 / 商标） | **零新增依赖**；白名单不放宽；`certifi` 不进声明；Phoenix 不内嵌（示例只连） | 通过 |
| 原则 X（署名头 / 文档） | `_otlp_fanout.py` 带署名头 + docstring 首语句；对接文档 / README / verification 更新 | 通过 |
| 原则 XI（上游优先） | 上游无 OTLP（自研区 ③+① · spec Upstream Parity）；D-3501…08；as-of + 实现轮重核条款；「永远跟踪」 | 通过（X-35-1…3） |
| 原则 XII（最优设计 / 零重复载体） | 复用 B21F1 helpers（`trace_id_for`/`span_id_for`/`_RESOURCE`/`_SCOPE`/`_TRACE_FLAGS`）；独立 `_otlp_fanout.py` 保 B21F1 模块纪律；不另立私有编码 | 通过 |
| 立项书 **ARCH-1/2/3** | L5 → L1 + 标准库 + **惰性** OTel；`import freegraph` 不加载 L5/OTel（`_otlp_fanout.py` 仅在 exporter 构造时随 mapping 一起惰性加载）；无 L5 → L2/L3/L4 私有依赖 | 通过 |
| **B19F1「L5 禁止 import opentelemetry」门禁** | 具名例外名单 += `_otlp_fanout.py`（`test_b19f1_gates.py` 只增 · 不放宽） | 更新（非放宽）· 追认 |
| **B21F1「`OtlpExporter` 三方法」负向守卫** | `on_trace_record` 具名扩展（spec FR-003 预授权）；`TraceSink` 协议不动；断言更新落 manual-verification | 更新（非放宽）· 追认 |
| **B19F1/B20F1 字段数断言（13）** | `TraceRecord` 14 字段 = **已登记契约的实现**（Q1=A）；测试断言 13→14 更新 | 更新（非放宽）· 追认 |
| **质量门禁 5（真实模型轮）** | 沿用 B21F1 偏离登记（2026-11-24 已追认）：本 feature 判据不含真实模型；B25F1 承接 | 偏离沿用（已追认） |

### 冻结面 / 回溯修订清单

| 冻结面 | 回溯修订位置 | 处置 | 追认 |
|---|---|---|---|
| `TraceRecord` 13→14 字段（契约**已登记**：B19F1 spec 2026-12-04 delta · B11F1 T104 · I-EXPORT-5） | `_record.py` / `_producer.py` / `_query.py` | **已登记契约增量的实现**（非破面）；归属变更（原「归 B19F1 后续任务」）由 Q1=A 拍板 | ✅ 发起者 2026-12-11（spec Q1）；文字落 manual-verification |
| B21F1「`OtlpExporter` 实现 `TraceSink` 三方法」负向守卫（`not hasattr(…, 'on_trace_record')`） | `test_b21f1_contracts.py:80` · `test_b21f1_export.py:97` | **具名扩展**（拆分而不删：原断言原文保留为历史注记 + 翻转 + 注明追认依据） | spec FR-003 预授权 + manual-verification（合入前完成） |
| B21F1 测试「`TraceRecord` 13 字段」 | `test_b21f1_contracts.py:98`（`== 13` → `== 14`） | **更新（非放宽）**：契约口径本就是 14（B21F1 plan 头部 2026-12-11 注记已按 14 重读） | manual-verification |
| B20F1/B20F2 测试 `RECORD_FIELDS` 常量（严格键集断言） | `test_b20f1_format.py:29` · `test_b20f2_sqlite_write.py:32` | **只增** `"fanout"`（B20F1/B20F2 spec 已「按 14 重读」：「行含 to_jsonable() 全部 14 字段（含 fanout）」） | manual-verification |
| B19F1 门禁例外名单 / `SIGNED_SOURCE_FILES` | `test_b19f1_gates.py:42-58,83-99` · `test_architecture.py:121-123,159-161` | **只增** `_otlp_fanout.py`（OTel import 具名例外 + 网络扫描清单 + 署名清单）；扫描域不放宽 | manual-verification |
| **不破** | `Span` 11 字段 · `TraceSink` 协议 3 方法 · `TraceRecord` 既有 13 字段名 · `PregelTask` 7 字段 · B8F2 信封 · `OtlpExporter` 构造签名 / 诊断属性 / 生命周期面（无 `close()`）· B20F2 查询语义（`fanout` 只增不丢）· `stream(mode="tasks")` 不内联 · `pyproject.toml`（`dependencies == []` + `[otlp]` 声明）· 许可证白名单 · `THIRD_PARTY_NOTICES` | 零改动 | — |

> **G26 / G3 / G23 / CI / `extras-v2.toml` 零变化**：`_otlp_fanout.py` 无网络（纯映射）；零新增依赖 ⇒ 无闭包 / 许可证 / CI 变更。

### Post-Design Re-check（Phase 1 后）

| 检查 | 结果 |
|---|---|
| 基础安装闭包仍空集；`[otlp]` 声明 diff == 0；`THIRD_PARTY_NOTICES` 不变 | 计划验证（`test_b35f1_gates.py` + G21/G23 复跑） |
| `import freegraph` / `import freegraph.observability` 不加载 OTel/grpc（含新模块） | 计划验证（`test_b35f1_default_off.py` 子进程断言 · B21F1 手法） |
| `TraceRecord` 14 字段 · 既有 13 字段名不改 · `to_jsonable()` 原样 · 标准任务 `None` | 计划验证（`test_b11f1_export_integration.py` 转绿 + `test_b35f1_record_link.py`） |
| JSONL / SQLite / 查询结果 `fanout` 原样（SC-000） | 计划验证（`test_b35f1_record_link.py` + `test_b20f1_format.py` / `test_b20f2_sqlite_write.py` 更新后绿） |
| fan-out span：5+1 键 / `producer_node` 省略 / `timeout`·`arg` JSON 字符串 / 身份 / name / kind / 时间 join / 父 = 节点 span | 计划验证（`test_b35f1_fanout_mapping.py`） |
| 节点 span 本体零改动（空属性口径）；`checkpoint_id` 不导出；标准任务无 `freegraph.fanout.*` | 计划验证（负向断言 · `test_b35f1_fanout_mapping.py` / `test_b35f1_receiver.py`） |
| 节点 span 导出失败 / 跳过 ⇒ fan-out 不导出（防孤儿）+ WARNING | 计划验证（`test_b35f1_failure.py` / `test_b35f1_fanout_mapping.py`） |
| stub 实跑：gRPC 真 wire + 进程内契约 + 三后端剖面各 ≥ 1 + 第四方 ≥ 1 | 计划验证（`test_b35f1_receiver.py` · `linux_only`+`full_install`） |
| 失败隔离四形态：成功率 100% / 终态差异 0 / 无泄漏 / `BaseException` 不吞 | 计划验证（`test_b35f1_failure.py`） |
| 零出站 / 零 env / G28 绿 | 计划验证（`test_b35f1_default_off.py` + G28） |
| D-3501…D-3508 有落点；P ↔ X 三态一致 | 计划验证（`contracts/upstream-parity.md` + `test_b35f1_otlp_parity.py`） |
| 冻结面负向守卫全绿（FR-007 清单逐项） | 计划验证（`test_b35f1_contracts.py`） |
| 追认清单（本 plan「冻结面」表 5 行）合入前完成 | 人工动作（manual-verification §治理追认） |

---

## Project Structure

### Documentation (this feature)

```text
specs/b35f1-otlp-production-validation/
├── plan.md                                      # 本文件
├── research.md                                  # Phase 0
├── data-model.md                                # Phase 1
├── quickstart.md                                # Phase 1
├── contracts/
│   ├── record-link-contract.md                  # FR-000：L5 链路补齐（文件级改动 / 不变量 / 验收映射）
│   ├── fanout-otlp-mapping-contract.md          # FR-003：5+1 键 / 值归一 / 身份 / 缓冲 / join / 门控
│   ├── receiver-stub-contract.md                # FR-001/004/005：stub 基础设施 / 剖面 / 故障注入 / skip 纪律
│   ├── backend-integration-contract.md          # FR-004：示例升级范围 / 文档 / as-of / CLI 纪律
│   ├── gate-and-frozen-surface-contract.md      # FR-007：冻结面清单 / 门禁更新 / 追认清单 / 负向守卫
│   └── upstream-parity.md                       # P-01…06 / D-3501…08 / X-35-1…3 / as-of
├── checklists/
│   └── requirements.md
└── tasks.md                                     # Phase 2（/speckit.tasks）
```

### Source Code (repository root)

```text
src/freegraph/observability/                    # L5
├── _record.py                                  # 修改：+ fanout 字段（14 · 缺省 None · 既有 13 之后）+ to_jsonable() 原样
├── _producer.py                                # 修改：on_trace_record 读 payload["fanout"] 传入 TraceRecord
├── _query.py                                   # 修改：RECORD_FIELDS += "fanout"（B20F2 spec 已登记）
├── _otlp_fanout.py                             # 新增：fan-out 描述符 → fan-out ReadableSpan（纯映射 · 复用 _otlp_mapping helpers）
├── _otlp_exporter.py                           # 修改：+ on_trace_record 钩子 + _pending_fanout 缓冲 + on_span_end join 导出
├── _otlp_mapping.py                            # 零改动（helpers 只读复用：trace_id_for / span_id_for / _RESOURCE / _SCOPE / _TRACE_FLAGS）
├── _otlp_transport.py                          # 零改动（export_spans 复用）
├── _file_store.py / _sqlite_store.py           # 零改动（payload 直通 · SQLite 无 schema 变更）
├── _payloads.py / _inject.py / _time.py        # 零改动
└── __init__.py                                 # 零改动（无新公开符号 · __all__ 不变）

tests/
├── observability/
│   ├── _b35f1_receiver.py                      # 新增：共享 stub 基础设施（gRPC servicer + 故障注入 + 剖面断言）
│   ├── test_b35f1_record_link.py               # FR-000 链路（字段/to_jsonable/producer/JSONL/查询）
│   ├── test_b35f1_fanout_mapping.py            # FR-003 映射单元（5+1 键/省略/身份/name/kind/join/归一）
│   ├── test_b35f1_receiver.py                  # FR-001/002/003 实跑（gRPC wire + 进程内 + 剖面 · linux_only+full_install）
│   ├── test_b35f1_failure.py                   # FR-005 四形态
│   ├── test_b35f1_default_off.py               # FR-006 零出站 / 零 env
│   ├── test_b21f1_contracts.py                 # 更新：:80 on_trace_record 断言翻转（追认）· :98 13→14
│   ├── test_b21f1_export.py                    # 更新：test_trace_record_is_not_exported 断言更新（追认）
│   ├── test_b20f1_format.py                    # 更新：RECORD_FIELDS += "fanout"
│   └── test_b20f2_sqlite_write.py              # 更新：RECORD_FIELDS += "fanout"
├── contracts/
│   ├── test_b35f1_contracts.py                 # 新增：公开面 / 14 字段 / 键冻结清单 / 模块纪律
│   ├── test_b35f1_gates.py                     # 新增：依赖零变化 / 无 env / 无网络 / 无自研编码
│   ├── test_b19f1_gates.py                     # 更新：例外名单 += _otlp_fanout.py（只增）
│   └── test_architecture.py                    # 更新：L5 OTel 例外 + SIGNED_SOURCE_FILES += _otlp_fanout.py（只增）
├── differential/
│   └── test_b35f1_otlp_parity.py               # 新增：D-3501…D-3508（上游缺席即 skip）
└── runtime/
    ├── test_b35f1_manual_record_guard.py       # 新增：manual-verification 文档守卫（记录写就后加入）
    ├── test_acceptance_script.py               # 更新：追加 B35F1 一键验收守卫
    └── test_b11f1_export_integration.py        # 零改动：3 个 skip 测试 FR-000 落地后自动转绿

harness/
├── examples/B21F1/
│   ├── langfuse.py / phoenix.py / openlit.py   # 升级：fan-out 场景 + 生产级打磨（CLI 纪律不变）
│   └── README.md                               # 升级：5+1 键字段清单 + 第四方通用口径 + as-of 更新（拆分而不删）
├── verification/
│   ├── README.md                               # 更新：追加 B35F1 行
│   └── B35F1/
│       ├── acceptance.py                       # 新增：一键验收 A1–A6（B21F1 模式 · 内联 Servicer 先例）
│       └── manual-verification.md              # 新增：五段式 + fake 轮转录 + 治理追认 + Q4 冒烟记录
└── features/README.md                          # （如需）B35F1 交付注记

（根级）COMPAT.md                                # 更新：B35F1 行 / 步 15 销账注记（拆分而不删）
```

**Structure Decision**: 单包库。L5 新增 **1 个内部模块**（`_otlp_fanout.py` · 纯映射）；`OtlpExporter` 是**唯一被修改的既有 L5 行为面**（一个具名扩展方法 + 内部缓冲 · 构造签名 / 公开属性 / 生命周期不变）；`__init__.py` **零改动**（无新公开符号 ⇒ API 快照不变）。stub 基础设施落 `tests/observability/_b35f1_receiver.py`（测试侧共享）；`acceptance.py` 内联 Servicer（独立脚本先例）。**零新增公开符号**（B21F1「唯一新增公开符号 = `OtlpExporter`」的口径保持不变）。

---

## Phase 0: Research（摘要 · 详见 [research.md](./research.md)）

| # | 决策 | 理由 | 备选 |
|---|---|---|---|
| **D-01** | FR-000 落点 = `_record.py` + `_producer.py` + `_query.py` 三文件；store / `_payloads.py` 零改动 | 契约已登记（B19F1 delta · B11F1 T104 · B20F2「按 14 重读」）；`_query.RECORD_FIELDS` 白名单不改 ⇒ 查询侧丢 `fanout`（SC-000 失败）；SQLite payload TEXT 直通无 schema 变更 | 不改 `_query.py`（拒绝：查询结果无 fanout）；改 store schema（拒绝：无必要） |
| **D-02** | fan-out 映射 = **新模块** `_otlp_fanout.py` | `test_b21f1_contracts.py:159-166` AST 守卫禁止 `_otlp_mapping.py` 引用 `TraceRecord`/`on_trace_record`（B21F1 D-1）；独立模块使 Span 映射纪律（无私有前缀）对 `map_span` 继续成立 | 塞进 `_otlp_mapping.py`（拒绝：破 B21F1 守卫 + 模块 docstring 纪律） |
| **D-03** | fan-out span 身份：`trace_id = trace_id_for(record.run_id)`（与节点 span 同 trace）· `span_id = sha256("freegraph:fanout:" + task_id)[:8]`（新前缀）· parent = 节点 span context（`span_id_for(record.span_id)`） | 复用 B21F1 D-05 模式；`task_id` 每任务唯一（I-EXPORT-4）⇒ 稳定唯一；新前缀避免与节点 span 哈希域碰撞 | 复用 `span_id_for(task_id)`（拒绝：哈希域混淆风险）；随机 id（拒绝：跨进程不稳定） |
| **D-04** | fan-out span：`name = f"fanout {target}"` · `kind = INTERNAL` · `status = UNSET` · Resource/Scope/TraceFlags 复用 B21F1 常量 | 对齐 B18F1「chat {model}」/「execute_tool {tool}」命名模式；无 `gen_ai.operation.name` ⇒ INTERNAL（B21F1 规则）；冻结 5+1 键不含 error ⇒ 不扩字段 | name 用 task_id（拒绝：target 更具可读性 · task_id 已在属性）；status 映射 error（拒绝：超 B11F1 §C.4 字段清单） |
| **D-05** | `timeout` / `arg` 属性值 = **强制 JSON 字符串**：`json.dumps(v, ensure_ascii=False, sort_keys=True)`（异常 ⇒ `str(v)` 兜底）；`None` ⇒ `"null"`；`send_index` 保持 int；`producer_task_id`/`target`/`producer_node` 保持 str | B11F1 §C.4「（JSON 字符串）」字面口径；统一类型 ⇒ 第三方一律 `json.loads` 解析；`sort_keys` 对齐 B21F1 `_normalize_value` 惯例 | 标量原生透传（拒绝：混合类型 · 下游双分支）；`str(v)`（拒绝：非 JSON · 不可解析） |
| **D-06** | `OtlpExporter.on_trace_record(record)`：仅缓冲 `record.fanout is not None`（键 = `record.span_id` · 实例锁内）；`on_span_end`：**节点 span 导出成功**才 pop → 映射 → 导出 fan-out span；跳过/失败 ⇒ 丢弃 + WARNING | L2 时序保证 record 先于 span end（`superstep.py:1616-1629` 实测）⇒ join 确定性；防第三方后端出现孤儿父引用；标准任务即时 no-op（缓冲只存 fan-out） | 无条件导出 fan-out（拒绝：孤儿 span）；独立锁（拒绝：无必要 · B21F1 单锁惯例）；缓冲全部记录（拒绝：内存浪费） |
| **D-07** | fan-out span = **独立导出调用**（endpoint：`export_spans([fanout])` · exporter：`exporter.export([fanout])`）· 同款四路失败隔离 · 不重试 | 保持 B21F1 逐 span 隔离语义；短生命周期 channel 是既有 v1 取舍（R-7 先例） | 与节点 span 批量一个请求（拒绝：失败耦合 · 隔离语义变化） |
| **D-08** | stub 基础设施 = `tests/observability/_b35f1_receiver.py`：gRPC servicer（复用 B21F1 `_Servicer` 模式 + 请求记录 + **故障注入四模式**：不可达 = 关端口 / 超时 = servicer 阻塞 + 短 `timeout` / 半程拒绝 = 第 N 个请求起返错 / 中途异常 = servicer raise → UNKNOWN status）；`acceptance.py` 内联（独立脚本先例） | 已拍板（clarify Q2）；B21F1 先例成本低；四形态判据可判定 | wire-HTTP stub（拒绝：验的是用户代码）；每测试文件内联 servicer（拒绝：重复） |
| **D-09** | 三后端摄取验证 = **数据级断言剖面**（`_b35f1_receiver.py` 内 profile 函数）：Phoenix（`endpoint=` gRPC 真 wire）/ Langfuse（`exporter=` 进程内 · 全 span 完整时间戳 + root span 存在 + 标量属性）/ OpenLIT（`exporter=` 进程内 · OTLP 标准形态）/ 第四方（纯 OTLP 基线） | 已拍板（clarify Q2）；Langfuse 仅 HTTP（as-of 2026-12-11）⇒ 逐后端 wire 模拟无意义；剖面按其公开文档化要求断言 | 逐后端 wire stub（拒绝：HTTP 路径在用户侧）；只做 Phoenix（拒绝：偏离 SC-003） |
| **D-10** | 示例升级 = 三脚本图加 **fan-out 场景**（用户在自己后端可见 5 键）+ README 增 5+1 键清单 / 第四方口径 / as-of；CLI 纪律不变（不读 env · 无默认端点） | FR-004「生产级」= 真实端点形态 + 摄取口径说明 + 用户可自验 GAP-5 | 只改文档（拒绝：示例无 fan-out ⇒ 用户看不到 5 键）；新目录示例（拒绝：升级既有是 spec 原文） |
| **D-11** | 门禁更新 = **只增具名例外**：`test_b19f1_gates.py`（paths / `otlp_files` / 网络扫描 += `_otlp_fanout.py`）+ `test_architecture.py`（L5 OTel 例外 + `SIGNED_SOURCE_FILES` += `_otlp_fanout.py`）；G3/G23/G26/CI/`extras-v2.toml`/`THIRD_PARTY_NOTICES` 零变化 | 新模块 import OTel SDK（惰性）；无网络 / 无新依赖 ⇒ 其余门禁不触碰 | 放宽扫描域（拒绝：门禁失效）；不加例外（拒绝：测试红） |
| **D-12** | 零出站复验 = B21F1 default-off 手法（subprocess + `sys.modules` 断言）+ 新增「fan-out 路径不改零出站」用例（未注入 ⇒ 零记录零出站；env 设置 ⇒ 无影响）+ G28 复跑 | FR-006；B21F1 先例已验证手法 | 只跑 G28（拒绝：判据粒度不足） |
| **D-13** | skip 纪律：gRPC / 故障注入 / 剖面用例标 `linux_only` + `full_install`（B21F1 transport 先例）；FR-000 链路用例（纯 L5 stdlib）全平台；`[otlp]` 缺席相关用例 skip（不把 extra 变必需） | 已拍板（clarify Q2 ⑥）；CI 稳定 | 全平台强跑 gRPC（拒绝：不稳定）；extra 变必需（拒绝：违红线） |

**无未决澄清。**

---

## Phase 1: Design（摘要）

- **[data-model.md](./data-model.md)**：`TraceRecord` 14 字段（字段表 / 不变量 I-EXPORT-1…6 / 生命周期）；fan-out 规范描述符（6 键冻结）；**fan-out span**（OTLP 数据形态：身份 / name / kind / status / 时间 join / 父链 / 5+1 属性值归一表）；`OtlpExporter` 内部状态（缓冲 / 锁 / 诊断）；stub 组件（servicer / 故障注入模式 / 剖面）；状态转换与失败路径。
- **[contracts/record-link-contract.md](./contracts/record-link-contract.md)**：FR-000 文件级改动契约（字段位置 / 缺省 / `to_jsonable` / payload 读取 / `RECORD_FIELDS`）+ 验收映射（SC-000 / A5 前置）。
- **[contracts/fanout-otlp-mapping-contract.md](./contracts/fanout-otlp-mapping-contract.md)**：FR-003 全契约（5+1 键冻结清单 / 值归一表 / 身份派生 / name/kind/status / 时间 join / 缓冲与门控 / 失败隔离 / 零副作用）。
- **[contracts/receiver-stub-contract.md](./contracts/receiver-stub-contract.md)**：FR-001/004/005（stub 基础设施接口 / 故障注入四模式语义 / 剖面断言清单 / skip 纪律 / 零 pip 核对）。
- **[contracts/backend-integration-contract.md](./contracts/backend-integration-contract.md)**：FR-004（示例升级范围 / fan-out 场景 / 文档与 as-of / CLI 纪律 / 真实后端冒烟口径）。
- **[contracts/gate-and-frozen-surface-contract.md](./contracts/gate-and-frozen-surface-contract.md)**：FR-007（冻结面清单 / 5 处断言更新明细 / 门禁名单只增 / 追认清单 / 负向守卫清单）。
- **[contracts/upstream-parity.md](./contracts/upstream-parity.md)**：P-01…P-06 / D-3501…D-3508 / X-35-1…X-35-3 / as-of 与重核条款。
- **[quickstart.md](./quickstart.md)**：安装 / 链路验证 / 映射单测 / stub 实跑 / 故障注入 / 一键验收 / 门禁 / 人工记录命令与预期结果。

---

## Risks & Registrations

| # | 风险 / 事项 | 处置 |
|---|---|---|
| **R-1** | `on_trace_record` 接通后 L2 走 `fn_raw` 路径（每任务记录开销 + `json_safe` 投影） | 用户**显式注入**导出器时才发生（与 `FileTraceStore` 同款既定行为）；默认路径零变化（无注入 ⇒ 无方法 ⇒ `_wants_trace_records=False`）；不设墙钟断言 |
| **R-2** | gRPC stub 测试稳定性（端口绑定 / 线程 / 阻塞注入） | `linux_only` + `full_install` + 临时端口 `:0`（B21F1 R-8 先例）；阻塞型注入用 `threading.Event` 且测试 finally 释放 |
| **R-3** | 三后端摄取口径 as-of 漂移（Langfuse / Phoenix / OpenLIT 文档演进） | 文档锚点 + as-of（2026-11-24 / 2026-12-11）+ 实现轮按原则 XI 重核；已知失效风险沿用 B21F1 X-1…X-6 口径 |
| **R-4** | 追认清单（5 处断言更新 + 门禁名单）未落实 ⇒ 门禁红 / 治理缺陷 | 追认文字落 manual-verification §治理追认；**合入前 MUST 完成**（B21F1 R-3 STOP 先例）；Q1=A / 载体 / stub 形态拍板已落 spec Clarifications |
| **R-5** | fan-out span 孤儿（节点 span 导出失败 / 跳过时仍导出 fan-out） | D-06 门控：节点 span 导出成功才导出 fan-out；否则丢弃缓冲 + WARNING |
| **R-6** | 缓冲残留（运行异常中断 ⇒ record 无对应 span end） | 不变量：L2 保证 record→span-end 成对（`superstep.py:1629` 无条件调用）；异常中断的残留条目无害（uuid 键不再匹配 · 内存极小）；文档化该不变量 |
| **R-7** | `test_b21f1_examples.py` / 示例 README 守卫与示例升级冲突 | 实现时逐条核对；**拆分而不删** + 兼容更新（示例保持 `--help` 行为与既有断言原文） |
| **R-8** | Q4 真实后端冒烟未做 | 默认口径：manual-verification 写明原因 + 替代证据（stub 剖面转录）；B21F1 X-4 先例；不入 CI |
| **R-9** | `timeout`/`arg` JSON 字符串口径与 B11F1 §C.2 投影叠加（双重序列化疑虑） | 澄清：L2 投影产 JSON-safe **值**；OTLP 侧对该值做**一次** `json.dumps` ⇒ 属性是「投影值的 JSON 字符串」；data-model.md 有逐类型对照表 |
| **R-10** | B25F1 复验依赖 | 本 feature 只交付自身判据（A1–A6）；B25F1 只做跨 feature 复验；COMPAT 销账注记拆分而不删 |

---

## Green Baseline & Red List（宪法 v1.11.0 的基线义务）

### 基线（**2026-12-11 · 实施前实跑**）

```text
.venv/bin/python -m pytest -q --tb=no
3230 passed, 12 skipped, 16 warnings in 177.29s (0:02:57)
```

**与本 feature 相关的既有 skip**（`tests/runtime/test_b11f1_export_integration.py` ×3 · reason「B19F1 尚未落地 TraceRecord.fanout」）：**FR-000 落地后自动转绿**（预期 passed 3230→3233 · skipped 12→9，另加新增 B35F1 用例）。其余 skip：Windows 档 / 平台相关 / 上游缺席档（非本 feature 相关）。

### 变红清单（**预登记** · 实测后 MUST 逐条核对）

| # | 可能变红的既有断言 / 文件 | 变红原因 | 处置 |
|---|---|---|---|
| **B-1** | `tests/contracts/test_b21f1_contracts.py::test_frozen_field_counts_are_unchanged`（:98 `len(fields(TraceRecord)) == 13`） | FR-000 ⇒ 14 字段 | **更新（非放宽）**：`== 14` + 注记（契约口径本就是 14 · Q1=A）；`Span` 11 / `TraceQuery` 5 / `RunConfig` 9 / `TraceSink` 无 `on_trace_record` 断言**保持不变** |
| **B-2** | `test_b21f1_contracts.py::test_diagnostics_are_read_only_properties`（:80 `assert not hasattr(OtlpExporter, 'on_trace_record')`） | FR-003 具名扩展 | **更新（非放宽）**：翻转为 `hasattr` + 注记「B35F1 具名扩展（spec FR-003 预授权 · 追认落 manual-verification）」；原断言原文保留为历史注记（拆分而不删） |
| **B-3** | `tests/observability/test_b21f1_export.py::test_trace_record_is_not_exported`（:97 `assert not hasattr(exporter, "on_trace_record")`） | 同 B-2 | **更新（非放宽）**：同 B-2 翻转；**保留**「无 `trace_record` 命名 span」负向守卫；**新增**「标准任务记录不产生额外导出」断言 |
| **B-4** | `tests/observability/test_b20f1_format.py`（:29 `RECORD_FIELDS` 常量 + :70 `set(objs[0]) == RECORD_FIELDS` 严格键集） | `to_jsonable()` 输出 += `fanout` 键 | **只增** `"fanout"`（B20F1 spec :270 已「行含 14/14 字段（含 fanout）」） |
| **B-5** | `tests/observability/test_b20f2_sqlite_write.py`（:32 `RECORD_FIELDS` 常量） | 同 B-4 | **只增** `"fanout"`（B20F2 spec :21-22 已「按 14 重读」） |
| **B-6** | `tests/contracts/test_b19f1_gates.py`（:42-58 paths / `otlp_files` · :83-99 网络扫描） | 新模块 `_otlp_fanout.py` import OTel SDK | **只增**：paths + `otlp_files` + 网络扫描清单 += `_otlp_fanout.py`；扫描域与其它模块禁令**不变** |
| **B-7** | `tests/contracts/test_architecture.py`（:121-123 L5 OTel 例外 · :159-161 `SIGNED_SOURCE_FILES`） | 同 B-6 | **只增** `_otlp_fanout.py` 两处 |
| **B-8** | `tests/runtime/test_b11f1_export_integration.py` ×3（skip） | FR-000 落地 | **转绿（非红）**：零改动；MUST NOT 修改断言迁就实现 |
| **B-9** | 注入 `OtlpExporter` 跑图的既有 B21F1 用例（export / failure / transport） | `on_trace_record` 存在 ⇒ `_wants_trace_records=True` ⇒ L2 走 `fn_raw` + 记录流 | **预期保持绿**（标准任务不产生导出调用 · 计数不变）；若变红 ⇒ 逐条判定是否属已追认扩展的副作用，MUST NOT 弱化断言 |
| **B-10** | `tests/observability/test_b21f1_examples.py`（示例存在 / `--help` / README 断言） | 示例升级（fan-out 场景 / README 增量） | **兼容更新**：既有断言原文保留（拆分而不删）；新增 fan-out 场景断言 |
| **B-11** | `tests/runtime/test_acceptance_script.py` | 新一键验收 | **只增** B35F1 守卫；既有用例保留 |
| **B-12** | `harness/verification/README.md` / `COMPAT.md` | 新记录行 / 销账注记 | **只增**；既有行逐字保留 |
| **B-13** | 全量测试计数 | 新增测试 | 只增不减；基线 3230 passed 不下降（B-8 转绿 + 新增 ⇒ 只升） |

> 实施前 MUST 重跑基线；若变红，先判「是否由本 feature 落地形态导致」→ 再判「是否属冻结断言」；**MUST NOT** 以「实现期再说」放过。**B-13 是硬约束**：不得靠修改既有测试来「修复」。

---

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| **新增 1 个 L5 内部模块 `_otlp_fanout.py`** | B21F1 守卫测试（`test_mapping_does_not_reference_trace_record`）AST 禁止 `_otlp_mapping.py` 引用 `TraceRecord`；fan-out 映射必须消费 `TraceRecord.fanout` ⇒ 只能独立模块 | 塞进 `_otlp_mapping.py`（拒绝：破 B21F1 守卫 + 模块 docstring「不解析 TraceRecord」纪律）；放 `_otlp_exporter.py`（拒绝：纯映射与 I/O 混杂 · 难测） |
| **`OtlpExporter` 增加第 4 个方法 `on_trace_record`（具名扩展）** | GAP-5 要求 fan-out 数据到达 OTLP 层；唯一已登记链路 = `TraceRecord.fanout`；`SpanProducer` 鸭子扩展点（`_wants_trace_records`）是既有设计 | L2 直推 exporter（拒绝：破分层 + 无视既有扩展点）；改 `Span` 11 字段携带 fanout（拒绝：破 B18F1 冻结面）；`Span.context` 夹带（拒绝：B21F1 锁定 context 不导出 + 语义扭曲） |
| **`_pending_fanout` 缓冲 + `on_span_end` join** | `TraceRecord` 无时间戳字段（14 字段冻结）⇒ fan-out span 时间只能 join 节点 span；L2 时序（record 先于 span end）保证 join 确定性 | 用 record 到达时间当 fan-out 时间（拒绝：语义错误 · 非任务执行窗口）；缓冲全部记录（拒绝：内存浪费 · 标准任务占绝大多数） |
| **gRPC stub 故障注入测试（阻塞 / 拒绝 servicer）** | FR-005 四形态是 wire 级判据（已拍板 clarify Q2）；B21F1 先例证明 servicer 模式成本低 | 只做 mock 异常（拒绝：不验证 wire · 偏离拍板）；真实 collector 产品（拒绝：违「缺组件不 pip」+ MUST NOT 内置） |
| **三后端「数据级断言剖面」而非逐后端 wire stub** | Langfuse 仅 OTLP/HTTP（as-of 2026-12-11）且 freegraph HTTP 路径在用户侧 ⇒ 逐后端 wire 模拟验证的是用户代码 | 内置 HTTP exporter 闭包（拒绝：certifi/MPL-2.0 违白名单）；只做 Phoenix（拒绝：SC-003 要求三后端各 ≥ 1 例） |

> 唯一「冻结面更新」= `TraceRecord` 13→14（**已登记契约的实现** · Q1=A）+ B21F1 两处 `on_trace_record` 负向断言（**具名扩展** · spec 预授权）+ B20F1/B20F2 两处测试常量（**只增** · spec 已按 14 重读）+ 门禁名单两处（**只增**）。均属**更新（非放宽）**，登记于 [contracts/gate-and-frozen-surface-contract.md](./contracts/gate-and-frozen-surface-contract.md)，追认文字合入前落 manual-verification。

---

## Implementation Sequencing（供 /speckit.tasks 展开）

1. **FR-000 链路补齐（先红后绿 · US1/A5 前置）**：
   - 红已就位：`test_b11f1_export_integration.py` ×3 skip（落地转绿）；新增 `test_b35f1_record_link.py`（producer 读取 / JSONL 行 / 查询结果 / 标准任务 `None`）。
   - 绿：`_record.py`（`fanout` 字段 + `to_jsonable`）→ `_producer.py`（读 `payload["fanout"]`）→ `_query.py`（`RECORD_FIELDS` += `"fanout"`）。
   - 同步更新：B-1（13→14）· B-4 / B-5（`RECORD_FIELDS` 常量）。
2. **FR-003 映射核心（US1/A5）**：`_otlp_fanout.py`（身份派生 / 5+1 键 / 值归一 / name/kind/status / 时间 join）+ `test_b35f1_fanout_mapping.py`（含 `producer_node` 省略 / `timeout=null⇒"null"` / 标准任务无属性 / 节点 span 零改动负向）。
3. **FR-003 exporter 接线（US1/A5）**：`_otlp_exporter.py`（`on_trace_record` 钩子 + `_pending_fanout` 缓冲 + `on_span_end` join 导出 + 门控/丢弃 WARNING）+ B-2 / B-3 断言更新 + B-6 / B-7 门禁名单 += `_otlp_fanout.py`。
4. **FR-001/002/004/005 stub 实跑 + 失败隔离（US1/US3/US4 · A1–A4）**：`_b35f1_receiver.py`（gRPC servicer + 故障注入四模式 + 剖面）+ `test_b35f1_receiver.py`（span 正确性五项断言 + 三后端剖面各 ≥ 1 + 第四方 ≥ 1 · `linux_only`+`full_install`）+ `test_b35f1_failure.py`（四形态）。
5. **FR-006 零出站复验（US2/A6）**：`test_b35f1_default_off.py`（subprocess + `sys.modules` + env 无影响 + fan-out 路径不改零出站）+ G28 复跑。
6. **FR-004 示例升级（US4/A3）**：三脚本 fan-out 场景 + 生产级打磨 + README 增量（5+1 键清单 / 第四方口径 / as-of）+ B-10 兼容更新。
7. **契约 / 门禁 / 差分（A6 · 原则 XI）**：`test_b35f1_contracts.py`（公开面 / 14 字段 / 键冻结清单 / 模块纪律 / 冻结面负向守卫逐项）+ `test_b35f1_gates.py`（依赖零变化 / 无 env / 无网络 / 无自研编码）+ `test_b35f1_otlp_parity.py`（D-3501…D-3508）。
8. **验收 / 人工（原则 V/VI · FR-008）**：`harness/verification/B35F1/acceptance.py`（A1–A6 · 内联 Servicer）+ `manual-verification.md` 五段式（含 fake 轮 stub 实跑转录 + **治理追认清单** + Q4 冒烟记录）+ B-11 / B-12 + `test_b35f1_manual_record_guard.py`（记录写就后加入）。
9. **Polish**：全量回归（B-13 硬约束）+ G21–G30 复跑 + 三后端 as-of 重核（原则 XI）+ COMPAT 销账注记。

---

## Notes

- `harness/demo/target.py` **零改动**（只读基准）。
- **零新增依赖声明**：`pyproject.toml` diff == 0（基础 `dependencies == []` · `[otlp]` 声明不变）；`THIRD_PARTY_NOTICES` 不变；G3/G23/G26/CI/`extras-v2.toml` 不变。
- **零新增公开符号**：`observability.__all__` 不变；`OtlpExporter` 是唯一被扩展的公开类（一个具名方法 · 登记 + 追认）；`TraceSink` 协议不动。
- `import freegraph` 不加载 L5 / OTel；`import freegraph.observability` 不加载 OTel / grpc（`_otlp_fanout.py` 随 mapping 在 `OtlpExporter` 构造时**惰性**加载 · 门禁名单已登记）。
- 冻结面负向守卫**先行**（TDD · spec §9）：FR-007 清单的契约断言在实现落地前先写。
- L4 persistence / L2 runtime / L1 contracts **零改动**（FR-000 只在 L5 三文件 + 一个新 L5 模块）。
- 手动验证记录：`harness/verification/B35F1/manual-verification.md`（五段式：验证环境 / 验证步骤 / 实际输出 / 结论（含治理追认）/ 遗留问题）；由 `test_b35f1_manual_record_guard.py` 守卫。
- 本命令只到 Phase 1；`tasks.md` 由 `/speckit.tasks` 生成。
