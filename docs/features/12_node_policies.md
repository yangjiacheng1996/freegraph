# 特性 12 · 节点策略（重试 / 缓存 / 错误钩子 / 超时 / 输入收窄 / trace 策略）

> **证明脚本**：[`harness/demo/features/12_node_policies.py`](../../harness/demo/features/12_node_policies.py)
> → 报告 `out/12-node-policies.html` · **特性表** #12 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

在 `add_node` 上声明可靠性策略（六关键字）：

| 关键字 | 类型 | 作用 |
|---|---|---|
| `retry_policy` | `RetryPolicy` 或序列 | 可重试异常自动重试（指数退避 / 抖动） |
| `cache_policy` | `CachePolicy` | 相同输入的节点结果命中缓存（`ttl` 秒） |
| `error_handler` | `(state, error: NodeError) -> Command` | 失败接管 + 补偿路由 |
| `timeout` | 秒 / `timedelta` / `TimeoutPolicy` | 超时；**计时强制仅 async 支持**（sync 运行期显式拒绝） |
| `input_schema` | schema 类 | 每节点输入通道收窄（节点只收到声明字段） |
| `trace_policy` | `TracePolicy` | 变换 / 置空该节点的 trace 记录载荷（如 `omit_payload`） |

另有 `set_node_defaults(retry_policy=..., cache_policy=..., error_handler=..., timeout=...)`
为未显式声明的节点设置默认策略；废弃别名 `retry=` / `input=` 映射并告警。

## 最小示例

### 重试

```python
from typing import TypedDict
from freegraph.graph import START, END, StateGraph
from freegraph.contracts import RetryPolicy

class S(TypedDict):
    n: int

attempts = []
def flaky(state: S):
    attempts.append("try")
    if len(attempts) < 3:
        raise ConnectionError("transient")
    return {"n": 1}

b = StateGraph(S)
b.add_node("flaky", flaky, retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.001))
b.add_edge(START, "flaky"); b.add_edge("flaky", END)
b.compile().invoke({"n": 0})       # 第 3 次成功
```

### 错误钩子（NodeError 注入）

```python
from freegraph.contracts import NodeError
from freegraph.graph import Command

events = []
def always_fail(state):
    raise ValueError("boom")

def handler(state, error: NodeError) -> Command:
    events.append(f"handler:{error.node}:{type(error.error).__name__}")
    return Command(update={"log": ["recovered"]}, goto="finish")

b.add_node("fail", always_fail, error_handler=handler)
b.add_node("finish", lambda s: {"n": 99})
b.add_edge("fail", END); b.add_edge("finish", END)
# handler 收到 NodeError(node="fail", error=ValueError(...)) 并路由到 finish
```

### 缓存

```python
from freegraph.contracts import CachePolicy

calls = {"n": 0}
def counted(state):
    calls["n"] += 1
    return {"n": calls["n"]}

b.add_node("counted", counted, cache_policy=CachePolicy(ttl=60))
# 连续两次相同输入 invoke ⇒ 节点体只执行一次（calls["n"] == 1）
```

### 输入收窄

```python
class Full(TypedDict):
    a: int; b: int; secret: str
class Narrow(TypedDict):
    a: int

seen = {}
def narrow_node(state):
    seen.update(state)       # 只收到 {"a": ...}
    return {"b": state["a"] * 2}

b = StateGraph(Full)
b.add_node("narrow", narrow_node, input_schema=Narrow)
```

### trace 策略（载荷脱敏）

```python
from freegraph.contracts import TracePolicy, omit_payload

b.add_node("secret_node", fn,
           trace_policy=TracePolicy(process_inputs=omit_payload, process_outputs=omit_payload))
# 该节点 trace_record 的 input_state / output_state 为空（{}）；普通节点照常记录
```

### 默认策略

```python
b.set_node_defaults(retry_policy=RetryPolicy(max_attempts=2, initial_interval=0.001))
```

## 注意事项

- 重试只针对 `default_retry_on` 判定可重试的异常（`ConnectionError` / httpx、requests 5xx /
  其余默认重试，排除清单 12 类如 `ValueError`）；`NodeTimeoutError` 默认可重试；
- sync 图配 `timeout=` 或 `Send(timeout=...)`：运行期显式 `ValueError`（计时仅 async 支持，
  见特性 15）；`timeout<=0` 在 `add_node` 调用时即失败；
- `CachePolicy` 的缓存后端经 `compile(cache=...)` 注入（缺省进程内缓存）；
- `error_handler=` 会在内部创建隐藏节点 `__error_handler__<name>`；
- 未知关键字显式 `TypeError`（更严于上游静默忽略）。

## 相关

- [特性 15 async 全套](15_async.md)（超时计时强制 / 心跳） ·
  [特性 16 可观测性](16_observability.md)（trace 查询） ·
  [RPA 工具指南](../guides/rpa-tooling.md)
