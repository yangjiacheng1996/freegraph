# 特性 02 · 状态与归约器（Schema / Reducer / MessagesState）

> **证明脚本**：[`harness/demo/features/02_state_reducers.py`](../../harness/demo/features/02_state_reducers.py)
> → 报告 `out/02-state-reducers.html` · **特性表** #2 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

- 三种 schema 形态：`TypedDict` · `dataclass` · 带 `__annotations__` 的**鸭子类**（pydantic 风格，
  零第三方依赖）；
- 字段带 `Annotated[T, reducer]` 时按**二元归约器**合并；否则**覆盖**；
- 内置 `MessagesState` + `add_messages`：按消息 `.id` 归约（追加 / 替换 / 删除）；
- 稀疏返回值：未写且未提供的字段**省略**，返回值可安全回喂。

## 最小示例

```python
import operator
from typing import Annotated, TypedDict
from freegraph.graph import END, START, StateGraph

class Acc(TypedDict):
    log: Annotated[list[str], operator.add]   # reducer 归约
    total: int                                 # 普通字段覆盖

def one(state: Acc) -> dict:
    return {"log": ["one"], "total": 1}

def two(state: Acc) -> dict:
    return {"log": ["two"], "total": 2}

b = StateGraph(Acc)
b.add_node("one", one)
b.add_node("two", two)
b.add_edge(START, "one")
b.add_edge("one", "two")
b.add_edge("two", END)
print(b.compile().invoke({"log": ["init"], "total": 0}))
# {'log': ['init', 'one', 'two'], 'total': 2}
```

### MessagesState + add_messages

```python
from freegraph.graph import MessagesState, StateGraph, START, END, add_messages
from freegraph.contracts import RemoveMessage, REMOVE_ALL_MESSAGES

class Msg:                       # 最小消息载体（鸭子协议：有可读写 .id 即可）
    def __init__(self, id, role, content):
        self.id, self.role, self.content = id, role, content

def greet(state: MessagesState) -> dict:
    return {"messages": [Msg("m2", "assistant", "hi!")]}

def revise(state: MessagesState) -> dict:
    return {"messages": [Msg("m2", "assistant", "hi! (revised)")]}   # 同 id ⇒ 替换

b = StateGraph(MessagesState)
b.add_node("greet", greet)
b.add_node("revise", revise)
b.add_edge(START, "greet")
b.add_edge("greet", "revise")
b.add_edge("revise", END)
out = b.compile().invoke({"messages": [Msg("m1", "user", "hello")]})
# out["messages"] == [m1, m2(revised)]
```

删除：节点返回 `{"messages": [RemoveMessage(id="m2")]}` 删单条；
`RemoveMessage(id=REMOVE_ALL_MESSAGES)` 清空。

### dataclass / 鸭子类 schema

```python
from dataclasses import dataclass
from freegraph.graph import END, START, StateGraph

@dataclass
class DataclassState:
    x: int
    y: int

db = StateGraph(DataclassState)
db.add_node("bump", lambda s: {"x": s.x + 1, "y": s.y + 10})   # 节点收 DataclassState 实例
db.add_edge(START, "bump")
db.add_edge("bump", END)
db.compile().invoke({"x": 1, "y": 2})     # 输入传 dict：{'x': 2, 'y': 12}

class DuckState:          # 纯鸭子 pydantic 风格：有 __annotations__ 即被接受
    topic: str
    done: bool
```

## API 速查

| 符号 | 说明 |
|---|---|
| `MessagesState` | `TypedDict`：`messages: Annotated[list[Message], add_messages]`（门面导出） |
| `add_messages(left, right)` | 二元归约器：append / 同 id 替换 / coerce / `RemoveMessage` 删除（门面导出） |
| `RemoveMessage(id)` / `REMOVE_ALL_MESSAGES` | 删除标记 / 全清常量（从 `freegraph.contracts` 导入） |
| `Message` | 鸭子协议（只声明 `id: str 或 None`；运行期不强制 · 从 `freegraph.contracts` 导入） |

## 注意事项

- `add_messages` **不接受 dict / 元组形态的消息**（显式 `TypeError`）——消息请用带 `.id`
  属性的对象；无 `id` 的对象会被**就地赋** `uuid4`（上游同款怪癖）；
- `add_messages` 不支持 `format=` 关键字（显式 `TypeError`）；
- 输入里**未提供**的 key 不会出现在返回值（稀疏）；返回值可原样作为下一次 `invoke` 输入；
- `operator.add`（demo 示范）与 `add_messages` 并存，前者是通用二元 reducer，不等于消息语义。

## 相关

- [特性 19 Agent 工具循环](19_agent_loop.md)（MessagesState 实战） ·
  [特性 13 Runtime 注入](13_runtime_context.md) · 兼容矩阵：`MessagesState` / `add_messages` / `Message` / `RemoveMessage` 行
