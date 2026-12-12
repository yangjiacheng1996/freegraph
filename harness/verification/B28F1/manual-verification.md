# B28F1 人工验证记录 · `defer` 全局 finalizer（`defer=True` 兑现 · 去告警）

**Feature**: B28F1（COMPAT 串行步 16 · v1 圆满清单）
**规格**: `specs/b28f1-defer-global-finalizer/spec.md`
**记录日期**: 2026-12-12
**验收脚本**: `harness/verification/B28F1/acceptance.py`（A1…A6）

---

## 1. 验证环境

| 项 | 值 |
|---|---|
| 日期 | 2026-12-12 |
| Python | 3.11（`.venv`） |
| freegraph | 源码树（本 feature 分支 `b28f1-defer-global-finalizer`） |
| 上游对照 | `langgraph` **1.2.11**（`.venv` 实装 · `importlib.metadata` 复核） |
| 平台 | Linux |
| 环境变量 | 干净环境（无 `LANGSMITH_*` / `LANGCHAIN_*` · 零 env 红线） |
| 网络 | 验证全程**零出站**（脚本化场景无模型调用 · G27 口径：无第一个非标准库帧出站） |

## 2. 验证步骤

### 2.1 机械层一键验收（A1…A6）

```bash
.venv/bin/python harness/verification/B28F1/acceptance.py
```

判据映射：A1 静默门（FR-001/002 · SC-001）· A2 join/屏障（FR-003 · SC-002）·
A3 Send 直触发（FR-004 · SC-003）· A4 `finished` 位承接（FR-005 · SC-005）·
A5 去告警 + metadata（FR-006/007 · SC-004）· A6 边缘语义 + 冻结面（FR-008/009 ·
SC-006/007）。

### 2.2 全量回归 + 差分

```bash
.venv/bin/python -m pytest tests/ -q
.venv/bin/python -m pytest tests/differential/ -k b28f1 -q   # D-01…D-12 与上游对拍
```

### 2.3 quickstart 冒烟

`specs/b28f1-defer-global-finalizer/quickstart.md` §1（部分分支 + defer 核心语义）。

### 2.4 fake 轮（脚本化确定性场景）

本 feature **无模型依赖** ⇒ fake 轮 = 脚本化确定性 defer 场景（4 场景 ·
节点函数为确定性 fake · 无真实模型调用）——转录见 §3.4。

### 2.5 真实模型轮

本 feature **无模型依赖**（defer 是纯 runtime 语义 · 不涉及消息/模型）⇒
真实模型轮**不适用**（显式登记 · MUST NOT 静默择一）；替代口径 = §2.4 fake 轮
+ §2.1/§2.2 机械层与差分全绿。

### 2.6 SC-008 门禁

```bash
.venv/bin/python -c "import tomllib; ..."   # dependencies == []
.venv/bin/python -c "import freegraph.runtime as rt; assert len(rt.__all__) == 32"
git diff --stat THIRD_PARTY_NOTICES          # 不变
```

## 3. 实际输出

### 3.1 机械层一键验收（2026-12-12 实跑）

```text
==============================================================================
B28F1 人工验收（defer 全局 finalizer）
==============================================================================
[PASS] A1   defer 全局静默门兑现（FR-001/002 · SC-001）
       6 passed in 0.62s
[PASS] A2   多源汇合 defer 语义（FR-003 · SC-002）
       11 passed in 0.65s
[PASS] A3   Send 直触发例外（FR-004 · SC-003）
       8 passed in 0.63s
[PASS] A4   `finished` 位承接核验（FR-005 · SC-005）
       8 passed in 0.28s
[PASS] A5   去告警 + metadata 保持（FR-006/007 · SC-004）
       4 passed in 0.08s
[PASS] A6   边缘语义 + 冻结面（FR-008/009 · SC-006/007）
       17 passed in 0.24s
------------------------------------------------------------------------------
总闸口 6 · 失败 0 · 跳过 0 ⇒ **PASS**
==============================================================================
```

### 3.2 全量回归（2026-12-12 实跑 · 终验轮）

```text
3364 passed, 9 skipped, 16 warnings in 154.11s
```

（基线 3298 passed, 9 skipped ⇒ 净增 66 项 B28F1 测试全绿 · **零回退**；
守卫测试 `test_b28f1_manual_record_guard.py` 6/6 绿 —— 本记录落盘后运行。）

### 3.3 quickstart §1 冒烟（实跑）

```text
quickstart §1 冒烟通过: ['fan', 'a', 'd']
```

（`d` 在部分分支场景下仍于全图静默后执行一次 · 零告警 —— `simplefilter("error")`
下全程无告警抛出。）

### 3.4 fake 轮转录（脚本化确定性场景 · 实跑）

```text
=== 场景 1：部分分支 + defer（核心语义）===
场景 1 结果: ['fan', 'a', 'd']
=== 场景 2：Send 直触发 defer 节点 ===
场景 2 结果: ['d']
=== 场景 3：Command(goto=defer) 被静默门推迟 ===
场景 3 结果: ['b1', 'r', 'b2', 'd']
=== 场景 4：defer + checkpoint + interrupt/resume ===
场景 4 第一次（挂起）: log = [] | __interrupt__ = True
场景 4 恢复后: ['x:go', 'd']
=== fake 轮全部场景通过 ===
```

（场景 3 事件序 `['b1', 'r', 'b2', 'd']` 与上游判别探针 **P3** 逐字一致 ·
场景 2 与 **P2** 一致。）

### 3.5 SC-008 门禁（实跑）

```text
dependencies == [] ✓
runtime.__all__ == 32 ✓
THIRD_PARTY_NOTICES 不变 ✓
```

### 3.6 上游差分（D-01…D-12 · 实跑）

```text
15 passed（tests/differential/test_b28f1_defer_parity.py · 上游 1.2.11 在位真跑）
```

## 4. 结论

| 判据 | 结果 | 依据 |
|---|---|---|
| A1 defer 全局静默门兑现 | ✅ PASS | §3.1 + D-01/D-09 差分 |
| A2 多源汇合 defer 语义 | ✅ PASS | §3.1 + D-02/D-04/D-12 差分 |
| A3 Send 直触发例外 | ✅ PASS | §3.1 + D-03/D-10/D-11 差分 |
| A4 `finished` 位承接核验 | ✅ PASS | §3.1（载体层 + 账本层 · Sqlite set 边界见 §5-①） |
| A5 去告警 + metadata 保持 | ✅ PASS | §3.1 + §3.3（零告警实测） |
| A6 边缘语义 + 冻结面 | ✅ PASS | §3.1 + §3.2（零回退）+ §3.5 |

**人工验收通过**（2026-12-12）。本 feature 的 `defer=True` 运行期语义已端到端
兑现（版本门接线 · 发起者 2026-12-12 拍板选项 A），COMPAT 串行步 16 可销账。

**发起者确认（2026-12-12）**：发起者已亲自执行
`.venv/bin/python harness/verification/B28F1/acceptance.py` 并确认输出
「总闸口 6 · 失败 0 · 跳过 0 ⇒ **PASS**」⇒ 人工验收**正式签署通过**。
本 feature 无破冻结面 ⇒ 无「破冻结面追认」事项（冻结面 F-1…F-9 零改动 ·
负向守卫全绿）；既有断言处置 3 处（RED-1/RED-2/补登记）与 NodeSpec 签名测试
扩展均按「拆分而不删 + 判据只可更严」纪律执行（见上）。

**既有断言处置登记**（拆分而不删 · 判据只可更严）：

* RED-1/RED-2：`tests/facade/test_stategraph_builder.py` 两处 `pytest.warns`
  断言翻转为零告警（原判定文字保留为历史注记）；
* RED-3 补登记：`tests/runtime/test_graph_export.py::test_node_metadata_defer_and_interrupt_markers`
  同款处置（原漏检 · tasks.md 实施轮修订第 5 条）；
* `tests/runtime/test_command_purity.py` NodeSpec 签名冻结测试按 B12F1 先例
  扩展（前两位置参数不变 + 新字段带缺省）。

## 5. 遗留问题

1. **Sqlite set 载荷 serde 边界（B15F1 X-05 既有口径 · 非 B28F1 缺口）**：
   `NamedBarrierValueAfterFinish` 的 `(seen, finished)` 载荷中 `seen` 为 **set**
   ⇒ SqliteSaver 标准库 JSON serde 不支持（纯数据白名单不含 set）⇒ `TypeError`。
   **版本门接线（R-1）下 defer 路径不实例化载体**，本 feature 实际持久化面 =
   调度账本（`versions_seen` · 纯 JSON 安全 · 已核验往返相等）⇒ 无功能缺口。
   边界已钉成断言（`test_named_barrier_after_finish_sqlite_serde_boundary`）；
   若未来载体接线迁移至 Sqlite 路径，须先扩 serde（另行立项 · 破 B15F1 冻结面
   须走登记 + 追认）。
2. **recursion_limit 既有分叉（R-3 · 非 defer 引入）**：线性图边界值上游 3 /
   freegraph 2（**无 defer 亦分叉** · B7F1 §6「上限计执行轮」冻结口径所致）⇒
   D-07 按 freegraph 冻结口径断言 + 显式登记；MUST NOT 顺手修（越界）·
   归后续治理（owner = B7F1/B13F1 口径决策）。
3. **载体并存登记（治理项 · 非 v2）**：B5F1 的 `LastValueAfterFinish` /
   `NamedBarrierValueAfterFinish` 载体运行期不实例化（与 B7F4 触发层屏障并存
   先例同款）；「迁移候选」归后续治理步（v1 期治理机制）。
4. **上游 SqliteSaver 缺席**：差分 D-05 双后端对拍仅 MemorySaver 侧（上游
   `langgraph-checkpoint-sqlite` 未装）；Sqlite 侧由 freegraph 单测承载
   （E6 语义同款 · 显式登记 · MUST NOT 静默择一）。
