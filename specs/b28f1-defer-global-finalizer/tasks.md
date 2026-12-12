---

description: "Task list for B28F1 · defer 全局 finalizer（defer=True 兑现 · 去告警）"
---

# Tasks: B28F1 · `defer` 全局 finalizer（`defer=True` 兑现 · 去告警）

**Input**: Design documents from `specs/b28f1-defer-global-finalizer/`

**Prerequisites**: [plan.md](./plan.md) · [spec.md](./spec.md) · [research.md](./research.md) ·
[data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

**Tests**: **包含**（spec FR-009 明令 TDD 先红后绿 + 宪法原则 VI「判据级可追溯」：每条 SC
MUST 挂可判定测试）。差分 D-01…D-12 落 `tests/differential/test_b28f1_defer_parity.py`
（上游缺席 ⇒ skip · B5F2 纪律）。

**Organization**: 按 `spec.md` 的 **7** 个用户故事分组；US1–US4 为 P1，US5–US7 为 P2。
Setup / Foundational / Polish 为跨切面，不带故事标签。**接线方式 = 版本门（research R-1 ·
发起者 2026-12-12 拍板）**：零新增通道 · 门控复用边触发源版本账本 · 冻结面 F-1…F-9 零改动。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行（**不同文件** / 无未完成依赖）
- **[Story]**: `US1`…`US7` —— 仅**用户故事阶段**的任务带
- 每条任务 MUST 带**精确文件路径**；行尾用 `⇒ FR-xxx · SC-xxx` 标注追溯
- ⚠️ 同一文件的多项修改 MUST 串行（阶段顺序已保证；文件冲突点在各行标注）

## 路径约定

- L2（修改 · **核心**）：`src/freegraph/runtime/superstep.py`（门控本体 · 私有函数族 ·
  **零新文件** · Structure Decision）
- L3（修改）：`src/freegraph/_stategraph.py`（defer 搬运 + 去告警）
- 零改动核对：`src/freegraph/runtime/defer_channels.py` / `runtime/__init__.py` /
  `runtime/channel.py` / `persistence/*`（仅注记任务触碰注释行）
- 测试：`tests/contracts/` · `tests/runtime/` · `tests/facade/` · `tests/persistence/` ·
  `tests/differential/`
- 验收：`harness/verification/B28F1/`
- 文档注记：`COMPAT.md` · `harness/proposals/立项书.md` · 上游 feature 契约目录（拆分而不删）

---

## 基线 / 预登记红点（实施前先读）

### 实施轮修订（2026-12-12 · 拆分而不删 · 实施中发现）

1. **T003 落点迁移**：`tests/contracts/**` 受 **G2 内部 import 档**纪律约束
   （MUST NOT import `freegraph` 顶层 / runtime / graph · `test_architecture.py`
   门禁）⇒ 冻结面负向守卫实际落点 = **`tests/runtime/test_b28f1_freeze_guards.py`**
   （判据零变化）。
2. **T008 扩展 · stream 路径**：stream 由 `_stream_tick` → `_run_single_step`
   （共享单轮实现点）驱动 —— 门控若只接两循环，`stream()` 上 defer 语义会断裂
   （E7/D-08）⇒ `_run_single_step` 加 **`gate: bool = False`** 参数 ·
   `_stream_tick` 传 `gate=True`；`run_super_step` 不传（R-5/F-8 单轮契约不变）。
3. **T009 扩展 · next 口径 6 处**：`_pending_next` 接线点由原计划 2 处扩为
   **6 处**（superstep :2430/:2437 · `_stream_checkpoint.py` ×2 ·
   `_time_travel.py` ×2 · 后者承载 KR-6 update_state/回放路径）。
4. **NodeSpec 签名冻结测试更新**：`tests/runtime/test_command_purity.py::
   test_the_node_spec_run_constructor_signature_is_unchanged` 按 **B12F1 先例**
   扩展（字段表 + `defer` · 追加「新增字段 MUST 带缺省」· 判据只可更严 ·
   原判定文字保留）。
5. **RED 红点补登记（第 3 处 · 原清单漏检）**：
   `tests/runtime/test_graph_export.py::test_node_metadata_defer_and_interrupt_markers`
   内嵌 `pytest.warns(UserWarning, match="defer=True")` 块 —— 去告警后必红 ⇒
   与 RED-1/RED-2 同款处置（翻转为零告警断言 · metadata 断言面逐字不变 ·
   原判定文字保留为历史注记）。

**基线**（2026-12-12 实跑 · plan.md Green Baseline）：
`.venv/bin/python -m pytest tests/ -q` ⇒ **3298 passed, 9 skipped**（161.49s ·
9 skip 均为 Windows 分支档）⇒ 实现后 MUST ≥ 该基线且零回退。

| # | 预登记红点 | 处置任务 |
|---|---|---|
| **RED-1** | `tests/facade/test_stategraph_builder.py::test_add_node_defer_warns_because_v1_does_not_honor_it`（:344 · 断言 `pytest.warns(UserWarning, match="defer=True")`）——去告警后必红 | T017（移除告警）+ T019（**拆分而不删**改写：断言翻转为「零告警 + 语义兑现」· 原「只接受不兑现 ⇒ 显式告警」判词保留为历史注记 · 判据只可更严） |
| **RED-2** | `tests/facade/test_stategraph_builder.py::test_alias_is_removed_and_defer_metadata_and_single_callable_are_recorded`（:62-69 · 内嵌 `pytest.warns` 块）——同上必红 | T019（同款处置） |
| **RED-3** | 新红测试（T004 门控不变量 I-1/I-2/I-3/I-11 + T011 场景组）——实现未动时 MUST 为红（TDD 先红） | T005–T009 实现后转绿 |

| # | 必须保持绿 | 说明 |
|---|---|---|
| **KEEP-1** | `tests/rendering/`（defer metadata 渲染 3 处）| `metadata["defer"]` 形态零改动（F-5） |
| **KEEP-2** | `tests/differential/test_b7f1_finish_parity.py`（收官阶段差分）| `_finish_phase` 本体零改动（F-2）；其头注「freegraph 无 defer 接线（裁定 43）」在 T025 追加「已兑现」注记（**只加注记不改断言**） |
| **KEEP-3** | `tests/runtime/` 的 B5F1 通道 / B7F4 屏障 / B7F1 收官既有用例 | 冻结面 F-1/F-2/F-4 零改动 |
| **KEEP-4** | `tests/persistence/` 的 B14F1/B15F1 `finished` 载荷既有用例 | 序列化面 F-3 零改动 |
| **KEEP-5** | `tests/facade/test_facade_gates.py` 兼容矩阵守卫 | COMPAT `StateGraph` 行更新（T025）若触发守卫红 ⇒ **拆分而不删**处置（等价程度不得变差 · 该行在 `MATRIX_ROWS_UPDATABLE_BY_P4` 白名单内） |

> **纪律**：RED-1/RED-2 MUST 按「拆分而不删 + 判据只可更严」处置；KEEP-1…KEEP-5 MUST
> 保持绿；其余测试 MUST 保持绿；**MUST NOT** 写永久红的 CI。

## 行数预算（实施期实测 · plan.md Scale/Scope）

实现 ~150–250 行（superstep.py 门控 + NodeSpec 字段 + L3 搬运 + 去告警）·
测试 ~450 行 · 文档与注记 ~200 行。**MUST NOT 削减判据换行数**。

---

## 追溯表（FR → 任务）

| FR | 内容 | 实现任务 | 判定任务 |
|---|---|---|---|
| FR-001 | defer 全局静默门 | T005 / T006 / T007 / T008 | T004 / T011 / T012 |
| FR-002 | 执行恰好一次（静默门口径） | T007 / T008 | T011 / T012 |
| FR-003 | 多源汇合 + defer 目标（语义等价映射） | T007（组口径继承） | T013 / T014 / T020 |
| FR-004 | Send / Command 直触发例外 | T008（fanout 与动态边路径零改动承载） | T015 / T016 |
| FR-005 | `finished` 位语义消费 + 承接核验 | ——（承接核验 · 无实现） | T021 / T022 |
| FR-006 | 去告警 + 前提登记 | T017 | T018 / T019 / T025 |
| FR-007 | metadata 保持 | ——（回归守卫） | T018 |
| FR-008 | 边缘语义钉死 | —— | T023 / T024 |
| FR-009 | 冻结面负向守卫 | ——（负向断言） | T003 / T010 / T029 |
| FR-010 | 文档与验收登记 | T025 | T026 / T027 / T028 |

## 追溯表（SC → 任务 · 宪法 v1.11.0 判据级覆盖）

| SC | 内容 | 判定任务（MUST 为测试/可执行判据 · 非实现任务） |
|---|---|---|
| SC-001 | 静默时执行一次 vs 上游差异 == 0 | T011（单元）+ T012（差分 D-01） |
| SC-002 | defer ≠ 列表屏障与上游一致 | T013 + T014（差分 D-02/D-12） |
| SC-003 | Send 直触发与上游一致 | T015 + T016（差分 D-03/D-10） |
| SC-004 | 零告警 + metadata 保持 | T018 + T019 |
| SC-005 | `finished` 位双后端往返 100% | T021（载体层）+ T022（账本层） |
| SC-006 | 边缘语义一致或显式登记 | T023 + T024（差分 D-06/D-07/D-08） |
| SC-007 | 冻结面全绿 + 全量回归零回退 + 验收全过 | T003 + T010 + T026 + T029 |
| SC-008 | 零依赖 / 零公开符号 / 零出站 / 零 env | T029（门禁断言） |

---

## Phase 1: Setup（共享基础设施）

**Purpose**: 基线复核与对照侧确认（零代码改动）

- [X] T001 复跑全量回归确认 Green Baseline：`.venv/bin/python -m pytest tests/ -q` ⇒ 记录 passed/skipped 数（期望 **3298 passed, 9 skipped** · 2026-12-12 基线）；结果回填本文件「基线」节（若数字变化 ⇒ 先查原因再实施）
- [X] T002 [P] 确认差分对照侧：`.venv/bin/python -c "from importlib.metadata import version; print(version('langgraph'))"` ⇒ 期望 `1.2.11`；缺席 ⇒ 差分自动 skip（不阻塞其余任务）

---

## Phase 2: Foundational（阻塞性前置 · 所有故事共享 · TDD 先红后绿）

**Purpose**: 负向守卫先行 + 门控本体（版本门 · research R-1）+ L3 搬运。
**⚠️ CRITICAL**: 本阶段完成前，任何用户故事不得开工。

- [X] T003 [P] 冻结面负向守卫测试（FR-009 / I-13 / data-model §4 F-1…F-9 逐项）于 `tests/contracts/test_b28f1_contracts.py`：`freegraph.runtime.__all__` 长度 == 32 且集合不变 · `add_node` 签名（inspect）含 `defer: bool = False` 关键字 · `NodeSpec` 前两位置参数 `(subscribes, run)` 顺序不变（T005 新增的 `defer` 字段**带缺省** · 不构成位置签名破坏）· B5F1 §8 类语义抽样（`LastValueAfterFinish` update 复位 finished / `NamedBarrierValueAfterFinish` update 不复位）· B7F1 §5.5 收官行为抽样（静默 ⇒ 全通道 finish + 版本推进）⇒ FR-009 · SC-007
- [X] T004 [P] 门控核心红测试（**先红** · TDD）于 `tests/runtime/test_b28f1_defer_gate.py`：① defer 节点不经普通边常规触发（常规轮执行集 ∩ defer == ∅ · I-1）② 全图静默 ∧ 有源已执行 ⇒ 恰好执行一次且二次静默不再放行（I-2）③ 入边源从未执行 ⇒ 永不执行不报错（I-3 · E1）④ **无 defer 节点的图行为与基线逐字相等**（I-11 · 回归守卫）⑤ `run_super_step` 单轮入口不接门控（steps 恒 1 · defer 节点不在单轮执行 · R-5/F-8）⇒ FR-001 · FR-002 · SC-007
- [X] T005 L2：`NodeSpec` 追加字段 `defer: bool = False`（`src/freegraph/runtime/superstep.py:183` · **带缺省第三字段** · 位置签名 `(subscribes, run)` 逐字不变 · B9F1/B12F1 先例 · data-model §1.1）⇒ FR-001
- [X] T006 [P] L3 搬运：`_build_spec()` 的 `NodeSpec(...)` 构造追加 `defer=record.defer`（`src/freegraph/_stategraph.py` · `_NodeRecord.defer` 字段 :137 已存在 · 仅搬运；⚠️ **依赖 T005**——`NodeSpec.defer` 字段须先存在，否则 `TypeError` ⇒ 与 T005 串行；与 T007–T009 **不同文件可并行**；⚠️ 本文件后续 T017 再改 ⇒ 串行）⇒ FR-001
- [X] T007 L2：`_determine_triggers`（:801）循环内 `if node.defer: continue`（defer 节点排除出常规触发 · 无 defer 图逐字不变）+ 新增私有 `_defer_gate_due(spec, state)`（判定式 = `contracts/defer-gate-contract.md` §2：defer 节点 ∧ `_satisfied_groups(_trigger_groups(...))` 非空 · **MUST 复用既有两函数 · 零第二套谓词** · 节点名序升序）于 `src/freegraph/runtime/superstep.py` ⇒ FR-001 · FR-002 · FR-003（组口径继承）
- [X] T008 L2：两循环接线于 `src/freegraph/runtime/superstep.py`：① `_run_graph_loop`（:2297-2304）与 ② `run_super_steps`（:1988-1991）的「空触发 ⇒ break」处插入：`gated = _defer_gate_due(...)`；`gated` 非空 ⇒ `triggered = gated` 继续循环（门控轮 = 标准任务轮 · 步数上限 / interrupt_before / checkpoint 全走既有路径）；空 ⇒ break（既有出口逐字不变）。⚠️ `run_super_step`（单轮）**不接**（R-5）；⚠️ `first_round` 非 None 时不走门控（显式首轮优先）⇒ FR-001 · FR-002 · FR-004（fanout/动态边路径零改动承载）
- [X] T009 L2：`_pending_next(spec, state)` 私有助点于 `src/freegraph/runtime/superstep.py`（research R-6：`trig = _determine_triggers(...)`；`trig` 非空或 fanout 非空 ⇒ 返 `trig`（既有口径逐字）；否则返 `(*trig, *_defer_gate_due(...))`）+ 替换 `_run_graph_loop` 内两处 `next_nodes` 计算点（:2437 put_step · :2430 interrupt_after；:2332 静态挂起点 triggered 非空不走助点）⇒ FR-008（next 口径 · E6/E11 前置）
- [X] T010 验证转绿：T004 红测试全绿 + T003 保持绿 + 定向回归零回退（`pytest tests/runtime tests/contracts tests/differential -q` · 对照基线）⇒ SC-007

**Checkpoint**: 门控本体就绪 —— 用户故事（场景验证 + 边缘语义）可开工。

---

## Phase 3: User Story 1 - defer 节点在全图静默时执行一次（Priority: P1）🎯 MVP

**Goal**: defer 节点无论 fan-out 选中全部还是部分分支，都在全图静默后恰好执行一次
（输入 = 状态稀疏读 · 与上游同款；版本消费后不重复触发）—— COMPAT 步 16 小目标本体。

**Independent Test**: 与上游同款 defer 图（fan → a/b 独立边 → defer 节点）双跑对比——
执行序列 / 次数 / 最终状态逐项一致（quickstart §1 冒烟脚本可独立复现）。

### Tests for User Story 1

- [X] T011 [P] [US1] 场景单元测试于 `tests/runtime/test_b28f1_defer_gate.py`：① fan → a/b → defer d · 条件边只选 b ⇒ d 恰好一次（E3 · 部分分支）② 全分支 ⇒ 一次（E8 多入边）③ 门控轮计入 `SchedulerState.step`（recursion_limit 消耗配额 · I-7 · E5 冻结口径）④ 门控轮入参 = 稀疏读（`subscribes ∩ 有值` · I-9 · 上游同款：读状态通道 · branch 值仅信号 · 契约 §3 等价映射）⑤ defer 节点写回照常触发下游（d → e 边 ⇒ e 执行）⇒ FR-001 · FR-002 · SC-001
- [X] T012 [P] [US1] 差分场景 D-01 + D-09 于 `tests/differential/test_b28f1_defer_parity.py`（双构建器对跑 · `pytest.importorskip` 上游缺席 ⇒ skip · 沿用 `test_b16f1_increment_parity.py` 模式）：D-01 fan → a/b 独立边 → defer d · 断言节点序列 / 次数 / 最终状态逐项一致（差异 == 0）；D-09 defer 节点入边通道从未写入（源未被选中）· d 永不执行且不报错 + 最终状态与上游一致（E1）⇒ FR-001 · FR-002 · SC-001

**Checkpoint**: US1 独立可验收（MVP 切片）——quickstart §1 冒烟通过。

---

## Phase 4: User Story 2 - defer ≠ 列表屏障的语义区分（Priority: P1）

**Goal**: 列表形边 = 列出的源全跑才执行（某源没跑 ⇒ 永不执行不报错）；`defer=True` =
全图静默才执行（部分分支未选中仍执行）——两种写法差异与上游逐字一致。

**Independent Test**: 同图两种写法对比（条件边只选部分分支）——屏障节点不执行、defer
节点执行一次；与上游双跑判词一致。

### Tests for User Story 2

- [X] T013 [P] [US2] 单元测试于 `tests/runtime/test_b28f1_defer_gate.py`：① `add_edge(["a","b"],"d")` + 条件边只选 b ⇒ d 永不执行且**不报错**（E9/D-02 屏障半句）② 同拓扑改 `defer=True`（独立边）⇒ d 恰好一次 ③ 列表边 + defer 同施 ⇒ 一次（E9 · 屏障语义生效不叠加）⇒ FR-003 · SC-002
- [X] T014 [P] [US2] 差分场景 D-02 + D-12 于 `tests/differential/test_b28f1_defer_parity.py`：双写法对比 + 列表边+defer 同施 · 与上游逐字一致 ⇒ FR-003 · SC-002

**Checkpoint**: 语义区分判词钉死。

---

## Phase 5: User Story 3 - Send 直触发例外（Priority: P1）

**Goal**: `Send(d)` **立即**单独触发（与门控独立计数）；`Command(goto=d)` **被静默门推迟**
（全图静默后执行）——两时序均与上游一致（research R-2 · P2/P3 判别钉死）。

**Independent Test**: Send(d) 与 goto 两场景双跑对比（触发与否 / 次数 / 时序一致）。

### Tests for User Story 3

- [X] T015 [P] [US3] 单元测试于 `tests/runtime/test_b28f1_send_goto.py`（新文件）：① `Send(d)` 直触发立即执行（P2：d 先于并行分支 · I-4）② Send + 普通边同指 d ⇒ 共执行 **2 次**（E4 · fanout 不消费版本 ⇒ 门控再放行 · I-4）③ `Command(goto=d)` 被静默门推迟（P3 判别拓扑：goto + 并行长分支 ⇒ 事件序 d 最后 · I-5）④ 多 Send 同指 d ⇒ 各执行（I-3-B11F1 fanout N 次口径不受门控影响）⇒ FR-004 · SC-003
- [X] T016 [P] [US3] 差分场景 D-03 + D-10 + D-11 于 `tests/differential/test_b28f1_defer_parity.py`：Send 单独触发 / Send+边并存两次 / goto 推迟（判别拓扑）· 与上游一致 ⇒ FR-004 · SC-003

**Checkpoint**: 直触发例外与 goto 时序钉死。

---

## Phase 6: User Story 4 - 去告警 + metadata 保持（Priority: P1）

**Goal**: `add_node(..., defer=True)` 零告警；`metadata["defer"]` 与 mermaid 渲染保持。

**Independent Test**: `warnings.catch_warnings` 捕获数 == 0 + `get_graph()` metadata 断言
+ mermaid 渲染回归。

### Implementation for User Story 4

- [X] T017 去告警 + 前提注记改写于 `src/freegraph/_stategraph.py:1358-1370`：移除 `warnings.warn` 调用；前提注释「属 v2」**改写为替代依据**（COMPAT 设计决定 1「取消 v2 范围扩建 v1」+ B28F1 行 · 原历史注记文字保留 · **拆分而不删**）；⚠️ 本文件 T006 已改 ⇒ 串行（阶段序保证）⇒ FR-006 · SC-004
- [X] T018 [P] [US4] 零告警 + metadata + 渲染回归测试于 `tests/facade/test_b28f1_no_warning.py`（新文件）：① `warnings.catch_warnings(record=True)` 捕获数 == 0（defer=True/False 双态）② `get_graph()` 该节点 `metadata["defer"] is True` ③ mermaid 文本含 defer 标记（`draw_mermaid()` 回归 · KEEP-1 同源）⇒ FR-006 · FR-007 · SC-004

### 既有断言处置（RED-1 / RED-2 · 拆分而不删）

- [X] T019 改写 `tests/facade/test_stategraph_builder.py` 两处：① `test_add_node_defer_warns_because_v1_does_not_honor_it`（:344 · RED-1）② `test_alias_is_removed_and_defer_metadata_and_single_callable_are_recorded` 的 `pytest.warns` 块（:68-69 · RED-2）——断言翻转为「零告警 + 语义兑现」· 原「只接受不兑现 ⇒ 显式告警」判词保留为历史注记（注明被 B28F1 取代 · 判据只可更严）⇒ FR-006 · SC-004

**Checkpoint**: 告警退役 · 用户不再看到误导性警告。

---

## Phase 7: User Story 5 - 多源汇合 + defer 目标（Priority: P2）

**Goal**: 多条边汇入 defer 节点时，join 语义 = `NamedBarrierValueAfterFinish` 的**语义等价**
（版本门承接 · 契约 §3 映射 · research R-7）；非 defer 目标不受影响。

**Independent Test**: 多源汇合 defer 图与上游双跑对比（执行时机 / 输入值一致）。

### Tests for User Story 5

- [X] T020 [P] [US5] 差分场景 D-04 于 `tests/differential/test_b28f1_defer_parity.py`：两条边汇入 defer d（执行时机 / 输入值与上游一致）+ 同图非 defer 目标对照组（join 行为不变）；**并在测试 docstring 登记 R-7 等价映射注记**（载体 `NamedBarrierValueAfterFinish` 已交付、运行期不实例化 · 并存登记与 B7F4 同款 · MUST NOT 在本任务顺手实例化）⇒ FR-003 · SC-002

**Checkpoint**: join 语义等价钉死（全源 vs 任一源 = 全源 · E9/D-12 已实证）。

---

## Phase 8: User Story 6 - defer × checkpoint / resume（`finished` 位承接核验）（Priority: P2）

**Goal**: defer + checkpointer 的中断恢复正确；`finished` 位双后端承接核验 100%
（SC-005 · research R-4 两层口径）。

**Independent Test**: 双后端 defer + interrupt/resume 场景；`(value, finished)` 往返相等。

### Tests for User Story 6

- [X] T021 [P] [US6] 载体层承接核验于 `tests/persistence/test_b28f1_finished_roundtrip.py`（新文件 · R-4 ①）：`LastValueAfterFinish` `(value, finished)` 与 `NamedBarrierValueAfterFinish` `(seen, finished)` 载荷在 MemorySaver / SqliteSaver 双后端 put → get **往返相等**（复核 B14F1/B15F1 交付 + 补缺；**发现缺口 ⇒ 按 FR-005 走「登记 + 追认」增量** · 登记落 `harness/verification/B28F1/manual-verification.md` 遗留问题节 · 不阻塞）⇒ FR-005 · SC-005
- [X] T022 [P] [US6] 账本层 + 差分 D-05：① defer + interrupt/resume 场景内 `SchedulerState.versions_seen`（含门控消费记录）经 `to_checkpoint`/`from_checkpoint` 双后端往返相等（R-4 ② · MemorySaver / SqliteSaver）于 `tests/runtime/test_b28f1_defer_edge.py`（新文件）② 差分 D-05（defer × interrupt/resume 双后端 · 与上游一致）于 `tests/differential/test_b28f1_defer_parity.py`（⚠️ 与 T020 同文件 ⇒ 串行）⇒ FR-005 · FR-008 · SC-005

**Checkpoint**: 承接核验闭环（缺口 == 0 或补齐后 == 0）。

---

## Phase 9: User Story 7 - defer × 边缘语义（Priority: P2）

**Goal**: defer 与 time-travel / recursion_limit / streaming / update_state 交互与上游一致；
上游无定义处显式登记（静默择一 == 0）。

**Independent Test**: 逐场景与上游双跑对比或显式登记。

### Tests for User Story 7

- [X] T023 [P] [US7] 边缘单元测试追加于 `tests/runtime/test_b28f1_defer_edge.py`（⚠️ 与 T022 同文件 ⇒ 串行）：① time-travel 回放（从「源已跑、defer 未跑」checkpoint 续跑 ⇒ d 正确执行一次 · E11 · `_pending_next` next 口径断言 `snapshot.next` 含 d）② `recursion_limit` 冻结口径（门控轮计入执行轮；**R-3 既有边界分叉显式登记**：线性图边界值上游 3 / freegraph 2 · 无 defer 亦分叉 · MUST NOT 静默择一）③ streaming 各档（updates/tasks/values · d 产生独立事件 · E7）④ `update_state` 后续跑门控账本一致（KR-6）⑤ `interrupt_before=("d",)` / `interrupt_after=("d",)` 命中门控轮 ⇒ 挂起/恢复正确（I-7）⇒ FR-008 · SC-006
- [X] T024 [P] [US7] 差分场景 D-06 + D-07 + D-08 于 `tests/differential/test_b28f1_defer_parity.py`（⚠️ 与 T022 同文件 ⇒ 串行）：time-travel / recursion_limit（判词附加 R-3 登记）/ streaming · 与上游一致或显式登记 ⇒ FR-008 · SC-006

**Checkpoint**: 边缘语义全场景钉死（静默择一 == 0）。

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: 销账注记 + 验收 + 全量回归（跨故事）

- [X] T025 [P] 文档与销账注记（research R-8 清单 · **11 处** · **全部增量注记 · 拆分而不删**）：① `COMPAT.md` B28F1 行（:60）+ 步 16 行（:101）+ B7F1 行（:36）「defer 门」销账注记 + **B6F1 行（:35）「defer=True 兑现（去告警）」提前销账注记**（FR-010 点名）+ **API 兼容矩阵 `StateGraph` 行（:185）销账注记**（「defer…不兑现 ⇒ warnings.warn」表述已被取代 · FR-006 点名；若触发兼容矩阵守卫红 ⇒ 按 KEEP-5 纪律处置）② `harness/proposals/立项书.md` §4.6 defer 行（:341）第三条历史注记（2026-12-12 · B28F1 已交付兑现 · 版本门接线）③ `specs/b6f1-stategraph-builder/contracts/upstream-parity.md` §4 X-7 销账注记 ④ `specs/b7f4-multisource-join/` X-03 销账注记 ⑤ `specs/b7f1-superstep-loop/contracts/superstep-contract.md` §5.5「tentatively」行回溯注记（实际交付 = 循环级门控 · dry-run 谓词不变）⑥ `src/freegraph/runtime/defer_channels.py:20-22` + `runtime/__init__.py:50` 边界注记追加「已兑现（B28F1 · 版本门 · 载体并存登记）」⑦ `tests/differential/test_b7f1_finish_parity.py` 头注追加「defer 已可构造」（KEEP-2 · 只加注记不改断言）⇒ FR-006 · FR-010
- [X] T026 一键验收脚本 `harness/verification/B28F1/acceptance.py`（仿 `harness/verification/B7F4/acceptance.py` 模式）：汇总 A1…A6 判据（A1 静默门 = D-01/D-09 · A2 join = D-04 · A3 Send = D-10 · A4 承接 = T021/T022 断言 · A5 去告警 = T018 · A6 边缘+冻结面 = T023/T024 + T003）· 退出码可判定 ⇒ FR-010 · SC-007
- [X] T027 人工验证记录 `harness/verification/B28F1/manual-verification.md`：五段式（验证环境 / 验证步骤 / 实际输出 / 结论 / 遗留问题）+ **fake 轮转录**（仿 `harness/verification/B25F1/` 模式）+ 零出站证据按 G27 口径 + 承接核验缺口登记节（如有 · T021）⇒ FR-010
- [X] T028 [P] 人工记录守卫测试于 `tests/runtime/test_b28f1_manual_record_guard.py`（宪法 v1.13.0 · 记录写就**之后**安排 · 仿既有 `test_b16f1_manual_record_guard.py` 模式）：断言 `manual-verification.md` 存在 + 五段齐全 + 含**必需且非空**的实测输出（「符合预期」不算）⇒ SC-007
- [X] T029 终验：① 全量回归 `pytest tests/ -q` ≥ 基线（3298 passed, 9 skipped）零回退 ② `pytest tests/differential -k b28f1 -q` 全过或上游缺席 skip ③ `harness/verification/B28F1/acceptance.py` 全过 ④ quickstart.md §1–§6 逐条通过 ⑤ SC-008 门禁断言（`dependencies == []` · `runtime.__all__` 32 · `THIRD_PARTY_NOTICES` 不变 · G28 断网门禁绿 · 零 env）⇒ SC-007 · SC-008

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 无依赖（T001 → T002 可并行）
- **Foundational (Phase 2)**: 依赖 Setup · **阻塞所有用户故事**；内部：T003 ∥ T004 ∥ T005（不同文件）→ T007 → T008 → T009（同文件 `superstep.py` 串行）· T006（L3 搬运 · **依赖 T005** · 不同文件）可与 T007–T009 并行 → T010
- **US1–US4 (Phase 3–6, P1)**: 依赖 Foundational；故事间无相互依赖
- **US5–US7 (Phase 7–9, P2)**: 依赖 Foundational；US6/US7 的差分任务与 US1/US2/US3 差分任务**同文件串行**（`test_b28f1_defer_parity.py`）
- **Polish (Phase 10)**: T025 独立可先行；T026→T027→T028 串行（守卫在记录之后）；T029 最后

### User Story Dependencies

- **US1 (P1)**: Foundational 后即可（MVP）
- **US2 / US3 / US4 (P1)**: 与 US1 并行可行（不同测试文件；T017/T018/T019 内部串行）
- **US5 / US6 / US7 (P2)**: 可并行（差分文件内串行；T022→T023 同文件串行）

### Within Each User Story

- 测试先写（TDD 红）→ 实现（如需要）→ 定向回归
- 单元测试与差分测试**不同文件** ⇒ 可并行；同文件任务按编号串行

### Parallel Opportunities

- Phase 2：T003（contracts）∥ T004（runtime 红测试）∥ T005（superstep 字段）三任务并行；T006（_stategraph 搬运 · 依赖 T005）可与 T007–T009 并行
- Phase 3–5：各故事的单元测试与差分测试并行（如 T011 ∥ T012 · T013 ∥ T014 · T015 ∥ T016）
- Phase 6：T018（新文件）∥ T017 → T019（同文件串行）
- Phase 10：T025（文档）∥ T026（验收脚本）；T028 依赖 T027

---

## Parallel Example: User Story 1

```bash
# 单元测试与差分场景并行（不同文件）：
Task: "T011 场景单元测试于 tests/runtime/test_b28f1_defer_gate.py"
Task: "T012 差分场景 D-01 于 tests/differential/test_b28f1_defer_parity.py"
```

## Parallel Example: Phase 2 Foundational

```bash
# 三个不同文件并行（负向守卫 + 红测试 + L2 字段）：
Task: "T003 冻结面负向守卫于 tests/contracts/test_b28f1_contracts.py"
Task: "T004 门控核心红测试于 tests/runtime/test_b28f1_defer_gate.py"
Task: "T005 NodeSpec.defer 字段于 src/freegraph/runtime/superstep.py"
# 之后 superstep.py 严格串行：T007 → T008 → T009；
# T006（L3 搬运于 src/freegraph/_stategraph.py · 依赖 T005）可与 T007–T009 并行 → T010
```

---

## Implementation Strategy

### MVP First（User Story 1 Only）

1. Phase 1 Setup（基线复核）
2. Phase 2 Foundational（**关键路径** · 负向守卫 + 门控本体）
3. Phase 3 US1（静默门一次 + 差分 D-01）
4. **STOP and VALIDATE**：quickstart §1 冒烟 + D-01 差分独立通过

### Incremental Delivery

1. Foundational 完成 → 门控语义就绪（US1–US4 的核心行为已生效）
2. + US2/US3/US4 → 语义区分 / 直触发例外 / 去告警逐一独立验收
3. + US5/US6/US7 → join / 承接核验 / 边缘语义（P2 收尾）
4. + Polish → 销账注记 + 验收 + 终验（COMPAT 步 16 销账）

### Parallel Team Strategy

多开发者时：Phase 2 由单人完成（superstep.py 串行段不可拆）；完成后 US1–US4
可四人并行（测试文件互不冲突）；US5–US7 的差分任务排队串行于同一文件。

---

## Notes

- [P] 任务 = 不同文件且无未完成依赖；同文件任务一律按编号串行
- [Story] 标签映射 spec 用户故事（US1…US7 ↔ **本文件** Phase 3…Phase 9）
- 每个故事独立可验收（Independent Test 即判据）；任一 checkpoint 处可停下验证
- TDD 纪律：T004 红测试 MUST 先红（实现未动时跑一遍确认）再进 T005
- 每任务或逻辑组完成后提交；MUST NOT 写永久红的 CI
- 避免：模糊任务 / 同文件冲突 / 破坏故事独立性的跨故事依赖
- **冻结面红线**：F-1…F-9（data-model §4）MUST NOT 改写；`_finish_phase` 本体零改动；
  载体通道运行期不实例化（MUST NOT 顺手实现越界 —— B5F1 FR-111 同款纪律）
