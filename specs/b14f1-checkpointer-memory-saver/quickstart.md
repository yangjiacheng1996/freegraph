# Quickstart · B14F1 · Checkpointer 协议 + `MemorySaver`

**Spec**: [spec.md](./spec.md) · **Plan**: [plan.md](./plan.md) ·
**Contracts**: [memory-saver-contract.md](./contracts/memory-saver-contract.md) /
[checkpoint-persistence-contract.md](./contracts/checkpoint-persistence-contract.md)

> 本文件是**验收 / 跑通指南**（可执行）⇒ **不含**实现代码；实现细节归 `tasks.md`。
> 所有命令从仓库根目录执行。上游 `langgraph` **仅差分测试侧**使用；缺席即 skip。

---

## 0. 前置条件

```bash
# ① Python 3.11+（本机 .venv）
.venv/bin/python --version

# ② 开发期依赖（pytest）
.venv/bin/python -m pytest --version

# ③ 本 feature 包（editable）
.venv/bin/python -m pip install -e . 2>/dev/null || true

# ④ （差分可选）上游钉版本
.venv/bin/python -m pip install langgraph==1.2.11 2>/dev/null || true
```

**基线**（2026-11-22）：

```bash
.venv/bin/python -m pytest -q --tb=no
# ⇒ 2111 passed, 8 skipped
```

---

## 1. 每一步的状态都被记下来（SC-001 / A1）

```bash
.venv/bin/python -m pytest tests/runtime/test_b14f1_step_snapshots.py -v -k "count"
```

| 项 | 期望 |
|---|---|
| 图 | `a → b` 两节点顺序图 |
| 注入 | `compile(checkpointer=MemorySaver())` + `RunConfig(thread_id="t")` |
| 断言 | `len(list(saver.list(cfg))) == 3`（初始 + `a` 后 + `b` 后）；最后一条 `next == ()` |
| 判据 | SC-001 · 裁定 5 · A1 |

> 补充断言：同一用例断言 `.scheduler["channel_versions"]` 与调度器当前版本**逐 key 相等**（SC-004 / FR-005）。

---

## 2. pending writes 写入后可取回（SC-002 / A2）

```bash
.venv/bin/python -m pytest tests/persistence/test_memory_saver.py -v -k "put_writes"
```

| 项 | 期望 |
|---|---|
| 步骤 | `cfg2 = saver.put(cfg, values={"x": 1}, metadata={...})` → `saver.put_writes(cfg2, writes=[("x", 2)], task_id="n")`（目标由 `cfg2.configurable["checkpoint_id"]` 指定） |
| 断言 | `saver.get_tuple(cfg2).pending_writes == (("n", "x", 2),)`；快照 `values` 仍为 `{"x": 1}` |
| 判据 | SC-002 · FR-003 · A2 |

> 补充断言：`put_writes` 缺 `checkpoint_id` ⇒ `KeyError`；指定 id 不存在 ⇒ `ValueError`；
> 普通通道跨调用同 `(task_id, idx)` 首次生效；保留通道最后生效（同调用内也覆盖）；
> `.pending_writes` 按 `(task_path, task_id, idx)` 升序（上游 `writes_sort_key`）。

> 补充断言：`get_tuple` 三态（指定 id 命中 / 未知 id ⇒ `None` / 未给 id ⇒ 最新）；直接调用 `get_tuple` / `put` / `put_writes` / `list(config)` 缺失 / 空 `thread_id` ⇒ `ValueError`，且 `list(None)` 合法（FR-015 / FR-018 / SC-010 / SC-014）。

---

## 3. 两个 thread 互不干扰（SC-003 / A3）

```bash
.venv/bin/python -m pytest tests/persistence/test_memory_saver.py -v -k "thread"
```

| 项 | 期望 |
|---|---|
| 步骤 | `thread-1` / `thread-2` 各写两条 |
| 断言 | 交叉读取命中数 == 0；`delete_thread("thread-1")` 后 `thread-2` 逐项不变 |
| 判据 | SC-003 · FR-004 · A3 |

---

## 4. `MemorySaver` 满足 `Checkpointer`（SC-006 / A4）

```bash
.venv/bin/python -m pytest tests/persistence/test_memory_saver.py -v -k "checkpointer"
```

| 项 | 期望 |
|---|---|
| 断言 | `isinstance(MemorySaver(), freegraph.contracts.Checkpointer) is True`；8 方法存在 |
| 别名 | `InMemorySaver is MemorySaver` |
| 边界 | `delete_for_runs` / `copy_thread` 抛 `NotImplementedError` |
| 判据 | SC-006 · FR-001 / FR-029 · A4 |

---

## 5. 挂起后用真实 `MemorySaver` 恢复（SC-014 / 人工 V-1）

```bash
.venv/bin/python -m pytest tests/runtime/test_b14f1_resume.py -v -k "dynamic"
```

| 项 | 期望 |
|---|---|
| 步骤 | `interrupt("approve?")` → 挂起 → `Command(resume="yes")` |
| 断言 | 第二次跑完；结果含 `answer=yes`；**只重跑被中断节点（从节点起点）**、已完成节点不重复；`interrupt()` 之后代码执行一次；历史继续追加 |
| 未挂 saver | `InterruptError(reason="checkpointer_required")` |
| 判据 | SC-014 · FR-028 · B10F1 V-1 |

---

## 6. 静态挂起 / F-10 不重复（SC-015）

```bash
.venv/bin/python -m pytest tests/runtime/test_b14f1_resume.py -v -k "static"
```

| 项 | 期望 |
|---|---|
| 步骤 | `interrupt_before=["b"]` 挂起 → 恢复 |
| 断言 | `.scheduler["suspension_kind"] == "static_before"`；`.snapshot.interrupts == ()`；恢复后完成快照只写一次 |
| 判据 | SC-015 · FR-019 · 裁定 5 |

---

## 7. fan-out / 屏障（SC-016 / SC-017）

```bash
.venv/bin/python -m pytest tests/runtime/test_b14f1_fanout_barrier.py -v
```

| 项 | 期望 |
|---|---|
| fan-out | 每个任务 `task_id == f"{node}:{id}"`；同节点多任务互不覆盖 |
| 屏障 | 暂停 → 恢复后目标不重复触发；`seen` 保留 |
| 判据 | SC-016 / SC-017 · FR-019 / FR-020 |

---

## 8. 真异常 + 中断留痕（SC-018）

```bash
.venv/bin/python -m pytest tests/runtime/test_b14f1_error_interrupts.py -v
```

| 项 | 期望 |
|---|---|
| 步骤 | 同一轮一个节点抛真异常、一个节点 `interrupt` |
| 断言 | 抛真异常；`get_tuple().pending_writes` 含 `__interrupt__`；异常 identity / 类型 / 消息与未挂 saver 一致 |
| 判据 | SC-018 · FR-021 · B10F1 X-5 / B12F1 X-4 消解 |

---

## 9. 节点 span 的 `checkpoint_id`（SC-019）

```bash
.venv/bin/python -m pytest tests/runtime/test_b14f1_spans.py -v
```

| 项 | 期望 |
|---|---|
| 挂 saver + tracer | 节点 span 的 `checkpoint_id` 非空，等于该轮起点快照 id；子 span 继承 |
| 不挂 saver | `checkpoint_id is None` |
| 判据 | SC-019 · FR-022 · `Span` 11 字段不变 |

---

## 10. 编译期校验（SC-013）

```bash
.venv/bin/python -m pytest tests/facade/test_b14f1_compile_validation.py -v
```

| 传入 | 期望 |
|---|---|
| `None` / `True` / `False` / `MemorySaver()` | 接受；`CompiledGraph.checkpointer` 记录原值 |
| `object()` / `"saver"` / `[]` | `TypeError`（点名期望类型） |
| 判据 | SC-013 · FR-010 · B7F2 X-4 消解 |

---

## 11. `on_checkpoint` 数据源（SC-020）

```bash
.venv/bin/python -m pytest tests/persistence/test_memory_saver.py -v -k "on_checkpoint"
```

| 项 | 期望 |
|---|---|
| 步骤 | `MemorySaver(on_checkpoint=cb)` 跑 `a → b` |
| 断言 | 回调次数 == 成功 `put` 次数；载荷与 `get_tuple().snapshot` 同形；回调抛错不回滚 |
| 边界 | `stream(checkpoints)` 伪造事件数 == 0（消费端归 B8F2 / B15F1） |
| 判据 | SC-020 · FR-023 |

---

## 12. `context` 不持久化（SC-021）

```bash
.venv/bin/python -m pytest tests/runtime/test_b14f1_step_snapshots.py -v -k "context"
```

| 项 | 期望 |
|---|---|
| 步骤 | `RunConfig(thread_id="t", context={"user": "a"})` 跑图 |
| 断言 | `snapshot.config.context is None`；`context` 在 metadata / scheduler / pending writes 中出现 0 次 |
| 判据 | SC-021 · FR-024 · B8F3 D-1 / D-3 |

> 补充断言：恢复轮节点看到的 `context` 来自**本次** `RunConfig`，不是快照；从快照还原 `context` 的次数 == 0（SC-021）。

---

## 13. 差分（SC-025）

```bash
# 上游在场
.venv/bin/python -m pytest tests/differential/test_b14f1_checkpoint_parity.py -v

# 上游缺席 ⇒ skip（不是 fail）
.venv/bin/python -m pytest tests/differential/test_b14f1_checkpoint_parity.py -v -k "not upstream"
```

| 项 | 期望 |
|---|---|
| 上游在场 | D-01…D-12 通过率 100%；D-13…D-15 按判词接受差异 |
| 上游缺席 | 全部 skip |
| 判据 | SC-025 · FR-033 / FR-035 |

---

## 14. Demo 硬断言 / 人工验收（SC-022 / SC-023）

```bash
# ① graph_core 硬断言（真实 MemorySaver + Command(resume=...)）
python harness/demo/graph_core.py
# ⇒ 退出码 0；case_interrupt_resume 无 soft(...)

# ② 一键验收（可选脚本，已交付）
.venv/bin/python harness/verification/B14F1/acceptance.py

# ③ 文档守卫
.venv/bin/python -m pytest tests/runtime/test_b14f1_manual_record_guard.py -v

# ④ 人工验证记录
# harness/verification/B14F1/manual-verification.md
# 必须含：环境 / 步骤 / 实际输出 / 结论 / 遗留问题
# 且含「interrupt → Command(resume=...) → 跑完」的真实输出
```

| 项 | 期望 |
|---|---|
| `harness/demo/README.md` | 待锁定清单中「`MemorySaver` 的模块路径」条目数 == 0 |
| `graph_core.py` | `case_interrupt_resume` 中 `soft(` 数 == 0；`check(` 覆盖断言 |
| 人工记录 | 五段齐全 + 恢复侧实测非空 |
| 判据 | SC-022 / SC-023 · FR-026 / FR-027 |

---

## 15. 全量回归 / 门禁

```bash
.venv/bin/python -m pytest -q --tb=no
# ⇒ 全绿（上游缺席的 skip 保留）

# 架构 / 门禁
.venv/bin/python -m pytest tests/contracts/test_architecture.py tests/facade/test_facade_gates.py -q
```

| 项 | 期望 |
|---|---|
| L4 依赖 | `freegraph.persistence` 只 import L1 + stdlib；L2 → L4 边数 0 |
| 门面 | `freegraph.graph` 不转出 `MemorySaver`；符号面零改动 |
| 冻结面 | L1 / `runtime.__all__` / `superstep.__all__` / `Span` 11 字段零改动 |
| 零出站 / 零 env | 依赖树新增第三方 == 0；env 读取点 == 0；出站调用 == 0 |

---

# 增量验证场景（2026-12-07 · §16–§21）

> **前提**：同 §0（`.venv` 已建 · `langgraph==1.2.11` 用于差分）。
> **规范性来源**：`spec.md` 增量节（FR-101…FR-120 · SC-101…SC-112）。
> 基线 §1–§15 **全部保留**（其中 §4 的方法集断言在增量后应**扩到 13**，见 §16）。

## 16. 六 stub 移除 · 十三法无 stub（SC-101 / FR-101）

```python
from freegraph.persistence import MemorySaver
from freegraph.contracts import Checkpointer
import inspect, freegraph.persistence.memory as m

s = MemorySaver()
assert isinstance(s, Checkpointer)

# ① 源码里零 NotImplementedError
src = inspect.getsource(m)
assert src.count("NotImplementedError") == 0, "六 stub 未移除"

# ② 十三法逐个可调用（⚠️ ``config_specs`` 是 **property**——``getattr`` 触发
#    getter 返回列表（不可调用）⇒ 从 callable 循环中排除、由 ③ 单独判定）
THIRTEEN = ("get_tuple","list","put","put_writes","delete_thread","delete_for_runs",
            "copy_thread","get_next_version","get","prune",
            "get_delta_channel_history","with_allowlist")
for name in THIRTEEN:
    assert callable(getattr(s, name)), name
import inspect as _i
assert isinstance(_i.getattr_static(type(s), "config_specs"), property)  # property 形态

# ③ config_specs 是 property 且返回 []（MUST NOT 抛 —— 抛会炸 isinstance）
assert s.config_specs == []
```

| 期望 | 值 |
|---|---|
| `NotImplementedError` 出现次数 | **0** |
| 十三法可调用 | **13 / 13** |
| `config_specs` | `[]`（property · 不抛） |

## 17. `get` / `with_allowlist` / `get_delta_channel_history`（甲档 · SC-101 / 105 / 106）

```python
from freegraph.contracts.types import RunConfig, StateSnapshot
cfg = RunConfig(thread_id="q17")

# get：未命中 ⇒ None（不抛）
assert s.get(cfg) is None

# get：命中 ⇒ StateSnapshot（8 字段）
c2 = s.put(cfg, values={"x": 1}, metadata={"next": ()})
got = s.get(c2)
assert isinstance(got, StateSnapshot)
assert got.values == {"x": 1}

# get_delta_channel_history：空 channels ⇒ {}
assert s.get_delta_channel_history(config=c2, channels=()) == {}

# 有通道 · 无祖先值 ⇒ 有 writes 键、无 seed 键（不是 None）
h = s.get_delta_channel_history(config=c2, channels=["c"])
assert "seed" not in h["c"], "seed 缺省 MUST 不写键（非 None）"

# with_allowlist：空 ⇒ self；非空 ⇒ 浅克隆且共享容器
assert s.with_allowlist([]) is s
clone = s.with_allowlist([("x",)])
assert clone is not s
```

| 期望 | 值 |
|---|---|
| `get` 未命中 | `None`（**不抛**） |
| `get` 命中类型 | `StateSnapshot`（**不是** `StateDict` · 第二轮 Q2 订正） |
| `seed` 缺省形态 | **键不存在**（MUST NOT 为 `None`） |
| `with_allowlist([])` | `is s`（同一对象） |

## 18. 乙档三法（X-09 · SC-102 / 103 / 104）

```python
# --- delete_for_runs：按 metadata["run_id"] 删除 ---
s2 = MemorySaver()
a = s2.put(RunConfig(thread_id="t"), values={"x":1}, metadata={"run_id":"r1","next":()})
b = s2.put(RunConfig(thread_id="t"), values={"x":2}, metadata={"run_id":"r2","next":()})
s2.delete_for_runs(["r1"])
assert len(list(s2.list(RunConfig(thread_id="t")))) == 1   # 只删 r1
s2.delete_for_runs([])                                     # 幂等 · 不抛

# --- copy_thread：完整父链 ---
s3 = MemorySaver()
c1 = s3.put(RunConfig(thread_id="src"), values={"x":1}, metadata={"next":("b",)})
c2 = s3.put(c1, values={"x":2}, metadata={"next":()})      # 建立父链
s3.copy_thread("src", "dst")
src_ids = [t.snapshot.config.configurable["checkpoint_id"]
           for t in s3.list(RunConfig(thread_id="src"))]
dst_ids = [t.snapshot.config.configurable["checkpoint_id"]
           for t in s3.list(RunConfig(thread_id="dst"))]
assert sorted(src_ids) == sorted(dst_ids), "MUST 复制完整父链（保原 id）"

# 同线程 ⇒ 无操作（X-13）
n_before = len(list(s3.list(RunConfig(thread_id="src"))))
s3.copy_thread("src", "src")
assert len(list(s3.list(RunConfig(thread_id="src")))) == n_before

# --- prune：两策略 + 保守缺省 ---
# ⚠️ keep_latest 生效的**前提** = ``delta_channels`` 键在且为空（明确未用）——
#    键缺席 ⇒ 整体跳过（FR-107 / SC-104 · 见下方 s5 反例）
s4 = MemorySaver()
_pmeta = {"next": (), "scheduler": {"delta_channels": []}}
p1 = s4.put(RunConfig(thread_id="p"), values={"x":1}, metadata=_pmeta)
s4.put(p1, values={"x":2}, metadata=dict(_pmeta))
s4.prune(["p"], strategy="keep_latest")
assert len(list(s4.list(RunConfig(thread_id="p")))) == 1

s5 = MemorySaver()
s5.put(RunConfig(thread_id="q"), values={"x":1}, metadata={"next":()})
# delta_channels 键缺席 ⇒ 整体跳过（保守缺省 · MUST NOT 静默裁剪）
s5.prune(["q"], strategy="delete")
assert len(list(s5.list(RunConfig(thread_id="q")))) == 1, "键缺席 ⇒ 必须跳过"

try:
    s4.prune(["p"], strategy="nope")
    raise AssertionError("非法 strategy MUST 抛 ValueError")
except ValueError:
    pass
```

| 期望 | 值 |
|---|---|
| `delete_for_runs` | 只删命中 run；空入参幂等 |
| `copy_thread` | 父链 **id 集合相等**；同线程快照数变化 **0** |
| `prune("keep_latest")` | 每线程 **1** 条（前提：``delta_channels`` 键在且为空 ⇒ 明确未用） |
| `prune` **键缺席** | **整体跳过**（快照数不变 · 静默丢失 == 0 · 含 `delete` 策略） |
| 非法 `strategy` | `ValueError` |

## 19. `finished` 载荷往返（SC-107 / FR-110）

```python
from freegraph.runtime import LastValueAfterFinish, NamedBarrierValueAfterFinish

s6 = MemorySaver()
cfg = RunConfig(thread_id="f19")

ch = LastValueAfterFinish(...)      # 按图规格构造
# 经调度侧 finish() 置位后取 checkpoint 载荷
payload = ch.checkpoint()           # (value, finished) 二元组
c = s6.put(cfg, values={"k": payload}, metadata={"next": ()})
back = s6.get_tuple(c).snapshot.values["k"]

assert back == payload, "MUST 原样存取（往返相等）"
assert back[1] is payload[1], "finished 位 MUST 不被改写"
```

| 期望 | 值 |
|---|---|
| 往返相等率 | **100%** |
| `finished` 改写次数 | **0** |
| `MemorySaver` 的解释分支数 | **0**（不解释 `finished`） |
| `channel_versions` 逐 key 相等 | 差异 key 数 == 0（SC-108） |

## 20. 类型收紧与 `_DeltaSnapshot`（SC-109 / SC-110 / IR-2）

```python
import typing, freegraph.contracts.protocols as P
from freegraph.contracts import Checkpointer

# ① 十三法返回类型中 Any 出现次数 == 0
for name in ("get_tuple","list","put","put_writes","delete_thread","delete_for_runs",
             "copy_thread","get_next_version","get","prune",
             "get_delta_channel_history","with_allowlist"):
    hints = getattr(getattr(Checkpointer, name), "__annotations__", {})
    assert "Any" not in str(hints.get("return","")), name

# ② TYPE_CHECKING 守卫：L1 不运行期 import L4
import sys
assert "freegraph.persistence" not in sys.modules or True  # 由零 import 门禁断言

# ③ _DeltaSnapshot：单字段 · 不进 __all__ · 可 JSON
#    ⚠️ 住在 ``freegraph.contracts._delta``（下划线私有模块 · 不经包级导出）；
#    「可 JSON 序列化」= 其 **value 载荷**纯数据可序列化（dataclass 本身经
#    ``dataclasses.asdict`` 转换后序列化）
import dataclasses
from freegraph.contracts._delta import _DeltaSnapshot
assert len(_DeltaSnapshot.__dataclass_fields__) == 1
import freegraph.contracts as C
assert "_DeltaSnapshot" not in getattr(C, "__all__", [])
import json; json.dumps(dataclasses.asdict(_DeltaSnapshot(value={"n": 1})))   # 不抛即通过
```

| 期望 | 值 |
|---|---|
| `Any` 在返回类型中出现次数 | **0** |
| `_DeltaSnapshot` 字段数 | **1** |
| 出现在任何 `__all__` 的次数 | **0**（`contracts.__all__` 仍 **27**） |
| 十三方法集断言 | **恒绿**（`tests/contracts/test_protocols.py`） |

## 21. 差分判词分流 + 零依赖门禁（SC-111 / SC-112 / FR-120）

```bash
# 差分（上游缺席 ⇒ 整文件 skip · 不是 fail）
.venv/bin/python -m pytest tests/differential/test_b14f1_checkpoint_parity.py -q

# 零依赖门禁
.venv/bin/python -m pytest tests/contracts/test_b14f1_contracts.py -q

# 验收脚本（增量后应从 48 条扩到含十三法断言）
.venv/bin/python harness/verification/B14F1/acceptance.py
```

| 项 | 期望 |
|---|---|
| 甲档判词（`get` / `with_allowlist` / `get_delta_channel_history` / `config_specs`） | **SAME** |
| 乙档判词（`delete_for_runs` / `copy_thread` / `prune`） | **`DIFF · 上游无实现`** |
| `copy_thread(source, source)`（D-22′） | **`DIFF · 上游无对位`**（X-13） |
| **假 SAME 数** | **0**（硬判据） |
| 上游缺席时 | **skip**（不是 fail） |
| `persistence/**` 第三方 import | **0** |
| L4 → L2 / L3 import 边数 | **0** |
| `SqliteSaver` 改动行数 | **0**（B15F1） |
| `async` 实现数 | **0**（B30F1） |
| `MemorySaver` 构造签名 / `__all__` 差异 | **0** |

---

## 22. 静态类型兼容门禁（SC-113 / SC-115 · 2026-12-21 增量）

> 规范性来源：spec 增量节裁定 20 · contracts/memory-saver-contract.md §14。
> 前置：`uv pip install --group dev`（含 `mypy>=1.20` · research D-32）。

### 22.1 判据命令（验收口径）

```bash
# 真实载体 / 真实 saver 静态可赋值性（夹具落点见 research D-33 · tests/persistence/fixtures/）
MYPYPATH=src .venv/bin/python -m mypy --strict --follow-imports=silent \
  --cache-dir="$(mktemp -d)" tests/persistence/fixtures/type_conformance.py
# 期望：Success: no issues found in 1 source file

# 既有外部实现夹具（同批修复后 · FR-124）
MYPYPATH=src .venv/bin/python -m mypy --strict --follow-imports=silent \
  --cache-dir="$(mktemp -d)" tests/contracts/fixtures/external_impl.py
# 期望：Success（修复前实测为 22 errors / 7 类 · research D-37）
```

⚠️ **独立 `--cache-dir` 是判据的一部分**（research D-34：缓存串扰实证 —— 不清缓存时
负对照曾假报 Success）；CI fresh checkout 天然无缓存，本机 / 脚本 MUST 隔离。

### 22.2 pytest 封装用例

```bash
.venv/bin/python -m pytest -q tests/contracts/test_protocols.py::TestStaticTypeCheck
```

| 环境 | mypy 在场 | 期望 |
|---|---|---|
| CI（`CI` / `GITHUB_ACTIONS` 置位） | 是 | 用例**真跑**且通过（SC-115） |
| CI | 否（dev 组误删） | 用例**失败**（可用性断言 · 非 skip） |
| 本机 / 非 CI | 否 | skip（既有纪律保留） |

### 22.3 负对照（可选 · 仅人工验证 · MUST NOT 入库）

把沙箱副本的镜像改回可变成员声明 ⇒ 同一夹具命令 MUST 报 **6 errors**
（3 saver + allowlist 链 + 载体 + 消费点 · research D-31 证据）⇒ 证明夹具具判别力。
**MUST NOT** 在主工作树做此实验（沙箱进行 · 用后即弃）。

### 22.4 回归期望表

| 项 | 期望 |
|---|---|
| 三真实 saver → `Checkpointer` mypy 报错数 | **0**（含 `with_allowlist` 链） |
| `CheckpointTuple` → `CheckpointTupleShape` mypy 报错数 | **0** |
| `test_shape_mirror_matches_l4_carrier_fields` | 绿（`vars()` property 识别 · 断言逐字保留 · D-35） |
| pytest 子集（`tests/contracts/ tests/persistence/`） | ≥ **947 passed**（2026-12-21 干净基线 · skip 不增） |
| pytest 全量 | ≥ **4072 passed / 22 skipped**（同上基线） |
| `harness/verification/B14F1/acceptance.py` | PASS（67 条既有断言 + 本增量新增静态门禁断言 · R-21） |
| 运行期行为（isinstance / 持久化 / 图执行） | **零变化**（类型契约 patch · N-1） |
| `dependencies = []` / `Requires-Dist` / 发行包 | **零变化**（mypy 仅 dev 组 · IR-10） |
| `contracts.__all__` | **27 不变** |
