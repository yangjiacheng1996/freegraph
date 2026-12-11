# Contract: fan-out OTLP 映射（FR-003 · GAP-5）

**Feature**: B35F1 · **Date**: 2026-12-11 · **Spec**: [../spec.md](../spec.md)

> 本契约锁定 **fan-out 描述符 → 专用 fan-out span** 的全部映射口径：属性键冻结清单、值归一、
> 身份派生、name/kind/status、时间 join、缓冲与门控、失败隔离。载体 = 专用 fan-out span
> （clarify Q3 拍板 · Langfuse 无 span-event 摄取面）。字段名与语义冻结于 **B11F1 §C.4**，
> 本契约**只定义映射与载体**，MUST NOT 改写冻结面。

---

## 1. 模块落点与纪律

| 项 | 值 |
|---|---|
| 模块 | `src/freegraph/observability/_otlp_fanout.py`（**新增** · 纯映射 · 无 I/O） |
| 为何独立模块 | B21F1 守卫（`test_b21f1_contracts.py:159-166`）AST 禁止 `_otlp_mapping.py` 引用 `TraceRecord` / `on_trace_record` ⇒ fan-out 映射不得入该模块（research D-02 / E-9） |
| import 纪律 | 顶层 import OTel SDK（`ReadableSpan` / `SpanContext` / `SpanKind` / `Status` / `StatusCode`）⇒ **随 `OtlpExporter` 构造惰性加载**（`_import_otlp_module` 扩展 `"fanout"` 分支 · 缺 extra 同款 `ImportError` + 安装提示）；进 B19F1 / architecture 具名例外名单（只增 · D-11） |
| 复用（零重复载体） | `_otlp_mapping` 的 `trace_id_for` / `span_id_for` / `_RESOURCE` / `_SCOPE` / `_TRACE_FLAGS`（同包内部 import · 不改其 `__all__`） |
| 署名头 | 宪法原则 X：署名头 + 模块 docstring 首语句 |

## 2. 属性键冻结清单（B11F1 §C.4 · MUST NOT 改名 / 增删必需键）

| 键 | 必需 | 值归一（D-05） |
|---|---|---|
| `freegraph.fanout.producer_task_id` | ✅ | str 逐字（`"__start__"` 等哨兵逐字保留） |
| `freegraph.fanout.target` | ✅ | str 逐字 |
| `freegraph.fanout.send_index` | ✅ | **int 原生** |
| `freegraph.fanout.timeout` | ✅（键恒在） | `json.dumps(v, ensure_ascii=False, sort_keys=True)`；`None` ⇒ `"null"`；异常 ⇒ `str(v)` 兜底 |
| `freegraph.fanout.arg` | ✅ | 同上规则（**统一强制 JSON 字符串** · 标量也序列化：`"hello"` ⇒ `'"hello"'`） |
| `freegraph.fanout.producer_node` | 可选 | str 逐字；**描述符未带 ⇒ 属性 MUST 省略 · MUST NOT 伪造** |

**边界**：fan-out span 的属性面**只有**上述 5+1 键（不扩冻结清单 · 不带 error / 不带身份类私有键）；
`freegraph.*` 前缀例外**仅限 fan-out span**（B11F1 §C.4 冻结字段名）；节点 / 模型 / 工具 span
的属性面纪律（B21F1：逐键直映射 + 唯一派生 `gen_ai.conversation.id` · 无私有前缀）**不变**。

## 3. span 形态（D-03 / D-04）

| 维度 | 值 |
|---|---|
| `name` | `f"fanout {target}"` |
| `kind` | `SpanKind.INTERNAL` |
| `status` | `Status(StatusCode.UNSET)`（不映射 `record.error` —— 冻结清单不含 · 任务失败由节点 span 承载） |
| `trace_id` | `trace_id_for(record.run_id)`（与节点 span 同 trace） |
| `span_id` | `int.from_bytes(sha256(b"freegraph:fanout:" + task_id.encode("utf-8"))[:8], "big")`（本模块新 helper `fanout_span_id_for` · 新前缀防哈希域碰撞） |
| `parent` | 节点 span 的 `SpanContext`：`SpanContext(trace_id=trace_id_for(run_id), span_id=span_id_for(record.span_id), is_remote=False, TraceFlags.SAMPLED)` |
| `start_time` / `end_time` | **join 节点 span**（映射后的节点 `ReadableSpan.start_time` / `.end_time` · 纳秒直取） |
| `resource` / `instrumentation_scope` / TraceFlags | 复用 B21F1 常量 |

**映射函数形态**（plan 级 · 实现可微调签名）：

```python
def map_fanout_span(
    record_fanout: Mapping[str, Any],   # TraceRecord.fanout（非 None）
    *,
    run_id: str,
    task_id: str,
    node_span_id: str,                   # = TraceRecord.span_id
    node_readable: ReadableSpan,         # 已映射的节点 span（提供 trace/时间/父 context）
) -> MappingResult | FanoutMappingResult  # 复用/对齐 B21F1 MappingResult 口径（skip_reason / no_export 语义同款）
```

## 4. `OtlpExporter` 接线（D-06 / D-07）

### 4.1 `on_trace_record`（新增方法 · 具名扩展）

- 触发：`SpanProducer._wants_trace_records` 鸭子检测（既有扩展点 · `_producer.py:93-95`）⇒ 方法存在即自动接通，L2/L5 管道零改动。
- 行为：`record.fanout is None` ⇒ 即时 no-op；非 `None` ⇒ `self._pending_fanout[record.span_id] = record`（**实例锁内**）。
- 隔离：方法体 try/except `Exception` 兜底 + WARNING；**绝不向 L2 抛出**（`SpanProducer` 的接收端隔离是第二层）。
- **`TraceSink` 协议不动**（仍 3 方法 · `test_b21f1_contracts.py:93` 守卫不变）；扩展只在 `OtlpExporter` 实现侧。

### 4.2 `on_span_end` join（扩展既有方法）

```text
on_span_end(span):
  既有流程：map_span →（no_export ⇒ return / skip ⇒ 诊断）→ 导出节点 span
  新增流程：record = _pending_fanout.pop(span.id, None)
    ├─ record is None → 无变化（标准任务路径零开销）
    ├─ 节点 span 成功导出 → map_fanout_span(...) → 独立导出调用（D-07）
    │     失败 → 四路诊断（export_errors +1 / last_error / on_error / WARNING）· 图照常跑完 · 不重试
    └─ 节点 span 跳过 / no_export / 导出失败 → 丢弃 record + WARNING（防孤儿 · 不尝试 fan-out）
```

- **门控理由**：节点 span 未达后端时导出 fan-out span 会产生孤儿父引用（Langfuse 要求完整父链 · research E-19）。
- **独立导出**：endpoint 模式 `export_spans([fanout_readable], …)`；exporter 模式 `exporter.export([fanout_readable])`；同款失败隔离；不重试；短生命周期 channel（B21F1 既有取舍）。
- **并发**：fan-out 任务并发执行 ⇒ 缓冲与导出同在既有实例锁内（单锁惯例 · 无死锁面：锁内不做回调）。

### 4.3 缓冲不变量

- 键 = `record.span_id`（uuid · 每任务唯一）；L2 保证 record 恒先于 span end 且 `end_node_span` 无条件调用（E-3）⇒ 条目必被消费。
- 异常中断的残留条目无害（不再匹配 · 内存极小）；**不设** TTL / 上限（v1 简单性 · 文档化）。
- 实例跨 run 复用：缓冲只被同 run 的 span end 消费；无跨 run 串扰（span_id 唯一）。

## 5. 零副作用与负向约束（全部断言化）

| 约束 | 判据落点 |
|---|---|
| 未注入 `TraceSink` / 未构造 exporter ⇒ 描述符不产生额外 I/O、零行为变化（B11F1 §C.4 零副作用） | `test_b35f1_default_off.py` |
| 标准任务 ⇒ 任何 span 上不出现 `freegraph.fanout.*`；不产生 fan-out span | `test_b35f1_receiver.py` / `test_b35f1_fanout_mapping.py` |
| 节点 span 本体零改动（属性 / 名称 / 父子不变） | 同上（负向断言） |
| `producer_node` 未带 ⇒ 省略（伪造次数 0） | `test_b35f1_fanout_mapping.py`（SC-002） |
| `checkpoint_id` 类私有属性不出现（B21F1 锁定 · clarify 拍板） | `test_b35f1_receiver.py` |
| 映射 / 导出失败 MUST NOT 中断图执行（B11F1 零副作用） | `test_b35f1_failure.py` |
| `stream(mode="tasks")` 不内联描述符（B11F1 §C.4 边界） | `test_b35f1_contracts.py`（FR-007 负向守卫） |

## 6. 验收映射

| 判据 | 断言落点 |
|---|---|
| A5 / SC-002（5 必需键可见率 100% · 省略率 100%） | `test_b35f1_fanout_mapping.py` + `test_b35f1_receiver.py`（gRPC wire 实收断言）+ `acceptance.py` A5 |
| A2 / SC-001（span 正确性五项） | `test_b35f1_receiver.py` |
| D-3502 / D-3503（差分） | `tests/differential/test_b35f1_otlp_parity.py` |
