# Phase 1 Data Model: B35F1 · OTLP 生产验证与第三方对接

**Date**: 2026-12-11 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

> 本文件定义本 feature 涉及的全部数据实体、字段、不变量与状态转换。冻结面（B11F1 §C / B18F1 / B21F1）逐字沿用；**新增**实体只有 fan-out span（OTLP 数据形态）与 stub 组件（测试侧）。

---

## 1. `TraceRecord`（L5 · B19F1 载体 · 本 feature 落地 13→14）

> 契约来源：B19F1 spec 2026-12-04 delta + B11F1 I-EXPORT-5 + B11F1 T104。字段位置 / 缺省 / 输出口径**全部冻结**，本 feature 只做实现（Q1=A）。

| # | 字段 | 类型 | 缺省 | 来源 / 说明 |
|---|---|---|---|---|
| 1 | `span_id` | `str` | — | 节点 span `id`（L2 `build_trace_payload` · `start.id`） |
| 2 | `task_id` | `str` | — | 标准任务 = 节点名；fan-out 任务 = `f"{node}:{TaskId}"`（I-EXPORT-4） |
| 3 | `run_id` | `str` | — | 节点 span 继承 |
| 4 | `thread_id` | `str \| None` | — | 同上 |
| 5 | `checkpoint_id` | `str \| None` | — | 同上 |
| 6 | `node` | `str` | — | 目标节点名 |
| 7 | `superstep` | `int` | — | 轮次 |
| 8 | `triggers` | `tuple[tuple[Any, ...], ...]` | — | 触发器元组 |
| 9 | `concurrency_group` | `tuple[str, ...]` | — | 并发组 |
| 10 | `barrier_groups` | `tuple[tuple[str, ...], ...]` | — | 屏障组 |
| 11 | `input_state` | `Any` | — | 标准任务 = 原样（既有行为不变）；**fan-out 任务 = `arg` 的投影值**（I-EXPORT-6 · L2 已 `_project_arg` · L5 `json_safe` 既有兜底） |
| 12 | `output_state` | `Any` | — | 同上 |
| 13 | `error` | `BaseException \| None` | — | 节点异常 |
| **14** | **`fanout`** | **`Mapping[str, Any] \| None`** | **`None`** | **本 feature 落地**：fan-out 任务 = 规范描述符（§2）；标准任务 = `None`（I-EXPORT-1）。**位置在既有 13 字段之后**（E-2 预写测试断言）；`to_jsonable()` **原样输出**（不再投影 · L2 已保证 JSON-safe） |

**不变量**（B11F1 §C.1 · 全部沿用）：

- **I-EXPORT-1**：每个 fan-out 任务恰有 1 条描述符；标准触发任务 `fanout is None`。
- **I-EXPORT-2**：描述符 `timeout` 键恒在（`null` = 未提供）。
- **I-EXPORT-3**：`target` / `send_index` / `producer_task_id` 恒在且与调度内部一致。
- **I-EXPORT-4**：关联公式——标准任务 `task_id == PregelTask.name == path[0]`；fan-out 任务 `task_id == f"{PregelTask.name}:{PregelTask.path[-1]}"`。
- **I-EXPORT-5**：描述符只增；既有 13 字段名不改名、不丢弃（14 = 13 + `fanout`）。
- **I-EXPORT-6**：fan-out 任务 `input_state` 与描述符 `arg` 同一投影（L2 实现 · L5 原样消费）。

**数据流**（本 feature 接通后）：

```text
L2 superstep._bind
  ├─ build_trace_payload(meta, …)          # payload["fanout"] 恒在（_span_hook.py:100）
  ├─ SpanProducer.on_trace_record(payload) # _producer.py 读 payload["fanout"]（本 feature 增量）
  │    └─ TraceRecord(…13 字段…, fanout=…)  # _record.py（本 feature 增量）
  ├─ 接收端 on_trace_record(record)         # 鸭子分发（既有 · _producer.py:229-238）
  │    ├─ FileTraceStore / SqliteTraceStore  # 既有 sink：to_jsonable() 原样含 fanout（B20F1/B20F2）
  │    └─ OtlpExporter                      # 本 feature 新增：fanout 非 None ⇒ 缓冲（D-06）
  └─ end_node_span(tracer, start)           # 恒在 record 之后（E-3）
       └─ OtlpExporter.on_span_end(span)    # 本 feature 扩展：join 缓冲 ⇒ fan-out span 导出（D-06）
```

**查询侧**：`_query.RECORD_FIELDS` += `"fanout"`（E-7 断点修复）⇒ `FileTraceStore.query()` / `SqliteTraceStore.query()` 的 `kind="trace_record"` 元素原样含 `fanout`（B20F2 spec「按 14 重读」兑现）。SQLite `payload` TEXT 列直通 · **无 schema 变更**（E-8）。

---

## 2. fan-out 规范描述符（B11F1 §C.1 冻结 · L2 产出 · 本 feature 只消费）

| 键 | 类型 | 必填 | OTLP 映射（§3） |
|---|---|---|---|
| `producer_task_id` | `str` | ✅ | `freegraph.fanout.producer_task_id`（str 逐字） |
| `producer_node` | `str` | 可选 | `freegraph.fanout.producer_node`（**未带 ⇒ 省略 · MUST NOT 伪造**） |
| `target` | `str` | ✅ | `freegraph.fanout.target`（str 逐字） |
| `send_index` | `int` | ✅ | `freegraph.fanout.send_index`（**int 原生** · D-05） |
| `timeout` | `object \| null` | ✅（键恒在） | `freegraph.fanout.timeout`（**JSON 字符串** · `null` ⇒ `"null"` · D-05） |
| `arg` | 任意 JSON 值 | ✅ | `freegraph.fanout.arg`（**JSON 字符串** · D-05） |

`timeout` 对象形状（冻结）：`{"run_timeout": float | null, "idle_timeout": float | null, "refresh_on": "auto" | "heartbeat"}`。`arg` 投影规则（冻结 · B11F1 §C.2）：JSON 原生值原样 / `NaN`→`"NaN"` 等 / `to_jsonable()` 优先 / `Mapping`→dict / `list`→保序 list / `set`→排序 list / 其它→`repr` / 深度 32 / 异常兜底。

---

## 3. fan-out span（本 feature 新增的 OTLP 数据形态 · 载体 = 专用 span · clarify Q3 拍板）

**一个 fan-out 任务 ⇒ 恰一个 fan-out span**（标准任务 ⇒ 零个）。

| 维度 | 值 | 依据 |
|---|---|---|
| `name` | `f"fanout {target}"` | D-04（对齐 B18F1 `chat {model}` / `execute_tool {tool}` 模式） |
| `kind` | `SpanKind.INTERNAL` | D-04（B21F1 规则：无 `gen_ai.operation.name`） |
| `status` | `Status(StatusCode.UNSET)` | D-04（冻结 5+1 键不含 error；任务失败由节点 span 承载） |
| `trace_id` | `trace_id_for(record.run_id)`（= 节点 span 的 trace_id · 同 trace 树） | D-03（复用 B21F1 helper） |
| `span_id` | `sha256("freegraph:fanout:" + task_id)[:8]`（新前缀 · 稳定唯一） | D-03 |
| `parent` | 节点 span 的 `SpanContext`（`span_id_for(record.span_id)` · `is_remote=False` · SAMPLED） | spec 拍板「父 = 该任务节点 span」 |
| `start_time` / `end_time` | **join 节点 span**（`result.readable.start_time` / `.end_time` · 纳秒） | `TraceRecord` 无时间戳字段（冻结）· D-06 |
| `resource` / `instrumentation_scope` / `TraceFlags` | 复用 B21F1 常量（`service.name=freegraph` / scope `freegraph` / SAMPLED） | D-04（零重复载体） |
| `attributes` | 5+1 键（下表） | B11F1 §C.4 冻结 |

**属性值归一表**（D-05）：

| 键 | 描述符值类型 | OTLP 属性值 | 例 |
|---|---|---|---|
| `freegraph.fanout.producer_task_id` | `str` | str 逐字 | `"fan"` / `"__start__"` |
| `freegraph.fanout.producer_node` | `str`（可选） | str 逐字；**缺 ⇒ 属性不出现** | `"fan"` |
| `freegraph.fanout.target` | `str` | str 逐字 | `"worker"` |
| `freegraph.fanout.send_index` | `int` | **int 原生** | `0` |
| `freegraph.fanout.timeout` | dict / null | `json.dumps(v, ensure_ascii=False, sort_keys=True)`；null ⇒ `"null"`；异常 ⇒ `str(v)` 兜底 | `"null"` / `'{"idle_timeout": null, "refresh_on": "auto", "run_timeout": 1.5}'` |
| `freegraph.fanout.arg` | 任意 JSON-safe 值 | 同 timeout 规则（**统一强制 JSON 字符串** · 标量也序列化） | `'{"n": 1}'` / `'"hello"'` / `"5"` |

**负向约束**（全部断言化）：

- 节点 span 本体**零改动**（属性 / 名称 / 父子不变 ⇒ B18F1 空属性口径保全）。
- 标准任务**不出现任何** `freegraph.fanout.*` 属性（任何 span 上）。
- `checkpoint_id` 类私有属性**不出现**（B21F1 锁定 · clarify 拍板）。
- fan-out span **不携带** 5+1 之外的属性（不扩冻结清单）。
- `producer_node` 缺省**不伪造**（省略率 100% · SC-002）。

---

## 4. `OtlpExporter` 内部状态（本 feature 扩展 · 公开面不变）

| 状态 | 类型 | 生命周期 | 说明 |
|---|---|---|---|
| `_pending_fanout` | `dict[str, TraceRecord]`（键 = `record.span_id`） | 实例级 · 跨 run 存活 | **新增**（D-06）。仅缓冲 `fanout is not None` 的记录；实例锁内读写；`on_span_end` pop 消费（成功 ⇒ 导出 fan-out span / 跳过或失败 ⇒ 丢弃 + WARNING） |
| `_lock` / `_export_errors` / `_last_error` / `_on_error` | 既有 | 既有 | **零改动**（B21F1 锁定）；fan-out 导出失败计入同一诊断面 |
| `_mapping` / `_transport` / `_exporter` | 既有 | 既有 | **零改动**；fan-out 导出复用同模式路径（D-07）；新增 `_fanout`（`_otlp_fanout` 模块句柄 · 构造期随 mapping 一起惰性加载 · 缺 extra 同款 `ImportError`） |

**方法面**：`on_span_start`（no-op）/ `current_span`（`None`）/ `on_span_end`（扩展 join）/ **`on_trace_record`（新增 · 具名扩展）**；构造签名 / `export_errors` / `last_error` 属性 / 无 `close()` —— **全部不变**。

**并发语义**：fan-out 任务可并发执行 ⇒ `on_trace_record` 与 `on_span_end` 可能多线程 ⇒ 缓冲操作与导出同在既有实例锁内（B21F1 单锁惯例 · D-06）。

**失败路径**：

| 情形 | 行为 |
|---|---|
| `on_trace_record` 内部异常 | try/except 兜底 + WARNING（绝不向 L2 抛出 · 双层防护：`SpanProducer` 也隔离） |
| 节点 span 映射跳过（`skip_reason` / `no_export`） | 缓冲条目丢弃 + WARNING（防孤儿 · D-06） |
| 节点 span 导出失败 | 同上（fan-out 不尝试） |
| fan-out span 映射 / 导出失败 | 四路诊断（`export_errors` +1 / `last_error` / `on_error` / WARNING）；图照常跑完；不重试 |
| 缓冲残留（异常中断） | 无害（uuid 键不再匹配）；不变量文档化（R-6） |

---

## 5. stub 组件（测试侧 · `tests/observability/_b35f1_receiver.py` + acceptance 内联副本）

### 5.1 gRPC stub server（主力 · D-08）

| 组件 | 说明 |
|---|---|
| Servicer | `trace_service_pb2_grpc.TraceServiceServicer` 子类（B21F1 模式）；`Export` 记录请求 + 按注入模式响应 |
| 故障注入模式 | `unreachable`（端口关闭 / 不启动）· `timeout`（servicer 阻塞 `threading.Event` · exporter 短 `timeout=`）· `reject_after(n)`（第 n 个请求起返错 status）· `raise_midway`（servicer raise ⇒ UNKNOWN） |
| 请求展平 helper | `requests → resource_spans → scope_spans → spans` 逐层展平（B21F1 `_all_spans` 模式） |
| 标记 | `linux_only` + `full_install`（D-13）；临时端口 `:0` |

### 5.2 进程内 stub exporter（补充 · D-08）

`RecordingSpanExporter` 模式：`.export(spans)` 记录 + 返回 `SUCCESS`（可注入 `FAILURE` / raise）；验证 `exporter=` 模式交给用户的 `ReadableSpan`（含 fan-out span）。

### 5.3 数据级断言剖面（D-09）

| 剖面 | 输入 | 断言要点 |
|---|---|---|
| Phoenix | gRPC wire 实收 | 5+1 键可见 + id 有效 + 父链可解析 + 时间戳完整 |
| Langfuse | 进程内实收 | 每 span 时间戳齐全 + root span 存在 + 标量/标量数组属性 + 5+1 键可见 |
| OpenLIT | 进程内实收 | OTLP 标准形态（时间 / 标量）+ 5+1 键可见 |
| 第四方 | 任一实收 | 纯 OTLP 标准基线（id / 父上下文 / KV 类型）+ 5+1 键可见 |

---

## 6. 状态转换（fan-out 任务的可观测生命周期）

```text
任务执行（L2 _bind）
  → 节点 span start（on_span_start · 既有）
  → 节点执行
  → record 发射（on_trace_record）
       ├─ 标准任务：fanout=None → 各 sink 记录；OtlpExporter no-op
       └─ fan-out 任务：fanout=描述符 → OtlpExporter 缓冲[_pending_fanout[span_id]]
  → 节点 span end（on_span_end · 既有导出 + 本 feature join）
       ├─ 节点导出成功 + 有缓冲 → fan-out span 构造（D-03/04/05）→ 独立导出（D-07）
       │     ├─ 成功 → 完成（stub 实收可断言）
       │     └─ 失败 → 四路诊断 · 图照常跑完
       └─ 节点跳过/失败 + 有缓冲 → 丢弃 + WARNING（防孤儿）
```

**时序保证**：record 恒先于 span end（E-3 · L2 `superstep.py:1616-1629` 无条件顺序）⇒ join 无需跨 run 状态、无竞态（锁内）。

---

## 7. 校验规则汇总（FR → 断言落点）

| 规则 | 落点 |
|---|---|
| `TraceRecord` 14 字段 · 既有 13 名不改 · 缺省 `None` · `to_jsonable` 原样 · 标准任务 `None` | `test_b11f1_export_integration.py`（转绿 · 零改动）+ `test_b35f1_record_link.py` |
| JSONL / SQLite / 查询 `fanout` 原样 | `test_b35f1_record_link.py` + `test_b20f1_format.py` / `test_b20f2_sqlite_write.py`（常量更新后绿） |
| 5+1 键冻结名 / 值归一表 / 省略纪律 | `test_b35f1_fanout_mapping.py` |
| 身份 / name / kind / status / 时间 join / 父链 | `test_b35f1_fanout_mapping.py` + `test_b35f1_receiver.py` |
| 节点 span 零改动 / 标准任务无属性 / `checkpoint_id` 不导出 | `test_b35f1_receiver.py`（负向断言） |
| 缓冲门控 / 防孤儿 / 失败隔离 | `test_b35f1_failure.py` + `test_b35f1_fanout_mapping.py` |
| 剖面各 ≥ 1 例 + 第四方 ≥ 1 | `test_b35f1_receiver.py` + `acceptance.py` A3 |
| 零出站 / 零 env / 缺席即 skip | `test_b35f1_default_off.py` + G28 |
