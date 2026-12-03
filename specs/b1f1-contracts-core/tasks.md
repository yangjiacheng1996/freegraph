---

description: "B1F1 · 契约层骨架 —— 2026-12-03 载体对齐增量任务清单"
---

# Tasks: 契约层骨架（2026-12-03 载体对齐增量）

**Input**: Design documents from `/specs/b1f1-contracts-core/`
**Prerequisites**: `plan.md`（2026-12-03 增量修订）、`spec.md`（含 `## 2026-12-03 B1F1 载体对齐（增量）`）、`research.md`（D-22…D-28）、`data-model.md`、`contracts/`、`quickstart.md`、`.specify/memory/constitution.md`

**Tests**: 包含。spec 的 SC-101…SC-107 要求可自动判定；本清单按「先写测试、后实现」组织（载体改动集中在 Phase 2，测试与文档在 US 阶段同批收口）。

**Organization**: 按用户故事组织；Phase 2 是**所有故事共享的载体前置**（阻塞）。

> **📌 历史基线（2026-11-05 · 已完成）**：`T001–T029` 是本 feature 首次交付（8 符号 / 四类型 / 七字段 / 四字段）的历史任务，
> **全部已完成**（`[X]`）。原文保留在 git 历史中；本文件自 **T030** 起为 **2026-12-03 载体对齐增量**任务。
> 历史任务的主题：T001–T004 目录 / 测试地基；T005–T006 `FreegraphError`；T007–T010 US1 四类型；
> T011–T014 US2 三子异常；T015–T025 US3 门禁与人工记录；T026–T029 Polish。
> 旧任务中与现行冲突的断言（`Command()` 抛错、8 符号、四字段、七字段、`Send` frozen/不可哈希）
> **已被本增量任务取代**，不得按旧任务回退。

## Format: `[ID] [P?] [Story] Description`

- **[P]**：可与同阶段其他任务并行（不同文件、无未完成依赖）
- **[Story]**：`US1` / `US2` / `US3`；Setup / Foundational / Polish 无 Story 标签
- 描述含**确切文件路径**与**具体取值 / 约束**

## Path Conventions

- 源码：`src/freegraph/contracts/`
- 测试：`tests/contracts/` · `tests/runtime/` · `tests/persistence/` · `tests/differential/` · `tests/facade/`
- 活文档：`COMPAT.md` · `README.md` · `THIRD_PARTY_NOTICES`
- 人工记录：`harness/verification/B1F1/manual-verification.md`
- 规格产物：`specs/b1f1-contracts-core/`

---

## Phase 1: Setup（增量基线）

**Purpose**: 在改载体前锁定当前基线，避免「改了之后不知道哪里变红」。

- [X] T030 在 `harness/verification/B1F1/manual-verification.md` 追加「2026-12-03 载体对齐 · 改前基线」一节：记录 `python3 -c "import freegraph.contracts as c; print(len(c.__all__), sorted(c.__all__))"` 的**真实输出**（期望 22）、`python3 -m pytest tests -q` 的末行（期望全绿）、`git status --short` 的输出（确认无 `src/` / `tests/` 的未提交改动）。**只记录，不改代码**。
- [X] T031 [P] 复核并登记上游锚点：在 `specs/b1f1-contracts-core/research.md` 的 2026-12-03 小节确认 `langgraph 1.2.11` / `langchain-core 1.8.4` 的 `types.py:704-792` / `:821-824` / `:570-624` / `:637-646` / `:452-513` 与 `runnables/config.py:109,124`；本地实测为 `langchain-core 1.6.3` 时，在记录中写明「两行行号与 1.8.4 口径一致，plan 阶段复核」。**不得**把 1.8.5 的行号冒充 1.8.4。

**Checkpoint**: 基线记录存在；22 符号与全绿基线可追溯。

---

## Phase 2: Foundational（载体前置 · 阻塞所有故事）

**Purpose**: 在 `src/freegraph/contracts/types.py` 完成 6 项载体重写，并在 `__init__.py` 暴露 `TimeoutPolicy`。
**⚠️ CRITICAL**: 本阶段完成前，任何用户故事的测试都会因载体形态不符而红；**但本阶段不得改运行期模块**。

- [X] T032 在 `src/freegraph/contracts/types.py` 新增 `TimeoutPolicy`：`@dataclass(frozen=True, slots=True, kw_only=True)`；字段**逐字冻结**为 `run_timeout: float | timedelta | None = None` / `idle_timeout: float | timedelta | None = None` / `refresh_on: Literal["auto", "heartbeat"] = "auto"`；实现 `@classmethod coerce(cls, value: float | timedelta | TimeoutPolicy | None) -> TimeoutPolicy | None`：`None → None`、`float → cls(run_timeout=value)`、`timedelta → cls(run_timeout=value.total_seconds())`、`TimeoutPolicy` → 校验/归一（`timedelta` 字段归一为 float 秒）、两项均 `None → None`、**非正超时 / 非法 `refresh_on` 抛 `ValueError`**；**构造期不做值校验**（拒绝只发生在 `coerce`）。用 `from datetime import timedelta`、`from typing import Literal`，**零第三方依赖**。
- [X] T033 在 `src/freegraph/contracts/types.py` 重写 `Send`（依赖 T032）：**去掉** `frozen=True` 与 `__hash__ = None`；字段 `node: str` / `arg: Any` / `timeout: TimeoutPolicy | None = field(default=None, kw_only=True)`（**keyword-only**）；构造同时接受**位置** `node, arg` 与**关键字**写法；`timeout` 接受 `float | timedelta | TimeoutPolicy | None` 并经 `TimeoutPolicy.coerce` 归一；实现 `__hash__ = hash((self.node, self.arg, self.timeout))`、逐字段 `__eq__`（含 `timeout`）、`__repr__` 在 `timeout is None` 时**不显示** `timeout`；docstring 写明 **`arg` 不可哈希时 `hash(send)` 抛 `TypeError`**（上游同款）。
- [X] T034 在 `src/freegraph/contracts/types.py` 更新 `Command`（依赖 T033，同一文件串行）：`goto: str | Send | Sequence[str | Send] | None = ()`（**缺省由 `None` 改为 `()`**）；**删除**「三语义位全空抛 `FreegraphError`」的构造期校验（`Command()` 合法）；docstring 写明三种载体值：缺省 `()` / 显式 `None` / 显式空序列 `()`，运行期同为「不跳转」但可区分；`PARENT: ClassVar[Literal["__parent__"]]` 与 `__repr__` 的「跳过假值」口径不变。
- [X] T035 在 `src/freegraph/contracts/types.py` 更新 `RunConfig`（依赖 T034，同一文件串行）：九字段不变；`run_id: uuid.UUID | None = None`（**导入 `uuid`**）、`recursion_limit: int = 10007`；`__post_init__` 仍只做 `metadata` / `tags` / `configurable` 的浅拷贝，**不做值校验**（字符串 `run_id` / `None` 的 `recursion_limit` 仍被接受）；`from_dict` 的未知键判定不变；docstring 写明「`run_id` 运行期仍忽略、由运行时生成 `uuid4().hex` 字符串」。
- [X] T036 在 `src/freegraph/contracts/types.py` 更新 `Interrupt`（依赖 T035，同一文件串行）：改 `@final @dataclass(init=False, slots=True)`（**非 frozen**，导入 `final`）；自定义 `__init__(self, value: Any, id: str = "placeholder-id")`；新增 `@classmethod from_ns(cls, value: Any, ns: str) -> "Interrupt"`，其 `id` 由 `hashlib.blake2b(ns.encode("utf-8"), digest_size=16).hexdigest()` 生成；新增 `@property interrupt_id` 返回 `.id` 并发 `DeprecationWarning`（`warnings.warn(..., DeprecationWarning, stacklevel=2)`）；docstring 写明「可变且不可哈希」与「上游 deprecated `ns` 关键字不承载」。
- [X] T037 在 `src/freegraph/contracts/types.py` 更新 `PregelTask`（依赖 T036，同一文件串行）：改 `class PregelTask(NamedTuple)`（导入 `NamedTuple`）；字段顺序**逐字**为 `id: str` / `name: str` / `path: tuple[str | int | tuple, ...]`（**无缺省，必填**）/ `error: Exception | None = None` / `interrupts: tuple[Interrupt, ...] = ()` / `state: RunConfig | StateSnapshot | None = None` / `result: Any | None = None`；docstring 写明「支持位置构造 / 下标 / 解包；`path` 必填」。
- [X] T038 [P] 在 `src/freegraph/contracts/__init__.py` 追加 `TimeoutPolicy` 的再导出并把 `__all__` 补为**恰好 23 个**（在现有 22 个基础上 + `"TimeoutPolicy"`）；模块 docstring 的「22 个」改为「23 个」；**不得**新增 `interrupt` 公开符号；**不得**改 `freegraph.graph` 门面（B2F2 快照不变）。**依赖 T032**。

**Checkpoint**: `python3 -c "from freegraph.contracts import Send, Command, Interrupt, PregelTask, RunConfig, TimeoutPolicy; import freegraph.contracts as c; assert len(c.__all__) == 23"` 成功；`python3 -m pytest tests/contracts -q` 仅在**断言仍写旧载体**处红（下一步逐条更新）。

---

## Phase 3: User Story 1 - 外部项目直接引用状态与运行配置类型 (Priority: P1) 🎯 MVP

**Goal**: 外部项目（如 freechain）能导入 `StateDict` / `Command` / `StateSnapshot` / `RunConfig` / `Send` / `TimeoutPolicy`，并用现行载体标注节点签名。
**Independent Test**: 在源码树（`PYTHONPATH=src`）执行 US1 导入与 `typing.get_type_hints` 解析；`Send` 可变 / 可哈希 / `timeout` 归一；`Command().goto == ()`；`RunConfig().recursion_limit == 10007`。
**覆盖**: FR-101 / FR-102 / FR-103 / FR-106；SC-101 / SC-102 / SC-103 / SC-106；I-17 / I-18 / I-23 / I-24 / I-25。

> **实现**：载体已在 Phase 2（T032–T038）完成；本阶段只写测试与验收，不重复改 `types.py`。

### 测试（先写，先失败）

- [X] T039 [P] [US1] 更新 `tests/contracts/test_types.py`：① 把 `test_empty_command_does_not_raise` 的 `assert command.goto is None` 改为 `assert command.goto == ()`；② 新增「显式 `Command(goto=None).goto is None`」与「显式 `Command(goto=()).goto == ()`」两条；③ `TestRunConfig` 断言 `typing.get_type_hints(RunConfig)["run_id"]` 含 `uuid.UUID` 与 `None`、`["recursion_limit"] is int`、`RunConfig().recursion_limit == 10007`；④ 断言 `RunConfig(run_id="user-supplied")` 与 `RunConfig(recursion_limit=None)` **构造期不抛错**（只做类型注解）；⑤ 保留九字段清单与会话 `metadata` / `tags` / `configurable` 拷贝断言。
- [X] T040 [P] [US1] 更新 `tests/runtime/test_send_contract.py`：删除 `frozen is True` / `__hash__ is None` / `hash()` 抛 `TypeError` 的旧断言；改为 ① `Send("w", 1).node = "other"` 成功（可变）；② `hash(Send("w", 1)) == hash(Send("w", 1))`；③ `hash(Send("w", [1]))` 抛 `TypeError`（arg 不可哈希）；④ `Send("w", 1, timeout=1.5).timeout == TimeoutPolicy(run_timeout=1.5)`；⑤ `repr(Send("w", 1))` **不含** `timeout=`，`repr(Send("w", 1, timeout=1.5))` **含** `timeout=`；⑥ 保留 `facade.Send is contracts.Send` 与 `goto` 注解含 `Send` 的断言；⑦ **并更新 `tests/facade/test_facade.py` 的 `TestSend`**：`frozen` / `__hash__ is None` / 字段 `["node","arg"]` / 改属性抛 `FrozenInstanceError` 的旧断言改为「可变 / 可哈希 / 字段 `["node","arg","timeout"]` / 位置与关键字两种形态仍合法」。
- [X] T041 [P] [US1] 新建 `tests/contracts/test_timeout_policy.py`（**首行带署名头**）：① 字段清单 `run_timeout` / `idle_timeout` / `refresh_on`；② `TimeoutPolicy` 是 `frozen=True` 的 dataclass（赋值抛 `FrozenInstanceError`）；③ `coerce(None) is None`；④ `coerce(1.5) == TimeoutPolicy(run_timeout=1.5)`；⑤ `coerce(timedelta(seconds=2)) == TimeoutPolicy(run_timeout=2.0)`（**归一为 float 秒**）；⑥ `coerce(TimeoutPolicy()) is None`；⑦ `coerce(0)` / `coerce(-1)` 抛 `ValueError`；⑧ `TimeoutPolicy(refresh_on="bogus")` **构造期不抛错**（只由 `coerce` 拒绝）。
- [X] T042 [US1] 更新 `tests/runtime/test_span_ids.py` 与 `tests/observability/test_b19f1_push.py` 的 `RunConfig(run_id="...")` 调用：**运行期不校验** ⇒ 无需改逻辑；若项目启用静态类型检查，则加 `# type: ignore[arg-type]` 并注明「注解已对齐上游 `uuid.UUID`，运行期仍忽略」。**不得**把这些字符串改成 `uuid.UUID`（那会改运行期语义）。

**Checkpoint**: `python3 -m pytest tests/contracts/test_types.py tests/contracts/test_timeout_policy.py tests/runtime/test_send_contract.py -q` 全绿；`PYTHONPATH=src python3 -c "from freegraph.contracts import StateDict, RunConfig, Send, TimeoutPolicy"` 成功。

---

## Phase 4: User Story 2 - 运行时实现者用统一异常语义表达失败 (Priority: P2)

**Goal**: `Interrupt` / `PregelTask` 采用上游载体，`GraphInterrupt.payload` 仍为 `tuple[Interrupt, ...]`，上层只捕获基类即可读取结构化信息。
**Independent Test**: `Interrupt(value).id == "placeholder-id"`；`from_ns` 可复现；`interrupt_id` 发 `DeprecationWarning`；`PregelTask` 为 `NamedTuple` 且 `path` 必填。
**覆盖**: FR-104 / FR-105；SC-104 / SC-105；I-19 / I-20 / I-21 / I-22。

> **实现**：`Interrupt` / `PregelTask` 已在 Phase 2（T036–T037）完成；本阶段只写测试与验收。

### 测试（先写，先失败）

- [X] T043 [P] [US2] 新建 `tests/contracts/test_interrupt.py`（**首行带署名头**）：① `Interrupt(value="v").id == "placeholder-id"`；② `Interrupt("v", id="x").id == "x"`（位置 `value` + 关键字 `id`）；③ `Interrupt.from_ns("v", "ns").id == Interrupt.from_ns("v", "ns").id`，且匹配 `^[0-9a-f]{32}$`；④ `with pytest.warns(DeprecationWarning): interrupt.interrupt_id` 且返回值 `== interrupt.id`；⑤ `i = Interrupt("v"); i.value = "w"` 成功（可变）；⑥ `hash(Interrupt("v"))` 抛 `TypeError`（不可哈希）；⑦ **摘要对拍放在 `tests/runtime/test_interrupt_parity.py`**（新建）：`Interrupt.from_ns("v", ns).id == freegraph.runtime._interrupt.make_interrupt_id(ns)`——**不得**放在 `tests/contracts/`（架构门禁禁止内部层 import）。
- [X] T044 [P] [US2] 更新 `tests/contracts/test_b19f1_contracts.py`：把 `len(dataclasses.fields(PregelTask)) == 7` 改为 `len(PregelTask._fields) == 7`；把 `payload["contracts"] == 22` 改为 `23`；保留 `RunConfig` 九字段断言；删除对 `PregelTask` 的 `dataclasses.fields` 调用。
- [X] T045 [P] [US2] 更新 `tests/contracts/test_b20f2_contracts.py`：把子进程脚本里的 `"task": len(dataclasses.fields(PregelTask))` 改为 `"task": len(PregelTask._fields)`；期望值仍为 7；`run_config` 仍为 9。**并更新 `tests/contracts/test_b20f1_contracts.py`**：`dataclasses.fields(PregelTask)` → `PregelTask._fields`。
- [X] T046 [P] [US2] 更新 `tests/persistence/test_sqlite_saver_json.py`：两处 `PregelTask(id="a", name="a", error=ValueError("x"))` / `PregelTask(id="a", name="a", state=RunConfig(thread_id="t"))` 补 `path=()`（`NamedTuple` 的 `path` 无缺省）。
- [X] T047 [US2] 复核 `tests/runtime/test_superstep_errors.py` 的 `Interrupt(value="no-id")`：该用例只断言 `.value`，**不应**新增 `.id` 断言；新增的缺省 id 断言只放在 T043。若全量运行发现该文件因 `Interrupt` 变非 frozen / 不可哈希而红，按现行载体修正断言（**不得**改运行期行为）。

**Checkpoint**: `python3 -m pytest tests/contracts/test_interrupt.py tests/contracts/test_b19f1_contracts.py tests/contracts/test_b20f2_contracts.py tests/persistence/test_sqlite_saver_json.py -q` 全绿。

---

## Phase 5: User Story 3 - 契约层可被单独审计与冻结 (Priority: P3)

**Goal**: 公开符号面固定为 **23**，G7 / G8 / G12 与 COMPAT / README / 人工记录同步；Y-01 / Y-03 撤销。
**Independent Test**: `set(freegraph.contracts.__all__)` 恰为 23 个名字；6 个计数门禁全绿；`COMPAT.md` 中 `Y-01` / `Y-03` 标为「已撤销」。
**覆盖**: FR-107 / FR-108 / FR-109 / FR-110 / FR-111；SC-106 / SC-107；I-15 / I-25；G7 / G8 / G12。

> **实现**：23 符号面已在 T038（`__all__`）完成；本阶段只更新门禁、文档与冻结记录。

### 符号面与门禁

- [X] T048 [P] [US3] 更新 `tests/contracts/test_architecture.py`：① **三处** 22 → 23——解析器 `assert len(symbols) == 22`、`test_manifest_splits...` 的内联 `set(new) == FR012_NEW_SYMBOLS | {...}`、`test_all_twenty_two_symbols...` 的 `assert len(symbols) == 22`；② 把 §0 解析器的 `"B2F1 / B11F1 新增的 11 个"` 子串改为 `"B2F1 / B11F1 新增的"`（**不再硬编码个数**），使 `TimeoutPolicy` 落入 `new` 桶；③ `expected_new = FR012_NEW_SYMBOLS | {..., "TimeoutPolicy"}`（并同步内联集合）；④ 更新 `20` / `22` / `twenty_two` 的类 / 方法 docstring；⑤ 保留 `existing == 8`、`aligned == {"Interrupt", "PregelTask"}`；断言 `Send` / `Interrupt` / `PregelTask` / `TimeoutPolicy` 已导出、`interrupt` 仍不导出。
- [X] T049 [P] [US3] 更新 `tests/runtime/test_command_purity.py`：把 `assert payload["contracts"] == 22` 改为 `23`；保留 `facade` 计数不变（`TimeoutPolicy` 不进面门）。
- [X] T050 [P] [US3] 更新 `tests/runtime/test_parse_contract.py`：把 `assert len(_public_symbols("src/freegraph/contracts/__init__.py")) == 22` 改为 `23`。
- [X] T051 [P] [US3] 更新 `tests/runtime/test_read_contract.py`：`CONTRACT_SYMBOL_COUNT = 22` → `23`；`FACADE_SYMBOL_COUNT` 不变（`8`）。
- [X] T052 [P] [US3] 更新 `tests/runtime/test_interrupt_contract.py`：在 `expected_l1` 集合中加入 `"TimeoutPolicy"`（并核对当前 22 名 + 1 = 23）；断言 `set(contracts.__all__) == expected_l1`。**并更新** `tests/runtime/test_channel_contract.py`、`tests/runtime/test_conditional_edge_contract.py`、`tests/runtime/test_conditional_edge_surface.py` 的契约层符号数 22 → 23（docstring / 断言 / 测试名同步）。
- [X] T053 [US3] 更新 **两个** COMPAT 断言文件：① `tests/differential/test_b24f1_matrix_parity.py`——`test_b24f1_d01_command_goto_default_is_diff` 改为断言 `UpstreamCommand().goto == ()` 且 `FreeCommand().goto == ()`，并从 `COMPAT` 断言 `Y-01` 已标「已撤销」（不再是「DIFF」）；`test_b24f1_d02_send_mutability_is_diff` 改为断言上游与 freegraph 的 `node` **都可变**、都不再以 `Y-03` 作为 DIFF；保留 `get_state` 的 `Y-02` 断言；② `tests/contracts/test_b24f1_compat.py`——API 矩阵 `len(rows) == 27 → 28`；`Command` 行的 `Y-01` / `DIFF` 断言改为「已撤销 / 非 DIFF」，`Send` 行的 `不可变` 断言改为「可变 / 可哈希」，`Y-03` 改为「已撤销」。

### 文档与冻结面

- [X] T054 [US3] 更新 `specs/b2f1-contracts-protocols/contracts/public-api.md`：§0 把 `TimeoutPolicy` 加入 **「B2F1 / B11F1 新增的 11 个」桶并把注释改为「新增的 12 个（含 B1F1 2026-12-03 的 `TimeoutPolicy`）」**（这样 `test_architecture.py` 的 §0 解析器把它归入 `new` 桶，`existing == 8` 与 `aligned == {Interrupt, PregelTask}` 不变）；把「恰好 22 个」改为「恰好 23 个」；更新 G7 / G12 计数口径；在 `Send` / `RunConfig` / `Interrupt` / `PregelTask` 行补现行载体与 DIFF；**不得**删既有历史注记。
- [X] T055 [US3] 更新 `COMPAT.md`：① 把 `Y-01` 改为「**已撤销**（B1F1 2026-12-03：`goto` 缺省改 `()`）」；② 把 `Y-03` 改为「**已撤销**（B1F1 2026-12-03：`Send` 可变 / 可哈希 / `timeout`）」；③ 更新 B1F1 / B11F1 行与 `Command` / `Send` / `RunConfig` / `Interrupt` / `PregelTask` 行；④ 更新 `## 4` 第 2 步与 `## 4.3` 的 `B1F1 → B11F1 / B9F1` 说明；⑤ 新增 `TimeoutPolicy` 行（**符号面 22 → 23；API 矩阵行 27 → 28**）。**等价程度（第三列）保持「部分等价」不变**，只更新差异说明（发起者 2026-12-04 裁定 A）。
- [X] T056 [US3] 更新 `README.md` 的「## API 兼容矩阵」：README 已改为指向 `COMPAT.md` 的**指针**（不再维护第二份完整矩阵）⇒ 补一句「`TimeoutPolicy` 已纳入 COMPAT；公开符号面 23 个」即算完成；**不得**重新复制完整矩阵；更新 `Send`（可变 / 可哈希 / `timeout`）、`Command`（`goto` 缺省 `()`）、`RunConfig`（`run_id: uuid.UUID` / `recursion_limit: int = 10007`）、`Interrupt`（非 frozen / `from_ns` / `interrupt_id`）、`PregelTask`（`NamedTuple` / `path` 必填）的差异说明；**等价程度（第三列）保持「部分等价」不变**（发起者 2026-12-04 裁定 A）；保持四列与「不构成 affiliation」声明；**不得**写「8 个符号」。
- [X] T057 [US3] 更新 `harness/verification/B1F1/manual-verification.md`：追加「2026-12-03 载体对齐」一节，记录 ① **发起者追认**（`TimeoutPolicy` 破 22 符号冻结面，22 → 23）；② 23 符号清单与 `TimeoutPolicy` 的冻结字段；③ 6 个计数门禁与 Y-01 / Y-03 撤销的真实输出；④ 遗留（`Send.timeout` 执行归 B29F1；`run_id` 运行期仍忽略）。

**Checkpoint**: `python3 -m pytest tests/contracts/test_architecture.py tests/runtime/test_command_purity.py tests/runtime/test_parse_contract.py tests/runtime/test_read_contract.py tests/runtime/test_interrupt_contract.py tests/contracts/test_b19f1_contracts.py tests/contracts/test_b24f1_compat.py tests/differential/test_b24f1_matrix_parity.py tests/facade/test_facade.py -q` 全绿；`COMPAT.md` 不再把 Y-01 / Y-03 标为现行 DIFF。门面快照在 T058 重新生成。

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: 全量收口、下游回溯与快速验收。

- [X] T058 先重新生成**门面签名快照**：`pytest tests/facade/test_api_snapshot.py --update-api-snapshot`（项目约定的更新入口），提交 `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt`；确认 `Send`（+`timeout`、可变、可哈希）、`Command.goto = ()`、`RunConfig.run_id` / `recursion_limit` 的新签名已反映；**不得手工编辑**。**并更新** `harness/verification/B8F1/acceptance.py`、`harness/verification/B8F2/acceptance.py`、`harness/verification/B24F1/acceptance.py` 的契约层符号数 / API 矩阵行数（22/27 → 23/28）。再跑全量测试 `python3 -m pytest tests -q` 全绿；**特别确认** `tests/runtime/` 的既有行为用例未被载体改动破坏（运行期不变量：B9F1 / B10F1 / B11F1 / B13F1 / B8F2 / B18F1 / B19F1）。**本次实测**：B1F1 相关套件 `2282 passed, 11 skipped`（排除可选 `[otlp]` / B21F1 OTLP 测试；本机未装 gRPC）；B21F1 的可选 extras 不在 B1F1 交付范围。
- [X] T059 [P] 复核改动范围：`git diff --name-only` 只含 `src/freegraph/contracts/`、`tests/`、`specs/`、`COMPAT.md`、`README.md`、`harness/verification/`；**不得**出现运行期模块（`src/freegraph/runtime/`、`src/freegraph/_stategraph.py`、`src/freegraph/persistence/` 等）的行为改动。
- [X] T060 回溯修订 **B13F1**：在 `specs/b13f1-static-interrupt-recursion-limit/spec.md` 与 `contracts/recursion-limit-contract.md` 中把 `RunConfig.recursion_limit` 的「`int | None` / `None = 未提供」措辞改为「`int = 10007`；显式 `None` 仍按未提供容错（运行期 `resolve_limit` 不变）」；**不得**改运行期实现。
- [X] T061 [P] 回溯修订 **B9F1 / B10F1 / B11F1** 的载体措辞：`specs/b9f1-command-primitive/spec.md`（`goto` 缺省 `()`）· `specs/b10f1-interrupt-resume/spec.md`（`Interrupt` 非 frozen / `from_ns` / `interrupt_id`）· `specs/b11f1-send-fanout/spec.md`（`Send` 可变 / 可哈希 / `timeout`）。**只改 spec 的承接条款**，不改运行期。
- [X] T062 [P] 回溯修订 **B18F1 / B19F1 / B20F1 / B20F2 / B14F1 / B15F1** 的载体措辞：`specs/b18f1-span-production/spec.md` · `specs/b19f1-tracesink-current-span/spec.md` · `specs/b20f1-local-trace-jsonl/spec.md` · `specs/b20f2-trace-query-sqlite/spec.md`（`run_id` 注解 `uuid.UUID | None`，运行期仍字符串、仍忽略）· `specs/b14f1-checkpointer-memory-saver/spec.md` · `specs/b15f1-sqlite-saver-state-history/spec.md`（`PregelTask` 为 `NamedTuple`、`path` 必填；`Send.timeout` 的 checkpoint JSON 投影待各自确认，若会落盘则登记到对应 feature）。
- [X] T063 [P] 执行 `specs/b1f1-contracts-core/quickstart.md` 的 `### 2.6 载体对齐冒烟` 与第 3 节冒烟脚本，记录真实输出；确认 `TimeoutPolicy` / `Send` / `Interrupt` / `PregelTask` / 八字段快照全部按现行载体工作。
- [X] T064 最终复核 23 符号面：`python3 -c "import freegraph.contracts as c; assert len(c.__all__) == 23; print('OK')"`；核对 `contracts/public-api.md`（B1F1 历史快照 + 增量指路）与 `specs/b2f1-contracts-protocols/contracts/public-api.md`（23）**口径一致**；在 `harness/verification/B1F1/manual-verification.md` 记录最终结论与遗留。

**Checkpoint**: 全量测试绿；`src/` 运行期零改动；23 符号面在四处文档（B2F1 public-api / COMPAT / README / manual-verification）一致。

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1（Setup）**：无依赖，先锁定基线。
- **Phase 2（Foundational）**：依赖 Phase 1；**阻塞所有用户故事**。
  - T032（`TimeoutPolicy`）→ T033（`Send`）→ T034（`Command`）→ T035（`RunConfig`）→ T036（`Interrupt`）→ T037（`PregelTask`）为**同一文件串行**。
  - T038（`__init__.py`）依赖 T032，可与 T033–T037 并行（不同文件）。
- **Phase 3（US1）**：依赖 T032–T038；T039–T041 可并行（不同测试文件）；T042 与 T039–T041 可并行（不同文件）。
- **Phase 4（US2）**：依赖 T036–T037；T043–T046 可并行（不同测试文件）；T047 最后复核。
- **Phase 5（US3）**：依赖 Phase 2；**T054 先于 T048**（`test_architecture` 读 B2F1 §0）；**T055 先于 T053**（`matrix_parity` / `b24f1_compat` 读 COMPAT）；T049–T052 可并行；T056 / T057 在对应文档后。门面快照在 **T058** 重新生成。
- **Phase 6（Polish）**：依赖所有前置；**T058 先做**（门面快照 + 全量测试）；T059 / T061–T063 可并行；T060–T062 为下游 spec 回溯；T064 最后收口。

### User Story Dependencies

- **US1（P1）**：Phase 2 完成后可独立测试；不依赖 US2 / US3。
- **US2（P2）**：Phase 2 完成后可独立测试；与 US1 共享 `types.py` 载体，但测试文件独立。
- **US3（P3）**：Phase 2 完成后可独立测试；符号面 23 依赖 T038（`__all__`）与 T054（B2F1 public-api）。

### Within Each User Story

- 测试（T039–T041 / T043–T046）先写、先失败；载体在 Phase 2 已完成。
- **T054（B2F1 §0）先于 T048；T055（COMPAT）先于 T053**——这两个测试读文档。
- 其余文档（T056 / T057）在对应测试绿后更新；门面快照在 T058 重新生成。
- 下游回溯（T060–T062）在 B1F1 自身绿后做。

### Parallel Opportunities

- Phase 2：T032 先做；T033–T037 串行（同一 `types.py`）；T038 与 T033–T037 并行（不同文件）。
- Phase 3：T039 / T040 / T041 / T042 四个文件并行。
- Phase 4：T043 / T044 / T045 / T046 四个文件并行；T047 收口。
- Phase 5：**T054 → T048**、**T055 → T053**（文档先于读它的测试）；T049–T052 四个测试文件可并行；T056 / T057 在对应文档后；门面快照在 T058 重新生成。
- Phase 6：**T058 先做**（门面快照 + 全量测试）；T059 / T061–T063 可并行；T060 / T064 串行收口。

---

## Parallel Example: User Story 1

```bash
# 四个测试文件互不依赖，可同时进行：
Task: "更新 tests/contracts/test_types.py（Command 缺省 / RunConfig 注解）"
Task: "更新 tests/runtime/test_send_contract.py（Send 可变 / 可哈希 / timeout）"
Task: "新建 tests/contracts/test_timeout_policy.py（TimeoutPolicy.coerce）"
Task: "更新 tests/runtime/test_span_ids.py / tests/observability/test_b19f1_push.py（run_id 字符串）"
```

## Parallel Example: User Story 2

```bash
# 四个测试文件互不依赖，可同时进行：
Task: "新建 tests/contracts/test_interrupt.py（缺省 id / from_ns / interrupt_id / 不可哈希）"
Task: "更新 tests/contracts/test_b19f1_contracts.py（PregelTask._fields / 合约数 23）"
Task: "更新 tests/contracts/test_b20f2_contracts.py（PregelTask._fields）"
Task: "更新 tests/persistence/test_sqlite_saver_json.py（PregelTask 补 path）"
```

## Parallel Example: User Story 3（符号计数门禁）

```bash
# 五个计数门禁文件互不依赖，可同时改：
Task: "tests/contracts/test_architecture.py（22 → 23）"
Task: "tests/runtime/test_command_purity.py（22 → 23）"
Task: "tests/runtime/test_parse_contract.py（22 → 23）"
Task: "tests/runtime/test_read_contract.py（CONTRACT_SYMBOL_COUNT）"
Task: "tests/runtime/test_interrupt_contract.py（expected_l1 + TimeoutPolicy）"
```

---

## Implementation Strategy

### MVP First（US1）

1. 完成 Phase 1（基线）与 Phase 2（载体）。
2. 完成 US1（T039–T042）→ 跑 `test_types.py` / `test_timeout_policy.py` / `test_send_contract.py`。
3. **STOP & VALIDATE**：`PYTHONPATH=src python3 -c "from freegraph.contracts import StateDict, RunConfig, Send, TimeoutPolicy"` 成功，且 US1 测试全绿。

### Incremental Delivery

1. Phase 1 + Phase 2 → 载体就位（此时旧断言会红，属预期）。
2. US1 → 外部类型面绿（MVP）。
3. US2 → 异常 / 中断 / 任务面绿。
4. US3 → 23 符号面与文档绿。
5. Polish → 全量绿 + 下游回溯。

### 单人执行顺序（推荐）

`T030 → T031 → T032 → T033 → T034 → T035 → T036 → T037 → T038 → T039 → T040 → T041 → T042 → T043 → T044 → T045 → T046 → T047 → T054 → T048 → T049 → T050 → T051 → T052 → T055 → T053 → T056 → T057 → T058 → T059 → T060 → T061 → T062 → T063 → T064`

---

## 追溯矩阵（spec 条目 → 任务）

### 功能需求（FR-101…FR-111）

| FR | 任务 |
|---|---|
| FR-101 `Send` 可变 / 可哈希 / `timeout` | T033 · T040 |
| FR-102 `Command.goto` 缺省 `()` / `Command()` 合法 | T034 · T039 |
| FR-103 `RunConfig` 注解 `run_id` / `recursion_limit` | T035 · T039 · T042 · T060 |
| FR-104 `Interrupt` 非 frozen / `from_ns` / `interrupt_id` | T036 · T043 |
| FR-105 `PregelTask` `NamedTuple` / `path` 必填 | T037 · T044 · T045 · T046 |
| FR-106 `TimeoutPolicy` 新增 + `coerce` | T032 · T038 · T041 |
| FR-107 公开符号面 23 | T038 · T048–T052 · T054–T057 |
| FR-108 不改运行期行为 | T033–T037 · T058 · T059 |
| FR-109 同批测试 / 文档 | T039–T058 |
| FR-110 回溯修订登记 | T054–T057 · T060–T062 |
| FR-111 来源 / 版本纪律 | T031 · T057 |

### 成功标准（SC-101…SC-107）

| SC | 任务 |
|---|---|
| SC-101 `Send` 可变 / 可哈希 / timeout / arg 不可哈希 | T040 |
| SC-102 `Command` 三种载体值可区分 | T039 |
| SC-103 `RunConfig` 注解 / 默认 10007 / 不校验 | T039 · T042 |
| SC-104 `Interrupt` 缺省 id / from_ns / interrupt_id / 不可哈希 | T043 |
| SC-105 `PregelTask` NamedTuple / path 必填 | T044 · T045 · T046 |
| SC-106 `TimeoutPolicy` 23 符号 / 追认 | T032 · T038 · T041 · T057 |
| SC-107 运行期测试全绿 / diff 不碰运行期 | T058 · T059 |

### 不变式（data-model.md I-17…I-25）与门禁（G7 / G8 / G12）

| 项 | 任务 |
|---|---|
| I-17 `Send` 可哈希 / arg 不可哈希抛错 | T040 |
| I-18 `Send.timeout` 归一 | T040 · T041 |
| I-19 `Interrupt.id` 缺省 | T043 |
| I-20 `Interrupt.from_ns` | T043 |
| I-21 `Interrupt` 可变 / 不可哈希 | T043 |
| I-22 `PregelTask` NamedTuple / path 必填 | T044 · T045 · T046 |
| I-23 `RunConfig` 注解 | T039 |
| I-24 `TimeoutPolicy.coerce` | T041 |
| I-25 `TimeoutPolicy` 在 `__all__` | T038 · T048–T052 |
| G7 / G8 23 符号 | T048–T057 |
| G12 唯一权威清单 | T054 |
| 门面签名快照 | T058 |

---

## Notes

- [P] 任务 = 不同文件、无未完成依赖；同一 `types.py` 的 T033–T037 **不得**并行。
- 每个任务完成后跑对应测试；**不得**留下永久红的 CI。
- **运行期红线**：本清单**不**修改 `src/freegraph/runtime/`、`persistence/`、`_stategraph.py` 等运行期模块；`Send.timeout` 执行归 B29F1，`run_id` 事件 / span 归 B8F2 / B18F1 / B19F1。
- `TimeoutPolicy` 破 22 符号冻结面（22 → 23）**必须先有发起者追认**（T057）再合入。
- 版本纪律：上游锚点以 `langgraph 1.2.11` / `langchain-core 1.8.4` 为准；本地 1.6.3 的行号一致，plan 阶段复核。
