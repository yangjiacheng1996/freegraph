# Tasks: B7F2 · `compile()` → `CompiledGraph`

> **2026-11-20 后续修订（C25 正式作废）**：B7F2 → B8F3 的 alias 读取（D-3 / T050）已撤回；本文件相关文字保留为历史。

> **2026-12-13 增量（注入面生效）**：`checkpointer=bool` / `cache=` / `transformers=` 生效的增量任务见文末
> 「**2026-12-13 增量 · compile 注入面生效**」节（**T055…T075** · 权威输入 = spec / plan / research 的
> 2026-12-13 增量节）；基线 T001…T054 已全部完成（`[X]`），保留为历史。


**Input**: Design documents from `specs/b7f2-compile/`

**Prerequisites**: `plan.md` · `spec.md` · `research.md` · `data-model.md` · `contracts/` (`compile-contract.md` / `upstream-parity.md`) · `quickstart.md` · `checklists/requirements.md`

**Tests**: 本任务列表**包含测试任务**。理由：spec 的 SC-001…SC-016 要求**可执行判据**；宪法原则 VI 要求每条 SC 至少挂一条**能判定它**的测试任务；仓库既有 feature 均以 pytest 为实现门禁。

**Organization**: 按 spec 的 6 个用户故事组织（US1…US6），每个故事可独立验证。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 不同文件、无未完成依赖，可并行
- **[Story]**: `[US1]`…`[US6]`，仅用户故事阶段使用
- 每个任务均带明确文件路径

## Path Conventions

- 实现：`src/freegraph/_stategraph.py`（L3 **单文件** · 层注册表冻结 ⇒ **MUST NOT 新建源文件**）
- 测试：`tests/facade/` · `tests/differential/` · `tests/runtime/`
- 验收：`harness/verification/B7F2/`
- 门禁：`harness/scripts/gates/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 建立共享夹具、上游取证脚本、测试骨架；确认基线

- [X] T001 Confirm the current baseline in `tests/facade/test_facade.py` and `tests/runtime/test_acceptance_script.py` (run `.venv/bin/python -m pytest -q`; record today's `TestNotWired` parametrization, `vars(graph)` key set, `NOT_WIRED_PATTERN`, and `graph_core.py` exit-code-2 assertions **before** any change)
- [X] T002 [P] Create shared compile test support in `tests/facade/_compiled_support.py` **with the repository copyright/license header** (minimal valid graph factory, sentinel injection objects, `capture_warnings()` helper, `normalized_summary(compiled)`; reuse `tests/facade/_builder_support.py`'s `State` / node stubs / `CallCounter`)
- [X] T003 [P] Create `harness/verification/B7F2/probe_upstream.py` **with header** reproducing evidence **E-25…E-55** from `research.md` §1 (skips cleanly when `langgraph` is absent; prints one line per E-id)
- [X] T004 Create the three test module skeletons **with headers and module docstrings** in `tests/facade/test_compiled_graph.py`, `tests/facade/test_compile_validation.py`, `tests/facade/test_compile_interrupt.py`; create the `harness/verification/B7F2/` directory

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 编译产物 + `compile()` 的机械主链（**所有用户故事共享**）

**CRITICAL**: 本阶段完成前，任何用户故事都不得开始；**T013 必须与 T005–T012 同批**，否则基线变红。

- [X] T005 Add the private `CompiledGraph` class in `src/freegraph/_stategraph.py`: `__init__` takes **exactly 11 parameters** and stores 3 private fields `_spec` / `_builder_spec` / `_conditional_edges` (names frozen · DD-13) + **8 public instance attributes** `checkpointer` / `store` / `cache` / `debug` / `name` / `transformers` / `interrupt_before_nodes` / `interrupt_after_nodes` (the two interrupt values are taken from `_spec.interrupt_before` / `_spec.interrupt_after`); **MUST be plain instance attributes, NOT `@property`** (otherwise `vars()` cannot see them); `vars(compiled)` key set MUST be exactly those **11** keys (I-1); **rename the L1 protocol import to an alias** in `src/freegraph/_stategraph.py` (`from .contracts import CompiledGraph as CompiledGraphProtocol`) so the new class does **not** shadow it → static-check clean, snapshot unaffected
- [X] T006 Add the 6 capability methods on `CompiledGraph` in `src/freegraph/_stategraph.py` with **signatures byte-identical to the L1 protocol** (`invoke(input, config=None)` · `stream(input, config=None, *, stream_mode="values")` · `get_graph(*, xray=False)` · `get_state(config)` · `get_state_history(config)` · `update_state(config, values, as_node=None)`), each raising builtin `NotImplementedError` whose message names its owning feature (**B7F3 / B8F2 / B22F1 / B15F1 / B15F1 / B16F1**) · zero new exception types。⚠️ **2026-11-20 · B8F2 回溯修订注记（T-3 · 只补注记 · 原描述不改写）**：自 B8F2 起 `stream` 已交付，签名默认值改为 `stream_mode=None`（解析为 `"updates"`）、`config` 放宽为 `RunConfig | Mapping[str, Any] | None`；原 `"values"` 描述保留为历史
- [X] T007 Add `_static_points(value, field_name)` in `src/freegraph/_stategraph.py`: `None` → `()`; `str` / `list` pass through **untouched**; everything else (`tuple` / `set` / `dict` / numeric) ⇒ builtin `TypeError` with the field name, the received type name and `(V-22)` (DR-5 · CV-11 — the **only** self-written check)
- [X] T008 Add `_graph_spec_from(builder_spec, interrupt_before, interrupt_after)` in `src/freegraph/_stategraph.py`: build `GraphSpec` with a **new channels mapping** (`dict(builder_spec.channels)` · same template objects), `dict(builder_spec.nodes)`, and an edges table where **only `str` (single-source) keys** lose `END` targets and a source key whose target tuple becomes empty is **dropped entirely**; `tuple` (multi-source) keys are passed through **verbatim**; `conditional_edges` MUST NOT be passed
- [X] T009 Add `_conditional_mapping(builder_spec)` in `src/freegraph/_stategraph.py`: `dict[str, tuple[dict[str, Any], ...]]` with exactly the 5 keys `branch` / `path` / `path_map` / `targets` / `route_channels`; order = registration order; `branch` copied **verbatim** from `_ConditionalEdgeSpec.branch` (never re-derived); `path_map` / `targets` / `route_channels` copied verbatim
- [X] T010 Implement `StateGraph.compile()` in `src/freegraph/_stategraph.py`: `_static_points(...)` for both interrupt keywords → `self._build_spec()` → `_graph_spec_from(...)` → `_conditional_mapping(...)` → record the 6 injections → emit the `store` warning (T011) → return a **new** `CompiledGraph`; signature **byte-identical** to the B2F2 snapshot; zero schema re-parsing
- [X] T011 Add the `store`-warning helper in `src/freegraph/_stategraph.py`: when `store is not None` call `warnings.warn(msg, stacklevel=2)` **exactly once** per `compile()` with a message containing `v1 不支持 Store`; `store is None` and all other injections (`checkpointer` / `cache` / `transformers` / `debug` / `name`) produce **zero** warnings (裁定 14 · FR-016)
  - ⚠️ **B31F1 回溯（2026-12-13 · X-02 · 拆分而不删）**：本任务的 warning 已被 B31F1 移除（Store 实现落地 ⇒ 翻转为 0 条 + 生效 · 更强判据）；`_stategraph.py` 原位留翻转注记。
- [X] T012 Update docstrings only: `src/freegraph/_stategraph.py` module docstring (compile now delivered · `invoke` → B7F3) and `src/freegraph/graph.py` module docstring (drop the "`compile()` 仍抛 `NotImplementedError`（归 B7F2）" wording); **export surface unchanged**
- [X] T013 [Foundational] **Split/replace without deleting** `tests/facade/test_facade.py` in the same batch — it contains **four** compile-stub assertions that all go red once `compile()` works: (`test_not_wired_method_raises_not_implemented[compile]` · **`test_not_wired_compile_reports_b7f2`** · `test_not_wired_methods_produce_no_real_semantics` · `test_not_wired_compile_does_not_return_an_executable`). ① replace the `compile` parametrization with a new `TestCompileIsWired` (calls `graph.compile()` on a valid graph, asserts a non-null product with 6 methods and **no** `NotImplementedError`) ② **replace** (not delete) `test_not_wired_compile_reports_b7f2` with its inverse: `compile()` returns a product whose `invoke()` raises `NotImplementedError` naming **B7F3** ③ replace `test_not_wired_compile_does_not_return_an_executable` with "compile returns a product, but every capability method still raises `NotImplementedError`" ④ keep the `vars(graph)` exact-key-set assertion (compile MUST NOT mutate the builder) and move it out of the raising block ⑤ add a test that the 5 remaining builder methods (`add_sequence` / `set_entry_point` / `set_conditional_entry_point` / `set_finish_point` / `set_node_defaults`) still raise `NotImplementedError` with the "本版本不交付" message ⑥ narrow/remove `NOT_WIRED_PATTERN` (its only use was the `compile` parametrization). Phase 2 MUST end with `pytest -q` green

**Checkpoint**: `compile()` works end-to-end for the mechanical path; the capability surface exists; the baseline is green. User stories now add their own judgments.

---

## Phase 3: User Story 1 - 一行拿到可执行图 (Priority: P1) MVP

**Goal**: `builder.compile()`（**无参**）返回一个具备 6 方法能力面的非空产物。

**Independent Test**: 对 2 节点最小图调用 `compile()`，断言返回非空、6 个方法全部存在，且每个方法抛出的 `NotImplementedError` 点名其归属 feature。

### Tests for User Story 1

- [X] T014 [P] [US1] Add A1/A2/A3 tests in `tests/facade/test_compiled_graph.py`: `compile()` with **no arguments** returns a non-null object; `hasattr` for all 6 capability methods; each method call raises `NotImplementedError` and the message contains the owning feature id (`B7F3` / `B8F2` / `B22F1` / `B15F1` / `B16F1`) · zero `AttributeError`
- [X] T015 [P] [US1] Add product-shape test in `tests/facade/test_compiled_graph.py`: `vars(compiled)` keys are **exactly** the 11 frozen names (**the 8 public ones MUST be instance attributes — a `@property` would make this assertion fail**); the 8 public attributes are readable with the expected default values (`debug is False` · `name is None` · `interrupt_before_nodes == ()` · `interrupt_after_nodes == ()` · `checkpointer is None` · `store is None`)
- [X] T016 [US1] Add builder-state test in `tests/facade/test_facade.py`: after `compile()`, `vars(graph)` is unchanged and calling `compile()` twice still leaves the builder untouched

### Implementation for User Story 1

- [X] T017 [US1] Audit `src/freegraph/_stategraph.py` against the A1–A3 flow (2 nodes + `START`/`END` edges → `compile()`), and fix any deviation from `quickstart.md` §2 so the no-argument call always succeeds for a valid graph

**Checkpoint**: US1 = MVP slice. `harness/demo/graph_core.py` 的 A3 组判据（`compile()` 无参 + `invoke`/`stream` 存在）可满足。

---

## Phase 4: User Story 2 - 编译时能注入可插拔能力 (Priority: P1)

**Goal**: `compile(checkpointer=..., store=...)` 被接受、被记录、可从公开属性读到；`store` 非 `None` 时**恰好 1 条** warning。

**Independent Test**: `compile()`、`compile(checkpointer=None, store=None)`、`compile(checkpointer=obj, store=obj)` 三次都不抛异常，且两个对象身份可读回；warning 计数精确。

### Tests for User Story 2

- [X] T018 [P] [US2] Add injection-acceptance tests in `tests/facade/test_compiled_graph.py`: `compile()` / `compile(checkpointer=None, store=None)` never raise `TypeError`; `compile(checkpointer=<obj>, store=<obj>)` succeeds and `compiled.checkpointer is <obj>` / `compiled.store is <obj>` (identity preserved); non-`Store` objects and falsy values (`False` / `0`) are accepted without error (NV-5)
- [X] T019 [P] [US2] Add warning-count tests in `tests/facade/test_compiled_graph.py`: passing a non-`None` `store` yields **exactly 1** `warnings.warn` whose message contains `v1 不支持 Store`; `store=None` yields **0**; each of `checkpointer` / `cache` / `transformers` / `debug` / `name` yields **0** (裁定 14)
  - ⚠️ **B31F1 回溯（2026-12-13 · X-02 · 拆分而不删）**：「恰好 1 条」断言已翻转为「0 条 + 生效」（`test_store_non_none_emits_zero_warnings_and_takes_effect` · v1.14.0 更强判据）；`store=None` 与五注入项 0 条口径**不变**。
- [X] T020 [US2] Add injection **behaviour** test in `tests/facade/test_compiled_graph.py`: all six keywords are recorded and readable via the public attributes (identity preserved), `store=None` produces **0** warnings, and a non-`None` `store` produces **exactly 1** (behaviour only — the README text assertions live in **T043b**, after T043)

### Implementation for User Story 2

- [X] T021 [US2] Audit `src/freegraph/_stategraph.py`'s injection recording and warning emission against `contracts/compile-contract.md` §6 (all 6 keywords accepted · zero type validation · identity preserved · exactly-one-warning rule) and fix any deviation

**Checkpoint**: US2 independently passes; keywords are API-compatible while v1 behaviour stays absent (documented + visible).

---

## Phase 5: User Story 3 - 编译期发现图定义的问题 (Priority: P1)

**Goal**: 3 类错误（边目标不存在 / 条件边源不存在 / 条件边目标不存在）在 **`compile()` 调用点**被捕获；14 项 MUST 查全部生效，7 项 MUST NOT 查全部不误报。

**Independent Test**: 三个反例各抛内置 `ValueError` 且消息点名问题节点；动态路由 / 不可达 / 自环 / 非法 checkpointer 的图**编译成功**。

### Tests for User Story 3

- [X] T022 [P] [US3] Add the 3 core error tests in `tests/facade/test_compile_validation.py`: unknown static edge target (with a **valid `START` entry** so the target error is the only one), unknown conditional-edge source, unknown `path_map` target — each asserts `pytest.raises(ValueError)` **around the `compile()` call** and that the message names the offending node(s) (SC-003)
- [X] T023 [P] [US3] Add the CV matrix tests in `tests/facade/test_compile_validation.py`: one positive or negative case for each of **CV-1…CV-14** from `data-model.md` §6 (schema · static source · entrypoint · static target · conditional source · conditional target · empty node table（实际命中 C-03/C-04）· V-1（**正向**：合法订阅通道可编译）· V-14 `__parent__` · V-16 multi-source forms · CV-14 `path_map` target), including the multi-source `→ END` and target-count ≠ 1 cases and the `__parent__` reserved name. ⚠️ **CV-7 / CV-8 是防御性检查**（compile 链路不可独立触发反例）⇒ 以正向用例覆盖. ⚠️ **CV-11 / CV-12 are only cross-referenced here** (detailed coverage belongs to US4 · T027–T029). ⚠️ **CV-13 fails EARLIER than `compile()`** — wrap the **`add_conditional_edges`** call, never assume `compile()` raises
- [X] T024 [US3] Add the NV reverse-assertion tests in `tests/facade/test_compile_validation.py`: **NV-1** (`path_map=None` dynamic routing compiles) · **NV-2** (nodes returning `Command` / `Send` / `None` compile) · **NV-3** (unreachable node compiles) · **NV-4** (self-loop compiles) · **NV-5** (non-conforming checkpointer/store compile) · **NV-6** (any valid schema compiles) · **NV-7** (arbitrary `Hashable` `path_map` keys compile)
- [X] T025 [US3] Add the exception-surface test in `tests/facade/test_compile_validation.py`: every compile-time failure type is one of builtin `ValueError` / `TypeError` / `InvalidSchemaError`; no new exception classes exist (assert the raised type is exactly one of those, never a subclass introduced by this feature)

### Implementation for User Story 3

- [X] T026 [US3] Audit `src/freegraph/_stategraph.py` for **single-source validation**: confirm CV-1…CV-10 and CV-12…CV-14 are produced by `_build_spec()` / `GraphSpec.__post_init__` and that `compile()` contains **no** duplicated structural check besides CV-11; fix any duplicate or missing check

**Checkpoint**: US3 independently passes; all failures happen at `compile()`, none at `invoke()`.

---

## Phase 6: User Story 4 - 静态断点随编译一并落地 (Priority: P2)

**Goal**: `compile(interrupt_before=...)` / `interrupt_after=` 接受 6 种形态；`"*"` 展开为全部可执行节点；未知节点在编译期点名失败；失败信号与 `GraphSpec` 构造期**逐字同款**。

**Independent Test**: 6 形态各一例；对同一非法值比较「入口层委托产生的消息」与「直接调 `normalize_static_points` 的消息」是否**字符串相等**。

### Tests for User Story 4

- [X] T027 [P] [US4] Add the 6-form tests in `tests/facade/test_compile_interrupt.py`: `None` → `()`; `"*"` → all executable nodes (excluding `START`/`END`); `["b","a","b"]` → `("b","a")`; `("a",)` / `{"a"}` / `1` / `1.5` ⇒ `TypeError`（**容器形态只断言类型，不断言消息逐字**）; `"a"` ⇒ `TypeError`（由 `GraphSpec` 归一抛出）; `["nope"]` ⇒ `ValueError` naming `nope`; `["*"]` and `[""]` ⇒ `ValueError`
- [X] T028 [P] [US4] Add the byte-equality test in `tests/facade/test_compile_interrupt.py`: for each **element-level or bare-string** illegal value (`""` / `"a"` as bare strings · `""` inside a list · `"__start__"` / `"__end__"` / `"*"` elements · `["nope"]` · a non-`str` element), `str(compile_raised)` **equals** `str` of the exception raised by calling `freegraph.runtime._static.normalize_static_points(value, nodes, field)` directly (B13F1 D-2); **container forms** (`tuple` / `set` / numeric) only assert `TypeError`
- [X] T029 [US4] Add the public-attribute test in `tests/facade/test_compile_interrupt.py`: `interrupt_before_nodes` / `interrupt_after_nodes` expose the **normalized ordered tuple** (`"*"` expanded, `None` → `()`) and the two fields are validated independently (X-11)

### Implementation for User Story 4

- [X] T030 [US4] Audit `src/freegraph/_stategraph.py`'s static-interrupt path: confirm the entry gate is **whitelist-only** and that no element-level validation is duplicated; confirm `None` is converted to `()` before `GraphSpec` construction; fix any deviation

**Checkpoint**: US4 independently passes; the compile entry is stricter only where X-2 says so.

---

## Phase 7: User Story 5 - 一次编译，多次安全使用 (Priority: P2)

**Goal**: 产物是**快照**（编译后改图不影响它；两次编译互相独立）；产物持**通道规格模板**（零状态残留）；三个私有字段名冻结。

**Independent Test**: 编译 → 改构建器 → 断言产物节点表不变；两次编译 → 改动其一不影响其二；通道 `checkpoint()` 与全新编译的一致。

### Tests for User Story 5

- [X] T031 [P] [US5] Add snapshot-isolation tests in `tests/facade/test_compiled_graph.py`: after `compile()`, `add_node("late", ...)` does **not** change the product's `_spec.nodes`; two `compile()` calls on the same builder return different objects whose node/edge tables are independent; the builder is never warned about post-compile mutation (assert zero warnings)
- [X] T032 [P] [US5] Add channel-template tests in `tests/facade/test_compiled_graph.py`: `compiled._spec.channels is not compiled._builder_spec.channels`; every channel's `checkpoint()` equals that of a freshly compiled graph's same key (zero residual state · I-5); `compiled._spec.conditional_edges == {}` (I-3)
- [X] T033 [P] [US5] Add frozen-carrier tests in `tests/facade/test_compiled_graph.py`: the three private field names exist with the expected types; `compiled._builder_spec.node_records` is present and complete (B8F3/DD-13); `_conditional_edges` has the frozen 5-key shape and registration order when the graph has conditional edges (I-7 / I-9…I-13)
- [X] T034 [US5] Add order/determinism tests in `tests/facade/test_compiled_graph.py`: channel key order = schema order then route channels by first appearance; node order = registration order; edge source/target order preserved after `END` filtering; two compiles produce **structurally equivalent** summaries (channels compared by type/reducer/key, not identity)

### Implementation for User Story 5

- [X] T035 [US5] Audit `src/freegraph/_stategraph.py`'s snapshot discipline (fresh `_build_spec()` per call, new channels mapping, no builder mutation, no post-compile flag/warning) and fix any deviation from `contracts/compile-contract.md` §7

**Checkpoint**: US5 independently passes; the "compile once, run many" façade contract holds on the compile side (the `invoke` half is B7F3).

---

## Phase 8: User Story 6 - 编译期零副作用 (Priority: P3)

**Goal**: 编译期**不调用**任何用户函数、**不读**环境变量、**不**做 I/O / 出站。

**Independent Test**: 节点 / 路由 / 归约器全部带计数器 ⇒ 编译后计数为空；`socket` 监测下编译 ⇒ freegraph 自身出站 0。

### Tests for User Story 6

- [X] T036 [P] [US6] Add the zero-user-call test in `tests/facade/test_compiled_graph.py`: with `CallCounter`-wrapped nodes and routers (including a reducer-bearing schema), `compile()` leaves `counter.counts == {}` (SC-005)
- [X] T037 [P] [US6] Add the environment/egress test in `tests/facade/test_compiled_graph.py`: monkeypatch `os.environ` with sentinel values (`LANGSMITH_TRACING` / `LANGCHAIN_DEBUG` / `LANGGRAPH_DEBUG`) and assert compile behaviour is identical (same product shape, `debug is False`); assert no socket is opened during `compile()` (observe-only fixture)
- [X] T038 [US6] Add the import-surface test in `tests/facade/test_compiled_graph.py`: parse `src/freegraph/_stategraph.py` with `ast` and assert zero imports of `langchain*` / `langgraph*` / `langsmith` / `socket` / `urllib` / `http` / `subprocess`, and zero `os.environ` / `getenv` usage

### Implementation for User Story 6

- [X] T039 [US6] Audit `src/freegraph/_stategraph.py` for side effects (no user call, no env read, no I/O, no thread) and fix any deviation; confirm `debug` is hard-coded from the keyword only (X-9)

**Checkpoint**: US6 independently passes; the red lines (zero env / zero egress) hold inside `compile()`.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: 差分、验收脚本、文档、下游接线、门禁、双向追溯

- [X] T040 [P] Extend `tests/differential/parity_probe.py`: add the `CompileScenario` model + `_run_compile_scenarios()` with the discrete summary from `contracts/upstream-parity.md` §3.1, then add **D-75…D-91** and wire them into `run_all()` so `-k compile` selects them (upstream absent ⇒ empty list ⇒ skip)
- [X] T041 [P] Add pytest wrappers for the compile scenarios in `tests/differential/test_parity_probe.py` (skip when upstream is absent; report per-scenario verdict)
- [X] T042 Change `main()` / `_facade_ready()` in `harness/demo/graph_core.py` to **run A3 first, then probe `invoke`**: ① `compile()` still unavailable ⇒ exit **2** as before; ② `compile()` works and `invoke()` raises `NotImplementedError` ⇒ **after `case_build_and_compile` (A3) has run and passed**, print `[环境未就绪]` and exit **2**; ③ both work ⇒ run the whole suite. **MUST NOT** use "product has 6 methods" as the readiness test (that would make `graph_core` exit **1** and break `tests/runtime/test_acceptance_script.py`'s `rc == 2` assertion)
- [X] T043 [P] Update `README.md` factually: the `StateGraph` row's "`compile` 待 B7F2" → "`compile` 已交付（B7F2）；`invoke` 待 B7F3"; add the explicit "v1 不支持 `Store`" statement next to the `store=` keyword note, **and the checkpointer deferral "checkpointer 的行为归 B14F1"** (SC-015)
- [X] T043b Add documentation test in `tests/facade/test_compiled_graph.py` (Polish · **after T043**): `README.md` contains the explicit "v1 不支持 `Store`" statement and the checkpointer deferral to B14F1 (assert the exact substrings introduced by T043)
- [X] T044 [P] Update `harness/demo/README.md`'s soft/hard assertion list factually (`compile` no longer a stub; `invoke` still B7F3)
- [X] T045 Create `harness/verification/B7F2/acceptance.py` **with header**: one-click acceptance covering A1–A3, the 3 core errors, the 6 static-interrupt forms, injection read-back + warning count, snapshot independence, zero user calls, and the frozen private field names
- [X] T046 Create `harness/verification/B7F2/manual-verification.md`: five sections (环境 / 步骤 / 实际输出 / 结论 / 遗留问题) + source coverage (E-25…E-55 · D-75…D-91) + the EV-1a/b/c acknowledgment (承接 B7F3 / B8F1 / B22F1 / B23F1 / B25F1) + the X-9 / X-11 / X-12 acknowledgment text
- [X] T047 [P] Add B7F2 to the records table in `harness/verification/README.md`
- [X] T048 [P] Downstream wiring **D-1**: append a "B7F2 → B7F3" block to `harness/features/B7F3_invoke返回完整状态.md` (`invoke` MUST drive L2 `run_graph` with `_spec`; new channel instances per run; no second execution path)
- [X] T049 [P] Downstream wiring **D-2**: append a "B7F2 → B8F1" block to `harness/features/B8F1_条件边路由与fresh读.md` (read `compiled._conditional_edges` and fill `GraphSpec.conditional_edges`; routing consumes only the L2 field; MUST NOT import `_stategraph` / `_ConditionalEdgeSpec`; no re-normalization of `path_map`)
- [X] T050 [P] Downstream wiring **D-3**: append a "B7F2 → B8F3" block to `harness/features/B8F3_节点别名与context通道.md` (read `_builder_spec.node_records[*].alias` by field name)
- [X] T051 [P] Downstream wiring **D-4**: append a "B7F2 → B14F1" block to `harness/features/B14F1_Checkpointer协议与MemorySaver.md` (B14F1 MUST add the upstream-identical compile-time checkpointer type check)
- [X] T052 [P] Downstream wiring **D-5**: append a "B7F2 → B22F1" block to `harness/features/B22F1_get_graph与draw_mermaid.md` (export structure from `_spec` + `_conditional_edges`; no re-parsing of builder state)
- [X] T053 Run the full regression and the affected gates: `pytest -q`, `gate_G14` (facade zero implementation body), `gate_G17` (facade import/env/IO), `gate_G19` (compat matrix), `gate_G20`/`G30` (signature headers), `gate_G25` (layer direction · L3 single file), `gate_G26` (network static), `gate_G27` (zero egress), `gate_G29` (read-only baseline diff + acceptance exit codes); record every command and outcome into `harness/verification/B7F2/manual-verification.md`
- [X] T054 Verify bidirectional traceability: every SC in the two traceability tables below resolves to at least one **test/executable** task; every task resolves to at least one FR/SC or an explicitly labelled process obligation; confirm the spec's `D-75…D-91` rows match the probe implementation (flag any mismatch for a spec patch instead of silently diverging)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies — start immediately
- **Foundational (Phase 2)**: depends on Setup; **T013 MUST land in the same batch as T005–T012** (otherwise `tests/facade/test_facade.py` goes red) and Phase 2 MUST end green
- **User Stories (Phases 3–8)**: all depend on Phase 2; they may run in parallel (different test files) or sequentially in priority order
- **Polish (Phase 9)**: depends on all desired user stories; **T042 MUST precede T053** (the gate/regression run asserts exit code 2) · **T043 MUST precede T043b** (the doc assertions read the README text written by T043) · **T043b MUST precede T053**

### User Story Dependencies

- **US1 (P1)**: after Phase 2 — independent
- **US2 (P1)**: after Phase 2 — independent (T020 is behaviour-only; the README text assertions moved to **T043b** right after T043)
- **US3 (P1)**: after Phase 2 — independent
- **US4 (P2)**: after Phase 2 — independent
- **US5 (P2)**: after Phase 2 — independent
- **US6 (P3)**: after Phase 2 — independent

### Within Each User Story

- Tests are written **before** the audit/fix task of that story
- Audit tasks only touch `src/freegraph/_stategraph.py` — tasks touching that file **MUST NOT** be parallelised with each other (T010 · T012 · T017 · T021 · T026 · T030 · T035 · T039)
- Each story ends with its checkpoint before the next priority starts (if sequential)

### Parallel Opportunities

- Setup: T002 / T003 (different files)
- Phase 3–8 test tasks marked `[P]` are in **different test files** except within the same file — same-file tasks are kept sequential
- Polish: T040 / T041 / T043 / T044 / T047 / T048–T052 are independent files

---

## Parallel Example: US3 + US4 (after Phase 2)

```bash
# US3 — validation matrix (one file, sequential within it)
Task: "T022 [US3] Add the 3 core error tests in tests/facade/test_compile_validation.py"
Task: "T023 [US3] Add the CV matrix tests in tests/facade/test_compile_validation.py"
Task: "T024 [US3] Add the NV reverse-assertion tests in tests/facade/test_compile_validation.py"
Task: "T025 [US3] Add the exception-surface test in tests/facade/test_compile_validation.py"

# US4 — static interrupts (a different file ⇒ parallel with US3)
Task: "T027 [P] [US4] Add the 6-form tests in tests/facade/test_compile_interrupt.py"
Task: "T028 [P] [US4] Add the byte-equality test in tests/facade/test_compile_interrupt.py"
```

---

## Implementation Strategy

### MVP First (US1 only)

1. Phase 1 (T001–T004)
2. Phase 2 (T005–T013) — **baseline MUST be green here**
3. Phase 3 (T014–T017)
4. **STOP and VALIDATE**: `compile()` 无参可调用 + 6 方法 + `graph_core.py` A3 组；这是**MVP 六项最小交付集的第 2 项**

### Incremental Delivery

1. Setup + Foundational → 机械主链可用（compile 不再抛 `NotImplementedError`）
2. US1 → 能力面判据闭环（A1 / A2 / SC-001 / SC-004）
3. US2 → 注入项 + `store` 警告（A3 / SC-002 / SC-015）
4. US3 → 编译期校验清单（SC-003 / SC-006 / SC-008）
5. US4 → 静态断点（SC-005 / SC-007）
6. US5 → 快照与规格（SC-009…SC-012）
7. US6 → 零副作用（SC-005 / 红线）
8. Polish → 差分 / 验收 / 文档 / 接线 / 门禁（SC-013 / SC-014 / SC-016）

### Parallel Team Strategy

1. 团队一起完成 Phase 1 + Phase 2（T013 必须同批）
2. 之后：开发 A = US1 + US2（`test_compiled_graph.py`）；开发 B = US3（`test_compile_validation.py`）；开发 C = US4 + US5（`test_compile_interrupt.py` / 追加到 `test_compiled_graph.py`）⚠️ 同文件任务须协调
3. 最后合并 Polish（`src/freegraph/_stategraph.py` 的审计任务需**串行**）

---

## SC → Tasks 追溯（判据级）

| SC | 判定任务 | 说明 |
|---|---|---|
| SC-001 | T014 · T017 · T042 · T045 | 无参 `compile()` 返回非空产物 + `graph_core` A3（先跑 A3、再以 rc=2 结束）+ acceptance |
| SC-002 | T018 · T019 · T042 · T045 | `checkpointer=None, store=None` 被接受 + 身份可读 + `graph_core` A3 的 `store`/`checkpointer` 关键字用例 |
| SC-003 | T022 · T025 · T045 | 3 类核心错误 + 异常类型面 |
| SC-004 | T014 · T015 | 6 方法全在 + 零 `AttributeError` |
| SC-005 | T036 · T037 · T038 | 用户函数计数 0 + 零 env / 零出站 + 导入面 |
| SC-006 | T023 · T024 · T026 | CV 14 项 + NV 7 项 + 单一真源 |
| SC-007 | T027 · T028 · T029 | 6 形态 + 逐字同款 + 归一值可见 |
| SC-008 | T022 · T023 · T014 | 单源 `END` 过滤 / 多源 V-16 / `__parent__` + 6 方法异常 |
| SC-009 | T023 · T034 | 适配正确性 + 顺序与确定性 |
| SC-010 | T033 · T032 · T015 | 冻结字段名 + 条件边映射形状 + `conditional_edges` 恒空 + 11 键 |
| SC-011 | T032 | 通道零残留 + 两映射独立 |
| SC-012 | T031 · T034 | 快照隔离 + 结构等价 |
| SC-013 | T013 · T053 | 公开快照不变 + 门禁（「11 键冻结」属 SC-010 的 I-1） |
| SC-014 | T017 · T053 | 最小图可编译 + `target.py` diff 为空 |
| SC-015 | T018 · T019 · T020 · T043b | 注入项可读 + 警告计数 + 文档写明（T043b 紧随 T043） |
| SC-016 | T040 · T041 | 差分 `D-75…D-91` 判词一致 |

> 每条 SC 至少挂一条**测试 / 可执行判定**任务；**实现任务不单独充当判据覆盖**（宪法 v1.11.0）。

---

## 附录 · 任务 → FR / SC 反向追溯

> 宪法 v1.11.0 原则 VI：追溯表 MUST **双向**。本表与上方「SC → Tasks」共同构成双向追溯；T054 校验完整性。

| 任务 | 对应 FR / SC | 任务 | 对应 FR / SC |
|---|---|---|---|
| T001 | 过程义务：基线确认 | T002 | 过程义务：测试夹具（判据由 T014–T039 承担） |
| T003 | 过程义务：证据可复现（E-25…E-55 · 原则 VIII） | T004 | 过程义务：测试骨架 |
| T005 | FR-002 / FR-010 / SC-015 | T006 | FR-011 / FR-024 / SC-004 / SC-008 |
| T007 | FR-013 / SC-007 | T008 | FR-004 / FR-007 / SC-009 |
| T009 | FR-009 / SC-010 | T010 | FR-001 / FR-003 / FR-008 / FR-019 / SC-001 |
| T011 | FR-016 / 裁定 14 / SC-015 | T012 | FR-017 / SC-013 |
| T013 | FR-011 / SC-004 / SC-013 | T014 | FR-001 / FR-002 / FR-011 / SC-001 / SC-004 |
| T015 | FR-010 / SC-010 / SC-013 | T016 | FR-019 / SC-012 / SC-013 |
| T017 | FR-001 / FR-020 / SC-001 / SC-014 | T018 | FR-016 / SC-002 / SC-015 |
| T019 | FR-016 / 裁定 14 / SC-015 | T020 | FR-016 / SC-015（行为面） |
| T021 | FR-016 / SC-015 | T022 | FR-005 / SC-003 / SC-008 |
| T023 | FR-005 / FR-007 / SC-003 / SC-006 / SC-008 / SC-009 | T024 | FR-006 / SC-006 |
| T025 | FR-018 / SC-003 | T026 | FR-005 / FR-006 / SC-006 |
| T027 | FR-013 / FR-014 / SC-005 / SC-007 | T028 | FR-014 / SC-007 |
| T029 | FR-010 / FR-014 / SC-007 | T030 | FR-013 / FR-014 / SC-005 / SC-007 |
| T031 | FR-019 / SC-012 | T032 | FR-012 / SC-011 |
| T033 | FR-008 / FR-009 / FR-010 / SC-010 | T034 | FR-021 / SC-009 / SC-012 |
| T035 | FR-012 / FR-019 / SC-011 / SC-012 | T036 | FR-015 / SC-005 |
| T037 | FR-015 / FR-023 / SC-005 | T038 | FR-023 / SC-005 |
| T039 | FR-015 / FR-023 / SC-005 | T040 | FR-005 / FR-006 / SC-016 |
| T041 | SC-016 | T042 | FR-022 / SC-014 |
| T043 | FR-016 / 原则 X / SC-015 | T044 | 原则 X / SC-001 |
| T045 | SC-001…SC-015 | T046 | 原则 V / EV-1 |
| T047 | 原则 V | T048 | D-1 |
| T049 | D-2 | T050 | D-3 |
| T051 | D-4 / FR-025 | T052 | D-5 |
| T053 | SC-013 / SC-014 / FR-022 / FR-024 | T054 | 原则 VI（双向追溯） |
| T043b | FR-016 / 原则 X / SC-015（文档面） | — | — |

---

## Notes

- `[P]` 仅用于不同文件且无未完成依赖的任务；**同一文件**（尤其 `src/freegraph/_stategraph.py`）的审计任务 MUST 串行。
- 本 feature **不实现** `invoke()` / `stream()` / `get_graph()` / 条件边求值 / checkpointer 与 store 的行为 / 别名语义。
- `harness/demo/target.py` 是**只读基准**；任何任务都不得修改它（G29 断言 diff 为空）。
- `harness/demo/graph_core.py` 在本 feature 后**仍退出码 2**（`invoke` 属 B7F3）——由 T042 的守卫改造保证；**不是失败**。
- **不新增源文件**：`src/freegraph/_stategraph.py` 是 L3 唯一的实现落点（层注册表冻结 · G25 禁 L3→L3）。
- 门禁 3 / 4 / 5 的端到端部分按 plan 的 EV-1a / EV-1b / EV-1c 承接 **B7F3 / B8F1 / B22F1 / B23F1 / B25F1**；本 feature **不写永久红 CI**。
- G22「场景②」的运行期断言不在本 feature 点亮；由 B7F3 承接（B3F1 裁定 22 · H-6）。T053 须记录「未点亮，承接 B7F3」。
- 差分编号 **D-75…D-91**；设计决策编号 **DD-01…DD-18**；偏离编号 **X-1…X-12**；裁定编号 **1…14** —— 四套编号 MUST NOT 混用。
- `store=` 的警告机制是 **`warnings.warn`**（用户裁定 A · 裁定 14），**不是** `logging`；上游的「已编译后改图」提示才是 `logging`（E-49/E-50），本 feature **不复制**它。
- 顺序要求：**T042 → T053**、**T043 → T043b → T053**（`T043b` 沿用仓库既有的「同阶段子标号」惯例，如 **B6F1 的** `T032b`）；T053 之前完成 T040 / T041（差分）；T046 在 T053 之后补入实际输出；T054 最后完成。
- **T013 是本 feature 唯一「同批必做」的既有测试改造**（4 处 compile 桩断言：含 `test_not_wired_compile_reports_b7f2`）；改造方向是**替换为反面断言**，不是删除。
- **T042 的口径**：`graph_core` **先跑 A3 再探 `invoke`**；`invoke` 未就绪 ⇒ A3 通过后以退出码 **2** 结束。**MUST NOT** 用「6 方法能力面」当就绪判据（会打红既有 `rc == 2` 硬断言）。
- **T043b** 属 Polish（紧随 **T043**）：README 的「v1 不支持 `Store`」等文本断言；US2 的 **T020** 只做**行为**断言。
- **CV-13 例外**：`path_map` 形态在 `add_conditional_edges` 时即失败（早于 `compile()`）⇒ 其用例 MUST 包裹**登记调用**（T023）。
- **plan 的 Phase A–E 与 tasks 的 Phase 1–9 的映射**：A→T005–T006 · B→T007–T011 · C→T022–T026 · **D→T014–T039 + T040–T041** · **E→T042–T054（含 T043b）**（**以 tasks 的顺序为准**）。

---

# 2026-12-13 增量 · compile 注入面生效（checkpointer=bool / cache / transformers）

> **权威输入** = `spec.md` 增量节（Session 2026-12-13 Q1…Q5 · **FR-026…FR-032** ·
> **SC-017…SC-022**）+ `plan.md` 增量节（**DD-19…DD-25** · R-15…R-20 · 冻结断言扫描清单 ·
> W-1…W-5）+ `research.md` §7（**E-56…E-64** · **DR-17…DR-22**）。
> 本节按「**拆分而不删**」追加；基线 T001…T054 保留为历史。
> **Tests 理由同基线**：SC-017…SC-022 要求可执行判据（宪法原则 VI / v1.11.0）。
> 增量三项均属 **User Story 2（编译时能注入可插拔能力）** 的生效面扩展 ⇒ `[US2]` 标签。

## 增量 Format / 路径约定 / 阶段映射

- 格式与基线相同：`- [ ] [TaskID] [P?] [Story?] 描述 + 文件路径`。
- 实现落点仍是 **L3 单文件** `src/freegraph/_stategraph.py`（层注册表冻结 · G25 禁 L3→L3 ·
  **MUST NOT 新增 src 源文件**）；新文件仅允许出现在 `tests/` 与 `harness/`（带署名头 G5/G20/G30）。
- **plan 增量阶段 F–J ↔ 本节任务**：F→T058–T060 · G→T061–T063 · H→T064–T067 · I→T068 · J→T069–T075。
- **顺序约束**：Phase 11 → 12 → 13 **串行**（共享 `src/freegraph/_stategraph.py` 与差分文件）；
  Phase 14 在三者之后；T056 / T057 可与 Phase 10 其余任务并行。

## Phase 10: 增量 Setup（共享基础设施）

**Purpose**: 基线确认 + 证据脚本扩展 + 差分编号碰撞留档

- [X] T055 基线确认 + 红点预登记：运行全量 `pytest -q` 记录 pass/skip/fail 三数；对照 plan「冻结断言扫描清单」**9 项候选**逐条核对并登记为**候选**（① `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt:41` ② 契约层 49 pin ×4：`tests/contracts/test_b14f1_contracts.py:149` / `test_b29f1_contracts.py:282` / `test_b31f1_contracts.py:56` / `test_protocols.py:633` ③ `tests/facade/test_stategraph_audit.py:141-153` ④ `tests/persistence/test_b31f1_freeze_guards.py:95-102` ⑤ `vars(compiled)` 13 键 pin ⑥ B31F1 store 四处（`tests/facade/test_compiled_graph.py` ×3 + `tests/differential/parity_probe.py` D-78 `store_warning_count`）⑦ B29F1 cache pin（`test_b29f1_*` + `test_b29f1_node_policy_parity.py`）⑧ `stream_events` 拒绝 `transformers` kwarg 的断言 ⑨ 裁定 14 剩余半旧断言）⇒ 登记落 `harness/verification/B7F2/manual-verification.md` 增量节（**只登记候选 · 实测收口 = T068** · 宪法 v1.11.0）；**MUST NOT** 改任何断言
- [X] T056 [P] 扩展 `harness/verification/B7F2/probe_upstream.py`（带署名头）：复现 `research.md` §7 的 **E-56…E-64** —— 重点实测 checkpointer bool **四分支顺序**（`False` 最优先 / config 覆盖键 `"__pregel_checkpointer"` / 根图 `True` ⇒ `RuntimeError` 文案逐字 / 透传）与 cache / transformers 消费点；`langgraph` 缺席即干净 skip（沿用 E-25…E-55 纪律）
- [X] T057 [P] 差分编号碰撞扫描留档：确认本增量取 `tests/differential/test_b7f2_injection_parity.py` 的**文件内局部编号 `D-01…D-08`**（B31F1 / B33F1 先例 · DD-25）；记录全仓现状（全局四位最大 = D-3508 · B6F1 已占用 `D-72` ⇒ **不取**四位前缀段）；结果登记 manual-verification 增量节

**Checkpoint**: 基线三数 recorded、证据脚本可复现 E-56…E-64、编号方案锁定。

## Phase 11: User Story 2 增量 A - `checkpointer=bool` 运行期语义生效 (FR-026 · SC-017) · plan Phase F

**Goal**: `compile(checkpointer=True/False)` 的运行期语义逐字对齐上游（含顺序怪癖）。

**Independent Test**: 对最小图分别以 `True` / `False` / `True`+config 覆盖 / `False`+config 覆盖
运行 `invoke`，断言：无 saver 语义 / `RuntimeError` 文案逐字 / config 值生效不 raise / 仍无 saver
（`False` 最优先）。

- [X] T058 [US2] 单测先红：新建 `tests/facade/test_compile_injection_activation.py`（带署名头）—— ① `compile(checkpointer=True)` / `compile(checkpointer=False)` 被接受且 `compiled.checkpointer` 身份保留；② `invoke`（`False`）⇒ 无 saver 语义（同 `thread_id` 两次运行状态不互通 · 零 checkpoint 写入）；③ `invoke`（`True`）⇒ `RuntimeError` 且消息**逐字** `checkpointer=True cannot be used for root graphs.`；④ `stream` / `stream_events`（`True`）同样 raise；⑤ config 覆盖：`compile(True)` + `{"configurable": {"__pregel_checkpointer": <stub>}}` ⇒ 用 config 值且**不** raise；⑥ **顺序怪癖**：`compile(False)` + 同一覆盖 ⇒ 仍无 saver（`False` 最优先 · E-56）；⑦ 状态读取 / 时间旅行入口（`get_state` / `update_state`）bool ⇒ 既有 `require_saver` 显式错误口径**不变**（R-20）
- [X] T059 [US2] 实现（串行 · `src/freegraph/_stategraph.py`）：新增模块级私有函数 `_resolve_run_checkpointer(compiled_checkpointer, config)` —— **四分支顺序逐字 = E-56**（`langgraph/pregel/main.py:2579-2586`）：① `compiled_checkpointer is False` ⇒ `None`（**最优先**）；② config 的 `configurable` 含字面键 `"__pregel_checkpointer"`（锚点 `langgraph/_internal/_constants.py:39` · 零 langgraph import ⇒ 字面量 + 注释）⇒ 用 config 值；③ `is True` ⇒ `raise RuntimeError("checkpointer=True cannot be used for root graphs.")`（文案逐字）；④ 否则透传；config 兼容 `RunConfig` / `Mapping` 双形态（沿既有 `resolve_config` 口径）；接线 `CompiledGraph.invoke`（`run_graph(checkpointer=...)` 改传解析值 · config 透传纪律不变）与 `_stream_main_loop`（`stream` / `stream_events` 单点覆盖 · `checkpoints` 档 `StreamCheckpointWriter` 条件改用解析值）；**L2 零改动**（`effective_checkpointer` bool→None 保留为直调兜底 · DR-18）；T058 转绿
- [X] T060 [P] [US2] 差分：新建 `tests/differential/test_b7f2_injection_parity.py`（带署名头 · 上游缺席即 skip · 仿 `test_b31f1_store_parity.py` 独立文件先例 · CI 钉 `langgraph==1.2.11` 真跑）：**B7F2 注入差分 D-01**（`False` ⇒ 两侧同无 saver）/ **D-02**（`True` 根图 ⇒ 两侧同 `RuntimeError` 文案逐字）/ **D-03**（config 覆盖两侧同）/ **D-04**（`False`+覆盖 ⇒ 两侧同仍无 saver · 怪癖）/ **D-05**（状态读取入口 bool 口径对照 · R-20 实证结果登记）；判词三态（SAME / DIFF 带 note / STRICTER 带 note）

**Checkpoint**: SC-017 可判定；`pytest tests/facade/test_compile_injection_activation.py tests/differential/test_b7f2_injection_parity.py -q` 绿（或上游缺席 skip）。

## Phase 12: User Story 2 增量 B - `cache=` 后端注入生效 (FR-027 / FR-028 · SC-018 / SC-021) · plan Phase G

**Goal**: `compile(cache=<后端实例>)` 成为 B29F1 移交的缓存后端注入点；缺省行为不变。

**Independent Test**: 注入记录型 stub 后端 + 节点 `cache_policy` ⇒ 第二次运行命中且 stub 被消费；
`cache=None` ⇒ B29F1 缺省 `_InProcessNodeCache` 行为逐字不变（命中 / TTL / clear）。

- [X] T061 [US2] 单测先红：新建 `tests/facade/test_compile_cache_injection.py`（带署名头）—— ① 注入自定义 stub 后端（记录 `get` / `set` / `clear` 调用）+ 节点 `cache_policy` ⇒ 同输入第二次运行**命中**且 stub 后端被消费（注入优先 · DD-21）；② `cache=None` ⇒ 缺省 `_InProcessNodeCache` 行为不变（命中 / 过期即删 / `clear` · B29F1 X-02 口径回归）；③ TTL 过期不命中；④ **零第三方 import**：生效路径 AST 扫描（`_stategraph.py` 本增量新增 import 面 = 零第三方）且 `dependencies = []` 不变（SC-021）
- [X] T062 [US2] 实现（串行 · `src/freegraph/_stategraph.py`）：新增单点私有函数 `_effective_node_cache()`：`self.cache if self.cache is not None else self._node_cache`；`invoke` / `_stream_main_loop` 的 `node_cache=` 改传派生值；**零新增实例键**（`vars(compiled)` 恒 13 键）；`src/freegraph/runtime/_node_cache.py` 本体**零改动**（DR-19 / DD-21）；serde 差异（引用存储 vs 上游 `dumps_typed` · E-63）以注释登记不实现序列化；T061 转绿
- [X] T063 [P] [US2] 差分：向 `tests/differential/test_b7f2_injection_parity.py` **追加**（同文件 ⇒ 在 T060 之后串行）：**B7F2 注入差分 D-06**（`compile(cache=InMemoryCache())` 的命中可观察面两侧一致）/ **D-07**（`cache=None` 缺省后端 = B29F1 X-02 · DIFF note：上游缺省不生效 vs freegraph 缺省生效 —— **B29F1 已登记 · 只注记不重复登记**）

**Checkpoint**: SC-018 / SC-021 可判定；B29F1 既有 pin（扫描清单 #7）**恒绿**。

## Phase 13: User Story 2 增量 C - `transformers=` 持有面 + 类型收紧 (FR-029 / FR-032 · SC-019) · plan Phase H

**Goal**: 实证结论（纯流式消费 · DR-17）落地为「B7F2 持有面就绪 + 注解收紧」；消费 owner 登记不越界。

**Independent Test**: `compile(transformers=[fn])` ⇒ `compiled.transformers` 身份保留可读；
注解静态可解析；`stream_events` 拒绝 `transformers` kwarg 的现状不变（TypeError 文案不变）。

- [X] T064 [US2] 单测先红：新建 `tests/facade/test_compile_transformers.py`（带署名头）—— ① `compile(transformers=[fn])` ⇒ `compiled.transformers` 可读（`is` 同一对象 · X-12 命名不变）；② `compile()` 的 `transformers` 注解**静态可解析**（`get_type_hints` 或注解字符串含 `Sequence` / `Callable` 形态）；③ `stream_events` 仍拒绝 `transformers` 等 kwarg（`TypeError` 消息文案不变 · `_stategraph.py:1099-1106` 现状 · 消费面属 B8F2 · DD-23）
- [X] T065 [US2] 实现（串行 · `src/freegraph/_stategraph.py`）：`compile()` 的 `transformers` 注解收紧为 `Sequence[Callable[[tuple[str, ...]], Any]] | None = None`（纯 typing · 零新符号 · `Sequence` / `Callable` 已在 `:42` 导入）；`cache` 保持 `Any` + docstring 写明**结构化契约**（`get` / `set` / `clear` 三方法 · 对位上游 `BaseCache` 同步面 `langgraph/cache/base/__init__.py:15-48` · freegraph 无 serde 差异 = B29F1 KR-5 已登记）；模块 docstring 追加 2026-12-13 增量注记（三注入项生效 / store 归 B31F1 / debug · async 范围外）；T064 转绿
- [X] T066 [US2] 快照同批更新：`specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt:41` 的 `transformers` 注解行（**更新非放宽** · B19F1 `tracer` 先例）；`tests/facade/test_api_snapshot.py` 同批绿；**MUST NOT** 用「重新生成快照」掩盖其它漂移（R-18）
- [X] T067 [P] [US2] 差分 + 实证记录链核对：向 `tests/differential/test_b7f2_injection_parity.py` **追加**（同文件 ⇒ 在 T063 之后串行）：**B7F2 注入差分 D-08**（持有面：`compiled.transformers` vs 上游 `compiled.stream_transformers` · X-12 命名差异 note）；核对 **SC-019 实证记录链** = `research.md` §7 E-61 / DR-17 在位且与 spec FR-029 一致（记录已存在 ⇒ 本步只核对）

**Checkpoint**: SC-019 可判定；契约层 49 pin（扫描清单 #2）**恒绿**（零 L1 改动）。

## Phase 14: Polish & Cross-Cutting（增量 · 承接义务①②③）· plan Phase I / J

- [X] T068 **冻结断言实测收口**（承接义务① · 宪法 v1.11.0 / v1.14.0）：运行全量 `pytest -q`；对照 T055 预登记的 9 项候选逐条判定；**变红者**逐条回填 `harness/verification/B7F2/manual-verification.md` 增量节（`文件:行号 + 变红原因 + 替换判据` · **MUST NOT 弱于原判据**）；「预期恒绿」项（#2–#8）一旦变红 = **违规信号** ⇒ 回修实现而非改断言；实测结果回写 plan 扫描清单
- [X] T069 [P] `harness/verification/B7F2/acceptance.py` **增量节**（承接义务② · 同批同步）：bool 三形态 + 顺序怪癖 / cache 注入 + 缺省回归 / transformers 持有面 / 零依赖门禁 / allowlist 冒烟（既有 `with_allowlist` 路径可达 · DD-20 / DR-22）；执行并记录输出
- [X] T070 `harness/verification/B7F2/manual-verification.md` 增量节：五段式 + E-56…E-64 来源覆盖 + B7F2 注入差分 D-01…D-08 判词表 + **追认包 = 一个 feature 一次签署**（宪法 v1.18.x 计数口径 · **增量轮 = 独立闭环 = 独立额度**先例：B8F2 manual-verification §6.10（发起者 2026-12-10 拍板 · 待宪法修订收编）/ B16F1 I-7 · 处数 > 1 逐条列明一次签署：**快照 `:41` 注解行 / checkpointer 运行期行为补全 / cache 注入面**）+ **DD-22 缺口登记**（cache config 覆盖键 `__pregel_cache` ⇒ owner = B7F2 后续增量 · COMPAT 登记 · 不写成「留给 v2」）+ T068 实测结果 + W-1…W-5 承接注记
- [X] T071 `COMPAT.md` 核对销账：B7F2 行（:37）+ 串行步 21（:106）+ 功能域行；**transformers 半的销账措辞 MUST 写明「注入面就绪（compile 持有 + 注解收紧）· 消费 owner = B8F2 后续增量（sync v3 StreamMux）/ B30F1（async）」**（防 B8F2 重复销账 · R-19）；`debug` / async / `store`（B31F1 已销）**不得**随之销账；机读段按现行口径重读（门面 **11** / 契约层 **49** / runtime **32**）+ `tests/runtime/test_b24f1_compat.py` 基线授权差异同步（承接义务③）
- [X] T072 [P] `specs/b7f2-compile/contracts/` 增量节：`compile-contract.md` 追加注入面生效契约行（resolver 四分支 / `_effective_node_cache` 两级回落 / transformers 持有面与消费 owner）；`upstream-parity.md` 追加 B7F2 注入差分 D-01…D-08 判词 + P-09 / P-17 / D-78 历史核对注记（**拆分而不删**）
- [X] T073 [P] 下游接线 **W-1…W-5**（只接线 · 逐条最小改动）：`harness/features/` 相应文件追加承接注记 —— B7F3（resolver **单点复用** · MUST NOT 另写 bool 解释）/ B8F2（transformers 消费面 = 后续增量 · `stream_events` kwarg 扩签名走契约修订）/ B29F1（X-02 注记）/ B14F1（D-4 时序不同层核对 + X-06 `True` 半翻转）/ B30F1（async 面）+ `harness/features/README.md` 登记 + 对应立项提示词初稿承接注记（含 **B7F2 后续增量 = cache config 覆盖**）
- [X] T074 [P] 跨 spec 注记（**只核对 · 零实现**）：`specs/b29f1-node-policies/spec.md` X-02 行追加增量注记（`compile(cache=)` 注入面已落地 · 拆分而不删）；`specs/b14f1-checkpointer-memory-saver/spec.md` X-06 行追加增量注记（`True` 半已翻转：根图 `True` ⇒ 运行期 `RuntimeError` · 拆分而不删）
- [X] T075 全量回归 + 门禁 + 追溯校验：`pytest -q` 全绿 + 受影响门禁（G14 / G17 / G19 / G20 / G25 / G26 / G27 / G29 / G30）+ 零依赖 AST 门禁；结果记录 manual-verification；校验**增量追溯表**双向完整（SC-017…SC-022 ↔ T055…T075 · T054 先例）；`harness/demo/target.py` diff 为空（G29）

**Checkpoint**: 承接义务三条全部落地；追认包可签署；COMPAT 销账口径无重复 / 无遗漏。

## 增量 Dependencies & Execution Order

```text
Phase 10 (Setup)          T055 ─┬─ T056 [P]
                                └─ T057 [P]
Phase 11 (checkpointer)   T058 (红) → T059 (实现·绿) → T060 [P] (差分)
Phase 12 (cache)          T061 (红) → T062 (实现·绿) → T063 [P] (差分·追加)
Phase 13 (transformers)   T064 (红) → T065 (实现) → T066 (快照同批) → T067 [P] (差分·追加 + 记录链)
Phase 14 (Polish)         T068 → T069 [P] / T070 / T071 / T072 [P] / T073 [P] / T074 [P] → T075
```

- **串行硬约束**：T059 / T062 / T065 同改 `src/freegraph/_stategraph.py`；T060 / T063 / T067 同append
  `tests/differential/test_b7f2_injection_parity.py`；T065 → T066 **必须同批**（否则快照红）。
- **并行机会**：T056 ∥ T057 ∥ T055；Phase 11/12/13 之间**不并行**（共享文件）；T069 / T072 / T073 /
  T074 互不同文件可并行；每个 US 增量阶段内部「测试先红 → 实现转绿」沿用 B31F1 TDD 纪律。

## 增量追溯表（宪法 v1.11.0 判据级 · 双向）

### FR → 任务

| FR | 任务 |
|---|---|
| FR-026（checkpointer=bool 运行期语义） | T056 · T058 · T059 · T060 |
| FR-027（cache 后端实例注入） | T061 · T062 · T063 |
| FR-028（serde 差异 + 零依赖） | T061 · T062 · T069 · T075 |
| FR-029（transformers 语义与归属） | T064 · T065 · T067 · T073 |
| FR-030（store 不重复实现） | T055 · T068 · T074 |
| FR-031（范围外项 owner） | T055 · T070 · T073 |
| FR-032（类型收紧与冻结面） | T064 · T065 · T066 · T068 |

### SC → 任务

| SC | 任务 |
|---|---|
| SC-017（checkpointer=bool 判据） | T058 · T060 |
| SC-018（cache 判据） | T061 · T063 |
| SC-019（transformers 判据 + 实证记录链） | T064 · T067 |
| SC-020（store 只核对） | T055 · T068 · T074 |
| SC-021（零依赖红线） | T061 · T069 · T075 |
| SC-022（承接义务三条） | T068 · T069 · T070 · T071 · T075 |

## 增量 Notes

- **编号纪律（五套不混用）**：差分 = **B7F2 注入差分 D-01…D-08**（`test_b7f2_injection_parity.py`
  文件内局部编号 · 跨文档引用必须带限定词）· 决策 DD-19…DD-25 · 研究 DR-17…DR-22 · 取证
  E-56…E-64 · 与基线四套（D-75…D-91 / DD-01…DD-18 / X-1…X-12 / 裁定 1…14）**MUST NOT** 混用。
- **零改动面**：L1（`contracts.__all__` 恒 **49**）· L2（`runtime/**` 零改动）· `vars(compiled)`
  恒 **13** 键 · 门面导出面 · `harness/demo/target.py`（只读）· `harness/demo/graph_core.py`
  （本增量零改动 · A3 口径不变）。
- **MUST NOT 实现**（owner 已写死 · FR-031 / DD-22 / DD-23）：`debug=` 行为（B19F1+）· async 面
  `ache` / `atransformers` / `aget` / `aset` / `aclear` / `astream_events`（B30F1）· StreamMux /
  v3 transformers 消费（B8F2 后续增量）· store 任何重复实现（B31F1 已兑现）· cache 的 config 级
  覆盖键 `__pregel_cache`（B7F2 后续增量 · T070 登记）。
- **追认 = 1 次**（宪法 v1.18.x · 一个 feature 一次签署；T070 内处数逐条列明）；未追认前 MUST NOT 合入。
- **T068 的「预期恒绿」红点 = 违规信号**：回修实现，MUST NOT 改断言（宪法 v1.14.0）。
- 每完成一个 Phase 跑一次 `pytest -q`，MUST NOT 让基线变红；提交按 Phase 或逻辑组切分。
