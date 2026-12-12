---

description: "Task list for B29F1 · 节点策略（retry / cache / error_handler / timeout / trace / input_schema + set_node_defaults / add_sequence + GAP-1）"
---

# Tasks: B29F1 · 节点策略（六关键字 + 桩退役 + GAP-1）

**Input**: Design documents from `specs/b29f1-node-policies/`

**Prerequisites**: [plan.md](./plan.md) · [spec.md](./spec.md) · [research.md](./research.md) ·
[data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

**Tests**: **包含**（spec FR-011 明令 TDD 先红后绿 + 宪法原则 VI「判据级可追溯」：每条 SC
MUST 挂可判定测试）。差分 D-01…D-26 落 `tests/differential/test_b29f1_node_policy_parity.py`
（上游缺席 ⇒ skip · B5F2 纪律 · B28F1 骨架）。

**Organization**: 按 `spec.md` 的 **8** 个用户故事分组；US1–US5 为 P1，US6–US8 为 P2。
Setup / Foundational / Polish 为跨切面，不带故事标签。**接线方式 = research R-1…R-12**：
三层平铺字段（`defer` 先例）· `_inner` 重试循环（相位 ③ 窗口）· ③″ handler 批 ·
缺省进程内缓存 · 超时拒绝语义（候选 ④ 裁决 A）· 冻结面 F-1…F-12 零改动
（持面 12→13 = 既有测试守卫加性更新 · F-10 归类经发起者 2026-12-12 拍板选项 A ·
非 E-6 破冻结面）。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行（**不同文件** / 无未完成依赖）
- **[Story]**: `US1`…`US8` —— 仅**用户故事阶段**的任务带
- 每条任务 MUST 带**精确文件路径**；行尾用 `⇒ FR-xxx · SC-xxx · I-x · D-xx` 标注追溯
- ⚠️ 同一文件的多项修改 MUST 串行（两大热文件链已在各任务标注：
  `_stategraph.py` 链 T013→T014→T027→T032→T035/T036→T043 ·
  `superstep.py` 链 T012→T015→T019→T024→T031→T040→T046 ·
  差分文件追加链 T021→T025→T028→T033→T038→T041→T044→T047）

## 路径约定

- L1（修改 + 新私有模块）：`src/freegraph/contracts/types.py` / `errors.py` /
  `__init__.py` / **`_cache_key.py`（新）**
- L2（修改 + 新私有模块）：`src/freegraph/runtime/superstep.py` /
  **`_retry.py`（新）** / **`_node_cache.py`（新）** / `_execution_info.py`
- L3（修改）：`src/freegraph/_stategraph.py`
- 零改动核对：`src/freegraph/runtime/__init__.py`（`__all__` 32 · F-7）·
  `src/freegraph/graph.py`（门面 10 · F-8）· `persistence/*`（F-12）·
  `runtime/_fanout.py`（描述符形状 F-4 · 仅注记任务触碰注释行）
- 测试：`tests/contracts/` · `tests/runtime/` · `tests/facade/` ·
  `tests/observability/` · `tests/differential/`
- 验收：`harness/verification/B29F1/`
- 文档注记：`COMPAT.md` · `specs/b4f1-schema-reducer-parse/` ·
  `specs/b2f1-contracts-protocols/contracts/public-api.md` ·
  `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt`（拆分而不删）

---

## 基线 / 预登记红点（实施前先读）

**基线**（2026-12-12 实跑 · plan.md Green Baseline）：
`.venv/bin/python -m pytest tests/ -q` ⇒ **3364 passed, 9 skipped**（176.67s ·
9 skip 均为 Windows 分支档）⇒ 实现后 MUST ≥ 该基线且零回退。

| # | 预登记红点 | 处置任务 |
|---|---|---|
| **RED-1** | `tests/facade/test_runtime_fields.py:113-138`（断言 `info.node_first_attempt_time is None` · L-3 登记项载体）——US1 填实 float 后必红 | T020（**拆分而不删**翻转：None→float 断言更新 · L-3 登记文字保留为历史注记 · 判据只可更严） |
| **RED-2** | `tests/facade/test_facade.py:42-44`（`NOT_DELIVERED_PATTERN`）+ `:256-282`（`TestRemainingBuilderMethodsNotWired` 期望 `NotImplementedError`）+ `tests/facade/test_stategraph_validation.py:240-248` —— US5 桩退役后必红 | T037（同款翻转 · 原判定文字保留为历史 · 判据只可更严） |
| **RED-3** | 持面 12 键冻结守卫 —— US4 加 `_node_cache` 第 13 键后必红。⚠️ **实施轮修订登记**：实际 **5 处**（原登记 1 处）：`test_conditional_edge_contract.py:435` · `test_conditional_edge_surface.py:85` · `test_compiled_graph.py:141` · `test_invoke_full_state.py:225` · `harness/verification/B8F1/acceptance.py:777` | T032（5 处同批增量注记 12→13 · F-10 = **既有测试守卫加性更新**（选项 A 裁决 · 非 E-6 破冻结面）· N-12 · 拆分而不删） |
| **RED-4** | `tests/differential/test_invoke_runtime_parity.py:25`（D-148 · `node_first_attempt_time` float 分叉登记）—— US1 填实后分叉消失 | T020（注记翻转 · 拆分而不删 · N-11） |
| **RED-5** | `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt:39-45`（`add_node` / `add_sequence` / `set_node_defaults` 签名行）—— T013 与 US5 签名变化后必红 | T013（第一次再生 `--update-api-snapshot`）+ T037（第二次再生）· 自检核对（`test_api_snapshot.py:222-223` 前缀自检） |
| **RED-6** | 契约层 pinned-31 断言 **12 处**（`test_architecture.py:546,1681` + T009 清单 10 处）—— T007 后必红 | T008 / T009 同批翻 38 |
| **RED-7** | `tests/runtime/test_command_purity.py:333`（`NodeSpec` 参数字段表 `== ["subscribes","run","defer"]`）—— T012 加 6 字段后必红 | T012（按 **B28F1 先例**扩展字段表 + 追加「新增字段 MUST 带缺省」· 判据只可更严 · 原判定文字保留） |
| **RED-8** | 各故事阶段新红测试（TDD · 实现未动时 MUST 为红） | 各阶段实现任务转绿 |

| # | 必须保持绿 | 说明 |
|---|---|---|
| **KEEP-1** | `tests/rendering/`（mermaid 渲染既有用例） | `metadata` / `defer` 标记面零改动（F-5/F-11）· handler 导出面变化仅涉新增节点（KR-6 探针承载 · 既有图零 handler ⇒ 零影响） |
| **KEEP-2** | `tests/runtime/test_b28f1_freeze_guards.py`（B28F1 F-6：`runtime.__all__` == 32 + defer 类） | F-7 零变化（新模块全私有）· F-11 defer 门零改动 |
| **KEEP-3** | `tests/differential/` 既有差分（b7f1 / b15f1 / b16f1 / b18f1 / b28f1 等） | 冻结面 + 既有行为零回退 |
| **KEEP-4** | `tests/persistence/`（B14F1/B15F1 载荷用例） | F-12 checkpointer 协议/载荷零改动（缓存不落盘） |
| **KEEP-5** | `tests/facade/test_facade_gates.py` 兼容矩阵守卫 | COMPAT 行更新（T010 机读段 +7 行 / T049 销账注记）若触发守卫 ⇒ **拆分而不删**处置（等价程度不得变差） |
| **KEEP-6** | `tests/contracts/test_c25_retirement.py:27-46`（`add_node` 无 `alias` + `_NodeRecord`/`_BuilderSpec` 字段快照仅断 alias 缺失） | B29F1 加性字段不触判据（无 alias 引入） |
| **KEEP-7** | `tests/runtime/test_superstep_concurrency.py` / `test_superstep_errors.py` 既有并发/错误用例 | B12F1 承重面零改动（`_worker` catch 序契约 · R-2 接线不动 `_worker`） |

> **纪律**：RED-1…RED-7 MUST 按「拆分而不删 + 判据只可更严」处置；KEEP-1…KEEP-7 MUST
> 保持绿；其余测试 MUST 保持绿；**MUST NOT** 写永久红的 CI。

## 行数预算（实施期实测 · plan.md Scale/Scope）

实现 ~900 行（L1 ~200 / L2 ~450 / L3 ~250）· 测试 ~1200 行 · 文档与注记 ~400 行 ·
合计 ~2500 行 · 5–7 人日（建议值 · 立项核实）。**MUST NOT 削减判据换行数**。

⚠️ **2026-12-13 实施轮实测回填**（T052⑥ · 拆分而不删 · 原建议值保留为历史）：
实现（src）tracked +1098/-43 + 新文件 322 行（`_cache_key.py` / `_node_cache.py`
/ `_retry.py`）≈ **~1380 行**；测试 tracked +314/-97 + 新文件 13 个 4465 行 ≈
**~4680 行**；验证与注记（`harness/verification/B29F1/` 362 行 + COMPAT/specs
注记）≈ **~450 行** + spec 文档集（规格阶段产物 · 另计）。**超建议值原因** =
判据级覆盖密度（差分 26 场景 + 100+ 单测用例 · acceptance A1…A7 · 冻结面
守卫）+「拆分而不删」注记纪律 + 上游锚点逐条对位（每断言带 `路径:行号`）——
属「MUST NOT 削减判据换行数」的合规方向。

---

## 追溯表（FR → 任务）

| FR | 内容 | 实现任务 | 判定任务 |
|---|---|---|---|
| FR-001 | `retry_policy` 重试引擎 | T018 / T019 | T017 / T020 / T021 |
| FR-002 | `cache_policy` 节点缓存 | T006 / T030 / T031 / T032 | T029 / T033 |
| FR-003 | `error_handler` 错误钩子 | T013（注册）/ T023 / T024 | T022 / T025 |
| FR-004 | `timeout` 执行 + GAP-1 | T005 / T013（coerce 时机）/ T027 / T046 | T026 / T028 / T045 / T047 |
| FR-005 | `trace_policy` trace 策略 | T004 / T040 | T039 / T041 |
| FR-006 | `input_schema` 输入通道收窄 | T014（槽位）/ T043 | T042 / T044 |
| FR-007 | `set_node_defaults` 真实实现 | T013（`_node_defaults`）/ T035 | T034 / T038 |
| FR-008 | `add_sequence` 真实实现 | T036 | T034 / T038 |
| FR-009 | `add_node` 六关键字接受 | T004（warning）/ T013 | T011 / T034 / T037 / T038 |
| FR-010 | 边缘语义钉死 | ——（登记 + 探针） | T048（+ T025 D-10 结构性） |
| FR-011 | 冻结面负向守卫 | ——（负向断言） | T003 / T016 / T052 |
| FR-012 | 文档与验收登记 | T010 / T047（GAP-1 注记）/ T049 / T050 / T051 | T052 |

## 追溯表（SC → 任务 · 宪法 v1.11.0 判据级覆盖）

| SC | 内容 | 判定任务（MUST 为测试/可执行判据 · 非实现任务） |
|---|---|---|
| SC-001 | 重试语义与上游差异 == 0 | T017（单元）+ T021（差分 D-01…D-06 · D-26） |
| SC-002 | 组合顺序与上游逐字一致 | T022 + T025（差分 D-07…D-10） |
| SC-003 | 超时四件套一致（归一/拒绝/家族/解析） | T026 + T028（D-11/D-12）+ T045 + T047（D-13/D-24） |
| SC-004 | 缓存三态执行计数相等 | T029 + T033（差分 D-14…D-16） |
| SC-005 | defaults 优先级与边界矩阵一致 | T034 + T038（差分 D-17/D-18） |
| SC-006 | add_sequence 语义一致（含文案） | T034 + T038（差分 D-19/D-20） |
| SC-007 | 六关键字零 TypeError + 桩退役 | T011 / T013（接受面）+ T037（退役）+ T038（差分 D-21） |
| SC-008 | trace / input_schema / GAP-1 一致或显式登记 | T039 + T041（D-23）+ T042 + T044（D-22）+ T048（D-25）· D-24（与 SC-003 共用 · T045/T047） |
| SC-009 | 冻结面全绿 + 回归零回退 + 验收全过 | T003 + T016 + T050 + T052 |
| SC-010 | 零依赖 + 加性登记 + 零出站 + 零 env | T008 / T009 / T010 + T052（门禁断言） |

---

## Phase 1: Setup（共享基础设施）

**Purpose**: 基线复核与对照侧确认（零代码改动）

- [X] T001 复跑全量回归确认 Green Baseline：`.venv/bin/python -m pytest tests/ -q` ⇒ 记录 passed/skipped 数（期望 **3364 passed, 9 skipped** · 2026-12-12 基线）；结果回填本文件「基线」节（若数字变化 ⇒ 先查原因再实施）
- [X] T002 [P] 确认差分对照侧：`.venv/bin/python -c "from importlib.metadata import version; print(version('langgraph'))"` ⇒ 期望 `1.2.11`；同查 httpx / requests 在案（X-01「装库环境判定面 SAME」前提）；缺席 ⇒ 差分自动 skip（不阻塞其余任务）

---

## Phase 2: Foundational（阻塞性前置 · 所有故事共享 · TDD 先红后绿）

**Purpose**: 冻结面守卫先行 + L1 契约层（+7 符号 · 门禁全链条）+ 入口/字段/搬运机制
（`add_node` 六关键字 + `_NodeRecord`/`NodeSpec` 加性字段 + `_build_spec` 搬运 +
`run_graph(node_cache=)` 贯穿）。**⚠️ CRITICAL**: 本阶段完成前，任何用户故事不得开工。

- [X] T003 [P] 冻结面负向守卫（**恒绿 · 先行** · FR-011 / I-20 / data-model §4 F-1…F-12 逐项）于 `tests/runtime/test_b29f1_freeze_guards.py`（G2 纪律：涉 `freegraph.runtime`/`graph` 导入的守卫落 runtime 侧 · B28F1 T003 迁移先例）：`freegraph.runtime.__all__` 长度 == 32 且集合不变（F-7）· 门面 `freegraph.graph.__all__` == 10（F-8）· `TimeoutPolicy` 三字段形状 + `coerce` 行为抽样（F-6）· `Send.timeout` 字段形状（F-4）· B18F1 payload 键集抽样（F-5 · `build_trace_payload` 键 == **14 键实测逐字**：span_id/task_id/run_id/thread_id/checkpoint_id/node/superstep/triggers/concurrency_group/barrier_groups/input_state/output_state/error/fanout）· `NodeSpec` 前两位置参数 `(subscribes, run)` 顺序（F-9 · T012 加性字段不构成破坏）· B28F1 defer 门行为抽样（F-11）· `SchedulerState.to_checkpoint` 键集抽样（F-12）· B7F1 轮原子性抽样（无策略图失败轮回滚 · F-1）⇒ FR-011 · SC-009
- [X] T004 [P] L1 契约载体：`src/freegraph/contracts/types.py` 追加 6 符号（G30 无需 · 既有文件；docstring 增量注记「2026-12-12 · B29F1」）：`RetryPolicy`（**NamedTuple** · 六字段缺省逐字 `initial_interval=0.5` / `backoff_factor=2.0` / `max_interval=128.0` / `max_attempts=3` / `jitter=True` / `retry_on=default_retry_on` · 上游 `types.py:418-437` 对位）· `default_retry_on`（排除清单 12 类 + `ConnectionError` ⇒ True + httpx/requests 5xx 面 · **X-01 鸭子降级**：try-import 守卫 · 缺库不 `ImportError` · 装库行为与上游一致）· `CachePolicy`（frozen dataclass kw_only slots · `Generic[KeyFuncT]` 对位 · `key_func` 缺省 = `default_cache_key`（T006）· `ttl=None`）· `TracePolicy`（frozen dataclass · `process_inputs=None` / `process_outputs=None` · docstring 三点照抄：只变换自身 run 记录 / **非脱敏** / 原始值非 kwargs）· `omit_payload`（返回 `{}` · docstring 照抄 `types.py:561-569`）· `NodeError`（frozen dataclass · `node: str` / `error: BaseException`）；另加私有警告类 `DeprecatedNodeKwargWarning(DeprecationWarning)`（**不进 `__all__`** · `GraphRunStreamBetaWarning` 先例 · T013 废弃别名用）⇒ FR-001/002/005/009
- [X] T005 [P] L1 异常族：`src/freegraph/contracts/errors.py` 追加 `NodeTimeoutError(FreegraphError)`（六字段 `node`/`timeout`/`run_timeout`/`idle_timeout`/`elapsed`/`kind` + idle/run 双消息模板逐字 · **不继承内置 `TimeoutError`**（怪癖照抄 · 默认可重试性结构性成立）· **不**双继承 `ValueError` · 上游 `errors.py:190-230` 对位 · 「后续可新增子类」纪律 `:33-34`）⇒ FR-004
- [X] T006 [P] L1 新私有模块 `src/freegraph/contracts/_cache_key.py`（G30 署名头）：`default_cache_key(*args, **kwargs)` = `pickle.dumps((_freeze(args), _freeze(kwargs)), protocol=5, fix_imports=False)` + `_freeze`（深度 10 / Mapping 排序键 / Sequence 化元组 / `tobytes` 面 / Hashable 直返）——上游 `_internal/_cache.py:7-31` **逐字照抄** · 不进 `contracts.__all__`（`CachePolicy.key_func` 缺省值引用）⇒ FR-002
- [X] T007 L1 登记：`src/freegraph/contracts/__init__.py` `__all__` +7（RetryPolicy / default_retry_on / CachePolicy / TracePolicy / omit_payload / NodeError / NodeTimeoutError · 「B29F1 增量」bucket 注释 · 依既有 bucket 风格）+ docstring 增量注记 + **`:5` 陈旧计数订正（「恰为 30」⇒ 38 · N-13 · 拆分而不删）**（依赖 T004/T005/T006）⇒ SC-010
- [X] T008 manifest + parser 链：`specs/b2f1-contracts-protocols/contracts/public-api.md` 代码块 +7 符号 +「B29F1 增量」bucket 注释 + 计数「恰好 31」⇒「恰好 38」；`tests/contracts/test_architecture.py` parser bucket elif（`:513-534` 先例）+ `expected_new` 集合（`:553-581`）+ 两处 `== 31` ⇒ `== 38`（`:546-549` · `:1681`）（依赖 T007 · RED-6）⇒ SC-010
- [X] T009 [P] 其余 10 处 pinned-31 backstop 同批翻 38：`tests/contracts/test_protocols.py:633` · `tests/contracts/test_b14f1_contracts.py:145` · `tests/contracts/test_b16f1_increment_contracts.py:74` · `tests/facade/test_facade_gates.py:791` · `tests/runtime/test_conditional_edge_contract.py:428` · `tests/runtime/test_channel_contract.py:362` · `tests/runtime/test_conditional_edge_surface.py:79` · `tests/runtime/test_command_purity.py:292` · `tests/runtime/test_parse_contract.py:448` · `tests/persistence/test_delta_replay.py:143`（依赖 T007 · RED-6）⇒ SC-010
- [X] T010 [P] COMPAT 机读段 +7 符号行（G8/G19 行覆盖门禁同批 · B16F1 `StateUpdate` 行先例）：`COMPAT.md` API 兼容矩阵追加 `RetryPolicy` / `default_retry_on` / `CachePolicy` / `TracePolicy` / `omit_payload` / `NodeError` / `NodeTimeoutError` 行（对应上游符号 + 等价程度 + 差异说明 · 上游锚点带「版本 + 路径:行号」）（依赖 T007）⇒ FR-012 · SC-010
- [X] T011 [P] 契约层红测试（**先红** · TDD）于 `tests/contracts/test_b29f1_contracts.py`（G2 纪律：仅 import `freegraph.contracts`）：`RetryPolicy` 六字段缺省逐字 + NamedTuple 形态 · `default_retry_on` 排除清单 12 类 + `ConnectionError` + 5xx 面（装库环境）+ 缺库降级（monkeypatch sys.modules 模拟）· `CachePolicy` 缺省（`key_func` == `default_cache_key` · `ttl is None`）· `TracePolicy` 缺省 None · `omit_payload` 返回 `{}` · `NodeError` frozen + 两字段 · `NodeTimeoutError` 六字段 + 双消息模板 + `not isinstance(x, TimeoutError)` + `default_retry_on(NodeTimeoutError(...))` is True ⇒ I-4 · FR-001/002/004/005（依赖 T004-T006 · RED-8）
- [X] T012 [P] L2 字段：`src/freegraph/runtime/superstep.py` `NodeSpec`（:182-233）追加 6 带缺省字段（**位置签名 `(subscribes, run)` 逐字不变** · `defer` 先例 `:221-226` 读法 · data-model §1.3）：`retry_policy: tuple[RetryPolicy, ...] | None = None`（归一后序列 · 归一在搬运层）/ `cache_policy: CachePolicy | None = None` / `timeout: TimeoutPolicy | None = None`（结构性在位 · 本版 compile 拒绝非 None）/ `trace_policy: TracePolicy | None = None` / `is_error_handler: bool = False` / `error_handler_node: str | None = None`；**同任务处置 RED-7**：`tests/runtime/test_command_purity.py:333` 字段表扩展（B28F1 先例 · 追加「新增字段 MUST 带缺省」· 原判定文字保留）⇒ R-1
- [X] T013 L3 入口：`src/freegraph/_stategraph.py` —— ① `_NodeRecord`（:131-139）+8 带缺省字段（`input_schema` / `retry_policy` / `cache_policy` / `error_handler` / `error_handler_node` / `timeout` / `trace_policy` / `is_error_handler` · data-model §1.2）；② `StateGraph.__init__`（:1284-1300）加性实例属性 `_node_defaults`（US5 消费 · 本任务仅建容器）；③ `add_node`（:1302-1310）签名扩展六关键字（kw-only · 上游 `state.py:667-682` 形态）+ `timeout` **调用时** `TimeoutPolicy.coerce`（≤0 ⇒ ValueError 文案逐字 "{field} must be greater than 0" · 上游 `state.py:776` 时机）+ 废弃别名 `retry=` / `input=`（`warnings.warn(DeprecatedNodeKwargWarning)` + 映射 · 仅当正关键字 None · 上游 `state.py:762-775`）+ **未知关键字显式 `TypeError`**（S-01 STRICTER）+ ④ `error_handler=fn` ⇒ 同步创建隐藏 `_NodeRecord` `__error_handler__{name}`（`is_error_handler=True` · `input_schema` = resolved · 上游 `state.py:866-880` · 冲突 `ValueError` 文案逐字 "Auto-generated error handler node `{name}` already exists."）+ 主记录 `error_handler_node` 解析；⑤ **RED-5 第一次**：`pytest tests/facade/test_api_snapshot.py --update-api-snapshot` 再生 + 自检核对（⚠️ 本文件热链起点：T013→T014→T027→T032→T035/T036→T043 串行）⇒ FR-003/004/007/009 · I-9/I-16
- [X] T014 L3 搬运：`src/freegraph/_stategraph.py` —— ① `_build_spec()`（:1573-1635）`NodeSpec(...)` 构造（:1594-1602）搬运策略字段（`retry_policy` **归一 tuple**（单策略 ⇒ 1-元组 · 上游 `_read.py:190-193`）/ `cache_policy` / `timeout` / `trace_policy` / `is_error_handler` / `error_handler_node`）+ 隐藏 handler 记录 ⇒ 隐藏 `NodeSpec` 注册 + `_node_defaults` 应用骨架（容器为空 ⇒ 无策略图**逐字不变** · US5 填矩阵）；② `_wrap_node_action`（:649-715）扩展槽位：mapper 折入点（effective schema · US7 消费）+ `NodeError` 注解注入点（运行期读 contextvar · US2 消费）——本任务仅建**机制槽**（无策略 ⇒ 行为逐字不变）（⚠️ 热链：依赖 T012/T013）⇒ R-1 · FR-006（槽位）
- [X] T015 [P] L2 贯穿：`src/freegraph/runtime/superstep.py` `run_graph`（:2676）/ `_run_single_step`（:1904）/ `_run_round`（:1496）/ `_stream_tick` 链追加 `node_cache` kw 参数（缺省 `None` · 三入口一致 · B28F1 R-5 先例 · `_run_round` 透传至 `_bind`）——本任务仅参数贯穿（消费在 US4）（⚠️ 热链：与 T012 同文件串行）⇒ R-4 地基
- [X] T016 验证转绿：T011 红测试全绿 + T003 恒绿 + 定向回归零回退（`.venv/bin/python -m pytest tests/contracts tests/runtime tests/facade -q` · 对照基线；RED-6/RED-7 处置核对）⇒ SC-009 · SC-010

**Checkpoint**: 契约载体 + 入口 + 字段 + 搬运机制就绪 —— 用户故事（能力语义）可开工。

---

## Phase 3: User Story 1 - 节点失败自动重试（Priority: P1）🎯 MVP

**Goal**: `retry_policy` 端到端兑现——尝试计数含首次 · 退避公式 + jitter 怪癖照抄 ·
`retry_on` 三形态 · 多策略首中即停 · 不可重试立即透传 · 中断直通 ·
`node_attempt` 可观测性（L-3 销账）。

**Independent Test**: 与上游同款重试图双跑对比——尝试次数 / 最终状态 / 事件序列逐项
一致（quickstart §1 冒烟脚本可独立复现 · 差分 D-01…D-06 · D-26）。

### Tests for User Story 1（⚠️ 先红后绿）

- [X] T017 [P] [US1] 红测试于 `tests/runtime/test_b29f1_retry.py`（seam 注入 · 不真等）：① 前 2 败 `ConnectionError` 后成 ⇒ 执行计数 == 3 + 最终成功（I-1）② 持续失败 ⇒ 原异常对象透传（`is` 同一性 · 不包装）+ 计数 == `max_attempts`（I-2）③ 排除清单异常（`ValueError`）⇒ 首败透传零重试（I-3）④ `retry_on` 三形态判定矩阵 + 非法形态 `TypeError` 文案逐字（I-4）⑤ 多策略首中即停 + 单策略归一（I-5）⑥ `max_attempts=1`/`≤0` ⇒ 无重试（E 边界）⑦ `node_attempt` 逐尝试推进（节点内读到 n）+ `node_first_attempt_time` 跨重试恒定 float + **无策略亦填**（I-19）⑧ 节点内 `GraphInterrupt` ⇒ 直通零重试（I-8 重试侧）⇒ FR-001 · SC-001（依赖 T004 · RED-8）

### Implementation for User Story 1

- [X] T018 [US1] L2 新私有模块 `src/freegraph/runtime/_retry.py`（G30 署名头 · 不进 `__all__`）：`run_with_retry(fn, policies, *, name, on_attempt)` 引擎（`attempts` 只计失败 · 先 `+=1` 再判 `attempts >= max_attempts` · 退避 `min(max_interval, initial × factor^(attempts-1))` · **jitter 加性 `_uniform(0, 1)` 怪癖照抄** · 多策略按序首中即停 · 无策略/无命中立即透传不包装 · `GraphInterrupt` 直通 re-raise）+ `should_retry_on(policy, exc)`（三形态 + 非法 `TypeError` 文案逐字 · 上游 `_retry.py:841-856`）+ 模块级 seam `_sleep = time.sleep` / `_uniform = random.uniform`（调用时解析 · monkeypatch 可注入 · 生产零变化）+ 安全网文案 helper `sync_timeout_unsupported(name)`（上游 `_internal/_timeout.py:7-27` 逐字 · US3/US8 消费 · 本任务建）（依赖 T004）⇒ FR-001 · R-2
- [X] T019 [US1] L2 接线：`src/freegraph/runtime/superstep.py` `_bind._inner`（:1621-1690）——重试循环包裹 `fn_plain()`/`fn_raw()` 调用（span 生命周期在外层不变 ⇒ span 覆盖整个重试序列）+ `on_attempt` 钩子重绑 `ExecutionInfo`（`dataclasses.replace` · `bind_execution_info` token 纪律 · `node_attempt=attempts+1` · `node_first_attempt_time` = 循环起始 `time.time()` 恒定 · 上游 `_retry.py:585-612` 同款）；**「清除失败尝试 writes」= 自然满足**（结果纯函数返回 · ③′/⑤ 门控 · 登记注记）；⚠️ 热链：与 T012/T015 同文件串行（依赖 T018）⇒ FR-001 · I-1…I-5 · I-19
- [X] T020 [US1] RED 处置（拆分而不删）：① `tests/facade/test_runtime_fields.py:113-138` 断言翻转（`node_first_attempt_time is None` ⇒ float 断言 · L-3 登记文字保留为历史注记 · RED-1）；② `src/freegraph/contracts/runtime.py:71-74,99-103` docstring L-3 销账增量注记（N-8）；③ `tests/differential/test_invoke_runtime_parity.py:25` D-148 分叉注记翻转（N-11 · RED-4）⇒ FR-001 · SC-001
- [X] T021 [P] [US1] 差分场景 D-01…D-06 + D-26 于 `tests/differential/test_b29f1_node_policy_parity.py`（B28F1 骨架：模块级 `pytest.importorskip` · `_CONFIG = {"max_concurrency": 1}` · 镜像构建 · `_assert_parity` 助手；**双侧确定性 = 进程级 `monkeypatch` `time.sleep`（捕获间隔序列）+ `random.uniform`（定值消 jitter 随机面）**——上游 `_retry.py:671-674` 均模块属性调用可 patch）：D-01 成功路径 · D-02 耗尽透传 · D-03 退避序列 · D-04 不可重试 · D-05 retry_on 三形态 · D-06 多策略 · D-26 node_attempt 逐尝试值（1-indexed）⇒ SC-001（依赖 T019 · ⚠️ 差分文件追加链起点 T021→T025→T028→T033→T038→T041→T044→T047）

**Checkpoint**: US1 独立可验收（MVP 切片）——quickstart §1 冒烟通过 · D-01…D-06/D-26 判词 SAME。

---

## Phase 4: User Story 2 - 重试耗尽后错误钩子（固定组合顺序）（Priority: P1）

**Goal**: `error_handler` 端到端兑现——隐藏节点注册 · ③″ 独立 handler 任务 ·
`NodeError` 注入 · `Command` 补偿路由 · 不自路由 · handler 自身重试 · 失败冒泡 ·
中断结构性旁路。

**Independent Test**: 组合顺序双跑对比（顺序 / 次数 / 最终状态与上游一致 ·
quickstart §2 冒烟可独立复现 · 差分 D-07…D-10）。

### Tests for User Story 2（⚠️ 先红后绿）

- [X] T022 [P] [US2] 红测试于 `tests/runtime/test_b29f1_error_handler.py`：① 耗尽后 handler 才运行（事件序 [尝试×N, handler] 逐字 · 文档 `:17`）+ `NodeError(node=, error=)` 上下文（I-6）② 无 retry_policy ⇒ handler 立即（文档 `:347`）③ handler 失败 ⇒ 该异常成为轮错误（原异常留 PregelTask.error · I-7）④ handler 节点失败不自路由（I-7）⑤ handler 自身经过重试（缺省 retry 继承 · I-7）⑥ handler 返回 `Command(update, goto)` ⇒ 补偿写入 + 路由（B9F1 复用）⑦ 中断旁路：`interrupt()` ⇒ 零 handler 零重试（I-8）⑧ 隐藏节点名冲突 `ValueError` 文案逐字（`state.py:868-871`）⑨ handler 任务进 PregelTask 快照（独立 task_id/name · 上游同构）⇒ FR-003 · SC-002（依赖 T013 · RED-8）

### Implementation for User Story 2

- [X] T023 [US2] L2 contextvar：`src/freegraph/runtime/_execution_info.py` 加性追加 `NodeError` 绑定面（`_NODE_ERROR` contextvar + `bind_node_error` / `get_node_error` · `_EXECUTION_INFO` 先例 `:41-58` 同款 token 纪律）⇒ FR-003 · R-3
- [X] T024 [US2] L2 相位 ③″：`src/freegraph/runtime/superstep.py` `_run_round` —— 相位 ③ 返回后、PregelTask 快照（:1719-1741）前插入 handler 批：`RouteToHandler` 判据（`outcome.error` 非 None ∧ 非中断 ∧ `error_handler_node` 非 None · 契约 §3）⇒ handler 任务构造（**input = 失败任务 node_input** · 上游 `_algo.py:1201` 同款 · task_id 顺延 · task_key = handler 节点名 · `task_timeouts` 平行数组同步顺延占位）⇒ 第二批 `run_tasks_concurrently`（handler 自身经重试引擎 · 生效策略 = handler NodeSpec）⇒ 成功：`handled: set[TaskId]` 标记（`_first_error` :1842-1848 排除 · ⑥ 不重抛 · PregelTask.error 保留原异常）+ handler writes/gotos 入正常提交路径；失败：轮错误 = handler 异常（替换）；`NodeError` 绑定围绕 handler 调用（T023）+ `_wrap_node_action` NodeError 注解注入落位（T014 槽）；⚠️ 热链：依赖 T019（同文件串行）⇒ FR-003 · I-6…I-8
- [X] T025 [P] [US2] 差分场景 D-07…D-10 追加于 `tests/differential/test_b29f1_node_policy_parity.py`：D-07 组合顺序（事件序逐字 · NodeError 上下文）· D-08 handler 不自捕 + 失败冒泡 · D-09 handler 自身重试 · D-10 中断绕过（零重试零 handler · 图暂停）⇒ SC-002（依赖 T024 · 差分文件追加链）

**Checkpoint**: US2 独立可验收——quickstart §2 冒烟通过 · D-07…D-10 判词 SAME。

---

## Phase 5: User Story 3 - 节点超时（三形态归一 + 拒绝语义 + 家族载体）（Priority: P1）

**Goal**: 超时四件套（候选 ④ 裁决 A）——coerce 时机（调用时）· compile 拒绝（文案
逐字）· `NodeTimeoutError` 家族载体（不抛 · 强制 = B30F1）· 超时×重试组合语义登记。

**Independent Test**: 三形态入参归一 + 拒绝文案 + 家族断言双跑对比（quickstart §4①②③
可独立复现 · 差分 D-11/D-12）。

### Tests for User Story 3（⚠️ 先红后绿）

- [X] T026 [P] [US3] 红测试于 `tests/runtime/test_b29f1_timeout.py`：① `add_node(timeout=0/-1/0.0)` ⇒ 当场 `ValueError` 文案逐字（I-9 · 时机断言）② `set_node_defaults(timeout=-1)` 同（`state.py:334` 时机）③ sync 节点 + timeout（float/timedelta/TimeoutPolicy 三形态）⇒ compile `ValueError` 文案逐字（⚠️ 实施轮修订：原「compile **与** validate 双入口」经 2026-12-12 上游探针订正 —— validate() **不拒绝**（NO RAISE）⇒ freegraph 同款 · 拆分而不删） "Node timeouts are only supported for async nodes because sync Python execution cannot be safely cancelled in-process. Node {name!r} is sync."（I-9）④ `NodeTimeoutError` 载体：六字段 + idle/run 双消息模板 + `not isinstance(TimeoutError)` + `default_retry_on` 判 True（I-9 家族）⑤ `refresh_on` 非法 ⇒ `ValueError`（coerce 已冻结回归）⇒ FR-004 · SC-003（依赖 T005/T013 · RED-8）

### Implementation for User Story 3

- [X] T027 [US3] L3 校验：`src/freegraph/_stategraph.py` **compile() 门区（`_build_spec()` 之前）** 新增 `_validate_timeouts`（⚠️ 实施轮修订：原「`_build_spec` 校验链首位」经 2026-12-12 探针订正 —— 上游 builder 级 `validate()` 不拒绝（NO RAISE）⇒ 只挂 compile() · validate() 不接 · 拆分而不删）（任一节点 `timeout` 非 None ⇒ `ValueError` 文案逐字 · 上游 `main.py:933-936` + `_utils.py:135-137` 对位 · **上游同序**：`Pregel.validate()` 第一语句 = timeout 检查先于 `validate_graph` ⇒ 多问题并存图错误优先级同款 · 本版无 native async ⇒ 拒绝面 = 全面 · B30F1 接检测注记）——`compile()` 拒绝 · `validate()` 不拒绝（探针订正在案）（⚠️ 热链：`_stategraph.py` 串行 · 依赖 T014）⇒ FR-004 · I-9
- [X] T028 [P] [US3] 差分场景 D-11/D-12 追加于 `tests/differential/test_b29f1_node_policy_parity.py`：D-11 三形态归一 + ≤0 文案 · D-12 sync+timeout compile 拒绝文案逐字（上游双跑 SAME）⇒ SC-003（依赖 T027 · 差分文件追加链）

**Checkpoint**: US3 独立可验收——quickstart §4①②③ 通过 · D-11/D-12 判词 SAME。

---

## Phase 6: User Story 4 - 节点缓存（同输入命中 · 三态）（Priority: P1）

**Goal**: `cache_policy` 端到端兑现——缺省进程内后端（`InMemoryCache` 可观测面照抄 ·
每编译图实例）· 命中零执行重放 · miss 执行写入 · ttl 过期重执行 · 键派生 ·
handler 边界（永不缓存）。

**Independent Test**: 命中/未命中/ttl 三态双跑对比（执行计数 · quickstart §3 可独立
复现 · 差分 D-14…D-16 · 上游侧显式注入 `InMemoryCache` 基准）。

### Tests for User Story 4（⚠️ 先红后绿）

- [X] T029 [P] [US4] 红测试于 `tests/runtime/test_b29f1_cache.py`：① 同输入两次 invoke ⇒ 第二次节点体零执行 + writes 重放 + 最终状态一致（I-11）② 异输入 ⇒ 执行 + 写入（I-11）③ `ttl` 过期（seam 时钟或短 ttl 实等）⇒ 重执行（I-11）④ 键派生：同输入同键 / 异输入异键 / 键序面怪癖逐字（positional dict 序敏感 · kwargs 序无关 · 2026-12-12 实测与上游逐字节一致）/ 自定义 `key_func` / 跨节点不串键（I-12）⑤ handler 节点缺省 cache 不适用（每次执行 · I-13）⑥ 生命周期 = 每编译图（两次 compile 不串扰）⑦ 失败/中断 ⇒ 不写缓存 ⑧ 无策略图零变化（守卫）⇒ FR-002 · SC-004（依赖 T004/T006 · RED-8 · 红态 = T030 实现未动）

### Implementation for User Story 4

- [X] T030 [US4] L2 新私有模块 `src/freegraph/runtime/_node_cache.py`（G30 署名头 · 不进 `__all__`）：`_InProcessNodeCache`（`threading.RLock` / `get` 惰性过期**即删** / `set((ns,key) → (writes, ttl))` ttl⇒expiry=now+ttl · None⇒永不过期 / `clear(namespaces)`——上游 `cache/memory/__init__.py` 可观测面**逐条照抄** · 值 = `_TaskOutcome.writes` 形状**引用存储无 serde**（登记 KR-5 · 序列化面归 B7F2））+ blake2b-128 摘要（`digest_size=16` ⇒ 32 位 hex · B1F1 先例）+ 命名空间 `("__freegraph_cache_writes__", 节点名)`（上游 `_algo.py:671-680` 映射 · 登记）⇒ FR-002 · R-4
- [X] T031 [US4] L2 接线：`src/freegraph/runtime/superstep.py` `_inner` —— 重试循环**之前**查后端（`cache_policy` 生效 ∧ 后端在位 ∧ `Hit` ⇒ `outcome.writes` = 缓存条目 · 节点体零执行零重试 · 上游 `match_cached_writes` 先于首尝试同款）；miss ⇒ 执行且**成功时**写后端（`Store` · 失败/中断不写 · 上游 `put_writes`⇒`cache.set` 同款）；命中前提「无既有 writes」= 结构性满足（登记）；⚠️ 热链：依赖 T015/T019（同文件串行）⇒ FR-002 · I-11…I-13
- [X] T032 [US4] L3 持有：`src/freegraph/_stategraph.py` `CompiledGraph.__init__`（:718-759）追加第 13 私有键 `_node_cache`（构造时建 `_InProcessNodeCache()` · 每编译图实例 · **与 `self.cache`（compile(cache=) 槽）零交叉**——B7F2 接管注记 X-02）+ `invoke`/stream 链 `run_graph(node_cache=self._node_cache)` 贯穿；**RED-3 处置**：`tests/runtime/test_conditional_edge_contract.py:435` 持面 12→13 增量注记（N-12 · 拆分而不删 · **测试级快照加性更新** · 发起者 2026-12-12 拍板选项 A · 非 E-6 破冻结面 · B28F1 RED-7 先例）；⚠️ 热链：`_stategraph.py` 串行 · 依赖 T015/T030 ⇒ FR-002 · SC-004
- [X] T033 [P] [US4] 差分场景 D-14…D-16 追加于 `tests/differential/test_b29f1_node_policy_parity.py`（**上游侧显式注入 `InMemoryCache`** 基准 · `compile(cache=...)` 对位）：D-14 三态执行计数 · D-15 键派生 · D-16 缓存×handler 边界 ⇒ SC-004（依赖 T032 · 差分文件追加链）

**Checkpoint**: US4 独立可验收——quickstart §3 通过 · D-14…D-16 判词 SAME。

---

## Phase 7: User Story 5 - `set_node_defaults` / `add_sequence` 真实实现（桩退役）（Priority: P1）

**Goal**: 两桩退役 + 六关键字全链验收——compile 时应用 · per-node 恒优先 · 适用矩阵
四行（含 handler 边界理由文案）· 共享缺省 handler 节点 · 顺序组合 + 名字推断 +
失败文案逐字。

**Independent Test**: 签名快照 + 桩退役断言（`NotImplementedError` 计数 == 0）+
优先级/矩阵逐条双跑（quickstart §5 可独立复现 · 差分 D-17…D-21）。

### Tests for User Story 5（⚠️ 先红后绿）

- [X] T034 [P] [US5] 红测试于 `tests/facade/test_b29f1_builder.py`（＋后移承接：T029⑤「handler 节点缺省 cache 不适用」判据 · 实施轮修订登记）：① per-node 恒优先 + compile 时应用 + 顺序无关（先 defaults 后 add_node 同效 · 文档 `:470`）（I-14）② 适用矩阵四行逐字（retry/timeout ⇒ 全部节点含 handler · cache/error_handler ⇒ 仅普通节点 · 理由文案）（I-14 · 文档 `:553-558`）③ 缺省 handler 共享节点 `__default_error_handler__` 创建一次 + 冲突文案逐字（`state.py:1293-1296`）④ `add_sequence` 顺序组合 + 顺序边 + 链式 + 名字推断（`__name__`→类名→`TypeError "Unsupported node type: …"`）（I-15）⑤ 空序列 / 序列内重名 / 与既有重名 ⇒ `ValueError` 文案逐字（I-15）⑥ 六关键字上游形状调用零 `TypeError`（I-16）⑦ 桩退役：两方法 `NotImplementedError` 计数 == 0（I-16/SC-007）⑧ 「not inherited by subgraphs」登记（B27F1 缺席注记）⇒ FR-007/008/009 · SC-005/006/007（依赖 T013 · RED-8 · 红态 = T035/T036 实现未动）

### Implementation for User Story 5

- [X] T035 [US5] L3：`src/freegraph/_stategraph.py` `set_node_defaults` 实装（桩 :1501-1510 退役）——四关键字 kw-only（`retry_policy` / `cache_policy` / `error_handler` / `timeout` 调用时 coerce）→ `_node_defaults` 存储；`_build_spec` defaults 应用实装（T014 骨架填充 · 上游 `state.py:1288-1343` 结构：per-node 恒优先 · 矩阵 · 共享缺省 handler 节点 `__default_error_handler__` 首次使用创建 + 冲突文案逐字 · `node_error_handler_map` 派生）；⚠️ 热链：`_stategraph.py` 串行 · 依赖 T014/T024（矩阵 handler 行）⇒ FR-007 · I-14
- [X] T036 [US5] L3：`src/freegraph/_stategraph.py` `add_sequence` 实装（桩 :1453-1455 退役 · 上游 `state.py:1032-1077` **逐字搬运**：空 ⇒ "Sequence requires at least one node." · `(name, node)` 元组或 `_get_node_name` 推断（`:124-128`）· 重名检查**先于** `add_node`（上游文案优先）⇒ "Node names must be unique: …" 逐字 · 按序 `add_node` + 顺序 `add_edge` · 链式）；⚠️ 热链：同文件串行 ⇒ FR-008 · I-15
- [X] T037 [US5] RED 处置（拆分而不删）：① `tests/facade/test_facade.py:42-44`（`NOT_DELIVERED_PATTERN`）+ `:256-282`（`TestRemainingBuilderMethodsNotWired`）翻转（RED-2 · 原判定文字保留为历史）；② `tests/facade/test_stategraph_validation.py:240-248` 同款；③ **RED-5 第二次**：API 快照再生（`set_node_defaults` 签名行 `:45` 变化）+ 自检核对 ⇒ FR-009 · SC-007
- [X] T038 [P] [US5] 差分场景 D-17…D-21 追加于 `tests/differential/test_b29f1_node_policy_parity.py`：D-17 per-node 优先 + 顺序无关 · D-18 矩阵四行 · D-19 sequence 正常路径 · D-20 sequence 失败文案 · D-21 六关键字零 TypeError **＋后移承接**：D-09（handler 自身重试 · 缺省继承 · 原 T025 判词）＋ D-16（缺省 cache 不适用 handler · 原 T033 判词 ⑤）—— 均依赖 defaults 矩阵 ⇒ 本任务承载（实施轮修订登记 · 拆分而不删）⇒ SC-005/006/007（依赖 T035/T036 · 差分文件追加链）。⚠️ **实施轮修订登记**
（拆分而不删）：① D-18 行 3 原拟「扇出双失败」形态经探针命中**上游 executor
收尾重抛缺陷**（X-06 · Q-18）⇒ 改「单任务轮双图 + 线性图下游停传登记」形态
（双侧 SAME · 发起者 2026-12-13 拍板选项 A）；② **X-05**（上游失败节点
error-writes 入缓存 · Q-17）与 **X-06**（上游收尾重抛 · Q-18）偏离登记落
research 探针台账 + 契约 §3 注记 + 差分文件头 docstring；③ 兄弟任务存续修复
（`routable_task_ids` · Q-19 · 红测试 `test_b29f1_error_handler.py::
TestMultiTaskRoundSiblingSemantics` 3 用例）

**Checkpoint**: US5 独立可验收——quickstart §5 通过 · D-17…D-21 判词 SAME · 桩退役。

---

## Phase 8: User Story 6 - `trace_policy` trace 策略（span 记录变换）（Priority: P2）

**Goal**: `trace_policy` 兑现——processors 只变换该节点自身 payload 的
`input_state`/`output_state` **记录值** · 运行期实值不变 · 键集不变 · 无 policy ⇒
B18F1 字节级一致 · `omit_payload` 随交付 · 非脱敏语义显式登记。

**Independent Test**: span 记录内容断言 + 零回归守卫（quickstart §7 可独立复现 ·
差分 D-23）。

### Tests for User Story 6（⚠️ 先红后绿）

- [X] T039 [P] [US6] 红测试于 `tests/observability/test_b29f1_trace_policy.py`（tracer 捕获 = B19F1 先例 `compile(tracer=...)` + `wants_trace_records`）：① `process_inputs`/`process_outputs` 变换仅该节点 payload 二键（I-18）② 节点**实际**输入输出不变（运行期断言）③ 键集不变 + 其它任务/根记录不变 ④ **无 policy ⇒ payload 字节级一致**（B18F1 守卫 · KEEP 级）⑤ `omit_payload` ⇒ `input_state == {}`（span 与时序保留）⑥ fan-out 节点次序 = 先 `_project_arg` 后 processors（I-EXPORT-6 不变量优先 · E 登记）⑦ docstring「非脱敏」措辞核对（上游 `types.py:533-547` 逐字）⇒ FR-005 · SC-008（依赖 T004 · RED-8）

### Implementation for User Story 6

- [X] T040 [US6] L2 接线：`src/freegraph/runtime/superstep.py` `_inner` payload 构造点（:1672-1675）后处理——`node.trace_policy` 非 None ⇒ `process_inputs`/`process_outputs` 分别作用于 `payload["input_state"]`/`payload["output_state"]`（None ⇒ 原值；**只换值不增删键**）；⚠️ 热链：`_inner` 串行 · 依赖 T031 ⇒ FR-005 · I-18。⚠️ **实施轮增补**
（2026-12-13 · 拆分而不删）：上游 ``_trace_payload``（``_runnable.py:70-85``）
异常安全语义经探针发现 ⇒ freegraph 同款模块级 helper（processor 抛错 ⇒
记录原值 + ``logger.exception`` · 零冒泡）· 红测试 =
``test_b29f1_trace_policy.py::TestProcessorExceptionFallback``
- [X] T041 [P] [US6] 差分场景 D-23 追加于 `tests/differential/test_b29f1_node_policy_parity.py`：span 记录变换对位（仅自身记录 · 实际值不变 · 非脱敏语义一致）⇒ SC-008（依赖 T040 · 差分文件追加链）

**Checkpoint**: US6 独立可验收——quickstart §7 通过 · D-23 判词 SAME · 无 policy 零回归。

---

## Phase 9: User Story 7 - `input_schema` 每节点输入通道收窄（Priority: P2）

**Goal**: 收窄兑现——`subscribes` 既有管道启用（通用判据 · 无特判）+ mapper
（effective schema · pydantic/dataclass ⇒ 模型实例）+ **B4F1 FR-104 图级缺口承接**
（登记 + 探针）。

**Independent Test**: 收窄行为双跑对比 + B4F1 判据复用断言（quickstart §6 可独立
复现 · 差分 D-22）。

### Tests for User Story 7（⚠️ 先红后绿）

- [X] T042 [P] [US7] 红测试于 `tests/runtime/test_b29f1_input_schema.py`：① 子集 schema ⇒ 节点只收到收窄键集（∩ 有值通道）（I-17）② dataclass/pydantic schema ⇒ 节点入参 = **模型实例**（`schema(**input)` 同款）③ TypedDict schema ⇒ dict 原样 ④ 无特判断言：走查 `parse_state_schema` 通用判据消费（「是类 + 有 `__annotations__`」· `__root__` 不实现 = Q6 原样）⑤ 非法 schema ⇒ B4F1 原因码 fail-fast（`InvalidSchemaError`）⑥ 图级 pydantic/dataclass state_schema 承接探针（节点入参形态变化 · Q-16 复核清单化）⇒ FR-006 · SC-008（依赖 T014 · RED-8）

### Implementation for User Story 7

- [X] T043 [US7] L3：`src/freegraph/_stategraph.py` —— ① `_build_spec` `subscribes` 收窄实装（`input_schema` 非 None ⇒ `parse_state_schema(X).keys` · 否则全键逐字不变）；② `_wrap_node_action` mapper 折入实装（effective schema = `node.input_schema or state_schema` · 上游 `state.py:1516` 结构 · `_is_coercible_schema` 鸭子检测复用 `_context.py:104-116` · 真 ⇒ `schema(**state)` 折入 · TypedDict/其余 ⇒ None）；③ N-10 注记：`specs/b4f1-schema-reducer-parse/` 契约文档 FR-104 承接增量注记（拆分而不删 · 承接方 = B29F1）；⚠️ 热链：`_stategraph.py` 串行 · 依赖 T014 ⇒ FR-006 · I-17
- [X] T044 [P] [US7] 差分场景 D-22 追加于 `tests/differential/test_b29f1_node_policy_parity.py`：收窄键集 + mapper 形态（dict vs 模型实例）对位 + 图级承接探针判词登记 ⇒ SC-008（依赖 T043 · 差分文件追加链）

**Checkpoint**: US7 独立可验收——quickstart §6 通过 · D-22 判词 SAME · B4F1 缺口销账注记落盘。

---

## Phase 10: User Story 8 - GAP-1：`Send.timeout` fan-out 解析与执行（Priority: P2）

**Goal**: GAP-1 收口——`task_timeouts` 平行数组承载 · 生效解析（Send > 节点 ·
省略 ⇒ 节点）· fan-out 任务运行期安全网 `ValueError`（文案逐字 · 先于重试）·
导出描述符五键 + `timeout` 键恒在零变化。

**Independent Test**: Send 超时解析 / 拒绝 / 优先级断言双跑对比（差分 D-13/D-24 ·
描述符形状守卫）。

### Tests for User Story 8（⚠️ 先红后绿）

- [X] T045 [P] [US8] 红测试于 `tests/runtime/test_b29f1_send_timeout.py`：① `Send(timeout=...)` 落 sync 目标 ⇒ 运行期安全网 `ValueError` 文案逐字（I-10 · 上游 `_retry.py:580-583` 同款）② `Send.timeout` 省略 + 节点无 timeout ⇒ 正常执行（不拒绝）③ 生效解析 = Send > 节点（结构断言：节点 timeout 恒 None 因 compile 拒绝 ⇒ 解析面登记 B30F1 完整观察）④ 描述符五键 + `timeout` 键恒在（F-4 零变化 · `_describe_fanout` 回归）⑤ 安全网**先于重试循环**（配 retry_policy 亦立即拒）⑥ 导出编解码往返（`encode_fanout`/`decode_fanout` timeout 投影回归）⇒ FR-004 · SC-003 · SC-008（RED-8 · 红态 = T046 实现未动 · 无新增前置（Send.timeout 载体已冻结交付））

### Implementation for User Story 8

- [X] T046 [US8] L2：`src/freegraph/runtime/superstep.py` —— ① 相位 ②′ fan-out 收集处（:1542-1551）`fanout_pending` 的 timeout 进 **`task_timeouts` 平行数组**（records 五元组不扩 · `trace_meta` 先例）；② `_inner` 安全网：生效 `EffectiveTimeout(task)`（= task.timeout if not None else node.timeout · 契约 §3）非 None ⇒ `sync_timeout_unsupported` 文案 `ValueError`（**先于重试循环** · 上游 `_retry.py:580-583` 代码序同款）；③ handler 任务（③″）的 `task_timeouts` 顺延同步（T024 占位落实）；⚠️ 热链：`_inner` 串行 · 依赖 T019/T040 ⇒ FR-004 · I-10
- [X] T047 [P] [US8] 差分场景 D-13/D-24 追加于 `tests/differential/test_b29f1_node_policy_parity.py` + **GAP-1 注记销账**（N-9 · 拆分而不删）：`src/freegraph/runtime/_fanout.py:18-21,59`（「timeout 只携带、不执行……执行归 B29F1」⇒ 已兑现注记）+ `src/freegraph/contracts/types.py:91,142,152-153`（TimeoutPolicy/Send「超时执行归 B29F1」⇒ 同）⇒ SC-003 · SC-008（依赖 T046 · 差分文件追加链）

**Checkpoint**: US8 独立可验收——D-13/D-24 判词 SAME · GAP-1 注记销账 · 描述符零变化。

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: 边缘登记 + 销账注记 + 验收 + 全量回归（跨故事）

- [X] T048 [P] 边缘语义登记测试（FR-010 · R-11 清单 E-a…E-k）于 `tests/runtime/test_b29f1_edge.py`：① E-b resume-safe failures 探针（handler 与 checkpoint 交互 · 失败溯源落点 = PregelTask.error 快照）② E-c 节点体自抛 `asyncio.CancelledError` 登记（sync 现状随普通异常 · B30F1 对位注记）③ E-g 重试/handler 不消耗 recursion_limit step ④ E-h `max_concurrency` 槽位语义（重试序列占任务槽 · 上游同构）⑤ E-i streaming 三入口一致（`_stream_tick` 路径策略生效）⑥ E-j handler 失败可观察细节（轮错误 = handler 异常 · 原异常快照可见）⑦ E-k **KR-6 导出面探针**（隐藏 handler 节点 get_graph/mermaid 显示与否 · 上游探针对位 · 初查上游不过滤 `main.py:845-870`）⑧ D-25 边缘矩阵抽样（策略 × streaming/并发/resume/time-travel）⇒ FR-010 · SC-008
- [X] T049 [P] COMPAT 销账注记全批（R-12 N-1…N-7 · **拆分而不删**）：`COMPAT.md` `:61`（B29F1 行交付销账）/ `:103`（步 18 销账）/ `:35`（B6F1 行余量注记 · 候选 ① 口径）/ `:185`（StateGraph 行六关键字 + 两桩缺口销账）/ `:188-189`（Send / TimeoutPolicy 行 GAP-1 销账 + 计时强制归 B30F1 注记）/ `:145-147`（依赖边）/ `:250`（功能域 A 行）/ `:280`（Y-03 注）+ 机读段状态同步（T010 已加 7 行 ⇒ 本任务核对销账措辞）⇒ FR-012 · SC-009
- [X] T050 `harness/verification/B29F1/acceptance.py`（A1…A7 · B28F1 `GATES` 结构照抄：`(gid, title, pytest-selectors)` 表 + `_run_pytest` subprocess + `--fast` + exit codes）：A1 重试 · A2 组合顺序 · A3 超时+GAP-1 · A4 缓存 · A5 桩退役 · A6 trace/input_schema · A7 冻结面+回归+门禁 ⇒ FR-012 · SC-009
- [X] T051 `harness/verification/B29F1/manual-verification.md` 五段式（§1 环境 / §2 步骤（含 fake 轮 + **§2.5 真实模型轮「不适用」显式登记**——节点策略无模型依赖 · B28F1 先例 · MUST NOT 静默择一）/ §3 实际输出转录 / §4 结论（A1…A7 判词 + 既有断言处置登记 RED-1…RED-8 + F-10 选项 A 裁决记录）/ §5 遗留问题（KR-6 探针结果 · E-b/E-c 登记 · X-04 归属 · B30F1 承接面））+ fake 轮转录（门禁 5）⇒ FR-012
- [X] T052 终验：① 全量回归零回退（`.venv/bin/python -m pytest tests/ -q` ≥ **3364 passed, 9 skipped** 基线）；② 三项门禁（`runtime.__all__` == 32 · 门面 == 10 · `dependencies == []` + `THIRD_PARTY_NOTICES` diff == 0 + G28 绿 + 零 env）；③ `acceptance.py` A1…A7 全 PASS；④ quickstart §1…§8 逐条通过；⑤ 差分 D-01…D-26 判词登记核对（26/26 覆盖）；⑥ 行数预算实测回填本文件 ⇒ SC-009 · SC-010

**Checkpoint**: 完成判据八项（plan.md「完成判据」节）逐条可勾。

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 无依赖 · 立即可跑
- **Foundational (Phase 2)**: 依赖 Setup · **阻塞全部故事**（契约载体 + 字段 + 入口 + 搬运机制）
- **User Stories (Phase 3–10)**: 依赖 Foundational；故事间依赖见下
- **Polish (Phase 11)**: 依赖全部故事完成

### User Story Dependencies

- **US1 重试 (P1)**: Foundational 后开工 · 无故事间依赖（**MVP**）
- **US2 错误钩子 (P1)**: 依赖 US1（③″ handler 任务经重试引擎 · `_inner` 同文件串行）
- **US3 超时 (P1)**: 依赖 Foundational（coerce 时机随 T013）· 与 US2 无文件冲突可并行（`_stategraph.py` 链在 US2 之后）
- **US4 缓存 (P1)**: 依赖 US1（`_inner` 串行）+ T015（node_cache 贯穿）
- **US5 桩退役 (P1)**: 依赖 US2（矩阵 handler 行）+ US3（timeout 缺省行）+ US4（cache 缺省行）⇒ **P1 收尾**
- **US6 trace (P2)**: 依赖 US4（`_inner` 串行尾段）
- **US7 input_schema (P2)**: 依赖 Foundational（T014 槽位）· `_stategraph.py` 链尾 · 与 US6 无文件冲突可并行
- **US8 GAP-1 (P2)**: 依赖 US3（安全网 helper）+ US6（`_inner` 串行尾段）

### 热文件串行链（MUST 遵守 · 同文件修改不并行）

```text
_stategraph.py:  T013 → T014 → T027 → T032 → T035/T036 → T043
superstep.py:    T012 → T015 → T019 → T024 → T031 → T040 → T046
差分文件:        T021 → T025 → T028 → T033 → T038 → T041 → T044 → T047（追加式）
```

### Within Each User Story

- 红测试（TDD）**MUST 先写先红**，实现后转绿
- 引擎/模块（新文件）先于接线（热文件）
- 实现先于差分（差分依赖运行期行为）
- RED 处置任务紧随触发它的实现任务

### Parallel Opportunities

- Phase 2：T003/T004/T005/T006 四文件并行 → T007 → T008/T009/T010/T011 并行 → T012（superstep）∥ T013（stategraph）→ T014 → T015 → T016
- Phase 3–10：红测试文件互不相同者可与其前置实现并行准备
- Phase 11：T048/T049/T050/T051 四文件并行 → T052 终验

---

## Parallel Example: Phase 2 Foundational

```bash
# 四文件并行（互不依赖）：
Task: "T003 冻结面负向守卫 in tests/runtime/test_b29f1_freeze_guards.py"
Task: "T004 契约载体 in src/freegraph/contracts/types.py"
Task: "T005 NodeTimeoutError in src/freegraph/contracts/errors.py"
Task: "T006 缓存键模块 in src/freegraph/contracts/_cache_key.py"

# T007 登记完成后，四任务并行：
Task: "T008 manifest+parser 链"
Task: "T009 十处 backstop"
Task: "T010 COMPAT 机读段 +7 行"
Task: "T011 契约层红测试"
```

## Parallel Example: User Story 1

```bash
# 红测试先行（依赖 T004 契约载体）：
Task: "T017 重试红测试 in tests/runtime/test_b29f1_retry.py"
Task: "T018 重试引擎 in src/freegraph/runtime/_retry.py"   # 与 T017 并行（不同文件）
# 实现（热文件 · 串行）：
Task: "T019 _inner 接线 in src/freegraph/runtime/superstep.py"
```

---

## Implementation Strategy

### MVP First（User Story 1 Only）

1. Complete Phase 1: Setup（基线确认）
2. Complete Phase 2: Foundational（**CRITICAL** —— 契约载体 + 入口 + 字段）
3. Complete Phase 3: User Story 1（重试引擎）
4. **STOP and VALIDATE**: quickstart §1 + 差分 D-01…D-06/D-26 独立验证
5. 继续 US2…US8（P1 优先 · P2 次之）

### Incremental Delivery

1. Foundational → 契约层 38 符号绿 + 门禁全链条绿
2. + US1（重试）→ US2（钩子）→ US3（超时）→ US4（缓存）→ US5（桩退役）= **P1 全交付**（COMPAT 步 18 小目标本体）
3. + US6（trace）→ US7（收窄）→ US8（GAP-1）= **P2 交付**（B29F1 行全条目闭合）
4. + Polish（边缘登记 + 销账 + 验收）= 完成判据八项

### Parallel Team Strategy

单线实施（COMPAT §4「一人一条线」）；若多人：Foundational 后
US3（`_stategraph.py` 校验）与 US4（`_node_cache.py` 新文件）可分头，
但热链顺序 MUST 遵守（上方串行链表）。

---

## Notes

- [P] 任务 = 不同文件 + 无未完成依赖；热文件串行链为**硬约束**
- [Story] 标签仅用户故事阶段；Setup / Foundational / Polish 无标签
- 红测试 MUST 先红（RED-8）；RED-1…RED-7 MUST 按「拆分而不删 + 判据只可更严」处置
- KEEP-1…KEEP-7 MUST 保持绿；**MUST NOT** 写永久红的 CI
- 每条任务行尾追溯标注（⇒ FR / SC / I / D）为宪法 v1.11.0 判据级覆盖载体
- 新文件（`_cache_key.py` / `_retry.py` / `_node_cache.py` / 各测试文件）MUST 带
  G30 署名头（`# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph`）
- 零依赖红线：实现只用标准库（`time` / `random` / `pickle` / `hashlib` / `threading` /
  `dataclasses` / `warnings` / `inspect`）；MUST NOT 引入 tenacity / 任何第三方重试缓存库
- 提交纪律：每任务或逻辑组一提交；Checkpoint 处停下独立验证
-  Avoid: 模糊任务、同文件冲突、破坏故事独立性的跨故事依赖
- **实施轮新发现登记（2026-12-12/13 · 拆分而不删 · 探针台账 Q-17…Q-19）**：
  **X-05** 上游失败节点 error-channel writes 经 `put_writes` 入缓存（同输入
  二次调用命中 ⇒ 节点跳过 ⇒ 结果退化）⇒ freegraph 不复现（I-11 失败不写 ·
  无 `__error__` channel writes 结构面）；**X-06** 上游 executor 收尾无条件
  重抛原始异常（同轮 ≥2 任务 + handled 失败 ⇒ 仍抛 · 单任务快路径正常）⇒
  freegraph 不复现（I-7 冲突 · 疑似上游 bug）；**兄弟任务存续**（发起者
  2026-12-13 拍板选项 A）：handler 可达失败不取消排队兄弟（`run_tasks_
  concurrently(routable_task_ids=…)` · 未处理失败取消语义不变）；X-05/X-06
  的人工核对承载 = `harness/verification/B29F1/manual-verification.md` §5
  （T051）
