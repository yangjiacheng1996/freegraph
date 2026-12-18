# 特性 10 · 子图与跨层（子图作节点 / xray / 跨层中断 / Command.PARENT）

> **证明脚本**：[`harness/demo/features/10_subgraphs.py`](../../harness/demo/features/10_subgraphs.py)
> → 报告 `out/10-subgraphs.html` · **特性表** #10 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

- 把编译好的子图（`CompiledGraph`）当作父图的一个节点复用，父子共享同名状态通道；
- `get_graph(xray=True)` 把子图结构拍平展开（节点名 `child:node`，带簇框）；
- 子图内 `interrupt()` 冒泡到父层快照，父层 `Command(resume=...)` 定向回投；
- 子图节点返回 `Command(graph=Command.PARENT, update=..., goto=...)` 把控制流交回父图。

## 最小示例

```python
import operator
from typing import Annotated, TypedDict
from freegraph.graph import END, START, StateGraph

class S(TypedDict):
    value: int
    log: Annotated[list[str], operator.add]

def inner_a(state: S) -> dict:
    return {"value": state["value"] + 1, "log": ["inner:a"]}

def inner_b(state: S) -> dict:
    return {"value": state["value"] * 2, "log": ["inner:b"]}

inner = StateGraph(S)
inner.add_node("inner_a", inner_a)
inner.add_node("inner_b", inner_b)
inner.add_edge(START, "inner_a")
inner.add_edge("inner_a", "inner_b")
inner.add_edge("inner_b", END)
child = inner.compile()

outer = StateGraph(S)
outer.add_node("child", child)              # ← 编译子图直接作节点
outer.add_edge(START, "child")
outer.add_edge("child", END)
app = outer.compile()
app.invoke({"value": 1, "log": []})         # {'value': 4, 'log': ['inner:a', 'inner:b']}

flat = app.get_graph(xray=True)             # 节点 id: child:inner_a / child:inner_b
flat.draw_mermaid()                         # subgraph child 簇框
```

### 跨层中断

```python
def child_ask(state): 
    ans = interrupt({"from": "child", "question": state["question"]})
    return {"answer": f"child got {ans}"}

# child 子图含 ask 节点；parent 把 child.compile() 作节点：
app_i = parent.compile(checkpointer=MemorySaver())
app_i.invoke(input, cfg)          # 挂起：父层 snapshot.interrupts 可见子图中断
app_i.invoke(Command(resume="yes"), cfg)   # 父层 resume 定向回投子图并继续
```

### Command.PARENT

```python
from freegraph.graph import Command

def inner_escalate(state) -> Command:
    return Command(update={"log": ["child:escalate"]},
                   goto="parent_fallback",
                   graph=Command.PARENT)

# 父图节点：child（子图）、parent_fallback
# 子图节点返回 PARENT ⇒ 在父图执行 parent_fallback
```

## 注意事项

- **共享 reducer 键的上游怪癖**（已与上游 1.2.11 双跑一致）：子图以父子共享通道的当前值
  为种子启动，子图终值再经父级 reducer 合并 ⇒ 父节点已写入的那段值会再次出现
  （如 `outer:pre` 出现两次）。共享 reducer 通道时请知悉此语义；
- 父子 schema 不同时：同名键直通，不同键需按上游文档写 wrapper 节点做映射；
- 子图额外键不会传播到父图（父键过滤）；`checkpoint_ns` 全链贯穿（`ExecutionInfo.checkpoint_ns`
  形如 `child:<段>`）；
- `get_graph(xray=True)` 可传深度：`True` 不限；正整数随层递减；`0`/`False` 不穿透；
- 根图语境 `Command(graph=PARENT)` 会以 `ParentCommand` 冒泡给调用方；跨图未知 key 显式失败。

## 相关

- [特性 17 图可视化](17_visualization.md)（xray / 簇框） ·
  [特性 07 人机协同](07_hitl.md)（跨层中断） · [特性 08 Command](08_command.md)
