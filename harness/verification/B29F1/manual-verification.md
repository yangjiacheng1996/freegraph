# B29F1 人工验证记录 · 节点策略 + `set_node_defaults` / `add_sequence`

**Feature**: B29F1（COMPAT 串行步 18 · v1 圆满清单）
**规格**: `specs/b29f1-node-policies/spec.md`
**记录日期**: 2026-12-13
**验收脚本**: `harness/verification/B29F1/acceptance.py`（A1…A7）

---

## 1. 验证环境

| 项 | 值 |
|---|---|
| 日期 | 2026-12-13 |
| Python | 3.11（`.venv`） |
| freegraph | 源码树（工作树 · 未提交） |
| 上游对照 | `langgraph` **1.2.11**（`.venv` 实装 · `importlib.metadata` 复核）+ `httpx` 0.29.0 + `requests` 2.34.2（`default_retry_on` HTTP 分支判定面） |
| 平台 | Linux |
| 环境变量 | 干净环境（无 `LANGSMITH_*` / `LANGCHAIN_*` · 零 env 红线） |
| 网络 | 验证全程**零出站**（脚本化场景无模型调用） |

## 2. 验证步骤

### 2.1 机械层一键验收（A1…A7）

```bash
.venv/bin/python harness/verification/B29F1/acceptance.py
```

判据映射：A1 重试（FR-001 · SC-001）· A2 组合顺序（FR-003 · SC-002）·
A3 超时 + GAP-1（FR-004 · SC-003）· A4 缓存（FR-002 · SC-004）·
A5 桩退役（FR-007/008/009 · SC-005/006/007）· A6 trace/input_schema
（FR-005/006 · SC-008）· A7 冻结面 + 边缘 + 回归门禁（FR-010/011 ·
SC-009/010）。

### 2.2 全量回归 + 差分

```bash
.venv/bin/python -m pytest tests/ -q
.venv/bin/python -m pytest tests/differential/ -k b29f1 -q   # D-01…D-26 与上游对拍
```

### 2.3 quickstart 冒烟

`specs/b29f1-node-policies/quickstart.md` §1…§7（重试 / 错误钩子 / 缓存 /
超时 / defaults+sequence / input_schema / trace_policy）+ §8（一键验收 +
全量回归 + 门禁）。

⚠️ **实施轮修订登记（2026-12-13 · 拆分而不删）**：quickstart 三处与实测
形态不符已修正 —— §2 `RuntimeError` 在 `default_retry_on` 排除清单 12 类内
（不可重试）⇒ 改 `ConnectionError`；§5 plain list 无 reducer（覆盖语义）⇒
改 `Annotated[list, operator.add]`；§7 记录载体 = `TraceRecord` dataclass
（属性面非下标）。

### 2.4 fake 轮（脚本化确定性场景）

本 feature **无模型依赖** ⇒ fake 轮 = 脚本化确定性场景（6 场景 ·
`harness/verification/B29F1/fake_round.py` · 节点函数为确定性 fake · 无真实
模型调用）—— 转录见 §3.4。

### 2.5 真实模型轮

本 feature **无模型依赖**（节点策略是纯 runtime 语义 · 不涉及消息/模型）⇒
真实模型轮**不适用**（显式登记 · MUST NOT 静默择一）；替代口径 = §2.4 fake
轮 + §2.1/§2.2 机械层与差分全绿。

### 2.6 SC-009/010 门禁

```bash
.venv/bin/python -c "import freegraph.runtime as rt; assert len(rt.__all__) == 32"
.venv/bin/python -c "import freegraph.graph as g; assert len(g.__all__) == 10"
.venv/bin/python -c "from importlib.metadata import requires; \
  base=[r for r in (requires('freegraph') or []) if 'extra' not in r]; assert base == []"
git diff --name-only THIRD_PARTY_NOTICES   # 空 == 不变
```

## 3. 实际输出

### 3.1 机械层一键验收（2026-12-13 实跑）

```text
==============================================================================
B29F1 人工验收（节点策略 + set_node_defaults / add_sequence）
==============================================================================
[PASS] A1   重试（FR-001 · SC-001）
       27 passed in 0.81s
[PASS] A2   组合顺序（FR-003 · SC-002）
       17 passed in 0.79s
[PASS] A3   超时 + GAP-1（FR-004 · SC-003）
       28 passed in 0.74s
[PASS] A4   缓存（FR-002 · SC-004）
       14 passed in 1.95s
[PASS] A5   桩退役（FR-007/008/009 · SC-005/006/007）
       24 passed in 0.78s
[PASS] A6   trace / input_schema（FR-005/006 · SC-008）
       16 passed in 0.75s
[PASS] A7   冻结面 + 边缘 + 回归门禁（FR-010/011 · SC-009/010）
       261 passed in 6.13s
------------------------------------------------------------------------------
总闸口 7 · 失败 0 · 跳过 0 ⇒ **PASS**
==============================================================================
```

（`--fast` 模式同跑 ⇒ 总闸口 7 · 失败 0 · 跳过 0 ⇒ PASS。）

### 3.2 全量回归（2026-12-13 实跑 · 终验轮）

```text
3553 passed, 9 skipped, 16 warnings in 183.90s
```

（基线 3364 passed, 9 skipped ⇒ 净增 **189** 项 B29F1 测试全绿 · **零回退**。）

### 3.3 quickstart §1…§7 冒烟（实跑）

```text
── §1 ── … ── §7 ──   （7 段全部通过 · 零断言失败）
```

（§8 组件 = §3.1 验收 + §3.2 回归 + 差分 + §3.5 门禁 —— 全部在案。）

### 3.4 fake 轮转录（脚本化确定性场景 · 实跑）

```text
=== 场景 1：重试成功路径（2 败 1 成 · max_attempts=3）===
场景 1 结果: attempts=3 log=['ok']
=== 场景 2：错误钩子（重试耗尽 → handler → Command goto）===
场景 2 结果: events=['attempt', 'attempt', 'handler:bad', 'fin'] log=['recovered']
=== 场景 3：缓存命中（同输入二次 ⇒ 节点体零执行）===
场景 3 结果: node_calls=1
=== 场景 4：defaults 矩阵（per-node 优先 + 缺省 cache 不适用 handler）===
场景 4 结果: per-node 优先 node_calls=1 handler=1
=== 场景 5：add_sequence（顺序组合 + 顺序边）===
场景 5 结果: events=['a', 'b']
=== 场景 6：Send.timeout 安全网（GAP-1 拒绝面 · 文案逐字）===
场景 6 结果: ValueError=Node timeouts are only supported for async nodes because syn...
=== fake 轮全部场景通过 ===
```

（场景 2 事件序与上游判别（`fault-tolerance.md:17` 逐字顺序 + D-07 差分）
一致；场景 6 文案与上游 `_retry.py:580-583` 逐字。）

### 3.5 SC-009/010 门禁（实跑）

```text
runtime.__all__ == 32 ✓
facade(graph.__all__) == 10 ✓
基础安装依赖闭包 == [] ✓（extras 除外 · G3 口径）
THIRD_PARTY_NOTICES diff: 0 文件 ✓
零 env ✓
```

### 3.6 上游差分（D-01…D-26 · 实跑）

```text
27 passed, 252 deselected in 2.32s
```

（26/26 场景覆盖：D-01…D-24 + D-26 于差分文件（27 测试函数 · 含 d03b/d05b
子判据）· **D-25**（边缘矩阵抽样）承载于
`tests/runtime/test_b29f1_edge.py::TestEdgeMatrixSampling`（tasks T048⑧）·
判词全 SAME。）

## 4. 结论

| 判据 | 结果 | 依据 |
|---|---|---|
| A1 重试 | ✅ PASS | §3.1 + D-01…D-06/D-26 差分 |
| A2 组合顺序 | ✅ PASS | §3.1 + D-07/D-08/D-09/D-10 差分 |
| A3 超时 + GAP-1 | ✅ PASS | §3.1 + D-11/D-12/D-13/D-24 差分 + §3.4 场景 6 |
| A4 缓存 | ✅ PASS | §3.1 + D-14/D-15/D-16 差分 |
| A5 桩退役 | ✅ PASS | §3.1 + D-17…D-21 差分 |
| A6 trace / input_schema | ✅ PASS | §3.1 + D-22/D-23 差分 |
| A7 冻结面 + 边缘 + 门禁 | ✅ PASS | §3.1 + §3.2（零回退）+ §3.5 |

**机械层人工验收通过**（2026-12-13 · A1…A7 全 PASS）。本 feature 的节点策略
六能力 + 两桩退役 + GAP-1 拒绝面已端到端兑现，COMPAT 串行步 18 可销账。

**发起者确认（2026-12-13）**：发起者已亲自执行
`.venv/bin/python harness/verification/B29F1/acceptance.py` 并确认输出
「总闸口 7 · 失败 0 · 跳过 0 ⇒ **PASS**」⇒ 人工验收**正式签署通过**。
本 feature 无破冻结面 ⇒ 无「破冻结面追认」事项（冻结面 F-1…F-12 中仅
F-10 持面 12→13 = **既有测试守卫加性更新**（选项 A 裁决 · 发起者 2026-12-12
拍板 · 非 E-6 破冻结面 · 负向守卫全绿）；兄弟存续语义 = 发起者 2026-12-13
拍板选项 A）；既有断言处置（RED-1…RED-8 + 实施轮增补）均按「拆分而不删 +
判据只可更严」纪律执行（见上）。

**F-10 选项 A 裁决记录**（发起者 2026-12-12 拍板）：CompiledGraph 持面
12 → 13（+`_node_cache`）= **既有测试守卫加性更新**（B28F1 RED-7 先例）·
**非 E-6 破冻结面** · 无需发起者追认；RED-3 实际 **5 处**同批增量注记
（tasks.md 实施轮修订登记）。

**发起者 2026-12-13 拍板（选项 A · 兄弟存续语义）**：同轮 ≥2 任务 + 失败被
handler 接管 ⇒ 兄弟任务**照常执行**（`run_tasks_concurrently(routable_task_ids=…)`
加性豁免面 · 未处理失败取消语义不变）；上游 executor 收尾无条件重抛登记为
**X-06**（不复现）。裁决全文 = research 探针台账 Q-19 + 契约 §3 修订注记。

**既有断言处置登记**（拆分而不删 · 判据只可更严 · RED-1…RED-8）：

* **RED-1**：`test_runtime_fields.py` `node_first_attempt_time` None → float
  翻转（L-3 销账 · T020）；
* **RED-2**：`test_facade.py` / `test_stategraph_validation.py` 桩守卫翻转
  （T037 · 原判定文字保留为历史注记）；
* **RED-3**：持面 12 → 13 **5 处**（T032 · 选项 A 裁决 · 见上）；
* **RED-4**：D-148 `node_first_attempt_time` 分叉注记翻转（T020）；
* **RED-5**：API 快照再生（T007 契约 31→38 + T037 `set_node_defaults` 签名行
  —— 人工 review diff 在案）；
* **RED-6/7/8**：契约层 11 处 pinned-31 backstop 同批（T005）+ 验收脚本
  计数同步 + 红测试先红纪律全程执行；
* **实施轮增补**：B11F1 T100（`test_send_fanout.py`）+ 差分 D-145 探针
  「timeout 描述符 trace 判据」被 T046 安全网**取代**（原判据文本保留为
  历史注记 · 判据只可更严）；`test_runtime_purity.py` 具名 import 清单扩展
  （`_is_coercible_schema` · RD-22/RD-23 模式）。

## 5. 遗留问题

1. **X-05 · 上游失败节点 error-writes 入缓存（不复现）**：上游把失败节点的
   `__error__` / `__error_source_node__` writes 经 `put_writes` ⇒ `cache.set`
   入缓存（实测探针 · 无 handler 时同样）⇒ 同输入二次调用命中 ⇒ 节点跳过 ⇒
   结果退化（实测 `None`）。freegraph 不复现（I-11「失败不写」= 已批准契约 ·
   且无 `__error__` channel writes 结构面）。台账 = research Q-17。
2. **X-06 · 上游 executor 收尾无条件重抛（不复现）**：同轮 ≥2 任务 + 失败被
   handler 接管 ⇒ 上游最终仍抛原始异常（A/B 形态实测；单任务快路径正常）。
   freegraph 不复现（I-7「⑥ 不重抛」冲突 · 疑似上游 bug）。台账 = Q-18 +
   发起者 2026-12-13 选项 A 裁决。
3. **B30F1 承接面**：`Send.timeout` / 节点 timeout 的**计时 / 取消 / 回退
   执行**（asyncio 取消对位 · X-03 线程看门狗留档）；`NodeCancelledError`
   转换（上游 `_retry.py:637-640` async 路径 · E-c 登记）；native-async 检测
   （timeout 拒绝面收窄）。
4. **E-b / E-c 登记**：E-b resume-safe failures —— 上游 = error channel writes
   持久化机制 · freegraph 落点 = `PregelTask.error` 快照（③″ 在快照前 ·
   `test_b29f1_edge.py` 探针钉死）；E-c 节点体自抛 `asyncio.CancelledError`
   —— sync 现状 = `BaseException` 中止面（零重试）· B30F1 对位。
5. **E-e「not inherited by subgraphs」**：B27F1 子图缺席下的如实登记
   （上游 `state.py:281-282` 逐字）· 子图交付时（B27F1 后续）重新对位。
6. **X-04 · graceful shutdown 归属**：`RunControl` / `GraphDrained` 未做
   （COMPAT 行未列 · 归属待核对 · 不吸收不漏登）。
7. **KR-6 探针结果（销账）**：隐藏 handler 节点 `get_graph` 导出面 —— 上游
   **不过滤**（2026-12-13 实测节点列表逐字含 `__error_handler__bad`）⇒
   freegraph 同款不过滤（判词 SAME · `test_b29f1_edge.py` 承载）。
8. **缓存键序怪癖**（I-12 · 照抄不修）：`_freeze` 的 `isinstance(obj,
   Hashable)` 类级判定 ⇒ positional dict 参数**序敏感**（上游逐字节一致 ·
   差分 D-15 钉死）—— MUST NOT「顺手修」。