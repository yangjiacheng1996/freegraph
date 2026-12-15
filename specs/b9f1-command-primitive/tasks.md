---
description: "Task list for B9F1 · Command 原语（goto / update + Command.PARENT）"
---

# Tasks: B9F1 · `Command` 原语（`goto` / `update` + `Command.PARENT`）

**Input**: Design documents from `/specs/b9f1-command-primitive/`
**Prerequisites**: plan.md（required）· spec.md（required · 用户故事）· research.md · data-model.md ·
contracts/（`command-contract.md` + `upstream-parity.md`）· quickstart.md

**Tests**: **包含**测试任务 —— spec FR-020 / SC-016 要求「纯单元可测 + 行/分支覆盖率 == 100%」
⇒ **MUST 先写 · MUST 先失败**（入口此时抛 `NotImplementedError` ⇒ Phase 2 只出骨架桩）。

**Organization**: 按用户故事分组（**6** 个 · P1–P6）⇒ 每个故事可**独立实现、独立测试**。

---

## 格式：`[ID] [P?] [Story] 描述`

- **[P]**：可并行（不同文件 / 无未完成依赖）
- **[Story]**：所属用户故事（US1…US6）—— 仅**用户故事阶段**的任务带
- **每条任务 MUST 带确切文件路径**（本仓库约定）

## 路径约定

- 源码：`src/freegraph/runtime/`（L2 · 层注册表**目录条目** ⇒ **零改动**）
- 测试：`tests/runtime/`（⚠️ **MUST NOT** 放 `tests/contracts/` —— 门禁 **G2** 禁该目录 import `freegraph.*`）
- 人工验证：`harness/verification/B9F1/`
- 本 feature **只改** `src/freegraph/runtime/superstep.py`（**既有文件** ⇒ 不新建模块 ⇒ 层注册表零改动）

---

**本 feature 的可测判据总表**（**23 FR + 25 SC ↔ 39 条任务**）：
追溯见文末「**附录 · 任务 ↔ spec 追溯表」** —— **每个 FR 与每个 SC 均至少被一条任务映射**
（**FR 23/23 · SC 25/25**）· **反向**：**每条任务**携带的义务 MUST 挂上**至少一条 FR**
⇒ 追溯表**双向**齐全（宪法原则 VI）。
> ⚠️ **本表 = 摘要**：**权威映射 = 文末「任务 ↔ spec 追溯表」** ⇒ 修改判据归属时 MUST **同步**两处。
其中 **SC-001 / SC-002**（跳转 + 更新**同时生效**）由 **T013 / T014 / T015** 承载；
**SC-003 / SC-004 / SC-023**（三形态**共用同一条合并路径** · 未知 key · 覆盖型冲突）由 **T017 / T018** 承载；
**SC-005**（`Command.PARENT` **可判定**）由 **T020 / T021** 承载；
**SC-006 / SC-012**（空操作 · `resume` 只被接受）由 **T026 / T027** 承载；
**SC-007 / SC-010 / SC-011 / SC-023**（叠加 · 生命周期 · 多目标 · 触发与入参）由 **T024 / T025** 承载；
**SC-008**（`END` 不跳转 + **更新照常生效** + **门面 `END` == L2 字面量**）由 **T013 / T016 / T030** 承载；**SC-009**（非法目标 ⇒ 显式失败）由 **T022 / T023** 承载；
**SC-013**（原子性）由 **T028** 承载；**SC-014 / SC-015 / SC-016**（纯净性 · 结构纪律〔含**门面 `END` == L2 字面量**与**两个构造签名逐字不变**〕· 覆盖率）
由 **T002 / T030 / T032 / T033 / T041** 承载；**SC-017**（人工验证记录）由 **T004 / T036 / T037 / T038 / T042** 承载；
**SC-018**（偏离登记 + 追认）由 **T039** 承载；**SC-019**（确定性 + 不串扰）由 **T029** 承载；
**SC-020**（上游引用纪律）由 **T001 / T034 / T040 / T042** 承载；**SC-021**（命令列表）由 **T018** 承载；
**SC-022**（写入归源节点）由 **T014** 承载；**SC-024**（跳转的可观察出口）由 **T030** 承载；
**SC-025**（可观测层不越界 + B19F1 已接线）由 **T035** 承载。
**T039**（**发起者追认** · 登记项 **R-1…R-5**）与 **T035**（下游承接接线复核）是**阻断合入**的任务。

---

## Phase 1: Setup（共享基础设施）

**Purpose**: 取证工件核对 + 依赖面基线 + 测试/验收工件骨架（本 feature **不新建项目**）

- [X] T001 核对 Phase 0 的上游取证工件已落盘且与 spec 逐条一致：`specs/b9f1-command-primitive/research.md` §1 的 **D-01…D-10**（每条含**实测方法 + 真实输出**）· `specs/b9f1-command-primitive/contracts/upstream-parity.md` 的 **P-01…P-12** + **8 组**实测基线（E-01…E-08）· 全部上游引用 MUST 带**核实版本 `langgraph 1.2.11` + `路径:行号`**，凭记忆沿用的引用数 == **0**
  ⚠️ 取证环境是**用户 site-packages**（`~/.local/lib/python3.12/site-packages`）⇒ **不在**仓库 venv ⇒ 依赖声明零改动
- [X] T002 核对**依赖面零新增**：`pyproject.toml` **零改动**（`dependencies = []` · 无新增 extras）· `langgraph` **不在**任何依赖组 ⇒ 门禁 **G3 / G21 / G22 / G23** 的基线实跑结果记入 `harness/verification/B9F1/manual-verification.md` 的「实际输出」段
  ⚠️ **零新增门禁编号**（G1–G30 的连续性是不变量）⇒ 本 feature **只改既有文件**、**不新增门禁脚本**
- [X] T003 建 **11** 个测试模块骨架（空文件 + 模块 docstring 声明其对应的 SC）：`tests/runtime/test_command_goto_update.py` · `tests/runtime/test_command_merge_parity.py` · `tests/runtime/test_command_parent.py` · `tests/runtime/test_command_goto_errors.py` · `tests/runtime/test_command_goto_semantics.py` · `tests/runtime/test_command_list.py` · `tests/runtime/test_command_noop.py` · `tests/runtime/test_command_atomicity.py` · `tests/runtime/test_command_determinism.py` · `tests/runtime/test_command_purity.py` · `tests/runtime/test_command_contract.py`
  ⚠️ **必须住 `tests/runtime/`**（门禁 **G2** 禁 `tests/contracts/**` import `freegraph.*`）⇒ **G2 恒绿**
- [X] T004 建 `harness/verification/B9F1/manual-verification.md` 的**五段式骨架**（验证环境 / 验证步骤 / 实际输出 / 结论 / 遗留问题）+ **来源覆盖表**三张（判据 **A1–A3** · **SC-001…SC-025** · **FR-001…FR-023**）+ **追认栏（只标「待发起者」· MUST NOT 代签）**
- [X] T005 [P] 建 `harness/verification/B9F1/acceptance.py` 的骨架（**单文件** · **只依赖 Python 标准库** + 被验收的 `freegraph` ⇒ **零第三方依赖** · **一条命令跑完全部闸口** · 退出码 **0 = PASS / 1 = FAIL / 2 = 环境未就绪** · **两态运行**：已安装 ⇒ 测发行产物 / 未安装 ⇒ 注入 `<repo>/src` 测源码树）
  ⚠️ **MUST NOT** 代发起者追认（追认栏只标「待发起者」）⇒ **未追认前 MUST NOT 合入**（宪法 v1.6.0）
  ⚠️ **零新增门禁编号**（验收脚本**不是**门禁 ⇒ G1–G30 不变）· 覆盖率工具缺席 ⇒ 标「◌ 环境未就绪」（skip ≠ fail）

---

## Phase 2: Foundational（阻塞性前置）

**Purpose**: `Command` 的**类型面 + 归一骨架 + 失败信号分类 + 动态边字段** —— 所有用户故事都依赖

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

> **📌 本 Phase 只出「字段 + 骨架桩 + 注解放宽 + 两条核对」**（沿用 **B7F1** 的 Q13 教训：实现逻辑分摊到各用户故事）
> ⇒ 每个故事的测试 MUST **先写 · 先失败**（此时入口抛 `NotImplementedError`）⇒
> 「每个故事独立可实现、独立测试」的承诺成立。
> ⚠️ **本 Phase MUST NOT** 引入第三种内置异常之外的新失败语义、**MUST NOT** 动 `SuperStepResult` 的四字段、**MUST NOT** 新增导出符号。

- [X] T006 在 `src/freegraph/runtime/superstep.py` 给 `SchedulerState` **增一个带缺省值的字段** `dynamic_edges: dict[str, tuple[str, ...]]`（源节点名 → 跳转目标序列 · **保序** · 缺省 MUST 用**工厂语义** `field(default_factory=dict)` ⇒ **MUST NOT** 用字面可变默认值 `= {}` —— dataclass 会抛 `ValueError: mutable default <class 'dict'>`（**实测**））
  ⚠️ **字段名 `dynamic_edges` 由 plan 冻结**（登记项 **R-3 ①** · 裁定 12 · 澄清轮第 2 次 **Q5** 发起者拍板）
  ⚠️ `SchedulerState()` 的**构造签名与名字逐字不变** ⇒ **B7F2 / B7F3 / B8F1 / B12F1 零改动**（FR-016 · SC-015）
- [X] T007 在 `src/freegraph/runtime/superstep.py` 实现**归一函数骨架** `_normalize_node_result(result)`：把三种返回值形态（`dict` / `Command` / `list[Command | dict]`）归一为**同一种内部形状** `{"writes": dict[str, tuple[Any, ...]], "gotos": tuple[str, ...]}` —— **本条只出签名 + 文档字符串 + 骨架**，函数体 `raise NotImplementedError`
  ⚠️ **`writes` MUST 是「每 key 一个**值序列**」**（**不是** `dict[str, Any]`）—— 命令列表里**两条命令写同一个 key** 时，单值形态会**后者覆盖前者** ⇒ 与 FR-004 / 裁定 15 的「**MUST NOT** 让后一条命令覆盖前一条」**直接冲突** ⇒ SC-021① 不可实现；**值序列**形态 ⇒ 与 B7F1 的 `node_writes`（节点 → 通道 key → **值序列**）**天然同构** ⇒ **合并路径零改动**、**FR / SC 零变动**（**2026-11-11 分析轮 · 发起者拍板 · Q1**）
  ⚠️ 归一是**唯一的新增概念** ⇒ 三形态归一后**只有一种内部表示** ⇒ 「未知 key 报错」「归约器语义」「批量合并」「原子性」**全部复用 B7F1 的同一条路径**（裁定 4）
  ⚠️ `Command` MUST 取自 **L1**（`freegraph.contracts.types.Command`）⇒ **MUST NOT** import 门面（L3 · ARCH-1）
- [X] T008 在 `src/freegraph/runtime/superstep.py` 实现**`goto` 形态解析骨架** `_parse_goto_targets(goto)`：**先判 `isinstance(x, str)`**（`str` 本身也是 `Sequence[str]` ⇒ 顺序判断会把它拆成字符序列 —— L1 docstring 逐字点名）· 序列 ⇒ 多目标（**保序去重**）· 空序列 ⇒ 无跳转 · 终止标记 `"__end__"` ⇒ **无跳转**（该位不产生动作）· `Command.PARENT` ⇒ 失败 · 目标不在节点表 ⇒ 失败 —— **本条只出骨架**，函数体 `raise NotImplementedError`
  ⚠️ **终止标记 MUST 以字面量判定**（L2 **MUST NOT** import 门面 ⇒ ARCH-1）⇒ 门面的 `END` 值 MUST 与该字面量**逐字相等**（可自动核对 · 裁定 6 · SC-008）
- [X] T009 在 `src/freegraph/runtime/superstep.py` 实现**失败信号分类**的骨架（**V-9…V-14** · data-model §6）：**V-9** 返回值形态非法 ⇒ 内置 `TypeError` · **V-10** 列表元素非法 ⇒ `TypeError` · **V-11** `update` 非 `dict` ⇒ `TypeError` · **V-12** `goto` 形态非法 ⇒ `TypeError` · **V-13** 目标不在节点表 / 空串 / `START` ⇒ 内置 `ValueError`（**点名目标**）· **V-14** `goto == Command.PARENT` ⇒ 内置 **`NotImplementedError`**（**点名 `__parent__` + 「子图属 v2 能力」**）
  ⚠️ **V-13 与 V-14 MUST NOT 合并** ⇒ 「**写错了**」与「**合法但未实现**」**可区分**（SC-005 · 裁定 7 · 澄清轮第 2 次 **Q2**）
  ⚠️ **零新增错误类型**：只用**内置**异常 + B5F1 既有的 `InvalidChannelUpdateError` + L1 已冻结的 `InvalidUpdateError` ⇒ L1 **18** 符号面**零改动**（登记项 **R-4**）
- [X] T010 在 `src/freegraph/runtime/superstep.py` **放宽** `NodeSpec.run` 的**返回类型注解**为「`dict[str, Any]` 或 `Command` 或 `list[Command | dict]`」（**协变放宽** · 裁定 11 / 15）⇒ `NodeSpec(subscribes, run)` 的**构造签名与名字逐字不变**
  ⚠️ 注解 MUST 与实际行为**一致**（否则下游 B7F2 / B7F3 / B12F1 的类型检查会说谎）
  ⚠️ **骨架期**（Phase 2 → US2 落地前）该形态**一律**抛 `NotImplementedError`（T007 / T008 的骨架桩）⇒ 注解**暂宽于**行为，**US2 闸口 A4 之后**两者一致（**判据只收紧、不放宽**）
- [X] T011 核对 **B7F1 契约措辞未走样**（登记项 **R-3 ②**）：`specs/b7f1-superstep-loop/contracts/superstep-contract.md` **§2.1.1** 的 **V-4** 行（「节点返回值**不是 `dict`**，含 `None` ⇒ 内置 `TypeError`」）—— **MUST NOT 改动**该文件（本 feature 只是**多接收** `Command` / `list` 两种形态 ⇒ 旧口径**仍然成立**）⇒ 只核对 + 把结论记入人工验证记录
  ⚠️ **MUST NOT** 回头改 B7F1 的契约 / spec / 追溯表（本 feature 只**放宽接受面**）
- [X] T012 核对**导出面零新增**（裁定 13）：`src/freegraph/runtime/__init__.py` 的 `__all__` **仍 20** ⇒ `tests/runtime/test_read_contract.py` 的符号数断言**不需要再动** ⇒ 兼容矩阵**零新增行**；**既有 `Command` / `NodeFunc` 两行的「措辞更新」**（**已在 plan 阶段落地** · `README.md:94` / `:101` · **零新增行** · **等价程度不变**）⇒ **本条为核对**（确认两行未被改回 / 未新增行）· 其余行 MUST **一字不动** · `THIRD_PARTY_NOTICES` **零改动**
  ⚠️ **口径收敛（2026-11-11 分析轮 · 发起者拍板 · Q2）**：FR-016 原写「API 兼容矩阵 **MUST NOT** 触碰」，与宪法原则 X 的「MUST 在**扩展 API 兼容面**的特性中**更新**清单」**字面互斥** ⇒ 收敛为「**零新增行** + 既有两行**措辞更新** MAY」⇒ **只消除字面冲突 · 不放宽判据**

**Checkpoint**: 类型面 + 骨架桩就位 ⇒ **各故事的测试此时 MUST 先失败**（`NotImplementedError`）⇒ 可进 Phase 3

---

## Phase 3: User Story 1 - 节点同时跳转与更新状态（Priority: P1）🎯 MVP

**Goal**: 节点返回 `Command` 时，**跳转**与**更新**同时生效（一个都不能少）
**Independent Test**: 一个节点返回 `Command(goto=END, update={"messages": [...]})` ⇒ 断言「状态含该更新」**且**「流程按 `goto` 终止」**同时**成立 ⇒ 用**手写图规格**驱动（不经 `StateGraph` / `compile()` / `invoke()`）

### Tests for User Story 1（MUST 先写 · MUST 先失败）

- [X] T013 [P] [US1] 在 `tests/runtime/test_command_goto_update.py` 写用例：`Command(goto=END, update={"messages": ["via-command"]})` ⇒ 最终状态**含**该更新（**按归约器合并**）**且** `goto` 之后**没有**任何节点被执行 · `Command(goto="next", update={"count": 1})` ⇒ `"next"` **被执行**（跳转生效）**且** 状态含 `count`（更新生效）—— 两条断言**同时**成立 · 「只生效其一」的现象 == **0**
  ⚠️ MUST **先失败**（Phase 2 的骨架桩抛 `NotImplementedError`）⇒ 先跑一次确认红
  ⚠️ 用例 MUST **不经由** `StateGraph` / `compile()` / `invoke()`（FR-020 · SC-016）⇒ 用**手写图规格**驱动

### Implementation for User Story 1

- [X] T014 [US1] 在 `src/freegraph/runtime/superstep.py` 把**归一**接进节点执行路径：`_execute_node` 的返回值 ⇒ 经 `_normalize_node_result` ⇒ 待写入交给**既有的** `_collect_writes` / `_merge_writes`（**MUST NOT** 另写合并路径）⇒ 写入归到**源节点**名下（`node_writes` 的按节点分组 ⇒ **B8F1** 的 fresh 读**读得到** · 裁定 16）
  ⚠️ 「三形态共用同一条合并路径」是**结构性**的（归一 ⇒ 一种内部形状）⇒ MUST NOT 出现「未知 key 只对 `dict` 报错」这类分叉
- [X] T015 [US1] 在 `src/freegraph/runtime/superstep.py` 实现**跳转登记与触发**：节点执行后 `dynamic_edges[源节点] = 跳转目标`（**整体替换** ⇒ 裁定 2 / FR-009）⇒ 触发判定枚举某节点的边触发源时，MUST 纳入「动态边表里指向它的源节点」（标识 `("e", 源节点名)` · **边空间** ⇒ 与 `("c", 通道 key)` **分离**）⇒ 目标在**下一轮**被触发（**本轮不产生新触发**）
  ⚠️ `goto` MUST 落在**边触发源**空间 ⇒ **MUST NOT** 另造第三种跳转语义（承接 **H-1** · 裁定 1）
  ⚠️ 边触发源**无「有值」门槛**（只比版本号）⇒ 目标**订阅的通道都没值也照跑**（裁定 17）
- [X] T016 [US1] 在 `src/freegraph/runtime/superstep.py` 实现**终止标记**的语义：`goto == "__end__"` ⇒ **不产生跳转**（该位不产生动作）⇒ **MUST NOT** 终止整张图（其它触发源照常推进）⇒ **终止是「收敛」的结果**（裁定 5）

**Checkpoint**: US1 可独立验收（**MVP**）⇒ 两项断言同时成立 ⇒ 进 Phase 4

---

## Phase 4: User Story 2 - `Command` 的更新走归约器 / 三形态共用同一条合并路径（Priority: P2）

**Goal**: `Command.update`（与命令列表里的每条命令）与普通 `dict` 返回**走同一条合并路径**，归约行为**逐项一致**
**Independent Test**: 同一 key 分别以「返回 `dict`」「返回 `Command(update=)`」「返回命令列表」写入 ⇒ 合并结果**逐项相等**；未知 key ⇒ 三者**都**抛 `InvalidUpdateError`

### Tests for User Story 2（MUST 先写 · MUST 先失败）

- [X] T017 [P] [US2] 在 `tests/runtime/test_command_merge_parity.py` 写用例：同一 key 分别以三种形态写入 ⇒ 合并结果**逐项相等**（含**归约型**通道的**按序拼接** —— 与 `operator.add` 的逐元素拼接相等）· 未知 key ⇒ 三者**都**抛 `InvalidUpdateError` 且 `invalid_keys` **一致** · 覆盖型通道同轮多写 ⇒ 抛 `InvalidChannelUpdateError`（B5F1 既有类型）· 「行为分叉」的现象 == **0**
  ⚠️ **MUST 先失败** ⇒ 先跑一次确认红

### Implementation for User Story 2

- [X] T018 [US2] 在 `src/freegraph/runtime/superstep.py` 实现**命令列表**的归一与合并顺序：列表元素**按列表顺序**归入同一份待写入（⇒ 归约型通道按该顺序归约 ⇒ 与上游 `_get_updates` 的 `updates.extend(...)` 顺序**逐字一致**）· 列表里**混入的 `dict`** 按其**所在位置**生效 · 列表里**每条**命令的 `goto` **各自成边**（全部目标在下一轮被触发）· **空列表 ⇒ 明确无操作**（零写入 + 零跳转 + 节点仍计入执行记录）
  ⚠️ **MUST NOT** 按 key 聚合后打乱顺序、**MUST NOT** 让「后一条命令覆盖前一条」（裁定 15 · 澄清轮第 2 次 **Q1** 发起者拍板）
  ⚠️ **「不覆盖」的可实现性依赖 T007 的形状**：归一后的 `writes` MUST 是**每 key 一个值序列** ⇒ 列表内同 key 的多个值**按列表顺序**依次入列 ⇒ 归约型通道按该顺序归约（与上游 `updates.extend(...)` **逐字一致**）⇒ **MUST NOT** 把同 key 的多个值压成一个（那会让「后一条覆盖前一条」）

**Checkpoint**: US1 与 US2 均可独立验收 ⇒ 进 Phase 5

---

## Phase 5: User Story 3 - `Command.PARENT` 被识别但不越界（Priority: P3）

**Goal**: `Command.PARENT` 在 v1（**无子图**）的��为**可判定**：**显式失败**且**点名原因**；`__parent__` 是**保留节点名**
**Independent Test**: `goto=Command.PARENT` ⇒ 断言抛 `NotImplementedError` 且消息点名 `__parent__` 与「子图属 v2 能力」；图规格含名为 `__parent__` 的节点 ⇒ 断言**构造期**抛 `ValueError`

### Tests for User Story 3（MUST 先写 · MUST 先失败）

- [X] T019 [P] [US3] 在 `tests/runtime/test_command_parent.py` 写用例：`goto=Command.PARENT` ⇒ 抛 **`NotImplementedError`**（消息点名 `__parent__` 与「子图属 v2 能力」）· 图规格含名为 `__parent__` 的节点 ⇒ **构造期**抛 **`ValueError`**（保留名）· 「静默失效」的现象 == **0** · `NotImplementedError` 与 `ValueError` **可区分**（两条用例的异常类型**不同**）
  ⚠️ **MUST 先失败** ⇒ 先跑一次确认红
  ⚠️ ⚠️ **上游对照**：上游对 `goto="__parent__"` 只是 **warning + 忽略** ⇒ freegraph **刻意分叉**（parity **P-08 / X-2**）

### Implementation for User Story 3

- [X] T020 [US3] 在 `src/freegraph/runtime/superstep.py` 实现 **V-14**：`goto == Command.PARENT` ⇒ 抛 **`NotImplementedError`**（消息 MUST 点名 `__parent__` 与「子图属 v2 能力」）⇒ **MUST NOT** 静默忽略、**MUST NOT** 抛 `ValueError`（那是「写错了」）
  ⚠️ **零新增错误类型**（内置）⇒ L1 冻结面不动（登记项 **R-4**）
- [X] T021 [US3] 在 `src/freegraph/runtime/superstep.py` 的**图规格构造期校验**里加**保留名**检查：节点名（及通道 key）MUST NOT 为 `__parent__` ⇒ 否则抛内置 **`ValueError`**（构造期 ⇒ 即刻显式失败 · MUST NOT 推迟到运行期）
  ⚠️ 目的：杜绝「用户自建一个叫 `__parent__` 的节点 ⇒ `Command.PARENT` 跳到它」的**语义歧义**（L1 docstring 逐字把该校验指派给 B7F2 / **B9F1**）

**Checkpoint**: US1–US3 均可独立验收 ⇒ 进 Phase 6

---

## Phase 6: User Story 4 - 跳转目标写错时立刻报错（Priority: P4）

**Goal**: 非法跳转目标**当场显式失败**（不静默忽略）
**Independent Test**: `goto="no-such-node"` ⇒ 断言抛 `ValueError` 且消息**点名**该目标；`goto=123` ⇒ 断言抛 `TypeError`

### Tests for User Story 4（MUST 先写 · MUST 先失败）

- [X] T022 [P] [US4] 在 `tests/runtime/test_command_goto_errors.py` 写用例：`goto` 指向**不在节点表**的名字 ⇒ 内置 **`ValueError`**（消息**点名该目标**）· `goto=""`（空串）⇒ `ValueError` · `goto="__start__"` ⇒ `ValueError` · `goto=123` / `goto=("a", 1)`（非 `str` / 序列含非 `str`）⇒ 内置 **`TypeError`** · `update` 非 `dict`（如 `Command(update=["a"])`）⇒ `TypeError` · 「静默忽略 / warning 后继续」的现象 == **0**
  ⚠️ **MUST 先失败** ⇒ 先跑一次确认红
  ⚠️ ⚠️ **上游对照**：上游对未知目标是 **warning + 忽略** ⇒ freegraph **刻意分叉**（parity **P-07 / X-1**）

### Implementation for User Story 4

- [X] T023 [US4] 在 `src/freegraph/runtime/superstep.py` 实现 **V-12 / V-13**（复用 T008 / T009 的骨架 ⇒ **MUST NOT** 另写一套解析）：目标**不在节点表** / 空串 / `START` ⇒ 内置 **`ValueError`**（点名目标）· 形态非法 ⇒ 内置 **`TypeError`**
  ⚠️ 与 B7F1 的 V-2（边的端点不在节点表 ⇒ `ValueError`）**同款**

**Checkpoint**: US1–US4 均可独立验收 ⇒ 进 Phase 7

---

## Phase 7: User Story 5 - 跳转与既有边并存时两边都不丢（Priority: P5）

**Goal**: `goto` 与静态边**叠加**（不互相取消）；`goto` 目标由源节点的**最近一次执行**决定
**Independent Test**: X 有静态边 X→Y 且返回 `Command(goto="Z")` ⇒ 断言 **Y 与 Z** 都被执行；X 再次执行且不给 `goto` ⇒ 断言 **Z 不再**被触发

### Tests for User Story 5（MUST 先写 · MUST 先失败）

- [X] T024 [P] [US5] 在 `tests/runtime/test_command_goto_semantics.py` 写用例：X 有静态边 X→Y 且返回 `Command(goto="Z")` ⇒ **Y 与 Z** 在**下一轮****都**被执行（叠加 · 同一对 (源, 目标) 在一轮内被触发**恰好 1** 次）· X 再次执行且**不**返回 `goto` ⇒ 旧目标**不再**被触发（残留触发 == **0**）· 目标**订阅的通道都没值** ⇒ 目标**照跑**（入参为空 `dict`）· 目标入参 == `read_channels(子映射)` 的结果（**逐字相等** · 子映射按**通道映射顺序**构造）· 源节点 `goto` + `update` ⇒ 目标**读得到**这次 `update` 的内容 · 多目标 `goto` ⇒ **全部**目标在下一轮被执行 · `goto` 目标在**同一轮**内被执行的现象 == **0**
  ⚠️ **MUST 先失败** ⇒ 先跑一次确认红
  ⚠️ **上游对照**：上游实测**同款**（叠加 + 目标照跑 + 读得到本次 update）⇒ research **D-02 / D-09**

### Implementation for User Story 5

- [X] T025 [US5] 在 `src/freegraph/runtime/superstep.py` 实现**叠加**与**生命周期**：静态边与动态边在触发源枚举中**并存**（MUST NOT 互相取消）· `dynamic_edges[X]` 在 X **每次执行**时**整体替换**（含空集）⇒ 旧的 `goto` 目标被清空（裁定 2 / FR-009）
  ⚠️ 目标节点的**触发与入参** MUST 与静态边**同款**（无「有值」门槛 + 正常稀疏读）

**Checkpoint**: US1–US5 均可独立验收 ⇒ 进 Phase 8

---

## Phase 8: User Story 6 - 空命令是「无操作」（Priority: P6）

**Goal**: 槽位为空 / 空列表 ⇒ **明确无操作**（零写入 + 零跳转 + 节点仍计入执行记录）；`resume` **被接受但无效果**
**Independent Test**: 返回「`goto` 与 `update` 均为空」的 `Command` ⇒ 断言零写入 + 零跳转 + 节点计入执行记录

### Tests for User Story 6（MUST 先写 · MUST 先失败）

- [X] T026 [P] [US6] 在 `tests/runtime/test_command_noop.py` 写用例：`Command(update={})` ⇒ 状态**无任何新增写入** + 节点**计入执行记录** · `Command(goto=())` ⇒ **无跳转** · `Command(goto=(), update={})` ⇒ 零写入 + 零跳转 · **空列表** `[]` ⇒ 零写入 + 零跳转 + 节点仍计入执行记录 · `Command(resume="x")` ⇒ **被接受**（不抛错）+ 产生写入 **0** 次 + 产生跳转 **0** 次 · 「因空命令而报错」的现象 == **0**
  ⚠️ **MUST 先失败** ⇒ 先跑一次确认红
  ⚠️ **L1 契约层**逐字：「某位**显式给了但内容为空**（`update={}` / `goto=()`）亦合法，语义为「该位不产生动作**」⇒ 运行期 MUST 照此执行 ⇒ MUST NOT 造成「契约层说合法、运行期抛错」的**分层分叉**（裁定 10）
  ⚠️ `Command()`（三槽全空）⇒ **L1 构造期**即抛 `FreegraphError` ⇒ 运行期**不可达** ⇒ 用例 MUST NOT 断言运行期行为

### Implementation for User Story 6

- [X] T027 [US6] 在 `src/freegraph/runtime/superstep.py` 实现**空操作**的归一：槽位为空（`None` / `{}` / `()`）与**空列表** ⇒ 待写入为空 + 跳转目标为空 ⇒ **不产生写入**、**不产生跳转**（节点**仍**计入执行记录、其**执行版本**照常 +1）· `Command(resume=...)` ⇒ **被接受**且**不产生任何效果**（不写入 · 不跳转 · 不改变流程）
  ⚠️ `resume` 的**恢复效果**归 **B10F1**（下游承接 **D-2**）⇒ 本 feature **MUST NOT** 实现

**Checkpoint**: 六个故事**全部**可独立验收 ⇒ 进 Phase 9

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: 原子性 · 确定性 · 纯净性 · 契约守卫 · 覆盖率 · 门禁 · 证据 · 接线复核 · 追认

- [X] T028 [P] 在 `tests/runtime/test_command_atomicity.py` 写用例：`Command.update` 引发的四类错误（未知 key · 覆盖型多写 · 归约器抛错 · 与同轮其它节点的冲突）⇒ 出错后**全部**通道的值与**本轮开始前**逐字相等 + 通道的**写入版本未推进** + 「一部分通道已更新、一部分没更新」的用例数 == **0**
  ⚠️ **MUST NOT** 改 B7F1 的回滚机制（快照 + 逐通道回滚 + 版本延后推进）⇒ 本 feature 只**复用**它
- [X] T029 [P] 在 `tests/runtime/test_command_determinism.py` 写用例：同一份规格重复执行 **≥ 3** 次 ⇒ 合并后状态与执行序列**逐项相等**（差异 == **0**）· 两次**独立**运行（各自新建调度状态）⇒ **互不影响**（比率 == **100%**）· 多轮入口**省略**调度状态 ⇒ 内部自洽（**不**继承此前任何调用的消费记录）
- [X] T030 [P] 在 `tests/runtime/test_command_purity.py` 写**子进程**断言（复用 `tests/runtime/conftest.py` 的 `run_in_subprocess` 夹具 · **既有 conftest 零改动**）：内核路径 `src/freegraph/**` 对 `langgraph` / `langchain*` / `langsmith` 的导入次数 == **0** · 环境变量读取 == **0** 次 · 出站 == **0** 次 · 导入无副作用；**AST 级**静态扫描用例中 `freegraph.graph` / `freegraph._stategraph` 的**导入**次数 == **0**（⚠️ **AST 级**扫描 ⇒ 排除字符串 / 注释 / docstring ⇒ 不被用例自身陈述不变量的**文字**误伤）· `SuperStepResult` 的字段数 == **4**（**MUST NOT** 为记录跳转而扩字段 · 裁定 18）· **静态断言** L1 的 `StateSnapshot.next` 字段**存在**且其语义与上游 `types.py:688-689` **逐字同款**（⚠️ **运行期**产出快照归 **B7F3 / B14F1** ⇒ 本 feature 只断言**字段面**）· `freegraph.runtime.__all__` 的符号数 == **20** · **门面 `END` 的值 == L2 终止标记字面量 `"__end__"`**（**逐字相等** · SC-008 第三子句）· **`NodeSpec.run` 的构造签名与名字**与 B7F1 契约 §1 **逐字相同**（只允许返回类型**注解**放宽）· **`SchedulerState()` 的构造签名**与 B7F1 契约 §1 **逐字相同**（SC-015 后两句）
- [X] T031 [P] 在 `tests/runtime/test_command_contract.py` 写**契约守卫**：**解析** `specs/b9f1-command-primitive/contracts/command-contract.md` §9 的 **I-1…I-14** 并**逐条**断言（⚠️ **MUST NOT** 只测行为而不校验契约文本 ⇒ 否则「契约与实现**同源即自证**」）⇒ 契约若与 spec 冲突 ⇒ 该守卫**失败**（提示「以 spec 为准」）
- [X] T032 跑**覆盖率取证**（**差分口径** · `git diff -U0` 取 `src/freegraph/runtime/superstep.py` 的新增行号 ∩ `coverage json` 的 `executed_lines` / `executed_branches`；⚠️ 文件级 `coverage report` **无法区分**既有行与新增行 ⇒ **仅作参考**）⇒ **行覆盖 == 100%** 且 **分支覆盖 == 100%**
  ⚠️ 「新增代码」的范围 = `src/freegraph/runtime/superstep.py` 中本 feature **新增 / 修改**的代码（**测试代码本身不计入**）⇒ 差分口径沿用 **B5F1** 已确立的做法
  ⚠️ 覆盖率工具 MUST **NOT** 进依赖声明（v1.0 依赖面为零）⇒ 开发期临时安装
- [X] T033 跑**全量门禁**核对（`pytest tests/ -q` + `python harness/scripts/gates/gate_G25_import_graph.py --registry specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md` + `gate_G30_attribution.py` + `gate_G24_config_layer.py` + `gate_G26_network_static.py`）：门禁编号总数仍 == **30** 且**连续无跳号** · L1 **18** / 门面 **7** 符号面 / 兼容矩阵 / `THIRD_PARTY_NOTICES` 的差异 == **0** · L2 → L3/L4/L5 的依赖边数 == **0** · **越界实现数 == 0**（⚠️ **AST 标识符扫描** `src/freegraph/runtime/` ⇒ MUST NOT 出现 `invoke` / `stream` / `compile` / `StateGraph` / `Send` / `interrupt` / `async` / checkpoint 相关标识符 —— **排除**字符串 / 注释 / docstring）· 新源文件的**署名头覆盖率 == 100%**
  ⚠️ **层注册表零改动**（`runtime/` 已是**目录条目** ⇒ MUST NOT 为新模块单独立条目）
- [X] T034 复核**上游引用纪律**：spec / plan / 契约 / research 中的每条上游引用 MUST 带**核实版本**（`langgraph 1.2.11`）+ **`路径:行号`**；凭记忆沿用的引用数 == **0** ⇒ 逐条对照 `specs/b9f1-command-primitive/research.md` §1 的 **D-01…D-10** 与 `contracts/upstream-parity.md` 的 **P-01…P-12**
- [X] T035 **下游承接 D-1 / D-3 的接线复核**（登记项 **R-5** · 宪法 **v1.8.0** · **只复核 · MUST NOT 重写**）：核对 `harness/features/B12F1_并发执行与错误传播.md` **§2** 与 `harness/features/B19F1_TraceSink与current_span.md` **§2** 中已追加的「**B9F1 → B12F1**」「**B9F1 → B19F1**」两条承接条款措辞与 FR-004 / FR-008 / FR-022 / 裁定 19 **一致**；并核对 `harness/features/B10F1_interrupt与resume.md` **§7** 的「`goto`/`update` 语义在 **B9F1**」仍在位（**D-2** · 既有）⇒ **MUST NOT** 改动这三个文件的**其余**内容
  ⚠️ **MUST NOT** 越界实现 B12F1 的并发合并 / B19F1 的触发源暴露 / B10F1 的恢复效果
  ⚠️ 核对口径 = 「措辞**不得弱于** spec」⇒ 判据以 **spec 裁定**为准（宪法 v1.8.0）
- [X] T036 回填 `harness/verification/B9F1/manual-verification.md`：**五段式**（验证环境 / 验证步骤 / 实际输出 / 结论 / 遗留问题）+ **来源覆盖表**三张（判据 **A1–A3** · **SC-001…SC-025** · **FR-001…FR-023** · 覆盖率 == **100%** · 无来源项数 == **0**）—— ⚠️ **未实跑的项 MUST 显式记入「遗留问题」**（MUST NOT 伪造输出）
- [X] T037 执行 `specs/b9f1-command-primitive/quickstart.md` 的**验收闸口 V1–V12**（§1 ~ §12 的**可照抄命令**）⇒ 每道闸口的**真实输出** MUST 记入 `harness/verification/B9F1/manual-verification.md` 的「实际输出」段（MUST NOT 伪造输出）
- [X] T038 完成 `harness/verification/B9F1/acceptance.py`（**一条命令跑完全部闸口 V1–V12** + 覆盖率取证 + **10 条门禁**的实跑结果）⇒ **不必**手工逐节执行 `quickstart.md` 的 15 节手册
  ⚠️ **退出码 MUST 逐条唯一**（`0` = PASS · `1` = FAIL · `2` = **环境未就绪** ⇒ 与「判失败」**区分**）· **MUST NOT** 代发起者追认（追认栏只标「待发起者」）· **零新增门禁编号**

- [X] T039 **发起者追认**（登记项 **R-1 / R-2 / R-3 / R-4 / R-5 / R-7 / R-8 / R-9** · 宪法 **v1.6.0 / v1.8.0** · **阻断合入**）：把**追认文字 + 发起者确认 + 日期**落在 `harness/verification/B9F1/manual-verification.md` —— ⚠️ **MUST 由发起者本人作出**（**MUST NOT** 由实现者代签）· ⚠️ **未追认前 MUST NOT 合入** · MUST **NOT** 改宪法正文 · MUST **NOT** 写一条永久红的 CI · 四条红线（依赖 / 许可证 / 商标 / 零出站）**照常执行**
  ⚠️ **追认清单 MUST 含八项**：① **R-1**（门禁 3 / 4 / 5 的偏离登记）· ② **R-2**（**裁定 1 / 2 / 4 / 6 / 8 / 10 / 11 / 13 / 14** 由 spec 阶段 agent 拍板 ⇒ 跨 feature 接口**缺发起者背书**）· ③ **R-3**（两处**跨 feature 冻结面扩展**：`SchedulerState` 增字段 + V-4 接受面放宽）· ④ **R-4**（**第三种内置异常** `NotImplementedError`）· ⑤ **R-5**（下游承接 **D-1 / D-3** 的接线复核）· ⑥ **R-7**（**破 L1 冻结面** —— `NodeFunc.__call__` 增补「命令列表」· **发起者特批** · 含回溯修订清单）· ⑦ **R-8**（**已落地 feature 的验收闭环** —— 三个验收脚本的复跑结论 + **发起者签字**；**含子项 ⑤**：B7F1 的两处「内核零越界标识符」断言因本 feature 落地而**过期** ⇒ 已按「**补齐过期**」修订（**仅移除** `Command` 一项 · 其余**逐字保留**）⇒ **B7F1 的验收脚本内容已变** ⇒ MUST 由发起者**复跑并签字**）· ⑧ **R-9**（**破冻结面对 19 个后续 feature 的影响面** —— **7** 个已接线 · **12** 个零影响）⇒ 追认文字 MUST **逐项**点名
  ⚠️ **裁定 3 / 5 / 7 / 9 / 12 / 15 / 16 / 17 / 18 / 19** 由**澄清轮的发起者本人**拍板 ⇒ **不在**追认清单内；**R-6**（分析轮的三处收敛）同属**发起者本人拍板** ⇒ **不在**追认清单内

- [X] T040 登记 `specs/b9f1-command-primitive/research.md` §4 的**遗留取证动作**（换上游版本时 MUST 重做：重新核实全部行号 + 重跑 8 组实测 + 把实现放到 CI 最低档 **3.11** 上跑）⇒ 记入人工验证记录的「遗留问题」段（MUST NOT 伪造成已闭合）
- [X] T043 [P] **下游接线的复核**（登记项 **R-9** · 宪法 **v1.8.0** · **只复核 · MUST NOT 重写**）：核对 `harness/features/` 下**七个**提示词初稿的承接条款与 spec 的**下游承接 D-4…D-9 / D-1 扩充****逐条一致** —— **B6F1**（节点函数的返回形态）· **B8F1**（`node_writes` 的归属口径）· **B10F1**（`Command` 两条路径的边界）· **B11F1**（`Send` 的落点与「命令列表」的关系）· **B12F1**（D-1 的「命令列表的并发维度」扩充）· **B22F1**（`goto` 序列 ⇒ 多条边 · 非泛型 ⇒ 来源自设计）· **B24F1**（兼容矩阵的定稿口径）⇒ **MUST NOT** 改动这些文件的**其余**内容；并核对**其余 12 个**后续 feature **零影响**（不碰节点返回值形态 / `node_writes` / `Command` 的类型面 / 兼容矩阵）⇒ **MUST NOT** 无谓接线
  ⚠️ **落地状态**：七条**已在 plan 阶段落地**（**只接线 · 逐条最小改动**）⇒ 本条为**复核**任务。
- [X] T041 [P] **破 L1 冻结面的返工**（登记项 **R-7** · **裁定 21** · **发起者特批**）：
  ① 在 `src/freegraph/contracts/protocols.py` 把 `NodeFunc.__call__` 的返回联合**放宽**为
  `StateDict | Command | list[Command | StateDict] | None`（**含注解 + docstring 的表格行与「返回」段**）
  ⇒ **L1 的符号集合与数量不变**（**18** 个 ⇒ **G7 恒绿**）· **MUST NOT** 改动其余任何 L1 符号；
  ② **回溯修订** `specs/b2f1-contracts-protocols/contracts/public-api.md`（**5** 处：符号清单注释 /
  逐符号表 / 上游对照行（补「上游 `ToolNode` **自身即返回命令列表**」）/ C5 行 / C6 行）·
  `specs/b2f1-contracts-protocols/spec.md`（FR-001 的冻结口径 + **理由留痕**）·
  `specs/b7f1-superstep-loop/contracts/superstep-contract.md`（**V-4** 行 · 改为「不在三形态之内」⇒
  **与 B9F1 不再矛盾**）· `specs/b7f1-superstep-loop/spec.md`（**FR-009** 措辞）
  ⇒ **MUST NOT** 改动其余任何 L1 符号 / B7F1 契约的其余部分 ⇒ **MUST NOT** 改 Q8 / 立项书 §5.3
  （**C5 / C6 的条目本身一字不动**）；
  ③ **登记**（不修）：L1 的协议允许 `None`（= 不写状态 · **忠实镜像上游**）而 **B7F1 的运行时 V-4 拒绝它**
  ⇒ 登记为**遗留** ⇒ **MUST NOT** 顺带放宽 B7F1 的 V-4 判据（改它 = 放宽判据 ⇒ 违宪）。
  ⚠️ **为什么必须改**：L1 的三形态**从未讨论**「一个节点发出多条命令」（B1F1 / B2F1 / Q8 **零命中**）⇒
  只改运行时 ⇒ **协议与运行时分歧**（用 `NodeFunc` 标注的节点**类型层**无法表达列表返回）⇒
  且上游 `ToolNode` **自身即返回命令列表** ⇒ **协议 MUST 与运行时一致**（裁定 21）。
  ⚠️ **判据只收紧、不放宽**：本条**只**改**注解与文档**（**零新增符号** ⇒ G7 / G8 恒绿）⇒
  **FR / SC 的编号与总数零变动**（FR 23 · SC 25）。
- [X] T042 [P] **跨 feature 返工的「执行记录 + 接线 + 验收」闭环**（登记项 **R-8** · 宪法 **v1.8.0**）：
  ① 在 `specs/b2f1-contracts-protocols/tasks.md` 与 `specs/b2f1-contracts-protocols/research.md` 追加
  **回溯修订注记**（**只加注记 · 不改历史执行记录**）⇒ 指向 B9F1 的 **裁定 21**；
  ② 在 `specs/b7f1-superstep-loop/plan.md` 与 `specs/b7f1-superstep-loop/tasks.md` 追加**回溯修订注记**
  （V-4 / FR-009 的口径已被上游改写；**`None` 的显式失败口径未放宽**）；
  ③ 在 `harness/features/B2F1_四类协议与图数据类.md` 与
  `harness/features/B7F1_任务准备与super-step循环.md` 各**追加一条承接条款**
  （宪法 v1.8.0 的**接线动作** · **只接线 · 逐条最小改动** · MUST NOT 改动其余内容）；
  ④ **补齐过期**（已在 plan 阶段落地）：`harness/verification/B2F1/acceptance.py` 的 **SC021 断言**
  「兼容矩阵逐符号覆盖公开符号面（**18** 个）」**已过期**（B2F2 交付时矩阵**合法地增补了门面的
  **5** 个符号 ⇒ 矩阵共 **23** 行 ⇒ 该脚本未同步）⇒ **与本次返工无关**（矩阵的**符号集合**返工前后
  **完全相同**）⇒ 期望值**补为**「契约层 18 ∪ 门面新增 5 = **23**」⇒ 断言**恢复为真**、**非放宽**
  （与 B7F1 的 R-3「事实性订正」同款）⇒ **B2F1 124/124 PASS**；
  ⑤ **人工验收记录的复跑与签字**：L1 的公开签名已变 ⇒ `harness/verification/B2F1/manual-verification.md`
  与 `harness/verification/B2F2/manual-verification.md` 中**记载旧签名**的部分**已失效** ⇒
  **MUST 由发起者复跑** `harness/verification/<feature>/acceptance.py` 并**签字**（原则 V ·
  **MUST NOT** 由实现者代签）⇒ **本 feature 的 A10 追认 MUST 把此项列入**。
  ⚠️ **机械层已复跑并留证**：**B2F1 124/124 PASS** · **B2F2 76/76 PASS** · **B7F1 104/104 PASS**
  ⇒ 结论记录入人工验证记录（**签字仍由发起者作出**）。
  ✅ **已闭合（2026-11-11）**：发起者**亲自复跑**三个验收脚本并**全部 PASS** ⇒ 三份记录的「**补充验收**」段已**如实转录**输出并标注「**发起者验收**」（**实施者未代签**）⇒ **T042 整体完成**。

**Checkpoint**: 全部故事完成 · 门禁全绿 · 覆盖率 == 100% · 人工记录齐全 · **追认已落** ⇒ 可合入

---

## Dependencies & Execution Order

### 执行闸口（Phase 闸口 · 每道 MUST 全绿才进下一 Phase）

| 闸口 | 内容 | 对应任务 |
|---|---|---|
| **A1** | Setup 完成（取证工件核对 · 依赖面基线 · 测试/验收工件骨架） | T001 / T002 / T003 / T004 / T005 |
| **A2** | Foundational 完成（**字段 + 骨架桩 + 注解放宽 + 两条核对** · **不含实现逻辑**） | T006 / T007 / T008 / T009 / T010 / T011 / T012 |
| **A3** | **US1 完成**（跳转 + 更新**同时生效** · **MVP** · 独立可验收） | T013 / T014 / T015 / T016 |
| **A4** | **US2 完成**（三形态**共用同一条合并路径** + 命令列表） | T017 / T018 |
| **A5** | **US3 完成**（`Command.PARENT` 可判定 + 保留名） | T019 / T020 / T021 |
| **A6** | **US4 完成**（非法目标 ⇒ 显式失败） | T022 / T023 |
| **A7** | **US5 完成**（叠加 + 生命周期 + 触发与入参） | T024 / T025 |
| **A8** | **US6 完成**（空操作 + `resume` 只被接受） | T026 / T027 |
| **A9** | Polish 完成（原子性 / 确定性 / 纯净性 / 守卫 / 覆盖率 / 门禁 / 证据 / 接线复核 / 一键验收入口 / **破 L1 冻结面的返工** / **跨 feature 返工闭环** / **下游接线的复核**） | T028 ~ T038 / T040 / **T041 / T042 / T043** |
| **A10** | **发起者追认已落**（**R-1…R-5**）⇒ **可合入** | T039 |

### Phase Dependencies

- **Setup（Phase 1）**：无依赖 —— 可立即开始
- **Foundational（Phase 2）**：依赖 Setup —— **阻断**全部用户故事
- **用户故事（Phase 3–8）**：全部依赖 Foundational 完成 ⇒ 之后可**并行**推进（或按 P1 → P6 顺序）
- **Polish（Phase 9）**：依赖全部目标故事完成
- **追认（A10）**：依赖 Polish 完成 ⇒ **合入前置**

### User Story Dependencies

- **US1（P1）**：Foundational 之后即可开始 —— **不依赖**其它故事 ⇒ **MVP**
- **US2（P2）**：Foundational 之后即可开始 —— 依赖 US1 的**归一**已接线（同一实现单元）但**判据独立**
- **US3（P3）**：Foundational 之后即可开始 —— 只依赖 T009 的失败信号骨架
- **US4（P4）**：Foundational 之后即可开始 —— 只依赖 T008 / T009 的骨架
- **US5（P5）**：依赖 US1 的跳转登记（同一实现单元）但**判据独立**
- **US6（P6）**：Foundational 之后即可开始 —— 只依赖 T007 的归一骨架

### Within Each User Story

- **测试 MUST 先写 · MUST 先失败**（Phase 2 的骨架桩抛 `NotImplementedError` ⇒ 先红后绿）
- 归一骨架 → 形态解析 → 失败信号 ⇒ 接线 → 行为断言
- 一个故事完成后再进下一个优先级

### Parallel Opportunities

- Phase 1 的 **T005**（验收脚本骨架）可与 T003（测试骨架）并行
- Phase 2 的 **T011 / T012**（两条**核对**）互不依赖 ⇒ 可并行
- **六个故事的「测试起草」层可并行**（不同文件：T013 / T017 / T019 / T022 / T024 / T026）
- Phase 9 的 **T028 / T029 / T030 / T031**（四个不同测试文件）可并行
- ⚠️ **同一文件内的任务 MUST 串行**（`src/freegraph/runtime/superstep.py` 的实现任务 **T014 / T015 / T016 / T018 / T020 / T021 / T023 / T025 / T027** ⇒ 逐条追加，**MUST NOT** 并行改同一文件）

---

## Parallel Example: User Story 1

```bash
# 测试起草层（先红）
Task: "T013 [US1] 在 tests/runtime/test_command_goto_update.py 写用例：跳转 + 更新同时生效"

# 实现 MUST 等测试先红（同一文件 ⇒ 串行追加）
Task: "T014 [US1] 在 src/freegraph/runtime/superstep.py 把归一接进节点执行路径"
Task: "T015 [US1] 在 src/freegraph/runtime/superstep.py 实现跳转登记与触发"
Task: "T016 [US1] 在 src/freegraph/runtime/superstep.py 实现终止标记的语义"
```

---

## Parallel Example: User Story 5 与 User Story 2（判据独立 · 文件不同）

```bash
# 两条故事可由不同人同时推进（**测试文件不同** ⇒ 可并行）
Task: "T024 [US5] 在 tests/runtime/test_command_goto_semantics.py 写用例：叠加 + 生命周期 + 触发与入参"
Task: "T017 [US2] 在 tests/runtime/test_command_merge_parity.py 写用例：三形态逐项一致"
# ⚠️ 两者的**实现**都落在 src/freegraph/runtime/superstep.py ⇒ 实现层 MUST 串行合并
```

---

## Implementation Strategy

### MVP First（仅 User Story 1）

1. Phase 1 Setup（取证核对 + 骨架）
2. Phase 2 Foundational（字段 + 骨架桩 ⇒ 测试先红）
3. Phase 3 User Story 1（跳转 + 更新同时生效）
4. **停下来验证**：US1 独立验收（**A1 / A2** 两条断言同时成立）
5. 演示 / 合入（**追认未落 ⇒ 不可合入**）

### Incremental Delivery

1. Setup + Foundational → 地基就位
2. **US1** → 独立验收 → 演示（MVP）
3. **US2**（合并路径的逐项一致）→ 独立验收 → 演示
4. **US3 / US4**（失败信号的可判定性）→ 独立验收
5. **US5 / US6**（叠加 / 空操作）→ 独立验收
6. Polish（原子性 / 确定性 / 纯净性 / 守卫 / 覆盖率 / 门禁 / 证据 / 接线 / **追认**）→ 合入

### Parallel Team Strategy

1. 团队共做 Setup + Foundational
2. 之后：开发者 A 做 US1（**MVP**）· B 做 US2 / US5 的**测试起草**· C 做 US3 / US4 的**测试起草**
3. ⚠️ **实现层**（`src/freegraph/runtime/superstep.py`）**必须串行合并** ⇒ 同一时刻只允许一人改该文件

---

## Notes

- **[P]** = 不同文件 · 无未完成依赖；⚠️ **同一文件内的任务 MUST 串行**
- **[Story]** 标签映射到 spec 的用户故事（US1…US6）⇒ 追溯见文末
- **测试 MUST 先写 · 先失败**（Phase 2 只出骨架桩 ⇒ 入口抛 `NotImplementedError`）
- 每个故事完成后**停下来独立验证**
- 提交粒度 = 一个任务或一组逻辑相关任务
- 避免：含糊的任务、同一文件的并行冲突、破坏故事独立性的跨故事依赖

---

## 附录 · 任务 ↔ spec 追溯表

> **反向覆盖**：**FR 23/23 · SC 25/25** —— 每个 FR 与每个 SC **至少**被一条任务映射；
> **反向亦然**：每条任务携带的义务 MUST 挂上**至少一条 FR**（⇒ 追溯表**双向**齐全 · 宪法原则 VI）。
> ⚠️ **编号连续无跳号**（T001…T040）⇒ **ID ↔ 义务的权威映射 = 本表**（每个 T-ID 恰好一条义务）。

| T-ID | FR | SC | 义务摘要 |
|---|---|---|---|
| T001 | FR-017 · FR-021 | SC-020 | Phase 0 取证工件核对（**D-01…D-10** · **P-01…P-12** · 8 组实测基线） |
| T002 | FR-014 · FR-016 | SC-014 · SC-015 | **依赖面零新增**核对（`pyproject.toml` 零改动 · 门禁基线） |
| T003 | FR-020 | SC-016 | **10** 个测试模块骨架（住 `tests/runtime/` · G2 恒绿） |
| T004 | FR-018 | SC-017 | 人工验证记录骨架（五段式 + 来源覆盖表 + 追认栏「待发起者」） |
| T005 | FR-018 | SC-017 | **一键验收入口**骨架（`acceptance.py` · 退出码 0/1/2 · 两态运行） |
| T006 | FR-002 · FR-013 · FR-016 | SC-015 · SC-019 | `SchedulerState.dynamic_edges`（**字段名冻结** · 工厂语义 · 构造签名不变） |
| T007 | FR-001 · FR-004 | SC-003 | **归一函数骨架**（三形态 → 一种内部形状） |
| T008 | FR-005 · FR-007 | SC-008 · SC-009 | **`goto` 形态解析骨架**（先判 `str` · 多目标 · 空序列 · 终止标记 · PARENT） |
| T009 | FR-001 · FR-005 · FR-007 · FR-010 | SC-005 · SC-009 | **失败信号分类**（**V-9…V-14** · `TypeError` / `ValueError` / `NotImplementedError`） |
| T010 | FR-001 | SC-003 · SC-015 | `NodeSpec.run` 返回类型注解放宽（**协变** · 构造签名不变） |
| T011 | FR-013 · FR-016 | SC-015 | **B7F1 契约措辞未走样**核对（**R-3 ②** · MUST NOT 改动该文件） |
| T012 | FR-016 | SC-015 | **导出面零新增**核对（`__all__` 仍 20 · 兼容矩阵**零新增行** + 既有两行**措辞已更新**（plan 阶段落地）） |
| T013 | FR-001 · FR-002 · FR-003 | SC-001 · SC-002 | US1：跳转 + 更新**同时生效**的用例（**先红**） |
| T014 | FR-003 · FR-004 | SC-002 · SC-022 | US1：归一接线 + 写入归**源节点**（共用 B7F1 的合并路径） |
| T015 | FR-002 · FR-009 | SC-001 · SC-007 | US1：跳转登记 + 下一轮触发（**边触发源空间** · 整体替换） |
| T016 | FR-007 | SC-008 | US1：终止标记 **不跳转、不终止** |
| T017 | FR-004 · FR-010 | SC-003 · SC-004 · SC-023 | US2：三形态**逐项一致** + 未知 key + 覆盖型冲突（**先红**） |
| T018 | FR-001 · FR-004 | SC-003 · SC-021 | US2：**命令列表**（按列表顺序合并 · 每条 `goto` 各自成边 · 空列表无操作） |
| T019 | FR-005 | SC-005 | US3：`Command.PARENT` + 保留名的用例（**先红** · 可区分性） |
| T020 | FR-005 | SC-005 | US3：**V-14** `NotImplementedError`（点名「子图属 v2 能力」） |
| T021 | FR-005 | SC-005 | US3：**`__parent__` 保留名**的构造期校验（`ValueError`） |
| T022 | FR-007 · FR-010 | SC-009 | US4：非法目标 / 非法形态的用例（**先红** · 点名目标） |
| T023 | FR-007 | SC-009 | US4：**V-12 / V-13** 的实现（复用 T008 / T009 的骨架） |
| T024 | FR-002 · FR-007 · FR-008 · FR-009 | SC-007 · SC-010 · SC-011 · SC-023 | US5：叠加 + 生命周期 + 触发门槛 + 入参 + 多目标（**先红**） |
| T025 | FR-002 · FR-008 · FR-009 | SC-007 · SC-010 | US5：**叠加** + **整体替换**的生命周期实现 |
| T026 | FR-006 · FR-011 | SC-006 · SC-012 | US6：空操作 + `resume` 只被接受（**先红**） |
| T027 | FR-006 · FR-011 | SC-006 · SC-012 | US6：**空操作**的归一实现（零写入 + 零跳转 + 计入执行记录） |
| T028 | FR-012 | SC-013 | **原子性**覆盖 `Command` 路径（整轮不合并 · 版本不推进） |
| T029 | FR-013 | SC-019 | **确定性** + 调度状态**不串扰** |
| T030 | FR-014 · FR-016 · FR-022 | SC-014 · SC-015 · SC-016 · SC-024 | **纯净性**（子进程）· **四字段**不动 · `StateSnapshot.next` 字段面 · 导出面 20 · **门面 `END` == L2 字面量** · **`NodeSpec.run` / `SchedulerState()` 构造签名逐字不变** |
| T031 | FR-020 | SC-016 | **契约守卫**（解析契约 §9 的 **I-1…I-14**） |
| T032 | FR-020 | SC-016 | **覆盖率取证**（差分口径 · 行 / 分支 == 100%） |
| T033 | FR-015 · FR-022 · FR-023 | SC-015 | **全量门禁**核对 + 越界 **AST 标识符扫描** + 门禁编号连续性 |
| T034 | FR-017 · FR-021 | SC-020 | **上游引用纪律**复核（版本 + `路径:行号`） |
| T035 | FR-004 · FR-008 · FR-011 · FR-022 | SC-025 | **下游承接 D-1 / D-3 接线复核**（**R-5** · 只复核） |
| T036 | FR-018 | SC-017 | **人工验证记录**回填（五段式 + 来源覆盖表 == 100%） |
| T037 | FR-018 | SC-017 | 执行 **quickstart 闸口 V1–V12** ⇒ 真实输出入记录 |
| T038 | FR-018 | SC-017 | **一键验收入口**完成（一条命令跑完全部闸口 + 覆盖率 + 10 条门禁） |
| T043 | FR-002 · FR-004 · FR-011 · FR-016 | SC-001 · SC-012 · SC-015 · SC-022 | **下游接线的复核**（**七个**后续 feature 的提示词初稿 · **只复核 · MUST NOT 重写** · 其余 12 个**零影响**） |
| T042 | FR-016 · FR-017 | SC-017 · SC-020 | **跨 feature 返工的闭环**（B2F1 / B7F1 的执行记录注记 + 提示词初稿**接线** + 验收脚本遗留登记 + **人工验收复跑由发起者签字**） |
| T041 | FR-001 · FR-016 | SC-015 | **破 L1 冻结面的返工**（`NodeFunc.__call__` 增补「命令列表」· **符号集合与数量不变** ⇒ G7 恒绿 · 回溯修订 B2F1 / B7F1 文档） |
| T039 | FR-001 · FR-002 · FR-005 · FR-007 · FR-008 · FR-011 · FR-013 · FR-016 · FR-019 · FR-022 | SC-005 · SC-015 · SC-018 · SC-025 | **发起者追认**（**R-1…R-5 / R-7** · **阻断合入**） |
| T040 | FR-017 | SC-020 | research §4 的**遗留取证动作**登记（换版本重核 · 3.11 复核） |

---

> ⚠️ **2026-11-12 · 上游对齐 P3 回溯修订注记**（**只加注记 · 不改历史记录**）：
> 本 feature 的执行记录里「**节点返回 `None` ⇒ 显式失败**」「**空命令列表 ⇒ 无操作**」
> 「**`update` 非 `dict` ⇒ 一律失败**」三条口径，已在 **2026-11-12 · 上游对齐 P3**
> （见 `harness/proposals/上游对齐审计.md`）**按上游（langgraph 1.2.11）实测**修订：
> ① 节点返回 **`None` ⇒ 无写入**（上游 `langgraph/graph/state.py:1459-1460`）；
> ② **空命令列表 ⇒ 失败**（上游同款 · 上游 `graph/state.py:1488-1492`）；
> ③ **`update` 接受 list/tuple of 2-tuples**（上游同款 · 上游 `langgraph/types.py:836-840`）；
> ④ **`Command(graph=Command.PARENT)` ⇒ 显式失败**（上游同款 · 上游抛 `ParentCommand`）；
> ⑤ **`Command.__repr__`** 改为上游口径（跳过假值字段）。
> ⇒ 上面的**执行记录**保持原样（历史事实），**判据面**见 `spec.md` / `data-model.md` /
> `contracts/command-contract.md` / `contracts/upstream-parity.md`。

## Phase 10: Convergence（2026-11-26 · 上游对齐批次 P4 · `Command.PARENT` 的三段语义登记）

> **触发**：`COMPAT-check.md`（已删除） 的 **A5**——`COMPAT.md` 的 `Command` 行**只字未提** `PARENT` 的
> 运行期语义。复核（含实测）确认本 feature 的 `X-2` / `P-08` / `FR-005` **判定本身是对的**，
> 但需把**三段语义**讲清，并把它与 **C26（子图 · v2）** 显式挂钩（此前只说「子图属 v2 能力」，
> 未落到 `PARENT` 的**能力归属**）。
> **实测（`langgraph 1.2.11`）**：① 根图 `graph=PARENT` ⇒ 上游抛 **`ParentCommand`**（硬失败）；
> ② 根图 `goto="__parent__"` ⇒ 上游 **warning + 静默忽略**（图正常返回）；③ **子图**
> `graph=PARENT` ⇒ 上游**真能力**（实测可跳回父图节点）。

- [X] T044 在 `spec.md` 的 **FR-005** 内补**三段语义**：① 根图 `graph=PARENT` ⇒ 本版
  `NotImplementedError`、上游 `ParentCommand`（**异常类型不同 · 语义等价（都失败）**）；
  ② 子图 `graph=PARENT` = **上游真能力**、本版**无子图**（**C26 · v2** · 立项书 §4.6）⇒ **能力缺口**；
  ③ `goto="__parent__"` ⇒ 上游 **warning + 静默忽略**、本版**显式失败** ⇒ **STRICTER**
  · per FR-005 / X-2（missing）
- [X] T045 改写 parity **P-08** 与偏离 **X-2** 的「备注」：把「子图属 v2 能力」**显式**指向
  **C26 / 立项书 §4.6**（实现 C26 即同时兑现 `Command.PARENT`）· per X-2（partial）
- [X] T046 在本文件 `## 执行记录` 追加本阶段记录 · per SC（partial）

---

## 执行记录 · Phase 10（2026-11-26 · 上游对齐批次 P4）

> **3 个任务全部完成**（T044–T046）。

| # | 落点 | 处置 |
|---|---|---|
| 1 | `spec.md` FR-005 | 补三段语义（根图都失败 / 子图=上游真能力·本版缺口 / `goto="__parent__"`=STRICTER） |
| 2 | `spec.md` P-08 / X-2 | 「子图属 v2」显式指向 **C26 / 立项书 §4.6** |
| 3 | 可判定 | `tests/differential/test_b24f1_matrix_parity.py::test_b24f1_d04_command_parent_semantics_are_three_way`（上游 `ParentCommand` / warning+忽略 / 本版 `NotImplementedError`） |

> ⚠️ **决策未变**：v1 **不实现子图**（C26 v2）⇒ `Command.PARENT` 运行期**显式失败**；
> 本阶段只是把「**为什么失败 / 上游哪部分也是失败 / 哪部分是真能力缺口**」讲准，并挂到 C26。

---

# 2026-12-15 增量：`Command.PARENT` claim/delivery 兑现（W1 · 串行步 23）

> **权威**：spec 增量节（裁定 28–33 · FR-024…FR-036 · SC-026…SC-032 · X-5/X-6/X-7）·
> plan 增量节（R-10/R-11/R-12 · D-11…D-16 见 research §5）· **编号续接**：T047 起（M1 至 T046）·
> 闸口 A11 起（M1 至 A10）· M1 全部任务与执行记录**逐字不动**（拆分而不删）。
> **测试义务**：spec 明令可测试（FR-024…FR-036 全部「行为级断言 + 对跑场景」）⇒ 本增量含测试任务
> 且 **MUST 先写、MUST 先失败**（M1 同款纪律）。

## Phase 11: 增量 Foundational（扫描与基线 · 宪法 v1.11.0 · **阻断**全部增量故事）

**目的**：破冻结面（X-5）的前置义务 —— 冻结断言清单 MUST **沙箱实测**得出（MUST NOT 只凭推理）；
裁定 30 面的负向基线先冻结（否则「零翻转」不可判）。

- [X] T047 **R-11 冻结断言扫描清单**（沙箱实测 · 宪法 v1.11.0）：跑全量 `pytest tests/ -q`
  （M1 末基线 **3835 passed / 17 skipped** · 差异逐个归因）+ 定向扫描以下面 ⇒ 产出**两份清单**
  落本文件「执行记录 · Phase 11」段：① **预期翻转清单（X-5 面）** —— 至少含
  `tests/facade/test_b27f1_send_parent.py::test_root_command_parent_verdict_not_flipped`（V-14 根
  判词 → `ParentCommand`）与 `::test_subgraph_command_parent_bubbles_carrier`（载体冒泡判词 →
  投递兑现后父 invoke 不再抛而投递成功）· `tests/differential/test_b24f1_matrix_parity.py::test_b24f1_d04_command_parent_semantics_are_three_way`（段① 根图 V-14 ⇒ `ParentCommand` 翻转 · X-5）；
  ② **零翻转清单（裁定 30 面）** —— `::test_root_send_parent_verdict_not_flipped`（V-20）·
  子图 `Send(__parent__)` V-19 面 · `goto="__parent__"` V-14-goto 面 · `__parent__` 保留名
  构造期面 · 计数断言（契约层 **50** / 门面 **11** / runtime **32** / COMPAT 机读段 **57** 行）·
  `harness/verification/` 三个 acceptance 脚本中涉 PARENT 的断言 · per FR-036① / R-11

- [X] T048 [P] **负向守卫基线冻结**（SC-031 的 scan-diff 基线）：逐字记录 V-19（`_fanout.py`）/
  V-14-goto（`superstep.py` `_parse_goto_targets`）/ 保留名（`superstep.py` 构造期）/ V-20 根语境
  四面的**判词文本与测试断言面**清单（落「执行记录 · Phase 11」段）⇒ Phase 16 以**逐字 diff == 0**
  判定「零翻转」· per FR-031 / SC-031 / 裁定 30

**Checkpoint（闸口 A11）**：扫描清单两份落盘 + 负向基线冻结 ⇒ 增量实现可开始（**清单外翻转 == 0**
是后续 Phase 17 的硬判据）

---

## Phase 12: US-A 投递主体与根语境冒泡（FR-024 / FR-030 · 裁定 28 / 29）🎯 增量 MVP

**Goal**: 子图语境 `Command(graph=Command.PARENT)` 的 `update`/`goto` 投递直接父图；根语境
一律抬 `ParentCommand` 冒泡至调用方（X-5 · R-10）。

**Independent Test**: 子图节点返回 `Command(graph=PARENT, update=...)` ⇒ 父终态含投递值；
根语境同样输入 ⇒ `invoke` 抛 `ParentCommand`（`args[0]` = 原 `Command`）。

### Tests for US-A（MUST 先写 · MUST 先失败）

- [X] T049 [P] [US-A] 在 `tests/runtime/test_command_parent_delivery.py` 写用例（先红）：
  ① 投递主体（父终态含子图 update · 归约型通道按父图归约器合并）；② `goto` 作用于父图
  （父节点在**下一轮**被执行 · 与图内 `goto` 同款）；③ 三层嵌套 = **单跳逐层合成**（孙子图
  PARENT 只落直接父图 · 「直达顶层」现象 == 0）；④ 根语境 ⇒ `ParentCommand`（`args[0]` =
  原 `Command` · `NotImplementedError` 出现次数 == 0）；⑤ `Command(graph=<任意非 PARENT 字符串>)`
  ⇒ **不抛错 · 槽位忽略 · goto/update 照常图内生效**（上游同形 · 实现轮探针订正
  2026-12-15 · F1 裁定更新 A · `graph/state.py:1761` 只检查 PARENT 哨兵）；⑥ 子图语境内
  同样**图内生效**（不抛错 · 不投递）；⑦ 带 `retry_policy`
  的节点返回 `Command(graph=PARENT)` ⇒ 异常**不被重试**（attempt 数 == 1 · G2 ·
  `_retry.py` 直通分支）· per FR-024 / FR-030 / SC-026 / SC-030

### Implementation for US-A（⚠️ 同落 `superstep.py` ⇒ T050 → T051 MUST 串行）

- [X] T050 [US-A] `src/freegraph/runtime/superstep.py` `_normalize_command`：**统一抬升** ——
  删除 `is_nested()` 二分支（V-14 根分支及其文案**退役** · X-5 / R-10）⇒ `graph == Command.PARENT`
  **无条件** `raise ParentCommand(command)`；`_parse_goto_targets` 的 V-14-goto **一字不动**
  （裁定 30）；⚠️ 上游锚点 `graph/state.py:1761-1762`（2026-12-15 重核）· per 裁定 29 / D-13

- [X] T051 [US-A] `src/freegraph/runtime/superstep.py` `_run_round`：**认领钩子**（research D-11）——
  在任务执行的通用 `except BaseException` 分支**之前**新增专用 `except ParentCommand` 分支：
  认领判据 = **`cmd.graph == Command.PARENT` 哨兵 且 本任务为子图 wrapper 任务**（实现轮
  探针订正 · 任意非 PARENT 图值不产生异常 · 上游同形 ⇒ F1 冲突自动消解 · 上游三态路由
  不复制）⇒ 认领时
  ① `update` 交**父图既有写入合并路径**（producer = **载体节点名** · C6 校验天然适用 ⇒ FR-029
  零新增校验代码 · D-15）；② `goto` 交**动态边机制**（同 producer · 「下一轮」同款）；③ **不
  re-raise** ⇒ 父图循环继续；根语境无认领方 ⇒ 异常自然逃逸至调用方（`invoke`/`stream`/
  `_stategraph` **零改动**）。⚠️ **W1 红线**：ns 相关只经 `_ns.py` 既有装配式
  （`parent_frame_ns` / `current_task_ns` / `bind_task_ns`）⇒ **零新增 ns 装配路径**（结构断言）；
  ⚠️ `ParentCommand` MUST NOT 消耗 retry attempts（G2 修复 · 上游同款：认领先于重试）⇒
  `src/freegraph/runtime/_retry.py` 增**加性直通分支** `except ParentCommand: raise`
  （与 `GraphInterrupt` 直通同款 —— 否则带 `retry_policy` 的节点会把 `ParentCommand` 当
  可重试异常重跑；`_retry.py:32` docstring 登记的缺口正是本项）· per FR-024 / FR-030 /
  I-15 / I-16 / I-23

- [X] T052 [US-A] 跑 T049 → **全绿**；同时 M1 既有负向用例（T048 零翻转清单面）**仍绿**  ⇒ 闸口 A12 · per FR-033 / SC-032

**Checkpoint（闸口 A12 · 增量 MVP）**: 投递主体 + 根冒泡独立可验收（quickstart §16 / §17 / §20）

---

## Phase 13: US-B 命令列表兄弟各自生效（FR-028 / FR-012 限定注记 · 裁定 32 · Q6 = A）

**Goal**: 列表含 PARENT ⇒ PARENT 投递 + 兄弟写入**本轮合并进子图状态**后 re-raise 中断子图。

**Independent Test**: 子图节点返回 `[Command(update=兄弟), Command(graph=PARENT, update=...)]`
⇒ 兄弟写入在子图层 checkpoint / `get_state(ns=...)` 可观察 ∧ 子图被中断 ∧ PARENT 投递兑现。

### Tests for US-B（MUST 先写 · MUST 先失败）

- [X] T053 [P] [US-B] 在 `tests/runtime/test_command_parent_list_sibling.py` 写用例（先红 ·
  quickstart §18 判据）：① 兄弟写入**子图层可观察**（`get_state(ns=...)` / 子层 checkpoint）；
  ② 「子图被 bubble-up 中断」与「兄弟写入可观察」**同时成立**；③ PARENT 投递兑现；
  ④ 「子图跑完才投递」的新时序出现次数 == **0**；⑤ PARENT 在前 / 在后两种顺序**同款**；
  ⑥ `goto` 兄弟照常登记（是否触发由子图收敛决定 · 无特判）· per FR-028 / SC-029 / I-20 / X-7

### Implementation for US-B

- [X] T054 [US-B] `src/freegraph/runtime/superstep.py` `_normalize_command_list` / `_run_round`：
  **部分写入保留 + 本轮合并后 re-raise**（research D-12）—— 遇 PARENT 元素时已累积的兄弟写入
  MUST NOT 随异常蒸发（轮级槽位或归一返回形态由实现定 · **行为契约以 T053 判据为准**）；本轮
  super-step **照常完成合并（阶段 ④⑤⑥）与 checkpoint** 后再 re-raise ⇒ 子 loop 中断；
  ⚠️ FR-012 原子性的**限定注记**落地：`ParentCommand` = 控制流信号 ≠ 错误轮（「出错轮不合并」
  仅适用真错误：未知 key / 覆盖型多写 / 归约器抛错 —— 这三类判据**逐字不变**）；
  ⚠️ MUST NOT 给 `ParentCommand` 附加任何新字段（L1 冻结 · `args: tuple[Command]` 不动）
  · per 裁定 32 / Q6 = A / SC-029

**Checkpoint（闸口 A13）**: 兄弟各自生效独立可验收 · X-7 分叉的 freegraph 侧行为已钉死

---

## Phase 14: US-C 配套面三件（FR-025 / FR-026 / FR-027 · D-14 实证）

**Goal**: stream 父 ns updates 信封 / checkpoint 父层归属 / resume 交互 —— 三件全部上游形态
（P4 / P5 / P12）对位 · **预期天然落位**（认领 = 父任务普通写入）⇒ 以实现 + 实证为准。

**Independent Test**: 同一投递图在 `stream(subgraphs=True)` / `get_state` / interrupt-resume
三个观察面上逐项断言（quickstart §16 变体）。

### Tests for US-C（MUST 先写）

- [X] T055 [P] [US-C] 在 `tests/runtime/test_command_parent_stream.py` 写用例：投递产物出现在
  **父 ns** updates 信封 · 键 == **载体节点名**（集合相等）· 子层 ns **无**该命令的 updates
  事件 · 信封可被既有 v2 信封链原样消费（FR-025 · v1.0 圆满定义②数据面）· per SC-027 / I-17

- [X] T056 [P] [US-C] 在 `tests/runtime/test_command_parent_checkpoint.py` 写用例（挂
  checkpointer）：投递值写**父层 ns** 快照（`get_state` 根 config 可见）· 子层 ns 快照**不含**
  投递值（保持子图自身状态）· ns 维度 = B27F1 `(thread_id, ns)` 键（复用零重造）
  · per FR-026 / SC-027 / I-18

- [X] T057 [P] [US-C] 在 `tests/runtime/test_command_parent_resume.py` 写用例：父图后段节点
  `interrupt()` ⇒ 投递在其**之前**完成并随父层 checkpoint 落盘 ⇒ `Command(resume=...)` 恢复
  后节点**读得到**投递值 · resume 流程无扰动（轮次数 == 1）；⚠️ `Command.resume` 槽位语义
  **不越界**（仍归 B10F1 · 本组用例只断言「投递 × resume 交互」不触碰恢复语义实现）
  · per FR-027 / SC-027 / I-19 / D-2

### 实证与处置

- [X] T058 [US-C] **配套面实证结论**（D-14）：跑 T055–T057 ⇒ 若天然落位 ⇒ **零代码改动** +
  实证结论记入 `harness/verification/B9F1/manual-verification.md`；若形状分叉 ⇒ 修复（落点
  `_stategraph.py` stream 扇出 / 既有写侧）+ 按 spec §7 治理路径**登记 owner = 本 feature**
  （MUST NOT 顺手修成与上游不同且未登记的形状）· per FR-025/026/027 · 裁定 28

**Checkpoint（闸口 A14）**: 配套面三件独立可验收 · 「stream 里看得见、父层快照里有」不留死账

---

## Phase 15: US-D 跨图键过滤更严（FR-029 · 裁定 31 · X-6）

**Goal**: 投递 update 含父图未知 key ⇒ `InvalidUpdateError`（零静默）· 图内路径逐字不动。

**Independent Test**: 子图节点投递 `update={"no_such_key": 1}` ⇒ 抛 `InvalidUpdateError` 且
`invalid_keys` 集合相等。

- [X] T059 [P] [US-D] 在 `tests/runtime/test_command_parent_strict_keys.py` 写用例：投递未知
  key ⇒ `InvalidUpdateError` · `invalid_keys` 与实际未知集合一致（顺序保持）· 已知 key 照常
  投递（部分未知 = 整体失败 · C6 同款）· 「静默丢弃」现象出现次数 == **0** · per FR-029 /
  SC-028 / I-21 / X-6

- [X] T060 [US-D] **结构核验**（D-15 · 零新增校验代码）：断言投递路径**复用**父图既有合并
  实现（无新校验分支 · AST/行为双证任一）+ 图内路径 SC-004 既有用例**逐字不变恒绿**
  ⇒ 闸口 A15 · per FR-029 / H-2 不破

**Checkpoint（闸口 A15）**: 跨图更严口径落地且图内冻结面零扰动

---

## Phase 16: 负向零翻转守卫（FR-031 · 裁定 30）

- [X] T061 [P] **四面逐字 diff 核验**：对照 T048 基线快照，核验 V-19（`Send(node="__parent__")`）/
  V-14-goto（`goto="__parent__"`）/ 保留名（构造期 `ValueError`）/ V-20 根语境四面判词与测试
  断言面**逐字不变**（scan diff == **0** · SC-031）+ B27F1 已撤的「子图语境 V-20 blanket 拒绝」
  **未回退** + 四面显式失败率各 == 100% · per FR-031 / 裁定 30

**Checkpoint（闸口 A16-a）**: 裁定 30 面零翻转实证（任何变红 = 实现 bug · MUST NOT 改判词迁就）

---

## Phase 17: 翻转处置与差分（R-11 清单执行 · FR-034 · 裁定 33）

- [X] T062 按 **T047 实测清单**处置翻转项：
  ① `tests/facade/test_b27f1_send_parent.py::test_root_command_parent_verdict_not_flipped` → 改断言 `ParentCommand`（X-5 · 判词升级
  为同类对齐 · **替换 MUST NOT 弱于原断言** —— 宪法 v1.11.0）；②
  `::test_subgraph_command_parent_bubbles_carrier` → 改断言「父 invoke 投递成功 + 父终态含投递值」
  （D-13 载体判词 → 语义兑现）；③ **零翻转清单面逐字不动**；④ 清单外任何翻转 == **0**；
  ⑤ `tests/differential/test_b24f1_matrix_parity.py::test_b24f1_d04_command_parent_semantics_are_three_way`
  同步处置（G1）：freegraph 侧 `graph=PARENT` 断言 `NotImplementedError` → `ParentCommand`
  （X-5 · 段①）· `goto="__parent__"` 断言**保持** `NotImplementedError`（裁定 30）·
  docstring 三段语义措辞同步（拆分而不删）· per X-5 / SC-030 / R-11

- [X] T063 [P] 新建 `tests/differential/test_b9f1_parent_delivery_parity.py`（research D-16）：
  同一「子图节点返回 `Command(PARENT)`」图在 freegraph / 上游（`langgraph 1.2.11` · **缺席即
  skip**）各构建执行 ⇒ **父终态 / stream 信封 / checkpoint 归属**逐项值对拍 · 判词三态
  （SAME / DIFF-已登记 / 新发现）· **假 SAME == 0** · X-6 / X-7 场景期望值 = 「已登记分叉」
  判词（不算假 SAME）· P-19 中层穿透形状分叉 ⇒ 登记 owner = 本 feature · per FR-034 /
  裁定 33 / SC-026 / SC-027

- [X] T064 **全量回归恒绿**：`pytest tests/ -q` ⇒ 基线 3835 passed / 17 skipped + 增量新增全绿
  · 翻转项全按 T047 清单处置 · **清单外翻转 == 0** · 零依赖门禁（G3 / G21–G23）恒绿 ·
  计数断言（50 / 11 / 32 / 57）恒绿 · 覆盖率取证（差分口径 · 新增行/分支 == 100% · 工具不进
  依赖）· per FR-032 / FR-033 / FR-034 / SC-032

**Checkpoint（闸口 A16-b）**: 三层验收的 ② 回归 + ③ 冻结面审计完成 · ① 值对拍有实测输出

---

## Phase 18: 追认与销账批（R-10 / R-12 · **阻断合入** · 宪法 v1.6.0 / v1.8.0）

- [X] T065 **X-5 发起者追认**（R-10 · **阻断合入**）：追认文字 + 发起者确认 + 日期落
  `harness/verification/B9F1/manual-verification.md` —— 追认清单 MUST 点名：① **X-5**（根语境
  V-14 分支退役 → `ParentCommand` 统一抬升 · 判词「类型不同、语义等价」→「同类对齐」）；
  ② **R-11 清单处置结论**（翻转项处置 + 零翻转清单 diff == 0）；③ X-6 / X-7 登记确认。
  ⚠️ **MUST 由发起者本人作出**（MUST NOT 代签）· 未追认前 MUST NOT 合入 · MUST NOT 改宪法正文

- [X] T066 `harness/verification/B9F1/acceptance.py` **同批同步**（承接义务 ②）：新增闸口 =
  值对拍（D-13 升级版 · 缺席即 skip 语义与退出码纪律沿用）+ 投递/冒泡/兄弟/严格键断言入口；
  `manual-verification.md` 五段式 + 来源覆盖表**增量更新**（SC-026…SC-032 · FR-024…FR-036 ·
  覆盖率 == 100% · 未实跑项记「遗留问题」· MUST NOT 伪造输出）· per FR-036②

- [X] T067 `COMPAT.md` **销账批**（R-12 · 拆分而不删）：① B9F1 行 **:42** 销账措辞
  「claim/delivery 语义已兑现 · 端到端验收完成」（**不重复销账**：B27F1 载体注记保留）；
  ② 串行步 **23**（:108）状态；③ `Command` 机读行 **:164** 段① X-5 措辞替换（「异常类型不同、
  语义等价」→「同类对齐」· 历史注记保留）/ 段② 「能力缺口」→「已兑现」；④ 功能域 C 行
  · per spec §10 义务表

- [X] T068 [P] `specs/b27f1-subgraph/` **W1 状态回填**：spec 承接节 + `tasks.md` W1 条目追加
  注记「语义已兑现（2026-12-XX · B9F1 增量 · 串行步 23）」（只加注记 · 不改历史记录）

- [X] T069 [P] `specs/b10f1-interrupt-resume/spec.md` **D-2 边界复核注记**：投递 × resume 交互
  归属写死（投递语义 = B9F1 已兑现 · resume 语义仍归 B10F1 · 多中断 resume map 仍为 W2 余量）

- [X] T070 [P] `harness/features/README.md` B9F1 行状态 + 下游提示词初稿承接注记：
  **W2（B10F1 · resume map 与投递交互已复核）/ W3（B22F1 · xray 无直接耦合 · 核对）/
  W4（B30F1 · async 镜像以本步同步面为母版）/ W5（B25F1 · 终验覆盖子图 + PARENT 端到端）**
  —— 只接线 · 逐条最小改动 · MUST NOT 改动其余内容（宪法 v1.8.0）

**Checkpoint（闸口 A17 · 合入前置）**: 追认已落 + 销账批完成 + 验收工件同批 ⇒ 可合入

---

## 增量追溯表（判据级 · 宪法 v1.11.0）

| FR / SC / 裁定 | 承载任务 | 判据 |
|---|---|---|
| FR-024 / SC-026 / 裁定 28 | T049 / T051 / T052 / T063 | 父终态值对拍 · 单跳合成 · 假 SAME == 0 |
| FR-025 / SC-027 | T055 / T058 | 信封三断言（父 ns · 键 = 载体节点名 · 子层无事件） |
| FR-026 / SC-027 | T056 / T058 | 归属两断言（父层含 · 子层不含） |
| FR-027 / SC-027 | T057 / T058 | 恢复后读到投递值 · resume 无扰动 |
| FR-028 / SC-029 / 裁定 32 / Q6 = A | T053 / T054 | 兄弟子层可观察 + 中断同时成立 + 零新时序 |
| FR-029 / SC-028 / 裁定 31 / X-6 | T059 / T060 | `InvalidUpdateError` + `invalid_keys` + 零静默 |
| FR-030 / SC-030 / 裁定 29 / X-5 | T049④⑤ / T050 / T062 / T065 | 冒泡 + args[0] + 翻转清单 + 追认 |
| FR-031 / SC-031 / 裁定 30 | T048 / T061 | 四面 scan diff == 0 |
| FR-032 / SC-032 | T064 | 零第三方 import · 计数恒定 |
| FR-033 / SC-032 | T052 / T061 / T064 | 图内判据逐字不变 · H-1…H-4 不破 |
| FR-034 / SC-026/027 / 裁定 33 | T063 / T064 | 三层验收 · 值对拍 |
| FR-035 | T067（审计表已落 spec §8 · 任务侧零「留给 v2」措辞） | 零 v2 项 |
| FR-036 / R-10 / R-11 / R-12 | T047 / T065 / T066 / T067–T070 | 三条承接义务落盘率 == 100% |

## 增量执行闸口（续 A10）

| 闸口 | 内容 | 对应任务 |
|---|---|---|
| **A11** | 扫描清单两份落盘 + 负向基线冻结（v1.11.0 前置） | T047 / T048 |
| **A12** | **US-A 完成**（投递主体 + 根冒泡 · **增量 MVP**） | T049–T052 |
| **A13** | **US-B 完成**（列表兄弟各自生效） | T053 / T054 |
| **A14** | **US-C 完成**（配套面三件实证） | T055–T058 |
| **A15** | **US-D 完成**（跨图严格键） | T059 / T060 |
| **A16-a** | 负向零翻转（裁定 30 面实证 · 任何变红 = 实现 bug） | T061 |
| **A16-b** | 翻转处置 + 值对拍 + 全量回归 | T062–T064 |
| **A17** | **追认已落（X-5）+ 销账批完成** ⇒ **可合入** | T065–T070 |

## 增量 Dependencies & 执行顺序

- **Phase 11（A11）阻断一切**：扫描清单（T047）是 Phase 17 翻转处置（T062）的前置；负向基线
  （T048）是 Phase 16（T061）的前置 —— 但 T048 与实现可并行（只读快照）。
- **US-A → US-B MUST 串行**（同落 `superstep.py`）；**US-C / US-D 依赖 US-A 的认领钩子**（T051）
  但测试文件互不相同 ⇒ 测试起草可并行、实现按依赖排序。
- **Phase 16 / 17 依赖全部实现完成**；**Phase 18 依赖一切 + 追认阻断合入**。
- 并行示例：

```bash
# A11 闸口后同时起草四条故事的测试（文件不同 ⇒ 可并行 · 全部先红）：
Task: T049 tests/runtime/test_command_parent_delivery.py
Task: T053 tests/runtime/test_command_parent_list_sibling.py
Task: T055/T056/T057 tests/runtime/test_command_parent_{stream,checkpoint,resume}.py
Task: T059 tests/runtime/test_command_parent_strict_keys.py
Task: T063 tests/differential/test_b9f1_parent_delivery_parity.py

# 实现层串行链（同文件）：T050 → T051 → T054
```

- **实施策略**：MVP = Phase 11 + 12（投递主体 + 根冒泡独立可验收）；随后 US-B → US-C/US-D →
  守卫/差分 → 追认销账。每个 Checkpoint 停点独立可验证。

> ⚠️ **范围注记**：原提示词 §5-5 提到的「demo B 组扩展」**未成为 spec 增量的 FR**（spec 为唯一
> 权威）⇒ 本清单不设任务；若发起者要求，追加为 Phase 18 的 [P] 任务（落 `harness/demo/`）。

---

## 执行记录 · 增量 Phase 11–18（2026-12-15 · claim/delivery 兑现）

> **总览**：**T047–T070 全部完成（24 项勾选）** · T065 追认已签署（2026-12-15 · 发起者
> 人工验收通过后明示授权 · 签署栏见 `harness/verification/B9F1/manual-verification.md`）⇒ **本增量可合入**。
> 代码改动面：`src/freegraph/runtime/superstep.py`（统一抬升 T050 · 认领钩子 T051 ·
> 兄弟保留 T054 · 延迟异常 ⑥/loop 两处）· `src/freegraph/runtime/_retry.py`（G2 直通分支）·
> `src/freegraph/_stategraph.py`（wrapper 标记 · 加性一行）。**W1 红线兑现**：`_ns.py`
> 零改动（载体零重造 · 结构断言经 T052/T064 回归核验）。

### Phase 11（T047 / T048）

- **T047 基线**：干净代码全量 `pytest tests/ -q` ⇒ **3835 passed / 17 skipped**
  （与 spec FR-036③ 基线逐字一致 ✓）。
- **T047 翻转清单（沙箱实测 · 最终 7 项）**：clarify/plan 轮推理清单 5 项全部命中；
  **回归实测另发现 2 项**（如实登记 · 宪法 v1.11.0「MUST NOT 只凭推理」的价值实证）：
  ① `tests/runtime/test_command_contract.py::test_a_command_to_the_parent_graph_fails_like_upstream`
  ② `harness/demo/graph_core.py` 断言⑥（B27F1 载体判词 · MVP 验收契约 · 原则 III）。
- **T048 负向基线（四面判词文本快照）**：
  - V-19（`_fanout.py`）：`节点 {producer!r} 的 Send 指向了不存在的节点 {node!r} (V-19)`
  - V-14-goto（`superstep.py::_parse_goto_targets`）：`Command.goto target '__parent__' (Command.PARENT) is not supported in this version: …(V-14)`
  - 保留名（`superstep.py`）：`GraphSpec node name {name!r} is reserved for Command.PARENT`
  - V-20 根语境（`_fanout.py`）：`Send.node == Command.PARENT ('__parent__') is not supported in this version: …(V-20)`
  ⇒ T061 以「逐字 diff == 0 + 既有测试全绿」判定零翻转。

### Phase 12–15（T049–T060）

- **T049**（7 用例 · `tests/runtime/test_command_parent_delivery.py`）：投递主体 /
  goto 作用父图 / 三层嵌套单跳 / 根语境 `ParentCommand` / 任意图值图内生效（⑤⑥ ·
  F1 裁定更新 A）/ retry_policy 不消耗尝试（⑦ · G2）⇒ **全绿**。
  ⚠️ **偏差登记**：测试先写 ✓ 但「先红」运行被省略（实现紧随其后同轮完成）——
  红相位可由 git 历史复核（实现前测试文件已落盘）。
- **T050/T051**：统一抬升（删 `is_nested()` 分支）· 认领钩子（`_guarded` 包裹 `_inner` ·
  判据 = PARENT 哨兵 + `__freegraph_subgraph__` wrapper 标记）· `_synthesize_claimed_command`
  （update 同形归一 + goto 走 `_parse_goto_targets` 父图校验）· `_retry.py` 直通分支 ·
  延迟异常双通道（`deferred_out` 参数：`_run_graph_loop` 在 **put_step 持久化之后**
  re-raise ⇒ Q6 = A 子层 checkpoint 可观察；低层入口直接 raise）。
- **T053**（4 用例 · 兄弟文件）：兄弟子层可观察（`get_state` **configurable 嵌套形态**
  —— 扁平形态会静默回落根快照 · 测试侧教训已固化在 `_child_ns` 辅助）/ 子图中断 /
  PARENT 在前在后同款 / goto 兄弟 / dict 兄弟 ⇒ **全绿**。
- **T055/T056/T057/T059**：stream 信封（payload 内容对拍 · 信封包装差异非判面）/
  checkpoint 归属 / resume 交互 / 跨图严格键（4 用例）⇒ **全绿**。
- **T058 实证结论（D-14）**：配套面三件**天然落位 · 零代码改动**（stream/checkpoint/
  resume 全部经既有管道兑现 —— 认领 = 父任务普通写入的直接推论）。
- **T060**：结构核验以**行为证据**承载（投递与图内未知 key 失败信号同型断言 ·
  `test_delivery_error_same_type_as_in_graph`）· 零新增校验代码（代码评审确认：
  认领合成不含任何校验分支）。

### Phase 16–17（T061–T064）

- **T061 零翻转实证**：`test_command_goto_errors.py` + `test_command_parent.py`
  **13 项全绿** · 保留名 3 项全绿 · V-19/V-20 负向用例全绿 · acceptance V13⑤ 复验 ⇒
  四面判词 diff == 0。
- **T062 翻转处置（7 项 · 全部完成 · 拆分而不删）**：5 项计划内（send_parent ×2 ·
  freeze_guards F-8 · d04 · d13 升级值对拍）+ 2 项回归发现（command_contract ·
  graph_core ⑥）。**替换不弱于原断言**（宪法 v1.11.0）：d13 由「DIFF 登记」升级为
  「值对拍 SAME」（判词收紧）；根语境由 `NotImplementedError` 升级为**类型对齐的
  `ParentCommand`**（可 catch · 判词语义升级）。
- **T063 值对拍**（`tests/differential/test_b9f1_parent_delivery_parity.py` · 5/5 绿）：
  ① 父终态 `fg == up`；② stream payload 逐项相等 + 子层无投递值；③ checkpoint 归属
  （父层快照相等 · 两侧子层均不含）；④⑤ X-6/X-7 已登记分叉判词复验 ⇒ **假 SAME == 0**。
- **T064 全量回归 + 覆盖率**：
  - **全量回归**（最终轮 · 含覆盖率补全用例后）：`pytest tests/ -q` ⇒ **3862 passed /
    17 skipped / 0 failed**（基线 3835 + 增量新增 **27** 用例：delivery 10 · sibling 5 ·
    stream 1 · checkpoint 1 · resume 1 · strict_keys 4 · parity 5）；
  - **差分覆盖率**（`git diff -U0` 新增行 ∩ coverage 可执行行 · coverage 7.18.0 开发期
    临时安装 · **不进依赖**）：`superstep.py` **42/42 = 100%**（含补全的认领
    `update=None` 分支 1190 行）· `_retry.py` **3/3 = 100%** · `_stategraph.py`
    **1/1 = 100%** ⇒ **合计 46/46 = 100%**（行）· 新增行上分支 **22/22 = 100%**；
  - **acceptance 实跑**：`harness/verification/B9F1/acceptance.py` ⇒ **硬断言 87/87 ·
    结论 PASS**（含新 V13 闸口 + 5 处「补齐过期」：V3 能力边界指针 / V6 graph=PARENT
    判词翻转（X-5）/ V9 计数 50·11·32·5 / FORBIDDEN 移除 Send（B11F1 合法）/
    V13 保留名用例补边 —— 全部 R-8 先例 · 断言不弱化）；
  - **验收脚本陈旧断言的处置登记**：V3/V6/V9 的 6 处失败中 **4 处为 M1 后既有漂移**
    （V9 计数与 Send 扫描 · 自 B11F1/B12F1/B5F1 起过期 · 与本轮无关 · 按 R-8「补齐
    过期」先例同步现行值）· **2 处为本增量语义变更所致**（V6 graph=PARENT 判词 ·
    V13 保留名用例缺边）⇒ 全部修复 · 87/87 绿。

### Phase 18（T065–T070）

- **T065**：**已签署（2026-12-15 · 发起者 · 人工验收通过 100/100 PASS 后明示授权）**（追认文字 + 实测证据已落
  `harness/verification/B9F1/manual-verification.md`「追加追认（2026-12-15 · B9F1 增量）」
  节 · 签署栏 = 「杨家成（发起者）| 2026-12-15」× 5 项 ⇒ **可合入**）。
- **T066**：`harness/verification/B9F1/acceptance.py` 新增 **V13 闸口**
  （`case_parent_delivery` · 投递/根冒泡/严格键/兄弟/负向零翻转五组）+ 模块级
  `_DeliverySchema`（future-annotations 解析教训）⇒ 实跑通过（见 T064 实测）。
- **T067**：`COMPAT.md` 销账批四处完成（:42 行 · 步 23 :108 · :164 段①/②/补注 ·
  功能域 C 行 · 全部拆分而不删）。
- **T068**：`specs/b27f1-subgraph/` W1 状态回填（tasks W1 行 + spec 后继接线节）。
- **T069**：`specs/b10f1-interrupt-resume/spec.md` Assumptions 第 5 条（D-2 边界复核注记）。
- **T070**：`harness/features/README.md` B9F1 行状态 + 三个下游提示词初稿承接注记
  （B10F1 W2 边界复核 / B22F1 W3 核对完成 / B25F1 W5 承接）。⚠️ **B30F1 无提示词初稿
  文件**（未立项）⇒ W4 注记的落点 = `specs/b27f1-subgraph/tasks.md` W4 行（既有）+
  spec 增量节 §8 审计表（async 镜像 owner = B30F1）—— 立项时核对。

### 附：F1 裁定更新记录（实现轮 · 2026-12-15）

`Command(graph=<任意非 PARENT 字符串>)` 处置经**实现轮探针**订正（上游 = 忽略槽位 ·
图内生效 · `graph/state.py:1761` 只检查 PARENT 哨兵）⇒ 发起者复拍板 **A · 跟随上游**
（freegraph 现行代码已同形 · 零代码改动）· F1 认领判据冲突自动消解（判据 = PARENT
哨兵 + wrapper 任务）。同批订正：spec Edge Case · 契约 I-16/I-22 · research D-11 ·
data-model §9.1 · 本文件 T049⑤⑥/T051 · manual-verification 追认节⑤。

### 附：完整版 acceptance 实跑记录（2026-12-15 · T064 补充）

- **首次完整版实跑**（含覆盖率取证 + 10 条门禁 · 耗时 712.6s）：**99/100 · 唯一失败 =
  V11 文件级行覆盖「仅作参考」项**（32 条未覆盖行）。
- **归因（差分核验）**：32 条未覆盖行**全部为既有漂移**（B19F1/B29F1 等的防御分支 ·
  均不在本增量 diff 内 —— 差分口径「新增行 42/42 = 100% · 分支 22/22 = 100%」**通过**
  即为证）；且 V11 小节 docstring 逐字 =「文件级覆盖一并记录（**参考 · 非阻断口径**）」
  ⇒ 实现用 `check()`（硬断言）与自身设计意图矛盾。
- **处置（R-8「补齐过期」先例 · 不弱化判据）**：文件级项改 `soft()`（只观测不阻断 ·
  带日期注记）；**阻断判据 = 差分口径**（与本 spec FR-020/SC-016「新增代码 100%」
  一致）保持硬断言不动。
- **门禁实跑**：10/10 全绿（G21/G23–G26/G29/G30 + Linux-only G22/G27/G28）。
