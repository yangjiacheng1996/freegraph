# Upstream Parity Contract: B30F1 · async 全套

**Date**: 2026-12-17 | **上游**: `langgraph` **1.2.11**（`.venv` py3.11 实装 ·
锚点 2026-12-17 重核） | 本文件 = [spec.md](../spec.md) Upstream Parity 节的
**契约级副本**（实现轮判词登记载体 · 拆分而不删）。

## 1. 语义点对照表（P-01…P-28 · 与 spec 同步）

| # | 语义点 | 上游锚点（1.2.11 · 重核） | freegraph 口径 | 关系 |
|---|---|---|---|---|
| P-01 | `ainvoke` | `pregel/main.py:3960,3978,3996,4013` | 同参同终态/异常/`__interrupt__`（invoke 异步对位 · 非 astream 收敛式——可观察面对齐冻结同步面 · R-4） | SAME |
| P-02 | `astream` | `main.py:3024,3044,3063` | 7 mode · v2 信封 · `(ns, 信封)` 与同步逐项同形 | SAME |
| P-03 | `astream_events` v3 | `main.py:3720,3730,3743` · `run_stream.py:320,656,37` | v3-only · awaitable 返回 `AsyncGraphRunStream`（投影类型镜像同步 · 内部结构 X-06） | SAME（结构 DIFF 登记 X-06） |
| P-04 | `aget_state` / `aget_state_history` | `main.py:1436` / `:1533` | 同参 + async saver 委托 · history 异步迭代器 | SAME |
| P-05 | `aupdate_state` / `abulk_update_state` | `main.py:2528` / `:2056` | 与同步同参 + async 委托（B16F1 D-06 同款） | SAME |
| P-06 | async 调度内核 | `_loop.py:1722 AsyncPregelLoop` | L2 私有 async 模块 copy-adapt（X-07） | SAME（结构 DIFF 登记 X-07） |
| P-07 | `atick` / `_acall_impl` | `_runner.py:360` / `:844` | async 任务执行层对位 | SAME |
| P-08 | Semaphore + gated | `_executor.py:136,214` | `max_concurrency` 同款 asyncio 控制 | SAME |
| P-09 | `_algo.py` 零 async | 实测 `async def` == 0 | 规划共享 / 执行分叉同款分工 | SAME |
| P-10 | `arun_with_retry` | `_retry.py:685` | async 重试引擎逐字对位 | SAME |
| P-11 | 超时执行 | `_retry.py:422` / `:215` · `_internal/_timeout.py:7-27` | GAP-1 计时强制对位 · sync 拒绝面逐字保持 | SAME |
| P-12 | `NodeCancelledError` / `NodeTimeoutError` | `errors.py:168` / `:190` | 新增对位（家族基类归 `FreegraphError` = 仓库纪律） | SAME |
| P-13 | `_aroute` | `graph/_branch.py:169` | async 路由求值对位 | SAME |
| P-14 | `RunnableCallable` / `is_async_callable` | `_runnable.py:299` / `:528` | 零依赖鸭子（X-01）· 判别式逐字对位 `:528-536` | DIFF（X-01） |
| P-15 | `Runtime.heartbeat` | `runtime.py:110,117,209,215` | +第 6 字段（Q1=A · X-7 注记更新） | SAME |
| P-16 | Checkpointer 恰十法 | `checkpoint/base/__init__.py:441,453,468,493,516,536,547,565,585,680` | 协议恰十法 · 三法不杜撰 | SAME |
| P-17 | `MemorySaver` async 面 | `checkpoint/memory/__init__.py:234,532,546,568,588,611` | 直接委托同款 · 自研三法补齐（FR-015 · 上游未覆写属上游缺口不照抄缺口） | SAME（补齐处登记） |
| P-18 | Store async 族 | `store/base/__init__.py:745,1027,1060,1145,1239,1253` | 协议 +6 · 双 store 真实现 | SAME |
| P-19 | `AsyncBatchedBaseStore` / `_dedupe_ops` | `batch.py:59` / `:289`（提示词行号订正在案） | `abatch` 去重语义对位（PR-8） | SAME |
| P-20 | `InMemoryStore.abatch` / `_aembed_search_queries` | `store/memory/__init__.py:221` / `:296` | 同步鸭子 ⇒ `to_thread`（= 上游 run_in_executor 语义对位） | SAME |
| P-21 | `AsyncSqliteSaver` / `AsyncSqliteStore` | `sqlite/aio.py`（本机未装 · B15F1/B31F1 取证） | 独立同名类（Q4=A）+ `to_thread` 卸载（X-02） | DIFF（X-02 · 仅内部实现） |
| P-22 | async fan-out（GAP-3） | `_executor.py` async submit + Send 调度（PR-9 精核） | 与同步等价 · 描述符同构 | SAME |
| P-23 | `Command.PARENT` async | `_retry.py:753-772`（claim/delivery 勘察 U-9） | async 镜像 · 复用 `_ns` 载体 | SAME |
| P-24 | 跨层 `resume` map | B10F1 §九 + 上游中断面 | async 镜像（task_key / `_pending_interrupts`） | SAME |
| P-25 | 并发失败异常选择 | `_runner.py:482-484,650-697`（set 迭代序 · 不确定） | freegraph 确定性口径（Q5=A · 复用同步选择函数） | **STRICTER**（裁决在案） |
| P-26 | `refresh_on="auto"` 五信号 | `_retry.py:225-312`（含 callback 信号 :274-312） | 四信号对位 + heartbeat · callback 缺席（X-03） | DIFF（X-03） |
| P-27 | `aget_graph` / `aget_subgraphs` / `aclear_cache` | `main.py:873` / `:1115` / `:4155` | 不新增公开面（B22F1/B23F1 裁定） | DIFF（X-04 能力边界） |
| P-28 | async OTLP / 可观测后端 | 上游内核零 OTLP | 不做（X-05） | SAME |

## 2. 偏离登记（X-01…X-07 · 仅限三类）

| # | 类别 | 判据 | 理由 | 承接 / 追认 |
|---|---|---|---|---|
| X-01 | 自研区 ①（零依赖） | 上游 `RunnableCallable`（langchain-core 子类）承载可调用体 | 零依赖鸭子类型对位（判别式 `:528-536` 逐字） | 本 feature · B8F1 承接注记同批 |
| X-02 | 自研区 ①（零依赖） | 上游 async SQLite 以 `aiosqlite` 承载 | `asyncio.to_thread` 卸载（类形态照抄上游同名类 · Q4=A）· **IC-1 裁决 A**：同步 `SqliteSaver` / `SqliteStore` 亦承载 async 十法/六法（协议 runtime_checkable 接缝 · `isinstance` 零破坏）· 独立同名子类继承之 | 本 feature · +2 公开符号计入追认 |
| X-03 | 自研区 ②（生态缺失） | 上游 idle 五信号含 LangChain callback | 四信号对位 + heartbeat（callback 无对位）· PR-10 实证 | 本 feature · plan 细化在 research R-3 |
| X-04 | 能力边界 | 上游有 `aget_graph` 族公开面 | B22F1/B23F1「无 async 镜像义务」· `get_subgraphs` 不公开 | COMPAT 维护轮核对 |
| X-05 | 能力边界 | async OTLP / 控制面 / transformers / `server_info` / `control` / functional API / `RunControl` | 既有裁定（B21F1 FR-013 / B8F2 X-7 / X-7 / B29F1 X-04） | 如实登记（上游跟踪义务） |
| X-06 | 自研区 · 结构性（本 plan 新增） | 上游 `AsyncGraphRunStream` 内部 = StreamMux/StreamChannel 多路复用 | freegraph v1 无 transformers/控制面消费方 ⇒ Mux 无消费者（死代码）；内部 = GraphRunStream 缓冲泵异步对位 · **可观察面逐字对齐**（投影类型镜像同步 · `values` 单消费者异步迭代器 · `messages`/`subgraphs` 恒空异步迭代器 · I-13…I-18 · D-09 对拍） | 本 feature · 追认覆盖 |
| X-07 | 自研区 · 结构性（本 plan 新增） | 上游 `_algo.py` 预拆分共享规划逻辑 | freegraph 同步 `_run_round` 单体（重构触碰冻结面）⇒ copy-adapt + 纯函数最大化复用 + D-01/D-22 漂移守卫 | 本 feature · KR-1 缓解在案 |

> 三态一致性：DIFF/STRICTER 行（P-14/P-21/P-25/P-26/P-27）均有 X 对应行；
> X-06/X-07 为结构性登记（可观察行为 SAME · 判词以 D 组对拍为准）。

## 3. 探针清单（行为断言实测 · tasks 轮承载）

PR-1…PR-10（详见 [research.md](../research.md) §三）——全部以真跑上游 1.2.11 +
freegraph 对拍承载；判词落差分 docstring；上游缺席即 skip（conftest.py:9-13 纪律）。

## 4. 判词登记区（实现轮填写 · 拆分而不删）

| D# | 场景 | 判词 | 依据 |
|---|---|---|---|
| D-01…D-22 | （spec 差分场景组） | _待实现轮_ | _PR 映射见 research §三_ |