# 特性 16 · 可观测性（trace / span / 本地存储与查询 / 模型工具 span / OTLP）

> **证明脚本**：[`harness/demo/features/16_observability.py`](../../harness/demo/features/16_observability.py)
> → 报告 `out/16-observability.html` · **特性表** #16 · [总览](../OverView.md) / [快速上手](../QuickStart.md)
> · JSON schema：[`docs/schemas/trace.md`](../schemas/trace.md)

## 能做什么

- **本地 trace 存储**（无需账号）：`compile(tracer=FileTraceStore(dir))` 或
  `SqliteTraceStore(database=...)`，记录每步 `TraceRecord` 与 `Span`；
- `store.query(TraceQuery(...))` 按 `run_id` / `thread_id` / `node` / 时间过滤；
- `invoke_model(obj, input)` / `invoke_tool(obj, args, call_id=...)` 在节点内产生符合
  OTel GenAI semconv 的模型 / 工具子 span；
- **OTLP 导出**（可选 `[otlp]` extra）：`OtlpExporter` 把 span 发到第三方平台
  （Langfuse / Phoenix / OpenLIT），默认关闭、无默认端点、失败不阻断执行；
- `TracePolicy` + `omit_payload` 可裁剪敏感载荷（见特性 12）。

## 最小示例

```python
import tempfile
from typing import TypedDict
from freegraph.contracts import TraceQuery
from freegraph.graph import END, START, StateGraph
from freegraph.observability import FileTraceStore

class S(TypedDict):
    n: int

def plan(state: S) -> dict:
    return {"n": state["n"] + 1}

def model_call(state: S) -> dict:
    from freegraph.observability import invoke_model
    invoke_model(FakeModel(), {"q": state["n"]})      # 生成 chat 子 span
    return {"n": state["n"] + 1}

b = StateGraph(S)
b.add_node("plan", plan)
b.add_node("model_call", model_call)
b.add_edge(START, "plan")
b.add_edge("plan", "model_call")
b.add_edge("model_call", END)

with tempfile.TemporaryDirectory() as d:
    store = FileTraceStore(d)
    app = b.compile(tracer=store)
    app.invoke({"n": 10})
    rows = store.query()                              # TraceRecord + Span 行（dict）
    only_call = store.query(TraceQuery(node="model_call"))
```

`FakeModel` 只需有可调用的 `.invoke`（可选 `.model_name` / `.model` 属性用于 span 命名）。
工具对象形状：`name: str` + `description` + callable `.invoke`。

## 记录形态

本地存储 `query()` 返回的行用 `kind` 判别（完整字段见 [trace.md](../schemas/trace.md)）：

| kind | 关键字段 |
|---|---|
| `"trace_record"` | `span_id` / `task_id` / `run_id` / `thread_id` / `checkpoint_id` / `node` / `superstep` / `triggers` / `concurrency_group` / `barrier_groups` / `input_state` / `output_state` / `error` / `fanout` |
| `"span"` | `id` / `name` / `attributes` / `parent` / `start_time` / `end_time` / `context` / `thread_id` / `run_id` / `node` / `checkpoint_id` |

模型 span 属性：`gen_ai.operation.name`（`chat`）· `gen_ai.request.model`；
工具 span 属性：`gen_ai.operation.name`（`execute_tool`）· `gen_ai.tool.name` ·
`gen_ai.tool.call.id`。

## OTLP 导出（`pip install "freegraph[otlp]"`）

```python
from freegraph.observability import OtlpExporter

# ① gRPC 端点模式（本地明文示例）
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
app = b.compile(tracer=exporter)

# ② 官方 exporter 包装模式
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` 只接受 `host:port`（`insecure=False` 默认 TLS）；`headers` / `timeout` 仅端点模式；
- fan-out 生成专用 fan-out span，属性 `freegraph.fanout.*`（5 必需键 + 可选 `producer_node`）；
- 三个后端示例（**无默认推荐**）：`harness/examples/B21F1/`（OpenLIT / Langfuse / Phoenix）；
- 无外部 trace 平台时用本地存储即可（零出站）。

## 注意事项

- freegraph **自身不发起**出站连接；OTLP 导出只发生在你显式传 `OtlpExporter` 时；
- 导出失败不阻断图执行（隔离）；
- `FileTraceStore` 目录内是 JSONL 文件；`SqliteTraceStore` 是单个 SQLite 文件，两者
  `query()` 同签名；
- 节点外调用 `invoke_model` / `invoke_tool` 等价于直接调用（无 span）；
- `TracePolicy` 的 `process_inputs` / `process_outputs` 是明文变换（非脱敏工具），
  要丢弃载荷用 `omit_payload`。

## 相关

- [特性 12 节点策略](12_node_policies.md)（`TracePolicy`） ·
  [特性 04 流式输出](04_streaming.md) · [工作流 IDE 指南](../guides/workflow-ide.md) ·
  README 的「可观测属性」与「OTLP 导出」节
