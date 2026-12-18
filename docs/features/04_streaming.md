# 特性 04 · 流式输出（7 modes + v2 信封 + custom + v3 投影）

> **证明脚本**：[`harness/demo/features/04_streaming.py`](../../harness/demo/features/04_streaming.py)
> → 报告 `out/04-streaming.html` · **特性表** #4 · [总览](../OverView.md) / [快速上手](../QuickStart.md)
> · JSON schema：[`docs/schemas/event-stream.md`](../schemas/event-stream.md)

## 能做什么

- `stream()` 以流式消费图执行：七种 `stream_mode`（单档或序列同时订阅）；
- `version="v2"` 统一信封 `{type, ns, data, ...}`；`subgraphs=True` 产出 `(ns, event)`；
- 节点内 `get_stream_writer()` 推送自定义 `custom` 事件；
- `stream_events()` 返回 `GraphRunStream`（v3 投影：`.output` / `.values` / `.interrupted` …）。

## 最小示例

```python
from typing import TypedDict
from freegraph.graph import END, START, StateGraph, get_stream_writer

class S(TypedDict):
    n: int
    notes: str

def plan(state: S) -> dict:
    get_stream_writer()({"stage": "plan", "progress": 20})
    return {"n": state.get("n", 0) + 1, "notes": "planned"}

def work(state: S) -> dict:
    get_stream_writer()({"stage": "work", "progress": 80})
    return {"n": state["n"] + 1, "notes": "worked"}

b = StateGraph(S)
b.add_node("plan", plan)
b.add_node("work", work)
b.add_edge(START, "plan")
b.add_edge("plan", "work")
b.add_edge("work", END)
app = b.compile()

for ev in app.stream({"n": 0, "notes": ""}, stream_mode="updates"):
    print(ev["payload"])
for ev in app.stream({"n": 0, "notes": ""}, stream_mode=["updates", "custom"], version="v2"):
    print(ev["type"], ev["ns"], ev["data"])
```

### `stream_events()`（v3 投影）

```python
run = app.stream_events({"n": 0, "notes": ""})
values = list(run.values)      # values 序列
output = run.output            # 最终状态
interrupted = run.interrupted  # bool
# 异步（B30F1）：run = await app.astream_events(...); await run.output(); ...
```

## 事件形态

| mode | payload / data | 说明 |
|---|---|---|
| `values` | 完整状态 dict | 每轮状态（含初始一条）；v2 信封多带 `interrupts` 键 |
| `updates` | `{node: 写入}` 或 `{"__interrupt__": (...)}` | 逐节点写入 |
| `checkpoints` | `StateSnapshot` | 仅当挂了 checkpointer + `thread_id` 且订阅了 `checkpoints`（每次成功 `put` 一条） |
| `tasks` | `PregelTask` | 任务完成态 |
| `debug` | `{step, timestamp, type, payload}` | 内部任务事件（`task` / `task_result` 等） |
| `messages` | 恒空 | 无 LLM 源（能力边界） |
| `custom` | `get_stream_writer()` 推送值 | 轮末批量 |

v1 事件：`{"stream_mode", "payload", "run_id", "thread_id"}`；
v2 事件：`{"type", "ns", "data", "run_id", "thread_id"}`（`values` 档另有 `interrupts`）。
完整字段与 fan-out 5 键重建见 [event-stream.md](../schemas/event-stream.md)。

## 注意事项

- **checkpoint 写入边界**：`stream()` / `astream()` 仅在 `stream_mode` 含 `"checkpoints"`
  时写 saver；其余六档忽略 checkpointer（B8F2 FR-028 / B15F1 H-12 冻结语义）。需要持久化
  请用 `invoke` / `ainvoke` 或加入 `"checkpoints"`；
- `stream_events()` 只承载 v3；同步返回的 `GraphRunStream` 的 `.output` / `.interrupted` /
  `.interrupts` 是**属性**，异步 `AsyncGraphRunStream` 对应项是**协程**（需 `await`）；
- `.messages` / `.subgraphs` 恒空（能力边界）；所有迭代器投影为单消费者；
- `stream()` 默认 `version="v1"`；需要统一信封显式传 `version="v2"`。

## 相关

- [特性 16 可观测性](16_observability.md) · [特性 15 async 全套](15_async.md) ·
  [特性 10 子图](10_subgraphs.md)（`subgraphs=True` 的 ns 事件）
