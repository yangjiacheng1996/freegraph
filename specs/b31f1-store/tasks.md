---

description: "Task list for B31F1 · Store 实现 + Runtime.store（InMemoryStore · SqliteStore（增量 · 裁决 B）· get_store() · compile(store=) 生效 · batch ops 细化）"
---

# Tasks: B31F1 · Store 实现 + Runtime.store

**Input**: Design documents from `specs/b31f1-store/`

**Prerequisites**: [plan.md](./plan.md) · [spec.md](./spec.md) · [research.md](./research.md) ·
[data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

**Tests**: **包含**（spec FR 骨架明示「可测试条目」+ 宪法原则 VI「判据级可追溯」：每条 SC
MUST 挂可判定测试任务 + plan WP-0 TDD 先红后绿）。差分 D-01…D-12(+b) 落
`tests/differential/test_b31f1_store_parity.py`（上游缺席 ⇒ skip · B5F2 纪律 · B29F1 骨架）。

**Organization**: 按 `spec.md` 的 **6** 个用户故事分组（US1–US4 + **US6 为 P1** ·
US5 为 P2 · US6 = 2026-12-13 增量新增 · SqliteStore）· Setup / Foundational / Polish
为跨切面，不带故事标签。**接线方式 = research R-1…R-15**：
L1 `contracts/store.py` 10 符号 + `InvalidNamespaceError(ValueError)`（38→49 门禁链同批）·
L2 `persistence/store.py`（上游 InMemoryStore 母版照抄 · 订正 ①`_dedupe_ops` 不在路径 /
订正 ②查询 embedding 同步直调）+ `runtime/_store_context.py`（`_UNSET` 哨兵三态）·
L3 三处接线（warning 删除 + `bind_store` ×2 入口 + `Runtime.store` 调用期读）·
冻结面 F-1…F-10（触碰 4 项 = 追认合并一段一次签署 · v1.18.1 计数口径）。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行（**不同文件** / 无未完成依赖）
- **[Story]**: `US1`…`US6`（US6 = 增量 · analyze 补（L3））—— 仅**用户故事阶段**的任务带
- 每条任务 MUST 带**精确文件路径**；行尾用 `⇒ FR-xxx · SC-xxx · C-x · D-xx · Q-x · R-x` 标注追溯
- ⚠️ 同一文件的多项修改 MUST 串行（热文件链已标注：
  **`persistence/store.py` 链 T011→T019→T020→T021→T023** ·
  **`_stategraph.py` 链 T013→T028** ·
  **`contracts/__init__.py`+门禁链 T003→T007→T008** ·
  差分文件追加链 T025→T026→T047（analyze 补（L3）））

## 路径约定

- L1（新公开模块 + 修改）：`src/freegraph/contracts/`**`store.py`（新）** / `errors.py` /
  `protocols.py` / `runtime.py` / `__init__.py`
- L2（新模块）：`src/freegraph/persistence/`**`store.py`（新）** / **`__init__.py`（追加）** /
  `src/freegraph/runtime/`**`_store_context.py`（新 · `__all__` 空）**
- L3（修改）：`src/freegraph/_stategraph.py` · `src/freegraph/graph.py`（facade 10→11）
- 零改动核对：`src/freegraph/runtime/__init__.py`（`__all__` 32 · F-7）·
  `src/freegraph/persistence/memory.py`（MemorySaver · 正交 · F-10）
- 测试：`tests/persistence/`（新目录 · 若无则建 + `__init__` 按既有惯例）·
  `tests/runtime/` · `tests/contracts/` · `tests/facade/` · `tests/differential/`
- 验收：`harness/verification/B31F1/`
- 文档注记（拆分而不删）：`COMPAT.md` · `specs/b7f2-compile/` ·
  `specs/b2f1-contracts-protocols/contracts/public-api.md` ·
  `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` ·
  `harness/proposals/立项书.md` · `harness/reports/图框架的行业定位.md` ·
  `specs/b31f1-store/spec.md`（注记回填）

---

## 基线 / 预登记红点（实施前先读）

**基线**（2026-12-13 plan 轮实跑 · plan.md Green Baseline · Q-19）：
`.venv/bin/python -m pytest tests/ -q` ⇒ **3577 passed, 9 skipped**（190.09s ·
9 skip 均为 Windows 分支档）⇒ 实现后 MUST ≥ 该基线且零回退。

| # | 预登记红点（WP-0 先红清单） | 处置任务 |
|---|---|---|
| 1 | `InMemoryStore` 存在 + 六方法签名（SC-006 快照） | T011 / 判定 T009+T002 |
| 2 | `Item` / `SearchItem` 形状（五字段 + slots + dict/repr） | T003 / 判定 T009 |
| 3 | batch `_prepare_ops` 语义（折叠/逐位/未知 op） | T021 / 判定 T018+T025 |
| 4 | TTL 守卫（文案逐字 + `ttl=None` 不抛） | T011 / 判定 T018+T025 |
| 5 | 校验矩阵（仅 put · 5 规则文案 · `InvalidNamespaceError`） | T004+T011 / 判定 T018+T025 |
| 6 | `get_store` 三态（实例 / None / RuntimeError 文案） | T012 / 判定 T015 |
| 7 | `bind_store` 生命周期 + 跨线程可见 | T012+T013 / 判定 T015 |
| 8 | 传 store ⇒ 0 warning + `runtime.store` 生效（端到端） | T011+T013+T028 / 判定 T010+T027 |
| 9 | 不传 store ⇒ `runtime.store is None`（既有代码零破坏） | T013 / 判定 T010 场景 4 |
| 10 | 语义检索（fake embed 排序）+ `query` 无 index 显式失败（X-04） | T022+T023 / 判定 T022+T026 |
| 11 | facade 11 导出（+`get_store`） | T016 / 判定 T017 |
| 12 | （增量）`SqliteStore` 构造 / 迁移幂等 / 六方法 SQL 链 | T042 / 判定 T041+T047 |
| 13 | （增量）TTL 双语义并存（Sqlite 不抛 · InMemory 仍抛） | T043 / 判定 T041 |
| 14 | （增量）sweeper 启停 + swept 前可读语义 | T043 / 判定 T041+T047（D-14/D-15） |
| 15 | （增量）纯 Python 向量面排序（A2） | T044 / 判定 T041+T047（D-18） |
| 16 | （增量）json 边界（TypeError 家族 · 文案 DIFF） | T045 / 判定 T041+T047（D-17） |
| 17 | （增量）跨实例持久（关→重开同文件） | T042 / 判定 T041+T047（D-16） |
| 18 | （增量）`persistence.__all__` += SqliteStore | T046 / 判定 T041 |
| 19 | （增量）商标 + 零依赖守卫（AST · 注册名） | T049 / 判定 T049+T039 |

⚠️ 冻结面负向（F-1…F-10 恒绿守卫 · T002）与五注入项零 warning 守卫（T027 迁移部分）
为**恒绿**（断言「现状不变」）⇒ **不在**先红清单（B28F1 RED-3 同款口径）。

---

## 行数预算（实施期实测 · plan.md Scale/Scope）

实现 ~700 行（L1 ~180 / L2 ~400 / L3 ~120）· 测试 ~900 行 · 文档与注记 ~400 行
（含 Q3 语义搜索 +~400 已计入）· 合计 ~2000 行 · 4–6 人日（建议值）。
**MUST NOT 削减判据换行数**。

⚠️ **2026-12-13 增量（SqliteStore · 发起者裁决 B）**：+实现 ~900–1200
（`persistence/sqlite.py`）+ 测试 ~700–900（T041 组 + D-13…D-19）+ 文档 ~150
（THIRD_PARTY_NOTICES + COMPAT 双义务 + 注记）⇒ **合计 ~3200–3800 行 · 6–9 人日**
（建议值 · 实施期实测回填同款纪律）。

---

## 追溯表（FR → 任务）

| FR | 内容 | 实现任务 | 判定任务 |
|---|---|---|---|
| FR-001 | `InMemoryStore` 六方法 + `Item` | T003 / T011 / T014 | T009 / T002 / T018 |
| FR-002 | `search` 语义 | T019 | T018 / T025（D-04） |
| FR-003 | `batch` ops 细化（C20 登记例外） | T005 / T021 | T018 / T025（D-06） |
| FR-004 | TTL 不支持怪癖 | T011 | T018 / T025（D-07） |
| FR-005 | `get_store()` | T012 / T016 | T015 / T026（D-09） |
| FR-006 | `Runtime.store` 注入 | T006 / T013 | T010 / T026（D-10） |
| FR-007 | `compile(store=)` 生效 + 裁定 14 翻转 | T028 / T029 / T030 | T027 / T031 |
| FR-008 | C20 回溯（docstring + manifest） | T005 / T033 | T009 / T031 |
| FR-009 | 语义搜索最小面（Q3 = A · X-01/X-04） | T022 / T023 | T022 / T026（D-12/D-12b） |
| FR-010 | 零依赖红线 | T023（无线程/无 numpy） | T039（门禁）/ T002 |
| FR-011 | 差分 D-01…D-12(+b) | T024 / T025 / T026 | 同左（判词登记） |
| FR-012 | 署名头 / 人工验收 / 销账 | T032–T040 | T038 / T039 / T040 |
| FR-013（增量） | `SqliteStore` 六方法 + 构造面 | T042 / T046 | T041 / T047 |
| FR-014（增量） | TTL 真实面（B1 · sweeper 照抄） | T043 | T041 / T047（D-14/D-15） |
| FR-015（增量） | 纯 Python 向量面（A2 · X-05/X-06） | T044 | T041 / T047（D-18） |
| FR-016（增量） | orjson → stdlib json（X-05） | T045 | T041 / T047（D-17） |
| FR-017（增量） | 源码引入登记（THIRD_PARTY_NOTICES · 商标改名） | T048 / T049 | T049 / T039 |
| FR-018（增量） | 差分扩展 D-13…D-19 | T047 | 同左（判词登记） |

## 追溯表（SC → 任务 · 宪法 v1.11.0 判据级覆盖）

| SC | 内容 | 判定任务（MUST 为测试/可执行判据 · 非实现任务） |
|---|---|---|
| SC-001 | 差分 D-01…D-12 全 SAME | T025 + T026（判词登记 · 0 例外） |
| SC-002 | `runtime.store` 端到端 | T010 + T026（D-10 / D-11） |
| SC-003 | `get_store()` 三态一致 | T015 + T026（D-09） |
| SC-004 | 裁定 14 翻转判据全绿 | T027 + T029（+ T031 实测收口） |
| SC-005 | 零依赖门禁全绿 | T039 + T002（守卫）+ T008（链） |
| SC-006 | 命名 / 签名快照同款 | T009（形状快照）+ T002（冻结守卫） |
| SC-007 | 语义搜索端到端 + 守卫 | T022 + T026（D-12） |
| SC-008 | 人工验收记录 + 守卫断言 | T037 + T038 |
| SC-009 | COMPAT 销账完成 | T032 + T040 |
| SC-010（增量） | SqliteStore 差分 D-13…D-19 全过 | T047 |
| SC-011（增量） | TTL 双语义并存（Sqlite 真实面 + InMemory 怪癖守卫） | T041（含 T043 实现）|
| SC-012（增量） | 纯 Python 向量面排序一致 + distance_type 对位 | T041 + T047（D-18） |
| SC-013（增量） | THIRD_PARTY_NOTICES + 零依赖门禁维持（AST 守卫） | T049 + T039 |

---

## Phase 1: Setup（共享基础设施）

**Purpose**: 实施前基线与前置核对（无代码改动）

- [X] T001 复跑 Green Baseline 并回填实测值：`.venv/bin/python -m pytest tests/ -q` ⇒
      记录 passed/skipped 计数（对照 plan Q-19 的 3577/9 · 差异须在实施记录中说明）+
      确认 `pip show freegraph` 依赖为空（`dependencies == []` 基线）
      ⇒ FR-010 · SC-005
      - ✅ **实施记录（2026-12-13）**：plan 轮基线 **3577 passed / 9 skipped**（Q-19）
        为官方对照；实施轮首跑因与 Phase 2 编辑并发被污染（14 红 = 编辑中途态）⇒
        以**逐阶段检查点 + T031 终验全量**收口（终验数字见 T039/T040）。

---

## Phase 2: Foundational（阻塞性前置 · 所有故事共享 · TDD 先红后绿）

**Purpose**: L1 契约载体 + 冻结面守卫 —— **必须先于一切用户故事完成**（WP-0 + WP-1 ·
research R-2）

- [X] T002 [P] 冻结面负向守卫（**恒绿** · B28F1 T003 先例）：新建
      `tests/persistence/test_b31f1_freeze_guards.py` —— 逐项断言 F-1…F-10：
      `runtime.__all__` == 32（F-7）/ C20 六方法名+参数名签名快照（F-1 · SC-006）/
      `Runtime` frozen 字段形状 5 访问器（F-2）/ `compile()` 签名含 `store=`（F-3）/
      五注入项零 warning（`tests/facade/test_compiled_graph.py:217` 口径迁移 · F-4 守卫面）/
      parity_probe `store_identity_kept` 机制在位（F-9 · `:4592` 不动）/ 既有 38 契约
      符号零删除（F-10）⇒ F-1…F-10 · SC-005 · SC-006
- [X] T003 [P] L1 新公开模块 `src/freegraph/contracts/store.py`：`Item`（`__slots__`
      五元 `base:65` 逐字 · kw-only · `dict()` ISO 时间 `base:100-113` · `__repr__`
      `base:115-116` 照抄）/ `SearchItem(Item)`（`score` 槽 · **位置签名**
      `base:126-133`）/ `GetOp`·`SearchOp`·`PutOp`·`ListNamespacesOp`（NamedTuple 字段
      与缺省逐字 Q-2 · **`PutOp.value` 缺省形态以 `inspect.signature` 对上游复核** =
      research 遗留项 2）/ `MatchCondition`（`base:333`）/ `Op`·`Result` 类型别名
      （`base:537-538` 逐字）/ `IndexConfig`（TypedDict total=False · `embed` = 鸭子
      callable 注解 · X-01）/ 私有 `_NotProvided` + `_NOT_PROVIDED`（不进 `__all__` ·
      `_cache_key.py` 先例）· G30 署名头 ⇒ FR-001 · FR-003 · SC-006 · C-1 · Q-1/Q-2/Q-3 · R-2
- [X] T004 [P] L1 `src/freegraph/contracts/errors.py` 追加 `InvalidNamespaceError`
      —— **继承族逐字上游 `ValueError`**（`base:540` · **不进** `FreegraphError` 家族 ·
      data-model §1 明示）+ docstring 注明校验 5 规则母版 `base:1263-1284` · 署名头既有
      ⇒ FR-001 · C-7 · Q-4
- [X] T005 L1 `src/freegraph/contracts/protocols.py`：C20 `Store.batch` **仅注解**细化
      —— `ops: Any` ⇒ `ops: Iterable[Op]` · `-> Any` ⇒ `-> list[Result]` ·
      `*args, **kwargs` 承接**保留**（FR-203 字面签名零改动 · R-7）· docstring
      「v1 无实现…（v2）」回溯注记「实现已落地（B31F1）」（拆分而不删 · FR-008）·
      依赖 T003（类型 import）⇒ FR-003 · FR-008 · C-2 · R-7
- [X] T006 L1 `src/freegraph/contracts/runtime.py`：`:158` `store` docstring
      「恒 `None`（B17 已砍 · 形状兼容）」回溯注记（拆分而不删 · B31F1 起真实注入 ·
      FR-104 关联）—— 字段本体 `store: Any = None` **零改动**（F-2）⇒ FR-006 · 义务表 #3
- [X] T007 `src/freegraph/contracts/__init__.py`：`__all__` **38 → 49**（+T003 十符号
      +T004 一符号 · 「B31F1 增量（2026-12-13）」bucket 注释 · `:27-34` B29F1 先例）+
      模块 docstring 计数订正（`:5-6` 同款）—— 依赖 T003/T004 ⇒ FR-001 · R-2
- [X] T008 契约门禁全链条同批（38→49 · B29F1 R-8 的 14 处先例 · Q-18 已定位）：
      `specs/b2f1-contracts-protocols/contracts/public-api.md`（manifest bucket + 计数）·
      `tests/contracts/test_architecture.py:550,1705`（parser bucket + expected）·
      pinned-38 ×10 处（`tests/runtime/test_command_purity.py:293` /
      `test_parse_contract.py:448` / `test_conditional_edge_surface.py:79` /
      `test_channel_contract.py:362` / `test_conditional_edge_contract.py:428` /
      `tests/contracts/test_b14f1_contracts.py:145` / `test_b29f1_contracts.py:282` /
      `test_b16f1_increment_contracts.py:74` 等 —— 以 T031 实测收口为准）·
      `tests/runtime/test_command_purity.py:293` payload 计数 ⇒ SC-005 · R-2
- [X] T009 [P] L1 红测试：新建 `tests/contracts/test_b31f1_contracts.py`（G2 纪律：
      **仅 import `freegraph.contracts`** · B29F1 先例）—— 新 11 符号存在性 / `Item`
      五字段+slots / `SearchItem` 位置签名+score / ops 四元字段与缺省 / `Op`·`Result`
      联合形状 / `IndexConfig` 键集 / `InvalidNamespaceError` 是 `ValueError` 子类而非
      `FreegraphError` / C20 `batch` 注解已细化且 `runtime_checkable` 判定仍工作 /
      签名快照（SC-006：`inspect.signature` 逐参数名对 contracts C-1 表）⇒ FR-001 ·
      FR-003 · SC-006 · C-1/C-2

**Checkpoint**: L1 载体就绪 + 守卫恒绿 ⇒ 用户故事可实现

---

## Phase 3: User Story 1 - 跨会话长期记忆（compile(store=) 端到端）（Priority: P1）🎯 MVP

**Goal**: `compile(store=InMemoryStore())` 后节点经 `runtime.store` 读写 · 跨 invocation
持久 · 未传 store 零破坏（US1 全场景 + US4 的类名/导入面基础）

**Independent Test**: `tests/persistence/test_b31f1_store_e2e.py`（T010）四条全绿 ——
无需 checkpointer（Store 与 checkpoint 正交）· 无需 search/batch 高级语义

### Tests for User Story 1（⚠️ 先红后绿）

- [X] T010 [P] [US1] US1 红测试先行：新建
      `tests/persistence/test_b31f1_store_e2e.py` —— US1 四场景：① 节点 A put → 节点 B
      get 同值 ② 第二次 invocation 仍可读 ③ 异实例隔离 ④ 未传 store ⇒ `runtime.store
      is None`（`if runtime.store:` 安全跳过）—— 此时实现未动 ⇒ 红 ⇒ FR-006 · SC-002

### Implementation for User Story 1

- [X] T011 [US1] L2 `src/freegraph/persistence/store.py`（新 · G30 署名头）核心：
      `InMemoryStore`（`__slots__ = ("_data", "_vectors", "index_config", "embeddings")`
      逐字 `memory:176-181` · `__init__(*, index=None)` `memory:183` —— `index` 槽位
      先承接不启用（T023 补语义）· `supports_ttl` **不覆写**（F 怪癖 · Q-9））+
      `_validate_namespace`（5 规则文案逐字 `base:1263-1284` · 仅 put 调用 = 校验矩阵
      Q-4）+ TTL 守卫（`base:920-924` 文案逐字 · `ttl=None`/哨兵不抛）+ `put`（签名
      C-1 · `_validate_namespace` + 守卫先行）+ `get`（未命中 None）+ `delete`（经
      PutOp 语义 · 未命中静默 · `_data`/`_vectors` 双清理 `memory:404-416`）+ `batch`
      主链 `_prepare_ops`（`memory:375-402`：逐位 results + PutOp `(ns,key)` 折叠 +
      未知 op `ValueError(f"Unknown operation type: {type(op)}")` —— ⚠️ **不经
      `_dedupe_ops`** · Q-13 订正）+ `_apply_put_ops`（**每次新建 Item** —— created_at
      疑点 Q-10 以 T025 D-02 双跑钉死 · 不臆断）⇒ FR-001 · FR-004 · C-1 · Q-4/Q-5/Q-9/Q-10 · R-3
- [X] T012 [US1] L2 `src/freegraph/runtime/_store_context.py`（新私有 · `__all__` 空 ·
      G30 署名头）：`_STORE: ContextVar`（缺省 = 模块级 `_UNSET` 哨兵 —— 三态区分）+
      `bind_store(store)`（contextmanager · token 复原 · `_context.py:47-54` 同款）+
      `get_store()`（公开三态：实例 / `None` / 未绑定 ⇒ `RuntimeError`（文案逐字上游
      `config.py:29` "Called get_config outside of a runnable context"）· D-09 双跑终判）+
      `_get_store_or_none()`（内部读 · 未绑定 ⇒ None · 直调单测零破坏）⇒ FR-005 ·
      SC-003 · C-3 · Q-16 · R-4
- [X] T013 [US1] L3 `src/freegraph/_stategraph.py` 接线（热文件链第 1 环 · 依赖 T011/T012）：
      ① `invoke`（`:964` `bind_run_ids` 同层 with 块）加 `bind_store(self.store)`；
      ② `_stream_main_loop` 入口同款（**核实 stream / stream_events / v3 投影三入口共环**
      = research 遗留项 4）；③ `_wrap_node_action` `:777` `store=None` ⇒
      `store=_get_store_or_none()`（调用期读 · `stream_writer`/`execution_info` 同构 ·
      frozen 形状零改动 · R-5）—— 依赖 T011+T012 ⇒ FR-006 · SC-002 · C-4
- [X] T014 [US1] `src/freegraph/persistence/__init__.py`：`__all__` 追加 `InMemoryStore`
      + import（Q1 导入面 `from freegraph.persistence import InMemoryStore` ·
      `MemorySaver` 同型先例 `:22,25`）⇒ FR-001 · Q1

**Checkpoint**: US1 端到端通 —— T010 四条全绿（MVP 判据）；`quickstart.md` §4/§5 冒烟可跑

---

## Phase 4: User Story 2 - `get_store()` 节点内取用（Priority: P1）

**Goal**: 节点内 `get_store()` 返回当前 store（与 `runtime.store` 同实例）· 三态与上游
逐字一致 · facade 可导入（Q4 代决）

**Independent Test**: `tests/runtime/test_b31f1_store_context.py`（T015）三态全绿 ——
不依赖 search/batch/语义面

- [X] T015 [P] [US2] US2 红测试：新建 `tests/runtime/test_b31f1_store_context.py` ——
      三态：① 图内 `get_store() is store`（`is runtime.store` 同实例）② 无 store 图内
      ⇒ `None`（**MUST NOT 抛错** —— 上游字段 None 同款 · spec US2 场景 3）③ 上下文外
      ⇒ `RuntimeError`（文案含 "outside of a runnable context"）+ `bind_store` token
      复原（嵌套/异常路径）+ 子线程可见（执行器 `copy_context` 同款手工复现）⇒ FR-005 ·
      SC-003 · C-3
- [X] T016 [US2] facade `src/freegraph/graph.py`：`__all__` **10 → 11**（+`get_store` ·
      从 `runtime._store_context` import · `get_stream_writer` 先例 `:45`）+ 模块
      docstring 计数更新（`:8,21` 两处「10 个」表述注记）—— 依赖 T012 ⇒ FR-005 · R-8
- [X] T017 [US2] facade 断言同批（10→11 · 3 处 + 快照）：
      `tests/facade/test_invoke_full_state.py:254` / `tests/facade/test_messages_state.py:113` /
      `tests/facade/test_runtime_fields.py:236`（`== 10` ⇒ `== 11` · 拆分而不删注记）+
      `tests/facade/test_api_snapshot.py` 相关核对 +
      `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` 再生（B29F1 先例）
      —— 依赖 T016 ⇒ SC-004 邻接 · X-03 · R-8

**Checkpoint**: `get_store()` 三态可用 + facade 11 —— US1+US2 独立可测

---

## Phase 5: User Story 3 - store 六方法直接读写 + batch ops 细化（Priority: P1）

**Goal**: 六方法完整语义（search 顺序/filter · list_namespaces · batch 折叠）+ C20
`batch` ops 类型细化 + 语义搜索最小面（Q3 = A）

**Independent Test**: `tests/persistence/test_b31f1_store_methods.py` +
`test_b31f1_store_semantic.py` 全绿 —— 纯 store 单测（不编译图）

- [X] T018 [P] [US3] US3 红测试：新建 `tests/persistence/test_b31f1_store_methods.py`
      —— search 缺省序 = namespace 插入序 × key 插入序（Q-6）/ `filter` 操作符族
      （`$eq/$ne/$gt/$gte/$lt/$lte` + 未知 ⇒ `ValueError("Unsupported operator: …")`
      `memory:590-591`）/ `list_namespaces`（sorted 字典序 · `max_depth` set 去重 ·
      prefix/suffix 含 `*` 通配 · `offset:offset+limit`）/ batch 折叠与逐位（C-5）/
      **put value 不校验**（任意对象/非 dict 接受 —— 防「顺手加校验」回归 ·
      2026-12-13 clarify 实测）/ delete 静默（R-11 表全项）⇒ FR-002 · FR-003 ·
      SC-001 邻接 · C-5/C-7 · Q-6/Q-8
- [X] T019 [US3] `src/freegraph/persistence/store.py` search 语义（热文件链第 2 环）：
      `search(namespace_prefix, /, *, query=None, filter=None, limit=10, offset=0,
      refresh_ttl=None)`（**位置限定 `/` 逐字** `base:779`）+ `_filter_items`
      （`memory:238-265` · 遍历序 = `_data` 插入序）+ `_compare_values`
      （`memory:551-575` · dict 递归/`$` 前缀/list 逐元素/标量 `==`）+ `_apply_operator`
      （`memory:577-591` 逐字含文案）—— 依赖 T011 ⇒ FR-002 · C-1
- [X] T020 [US3] `src/freegraph/persistence/store.py` list_namespaces（链第 3 环）：
      `list_namespaces(*, prefix=None, suffix=None, max_depth=None, limit=100, offset=0)`
      （prefix/suffix 组装 `MatchCondition` 元组 · `base:986-999` 同款）+
      `_handle_list_namespaces`（`memory:460-477` · match 全 AND → max_depth set 去重 →
      `sorted` → 切片）+ `_does_match`（`memory:525-548` · 通配 + 未知类型
      `ValueError`）—— 依赖 T019 ⇒ FR-001 · C-1
- [X] T021 [US3] `src/freegraph/persistence/store.py` batch 细化收口（链第 4 环）：
      `batch(ops: Iterable[Op]) -> list[Result]` 完整语义对位 `_prepare_ops`
      （search 分支接入 T019 · list 分支接入 T020 · PutOp 折叠 · 未知 op ValueError）+
      C20 协议侧双向兼容判据测试就位（`isinstance(InMemoryStore(), Store)` True ·
      上游形状 store 亦满足 —— FR-001）—— 依赖 T019/T020 ⇒ FR-003 · C-2/C-5 · Q-13
- [X] T022 [P] [US3] US3 语义红测试：新建 `tests/persistence/test_b31f1_store_semantic.py`
      —— ① 鸭子 fake callable `index={"embed": fn, "fields": [...], "dims": n}` 下
      `put` 向量化 + `search(query=...)` 相似度排序（`score` 非 None）② **`query` 无
      index ⇒ 显式失败**（X-04 STRICTER · 上游静默忽略是对位反例）③ 零 `langchain*`
      import 守卫（AST 扫描本 feature 新文件）④ `index=False` 单条不索引 ⑤ 路径语法
      （`a.b` / `arr[0]` / `arr[-1]` / `arr[*]` · Q-12）⇒ FR-009 · SC-007 · C-6 ·
      X-01/X-04 · Q-11/Q-12
- [X] T023 [US3] `src/freegraph/persistence/store.py` 语义搜索（链第 5 环 · 依赖 T021）：
      `IndexConfig` 归一（鸭子 callable · query 向量 = `fn([text])[0]` ——
      `EmbeddingsLambda.embed_query` `embed.py:182-195` 同构）+ `__tokenized_fields`
      预处理（`memory:196-201` 同款）+ `get_text_at_path` / `tokenize_path`
      （`embed.py:233-331` **纯标准库整段照抄** · 唯一排除 = `:17` langchain import ·
      X-01）+ `_extract_texts` / `_insertinmem_store`（`memory:418-458` 含 embeddings
      数量不匹配 ValueError）+ `_cosine_similarity`（`memory:493-523` **纯 Python**
      · 无 numpy 分支 · 「NumPy not found」提示不照抄 · P-22）+ `_batch_search`
      （`memory:302-372` · 余弦降序 + max-pooling + offset/limit 池上切片 + scoreless
      补位 · **同步直调无 ThreadPoolExecutor** —— 订正 ② FR-010）⇒ FR-009 · FR-010 ·
      SC-007 · C-6 · Q-11/Q-12/Q-14/Q-15 · R-3/R-9

**Checkpoint**: 六方法全语义 + 语义搜索 + C20 细化 —— US1–US3 独立可测

---

## Phase 6: User Story 4 - 上游代码零摩擦迁移（差分钉死）（Priority: P1）

**Goal**: 上游 ↔ freegraph 双跑差分 D-01…D-12(+b) 判词全登记（SAME 主调 · STRICTER
显式行）· P-20/P-23 两个疑点以双跑钉死

**Independent Test**: `tests/differential/test_b31f1_store_parity.py` 全过（或上游缺席
skip · 判词登记）—— 本故事**以测试为主体**

- [X] T024 [P] [US4] 差分骨架：新建 `tests/differential/test_b31f1_store_parity.py`
      （B29F1 单文件骨架 · fg/up 成对场景函数 + 判词 docstring · 上游缺席 ⇒ skip ·
      B5F2 纪律）⇒ FR-011 · R-10
- [X] T025 [US4] D-01…D-08 实现（追加 · 热文件链第 1 环）：D-01 六方法基本链（Item
      五字段逐项）/ **D-02 覆盖 put（⚠️ P-23 created_at 疑点钉死** —— 上游疑似覆盖也
      刷新 `created_at`（`memory:404-416`）· 实测结果回填 spec 注记 = T034）/ D-03
      未命中（get None · delete 静默）/ D-04 search 前缀+limit/offset/filter（顺序
      双跑实证）/ D-05 list_namespaces 全参数 / D-06 batch 混合+重复 op（`_prepare_ops`
      语义 · Q-13 订正承载）/ D-07 TTL 怪癖（文案逐字 · 类名插值两侧同名）/ D-08
      校验矩阵（**仅 put** · 5 规则文案逐字 · get/search/delete/batch 不校验对位）——
      依赖 T024 ⇒ FR-011 · SC-001 · D-01…D-08 · Q-10
- [X] T026 [US4] D-09…D-12(+b) 实现（追加 · 链第 2 环）：D-09 `get_store` 三态（文案
      逐字终判）/ D-10 compile 端到端（节点读写 + 跨 invocation + bind_store 全链）/
      D-11 实例隔离 + 同实例跨线程共享 / D-12 语义检索（**双侧同一确定性 fake** ·
      排序等价 + 容差断言 —— R-10 口径）/ **D-12b `query` 无 index：上游成功（无分数）
      vs freegraph 失败 ⇒ 判词 STRICTER 行显式登记（P-20 探针实测钉死 + X-04 承接）**
      —— 依赖 T025 ⇒ FR-011 · SC-001/002/003/007 · P-20 · X-04

**Checkpoint**: 差分判词全登记 · P-20/P-23 钉死 —— 迁移判据（US4）可宣布

---

## Phase 7: User Story 5 - 声明面零副作用 + warning 翻转（Priority: P2）

**Goal**: B7F2 裁定 14 翻转（传 store ⇒ 0 warning + 生效）· 五注入项口径不变 ·
B7F2 spec/acceptance/冻结断言同批同步（X-02）

**Independent Test**: `tests/facade/test_compiled_graph.py` 翻转后全绿 +
`pytest tests/differential/ -k b7`（D-78 判词同步）+ 全量回归零回退

- [X] T027 [P] [US5] 翻转红测试：`tests/facade/test_compiled_graph.py` —— `:205`
      `test_store_non_none_emits_exactly_one_warning` 翻转为
      `test_store_non_none_emits_zero_warnings_and_takes_effect`（**0 条 warning +
      `CompiledGraph.store is store` + 节点端到端生效** —— v1.14.0 更强判据 · 拆分而
      不删：原测试体保留为注记）；`:212`/`:217` 两守卫**口径不变**（恒绿）；新增
      「不传 store ⇒ 零 warning + 零实例化」断言（spec US5 场景 1）⇒ FR-007 · SC-004 ·
      F-4 · X-02
- [X] T028 [US5] L3 `src/freegraph/_stategraph.py`（热文件链第 2 环 · 依赖 T013）：
      删除 `:2075-2080` warning 块（「v1 不支持 Store」）—— **原位留翻转注记**（指向
      X-02 + B31F1 · 拆分而不删）；其余五注入项「只记录不警告」代码路径**零触碰**
      ⇒ FR-007 · R-6
- [X] T029 [US5] `tests/differential/parity_probe.py` D-78 同步：`store_warning_count`
      期望与判词注记（fg 侧 1→0 · 判词 DIFF→SAME）—— `:4588/:4707/:4716/:4758` 四处 +
      **`:4592` `store_identity_kept` 不动**（F-9 · 翻转后同一性保持）⇒ SC-004 · F-9
- [X] T030 [US5] B7F2 回溯注记（义务表 #1 · 拆分而不删）：`specs/b7f2-compile/spec.md`
      （裁定 14 :179 + FR-016 + SC-015 + 引文差异 4 + Session 记录各加翻转注记 · 指向
      X-02）+ `specs/b7f2-compile/tasks.md` T011/T019 注记 +
      `specs/b7f2-compile/research.md:161` 文档面注记 ⇒ FR-007 · X-02
- [X] T031 [US5] **v1.11.0 冻结断言实测化收口**：沙箱按本 feature 落地形态改动源码 ⇒
      跑全量套件 ⇒ 变红即入清单 ⇒ 与预登记 24 项（`contracts/upstream-parity.md` §4）
      对照：漏登记项补处置 / 多余项归因；结果回填 tasks.md 实施记录（MUST 含基线计数
      对照 —— Green Baseline 3577/9）⇒ SC-004 · KR-1
      - ✅ **实施记录（2026-12-13 · 实跑收口）**：预登记 24 项 + 增量 3 项之外，
        实测变红**另捕获 ~20 处 pin**（KR-1 风险实装印证 —— 预登记非穷尽）：
        contracts pinned-38 ×10（Q-18 清单）+ 例外集 ×2（b15f1/b16f1 +
        InvalidNamespaceError）+ 异常集 ×1（channel E1-E5）+ 门面 10→11 ×9
        （messages_state / invoke_full_state / runtime_fields / read_contract /
        command_purity / superstep_concurrency / b29f1 F-8 / b33f1 /
        conditional_edge ×2 / parse_contract / b19f1 payload）+ persistence
        __all__ ×3（b14f1/b15f1/b16f1）+ 矩阵行数 ×2（b24f1 ×2 处 + B24F1
        acceptance A2）+ facade 门禁 ×2（facade_gates 集合 + api_snapshot 再生）
        + 验收脚本 ×4（B8F1/B8F2/B18F1/B24F1）+ **裁定 14 翻转断言 ×4**
        （compiled_graph ×3 + compile_validation nv5b）+ parity_probe D-78 判词
        + Store 机读行 baseline（授权差异 +B31F1 · 机制订正：HEAD 已含 B11F1
        措辞 ⇒ 还原逻辑双世界稳健化）。**全部处置为绿**（逐处见各任务注记 +
        git diff）；无未处置变红。

**Checkpoint**: 裁定 14 翻转完成 + B7F2 全绿 —— 全部故事收口

---

## Phase 7.5: User Story 6 - SqliteStore 持久化（增量 · 发起者 2026-12-13 裁决 B）（Priority: P1）

**Goal**: 智能体持久化开箱即用 —— `SqliteStore`（上游 `sqlite/base.py` 同步面**无依赖
适配照抄** · X-05/X-06 登记）：跨进程持久 + TTL 真实面（B1 · sweeper 照抄含线程）+
纯 Python 向量面（A2）+ orjson→json 机械替换 + 商标改名守卫

**Independent Test**: `tests/persistence/test_b31f1_sqlite_store.py`（T041）全绿 +
差分 D-13…D-19（T047）—— 与 US5（翻转）无文件交叉 · **可与 Phase 7 并行**

> ⚠️ 本阶段任务编号 T041+ 追加（既有 T001–T040 编号保持稳定 · 不重编号 · 拆分而不删）；
> Polish（T032–T040）的**执行时机** = 本阶段全部完成后（交叉修订见下方「增量交叉修订」块）。
> 依据 = spec 增量节（FR-013…FR-018 · P-24…P-30 · X-05/X-06 · D-13…D-19 ·
> SC-010…SC-013 · 义务 #11…#14）+ plan 增量节（R-13…R-15）+ research Q-21…Q-30。

### Tests for User Story 6（⚠️ 先红后绿）

- [X] T041 [P] [US6] US6 红测试：新建 `tests/persistence/test_b31f1_sqlite_store.py`
      —— ① 构造 + `from_conn_string`（contextmanager · check_same_thread=False +
      autocommit · finally close）② `setup()` 迁移幂等（两次 setup 无重复迁移 · D-19）
      ③ 六方法 SQL 链（同 D-01 脚本）④ TTL 双语义并存：`SqliteStore.put(ttl=...)`
      **不抛** + swept 前 get 可读 + `sweep_ttl()` 后 None（SC-011）+ `InMemoryStore`
      同操作仍抛 `NotImplementedError`（守卫不回退）⑤ sweeper：`start_ttl_sweeper`
      自动删除 + `stop_ttl_sweeper() -> bool`（时序容差 · KR-11）⑥ 跨实例持久（关→重开
      同文件读）⑦ 向量面：鸭子 fake + `distance_type` 三值排序（cosine 缺省）⑧ json
      边界：非序列化值 put ⇒ `TypeError` 家族（文案不断言 · D-17 承载）⑨ SQL 函数注册名
      = `_freegraph_namespace_match`（商标改名 · P-29）—— 此时实现未动 ⇒ 红
      ⇒ FR-013…FR-016 · SC-010…SC-012 · C-8…C-11

### Implementation for User Story 6

- [X] T042 [US6] L2 `src/freegraph/persistence/sqlite.py`（新 · G30 署名头 · 热文件链
      第 1 环）：`SqliteStore` 核心 —— ⚠️ **实施轮落点订正（2026-12-13 · 拆分而不删）**：本任务原写
      `persistence/sqlite.py`（新）—— 该路径已被 **B15F1 `SqliteSaver`** 占用
      （plan/tasks 编写时的路径假设错误）⇒ 实际落点 = **`persistence/sqlite_store.py`**
      （SqliteSaver 模块零触碰 · 实施中一度误覆盖 ⇒ `git checkout` 即时恢复 ·
      全量回归验证无损）；T049 守卫扫描路径同批订正。 —— 构造签名逐字（`:855-863` · deserializer 注解去
      Fragment）+ `from_conn_string`（`:1012-1039` 逐字）+ `setup()`（MIGRATIONS/
      VECTOR_MIGRATIONS + `store_migrations` 账本幂等 `:40-88,1060-1102` · 版本语义照抄
      = research 遗留项 7）+ `_cursor` 事务上下文 + `threading.Lock`（`:871`）+
      SQL 函数注册 `_freegraph_namespace_match`（商标改名 · `:96-103` 对位）+ `batch`
      SQL 主链六方法（`:1236` · GLOB 转义 `:110+` · prefix 编码照抄 · 分工细节以
      D-05 等价双跑钉死 = research 遗留项 5）⇒ FR-013 · C-8 · Q-21/Q-22/Q-27/Q-28
- [X] T043 [US6] 同文件 TTL 真实面（链第 2 环）：`supports_ttl = True` + put 侧
      `expires_at` 写入（op 级 `:384` / config 级 `:324,924,1417`）+ `sweep_ttl()`
      （`:1129-1143` DELETE 逐字）+ `start_ttl_sweeper(sweep_interval_minutes=None)`
      daemon 线程 `ttl-sweeper`（`:1145-1196`）+ `stop_ttl_sweeper(timeout=None)`
      （`:1203`）+ `TTLConfig`（`default_ttl`/`refresh_on_read`）—— **读取不过滤过期**
      语义照抄（B1 · FR-014）⇒ FR-014 · C-9 · Q-23/Q-24
- [X] T044 [US6] 同文件纯 Python 向量面（链第 3 环 · A2）：`store_vectors` BLOB =
      `struct.pack` float32（对位 `serialize_float32` `:1358,1391`）+ `distance_type`
      三值（cosine 缺省/l2/inner_product · `:506-518` 语义）+ Python 侧距离 + 排序/
      max-pooling/补位**复用 `InMemoryStore._batch_search` 实现**（T023 产物 · 不造
      第二套）+ 鸭子 embedding（复用 C-6 边界）+ `query` 无 index 显式失败（X-04 同款）
      ⇒ FR-015 · C-10 · X-05/X-06 · Q-26
- [X] T045 [US6] 同文件 json 边界收口（链第 4 环）：orjson → stdlib `json`
      （dumps/loads 对位 · Fragment 分支消失 · `deserializer` 参数保留）+ 非序列化值
      `TypeError` 家族对位（文案 DIFF 由 D-17 承载 · 不断言文案）⇒ FR-016 · C-11 ·
      X-05 · Q-25
- [X] T046 [US6] `src/freegraph/persistence/__init__.py`：`__all__` += `SqliteStore`
      （F-11 加性 · 既有四项零删除 · 与 T014 的 `InMemoryStore` 同批语义）⇒ FR-013 · F-11
- [X] T047 [P] [US6] 差分追加 D-13…D-19（`tests/differential/test_b31f1_store_parity.py`
      追加 · 热文件链续 T026）：D-13 六方法 SQL 链 / D-14 TTL swept 前后（时序容差）/
      D-15 sweeper 启停计数 / D-16 跨实例持久（双侧 `from_conn_string`）/ D-17 非序列化
      值（类型家族核对 · 文案 DIFF 判词）/ D-18 向量排序等价 + score 容差（双侧同 fake）/
      D-19 迁移幂等 + D-09 扩展注记（SQL 函数注册名 DIFF · P-29）⇒ FR-018 · SC-010 ·
      D-13…D-19
- [X] T048 [P] [US6] `THIRD_PARTY_NOTICES` 登记（义务 #11 · F-12 · 首个源码引入先例）：
      langgraph（MIT · LangChain, Inc.）条目 + 「适配自 `langgraph/store/sqlite/base.py`」
      说明 + 既有行零改动 ⇒ FR-017 · SC-013
- [X] T049 [P] [US6] 商标 + 零依赖守卫测试：新建守卫断言 —— ① 本 feature 全部新文件
      AST 无 `orjson` / `sqlite_vec` / `langchain*` / `langgraph*` import（SC-013 ·
      KR-12）② 新文件标识符与字符串常量面无 `langgraph` 字样（证据引用注释
      `langgraph/…:行号` 格式除外）③ `_freegraph_namespace_match` 注册名断言 ⇒
      FR-017 · SC-013 · KR-12

### 增量交叉修订（既有 Polish 任务的同批注记 · 拆分而不删）

- **T032**（COMPAT 销账）：义务 #5 与 #12 **合并**——Store 机读行 baseline 授权差异
  一次覆盖双事实（InMemoryStore + SqliteStore）+ :63「可选 SqliteStore」销账；
- **T036**（acceptance.py）：A 组 += SqliteStore 段（持久性 / TTL 双语义 / 向量面 /
  迁移幂等抽查）；
- **T039**（全量验证）：+= `tests/persistence/test_b31f1_sqlite_store.py` +
  差分 `-k b31f1` 含 D-13…D-19 + AST 守卫（T049）；
- **T040**（收口核对）：义务表 += #11…#14 + research 遗留项 += 5/6/7 +
  plan 增量完成判据 5 项。

**Checkpoint**: SqliteStore 全套可用（持久 + TTL + 向量面）+ 守卫绿 —— 增量收口

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: 销账注记（义务表 10+4 项 · #1…#14 · analyze 补（L3））+ 验收 + 回归对表

- [X] T032 [P] `COMPAT.md` 销账（义务表 #5 · 同批原子）：`:63`（B31F1 行 ✅）/ `:105`
      （步 20 销账）/ `:142`+`:151`（依赖边 · B7F2 store 生效兑现）/ `:178`（Store 机读
      行「协议等价 · v1 无实现」→ 实现落地 · 「MemoryStore」措辞重读注记）/ `:260`
      （功能域行）/ `:272`（Store 澄清更新）/ `:291`（证据节）/ **B30F1 行承接注记**
      （义务 #13 显式化 · analyze 补（M8）：`AsyncSqliteStore` 母版指向 = 上游 `aio.py` ·
      v1.8.0 承接通则）+ **`tests/contracts/
      test_b24f1_compat.py:148+` `test_store_machine_row_matches_baseline` 授权差异清单
      +B31F1 条目同批**（F-8 · v1.14.0 替换不弱 —— baseline 机制保留）· 拆分而不删
      ⇒ FR-012 · SC-009
- [X] T033 [P] B2F1 回溯（义务表 #2）：`specs/b2f1-contracts-protocols/contracts/
      public-api.md` `:36/:152/:165/:301/:333/:360/:416` 七处状态更新（batch ops 已细化 /
      Store 已实现 / C20 状态行）+ 「MemoryStore」宽写重读注记 + 「取值 MUST 为纯映射」
      重读注记（= 设计输入 · 非运行期断言 · 上游 put 实测不校验）—— 拆分而不删
      ⇒ FR-008 · 义务表 #2
- [X] T034 [P] 本 feature spec 注记回填（research 遗留项 1/3 · 拆分而不删）：
      `specs/b31f1-store/spec.md` —— ① FR-003/D-06/**US3-5/P-13**「`_dedupe_ops` 同款」
      订正注记**复核确认**（analyze 扩围（M2）：spec 共 3 处 + US3 场景 5 —— 均已于
      2026-12-13 analyze 修复轮就地注记 · 实为 `_prepare_ops` 语义 · Q-13 · 本任务 = 复核
      而非首修）② 偏离登记表增补 **X-04** 行 + 对照表增补
      **P-20** 行（STRICTER · 三态一致 v1.12.0 · 注：D-12b 差分表行已于 analyze 修复轮
      补入 spec 差分场景组）③ Edge Case「覆盖保 created_at」按
      T025 D-02 实测结果注记（Q-10 疑点终判 · analyze 修复轮已把「实测钉死」软化为
      「疑点 · 以 D-02 为终判」· 本任务 = 依实测落终判）⇒ FR-003 · X-04 · Q-10/Q-13
- [X] T035 [P] 立项书 + 行业报告（义务表 #7/#8）：`harness/proposals/立项书.md` §5.2
      补 B31F1 行（COMPAT = 唯一权威）+ `harness/reports/图框架的行业定位.md` :201 附近
      旧定位「Store 不进 v1」重读注记（仅分析框架 · 不动正文）⇒ FR-012
- [X] T036 [P] 一键验收：新建 `harness/verification/B31F1/acceptance.py`（GATES 结构
      照 B28F1/B29F1）—— A 组覆盖：六方法链 / TTL 怪癖 / 校验矩阵 / `get_store` 三态 /
      compile 生效零 warning / 语义检索 / 差分抽查 / 门禁（零依赖 + facade 11 +
      runtime 32）⇒ FR-012 · SC-008
- [X] T037 [P] 人工验收记录：新建 `harness/verification/B31F1/manual-verification.md`
      —— 五段式 + fake 轮转录 + 真实轮说明 + 零出站 socket 观测（G27 口径 · 只观测不
      阻断 · 框架出站 = 0）+ **追认文字：X-02（裁定 14 翻转）+ X-03（facade 10→11）+
      COMPAT baseline 授权差异 合并同一段逐条列明一次签署**（v1.18.1 计数口径 ·
      B2F2 §7.5 先例 · 发起者签署）⇒ SC-008 · X-02/X-03
      - ✅ **实施记录（2026-12-13）**：五段式落盘 + fake 轮转录（acceptance 8/8 +
        quickstart §1…§11 全绿）+ 真实轮说明（store 层无模型面 ⇒ 对位 = 上游双跑差分
        + SqliteStore 真实 db 文件）+ 零出站（G27 口径 · 无网络面）+ **追认段合并一段**
        （X-02 + X-03 + baseline 授权差异 · v1.18.1 计数口径 · B2F2 §7.5 先例）·
        **待发起者签署**（完成报告呈签）。
- [X] T038 文档守卫断言（宪法 v1.13.0 · **安排在 T037 之后**）：新建守卫测试断言
      `harness/verification/B31F1/manual-verification.md` 存在 + 含必需实测输出（fake 轮
      转录非空 · 「符合预期」不算）+ 追认段存在 —— 落 `tests/`（归属目录 tasks 执行时
      按既有惯例）⇒ SC-008 · 宪法 v1.13.0
      - ✅ **实施记录（2026-12-13）**：`tests/persistence/test_b31f1_doc_guards.py`
        3/3 绿（记录存在 + 实测输出非空（pytest 计数行 / [PASS] 闸口行 · 「符合预期」
        不算）+ 追认段三事项逐条）· 路径 bug（parents[3]→[2]）实施中即修。
- [X] T039 全量验证：① `pytest tests/ -q` 全量零回退（对照 T001 基线 ≥3577/9）
      ② `pytest tests/differential/test_b31f1_store_parity.py -q` 全过 ③
      `harness/verification/B31F1/acceptance.py` 全过 ④ `quickstart.md` §1…§11 冒烟
      逐条（analyze 补（L4）：§9…§11 = SqliteStore 增量段）⑤ 零依赖守卫（`dependencies == []` + 新文件 AST 无 `langchain*`/`langgraph*`
      import + G28 断网档）⇒ SC-001…SC-005 · FR-010
      - ✅ **实施记录（2026-12-13 · 官方终验）**：全量 **3690 passed / 16 skipped /
        0 failed**（197.47s · 对照基线 3577/9：passed +113 可复算 · skipped +7 =
        SqliteStore 差分缺席纪律 · 零回退）· 差分 13 passed + 7 skipped · acceptance
        8/8 PASS · quickstart §1…§11 全绿 · 跨 feature 验收 ×7 全 PASS · 零依赖守卫绿。
- [X] T040 收口核对：plan.md「完成判据」8 项逐条勾选 + 义务表 10 项（research R-12）
      逐项对账 + SC↔任务追溯表复核（本文件两张表）+ COMPAT 步 20 销账确认 +
      research 遗留 4 项（Q-2/Q-10/X-04/stream 内环）全部闭环注记 ⇒ FR-012 · SC-009
      - ✅ **实施记录（2026-12-13 · 收口对账）**：义务表 #1…#10 + 增量 #11…#14
        **全部销账**（#1 B7F2 四断言+注记 ✓ / #2 public-api 三行+双措辞 ✓ / #3 runtime
        docstring ✓ / #4 protocols ✓ / #5 COMPAT 8 处+baseline ✓ / #6 facade 11+快照+
        追认段 ✓ / #7 立项书 §5.2 ✓ / #8 行业报告 ✓ / #9 verification 落盘 ✓ / #10 差分 ✓ /
        #11 notices ✓ / #12 COMPAT 双处 ✓ / #13 B30F1 承接 ✓ / #14 FR-010 措辞 ✓）·
        research 遗留 1–7 全闭环（1 = D-02 终判 / 2 = PutOp.value 无缺省 / 3 = X-04+P-20
        增补 / 4 = stream 内环共环核实 / 5 = D-05 双跑 / 6 = deserializer / 7 = 迁移账本
        index 版本语义）· plan 完成判据 12 项勾选 · **唯一开放项 = 追认段签署**。

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 无依赖 —— 立即可跑（T001）
- **Foundational (Phase 2)**: 依赖 Setup —— **阻塞全部用户故事**（L1 载体 + 守卫）
- **US1 (Phase 3) 🎯 MVP**: 依赖 Foundational（T003/T004 类型）
- **US2 (Phase 4)**: 依赖 Foundational + US1 的 T012（`_store_context` 载体）
- **US3 (Phase 5)**: 依赖 US1 的 T011（store 核心）—— search/batch/语义叠加其上
- **US4 (Phase 6)**: 依赖 US1–US3 全部实现（差分对象 = 完整面）
- **US5 (Phase 7)**: 依赖 US1 的 T013（接线）—— 翻转删除与接线同文件串行
- **US6 (Phase 7.5 · 增量)**: 依赖 Foundational（T003 类型）+ US3 的 T023（向量面复用
  `_batch_search`）—— 与 Phase 7 无文件交叉 **可并行**
- **Polish (Phase 8)**: 依赖全部故事（**含 Phase 7.5 增量** · T037/T038 严格后序）

### User Story Dependencies

- **US1 (P1)**: Foundational 后即可 —— 与其他故事无实现依赖（MVP）
- **US2 (P1)**: 需 T012（US1 内）—— 载体共享是本 feature 的结构性依赖（三访问器同文件）
- **US3 (P1)**: 需 T011（US1 内）—— 同上（store 引擎单文件叠加）
- **US4 (P1)**: 需 US1–US3 完成（差分 = 全面对位）
- **US5 (P2)**: 需 T013（US1 内）—— `_stategraph.py` 热文件链
- **US6 (P1 · 增量)**: 需 Foundational + US3 的 T023（向量面复用）—— 与 US5 可并行

### 热文件串行链（MUST 遵守 · 同文件修改不并行）

- **`src/freegraph/persistence/store.py`**: T011 → T019 → T020 → T021 → T023
- **`src/freegraph/persistence/sqlite.py`（增量）**: T042 → T043 → T044 → T045
- **`src/freegraph/_stategraph.py`**: T013 → T028
- **`contracts/__init__.py` + 门禁链**: T003/T004 → T007 → T008
- **`tests/differential/test_b31f1_store_parity.py`**: T024 → T025 → T026 → T047（增量）
- **`specs/b31f1-store/spec.md`**: T034（唯一触碰点）

### Within Each User Story

- 红测试 MUST 先写并确认 FAIL（T010/T015/T018/T022/T027 均在对应实现任务之前）
- 类型（L1）先于 引擎（L2）先于 接线（L3）先于 注记（Polish）
- 追认文字（T037）MUST 在全部实现与断言同步落定之后；守卫断言（T038）MUST 在 T037 之后

### Parallel Opportunities

- Phase 2：T002 / T003 / T004 / T009 四任务并行（不同文件）；T005/T006/T007 串行于 T003/T004 后
- Phase 3：T010（红）与 T011 无依赖冲突（测试文件 vs 实现文件）可同批启动
- Phase 5：T018 / T022 两个红测试文件并行
- **Phase 7 ∥ Phase 7.5（增量）**：US5（翻转 · `_stategraph.py`/facade 测试）与
  US6（SqliteStore · `persistence/sqlite.py`）无文件交叉 —— 多人时可完全并行
- Phase 7.5 内：T041（红）/ T048（notices）/ T049（守卫）与 T042 四路并行
- Phase 8：T032 / T033 / T034 / T035 / T036 五任务并行（五个不同文档/脚本）

---

## Parallel Example: Phase 2 Foundational

```bash
# 同时启动（不同文件 · 无相互依赖）:
Task: "冻结面负向守卫 in tests/persistence/test_b31f1_freeze_guards.py"          # T002
Task: "L1 contracts/store.py 十符号 in src/freegraph/contracts/store.py"        # T003
Task: "L1 InvalidNamespaceError in src/freegraph/contracts/errors.py"           # T004
Task: "L1 红测试 in tests/contracts/test_b31f1_contracts.py"                    # T009
# 之后串行: T005 (protocols) → T006 (runtime docstring) → T007 (__init__) → T008 (门禁链)
```

## Parallel Example: User Story 3

```bash
# 两个红测试文件并行（都只依赖已完成的 US1 核心）:
Task: "六方法语义红测试 in tests/persistence/test_b31f1_store_methods.py"       # T018
Task: "语义搜索红测试 in tests/persistence/test_b31f1_store_semantic.py"        # T022
# 实现侧严格串行（同一文件）: T019 → T020 → T021 → (T023)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup（T001 基线）
2. Complete Phase 2: Foundational（CRITICAL —— L1 载体阻塞一切）
3. Complete Phase 3: User Story 1（T010–T014）
4. **STOP and VALIDATE**: T010 四条全绿 + `quickstart.md` §4 冒烟 ⇒ MVP（跨会话记忆端到端）

### 增量交付序（2026-12-13 裁决 B 后）

US6（Phase 7.5 · T041–T049）= **独立增量包**：仅依赖 Foundational + T023（向量面复用）
⇒ 可在 US2–US5 之间任意时点插入（多人时与 US5 并行）；单人顺序建议 =
Phase 1→2→3→4→5→**7.5**→7→8（7.5 先于 7 亦可 · 无交叉）。

### Incremental Delivery

1. Setup + Foundational ⇒ L1 就绪
2. + US1 ⇒ 端到端记忆（MVP）→ + US2 ⇒ `get_store()` 取用面 → + US3 ⇒ 六方法全语义 +
   细化 + 语义搜索 → + US4 ⇒ 迁移判据（差分全登记）→ + US5 ⇒ 翻转收口 → Polish ⇒ 验收

### Parallel Team Strategy

多人时：Foundational 合做 → A: US1→US3（引擎链）/ B: US2→US5（接线与翻转 · 与 A 在
T013/T028 汇合于 `_stategraph.py` · MUST 串行协调）/ C: US4 差分（待 A 完成后续接）。

---

## Notes

- [P] = 不同文件 + 无未完成依赖；[Story] 仅用户故事阶段
- 每条 SC 已挂**判定任务**（宪法 v1.11.0 · 「实现任务不构成交付判据」）
- 冻结断言 24 项预登记 = `contracts/upstream-parity.md` §4 + 增量 §「冻结断言增量」
  （25–27）· **T031 实测收口为准**（预登记非穷尽 · 漏 1 处 ⇒ 永久红 CI = KR-1）
- 追认预算：X-02 + X-03 + baseline 授权差异 = **合并一段一次签署**（v1.18.1 计数口径）；
  增量 X-05/X-06 = 自研区 ① + DIFF 登记 · **不新增追认**（红线优先明文授权）
- 上游换版（≠ 1.2.11）⇒ 全部锚点 MUST 重核（原则 XI · 本 tasks 引用的行号全部作废重取）
- 怪癖三条 MUST NOT「修正」：InMemoryStore TTL 不支持 / put value 不校验 / delete
  未命中静默 —— ⚠️ 增量注记：SqliteStore 的 `supports_ttl=True` **不是**对怪癖的修正
  （两 store 各对其上游 · SC-011 并存断言）
- **商标纪律（增量 · 宪法 IX）**：新文件标识符/字符串常量面无 `langgraph` 字样
  （SQL 函数名改 `_freegraph_namespace_match` · 证据引用注释格式除外 · T049 守卫）
- **源码引入纪律（增量 · 宪法 X）**：首个「引入上游源码适配」⇒ THIRD_PARTY_NOTICES
  登记（T048）+ 上游文案不整段照抄（行为 + 必要结构照抄）
- 每任务或逻辑组完成后 commit；checkpoint 处可独立停下验证
