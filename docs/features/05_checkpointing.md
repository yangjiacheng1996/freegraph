# 特性 05 · 检查点与多会话（MemorySaver / SqliteSaver / 异步 saver）

> **证明脚本**：[`harness/demo/features/05_checkpointing.py`](../../harness/demo/features/05_checkpointing.py)
> → 报告 `out/05-checkpointing.html` · **特性表** #5 · [总览](../OverView.md) / [快速上手](../QuickStart.md)
> · JSON schema：[`docs/schemas/state-and-history.md`](../schemas/state-and-history.md)

## 能做什么

- 挂 `checkpointer` 后，图每一步按 `thread_id` 持久化快照；
- 不同 `thread_id` 互相隔离；同 `thread_id` 可续算；
- `get_state` 读最新快照；`get_state_history` 读完整历史（倒序）；
- `MemorySaver`（内存）· `SqliteSaver`（磁盘 · 跨进程恢复）· `AsyncSqliteSaver`（异步）。

## 最小示例

```python
from typing import TypedDict
from freegraph.graph import END, START, RunConfig, StateGraph
from freegraph.persistence import MemorySaver

class S(TypedDict):
    count: int

def bump(state: S) -> dict:
    return {"count": state.get("count", 0) + 1}

b = StateGraph(S)
b.add_node("bump", bump)
b.add_edge(START, "bump")
b.add_edge("bump", END)

saver = MemorySaver()
app = b.compile(checkpointer=saver)
cfg = RunConfig(thread_id="alice")
app.invoke({"count": 0}, cfg)
out = app.invoke({"count": 1}, cfg)              # 同一线程续算
snap = app.get_state(cfg)                         # StateSnapshot（或 None）
history = list(app.get_state_history(cfg))        # 倒序快照列表
```

### SqliteSaver（落盘 · 跨进程恢复）

```python
import sqlite3
from freegraph.persistence import SqliteSaver

conn = sqlite3.connect("/tmp/checkpoints.sqlite", check_same_thread=False)
app = b.compile(checkpointer=SqliteSaver(conn))
app.invoke({"count": 0}, RunConfig(thread_id="carol"))
# 进程重启后：重新 sqlite3.connect 同一文件 + SqliteSaver ⇒ get_state 仍可读、可续跑
```

### 通用 duck-typed 序列化（已登记类型落盘往返 · 2026-12-20 增量）

`SqliteSaver` 默认纯 JSON（零第三方依赖）。对**非 JSON 原生对象**（如 Pydantic v2 消息对象），
用 `TypeCodec` + `with_registered_types` **显式登记**后即可落盘往返：

```python
from freegraph.persistence import SqliteSaver, TypeCodec

saver = SqliteSaver(conn).with_registered_types([TypeCodec(Message)])
# 编/解码缺省解析顺序：显式 encoder/decoder → to_jsonable()/from_jsonable()
#   → pydantic v2 model_dump(mode="json")/model_validate（全程零 pydantic import）
app = b.compile(checkpointer=saver)
app.invoke({"messages": [Message(...)]}, RunConfig(thread_id="d1"))
# 读回重建（读侧须登记同类型）：
saver.get_tuple(...).snapshot.values["messages"]   # ⇒ list[Message]（isinstance + 相等）
```

- **受控反序列化**：只查执行读取实例的登记表（**绝不按 JSON 路径 import / eval**）；
  未登记对象仍 `TypeError` + **零写入**；
- **读侧需登记同一 `type_id`**（含新进程 / `AsyncSqliteSaver`）：未登记 ⇒ 显式 `ValueError`；
- 与 `with_allowlist` **并行正交**；`MemorySaver`（deepcopy）**不受影响**；
- 详见 `specs/b15f1-sqlite-saver-state-history/spec.md` 增量节（裁定 20…25）。

### 线程管理（Checkpointer 方法）

```python
saver.copy_thread("src", "dst")       # 复制线程历史
saver.delete_thread("src")            # 删除线程
saver.delete_for_runs([...])          # 按 run 删除
saver.prune([...])                    # 清理指定线程
```

## API 速查

| 符号 | 说明 |
|---|---|
| `MemorySaver` / `InMemorySaver` | 内存 saver（`InMemorySaver` 是同一对象别名） |
| `SqliteSaver(conn, *, on_checkpoint=None)` / `SqliteSaver.from_conn_string(path)` | 磁盘 saver |
| `AsyncSqliteSaver` | 异步 saver（async 十法真实现） |
| `TypeCodec` / `SqliteSaver.with_registered_types(...)` | 通用 duck-typed 序列化登记（已登记类型落盘往返 · 零 pydantic · 受控反序列化 · 2026-12-20 增量） |
| `CheckpointTuple` | 历史条目载体（恰三公开字段：config / checkpoint / metadata） |
| `app.get_state(config)` | 最新 `StateSnapshot`；无快照返回 `None` |
| `app.get_state_history(config, *, filter=None, before=None, limit=None)` | 倒序历史 |

`thread_id` 可放 `RunConfig(thread_id=...)` 顶层，也可放 `configurable["thread_id"]`
（两种写法都会被解析）。

## 注意事项

- `get_state` 无快照返回 `None`（上游返回空 `StateSnapshot` · 已登记 DIFF Y-02）；
- `context` **不持久化**（与上游同款）：后续 invoke 不传 context ⇒ 节点看到 `None`；
- 恢复 `interrupt` **必须**挂 checkpointer（`MemorySaver` 等）；未挂 ⇒ `InterruptError`；
- 节点内用 `Runtime.execution_info.checkpoint_id` / `checkpoint_ns` 可观测当前检查点；
- `SqliteSaver` 的 JSON 序列化边界见 `COMPAT.md` `SqliteSaver` 机读行；**已登记 duck-typed 类型**
  经 `with_registered_types` 可往返（读侧需同登记 · 未登记显式失败 · 见上文「通用 duck-typed 序列化」）。

## 相关

- [特性 06 时间旅行](06_time_travel.md) · [特性 07 人机协同](07_hitl.md) ·
  [特性 15 async 全套](15_async.md) · [特性 14 Store](14_store.md)（长期记忆 ≠ checkpoint）
