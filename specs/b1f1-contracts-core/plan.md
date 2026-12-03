# Implementation Plan: 契约层骨架（四核心类型 + 异常体系 → 23 符号载体）

**Branch**: `b1f1-contracts-core` | **Date**: 2026-11-05（**2026-12-03 载体对齐增量修订**） | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/b1f1-contracts-core/spec.md`

**feature ID**: `B1F1`（M0 地基 · v1 首个 feature）

---

## Summary

交付 freegraph 的**唯一数据与类型契约层**——一个位于 `src/freegraph/contracts/` 的子模块。
本 feature **不交付任何运行时行为**：无调度、无 channel、无状态读写、无公开 API 门面。
它交付的是后续全部 feature 都要引用的类型地基，并且这块地基**不依赖任何 freegraph 内部模块**
（ARCH-2），使跨仓库姊妹项目 freechain 能只取契约而不拖进运行时。

**2026-11-05 基线**：8 个公开符号（四核心类型 + 异常体系）。
**当前代码（P3 + B11F1）**：22 个公开符号。
**2026-12-03 增量后**：**23 个**（+`TimeoutPolicy`，见 spec FR-106 / FR-107）。

本计划以 **2026-12-03 载体对齐增量**为主体；2026-11-05 的计划内容保留为历史基线，凡与新载体
冲突处以本计划与 spec 的 `## 2026-12-03 B1F1 载体对齐（增量）` 为准。

### 当前冻结面（增量后）

| 冻结项 | 内容 |
|---|---|
| 公开符号面 | **恰好 23 个**：22 个现行符号 + `TimeoutPolicy`（权威：B2F1 `contracts/public-api.md` §0） |
| `Send` | 可变类、可哈希、字段 `node` / `arg` / `timeout: TimeoutPolicy \| None` |
| `Command` | 四语义位；`goto: str \| Send \| Sequence[str \| Send] \| None = ()`；`Command()` 合法；`PARENT == "__parent__"` |
| `StateSnapshot` | **八字段**（`values` / `next` / `config` / `metadata` / `created_at` / `parent_config` / `tasks` / `interrupts`） |
| `RunConfig` | **九字段**；`run_id: uuid.UUID \| None`；`recursion_limit: int = 10007` |
| `Interrupt` | 非 frozen `dataclass(init=False, slots=True)`；`id="placeholder-id"`；`from_ns` / `interrupt_id` |
| `PregelTask` | `NamedTuple`（七字段；`path` 必填） |
| `TimeoutPolicy` | frozen dataclass；`run_timeout` / `idle_timeout` / `refresh_on` + `coerce` |
| 异常属性名 | `invalid_keys` / `recursion_limit` + `current_step` / `payload`（`payload` 为 `tuple[Interrupt, ...]`） |
| 文档合规 | `THIRD_PARTY_NOTICES` + `README.md` 的「API 兼容矩阵」—— 覆盖 **23 个**符号 |

---

## 2026-12-03 载体对齐增量（本计划的主体）

### 目标与边界

**目标**：让 B1F1 的**载体层**与 `COMPAT.md` 的「B1F1 契约层 · 改」（撤销 **Y-01** / **Y-03**）以及
上游 `langgraph 1.2.11` / `langchain-core 1.8.4` 对齐。

**边界**：只改 `src/freegraph/contracts/` 的载体 + 同批测试 / 文档；**MUST NOT** 改运行期行为。
逐项承接方：`Send` fan-out = **B11F1**；`Send.timeout` 执行 = **B29F1**；`Command.goto` 解析 =
**B9F1**；`Interrupt` 生成 / resume = **B10F1**；`RunConfig.run_id` 事件 / span =
**B8F2 / B18F1 / B19F1**；`recursion_limit` = **B13F1**；`PregelTask` 生成 =
**B8F2 / B12F1 / B14F1**。

### 变更清单（C-101…C-107）

| # | 变更 | spec | 运行期承接方 | 同批测试 / 文档 |
|---|---|---|---|---|
| **C-101** | `Send` 可变 + 可哈希 + `timeout`；`hash` 含 `arg` / `timeout`；arg 不可哈希时 `hash` 抛 `TypeError` | FR-101 | B11F1 / B29F1 | `tests/runtime/test_send_contract.py` |
| **C-102** | `Command.goto` 缺省 `None → ()`；`Command()` 合法、无构造期校验；显式 `None` 与空序列可区分 | FR-102 | B9F1 | `tests/contracts/test_types.py`、`test_b24f1_matrix_parity.py` |
| **C-103** | `RunConfig` 注解：`run_id: uuid.UUID \| None`、`recursion_limit: int = 10007` | FR-103 | B8F2 / B18F1 / B19F1 / B13F1 | `tests/contracts/test_types.py`、`test_span_ids.py` 等 |
| **C-104** | `Interrupt` 非 frozen、`id="placeholder-id"`、`from_ns` / `interrupt_id`；不可哈希 | FR-104 | B10F1 | `test_superstep_errors.py`、持久化 JSON 用例 |
| **C-105** | `PregelTask` → `NamedTuple`（`path` 必填、可位置构造 / 下标 / 解包） | FR-105 | B8F2 / B12F1 / B14F1 | `test_b19f1_contracts.py`、`test_b20f2_contracts.py`、`test_sqlite_saver_json.py` |
| **C-106** | 新增公开 `TimeoutPolicy` + `coerce`；`Send.timeout` 归一为 `TimeoutPolicy \| None` | FR-106 | B29F1（执行） | 新载体测试 + 22→23 计数门禁 |
| **C-107** | 公开符号面 22 → 23；B2F1 public-api §0 / G7 / G12 同步 | FR-107 | — | `test_architecture.py` 等 6 个计数门禁 + 文档 |

### 实施阶段

**P0 · 契约载体（`src/freegraph/contracts/types.py`）**

1. `Send`：去掉 `frozen=True` 与 `__hash__ = None`；新增
   `timeout: TimeoutPolicy | None = field(default=None, kw_only=True)`（**keyword-only**，
   上游 `Send.__init__(..., *, timeout=...)`）；构造时经 `TimeoutPolicy.coerce` 归一；
   实现 `__hash__ = hash((node, arg, timeout))`、逐字段 `__eq__`、
   `timeout is None` 时省略 `timeout` 的 `__repr__`。
2. `TimeoutPolicy`：新增 `@dataclass(frozen=True, slots=True, kw_only=True)`，字段
   `run_timeout` / `idle_timeout` / `refresh_on`；新增 `coerce` 类方法（**构造期不校验**，
   非正超时 / 非法 `refresh_on` 只在 `coerce` 拒绝；`timedelta` 入参归一为
   `value.total_seconds()` 的 **float 秒**）。
3. `Command`：`goto` 缺省改 `()`；删除「三语义位全空抛 `FreegraphError`」的构造期校验
   （当前代码已删除，确认 docstring 与测试同步）。
4. `Interrupt`：改 `@final @dataclass(init=False, slots=True)`（非 frozen）；自定义
   `__init__(value, id="placeholder-id")`；新增 `from_ns`（`hashlib.blake2b(..., digest_size=16)`）
   与 `interrupt_id` 属性（`DeprecationWarning`）。
5. `PregelTask`：改 `NamedTuple`，字段顺序与上游一致、`path` 无缺省。
6. `RunConfig`：`run_id: uuid.UUID | None`、`recursion_limit: int = 10007`；`__post_init__`
   仍只做容器拷贝、不做值校验。

**P1 · 公开面（`src/freegraph/contracts/__init__.py`）**

- `__all__` 增加 `"TimeoutPolicy"`（23 个）；docstring 的「22 个」改为「23 个」。
- **不**要求 `freegraph.graph` 门面转出 `TimeoutPolicy`（B2F2 快照不变）。

**P2 · 同批测试（B1F1 合入时必须全绿）**

- 载体断言：`test_types.py`（`Command().goto == ()`、`RunConfig` 注解 / 默认值）、
  `test_send_contract.py`（可变 / 可哈希 / `timeout` / arg 不可哈希）、
  **`test_timeout_policy.py`（新建）**、**`test_interrupt.py`（新建；缺省 id /
  from_ns / interrupt_id / 不可哈希）**、**`test_interrupt_parity.py`（新建；与 B10F1 摘要对拍）**、
  **`tests/facade/test_facade.py` 的 `TestSend`**（frozen / unhashable / 字段
  `node,arg` → 可变 / 可哈希 / `node,arg,timeout`）。
- 载体形态：`test_b19f1_contracts.py` 与 `test_b20f2_contracts.py`
  （`dataclasses.fields(PregelTask)` → `PregelTask._fields`）；
  `test_sqlite_saver_json.py` 两处 `PregelTask` 构造补 `path=()`。
- DIFF 撤销：`test_b24f1_matrix_parity.py` 的 `Y-01` / `Y-03` 断言改为「已撤销 / SAME」；
  **`tests/contracts/test_b24f1_compat.py`** 的 API 矩阵 `27 → 28`，`Command` 行的
  `Y-01` / `DIFF` 与 `Send` 行的 `不可变` / `Y-03` 断言同步。
- 符号计数（22 → 23）：`test_architecture.py`（**三处**：解析器 `len(symbols)`、
  `set(new)` 内联集合、`test_all_twenty_two...` 的 `len(symbols)`；并改 20/22 docstring）·
  `test_command_purity.py` · `test_parse_contract.py` · `test_read_contract.py` ·
  `test_interrupt_contract.py` · `test_b19f1_contracts.py`。
- 门面快照：`Send` / `Command` / `RunConfig` 的签名变化 ⇒ **必须**用
  `pytest tests/facade/test_api_snapshot.py --update-api-snapshot` 重新生成
  `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` 并提交；
  `TimeoutPolicy` 不进面门，但不是「快照不变」的理由。

**P3 · 文档与冻结面**

- `specs/b1f1-contracts-core/contracts/public-api.md`：**历史快照**，加「已被 2026-12-03 增量取代、
  符号面以 B2F1 为准」的指路注记；**不改写 8 符号历史**。
- `specs/b2f1-contracts-protocols/contracts/public-api.md`：§0 增 `TimeoutPolicy`（22 → 23）、
  更新 G7 / G12、`Send` / `Interrupt` / `PregelTask` / `RunConfig` 行。
- `COMPAT.md`：**撤销 Y-01 / Y-03**；更新 B1F1 / B11F1 行与 `Command` / `Send` / `RunConfig` /
  `Interrupt` / `PregelTask` 行、`## 4` 第 2 步、`## 4.3` 依赖边说明；**第三列等价程度保持
  「部分等价」不变**，只改差异说明（发起者 2026-12-04 裁定 A）。
- `README.md` 兼容矩阵：补 `TimeoutPolicy` 行并更新 `Send` / `Command` / `Interrupt` /
  `PregelTask` / `RunConfig` 的差异说明；**第三列等价程度保持「部分等价」不变**。
- `harness/verification/B1F1/manual-verification.md`：记录 **TimeoutPolicy 破 22 符号冻结面**
  的发起者追认。

**§E 收口（2026-12-04 · 发起者裁定）**

- **§E1 摘要算法**：保留契约层与 B10F1 两份 blake2b-128 实现；在
  **`tests/runtime/test_interrupt_parity.py`** 加「同一 `ns` → 相同 id」对拍断言（T043；
  放在 runtime 以避免 `tests/contracts` 的内部 import 门禁）。**不改运行期**。
- **§E2 `Send.timeout` 落盘**：确认 `persistence/_json.py` **不序列化** `Send` ⇒ B1F1 不改持久化；
  B14F1 / B15F1 若将来落盘 `Send`，须自行处理 `TimeoutPolicy`。
- **§E3 静态类型**：**B1F1 不启用类型检查门禁**；测试保留字符串 `run_id`（契约层不校验值）；
  若将来加门禁再加 `# type: ignore`。**不改运行期**。

**P4 · 下游回溯修订**

- **B9F1**：`goto` 缺省 `()`（运行期已兼容，仅文档 / 契约措辞）。
- **B10F1**：`Interrupt` 载体（`from_ns` / `interrupt_id` / 非 frozen / 缺省 id）。
- **B11F1**：`Send` 载体（可变 / 可哈希 / `timeout`）；只补运行期 fan-out，不重复改载体。
- **B13F1**：`recursion_limit: int = 10007` 与「None = 未提供」措辞（运行期 `resolve_limit` 不变）。
- **B18F1 / B19F1 / B20F1 / B20F2**：`run_id` 注解对齐 / 运行期仍为字符串。
- **B14F1 / B15F1**：`PregelTask` / checkpoint JSON 载荷；**已确认 `_json.py` 不序列化 `Send`**，若将来落盘须处理 `TimeoutPolicy`。

**P5 · 验收**

- 全量 pytest 绿（含运行期既有用例）。
- 公开符号面集合相等断言 = 23。
- `git diff` 只落在 `contracts/` 载体与同批测试 / 文档（不触碰运行期模块）。
- 人工验证记录含发起者追认。

### 退出条件

- spec 的 FR-101…FR-111 与 SC-101…SC-107 全部有可判定断言；
- `TimeoutPolicy` 的 22 → 23 变更已在 B2F1 public-api、COMPAT、README、manual-verification 四处登记；
- **Y-01 / Y-03 不再作为「现行 DIFF」出现**（改为「已撤销 / SAME」）；
- 不改变任何运行期行为（由既有运行期测试全绿证明）。

---

## Technical Context

**Language/Version**: Python ≥ 3.11（仓库 `pyproject.toml` 的 `requires-python = ">=3.11"`；本机开发环境实测 CPython 3.12.3，隔离验收另在 CPython 3.11.16 上实测）。**typing 构件上限 = 3.11**：MUST NOT 使用 `TypeAliasType`(3.12) / `override`(3.12) / `ReadOnly`(3.13) / `TypeIs`(3.13) 或 PEP 695 `type` 语句——由**架构门禁 G9** 静态断言把关。**新增载体只用 3.11 标准库**：`uuid.UUID` / `datetime.timedelta` / `hashlib` / `typing.NamedTuple` / `typing.final`。

**Primary Dependencies**: **无**（基础安装零第三方运行时依赖）。`TimeoutPolicy` 的 `coerce` 只用标准库 `float` / `timedelta`，**不引入** `xxhash`（`Interrupt.from_ns` 用 `hashlib.blake2b`，与 B10F1 同算法）。测试期依赖 `pytest`（开发期工具，**不进发行包**的 `dependencies`）。

**Storage**: N/A —— 本 feature 无持久化。`StateSnapshot` 仅为**类型定义**；其存取由 B14F1 / B15F1 实现。**已确认** `persistence/_json.py` 不序列化 `Send`（见 spec §E2 / 下方 §E 收口）；若 B14F1 / B15F1 将来落盘 `Send`，须处理 `TimeoutPolicy`。

**Testing**: pytest（开发期实测 7.4.4）+ 标准库 `unittest.mock` / `subprocess` / `ast`。架构断言（顶层包惰性、契约层零内部 import、依赖闭包）**必须在子进程中执行**——测试进程自身已导入 pytest，无法用同进程 `sys.modules` 判定。

**Target Platform**: 任意 CPython 3.11+ 平台（Linux / macOS / Windows）。无平台特定代码、无 C 扩展、无文件 IO 契约。

**Project Type**: library（Python 库；发行名 = 导入名 = `freegraph`，契约层为**主发行包内的子模块**，不拆独立发行包 —— D1 已拍板）。

**Performance Goals**: 隔离 venv 中 `python -c "import freegraph.contracts"` 的**墙钟 < 300 ms**（含解释器冷启动）。本机实测基线：解释器启动 ≈ 30 ms ⇒ 预算取 300 ms 留足余量。

**Constraints**:

- **零**第三方运行时依赖（基础安装闭包 MUST 为空集）；**不得**引入 pydantic / xxhash。
- **typing 构件上限 = 3.11**（宪法 v1.3.0 · G9）。
- **构造期校验现行只剩一条**：`RunConfig.from_dict` 遇未知键；`Command()` 三语义位全空的校验
  **已删除**（FR-102）；其余一律只做类型注解、不校验值。
- **容器防御性拷贝**：`StateSnapshot` 只拷 `metadata`（`None` 时跳过）；`RunConfig` 拷
  `metadata` + `tags` + `configurable`；均为**浅拷贝**。
- **载体形态**：`Command` / `StateSnapshot` / `RunConfig` / `TimeoutPolicy` = frozen dataclass；
  `Send` = 可变类；`Interrupt` = 非 frozen dataclass；`PregelTask` = `NamedTuple`。
- 契约层**零** freegraph 内部模块 import（ARCH-2 / FR-008）。
- 顶层包**惰性**；**零出站**、**不读任何环境变量**；每个新源文件带署名头；`py.typed` 随包发布。

**Scale/Scope**（实现后回填实测值）：当前 `types.py` 341 行 + `errors.py` 129 行 +
`contracts/__init__.py` 54 行；增量后预计新增 `TimeoutPolicy` / `Interrupt.from_ns` /
`Send` 可变化 / `PregelTask` NamedTuple 约 80–120 行。公开符号面 **23 个**。

---

## Constitution Check

*GATE: Must pass before feature 0 research. Re-check after feature 1 design.*

| 宪法条款 | 要求 | 本 feature 的满足方式 | 判定 |
|---|---|---|---|
| **原则 I** 零 LangSmith 依赖 | 依赖树无 `langsmith` / `langchain*` / `langgraph*`；不读相关环境变量；不出站 | FR-007（零第三方运行时依赖）+ FR-013（零环境变量、零出站）；SC-002 断言闭包为空 | ✅ 通过 |
| **原则 II** 内核纯净 | 核心层不 import langchain；状态 schema 用标准 `TypedDict` | FR-002（`StateDict` 别名）；FR-008（零内部 import） | ✅ 通过 |
| **原则 III** 验收契约优先 | `harness/demo/target.py` 原样可跑 | 本 feature 不修改 `target.py`；其依赖尚未交付的门面 / 运行时 ⇒ 本 feature 不适用 | ✅ 不适用（记录在案） |
| **原则 IV** 可诊断性 | 失败可被结构化读取 | FR-006：三个异常暴露结构化属性；`payload` 为 `tuple[Interrupt, ...]` | ✅ 通过 |
| **原则 V** 人工验收 | 结束须有人工验证记录 | `quickstart.md` + `harness/verification/B1F1/manual-verification.md`；双跑子项不适用 | ✅ 通过 |
| **原则 VI** 规格驱动 | 有 proposal 与 spec，再进 tasks 与实现 | spec（含 2026-12-03 增量）→ 本 plan → tasks → 实现 | ✅ 通过 |
| **原则 VII** 职责边界 | 契约清单以 Q8 C1–C27 为唯一权威 | 本 feature 冻结 C1 / C4 / C6 / C11 / C16 / C17 / C19 形状 / C21 / C22；不越界 | ✅ 通过 |
| **原则 VIII** 证据与术语 | 事实性结论带来源；术语准确 | `research.md` 标注 `路径:行号` + 版本（`langgraph 1.2.11` / `langchain-core 1.8.4`） | ✅ 通过 |
| **原则 IX** 许可证与商标 | 无 Elastic-2.0 / AGPL / SSPL；不暗示 affiliation | 零第三方运行时依赖；`THIRD_PARTY_NOTICES` + README 声明；`TimeoutPolicy` 为自有实现 | ✅ 通过 |
| **原则 X** 文档合规 | 署名头、`py.typed`、第三方登记、兼容矩阵维护 | FR-010 / FR-009 / FR-016；兼容矩阵覆盖 **23 个**符号；`TimeoutPolicy` 入矩阵 | ✅ 通过 |
| **原则 XI** 上游对齐纪律 | 有上游同名能力者照抄；偏离须登记 | 本增量逐项对齐 `Send` / `Command` / `RunConfig` / `Interrupt` / `PregelTask` / `TimeoutPolicy`；DIFF 见 spec §D 与 research D-22…D-28 | ✅ 通过 |
| **原则 XII** 载体形态最优 | 载体形态的正确性是产品价值的一部分 | 严格对齐：`PregelTask` NamedTuple、`Interrupt` 非 frozen、`Send` 可变 / 可哈希、`TimeoutPolicy` frozen dataclass | ✅ 通过 |

**门禁结论**：无违反项。**Complexity Tracking** 仅记录「`TimeoutPolicy` 破 22 符号冻结面」这一项
（已由发起者追认，见 spec Q3 / FR-106）。

---

## Project Structure

### Documentation (this feature)

```text
specs/b1f1-contracts-core/
├── plan.md              # 本文件（/speckit.plan 输出 · 2026-12-03 增量修订）
├── spec.md              # 特性规格（含 2026-12-03 载体对齐增量）
├── research.md          # feature 0 输出：设计决策台账（D-01…D-21 历史 + D-22…D-28 增量）
├── data-model.md        # feature 1 输出：23 符号的载体数据模型
├── quickstart.md        # feature 1 输出：可运行的验收指南（含新载体冒烟）
├── contracts/
│   ├── public-api.md    # B1F1 历史快照 + 2026-12-03 增量指路（权威在 B2F1）
│   └── architecture-gates.md  # 架构门禁（G7/G8 更新为 23 符号）
├── checklists/
│   └── requirements.md  # 规格质量清单（16/16）
└── tasks.md             # feature 2 输出（/speckit.tasks 创建，本命令不生成）
```

仓库根（本 feature · 活文档 · 补全与定稿归 B24F1）：`THIRD_PARTY_NOTICES` + `README.md` 的
「API 兼容矩阵」——本 feature 的动作是**复核、对齐并补 `TimeoutPolicy`**。

### Source Code (repository root)

```text
src/freegraph/
├── __init__.py                 # 既有 · 顶层包保持惰性（只暴露 __version__）
├── py.typed                    # 既有 · PEP 561 标记
└── contracts/                  # ★ 本 feature
    ├── __init__.py             # 公开符号面 23 个 + __all__
    ├── types.py                # StateDict / StreamWriter / Send / Command / Interrupt /
    │                           # PregelTask / RunConfig / StateSnapshot / TimeoutPolicy
    ├── errors.py               # FreegraphError / 三个子异常
    ├── graph.py / protocols.py / trace.py  # 既有（B2F1 等）
    └── ...

tests/
├── contracts/
│   ├── test_types.py           # 载体字段 / 构造 / 冻结语义（需更新 Command / RunConfig）
│   ├── test_errors.py          # 异常体系
│   ├── test_timeout_policy.py  # 新建 · TimeoutPolicy.coerce
│   ├── test_interrupt.py       # 新建 · Interrupt 缺省 id / from_ns / interrupt_id
│   ├── test_architecture.py    # 架构门禁（三处 22 → 23 + docstring）
│   ├── test_b24f1_compat.py    # API 矩阵 27 → 28 + Y-01/Y-03/不可变 断言
│   └── test_b19f1_contracts.py / test_b20f2_contracts.py  # PregelTask 载体
├── runtime/
│   ├── test_send_contract.py   # Send 可变 / 可哈希 / timeout
│   ├── test_interrupt_parity.py # 新建 · Interrupt.from_ns ↔ B10F1 摘要对拍
│   ├── test_command_*.py       # Command.goto 语义（运行期不变）
│   ├── test_superstep_errors.py# Interrupt(value="no-id") 只断言 value（不改 id 断言）
│   └── test_*_contract.py      # 符号计数门禁
├── facade/
│   ├── test_facade.py          # TestSend：frozen/unhashable → 可变/可哈希
│   └── test_api_snapshot.py    # 门面快照比对 / 更新入口
├── persistence/
│   └── test_sqlite_saver_json.py  # PregelTask 补 path
└── differential/
    └── test_b24f1_matrix_parity.py # Y-01 / Y-03 撤销
```

门面快照产物（**必须重新生成**）：`specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt`。
`TimeoutPolicy` 不进面门，但 `Send` / `Command` / `RunConfig` 的签名变化会改变它。

**结构决策**：

- 契约层仍拆 `types.py` / `errors.py` / `__init__.py`；`TimeoutPolicy` 住 `types.py`（与 `Send` 同模块）。
- `PregelTask` 改 `NamedTuple` 后仍住 `types.py`；`Interrupt` 同。
- `TimeoutPolicy` **不**从 `freegraph.graph` 门面转出（B2F2 快照不变）。

---

## feature 0 → feature 1 产出映射

| feature | 产出 | 状态 |
|---|---|---|
| feature 0 | `research.md`（D-01…D-21 历史 + D-22…D-28 增量） | ✅ 已完成（2026-12-03 增补） |
| feature 1 | `data-model.md`、`contracts/public-api.md`、`contracts/architecture-gates.md`、`quickstart.md` | ✅ 已完成（2026-12-03 增补） |

**feature 1 后复核**：宪法门禁逐条重新过一遍 —— 结论与上方「Constitution Check」一致，
**无新增违反项**。2026-12-03 增量新增的实质收紧：

1. 公开符号面 22 → 23（`TimeoutPolicy`），需发起者追认；
2. 载体形态严格对齐上游（`Send` 可变 / 可哈希、`Interrupt` 非 frozen、`PregelTask` NamedTuple）；
3. `Command.goto` 缺省 `()`、`Command()` 合法（撤销 Y-01）；
4. `RunConfig` 注解对齐（`run_id` / `recursion_limit`），运行期不变；
5. 同批测试 / 文档更新，保证 B1F1 合入时全绿。

---

## Complexity Tracking

| 项 | 为什么需要 | 被否的更简方案 | 追认 |
|---|---|---|---|
| **`TimeoutPolicy`（22 → 23 符号）** | 上游 `Send.timeout` 的类型是 `TimeoutPolicy \| None`；不新增该符号就无法逐字对齐载体 | 只加 `timeout: float \| timedelta \| None`（Q3-A）—— 会留下「无 `TimeoutPolicy` 对象形态」的 DIFF | **需发起者追认**（spec Q3 / FR-106；`manual-verification.md`） |

其余无违反项；原则 III 因 `target.py` 依赖尚未交付的门面 / 运行时而「不适用」，已显式记录。

---

## 风险与后续依赖

| 风险 | 影响 | 缓解 |
|---|---|---|
| `TimeoutPolicy` 破 22 符号冻结面 | B2F1 public-api / G7 / G12 / 6 个计数门禁同时变红 | 本 plan P1 / P2 / P3 同批更新；发起者追认后再合入 |
| **门面快照** `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` 过期 | `Send` / `Command` / `RunConfig` 的签名变化 ⇒ `test_api_snapshot.py` 红 | P2 明确用 `--update-api-snapshot` 重新生成并提交（T058）；**不得**手工编辑 |
| `PregelTask` 改 `NamedTuple` 后 `dataclasses.fields` / 位置参数行为变化 | 下游测试与 `persistence/_json.py` 的构造 | 源码调用点**已全部传 `path=`**；仅测试补 `path=()`；`dataclasses.fields` → `_fields` |
| `Interrupt` 改非 frozen / 不可哈希 | 若有代码把 `Interrupt` 当 dict key / set 元素会失败 | 已检索：当前无此用法；测试显式断言「不可哈希」 |
| `RunConfig.run_id` 注解 `uuid.UUID` 与运行期字符串不一致 | 类型检查器可能报错；测试传字符串 | 契约层不校验值；**§E3 已定**：B1F1 不启用类型检查门禁；测试保留字符串，若将来加门禁再加 `# type: ignore` |
| `Command.goto` 注解保留 `| None` | 与上游注解不完全逐字一致 | 登记为「非更严的注解 DIFF」（spec §D / FR-102）；如需逐字对齐须额外载体制裁 |
| `Send.timeout` 的 checkpoint JSON 投影 | 可能波及 B14F1 / B15F1 | **§E2 已定**：`persistence/_json.py` 不序列化 `Send` ⇒ B1F1 不改持久化；B14F1 / B15F1 若落盘须处理 `TimeoutPolicy` |
| `Interrupt.from_ns` 与 B10F1 摘要算法两份实现 | 可能漂移 | **§E1 已定**：保留两份 + 在 `tests/contracts/test_interrupt.py` 加「同一 `ns` → 相同 id」对拍断言（T043） |
| 本 feature 的类型被后续 feature 反复引用，改名成本极高 | 一次冻结、长期引用 | spec 已把 23 个符号、字段名、属性名、常量值逐个写死；SC-106 要求追认记录 |
