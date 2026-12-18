# 特性 06 · 时间旅行（历史回放 / update_state / 分叉）

> **证明脚本**：[`harness/demo/features/06_time_travel.py`](../../harness/demo/features/06_time_travel.py)
> → 报告 `out/06-time-travel.html` · **特性表** #6 · [总览](../OverView.md) / [快速上手](../QuickStart.md)
> · JSON schema：[`docs/schemas/state-and-history.md`](../schemas/state-and-history.md)

## 能做什么

- 挂 checkpointer 的图每一步都有 checkpoint 快照；
- 从任意历史快照**重放**（`invoke(None, snapshot.config)`）；
- 用 `update_state` **改写**历史状态并返回新 config，再续跑形成分叉；
- `bulk_update_state` 按 superstep 顺序链批量改写；
- 分叉不污染原历史：旧快照仍在历史中且值不变。

## 最小示例

```python
import operator
from typing import Annotated, TypedDict
from freegraph.graph import END, START, RunConfig, StateGraph
from freegraph.persistence import MemorySaver

class S(TypedDict):
    value: int
    steps: Annotated[list[str], operator.add]

def a(state: S) -> dict: return {"value": state["value"] + 1, "steps": ["a"]}
def b(state: S) -> dict: return {"value": state["value"] * 10, "steps": ["b"]}
def c(state: S) -> dict: return {"value": state["value"] + 5, "steps": ["c"]}

g = StateGraph(S)
for name, fn in (("a", a), ("b", b), ("c", c)):
    g.add_node(name, fn)
g.add_edge(START, "a"); g.add_edge("a", "b"); g.add_edge("b", "c"); g.add_edge("c", END)
app = g.compile(checkpointer=MemorySaver())
cfg = RunConfig(thread_id="travel")
app.invoke({"value": 1, "steps": []}, cfg)          # value=25

history = list(app.get_state_history(cfg))          # [final, after_b, after_a, initial]
after_a = next(s for s in history if s.values["steps"] == ["a"])

# ① 回放：从 after_a 重跑（确定性）
replayed = app.invoke(None, after_a.config)         # value=25, steps=[a,b,c]

# ② 改写 + 分叉：把 after_a 的 value 改成 7
fork_cfg = app.update_state(after_a.config, {"value": 7}, as_node="a")
forked = app.invoke(None, fork_cfg)                 # value=75, steps=[a,b,c]
```

### 批量顺序更新

```python
from freegraph.contracts import StateUpdate

bulk_cfg = app.bulk_update_state(
    after_a.config,
    [
        [StateUpdate(values={"value": 2}, as_node="a")],
        [StateUpdate(values={"value": 3}, as_node="a")],
    ],
)
app.invoke(None, bulk_cfg)                          # 后写生效：value=35
```

### 精确归属某任务

`update_state(config, values, task_id=...)` 用 `snapshot.tasks[*].id` 作为归属键；
`update_state(config, None, as_node=END)` 可直接结束流程。

## 注意事项

- `update_state` 把新分支**追加在同一线程历史**中（`get_state(cfg)` 返回最新快照 = 新分支）；
  原快照按 checkpoint_id 原样保留，仍可单独重放——「分叉不污染原历史」指旧快照不变；
- `as_node` 决定写入归属的节点，从而决定从哪个节点之后继续执行；
- 时间旅行依赖 checkpointer；无 saver 的 `get_state_history` 抛 `ValueError`；
- 需要对比两条时间线时，用 `thread_id` 不同线程或记录 checkpoint_id 区分。

## 相关

- [特性 05 检查点](05_checkpointing.md) · [特性 07 人机协同](07_hitl.md) ·
  [工作流 IDE 指南](../guides/workflow-ide.md)（时间轴 / 调试器）
