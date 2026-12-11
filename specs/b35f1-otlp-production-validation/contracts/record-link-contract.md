# Contract: fan-out 数据链路 L5 补齐（FR-000）

**Feature**: B35F1 · **Date**: 2026-12-11 · **Spec**: [../spec.md](../spec.md)

> 本契约锁定 `TraceRecord.fanout`（13→14）链路补齐的**文件级改动、字段口径、输出口径与验收映射**。
> 契约来源：B19F1 spec 2026-12-04 delta · B11F1 T104 / I-EXPORT-1…6 · B20F1 spec :270 · B20F2 spec :21-22。
> 本 feature **只实现已登记契约**（Q1=A 拍板 · 2026-12-11），不再议字段口径。

---

## 1. 改动清单（仅 L5 三文件 · 其余零改动）

| 文件 | 改动 | 口径 |
|---|---|---|
| `src/freegraph/observability/_record.py` | `TraceRecord` += 字段 `fanout: Mapping[str, Any] \| None = None`；`to_jsonable()` 返回 dict += `"fanout": self.fanout` | 字段位置**在既有 13 字段之后**（`test_b11f1_export_integration.py:40-49` 断言）；**原样输出**（不再投影 · L2 已保证 JSON-safe）；`json_safe` 不作用于 `fanout` |
| `src/freegraph/observability/_producer.py` | `on_trace_record` 构造 `TraceRecord` 时 += `fanout=payload["fanout"]` | payload 键**恒在**（`_span_hook.py:82,100` · 标准任务 = `None`）；用 `payload["fanout"]` 直接下标（与既有 13 键同款 · 不用 `.get`——键恒在是 L2 契约） |
| `src/freegraph/observability/_query.py` | `RECORD_FIELDS` += `"fanout"`（置于 `"error"` 之后） | B20F2 spec「查询结果元素 MUST 原样包含 fanout · 按 14 重读」的兑现；未知额外字段丢弃规则不变（`fanout` 从此是**已知**字段） |

**零改动**：`_file_store.py` / `_sqlite_store.py` / `_payloads.py`（`record_to_dict` = `{"kind": …, **to_jsonable()}` 直通）· SQLite schema（`payload` TEXT 列）· L2 runtime · L1 contracts · `__init__.py`。

## 2. 字段与不变量（冻结 · 逐字沿用 B11F1 §C.1）

- 类型：`Mapping[str, Any] | None`；缺省 `None`；标准触发任务 = `None`（I-EXPORT-1）。
- 描述符 6 键：5 必需（`producer_task_id` / `target` / `send_index` / `timeout` / `arg`）+ 可选 `producer_node`。
- I-EXPORT-2（`timeout` 键恒在）/ I-EXPORT-3（三键恒在）/ I-EXPORT-4（`task_id` 关联公式）/ I-EXPORT-5（既有 13 字段名不改不丢）/ I-EXPORT-6（`input_state` 与 `arg` 同投影 · L2 实现）。
- fan-out `input_state`：L2 已 `_project_arg` 投影（`_span_hook.py:95-97`）；L5 既有 `json_safe` 兜底不变。

## 3. 数据流接通点（时序证据见 research E-3/E-4/E-5）

```text
L2 build_trace_payload（payload["fanout"] 恒在）
  → SpanProducer.on_trace_record(payload)
      → TraceRecord(…13 字段…, fanout=payload["fanout"])   # 本契约
      → 接收端分发（鸭子 · 既有）：
          ├─ FileTraceStore / SqliteTraceStore → to_jsonable() 原样含 fanout（既有 sink 零改动）
          └─ OtlpExporter.on_trace_record(record)           # B35F1 新增（见 fanout-otlp-mapping-contract）
  → 查询侧：normalize_row/finalize 按 RECORD_FIELDS 投影 → 元素含 fanout（本契约）
```

## 4. 验收映射

| 判据 | 断言落点 |
|---|---|
| SC-000「JSONL / 查询结果 `fanout` 原样 · 可见率 100% · 字段数 14」 | `tests/runtime/test_b11f1_export_integration.py` ×3（**既有 skip 测试 · 落地转绿 · 零改动**）+ `tests/observability/test_b35f1_record_link.py`（新增：producer 读取 / JSONL 行 / SQLite 行 / 查询结果 / 标准任务 `None` / fan-out 描述符原样） |
| A5 前置（链路通） | 同上 + `harness/verification/B35F1/acceptance.py` A5 检查项 |
| B-1（`test_b21f1_contracts.py:98` 13→14） | 更新（非放宽）· 追认落 manual-verification |
| B-4 / B-5（B20F1/B20F2 测试 `RECORD_FIELDS` 常量） | 只增 `"fanout"` · 追认落 manual-verification |

## 5. 治理

- **归属**：原登记「代码实现与 B19F1 测试归 B19F1 后续任务」（B11F1 T104）；B19F1 已收官未排期 ⇒ **Q1=A 拍板本 feature 承接**（spec Clarifications · 2026-12-11）。归属变更 + 追认文字落 `harness/verification/B35F1/manual-verification.md`。
- **性质**：已登记契约增量的实现（契约面本就是 14 字段）——**不构成破冻结面**（spec「破冻结面回溯修订清单」）。
