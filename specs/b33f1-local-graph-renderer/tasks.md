# Tasks: B33F1 · 纯本地图渲染器（SVG / PNG）

**Input**: Design documents from `/specs/b33f1-local-graph-renderer/`

**Prerequisites**: `plan.md`（required）· `spec.md`（required）· `research.md` ·
`data-model.md` · `contracts/renderer-contract.md` · `contracts/font-atlas-contract.md` ·
`contracts/upstream-parity.md` · `quickstart.md`

**Tests**: **必做** —— 本 feature 的 SC-001…SC-011、A1…A9、D-01…D-10 与
`harness/verification/B33F1/acceptance.py` 均为判据级要求；按项目惯例先写测试、先失败，再实现。

**Organization**: 按 user story 分组（US1 P1 → US2 P2 → US3 P3）。US1 交付离线 SVG/PNG
最小闭环；US2 补齐真实图结构 / 条件边 / metadata / 中文字形；US3 补齐确定性、稳定
`data-*` 标识、公开面与打包验收。

> ⚠️ **基线**：`.venv/bin/python -m pytest -q` = **2507 passed / 9 skipped / 0 failed**
> （2026-12-03 · 176.20s）。系统 `python3` 不作为基线。

---

## 追溯表（FR → 任务）

| FR | 任务 |
|---|---|
| FR-001 / FR-002 / FR-003 | T003 · T023 · T021 / T022 · T027 / T028 |
| FR-004 | T026 · T029 · T041 |
| FR-005 | T008 · T012 · T037 · T044 · T050 |
| FR-006 | T005 · T023 · T045 |
| FR-007 | T013 · T017 · T026 |
| FR-008 | T009 · T013 · T034 · T037 · T038 · T039 |
| FR-009 | T026 · T031 · T036 · T038 · T039 |
| FR-010 | T031 · T036 |
| FR-011 | T026 · T031 · T036 · T042 · T049 |
| FR-012 | T026 · T031 · T036 · T037 · T049 |
| FR-013 | T018 · T032 · T043 · T048 |
| FR-014 | T010 · T011 · T016 · T028 · T033 · T039 · T040 |
| FR-015 | T032 · T033 · T040 |
| FR-016 / FR-017 | T022 · T052 |
| FR-018 | T017 · T034 |
| FR-019 | T042 · T049 |
| FR-020 | T009 · T060 · T062 |
| FR-021 / FR-022 | T006 · T014 · T015 · T016 · T046 · T051 |
| FR-023 | T054 · T056 · T058 · T060 · T061 |
| FR-024 | T021 · T030 |

**SC 追溯表**

| SC | 任务 |
|---|---|
| SC-001 | T023 · T032 |
| SC-002 | T024 · T033 |
| SC-003 | T042 |
| SC-004 | T022 · T052 |
| SC-005 | T031 · T032 · T033 · T034 |
| SC-006 | T060 · T062 |
| SC-007 | T031 · T060 · T061 |
| SC-008 | T029 · T054 |
| SC-009 | T045 · T060 |
| SC-010 | T022 · T052 |
| SC-011 | T033 · T040 |
| A1–A9 | T054 · T056 |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 建立渲染模块 / 测试目录 / 字体资产 / 层注册与验收记录的骨架。

- [X] T001 Create `harness/verification/B33F1/manual-verification.md` with the five-section skeleton（验证环境 / 验证步骤 / 实际输出 / 结论 / 遗留问题）and record baseline `2507 passed / 9 skipped / 0 failed`（2026-12-03 · `.venv`）
- [X] T002 Verify `.venv/bin/python --version` / `.venv/bin/python -m pytest --version` and the font sources `harness/assets/fonts/DroidSans.ttf` / `DroidSansFallbackFull.ttf` / `Baekmuk-dotum.ttf`（Apache-2.0 + BSD-3-Clause）; record exact output in `harness/verification/B33F1/manual-verification.md` §1
- [X] T003 Create package / test skeleton per plan: `src/freegraph/rendering/__init__.py`（署名头 + module docstring + 三个公开符号占位）· `src/freegraph/rendering/_options.py` · `_layout.py` · `_svg.py` · `_png.py` · `_font.py` · `_assets/__init__.py`（**普通子包**，带署名头）· `tests/rendering/__init__.py`（全部带署名头）
- [X] T004 [P] Add `src/freegraph/rendering/` = **L3** to `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md` §1（只追加；既有条目层归属一字不改）
- [X] T005 [P] Update test manifests: append the B33F1 **source** files created in T003（`src/freegraph/rendering/*.py` · 含 `_assets/__init__.py`）and `tests/rendering/__init__.py` to `SIGNED_SOURCE_FILES` in `tests/contracts/test_architecture.py`（MUST NOT list not-yet-created test files; `conftest.py` 由 T007 追加）; add `freegraph.rendering` to the forbidden-loaded-modules list in `tests/facade/test_facade_gates.py`; keep all existing assertions intact
- [X] T006 [P] Add font source + notices: copy `DroidSans.ttf` / `DroidSansFallbackFull.ttf` / `Baekmuk-dotum.ttf` to `harness/assets/fonts/`; add their license files（`LICENSE-DroidSans*.txt` / `LICENSE-Baekmuk.txt`）to `harness/assets/fonts/` and `src/freegraph/rendering/_assets/`; add Droid Sans / Droid Sans Fallback（Apache-2.0）与 Baekmuk-dotum（BSD-3-Clause）rows to `THIRD_PARTY_NOTICES` §1
- [X] T007 Create `tests/rendering/conftest.py` with reusable graph fixtures: empty graph; 2-node chain; conditional edge; `__start__` / `__end__`; metadata（`defer` / `__interrupt`）; CJK node names; self-loop; parallel edges; cycle; **then append `tests/rendering/conftest.py` to `SIGNED_SOURCE_FILES` in `tests/contracts/test_architecture.py`**（与 T005 同文件，必须串行）

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: `RenderOptions`、metadata 单一来源、字体解析 / 生成、布局数据类、SVG / PNG
低层工具 —— 所有 user story 的前置。

**⚠️ CRITICAL**: 本 phase 完成前，任何 user story 不开始。

### 测试先行（先写、先失败）

- [X] T008 [P] Write `tests/rendering/test_b33f1_options.py`: default field values; `#RRGGBB` accept / reject; negative padding / spacing / margin; `font_size <= 0`; `options=None ≡ RenderOptions()`; `bool` 不得冒充 int
- [X] T009 [P] Write `tests/contracts/test_graph.py` additions for the L1 private `_metadata_entries()`: scalar `str/int/float/bool`; scalar `list/tuple/set`（set 排序）; mapping / object / nested container skipped; `draw_mermaid()` output is **逐字节不变** against the existing snapshot
- [X] T010 [P] Write `tests/rendering/test_b33f1_font.py`: synthetic atlas header / entries / offsets / 1-bit rows; `?` fallback; CJK sample lookup; truncated / bad magic ⇒ `ValueError`
- [X] T011 [P] Write `tests/rendering/test_b33f1_png_codec.py`: RGB canvas primitives; PNG signature / IHDR / IDAT / IEND / CRC; scanline filter 0; compressed payload decodes to declared dimensions

### 实现

- [X] T012 Implement `RenderOptions` + validation in `src/freegraph/rendering/_options.py`: frozen / slots / kw_only; 11 fields per `data-model.md` §2; `#RRGGBB` regex; non-negative padding / spacing / margin; `font_size > 0`; invalid ⇒ `ValueError`
- [X] T013 Implement L1 private `_metadata_entries(metadata)` in `src/freegraph/contracts/graph.py`: return raw `(key, formatted_value)` pairs; refactor `_metadata_lines()` to use it; `draw_mermaid()` output MUST stay byte-identical
- [X] T014 Implement `Glyph` / `FontAtlas` + `parse_atlas(raw)` in `src/freegraph/rendering/_font.py`: parse `font-atlas-contract.md` §3; little-endian; sorted codepoints; bounds checks; fallback `?` / box; no system fonts / no env
- [X] T015 Implement the development-only atlas generator in `harness/verification/B33F1/build_font_atlas.py`: read Droid Sans / Droid Sans Fallback / Baekmuk-dotum TTF, rasterize 16px 字体 / 18×22 1-bit glyphs, write `font_atlas.bin`; record source version / license / covered count / SHA-256; Pillow / fc-query are dev-only
- [X] T016 Generate `src/freegraph/rendering/_assets/font_atlas.bin` from `harness/assets/fonts/DroidSans.ttf` + `DroidSansFallbackFull.ttf` + `Baekmuk-dotum.ttf`; add three package licenses; assert CJK / Korean sample glyphs exist; record output in `harness/verification/B33F1/manual-verification.md` §2.0
- [X] T017 Implement layout data classes + graph validation in `src/freegraph/rendering/_layout.py`: `Point` / `Box` / `TextLine` / `LayoutNode` / `LayoutEdge` / `Layout`; duplicate id / empty id / dangling edge / non-str endpoint / non-bool conditional ⇒ `ValueError`; empty graph valid
- [X] T018 Implement SVG low-level helpers in `src/freegraph/rendering/_svg.py`: `_escape_xml`（`& < > " '` + XML 1.0 control chars）; marker defs; rect / text / tspan / path builders; stable ID helpers
- [X] T019 Implement RGB canvas + PNG chunk encoder in `src/freegraph/rendering/_png.py`: `set_pixel` / `fill_rect` / `stroke_rect` / `line` / `dashed_line` / `polygon`; `_png_chunk`; `encode_png(width, height, rows)` with filter 0 / zlib level 9 / CRC
- [X] T020 Run `.venv/bin/python -m pytest -q tests/rendering/test_b33f1_options.py tests/rendering/test_b33f1_font.py tests/rendering/test_b33f1_png_codec.py tests/contracts/test_graph.py`; record exact output in `harness/verification/B33F1/manual-verification.md` §2.0

**Checkpoint**: Options / metadata / atlas / layout data classes / SVG helpers / PNG encoder 可用；字体资产已入包；无 user story 实现。

---

## Phase 3: User Story 1 - 断网也能把图渲染成图片 (Priority: P1) 🎯 MVP

**Goal**: 对一张简单 `Graph` 在断网环境下调用 `render_svg()` / `render_png()`，分别拿到
合法 SVG 文本与合法 PNG 字节；零出站、零第三方依赖。

**Independent Test**: 在 socket 监测夹具下渲染一张 2 节点 + 1 条边的图；断言 SVG 可被 XML
解析、PNG 通过结构判据、返回类型正确、框架出站 == 0。

### Tests for User Story 1（先写、先失败）

- [X] T021 [P] [US1] Write `tests/rendering/test_b33f1_api.py` basic: `render_svg` / `render_png` importable; return `str` / `bytes`; empty graph non-empty; `options=None` accepted; non-Graph ⇒ `TypeError`; non-RenderOptions ⇒ `TypeError`; **`StateGraph → compile() → get_graph() → render_svg/render_png` 在 `invoke()` / `stream()` 之前成功**; **`get_graph(xray=True/False)` 返回的 `Graph` 都可渲染**
- [X] T022 [P] [US1] Write `tests/rendering/test_b33f1_offline.py`: monkeypatch `socket.socket` to count + raise; `render_svg` / `render_png` succeed; count == 0; no temp file created; no `LANG` / `FONTCONFIG_*` / `HOME` read; **AST 静态扫描 `src/freegraph/rendering/**`：`os.environ` / `os.getenv` / `fontTools` / `PIL` / `matplotlib` / `subprocess` 命中数为 0**
- [X] T023 [P] [US1] Write `tests/rendering/test_b33f1_svg.py` basic: XML parse; `<svg>` root; background; all business node names present; plain edge path exists; empty graph valid
- [X] T024 [P] [US1] Write `tests/rendering/test_b33f1_png.py` basic: PNG signature + IHDR + IDAT + IEND + CRC; non-empty; not the B23F1 64×64 placeholder（size / bytes differ）; two structurally different graphs produce different bytes / dimensions
- [X] T025 [US1] Run `.venv/bin/python -m pytest -q tests/rendering/test_b33f1_api.py tests/rendering/test_b33f1_offline.py tests/rendering/test_b33f1_svg.py tests/rendering/test_b33f1_png.py` and confirm they fail before implementation; record failure summary in `harness/verification/B33F1/manual-verification.md` §2.1

### Implementation for User Story 1

- [X] T026 [US1] Implement basic ranking / node boxes / forward-edge routes / canvas in `src/freegraph/rendering/_layout.py`: Kahn longest-path ranks; input-order tie-break; `label = Node.name or Node.id`; one text line; forward orthogonal edge; empty graph 32×32
- [X] T027 [P] [US1] Implement basic `render_svg` in `src/freegraph/rendering/_svg.py`: root / defs / background / edge path / node rect + text; XML escape; deterministic node / edge order; no external resources
- [X] T028 [P] [US1] Implement basic `render_png` in `src/freegraph/rendering/_png.py`: fill background; draw node rects / text with atlas; draw forward edges + arrow; encode PNG via `T019` primitives
- [X] T029 [US1] Wire public API in `src/freegraph/rendering/__init__.py`: `__all__ = ["RenderOptions", "render_png", "render_svg"]`; `render_svg` / `render_png` call `layout_graph()` once and share `Layout`; no `Graph` method / no facade change
- [X] T030 [US1] Run `.venv/bin/python -m pytest -q tests/rendering/test_b33f1_api.py tests/rendering/test_b33f1_offline.py tests/rendering/test_b33f1_svg.py tests/rendering/test_b33f1_png.py`; record exact output in `harness/verification/B33F1/manual-verification.md` §2.1

**Checkpoint**: US1 独立可验收 —— 简单图可离线渲染 SVG / PNG；MVP 成立。

---

## Phase 4: User Story 2 - 图片必须真实反映图结构 (Priority: P2)

**Goal**: 全部节点（含 `__start__` / `__end__`）、普通边、条件边、多目标边、自环、平行边、
环、metadata（`defer` / `__interrupt` / 自定义）都出现在 SVG / PNG；中文 / 日文 / 韩文
在 PNG 中可读。

**Independent Test**: 构造一张含条件边 / 多目标边 / 自环 / 平行边 / metadata / 中文节点名
的图；SVG 逐项断言节点、边、条件标签、metadata；PNG 断言 CJK 字形与 `?` 回退不同且像素非空。

### Tests for User Story 2（先写、先失败）

- [X] T031 [P] [US2] Write `tests/rendering/test_b33f1_layout.py`: empty; `__start__` / `__end__`; self-loop; parallel edges; cycle; disconnected nodes; same-rank edges; node rectangles do not overlap; arrow endpoints on target boundary; canvas contains all label boxes; **100 节点 / 200 边性能 smoke（记录 SVG / PNG 耗时；软目标不单独判失败）**
- [X] T032 [P] [US2] Write `tests/rendering/test_b33f1_svg.py` fidelity additions: conditional dashed + label; no-label conditional dashed; multi-target edges not merged; metadata `key = value` lines; XML special chars / newline / control chars / CJK / emoji escaped safely（**`data-*` 稳定标识断言归 US3 的 T043**）
- [X] T033 [P] [US2] Write `tests/rendering/test_b33f1_png.py` fidelity additions: conditional dashed; metadata text present; CJK sample `中` / `日` / `한` glyph differs from `?` fallback（三字体覆盖）; unsupported codepoint falls back without losing the node; different graphs differ
- [X] T034 [P] [US2] Write `tests/rendering/test_b33f1_text.py`: metadata scalar rules; set sorting; mapping / object / nested skipped; long label wrap at 480px; no truncation; line height / node sizing
- [X] T035 [US2] Run `.venv/bin/python -m pytest -q tests/rendering/test_b33f1_layout.py tests/rendering/test_b33f1_svg.py tests/rendering/test_b33f1_png.py tests/rendering/test_b33f1_text.py` and confirm they fail before implementation; record failure summary in `harness/verification/B33F1/manual-verification.md` §2.2

### Implementation for User Story 2

- [X] T036 [US2] Extend `src/freegraph/rendering/_layout.py` edge routing: DFS back-edge detection; self-loop; same-rank / back edge right-side routing; parallel-edge offset `n*8px`; label boxes; `__start__` / `__end__` same treatment
- [X] T037 [US2] Extend `src/freegraph/rendering/_layout.py` text layout: metadata via L1 `_metadata_entries()`; multi-line labels; 480px max-width greedy wrap; `line_height = round(26 * font_size / 16)`; node min 64×40; CJK / Latin measurement from atlas
- [X] T038 [P] [US2] Extend `src/freegraph/rendering/_svg.py`: conditional marker / `stroke-dasharray="6 4"`; edge labels with background rect; multi-line `<tspan>`; metadata lines; XML escaping edge cases; deterministic ids
- [X] T039 [P] [US2] Extend `src/freegraph/rendering/_png.py`: dashed lines; arrow triangles; edge labels; multi-line text; metadata; CJK glyph blit; fallback `?`; node / label backgrounds
- [X] T040 [US2] Verify atlas coverage against `contracts/font-atlas-contract.md` §3 / §7: CJK sample glyphs exist; fallback non-empty; **coverage 边界 = `font_atlas.bin` 的 codepoint 集合**（Droid Sans + Droid Sans Fallback + Baekmuk-dotum）；集合外走 fallback; regenerate `font_atlas.bin` if coverage / metrics fail; record coverage count + SHA-256
- [X] T041 [US2] Run `.venv/bin/python -m pytest -q tests/rendering/test_b33f1_layout.py tests/rendering/test_b33f1_svg.py tests/rendering/test_b33f1_png.py tests/rendering/test_b33f1_text.py`; record exact output in `harness/verification/B33F1/manual-verification.md` §2.2

**Checkpoint**: US2 独立可验收 —— 图结构与中文在 SVG / PNG 中真实可见。

---

## Phase 5: User Story 3 - 输出可复现、可测试、可被下游消费 (Priority: P3)

**Goal**: 同一 `Graph` + 同一 `RenderOptions` 得到字节一致的 SVG / PNG；SVG 带稳定
`data-*` 标识；`freegraph.rendering` 公开面 / 惰性 / 打包 / 字体许可全部可判定。

**Independent Test**: 同图连续两次 / 不同 `PYTHONHASHSEED` 子进程渲染，断言字节相等；
解析 SVG 断言节点 / 边稳定标识；构建 wheel 断言 atlas + license 存在；`import freegraph`
不加载 `freegraph.rendering`。

### Tests for User Story 3（先写、先失败）

- [X] T042 [P] [US3] Write `tests/rendering/test_b33f1_determinism.py`: same-process two renders byte-equal; two subprocesses with `PYTHONHASHSEED=0` / `12345` byte-equal; no `time` / `random` / `uuid` / `hash()` dependence
- [X] T043 [P] [US3] Write `tests/rendering/test_b33f1_svg.py` stable-identifier additions: `id="node-<i>"` / `id="edge-<i>"`; `class="node"` / `"edge"` / `"edge--conditional"`; `data-node-id` original value; **`data-source` / `data-target`**; `data-conditional="true|false"`; duplicate special-char ids escaped but stable
- [X] T044 [P] [US3] Write `tests/rendering/test_b33f1_options.py` variation additions: each color changes SVG / PNG output; font_size changes text size; padding / spacing / margin change geometry; node / edge sets unchanged
- [X] T045 [P] [US3] Write `tests/rendering/test_b33f1_api.py` public-surface additions: `__all__` exactly 3 symbols; `import freegraph` / `import freegraph.graph` do not load `freegraph.rendering`; `freegraph.graph.__all__` remains 8; `Graph` has no `draw_svg` / `draw_png`
- [X] T046 [P] [US3] Write `tests/contracts/test_b33f1_package.py` + `tests/contracts/test_b33f1_notices.py`: wheel contains `freegraph/rendering/_assets/__init__.py` / `font_atlas.bin` / 三份 license; sdist contains `src/freegraph/rendering/**`; `THIRD_PARTY_NOTICES` §1 has Droid Sans / Droid Sans Fallback（Apache-2.0）与 Baekmuk-dotum（BSD-3-Clause）; no `.ttf` in wheel / sdist
- [X] T047 [US3] Run `.venv/bin/python -m pytest -q tests/rendering/test_b33f1_determinism.py tests/rendering/test_b33f1_svg.py tests/rendering/test_b33f1_options.py tests/rendering/test_b33f1_api.py tests/contracts/test_b33f1_package.py tests/contracts/test_b33f1_notices.py`; **record each file's pass/fail（预期失败项 = `data-*` / 确定性 / package 资产；`test_b33f1_api.py` 的惰性 / `__all__` 可能已在 T029 后通过，不应视为异常）**; record in `harness/verification/B33F1/manual-verification.md` §2.3

### Implementation for User Story 3

- [X] T048 [US3] Add stable SVG identifiers in `src/freegraph/rendering/_svg.py`: `id="node-<i>"` / `id="edge-<i>"`; `data-node-id` / `data-source` / `data-target` / `data-conditional`; `class` values; XML-escape attribute values
- [X] T049 [US3] Enforce deterministic ordering / bytes in `src/freegraph/rendering/_layout.py` / `_svg.py` / `_png.py`: explicit sort keys; no `hash()` / random / time / uuid / locale; fixed PNG filter / compression; no timestamps
- [X] T050 [US3] Wire every `RenderOptions` field through layout / SVG / PNG: colors, font_size, padding, spacing, rank spacing, margin; `options=None` ≡ `RenderOptions()`; keep node / edge sets unchanged
- [X] T051 [P] [US3] Finalize package assets + license distribution: ensure `src/freegraph/rendering/_assets/font_atlas.bin` + `LICENSE-DroidSans.txt` / `LICENSE-DroidSansFallback.txt` / `LICENSE-Baekmuk.txt` are included in wheel / sdist; do not ship `harness/assets/fonts/*.ttf`; update `THIRD_PARTY_NOTICES` row if wording differs
- [X] T052 [US3] Run `.venv/bin/python -m pytest -q tests/rendering/test_b33f1_determinism.py tests/rendering/test_b33f1_svg.py tests/rendering/test_b33f1_options.py tests/rendering/test_b33f1_api.py tests/contracts/test_b33f1_package.py tests/contracts/test_b33f1_notices.py`; record exact output in `harness/verification/B33F1/manual-verification.md` §2.3

**Checkpoint**: US3 独立可验收 —— 字节确定、标识稳定、公开面 / 打包 / 许可可判定。

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: 差分、一键验收、人工记录、文档、示例、基线回归。

- [X] T053 [P] Extend `tests/differential/parity_probe.py` with `RenderScenario` + `_run_render_scenarios()` for D-01…D-10 per `contracts/upstream-parity.md` §2; add `tests/differential/test_b33f1_render_parity.py`; upstream / network absent ⇒ skip
- [X] T054 [P] Create `harness/verification/B33F1/acceptance.py`（署名头；退出码 0/1/2；打印 `B33F1 acceptance: PASS|FAIL`）: A1 SVG 合法 + 节点 / 边, A2 PNG 合法且非占位, A3 全部边, A4 metadata, A5 确定性, A6 零出站 / 零依赖, A7 边界, A8 B23F1 可复用, A9 CJK 字形
- [X] T055 Create `tests/runtime/test_b33f1_acceptance.py`（署名头）: subprocess 真跑 `harness/verification/B33F1/acceptance.py`; assert exit 0 and stdout contains `B33F1 acceptance: PASS`
- [X] T056 Update `harness/verification/B33F1/manual-verification.md`: five-section actual output; A1–A9 逐条结论; 字体来源 / 许可证 / atlas SHA-256; baseline / final counts; MUST NOT 伪造
- [X] T057 Create `tests/runtime/test_b33f1_manual_record_guard.py`（署名头）: assert manual record exists; five sections non-empty; A1–A9 conclusions non-empty; actual output not placeholder
- [X] T058 Update docs: `COMPAT.md` B33F1 row / F domain; `README.md` visualization section（`freegraph.rendering` 已交付；`draw_mermaid_png` 仍占位到 B23F1）; `harness/features/B33F1_纯本地图渲染器.md` status
- [X] T059 [P] Create `harness/examples/B33F1/render_graph.py` + `harness/examples/B33F1/README.md`: build a graph with CJK / conditional / metadata; render SVG + PNG to `artifacts/` or `/tmp`; caller-side file write only; no network
- [X] T060 Run full suite `.venv/bin/python -m pytest -q` after US1–US3 and record **interim** counts; compare with baseline **2507 passed / 9 skipped** plus new B33F1 tests; assert **failed == 0**, **skipped == 9**; do NOT treat `passed > 2507` as a regression; 逐条核对 plan.md「变红清单」R-01…R-10; record interim counts in `harness/verification/B33F1/manual-verification.md` §5
- [X] T061 Run `quickstart.md` §1–§9 commands; verify SVG / PNG / CJK / determinism / offline / acceptance outputs; record results in `harness/verification/B33F1/manual-verification.md`
- [X] T062 Final cleanup in `src/freegraph/rendering/**/*.py` / `tests/rendering/**/*.py` / `tests/contracts/test_architecture.py` / `harness/verification/B33F1/manual-verification.md`: remove placeholder `NotImplementedError` / TODO / empty `__all__`; append all B33F1 test files now present to `SIGNED_SOURCE_FILES`; ensure every new `.py` has signature header（含 `_assets/__init__.py`）; verify no `harness/assets/fonts/*.ttf` in wheel / sdist; verify `harness/demo/target.py` diff == 0; verify `pyproject.toml` 的运行时依赖 / extras 未变; **then re-run `.venv/bin/python -m pytest -q` and record final counts（failed == 0）**

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**: 无依赖，立即开始。
- **Phase 2 Foundational**: 依赖 Setup；**阻塞所有 user story**。
- **Phase 3 US1**: 依赖 Phase 2；MVP。
- **Phase 4 US2**: 依赖 US1（需要 `Layout` / SVG / PNG 基础）。
- **Phase 5 US3**: 依赖 US1；US2 与 US3 都改 `_svg.py` / `_png.py` ⇒ 单人线建议 **US2 → US3** 串行；多人线需先拆分文件 / 合并顺序。
- **Phase 6 Polish**: 依赖 US1 / US2 / US3 完成。

### User Story Dependencies

- **US1（P1）**：无其它 story 依赖；MVP。
- **US2（P2）**：需要 US1 的布局 / SVG / PNG 基础；不改变 US1 的 API。
- **US3（P3）**：需要 US1 的 API；与 US2 共享 `_svg.py` / `_png.py`，默认串行。

### Within Each User Story

- 测试先写并失败 → 实现 → 回归。
- 数据类 / 校验先于渲染算法；布局先于 SVG / PNG；API 接线最后。
- 文档 / 验收 / 人工记录在 Polish 阶段完成。

### Parallel Opportunities

- Phase 1：T004 / T006 可并行（不同文件 / 不同目录）；T005 → T007 同文件串行；T001 → T002 同文件串行。
- Phase 2：T008 / T009 / T010 / T011 可并行（不同文件）；T012 → T013 → T014 → T015 → T016 中 T015 / T016 串行（生成器 → 生成产物）；T017 / T018 / T019 可并行（不同文件）。
- US1：T021 / T022 / T023 / T024 可并行（不同测试文件）；T026 先完成布局；T027 / T028 可并行（不同实现文件，均依赖 T026）；T029 依赖 T026–T028。
- US2：T031 / T032 / T033 / T034 可并行（不同测试文件）；T036 → T037 同文件串行；T038 / T039 可并行（不同实现文件）；T040 依赖 T036–T039。
- US3：T042 / T043 / T044 / T045 / T046 可并行（不同测试文件）；T048 → T049 → T050 串行（同文件 / 依赖）；T051 可与 T050 并行（不同文件）。
- Polish：T053 / T054 / T059 可并行；T055 / T056 / T057 依赖 T054 / T056；T058 / T060 / T061 / T062 在实现完成后串行。

---

## Parallel Example: User Story 1

```bash
# 先并行写不同测试文件
Task: "T021 tests/rendering/test_b33f1_api.py"
Task: "T022 tests/rendering/test_b33f1_offline.py"
Task: "T023 tests/rendering/test_b33f1_svg.py"
Task: "T024 tests/rendering/test_b33f1_png.py"

# 先布局
Task: "T026 src/freegraph/rendering/_layout.py"

# 布局完成后并行实现不同文件
Task: "T027 src/freegraph/rendering/_svg.py"
Task: "T028 src/freegraph/rendering/_png.py"

# 最后接线
Task: "T029 src/freegraph/rendering/__init__.py"
```

---

## Parallel Example: User Story 2

```bash
Task: "T031 tests/rendering/test_b33f1_layout.py"
Task: "T032 tests/rendering/test_b33f1_svg.py（fidelity 追加）"
Task: "T033 tests/rendering/test_b33f1_png.py（fidelity 追加）"
Task: "T034 tests/rendering/test_b33f1_text.py"

# 实现：布局同文件串行；SVG / PNG 不同文件可并行
Task: "T036 + T037 src/freegraph/rendering/_layout.py"
Task: "T038 src/freegraph/rendering/_svg.py"
Task: "T039 src/freegraph/rendering/_png.py"
```

---

## Parallel Example: User Story 3

```bash
# 先并行写不同测试文件
Task: "T042 tests/rendering/test_b33f1_determinism.py"
Task: "T043 tests/rendering/test_b33f1_svg.py（stable ids 追加）"
Task: "T044 tests/rendering/test_b33f1_options.py（variation 追加）"
Task: "T045 tests/rendering/test_b33f1_api.py（public surface 追加）"
Task: "T046 tests/contracts/test_b33f1_package.py + test_b33f1_notices.py"

# 实现：T048 → T049 → T050 串行；T051 可与 T050 并行
Task: "T048 src/freegraph/rendering/_svg.py"
Task: "T049 src/freegraph/rendering/_layout.py / _svg.py / _png.py"
Task: "T050 src/freegraph/rendering/_layout.py / _svg.py / _png.py"
Task: "T051 src/freegraph/rendering/_assets/font_atlas.bin + LICENSE"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. 完成 Phase 1 Setup。
2. 完成 Phase 2 Foundational（阻塞项）。
3. 完成 Phase 3 US1。
4. **STOP and VALIDATE**：运行 `tests/rendering/test_b33f1_api.py` / `offline` / `svg` /
   `png` 基础用例；此时简单图可离线出 SVG / PNG。
5. 再进入 US2 / US3。

### Incremental Delivery

1. Setup + Foundational → 基础设施就绪。
2. US1 → 简单图离线 SVG / PNG（MVP）。
3. US2 → 完整图结构 / 条件边 / metadata / CJK。
4. US3 → 确定性 / 稳定标识 / 公开面 / 打包。
5. Polish → 差分 / 验收 / 文档 / 示例 / 基线回归。

### Parallel Team Strategy

- Phase 1 / Phase 2 由基础设施负责人先完成。
- US1 完成后：
  - 开发者 A：US2 布局（`_layout.py`）
  - 开发者 B：US2 SVG（`_svg.py`）
  - 开发者 C：US2 PNG / 字体（`_png.py` / `_font.py`）
- US2 完成后进入 US3；`_svg.py` / `_png.py` 的改动必须串行合并，避免冲突。

---

## Notes

- [P] tasks = different files, no dependencies.
- [Story] label maps task to a user story for traceability.
- 每个 user story 独立可验收；US1 MVP 不依赖 US2 / US3。
- 测试 MUST 先失败再实现（TDD）。
- 每个 checkpoint 可停下來跑测试 / 人工验收。
- `target.py` / `draw_mermaid` / `draw_mermaid_png` / 8 符号门面 MUST NOT 改动。
- 字体源 TTF 只在 `harness/`；发行包只含 `font_atlas.bin` + license。
