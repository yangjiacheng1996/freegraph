# Tasks: B22F1 · `get_graph(xray=)` + 自有 `Graph` 类型 + `draw_mermaid()`

**Input**: Design documents from `/specs/b22f1-get-graph-mermaid/`

**Prerequisites**: `plan.md`（required）· `spec.md`（required）· `research.md` ·
`data-model.md` · `contracts/graph-export-contract.md` · `contracts/upstream-parity.md` ·
`quickstart.md`

**Tests**: **必做** —— 本 feature 的 SC-001…SC-018、D-01…D-15、acceptance.py 均为
判据级要求；每个 user story 先写测试、先失败，再实现。

**Organization**: 按 user story 分组（US1 P1 → US2 P2 → US3 P3）。US2 依赖 US1 的
`Graph` 实例；US3 只增加断网 / 零出站判据，不改变 US1 / US2 的实现。

> ⚠️ **红色基线**：`.venv/bin/python -m pytest -q` = `1661 passed / 4 skipped / 0 failed`
> （2026-11-20 · 108.22s）。系统 `python3`（3.12）的环境性失败**不得**作为基线。

---

## 追溯表（FR → 任务）

| FR | 任务 |
|---|---|
| FR-001 / FR-007 / FR-019 / FR-021 | T021 / T029 |
| FR-002 / FR-004 | T017 / T024 |
| FR-003 / FR-005 / FR-023 | T017 / T019 / T022 / T024 / T027 · **T051–T055（上游对齐 P4 · `Edge` 第四字段改名 `data`）** |
| FR-006 / FR-025 | T019 / T020 / T027 / T028 |
| FR-008 / FR-009 / FR-012 / FR-024 | T021 / T024 / T028 / T029 |
| FR-010 / FR-011 / FR-026 / FR-027 | T005 / T006 / T007 / T009 / T010 / T011 / T012 |
| FR-013 / FR-014 / FR-015 / FR-016 / FR-018 / FR-020 | T032 / T033 / T034 / T035 / T036 / T037 |
| FR-017 | T004 / T040 · **T051–T055（上游对齐 P4）** |
| FR-022 | T022 / T024 |
| FR-028 / FR-029 | T019 / T024 / T026 |

**SC 追溯表**

| SC | 任务 |
|---|---|
| SC-001 | T039 / T041 / T043 |
| SC-002 / SC-005 | T032 / T033 / T036 / T037 / T038 |
| SC-003 / SC-008 / SC-010 | T021 / T029 |
| SC-004 | T021 / T040 / T043 |
| SC-006 | T022 / T034 / T037 |
| SC-007 / SC-013 | T006 / T018 / T025 |
| SC-009 | T021 / T043 / T049 |
| SC-011 / SC-012 | T021 / T029 / T032 / T037 |
| SC-014 | T006 / T012 |
| SC-015 | T006 / T010 / T034 · **T051–T055（上游对齐 P4）** |
| SC-016 / SC-017 / SC-018 | T019 / T024 / T026 / T027 |
| 全部 SC | T042 / T044 / T045 / T046 / T048 |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 记录基线、确认取证环境、建立验收目录。

- [X] T001 Create `harness/verification/B22F1/manual-verification.md` with the five-section skeleton（环境 / 步骤 / 实际输出 / 结论 / 遗留问题）and record the baseline `1661 passed / 4 skipped / 0 failed`（2026-11-20 · `.venv`）
- [X] T002 [P] Verify `.venv/bin/python --version` (3.11.16) / `pytest --version` (9.2.0) and re-run `.venv/bin/python -m pytest -q`; record the exact output in `harness/verification/B22F1/manual-verification.md` §1
- [X] T003 [P] Verify the upstream pin and anchors `langgraph==1.2.11` · `pregel/main.py:845-870` · `pregel/_draw.py:42,138-151,221-257,286-288` · `graph/state.py:810-861,1150-1162,1780-1788` · `runnables/graph_mermaid.py:45,255-266,277,422-423`; record in `specs/b22f1-get-graph-mermaid/research.md` §0.1
- [X] T004 Confirm `pyproject.toml` is unchanged（零新增运行时 / 差分依赖）；record in `harness/verification/B22F1/manual-verification.md` §1

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: `Command` 泛型 · `destinations` · `_NodeRecord` 快照 —— 所有 user story 的前置。

**⚠️ CRITICAL**: 本 phase 完成前，任何 user story 不开始。

### 测试先行（先写、先失败）

- [X] T005 [P] Write `tests/contracts/test_types.py` additions: `Command[Literal["b"]]` is subscriptable and does not change fields / `PARENT` / `__slots__` / runtime construction; add a test that `Command(goto="a")` still behaves identically
- [X] T006 [P] Write `tests/facade/test_stategraph_builder.py` additions (先写、先失败): `destinations=("b","c")` / `["b","c"]` / `{"b":"to-b"}` / `None`；`destinations` 覆盖返回注解；未知目标 ⇒ `ValueError`（编译期）；非法形态 ⇒ `TypeError`（登记期）；列表被接受；`Command[Literal["b","c"]]` 推断；注解不可解析 ⇒ 静默；**`destinations` 不进入 `_spec.edges` / `GraphSpec.edges`，且不改变 `invoke()` 的行为/结果**（FR-011）

### 实现

- [X] T007 Implement `Command` generics in `src/freegraph/contracts/types.py`: `N = TypeVar("N", bound=str)`; `class Command(Generic[N])`; import `Generic` / `TypeVar`; 字段 / 构造 / `PARENT` / `__slots__` **逐字不变**; update module docstring（T-1）
- [X] T008 Add `destinations: tuple[tuple[str, str | None], ...] = ()` to `_NodeRecord` in `src/freegraph/_stategraph.py`（按符号定位）; update its docstring; existing positional construction sites keep working（T-3）
- [X] T009 Implement private `_infer_command_destinations(action)` in `src/freegraph/_stategraph.py` **照抄上游 guard**：仅当 `isfunction(action)` / `ismethod(action)` / `ismethod(getattr(action,"__call__",None))` 时取 hints；先 `get_type_hints(action.__call__)` 再回退 `get_type_hints(action)` → unwrap `Union` → `Command` → `Literal` → tuple；`NameError` / `TypeError` / `StopIteration` 静默；登记期调用一次并冻结
- [X] T010 Implement private `_normalize_destinations(value) -> tuple[tuple[str, str | None], ...]` in `src/freegraph/_stategraph.py` for **explicit** values only: 非 `str` 的 `Sequence[str]` → `(target, None)`；`dict[str,str]` → `(target, label)`；空序列 / 空 dict → `()`；非法形态 / 元素非 `str` → 内置 `TypeError`。**MUST NOT** 把 `None` 当作「未提供」信号；`None` 的语义由 T011 在调用前判定
- [X] T011 Extend `StateGraph.add_node` in `src/freegraph/_stategraph.py`（按符号定位） with `destinations: dict[str, str] | tuple[str, ...] | None = None`; **先判 `destinations is None`**：`None` ⇒ `_infer_command_destinations(action)`；否则 ⇒ `_normalize_destinations(destinations)`（空序列 / 空 dict 也覆盖推断）；仅记录到 `_NodeRecord.destinations`，**不得**写入 `_edges` / `GraphSpec.edges` / 调度（T-2）
- [X] T012 Extend `StateGraph._validate_targets` in `src/freegraph/_stategraph.py`（按符号定位）: `node_records[name].destinations` 的每个目标必须是已登记节点或 `END`；否则 `ValueError` 点名目标（编译期）
- [X] T013 Update B2F2 facade snapshot + facade contract: `.venv/bin/python -m pytest tests/facade/test_api_snapshot.py --update-api-snapshot` 后提交 `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` 的 `add_node(...destinations...)` 行；同步 `specs/b2f2-public-api-facade/contracts/facade-api.md`（若含签名示例）
- [X] T014 Update **exact** B6F1 docs: `specs/b6f1-stategraph-builder/contracts/builder-contract.md` §1（`add_node` 签名行）· §1.2（语义）· §2（失败信号表）；`specs/b6f1-stategraph-builder/contracts/upstream-parity.md` 的 P-02 / X-1 附近**追加** `destinations` 行与 T-2 追认；只追加，既有断言不改写
- [X] T015 Update **exact** B1F1 / B2F1 docs: `specs/b1f1-contracts-core/spec.md`（`Command` 泛型注记 T-1）· `specs/b2f1-contracts-protocols/contracts/public-api.md` 与 `research.md`（`Edge.condition=None` 注记 T-6 · `Graph.draw_mermaid` 注记 T-5；⚠️ **2026-11-26 上游对齐 P4**：该字段名**已改名**为上游同槽位同名的 `data` ⇒ 见**阶段 7**）；`README.md` 的 API 兼容矩阵统一由 T047 负责，本任务不重复改 README
- [X] T016 Run `.venv/bin/python -m pytest -q tests/contracts/test_types.py tests/facade/test_stategraph_builder.py tests/facade/test_api_snapshot.py`; record the exact output in `harness/verification/B22F1/manual-verification.md` §2.0

**Checkpoint**: `Command` 泛型可用、`destinations` 可登记 / 推断 / 校验、快照与文档更新、既有测试不弱化。

---

## Phase 3: User Story 1 - 导出图结构做断言 (Priority: P1) MVP

**Goal**: `get_graph()` 从编译快照导出完整的自有 `Graph`（节点 / 静态边 / 条件边 /
节点声明边 / join / 终结 `END` / metadata），且**零执行、运行前后一致**。

**Independent Test**: 编译一张含条件边 + `Command[Literal]` + `destinations` + join 的图；
不调用 `invoke()`，断言节点集合、边端点、`conditional` / `condition`、`xray` 等价、
不可达节点无出边、join 每源一条边。

### Tests for User Story 1（先写、先失败）

- [X] T017 [P] [US1] Write `tests/runtime/test_graph_export.py`（新文件 · 署名头）: 节点集合含 `__start__` + 业务 + `__end__`；`__start__` / `__end__` 的 `id == name`；静态边 / 条件边 / `END` 边 / 终结补边的形状；`conditional=True` 的 `condition`
- [X] T018 [US1] Write `tests/runtime/test_graph_export.py` declaration cases: `Command[Literal["b","c"]]` → 两条边；`destinations` → 标签；`destinations` 覆盖推断；多目标不合并；未知目标在 `compile()` 前失败
- [X] T019 [US1] Write `tests/runtime/test_graph_export.py` topology cases: 不可达节点只在 `nodes`；不可满足 join 不导出组边；两源可达 join → 每源一条普通边；同端点静态 + 条件 → 只一条且条件优先；循环 / 自环按 X-08 不补模拟性 END
- [X] T020 [US1] Write `tests/runtime/test_graph_export.py` metadata cases: `metadata` 浅拷贝；`defer=True` → `defer: True`；`interrupt_before` / `after` → `__interrupt` = `before` / `after` / `before,after`
- [X] T021 [P] [US1] Write `tests/facade/test_get_graph.py`（新文件 · 署名头）: `get_graph` 关键字 `xray`；`xray=True` vs `False` 逐项相等；**`xray=1` / `xray=0` 等真值/假值不抛 `TypeError` 且结果同 `True`/`False`（FR-021）**；运行前 / 运行后逐项相等；`stream()` 前后逐项相等；返回类型 `freegraph.contracts.graph.Graph`；`get_graph` 不调用节点 / 不抛
- [X] T022 [P] [US1] Write `tests/runtime/test_conditional_edge_surface.py` additions: `add_conditional_edges` 的每个目标各一条边、`condition == branch`、路由通道不出现在 `nodes`
- [X] T023 [P] [US1] Add **graph-export** differential support to `tests/differential/parity_probe.py` per `contracts/upstream-parity.md` §3: 新增 `GraphScenario`（`name` / `verdict` / `note` / `fg` / `up`）+ `_run_graph_scenarios()`（比较节点 id 集合与 `(source,target,conditional,condition)` 边集合）；D-04 的 `STRICTER` 断言 freegraph mermaid 合法性（不比较上游文本）；D-12 显式断言「上游多一条末步 `→__end__`、freegraph 无」（覆盖自环 + 循环）；在 `tests/differential/test_parity_probe.py` 增加调用；上游缺席即 skip

### Implementation for User Story 1

- [X] T024 [US1] Implement `_EdgeGroup` (frozen dataclass) + private `_export_graph(...)` in `src/freegraph/_stategraph.py`: build nodes（`__start__` + `spec.nodes` + `__end__`）; static single-source groups from `_spec.edges`; recover `END` groups from `_builder_spec.edges`; join groups from tuple keys; conditional groups from `_conditional_edges`
- [X] T025 [US1] Implement declaration groups in `_export_graph` in `src/freegraph/_stategraph.py`: iterate `builder_spec.node_records` in `spec.nodes` order; each `(target,label)` → `_EdgeGroup((name,), target, True, label)`; `END` → `__end__`
- [X] T026 [US1] Implement static reachability in `_export_graph` in `src/freegraph/_stategraph.py`: `reachable={"__start__"}`; iterate groups until fixpoint (`all(src in reachable)` ⇒ add target); only emit satisfiable groups; `__end__` is a sink
- [X] T027 [US1] Implement terminal `END` edges + dedupe in `_export_graph` in `src/freegraph/_stategraph.py`: reachable node with no emitted outgoing edge ⇒ `Edge(node,"__end__",False,None)`; dedupe by `(source,target)` with `conditional=True` winning, else first-wins; preserve deterministic order
- [X] T028 [US1] Implement node metadata + `__interrupt` in `_export_graph` in `src/freegraph/_stategraph.py` per `contracts/graph-export-contract.md` §2.2; MUST shallow-copy user metadata and MUST NOT mutate `_builder_spec` / `_spec`
- [X] T029 [US1] Replace the `CompiledGraph.get_graph` stub in `src/freegraph/_stategraph.py`（按符号定位；当前约 `:572`）: validate keyword-only `xray`; return `_export_graph(self._spec, self._builder_spec, self._conditional_edges, self.interrupt_before_nodes, self.interrupt_after_nodes)`; v1 ignores truthiness; MUST NOT execute / call `stream()`
- [X] T030 [US1] Update R-01 / R-02 old assertions: `tests/runtime/test_conditional_edge_surface.py` 与 `tests/facade/test_compiled_graph.py`（按 `get_graph` 未实现列表定位；当前约 `:101` / `:76`）— remove `get_graph` from the "unimplemented" lists, add positive assertions; **split-don't-delete**
- [X] T031 [US1] Run `.venv/bin/python -m pytest -q tests/runtime/test_graph_export.py tests/facade/test_get_graph.py tests/runtime/test_conditional_edge_surface.py tests/facade/test_compiled_graph.py`; record exact output in `harness/verification/B22F1/manual-verification.md` §2.1

**Checkpoint**: US1 独立可验收 —— 无运行即可拿到完整图结构，MVP 成立。

---

## Phase 4: User Story 2 - 生成 mermaid 文本用于评审 (Priority: P2)

**Goal**: `Graph.draw_mermaid()` 返回合法、确定、含全部节点名的 mermaid 文本；
条件边虚线 + 标签（无标签仅虚线）。

**Independent Test**: 对 US1 的 `Graph` 调用 `draw_mermaid()`；断言首行 `graph TD;`、
含全部节点名、普通边 `-->`、条件边 `-.` / `.->`、特殊字符转义、重复调用逐字相同。

### Tests for User Story 2（先写、先失败）

- [X] T032 [P] [US2] Write `tests/contracts/test_graph.py` additions: `Graph.draw_mermaid` exists; empty graph returns non-empty `str`; header / 每条行以 `;` 结尾；`nodes` 全部出现；determinism（两次逐字相等）；`Edge(conditional=True, condition=None)` 合法且 `draw_mermaid` 不抛（T-6）；no `mermaid.ink` / `http` / `https`
- [X] T033 [US2] Write `tests/contracts/test_graph.py` escaping cases: `a"b` / `x\ny` / `p|q` / `#` / `\` / `&` / `<` / `>` / `{p}` / **中文节点名** / **emoji 节点名**; `_safe_id` 形态（`a\22b` / `x\ay`；非 ASCII 转为 `\` + hex）；标签实体（`#quot;` / `<br/>` / `#124;` / `#92;` / `#35;`）；不同节点名不碰撞
- [X] T034 [US2] Write `tests/runtime/test_graph_export.py` mermaid integration: conditional edge label（`route` / `destinations` 标签）；`condition is None` 仅虚线；join / 终结 `END` 边；空图；特殊字符节点
- [X] T035 [US2] Implement private `_safe_id(label)` in `src/freegraph/contracts/graph.py`: `[A-Za-z0-9_-]` 原样，其它 `\` + lowercase hex codepoint（上游 `_to_safe_id` 同款）
- [X] T036 [US2] Implement private `_escape_label(text)` in `src/freegraph/contracts/graph.py`: 先 `#` → `#35;`，再 `"` / 换行 / `<` / `>` / `&` / `\|` / `\` 的实体映射；MUST be deterministic and idempotent-safe（不二次转义）
- [X] T037 [US2] Implement `Graph.draw_mermaid()` in `src/freegraph/contracts/graph.py`: header `graph TD;`; node lines `\t{id}["{label}"];`; plain `-->`; conditional `-. &nbsp;{label}&nbsp; .->` or `-.->`; empty graph `graph TD;\n`; 零 import 副作用 / 零网络 / 零环境变量（T-5）
- [X] T038 [US2] Run `.venv/bin/python -m pytest -q tests/contracts/test_graph.py tests/runtime/test_graph_export.py`; record exact output in `harness/verification/B22F1/manual-verification.md` §2.2

**Checkpoint**: US2 独立可验收 —— mermaid 文本合法、确定、可读。

---

## Phase 5: User Story 3 - 断网也能出图 (Priority: P3)

**Goal**: `draw_mermaid()` 在断网 / 零出站环境下必然成功；框架出站计数 == 0。

**Independent Test**: socket 监测夹具下调用 `draw_mermaid()`；断言成功、返回非空 `str`、
出站计数为 0；同时扫描图导出模块无 `socket` / `urllib` / `http` / `subprocess` import。

### Tests & Verification for User Story 3

- [X] T039 [P] [US3] Write `tests/runtime/test_graph_offline.py`（新文件 · 署名头）: monkeypatch `socket.socket` → 计数并抛错；`draw_mermaid()` 仍成功；计数 == 0；`get_graph()` 同样零出站
- [X] T040 [US3] Write `tests/runtime/test_graph_offline.py` static checks: `src/freegraph/contracts/graph.py` / `src/freegraph/_stategraph.py` 的**代码体**不含 `mermaid.ink`；不含 `os.environ` / `os.getenv`；不 import `socket` / `http` / `urllib` / `subprocess`。**MUST NOT** 对 `http://` / `https://` 做 blanket 扫描——署名头含项目 GitHub URL（原则 X），扫描口径 MUST 排除首行版权头
- [X] T041 [US3] Run `.venv/bin/python -m pytest -q tests/runtime/test_graph_offline.py tests/contracts/test_graph.py`; record exact output in `harness/verification/B22F1/manual-verification.md` §2.3

**Checkpoint**: US3 独立可验收 —— 断网必然成功、零出站。

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: 差分、一键验收、人工记录、基线回归。

- [X] T042 Run differential probe `.venv/bin/python -m pytest -q tests/differential/test_parity_probe.py`（图导出场景随 `_run_graph_scenarios()` 收集；上游缺席即 skip）; record pass/skip/output in `harness/verification/B22F1/manual-verification.md` §3
- [X] T043 [P] Create `harness/verification/B22F1/acceptance.py`（署名头；退出码 0/1/2；打印 `B22F1 acceptance: PASS|FAIL`）：覆盖 A1（断网 `draw_mermaid`）、A2（出站 0）、A3（`xray` 两例）、A4（自有类型 + 依赖门禁）
- [X] T044 Create `tests/runtime/test_graph_acceptance.py`（署名头）: subprocess 真跑 `harness/verification/B22F1/acceptance.py`；断言退出码 0 且 stdout 含 `B22F1 acceptance: PASS`
- [X] T045 Update `harness/verification/B22F1/manual-verification.md`: 五段式实际输出（MUST NOT 伪造）；A1–A4 逐条结论；T-1…T-6 追认文字（发起者 2026-11-20 · 承接方 B22F1）
- [X] T046 **必做**：新增/扩展 `tests/runtime/test_graph_manual_record_guard.py`（署名头；参考既有 `test_manual_record_guard.py` 模式）：断言 `harness/verification/B22F1/manual-verification.md` 存在、五个必需段落非空、A1–A4 与 T-1…T-6 追认文字非空、实测输出段非占位；安排在 T045 之后，MUST NOT 造成永久红 CI
- [X] T047 Update `README.md` 的 API 兼容矩阵：`Command` 泛型 · `add_node(destinations=)` · `Graph.draw_mermaid` · `Edge.condition=None`（节点声明边）；MUST NOT 漏记（原则 X；⚠️ **2026-11-26 上游对齐 P4**：该字段名**已改名**为 `data` ⇒ 见**阶段 7**）
- [X] T048 Re-run the full baseline `.venv/bin/python -m pytest -q`; 逐条核对 plan.md「变红清单」R-01…R-08；确认无新增红；把最终计数写入 `harness/verification/B22F1/manual-verification.md` §5
- [X] T049 Run `quickstart.md` §1–§8 的手工命令；核对 §1 / §2 / §3 / §4 / §5 / §6 的期望输出；§9 为人工记录说明，其结果由 T045 写入 `harness/verification/B22F1/manual-verification.md`
- [X] T050 [P] Update `specs/b9f1-command-primitive/spec.md` 下游承接 D-8：**只补注记**「已被 B22F1 的静态声明取代（T-4，发起者 2026-11-20）」；运行期 `goto` 语义/断言全部保留

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**: 无依赖，立即开始。
- **Phase 2 Foundational**: 依赖 Setup；**阻塞所有 user story**。
- **Phase 3 US1**: 依赖 Phase 2；产出 `Graph`。
- **Phase 4 US2**: 依赖 US1（需要真实 `Graph`）；可与 US3 并行。
- **Phase 5 US3**: 依赖 US2（`draw_mermaid` 已存在）；可与 US2 的测试并行准备。
- **Phase 6 Polish**: 依赖 US1 / US2 / US3 完成。

### User Story Dependencies

- **US1（P1）**：无其它 story 依赖；MVP。
- **US2（P2）**：需要 US1 的 `get_graph` 产出。
- **US3（P3）**：需要 US2 的 `draw_mermaid`。

### Within Each User Story

- 测试先写并失败 → 实现 → 回归。
- 数据类 / 归一化先于导出算法；导出算法先于门面。
- 文档与快照更新在实现之后、Polish 之前。

### Parallel Opportunities

- Phase 1：T002 / T003 可并行；T004 在 T002 之后（同一 `manual-verification.md`，串行）。
- Phase 2：T005 / T006 并行；T008 / T009 / T010 串行（同文件）；T013 / T014 / T015 可并行（不同文档）。
- US1：T017 先创建 `test_graph_export.py`；T018 → T019 → T020 紧随其后追加（同文件，串行）；T021 / T022 / T023 可与 T017 并行（不同文件）。T024 → T025 → T026 → T027 → T028 → T029 串行（同文件）。
- US2：T032 先改 `test_graph.py`；T033 紧随其后追加（同文件，串行）；T034 在 T032/T033 之后（追加 `test_graph_export.py`）；T035 → T036 → T037 串行。
- US3：T039 先创建 `test_graph_offline.py`；T040 紧随其后追加（同文件，串行）。
- Polish：T043 / T047 / T050 可并行；T042 → T049 → T044 → T045 → T046 → T048 串行（`manual-verification.md` / 验收 / 记录守卫依赖）。

---

## Parallel Example: User Story 1

```bash
# 先并行写不同文件
Task: "Create tests/runtime/test_graph_export.py node/edge cases"
Task: "Write tests/facade/test_get_graph.py"
Task: "Add GraphScenario + D-01…D-15 to tests/differential/parity_probe.py"

# test_graph_export.py 的后续追加（同文件，串行）
Task: "Append declaration cases"
Task: "Append topology cases"
Task: "Append metadata cases"

# 再串行实现导出算法（同一文件）
Task: "_EdgeGroup + static/conditional/join groups"
Task: "declaration groups"
Task: "reachability"
Task: "terminal END + dedupe"
Task: "metadata + __interrupt"
Task: "replace get_graph stub"
```

---

## Implementation Strategy

### MVP First（仅 US1）

1. 完成 Phase 1 / Phase 2。
2. 完成 US1（T017–T031）。
3. **STOP & VALIDATE**：不运行图即可得到完整 `Graph`；`xray=True ≡ False`。
4. 再进入 US2（mermaid）与 US3（断网）。

### Incremental Delivery

- **增量 1（US1）**：图结构断言可用（C13）。
- **增量 2（US2）**：mermaid 文本可贴评审（C14）。
- **增量 3（US3）**：断网 / 零出站判据闭环（原则 I）。
- **收尾**：差分 + 一键验收 + 人工记录 + 全量回归。

### 关键风险与处置

| 风险 | 处置 |
|---|---|
| `Command` 泛型破坏既有运行期测试 | T005 先锁字段 / `PARENT` / `__slots__`；T007 后只加 `Generic` |
| `destinations` 误入执行路径 | T011 只写 `_NodeRecord`；T016 断言 `_edges` / `GraphSpec` 不变 |
| 图导出多出 / 少边 | T019 / T023 锁 D-11…D-15 与 X-08；T026 静态闭包 |
| mermaid 特殊字符非法 | T033 覆盖 `"` / 换行 / `\|` / `\` / `#`；T036 先转义 `#` |
| 断网测试假绿 | T039 monkeypatch `socket.socket` 并断言计数 == 0 |
| 破冻结面漏记 | T013 / T014 / T015 / T047 / T050 逐项更新快照、契约、矩阵、追认 |
| 环境性红 | 全程使用 `.venv`；T002 / T048 记录真实输出 |

---

## 完成判据（DoD）

- [X] `.venv/bin/python -m pytest -q` 全绿（≥ 基线 1661 passed，0 failed）。
- [X] `harness/verification/B22F1/acceptance.py` 退出码 0，打印 `B22F1 acceptance: PASS`。
- [X] A1–A4 全部通过（离线 / 零出站 / `xray` / 自有 `Graph`）。
- [X] D-01…D-15 全部按判词通过（上游缺席时 skip）。
- [X] T-1…T-6 的回溯修订、兼容矩阵、人工追认全部落库。
- [X] `harness/verification/B22F1/manual-verification.md` 五段式完整、实测输出非空、无伪造。

## Phase 7: Convergence（2026-11-26 · 上游对齐批次 P4 · `Edge` 第四字段改名 `data`）

> **触发**：宪法原则 XI「上游优先」的「照抄的三条纪律 ① **逐字**照抄（含上游的**命名**）」——
> 本 feature 消费的 `Edge`（B2F1 冻结面）第四个字段原名 `condition`，上游
> `langchain_core.runnables.graph.Edge` 的**同一槽位**名为 **`data`**（上游 `:75`）
> ⇒ 本 feature 的**全部** `Edge.condition` 表述随之**逐字失效**。
> ⇒ 发起者裁定（2026-11-26）：「四个字段与上游保持一致，同一槽位 · 改名 + 类型收窄」。
> ⇒ 本阶段 = **回溯修订**本 feature 的 spec 侧文档（**代码侧已由实现落定**）。
> ⚠️ **冻结面**：B2F1 的 L1 冻结面被破（字段名 + 顺序）⇒ 走**回溯修订**流程
> （既有断言**一条不删** ⇒ **拆分而不删**）+ **发起者裁定**记录。

- [X] T051 回溯修订 `data-model.md`：`Edge` 字段表（`:33`）第四字段 `condition` ⇒ `data`
  （**同一槽位** · 上游 `:75` 同名）+ 字段顺序对齐上游；`_EdgeGroup` 字段表（`:152`）同步改名；
  并改写 `:191`（不参与去重键）/ `:223`（标签转义）/ `:233`（mermaid 文本模板）的字段名，
  在 §1.2 追加**类型收窄**注记（上游 `Stringifiable | None` ⇒ 本版 `str | None`）
  · per FR-016（自有 `Graph` 类型）/ 宪法原则 XI（contradicts）
- [X] T052 回溯修订 `spec.md` 的全部 `Edge.condition` 表述 ⇒ `Edge.data`：
  H-7（`:42`）· FR-016 段（`:138-139`）· 上游对照 P-16（`:186`）· 差分 D-06（`:204`）·
  偏离登记 X-07 / X-09（`:225` 及偏离表）· Edge Cases / Clarifications（`:318-320` / `:350` /
  `:365` / `:377` / `:397` / `:422`）· FR-018（`:429`）· SC-015（`:503-504`）· 交付物（`:545`）
  · per FR-016 / SC-006 / SC-015 / 宪法原则 XI（contradicts）
- [X] T053 回溯修订 `plan.md`（`:98` 条件边判据 · `:185` T-6 不变式 · `:343` mermaid 代码片段 ·
  `:362` 偏离口径）与 `quickstart.md`（`:96` / `:110-114` 断言与期望）里的字段名
  · per plan: 图导出实现决策 / quickstart: 可复现示例（contradicts）
- [X] T054 回溯修订 `research.md`（`:131` mermaid 标签口径 · `:140-142` D-12 决策与理由 ·
  `:167` T-6 注记）与 `contracts/graph-export-contract.md`（`:145` 判重口径 · `:240` 契约行 ·
  `:261` mermaid 文本模板）里的字段名 · per research: D-12 / contract: §5.1.3（contradicts）
- [X] T055 改写**偏离登记 X-09** 的表述：原「freegraph 的 `Edge.condition` 用分支名」⇒
  「freegraph 的 **`Edge.data`**（**与上游同槽位同名**）用分支名；上游同名字段恒为 `None`
  ⇒ **DIFF**」；并把 **X-07** 的「`condition=None`」改名为「`data=None`」；
  另**新增一条 DIFF**：本版 `Edge.data` 的**类型收窄**（上游 `Stringifiable | None`
  ⇒ 本版 `str | None`）· per 宪法原则 XI / 偏离登记纪律（missing）
- [X] T056 在本文件的**追溯矩阵**追加 T051…T055 的落点行（spec 条目 → 任务），
  并把本阶段六个任务**勾选**为已完成 + 追加**执行记录**（2026-11-26 · 上游对齐 P4）
  · per SC-004（可判定验收判据）（partial）

---

## 执行记录 · Phase 7（2026-11-26 · 上游对齐批次 P4 · 发起者裁定）

> **6 个任务全部完成**（T051–T056，均已勾选 `[X]`）。
> **触发**：宪法原则 XI「照抄的三条纪律 ① **逐字**照抄（含上游的**命名**）」——
> 本 feature 消费的 `Edge`（B2F1 冻结面）第四字段原名 `condition`，上游
> `langchain_core.runnables.graph.Edge` 的**同一槽位**名为 `data`（上游 `:75`）
> ⇒ 本 feature 的**全部** `Edge.condition` 表述随之**逐字失效**。
> **发起者裁定**（2026-11-26）：「四个字段与上游保持一致，同一槽位 · 改名 + 类型收窄」。

| # | 落点 | 处置 |
|---|---|---|
| 1 | `data-model.md` | §1.2 `Edge` 字段表（第四行 + 顺序对齐上游 + 类型收窄注记 + T-6 不变式）· §4.1 `_EdgeGroup` 字段表 · §4.2 来源表的列名 · §4.5 去重口径 · §5.2 转义 · §5.3 mermaid 模板 |
| 2 | `spec.md` | H-7 · FR-016 段 · 上游对照 P-04 / P-16 · 差分 D-06 · 偏离登记 X-07 / X-09 · Edge Cases · Clarifications · FR-018 · SC-015 · 交付物 |
| 3 | `plan.md` + `quickstart.md` | 条件边判据 · T-6 不变式行 · mermaid 代码片段 · 偏离口径行；quickstart 的三处断言与期望 |
| 4 | `research.md` + `contracts/graph-export-contract.md` | D-11 标签口径 · D-12 决策与理由 · D-15 追认清单；契约 §3.5 判重 · §5.1.3 · §5.3 边行格式 |
| 5 | 偏离登记 | **X-09** 改写为「freegraph 的 **`Edge.data`**（**与上游同槽位同名**）用分支名」；**X-07** 的 `condition=None` 改名 `data=None`；**新增 X-14**（`Edge.data` 的**类型收窄** ⇒ DIFF · 非更严）并补进「X ↔ P 对应」 |
| 6 | 本文件 | 追溯矩阵 FR-005 / FR-017 / SC-015 三行追加 T051–T055 落点；T015 / T047 的历史描述**加指向注记**（不改历史原文） |

> ⚠️ **不做的事**（明示，避免误读）：① **不改**任何**运行期行为**（mermaid 文本、图导出、
> 判重口径**一字不变**）；② **不改** `_EdgeGroup` 的**私有**性质（仍是 L3 内部类型）；
> ③ **不改** X-07 的**放宽语义**（无标签声明边仍可 `data=None`）。

## Phase 8: Convergence（2026-11-26 · 上游对齐批次 P4 · 节点 metadata 渲染）

> **触发**：实测发现 freegraph 的 `draw_mermaid` **完全不渲染 `Node.metadata`**，
> 而上游 `graph_mermaid.py:150-196` 会把 metadata 画在节点标签下
> （`name<hr/><small><em>k = v</em></small>`）。
> ⇒ 后果：上游图上能看到 `defer = True` / `__interrupt = before` / 用户自定义 metadata，
> freegraph 图上**什么都看不到**（`_export_nodes` 已写 metadata，渲染器把它扔了）
> ⇒ **直接违背「可视化」目标**，且与 `defer` 是否兑现**无关**。
> ⇒ 发起者裁定（2026-11-26）：**渲染 metadata**（本 feature 的 `draw_mermaid` 属地）。

- [X] T057 在 `src/freegraph/contracts/graph.py` 追加 `_format_metadata_value` /
  `_metadata_lines`（**上游同款** · `graph_mermaid.py:65-83`：标量 / 标量序列可渲染，
  `set` 先排序，其余静默跳过），并在 `draw_mermaid` 的节点标签追加
  `<hr/><small><em>…</em></small>` · per FR-016（mermaid 文本）/ 宪法原则 XI（missing）
- [X] T058 多行**用 `<br/>` 连接**（非上游的裸换行）⇒ 保持契约 §5.5.4「无裸换行」不变量 ⇒
  归入既有 **X-04（更严输出约束）** 的登记 · per 契约 §5.5.4 / X-04（contradicts）
- [X] T059 回溯修订 `data-model.md`（§5.2 节点行 + §5.3 边行下方的标签说明）与
  `contracts/graph-export-contract.md` §5.2（节点行格式）、§5.5.4（裸换行的例外）·
  per FR-016 / 契约 §5.2（contradicts）
- [X] T060 回溯修订 `spec.md`：mermaid 输出的 **FR** 段补「节点 metadata 渲染」；
  **X-04** 的登记补「metadata 多行用 `<br/>`」· per FR-016 / 偏离登记纪律（contradicts）
- [X] T061 测试：`tests/contracts/test_graph.py::TestGraphMermaidMetadata`（标量 / 序列 /
  set 排序 / 不可渲染跳过 / 空 metadata 不变 / 转义先于 HTML 包裹 / 确定性）·
  per SC-004（contradicts）
- [X] T062 在本文件 `## 执行记录` 追加本阶段记录（2026-11-26 · P4）· per SC-004（partial）

---

## 执行记录 · Phase 8（2026-11-26 · 上游对齐批次 P4）

> **6 个任务全部完成**（T057–T062）。

| # | 落点 | 处置 |
|---|---|---|
| 1 | `contracts/graph.py` | 新增 `_METADATA_SCALARS` / `_format_metadata_value` / `_metadata_lines`；`draw_mermaid` 节点标签追加 metadata 段 |
| 2 | 多行连接 | **`<br/>`**（非裸换行）⇒ 保持 §5.5.4；属 **X-04 更严输出** |
| 3 | `data-model.md` / `contracts/graph-export-contract.md` | §5.2 节点行格式 + §5.5.4 例外 + 说明 |
| 4 | `spec.md` | FR（mermaid 输出）补 metadata 渲染；X-04 补 `<br/>` |
| 5 | `tests/contracts/test_graph.py` | 新增 `TestGraphMermaidMetadata`（7 条） |

> ⚠️ **效果**：`get_graph()` 写入的 `defer` / `__interrupt` 标记与用户自定义 metadata
> **都会上图**；不可渲染的值（映射 / 对象 / 嵌套容器）**静默跳过**（不报错）。

---

## 2026-12-16 增量：xray 渲染消费核对（W3 · 串行步 25）

> **唯一权威** = [spec.md](./spec.md) 增量节（裁定 9 / 10 · **FR-030…FR-039** ·
> **SC-019…SC-027** · D-16…D-22 · T-7 · E-17…E-25 + §1.3 补遗）·
> 设计 = [plan.md](./plan.md) 增量节（技术路线 · **冻结断言扫描清单 R-09…R-19** ·
> 基线 184 项全绿）· [research.md](./research.md) §5/§6（D-16…D-22 决策）·
> [contracts/graph-export-contract.md](./contracts/graph-export-contract.md) **§9**
> （T-7 契约修订 · 输出结构 / 簇框 / 形状 / 6.7 / I-13…I-15）·
> [data-model.md](./data-model.md) §7（渲染侧派生形状 · **数据面零改动**）·
> [quickstart.md](./quickstart.md) §10（验证场景与判词）。
>
> ⚠️ **决策点全部闭合**（clarify 轮 2026-12-16）：Q1 = **B 零依赖版**（裁定 9 ·
> 簇框 + 外观三件 · X-04 保持 · 签名仍无参）· Q2 = **A**（裁定 10 · `get_subgraphs`
> 不公开 · B34F1 候选）⇒ 唯一破冻结面 = **T-7**（X-05 样式输出口部翻转 ·
> 追认载体 = spec Session 2026-12-16 · 发起者 2026-12-16）。
> ⚠️ **W3 红线**（每条实现任务通用）：渲染引擎**零重造**——`Graph.draw_mermaid()`
> **单流程**内增量输出（FR-036 结构断言）· **数据面零改动**（`_stategraph.py` 一行不动
> · B27F1 D-10 判词恒绿 = 验收判据）· **零新增符号**（门面 11 / 契约层 50 /
> runtime 32 恒定）· **零新增依赖**（E-25）。
> ⚠️ **编号消歧**：本增量的 **T063–T079** 与本文件历史任务（T001–T062）同段续号；
> 故事标签用 **US-A / US-B**（区别于 M2 的 US1–US3）；文中引用其它 feature 的
> T0xx 一律带 feature 前缀（既有纪律）。
> ⚠️ **测试是交付物**（沿用本文件抬头口径）⇒ 每个增量故事 **MUST 先写测试并确认其
> 失败**（红 ⇒ 绿）；R-09…R-15 的翻转批 **MUST** 按「拆分而不删」（原断言文本保留为
> 注释 + 新判词）。

## Phase 9: 增量 Foundational（基线取证与守卫核对 · **阻断**全部增量故事）

**Purpose**: 增量开工前的**绿基线在册**与**恒定守卫核对**（宪法 v1.11.0「冻结断言清单 MUST 实测化」）

- [X] T063 在 `harness/verification/B22F1/manual-verification.md` 追加「**2026-12-16 增量**」节并记**绿基线**（**实跑** · 禁编造）：① 受影响测试面计数复跑核数（plan 增量节 2026-12-16 实测值：9 文件 **109 passed** + `test_parity_probe.py` **28 passed · 1 skipped** + `test_facade_gates.py` **44 passed** + `test_b25f1_final_acceptance.py` **3 passed** = 184 项）② 现行口径复测：门面 `freegraph.graph.__all__` = **11** / `freegraph.runtime.__all__` = **32** / 契约层 = **50**（`tests/facade/test_facade_gates.py:802` 门禁绿即证）③ **零新守卫**声明：既有门禁已覆盖（计数 gate `:802` · 零依赖 AST `tests/runtime/test_graph_offline.py::test_graph_sources_have_no_forbidden_*` · 矩阵逐字 gate G19）⇒ 本增量不新建守卫文件 ④ plan 扫描清单 **R-09…R-19** 逐条 `file:line` 复核在册

**Checkpoint**: 基线在册 · 守卫恒绿 ⇒ 增量故事可开工。

## Phase 10: US-A 渲染主体（FR-030…FR-034 / FR-036 · 裁定 9 · D-16…D-22）🎯 增量 MVP

**Goal**: `draw_mermaid()` 输出对齐上游默认渲染——**结构簇框**（嵌套 / 空簇 / 孤立簇）+
**外观三件**（frontmatter 常量块 / classDef 常量块 / first-last 体育场形 + `<p>` + 回落 +
折行）+ **重名 `ValueError`**（上游母版 = `graph_mermaid.py:131-292` · 2026-12-16 重核）

**Independent Test**: quickstart §10.1 嵌套图代码 + 6 条预期判词（frontmatter 起始 /
`graph TD;` / 嵌套簇 `mid > in2` / `:::first` 体育场形 / classDef 三行结尾 / 结构投影
对拍上游）——不依赖 US-B / 差分即可独立判定

### Tests for US-A（MUST 先写 · MUST 先失败）

- [X] T064 [US-A] 在 `tests/contracts/test_graph.py` 新增测试类（**署名头**沿用文件既有；
  建议名 `TestGraphMermaidXrayRender`）写**全部新判词**（**①–⑤ = 红先判词 · 当前必红；
  ⑥ = 守卫件 · 预期即绿**（先例 B10F1 T060「属守卫」口径））：
  ① **簇框主体**（FR-030 · SC-019/020）：含 `:` 前缀 id 的 `Graph` ⇒ `subgraph <前缀末段>`
  … `end` 成组；多级前缀 ⇒ **嵌套簇**；**空簇**（簇内零边）与**孤立簇**（与父图无边）
  同样成簇；无前缀节点留平铺区且相对序不变（母版 E-17/E-18/E-19/E-21 · 契约 §9.2）；
  ② **外观三件**（FR-032/033/034 · SC-023）：输出以固定 frontmatter 块起始
  （`---\nconfig:\n  flowchart:\n    curve: linear\n---\n`）+ `graph TD;`；以 classDef
  三行（`default fill:#f2f0ff,line-height:1.2` / `first fill-opacity:0` /
  `last fill:#bfb6fc`）结尾（**含空图**）；唯一无入边节点 = `id(["…"]):::first;`、
  唯一无出边 = `:::last;`、多/缺 ⇒ 回落 M2 普通格式无类标记（E-22）；**first == last**
  （单节点图）⇒ `:::last` 胜出（D-18 怪癖）；裸名首尾 ∈ {`*`,`_`,`` ` ``} ⇒ `<p>…</p>`
  包裹（转义后裸包 · metadata 追加在包裹后 · D-22）；边标签 >9 词 ⇒ `&nbsp<br>&nbsp`
  折行（先分词 → 逐词转义 → token 裸插 · D-20）；
  ③ **重名失败**（FR-031 · SC-022）：两个簇末段冲突 ⇒ 内置 `ValueError` 且消息点名
  重复簇名（输出前预扫描 · D-19 · 不产出半截文本）；
  ④ **确定性**（FR-038⑤ · SC-027）：同图两次调用逐字相等（含簇序 = 前缀在 nodes
  元组中的首现顺序 · D-21）；⑤ **普通节点行/边行格式逐字不变**（FR-035 · 无 `:` 前缀
  且非 first/last 的节点仍为 `\t{id}["{label}"];`）；
  ⑥ **守卫件**（FR-036 结构断言 · 预期即绿）：AST 遍历 `src/freegraph/contracts/graph.py`
  （**排除 docstring**）断言含 `graph TD;` 的**代码**字符串字面量**恰 1 处**（实现后 =
  frontmatter 常量块 ⇒ 单一事实源 ⇒ 无平行生成器）+ `inspect.signature(Graph.draw_mermaid)`
  **无参数**（X-11）

### Implementation for US-A（同文件串行链 · MUST 按序）

- [X] T065 [US-A] 在 `src/freegraph/contracts/graph.py` 新增**模块级常量 + L1 私有
  helper**（不动 `_safe_id` / `_escape_label` / `_metadata_lines` / `draw_mermaid_png`）：
  `_FRONTMATTER_BLOCK` / `_CLASSDEF_BLOCK`（常量文本 · E-25 零依赖）· 簇分组 helper
  （节点 id `:` 前缀链 → `prefix → (nodes, edges)` · D-16 · 簇标识 = `prefix.rsplit(":",1)[-1]`）·
  `_first_node_id` / `_last_node_id`（与 L3 `_single_sourceless`/`_single_sinkless`
  **同算法同语义** · ARCH-1 禁跨层 import · D-18）· `_wrap_markdown_label`（`<p>` 规则）·
  `_fold_edge_label`（>9 词折行 · D-20 次序写死）
- [X] T066 [US-A] 在 `src/freegraph/contracts/graph.py` 重排 `Graph.draw_mermaid()`
  为**单流程**（契约 §9.1 布局）：frontmatter 块 → `graph TD;` → 平铺区节点行 →
  边区（平铺边与簇块按前缀首现序交错 · 簇内 = 节点行[按 nodes 元组序]+边行[按 edges
  元组序]+递归嵌套簇）→ classDef 块；**入口先做重名预扫描**（重复 ⇒ `ValueError`
  点名）；first/last 形状 + 回落 + `<p>` + 折行接线；**同步更新 docstring**（R-17：
  「输出以 `graph TD;` 开头」过期 ⇒ 新口径 + T-7 注记）。⚠️ 红线：**单流程**（MUST NOT
  新增第二个公开函数 / 平行生成器 · FR-036）· 零新 import（FR-037）· 签名无参（X-11）
  ⇒ T064 红转绿

**Checkpoint**: US-A 独立可跑 —— 嵌套图 xray 导出含簇框 + 外观三件（quickstart §10.1
六条判词逐条过 · **增量 MVP**）。

## Phase 11: US-B 配套面与零回归（FR-035 / FR-038 · R 批翻转）

**Goal**: 回归与共存面逐条判据化——`xray=False` 数据面零回归 / metadata·defer 簇内共存 /
特殊字符合法性零回归 / R-09…R-15 既有断言按「拆分而不删」翻转

**Independent Test**: quickstart §10.2 回归与边界五条 + `test_graph.py` /
`test_get_graph.py` 全绿

### Tests for US-B（MUST 先写 · **US-A 落地后落笔** —— 红先性由 Phase 10 承担 · 本阶段
= 判词固化；**守卫件**（T067①③ · 实现前即绿）与新增判词件（T067② / T068 全部）逐条
标注在任务内 · 先例 B10F1 Phase 10 同款注记）

- [X] T067 [P] [US-B] 在 `tests/facade/test_get_graph.py` 追加（**①③ = 守卫件 · 预期即绿**；
  **② = 新增判词 · US-A 落地后即绿**）：① `xray=False` 与
  无子图图的 `nodes`/`edges` 逐项相等回归用例（SC-021 · D-09/D-10 口径 · 数据面零改动
  的门面级守卫）② 嵌套图门面消费轻判据（`get_graph(xray=True).draw_mermaid()` 返回
  `str` 非空且含 `subgraph` 标记——重判词归 US-A/差分）③ PNG 占位与内容无关注记用例
  （E-24 · `draw_mermaid_png()` 字节恒定）
- [X] T068 [P] [US-B] 在 `tests/contracts/test_graph.py` 追加配套面用例：① **簇内
  metadata/defer 共存**（SC-024 · FR-038②）：`add_node(…, metadata=…, defer=True)` 的
  子图拍平后，簇内节点行仍含 `name<hr/><small><em>…` 段（X-04/P4 口径 · 多行 `<br/>`）；
  ② **特殊字符零回归**（SC-025 · FR-035）：D-04 场景（`a"b` / `x\ny` / `中文`）在新输出
  下转义 + `["..."]` 容器判据不变；③ 不可达业务节点不入簇不出边（E-20 · FR-038③）

### R 批翻转（MUST 在 T066 之后 · 拆分而不删）

- [X] T069 [US-B] 按 plan 扫描清单 **R-09…R-15** 逐条翻转
  `tests/contracts/test_graph.py`（原断言文本保留为注释 = 拆分而不删 · 新判词 = 契约 §9）：
  `:252` 空图精确相等 ⇒ frontmatter+`graph TD;`+classDef · `:260` 首行 ⇒ frontmatter 块后
  接 `graph TD;` · `:261`/`:262` ⇒ 体育场形判词（a=first / b=last）· `:264` ⇒ 豁免行清单
  （frontmatter 块 / classDef / `subgraph X` / `end` 不以 `;` 结尾 · 节点/边行判据保持）·
  `:305` ⇒ frontmatter 起始 · `:349` ⇒ 单节点新判词（first==last ⇒ `:::last`）；
  ⚠️ 与 T068 同文件 ⇒ 按编号顺序串行

**Checkpoint**: US-B 独立可判 —— 回归恒绿 + 共存判词在册 + R-09…R-15 处置完毕。

## Phase 12: 差分 XR-01…XR-07（D-16…D-22 · SC-019 · 对拍纪律）

**Goal**: 与上游实跑做**结构投影**对拍（簇集合 / 簇成员 / 嵌套关系 / 外观块存在性）；
MUST NOT 全文逐字对拍（容器/转义/文案 = 已裁区）；上游缺席即 skip · 假 SAME == 0

- [X] T070 在 `tests/differential/parity_probe.py`：① **R-16** 扩展
  `_graph_ok_mermaid`（:6933-6938）豁免行清单（frontmatter 块 / classDef / `subgraph X` /
  `end`——与 R-13 同款纪律 · 消费点 :6987/:7007 的 `mermaid_ok` 判词恢复有效）；
  ② 新增 **XR-01…XR-07** 七场景（`XR-` 前缀纪律 · 沿用 B10F1 `DI-` 先例 · 对应
  spec D-16…D-22）：单层嵌套 / 多级嵌套+深度收敛（`xray=True/1/2/0`）/ 单子图空簇 /
  不可达 ghost+孤立子图 / 簇重名 `ValueError` / `xray=False` 外观正交 / 簇内 metadata
  （STRICTER 注记）——每场景 = freegraph 侧 + 上游侧**结构投影**提取器 + 判词
- [X] T071 在 `tests/differential/test_parity_probe.py` 接线 XR 场景组调用 + 实跑核对
  （上游缺席即 skip · **假 SAME == 0** · 判词三态与 spec §5 表逐条一致）；依赖 T070（同链串行）

**Checkpoint**: 差分判词在册（D-16…D-22 目标判词 SAME×5 / SAME 类型·文案不同×1 /
STRICTER×1 · 以实跑为准）。

## Phase 13: 验收同批 · demo · 全量回归（承接义务 ①② · **闸口**）

- [X] T072 [P] 在 `harness/verification/B22F1/acceptance.py` 增 **A5+ 闸口**（退出码可判定）：
  A5 嵌套图 xray 渲染含簇框+外观三件 · A6 空簇/孤立簇/回落形态 · A7 重名 `ValueError` ·
  A8 `xray=False` 数据面回归（D-09/D-10）；既有 `:69` 的 `"graph TD;" in text` 子串
  判据**不动**（恒绿）；A1–A4 原样保持
- [X] T073 [P] 在 `harness/demo/` 扩展**嵌套图 xray 导出用例**（visualization / graph_core
  面 · `target.py` 只读 **MUST NOT 动**）：嵌套图 `get_graph(xray=True).draw_mermaid()`
  输出簇框的演示用例 + 判词打印
- [X] T074 **全量重跑 + 复扫**（承接义务 ① · 闸口）：`.venv/bin/python -m pytest -q`
  全绿（≥ 基线 · 计数入 manual-verification）+ R-09…R-19 逐条处置核对 + **新红点扫描**
  （MUST 实测 · MUST NOT 只凭推理；发现 ⇒ 登记入 plan 扫描清单再处置 · 拆分而不删）+
  quickstart §10.3 三条命令实跑 + 零依赖门禁（`dependencies = []` · AST 扫描恒绿）

**Checkpoint**: 验收闸口绿 · 全量绿 · 复扫在册。

## Phase 14: 回溯修订批（spec §9 义务表 · 销账与承接注记）

- [X] T075 [P] 修订 `COMPAT.md` 四行：**:50** B22F1 行销账（「数据面 + **渲染消费核对**均已
  交付 · 拆分而不删 · 不重复销账」措辞）· **:110** 步 25 状态 · **:180** `Graph` 机读行
  回填新外观注记（frontmatter/classDef/簇框/体育场形 + X-04 容器例外 · ⚠️ R-19：`Graph`
  行已在 `MATRIX_ROWS_UPDATABLE_BY_B22F1` 白名单 ⇒ 加注记放行 · **等价程度列 MUST NOT
  变差** · `test_facade_gates.py` G19 gate 复跑把关）· **:275** F 域「无样式 / 无 `xray`」
  旧口径重读
- [X] T076 [P] 修订 `specs/b27f1-subgraph/`：**W3 状态回填「已兑现」**（spec 承接节 +
  `tasks.md` W3 条目注记 · ⚠️ 不重复销账：B27F1 只销「数据面」· 本增量销「渲染消费核对
  + 端到端验收」）
- [X] T077 [P] 修订 `harness/features/README.md` + 下游提示词初稿：**B25F1** 承接注记
  （终验覆盖子图 xray 渲染 · 已有 B10F1/B27F1/B9F1 先例 · 只接线）+ **B34F1** SDK 候选
  登记（`get_subgraphs` 公开面 + 生效条件「**B34F1 立项时核对承接**」· 裁定 10）
- [X] T078 [P] 在 `harness/verification/B22F1/manual-verification.md` 追加**增量五段式**
  （环境 / 步骤 / **实际输出**真实粘贴 / 结论 SC-019…SC-027 逐条 / 遗留）+ **T-7 追认
  文字**（发起者 2026-12-16 · 裁定 9 · 承接方 = 本增量 · 追认载体 = spec Session
  2026-12-16）
- [X] T079 收口：本文件**增量追溯表**补全落点行 + `## 执行记录 · Phase 9–14` 节 +
  `public-api-snapshot.txt` **零改动核对**（裁定 10 = A ⇒ 快照不动即判据）+ 计数门禁
  终核（门面 11 / 契约层 50 / runtime 32）+ 行数预算实测登记（见下）

## 增量行数预算（估算 · 实施后以 T079 实测为准 · MUST NOT 悄悄超支）

实现 ≈ **120–200** 行（`src/freegraph/contracts/graph.py` 单文件 · 零新文件预期）·
测试 ≈ **350–550** 行（T064/T067/T068 新判词 + T069 翻转 + T070/T071 XR 场景）·
文档 ≈ 随 Phase 14 义务表 ⇒ 合计 ≈ **500–800** 行。

## 增量追溯表（判据级 · 宪法 v1.11.0）

### FR / SC → 任务

| 判据 | 任务 |
|---|---|
| FR-030（簇框）/ FR-031（重名失败） | T064 / T065 / T066 · 差分 T070 |
| FR-032（frontmatter）/ FR-033（classDef）/ FR-034（形状+`<p>`+回落） | T064 / T065 / T066 · 翻转 T069 |
| FR-035（X-04 保持边界） | T064⑤ / T068② / T069 |
| FR-036（零重造 · 结构断言） | T064⑥（AST 守卫）· T066（单流程）· T074（复扫） |
| FR-037（零依赖红线） | T065（常量文本）· T074（AST / 依赖门禁复跑） |
| FR-038（配套面零回归与共存） | T067 / T068 / T071 |
| FR-039（裁定 10 处置） | T077（B34F1 登记）· T079（零改动核对） |
| SC-019 / SC-020 | T064① / T070（XR-01/02/03/04） |
| SC-021 | T067① / T071（XR-06） |
| SC-022 | T064③ / T066 / T070（XR-05） |
| SC-023 | T064② / T065 |
| SC-024 | T068① |
| SC-025 | T068② / T069 |
| SC-026 | T074 |
| SC-027 | T064④ / T066 |
| R-09…R-15（翻转批） | T069 · R-16 → T070 · R-17 → T066 · R-18 → 已落（contracts §9 · 本轮）· R-19 → T075 |
| T-7 追认包 | T078（追认文字）· spec Session 2026-12-16（载体 · 已落） |

### 增量 Dependencies & 执行顺序

```text
T063（基线在册）
  ──▶ T064（红测试 · 必红）──▶ T065（helper）──▶ T066（单流程重排）＝ US-A Checkpoint
        │（同文件 contracts/graph.py：T065 → T066 MUST 串行 · 防冲突）
        ▼
T067（facade 文件）∥ T068（contracts 测试文件 · 不同文件可并行）──▶ T069（R 批翻转 ·
  与 T068 同文件按编号串行）＝ US-B Checkpoint
  ──▶ T070（parity_probe.py）──▶ T071（test_parity_probe.py · 同链串行）
  ──▶ T072（acceptance.py）∥ T073（harness/demo/ · 不同文件可并行）──▶ T074【闸口：全量+复扫】
  ──▶ T075（COMPAT.md）∥ T076（b27f1 spec+tasks）∥ T077（harness/features）∥ T078（manual-verification）
       （四者互不重叠 ⇒ 可并行）──▶ T079（收口）
```

- **MVP（增量）** = Phase 10（T064–T066）：嵌套图 xray 渲染含簇框 + 外观三件即构成
  可交付增量（quickstart §10.1 六条判词）；
- **并行示例**：`# T067（tests/facade/test_get_graph.py）与 T068（tests/contracts/test_graph.py）
  不同文件 ⇒ 可并行` · `# T075/T076/T077/T078 四文件互不重叠 ⇒ 可并行`；
- **实现层串行链**（同文件 `src/freegraph/contracts/graph.py`）：T065 → T066（MUST 按序）；
- **增量 DoD**：① 全量 `pytest -q` 绿（计数入 manual-verification）② acceptance A1–A8
  退出码 0 ③ XR-01…XR-07 判词在册（缺席即 skip 纪律）④ R-09…R-19 处置完毕 + 复扫无
  未登记新红 ⑤ COMPAT 四行 / W3 回填 / 下游注记 / T-7 追认文字全部落库 ⑥ 计数门禁
  11/50/32 恒定 + `public-api-snapshot.txt` 零改动。

## 执行记录 · Phase 9–14（2026-12-16 · xray 渲染消费核对 · 实现轮）

> **T063–T079 全部完成**（✅）。TDD 纪律：T064 红测试先写（12 红 / 3 绿）⇒ T065/T066
> 实现 ⇒ 红转绿（15/15）⇒ R 批翻转（59 绿）⇒ 差分 / 验收 / demo / 全量。

| Phase | 任务 | 落点 | 结果 |
|---|---|---|---|
| 9 | T063 | `harness/verification/B22F1/manual-verification.md` §8.1 | 基线 184 项绿在册 · 口径 11/32/50 ✓ · 零新守卫文件 |
| 10 | T064 | `tests/contracts/test_graph.py::TestGraphMermaidXrayRender`（15 例） | 红先确认（12 红 / 3 绿守卫）→ 实现后 15/15 绿 |
| 10 | T065 | `src/freegraph/contracts/graph.py` 常量 + L1 helper 七件 | `_MERMAID_FRONTMATTER_LINES` / `_MERMAID_HEADER`（单一事实源）/ `_MERMAID_CLASSDEF_LINES` / `_is_markdown_wrapped` / `_fold_edge_label` / `_common_id_prefix` / `_cluster_ancestors` / `_first_node_id` / `_last_node_id` |
| 10 | T066 | 同上 · `draw_mermaid` 单流程重排 + docstring（R-17） | frontmatter → 平铺节点 → 平铺边 → 簇区（嵌套递归）→ classDef；重名预扫描 ValueError；first==last ⇒ `:::last` |
| 11 | T067 | `tests/facade/test_get_graph.py` +3 例 | 守卫①③ + 新增判词② 全绿 |
| 11 | T068 | `tests/contracts/test_graph.py::TestGraphMermaidXrayCompanion` +3 例 | metadata 簇内共存 / 特殊字符 / 不可达散点 全绿 |
| 11 | T069 | R-09…R-15 翻转（:252/:260/:261/:262/:264/:305/:349） | 拆分而不删（原断言保留为注释）· 59 绿 |
| 12 | T070 | `parity_probe.py`：R-16 豁免 + `_graph_render_projection` + `_make_xray_graph` + XR-01…07 | 7/7 判词达标（XR-05 双侧 ValueError 类型同款）· 假 SAME == 0 |
| 12 | T071 | `test_parity_probe.py::test_xray_render_parity_scenarios_meet_their_verdicts` | 29 passed · 1 skipped（D 系列恒绿复证） |
| 13 | T072 | `acceptance.py` A5–A8 | `B22F1 acceptance: PASS`（exit 0） |
| 13 | T073 | `harness/demo/visualization.py` V7 用例（+注册） | 29/29 断言 PASS |
| 13 | T074 | 全量重跑 + 复扫 | **3903 passed · 17 skipped · 0 failed**（191s）· R 批处置完毕 · 无未登记新红 · 零依赖门禁恒绿 |
| 14 | T075 | `COMPAT.md` :50/:110/:180/:275 | 四行销账与重读（拆分而不删）· gate 44 passed（R-19 白名单复证） |
| 14 | T076 | `specs/b27f1-subgraph/` spec + tasks | W3 回填「已兑现」（不重复销账） |
| 14 | T077 | `harness/features/README.md` + B25F1 提示词初稿 | B25F1 终验覆盖注记 + B34F1 SDK 候选登记（B34F1 提示词初稿尚未存在 ⇒ 以 README 注记为准 · 先例同 B7F3 X-7 段） |
| 14 | T078 | `manual-verification.md` §8.2 | 增量五段式 + SC-019…027 逐条结论 + **T-7 追认文字**（发起者 2026-12-16） |
| 14 | T079 | 本文件收口 | 追溯表补注（下）+ 快照零改动核对 ✓ + 计数终核 ✓ + 预算实测登记（下） |

**追溯表补注**：FR-030…039 / SC-019…027 / R-09…R-19 / T-7 全部落点任务已 [X]
（见上表与「FR / SC → 任务」表 · 无悬空判据）。

**行数预算实测登记**（如实 · MUST NOT 悄悄超支）：实现 `contracts/graph.py`
**+195**（估 120–200 · 含 docstring/注释 ~80）✓ 区间内 · 测试 **+693**
（`test_graph.py` +338 · `parity_probe.py` +276 · `test_get_graph.py` +65 ·
`test_parity_probe.py` +14 · 估 350–550 · **超上界 ~140**——原因：XR 结构投影
提取器 `_graph_render_projection` + 双命名空间嵌套构造器 `_make_xray_graph`
为 spec §5 对拍纪律（结构投影 · 非全文逐字）的必需工件）· 验收/demo **+160** ·
文档随义务表（COMPAT +8 · manual-verification +124 · spec/plan/tasks/contracts
为本增量前置轮工件）⇒ 实现+测试实测 **888 行**（估 470–750 的保守区间上沿之外 ·
登记在案）。

**增量 DoD 终核**：① 全量 3903 绿 ✓ ② acceptance exit 0 ✓ ③ XR 判词在册 ✓
④ R 批处置 + 复扫无未登记新红 ✓ ⑤ COMPAT/W3/下游注记/T-7 追认落库 ✓
⑥ 11/50/32 恒定 + `public-api-snapshot.txt` 零改动 ✓ ⇒ **增量完成**。
