# B6F1 · `StateGraph` 构建器 · 人工验证记录

## 1. 验证环境

| 项 | 实际值 |
|---|---|
| 仓库 | `freegraph`（`/home/ctyun/workspace/github/freegraph`） |
| 平台 | Linux x86_64 |
| Python | CPython **3.11.16**（`.venv/bin/python`） |
| 上游差分 | `langgraph 1.2.11`（开发期依赖，未进入发行面） |
| 日期 | 2026-11-15 |

## 2. 验证步骤

1. `.venv/bin/python -m pytest -q`
2. `.venv/bin/python -m coverage run --source=freegraph._stategraph -m pytest -q tests/facade/test_stategraph_builder.py tests/facade/test_stategraph_validation.py tests/facade/test_stategraph_spec.py`
3. `.venv/bin/python -m coverage report -m`
4. `.venv/bin/python harness/verification/B6F1/acceptance.py`（覆盖 quickstart §2–§5 的建图 / path_map / 错误 / 链式 / 纯净性场景）
5. `.venv/bin/python harness/scripts/diff_parity.py -k builder`
6. 门禁：`gate_G21_dependencies.py` / `gate_G24_config_layer.py` / `gate_G25_import_graph.py --registry specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md` / `gate_G26_network_static.py` / `gate_G27_zero_egress.py` / `gate_G29_contract_carrier.py` / `gate_G30_attribution.py`
7. `.venv/bin/python -m pytest -q tests/facade/test_facade_gates.py tests/gates/test_gates.py`（G17 / G18 / G19 等 facade 门禁）
8. `.venv/bin/python -m pytest -q tests/facade/test_api_snapshot.py`（公开 API 快照）
9. `git diff --exit-code -- harness/demo/target.py`
10. `.venv/bin/python harness/demo/graph_core.py`（记录退出码）

## 3. 实际输出

| # | 命令 / 判据 | 实际输出 |
|---|---|---|
| 1 | 全量回归 | **1323 passed, 4 skipped in 60.24s**；4 个 skip 均为既有环境门禁（C8 待 B8F1 / mypy 未安装 / 快照更新开关未开 / Windows 专属） |
| 2–3 | `_stategraph.py` 覆盖率 | **227 statements / 0 missed / 100%**（行覆盖率 100%） |
| 4 | 一键验收 | **共 40 条断言 · 失败 0 条 · `B6F1 acceptance: PASS`** |
| 5 | builder 差分 | **25 / 25 符合判词**（D-50…D-74；含 STRICTER 与 DIFF 登记项） |
| 6 | G21 / G24 / G25 / G26 / G27 / G29 / G30 | 全部 `PASS`（退出码 0）；G27：框架出站 **0**、用户出站 2 条记录在案不判失败 |
| 7 | facade / 架构门禁 | **77 passed**（G17 / G18 / G19 等） |
| 8 | 公开 API 快照 | **15 passed, 1 skipped**（skip = 未开启 `--update-api-snapshot`，属预期） |
| 9 | `harness/demo/target.py` diff | **空**（退出码 0） |
| 10 | `harness/demo/graph_core.py` | 退出码 **2**（`ENV_NOT_READY` · compile / invoke 仍归 B7F2 / B7F3；**不是**本 feature 失败） |

## 4. 结论

- **SC-001…SC-015** 均由 pytest / 差分 / acceptance 覆盖；构建器在 `target.py:142-155` 的建图段原样可用。
- 构建器**不执行**节点 / 路由 / 归约器；两次 `_build_spec()` 结构等价且快照相互独立。
- `_BuilderSpec` 已按冻结字段产出（含 `_ConditionalEdgeSpec.branch`），可机械适配 B7F1 的 `GraphSpec` / `NodeSpec`。
- 空节点表、未知端点、保留名 / 保留字符、非法 `path_map`、多源错误、schema 错误等均在构建期显式失败。
- G22「场景②」的**运行期**最小图断言**未在本 feature 点亮**，承接 **B7F3**（H-7 · 裁定 11）。

## 5. 遗留问题

| # | 遗留项 | 承接方 / 说明 |
|---|---|---|
| 1 | G22 场景② 运行期最小图断言 | **B7F3**（本 feature 只交付建图；不新增门禁编号） |
| 2 | `harness/demo/graph_core.py` 退出码 2 | **B7F2 / B7F3**（compile / invoke 未就绪；属预期） |
| 3 | EV-1a / EV-1b / EV-1c 的发起者追认 | ✅ **已追认（2026-11-15）**（见 §7） |
| 4 | 真实模型轮 / fake 模型端到端轮 | **B25F1**（M4 双跑验收） |

## 6. 质量门禁分阶段落地登记（EV-1）

| # | 被偏离的门禁部分 | 不可达成根因 | 承接方 / 里程碑 | 本 feature 的替代判据 |
|---|---|---|---|---|
| **EV-1a** | 门禁 3 的「`target.py` 原样可跑」 | 需要 `compile()` / `invoke()` / 路由 / 图导出 | B7F2 / B7F3 / B8F1 / B22F1 / B23F1（M2 六项齐备）· 最终双跑 B25F1（M4） | 只判 `target.py:142-155` 建图段原样可执行；`target.py` diff 为空 |
| **EV-1b** | 门禁 4 的「fake 模型跑通验收基线一轮」 | 无 `invoke()`，图不可执行 | B25F1（M4） | L3 构建器单测 + builder 差分探针替代；未写永久红 CI |
| **EV-1c** | 门禁 5 + 原则 V 的「真实模型一轮」 | 无 `invoke()`，无法跑真实模型轮 | B25F1（M4） | 人工验证记录照常五段式；真实模型轮具名承接 B25F1 |

> **发起者追认**：EV-1a / EV-1b / EV-1c 合并为一次发起者追认；已按发起者「人工验收通过，授权收尾签字」的指示确认（见 §7）。

## 7. 追认文字（已签字 · 2026-11-15）

> 本人已确认 B6F1 的人工验收结果（一键验收 **40 条断言全绿**、全量 pytest **1323 passed / 4 skipped**、
> `_stategraph.py` 覆盖率 **100%**、builder 差分 **25/25**），并追认本 feature 的
> **EV-1a / EV-1b / EV-1c** 分阶段落地：门禁 3 的端到端部分承接 B7F2 / B7F3 / B8F1 / B22F1 / B23F1，
> 门禁 4 / 5 的 fake 轮与真实模型轮承接 B25F1（M4）。判据未放宽，红线照常执行。

**发起者签字 / 日期**：杨家成 · **2026-11-15**

---

## 追加追认（2026-11-26 · 上游对齐批次 P4 · 3 个「一行糖」交付）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| 回溯修订 **Q9 / 裁定 9**：`set_entry_point` / `set_conditional_entry_point` / `set_finish_point` **交付为上游同款一行糖**；`add_sequence` / `set_node_defaults` **保持显式桩** | 同意（补齐零收益损失、消除上游经验用户的迁移坑） | 杨家成（发起者） | 2026-11-26 |

- **新增能力（逐点等价，已可判定）**：
  - `set_entry_point(key)` ≡ `add_edge(START, key)`（上游 `state.py:1079-1090`）
  - `set_finish_point(key)` ≡ `add_edge(key, END)`（上游 `:1116-1127`）
  - `set_conditional_entry_point(path, path_map=None)` ≡ `add_conditional_edges(START, path, path_map)`（上游 `:1092-1114`）
- **仍为桩（理由）**：`add_sequence`（组合糖 · 可讨论）· `set_node_defaults`（设的是
  `retry_policy` / `cache_policy` / `error_handler` / `timeout`，本版**没有这些节点策略**
  ⇒ 不得假装实现）。
- **破冻结面的处置**：**既有断言一条不删 ⇒ 拆分而不删**——原「5 个方法抛 `NotImplementedError`」
  的断言保留，其中 3 个改判「已交付且与显式写法逐点等价」，另 2 个继续断言「抛 `NotImplementedError`」。
- **回溯修订落点**：`spec.md`（Q9 / Out of Scope / Assumptions ④ / Key Entities）· `plan.md`（DD-12）·
  `data-model.md` · `specs/b2f2-public-api-facade/contracts/{facade-api,architecture-gates}.md`。
- **实测**：`tests/facade/` 全绿（含新增 `TestEntryFinishPointSugar`）· `tests/` **2497 passed / 9 skipped**。

---

## 追加追认（2026-11-26 · 上游对齐批次 P4 · `defer` 静默问题 + v2 归档）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| `add_node(..., defer=True)` 在 v1 **只接受不兑现** ⇒ **`warnings.warn`**（MUST NOT 静默）；`defer` 运行期语义**归档 v2**（立项书 §4.6），关键字与 `metadata["defer"]` 标记保留 | 同意 | 杨家成（发起者） | 2026-11-26 |

- **为什么不兑现**：上游把 defer 节点的**入边路由通道**换成 `LastValueAfterFinish`（`state.py:1525-1530`）
  + 循环的**收官阶段**调 `finish()`（`_algo.py:338`）⇒ 需同时改 **B5F1 / B7F1 / B14F1 / B15F1**
  （+ B7F4 屏障变体）⇒ 约 1 个 feature（M 档）。
- **若最终永不兑现**：正确做法是**从签名删除 `defer`**（让 `TypeError` 早炸）——**留着接受却沉默最差**。
- 实测：`tests/facade/test_stategraph_builder.py`（`pytest.warns` 两条）· `tests/` 全绿。

---

## 增量审计轮记录（2026-12-13 · B6F1 合并销账与完整性审计轮 · tasks T066…T069 / IF-5…IF-8）

> 承接义务 ② 现状核对：验收判据面与现状一致 · **无腐烂**。上方 P4 追认块为 2026-11-26
> 历史记录（拆分而不删）——其中「`defer` v1 只接受不兑现 · `warnings.warn` · v2 归档」已被
> **B28F1（2026-12-12）取代**：defer 运行期语义已兑现（全局静默门 · 版本门接线）· 告警已移除 · X-7 已销账。

| # | 核对项 | 结果（2026-12-13 实测） |
|---|---|---|
| 1 | `acceptance.py` 复跑 | **40 条断言 · 失败 0 条 · `B6F1 acceptance: PASS`** |
| 2 | 基线一致性 | 本文档主体记录为 2026-11-15 基线轮；基线未引用「门面 7 / 契约层 31」等旧公开面计数 ⇒ 无腐烂 · 无需修正 |
| 3 | 现行口径（承接义务 ③） | 门面 **10**（`src/freegraph/graph.py` `__all__` 实测）/ 契约层 **38**（B29F1 31→38）/ runtime **32** —— 本 feature 文档引用公开面时按现行口径 |
| 4 | 差分复跑（T067） | `pytest tests/differential/test_parity_probe.py -k builder` = **1 passed**（D-50…D-73 判词按 upstream-parity §3 重判 · 上游 `langgraph 1.2.11` 在场） |
| 5 | 审计测试化（T068） | `tests/facade/test_stategraph_audit.py` = **24 passed**（spec 增量节 §2 B1…B9 取证点 · FR-022…FR-027 锚点 · 零漂移验证） |
| 6 | quickstart §9 快速命令 | `test_b29f1_builder` **19 passed** · `TestEntryFinishPointSugar` **3 passed** · `test_b28f1_no_warning` **4 passed** · `tests/gates` **43 passed** |
| 7 | 全量回归（T069） | **3577 passed · 9 skipped · 16 warnings（203.96s · 2026-12-13）** = 基线 3553 + 新增审计测试 24（只增不减 ✓ · 零回归） |

## 人工验收确认（2026-12-13 · 增量审计轮 · Phase 12 收尾）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| `acceptance.py` 一键验收（发起者执行并确认） | **共 40 条断言 · 失败 0 条 · `B6F1 acceptance: PASS`** —— **人工验收通过** | 杨家成（发起者） | 2026-12-13 |

> Phase 12 = 文档 / 测试同步义务（裁定 16 · 无新判据 · 无破冻结面）⇒ 无需新追认；
> EV-1 追认维持 2026-11-15 签署。B6F1（串行步 19）至此**全链路闭环**；下一棒 = 步 20 B31F1。
