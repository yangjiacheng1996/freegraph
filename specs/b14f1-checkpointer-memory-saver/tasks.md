---

description: "Task list for B14F1 · Checkpointer 协议 + MemorySaver"
---

# Tasks: B14F1 · Checkpointer 协议 + `MemorySaver`（快照 + pending writes 双层持久化）

**Input**: Design documents from `/specs/b14f1-checkpointer-memory-saver/`

**Prerequisites**: [plan.md](./plan.md) · [spec.md](./spec.md) · [research.md](./research.md) ·
[data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

**Tests**: **包含**。spec 的 SC-001…SC-025 与宪法原则 VI「判据级可追溯」要求每条判据有可判定测试；
每个用户故事先写失败测试，再实现，再跑定向回归；差分场景 D-01…D-15 落 `tests/differential/`。

> ⚠️ **B15F1 回溯修订（2026-11-23）**：本 feature 已交付的存储型 `tasks`（本轮完成态 /
> 挂起 `()`）保留为历史 / 流数据源；**自 B15F1 起**，`get_state` / `get_state_history` /
> `stream(checkpoints)` 的 `tasks` 由 B15F1 读取层按上游 **next-tasks** 重建，**不**回写本
> feature 的实现或测试。见 `spec.md` 裁定 5 后注记 / FR-019 / D-09。

**Organization**: 按 `spec.md` 的 **6** 个用户故事分组；US1–US3 为 P1，US4–US5 为 P2，US6 为 P3。
Setup / Foundational / Polish 为跨切面，不带故事标签。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行（**不同文件** / 无未完成依赖）
- **[Story]**: `US1`…`US6` —— 仅**用户故事阶段**的任务带
- 每条任务 MUST 带**精确文件路径**；行尾用 `⇒ FR-xxx · SC-xxx` 标注追溯（纯登记项任务可标 `⇒ R-x`）
- ⚠️ 任务顺序以**依赖**为准：同一文件的多项修改 MUST 串行；测试文件之间可并行

## 路径约定

- L4（新增）：`src/freegraph/persistence/{__init__.py,_types.py,memory.py}`
- L2（修改）：`src/freegraph/runtime/{_checkpoint.py,superstep.py,_span_hook.py}`
- L3（修改）：`src/freegraph/_stategraph.py`
- L1 / 门面（**零改动**）：`src/freegraph/contracts/**` · `src/freegraph/graph.py`
- 测试：`tests/persistence/` · `tests/runtime/` · `tests/facade/` · `tests/contracts/` · `tests/differential/`
- 验收：`harness/demo/{graph_core.py,README.md}` · `harness/verification/B14F1/`
- 文档：`README.md`（只改 `Checkpointer` 行与边界段；**不新增**兼容矩阵行）

---

## 基线 / 预登记红点（实施前先读）

**基线**（2026-11-22 实跑）：`.venv/bin/python -m pytest -q --tb=no` ⇒ **2111 passed, 8 skipped**。

| # | 预登记红点（实施前 MUST 用沙箱实测补全） | 处置任务 |
|---|---|---|
| RED-1 | `tests/facade/test_compile_validation.py::test_nv5_non_conforming_checkpointer_and_store_compile` | T031 |
| RED-2 | `tests/facade/test_compiled_graph.py::test_non_store_objects_are_accepted` | T031 |
| RED-3 | `tests/facade/test_compiled_graph.py::test_readme_states_store_and_checkpointer_boundaries` | T033 / T078 |
| RED-4 | `tests/differential/parity_probe.py` 的 D-77 | T077 |
| RED-5 | `tests/runtime/test_interrupt_checkpoint.py::test_the_runtime_never_imports_a_saver_implementation` | T032 |
| RED-6 | `tests/runtime/test_acceptance_script.py` 依赖 demo README / `graph_core.py` 的文本断言 | T033 / T081 |
| RED-7 | `tests/facade/test_invoke_interrupt.py` 的过期 docstring（可选同步） | T033 |
| RED-8 | `tests/facade/test_compiled_graph.py::test_injection_identities_are_preserved`（`SENTINEL_CHECKPOINTER=object()` 被编译期拒绝） | T031 |
| RED-9 | `tests/facade/test_compiled_graph.py::test_all_six_keywords_are_readable`（同上） | T031 |
| RED-10 | `tests/facade/test_compiled_graph.py::test_non_store_injections_emit_zero_warnings[checkpointer]`（`object()` 被拒） | T031 |
| RED-11 | `tests/facade/test_invoke_interrupt.py::test_resume_re_runs_the_interrupted_node`（3 方法 facade 桩被编译期拒绝） | T032 |
| RED-12 | `tests/runtime/test_static_interrupt.py::test_ordinary_completion_does_not_write_a_static_completion_snapshot`（新增每轮 `put` 后 `"put" not in calls` 必红） | T033 |
| RED-13 | `tests/facade/test_invoke_interrupt.py::test_resume_re_runs_the_interrupted_node`（原用例未传 `thread_id`） | T032 |

> **纪律**：RED-1…RED-13 MUST 按「**拆分而不删** + 判据只可更严」处置；
> 实施前 MUST **实测**（改源码 → 跑全量）补全本表（宪法 v1.11.0），
> 其余测试 MUST 保持绿；**MUST NOT** 写永久红的 CI。

### 增量基线与红点（2026-12-07 · 十三法真实现增量）

**基线**（2026-12-07 实跑）：`.venv/bin/python -m pytest -q --tb=no`
⇒ **2954 passed, 12 skipped in 141.54s**（2026-11-22 基线 2111/8 ⇒ 已漂移 +843/+4，
增量来自 B2F1 · B2F2 · B5F1 · B7F1 收官等**已交付** feature）。
子集 `tests/contracts/ tests/persistence/ tests/facade/` ⇒ **1060 passed, 3 skipped**。
`.venv/bin/python harness/verification/B14F1/acceptance.py` ⇒ **48 条断言 · 失败 0 条 · PASS**。

> ⚠️ **方法声明（宪法 v1.11.0）**：下表是 **源码定位**（grep + `文件:行号` + 逐条读源码确认断言内容）
> 得出的，**不是**宪法要求的「**沙箱实测**」（改源码 → 跑全量 → 看什么红）。
> ⇒ **T090b** MUST 在实施前用沙箱实测**补全**本表（新增项追加 · 未变红项说明原因）。
>
> ✅ **T090b 已完成（2026-12-07 · 沙箱 `/tmp/opencode/b14f1_sandbox` 实跑）**：
> **RED-14 / RED-15 / RED-18 全部命中**（与源码定位一致）；`test_g22` / `test_g29` /
> `test_interrupt_contract` 为**沙箱环境伪红**（pristine 副本复跑同样红 ⇒ 环境依赖 ·
> 主工作树全绿）；**无计划外新红点**（无需追加 RED-19+）。**计划外发现 1 项设计冲突**：
> 裁定 17 的 TYPE_CHECKING 方案与 G25 门禁 + 2 处冻结运行期注解解析测试不相容 ⇒
> 发起者会话拍板**方案 A**（L1 私有形状镜像 `CheckpointTupleShape`）⇒ 已登记
> `contracts/_checkpoint_tuple.py`（T094b）+ 追认段（manual-verification）。

| # | 预登记红点（**2026-12-07 源码定位** · 沙箱实测由 **T090b** 补全） | 处置任务 |
|---|---|---|
| **RED-14** | `tests/contracts/test_b16f1_contracts.py::test_update_state_boundary_symbols_remain_unimplemented`（`:112-118` · 断言 `delete_for_runs` / `copy_thread` 抛 `NotImplementedError`） | **T091** |
| **RED-15** | `tests/runtime/test_compiled_graph_increment.py::test_memory_saver_new_methods_fail_explicitly`（`:161-184` · 断言 `get` / `prune` / `get_delta_channel_history` / `with_allowlist` 抛；⚠️ `config_specs == []` 那行**保持绿**） | **T092** |
| **RED-16** | `harness/verification/B14F1/acceptance.py::v1_protocol`（`:85-100` · **不会红但漏检**五新方法 ⇒ 属**腐烂**非变红） | **T118** |
| **RED-17** | `tests/contracts/test_protocols.py::test_mypy_strict_accepts_the_fixture`（`:410-` · 本机 **skip**（无 mypy）⇒ **CI 若装 mypy 则真跑**） | **T093**（先实测再决定 · 不过则 **T097** 条 ④ 同批修夹具注解） |
| **RED-18** | `tests/persistence/test_memory_saver.py::test_delete_for_runs_and_copy_thread_are_not_implemented_in_v1`（`:60-65` · 断言 `delete_for_runs(["r"])` / `copy_thread("a","b")` 抛 `NotImplementedError` ⇒ T103 / T104 真实现落地后必红 · analyse 轮复核补登） | **T106** |

**实测保持绿**（MUST NOT 误改）：

| 工件 | 位置 | 为什么绿 |
|---|---|---|
| `tests/contracts/test_b14f1_contracts.py` 方法名断言 | `:46-56` | 只断言 `hasattr(Checkpointer, name)` ⇒ 名字不变 ⇒ 绿 |
| `test_compiled_graph_increment.py::test_sqlite_saver_new_methods_fail_explicitly` | `:186-` | `SqliteSaver` **零改动**（B15F1）⇒ 仍抛 ⇒ 绿 |
| `…::test_memory_saver_still_satisfies_checkpointer_protocol` | `:139-` | 协议满足性**更强** ⇒ 绿 |
| `tests/contracts/fixtures/external_impl.py` 三法桩 | `:92-121` | 是「模拟外部实现」夹具、**非** `MemorySaver` ⇒ 绿（只订正 docstring · **T117**） |
| `tests/facade/_compiled_support.py::_DummyCheckpointer` | `:50-90` | 同上（鸭子 dummy）⇒ 绿（只订正 docstring · **T117**） |
| `tests/differential/test_b14f1_checkpoint_parity.py` 的 D-01…D-15 | 全文 | 图级回归行为不变 ⇒ 绿 |

### 增量追溯表（FR → 任务 · SC → 任务）

> ⚠️ 本表由 **2026-12-07 机械核对**（解析任务行尾 `⇒ FR/SC` 标注 → 反查）生成，
> **T090b 沙箱实测后 MUST 重新生成**（T127 的审计任务即做此事）。
>
> ✅ **T127 已完成（2026-12-07 实现轮 · 机械核对）**：解析增量节 **39** 条任务行
> （T090b + T091…T128 · 编号连续无跳号）的行尾标注 ⇒ **FR-101…FR-120 与
> SC-101…SC-112 全覆盖**（未覆盖 == 0 · 表外增量 FR/SC == 0）；本表与正文一致
> （T118 已补 `SC-101 / SC-112` 行尾标注 · analyse 轮 C 系列修复同批）。
> **T094b（实现轮追加登记）**：`contracts/_checkpoint_tuple.py`（L1 私有形状镜像
> `CheckpointTupleShape` · 裁定 17 的**实现订正** · 沙箱实测 + 发起者会话拍板方案 A）
> —— 归入 T094 同批交付（L1 新载体）。

| 增量 FR | 任务 | 增量 SC | 任务 |
|---|---|---|---|
| FR-101 十三法无 stub | T092 · T127 | SC-101 | T092 · T098 · T102 · T118 · T123 · T124 · T127 |
| FR-102 `get` ⇒ `StateSnapshot\|None` | T092 · T098 · T102 | SC-102 `delete_for_runs` | T091 · T103 · T106 |
| FR-103 `config_specs` 维持 `[]` | T101 · T102 | SC-103 `copy_thread` 父链 | T091 · T104 · T106 |
| FR-104 `delete_for_runs` | T091 · T103 · T106 | SC-104 `prune` 保守缺省 | T105 · T106 |
| FR-105 `copy_thread` 完整父链 | T091 · T104 · T106 | SC-105 `get_delta_channel_history` | T100 · T102 |
| FR-106 `prune` 两策略 | T105 · T106 | SC-106 `with_allowlist` | T099 · T102 |
| FR-107 `prune` DeltaChannel 跳过 | T105 · T106 | SC-107 `finished` 往返 | T110 · T111 |
| FR-108 `get_delta_channel_history` | T100 · T102 | SC-108 版本位 | T110 |
| FR-109 `with_allowlist` | T099 · T102 | SC-109 `_DeltaSnapshot` / 回放 | T094 · T107 · T108 |
| FR-110 / FR-112 `finished` 透明 | T110 · T111 | SC-110 类型收紧 | T095 · T097 |
| FR-111 版本位核实 | T110 | SC-111 判词分流 | T112 · T113 · T114 · T127 |
| FR-113 `_DeltaSnapshot` | T094 · T108 | SC-112 零依赖 / 零改动 | T115 · T118 · T123 · T124 · T125 · T127 · T128 |
| FR-114 回放原语 | T107 · T108 | —— | —— |
| FR-115 / FR-116 DeltaChannel 边界 / Beta | T109 · T127 | —— | —— |
| FR-117 返回类型收紧 | T095 · T097 | —— | —— |
| FR-118 构造 / 导出面零变更 | T128 | —— | —— |
| FR-119 差分双层对跑 | T112 · T113 · T114 | —— | —— |
| FR-120 零依赖门禁 | T115 · T125 · T127 | —— | —— |

**无 FR / SC 标注的任务**（纯登记 / 文档 / 审计类 · 挂 plan 的 IR-n 或 spec 的 R-n）：
T090b（宪法 v1.11.0 沙箱实测）· T093（IR-8）· T096（spec R-1 / IR-1 行号订正）·
T116（spec R-1 / IR-1）· T117（spec R-3 / I-8）· T119（spec R-4 · **含宪法 v1.9.0 ③ 追认**）·
T120（IR-7）· T121（spec R-12）· T122（spec R-13）· T126（plan R-7 行数预算 · ⚠️ spec R-7 是 `test_protocols.py` 义务 · 不同源）

---

## 追溯表（FR → 任务）

> 由任务行尾 `⇒ FR/SC` **机械生成**（T087）；与正文逐项一致。

| FR | 任务 |
|---|---|
| FR-001 | T003 / T015 / T026 / T034 |
| FR-002 | T005 / T017 / T030 / T035 / T038 / T039 / T040 / T041 / T042 / T054 / T056 |
| FR-003 | T020 / T027 / T043 / T045 / T046 |
| FR-004 | T028 / T049 / T050 / T052 / T053 |
| FR-005 | T022 / T026 / T036 |
| FR-006 | T021 / T026 / T050 |
| FR-007 | T004 / T029 / T037 / T051 |
| FR-008 | T002 / T011 / T032 / T034 / T085 |
| FR-009 | T002 / T015 / T024 / T034 |
| FR-010 | T010 / T031 / T068 / T071 / T073 / T077 |
| FR-011 | T014 / T018 / T025 |
| FR-012 | T017 / T024 / T025 / T027 / T036 |
| FR-013 | T016 / T017 / T020 / T027 / T045 |
| FR-014 | T020 / T044 / T047 / T057 |
| FR-015 | T018 / T026 |
| FR-016 | T019 / T026 |
| FR-017 | T018 / T019 / T023 / T025 / T027 / T028 |
| FR-018 | T004 / T017 / T019 / T020 / T026 / T027 / T029 / T037 / T051 / T052 / T055 |
| FR-019 | T007 / T032 / T039 / T060 / T062 / T063 / T064 / T065 / T066 |
| FR-020 | T007 / T020 / T061 / T065 / T066 |
| FR-021 | T008 / T030 / T046 / T048 |
| FR-022 | T009 / T041 / T056 / T067 / T070 / T072 / T073 |
| FR-023 | T023 / T026 / T069 / T073 |
| FR-024 | T017 / T036 / T055 |
| FR-025 | T011 / T032 / T034 / T088 |
| FR-026 | T013 / T058 / T082 / T083 / T084 / T090 |
| FR-027 | T033 / T079 / T080 / T081 |
| FR-028 | T006 / T054 / T055 / T057 / T059 |
| FR-029 | T021 / T026 |
| FR-030 | T023 / T028 |
| FR-031 | T016 / T017 / T027 |
| FR-032 | T002 / T034 / T088 |
| FR-033 | T012 / T074 / T075 / T076 |
| FR-034 | T042 / T048 / T053 / T059 / T066 / T085 |
| FR-035 | T012 / T074 / T075 / T076 / T085 / T087 |

## 追溯表（SC → 任务）

> 由任务行尾 `⇒ FR/SC` **机械生成**（T087）；与正文逐项一致。

| SC | 任务 |
|---|---|
| SC-001 | T030 / T035 / T038 / T039 / T040 / T041 / T042 / T054 / T056 / T060 |
| SC-002 | T020 / T027 / T043 / T045 / T046 / T048 |
| SC-003 | T028 / T049 / T050 / T052 / T053 |
| SC-004 | T022 / T026 / T036 |
| SC-005 | T037 / T042 / T051 / T053 |
| SC-006 | T015 / T021 / T024 / T026 / T034 |
| SC-007 | T014 / T018 / T025 / T026 |
| SC-008 | T017 / T025 / T027 / T036 |
| SC-009 | T020 / T044 / T047 / T057 |
| SC-010 | T018 / T019 / T026 |
| SC-011 | T021 / T026 / T050 |
| SC-012 | T015 / T024 / T034 |
| SC-013 | T031 / T068 / T071 / T073 / T077 |
| SC-014 | T017 / T019 / T020 / T026 / T027 / T029 / T037 / T051 / T052 / T054 / T055 / T057 / T059 |
| SC-015 | T039 / T060 / T063 / T064 / T066 |
| SC-016 | T020 / T061 / T065 / T066 |
| SC-017 | T062 / T065 / T066 |
| SC-018 | T030 / T046 / T048 |
| SC-019 | T041 / T067 / T070 / T072 / T073 |
| SC-020 | T023 / T026 / T028 / T069 / T073 |
| SC-021 | T017 / T036 / T055 |
| SC-022 | T013 / T058 / T082 / T083 / T090 |
| SC-023 | T033 / T079 / T080 / T081 / T089 |
| SC-024 | T001 / T034 / T085 / T086 / T088 |
| SC-025 | T074 / T075 / T076 / T085 / T087 / T089 |

---

## Phase 1: Setup（共享基础设施）

**Purpose**: 基线 / 包骨架 / 测试骨架 / 人工记录骨架 / 差分骨架

- [x] T001 跑既有测试套件 `.venv/bin/python -m pytest -q --tb=no`，把 **2111 passed / 8 skipped** 写入 `harness/verification/B14F1/manual-verification.md` 的「环境」段（文件未建 ⇒ 先建最小骨架；T013 再补齐）⇒ 基线（SC-024 的环境证据）
- [x] T002 创建 `src/freegraph/persistence/__init__.py` / `_types.py` / `memory.py` 三个**骨架文件**（署名头逐字 + 模块 docstring 为首个语句；`__all__` 先留空，T024 再填）⇒ FR-008 / FR-009 / FR-032
- [x] T003 [P] 创建 `tests/persistence/__init__.py` · `tests/persistence/test_memory_saver.py` · `tests/persistence/test_checkpoint_tuple.py` 骨架（署名头 + 模块 docstring + 空用例组）⇒ FR-001
- [x] T004 创建 `src/freegraph/runtime/_checkpoint.py` **私有骨架**（署名头 + 模块 docstring + 空函数：`effective_checkpointer` / `put_initial` / `put_step` / `put_error_interrupts` / `checkpoint_id_of`）⇒ FR-007 / FR-018
- [x] T005 [P] 创建 `tests/runtime/test_b14f1_step_snapshots.py` 骨架（US1 定向）⇒ FR-002
- [x] T006 [P] 创建 `tests/runtime/test_b14f1_resume.py` 骨架（US4 定向）⇒ FR-028
- [x] T007 [P] 创建 `tests/runtime/test_b14f1_fanout_barrier.py` 骨架（US5 定向）⇒ FR-019 / FR-020
- [x] T008 [P] 创建 `tests/runtime/test_b14f1_error_interrupts.py` 骨架（US2 / 真异常 + 中断）⇒ FR-021
- [x] T009 [P] 创建 `tests/runtime/test_b14f1_spans.py` 骨架（US6 定向）⇒ FR-022
- [x] T010 [P] 创建 `tests/facade/test_b14f1_compile_validation.py` 骨架（US6 编译期校验）⇒ FR-010
- [x] T011 [P] 创建 `tests/contracts/test_b14f1_contracts.py` 骨架（L4 导出 / 依赖方向 / 零 env / 零出站）⇒ FR-008 / FR-025
- [x] T012 [P] 创建 `tests/differential/test_b14f1_checkpoint_parity.py` 骨架（D-01…D-15 · `pytest.importorskip("langgraph")`）⇒ FR-033 / FR-035
- [x] T013 创建 `harness/verification/B14F1/manual-verification.md` 五段式骨架（环境 / 步骤 / 实际输出 / 结论 / 遗留问题）⇒ FR-026 / SC-022

**Checkpoint**: 骨架与基线就绪，可进入 Foundational。

---

## Phase 2: Foundational（阻塞性前置 · 所有故事共享）

**Purpose**: L4 `MemorySaver` / `CheckpointTuple` 的完整实现 + L2 归一化 / 写盘助手 + 冻结测试预修。
**⚠️ CRITICAL**: 未完成本 Phase 前，任何用户故事都不能开工。

### L4 公开载体与内存实现

- [x] T014 在 `src/freegraph/persistence/_types.py` 实现 `CheckpointTuple`：`@dataclass(frozen=True, slots=True)` · **恰好 3 字段** `snapshot: StateSnapshot` / `pending_writes: tuple[tuple[str, str, Any], ...]` / `scheduler: dict[str, Any]`；docstring 写明「不加上游 `.config` / `.checkpoint` / `.metadata` 别名」⇒ FR-011 · SC-007
- [x] T015 在 `src/freegraph/persistence/memory.py` 实现 `MemorySaver.__init__(*, on_checkpoint=None)`：校验可调用 / `None`；初始化每实例 `threading.RLock`；定义 `InMemorySaver = MemorySaver` 别名（`__all__` 由 T024 导出）⇒ FR-001 / FR-009 · SC-006 / SC-012
- [x] T016 在 `src/freegraph/persistence/memory.py` 实现内部存储结构 `_ThreadStore` / `_StoredCheckpoint` / `_StoredWrite`（字段逐字按 `data-model.md` §3：`snapshots` / `order` / `writes: dict[cp_id, dict[(task_id, idx), _StoredWrite]]` / `next_seq` / `latest_id`；`_StoredWrite.task_id` / `channel` / `value` / `task_path` / `idx`）⇒ FR-013 / FR-031 · data-model EM-08…EM-10
- [x] T017 在 `src/freegraph/persistence/memory.py` 实现 `put(config, *, values, metadata) -> RunConfig`：
  - `values` / `metadata` 非 `Mapping` ⇒ `TypeError`；**先深拷贝、再落锁提交**；
  - 缺失 / 空 `thread_id` ⇒ `ValueError`（与 `get_tuple` / `put_writes` / `list(config)` 同一口径）；
  - 生成每线程 32 位零填充顺位 id；`parent_config` = 上一快照 `config`（首个 `None`）；
  - 组装 `StateSnapshot` 8 字段：`values` / `next`（`metadata["next"]`，缺省 `()`）/ `config`（`thread_id` + `configurable={"checkpoint_id": id}`，`context=None`）/ `metadata` 深拷贝 / `created_at`（UTC ISO-8601）/ `parent_config` / `tasks`（缺省 `()`）/ `interrupts`（缺省 `()`）；
  - 返回 `RunConfig(thread_id=生效 id, configurable={"checkpoint_id": id})`；释放锁后调 `on_checkpoint(深拷贝 snapshot)`，回调异常吞掉 ⇒ FR-002 / FR-012 / FR-013 / FR-018 / FR-024 / FR-031 · SC-008 / SC-014 / SC-021
- [x] T018 在 `src/freegraph/persistence/memory.py` 实现 `get_tuple(config) -> CheckpointTuple | None`：`configurable["checkpoint_id"]` 有值 ⇒ 取指定（不存在 ⇒ `None`）；否则最新；缺失 `thread_id` ⇒ `ValueError`；返回 `snapshot` / `pending_writes`（按 `(task_path, task_id, idx)` 升序）/ `scheduler` 的**深拷贝** ⇒ FR-011 / FR-015 / FR-017 · SC-007 / SC-010
- [x] T019 在 `src/freegraph/persistence/memory.py` 实现 `list(config=None, *, filter=None, before=None, limit=None)`：`config=None` 全线程（`thread_id` 按存储**插入序** · 上游同款、不排序；同线程 id 降序）；`config` 缺失 / 空 `thread_id` ⇒ `ValueError`；`filter` 按 `metadata` 顶层 key 精确匹配；`before` 排除 `id >= before_id`；`limit<=0` 空；返回**迭代器**；每项深拷贝 ⇒ FR-016 / FR-017 / FR-018 · SC-010 / SC-014
- [x] T020 在 `src/freegraph/persistence/memory.py` 实现 `put_writes(config, *, writes, task_id, task_path="")`：
  - `(channel, value)` 序列校验；`task_id` 非空 `str`；缺失 / 空 `thread_id` ⇒ `ValueError`；
  - 目标 = `configurable["checkpoint_id"]` 指定（**缺 key ⇒ `KeyError`**；同线程内不存在 ⇒ `ValueError` · X-07）；**MUST NOT** 回退最新；
  - 去重键 = `(task_id, WRITES_IDX_MAP.get(channel, idx))`：普通通道跨调用同 `(task_id, idx)` 首次生效；`__error__` / `__scheduled__` / `__interrupt__` / `__resume__` 最后生效（**同调用内也覆盖**）；普通通道不同 `idx` 全保留；
  - 值深拷贝；`.pending_writes` 按 `(task_path, task_id, idx)` 升序（上游 `writes_sort_key`）；**MUST NOT** 改快照 `values` ⇒ FR-003 / FR-013 / FR-014 / FR-018 / FR-020 · SC-002 / SC-009 / SC-014 / SC-016
- [x] T021 在 `src/freegraph/persistence/memory.py` 实现 `delete_thread(thread_id)`（删快照 + 写入 + 计数器；幂等；非 `str` ⇒ `TypeError`）与 `delete_for_runs` / `copy_thread`（存在；v1 `NotImplementedError`）⇒ FR-006 / FR-029 · SC-011 / SC-006
- [x] T022 在 `src/freegraph/persistence/memory.py` 实现 `get_next_version(current, channel=None) -> int`：`None ⇒ 1`；`int` 且非 `bool` ⇒ `current+1`；其它 ⇒ `TypeError`；**MUST NOT** 返回字符串；`put` 不改写调度版本 ⇒ FR-005 · SC-004
- [x] T023 在 `src/freegraph/persistence/memory.py` 完成 `on_checkpoint` 接线：每次成功 `put` **恰一次**、锁外、深拷贝 `StateSnapshot`；异常吞掉、不回滚、不递归；并确保所有存入 / 取出路径使用 `copy.deepcopy` ⇒ FR-017 / FR-023 / FR-030 · SC-020
- [x] T024 在 `src/freegraph/persistence/__init__.py` 导出 `__all__ = ["MemorySaver", "InMemorySaver", "CheckpointTuple"]`；补模块 docstring（L4 只 import L1 + stdlib）⇒ FR-009 / FR-012 · SC-006 / SC-012

### L4 单元测试

- [x] T025 [P] 在 `tests/persistence/test_checkpoint_tuple.py` 写 `CheckpointTuple` 用例：3 字段、`snapshot` 是 L1 `StateSnapshot`、`pending_writes` 元组、`scheduler` 深拷贝、无上游别名 ⇒ FR-011 / FR-012 / FR-017 · SC-007 / SC-008
- [x] T026 在 `tests/persistence/test_memory_saver.py` 写协议 / 版本 / 列表 / 删除 / 直接失败面用例：`isinstance(..., Checkpointer)`、8 方法存在、`InMemorySaver is MemorySaver`、`get_next_version`、`list` 过滤 / 排序 / `before` / `limit`、`delete_thread` 零残留、两方法 `NotImplementedError`；**`get_tuple` 三态**（指定 id 命中 / 未知 id ⇒ `None` / 未给 id ⇒ 最新）；**直接调用 `get_tuple` / `list(config)` 缺失 / 空 `thread_id` ⇒ `ValueError` 且 `list(None)` 合法**；**`list()` 项与 `get_tuple()` 同形**；**`.scheduler` `json.dumps` 往返** ⇒ FR-001 / FR-005 / FR-006 / FR-015 / FR-016 / FR-018 / FR-023 / FR-029 · SC-004 / SC-006 / SC-007 / SC-010 / SC-011 / SC-014 / SC-020
- [x] T027 在 `tests/persistence/test_memory_saver.py` 写 `put` / `put_writes` 用例：8 字段组装、父链、返回 config、pending writes 分层、普通 / 保留通道去重（**同调用内保留通道也最后生效**）、普通通道不同 `idx` 全保留、缺 `checkpoint_id` ⇒ `KeyError`、指定 id 不存在 ⇒ `ValueError`、`.pending_writes` 按 `(task_path, task_id, idx)` 排序、**`put` / `put_writes` 缺失 / 空 `thread_id` ⇒ `ValueError`**、深拷贝 / 原子性（失败不改存储）⇒ FR-003 / FR-012 / FR-013 / FR-017 / FR-018 / FR-031 · SC-002 / SC-008 / SC-014
- [x] T028 在 `tests/persistence/test_memory_saver.py` 写隔离 / 并发用例：两 `thread_id` 互不可见、`delete_thread` 只清一个、并发 `put` / `get_tuple` 无串扰、`on_checkpoint` 深拷贝 / 异常隔离 / 重入不死锁 ⇒ FR-004 / FR-017 / FR-030 · SC-003 / SC-020

### L2 归一化 / 写盘助手

- [x] T029 在 `src/freegraph/runtime/_checkpoint.py` 实现 `effective_checkpointer(checkpointer, run_config)`：`None` / `True` / `False` / 缺失 / 空 `thread_id` ⇒ `None`；否则**原对象原样返回**（**不判 `isinstance`** · 协议校验只在编译期）；**MUST NOT** 因「非协议对象」而归一为 `None` ⇒ FR-007 / FR-018 · SC-014
- [x] T030 在 `src/freegraph/runtime/_checkpoint.py` 实现写盘助手：
  - `put_initial(config, checkpointer, state, values, next_nodes)`（初始快照，返回新 config）；
  - `put_step(config, checkpointer, state, values, next_nodes, tasks)`（每轮快照，返回新 config）；
  - `put_error_interrupts(round_start_config, checkpointer, task_payloads)`（只写 `__interrupt__`；
    `round_start_config.configurable["checkpoint_id"]` = 该轮起点 checkpoint id）；
  - `checkpoint_id_of(config)`（从 `configurable["checkpoint_id"]` 取）
  ⇒ FR-002 / FR-021 · SC-001 / SC-018

### 冻结测试预修（R-1 / R-2 / R-5）

- [x] T031 拆分 `tests/facade/test_compile_validation.py::test_nv5_non_conforming_checkpointer_and_store_compile`、`tests/facade/test_compiled_graph.py::test_non_store_objects_are_accepted`、`::test_injection_identities_are_preserved`、`::test_all_six_keywords_are_readable`、`::test_non_store_injections_emit_zero_warnings[checkpointer]`：
  - 非法 **checkpointer**（`object()` / `SENTINEL_CHECKPOINTER`）⇒ `TypeError`；
  - 合法 checkpointer 用 dummy 8 方法 saver；非法 **store** ⇒ 仍接受（1 条 warning 不变）；
  - 保留与 checkpointer 无关的 identity / warning 断言（**拆分而不删**）⇒ FR-010 · SC-013（RED-1 / RED-2 / RED-8 / RED-9 / RED-10）
- [x] T032 拆分 `tests/runtime/test_interrupt_checkpoint.py::test_the_runtime_never_imports_a_saver_implementation`，并扩展 `tests/facade/_invoke_support.py::StubCheckpointer` 到 8 方法（其余 5 个 no-op / `NotImplementedError`）：
  - 保留「`src/freegraph/runtime/**` 零 saver + MUST NOT import `freegraph.persistence`」；
  - 新增「`src/freegraph/persistence/memory.py` 有 `MemorySaver`」；
  - `tests/runtime` 的 3 方法桩**保持不变**（运行期不判 `isinstance`）；
  - 更新 `tests/facade/test_invoke_interrupt.py::test_resume_re_runs_the_interrupted_node`：两次 `invoke` 使用同一 `RunConfig(thread_id=...)`（**保留原恢复断言**）；
  - 同步 docstring（B10F1 的 FR-019 仍成立）⇒ FR-008 / FR-025（RED-5 / RED-11 / RED-13）
- [x] T033 更新 `tests/facade/test_compiled_graph.py::test_readme_states_store_and_checkpointer_boundaries` 的断言文本、`tests/runtime/test_acceptance_script.py` 中依赖 demo README / `graph_core.py` 的文本断言，以及 `tests/runtime/test_static_interrupt.py::test_ordinary_completion_does_not_write_a_static_completion_snapshot`：
  - README 新文本：「checkpointer 的行为已由 B14F1 的 `MemorySaver` 落地；编译期校验已交付」；
  - demo README：移除 `MemorySaver` 待锁定条目；
  - `graph_core.py` 的软断言升级后仍退出码 0；
  - 普通完成改为断言「`put` 次数 == 执行轮数 + 1」+「无 F-10 完成快照标记」（**不是**放宽）；
  - **拆分而不删**，不是放宽 ⇒ FR-027 · SC-023（RED-3 / RED-6 / RED-7 / RED-12）
- [x] T034 [P] 在 `tests/contracts/test_b14f1_contracts.py` 写 L4 契约用例：`freegraph.persistence.__all__ == {MemorySaver, InMemorySaver, CheckpointTuple}`、`persistence` 零第三方 / 零 L2-L5 import、`InMemorySaver is MemorySaver`、`CheckpointTuple` 3 字段、L1 符号面零改动、`runtime.__all__` / `superstep.__all__` 零改动 ⇒ FR-001 / FR-008 / FR-009 / FR-025 / FR-032 · SC-006 / SC-012 / SC-024

**Checkpoint**: L4 实现 + L2 助手 + 冻结测试预修就绪；用户故事可开工。

---

## Phase 3: User Story 1 - 每一步的状态都被记下来了（Priority: P1）🎯 MVP

**Goal**: 全新会话写惰性初始快照；每个实际执行过的 super-step 写一条每轮快照；收敛空轮不写；
`a → b` 的快照数 == 3；最后一条 `next == ()`。

**Independent Test**: `compile(checkpointer=MemorySaver())` + `RunConfig(thread_id="t")` 跑 `a → b`；
`len(list(saver.list(cfg))) == 3`；`values` 与轮次稀疏状态一致。

### Tests for User Story 1（MUST 先写 · MUST 先失败）

- [x] T035 [P] [US1] 在 `tests/runtime/test_b14f1_step_snapshots.py` 写快照计数用例：单节点 == 2；`a → b` == 3；收敛空轮不增加；`next` 逐轮正确（首轮 `("a",)`、`b` 后 `()`）⇒ FR-002 · SC-001
- [x] T036 [US1] 在 `tests/runtime/test_b14f1_step_snapshots.py` 写快照 8 字段 + `context` 不持久化用例：`values` 稀疏 / `metadata` / `created_at` / `parent_config` 链 / `tasks` / `interrupts`；`snapshot.config.context is None`；`context` 出现次数 0；**`.scheduler["channel_versions"]` 与调度器当前版本逐 key 相等** ⇒ FR-005 / FR-012 / FR-024 · SC-004 / SC-008 / SC-021

### Implementation for User Story 1

- [x] T037 [US1] 在 `src/freegraph/runtime/superstep.py` 的 `run_graph` 入口调用 `_checkpoint.effective_checkpointer(...)`，把归一化后的值传给 `_first_graph` / `_resume_graph`；`Command` 恢复路径在无 effective saver 时仍走 B10F1 的 `checkpointer_required` ⇒ FR-007 / FR-018 · SC-005 / SC-014
- [x] T038 [US1] 在 `src/freegraph/runtime/superstep.py` 的 `_run_graph_loop` 增 `is_fresh: bool` 与 `current_checkpoint_id: str | None` 参数；在 `interrupt_before` 检查之后、第一个 `_run_round` 之前**惰性**写初始快照（`put_initial`）；若先命中静态 before，`_write_suspend` 兼任初始快照、**不再**写初始 ⇒ FR-002 · SC-001
- [x] T039 [US1] 在 `src/freegraph/runtime/superstep.py` 的 `_run_graph_loop` 每轮合并成功后写 `put_step`：`next` = `_determine_triggers(...)`（含 fan-out 目标），收敛 ⇒ `()`；`tasks` = 本轮 `PregelTask`；`interrupts=()`；`interrupt_after` 命中时改用 `_write_suspend`（代替该轮 `put_step`）；失败轮不写 ⇒ FR-002 / FR-019 · SC-001 / SC-015
- [x] T040 [US1] 在 `src/freegraph/runtime/superstep.py` 的 `_first_graph` 调用 `_run_graph_loop` 时传 `is_fresh=True`（`history is None`）或 `False`（有历史）；有历史时把 `history.snapshot.config.configurable["checkpoint_id"]` 作为 `current_checkpoint_id` ⇒ FR-002 · SC-001
- [x] T041 [US1] 在 `src/freegraph/runtime/superstep.py` 的 `_run_graph_loop` 用 `put_initial` / `put_step` / `_write_suspend` 的返回值更新 `current_checkpoint_id`（供下一轮 span 与后续写盘使用）⇒ FR-002 / FR-022 · SC-001 / SC-019
- [x] T042 [US1] 跑 US1 定向回归：`.venv/bin/python -m pytest tests/runtime/test_b14f1_step_snapshots.py -q`；断言无 checkpointer / 无 `thread_id` 时零 saver 调用且执行结果与注入时一致 ⇒ FR-002 / FR-034 · SC-001 / SC-005

**Checkpoint**: US1 独立可测（快照数量 / 8 字段 / 执行语义不变）。

---

## Phase 4: User Story 2 - 未落地的写入也被记下来了（Priority: P1）

**Goal**: `put_writes` 写入可被 `get_tuple().pending_writes` 取回；与快照 `values` 分层；
普通 / 保留通道去重按上游；缺 `checkpoint_id` 的写入 ⇒ `KeyError`；指定 id 不存在 ⇒ `ValueError`。

**Independent Test**: `put(values={"x":1})` → `put_writes(writes=[("x",2)], task_id="n")`；
`get_tuple().pending_writes == (("n","x",2),)`；`values` 仍 `{"x":1}`。

### Tests for User Story 2（MUST 先写 · MUST 先失败）

- [x] T043 [P] [US2] 在 `tests/persistence/test_memory_saver.py` 写 pending writes 往返 / 分层用例：写入后逐三元组相等；快照 `values` 不变；`list` 每项的 `pending_writes` 只含该 checkpoint；**排序 = `(task_path, task_id, idx)` 升序** ⇒ FR-003 · SC-002
- [x] T044 [US2] 在 `tests/persistence/test_memory_saver.py` 写保留通道去重用例：普通通道跨调用同 `(task_id, idx)` 首次生效；`__interrupt__` / `__resume__` / `__error__` / `__scheduled__` 最后生效（**同调用内也覆盖**）；普通通道不同 `idx` 全保留 ⇒ FR-014 · SC-009
- [x] T045 [US2] 在 `tests/persistence/test_memory_saver.py` 写目标选择 / 失败用例：`configurable["checkpoint_id"]` 指定；**缺 `checkpoint_id` ⇒ `KeyError`**；未知 id ⇒ `ValueError`；不回退最新 ⇒ FR-003 / FR-013 · SC-002

### Implementation for User Story 2

- [x] T046 [US2] 在 `src/freegraph/runtime/_checkpoint.py` 增加 **L2 私有 contextvar 收集器**；在 `src/freegraph/runtime/superstep.py` 的 `_run_round` ⑥ 收尾处，当 `error is not None 且 interrupts` 时把 `[(task_key, (payload,)), ...]` 写入收集器（**收集器未设置** ⇒ 低层入口 no-op）；`_run_graph_loop` 捕获后先 `put_error_interrupts(round_start_config, ...)` 再**原样** `raise error`；**不**改异常对象 / 返回类型 / 不写新快照。同时**必须**把 `put_writes` 改为显式目标：`_write_suspend` 捕获 `put` 返回的新 config 并传给 `put_writes`；`_resume_graph` 复用 `history.snapshot.config`；关键字（`writes=` / `task_id=` / `task_path=`；`__interrupt__` 载荷元组；`__resume__` 累积列表）与 `MemorySaver` 逐字对齐 ⇒ FR-003 / FR-021 · SC-002 / SC-018
- [x] T047 [US2] 在 `src/freegraph/runtime/superstep.py` 复核 `_pending_interrupts` / `_pending_resume_values` 对已按上游排序的 `.pending_writes` 的读取（`__interrupt__` 取首个；`__resume__` 同 task 最后一条胜）；如假设不成立则按契约修正 ⇒ FR-014 · SC-009
- [x] T048 [US2] **先写测试**（TDD · 此时应失败）在 `tests/runtime/test_b14f1_error_interrupts.py`：同一轮一节点抛真异常、一节点 `interrupt` ⇒ pending writes 含 `__interrupt__`（命中率 100%）；抛出的异常 **identity / 类型 / 消息**与未挂 saver 时逐项相等；**为中断留痕新增的附注数 == 0**（B12F1 既有的其余并发失败 `attach_failure_notes` 保留）；调度状态中新增留痕字段数 == 0。再跑 US2 定向回归：`.venv/bin/python -m pytest tests/persistence/test_memory_saver.py tests/runtime/test_b14f1_error_interrupts.py -q -k "pending or interrupt"` ⇒ FR-021 / FR-034 · SC-002 / SC-018

**Checkpoint**: US2 独立可测（写入取回 / 分层 / 去重）。

---

## Phase 5: User Story 3 - 按 thread 隔离不同会话（Priority: P1）

**Goal**: 两个 `thread_id` 的快照 / 写入 / 计数器互不可见；`delete_thread` 只清一个；
运行期无 `thread_id` 时跳过全部落盘且执行结果不变。

**Independent Test**: `thread-1` / `thread-2` 各写两条；交叉读取命中数 == 0；
`delete_thread("thread-1")` 后 `thread-2` 逐项不变。

### Tests for User Story 3（MUST 先写 · MUST 先失败）

- [x] T049 [US3] 在 `tests/persistence/test_memory_saver.py` 写两线程隔离用例：快照 / pending writes / 计数器互不可见；`get_tuple` / `list` 不交叉 ⇒ FR-004 · SC-003
- [x] T050 [US3] 在 `tests/persistence/test_memory_saver.py` 写 `delete_thread` 隔离用例：只清目标线程；另一线程逐项不变；重复删除幂等；删除后重建从 id 1 开始 ⇒ FR-004 / FR-006 · SC-003 / SC-011
- [x] T051 [US3] 在 `tests/runtime/test_b14f1_step_snapshots.py` 写无 `thread_id` / 无 checkpointer 用例：零 saver 调用；执行结果与注入时逐项相等；`checkpointer=True` / `False` 不抛 `AttributeError`；**直接调用 saver 的失败面由 T026 / T027 覆盖** ⇒ FR-007 / FR-018 · SC-005 / SC-014

### Implementation for User Story 3

- [x] T052 [US3] 在 `src/freegraph/runtime/superstep.py` 的 `_first_graph` / `_resume_graph` / `_run_graph_loop` 的所有 saver 调用点使用 `effective_checkpointer`（**不在**每个点重复判 bool / `thread_id`）；`_write_suspend` / `get_tuple` / `put_writes` 全部受同一归一化结果守卫 ⇒ FR-004 / FR-018 · SC-003 / SC-014
- [x] T053 [US3] 跑 US3 定向回归：`.venv/bin/python -m pytest tests/persistence/test_memory_saver.py tests/runtime/test_b14f1_step_snapshots.py -q -k "isolation or thread"` ⇒ FR-004 / FR-034 · SC-003 / SC-005

**Checkpoint**: US1 + US2 + US3 均独立可测（MVP 三件套）。

---

## Phase 6: User Story 4 - 挂起后用真实的 `MemorySaver` 恢复（Priority: P2）

**Goal**: `interrupt("approve?")` 挂起后，`Command(resume="yes")` 用真实 `MemorySaver`
**只重跑被中断节点（从该节点起点）**并跑完；未挂 saver 时抛 `checkpointer_required`；历史继续追加。

**Independent Test**: `app = g.compile(checkpointer=MemorySaver())`；第一次 `invoke` 挂起；
第二次 `invoke(Command(resume="yes"), cfg)` 跑完，结果含 `answer=yes`；只重跑被中断节点、
已完成节点不重复，`interrupt()` 之后代码执行一次。

### Tests for User Story 4（MUST 先写 · MUST 先失败）

- [x] T054 [P] [US4] 在 `tests/runtime/test_b14f1_resume.py` 写动态中断 / 恢复用例：挂起写 + pending writes；挂起时**快照数 == 含挂起轮的已执行轮数 + 1**（SC-001 动态分支）；恢复跑完；历史快照继续追加；**只重跑被中断节点（从该节点起点）**、已完成节点不重复 ⇒ FR-002 / FR-028 · SC-001 / SC-014
- [x] T055 [US4] 在 `tests/runtime/test_b14f1_resume.py` 写无 saver / 会话连续 / 恢复 context 用例：未挂 saver ⇒ `InterruptError(reason="checkpointer_required")`；`invoke(None)` 续跑语义不变；**恢复后节点看到的 `context` 来自本次 `RunConfig`，不是快照；从快照还原 `context` 次数 == 0** ⇒ FR-018 / FR-024 / FR-028 · SC-014 / SC-021

### Implementation for User Story 4

- [x] T056 [US4] 在 `src/freegraph/runtime/superstep.py` 的 `_resume_graph` / `_first_graph` 把历史快照的 checkpoint id 传给 `_run_graph_loop` 的 `current_checkpoint_id`；恢复轮 / 会话连续轮不再写新的初始快照 ⇒ FR-002 / FR-022 · SC-001
- [x] T057 [US4] 在 `src/freegraph/runtime/superstep.py` 复核 `_resume_graph` 的 `__resume__` 写入：用 `history.snapshot.config`（含 checkpoint_id）作为 `config` 传给 `put_writes`；先 `put_writes` 再执行目标节点；`MemorySaver` 的普通 / 保留通道去重不吞掉累积列表 ⇒ FR-014 / FR-028 · SC-009 / SC-014
- [x] T058 [US4] 在 `harness/verification/B14F1/manual-verification.md` 写入**真实 `MemorySaver` 恢复轮**的实测输出草稿（`interrupt` → `Command(resume=...)` → 跑完；贴原始输出，不写「符合预期」）⇒ FR-026 · SC-022
- [x] T059 [US4] 跑 US4 定向回归：`.venv/bin/python -m pytest tests/runtime/test_b14f1_resume.py -q`；确认未挂 saver 的失败信号原样传播 ⇒ FR-028 / FR-034 · SC-014

**Checkpoint**: US4 独立可测（真实 saver 的恢复闭环）。

---

## Phase 7: User Story 5 - 静态挂起 / fan-out / 屏障跨 checkpoint 存活（Priority: P2）

**Goal**: 静态挂起（`interrupts=()`）可恢复；F-10 完成快照只写一次；fan-out 多任务
`task_id` 唯一；屏障 `seen` 保留、目标不重复触发。

**Independent Test**: `interrupt_before=["b"]` 挂起后 `.scheduler["suspension_kind"] == "static_before"`；
恢复后完成快照只写一次；fan-out 两任务 `task_id` 为 `f"{node}:{id}"`；屏障暂停恢复后目标执行一次。

### Tests for User Story 5（MUST 先写 · MUST 先失败）

- [x] T060 [US5] 在 `tests/runtime/test_b14f1_resume.py` 写静态挂起 / F-10 用例：`interrupt_before` / `interrupt_after` 的 `suspension_kind` / `static_ack` / `next`；`interrupts=()`；**挂起快照 `tasks == ()`**；**首轮前 `interrupt_before` 命中时快照数 == 1**；**`interrupt_after` 代替该轮快照（不重复）**；完成快照只写 1 次、与每轮重复 0 次 ⇒ FR-019 · SC-001 / SC-015
- [x] T061 [P] [US5] 在 `tests/runtime/test_b14f1_fanout_barrier.py` 写 fan-out 用例：两个 `Send` 任务 `task_id` 唯一（`f"{node}:{id}"`）；pending writes 不互相覆盖；普通任务 `task_id` == 节点名 ⇒ FR-020 · SC-016
- [x] T062 [US5] 在 `tests/runtime/test_b14f1_fanout_barrier.py` 写屏障用例：暂停 → 恢复后 `seen` 保留；目标重复触发次数 == 0 ⇒ FR-019 · SC-017

### Implementation for User Story 5

- [x] T063 [US5] 在 `src/freegraph/runtime/superstep.py` 的 `_run_graph_loop` 把静态 before / after 与 US1 的每轮策略衔接：静态 before 挂起写兼任初始（首轮前）；静态 after 挂起写代替 `put_step`；`next_nodes` 传 `_determine_triggers(...)` 结果 ⇒ FR-019 · SC-015
- [x] T064 [US5] 在 `src/freegraph/runtime/superstep.py` 的 `_run_graph_loop` 处理 `static_resume=True` 的收敛：最后一轮**跳过** `put_step`，由 `_clear_static_suspension` 写一次 F-10 完成快照；再次挂起时**不**写完成快照 ⇒ FR-019 · SC-015
- [x] T065 [US5] 在 `src/freegraph/runtime/superstep.py` 复核 fan-out / 屏障的调度账本原样存取：`versions_seen` / `fanout` / `dynamic_edges` 不被 `MemorySaver` 解释或改写；fan-out `task_id` 与任务数无关地全部落盘 ⇒ FR-019 / FR-020 · SC-016 / SC-017
- [x] T066 [US5] 跑 US5 定向回归：`.venv/bin/python -m pytest tests/runtime/test_b14f1_resume.py tests/runtime/test_b14f1_fanout_barrier.py tests/runtime/test_static_interrupt.py tests/runtime/test_static_interrupt_fanout.py -q` ⇒ FR-019 / FR-020 / FR-034 · SC-015 / SC-016 / SC-017

**Checkpoint**: US5 独立可测（静态 / fan-out / 屏障）。

---

## Phase 8: User Story 6 - `checkpoint_id` 可关联到 span 与事件（Priority: P3）

**Goal**: 节点 span 的 `checkpoint_id` 非空且等于该轮起点快照 id；模型 / 工具 span 继承；
`on_checkpoint` 事件与 `get_tuple().snapshot` 同形；编译期非法 checkpointer ⇒ `TypeError`。

**Independent Test**: 挂 `MemorySaver` + tracer 跑单节点图，节点 span `checkpoint_id` ==
最新快照 config 的 id；`compile(checkpointer=object())` ⇒ `TypeError`；
`on_checkpoint` 次数 == `put` 次数。

### Tests for User Story 6（MUST 先写 · MUST 先失败）

- [x] T067 [P] [US6] 在 `tests/runtime/test_b14f1_spans.py` 写节点 span 用例：挂 saver + tracer ⇒ 非空且等于该轮起点快照 id；子 span 继承；不挂 saver ⇒ `None`；`Span` 11 字段不变 ⇒ FR-022 · SC-019
- [x] T068 [P] [US6] 在 `tests/facade/test_b14f1_compile_validation.py` 写编译期校验用例：`None` / `True` / `False` / `MemorySaver()` 接受；`object()` / `"saver"` / `[]` / **`0` / `1` / `0.0`** ⇒ `TypeError`（**数字不得因 `0 == False` / `1 == True` 被误接受**）；`CompiledGraph.checkpointer` 记录方式不变 ⇒ FR-010 · SC-013
- [x] T069 [US6] 在 `tests/persistence/test_memory_saver.py` 写 `on_checkpoint` 运行时集成用例：回调次数 == `put` 次数；载荷与 `get_tuple().snapshot` 同形；**`list()` 项也与 `get_tuple().snapshot` 同形**；回调抛错不影响落盘；`stream(checkpoints)` 伪造事件数 == 0 ⇒ FR-023 · SC-020

### Implementation for User Story 6

- [x] T070 [US6] 在 `src/freegraph/runtime/superstep.py` 的 `_run_round` 增 **keyword-only** `checkpoint_id: str | None = None`；`_bind` 调 `start_node_span(..., checkpoint_id=checkpoint_id)`；既有三个调用点缺省不传 ⇒ `None`，零行为变化 ⇒ FR-022 · SC-019
- [x] T071 [US6] 在 `src/freegraph/_stategraph.py` 新增私有 `_validate_checkpointer(checkpointer)`：`checkpointer is None` / `isinstance(checkpointer, bool)` / `isinstance(..., Checkpointer)` 接受（**MUST NOT 用 `in (None, True, False)`** —— 否则 `0` / `1` 会被 `==` 误接受）；其它 ⇒ `TypeError`；在 `compile()` 构造 `CompiledGraph` 前调用；不改 `CompiledGraph.checkpointer` 记录方式；L3 **MUST NOT** import L4 ⇒ FR-010 · SC-013
- [x] T072 [US6] 在 `src/freegraph/runtime/superstep.py` 的 `_run_graph_loop` 把 `current_checkpoint_id` 传给 `_run_round`（每轮起点 id；恢复 / 会话连续用历史 id；无 saver ⇒ `None`）⇒ FR-022 · SC-019
- [x] T073 [US6] 跑 US6 定向回归：`.venv/bin/python -m pytest tests/runtime/test_b14f1_spans.py tests/facade/test_b14f1_compile_validation.py -q` ⇒ FR-010 / FR-022 / FR-023 · SC-013 / SC-019 / SC-020

**Checkpoint**: US6 独立可测（span / 编译期 / 事件数据源）。

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: 差分 D-01…D-15、冻结断言收尾、demo / 文档、人工验收、全量回归、行数与审计

- [x] T074 [P] 在 `tests/differential/test_b14f1_checkpoint_parity.py` 落 **D-01…D-05**（单节点 / 两节点 / `get_tuple` / `put_writes` 去重（含同调用内保留通道覆盖、跨调用同 idx 不同 channel 跳过）/ 两线程隔离）；`pytest.importorskip("langgraph")`；上游缺席 skip ⇒ FR-033 / FR-035 · SC-025
- [x] T075 在 `tests/differential/test_b14f1_checkpoint_parity.py` 落 **D-06…D-10**（`list` 过滤 / 动态恢复 / 静态挂起 / fan-out / 屏障；**`list(None)` 线程插入序、pending writes 按 `(task_path,task_id,idx)`**）⇒ FR-033 / FR-035 · SC-025
- [x] T076 在 `tests/differential/test_b14f1_checkpoint_parity.py` 落 **D-11…D-15**（真异常 + 中断 / 编译期 / `True` / `False` / 无 `thread_id` / `context`）⇒ FR-033 / FR-035 · SC-025
- [x] T077 更新 `tests/differential/parity_probe.py` 的 D-77：判词由 `DIFF` 改为 **`SAME`**，理由改为「两侧都 `TypeError`（B7F2 X-4 消解）」；保留其余场景逐字不变 ⇒ FR-010 · SC-013（RED-4）
- [x] T078 更新 `README.md` 的 `Checkpointer` 行与边界段：移除「返回类型与载荷形状挂起 B14F1」「本阶段只接受并记录，编译期不做类型校验」；写明 `MemorySaver` 已落地、编译期校验已交付；**不新增**兼容矩阵行（按 spec **D-07**，`MemorySaver` / `InMemorySaver` / `CheckpointTuple` 的 3 行由 B24F1 / B25F1 定稿；本任务只更新 `Checkpointer` 行）⇒ R-5（文档事实订正）
- [x] T079 更新 `harness/demo/README.md`：移除「`MemorySaver` 的模块路径 → B14F1 未定」条目；在验收脚本清单写「已锁定：`freegraph.persistence.MemorySaver`」；把 C17 恢复段从「待 B14F1」改为「已由 B14F1 升级为硬断言」⇒ FR-027 · SC-023
- [x] T080 更新 `harness/demo/graph_core.py::case_interrupt_resume`：`g.compile(checkpointer=MemorySaver())`；两次 `invoke` 传同一 `RunConfig(thread_id=...)`；把对应 `soft(...)` 改为 `check(...)`；断言「从节点起点重跑并拿到 resume 值」失败即 FAIL；**同步把 `len(calls)==1` 的标签改为「只重跑被中断节点，interrupt 之后代码执行一次」** ⇒ FR-027 · SC-023
- [x] T081 更新 `tests/runtime/test_acceptance_script.py`：新增 `case_interrupt_resume` 的硬断言守卫（无 `soft(`、含 `check(`、使用 `MemorySaver`）；保留 `graph_core.py` 退出码 0 的 subprocess 断言 ⇒ FR-027 · SC-023（RED-6）
- [x] T082 [Blocked by T083] 新增 `tests/runtime/test_b14f1_manual_record_guard.py`：断言 `harness/verification/B14F1/manual-verification.md` 存在、五段齐全、含恢复侧非空实测输出（文档守卫）⇒ FR-026 · SC-022。⚠️ **执行顺序：必须在 T083 完成记录之后运行**（守卫不得造成永久红 CI · 宪法 v1.13.0）
- [x] T083 完成 `harness/verification/B14F1/manual-verification.md`：环境 / 步骤 / 实际输出 / 结论 / 遗留问题；贴 `interrupt → Command(resume=…) → 跑完` 的**真实**输出；不得伪造 / 代签 ⇒ FR-026 · SC-022
- [x] T084 新增 `harness/verification/B14F1/acceptance.py`：一键跑关键场景（MemorySaver / 快照计数 / 恢复 / 静态 / span / 编译期），退出码 0 / 1 / 2 三态；只 import freegraph + 标准库 ⇒ FR-026
- [x] T085 跑全量回归：`.venv/bin/python -m pytest -q --tb=no`；确认除上游缺席 skip 外全绿；记录最终 passed / skipped 计数 ⇒ FR-008 / FR-034 / FR-035 · SC-024 / SC-025
- [x] T086 在 `specs/b14f1-checkpointer-memory-saver/tasks.md` 的「行数预算」表填入**实施期实测**（实现 / 测试 / 合计）；若超 1,200 行 ⇒ 按 plan **R-7** 如实登记，**MUST NOT** 削减 FR / SC ⇒ R-7（SC-024 的审计证据）
- [x] T087 做最终追溯审计：35 FR / 25 SC 全部至少挂 1 条任务；用解析脚本从**任务行尾** `⇒ FR/SC` 重新生成两张追溯表，机械核对「表中有、正文无」与「正文有、表中无」均为 0；同时核对 FR / SC 编号连续、无跳号；**并审计 spec 的 P-01…P-21 上游断言全部带 `langgraph 1.2.11 + 路径:行号`（缺失数 == 0）** ⇒ FR-035 / SC-025
- [x] T088 做最终零扩张审计：L1 符号面 / `runtime.__all__` / `superstep.__all__` / `Span` 11 字段 / 门面符号面**零改动**；零新增第三方依赖 / 零 env / 零出站；零新增门禁编号；G25 对 `persistence` 判绿 ⇒ FR-025 / FR-032 · SC-024
- [x] T089 跑 `quickstart.md` 的 15 组验证命令（至少 §1–§15 的 pytest / demo / 差分入口），把不适用项显式记入人工验证的「遗留问题」；确认 `graph_core.py` 退出码 0 ⇒ SC-023 / SC-025
- [x] T090 收尾：清理临时脚本 / `__pycache__` 不入库；确认 `git status` 只含本 feature 的预期文件；把最终结论写入 `harness/verification/B14F1/manual-verification.md` 的「结论」段 ⇒ FR-026 · SC-022

---

---

# 2026-12-07 增量任务（十三法真实现 + `finished` 载荷 + DeltaChannel 快照面）

> **性质**：**增量**（拆分而不删）—— 上方 T001–T090 **全部 `[x]` 已交付**，**不得回改**。
> 本节从 **T091** 起编号，按 `plan.md` 的 **P14…P21** 实施序列展开。
> **规范性来源**：`spec.md` 增量节（裁定 14…18 · FR-101…FR-120 · SC-101…SC-112 ·
> X-09…X-13 · I-1…I-10 · R-1…R-13 · L-1…L-4）。
>
> ⚠️ **为什么本节不带 `[USn]` 故事标签**：增量**不新增用户故事**（US1–US6 已交付且语义不变），
> 而是**补齐既有能力面**的十三法实现与载荷集成。故事归属见下方「增量 FR ⇄ 既有 US 映射」。
> 任务分组以 **plan 的 P14…P21 依赖序**为准（这是可执行性的权威依据）。
>
> ⚠️ **编号防撞名**：本节 `T091+` / `RED-14…RED-17` / `IR-n`（plan 登记项）/
> `D-21…D-30`（research 决策）；spec 的 `R-1…R-13` 是**回溯义务表**、
> 上方基线的 `R-1…R-12` 是 **plan 登记项** —— **三者不同源**，引用 MUST 带限定。

### 增量 FR ⇄ 既有 US 映射（追溯用 · 不改故事结构）

| 增量 FR | 服务的既有 US | 说明 |
|---|---|---|
| FR-102 / FR-108 | **US1**（每一步可复盘）· **US6**（可关联到 span / 事件） | `get` / 历史读侧是「数据可导出」的取数面 |
| FR-104 / FR-105 / FR-106 / FR-107 | **US3**（按 thread 隔离） | 按 run / 线程的删除、复制、裁剪都以隔离为前提 |
| FR-110 / FR-111 | **US5**（静态 / fan-out / 屏障跨 checkpoint 存活） | `finished` 位与版本位是 defer 现场存活的载荷侧 |
| FR-113…FR-116 | **US5** | DeltaChannel 快照面属「现场跨运行存活」的同一族 |
| FR-101 / FR-103 / FR-109 / FR-117…FR-120 | 跨切面（无单一 US） | 协议完整性 / 类型收紧 / 门禁 / 差分 |

---

## Phase 10: 增量 Setup（沙箱实测 + 冻结断言预修 · plan **P14a + P14**）

**Purpose**: 先明确红线再落源码（宪法 v1.11.0）；本阶段**只改测试 + 只读沙箱**，不改入库的 `src/`。

- [x] T090b **沙箱实测补全红点清单**（宪法 v1.11.0 · **MUST NOT 只凭推理** · **逻辑前置**）：
  在 `/tmp/opencode` 建**沙箱副本**（`cp -r` 或用 worktree · **MUST NOT 动主工作树**）⇒ 按本增量的落地形态
  改动沙箱源码（`memory.py` 六 stub → 真实现 + `protocols.py` 返回类型收紧 + `_DeltaSnapshot`）
  ⇒ 在沙箱跑 `.venv/bin/python -m pytest -q --tb=no` ⇒ 把**实际变红**的断言逐条登记到
  `tasks.md` 的「增量基线与红点」表（带 `文件:行号` + **变红原因**）⇒ 与 **RED-14…RED-17** 对照：
  **新增项 MUST 追加**为 RED-19+（RED-18 已被 analyse 轮占用）· **未变红项 MUST 说明原因**（如「断言只查 `hasattr` ⇒ 名字不变」）；
  记录**绿基线**计数以便归因；沙箱改动 **MUST NOT 入库** ⇒ 宪法 v1.11.0 · SC-101
- [x] T091 [P] 拆分 `tests/contracts/test_b16f1_contracts.py::test_update_state_boundary_symbols_remain_unimplemented`（`:112-118` · **RED-14**）：把「`saver.delete_for_runs([])` / `saver.copy_thread("a","b")` 抛 `NotImplementedError`」改为「**两方法成功返回 `None`** 且**幂等**（重复调用不抛）」+「`delete_for_runs` 只删 `metadata["run_id"]` 命中的快照、其它 run / 线程不变」（SC-102 / SC-103）；**保留**「方法存在」断言；docstring 同步为「B14F1 增量已交付真实现（X-09）」⇒ FR-104 / FR-105 · SC-102 / SC-103
- [x] T092 拆分 `tests/runtime/test_compiled_graph_increment.py::test_memory_saver_new_methods_fail_explicitly`（`:161-184` · **RED-15**）：把「`get` / `prune` / `get_delta_channel_history` / `with_allowlist` 抛 `NotImplementedError`」改为各自**真实现断言**（`get` ⇒ `StateSnapshot | None`；`prune` ⇒ 两策略生效；`get_delta_channel_history` ⇒ `{writes, seed?}`；`with_allowlist([])` ⇒ `is self`）；**保留** `assert saver.config_specs == []` 那行不动；docstring 的「真实现归 B14F1」改为过去式；**同文件** `::test_sqlite_saver_new_methods_fail_explicitly`（`:186-`）**MUST 保持抛异常**（`SqliteSaver` 零改动 · B15F1）⇒ FR-101 / FR-102 · SC-101
- [x] T093 [P] 实测 **IR-8 / RED-17**：`.venv/bin/python -m pip show mypy` 探测 mypy 是否可用；可用则跑 `.venv/bin/python -m pytest tests/contracts/test_protocols.py -q` 让 `::test_mypy_strict_accepts_the_fixture`（`:410-`）**真跑**并记录结果；不可用则把「本机 skip · CI 若装 mypy 则真跑」写入 `harness/verification/B14F1/manual-verification.md` 的「遗留问题」段。**MUST NOT** 预先加 `# type: ignore`（等 T096 落地后再实测决定）⇒ IR-8

**Checkpoint**: 红线已实测明确（**T090b 的沙箱实测 MUST 先完成**）；T091 / T093 可与 T092 并行（不同文件），但**都 MUST 在 Phase 11 之前完成**。

---

## Phase 11: L1 契约修订（plan P15 · IR-2）

**Purpose**: 十三法返回类型收紧 + `_DeltaSnapshot` 载体。**触碰 L1 冻结面 ⇒ 走 v1.8.0 全程序**。

- [x] T094 在 `src/freegraph/contracts/` 新增 **`_delta.py`** 并实现 `_DeltaSnapshot`（**落点已拍板** · 不触碰 `types.py`；**单字段冻结数据类**：`@dataclass(frozen=True)` · 字段恰 **1** 个 `value: Any`）：署名头逐字 + 模块 docstring 为首个语句；**MUST NOT** 加入 `contracts/__init__.py` 的 `__all__`（`contracts.__all__` 符号数 **27 不变**）；docstring 写明「DeltaChannel 快照 blob 载体 · 上游同位物 `langgraph/checkpoint/serde/types.py` · freegraph 自写以满足零依赖红线」⇒ FR-113 · SC-109 · data-model EM-14 · spec R-6
- [x] T095 在 `src/freegraph/contracts/protocols.py` 加 `from __future__ import annotations`（**首条语句区** · 在署名头与模块 docstring 之后）+ `if typing.TYPE_CHECKING:` 守卫块引入 L4 类型：把十三法返回类型 `Any` 收紧为 —— `get_tuple` ⇒ `CheckpointTuple | None` · `list` ⇒ `Iterator[CheckpointTuple]` · `put` ⇒ `RunConfig` · `put_writes` / `delete_thread` / `delete_for_runs` / `copy_thread` / `prune` ⇒ `None` · `get` ⇒ `StateSnapshot | None`（**第二轮 Q2 订正** · 非 `StateDict`）· `config_specs` ⇒ `list` · `get_delta_channel_history` ⇒ `Mapping[str, ...]` · `with_allowlist` ⇒ `Checkpointer`；**MUST NOT** 改方法名 / 参数名 / 方法集（**恰十三**）⇒ FR-117 · SC-110
- [x] T096 在同文件订正 docstring 的**内联上游行号**：`:219 → :241` · `:227 → :250` · `:374 → :398` · `:582 → :607` · `:713 → :742`（2026-12-07 重测真值 · 见 `research.md` §5.1）；并把「过渡 stub · 真实现归 B14F1 / B15F1」的措辞改为「**B14F1 增量已交付 MemorySaver 真实现**；SqliteSaver 仍为 stub（B15F1）」⇒ **spec R-1**（IR-1）
- [x] T097 [P] 在 `tests/contracts/test_protocols.py` 补断言：① `CHECKPOINTER_METHODS`（`:49`）**保持恰 13 个**且 `::test_method_set_is_exactly_thirteen`（`:196-198`）**恒绿**；② 新增「十三法返回类型注解中 `Any` 出现次数 == 0」；③ 新增「`freegraph.contracts` 在未安装 L4 的情形下可 import」（`TYPE_CHECKING` 守卫生效）；④ 若 T093 实测表明 mypy `--strict` 不过（**RED-17 / IR-8**），同批更新 `::test_mypy_strict_accepts_the_fixture` 相关夹具注解（**MUST NOT** `# type: ignore` 糊弄 / **MUST NOT** 放宽判据）；**先写、先失败**，再跑 T095 ⇒ FR-117 · SC-110

**Checkpoint**: L1 收紧完成且 `tests/contracts/` 全绿 ⇒ 可进入 L4 实现。**T094 / T097 可并行**（不同文件）；**T095 → T096 同文件 MUST 串行**。

---

## Phase 12: 甲档三法（plan P16 · 上游同构）

**Purpose**: `get` / `with_allowlist` / `get_delta_channel_history` + `config_specs` 实证。
**⚠️ 三条都改 `src/freegraph/persistence/memory.py` ⇒ MUST 串行**。

- [x] T098 在 `src/freegraph/persistence/memory.py` 实现 `get(config) -> StateSnapshot | None`：委托 `get_tuple(config)`；命中 ⇒ 返回其 **`.snapshot`**（L1 `StateSnapshot` 8 字段）；未命中 ⇒ **`None`**（**MUST NOT 抛**）；缺失 `thread_id` 的口径**沿用** `get_tuple`（`ValueError`）⇒ FR-102 · SC-101 · contracts §13.4
- [x] T099 在 `src/freegraph/persistence/memory.py` 实现 `with_allowlist(extra_allowlist)`：`extra_allowlist` 为空（`len == 0`）⇒ **返回 `self`**（`is` 同一对象）；非空 ⇒ `copy.copy(self)` **浅克隆** + 附加清单（存储容器**不**深拷贝 · 与原实例**共享**底层数据 —— 该行为**照抄上游** `checkpoint/base/__init__.py:743-751`）；**MUST NOT** 制造假效果（SC-106 明列「== 0」）⇒ FR-109 · SC-106 · contracts §13.7 · research D-28
- [x] T100 在 `src/freegraph/persistence/memory.py` 实现 `get_delta_channel_history(*, config, channels)`：空 `channels` ⇒ **`{}`**（早退）；走 **`parent_config`**（**非** `list(before=)`）逐祖先上溯，每祖先**只访问一次**；每通道在**最近有值祖先**处终止并以该值作 `seed`；`writes` 逆序累积后整体 `reversed` ⇒ **旧→新**；`seed` **仅在命中时写入该键**（MUST NOT 写 `None`）；**seed 祖先自身的 writes MUST 参与收集**（上游 `memory/__init__.py:161-166` 同款）；freegraph 读**稀疏状态 `snapshot.values`** 作 `channel_values` 的等价物（**X-11**）⇒ FR-108 · SC-105 · contracts §13.6
- [x] T101 在 `src/freegraph/persistence/memory.py` **核对** `config_specs` property **维持 `return []`**（`:397-400` 现状已正确）：**MUST NOT** 改为抛异常 —— CPython 3.11 的 `runtime_checkable.__instancecheck__` 做**实例级 hasattr**（触发 getter · `hasattr` 只吞 `AttributeError`）⇒ getter 抛异常会**连带炸掉** `isinstance` 与 `compile(checkpointer=...)`；只补 docstring 记录「上游缺省同构（`base/__init__.py:241-248`）· 实证结论：缺省即真实现」⇒ FR-103 · research D-26 补记
- [x] T102 [P] 在 `tests/persistence/test_memory_saver.py` 补甲档用例（**先写、先失败**）：`get` 三态（命中 ⇒ `StateSnapshot` / 未命中 ⇒ `None` 不抛 / 缺 `thread_id` ⇒ `ValueError`）；`get_delta_channel_history` 空入参 ⇒ `{}`、有通道无祖先 ⇒ **无 `seed` 键**（断言 `"seed" not in entry` · **不是** `is None`）、分叉线程只走在路径上的祖先、`writes` 旧→新；`with_allowlist([])` ⇒ `is s`、`with_allowlist([("x",)])` ⇒ `is not s` 且容器共享；`config_specs == []` 且 `isinstance(MemorySaver(), Checkpointer) is True`（getter 不炸）⇒ FR-102 / FR-103 / FR-108 / FR-109 · SC-101 / SC-105 / SC-106

**Checkpoint**: 甲档三法可独立验收（`quickstart.md` §17）；乙档可开工。

---

## Phase 13: 乙档三法（plan P17 · 自研真实现 · X-09）

**Purpose**: `delete_for_runs` / `copy_thread` / `prune`。上游 `InMemorySaver` **无实现** ⇒ 按上游 **docstring 语义规格**自研。
**⚠️ 三条都改 `src/freegraph/persistence/memory.py` ⇒ MUST 串行**。

- [x] T103 在 `src/freegraph/persistence/memory.py` 把 `delete_for_runs` 的 stub（`:368-369`）替换为真实现：按快照 `metadata["run_id"]`（上游 `CheckpointMetadata.run_id` · `base/__init__.py:60-61`）判定归属，删除 `metadata["run_id"] ∈ run_ids` 的**全部快照及其 pending writes**；**幂等**（`run_ids` 空 / 无命中 ⇒ 无操作 · **不抛**）；**MUST NOT** 影响其它 run / 线程；`run_ids` 非序列或元素非 `str` ⇒ `TypeError`（X-10）；**当前限制**：freegraph 运行期不写 `metadata["run_id"]`（`contracts/types.py:358`）⇒ 本方法交付**能力面**，运行期填充归 **B16F1**（**L-4** / I-6）⇒ FR-104 · SC-102 · contracts §13.1
- [x] T104 在 `src/freegraph/persistence/memory.py` 把 `copy_thread` 的 stub（`:371-372`）替换为真实现：把 `source` 的**全部祖先快照及其 pending writes** 复制到 `target`（上游 docstring 硬要求 `base/__init__.py:388-396`：只复制头快照 ⇒ target 的 DeltaChannel 状态**不可重建**）；**保留原 `checkpoint_id` 与父链指向**；pending writes 按 `WRITES_IDX_MAP` 去重键 `(task_id, idx)` 一并复制；`target` 的顺位 id 计数器**独立初始化**（复制后 `source` 仍可写而不串扰）；**幂等**（`source` 不存在 ⇒ 无操作 · 不抛）；**`source == target` ⇒ 无操作**（**X-13** freegraph 自创语义 · MUST NOT 字面自复制 · MUST NOT 报错）；非 `str` ⇒ `TypeError` ⇒ FR-105 · SC-103 · contracts §13.2 · research D-27
- [x] T105 在 `src/freegraph/persistence/memory.py` 把 `prune` 的 stub（`:405-408`）替换为真实现：`strategy="keep_latest"` ⇒ 每线程只保留最新快照（含其 pending writes）；`strategy="delete"` ⇒ 删除全部；其它值 ⇒ **`ValueError`**（点名支持集 · X-10）；**DeltaChannel 安全**：读 `metadata["scheduler"]` 的 **`delta_channels` 键**（data-model EM-16 · 加性新键）判定，**MUST 只读、MUST NOT 解释其内容**；**键缺席 ⇒ 跳过该线程**（无法判定 ⇒ 不动 · **MUST NOT 静默裁剪**）；裁剪后 **MUST NOT** 留下「有快照无父链」的悬挂写入（原子性同 FR-031）；**MUST NOT** 新增持久化载体（合裁定 8）、**MUST NOT** import L2（G25）；写入方 = L3 调度侧（指名 **B7F1 余量 / B27F1** · **I-10** / **L-3**）⇒ FR-106 / FR-107 · SC-104 · contracts §13.3 · research D-22 / D-24
- [x] T106 [P] 在 `tests/persistence/test_memory_saver.py` 补乙档用例（**先写、先失败**）：`delete_for_runs` 只删命中 run + 空入参幂等 + 其它线程不变；`copy_thread` 的**父链 id 集合相等** + pending writes 逐项相等 + `source == target` 时**快照数变化 == 0**；`prune("keep_latest")` 后每线程 1 条、`prune("delete")` 后 0 条、非法 `strategy` 抛 `ValueError`、**`delta_channels` 键缺席的线程被跳过（快照数不变）**、悬挂写入数 == 0；**并拆分既有用例 `::test_delete_for_runs_and_copy_thread_are_not_implemented_in_v1`（`:60-65` · RED-18）**：「抛 `NotImplementedError`」改为「两方法成功返回 `None` 且幂等」（**拆分而不删** · 判据只可更严 · 保留方法存在断言）⇒ FR-104 / FR-105 / FR-106 / FR-107 · SC-102 / SC-103 / SC-104

**Checkpoint**: 十三法**无一 stub** 达成（`quickstart.md` §16 / §18）；`inspect.getsource(memory).count("NotImplementedError") == 0`。

---

## Phase 14: DeltaChannel 快照面（plan P18 · 按层可交付面拆分）

**Purpose**: 交付 ②blob 载体接线 + ③回放原语；④写侧时机 / ⑤通道识别**指名 v1 owner**（**不越界**）。

- [x] T107 在 `src/freegraph/persistence/` 新增 `_delta_replay.py`（署名头 + 模块 docstring 为首个语句）：实现回放原语 —— 「祖先写入**旧→新**一次 `reducer` 调用 + `Overwrite` 作重置点（只回放到其后的写入）」，同构上游 `langgraph/channels/delta.py:139-157`；**reducer MUST 由调用方以参数传入** ⇒ **MUST NOT** import L2（G25）；只 import L1（`_DeltaSnapshot`）+ 标准库；导出 `_replay_writes(writes, reducer, *, empty)` 之类的**私有**函数（**不进任何 `__all__`**）⇒ FR-114 · SC-109 · contracts §13.9 ③
- [x] T108 [P] 新增 `tests/persistence/test_delta_replay.py`（署名头 + docstring）：① 回放原语的重建值 == 逐条归约的结果（批式不变性）；② `Overwrite` 后的写入才参与归约；③ 空 `writes` ⇒ 返回基值不改；④ `_DeltaSnapshot` 的字段数 == 1、出现在 `freegraph.contracts.__all__` / `freegraph.persistence.__all__` 的次数 == **0**、`json.dumps` 不抛 ⇒ FR-113 / FR-114 · SC-109
- [x] T109 在 `src/freegraph/persistence/_delta_replay.py` 或 `memory.py` 的 docstring 中**登记跨层缺口**（**只写文档 · 不写实现**）：④ 写侧时机（`snapshot_frequency` / `DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT` 双触发 · 上游 `pregel/_checkpoint.py:50-79` · blob 写入点 `:201`）归 **B7F1 余量 / B27F1**；⑤ `DeltaChannel.from_checkpoint` 识别 `_DeltaSnapshot` blob（上游 `delta.py:133-134`）归 **B5F1 补做**；并注明「本增量只交付 ①读侧 ②blob 载体 ③回放原语」（spec **I-1** / **L-1** / FR-115）⇒ FR-115 / FR-116

**Checkpoint**: DeltaChannel 的 L4 可交付面完成；**MUST NOT** 因「想让 seed 有效果」而越界做写侧（**K-14**）。

---

## Phase 15: `finished` 载荷存取（plan P19 · 预期零实现改动）

**Purpose**: 验证「透明存取」已天然成立，把判据落成测试。

- [x] T110 新增 `tests/runtime/test_b14f1_finished_payload.py`（署名头 + docstring · **先写、先失败**）：① `LastValueAfterFinish.checkpoint()` 的 `(value, finished)` 经 `put` → `get_tuple` 后 **`==` 原载荷**；② `finished` 位在往返中**不被改写**（`back[1] is payload[1]`）；③ `NamedBarrierValueAfterFinish` 的 `(seen, finished)` 同款；④ `DeltaChannel` / `UntrackedValue` 的 `_MISSING` 载荷往返一致；⑤ `get_tuple().scheduler["channel_versions"]` 与写入时的 `SchedulerState.channel_versions` **逐 key 相等**；⑥ 断言 `MemorySaver` **无** `finished` 相关公开属性（`dir()` 扫描）⇒ FR-110 / FR-111 / FR-112 · SC-107 / SC-108
- [x] T111 **核对**（不预期改动）：确认 `MemorySaver.put` / `get_tuple` 对 `values` 的深拷贝已使 `finished` 透明存取成立（`superstep.py:315-352` 的 `to_checkpoint` **不含 `channels`** ⇒ `finished` 随稀疏状态 `values` 走）；若 T110 有红 ⇒ 修**测试对载荷的理解**而非在 saver 里加解释分支（**MUST NOT** 解释 `finished` · **MUST NOT** 新增查询面 · 语义消费归 **B28F1**）⇒ FR-110 / FR-112 · SC-107

**Checkpoint**: `finished` 存取有可判定判据；若需改 `src/` 则**必须**先确认不是越界。

---

## Phase 16: 差分 + 门禁（plan P20 · FR-119 / FR-120）

**Purpose**: 双层对跑 + 判词分流 + 零 import 门禁。

- [x] T112 [P] 在 `tests/differential/parity_probe.py` **加性扩展** saver 级对跑能力（可选字段 · **既有 15 个场景的行为与判词 MUST 逐字不变**）：新增可空的 `saver_ops` 字段承载「同一操作序列在两侧各跑一遍」；复用既有 `run_freegraph` / `run_upstream` 双侧执行器与判词三态（`:82-83`）⇒ FR-119 · SC-111 · research D-29
- [x] T113 在 `tests/differential/test_b14f1_checkpoint_parity.py` 落 **D-16…D-20**（甲档 · 判词 **SAME**）：`config_specs` 两侧均 `[]`（D-16）· `get` 命中/未命中（D-17）· `get_delta_channel_history` 空 `channels` 均 `{}`（D-18）· 有通道无祖先值 ⇒ 无 `seed` 键（D-19 · 注明「**形状对拍、非值对拍**」）· `with_allowlist([])` 同一性（D-20 · 注明「只验方法面」）⇒ FR-119 · SC-111
- [x] T114 在 `tests/differential/test_b14f1_checkpoint_parity.py` 落 **D-21…D-27**（乙档 + 跨层 · **依赖 T113 · 同文件 MUST 串行**）：`delete_for_runs`（D-21）/ `copy_thread`（D-22）/ `prune`（D-23）三场景上游均 **`NotImplementedError`**、freegraph 成功 ⇒ 判词 **`DIFF · 上游无实现`**（X-09）；**D-22′** 同线程分支 ⇒ 判词 **`DIFF · 上游无对位`**（X-13）；`finished` 往返（D-24）；图级回归（D-25）；`_DeltaSnapshot` 往返（D-26 · 跨层缺口）；零依赖门禁（D-27）。⚠️ **硬判据：假 SAME 数 == 0** —— 给上游不存在的语义记 SAME = 用测试给自研代码背书（违原则 VIII）⇒ FR-119 · SC-111
- [x] T115 扩展 `tests/contracts/test_b14f1_contracts.py` 的零 import 门禁（AST / `sys.modules`）：覆盖新增真实现路径 —— `src/freegraph/persistence/**` 的第三方 import 数 == 0、L4 → L2 / L3 的 import 边数 == 0、`_DeltaSnapshot` 不进 `contracts.__all__`（符号数仍 **27**）、`persistence.__all__` 仍 **3 符号**、`MemorySaver` 构造签名零变更 ⇒ FR-120 · SC-112

**Checkpoint**: 判词分流可判定；**T112 与 T113/T114 同写不同文件可并行**，但 **T113 → T114 同文件 MUST 串行**。

---

## Phase 17: 文档与承接同批（plan P21 · 承接义务 ①②③）

**Purpose**: spec 的 **R-1…R-13** 回溯义务落地 + `acceptance.py` 同批同步。

- [x] T116 更新 `COMPAT.md`：① **B14F1 行 `:46`** 销账「`delete_for_runs` / `copy_thread` 真实现 + `prune` 等 5 方法」（⚠️ **async 不销** · 归 B30F1）；② **串行步 9 `:94`** 状态更新；③ **功能域 D 行 `:249`** 销账（⚠️ **`task_id` 不销**（B16F1）· **async 不销** · **Store / Postgres 不销**）；④ ⚠️ **订正 `:279` 的「2026-12-04 实测订正」错误行号**（按 `research.md` §5.1 真值回改 · **全 13 法**：`:219→:241` / `:227→:250` / `:374→:398` / `:582→:607` / `:713→:742` / `:239→:262` / `:253→:277` / `:277→:301` / `:300→:324` / `:320→:344` / `:331→:355` / `:350→:374` / `:692→:721`）；⑤ **`Checkpointer` 机读行 `:175`** 的行号列同批回改（同④的全量映射）。⚠️ **`Store` 机读行有逐字 baseline 断言**（`tests/contracts/test_b24f1_compat.py:139-173`）⇒ **MUST NOT 动** ⇒ **spec R-1** / IR-1
- [x] T117 [P] 更新 `specs/b5f1-channels/contracts/channel-contract.md` **§8.12 I-8-3**：把「saver 存取集成 → B14F1」回填为「**①读侧 ②blob 载体 ③回放原语 → B14F1 已兑现** · **④写侧时机 ⑤通道识别 → 指名 v1 owner（B7F1 余量 / B27F1 · B5F1 补做）**」⇒ **spec R-3** / I-8
- [x] T118 同批同步 `harness/verification/B14F1/acceptance.py`（**RED-16** · 承接义务 ②）：`v1_protocol`（`:85-100`）的方法名列表 **8 → 13**；新增六法真实现断言（`get` / `delete_for_runs` / `copy_thread` / `prune` / `get_delta_channel_history` / `with_allowlist`）+ SC-101…SC-112 的抽样断言；保持退出码 0/1/2 三态；只 import freegraph + 标准库 ⇒ **spec R-4** / IR-6 · SC-101 / SC-112
- [x] T119 更新 `harness/verification/B14F1/manual-verification.md`：
  - ① 追加「2026-12-07 增量」段（环境 / 步骤 / **真实**实测输出 / 结论 / 遗留问题）；
  - ② ⚠️ **写入「发起者追认」段（宪法 v1.9.0 ③ · 合入前 BLOCKING · MUST NOT 跳过）** —— 逐条登记
    三处破冻结面 / 偏离，每条写明「**上游对照** + 追认理由 + 日期」：
    **IR-2**（`src/freegraph/contracts/protocols.py` 的十三法返回类型 `Any` → 具体 · 触碰 **G7 / G8** 冻结面
    · 上游对照 = 「上游 `get_tuple` / `get` 等**已有具体返回类型** ⇒ freegraph 原用 `Any` 占位是**待收紧**而非上游形态」）·
    **IR-3 / X-09**（`delete_for_runs` / `copy_thread` / `prune` **自研真实现** · 上游对照 =
    「上游 `InMemorySaver` **未覆写**（`checkpoint/memory/__init__.py` 全 707 行）· 基类只
    `raise NotImplementedError`（`base/__init__.py:355/374/398`）⇒ **上游无此项 ⇒ 属自研区**」）·
    **IR-4 / X-13**（`copy_thread(source, source)` 取**无操作** · 上游对照 = 「上游恒抛异常、
    **走不到此分支** ⇒ 无上游对位」）；
    **追认次数每 feature MUST ≤ 1 次**；**未落盘追认文字前 MUST NOT 合入**；
  - ③ 把 T093 的 mypy 探测结果记入「遗留问题」段；
  - ④ 贴 acceptance 的新计数（T118 落地后）⇒ **spec R-4** · **IR-6** · 宪法 v1.9.0 ③
- [x] T120 [P] 更新 `tests/contracts/fixtures/external_impl.py`（`:92-121`）与 `tests/facade/_compiled_support.py`（`:50-90`）的 **docstring**：把「过渡 stub · 真实现归 B14F1」改为「模拟外部实现的夹具（**非** `MemorySaver`）· B14F1 增量已交付 `MemorySaver` 真实现」；**MUST NOT** 把夹具改成真实现（它们是协议一致性断言的对照物）⇒ **IR-7**
- [x] T121 [P] 下游承接登记：`harness/features/README.md` + **B15F1**（I-3 / I-7 · Sqlite 侧边界 + 允许清单作用面 · **L-2** 生效）· **B28F1**（I-2 · `finished` 语义消费）· **B27F1**（I-5 · `ns` 载体 · **L-1 / L-3** 生效）· **B30F1**（I-4 · async）· **B16F1**（I-6 · `run_id` / `task_id` · **L-4** 生效）· **B7F1 余量**（I-1 / I-10 · DeltaChannel 写侧 + `delta_channels` 键 · **L-1 / L-3** 生效）· **B7F3**（I-9 · `consume()`）⇒「立项 / 补做时核对承接 **并核对「当前限制与判据生效条件」L-1…L-4**」注记 + 对应提示词初稿承接注记 ⇒ **spec R-12**
- [x] T122 [P] 更新 `harness/proposals/立项书.md` §4.6 defer 行（`:341` 四方回溯清单）：`finished` 位的**存取侧已交付**（B14F1 增量）· **语义消费**归 B28F1 ⇒ **spec R-13**

**Checkpoint**: 承接义务三条全部落地。

---

## Phase 18: 增量 Polish & 审计（plan **P22**）

- [x] T123 跑增量定向回归：`.venv/bin/python -m pytest tests/contracts/ tests/persistence/ tests/differential/test_b14f1_checkpoint_parity.py -q`；确认 RED-14 / RED-15 已消解、其余保持绿 ⇒ SC-101…SC-112
- [x] T124 跑 `quickstart.md` 的增量场景 **§16–§21**（六法 / 甲档 / 乙档 / `finished` 往返 / 类型收紧 / 判词分流 + 门禁），把不适用项显式记入人工验证「遗留问题」⇒ SC-101…SC-112
- [x] T125 跑全量回归 `.venv/bin/python -m pytest -q --tb=no`：确认除上游缺席 / 平台档 skip 外**全绿**；把最终 passed / skipped 计数写回 `harness/verification/B14F1/manual-verification.md` 的增量段，并与 **2026-12-07 基线 2954 passed / 12 skipped** 对比（新增用例数应 ≈ 测试增量行数所对应的用例数；**skip 数不得增加**）⇒ FR-120 · SC-112
- [x] T126 在 `tasks.md` 的「行数预算」表**追加增量行**（实现 ≈ 320 / 测试 ≈ 520 / 合计 ≈ 840 · research **D-30**）并填**实施期实测**；若超预算如实登记，**MUST NOT** 削减 FR / SC ⇒ **plan R-7** 同款纪律（⚠️ spec 的 R-7 是 `test_protocols.py` 修订义务 · 两套编号不同源）
- [x] T127 做增量追溯审计（**写回 `specs/b14f1-checkpointer-memory-saver/tasks.md` 的两张增量追溯表**）：FR-101…FR-120（20 条）与 SC-101…SC-112（12 条）全部至少挂 1 条任务；用解析脚本从**任务行尾** `⇒ FR/SC` 机械核对「表中有、正文无」与「正文有、表中无」均为 **0**；核对编号连续无跳号；**并审计 `specs/b14f1-checkpointer-memory-saver/spec.md` 的 X-09…X-13 / P-22…P-30 / D-16…D-27 / L-1…L-4 / I-1…I-10 全部有 v1 owner 且无「留给 v2」项** ⇒ FR-101 · FR-115 · FR-116 · FR-120 · SC-101 · SC-111 · SC-112
- [x] T128 做增量零扩张审计（**证据写回 `harness/verification/B14F1/manual-verification.md` 的增量段**）：`MemorySaver` 构造签名与 `src/freegraph/persistence/__init__.py` 的 `__all__`（3 符号）零变更；`src/freegraph/contracts/__init__.py` 的 `__all__` 仍 **27**；`src/freegraph/persistence/sqlite.py` 改动行数 == **0**；async 实现数 == **0**；零新增第三方依赖 / env / 出站；零新增门禁编号；G25 对 `src/freegraph/persistence/` 判绿 ⇒ FR-118 · SC-112

---

## 增量 Dependencies & Execution Order

### Phase 依赖（增量部分）

```
Phase 10 (T090b 沙箱实测 · T091-T093 冻结断言预修)
   T090b (逻辑前置 · 沙箱实测补全红点 · 新增项追加 RED-19+ · 未变红项说明原因)
   ├─ T091 [P] ─┐
   ├─ T093 [P] ─┼─→ Phase 11 (L1 契约修订 · BLOCKS 全部 L4 实现)
   └─ T092 ─────┘        ├─ T094 [P] ─┐
                         ├─ T095 → T096 (同文件串行)
                         └─ T097 [P] ─┘
                                ↓
                    Phase 12 (甲档 · memory.py 串行)
                      T098 → T099 → T100 → T101 → T102 [P]
                                ↓
                    Phase 13 (乙档 · memory.py 串行)
                      T103 → T104 → T105 → T106 [P]
                                ↓
              ┌─── Phase 14 (DeltaChannel)  T107 → T109 ; T108 [P]
              ├─── Phase 15 (finished)      T110 → T111
              └─── Phase 16 (差分门禁)      T112 [P] ; T113 → T114 ; T115 [P]
                                ↓
                    Phase 17 (文档承接 · 可并行度高)
                      T116 ; T117 [P] ; T118 → T119 ; T120 [P] ; T121 [P] ; T122 [P]
                                ↓
                    Phase 18 (审计)  T123 → T124 → T125 → T126 → T127 → T128
```

### 关键串行约束（**MUST NOT 并行**）

| 组 | 原因 |
|---|---|
| T095 → T096 | 同写 `src/freegraph/contracts/protocols.py` |
| T098 → T099 → T100 → T101 | 同写 `src/freegraph/persistence/memory.py` |
| T103 → T104 → T105 | 同上（且 **Phase 13 依赖 Phase 12** —— 同文件） |
| T113 → T114 | 同写 `tests/differential/test_b14f1_checkpoint_parity.py` |
| T118 → T119 | 验收脚本与人工记录同源 |
| Phase 11 → Phase 12/13 | L1 返回类型收紧是 L4 实现的**类型前提** |

### 可并行组（**不同文件**）

- **Phase 10**：T091 / T093 与 T092 互不重叠（三个不同文件）
- **Phase 11**：T094（新文件）与 T097（`test_protocols.py`）可与 T095/T096 并行
- **Phase 12/13 的测试**：T102 / T106 同写 `tests/persistence/test_memory_saver.py` ⇒ **彼此串行**，但与 `src/` 实现可并行编写（先失败后实现）
- **Phase 16**：T112（`parity_probe.py`）/ T115（`test_b14f1_contracts.py`）与 T113/T114 三者互不重叠
- **Phase 17**：T117 / T120 / T121 / T122 四者不同文件 ⇒ 高度可并行

### 增量 MVP（最小可验收集）

```
T090b                （沙箱实测补全红点 · 逻辑前置）
T091 + T092          （红线预修）
T095 + T096          （L1 收紧）
T098 + T099 + T100   （甲档三法）
T103 + T104 + T105   （乙档三法）
T102 + T106          （单测）
T125                 （全量回归）
```
⇒ 达成 **SC-101**（十三法无 stub）+ **SC-102/103/104/105/106**（六法行为）
+ **SC-110**（类型收紧）⇒ COMPAT 功能域 D 行的核心缺口**已销账**。

**DeltaChannel（T107–T109）与差分（T112–T115）可延后**，但 **T116（COMPAT 销账）MUST 与
实现同批** —— 否则兼容矩阵与代码状态不一致。

---

## 行数预算（**约束** · 立项书 §5.2）

| 项 | 立项书 | 本 tasks 的计划拆分 | 实施期实测 |
|---|---|---|---|
| 实现 | 560 | L4 包 ~260 · 运行期接线 ~180 · 编译期校验 ~30 · demo / 文档 ~90 | **986**（实测；含 L4 新增 434 · `_checkpoint.py` 148 · `superstep.py` / `_stategraph.py` / `protocols.py` 改动 147 · 验收脚本 257） |
| 测试 | 640 | L4 单测 ~220 · 运行期 ~260 · 差分 ~120 · 守卫 / 契约 ~40 | **1,767**（实测；新增测试 1,597 + 既有测试适配 / 验收守卫 170） |
| **合计** | **1,200** | **~1,200** | **2,753**（超预算；按 plan **R-7** 如实登记，**未削减任何 FR / SC**） |

### 增量行数预算（2026-12-07 · 十三法真实现）

| 项 | research **D-30** 的计划拆分 | 实施期实测 |
|---|---|---|
| 实现 | ≈ **320**（六法真实现 + 回放原语 + `_DeltaSnapshot`） | **577**（净增；2026-12-07 实测：src 改动 +253 · 新模块 239（`_delta.py` 73 / `_checkpoint_tuple.py` 67 / `_delta_replay.py` 99）· acceptance +85；毛增 647） |
| 测试 | ≈ **520**（单测 + D-16…D-27 + 零 import 门禁） | **1,304**（净增；既有测试适配 / 增补 +975 · 新文件 329（`test_delta_replay.py` 173 / `test_b14f1_finished_payload.py` 156）；毛增 1,356） |
| **合计** | **≈ 840** | **1,881**（净增 · 毛增 2,003） |

> **超支登记（R-7 同款纪律 · 2026-12-07）**：合计净增 ≈ **1,881** 行 > 预算 ≈ 840。
> 超支来源（如实）：① 契约注解纪律下的**高密度 docstring**（protocols / memory /
> 两个新 L1·L4 模块）；② D-16…D-27 **12 个差分场景** + 夹具 6 方法注解对齐 +
> `parity_probe` 的 `saver_ops` 机制；③ **G2 / G25 合规返工**（TYPE_CHECKING 方案
> 与门禁冲突 ⇒ 沙箱实测取证 + 方案 A 落地 + 两轮测试修正）。**未削减任何 FR / SC**；
> 判据零放宽。

> 增量是**在同一批文件上增补**（不新建包）⇒ 与基线 2,753 行**分开计账**；
> 超支按 **R-7** 同款纪律如实登记，**MUST NOT** 削减 FR / SC。

> ⚠️ 超支 MUST 按 plan **R-7** 如实登记；**MUST NOT** 通过削减 FR / SC 来压行数。
> 新增 `harness/verification/B14F1/acceptance.py` 属可选；若落地，行数计入「实现 / 验收」并在 T086 登记。

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**：无依赖，可立即开始。
- **Phase 2 Foundational**：依赖 Setup；**阻塞所有用户故事**。
- **Phase 3 US1 / Phase 4 US2 / Phase 5 US3**：依赖 Foundational；三者可并行（不同文件为主）。
- **Phase 6 US4**：依赖 US1（每轮 / 初始快照）+ US2（pending writes 取回）+ US3（隔离）。
- **Phase 7 US5**：依赖 US1（每轮策略）+ US2（pending writes）+ US3（隔离）。
- **Phase 8 US6**：依赖 US1（当前 checkpoint id）+ US3（无 saver / 无 thread_id 路径）。
- **Phase 9 Polish**：依赖 US1–US6 完成；差分可提前写骨架，但最终断言依赖实现。

### User Story Dependencies

| Story | 依赖 | 说明 |
|---|---|---|
| **US1** | Foundational | 快照计数 / 8 字段 / 执行语义不变 |
| **US2** | Foundational | pending writes 往返 / 分层 / 去重 |
| **US3** | Foundational | 两线程隔离 / 无 `thread_id` 跳过 |
| **US4** | US1 / US2 / US3 | 真实 saver 的恢复闭环 |
| **US5** | US1 / US2 / US3 | 静态 / fan-out / 屏障 |
| **US6** | US1 / US3 | span id / 编译期 / 事件数据源 |

### Within Each User Story

- Tests MUST 先写、先失败，再实现。
- L4 数据载体 → 存储实现 → 读侧 / 写侧 → 运行期接线 → 定向回归。
- 同一文件的多项修改 MUST 串行（如 `memory.py` 的 T015–T023）。

---

## Parallel Opportunities

- **Setup**：T003 / T005–T012 的测试骨架可并行（不同文件）。
- **Foundational**：T025（`test_checkpoint_tuple.py`）可与 T026 并行；T026–T028 同写 `tests/persistence/test_memory_saver.py` ⇒ **MUST 串行**。T031 / T032 可并行；T033 与 T031 同写 `test_compiled_graph.py` ⇒ **MUST 串行**。
- **US1 / US2 / US3**：T035（US1）与 T043（US2）不同文件 ⇒ 可并行；T049 与 T043 同写 `tests/persistence/test_memory_saver.py` ⇒ **串行**；T051 与 T035 同写 `tests/runtime/test_b14f1_step_snapshots.py` ⇒ **串行**；实现任务都改 `src/freegraph/runtime/superstep.py` ⇒ **MUST 串行**或由同一人合并。
- **US4 / US5**：T054（US4）与 T061（US5）不同文件 ⇒ 可并行；T060 与 T054 同写 `tests/runtime/test_b14f1_resume.py` ⇒ **串行**；实现共享 `_run_graph_loop`，**MUST 串行**或由同一人合并。
- **US6**：`_run_round` / `_stategraph` 与 US4/US5 的 `_run_graph_loop` 改动需协调；建议 US4/US5 完成后再合。
- **Polish**：T074–T076 同写 `tests/differential/test_b14f1_checkpoint_parity.py` ⇒ **MUST 串行**；T078–T084 文档 / demo / 人工记录可并行（注意 T080 / T081 同源）。

### Parallel Example: US1 + US2 + US3

```bash
# 在 Foundational 完成后，可并行启动「不同文件」的测试编写：
Task: "US1 快照计数测试" in tests/runtime/test_b14f1_step_snapshots.py
Task: "US2 pending writes 往返测试" in tests/persistence/test_memory_saver.py
```

> ⚠️ US1 / US2 / US3 的**实现**都改 `src/freegraph/runtime/superstep.py`
> ⇒ **同一文件 MUST NOT 并行写**；请按 US1 → US2 → US3 串行或由同一人合并。
> ⚠️ T043–T045 与 T049–T050 都可能落 `tests/persistence/test_memory_saver.py`
> ⇒ 该文件的测试用例也 **MUST 串行**；不同测试文件之间才可并行。
> ⚠️ T051 与 T035/T036 同写 `tests/runtime/test_b14f1_step_snapshots.py`；T060 与 T054
> 同写 `tests/runtime/test_b14f1_resume.py` ⇒ 这两组也 **MUST 串行**。

---

## Implementation Strategy

### MVP First（US1 + US2 + US3 · 三个 P1）

1. 完成 Phase 1 Setup。
2. 完成 Phase 2 Foundational（**阻塞所有故事**）。
3. 完成 US1（快照）+ US2（pending writes）+ US3（隔离）。
4. **STOP and VALIDATE**：跑 US1–US3 定向回归 + `quickstart.md` §1–§3。
5. 此时已满足验收判据 **A1 / A2 / A3 / A4**。

### Incremental Delivery

1. Foundational → L4 saver 可用。
2. US1 → 每步快照可复盘。
3. US2 → pending writes 可重放。
4. US3 → 多会话隔离。
5. US4 → 真实 saver 的恢复闭环（人工 V-1 补齐）。
6. US5 → 静态 / fan-out / 屏障。
7. US6 → span / 编译期 / 事件数据源。
8. Polish → 差分 / demo / 文档 / 全量回归。

### Parallel Team Strategy

- 1 人：Foundational → US1 → US2 → US3 → US4 → US5 → US6 → Polish（严格串行）。
- 2 人：A 做 L4（T014–T028）+ US2/US3；B 做运行期（T029–T030 / US1 / US4 / US5）；US6 合流。
- 3 人：A 做 L4 + 单测；B 做运行期快照 / 恢复；C 做差分 + demo + 文档；US6 由 B 收尾。

---

## Notes

- **唯一权威**：`spec.md`；本 tasks 只承接；若冲突以 spec 为准并回修本文件。
- **Tests**：spec 的 SC 全部可测；测试 MUST 先写、先失败；**MUST NOT** 用实现代替判据。
- **冻结面**：L1 / 门面 / `runtime.__all__` / `superstep.__all__` / `Span` 11 字段 / `StateSnapshot` 8 字段**零改动**。
- **L4 边界**：`persistence` 只 import L1 + stdlib；`runtime/**` 通过鸭子类型调用 saver，**MUST NOT** import `freegraph.persistence`。
- **不伪造**：`stream(checkpoints)` 消费端未接线前，MUST NOT 产生伪造事件。
- **不越界**：不实现 `SqliteSaver` / `get_state` / `Time Travel` / `Store` / Postgres / async。
- **文档纪律**：`README.md` 只改 `Checkpointer` 行与边界段，**不新增**兼容矩阵行。
- **人工验证**：`harness/verification/B14F1/manual-verification.md` 五段齐全 + 真实输出；禁止代签。
- **红点纪律**：RED-1…RED-13 按「拆分而不删 + 判据只可更严」处置；其余测试保持绿。

---

## 增量 Notes（2026-12-07 · 覆盖上方 Notes 的对应条）

- **唯一权威**：`spec.md` 的**增量节**；上方 T001–T090 **已交付**，**MUST NOT 回改**。
- **增量不新增用户故事**：US1–US6 语义不变；增量是**补齐既有能力面** ⇒ 任务按
  `plan.md` 的 **P14…P21** 依赖序分组（见「增量 FR ⇄ 既有 US 映射」追溯）。
- **三法自研已追认**：`delete_for_runs` / `copy_thread` / `prune` 上游 `InMemorySaver`
  **无实现** ⇒ freegraph 自研并登记 **X-09**（`DIFF · 上游无实现` · **非「更严」**）；
  `copy_thread(source, source)` 登记 **X-13**（`DIFF · 上游无对位`）。
- **判词分流是硬判据**：甲档 SAME / 乙档 `DIFF · 上游无实现`；**假 SAME 数 MUST == 0**
  （给上游不存在的语义记 SAME = 用测试给自研代码背书 · 违原则 VIII）。
- **`config_specs` 纪律**：MUST 维持 `return []` —— property getter 抛异常会炸
  `runtime_checkable` 的 `isinstance` ⇒ 连带炸 `compile(checkpointer=...)`
  （CPython 3.11 实测 · research D-26 补记）。
- **`prune` 的保守缺省是安全底线**：`scheduler["delta_channels"]` **键缺席 ⇒ 整体跳过**；
  MUST NOT 退化为「不跳过」（= 上游点名的**静默数据丢失** · **K-11**）。
- **不越界**（各有 v1 owner · ⚠️ **没有「留给 v2」**）：async（B30F1）· `SqliteSaver`（B15F1）·
  `finished` 语义消费（B28F1）· DeltaChannel 写侧时机（B7F1 余量 / B27F1）·
  通道识别 blob（B5F1 补做）· `ns` 载体（B27F1）· `run_id` / `task_id` 行为（B16F1）。
- **不造假**：`with_allowlist` 的语义效果（**L-2**）与 `get_delta_channel_history` 的
  `seed`（**L-1**）MUST NOT 为凑判据而制造假效果（SC-106 明列「== 0」）。
- **COMPAT 行号**：以 `research.md` §5.1 的 **2026-12-07 重测真值**为唯一权威；
  ⚠️ **MUST NOT** 反向以 `COMPAT.md:279` 的错误订正覆盖 `:46` 的正确锚点（**T116**）。
- **行号纪律**：Beta 面（`DeltaChannel` / `get_delta_channel_history` / `DeltaChannelHistory` /
  `counters_since_delta_snapshot`）换上游版本 MUST 全部重核实（FR-116 · DR-7）。

---

# 2026-12-21 增量任务（CheckpointTupleShape 只读属性类型兼容修正）

> **性质**：**增量**（拆分而不删）—— 上方 T001–T128（含 2026-12-07 增量）**全部 `[x]` 已交付**，
> **不得回改**。本节从 **T129** 起编号，按 `plan.md` 的 **P23…P31** 实施序列展开。
> **规范性来源**：`spec.md` 增量节（裁定 19 / 20 · FR-121…FR-124 · SC-113…SC-115 ·
> R-14…R-24 · N-1…N-4）；`plan.md` 增量节（IR-9…IR-11 · RED-19…RED-21 · K-15…K-19 ·
> P23…P31）；`research.md` §6（D-31…D-38）。
>
> ⚠️ **为什么本节不带 `[USn]` 故事标签**：增量**不新增用户故事**（US1–US6 已交付且语义不变 ·
> 本增量**运行期行为零变化**），而是修复**静态类型契约层**（类型契约 patch · N-1）。
> 故事归属见下方「增量 FR ⇄ 既有 US 映射」。任务分组以 **plan 的 P23…P31 依赖序**为准
> （这是可执行性的权威依据）。
>
> ⚠️ **编号防撞名**：本节 `T129+` / `RED-19…RED-21` / `IR-9…IR-11` / `D-31…D-38` /
> `K-15…K-19` / `P23…P31`；spec 的 `R-14…R-24` 与 2026-12-07 增量的 `R-1…R-13` 是
> **回溯义务表**、基线 plan 的 `R-1…R-12` 是 **plan 登记项** —— **三者不同源**，引用 MUST 带限定。
>
> ⚠️ **同批硬约束（K-15 · 红线）**：**T130 + T133① MUST 同批**（否则 RED-19 常红）；
> **T131 + T132 + T133 + T134 MUST 同批**（否则 dev 组一装 mypy 即永久红 CI 或恒 skip）。
> **MUST NOT** 拆成多个 commit 让中间态留在永久红 CI。

### 增量 FR ⇄ 既有 US 映射（追溯用 · 不改故事结构）

| 增量 FR | 服务的既有 US | 说明 |
|---|---|---|
| FR-121 / FR-122 | **跨切面**（无单一 US · 关联验收判据 **A4**「`MemorySaver` 满足 `Checkpointer` 协议」） | 静态（非运行期）层面三 saver 满足协议；US1–US6 的运行期语义**零变化** |
| FR-123 / FR-124 | **跨切面**（无单一 US） | 静态回归门禁与同批修复义务：把「静态兼容」固化为恒绿判据 |

> 下游价值：本 patch 发布后 freechain 移除 `cast("Checkpointer", ...)` 2 处
> （`../freechain/tests/test_persistence.py:38,127` · 其 AGENTS.md Q27 纪律）——
> 属 **R-23 承接义务**（外部仓库 · 本仓库 MUST NOT 代改）。

---

## Phase 19: 增量 Setup（沙箱红点预核 · plan **P23**）

**Purpose**: 改源码前用实测锁定红点清单（宪法 v1.11.0 · **MUST NOT 只凭推理**）；本阶段**只读沙箱**，不改主工作树。

- [x] T129 **沙箱红点预核**（宪法 v1.11.0 · **逻辑前置**）：在 `/tmp/opencode` 建沙箱副本（`rsync -a --exclude=.venv --exclude=.git --exclude=__pycache__` · **MUST NOT 动主工作树**）⇒ 把沙箱 `src/freegraph/contracts/_checkpoint_tuple.py` 改为只读 `@property` 版（裁定 19 形态 · 以 research **D-31** 正对照验证过的版本为准）⇒ 沙箱内跑 `.venv/bin/python -m pytest -q --tb=no tests/contracts/ tests/persistence/` ⇒ 把**实际变红**的断言逐条登记到「增量基线与红点」相关表（带 `文件:行号` + **变红原因**）⇒ 与 **RED-19…RED-21** 对照：plan 轮（2026-12-21）已实测确认**唯一红点 = RED-19**（946 passed / 1 failed / 2 skipped · **无计划外变红**）；**新增项 MUST 追加为 RED-22+** · **未变红项 MUST 说明原因**；记录绿基线计数（子集 **947 passed / 2 skipped** · 全量 **4072 passed / 22 skipped** · acceptance **67 条 PASS**）；沙箱改动 **MUST NOT 入库** ⇒ 宪法 v1.11.0 · RED-19 · plan P23

**Checkpoint**: 红点清单经实测确认；T129 MUST 在 Phase 20 之前完成。

---

## Phase 20: L1 镜像只读化（plan **P24** · IR-9 · typing-only · 运行期零变化）

**Purpose**: 本增量**唯一 `src/` 改动** —— 镜像成员声明形态修复（裁定 19）。**与 T133① 同批硬约束**（K-15）。

- [x] T130 在 `src/freegraph/contracts/_checkpoint_tuple.py` 把三成员（`snapshot` / `pending_writes` / `scheduler`）由可变变量声明改为**只读 `@property`** 声明：形态以 research **D-31** 正对照（mypy 0 错）验证过的版本为准（`@property` + `def <成员>(self) -> <原类型>: ...` · 字段名 / 返回类型 / 语义**逐字不变** · 逐成员 docstring 保留）；**同批订正模块 docstring** —— 撤回「**结构化地满足**本镜像」断言（现行 `:24-25`），记录根因（可变成员 vs frozen dataclass 只读属性 · mypy `expected settable variable, got read-only attribute` · 2026-12-21 负对照 6 错实证 · mypy 2.5.0 / 1.20.2 一致）与新声明形态；**MUST NOT** 改动：本模块维持**无 `__all__`**（`contracts.__all__` 27 不变）· 维持**非 `runtime_checkable`** · imports 维持 L1→L1（G25 · `from .types import StateSnapshot` 不动）；改后跑 `.venv/bin/python -m pytest -q --tb=no tests/contracts/ tests/persistence/` 确认**唯一预期红点 = RED-19**（T133① 同批消除）⇒ FR-121 / FR-122 · SC-113 · spec R-14 · IR-9 · research D-31

**Checkpoint**: 镜像静态兼容经正对照实证（沙箱夹具命令 `MYPYPATH=<沙箱src> mypy --strict --follow-imports=silent --cache-dir=$(mktemp -d) <夹具>` ⇒ Success）；pytest 子集唯一红点为 RED-19。

---

## Phase 21: 静态夹具与测试侧修复（plan **P25 + P26 + P27** · RED-19 / RED-20 消解）

**Purpose**: 测试侧修复 —— ① `shape_mirror` 获取方式（RED-19）② `external_impl.py` 22 错（RED-20 前置）③ 新夹具 ④ `test_protocols.py` 三点合并。**与 T134 同批硬约束**（K-15）。

- [x] T131 [P] 在 `tests/contracts/fixtures/external_impl.py` 修复 `mypy --strict` 下**全部 7 类 22 错**（research **D-37** 全量清单 · 2026-12-21 实测）：① `:133-144` Checkpointer async 十法缺注解 ⇒ 按协议签名补全（`no-untyped-def` ×10）；② `:219-229` Store async 六法缺注解 ⇒ 同（×6）；③ `:46` `get_tuple` 实现返回 `dict | None` 与注解 `CheckpointTupleShape | None` 不符 ⇒ 实现改为符合 Shape 的小载体（模块级 frozen dataclass · 恰三属性）；④ `:51` `list` 实现返回 `list[str]` 与 `Iterator[CheckpointTupleShape]` 不符 ⇒ 同③口径；⑤ `:58` `put` 注解 `-> RunConfig` 而 `return None` ⇒ 实现返回 `RunConfig`；⑥ `:79` / `:84` 未定义属性 `self._runs` / `self._threads` ⇒ `__init__` 补全定义；⑦ `:92` `get_next_version` 注解 `-> int` 而 `return str(next_version)` ⇒ 改 `return next_version`；**MUST NOT** `# type: ignore` 消错 · **MUST NOT** 把注解放宽为 `Any`（违 SC-110 收紧方向 · 宪法 v1.14.0）；修后判据命令 0 错：`MYPYPATH=src .venv/bin/python -m mypy --strict --follow-imports=silent --cache-dir="$(mktemp -d)" tests/contracts/fixtures/external_impl.py` ⇒ FR-124① · spec R-17 · RED-20 · research D-37

- [x] T132 [P] 新增 `tests/persistence/fixtures/type_conformance.py` 与 `tests/persistence/fixtures/__init__.py`（沿 `tests/contracts/fixtures/` 先例 · 两文件均 **MUST 带署名头** · 宪法原则 X 范围含 `tests/`）：**真实载体 / 真实 saver 的静态可赋值性夹具**（mypy 判定对象 · 无 `test_` 前缀 ⇒ pytest 不收集 · 运行期不执行）—— 覆盖面（FR-123②）：① `MemorySaver()` / `SqliteSaver` / `AsyncSqliteSaver` → `Checkpointer`（**函数传参式** `def _accepts(saver: Checkpointer) -> None: ...` · 避免构造差异）；② `saver.with_allowlist([])` 返回值 → `Checkpointer`（**链式**判据）；③ `CheckpointTuple` → `CheckpointTupleShape`（赋值 + `get_tuple` 返回消费点 `.snapshot` / `.pending_writes` / `.scheduler` 可读）；import **只允许静态可见**（`from freegraph.contracts import Checkpointer, RunConfig` · `from freegraph.contracts._checkpoint_tuple import CheckpointTupleShape` · `from freegraph.persistence import AsyncSqliteSaver, CheckpointTuple, MemorySaver, SqliteSaver`）；**MUST NOT 落 `tests/contracts/**`**（G2 内部 import 档扫描面 · `tests/contracts/test_architecture.py:330` · research D-33）；内容以沙箱已验证原型 `/tmp/opencode/b14f1-plan/fixture_ok.py` 为蓝本（D-31 正对照 0 错）⇒ FR-122 / FR-123 · SC-113 · spec R-18 · research D-33

- [x] T133 在 `tests/contracts/test_protocols.py` 完成**三点合并修复**（⚠️ 三点同写一个文件 ⇒ **MUST 单任务内完成** · 依赖 T130 / T131 / T132）：① `::test_shape_mirror_matches_l4_carrier_fields`（`:701-720` · **RED-19**）—— `CheckpointTupleShape.__annotations__` 的字段获取改为 **`vars()` property 识别**：`mirror_fields = {name for name, val in vars(CheckpointTupleShape).items() if isinstance(val, property)}`，断言 `mirror_fields == carrier_fields == {"snapshot", "pending_writes", "scheduler"}` **逐字保留**（强度不弱于原断言 · 宪法 v1.14.0 · research D-35 · 与 `_protocol_methods` 的 `vars()` 兜底路径同构）；② `::test_mypy_strict_accepts_the_fixture`（`TestStaticTypeCheck` · `:451-485` · **RED-20**）—— mypy 调用加 `--follow-imports=silent` + **独立 `--cache-dir`**（指向 `tempfile.mkdtemp()` · 缓存串扰已实证：research D-34 / K-17）+ **CI 可用性断言**（`CI` / `GITHUB_ACTIONS` 环境变量置位时：mypy 缺失 ⇒ **失败**而非 skip；非 CI 未装 mypy ⇒ 维持 skip · research D-36）；③ 新增**真实载体静态可赋值用例**（`TestStaticTypeCheck` 内）：子进程跑 `MYPYPATH=src <python> -m mypy --strict --follow-imports=silent --cache-dir=<tempdir> tests/persistence/fixtures/type_conformance.py` ⇒ returncode == 0（skip / 可用性纪律与②同款）；断言覆盖面 = 三 saver → `Checkpointer` · `CheckpointTuple` → `CheckpointTupleShape` · allowlist 链 · 消费点（SC-113）⇒ FR-121 / FR-122 / FR-123 / FR-124 · SC-113 / SC-114 / SC-115 · spec R-16 · RED-19 / RED-20 · research D-34 / D-35 / D-36

**Checkpoint**: T130 落地后 `tests/contracts/` + `tests/persistence/` 全绿（RED-19 消解）；两夹具判据命令均 0 错（RED-20 消解）；**T131 / T132 不同文件可并行**，T133 依赖三者。

---

## Phase 22: dev 组启用（plan **P28** · IR-10 · 启用开关 · 与 Phase 21 同批硬约束）

- [x] T134 在 `pyproject.toml` 的 `[dependency-groups] dev` 增加 `"mypy>=1.20"` + 纪律注释（沿既有 dev 组注释风格）：不是 extra ⇒ 不进 `Requires-Dist` ⇒ 基础安装闭包仍为空集（宪法 G3 / v1.7.0）；不进发行包 ⇒ 发行纯度门禁（`harness/scripts/check_dist_purity.py`）不受影响；版本下界依据 = research **D-32**（1.20.2 / 2.5.0 判定行为一致 · **大版本变化 MUST 重核实判据**）；**MUST NOT** 动 `[project].dependencies`（`dependencies = []` 不变）· **MUST NOT** 动 `[project.optional-dependencies]`（`[otlp]` 仍是唯一具名例外）；⚠️ **MUST 与 T131 / T133 同批落地**（K-15 · CI 既有 `uv pip install --group dev`（`.github/workflows/ci.yml:88`）⇒ 先装 mypy 而夹具未修 ⇒ 永久红）⇒ FR-123① / FR-124 · SC-115 · spec R-15 · IR-10

**Checkpoint**: `uv pip install --group dev` 后 `test_mypy_strict_accepts_the_fixture` 与新用例**真跑且通过**（非 skip）；SC-115 可达；`Requires-Dist` 仍为空。

---

## Phase 23: 文档与承接同批（plan **P29** · 承接义务 ①②③）

**Purpose**: spec 的 **R-19…R-21** 回溯义务落地。

- [x] T135 [P] 在 `COMPAT.md` 的 Checkpointer 协议行（`:129`）补注记：「形状镜像 `CheckpointTupleShape` 成员为**只读 `@property`** 声明（2026-12-21 类型契约 patch · 运行期语义不变 · `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` **静态满足** `Checkpointer`）」；⚠️ **MUST NOT 动** `Store` 机读行的逐字 baseline 断言（`tests/contracts/test_b24f1_compat.py:139-173` · IR-1 同款教训）；该行机读段无逐字 baseline 断言 ⇒ 可改（R-1 同口径）⇒ spec R-19

- [x] T136 [P] 下游三 spec **知情登记**（spec R-20 · 循 R-12 模式 · **MUST NOT 新开 spec**）：① `specs/b15f1-sqlite-saver-state-history/spec.md` —— `:1415` 附近 `CheckpointTupleShape` 引用处加知情注记（`SqliteSaver` 十三法签名 / 序列化边界**不变** · 静态兼容结论**转绿**）；② `specs/b30f1-async/spec.md` —— async 面静态回归知情（`aget_tuple` / `alist` 用同一镜像 · 预期签名**零改动** · async 静态兼容转绿）；③ `specs/b2f1-contracts-protocols/spec.md` —— 协议面原始 owner 知情（`Checkpointer` 十三法签名**零改动** · 仅镜像成员声明形态变化）⇒ spec R-20

- [x] T137 同批同步 `harness/verification/B14F1/acceptance.py` + `manual-verification.md`（**RED-21** · 承接义务 ②）：① `acceptance.py` 新增静态门禁断言 —— 跑两条夹具判据命令（T132 新夹具 + `external_impl.py`）断言 returncode == 0 + 「CI 环境下 mypy 可导入」断言（`CI` / `GITHUB_ACTIONS` 置位时缺失 ⇒ 断言失败）；保持退出码 0/1/2 三态；只 import freegraph + 标准库；② `manual-verification.md` 追加「2026-12-21 增量」段（环境 / 步骤 / **真实** mypy 实测输出 / 结论 / 遗留问题 · 五段齐全 · 禁止代签）；⚠️ 守卫断言 MUST 安排在**记录写就之后**（宪法 v1.13.0 · MUST NOT 造成永久红 CI）；③ 贴 acceptance 新计数与全量对比（vs 基线 **4072 passed / 22 skipped**）⇒ spec R-21 · RED-21 · SC-115

**Checkpoint**: 承接义务三条全部落地；**T135 / T136 / T137 不同文件 ⇒ 可并行**（T137 内部 acceptance → manual 同源串行 · T118→T119 同款）。

---

## Phase 24: 增量 Polish & 审计 & 发布承接（plan **P30 + P31**）

- [x] T138 跑定向 + 全量回归并对比基线：① `.venv/bin/python -m pytest -q --tb=no tests/contracts/ tests/persistence/` ⇒ **≥ 947 passed**（2026-12-21 干净基线 947 passed / 2 skipped）；② 全量 `.venv/bin/python -m pytest -q --tb=no` ⇒ **≥ 4072 passed / 22 skipped**（**skip 数不得增加** —— dev 组环境下 mypy 用例由 skip 转**真跑通过**属预期变化）；③ 确认 **RED-19 / RED-20 已消解**；④ **红点复核**：出现计划外红点 ⇒ 追加 **RED-22+** 并按「拆分而不删 + 判据只可更严」处置（宪法 v1.11.0 · P23 复核闭环）⇒ FR-124 · SC-113 / SC-114

- [x] T139 跑 `quickstart.md` **§22** 全项（判据命令 ×2 · pytest 封装用例期望表 · 回归期望表）+ **负对照**（沙箱内把镜像改回可变声明 ⇒ 夹具命令 MUST 报 **6 errors** · research D-31 证据 · **MUST NOT 在主工作树做负对照** · 用后即弃）⇒ SC-113 · SC-115

- [x] T140 做增量审计四件套（证据写回本文件「增量追溯表（2026-12-21）」与 `harness/verification/B14F1/manual-verification.md`）：① **追溯审计** —— 解析本节 **13** 条任务行（T129…T141 · 编号连续无跳号）的行尾 `⇒ FR/SC` 标注，机械核对 **FR-121…FR-124** 与 **SC-113…SC-115** 全覆盖（未覆盖 == 0 · 表外增量 FR/SC == 0）；② **零扩张审计** —— `contracts.__all__` / `persistence.__all__` **零改动**（实测现值 **52 / 9** · 原「27 / 10 符号」为历史数值 / 笔误 · 订正登记见 spec **SC-114** · 证据 = 两个 `__init__.py` 的 `git diff` == 0 行）· `dependencies = []` · `Requires-Dist` 仍空 · 零新增门禁编号 · G2 / G3 / G21 / G25 判绿 · `Checkpointer` 十三法签名差异 == **0** · `src/freegraph/persistence/**` 改动行数 == **0**；③ **行数登记** —— 填「增量行数预算（2026-12-21）」表实测（预算 ≈ **280** · 超支如实登记 · **MUST NOT** 削减 FR/SC · D-30 / R-7 同款纪律）；④ **「替换不弱于原断言」逐条核对**（K-19）—— T133① 断言逐字比对 · T131 无 `# type: ignore` / 无 `Any` 放宽（AST 扫描 `external_impl.py`）⇒ SC-114 · 宪法 v1.14.0

- [x] T141 执行 **patch 发布承接**（spec **R-24** · plan **P31** · analyze 补登 · 发起者决策 A · **前置 = T138–T140 全绿** · MUST NOT 早于本增量验收完成）：① `pyproject.toml` 的 `version` 与 `src/freegraph/__init__.py` 的 `__version__` 由 `0.0.6` → **`0.0.7`**（**两处 MUST 一致** · 立项书 §6.2.1 发版动作清单同款纪律）；② git tag `v0.0.7`；③ 发布流水线确认产物构建成功（`.github/workflows/publish.yml` · `release: published` 触发 · 发行产物纯度门禁强制执行）；④ **通知 freechain**（R-23 的生效触发点：freechain 提升依赖下限并移除 `cast("Checkpointer", ...)` 2 处 —— freechain 侧动作**在本仓库之外** · MUST NOT 代改）。⚠️ ②③④ 若执行者无 GitHub 权限 ⇒ 移交发起者执行并在 `manual-verification.md` 登记；⚠️ 立项书 §6.2.1 D13（「v1 只发两版 · 中间不发」）与 0.0.5 / 0.0.6 实发事实脱节 ⇒ **待另行治理轮事实订正**（本增量不改立项书）⇒ spec R-24 / R-23 · plan P31
  > ✅ **完成登记（2026-12-21 · 发起者授权执行者代跑）**：① 版本号 `0.0.6` → `0.0.7`（**两处一致** · 随本增量同一 commit）✅；② git tag **`v0.0.7`** + push（`origin/main` 与 tag 同批推送）✅；③ 发布流水线 = **发起者执行**（GitHub 创建 Release · 选 tag `v0.0.7` 触发 `publish.yml` · 其「Verify release version」步骤会断言 pyproject 与 `__init__` 两处一致 · 手动触发时可填 `expected_version=0.0.7` 防呆）；④ 通知 freechain = **待承接**（提升依赖下限 + 移除 `cast("Checkpointer", ...)` 2 处 · R-23 · 外部仓库）。**RED-22 消解** = 本 commit 合入 main + origin/main 更新 ⇒ push 后 `test_d05` 自动转绿（发布后复验）。

**Checkpoint**: 判据级追溯 + 零扩张证据 + 行数登记 + 断言强度核对全部完成（2026-12-21 实现轮：T129–T140 ✅ · RED-22 登记 · 行数 +575 超支如实登记）；发布承接（T141）**已移交发起者**（⏸ 移交登记见上 · 前置 = commit 合入 + RED-22 消解）⇒ 本增量实现侧 Done。

---

## 增量追溯表（2026-12-21 · FR → 任务 · SC → 任务）

> ⚠️ 本表 MUST 由 **T140① 机械核对**（解析任务行尾 `⇒ FR/SC` 标注 → 反查）后确认与正文一致。

| 增量 FR | 任务 | 增量 SC | 任务 |
|---|---|---|---|
| FR-121 镜像只读声明 | T130 · T133 | SC-113 静态兼容 0 错 | T130 · T132 · T133 · T138 · T139 |
| FR-122 签名零改动 + 三 saver 静态满足 | T130 · T132 · T133 | SC-114 运行期零回归 + 冻结面不变 | T133 · T138 · T140 |
| FR-123 门禁四层落地 | T132 · T133 · T134 | SC-115 CI 真跑 + 可用性断言 | T133 · T134 · T137 · T139 |
| FR-124 同批修复义务 | T131 · T133 · T134 · T138 | —— | —— |

**无 FR / SC 标注的任务**（纯登记 / 文档类 · 挂 spec 的 R-n 或宪法条款）：
T129（宪法 v1.11.0 沙箱实测 · RED-19）· T135（spec R-19）· T136（spec R-20）·
T141（spec R-24 / R-23 · plan P31 · 发布承接）
（T137 行尾挂 `SC-115` · T140 行尾挂 `SC-114` ⇒ 不属本名单）

### 增量红点登记（2026-12-21 · 实现轮 T138④ 复核 · 宪法 v1.11.0）

> T129 沙箱预核（实施前）确认唯一红点 = RED-19 · 无计划外红点；**实现批次落地后**
> 全量回归复核**发现 1 个计划外红点** ⇒ 按 T138④ 纪律追加登记为 **RED-22**。

| # | 测试 / 工件 | 变红原因 | 处置 |
|---|---|---|---|
| **RED-22** | `tests/differential/test_b25f1_final_surface.py::test_d05_src_freegraph_zero_diff_vs_baseline` | 该断言要求 `git diff --exit-code origin/main -- src/freegraph` == 0（B25F1 冻结的**发布基线守卫**）；T130 正当修改 `src/freegraph/contracts/_checkpoint_tuple.py`（**未提交的工作树态**）⇒ diff 非零必红（实施前基线 4072 passed / 0 failed 中该用例为绿 · 已核实红点归因唯一） | **MUST NOT 改断言**（B25F1 冻结面 · 弱化需追认程序且不在本增量 R 义务范围）；**消解条件 = 本增量 commit 合入 main 并更新 origin/main ⇒ diff 归零 ⇒ 自动转绿**；定性为「**过程态红**」（与上游缺席 / 平台档 skip 同类 · 非设计缺陷）；证据登记于 `harness/verification/B14F1/manual-verification.md` 增量段 |

---

## 增量 Dependencies & Execution Order（2026-12-21）

### Phase 依赖

```
Phase 19 (T129 沙箱红点预核 · 逻辑前置)
   ↓
Phase 20 (T130 镜像只读化 · 唯一 src/ 改动)
   ↓
Phase 21 (T131 [P] + T132 [P] → T133 三点合并 · 同批硬约束)
   ↓
Phase 22 (T134 dev 组启用 · 启用开关 · 与 Phase 21 同批 · K-15)
   ↓
Phase 23 (T135 [P] ; T136 [P] ; T137 · 高并行)
   ↓
Phase 24 (T138 → T139 → T140 → T141 · 审计 + 发布承接 · T141 前置 = 全绿)
```

### 关键串行约束（**MUST NOT 并行**）

| 组 | 原因 |
|---|---|
| T130 → T133① | 断言对象是 property 化后的镜像（RED-19 须两者同批落地才消解） |
| T131 / T132 → T133②③ | 新用例要跑那两个文件（夹具未修 / 缺失 ⇒ 用例红） |
| T133 三点合一 | 同写 `tests/contracts/test_protocols.py` ⇒ MUST 单任务内完成（T095→T096 / T113→T114 同款教训） |
| Phase 21 → T134 | dev 组安装是**启用开关**：夹具未修 ⇒ 永久红 CI（K-15 · MUST NOT 写永久红 CI） |
| T137 内部 acceptance → manual | 验收脚本与人工记录同源（T118→T119 同款） |
| T138 → T139 → T140 | 审计以最终态为准 |
| T140 → T141 | 发布承接（R-24）的前置 = 审计全绿（发布 MUST NOT 早于验收） |

### 可并行组（**不同文件**）

- **Phase 21**：T131（`tests/contracts/fixtures/external_impl.py`）与 T132（`tests/persistence/fixtures/` 新文件）互不重叠 ⇒ 可并行
- **Phase 23**：T135（`COMPAT.md`）/ T136（下游三 spec）/ T137（`harness/verification/B14F1/`）三组不同文件 ⇒ 高度可并行
- T130（`src/`）与 T131 / T132（`tests/`）不同文件 ⇒ **编写**可并行，但**落地与验收 MUST 同批**（K-15）

### 增量 MVP（最小可验收集）

```
T129               （沙箱红点预核 · 逻辑前置）
T130 + T133①       （镜像只读化 + shape_mirror 同批修 · RED-19 消解）
T131 + T132 + T133 （夹具修复 + 新夹具 + 用例加固 · RED-20 消解）
T134               （dev 组启用 · 门禁生效）
T138               （全量回归 vs 基线）
```
⇒ 达成 **SC-113**（静态兼容 0 错）+ **SC-115**（门禁不恒 skip）+ **SC-114**（运行期零回归）
⇒ 下游 freechain 可移除 `cast("Checkpointer", ...)`（R-23 承接 · **patch 发布后**）。

T135…T137（文档承接）MUST 与实现**同批**（兼容矩阵与代码状态一致 · T116 同款纪律）；
T139 / T140（quickstart + 审计）可延后但 MUST NOT 越过本增量交付；
**T141（发布承接 · R-24）在 T138–T140 全绿后执行**（MUST NOT 早于验收 · 发起者决策 A）。

---

## 增量行数预算（2026-12-21 · CheckpointTupleShape 只读属性类型兼容修正）

| 项 | plan Complexity Tracking 预估 | 实施期实测 |
|---|---|---|
| 实现 | ≈ **90**（镜像 ~15 + docstring ~10 + pyproject ~5 + COMPAT / 下游 spec 注记 ~60） | **+28**（镜像净 +23 含高密度 docstring · pyproject +5 · COMPAT 净 0 · `git diff --numstat` 口径） |
| 测试 | ≈ **120**（`external_impl.py` 修复 ~70 + 新夹具 ~70 + `test_protocols.py` 三点 ~60 + acceptance 断言 ~30 · 净增口径） | **+409**（`external_impl.py` 净 +189 · 新夹具 +85 · `test_protocols.py` 净 +77 · acceptance +58） |
| 文档 | ≈ **70**（COMPAT + 三 spec 知情 + acceptance / manual 段） | **+138**（下游三 spec +23 · manual 增量段 +115） |
| **合计** | **≈ 280** | **+575（超支 ≈ +295 · 如实登记 · 未削减任何 FR / SC · 判据零放宽）** |

> **超支来源（如实 · D-30 / R-7 同款纪律 · 2026-12-21）**：① `external_impl.py` ——
> 16 个 async 方法全量注解 + docstring（契约注解纪律的高密度）+ 模块级 helper 3 个
> （`_FixtureTuple` / `_empty_snapshot` / `_empty_history`）+ **修复过程中新发现的 4 错**
> （`no-any-return` ×3 + `alist` 协程/async-generator 形态不兼容 ×1 · D-37 清单未预料）；
> ② `test_protocols.py` —— `_require_mypy` / `_run_strict_mypy` helper + CI 可用性断言 +
> 新用例 + 详注；③ manual 增量段（五段 + RED-22 + 审计证据 + 移交登记）。
> **MUST NOT** 以削减 FR / SC 压行数 ⇒ 判据全部保留。

> D-30 / R-7 同款纪律：实施期**实测**后如实登记；**MUST NOT** 通过削减 FR / SC 来压行数。
> 本增量是**在同一批文件上增补**（仅新增 `tests/persistence/fixtures/` 一个子目录）⇒ 与既有账目分开计。

---

## 增量 Notes（2026-12-21 · 覆盖上方 Notes 的对应条）

- **唯一权威**：`spec.md` 的 **2026-12-21 增量节** + 本文件增量节；上方 T001–T128
  **已交付**，**MUST NOT 回改**。
- **本增量不新增用户故事**：US1–US6 的运行期语义**零变化**（类型契约 patch · N-1）⇒
  任务按 plan 的 **P23…P31** 依赖序分组（见「增量 FR ⇄ 既有 US 映射」追溯）。
- **IR-8 / RED-17 已闭合**：2026-12-07 的「待定」项由本增量定案（research **D-38** ·
  IR-11）⇒ 后续轮次 MUST NOT 再将其当开放项流转。
- **同批硬约束是红线**：T130+T133① 同批 · T131+T132+T133+T134 同批（**K-15** ·
  MUST NOT 写永久红 CI）；MUST NOT 拆多个 commit 留永久红中间态。
- **不造假**：MUST NOT 用 `# type: ignore` / 放宽 `Any` / 过期 mypy 缓存制造「门禁绿」
  假象（**K-17 / K-19** · D-37）；用例的独立 `--cache-dir` 是判据的一部分（D-34 ·
  缓存串扰已实证：负对照曾假报 Success）。
- **不超承诺**：门禁判定域 = 夹具本体（`--follow-imports=silent`），MUST NOT 宣传为
  「全仓库 mypy 绿」（N-2 · K-16）。
- **不越界**：不改 `Checkpointer` 签名（FR-122）· 不改 L4 载体 · 不动 `sqlite.py` /
  `aio.py` · 不做 freechain 侧改动（R-23 · 外部仓库承接）· 不改版本号（N-1）·
  不做全仓库 mypy 化（N-2）。
- **版本纪律**：mypy 下界 `>=1.20`（D-32 · 1.20.2 / 2.5.0 行为一致已实证）·
  mypy **大版本变化** MUST 重核实判据（FR-035 上游换版重核同款纪律）。
