---

description: "Task list for B15F1 · SqliteSaver + get_state / get_state_history"
---

# Tasks: B15F1 · `SqliteSaver` + `get_state` / `get_state_history`

**Input**: Design documents from `/specs/b15f1-sqlite-saver-state-history/`

**Prerequisites**: [plan.md](./plan.md) · [spec.md](./spec.md) · [research.md](./research.md) ·
[data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

**Tests**: **包含**。spec 的 FR-026 / FR-027 / FR-028 / FR-029 与宪法原则 VI「判据级可追溯」要求
每条 SC 有可判定测试；每个用户故事先写失败测试，再实现，再跑定向回归；差分 D-01…D-21 落
`tests/differential/`。

**Organization**: 按 `spec.md` 的 **6** 个用户故事分组；US1–US3 为 P1，US4–US5 为 P2，US6 为 P3。
Setup / Foundational / Polish 为跨切面，不带故事标签。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行（**不同文件** / 无未完成依赖）
- **[Story]**: `US1`…`US6` —— 仅**用户故事阶段**的任务带
- 每条任务 MUST 带**精确文件路径**；行尾用 `⇒ FR-xxx · SC-xxx` 标注追溯（纯登记项可标 `⇒ R-x`）
- ⚠️ 同一文件的多项修改 MUST 串行；测试文件之间可并行

## 路径约定

- L4（新增 / 修改）：`src/freegraph/persistence/{__init__.py,_json.py,sqlite.py}` · `_types.py` / `memory.py` 零改动
- L3（修改）：`src/freegraph/_stategraph.py`
- L2（新增 / 修改）：`src/freegraph/runtime/{_state_read.py,_stream_checkpoint.py,_stream.py,superstep.py}`
- L1（只改 2 处注解）：`src/freegraph/contracts/protocols.py`
- 测试：`tests/persistence/` · `tests/facade/` · `tests/runtime/` · `tests/contracts/` · `tests/differential/`
- 验收：`harness/verification/B15F1/`
- 文档：`README.md` · `THIRD_PARTY_NOTICES` · 上游承接状态：`specs/b2f1-contracts-protocols/{spec.md,data-model.md,contracts/public-api.md}` · `specs/b8f2-stream-modes/{spec,plan,tasks}.md` 与 `contracts/{stream-contract,upstream-parity}.md` · `specs/b14f1-checkpointer-memory-saver/{spec,plan}.md` · `specs/b7f3-invoke-full-state/spec.md` 与 `contracts/invoke-contract.md`

---

## 基线 / 预登记红点（实施前先读）

**基线**（2026-11-22 实跑）：`.venv/bin/python -m pytest -q --tb=no` ⇒ **2191 passed, 8 skipped**。

| # | 预登记红点 | 处置任务 |
|---|---|---|
| **RED-1** | `tests/facade/test_compiled_graph.py::test_each_unready_method_raises_not_implemented_naming_owner`（`get_state` / `get_state_history` 已实现） | T017 |
| **RED-2** | `tests/runtime/test_conditional_edge_surface.py::test_the_unimplemented_protocol_methods_still_name_their_owner` | T017 |
| **RED-3** | `tests/facade/test_facade.py::test_compile_returns_a_product_but_capability_methods_are_not_implemented` | T017 |
| **RED-4** | `tests/contracts/test_b14f1_contracts.py` 的 `persistence.__all__` / 门面否定断言 | T018 |
| **KEEP-1** | `tests/facade/test_stream_modes.py::test_checkpoints_and_messages_are_empty`（无 saver 仍 0 条） | T046 |
| **KEEP-2** | `tests/contracts/test_protocols.py::test_get_state_returns_none_when_not_found`（返回注解不变） | T019 |
| **KEEP-3** | `tests/differential/parity_probe.py` 的能力面列表（仅检查存在性） | T061 |
| **KEEP-4** | `tests/runtime/test_interrupt_checkpoint.py::test_the_runtime_never_imports_a_saver_implementation`（只扫描 `runtime/**`） | T018 |

> **纪律**：RED-1…RED-4 MUST 按「**拆分而不删** + 判据只可更严」处置；
> KEEP-1…KEEP-4 MUST 保持绿；其余测试 MUST 保持绿；**MUST NOT** 写永久红的 CI。

---

<!-- TRACE_TABLES_START -->

## 追溯表（FR → 任务）

> 由任务行尾 `⇒ FR/SC` **机械生成**；与正文逐项一致。

| FR | 任务 |
|---|---|
| FR-001 | T002 / T003 / T013 / T020 |
| FR-002 | T019 / T061 / T064 |
| FR-003 | T008 / T024 / T025 |
| FR-004 | T008 / T024 / T025 |
| FR-005 | T002 / T007 / T021 |
| FR-006 | T011 / T020 |
| FR-007 | T009 / T010 |
| FR-008 | T010 |
| FR-009 | T009 / T011 |
| FR-010 | T013 / T020 / T039 / T040 / T041 |
| FR-011 | T008 / T042 / T043 / T044 / T045 |
| FR-012 | T010 / T022 / T044 |
| FR-013 | T004 / T016 / T027 / T031 / T033 |
| FR-014 | T016 / T027 |
| FR-015 | T015 / T027 / T028 / T031 / T033 |
| FR-016 | T034 / T036 / T038 |
| FR-017 | T012 / T034 / T035 / T036 / T038 |
| FR-018 | T016 / T029 / T068 / T031 / T033 |
| FR-019 | T030 / T033 |
| FR-020 | T029 |
| FR-021 | T016 / T027 |
| FR-022 | T004 / T046 / T047 / T048 / T049 / T050 / T051 |
| FR-023 | T019 / T032 / T037 / T069 |
| FR-024 | T026 / T061 |
| FR-025 | T014 / T018 / T056 |
| FR-026 | T003 / T006 / T052 / T053 / T054 / T055 / T063 |
| FR-027 | T042 / T043 / T045 |
| FR-028 | T023 / T027 |
| FR-029 | T001 / T058 / T059 / T066 / T067 |
| FR-030 | T007 / T009 / T021 |
| FR-031 | T012 / T020 / T022 / T035 / T038 |
| FR-032 | T011 / T012 |
| FR-033 | T008 / T024 / T025 |
| FR-034 | T008 / T020 |
| FR-035 | T009 / T020 |
| FR-036 | T019 / T032 / T037 / T064 / T069 |
| FR-037 | T016 / T029 / T068 / T033 |

## 追溯表（SC → 任务）

> 由任务行尾 `⇒ FR/SC` **机械生成**；与正文逐项一致。

| SC | 任务 |
|---|---|
| SC-001 | T034 / T036 / T038 |
| SC-002 | T027 / T031 / T033 |
| SC-003 | T023 / T025 / T026 / T027 / T060 |
| SC-004 | T042 / T043 / T044 / T045 |
| SC-005 | T019 / T020 / T061 / T064 |
| SC-006 | T013 / T020 / T040 |
| SC-007 | T007 / T010 / T011 / T020 / T021 |
| SC-008 | T016 / T029 / T068 / T031 / T033 |
| SC-009 | T030 / T033 |
| SC-010 | T029 |
| SC-011 | T027 |
| SC-012 | T013 / T039 / T040 / T041 |
| SC-013 | T022 / T044 |
| SC-014 | T046 / T047 / T048 / T049 / T050 / T051 / T060 |
| SC-015 | T020 / T027 |
| SC-016 | T012 / T035 / T038 |
| SC-017 | T020 |
| SC-018 | T006 / T052 / T053 / T054 / T055 / T063 |
| SC-019 | T023 / T026 / T060 |
| SC-020 | T001 / T058 / T059 / T060 / T066 / T067 |
| SC-021 | T014 / T018 / T056 |
| SC-022 | T008 / T024 / T025 |
| SC-023 | T019 / T032 / T037 / T064 / T069 |
| SC-024 | T009 / T020 |
| SC-025 | T015 / T028 / T031 / T033 |
| SC-026 | T012 / T022 / T035 / T038 |
| SC-027 | T016 / T029 / T068 / T033 |

> **反向追溯**：每条任务行尾的 `⇒ FR/SC` 即「任务 → spec」的映射；上两表为「spec → 任务」。

<!-- TRACE_TABLES_END -->

---

## Phase 1: Setup（共享基础设施）

**Purpose**: 基线 / 骨架 / 人工记录 / 差分骨架 / 归属登记

- [x] T001 跑既有测试套件 `.venv/bin/python -m pytest -q --tb=no`，把 **2191 passed / 8 skipped** 写入 `harness/verification/B15F1/manual-verification.md` 的「环境」段（先建最小五段式骨架）；**并按宪法 v1.11.0 实测复核冻结断言**：在临时副本按本 feature 落地形态（`get_state` / `get_state_history` 不再抛 `NotImplementedError`）改动源码 ⇒ 跑既有套件 ⇒ 实测采集变红断言，逐条核对 plan 的 RED-1…RED-4 是否完整（缺失 ⇒ 补登记，带 `文件:行号` + 变红原因）⇒ FR-029 · SC-020 · R-1 / R-2
- [x] T002 创建 `src/freegraph/persistence/_json.py` / `src/freegraph/persistence/sqlite.py` 两个**骨架文件**（署名头逐字 + 模块 docstring 为首个语句；`__all__` 先留空）⇒ FR-001 / FR-005
- [x] T003 [P] 创建测试骨架：`tests/persistence/test_sqlite_saver.py` · `test_sqlite_saver_json.py` · `test_sqlite_saver_failures.py` · `test_b15f1_cross_process.py` · `test_sqlite_saver_concurrency.py` · `tests/facade/test_b15f1_state_read.py` · `tests/runtime/test_b15f1_stream_checkpoints.py` · `tests/runtime/test_b15f1_manual_record_guard.py` · `tests/contracts/test_b15f1_contracts.py` ⇒ FR-001 / FR-026
- [x] T004 创建 `src/freegraph/runtime/_state_read.py`（**L2 私有**，与 `superstep.py` 同条目）与 `src/freegraph/runtime/_stream_checkpoint.py`（L2 私有）骨架（署名头 + 模块 docstring + 空函数签名）⇒ FR-013 / FR-022
- [x] T005 在 `THIRD_PARTY_NOTICES` §1 增加上游 SQLite 同步 saver 的 **MIT 改编**草稿行（项目 / 来源 / `MIT` / 改编 / 修改说明 / 原始版权声明）⇒ R-11
- [x] T006 [P] 创建 `tests/differential/test_b15f1_state_parity.py` 骨架：通用 `pytest.importorskip("langgraph")`；**SQLite 专属场景必须单独 `pytest.importorskip("langgraph.checkpoint.sqlite")`**（当前该子包未安装，必须 skip 而非 collection 失败）；D-01…D-21 占位 ⇒ FR-026 · SC-018

**Checkpoint**: 骨架与基线就绪，可进入 Foundational。

---

## Phase 2: Foundational（阻塞性前置 · 所有故事共享）

**Purpose**: L4 JSON / `SqliteSaver` 核心 / L2 pending 合并 / L3 组装助手 / 冻结测试预修。
**⚠️ CRITICAL**: 未完成本 Phase 前，任何用户故事都不能开工。

### L4 · JSON / SqliteSaver 核心

- [x] T007 [P] 在 `src/freegraph/persistence/_json.py` 实现 JSON 编解码：`values` / `metadata` / `writes` / `Interrupt` / `PregelTask`；`next` / `tasks` / `interrupts` / `path` 读回重建 tuple / 对象；**pending `__interrupt__` 值 channel-aware 投影为 `{"value","id"}` 并读回 `Interrupt`**；不可序列化 ⇒ `TypeError`；`PregelTask.error` / `state` 必须 `None` ⇒ FR-005 / FR-030 · SC-007
- [x] T008 [P] 在 `src/freegraph/persistence/sqlite.py` 实现 `SqliteSaver.__init__(conn, *, on_checkpoint=None)` / `from_conn_string(...)`（`closing` + `check_same_thread=False`）/ `setup()`（WAL + `checkpoints` / `writes` 表）/ `cursor()`（每实例 `threading.Lock`；异常 rollback、成功 commit；首次操作建表）；支持 `:memory:`；不提供 `serde` / 额外 `close()` ⇒ FR-003 / FR-004 / FR-011 / FR-033 / FR-034 · SC-022
- [x] T009 在 `src/freegraph/persistence/sqlite.py` 实现 `put(config, *, values, metadata) -> RunConfig`：`Mapping` 校验；JSON 编码；`MAX(checkpoint_id)+1` 每线程 32 位 id；`parent_checkpoint_id`；`created_at` UTC ISO-8601；8 字段快照；返回新 `RunConfig`；成功 `put` 后锁外 `on_checkpoint`（异常吞掉）⇒ FR-007 / FR-009 / FR-030 / FR-035 · SC-024
- [x] T010 在 `src/freegraph/persistence/sqlite.py` 实现 `put_writes(config, *, writes, task_id, task_path="")`：目标 `configurable["checkpoint_id"]`（缺 key ⇒ `KeyError`；不存在 ⇒ `ValueError`）；**`__interrupt__` 值按 `Interrupt→{value,id}` 编码，其余通道按纯 JSON**；去重键 `(task_id, WRITES_IDX_MAP.get(channel, idx))`（`WRITES_IDX_MAP` 为上游名；freegraph 复用私有 `_WRITES_IDX_MAP`）；普通通道 `INSERT OR IGNORE`、保留通道 `INSERT OR REPLACE`（逐写判定）；事务失败零残留 ⇒ FR-007 / FR-008 / FR-012 · SC-007 · 裁定 5 / 6
- [x] T011 在 `src/freegraph/persistence/sqlite.py` 实现 `get_tuple(config) -> CheckpointTuple | None`：按 id / 最新；读 `writes` 按 `(task_path, task_id, idx)` 升序；`snapshot` 8 字段；`.scheduler` 副本；返回独立副本 ⇒ FR-006 / FR-009 / FR-032 · SC-007
- [x] T012 在 `src/freegraph/persistence/sqlite.py` 实现 `list(config=None, *, filter=None, before=None, limit=None)`：`config=None` 线程按首次写入（`MIN(rowid)`）+ 同线程 id 降序；`filter` 上游 key 校验 + `json_extract`；`filter` 非 `Mapping` ⇒ `TypeError`；`before` 排除 `id >= before_id`；`limit <= 0` ⇒ 空；全局 limit；返回迭代器 ⇒ FR-017 / FR-031 / FR-032 · SC-016 / SC-026
- [x] T013 在 `src/freegraph/persistence/sqlite.py` 实现 `delete_thread(thread_id)`（幂等；非 `str` ⇒ `TypeError`；不影响其它线程）/ `delete_for_runs` / `copy_thread`（v1 `NotImplementedError`）/ `get_next_version`（`int+1`，非 `int` / `bool` ⇒ `TypeError`）⇒ FR-010 / FR-001 · SC-006 / SC-012
- [x] T014 在 `src/freegraph/persistence/__init__.py` 导出 `SqliteSaver`（`__all__` 只增；`freegraph.graph` 不转出）；更新模块 docstring 为“四个公开符号”⇒ FR-025 · SC-021

### L2 / L3 共享助手

- [x] T015 [P] 在 `src/freegraph/runtime/superstep.py` 新增 `merge_pending_writes(spec, values, pending_writes) -> dict`：`_restore_channels` → 按 `.pending_writes` 顺序收集非保留通道 → `_reject_unknown_keys` → `Channel.update` → `_sparse_state`；只读副本；不推进版本；不写存储；未知 key ⇒ `InvalidUpdateError` ⇒ FR-015 · SC-025
- [x] T016 在 `src/freegraph/runtime/_state_read.py`（L2 私有）实现：`resolve_read_config(config)`（`resolve_config` + `thread_id` / 非空 `checkpoint_ns` 校验；`None` ⇒ 缺 `thread_id` ⇒ `ValueError`）、`require_saver(checkpointer)`（`ValueError("No checkpointer set")`）、`assemble_tasks(next_nodes, scheduler, pending_writes)`（**上游 next-tasks**：`next` + `.scheduler["fanout"]` + pending `__interrupt__`；**两类来源 id 域不同、互斥**：`next` 来源（含 `节点名:TaskId`）的 `id` = 运行时 `task_key`（权威）、interrupts 按 `task_key` 附着；`fanout` 账本来源的 `id` = 本地 `index`（非 `task_key`）、`interrupts` 恒 `()`；**MUST NOT** 跨源按 `id` 去重 / 相等合并；标准 / fan-out 的 id/name/path 按裁定 13；**不读取 `snapshot.tasks`**）、`assemble_interrupts(tasks, snapshot_interrupts)`（任务顺序展平 / snapshot 回退）、`assemble_snapshot(..., *, apply_values: bool)`（`apply_values=True` ⇒ 无 id 合并 pending；`False` ⇒ 带 id / 历史不合并；tasks / interrupts 始终按 next-tasks 投影）⇒ FR-013 / FR-014 / FR-018 / FR-021 / FR-037 · SC-008 / SC-027

### 冻结测试预修 + 契约 / 单测

- [x] T017 拆分 `tests/facade/test_compiled_graph.py::test_each_unready_method_raises_not_implemented_naming_owner`、`tests/runtime/test_conditional_edge_surface.py::test_the_unimplemented_protocol_methods_still_name_their_owner`、`tests/facade/test_facade.py::test_compile_returns_a_product_but_capability_methods_are_not_implemented`：保留 `update_state` → B16F1；`get_state` / `get_state_history` 改为正面断言（无 saver ⇒ `ValueError`；有 saver ⇒ `StateSnapshot`）。⚠️ 预修后**暂红**，由 T031 / T036 收口 ⇒ R-1
- [x] T018 更新 `tests/contracts/test_b14f1_contracts.py`：`persistence.__all__` 加 `SqliteSaver`；门面同时断言无 `SqliteSaver`；保留 `MemorySaver` / `InMemorySaver` / `CheckpointTuple` 逐字；保持 `tests/runtime/test_interrupt_checkpoint.py` 的 `runtime/**` 扫描通过 ⇒ R-2 / FR-025 · SC-021
- [x] T019 [P] 在 `tests/contracts/test_b15f1_contracts.py` 写契约 / 门禁用例：导出面、门面否定、L4 不 import L2/L3/L5（同层内部 `._types` / `._json` 允许）、零 env / 零出站、`get_state` 返回注解仍含 `None`；**L1 `config` 注解放宽与 SC-023 的判定断言见 T069（在 T032 / T037 之后运行，避免 Foundational 红）** ⇒ FR-002 / FR-023 / FR-036 · SC-005 / SC-023
- [x] T020 [P] 在 `tests/persistence/test_sqlite_saver.py` 写核心单测：`isinstance(..., Checkpointer)`、8 方法、`put` / `get_tuple` / `list` / `delete_thread` / `get_next_version`、id 单调 / 父链、`.pending_writes` 排序、返回副本、`list(None)` 线程序、`filter` / `before` / `limit`、`.scheduler` 的 JSON 往返、`conn_string` 原样传给 `sqlite3.connect`（`~` / `$VAR` 不展开）⇒ FR-001 / FR-006 / FR-010 / FR-031 / FR-034 / FR-035 · SC-005 / SC-006 / SC-007 / SC-015 / SC-017 / SC-024
- [x] T021 [P] 在 `tests/persistence/test_sqlite_saver_json.py` 写 JSON 往返用例：`values` tuple→list（X-05）、`next` / `tasks` / `interrupts` / `path` 重建、`Interrupt` / `PregelTask` 对象、**pending `__interrupt__` 值 round-trip 为 `Interrupt`/元组（channel-aware）**、`PregelTask.error` / `state` 非 None ⇒ `TypeError`、不可序列化 ⇒ `TypeError` + 零写入 ⇒ FR-005 / FR-030 · SC-007
- [x] T022 [P] 在 `tests/persistence/test_sqlite_saver_failures.py` 写失败 / 原子性用例：磁盘满 / 权限 / 损坏 / `database is locked` 原样传播、单次 `put` / `put_writes` 失败零残留、`from_conn_string` 退出后 `sqlite3.ProgrammingError`、`filter` 非法 key `ValueError` ⇒ FR-012 / FR-031 · SC-013 / SC-026

**Checkpoint**: L4 核心 + L2/L3 助手 + 冻结测试预修就绪；用户故事可开工。

---

## Phase 3: User Story 1 - 进程重启后状态还在（Priority: P1）🎯 MVP

**Goal**: `from_conn_string(path)` 写入后，新实例 / 新进程用同一路径能取回旧快照（8 字段一致）。

**Independent Test**: `with SqliteSaver.from_conn_string(path) as saver:` 跑 `a → b`；退出后用同一
`path` 新建 saver，`get_tuple(...).snapshot` 的 8 字段与写入时一致；子进程同样可读。

### Tests for User Story 1（MUST 先写 · MUST 先失败）

- [x] T023 [P] [US1] 在 `tests/persistence/test_b15f1_cross_process.py` 写跨实例 / 跨进程用例：`from_conn_string(path)` 写入 → 新实例 / 新 Python 子进程读取；`get_tuple().snapshot` 的 `values` / `next` / `config` / `metadata` / `tasks` / `interrupts` 逐字段一致；子进程退出码 0 ⇒ FR-028 · SC-003 / SC-019
- [x] T024 [US1] 在 `tests/persistence/test_sqlite_saver.py` 写生命周期用例：`:memory:` 可用、`from_conn_string` 打开 / 创建 DB、首次操作 `setup()`（WAL + 两表）、`from_conn_string` 退出后调用 `sqlite3.ProgrammingError`、`SqliteSaver(conn)` 不关闭调用方连接 ⇒ FR-003 / FR-004 / FR-033 · SC-022

### Implementation for User Story 1

- [x] T025 [US1] 在 `src/freegraph/persistence/sqlite.py` 收口 `from_conn_string` / `setup()` / 事务提交与关闭：确保只在首次操作建表、WAL 生效、异常回滚、正常退出提交并关闭；父路径 / 权限错误原样传播 ⇒ FR-003 / FR-004 / FR-033 · SC-003 / SC-022
- [x] T026 [US1] 跑 US1 定向回归：`.venv/bin/python -m pytest tests/persistence/test_b15f1_cross_process.py tests/persistence/test_sqlite_saver.py -q -k "cross_process or lifecycle or memory or from_conn"`；确认无 saver / 无 `thread_id` 时执行语义不变 ⇒ FR-024 · SC-003 / SC-019

**Checkpoint**: US1 独立可测（重启后取回 / 生命周期 / 跨进程）。

---

## Phase 4: User Story 2 - 看当前状态（Priority: P1）

**Goal**: `get_state(config)` 返回 8 字段 `StateSnapshot`；无 id 合并 pending；有 id 不合并；
`tasks` 按上游 **next-tasks**（`next` + `.scheduler["fanout"]` + pending `__interrupt__`）重建；
`interrupts` 按任务顺序展平；静态挂起合法。

**Independent Test**: 挂 `SqliteSaver` 跑图后 `get_state({"thread_id": "t"})` 返回 8 字段；
动态中断时 `interrupts` 与 `invoke` 的 `__interrupt__` 逐项一致；`tasks` 含审批节点名。

### Tests for User Story 2（MUST 先写 · MUST 先失败）

- [x] T027 [US2] 在 `tests/facade/test_b15f1_state_read.py` 写 `get_state` 字段 / config 用例：8 字段、`config.configurable["checkpoint_id"]` 非空、`config.context is None`、`RunConfig` / `Mapping` / `None` 双形态、裸 `str` / 数字 ⇒ `TypeError`、缺 `thread_id` / 非空 `checkpoint_ns` / 无 saver ⇒ `ValueError`；**并补一条跨进程 `get_state`（新 Python 子进程读同一 DB；依赖 T031）** ⇒ FR-013 / FR-014 / FR-015 / FR-021 / FR-028 · SC-002 / SC-003 / SC-011 / SC-015
- [x] T028 [US2] 在 `tests/facade/test_b15f1_state_read.py` 写 pending values 合并用例：无 `checkpoint_id` ⇒ C6 合并；`checkpoint_id=None` / 空串 ⇒ 视为未指定并合并；带非空 id ⇒ 不合并；`get_state_history` ⇒ 不合并；合并只改副本、存储零变化；保留通道不进入 `values` ⇒ FR-015 · SC-025
- [x] T029 [US2] 在 `tests/facade/test_b15f1_state_read.py` 写 `tasks` / `interrupts` 用例：**next-tasks 语义**（收敛快照 `tasks==()`；`next` 非空 ⇒ 每个目标一个 `PregelTask`；标准任务 `id=name=节点名`、`path=(节点名,)`；fan-out `id=f"{node}:{TaskId}"`、`path=(node,TaskId)`）；pending 中断按 `task_id` 附着；`interrupts` 与 `flatten(task.interrupts)` 同序；`Interrupt` 字段数 == 2；**确认不使用 `snapshot.tasks`** ⇒ FR-018 / FR-020 / FR-037 · SC-008 / SC-010 / SC-027
- [x] T068 [US2] 在 `tests/facade/test_b15f1_state_read.py` 补 **next-tasks 全场景**用例：普通 `next` / 收敛 / 静态挂起 / fan-out（调度账本与挂起现场两类来源）/ 真异常 + 中断同现 五类；断言 fan-out 任务来自 `.scheduler["fanout"]`（`id`=本地 `index`、`interrupts==()`）或 `next` 的 `节点名:TaskId` 项（`id`=运行时 `task_key`、interrupts 按 `task_key` 附着）、**两源 id 域不同且不跨源去重**、**新增「标准任务与 fan-out 同轮」用例**（令 `index != 全局 task_id`，断言不误合并）、真异常时不会混入上一轮完成态任务、fan-out 轮不比较 `next` ⇒ FR-018 / FR-037 · SC-008 / SC-027
- [x] T030 [US2] 在 `tests/facade/test_b15f1_state_read.py` 写静态挂起用例：`interrupts == ()`、`suspension_kind` / `static_ack` 原样、`next` 可为空、`tasks` 为 next-tasks 投影且 `interrupts==()`（**不是** `snapshot.tasks`；不伪造审批任务）⇒ FR-019 · SC-009

### Implementation for User Story 2

- [x] T031 [US2] 在 `src/freegraph/_stategraph.py` 实现 `CompiledGraph.get_state(config)`：先 `cfg = runtime._state_read.resolve_read_config(config)`（L3→L2 合法方向；`None` ⇒ 缺 `thread_id` ⇒ `ValueError`），再调用 `require_saver` / `get_tuple` / `assemble_snapshot`（`apply_values = not cfg.configurable.get("checkpoint_id")`；`None` / 空串视为未指定）；无快照 ⇒ `None`；`tasks` 由 `assemble_tasks(next, scheduler, pending)` 重建；类型注解 `RunConfig | Mapping | None` ⇒ FR-013 / FR-015 / FR-018 · SC-002 / SC-008 / SC-025
- [x] T032 [US2] 在 `src/freegraph/contracts/protocols.py` 放宽 `get_state` 的 `config` 注解为 `RunConfig | Mapping[str, Any] | None`（R-3；返回类别不变）；同步 `_stategraph.py` 的方法注解 ⇒ FR-023 / FR-036 · SC-023
- [x] T033 [US2] 跑 US2 定向回归：`.venv/bin/python -m pytest tests/facade/test_b15f1_state_read.py -q -k "get_state or pending or interrupt or static"`；确认 B12F1 D-7 / B13F1 D-6 / B10F1 F-3 断言通过 ⇒ FR-013 / FR-015 / FR-018 / FR-019 / FR-037 · SC-002 / SC-008 / SC-009 / SC-025 / SC-027

**Checkpoint**: US2 独立可测（当前状态 / pending / tasks / interrupts / 静态挂起）。

---

## Phase 5: User Story 3 - 枚举历史快照做时间旅行（Priority: P1）

**Goal**: `get_state_history(config)` 按 `checkpoint_id` 倒序返回全部快照；数量 == `put` 次数；
`filter` / `before` / `limit` 与 `SqliteSaver.list` 一致。

**Independent Test**: `list(compiled.get_state_history({"thread_id": "t"}))` 长度 == `put` 次数；
首元素最新、末元素初始；同 id 的元素与 `get_state(id)` 逐字段相等。

### Tests for User Story 3（MUST 先写 · MUST 先失败）

- [x] T034 [US3] 在 `tests/facade/test_b15f1_state_read.py` 写历史数量 / 顺序用例：长度 == `put` 次数；`checkpoint_id` 严格递减；首元素最新、末元素初始；`get_state(id)` 与历史同 id 逐字段相等（含 `tasks` / `interrupts`）⇒ FR-016 / FR-017 · SC-001
- [x] T035 [US3] 在 `tests/facade/test_b15f1_state_read.py` 写历史过滤用例：`filter` / `before` / `limit` 与 `SqliteSaver.list` 逐条一致；`limit <= 0` ⇒ 空；未知线程 ⇒ 空；未知 id ⇒ `None` / 空；`filter` 非 `Mapping` / `before` 非 `RunConfig` / `Mapping` / `None` / `limit` 非 `int` / `None` ⇒ `TypeError`；`SqliteSaver` 的 `filter` 的 `None` / `bool` / `dict` / `list` 值编码与上游一致、非法 key ⇒ `ValueError`；`MemorySaver` 保持 B14F1 顶层精确匹配（不校验 key；**不改 `MemorySaver`**）；`SqliteSaver` 的 dotted key 与 `MemorySaver` 的差异有断言 ⇒ FR-017 / FR-031 · SC-016 / SC-026

### Implementation for User Story 3

- [x] T036 [US3] 在 `src/freegraph/_stategraph.py` 实现 `CompiledGraph.get_state_history(config, *, filter=None, before=None, limit=None) -> Iterator[StateSnapshot]`：校验类型 → `list(checkpointer.list(...))` 急切消费 → 对每项 `assemble_snapshot(apply_values=False)` → `iter(...)` ⇒ FR-016 / FR-017 · SC-001
- [x] T037 [US3] 在 `src/freegraph/contracts/protocols.py` 放宽 `get_state_history` 的 `config` 注解为 `RunConfig | Mapping[str, Any] | None`（R-3；返回类别不变；**L1 方法签名参数个数不变**，`filter` / `before` / `limit` 只是 `_stategraph` 实现体的 keyword-only 扩展）；同步 `_stategraph.py` 的方法注解 ⇒ FR-023 / FR-036 · SC-023
- [x] T038 [US3] 跑 US3 定向回归：`.venv/bin/python -m pytest tests/facade/test_b15f1_state_read.py -q -k "history"`；确认与 `saver.list` 同参数逐条一致 ⇒ FR-016 / FR-017 / FR-031 · SC-001 / SC-016 / SC-026

**Checkpoint**: US3 独立可测（历史枚举 / 倒序 / 过滤）。

---

## Phase 6: User Story 4 - 删除会话数据（Priority: P2）

**Goal**: `delete_thread` 清空该会话快照 + pending writes；幂等；其它线程不变；重建从 id 1 开始。

**Independent Test**: 两个线程各有快照；`delete_thread("t-1")` 后 `get_tuple == None`、
历史为空；`t-2` 逐项不变；重复删除不抛；同 id 重建 id 从 1 开始。

### Tests for User Story 4（MUST 先写 · MUST 先失败）

- [x] T039 [US4] 在 `tests/persistence/test_sqlite_saver.py` 写 `delete_thread` 用例：删除后 `get_tuple == None`、`list` 空、`pending_writes` 无残留；另一线程逐项不变；重复删除不抛；重建 id 从 1 开始；非 `str` ⇒ `TypeError` ⇒ FR-010 · SC-012

### Implementation for User Story 4

- [x] T040 [US4] 在 `src/freegraph/persistence/sqlite.py` 复核 `delete_thread` / `delete_for_runs` / `copy_thread`：删除两表行、幂等、不影响其它线程；两方法 v1 `NotImplementedError`；**MUST NOT** 回改 `MemorySaver` ⇒ FR-010 · SC-006 / SC-012
- [x] T041 [US4] 跑 US4 定向回归：`.venv/bin/python -m pytest tests/persistence/test_sqlite_saver.py -q -k "delete"` ⇒ FR-010 · SC-012

**Checkpoint**: US4 独立可测（删除 / 幂等 / 隔离 / 重建）。

---

## Phase 7: User Story 5 - 并发写不互相破坏（Priority: P2）

**Goal**: 同一 `SqliteSaver` 实例 8 线程并发 `put` / `get_tuple` 无异常 / 无串扰 / id 唯一单调；
Windows CI 通过；跨实例只要求不损坏。

**Independent Test**: 同实例 8 线程各写若干快照与 pending writes；结束后每个线程快照数 /
pending writes 正确；无 `database is locked` 泄漏；测试不带 `linux_only`。

### Tests for User Story 5（MUST 先写 · MUST 先失败）

- [x] T042 [P] [US5] 在 `tests/persistence/test_sqlite_saver_concurrency.py` 写同实例多线程用例：8 线程并发 `put` / `get_tuple`；无异常、无数据串扰、checkpoint id 唯一单调；无 `database is locked` 泄漏；不加 `linux_only` ⇒ FR-011 / FR-027 · SC-004
- [x] T043 [US5] 在 `tests/persistence/test_sqlite_saver_concurrency.py` 写跨实例用例：两个 `from_conn_string` 实例写不同线程；结束后数据完整、无半事务；跨进程只断言不损坏 ⇒ FR-011 / FR-027 · SC-004

### Implementation for User Story 5

- [x] T044 [US5] 在 `src/freegraph/persistence/sqlite.py` 复核并收口并发：单连接 + 每实例 `threading.Lock` + `check_same_thread=False` + WAL；`setup()` / `cursor()` / 读写 / `on_checkpoint` 均在锁内 / 锁外按契约；`put` 的 `MAX+1` 在事务内；**不额外重试**（`database is locked` 原样传播）；异常 rollback ⇒ FR-011 / FR-012 · SC-004 / SC-013
- [x] T045 [US5] 跑 US5 定向回归：`.venv/bin/python -m pytest tests/persistence/test_sqlite_saver_concurrency.py -q`；确认 Windows 分支由现有 `windows-2025` CI 覆盖；记录跨进程边界 ⇒ FR-011 / FR-027 · SC-004

**Checkpoint**: US5 独立可测（并发 / Windows / 不损坏）。

---

## Phase 8: User Story 6 - `checkpoints` 流式事件（Priority: P3）

**Goal**: `stream(..., stream_mode="checkpoints")` 在挂 saver + `thread_id` 时，本次运行每次成功
`put` 产出 1 条四键事件，`payload` = `StateSnapshot`；无 saver / 无 `thread_id` ⇒ 0 条；
其它六档行为不变；不恢复历史。

**Independent Test**: 挂 `SqliteSaver` / `MemorySaver` 跑 `a → b` 并消费 `checkpoints`；
事件数 == `put` 次数；每条 `payload` 是 `StateSnapshot`；无 saver / 无 `thread_id` ⇒ 0 条。

### Tests for User Story 6（MUST 先写 · MUST 先失败）

- [x] T046 [US6] 在 `tests/runtime/test_b15f1_stream_checkpoints.py` 写事件用例：有 saver + `thread_id` ⇒ 事件数 == 本次 `put` 次数；四键完整；`payload` 是 `StateSnapshot`（**同形 = 8 字段；`values` 为存储快照值；`tasks` / `interrupts` 为 next-tasks 投影，与 `get_state()` 对该 id 一致**）；无 saver / 无 `thread_id` ⇒ 0 条；其它六档（values / updates / tasks / debug / messages / custom）序列不变；**只有 `checkpoints` mode 写 saver** ⇒ FR-022 · SC-014
- [x] T047 [US6] 在 `tests/runtime/test_b15f1_stream_checkpoints.py` 写历史 / 顺序用例：线程已有历史时只含本次新增快照；事件按创建顺序（旧 → 新）；初始快照事件（无历史时）在首轮之前；不伪造历史事件 ⇒ FR-022 · SC-014

### Implementation for User Story 6

- [x] T048 [US6] 在 `src/freegraph/runtime/_stream_checkpoint.py` 实现 `StreamCheckpointWriter`：`prepare()`（`get_tuple` 判历史；无历史 ⇒ `put_initial`）、`after_result()`（`put_step`）、`on_interrupt()`（`_suspend` + `_write_suspend`）、`on_error(collector)`（`put_error_interrupts`）、`snapshot_of()`（`get_tuple(written)` + **next-tasks 组装**返回 `StateSnapshot`；不可读 ⇒ 明确异常）。**spec H-7 / FR-022 已允许** `get_tuple(written)` 等价读回与私有 writer 复用 B14F1 写盘助手 ⇒ FR-022 · SC-014
- [x] T049 [US6] 在 `src/freegraph/runtime/_stream.py` 给 `StreamSession` 增可选 `checkpointer` / `persist_checkpoints` / `run_table` 暴露；在 `__enter__` 初始化 writer；在 `__exit__` 重置错误中断收集器；**不**改变其它 mode / 静态断点 / `Command` 边界 ⇒ FR-022 · SC-014
- [x] T050 [US6] 在 `src/freegraph/_stategraph.py` 接线：`CompiledGraph.stream` 把 `self.checkpointer` 传给 `_stream_events`；`_stream_events` 在 `"checkpoints" in modes` 时调用 `prepare` / `after_result` / `on_interrupt` / `on_error(collector)` 并产出 `checkpoints` 事件；其它 mode 走原路径；**不恢复历史**；**spec H-7 / FR-022 已允许私有 writer** ⇒ FR-022 · SC-014
- [x] T051 [US6] 跑 US6 定向回归：`.venv/bin/python -m pytest tests/runtime/test_b15f1_stream_checkpoints.py tests/facade/test_stream_modes.py -q`；确认无伪造事件、无回归 ⇒ FR-022 · SC-014

**Checkpoint**: US6 独立可测（流式 checkpoint 事件 / 其它档不变）。

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: 差分 D-01…D-21、文档 / 上游规格、人工验收、全量回归、行数与审计

- [x] T052 在 `tests/differential/test_b15f1_state_parity.py` 落 **D-01…D-05**（`get_state` 最新 / 按 id / 历史数量 / 顺序 / 过滤；**比较投影只含 `values` / `next`（非 fan-out）/ `tasks`（next-tasks）/ `interrupts`，排除 `metadata` / `created_at` / `config`**；上游缺席 `SKIP (source-aligned)`）⇒ FR-026 · SC-018
- [x] T053 在 `tests/differential/test_b15f1_state_parity.py` 落 **D-06…D-10**（动态中断 / 真异常 + 中断 / `context` / 无 checkpointer / 缺 `thread_id`）⇒ FR-026 · SC-018
- [x] T054 在 `tests/differential/test_b15f1_state_parity.py` 落 **D-11…D-15**（`checkpoints` 事件 / `delete_thread` / 双后端 / 跨实例 / 并发）⇒ FR-026 · SC-018
- [x] T055 在 `tests/differential/test_b15f1_state_parity.py` 落 **D-16…D-21**（不可序列化 / pending 合并 / 带 id / `from_conn_string` / filter key / **next-tasks 重建：普通 / 收敛 / 静态 / fan-out（含账本来源与 next 来源、以及标准任务与 fan-out 同轮的混合轮）/ 真异常**）⇒ FR-026 · SC-018

> ⚠️ **D-19 / 直接使用上游 `SqliteSaver` 的场景** MUST 额外 `pytest.importorskip("langgraph.checkpoint.sqlite")`；
> D-01…D-18 的 state 读取对照可用已安装的 `MemorySaver`，不因 SQLite 子包缺席而 fail。
- [x] T056 更新 `README.md` 的 `CompiledGraph` / `Checkpointer` 行：写明 `get_state` / `get_state_history`（**上游 next-tasks 语义**）已由 B15F1 交付、`SqliteSaver` 已可用；**不新增**兼容矩阵行（B24F1 定稿）⇒ FR-025 · SC-021 / 文档纪律
- [x] T057 更新上游规格的下游承接状态：`specs/b2f1-contracts-protocols/spec.md`（2 处 `config` 注解拆分而不删）、`specs/b8f2-stream-modes/spec.md`（`checkpoints` 档有 saver 时由 B15F1 产出；**其「`StreamSession` 忽略 `checkpointer`」冻结条款（原 028 号 FR）的 carve-out 已在 spec 层登记为「承接中」**：非 `checkpoints` 六档仍忽略 `checkpointer`，`checkpoints` 档由本 feature 的 `StreamCheckpointWriter` 写盘；**补充：`stream(tasks)` 仍为「每完成一条」，与 `StateSnapshot.tasks` 的 next-tasks 语义分界**）、`specs/b14f1-checkpointer-memory-saver/spec.md`（关闭 D-02；**H-8 同款 carve-out 已在 spec 层登记为「承接中」；新增 `tasks` 语义 carve-out：存储的「本轮完成态」不再是读取权威，`get_state` / `get_state_history` / `stream(checkpoints)` 由 B15F1 读取层重建 next-tasks**）。**当前上游规格已登记为「B15F1 承接中（计划交付）」**（另含 `specs/b8f2-stream-modes/{plan,tasks}.md` 与 `contracts/{stream-contract,upstream-parity}.md`、`specs/b14f1-checkpointer-memory-saver/plan.md`、`specs/b7f3-invoke-full-state/spec.md` 与 `contracts/invoke-contract.md` 中的同款标记）；本任务在 B15F1 实现合入后把它们统一置为「✅ 已交付」，并复核措辞与实现一致（**MUST NOT** 提前把「承接中」写成「已交付」）⇒ R-3 / R-4 / R-13
- [x] T058 完成 `harness/verification/B15F1/manual-verification.md`：环境 / 步骤 / 实际输出 / 结论 / 遗留问题；贴跨实例 / 跨进程取回、历史枚举、中断 tasks / interrupts、并发实测的非空输出；**写入本 feature 唯一一次追认文字**（L1 `config` 注解放宽 R-3 + B14F1 `tasks` 语义回溯 R-13，同一次）；**并完成质量门禁 5 合规**：跑 **fake 轮 + 真实模型轮**，记录模型端点 / 调用次数 / 零出站归因；不得伪造 / 代签 ⇒ FR-029 · SC-020 · R-3 / R-13
- [x] T059 [Blocked by T058 / T067] 完成 / 补充 `tests/runtime/test_b15f1_manual_record_guard.py`（T003 已建骨架）：断言 `harness/verification/B15F1/manual-verification.md` 存在、五段齐全、含非空实测输出、**含 fake 轮 + 真实模型轮证据（模型端点 / 调用次数 / 零出站归因）**、**含唯一一次追认文字（R-3 / R-13）**；并断言 `harness/features/B25F1_双跑验收与迁移说明.md` 含「下游承接（B15F1）」且为**复验**口径；**必须在 T058 / T067 之后运行** ⇒ FR-029 · SC-020
- [x] T060 跑 `quickstart.md` 的 12 组验证命令（§1–§12 的 pytest / 差分入口）；把不适用项显式记入人工验证的「遗留问题」⇒ SC-003 / SC-014 / SC-019 / SC-020
- [x] T069 [P] 在 `tests/contracts/test_b15f1_contracts.py` 增加 **SC-023 判定用例**（在 T032 / T037 之后运行）：断言 `CompiledGraph.get_state` / `get_state_history` 的 `config` 注解均为 `RunConfig | Mapping[str, Any] | None`（用 `typing.get_type_hints` 精确比对）、`freegraph.contracts` 未新增 `Exception` / `BaseException` 子类（对比快照）、门禁编号集合仍为 G1–G30（无新增）；断言失败时点名具体差异 ⇒ FR-023 / FR-036 · SC-023
- [x] T061 跑全量回归 + Linux 门禁套件：`.venv/bin/python -m pytest -q --tb=no`（**隐式覆盖** G3 / G7 / G16 / G18 / G19 等既有契约 / 门禁用例）；并运行 `gate_G21` / **`gate_G22`（隔离环境依赖闭包 + `sys.modules` 无 langchain 家族）** / `G23` / `G24` / `G25` / `G26` / **`G27` 零出站独立入口** / `G30`；确认除上游缺席 / 平台 skip 外全绿；记录最终 passed / skipped 与每条门禁退出码；G22 若本地无法起隔离 venv ⇒ 由 CI 运行并在 manual-verification 记录（**MUST NOT** 静默跳过）⇒ FR-002 / FR-024 · SC-005
- [x] T062 在 `specs/b15f1-sqlite-saver-state-history/tasks.md` 的「行数预算」表填入实施期实测（实现 / 测试 / 合计）；若超 1,240 行 ⇒ 按 plan **R-9** 如实登记，**MUST NOT** 削减 FR / SC ⇒ R-9
- [x] T063 做最终追溯审计（`specs/b15f1-sqlite-saver-state-history/tasks.md`）：**37 FR / 27 SC** 全部至少挂 1 条任务；从任务行尾 `⇒ FR/SC` 机械核对「表中有、正文无」与「正文有、表中无」均为 0；核对 FR / SC 编号连续、无跳号；核对 P-01…P-25 上游断言带版本 + `路径:行号`；核对 `tasks` 全部为 next-tasks 语义、无残留 `snapshot.tasks` 权威表述 ⇒ FR-026 · SC-018
- [x] T064 做最终零扩张审计（`src/freegraph/contracts/protocols.py` / `src/freegraph/persistence/` / `src/freegraph/graph.py`）：L1 符号面只 2 处注解；`Span` / `StateSnapshot` / `RunConfig` / `Interrupt` / `PregelTask` 字段面零改动；`runtime.__all__` / `superstep.__all__` / 门面符号面零改动；零新增第三方依赖 / 零 env / 零出站；零新增门禁编号；G25 对 `persistence` 判绿 ⇒ FR-002 / FR-036 · SC-005 / SC-023
- [x] T065 核对 `THIRD_PARTY_NOTICES` §1 的上游 SQLite MIT 改编行已落地；`README.md` / 来源路径 / 版权声明齐全；G8 / G30 判绿 ⇒ R-11
- [x] T066 收尾：清理临时脚本 / `__pycache__` 不入库；确认 `git status` 只含本 feature 的预期文件；把最终结论写入 `harness/verification/B15F1/manual-verification.md` 的「结论」段 ⇒ FR-029 · SC-020
- [x] T067 在 `harness/features/B25F1_双跑验收与迁移说明.md` 的「下游承接（B15F1）」中写明：B15F1 **自跑** fake + 真实模型轮；B25F1 对 `SqliteSaver` 持久化往返 / `get_state` / `get_state_history` / `checkpoints` 证据做**跨 feature 复验**（**不是替代**）；引用 plan 的「质量门禁 5 合规执行」；由 T059 守卫 ⇒ FR-029 · SC-020
- [x] T070 把 spec 的下游承接写入目标 feature 提示词初稿：`harness/features/B16F1_update_state与时间旅行.md` 增「下游承接（B15F1）」节（D-01 / D-02 / D-03：复用 checkpoint 顺位 id 与父链、同一组装口径、静态快照可作重放起点）；`harness/features/B24F1_打包分发与兼容矩阵.md` 增「下游承接（B15F1）」（D-04：兼容矩阵增 `SqliteSaver` / `get_state` / `get_state_history` 三行）；`harness/features/B20F2_Trace查询API与SQLite后端.md` 增「下游承接（B15F1）」（D-06：trace SQLite 与 checkpoint SQLite 两套存储不共用表/文件/连接）。**只接线 · 逐条最小改动 · 不新增门禁编号**；与 T057 / T067 同批 ⇒ R-14

---

## 行数预算（**约束** · 立项书 §5.2）

| 项 | 立项书 | 本 tasks 的计划拆分（基线） | 预计增量 | 实施期实测 |
|---|---|---|---|---|
| 实现 | 620 | L4 `sqlite.py` + `_json.py` ~260 · L2 helper / stream / `_state_read` ~120 · L3 `_stategraph` ~160 · 文档 / 验收 ~80 | next-tasks 读取层 + 回溯 ~80–160 | **~1,270**（新增 4 文件 1,114 行 + 既有文件改动 ~158 行） |
| 测试 | 620 | persistence ~220 · facade / runtime ~220 · contracts ~60 · differential ~120 | 含 fan-out / 真异常 / 混合轮 ~120–240 | **~1,070**（10 个新增测试文件） |
| **合计** | **1,240** | **基线 ~1,240** | **预计 +200~400** | **~2,340**（实测；按 plan R-9 / R-13 如实登记，未削减 FR / SC） |

> ⚠️ **2026-11-23 范围上调**：next-tasks 读取层重建（含 fan-out / 真异常同现）与 B14F1 回溯修订
> 预计 **+200~400 行**（实现 + 测试）；超支 MUST 按 plan **R-9 / R-13** 如实登记；
> **MUST NOT** 通过削减 FR / SC 来压行数。

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**：无依赖，可立即开始。
- **Phase 2 Foundational**：依赖 Setup；**阻塞所有用户故事**。
- **Phase 3 US1 / Phase 4 US2 / Phase 5 US3**：依赖 Foundational；均 P1，可按顺序做，也可并行（注意共享文件）。
- **Phase 6 US4**：依赖 Foundational（`delete_thread` 已实现）；独立可测。
- **Phase 7 US5**：依赖 Foundational（连接 / 锁 / WAL）；独立可测。
- **Phase 8 US6**：依赖 Foundational + US2/US3 的 `get_tuple` / snapshot 组装语义；独立可测。
- **Phase 9 Polish**：依赖 US1–US6 完成；差分可提前写骨架，最终断言依赖实现。

### User Story Dependencies

| Story | 依赖 | 说明 |
|---|---|---|
| **US1** | Foundational | 跨实例 / 跨进程持久化 |
| **US2** | Foundational | 当前状态 / pending / tasks / interrupts |
| **US3** | Foundational + US2 的 snapshot 组装 | 历史枚举；若 US2 未完成，可独立用 `runtime._state_read.assemble_snapshot` |
| **US4** | Foundational | 删除 / 幂等 / 隔离 |
| **US5** | Foundational | 并发 / Windows |
| **US6** | Foundational + US2/US3 | `checkpoints` 事件 / 快照读回 |

### Within Each User Story

- Tests MUST 先写、先失败，再实现。
- L4 数据载体 / 存储 → 读侧 / 写侧 → L3 组装 → 定向回归。
- 同一文件的多项修改 MUST 串行（`sqlite.py` / `_stategraph.py` / `runtime/_state_read.py`）。

---

## Parallel Opportunities

- **Setup**：T003 / T006 可并行；T001 / T002 / T004 / T005 因不同文件也可并行（注意 T002 / T004 是骨架）。
- **Foundational**：T007（`_json.py`）与 T008（`sqlite.py`）不同文件 ⇒ 可并行；T009–T013 同写 `sqlite.py` ⇒ **串行**。T015（`superstep.py`）可与 T007–T013 并行。T017 / T018 / T019 / T020 / T021 / T022 不同测试文件 ⇒ 可并行（T020 / T021 / T022 同属 `tests/persistence` 但不同文件）。
- **US1**：T023（跨进程）与 T024（生命周期）不同文件 ⇒ 可并行；T025 同写 `sqlite.py` ⇒ 与 T009–T013 串行。
- **US2 / US3**：T027–T030 / T068 同写 `tests/facade/test_b15f1_state_read.py` ⇒ **串行**；T031 / T036 同写 `_stategraph.py` ⇒ **串行**；T032 / T037 同写 `contracts/protocols.py` ⇒ **串行**。
- **US4 / US5**：T039 / T042 / T043 不同测试文件 ⇒ 可并行；T040 / T044 同写 `sqlite.py` ⇒ **串行**。
- **US6**：T046 / T047 同写 `tests/runtime/test_b15f1_stream_checkpoints.py` ⇒ **串行**；T048 / T049 / T050 分别改 `_stream_checkpoint.py` / `_stream.py` / `_stategraph.py` ⇒ 可并行，但 T050 依赖 T048/T049。
- **Polish**：T052–T055 同写差分文件 ⇒ **串行**；T056 / T057 / T058 / T059 / T065 不同文件 ⇒ 可并行（T059 依赖 T058）。

---

## Parallel Example: US1 + US2 + US3

```bash
# 测试骨架 / 不同文件可并行
Task: "T023 [US1] tests/persistence/test_b15f1_cross_process.py"
Task: "T027 [US2] tests/facade/test_b15f1_state_read.py"
Task: "T034 [US3] tests/facade/test_b15f1_state_read.py"  # 同一文件 ⇒ 串行执行

# 实现侧：_stategraph.py 的 get_state / get_state_history 串行
Task: "T031 [US2] src/freegraph/_stategraph.py get_state"
Task: "T036 [US3] src/freegraph/_stategraph.py get_state_history"
```

---

## Implementation Strategy

### MVP First（US1 + US2 + US3 · 三个 P1）

1. 完成 Phase 1 Setup + Phase 2 Foundational。
2. 完成 US1（跨实例 / 跨进程持久化）→ 验证 `get_tuple` 8 字段。
3. 完成 US2（`get_state` / pending / tasks / interrupts）→ 验证当前状态。
4. 完成 US3（历史枚举）→ 验证数量 / 倒序 / 过滤。
5. **STOP and VALIDATE**：US1–US3 独立测试通过 ⇒ MVP（磁盘持久化 + 状态读取 + 历史可枚举）。

### Incremental Delivery

1. Setup + Foundational → L4 核心 / 助手 / 冻结预修就绪。
2. US1 → 跨重启持久化。
3. US2 → 当前状态读取。
4. US3 → 历史枚举。
5. US4 → 删除会话。
6. US5 → 并发 / Windows。
7. US6 → `checkpoints` 流式事件。
8. Polish → 差分 / 文档 / 人工验收 / 全量回归。

### Parallel Team Strategy

1. 团队共同完成 Setup + Foundational。
2. Foundational 后：
   - A：US1 + US4（持久化 / 删除）
   - B：US2 + US3（状态读取 / 历史；共享 `_stategraph.py` ⇒ 串行或同一人）
   - C：US5 + US6（并发 / 流式；共享 `sqlite.py` / `_stream.py` ⇒ 串行或同一人）
3. US1–US3 完成后收口 Polish。

---

## Notes

- [P] tasks = 不同文件、无未完成依赖。
- [Story] label 仅用于用户故事阶段；Setup / Foundational / Polish 不带。
- 每个用户故事必须能独立测试；US1 用 `get_tuple().snapshot`，US2 用 `get_state`，避免故事间硬依赖。
- 测试 MUST 先失败再实现；同一文件的多项修改 MUST 串行。
- 不伪造：`get_state` / 历史只从真实 saver 读；`stream` 只对真实 `put` 发事件。
- 不越界：不实现 `update_state` / 时间旅行 / `Store` / Postgres / async / 子图 / 运行级删除 / 线程复制。
- 文档纪律：README 只做事实订正；兼容矩阵行由 B24F1 纳入。
- 人工记录 MUST 由执行者如实转录，禁止代签。

## Phase 10: Convergence（2026-11-26 · 上游对齐批次 P4 · 撤销误登记的 `X-07`）

> **触发**：复核 `COMPAT.md` 的 `SqliteSaver` 行（`COMPAT-check.md`（已删除） 的 **A4**）时发现两层问题：
> ① **编号错**——`json` 序列化差异应引 **X-05**，却引了 `context` 那条的 **X-07**；
> ② **X-07 本身是误登记**——它把「`context` 不持久化」登记为 **DIFF**，依据是
> 「上游 `RunnableConfig.configurable` **可携带**任意值」。但**「可携带」≠「持久化」**。
> **2026-11-26 实测 `langgraph 1.2.11`**（声明核实环境）：checkpoint 本体
> （`channel_values` / `channel_versions` / `id` / `ts` / `updated_channels` / `v` /
> `versions_seen`）、`checkpoint.metadata`（`parents` / `source` / `step`）、
> `snapshot.config.configurable`（`thread_id` / `checkpoint_ns` / `checkpoint_id`）
> **均无 `context`**；且**不传 `context` 的后续 invoke ⇒ 节点见 `None`** ⇒ **上游也不持久化**。
> ⇒ 「`context` 不持久化」= **SAME**，**不是偏离** ⇒ **撤销 X-07**（编号保留不复用 · 同 X-02 / X-06 先例）。

- [X] T071 改写 **P-18**：判词 `DIFF（X-07）` ⇒ **SAME**；上游栏补实测证据（三个位置均无 `context` +
  不传 context 的后续 invoke 见 `None`）· per 上游对照纪律（contradicts）
- [X] T072 改写 **D-08**：判词 `DIFF（X-07）` ⇒ **SAME**（差分断言**保留**——它现在断言的是
  「**两侧同款**」）· per D-08（contradicts）
- [X] T073 **撤销 X-07**（状态 → 「已撤销（2026-11-26 实测）」+ 撤销理由 + 编号不复用）；
  有效偏离计数 **6 → 5**（X-01 / X-03 / X-04 / X-05 / X-08）· per 偏离登记纪律（contradicts）
- [X] T074 `src/freegraph/persistence/sqlite.py` 模块 docstring 的「`context` 不持久化」
  补「**= 上游同款**（2026-11-26 实测）」· per FR（文档如实）（partial）
- [X] T075 差分测试**新增** `test_d08b_upstream_also_does_not_persist_context`：用上游
  `MemorySaver` + `context_schema` 实证「快照无 context / 不传 context 则节点见 `None`」
  ⇒ 把「SAME」变成**可判定**（`test_d08` 保留为 freegraph 侧不变量）· per SC（差分）（missing）
- [X] T076 在本文件 `## 执行记录` 追加本阶段记录 · per SC（partial）

---

## 执行记录 · Phase 10（2026-11-26 · 上游对齐批次 P4）

> **6 个任务全部完成**（T071–T076）。

| # | 落点 | 处置 |
|---|---|---|
| 1 | `spec.md` P-18 | 判词 **DIFF → SAME** + 上游实测证据 |
| 2 | `spec.md` D-08 | 判词 **DIFF → SAME**（断言保留，改为「两侧同款」） |
| 3 | `spec.md` X-07 | **撤销**（理由=实测 · 编号保留不复用）；有效偏离 **6 → 5** |
| 4 | `persistence/sqlite.py` | docstring 注明「`context` 不持久化 = 上游同款」 |
| 5 | `tests/differential/test_b15f1_state_parity.py` | **新增** `test_d08b_*`（上游侧实证） |
| 6 | `COMPAT.md` | 见 **B24F1 Phase 12** |

> ⚠️ **撤销 ≠ 删除**：`X-07` 的编号与历史行**保留**（宪法原则 VIII）；差分断言 **D-08 保留**，
> 只是从「登记偏离」变成「断言同款」。
---

---

# 2026-12-08 增量任务（SqliteSaver 十三法真实现 + 序列化面）

> **性质**：**增量**（拆分而不删）—— 上方 T001–T076 **全部 `[x]` 已交付**，**不得回改**。
> 本节从 **T077** 起编号，按 `plan.md` 增量节的 **P10…P16** 实施序列展开。
> **规范性来源**：`spec.md` 增量节（裁定 14…19 · FR-101…FR-117 · SC-101…SC-112 ·
> X-09 本 spec · 承接-1…承接-7 · R-1…R-10 · L-1…L-4）+ `plan.md` 增量节
> （IR-1…IR-6 · RED-19…RED-22′ · K-13…K-17）+ `research.md` §5（D-21…D-27 ·
> **PD-1…PD-3 已闭合**）。
>
> ⚠️ **为什么本节不带 `[USn]` 故事标签**：增量**不新增用户故事**（US1–US6 已交付且
> 语义不变），而是把 `SqliteSaver` 的六个过渡 stub 换成真实现 + 序列化集成面。
> 故事归属见下方「增量 FR ⇄ 既有 US 映射」；任务分组以 **plan P10…P16 依赖序**为准。
>
> ⚠️ **编号防撞名**：本节 `T077+`；`RED-19…RED-22′`（本 spec plan 增量节）；
> `IR-n`（plan 增量登记项）；`D-21…D-27`（**research 决策**编号 · 与 spec 的
> **差分场景** D-22…D-30 是两条独立序列 · 引用 MUST 带限定）；`K-13…K-17`
> （plan 增量风险）；`L-1…L-4`（本 spec 增量限制表 · 与 B14F1 spec 的同名表
> **不同源** · 引用带「B14F1」前缀）。
>
> **硬约束（贯穿全部任务）**：`MemorySaver` 零改动（H-8 · K-13）· L1 / 读取面 /
> schema / 连接参数 / 锁 / WAL / `persistence.__all__` 零改动（FR-116）·
> 上游 sqlite saver **MUST NOT pip 安装**（FR-115）· async / `ns` / `run_id` 填充 /
> 写侧时机 / `finished` 消费 **MUST NOT 越界**（裁定 14 余量表）。

### 增量 FR ⇄ 既有 US 映射（追溯用 · 不改故事结构）

| 增量 FR | 服务的既有 US | 说明 |
|---|---|---|
| FR-102 / FR-108 | **US1**（重启后状态还在）· **US3**（枚举历史） | `get` / delta 历史读侧是「数据可导出」的取数面 |
| FR-104 / FR-105 / FR-106 / FR-107 | **US4**（删除会话数据族） | 按 run / 线程的删除、复制、裁剪 = 库文件**可治理**（v1.0 圆满定义） |
| FR-109 / FR-110 / FR-111 / FR-112 | **US1** | 门禁 + 判别键编码 + 往返判据 ⇒ 落盘载荷行为可预期 |
| FR-113 | **US5**（并发写不破坏） | 事务原子性 + 同进程并发 |
| FR-101 / FR-103 / FR-114…FR-117 | 跨切面（无单一 US） | 协议完整性 / 差分 / 零依赖 / serde 边界 |

### 增量基线与红点（实施前先读 · 2026-12-08 实测）

**基线**：`tests/persistence/test_sqlite_saver.py` + `tests/runtime/test_compiled_graph_increment.py`
⇒ **23 passed**（stub 现状全绿 · 实跑）；全量最近记录 **3007 passed / 12 skipped**
（2026-12-07 · B14F1 交付后 · 实施前 MUST 重跑确认漂移）。

| # | 预登记红点 / 腐烂点 | 处置任务 |
|---|---|---|
| **RED-19** | `tests/persistence/test_sqlite_saver.py::test_is_checkpointer_and_has_eight_methods`（`:47-49` · 断言 `delete_for_runs` / `copy_thread` 抛） | T078 |
| **RED-20** | `tests/runtime/test_compiled_graph_increment.py::test_sqlite_saver_new_methods_fail_explicitly`（`:196-206`） | T079 |
| **RED-21** | 同文件 `::test_sqlite_saver_still_satisfies_checkpointer_protocol`（`:151-158` · 措辞腐烂 · **仍绿**） | T079 |
| **RED-22′** | `harness/verification/B15F1/acceptance.py::v1_protocol_and_exports`（`:85-104` · 只查 8 方法名 ⇒ **漏检**腐烂） | T093 |
| **KEEP** | `test_conditional_edge_surface.py` ⑥ / `tests/facade/_compiled_support.py` / `_invoke_support.py` / `external_impl.py` / G10 / `test_b15f1_contracts.py`（0 命中）/ `test_b15f1_state_parity.py` D-01…D-21 / 并发与跨进程用例 | 恒绿（plan 增量「保持绿」表 · 误改即回归事故） |

> **纪律**：RED-19 / RED-20 MUST 按「**拆分而不删** + 判据只可更严」处置；
> 变红实测由 **T077** 沙箱补全（宪法 v1.11.0 · MUST NOT 只凭推理 · 新增项追加 RED-23+）；
> **MUST NOT** 写永久红的 CI。

---

## Phase 10: 增量 Setup（沙箱实测 + 冻结断言预修 · plan **P10 + P11**）

**Purpose**: 先明确红线再落源码；本阶段**只改测试 + 只读沙箱**，不改入库的 `src/`。

- [x] T077 **沙箱实测补全红点清单**（宪法 v1.11.0 · **逻辑前置**）：在 `/tmp/opencode` 建沙箱副本
  （**MUST NOT 动主工作树**）⇒ 按本增量落地形态改沙箱源码（`sqlite.py` 六 stub → 真实现 +
  `_json.py` 扩展）⇒ 沙箱跑 `.venv/bin/python -m pytest -q --tb=no` ⇒ 把**实际变红**的断言
  逐条登记到本节「增量基线与红点」表（带 `文件:行号` + 变红原因）⇒ 与 RED-19…RED-22′ 对照：
  **新增项 MUST 追加**为 RED-23+ · **未变红项 MUST 说明原因**；记录绿基线计数；沙箱改动
  **MUST NOT 入库** ⇒ 宪法 v1.11.0 · SC-101
- [x] T078 [P] 拆分 `tests/persistence/test_sqlite_saver.py::test_is_checkpointer_and_has_eight_methods`
  （`:47-49` · **RED-19**）：把「`delete_for_runs(["r"])` / `copy_thread("a","b")` 抛
  `NotImplementedError`」改为「**两方法成功返回 `None`** 且**幂等**（重复调用不抛）」+
  「`delete_for_runs` 只删 `metadata["run_id"]` 命中的快照行 + writes 行、其它 run / 线程
  逐行不变」（SC-102 / SC-103）；**保留**方法存在断言；docstring 同步「B15F1 增量已交付
  真实现（沿 B14F1 X-09）」⇒ FR-104 / FR-105 · SC-102 / SC-103
- [x] T079 拆分 `tests/runtime/test_compiled_graph_increment.py::test_sqlite_saver_new_methods_fail_explicitly`
  （`:196-206` · **RED-20**）：把「`get(None)` / `prune(("t",))` / `get_delta_channel_history(...)` /
  `with_allowlist(())` 抛」改为各自**真实现断言**（`get` ⇒ `StateSnapshot | None` · 未命中 `None`；
  `prune` ⇒ 两策略生效；`get_delta_channel_history` ⇒ `{writes, seed?}` 形状；`with_allowlist(())`
  ⇒ `is self`）；**保留** `assert saver.config_specs == []` 行不动；docstring「真实现归 B15F1」
  改过去式；**同任务**订正同文件 `::test_sqlite_saver_still_satisfies_checkpointer_protocol`
  （`:151-158` · **RED-21**）的 docstring / 失败消息「过渡 stub」措辞 ⇒「真实现」（同文件 ⇒ 串行）
  ⇒ FR-101 / FR-102 / FR-103 · SC-101

**Checkpoint**: 红线明确（沙箱实测 + 预修完成）；主工作树 `src/` 未动。

---

## Phase 11: `_json.py` 编码扩展（plan **P12** · research D-21 / D-22 / D-25）

- [x] T080 扩展 `src/freegraph/persistence/_json.py`：① `_DeltaSnapshot` 判别键编解码
  —— 编码 `{"__delta_snapshot__": <value>}` · 解码在 values / writes 读侧路径重建
  `_DeltaSnapshot` 实例（L1 `freegraph.contracts._delta` · `__interrupt__` 先例 `:33/:49/:58/
  :179/:187` 同构）；② 形态路径常量 `_DELTA_SNAPSHOT_PATH = "freegraph.contracts._delta._DeltaSnapshot"`
  （**私有** · 不进任何 `__all__` · research D-21）；③ 门禁挂钩：`encode_values` /
  `encode_write_value` 接受可选「允许清单」参数 —— 清单命中（条目元组中任一字符串是该路径的
  **前缀或全等**）⇒ 判别键编码；**清单外且 JSON 不可原生表达** ⇒ `TypeError` + **零写入**；
  **纯 JSON 可表达集恒可序列化**（MUST NOT 因清单收窄）；**未知条目忽略**（research D-22 ·
  不报错不告警）⇒ FR-109 / FR-110 · SC-106 / SC-107 · I-17 / I-18 · R-6
- [x] T081 新增 `tests/persistence/test_sqlite_saver_json.py` 的增量用例（**同文件追加** ·
  既有 D-05 JSON 用例**逐字不动**）：① `_DeltaSnapshot` 编码往返相等 100%（构造级 ·
  不依赖写侧）；② 判别键形态读回重建为实例（`isinstance` + `==`）；③ 门禁：携带清单的
  saver 对清单内形态编码成功、清单外 dataclass 实例 `put` ⇒ `TypeError` 且**行数零变化**；
  ④ 纯 JSON 集（标量 / dict / list / None / bool / 嵌套）序列化成功率 100%（清单空 / 非空
  两侧一致）；⑤ 未知条目（如 `("no.such.shape",)`）⇒ 行为与空清单一致；⑥ `_DeltaSnapshot`
  不出现在 `freegraph.contracts.__all__` / `freegraph.persistence.__all__` ⇒ FR-109 / FR-110 ·
  SC-106 / SC-107

**Checkpoint**: 编码 + 门禁能力就位且构造级可验收（quickstart §13.2 前半）。

---

## Phase 12: `SqliteSaver` 六法真实现（plan **P13** · 裁定 15…18 · 母版 = `memory.py`）

> ⚠️ 三个任务**同文件**（`src/freegraph/persistence/sqlite.py`）⇒ **MUST 串行**（无 `[P]`）。
> 语义母版锚点：`memory.py` `delete_for_runs:373` / `copy_thread:412` / `get:493` /
> `prune:506` / `get_delta_channel_history:578` / `with_allowlist:637` / `config_specs:484`。

- [x] T082 移除 `sqlite.py` 的**甲档 stub**并给真实现：① `get`（`:588`）⇒ 委托
  `get_tuple`：命中返回 `.snapshot`、未命中 `None`（不抛 · 上游 `base:250-258` 同构）；
  ② `get_delta_channel_history`（`:596`）⇒ 与 `memory.py:578` 同款**父链走查**
  （`parent_config` 从行重建）：每通道 `{writes, seed?}` · `writes` 旧→新 · `seed` 仅命中
  最近有值祖先时出现（缺省时**不出现键**）· seed 祖先自身 writes 参与收集 · 空 `channels`
  ⇒ `{}`（⚠️ L-1：写侧未接线前 `seed` 恒缺省 · MUST NOT 造假）；③ `with_allowlist`（`:603`）
  ⇒ 空清单 `is self`；非空 ⇒ `copy.copy` 浅克隆（conn / lock 共享 · 上游 `base:750` 同款）
  + 携带 `_extra_allowlist` 私有属性（序列化时传给 T080 的门禁挂钩）；④ `config_specs`
  （`:584`）**维持 `return []` 不动**（property 纪律 · D-26）⇒ FR-101 / FR-102 / FR-103 / FR-108 /
  FR-109 · SC-101 / SC-105 / SC-106
- [x] T083 移除 `sqlite.py` 的**乙档 stub**并给真实现（自研 · 沿 B14F1 X-09 判词 ·
  逐法与 `memory.py` 同款）：① `delete_for_runs`（`:556`）⇒ 从 `checkpoints` 表 JSON
  `metadata` 列解析 `run_id`：删命中 run 的**全部快照行 + 其 writes 行**；其它行不动；
  幂等（空 / 无命中 ⇒ 无操作）；`run_ids` 非序列 / 元素非 `str` ⇒ `TypeError`；
  ② `copy_thread`（`:559`）⇒ 复制 source **全部快照行**（保留原 `checkpoint_id` 与父链
  指向）+ **全部 writes 行**；target 顺位 id 计数器独立；幂等（source 不存在 ⇒ 无操作）；
  **`source == target` ⇒ 无操作**（B14F1 X-13 口径 · MUST NOT 字面自复制 / MUST NOT 报错）；
  非 `str` ⇒ `TypeError`；③ `prune`（`:591`）⇒ `"keep_latest"`（每线程只留最新快照 + 其
  writes 行）/ `"delete"`（全删）；非法 `strategy` ⇒ `ValueError`（点名支持集）；
  **`metadata["scheduler"]["delta_channels"]` 键只读判定**（JSON 列解析 · 不解释内容 ·
  不新增载体 · MUST NOT import L2）；**键非空或缺席 ⇒ 该线程整体跳过**（K-14 安全底线 ·
  静默丢失事件 == 0）⇒ FR-104 / FR-105 / FR-106 / FR-107 · SC-102 / SC-103 / SC-104
- [x] T084 六法写路径**事务统一**（裁定 18 · research D-24）：`delete_for_runs` /
  `copy_thread` / `prune` 每方法**一个事务** —— 锁内多语句 + 末尾一次 `commit()` +
  `except BaseException: rollback(); raise`（照既有 `delete_thread` `:540-554` 母版）；
  **不改连接参数**（`isolation_level` 默认）· **不引入显式 `BEGIN`**；确认失败路径
  **零残留**（无「快照行已动、writes 行未动」悬挂态）；同步移除 `sqlite.py` 内全部
  `raise NotImplementedError`（终态 == 0 · SC-101）；删过渡 stub 注释块（`:569-582` 一带 ·
  拆分而不删：注释改为「已交付 · 2026-12-08 增量」指向本节）⇒ FR-101 / FR-113 ·
  SC-101 / SC-109 · I-14 / I-15 · R-5

**Checkpoint**: 十三法无一 stub；quickstart §13.1 的行为面就位。

---

## Phase 13: 单测 + 并发（plan **P14**）

- [x] T085 新增 `tests/persistence/test_sqlite_saver_thirteen.py`（一）：六法**行为套件** ——
  ① `raise NotImplementedError` 计数 == 0 + `isinstance(SqliteSaver(...), Checkpointer)`；
  ② `delete_for_runs`：删除集合 / 隔离 / 幂等 / `TypeError`（手工构造 `metadata` 验证
  能力面 · L-2 注记）；③ `copy_thread`：行数逐表相等 / 父链逐环相等 / 计数器独立
  （复制后源可续写不串扰）/ `source == target` 无操作 / 幂等；④ `prune`：两策略 /
  悬挂 writes == 0 / 非法 `strategy` ⇒ `ValueError` / **`delta_channels` 非空与键缺席
  两分支都跳过**（K-14 分支必须覆盖）；⑤ `get` 命中 / 未命中；⑥ `get_delta_channel_history`
  形状（`seed` 缺省不出现键 · 空 `channels` ⇒ `{}`）；⑦ `with_allowlist([])` ⇒ `is self` /
  非空 ⇒ 不同对象且 conn 共享 ⇒ FR-101…FR-108 · SC-101…SC-105
- [x] T086 `tests/persistence/test_sqlite_saver_thirteen.py`（二 · **同文件串行**）：门禁 +
  事务 + 并发套件 —— ① 门禁端到端：携带 `_DeltaSnapshot` 清单的 saver `put` 含该形态的
  values ⇒ 落盘 + 读回重建相等；清单外 dataclass ⇒ `TypeError` + **每表行数不变**；
  纯 JSON 集恒可序列化；② **事务失败注入**（monkeypatch / 构造失败点）：每方法失败后
  **每表行数与调用前逐表相等**（SC-109 · I-15）；③ **同进程并发**：两线程同时
  `copy_thread`（不同 target）与 `prune` ⇒ 不串扰（行数 / 父链断言）⇒ FR-109 / FR-113 ·
  SC-106 / SC-109 · R-7

**Checkpoint**: SC-101…SC-109 全部有可判定测试（quickstart §13.1–§13.3）。

---

## Phase 14: 三层差分 + 门禁（plan **P15** · 裁定 19）

- [x] T087 [P] 新增 `tests/differential/test_b15f1_backend_parity.py`：层 ① **两后端对跑**
  —— 同一操作序列在 `SqliteSaver` / `MemorySaver` 各跑一遍，落 **D-22…D-27**：
  D-22 乙档三法同构 / D-22′ `copy_thread(source, source)` 双侧无操作 / D-23 `get` /
  D-24 `get_delta_channel_history` 形状（**形状对拍** · L-1）/ D-25 `with_allowlist`
  （`self` 早退 + 门禁行为两侧一致）/ D-26 `finished` 二元组与调度账本往返 / D-27
  `_DeltaSnapshot` 判别键往返；共享 helper `_normalize_for_parity(value)`（**递归
  tuple→list 归一 + `==`** · 两侧同投影 · research D-23 · **MUST NOT 进 src**）；
  判词三态 · 乙档三法 == `DIFF · 上游无实现` · **假 SAME == 0** ⇒ FR-108 / FR-110 /
  FR-111 / FR-112 / FR-114 · SC-106 / SC-107 / SC-108 / SC-110
- [x] T088 [P] 层 ② / ③ 核对（**只跑不改**既有差分）：① 层 ②：
  `.venv/bin/python -m pytest tests/differential/test_b15f1_state_parity.py -q` ⇒
  D-01…D-21 **判词逐字不变**恒绿（D-28）；② 层 ③：对照 uv 缓存源码
  （`/home/ctyun/.cache/uv/archive-v0/UtTk-BJ9thKpSH0Q/langgraph/checkpoint/sqlite/__init__.py`）
  逐条核对「是否覆写」事实表（plan 增量 §6.1 · D-29）：乙档三法 + `with_allowlist` +
  `config_specs` + `get` **未覆写** · `get_delta_channel_history:503` **覆写** ·
  schema 两表（`:129-166` 无 blobs）；运行时 `pytest.importorskip("langgraph.checkpoint.sqlite")`
  缺席即 skip（**MUST NOT pip**）⇒ FR-114 · SC-110
- [x] T089 [P] 扩展 `tests/contracts/test_b15f1_contracts.py`：① 零 import 门禁（AST /
  `sys.modules`）覆盖**新增真实现路径**（`sqlite.py` / `_json.py` 扩展段 · 第三方 import
  == 0 · G25 判绿）；② 十三方法存在性断言（`_NEW_FIVE` 并入）；③ `persistence.__all__`
  差异 == 0；④ `MemorySaver` 源文件零改动守卫（可选：`git diff` 不可用则断言
  `memory.py` 的 `NotImplementedError` 计数 == 0 且六方法真实现锚点存在）；⑤
  `langgraph-checkpoint-sqlite` **未安装**断言（`importlib.metadata` ⇒ `PackageNotFoundError`）
  ⇒ FR-115 / FR-116 · SC-111 / SC-112 · I-19

**Checkpoint**: 三层差分 + 门禁闭合（quickstart §13.4–§13.6 · 假 SAME == 0）。

---

## Phase 15: 文档与承接同批（plan **P16** 前半 · spec R-1…R-10 · 承接义务 ①②③）

> 本阶段任务彼此**不同文件** ⇒ 除注明外均可 `[P]`。

- [x] T090 [P] 更新 `COMPAT.md`（spec **R-1**）：**B15F1 行 :47 状态**（销账「六法真实现 +
  serde 差异边界收口」）· **串行步 10 :95**（状态更新 · 前置步 9 ✅）· **`SqliteSaver`
  机读行 :232**（X-05 差异边界表落地注记 · 指向 spec 增量节）· **功能域 D 行 :249**
  （Sqlite 侧销账）；⚠️ **async / `ns` / `task_id` / `run_id` 填充 MUST NOT 随之销账**
  （owner 分别是 B30F1 / B27F1 / B16F1 / B16F1）⇒ FR-117 · R-1
- [x] T091 [P] 回填 `specs/b14f1-checkpointer-memory-saver/spec.md`（spec **R-2** · IR-4）：
  「当前限制与判据生效条件」表 **L-2 行**加生效注记（「作用面已由 B15F1 增量兑现 ·
  2026-12-08」）+ **SC-106 语义判据激活声明**；**MUST NOT** 改其既有判据文字（只加注记）
  ⇒ 承接-1 · R-2
- [x] T092 [P] 更新 `specs/b5f1-channels/contracts/channel-contract.md` §8.12（spec **R-3**）：
  I-8-3 的**消费侧核对注记**——「④⑤ owner 不变（B7F1 余量 / B27F1 + B5F1 补做）·
  Sqlite 侧 `_DeltaSnapshot` 编码能力已就位（B15F1 增量 · 判别键 `{"__delta_snapshot__": …}`）」
  ⇒ 承接-2 · R-3
- [x] T093 同批同步 `harness/verification/B15F1/acceptance.py`（spec **R-4** · IR-5 ·
  **RED-22′** · 承接义务 ②）：`v1_protocol_and_exports` 方法名列表 8 → **13** +
  SC-101…SC-112 抽样断言（无 stub 计数 / 六法冒烟 / 门禁显式失败 / 编码往返 / 事务零残留 /
  未安装断言）；退出码三态纪律不变；只 import freegraph + 标准库 ⇒ FR-115 / FR-116 ·
  SC-111 / SC-112 · R-4
- [x] T094 更新 `harness/verification/B15F1/manual-verification.md`（spec **R-4**）：追加
  「2026-12-08 增量」段——六法行为 / 门禁 / 编码往返 / 事务注入 / 对跑 / 零依赖的**真实**
  输出；**IR-1 追认文字**（发起者 2026-12-08 会话 Q1…Q5 = A · 破本 spec 冻结面：stub →
  真实现）；不得伪造 / 代签 ⇒ R-4 · IR-1
- [x] T095 [P] 核对并（如需）微调 `specs/b15f1-sqlite-saver-state-history/contracts/`
  （`sqlite-saver-contract.md` §10 / `upstream-parity.md` §6）与 `data-model.md` §9：
  与**实现终态**一致（签名 / 行号 / 行为细节）；plan 轮已落增量节 ⇒ 本任务只做
  **一致性核对 + 小修**（spec **R-8** 的实现轮部分）⇒ R-8
- [x] T096 [P] 下游承接登记（spec **R-10** · 承接-3…承接-7）：`harness/features/README.md`
  状态块更新 + **B28F1**（`finished` 语义消费 · Sqlite 侧同款生效）/ **B27F1**（`ns` +
  写侧 · L-1 / L-3 / L-4 生效）/ **B30F1**（async Sqlite 变体）/ **B16F1**（`run_id` ·
  L-2 生效）/ **B7F1 余量**（写侧时机）各提示词初稿加「立项 / 补做时核对承接 +
  核对『当前限制与判据生效条件』表（**本 spec L 表 + B14F1 L 表** · 对应关系：
  本 L-1 ↔ B14F1 L-1 · 本 L-2 ↔ B14F1 L-4 · 本 L-3 ↔ B14F1 L-3）」注记 ⇒ R-10

**Checkpoint**: 承接义务 ①②③ 闭合；文档链与实现一致。

---

## Phase 16: 回归收口与审计（plan **P16** 后半）

- [x] T097 跑定向 + 全量回归：`.venv/bin/python -m pytest tests/persistence/ tests/runtime/
  tests/differential/ tests/contracts/ -q --tb=short` ⇒ 再 `.venv/bin/python -m pytest -q
  --tb=no` 全量；确认除既有 skip（上游缺席 / 平台档）外**全绿**；记录最终
  passed / skipped 计数（对照基线 3007 / 12 归因）；`harness/verification/B15F1/acceptance.py`
  全过 ⇒ SC-110 / SC-112
- [x] T098 跑 `quickstart.md` §13.1–§13.7 全部验证命令（13.6 的「未安装」断言预期输出
  `OK: not installed`）；不适用项显式记入 manual-verification「遗留问题」段 ⇒ SC-101…SC-112
- [x] T099 在 `tasks.md` 本节末「增量行数预算」表填入**实施期实测**（实现 / 测试 / 合计；
  预算 = 实现 ≈ 380 / 测试 ≈ 560 / 合计 ≈ 940 · research D-27）；超预算 ⇒ 如实登记，
  **MUST NOT** 削减 FR / SC ⇒ D-27
- [x] T100 最终追溯 + 零扩张审计：① FR-101…FR-117 / SC-101…SC-112 每条至少挂 1 条任务
  （从任务行尾 `⇒` 机械重建增量追溯表 · 双向差集 == 0）；② 零扩张：`MemorySaver` 改动
  行数 == 0 · `persistence.__all__` / L1 / 读取面 / schema（2 表）/ 连接参数 / 锁 / WAL
  零改动 · async 符号新增 == 0 · 零新增门禁编号 · 零新增第三方依赖 / env / 出站；
  ③ spec 增量节 P-26…P-30 / D-22…D-30 全部带上游锚点（版本 + `路径:行号` · 缺失 == 0）
  ⇒ FR-114…FR-117 · SC-111 / SC-112
- [x] T101 收尾：清理临时脚本 / 沙箱（`/tmp/opencode` · MUST NOT 入库）；确认 `git status`
  只含本 feature 预期文件（`src/freegraph/persistence/{sqlite,_json}.py` · `tests/` ·
  `COMPAT.md` · 两个上游 spec 注记 · `harness/` · 本目录文档）；最终结论写入
  `harness/verification/B15F1/manual-verification.md`「结论」段 ⇒ R-4

---

## 增量 Dependencies & Execution Order

### Phase 依赖（增量部分）

```text
Phase 10 (T077–T079 红线) ──► Phase 11 (T080–T081 编码) ──► Phase 12 (T082–T084 六法)
                                                                        │
Phase 13 (T085–T086 单测) ◄──────────────────────────────────────────────┘
        │
        ▼
Phase 14 (T087–T089 差分 + 门禁) ──► Phase 15 (T090–T096 文档承接) ──► Phase 16 (T097–T101 收口)
```

### 关键串行约束（**MUST NOT 并行**）

- **T077 最先**（沙箱实测定义红线 · 宪法 v1.11.0）；
- **T082 → T083 → T084** 同文件 `sqlite.py`（多任务同文件 MUST 串行）；
- **T085 → T086** 同文件 `test_sqlite_saver_thirteen.py`；
- **T079 内部**两个断言同文件（`test_compiled_graph_increment.py`）⇒ 一个任务内完成；
- **T097 / T098** 必须在 Phase 12–15 全部落地后（回归收口）；
- **T100 / T101** 最后（审计与收尾）。

### 可并行组（**不同文件**）

- Phase 10：`T078 ∥ T079`（不同测试文件）；
- Phase 11：**无并行组**——T081 的断言依赖 T080 的接口形态 ⇒ `T080 → T081` 串行；
- Phase 14：`T087 ∥ T088 ∥ T089`（三个不同文件）；
- Phase 15：`T090 ∥ T091 ∥ T092 ∥ T095 ∥ T096`（不同文件；T093 / T094 涉及同一
  `harness/verification/B15F1/` 目录 ⇒ T093 → T094 串行）。

### 增量 MVP（最小可验收集）

**T077–T084**（红线 + 编码 + 六法真实现）⇒ 即可验证：十三法无一 stub +
两后端行为母版一致 + 门禁显式失败。T085–T101 为判据闭合与收口。

---

## 增量行数预算（**约束** · research D-27 · 实施期实测填入）

| 项 | 预算 | 实测 |
|---|---|---|
| 实现（`sqlite.py` 六法 + `_json.py` 扩展） | ≈ 380 行 | **438 行**（`git diff --stat` · +438/−40 · 超预算 ≈ 15% · 如实登记） |
| 测试（thirteen + backend_parity + 既有拆分 / 门禁扩展） | ≈ 560 行 | **≈ 1047 行**（新文件 782：thirteen 427 + backend_parity 355；既有修改 +265 · 超预算 ≈ 87% · 如实登记 · **未削减任何判据**） |
| 合计 | ≈ 940 行 | **≈ 1485 行**（超预算原因：六法行为套件按「逐方法 × 怪癖 × 失败信号 × 两后端对跑」全展开 + 门禁 / 事务 / 并发三套件 · research D-27 纪律：超预算如实登记、不削减判据） |

> 超预算 ⇒ 按 research D-27 如实登记；**MUST NOT** 削减 FR / SC。

---

## 增量追溯表（FR / SC → 任务 · 由任务行尾 `⇒` 机械核对 · T100 重建）

| FR | 任务 | | SC | 任务 |
|---|---|---|---|---|
| FR-101 | T079 / T082 / T084 / T085 | | SC-101 | T077 / T079 / T082 / T084 / T085 |
| FR-102 | T079 / T082 / T085 | | SC-102 | T078 / T083 / T085 |
| FR-103 | T079 / T082 / T085 | | SC-103 | T078 / T083 / T085 |
| FR-104 | T078 / T083 / T085 | | SC-104 | T083 / T085 |
| FR-105 | T078 / T083 / T085 | | SC-105 | T082 / T085 |
| FR-106 | T083 / T085 | | SC-106 | T080 / T081 / T082 / T086 / T087 |
| FR-107 | T083 / T085 | | SC-107 | T080 / T081 / T087 |
| FR-108 | T082 / T085 / T087 | | SC-108 | T087 |
| FR-109 | T080 / T081 / T082 / T086 | | SC-109 | T084 / T086 |
| FR-110 | T080 / T081 / T087 | | SC-110 | T087 / T088 / T097 |
| FR-111 | T087 | | SC-111 | T089 / T093 |
| FR-112 | T087 | | SC-112 | T089 / T093 / T097 |
| FR-113 | T084 / T086 | | | |
| FR-114 | T087 / T088 | | | |
| FR-115 | T089 / T093 | | | |
| FR-116 | T089 / T093 | | | |
| FR-117 | T090 | | | |

> 反向追溯：任务行尾 `⇒ FR/SC` 即「任务 → spec」映射；上表为「spec → 任务」。
> SC-108 / FR-111 / FR-112 的往返判据由 **T087**（D-26 `finished`/账本往返对跑 ·
> D-27 编码对拍）承载；SC-107 由 T080 / T081（构造级）+ T087（对跑）共同承载。
>
> **机械核对口径（T100 用）**：① 只取各任务**行尾 ⇒ 标签子句**（正文散文提及不算，
> 如 T091 的「SC-106 语义判据激活声明」是回填动作描述、非判据承载）；② 范围标签
> （`FR-101…FR-108`）展开为逐编号；③ **T098 / T100 为审计 / 验证任务**，其全范围
> 引用（quickstart §13 全跑 · FR-101…FR-117 审计）属**范围声明**、不入主承载表。

---

## 增量 Notes（2026-12-08 · 覆盖上方基线 Notes 的对应条）

- **唯一权威**：冲突时以 **spec 增量节**为准；本文件基线部分（T001–T076）**保留且已交付**，
  其中「`delete_for_runs` / `copy_thread` v1 抛 `NotImplementedError`」相关任务（T013 /
  T039–T041 的 stub 口径）**已被本节取代**（拆分而不删 · 历史断言按 RED-19 处置）。
- **不越界**：不做 `ns` / `get_state(subgraphs=True)` 行为（B27F1 · 守卫维持）· async（B30F1）·
  `run_id` 填充（B16F1）· DeltaChannel 写侧（B7F1 余量 / B27F1）· `finished` 消费（B28F1）·
  **不动 `MemorySaver`**（H-8 · K-13）· 不动 L1 / 读取面 / schema / 连接面。
- **不造假**：`seed` 恒缺省只验形状（L-1）；门禁假效果 == 0（SC-106）；乙档三法判词
  MUST `DIFF · 上游无实现`（假 SAME == 0）。
- **PD-1…PD-3 已闭合**（research §5）：清单匹配 = 点分路径前缀 · 未知条目忽略 ·
  归一投影仅测试侧 —— 实现 MUST 按此落，MUST NOT 自行发明第四种形态。
- **下一步**：`/speckit.implement`（从 T077 起）；**MUST NOT** 跳过 T077 沙箱实测。