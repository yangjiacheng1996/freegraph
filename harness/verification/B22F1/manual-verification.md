# B22F1 人工验证记录

**Feature**: `specs/b22f1-get-graph-mermaid/`
**日期**: 2026-11-20
**验收人**: opencode（执行）· 发起者（人工验收 + T-1…T-6 追认）
**发起者人工验收**: **通过**（2026-11-20）
**签名**: 发起者

## 1. 环境

- `.venv/bin/python --version`: Python 3.11.16
- `.venv/bin/python -m pytest --version`: pytest 9.2.0
- 上游（差分用，非仓库依赖）: `langgraph 1.2.11`
- 基线（实施前）: `.venv/bin/python -m pytest -q` = `1661 passed, 4 skipped, 0 failed`（108.22s）
- `pyproject.toml`: 未改动；运行时依赖 `dependencies = []`

## 2. 步骤与实际输出

### 2.0 Foundational（Command 泛型 / destinations）

```text
$ .venv/bin/python -m pytest -q tests/contracts/test_types.py tests/facade/test_stategraph_builder.py tests/facade/test_api_snapshot.py
93 passed, 1 skipped in 3.16s
```

（`test_api_snapshot.py` 的 1 条 skip 为 `--update-api-snapshot` 默认关闭的守卫。）

### 2.1 US1 · 图结构导出

```text
$ .venv/bin/python -m pytest -q tests/runtime/test_graph_export.py tests/facade/test_get_graph.py tests/runtime/test_conditional_edge_surface.py tests/facade/test_compiled_graph.py
66 passed in 0.52s
```

### 2.2 US2 · mermaid 文本

```text
$ .venv/bin/python -m pytest -q tests/contracts/test_graph.py tests/runtime/test_graph_export.py
42 passed in 0.21s
```

### 2.3 US3 · 断网 / 零出站

```text
$ .venv/bin/python -m pytest -q tests/runtime/test_graph_offline.py tests/contracts/test_graph.py
34 passed in 0.27s
```

### 3. 差分与一键验收

```text
$ .venv/bin/python -m pytest -q tests/differential/test_parity_probe.py::test_graph_export_parity_scenarios_meet_their_verdicts
1 passed in 1.01s

$ .venv/bin/python harness/verification/B22F1/acceptance.py
B22F1 acceptance: PASS
```

差分场景组：D-01…D-15（含 D-12a 自环 / D-12b 两节点循环）。上游在场 ⇒ 真跑；
上游缺席 ⇒ skip（沿用 B5F2 纪律）。

## 4. 结论（A1–A4）

| # | 判据 | 结论 |
|---|---|---|
| A1 | `draw_mermaid()` 离线必然成功 | **通过**（断网 socket 守卫下返回合法文本） |
| A2 | 零出站 | **通过**（框架出站计数 == 0） |
| A3 | `get_graph(xray=)` 可用 | **通过**（`xray=True` / `False` 逐项相等；真值/假值不抛） |
| A4 | 自有 `Graph` 类型 | **通过**（`freegraph.contracts.graph.Graph`；依赖闭包无 LangChain 家族） |

## 5. 遗留问题

```text
$ .venv/bin/python -m pytest -q
1700 passed, 4 skipped in 112.51s
```

4 条 skip 均为既有环境 / 可选工具 / Windows 专属路径；0 failed。

### 破冻结面追认

- **无遗留阻塞**。
- 发起者 **2026-11-20** 追认 T-1…T-6：
  - T-1 `Command` 泛型化（运行期语义不变）
  - T-2 `add_node(destinations=)`
  - T-3 `_NodeRecord` / 编译快照追加 `destinations`
  - T-4 B9F1 D-8 的「运行期跳转记录」由上游静态声明取代
  - T-5 `Graph.draw_mermaid()` 追加（字段 / 构造 / `__all__` 不变）
  - T-6 无标签声明边 `condition=None`（分支边仍非空）
- 承接方：**B22F1**。

---

## 6. 追加追认（2026-11-26 · 上游对齐批次 P4 · `Edge` 第四字段改名 `data`）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| 本 feature 消费的 `Edge` 第四字段**改名** `condition` ⇒ **`data`**（**上游同槽位同名**）⇒ 本 feature 的全部 `Edge.condition` 表述**回溯修订** | 同意（宪法原则 XI「逐字照抄上游的命名」） | 杨家成（发起者） | 2026-11-26 |

- **追认文字**：四个字段与上游保持一致，同一槽位 · 改名 + 类型收窄。
- **回溯修订落点**：`data-model.md`（§1.2 / §4.1 / §4.2 / §4.5 / §5.2 / §5.3）·
  `spec.md`（H-7 / FR-016 / P-04 / P-16 / D-06 / X-07 / X-09 / **新增 X-14** / Edge Cases /
  Clarifications / FR-018 / SC-015 / 交付物）· `plan.md` · `quickstart.md` · `research.md`
  （D-11 / D-12 / D-15）· `contracts/graph-export-contract.md`（§3.5 / §5.1.3 / §5.3）。
- **偏离登记**：**X-09** 改写为「freegraph 的 **`Edge.data`**（与上游同槽位同名）用分支名」；
  **X-07** 的 `condition=None` 改名 `data=None`；**新增 X-14**（`Edge.data` 的**类型收窄**
  ⇒ DIFF · 非更严）。
- **运行期行为**：mermaid 文本、图导出、判重口径 **一字未变**。
- **实测**：`harness/verification/B22F1/acceptance.py` **PASS** ·
  `harness/demo/visualization.py` **PASS（22/22）** · `tests/` **2495 passed / 9 skipped**。

---

## 7. 追加追认（2026-11-26 · 上游对齐批次 P4 · 节点 metadata 渲染）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| `draw_mermaid` **追加渲染 `Node.metadata`**（上游同款 · `graph_mermaid.py:183-188`；多行用 `<br/>` ⇒ 更严 · 归 X-04） | 同意（补可视化缺口：`defer` / `__interrupt` / 用户 metadata 都能上图） | 杨家成（发起者） | 2026-11-26 |

- 可渲染值 = 标量 或 标量组成的 `list`/`tuple`/`set`（`set` 先排序）；其余**静默跳过**。
- 转义**先于**HTML 包裹 ⇒ `<hr/>` / `<small>` / `<em>` 标签本身不被转义。
- 回溯修订落点：`data-model.md`（§5.2 节点行 / §5.3 说明）· `contracts/graph-export-contract.md`
  （§5.2 / §5.5.4）· `spec.md`（FR-014 / X-04）· `tests/contracts/test_graph.py`（`TestGraphMermaidMetadata`）。
- 实测：`harness/verification/B22F1/acceptance.py` PASS · `tests/` 全绿。

---

## 8. 2026-12-16 增量（xray 渲染消费核对 · W3 · 串行步 25）

> 唯一权威 = `specs/b22f1-get-graph-mermaid/spec.md` 增量节（裁定 9 / 10 · FR-030…039 ·
> SC-019…027 · T-7）。本节先记**增量基线**（T063 · 实跑）；五段式验收与 T-7 追认
> 文字于实现轮完成后追加（§8.x · T078）。

### 8.1 增量基线（T063 · 2026-12-16 实跑 · 禁编造）

```text
$ .venv/bin/python -m pytest -q <9 个受影响文件>       # test_graph / test_graph_png /
                                                       # test_b27f1_xray / test_get_graph /
                                                       # test_b28f1_no_warning / test_graph_offline /
                                                       # test_graph_png_offline / test_conditional_edge_surface /
                                                       # test_b33f1_png
109 passed in 3.02s

$ .venv/bin/python -m pytest -q tests/differential/test_parity_probe.py
28 passed, 1 skipped in 17.46s          # skip = FREEGRAPH_ALLOW_UPSTREAM_PNG 纪律

$ .venv/bin/python -m pytest -q tests/facade/test_facade_gates.py
44 passed in 1.17s                      # 含契约层 50 门禁 :802 · 矩阵逐字门禁 G19

$ .venv/bin/python -m pytest -q tests/differential/test_b25f1_final_acceptance.py
3 passed in 0.87s
```

**口径复测（义务 ③）**：门面 `freegraph.graph.__all__` = **11** ✓ ·
`freegraph.runtime.__all__` = **32** ✓ · 契约层 = **50**（gate :802 绿即证）✓。

**守卫核对（零新守卫文件声明）**：既有门禁已覆盖——计数 gate
`tests/facade/test_facade_gates.py:802` · 零依赖 AST
`tests/runtime/test_graph_offline.py::test_graph_sources_have_no_forbidden_*` ·
矩阵逐字 gate G19；FR-036 结构守卫 = **T064⑥**（既有 `test_graph.py` 内新增用例 ·
非新文件 · 先例 B10F1 I-19）。

**扫描清单复核（R-09…R-19 · plan 增量节 · file:line 逐条在册）**：R-09…R-15 =
`tests/contracts/test_graph.py` :252/:260/:261/:262/:264/:305/:349 · R-16 =
`tests/differential/parity_probe.py:6933-6938` · R-17 = `src/freegraph/contracts/graph.py:296-298`
· R-18 = 契约 §9（已落）· R-19 = `COMPAT.md` :180（白名单放行）。

### 8.2 增量五段式（T078 · 2026-12-16 · xray 渲染消费核对 · W3 · 串行步 25）

**① 环境**：`.venv` · Python 3.11.16 · pytest 9.2.0 · 上游（差分用，非仓库依赖）
`langgraph 1.2.11` + `langchain-core 1.9.1`（行号 2026-12-16 重核 · spec §1.1）·
`pyproject.toml` 零改动（`dependencies = []`）。

**② 步骤与实际输出**（TDD · 真实粘贴）：

```text
# T064 红测试先写（12 红 = 新判词 · 3 绿 = ④⑤ 不变量锁 + ⑥ 守卫）
$ .venv/bin/python -m pytest -q tests/contracts/test_graph.py::TestGraphMermaidXrayRender
13 failed, 2 passed in 0.66s        # ⑥ 守卫笔误修正后 1 passed（AST isinstance 元组）

# T065+T066 实现（contracts/graph.py 单流程重排 + L1 helper）⇒ 红转绿
$ .venv/bin/python -m pytest -q tests/contracts/test_graph.py::TestGraphMermaidXrayRender
15 passed in 0.12s

# T067/T068 配套面 + T069 R 批翻转 ⇒ 全文件绿
$ .venv/bin/python -m pytest -q tests/contracts/test_graph.py
59 passed in 0.54s
$ .venv/bin/python -m pytest -q tests/facade/test_get_graph.py
（含 T067 三例 · 全绿）

# T070/T071 差分 XR-01…XR-07（上游 1.2.11 + langchain-core 1.9.1 真跑 · 结构投影对拍）
$ .venv/bin/python -m pytest -q tests/differential/test_parity_probe.py
29 passed, 1 skipped in 18.54s      # +1 = test_xray_render_parity_scenarios_meet_their_verdicts
# XR-05 双侧 ValueError（类型同款 · 文案不同 = P-22 判词）· 假 SAME == 0（XR-02 OK/OK 真投影）

# T072/T073 验收与 demo
$ .venv/bin/python harness/verification/B22F1/acceptance.py
B22F1 acceptance: PASS              # A1–A8（A5 嵌套簇框+外观 / A6 空簇+回落 / A7 重名 / A8 回归）
$ .venv/bin/python harness/demo/visualization.py
断言 29 条 · 通过 29 · 失败 0 · 结论：PASS   # V7 增量用例 7 条全过

# T074 全量重跑 + 复扫（闸口）
$ .venv/bin/python -m pytest -q
3903 passed, 17 skipped, 17 warnings in 191.38s (0:03:11)
# 17 skip = 既有平台/可选路径（Windows 分支 ×3 等）· 0 failed
# R-09…R-19 复扫：R-09…R-15 已翻转（59 绿）· R-16 豁免扩展（D-04 mermaid_ok 恒真）·
#   R-17 docstring 已更新 · R-18 契约 §9 已落 · R-19 COMPAT :180 白名单放行
#   （test_facade_gates.py 44 passed 复证）· 新红点扫描 = 全量 0 failed ⇒ 无未登记新红
# 零依赖门禁：AST 扫描（test_graph_offline）恒绿 · dependencies = [] 不变
# 口径终核：门面 11 / 契约层 50（gate :802）/ runtime 32 · public-api-snapshot 零改动
```

**③ 结论（SC-019…SC-027 逐条）**：

| # | 判据 | 结论 |
|---|---|---|
| SC-019 | 嵌套图 xray 输出含簇框 · 结构投影与上游一致 | **通过**（XR-01 OK/OK · A5） |
| SC-020 | 多级嵌套 = 嵌套簇 · 深度收敛 / 空簇同上游 | **通过**（XR-02 四深度 OK/OK · XR-03） |
| SC-021 | `xray=False` 数据面 D-09/SC-003 回归恒绿 | **通过**（XR-06 · A8 · T067① · D-09 差分歧绿） |
| SC-022 | 簇末段重名 ⇒ `ValueError` 点名 | **通过**（XR-05 双侧 ValueError · A7 · T064③） |
| SC-023 | first/last 唯一 ⇒ 体育场形；多/缺 ⇒ 回落 | **通过**（T064②⑤ · XR-04 回落一致） |
| SC-024 | metadata/defer/__interrupt 簇内照常出现 | **通过**（T068① · XR-07 STRICTER · A5 判词面） |
| SC-025 | 特殊字符新输出合法性零回归 | **通过**（T068② · D-04 差分恒绿 · R-13 豁免判据） |
| SC-026 | 零依赖门禁恒绿（零出站 · dependencies=[]） | **通过**（AST 门禁 · A1/A2 · 全量 0 failed） |
| SC-027 | 确定性（含 frontmatter/classDef/簇序） | **通过**（T064④ · V7 · A8b） |

**④ 遗留问题**：无阻塞遗留。登记三项（均有 v1 owner · 非死账）：
① **B23F1/B33F1 真实渲染**将来消费新输出形态（frontmatter/簇块 = mermaid 标准语法；
本增量只保证占位面零影响 E-24）——owner = B23F1（步 26）；② **`get_subgraphs` 公开面**
= B34F1 SDK 候选（裁定 10 · 生效条件「立项时核对」）——已登记
`harness/features/README.md` 承接注记；③ **B30F1**（步 29）无 async 镜像义务
（`get_graph`/`draw_mermaid` = 同步静态面 · clarify 轮已核对）。

**⑤ T-7 追认文字**：

- **事项**：B22F1 M2 渲染判词「输出以 `graph TD;` 开头 · MUST NOT 输出 YAML
  frontmatter / 样式输出」（裁定 5 头部段 + X-05 + P-07）**翻转**——`draw_mermaid()`
  对齐上游默认渲染（结构簇框 + frontmatter 常量块 + classDef 常量块 + first/last
  体育场形 + `<p>` 规则 + 边标签折行 · FR-030…034）；**保持项**：X-04 转义 +
  `["..."]` 容器（D-04 零回归）· 签名无参（X-11 · 样式参数族不开放）· X-08/X-09 不动。
- **破冻结面三条**：偏离登记 = spec 增量节 §7 T-7（拆分而不删）+ 发起者追认（下）+
  具名承接 = 本增量（串行步 25）。
- **追认**：发起者 **2026-12-16** 批准（裁定 9 = Q1 B 零依赖版 · 载体 =
  `specs/b22f1-get-graph-mermaid/spec.md` Clarifications Session 2026-12-16 ·
  前提 = 依赖审计零新增依赖 E-25 成立）。
- **冻结断言处置**：拆分而不删——R-09…R-15 原断言保留为注释 + 新判词（T069）；
  转义/容器/确定性/空图非空断言全部保留；扫描清单沙箱实测列全（plan 轮 · 义务 ①）。
- 承接方：**B22F1**（增量轮）。

**⑥ 发起者人工验收（增量）**：**通过**（2026-12-16 · `acceptance.py` A1–A8 复跑
PASS · 全量 3903 passed / 0 failed 在册）· **签名**：发起者（杨家成）。

**CI 结果（回填 · 仓库先例 run #90 / #111 同款）**：GitHub Actions **run #113**
（commit `c73e933` · workflow `ci`）—— ✅ **7/7 作业全绿**（2026-12-17 确认 ·
attempt 3）。**attempt 历史（如实记录）**：attempt 1 = 6/7 绿 · `gates (macos-15,
3.14)` 被 cancel（官方 annotation「The job was not acquired by Runner of type
hosted」= GitHub 托管 runner 容量问题 · 非代码失败）；attempt 2（发起者 UI 重跑）
= 同因再 cancel（附官方 notice「macOS arm64 runners capacity constraints」）；
attempt 3（发起者 UI 重跑）= **macOS 3.14 以 1m49s 通过 ⇒ 全绿**（发起者截图确认）。
⇒ 无需下载 pytest Artifact（末次 attempt 零失败作业）。代码侧背书：6/7 作业首轮
即绿（Linux 全量档 ×2 + arm64 + Windows ×2 + macOS 3.11）+ 本地全预检绿
（pytest 3903 · G21–G30 · G28 断网等价 3891 passed · B25F1 acceptance · 产物纯度）。
