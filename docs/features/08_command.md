# 特性 08 · Command 原语（update + goto + 命令列表）

> **证明脚本**：[`harness/demo/features/08_command.py`](../../harness/demo/features/08_command.py)
> → 报告 `out/08-command.html` · **特性表** #8 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

- 节点返回 `Command(update=..., goto=...)`：**同时**写状态与决定下一步路由；
- `Command.update` 与普通返回值共用同一条归约路径（reducer 照常生效）；
- 节点可返回**命令列表**（多条 `Command` ⇒ 多目标并行）；
- `Command(resume=...)` 用于中断恢复（见特性 07）；`Command(graph=Command.PARENT)`
  用于子图交回父图（见特性 10）。

## 最小示例

```python
import operator
from typing import Annotated, TypedDict
from freegraph.graph import END, START, Command, StateGraph

class S(TypedDict):
    value: int
    log: Annotated[list[str], operator.add]

def triage(state: S) -> Command:
    if state["value"] >= 10:
        return Command(update={"log": ["route:big"]}, goto="big")
    return Command(update={"log": ["route:small"]}, goto="small")

def big(state: S) -> dict:
    return {"value": state["value"] * 2, "log": ["big"]}

def small(state: S) -> dict:
    return {"value": state["value"] + 1, "log": ["small"]}

b = StateGraph(S)
b.add_node("triage", triage)
b.add_node("big", big)
b.add_node("small", small)
b.add_edge(START, "triage")
b.add_edge("big", END)
b.add_edge("small", END)
app = b.compile()

app.invoke({"value": 3, "log": []})   # {'value': 4,  'log': ['route:small', 'small']}
app.invoke({"value": 20, "log": []})  # {'value': 40, 'log': ['route:big', 'big']}
```

### 命令列表（多目标）

```python
import operator
from typing import Annotated, TypedDict
from freegraph.graph import Command
from freegraph.graph import END, START, StateGraph

class P(TypedDict):
    value: Annotated[int, operator.add]
    log: Annotated[list[str], operator.add]

def multi(state: P) -> list[Command]:
    return [
        Command(update={"log": ["c1"]}, goto="branch_a"),
        Command(update={"log": ["c2"]}, goto="branch_b"),
    ]
```

### 只更新不路由

`Command(update={...})` 缺省 `goto=()` ⇒ 沿静态边走（不改变下一跳）。

## API 速查

| 形态 | 说明 |
|---|---|
| `Command(update={...}, goto="node")` | 更新 + 动态路由 |
| `Command(update={...})` / `Command(goto="node")` | 只更新 / 只路由（缺省 `goto=()` · `update=None`） |
| `Command(goto=[...])` | 可装节点名、`Send`、`Command.PARENT` 目标 |
| `Command(resume=value / {id: value})` | 中断恢复载荷（作为 `invoke` 的输入传入） |
| `Command(graph=Command.PARENT, ...)` | 子图节点把更新 / 路由交回父图 |

`update` 接受 dict 或 2-tuple 列表；节点返回 `None` ⇒ 无写入；`Command()` 空构造合法。

## 注意事项

- **仅关键字构造**（`Command(goto="x")`），不支持位置参数（上游可位置构造 · 已登记）；
- `goto` 指向不存在节点 ⇒ 运行期显式失败（`ValueError` · X-06 STRICTER）；
- 并行多条 Command 写同一无 reducer 字段会冲突——用 reducer 或分字段；
- `Command.graph=PARENT` 在根图语境会冒泡为 `ParentCommand` 异常给调用方（与上游同类）。

## 相关

- [特性 03 条件路由](03_conditional_routing.md) · [特性 07 人机协同](07_hitl.md) ·
  [特性 09 Send 扇出](09_fanout.md) · [特性 10 子图与跨层](10_subgraphs.md)
