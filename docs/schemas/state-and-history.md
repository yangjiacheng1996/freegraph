# JSON Schema · 状态快照与历史（state-and-history）

> `get_state` / `get_state_history` 返回的 `StateSnapshot`、`update_state` 的更新载荷
> （`StateUpdate`）、以及它们的 JSON 序列化约定。
> 证明脚本：[`05_checkpointing.py`](../../harness/demo/features/05_checkpointing.py) ·
> [`06_time_travel.py`](../../harness/demo/features/06_time_travel.py) ·
> [`07_hitl.py`](../../harness/demo/features/07_hitl.py)。

## 1. `StateSnapshot`（8 字段）

| 字段 | 类型 | 说明 |
|---|---|---|
| `values` | object | 当前状态 dict（稀疏：只含有值的 key） |
| `next` | array of string | 待执行的下一批节点名（元组；`[]` 表示已到终点） |
| `config` | RunConfig | 该快照的运行配置；`config.configurable` 含 `checkpoint_id` / `checkpoint_ns` |
| `metadata` | object 或 null | 快照元数据（调度器内部账本等 `scheduler` 键；不是通用业务 metadata） |
| `created_at` | string 或 null | ISO-8601 时间戳 |
| `parent_config` | RunConfig 或 null | 父快照配置（首条为 null） |
| `tasks` | array of PregelTask | 待执行 / 已完成的每任务投影 |
| `interrupts` | array of Interrupt | 当前挂起的中断列表 |

`get_state(config)` 在无快照时返回 **`None`**（上游返回空 `StateSnapshot` · Y-02 DIFF）。

### 1.1 `PregelTask`（7 字段 · NamedTuple）

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | 任务 id（fan-out 任务形如 `<target>:<send_index>`） |
| `name` | string | 节点名（fan-out 为 `Send` 目标） |
| `path` | array of (string 或 int) | 任务路径（fan-out：`[target, send_index]`） |
| `error` | string 或 null | 错误类名 / 消息 |
| `interrupts` | array of Interrupt | 该任务的中断 |
| `state` | RunConfig 或 null | 子图任务的运行配置（含 `checkpoint_ns`） |
| `result` | object 或 null | 任务写入结果（若已产出） |

### 1.2 `Interrupt`

| 字段 | 类型 | 说明 |
|---|---|---|
| `value` | any | `interrupt(payload)` 传入的载荷 |
| `id` | string | 32 位十六进制稳定 id（`blake2b-128(from_ns)`；跨层 / 并行中断按此定向恢复） |

## 2. `RunConfig`（9 字段）JSON 形态

| 字段 | 类型 | 说明 |
|---|---|---|
| `thread_id` | string 或 null | 会话 / 线程 id（顶层；也解析 `configurable["thread_id"]`） |
| `context` | any | 上下文对象（**不持久化** · 快照的 `config.context` 恒 null） |
| `metadata` | object | 运行级 metadata |
| `tags` | array of string | 运行标签 |
| `configurable` | object | 可配置字典（`checkpoint_id` / `checkpoint_ns` / `thread_id` / `__pregel_checkpointer` 等） |
| `max_concurrency` | integer 或 null | 本轮最大并发数 |
| `recursion_limit` | integer | 递归上限（缺省 10007） |
| `run_name` | string 或 null | 运行名 |
| `run_id` | string 或 null | 运行 id（运行期忽略输入值） |

## 3. 更新载荷

### 3.1 `update_state(config, values, as_node=None, *, task_id=None) -> RunConfig`

- `values`：要写入的状态 dict（或 `None` 且 `as_node=END`）；
- `as_node`：把写入归属到哪个节点（决定后续路由 / 分叉位置）；
- `task_id`：不透明任务归属键（配合 `snapshot.tasks[*].id`）；
- 返回**新 RunConfig**（`configurable.checkpoint_id` 指向新分支入口）——把该 config
  传给 `invoke(None, new_config)` 即从新分支续跑；原历史快照保留不变（分叉不污染原历史，
  新分支追加在同一线程历史中）。

### 3.2 `bulk_update_state(config, supersteps) -> RunConfig`

`supersteps`：`list[list[StateUpdate]]`（外层 = 顺序 superstep 链；内层 = 同轮多条）：

```json
[[{"values": {"n": 2}, "as_node": "step_a", "task_id": null}],
 [{"values": {"n": 3}, "as_node": "step_a", "task_id": null}]]
```

`update_state(config, values, as_node)` 等价于 `bulk_update_state(config, [[StateUpdate(...)]])`。

### 3.3 恢复中断（resume）

- 单中断：`Command(resume=<value>)`；
- 多中断 / 跨层：`Command(resume={interrupt_id: value, ...})`（resume map · 按 §1.2 的 `id`
  定向回投；非 id 键且挂起 > 1 ⇒ 显式 `ambiguous_resume` 失败）。

## 4. `get_state_history(config, *, filter=None, before=None, limit=None)`

返回 `StateSnapshot` 迭代器（按 `checkpoint_id` **倒序** · 最新在前）：

| 参数 | 类型 | 说明 |
|---|---|---|
| `filter` | object | 按快照 `metadata` 字段等值过滤 |
| `before` | string / object | 只取某 checkpoint 之前的历史 |
| `limit` | integer | 最多返回条数 |

无 checkpointer 时抛 `ValueError`（文案与上游不同 · 行为等价）。

## 5. JSON 序列化示例

```json
{
  "kind": "state_snapshot",
  "values": {"log": ["a", "b"], "n": 2},
  "next": ["c"],
  "config": {
    "thread_id": "travel",
    "context": null,
    "metadata": {},
    "tags": [],
    "configurable": {"checkpoint_id": "00000000000000000000000000000003", "checkpoint_ns": ""},
    "max_concurrency": null,
    "recursion_limit": 10007,
    "run_name": null,
    "run_id": null
  },
  "metadata": {"next": ["c"], "interrupts": []},
  "created_at": "2026-12-18T07:26:02.265574+00:00",
  "parent_config": {
    "thread_id": "travel",
    "configurable": {"checkpoint_id": "00000000000000000000000000000002", "checkpoint_ns": ""}
  },
  "tasks": [
    {"id": "c", "name": "c", "path": ["c"], "error": null, "interrupts": [], "state": null, "result": null}
  ],
  "interrupts": []
}
```

序列化约定：数据类 / NamedTuple → 字段 dict；tuple → array；`RunConfig` → 9 字段；
`thread_id` 也可放在 `configurable.thread_id`（两者均被解析）。
