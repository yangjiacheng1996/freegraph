# 特性 15 · async 全套（ainvoke / astream / 异步状态 / 超时 / 异步 saver）

> **证明脚本**：[`harness/demo/features/15_async.py`](../../harness/demo/features/15_async.py)
> → 报告 `out/15-async.html` · **特性表** #15 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

- native-asyncio 执行内核与同步 API 全镜像：
  - `ainvoke` / `astream` / `astream_events`（`AsyncGraphRunStream`）；
  - 异步状态四法：`aget_state` / `aget_state_history` / `aupdate_state` / `abulk_update_state`；
  - 异步节点（`async def`）与同步节点混用；async fan-out；
  - 超时计时强制（asyncio 取消 → `NodeTimeoutError`）+ `Runtime.heartbeat()`；
  - 异步 checkpointer / store：`AsyncSqliteSaver` / `AsyncSqliteStore`（协议 10 / 6 法 async）。

## 最小示例

```python
import asyncio
from typing import TypedDict
from freegraph.graph import END, START, RunConfig, StateGraph
from freegraph.persistence import MemorySaver

class S(TypedDict):
    n: int

async def slow_double(state: S) -> dict:
    await asyncio.sleep(0.01)
    return {"n": state["n"] * 2}

def plus(state: S) -> dict:                  # 同步节点照样可混用
    return {"n": state["n"] + 1}

b = StateGraph(S)
b.add_node("double", slow_double)
b.add_node("plus", plus)
b.add_edge(START, "double")
b.add_edge("double", "plus")
b.add_edge("plus", END)

async def main():
    app = b.compile(checkpointer=MemorySaver())
    cfg = RunConfig(thread_id="async-thread")
    out = await app.ainvoke({"n": 6}, cfg)                  # {'n': 13}
    async for ev in app.astream({"n": 2}, stream_mode="values"):
        print(ev["payload"])
    snap = await app.aget_state(cfg)
    history = [s async for s in app.aget_state_history(cfg)]
    new_cfg = await app.aupdate_state(snap.config, {"n": 100}, as_node="plus")
    await app.ainvoke(None, new_cfg)

# asyncio.run(main())
```

### astream_events（v3 投影 · 需 await）

```python
run = await app.astream_events({"n": 3}, cfg)
output = await run.output()
interrupted = await run.interrupted()
values = [v async for v in run.values]
```

### 超时计时强制 + 心跳

```python
from freegraph.contracts import Runtime

async def too_slow(state: S) -> dict:
    await asyncio.sleep(0.5)
    return {"n": 1}

tb = StateGraph(S)
tb.add_node("slow", too_slow, timeout=0.05)
tb.add_edge(START, "slow"); tb.add_edge("slow", END)
# await tb.compile().ainvoke({...}) ⇒ 抛 NodeTimeoutError（asyncio 取消）
# 节点内可调用 runtime.heartbeat() 为长任务续期
```

### 异步 saver

```python
import sqlite3
from freegraph.persistence import AsyncSqliteSaver

conn = sqlite3.connect("/tmp/async.sqlite", check_same_thread=False)
app = b.compile(checkpointer=AsyncSqliteSaver(conn))
await app.ainvoke({"n": 6}, RunConfig(thread_id="async-sqlite"))
snap = await app.aget_state(RunConfig(thread_id="async-sqlite"))
```

## 注意事项

- 同步图也可直接 `ainvoke` / `astream`（同步节点在线程中跑）；异步节点 / 超时 / 心跳需 async 路径；
- **超时计时强制仅 async**：同步图配置 `timeout=` / `Send(timeout=...)` 运行期显式 `ValueError`；
- `astream` / `astream_events` 与同步 `stream` 同语义：checkpoint 写入仅在 `stream_mode`
  含 `"checkpoints"` 时发生（冻结语义）；需要持久化请用 `ainvoke`；
- `astream_events` 必须先 `await` 取得 `AsyncGraphRunStream`，其 `output()` / `interrupted()`
  是协程（区别于同步 `GraphRunStream` 的属性）；
- 节点内自抛 `asyncio.CancelledError` 会被转换为 `NodeCancelledError`（若非外部取消）。

## 相关

- [特性 12 节点策略](12_node_policies.md)（timeout 策略载体） ·
  [特性 04 流式输出](04_streaming.md) · [特性 05 检查点](05_checkpointing.md) ·
  [特性 14 Store](14_store.md) · 兼容矩阵：`AsyncGraphRunStream` / `NodeTimeoutError` / `NodeCancelledError` 行
