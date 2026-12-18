---
description: "Task list for B30F1 · async 全套（异步节点 / 异步调度 / 异步 checkpointer + store / 异步流式 · GAP-3 · GAP-1 计时强制）"
---

# Tasks: B30F1 · async 全套（异步节点 / 调度 / checkpointer + store / 流式 · GAP-3 · GAP-1 计时强制）

**Input**: Design documents from `specs/b30f1-async/`

**Prerequisites**: [plan.md](./plan.md) · [spec.md](./spec.md) · [research.md](./research.md) ·
[data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

**Tests**: **包含**（spec FR-007/FR-041/FR-042 明令 TDD 先红后绿 + 宪法原则 VI「判据级
可追溯」：每条 SC MUST 挂可判定测试）。差分 D-01…D-22 落
`tests/differential/test_b30f1_async_parity.py`（上游缺席 ⇒ skip · `conftest.py:9-13`
函数体内 importorskip 纪律）；探针 PR-1…PR-10 同文件承载。

**Organization**: 按 `spec.md` 的 **7** 个用户故事分组；US1–US3 与 US7 为 P1，US4–US6
为 P2。Setup / Foundational / Polish 为跨切面，不带故事标签。**接线方式 = research
R-1…R-12**：L2 三新私有模块（`_async_concurrency` / `_async_retry` / `_async_loop`）·
同步母版 copy-adapt（X-07）+ 纯函数/选择函数/账本/门控/信封全复用 · Q5=A 确定性
收敛（复用同步同一选择函数）· 上游 `_arun_with_timeout` 对位 · `AsyncGraphRunStream`
（X-06）· `AsyncSqliteSaver` / `AsyncSqliteStore` 独立同名类（Q4=A · `persistence/aio.py`）·
`Runtime` +`heartbeat`（Q1=A · **IC-2 裁决 A**：私有 contextvar 注入通道 · `runtime/_execution_info.py` + `_wrap_node_action` 读取）· 条件边 `_routing.py` additive · 冻结面 F-1…F-14 零改动 ·
**IC-1 裁决 A**：同步 `SqliteSaver` / `SqliteStore` 亦承载 async 十法/六法（协议 runtime_checkable 接缝 · `isinstance` 零破坏）· `AsyncSqliteSaver` / `AsyncSqliteStore` 独立同名子类继承之。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行（**不同文件** / 无未完成依赖）
- **[Story]**: `US1`…`US7` —— 仅**用户故事阶段**的任务带
- 每条任务 MUST 带**精确文件路径**；行尾用 `⇒ FR-xxx · SC-xxx · I-x · D-xx` 标注追溯
- ⚠️ 同一文件的多项修改 MUST 串行（热文件链见「Dependencies」节）：
  `runtime/_async_retry.py`: T019→T025 ·
  `runtime/_async_loop.py`: T020→T026→T041→T048→T053 ·
  `_stategraph.py`: T021→T025→T037→T042→T043→T047 ·
  `persistence` 链: T032（memory）· T033（sqlite.py）· T034（store.py + sqlite_store.py）→ T035（aio.py + __init__）·
  `tests/facade/test_b30f1_async_facade.py`: T017→T031→T040 ·
  差分文件追加链: T022→T027→T038→T044→T049→T054→T056 ·
  `COMPAT.md`: T012→T061

## 路径约定

- L1（修改 + 新符号）：`src/freegraph/contracts/protocols.py` / `run_stream.py` /
  `errors.py` / `runtime.py` / `__init__.py`
- L2（新私有模块 + 修改）：`src/freegraph/runtime/` 下 **`_async_concurrency.py`（新）**
  / **`_async_retry.py`（新）** / **`_async_loop.py`（新）** / `_routing.py`（additive）/
  `_time_travel.py`（additive）/ `_execution_info.py`（additive · `_HEARTBEAT` contextvar）
- L3（修改）：`src/freegraph/_stategraph.py`
- L4（修改 + 新文件）：`src/freegraph/persistence/memory.py` / `sqlite.py` / `store.py` /
  `sqlite_store.py` / `__init__.py` / **`aio.py`（新）**
- 零改动核对：`src/freegraph/runtime/__init__.py`（`__all__` 32 · F-4）·
  `src/freegraph/graph.py`（门面 11 · F-4）· `observability/__init__.py`（8 · F-4）·
  `runtime/_fanout.py`（描述符 F-10）· `harness/demo/target.py`（F-13）·
  层注册表（`runtime/`→L2 · `persistence/`→L4 目录条目自动命中 · 零新条目）
- 测试：`tests/contracts/` · `tests/runtime/` · `tests/persistence/` ·
  `tests/facade/` · `tests/differential/`
- 验收：`harness/verification/B30F1/`
- 文档注记：`COMPAT.md` · `specs/b2f1-contracts-protocols/` · `specs/b7f3-invoke-full-state/` ·
  `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` · `specs/b25f1-final-acceptance/`（拆分而不删）

---

## 基线 / 预登记红点（实施前先读）

**基线**（2026-12-17 实跑 · plan.md Green Baseline）：
`.venv/bin/python -m pytest tests/ -q` ⇒ **3922 passed, 21 skipped**（213.97s ·
21 skip 均为环境门（Phoenix 不可达）/ Windows 分支档）⇒ 实现后 MUST ≥ 该基线且零回退。

| # | 预登记红点 | 处置任务 |
|---|---|---|
| **RED-1** | `tests/facade/test_runtime_fields.py`：`_FORBIDDEN_FIELDS = ("heartbeat", "server_info", "control")`（`:32`）· 类型面 5 字段集合断言（`:189-199`）· 禁止字段实例断言（`:218-240`）· AST 扫描（`:244-257`）—— T009 加 `heartbeat` 第 6 字段后必红（另 `tests/facade/test_runtime_injection.py:53` 5 字段邻注记） | T013（**拆分而不删**：字段集合 5→6 + `_FORBIDDEN_FIELDS` 删 `heartbeat` 留 `server_info`/`control` + AST 扫描同步 + 历史注记保留 · 判据只可更严） |
| **RED-2** | `tests/contracts/test_architecture.py:588,1777`（`len(symbols) == 50` 两处）+ 其余 pinned-50 backstop —— T010 契约层 50→52 后必红 | T011（同批翻 52 · 全仓 `grep` 定位 · B29F1 T008/T009 先例） |
| **RED-3** | `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` + `tests/facade/test_api_snapshot.py` —— 快照仅覆盖门面 11 符号（`Runtime` 不导出 · 协议成员扩展不改渲染签名）⇒ 预期**零变化**（非必红 · 保留核对步骤） | T013 ①（核对零差异：`pytest tests/facade/test_api_snapshot.py -q` · 若出现差异按拆分而不删处置 · **不**盲跑 `--update-api-snapshot`） |
| **RED-4** | `COMPAT.md` 机读段 / `tests/facade/test_facade_gates.py` 守卫（新增 2 符号行 + 矩阵注记） | T012（增行 · 拆分而不删 · 等价程度不得变差）· T061（销账措辞核对） |
| **RED-5** | 各故事阶段新红测试（TDD · 实现未动时 MUST 为红） | 各阶段实现任务转绿 |
| **RED-6** | 既有测试断言涉及 `Checkpointer` / `Store` / `CompiledGraph` 成员枚举（协议成员 +23 后计数/成员断言可能触雷：`tests/contracts/test_architecture.py` 的 `InMemoryCheckpointer` / `make_partial_*` 夹具、`test_protocols.py` 等）：夹具需补新成员名 | T006 实施后跑 `tests/contracts/ -q` 定位并 T014 同批「拆分而不删」处置 |
| **RED-7** | 协议 runtime_checkable 接缝（IC-1 裁决 A）：`Checkpointer` / `Store` 协议加 async 成员后，若同步类不承载 async 方法则 `tests/runtime/test_compiled_graph_increment.py:199-211`、`tests/contracts/test_b15f1_contracts.py:160` 断言 `isinstance(..., Checkpointer)` 红、`compile(checkpointer=SqliteSaver(...))` 抛 TypeError（`_stategraph.py:162`） | T033 / T034（同步类 `SqliteSaver` / `SqliteStore` 亦承载 async 十法/六法 · 从源头消解）· T029 / T030 红测试断言接缝保持 |

| # | 必须保持绿 | 说明 |
|---|---|---|
| **KEEP-1** | `tests/runtime/test_b27f1_freeze_guards.py` / `test_b28f1_freeze_guards.py` / `test_b29f1_freeze_guards.py` | `runtime.__all__` == 32 等既有守卫（新模块全私有 · 零 `__init__` 改动） |
| **KEEP-2** | `tests/contracts/` 既有协议/错误/契约回归（B1F1–B35F1） | 既有 13 法 / 6 法 / 8 方法逐字不变（additive 只增不改） |
| **KEEP-3** | `tests/persistence/`（B14F1/B15F1/B31F1 载荷 + sqlite 锁模型用例） | 同步 saver/store 行为零变化（async 只加方法/新类） |
| **KEEP-4** | `tests/facade/` 同步面（`invoke` / `stream` / `stream_events` / 状态面） | FR-013 同步流式/面零回归（D-22 快照对拍） |
| **KEEP-5** | `tests/differential/` 既有差分（b7f1/b15f1/b16f1/b27f1/b28f1/b29f1/b31f1 等） | 冻结面 + 既有行为零回退 |
| **KEEP-6** | `tests/runtime/test_superstep_concurrency.py` / `test_superstep_errors.py` | B12F1 承重面零改动（同步引擎零改动） |
| **KEEP-7** | `tests/facade/test_facade_gates.py` 兼容矩阵守卫 | COMPAT 行更新只可「等价程度不变差」 |

> **纪律**：RED-1…RED-7 MUST 按「拆分而不删 + 判据只可更严」处置（RED-3 为「核对预期零变化」）；
> KEEP-1…KEEP-7 MUST 保持绿；其余测试 MUST 保持绿；**MUST NOT** 写永久红的 CI。

## 行数预算（实施期实测 · plan.md Scale/Scope）

实现 ~1,800–2,400 行（L1 ~350 / L2 ~900 / L3 ~550 / L4 ~300）· 测试 ~1,500–2,000 行 ·
文档与注记 ~400 行 · 合计 ~3,000–5,000 行 · 6–10 人日（建议值 · 立项核实）。
**MUST NOT 削减判据换行数**。实施完成后回填实测值（T062）。

✅ **2026-12-18 实施轮实测回填**：新增实现模块（`runtime/_async_loop.py` ~1,870 ·
`runtime/_async_retry.py` ~200 · `runtime/_async_concurrency.py` ~140 · `persistence/aio.py` ~80）
与 additive 修改（contracts / `_stategraph.py` / `persistence/*` / `_routing.py` / `_time_travel.py`
/ `_execution_info.py`）≈ **~3,700 行**；新增测试 13 文件 ≈ **~1,400 行**；验收脚本 + 五段式记录
≈ **~300 行**。超建议值原因 = 同步母版 copy-adapt 保留完整注释（X-07）+ 判据级测试密度。


---

## 追溯表（FR → 任务）

| FR | 内容 | 实现任务 | 判定任务 |
|---|---|---|---|
| FR-001 | native-asyncio 执行路径 | T018 / T020 / T021 | T015 / T017 / T022 |
| FR-002 | 与同步语义逐项等价 | T020 | T022（D-01）· T049（D-19） |
| FR-003 | 同步可调用体事件循环内直调 | T018（`_aworker` 单次调用 + awaitable 检查） | T015 / T016 |
| FR-004 | 并发上限 + Q5 确定性 | T018 / T020 | T015（D-02/D-03） |
| FR-005 | async 重试引擎 | T019 / T025 | T016 / T024（D-10） |
| FR-006 | 节点策略 async 全量生效 | T020 / T025 | T016 / T024 |
| FR-007 | 异步工程纪律（零泄漏） | T018 / T020 | T015 / T017 / T023 / T058 |
| FR-008 | `ainvoke` | T021 | T017 / T022（D-01） |
| FR-009 | `astream` | T041 / T042 | T040 / T044（D-08） |
| FR-010 | `astream_events` / `AsyncGraphRunStream` | T007 / T043 | T005 / T040 / T044（D-09） |
| FR-011 | 状态四法 async | T036 / T037 | T031 / T038（D-12） |
| FR-012 | 不扩上游未承接参数 | T006 / T021 / T042 / T043 | T005 / T017 |
| FR-013 | 同步面零回归 | ——（负向守卫） | T004 / T056（D-22） |
| FR-014 | `Checkpointer` 恰十法 | T006 | T005 / T014 |
| FR-015 | `MemorySaver` 十法真实现 | T032 | T029 / T038（D-11） |
| FR-016 | `AsyncSqliteSaver` 十法真实现 | T033 / T035 | T029 / T038（D-11） |
| FR-017 | 状态四法经 async saver（spy） | T037 | T031 / T038（D-12） |
| FR-018 | 超时真计时 | T025 | T024 / T027（D-04/D-05） |
| FR-019 | `Send.timeout` 优先级 + sync 安全网 | T026 | T024 / T027（D-06） |
| FR-020 | 组合顺序（retry → handler） | T020 / T025 | T024 / T027（D-10） |
| FR-021 | `NodeCancelledError` | T008 / T025 | T005 / T024 / T027（D-07） |
| FR-022 | `refresh_on` 映射 + heartbeat | T009 / T025 | T013 / T024 / T027（D-05·PR-10） |
| FR-023 | `Store` +六法 | T006 | T005 / T014 |
| FR-024 | `InMemoryStore` async 全套 | T034 | T030 / T038（D-13） |
| FR-025 | `AsyncSqliteStore` async 全套 | T033 / T035 | T030 / T038（D-13） |
| FR-026 | 独立同名类形态 | T033 / T035 | T005 / T030 |
| FR-027 | async 节点 `runtime.store` / `get_store()` | T020 | T030 / T017 |
| FR-028 | async 子图两形态（W4 镜像） | T047 | T046 / T049（D-14） |
| FR-029 | `Command.PARENT` + 跨层 resume map | T048 | T046 / T049（D-15/D-16） |
| FR-030 | async fan-out + 描述符同构 | T048 | T046 / T049（D-17） |
| FR-031 | defer × async 镜像 | T048 | T049（D-19） |
| FR-032 | 同步鸭子 `Runnable` | T052 | T051 / T054（D-18） |
| FR-033 | 条件边 async callable | T052 / T053 | T051 / T054（D-18） |
| FR-034 | 条件边返回值解析 + fresh 读 | T052 | T051 / T054（D-18） |
| FR-035 | 节点注入面 + `Runtime.heartbeat` | T009 / T020 | T013 / T017 / T022 |
| FR-036 | contextvars 传播 | T018 / T020 | T017 / T022（D-20） |
| FR-037 | span / trace async 关联 | T020 | T022（D-20） |
| FR-038 | 零依赖红线 | T055 / T057 | T055 / T057 |
| FR-039 | 零出站红线 | T057 | T057 |
| FR-040 | 同步面零破坏 / 冻结面 | T004 | T004 / T056 |
| FR-041 | 契约层纪律 / 修订 / 追认 | T006…T013 | T005 / T014 / T060 |
| FR-042 | 差分纪律 | T022 / T027 / T038 / T044 / T049 / T054 / T056 | 同左 |
| FR-043 | 验收与销账 | T059 / T060 / T061 | T063 |
| FR-044 | 异步不越界 | T004 / T055 | T004 / T056 |

## 追溯表（SC → 任务 · 宪法 v1.11.0 判据级覆盖）

| SC | 内容 | 判定任务（MUST 为测试/可执行判据 · 非实现任务） |
|---|---|---|
| SC-001 | sync vs async 双跑 100% SAME + 并发 + 零悬挂 | T015 + T017 + T022（D-01·D-20）+ T049（D-19） |
| SC-002 | `astream` 7 mode 对拍 + `astream_events` v3 + 同步零回归 | T040 + T044（D-08·D-09）+ T056（D-22） |
| SC-003 | 并发上限 / 确定性 / pending 泄漏 == 0 | T015 + T018 + T022（D-02·D-03） |
| SC-004 | 超时六字段 / writes == 0 / 优先级 / 拒绝文案 | T024 + T025 + T027（D-04…D-07·D-10） |
| SC-005 | 协议恰十法 / 双 saver / 状态四法 spy | T005 + T006 + T029 + T032 + T033 + T038（D-11·D-12） |
| SC-006 | Store 成员 / 双 store / `runtime.store` | T030 + T034 + T038（D-13）+ T017 |
| SC-007 | 子图 / 跨层 / fan-out / 描述符 / `task_key` | T046 + T047 + T048 + T049（D-14…D-17） |
| SC-008 | 条件边矩阵 / B8F1 零弱化 / 零 langchain import | T051 + T052 + T054（D-18）+ T055 |
| SC-009 | contextvars / span / trace / 门禁 G24/G25/G27/G28 | T017 + T022（D-20）+ T057 |
| SC-010 | `dependencies == []` / 零 import / 同步零回退 / `target.py` | T004 + T055 + T056 + T057 + T063 |
| SC-011 | 差分 D-01…D-22 + 判词三态登记 | T022 / T027 / T038 / T044 / T049 / T054 / T056 |
| SC-012 | 契约快照 / 矩阵 / 追认签署 | T011 + T013 + T060 + T063 |
| SC-013 | COMPAT 销账 + B25F1 承接注记 | T061 + T063 |
| SC-014 | 承接清单 21 项闭合核对 | T061 + T063 |

---

## Phase 1: Setup（共享基础设施）

**Purpose**: 基线复核与对照侧 / 层注册表确认（零代码改动）

- [X] T001 复跑全量回归确认 Green Baseline：`.venv/bin/python -m pytest tests/ -q` ⇒ 记录 passed/skipped 数（期望 **3922 passed, 21 skipped** · 2026-12-17 基线）；结果回填本文件「基线」节（若数字变化 ⇒ 先查原因再实施）
- [X] T002 [P] 确认差分对照侧：`.venv/bin/python -c "from importlib.metadata import version; print(version('langgraph'))"` ⇒ 期望 `1.2.11`；同查 `langgraph_checkpoint_sqlite` / `langgraph.store.sqlite` 缺席（差分 skip 前提 · 不阻塞）；缺席 ⇒ 差分自动 skip
- [X] T003 [P] 层注册表与门禁基线确认（零新条目 · G25/G2）：确认 `src/freegraph/runtime/`→L2（`layer-registry.md:101`）与 `src/freegraph/persistence/`→L4（`:102`）目录条目自动命中新文件；运行既有 G25/G2 门禁脚本确认绿；核对 `tests/contracts/test_architecture.py` 的 `len(symbols) == 50` 两处（`:588,:1777`）与 `tests/facade/test_runtime_fields.py` 5 字段断言（RED-1/RED-2 定位）

---

## Phase 2: Foundational（阻塞性前置 · 所有故事共享 · TDD 先红后绿）

**Purpose**: 冻结面守卫先行 + L1 契约层（+2 符号 · +23 协议成员 · +1 字段 · 门禁全链条
+ 门面快照核对）。**⚠️ CRITICAL**: 本阶段完成前，任何用户故事不得开工。

- [X] T004 [P] 冻结面负向守卫（**恒绿 · 先行** · FR-040 / FR-044 / data-model §5 F-1…F-14）于 `tests/runtime/test_b30f1_freeze_guards.py`（G2 纪律：涉 `freegraph.runtime`/`graph` 导入的守卫落 runtime 侧 · B28F1/B29F1 先例 · G30 署名头）：① 同步 8 方法签名快照（`invoke` / `stream` / `stream_events` / `get_graph` / `get_state` / `get_state_history` / `update_state` / `bulk_update_state` · 逐字）② 冻结数据类字段（`Span` 11 · `TraceSink` 3 · `TraceRecord` 14 · `TraceQuery` 5 · `RunConfig` 9 · `PregelTask` 7 · `StateSnapshot` 8 · `StateUpdate` 3）③ `Graph`/`Node`/`Edge`/`Command`/`Send`/`TimeoutPolicy`/`RetryPolicy`/`CachePolicy`/`TracePolicy`/`NodeError` 字段 ④ `freegraph.runtime.__all__` == 32 且集合不变 · 门面 `freegraph.graph.__all__` == 11 · `observability.__all__` == 8 ⑤ B12F1 确定性口径抽样（`_first_error` TaskId 序 · `attach_failure_notes` 文案）⑥ B28F1 defer 门行为抽样 ⑦ B29F1 拒绝面文案逐字（sync+timeout compile `ValueError` · `Send.timeout` 安全网）⑧ v2 信封键集（values 6 键 / 其余 5 键）⑨ fan-out 描述符 5 必需键 + 可选 `producer_node` 形状 ⑩ 异常类型与消息抽样（`NodeTimeoutError` 模板）⑪ checkpointer 载荷形状抽样 ⑫ 库内零 `asyncio.run` / 零 `new_event_loop` / 零 `threading.Thread(` 扫描守卫（`asyncio.to_thread` 白名单登记）⇒ FR-013 · FR-040 · FR-044 · SC-010
- [X] T005 [P] 契约层红测试（**先红** · TDD）于 `tests/contracts/test_b30f1_contracts.py`（G2 纪律：仅 import `freegraph.contracts` · G30 署名头）：① `AsyncGraphRunStream` 存在 + 公开成员清单（`values` 单消费者异步迭代器 / `messages` 与 `subgraphs` 恒空异步迭代器 / `extensions` 空 Mapping / 异步协程 `output`/`interrupted`/`interrupts`/`__aiter__`/`__aenter__`/`__aexit__`/`abort`）（I-13…I-18）② `NodeCancelledError` 存在 + `isinstance(..., FreegraphError)` + 单参构造（I-19/I-20）③ `Checkpointer` async 成员**恰十法**集合断言（`aget`/`aget_tuple`/`alist`/`aput`/`aput_writes`/`adelete_thread`/`adelete_for_runs`/`acopy_thread`/`aprune`/`aget_delta_channel_history`）④ **三法不杜撰**守卫（`not hasattr(Checkpointer, "aconfig_specs")` / `aget_next_version` / `awith_allowlist`）（I-7）⑤ `Store` +6 成员（`abatch` + `aget`/`asearch`/`aput`/`adelete`/`alist_namespaces`）⑥ `CompiledGraph` +7 async 成员（`ainvoke`/`astream`/`astream_events`/`aget_state`/`aget_state_history`/`aupdate_state`/`abulk_update_state`）⑦ `Runtime` 6 字段 + `heartbeat` 缺省可调用 no-op（I-21）⑧ 逐签名参数名快照（contracts/async-api-contract.md §1 · 含 `astream_events` 的 `**kwargs: Any`）⇒ FR-010 · FR-014 · FR-021 · FR-023 · FR-035 · SC-005 · SC-006（依赖 T006–T010 · RED-5）
- [X] T006 [P] L1 协议扩展：`src/freegraph/contracts/protocols.py`（docstring 增量注记「2026-12-17 · B30F1」· 纯抽象风格不变 · 签名逐字对位上游）——① `Checkpointer` +恰十法 async 签名（`:147-149`「归 B30F1」注记销账 · 上游 `checkpoint/base/__init__.py:441,453,468,493,516,536,547,565,585,680` 逐字：`alist` 异步生成器返回 `AsyncIterator` · `aput_writes(..., task_path: str = "")` · `aprune(..., *, strategy: str = "keep_latest")` · `aget_delta_channel_history(*, config, channels)`）② `Store` +`abatch` 抽象 + 五便捷法（`:259` 注记销账 · 上游 `store/base/__init__.py:745,1027,1060,1145,1239,1253` 逐字）③ `CompiledGraph` +7 async 法（additive · 既有八法零改动 · FR-012 不扩上游未承接参数）；**实施后跑 `tests/contracts/ -q` 定位 RED-6 同批处置** ⇒ FR-014 · FR-023 · FR-012 · I-6 · I-7 ⇒ SC-005
- [X] T007 [P] L1 新符号：`src/freegraph/contracts/run_stream.py` 追加 `AsyncGraphRunStream`（G30 无需 · 既有文件 · docstring 增量注记）——公开面**逐字对位上游** `stream/run_stream.py:320-582`：属性 `values` / `messages`（恒空）/ `subgraphs`（恒空）/ `extensions`（空 Mapping）· 协程 `output()` / `interrupted()` / `interrupts()`（先驱动到耗尽 · 幂等）· `__aiter__`（原始 v2 信封 · **单消费者**二次订阅 ⇒ `RuntimeError` 对位同步 `_single_consumer` :140-157）· `__aenter__` 返回自身 / `__aexit__` = `abort()` · `abort()` 幂等中止；内部 = 同步 `GraphRunStream` 缓冲泵异步对位（调用方驱动 · 无后台任务 · 惰性 · `asyncio.Condition` take-a-number 对位上游 :437-453）· **不复制** StreamMux（X-06）⇒ FR-010 · I-13…I-18 ⇒ SC-002
- [X] T008 [P] L1 异常族：`src/freegraph/contracts/errors.py` 追加 `NodeCancelledError(FreegraphError)`（单参 `node: str` · 上游 `errors.py:168` 对位 · docstring 说明判别来源 = `task.cancelling() == 0` 用户自抛 · 注释「后续可新增子类」纪律）⇒ FR-021 · I-19 ⇒ SC-004
- [X] T009 [P] L1 数据类：`src/freegraph/contracts/runtime.py` `Runtime` dataclass +第 6 字段 `heartbeat: Callable[[], None] = field(default=_no_op_heartbeat)` + 模块私有 `_no_op_heartbeat()`（空函数 no-op · 上游 `runtime.py:110,209` 对位 · frozen/slots/kw_only 不变）；**不新增 `Runtime.replace` / `_RuntimeOverrides`**（上游内部类不复制 · 心跳注入走 IC-2 私有 contextvar —— 消费接线在 T025）；docstring + X-7 注记更新（heartbeat 已交付 = 超时进度信号 · `server_info`/`control` 仍不交付）⇒ FR-035 · FR-022 · I-21/I-22 ⇒ SC-009
- [X] T010 L1 登记：`src/freegraph/contracts/__init__.py` `__all__` 50→**52**（+`AsyncGraphRunStream` +`NodeCancelledError` · 「B30F1 增量」bucket 注释）+ docstring 增量注记 + 顶部陈旧计数订正（拆分而不删）（依赖 T007/T008）⇒ FR-041 · SC-012
- [X] T011 manifest + parser + backstop 链（RED-2 处置）：`specs/b2f1-contracts-protocols/contracts/public-api.md` 代码块 +2 符号 +「B30F1 增量」bucket + 计数 50→52；`tests/contracts/test_architecture.py` parser bucket 分支 + `expected_new` 集合 + 两处 `== 50` ⇒ `== 52`（`:588` / `:1777`）+ 全仓 `grep -rnE "== 50\b|恰为 50|恰好 50" tests/` 定位其余 pinned-50 backstop 同批翻 52（依赖 T010）⇒ SC-012
- [X] T012 [P] COMPAT 机读段 + 矩阵注记（RED-4 处置 · G8/G19 行覆盖门禁同批）：`COMPAT.md` API 兼容矩阵追加 `AsyncGraphRunStream` / `NodeCancelledError` 行 + `AsyncSqliteSaver` / `AsyncSqliteStore` 注记（`Checkpointer` :176 / `Store` :178 / `CompiledGraph` :185 行注记「async 契约 B30F1 增量」）+ 机读段同批（依赖 T010）⇒ FR-041 · SC-013
- [X] T013 [P] 冻结断言加性更新 + 门面快照核对（RED-1/RED-3 处置 · **拆分而不删**）：① 核对 `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` 零变化（`pytest tests/facade/test_api_snapshot.py -q` · 快照仅覆盖门面 11 符号 · `Runtime` 不导出 ⇒ 预期零差异 · 仅当出现差异时才按 `--update-api-snapshot` + 自检核对 · 不盲跑再生）② `tests/facade/test_runtime_fields.py`：类型面字段集合断言 `5→6`（`+heartbeat` · `:189-199` 区段）· `_FORBIDDEN_FIELDS`（`:32`）删 `heartbeat` 留 `server_info` / `control` · 实例面禁止断言循环（`:218-240`）与 AST 扫描（`:244-257`）同步只扫余下 2 个 · docstring（`:11`）更新但保留 X-7 历史注记（原「heartbeat 不交付」判据为历史口径 · 拆分为「heartbeat 交付 = no-op 缺省」+「server_info / control 不交付」）· 新增 `heartbeat` 缺省 no-op 断言 ③ `tests/facade/test_runtime_injection.py:53` 邻注记同批（5 字段基线 → 6）（依赖 T009/T010）⇒ SC-012 · I-21
- [X] T014 验证转绿：T005 契约红测试全绿 + T004 恒绿 + 定向回归零回退（`.venv/bin/python -m pytest tests/contracts tests/runtime -q` · 对照基线；RED-1…RED-7 处置核对；`runtime.__all__ == 32` / 门面 == 11 / `observability.__all__ == 8` 不变）⇒ SC-005 · SC-010 · SC-012

**Checkpoint**: 契约载体（+2 符号 · +23 成员 · +1 字段）+ 门禁链条 + 快照就绪 ——
用户故事（async 能力）可开工。

---

## Phase 3: User Story 1 - 异步节点图运行（`ainvoke` 与同步逐项等价）（Priority: P1）🎯 MVP

**Goal**: native-asyncio 执行内核 + `CompiledGraph.ainvoke` 端到端兑现——async/sync
节点混排 · 并发上限（Semaphore）· Q5=A 确定性失败口径 · 重试（基础）· 节点策略全量
生效 · contextvars 传播 · 与同步 `invoke` 同终态/异常/`__interrupt__`。

**Independent Test**: 同图 sync `invoke` vs async `ainvoke` 双跑 SAME（D-01）· 并发峰值
计数断言（D-02）· 首败取消兄弟 + 确定性选择（D-03）· quickstart §4 场景 A 独立复现。

### Tests for User Story 1（⚠️ 先红后绿）

- [X] T015 [P] [US1] 红测试于 `tests/runtime/test_b30f1_async_concurrency.py`（G30 署名头）：① 同轮 N 节点并发峰值 ≤ `max_concurrency` / 不设限 == N（Semaphore 真并发 · 受控计数器 · I-27 / D-02 单元侧）② 首败取消未启动兄弟 → 等待运行中任务收尾 → 按 TaskId 序选首异常 + 其余失败附注（复用同步 `_first_error` 语义 · I-26 · D-03 单元侧）③ `GraphInterrupt` 不即时抛、收集进 outcomes ④ 每用例结束断言 `asyncio.all_tasks()` 零悬挂（I-28）⑤ 同步节点直调（事件循环内 · 非线程 · FR-003）⑥ 返回 awaitable 的同步可调用体被 await（FR-003）⇒ FR-001 · FR-004 · FR-007 · SC-001 · SC-003（依赖 T006）
- [X] T016 [P] [US1] 红测试于 `tests/runtime/test_b30f1_async_retry.py`（G30 署名头 · seam 注入不真等）：① 前 2 败后成 ⇒ 尝试计数 == 3 + 成功（I-25 基础）② 持续失败 ⇒ 原异常对象透传（`is` 同一性 · 不包装）+ 计数 == `max_attempts` ③ 不可重试立即透传零重试 ④ 多策略首中即停 ⑤ 退避公式 + 加性 jitter 怪癖（seam 注入 `_asleep`/`_uniform`）⑥ `on_attempt` 无条件推进 `node_attempt`（含首尝试）+ `node_first_attempt_time` 恒定 float（`ExecutionInfo`）⑦ `GraphInterrupt` / `ParentCommand` 直通零重试 ⑧ 缓存命中 ⇒ 节点体零执行 + writes 重放（`cache_policy` async 路径）⑨ 超时异常进入 retry 判定（载体就位）⇒ FR-005 · FR-006 · SC-001（依赖 T006）
- [X] T017 [P] [US1] 红测试于 `tests/facade/test_b30f1_async_facade.py`（`ainvoke` 段 · G30 署名头）与 `tests/runtime/test_b30f1_async_context.py`（G30 署名头）：① async 节点 + sync 节点混排图 `ainvoke` 与 `invoke` 终态逐键一致（含值通道归约 · checkpointer 落盘一致 · I-1）② `__interrupt__` 形态一致 + `Command(resume=...)` 二次收敛 ③ 异常类型/消息一致 ④ 节点策略在 async 路径全量生效（retry / cache / error_handler 含 `NodeError` 注入 / trace_policy / input_schema）⑤ `context` / `Runtime` / `stream_writer` 注入面等价（含 `runtime.store` 可见性骨架）⑥ contextvars 传播：run 级 8 项在 asyncio 任务间保持 + 任务级 scratchpad 隔离 + 节点内 contextvar set 不泄漏兄弟（I-36 · D-20 单元侧）⑦ span / `ExecutionInfo` / `TraceRecord` / `current_span` / `trace_policy` async 关联（I-37）⑧ 无未 await 协程 / 无悬挂 task ⇒ FR-008 · FR-001 · FR-035 · FR-036 · FR-037 · SC-001 · SC-009（依赖 T006/T007/T009）
- [X] T018 [US1] L2 新私有模块 `src/freegraph/runtime/_async_concurrency.py`（G30 署名头 · L2 自动命中）：`arun_tasks_concurrently(tasks, *, cap, routable_task_ids=frozenset())` 返回与同步 `run_tasks_concurrently`（`_concurrency.py:185-268`）**同形** outcomes（`_TaskOutcome` 复用 · TaskId 序）——① `_aworker` 任务包装（任务级 with-绑定 + 单次调用 `fn(*args, **kwargs)` + `inspect.isawaitable` ⇒ await · 零依赖鸭子）② `asyncio.Semaphore(cap)` 门控（cap 沿 `_resolve_cap` 复用 `:97-111`）③ 首败 cancel 未完成任务 → await 全部收尾 → outcomes 按 TaskId 序（Q5=A · R-2）④ `GraphInterrupt` 收集不即时抛（`_worker:131-137` 对位）⑤ 异常原对象不包装 ⇒ FR-001 · FR-003 · FR-004 · FR-007 · I-26 · I-27 · I-28 ⇒ SC-001 · SC-003
- [X] T019 [US1] L2 新私有模块 `src/freegraph/runtime/_async_retry.py`（G30 署名头）——基础重试段（timeout 段 = US2 T025 追加）：`arun_with_retry(fn, policies, *, name, on_attempt=None)` 对位同步 `run_with_retry`（`_retry.py:94-160`）与上游 `arun_with_retry`（`:685-838` 结构）：on_attempt 无条件推进 · `GraphInterrupt`/`ParentCommand` 直通 · 多策略首中即停 · 不可重试透传 · 退避公式 · 加性 jitter 怪癖 · `await _asleep(...)` / `_uniform` seam（模块级可 monkeypatch）· 模块 docstring 注记 timeout/cancel 段由 US2 接线 ⇒ FR-005 · FR-006 · I-25 ⇒ SC-001
- [X] T020 [US1] L2 新私有模块 `src/freegraph/runtime/_async_loop.py`（G30 署名头 · 核心 · 同步母版 copy-adapt · X-07）——`arun_graph`（`run_graph` :3392-3402 对位：校验/上下文 with-块复用/Command → `_aresume_graph` 解冻/首图）· `_arun_graph_loop`（`_run_graph_loop` :2935-3190 轮骨架：条件边入口求值 · `_determine_triggers` 复用 · defer 门 :2993-2996 复用 · 递归上限 :2997-3000 · 静态断点 · `put_initial`/`put_step` 复用 · `GraphInterrupt` → suspend 写盘 :3060-3085 · `BaseException` → error-interrupts + 重抛 :3086-3107 · interrupt_after · deferred re-raise）· `arun_round`（`_run_round` :1661-2321 阶段②/②′/③/③″/⑥ 镜像：标准任务 · fan-out 任务 + `task_timeouts` 平行数组 · `_bind._inner` 异步孪生（ExecutionInfo / `_on_attempt` / 缓存检查 / 重试调用）· ③″ handler 批 + `NodeError` contextvar · ③′ 错误选取 复用同步 `_first_error`/`attach_failure_notes`/`_collect_interrupts` · ⑥ 唯一抛出点）· `astream_tick`（`_stream_tick` :2456-2477 对位）· 任务调用协议（单次调用 + awaitable 检查 · 子图 `arun` 入口预留）· 缓存策略接线（`node_cache` 复用）· trace_policy payload 变换复用 ⇒ FR-001 · FR-002 · FR-006 · FR-007 · FR-020 · FR-027 · FR-035 · FR-036 · FR-037 · I-1 · I-25 · I-26 ⇒ SC-001 · SC-003
- [X] T021 [US1] L3 门面：`src/freegraph/_stategraph.py` 追加 `CompiledGraph.ainvoke(self, input, config=None, *, context=None)`（`invoke` :1433-1518 异步对位：`_takeover_context_config`/`bind_run_ids`/`trace_run_scope`/`bind_store` with 块复用 → `arun_graph` → `InterruptResult.as_result_dict()` 或 `result.state` · `_full_state` · 同形）· 不采用上游 astream 全耗尽收敛式（R-4）· FR-012 参数面零扩展（⚠️ 热链起点：T021→T037→T042→T043→T047 串行；依赖 T018/T019/T020）⇒ FR-008 · I-1 ⇒ SC-001
- [X] T022 [US1] 差分场景组（D-01 / D-02 / D-03 / D-20 + PR-1 / PR-7）于 `tests/differential/test_b30f1_async_parity.py`（G30 署名头 · 函数体内 importorskip + `upstream_version` 夹具 · conftest.py:9-13 纪律）：D-01 async+sync 混排双跑 SAME · D-02 并发上限 · D-03 首败确定性（判词 STRICTER · P-25 裁决在案留档 · PR-7）· D-20 contextvars/span 关联同构；判词登记 docstring（依赖 T021）⇒ FR-042 · SC-001 · SC-011
- [X] T023 [US1] 验证转绿：T015–T017 红测试全绿 + T004 恒绿 + 定向回归（`.venv/bin/python -m pytest tests/runtime tests/facade -q` · 零回退；无悬挂 task 断言全过）⇒ SC-001 · SC-003

**Checkpoint**: US1 独立可验收 —— `ainvoke` 等价 + 并发/确定性/contextvars 全过 ·
D-01…D-03 / D-20 判词登记。

---

## Phase 4: User Story 2 - 异步超时 / 取消 / `NodeCancelledError`（GAP-1 计时强制 · B29F1 承接）（Priority: P1）

**Goal**: `TimeoutPolicy`（`run_timeout` / `idle_timeout` / `refresh_on`）真实计时取消 +
`Send.timeout` 优先级 + `NodeTimeoutError` 抛点 + `NodeCancelledError` 转换；
retry / handler 组合顺序；sync 拒绝面文案逐字保持。

**Independent Test**: 短超时（0.05s）真跑计时测试：六字段 / `kind` / `elapsed` /
writes 清除 / 时钟重置断言（D-04/D-05/D-10）· `Send.timeout` 双路径（D-06）·
`cancelling()` 判别（D-07）。

### Tests for User Story 2（⚠️ 先红后绿）

- [X] T024 [P] [US2] 红测试于 `tests/runtime/test_b30f1_async_timeout.py` 与 `tests/runtime/test_b30f1_async_cancel.py`（G30 署名头 · 短超时 ≤0.1s + seam）：① `run_timeout` 真触发 ⇒ `NodeTimeoutError` 六字段 + `kind="run"` + `elapsed` 断言 + writes 清零 + 无悬挂 task（I-23 · D-04 单元侧）② `idle_timeout` 无进展触发 ⇒ `kind="idle"`；四刷新信号（state writes / stream chunks / 子任务调度 / stream-writer）任一触发 ⇒ 不超时（I-23 · D-05 / PR-10 单元侧）③ 双超时同施 ⇒ 先触发者生效 ④ 每 attempt 时钟重置 + 超时进重试判定 + 耗尽后 handler 才有（I-25 · D-10 单元侧）⑤ `Send.timeout` > 节点策略 > 回落（生效取值断言）+ sync 目标安全网 `ValueError` 文案逐字 + sync 节点 compile 拒绝文案逐字（I-24 · D-06 单元侧）⑥ 用户自抛 `asyncio.CancelledError`（`cancelling()==0`）⇒ `NodeCancelledError` 进失败路径（重试/handler/快照）；框架取消（`cancelling()>=1`）传播不转换（I-19/I-20 · D-07 单元侧）⑦ `refresh_on="heartbeat"` + `runtime.heartbeat()` 刷新生效 / 尝试外 no-op（I-22）⑧ 调用方 cancel（cancel 宿主 task）⇒ 清理 + 无残留（D-21 单元侧）⇒ FR-018 · FR-019 · FR-020 · FR-021 · FR-022 · SC-004（依赖 T018/T019/T020）
- [X] T025 [US2] L2 `src/freegraph/runtime/_async_retry.py` 追加超时段 + 心跳注入通道（⚠️ 热链：T019→T025 串行；`_stategraph.py` 热链 T021→T025→T037）：`_arun_with_timeout` 对位上游 `_retry.py:422-517` —— 进度账本（`_last_progress` monotonic + `touch()` ~idle/4 限速 ω 上游 `_TimedAttemptScope:128-223`）+ run watchdog（`asyncio.sleep(run_timeout)` raise）+ idle watchdog（remaining 计算 sleep）+ `asyncio.wait({bg, *watchdogs}, FIRST_COMPLETED)` + 超时序列（`scope.close()` → `task.writes.clear()` → `bg.cancel()` → 排空 → `raise NodeTimeoutError(...) from exc`）+ 每 attempt `_start/_finish_timed_attempt` 对位（时钟重置）+ 四信号 guarded 包装（send / stream / call / stream-writer · 上游 `:225-271`）+ `_is_user_raised_cancelled()`（`asyncio.current_task().cancelling() == 0` · 上游 `:315-334` 逐字）+ `CancelledError` 分支转 `NodeCancelledError(name) from exc`（上游 `:777-794` 对位）· X-03（无 callback 第五信号 · PR-10 实证）；**IC-2 裁决 A（心跳注入）**：`src/freegraph/runtime/_execution_info.py` 加性 `_HEARTBEAT` contextvar + `bind_heartbeat` / `get_heartbeat`（仿 `_EXECUTION_INFO` / `_NODE_ERROR` 先例 · 缺省 no-op）· 计时尝试期间 `with bind_heartbeat(scope.touch)`（with 退出恢复 token）· `src/freegraph/_stategraph.py` `_wrap_node_action` 的 `wrapped` 构造 `Runtime(...)`（:1276）时 `heartbeat=get_heartbeat()` 填入（尝试外 no-op）⇒ FR-018 · FR-020 · FR-021 · FR-022 · FR-035 · I-19 · I-20 · I-22 · I-23 ⇒ SC-004
- [X] T026 [US2] L2 `src/freegraph/runtime/_async_loop.py` 追加超时解析与安全网（⚠️ 热链：T020→T026）：生效 timeout = Send 携带 > 目标节点策略 > 回落（`task_timeouts` 平行数组结构对位 · `superstep.py:1785-1788`）；sync 目标安全网 `ValueError` 先于重试循环（`superstep.py:1914-1915` 对位 · 文案复用 `sync_timeout_unsupported`）；`NodeTimeoutError` / `NodeCancelledError` 进 retry 判定 → handler 顺序（复用 `_first_error` 语义）⇒ FR-019 · FR-020 · I-24 · I-25 ⇒ SC-004
- [X] T027 [US2] 差分场景组（D-04 / D-05 / D-06 / D-07 / D-10 / D-21 + PR-4 / PR-5 / PR-6 / PR-10）追加至 `tests/differential/test_b30f1_async_parity.py`（追加式热链）：D-04 真跑计时 · D-05 idle + refresh_on（含 PR-10 四信号逐信号实测 · X-03 证据）· D-06 Send.timeout 双路径 · D-07 `cancelling()` 判别 · D-10 组合顺序 · D-21 调用方取消清理；判词登记（依赖 T025/T026）⇒ FR-042 · SC-004 · SC-011
- [X] T028 [US2] 验证转绿：T024 红测试全绿（`tests/runtime/test_b30f1_async_timeout.py` / `tests/runtime/test_b30f1_async_cancel.py`）+ T004 恒绿（`tests/runtime/test_b30f1_freeze_guards.py`）+ 定向回归（`.venv/bin/python -m pytest tests/runtime tests/facade -q` · 零悬挂 task / 无残留 writes / heartbeat contextvar token 恢复断言全过）⇒ SC-004

**Checkpoint**: US2 独立可验收 —— GAP-1 计时强制闭合 · D-04…D-07 / D-10 / D-21 判词
登记 · sync 拒绝面零弱化。

---

## Phase 5: User Story 3 - 异步持久化与状态时间旅行（Checkpointer 十法 + Store 全套）（Priority: P1）

**Goal**: `Checkpointer` async 十法 + `MemorySaver` / `AsyncSqliteSaver` 真实现 ·
`Store` async 六法 + `InMemoryStore` / `AsyncSqliteStore` 真实现 · 状态四法经
async saver · `runtime.store` 在 async 节点可用。

**Independent Test**: 协议成员断言 + 双 saver / 双 store 逐法用例 + 同步对应方法对拍
SAME（D-11…D-13）+ async saver spy 断言零旁路（D-12）。

### Tests for User Story 3（⚠️ 先红后绿）

- [X] T029 [P] [US3] 红测试于 `tests/persistence/test_b30f1_async_saver.py`（G30 署名头）：① `MemorySaver` 十法逐法真实现（零 stub · `NotImplementedError` 断言不触发）+ 语义与同步法逐法同款（含自研三法 async 等价 · `with_allowlist` 克隆传递 · `alist` 异步生成器逐项产出）② **`SqliteSaver`（同步类）十法 async 逐法 + `AsyncSqliteSaver` 继承逐法**（`to_thread` 卸载 · 单连接+Lock 并发混合压测 · `alist` 逐项产出 · **IC-1 接缝**：`isinstance(SqliteSaver(...), Checkpointer)` / `isinstance(AsyncSqliteSaver(...), Checkpointer)` True + `compile(checkpointer=SqliteSaver(...))` 不抛 TypeError）③ `AsyncSqliteSaver.from_conn_string` async 上下文管理器对位（产出本类实例）④ `on_checkpoint` / ns / delta history 语义同款（D-11 单元侧 · I-8/I-9）⇒ FR-015 · FR-016 · SC-005（依赖 T006）
- [X] T030 [P] [US3] 红测试于 `tests/persistence/test_b30f1_async_store.py`（G30 署名头）：① `InMemoryStore` 六法 async 逐项等价（namespace 校验 / `Item` / TTL / 过滤 / 分页 / 排序 / `IndexConfig` 搜索 / 失败信号 · embedding 同步鸭子 `to_thread`）② **`SqliteStore`（同步类）六法 async 逐项等价 + `AsyncSqliteStore` 继承逐法**（含 `abatch` 去重语义对位 PR-8 · `adelete` = `PutOp(None)` · 失败信号 · **IC-1 接缝**：`isinstance(SqliteStore(...), Store)` / `isinstance(AsyncSqliteStore(...), Store)` True）③ `AsyncSqliteStore.from_conn_string` async 上下文管理器对位 ④ `runtime.store`/`get_store()` 在 async 节点任务内可 `aget`/`aput`（I-12）⇒ FR-024 · FR-025 · FR-027 · I-10 · I-11 · I-12 ⇒ SC-006（依赖 T006/T009 · 红测试可先写 · ③④ 转绿待 US1 内核 + T033/T034）
- [X] T031 [P] [US3] 红测试状态四法追加至 `tests/facade/test_b30f1_async_facade.py`（状态面段 · ⚠️ 热链 T017→T031）：① `aget_state(config, subgraphs=True)` 与同步 `get_state` 逐项一致（含子图聚合 · 分支树 / `parent_config` / `task_id` / 时间戳）② `aget_state_history(filter=, before=, limit=)` 异步迭代器顺序一致 ③ `aupdate_state` / `abulk_update_state` 与同步同参同义 ④ **spy 断言**：同步 saver 方法零旁路（调用链经 `aget_tuple`/`alist`/`aput`/`aput_writes` · FR-017）⑤ `aget_state` 查不到返回空值（Y-02 口径同款）⇒ FR-011 · FR-017 · I-4 ⇒ SC-005（依赖 T006）
- [X] T032 [P] [US3] L4 实现：`src/freegraph/persistence/memory.py` `MemorySaver` +十法 async（直接委托同步法 · 上游 `InMemorySaver` 实测同款 · R-6）：`aget_tuple`→`get_tuple` · `aput`→`put` · `aput_writes`→`put_writes` · `adelete_thread`→`delete_thread` · `aget`→**钉死** = 上游默认体对位 `hit = await self.aget_tuple(config); return hit.checkpoint if hit else None`（不直调 `get` · 上游 `checkpoint/base/__init__.py:450-451` 委托形态 · AM-2）· `alist` 同步 `list` 包异步生成器 · `aget_delta_channel_history`→同步法 · **自研三法 async 补齐**（`adelete_for_runs` / `acopy_thread` / `aprune` → 直调同步自研法 · FR-015）；`with_allowlist` 克隆传递语义同款 ⇒ FR-015 · I-8 ⇒ SC-005
- [X] T033 [P] [US3] L4 实现：`src/freegraph/persistence/sqlite.py` `SqliteSaver` +十法 async（**IC-1 裁决 A**：同步类亦承载 async 十法 · `asyncio.to_thread(同步法)` 薄包装 · `alist` = `to_thread(lambda: list(self.list(...)))` 后逐项 yield · 零逻辑复制 · 锁模型复用 `sqlite.py:188,:207`）——保住 `isinstance(SqliteSaver(...), Checkpointer)`（`_stategraph.py:162` 编译期校验）与 `compile(checkpointer=SqliteSaver(...))` 同步零破坏（FR-040 · RED-7）⇒ FR-016 · I-9 ⇒ SC-005
- [X] T034 [P] [US3] L4 实现：`src/freegraph/persistence/store.py` `InMemoryStore` +六法 async（直接实现 · R-8）：复用 `_prepare_ops` / `_batch_search` / `_apply_put_ops` 等纯 helper（`:566-738`）· `abatch` 复用同步 `batch` 的拆分/落盘流水 · embedding 同步鸭子 `await asyncio.to_thread(embed_fn, text)`（上游 `run_in_executor` 语义对位）· `adelete` = `PutOp(value=None)` · 失败信号同步 · 五便捷法委托链照抄上游（`aget` → `GetOp` → `abatch([op])[0]` 等）；**并 `src/freegraph/persistence/sqlite_store.py` `SqliteStore` +六法 async**（**IC-1 裁决 A** · `to_thread` 委托 · `abatch` = `to_thread(self.batch)` · 其余五法委托链对位）——保住 `isinstance(SqliteStore(...), Store)`（FR-040 · RED-7）⇒ FR-024 · FR-025 · I-10 · I-11 ⇒ SC-006
- [X] T035 [US3] L4 新文件 + 登记：`src/freegraph/persistence/aio.py`（G30 署名头 · L4 自动命中 · Q4=A）——`AsyncSqliteSaver(SqliteSaver)` / `AsyncSqliteStore(SqliteStore)` 独立同名子类（继承同步类 async 十法/六法 · 零逻辑复制 · 各自 `from_conn_string` async 上下文管理器产出本类实例 · 上游 `aio.py` 同形）；`src/freegraph/persistence/__init__.py` `__all__` 6→**8**（+`AsyncSqliteSaver` +`AsyncSqliteStore` · bucket 注释 + docstring 增量注记）（依赖 T033/T034）⇒ FR-016 · FR-025 · FR-026 · SC-005 · SC-012
- [X] T036 [US3] L2 additive：`src/freegraph/runtime/_time_travel.py` 追加 `abulk_update_state(spec, checkpointer, config, supersteps)` async 镜像（同步 `bulk_update_state` :82-112 对位：`require_saver`/`_coerce_supersteps` 复用 · 外层 superstep 顺序链循环 await 版 · saver 调用全走 `aget_tuple`/`aput`/`aput_writes` · 纯 helper 复用 · 不另写语义）⇒ FR-011 · FR-017 · I-4 ⇒ SC-005
- [X] T037 [US3] L3 门面：`src/freegraph/_stategraph.py` 追加 `aget_state` / `aget_state_history` / `aupdate_state` / `abulk_update_state` + `_aggregate_subgraph_states` async 变体（⚠️ 热链 T021→T025→T037）：`aget_state`（`resolve_read_config`/`require_saver` 复用 + `await saver.aget_tuple` + `assemble_snapshot` 复用 + 子图递归 await）· `aget_state_history`（`async for c in saver.alist(...)` + `assemble_snapshot` 逐项 yield）· `aupdate_state` ≡ `abulk_update_state` 单条目（恒等式 · 上游 `:2528-2541` 同款）· `abulk_update_state` 委托 T036（依赖 T036）⇒ FR-011 · FR-017 · FR-024 · I-4 ⇒ SC-005
- [X] T038 [US3] 差分场景组（D-11 / D-12 / D-13 + PR-8）追加至 `tests/differential/test_b30f1_async_parity.py`：D-11 双 saver 十法逐法 vs 同步法（上游 async 可跑处）· D-12 状态四法对拍（spy）· D-13 双 store 逐法（含 PR-8 去重语义对拍）；判词登记（依赖 T032/T033/T034/T037）⇒ FR-042 · SC-011
- [X] T039 [US3] 验证转绿：T029–T031 红测试全绿 + T004 恒绿 + 定向回归（`tests/persistence` + `tests/facade` · 对照基线）⇒ SC-005 · SC-006

**Checkpoint**: US3 独立可验收 —— 双 saver / 双 store / 状态四法全绿 · D-11…D-13 判词
登记 · `persistence.__all__ == 8`。

---

## Phase 6: User Story 4 - 异步流式与事件投影（`astream` / `astream_events`）（Priority: P2）

**Goal**: `astream` 7 mode × v2 信封 × `subgraphs=True` 元组 · `astream_events` v3-only
异步投影（`AsyncGraphRunStream` 接线）· 惰性 / 单消费者 / 无后台线程 · 同步流式零回归。

**Independent Test**: 同图 sync `stream` 与 async `astream` 事件序列 / 信封形状对拍
（D-08）· `astream_events` v3 与 `stream_events` 对拍（D-09）· 同步流式既有测试零回归。

### Tests for User Story 4（⚠️ 先红后绿）

- [X] T040 [P] [US4] 红测试流式段追加至 `tests/facade/test_b30f1_async_facade.py`（⚠️ 热链 T031→T040）：① 7 mode 全档齐备 × v2 信封（含 `run_id` / `thread_id`）× `subgraphs=True` `(ns, 信封)` 二元元组与同步 `stream` 逐项一致（I-2 · D-08 单元侧）② `stream_writer`（`get_stream_writer()`）/ custom mode async 路径到达（contextvars）③ `astream_events(version="v3")` await 取得 `AsyncGraphRunStream`：事件与同步 `stream_events` 对拍一致 · 异步迭代 / `output()` / `interrupted()` / `interrupts()` · `values` 单消费者异步迭代器（二次迭代 `RuntimeError`）· `messages` / `subgraphs` 恒空异步迭代器 · `extensions` 空 Mapping · `async with` / `__aexit__` = abort · 单消费者二次订阅 `RuntimeError` · `version!="v3"` ⇒ `ValueError` · `**kwargs` 非空 ⇒ `TypeError` + beta 警告（I-3 · I-13…I-18 · D-09 单元侧）④ 中断/恢复事件序列一致 ⑤ 消费方 break 出 `async for` ⇒ 生成器关闭 / 零悬挂 task ⑥ 惰性（不消费不推进）（I-18）⇒ FR-009 · FR-010 · SC-002（依赖 T007/T020）
- [X] T041 [US4] L2 `src/freegraph/runtime/_async_loop.py` 追加 astream tick 支持（⚠️ 热链 T026→T041）：`astream_tick` 与 `StreamSession` 集成（stream writer / custom sink / round capture 复用 · `take_custom` 异步可见）· 子图事件收集器 contextvar 绑定入口（供 T042/T047）⇒ FR-009 · SC-002
- [X] T042 [US4] L3 门面：`src/freegraph/_stategraph.py` 追加 `astream(self, input, config=None, *, stream_mode=None, version="v1", subgraphs=False, context=None)`（异步生成器）+ `_astream_main_loop` / `_astream_main_loop_tagged`（⚠️ 热链 T037→T042）：version 两级校验 / `_normalize_stream_modes` 复用 · 7 mode 分派镜像 `_stream_main_loop:1774-1858`（`messages` 零发射点保持）· `_v2_envelope` 复用 · `StreamSession` with-块 · tagged 版本 = `_stream_main_loop_tagged:1589-1622` 异步孪生（子层事件先于父层排空 · `bind_subgraph_fanout`/`bind_sub_modes`/`take_subgraph_events` 复用） · GraphInterrupt 中断轮事件（custom / updates / tasks / debug / values / checkpoints 档）⇒ FR-009 · FR-012 · I-2 ⇒ SC-002
- [X] T043 [US4] L3 门面：`src/freegraph/_stategraph.py` 追加 `astream_events(self, input, config=None, *, version="v3", **kwargs: Any)`（⚠️ 热链 T042→T043 · **普通 def 返回 awaitable** · 上游 `main.py:3743-3780` v3 分支同形）：v3 两级校验（同同步 `:1657-1665`）/ **`**kwargs` 非空 ⇒ 显式 `TypeError`（同文案口径 · 同步 `:1667-1673` 对位 · IC-3 裁决 A）/ beta 警告沿同步（`:1675-1681`）· 驱动 `_astream_main_loop(input, config, ("values",), run_id)` + `_v2_envelope`（同步 `:1686-1688` 对位）→ 构造 `AsyncGraphRunStream` 并返回；`.subgraphs`/`.messages` 恒空 · `values` 单消费者异步迭代器等投影类型按 T007 冻结 ⇒ FR-010 · FR-012 · I-13…I-18 ⇒ SC-002
- [X] T044 [US4] 差分场景组（D-08 / D-09 + PR-2 / PR-3）追加至 `tests/differential/test_b30f1_async_parity.py`：D-08 astream 7 mode 对拍（含 `messages` 零发射点两侧一致）· D-09 astream_events v3 投影对拍；判词登记（依赖 T042/T043）⇒ FR-042 · SC-002 · SC-011
- [X] T045 [US4] 验证转绿：T040 红测试全绿 + T004 恒绿 + 同步流式既有测试零回归（`pytest tests/facade/test_stream_*.py tests/facade/test_stream_events.py -q`）⇒ SC-002

**Checkpoint**: US4 独立可验收 —— 异步流式 / 投影与同步逐项同形 · 同步流式零回归 ·
D-08/D-09 判词登记。

---

## Phase 7: User Story 5 - 异步子图 / 跨层中断 / fan-out（GAP-3 · B27F1 W4 / B9F1 / B10F1 镜像）（Priority: P2）

**Goal**: async 子图两形态（W4 十项职责）· `Command.PARENT` async claim/delivery ·
跨层多中断 `resume` map（by id）· async fan-out（N 并发 / 顺序 / 错误 / 中断等价 +
描述符同构）· defer × async 四件套镜像。

**Independent Test**: B9F1 / B10F1 / B11F1 / B27F1 同步场景 async 复验 + 上游差分
（D-14…D-17 / D-19）· 描述符逐键对拍（PR-9）。

### Tests for User Story 5（⚠️ 先红后绿）

- [X] T046 [P] [US5] 红测试于 `tests/runtime/test_b30f1_async_subgraph.py`（G30 署名头）：① 两形态 async 子图（编译子图作节点 / 节点内调子图）ns 贯穿 / 父 saver 补丁 / 嵌套旗标 / 父键过滤 / resume 种子 / 冒泡写回 / 输出过滤 / stream 扇出与同步逐项等价（I-32 · D-14 单元侧）② `Command(PARENT, goto=..., update=...)` async claim/delivery（父 ns 信封 · checkpoint 父层归属 · I-33 · D-15 单元侧）③ 父子两层各一中断 ⇒ `resume` map by id：bundle 分发 / 种子 map 化 / fan-out 账本 `task_key` 回填 / `_pending_interrupts` 计数一致（I-34 · D-16 单元侧）④ `Send` async fan-out N 并发 / 顺序 / 错误 / 中断等价 + 描述符 5 必需键 + 可选 `producer_node` 同构 + `stream(mode="tasks")` 不内联（I-35 · D-17 单元侧）⑤ defer 静默门 / join defer 变体 / Send 直触发例外 / `finished` 位镜像（D-19 单元侧）⇒ FR-028 · FR-029 · FR-030 · FR-031 · SC-007（依赖 T020/T042）
- [X] T047 [US5] L3 实现：`src/freegraph/_stategraph.py` 追加 `_make_async_subgraph_runner`（`_make_subgraph_runner:291-416` W4 镜像 · 十项职责逐项 · 流式语境 ⇒ 子图 `_astream_main_loop` 不持久化 · 非流式语境 ⇒ `arun_graph` 持久化谱系）· `_build_spec`（:2605-2621）对 `CompiledGraph` action 的包装改为 `run` + `arun` 双入口挂载（同步路径调 `run` 零变化 · async 路径调 `arun`）（⚠️ 热链 T043→T047；依赖 T042）⇒ FR-028 · I-32 ⇒ SC-007
- [X] T048 [US5] L2 接线：`src/freegraph/runtime/_async_loop.py` 追加：① `Command.PARENT` async claim/delivery（上游 `_retry.py:753-772` 判别结构对位：claim 判据 `cmd.graph in (ns, recast, task.name)` → writers 就地投递 · `cmd.graph == Command.PARENT` → `replace(cmd, graph=父 ns)` 改写后冒泡）② 跨层 resume map 镜像（bundle 分发 / 种子 map 化 / `task_key` 回填 / `_pending_interrupts` 如实计数 · 复用 `_ns`/`_interrupt`/`_fanout` 既有载体 · 不造第二套）③ async fan-out 任务构造与描述符（复用 `_fanout.py` 同一导出公式 · `task_timeouts`）④ defer × async 四件套镜像（复用 defer 门/版本账本/finished 位）（⚠️ 热链 T041→T048；依赖 T026）⇒ FR-029 · FR-030 · FR-031 · I-33 · I-34 · I-35 ⇒ SC-007
- [X] T049 [US5] 差分场景组（D-14 / D-15 / D-16 / D-17 / D-19 + PR-9）追加至 `tests/differential/test_b30f1_async_parity.py`：子图两形态 · `Command.PARENT` async claim/delivery（PR-9）· 跨层 resume map（PR-9）· fan-out 描述符逐键对拍 · defer × async；判词登记（依赖 T047/T048）⇒ FR-042 · SC-007 · SC-011
- [X] T050 [US5] 验证转绿：T046 红测试全绿 + T004 恒绿 + 定向回归（`tests/runtime tests/facade -q` · 无悬挂）⇒ SC-007

**Checkpoint**: US5 独立可验收 —— 子图 / 跨层 / 中断 map / fan-out / defer 全镜像 ·
D-14…D-19 判词登记。

---

## Phase 8: User Story 6 - 条件边 async 与同步鸭子 `Runnable`（B8F1 余量）（Priority: P2）

**Goal**: 同步路径 `path` 接受鸭子 `Runnable`（`.invoke` 形态 · 零 langchain import）·
async 路径接受 async callable / awaitable 返回 / 同步 callable（`.ainvoke` 优先）；
返回值解析 / fresh 读 / 每边一次求值判据零弱化。

**Independent Test**: 条件边矩阵（3 形态 × 2 路径）+ 返回值解析（D-18）· 上游差分 ·
B8F1 既有判定零弱化。

### Tests for User Story 6（⚠️ 先红后绿）

- [X] T051 [P] [US6] 红测试于 `tests/runtime/test_b30f1_async_routing.py`（G30 署名头）：① 同步路径：鸭子 `Runnable`（具 `.invoke` · 零 langchain import 扫描）正确调用并路由；普通函数路径行为不变（I-29）② async 路径：`async def`（单参 / 双参 config 注入）正确 await 并路由 · `.ainvoke` 优先 · 同步 callable 直调 · 返回 awaitable 被 await（I-30）③ 返回值解析矩阵：`path_map` / 序列 / `END` / `Send` / 未知目标显式失败（与同步同款 · I-31）④ fresh 读语义 + 每条边各求值一次（B8F1 判据不变）⑤ 鸭子双参判别沿 `_accepts_config` 规则 ⇒ FR-032 · FR-033 · FR-034 · SC-008（依赖 T006）
- [X] T052 [P] [US6] L2 additive：`src/freegraph/runtime/_routing.py` —— ① `call_route_function`（:181-206）扩展同步鸭子 `Runnable` 接受面（`hasattr(path, "invoke")` 且非普通函数 ⇒ `path.invoke(fresh_view, config=config)` 或单参（沿 `_accepts_config` 判别）· 普通函数路径零变化）② 新增 `_acall_route_function(path, fresh_view, config)`（async 判别序：鸭子且有 `.ainvoke` ⇒ `await` → async callable（`is_async_callable` 上游 `:528-536` 对位）/ 返回 awaitable ⇒ `await` → 同步 callable / 鸭子 `.invoke` 直调（事件循环内 · FR-003））· fresh 读 `local_read(..., fresh=True)` :166 / `resolve_route_result` :223-275 全复用 · 零 langchain import ⇒ FR-032 · FR-033 · FR-034 · I-29 · I-30 · I-31 ⇒ SC-008
- [X] T053 [US6] L2 接线：`src/freegraph/runtime/_async_loop.py` 路由求值阶段改用 `_acall_route_function`（⚠️ 热链 T048→T053 · 条件边求值正确 await · 每边一次求值 / fresh 读保留）⇒ FR-033 · I-30 ⇒ SC-008
- [X] T054 [US6] 差分场景组（D-18）追加至 `tests/differential/test_b30f1_async_parity.py`：条件边 `path` 矩阵（sync / async callable / 鸭子 Runnable × sync / async 路径）路由 / 求值次数 / fresh 读 / 失败信号对拍；判词登记（依赖 T052/T053）（依赖 T052/T053）⇒ FR-042 · SC-008 · SC-011

**Checkpoint**: US6 独立可验收 —— B8F1 余量销账 · D-18 判词登记。

---

## Phase 9: User Story 7 - 零负担 / 零回归 / 零依赖（只用同步 API 的用户视角）（Priority: P1 · 跨切面终验门 · 有意置后于 P2 之后）

**Goal**: 同步面逐字不变 · 零依赖 / 零出站 / 零 env · `target.py` 零改动 · G1–G30
全绿 · 契约修订全链条绿。

**Independent Test**: 全量既有测试零改动通过 + 红线扫描 + 门禁绿 + 快照核对。

- [X] T055 [P] [US7] 红线守卫测试（G30 署名头）于 `tests/facade/test_b30f1_async_redlines.py`：① `dependencies == []` + 零新 extra（`[otlp]` 唯一）② `src/freegraph/**` 第三方 import AST 扫描（禁 `langchain*` / `langgraph*` / `langsmith` / `anyio` / `aiosqlite` / `asyncpg` / `aiofiles` / `httpx`）③ 库内零 `asyncio.run` / 零 `new_event_loop` / 零 `threading.Thread(`（`asyncio.to_thread` 白名单）（I-5）④ `AsyncGraphRunStream` / `NodeCancelledError` / `AsyncSqliteSaver` / `AsyncSqliteStore` 公开面存在且包导出正确 ⑤ 零出站（默认路径 socket 监测）（I-38）⇒ FR-038 · FR-039 · FR-044 · SC-010
- [X] T056 [US7] 同步零回归 + D-22：① 追加 D-22（同步面零回归快照对拍：`stream` / `stream_events` / `invoke` 既有信封与序列逐字不变）至 `tests/differential/test_b30f1_async_parity.py`（差分追加链尾段）② 全量回归 `.venv/bin/python -m pytest tests/ -q` ⇒ ≥ **3922 passed / 21 skipped** 且零回退（对照基线）③ `git diff --stat harness/demo/target.py` == 空 ④ 既有测试断言「只增不改」核对（拆分而不删）⇒ FR-013 · FR-040 · FR-042 · I-38 ⇒ SC-002 · SC-010 · SC-011
- [X] T057 [US7] 门禁与计数核对：① 跑 G1–G30 门禁（`harness/scripts/gates/` 全量 · 含 G2/G25/G27/G28/G24/G30）② 计数断言：`runtime.__all__ == 32` · 门面 `graph.__all__ == 11` · `observability.__all__ == 8` · `contracts.__all__ == 52` · `persistence.__all__ == 8` ③ `pyproject.toml` `dependencies == []` ④ 零 env 扫描（G24）⇒ FR-038 · FR-039 · FR-041 · SC-009 · SC-010

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: 边缘语义矩阵 · 差分判词核对 · 销账注记 · 验收 + 追认签署 · 全量终验

- [X] T058 [P] 边缘语义矩阵测试（WP-6 · data-model 边缘 13 条 · G30 署名头）于 `tests/runtime/test_b30f1_async_edge.py`：调用方取消（cancel 宿主 task）· 嵌套取消（兄弟失败 vs 用户自抛并存）· 超时竞态（run/idle 同时到期）· 超时后无残留 · `alist` 中途放弃 · Sqlite 并发（async `to_thread` 与同步交错）· 空/零节点图与 Send 到 END · 递归上限 · checkpoint 缺失/陈旧 · resume 幂等 · contextvars 泄漏 · `stream(mode="tasks")` 不内联描述符 ⇒ FR-007 · FR-037 · SC-003 · SC-004 · SC-009
- [X] T059 [P] `harness/verification/B30F1/acceptance.py`（A1…A10 · B29F1 `GATES` 结构：`(gid, title, pytest-selectors)` 表 + `_run_pytest` subprocess + `--fast` + exit codes）：A1 `ainvoke` 等价 · A2 流式 / 事件投影 · A3 并发 / 取消 / 失败语义 · A4 超时 GAP-1 · A5 checkpointer + 状态时间旅行 · A6 Store 全套 · A7 子图 / 跨层 / fan-out · A8 条件边 · A9 上下文 / 可观测 / 注入 · A10 零依赖 / 零回归 / 门禁 ⇒ FR-043 · SC-010 · SC-012
- [X] T060 [P] `harness/verification/B30F1/manual-verification.md` 五段式（§1 环境 / §2 步骤（含 fake 轮 + **§2.5 真实模型轮「不适用」显式登记**——async 运行时无模型依赖 · B29F1 先例 · MUST NOT 静默择一）/ §3 实际输出转录 / §4 结论（A1…A10 判词 + RED-1…RED-7 处置登记 + Q1–Q5 / IC-1–IC-3 裁决记录 + X-06/X-07 结构性登记留档）/ §5 遗留问题）+ 宪法 v1.11.0 扫描清单**沙箱实测**列全 + **一次追认签署**（契约修订 + 新符号 + `Runtime.heartbeat` + X-06/X-07 · 未签署前 MUST NOT 合入）⇒ FR-043 · SC-012
- [X] T061 [P] COMPAT 销账注记全批（**拆分而不删** · FR-043）：`COMPAT.md` B30F1 行（:62）交付销账 · 步 28（:113）销账 · 承接行 15 处按不重复销账口径更新（B2F1 / B8F1 / B8F2 / B12F1 / B14F1 / B15F1 / B16F1 / B11F1 / B27F1 / B9F1 / B10F1 / B29F1 / B31F1 / B28F1 / B7F2）+ 机读段状态同步（T012 已加行 ⇒ 本任务核对销账措辞）；承接 spec 增量节（`specs/b2f1-contracts-protocols/` FR-201 销账 · `specs/b7f3-invoke-full-state/` X-7 注记 · 各承接 spec 注记）；`specs/b25f1-final-acceptance/` 承接注记（终验覆盖面清单：async 最终 API 面 + 验收资产 A1…A10 + 差分 D-01…D-22）⇒ FR-043 · SC-013 · SC-014
- [X] T062 quickstart 验证与预算回填：quickstart.md §0…§10 逐条冒烟通过（含红线快查命令）· 行数预算实测回填本文件「行数预算」节（实现 / 测试 / 文档与注记 实测行）· 若在实施中发现上游行为新证据（PR 探针结果）⇒ 回填 research.md 探针台账对应行 ⇒ SC-011 · SC-012
- [X] T063 终验：① 全量回归零回退（`pytest tests/ -q` ≥ 3922 passed / 21 skipped）② `pytest tests/differential/ -k b30f1 -q` D-01…D-22 全过（或上游缺席 skip · 判词完整登记）③ `acceptance.py` A1…A10 全 PASS ④ 契约层 50→52 / persistence 6→8 / 机读段 / 门面快照核对（预期零变化）全链条绿 ⑤ `runtime.__all__ == 32` · 门面 11 · `dependencies == []` · `target.py` diff == 0 · G1–G30 全绿 ⑥ plan.md「完成判据」八项逐条可勾 ⇒ FR-043 · SC-010 · SC-012 · SC-013 · SC-014

**Checkpoint**: 完成判据八项（plan.md「完成判据」节）逐条可勾。

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 无依赖 · 立即可跑
- **Foundational (Phase 2)**: 依赖 Setup · **阻塞全部故事**（契约载体 + 门禁链条 + 快照）
- **User Stories (Phase 3–9)**: 依赖 Foundational；故事间依赖见下
- **Polish (Phase 10)**: 依赖全部故事完成

### User Story Dependencies

- **US1 `ainvoke` (P1)**: Foundational 后开工 · 无故事间依赖（**MVP**）
- **US2 超时 / 取消 (P1)**: 依赖 US1（`_async_retry.py` / `_async_loop.py` 热文件串行）
- **US3 持久化 / Store / 状态 (P1)**: 依赖 Foundational（契约成员 T006）；`_stategraph.py`
  链在 T025 之后（T037）；与 US2 / US4 可并行准备（文件不同）
- **US4 流式 (P2)**: 依赖 US1（`_async_loop.py` astream tick · T041 在 T026 之后）+
  T007（`AsyncGraphRunStream`）；`_stategraph.py` 链在 T037 之后（T042）
- **US5 子图 / 跨层 / fan-out (P2)**: 依赖 US1 + US4（stream 扇出 · T047 依赖 T042）+
  T048 在 T041 之后
- **US6 条件边 (P2)**: 依赖 US1（`_async_loop.py` 路由求值 · T053 在 T048 之后）·
  T052 与 T051 可并行（不同文件）
- **US7 红线 (P1)**: 依赖全部实现故事（T055 可提前写；T056 需实现全落地）

### 热文件串行链（MUST 遵守 · 同文件修改不并行）

```text
contracts/*:                    T006 / T007 / T008 / T009（不同文件可并行）→ T010 → T011 / T012 / T013
runtime/_async_concurrency.py:  T018
runtime/_async_retry.py:        T019 → T025
runtime/_async_loop.py:         T020 → T026 → T041 → T048 → T053
_stategraph.py:                 T021 → T025 → T037 → T042 → T043 → T047
runtime/_routing.py:            T052
runtime/_time_travel.py:        T036
runtime/_execution_info.py:     T025（心跳 contextvar 加性）
persistence/memory.py:          T032
persistence/sqlite.py:          T033（SqliteSaver 十法 async）
persistence/store.py:           T034（InMemoryStore 六法 async）
persistence/sqlite_store.py:    T034（SqliteStore 六法 async）
persistence/aio.py:             T035（独立同名子类 · 依赖 T033/T034）
persistence/__init__.py:        T035（依赖 T033/T034）
tests/facade/test_b30f1_async_facade.py: T017 → T031 → T040（追加式）
tests/differential/test_b30f1_async_parity.py: T022 → T027 → T038 → T044 → T049 → T054 → T056（追加式）
COMPAT.md:                      T012 → T061
```

### Within Each User Story

- 红测试（TDD）**MUST 先写先红**，实现后转绿
- 引擎 / 模块（新文件）先于接线（热文件）
- 实现先于差分（差分依赖运行期行为）
- RED 处置任务紧随触发它的实现任务

### Parallel Opportunities

- Phase 2：T004 / T005 / T006 / T007 / T008 / T009 六文件并行 → T010 → T011 ∥ T012 ∥ T013 → T014
- Phase 3（US1）：T015 / T016 / T017 三红测试文件并行 → T018 ∥ T019 → T020 → T021 → T022 → T023
- Phase 4（US2）：T024 → T025 → T026 → T027 → T028（同文件串行）
- Phase 5（US3）：T029 / T030 / T031 并行；T032 / T033 / T034 / T036 可并行（不同文件）→ T035 ∥ T037 → T038 → T039
- Phase 6（US4）：T041 → T042 → T043 → T044
- Phase 7（US5）：T046 [P] → T047 ∥ T048（不同文件）→ T049 → T050
- Phase 8（US6）：T051 ∥ T052 → T053 → T054
- Phase 9（US7）：T055 ∥ T056 → T057
- Phase 10：T058 / T059 / T060 / T061 / T062 可并行 → T063 终验

---

## Parallel Example: Phase 2 Foundational

```bash
# 六个文件并行（互不依赖）：
Task: "T004 冻结面负向守卫 in tests/runtime/test_b30f1_freeze_guards.py"
Task: "T005 契约层红测试 in tests/contracts/test_b30f1_contracts.py"
Task: "T006 协议扩展 in src/freegraph/contracts/protocols.py"
Task: "T007 AsyncGraphRunStream in src/freegraph/contracts/run_stream.py"
Task: "T008 NodeCancelledError in src/freegraph/contracts/errors.py"
Task: "T009 Runtime.heartbeat in src/freegraph/contracts/runtime.py"

# T010 登记完成后，三任务并行：
Task: "T011 manifest + parser + backstop 链"
Task: "T012 COMPAT 机读段 + 矩阵注记"
Task: "T013 门面快照核对 + 冻结断言加性更新"
```

## Parallel Example: User Story 1

```bash
# 红测试先行（依赖 T006/T007/T009 契约载体）：
Task: "T015 并发红测试 in tests/runtime/test_b30f1_async_concurrency.py"
Task: "T016 重试红测试 in tests/runtime/test_b30f1_async_retry.py"
Task: "T017 门面/上下文红测试 in tests/facade/test_b30f1_async_facade.py + tests/runtime/test_b30f1_async_context.py"
# 实现（不同文件并行 → 热文件串行）：
Task: "T018 _async_concurrency.py"
Task: "T019 _async_retry.py"
Task: "T020 _async_loop.py"
Task: "T021 _stategraph.py ainvoke"
```

## Parallel Example: User Story 3 / User Story 5

```bash
# US3（不同文件可并行）：
Task: "T029 saver 红测试 in tests/persistence/test_b30f1_async_saver.py"
Task: "T030 store 红测试 in tests/persistence/test_b30f1_async_store.py"
Task: "T032 memory.py MemorySaver async in src/freegraph/persistence/memory.py"
Task: "T033 sqlite.py SqliteSaver async in src/freegraph/persistence/sqlite.py"
Task: "T034 store.py / sqlite_store.py async in src/freegraph/persistence/store.py + sqlite_store.py"
Task: "T036 _time_travel.py abulk in src/freegraph/runtime/_time_travel.py"
# T033 / T034 完成后：
Task: "T035 aio.py 独立同名子类 + __init__ 登记 in src/freegraph/persistence/aio.py"

# US5（不同文件可并行）：
Task: "T047 _stategraph.py async subgraph runner"
Task: "T048 _async_loop.py PARENT/跨层 map/fan-out/defer"
```

---

## Implementation Strategy

### MVP First（User Story 1 Only）

1. Complete Phase 1: Setup（基线确认 + 对照侧 + 注册表核对）
2. Complete Phase 2: Foundational（**CRITICAL** —— 契约载体 + 门禁链条 + 快照）
3. Complete Phase 3: User Story 1（async 内核 + `ainvoke`）
4. **STOP and VALIDATE**: quickstart §4 场景 A + 差分 D-01…D-03 / D-20 独立验证
5. 继续 US2 → US3（P1）→ US4 → US5 → US6（P2）→ US7 → Polish

### Incremental Delivery

1. Foundational → 契约层 52 符号 + 门禁全链条绿 + 门面快照核对（预期零变化）
2. + US1（`ainvoke` 等价）→ + US2（超时 / 取消 GAP-1）→ + US3（持久化 / Store /
   状态时间旅行）= **P1 全交付**（MVP + GAP-1 + B14F1/B15F1/B16F1/B31F1 余量销账）
3. + US4（流式 / 事件投影）→ + US5（子图 / 跨层 / fan-out GAP-3）→ + US6（条件边
   B8F1 余量）= **P2 交付**（v1 全部 async 承接余量闭合）
4. + US7（红线守卫 + 零回归）→ + Polish（边缘矩阵 + 验收 + 追认 + 销账）= 完成判据

### Parallel Team Strategy

单线实施为主（COMPAT §4「一人一条线」）；若多人：Foundational 后 US3（persistence
新文件）可与 US1 并行；US2/US4/US5/US6 因共享 `_async_loop.py` / `_stategraph.py`
**MUST 遵守上方热文件串行链**。

---

## Notes

- [P] 任务 = 不同文件 + 无未完成依赖；**热文件串行链为硬约束**
- [Story] 标签仅用户故事阶段；Setup / Foundational / Polish 无标签
- 红测试 MUST 先红（RED-5）；RED-1…RED-7 MUST 按「拆分而不删 + 判据只可更严」处置（RED-3 为
  「核对预期零变化」）；
  KEEP-1…KEEP-7 MUST 保持绿；**MUST NOT** 写永久红的 CI
- 每条任务行尾追溯标注（⇒ FR / SC / I / D）为宪法 v1.11.0 判据级覆盖载体
- 新文件（`_async_concurrency.py` / `_async_retry.py` / `_async_loop.py` /
  `persistence/aio.py` / 各测试文件）MUST 带 G30 署名头
  （`# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph`）
- 零依赖红线：实现只用标准库（`asyncio` / `inspect` / `contextvars` / `time` /
  `random` / `threading` / `sqlite3` / `dataclasses` / `warnings`）；MUST NOT 引入
  `anyio` / `aiosqlite` / `anyio` 等
- 异步工程纪律：库内零 `asyncio.run` / 零事件循环另建 / 零后台线程（`asyncio.to_thread`
  仅 Q4 裁决的 SQLite 卸载）；每用例结束断言零悬挂 task / 零未 await 协程
- Q5=A（STRICTER）判词登记义务：D-03 的判词 MUST 写明「freegraph 确定性口径 vs 上游
  FIRST_COMPLETED 不确定」的依据（P-25 裁决留档）
- 契约修订 + **一次追认**（T060 签署）——未签署前 MUST NOT 合入（v1.18.x）
- 提交纪律：每任务或逻辑组一提交；Checkpoint 处停下独立验证
- Avoid: 模糊任务、同文件冲突、破坏故事独立性的跨故事依赖
- **决策留档**（spec Clarifications · 2026-12-17）：Q1=A（heartbeat 补交）· Q2=A
  （native-asyncio）· Q3=A（契约面与符号）· Q4=A（独立同名类 + `to_thread`）·
  Q5=A（确定性 STRICTER）；结构登记 X-06（AsyncGraphRunStream 不复制 StreamMux）·
  X-07（轮次结构 copy-adapt）