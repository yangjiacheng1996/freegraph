# Contract: 冻结面与门禁（FR-007 · 治理追认清单）

**Feature**: B35F1 · **Date**: 2026-12-11 · **Spec**: [../spec.md](../spec.md)

> 本契约锁定本 feature 触碰的全部**既有断言 / 门禁名单**的处置方式（全部「更新（非放宽）」或
> 「只增」）、**负向守卫清单**（FR-007）与**追认清单**（合入前 MUST 完成）。
> 总原则：**拆分而不删**——既有断言原文保留为历史注记，更新处注明依据与日期。

---

## 1. 冻结面负向守卫清单（FR-007 · 逐项断言化 · 先行于实现）

| # | 冻结面 | 守卫断言落点 |
|---|---|---|
| G-1 | B8F2 信封（values 档四键 / 其余六档三键 · v2 统一信封） | 既有 stream 契约测试零改动 + `test_b35f1_contracts.py` 复 assert 关键常量 |
| G-2 | `PregelTask` **七字段** | 既有 `test_b19f1_contracts.py:46` 零改动 |
| G-3 | `TraceRecord` 字段面：既有 13 字段名不改 + `fanout` 只增（14）+ `kind="trace_record"` 不改名 | `test_b11f1_export_integration.py`（转绿）+ `test_b35f1_contracts.py` |
| G-4 | JSONL 行结构 / SQLite schema / 查询语义（B20F2） | `test_b20f1_*` / `test_b20f2_*` 既有测试（常量更新后绿 · 语义断言零弱化） |
| G-5 | B18F1 节点 span 空属性口径 + `Span` **11 字段** | `test_b35f1_receiver.py` 负向断言（节点 span 无 `freegraph.*`）+ 既有 mapping 测试 |
| G-6 | `OtlpExporter` 公开形态：构造签名 / 诊断只读属性 / 无 `close()` / 无生命周期 API | `test_b21f1_contracts.py` 既有断言（:54-69 / :72-84 除 :80 外）零改动 |
| G-7 | `TraceSink` **协议** 3 方法（不加 `on_trace_record`） | `test_b21f1_contracts.py:93` 零改动（扩展只在实现侧） |
| G-8 | `stream(mode="tasks")` **不内联**描述符（B11F1 §C.4 边界） | `test_b35f1_contracts.py`（tasks 档事件载荷无描述符键） |
| G-9 | 依赖面：基础 `dependencies == []` · `[otlp]` 声明 diff == 0 · `THIRD_PARTY_NOTICES` 不变 | `test_b35f1_gates.py` + G21/G23 复跑 |
| G-10 | 零出站 / 零 env / 无默认端点 | `test_b35f1_default_off.py` + G28 + AST 扫描（新代码无 `environ`/`getenv`） |

## 2. 既有断言更新明细（红名单 B-1…B-7 · 全部追认）

| # | 位置 | 现状 | 更新为 | 依据 |
|---|---|---|---|---|
| B-1 | `test_b21f1_contracts.py:98` | `len(fields(TraceRecord)) == 13` | `== 14` + 注记 | 契约口径本就是 14（B19F1 delta · B21F1 plan 头部 2026-12-11 注记）· Q1=A |
| B-2 | `test_b21f1_contracts.py:80` | `assert not hasattr(OtlpExporter, 'on_trace_record')` | `assert hasattr(...)` + 注记「B35F1 具名扩展（spec FR-003 预授权 · 追认落 manual-verification）」；**原断言原文保留为历史注记** | spec FR-003「具名扩展 · 登记 + 追认（拆分而不删）」 |
| B-3 | `test_b21f1_export.py:95-98` | 同 B-2 的 `not hasattr` + 「无 trace_record span」守卫 | 同 B-2 翻转；**保留**「无 `trace_record` 命名 span」负向守卫；**新增**「标准任务记录不产生额外导出」 | 同 B-2 |
| B-4 | `test_b20f1_format.py:29`（+ :70 严格键集断言） | `RECORD_FIELDS` 14 项（kind+13） | += `"fanout"` | B20F1 spec :270「行含 14/14 字段（含 fanout）」 |
| B-5 | `test_b20f2_sqlite_write.py:32` | 同 B-4 | += `"fanout"` | B20F2 spec :21-22「按 14 重读」 |
| B-6 | `test_b19f1_gates.py:42-58, 83-99` | paths / `otlp_files` / 网络扫描名单 | 三处 += `_otlp_fanout.py`（**只增** · 扫描域与其它模块禁令不变） | 新模块惰性 import OTel SDK（research D-11） |
| B-7 | `test_architecture.py:121-123, 159-161` | L5 OTel 例外名单 / `SIGNED_SOURCE_FILES` | 两处 += `_otlp_fanout.py`（**只增**） | 同上 |

**零变化门禁**：G3 extras 白名单 · G23 许可证 · G26 网络静态扫描（新模块无网络）· CI 安装范围 ·
`extras-v2.toml` · `THIRD_PARTY_NOTICES`（零新增依赖 ⇒ 全部不触碰）。

## 3. 转绿项（非红 · 零改动）

| 项 | 说明 |
|---|---|
| `test_b11f1_export_integration.py` ×3 | FR-000 落地后 skip → 绿（E-2）；**MUST NOT 修改断言迁就实现** |

## 4. 追认清单（合入前 MUST 完成 · 落 `manual-verification.md` §治理追认）

| # | 追认事项 | 依据 |
|---|---|---|
| A-1 | FR-000 归属变更（原「归 B19F1 后续任务」→ 本 feature 承接） | Q1=A 拍板（spec Clarifications · 2026-12-11） |
| A-2 | `OtlpExporter.on_trace_record` 具名扩展（B21F1「三方法」面的增量） | spec FR-003 预授权 + clarify Q3 拍板 |
| A-3 | B-1…B-3 断言更新（13→14 · `on_trace_record` 翻转 ×2） | 同 A-1 / A-2 |
| A-4 | B-4 / B-5 测试常量只增（`RECORD_FIELDS` += fanout） | B20F1/B20F2 spec 既有「按 14 重读」注记 |
| A-5 | B-6 / B-7 门禁名单只增（`_otlp_fanout.py` 具名例外） | research D-11 |

> 追认形式：发起者书面确认（manual-verification 记录确认人 + 日期）；Q1=A / 载体 / stub 形态 /
> checkpoint_id 四项拍板已在 spec Clarifications 落盘（2026-12-11）⇒ A-1…A-5 是其工程落地，
> 合入前逐条签署。**任何一条未签署 ⇒ STOP（不得合入）**（B21F1 R-3 先例）。

## 5. 破冻结面声明

**本 feature 不破任何冻结面**（spec「破冻结面回溯修订清单」）：

- `TraceRecord` 13→14 = 已登记契约的实现（契约面本就是 14）；
- `on_trace_record` = 实现侧具名扩展（协议不动 · B11F1 §C.4 明授权 B35F1 定义 OTLP 映射）；
- 其余 = 测试常量 / 门禁名单的「只增」更新。

若实现中发现任何「必须破冻结面才能交付」的情形 ⇒ **停下登记**（宪法 XII 三条），MUST NOT 静默改写。
