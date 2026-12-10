# Tasks: B8F3 · `context` 独立通道 + `RunConfig` 运行期接线（C25 已正式作废）

**Input**: Design documents from `/specs/b8f3-node-alias-context/`

**Prerequisites**: `plan.md`（required）· `spec.md`（required）· `research.md` ·
`data-model.md` · `contracts/context-channel-contract.md` ·
`contracts/alias-removal-contract.md` · `contracts/upstream-parity.md` · `quickstart.md`

**Tests**: **必做** —— 本 feature 的 SC-001…SC-012、D-137…D-144、`graph_core.py` C21 硬断言、
C25 正式作废判据均为判据级要求。每个 user story 先写测试、先失败，再实现。

**Organization**: 按 user story 分组。US1（P1）是 MVP；US2（P2）依赖 US1；
US3（P2，C25 移除）**不依赖** context 载体，可在 Setup 后与 US1 并行；US4（P3）依赖 US1。
> ⚠️ `graph_core.py` / `harness/demo/README.md` 同时被 US1（C21 硬断言）与 US3（C25 清理）修改
> ⇒ **US1 的 T015 必须在 US3 的 T022 之前完成**（同一文件串行）。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行（不同文件、不依赖未完成任务）
- **[Story]**: `US1` / `US2` / `US3` / `US4`（仅 user story 阶段）
- 每个任务都含**精确文件路径**

## Path Conventions

- 单项目：`src/freegraph/` + `tests/` + `harness/`（仓库根）
- 文档 / 契约：`specs/b8f3-node-alias-context/` · `harness/reports/` · `harness/proposals/`

---

## 追溯表（FR → 任务）

| FR | 任务 |
|---|---|
| FR-001 / FR-002 | T008 / T011 / T012 / T013 / T014 / T017 / T018 |
| FR-003 | T011 / T012 / T013 / T014 / T017 / T018 |
| FR-004 / FR-005 | T011 / T012 / T013 / T014 / T016 |
| FR-006 | T026 / T027 |
| FR-007 | T017 / T018 |
| FR-008 | T009 / T010 / T011 / T012 / T018 |
| FR-009 | T011 / T012 / T017 / T018 / T040 |
| FR-010 | T008 / T009 / T010 / T040 |
| FR-011 / FR-012 | T019 / T020 |
| FR-013 / FR-014 | T019 / T020 / T021 / T022 / T023 / T024 / T031 / T032 / T033 / T034 |
| FR-015 | T022 / T023 |
| FR-016 | T020 / T022 / T023 / T025 / T027 / T040 |
| FR-017 | T004 / T040 |
| FR-018 | T008 / T009 / T010 / T040 |
| FR-019 | T012 / T013 / T014 / T016 / T026 / T040 |
| FR-020 | T015 / T023 / T036 |
| FR-021 | T011 / T017 / T018 |
| FR-022 | T005 / T006 / T007 / T030 / T031 / T032 / T033 / T034 / T039 / T040 |

**SC 追溯表**

| SC | 任务 |
|---|---|
| SC-001 | T011 / T012 / T013 / T014 / T016 |
| SC-002 | T017 / T018 |
| SC-003 | T017 / T018 |
| SC-004 | T019 / T020 / T021 / T022 / T023 / T024 / T025 |
| SC-005 | T026 / T027 |
| SC-006 | T012 / T013 / T016 / T040 |
| SC-007 | T028 / T029 |
| SC-008 | T004 / T040 |
| SC-009 | T022 / T023 / T036 / T037 |
| SC-010 | T015 / T023 / T036 |
| SC-011 | T037 / T039 |
| SC-012 | T005 / T006 / T007 / T024 / T030 / T031 / T032 / T033 / T034 / T039 / T040 |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 记录基线、确认上游锚点、**先完成 C25 正式作废的治理层修订**，再进入代码。

- [X] T001 Create `harness/verification/B8F3/` directory and `harness/verification/B8F3/manual-verification.md` with the five-section skeleton (环境 / 步骤 / 实际输出 / 结论 / 遗留问题) and a `§1.1 基线` placeholder.
- [X] T002 Run the real full baseline `.venv/bin/python -m pytest -q tests/` and record passed / skipped / failed / elapsed in `harness/verification/B8F3/manual-verification.md` §1.1 (2026-11-20 collect-only = 1742; do not substitute the collect count for the real run).
- [X] T003 [P] Re-check upstream anchors and versions `langgraph 1.2.11` / `langchain-core 1.7.6`: `langgraph/graph/state.py:667-682` · `pregel/main.py:3783-3843` · `runtime.py:198` · `pregel/_io.py:118` · `types.py:637-646`; update `specs/b8f3-node-alias-context/research.md` §0.1 only if a line number drifted.
- [X] T004 [P] Confirm zero dependency and zero read-only-baseline changes: run `git diff --exit-code -- harness/demo/target.py pyproject.toml`; report the result to T002 / T037 (no manual-file edit in this task).
- [X] T005 Formal C25 retirement: update `.specify/memory/constitution.md` principle VII to the active list **C1–C24 + C26–C27** (C25 retired, number not reused; C26/C27 not renumbered), bump the header revision summary + footer to **1.16.0 (MINOR)**, append the v1.16.0 entry to `.specify/memory/constitution-changelog.md` (what / why / affected principles & features / migration), and sync the same principle-VII text + version in `harness/prompts/init_constitution.md`.
- [X] T006 [P] Update `harness/reports/Q8-图运行时最小契约.md`: mark the C25 row as **officially retired** (tombstone, number not reused), change the active-list references to **C1–C24 + C26–C27**, and add the 2026-11-20 status note; keep the historical C25 text.
- [X] T007 [P] Update `harness/proposals/立项书.md`: §5.2 B8F3 row to **C21/C22 only** (C25 retired; 580/3 is a historical estimate and does not include the C25 removal rework), §5.3 C25 row to retired, §9.2 `graph_core.py` coverage **C1–C24** and remove C25 from the soft-assertion list, §4 architecture `B8(别名)` → `B8(context)`, and fix the §6.3 M2 timing sentence to「fixed script at 21st/63 days; M2 overall at 22nd/66 days」.

**Checkpoint**: C25 is formally retired in the constitution / Q8 / 立项书 before any code change; active contract list is C1–C24 + C26–C27. **治理层修订（T005–T007、T031–T034）已落地但尚未追认**：按宪法 v1.8.0「未追认前 MUST NOT 合入」，追认文字由 T037 落 `harness/verification/B8F3/manual-verification.md`，T039 守卫；在 T037 完成前保持「已完成待追认」状态。

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: context 的**单一运行期载体**与两条运行入口的绑定。US1 / US2 / US4 依赖本阶段；
US3 不依赖本阶段，可在 Setup 后并行开始。

**⚠️ CRITICAL**: 本阶段完成前，US1 / US2 / US4 不开始。

- [X] T008 [P] Create `src/freegraph/runtime/_context.py` (L2 private · `__all__: list[str] = []` · 署名头 · module docstring is first statement): define `_CONTEXT: ContextVar[Any]` (default `None`), `bind_context(context)` (contextmanager with token reset in `finally`), `get_context()`, `_ContextState(dict)` with a **read-only `.context` property** and no `"context"` key, `with_context(view)` (returns the exact input `dict` when context is `None`), and `with_context_arg(arg)` (wraps only `dict` args when context is non-`None`; non-`dict` unchanged). The mapping content remains mutable; only `.context` is read-only.
- [X] T009 [P] Bind context in `src/freegraph/runtime/superstep.py` `run_graph` (around `:2178-2260` / `with bind_run(table):` at `:2244`): enter `bind_context(run_config.context)` for both `_first_graph` and `_resume_graph`; reset in `finally`; MUST NOT change any `run_graph` / `run_super_step` / `run_super_steps` signature.
- [X] T010 [P] Bind context in `src/freegraph/runtime/_stream.py` `StreamSession` (`__enter__` around `:74-118`, `__exit__` around `:119-133`): after `resolve_config(self._raw_config)`, enter `bind_context(run_config.context)` and reset the token in `finally`; MUST NOT mix C21 `context` into `_stream_context.py`'s stream writer / run-id contextvars.

**Checkpoint**: context 载体已绑定；节点视图由 US1 的 T013/T014 接线（本阶段不承诺节点已能读到 `.context`）。

---

## Phase 3: User Story 1 - 运行时上下文独立传递 (Priority: P1) MVP

**Goal**: 节点通过 `getattr(state, "context", None)` 读到 `RunConfig.context`；`invoke` /
`values` 不含 context；`context is None` 时节点入参仍是精确 `dict`。

**Independent Test**: `RunConfig(context={"user":"u1"})` + 单节点图；节点读到值；
`invoke` 终态与 `values` payload 均无 `"context"`；`context=None` 时 `type(state) is dict`。

### Tests for User Story 1

- [X] T011 [P] [US1] Write `tests/facade/test_context_channel.py` (先写、先失败): `invoke` node reads context; `invoke` final key set == schema and has no `"context"`; `stream(..., stream_mode="values")` payloads have no `"context"`; `context=None` ⇒ `getattr(state, "context", None) is None`; `context={}` / `0` / `""` ⇒ non-None path; `RunConfig` mapping form `{"context": ...}` works; `invoke(..., context=...)` / `stream(..., context=...)` raise `TypeError`; context object identity is preserved.
- [X] T012 [P] [US1] Write `tests/runtime/test_context_channel.py` (先写、先失败): no context ⇒ `type(state) is dict`; context non-None ⇒ `isinstance(state, dict)` and `type(state) is not dict`; `dict(state)` equals the sparse state; no `"context"` key; `.context` is read-only but the mapping remains mutable; unknown attrs raise `AttributeError`; `"context" not in spec.channels` / `state.channels`; `Send.arg` dict is wrapped, non-dict is unchanged; `Command.goto` target gets a standard context-bearing input; two consecutive `run_graph` / `StreamSession` runs do not leak context; `bind_context(None)` restores `None`.

### Implementation for User Story 1

- [X] T013 [US1] Modify `src/freegraph/runtime/superstep.py` `_node_input` (`:784-800`) to return `with_context(read_channels(subset))`; keep the sparse key set / order / values and C4 semantics unchanged; MUST NOT wrap the route view.
- [X] T014 [US1] Modify `src/freegraph/runtime/superstep.py` `_run_round` fan-out preparation (`:1328-1340`) to use `with_context_arg(task.arg)` for fan-out records; `Send.arg` non-`dict` MUST remain unchanged; standard tasks continue through `_node_input`.
- [X] T015 [US1] In `harness/demo/graph_core.py` upgrade the C21 `context` soft assertion to a hard assertion (`soft(...)` ⇒ `check(...)` / `eq(...)`) and update the C21 row in `harness/demo/README.md` so C21 is no longer listed as a soft assertion. ⚠️ Must finish before T022 (same files).
- [X] T016 [US1] Run `.venv/bin/python -m pytest tests/facade/test_context_channel.py tests/runtime/test_context_channel.py tests/runtime/test_superstep_contract.py tests/runtime/test_conditional_edges.py -q`; record the real output in `harness/verification/B8F3/manual-verification.md` §2.1. Confirm C4 / I-1 and route-view-no-context stay green.

**Checkpoint**: US1 独立可验收 —— context 可读、状态无污染、无 context 时精确 `dict`、fan-out 边界明确。

---

## Phase 4: User Story 2 - `context` 不被塞进 `configurable` (Priority: P2)

**Goal**: `RunConfig` 四核心字段与九字段面不变；`configurable` 独立；节点侧 context view 没有
freegraph 注入的 `"configurable"` 键；只传 `configurable={"context": ...}` 不会被当作 context。

**Independent Test**: 构造 `RunConfig(thread_id=..., context=..., metadata=..., tags=...)`；
四字段值正确；九字段名/顺序不变；`configurable` 不包含 `context`；节点 view 无注入的
`configurable`；`configurable={"context": ...}` 时 `context` 仍为 `None`。

### Tests & Verification for User Story 2

- [X] T017 [US2] Append US2 cases to `tests/facade/test_context_channel.py` (先写、先失败): the exact `RunConfig` field set is still nine fields with the same names/order (`thread_id` / `context` / `metadata` / `tags` / `configurable` / `max_concurrency` / `recursion_limit` / `run_name` / `run_id`); four core fields readable and `tags` is `tuple`; `configurable` is an independent mapping and does not contain `context`; node-side context view has no injected `"configurable"` key; `thread_id` / `metadata` / `tags` are not injected into state or context; only `configurable={"context": ...}` ⇒ `context is None`; `StateGraph(context_schema=...)` remains accepted but unused. Checkpoint persistence is a B14F1 boundary: assert no `context` key in the existing snapshot fixture if one is available, otherwise record「checkpoint 持久化归 B14F1」in the manual record.
- [X] T018 [US2] Run `.venv/bin/python -m pytest tests/facade/test_context_channel.py -k "RunConfig or configurable or Configurable" -q`; record the real output in `harness/verification/B8F3/manual-verification.md` §2.2. If a failure is in the view construction, adjust only `src/freegraph/runtime/_context.py` (no second carrier).

**Checkpoint**: US2 独立可验收 —— C21 / C22 职责分离；九字段面不变；`configurable` 不承载 context。

---

## Phase 5: User Story 3 - C25 正式作废与 alias 彻底移除 (Priority: P2)

**Goal**: `add_node` 无 `alias`；`_NodeRecord` / `_BuilderSpec` 无 `alias`；`add_node(alias=...)`
抛 `TypeError`；C25 用例 / 软断言 / active 契约承诺全部移除（历史文字保留 + 墓碑）。

**Independent Test**: `add_node("agent", fn, alias="model")` ⇒ `TypeError`；`_NodeRecord` 无
`alias`；`stream()` / `get_graph()` / `PregelTask.name` 只用内部名；demo / README / 测试无 C25
active 引用。

**Note**: 本 story 不依赖 Phase 2；可在 Setup 后直接开始，与 US1 并行（但 T015 必须先于 T022）。

### Tests & Implementation for User Story 3

- [X] T019 [US3] Update `tests/facade/test_stategraph_builder.py` (`:61-77`) **first** (先写、先失败): `pytest.raises(TypeError, match="alias")` for `add_node(..., alias="model")`; `_NodeRecord` has no `alias` field (`dataclasses.fields` / `hasattr` false); `_BuilderSpec` has no `alias` field; keep `defer` / `metadata` / single-callable assertions.
- [X] T020 [US3] Remove the `alias` field from `_NodeRecord` and the keyword-only `alias` parameter from `StateGraph.add_node` in `src/freegraph/_stategraph.py` (`:83-89` / `:834-890`); remove the `alias=alias` constructor argument; keep `defer` / `metadata` / `destinations` / single-callable behavior unchanged.
- [X] T021 [P] [US3] Remove the D-74 alias scenario and its `_fg_alias` / `_up_alias` helpers from `tests/differential/parity_probe.py` (`:4139-4162` / `:4220`); do not leave a dangling `BuilderScenario` entry.
- [X] T022 [US3] Remove the alias header bullet at `harness/demo/graph_core.py:31`, `case_node_alias`, and its `main` registration from `harness/demo/graph_core.py`; delete the C25 soft-assertion rows / A10 row and update the `当前一处` wording in `harness/demo/README.md`; change the core coverage description `C1–C25` to `C1–C24` in `harness/demo/README.md` and `harness/demo/acceptance.py:70`. ⚠️ Depends on T015 (same files).
- [X] T023 [US3] Update `tests/runtime/test_acceptance_script.py` (`:59-65`): replace the "README keeps C25" assertion with "README no longer contains C25"; update/remove the `"当前一处"` assertion to match the new README; add an assertion that `harness/demo/graph_core.py`'s C21 `case_run_config_and_context` contains no `soft(` and uses `check(` / `eq(`. ⚠️ Depends on T015 / T022.
- [X] T024 [US3] Update `src/freegraph/contracts/graph.py:152` `Node` docstring from `C13 / C25` to `C13` and note that `Node.name` is a **display name**, not the retired C25 alias; update `README.md:114` `StateGraph` row to remove `alias=None` and the C25 mention while keeping the rest of the compatibility matrix intact.
- [X] T025 [US3] Run `.venv/bin/python -m pytest tests/facade/test_stategraph_builder.py tests/runtime/test_acceptance_script.py -q`; record the real output in `harness/verification/B8F3/manual-verification.md` §2.3. Confirm no C25 active references remain with `rg -n "case_node_alias|C25 节点别名|alias=None" src tests harness/demo README.md`.

**Checkpoint**: US3 独立可验收 —— alias 签名 / 字段 / demo / README / 测试全部移除；C25 仅保留历史墓碑。

---

## Phase 6: User Story 4 - 路由与流式消费不受影响 (Priority: P3)

**Goal**: context 接线不改变条件边 fresh 视图、`path_map` 查表、`stream()` 节点名口径、
`get_graph()` 节点名；路由第二参原始 config 可携带 context。

**Independent Test**: 条件边路由 fresh 视图无 `context` 键 / `.context`；路由第二参
`RunConfig(context=...)` 可读；`stream_mode="updates"` 键 = 内部节点名；`get_graph()` 节点
`id` / `name` = 内部节点名。

### Tests & Verification for User Story 4

- [X] T026 [US4] Append US4 cases to `tests/runtime/test_context_channel.py` (先写、先失败): route fresh view is a plain `dict` with no `context` / no `.context`; a dual-param route `f(state, config)` can read `config.context` when the raw config is `RunConfig`; `path_map` lookup still uses internal node names; `stream(..., stream_mode="updates")` payload keys are internal names; `get_graph()` node `id` / `name` are internal names; `PregelTask.name` is internal.
- [X] T027 [US4] Run `.venv/bin/python -m pytest tests/runtime/test_context_channel.py -k "route or Route or stream or graph" tests/runtime/test_conditional_edges.py -q`; record the real output in `harness/verification/B8F3/manual-verification.md` §2.4.

**Checkpoint**: US4 独立可验收 —— context 不进入路由 fresh 视图；stream / graph export 命名口径不变。

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: 差分、其余契约修订、下游接线、验收 / 人工记录、守卫测试、全量门禁。

- [X] T028 [P] Add D-137…D-144 to `tests/differential/parity_probe.py` as a new context group (after the existing stream group): D-137 context not in final state; D-138 node reads context (DIFF X-1); D-139 context vs configurable; D-140 RunConfig four fields (DIFF X-2); D-141 no-alias graph naming / route; D-142 `add_node(alias=...)` ⇒ `TypeError` vs upstream silent ignore (STRICTER X-3); D-143 stream / graph export internal names; D-144 route view no context. Upstream absent ⇒ skip; non-SAME rows MUST have a non-empty note.
- [X] T029 Run `.venv/bin/python harness/scripts/diff_parity.py -k "context D-"` and `.venv/bin/python -m pytest tests/differential/test_parity_probe.py -q -k "context"`; record the judgment distribution `SAME 5 / DIFF 2 / STRICTER 1` in `harness/verification/B8F3/manual-verification.md` §3.
- [X] T030 [P] Retro-revise T-1: add the C4 note to `specs/b7f1-superstep-loop/contracts/superstep-contract.md` §I-1 and the relevant docstring in `tests/runtime/test_superstep_contract.py`: no context ⇒ exact `dict`; context non-None ⇒ **带只读 `.context` 的 `dict` 子类，映射内容仍可变**; original C4 text unchanged.
- [X] T031 [P] Retro-revise T-3 / R-2: update `specs/b6f1-stategraph-builder/spec.md`, `plan.md`, `research.md`, `quickstart.md`, `contracts/builder-contract.md`, `contracts/upstream-parity.md`, `checklists/requirements.md`, and `data-model.md` to remove `alias` from `add_node` / `_NodeRecord`, withdraw B6F1 D-3, and update FR-010 / 裁定 7 / SC-014 / P-02b / D-74 / X-1 notes; mark D-74 as migrated to B8F3 D-142 and adjust the active differential range to D-50…D-73.
- [X] T032 [P] Retro-revise T-4 / R-3: update `specs/b2f2-public-api-facade/spec.md`, `contracts/facade-api.md`, `contracts/public-api-snapshot.txt`, `data-model.md`, `research.md`, and `checklists/requirements.md` to remove `alias` from the facade `add_node` signature and compatibility matrix.
- [X] T033 [P] Retro-revise T-5 / R-4: update `specs/b22f1-get-graph-mermaid/spec.md`, `contracts/graph-export-contract.md`, and `data-model.md` to remove the「别名归 B8F3 / 待解析」notes while keeping `name == id` (internal name) unchanged.
- [X] T034 [P] Retro-revise T-7 / R-5: update the alias handover notes in `specs/b7f2-compile/spec.md` (D-3), `specs/b7f2-compile/plan.md` (D-3), `specs/b7f2-compile/contracts/compile-contract.md` (B8F3 read row), and `specs/b8f2-stream-modes/spec.md` (D-1) — withdraw / shrink to「stream 只用内部节点名」; add a B8F1 D-2 note in `specs/b8f1-conditional-edges-fresh-read/spec.md` that alias is retired and `path_map` still uses internal names. B6F1 D-3 is already covered by T031.
- [X] T035 [P] Wire downstream D-1…D-4 into `harness/features/B14F1_Checkpointer协议与MemorySaver.md`, `harness/features/B15F1_SqliteSaver与状态历史.md`, `harness/features/B16F1_update_state与时间旅行.md`, `harness/features/B18F1_Span数据类生产.md`, and `harness/features/B19F1_TraceSink与current_span.md`: context is not persisted / not restored (B14F1 / B15F1 / B16F1); C21 context is not the trace span `context` field (B18F1 / B19F1); M3 features MUST NOT fall back to `configurable` or reintroduce alias. Only wire, do not implement next features.
- [X] T036 Run `.venv/bin/python harness/demo/graph_core.py` and `.venv/bin/python harness/demo/acceptance.py`; record exit codes and the C21 hard-assertion result in `harness/verification/B8F3/manual-verification.md` §4. Confirm no C25 active reference / `case_node_alias` remains.
- [X] T037 Write the final `harness/verification/B8F3/manual-verification.md`: five sections; `context` real output; `RunConfig` four core + nine-field check; C25 formal retirement (`TypeError` / no alias field / no C25 active reference / constitution 1.16.0 + changelog evidence); differential D-137…D-144; zero-outbound evidence (framework outbound = 0); T-1…T-7 acknowledgment text + initiator confirmation + date.
- [X] T038 Create `tests/contracts/test_c25_retirement.py`: assert `add_node` has no `alias` parameter; `_NodeRecord` / `_BuilderSpec` have no `alias`; `harness/reports/Q8-图运行时最小契约.md` and `harness/proposals/立项书.md` mark C25 as retired (not active); `harness/demo/README.md` / `harness/demo/acceptance.py` use `C1–C24`; `tests/differential/parity_probe.py` has no D-74 alias scenario. This is the formal C25-retirement guard.
- [X] T039 Create `tests/runtime/test_context_manual_record_guard.py`: assert `harness/verification/B8F3/manual-verification.md` exists, has the five sections, contains non-empty real outputs for context / RunConfig / C25 retirement / D-137…D-144, contains constitution 1.16.0 + changelog evidence, and contains T-1…T-7 acknowledgment + initiator confirmation + date. ⚠️ Must run after T037 so it does not create a permanently red CI.
- [X] T040 Run the final gate: `.venv/bin/python -m pytest -q tests/`; `.venv/bin/python harness/demo/acceptance.py`; verify `freegraph.runtime.__all__` is still 23 symbols; verify no `langchain*` / `langgraph*` / `langsmith*` imports and no environment-variable reads; verify `git diff --exit-code -- harness/demo/target.py pyproject.toml`; run `rg -n "C25 节点别名|case_node_alias|alias=None" src tests harness/demo README.md` and require zero active hits; record final counts in `harness/verification/B8F3/manual-verification.md` §5.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**: starts immediately; T001 → T002 (same manual file); T003 / T004 can run in parallel; **T005 → T006 / T007** must complete before code.
- **Phase 2 Foundational**: T008 → T009 / T010; T009 and T010 are different files and may run in parallel after T008. Blocks US1 / US2 / US4. **US3 is independent of Phase 2** and may start after Setup.
- **Phase 3 US1**: depends on Phase 2; T011 / T012 can run in parallel; T013 → T014 (same `superstep.py`); T015 depends on T013/T014; T016 depends on T013/T014 (demo hardening T015 is not a prerequisite for the runtime test run).
- **Phase 4 US2**: depends on US1 (node view); T017 → T018 (same file as T011, so not parallel with T011).
- **Phase 5 US3**: depends on Setup only; T019 → T020 (test-first); T021 is parallel (different file); T022 depends on T015 (same demo files); T023 depends on T022; T024 is independent; T025 depends on T019 / T020 / T022 / T023 / T024.
- **Phase 6 US4**: depends on US1; T026 → T027 (same runtime test file as T012, so not parallel with T012).
- **Phase 7 Polish**: depends on all stories. T028 → T029; T030–T035 are parallel (different files); T036 depends on T022 / T023; T037 depends on T029 / T036 / T030–T035 (T-1…T-7 追认须先完成); T038–T039 depend on T037 (guards after docs/code); T040 runs last.

### User Story Dependencies

- **US1 (P1)**: no other story dependency; MVP.
- **US2 (P2)**: depends on US1 (node context view).
- **US3 (P2)**: independent of context stories; depends only on Setup.
- **US4 (P3)**: depends on US1 (context carrier + node view) and existing B8F1 / B8F2 behavior.

### Within Each User Story

- Tests first; confirm they fail before implementation.
- Same-file tasks MUST NOT be marked [P].
- `graph_core.py` / `harness/demo/README.md` are shared by T015 (US1) and T022 (US3) ⇒ serialize
  **T015 → T022**.
- `tests/facade/test_context_channel.py` is shared by T011 (US1) and T017 (US2) ⇒ serialize.
- `tests/runtime/test_context_channel.py` is shared by T012 (US1) and T026 (US4) ⇒ serialize.
- `tests/differential/parity_probe.py` is shared by T021 (US3) and T028 (Polish) ⇒ serialize.
- `harness/verification/B8F3/manual-verification.md` is shared by T001/T002/T016/T018/T025/T027/T029/T036/T037/T040 ⇒ strictly serial.

---

## Parallel Execution Examples

### Setup + Foundational

```bash
# After T001/T002/T005:
Task: "T003 re-check upstream anchors in specs/b8f3-node-alias-context/research.md"
Task: "T004 confirm target.py / pyproject.toml unchanged"
Task: "T006 update Q8 active list / C25 tombstone"
Task: "T007 update 立项书 §5.2 / §5.3 / §9.2 / §6.3"

# After T008:
Task: "T009 bind context in src/freegraph/runtime/superstep.py"
Task: "T010 bind context in src/freegraph/runtime/_stream.py"
```

### User Story 1

```bash
# Tests in parallel (different files):
Task: "T011 write tests/facade/test_context_channel.py"
Task: "T012 write tests/runtime/test_context_channel.py"

# Then sequentially:
T013 → T014 → T015 → T016
```

### User Story 3 (independent of context carrier)

```bash
# After Setup; can run in parallel with US1:
Task: "T019 write/update tests/facade/test_stategraph_builder.py (test-first)"
Task: "T020 remove alias from src/freegraph/_stategraph.py"
Task: "T021 remove D-74 alias from tests/differential/parity_probe.py"
# T022 must wait for US1 T015 (shared demo files)
```

### Polish contract revisions

```bash
# Different files, after all stories:
Task: "T030 T-1 C4 note"
Task: "T031 T-3 B6F1 docs"
Task: "T032 T-4 B2F2 docs"
Task: "T033 T-5 B22F1 docs"
Task: "T034 T-7 B7F2 / B8F2 / B8F1 notes"
Task: "T035 downstream D-1…D-4 wiring"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 Setup (including formal C25 retirement).
2. Complete Phase 2 Foundational (context carrier + bindings).
3. Complete Phase 3 US1.
4. **STOP and VALIDATE**: context readable; state clean; `context=None` exact `dict`.
5. Demo the C21 hard assertion.

### Incremental Delivery

1. Setup + Foundational → carrier ready.
2. US1 → context independent (MVP).
3. US3 → C25 formally retired / alias removed (can be delivered in parallel with US1).
4. US2 → C21 / C22 boundary verified.
5. US4 → route / stream / graph regression verified.
6. Polish → differential / contract revisions / manual gate / full tests.

### Parallel Team Strategy

- After Setup:
  - Developer A: US1 context node view + graph_core C21.
  - Developer B: US3 C25 retirement / alias removal + builder tests + demo cleanup.
- After US1:
  - Developer C: US2 configurable / RunConfig tests.
  - Developer D: US4 route / stream / graph tests.
- Polish contract revisions can be split across developers (different specs), but
  `manual-verification.md` and `parity_probe.py` remain single-owner.

---

## Notes

- [P] = different files, no dependency on incomplete tasks.
- [Story] label maps each story task to `spec.md` US1 / US2 / US3 / US4.
- Every task includes an exact file path or an exact command with file paths.
- Tests are mandatory for this feature: each story starts with failing tests.
- Do not modify `harness/demo/target.py` (read-only baseline).
- Do not add runtime dependencies, public L2 symbols, or a second context carrier.
- C25 is **formally retired**: number not reused, C26/C27 not renumbered; future alias requires a new contract number (e.g. C28).
- `manual-verification.md` is single-owner and strictly serial.
- After T037, T038/T039 guards must pass; after T040, the feature is ready for manual review.

## Phase 8: Convergence（2026-11-26 · 上游对齐批次 P4 · `context`「上游支持」误判纠正）

> **触发**：`research.md` **DR-2** 原写「checkpoint 中的 `context` 持久化 / 恢复 —— **上游支持**」，
> 这是 B15F1 把「`context` 不持久化」登记成 **X-07（DIFF）** 的依据。
> **2026-11-26 实测 `langgraph 1.2.11` 证明「上游支持」是误判**：上游 checkpoint 本体 /
> metadata / `snapshot.config.configurable` **均无 `context`**；不传 `context` 的后续 invoke
> ⇒ 节点见 `None` ⇒ **上游也不持久化**。
> ⇒ 本 feature 的 `FR-009` / `D-1` / `D-3`（`context` 不持久化）**与上游同款**，**无需任何改动**
> （决策不变）；只需**纠正派生文档里那条错误的「上游对照」**。

- [X] T041 改写 `research.md` **DR-2** 的「上游实现」栏：「上游支持」⇒「**上游亦不持久化**
  （2026-11-26 实测 + 三处证据）」；备注补「⇒ 与上游**同款** · B15F1 **X-07 已撤销**」
  · per DR-2（contradicts）
- [X] T042 在 `spec.md` 的 **`D-1`** 行补一句**指向**：「本决策**与上游同款**（2026-11-26 实测 ·
  非偏离 · 见 B15F1 已撤销的 X-07）」——**决策本身（MUST NOT 持久化）一字不动** · per D-1（partial）
- [X] T043 在本文件 `## 执行记录` 追加本阶段记录 · per SC（partial）

---

## 执行记录 · Phase 8（2026-11-26 · 上游对齐批次 P4）

> **3 个任务全部完成**（T041–T043）。

| # | 落点 | 处置 |
|---|---|---|
| 1 | `research.md` DR-2 | 「上游支持」⇒「上游**亦**不持久化（实测）」 |
| 2 | `spec.md` D-1 | 补「与上游同款」指向（**决策不变**） |
| 3 | `spec.md` FR-009 / D-3 / plan.md / data-model.md | **不动**（决策正确，仅上游对照的措辞错） |

> ⚠️ **决策未变**：`context` 仍是「单次运行的只读上下文」，**MUST NOT 持久化 / MUST NOT 从快照还原**。
> 纠正的只是「上游是否也这样」——**答案是「上游也这样」**。

---

# 2026-12-10 增量：`context=` 关键字接线 + `context_schema` 校验 / coerce（L-7 / L-8 · 串行步 12）

> **性质**：**增量修订**（拆分而不删）—— 基线 T001…T043 **全部保留且已完成**（核心已交付 ·
> 追认 2026-11-20 / 2026-11-26 已签署 = G-1）；本节只**新增** T044…T063。
> **冲突时以 spec 的 Session 2026-12-10 + 增量裁定 7…11 为准**
> （FR-023…FR-027 · SC-013…SC-016 · D-153…D-157 · T-8…T-10 · P-12 / P-13）与
> plan 增量节（IF-0…IF-8 · RD-13…RD-19 · IR-1…IR-6）为准。
> **编号防撞名**：任务号续 T044…；红点续 RD-13…（本节补 **RD-20 / RD-21**）；
> 追认包 = **G-2**（新一轮独立额度 · 裁定 11 · 签署在验收轮）。
> **Tests 必做**（增量口径）：SC-013…SC-016 / D-153…D-157 为判据级要求 ⇒ 先写测试、
> 先失败，再实现（基线同款纪律）。

## 增量 FR ⇄ 既有 US 映射（追溯用 · 不改故事结构）

| 增量 FR | 服务的既有 US | 说明 |
|---|---|---|
| FR-023 / FR-024 | US1（运行时上下文独立传递） | 运行入口关键字 = context 输入侧收口（裁定 7） |
| FR-025 / FR-026 | US1 | `context_schema` 激活 + coerce 四分支（裁定 8） |
| FR-027 | US1 | 关键字优先 · `RunConfig.context` 兜底 · 不报错（裁定 9） |
| T-8…T-10（破面） | ——（回溯义务 / 收口） | 无故事标签（B7F3 Phase 17 同款） |

## 增量基线与红点（实施前先读 · 2026-12-10 实测）

- **绿基线**：T044 重跑全量 `pytest -q` 记录真实 passed / skipped / failed（MUST NOT 以
  旧收集数替代）。
- **必红候选（预登记 · 实施后 MUST 逐条归因）**：**RD-13**（`tests/facade/test_context_channel.py:100-108`
  断言 `invoke/stream(context=...)` ⇒ `TypeError` · 裁定 7 翻转 ⇒ T050 就地改写 + 注记）·
  **RD-15**（`_stategraph.py:727-735` docstring 冻结文本 + `protocols.py:348-361` L1 注解）·
  **RD-16**（`specs/b7f3-invoke-full-state/contracts/invoke-contract.md:20-21` 签名行）·
  **RD-17**（`tests/facade/test_api_snapshot.py` 签名快照）· **RD-20**
  （`tests/differential/parity_probe.py:6119-6125` D-138 判词条目 `DIFF` ⇒ 修订为
  「值 SAME + 访问形态超集登记」· 拆分而不删）· **RD-21**
  （`tests/differential/test_parity_probe.py:119-127` 分布断言 `SAME 5 / DIFF 2 / STRICTER 1`
  ⇒ `SAME 6 / DIFF 1 / STRICTER 1` · len 8 不变 · 就地更新 + 注记）。
- **MUST NOT 变红**：`test_invoke_purity.py` 三守卫（逐字不变）· C4 / I-1 ·
  `test_superstep_contract.py` · 路由视图断言 · `RunConfig` 九字段 · 符号集
  （门面 10 / 契约层 29 / runtime 32 / 持有面 12 键 / 机读段 35 行）· `GraphSpec`
  构造签名 · `harness/demo/target.py` · 基线 RD-09…RD-12。

## Phase 9: 增量 Setup · 基线复核与锚点重核（plan **IF-0**）

- [X] T044 重跑全量 `.venv/bin/python -m pytest -q tests/` 记录真实绿基线（passed /
  skipped / failed / elapsed）；预跑必红候选清单涉及文件（`tests/facade/test_context_channel.py`
  · `tests/facade/test_api_snapshot.py` · `tests/differential/test_parity_probe.py` ·
  `tests/facade/test_invoke_purity.py`）确认当前**全绿**，把「候选」收敛为「实现后将红」
  清单回写 `specs/b8f3-node-alias-context/plan.md` 增量 Red List（拆分而不删）
- [X] T045 [P] 上游锚点复核（实现轮时点）：`langgraph 1.2.11` 的
  `pregel/main.py:3783-3843` / `:2616-2660` / `:4337-4365` / `:2873` / `:3316` ·
  `graph/state.py:216-224` · `runtime.py:198`；`langchain-core` 漂移 **1.9.1** 注记复核；
  仅漂移时回写 `specs/b8f3-node-alias-context/research.md` §8.2（否则不动）

## Phase 10: `context_schema` 保存与传输（plan **IF-1** · FR-025 · D-13）

- [X] T046 [P] [US1] 先写测试（先失败）：新建 `tests/facade/test_context_schema_coercion.py`
  （**带署名头**：首行 `# Copyright (c) 2026 杨家成 · MIT License · …` · 仓库测试文件惯例）
  ——「保存与传输」组：`StateGraph(S, Ctx)` 第二位置参数被保存（compiled 后可经内部
  `_builder_spec` 读回 `Ctx`）；缺省 `None`；`StateGraph(S, config_schema=Ctx)` ⇒ 内置
  `TypeError`（无弃用兼容 · FR-025「不接」）；`StateGraph(S)` 单参调用零变化
- [X] T047 [US1] 实现（依赖 T046）：`src/freegraph/_stategraph.py` —— `StateGraph.__init__`
  （`:1094-1105`）保存 `self._context_schema = context_schema`；`_BuilderSpec`（`:162-169`）
  增 `context_schema: Any = None` 字段（additive · 既有构造调用点零改动）；`_build_spec`
  （`:1375-`）写入；`CompiledGraph` 经既有 `_builder_spec` 持有面读取（**MUST NOT** 加
  第 13 个实例属性 · DD-13 持有面 12 键冻结）· per FR-025 / D-13

## Phase 11: `coerce_context` 纯函数（plan **IF-2** · FR-026 · D-14）

- [X] T048 [P] [US1] 先写测试（先失败）：新建 `tests/runtime/test_context_coerce.py`
  （**带署名头**：首行 `# Copyright (c) 2026 杨家成 · MIT License · …` · 仓库测试文件惯例）
  —— 四分支矩阵直测 `coerce_context`：① `None` ⇒ `None`；② schema `None` ⇒ 原样；
  ③ `dict` + dataclass schema ⇒ `schema(**dict)` 实例（对照上游 E-06）；③' `dict` +
  鸭子类型 BaseModel 替身（带 `model_fields` 的普通类）⇒ 构造调用；④ TypedDict schema /
  非 dict ⇒ 原样（E-08 / E-08b）；**失败信号**：缺必填 ⇒ schema 自身 `TypeError`
  **原类型原消息直达**（E-07 · MUST NOT 包装）；**import 扫描守卫**：遍历
  `src/freegraph/**/*.py` 断言无 `pydantic` / `langchain` / `langgraph` / `langsmith`
  import（FR-017 · SC-014）；`_context.__all__` 仍 `[]`
- [X] T049 [US1] 实现（依赖 T048）：`src/freegraph/runtime/_context.py` 新增私有纯函数
  `coerce_context(schema, value)` —— 四分支逐条对齐上游 `main.py:4337-4365`；BaseModel
  鸭子检测三条件 = `isinstance(schema, type)` + `hasattr(schema, "model_fields")` +
  `callable(schema)`（裁定 8 · **MUST NOT** import pydantic）；dataclass 用
  `dataclasses.is_dataclass`；分支③ = `schema(**value)` **裸调用**（原异常直达）；
  无副作用 · 不进 `__all__` · per FR-026 / D-14

## Phase 12: 关键字接线与数据源合并（plan **IF-3 / IF-4** · FR-023 / FR-024 / FR-027 · D-12 / D-15 / D-16）

- [X] T050 [P] [US1] 先写测试（先失败）+ **RD-13 翻转**：`tests/facade/test_context_channel.py`
  —— ① **就地改写** `test_context_keyword_is_not_an_invoke_or_stream_parameter`
  （`:100-108`）为「关键字可达」：`invoke({"x": 0}, context={"user": "u1"})` ⇒ 节点经
  `state.context` / `Runtime.context` 读到同一对象（注记「2026-12-10 裁定 7 翻转 ·
  原 `TypeError` 断言退役」· 拆分而不删）；② `stream(..., context=...)` 同款；③ 优先级组
  （SC-015）：关键字 + `RunConfig.context` 同提供且不等 ⇒ **关键字胜出、不报错**；仅
  `RunConfig.context` ⇒ 兜底到达；④ 零回归组（SC-013）：不传 `context=` 且无 schema 的
  图 ⇒ 终态键集 / 路由 / `values` 载荷 / C4 逐字不变；⑤ coerce 联动：dataclass schema +
  关键字 dict ⇒ 节点读实例；⑥ **IR-4**：coerce 失败后载体复原（连续两次运行不泄漏）
- [X] T051 [US1] 实现 invoke 侧（依赖 T050）：`src/freegraph/_stategraph.py:727` ——
  签名增 keyword-only `context=None`；**接管路径**（D-15：`context is not None or
  schema is not None` 才接管；皆假 ⇒ config **逐字节原样**下传）：接管时
  `rc = resolve_config(config)`（只读合并 · D-16）→ `merged = context if context is not
  None else rc.context`（裁定 9）→ `coerced = coerce_context(schema, merged)` →
  `config = dataclasses.replace(rc, context=coerced)`；**L2 零改动**（MUST NOT 改
  `run_graph` / `run_super_step*` 签名 · MUST NOT 新增第二条通道）· per FR-023 / FR-027
- [X] T052 [US1] 实现 stream 侧（依赖 T050 · **与 T051 同文件串行**）：
  `src/freegraph/_stategraph.py:788` `stream` 同款 keyword-only `context=None` +
  接管路径（`_stream_events` 在构造 `StreamSession` 前完成合并 / coerce / 替换 ⇒
  coerce 失败发生在 `StreamSession` 构造之前 · IR-4）；`Send` / `Command` 路径不受
  影响（run-scoped 非 task-scoped）· per FR-024

## Phase 13: 冻结面注记与快照（plan **IF-5 / IF-6** · T-8 / T-9 · 回溯义务）

- [X] T053 [P] T-8 代码侧：`src/freegraph/contracts/protocols.py:348-361` L1 `invoke` /
  `stream` 注解增 `context` 关键字（additive · 与实现签名一致）；
  `src/freegraph/_stategraph.py:727-735` invoke docstring「签名（逐字冻结 · 契约 §1）」
  追加增补注记「2026-12-10 增量扩展 keyword-only `context=None`（L-7 · 裁定 11 追认）」
  —— **历史文本保留**（拆分而不删）；stream docstring 同款注记
- [X] T054 [P] T-8 契约侧：`specs/b7f3-invoke-full-state/contracts/invoke-contract.md`
  §1（`:20-21`）签名行追加增补注记（历史签名列保留 · 注记指向本 spec §5-增量与裁定 11）
- [X] T055 [P] T-9 快照与守卫：跑 `.venv/bin/python -m pytest
  tests/facade/test_api_snapshot.py --update-api-snapshot` 更新签名快照（`context`
  入快照）；核对 `tests/facade/test_invoke_purity.py` **逐字不变**且保持绿；签名相关
  断言**只可更严**（新增 `context` 关键字存在性 + 缺省 `None` 断言 · 宪法 v1.14.0 ·
  IR-5）—— 若快照机制已覆盖则仅确认，MUST NOT 弱化任何既有断言

## Phase 14: 差分场景（plan **IF-7** · D-153…D-157 · SC-007 增量口径）

- [X] T056 [US1] `tests/differential/parity_probe.py` —— ① **新增独立场景组**
  D-153…D-157（新 list + runner；**MUST NOT** 混入既有 `_context_scenarios()`，避免
  扰动既有分布断言）：D-153 invoke 关键字值等价 / D-154 stream 关键字值等价 /
  D-155 dataclass coerce 等价（零依赖可复现探针 · 对照 E-06）/ D-156 透传分支等价
  （对照 E-08 / E-08b）/ D-157 失败信号等价（对照 E-07）——判词全 SAME · 上游缺席即
  skip（既有纪律）；② **RD-20**：D-138 条目（`:6119-6125`）判词 `DIFF` ⇒ 修订为
  `SAME`（值等价）+ note 改「访问形态超集归 X-1 收窄注记（裁定 10 · 2026-12-10）」
  —— 原 note 保留为历史（拆分而不删）
- [X] T057 [US1] `tests/differential/test_parity_probe.py`（依赖 T056）—— ① **RD-21**：
  `test_context_parity_verdict_distribution`（`:119-127`）分布断言 `{"SAME": 5,
  "DIFF": 2, "STRICTER": 1}` ⇒ `{"SAME": 6, "DIFF": 1, "STRICTER": 1}`（len 8 不变）
  + 注记「D-138 修订并入 SAME（裁定 10）」；② 新增 D-153…D-157 组的判词测试（全
  SAME · len 5 · 缺席即 skip）；③ 与 spec §3 / `contracts/upstream-parity.md` §3 的
  「13 条 = SAME 11 / DIFF 1 / STRICTER 1」分布核对一致

## Phase 15: 验收登记面（plan **IF-8** · T-10 · 承接义务②③）

- [X] T058 [P] `harness/verification/B8F3/acceptance.py` 同批同步（承接义务② · RD-18）：
  **新增**关键字（invoke / stream 可达）/ coerce（dataclass 探针 + 失败直达）/ 优先级
  （关键字胜出 · 不报错）断言（SC-013…SC-015）；既有 **A1…A4 断言逐字不变**（只增
  不减）；跑通后把实测输出转录 manual-verification 增量节
- [X] T059 [P] `harness/verification/B8F3/manual-verification.md` **增量节**：验证环境 /
  步骤 / 实际输出（关键字 / coerce / 优先级 / 零回归 / 零出站证据——socket 监测夹具 +
  G27 归因 · 宪法原则 V 现行口径）/ 结论 / 遗留问题；**T-8…T-10 追认文字区**——
  ⚠️ **签署 MUST 由发起者本人作出（验收轮）**；本任务只留待签区与实测证据；
  **未签署前 MUST NOT 合入**（G-2 · 裁定 11）；登记「追认额度解释（增量轮 = 独立闭环
  = 独立额度 · 方案 A · B7F3 2026-12-09 先例 · 发起者 2026-12-10 拍板 · 待宪法修订
  收编）」一行
- [X] T060 [P] 登记面销账（RD-19）：`COMPAT.md` :41（B8F3 行余量销账注记）与 :97
  （串行步 12 行）；`specs/b7f3-invoke-full-state/spec.md` §6 **L-7 / L-8 销账** +
  接线注记回登（L-8 生效条件原文）；`specs/b8f3-node-alias-context/checklists/requirements.md`
  Notes 第 48 行过期注记（「不新增 `invoke/stream(context=...)` 关键字」）同步为
  「已被 L-7 翻转 ⇒ 见 FR-023 / FR-024」（clarify 轮遗留 · 本轮补）

## Phase 16: 收口回归（Polish · 无故事标签）

- [X] T061 全量回归收口：`.venv/bin/python -m pytest -q tests/` 全绿（对照 T044 基线
  不回退）+ 必红候选 RD-13 / RD-15…RD-17 / RD-20 / RD-21 逐条归因完毕 + 符号集复核
  （门面 **10** / 契约层 **29** / runtime **32** / 持有面 **12** 键 / 机读段 **35** 行 ·
  零变化）+ C4 / I-1 / 纯度守卫 / `GraphSpec` 构造签名复核绿 + `harness/demo/target.py`
  零改动（`git diff --exit-code`）
- [X] T062 [P] `specs/b8f3-node-alias-context/quickstart.md` §9 增量验证四组真跑
  （关键字 / coerce / 冻结面与追认状态 / 差分）并转录实测输出到 manual-verification
  增量节
- [X] T063 在本文件追加 `## 执行记录 · 2026-12-10 增量`（T044…T062 逐条完成状态 /
  红点归因 / 偏差登记；**追认签署状态一栏 = 待发起者（验收轮）**）

## 增量 Dependencies & Execution Order

```text
T044（基线）──┬─→ T046 → T047（schema 保存/传输）
T045 [P]     ├─→ T048 → T049（coerce 纯函数）
             └─→ T050（测试先行 + RD-13 翻转）─→ T051（invoke）→ T052（stream · 同文件串行）
T047 + T049 + T052 ─→ T053 / T054 / T055 [P]（冻结面注记 · 不同文件可并行）
T052 ─→ T056 ─→ T057（差分 · 串行）
T051 + T052 + T057 ─→ T058 / T059 / T060 [P]（验收登记面 · 不同文件可并行）
T058…T060 ─→ T061（收口）─→ T062 [P] → T063
```

- **测试先行**：T046 / T048 / T050 MUST 先写、先失败（红），对应实现 T047 / T049 /
  T051+T052 落地后转绿；MUST NOT 造成永久红（实现与测试同批合入）。
  ⚠️ T051 / T052 的测试转绿**同时依赖 T047（schema 传输）+ T049（coerce 纯函数）**
  就位（依赖图主链只画 T050→T051→T052；全绿判据由 T061 收口兜底）。
- **同文件串行**：T051 / T052（`_stategraph.py`）；T053 的 docstring 与 T051 / T052
  同文件 ⇒ T053 在 T052 之后。
- **合入前置（G-2）**：T059 的追认文字区由**发起者本人签署**（验收轮）；未签署前
  MUST NOT 合入（裁定 11 · B7F3 T071 同款纪律）。

## 增量并行示例

```bash
# Phase 9（不同只读面）：
Task: "T044 baseline pytest -q"
Task: "T045 upstream anchor re-check"

# Phase 13（三个不同文件 · T052 完成后可全并行）：
Task: "T053 protocols.py + _stategraph.py docstring notes (T-8)"
Task: "T054 b7f3 invoke-contract.md note (T-8)"
Task: "T055 api snapshot update + purity guard check (T-9)"

# Phase 15（三个不同文件 · 可全并行）：
Task: "T058 acceptance.py sync"
Task: "T059 manual-verification increment section"
Task: "T060 COMPAT / B7F3 spec / checklist 销账"
```

## 增量追溯表（FR / SC → 任务 · 行尾 `⇒` 机械核对）

| FR / SC | 任务 |
|---|---|
| FR-023 | T050 / T051 / T053 / T055 / T058 ⇒ |
| FR-024 | T050 / T052 / T053 / T058 ⇒ |
| FR-025 | T046 / T047 / T055 ⇒ |
| FR-026 | T048 / T049 / T056 ⇒ |
| FR-027 | T050 / T051 / T052 / T058 ⇒ |
| SC-013 | T050 / T051 / T052 / T061 ⇒ |
| SC-014 | T048 / T049 / T056 / T062 ⇒ |
| SC-015 | T050 / T051 / T058 ⇒ |
| SC-016 | T053 / T054 / T055 / T058 / T059 / T060 / T063 ⇒ |
| SC-007（增量口径 · 13 条分布） | T056 / T057 / T061 ⇒ |
| T-8（破面） | T053 / T054 ⇒ |
| T-9（破面） | T055 ⇒ |
| T-10（破面） | T058 / T059 / T060 ⇒ |

## 增量 Notes（2026-12-10 · 覆盖基线 Notes 的对应条）

1. 基线任务中「`invoke(..., context=...)` ⇒ `TypeError`」（T011 / T017 相关断言）与
   「`StateGraph(context_schema=...)` 接受但不使用」（T017）的表述**自本增量起按
   Session 2026-12-10 重读**——原文保留为历史事实（原则 VIII）；现行判据 = FR-023…FR-027。
2. 增量**不改** L2 执行内核：`superstep.py` 的 `run_graph` / `_node_input` /
   `with_context` 与 `_stream.py` 的 `StreamSession` / `bind_context` 绑定点**零改动**
   （D-12 · 合并经门面 `dataclasses.replace` 替换 config 完成）。
3. `GraphSpec`（构造签名逐字冻结）/ `StreamSession.__init__` / `CompiledGraph` 持有面
   12 键（DD-13）**全部不动**；若实现中发现必须新增公开符号 ⇒ **STOP 并升级问发起者**
   （spec §5-增量 义务③）。
4. 合入前置：T059 追认签署（发起者本人 · 验收轮 · G-2）+ T061 全绿。
5. 后继串行（不在本增量）：步 13 **B8F2**（v2 信封余量）→ 步 14 **B16F1**。

---

## 执行记录 · 2026-12-10 增量（2026-12-10 实现轮填写）

> **状态**：**T044…T063 全部完成**（63/63 · 本 feature 增量轮闭环；G-2 追认已由
> 发起者于 2026-12-10 签署（acceptance 8/8 PASS 在场）⇒ 合入前置解除）。

| 任务 | 状态 | 备注 |
|---|---|---|
| T044 基线 + 红点预跑 | ✅ | `3073 passed, 12 skipped / 178.27s`；红候选 4 文件预跑全绿（65 passed）；回写义务见 RD-22 / RD-23 |
| T045 上游锚点复核 | ✅ | `main.py:3783-3843` / `:2616-2660` / `:4337-4365` / `:2873` / `:3316` · `state.py:216-224` · `runtime.py:198` **零漂移**（research §8.2 不动）；`langchain-core 1.9.1` 注记在案 |
| T046 schema 保存测试（先红） | ✅ | 5 测试；实现前红信号在案（`_builder_spec.context_schema` AttributeError） |
| T047 schema 保存与传输 | ✅ | `StateGraph.__init__` 保存 · `_BuilderSpec` 增字段 · `_build_spec` 写入；持有面 12 键不动 |
| T048 coerce 测试（先红） | ✅ | 11 测试；实现前 ImportError 红信号在案 |
| T049 `coerce_context` | ✅ | 四分支 + 鸭子检测 + 裸调用；`__all__` 仍 `[]` |
| T050 关键字测试 + RD-13 翻转（先红） | ✅ | 11 新增 + 1 翻转；实现前 14 failed 红信号在案 |
| T051 invoke 关键字 + 接管路径 | ✅ | `_takeover_context_config`（D-12/D-15/D-16）；L2 零改动 |
| T052 stream 关键字 | ✅ | 接管在 `StreamSession` 构造前（IR-4）；与 T051 同文件串行 |
| T053 L1 注解 + docstring 注记（T-8） | ✅ | `protocols.py` 两法 additive；invoke/stream docstring 增补注记（冻结文本保留） |
| T054 invoke-contract §1 注记（T-8） | ✅ | 历史签名列保留 + 增补注记 |
| T055 快照与守卫（T-9） | ✅ | **偏差登记**：快照机制核实**不覆盖** `CompiledGraph`（门面导出面无该类）⇒ 快照合法零变化（任务文案「若已覆盖则仅确认」的镜像情形）；纯度守卫逐字不变且绿 |
| T056 差分 D-153…157 + RD-20 | ✅ | 独立场景组；D-138 判词 DIFF→SAME + 载荷去 `shape` 不对称键；**实现注记**：D-155/157 用模块级共享 dataclass（局部类 qualname 会污染 repr / exc_msg）、D-154 流序交换（避免闭包覆盖） |
| T057 分布 RD-21 + 新组测试 | ✅ | 6/1/1（len 8）+ 新组 5×SAME；`run_all` 常驻门禁挂钩 |
| T058 acceptance 同步（T-10） | ✅ | A8 新增（7 断言组）；A6 计数 8→13（只增不减）；A1…A5 / A7 逐字不变；**8/8 PASS** |
| T059 manual-verification 增量节 | ✅ | §6.1…§6.4（实测输出转录 + T-8…T-10 追认区 + 额度解释行）；**签署区留待发起者** |
| T060 登记面销账 | ✅ | COMPAT :41 / :97 · B7F3 §6 L-7 / L-8 销账 + 接线注记回登 · checklist Notes :48 注记 |
| T061 全量回归收口 | ✅ | `3102 passed, 12 skipped / 165.30s`（+29 全新增 · 零回归）；符号集 10/29/32/12/35 零变化；target.py + pyproject 零改动 |
| T062 quickstart §9 真跑 | ✅ | 四组全过（转录 manual-verification §6.4） |
| T063 本执行记录 | ✅ | 本节 |

**红点归因（全部闭环）**：RD-13 ✓（T050 翻转）· RD-14 ✓（plan 轮注记）· RD-15 ✓ ·
RD-16 ✓ · RD-17 ✓（核实不覆盖 ⇒ 零变化）· RD-18 ✓ · RD-19 ✓ · RD-20 ✓ · RD-21 ✓ ·
**RD-22 ✓ / RD-23 ✓**（实现中发现的未预登记红点——`test_facade` 精确集合断言 ×2 +
`test_runtime_purity` import 行具名断言 ×1；均按「只可更严」修复 + 注记 + 回写 plan
Red List）。

**偏差登记**：① T055 快照不覆盖 `CompiledGraph`（见上）；② A6 计数 8→13（旧 8 条
为新 13 条真子集 · 只增不减）；③ D-155/157 共享模块级 dataclass + D-154 流序（探针
实现细节 · 判词不变）；④ T046 测试自身小修（节点重复登记 · 仅测试文件）。

**追认签署状态**：✅ **已签署（2026-12-10 · G-2 · T-8…T-10）**——发起者在
acceptance.py **8/8 PASS** 实测输出在场时确认「人工验收通过」并授权收尾签署
（落 `harness/verification/B8F3/manual-verification.md` §6.3）⇒ 合入前置解除。
