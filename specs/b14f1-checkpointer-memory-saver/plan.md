# Implementation Plan: B14F1 · Checkpointer 协议 + `MemorySaver`（快照 + pending writes 双层持久化）

**Branch**: `b14f1-checkpointer-memory-saver`（**未创建分支** —— 本仓库无 `.specify/extensions.yml`，无 `before_plan` 钩子；既有 feature 同样在 `main` 上开发）

**Date**: 2026-11-22 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/b14f1-checkpointer-memory-saver/spec.md`（**唯一权威** · 含 **5** 条澄清轮拍板 + **13** 条形态锁定裁定 + **35** 条 FR + **25** 条 SC）

**Feature ID**: `B14F1`（M3 可诊断 · **第 26 个** · 前置：**B7F3**；承接 **B10F1 / B12F1 / B11F1 / B13F1 / B7F4 / B7F2 / B8F2 / B8F3 / B18F1 / B7F3 / B1F1 / B2F1**）

> **范围提醒**：本 feature 是 **L4 持久化层**的第一段，交付 **L1 `Checkpointer` 协议的完整实现**（`MemorySaver`）+ **运行期每轮落盘接线** + **读侧最小契约**（`CheckpointTuple`）+ **编译期 checkpointer 校验** + **节点 span 的 `checkpoint_id` 接缝** + **`checkpoints` 事件数据源**。
> **不交付** `SqliteSaver` / `get_state` / `get_state_history`（B15F1）· `update_state` / 时间旅行（B16F1）· `Store`（B17 已砍）· Postgres / 跨进程共享（v2）· `stream(checkpoints)` 消费端接线（B8F2 / B15F1）。
> `StateSnapshot` 8 字段、`Checkpointer` 8 方法、`RunConfig` 9 字段、`Span` 11 字段、`freegraph.graph` 门面符号面、**L1 符号面**、`runtime.__all__`、`superstep.__all__` **一律不改**。

---

## Summary

交付 **`freegraph.persistence.MemorySaver`**：按 `thread_id` 分区的**快照**与 **pending writes** 双层内存存储，满足 L1 `Checkpointer` 的 **8** 个方法；提供 `CheckpointTuple`（`.snapshot` / `.pending_writes` / `.scheduler`）作为读侧载体。

交付 **运行期每轮落盘**：空会话先写**惰性初始快照**；每个**实际执行过**的 super-step 结束后写一条**每轮快照**（`tasks` = 本轮 `PregelTask`）；动态中断 / 静态挂起用**挂起写**计入该轮（**挂起快照 `tasks` 恒为 `()`** · 与 B10F1 冻结挂起写一致）；`interrupt_after` 的挂起写**代替**该轮每轮快照；`static_resume` 的完成快照由 **B13F1 的 F-10 写一次**（本 feature 不重复）；收敛空轮**不写**。

> ⚠️ **B15F1 回溯修订（2026-11-23）**：上述 `tasks` 仅为**存储 / 流数据源**。自 B15F1 起，
> `CompiledGraph.get_state` / `get_state_history` / `stream(checkpoints)` 的 `tasks` 由读取层按
> 上游 **next-tasks** 重建（`snapshot.next` + `.scheduler["fanout"]` + pending `__interrupt__`），
> **MUST NOT** 直接使用本 feature 的完成态 `snapshot.tasks`；B8F2 的 `stream(tasks)` 仍为完成态。
> 详见 `specs/b14f1-checkpointer-memory-saver/spec.md` 裁定 5 后注记 / FR-019 / D-09。

交付 **关键接缝**：

| 接缝 | 落法 |
|---|---|
| **真异常 + 中断同现** | 先把该轮每个中断经 `put_writes(round_start_config, writes=[("__interrupt__", (payload,))], task_id=..., task_path=...)` 留痕（显式 round-start checkpoint id），再**原样**抛出真异常；不改变异常类型 / 消息 / identity；不**为中断留痕**新增附注 / 调度字段（B12F1 的 `attach_failure_notes` 保留） |
| **节点 span 的 `checkpoint_id`** | 通过 `start_node_span(..., checkpoint_id=...)` 的**既有参数**填值；`Span` 11 字段零改动；无 checkpointer ⇒ `None` |
| **`checkpoints` 事件数据源** | `MemorySaver(*, on_checkpoint=...)`：每次成功 `put` 恰调用一次；`list()` 提供历史枚举；**不**接线 `stream()`（消费端归 B8F2 / B15F1） |
| **编译期校验** | `compile(checkpointer=...)`：`None` / `True` / `False` / 满足 L1 `Checkpointer` 协议的对象 ⇒ 接受；其它 ⇒ `TypeError`；`CompiledGraph.checkpointer` 记录方式零改动 |
| **`context` 不持久化** | `snapshot.config.context is None`；不写入 `metadata` / `configurable`；恢复时不从快照还原 |

**技术路线**（零第三方依赖 · 零出站 · 零环境变量）：

| 环节 | 落点 |
|---|---|
| L4 公开包 | **新增** `src/freegraph/persistence/{__init__.py,_types.py,memory.py}`（只 import L1 + 标准库） |
| 读侧载体 | `_types.py` 的 `CheckpointTuple`（`frozen=True, slots=True` · 恰好 3 字段） |
| 内存实现 | `memory.py` 的 `MemorySaver` + `InMemorySaver` 别名；每实例 `threading.RLock`；`copy.deepcopy` 防御性拷贝 |
| 运行期接缝 | **新增** L2 私有 `src/freegraph/runtime/_checkpoint.py`（归一化 / 写快照 / 写错误轮中断 / checkpoint id 提取）；**修改** `runtime/superstep.py` 的 `run_graph` / `_first_graph` / `_resume_graph` / `_run_graph_loop` / `_run_round` |
| span 接缝 | `runtime/_span_hook.start_node_span` 的既有 `checkpoint_id` 参数；`_run_round` 增 **keyword-only** 私有参数 `checkpoint_id=None` |
| 编译期校验 | **修改** `src/freegraph/_stategraph.py`：私有 `_validate_checkpointer()` + `compile()` 入口调用 |
| 测试 | 新增 `tests/persistence/` + `tests/runtime/test_b14f1_*.py` + `tests/facade/test_b14f1_*.py` + `tests/differential/test_b14f1_checkpoint_parity.py` + 文档守卫 |
| 验收脚本 | **修改** `harness/demo/graph_core.py`（真实 `MemorySaver` + `soft→check`）· `harness/demo/README.md`（移除待锁定条目）· **新增** `harness/verification/B14F1/manual-verification.md`（可选 `acceptance.py`） |
| 文档联动 | `README.md` 的 `Checkpointer` 行移除「挂起 B14F1」并写明已落地；**不新增**兼容矩阵行（矩阵只覆盖 L1 + 门面；B24F1 / B25F1 定稿） |

---

## Technical Context

**Language/Version**: Python **≥ 3.11**（本机 `.venv` 3.11.16）；只用标准库
`copy` / `threading` / `datetime` / `collections.abc` / `contextvars` / `dataclasses` / `typing`。
**MUST NOT** 使用 3.12+ 的 `override` / `TypeIs` / PEP 695。

**Primary Dependencies**: **零第三方运行时依赖**（`dependencies = []`）。
开发期 `pytest` 既有；差分测试侧仅钉 `langgraph==1.2.11`（`.venv` 已装）；
`pyproject.toml` **零改动** ⇒ G3 / G21 / G22 / G23 恒绿。

**Storage**: **进程内内存**（`MemorySaver`）· 按 `thread_id` 分区 · 无文件 / 网络 / 数据库。
持久化后端（SQLite）属 **B15F1**；跨进程共享属 **v2**。

**Testing**: pytest ——
`tests/persistence/test_memory_saver.py`（协议 / 快照 / 写入 / 列表 / 删除 / 版本 / 隔离 /
深拷贝 / 并发 / 失败信号 / 别名）·
`tests/runtime/test_b14f1_step_snapshots.py`（初始 / 每轮 / 计数 / 无 checkpointer / 无 thread_id）·
`tests/runtime/test_b14f1_resume.py`（动态 / 静态 / F-10 不重复）·
`tests/runtime/test_b14f1_fanout_barrier.py`（fan-out task_id / 屏障 seen）·
`tests/runtime/test_b14f1_error_interrupts.py`（真异常 + 中断留痕）·
`tests/runtime/test_b14f1_spans.py`（节点 span 的 `checkpoint_id`）·
`tests/runtime/test_b14f1_manual_record_guard.py`（SC-022 文档守卫）·
`tests/facade/test_b14f1_compile_validation.py`（编译期 `TypeError`）·
`tests/contracts/test_b14f1_contracts.py`（L4 导出 / 依赖方向 / 零 env / 零出站 / L1 零改动）·
`tests/differential/test_b14f1_checkpoint_parity.py`（D-01…D-15 · 上游缺席即 skip）。

**Target Platform**: Linux / macOS / Windows · CPython 3.11+ · 零出站。
`threading.RLock` / `datetime.now(timezone.utc)` / `copy.deepcopy` 跨平台一致。

**Project Type**: library（发行名 = 导入名 = `freegraph`）。

**Performance Goals**: **N/A（不设墙钟预算）**。内存 saver 的 `put` / `get_tuple` / `delete_thread`
为 `O(1)` 字典操作；`list` 为 `O(N log N)`（排序）· `N` = 该线程快照数。
**MUST NOT** 用耗时做断言（CI 假红）。

**Constraints**（主要来自 spec）：

| 约束 | spec 条目 |
|---|---|
| L4 `persistence` 只 import L1 + 标准库；零第三方 / 零 env / 零出站 | FR-008 · FR-032 · SC-024 |
| `MemorySaver` 结构化满足 `Checkpointer` **8 方法**；`InMemorySaver` 同对象别名 | FR-001 · SC-006 |
| 快照 + pending writes **分层**；写侧关键字逐字；`put_writes` 目标由 `configurable["checkpoint_id"]` 指定（缺 key ⇒ `KeyError`） | FR-002 / FR-003 / FR-013 · SC-001 / SC-002 |
| pending writes 去重 / 排序逐字上游（`WRITES_IDX_MAP` + `writes_sort_key`）；`list(None)` 线程插入序 | FR-003 / FR-014 / FR-016 · SC-002 / SC-009 / SC-010 |
| 按 `thread_id` 隔离；防御性深拷贝；每实例锁 | FR-004 / FR-017 / FR-030 · SC-003 |
| checkpoint 顺位 id 每线程单调；`get_next_version` 返回 `int+1`；不改写调度版本 | FR-005 · SC-004 · 裁定 4 |
| `get_tuple` / `list` / `delete_thread` 语义 | FR-006 / FR-011 / FR-015 / FR-016 · SC-007 / SC-010 / SC-011 |
| 编译期校验；运行期只归一 `None` / `True` / `False` / `thread_id`（**不判 `isinstance`**） | FR-007 / FR-010 / FR-018 · SC-013 |
| 无 `thread_id` ⇒ 运行期跳过落盘；直接调用 saver ⇒ `ValueError` | FR-018 · SC-005 / SC-014 |
| 静态挂起 / fan-out / 屏障原样存取；F-10 不重复 | FR-019 / FR-020 · SC-015 / SC-016 / SC-017 |
| 真异常 + 中断留痕；异常 identity 不变 | FR-021 · SC-018 |
| 节点 span 的 `checkpoint_id`；`Span` 11 字段不改 | FR-022 · SC-019 |
| `on_checkpoint` + `list()` 数据源；不伪造 stream 事件 | FR-023 · SC-020 |
| `context` 不持久化 | FR-024 · SC-021 |
| 人工验证 + demo 硬断言 | FR-026 / FR-027 · SC-022 / SC-023 |
| 证据锚点 + 差分 D-01…D-15 | FR-033 / FR-035 · SC-025 |

> **无未决澄清**：spec 的 clarify 轮 5 条拍板 + 13 条形态锁定裁定已收敛全部未决点；
> 本 plan 只落设计决策与实现顺序。

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 宪法条款 | 门禁化落点 | 状态 |
|---|---|---|
| **原则 I · 零 LangSmith** | 零新增依赖；无 env / 网络 / 出站；G24 / G26 / G27 | ✅ 通过 |
| **原则 II · 内核纯净** | 不 import `langchain*` / `langgraph*` / `langsmith`；L4 只 import L1 + stdlib | ✅ 通过 |
| **原则 III · 验收契约优先** | `harness/demo/target.py` **零改动**；门面 8 符号面零改动；C4 / C6 / C8 回归保持 | ✅ 通过 |
| **原则 IV · 可诊断性** | `checkpoint_id` 进节点 span；`on_checkpoint` / `list()` 数据源；恢复必须挂 checkpointer；无内存态旁路（FR-028） | ✅ 通过 |
| **原则 V · 人工验收** | `harness/verification/B14F1/manual-verification.md` 含**恢复侧真跑一轮**（B10F1 的 V-1 承接）；五段式记录 | ✅ 计划交付 |
| **原则 VI · 规格驱动** | spec FR-001…FR-035 / SC-001…SC-025 全部可追溯；tasks 由 `/speckit.tasks` 展开 | ✅ 通过 |
| **原则 VII · 职责边界** | 只做 C19 的内存实现 + 运行期接缝；不实现 `Store` / `SqliteSaver` / 时间旅行 | ✅ 通过 |
| **原则 VIII · 证据与术语** | spec 的 P-01…P-21 / D-01…D-15 / X-01…X-08 带 `langgraph 1.2.11` + `路径:行号`；术语「快照 / pending writes / 调度账本 / 顺位 id」统一 | ✅ 通过 |
| **原则 IX · 许可证 / 商标** | 零新增第三方代码 ⇒ `THIRD_PARTY_NOTICES` 零变更 | ✅ 通过 |
| **原则 X · 文档 / 署名头** | 新增 L4 / L2 文件带署名头；`harness/demo/README.md` 更新；`README.md` 的 `Checkpointer` 行更新（不新增矩阵行） | ✅ 计划交付 |
| **原则 XI · 上游优先** | 21 条语义点逐条对照；仅 X-01…X-08 分叉并登记；差分 D-01…D-15 | ✅ 通过（含已登记偏离） |
| **原则 XII · 最优设计优先** | 快照与写入**分层**；调度账本**一等**（`.scheduler`，不借位 `metadata`）；`CheckpointTuple` 恰好 3 字段 | ✅ 通过 |

### 登记项（**plan 阶段必须如实登记**）

| # | 类别 | 内容 | 处置 | 追认 |
|---|---|---|---|---|
| **R-1** | **消解已登记的偏离（B7F2 X-4）** | B7F2 的差分 D-77 与 `tests/facade/test_compile_validation.py::test_nv5`、`tests/facade/test_compiled_graph.py::test_non_store_objects_are_accepted` 都断言「非 saver 对象被接受」⇒ 本 feature 的编译期校验落地后**必红** | **拆分而不删**：① `test_nv5` 拆为「非法 checkpointer ⇒ `TypeError`」+「非法 store ⇒ 仍接受 + 1 warning」；② `test_non_store_objects_are_accepted` 拆为「非法 checkpointer ⇒ `TypeError`」+「非法 store ⇒ 接受」；③ `parity_probe.py` 的 D-77 判词由 `DIFF` 改为 **`SAME`**（两侧都 `TypeError`） | **不需要**（消解 B7F2 的 X-4 · 不改门禁判据） |
| **R-2** | **消解 B10F1 的冻结断言** | `tests/runtime/test_interrupt_checkpoint.py::test_the_runtime_never_imports_a_saver_implementation` 断言 `src/freegraph/**` 内**零** `class MemorySaver` / `SqliteSaver` ⇒ 本 feature 落地后**必红** | **拆分而不删**：① 保留「`src/freegraph/runtime/**` 内**零** saver 实现」；② 改为「`src/freegraph/persistence/memory.py` 有 `MemorySaver`，但 `runtime/**` **不 import** `freegraph.persistence`」；③ 同步该测试的 docstring（B10F1 的 FR-019 仍成立：B10F1 未越界实现 saver） | **不需要**（不是门禁偏离 · 不是 L1 冻结面） |
| **R-3** | **B10F1 V-1 的人工验证承接** | B10F1 在 M1 物理不可达成「恢复侧真跑一轮」 | `harness/verification/B14F1/manual-verification.md` MUST 含真实 `MemorySaver` 的「`interrupt` → `Command(resume=…)` → 跑完」实测输出；旧记录不作废，追加「恢复侧实测」段 | **不需要**（由本 feature 补齐） |
| **R-4** | **B8F2 D-2 的数据源边界** | B8F2 的 `checkpoints` 档 v1 恒空；本 feature 只交付 `on_checkpoint` + `list()` 数据源，**不**重写 `StreamSession` | 在 plan / research / contracts 写明「消费端接线归 B8F2 / B15F1」；`stream(checkpoints)` 的伪造事件数 == 0；**不**把「stream 已支持 checkpoint」写进任何文档 | **不需要**（能力边界 · 非偏离；⏳ B15F1 已交付/计划交付消费端） |
| **R-5** | **README / demo 的过期文本** | `README.md:167` 写「checkpointer 的行为归 B14F1（本阶段只接受并记录，编译期不做类型校验）」；`harness/demo/README.md` 的待锁定清单仍列 `MemorySaver` 模块路径；`tests/facade/test_compiled_graph.py::test_readme_states_store_and_checkpointer_boundaries` 依赖旧文本 | **更新文本 + 同步测试**：README 改为「已由 B14F1 的 `MemorySaver` 落地；编译期校验已交付」；demo README 移除待锁定条目；测试断言同步为**新文本**（**不是**放宽）。⚠️ `MemorySaver` / `InMemorySaver` / `CheckpointTuple` 的 **3 行**兼容矩阵按 spec **D-07** 由 **B24F1 / B25F1** 增加；B14F1 只更新 `Checkpointer` 行 | **不需要**（文档事实订正） |
| **R-6** | **运行期接缝的私有扩展** | `_run_round` 被 `run_super_step` / `run_super_steps` / `_run_graph_loop` 三处调用；若改返回类型会波及两个低层入口 | 只给 `_run_round` 增 **keyword-only** 私有参数 `checkpoint_id: str \| None = None`（缺省 ⇒ 既有调用零改动）；「真异常 + 中断」的收集用 **L2 私有 contextvar**，**不改** `_run_round` 的返回类型 / 不往异常上挂字段 | **不需要**（私有实现 · 行为面不变） |
| **R-7** | **范围 / 行数登记** | 立项书 1,200 行（实现 560 / 测试 640）；运行期接线 + 差分探针可能超预算 | 实施期实测：实现 **986** / 测试 **1,767** / 合计 **2,753** ⇒ 已在 `tasks.md` §行数预算表**如实登记**；**未削减任何 FR / SC**；超支追认按发起者授权流程登记 | **已登记（发起者已授权实施）** |
| **R-8** | **零新增门禁编号** | 本 feature 不新增 G 编号；只复用 G1–G30 | 计划 / 任务 / 实现均不得引入新门禁编号 | **不需要** |
| **R-9** | **编译期校验的额外必红（SENTINEL / object()）** | `tests/facade/test_compiled_graph.py::test_injection_identities_are_preserved`、`::test_all_six_keywords_are_readable` 用 `SENTINEL_CHECKPOINTER = object()`；`::test_non_store_injections_emit_zero_warnings[checkpointer]` 用 `object()` ⇒ 本 feature 后**必红** | **拆分而不删**：checkpointer 用**合法 dummy saver**（或单独断言 `TypeError`）；store/cache/transformers 的 identity / warning 断言保留 | **不需要**（消解 B7F2 的 X-4） |
| **R-10** | **facade 3 方法桩被编译期拒绝** | `tests/facade/test_invoke_interrupt.py::test_resume_re_runs_the_interrupted_node` 用只实现 3 方法的 `StubCheckpointer` 调 `compile()` ⇒ 本 feature 后**必红** | **扩展 `_invoke_support.StubCheckpointer` 到 8 方法**（其余 5 个 no-op / `NotImplementedError`）；保留 `tests/runtime` 的 3 方法桩（运行期不判 `isinstance`） | **不需要**（测试夹具适配 · 不改判据） |
| **R-11** | **普通完成不再“零 put”** | `tests/runtime/test_static_interrupt.py::test_ordinary_completion_does_not_write_a_static_completion_snapshot` 断言 `"put" not in stub.calls` ⇒ 新增每轮 `put` 后**必红** | 改为断言「`put` 次数 == 实际执行轮数 + 1」+「无 F-10 完成快照标记」（**不是**放宽为“随便有 put”） | **不需要**（判据改写 · 非放宽） |
| **R-12** | **运行期归一化不判协议** | 若 `effective_checkpointer` 判 `isinstance` ⇒ `StubCheckpointer` / `_ProbeCheckpointer` 被归一为 `None`，大量既有测试与差分场景变红 | **锁定**：运行期只归一 `None` / `True` / `False` / `thread_id`；协议校验只在编译期（D-15 / FR-018） | **不需要**（口径锁定 · 非门禁偏离） |

### 设计后复核（Phase 1 后 · 模板要求「Re-check after Phase 1 design」）

- **L4 依赖方向**：`persistence` 只 import `freegraph.contracts`（L1）+ stdlib ⇒ G25 预期绿；
  `runtime/**` 不 import `persistence`（鸭子类型）⇒ L2 → L4 的依赖边数 **0**。
- **门面**：`freegraph.graph` 不转出 `MemorySaver`（`facade-L1-L3` 不覆盖 L4 · G18）⇒ 门面符号面零改动。
- **冻结面**：`StateSnapshot` / `Checkpointer` / `RunConfig` / `Span` / `Interrupt` / `PregelTask` /
  `runtime.__all__` / `superstep.__all__` / `contracts.__all__` 均零改动。
- **检查点语义**：快照 + pending writes 分层；`snapshot.config.context is None`；
  `get_next_version` 返回 `int`；`checkpoint_id` 单调可排序；`put_writes` 目标由
  `configurable["checkpoint_id"]` 指定（缺 key ⇒ `KeyError`）；pending writes 去重 / 排序
  逐字上游（`WRITES_IDX_MAP` + `writes_sort_key`）；`list(None)` 线程按插入序。
- **运行期归一化**：`effective_checkpointer` 只判 `None` / `True` / `False` / `thread_id`，
  **不判 `isinstance`** ⇒ L2 测试桩（3 方法）与差分探针继续可用。
- **测试基线**：见下文「Green Baseline & Red List」；实施后 MUST 回到全绿（除上游缺席的 skip）。

---

## Project Structure

### Documentation (this feature)

```text
specs/b14f1-checkpointer-memory-saver/
├── plan.md                  # 本文件
├── research.md              # Phase 0 输出
├── data-model.md            # Phase 1 输出
├── quickstart.md            # Phase 1 输出
├── contracts/
│   ├── memory-saver-contract.md
│   ├── checkpoint-persistence-contract.md
│   └── upstream-parity.md
├── checklists/
│   └── requirements.md      # /speckit.specify 产物
└── tasks.md                 # /speckit.tasks 输出（不在本命令创建）
```

### Source Code (repository root)

```text
src/freegraph/
├── contracts/                       # L1 · 零改动（只消费）
│   ├── types.py                     # StateSnapshot / RunConfig / Interrupt / PregelTask
│   └── protocols.py                 # Checkpointer（8 方法）
├── persistence/                     # L4 · 新增
│   ├── __init__.py                  # MemorySaver / InMemorySaver / CheckpointTuple
│   ├── _types.py                    # CheckpointTuple（frozen / slots / 3 字段）
│   └── memory.py                    # MemorySaver 实现（存储 / 锁 / 深拷贝 / on_checkpoint）
├── runtime/                         # L2 · 修改（鸭子类型，不 import L4）
│   ├── _checkpoint.py               # 新增：归一化 / 写快照 / 错误轮中断 / checkpoint id
│   ├── superstep.py                 # 修改：run_graph / _first_graph / _resume_graph / _run_graph_loop / _run_round
│   └── _span_hook.py                # 既有 checkpoint_id 参数（无需改签名）
├── _stategraph.py                   # L3 · 修改：compile() 的 checkpointer 编译期校验
└── graph.py                         # 门面 · 零改动（不转出 L4）

tests/
├── persistence/                     # 新增
│   ├── __init__.py
│   ├── test_memory_saver.py
│   └── test_checkpoint_tuple.py
├── runtime/
│   ├── test_b14f1_step_snapshots.py
│   ├── test_b14f1_resume.py
│   ├── test_b14f1_fanout_barrier.py
│   ├── test_b14f1_error_interrupts.py
│   ├── test_b14f1_spans.py
│   ├── test_b14f1_manual_record_guard.py
│   └── test_interrupt_checkpoint.py        # 修改：拆分「零 saver」断言（R-2）
├── facade/
│   ├── test_b14f1_compile_validation.py    # 新增
│   ├── test_compile_validation.py          # 修改：拆分 nv5（R-1）
│   └── test_compiled_graph.py              # 修改：拆分 non-saver / README 文本（R-1 / R-5）
├── contracts/
│   └── test_b14f1_contracts.py             # 新增
└── differential/
    ├── test_b14f1_checkpoint_parity.py     # 新增 D-01…D-15
    └── parity_probe.py                     # 修改：D-77 判词（R-1）

harness/
├── demo/
│   ├── graph_core.py                # 修改：case_interrupt_resume 挂真实 MemorySaver + soft→check
│   └── README.md                    # 修改：移除 MemorySaver 待锁定条目
└── verification/
    └── B14F1/
        ├── manual-verification.md   # 新增（五段式 + 恢复侧实测）
        └── acceptance.py            # 可选：一键跑关键场景并输出记录
```

### 本 feature 触及的文件（新增 / 修改 / 核对）

| 类别 | 文件 | 动作 |
|---|---|---|
| **新增 · L4** | `src/freegraph/persistence/__init__.py` | 导出 `MemorySaver` / `InMemorySaver` / `CheckpointTuple` |
| **新增 · L4** | `src/freegraph/persistence/_types.py` | `CheckpointTuple` 载体 |
| **新增 · L4** | `src/freegraph/persistence/memory.py` | `MemorySaver` 实现 |
| **新增 · L2 私有** | `src/freegraph/runtime/_checkpoint.py` | 归一化 / 写快照 / 错误轮中断 / id 提取 |
| **修改 · L2** | `src/freegraph/runtime/superstep.py` | 每轮 / 初始 / 错误轮 / span id 接线 |
| **修改 · L2 私有** | `src/freegraph/runtime/_span_hook.py` | **核对**：`start_node_span` 已接受 `checkpoint_id`；如无缺口则零改动 |
| **修改 · L3** | `src/freegraph/_stategraph.py` | `compile()` 编译期校验 |
| **新增 · 测试** | `tests/persistence/` · `tests/runtime/test_b14f1_*.py` · `tests/facade/test_b14f1_*.py` · `tests/contracts/test_b14f1_contracts.py` · `tests/differential/test_b14f1_checkpoint_parity.py` | 见上 |
| **修改 · 冻结断言** | `tests/runtime/test_interrupt_checkpoint.py` · `tests/facade/test_compile_validation.py` · `tests/facade/test_compiled_graph.py` · `tests/differential/parity_probe.py` | R-1 / R-2 / R-5 |
| **修改 · demo** | `harness/demo/graph_core.py` · `harness/demo/README.md` | FR-027 |
| **新增 · 人工验收** | `harness/verification/B14F1/manual-verification.md`（可选 `acceptance.py`） | FR-026 |
| **修改 · 文档** | `README.md` 的 `Checkpointer` 行 + 边界段 | R-5 |
| **核对 · 零改动** | `src/freegraph/contracts/**` · `src/freegraph/graph.py` · `src/freegraph/runtime/__init__.py` · `pyproject.toml` | L1 / 门面 / `runtime.__all__` / 依赖声明 |

---

## Phase 0: Research（摘要 · 详见 [research.md](./research.md)）

| # | 决策 | 结论 |
|---|---|---|
| **D-01** | L4 包结构 | `persistence/{__init__,_types,memory}.py`；只 import L1 + stdlib；门面不转出 |
| **D-02** | 存储模型 | 每 `thread_id` 一份 `_ThreadStore`：`snapshots: dict[id, _StoredCheckpoint]` + 有序 id 列表 + `writes: dict[id, dict[(task_id, idx), _StoredWrite]]`；快照 / 写入分层 |
| **D-03** | checkpoint id | 每线程单调递增 32 位零填充十进制字符串（`f"{n:032d}"`）；字典序 == 数值序；X-01 |
| **D-04** | 版本命名空间 | `get_next_version` 返回 `int+1`；调度版本原样存取；X-02 |
| **D-05** | 读侧载体 | `CheckpointTuple` 恰好 3 字段（用户确认 A）；`snapshot` 是 L1 `StateSnapshot` |
| **D-06** | 写入语义 | `put` 返回带新 id 的 `RunConfig`；`put_writes` 目标由 `configurable["checkpoint_id"]` 指定（缺 key ⇒ `KeyError`）；去重键 `(task_id, WRITES_IDX_MAP.get(channel, idx))`（普通跨调用同 idx 首次、保留最后且同调用内覆盖）；`.pending_writes` 按 `(task_path, task_id, idx)` 升序；`list(None)` 线程按**插入序** |
| **D-07** | 无 `thread_id` | 运行期跳过落盘；直接调用 saver ⇒ `ValueError`（用户确认 A · X-03） |
| **D-08** | 每轮快照策略 | 初始惰性写；挂起写计入该轮；`interrupt_after` 代替该轮；首轮前 `interrupt_before` 兼作初始；空轮不写（用户确认 A） |
| **D-09** | 真异常 + 中断 | L2 私有 contextvar 收集该轮中断；`_run_graph_loop` 先 `put_writes`（显式 round-start checkpoint id）再原样 `raise`；不碰异常字段 |
| **D-10** | span `checkpoint_id` | `_run_round` 增 keyword-only `checkpoint_id`；从初始 / 上一轮 `put` 的返回 config 取；无 saver ⇒ `None` |
| **D-11** | 事件数据源 | `on_checkpoint` 在锁外调用；深拷贝；异常吞掉；`list()` 同源（用户确认 A） |
| **D-12** | `context` / config | `snapshot.config` 只承载 `thread_id` + `configurable["checkpoint_id"]`；`context=None`；不复制 metadata/tags；不写其它 configurable 键 |
| **D-13** | 编译期校验 | L3 私有 `_validate_checkpointer`，用 L1 `runtime_checkable` 协议；`None` / `True` / `False` / 协议实例；其它 `TypeError`；**运行期不再判 `isinstance`** |
| **D-14** | 失败信号 | 内置 `TypeError` / `ValueError` / `KeyError`（`put_writes` 缺 `checkpoint_id` 逐字上游）；不新增 L1 异常；深拷贝失败原样传播 |
| **D-15** | 运行期归一化 | `effective_checkpointer` **只**归一 `None` / `True` / `False` / 缺失/空 `thread_id` ⇒ `None`；**MUST NOT** 判 `isinstance`（保留 L2 测试桩与差分探针） |
| **D-16** | 差分 / 基线 | 新 `tests/differential/test_b14f1_checkpoint_parity.py`；上游缺席 skip；基线 2111 passed / 8 skipped |

---

## Phase 1: Design（摘要）

- **Data model**：[data-model.md](./data-model.md) —— `MemorySaver` / `_ThreadStore` / `_StoredCheckpoint` /
  `_StoredWrite` / `CheckpointTuple` / `CheckpointId` / `StateSnapshot`（消费）/ `PendingWrite` /
  `SchedulerLedger` 的字段、不变量、生命周期与状态转换。
- **Contracts**：
  - [memory-saver-contract.md](./contracts/memory-saver-contract.md) —— L4 公开面、`CheckpointTuple`、
    8 方法、存储 / 锁 / 深拷贝 / 失败信号、编译期校验。
  - [checkpoint-persistence-contract.md](./contracts/checkpoint-persistence-contract.md) —— 运行期写盘时机、
    快照 8 字段组装、pending writes、静态 / fan-out / 屏障、真异常 + 中断、span `checkpoint_id`、
    `context` 不持久化、`checkpoints` 数据源。
  - [upstream-parity.md](./contracts/upstream-parity.md) —— P-01…P-21 / D-01…D-15 / X-01…X-08 的
    evidence 与判词。
- **Quickstart**：[quickstart.md](./quickstart.md) —— 可执行的 **15 组**验证场景（§0 前置条件 +
  §1–§15：快照计数 / 写入取回 / 隔离 / 协议 / 恢复 / 静态挂起 / fan-out / 屏障 / 真异常 + 中断 /
  span / 编译期 / `on_checkpoint` / `context` / 差分 / demo + 人工验收 / 全量回归）。

---

## Risks & Registrations

| # | 风险 | 影响 | 缓解 |
|---|---|---|---|
| **K-1** | 运行期接线改到 `_run_graph_loop` / `_run_round` 的既有控制流 | 可能影响 B7F1 / B10F1 / B13F1 的冻结语义 | 只增 keyword-only 参数（缺省不改既有调用）；快照写入全部 `if checkpointer is not None` 守卫；差分 + 全量回归 |
| **K-2** | 「真异常 + 中断」收集改变异常时序 | 真异常类型 / identity / 消息被改 | 用 L2 私有 contextvar；不碰异常对象；SC-018 断言 identity / 类型 / 消息不变 |
| **K-3** | F-10 完成快照与每轮快照重复 | SC-015 红 | `static_resume` 的最后一轮跳过每轮 `put`，由 `_clear_static_suspension` 写一次；测试断言重复次数 0 |
| **K-4** | `snapshot.config` 的 `configurable` 键选择 | B15F1 / B16F1 取快照时行为不一致 | 按上游 `InMemorySaver.put` 的最小返回形态：只含 `thread_id` + `checkpoint_id`；contract 写死 |
| **K-5** | 冻结测试必红（R-1 / R-2 / R-5） | CI 红 | 实施前先改测试（拆分而不删）；每改一处跑对应测试 |
| **K-6** | 差分探针上游缺席 | D-01…D-15 skip | `pytest.importorskip("langgraph")`；CI Linux 全量档真跑；缺上游不判失败 |
| **K-7** | 行数超预算 | 范围登记 | 实施期实测；R-7 如实登记；**不**削减判据 |
| **K-8** | `MemorySaver` 深拷贝不可拷贝对象 | 注入 checkpointer 时新增异常 | 原异常传播；SC-005 明确「可深拷贝载荷」；文档写明 |
| **K-9** | `put_writes` 改为显式 `checkpoint_id` 后，既有 `_write_suspend` / `_resume_graph` 仍传裸 `run_config` | `KeyError` / 写错 checkpoint | 实施时同步改：`_write_suspend` 捕获 `put` 返回 config；`_resume_graph` 复用 `history.snapshot.config`；`put_error_interrupts` 用 round-start id（T046 / T057） |

---

## Green Baseline & Red List（宪法 v1.11.0 的基线义务）

### 基线（**2026-11-22 · 实施前实跑**）

```text
.venv/bin/python -m pytest -q --tb=no
⇒ 2111 passed, 8 skipped in 167.45s
```

### 变红清单（**实施前 MUST 用沙箱实测补全** · 宪法 v1.11.0）

> ⚠️ **不得只凭推理**：实施前 MUST 按本 feature 的落地形态（加 `_validate_checkpointer` +
> 每轮 `put` + 运行期归一化）改动源码、跑全量测试，把实际变红项逐条登记到本表
> （带 `文件:行号` + 变红原因）。下列 **13** 项为**已知必红**，实测若发现新增项 MUST 追加。

| # | 测试 | 原因 | 处置 |
|---|---|---|---|
| **RED-1** | `tests/facade/test_compile_validation.py::test_nv5_non_conforming_checkpointer_and_store_compile` | 本 feature 后非法 checkpointer ⇒ `TypeError` | **拆分而不删**：拆成「checkpointer 非法 ⇒ TypeError」+「store 非法 ⇒ 接受 + 1 warning」 |
| **RED-2** | `tests/facade/test_compiled_graph.py::test_non_store_objects_are_accepted` | 同上 | **拆分而不删**：非法 store 接受；非法 checkpointer 改断言 `TypeError` |
| **RED-3** | `tests/facade/test_compiled_graph.py::test_readme_states_store_and_checkpointer_boundaries` | README 文本更新（R-5） | 断言改为新文本（**不是**放宽） |
| **RED-4** | `tests/differential/parity_probe.py` 的 D-77 | 编译期校验落地 | 判词 `DIFF` → `SAME`；理由改为「两侧都 `TypeError`（B7F2 X-4 消解）」 |
| **RED-5** | `tests/runtime/test_interrupt_checkpoint.py::test_the_runtime_never_imports_a_saver_implementation` | 新增 L4 `MemorySaver` | **拆分而不删**：保留「`runtime/**` 零 saver + 不 import `persistence`」；新增「`persistence/memory.py` 有 `MemorySaver`」 |
| **RED-6** | `tests/runtime/test_acceptance_script.py` 中依赖 demo README / `graph_core.py` 的文本断言 | FR-027 更新 | 同步断言（**不是**放宽）；`graph_core.py` 退出码仍须 0 |
| **RED-7** | `tests/facade/test_invoke_interrupt.py` 的 docstring（若实施期选择同步） | 旧文本「`src/**` 零 saver」已过期 | 只改 docstring（**不加**判据） |
| **RED-8** | `tests/facade/test_compiled_graph.py::test_injection_identities_are_preserved` | `SENTINEL_CHECKPOINTER = object()` 被编译期校验拒绝 | **拆分而不删**：checkpointer 用合法 dummy saver（或单独断言 `TypeError`）；其余注入项 identity 保留 |
| **RED-9** | `tests/facade/test_compiled_graph.py::test_all_six_keywords_are_readable` | 同上 | 同上（checkpointer 用合法 dummy saver） |
| **RED-10** | `tests/facade/test_compiled_graph.py::test_non_store_injections_emit_zero_warnings[checkpointer]` | 参数化中的 `object()` 被拒 | 该参数改用合法 dummy saver，或把 checkpointer 从参数化中拆出 |
| **RED-11** | `tests/facade/test_invoke_interrupt.py::test_resume_re_runs_the_interrupted_node` | facade `StubCheckpointer` 只实现 3 方法，编译期拒绝 | 扩展 `_invoke_support.StubCheckpointer` 到 8 方法（其余 5 个 no-op / `NotImplementedError`） |
| **RED-12** | `tests/runtime/test_static_interrupt.py::test_ordinary_completion_does_not_write_a_static_completion_snapshot` | 新增每轮 `put` 后 `"put" not in stub.calls` 必红 | 改为「`put` 次数 == 实际执行轮数 + 1」+「无 F-10 完成快照标记」 |
| **RED-13** | `tests/facade/test_invoke_interrupt.py::test_resume_re_runs_the_interrupted_node` | 原用例未传 `thread_id`；B14F1 的运行期归一化在无 `thread_id` 时跳过 saver ⇒ `checkpointer_required` 必红 | 更新用例：两次 `invoke` 传同一 `RunConfig(thread_id=...)`（**保留原恢复断言，不放宽**） |

> ⚠️ 除上述 **13** 处，**其余测试 MUST 保持绿**。实施期若发现新的必红冻结断言 ⇒
> MUST 按「拆分而不删 + 判据只可更严」登记，**MUST NOT** 写永久红的 CI。

---

## Complexity Tracking

> **本 feature 无宪法门禁违规** ⇒ 无需例外论证。以下为**范围 / 复杂度登记**（非违规）：

| 项 | 说明 | 处置 |
|---|---|---|
| 新增 L4 包 | `persistence/` 在层注册表已登记（B3F1），G25 零改动 | 直接新增目录；`__all__` 只 3 个符号 |
| 运行期接缝 | `_run_graph_loop` / `_run_round` 的私有扩展 | keyword-only 缺省参数；contextvar 收集错误轮中断 |
| 新增测试目录 | `tests/persistence/` | 与 `tests/runtime` / `tests/facade` 并列；无新门禁 |
| 差分场景 | D-01…D-15 | 新文件；上游缺席 skip；不改既有场景 |

---

## Implementation Sequencing（供 `/speckit.tasks` 展开）

| 阶段 | 内容 | 产出 |
|---|---|---|
| **P0 · 冻结断言预修** | R-1 / R-2 / R-5 / R-9…R-11 的测试拆分（**逻辑前置**：先明确红线再落源码；tasks 中与 Foundational 同批执行，不要求物理排在 L4 实现之前） | RED-1…RED-13 的测试改动 |
| **P1 · L4 包** | `_types.py` → `memory.py` → `__init__.py` | `CheckpointTuple` + `MemorySaver` + 别名 |
| **P2 · L4 单测** | 协议 / 快照 / 写入（显式 id + 上游去重/排序）/ 列表 / 删除 / 版本 / 隔离 / 深拷贝 / 并发 / 失败信号 | `tests/persistence/*` |
| **P3 · 运行期归一化** | `runtime/_checkpoint.py` + `run_graph` 的 `effective_checkpointer` | 只归一 `None` / `True` / `False` / 无 `thread_id`；**不判 `isinstance`** |
| **P4 · 初始 / 每轮快照** | `_run_graph_loop` 的初始惰性写 + 每轮写 + `interrupt_after` 代替 | `test_b14f1_step_snapshots.py` |
| **P5 · 恢复 / 静态 / F-10** | `_first_graph` / `_resume_graph` 传初始 id；`static_resume` 跳过最后一轮；**`put_writes` 用显式 checkpoint id** | `test_b14f1_resume.py` |
| **P6 · 真异常 + 中断** | contextvar 收集 + `put_writes`（round-start checkpoint id）+ 原样抛 | `test_b14f1_error_interrupts.py` |
| **P7 · span `checkpoint_id`** | `_run_round` 的 keyword-only 参数 + `start_node_span` | `test_b14f1_spans.py` |
| **P8 · 编译期校验** | `_stategraph._validate_checkpointer` | `test_b14f1_compile_validation.py` |
| **P9 · fan-out / 屏障** | 原样存取 + 多 task_id | `test_b14f1_fanout_barrier.py` |
| **P10 · 差分** | D-01…D-15 + D-77 更新 | `test_b14f1_checkpoint_parity.py` |
| **P11 · demo / 文档** | `graph_core.py` 硬断言 · `README` · `harness/demo/README.md` | FR-027 / SC-023 |
| **P12 · 人工验收** | `manual-verification.md`（恢复侧实测） | FR-026 / SC-022 |
| **P13 · 全量回归 / 门禁** | `pytest -q` · G25 / G7 / G8 / G16 / G18 / G19 | 全绿 + 行数实测 |

---

## Notes

- **唯一权威**：需求与判据以 [spec.md](./spec.md) 为准；本 plan 只承接，若冲突以 spec 为准并回修本 plan。
- **上游锚点**：`langgraph` **1.2.11**（2026-11-22 取证）；换版本 MUST 重新核实全部行号。
- **零第三方**：生产代码只用标准库；`langgraph` 只在差分测试侧。
- **L4 边界**：`persistence` 只 import L1 + stdlib；`runtime/**` 通过鸭子类型调用 checkpointer，
  **MUST NOT** import `freegraph.persistence`；门面 **MUST NOT** 转出 `MemorySaver`。
- **运行期归一化**：`effective_checkpointer` **只**归一 `None` / `True` / `False` / 缺失/空
  `thread_id`；**MUST NOT** 判 `isinstance(..., Checkpointer)`（协议校验只在编译期）。
- **不伪造**：`stream(checkpoints)` 的消费端未接线前，**MUST NOT** 产生伪造 checkpoint 事件。
- **不越界**：不实现 `SqliteSaver` / `get_state` / `Time Travel` / `Store` / Postgres / async。
- **文档纪律**：`README.md` 只更新 `Checkpointer` 行与边界段，**不新增**兼容矩阵行
  （矩阵只覆盖 L1 + 门面；`MemorySaver` / `InMemorySaver` / `CheckpointTuple` 的 3 行按
  spec **D-07** 由 **B24F1 / B25F1** 定稿）。
- **人工验证目录名**：按 `harness/verification/README.md` 的既有约定使用
  `harness/verification/B14F1/`（`<feature>` = feature ID）；spec 已同步为同一路径。

---

# 2026-12-07 增量：十三法真实现 + `finished` 载荷 + DeltaChannel 快照面

> **性质**：**增量修订**（拆分而不删）—— 上文 2026-11-22 基线**全部保留**，本节只
> **新增 / 订正**增量部分。**冲突时以 spec 的增量节为准**。
> **规范性来源**：`spec.md` 的 `## 2026-12-07 B14F1 十三法真实现 + finished 载荷（增量）`
> （裁定 14…18 · FR-101…FR-120 · SC-101…SC-112 · X-09…X-13 · P-22…P-30 · D-16…D-27 ·
> I-1…I-10 · **R-1…R-13 回溯义务** · **L-1…L-4 当前限制**）。
> **上游取证**：`langgraph 1.2.11` · **2026-12-07 重新实测**（⚠️ 订正了 COMPAT :279 的
> 「2026-12-04 实测订正」——那批号是错的 · 见 §增量 §0.1 与 IR-1）。
>
> ⚠️ **编号防撞名**：本节用 **IR-n**（增量登记项）/ **D-21…D-30**（增量 research 决策）/
> **K-10…K-14**（增量风险）/ **RED-14…RED-17**（增量变红）/ **P14…P21**（增量阶段）。
> 上文的 `R-1…R-12`（登记项）与 `D-01…D-20`（research）是 **2026-11-22 基线**的编号，
> 与 spec 的 `R-1…R-13`（回溯义务表）**不同源** ⇒ 引用时 MUST 带文件与节名限定。

## 增量 Summary

把 `MemorySaver` 的**六个过渡 stub 全部移除**（`delete_for_runs` / `copy_thread` / `get` /
`prune` / `get_delta_channel_history` / `with_allowlist`），按**实现来源分两档**落地：

| 档 | 方法 | 口径 | 判词 |
|---|---|---|---|
| **甲 · 上游同构** | `get` · `with_allowlist` · `get_delta_channel_history` · `config_specs`（维持 `[]`） | 与上游行为面逐字同构 | **SAME** |
| **乙 · 自研真实现** | `delete_for_runs` · `copy_thread` · `prune` | 按上游 **docstring 语义规格**自研（上游 `InMemorySaver` **未覆写** · 基类只 `raise NotImplementedError`） | **DIFF · 上游无实现**（X-09） |

另交付：① `finished` 载荷**透明存取**（saver 不解释 · 往返相等 · 语义消费归 B28F1）；
② DeltaChannel 快照面的 **L4 可交付三件**（读侧 + `_DeltaSnapshot` blob 载体 + 回放原语）；
③ 十三法返回类型的 `Any` 占位**收紧**（走契约修订 · `TYPE_CHECKING` 守卫）。

**不交付**（各有 v1 owner · ⚠️ **没有「留给 v2」的 runtime 项**）：`ns` 载体（B27F1）·
async 十法（B30F1）· `task_id` / `run_id` 行为（B16F1）· `finished` 语义消费（B28F1）·
DeltaChannel 写侧时机与通道识别（B7F1 余量 / B27F1 + B5F1 补做）· `SqliteSaver`（B15F1 · **零改动**）。

---

## 增量 Technical Context（与基线的差异）

| 项 | 基线（2026-11-22） | **增量（2026-12-07）** |
|---|---|---|
| 协议方法集 | **8** 方法 | **13** 方法（B2F1 增量 2026-12-04 已冻结）· **无 stub** |
| L1 `protocols.py` | 零改动 | **修改**：返回类型收紧 + `from __future__ import annotations` + `TYPE_CHECKING` 守卫 |
| L1 新增符号 | 零 | `_DeltaSnapshot`（**单字段冻结数据类** · 住 L1 · **不进 `__all__`** · 下划线前缀） |
| 存储 | `thread_id` 分区快照 + 写入 | **+ `scheduler["delta_channels"]` 只读判定**（写入方 = L3 · 见 D-24） |
| 测试侧 | `langgraph==1.2.11` 差分 | 同 + **saver 级双层对跑**（判词分流 · 假 SAME == 0） |
| 零依赖红线 | `dependencies = []` | **不变**（真实现路径零第三方 import · AST / `sys.modules` 门禁） |

**新增技术约束**：

| 约束 | spec 条目 |
|---|---|
| L4 MUST NOT import L2 / L3（DeltaChannel 回放原语的 reducer **由调用方传入**） | FR-114 · G25 |
| `_DeltaSnapshot` 住 **L1**（L3 / L4 均只依赖 L1 ⇒ 唯一合规落点） | FR-113 |
| `MemorySaver` 构造签名 / `persistence.__all__` **零变更** | FR-118 · SC-112 |
| `SqliteSaver` **零改动**（B15F1） | SC-112 |
| async **零实现**（B30F1） | 裁定 18 · I-4 |
| saver MUST NOT 解释 `finished`；MUST NOT 新增 `finished` 查询面 | FR-110 / FR-112 |
| `prune` 的 DeltaChannel 跳过按 `scheduler["delta_channels"]` 判定；**键缺席 ⇒ 整体跳过** | FR-107 · SC-104 |
| Beta 面锚点（`DeltaChannel` / `get_delta_channel_history` / `DeltaChannelHistory` / `counters_since_delta_snapshot`）换版本 MUST 重核实 | FR-116 · DR-7 |

---

## 增量 Constitution Check

*GATE: 破冻结面的 feature MUST 先过本节。*

| 宪法条款 | 增量落点 | 状态 |
|---|---|---|
| **原则 I · 零 LangSmith** / **v1.7.0 + v1.17.0 零依赖发行元数据** | 真实现路径零第三方 import；`dependencies = []` 不变；`[otlp]` 仍是唯一具名例外 ⇒ 本增量**不新增** extra | ✅ 通过 |
| **原则 II · 内核纯净** | L4 仍只 import L1 + stdlib；DeltaChannel 回放原语**不 import L2**（reducer 参数注入） | ✅ 通过 |
| **原则 VII · 职责边界** | saver 只做存取；`finished` 语义消费指名 B28F1；DeltaChannel 写侧指名 L3 owner | ✅ 通过 |
| **原则 VIII · 证据与术语** | 全部锚点 **2026-12-07 重测**；订正 COMPAT :279 的错误订正；判词分流**禁止假 SAME**（X-13 明列） | ✅ 通过 |
| **原则 XI · 上游优先（逐字 · 含怪癖 · 不抄依赖）** | 甲档逐字同构；乙档**如实登记 X-09「上游无实现」**（**不是**假装同构）；`_DeltaSnapshot` **不抄**上游 `langgraph.checkpoint.serde` 依赖 ⇒ 自写单字段数据类 | ✅ 通过（含已登记偏离 X-09…X-13） |
| **原则 XII · 最优设计优先** | `scheduler` 账本加性增键（**不自创持久化载体** · 合裁定 8）；`_DeltaSnapshot` 住 L1（**唯一合规落点**） | ✅ 通过 |
| **v1.8.0 · 跨 feature 承接接线通则** | I-1…I-10 逐条接线；**零新增门禁编号**；**零放宽判据** | ✅ 通过 |
| **v1.11.0 · 判据级追溯 + 冻结断言清单实测化** | 变红清单 **RED-14…RED-17 由沙箱实测得出**（见下节 · 非推理） | ✅ 通过 |
| **v1.0 圆满定义**（发起者 2026-11-26 · v2 取消） | 六法真实现 ⇒ 数据**可被取回**；读侧能力 ⇒ **可导出**；无「留给 v2」项 | ✅ 通过 |

### 增量登记项（**IR** · 与基线 R-n 不同源）

| # | 类别 | 内容 | 处置 | 追认 |
|---|---|---|---|---|
| **IR-1** | **文档事实订正（COMPAT 行号）** | `COMPAT.md:279`「2026-12-04 实测订正」给出的 `:219/:227/:374/:582/:713/:320/:331/:350/:692` **与实装 1.2.11 不符**；被它「订正」掉的 `:46` 行锚点 `:355,374,398,607,742` **反而正确**。2026-12-07 重测真值：`config_specs :241` · `get :250` · `get_tuple :262` · `list :277` · `put :301` · `put_writes :324` · `delete_thread :344` · `delete_for_runs :355` · `copy_thread :374` · `prune :398` · `get_delta_channel_history :607` · `get_next_version :721` · `with_allowlist :742` | **同批回改** `COMPAT.md:279` 的订正段 + `Checkpointer` 机读行 `:175` 的行号列 + `src/freegraph/contracts/protocols.py` docstring 的内联行号（`:219/:227/:374/:582/:713`）⇒ ⚠️ `Store` 机读行**有逐字 baseline 断言**（`tests/contracts/test_b24f1_compat.py:139-173`）⇒ **MUST NOT 动** | **不需要**（事实订正 · 非判据放宽） |
| **IR-2** | **破 L1 冻结面（返回类型收紧）** | `protocols.py` 的十三法返回类型 `Any` → 具体 ⇒ 触碰 **L1**（G7 / G8） | 走 **v1.8.0 全程序**：① 契约修订（**不是**就地改型）② `from __future__ import annotations` + `TYPE_CHECKING` 守卫（L1 **不**运行期 import L4）③ `tests/contracts/test_protocols.py` **同批** ④ COMPAT 判据核对 ⑤ 承接义务 ① 全量扫描。**只收紧 / 等价** ⇒ 调用方零破坏 | **需要**（spec 裁定 17 / 增量 Q5 = A 已拍板 = 发起者追认） |
| **IR-3** | **破「上游同构」判据（三法自研）** | 上游 `InMemorySaver` 对 `delete_for_runs` / `copy_thread` / `prune` **无实现** ⇒ freegraph 给真实现 = 与上游分叉 | 登记 **X-09**（`DIFF · 上游无实现` · **非「更严」** —— 上游是能力缺位）；判词按实现来源分流；**MUST NOT** 记假 SAME | **需要**（spec 裁定 14 / 增量 Q1 = A = 发起者追认） |
| **IR-4** | **freegraph 自创语义（上游无对位）** | `copy_thread(source, source)` 取**无操作** —— 上游恒抛异常、**走不到此分支** | 登记 **X-13**；差分新增 **D-22′** 判词 `DIFF · 上游无对位`；SC-103 加「快照数变化 == 0」 | **需要**（spec 增量 Q3 = A） |
| **IR-5** | **跨 feature 接线（写侧未到位）** | `scheduler["delta_channels"]` 键 / `metadata["run_id"]` / `_DeltaSnapshot` blob 写入 **均无写入方** | 按 spec **L-1…L-4** 登记「当前限制 + 判据生效条件」；**保守缺省**（键缺席 ⇒ `prune` 整体跳过 · 不静默裁剪）；**MUST NOT** 为凑判据越界实现写侧 | **不需要**（能力边界 · 非偏离；owner 均为 v1 feature） |
| **IR-6** | **`acceptance.py` 同批同步（承接义务 ②）** | `harness/verification/B14F1/acceptance.py::v1_protocol`（:85-100）**只检查 8 个方法名** ⇒ 不会红但**漏检**五新方法 | 同批扩到 **13** 个方法 + 新增六法的真实现断言（SC-101…SC-112）+ 覆盖率基线处置；`manual-verification.md` 追加增量段 | **不需要**（承接义务 ② · B7F1 教训：不同步会腐烂） |
| **IR-7** | **测试夹具的措辞过期** | `tests/contracts/fixtures/external_impl.py`（:92-121）与 `tests/facade/_compiled_support.py`（:50-90）的 docstring 写「过渡 stub · 真实现归 B14F1」⇒ 本增量后**过期** | **只改 docstring**（夹具本身是「模拟外部实现」的桩，**不是** `MemorySaver` ⇒ 判据不变、**MUST NOT** 改成真实现） | **不需要**（文档事实订正） |
| **IR-8** | **mypy 静态检查在 CI 可能真跑** | `tests/contracts/test_protocols.py::test_mypy_strict_accepts_the_fixture`（:410-）本机 **skip**（未装 mypy）⇒ **CI 若装 mypy 则会真跑**；收紧返回类型 + `TYPE_CHECKING` 后夹具注解可能不过 `--strict` | 实施期 MUST 在**装了 mypy 的环境**验一次；不过则同批更新夹具注解（**MUST NOT** 加 `# type: ignore` 糊弄 · **MUST NOT** 放宽判据） | **待定**（实测后登记） |

### 增量设计后复核（Phase 1 后）

- **L4 依赖方向**：`persistence/**` 仍只 import `freegraph.contracts` + stdlib ⇒ **G25 预期绿**；
  DeltaChannel 回放原语的 reducer 由**调用方传入** ⇒ L4 → L2 依赖边数 **0**。
- **L1 改动面**：`protocols.py` 返回类型收紧（IR-2）+ `_DeltaSnapshot`（**下划线前缀 · 不进 `__all__`**）
  ⇒ `contracts.__all__` 符号数 **27 不变**（承接义务 ③ 的现行口径）。
- **`runtime_checkable` 安全性（沙箱实测）**：`from __future__ import annotations` + `TYPE_CHECKING`
  **不破坏** isinstance（实测 `True` / `False` 正确）；CPython **3.11.16 无 `__protocol_attrs__`**
  ⇒ `test_protocols._protocol_methods` 走 **`vars()` 兜底路径** ⇒ **注解变更不影响冻结方法集断言**。
- **`get_type_hints` 消费点**：`runtime/schema.py` 只用于 **state schema**（TypedDict / dataclass）
  ⇒ **不碰** protocols ⇒ 不受 `__future__` 影响。
- **冻结面零改动**：`MemorySaver` 构造签名 · `persistence.__all__`（3 符号）· `SqliteSaver` ·
  `runtime.__all__`（32）· `superstep.__all__` · `SchedulerState` · `Span` 11 字段 · 门面 10 符号。
- **测试基线**：见「增量 Green Baseline & Red List」。

---

## 增量 Project Structure（新增 / 修改 / 核对）

```text
src/freegraph/
├── contracts/                       # L1 · 修改（IR-2 / FR-113）
│   ├── protocols.py                 # 修改：返回类型收紧 + __future__ + TYPE_CHECKING + 行号订正
│   └── _delta.py                     # 新增：_DeltaSnapshot 单字段冻结数据类（不进 __all__ · 落点已拍板）
├── persistence/                     # L4 · 修改
│   ├── memory.py                    # 修改：六 stub → 真实现（裁定 14 逐方法）
│   ├── _delta_replay.py（新增可选） # 回放原语（reducer 参数注入 · 零 L2 import）
│   └── sqlite.py                    # 核对：零改动（B15F1）
└── runtime/                         # L2 · 核对（本增量零改动）

tests/
├── contracts/
│   ├── test_protocols.py            # 修改：返回类型断言 + 十三方法集恒绿（IR-2 / IR-8）
│   ├── test_b14f1_contracts.py      # 修改：补五新方法 + _DeltaSnapshot 不进 __all__
│   ├── test_b16f1_contracts.py      # 修改：RED-14（拆分而不删）
│   └── fixtures/external_impl.py    # 修改：docstring 订正（IR-7）
├── persistence/
│   ├── test_memory_saver.py         # 修改：六法真实现的行为断言
│   └── test_delta_replay.py         # 新增：回放原语 + _DeltaSnapshot 载体
├── runtime/
│   ├── test_compiled_graph_increment.py  # 修改：RED-15（拆分而不删）
│   └── test_b14f1_finished_payload.py    # 新增：finished 往返相等（FR-110 / SC-107）
├── differential/
│   ├── test_b14f1_checkpoint_parity.py   # 修改：D-16…D-27
│   └── parity_probe.py                    # 修改：saver 级对跑（可选字段 · 既有 15 场景逐字不变）
└── （零 import 门禁）AST / sys.modules 覆盖新增真实现路径（FR-120）

COMPAT.md                            # 修改：IR-1 + B14F1 行 :46 + 串行步 9 :94 + 功能域 D 行 :249
specs/b5f1-channels/contracts/channel-contract.md  # 修改：§8.12 I-8-3 回填（R-3）
harness/verification/B14F1/          # 修改：acceptance.py（IR-6）+ manual-verification.md
harness/features/README.md           # 修改：下游登记（R-12）
```

---

## 增量 Phase 0: Research（D-21…D-30 · 详见 [research.md](./research.md) 增量节）

| # | 决策 | 结论 |
|---|---|---|
| **D-21** | 三法自研的语义依据 | 上游 docstring 即**语义规格**：`copy_thread` 的**完整父链**硬要求（`base/__init__.py:388-396`）· `prune` 的 `keep_latest` / `delete` 两策略 + **三条 `DeltaChannel` 安全策略**（`:413-435`）· `delete_for_runs` 的 run 关联（`CheckpointMetadata.run_id` · `:60-61`）⇒ 有依据、非凭空 |
| **D-22** | `prune` 的 DeltaChannel 安全策略取哪条 | 取**第三条**「跳过使用了 `DeltaChannel` 的线程」—— 第一/二条需要「快照点」与「重写 blob」能力，而**写侧未接线**（L-1）⇒ 只有第三条可独立成立 |
| **D-23** | `_DeltaSnapshot` 的落点 | **L1** `freegraph.contracts` —— L3 / L4 均只依赖 L1（层注册表）⇒ **唯一合规落点**；上游同位物住 `checkpoint/serde/types.py`（checkpoint 层）⇒ **同层同位**；单字段冻结数据类 · **不进 `__all__`** |
| **D-24** | `prune` 跳过判定的数据载体 | **`metadata["scheduler"]` 加性增键 `delta_channels`**（第二轮 Q1 = A）—— 合裁定 8「不自创持久化载体」；L3 写入 / saver 只读 / **键缺席 ⇒ 整体跳过**；上游同位物 = `counters_since_delta_snapshot`（`base/__init__.py:62-81`） |
| **D-25** | `get` 的返回对位物 | **`StateSnapshot \| None`**（第二轮 Q2 = A）—— 上游 `Checkpoint` 7 字段（`:93-125`）的逐字段对位：`channel_values`↔`values` · `channel_versions` / `versions_seen`↔`scheduler` · `id`↔`config.configurable["checkpoint_id"]` · `ts`↔`created_at` |
| **D-26** | 返回类型收紧的运行期安全性 | **沙箱实测**：`from __future__ import annotations` + `TYPE_CHECKING` **不破坏** `runtime_checkable` isinstance；CPython 3.11.16 **无 `__protocol_attrs__`** ⇒ 冻结方法集断言走 `vars()` 兜底 ⇒ **注解变更零影响** |
| **D-27** | `copy_thread(source, source)` 的处置 | **无操作**（IR-4 / X-13）—— 字面自复制 ⇒ 父链成环 / 快照翻倍 / id 冲突；报错 ⇒ 与幂等纪律冲突；无操作与「`source` 不存在 ⇒ 无操作」**对称** |
| **D-28** | `with_allowlist` 的等价形态 | **浅克隆 + `self` 早退**（上游 `:743-751` 同构）—— freegraph 无 msgpack serde（X-05 / X-12）⇒ **只交付方法面**；语义效果归 B15F1（L-2）；**MUST NOT 造假效果** |
| **D-29** | 差分测试的组织 | **双层对跑 + 判词分流**：saver 级（十三法逐项）+ 图级（回归 D-01…D-15）；甲档 SAME / 乙档 `DIFF · 上游无实现`；**假 SAME == 0**；`parity_probe.py` 只加**可选字段**（既有 15 场景行为与判词**逐字不变**） |
| **D-30** | 行数与范围 | 增量预算：**实现 ≈ 320 行**（六法 + 回放原语 + `_DeltaSnapshot`）/ **测试 ≈ 520 行**（单测 + D-16…D-27 + 门禁）⇒ 合计 ≈ **840 行**；实施期实测后如实登记（**MUST NOT** 削减判据） |

---

## 增量 Phase 1: Design（摘要）

- **Data model**：[data-model.md](./data-model.md) 增量节 —— `_DeltaSnapshot`（新实体）·
  `DeltaChannelHistory`（契约文档类型）· `scheduler["delta_channels"]`（账本加性键）·
  `MemorySaver` 的**六法行为契约** · `finished` 载荷的**不透明性**不变量。
- **Contracts**：
  - [memory-saver-contract.md](./contracts/memory-saver-contract.md) 增量节 —— 十三法逐个的
    **前置 / 后置 / 失败信号 / 幂等性**；`config_specs` 的 property 纪律（D-26 补记）。
  - [checkpoint-persistence-contract.md](./contracts/checkpoint-persistence-contract.md) 增量节 ——
    `finished` 透明存取 + 版本位上游形状 + `prune` 的保守缺省。
  - [upstream-parity.md](./contracts/upstream-parity.md) 增量节 —— **P-22…P-30** 的 evidence +
    判词 + **2026-12-07 重测行号**。
- **Quickstart**：[quickstart.md](./quickstart.md) 增量节 —— **§16–§21** 可执行验证场景
  （六法行为 / `finished` 往返 / DeltaChannel 载体 / 类型收紧 / 判词分流 / 零依赖门禁）。

---

## 增量 Green Baseline & Red List（宪法 v1.11.0 · **实测得出**）

### 基线（**2026-12-07 · 实施前实跑**）

```text
# 相关子集（本增量的直接受影响面）
.venv/bin/python -m pytest -q --tb=no tests/contracts/ tests/persistence/ tests/facade/
⇒ 1060 passed, 3 skipped in 28.46s

# 验收脚本
.venv/bin/python harness/verification/B14F1/acceptance.py
⇒ 共 48 条断言 · 失败 0 条 · PASS

# 全量（2026-12-07 实跑）
.venv/bin/python -m pytest -q --tb=no
⇒ 2954 passed, 12 skipped in 141.54s
```

> **基线漂移说明**：2026-11-22 基线为 **2111 passed / 8 skipped**；至 2026-12-07 已增至
> **2954 passed / 12 skipped**（+843 / +4）—— 增量来自 B2F1（2026-12-04）· B2F2 / B5F1 /
> B7F1 收官（2026-12-06）等**已交付** feature。**实施后 MUST 回到全绿**（除上游缺席 / 平台
> 档的 skip）；任何新增红项 MUST 按「拆分而不删 + 判据只可更严」登记。

### 增量变红清单（**RED-14…RED-17** · 源码定位 · 沙箱实测待补）

> ⚠️ **方法声明（宪法 v1.11.0）**：下列 **5** 项由 **2026-12-07 源码定位**得出
> （grep + `文件:行号` + 逐条读源码确认断言内容 · 其中 **RED-18 为 analyse 轮复核补登**）；另有**沙箱探针**验证了返回类型收紧的
> **运行期安全性**（见「设计后复核」· 那不是红点清单的取证方法）。
> ⇒ **本表尚未做宪法 v1.11.0 要求的「沙箱实测」**（改源码 → 跑全量 → 看什么红）
> ⇒ MUST 由 **tasks.md 的 T090b** 在实施前补全：**新增项追加**为 RED-19+（RED-18 已被 analyse 轮占用）·
> **未变红项说明原因** · **MUST NOT** 以「实现期再说」放过。

| # | 测试 / 工件 | 实测位置 | 变红原因 | 处置 |
|---|---|---|---|---|
| **RED-14** | `tests/contracts/test_b16f1_contracts.py::test_update_state_boundary_symbols_remain_unimplemented` | `:112-118` | 断言 `saver.delete_for_runs([])` / `saver.copy_thread("a","b")` **抛 `NotImplementedError`** ⇒ 真实现后必红 | **拆分而不删**：改为断言「两方法**成功返回 `None`** 且**幂等**」+「归属该 run 的数据被删 / 其它线程不变」（SC-102 / SC-103）；**保留**「方法存在」断言 |
| **RED-15** | `tests/runtime/test_compiled_graph_increment.py::test_memory_saver_new_methods_fail_explicitly` | `:161-184` | 断言 `get` / `prune` / `get_delta_channel_history` / `with_allowlist` **抛 `NotImplementedError`** ⇒ 真实现后必红（⚠️ `config_specs == []` 那行**保持绿**） | **拆分而不删**：改为「四方法**各有真实现**」（`get` ⇒ `StateSnapshot\|None` · `prune` 两策略 · `get_delta_channel_history` ⇒ `{writes,seed?}` · `with_allowlist` ⇒ `self`/浅克隆）；docstring 的「真实现归 B14F1」**已兑现** ⇒ 改为过去式 |
| **RED-16** | `harness/verification/B14F1/acceptance.py::v1_protocol` | `:85-100` | **不会红**（只查 8 个方法名 ⇒ 名字仍在）但**漏检**五新方法 ⇒ 属**腐烂**而非变红 | **同批扩检**（承接义务 ② / IR-6）：方法名列表 8 → **13** + 新增六法真实现断言 + SC-101…SC-112 的抽样断言；`manual-verification.md` 追加增量段 |
| **RED-17** | `tests/contracts/test_protocols.py::test_mypy_strict_accepts_the_fixture` | `:410-`（本机 **skip**） | **CI 若装 mypy 则真跑** ⇒ 收紧返回类型 + `TYPE_CHECKING` 后夹具注解可能不过 `--strict`（IR-8） | 实施期在**装了 mypy 的环境**验一次；不过则同批更新夹具注解（**MUST NOT** `# type: ignore` 糊弄 / **MUST NOT** 放宽判据 · 处置任务 = tasks **T097** 条 ④） |
| **RED-18** | `tests/persistence/test_memory_saver.py::test_delete_for_runs_and_copy_thread_are_not_implemented_in_v1` | `:60-65` | 断言 `delete_for_runs(["r"])` / `copy_thread("a","b")` **抛 `NotImplementedError`** ⇒ T103 / T104 真实现落地后必红（analyse 轮复核补登） | **拆分而不删**：改为断言「两方法**成功返回 `None`** 且**幂等**」；保留「方法存在」断言（同 RED-14 口径 · 处置任务 = tasks **T106**） |

### 实测**保持绿**（MUST NOT 误改）

| 工件 | 实测位置 | 为什么绿 |
|---|---|---|
| `tests/contracts/test_b14f1_contracts.py` 的方法名断言 | `:46-56` | 只断言 `hasattr(Checkpointer, name)` ⇒ **名字不变** ⇒ 绿（补五新方法名是**加严**，非必需） |
| `tests/runtime/test_compiled_graph_increment.py::test_sqlite_saver_new_methods_fail_explicitly` | `:186-` | `SqliteSaver` **零改动**（B15F1）⇒ 仍抛 ⇒ 绿 |
| `…::test_memory_saver_still_satisfies_checkpointer_protocol` | `:139-` | 协议满足性**更强**（无 stub）⇒ 绿 |
| `tests/contracts/fixtures/external_impl.py` 的三法桩 | `:92-121` | 是「**模拟外部实现**」的夹具、**不是** `MemorySaver` ⇒ 桩本身合法 ⇒ 绿（只订正 docstring · IR-7） |
| `tests/facade/_compiled_support.py::_DummyCheckpointer` | `:50-90` | 同上（鸭子类型 dummy · 供 `compile()` 校验用）⇒ 绿（只订正 docstring · IR-7） |
| `tests/differential/test_b14f1_checkpoint_parity.py` 的 D-01…D-15 | 全文 | 图级回归**行为不变** ⇒ 绿（`parity_probe.py` 只加可选字段 · D-29） |

---

## 增量 Risks & Registrations（K-10…K-14）

| # | 风险 | 影响 | 缓解 |
|---|---|---|---|
| **K-10** | 三法自研被误读为「上游同构」 | 判词失真 ⇒ 用测试给自研代码背书（违原则 VIII） | 判词**强制分流**（D-29）；X-09 / X-13 显式登记；差分表**逐行**标注实现来源；**假 SAME == 0** 作硬判据 |
| **K-11** | `prune` 的键缺席路径被实现成「不跳过」 | **静默数据丢失**（上游点名的最差结果） | FR-107 / SC-104 写死「**键缺席 ⇒ 整体跳过**」+「静默丢失事件数 == 0」；单测**必须**覆盖「键缺席」分支 |
| **K-12** | 返回类型收紧波及 `runtime_checkable` / `compile()` | 大量既有测试变红 | **沙箱已实测**（D-26）：3.11.16 走 `vars()` 兜底 ⇒ 不受影响；`config_specs` **MUST 保持 `return []`**（property getter 抛异常会炸 `isinstance` · D-26 补记） |
| **K-13** | L4 为凑 I-8-3 而 import L2 | 撞 G25 / 层注册表（已冻结判据） | 回放原语的 **reducer 由调用方传入**（FR-114）；`_DeltaSnapshot` 住 **L1**（D-23）；G25 门禁 + 零 import 测试双保险 |
| **K-14** | 为让 `seed` / 允许清单「有效果」而越界做写侧 | 撞破第二轮 Q2 已拍板的层边界；`run_id` / async 越界连锁 | **L-1…L-4 显式登记**「当前限制 + 生效条件」；SC-106 明列「制造假效果 == 0」；实现轮**MUST NOT** 补写侧 |

---

## 增量 Implementation Sequencing（P14…P21 · 供 `/speckit.tasks` 展开）

| 阶段 | 内容 | 产出 | 判据 |
|---|---|---|---|
| **P14a · 沙箱实测补全红点** | **T090b**：沙箱副本改源码 → 跑全量 → 实际变红项入清单（宪法 v1.11.0 · **MUST NOT 只凭推理**） | 红点表补全（RED-19+ 若有） | 宪法 v1.11.0 |
| **P14 · 冻结断言预修** | RED-14 / RED-15 的测试拆分（**逻辑前置**：先明确红线） | 两处测试改动（拆分而不删） | SC-102 / SC-103 |
| **P15 · L1 契约修订** | `_DeltaSnapshot` 数据类 + `protocols.py` 返回类型收紧 + `__future__` / `TYPE_CHECKING` + **行号订正**（IR-1 / IR-2） | `contracts/_delta.py`（**落点已拍板**）· `protocols.py` | SC-109 / SC-110 · 十三方法集恒绿 |
| **P16 · 甲档三法** | `get`（`StateSnapshot\|None`）· `with_allowlist`（`self` 早退 + 浅克隆）· `get_delta_channel_history`（父链走查 · `{writes,seed?}`） | `memory.py` | SC-101 / SC-105 / SC-106 |
| **P17 · 乙档三法** | `delete_for_runs`（按 `metadata["run_id"]`）· `copy_thread`（**完整父链** + 同线程无操作）· `prune`（两策略 + `delta_channels` 判定 + **键缺席整体跳过**） | `memory.py` | SC-102 / SC-103 / SC-104 |
| **P18 · DeltaChannel 面** | `_DeltaSnapshot` 载体接线 + 回放原语（reducer 注入 · 零 L2 import） | `persistence/_delta_replay.py`（可选拆分） | SC-109 · FR-113 / FR-114 |
| **P19 · `finished` 存取** | 往返相等的**断言与文档**（⚠️ **零代码改动预期** —— `put`/`get_tuple` 已透明存取；本阶段主要是**测试 + 契约登记**） | `tests/runtime/test_b14f1_finished_payload.py` | SC-107 / SC-108 |
| **P20 · 差分 + 门禁** | D-16…D-27（判词分流）+ `parity_probe.py` 可选字段 + 零 import 门禁扩展 | 差分文件 + 门禁 | SC-111 / SC-112 · **假 SAME == 0** |
| **P21 · 文档同批** | `COMPAT.md`（IR-1 + :46 + :94 + :249）· `channel-contract.md §8.12`（R-3）· `acceptance.py` + `manual-verification.md`（IR-6 / RED-16 · **含宪法 v1.9.0 ③ 的发起者追认段**）· `harness/features/README.md`（R-12）· 下游 7 个 feature 的承接注记（B15F1 / B28F1 / B27F1 / B30F1 / B16F1 / B7F1 余量 / B7F3） | 见「增量 Project Structure」 | 承接义务 ①②③ 全绿 · **追认已落盘** |
| **P22 · 审计与回归** | 增量定向回归 + `quickstart §16–§21` + 全量回归 + 行数预算 + 追溯审计 + 零扩张审计 | `tasks.md` Phase 18（T123–T128） | SC-101…SC-112 · 全绿 |

---

## 增量 Complexity Tracking

| 项 | 说明 | 处置 |
|---|---|---|
| L1 新增 `_DeltaSnapshot` | 触碰 L1 ⇒ 但**下划线前缀 + 不进 `__all__`** ⇒ 公开符号数 27 不变 | 契约修订流程（IR-2）；SC-109 断言「出现在任何 `__all__` 的次数 == 0」 |
| L1 返回类型收紧 | 触碰 G7 / G8 冻结面 | v1.8.0 全程序 + 沙箱实测安全性（D-26）+ 只收紧/等价 |
| 三法自研 | 与上游分叉 | X-09 登记 + 判词分流 + 发起者追认（IR-3） |
| 跨 feature 接线 4 条 | `delta_channels` / `run_id` / blob 写入 / 允许清单作用面 | L-1…L-4 + 保守缺省（IR-5）；**MUST NOT** 越界 |
| 行数 | ≈ 840 行（D-30） | 实施期实测登记；**不削减判据** |
| 门禁编号 | **零新增** | 复用 G1–G30 |

---

## 增量 Notes（覆盖基线 Notes 的对应条）

- **唯一权威**：冲突时以 **spec 的增量节**为准；本 plan 的基线部分（2026-11-22）**保留**，
  但其中「`Checkpointer` **8 方法**」「`delete_for_runs` / `copy_thread` 抛 `NotImplementedError`」
  「`protocols.py` 零改动」三处**已被增量取代** ⇒ 按本节重读。
- **上游锚点**：`langgraph` **1.2.11** · **2026-12-07 重测**；⚠️ **不要**沿用
  `COMPAT.md:279` 的「2026-12-04 订正」号（IR-1 已证其为误）。
- **`config_specs` 纪律**：MUST 保持 `return []`（property getter 抛异常会炸
  `runtime_checkable` 的 `isinstance` ⇒ 连带炸 `compile()` · D-26 补记 · CPython 3.11 实测）。
- **不越界**：不实现 async（B30F1）· 不动 `SqliteSaver`（B15F1）· 不做 `finished` 语义消费（B28F1）·
  不做 DeltaChannel 写侧（B7F1 余量 / B27F1）· 不做 `ns`（B27F1）· 不做 `task_id` / `run_id` 行为（B16F1）。
- **不造假**：`with_allowlist` 的语义效果（L-2）与 `get_delta_channel_history` 的 `seed`（L-1）
  **MUST NOT** 为凑判据而制造假效果（SC-106 明列「== 0」）。
- **下一步**：`/speckit.tasks` 展开 P14…P21；**MUST NOT** 跳过 tasks 直接 implement。

---

# 2026-12-21 增量：CheckpointTupleShape 只读属性类型兼容修正（plan 增量节）

> **规范性来源**：spec `## 2026-12-21 B14F1 增量：CheckpointTupleShape 只读属性类型
> 兼容修正`（裁定 19 / 20 · FR-121…FR-124 · SC-113…SC-115 · R-14…R-24 · N-1…N-4）。
> 本节**追加式**（拆分而不删）：基线段（2026-11-22）与 2026-12-07 增量节**全部保留**；
> 冲突时按「spec 2026-12-21 增量节 > 本 plan 2026-12-07 增量节 > 基线段」重读。

## 增量 Summary（2026-12-21）

修复 `CheckpointTupleShape`（可变成员声明）与 L4 frozen dataclass `CheckpointTuple`
（只读属性）的**静态类型不兼容**：

1. **镜像只读化**（裁定 19 · Q1 = A）：三成员改只读 `@property`（typing-only ·
   运行期零变化 · L4 载体 / `Checkpointer` 十三法签名 / G25 / `__all__` / 分层零改动）；
2. **静态回归门禁**（裁定 20 · Q2 = A + 发起者 4 点补充）：dev 组加 `mypy>=1.20` +
   新增真实载体静态夹具（判据 `MYPYPATH=src mypy --strict --follow-imports=silent <夹具>`）+
   `external_impl.py` 同批修复（22 错 / 7 类）+ CI mypy 可用性断言；
3. **性质**：**类型契约 patch —— 运行期零行为变化**；版本号本轮不改（N-1）；
   下游 freechain 删 `cast("Checkpointer", ...)` 为承接义务（R-23 · 本仓库不改）。

**不交付**：运行期行为变化（零）· 版本 / 发布（N-1）· freechain 改动（R-23 · 外部仓库）·
全仓库 mypy 化（N-2 · 判定域 = 夹具本体）· `Checkpointer` 签名改动（FR-122）。

## 增量 Technical Context（与 2026-12-07 增量的差异）

| 项 | 2026-12-07 增量 | **2026-12-21 增量** |
|---|---|---|
| `CheckpointTupleShape` 成员 | 可变变量声明（`_checkpoint_tuple.py:60-67`） | **只读 `@property`**（裁定 19 · D-31 实证修复有效） |
| 静态兼容性 | （缺陷未暴露）三 saver 静态不满足 `Checkpointer` | **满足**（D-31 正对照 0 错 · mypy 2.5.0/1.20.2 一致） |
| dev 依赖组 | `pytest` + `packaging` | **+ `mypy>=1.20`**（D-32 · 仅 dev · G3 边界不变） |
| mypy 用例 | 恒 skip（未装） | **CI 真跑** + 可用性断言（缺失 ⇒ 失败 · SC-115） |
| 新夹具 | 无 | `tests/persistence/fixtures/` 静态可赋值夹具（D-33 · G2 合规落点） |
| `external_impl.py` | 仅 docstring 订正（IR-7） | **注解修复 7 类 22 错**（D-37 · 启用前置） |
| 运行期面 | — | **零改动**（isinstance / 持久化 / 图执行全部不变） |

**新增技术约束**：

| 约束 | 依据 |
|---|---|
| L4 载体 / `Checkpointer` 签名 / `contracts.__all__` 27 / G25 / 分层全部零改动 | 裁定 19 · FR-121 / FR-122 |
| 判据命令 = `MYPYPATH=src mypy --strict --follow-imports=silent <夹具>` + **独立 `--cache-dir`** | FR-123 · D-34（缓存串扰实证） |
| 夹具落点 MUST NOT 在 `tests/contracts/**`（G2 内部 import 档扫描面 · `test_architecture.py:330`）；mypy 夹具需静态 import ⇒ importlib 先例不适用 | D-33 |
| 门禁启用与 `external_impl.py` 修复 / `shape_mirror` 修复**同批**（MUST NOT 写永久红 CI） | FR-124 · N-4 |
| CI 环境断言 mypy 可导入（缺失 ⇒ 失败非 skip） | FR-123④ · SC-115 · D-36 |
| mypy 大版本变化 MUST 重核实判据 | D-32（FR-035 / FR-116 同纪律） |

## 增量 Constitution Check

| 宪法条款 | 增量落点 | 状态 |
|---|---|---|
| **原则 I / v1.7.0 + G3 / G21 零依赖发行元数据** | mypy 仅入 `[dependency-groups] dev` ⇒ 不进 `Requires-Dist` / 不进发行包；`dependencies = []` 不变；安装路径 = CI 既有 `--group dev`（workflow 零改动） | ✅ 通过 |
| **原则 II · 内核纯净** | 运行期代码零改动（镜像为 typing-only · 仍只 import L1 + stdlib） | ✅ 通过 |
| **原则 VI v1.11.0 · 判据级追溯** | SC-113 / SC-114 / SC-115 各挂判定任务（P26…P30 · 见 Sequencing）；红点清单**实测化**（RED-19 沙箱实测 · RED-20 本地实证） | ✅ 通过 |
| **原则 VI v1.13.0 · 人工门禁判据** | `manual-verification.md` 增量段含 mypy 夹具实测输出；守卫断言安排在记录写就之后（R-21） | ✅ 通过 |
| **原则 VIII · 证据与术语** | 全部锚点 2026-12-21 实测（D-31 / D-34 / D-37 · 沙箱 + 本机 · mypy 双版本交叉） | ✅ 通过 |
| **原则 XI · 上游优先** | 上游 `CheckpointTuple` 是 `NamedTuple`（**只读属性语义** · `base/__init__.py:140-147`）⇒ 只读 property 镜像**更贴近上游形态**；协议签名 / 行为面零改动 ⇒ 无新偏离登记 | ✅ 通过 |
| **原则 XII · 最优设计优先** | 最小修面（typing-only 声明形态）；不为修类型触碰冻结分层 / 运行期载体 | ✅ 通过 |
| **v1.14.0 · 替换 MUST NOT 弱于原断言** | `shape_mirror` 修复断言逐字保留（D-35）；`external_impl.py` 修复禁 `type: ignore` / 禁放宽 `Any`（D-37） | ✅ 通过 |
| **v1.8.0 · 跨 feature 承接接线通则** | R-19（COMPAT）/ R-20（下游 3 spec 知情）/ R-21（verification）/ R-23（freechain）逐条接线；**零新增门禁编号**；**零放宽判据** | ✅ 通过 |

### 增量登记项（IR-9…IR-11 · 与基线 R-n / 上轮 IR-n 不同源）

| # | 类别 | 内容 | 处置 | 追认 |
|---|---|---|---|---|
| **IR-9** | **L1 已交付文件的声明形态修订** | `_checkpoint_tuple.py` 三成员改 `@property` + 模块 docstring **事实订正**（撤回「结构化地满足本镜像」断言 · 记录根因） | typing-only · **零公开面变化**（不进 `__all__` · 27 不变）· 运行期语义零变化（沙箱 946 passed 实测 · 唯一红点 = RED-19 已知连带） | **已追认**（spec 裁定 19 · 发起者 2026-12-21 会话拍板 Q1 = A） |
| **IR-10** | **dev 工具链引入** | `[dependency-groups] dev` 加 `mypy>=1.20` | 不进 `Requires-Dist` / 不进发行包（G3 / G21 边界不变 · D-32）；CI 经既有 `--group dev` 安装（`ci.yml:88` · workflow 零改动） | 不需要（dev 工具 · 不进发行面） |
| **IR-11** | **CI 判据行为变化（IR-8 / RED-17 闭合）** | mypy 用例由恒 skip → CI 真跑 + 可用性断言；`external_impl.py` 由「未修」→ 修复 22 错 | **闭合 2026-12-07 的 IR-8（「处置待定」）与 RED-17（「实施期验一次」）**（D-38 · 原状态终止）；RED-20 清单定案（7 类 22 错 · 本地装 mypy 后 FAILED 实证） | **已追认**（spec 裁定 20 · 发起者 4 点验收范围补充拍板 Q2 = A） |

### 增量设计后复核（Phase 1 后）

- **运行期零面**：镜像成员改 `@property` ⇒ 类 `__annotations__` 变空是**唯一**可观察
  差异；`isinstance`（`runtime_checkable` 只判方法名存在性）/ `get_type_hints`
  （协议方法签名不变 · L1→L1 导入不变）/ 持久化 / 图执行全部不变
  （**沙箱 pytest 实测**：镜像 property 化后 `tests/contracts/ tests/persistence/` =
  946 passed / 1 failed（RED-19）/ 2 skipped · **无计划外变红**）。
- **G2 / G3 / G21 / G25**：新夹具落 `tests/persistence/fixtures/`（G2 内部 import 档
  扫 `tests/contracts/**` · D-33）；mypy 不进发行元数据（IR-10）；L1→L4 零 import
  （镜像仍住 L1）⇒ 全门禁预期绿。
- **冻结面零改动**：`Checkpointer` 十三法签名 · `persistence.__all__`（实测 **9 符号** ·
  原「10」系笔误订正）· `contracts.__all__`（实测 **52** · 原「27」为 B2F1 时代历史数值 ·
  详见 spec **SC-114 事实订正注记**）· L4 `CheckpointTuple` · `sqlite.py` / `aio.py` ·
  `runtime.__all__`（32）· 门面 10 符号 · `Span` 11 字段 —— **判据原意 = 本增量零改动**
  （证据：两个 `__init__.py` 与 `protocols.py` 的 `git diff` == 0 行）。
- **基线**：见「增量 Green Baseline & Red List」（2026-12-21 实跑 · 干净环境）。

## 增量 Project Structure（新增 / 修改 / 核对）

```text
src/freegraph/contracts/
└── _checkpoint_tuple.py          # 修改：三成员 → 只读 @property + docstring 订正（R-14 · FR-121 · IR-9）

pyproject.toml                    # 修改：[dependency-groups] dev 加 mypy>=1.20 + 纪律注释（R-15 · IR-10）

tests/contracts/
├── test_protocols.py             # 修改：① shape_mirror 改 vars() property 识别（R-16① · D-35 · RED-19）
│                                 #        ② mypy 用例 + --follow-imports=silent + 独立 --cache-dir
│                                 #           + CI 可用性断言（R-16② · D-34 / D-36 · RED-20）
│                                 #        ③ 新增真实载体静态可赋值用例（R-16③ · 驱动 R-18 夹具）
└── fixtures/external_impl.py     # 修改：7 类 22 错注解修复（R-17 · D-37 · 禁 type: ignore · 禁放宽 Any）

tests/persistence/fixtures/       # 新增目录（D-33 落点 · G2 扫描面之外）
└── type_conformance.py           # 新增：静态可赋值夹具（R-18 · 署名头 MUST · 无 test_ 前缀 · 仅 mypy 判定对象）

COMPAT.md                         # 修改：Checkpointer 协议行（:129）补注记（R-19 · 机读行无逐字 baseline 断言 ⇒ 可改）
specs/b15f1-sqlite-saver-state-history/spec.md   # 修改：:1415 镜像引用处知情（R-20）
specs/b30f1-async/spec.md                        # 修改：async 面静态回归知情（R-20）
specs/b2f1-contracts-protocols/spec.md           # 修改：协议面原始 owner 知情（R-20）
harness/verification/B14F1/      # 修改：acceptance.py 静态门禁断言 + manual-verification.md 增量段（R-21 · RED-21）

# 核对 · 零改动：src/freegraph/contracts/protocols.py · src/freegraph/persistence/**（含 sqlite.py / aio.py）·
#            src/freegraph/runtime/** · .github/workflows/ci.yml（复用既有 --group dev 安装）·
#            contracts/checkpoint-persistence-contract.md / contracts/upstream-parity.md（L4 载体与上游行为面零改动
#            ⇒ 零修订 · 本行即登记）
```

## 增量 Phase 0: Research（D-31…D-38 · 详见 [research.md](./research.md) §6 增量节）

| # | 决策 | 结论 |
|---|---|---|
| **D-31** | 修法沙箱复核 | 负对照 **6 错**（3 saver + allowlist 链 + 载体 + 消费点 · mypy 2.5.0 / 1.20.2 一致 · 文案逐字 `expected settable variable`）· 正对照（property 版）**0 错** |
| **D-32** | mypy 版本下界 | `>=1.20` 不设上界（双版本行为一致 · 大版本变化重核实纪律） |
| **D-33** | 夹具落点 | `tests/persistence/fixtures/`（G2 内部 import 档扫 `tests/contracts/**` · mypy 需静态 import ⇒ importlib 先例不适用 · 署名头 MUST） |
| **D-34** | 判据命令与缓存隔离 | `MYPYPATH=src mypy --strict --follow-imports=silent` + **独立 `--cache-dir`**（缓存串扰已实证：负对照假报 Success） |
| **D-35** | shape_mirror 字段获取 | `vars()` property 识别（与 `_protocol_methods` 兜底路径同构 · 断言逐字保留 · 强度不弱） |
| **D-36** | CI 可用性断言 | `CI` / `GITHUB_ACTIONS` 检测 · mypy 缺失 ⇒ 失败（防恒 skip 退化） |
| **D-37** | external_impl.py 修复范围 | **7 类 22 错**全量清单（裁定 20 原 5 类 + 新发现 `:46` / `:51` 实现-注解不符 2 类 · 禁 `type: ignore` / 禁放宽 `Any`） |
| **D-38** | IR-8 / RED-17 闭合 | 本增量 = 「待定」项定案 · 原状态终止（不得再作开放项流转） |

## 增量 Phase 1: Design（摘要）

- **Data model**：[data-model.md](./data-model.md) §9 增量节 —— 镜像声明形态修订对照表 ·
  dev 工具链实体（mypy / 静态夹具）· **零新增运行期实体**。
- **Contracts**：[memory-saver-contract.md](./contracts/memory-saver-contract.md) §14 增量节 ——
  静态兼容判据 + 修复义务 + 验收清单行 29…33；`checkpoint-persistence-contract.md` /
  `upstream-parity.md` **零修订**（L4 载体与上游行为面零改动 · 理由登记于「增量
  Project Structure」核对行）。
- **Quickstart**：[quickstart.md](./quickstart.md) §22 —— 判据命令（含独立 cache-dir）·
  pytest 封装用例期望表（CI 真跑 / 缺失失败 / 本机 skip）· 负对照（仅沙箱）· 回归期望表。

## 增量 Green Baseline & Red List（宪法 v1.11.0 · **2026-12-21 实测**）

### 基线（2026-12-21 · 实施前实跑 · 干净环境 · mypy 未装）

```text
# 相关子集（本增量直接受影响面）
.venv/bin/python -m pytest -q --tb=no tests/contracts/ tests/persistence/
⇒ 947 passed, 2 skipped in 24.28s

# 全量
.venv/bin/python -m pytest -q --tb=no
⇒ 4072 passed, 22 skipped in 376.11s

# 验收脚本
.venv/bin/python harness/verification/B14F1/acceptance.py
⇒ 共 67 条断言 · 失败 0 条 · PASS
```

> **基线漂移说明**：2026-12-07 基线为 2954 passed / 12 skipped ⇒ 现 **4072 / 22**
> （+1118 / +10 · 来自 B15F1 / B16F1 / B27F1 / B30F1 / B31F1 等**已交付** feature）。
> 实施后 MUST 回到全绿：子集 ≥ **947 passed** · 全量 ≥ **4072 passed** · skip 数不高于
> 既有水平（mypy 用例在 CI / 装 dev 组环境由 skip 转**真跑通过**属预期变化 · 非 skip 增加）。

### 变红清单（RED-19…RED-21 · 1 项沙箱实测 · 1 项本地实证 · 1 项腐烂类）

> **方法声明（宪法 v1.11.0）**：RED-19 由**沙箱实测**得出（`/tmp/opencode/b14f1-plan/
> repo-sandbox` · rsync 仓库副本 → 镜像 property 化 → pytest 子集 = 946 passed /
> 1 failed / 2 skipped · **无计划外变红**）；RED-20 由**本地实证**得出（`.venv` 装
> mypy 2.5.0 后该用例 skip → FAILED · `external_impl.py` 22 错全量捕获 · 实证后
> mypy 已卸载还原）；RED-21 为源码定位（不会红但漏检 · 同 RED-16 口径）。

| # | 测试 / 工件 | 实测位置 | 变红原因 | 处置 |
|---|---|---|---|---|
| **RED-19** | `tests/contracts/test_protocols.py::TestIncrement20261207::test_shape_mirror_matches_l4_carrier_fields` | `:701-720`（**沙箱实测红**：`assert set() == {'snapshot', 'pending_writes', 'scheduler'}`） | `@property` 化后镜像 `__annotations__` 变**空** | **拆分而不删**：获取方式改 `vars()` property 识别 · 断言**逐字保留**（D-35 · 强度不弱于原断言） |
| **RED-20** | `tests/contracts/test_protocols.py::TestStaticTypeCheck::test_mypy_strict_accepts_the_fixture` | `:451-485`（**本地实证**：装 mypy 后 skip → FAILED） | dev 组加 mypy ⇒ 恒 skip 转真跑 ⇒ `external_impl.py` 存量 **22 错 / 7 类**不满足 `--strict` | **同批修复**（FR-124 · MUST NOT 永久红）：`external_impl.py` 7 类 22 错（D-37 全量清单）+ `--follow-imports=silent` + 独立 `--cache-dir` + CI 可用性断言（D-34 / D-36） |
| **RED-21** | `harness/verification/B14F1/acceptance.py` | R-21 | **不会红但漏检**（腐烂类 · 同 RED-16 口径）：无静态门禁断言 | **同批扩检**（承接义务 ②）：新增「夹具 mypy 真跑 + CI 可用性」断言；`manual-verification.md` 追加增量段（含实测输出） |

### 实测**保持绿**（MUST NOT 误改）

| 工件 | 为什么绿 |
|---|---|
| `test_protocols.py::test_return_annotations_have_no_any`（SC-110） | AST 扫 `protocols.py` 的**返回注解** —— 本增量不改协议签名 ⇒ 绿（沙箱实测确认） |
| `test_protocols.py::test_contracts_importable_without_l4` | 协议方法注解文本不变（仍 `CheckpointTupleShape \| None` · L1→L1 运行期导入不变）⇒ 绿（沙箱实测确认） |
| `TestAnnotationStructureFallback`（夹具 vs 协议注解逐字比对） | 两侧注解字符串均不变（镜像**内部**声明形态不出现在方法签名里）⇒ 绿（沙箱实测确认） |
| `tests/contracts/test_architecture.py` G2 两档 | 新夹具落 `tests/contracts/**` 之外（D-33）；`contracts/` 源码无新增 import ⇒ 绿 |
| 运行期全部测试（isinstance / 持久化 / 图执行 / 差分） | 运行期代码零改动（沙箱 946 passed 中除 RED-19 外全绿；全量面由 P30 回归确认） |

## 增量 Risks & Registrations（K-15…K-19）

| # | 风险 | 影响 | 缓解 |
|---|---|---|---|
| **K-15** | 执行顺序失当：门禁启用（dev 组加 mypy）早于 `external_impl.py` / `shape_mirror` 修复 | **永久红 CI**（宪法红线 · MUST NOT） | FR-124 / N-4 同批纪律；P24+P25 同批 · P26+P28 同批（见 Sequencing 硬约束） |
| **K-16** | `--follow-imports=silent` 被误读为「全仓库 mypy 绿」 | 超承诺类型健康度 ⇒ 判词失真 | N-2 显性登记「判定域 = 夹具本体」；acceptance / 验证记录措辞 MUST NOT 超出 |
| **K-17** | mypy 增量缓存串扰（**本轮已实证**：负对照假报 Success） | 判据假阴性（门禁失效而无感知）或假阳性 | 用例强制独立 `--cache-dir`（D-34 · 代码级单点保证）；CI fresh checkout 天然免疫 |
| **K-18** | mypy 版本漂移改变判定行为 | 判据不稳定（绿变红 / 红变绿无感知） | 下界 `>=1.20` + 大版本变化 MUST 重核实（D-32 · FR-035 同纪律）；1.20.2 / 2.5.0 双版本一致性已实证 |
| **K-19** | 修复 `shape_mirror` / `external_impl.py` 时弱化原断言 | 判据退化（违宪法 v1.14.0） | D-35 断言逐字保留；D-37 禁 `# type: ignore` / 禁放宽 `Any`；P30 审计逐条核对「替换不弱于原断言」 |

## 增量 Implementation Sequencing（P23…P31 · 供 `/speckit.tasks` 展开）

| 阶段 | 内容 | 产出 | 判据 |
|---|---|---|---|
| **P23 · 红点沙箱复核** | 按本节「变红清单」方法声明复跑沙箱实测（实施批次落地后在真实改动上确认 RED-19 唯一红点 + 捕获计划外红点 → RED-22+ 若有） | 红点表确认 / 追加 | 宪法 v1.11.0 |
| **P24 · 镜像只读化** | `_checkpoint_tuple.py` 三成员 → 只读 `@property` + docstring 订正（撤回「结构化地满足」+ 根因 + 新形态） | R-14 | FR-121 · D-31 正对照 |
| **P25 · shape_mirror 同批修** | `vars()` property 识别 + 断言逐字保留（**与 P24 同批** · 否则 RED-19 红） | R-16① | RED-19 消除 · D-35 |
| **P26 · external_impl 修复 + 用例加固** | 7 类 22 错修复 + `--follow-imports=silent` + 独立 `--cache-dir` + CI 可用性断言 | R-16② / R-17 | RED-20 消除 · D-34 / D-36 / D-37 |
| **P27 · 新夹具 + 新用例** | `tests/persistence/fixtures/type_conformance.py`（署名头 · 静态 import L1+L4）+ 可赋值用例（三 saver / 载体 / allowlist 链 / 消费点） | R-18 / R-16③ | FR-123 · SC-113 |
| **P28 · dev 组加 mypy** | `pyproject.toml` `[dependency-groups] dev` + `mypy>=1.20` + 纪律注释（**与 P26 / P27 同批** · 否则启用即永久红） | R-15 | IR-10 · G3 边界 |
| **P29 · 文档同批** | `COMPAT.md` :129 注记（R-19）· 下游 3 spec 知情（R-20 · B15F1 / B30F1 / B2F1）· `acceptance.py` + `manual-verification.md`（R-21 · RED-21 · 守卫断言在记录写就后） | 承接义务 ①②③ | 零判据放宽 · 零新增门禁编号 |
| **P30 · 审计与回归** | quickstart §22 全项 + 子集 / 全量 vs 基线（≥947 / ≥4072）+ 行数实测登记（预算 ≈ 280 行）+ 追溯审计（FR-121…124 ⇄ SC-113…115 ⇄ tasks 双向）+ 零扩张审计 + 「替换不弱于原断言」逐条核对（K-19） | 审计记录 | SC-113 / SC-114 / SC-115 · 全绿 |
| **P31 · patch 发布承接**（analyze 补登 · 发起者决策 A · 2026-12-21） | 执行 spec **R-24**：版本号 `0.0.6` → `0.0.7`（`pyproject.toml` + `__init__.py` 两处一致）+ tag `v0.0.7` + 发布流水线 + **通知 freechain**（R-23 生效触发点）；**前置 = P30 全绿**；立项书 §6.2.1 D13 与 0.0.5/0.0.6 发布事实脱节 ⇒ 登记待另行治理轮事实订正 | R-24 / R-23 承接（tasks **T141**） | SC-113 下游链闭环 |

> **同批硬约束**（K-15）：**P24+P25 必须同批**（否则 RED-19 永久红）· **P26+P27+P28
> 必须同批**（否则 dev 组一装 mypy 即永久红或恒 skip）· P27 依赖 P24。**MUST NOT**
> 拆成多个 commit 让中间态留在永久红 CI。

## 增量 Complexity Tracking

| 项 | 说明 | 处置 |
|---|---|---|
| L1 已交付文件改动 | `_checkpoint_tuple.py`（typing-only 私有模块） | IR-9 登记（零公开面 · 已追认）；`contracts.__all__` 27 不变 |
| dev 工具引入 | `mypy>=1.20` 入 dev 组 | IR-10（不进发行元数据 · G3 / G21 不变 · D-32） |
| CI 判据行为变化 | 恒 skip → CI 真跑 + 可用性断言 | IR-11（IR-8 / RED-17 闭合 · D-38） |
| 新测试子目录 | `tests/persistence/fixtures/` | D-33（G2 合规论证 · 署名头 · pytest 不收集 · 仅 mypy 判定对象） |
| 行数 | 预估 **≈ 280 行**（实现 ~90 / 测试 ~120 / 文档 ~70） | P30 实测登记；**MUST NOT** 削减判据（D-30 同款纪律） |
| 门禁编号 | **零新增** | 复用 G1–G30 + 既有 `TestStaticTypeCheck` 机制 |

## 增量 Notes（覆盖前两段 Notes 的对应条）

- **唯一权威**：冲突时以 **spec 2026-12-21 增量节**为准；本 plan 基线段与 2026-12-07
  增量段**保留**（拆分而不删）。
- **IR-8 / RED-17 状态更新**：由「待定 / 实施期验一次」改为**已闭合**（D-38 · IR-11）；
  后续轮次 MUST NOT 再将其当开放项。
- **上游锚点**：本增量**零新增上游行为断言**（运行期行为零变化）⇒ FR-035 的上游换版
  重核义务不因本增量触发；但 **mypy 大版本变化**触发 D-32 重核实纪律。
- **不越界**：不改 `Checkpointer` 签名（FR-122）· 不改 L4 载体（裁定 19）· 不动
  `sqlite.py` / `aio.py` · 不做 freechain 侧改动（R-23 · 外部仓库承接）· 不改版本号
  （N-1）· 不做全仓库 mypy 化（N-2）· 不新增门禁编号。
- **不造假**：MUST NOT 用 `# type: ignore` / 放宽 `Any` / 过期 mypy 缓存制造「门禁绿」
  假象（K-17 / K-19 · D-37）。
- **发布承接（analyze 补登 · 2026-12-21 · 发起者决策 A）**：freegraph 侧 patch 发布动作 =
  spec **R-24**（tasks **T141** 承接 · 前置 = P30 全绿 · 版本号 `0.0.7` 两处一致 + tag +
  流水线 + 通知 freechain）；下游删 cast = **R-23**（R-24 完成后触发）；立项书 §6.2.1 D13
  与 0.0.5 / 0.0.6 发布事实脱节 ⇒ 待另行治理轮事实订正（本轮不改立项书）。
- **下一步**：`/speckit.tasks` 展开 **P23…P31**（R-22 · 判据级追溯：SC-113 / SC-114 /
  SC-115 各挂判定任务）；**MUST NOT** 跳过 tasks 直接 implement。
