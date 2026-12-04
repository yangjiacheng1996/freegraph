# Quickstart: B11F1 · `Send` 的动态 fan-out / map-reduce

**Spec**: [spec.md](./spec.md) · **Plan**: [plan.md](./plan.md) · **Date**: 2026-11-14

> **本文件是**验证指南（**可运行的场景**）⇒ **不含**实现代码、不含完整测试套件。
> ⚠️ **全部场景用「手写图规格」**（`GraphSpec` + `NodeSpec` + `run_super_steps`）⇒
> **不经由** `StateGraph` / `compile()` / `invoke()` ⇒ ⇒ **本 feature 可独立验收**
> （FR-017 · 原则 III 的「验收契约」在 B6F1 / B7F2 / B7F3 落地前**不可跑** ⇒ 见 §0.3）。

---

## 0. 前置条件

### 0.1 环境准备（**一次性 · 四条命令** · 跨平台）

```bash
# ① 建 venv —— ⚠️ 必做：uv pip install 在无活动虚拟环境时报
#    "error: No virtual environment found" 并以退出码 2 失败（B3F1 的既有结论）
uv venv .venv
# ② 开发期依赖组（pytest + packaging）—— PEP 735 · 不进发行包 / 不进 Requires-Dist
uv pip install --python .venv --group dev
# ③ 本 feature 包（editable）
uv pip install --python .venv --no-deps -e .
# ④（**可选**）覆盖率工具 —— **不进依赖声明**（v1.0 依赖面为零）⇒ 开发期临时安装
uv pip install --python .venv coverage
```

### 0.2 **不需要**上游（**除差分闸口外**）

内核路径 **零** `langchain*` / `langgraph*` / `langsmith` 导入 ⇒ **零出站** · **零环境变量**（FR-013 / SC-021）。
上游**仅**在差分场景里用到 ⇒ **缺席即 skip**（不是失败）。

### 0.3 闸口与判据的对应

| 闸口 | 场景（本文的章节） | 判据 |
|---|---|---|
| **A1** map-reduce 模式可运行 | §1 · §2 | SC-001 / SC-002 |
| **A2** 产出按归约器汇合 | §2 | SC-002 |
| **A3** 目标不存在 ⇒ 明确报错 | §4 | SC-003 |
| 回归不破 | §3 | SC-004 |
| 混合调度可判定 | §5 | SC-005 |
| 上游对照 | §9 | SC-019 |

**2026-12-04 delta 闸口**

| 闸口 | 场景 | 判据 |
|---|---|---|
| 载体 / `goto` / L1 23 | §12.1 / §12.2 / §12.7 | SC-023 / SC-024 / SC-025 |
| timeout 携带 / 描述符 | §12.3 | SC-026 / SC-027 |
| `arg` 投影 / join | §12.4 / §12.5 | SC-027 |
| v1 owner / 无 v2 | §12.6 | SC-028 |
| 回溯登记 / 人工追认 | §12.8 | SC-029 |

> ✅ **2026-12-04 复核**：C18 用例已可跑（`harness/demo/graph_core.py` ⇒ **38/38 PASS**，退出码 0）；
> 历史 2026-11-14 的「不可跑」记录已关闭。本 feature 的等价验证仍在 §1（**手写图规格**）保留，
> 作为**同一形态 · 同一断言**的交叉核对。

---

## 1. ★ map-reduce 模式可运行（**验收判据 A1** · SC-001 · I-1 / I-2 / I-3）

```python
# tests/runtime/test_send_fanout.py（**示意**：实现阶段落盘）
from freegraph.contracts import Send
from freegraph.runtime import GraphSpec, NodeSpec, run_super_steps
from freegraph.runtime.channel import BinaryOperatorAggregate, LastValue

seen: list[dict] = []


def fanout(state):
    return [Send("worker", {"n": 1}), Send("worker", {"n": 2})]


def worker(state):
    seen.append(dict(state))
    return {"messages": [f"w{state['n']}"]}


spec = GraphSpec(
    channels={
        "messages": BinaryOperatorAggregate(lambda a, b: a + b),
        "count": LastValue(),
    },
    nodes={
        "fan": NodeSpec(subscribes=("count",), run=fanout),
        "worker": NodeSpec(subscribes=("count",), run=worker),
    },
    edges={"__start__": ("fan",), "fan": ("worker",), "worker": ("__end__",)},
)

result = run_super_steps(spec)

assert len(seen) == 2, seen                      # 执行次数 == Send 条数
assert seen[0] == {"n": 1} and seen[1] == {"n": 2}   # 各次入参逐字正确
assert sorted(result.state["messages"]) == ["w1", "w2"]
```

**期望**：目标被调用 **2** 次 · 入参分别是 `{"n": 1}` 与 `{"n": 2}` · 汇合通道 == `["w1","w2"]`。

---

## 2. 产出按归约器汇合 + **可复现**（**验收判据 A2** · SC-002 / SC-009 · I-7）

```python
# 同一份规格重复跑 ≥ 3 次 ⇒ 最终状态与执行序列逐项相等
runs = [run_super_steps(spec) for _ in range(3)]
assert runs[0].state == runs[1].state == runs[2].state
assert runs[0].executed == runs[1].executed == runs[2].executed
```

**期望**：三次**逐项相等**（⇒ 归并顺序**确定** ⇒ **上游任务序**：标准触发任务按目标节点名序 → fan-out 任务按产生者任务序 · `Send` 序号；标准任务全部在前）。

---

## 3. 没有 `Send` 时行为**一字不变**（SC-004 · 回归）

```bash
# 既有套件**零改动**全绿（绿基线：1184 passed / 4 skipped）
.venv/bin/python -m pytest -q
```

**期望**：**1184 + 新增用例** 全部通过 ⇒ 既有断言**一条不删**。

---

## 4. ★ 目标节点不存在 ⇒ **明确报错**（**验收判据 A3** · SC-003 / I-14 · V-19）

```python
import pytest

from freegraph.contracts import Send


def bad(state):
    return [Send("no-such-node", {"n": 1})]


spec = GraphSpec(
    channels={"count": LastValue()},
    nodes={
        "fan": NodeSpec(subscribes=("count",), run=bad),
        "worker": NodeSpec(subscribes=("count",), run=lambda s: {"count": 1}),
    },
    edges={"__start__": ("fan",), "fan": ("worker",), "worker": ("__end__",)},
)

with pytest.raises(ValueError) as excinfo:
    run_super_steps(spec)

message = str(excinfo.value)
assert "no-such-node" in message      # A3：消息指明目标节点名
assert "fan" in message                # 澄清轮 Q3 = A：同时点名产生者
```

**期望**：**显式失败**（`ValueError`）· 消息**同时点名产生者与目标** ⇒ **不静默丢弃**该 `Send`。

---

## 5. 混合调度可判定（SC-005 · I-5 · 裁定 5 的**按载体分列表**）

```python
# 载体 B（节点直接返回 list[Send]）+ 同一条静态边 ⇒ 标准触发被抑制 · 只被 Send 调用（Send 胜出）
calls: list[str] = []


def fan(state):
    return [Send("worker", {"n": 1}), Send("worker", {"n": 2})]


def worker(state):
    calls.append("custom")
    return {}


spec = GraphSpec(
    channels={"count": LastValue()},
    nodes={
        "fan": NodeSpec(subscribes=("count",), run=fan),
        "worker": NodeSpec(subscribes=("count",), run=worker),
    },
    edges={"__start__": ("fan",), "fan": ("worker",), "worker": ("__end__",)},
)
run_super_steps(spec)
assert calls == ["custom", "custom"]     # 2 次 · 全部自定义入参 · 无标准入参那次
```

⚠️ **载体 A（`Command(goto=[Send(…)])`）在同一场景下是「叠加」**（标准入参那次**照常发生**）
⇒ ⇒ **两条载体口径不同** ⇒ 迁移写法时**必须复查调用次数**（**DR-03**）。
⚠️ **多源屏障组（B7F4）不抑制**：若该目标同时是多源屏障组的目标，屏障组的**标准入参那次照常发生**
（**屏障语义优先** · FR-006 / SC-005 的例外）。

---

## 6. 一次返回里「既派发又写入」（上游同款 · SC-008 · I-6 · P-12）

```python
from freegraph.contracts import Command, Send
from freegraph.runtime import GraphSpec, NodeSpec, run_super_steps
from freegraph.runtime.channel import BinaryOperatorAggregate


def fan(state):
    return Command(
        goto=[Send("worker", {"n": 1}), Send("worker", {"n": 2})],
        update={"messages": ["from-fan"]},
    )


def worker(state):
    return {"messages": [f"w{state['n']}"]}


spec = GraphSpec(
    channels={"messages": BinaryOperatorAggregate(lambda a, b: a + b)},
    nodes={
        "fan": NodeSpec(subscribes=("messages",), run=fan),
        "worker": NodeSpec(subscribes=("messages",), run=worker),
    },
    edges={"__start__": ("fan",), "worker": ("__end__",)},
)
result = run_super_steps(spec)

assert sorted(result.state["messages"]) == ["from-fan", "w1", "w2"]
```

**期望**：**写入生效**（`from-fan`）与**派发生效**（`w1` / `w2`）两条断言**同时**成立（互不吞并）。

---

## 7. 失败信号与边界形态（SC-012 / SC-013 · V-15…V-21）

| 输入 | 期望 |
|---|---|
| 节点返回 `[]` | `TypeError`（空列表**无歧义**） |
| 节点返回 `[Send("w", {}), {"x": 1}]` | `TypeError`（两种列表语义**不得混谈**） |
| `Command(goto=[123])` | `TypeError`（`goto` 槽位的非法元素） |
| `Send(123, {})` | `TypeError`（`node` 类型非法） |
| `Send("", {})` | `ValueError`（空串） |
| `Send("__parent__", {})` | `NotImplementedError`（点名 `__parent__` + 「跨子图 `Send` 归 **B27F1（v1）** · 当前未实现」） |
| `Send("__start__", {})` / `Send("__end__", {})` | `ValueError`（哨兵不是可调用的节点） |

---

## 8. 结构纪律（SC-014 / SC-015 · 层纪律 + 导出面）

```bash
# ① L1 符号面 == 23（含 Send + TimeoutPolicy）· 门面 == 8 · runtime.__all__ == 23
.venv/bin/python -c "
import freegraph.contracts as c, freegraph.graph as g, freegraph.runtime as r
assert len(c.__all__) == 23 and 'Send' in c.__all__ and 'TimeoutPolicy' in c.__all__
assert len(g.__all__) == 8 and g.Send is c.Send
assert len(r.__all__) == 23
"
# ② 门禁：依赖 / 许可 / 导入图 / 出站 / 署名头
.venv/bin/python harness/scripts/gates/gate_G21_dependencies.py
.venv/bin/python harness/scripts/gates/gate_G25_import_graph.py
.venv/bin/python harness/scripts/gates/gate_G30_attribution.py
```

---

## 9. ★ 差分探针（**上游同款**的唯一可自动化判据 · SC-019 · **D-29…D-37 + D-145…D-147**）

> ⚠️ **编号（2026-12-04 修复）**：B13F1 已使用 **D-38…D-49**；本 feature delta 使用 **D-145…D-147**，
> 不要把 delta 场景写回 D-38…D-40。

```bash
# 上游已安装 ⇒ 真跑；上游缺席 ⇒ skip（非失败）
.venv/bin/python harness/scripts/diff_parity.py -v
# 或只跑本 feature 的场景
.venv/bin/python harness/scripts/diff_parity.py -k D-29
```

**期望**：**D-29 / D-30 / D-31 / D-33 / D-34 / D-36 / D-145 / D-146** 判词 **SAME**（**逐字一致**）·
**D-32** 判词 **STRICTER**（上游不抛错 · freegraph 抛错）· **D-35 / D-37 / D-147** 判词 **DIFF**
（上游无该形态 ⇒ 两侧各自断言）⇒ ⇒ **MUST NOT** 偶发红（写入顺序**确定**：上游
`apply_writes` 按任务路径排序 ⇒ **D-31 断言逐项顺序** · 实测 **E-11**）。

---

## 10. 人工验证（原则 V）+ **发起者追认**（SC-017 / SC-020）

```text
harness/verification/B11F1/manual-verification.md   ← 五段式 + 来源覆盖表（100%）
harness/verification/B11F1/acceptance.py             ← 机械层一键验收
```

⚠️ **追认文字 MUST 落在同一文件**：偏离登记 **X-1 / X-3 / X-6** + 破冻结面 **F-1…F-14**
（**唯一一次**历史追认）· **2026-12-04 增量**的 `TraceRecord.fanout` **13 → 14** / PR-15 由 **下游 B19F1** 追认
（B11F1 只登记契约，**不发起第二次追认**）⇒ **未追认前 MUST NOT 合入**（宪法 v1.8.0 / v1.9.0 ③）。
⚠️ **DR-03 MUST 在人工验证记录里显著写明**（两条载体的调用次数口径差异）。

---

## 11. 已知限制（**如实登记** · 勿当缺陷）

| # | 限制 | 归属 |
|---|---|---|
| **DR-01** | fan-out 任务的中断 id 按**节点名**派生 ⇒ 同节点 N 次调用可能**同 id** | **本 feature 修复**（T027/T034：任务级现场键 → TaskId；**T093/T095**：持久化 `task_id` = 标准节点名 / fan-out `节点名:TaskId`）· 与 **B10F1** 恢复口径对齐 |
| **DR-02** | **B11F1 交付时** fan-out 载荷**不落盘** ⇒ checkpoint 恢复后未执行的 fan-out 丢失；⚠️ **B13F1 F-3 起** `to_checkpoint` 含 `fanout`（存储仍归 B14F1） | **B14F1** |
| **DR-03** | 载体 A / 载体 B 的「与静态边并存」口径**不同** | 已写死（裁定 5）· 文档须显著说明 |
| **DR-04** | ~~`Send` 的可变性 / 哈希性 / `timeout` 与上游不同~~ **已关闭**（B1F1 2026-12-03） | **B1F1** 已交付；本 feature 只做运行期 / 导出 |
| **DR-05** | 条件边返回 `Send` 的运行期语义**未实现** | **B8F1** |
| **DR-06** | 静态中断点 × fan-out 的交互**已由 B13F1 裁定 8 收口**（任务粒度独立 / 挂起载荷空元组） | **B13F1** |
| **DR-07** | 描述符的落盘 / 第三方对接不在本 feature | **B19F1 / B20F1 / B20F2 / B21F1 / B35F1** |
| **DR-08** | `stream(mode="tasks")` **不内联**描述符（按 task_id join） | 有意边界；单路内联属 **B8F2** 增量 |
| **DR-09** | `TraceRecord` **13 → 14** 是 L5 字段追加 | **B19F1** 承接；**B19F1 追认（PR-15）**；B11F1 只登记契约 |
| — | 验收脚本的 C18 用例**历史不可跑**（构建器未接线） | ✅ **2026-12-04 复核**：B6F1 / B7F2 / B7F3 已交付，C18 **38/38 PASS**；历史登记关闭 |

---

## 12. 2026-12-04 增量验证（载体 · timeout · 描述符 · v1 owner）

> **状态**：§12.1 / §12.2 / §12.7 **现在可跑**（当前代码）；§12.3 / §12.4 / §12.5 待
> **T096 / T097 / T098 / T100**（以及 B19F1 的 `TraceRecord.fanout`）落地后转绿；当前代码尚未具备
> `_FanOutTask.timeout` / `TaskTraceMeta.fanout` / `_project_arg` / `_describe_fanout`。§12.6 是文本 / spec 核对。
> **运行期 fan-out 语义不变**；本节只验证 delta。

### 12.1 `Send` 载体（SC-023）

```python
from datetime import timedelta
from freegraph.contracts import Send, TimeoutPolicy

s = Send("worker", {"n": 1})
s.arg = {"n": 2}                         # 可变（不抛 FrozenInstanceError）
assert hash(Send("w", 1)) == hash(Send("w", 1))
assert Send("w", 1, timeout=1.5).timeout == TimeoutPolicy(run_timeout=1.5)
assert Send("w", 1, timeout=timedelta(seconds=0.5)).timeout.run_timeout == 0.5
try:
    hash(Send("w", [1]))                 # arg 不可哈希 ⇒ hash 失败
except TypeError:
    pass
else:
    raise AssertionError("expected TypeError")
assert repr(Send("w", 1)) == "Send(node='w', arg=1)"   # timeout is None 时不显示
```

### 12.2 `Command.goto` 缺省 / 三值（SC-024）

```python
from freegraph.contracts import Command

assert Command().goto == ()
assert Command(update={}).goto == ()
assert Command(goto=None).goto is None
assert Command(goto=()).goto == ()
# 运行期四者同为「不跳转」；由 B9F1 的既有用例保证
```

### 12.3 fan-out 任务携带 timeout（SC-026）

> **待 T096 / T097**：任务的 `_FanOutTask` / 描述符 **携带** `timeout`；当前代码尚未落地。
> `TraceRecord.fanout` 字段在 T097 + B19F1 落地后由 §12.3b 验证。
> ⚠️ **本版只携带、不执行**：`Send.timeout` 的计时 / 取消归 **B29F1（v1）**；在 B29F1 落地前，传入 `timeout`
> **不会**让任务提前超时，**不得**据此做业务断言。

```python
from freegraph.contracts import Send
from freegraph.runtime import GraphSpec, NodeSpec, run_super_steps

def fan(state):
    return [Send("worker", {"n": 1}, timeout=1.5), Send("worker", {"n": 2})]

def worker(state):
    return {}

spec = GraphSpec(
    channels={"count": __import__("freegraph.runtime.channel", fromlist=["LastValue"]).LastValue()},
    nodes={
        "fan": NodeSpec(subscribes=("count",), run=fan),
        "worker": NodeSpec(subscribes=("count",), run=worker),
    },
    edges={"__start__": ("fan",), "fan": ("worker",), "worker": ("__end__",)},
)
result = run_super_steps(spec)
# 待 T096/T097 + B19F1 落地后：从 sink / result 的任务元数据断言
# task0.timeout == TimeoutPolicy(run_timeout=1.5) 且 task1.timeout is None
```

**§12.3b（B19F1 后）**：注入一个实现 `on_trace_record` 的 sink；断言 fan-out 任务的
`record.fanout["timeout"]` 非 `null`、`record.fanout["producer_task_id"]` / `target` / `send_index` 齐备、
`json.dumps(record.to_jsonable())` 成功。

### 12.4 `arg` 投影（SC-027）

> **状态**：伪代码 / 行为口径示意；可执行实现与测试待 **T098 / T100**。

```python
# 伪代码：投影函数为内部实现；此处只断言行为口径
class Weird:
    def __repr__(self) -> str:
        return "<Weird>"

arg = {"n": 1, "obj": Weird(), "set": {3, 1, 2}}
# 投影后：{"n": 1, "obj": "<Weird>", "set": [1, 2, 3]}（set 按 (type, repr) 排序）
# 循环引用 / 超深 ⇒ repr 兜底，不抛错
# 运行期目标节点仍收到原 arg 对象（`seen[0] is arg`）
```

### 12.5 stream join 公式（SC-027 · I-EXPORT-4）

> **状态**：公式 / 注释示意；L2 侧可执行断言待 **T100**，跨 feature 段待 **T107**。

```python
# 本地段（L2 · B11F1 / T100）只断言 L2 侧：
# 标准任务：PregelTask.name == PregelTask.path[0]
# fan-out 任务：本地任务标识 == f"{PregelTask.name}:{PregelTask.path[-1]}"
# ⚠️ PregelTask.id 不是持久化 task_id；不得直接比较
# 跨 feature 段（B19F1 落地后由 T107 集成测试判定）：
# TraceRecord.task_id == 上述本地任务标识；TraceRecord.id 的 superstep 前缀规则见 I-EXPORT-4
```

### 12.6 v1 owner / 无 v2 核对（SC-028）

```bash
# 现行 norm 条款（§A Q1–Q5 / FR-020 / FR-031 / FR-032 / §E）不得有「runtime 能力留给 v2」；
# 历史基线 / 历史注记 / 「不得写 v2」的告诫句不计（以 §H 现行判据与 §G 冲突对照表为准）
grep -n "v2" specs/b11f1-send-fanout/spec.md
grep -n "GAP-1\|GAP-2\|GAP-3\|GAP-4\|GAP-5" specs/b11f1-send-fanout/spec.md
```

期望：GAP-1 → **B29F1** · GAP-2 → **B27F1** · GAP-3 → **B30F1** · GAP-4 → **B34F1** ·
GAP-5 → **B35F1(+B21F1)**。

### 12.7 结构面（SC-025）

```bash
.venv/bin/python -c "
import freegraph.contracts as c, freegraph.graph as g, freegraph.runtime as r
assert len(c.__all__) == 23 and 'Send' in c.__all__ and 'TimeoutPolicy' in c.__all__
assert len(g.__all__) == 8 and g.Send is c.Send
assert len(r.__all__) == 23
"
```

### 12.8 人工验证记录（SC-029）

`harness/verification/B11F1/manual-verification.md` 追加：
- Q1–Q8 的拍板结果；
- `TraceRecord` **13 → 14** 的**下游 owner（B19F1）追认状态**（PR-15；B11F1 只登记，不发起第二次追认）；
- v1 缺口 owner（GAP-1…GAP-5）；
- 本轮对 `src/**` / `tests/**` / `tasks.md` 的 delta 改动清单（实现轮后）。
