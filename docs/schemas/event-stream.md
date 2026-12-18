# JSON Schema · 运行时事件流（event-stream）

> 运行时事件流的数据结构、序列化约定与 fan-out 5 键的示例级重建（GAP-4）。
> 证明脚本：[`04_streaming.py`](../../harness/demo/features/04_streaming.py) ·
> [`09_fanout.py`](../../harness/demo/features/09_fanout.py)。
> 第三方平台导出（OTLP）见 [trace.md](trace.md) 与 [`16_observability.md`](../features/16_observability.md)。

## 1. 两个版本的信封

### 1.1 默认（`version="v1"`）

```text
{"stream_mode": "<mode>", "payload": <any>, "run_id": "<32-hex>", "thread_id": "<str|null>"}
```

### 1.2 统一信封（`version="v2"`）

```text
{"type": "<mode>", "ns": ["...", "..."], "data": <any>, "interrupts"?: [...],
 "run_id": "<32-hex>", "thread_id": "<str|null>"}
```

| 键 | 类型 | 说明 |
|---|---|---|
| `type` | string | 事件类别（= `stream_mode` 取值） |
| `ns` | array of string | 命名空间路径（根图为 `[]`；子图事件含 `child:...` 段） |
| `data` | any | 事件载荷（见 §2） |
| `interrupts` | array | 仅 `values` 档信封带此键（其余档不带；`updates` 档的中断在 `data["__interrupt__"]`） |
| `run_id` | string | 本次运行的 run id（同次运行内稳定 · 与 trace `run_id` 同源） |
| `thread_id` | string 或 null | 当前线程 id（无配置时 `null`） |

序列化：tuple → JSON array；`PregelTask` / `Interrupt` / `StateSnapshot` 数据类 →
`{字段名: 值}`（见 [state-and-history.md](state-and-history.md)）。

## 2. 七种 `stream_mode` 与 `data` 形态

| mode | data 形态 | 说明 |
|---|---|---|
| `values` | 完整状态 dict | 每轮结束的状态快照（含初始状态一条） |
| `updates` | `{node_name: 写入 dict}` 或 `{"__interrupt__": [Interrupt, ...]}` | 逐节点写入 |
| `checkpoints` | `StateSnapshot` | **仅当** 挂了 checkpointer、有 `thread_id` 且 `stream_mode` 含 `"checkpoints"` 时产生（每次成功 `put` 一条；不恢复历史） |
| `tasks` | `PregelTask` | 任务完成态（`id` / `name` / `path` / `error` / `interrupts` / `state` / `result`） |
| `debug` | `{step, timestamp, type, payload}` | 内部任务级事件（如 `task` / `task_result`） |
| `messages` | `(message_chunk, metadata)` 等 | v1 无 LLM 源 ⇒ 恒空（能力边界） |
| `custom` | 节点内 `get_stream_writer()` 推送的任意值 | 轮末批量产出（同轮多条合并） |

`stream_mode` 可为单个字符串或序列同时订阅多种；事件按到达顺序产出。

**`subgraphs=True`**：每条事件变为二元组 `(ns, event)`（`ns` 是 string tuple，根为 `()`）。

**checkpoint 写入边界**（冻结语义 · B8F2 FR-028 / B15F1 H-12）：
`stream()` / `astream()` 仅在 `checkpoints` 档写 saver；其余六档忽略 checkpointer。
需要持久化请用 `invoke` / `ainvoke` 或把 `"checkpoints"` 加入 `stream_mode`。

## 3. `stream_events()`（v3 投影 · `GraphRunStream`）

`app.stream_events(input, config)` 返回 `GraphRunStream`（同步 · 属性；异步
`await app.astream_events(...)` 返回 `AsyncGraphRunStream`，对应项为协程 / 异步迭代器）：

| 成员 | 说明 |
|---|---|
| `.output` | 最终输出状态（驱动至结束；单消费者） |
| `.values` | values 序列迭代器（单消费者） |
| `.interrupts` | 挂起的中断序列（如 `("interrupt", Interrupt(...))` 形状按契约面） |
| `.interrupted` | 是否被中断（bool） |
| `.messages` | 恒空（无 LLM 源边界） |
| `.subgraphs` | 恒空（能力边界现状 · 具名承接方 = B8F2 后续增量） |
| `.extensions` | 空映射 `{}` |

原始迭代 `for event in run` 产出 §1.2 的 v2 信封。beta 警告类型：`GraphRunStreamBetaWarning`。

## 4. 序列化示例（`stream(version="v2")` 的 updates 事件）

```json
{
  "type": "updates",
  "ns": [],
  "data": {"plan": {"n": 1, "notes": "planned"}},
  "run_id": "915ac908726414543b8563792c9bf9ba9",
  "thread_id": "stream-demo"
}
```

## 5. GAP-4 · fan-out 5 键描述符的示例级重建

`stream(mode="tasks")` **不内联** fan-out 描述符（边界保持）。第三方工具要重建
fan-out 任务，按下列**示例级**路径从两份公开数据关联：

1. **trace 记录**：挂 `FileTraceStore` / `SqliteTraceStore` 作为 tracer；运行后
   `store.query()` 得到 `kind == "trace_record"` 的行，其中 fan-out 任务的
   `row["fanout"]` 为规范描述符：

   | 键 | 必需 | 类型 | 说明 |
   |---|---|---|---|
   | `producer_task_id` | 是 | string | 产生该 `Send` 的任务 id |
   | `target` | 是 | string | `Send(node=...)` 的目标节点名 |
   | `send_index` | 是 | integer | 该 producer 发出的第几个 `Send`（0 起） |
   | `timeout` | 是 | object 或 null | `Send.timeout` 的规范投影（`null` = 未提供 · 键恒在） |
   | `arg` | 是 | any | `Send(arg=...)` 的 best-effort 投影（非 JSON 对象降级为字符串） |
   | `producer_node` | 否 | string | 产生者节点名（未带则省略 · 不伪造） |

   标准（非 fan-out）任务 `row["fanout"] is None`。

2. **tasks 流**：同一运行的 `stream(mode="tasks")` 事件给出 `PregelTask`，
   关联公式：
   - `row["task_id"] == f"{target}:{send_index}"`
   - `PregelTask.name == target` 且 `tuple(PregelTask.path) == (target, send_index)`
   - `PregelTask.id` 即该 fan-out 任务 id

完整可运行示例：[`09_fanout.py`](../../harness/demo/features/09_fanout.py) 第 3 节
（断言 5 键齐备 + 关联公式 + `tasks` 不内联描述符）。

OTLP 侧的 fan-out 映射（`freegraph.fanout.*` 属性 + 专用 fan-out span）见
[trace.md](trace.md) §5 与 `harness/examples/B21F1/`。
