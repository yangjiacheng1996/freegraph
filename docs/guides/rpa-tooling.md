# 场景指南 · 可视化 RPA 工具开发

> 把 freegraph 当作**流程编排内核**嵌入你的 RPA / 自动化产品：可靠执行、审批、
> 重试、超时、断点续跑、回放审计、可视化运行态。对应证明脚本：
> [`harness/demo/features/12_node_policies.py`](../../harness/demo/features/12_node_policies.py)、
> [`07_hitl.py`](../../harness/demo/features/07_hitl.py)、
> [`06_time_travel.py`](../../harness/demo/features/06_time_travel.py)、
> [`18_json_exchange.py`](../../harness/demo/features/18_json_exchange.py)。

## 1. 分层定位：图框架只做「编排内核」

RPA 产品通常分几层：

```
[编辑器 UI] → [流程 JSON 定义] → [编排内核 freegraph] → [节点函数 / 工具 / 外部系统]
                                          │
                          [状态快照 / 审批 / 重试 / 事件流 / trace]
```

freegraph 负责：图执行、状态归约、条件 / 并行路由、中断与恢复、持久化、时间旅行、
可观测。**不负责**：UI 自动化库、OCR、录制器、凭据保险箱、调度器、多租户队列——
那些由你的产品实现，作为节点函数接入。

## 2. 流程定义：用交换 JSON 作为编辑器的落盘格式

`get_graph()` 的导出可序列化为**编辑器友好的可编辑 JSON**（完整 schema 见
[../schemas/graph-exchange.md](../schemas/graph-exchange.md)）：

```json
{
  "format": "freegraph.graph-exchange",
  "version": 1,
  "name": "invoice-check",
  "nodes": [
    {"name": "fetch", "metadata": {"label": "抓取发票", "owner": "finance"}},
    {"name": "triage", "metadata": {"label": "分类"}},
    {"name": "approve", "metadata": {"label": "人工复核"}},
    {"name": "post", "metadata": {"label": "过账"}}
  ],
  "edges": [
    {"source": "__start__", "target": "fetch"},
    {"source": "fetch", "target": "triage"},
    {"source": "triage", "target": "approve", "conditional": true, "label": "route"},
    {"source": "approve", "target": "post"},
    {"source": "post", "target": "__end__"}
  ]
}
```

反向构建（示例级代码见 `18_json_exchange.py` 的 `build_from_exchange`）：
节点函数体留在代码侧注册表（`funcs` / `routers`），JSON 只承载结构、标签与
metadata——编辑器改图后重建即可生效。**这是示例级交换协议，不是核心 API**。

## 3. 可靠性原语（节点级策略）

```python
from freegraph.contracts import CachePolicy, NodeError, RetryPolicy, TracePolicy, omit_payload
from freegraph.graph import Command, StateGraph

builder.add_node(
    "fetch",
    fetch_invoice,
    retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.5),  # 瞬时失败自动重试
    cache_policy=CachePolicy(ttl=60),                                # 同输入命中缓存
    error_handler=on_failure,                                        # 失败接管 + 补偿路由
    input_schema=FetchInput,                                         # 只把必要字段交给节点
    trace_policy=TracePolicy(process_inputs=omit_payload),           # 敏感载荷不进 trace
    timeout=30,                                                      # 计时强制仅 async 节点
)

def on_failure(state, error: NodeError) -> Command:
    # error.node / error.error 可读取；返回 Command 决定补偿路径
    return Command(update={"status": "failed"}, goto="notify")
```

要点：

- 重试只针对可重试异常（缺省 `default_retry_on`：`ConnectionError`、httpx/requests 5xx 等）；
- 超时（`timeout=` / `Send(timeout=...)`）的计时 / 取消**仅 async 路径**支持；sync 图会显式
  拒绝（`ValueError`）——生产 RPA 建议用 `ainvoke` / `astream`；
- 默认递归上限 10007（`RunConfig(recursion_limit=...)`）。

## 4. 人工审批与外部事件（HITL）

流程执行到人工环节时挂起并落盘，退出进程也安全：

```python
def human_review(state: dict) -> dict:
    decision = interrupt({"invoice": state["invoice"], "amount": state["amount"]})
    return {"approved": decision == "approve"}
```

- 审批系统通过 `app.get_state(RunConfig(thread_id=...))` 读出 `interrupts[0].id` /
  `.value` 展示给操作员；
- 审批结果用 `app.invoke(Command(resume={"approve"}), config)` 回填；
- 并行审批（多个 `Send` 分支各自 `interrupt`）用 resume map：
  `Command(resume={id1: "approve", id2: "reject"})`；
- 恢复必须挂 checkpointer（`MemorySaver` / `SqliteSaver` / async 变体）。

## 5. 断点续跑、回放与审计

- **续跑**：`SqliteSaver` 落盘 + 同 `thread_id`，崩溃后重新挂上 saver 继续；
- **回放**：`get_state_history(cfg)` 倒序列出每步快照（含 `values` / `next` /
  `tasks`）；`app.invoke(None, snapshot.config)` 从任意步重放；
- **改写 / 分叉**：`app.update_state(snapshot.config, {...}, as_node=...)` 返回新 config；
- **审计**：`FileTraceStore` / `SqliteTraceStore` 记录每步 TraceRecord（输入 / 输出状态）
  与 Span；`OtlpExporter` 推到 Langfuse / Phoenix / OpenLIT。

事件流 schema 见 [../schemas/event-stream.md](../schemas/event-stream.md)，
状态历史 schema 见 [../schemas/state-and-history.md](../schemas/state-and-history.md)。

## 6. 可视化运行态（给 RPA 前端用）

| 前端需要 | freegraph 钩子 |
|---|---|
| 流程图（静态结构） | `get_graph()` 数据类 / 交换 JSON / `draw_mermaid()` / `draw_mermaid_png()` |
| 当前走到哪一步 | `stream(mode=["updates", "tasks", "debug"])` / `stream_events()` |
| 自定义进度 / 日志 | 节点内 `get_stream_writer()({"progress": 42})`（`custom` mode） |
| 节点 / 边状态高亮 | `tasks` 档 `PregelTask`（`id` / `name` / `path`）+ `debug` 档事件 |
| 人工节点表单 | `snapshot.interrupts`（payload + id）→ 审批后 `Command(resume=...)` |
| 回放时间轴 | `get_state_history` + `update_state`（分叉） |

第三方程序调用 freegraph 有两种常见形态：

1. **同进程内嵌**（推荐）：你的服务导入 freegraph，直接 `compile()` + `invoke` / `stream`；
2. **独立进程 / 队列**：把图执行放在 worker 进程，前端通过你暴露的 API 读写
   state / events / interrupts（freegraph 核心自身零出站）。

## 7. 建议的生产配置

```python
from freegraph.persistence import SqliteSaver
import sqlite3

conn = sqlite3.connect("/var/lib/my-rpa/checkpoints.sqlite", check_same_thread=False)
saver = SqliteSaver(conn)
app = builder.compile(checkpointer=saver, store=sqlite_store)
```

- 用 `AsyncSqliteSaver` + `ainvoke` / `astream` 获得超时计时强制与并发效率；
- 把节点里对外部系统的调用经 `invoke_tool(...)` 包裹，获得工具级子 span；
- 需要外部 trace 平台时再接 `OtlpExporter`（`pip install "freegraph[otlp]"`）。
