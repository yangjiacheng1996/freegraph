# Quickstart · B27F1 子图验证指南

**Date**: 2026-12-14 · 本文件是**验证/运行指南**（实现完成后逐条执行）；实现细节见
[tasks.md]（Phase 2 产出）· 不变量见 [contracts/subgraph-runtime-contract.md](./contracts/subgraph-runtime-contract.md)。

## 0. 前置

```bash
cd /home/ctyun/workspace/github/freegraph
.venv/bin/python --version          # 3.11（仓库既有 .venv）
.venv/bin/python -c "import freegraph" # 可导入
# 上游对照（可选 · 缺席 ⇒ 差分自动 skip）：
python3.12 -c "import langgraph, importlib.metadata as m; print(m.version('langgraph'))"  # 1.2.11
```

## 1. 用户视角冒烟（实现完成后的端到端形状）

以下场景即 spec US1–US6 的可运行化（**期望结果**为判据 · 与上游对跑时逐项一致）：

### 1.1 形态① 编译子图直接作节点（共享键直通 · US1-1 / D-01）

```python
from freegraph.graph import StateGraph, START, END
from typing_extensions import TypedDict

class S(TypedDict):
    x: int

sub = StateGraph(S)
sub.add_node("sn", lambda s: {"x": s["x"] + 1})
sub.add_edge(START, "sn"); sub.add_edge("sn", END)
subc = sub.compile()

par = StateGraph(S)
par.add_node("child", subc)          # ← 编译产物直接作节点（零 wrapper）
par.add_edge(START, "child"); par.add_edge("child", END)
pc = par.compile()
assert pc.invoke({"x": 1}) == {"x": 2}      # 子图读写父图同名通道
```

### 1.2 形态② 节点内调用（不同 schema · wrapper · US1-2 / D-02）

```python
class P(TypedDict):
    v: str
class C(TypedDict):
    w: str

def wrapper(state: P, runtime=None):
    out = other_compiled.invoke({"w": state["v"]})   # 用户自写映射
    return {"v": out["w"]}
```

**期望**：与上游同场景一致（上游 `use-subgraphs.md:39` 小节形态）。

### 1.3 ns 贯穿四件（US2 / D-04·05·09·11）

```python
from freegraph.persistence import MemorySaver   # 或 SqliteSaver
saver = MemorySaver()
pc = par.compile(checkpointer=saver)
cfg = {"configurable": {"thread_id": "t1"}}

# ① saver 载荷 ns：父层 '' · 子层 'child:<task-id>'（格式同构 · D-04）
# ② ExecutionInfo.checkpoint_ns：任务级全链（根节点 'r:<tid>' 非空 · P-EI）
# ③ stream ns：
for ns, evt in pc.stream({"x": 0}, cfg, stream_mode="updates", subgraphs=True):
    ...   # 子层事件 ns=('child:<tid>',) 先 · 根层 ns=() 后（D-09）
# ④ get_state(cfg, subgraphs=True)：子图状态快照聚合（不再 NotImplementedError · D-11）
```

### 1.4 跨层 interrupt / resume（US3 / D-06·07）

```python
from freegraph import interrupt, Command
# 子图节点内 interrupt("need") →
#   ① 根 invoke 不抛（挂起态返回）② 子层+根层各一条 __interrupt__ 事件（同 id）
#   ③ pc.invoke(Command(resume=10), cfg) → 子图节点从起点重跑拿到 10 → 完成
```

### 1.5 xray 递归导出（US5 / D-10）

```python
g0 = pc.get_graph()              # 占位形态（child 节点保留）
g1 = pc.get_graph(xray=1)        # 拍平：'child:sn'（child 占位被替换）
gt = pc.get_graph(xray=True)     # 不限深
g0b = pc.get_graph(xray=0)       # ≡ False（falsy 不穿透）
print(g1.draw_mermaid())         # 渲染面零改动直接出图（Q3）
```

### 1.6 Send 跨层 + PARENT 载体（US6 / D-12·13）

- `Send("child", arg)` 条件边/节点返回 ⇒ fan-out 施于子图节点执行（D-12）。
- 子图节点返回 `Command(graph=Command.PARENT)` ⇒ `ParentCommand` 冒泡（载体级 ·
  **投递语义归步 23 B9F1** · D-13 判词按 Q1 口径）。

### 1.7 checkpointer 继承（US4 / D-14·15·16）

- 子图 `compile()`（None）⇒ 子层 checkpoint 落**父图 saver**（继承）。
- 子图 `compile(checkpointer=True)` ⇒ 旗标合法。
- **根图** `compile(checkpointer=True)` ⇒ `RuntimeError`（文案逐字 · 已签判词回归）。

### 1.8 DeltaChannel 写侧（FR-029 / D-19）

- delta 通道达 `snapshot_frequency`（1000）或 supersteps 达 5000 ⇒ blob 落位；
  `get_delta_channel_history` seed 真实可读；用了 delta 通道的线程被 `prune` 跳过。

## 2. 测试命令

```bash
# 全量回归（对照 Green Baseline 3722 passed / 16 skipped · 2026-12-14）
.venv/bin/python -m pytest tests/ -q

# 差分（上游缺席自动 skip）
.venv/bin/python -m pytest tests/differential/ -k b27f1 -q

# 分层子集
.venv/bin/python -m pytest tests/runtime/test_b27f1_ns.py tests/runtime/test_b27f1_interrupt_ns.py -q
.venv/bin/python -m pytest tests/persistence/test_b27f1_ns_roundtrip.py -q
.venv/bin/python -m pytest tests/facade/test_b27f1_subgraph_e2e.py -q
.venv/bin/python -m pytest tests/contracts/test_b27f1_contracts.py -q   # I-1…I-13 + F-1…F-12 守卫
```

## 3. 一键验收 + 人工记录

```bash
.venv/bin/python harness/verification/B27F1/acceptance.py   # A1…A8
```

人工验证记录（门禁 5）：`harness/verification/B27F1/manual-verification.md` —— 五段式 +
fake 轮转录 + **追认单签署**（结构 DIFF 4 处 + 冻结面 5 处 + X-01 复核结果逐条列明 ·
未签署 MUST NOT 合入）。

## 4. 上游对跑（手工 · 可选）

差分驱动 = `tests/differential/driver.py` / `parity_probe.py` 既有 harness；同场景双侧
建图（上游 `langgraph` / freegraph）对跑：节点序列 · 最终状态 · ns 形态 · 失败信号
逐项一致（判词 SAME / STRICTER / DIFF · 见 [contracts/upstream-parity.md](./contracts/upstream-parity.md)）。

## 5. 门禁自查

```bash
.venv/bin/python -c "import tomllib;print(tomllib.load(open('pyproject.toml','rb'))['project'].get('dependencies'))"  # == []
grep -rn "^# Copyright (c) 2026" src/freegraph/runtime/_ns.py   # 署名头
# G25 层方向 / G27 零出站 / 依赖白名单：CI 门禁照旧（零新增门禁编号）
```

## 6. 完成定义（对齐 plan.md「完成判据」）

Red List ①…⑧ 全绿 · 全量零非登记回退 · D-01…D-19 判词落 · SC-001…SC-010 可判定 ·
验收落盘 · R-12 销账批落 · 纪律不变量（I-13）全守。