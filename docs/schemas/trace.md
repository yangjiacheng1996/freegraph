# JSON Schema · trace 与 span（trace）

> 本地 trace / span 存储（`FileTraceStore` / `SqliteTraceStore`）的记录结构与查询
> 契约；OTLP 导出属性映射。证明脚本：
> [`16_observability.py`](../../harness/demo/features/16_observability.py) ·
> 第三方后端示例：`harness/examples/B21F1/`。

## 1. 记录载体（`query()` 的返回行）

`store.query(query: TraceQuery | None = None) -> list[dict]` 返回纯 dict 行，用
`kind` 判别两类：

### 1.1 `kind == "trace_record"` —— 每步节点 TraceRecord（14 字段）

| 字段 | 类型 | 说明 |
|---|---|---|
| `span_id` | string | 该步骤 span id |
| `task_id` | string 或 null | 任务 id（fan-out：`<target>:<send_index>`） |
| `run_id` | string | 运行 id |
| `thread_id` | string 或 null | 线程 id |
| `checkpoint_id` | string 或 null | 检查点 id |
| `node` | string | 节点名 |
| `superstep` | integer | 轮次 |
| `triggers` | array | 触发通道 / 边来源 |
| `concurrency_group` | string 或 null | 并发组 |
| `barrier_groups` | array | 汇合屏障组 |
| `input_state` | object 或 null | 节点输入状态（受 `trace_policy` 影响） |
| `output_state` | object 或 null | 节点输出写入（受 `trace_policy` 影响） |
| `error` | string 或 null | 错误摘要 |
| `fanout` | object 或 null | fan-out 描述符（见 §1.2；标准任务为 `null`） |

### 1.2 `fanout` 描述符（5 必需键 + 1 可选）

| 键 | 类型 | 说明 |
|---|---|---|
| `producer_task_id` | string | 产生者任务 id |
| `producer_node` | string（可选） | 产生者节点名（缺省省略 · 不伪造） |
| `target` | string | `Send(node=...)` 目标 |
| `send_index` | integer | 该 producer 的第几个 `Send`（0 起） |
| `timeout` | object 或 null | `Send.timeout` 投影（键恒在） |
| `arg` | any | `Send(arg=...)` best-effort 投影 |

与 `stream(mode="tasks")` 的 `PregelTask` 关联：`task_id == "<target>:<send_index>"`
且 `task.name == target`、`tuple(task.path) == (target, send_index)`（见
[event-stream.md](event-stream.md) §5）。

### 1.3 `kind == "span"` —— Span（11 字段）

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | span id |
| `name` | string | 名称（节点名 / `chat <model>` / `execute_tool <tool>`） |
| `attributes` | object | 属性映射（见 §2） |
| `parent` | string 或 null | 父 span id |
| `start_time` | string | ISO-8601 开始时间 |
| `end_time` | string | ISO-8601 结束时间 |
| `context` | object | span 上下文（carrier 透传用） |
| `thread_id` | string 或 null | 线程 id |
| `run_id` | string 或 null | 运行 id |
| `node` | string 或 null | 所属节点 |
| `checkpoint_id` | string 或 null | 检查点 id |

## 2. `attributes`（OTel GenAI semconv 最小集）

| span 层级 | 属性 | 说明 |
|---|---|---|
| 节点级 | （空） | 节点身份由 `name` / `node` 字段表达 |
| 模型级（`invoke_model`） | `gen_ai.operation.name="chat"` · `gen_ai.request.model`（可读时） | span 名 `chat <model>` |
| 工具级（`invoke_tool`） | `gen_ai.operation.name="execute_tool"` · `gen_ai.tool.name`（空串也写）· `gen_ai.tool.call.id`（调用方显式提供且非空时） | span 名 `execute_tool <tool.name>` |
| 通用 | `error.type`（仅模型 / 工具失败时写） | 值为异常类名或 `_OTHER` |

`invoke_model(obj, input, *, call_id=None)` / `invoke_tool(obj, args, *, call_id=None)`
只对用户显式传入的鸭子对象（可调用 `.invoke`）产生子 span；节点外 / 无 tracer 时等价于直接调用。
`TracePolicy(process_inputs=omit_payload, ...)` 可把节点 trace_record 的输入 / 输出载荷置空。

## 3. `TraceQuery` 过滤契约

```text
TraceQuery(*, run_id=None, thread_id=None, node=None, start_time=None, end_time=None)
```

- 5 字段全可空、可任意组合（AND）；全空（或 `query=None`）= 取全部；
- `start_time` / `end_time`：ISO 时间字符串范围过滤；
- 同一签名适用于 `FileTraceStore.query` 与 `SqliteTraceStore.query`。

## 4. 存储后端

| 后端 | 构造 | 说明 |
|---|---|---|
| `FileTraceStore` | `FileTraceStore(directory, *, on_error=None)` | 目录内 JSONL 文件（本地、零依赖） |
| `SqliteTraceStore` | `SqliteTraceStore(database=...)` | 单个 SQLite 文件（同一 `query()` 签名） |

注入方式：`builder.compile(tracer=store)`。

## 5. OTLP 导出映射（`OtlpExporter` · 可选 `[otlp]` extra）

```python
from freegraph.observability import OtlpExporter
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)   # gRPC 端点模式
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
app = builder.compile(tracer=exporter)
```

- 默认关闭、无默认端点、不读环境变量、导出失败不阻断图执行；
- Span 映射为标准 OTLP span（`trace_id` / `span_id` / `parent` / `attributes` / 时间）；
- fan-out 生成**专用 fan-out span**，属性前缀 `freegraph.fanout.`：
  `producer_task_id` / `target` / `send_index` / `timeout`（JSON 文本）/
  `arg`（JSON 文本）+ 可选 `producer_node`（未带省略）；
- 三个后端示例（无默认推荐）：`harness/examples/B21F1/`（Langfuse / Phoenix / OpenLIT）。

## 6. JSON 行示例

```json
{
  "kind": "trace_record",
  "span_id": "66629401...",
  "task_id": "worker:1",
  "run_id": "59208e18385045fb98480f32f5240c3f",
  "thread_id": "trace-thread",
  "checkpoint_id": null,
  "node": "worker",
  "superstep": 2,
  "triggers": ["fan_in"],
  "concurrency_group": null,
  "barrier_groups": [],
  "input_state": {"item": 2},
  "output_state": {"log": ["worker:2"]},
  "error": null,
  "fanout": {
    "producer_task_id": "fan:1",
    "producer_node": "fan",
    "target": "worker",
    "send_index": 1,
    "timeout": null,
    "arg": {"x": 2}
  }
}
```

```json
{
  "kind": "span",
  "id": "35e7d4926e544b8eb8763b876e851575",
  "name": "chat demo-model",
  "attributes": {"gen_ai.operation.name": "chat", "gen_ai.request.model": "demo-model"},
  "parent": null,
  "start_time": "2026-12-18T07:32:11.984486+00:00",
  "end_time": "2026-12-18T07:32:11.985443+00:00",
  "context": {},
  "thread_id": null,
  "run_id": "59208e18385045fb98480f32f5240c3f",
  "node": "model_call",
  "checkpoint_id": null
}
```
