# Tasks: B23F1 · `draw_mermaid_png()`：离线不阻断 ★

**Input**: Design documents from `/specs/b23f1-draw-mermaid-png-offline/`

**Prerequisites**: `plan.md`（必需）· `spec.md`（必需）· `research.md` · `data-model.md` ·
`contracts/png-contract.md` · `contracts/upstream-parity.md` · `quickstart.md`

**Tests**: 本 feature **明确要求测试**（spec 的 FR-004 / FR-005 / FR-017 / SC-002 / SC-003 /
SC-010 / SC-016 + plan 的测试清单）⇒ 各 user story 均包含测试任务。

**Organization**: 任务按 user story 分组；US1 = 离线返回字节（P1）· US2 = 合法 PNG / 固定示意图标
（P2）· US3 = 零出站 / 无隐藏网络（P3）。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行（不同文件、不依赖未完成任务）
- **[Story]**: `US1` / `US2` / `US3`（仅 user story 阶段）
- 每个任务都含**精确文件路径**

## Path Conventions

- 单项目：`src/freegraph/` + `tests/` + `harness/`（仓库根）

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 确认基线、上游锚点与只读基准；不写业务代码。

- [X] T001 在仓库根目录运行 `.venv/bin/python -m pytest -q tests/`，确认 `tests/` 全量基线为
  `1700 passed, 4 skipped, 0 failed`（约 113.76s）；若基线不同，先查明原因再继续。
- [X] T002 复核 `specs/b23f1-draw-mermaid-png-offline/research.md` §0.1 的上游锚点：
  `langchain-core 1.6.3`（行号取证）与 `1.7.6`（`.venv` 行为复核）；若行号漂移，
  更新 `research.md` §0.1、`contracts/upstream-parity.md` 与 `spec.md` 的 P 表锚点。
- [X] T003 [P] 确认只读基准未改：在仓库根目录运行
  `git diff --exit-code -- harness/demo/target.py pyproject.toml`；若有 diff，先恢复。

**Checkpoint**: 基线 / 上游锚点 / 只读基准均确认；可以开始 Foundational。

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: PNG 编码器骨架 + `Graph.draw_mermaid_png()`；这是 US1–US3 的共同前提。

**⚠️ CRITICAL**: 本阶段完成前，任何 user story 都不能独立通过。

- [X] T004 在 `src/freegraph/contracts/graph.py` 顶部加入标准库 `import struct` 与
  `import zlib`，并新增私有常量/助手：`_PNG_SIGNATURE` · `_PLACEHOLDER_WIDTH = 64` ·
  `_PLACEHOLDER_HEIGHT = 64` · `_PNG_COLOR_TYPE = 2` · `_PNG_BIT_DEPTH = 8` ·
  `_png_chunk(type: bytes, data: bytes) -> bytes`（长度 + type + data + CRC）·
  `_encode_placeholder_png(rows: bytes) -> bytes`（`IHDR` / `IDAT` / `IEND`）·
  `_placeholder_rgb_rows() -> bytes`（初始为 64×64 纯色背景；US2 再升级为固定示意图标）。
- [X] T005 在 `src/freegraph/contracts/graph.py` 的 `Graph` 类中追加
  `def draw_mermaid_png(self) -> bytes`：先调用一次 `self.draw_mermaid()`（返回值在 v1 丢弃），
  再返回 `_encode_placeholder_png(_placeholder_rgb_rows())`；**不写** catch-all、
  **不读**环境变量、**不写**文件、**不发起**网络请求。
- [X] T006 [P] 新建 `tests/contracts/test_graph_png.py`，先写共享判据助手（模块私有）：
  `_parse_chunks(data)`（长度 / type / data / CRC）· `_decompress_idat(data)` ·
  `_assert_signature(data)`；文件首行加既有署名头，模块 docstring 为首个语句。

**Checkpoint**: 方法可调用且返回字节；共享 PNG 解析助手就绪。

---

## Phase 3: User Story 1 - 断网环境也能拿到 PNG 字节 (Priority: P1) 🎯 MVP

**Goal**: 离线调用 `get_graph(xray=True).draw_mermaid_png()` 成功返回非空 `bytes`，
不抛阻断性异常；socket 夹具下「框架出站 = 0」。

**Independent Test**: 编译一张含静态边 / 条件边的图，在 socket 守卫下调用
`draw_mermaid_png()`，断言 `type(data) is bytes`、`len(data) > 0`、`guard.calls == 0`；
全程不调用 `invoke()` / `stream()`。

### Tests for User Story 1

- [X] T007 [US1] 在 `tests/contracts/test_graph_png.py` 追加：
  `test_returns_bytes_for_compiled_graph`（`get_graph().draw_mermaid_png()`）·
  `test_empty_graph_returns_bytes`（`Graph()`）·
  `test_degenerate_graph_returns_bytes`（仅 `__start__` / `__end__`）·
  `test_return_type_is_exactly_bytes` · `test_length_is_positive` ·
  `test_extra_arguments_raise_typeerror`（v1 零参数）。
- [X] T008 [P] [US1] 扩展 `tests/runtime/test_graph_offline.py`：在现有 socket 守卫用例中
  追加 `draw_mermaid_png()` 调用，断言 `guard.calls == 0`；新增
  `test_draw_mermaid_png_ignores_proxy_environment`：设置 `HTTP_PROXY` / `HTTPS_PROXY`
  后调用仍成功，且框架不读环境变量。
- [X] T009 [P] [US1] 扩展 `tests/facade/test_get_graph.py`：
  `test_graph_has_draw_mermaid_png` · `test_draw_mermaid_png_returns_bytes_before_invoke` ·
  `test_draw_mermaid_png_available_on_xray_true_and_false`；
  所有调用都在 `invoke()` / `stream()` **之前**完成，并断言节点函数调用次数 == 0。

### Implementation for User Story 1

- [X] T010 [US1] 若 T007–T009 暴露兼容性问题，只在 `src/freegraph/contracts/graph.py`
  修正 `draw_mermaid_png` / 编码器；**MUST NOT** 改 `_stategraph.py` / `graph.py` /
  `contracts/__init__.py`。
- [X] T011 [US1] 运行
  `.venv/bin/python -m pytest -q tests/contracts/test_graph_png.py tests/runtime/test_graph_offline.py tests/facade/test_get_graph.py`，
  记录实际输出（passed / skipped / failed）；失败则先修 US1，不进入 US2。

**Checkpoint**: US1 独立通过 —— 离线返回 `bytes`、`guard.calls == 0`、任何运行之前可用。

---

## Phase 4: User Story 2 - 返回的字节能直接被展示 (Priority: P2)

**Goal**: 返回字节是**结构合法的 PNG**；画面为**固定示意图标**（64×64 · 3 个方框 + 2 条连线 ·
≥3 色 · 非单色）；同图 / 异图逐字节相同；IPython 可用时 `Image(data)` 不抛。

**Independent Test**: 用独立于 IPython / PIL 的 PNG 解析器逐块校验签名 / `IHDR` / CRC /
`IDAT` 解压 / `IEND` / 无尾随；解码像素断言 64×64、≥3 色；两次调用（含不同图）字节相等。

### Tests for User Story 2

- [X] T012 [US2] 在 `tests/contracts/test_graph_png.py` 追加强结构判据：
  `test_signature_and_first_chunk_is_ihdr`（长度 13）·
  `test_ihdr_is_64x64_rgb8`（宽 / 高 / 位深 / 颜色类型 / 压缩 / 过滤 / 交织）·
  `test_all_chunk_crcs_are_valid` ·
  `test_idat_decompresses_to_expected_scanlines`（长度 12,352；每行 filter 0）·
  `test_iend_is_last_and_no_trailing_bytes` ·
  `test_chunk_sequence_is_exactly_ihdr_idat_iend`（无附属块）。
- [X] T013 [US2] 在 `tests/contracts/test_graph_png.py` 追加：
  `test_palette_has_at_least_three_colors`（v1 参考调色板为 `BACKGROUND` / `BOX_FILL` / `INK`）·
  `test_image_is_not_monochrome` · `test_two_calls_are_byte_identical` ·
  `test_different_graphs_are_byte_identical` ·
  `test_special_character_node_names_return_png`（引号 / 换行 / 非 ASCII / emoji）·
  `test_graph_with_conditional_and_declared_edges_returns_png` ·
  `test_graph_with_join_edge_returns_png`。
- [X] T014 [US2] 在 `tests/contracts/test_graph_png.py` 追加唯一图源判据：
  monkeypatch `Graph.draw_mermaid` 统计调用次数并返回特殊文本；
  断言次数 ≥ 1、PNG 字节不变、`draw_mermaid()` 输出在调用前后**逐字相同**。
- [X] T015 [US2] 在 `tests/contracts/test_graph_png.py` 追加 IPython 可选冒烟：
  `pytest.importorskip("IPython")` → `from IPython.display import Image` →
  `Image(data)` 不抛；若 IPython 缺席则 skip（**不判失败**）。

### Implementation for User Story 2

- [X] T016 [US2] 把 `src/freegraph/contracts/graph.py` 的 `_placeholder_rgb_rows()` 从纯色背景
  升级为**固定示意图标**：64×64 RGB8；调色板
  `BACKGROUND=(245,245,245)` / `BOX_FILL=(217,232,255)` / `INK=(51,102,153)`；
  3 个 1px 边框方框 `(8,24)-(19,39)` / `(26,24)-(37,39)` / `(44,24)-(55,39)`；
  2 条 1px 连线 `y=32` · `x=20..25` 与 `x=38..43`；**不读** `self.nodes` / `self.edges`。
- [X] T017 [US2] 确认 `_encode_placeholder_png()` 仍只产出 `IHDR` / `IDAT` / `IEND`
  （无 `tEXt` / `gAMA` / `sRGB`），`zlib.compress(raw, 9)`，每块 CRC 自洽；
  不改 `Graph` 字段 / 构造 / 不可哈希 / `__all__`。
- [X] T018 [US2] 运行
  `.venv/bin/python -m pytest -q tests/contracts/test_graph_png.py`；
  记录实际输出（含 IPython skip 原因）；失败则先修 US2。
- [X] T019 [US2] 运行 `.venv/bin/python harness/demo/visualization.py`，断言退出码 0，
  且 V4 / V6 的 PNG 判据**真跑并通过**；记录实际输出；**MUST NOT** 修改该脚本。
- [X] T020 [US2] 按 `specs/b23f1-draw-mermaid-png-offline/quickstart.md` §1 / §2 / §4
  手工跑最小验收、结构判据与像素颜色检查；记录实际字节数 / ≥3 色结果
  （**不**断言固定字节长度；zlib 版本可能不同）。

**Checkpoint**: US2 独立通过 —— 合法 PNG、固定示意图标、确定性、IPython 可选冒烟。

---

## Phase 5: User Story 3 - 离线场景没有隐藏的兜底网络请求 (Priority: P3)

**Goal**: `src/freegraph/**` 静态扫描零网络客户端调用；socket 夹具「框架出站 = 0」；
不读环境变量；`stream()` 与 PNG 互不影响；G26 / G27 / G28 通过；**无需**新增断网排除项。

**Independent Test**: AST / 文本扫描 `src/freegraph/contracts/graph.py` 与
`_stategraph.py`；socket 守卫调用 PNG；设置代理环境变量后仍成功；G26 / G27 退出码 0；
G28 断网任务全量通过。

### Tests for User Story 3

- [X] T021 [P] [US3] 扩展 `tests/runtime/test_graph_offline.py` 的静态扫描：
  禁止 import `socket` / `http` / `urllib` / `requests` / `httpx` / `aiohttp` / `subprocess`；
  断言 `mermaid.ink` 不出现；断言 `os.environ` / `os.getenv` 不出现；扫描
  `src/freegraph/contracts/graph.py` 与 `src/freegraph/_stategraph.py`。另加一个**子进程**
  用例：导入 `freegraph` 后调用 `draw_mermaid_png()`，断言 `sys.modules` 中无
  `langchain` / `langchain_core` / `langgraph` / `langsmith`（SC-010）。
- [X] T022 [P] [US3] 新建 `tests/runtime/test_graph_png_offline.py`：
  `test_stream_does_not_call_draw_mermaid_png`（monkeypatch `Graph.draw_mermaid_png` 为
  计数/抛错，跑 `stream()` 后计数 == 0）·
  `test_png_is_stable_before_and_after_stream` ·
  `test_png_calls_during_stream_are_safe`（一个线程跑 `stream()`，另一线程并发调用 PNG）·
  `test_concurrent_png_calls_are_deterministic`（≥ 2 线程）·
  `test_png_call_creates_no_files`（在 `tmp_path` 下运行，目录仍为空）。
- [X] T023 [US3] 在 `tests/runtime/test_graph_png_offline.py` 追加
  `test_offline_exclusions_have_no_b23f1_entries`：读
  `tests/gates/data/offline_exclusions.txt`，断言无 `b23f1` / `B23F1` / `png` 相关条目
  （新用例不建立真实连接，MUST NOT 加入排除清单）。
- [X] T024 [P] [US3] 扩展 `tests/differential/parity_probe.py`：新增
  `_run_png_scenarios()` 覆盖 D-01…D-10；D-04 用 monkeypatch 把 `requests.get` 替换为
  抛 `ConnectionError`（不实际联网），断言上游 `ValueError` 且 freegraph 成功；
  网络依赖的上游分支 `pytest.skip`。同步在 `tests/differential/test_parity_probe.py`
  新增 `test_png_parity_scenarios_meet_their_verdicts`。

### Implementation for User Story 3

- [X] T025 [US3] 运行
  `.venv/bin/python -m pytest -q tests/runtime/test_graph_offline.py tests/runtime/test_graph_png_offline.py tests/differential/test_parity_probe.py -k "png or offline"`；
  记录实际输出；失败则先修 US3。
- [X] T026 [US3] 运行
  `.venv/bin/python harness/scripts/gates/gate_G26_network_static.py`；
  断言退出码 0；记录输出。
- [X] T027 [US3] 在支持非特权网络命名空间的环境运行
  `unshare --net --map-root-user .venv/bin/python -m pytest -q tests/runtime/test_graph_offline.py tests/runtime/test_graph_png_offline.py tests/contracts/test_graph_png.py`；
  若本机不支持，记录「交由 CI G28」并确保测试不联网。

**Checkpoint**: US3 独立通过 —— 静态扫描 0、socket 出站 0、G26 / G27 通过、断网任务可执行。

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: 文档 / 门禁白名单 / 一键验收 / 人工记录 / 全量回归。

- [X] T028 更新 `README.md` 的 `Graph` 矩阵行：补「B23F1 起提供 `draw_mermaid_png()`（v1 占位 PNG，
  零出站）」；等价程度仍「部分等价」；追加「B23F1 公开面增量 == 0 行」注记。
- [X] T029 更新 `tests/facade/test_facade_gates.py`：新增
  `MATRIX_ROWS_UPDATABLE_BY_B23F1 = frozenset({"Graph"})`，并纳入 G19 的 `changed` 过滤；
  **只放行 `Graph` 行**，等价程度不得变差。
- [X] T030 [P] 更新 `tests/runtime/test_conditional_edge_surface.py` 的模块 docstring：
  把「`draw_mermaid_png()` 尚未存在」改为「B23F1 已交付」；**不改任何断言**。
- [X] T031 [P] 更新 `harness/demo/README.md`：把 `draw_mermaid_png` 的未交付描述改为
  「B23F1 已交付」；**不越界**改其他 feature 的状态。
- [X] T032 新建 `harness/verification/B23F1/acceptance.py`：一键验收 A1–A4：
  构建含静态边 / 条件边的图；`get_graph(xray=True).draw_mermaid_png()`；socket 守卫；
  自行解析 PNG（签名 / `IHDR` / CRC / `IDAT` / `IEND` / 64×64 / ≥3 色 / 确定性）；
  检查方法存在 / 返回 `bytes` / 依赖闭包无 LangChain 家族；退出码 0/1/2。
- [X] T033 新建 `tests/runtime/test_graph_png_acceptance.py`：以子进程运行
  `harness/verification/B23F1/acceptance.py`，断言退出码 0 且 stdout 含
  `B23F1 acceptance: PASS`。
- [X] T034 复跑 `harness/verification/B23F1/acceptance.py` 与
  `harness/demo/visualization.py`；记录退出码与实际输出（A1–A4 / V4 / V6）。
- [X] T035 新建 `harness/verification/B23F1/manual-verification.md`（五段式）：
  环境、步骤与实际输出、差分 / 一键验收、结论 A1–A4、遗留问题；写入
  T-1 授权来源（B22F1 契约 §8 + 本 feature 提示词）、`target.py` diff 为空、
  **G26 / G27 / G28** 证据、`sys.modules` 的 SC-010 证据、`visualization.py` 输出；
  **不得**留 `_待填_`。
- [X] T036 新建 `tests/runtime/test_graph_png_manual_record_guard.py`：断言
  `harness/verification/B23F1/manual-verification.md` 存在、五段式标题齐备、
  含 `B23F1 acceptance: PASS`、无 `_待填_`。
- [X] T037 验证公开面零变化：`freegraph.graph.__all__` == 8 ·
  `freegraph.contracts.__all__` == 22 · `freegraph.runtime.__all__` == 23 ·
  `vars(compiled)` 仍 11 键；`tests/facade/test_api_snapshot.py` 的入库快照未改；
  `pyproject.toml` 与 `harness/demo/target.py` diff 为空。
- [X] T038 运行 `.venv/bin/python -m pytest -q tests/` 全量；记录新的 passed / skipped / failed
  （预期 1700 + 本 feature 新增用例，0 failed）；逐条核对 plan 的 R-01…R-11。
- [X] T039 **复跑并扩展门禁**：运行
  `harness/scripts/gates/gate_G21_dependencies.py` ·
  `harness/scripts/gates/gate_G23_licenses.py` ·
  `harness/scripts/gates/gate_G26_network_static.py` ·
  `harness/scripts/gates/gate_G27_zero_egress.py` ·
  `harness/scripts/gates/gate_G29_contract_carrier.py` ·
  `harness/scripts/gates/gate_G30_attribution.py`；Linux 环境另跑
  `gate_G22_isolated_env.py` / `gate_G28_offline_equiv.py`（不支持则记录交由 CI）。
  记录全部退出码。
- [X] T040 按 `specs/b23f1-draw-mermaid-png-offline/quickstart.md` §1–§7 完整跑一遍，
  记录实际输出；若与文档不符，先修实现 / 测试 / 文档，**不得**只改文档掩盖失败。
- [X] T041 复核 spec 的 FR-001…FR-020 / SC-001…SC-016 与本 tasks / 测试的映射；
  确认 A1–A4 均有可判定任务；若发现缺口，追加任务并落测试，**不得**放宽判据。

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**：无依赖。
- **Phase 2 Foundational**：依赖 Phase 1；**阻塞**全部 user story。
- **Phase 3 US1**：依赖 Phase 2；US1 是 MVP。
- **Phase 4 US2**：依赖 Phase 2 + US1（同一 `tests/contracts/test_graph_png.py` 顺序编辑；
  US2 的图标升级依赖 T004/T005）。
- **Phase 5 US3**：依赖 Phase 2 + US1/US2（PNG 必须已合法）。
- **Phase 6 Polish**：依赖 US1 + US2 + US3；文档 / 验收 / 人工记录 / 全量回归。

### User Story Dependencies

- **US1 (P1)**：Phase 2 完成后即可开始；不依赖 US2 / US3。
- **US2 (P2)**：Phase 2 + US1 完成后开始；与 US3 可部分并行（不同测试文件）。
- **US3 (P3)**：Phase 2 + US1/US2 完成后开始；差分类可与 US2 的解码测试并行。
- **Polish**：必须在所有 story 完成后开始。

### Within Each User Story

- 测试任务先写，再实现；测试 MUST 先红后绿（本 feature 的测试是交付物）。
- `src/freegraph/contracts/graph.py` 的编辑必须**串行**（T004 → T005 → T016 → T017）。
- 同一测试文件的编辑必须**串行**：
  `tests/contracts/test_graph_png.py`（T006 → T007 → T012 → T013 → T014 → T015）；
  `tests/runtime/test_graph_png_offline.py`（T022 → T023）。
- 不同文件的测试任务可并行（标 `[P]`）。

### Parallel Opportunities

- Phase 1：T003 可与其他 Setup 并行。
- Phase 2：T006 与 T004/T005 可在不同文件并行（但 T006 的判据依赖契约，建议 T005 后）。
- US1：T008 / T009 两个不同测试文件可并行；T007 与 T006 同文件 ⇒ **不标 `[P]`**，
  在 T006 之后串行。
- US2：T012 / T013 / T014 / T015 都在同一文件 ⇒ **不可并行**；T016/T017 串行。
- US3：T021（`test_graph_offline.py`）与 T022（`test_graph_png_offline.py`）可并行；
  T022 → T023 同文件串行；T024（差分两文件）可并行。
- Polish：T028/T029（README/G19）串行；T030/T031 可并行；T032/T033/T036 串行
  （验收脚本 → 守卫测试 → 人工记录）；T037/T038/T039 可顺序执行。

---

## Parallel Example: User Story 1

```text
# T007 与 T006 同文件，必须在 T006 之后串行执行；
# T008 / T009 是不同文件，可与 T007 并行：
Task: "T007 [US1] tests/contracts/test_graph_png.py 的离线字节 / TypeError 用例"
Task: "T008 [P] [US1] tests/runtime/test_graph_offline.py 的 PNG socket 守卫 / 环境变量用例"
Task: "T009 [P] [US1] tests/facade/test_get_graph.py 的运行前可用 / xray 用例"
```

## Parallel Example: User Story 3

```text
Task: "T021 [P] [US3] tests/runtime/test_graph_offline.py 静态扫描 / sys.modules 用例"
Task: "T022 [P] [US3] tests/runtime/test_graph_png_offline.py 新建（stream / 并发 / 无文件）"
Task: "T024 [P] [US3] tests/differential/parity_probe.py + test_parity_probe.py 的 PNG 差分"
# T023 与 T022 同文件 ⇒ 在 T022 之后串行，不标 [P]
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. 完成 Phase 1 Setup。
2. 完成 Phase 2 Foundational（PNG 编码器骨架 + 方法）。
3. 完成 Phase 3 US1（离线返回 `bytes`，socket 出站 0）。
4. **STOP and VALIDATE**：跑 US1 的 Independent Test；此时 PNG 可以是纯色占位，
   但必须是合法 PNG（能过 V4/V6 的最小结构）。
5. 若只为 MVP，可暂时不进入 US2/US3；但本 feature 的 A2/A4 要求合法 PNG 与零出站，
   ⇒ 正式交付必须完成 US2 + US3。

### Incremental Delivery

1. Setup + Foundational → 方法可调用。
2. US1 → 离线返回字节（MVP）。
3. US2 → 合法 PNG + 固定示意图标 + 确定性。
4. US3 → 零出站 / G26 / G27 / G28 / 差分。
5. Polish → README / 验收 / 人工记录 / 全量回归。

### Parallel Team Strategy

- 单人：按 T001 → T041 顺序执行；同一文件串行。
- 双人：Foundational 后，A 做 US2 的 `contracts/test_graph_png.py` 与图标；
  B 做 US1 的 offline / facade 测试，随后做 US3 的差分；Polish 合并。
- **MUST NOT** 两人同时编辑 `src/freegraph/contracts/graph.py` 或
  `tests/contracts/test_graph_png.py`。

---

## Notes

- `[P]` = 不同文件、无未完成依赖；同一文件的任务**不得**标 `[P]`。
- 每个 user story 的 Checkpoint 必须独立通过后才进入下一个。
- 测试是本 feature 的交付物；MUST NOT 用 `pytest.skip` 绕过离线 / 结构判据
  （IPython 冒烟除外）。
- **零出站证据必须包含 observe-only 的 G27 归因**；MUST NOT 用「阻断式 socket 夹具」
  替代 G27。
- 不修改 `harness/demo/target.py`；不新增 `pyproject.toml` 依赖 / extras；
  不新增公开顶层符号。
- 新文件首行必须是仓库既有署名头，模块 docstring 为首个语句（G30）。
- 全量回归命令：`.venv/bin/python -m pytest -q tests/`；门禁：G21 / G22 / G23 / G26 /
  G27 / G28 / G29 / G30。

## Phase 7: Convergence（2026-11-26 · 上游对齐批次 P4 · 跨 feature 的 `Edge` 字段名引用）

> **触发**：本 feature 的 `data-model.md` §1.2 以**跨 feature 的方式**引用了
> B2F1 的 `Edge` 第四字段名（`Edge.condition=None` 的既有语义）⇒ 该字段在
> **2026-11-26 · 上游对齐 P4** 中**改名**为上游同名的 **`data`** ⇒ 本 feature 的
> 该行引用**逐字失效**（PNG 路径本身**零改动** —— 字段语义与 PNG 行为**不变**）。
> ⇒ 本阶段 = **回溯修订**本 feature 的 spec 侧文档（**代码侧零改动**）。

- [X] T042 回溯修订 `data-model.md` §1.2（`:29`）里「`Edge.condition=None` 的既有语义」
  ⇒ 「`Edge.data=None` 的既有语义」，并补一句**指向**（B2F1 阶段 9 · T060 / T061 的回溯修订）；
  ⚠️ **PNG 路径的零改动口径**（`:29-30`）**逐字保留**（字段名改动**不触及** PNG 行为）
  · per FR-002（零出站 / 零改动）/ 宪法原则 XI（contradicts）
- [X] T043 把本阶段两个任务**勾选**为已完成 + 追加**执行记录**（2026-11-26 · 上游对齐 P4）
  ⚠️ 本文件**无**「追溯矩阵」表 ⇒ 该子项**不适用**（MUST NOT 为凑齐子项而新造表）
  · per SC-004（可判定验收判据）（partial）

---

## 执行记录 · Phase 7（2026-11-26 · 上游对齐批次 P4）

> **2 个任务全部完成**（T042–T043，均已勾选 `[X]`）。
> **触发**：本 feature 的 `data-model.md` §1.2 **跨 feature** 引用了 B2F1 的 `Edge`
> 第四字段名（`Edge.condition=None` 的既有语义）⇒ 该字段在 **2026-11-26 · 上游对齐 P4**
> 中**改名**为上游同槽位同名的 `data` ⇒ 本 feature 的该行引用**逐字失效**。
> ⇒ **PNG 路径本身零改动**（字段语义与 PNG 行为**一字未变**）。

| # | 落点 | 处置 |
|---|---|---|
| 1 | `data-model.md` §1.2 | `Edge.condition=None` ⇒ `Edge.data=None`；补一行**指向**（B2F1 阶段 9 · T060 / T061）；「**零改动**」口径**逐字保留** |
| 2 | 本文件 | T043 的「追溯矩阵」子项**不适用**（本文件无该表 ⇒ MUST NOT 新造表）；两个任务勾选 + 本执行记录 |

---

# 2026-12-17 增量：真实渲染（B33F1 内核接线 · 占位退役 · 串行步 26）

> **权威** = spec.md 增量节（裁定 11/12/13 · FR-021…FR-030 · SC-017…SC-022 ·
> T-2/T-3 · §7 回溯义务表 · §8 扫描清单 9 红点）+ plan.md 增量节（D-13…D-18 ·
> 技术路线表 · 「后续」8 批）。**编号续接 T043**（拆分而不删 · Phase 1–7 全文保留）。
>
> **⚠️ 增量无独立 MVP 切分**：接线落地即令 9 处占位断言变红 ⇒ **红点翻转 MUST 与接线
> 同批合入**（中间态全红不可交付）；可交付粒度 = Phase 8（门禁批 · 可独立合入且全绿）
> → Phase 9（主体 + 红点翻转 · 原子批）→ Phase 10（销账文档批）。
>
> **基线**（2026-12-17 实测 · E-21）：`pytest tests/` = 3903 passed / 17 skipped / 0 failed。

## Phase 8: 增量 Foundational（T-3 门禁批 + T-2 契约批 · 阻塞后续）

**Goal**: 先让 G2 / G25 门禁认识 `png-wiring-L1-L3` 具名例外（否则 T052 接线即红），
并把 T-2 契约修订落文。**Independent Test**: T047 门禁实跑全绿 + quickstart §5.3 第 2/3 条命令退出码 0。

- [X] T044 `tests/contracts/test_architecture.py`：新增 `PNG_WIRING_EXCEPTED` 常量
  （镜像 `OTLP_EXCEPTED_FILES` :121 形态 · 内容 = 仅 `graph.py` 文件 + 仅
  `freegraph.rendering` 目标；⚠️ 2026-12-17 analyze 轮补注：豁免键 MUST 用
  **仓库相对全路径** `src/freegraph/contracts/graph.py`（MUST NOT 仅 basename——
  防 `tests/contracts/` 下未来同名文件被误豁免））；`scan_internal_imports` /
  `_check_internal_target` 增**双精确分支**（文件路径 + import 目标同时命中才豁免；
  contracts 层其余任何内部 import 仍红）；追加门禁自检用例（喂临时违规目录：另一
  contracts 文件顶层 `from freegraph.rendering import ...` MUST 仍红 ⇒ 证明豁免
  不泛化）。per 裁定 13 / plan D-13 / R-13。
- [X] T045 [P] `harness/scripts/gates/gate_G25_import_graph.py`：`allow()` 增
  `png-wiring-L1-L3` 分支（镜像 `trace-wiring-L3-L5` :52-58 形态：仅当
  `source.exception == "png-wiring-L1-L3"` 且目标模块 == `freegraph.rendering` 放行；
  其它反向 import 一律仍按既有真值表判违规）。
- [X] T046 `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md`：§1 条目表
  `src/freegraph/contracts/` 行例外列追加 `png-wiring-L1-L3`；§2 例外说明区增行
  （镜像 trace-wiring 行 · 写明「仅 `contracts/graph.py::draw_mermaid_png` 惰性接线
  → `freegraph.rendering` 单一目标；**不是** L1 → L2/L4/L5 通行证」）。
- [X] T047 门禁实跑验证：`.venv/bin/python -m pytest tests/contracts/test_architecture.py -q`
  + `G25 --root . --registry specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md`
  退出码 0；记录输出。
- [X] T048 `specs/b33f1-local-graph-renderer/contracts/renderer-contract.md`：新增
  **§5 增量修订节**（T-2 · 簇盒语义：归属 = L1 `_cluster_ancestors` 前缀链 · 末段重名
  `ValueError` 同 `draw_mermaid` 判词 · 簇盒几何 = 成员并集 + padding + 标签行 ·
  嵌套外→内 painter 序 · SVG `data-cluster-id` · 原 §5 条款保留 + 注记）+ §10 追加
  「B23F1 接线已兑现（2026-12-17 增量）」注记 + §11「不做子图展开/折叠」追加边界注记
  （**簇盒 ≠ 展开/折叠**）。**拆分而不删**。

**Checkpoint**: 门禁批独立合入后全量仍绿（例外未启用前零行为变化）；T-2 契约文就位。

## Phase 9: User Story 2 增量 - 真实渲染主体与簇框 (Priority: P1) 🎯 MVP

**Goal**: `draw_mermaid_png()` 经 `render_png(self)` 返回**反映真实拓扑**的 PNG
（全节点 / 全边含条件边 / 名称 / metadata / xray 簇盒 · 确定性双面 · 零出站保持），
占位判据 9 红点同批翻转（FR-021…FR-030 · SC-017…SC-022）。
**Independent Test**: quickstart §5.1 / §5.2 冒烟命令原样通过（真实渲染 + 内容相关 +
`data-cluster-id` 簇标识）+ `pytest tests/` 全绿。

### 实现（内核 → 接线 · 顺序即依赖）

- [X] T049 [US2] `src/freegraph/rendering/_layout.py`：⓪ **先采集改前基线**（3 张
  代表性**无簇图**的 `render_png` / `render_svg` 字节 → 存为测试夹具 · T053 回归锚
  的对照组 · MUST 在任何渲染代码改动之前完成 · 2026-12-17 analyze 轮补）；
  ① :11 既有 import 行追加
  `_cluster_ancestors`（L3→L1 合法 · `_metadata_entries` 同款先例）；② `_validate`
  增补**簇末段重名预扫描**（文案与 `draw_mermaid` `contracts/graph.py:408-416` 同判词
  `ValueError: Duplicate subgraph cluster name ...`）；③ 新增私有 `ClusterBox`
  dataclass（`prefix` / `label` / `box` / `members` / `parent` · data-model §8.1 字段
  逐字）+ `_cluster_groups(nodes)`（首现序 · 嵌套树 · members = nodes 相对序）；
  ④ `build_layout` 扩展：层内排序键 = `(簇首现序 or -1, input_index, id)` →
  簇盒 = 成员盒并集 + `cluster_padding`（**模块级私有常量** · MUST NOT 新增
  `RenderOptions` 字段 · SC-020 · analyze 轮补注）+ 顶部标签行（末段文本 · 图集渲染 ·
  fallback 兜底）→ 嵌套外盒先算 → 画布 = 节点 ∪ 簇盒 ∪ 边路径 ∪ 标签 并集 + margin
  （**边路由不变** · FR-023 analyze 轮订正）；
  ⑤ `Layout` 增 `clusters: tuple[ClusterBox, ...]`（**内部字段 · 非公开符号**；
  无 `:` 前缀图 ⇒ `()`）；⑥ 簇样式 = **模块级私有常量**。
  **回归锚**：无 `:` 前缀图输出与基线（⓪）**逐字节相同**。per D-14 / D-15 / FR-023。
- [X] T050 [P] [US2] `src/freegraph/rendering/_svg.py`：`clusters` 组插在 `edges` 组**之前**
  （绘制序 background → clusters(外→内) → edges → nodes）；每簇
  `<g data-cluster-id="<原始前缀>">`（§6.4 XML 转义）+ `<rect>` + 标签 `<text>`；
  无簇图 ⇒ 无 clusters 组（输出逐字节不变）。per D-16。
- [X] T051 [P] [US2] `src/freegraph/rendering/_png.py`：簇盒矩形填充（同 painter 序：
  背景 → 簇盒 → 边 → 节点）；MUST 消费同一 `Layout`（MUST NOT 独立布局 / 独立画布
  尺寸逻辑）；RGB8 / filter 0 / `zlib.compress(...,9)` / 块序 IHDR-IDAT-IEND 不变。
  per renderer-contract §7。
- [X] T052 [US2] `src/freegraph/contracts/graph.py`：① `draw_mermaid_png` 方法体 =
  **方法内惰性** `from freegraph.rendering import render_png` + `return render_png(self)`
  （默认 `RenderOptions()`；**MUST NOT** `importlib` 绕行；签名 / 挂载点 / 返回类别
  零变化）；② 方法 docstring 更新（真实渲染 + 裁定 11/12/13 + T-2/T-3 注记）；
  ③ 模块 docstring :13「本模块**零** freegraph 内部 import」追加例外注记
  （R-12：唯一例外 = 本方法惰性接线 · T-3）；④ 死代码退役注记（D-17）：
  `_encode_placeholder_png` / `_placeholder_rgb_rows`（及仅被其引用的私有助手）
  docstring 加「历史（M2 占位版）· 2026-12-17 起退役 · 现行 = `render_png` 接线」
  ——**MUST NOT 物理删除**。per FR-021 / FR-024 / FR-030。
- [X] T053 [P] [US2] 内核簇盒新单测 `tests/rendering/test_b33f1_cluster.py`（**新建** ·
  署名头 + docstring 首语句 · G30）：前缀链派生（`a:b:c` 嵌套）· 首现序确定性 ·
  末段重名 `ValueError` · 空图 32×32 · 同图同字节 / 不同图不同字节 · **无 `:` 前缀图
  逐字节回归锚**（对照组 = T049⓪ 采集的改前基线夹具）· CJK 簇标签 fallback ·
  **用户 id 自带 `:`（非 xray 派生）同样成簇**（同构口径 · FR-023 analyze 轮订正）·
  SC-022 G1 惰性（子进程：`import freegraph.contracts` 后 `freegraph.rendering`
  不在 `sys.modules`）。
- [X] T054 [P] [US2] `tests/contracts/test_graph_png.py` 红点 ①–⑥ 翻转（spec §8 处置方向
  逐条）：①`test_ihdr_is_64x64_rgb8` → 合法 RGB8 + 尺寸 = 布局输出（空图 32×32 另立
  用例）；②`test_idat_decompresses_to_expected_scanlines` → 扫描行长按 IHDR 宽高
  计算（废 12,352 常量）；③`test_palette_has_at_least_three_colors` → 废占位三色
  断言（真实图多色另立）；④`test_image_is_not_monochrome` → 非空图非单色（空图
  单色白 = 内核判据）；⑤`test_different_graphs_are_byte_identical` → **翻转**为
  不同字节（FR-025）；⑥`test_png_calls_draw_mermaid_once_and_ignores_text` →
  **翻转** `calls == 0`（图源同构 · D-13 静态断言配套）。恒绿判据（结构 / CRC /
  IEND / bytes / 零参 TypeError / 特殊字符 / 条件边 / join）**逐字保留**。
- [X] T055 [P] [US2] `tests/facade/test_get_graph.py`：`test_png_placeholder_is_content_independent`
  （红点 ⑦ · T067③ 守卫）**翻转**为内容相关判词（docstring 注记 E-24 历史）；
  追加簇框门面对照：编译嵌套子图 → `get_graph(xray=True)` 图形含簇标识（SVG
  `data-cluster-id` 经 `render_svg` 判定）且 `draw_mermaid_png()` 成功；
  `xray=False` ⇒ 无簇 + 与增量前逐字节相同（回归锚）。
- [X] T056 [US2] `src/freegraph/rendering/__init__.py` 若需注记「B23F1 已接线」仅改 docstring
  （公开面 `RenderOptions` / `render_png` / `render_svg` 三符号**零变化**）；随后运行
  `.venv/bin/python -m pytest tests/rendering/ -q` 记录输出（B33F1 既有 10 文件 +
  新 cluster 文件全绿）。
- [X] T057 [US2] `tests/differential/parity_probe.py`：红点 ⑧ —— `png D-07` 翻转为
  D-07′（同图同字节 STRICTER 保持）；新增 `png D-11`（内容相关 · freegraph-only ·
  MUST NOT 断言上游相等）/ `png D-12`（簇分组 · 结构投影 · 上游对照受
  `FREEGRAPH_ALLOW_UPSTREAM_PNG` 闸门 + 缺席即 skip · D-18）/ `png D-13`（图源同构：
  `_layout.py` 源内无 `draw_mermaid` 调用静态断言 + 同一 `Graph` 的 PNG 与
  `draw_mermaid()` 节点/边集合一致）；`tests/differential/test_parity_probe.py`
  判词入口同批更新。
- [X] T058 [US2] `harness/verification/B23F1/acceptance.py`：红点 ⑨ —— `_png_failures`
  的 `WIDTH/HEIGHT=64` 判据翻转为内核语义（空图 32×32 · 非空图 = 布局输出）+
  内容相关判据（两图字节相异）；A1–A4 原判据不动；实跑
  `.venv/bin/python harness/verification/B23F1/acceptance.py` 退出码 0 并记录。

**Checkpoint（= 本增量 MVP）**: quickstart §5.1/§5.2/§5.3 全部通过 +
`pytest tests/` 全绿（红点 9 处处置完毕 · 无未登记变红 · SC-021）。

## Phase 10: 增量 Polish（销账 · 承接 · 收尾）

- [X] T059 [P] `COMPAT.md` 五行销账 / 重读：:51「真实渲染已交付」· :111 步 26 状态 ·
  :180 `Graph` 机读行注记（占位口径 → 真实渲染 · `MATRIX_ROWS_UPDATABLE_BY_B23F1`
  白名单已放行 · **等价程度不得变差**）· :239 #13 行 · :275 F 域行；机读段 **57 行**
  恒定（`harness/verification/B24F1/acceptance.py:116` 判据复核）。
- [X] T060 [P] B22F1 承接注记回填四件（**不重复销账**）：`harness/features/README.md`
  :170 段 →「已兑现」；`harness/features/B23F1_draw_mermaid_png离线不阻断.md`
  「下游承接（B22F1 增量）」节 →「已兑现」；B22F1 spec 增量节 §12 下一棒注记；
  B22F1 E-24 注记（占位内容无关 → 内容相关 · 指向本增量）。
- [X] T061 [P] 下游承接注记：B25F1 提示词初稿（终验覆盖真实 PNG · 其 spec P-04 旧
  口径「占位 PNG / 归 v2」届时重读）；B34F1 提示词初稿（SVG `data-*` 复用纪律 +
  **`data-cluster-id` 消费口径** · 簇框已由本增量交付 ⇒ 无遗留 owner）；B30F1
  注记（`draw_mermaid_png` 同步静态面 · **零 async 镜像义务** · E-20 证据）。
- [X] T062 [P] `harness/demo/visualization.py`：增「内容相关 + 簇框」目检项
  （`looks_like_png` 恒绿判据不动 · **`target.py` 只读一字不动**）；
  `harness/verification/B23F1/manual-verification.md` 追加增量节（五段式：环境 /
  步骤 / 实测输出（字节数随内容变化 · 结构判据 · 出站计数 = 0）/ 结论 / 遗留）。
- [X] T063 收尾核验：全量 `.venv/bin/python -m pytest -q tests/`（基线 3903 →
  增量后全绿 · 新红点登记再处置）；R-12 / R-13 逐条核对；G 门禁全批（G21/G22/G23/
  G25/G26/G27/G28/G29/G30）退出码记录；spec §12 自查逐项勾验；
  `contracts/upstream-parity.md` §6 与 `contracts/png-contract.md` §10 增量修订节
  与实际实现复核（plan「后续」批 7 · analyze 轮并入）；本文件全部增量任务
  勾选 + 追加「执行记录 · Phase 8–10」节。

## Dependencies & Execution Order（增量）

```text
Phase 8（T044–T048）──┬── T044 ∥ T045 ∥ T046（不同文件 · [P]）
                      └── T047（依赖 T044+T045+T046）· T048 独立
Phase 9 ── T049（内核簇盒 · 阻塞 T053/T055 簇判据）
           T050 ∥ T051（_svg / _png · 依赖 T049 的 Layout.clusters）
           T052（接线 · 依赖 T044+T045+T046 门禁就位 —— 否则 G2/G25 红）
           T053（依赖 T049–T051）· T054/T055（依赖 T052 · 红点翻转与接线同批）
           T056（依赖 T049–T051）· T057（依赖 T052）· T058（依赖 T052）
Phase 10 ── T059 ∥ T060 ∥ T061 ∥ T062（全 [P] · 依赖 Phase 9 完成）→ T063（收尾）
```

### Parallel Opportunities（增量）

- Phase 8：T044 / T045 / T046 三文件互不重叠 ⇒ 全 [P]；T048 随时可并行。
- Phase 9：T050 与 T051 互不重叠（不同文件）⇒ [P]；T053 / T054 / T055 / T056 为
  不同测试文件 ⇒ T052 完成后可全 [P]。
- Phase 10：T059–T062 四路全 [P]（文档 / 提示词 / demo 互不重叠）。

### Story 覆盖对照

| spec 故事 | 增量处置 | 任务 |
|---|---|---|
| US1 离线不阻断（P1） | 判据不变（内核零出站 · 恒绿面）| T053（G1 惰性）· T058（A1 保持）· T063（G27/G28 复跑） |
| US2 字节能直接展示（P2） | **增量主体**：真实渲染 + 簇框 + 内容相关 | T049–T058 全部 |
| US3 零出站（P3） | 判据不变（恒绿面 · 静态扫描扩渲染路径） | T063（G26/G4 全批） |

**MVP 建议**：Phase 8 + Phase 9 为**原子交付批**（红点翻转与接线不可分）；Phase 10
可随后独立合入。合入顺序 = 8 → 9 → 10，每 Phase 后全量重跑。

---

## 执行记录 · Phase 8–10（2026-12-17 · 真实渲染增量 · 串行步 26）

> **20 个任务全部完成**（T044–T063 · 均已勾选 `[X]`）。TDD：T053 先行写红
> （6 failed = 簇盒未实现）⇒ T049–T051 实现 ⇒ 全绿。

### 门禁与验证矩阵（实测）

| 项 | 结果 |
|---|---|
| 全量 `pytest tests/` | **3921 passed / 17 skipped / 0 failed**（基线 3903 → +18 新用例） |
| G28 断网等价（`unshare --net`） | **PASS** · 3909 passed / 19 skipped / 10 deselected |
| G21 / G22 / G23 / G24 / G25 / G26 / G27 / G29 | **全 PASS**（exit 0） |
| G30 | ⚠️ **基线即红 · 零新增**——8 条违规与 B10F1 登记基线**逐字相同**（`target.py` 只读基准 ×2 + Q7 报告 / architecture-gates.md ×6）⇒ 不归因本增量（先例判据）。**⚠️ 2026-12-17 CI 修复轮订正（拆分而不删 · 原则 VIII）**：上行的「8 条基线」系**相对 `--root .` 调用的误报**——G30 的排除清单 / 具名例外按**相对路径**为键，相对 root 触发绝对路径回退 ⇒ 失配；以**绝对 root**（= CI 默认口径）实测 645fb02 的 G30 = **PASS**（干净 worktree 交叉验证）。本增量**真实新增**的违规 = 6 条基线夹具图像（G30-02 图像规则全量扫描）⇒ 已按 FR-021 ② 登记入 `OWN_BRAND_ASSET_ALLOWLIST`（自有渲染测试基线 · 非豁免入口泛化）⇒ 修复后 G30 **PASS**（exit 0 · 绝对 root 实测） |
| `test_architecture.py`（G2 豁免自检） | **200 passed**（含 `png-wiring` 精确性正反用例） |
| `test_gates.py`（G25 自检） | **45 passed**（含 png-wiring 正反用例 ×2） |
| B23F1 acceptance | **PASS**（exit 0 · A1–A4 + 增量判据：空图 32×32 / 内容相关 / 非单色） |
| B24F1 acceptance | **PASS**（68 checks · 机读段 57 行恒定） |
| `visualization.py` | **35 断言全过**（V4/V6/V7 + B23F1 增量目检项） |
| quickstart §5.1 / §5.2 / §5.3 | 全过（真实渲染 / 簇盒 / G1 惰性 + 门禁） |
| `target.py` | `git diff` **为空**（只读基准零改动） |

### 落点清单

- **T-3 门禁批**：`test_architecture.py`（`PNG_WIRING_EXCEPTED` + 双精确豁免 + 自检）、
  `gate_G25_import_graph.py`（`png-wiring-L1-L3` 分支）、`layer-registry.md`（文件级
  条目 + §0.2 规则 + §2 对照 + 📌 注记）、`test_gates.py`（G25 正反自检 ×2）。
- **T-2 契约批**：`renderer-contract.md` §5/§10/§11 注记 + **§12 增量修订节**（簇盒语义）。
- **内核簇盒**：`_layout.py`（`_cluster_ancestors` 复用 + 末段重名预扫描 + `_cluster_groups`
  + 层内簇连续排序 + 簇盒几何 + 画布并集 + 平移）、`_svg.py`（clusters 组先行 +
  `data-cluster-id`）、`_png.py`（簇盒填充 painter 序）。
- **接线**：`contracts/graph.py::draw_mermaid_png` 惰性 `render_png(self)` + 模块/方法
  docstring 注记 + 占位死代码退役注记 ×3（拆分而不删）。
- **测试**：`test_b33f1_cluster.py`（**新建** 11 用例 · 含 T049⓪ 基线夹具回归锚）、
  `test_graph_png.py` 红点①–⑥翻转、`test_get_graph.py` 红点⑦翻转 + 簇框门面对照、
  `parity_probe.py` D-07′ + D-11/D-12/D-13、`acceptance.py` 判据翻转。
- **文档 / 承接**：COMPAT 五行销账（:51/:111/:180/:239/:275）、B22F1 回填四件
  （README :53 + E-24 + §12 下一棒 + B23F1 提示词初稿）、B25F1/B34F1/B30F1 承接注记、
  `manual-verification.md` 增量节（五段式 + 追认签署行）。

### 备注

- **T049⓪ 基线夹具** = `tests/rendering/fixtures_b23f1_baseline/`（3 图 × PNG+SVG ·
  改码前采集 · 回归锚判据 = 无 `:` 前缀图输出逐字节相同）。
- **重名判词**实测对齐：`_validate` 与 `draw_mermaid` 同款
  `ValueError: Duplicate subgraph cluster name ...`（冲突形态 = 多层前缀末段相同 ·
  如 `m:n:x` / `k:n:y`；单层 id 不冲突——实现轮以实测钉死）。
- **G28 本地可跑**：本环境 `unshare --net` 可用 ⇒ 未走「跳过并注记」先例，直接实跑绿。

### CI 修复轮（2026-12-17 · run #115 失败后 · 三件）

1. **Windows 子进程环境**：`test_importing_contracts_does_not_load_rendering`
   原清空子进程环境（`PATH=/usr/bin:/bin`）⇒ Windows 启动需 `SystemRoot` 定位
   DLL ⇒ 必红；改为继承 `os.environ` 仅覆盖 `PYTHONPATH`（先例 =
   `test_graph_offline.py::test_png_runtime_does_not_load_langchain_family`）。
2. **跨平台像素锚**：回归锚原比对**提交的 PNG 压缩字节** ⇒ 违反 renderer-contract
   §9「zlib 压缩字节差异 = 跨平台已登记差异」⇒ macOS / Windows 档可能假红；
   改为 **SVG 全文逐字节 + PNG（IHDR 尺寸 + IDAT 解压扫描行）逐字节**（像素级锚 ·
   压缩字节确定性由同运行内用例承接）。
3. **G30 夹具登记**：6 条基线夹具（3 图 × PNG+SVG）触发 G30-02 图像规则全量扫描
   ⇒ 按 FR-021 ②「自有资产 MUST 登记」入册 `OWN_BRAND_ASSET_ALLOWLIST`（_gatekit.py ·
   注释注记「当前为空集」已过期 · 拆分而不删）⇒ G30 PASS（绝对 root = CI 口径）。
   另订正执行记录中「8 条基线违规」为**相对 root 调用误报**（见上表 G30 行注记）。

**修复后验证**：`test_b33f1_cluster` + `test_gates` + `test_architecture` = **259 passed** ·
G30（绝对 root）**PASS** · 全量套件复跑绿（见提交信息）。
