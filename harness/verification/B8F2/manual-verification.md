# B8F2 人工验证记录

## §1 环境与基线

- 分支 / 特性：`b8f2-stream-modes`（B8F2 · M2）
- 上游：`langgraph 1.2.11` / `langchain-core 1.7.6`（CPython 3.11）
- 绿基线（实施前）：`1607 passed / 4 skipped / 0 failed`（2026-11-19）
- 实施后实测：`1661 passed / 4 skipped / 0 failed`（2026-11-20）；一键验收 `B8F2 acceptance: PASS`
- `pyproject.toml` 零改动；运行时依赖 = 空。
- `Requires-Dist` 仍为空（零运行时依赖）——T003 复核通过。

## §2 七种 mode 实测输出

以下为 `harness/verification/B8F2/acceptance.py` 与 `tests/facade/test_stream_modes.py` 的真实输出摘要：

| mode | 实测结果 |
|---|---|
| `values` | 两节点线性图 3 条（初始 + 2 步）；最后一条 `payload == invoke` |
| `updates` | 2 条；`{"a": {"x": ...}}` / `{"b": {"x": ...}}`；可按通道归约合并回终态 |
| `tasks` | 2 条 `PregelTask`（每完成 task 一条） |
| `debug` | 2 条 `{step, timestamp, type:"task_result", payload}` |
| `checkpoints` | 0 条（能力边界 · B14F1） |
| `messages` | 0 条（能力边界 · freechain） |
| `custom` | writer 写入原样出现；顺序 = TaskId 升序 + 任务内写入序 |

`writer` 注入实测：`def node(state, writer)` / `def node(state, writer: StreamWriter)` / `def node(state, *, writer)` 均注入；`stream_writer` 名称不注入；`invoke()` 注入 no-op。

## §3 差分结果

D-121…D-136 全绿（上游缺席即 skip）。判词分布：

- SAME：10
- DIFF：4（D-125 tasks / D-126 debug / D-127 多 mode / D-128 事件 id）
- STRICTER：2（D-129 非法 mode / D-134 `RunConfig.run_id`）

`custom` 产出时机差异归 **P-23 / X-6**（轮末批量），D-124 只比载荷。

## §4 门禁 / 偏离登记

- **R-5（门禁 3/4/5 的物理不可达部分）**：`target.py` 在 PNG（B23F1）处不可达；真实模型轮环境不具备；固定脚本零改动，图能力侧证据由 `visualization.py` / `graph_core.py` / `acceptance.py` 承担。
- **R-6（ARCH-3 例外）**：L5 的 B18F1 / B19F1 读取 L2 私有 `_STREAM_RUN_ID` / `_STREAM_THREAD_ID`；载荷为 `str | None` 运行期元数据；不新增公开符号；若未来升级为公开 API，另走契约修订。
- 其余偏离：X-1…X-6 已在 spec / `upstream-parity.md` 双侧登记。

## §5 破冻结面追认与规模实测

以下为本 feature 的**唯一一次**追认额度（T-1…T-5 共同使用）：

- **T-1**：B7F1 `SuperStepResult` 原 4 字段逐字保留，末尾追加 `tasks`（缺省 `()`）。
- **T-2**：B12F1「四字段零改动」只补注记，原描述不改写。
- **T-3**：`CompiledGraph.stream` 的 `config` 注解放宽 + `stream_mode` 默认 `None ⇒ "updates"`；原 `RunConfig | None` 仍为子集；B7F2 原描述只补注记。
- **T-4**：B10F1「线程池不继承 contextvars」只补注记；每任务 `copy_context()` 后继承；两级机制照常工作。
- **T-5**：门面 7 → 8、契约 21 → 22；原符号一个不删；源码模块 docstring 同步。

**发起者确认**：用户（本次会话明确授权修复与实施） · **日期：2026-11-20**。

**人工验收结论**：验收输出全部 PASS（A1–A3 / V1–V21）；`B8F2 acceptance: PASS`（2026-11-20）。

规模实测：以实现期实测为准；立项书 §5.2 的「1,180 行 · 3 人日」不单方面修改，修订属发起者职权。

---

## §6 2026-12-10 增量节（增量轮 · 裁定 11–15 · T076…T100）

> 本节为 **B8F2 增量轮**（`stream(version="v2")` 统一信封 + `stream(subgraphs=True)`
> 事件透传 + `stream_events` 进入 `CompiledGraph` 方法集 6→7 · v1.0 运行时完整性 ·
> COMPAT 串行步 13）的人工验证记录（宪法原则 V 人工门禁 · SC-029）。核心轮 §1–§5
> **逐字不动**（拆分而不删）。

### 6.1 验证环境

- 分支 / 特性：`b8f2-stream-modes` 增量轮（工作树未提交 · 2026-12-10 实测）。
- 上游锚点：`langgraph 1.2.11` / `langchain-core 1.9.1`（只读对照 · **零 import**）。
- 运行环境：CPython 3.11（`.venv`）· `pyproject.toml` 零改动 · 运行时依赖 = 空。
- 绿基线（T076 实施前）：**3102 passed / 12 skipped / 0 failed**（167.43s）。

### 6.2 v2 信封实测（`version="v2"` · E-19）

单节点线性图（`START → a → END` · 输入 `{"messages": []}`）实跑输出：

```text
values 档（2 条）: keys = ['data', 'interrupts', 'ns', 'run_id', 'thread_id', 'type']
                   type='values' · ns=() · interrupts=()          ← 四键 + id = 6 键
updates 档（1 条）: keys = ['data', 'ns', 'run_id', 'thread_id', 'type']
                   type='updates' · data={'a': {'messages': ['a']}}  ← 三键 + id = 5 键
```

- values 档信封 = **四键** `{type, ns, data, interrupts}` + `run_id` / `thread_id`（`__interrupt__` 被 pop 进 `interrupts`）；其余六档 = 三键 `{type, ns, data}` + id。
- JSON 可序列化：`json.dumps(event)` 全事件通过（acceptance **V22** · tuple 按默认口径序列化为 array）。
- 非法 version：`"v1"` / `"v4"`（非缺省合法值）⇒ 调用期 `ValueError`；非 str ⇒ `TypeError`（`tests/facade/test_stream_v2_envelope.py` 29 passed）。

### 6.3 subgraphs 实测（`subgraphs=True` · 裁定 13）

同图实跑输出（v1 缺省 version）：

```text
(ns=(), 四键信封) payload={'messages': []}   ← 根命名空间 ns=()
(ns=(), 四键信封) payload={'messages': ['a']}
```

- v1 形态 = `(ns, 四键信封)` **二元元组**（单/多模式统一 · root `ns=()`）；v2 形态 = `ns` 在信封内（E-19 键集不变）。
- 子图**运行期本体**归 **B27F1**（本增量 = 机制就绪 · 事件透传面）。
- `tests/facade/test_stream_subgraphs.py` 8 passed。

### 6.4 stream_events 实测（只承载 v3 · 裁定 12 · X-7）

同图实跑输出：

```text
type(app.stream_events(...)) = GraphRunStream
投影面 = ['extensions', 'interrupted', 'interrupts', 'messages', 'output', 'subgraphs', 'values']  ← 七投影齐备
.values 迭代 = 2 条 · last = {'messages': ['a']}
beta 警告 = GraphRunStreamBetaWarning（freegraph 自有私有类型 · MUST NOT import langchain-core）
version='v1' ⇒ ValueError: stream_events only carries version='v3' (...); got 'v1'
version='v4' ⇒ ValueError: ...got 'v4'      version=2 ⇒ TypeError: ...must be str; got int
```

- 缺省 `version="v3"` · 唯一合法值（其余 ⇒ 调用期 `ValueError` · 非 str ⇒ `TypeError`）。
- 原始迭代 = v2 统一信封（freegraph 自有载体）；投影面才是上游同款契约面（原则 XII）。
- `tests/facade/test_stream_events.py` 32 passed · 协议方法集 6 → 7（`tests/contracts/test_protocols.py` 57 passed）。

### 6.5 导出链实测（FR-204 · D-20 选项 A · 零新增事件面）

`harness/verification/B8F2/acceptance.py` 新增三项（V22 / V23 / V24）实跑输出：

```text
[PASS] V22 · v2 信封 JSON 可序列化（FR-204①）
[PASS] V23 · 导出链 id 共享（FR-204②）        ← stream / stream_events 事件 (run_id, thread_id) == TraceSink span 同键
[PASS] V24 · fan-out 5 键导出链重建（FR-204③） ← L2 trace payload 带 {producer_task_id, target, send_index, timeout, arg} 5 键 · 与事件流按 run_id/thread_id 可 join
B8F2 acceptance: PASS（V1…V24 全绿）
```

- ⚠️ ③ 捕获口径：fan-out 描述符在 **L2 trace payload**（`build_trace_payload` · B11F1 已交付）；L5 `TraceRecord.fanout` 字段是 **B19F1 待落项**（F-15 / F-28）⇒ 经 producer 子类读取 L2 payload（「事件单独重建」按 D-20 登记遗留 · 见 §6.9）。

### 6.6 v1 零回归实测（FR-042 · SC-028）

- 差分 **D-121…D-136**（核心轮 16 场景）复跑全绿；增量新增 **D-158…D-163**（SAME 4 / DIFF 2 · `tests/differential/test_parity_probe.py` 判词分布断言）全绿 ⇒ `tests/differential/` **219 passed / 3 skipped**（skip = 上游缺席 / PNG 档 · 既有口径）。
- v1 stream 三件套（`test_stream_modes.py` / `test_stream_lifecycle.py` / `test_stream_writer_injection.py`）+ `test_stream_writer.py` + `test_span_ids.py` + `test_b19f1_stream.py` 定向复跑全绿（106+ passed）。
- 全量 `.venv/bin/python -m pytest -q tests/`：**3176 passed / 12 skipped / 0 failed**（155.13s · 12 skip 全为既有跨 feature 缺席项 · 对照 T076 基线 3102 零回退 · +74 为增量新增用例）。

### 6.7 零出站证据（宪法原则 V 现行口径 · socket 监测 + G27 归因）

- **socket 监测实测**（`tests/gates/conftest.py` `egress_recorder` 同款口径 · 只包装 `socket.socket.connect` / `socket.create_connection` · 只观测不阻断）：增量全路径（v1 缺省 / v2 / subgraphs / stream_events 四路径连跑）出站记录数 = **0**。
- 增量源码（`_stategraph.py` 增量段 / `contracts/run_stream.py` / `contracts/__init__.py` / `contracts/protocols.py`）：`socket` / `urllib` / `http` / `subprocess` 真 import = **0**；`langchain*` / `langgraph*` / `langsmith*` 真 import = **0**（行首锚定口径 · docstring 中的禁止性提及不计）。
- 门禁 **G26 / G27**（零出站归因 · 合成调用栈四形态）+ **G7 / G24** 定向复跑 **4 passed**。
- acceptance **V16**（零第三方 import · `src/freegraph/**` 全量扫描）PASS。

### 6.8 符号面复核（增量后基线）

| 面 | 增量前 | 增量后 | 判据 |
|---|---|---|---|
| 门面 `freegraph.graph.__all__` | 10 | **10**（不变） | `GraphRunStream` 门面**不**转出 |
| 契约层 `freegraph.contracts.__all__` | 29 | **30**（+`GraphRunStream` · T-8） | G7 清单驱动（public-api.md §0 唯一手工维护点） |
| runtime `freegraph.runtime.__all__` | 32 | **32**（不变） | 方法不入 `vars()` · 持有面不变 |
| 持有面 `vars(compiled)` | 12 键 | **12 键**（不变） | B19F1 `_tracer` 口径不动 |
| COMPAT 机读段 | 35 行 | **36 行**（+`GraphRunStream` 行） | `_compat_rows` 口径 |
| `CompiledGraph` 方法集 | 6 | **7**（+`stream_events` · T-7） | 集合相等（G11） |

### 6.9 结论 / 遗留问题

- **结论**：增量三项（v2 信封 / subgraphs 透传 / stream_events）实测符合判词；v1 缺省路径逐字节不变（FR-042 零回归）；导出链三判据（V22/V23/V24）PASS；零出站 / 零第三方实测通过。
- **遗留（均有 owner · 不属本增量）**：① L5 `TraceRecord.fanout` 字段 → **B19F1**（F-15 / F-28 · T104 已登记契约 · `tests/runtime/test_b11f1_export_integration.py` 落地后转绿）；② 子图运行期本体 → **B27F1**；③ async 变体（`astream_events` 等）→ **B30F1**；④ SDK / LangFuse 第三方导出适配 → **B35F1 / B34F1**（裁定 15 · 本增量只固化可导出数据面）；⑤ `stream_events` 只承载 v3（上游三态 v1/v2/v3 · **X-7** 登记 DIFF）。
- 红点归因 **R-19…R-24**：全部兑现或销账（明细见 `specs/b8f2-stream-modes/tasks.md` 执行记录 · T099）。

### 6.10 T-6…T-8 追认文字区（**已签署** · 2026-12-10 验收轮 · 原待签区保留为历史）

**追认额度解释**：增量轮 = 独立闭环 = 独立额度（B7F3 / B8F3 先例 · 发起者 2026-12-10 拍板 · 待宪法修订收编）；基线 G-1（T-1…T-5 · §5）已签署、**不动**。

| # | 破面内容 | 落点 | 状态 |
|---|---|---|---|
| **T-6** | `stream(version="v2")` 显式失败守卫**兑现**为真实行为（签名不破 · 守卫断言替换不弱于原断言） | `_stategraph.py` `stream()` + `tests/runtime/test_compiled_graph_increment.py` 翻转 | ✅ **已签署**（2026-12-10） |
| **T-7** | `CompiledGraph` 方法集 **6 → 7**（+`stream_events` · 原六方法一个不删） | `_stategraph.py` / `contracts/protocols.py` | ✅ **已签署**（2026-12-10） |
| **T-8** | 契约层新公开符号 **`GraphRunStream`**（29 → 30 · 原 29 个一个不删 · beta 警告类型私有） | `contracts/run_stream.py` / `contracts/__init__.py`（G7 清单驱动） | ✅ **已签署**（2026-12-10） |

**发起者确认**：项目发起人（杨家成）于 **2026-12-10** 验收轮确认「人工验收通过」并指示签署
（会话原话：「人工验收通过，请你做收尾工作，该勾选的文件就勾掉，该签的就签」）；本次为
B8F2 **增量轮**的**唯一一次**追认额度（T-6…T-8 共同使用 · R-7 / 裁定 14）。未追认前
MUST NOT 合入的约束按本记录解除。

**签署说明**：签署前实测证据 = §6.1–§6.9（一键验收 `B8F2 acceptance: PASS` · 全量
3176 passed / 12 skipped / 0 failed · 门禁 43 passed · 零出站 0 记录）；签署方式 =
会话指令当场追认（B2F2 §7.2 / B8F3 §3.5 同款先例）。

> **历史记录（拆分而不删）**：本区落笔时为**待签区**（签署状态 = 待验收轮 ·
> 发起者确认与日期均为占位「＿＿＿＿＿＿」·「MUST 由发起者本人于验收轮签署」）；
> 2026-12-10 验收轮签署后原占位行由上方签署段取代。守卫
> （`tests/runtime/test_stream_manual_record_guard.py` 增量节）断言的
> 「发起者确认 / 待验收轮 / MUST NOT 合入 / 追认额度解释」要素在本节**均仍在位**
> （历史注记保留 · 宪法 v1.13.0「拆分而不删」）。
