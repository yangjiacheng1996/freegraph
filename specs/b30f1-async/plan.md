# Implementation Plan: B30F1 · async 全套（异步节点 / 异步调度 / 异步 checkpointer + store / 异步流式 · GAP-3 · GAP-1 计时强制）

**Branch**: `b30f1-async` | **Date**: 2026-12-17 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/b30f1-async/spec.md`
（含 clarify 轮 Q1–Q5 裁决 + 本 plan 轮双侧勘察台账：freegraph 同步架构 14 点 +
上游 `langgraph 1.2.11` async API 15 点 · 详见 research.md 勘察节）

## Summary

交付上游 `langgraph 1.2.11` 异步执行面的零依赖等价物，并一次性闭合全仓库 v1 async
承接余量（COMPAT 串行步 28 · v1 最后一个 runtime feature）。

**技术路线（本 plan 的核心裁决 · research R-1…R-12）**：执行内核 = **native-asyncio
三新私有模块**（L2 `runtime/_async_concurrency.py` / `_async_retry.py` /
`_async_loop.py` · Q2=A）——轮次/循环阶段结构**照抄同步母版 copy-adapt**，通道/归约/
触发/路由纯函数、`_first_error`/`attach_failure_notes`/`_collect_interrupts` 确定性
选择函数、fan-out 账本、defer 门、v2 信封构造器**全部直接复用（同步侧零改动）**；
失败语义 = **Q5=A 确定性口径**（首败取消兄弟 → 等待全部收尾 → 复用同步同一选择函数）；
超时 = 上游 `_arun_with_timeout` 逐字对位（进度账本 + 双 watchdog + writes 清除 +
`NodeTimeoutError`）+ `cancelling()` 判别（`NodeCancelledError`）；门面 = `CompiledGraph`
**+8 async 方法**（L3 additive · `ainvoke` / `astream`(+tagged) / `astream_events` /
状态四法）；`AsyncGraphRunStream` = L1 新符号（公开面照抄上游 · 内部 = freegraph
GraphRunStream 缓冲泵异步对位 · 不引 StreamMux）；持久化 = `Checkpointer` 协议 +恰十法 /
`Store` +六法（纯抽象风格不变）· `MemorySaver` / `InMemoryStore` 直接委托实现 ·
**`AsyncSqliteSaver` / `AsyncSqliteStore` 新独立同名类**（Q4=A · `persistence/aio.py` ·
`asyncio.to_thread` 卸载 · X-02）；`Runtime` +`heartbeat` 第 6 字段（Q1=A）；条件边 =
`_routing.py` additive（同步鸭子 `Runnable` + async 求值 · B8F1 余量销账）。
契约层 50→**52** · persistence 6→**8** · runtime 32 / 门面 11 不变 · 一次追认。

## Technical Context

**Language/Version**: Python 3.11（`.venv` · 仓库既有 · typing 构件上限 3.11 纪律 ·
`asyncio` 语义按 ≥3.11：`create_task` 上下文复制 / `Task.cancelling()` / `TaskGroup` 可用）

**Primary Dependencies**: 零依赖（`dependencies == []` · FR-038 · G3 门禁照旧）；
对照侧 = `langgraph` 1.2.11（仅 `tests/differential/` 用 · 缺席即 skip）；新用到标准库：
`asyncio` / `inspect` / `contextvars`（既有）/ `time` / `random`（seam 对位）

**Storage**: 无新增存储形态（checkpointer 载荷零变更；`AsyncSqliteSaver` /
`AsyncSqliteStore` 复用既有单连接 + `threading.Lock` + WAL 模型 · `asyncio.to_thread`
卸载 · 禁 `aiosqlite`）

**Testing**: pytest（`tests/` 全量回归 + `tests/differential/test_b30f1_*` 差分 +
`tests/runtime/` 异步内核单元 + `tests/persistence/` async 逐法）；验收 =
`harness/verification/B30F1/`（五段式 + 沙箱实测）

**Target Platform**: Linux（CI 全量档 · G28 断网档）+ 本地开发机；Windows 档不新增
（asyncio 行为跨平台一致 · 既有 Windows 分支档守卫不动）

**Project Type**: 图运行内核库（L1 契约 + L2 执行内核 + L3 门面 + L4 持久化）

**Performance Goals**: 无新增性能指标；async 路径为**新增面**（同步热路径零变化）；
`max_concurrency` 语义与同步 `_resolve_cap` 同款（缺省 `min(32, cpu+4)`）

**Constraints**: 零出站 / 零 env / 零依赖变化；同步面与冻结数据类**逐字不破**（FR-040 ·
Green Baseline 对照）；库内零 `asyncio.run` / 零另建事件循环 / 零后台线程（SQLite
`to_thread` 卸载为 Q4 裁决的具名例外）；TDD 先红后绿；差分纪律照旧（上游缺席 ⇒ skip）；
契约修订 + 一次追认（未追认前 MUST NOT 合入）

**Scale/Scope**: 建议 ~3,000–5,000 行（实现 / 测试 / 契约文档）· 6–10 人日（建议值 ·
立项核实）；MUST NOT 削减判据换行数

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原则 | 判定 | 依据 |
|---|---|---|
| I 零 LangSmith / 零出站 | ✅ | 零新依赖 / 零网络 / 零 env；async API 不监听端口（FR-039 · G27/G28 照旧） |
| II 内核纯净 | ✅ | 仅标准库（`asyncio` / `inspect` / `contextvars`）；鸭子类型对位上游 `RunnableCallable` / `is_async_callable`（X-01 · 不引 langchain-core） |
| III 验收契约 | ✅ | `harness/demo/target.py` 零改动（FR-044 · diff == 0 断言）；同步 API 签名零变化 |
| IV 可诊断性 | ✅ | async 任务 / span / `ExecutionInfo` / `node_attempt` 全链保持（FR-036/FR-037）；异常原对象不包装（同步 `_worker` 先例对位）；`NodeCancelledError` / `NodeTimeoutError` 可溯源 |
| V 人工验收 | ✅ | `harness/verification/B30F1/` 五段式 + 扫描清单沙箱实测（FR-043） |
| VI 规格驱动 | ✅ | spec（Q1–Q5 全裁决）→ plan → tasks；SC-001…SC-014 ↔ WP ↔ D-01…D-22 映射见 Verification Plan |
| VII 职责边界 | ✅ | L1 契约（protocols +23 成员 / +2 符号 / Runtime +1 字段）· L2 三个新私有模块 · L3 门面 additive · L4 `persistence/aio.py`（目录条目自动命中 · 无新注册表条目 · 单元内 import 沿既有先例） |
| VIII 证据纪律 | ✅ | 全部行为断言带「版本 + 路径:行号」（spec P-01…P-28 + 本 plan 双侧勘察台账）；行为断言的运行时实测 = tasks 轮探针清单（research.md §探针台账 · 不静默） |
| IX 许可证红线 | ✅ | 零新依赖 ⇒ 白名单面零变化 |
| X 文档合规 | ✅ | `THIRD_PARTY_NOTICES` 不变；新文件带 G30 署名头；COMPAT 行 / 机读段同批销账（WP-7） |
| XI 上游优先 | ✅ | **SAME 主调**（P-01…P-28 · 偏离仅 X-01…X-05 全部登记 + 本 plan 新增结构性登记 X-06/X-07）；Q1–Q5 全裁决；签名逐字冻结走契约修订 |
| XII 最优设计 | ✅ | 确定性选择函数**复用同步同一实现**（不造第二套失败语义）· fan-out 账本 / defer 门 / v2 信封 / `StreamSession` 全复用（不造第二载体）· `AsyncSqliteSaver` 继承同步类薄包装（不复制连接管理）· async 任务调用 = 单次调用 + awaitable 检查（不造插件体系） |

### 登记项（**plan 阶段必须如实登记**）

1. **X-01…X-05**（spec 偏离登记承接）：零依赖鸭子降级（X-01）/ SQLite `to_thread`
   卸载（X-02 · 类形态照抄上游）/ idle 刷新信号无 callback 对位（X-03）/
   `aget_graph` 族不公开（X-04）/ async OTLP 与控制面等能力边界（X-05）。
2. **X-06（本 plan 新增 · 结构性 DIFF）**：`AsyncGraphRunStream` 内部结构 = freegraph
   `GraphRunStream` 缓冲泵的异步对位（调用方驱动 · 单消费者 · 惰性），**不复制**上游
   `StreamMux` / `StreamChannel` 多路复用器——freegraph v1 无 `transformers` / 控制面
   消费方（B8F2 边界 · X-05），StreamMux 无消费者 ⇒ 复制即死代码；**可观察面**
   （await 取得 / async 上下文管理 / `__aiter__` / `values` 单消费者异步迭代器 / `messages` 与
   `subgraphs` 恒空异步迭代器 / `extensions` 空 Mapping / 协程 `output()` / `interrupted()` /
   `interrupts()` / 单消费者 `RuntimeError`）与上游逐字对齐 · D-09 对拍钉死。
3. **X-07（本 plan 新增 · 结构性 DIFF）**：async 轮次/循环阶段结构 = 同步母版
   copy-adapt（**不复制**上游 `_algo.py` 预拆分共享架构）——freegraph 同步侧
   `_run_round`（superstep.py:1661-2321）为单体同步函数，重构成「纯规划 + 执行」拆分
   会触碰已冻结同步行为面（FR-040 红线）⇒ 复制 async 版 + **纯函数最大化复用**
   （选择 / 信封 / 账本 / 门控全复用）+ D-01/D-22 双跑对拍作漂移守卫。
4. **B2F1 FR-201 销账**：async 契约唯一 owner 义务全量兑现（十法 / `abatch` /
   `CompiledGraph` 七法——另补 `astream_events` / `aget_state_history` /
   `abulk_update_state` 三法超出 FR-201 最小集 = spec Q3=A 裁定）· `Checkpointer` /
   `Store` / `CompiledGraph` 协议成员变更 = 契约修订 + 追认。
5. **B8F1 / B8F2 / B12F1 / B14F1 / B15F1 / B16F1 / B11F1(GAP-3) / B27F1(W4) /
   B9F1 / B10F1 / B29F1(计时强制) / B31F1(义务 #13) / B28F1(defer×async) / B7F2
   (cache async 路径) 承接余量**：全部由本 feature 销账（WP-7 落 COMPAT 与承接行 ·
   不重复销账口径）。
6. **X-7 注记更新（B7F3 承接）**：`Runtime` +`heartbeat`（Q1=A · 上游实证 heartbeat 为
   免费 no-op 缺省能力 · 「付费专用」前提不成立）；`server_info` / `control` 维持不
   交付；`tests/facade/test_runtime_fields.py` 冻结断言加性更新（拆分而不删）。
7. **`messages` mode 零发射点**：同步 `_STREAM_MODES` 含 `messages` 但主循环无发射点
   （勘察 §6）⇒ async 对位**保持同款**（不造发射点 · D-08 对拍同步即 SAME）。

### 质量门禁 5 合规执行

人工验证记录落 `harness/verification/B30F1/manual-verification.md`（五段式 + 沙箱实测
清单 · 宪法 v1.11.0）；零出站证据按 G27 口径；`acceptance.py` 一键验收（A1…A10 对应
SC 分组）。

### 设计后复核（Phase 1 后）

见文末「Post-Design Constitution Re-Check」——全部通过（无新增违规）。

## Project Structure

### Documentation (this feature)

```text
specs/b30f1-async/
├── plan.md              # 本文件
├── research.md          # Phase 0（R-1…R-12 决策 + 双侧勘察台账 + 探针台账）
├── data-model.md        # Phase 1（新实体 · 协议成员 · 状态迁移 · 冻结面 F-1…F-14）
├── quickstart.md        # Phase 1（验证指南）
├── contracts/
│   ├── async-api-contract.md   # 冻结签名（CompiledGraph +8 / Checkpointer +10 /
│   │                           #   Store +6 / AsyncGraphRunStream 面 / 不变量 I-1…I-18）
│   └── upstream-parity.md      # P-01…P-28 契约级副本 + X-01…X-07 + 探针清单
└── tasks.md             # Phase 2（/speckit.tasks 产出 · 非本命令）
```

### Source Code (repository root)

```text
src/freegraph/
├── contracts/
│   ├── protocols.py                 # L1：Checkpointer +恰十法 async 成员 ·
│   │                                #     Store +abatch +5 便捷法 · CompiledGraph +7 async 法
│   │                                #     （纯抽象风格不变 · 签名逐字对位上游 · :147-149/:259
│   │                                #     「归 B30F1」注记销账）
│   ├── run_stream.py                # L1：+AsyncGraphRunStream（X-06 结构 · 公开面照抄上游）
│   ├── errors.py                    # L1：+NodeCancelledError(FreegraphError)（上游 errors.py:168 对位）
│   ├── runtime.py                   # L1：Runtime +heartbeat 第 6 字段（缺省 _no_op_heartbeat ·
│   │                                #     上游 runtime.py:110,209 对位 · X-7 注记更新）
│   └── __init__.py                  # __all__ 50→52 + 「B30F1 增量」bucket + 计数订正
├── _stategraph.py                   # L3：CompiledGraph +8 async 方法（ainvoke / astream /
│   │                                #     astream_events / aget_state / aget_state_history /
│   │                                #     aupdate_state / abulk_update_state + 内部
│   │                                #     _astream_main_loop / _astream_main_loop_tagged）·
│   │                                #     _make_async_subgraph_runner（W4 镜像）·
│   │                                #     _aggregate_subgraph_states async 变体
├── runtime/
│   ├── _async_concurrency.py        # L2 新私有：arun_tasks_concurrently（asyncio.Task +
│   │                                #     Semaphore cap · Q5 确定性收敛 · _aworker 任务级绑定）
│   ├── _async_retry.py              # L2 新私有：arun_with_retry + _arun_with_timeout +
│   │                                #     进度账本（idle/4 限速 touch）+ _is_user_raised_cancelled
│   │                                #     + _asleep/_uniform seam + heartbeat 绑定
│   ├── _async_loop.py               # L2 新私有：arun_graph / arun_round / astream tick
│   │                                #     （同步母版 copy-adapt · 纯函数复用 · 任务调用
│   │                                #     = 单次调用 + awaitable 检查）
│   ├── _routing.py                  # L2：+_acall_route_function（async 路径 · .ainvoke 优先）·
│   │                                #     call_route_function 扩展同步鸭子 Runnable（B8F1 余量）
│   ├── _time_travel.py              # L2：+abulk_update_state async 镜像（经 saver a* 法 · FR-017）
│   ├── _execution_info.py           # L2 additive：+_HEARTBEAT contextvar + bind_heartbeat /
│   │                                #     get_heartbeat（仿 _EXECUTION_INFO / _NODE_ERROR 先例 ·
│   │                                #     R-9 心跳注入通道 · 默认 no-op）
│   └── __init__.py                  # 零代码改动（__all__ 32 不变 · 新模块下划线私有）
└── persistence/
    ├── memory.py                    # L4：MemorySaver +十法 async（直接委托同步法 · 上游
    │                                #     InMemorySaver 同款 · 自研三法同款补齐 · X-09 对位）
    ├── sqlite.py                    # L4：SqliteSaver +十法 async（IC-1 裁决 A：同步类亦承载 ·
    │                                #     to_thread 委托 · 保住 isinstance(..., Checkpointer)
    │                                #     与 compile(checkpointer=SqliteSaver(...)) 零破坏）
    ├── store.py                     # L4：InMemoryStore +六法 async（复用 _prepare_ops 等纯
    │                                #     helper · embedding 同步鸭子 to_thread 卸载）
    ├── sqlite_store.py              # L4：SqliteStore +六法 async（IC-1 裁决 A：同步类亦承载 ·
    │                                #     to_thread 委托 · abatch → to_thread(self.batch)）
    ├── aio.py                       # L4 新文件：AsyncSqliteSaver(SqliteSaver) /
    │                                #     AsyncSqliteStore(SqliteStore) 独立同名子类（Q4=A ·
    │                                #     继承同步类 async 十法/六法 · from_conn_string async 对位）
    └── __init__.py                  # __all__ 6→8（+AsyncSqliteSaver +AsyncSqliteStore）

tests/
├── differential/
│   └── test_b30f1_async_parity.py       # D-01…D-22（上游缺席 ⇒ skip · conftest.py:9-13 纪律）
├── contracts/
│   └── test_b30f1_contracts.py          # 契约层 +2 符号 + 协议成员 +23 红测试（G2：仅 import
│                                        #   freegraph.contracts）
├── runtime/
│   ├── test_b30f1_freeze_guards.py      # 冻结面负向守卫（恒绿 · G2 纪律 · B28F1/B29F1 先例）
│   ├── test_b30f1_async_concurrency.py  # 并发上限 / Q5 确定性 / 取消收敛 / 零悬挂
│   ├── test_b30f1_async_retry.py        # 重试引擎（seam / 时钟重置 / 直通 / node_attempt）
│   ├── test_b30f1_async_timeout.py      # run/idle/refresh_on / Send.timeout / 残留断言
│   ├── test_b30f1_async_cancel.py       # cancelling() 判别 / NodeCancelledError / 框架取消
│   ├── test_b30f1_async_context.py      # contextvars 传播 / scratchpad 隔离 / span 关联
│   ├── test_b30f1_async_subgraph.py     # 两形态 / ns / saver 继承 / 跨层 map / PARENT
│   └── test_b30f1_async_routing.py      # 条件边矩阵（鸭子 / async / 同步 × 两路径）
├── persistence/
│   ├── test_b30f1_async_saver.py        # MemorySaver / AsyncSqliteSaver 十法逐法 + spy
│   └── test_b30f1_async_store.py        # InMemoryStore / AsyncSqliteStore 六法逐法
└── facade/
    ├── test_b30f1_async_facade.py       # ainvoke/astream/astream_events/状态四法 + AsyncGraphRunStream
    └── （既有 test_api_snapshot.py / test_runtime_fields.py 加性更新 · 拆分而不删）

harness/verification/B30F1/
├── acceptance.py                     # 一键验收（A1…A10 · B29F1 GATES 结构）
└── manual-verification.md            # 五段式 + 沙箱实测清单 + 追认签署

文档注记（增量 · 拆分而不删 · WP-7 清单）:
COMPAT.md（B30F1 行 :62 · 步 28 :113 · 承接行 B2F1/B8F1/B8F2/B12F1/B14F1/B15F1/
B16F1/B11F1/B27F1/B9F1/B10F1/B29F1/B31F1/B28F1/B7F2/B25F1 + 机读段）·
specs/b2f1-contracts-protocols/（FR-201 销账）· specs/b7f3-invoke-full-state/（X-7 注记）·
specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt（再生）·
specs/b3f1-scaffold-ci-gates/contracts/（零改动核对 · 目录条目自动命中）
```

**Structure Decision**: 全部改动落在既有分层（L1 契约 +2 符号 +23 协议成员 +1 字段 /
L2 三个新私有模块 + 四处 additive / L3 门面 additive / L4 一个新文件 + 两处 additive）；
`runtime.__all__` 32 与门面 11 **零变化**（先例链：新载体进契约层与 persistence · 新执行
模块下划线私有）；层注册表**零新条目**（`runtime/` → L2、`persistence/` → L4 目录条目
自动命中 · G25）；差分单文件（B28F1/B29F1 骨架）；冻结面守卫落
`tests/runtime/test_b30f1_freeze_guards.py`（**恒绿** · G2 纪律）。

## Design Decisions（摘要 · 详版见 [research.md](./research.md)）

| # | 决策 | 结论 |
|---|---|---|
| R-1 | async 执行内核落点与共享策略 | L2 三新私有模块（`_async_concurrency` / `_async_retry` / `_async_loop`）· 轮次结构照同步母版 copy-adapt（X-07）· 纯函数/选择函数/账本/门控/信封全复用 · 同步侧零改动 |
| R-2 | 确定性失败语义（Q5=A） | `arun_tasks_concurrently`：asyncio.Task + Semaphore · 首败取消未启动 → **等待全部收尾** → TaskId 序收集 outcomes → **复用同步同一** `_first_error` / `attach_failure_notes` / `_collect_interrupts`（同一函数 = 同一确定性保证） |
| R-3 | async 重试 / 超时引擎 | 上游 `arun_with_retry(:685-838)` / `_arun_with_timeout(:422-517)` 逐字对位：进度账本（monotonic + idle/4 限速 touch）· run/idle 双 watchdog · `asyncio.wait(FIRST_COMPLETED)` · 超时清 writes + cancel + `NodeTimeoutError from exc` · 每 attempt 时钟重置 · `cancelling()==0` 判别（上游 `:315-334`）· `_asleep`/`_uniform` seam · `refresh_on="auto"` 四信号映射 + heartbeat（X-03） |
| R-4 | CompiledGraph 异步门面 | L3 additive +8 方法：`ainvoke`（invoke 异步对位 · 直跑 `arun_graph` 非上游 astream 收敛式——可观察面对齐冻结同步形态）· `astream`（`_astream_main_loop`(+tagged) 异步孪生 · `StreamSession`/信封/排空复用）· `astream_events`（v3-only · def 返回 awaitable · 上游 `:3743-3780` 同形）· 状态四法（经 saver a* 法 · spy 断言 FR-017） |
| R-5 | AsyncGraphRunStream | L1 新符号 · 公开面逐字对位上游（X-06 结构 DIFF）· 调用方驱动泵 + 单消费者 + 惰性 · **投影类型镜像同步 `GraphRunStream`**（`values` 单消费者异步迭代器属性 · `messages`/`subgraphs` 恒空异步迭代器 · `extensions` 空 Mapping · 协程 `output()`/`interrupted()`/`interrupts()` 幂等）· `__aexit__` = abort（上游 `:529-535` 同款） |
| R-6 | Checkpointer async 十法 | 协议 +恰十法（纯抽象风格不变 · 签名逐字）· `MemorySaver` = 直接委托同步法（上游 `InMemorySaver` 实测直调无 executor · 怪癖照抄）· 自研三法（`adelete_for_runs`/`acopy_thread`/`aprune`）同款补齐（FR-015 · 上游未覆写属上游缺口不照抄缺口）· 三法不杜撰 async · **IC-1 裁决 A**：`SqliteSaver` 同步类亦承载十法 async（`to_thread` 委托）——保住 runtime_checkable `isinstance` 与 `compile(checkpointer=SqliteSaver(...))`（FR-040 零破坏） |
| R-7 | AsyncSqliteSaver / AsyncSqliteStore | `persistence/aio.py` 新独立同名子类（Q4=A · 继承 `SqliteSaver` / `SqliteStore` · 继承同步类的 async 十法/六法 · 零逻辑复制 · 单连接+Lock 模型复用）· `alist` = 异步生成器（sync list 物化后逐项产出 · 语义注记登记）· `from_conn_string` async 上下文管理器对位 |
| R-8 | Store async 六法 | 协议 +6（纯抽象）· `InMemoryStore` 直接实现（复用 `_prepare_ops`/`_batch_search` 等纯 helper · embedding 同步鸭子 `to_thread` 卸载 = 上游 run_in_executor 语义对位）· **IC-1 裁决 A**：`SqliteStore` 同步类亦承载六法 async（`abatch` = `to_thread(self.batch)` · 其余五法委托链对位）· `AsyncSqliteStore` 继承之 · 失败信号/`_dedupe_ops` 语义对位（上游 `batch.py:289-335`） |
| R-9 | Runtime.heartbeat | +第 6 字段（缺省 `_no_op_heartbeat` · 上游 `runtime.py:110,209` 对位）· **心跳注入通道 = 私有 contextvar**（IC-2 裁决 A · `runtime/_execution_info.py` +`_HEARTBEAT` / `bind_heartbeat` / `get_heartbeat` · 仿 `_EXECUTION_INFO`/`_NODE_ERROR` 先例）：`_arun_with_timeout` 计时尝试期间 `with bind_heartbeat(scope.touch)`；`_wrap_node_action` 构造 `Runtime` 时读 `get_heartbeat()` 填入（尝试外 no-op）· X-7 注记 + 冻结断言同批（`_FORBIDDEN_FIELDS` 删 `heartbeat` 留 `server_info`/`control`） |
| R-10 | 条件边（B8F1 余量） | `_routing.py` additive：同步路径鸭子 `Runnable`（具 `.invoke` 且非普通函数 ⇒ `.invoke` 调用 · 双参判别沿 `_accepts_config` 规则）· `_acall_route_function`（`.ainvoke` 优先 await → 同步 callable 直调（FR-003）→ awaitable 检查）· 零 langchain import · fresh 读/每边一次求值判据不变 |
| R-11 | 子图 / 中断 / fan-out 镜像 | `_make_async_subgraph_runner`（W4 十项职责镜像 · 双形态）· async 任务调用协议 = 单次调用 + `inspect.isawaitable` 检查（零依赖 `is_async_callable` 对位 · 上游 `:528-536`）· `Command.PARENT` / 跨层 resume map / fan-out 账本全复用 `_ns` / `_fanout` 既有载体（不造第二套）· GAP-3 描述符同一导出公式 |
| R-12 | 契约修订与计数链条 | contracts 50→52 · persistence 6→8 · runtime 32 / 门面 11 不变 · 协议成员 +23 · `public-api.md` manifest 50→52 + `test_architecture.py` 计数同批 · 门面 `public-api-snapshot.txt` 核对（预期**零变化** —— 快照仅覆盖门面 11 符号 · `Runtime` 不导出）· COMPAT 机读段 + **一次追认**（B16F1/B29F1 全链条先例） |

## Work Packages（供 `/speckit.tasks` 展开）

### WP-0 · 负向守卫 + 红测试先行（TDD）

* 冻结面负向断言（**恒绿守卫** · 实现前后均绿）：同步 8 方法签名 / `Span` 11 ·
  `TraceRecord` 14 · `RunConfig` 9 · `PregelTask` 7 · `StateSnapshot` 8 · `StateUpdate` 3 ·
  `Graph`/`Node`/`Edge`/`Command`/`Send`/`TimeoutPolicy` 字段 / `runtime.__all__ == 32` /
  门面 11 / B12F1 确定性口径抽样 / B28F1 defer 门抽样 / checkpointer 载荷形状 /
  sync timeout compile 拒绝文案 / `Send.timeout` 安全网文案；
* 契约红测试：+2 符号存在性 / 协议成员恰十法+六法+七法（当前 ⇒ 红）/
  `Runtime.heartbeat` 字段（当前 ⇒ 红）/ 三法无 async 签名（不杜撰守卫）；
* 行为红测试：I-1…I-38（contracts/async-api-contract.md）按故事分组先写。

### WP-1 · L1 契约层（+2 符号 · +23 协议成员 · +1 字段 · 门禁全链条）

* `contracts/protocols.py`：`Checkpointer` +恰十法（签名逐字对位上游 `:441-719` ·
  `:147-149` 注记销账）· `Store` +`abatch` +5 便捷法（`:259` 注记销账）·
  `CompiledGraph` +7 async 法（additive · 既有八法零改动）；
* `contracts/run_stream.py`：`AsyncGraphRunStream`（X-06 结构 · 公开面逐字）；
* `contracts/errors.py`：`NodeCancelledError(FreegraphError)`（上游 `errors.py:168` 对位）；
* `contracts/runtime.py`：`Runtime` +`heartbeat`（`_no_op_heartbeat` 缺省 · X-7 注记更新）；
* `contracts/__init__.py`：`__all__` 50→52 + bucket + 计数订正；
* `specs/b2f1-contracts-protocols/contracts/public-api.md` manifest 50→52 + `test_architecture.py`
  计数同批；门面 `public-api-snapshot.txt` 核对（预期**零变化** —— 快照仅覆盖门面 11
  符号 · `Runtime` 不导出 · 若自检发现差异按拆分而不删处置）· 矩阵行（B16F1 14 处先例全链条）。

### WP-2 · L4 异步持久化（可与 WP-3 并行）

* `persistence/memory.py`：`MemorySaver` +十法 async（直接委托 · 自研三法补齐 ·
  `alist` 异步生成器）；
* `persistence/sqlite.py`：`SqliteSaver` +十法 async（**IC-1 裁决 A** · `to_thread` 薄包装 ·
  `alist` 物化+异步生成器 · 锁模型复用 —— 保住 `isinstance(SqliteSaver, Checkpointer)` 与
  `compile(checkpointer=SqliteSaver(...))` 同步零破坏）；
* `persistence/sqlite_store.py`：`SqliteStore` +六法 async（**IC-1 裁决 A** · `to_thread`
  委托 · `abatch` → `to_thread(self.batch)` —— 保住 `isinstance(SqliteStore, Store)`）；
* `persistence/aio.py`（新文件 · G30 署名头）：`AsyncSqliteSaver(SqliteSaver)` /
  `AsyncSqliteStore(SqliteStore)` 独立同名子类（Q4=A · 继承同步类 async 十法/六法 ·
  `from_conn_string` async 上下文管理器对位 · 零逻辑复制）；
* `persistence/store.py`：`InMemoryStore` +六法 async（纯 helper 复用 · embedding
  `to_thread`）；
* `persistence/__init__.py`：`__all__` 6→8；
* spy 测试：状态四法经 async saver（FR-017 · 同步法零旁路）。

### WP-3 · L2 异步执行内核（核心 WP）

* `runtime/_async_concurrency.py`：`arun_tasks_concurrently`（Semaphore cap 沿
  `_resolve_cap` · `_aworker` 任务级绑定 with-块 · 首败取消 → 等待全部 → outcomes
  TaskId 序 · 复用 `_first_error`/`attach_failure_notes`/`_collect_interrupts`）；
* `runtime/_async_retry.py`：`arun_with_retry` + `_arun_with_timeout` + 进度账本 +
  `_is_user_raised_cancelled` + seam + heartbeat 绑定（R-3 全项 · 计时尝试期间
  `with bind_heartbeat(scope.touch)`）；
* `runtime/_execution_info.py`（additive）：`_HEARTBEAT` contextvar + `bind_heartbeat` /
  `get_heartbeat`（R-9 心跳注入通道 · 仿 `_EXECUTION_INFO` / `_NODE_ERROR` 先例 · 默认 no-op）；
* `runtime/_async_loop.py`：`arun_graph` / `arun_round` / astream tick（同步母版
  copy-adapt · defer 门/递归上限/中断/resume/`Command`/fan-out 阶段全镜像 · 任务调用
  = 单次调用 + awaitable 检查）；
* `_stategraph.py` `_wrap_node_action`：构造 `Runtime` 时 `heartbeat=get_heartbeat()` 填入
  （R-9）；
* `runtime/_routing.py`：`_acall_route_function` + 同步鸭子 `Runnable`（R-10）；
* `runtime/_time_travel.py`：`abulk_update_state` async 镜像（经 saver a* 法）；
* `runtime/__init__.py`：零代码改动（`__all__` 32 守卫）。

### WP-4 · L3 门面（依赖 WP-1 载体 + WP-3 内核）

* `CompiledGraph` +8 async 方法 + `_astream_main_loop` / `_astream_main_loop_tagged`
  （`StreamSession` / `_v2_envelope` / 子层排空复用）；
* `astream_events`（v3-only 校验 / `**kwargs` 显式 `TypeError` 拒绝 / beta 警告沿同步
  `stream_events:1657-1681` · `AsyncGraphRunStream` 接线）；
* `aget_state` / `aget_state_history`（经 `saver.aget_tuple` / `saver.alist` ·
  `_aggregate_subgraph_states` async 变体）；
* `_make_async_subgraph_runner`（W4 十项职责 · `_build_spec` 双路径接线）+
  `Command.PARENT` / 跨层 resume map async 镜像；
* defer × async 镜像核验（B28F1 四件套）。

### WP-5 · 差分场景组（D-01…D-22）

* `tests/differential/test_b30f1_async_parity.py`（conftest.py:9-13 函数体内
  importorskip 纪律 · `upstream_version` 夹具）；
* 判词登记（SAME / STRICTER / DIFF + 理由）落 docstring；P-25 = STRICTER（Q5 裁决在案）；
* 探针承载：P-01/P-02/P-22/P-23/P-24 的运行时行为探针（research.md 探针台账）。

### WP-6 · 上下文 / 可观测 / 边缘语义

* contextvars 传播矩阵（run 级 8 项 + 任务级 scratchpad 隔离 · Edge Cases 13 条逐项）；
* span / `ExecutionInfo` / `TraceRecord` / `trace_policy` async 路径核验（同步回调不改型）；
* 调用方取消 / 嵌套取消 / `alist` 中途放弃 / Sqlite 并发 / 递归上限 / checkpoint 缺失。

### WP-7 · 文档与销账注记（FR-043）

* COMPAT：B30F1 行（:62）+ 步 28（:113）+ 承接行 15 处（不重复销账口径）+ 机读段；
* 承接 spec 增量节：B2F1（FR-201）· B7F3（X-7 注记）· B8F1 / B8F2 / B12F1 / B14F1 /
  B15F1 / B16F1 / B11F1 / B27F1 / B9F1 / B10F1 / B29F1 / B31F1 / B28F1 / B7F2；
* B25F1 承接注记（终验覆盖面清单）· 拆分而不删。

### WP-8 · 验收（FR-043 · SC-012/SC-013）

* `harness/verification/B30F1/acceptance.py`（A1…A10 · GATES 结构）+
  `manual-verification.md` 五段式 + 沙箱实测清单 + **追认一次签署**；
* 全量回归零回退确认（对照 Green Baseline）。

### 实施顺序（关键路径）

```
WP-0（红）→ WP-1（契约层 · 红测试符号前提）→ WP-2（L4 · 与 WP-3 并行）
→ WP-3（L2 内核 · 核心）→ WP-4（L3 门面）→ WP-5/WP-6（测试转绿）
→ WP-7（注记）→ WP-8（验收 + 追认）
（WP-2 与 WP-3 在 WP-1 落地后可并行 · 任务级顺序以 tasks.md 为准）
```

## Green Baseline & Red List

* **Green Baseline**（实现前全量回归 · 宪法 v1.11.0 预登记 · **2026-12-17 实测**）：
  **3922 passed, 21 skipped**（213.97s · `.venv/bin/python -m pytest tests/ -q` ·
  21 skip 均为环境门（Phoenix 不可达）/ Windows 分支档）⇒ 实现后全量回归 MUST ≥ 该基线
  且零回退。
* **Red List**（WP-0 预期先红清单 · 实现后必须全绿）：
  ① `AsyncGraphRunStream` / `NodeCancelledError` 符号存在（I-1）② 协议成员恰十法 /
  六法 / 七法（I-2…I-4）③ `Runtime.heartbeat`（I-5）④ `ainvoke` 等价（I-6）
  ⑤ 并发上限与确定性（I-7/I-8）⑥ 超时计时（I-9…I-11）⑦ `NodeCancelledError` 转换
  （I-12）⑧ saver/store async 逐法（I-13/I-14）⑨ 子图/fan-out/条件边（I-15…I-17）。
  ⚠️ 冻结面负向（恒绿守卫）为「现状不变」断言 ⇒ **不在**先红清单。

## Risks & Mitigations

| # | 风险 | 缓解 |
|---|---|---|
| KR-1 | 轮次结构 copy-adapt 双实现漂移（async 版与同步母版语义分叉） | X-07 登记 + D-01/D-22 双跑对拍 + I 不变量契约 + WP-0 守卫先行；纯函数最大化复用压缩可漂移面 |
| KR-2 | contextvars 任务隔离（节点内 set 泄漏到兄弟 task / 后续运行） | `_aworker` 任务级 with-绑定（create_task 复制语义下互不影响）· Edge Cases 13 条逐项测试 · D-20 探针 |
| KR-3 | 超时/取消残留（writes 未清 / 悬挂 task / 未 await 协程） | `_arun_with_timeout` 清理序列逐字对位（`scope.close()` → `writes.clear()` → `bg.cancel()` → `_drain_cancelled`）· SC-004 残留 == 0 断言 · 每用例后 loop 巡检 |
| KR-4 | 契约层 +2 符号 +23 成员 +1 字段触 12+ 处门禁（漏改 ⇒ CI 红） | R-12 全链条清单（B16F1 14 处 / B29F1 12 backstop 先例）· WP-0 守卫先行 · WP-1 同批核对 |
| KR-5 | `to_thread` 卸载与同步调用并发访问同一 Sqlite 实例 | 复用单连接 + `threading.Lock`（sqlite.py:188 / :207 模型）· 并发混合压测用例（Edge Cases） |
| KR-6 | `AsyncGraphRunStream` 结构与上游 StreamMux 不同（可观察面漂移） | X-06 登记 · 公开面逐字冻结（contracts/async-api-contract.md I-16…I-18）· D-09 对拍 |
| KR-7 | Q5 确定性语义与上游 FIRST_COMPLETED 分叉被误判为 bug | P-25 STRICTER 已裁决在案（发起者拍板）· D-03 判词 = STRICTER · manual-verification 留档 |
| KR-8 | 同步面零回归被破坏（Green Baseline 回退） | 冻结守卫恒绿 + D-22 快照对拍 + 全量回归对照 3922/21 · 拆分而不删纪律 |
| KR-9 | `alist` 物化语义与上游流式产出差异（大 history 内存） | R-7 语义注记登记（D-11/D-13 对拍结果一致 · 内存面登记能力边界） |

## Verification Plan

1. `pytest tests/ -q` 全量零回退（对照 Green Baseline **3922 passed / 21 skipped**）；
2. `pytest tests/differential/ -k b30f1 -q` 差分 D-01…D-22 全过（或上游缺席 skip ·
   判词登记）；
3. `harness/verification/B30F1/acceptance.py` 全过（A1…A10）；
4. quickstart.md §0…§10 冒烟脚本逐条通过；
5. 人工验证记录五段式 + 沙箱实测清单落盘（门禁 5）+ 追认一次签署（含 §2.5 真实模型轮
   「不适用」显式登记 · B29F1 先例）；
6. SC ↔ WP 映射：SC-001→WP-3/WP-4/WP-5（D-01·D-02·D-19）· SC-002→WP-4/WP-5（D-08·D-09·D-22）·
   SC-003→WP-3/WP-5（D-02·D-03）· SC-004→WP-3/WP-5（D-04…D-07·D-10）·
   SC-005→WP-2/WP-4/WP-5（D-11·D-12）· SC-006→WP-2/WP-5（D-13）·
   SC-007→WP-3/WP-4/WP-5（D-14…D-17）· SC-008→WP-3/WP-5（D-18）·
   SC-009→WP-6（D-20）· SC-010→WP-0/WP-7/WP-8（门禁 + 全量回归）·
   SC-011→WP-5 · SC-012→WP-1/WP-8 · SC-013→WP-7 · SC-014→WP-7（承接清单核对）。

## Complexity Tracking

无宪法违规（Constitution Check 全 ✅）⇒ 本节省略。

## Post-Design Constitution Re-Check

Phase 1 设计完成后复核（2026-12-17）：

* 原则 XI：P-01…P-28 SAME 主调 · 偏离仅 X-01…X-07（全部登记 · X-06/X-07 为本 plan
  新增结构性登记 · 理由与判据齐备）· 行为断言支撑 = clarify 探针 + 本 plan 双侧勘察
  台账 + tasks 轮探针清单（不静默）✅；
* 原则 XII：确定性选择函数复用同步同一实现 · fan-out 账本 / defer 门 / v2 信封 /
  `StreamSession` / 通道纯函数全复用（不造第二载体）· `AsyncSqliteSaver` 继承薄包装 ·
  任务调用 = 单次调用 + awaitable 检查（无插件体系）✅；
* 原则 VI：SC-001…SC-014 全部挂接可判定任务（WP-0…WP-8 · 映射见 Verification Plan）✅；
* 冻结面：同步方法 / 冻结数据类 / 同步测试断言零改动（F-1…F-14 · data-model §5）·
  协议/`Runtime` 变更全部 additive（拆分而不删）· 一次追认覆盖 ✅。

**结论：无违规 · 无需 Complexity Tracking 豁免。**

## Downstream Handoff（本 feature → 下游）

* **B25F1**（步 29 · 终验）：MUST 覆盖全部 async 最终 API 面（`ainvoke` / `astream` /
  `astream_events` / 异步状态时间旅行 / 超时取消 / 异步子图与跨层中断 / async fan-out /
  async checkpointer + store / 异步并发取消语义）——本 feature 交付的验收资产
  （acceptance.py A1…A10 + 差分 D-01…D-22）= B25F1 可消费资产 · 承接注记 WP-7 同批更新；
* **B34F1**（步 30 · 文档/示例）：以本 feature 交付后的**最终 API 面**为准（冻结签名见
  contracts/async-api-contract.md）；不得写未交付面；
* **COMPAT 维护**：B30F1 行 + 步 28 销账 · 15 处承接行按不重复销账口径更新 ·
  机读段计数（实现轮重测）；
* **上游跟踪义务**：X-04（`aget_graph` 族）/ X-05（控制面 / transformers / async OTLP）
  为登记的能力边界——若上游后续版本变化，按宪法跟踪义务重议（非本 feature 范围）。

## 完成判据

- [X] WP-0 红测试全部转绿（I-1…I-38）+ 冻结面守卫恒绿（F-1…F-14）
- [X] 全量回归零回退（对照 Green Baseline 3922 passed / 21 skipped）
- [X] D-01…D-22 差分全过（或上游缺席 skip · 判词登记 · P-25 = STRICTER）
- [X] SC-001…SC-014 逐条可判定通过
- [X] 契约层 50→52 · persistence 6→8 同批登记全链条绿（manifest + 门面快照核对（预期零变化）+ 矩阵 + COMPAT 机读段）· `runtime.__all__` == 32 · 门面 == 11 · `dependencies == []`
- [X] 追认一次签署（`harness/verification/B30F1/manual-verification.md` · 未签署前
      MUST NOT 合入）
- [X] COMPAT B30F1 行 + 步 28 + 15 处承接行销账 · B25F1 承接注记更新
- [X] `harness/demo/target.py` diff == 0 · G1–G30 全绿