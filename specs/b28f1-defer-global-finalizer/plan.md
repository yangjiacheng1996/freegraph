# Implementation Plan: B28F1 · `defer` 全局 finalizer（`defer=True` 兑现 · 去告警）

**Branch**: `b28f1-defer-global-finalizer` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/b28f1-defer-global-finalizer/spec.md`
（含 clarify 轮 11 项探针 + 本 plan 轮 3 项判别探针 P1–P3 的实测结论）

## Summary

兑现 `add_node(..., defer=True)` 的端到端语义（COMPAT 串行步 16）：defer 节点**不经
普通边常规触发**，仅当「**全图无 pending task**（全图静默）∧ 入边源自其上次消费后已
执行」时**恰好执行一次**；`Send` 直触发例外（立即）；`Command(goto)` 被静默门推迟；
列表边屏障语义保持（某源未跑 ⇒ 永不执行不报错）；`finished` 位双后端承接核验；
移除 `add_node` 的「不兑现」告警；`metadata["defer"]` 保持。

**技术路线（本 plan 的核心裁决 · research R-1 · 发起者 2026-12-12 拍板选项 A）**：
**版本门接线** —— defer 门**零新增通道**，直接复用既有「边触发源版本账本」
（`SchedulerState.versions_seen` / `node_versions` · B7F1 冻结面 · 已 checkpoint）做
门控到期判定；门控是**收敛循环层**的机制（静默 ∧ 到期 ⇒ 追加一轮标准任务轮）。
可观察行为与上游 `langgraph` 1.2.11 逐字一致（14 项实测探针全部映射 · research §8）；
冻结面（B5F1 §8 / B7F1 §5.5 / B14F1·B15F1 载荷 / 裁定 3 / 状态视图单点）**零改动**。

## Technical Context

**Language/Version**: Python 3.11（`.venv` · 仓库既有）

**Primary Dependencies**: 零依赖（`dependencies == []` · SC-008）；对照侧 = `langgraph`
1.2.11（仅 `tests/differential/` 用 · 缺席即 skip）

**Storage**: 无新增（checkpoint 载荷零变更 · 门控状态经既有 `versions_seen` 编码）

**Testing**: pytest（`tests/` 全量回归 + `tests/differential/test_b28f1_*` 差分 +
`tests/persistence/` 承接核验）；验收 = `harness/verification/B28F1/`（五段式 +
fake 轮转录）

**Target Platform**: Linux（CI 全量档）+ 本地 macOS/Linux 开发机

**Project Type**: 图运行内核库（L2 执行内核 + L3 构建器 + L4 承接核验）

**Performance Goals**: 无新增性能面（门控判定 = 既有判定的复用 · 每轮 O(节点数)）

**Constraints**: 零出站 / 零 env / 零依赖变化；冻结面 F-1…F-9（data-model §4）
零改动；TDD 先红后绿；负向守卫先行

**Scale/Scope**: 实现 ~150–250 行（superstep.py 门控 + NodeSpec 字段 + L3 搬运 +
去告警）· 测试 ~450 行 · 文档与注记 ~200 行（低于 ~900 行建议预算 · 版本门路线所致）

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原则 | 判定 | 依据 |
|---|---|---|
| I 零 LangSmith / 零出站 | ✅ | 无新依赖 / 无网络 / 无 env；G28 门禁照旧 |
| II 内核纯净 | ✅ | 仅标准库 + 包内 |
| III 验收契约 | ✅ | `add_node` 签名不变；`harness/demo/target.py` 零涉及 |
| IV 可诊断性 | ✅ | 门控轮走既有 task 定格 / span / stream 路径（I-9）· defer 执行照常可观测 |
| V 人工验收 | ✅ | `harness/verification/B28F1/` 五段式 + fake 轮转录（FR-010） |
| VI 规格驱动 | ✅ | spec → plan → tasks；SC 判据级覆盖由 D-01…D-12 + I-1…I-13 承载 |
| VII 职责边界 | ✅ | 仅内核 runtime + builder；无 freechain 面 |
| VIII 证据纪律 | ✅ | 全部行为断言带实测探针（research §8）；E10 时序表述已按 P3 订正 |
| IX 许可证红线 | ✅ | 零新依赖 |
| X 文档合规 | ✅ | 无新依赖 ⇒ `THIRD_PARTY_NOTICES` 不变；新增源文件带署名头（若产生） |
| XI 上游优先 | ✅ | **SAME 主调**（P-01…P-11 全 SAME · 零偏离）；行为断言全部实测支撑；接线方式属「纯边触发模型内的落地方式」= spec 显式移交 plan 的决策（已拍板） |
| XII 最优设计 | ✅ | 版本账本 = 既有的同语义载体（③ 不造第二份）；既有形态经检验**确已最优**（冻结面零破 + 行为逐字一致） |

### 登记项（**plan 阶段必须如实登记**）

1. **R-3 既有分叉**：线性图 `recursion_limit` 边界值上游 3 / freegraph 2（**无 defer
   亦分叉** · B7F1 §6「上限计执行轮」冻结口径所致）⇒ D-07 按冻结口径断言 + 显式登记
   · MUST NOT 顺手修（越界）· MUST NOT 静默择一。
2. **载体并存**：B5F1 的 `LastValueAfterFinish` / `NamedBarrierValueAfterFinish` 载体
   运行期不实例化（与 B7F4 屏障载体并存先例同款 · 迁移候选归后续治理）⇒
   B5F1 边界注记 / B7F1 §5.5「tentatively」行追加回溯注记（拆分而不删 · FR-010）。
3. **spec 订正**：E10/P-10/FR-004/D-11 的「goto 直触发」表述已按 plan 轮 P3 判别订正
   （goto 实为**静默门推迟** · 2026-12-12 · 拆分而不删）。

### 质量门禁 5 合规执行

人工验证记录落 `harness/verification/B28F1/manual-verification.md`（五段式 + fake 轮
转录 + 真实轮说明）；零出站证据按 G27 口径；acceptance.py 一键验收。

### 设计后复核（Phase 1 后）

见文末「Post-Design Constitution Re-Check」——全部通过（无新增违规）。

## Project Structure

### Documentation (this feature)

```text
specs/b28f1-defer-global-finalizer/
├── plan.md              # 本文件
├── research.md          # Phase 0（R-1…R-8 · §8 探针台账）
├── data-model.md        # Phase 1（实体变更 · 判定式 · 冻结面 F-1…F-9）
├── quickstart.md        # Phase 1（验证指南）
├── contracts/
│   ├── defer-gate-contract.md   # 不变量 I-1…I-13 · 判定式 · join 等价映射
│   └── upstream-parity.md       # P-01…P-11 契约级副本
└── tasks.md             # Phase 2（/speckit.tasks 产出 · 非本命令）
```

### Source Code (repository root)

```text
src/freegraph/
├── _stategraph.py                    # L3：NodeSpec 搬运 defer · 去告警 + 前提注记改写
└── runtime/
    ├── superstep.py                  # L2：NodeSpec.defer 字段 · _determine_triggers 排除 ·
    │                                 #     _defer_gate_due · 两循环接线 · _pending_next
    ├── defer_channels.py             # 零**代码**改动（仅边界注记追加「已兑现」· T025）
    └── __init__.py                   # 零**代码**改动（__all__ 32 不变 · 仅注记追加 · T025）

tests/
├── differential/
│   └── test_b28f1_defer_parity.py    # D-01…D-12 差分场景组（上游缺席 ⇒ skip）
├── contracts/                        # 冻结面负向守卫（先行 · TDD 红）+ 门控不变量
│   └── test_b28f1_contracts.py
├── runtime/                          # 门控单元 / Send·goto / 边缘语义 / 记录守卫
│   ├── test_b28f1_defer_gate.py
│   ├── test_b28f1_send_goto.py
│   ├── test_b28f1_defer_edge.py
│   └── test_b28f1_manual_record_guard.py
├── facade/
│   └── test_b28f1_no_warning.py      # 零告警 + metadata + 渲染回归
└── persistence/                      # SC-005 承接核验复核（双后端 finished 往返）
    └── test_b28f1_finished_roundtrip.py

harness/verification/B28F1/
├── acceptance.py                     # 一键验收（A1…A6）
└── manual-verification.md            # 五段式 + fake 轮转录

文档注记（增量 · 拆分而不删）:
COMPAT.md（B28F1 行 :60 / 步 16 :101 / B7F1 行 :36 / **B6F1 行 :35** /
**API 兼容矩阵 StateGraph 行 :185**）· harness/proposals/立项书.md §4.6 ·
specs/b6f1-stategraph-builder/contracts/upstream-parity.md（X-7）·
specs/b7f4-multisource-join/（X-03）· specs/b7f1-superstep-loop/contracts/
superstep-contract.md（§5.5 tentatively 行）
```

**Structure Decision**: 全部改动落在既有分层（L2 调度 + L3 构建器）；**零新文件**于
`src/`（无新模块的必要 · 门控助点入 `superstep.py` 私有函数族）；差分测试单文件
`test_b28f1_defer_parity.py`（沿用 `tests/differential/` 既有驱动模式）。

## Design Decisions（摘要 · 详版见 [research.md](./research.md)）

| # | 决策 | 结论 |
|---|---|---|
| R-1 | defer 门接线方式 | **版本门**（选项 A · 发起者拍板）：零新增通道 · 复用版本账本 · 循环级门控 |
| R-2 | Send vs goto 时序 | Send = 立即（fanout）· goto = 静默门推迟（P2/P3 判别钉死） |
| R-3 | recursion_limit 计数 | 按 B7F1 冻结口径（执行轮）；既有边界分叉显式登记 · 不归本 feature 修 |
| R-4 | SC-005 核验口径 | 载体层（双后端 finished 往返复核）+ 调度账本层（versions_seen 往返） |
| R-5 | 三入口范围 | `_run_graph_loop` + `run_super_steps` 接门控；`run_super_step` 不接（单轮契约） |
| R-6 | checkpoint next 口径 | `_pending_next` 助点：静默 ∧ 到期 ⇒ next 含 defer 节点（上游同款） |
| R-7 | join 语义承接 | 触发层屏障组 + 静默门 ≡ `NamedBarrierValueAfterFinish` 语义（映射表 = 契约 §3） |
| R-8 | 销账注记落点 | **11** 处增量注记清单（research R-8 表 · 全部拆分而不删 · 含 COMPAT B6F1 行 :35 + StateGraph 行 :185） |

## Work Packages（供 `/speckit.tasks` 展开）

### WP-0 · 负向守卫 + 红测试先行（TDD · FR-009）

* 冻结面负向断言：F-1…F-9 逐项（`runtime.__all__ == 32` / `add_node` 签名 /
  B5F1 §8 类语义抽样 / B7F1 §5.5 收官行为抽样 / 无 defer 图行为基线）；
* defer 语义红测试：I-1…I-12 逐条（此时实现未动 ⇒ 红）；
* 零告警红测试：`warnings.catch_warnings` 捕获数 == 0（当前发告警 ⇒ 红）。

### WP-1 · L3 构建器（去告警 + 搬运）

* `_build_spec()`：`NodeSpec(..., defer=record.defer)` 搬运；
* `add_node`：移除 :1358-1370 `warnings.warn`；前提注释改写为替代依据（COMPAT 设计
  决定 1 + B28F1 行 · 保留历史注记文字 · 拆分而不删）。

### WP-2 · L2 调度器（门控本体 · 核心 WP）

* `NodeSpec` 加 `defer: bool = False`（带缺省 · 位置签名不变 · B9F1/B12F1 先例）；
* `_determine_triggers`：排除 defer 节点（无 defer 图逐字不变）；
* `_defer_gate_due(spec, state)`：判定式 = 契约 §2（复用 `_trigger_groups` /
  `_satisfied_groups` · 零第二套谓词）；
* 两循环接线（`_run_graph_loop` + `run_super_steps`）：静默 ∧ 到期 ⇒ 门控轮；
* `_pending_next` 助点 + **两处** `next_nodes` 计算点替换（:2437 put_step ·
  :2430 interrupt_after · :2332 静态挂起点保持——triggered 非空不走助点 · R-6）。

### WP-3 · `finished` 位双后端承接核验（SC-005 · R-4）

* 载体层：`tests/persistence/` 复核 `(value, finished)` / `(seen, finished)` 双后端
  往返（缺口 ⇒ 登记 + 追认增量补齐）；
* 账本层：defer + interrupt/resume 场景内 `versions_seen` 往返断言（D-05 承载）。

### WP-4 · 差分场景组（D-01…D-12）

* `tests/differential/test_b28f1_defer_parity.py`（前缀纪律 · 上游缺席 ⇒ skip）；
* D-07 判词附加 R-3 登记；D-10/D-11 承载 R-2 时序判词。

### WP-5 · 边缘语义测试（FR-008）

* interrupt/resume（E6）· time-travel 回放（E11）· recursion_limit（E5 · 冻结口径）·
  streaming 各档可见性（E7）——逐场景与上游对齐或显式登记。

### WP-6 · 文档与销账注记（FR-006/FR-010 · R-8 清单）

* COMPAT B28F1 行 / 步 16 / B7F1 行 / **B6F1 行（defer 项提前销账）** /
  **API 兼容矩阵 StateGraph 行（defer 销账）**销账；B6F1 X-7 / B7F4 X-03 销账注记；
  立项书 §4.6 第三条历史注记；B7F1 契约 §5.5「tentatively」回溯注记；
  `defer_channels.py` / `runtime/__init__.py` 边界注记「已兑现」。

### WP-7 · 验收（FR-010）

* `harness/verification/B28F1/acceptance.py`（A1…A6 汇总）+ `manual-verification.md`
  五段式 + fake 轮转录；全量回归零回退确认。

### 实施顺序（关键路径）

```
WP-0（红）→ WP-2（门控本体：字段 → 排除/判定式 → 两循环 → next 口径）
→ WP-1（去告警；L3 搬运仅依赖「字段」步 · 可与门控本体并行）
→ WP-3/WP-4/WP-5（测试转绿）→ WP-6（注记）→ WP-7（验收）
（任务级顺序以 tasks.md Phase 2 为准：T005 字段 → T006 搬运 ∥ T007–T009）
```

## Green Baseline & Red List

* **Green Baseline**（实现前全量回归 · 宪法 v1.11.0 预登记 · 2026-12-12 实测）：
  **3298 passed, 9 skipped**（161.49s · `.venv/bin/python -m pytest tests/ -q` ·
  9 skip 均为 Windows 分支档）⇒ 实现后全量回归 MUST ≥ 该基线且零回退。
* **Red List**（WP-0 预期先红清单 · 实现后必须全绿）：
  ① defer 常规触发排除（I-1）② 静默门一次（I-2）③ 无源永不执行（I-3）
  ④ Send 独立计数（I-4）⑤ goto 推迟（I-5）⑥ 屏障+defer（I-6）⑦ 门控轮计数（I-7）
  ⑧ next 口径（I-8）⑨ 零告警（I-10）。⚠️ 冻结面负向（I-13）为**恒绿守卫**
  （断言「现状不变」· 实现前后均绿 · 见 tasks RED-3 口径）⇒ **不在**先红清单。

## Risks & Mitigations

| # | 风险 | 缓解 |
|---|---|---|
| KR-1 | 门控轮与 `_finish_phase` 时序交互（收官先于门控轮 ⇒ 二次收官幂等） | I-2/I-12 断言 + 全量回归；收官本体零改动（F-2） |
| KR-2 | `next_nodes` 口径变更波及 B10F1/B13F1/B16F1 checkpoint 断言 | `_pending_next` 对无 defer 图与 `_determine_triggers` 逐字相等（I-11）+ 既有断言零回退 |
| KR-3 | suppresses_static 与门控组的交互（Send 抑制静态边后门控判据） | 门控复用 `_trigger_groups`（抑制逻辑自动继承）；D-10 差分钉死 |
| KR-4 | D-07 边界计数分叉被误读为 defer 引入 | R-3 显式登记（无 defer 亦分叉）· 判词「冻结口径 + 既有分叉」 |
| KR-5 | B15F1 承接核验发现缺口 | FR-005 既定处置：登记 + 追认增量（拆分而不删）· 不阻塞主路径 |
| KR-6 | update_state（B16F1）后 defer 节点续跑语义未覆盖 | WP-5 增补场景（回放/续跑后门控账本一致性）；差分纪律兜底 |

## Verification Plan

1. `pytest tests/ -q` 全量零回退（对照 Green Baseline）；
2. `pytest tests/differential/ -k b28f1 -q` 差分 D-01…D-12 全过（或上游缺席 skip）；
3. `harness/verification/B28F1/acceptance.py` 全过（A1…A6）；
4. quickstart.md §1 冒烟脚本逐条通过；
5. 人工验证记录五段式 + fake 轮转录落盘（门禁 5）。

## Complexity Tracking

无宪法违规（Constitution Check 全 ✅）⇒ 本节省略。

## Post-Design Constitution Re-Check

Phase 1 设计完成后复核（2026-12-12）：

* 原则 XI：P-01…P-11 全 SAME · 偏离登记为空 · 行为断言全部实测支撑 ✅；
* 原则 XII：版本门 = 既有同语义载体（③）；既有形态经检验确已最优（写明理由 =
  research R-1 Rationale 1–5）✅；
* 原则 VI：SC-001…SC-008 全部挂接可判定任务（WP-0…WP-7 承载 · SC↔WP 映射：
  SC-001→WP-4/D-01 · SC-002→WP-4/D-02 · SC-003→WP-4/D-10 · SC-004→WP-0/WP-1 ·
  SC-005→WP-3 · SC-006→WP-5 · SC-007→WP-0 负向 + 全量回归 · SC-008→quickstart §6）✅；
* 冻结面：F-1…F-9 零改动（负向守卫先行）✅。

**结论：无违规 · 无需 Complexity Tracking 豁免。**

## Downstream Handoff（本 feature → 下游）

* **B6F1**（步 19）：「defer=True 兑现（去告警）」项**提前销账**（注记落 R-8 清单）；
* **B25F1**：最终验收覆盖 defer（只做跨 feature 复验 · 不重复实现）；
* **B30F1**（defer × async）：版本门助点（`_defer_gate_due` / `_pending_next`）为
  async 循环的复用点；
* **后续治理**：B5F1 载体与版本门的「迁移候选」登记维持（与 B7F4 屏障同款 · 非 v2）。

## 完成判据

- [ ] WP-0 红测试全部转绿（I-1…I-13）
- [ ] 全量回归零回退（对照 Green Baseline）
- [ ] D-01…D-12 差分全过（或上游缺席 skip · 判词登记）
- [ ] SC-001…SC-008 逐条可判定通过
- [ ] `harness/verification/B28F1/` 落盘（acceptance.py + 五段式 + fake 轮转录）
- [ ] R-8 销账注记 **11 处**全部落盘（拆分而不删 · 含 COMPAT B6F1 行 :35 + StateGraph 行 :185）
- [ ] 零依赖 / 零出站 / 零 env / `runtime.__all__` 32 不变
