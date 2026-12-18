# 场景指南 · 可视化工作流 IDE 开发

> 基于 freegraph 的数据面与钩子开发自己的交互式调试 IDE / 工作流编辑器。
> freegraph **不实现 IDE 前端本体**，而是留下可调用的接口、数据格式与事件流。
> 对应证明脚本：[`17_visualization.py`](../../harness/demo/features/17_visualization.py)、
> [`04_streaming.py`](../../harness/demo/features/04_streaming.py)、
> [`06_time_travel.py`](../../harness/demo/features/06_time_travel.py)、
> [`16_observability.py`](../../harness/demo/features/16_observability.py)、
> [`18_json_exchange.py`](../../harness/demo/features/18_json_exchange.py)。

## 1. IDE 需要的四大数据面

| IDE 视图 | freegraph 提供 | 文档 |
|---|---|---|
| **画布（图结构）** | `get_graph()` → `Graph` / `Node` / `Edge`；`draw_mermaid()` / `draw_mermaid_png()`；交换 JSON | [schemas/graph-exchange.md](../schemas/graph-exchange.md) |
| **实时运行态（事件流）** | `stream()` 7 mode + v2 信封；`stream_events()` v3 投影；`custom` writer | [schemas/event-stream.md](../schemas/event-stream.md) |
| **时间轴 / 调试器（状态历史）** | `get_state` / `get_state_history` / `update_state` / `bulk_update_state` / `interrupt` + `Command(resume=)` | [schemas/state-and-history.md](../schemas/state-and-history.md) |
| **排障 / 追踪（trace）** | `FileTraceStore` / `SqliteTraceStore` + `TraceQuery`；`Span`；`OtlpExporter` | [schemas/trace.md](../schemas/trace.md) |

这些数据面的输出都是**纯数据**（dict / 数据类 / JSON 序列化友好）——IDE 可以直接
消费，不需要读 freegraph 内部状态。

## 2. 画布：图结构

```python
graph = app.get_graph()                     # Graph(nodes=(...), edges=(...))
for node in graph.nodes:
    print(node.id, node.name, dict(node.metadata))   # 含 defer / __interrupt 标记
for edge in graph.edges:
    print(edge.source, edge.target, edge.data, edge.conditional)

mermaid = graph.draw_mermaid()              # 文本：可贴 mermaid.live 或自己渲染
png = graph.draw_mermaid_png()              # 本地真实 PNG 字节（零出站）
flat = app.get_graph(xray=True)             # 子图展开为 child:node（带簇信息）
```

- 节点 `metadata` 可承载编辑器需要的展示信息（label / owner / 描述 / `defer` 标记）；
  标量 / 列表值会渲染进 mermaid 标签；
- 交换 JSON（`format: "freegraph.graph-exchange"`, `version: 1`）可作为画布的
  保存 / 加载格式；反向构建示例见 [18_json_exchange.md](../features/18_json_exchange.md)。

## 3. 实时运行态：事件流

```python
for event in app.stream(input_state, cfg, stream_mode=["updates", "tasks", "custom"], version="v2"):
    # v2 信封: {"type": <mode>, "ns": (namespace,), "data": ..., "run_id": ..., "thread_id": ...}
    forward_to_ide(event)
```

- 7 种 mode：`values` / `updates` / `checkpoints` / `tasks` / `debug` / `messages` / `custom`；
- `ns` 字段标识命名空间（子图事件带 `child:...` 前缀）；
- `subgraphs=True` 产出 `(ns, event)` 二元组；
- 节点内 `get_stream_writer()` 推送 `custom` 事件（自定义进度 / 日志 / token）；
- 想要「运行结束即回放」：消费 `stream_events()` 的 `GraphRunStream`（`.output` /
  `.values` / `.interrupted`）；或直接读 trace 存储（下节）。

**第三方平台对接**：需要 Langfuse / Phoenix / OpenLIT 时用 OTLP 导出，不要把 IDE
的 SSE / WebSocket 协议塞进 freegraph（核心零出站、零服务器）。

## 4. 调试器：状态历史与时间旅行

```python
history = list(app.get_state_history(cfg))       # 倒序 StateSnapshot 列表
snap = app.get_state(cfg)                        # 最新快照（或 None）
# 每个快照：values / next / config / metadata / created_at / parent_config / tasks / interrupts

# 从任意一步重放：
result = app.invoke(None, history[2].config)

# 修改历史状态并分叉：
fork_cfg = app.update_state(history[2].config, {"field": "edited"}, as_node="some_node")
forked = app.invoke(None, fork_cfg)

# 批量顺序更新（多个虚拟 superstep）：
from freegraph.contracts import StateUpdate
fork2 = app.bulk_update_state(history[2].config, [[StateUpdate(values={...}, as_node="n")]])
```

- `snap.tasks`（`PregelTask` 列表）给出待执行任务与 `interrupts` / `error` / `result`；
- `snap.interrupts` 给出挂起的 `Interrupt(value, id)`——IDE 展示审批表单后调用
  `app.invoke(Command(resume=value_or_map), cfg)` 恢复；
- 并发分支可各自产生中断；`Command(resume={id1: v1, id2: v2})` 定向恢复。

JSON 序列化约定见 [schemas/state-and-history.md](../schemas/state-and-history.md)。

## 5. 追踪面板：trace / span 查询

```python
from freegraph.contracts import TraceQuery
from freegraph.observability import FileTraceStore, SqliteTraceStore

store = FileTraceStore("/path/to/traces")           # 或 SqliteTraceStore(database="...")
app = builder.compile(tracer=store)

rows = store.query()                                 # 全部行
rows = store.query(TraceQuery(node="triage"))        # 按节点 / thread_id / run_id / 时间过滤
```

- 行 `kind` = `"trace_record"`（14 字段：输入 / 输出状态 / 错误 / `fanout` 描述符 / 触发器 / …）
  或 `"span"`（11 字段：`id` / `name` / `attributes` / `parent` / `start_time` / …）；
- 模型 / 工具子 span：节点内用 `invoke_model` / `invoke_tool` 包裹调用，
  `attributes` 写入 OTel GenAI semconv 属性（`gen_ai.operation.name` 等）；
- 外部平台对接走 `OtlpExporter`（可选 `[otlp]` extra）。

字段明细见 [schemas/trace.md](../schemas/trace.md)。

## 6. 典型 IDE 流程（参考时序）

1. **打开流程**：读入交换 JSON → 画布渲染（可调 `draw_mermaid()`）；函数注册表由 IDE
   后端提供；
2. **开始运行**：后端 `compile()` + `ainvoke`（或 `stream`）→ 把 v2 事件转发给前端；
3. **暂停 / 审批**：快照 `interrupts` → 前端弹窗 → `Command(resume=...)`；
4. **改状态重跑**：`update_state` / `bulk_update_state` → 新 config → 续跑 / 分叉；
5. **回放审计**：`get_state_history` 时间轴 + `TraceQuery` 面板；
6. **导出**：mermaid / PNG / OTLP 到外部平台。

## 7. 边界（不要指望 freegraph 做）

- 没有内置 HTTP / SSE 服务器、没有账号体系、没有任何出站网络调用；
- 没有前端 / 画布代码；Exchange JSON 的导出 / 重建函数是**示例级**（`18_json_exchange.py`），
  不是核心 API——请在你的 IDE 代码里实现或复制；
- `stream(mode="tasks")` 不内联 fan-out 描述符：要重建 fan-out 5 键，用
  `FileTraceStore` 的 `trace_record.fanout` + `tasks` 流的 `PregelTask.path` 关联公式
  （见 [schemas/event-stream.md](../schemas/event-stream.md) 与 `09_fanout.py`）。
