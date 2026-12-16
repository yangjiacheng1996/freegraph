---

description: "Task list for B27F1 · 子图（C26）—— 编译图作节点 · checkpoint_ns 贯穿 · 跨层中断/resume · xray · Send 跨层载体"
---

# Tasks: B27F1 · 子图（C26）

**Input**: Design documents from `specs/b27f1-subgraph/`

**Prerequisites**: [plan.md](./plan.md) · [spec.md](./spec.md) · [research.md](./research.md) ·
[data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

**Tests**: **包含**（spec/plan 明令 TDD 先红后绿 + 宪法原则 VI「判据级可追溯」v1.11.0：
每条 SC MUST 挂可判定测试；差分 D-01…D-19 为 spec「差分场景组」MUST 交付项）。差分落
`tests/differential/test_b27f1_subgraph_parity.py`（上游缺席 ⇒ skip · B5F2 纪律）。

**Organization**: 按 `spec.md` 的 **7** 个用户故事分组；US1–US3 为 P1，US4–US6 为 P2，
US7 为 P3。Setup / Foundational / Final（跨切面交付 + Polish）不带故事标签。
**技术路线 = 节点 wrapper 调子图自有执行入口（research R-1）**：L2 调度核心对子图
零感知 · ns / checkpointer 继承 / stream 扇出全部经补丁 config + contextvar 注入。
**冻结裁定表 Q1–Q6 + Q7（spec Clarifications · Q7 = analyze 轮二 2026-12-15 · C1
`.subgraphs` 处置 = 选项 A）只消费不再翻**。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行（**不同文件** / 无未完成依赖）
- **[Story]**: `US1`…`US7` —— 仅**用户故事阶段**的任务带
- 每条任务 MUST 带**精确文件路径**；行尾用 `⇒ FR-xxx · SC-xxx` 标注追溯
- ⚠️ 同一文件的多项修改 MUST 串行（文件冲突点在各任务行内标注 · 汇总见 Dependencies 节）

## 路径约定

- L1（修改）：`src/freegraph/contracts/errors.py`（+`ParentCommand`）· `contracts/__init__.py`
  （49→50）· `contracts/protocols.py:419`（get_graph 签名孪生 + :328/:350/362/372/387
  注记批 · F3②）· `contracts/runtime.py`（EI 注记订正 :57/96 · 形状零改 · F3① · T007③）·
  `contracts/types.py`（:240 Command.graph 注记 · F3③ · T035）· `contracts/run_stream.py`
  （:21/66/123 `.subgraphs` 重读 · Q7/C1 · T038）· `contracts/_delta.py`（:21 owner 收敛 ·
  F5 · T038）
- L2（修改 + **唯一新文件**）：`src/freegraph/runtime/_ns.py`（新 · 层注册表目录前缀已覆盖
  ⇒ 注册表零改动 · G25）· `runtime/superstep.py` · `runtime/_checkpoint.py` ·
  `runtime/_interrupt.py` · `runtime/_state_read.py` · `runtime/_stream_context.py` ·
  `runtime/optional_channels.py`
- L3（修改）：`src/freegraph/_stategraph.py`（add_node 分支 / wrapper / get_state 聚合 /
  get_graph 拍平 / stream ns / V-14·V-20 文案）
- L4（修改）：`src/freegraph/persistence/memory.py`（+ :520/598 delta owner 注记重读 ·
  T038 · F5）· `persistence/sqlite.py`（+ :854 同批）· `persistence/_delta_replay.py`
  （:27 注记重读 · 读侧逻辑零改 · T038 · F5）·
  `persistence/_json.py`（⚠️ `persistence/**` 全文禁上游包名字面量 · B14F1 X-09 门禁 ·
  锚点写「上游 + 仓内相对路径」）
- 零改动核对：`src/freegraph/graph.py`（门面 11）· `runtime/__init__.py`（32）·
  `contracts/graph.py`（Graph/Node/Edge schema）· `rendering/` · `runtime/_static.py` ·
  `harness/demo/target.py`（G29）
- 测试：`tests/runtime/`（守卫 + 单元）· `tests/facade/`（e2e · 四文件）·
  `tests/persistence/` · `tests/differential/`
- 验收：`harness/verification/B27F1/` · 文档注记：`COMPAT.md` 等（拆分而不删）

---

## 基线 / 预登记红点（实施前先读）

**基线**（2026-12-14 实跑 · plan.md Green Baseline）：
`.venv/bin/python -m pytest tests/ -q` ⇒ **3722 passed, 16 skipped**（244.94s ·
16 skip 均为 Windows 分支档）⇒ 实现后 MUST ≥ 该基线且零非登记回退。

| # | 预登记红点（已定位 · 2026-12-14 grep 取证） | 处置任务 |
|---|---|---|
| **RED-1** | `tests/facade/test_runtime_fields.py:112,143` —— `assert info.checkpoint_ns == ""`（B7F3 L-1 常量口径）⇒ T007 EI 真实值落地后必红 | ✅ 已处置（T009 · **拆分而不删**：断言翻转为「任务级全链 ns · 根节点 = `'节点名:task-id'` 非空」段结构判据 · 判据只可更严 · 原判词保留为历史注记 · B7F3 L-1 生效条件兑现同批登记） |
| **RED-2** | `tests/runtime/test_b16f1_fresh_thread.py:148,161` —— 不变项「`checkpoint_ns` 非空 ⇒ 仍失败」⇒ T008 守卫退役后必红 | ✅ 已处置（T009 · 拆分而不删：不变项删 `checkpoint_ns` 分句 · 其余两分句逐字保留 · 替换注记「B27F1 已支持 · 见 D-11」） |
| **RED-3** | `tests/runtime/test_compiled_graph_increment.py:141-144`（`test_get_state_subgraphs_non_default_raises_with_owner`）—— `get_state(subgraphs=True)` ⇒ `NotImplementedError(match="B15F1")` 断言 ⇒ T020 退役后必红（⚠️ **analyze 轮二 F1 订正 2026-12-15**：原登记「:122-144 · match="B8F2"」与现状不符——:120-138 为 stream subgraphs 测试（其 B8F2 NotImplementedError 已在 B8F2 增量轮翻转为元组断言）· 本行按 2026-12-15 grep 实测订正） | T020（实现 + 同批拆分而不删：翻转为真实行为断言或迁差分 D-11 · 原 NotImplementedError 判词保留为历史注记） |
| **RED-4** | `tests/facade/test_b15f1_state_read.py:89-91` —— `get_state(ns="sub")` ⇒ `ValueError` 断言（T004 实施轮扫描新登记 · 2026-12-15）⇒ T008 守卫退役后必红 | ✅ 已处置（T017 后真实行为：未知 ns ⇒ `None` · 拆分而不删注记在案） |
| **RED-5** | `tests/facade/test_b16f1_update_state.py:176-181` —— `update_state(ns="sub")` ⇒ 裸 `ValueError` 断言（T004 扫描新登记）⇒ 守卫退役后走 fresh-thread 基准（FR-031 同款）⇒ 不再抛 | ✅ 已处置（T017 后真实行为：返回 `RunConfig` · 拆分而不删注记在案） |
| **RED-6** | `tests/facade/test_b16f1_time_travel.py:127-135` —— 重放 `match="checkpoint_ns"`（ns 守卫文案）断言（T004 扫描新登记）⇒ T007 守卫退役后走「does not exist」真实行为 ⇒ match 失配 | ✅ 已处置（改 `match="does not exist"` · 原判词保留为历史注记） |
| **RED-7** | `contracts.__all__ == 49` 计数断言 **6 处**（T004 扫描新登记 · 2026-12-15 grep 取证）：`tests/runtime/test_command_purity.py:294` · `test_parse_contract.py:448` · `test_conditional_edge_surface.py:85` · `test_channel_contract.py:362` · `test_conditional_edge_contract.py:428` · `tests/contracts/test_architecture.py:554` ⇒ T035（49→50）后必红 | T035（同批翻转 49→50 · 拆分而不删注记） |
| **RED-8 兜底** | 全量扫描兜底：T004 实施前实跑 + grep 定位**其余**将红断言点（扫描面至少含：saver config 合成键集断言 · stream v2 信封 ns 常量位 · 既有差分用例的 `ExecutionInfo` 字段断言（如 `tests/differential/test_invoke_runtime_parity.py`）· `get_graph` xray 位）⇒ 发现即登记入本表（拆分而不删） | ✅ 扫描完成（2026-12-15）：saver config 断言 = 键访问口径（KEEP-4 证实 · 零红）；v2 信封 ns = KEEP-1/2 覆盖（根 `()` 保持 · 零红）；`test_invoke_runtime_parity.py` D-148 = 复合判词注记（L-1 项退役注记归 T038 文档批 · 零红）；xray 位 = KEEP-3 覆盖（无子图图 · 零红）。另：`tests/persistence/test_memory_saver.py:760` 私有键访问（`_threads["t-dw"]`）⇒ T017 键形变更 ⇒ ✅ 已处置（`("t-dw", "")`） |

| # | 必须保持绿（KEEP） | 说明 |
|---|---|---|
| **KEEP-1** | `tests/facade/test_stream_subgraphs.py`（:49-53 / :108-110 根 `ns == ()` 断言） | root 语义保持（F-6 · I-10）⇒ 恒绿 |
| **KEEP-2** | `tests/runtime/test_compiled_graph_increment.py:113-117`（v2 信封根 `ns=()` + 键集） | 根路径零回归 ⇒ 恒绿 |
| **KEEP-3** | `tests/facade/test_get_graph.py`（xray True≡False / 非 bool 接受 —— 最小图**无子图** ⇒ 拍平无事可做 ⇒  identical） | 非子图路径零改动 ⇒ 恒绿（子图图的 xray 判定归 T030/T033 新文件） |
| **KEEP-4** | `tests/persistence/` B14F1/B15F1/B16F1 既有用例（config 断言均为**键访问**非精确 dict 相等 —— 2026-12-14 grep 取证） | ns 键加性 + 缺省 `''` 零回归 ⇒ 恒绿 |
| **KEEP-5** | `tests/contracts/test_interrupt.py:23-24`（`from_ns` 确定性）+ `tests/contracts/test_architecture.py`（G 门禁） | 契约层既有判据 ⇒ 恒绿（`contracts/__init__.py` 49→50 若触发计数守卫 ⇒ T035 同批更新 baseline 断言 · 拆分而不删） |
| **KEEP-6** | B28F1 defer / B7F1 收官 / B5F1 通道 / B10F1 根层中断既有用例 | I-3 调度核心零子图分支 + 根层抑制零改动（F-9）⇒ 恒绿 |

> **纪律**：RED-1/2/3 MUST 按「拆分而不删 + 判据只可更严」处置（v1.14.0）；KEEP-1…6 MUST
> 保持绿；**MUST NOT 写永久红的 CI**；变红归因先判「是否本 feature 落地形态导致」（v1.11.0）。

## 行数预算（plan.md Scale/Scope）

实现 ~1,200–2,000 行（T006–T008 / T011–T013 / T017–T020 / T024–T025 / T031–T032 /
T035–T036 / T043–T044）· 测试 ~1,200–2,000 行（T003–T005 / T010 / T014–T016 / T021–T023 /
T026–T030 / T033–T034 / T037 / T042 / T045–T046 / T048–T049）· 文档与销账注记 ~600 行
（T038–T041）· 验收脚本 T047（`harness/verification/B27F1/acceptance.py` · ~100–200 行 ·
**单列 · analyze 轮二 D3 补**）· T050 = 验证任务（零新增代码 · 不计）。**MUST NOT 削减判据换行数**。

---

## 追溯表（FR → 任务）

| FR | 内容 | 实现任务 | 判定任务 |
|---|---|---|---|
| FR-001 | 形态① 编译产物直接作节点 | T011 / T012 | T010 / T014 / T015 |
| FR-002 | 形态② 节点内调用（零新增机制） | T012（自然落出） | T010 / T014 |
| FR-003 | 父↔子映射 / 投影语义 | T012（输入过滤面探针） | T014（D-01/02） |
| FR-004 | 子图实例复用 | T012（每次调用独立补丁 config） | T015 / T014（D-03） |
| FR-005 | ns config 载体 + 装配 | T006 | T005 / T009 |
| FR-006 | recast 等价物 | T006 | T005 |
| FR-007 | saver 双后端 ns + serde 边界 | T017 / T018 / T019 | T016 / T021 |
| FR-008 | EI.checkpoint_ns 真实值（L-1） | T007 | T005 / T009（RED-1） |
| FR-009 | stream ns 真实层级 | T013 | T022 / T021（D-09） |
| FR-010 | get_state(subgraphs=) 真实行为 | T020 | T021（D-11）/ T009·T020（RED-3） |
| FR-011 | 跨层中断冒泡（ns 标识） | T024 | T023 / T026 |
| FR-012 | resume ns 定向回投 | T025 | T023 / T026 |
| FR-013 | 失败信号 B10F1 口径一致 | T024 / T025 | T023 / T026（D-08） |
| FR-014 | map by id 不越界（Q2） | T025（边界守卫） | T003（负向守卫） |
| FR-015 | xray 递归数据面 | T031 / T032 | T030 / T033（D-10） |
| FR-016 | 渲染面零改动（Q3） | ——（消费核对） | T030 |
| FR-017 | Send → 子图节点（载体级） | T036 | T034 / T037（D-12） |
| FR-018 | PARENT 载体（Q1 · 语义归 B9F1） | T035 / T036 | T034 / T037（D-13）/ T003 |
| FR-019 | None 继承父图 saver | T012（补丁面） | T027 / T029（D-14） |
| FR-020 | True 旗标 + 根图判词不改 | T012 / T028 | T027 / T029（D-15/16） |
| FR-021 | E-56b 复核（Q4 二分支） | T028 | T029（D-17）/ T041（X-01 处置） |
| FR-022 | 承接清单 15 条逐条（analyze 轮二订正 · 原 14） | T038 / T039 | T040 |
| FR-023 | COMPAT 销账批 | T038 | T040 |
| FR-024 | 追认单签署 | T041 | T048 |
| FR-025 | 零依赖红线 | ——（纪律） | T003 / T050 |
| FR-026 | 层纪律 / 署名头 | T006（注册表覆盖核对） | T003 / T050 |
| FR-027 | 差分落点 + 碰撞扫描 | T049 | T049（留档即判据） |
| FR-028 | 只读基准零改动 | T046 | T050 |
| FR-029 | DeltaChannel 写侧三件（Q6） | T043 / T044 | T042 / T045（D-19） |

## 追溯表（SC → 任务 · 宪法 v1.11.0 判据级覆盖）

| SC | 内容 | 判定任务（MUST 为测试/可执行判据 · 非实现任务） |
|---|---|---|
| SC-001 | 核心场景差分 SAME 率 100% | T014 + T021 + T026 + T029 + T033 + T037 + T045 + T049（汇总） |
| SC-002 | 承接清单 15/15 可追溯（analyze 轮二订正 · 原 14/14） | T040（三态记录逐条）+ T038/T039（落盘核对） |
| SC-003 | 跨层 HITL 100% + 对跑一致 | T023（单元）+ T026（差分 D-06/D-07） |
| SC-004 | 子图事件 100% 带真实 ns | T022（单元）+ T021（差分 D-09） |
| SC-005 | xray 导出包含率 100% | T030（单元）+ T033（差分 D-10） |
| SC-006 | 全量零非登记回退 | T003 + T004 + T009 + T040 + T050 |
| SC-007 | C26 契约兑现 | T038（Q8 状态列）+ T050 |
| SC-008 | 零新增依赖 | T003（守卫）+ T050（门禁断言） |
| SC-009 | 追认单签署全覆盖 | T041（签署落盘）+ T048（守卫断言 · 记录之后） |
| SC-010 | 步 22 销账 · 下游解锁 | T038（COMPAT 更新）+ T050 |

---

## Phase 1: Setup（共享基础设施 · 零代码）

**Purpose**: 基线复核与对照侧确认

- [X] T001 复跑全量回归确认 Green Baseline：`.venv/bin/python -m pytest tests/ -q` ⇒ 期望 **3722 passed, 16 skipped**（2026-12-14 基线）；数字变化 ⇒ 先查原因再实施；结果回填本文件「基线」节（✅ 2026-12-15 实施轮复跑 = **3722 passed, 16 skipped** · 220.86s · 与基线一致）
- [X] T002 [P] 确认差分对照侧：`.venv/bin/python -c "from importlib.metadata import version; print(version('langgraph'))"` ⇒ 期望 `1.2.11`；缺席 ⇒ 差分自动 skip（不阻塞）；⚠️ 版本变化 ⇒ MUST 先重核全部上游锚点再实施（原则 XI 纪律③ · spec Upstream Parity 头）（✅ 2026-12-15 实测 = 1.2.11 · 锚点无需重核）

---

## Phase 2: Foundational（阻塞性前置 · 所有故事共享 · TDD 先红后绿）

**Purpose**: 冻结面守卫先行 + RED 清单实测化 + ns 载体地基（WP-0 + WP-1 · research R-2）。
**⚠️ CRITICAL**: 本阶段完成前，任何用户故事不得开工。

- [X] T003 [P] 冻结面负向守卫（**恒绿** · 先行 · data-model §5 F-1…F-12 逐项）于 `tests/runtime/test_b27f1_freeze_guards.py`（⚠️ 落点纪律：`tests/contracts/**` 受 G2 内部 import 档 ⇒ 不得 import freegraph 顶层/runtime/graph · b28f1 实施轮教训先例 · plan 登记项 6）：`freegraph.runtime.__all__` 长度 == 32 且集合不变 · 门面 `__all__` == 11 · `CheckpointTuple` 恰 3 字段 · `Graph`/`Node`/`Edge` schema 逐字 · B8F2 `(ns, 四键信封)` 元组形状 · `_resolve_run_checkpointer` 四分支判词（`__pregel_checkpointer` 键 `_stategraph.py:152`）· 根图 `True` ⇒ `RuntimeError("checkpointer=True cannot be used for root graphs.")` 文案逐字 · 根图语境 V-14/V-20 判词 · `_resume_graph:3295-3310` map-by-id 路径零改动（FR-014 边界）· 无子图图行为基线抽验 ⇒ FR-025 · FR-026 · SC-006 · SC-008
- [X] T004 [P] RED 清单全量实测化：实施前跑全量 + grep 定位守卫文案/常量口径的**全部**既有断言点 ⇒ 逐条 `文件:行号` 登记入本文件「预登记红点」表（已知 RED-1…RED-3 之外的扫描面：saver config 合成键集断言 · stream v2 信封 ns 位 · 既有差分 `ExecutionInfo` 字段断言（含 `tests/differential/test_invoke_runtime_parity.py`）· `get_graph` xray 位）⇒ SC-006（v1.11.0 实测化前置）
- [X] T005 [P] ns 载体红测试（**先红** · TDD）于 `tests/runtime/test_b27f1_ns.py`：① `assemble_task_ns` 判定式（data-model §2.1 逐字：`parent_ns + NS_SEP + name`（parent_ns=="" 无前缀段）→ `+ NS_END + task_id`）② `recast_checkpoint_ns` ≡ 上游 `_internal/_config.py:38-50` 表达式 ③ 三表征互不换算（I-2 · config str / stream tuple / EI 全链 · MUST NOT 统一化）④ 守卫退役断言（`checkpoint_ns` 非空不再 ValueError · RED-2 联动）⑤ EI 任务级全链（根节点 = `'节点名:task-id'` **非空** · P-EI 判词 · RED-1 联动）⇒ FR-005 · FR-006 · FR-008 · SC-006
- [X] T006 新建 L2 `src/freegraph/runtime/_ns.py`（署名头 G5/G20/G30 · 模块 docstring 首语句 · 层注册表目录前缀 `src/freegraph/runtime/` 已覆盖 ⇒ **注册表零改动** · G25 合规核对记录）：`NS_SEP="|"` / `NS_END=":"` / `"checkpoint_ns"` 键名常量（上游 `_internal/_constants.py:58/87/89` 逐字）+ `assemble_task_ns` + `recast_checkpoint_ns` + `ns_to_stream_tuple`（`split(NS_SEP)` · 上游 `_loop.py:367-371`）+ `parent_frame_ns`（上游 `_retry.py:544-570` 剥段语义）+ 嵌套旗标 contextvar（bind/get · R-4）⇒ FR-005 · FR-006 · I-1 · I-2
- [X] T007 [P] `src/freegraph/runtime/superstep.py` 两处：① ns 守卫退役（:3093-3099 `_first_graph` 显式重放路径 · 显式失败 ⇒ 真实行为 · 判据更强）② `ExecutionInfo` 构造位（:1701-1709 · :1703 常量 `""` ⇒ **任务级全链 ns** · L-1 生效 · P-EI 形状：根节点亦非空）+ ③ `src/freegraph/contracts/runtime.py:57/96` 注记订正（「v1 恒 `""`（L-1 → B27F1）」过期 · 拆分而不删 · 形状零改 · **F3① · analyze 轮二增补**）⇒ FR-008 · SC-006
- [X] T008 [P] `src/freegraph/runtime/_checkpoint.py`（:62-67 `config_for_checkpoint` 加 `checkpoint_ns` 键 · 根 = `''` · 子 = 任务级 ns）+ `src/freegraph/runtime/_state_read.py`（:57-59 守卫退役 ⇒ ns 感知读取 · get_state/get_state_history/时间旅行三入口可达面同批）——与 T007 不同文件可并行 ⇒ FR-007 前置 · FR-010 前置
- [X] T009 既有红断言处置（**拆分而不删** · 判据只可更严）：RED-1 `tests/facade/test_runtime_fields.py:143`（翻转 + 历史注记 + B7F3 L-1 生效条件兑现登记）· RED-2 `tests/runtime/test_b16f1_fresh_thread.py:148-161`（删 `checkpoint_ns` 分句 · 其余逐字）+ T005 红测试转绿 + T003 保持绿 + 定向回归 `.venv/bin/python -m pytest tests/runtime tests/facade tests/persistence tests/contracts -q`（对照基线）⇒ SC-006

**Checkpoint**: ns 载体就绪（装配/recast/三表征/EI/守卫退役全绿）—— 用户故事可开工。

---

## Phase 3: User Story 1 - 编译子图直接作节点 + 节点内调用两形态（Priority: P1）🎯 MVP

**Goal**: `add_node` 接受编译产物（共享键直通 · 零 wrapper）+ 节点内调用子图（wrapper
映射）；父循环零感知（R-1）；失败信号与上游实证对齐。

**Independent Test**: 与上游同款两形态图双跑对比——节点执行序列 / 最终状态 / 失败信号
逐项一致（quickstart §1.1/§1.2 可独立复现）。

### Tests for User Story 1

- [X] T010 [P] [US1] 红测试（**先红** · TDD）于 `tests/facade/test_b27f1_subgraph_e2e.py`：US1-1…4 四场景（共享键直通零 wrapper / 不同 schema wrapper 映射 / 同实例复用 / 非法形态失败信号）⇒ FR-001 · FR-002 · FR-003 · FR-004

### Implementation for User Story 1

- [X] T011 [US1] L3 `src/freegraph/_stategraph.py` `add_node` 编译产物接受分支（:1545-1679 校验链 · :1609 `TypeError "requires a callable action"` / :1620 `TypeError "must be a str or a callable"` 两位加「是 `CompiledGraph`」接受分支 · 非法形态失败信号与上游实证对齐 · 保留名/重复检查（:1622-1631）零改动）⇒ FR-001
- [X] T012 [US1] L3 `src/freegraph/_stategraph.py` `_build_spec`（:1990-2140）子图 wrapper：`_NodeRecord.action` 为 `CompiledGraph` ⇒ `NodeSpec.run` = 子图调用 wrapper——**每次调用独立构造补丁 config**（data-model §1.3 键表：ns 装配（T006 helper）/ `__pregel_checkpointer` = 父已解析 saver（`_resolve_run_checkpointer:167-192` **分支②透传 · 四分支判据零改动** · R-3）/ stream 扇出适配器绑定（T013）/ 嵌套旗标置位（T024 消费）· `thread_id`/`recursion_limit` **继承不扣减**（上游 `_algo.py:711-714` 对位 · R-11）· 无共享可变态（KR-8））· 子图终值 ⇒ 节点结果走既有合并路径 ⇒ FR-001 · FR-002 · FR-019 前置 · I-3
- [X] T013 [US1] L2 `src/freegraph/runtime/_stream_context.py` DuplexStream 等价扇出适配器（子事件**双落**：子层队列 + 父队列 · ns 元组 = 子层 loop ns `split(NS_SEP)` · 上游 `_loop.py:149-155/323-324` 对位 · 只挂扇出不改父会话（KR-1））+ L3 `src/freegraph/_stategraph.py` :1135-1138 / :715 ns 常量 ⇒ 真实值（B8F2 形状零破 F-6 · KEEP-1/2 联动）——⚠️ `_stategraph.py` 与 T011/T012 同文件 ⇒ 串行 ⇒ FR-009 · I-10

### 差分与边界验证（User Story 1 · 实现转绿后）

- [X] T014 [P] [US1] 差分 D-01 / D-02 / D-03 于 `tests/differential/test_b27f1_subgraph_parity.py`（新文件 · `pytest.importorskip` 两式任一 · D- 编号全仓碰撞扫描留档 FR-027）：**输入过滤面 + 终值写回映射以实测钉死**（research R-1 开放点 · 上游 `graph/state.py:1495-1505` `_get_updates`/`_get_root` + `output_keys` 对位）；父子同名键但归约器不同 = 沿用既有通道层判据（B4F1/B5F1 · Edge Case · 实测对位上游 · 子图机制内不另立口径）⇒ FR-001…FR-004 · SC-001
- [X] T015 [P] [US1] 单元追加于 `tests/facade/test_b27f1_subgraph_e2e.py`（⚠️ 与 T010 同文件 ⇒ 串行）：wrapper 边界（独立补丁 config · KR-8）/ 静态中断点施于子图节点名**天然命中**（`src/freegraph/runtime/_static.py:37-102` 成员语义 · Edge Case · 该文件零改动）/ 三层嵌套 ns 链（`'mid:<tid>|inner:<tid2>'` · E-a 形状）⇒ FR-004 · SC-001

**Checkpoint**: US1 独立可验收（**MVP** = C26 本体）——quickstart §1.1/§1.2 + D-01…D-03 通过。

---

## Phase 4: User Story 2 - `checkpoint_ns` 贯穿 config / checkpoint / saver（Priority: P1）

**Goal**: ns 四件全真值——saver 载荷 ns（双后端）· EI 全链（T007 已落 · 本阶段 e2e 判定）·
stream 事件真实 ns · `get_state(subgraphs=True)` 真实聚合。

**Independent Test**: 双层图 + checkpointer 运行后断言 saver 载荷 ns / EI 值 / stream ns
元组 / get_state 快照四件（quickstart §1.3 · 均可脱离其他故事独立判定）。

### Tests for User Story 2

- [X] T016 [P] [US2] 红测试（**先红**）于 `tests/persistence/test_b27f1_ns_roundtrip.py`：MemorySaver `(thread, ns)` 寻址 + put 合成 config ns 键 · Sqlite 开列缺省 `''` 零回归 · `_snapshot_from_row` ns 入 config · JSON serde 往返不丢 ns（US2-1）⇒ FR-007

### Implementation for User Story 2

- [X] T017 [US2] L4 `src/freegraph/persistence/memory.py`：`put` 合成 `snapshot.config` 加 ns 键（:280-283 位）+ `get_tuple`/`list` 过滤键 `(thread_id, ns)`（:164-178 / :180-233 · **缺省 `''` = 既有行为逐字** · 存量零回归 KEEP-4）⇒ FR-007 · I-9
- [X] T018 [US2] L4 `src/freegraph/persistence/sqlite.py`：**开列**五处查询（get_tuple :312-330 · `_load_writes` :279-295 · list :384 · put :434-443 · put_writes :551-570 · 缺省 `''` 逐字零回归 · 表结构零改动 F-10）+ `_snapshot_from_row`（:248-277）ns 入 `configurable` —— ⚠️ `persistence/**` 禁上游包名字面量（B14F1 X-09）⇒ FR-007 · I-9
- [X] T019 [P] [US2] L4 `src/freegraph/persistence/_json.py` serde 边界表同批扩展：ns 纯字符串确认 + delta 计数器 2 元 list 预登记（T043 联动）· B15F1 X-05 纪律（不可互读形态显式失败口径不变）⇒ FR-007
- [X] T020 [US2] L3 `src/freegraph/_stategraph.py` `get_state(subgraphs=True)` 聚合（:1401-1405 `NotImplementedError` 退役 · 上游 `main.py:1145-1227/1392-1466` 母版：`recurse = checkpointer if subgraphs else None` / 非递归 ⇒ 标记 config `{thread_id, checkpoint_ns}` / 递归 ⇒ 嵌套 `StateSnapshot` 聚合 / 裸 ns 无 checkpointer 键自路由 :1404-1416）+ **RED-3 同批处置**（拆分而不删）——⚠️ `_stategraph.py` 串行链 ⇒ FR-010 · P-14 · SC-006

### 差分与 e2e 验证（User Story 2 · 实现转绿后）

- [X] T021 [P] [US2] 差分 D-04 / D-05 / D-09 / D-11 于 `tests/differential/test_b27f1_subgraph_parity.py`（⚠️ 与 T014 同文件 ⇒ 串行）⇒ FR-007 · FR-009 · FR-010 · SC-001 · SC-004
- [X] T022 [P] [US2] stream ns e2e 单元追加于 `tests/facade/test_b27f1_subgraph_e2e.py`（⚠️ 与 T010/T015 同文件 ⇒ 串行）：子层事件**先于**父层 updates（P-hitl 顺序判词）· root `()` 保持 · 非 `subgraphs=True` 路径零改动（KEEP-1/2 同源强化）· 多 mode（values/updates）ns 一致 ⇒ FR-009 · SC-004

**Checkpoint**: ns 四件独立可判（quickstart §1.3）——`get_state(subgraphs=)` 显式失败销账。

---

## Phase 5: User Story 3 - 跨层 `interrupt` / `resume`（Priority: P1）

**Goal**: 子图中断向上冒泡（ns 标识 · 双层级 `__interrupt__` 事件）+ `Command(resume)`
按 ns 定向回投（节点起点重跑）；根层行为零改动；map-by-id 不越界（Q2）。

**Independent Test**: 双层图「子图中断 → 顶层捕获 → resume → 续跑完成」与上游对跑事件
序列 / 最终状态逐项一致（quickstart §1.4 · P-hitl 形状）。

### Tests for User Story 3

- [X] T023 [P] [US3] 红测试（**先红**）于 `tests/runtime/test_b27f1_interrupt_ns.py`：① 冒泡双层级 `__interrupt__` 信封事件（同一 Interrupt · id = ns 派生 blake2b-128 · 子层先 · P-hitl）② 根 `invoke` **不抛**（挂起态返回）③ resume 定向回投（从节点起点重跑）④ 三层嵌套逐层 ns ⑤ 无 saver resume 失败信号 B10F1 口径（不静默降级 · 上游文案母版 `_loop.py:905-908`）⑥ HITL 后 saver ns 分布（根 `''`×N + 子 `'child:<tid>'`×M）⇒ FR-011 · FR-012 · FR-013 · SC-003

### Implementation for User Story 3

- [X] T024 [US3] L2 冒泡门 + id 派生：`src/freegraph/runtime/superstep.py` 抑制门嵌套条件（:2720-2737：嵌套 ⇒ 子层 ns `_write_suspend` 等价物持久化 `__interrupt__` 写后**重抬** · 根层捕获/抑制/挂起路径**零改动** F-9 · 上游 `is_nested` 门 `_loop.py:314/1336` 对位 · R-4 旗标载体 = T006 contextvar）+ `src/freegraph/runtime/_interrupt.py`（`from_ns` id 派生激活 :220-266 · scratchpad 按子层 ns 隔离 · B1F1 载体激活 · blake2b DIFF 登记保持）——⚠️ `superstep.py` 串行链（T007 同文件）⇒ FR-011 · FR-013 · I-5
- [X] T025 [US3] L2 resume 穿透：`src/freegraph/runtime/superstep.py` `_resume_graph`（:3233-3362：`__resume__` 写穿透嵌套 + RESUMING 旗标传播（configurable 内部键 `__pregel_resuming` · `__pregel_checkpointer` 双下划线先例）+ 子层重入当延续（上游 `_algo.py:1280-1345` 三源扫描之全局源 + `_loop.py:859-872/1068-1074/894` 对位）· **map-by-id :3295-3310 零改动**（FR-014 边界守卫 · Q2））——⚠️ 同文件串行 ⇒ FR-012 · FR-014 · I-6
- [X] T026 [P] [US3] 差分 D-06 / D-07 / D-08 于 `tests/differential/test_b27f1_subgraph_parity.py`（⚠️ 串行）⇒ FR-011…FR-013 · SC-001 · SC-003

**Checkpoint**: 跨层 HITL 全旅程闭环（quickstart §1.4）——Q2 边界守卫绿。

---

## Phase 6: User Story 4 - checkpointer 继承语义（Priority: P2 · Q4 = A）

**Goal**: 子图 `None` 继承父图 saver · 子图 `True` = 继承旗标合法 · **根图 `True` ⇒
`RuntimeError` 判词一字不改** · E-56b 复核二分支落地。

**Independent Test**: 子图不挂 checkpointer 的嵌套图运行后 saver 出现子图层 checkpoint；
根图 `True` 回归断言保持绿（quickstart §1.7）。

### Tests for User Story 4

- [X] T027 [P] [US4] 测试于 `tests/facade/test_b27f1_inherit.py`（新文件）：None 继承（子层 checkpoint 落父 saver · E-c 同形状）/ 子图 `True` 旗标合法（不触根失败路径）/ **根图 `True` ⇒ `RuntimeError` 文案逐字回归（D-16 · B7F2 已签判词 · T003 守卫同源）** / 继承递归（三层图子中有子均落根 saver）⇒ FR-019 · FR-020 · SC-001
- [X] T028 [US4] E-56b 复核探针（FR-021 · Q4 二分支 · KR-6）：ns 载体就位后对 `True` + config 覆盖组合复测（上游对位 `main.py:2807-2809` · `KeyError('checkpoint_ns')` 位）——上游同款自然成立 ⇒ 按上游落地 + 回溯 B7F2 注记（拆分而不删）；分层接缝形态差异 ⇒ X-01 偏离登记；探针结果落 `harness/verification/B27F1/manual-verification.md` 遗留问题节 + `_resolve_run_checkpointer` docstring 注记（:178-183 既有注记更新）⇒ FR-021 · SC-001
- [X] T029 [P] [US4] 差分 D-14 / D-15 / D-16 / D-17 于 `tests/differential/test_b27f1_subgraph_parity.py`（⚠️ 串行 · D-17 判词按 T028 结果落）⇒ FR-019…FR-021 · SC-001

**Checkpoint**: 继承语义与根图判词双绿（Q4 = A 落地闭环）。

---

## Phase 7: User Story 5 - `get_graph(xray=True)` 递归数据面（Priority: P2 · Q3 = A）

**Goal**: xray 拍平递归（`:` 路径前缀链 · 替换三条件 · 深度语义四形态）；渲染面零改动。

**Independent Test**: 嵌套图 `get_graph(xray=True)` 含子图内部节点/边 · 与上游结构对跑
一致 · `draw_mermaid()` 零改动出图（quickstart §1.5）。

### Tests for User Story 5

- [X] T030 [P] [US5] 红测试（**先红**）于 `tests/facade/test_b27f1_xray.py`：四深度形态（`True` / `1` / `2` / `0`≡`False` · P-xray 判词：正 int 递减 · `True`/负 int 不限 · `0`/`False` 不穿透）/ 替换三条件（子图节点数>1 ∧ 占位存在 ∧ trim 首尾后首尾唯一 · 缺一保留占位）/ `Node(id="父:子", name="子")` 显式构造（F-5 零破）/ 占位边重指 / `draw_mermaid()` 消费核对（零改动 · `_safe_id` 对 `:` 转义）/ `get_subgraphs` 等价物直接检查面（wrapper 形态子图不进 = 登记语义 · R-7⑤）⇒ FR-015 · FR-016 · SC-005

### Implementation for User Story 5

- [X] T031 [US5] 签名加宽：`src/freegraph/contracts/protocols.py:419` 孪生 `xray: int | bool = False` + **同文件注记批（F3② · analyze 轮二增补 · 拆分而不删）**：`:328` 签名表行（`xray=False` → `int|bool` 口径）· `:387`「**子图实现属 v2**（C26）；v1 只保签名兼容」过期措辞修正（v2 已取消）· `:350/362/372` get_state owner 注记重读 + `src/freegraph/_stategraph.py:1373-1385`（:1376 值忽略位联动 T032）+ `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` 同批（B7F2 先例 · analyze 轮二补全路径）——⚠️ `_stategraph.py` 串行链 ⇒ FR-015
- [X] T032 [US5] L3 `src/freegraph/_stategraph.py` `_export_graph`（:633-643）拍平/替换实现（上游 `_draw.py:257-275` 三条件同构 · `:` 前缀链 · 深度语义上游 `main.py:850-857` 逐字 · 发现面 = `NodeRecord.action` 直接检查（结构 DIFF ③ 登记 · 追认包列明））——⚠️ 同文件串行 ⇒ FR-015 · I-8
- [X] T033 [P] [US5] 差分 D-10 于 `tests/differential/test_b27f1_subgraph_parity.py`（⚠️ 串行 · 三层图四深度 + 单子图节点 / 首尾歧义保留占位边界 · KR-4）⇒ FR-015 · SC-001 · SC-005

**Checkpoint**: xray 数据面判词钉死（KEEP-3 恒绿 = 非子图路径零改动证明）。

---

## Phase 8: User Story 6 - `Send` 跨层载体 + `Command.PARENT` 载体通道（Priority: P2 · Q1 = A）

**Goal**: `Send` 以子图节点为目标（载体级）· 子图语境 `Command(graph=PARENT)` ⇒
`ParentCommand` 冒泡 + ns 重写 helper 就位；**根图 V-14/V-20 判词一字不改**；
claim/delivery = 步 23 B9F1（边界守卫）。

**Independent Test**: Send→子图节点 fan-out 与上游一致；PARENT 载体冒泡可判而**无投递
语义**（断言不含 delivery）；根图语境失败信号不翻转（quickstart §1.6）。

### Tests for User Story 6

- [X] T034 [P] [US6] 红测试（**先红**）于 `tests/facade/test_b27f1_send_parent.py`（新文件）：`Send("child", arg)` fan-out 施于子图节点（V-19 成员检查天然通过 · B11F1 描述符契约零破）/ 子图节点返回 `Command(graph=Command.PARENT)` ⇒ `ParentCommand` 冒泡（载体级）/ **根图语境 V-14·V-20 判词不翻转（负向断言）** / 子图语境 Send `__parent__` 通道存在性（**断言不含投递语义** = Q1 边界守卫）/ 两层 fan-out 叠加（Send 施于子图节点 + 子图内部再 fan-out · Edge Case · 行为实测钉死）⇒ FR-017 · FR-018 · SC-001

### Implementation for User Story 6

- [X] T035 [US6] L1 `ParentCommand` 符号：`src/freegraph/contracts/errors.py` 新增 `ParentCommand(FreegraphError)`（上游 `errors.py:129` ⊂ GraphBubbleUp 对位 · **父类适配 = 结构 DIFF ② 登记** · COMPAT :167 异常族判词保持）+ `src/freegraph/contracts/__init__.py` `__all__` **49 → 50** + baseline 断言同批（F-3 唯一计数变更 · KEEP-5 联动 · 追认逐条列明）+ `src/freegraph/contracts/types.py:240` `Command.graph` 槽位注记订正（「freegraph v1 无子图」过期 + 「归 B10F1」与 COMPAT :42/Q1「语义兑现 = 步 23 **B9F1**」不符笔误 · 拆分而不删 · **F3③ · analyze 轮二增补**）⇒ FR-018
- [X] T036 [US6] L2/L3 载体分支：`src/freegraph/runtime/superstep.py` `_normalize_command`（:1021-1029：子图语境 ⇒ `raise ParentCommand(command)`（上游 `graph/state.py:1761` 对位）+ `parent_frame_ns` 重写（T006 helper）· **根图语境 V-14 判词一字不改** · 过期文案「子图属 v2 能力（跨层传播归 C26 · v2）」修正 = **两处**（:1030 `_normalize_command` + :1151 `Command.goto='__parent__'` 解析路径 · **F2 订正 · analyze 轮二增补** · 拆分而不删 · 判词本体不变）+ `src/freegraph/runtime/_fanout.py` `validate_send`（:106-112 V-20 子图语境通道 · 根语境判词不改 + **文案指针修正**（:110「归 B27F1（v1 · 当前未实现）」→「语义归 B9F1 · 载体已由 B27F1 交付」· **I1** · 拆分而不删 · raise 面不变））——⚠️ `superstep.py` 串行链 ⇒ FR-017 · FR-018 · I-7 · Q1 边界
- [X] T037 [P] [US6] 差分 D-12 / D-13 于 `tests/differential/test_b27f1_subgraph_parity.py`（⚠️ 串行 · D-13 判词按 Q1 口径「载体级传播通道」· Send `__parent__` 上游对位以实测钉死）⇒ FR-017 · FR-018 · SC-001

**Checkpoint**: 载体通道就位 · 边界守卫绿（:42 行销账归步 23 B9F1 · 本步不重复销账）。

---

## Phase 9: User Story 7 - 已签判据同批销账与治理闭环（Priority: P3）

**Goal**: 承接清单 15/15 三态记录（analyze 轮二订正 · 原 14 · #15 = Q7）· COMPAT/文档/
代码注记同批销账（措辞与 Q1–Q7 一致）· 冻结断言实测化 · **§2.5 真实模型轮处置登记
（C2）** · 追认**单签署逐条列明**。

**Independent Test**: 销账表 15/15 可追溯（analyze 轮二订正 · 原 14/14）；全量回归对绿基线零非登记回退；追认文件单
签署且逐条列明全部处数。

- [X] T038 [P] [US7] COMPAT 销账批 + 代码注记同批重读（`COMPAT.md` · **拆分而不删** · 措辞与冻结裁定表 Q1–Q7 一致）：:59 B27F1 行（「传播」→「载体级传播通道」重读）/ :107 步 22（状态更新）/ :148 依赖边三行（下游解锁）/ :36 B7F1（措辞不越界）/ :37 B7F2 E-56b 注记（按 T028 结果）/ :38 B7F3 L-1（生效）/ :40 B8F2 余量（本体落库）/ :42 B9F1（**不重复销账**）/ :43 B10F1（「依赖登记」重读）/ :46-47 B14F1·B15F1（ns + delta owner = B27F1 重读）/ :50 B22F1（数据面销账措辞）/ 功能域行 B·C·D / 机读行 :164 Command 语义段② / :179 CompiledGraph / :198 ExecutionInfo / **机读行 :199 GraphRunStream（analyze 轮二增补 · Q7/C1：「`.subgraphs` 恒空（B27F1 承接）」→ 能力边界现状 + 具名承接方 = B8F2 后续增量（sync v3 StreamMux）措辞重读）** / **:117 关键路径行 = 历史事实保持 · 不改措辞（A1 · T040 三态记录）** / **代码注记同批重读（拆分而不删 · 零行为变化）**：`src/freegraph/contracts/run_stream.py:21/66/123`（Q7/C1）+ `contracts/_delta.py:21` · `persistence/memory.py:520/598` · `persistence/sqlite.py:854` · `persistence/_delta_replay.py:27`（delta owner 双归属 → 「owner = B27F1（Q6 裁定 2026-12-14）」收敛 · **F5** · 措辞独立于交付状态）（⚠️ `memory.py`/`sqlite.py` 同文件已有 T017/T018 先行 ⇒ 本任务 = US7 收口 · 天然满足 · 见同文件串行链表）⇒ FR-022 · FR-023 · SC-002 · SC-010
- [X] T039 [P] [US7] 周边文档同批：`harness/reports/Q8-图运行时最小契约.md` C26 状态列（:275 行 · ⚠️ **analyze 轮二锚点订正**：原登记「:92 旧定位按现状快照口径保留」失效——:92 为空行且 Q8 全文 grep「仅签名兼容 / 无子图穿透」0 命中；该旧定位实际位置 = 立项书 :554（本任务②已覆盖）；Q8 旧措辞按拆分而不删原则处置）+ `harness/features/README.md` 六处（:128/:140/:181/:197/:216/:366）+ 各 spec 注记（`specs/b7f3-invoke-full-state/spec.md` L-1 · `specs/b14f1-checkpointer-memory-saver/spec.md` ns 行 + I-1/I-10 · `specs/b15f1-sqlite-saver-state-history/spec.md` ns 行 · `specs/b16f1-update-state-time-travel/spec.md` L 表 · `specs/b8f2-stream-modes/` 余量行 · `specs/b7f2-compile/spec.md` E-56b 注记 + **`harness/proposals/立项书.md` 三处**：① §5.2 总表 **B27F1 行补行**（提示词初稿义务「立项书 §5.2 无本行 ⇒ 立项时补行」· B31F1 补行先例 :509 · 销账时带交付注记）② :343 §4.6 子图行 / :554 C26 行 / :1221 D9 =「子图 = v2 / 未排 feature」旧表述**被取代历史注记**（B28F1 :347 defer 行先例 · 拆分而不删 · :343 注记含「PARENT 语义兑现 = 步 23 B9F1 · Q1 边界 · C26 运行期载体 = 本 feature」）③ §3.3 编号注记（:311「追加 B27」已存在 · 仅核对）⇒ FR-022 · SC-002 · SC-007
- [X] T040 [US7] 冻结断言实测化 + 承接裁定表：绿基线（3722/16）对照 ⇒ 变红断言逐条 `文件:行号` + 原因 + 处置（拆分而不删 + 不弱于原判据 · v1.11.0/v1.14.0）；承接清单 **15/15** 条（analyze 轮二订正 · 原 14/14 · #15 = C1/Q7 `.subgraphs` · 含 :117「历史事实保持」与 :199「措辞重读」两态 · A1/Q7）「销账 / 再读 / 措辞重读」三态记录（零遗漏 · 落点可追溯）⇒ 落 `harness/verification/B27F1/manual-verification.md` 附节 ⇒ SC-002 · SC-006 · US7-1/2
- [X] T041 [US7] 追认文件 `harness/verification/B27F1/manual-verification.md`：五段式（验证环境/步骤/实际输出/结论/遗留问题）+ fake 轮转录 + **§2.5 真实模型轮处置登记（门禁 5 · C2 修复 · analyze 轮二增补 · MUST NOT 静默缺位）**：B27F1 场景全部为模型无关的确定性子图逻辑 ⇒ 真实模型轮**不适用**（显式登记 · MUST NOT 静默择一 · B29F1/B28F1 同款口径）· 替代口径 = fake 轮 / 脚本化确定性场景 + 差分全绿 · 项目级真实模型面由 B25F1 终验双跑覆盖 + **追认单签署逐条列明**（结构 DIFF 4 处 + 冻结面变更 5 处 + X-01 复核结果 + V-14 文案修正（两处 · F2）+ V-20 文案指针修正（I1）+ delta 缺省常量零 env 偏离 · 每条带上游对照 + 理由 + 日期 · v1.18.1 计数口径 · **未签署前 MUST NOT 合入**）⇒ FR-024 · SC-009

**Checkpoint**: 治理闭环（15/15 可追溯 · §2.5 真实模型轮处置登记在案 · 单签署落盘）。

---

## Phase 10: Final — 跨切面交付（FR-029 delta 写侧）+ Polish & 验收

**Purpose**: FR-029（Q6 = A · 与子图机制**正交** · 可与任意 US 阶段并行）+ 差分收尾 +
验收 + 终验。

- [X] T042 [P] FR-029 红测试（**先红**）于 `tests/runtime/test_b27f1_delta_write_side.py`：双触发（`snapshot_frequency` 缺省 1000 / `DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT` **5000 源码内置常量 · 零 env**（上游 getenv 不照抄 · `recursion_limit=10007` 先例））/ blob 落位 `_DeltaSnapshot(value)` / 计数器增量规则（s 恒 +1 · u 仅写入轮 +1 · exiting 防双计 · 快照后归零 · 上游 `_loop.py:1111-1124/1154-1155` 逐字）/ seed 真实可读 / 计数器 serde 往返 ⇒ FR-029 · SC-001
- [X] T043 [P] L2 delta 写侧：`src/freegraph/runtime/superstep.py` 计数器账本（`dict[通道名, (updates, supersteps)]` · metadata 持久化）+ `src/freegraph/runtime/_checkpoint.py` blob 写（双触发谓词 = 上游 `_checkpoint.py:50-71` `delta_channels_to_snapshot` 对位 · blob 写位 :180-201 对位 + channel-version bump）+ `src/freegraph/runtime/optional_channels.py` 写侧配合（**类形状零改动** · `checkpoint()` 恒 `_MISSING` :420-423 语义保持）——⚠️ `superstep.py`/`_checkpoint.py` 串行链（T007/T008/T024/T025/T036 同文件）⇒ FR-029 · I-11
- [X] T044 [P] L3 账本键写侧：`src/freegraph/_stategraph.py` 调度侧把「本线程 DeltaChannel 通道名集合」写 `metadata["scheduler"]["delta_channels"]`（**additive 键** · b14f1 第二轮 Q1 裁定对位 · F-11 · 读侧 `src/freegraph/persistence/memory.py:517-565` **零改动** ⇒ `prune` 跳过判定生效）——⚠️ 串行链 ⇒ FR-029 · I-11 · SC-001
- [X] T045 [P] 差分 **D-18 / D-19** 于 `tests/differential/test_b27f1_subgraph_parity.py`（⚠️ 串行 · D-18 = recursion_limit 跨层计数 · 判词 = **形状对位**（limit 值继承 / 各层独立计数 / 谁先错）**非边界数值**（B28F1 R-3 分叉登记保持 · R-11 · Notes「MUST NOT 顺手修」）· D-19 按 FR-029）⇒ FR-029 · SC-001
- [X] T046 [P] `harness/demo/graph_core.py` 子图用例**新增用例组**（既有 A/B 组判据零改动 · FR-028）+ `harness/demo/target.py` 零改动核对（G29 · git diff 为空即证）⇒ FR-028
- [X] T047 一键验收 `harness/verification/B27F1/acceptance.py`（仿 `harness/verification/B28F1/acceptance.py` 模式 · A1…A8 汇总：A1 两形态 = D-01/02 · A2 ns 四件 = D-04/05/09/11 · A3 HITL = D-06/07 · A4 继承 = D-14/15/16 · A5 xray = D-10 · A6 载体 = D-12/13 · A7 delta + limit 形状 = D-18/19 · A8 冻结面+门禁 = T003；退出码可判定）⇒ SC-001…SC-005
- [X] T048 人工记录守卫测试于 `tests/runtime/test_b27f1_manual_record_guard.py`（宪法 v1.13.0 · **记录写就之后**安排 · 仿 `tests/runtime/test_b16f1_manual_record_guard.py` 模式）：断言 `manual-verification.md` 存在 + 五段齐全 + 含必需且非空实测输出（「符合预期」不算）+ 追认签署节存在 + **§2.5 真实模型轮处置节存在（C2 · 「不适用」登记即算通过 · MUST NOT 静默缺位）** ⇒ SC-009
- [X] T049 差分收尾：`pytest tests/differential -k b27f1 -q` 全过（或上游缺席 skip · 判词登记）+ **D- 编号全仓碰撞扫描留档**（FR-027 · 与既有差分文件编号交叉核对）+ 判词汇总表（逐场景 SAME / STRICTER / DIFF · **D-01…D-19 全集 19/19** · 含 research 开放点终判：输入过滤面 / Send `__parent__` / 复用隔离 / 事件顺序 / limit 形状 / 根图输入侧 Command(PARENT) 对位（US6-3 · `_io.py:56-59` 母版 · 已签判词不翻转））⇒ FR-027 · SC-001
- [X] T050 终验：① 全量回归 `.venv/bin/python -m pytest tests/ -q` ≥ 基线（**3722 passed / 16 skipped**）零非登记回退 ② 差分全过 ③ `acceptance.py` 全过（A1…A8）④ quickstart §1–§6 逐条通过 ⑤ 门禁（`dependencies == []` · `runtime.__all__` 32 · 门面 11 · `contracts.__all__` **50** · 署名头静态检查 · G25 层方向 · G27 零出站 · 零 env）⑥ SC-001…SC-010 逐条可判定通过 ⇒ 全 SC

---

## 后继接线（可勾选 · 宪法 v1.8.0 :947 承接通则 · spec Assumptions「后继接线」）

> 母版 = [plan.md](./plan.md)「Downstream Handoff」节（本节为其**可勾选落地** ·
> T038/T039 销账批完成后勾选 · W 编号独立于 T 编号 · 不占差分 D- 编号空间）。

- [X] W1 **B9F1（步 23）**：MUST 按 FR-018/R-6 载体口径兑现 `Command.PARENT` **claim/delivery 语义**（`ParentCommand` 符号 + `parent_frame_ns` + 冒泡通道已就位 · **MUST NOT 重造 ns 载体**）· 根图语境 V-14 判词已钉死（本步一字未改）· COMPAT :42 行销账归该步（Q1 · 本步不重复销账） —— ✅ **2026-12-15 B9F1 增量已兑现（W1 状态回填 · 拆分而不删）**：claim/delivery 语义兑现（投递父图 update/goto · 单跳逐层合成 · stream 父 ns 信封 · checkpoint 父层归属 · 列表兄弟各自生效 X-7 · 跨图未知 key 更严 X-6 · 裁定 28–33）· 根图语境判词已按**裁定 29（X-5）**替换为 `ParentCommand` 冒泡（R-10 追认待签 · 本行「判词已钉死」为 B27F1 时点历史口径）· 载体零重造（W1 红线兑现 · `_ns.py` 复用）· COMPAT :42 已销账 · 详见 `specs/b9f1-command-primitive/spec.md` 增量节
- [X] W2 **B10F1（步 24）**：MUST 复用 FR-011/FR-012 的 ns 冒泡/回投机制实现多中断 `resume` map（by id）——落点 = `_resume_graph:3295-3310` 既有路径 + ns-hash 源（上游 `_algo.py:1312-1314` 对位 · id 同源 = `from_ns` 派生）· COMPAT :43 行按 Q2 重读为「依赖登记」 —— ✅ **2026-12-16 B10F1 增量已兑现（W2 状态回填 · 拆分而不删）**：跨层多中断 `resume` map（by id）逐任务路由已落地（裁定 12…15 · FR-027…033）· **机制零重造**（W2 红线兑现：复用 ns 冒泡 / 定向回投 / resume 种子三件既有机制 · 种子接缝的「单中断判据 I-6」按预留口径打开 · 结构断言 I-19 把关）· 差分值对拍 DI-09…DI-13 + DI-09b（上游 1.2.11 真跑）· COMPAT :43 已销账（不重复销账）· 详见 `specs/b10f1-interrupt-resume/spec.md` 增量节
- [X] W3 **B22F1（步 25）**：MUST 只消费 FR-015/R-7 的 xray 数据面（拍平结构 · `get_subgraphs` 等价物）· 渲染面零重造（Q3）· COMPAT :50 行销账措辞 = 「数据面已交付 · 渲染消费核对」 —— ✅ **2026-12-16 B22F1 增量已兑现（W3 状态回填 · 拆分而不删）**：渲染消费核对兑现（裁定 9 · Q1 = B 零依赖版 · T-7 追认 2026-12-16）——`draw_mermaid()` 对齐上游默认渲染（结构簇框 + frontmatter/classDef 常量块 + first/last 体育场形 + `<p>` + 折行 · FR-030…034）· **只消费数据面**（`_export_graph` / `_flatten_subgraphs` 零改动 · D-10 恒绿）· **渲染引擎零重造**（Q3 红线兑现 · 单流程结构断言 FR-036 · AST 守卫 T064⑥）· 差分 XR-01…XR-07（D-16…D-22 结构投影对拍 · 上游 1.2.11 + langchain-core 1.9.1 真跑）· 验收 A1–A8 全绿 · COMPAT :50 已销账（**不重复销账**：B27F1 只销「数据面」· B22F1 增量销「渲染消费核对 + 端到端验收」）· `get_subgraphs` 不公开（裁定 10 · B34F1 SDK 候选）· 详见 `specs/b22f1-get-graph-mermaid/spec.md` 增量节
- [X] W4 **B30F1（步 29）**：async 子图变体复用同一 wrapper / 补丁 config / 扇出面（镜像 · 本步同步面为母版） —— 📌 **2026-12-16 B10F1 增量承接注记（只接线）**：B30F1 立项 / 补做时 MUST 核对 **async 镜像面**把本增量的跨层 map 路由一并镜像（`_resume_graph` 的 bundle 分发 / 种子 map 化 / fan-out 账本 `task_key` 回填 / `_pending_interrupts` 如实计数 —— 锚点 = `specs/b10f1-interrupt-resume/spec.md` 增量节 §九）
- [X] W5 **B25F1（步 30）**：最终验收覆盖子图（fan-out 描述符 GAP-1…5 核验不变） —— 📌 **2026-12-16 B10F1 增量承接注记（只接线）**：B25F1 最终验收 MUST 覆盖**多中断跨层**场景（跨层 map 路由 + fan-out×跨层组合 —— 判据锚点 = `specs/b10f1-interrupt-resume/spec.md` 增量节 SC-023…SC-028 + `tests/differential/test_b10f1_crosslayer_map_parity.py`）

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 无依赖（T001 → T002 可并行）
- **Foundational (Phase 2)**: 依赖 Setup · **阻塞所有用户故事**；内部：T003 ∥ T004 ∥ T005（不同文件）→ T006（新文件 · 依赖 T005 红）→ T007 ∥ T008（不同文件）→ T009（处置 + 回归）
- **US1 (Phase 3)**: 依赖 Foundational（**MVP · 其余故事的载体前提**）；内部：T010（红先行）→ T011 → T012 → T013（`_stategraph.py` 串行链）→ T014 ∥ T015（差分与边界 · 不同文件并行）
- **US2 (Phase 4)**: 内部：T016（红先行）→ T017 → T018 ∥ T019 → T020（`_stategraph.py` 串行链 · e2e 判定依赖 US1 的 T012/T013）→ T021 ∥ T022；saver 侧（T016–T019）仅依赖 Foundational · **可与 US1 并行**
- **US3 (Phase 5)**: 依赖 US1（wrapper）+ US2 saver 侧（T017/T018 · 子层 ns 持久化写）
- **US4 (Phase 6)**: 依赖 US1（补丁 config 继承面 T012）
- **US5 (Phase 7)**: 依赖 US1（发现面）
- **US6 (Phase 8)**: 依赖 US1（wrapper）+ US2（ns 持久化 · D-13 冒泡持久化对位）
- **US7 (Phase 9)**: 依赖 US1–US6 全部（销账批 = 收口）
- **Final (Phase 10)**: delta 簇（T042–T045）与子图机制**正交** · 依赖 Foundational · 可与任意 US 阶段并行；T046 独立；T047 → T048（守卫在记录之后）；T049 → T050 收尾

### 同文件串行链（冲突点汇总）

| 文件 | 任务串行序 |
|---|---|
| `src/freegraph/runtime/superstep.py` | T007 → T024 → T025 → T036 → T043 |
| `src/freegraph/_stategraph.py` | T011 → T012 → T013 → T020 → T031 → T032 → T044 |
| `src/freegraph/runtime/_checkpoint.py` | T008 → T043 |
| `tests/differential/test_b27f1_subgraph_parity.py` | T014 → T021 → T026 → T029 → T033 → T037 → T045 → T049 |
| `tests/facade/test_b27f1_subgraph_e2e.py` | T010 → T015 → T022 |
| `tests/facade/test_runtime_fields.py`（既有） | T009（RED-1 处置） |
| `harness/verification/B27F1/manual-verification.md` | T028（遗留节）→ T040（附节）→ T041（正文 + 签署） |
| `src/freegraph/persistence/memory.py` | T017 → T038（注记批 · analyze 轮二增补） |
| `src/freegraph/persistence/sqlite.py` | T018 → T038（注记批 · analyze 轮二增补） |

### Parallel Opportunities

- Phase 2：T003（守卫）∥ T004（扫描）∥ T005（红测试）三并行；T007 ∥ T008 两并行
- Phase 3–8：各故事**测试文件互不冲突**者可并行（T010 ∥ T014 ∥ T016 · T023 ∥ T027 ∥ T030 ∥ T034 · T042 ∥ 任意 US 阶段）
- Phase 10：T046（graph_core）∥ T047（验收脚本）；T048 依赖 T041

---

## Parallel Example: Phase 2 Foundational

```bash
# 三个不同文件并行（守卫 + RED 扫描 + ns 红测试）：
Task: "T003 冻结面负向守卫于 tests/runtime/test_b27f1_freeze_guards.py"
Task: "T004 RED 清单全量实测化（扫描登记 · 零代码）"
Task: "T005 ns 载体红测试于 tests/runtime/test_b27f1_ns.py"
# 之后：T006（新文件 _ns.py）→ T007 ∥ T008（superstep / checkpoint+state_read）→ T009（处置+回归）
```

## Parallel Example: User Story 1

```bash
# 红测试先行（先红确认后进入实现）：
Task: "T010 红测试于 tests/facade/test_b27f1_subgraph_e2e.py"
# 之后实现串行（同文件 _stategraph.py）：T011 → T012 → T013
# 实现转绿后差分与边界并行（不同文件）：
Task: "T014 差分 D-01/02/03 于 tests/differential/test_b27f1_subgraph_parity.py"
Task: "T015 单元追加于 tests/facade/test_b27f1_subgraph_e2e.py"
```

---

## Implementation Strategy

### MVP First（User Story 1 Only）

1. Phase 1 Setup（基线复核 3722/16）
2. Phase 2 Foundational（**关键路径** · 守卫 + RED 登记 + ns 载体）
3. Phase 3 US1（两形态 + wrapper + 扇出 + D-01…03）
4. **STOP and VALIDATE**：quickstart §1.1/§1.2 冒烟 + D-01…D-03 差分独立通过
   —— 此时 C26 契约本体（「一个编译图可作为另一个图的节点」）已兑现

### Incremental Delivery

1. Foundational → ns 载体就绪（I-1/I-2 判定式生效）
2. + US1 → 两形态（**MVP**）
3. + US2 → ns 四件（saver/EI/stream/get_state 全真值 · 五处余量销账载体就位）
4. + US3 → 跨层 HITL 闭环（Q2 本体）
5. + US4/US5/US6 → 继承 / xray / 载体（P2 三件 · 可三人并行）
6. + Phase 10 delta 簇（正交 · 随时可插入）
7. + US7 + 验收 → 销账批 + 追认签署 + 终验（COMPAT 步 22 销账 · 关键路径终点）

### Parallel Team Strategy

多开发者时：Phase 2 单人（`superstep.py`/`_stategraph.py` 串行链不可拆）；完成后
US2-saver / US3 / US4 / US5 / US6 / delta 簇六线可并行（测试文件互不冲突 · 实现文件
按串行链表排队）；US7 销账批最后单人收口（措辞一致性要求）。

---

## Notes

- [P] 任务 = 不同文件且无未完成依赖；同文件任务一律按编号串行（冲突点汇总见上表）
- [Story] 标签映射 spec 用户故事（US1…US7 ↔ **本文件** Phase 3…Phase 9）；delta 簇
  （T042–T045）= 跨切面（FR-029 · Q6 裁定归本 feature 但与子图机制正交）⇒ 无故事标签
- TDD 纪律：T005 / T010 / T016 / T023 / T030 / T034 / T042 红测试 MUST 先红
  （实现未动时跑一遍确认）再进对应实现任务
- 每任务或逻辑组完成后提交；MUST NOT 写永久红的 CI
- **冻结面红线**：F-1…F-12（data-model §5）MUST NOT 改写（唯一例外 = F-3 计数 49→50 ·
  T035 带追认）；`_resolve_run_checkpointer` 四分支判词 / 根图 V-14·V-20 判词 /
  B8F2 元组形状 / CheckpointTuple 三字段 / Graph·Node·Edge schema **零改动**
- **边界守卫（冻结裁定表 · 越界 = 违例）**：Q1 = 不实现 PARENT claim/delivery（步 23
  B9F1）· Q2 = 不动 map-by-id 路径（B10F1）· Q3 = 不改渲染面（B22F1/B23F1）·
  Q4 = 根图 `True` 判词一字不改 · Q6 = delta 三件全交付（不留 v2）· **Q7 = `.subgraphs`
  v3 投影面不随本步承接（恒空 = 能力边界 · 措辞重读 + 具名承接方 = B8F2 后续增量 ·
  MUST NOT 顺手实现 StreamMux 投影）**
- **上游纪律**：行为断言以差分实测定判词（原则 XI）；`persistence/**` 禁上游包名字面量
  （B14F1 X-09）；新文件署名头（原则 X）；零 env（delta 缺省内置常量）
- 避免：模糊任务 / 同文件冲突 / 破坏故事独立性的跨故事依赖 / 顺手修 D-18 边界分叉
  （B28F1 R-3 既有登记 · MUST NOT 越界）