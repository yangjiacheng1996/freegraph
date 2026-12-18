# 特性 07 · 人机协同（interrupt / resume / 静态断点 / resume map）

> **证明脚本**：[`harness/demo/features/07_hitl.py`](../../harness/demo/features/07_hitl.py)
> → 报告 `out/07-hitl.html` · **特性表** #7 · [总览](../OverView.md) / [快速上手](../QuickStart.md)

## 能做什么

- 节点内调用 `interrupt(payload)` 挂起图，快照落盘，等待外部输入；
- 外部用 `Command(resume=value)` 从中断点恢复，`interrupt()` 的返回值即拿到的 resume 值；
- 静态断点：`compile(interrupt_before=[...], interrupt_after=[...])`；
- 并行分支多个中断各带稳定 `id`，用 **resume map** 按 id 定向恢复。

## 最小示例（节点内中断）

```python
from typing import TypedDict
from freegraph.graph import END, START, Command, RunConfig, StateGraph, interrupt
from freegraph.persistence import MemorySaver

class S(TypedDict):
    question: str
    answer: str

def ask(state: S) -> dict:
    answer = interrupt({"question": state["question"]})   # 挂起 · 恢复时此处返回 resume 值
    return {"answer": f"approved:{answer}"}

b = StateGraph(S)
b.add_node("ask", ask)
b.add_edge(START, "ask")
b.add_edge("ask", END)
app = b.compile(checkpointer=MemorySaver())
cfg = RunConfig(thread_id="approval-1")

first = app.invoke({"question": "deploy to prod?", "answer": ""}, cfg)
# first["__interrupt__"] 存在；图已挂起
snap = app.get_state(cfg)
snap.interrupts[0].value      # {'question': 'deploy to prod?'}
snap.interrupts[0].id         # 稳定 id（32 位十六进制）
snap.next                     # ('ask',)

result = app.invoke(Command(resume="yes"), cfg)
# {'question': 'deploy to prod?', 'answer': 'approved:yes'}
```

### 静态断点

```python
app2 = b2.compile(checkpointer=MemorySaver(), interrupt_after=["draft"])
app2.invoke(input, cfg)        # draft 之后停住
app2.invoke(None, cfg)         # 继续执行后续节点
```

### 并行多中断 · resume map

```python
def fan(state):
    return [Send("reviewer", {"who": "legal"}), Send("reviewer", {"who": "finance"})]

def reviewer(state):
    who = state["who"]
    decision = interrupt(f"approve for {who}?")
    return {"log": [f"{who}={decision}"]}

# 运行后快照里有 2 个中断，各自独立 id：
snap = app.get_state(cfg)
resume_map = {i.id: ("OK" if "legal" in str(i.value) else "HOLD") for i in snap.interrupts}
out = app.invoke(Command(resume=resume_map), cfg)
```

## 注意事项

- **恢复必须挂 checkpointer**：无 checkpointer 时恢复会抛 `InterruptError`（不静默降级）；
- 恢复时节点**从起点重跑**（不保存局部变量）：`interrupt()` 之前的代码会再执行一次，
  注意副作用幂等；
- 同一节点内多次 `interrupt()` 是**分轮**发生的：每次恢复后节点重跑并触发下一个中断，
  需按快照里的新 `id` 再次恢复；resume map 主要服务于**并行任务**各自中断的场景；
- 跨层（子图内）中断会冒泡到父层快照，父层 `Command(resume=...)` 定向回投（见特性 10）；
- 非 id 键且挂起 > 1 时恢复会显式失败（`ambiguous_resume`）。

## 相关

- [特性 05 检查点](05_checkpointing.md) · [特性 06 时间旅行](06_time_travel.md) ·
  [特性 10 子图](10_subgraphs.md) · [Agent Loop 指南](../guides/agent-loop.md)（工具审批）
