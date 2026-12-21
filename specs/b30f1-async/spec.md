# Feature Specification: B30F1 · async 全套（异步节点 / 异步调度 / 异步 checkpointer + store / 异步流式 · GAP-3 · GAP-1 计时强制）

**Feature Branch**: `b30f1-async`（无 before_specify 钩子 · `.specify/extensions.yml` 未注册 ⇒ 未创建分支 · 分支名与 spec 目录名相互独立）

**Created**: 2026-12-17

**Status**: ✅ **Accepted（人工验收通过 2026-12-18 · A1…A10 全 PASS · 全量回归 4022 passed / 21 skipped · 63/63 tasks `[X]` · 一次追认已签署）**——~~Draft~~（历史值保留：2026-12-17 clarify 轮完成 · Q1–Q5 全部裁决 · 零 `[NEEDS CLARIFICATION]` 标记遗留）

**Input**: User description: "B30F1 · async 全套 —— 交付上游 `langgraph 1.2.11` 异步执行面的**零依赖等价物**，并把前序 feature 的全部 async 承接余量**一次性闭合**（v1 内 · 不得写「留给 v2」）：native-asyncio 异步执行内核（并发 / 取消 / 超时 / 重试 / 扇出 / 子图 · 与同步内核语义逐项等价）· `CompiledGraph` 异步门面（`ainvoke` / `astream` / `astream_events` / `aget_state` / `aget_state_history` / `aupdate_state` / `abulk_update_state`）· `Checkpointer` 恰十法 async 签名 + `MemorySaver` / `SqliteSaver` 十法真实现 · `Store` async 全套（`abatch` + 便捷族 · `InMemoryStore` / `SqliteStore`）· 异步子图 / 跨层中断 / `Command.PARENT` / `resume` map 镜像 · async fan-out 同构（GAP-3）· 超时计时强制（GAP-1 · B29F1 承接 · `NodeTimeoutError` / `NodeCancelledError`）· 条件边 async callable + 同步鸭子 `Runnable`（B8F1 余量）· contextvars / span / trace 上下文保持。COMPAT 串行步 28（2026-12-17 重排后序 · 前置 = 步 1–27 全部同步面已交付）· 后继 = 步 29 B25F1 终验 → 步 30 B34F1 文档/示例 · 本 feature 为 v1 最后一个 runtime feature（定义①「runtime 全部对齐上游」的最后一块大拼图）。"

## Clarifications

### Session 2026-12-17

按收窄纪律（宪法 v1.9.0 原则 XI：**先自查上游 ⇒ 上游有答案 ⇒ 照抄 ⇒ 不许问**；发起者
指示：**项目管理类问题按推荐执行不必问 · 代码功能类问题必须提问**）执行本轮 clarify：

**自动裁决（上游实证钉死 · 不占提问额度）**：

- Q（Q1 `Runtime.heartbeat` 与 X-7 冲突） → A: **补交 `heartbeat`**（仅超时进度信号 ·
  `server_info` / `control` 仍不交付）——上游 `runtime.py:110,209` 实测 `heartbeat` 缺省即
  `_no_op_heartbeat`（免费 no-op 能力 · 非平台付费面）⇒ X-7「付费专用」前提对 heartbeat
  不成立 ⇒ 照抄上游 · additive 契约修订 + X-7 注记同批更新
- Q（Q2 async 执行内核架构） → A: **native-asyncio 并行引擎**（执行点非决策点）——上游
  全套实装（`AsyncPregelLoop` `_loop.py:1722` · `Semaphore`+`gated` `_executor.py:136,214`
  · `_algo.py` 零 `async def` 共享纯规划逻辑 · 2026-12-17 实测）
- Q（Q3 async 公开契约面与符号边界） → A: **按推荐项**（`Checkpointer` 恰十法 · `Store`
  `abatch` + 便捷族 · `CompiledGraph` +七法 · `astream_events` v3-only 返回
  `AsyncGraphRunStream` · `NodeCancelledError` 新增载体 · `aget_graph` / `aget_subgraphs` /
  `aclear_cache` 不公开）——全部上游同名符号实存（行号已重核）· 契约治理项按发起者指示
  直接采推荐 · 走契约修订 + 一次追认
- Q（FR-003 同步可调用体在 async 路径的执行方式） → A: **直接在事件循环内调用**（不上
  线程池）——上游 `_runnable.py:454-455` 实测 `if not self.afunc: return self.invoke(input,
  config)`（同步函数直接调 · 阻塞循环即上游怪癖）⇒ 照抄 · 无需登记 DIFF
- Q（FR-021 `NodeCancelledError` 判别机制） → A: **照抄 `task.cancelling()` 计数判别**——
  上游 `_retry.py:315,777-793` 实测：框架取消 `cancelling() >= 1`（传播）· 用户节点自抛
  `cancelling() == 0` ⇒ `raise NodeCancelledError(task.name) from exc`
- Q（Q4 子项：SQLite 异步卸载策略） → A: **`asyncio.to_thread`**——上游用 `aiosqlite`
  （零依赖红线禁引）⇒ 自研区 ① · X-02 登记（类形态分叉另行提问 = 下方用户裁决项）

**用户裁决（代码功能类 · 本轮提问）**：

- Q: 异步运行时，同一轮里多个节点并发失败，图最终应该抛出哪一个节点的异常？(Q5) → A:
  **选项 A —— 保持 freegraph 确定性口径的异步对位（STRICTER）**：首败取消兄弟任务并等待
  清理完毕后，按**节点名序**选首个异常抛出、其余失败附注在异常 note 中；与上游不等处显式
  登记「DIFF（更严）」。依据：上游异步为 `asyncio.wait(..., return_when=FIRST_COMPLETED)`
  （`_runner.py:482-484` 实测 · 异常选择不确定）；freegraph 同步面已冻结 B12F1 X-1…X-6
  确定性口径（冻结测试在案）；宪法 v1.14.0「判据不弱于原判据」⇒ 不照抄不确定性
  （发起者 2026-12-17 拍板：「确定性比上游更严格」）。
- Q: SQLite 持久化的异步能力应该以什么形态提供——新增独立同名类还是现有类加 async 方法？
  (Q4) → A: **选项 A —— 新增独立同名类 `AsyncSqliteSaver` / `AsyncSqliteStore`**（继承各自
  同步类 · 薄 async 包装 · `asyncio.to_thread` 卸载 · 公开符号 +2 计入 Q3 契约修订 + 一次
  追认）。发起者理由留档（2026-12-17）：「在 Python 语法中 async 是独立关键字，异步是一个
  独立的体系，如果不新开同名类，开发者不容易把握自己的代码执行效果」——与上游
  `sqlite/aio.py` 同名类形态逐字对齐（import / 类型标注迁移成本最低）+ B31F1 义务 #13
  母版指向直接兑现。

## Clarify 候选（预登记证据档 · 2026-12-17 clarify 轮裁决 · 结论见上方 Clarifications 节）

按立项提示词 §7 预登记 5 个决策点（**均不得跳过** · clarify 轮 MUST 给出明确裁定并写入
spec · 本节为裁决工作台而非提问清单——每项已有立项推荐项 + 上游锚点证据）：

| 候选 | 议题 | 裁决（2026-12-17 clarify 轮 · 结论详见上方 Clarifications 节） | 依据 / 锚点（2026-12-17 重核） |
|---|---|---|---|
| **Q1** | `Runtime.heartbeat` 与 B7F3 X-7（`heartbeat` / `server_info` / `control` 不交付）的冲突 | ✅ **已裁决 = A**（收窄纪律自动裁决 · 上游有答案 ⇒ 照抄）：仅补交 `Runtime.heartbeat` 超时进度信号（节点内手动刷新 `idle_timeout` 时钟 · 尝试外 no-op · 上游 `_no_op_heartbeat` 缺省同款）· additive 契约修订 + X-7 注记更新 + 追认；`server_info` / `control` 维持不交付 | 上游 `runtime.py:110`（`_no_op_heartbeat`）/ `:117,209`（`heartbeat` 字段）/ `:215`（`refresh_on="heartbeat"` 兑现语义）· 文档 `fault-tolerance.md:220-259` |
| **Q2** | async 执行内核架构 | ✅ **已裁决 = A**（执行点非决策点 · 上游全套实装）：native-asyncio 并行引擎——L2 新增私有 async 调度 / 重试 / 超时 / 扇出模块 · 复用同步的纯规划 / 触发 / 提交通道逻辑（上游 `_algo.py` 零 `async def` 同款分工 · 2026-12-17 实测 `grep -c 'async def' _algo.py` == 0）· 并发 `asyncio.Semaphore`（上游 `_executor.py:136,214 gated` 同款）· sync 可调用体处置 ✅ 已钉死 = **直接在事件循环内调用**（上游 `_runnable.py:454-455` 实测 `if not self.afunc: return self.invoke(...)` · 照抄含阻塞怪癖 · 见 FR-003） | 上游 `_loop.py:1722 AsyncPregelLoop` · `_runner.py:360 atick` / `:844 _acall_impl` · `_executor.py:136,183-214` · `_runnable.py:454-455` |
| **Q3** | async 公开契约面与符号边界 | ✅ **已裁决 = A**（契约治理项 · 按发起者指示采推荐）：`Checkpointer` 仅补恰十法 · `Store` 补 `abatch` + 同款便捷族 · `CompiledGraph` 补七法（含 `astream_events` / `aget_state_history` / `abulk_update_state`）· `astream_events` 只承载 v3 · 返回 `AsyncGraphRunStream`（新公开符号 · 上游同名）· `.subgraphs` 恒空 · `aget_graph` / `aget_subgraphs` / `aclear_cache` 不新增公开面（B22F1 / B23F1 裁定）· `NodeCancelledError` 新增异常载体（落点 plan 定 · 进契约层则 +1 符号）· 全部走契约修订 + 一次追认 | 上游十法 `checkpoint/base/__init__.py:441,453,468,493,516,536,547,565,585,680` · `astream_events` `pregel/main.py:3720,3730,3743` · `AsyncGraphRunStream` `stream/run_stream.py:320` · `NodeCancelledError` `errors.py:168` |
| **Q4** | 零依赖异步持久化 / Store 实现策略 | ✅ **已裁决 = A**（2026-12-17 发起者拍板）：`MemorySaver` / `InMemoryStore` async 方法直接实现（纯内存无阻塞 I/O）· SQLite 侧以 `asyncio.to_thread` 卸载既有同步实现（保留单连接 + `threading.Lock` 线程安全模型 · 不引 `aiosqlite`）· `alist` 异步生成器逐项产出 · **类形态 = 新增独立同名类 `AsyncSqliteSaver` / `AsyncSqliteStore`**（继承各自同步类 · 薄 async 包装 · 与上游 `sqlite/aio.py` 同名对齐 · 公开符号 +2 计入契约修订追认） | 上游 `AsyncSqliteSaver` / `AsyncSqliteStore`（`sqlite/aio.py` · 本机未装 · B15F1 / B31F1 取证）· `AsyncBatchedBaseStore` `store/base/batch.py:59`（⚠️ 立项提示词 `:58` 重核订正为 `:59`）· `_dedupe_ops` 实测 `:289`（提示词 `:283` 重核订正）· `InMemoryStore.abatch` `store/memory/__init__.py:221` |
| **Q5** | async 并发 / 取消 / 异常语义与 `NodeCancelledError` | ✅ **已裁决 = A**（2026-12-17 发起者拍板 ·「确定性比上游更严格」）：保持 freegraph B12F1 既有确定性口径的 async 对位（节点名序异常选择 + 其余失败附注 + 首败取消兄弟任务并等待清理）· 与上游不等处显式登记 DIFF（更严）· `asyncio.CancelledError` 区分框架取消（传播 · `cancelling() >= 1`）与用户节点自抛（`cancelling() == 0` ⇒ 转 `NodeCancelledError` 进常规失败路径） | 上游 `_retry.py:215 wait_for_idle_timeout` / `:422 _arun_with_timeout` / `:685 arun_with_retry` / `:315,777-793`（`cancelling()` 判别实测）· `errors.py:168,190` · `_runner.py:482-484`（FIRST_COMPLETED 不确定性实测）· B12F1 X-1…X-6 契约 |

> **纪律**：clarify 轮 MUST 对 Q1–Q5 逐项给出明确裁定（可确认推荐或改选备选）并回填本节
> + 相应 FR / P 行；`[NEEDS CLARIFICATION]` 不留。项目管理体系问题（feature 边界 / 步号 /
> 销账口径）按发起者既有指示直接采推荐。
> ✅ **2026-12-17 本轮已全部裁决**：Q1 / Q2 / Q3 + FR-003 / FR-021 机制 + Q4 卸载策略子项
> 按收窄纪律自动裁决（上游实证 · 见 Clarifications 节）；Q5 / Q4 类形态为代码功能分叉点，
> 已由发起者提问裁决（均 = A）。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 异步节点图运行（`ainvoke` 与同步逐项等价）（Priority: P1）

用户以 `async def node(...)`（或同步节点）构图，用 `await graph.ainvoke(...)` 运行。
终态、异常、`__interrupt__`、`context`、`Runtime` 注入、`stream_writer` / 错误注入面与同步
`invoke` 一致；同轮 N 个节点在调用方事件循环上并发，受 `max_concurrency` 约束；节点策略
（`retry_policy` / `cache_policy` / `error_handler` / `trace_policy` / `input_schema`）在
async 路径全量生效。这是 v1「runtime 全部对齐上游」的基线场景——async 是上游 runtime
一等能力面，不允许留给 v2。

**Why this priority**: 全部后继场景（流式 / 持久化 / 子图 / 超时）都以「async 执行内核与
同步语义逐项等价」为前提；且这是 B25F1 终验的最小可消费面。

**Independent Test**: 同一张图（async 节点 + sync 节点混排）分别以 `invoke` 与 `ainvoke`
双跑，断言终态 / 异常 / 事件序列 SAME；并发度以受控 sleep 节点计数峰值断言；无悬挂 task。

**Acceptance Scenarios**:

1. **Given** 含 `async def` 节点与同步节点混排的图（配 `MemorySaver`）, **When** `await graph.ainvoke(input, config)` 运行至终态, **Then** 最终状态与同步 `invoke` 逐键一致（含值通道归约 / `__interrupt__` 形态 / `context` 注入），checkpointer 落盘记录一致。
2. **Given** 同轮 5 个各 sleep 0.1s 的 async 节点, **When** 分别以 `max_concurrency=2` 与不设限运行, **Then** 并发峰值计数分别为 ≤2 与 ==5（事件循环上真并发 · 非串行），总耗时符合并发预期。
3. **Given** 一个抛 `RuntimeError("boom")` 的 async 节点, **When** `ainvoke` 运行, **Then** 异常类型与消息与同步路径一致（含 B12F1 X-1…X-6 的 async 对位口径：首异常节点名序选择 · 其余失败附注）。
4. **Given** 节点内 `interrupt()` 的 async 图, **When** `ainvoke` 首次运行, **Then** 返回 `__interrupt__` 形态与同步一致；`Command(resume=...)` 二次运行后正常收敛。
5. **Given** 带 `retry_policy`（注入 sleep seam）与 `error_handler` 的 async 节点持续失败, **When** `ainvoke` 运行, **Then** 组合顺序 = 尝试耗尽 → handler（B29F1 FR 同款 · async 路径逐字一致）。
6. **Given** 运行结束（含异常 / 中断路径）, **When** 检查事件循环, **Then** 零悬挂 task / 零未 await 协程泄漏。

---

### User Story 2 - 异步超时 / 取消 / `NodeCancelledError`（GAP-1 计时强制 · B29F1 承接）（Priority: P1）

用户给 async 节点配 `TimeoutPolicy(run_timeout=…, idle_timeout=…, refresh_on=…)` 或
`Send(..., timeout=…)`。超时 ⇒ 真实计时取消该 attempt（asyncio cancellation）、清除失败
尝试 writes、抛 `NodeTimeoutError`（六字段 · 不继承 `TimeoutError` · 进重试判定 · 每次新
attempt 重置时钟）；`run_timeout` 与 `idle_timeout` 同施 ⇒ 先触发者生效；`Send.timeout` >
目标节点策略 > 回落。用户节点体自抛 `asyncio.CancelledError` ⇒ 转 `NodeCancelledError`
进常规失败路径（区别于框架自身取消）。sync 节点 + timeout 的 compile 拒绝与 `Send.timeout`
落 sync 目标的运行期安全网**逐字保持**（B29F1 判据不弱化）。

**Why this priority**: GAP-1（`Send.timeout` 计时执行）与 GAP-3（async fan-out）是本
feature 显式点名的收口项；超时是 v1 fault-tolerance 面的最后一块（B29F1 只交付了拒绝面）。

**Independent Test**: 短超时（如 0.05s）真跑计时测试：`NodeTimeoutError` 的 `kind` /
`elapsed` / 六字段断言；取消后 writes 清除断言；retry / handler 组合顺序断言；sync 拒绝
文案逐字断言。

**Acceptance Scenarios**:

1. **Given** async 节点 sleep 5s 且 `timeout=TimeoutPolicy(run_timeout=0.05)`, **When** 运行, **Then** 抛 `NodeTimeoutError`（六字段 · `kind` / `elapsed` 断言）· 该 attempt 被取消 · 失败尝试 writes 被清除 · 无悬挂 task。
2. **Given** `idle_timeout=0.05` 且节点持续无进展, **When** 运行, **Then** idle 先触发 ⇒ `NodeTimeoutError(kind=idle…)`；若节点按 `refresh_on` 信号（Q1 裁定面）持续刷新则不触发。
3. **Given** `Send(..., timeout=0.02)` 发往带节点策略 `run_timeout=10` 的目标, **When** 运行, **Then** 生效 timeout = Send 携带值（0.02）；省略 `Send.timeout` ⇒ 回落节点策略。
4. **Given** sync 节点带 `timeout` 构图, **When** compile, **Then** `ValueError` 文案与 B29F1 逐字一致；`Send.timeout` 落 sync 目标 ⇒ 运行期安全网 `ValueError` 文案逐字保持。
5. **Given** async 节点体内自抛 `asyncio.CancelledError`, **When** 运行, **Then** 转 `NodeCancelledError` 进常规失败路径（参与重试 / handler / 快照）· 与框架取消（兄弟失败 / 超时取消）可区分。
6. **Given** 节点带 `retry_policy(max_attempts=2)` + `run_timeout=0.05` 且持续超时, **When** 运行, **Then** 每次 attempt 时钟重置 · 超时进入重试判定 · 耗尽后才 `error_handler`（B29F1 P-17/P-24 组合顺序的 async 兑现）。

---

### User Story 3 - 异步持久化与状态时间旅行（Checkpointer 十法 + Store 全套）（Priority: P1）

用户在 async 图里使用 `MemorySaver` 的 async 十法与 `AsyncSqliteSaver` / `AsyncSqliteStore`
（✅ Q4 已裁决的独立同名类）、
`aget_state` / `aget_state_history` / `aupdate_state` / `abulk_update_state`、以及
`InMemoryStore` / `AsyncSqliteStore` 的 async 方法族（`abatch` / `aget` / `asearch` / `aput` /
`adelete` / `alist_namespaces`）；异步状态读取 / 时间旅行 MUST 经 checkpointer 的 async
方法执行；async 节点内 `runtime.store` / `get_store()` 真实可用（contextvars 传播）。

**Why this priority**: 异步持久化是「同步面已冻结、async 不销账」的既有登记义务（B14F1
I-4 / B15F1 承接-5 / B16F1 D-06 / B31F1 义务 #13 四处显式挂账）；不兑现则 v1 不圆满。

**Independent Test**: 协议成员断言（恰十法 · 三法不杜撰）+ 双 saver / 双 store 逐法用例 +
同步对应方法对拍 SAME + `aget_state_history` 异步迭代器顺序 / 过滤 / limit 断言。

**Acceptance Scenarios**:

1. **Given** `Checkpointer` 协议冻结面, **When** 检查成员, **Then** async 成员**恰十法**（`aget` / `aget_tuple` / `alist` / `aput` / `aput_writes` / `adelete_thread` / `adelete_for_runs` / `acopy_thread` / `aprune` / `aget_delta_channel_history`）· `config_specs` / `get_next_version` / `with_allowlist` **无** async 签名（不杜撰）。
2. **Given** `MemorySaver` 与 `AsyncSqliteSaver` 实例, **When** 逐法调用十法, **Then** 全部真实现（零 `NotImplementedError` stub）· 语义与各自同步法逐法同款（含 `delete_for_runs` / `copy_thread` / `prune` 自研法 · `with_allowlist` 克隆传递 · `on_checkpoint` / ns / delta history）。
3. **Given** 已运行一轮的 checkpointed 图, **When** `await graph.aget_state(config, subgraphs=True)` / `aget_state_history(config, filter=, before=, limit=)` / `aupdate_state(...)` / `abulk_update_state(...)` 运行, **Then** 结果与同步对应方法逐项一致（分支树 / `parent_config` / `task_id` / 时间戳）· 且调用链经 async saver（spy 断言同步法未被直接调用）。
4. **Given** `InMemoryStore` 与 `AsyncSqliteStore` 实例, **When** 调用 async 全套（含 TTL / namespace 校验 / 过滤 / 分页 / 排序 / `IndexConfig` 语义搜索 / `abatch` ops 族 / 失败信号）, **Then** 与同步面逐项等价；零第三方异步依赖（Sqlite 侧 `asyncio.to_thread` 卸载 · 单连接锁线程安全）。
5. **Given** async 节点声明 `runtime: Runtime` 注入, **When** 运行, **Then** `runtime.store` 非 None 且可 `aget` / `aput`（contextvars 在 asyncio task 间正确传递）。

---

### User Story 4 - 异步流式与事件投影（`astream` / `astream_events`）（Priority: P2）

用户以 `async for chunk in graph.astream(..., stream_mode=[...], version="v2",
subgraphs=True)` 消费 7 mode + v2 信封 + 子图 `(ns, 信封)` 二元元组；以
`await graph.astream_events(input, version="v3")` 取异步投影对象（`AsyncGraphRunStream`）
做异步值投影 / 异步迭代。惰性驱动 · 无后台线程 · 不另建事件循环；同步 `stream` /
`stream_events` 行为逐字不变。

**Why this priority**: 定义②（可视化三点）之「运行时事件流可导出」在异步场景的成立依赖
本场景；但同步流式已交付、消费方（B25F1 终验 / 第三方订阅）对 async 面的依赖排后于
执行内核与持久化。

**Independent Test**: 同图 sync `stream` 与 async `astream` 事件序列 / 信封形状对拍；
`astream_events` v3 投影与 `stream_events` 对拍；`stream` / `stream_events` 既有测试零回归。

**Acceptance Scenarios**:

1. **Given** checkpointed 图, **When** `async for` 消费 `astream(stream_mode=["values","updates","messages","custom","checkpoints","tasks","debug"], version="v2", subgraphs=True)`, **Then** 7 mode 全档齐备 · v2 信封含 `run_id` / `thread_id` · 子图事件为 `(ns, 信封)` 二元元组 · 与同步 `stream` 逐项同形。
2. **Given** 节点内 `get_stream_writer()` 写自定义流, **When** `astream(stream_mode="custom")` 消费, **Then** 自定义块到达（async 路径 stream_writer 经 contextvars 传递生效）。
3. **Given** 图, **When** `await graph.astream_events(input, version="v3")` 取得投影对象后异步迭代, **Then** 事件与同步 `stream_events`（v3）对拍一致 · 惰性驱动 · 单消费者语义 · 无后台线程；`.subgraphs` 恒空（B8F2 边界不越界）· `.messages` 恒空。
4. **Given** 中断 / 恢复场景（interrupt + resume）, **When** async 流式消费全程, **Then** 中断与恢复事件序列与同步对拍一致。
5. **Given** 消费方中途 `break` 出 `async for`, **When** 检查资源, **Then** 生成器被正确关闭 · 零悬挂 task · 零事件循环残留。

---

### User Story 5 - 异步子图 / 跨层中断 / fan-out（GAP-3 · B27F1 W4 / B9F1 / B10F1 镜像）（Priority: P2）

用户在 async 路径使用：编译子图直接作节点 / 节点内调子图两形态；跨层 `Command.PARENT`
投递；跨层多中断 `resume` map（by id · bundle 分发 / 种子 map 化 / fan-out 账本 `task_key`
回填 / `_pending_interrupts` 如实计数）；`Send` async fan-out（N 个任务并发 · 顺序 /
错误 / 中断与同步逐项等价 · 描述符与同步同构 5 必需键 + 可选 `producer_node`）。

**Why this priority**: 属既有承接镜像义务（W4 / 跨层 map / GAP-3 均显式挂账本 feature），
但依赖 US1–US3 先就绪；不承接则 B10F1 / B11F1 / B27F1 的 async 余量悬空。

**Independent Test**: B9F1 / B10F1 / B11F1 / B27F1 既有同步场景的 async 复验 + 上游差分；
fan-out 描述符逐键对拍。

**Acceptance Scenarios**:

1. **Given** 编译子图作节点（形态一）与节点内调子图（形态二）, **When** `ainvoke` / `astream(subgraphs=True)` 运行, **Then** ns 贯穿 / 父 saver 补丁 / 嵌套旗标 / 父键过滤 / resume 种子 / 冒泡写回 / 输出过滤与同步逐项等价。
2. **Given** 子图节点返回 `Command(PARENT, goto=..., update=...)`, **When** async 运行, **Then** async claim/delivery 与同步等价（父 ns 信封 · checkpoint 父层归属）。
3. **Given** 父子两层各有一个中断, **When** 以 `resume` map（by id）async 恢复, **Then** bundle 分发 / 种子 map 化 / fan-out 账本 `task_key` 回填 / `_pending_interrupts` 计数与同步一致（不另造第二套机制）。
4. **Given** 条件边返回 N 个 `Send`, **When** async fan-out 运行（含部分失败 / 部分中断）, **Then** 并发执行 · 顺序 / 错误 / 中断语义与同步逐项等价 · 描述符 5 必需键 + 可选 `producer_node` 与同步同构（同一导出公式）· 描述符不在 `stream(mode="tasks")` 内联（§C.4 边界保持）。
5. **Given** defer 节点（B28F1 语义）在 async 图, **When** 运行, **Then** 静默门 / join defer 变体 / `Send` 直触发例外 / `finished` 位逐项镜像。

---

### User Story 6 - 条件边 async 与同步鸭子 `Runnable`（B8F1 余量）（Priority: P2）

同步路径：`add_conditional_edges` 的 `path` 接受**同步鸭子 `Runnable`**（具 `.invoke`
形态 · 零依赖鸭子类型 · 非 langchain-core `Runnable` 本体）；async 路径：`path` 接受
**async callable**（`async def` / 返回 awaitable · 单参 / 双参 `config` 注入形态保持）；
同步 callable 与鸭子 `Runnable` 在 async 路径同样可用（有 `.ainvoke` 优先 await，否则按
上游 `_branch._aroute` 语义）。

**Why this priority**: COMPAT :39 / :62 显式登记的 B8F1 余量承接；范围小但必须兑现
（不得再转交下一棒）。

**Independent Test**: 条件边单测矩阵（callable / async callable / 鸭子 Runnable × sync /
async 路径）+ 返回值解析（`path_map` / 序列 / `END` / `Send` / 非法目标）+ 上游差分。

**Acceptance Scenarios**:

1. **Given** `path` 为具 `.invoke` 的鸭子对象（零 langchain import）, **When** sync 路径运行, **Then** 正确调用并路由（对齐上游 `RunnableCallable` 语义）。
2. **Given** `path` 为 `async def`（单参 / 双参 config 注入）, **When** async 路径运行, **Then** 正确 await 并路由 · fresh 读语义 / 每条边各求值一次与 B8F1 判据不变。
3. **Given** `path` 为同步 callable 或鸭子 `Runnable`, **When** async 路径运行, **Then** 兼容可用（`.ainvoke` 优先 · 否则按上游 `_aroute` 语义）。
4. **Given** 路由返回 `path_map` / 序列 / `END` / `Send` / 未知目标, **When** 分别运行, **Then** 解析逐项与同步同款 · 未知目标显式失败。

---

### User Story 7 - 零负担 / 零回归 / 零依赖（只用同步 API 的用户视角）（Priority: P1）

只用同步 API 的用户：全部既有行为、事件信封、异常类型与消息、冻结数据类字段、公开计数
**逐字不变**；新 async 面只用标准库 `asyncio`；不装 optional extra 也能跑；框架默认出站
仍为 0；CI 门禁 G1–G30 全绿。

**Why this priority**: 「同步面零破坏 / 冻结面逐字不破」是全仓库宪法级红线；任何 async
交付若破坏同步面即整体失败。

**Independent Test**: 全量既有测试套件零改动通过（断言只增不改）+ 依赖清单 / import 扫描 /
G 门禁 + `harness/demo/target.py` 零改动核对。

**Acceptance Scenarios**:

1. **Given** 本 feature 交付前仓库, **When** 跑全量既有测试（不做任何修改）, **Then** 全部通过（零回退）。
2. **Given** `pyproject.toml`, **When** 检查 `dependencies`, **Then** 恒为 `[]` · 零新 extra（`[otlp]` 仍是唯一具名例外）· `src/` 零第三方 import（`langchain*` / `langgraph*` / `langsmith` / `anyio` / `aiosqlite` 等）。
3. **Given** 默认运行路径, **When** 网络出站监测, **Then** 出站 == 0（G27 / G28 保持）；async API 不监听端口 / 不建连接 / 不读环境变量（G24）。
4. **Given** `harness/demo/target.py`, **When** diff, **Then** 零改动。
5. **Given** 契约快照与 COMPAT 机读段, **When** 本 feature 合入前, **Then** 新增符号全部走契约修订 + 一次追认（v1.18.x）· 未追认前不合入。

### Edge Cases

- **事件循环边界**：async API 在无运行中事件循环的线程被调用时的行为（MUST 由调用方提供循环 · 库内零 `asyncio.run`）；同步 API 在事件循环内调用不受影响。
- **调用方取消**：消费方 cancel 掉 `ainvoke` / `astream` 宿主 task ⇒ 框架自身取消语义：清理资源、恢复 contextvars token、零悬挂 task、checkpointer 不留半写状态（与 B12F1 取消排队口径的 async 对位）。
- **嵌套取消**：兄弟失败触发的取消与用户节点自抛 `CancelledError` 同时出现时的区分与优先级（Q5 裁定面）。
- **超时竞态**：`run_timeout` 与 `idle_timeout` 同时到期 ⇒ 先触发者生效；超时与重试边界重叠时时钟重置。
- **超时取消后的残留**：被取消 attempt 的 writes MUST 全清；不得残留部分写入 / 悬挂 task / 未 await 协程。
- **`alist` 异步生成器中途放弃**：消费方提前 break ⇒ 底层迭代资源释放 · 无泄漏。
- **Sqlite 并发**：async 卸载（`to_thread`）与同步调用并发访问同一 `SqliteSaver` / `SqliteStore` 实例 ⇒ 单连接 + `threading.Lock` 模型下不损坏（既有线程安全前提复用）。
- **空 / 零节点图与 `Send` 到 END**：async 路径边界形态与同步一致。
- **递归上限**：async 路径 `recursion_limit` 触发与同步一致（不静默多跑一轮）。
- **checkpoint 缺失 / 陈旧**：`aget_state` 查不到返回空值（同步 Y-02 口径同款）；时间旅行分叉不污染原历史。
- **中断恢复的 async 幂等**：同一 `resume` 二次提交不重复消费（B10F1 判据的 async 复验）。
- **contextvars 泄漏**：节点内对 contextvar 的 set 不泄漏到兄弟 task / 后续运行（任务级隔离 · 与同步线程池显式传播口径等价）。
- **`stream(mode="tasks")`**：描述符不内联（§C.4）在 async 路径保持。

## Upstream Parity *(mandatory — 宪法 v1.9.0 原则 XI「上游优先」)*

**Upstream version**: `langgraph` **1.2.11**（取证于 2026-12-17 · `.venv`
（python3.11 site-packages）实装复核 · 下表行号为本轮**重测真值** · 换版本 MUST 重新核实
全部锚点；`langgraph-checkpoint-sqlite` / `langgraph.store.sqlite.aio` 本机未装 ⇒ 按
B15F1 / B31F1 既有取证记录 + clarify 轮可用源码重核，不得沿用为判据）

| # | 语义点 | 上游实现（版本 + `路径:行号` · 2026-12-17 重核） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | `ainvoke`：overload ×3 + 实现 | `pregel/main.py:3960,3978,3996`（overload）/ `:4013`（实现） | `ainvoke(input, config=None, *, context=None)` 同参同终态 / 同异常 / 同 `__interrupt__` | SAME | 行为断言待 plan/实现轮探针实测钉死 |
| P-02 | `astream`：overload ×2 + 实现 · `stream_mode` / `subgraphs` / `version` 语义 | `main.py:3063`（实现 · overload `:3024,:3044` · 2026-12-17 重核确认） | 7 mode · v2 信封 · `(ns, 信封)` 元组与同步 `stream` 逐项同形 | SAME | 行为断言待 plan/实现轮探针实测钉死 |
| P-03 | `astream_events`：v3 返回 `AsyncGraphRunStream` | `main.py:3720,3730,3743` · `stream/run_stream.py:320 AsyncGraphRunStream` / `:656 AsyncSubgraphRunStream` / `:37 GraphRunStream` | v3-only（B8F2 裁定 12 同款口径）· 返回 `AsyncGraphRunStream`（新公开符号 · 公开面照抄上游 · 内部结构见 X-06） | SAME | `.subgraphs` 恒空 = B8F2 既有能力边界现状（非本 feature 偏离） |
| P-04 | `aget_state` / `aget_state_history` | `main.py:1436` / `:1533` | 同参 + async 委托 · history 为异步迭代器（`filter` / `before` / `limit` / `subgraphs`） | SAME | — |
| P-05 | `aupdate_state` / `abulk_update_state` | `main.py:2528` / `:2056` | 与同步同参 + async 委托 · 语义 = 同步同款（B16F1 D-06 · 不得另写） | SAME | — |
| P-06 | async 调度内核：`AsyncPregelLoop`（async 上下文管理器） | `pregel/_loop.py:1722` | L2 私有 async 调度模块复用同步纯规划 / 触发 / 提交通道逻辑（Q2=A） | SAME（结构 DIFF 登记 X-07） | 结构对位 · 通道语义零重写 · 轮次结构 copy-adapt 登记于 X-07 |
| P-07 | async 执行入口：`atick` / `_acall_impl` | `pregel/_runner.py:360` / `:844` | async 任务执行层对位 | SAME | — |
| P-08 | async 并发控制：`asyncio.Semaphore` + `gated` | `pregel/_executor.py:136`（Semaphore）/ `:183-214`（`__aenter__` / `gated`） | `max_concurrency` 同款 asyncio 并发控制 | SAME | — |
| P-09 | 规划 / 提交逻辑零 async（sync/async 共享纯函数） | `pregel/_algo.py`（2026-12-17 实测 `async def` 计数 == 0） | 同款分工：async 内核不重写通道 / 归约 / 触发语义 | SAME | Q2=A 的结构性依据 |
| P-10 | async 重试：`arun_with_retry` | `pregel/_retry.py:685` | async 重试引擎（`RetryPolicy` 多策略 / 退避 / 加性 jitter / seam 注入同款） | SAME | — |
| P-11 | 超时执行：`_arun_with_timeout` / `wait_for_idle_timeout` | `_retry.py:422` / `:215` · `_internal/_timeout.py:7-27` | GAP-1 计时强制：asyncio 取消 attempt · 时钟重置 · writes 清除 | SAME | sync 拒绝面（B29F1 P-22/P-26）逐字保持 |
| P-12 | `NodeCancelledError` / `NodeTimeoutError` 载体 | `errors.py:168` / `:190` | `NodeCancelledError` 新增对位（Q3/Q5）· `NodeTimeoutError` 六字段既有冻结 | SAME | — |
| P-13 | 条件边 async：`_aroute`（`await self.path.ainvoke(...)`） | `graph/_branch.py:169` | async 路径 `path` 求值对位 | SAME | — |
| P-14 | 可调用判别：`RunnableCallable` / `is_async_callable` | `_internal/_runnable.py:299` / `:528` | 零依赖鸭子对位（`.invoke` / `.ainvoke` 形态 · 非 langchain-core 本体） | DIFF | 自研区 ①（零依赖红线）⇒ X-01；行为面同款 |
| P-15 | `Runtime.heartbeat`（`_no_op_heartbeat` 缺省 · `refresh_on="heartbeat"` 兑现） | `runtime.py:110,117,209,215` | ✅ Q1 已裁决：补 `heartbeat` 进度信号（additive · X-7 注记更新） | SAME | — |
| P-16 | `Checkpointer` async **恰十法** | `checkpoint/base/__init__.py:441,453,468,493,516,536,547,565,585,680` | 协议恰十法冻结 · 三法（`config_specs` / `get_next_version` / `with_allowlist`）不杜撰 async | SAME | B2F1 FR-201 ① |
| P-17 | `MemorySaver` async 实现面 | `checkpoint/memory/__init__.py:234,532,546,568,588,611`（clarify 重核） | `MemorySaver` 十法直接实现（纯内存） | SAME | — |
| P-18 | `Store` async 族：`abatch` + 便捷族 | `store/base/__init__.py:745 abatch` / `:1027 aget` / `:1060 asearch` / `:1145 aput` / `:1239 adelete` / `:1253 alist_namespaces` | `Store` 协议 + 双 store async 全套对位 | SAME | — |
| P-19 | `AsyncBatchedBaseStore` / `_dedupe_ops` | `store/base/batch.py:59`（⚠️ 提示词 `:58` 重核订正）/ `:289`（⚠️ 提示词 `:283` 重核订正） | `abatch` ops 族语义（含去重）对位 | SAME | — |
| P-20 | `InMemoryStore` async：`abatch` / `_aembed_search_queries` | `store/memory/__init__.py:221` / `:296`（2026-12-17 重核确认） | embedding 鸭子语义兼容面（plan 轮按上游实现钉死同步 callable / awaitable 兼容口径） | SAME | — |
| P-21 | `AsyncSqliteSaver` / `AsyncSqliteStore`（独立类形态） | `langgraph-checkpoint-sqlite` `sqlite/aio.py`（本机未装 · B15F1 取证 3.1.1）/ `langgraph.store.sqlite.aio`（本机未装 · B31F1 P-30 取证） | ✅ Q4 已裁决 A：**新增独立同名类**（继承同步类 · 薄 async 包装）· `asyncio.to_thread` 卸载既有同步实现（零依赖） | DIFF | 自研区 ①（零依赖 ⇒ 不引 `aiosqlite` · **仅内部实现偏离** · 类名 / import 形态与上游逐字对齐）⇒ X-02 |
| P-22 | async fan-out（GAP-3）：N 任务并发 / 顺序 / 错误 / 中断 | `_executor.py` async submit + `Send` 调度（clarify 探针钉死精确行号） | async fan-out 与同步逐项等价 · 描述符 5 必需键 + 可选 `producer_node` 同构 | SAME | — |
| P-23 | `Command.PARENT` async claim/delivery | `pregel/_retry.py:753-777` 区段（clarify 重核） | async 镜像 · 复用 `_ns` 既有载体不重造 | SAME | — |
| P-24 | 跨层多中断 `resume` map（by id） | B10F1 增量节 §九锚点 + 上游中断面（clarify 探针） | async 镜像（bundle / 种子 map / `task_key` 回填 / `_pending_interrupts` 计数） | SAME | — |
| P-25 | 并发失败 / 取消 / 异常选择（done-set 语义） | `_runner.py:482-484`（`asyncio.wait(..., return_when=FIRST_COMPLETED)` · 异常选择不确定 · 2026-12-17 实测）· `_retry.py:315,777-793`（`cancelling()` 判别） | freegraph B12F1 确定性口径的 async 对位（节点名序首异常 + 其余附注 + 首败取消兄弟并等待清理） | STRICTER（✅ Q5 已裁决 A） | 发起者 2026-12-17 拍板「确定性比上游更严格」；宪法 v1.14.0 判据不弱 + B12F1 冻结测试在案 ⇒ 不照抄上游不确定性（Clarifications 节留档） |
| P-26 | `refresh_on="auto"` 五信号（state writes / async stream chunks / 子任务调度 / stream-writer 调用 / 回调事件） | `_retry.py:215` 区段 + `fault-tolerance.md:210` | 无 LangChain callback 生态 ⇒ freegraph 对位映射（自研区登记） | DIFF | 自研区 ②（生态缺失的对位映射）⇒ X-03；plan 轮以上游实证钉死 |
| P-27 | `aget_graph` / `aget_subgraphs` / `aclear_cache` | `main.py:873` / `:1115`（clarify 重核）/ `:4155` | 不新增公开面（B22F1 / B23F1「无 async 镜像义务」裁定 · 静态只读面） | DIFF | 能力边界如实登记（B7F3 X-7 先例口径 · 非「更严」）⇒ X-04 |
| P-28 | async OTLP / async 可观测后端 | 上游内核零 OTLP（B21F1 E-8） | 不做 async OTLP 导出变体 · trace / span 同步回调面不改型 | SAME | 无上游镜像义务 |

### 差分场景组 *(mandatory)*

| # | 场景 | 断言（节点序列 / 最终状态 / 失败与否） | 判词 |
|---|---|---|---|
| D-01 | async 节点 + sync 节点混排图 `ainvoke` vs 同步 `invoke` 双跑 | 终态逐键一致 · 异常 / `__interrupt__` 形态一致 · checkpointer 记录一致 | SAME |
| D-02 | `max_concurrency` 并发上限（受控 sleep 节点计数峰值） | 峰值 ≤ 上限 / 不设限 == N · 无悬挂 task | SAME |
| D-03 | 首败取消兄弟 + 异常确定性（多节点并发失败） | 异常类型 / 消息 / 节点名序选择顺序逐项断言（freegraph 确定性口径 · Q5=A） | STRICTER（✅ 已裁决） |
| D-04 | `run_timeout` 真跑计时（短超时） | `NodeTimeoutError` 六字段 · `kind` / `elapsed` · writes 清除 · 重试时钟重置 | SAME |
| D-05 | `idle_timeout` + `refresh_on`（auto / heartbeat · Q1 面） | 先触发者生效 · 刷新信号生效 / 不触发两态 | SAME |
| D-06 | `Send.timeout` 优先级（Send > 节点策略 · 省略回落）+ sync 目标安全网 | 生效取值一致 · 安全网 `ValueError` 文案逐字 | SAME |
| D-07 | 用户自抛 `asyncio.CancelledError` ⇒ `NodeCancelledError` | 失败路径（重试 / handler / 快照）参与一致 · 与框架取消可区分 | SAME |
| D-08 | `astream` 7 mode × v2 信封 × `subgraphs=True` vs 同步 `stream` | 事件序列 / 信封形状 / `(ns, 信封)` 元组逐项一致 | SAME |
| D-09 | `astream_events(v3)` 投影 vs 同步 `stream_events` | 事件对拍一致 · 惰性 · 单消费者 · `.subgraphs` / `.messages` 恒空 | SAME |
| D-10 | 超时 × retry × error_handler 组合顺序（async） | 事件序 [尝试×N, handler] 逐字（B29F1 P-17 对位） | SAME |
| D-11 | `MemorySaver` / `AsyncSqliteSaver` 十法逐法 vs 同步法（+ 上游 async 可跑处） | 语义逐法同款 · 零 stub · `with_allowlist` / ns / delta history 一致 | SAME |
| D-12 | `aget_state` / `aget_state_history` / `aupdate_state` / `abulk_update_state` vs 同步 | 快照 / 历史序 / 过滤 / limit / 分支树 / `task_id` 一致 · 经 async saver（spy） | SAME |
| D-13 | `InMemoryStore` / `AsyncSqliteStore` async 全套 vs 同步（TTL / namespace / 过滤 / 排序 / 搜索 / `abatch`） | 结果 / 失败信号逐项等价 | SAME |
| D-14 | async 子图两形态 + ns / saver 继承 / 输出过滤 / stream 扇出 | 与同步逐项等价（B27F1 场景 async 复验） | SAME |
| D-15 | `Command.PARENT` async claim/delivery | 父图 update/goto 投递 / 父 ns 信封 / checkpoint 父层归属一致 | SAME |
| D-16 | 跨层多中断 `resume` map（by id）async 恢复 | bundle / 种子 map / `task_key` 回填 / `_pending_interrupts` 计数一致 | SAME |
| D-17 | async fan-out（N 并发 / 顺序 / 错误 / 中断）+ 描述符同构 | 5 必需键 + 可选 `producer_node` 逐键对拍 · 顺序 / 错误一致 | SAME |
| D-18 | 条件边 `path` 矩阵（sync / async callable / 鸭子 Runnable × sync / async 路径） | 路由 / 求值次数 / fresh 读 / 失败信号一致 | SAME |
| D-19 | defer × async（静默门 / join 变体 / Send 直触发 / `finished` 位） | 与同步 defer 语义逐项镜像 | SAME |
| D-20 | contextvars / span / trace 关联（run_id / thread_id / 父子 span / scratchpad 隔离） | trace 记录与同步同构 · 中断现场跨层可见性一致 | SAME |
| D-21 | 调用方取消（cancel 宿主 task）与资源清理 | 零悬挂 task / contextvars token 恢复 / checkpointer 无半写 | SAME |
| D-22 | 同步面零回归快照对拍（`stream` / `stream_events` / `invoke` 既有断言） | 既有序列 / 信封 / 计数逐字不变 | SAME |

⇒ **落点**：`tests/differential/test_b30f1_*_parity.py`（前缀纪律 · 场景组拆分）⇒
**CI 的 Linux 全量档真跑**（上游缺席即 skip · 沿用 B5F2 纪律 · 复用 `parity_probe.py` /
`driver.py` 既有 harness · B28F1 / B29F1 先例）。判词三态 SAME / DIFF / DIFF（更严）均须
登记依据。

### 偏离登记 *(仅限三类 · 其余一律照抄)*

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| X-01 | 自研区 ①（零依赖硬约束） | P-14：上游以 `RunnableCallable`（langchain-core `Runnable` 子类）承载条件边可调用体 | 零依赖红线 ⇒ 零依赖鸭子类型（`.invoke` / `.ainvoke` 形态判别 · `is_async_callable` 对位）· 不引 langchain-core `Runnable` 本体 | 本 feature 登记 · B8F1 余量承接注记同批更新 · 行为面差分对拍 |
| X-02 | 自研区 ①（零依赖硬约束） | P-21：上游 `AsyncSqliteSaver` / `AsyncSqliteStore` 以 `aiosqlite` 独立类承载 | 零依赖红线 ⇒ 禁 `aiosqlite` ⇒ `asyncio.to_thread` 卸载既有同步实现（单连接 + `threading.Lock` 线程安全模型复用）· ✅ Q4 已裁决 A：**类形态照抄上游**（新增独立同名类 · 偏离仅限内部实现）· **协议接缝（IC-1 裁决 A）**：`Checkpointer` / `Store` 是 `@runtime_checkable` 协议 ⇒ 同步类 `SqliteSaver` / `SqliteStore` 亦承载同款 async 十法/六法（`to_thread` 委托），独立同名类继承之（保留 Q4=A 独立类名 + async `from_conn_string`）⇒ `isinstance(SqliteSaver, Checkpointer)` 等既有判据零破坏 | 本 feature 登记 · 公开面代价（`AsyncSqliteSaver` / `AsyncSqliteStore` 两符号）计入 Q3 契约修订 + 一次追认 |
| X-03 | 自研区 ②（生态缺失对位映射） | P-26：上游 `refresh_on="auto"` 的 idle 刷新信号含 LangChain callback 事件（freegraph 无该生态） | 五信号中无 callback 对位者以 freegraph 等价信号映射（state writes / stream chunks / 子任务调度 / stream-writer 调用）· plan 轮以上游实证钉死 | 本 feature 登记 · plan 轮细化 |
| X-04 | 能力边界（B7F3 X-7 先例口径 · 非「更严」） | P-27：上游有 `aget_graph` / `aget_subgraphs` / `aclear_cache` 公开面 | B22F1 / B23F1 既有「无 async 镜像义务」裁定（静态同步面）· `get_subgraphs` 保持内部（B34F1 裁定不公开）· 不新增公开面（除非 clarify 明确反转） | 如实登记 · COMPAT 维护轮核对（Q3 边界确认） |
| X-05 | 能力边界（同上） | async OTLP 导出变体 / `astream_events` 控制面（`abort` / `interleave` / `lifecycle`）/ `transformers` 消费面 / `Runtime.server_info` / `control` / functional API / `RunControl` | B21F1 FR-013 同步锁定 · B8F2 X-7 边界 · X-7 / B29F1 X-04 既有裁定 · 需扩走契约修订 | 如实登记（上游跟踪义务 · MUST NOT 静默吸收） |
| X-06 | 自研区 · 结构性（plan 新增 · 可观察面 SAME） | P-03：上游 `AsyncGraphRunStream` 内部为 `StreamMux` / `StreamChannel` 多路复用器 | freegraph v1 无 `transformers` / 控制面消费方（X-05）⇒ Mux 无消费者（复制即死代码）；内部 = 同步 `GraphRunStream` 缓冲泵异步对位（调用方驱动 · 单消费者 · 惰性）；**可观察面逐字对齐**（投影类型镜像同步 · 契约 I-13…I-18 · D-09 对拍） | 本 feature 登记 · 追认覆盖 |
| X-07 | 自研区 · 结构性（plan 新增 · 可观察行为 SAME） | P-06：上游 `_algo.py` 预拆分共享规划逻辑 | freegraph 同步 `_run_round` 为单体（重拆触冻结同步面 · FR-040 红线）⇒ 轮次/循环阶段结构 copy-adapt + 纯函数最大化复用（通道 / 选择 / 账本 / 门控 / 信封全复用）+ D-01 / D-22 双跑漂移守卫 | 本 feature 登记 · 追认覆盖 |

> 三态标注一致性（原则 XI v1.12.0 补）：对照表标 DIFF / STRICTER 的 P-14 / P-21 / P-25 /
> P-26 / P-27 均有本表对应行（X-01 / X-02 / P-25 行内裁决理由 / X-03 / X-04）；结构性
> 登记 X-06 / X-07 对应 P-03 / P-06（可观察行为 SAME · 判词以 D 组对拍为准）；反向每条
> 登记均有对照表对应行。P-25 判词已经 2026-12-17 clarify 轮用户裁决钉死 = STRICTER（Q5=A）。

### 破冻结面的回溯修订清单 *(若有)*

| 冻结面 | 回溯修订位置 | 冻结断言处置 | 追认 |
|---|---|---|---|
| `Checkpointer` 协议（contracts/protocols.py · 十三法冻结面） | `specs/b2f1-contracts-protocols/spec.md` 增量节 + `contracts/protocols.py` docstring + 字段契约 | **拆分而不删**（+恰十法 async · additive） | 追认文字落 `harness/verification/B30F1/manual-verification.md`（一次签署） |
| `Store` 协议（六法 + `batch` ops 族） | 同上 + B31F1 承接注记（义务 #13 销账） | **拆分而不删**（+`abatch` + 便捷族 · additive） | 同上 |
| `CompiledGraph` 协议（八同步方法） | 同上 + `public-api-snapshot.txt` / `tests/facade/test_api_snapshot.py` | **拆分而不删**（+七 async 方法 · additive） | 同上 |
| `Runtime` 5 字段（X-7 注记） | B7F3 spec 增量节 + `tests/facade/test_runtime_fields.py` 冻结断言 | **拆分而不删**（✅ Q1 已裁决：+`heartbeat` additive · X-7 注记更新 · `server_info` / `control` 仍不交付） | 同上 |
| 契约层 / 门面 / runtime / observability 计数（现值 50 / 11 / 32 / 8 · 2026-12-17 实测确认） | `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` + 快照测试 + COMPAT 机读段 | 计数**只增** · 新符号（`AsyncGraphRunStream` / `NodeCancelledError` / `AsyncSqliteSaver` / `AsyncSqliteStore`（✅ Q4 已裁决））逐个登记 | 同上（一次追认覆盖） |
| 同步冻结数据类字段（`Span` 11 / `TraceSink` 3 / `TraceRecord` 14 / `TraceQuery` 5 / `RunConfig` 9 / `PregelTask` 7 / `StateSnapshot` 8 / `StateUpdate` 3 / `Graph` / `Node` / `Edge` / `Command` / `Send` / `TimeoutPolicy`） | **不改**（零破） | 既有断言只增不改 | — |

## Requirements *(mandatory)*

### Functional Requirements

**A. 异步执行内核（L2 · ✅ Q2 已裁决 = A）**

- **FR-001**: 系统 MUST 提供 native-asyncio 异步执行路径：`async def` 节点与返回 awaitable 的可调用体在调用方事件循环上并发执行；MUST NOT 在库内 `asyncio.run` / 另建事件循环 / 起后台线程。
- **FR-002**: 异步内核 MUST 与同步内核语义逐项等价：super-step 轮次原子性 / 节点名序写入 / 触发与屏障 / 通道与归约 / 稀疏读 / 递归上限 / `max_concurrency` / `defer` / `interrupt` / `resume` / `Command`（含 `PARENT`）/ `Send` fan-out / 错误语义 / 状态快照与持久化；MUST NOT 重写通道语义（复用同步纯规划 / 触发 / 提交通道逻辑 · 上游 `_algo.py` 零 async 同款分工）。
- **FR-003**: 同步可调用体（节点 / 条件边 path）作为 async 运行路径被调项 MUST 可用；执行方式 ✅ 已按上游实证钉死 = **直接在事件循环内调用**（上游 `_runnable.py:454-455`：`if not self.afunc: return self.invoke(...)` · 同步函数直接调 · 阻塞循环即上游怪癖照抄 · MUST NOT 擅自上线程池「优化」）。
- **FR-004**: async 并发 MUST 受 `max_concurrency` 约束（asyncio 并发控制 · 上游 `Semaphore`/`gated` 同款）；首个真实失败时兄弟任务的取消 / 等待语义、中断与真异常优先级 MUST 沿用 B12F1 同步契约（X-1…X-6）的 async 对位；**异常选择确定性（✅ Q5 已裁决 A · STRICTER）**：首败取消兄弟任务并等待清理完毕后按**节点名序**选首个异常抛出、其余失败附注（不照抄上游 `FIRST_COMPLETED` 不确定性 · DIFF（更严）登记于 P-25）；用户自抛 `asyncio.CancelledError` 判别照抄上游 `task.cancelling()` 计数（`cancelling() == 0` ⇒ `NodeCancelledError`）。
- **FR-005**: 系统 MUST 提供 async 重试引擎：`RetryPolicy` 多策略 / 退避 / 加性 jitter 怪癖 / `on_attempt` 推进 `ExecutionInfo.node_attempt` 与 `node_first_attempt_time` / `GraphInterrupt` 与 `ParentCommand` 直通 / `asyncio.sleep` 非阻塞 / 可注入 seam（B29F1 语义的 async 对位 · 逐字同款）。
- **FR-006**: 节点策略 MUST 在 async 路径全量生效：`retry_policy` / `cache_policy`（节点缓存 async 路径可用 · B7F2 DD-23 承接）/ `error_handler`（含 `NodeError` 注入）/ `timeout`（见 D 组）/ `trace_policy` / `input_schema`；同步节点在 async 路径的常规行为与上游一致。
- **FR-007**: 异步工程纪律 MUST 满足：不泄漏未 await 协程 / 悬挂 task；取消路径 MUST 清理资源并恢复 contextvars token；流式惰性无后台线程；标准库 asyncio 原语优先（具体原语选择归 plan）。

**B. `CompiledGraph` 异步门面（L3）**

- **FR-008**: `CompiledGraph` MUST 提供 `ainvoke(input, config=None, *, context=None)`：与 `invoke` 同参、同终态、同异常、同 `__interrupt__` 形态。
- **FR-009**: MUST 提供 `astream(input, config=None, *, stream_mode=None, version="v1", subgraphs=False, context=None)` 异步迭代器：7 mode（`values` / `updates` / `messages` / `custom` / `checkpoints` / `tasks` / `debug`）· v2 统一信封（含 `run_id` / `thread_id`）· `subgraphs=True` 时 `(ns, 信封)` 二元元组——与同步 `stream` 逐项同形。
- **FR-010**: MUST 提供 `astream_events(input, config=None, *, version="v3", **kwargs: Any)`：返回异步投影对象（`AsyncGraphRunStream` · 上游同名 · 可 await 取得 · 可作 async 上下文管理器 · 异步求值 / 异步迭代 / 单消费者 / 惰性驱动）；`.subgraphs` 恒空、`.messages` 恒空边界保持；`version` 面按 v3-only（Q3=A · B8F2 裁定 12 同款）；**未承载参数显式拒绝**（`**kwargs` 非空 ⇒ `TypeError` 同文案口径）与 beta 警告沿同步 `stream_events`（`:1657-1681`）同款（IC-3 裁决 A）。
- **FR-011**: MUST 提供状态面异步方法：`aget_state(config, *, subgraphs=False)` · `aget_state_history(config, *, filter=None, before=None, limit=None)`（异步迭代器）· `aupdate_state(config, values, as_node=None, *, task_id=None)` · `abulk_update_state(config, supersteps)`——语义与同步版同款（B16F1 D-06 · 不得另写）。
- **FR-012**: 异步门面 MUST NOT 擅自扩上游未承接参数（如 `interrupt_before` / `interrupt_after` / `durability` / `control` / `print_mode` 等）——以 freegraph 同步签名冻结面为准；需补走契约修订。
- **FR-013**: 同步 `stream` / `stream_events` / `invoke` / 状态面的既有行为、信封形状、计数 MUST 逐字不变（零回归）。

**C. 异步持久化（L4 · Checkpointer）**

- **FR-014**: `Checkpointer` 协议 MUST 冻结**恰十法** async 签名：`aget` / `aget_tuple` / `alist` / `aput` / `aput_writes` / `adelete_thread` / `adelete_for_runs` / `acopy_thread` / `aprune` / `aget_delta_channel_history`；上游无 async 对应物的三法（`config_specs` / `get_next_version` / `with_allowlist`）MUST NOT 杜撰 async 签名（B2F1 FR-201 ①）。
- **FR-015**: `MemorySaver`（`InMemorySaver` 同别名）MUST 提供十法真实现（零 `NotImplementedError` stub · 语义与各自同步法逐法同款 · 含 `delete_for_runs` / `copy_thread` / `prune` 自研法 async 等价 · `with_allowlist` 克隆传递）。
- **FR-016**: SQLite saver 的 async 十法真实现：**`SqliteSaver` 同步类本身亦承载十法 async**（`asyncio.to_thread` 卸载 · 仅标准库 · 复用单连接 + `threading.Lock` + `check_same_thread=False` 既有线程安全模型 · 禁 `aiosqlite` 及任何第三方依赖 · `alist` 以异步生成器逐项产出 · `on_checkpoint` / ns / delta history 语义同款）——因 `Checkpointer` 为 `@runtime_checkable` 协议 ⇒ 同步类 MUST 继续满足 `isinstance(SqliteSaver(...), Checkpointer)` 与 `compile(checkpointer=SqliteSaver(...))`（IC-1 裁决 A · FR-040 零破坏）；**新增独立同名类 `AsyncSqliteSaver(SqliteSaver)`** 继承之（✅ Q4 已裁决 A · 同名 import 形态对齐 · 提供 async `from_conn_string` 上下文管理器对位 · 零逻辑复制）。
- **FR-017**: 异步状态读取 / 时间旅行（`aget_state` / `aget_state_history` / `aupdate_state` / `abulk_update_state`）MUST 经 checkpointer 的 async 方法执行（MUST NOT 绕过 async saver 直接调同步方法）；分支树 / `parent_config` / `task_id` / 时间戳与同步版逐项一致。

**D. 超时执行（GAP-1 计时强制 · B29F1 承接）**

- **FR-018**: async 节点 + `TimeoutPolicy`（`run_timeout` / `idle_timeout` / `refresh_on="auto" | "heartbeat"`）MUST 真实计时：超时 ⇒ 取消该 attempt（asyncio cancellation）· 清除失败尝试 writes · 抛 `NodeTimeoutError`（六字段 / 不继承 `TimeoutError` / 可进重试判定）；`run_timeout` 与 `idle_timeout` 同施 ⇒ 先触发者生效；每次新 attempt 重置时钟。
- **FR-019**: `Send.timeout` 优先级 MUST：Send 携带 > 目标节点 `timeout` 策略；省略回落节点策略；`Send.timeout` 落 sync 目标仍为运行期安全网 `ValueError`（B29F1 判据不弱化）；sync 节点 + `timeout` 的 compile 拒绝文案逐字保持；MUST NOT 为 sync 路径加线程看门狗。
- **FR-020**: 组合顺序 MUST：任何异常（含 `NodeTimeoutError`）⇒ retry 判定 ⇒ 耗尽后才 `error_handler`；超时取消后 MUST NOT 残留写入 / 悬挂任务。
- **FR-021**: 用户节点体自抛 `asyncio.CancelledError` MUST 按上游转换为节点失败（`NodeCancelledError` · 上游 `errors.py:168` / `_retry.py` CancelledError 分支对位）· 与框架自身取消（兄弟失败 / 超时）区分；异常载体新增走契约修订（Q3/Q5 联动）。
- **FR-022**: `refresh_on="auto"` 的 idleness 刷新信号 MUST 按上游五信号（state writes / async stream chunks / 子任务调度 / stream-writer 调用 / 回调事件）的 freegraph 对位映射实现（无 LangChain callback 生态 ⇒ 自研区 ② · X-03 登记 · 精确信号映射 plan 轮以上游实证钉死）；`refresh_on="heartbeat"` ✅ Q1 已裁决 = 兑现 `Runtime.heartbeat` 进度信号（见 FR-035）。

**E. 异步 Store（L4）**

- **FR-023**: `Store` 协议 MUST 补 `abatch`（B2F1 FR-201 ② · 上游 `BaseStore.abatch` 抽象对位）及上游同款默认 async 便捷方法族（`aget` / `asearch` / `aput` / `adelete` / `alist_namespaces`）。
- **FR-024**: `InMemoryStore` MUST 提供 async 全套真实现：与同步面逐项等价（namespace 校验 / `Item` / ops 族 / TTL / 刷新语义 / 检索 / 过滤 / 分页 / 排序 / `IndexConfig` 语义搜索 async 面 / 失败信号）；embedding 鸭子调用兼容口径按上游 `store/memory/__init__.py:296 _aembed_search_queries` 实现钉死（plan 轮 · 不兼容则显式失败并登记）。
- **FR-025**: SQLite store 的 async 全套真实现：**`SqliteStore` 同步类本身亦承载六法 async**（零第三方依赖 · `asyncio.to_thread` 卸载 · 与同步面逐项等价（同上全项））——因 `Store` 为 `@runtime_checkable` 协议 ⇒ 同步类 MUST 继续满足 `isinstance(SqliteStore(...), Store)`（IC-1 裁决 A · FR-040 零破坏）；**新增独立同名类 `AsyncSqliteStore(SqliteStore)`** 继承之（✅ Q4 已裁决 A · 同名 import 形态对齐 · 提供 async `from_conn_string` 上下文管理器对位 · 零逻辑复制）。
- **FR-026**: `AsyncSqliteSaver` / `AsyncSqliteStore` 两个新公开符号 MUST 与上游 `sqlite/aio.py` 同名类形态逐字对齐（类名 / import 形态 · ✅ Q4 已裁决 A）· 各自提供 async `from_conn_string` 上下文管理器（产出本类实例对位）· 计入 Q3 契约修订 + 一次追认 · 且 MUST NOT 漏掉 B31F1 承接义务 #13 的母版指向（销账口径登记）。
- **FR-027**: 异步节点内 `runtime.store` / `get_store()` MUST 真实可用（contextvars 在 asyncio task 中传递）。

**F. 异步子图 / 跨层中断 / fan-out（L2 / L3）**

- **FR-028**: async 子图变体 MUST 复用同一 wrapper 职责（B27F1 W4 镜像）：父 ns → 子 ns / 父 saver 补丁 / stream 扇出 / 嵌套旗标 / `ainvoke` / `astream` 子图执行入口 / 父键过滤 / resume 种子 / 冒泡载荷写回 / 输出过滤；两形态（编译子图作节点 / 节点内调用）在 async 路径同款。
- **FR-029**: `Command.PARENT` 的 async claim/delivery MUST 与同步等价（B9F1 镜像 · 上游 `_retry.py` PARENT 分支对位）；跨层多中断 `resume` map（by id）MUST 镜像（bundle 分发 / 种子 map 化 / fan-out 账本 `task_key` 回填 / `_pending_interrupts` 如实计数 · B10F1 增量 §九）——MUST NOT 另造第二套机制（复用 `_ns` 等既有载体）。
- **FR-030**: async fan-out（GAP-3）：`ainvoke` / `astream` 下 N 个 `Send` 任务并发、顺序 / 错误 / 中断 MUST 与同步逐项等价；异步任务 fan-out 描述符 MUST 与同步同构（5 必需键 + 可选 `producer_node` · 同一导出公式）；描述符不在 `stream(mode="tasks")` 内联（B11F1 §C.4 边界保持）。
- **FR-031**: defer 语义（B28F1：全图静默门 / join defer 变体 / `Send` 直触发例外 / `finished` 位）MUST 在 async 路径逐项镜像。

**G. 条件边 async 与同步鸭子 `Runnable`（B8F1 余量）**

- **FR-032**: 同步路径 `add_conditional_edges` 的 `path` MUST 接受同步鸭子 `Runnable`（具 `.invoke` 形态 · 零依赖鸭子类型 · 非 langchain-core `Runnable` 本体 · 对齐上游 `RunnableCallable`）。
- **FR-033**: async 路径 `path` MUST 接受 async callable（`async def` / 返回 awaitable · 单参 / 双参 `config` 注入形态保持）；同步 callable 与鸭子 `Runnable` 在 async 路径同样可用（有 `.ainvoke` 优先 await · 否则按上游 `_aroute` 语义）。
- **FR-034**: 条件边返回值解析（`path_map` / 序列 / `END` / `Send` / 未知目标显式失败）与 fresh 读语义 / 每条边各求值一次 MUST 与 B8F1 既有判据不变（async 求值正确 await）。

**H. 上下文 / 可观测 / 注入（L2 / L5）**

- **FR-035**: 节点注入面（`runtime: Runtime` / `stream_writer` / `error: NodeError` · 签名检测规则照 B7F3 / B29F1）MUST 在 async 节点与 sync 节点（async 运行路径）同款；`Runtime` MUST additive 补 `heartbeat` 超时进度信号（✅ Q1 已裁决：仅超时进度 · X-7 注记 + 冻结断言 + 契约同批更新；`server_info` / `control` 维持不交付 · 不造假效果）。
- **FR-036**: 运行级 contextvars（trace `run_id` / `thread_id` / `context` / `store` / stream writer / `ExecutionInfo` / ns / 子图事件收集器 / 中断现场表）MUST 在 asyncio 任务间按 Python ≥3.11 语义正确传递；任务级中断 scratchpad 隔离且可被父循环读取（与 sync 线程池显式传播口径等价 · clarify 实测钉死）。
- **FR-037**: span / `ExecutionInfo` / `TraceRecord` / `TraceSink` / `current_span` MUST 在 async 路径保持 run_id/thread_id/父子 span 关联与 `trace_policy` 行为（B18F1 / B19F1 / B29F1 既有契约零破）；可观测同步回调 / 存储不改型（async wrapper 默认不做 · 归 clarify 边界确认）。

**I. 红线与治理（全组 MUST）**

- **FR-038**: 零依赖红线：`dependencies = []` 不变；只用标准库；禁新增第三方运行时依赖或 extra（`[otlp]` 仍是唯一具名例外）；禁 `anyio` / `aiosqlite` / `asyncpg` / `aiofiles` / `httpx` 等；禁 import `langchain*` / `langsmith` / `langgraph*`；Python >=3.11。
- **FR-039**: 零出站红线：默认路径框架出站 == 0（G27 / G28 保持）；async API 不监听端口 / 不主动建网络连接 / 不读环境变量（G24）。
- **FR-040**: 同步面零破坏 / 冻结面逐字不破：既有同步方法签名、返回形态、事件信封、异常类型与消息、全部冻结数据类字段逐字保持；既有测试断言只增不改；拆分而不删 + 判据不弱于原判据。
- **FR-041**: 契约层纪律：新文件按层注册表登记（G25 / G2）· 源文件署名头（G5 / G20 / G30）· L1 零内部/第三方 import · 协议成员变更同步字段契约 / docstring / 冻结断言；新增公开符号 MUST 走契约修订 + 更新 `public-api-snapshot.txt` / API 快照测试 / 矩阵 + 一次追认（未追认前 MUST NOT 合入）；公开面计数（门面 11 / 契约层 50 / runtime 32 / observability 8 · 2026-12-17 实测确认）在实现轮重测并登记变化。
- **FR-042**: 差分纪律：MUST 有 `tests/differential/test_b30f1_*_parity.py` 场景组（上游缺席即 skip）；覆盖上方差分场景组 D-01…D-22；判词三态登记依据。
- **FR-043**: 验收与销账：MUST 交付 `harness/verification/B30F1/{acceptance.py, manual-verification.md}`（五段式 · 扫描清单沙箱实测列全）；`COMPAT.md` B30F1 行 + 步 28 + 相关承接行（B2F1 / B8F1 / B8F2 / B12F1 / B14F1 / B15F1 / B16F1 / B11F1 / B27F1 / B9F1 / B10F1 / B29F1 / B31F1 / B28F1 等）按不重复销账口径更新；B25F1 承接注记同批更新。
- **FR-044**: 异步不越界：不重写 sync 语义 / 不改 sync 公开面 / 不实现上游未承接参数 / 不承接 `.subgraphs` v3 投影 / 不做 async OTLP 导出变体 / 不实现 `astream_events` 控制面与 `transformers` 消费面 / 不实现 `RunControl` 与 functional API / 零 UI 代码 / `harness/demo/target.py` 零改动。

### Key Entities

- **AsyncGraphRunStream**：`astream_events(version="v3")` 返回的异步事件投影对象（新公开符号 · 上游 `stream/run_stream.py:320` 同名对位 · 可 await 取得）——投影类型**镜像同步 `GraphRunStream`**（AM-1 裁决 A）：`values` = 单消费者异步迭代器属性（产出 values 事件的 `data` · 二次迭代 `RuntimeError`）· `messages` / `subgraphs` = 恒空异步迭代器 · `extensions` = 空 Mapping · `output()` / `interrupted()` / `interrupts()` = 幂等异步协程 · `__aiter__` 原始 v2 信封（单消费者）· `__aenter__` / `__aexit__`（= `abort()`）· 惰性驱动无后台线程。
- **NodeCancelledError**：用户节点体自抛 `asyncio.CancelledError` 的转换载体（新符号 · 上游 `errors.py:168` 对位）——进常规失败路径（重试 / handler / 快照）· 与框架取消可区分。
- **AsyncSqliteSaver / AsyncSqliteStore**：SQLite 持久化的异步载体（新公开符号 ×2 · ✅ Q4 已裁决 A · 上游 `sqlite/aio.py` 同名类形态对位）——继承各自同步类 · 薄 async 包装（`asyncio.to_thread` 卸载）· 发起者理由：async 是独立体系 · 独立类使开发者易把握代码执行效果。
- **Checkpointer async 十法**：`Checkpointer` 协议 additive 冻结的恰十法 async 签名（FR-014）——`MemorySaver`（直接实现）/ `AsyncSqliteSaver`（独立类）真实现 · 三法不杜撰。
- **Store async 族**：`Store` 协议 `abatch` + `aget` / `asearch` / `aput` / `adelete` / `alist_namespaces`（FR-023）——双 store 真实现 · ops 族语义沿用。
- **异步执行内核（L2 私有模块）**：async 调度 / 并发 / 取消 / 超时 / 重试 / 扇出的内部引擎——与同步内核共享通道 / 归约 / 触发语义（具体落点归 plan）。
- **fan-out 描述符（同构）**：async 任务导出描述符（5 必需键 + 可选 `producer_node`）——与同步共用同一导出公式（GAP-3）。
- **Runtime**：+`heartbeat` additive 字段（✅ Q1 已裁决）——仅超时进度信号（idle 时钟手动刷新 · 尝试外 no-op · 上游 `_no_op_heartbeat` 缺省同款）；`server_info` / `control` 维持不交付。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**（A1）: 同图 sync vs async 双跑对拍 100% SAME（终态 / 异常 / `__interrupt__` / 事件序）；并发度峰值计数断言通过；悬挂 task 计数 == 0。
- **SC-002**（A2）: `astream` 7 mode × v2 信封 × subgraphs 与同步 `stream` 事件序列逐项一致（100%）；`astream_events` v3 投影与 `stream_events` 对拍一致；同步流式既有测试 100% 通过（零回归）。
- **SC-003**（A3）: `max_concurrency` 上限违例次数 == 0；首败取消场景异常选择与登记判词一致率 100%；pending task 泄漏 == 0。
- **SC-004**（A4 · GAP-1）: 短超时真跑测试中 `NodeTimeoutError` 六字段断言通过率 100%；取消后残留 writes == 0；`Send.timeout` 优先级双路径（Send 携带 / 省略回落）断言通过；sync 拒绝文案逐字一致。
- **SC-005**（A5）: `Checkpointer` 协议 async 成员数 == 10（恰十法 · 三法零杜撰）；双 saver 十法用例全绿且零 stub；`aget_state` 族与同步对应方法结果一致率 100%；async saver spy 断言零旁路。
- **SC-006**（A6）: `Store` 协议 async 成员断言通过；双 store 逐法用例（TTL / namespace / 过滤 / 排序 / 搜索 / `abatch` / 失败信号）全绿；async 节点内 `runtime.store` 实测可用率 100%。
- **SC-007**（A7）: 子图 / 跨层中断 / fan-out async 用例全绿；fan-out 描述符逐键对拍一致率 100%（5 必需键 + 可选 `producer_node`）；`task_key` 回填丢失 == 0；`_pending_interrupts` 计数正确。
- **SC-008**（A8）: 条件边矩阵（3 形态 × 2 路径）全绿；B8F1 既有判定零弱化；鸭子形态零 langchain import（扫描断言）。
- **SC-009**（A9）: contextvars / span 父子 / trace 关联 / interrupt 跨层用例全绿；G24 / G25 / G27 / G28 门禁绿。
- **SC-010**（A10）: `dependencies == []`；`src/` 第三方 import 计数 == 0；同步全量回归通过率 100%（零回退）；`target.py` diff == 0；G1–G30 全绿。
- **SC-011**: 差分场景组 D-01…D-22 全部落地且判词登记完整（SAME / DIFF / DIFF（更严）均附依据）；上游缺席环境 skip 不红。
- **SC-012**: 契约快照 / API 矩阵 / 冻结断言更新完成且一次追认签署（`harness/verification/B30F1/manual-verification.md`）；公开面计数变化如实登记。
- **SC-013**: COMPAT B30F1 行 + 步 28 及全部相关承接行销账（不重复销账口径）；B25F1 承接注记更新完成。
- **SC-014**: v1 余量闭合核对：§4 承接清单 21 项逐条兑现或显式登记边界（零「转交下一棒」· 零「留给 v2」措辞）。

## Assumptions

- **决策点裁决**：Q1–Q5 已于 2026-12-17 clarify 轮全部裁决（见 Clarifications 节）：Q1 /
  Q2 / Q3 与 FR-003 / FR-021 机制 / Q4 卸载子项按收窄纪律自动裁决（上游有答案 ⇒ 照抄）；
  Q5（确定性 STRICTER）与 Q4 类形态（独立同名类 `AsyncSqliteSaver` / `AsyncSqliteStore`）
  经发起者提问拍板（均 = A）——若 plan 轮发现新分叉按同纪律处理。
- **上游版本钉死**：`langgraph 1.2.11`（`.venv` python3.11 实装 · 2026-12-17 锚点重核）；
  `langgraph-checkpoint-sqlite` / `langgraph.store.sqlite.aio` 本机未装 ⇒ 其锚点按
  B15F1 / B31F1 既有取证 + clarify 轮可用源码重核，不据推理写死。
- **行号重核记录**：本轮已重核 P-01…P-28 中全部本机可核锚点；两处提示词行号订正
  （`batch.py:59` / `_dedupe_ops :289`）已写入 P-19；其余标「clarify 重核 / 探针」的行号
  在 clarify / plan 轮以实测钉死（行为断言 MUST 有实测支撑 · 只读源码不足以支撑）。
- **公开面计数**：门面 11 / 契约层 50 / runtime 32 / observability 8 / persistence 6 已
  于 2026-12-17 实测确认（本 spec 引用值）；COMPAT 机读段 57 行为参考值，实现轮重测。
- **步号口径**：按 COMPAT 2026-12-17 重排后序（步 28 B30F1 → 步 29 B25F1 → 步 30
  B34F1）；旧文「B30F1 步 29」等一律按重排后序重读。
- **权威口径**：立项书 §5.2 无 B30F1 行 ⇒ COMPAT v1 圆满清单 = 唯一权威；行业定位报告
  仅取分析框架（现状快照已被取代）。
- **规模与排期**：~3,000–5,000 行 / 6–10 人日为建议值（立项核实项 · 跨 L1–L5 全层联动）。
- **同步面基线**：步 1–27 全部同步面已交付并冻结（前置成立 · 立项即开工）。
- **测试环境**：差分对拍在 CI Linux 全量档真跑（上游缺席即 skip）；计时类测试用短超时
  + 可注入 seam 保证确定性。
- **零 UI / 零 server**：本 feature 只做库内 async API；文档 / 示例归 B34F1（步 30）。
- **分析轮裁决回填（2026-12-18 · `/speckit.analyze` 后发起者授权修订）**：IC-1（协议
  `@runtime_checkable` 接缝 ⇒ 同步类 `SqliteSaver` / `SqliteStore` 亦承载 async 十法/六法 ·
  `AsyncSqliteSaver` / `AsyncSqliteStore` 独立同名子类继承之 · 保住 `isinstance` 与同步
  `compile(checkpointer=SqliteSaver(...))` 零破坏）· IC-2（`Runtime.heartbeat` 注入通道 =
  私有 contextvar：`runtime/_execution_info.py` + `_HEARTBEAT` / `bind_heartbeat` /
  `get_heartbeat` · 计时尝试期 `with bind_heartbeat(scope.touch)` · `_wrap_node_action`
  构造 `Runtime` 时读取 · 不复制上游 `Runtime.replace` / `_RuntimeOverrides`）· IC-3
  （`astream_events` 签名补 `**kwargs: Any` + 显式 `TypeError` 拒绝 + beta 警告 · 与同步
  `stream_events` 同口径）· AM-1（`AsyncGraphRunStream` 投影类型镜像同步 `GraphRunStream`）——
  以上均已回填三件套（spec / plan / tasks）与 contracts / data-model / research。

---

> **承接注记（2026-12-20 · B15F1 通用 duck-typed 序列化增量 · 承接-9）**：
> B15F1 增量新增 `SqliteSaver.with_registered_types` / `TypeCodec`（通用 duck-typed 持久化序列化）
> —— `AsyncSqliteSaver(SqliteSaver)` **继承即得**（`asyncio.to_thread` 委托同步实现 · **零第二套
> 序列化实现** · 本 feature 的 async 十法判据不变）。**回归义务**：async 侧已登记类型往返与同步侧
> 逐项一致（B15F1 SC-119 · 差分 D-31 已覆盖 `aput` / `aget_tuple` 往返）。详见
> `specs/b15f1-sqlite-saver-state-history/spec.md` 增量节（2026-12-20）承接-9。
> **知情注记（2026-12-21 · B14F1 `CheckpointTupleShape` 只读属性类型兼容修正 · spec R-20）**：
> B14F1 增量（2026-12-21）把形状镜像 `CheckpointTupleShape` 三成员改为**只读 `@property`**
> 声明（typing-only · **运行期行为零变化**）—— 本 feature 的 `aget_tuple` / `alist` 等 async
> 方法使用同一镜像，**返回类型引用不变 · 预期签名零改动**；修正后 `AsyncSqliteSaver`
> **静态**满足 `Checkpointer` 协议（mypy 判据 0 错 · B14F1 SC-113 · async 面静态回归由
> B14F1 2026-12-21 增量 T133③ 用例覆盖）。详见
> `specs/b14f1-checkpointer-memory-saver/spec.md` 增量节（裁定 19 / 20）。
