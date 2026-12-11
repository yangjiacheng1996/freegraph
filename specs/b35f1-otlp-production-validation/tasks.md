---

description: "Task list for B35F1 · OTLP 生产验证与第三方对接"
---

# Tasks: B35F1 · OTLP 生产验证与第三方对接

**Input**: Design documents from `/specs/b35f1-otlp-production-validation/`

**Prerequisites**: [plan.md](./plan.md) · [spec.md](./spec.md) · [research.md](./research.md) ·
[data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

**Tests**: **包含**（spec §9 红线「TDD：先红后绿；冻结面负向守卫先行」+ 宪法原则 VI 判据级覆盖）。
每个用户故事先写失败测试并确认红，再实现，再跑定向回归；差分 D-3501…D-3508 落 `tests/differential/`。
`tests/runtime/test_b35f1_manual_record_guard.py` **MUST 在 manual-verification 写就之后**才加入
（B21F1 B-16 教训：提前加入 = 永久红）。

**Organization**: 按 `spec.md` 的 **4** 个用户故事分组；US1–US2 为 P1，US3–US4 为 P2。
Setup / Foundational / Polish 为跨切面，不带故事标签。FR-000（L5 链路补齐）是 US1 的阻塞性前置
（spec A5「链路通前置」）⇒ 落 Foundational。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行（**不同文件** / 无未完成依赖）
- **[Story]**: `US1`…`US4` —— 仅**用户故事阶段**的任务带
- 每条任务 MUST 带**精确文件路径**；行尾用 `⇒ FR-xxx · SC-xxx` 标注追溯（验收 / 治理项标 `⇒ A-x` / `⇒ R-x`）
- ⚠️ 同一文件的多项修改 MUST 串行；测试文件之间可并行
- 契约引用：`contracts/record-link-contract.md`（FR-000）· `contracts/fanout-otlp-mapping-contract.md`（FR-003）·
  `contracts/receiver-stub-contract.md`（FR-001/004/005）· `contracts/backend-integration-contract.md`（FR-004）·
  `contracts/gate-and-frozen-surface-contract.md`（FR-007 + 追认清单 A-1…A-5）· `contracts/upstream-parity.md`（D-35xx）

## 路径约定

- L5（修改）：`src/freegraph/observability/{_record.py,_producer.py,_query.py,_otlp_exporter.py}`
- L5（新增）：`src/freegraph/observability/_otlp_fanout.py`
- L5 **零改动**：`_otlp_mapping.py` / `_otlp_transport.py` / `_file_store.py` / `_sqlite_store.py` / `_payloads.py` / `_inject.py` / `_time.py` / `__init__.py`（无新公开符号 ⇒ `__all__` 不变）
- L1–L4 **零改动**（`contracts/` · `runtime/` · `persistence/` · `_stategraph.py`）
- 测试：`tests/observability/`（含共享 helper `_b35f1_receiver.py`）· `tests/contracts/` · `tests/differential/` · `tests/runtime/`
- 验收：`harness/verification/B35F1/`
- 示例：`harness/examples/B21F1/{langfuse,phoenix,openlit}.py` + `README.md`
- 文档：`COMPAT.md` · `harness/verification/README.md`

---

## 基线 / 预登记红点（实施前先读）

**基线**（2026-12-11 实跑 · `main` @ `7434105`）：`.venv/bin/python -m pytest -q --tb=no` ⇒
**3230 passed, 12 skipped, 16 warnings in 177.29s**。与本 feature 相关的既有 skip：
`tests/runtime/test_b11f1_export_integration.py` ×3（reason「B19F1 尚未落地 TraceRecord.fanout」）⇒
**T005–T007 落地后自动转绿**（预期 passed ≥ 3233 · skipped ≤ 9）。

### 预登记红点（plan 红名单 B-1…B-13 → 处置任务）

| # | 预登记红点 | 处置任务 |
|---|---|---|
| **B-1** | `tests/contracts/test_b21f1_contracts.py:98` `len(fields(TraceRecord)) == 13` ⇒ 14 | T008 |
| **B-2** | `test_b21f1_contracts.py:80` `assert not hasattr(OtlpExporter, 'on_trace_record')` ⇒ 翻转（具名扩展） | T016 |
| **B-3** | `tests/observability/test_b21f1_export.py:95-98` `test_trace_record_is_not_exported` 的 `not hasattr` ⇒ 翻转 + 保留负向守卫 + 新增标准任务断言 | T016 |
| **B-4** | `tests/observability/test_b20f1_format.py:29` `RECORD_FIELDS` 常量（:70 严格键集断言）⇒ += `"fanout"` | T008 |
| **B-5** | `tests/observability/test_b20f2_sqlite_write.py:32` `RECORD_FIELDS` 常量 ⇒ += `"fanout"` | T008 |
| **B-6** | `tests/contracts/test_b19f1_gates.py:42-58,83-99` paths / `otlp_files` / 网络扫描名单 ⇒ += `_otlp_fanout.py`（只增） | T009 |
| **B-7** | `tests/contracts/test_architecture.py:121-123,159-161` L5 OTel 例外 / `SIGNED_SOURCE_FILES` ⇒ += `_otlp_fanout.py`（只增） | T009 |
| **B-8** | `tests/runtime/test_b11f1_export_integration.py` ×3 skip ⇒ 转绿（**零改动**该文件） | T005–T007 触发 · T008 核对 |
| **B-9** | 注入 `OtlpExporter` 跑图的既有 B21F1 用例（export / failure / transport）——`on_trace_record` 存在 ⇒ L2 走 `fn_raw` + 记录流 | T017 核对（预期保持绿：标准任务不产生导出调用；若红 ⇒ 逐条判定是否属已追认扩展副作用 · MUST NOT 弱化断言） |
| **B-10** | `tests/observability/test_b21f1_examples.py`（示例存在 / `--help` / README 断言）与示例升级冲突 | T027（兼容更新 · 既有断言原文保留） |
| **B-11** | `tests/runtime/test_acceptance_script.py` 新一键验收 | T035（只增） |
| **B-12** | `harness/verification/README.md` / `COMPAT.md` 新记录行 / 销账注记 | T034（只增 · 既有行逐字保留） |
| **B-13** | 全量测试计数 | T037（硬约束：只增不减 · 不得靠修改既有测试「修复」） |

### 必须保持绿（KEEP）

| # | 必须保持绿 | 说明 |
|---|---|---|
| **KEEP-1** | `tests/runtime/test_b11f1_export_integration.py` ×3 | 转绿而非修改（**MUST NOT 改断言迁就实现**） |
| **KEEP-2** | `tests/observability/test_b21f1_transport.py` / `test_b21f1_mapping.py` / `test_b21f1_default_off.py` | B21F1 既有判据零弱化（transport 用例图无 fan-out ⇒ 记录流不影响导出计数） |
| **KEEP-3** | `tests/contracts/test_b19f1_lazy.py` 等 L5 惰性测试 | `import freegraph.observability` 仍不加载 OTel / grpc（新模块惰性） |
| **KEEP-4** | B20F1/B20F2 查询语义测试（过滤 / 排序 / 容错） | `fanout` 只增字段 · 既有丢弃规则对**未知**字段不变 |
| **KEEP-5** | G27 / G28 门禁（`gate_G27_zero_egress.py` / `gate_G28_offline_equiv.py`） | 零出站红线 |
| **KEEP-6** | `test_b21f1_contracts.py` 其余断言（构造校验 / 诊断只读 / 无生命周期 API / `TraceSink` 协议 3 方法 :93 / schema 泄漏扫描） | 本 feature 只动 :80 与 :98 两处（B-1/B-2） |

> **纪律**：B-1…B-7 MUST 按「**拆分而不删** + 判据只可更严」处置（原断言原文保留为历史注记 +
> 注明 B35F1 追认依据）；KEEP-1…KEEP-6 MUST 保持绿；其余测试 MUST 保持绿；**MUST NOT** 写永久红的 CI。
> 追认清单 A-1…A-5（`contracts/gate-and-frozen-surface-contract.md` §4）合入前 MUST 完成签署；
> 任何一条未签署 ⇒ **STOP**。

## 行数预算（spec Assumptions · 实施期实测）

| 项 | 立项建议基线 | 计划合计 | 实施期实测（2026-12-11） |
|---|---|---|---|
| 实现 | ~400（含 FR-000 增量 ~40–80 · 计入不单列） | ~400 | **~307**（src diff 147 + 新模块 `_otlp_fanout.py` 160） |
| 测试 | ~450 | ~450 | **~2,055**（新增 10 文件 1,973 + 既有测试更新 82） |
| 示例与文档 | ~150 | ~150 | **~1,018**（示例 + COMPAT + verification README diff 225 + `harness/verification/B35F1/` 793） |
| **合计** | **~1,000** | **~1,000** | **~3,380** |

> **超预算如实登记**（spec Assumptions 纪律：MUST NOT 削减判据换行数）。超支主因：
> ① 测试含共享 stub 基础设施（`_b35f1_receiver.py` ~330 行 · 5 个测试文件 + acceptance 复用）；
> ② 判据级负向断言全量落地（SC-001…SC-006 逐项 · 冻结面守卫 G-1…G-10 · 红点 N-1…N-6 处置）；
> ③ 验收脚本自包含（内联 servicer + 剖面 · ~480 行）+ 人工记录五段式含全部转录（~310 行）。
> 实现侧（~307）在预算内且低于建议值（L5 三文件小增量 + 单新模块 + exporter 接线）。

---

<!-- TRACE_TABLES_START -->

## 追溯表（FR → 任务）

| # | 任务 |
|---|---|
| FR-000 | T004 / T005 / T006 / T007 / T008 |
| FR-001 | T003 / T011 / T013 / T017 |
| FR-002 | T013 / T017 |
| FR-003 | T003 / T012 / T014 / T015 / T016 / T017 |
| FR-004 | T011 / T013 / T022 / T023 / T024 / T025 / T026 / T027 / T028 / T036 |
| FR-005 | T011 / T015 / T020 / T021 |
| FR-006 | T018 / T019 |
| FR-007 | T009 / T010 / T029 |
| FR-008 | T026 / T031 / T032 / T033 / T034 |

## 追溯表（SC → 任务）

| # | 任务 |
|---|---|
| SC-000 | T004 / T005 / T006 / T007 / T008 |
| SC-001 | T013 / T017 |
| SC-002 | T012 / T013 / T014 / T015 / T017 |
| SC-003 | T013 / T022 / T028 / T031 |
| SC-004 | T020 / T021 |
| SC-005 | T018 / T019 |
| SC-006 | T008 / T009 / T010 / T015 / T027 / T029 |
| SC-007 | T001 / T030 / T031 / T033 / T035 / T037 |

## 追溯表（验收判据 A1–A6 → 任务）

| # | 判据 | 任务 |
|---|---|---|
| A1 | stub 实跑 | T011 / T013 / T017 / T031 |
| A2 | 导出 span 正确 | T012 / T013 / T014 / T017 / T031 |
| A3 | 三后端对接 | T013 / T022 / T023–T026 / T028 / T031 / T036 |
| A4 | 失败隔离 | T020 / T021 / T031 |
| A5 | GAP-5 映射 | T004–T008 / T012–T017 / T031 |
| A6 | 零出站 / 冻结面不变 | T009 / T010 / T018 / T019 / T029 / T031 |

<!-- TRACE_TABLES_END -->

---

## Phase 1: Setup（共享基础设施）

**Purpose**: 基线固化、测试骨架与新模块骨架

- [X] T001 跑既有测试套件 `.venv/bin/python -m pytest -q --tb=no`，把基线（预期 **3230 passed / 12 skipped** · 若漂移以实测为准）写入新建的 `harness/verification/B35F1/manual-verification.md` 最小五段式骨架（§1 验证环境）；**并按宪法 v1.11.0 实测复核冻结断言**：在临时副本按本 feature 落地形态（`TraceRecord` 14 字段 + `OtlpExporter.on_trace_record` + `RECORD_FIELDS` += fanout）改动源码 ⇒ 跑既有套件 ⇒ 实测采集变红断言，逐条核对上方红点 B-1…B-13 是否完整（缺失 ⇒ 补登记 · 带 `文件:行号` + 变红原因）⇒ R-4 · SC-007
- [X] T002 [P] 创建测试骨架（仅文件 + 署名头 + 空占位 · 不含产品断言）：`tests/observability/test_b35f1_record_link.py` · `tests/observability/test_b35f1_fanout_mapping.py` · `tests/observability/test_b35f1_receiver.py` · `tests/observability/test_b35f1_failure.py` · `tests/observability/test_b35f1_default_off.py` · `tests/contracts/test_b35f1_contracts.py` · `tests/contracts/test_b35f1_gates.py` · `tests/differential/test_b35f1_otlp_parity.py`（⚠️ `test_b35f1_manual_record_guard.py` **不在此列**——T033 在记录写就后加入）⇒ SC-007
- [X] T003 [P] 创建 `src/freegraph/observability/_otlp_fanout.py` 骨架：署名头（宪法原则 X）+ 模块 docstring 为首个语句（说明：fan-out 描述符 → 专用 fan-out span 纯映射 · 属 B35F1 · 消费 `TraceRecord.fanout` · 本模块是 `freegraph.fanout.*` 属性前缀的**唯一**落点）+ `from __future__ import annotations` + OTel SDK import（`ReadableSpan` / `SpanContext` / `SpanKind` / `Status` / `StatusCode` · 与 `_otlp_mapping.py` 同惰性面）+ `from ._otlp_mapping import _RESOURCE, _SCOPE, _TRACE_FLAGS, span_id_for, trace_id_for` + `__all__ = []` + `fanout_span_id_for(task_id: str) -> int` / `map_fanout_span(...)` 函数签名（体暂 `raise NotImplementedError`）⇒ FR-003

**Checkpoint**: 基线 / 骨架就绪；可开始 Foundational。

---

## Phase 2: Foundational（阻塞性前置 · US1 的 A5 依赖本阶段）

**Purpose**: FR-000 L5 链路补齐（契约已登记 · Q1=A）+ 门禁名单只增 + 冻结面负向守卫先行

**⚠️ CRITICAL**: FR-000 未完成前 US1 不得开始（spec A5「FR-000 链路通前置」· SC-000）。

- [X] T004 在 `tests/observability/test_b35f1_record_link.py` 写链路失败测试并**确认红**：① `TraceRecord` 可 `fanout=` 关键字构造 · 缺省 `None`；② `to_jsonable()` 原样含 `"fanout"` 键（fan-out 描述符 6 键原样 · 标准任务 `None`）；③ 跑真实 fan-out 图（1 生产者 → N 个 `Send`）+ 记录型 sink ⇒ 收到的 `TraceRecord.fanout` == 描述符；④ JSONL 行（`FileTraceStore`）`kind="trace_record"` 元素原样含 `fanout`；⑤ SQLite 行同款；⑥ `query()` 结果的 `kind="trace_record"` 元素原样含 `fanout`；⑦ fan-out 任务 `input_state` 与描述符 `arg` 同投影（I-EXPORT-6）⇒ FR-000 · SC-000
- [X] T005 修改 `src/freegraph/observability/_record.py`：`TraceRecord` += 字段 `fanout: Mapping[str, Any] | None = None`（**位置在既有 13 字段之后** · `error` 字段后 · 契约逐字）；`to_jsonable()` 返回 dict += `"fanout": self.fanout`（**原样输出** · 不再投影 · `json_safe` 不作用于 `fanout`）；docstring 同步（拆分而不删）⇒ FR-000 · SC-000（触发 B-8：`test_b11f1_export_integration.py::test_trace_record_has_fanout_field_with_default_none` 转绿 · 该文件零改动）
- [X] T006 修改 `src/freegraph/observability/_producer.py` 的 `on_trace_record`：构造 `TraceRecord` 时 += `fanout=payload["fanout"]`（**直接下标**——键恒在是 L2 契约 `_span_hook.py:82,100` · 与既有 13 键同款 · MUST NOT 用 `.get`）⇒ FR-000 · SC-000
- [X] T007 [P] 修改 `src/freegraph/observability/_query.py`：`RECORD_FIELDS` += `"fanout"`（置于 `"error"` 之后 · 14 + kind）⇒ FR-000 · SC-000
- [X] T008 [P] 既有断言更新（B-1 / B-4 / B-5 · **拆分而不删** · 注记「B35F1 · 契约口径 14 字段（B19F1 spec 2026-12-04 delta）· Q1=A 追认落 manual-verification」）：`tests/contracts/test_b21f1_contracts.py:98`（`== 13` → `== 14`）+ `tests/observability/test_b20f1_format.py:29` `RECORD_FIELDS` 常量 += `"fanout"` + `tests/observability/test_b20f2_sqlite_write.py:32` 同款；**核对** `test_b11f1_export_integration.py` ×3 转绿且该文件零改动（B-8 / KEEP-1）⇒ FR-000 · SC-000 · SC-006
- [X] T009 [P] 门禁名单只增（B-6 / B-7 · 依赖 T003 骨架已存在）：`tests/contracts/test_b19f1_gates.py`（paths 清单 += `_otlp_fanout.py` · `otlp_files` 例外集 += `_otlp_fanout.py` · 网络扫描清单 += `_otlp_fanout.py` 断言无 socket/requests）+ `tests/contracts/test_architecture.py`（:121-123 L5 OTel 例外名单 += `_otlp_fanout.py` · `SIGNED_SOURCE_FILES` += `"src/freegraph/observability/_otlp_fanout.py"`）；扫描域与其它模块禁令**不变**（只增 · 注记 B35F1 追认）⇒ FR-007 · SC-006
- [X] T010 在 `tests/contracts/test_b35f1_contracts.py` 写冻结面负向守卫 G-1…G-10（`contracts/gate-and-frozen-surface-contract.md` §1 逐项 · **守卫先行** · spec §9）：B8F2 信封关键常量 / `PregelTask` 7 字段 / `TraceRecord` 14 字段 + `kind="trace_record"` 不改名 / `Span` 11 字段 / `OtlpExporter` 构造签名 + 诊断只读 + 无 `close()` / `TraceSink` 协议仍 3 方法（无 `on_trace_record`）/ `observability.__all__` 不变 / `stream(mode="tasks")` 载荷不内联描述符 / `pyproject.toml` `dependencies == []` + `[otlp]` 声明常量比对 / 新代码无 `environ|getenv`（AST）——本任务落地时点应**全绿**（实现尚未触碰这些面）；后续任务 MUST 保持绿 ⇒ FR-007 · SC-006

**Checkpoint**: FR-000 链路通（SC-000）+ 守卫就位；US1 可开始。

---

## Phase 3: User Story 1 - 接进 LangFuse 看我的图（含 fan-out 5 字段）（Priority: P1）🎯 MVP

**Goal**: stub 接收端实跑（gRPC 真 wire + 进程内）+ 导出 span 正确性五项断言 + GAP-5 fan-out 映射落地（专用 fan-out span · 5+1 键）+ 三后端数据级剖面各 ≥ 1 例。

**Independent Test**: 起源码内置接收端跑含 fan-out 的图 ⇒ 实收数据断言：5 必需键可见率 100% + 必带四项导出对应物 + 父子序列差异 0 + `checkpoint_id` 不出现 + 节点 span 零改动（quickstart §1–§3）。

### Tests for User Story 1（先写 · 确认红）

- [X] T011 [P] [US1] 创建共享 stub 基础设施 `tests/observability/_b35f1_receiver.py`（契约 `contracts/receiver-stub-contract.md` §1–§4）：① gRPC stub server（B21F1 `test_b21f1_transport.py:35-41` servicer 模式 · `grpc.server(ThreadPoolExecutor)` + `add_insecure_port("127.0.0.1:0")` + 请求逐层展平 helper）+ 故障注入开关（`unreachable` / `timeout`（servicer 阻塞 `threading.Event` · 测试 finally 必释放）/ `reject_after(n)`（第 n 个请求起返错 status）/ `raise_midway`（servicer raise ⇒ UNKNOWN））；② 进程内 stub exporter（`RecordingSpanExporter` 模式 · `.spans` 记录 · 可注入 `FAILURE` / raise）；③ 剖面断言函数 ×4（Phoenix / Langfuse / OpenLIT / 第四方 · 断言要点逐字按 `receiver-stub-contract.md` §4 表）；④ 全程只绑定 `127.0.0.1` · `stop()` 必调；⑤ `[otlp]` 缺席 ⇒ 模块级 `pytest.importorskip` 或 fixture skip（缺席即 skip · 不把 extra 变必需）⇒ FR-001 · FR-004 · FR-005
- [X] T012 [P] [US1] 在 `tests/observability/test_b35f1_fanout_mapping.py` 写映射失败测试并**确认红**（契约 `contracts/fanout-otlp-mapping-contract.md` §2–§3 · data-model §3 值归一表逐字）：① 5 必需键冻结名逐字（`freegraph.fanout.producer_task_id` / `.target` / `.send_index` / `.timeout` / `.arg`）；② `timeout`/`arg` = `json.dumps(v, ensure_ascii=False, sort_keys=True)` 字符串（`None` ⇒ `"null"` · 异常 ⇒ `str(v)` 兜底 · **标量也序列化**：`"hello"` ⇒ `'"hello"'`）；③ `send_index` = int 原生；④ `producer_node` 未带 ⇒ 属性**省略**（MUST NOT 伪造）；⑤ `span_id = sha256("freegraph:fanout:" + task_id)[:8]`（新前缀）；⑥ `name == f"fanout {target}"`；⑦ `kind == INTERNAL` · `status == UNSET`；⑧ 时间 = 节点 span 的 start/end（纳秒）· 父 = 节点 span context · `trace_id` 与节点 span 相同；⑨ **负向**：标准任务无任何 `freegraph.fanout.*` · fan-out span 只有 5+1 键 · 节点 span 本体零改动 · 无 `checkpoint_id` 类私有属性 ⇒ FR-003 · SC-002
- [X] T013 [P] [US1] 在 `tests/observability/test_b35f1_receiver.py` 写实跑失败测试并**确认红**（`@pytest.mark.linux_only` + `@pytest.mark.full_install`）：① gRPC wire 实收（`endpoint=` + `insecure=True`）：span 正确性五项断言（FR-002 逐字：name/kind/时间结构 · 必带四项**导出对应物**——`run_id`⇒`trace_id` 稳定派生 / `thread_id`⇒`gen_ai.conversation.id`（str 时）/ `node`⇒节点 span name / `checkpoint_id` **不导出负向守卫** · semconv `gen_ai.*`+`error.type` 原样 · 父子/节点序列与 `stream` 事件或本地 trace 对照差异 0 · 节点 span 无 `freegraph.*`）；② fan-out 图实收：**专用 fan-out span** 存在 · 5 必需键可见率 100%（SC-002）· `producer_node` 省略纪律 · 父 = 节点 span；③ 进程内 stub（`exporter=` 模式）：fan-out span 数据契约同款断言；④ 三后端剖面各 ≥ 1 例（SC-003）；⑤ 标准任务图 ⇒ 零 fan-out span（负向 · 含缓冲 no-op 白盒断言：`_pending_fanout` 恒空——内部状态断言照 B21F1「仅测试使用」惯例）；⑥ 同 `run_id` 重跑 ⇒ `trace_id` 稳定不串号（Edge Cases）⇒ FR-001 · FR-002 · SC-001 · SC-002 · SC-003

### Implementation for User Story 1

- [X] T014 [US1] 在 `src/freegraph/observability/_otlp_fanout.py` 实现 `fanout_span_id_for` + `map_fanout_span`（T003 骨架落地 · 契约 `fanout-otlp-mapping-contract.md` §2–§3）：签名 `map_fanout_span(record_fanout, *, run_id, task_id, node_span_id, node_readable) -> MappingResult 口径`；身份 / name / kind / status / 时间 join / 父链 / 5+1 键值归一**逐字按 data-model §3**（I-EXPORT 不变量逐字：`timeout` 键恒在 · `producer_node` 未带 ⇒ MUST 省略 · MUST NOT 伪造）；异常兜底（任何映射失败 ⇒ `MappingResult(skip_reason=...)` · **绝不抛出**）；`__all__` 只增两函数（模块内部 · 不进 `observability.__all__`）⇒ FR-003 · SC-002
- [X] T015 [US1] 修改 `src/freegraph/observability/_otlp_exporter.py`（契约 `fanout-otlp-mapping-contract.md` §4 · **构造签名 / 诊断属性 / 生命周期面零改动**）：① `_import_otlp_module` 扩展 `"fanout"` 分支（惰性 · 缺 extra 同款 `ImportError` + 安装提示）；② `__init__` += `self._pending_fanout: dict[str, TraceRecord] = {}` + `self._fanout` 模块句柄（私有属性 · 不破 `test_current_span_returns_none_and_no_otel_leak` 的下划线断言）；③ 新增 `on_trace_record(self, record)`：`record.fanout is None` ⇒ 即时 no-op；非 `None` ⇒ 实例锁内 `_pending_fanout[record.span_id] = record`；方法体 try/except `Exception` 兜底 + WARNING · **绝不向 L2 抛出**；④ `on_span_end` 扩展：既有节点导出流程后 `record = _pending_fanout.pop(span.id, None)`——**仅节点 span 成功导出**（无 skip / no_export / 未抛错 / 未返 FAILURE）⇒ `map_fanout_span` + **独立导出调用**（endpoint：`export_spans([fanout_readable], ...)` · exporter：`exporter.export([fanout_readable])` · 同款四路诊断 · 不重试）；节点跳过/失败 ⇒ 丢弃 + WARNING（防孤儿 · research D-06）；`TraceSink` 协议不动（扩展只在实现侧）⇒ FR-003 · FR-005 · SC-002
- [X] T016 [P] [US1] 断言更新 B-2 / B-3（**拆分而不删** · 依赖 T015 完成）：`tests/contracts/test_b21f1_contracts.py:80`（`assert not hasattr(OtlpExporter, 'on_trace_record')` → `assert hasattr(...)` + 注记「B35F1 具名扩展（spec FR-003 预授权 · 追认 A-2 落 manual-verification）」· 原断言原文保留为历史注记）+ `tests/observability/test_b21f1_export.py:95-98`（同款翻转 + **保留**「无 `trace_record` 命名 span」负向守卫 + **新增**「标准任务记录不产生额外导出」断言）⇒ FR-003 · SC-006
- [X] T017 [US1] 跑 `test_b35f1_fanout_mapping.py` + `test_b35f1_receiver.py` 修正到绿（T012/T013 红转绿）；**核对 B-9**：`test_b21f1_export.py` / `test_b21f1_failure.py` / `test_b21f1_transport.py` 保持绿（记录流不改变导出计数）；核对 KEEP-2 / KEEP-3 / KEEP-6；跑 `test_b35f1_record_link.py`（T004）确认 FR-000 仍绿 ⇒ FR-001 · FR-002 · FR-003 · SC-001 · SC-002

**Checkpoint**: US1 独立可验收（A1 / A2 / A5 + SC-000 / SC-001 / SC-002）——**MVP 达成点**。

---

## Phase 4: User Story 2 - 不导出时零负担、零出站（Priority: P1）

**Goal**: 默认关闭不变量在生产验证语境复验（B21F1 A4 判据）：未装 extra / 未传端点 ⇒ 零出站 / 零 import / 零行为差异；零 env。

**Independent Test**: 未注入 tracer 跑含 fan-out 的图 ⇒ 零记录零出站；设置 `OTEL_*` / `LANGSMITH_*` ⇒ 行为不变（quickstart §5）。

### Tests for User Story 2（先写）

- [X] T018 [P] [US2] 在 `tests/observability/test_b35f1_default_off.py` 写不变量测试（B21F1 `test_b21f1_default_off.py` 手法 · subprocess + `sys.modules`）：① `import freegraph.observability`（`_otlp_fanout.py` 已存在的前提下）⇒ `opentelemetry` / `grpc` 不在 `sys.modules`；② 未注入 tracer 跑**含 fan-out 的图** ⇒ 零记录（`TraceRecordConstructionCounter` 类手法）· 零出站 · 行为差异 0；③ 设置 `OTEL_EXPORTER_OTLP_ENDPOINT` / `LANGSMITH_*` 等 env 重跑 ⇒ 导出行为不变（零 env）；④ 缺 extra 时构造 `OtlpExporter(endpoint=...)` ⇒ `ImportError` 时机断言（B21F1 既有 · 复验）⇒ FR-006 · SC-005（⚠️ 「注入 exporter 但无 fan-out ⇒ 缓冲 no-op」的白盒断言归 T013⑤——其断言对象 `_pending_fanout` 由 T015 首次引入，US2 不依赖 US1）

### Implementation for User Story 2

- [X] T019 [US2] 跑 `test_b35f1_default_off.py` 修正到绿（不变量复验 · 无产品代码改动——若红 ⇒ 停下登记，MUST NOT 以改测试「修复」）；复跑 G27（`.venv/bin/python harness/scripts/gates/gate_G27_zero_egress.py` · 只观测不阻断）；G28 断网等价由 CI 全量档承载（本地可跑则跑 `gate_G28_offline_equiv.py` · 需网络命名空间权限）⇒ FR-006 · SC-005 · KEEP-5

**Checkpoint**: US2 独立可验收（A6 的零出站段 + SC-005）。

---

## Phase 5: User Story 3 - 后端挂了图照常跑（失败隔离 · 生产级）（Priority: P2）

**Goal**: 四形态故障 wire 级实跑复验：图照常跑完 · 终态差异 0 · 失败仅记录 · 无泄漏。

**Independent Test**: gRPC stub 注入四形态跑图 ⇒ 成功率 100% · 终态与无故障基线一致（quickstart §4）。

### Tests for User Story 3（先写 · 依赖 T011 基础设施 + T015 接线）

- [X] T020 [P] [US3] 在 `tests/observability/test_b35f1_failure.py` 写四形态失败测试并**确认红**（`@pytest.mark.linux_only` + `@pytest.mark.full_install` · 契约 `receiver-stub-contract.md` §2）：① `unreachable`（指向未监听端口 / server 已 stop）；② `timeout`（servicer 阻塞 `threading.Event` + exporter `timeout=0.1` · finally 释放 Event）；③ `reject_after(n)`（第 n 个请求起返错 status · 前半成功后半失败）；④ `raise_midway`（servicer raise ⇒ UNKNOWN）。通用断言（SC-004 逐字）：运行成功率 100% · 终态与无故障基线差异 0 · 无异常泄漏到用户面 · 四路诊断面记录（`on_error` 回调触发 / `export_errors` 计数准确 / `last_error` 非空 / WARNING 日志）· `BaseException` 不被吞；**fan-out 门控断言**：节点 span 导出失败 ⇒ 缓冲丢弃 + fan-out 不尝试（无孤儿导出）；fan-out 导出失败 ⇒ 节点 span 不受影响（逐 span 隔离 · Edge Cases「导出部分失败」）⇒ FR-005 · SC-004

### Implementation for User Story 3

- [X] T021 [US3] 跑 `test_b35f1_failure.py` 修正到绿（产品侧失败隔离为 B21F1 既有 + T015 fan-out 路径同款隔离（映射 T014 的失败走 `MappingResult(skip_reason)` 不抛出）——若红 ⇒ 判定属 T014/T015 缺陷并对应修复，MUST NOT 弱化断言）⇒ FR-005 · SC-004

**Checkpoint**: US3 独立可验收（A4 + SC-004）。

---

## Phase 6: User Story 4 - 第三方开发者接自己的后端（Priority: P2）

**Goal**: 第四方通用剖面兼容例 ≥ 1 + 三示例生产级升级（fan-out 场景）+ 对接文档（5+1 键清单 / 第四方口径 / as-of）。

**Independent Test**: 第四方剖面实收断言通过 + 三示例 `--help` 退出码 0 且文案含端点形态 / fan-out 说明（quickstart §8）。

### Tests for User Story 4（先写）

- [X] T022 [P] [US4] 在 `tests/observability/test_b35f1_receiver.py` 追加第四方剖面例（T013 文件内 · 串行）：纯 OTLP 标准基线断言 ≥ 1 例（有效 trace/span id · 父上下文一致 · KV 值类型合规 + 5+1 键可见 · `receiver-stub-contract.md` §4 第四方行）；确认红（若 T013 已覆盖第四方剖面 ⇒ 本任务核对并补独立例）⇒ FR-004 · SC-003

### Implementation for User Story 4

- [X] T023 [P] [US4] 升级 `harness/examples/B21F1/phoenix.py`（契约 `backend-integration-contract.md` §2）：图 += fan-out 场景（1 生产者 → N 个 `Send` → 目标节点 · 用户在后端可见 5+1 键）+ `--help` 文案含端点形态（gRPC `host:port` · `insecure=True` 本地明文）+ 退出码语义化 + 导出计数 / fan-out span 摘要打印；**不变项**：CLI 读端点 · 不读 env · 无默认端点 · 既有最小场景保留 ⇒ FR-004
- [X] T024 [P] [US4] 升级 `harness/examples/B21F1/openlit.py`：同 T023（OTLP/HTTP `4318` · HTTP exporter 惰性导入 + 缺包安装提示 + 非零退出**保留**）⇒ FR-004
- [X] T025 [P] [US4] 升级 `harness/examples/B21F1/langfuse.py`：同 T023（OTLP/HTTP + Basic auth 保留 · `--help` 注明「仅 OTLP/HTTP · 不支持 gRPC」· as-of 2026-12-11）⇒ FR-004
- [X] T026 [US4] 升级 `harness/examples/B21F1/README.md`（**增量节** · 拆分而不删 · 既有节逐字保留）：① fan-out 5+1 键字段清单（键名 / 必需性 / 值类型 / JSON 字符串口径 · 与 `fanout-otlp-mapping-contract.md` §2 同源）；② 第四方通用口径（任何 OTel 兼容后端 = 标准 OTLP · 属性键冻结清单 = B18F1 `gen_ai.*` + `freegraph.fanout.*` 5+1）；③ 三后端摄取剖面摘要（时间戳完整 / root span / 标量属性）；④ as-of 更新与重核条款（2026-11-24 + 2026-12-11）；⑤ Langfuse 特别说明（仅 HTTP · 无 span-event 摄取面 ⇒ 载体 = 专用 fan-out span 的原因）；⑥ 已知失效风险沿用 B21F1 X-1…X-6 + 增量行 ⇒ FR-004 · FR-008
- [X] T027 [P] [US4] 兼容更新 `tests/observability/test_b21f1_examples.py`（B-10）：既有断言原文保留 + 新增 fan-out 场景断言（三示例含 `Send` / fan-out 图构造）+ `--help` 文案断言更新 ⇒ FR-004 · SC-006
- [X] T028 [US4] Q4 真实后端冒烟（默认口径 = **可选人工证据** · 不入 CI）：若做——本地起任一后端 → 跑对应示例 → 端点 / 次数 / 零出站归因记入 `harness/verification/B35F1/manual-verification.md` §3；若不做——§5 写明原因 + 替代证据（stub 剖面转录 · B21F1 X-4 先例）⇒ FR-004 · SC-003

**Checkpoint**: US4 独立可验收（A3 的示例 / 文档段 + SC-003）。

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: 门禁 / 差分 / 一键验收 / 人工记录 / 治理追认 / 销账 / 全量回归

- [X] T029 [P] 在 `tests/contracts/test_b35f1_gates.py` 写门禁测试：① 依赖零变化（`pyproject.toml` `dependencies == []` + `[otlp]` 声明常量比对 · B21F1 19 名白名单不动）；② `THIRD_PARTY_NOTICES` 不变；③ 本 feature 新增/修改源码无 `environ` / `getenv`（AST）；④ `_otlp_fanout.py` 无 `socket` / `requests`；⑤ 无自研编码（AST：`SerializeToString` 不出现 · `google.protobuf` 零 import —— B21F1 `test_no_schema_or_wire_format_leakage` 同款扩面）；⑥ `import freegraph` / `import freegraph.observability` 不加载 OTel / grpc（子进程）⇒ FR-007 · SC-006
- [X] T030 [P] 在 `tests/differential/test_b35f1_otlp_parity.py` 写差分 D-3501…D-3508（判词逐字按 `contracts/upstream-parity.md` §2 · 复用 `_b35f1_receiver.py` 基础设施 · **上游缺席即 skip**（B5F2 纪律）· 本 feature 不新增上游行为断言——DIFF 行仅 freegraph 侧可执行断言 + 能力说明注释）⇒ SC-007 · 原则 XI
- [X] T031 创建 `harness/verification/B35F1/acceptance.py`（B21F1 `acceptance.py` 模式：`check(condition, label)` + `run(name, fn)` + `main()` 汇总 + **内联** Servicer（`B21F1/acceptance.py:222-261` 先例））：A1 stub 实跑（gRPC + 进程内）/ A2 span 正确性五项 / A3 三后端剖面各 ≥ 1 + 第四方 ≥ 1 / A4 失败隔离四形态 / A5 GAP-5（5 键可见率 100% + `producer_node` 省略 + **链路通**：JSONL/查询 `fanout` 原样）/ A6 零出站 + 冻结面负向守卫抽验；输出 `B35F1 acceptance: PASS · checks = N, failures = 0` ⇒ FR-008 · SC-007 · A1–A6
- [X] T032 写就 `harness/verification/B35F1/manual-verification.md` 五段式（B21F1 结构）：§1 验证环境（T001 基线 + 版本钉住）/ §2 验证步骤（quickstart §0–§10 命令）/ §3 实际输出（**fake 轮 stub 实跑转录**：gRPC 实收 span 摘要 + 剖面结果 + 失败隔离四形态 + 示例 `--help`）/ §4 结论（A1–A6 判定 + **治理追认清单 A-1…A-5 签署**（确认人 + 日期 · 合入前 MUST 完成 · 任何一条未签署 ⇒ STOP）+ Q4 冒烟记录（T028 结果））/ §5 遗留问题（as-of 漂移观察项 / B25F1 复验承接项）⇒ FR-008 · 原则 V · R-4
- [X] T033 [P] 创建 `tests/runtime/test_b35f1_manual_record_guard.py`（⚠️ **MUST 在 T032/T034 记录写就后**才加入 · B-16 教训）：守卫 manual-verification 五段齐备 + 追认签署在位 + COMPAT 销账注记存在 + README 记录行存在；MUST NOT 为转绿弱化断言 ⇒ FR-008 · SC-007
- [X] T034 更新文档与销账（B-12 · 拆分而不删 · 既有行逐字保留）：`harness/verification/README.md` 追加 B35F1 行（基线 / 验收结果 / 偏离沿用说明）+ `COMPAT.md`（§2 B35F1 行销账注记 + §4.1 串行步 15 销账注记 + §1 B18F1–B21F1 行「见 B35F1」的已交付注记 · 均**拆分而不删**）+ `harness/features/README.md`（B35F1 交付注记 · 如需）⇒ FR-008
- [X] T035 [P] 更新 `tests/runtime/test_acceptance_script.py`（B-11 · 只增）：追加 B35F1 一键验收守卫（acceptance.py 存在 / 可跑 / PASS 转录）；既有用例保留 ⇒ SC-007
- [X] T036 三后端 as-of 重核（原则 XI「永远跟踪」· FR-004 文档定稿前）：重核 Langfuse / Phoenix / OpenLIT 公开文档（端点形态 / 协议 / 认证 / 摄取要求）⇒ 无漂移则维持 as-of 注记；漂移 ⇒ 更新 `harness/examples/B21F1/README.md` as-of + 风险表增行（拆分而不删）+ manual-verification §5 登记 ⇒ FR-004
- [X] T037 全量回归 + 门禁复跑（**B-13 硬约束**）：`.venv/bin/python -m pytest -q --tb=no` ⇒ passed ≥ 3233 · skipped ≤ 9 · 无新增失败（MUST NOT 靠修改既有测试「修复」）；`for g in harness/scripts/gates/gate_G*.py` 全量复跑零 FAIL（G21–G30 · 重点 G23 / G26 / G27 / G28）；按 `quickstart.md` §0–§10 全验证一遍并转录 ⇒ SC-007

**Checkpoint**: 全部故事完成 + 验收 / 追认 / 销账 / 回归闭合。

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup（Phase 1）**: 无依赖——立即开始（T002 / T003 可并行）
- **Foundational（Phase 2）**: 依赖 Setup（T009 依赖 T003 骨架）；**阻塞 US1**（A5 链路通前置）
- **US1（Phase 3）**: 依赖 Foundational（T004–T010）
- **US2（Phase 4）**: **不依赖 US1**（不变量复验 · 可与 US1 并行——测试只依赖既有代码 + fan-out 图构造（B11F1 已交付））
- **US3（Phase 5）**: 依赖 US1（T011 基础设施 + T014/T015 映射与接线——fan-out 门控断言需要）
- **US4（Phase 6）**: 依赖 US1（剖面 / fan-out 场景需要 T011 + T014/T015；T022 与 T013 同文件串行）
- **Polish（Phase 7）**: 依赖全部故事；T033 依赖 T032/T034（记录写就后）

### User Story Dependencies

- **US1（P1）**: Foundational 后即可——MVP 主体（A1/A2/A5 + SC-000/001/002）
- **US2（P1）**: 可与 US1 并行（独立不变量）
- **US3（P2）**: US1 后（复用 stub 基础设施 + fan-out 导出路径）
- **US4（P2）**: US1 后（复用剖面 + fan-out 示例场景）

### Within Each User Story

- 测试 MUST 先写并**确认红**，再实现（TDD · spec §9）
- 基础设施（`_b35f1_receiver.py`）先于依赖它的测试
- 实现顺序：映射纯函数（T014）→ exporter 接线（T015）→ 断言更新（T016）→ 实跑转绿（T017）
- 故事完成后再进下一优先级；每个 Checkpoint 可独立停下验收

### Parallel Opportunities

- Setup：T002 ∥ T003
- Foundational：T008 ∥ T009（不同文件）；T006 ∥ T007（不同文件）
- US1：T011 ∥ T012 ∥ T013（三个新测试文件）；T014 ∥ T013（不同文件 · 实现与测试并行）
- US4：T023 ∥ T024 ∥ T025（三个示例文件）∥ T022
- Polish：T029 ∥ T030；T033 ∥ T035（记录写就后）
- 跨故事：US2 与 US1 可双人并行

---

## Parallel Example: User Story 1

```bash
# 测试先行（三个新文件可同批写 · 均确认红）：
Task: "共享 stub 基础设施 tests/observability/_b35f1_receiver.py"
Task: "映射失败测试 tests/observability/test_b35f1_fanout_mapping.py"
Task: "实跑失败测试 tests/observability/test_b35f1_receiver.py"

# 实现（串行——同文件链）：
_otlp_fanout.py（T014）→ _otlp_exporter.py（T015）→ 断言更新（T016）→ 转绿核对（T017）
```

---

## Implementation Strategy

### MVP First（User Story 1 Only）

1. Setup（T001–T003）→ Foundational（T004–T010 · FR-000 链路通）
2. US1（T011–T017）
3. **STOP and VALIDATE**：`test_b35f1_record_link.py` + `test_b35f1_fanout_mapping.py` +
   `test_b35f1_receiver.py` 全绿 = A1/A2/A5 + SC-000/001/002 达成（定义②收口的核心判据）

### Incremental Delivery

1. Setup + Foundational → 链路通（SC-000）
2. + US1 → GAP-5 映射 + stub 实跑（MVP）
3. + US2 → 零出站复验（可与 US1 并行）
4. + US3 → 失败隔离四形态
5. + US4 → 示例 / 文档 / 第四方剖面
6. Polish → 验收 / 追认 / 销账 / 回归（B25F1 可复验）

### Parallel Team Strategy

- 双人：A 走 US1→US3（stub + 映射 + 隔离链）；B 走 US2→US4（不变量 + 示例文档）——Foundational 后汇合
- 追认清单 A-1…A-5（T032）为**合入闸门**：任何一条未签署 ⇒ STOP

---

## Notes

- [P] = 不同文件 + 无未完成依赖；[Story] 仅故事阶段任务
- **署名头**（宪法原则 X）：所有新增 `.py` 文件（含 `tests/` / `harness/` 脚本）MUST 带署名头 `# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph`（有 shebang 的脚本放 shebang 之后 · 模块 docstring 仍为首个语句）——T011 / T031 / T033 等未逐条注明的任务同样适用
- 同一文件多处修改 MUST 串行（`_otlp_exporter.py` 的 T015 是唯一大改；`test_b35f1_receiver.py` 的 T013/T022 串行）
- 每个任务完成即提交（或逻辑组提交）；任何 Checkpoint 可独立停下验收
- **MUST NOT**：削减判据换行数 / 弱化既有断言 / 改 `test_b11f1_export_integration.py` 迁就实现 /
  新增依赖声明 / 新增公开符号 / 触碰 L1–L4 / 读 env / 默认端点 / 内置开源软件
- 本清单由 `/speckit.tasks` 生成；实现由 `/speckit.implement` 执行
