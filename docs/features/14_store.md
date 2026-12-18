# 特性 14 · Store 长期记忆（InMemoryStore / SqliteStore / Runtime.store）

> **证明脚本**：[`harness/demo/features/14_store.py`](../../harness/demo/features/14_store.py)
> → 报告 `out/14-store.html` · **特性表** #14 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

- 命名空间 + key 的长期键值存储（跨线程 / 跨运行共享，与 checkpoint 的会话状态正交）；
- 六方法：`put` / `get` / `delete` / `search` / `list_namespaces` / `batch`；
- 过滤搜索（dict filter）、命名空间前缀 / 通配、`batch` 混合 ops、TTL（SqliteStore 支持）；
- `compile(store=...)` 注入图，节点内用 `get_store()` 或 `runtime.store`；
- 双后端 + 异步：`InMemoryStore` · `SqliteStore`（磁盘 · 支持 TTL）· `AsyncSqliteStore`。

## 最小示例

```python
from freegraph.graph import END, START, StateGraph, get_store
from freegraph.persistence import InMemoryStore

store = InMemoryStore()
store.put(("memories", "alice"), "pref", {"lang": "zh", "tone": "concise"})
item = store.get(("memories", "alice"), "pref")          # Item(value=..., key=..., namespace=...)
hits = store.search(("memories",), filter={"lang": "zh"})
spaces = store.list_namespaces(prefix=("memories",))     # [("memories", "alice")]

from typing import TypedDict

class M(TypedDict):
    memory: str

def learn(state: M) -> dict:
    mem = get_store()                                    # 图内上下文访问器
    mem.put(("agent", "profile"), "notes", {"text": "likes graph runtimes"})
    return {"memory": mem.get(("agent", "profile"), "notes").value["text"]}

b = StateGraph(M)
b.add_node("learn", learn)
b.add_edge(START, "learn")
b.add_edge("learn", END)
app = b.compile(store=store)
app.invoke({"memory": ""})
```

### batch 混合 ops

```python
from freegraph.contracts import GetOp, ListNamespacesOp, MatchCondition, PutOp, SearchOp

results = store.batch([
    PutOp(("memories", "carol"), "pref", {"lang": "ja"}),
    GetOp(("memories", "carol"), "pref"),
    SearchOp(("memories",), filter={"lang": "ja"}),
    ListNamespacesOp(match_conditions=(MatchCondition("prefix", ("memories",)),)),
])
```

> **上游同款排序怪癖**：同一 batch 内先收集 Get/Search 结果、之后才统一应用 Put ——
> 同批的 Put 不能被同批的 Get/Search 看到。需要看到结果请分两个 batch。

### SqliteStore（磁盘持久）

```python
import sqlite3
from freegraph.persistence import SqliteStore

conn = sqlite3.connect("/tmp/store.sqlite", check_same_thread=False, isolation_level=None)
s_store = SqliteStore(conn)
s_store.setup()                          # 建表（显式调用 · 上游同款）
s_store.put(("users", "u1"), "profile", {"name": "Dana"})
# s_store.supports_ttl 为 True；重开连接 + setup() 后数据仍在
```

## API 速查

| 符号 | 说明 |
|---|---|
| `InMemoryStore()` | 进程内存储（TTL 不支持 · put value 不校验 · delete 静默） |
| `SqliteStore(conn, *, deserializer=None, index=None, ttl=None)` | 磁盘存储（`supports_ttl=True`；`from_conn_string(path)` 上下文管理器） |
| `AsyncSqliteStore` | 异步存储（async 六法真实现） |
| `Item` / `SearchItem` | 存取条目载体（`value` / `key` / `namespace` / `created_at` / `updated_at`；`SearchItem` 带 `score`） |
| `PutOp` / `GetOp` / `SearchOp` / `ListNamespacesOp` / `MatchCondition` | batch ops 族 |
| `InvalidNamespaceError` | 非法命名空间（继承 `ValueError`） |

## 注意事项

- 命名空间是 `tuple[str, ...]`（不是 list / str）；`put` 会校验命名空间规则；
- `get_store()` 在图外直接调用抛 `RuntimeError`；图内未 compile store ⇒ `None`；
- `compile(store=...)` 生效后，`Runtime.store` 与 `get_store()` 指向同一实例；
- `delete` 不存在的 key 静默成功；`search` 缺省 `limit=10`；
- 存储是**长期记忆**，与 checkpointer 的会话快照互不替代（两者可同时挂载）。

## 相关

- [特性 13 Runtime 注入](13_runtime_context.md) · [特性 15 async 全套](15_async.md) ·
  [特性 05 检查点](05_checkpointing.md) · 兼容矩阵：`Store` / `Item` / ops 行
