# B30F1 · async 全套（异步节点 / 异步调度 / 异步 checkpointer + store / 异步流式 · GAP-3 · GAP-1 计时强制）

> **状态**：✅ **已交付（2026-12-18 · COMPAT 串行步 28）**——A1…A10 全 PASS（发起者人工验收复跑通过）·
> 全量回归 **4022 passed / 21 skipped**（对照 Green Baseline 3922/21 零回退）· 差分 D-01…D-22 场景组全绿 ·
> 63/63 tasks `[X]` · 一次追认已签署（`harness/verification/B30F1/manual-verification.md`）·
> 契约层 50→52 · persistence 6→8 · `Runtime` 字段 5→6（+`heartbeat`）· COMPAT 机读段 57→59。
> ~~提示词初稿~~（历史保留 · 下方提示词正文仅作留档）。

> **本文件是 `/speckit.specify` 的提示词初稿。** 执行 `/speckit.specify` 时，
> 把下方「提示词正文」整段作为特性描述传入。
>
> | 项 | 值 |
> |---|---|
> | feature ID | `B30F1` |
> | 所属 功能块 | B30（async 全套 · v1 圆满清单新增 · COMPAT §2 新 feature 表 · **立项书 §5.2 无本行** ⇒ COMPAT v1 圆满清单 = 唯一权威） |
> | 架构层 | **全层联动**：L1 契约（async 协议成员与签名冻结 · B2F1 FR-201 唯一 owner）· L2 执行内核（native-asyncio 调度 / 并发 / 取消 / 超时 / 重试 / 扇出 / 子图）· L3 `CompiledGraph` async 门面（`ainvoke` / `astream` / `astream_events` / 状态面）· L4 持久化（`Checkpointer` 十法 async + `Store` async 全套）· L5 可观测（contextvars / span / trace 上下文保持）；具体落点由 clarify / plan 定（层注册表核对 G25 / G2） |
> | 里程碑 | v1 圆满清单 · **COMPAT 串行步 28**（U4 · **2026-12-17 重排后序**：原步 29 → 步 28 · 前置 = 步 27 同步 API 冻结后 · 全部同步面已交付） |
> | 前置依赖 | **全部同步面已交付**（步 1–27：B1F1 / B2F1 / B7F1 / B7F2 / B7F3 / B8F1 / B8F2 / B8F3 / B9F1 / B10F1 / B11F1 / B12F1 / B13F1 / B14F1 / B15F1 / B16F1 / B22F1 / B23F1 / B27F1 / B28F1 / B29F1 / B31F1 / B33F1 / B35F1 / B21F1 等）+ 承接余量：B2F1（async 契约归属）· B8F1（条件边余量）· B8F2（`astream_events` / `transformers`）· B12F1（async 并发）· B14F1 / B15F1（async 十法）· B16F1（D-06）· B11F1（GAP-3）· B27F1 / B9F1 / B10F1（async 子图镜像）· B29F1（超时计时强制 / `NodeCancelledError`）· B31F1（store async 全套）· B7F2 / B28F1 / B22F1 / B23F1 / B21F1 承接注记 |
> | 后继 | **步 29 B25F1**（终验 · MUST 覆盖 async 最终 API 面）→ **步 30 B34F1**（文档 / 示例 Feature · 以本 feature 交付后的最终 API 面为准 · 2026-12-17 重排） |
> | 规模 | 建议 ~3,000–5,000 行（实现 / 测试 / 契约文档）· 6–10 人日（**建议值 · 立项核实**；跨 L1–L5 全层联动，为 v1 剩余最大单体之一） |
> | 建议 short-name | `b30f1-async` |
> | MVP 必需（★） | **不可砍** —— 发起者 v1.0 定义①「v1 阶段就必须对齐上游 LangGraph 的**全部 runtime 能力**，不允许留给后续 v2」的直接判据（async 是上游 runtime 一等能力面）；**同一 feature 收口**多个前序 feature 的 v1 余量（GAP-3 · GAP-1 计时强制 · 全同步面的 async 镜像）；解锁 B25F1 终验与 B34F1 文档 |

---

## 提示词正文

### 0. 治理语境（发起者 v1.0 大圆满定义 · 本 feature 的定位镜头）

发起者对 freegraph v1.0「大圆满」的定义（原文要点）：

1. **runtime 能力是第一目标**（80% 价值）：v1 阶段就必须对齐上游 LangGraph 的
   **全部 runtime 能力**，不允许留给后续 v2；并且**永远跟踪**上游与同类图框架——
   若本项目完结，日后发现更优秀的 runtime 设计，应积极更新本项目。
2. **可视化能力三点**：① 图可以导出 mermaid；② 运行时事件流数据可导出、能加载到
   第三方平台（例如 LangFuse）；③ 不亲自实现交互式调试 IDE，但必须留下可调用的
   钩子 / 接口 / SDK，让后续开发者基于图框架开发出自己的 IDE / RPA 工具。
   一句话：**数据可导出、可被调用** = 圆满。

**B30F1 在其中的位置**：

- **定义①（runtime 第一目标）的最后一块大拼图**：async 不是可选项，而是上游
  `langgraph` runtime 的一等能力面（`ainvoke` / `astream` / `astream_events` /
  异步节点与并发 / 异步路径上的超时取消 / 异步 checkpointer 与 store / 异步子图与
  跨层中断）。v1 不允许把 async 留给 v2（v2 已取消 · COMPAT 设计决定 1）——本
  feature 是**同步 API 冻结后的统一 async 收口**，也是 **B25F1 终验前最后一个
  runtime feature**。
- **全仓库 v1 余量的总收口点**：前序 feature 都把「async 镜像 / async 变体 / 计时
  强制 / 异步适配」登记给了 B30F1（见 §4 承接核对清单）——本步 MUST 逐条兑现，
  不得再「转交下一棒」。
- **定义②（可视化三点）**：② 运行时事件流可导出 ⇒ 异步运行路径的
  `astream`（7 mode + v2 信封 + `subgraphs=`）与 `astream_events`（v3 投影）补齐，
  使第三方平台订阅在异步场景同样成立；③ 可调用接口面 ⇒ 异步 API 也进入可调用面
  （但开发者文档与示例的最终收口归 **B34F1（步 30 · 文档 / 示例 Feature）**，本
  feature 不写文档 Feature 本体）。
- **串行位置（2026-12-17 发起者重排后 · 拆分而不删）**：**步 28 B30F1（async）→
  步 29 B25F1（终验）→ 步 30 B34F1（文档 / 示例）**。B34F1 已由原步 28（IDE SDK）
  重定性为文档 / 示例 Feature 并移至终验之后；旧文里的「B30F1 步 29」「B34F1 步 28」
  「B25F1 步 30」一律按 COMPAT 重排后序重读。
- ⚠️ **行业定位报告注记**：`harness/reports/图框架的行业定位.md` 的分析框架
  （§0 TL;DR：80% 价值在运行时 / §2.1 可视化三层 / §3.2 / §6 定位结论）仍适用；
  其 2026-11-26 时点的 freegraph 现状快照（如「交互式 IDE 属 v2」「B26」等）已被
  COMPAT v1 圆满清单取代——仅取分析框架，现状以 COMPAT 为准。

### 1. 目标

交付上游 `langgraph 1.2.11` 异步执行面的**零依赖等价物**，并把前序 feature 的全部
async 承接余量**一次性闭合**（**v1 内，不得写「留给 v2」**）：

1. **异步执行内核（L2）**：
   - **native-asyncio** 调度：异步节点 / 可调用体（`async def` 或返回 awaitable 的
     可调用对象）在事件循环上并发执行；支持同步节点（可调用体）作为 async 运行路径
     的被调项（超时仍按上游规则仅 async 节点支持——见第 7 项）；
   - **与同步内核语义逐项等价**：super-step 轮次原子性 / 节点名序写入 / 触发与
     屏障 / 通道与归约 / 稀疏读 / 递归上限 / `max_concurrency` / `defer` /
     `interrupt` / `resume` / `Command`（含 `PARENT`）/ `Send` fan-out / 错误语义 /
     状态快照与持久化；
   - **并发与取消**：`max_concurrency` 限制（asyncio 并发控制）；首个真实失败时的
     兄弟任务取消 / 等待语义、中断与真异常优先级、抛出异常的确定性口径——沿用
     **B12F1 的同步契约（X-1…X-6 的 async 对位）**并在 clarify 轮以上游实证钉死；
   - **async 重试引擎**：`RetryPolicy` 多策略 / 退避 / 加性 jitter / `on_attempt`
     推进 `ExecutionInfo.node_attempt` 与 `node_first_attempt_time` / `GraphInterrupt`
     与 `ParentCommand` 直通 / `asyncio.sleep` 非阻塞 / 可注入 seam；
   - **节点策略全量在 async 路径生效**：`retry_policy` / `cache_policy` /
     `error_handler`（含 `NodeError` 注入）/ `timeout`（真实计时取消）/
     `trace_policy` / `input_schema`——同步节点在 async 路径的常规行为与上游一致，
     超时拒绝语义不变。

2. **`CompiledGraph` 异步门面（L3 · 签名与同步面同参 + await/async 迭代）**：
   - `ainvoke(input, config=None, *, context=None)` —— 与 `invoke` 同参同终态 /
     同异常 / 同 `__interrupt__` 形态；
   - `astream(input, config=None, *, stream_mode=None, version="v1", subgraphs=False,
     context=None)` —— 异步迭代器；7 mode（`values` / `updates` / `messages` /
     `custom` / `checkpoints` / `tasks` / `debug`）· v2 统一信封 · `subgraphs=True`
     `(ns, 信封)` 二元元组（与同步 `stream` 逐项同形）；
   - `astream_events(input, config=None, *, version="v3")` —— 异步 v3 类型化投影
     （上游 `AsyncGraphRunStream` 对位：上游形态为 `await graph.astream_events(...,
     version="v3")` 得到异步投影对象 · 投影异步求值 / 异步迭代 / 可作 async 上下文
     管理器；`version` 面按 B8F2 裁定 12 的 v3-only 口径或 clarify 裁定，见 Q3）；
   - 状态面：`aget_state(config, *, subgraphs=False)` · `aget_state_history(config,
     *, filter=None, before=None, limit=None)`（async 迭代器）·
     `aupdate_state(config, values, as_node=None, *, task_id=None)` ·
     `abulk_update_state(config, supersteps)`（B16F1 D-06 · 与同步版语义同款）；
   - **不擅自扩上游未承接参数**（如 `interrupt_before` / `interrupt_after` /
     `durability` / `control` / `print_mode` 等）——以 freegraph 同步签名的冻结面
     为准；若 clarify 裁定需补，按契约修订处理并登记。

3. **异步流式与事件投影（L3 / L5）**：
   - `astream` 惰性异步生成器（**无后台线程**、不另建事件循环）；`stream_writer`
     （`get_stream_writer()`）/ `custom` mode / `stream(subgraphs=True)` 子层事件
     收集 / v2 信封（含 `run_id` / `thread_id`）在异步路径同款；
   - `astream_events` 返回**异步投影对象**（候选名 `AsyncGraphRunStream` · 上游
     `langgraph/stream/run_stream.py:320` 对位 · 上游 v3 为 awaitable 返回 +
     async 上下文管理器 + 异步投影方法/异步迭代）：异步读值投影 / 异步迭代 /
     单消费者语义 / 惰性驱动；`.subgraphs` 恒空边界保持（owner = B8F2 后续增量
     sync v3 StreamMux · 本 feature 不承接）· `.messages` 恒空；控制面
     （`abort` / `interleave` / `lifecycle`）与 `transformers` 承载面按 clarify
     裁定（不再自造 v2/v3 协议）；
   - 同步 `stream` / `stream_events` 的既有行为、信封形状、计数与零回归**逐字不变**。

4. **异步持久化（L4 · `Checkpointer` 十法）**：
   - 在 `Checkpointer` 协议冻结对应的 async 签名（B2F1 FR-201 ① · 上游同款
     **恰十法**）：`aget` / `aget_tuple` / `alist` / `aput` / `aput_writes` /
     `adelete_thread` / `adelete_for_runs` / `acopy_thread` / `aprune` /
     `aget_delta_channel_history`；上游无 async 对应物的三法（`config_specs` /
     `get_next_version` / `with_allowlist`）**MUST NOT** 杜撰 async 签名；
   - `MemorySaver`（`InMemorySaver` 同别名）与 `SqliteSaver` 的**十法真实现**
     （零 `NotImplementedError` stub；语义 = 各自同步法 / 上游 async 同款，含
     `delete_for_runs` / `copy_thread` / `prune` 等自研法在 async 面的等价行为与
     `with_allowlist` 克隆传递）；`SqliteSaver` 只可使用**标准库**（如
     `asyncio.to_thread` 等线程卸载策略——见 Q4），不得引入 `aiosqlite` 或任何
     第三方依赖；
   - 异步状态读取 / 时间旅行（`aget_state` / `aget_state_history` /
     `aupdate_state` / `abulk_update_state`）MUST 经 checkpointer 的 async 方法
     执行（不得绕过 async saver 直接调同步方法）；分支树 / `parent_config` /
     `task_id` / 时间戳与同步版逐项一致。

5. **异步 `Store` 全套（L4）**：
   - `Store` 协议补 `abatch`（B2F1 FR-201 ② · 上游 `BaseStore` 抽象
     `abatch :745`）及上游 `BaseStore` 同款默认 async 便捷方法族（`aget` /
     `asearch` / `aput` / `adelete` / `alist_namespaces`）；
   - `InMemoryStore` + `SqliteStore` 的 async 全套真实现（与同步面逐项等价：
     namespace 校验、`Item` / ops 族、TTL / 刷新语义、检索 / 过滤 / 分页、排序、
     `IndexConfig` 语义搜索的 async 面、失败信号；Sqlite 侧零第三方依赖的异步
     卸载策略见 Q4）；上游 `AsyncSqliteStore`（`sqlite/aio.py`）是否以同名类或
     既有类 async 方法承载 ⇒ 见 Q3 / Q4，**不得**漏掉 B31F1 承接义务 #13 的母版
     指向；
   - 异步节点内 `runtime.store` / `get_store()` 真实可用（contextvars 在 async
     task 中传递）。

6. **异步子图、跨层中断与 fan-out（L2 / L3）**：
   - **B27F1 W4 镜像**：async 子图变体复用同一 wrapper 职责（父 ns → 子 ns、父
     saver 补丁、stream 扇出、嵌套旗标、`ainvoke` / `astream` 子图执行入口、
     父键过滤、resume 种子、冒泡载荷写回、输出过滤）；同步双子形态（编译子图
     直接作节点 / 节点内调用）在 async 路径同款；
   - **B9F1 / B10F1 镜像**：`Command.PARENT` 的 async claim/delivery（上游
     `_retry.py:753-777` 对位）；跨层多中断 `resume` map（by id）的 async 镜像
     （bundle 分发 / 种子 map 化 / fan-out 账本 `task_key` 回填 /
     `_pending_interrupts` 如实计数）——**不得**另造第二套机制；
   - **GAP-3**：async fan-out（`ainvoke` / `astream`）下 N 个 `Send` 任务并发、
     顺序 / 错误 / 中断与同步**逐项等价**；异步任务的 fan-out 描述符与同步
     **同构**（5 必需键 + 可选 `producer_node` · 同一导出公式 · 描述符不在
     `stream(mode="tasks")` 内联的 B11F1 §C.4 边界保持）。

7. **超时执行（GAP-1 的计时强制 · B29F1 承接）**：
   - async 节点 + `TimeoutPolicy`（`run_timeout` / `idle_timeout` /
     `refresh_on="auto" | "heartbeat"`）真实计时：超时 ⇒ 取消该 attempt
     （asyncio cancellation）、清除失败尝试 writes、抛
     `NodeTimeoutError`（六字段 / 不继承 `TimeoutError` / 可进重试判定）；
     `run_timeout` 与 `idle_timeout` 同施 ⇒ 先触发者生效；每次新 attempt 重置
     时钟；
   - **`Send.timeout` 优先级**：Send 携带 > 目标节点 `timeout` 策略；省略回落
     节点策略；`Send.timeout` 落 sync 目标仍为运行期安全网 `ValueError`（B29F1
     既有判据不弱化）；sync 节点 + `timeout` 的 compile 拒绝文案逐字保持；
   - **组合顺序**：任何异常（含 `NodeTimeoutError`）⇒ retry 判定 ⇒ 耗尽后才
     `error_handler`；超时取消后不得残留写入 / 悬挂任务；
   - **`NodeCancelledError`**：用户节点体自抛 `asyncio.CancelledError` ⇒ 按上游
     转换为节点失败（上游 `errors.py:168-188` / `_retry.py:777-793` 区段），
     与框架自身取消（兄弟失败 / 超时）区分；是否新增异常载体及契约层登记见 Q5；
   - **`refresh_on="auto"` 的 idleness 刷新信号**：上游五信号（state writes /
     async stream chunks / 子任务调度 / stream-writer 调用 / 回调事件）在
     freegraph 的对位映射（无 LangChain callback 生态）→ clarify / plan 以上游
     实证钉死并登记；`refresh_on="heartbeat"` 依赖 `runtime.heartbeat()` ⇒ 与
     X-7 的冲突见 Q1。

8. **条件边 async 与同步鸭子 `Runnable`（B8F1 余量 · COMPAT :39 / :62）**：
   - 同步路径：`add_conditional_edges` 的 `path` 接受**同步鸭子 `Runnable`**
     （具 `.invoke` 形态 · 零依赖鸭子类型 · 非 langchain-core `Runnable` 本体 ·
     对齐上游 `RunnableCallable`）；
   - async 路径：`path` 接受 **async callable**（`async def` / 返回 awaitable 的
     可调用 · 单参 / 双参 `config` 注入形态保持）；同步 callable 与同步鸭子
     `Runnable` 在 async 路径同样可用（有 `.ainvoke` 优先 await，否则按上游
     `_branch._aroute` 语义调用）；返回值解析（`path_map` / 序列 / `END` /
     `Send` / 未知目标显式失败）逐项同款；
   - 条件边求值在 async 调度中正确 await，fresh 读语义 / 每条边各求值一次 /
     失败信号与 B8F1 既有判据不变。

9. **异步节点 / 注入面 / 上下文与可观测（L2 / L5）**：
   - 节点可注入 `runtime: Runtime` / `stream_writer` / `error: NodeError`（签名
     检测规则照 B7F3 / B29F1）；async 节点与 sync 节点（在 async 运行路径）
     注入面同款；
   - **contextvars 传播**：运行级（trace `run_id` / `thread_id`、`context`、
     `store`、stream writer、`ExecutionInfo` / 任务现场、ns、子图事件收集器、
     中断现场表）在 `asyncio` 任务间按 Python ≥3.11 语义正确传递；任务级中断
     scratchpad 隔离且可被父循环读取（与 sync 线程池显式传播口径**等价**，
     clarify 轮实测钉死）；
   - span / `ExecutionInfo` / `TraceRecord` / `TraceSink` / `current_span` 在 async
     路径保持 run_id/thread_id/父子 span 关联与 `trace_policy` 行为（B18F1 /
     B19F1 / B29F1 既有契约零破）；可观测同步回调/存储不因 async 改型（是否补
     async 包装面见 Q3 / 边界）；
   - 零出站（G27 / G28）· 零新增依赖（`dependencies = []` 不变）· 零新 extra
     （`[otlp]` 仍是唯一具名例外）。

### 2. 背景与上下文

- **为什么必须做**：`COMPAT.md` B30F1 行（:62）定义 = `ainvoke` / `astream` /
  `aget` / `aput` / … 的 **async 全套**（异步节点 / 异步调度 / 异步 checkpointer +
  store / 异步流式；async fan-out 同构 GAP-3；条件边 async callable + 同步鸭子
  Runnable；store async 全套）。同步阶段（步 1–27）已全部交付并冻结，async 是
  v1.0 对齐上游 runtime 的**最后一项大能力**；B25F1 终验与 B34F1 文档都排在它之后。
- **上游 async 是真实、成体系的**（`langgraph 1.2.11` 已安装取证）：
  - `Pregel` 家族：`ainvoke`（`main.py:4013`）/ `astream`（`:3063`，重载 `:3024 /
    :3044`）/ `astream_events`（`:3743` · v3 返回 `AsyncGraphRunStream`）/
    `aget_state`（`:1436`）/ `aget_state_history`（`:1533`）/ `aupdate_state`
    （`:2528`）/ `abulk_update_state`（`:2056`）/ `aget_graph`（`:873`）/
    `aget_subgraphs`（`:1115`）/ `aclear_cache`（`:4155`）；
  - 调度：`AsyncPregelLoop`（`pregel/_loop.py:1722`）；`_runner.py:360 atick` /
    `:844 _acall_impl`；`_executor.py:150-215` async submit + `asyncio.Semaphore`
    `gated`；`_algo.py` **零 async def**（纯规划/提交逻辑同步共享）；
  - 重试 / 超时：`arun_with_retry`（`_retry.py:685`）、`_arun_with_timeout`
    （`:422`）、`_run_timeout_watchdog`（`:417`）、`wait_for_idle_timeout`
    （`:215`）、`_internal/_timeout.py:7-27`、`errors.py:168-188`
    `NodeCancelledError` / `:190-237` `NodeTimeoutError`；
  - 条件边：`graph/_branch.py:169-189 _aroute`（`await self.path.ainvoke(...)`）；
    `_internal/_runnable.py:299` `RunnableCallable` / `:452 ainvoke` / `:528
    is_async_callable`；
  - checkpointer：`checkpoint/base/__init__.py:441,453,468,493,516,536,547,565,585,680`
    async 十法；`checkpoint/memory/__init__.py:234,532,546,568,588,611` 实现面；
  - store：`store/base/__init__.py:745 abatch` + `:1027 aget` / `:1060 asearch` /
    `:1145 aput` / `:1239 adelete` / `:1253 alist_namespaces`；
    `store/memory/__init__.py:221 abatch` / `:296 _aembed_search_queries`；
    `store/base/batch.py:58 AsyncBatchedBaseStore` / `:283 _dedupe_ops`；
    `AsyncSqliteStore` 在 `store/sqlite/aio.py`（B31F1 P-30 / research Q-29 取证；
    本机 `.venv` 未装该包 ⇒ specify 轮按可用上游源码重新核实）；
  - 文档：`harness/docs/oss/python/langgraph/streaming.md`（async / v2 信封
    :90 / async 上下文 :242-243 / custom async :519-526）· `fault-tolerance.md`
    （async-only 超时 :174-176 / 进度信号 :210 / heartbeat :220-259 / limitations
    :674）· `interrupts.md` · `persistence.md` · `checkpointers.md` · `stores.md` ·
    `graph-api.md` · `use-graph-api.md:831-855`。
- **freegraph 现状（2026-12-17 实测）**：
  - `src/freegraph/` **零 async def**（`grep "async def" src/freegraph` 仅命中
    `graph.py` docstring）—— 全部执行路径为同步；L2 并发用
    `ThreadPoolExecutor`（`runtime/_concurrency.py` · `copy_context()` 显式传播）；
  - `_stategraph.py` `CompiledGraph` 同步方法 8 个（`invoke` / `stream` /
    `stream_events` / `get_graph` / `get_state` / `get_state_history` /
    `update_state` / `bulk_update_state`）；`stream_events` 只承载 v3、
    `GraphRunStream` 惰性无后台线程；
  - `runtime/_retry.py` 同步重试引擎；`runtime/_fanout.py` 已携带 `Send.timeout`
    并登记「计时 / 取消仍归 B30F1」；`runtime/_node_cache.py` 同步缓存；
  - `persistence/` 同步 `MemorySaver` / `SqliteSaver`（十三法真实现）与
    `InMemoryStore` / `SqliteStore`（六法 + `batch` ops 族）；`persistence.__all__`
    六个符号；`SqliteSaver` / `SqliteStore` 已是单连接 + `threading.Lock` +
    `check_same_thread=False`（异步卸载有既有线程安全前提）；
  - 契约层公开面现行口径（引用须按 specify 轮重测）：门面 **11** · 契约层
    **50** · runtime **32** · `observability.__all__` **8** · COMPAT 机读段
    **57** 行；
  - `contracts/protocols.py` 明确登记：`Checkpointer` / `Store` 的 async 成员
    **归 B30F1**（B2F1 FR-201 · `specs/b2f1-contracts-protocols/spec.md:1139`）；
    `CompiledGraph` 协议现为 8 个同步方法；`Runtime` 为 5 字段（X-7：`heartbeat`
    / `server_info` / `control` 不交付）；`TimeoutPolicy` 已冻结但只做了拒绝面 /
    解析语义（B29F1），计时强制未落地；`NodeCancelledError` 尚未存在；
  - **README / 行业报告旧定位注意**：报告 §2.3 / §6 的「交互式 IDE 属 v2」等旧
    快照已被 COMPAT v1 圆满清单取代（仅取分析框架）；立项书 §5.2 无 B30F1 行，
    COMPAT §2 = 唯一权威。

### 3. 用户场景

**P1 — 异步节点图运行（`ainvoke`）**
作为用户，我写 `async def node(...)`（或同步节点）构建图，用 `await graph.ainvoke(...)`
运行；终态、异常、`__interrupt__`、`context`、`Runtime` 注入与同步 `invoke` 一致；
N 个同轮节点在事件循环上并发、受 `max_concurrency` 约束。
- 独立验收：async 与 sync 同图双跑结果 SAME；并发度/取消/异常顺序有测试；无悬挂
  task；零第三方依赖。

**P2 — 异步流式与事件投影（`astream` / `astream_events`）**
作为用户，我用 `async for chunk in graph.astream(..., stream_mode=[...],
version="v2", subgraphs=True)` 消费 7 mode + v2 信封 + 子图 ns 元组；用
`graph.astream_events(version="v3")` 取异步投影对象（`AsyncGraphRunStream`）的
异步值/异步迭代，惰性驱动、无后台线程。
- 独立验收：事件序列 / 信封形状与同步 `stream` / `stream_events` 对拍；中断/恢复
  事件、`custom` writer、checkpoint/tasks/debug 档齐备。

**P3 — 异步超时 / 取消 / 节点策略**
作为用户，我给 async 节点配 `TimeoutPolicy(run_timeout=…, idle_timeout=…,
refresh_on=…)` 或 `Send(..., timeout=…)`；超时 ⇒ `NodeTimeoutError`（六字段、
清 writes、进重试、耗尽后 handler）；用户节点自抛 `asyncio.CancelledError` ⇒
节点失败而非静默成功；sync 节点 + timeout 的 compile 拒绝不变。
- 独立验收：超时计时真跑（`NodeTimeoutError`/`kind`/`elapsed` 断言）；取消无
  残留 writes / 无悬挂任务；retry / error_handler 组合顺序与 B29F1 契约一致。

**P4 — 异步持久化 / 时间旅行 / 子图 / 中断恢复 / Store**
作为用户，我在 async 图里使用 `MemorySaver` / `SqliteSaver` 的 async 十法、
`get_state` 族异步接口（`aget_state` / `aget_state_history` /
`aupdate_state` / `abulk_update_state`）、异步子图（两形态）与跨层多中断
`resume` map、`Send` async fan-out、以及 `InMemoryStore` / `SqliteStore` 的 async
方法（`abatch` / `aget` / `asearch` / `aput` / `adelete` / `alist_namespaces`）。
- 独立验收：与同步对应 / 上游 1.2.11 差分对拍 SAME（或显式登记 DIFF）；跨层
  map bundle / fan-out 账本 `task_key` 回填 / `_pending_interrupts` 计数正确。

**P5 — 零负担 / 零回归 / 零依赖**
作为只用同步 API 的用户，全部既有行为与计数断言不变；新 async 面只用标准库
`asyncio`；不装 optional extra 也能跑；框架默认出站仍为 0；CI 门禁 G1–G30 全绿。
- 独立验收：同步全量回归零回退；`dependencies = []` 不变；G21/G23/G27/G28 绿；
  `harness/demo/target.py` 零改动；未 import `langchain*` / `langgraph*` /
  `langsmith`。

### 4. 现状与承接核对清单（立项时逐条核对 · 宪法 v1.8.0 承接通则）

| # | 来源 | 登记内容 | B30F1 MUST 做什么 |
|---|---|---|---|
| 1 | COMPAT :62（B30F1 行） | `ainvoke` / `astream` / `aget` / `aput` / … 异步节点 / 调度 / checkpointer + store / 流式；async fan-out 同构（GAP-3）；条件边 async callable + 同步鸭子 `Runnable`（B8F1 余量）；store async 母版 `sqlite/aio.py`（`AsyncSqliteStore`）+ `store/base` async 族；freegraph 同步面就绪、async 面未交付 | **全部兑现**；COMPAT 机读段 / 门面 / runtime 计数按契约修订登记 |
| 2 | COMPAT :113（串行步 28） | `B30F1 async | 新 | 27（同步 API 冻结后 · 全部同步面已交付）` | 重排后前置 = 步 1–27 全部同步面；本 feature 为 v1 最后一个 runtime feature |
| 3 | **B2F1 FR-201**（`specs/b2f1-contracts-protocols/spec.md:1139`） | B30F1 是 async 契约唯一 owner：① `Checkpointer` 十法 async 签名（`aget`/`aget_tuple`/`alist`/`aput`/`aput_writes`/`adelete_thread`/`adelete_for_runs`/`acopy_thread`/`aprune`/`aget_delta_channel_history`）· 三法（`config_specs` / `get_next_version` / `with_allowlist`）不得杜撰 async；② `Store.batch` → `abatch`；③ `CompiledGraph` `ainvoke` / `astream` / `aget_state` / `aupdate_state`；④ async 签名冻结走契约修订 | 全部落地；另补齐承接要求的 `aget_state_history` / `abulk_update_state` / `astream_events` 等；更新契约快照 / 断言 / 追认 |
| 4 | **B8F1 余量**（COMPAT :39 · `specs/b8f1-conditional-edges-fresh-read/spec.md:990,1067`；`specs/b2f1` 另见） | `path` 接受 **async callable** + **同步鸭子 `Runnable`**（`.invoke` 形态 · 零依赖鸭子类型 · 对齐上游 `RunnableCallable`） | 同步路径加鸭子 `.invoke`；async 路径 await async callable / 兼容同步可调用；判别规则 / 双参注入 / `path_map` 不变 |
| 5 | **B8F2**（COMPAT :40 · `specs/b8f2-stream-modes/spec.md:952-980,1018,1067-1073`） | `stream_events` / `astream_events`；裁定 12 = `stream_events` 只承载 v3（`GraphRunStream` · 惰性 · 无后台线程 · `.subgraphs` 恒空 = B8F2 后续增量 owner）；FR-044 = async 家族（`astream` / `astream_events`）归 B30F1 | `astream` 7 mode + v2 信封 + subgraphs 元组；`astream_events` v3 异步投影（候选 `AsyncGraphRunStream`）；`.subgraphs` 恒空边界不越界；控制面按 clarify |
| 6 | **B7F2 增量**（`specs/b7f2-compile/spec.md:38` · `plan.md:537` DD-23） | async 面（`ache` / `atransformers` / `astream_events` 等）归 B30F1；`transformers` 消费 owner = B8F2 sync v3 / B30F1 async | 节点缓存 async 路径可用；`transformers` 承载面按 clarify 裁定（保持 v1 边界亦须登记，不得静默扩面） |
| 7 | **B12F1**（COMPAT :45 · `specs/b12f1-concurrency-errors/spec.md`） | async 并发（依赖 B30F1）；失败 / 取消语义 X-1…X-6 的 async 对位 | async 并发上限 / 首败取消兄弟 / 异常确定性 / 中断与真异常优先级——clarify 以上游实证钉死并按需登记 DIFF（Q5） |
| 8 | **B14F1 I-4**（`specs/b14f1-checkpointer-memory-saver/spec.md:1617`） | async 十法（真值行号 `:441,453,468,493,516,536,547,565,585,680`）；本增量零 async 实现、COMPAT :46 async 不销账 | `MemorySaver` 十法真实现（含自研三法的 async 等价 · 语义与同步逐法同款 · `with_allowlist` 传递） |
| 9 | **B15F1 承接-5**（`specs/b15f1-sqlite-saver-state-history/spec.md:1773`） | Sqlite 侧 async 十法；本增量零 async 实现 | `SqliteSaver` 十法真实现（标准库异步卸载 · 线程安全 / 单连接锁与同步兼容 · `on_checkpoint` / ns / delta history 同款） |
| 10 | **B16F1 D-06**（`specs/b16f1-update-state-time-travel/spec.md:1188`） | `aupdate_state` / `abulk_update_state`（上游 `main.py:2528-2541` 实测签名 · 与同步同参 + async 委托）；语义 = 同步同款不得另写 | 落地并接 async checkpointer；`aget_state` / `aget_state_history`（含 `filter` / `before` / `limit` / `subgraphs`）一并补齐 |
| 11 | **B11F1 GAP-3**（`specs/b11f1-send-fanout/spec.md:1409`） | async fan-out（`ainvoke` / `astream`）N 个并发、顺序 / 错误 / 中断与同步等价；描述符与同步同构 | async fan-out 执行与描述符同构；`Send.timeout` 计时执行；`task_key` 恢复回填不丢 |
| 12 | **B27F1 W4**（`tasks.md:357` · `spec.md:619`） | async 子图变体复用同一 wrapper / 补丁 config / 扇出面（同步面为母版）；B10F1 增量注记：async 镜像跨层 map 路由（bundle / 种子 map / fan-out 账本 `task_key` 回填 / `_pending_interrupts` 如实计数） | async 子图 wrapper 与两形态、`Command.PARENT` / 跨层 map 镜像 |
| 13 | **B9F1 / B10F1**（`specs/b9f1-command-primitive/spec.md:1320` · `specs/b10f1-interrupt-resume/spec.md:1126,1158`） | `Command.PARENT` claim/delivery async 母版（上游 `_retry.py:753-777`）；跨层多中断 `resume` map async 镜像属 W4（`specs/b27f1-subgraph/tasks.md` W4 + B10F1 spec §九） | async 路径上 `ParentCommand` 投递 / 跨层 map 路由逐项等价；复用 `_ns` 等既有载体不重造 |
| 14 | **B29F1**（`specs/b29f1-node-policies/spec.md:149-215,526,580-582`） | 候选 ④ 裁决 A：sync + timeout compile 拒绝（文案逐字）+ Send 安全网 `ValueError`；**计时强制随 B30F1**（asyncio 取消 · `NodeTimeoutError` 抛点 · `Send.timeout` 优先级 · 组合顺序 · `node_attempt` / `node_first_attempt_time`）；`asyncio.CancelledError` 用户自抛 → `NodeCancelledError`（E-c 承接）；idle 刷新信号面 | 超时执行 / 取消 / `NodeCancelledError` / 组合语义 / `execution_info` 全量落地；sync 拒绝面零弱化；`refresh_on` 细则见 Q1 |
| 15 | **B31F1 义务 #13**（`specs/b31f1-store/spec.md:277,577,628` · `plan.md:357-359`） | store async 全套母版 = `store/sqlite/aio.py`（`AsyncSqliteStore`）+ `store/base` async 族（`aget` / `abatch` / …）；P-18 / P-30 归 B30F1；`AsyncBatchedBaseStore`（`batch.py:58` · `_dedupe_ops :283`） | `Store` 协议 `abatch` + async 便捷族；`InMemoryStore` / `SqliteStore` 全套 async 真实现；`AsyncSqliteStore` 形态归 Q3/Q4；embedding 鸭子语义按 clarify |
| 16 | **B28F1**（`specs/b28f1-defer-global-finalizer/spec.md:376`） | defer 边界外事项：defer × async（B30F1 地基） | defer 语义在 async 路径（静默门 / join defer 变体 / `Send` 直触发 / `finished` 位）逐项镜像 |
| 17 | **B7F3 / B8F3**（COMPAT :38 / :41 · `specs/b7f3-invoke-full-state/spec.md:664,1228`） | X-7：`Runtime` 5 字段；`heartbeat` / `server_info` / `control` 不交付（付费专用 · 全免费宗旨 · 裁定 18 · L-5）；节点注入 / `context` / `store` / `stream_writer` / `ExecutionInfo` 已交付 | async 节点注入面等价；**`refresh_on="heartbeat"` 与 X-7 冲突 = Q1**（推荐仅补 `heartbeat` 进度信号，另两字段仍不交付）；不得造假效果 |
| 18 | **B22F1**（`specs/b22f1-get-graph-mermaid/spec.md:877`）· **B23F1**（`specs/b23f1-draw-mermaid-png-offline/spec.md:656` E-20） | 上游 `get_graph` / `Graph.draw_mermaid` / `draw_mermaid_png` 为同步静态面 ⇒ **B30F1 无 async 镜像义务**（B23F1 E-20：`langchain_core/runnables/graph.py` 零 `async def`）；`get_subgraphs` 保持内部（B34F1 不公开） | `get_graph` / `draw_mermaid()` / `draw_mermaid_png()` 维持同步只读面；是否需要内部 async 子图枚举及是否公开 `aget_graph` 见 Q3 / 边界 |
| 19 | **B21F1**（`specs/b21f1-otlp-export/spec.md:1245`） | OTLP 导出 = 同步语义 FR-013 锁定；上游内核零 OTLP（E-8）⇒ **无上游 async OTLP 镜像义务**；async 导出变体是否承接归 B30F1 立项轮 | **不扩大**：OTLP 保持同步语义；不新增 async OTLP 导出变体（登记边界即可） |
| 20 | **B25F1 / B34F1**（重排后步 29 / 步 30） | B25F1 终验 MUST 覆盖全部新能力（含 async）；B34F1 文档 / 示例 Feature 以最终 API 面为准 | 本 feature 交付的 async 验收资产 = B25F1 可消费资产；B34F1 文档不得写未交付面；完成后更新 B25F1 承接注记 |
| 21 | 现行计数 / 冻结面 | 门面 **11** / 契约层 **50** / runtime **32** / observability **8** / COMPAT 机读段 **57** 行（2026-12-17 参考值）；`Span` 11 · `TraceSink` 3 · `TraceRecord` 14 · `TraceQuery` 5 · `RunConfig` 9 · `PregelTask` 7 · `StateSnapshot` 8 · `StateUpdate` 3 等冻结 | async 面**只增**；新增符号（如 `AsyncGraphRunStream` / `NodeCancelledError` / `AsyncSqliteStore`）须契约快照 + 矩阵 + 追认；同步冻结数据类字段不改；`harness/demo/target.py` 零改动 |

### 5. 上游锚点候选（`langgraph 1.2.11` · ⚠️ specify 轮 MUST 逐条重核 · 不得沿用）

| 语义点 | 候选锚点（重核后写入 spec） |
|---|---|
| `CompiledGraph.ainvoke` | `langgraph/pregel/main.py:3960-4150`（overload `:3960/:3978/:3996`；实现 `:4013`） |
| `CompiledGraph.astream` | `main.py:3024/:3044/:3063`（overload + 实现 · `stream_mode` / `subgraphs` / `version` 语义） |
| `astream_events`（v3 异步投影） | `main.py:3720-3760`（overload · v3 返回 `AsyncGraphRunStream`）· `_apregel_stream_v3 :3561` · `langgraph/stream/run_stream.py:320 AsyncGraphRunStream` / `:656 AsyncSubgraphRunStream` |
| `aget_state` / `aget_state_history` | `main.py:1436` / `:1533`（含 `subgraphs=` 聚合、`filter`/`before`/`limit`） |
| `aupdate_state` / `abulk_update_state` | `main.py:2528-2541` / `:2056-2150`（与同步同参 + async 委托） |
| `aget_graph` / `aget_subgraphs` / `aclear_cache` | `main.py:873` / `:1115` / `:4155`（⚠️ B22F1 已核对无 async 镜像义务；免费同步面是否需照抄由 Q3 拍板） |
| async 调度内核 | `pregel/_loop.py:1722-1985 AsyncPregelLoop`（`__aenter__` / `__aexit__` / `amatch_cached_writes` / `aschedule_error_handler`）· `pregel/_runner.py:360 atick` / `:844 _acall_impl` · `pregel/_executor.py:150-221`（async submit + `asyncio.Semaphore` `gated`）· `pregel/_algo.py`（零 async def · 共享规划/提交逻辑） |
| async 重试 / 超时 | `pregel/_retry.py:685 arun_with_retry` / `:422 _arun_with_timeout` / `:417 _run_timeout_watchdog` / `:215 wait_for_idle_timeout` / `:787-820` CancelledError 分支 · `_internal/_timeout.py:7-27` · `errors.py:168-188 NodeCancelledError` / `:190-237 NodeTimeoutError` |
| async 条件边 / callable 判别 | `graph/_branch.py:169-189 _aroute`（`await self.path.ainvoke(...)`）· `graph/state.py:982-1027 add_conditional_edges` · `_internal/_runnable.py:299 RunnableCallable` / `:452 ainvoke` / `:528 is_async_callable` |
| async checkpointer 十法 | `checkpoint/base/__init__.py:441 aget` / `:453 aget_tuple` / `:468 alist` / `:493 aput` / `:516 aput_writes` / `:536 adelete_thread` / `:547 adelete_for_runs` / `:565 acopy_thread` / `:585 aprune` / `:680 aget_delta_channel_history`；`checkpoint/memory/__init__.py:234,532,546,568,588,611` 实现面 |
| async store | `store/base/__init__.py:745 abatch` / `:1027 aget` / `:1060 asearch` / `:1145 aput` / `:1239 adelete` / `:1253 alist_namespaces`；`store/memory/__init__.py:221 abatch` / `:296 _aembed_search_queries`；`store/base/batch.py:58 AsyncBatchedBaseStore` / `:283 _dedupe_ops`；`AsyncSqliteStore`（`store/sqlite/aio.py` · 本机未装 · 按 B31F1 P-30 / research Q-29 取证 · specify 轮重核） |
| async SqliteSaver | `langgraph-checkpoint-sqlite` `sqlite/aio.py`（`AsyncSqliteSaver`；B15F1 取证 3.1.1 · 本机未装 · specify 轮按可用源码/文档重核） |
| 官方文档 | `streaming.md:17,90,242-243,306,519-526,1015`（`stream`/`astream` · v2 · async 上下文 · custom）· `fault-tolerance.md:174-259,660-676`（async-only 超时 · idle 进度信号 · heartbeat · `NodeTimeoutError`）· `interrupts.md` · `persistence.md` · `checkpointers.md` · `stores.md` · `graph-api.md` · `use-graph-api.md:831-855` |

> 上游无「freegraph 特有」设计时一律照抄（含怪癖）；freegraph 无上游对应的部分
> （如离线 SQLite 的零依赖异步卸载 · 无 LangChain callback 的 idle 信号映射）落
> 原则 XI 自研区登记 + 理由 + 判据。

### 6. 硬性约束（继承仓库现行纪律 · 逐条 MUST）

- **零依赖红线**：`dependencies = []` 不变；**只用标准库**（`asyncio` /
  `inspect` / `contextvars` / `concurrent.futures` 等）；**不得新增第三方运行时
  依赖或 extra**（`[otlp]` 仍是 v1.0 唯一具名例外 · 宪法 v1.17.0）——禁止
  `anyio` / `aiosqlite` / `asyncpg` / `aiofiles` / `httpx` 等；不得 import
  `langchain*` / `langsmith` / `langgraph*`；Python 版本线 **>=3.11**（
  `pyproject.toml`）。
- **零出站红线**：默认路径框架出站 == **0**（G27 / G28 保持）；异步 API 不监听
  端口、不主动建网络连接、不读环境变量（G24）。
- **同步面零破坏 / 冻结面逐字不破**：既有同步方法签名、返回形态、事件信封、
  异常类型与消息、`Span` 11 / `TraceSink` 3 / `TraceRecord` 14 / `TraceQuery` 5 /
  `RunConfig` 9 / `PregelTask` 7 / `StateSnapshot` 8 / `StateUpdate` 3 / `Graph` /
  `Node` / `Edge` / `Command` / `Send` / `TimeoutPolicy` 字段等**逐字保持**；
  既有测试断言只增不改；**拆分而不删** + **判据不弱于原判据**（宪法 v1.14.0）。
- **异步工程纪律**：async API MUST 在调用方事件循环上运行；**不得**在库内
  `asyncio.run` / 另建事件循环 / 泄漏未 await 协程 / 悬挂任务；流式惰性无后台
  线程（沿用 B8F2 判据）；同步 API 不得要求存在事件循环；取消路径须清理资源并
  恢复 contextvars token；标准库 asyncio 原语优先（`asyncio.TaskGroup` /
  `create_task` 等按 plan 定）。
- **async 语义对齐上游**：新增 async 面按原则 XI 照抄上游签名 / 语义 / 怪癖；
  上游无定义处（freegraph 自研面）登记偏离；所有「待探针」语义在 specify /
  plan 轮用 `langgraph 1.2.11` 真实执行钉死（不得凭推理写死）。
- **契约层纪律（L1）**：契约层零 freegraph 内部 import / 零第三方 import；
  `@runtime_checkable` 协议成员变更须同步字段契约 / docstring / 冻结断言；
  `Checkpointer` 仅冻结上游有 async 对应物的十法（三法不得杜撰 async）；
  新增公开符号（如 `AsyncGraphRunStream` / `NodeCancelledError` /
  `AsyncSqliteStore`）须走**契约修订**流程 + 更新 `public-api-snapshot.txt` /
  API 快照测试 / 矩阵 + 一次**追认**（v1.18.x · 未追认前 MUST NOT 合入）；
  现行计数（门面 11 / 契约层 50 / runtime 32 / observability 8 / COMPAT 机读段
  57 行 · 2026-12-17 参考值）在 specify 轮重测并登记变化。
- **层纪律**：新文件按层注册表登记（G25 / G2 · `specs/b3f1-scaffold-ci-gates/
  contracts/layer-registry.md`）；源文件署名头（G5 / G20 / G30）；L1 只依赖标准
  库；L2 只依赖 L1 + 标准库；L4 只依赖 L1 + 标准库；不得新增循环依赖。
- **超时边界不破**：sync 节点 + `timeout` ⇒ compile 时 `ValueError`（文案逐字
  保持）；`Send.timeout` 落 sync 目标 ⇒ 运行期安全网 `ValueError`；**不得**为
  sync 路径加线程看门狗（B29F1 候选 ④ B 已否决）；超时仅 async 路径生效。
- **不写前端 / 不做 server**：不实现交互式 IDE / SaaS / 本地 Agent Server /
  SSE server（`langgraph-api` Elastic-2.0 不可引入 · 原则 IX）；本 feature 只做
  库内 async API（B34F1 = 文档 / 示例 Feature · 不在本步）。
- **X-7 边界**：`Runtime.heartbeat` / `server_info` / `control` 当前不交付；
  若 Q1 裁定为兑现 `TimeoutPolicy(refresh_on="heartbeat")` 而补 `heartbeat`，
  MUST 仅补超时进度信号并更新 X-7 注记 + 冻结断言 + 契约；`server_info` /
  `control` 维持不交付，不得补恒假实现。
- **差分纪律**：须有 `tests/differential/test_b30f1_*_parity.py` 场景组（免费可
  执行断言 + 上游 `langgraph 1.2.11` 真跑；缺席即 skip · 沿用先例）；覆盖
  ainvoke / astream / astream_events / 状态时间旅行 / 超时取消 / 中断恢复 /
  fan-out / 子图 / checkpointer / store 的 async 对拍；判词三态 SAME / DIFF /
  DIFF（更严）均须登记依据。
- **验收与追认**：`harness/verification/B30F1/{acceptance.py,
  manual-verification.md}`（五段式 · 原则 V · 宪法 v1.11.0 扫描清单须**沙箱
  实测**列全 · 不得只凭推理）；蓝图级破坏面一次签署追认；`COMPAT.md` B30F1 行
  （:62）+ 步 28（:113）+ 相关承接行 / 功能域行按不重复销账口径更新。
- **异步不越界**：不重写 sync 语义 / 不改变 sync 公开面 / 不实现上游未承接参数
  / 不承接 `.subgraphs` v3 投影（owner = B8F2 后续增量）/ 不做 async OTLP 导出
  变体（B21F1 FR-013 锁定）/ 不改 `harness/demo/target.py`（只读基准）。

### 7. 决策点候选（≤5 · specify / clarify 轮拍板）

- **Q1（`Runtime.heartbeat` 与 X-7 的冲突 · MUST 问）**：`TimeoutPolicy`
  `refresh_on="heartbeat"` 语义依赖 `runtime.heartbeat()`（上游
  `runtime.py:209,232-259` · `fault-tolerance.md:220-259`），但 B7F3 X-7 /
  裁定 18 / L-5 明确「`heartbeat` / `server_info` / `control` 不交付」。
  **推荐**：**仅补交 `Runtime.heartbeat` 超时进度信号**（上游语义 = 节点内手动
  刷新 `idle_timeout` 时钟、尝试外为 no-op · 与平台付费字段 `server_info` /
  `control` 无关）；按契约修订补 additive 字段 + 更新 X-7 注记 / 冻结断言 /
  追认；`server_info` / `control` 仍不交付。备选：维持 X-7 不交付 ⇒
  `refresh_on="heartbeat"` 显式拒绝 / 标记不支持（与「runtime 全部对齐上游」冲突
  · 不推荐）；或 `auto` 信号面之外单独开放心跳机制（更复杂 · 不推荐）。
- **Q2（async 执行内核架构 · MUST 问）**：采用何种执行内核？**推荐**：
  **native-asyncio 并行引擎**（L2 新增私有 async 调度 / 重试 / 超时 / 扇出模块，
  复用同步的纯规划 / 触发 / 提交通道逻辑，不重写通道语义；sync 引擎零改动或
  仅抽取共享纯函数）；异步节点以 `await` 执行、并发由 `asyncio.Semaphore`
  控制；sync 可调用体在 async 路径按上游 `RunnableCallable.ainvoke`
  （`langgraph/_internal/_runnable.py:452`）语义处理（上游无 `afunc` 时直接
  调 `invoke`——specify 轮实测确认，若用 `asyncio.to_thread` 须登记 DIFF）；
  上下文经 `asyncio.create_task`（Python ≥3.11 上下文复制）传播。备选：
  **线程池包装同步引擎**（实现小但无法真正取消超时 / 无法 await async 节点 /
  非 native-async · 不推荐）；备选：**混合**（仅持出 async 节点，其余走线程 ·
  语义分裂 · 不推荐）。
- **Q3（async 公开契约面与符号边界 · MUST 问）**：冻结哪些 async 签名 / 新增
  哪些公开符号？**推荐**：
  - `Checkpointer` 协议仅补**十法**（B2F1 FR-201 ①）· `Store` 协议补 `abatch`
    + 上游同款 async 便捷方法族 · `CompiledGraph` 协议补 `ainvoke` / `astream` /
    `astream_events` / `aget_state` / `aget_state_history` / `aupdate_state` /
    `abulk_update_state`；
  - `astream_events` 与同步 `stream_events` 同款 **只承载 v3**（B8F2 裁定 12 ·
    形态取最优 · 上游 v1/v2 为版本 baggage）· 返回 `AsyncGraphRunStream`（新
    公开符号 · 上游同名）；`.subgraphs` 恒空 · 控制面 / `transformers` 暂不承载
    （显式 `TypeError` · 与 B8F2 判据同款，沿用「扩签名走契约修订」纪律）；
  - `aget_graph` / `aget_subgraphs` / `aclear_cache`：按 B22F1 / B23F1 既有
    「无 async 镜像义务」裁定**不新增公开面**（子图执行内部 helper 不公开；
    `get_graph` 等保持同步只读面）；若要对齐上游再议；
  - `NodeCancelledError`：为 async 失败路径对齐上游 `errors.py:168-188` 需
    新增异常载体（落契约层或 runtime 依层纪律 · 进契约层则 +1 公开符号）——
    与 `AsyncGraphRunStream` 一并计入契约修订 + 追认。
  - 备选：严格只做 B2F1 FR-201 最小四签名（不足覆盖 D-06 / B8F2 承接 ⇒ 不推荐）。
- **Q4（零依赖异步持久化 / Store 实现策略 · MUST 问）**：SQLite 与 store 异步
  化如何在零依赖下落地？**推荐**：
  - `MemorySaver` / `InMemoryStore` async 方法直接实现（纯内存 / 无阻塞 I/O ·
    与同步语义逐项一致；`InMemoryStore.abatch` 的 embedding 鸭子调用兼容同步
    callable 返回 awaitable 的情形，若不兼容则显式失败并登记）；
  - `SqliteSaver` / `SqliteStore` 的 async 方法以标准库 `asyncio.to_thread`
    （或等价 executor）卸载既有同步实现（保留单连接 + `threading.Lock`
    既有线程安全模型；不引 `aiosqlite`）；`alist` 用异步生成器逐项产出；
  - `AsyncSqliteStore` 上游是独立类（`store/sqlite/aio.py`）：候选 ① 在
    `persistence` 增同名类/别名（新公开符号 · 契约登记）② 仅以
    `SqliteStore` async 方法承载（不增类名 · 登记与上游类名差异）——**推荐
    先按上游同名形态核对与 B31F1 承接义务 #13，再定**（specify 轮以上游
    `aio.py` 实证 + 公开面代价拍板）；
  - 备选：所有 SQLite async 方法直接同步调用（阻塞事件循环 · 不推荐）。
- **Q5（async 并发 / 取消 / 异常语义与 `NodeCancelledError` · MUST 问）**：
  同步 B12F1 有确定性口径（首异常按节点名序选 · 其余失败附注；取消排队未启动；
  运行中任务等待），async 上游用 asyncio task cancel/future 语义。**推荐**：
  **保持 freegraph 既有确定性口径的 async 对位**（节点名序异常选择 + 其余失败
  附注 + 首败取消兄弟任务并等待清理；与上游不等处显式登记 DIFF（更严）），并在
  clarify 轮用真实上游 async 场景实证差异；`asyncio.CancelledError` 区分
  **框架取消**（传播）与**用户节点自抛**（转 `NodeCancelledError` · 进常规失败
  路径 · 参与重试 / handler / 快照）——`NodeCancelledError` 是否进契约层见 Q3/Q5
  联动。备选：完全照抄上游「不确定的 done-set 异常选择」⇒ 放弃 B12F1 X-1 确定性
  （与既有判据冲突 · 需重读 · 不推荐）。

### 8. 验收判据（= COMPAT B30F1 行小目标 · 逐条可判定）

| # | 判据 | 判定方式 |
|---|---|---|
| **A1** | **`ainvoke` 异步执行等价**：async 节点 / sync 节点 / `Command` / `context` / `Runtime` / `stream_writer` / 错误注入 / 终态与异常 / `__interrupt__` 与同步一致 | 同图 sync vs async 双跑断言 SAME；并发度 / 取消 / 异常顺序 / 无悬挂任务用例 |
| **A2** | **`astream` / `astream_events` 异步流式**：7 mode · v2 信封（含 `run_id` / `thread_id`）· `subgraphs=True` `(ns, 信封)` · `astream_events(version="v3")` 异步投影（惰性 / 单消费者 / 无后台线程）· `.subgraphs` 恒空边界 | 事件序列对拍同步 `stream` / `stream_events`；上游差分；`stream_events` / `stream` 同步零回归 |
| **A3** | **异步并发 / 取消 / 失败语义**：`max_concurrency` 上限 · 首败取消兄弟任务并清理 · 异常类型/消息与节点名序确定性 · 其余失败附注 · 与中断/错误处理优先级一致 | 多节点并发异步用例 + 上游 async 差分 + 冻结断言；无 pending task 泄漏 |
| **A4** | **超时执行（GAP-1 · GAP-3）**：`run_timeout` / `idle_timeout` / `refresh_on`（含 Q1 裁定）真实触发 · `NodeTimeoutError` 六字段 · 清 writes / 重试时钟重置 / handler 顺序 · `Send.timeout` > 节点策略 · sync 拒绝面逐字保持 · `NodeCancelledError` 转换 | 真跑计时测试（短超时）· 取消后状态断言 · 上游 async 差分；`Send.timeout` 双路径 |
| **A5** | **异步 checkpointer + 状态时间旅行（B16F1 D-06）**：`Checkpointer` 协议十法 async 签名 · `MemorySaver` / `SqliteSaver` 十法真实现（零 stub）· `aget_state` / `aget_state_history` / `aupdate_state` / `abulk_update_state` 同参同义 · `task_id` / `parent_config` / history / subgraphs 聚合 / `with_allowlist` 传递 | 协议成员断言 + 双 saver 逐法用例 + 同步/上游对拍；`get_state_history` async 迭代器顺序 / 过滤 / limit |
| **A6** | **异步 Store 全套（B31F1 义务 #13）**：`Store` 协议 `abatch` + `aget` / `asearch` / `aput` / `adelete` / `alist_namespaces` · `InMemoryStore` / `SqliteStore` async 真实现（含 TTL / namespace / 过滤 / 排序 / 失败信号 / embedding 语义）· `AsyncSqliteStore` 按 Q4 裁定 · async 节点 `runtime.store` / `get_store()` 可用 | 协议成员断言 + 双 store 逐法用例 + 命名空间 / TTL / 搜索对拍；`Runtime.store` / `get_store` 在 async task 中实测 |
| **A7** | **异步子图 / 跨层中断 / fan-out**：两形态 async 子图（ns / saver 继承 / 输出过滤 / stream 扇出）· 跨层 `Command.PARENT` claim/delivery · 跨层多中断 `resume` map（by id · bundle / 种子 map / `task_key` 回填 / `_pending_interrupts` 如实计数）· async fan-out（N 并发 / 顺序 / 错误 / 中断等价 · 5 键描述符同构 · `Send.timeout`） | 子图 / 跨层中断 / fan-out async 用例 + 上游差分 DI-*；描述符逐键对拍；B10F1 / B27F1 / B9F1 / B11F1 既有场景 async 复验 |
| **A8** | **条件边 async / 同步鸭子 Runnable（B8F1 余量）**：sync 路径 `.invoke` 鸭子 · async 路径 async callable（单/双参）· 同步 callable 兼容 · `path_map` / 序列 / `END` / `Send` / 非法目标显式失败 · fresh 读 / 每条边一次求值 | 条件边单测 + 上游差分；既有 B8F1 判定零弱化；鸭子形态零 langchain import |
| **A9** | **上下文 / 可观测 / 注入**：async 任务中 `context` / `store` / `stream_writer` / `ExecutionInfo` / `run_id` / `thread_id` / span 栈 / `current_span` / `TraceRecord` / `trace_policy` / 中断 scratchpad 隔离与可见性；同步回调不改型；`Runtime` 字段按 Q1 决议 | contextvars 传播 / span 父子 / trace 关联 / interrupt 跨层用例；门禁 G24/G25/G27/G28 绿 |
| **A10** | **零依赖 / 零回归 / 文档与验收**：`dependencies == []` · 零新 extra / 零第三方 import · sync 全量回归零回退 · `target.py` 零改动 · 契约快照 / 计数 / 追认 · 差分 `test_b30f1_*_parity.py` · `harness/verification/B30F1/{acceptance.py, manual-verification.md}` 五段式 + 人工验收通过 · COMPAT 销账 | G1–G30 全绿 · 冻结断言扫描沙箱实测 · 人工验收签署 |

### 9. 边界（本 feature 明确不做）

- **不做** async OTLP 导出变体（B21F1 FR-013 同步语义锁定 · 上游无 async OTLP
  镜像义务）；不扩大可观测存储为异步后端（trace / span 同步回调面保持；是否
  提供 async wrapper 归 clarify，默认不做）。
- **不做** `get_graph` / `get_subgraphs` / `draw_mermaid()` / `draw_mermaid_png()`
  的 async 镜像（B22F1 / B23F1 裁定 · 同步静态面）；不公开 `aget_graph` /
  `aget_subgraphs` / `aclear_cache`（除非 clarify 明确反转）；不公开
  `get_subgraphs`（B34F1 已裁定不公开）。
- **不做** `Runtime.server_info` / `control`（X-7 · 仅 Q1 决议的 `heartbeat`
  视裁定）；不实现 `RunControl` / graceful drain（B29F1 X-04 不做）；不实现
  functional API / `Runtime.previous`（B7F3 L-4）。
- **不做** sync 路径的超时强制 / 线程看门狗（B29F1 候选 ④ A 保持 · sync 节点
  timeout compile 拒绝 + `Send.timeout` 安全网不变）。
- **不做** `.subgraphs` v3 投影（owner = B8F2 后续增量 sync v3 StreamMux · 恒空
  边界维持）；不实现 `astream_events` 的 `abort` / `interleave` / `lifecycle`
  控制面与 `transformers` 消费面（沿用 B8F2 X-7 · 需扩走契约修订）。
- **不做** 第三方异步依赖（`anyio` / `aiosqlite` / `asyncpg` / `aiofiles` 等）；
  不引 `langchain-core` 的 `Runnable` 本体（只用鸭子类型）。
- **不做**交互式 IDE / SaaS / 本地 Agent Server / SSE server / 前端（B34F1
  文档 / 示例 Feature 也不在本步 · 零 UI 代码）。
- **不修改** `harness/demo/target.py`（只读基准）· 不修改既有冻结数据类字段 ·
  不重写同步语义或将 async 做成「另一套引擎语义」；不删既有测试断言（只增 / 回填）。

### 10. 先读这些文件（按顺序）

1. `COMPAT.md`：**B30F1 行**（:62）· **串行步 28**（:113）+ **2026-12-17 重排
   注记**（:117）· 相关行：B2F1（:31）· B7F2（:37）· B7F3（:38）· B8F1（:39）·
   B8F2（:40）· B9F1（:42）· B10F1（:43）· B11F1（:44）· B12F1（:45）· B14F1
   （:46）· B15F1（:47）· B16F1（:48）· B25F1（:53）· B27F1（:59）· B28F1
   （:60）· B29F1（:61）· B31F1（:63）· B34F1（:66）· 依赖边（:142-151）·
   `## v1 圆满清单` 设计决定（v2 取消 / runtime 第一目标 / 可视化三点 / 缺组件
   不 pip / 数据可导出可被调用）· `## API 兼容矩阵`（Checkpointer :176 / Store
   :178 / StateGraph :185 / Send :188 / TimeoutPolicy :189 / NodeTimeoutError
   :206 行 · 机读段 57 行）。
2. `.specify/memory/constitution.md`：原则 I / II / IV / V / VI / VII / VIII /
   IX / X / XI（上游优先）/ XII（最优设计）· v1.7.0 / v1.8.0 / v1.11.0（冻结
   断言沙箱实测）/ v1.14.0（拆分而不删 + 判据不弱）/ v1.17.0（`[otlp]` 唯一
   例外）/ v1.18.x（追认纪律）。
3. `harness/proposals/立项书.md`：§5.2（feature 清单 · 无 B30F1 行 ⇒ COMPAT 权威）·
   §5.5（依赖白名单）· §5.6（达成度双口径）· §5.7（可视化代码归属 · 不引
   `langgraph-api`）· §9.2（验收契约 · 零出站）· §12 D2 · E12。
4. `harness/reports/图框架的行业定位.md`：§0 TL;DR（80% 价值在运行时）· §1.1
   （图运行时定位）· §2.1–§2.4（可视化三层 / 静态图不是调试器）· §3.2（图框架
   提供哪层）· §4.2（RPA 增益）· §6 定位结论（⚠️ 旧定位以 COMPAT v1 清单为准 ·
   仅取分析框架）。
5. `harness/docs/oss/python/langgraph/`：`streaming.md`（`stream` / `astream`·
   v2 信封 `:90`· async 章节 `:242-243,1075-1098`· custom `:519-526`）·
   `fault-tolerance.md:170-262,660-676`（async-only 超时 · 进度信号 · heartbeat ·
   `NodeTimeoutError`）· `interrupts.md` · `persistence.md` · `checkpointers.md` ·
   `stores.md` · `graph-api.md` · `use-graph-api.md:831-855`。
6. 承接 spec（逐条核对 §4）：
   - `specs/b2f1-contracts-protocols/spec.md:1139-1163`（FR-201 async 契约归属 ·
   十法 / `abatch` / 四签名 / 契约修订）· `:170-185,883-906`；
   - `specs/b8f1-conditional-edges-fresh-read/spec.md:199,290-323,643-649,990,1067`
     （path 调用形态 / 双参 / 同步面边界）；
   - `specs/b8f2-stream-modes/spec.md:776-779,952-980,1018,1067-1073`（`stream_events`
     v3 / `astream_events` owner / 控制面边界）；
   - `specs/b7f2-compile/spec.md:36-38,56-59` · `plan.md:537`（DD-23 `transformers`
     / async 面 owner）；
   - `specs/b12f1-concurrency-errors/spec.md`（X-1…X-6 / 并发失败取消语义）；
   - `specs/b14f1-checkpointer-memory-saver/spec.md:1617`（I-4 async 十法）·
     `specs/b15f1-sqlite-saver-state-history/spec.md:1773`（承接-5 Sqlite async
     十法）；
   - `specs/b16f1-update-state-time-travel/spec.md:1188`（D-06 `aupdate_state` /
     `abulk_update_state` 同参 + async 委托）；
   - `specs/b11f1-send-fanout/spec.md:1409`（GAP-3）+ §C.4（描述符不内联边界）；
   - `specs/b27f1-subgraph/tasks.md:357`（W4 async 子图镜像）·
     `specs/b27f1-subgraph/spec.md:619`；
   - `specs/b9f1-command-primitive/spec.md:1126,1320`（async PARENT claim/delivery
     母版）· `specs/b10f1-interrupt-resume/spec.md:1126,1158`（跨层 map async 镜像）；
   - `specs/b29f1-node-policies/spec.md:26,149-215,510-545,575-596`（候选 ④ A /
     P-17…P-26 / E-c `NodeCancelledError` / FR-010 边缘语义）；
   - `specs/b31f1-store/spec.md:277,577,617,628`（P-18 / P-30 / AsyncSqliteStore 承接）·
     `plan.md:357-359,462`（AsyncBatchedBaseStore / `_dedupe_ops`）；
   - `specs/b28f1-defer-global-finalizer/spec.md:376`（defer × async）；
   - `specs/b22f1-get-graph-mermaid/spec.md:877,910`（无 async 镜像义务）·
     `specs/b23f1-draw-mermaid-png-offline/spec.md:656,811`（E-20）·
     `specs/b21f1-otlp-export/spec.md:1088,1155,1245`（OTLP 同步锁定 / 无 async
     镜像义务）· `specs/b25f1-final-acceptance/spec.md`（终验覆盖面）·
     `specs/b34f1-ide-docs-examples/spec.md`（若已建 · 文档 Feature 边界）。
7. 源码与测试落点：
   - `src/freegraph/_stategraph.py`（CompiledGraph 同步方法 / `StateGraph` 节点
     wrapper / 子图 runner / stream 主循环）· `src/freegraph/runtime/superstep.py`
     （`run_graph` / `_run_round` / `_run_single_step` / `_stream_tick`）·
     `runtime/_concurrency.py` · `runtime/_retry.py` · `runtime/_fanout.py` ·
     `runtime/_routing.py` · `runtime/_interrupt.py` · `runtime/_ns.py` ·
     `runtime/_stream*.py` · `runtime/_context.py` · `runtime/_store_context.py` ·
     `runtime/_execution_info.py` · `runtime/_span_hook.py` · `runtime/_checkpoint.py` ·
     `runtime/_time_travel.py` · `runtime/_node_cache.py`；
   - `src/freegraph/persistence/{memory.py, sqlite.py, store.py, sqlite_store.py}`；
   - `src/freegraph/contracts/{protocols.py, runtime.py, run_stream.py, errors.py,
     types.py}` · `tests/facade/test_api_snapshot.py` /
     `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` ·
     `tests/facade/test_runtime_fields.py` · `tests/runtime/test_runtime_*.py`；
   - `harness/scripts/gates/` 与 `specs/b3f1-scaffold-ci-gates/contracts/
     layer-registry.md`。
8. 上游源码（`langgraph 1.2.11` · §5 锚点全部 specify 轮重核 · 不沿用旧行号）：
   `langgraph/pregel/{main.py, _loop.py, _runner.py, _retry.py, _executor.py,
   _algo.py}` · `langgraph/graph/{state.py, _branch.py}` ·
   `langgraph/_internal/{_runnable.py, _timeout.py}` · `langgraph/types.py`,
   `errors.py`, `runtime.py`, `config.py` · `langgraph/checkpoint/base/__init__.py` /
   `checkpoint/memory/__init__.py` · `langgraph/store/base/__init__.py` /
   `base/batch.py` / `memory/__init__.py` · `langgraph/stream/run_stream.py`；
   `langgraph-checkpoint-sqlite` / `langgraph.store.sqlite.aio`（本机未装则按可用
   源码/文档或 B15F1/B31F1 取证记录重核）。

### 11. 使用备注

- **执行 `/speckit.specify` 时**：把「提示词正文」整段作为特性描述传入；把
  `.specify/feature.json` 的 `feature_directory` 切换为
  `specs/b30f1-async`（确保前置脚本定位到新 feature）。
- **串行位置**：**步 28**（U4 · 2026-12-17 重排后序）—— 前置 = 全部同步面已
  交付 ⇒ 立项即开工；后继 = **步 29 B25F1 终验**（MUST 覆盖 async 最终 API 面）
  → **步 30 B34F1 文档 / 示例**（以最终 API 面为准）。
- **上游行号 / 公开面计数 MUST 在 specify 轮重新核实**（本提示词锚点 = 2026-12-17
  仓库现状 + 已装 `langgraph 1.2.11` 实测；`AsyncSqliteSaver` / `AsyncSqliteStore`
  本机 `.venv` 未装，须按 B15F1/B31F1 取证或可用源码重核；不得沿用为 spec 判据）。
- **决策点不得跳过**：Q1（heartbeat × X-7）· Q2（native-asyncio）· Q3（契约面 /
  新符号）· Q4（零依赖异步持久化 / AsyncSqliteStore）· Q5（并发取消与
  `NodeCancelledError`）均须 clarify 轮给出明确裁定并写入 spec；`[NEEDS
  CLARIFICATION]` 不留。
- **红线速查**：零依赖 · 零出站 · 同步面零破坏 · 契约修订 + 追认 · 严格上游
  实证（探针不得凭推理）· `target.py` 只读 · 不得写「留给 v2」。
- 参考资料：`harness/reports/图框架的行业定位.md`（分析框架）· `harness/docs/
  oss/python/langgraph/`（官方文档镜像）· `COMPAT.md` · `立项书.md`。

---

## 下游承接（B2F1 → 本 feature · 2026-12-04 · 只接线）

- **async 契约归属（FR-201）**：B2F1 明确登记 **B30F1 为 async 契约唯一 owner**
  —— ① `Checkpointer` 有上游 async 对应物的**恰十法**（`aget` / `aget_tuple` /
  `alist` / `aput` / `aput_writes` / `adelete_thread` / `adelete_for_runs` /
  `acopy_thread` / `aprune` / `aget_delta_channel_history`）冻结 async 签名，上游
  无 async 对应物的三法（`config_specs` / `get_next_version` / `with_allowlist`）
  不得杜撰 async 签名；② `Store.batch` 冻结 `abatch`；③ `CompiledGraph` 冻结
  `ainvoke` / `astream` / `aget_state` / `aupdate_state`；④ async 签名冻结走
  **契约修订**流程。
- 落点：`specs/b2f1-contracts-protocols/spec.md` FR-201（:1139-1163）· Q1
  （:170-185）· SC-022 / SC-023 / SC-025（:883-906）。

## 下游承接（B8F1 → 本 feature · 2026-12-11 · 只接线）

- **条件边余量（`.path` 可调用形态）**：B8F1/COMPAT :39 登记「`path` 接受
  `Runnable` / async callable」余量并入 B30F1：**async callable** + **同步鸭子
  `Runnable`**（`.invoke` 形态 · 零依赖鸭子类型 · 对齐上游 `RunnableCallable`）·
  上游 `_branch.py:169 _aroute` 调 `await self.path.ainvoke(...)`。
- 落点：`specs/b8f1-conditional-edges-fresh-read/spec.md:990,1067` ·
  `COMPAT.md:39` · `langgraph/_internal/_runnable.py:452,528`。

## 下游承接（B8F2 → 本 feature · 2026-12-10 · 只接线）

- **async 流家族（`astream` / `astream_events`）**：B8F2 FR-044 登记不实现、owner
  = B30F1；`stream_events` 只承载 v3 / `GraphRunStream` 惰性无后台线程 /
  `.subgraphs` 恒空（owner = B8F2 后续增量 sync v3 StreamMux）/ `.messages` 恒空
  / 控制面与上游 v3 附加参数不承载（扩签名走契约修订）。
- **async 投影**：`astream_events(version="v3")` 的返回对象对位上游
  `AsyncGraphRunStream`（`stream/run_stream.py:320`）；`.subgraphs` 恒空边界不
  越界。
- 落点：`specs/b8f2-stream-modes/spec.md:776-779,952-980,1018,1067-1073` ·
  `COMPAT.md:40`。

## 下游承接（B7F2 增量 → 本 feature · 2026-12-14 · 只接线）

- **`transformers` / async 面 owner**：DD-23 实证 `transformers` 纯流式消费 ⇒
  B7F2 只持有 / 传参，消费 owner = B8F2 sync v3 / **B30F1 async**；FR-031 写死
  async 面（`ache` / `atransformers` / `astream_events` 等）归 B30F1；`cache=`
  注入后的节点缓存路径在 async 路径须可用。
- 落点：`specs/b7f2-compile/spec.md:36-38,56-59` · `plan.md:537`（DD-23）。

## 下游承接（B12F1 → 本 feature · 2026-11-12 · 只接线）

- **async 并发语义**：B12F1 行（COMPAT :45）「async 并发（依赖 B30F1）」；
  同步已交付的失败 / 取消 / 异常传播口径（X-1…X-6 · 首异常节点名序 · 取消排队
  未启动 · 其余失败附注 · 中断与真异常优先级）的 **async 对位**必须落地并
  登记偏离（Q5）。
- 落点：`specs/b12f1-concurrency-errors/spec.md` · `COMPAT.md:45`。

## 下游承接（B14F1 / B15F1 → 本 feature · 2026-12-07/08 · 只接线）

- **async 十法**：`MemorySaver`（B14F1 I-4 · `:1617` · 真值行号 `:441,453,468,
  493,516,536,547,565,585,680`）与 `SqliteSaver`（B15F1 承接-5 · `:1773`）的
  async 十法真实现；COMPAT :46 / :47 的「async 变体」**不销账**项由本 feature
  销账；两 saver 的 `with_allowlist` / ns / delta history / `on_checkpoint`
  语义在 async 面同款。
- 落点：`specs/b14f1-checkpointer-memory-saver/spec.md:1617` ·
  `specs/b15f1-sqlite-saver-state-history/spec.md:1773`。

## 下游承接（B16F1 → 本 feature · 2026-12-11 · 只接线）

- **D-06**：`aupdate_state` / `abulk_update_state`（上游 `main.py:2528-2541` 实测
  签名 = 与同步同参 + async 委托）MUST 在 B30F1 落地；语义 = 同步同款（不得另写
  语义）；`aget_state` / `aget_state_history`（含 `subgraphs=` / `filter` /
  `before` / `limit`）同步补齐 async 形态。
- 落点：`specs/b16f1-update-state-time-travel/spec.md:1188`（D-06）·
  `specs/b16f1-update-state-time-travel/spec.md:392,1295`。

## 下游承接（B11F1 → 本 feature · 2026-12-04 · 只接线）

- **GAP-3（async fan-out）**：owner = **B30F1**（步 28）；验收判据 = 异步下 N 个
  fan-out 并发、顺序 / 错误 / 中断与同步逐项等价；异步任务的描述符与同步同构
  （描述符契约与同步共用；5 必需键 + 可选 `producer_node`）；`Send.timeout` 计时
  执行归本 feature（GAP-1）。
- **§C.4 边界保持**：`stream(mode="tasks")` 不内联描述符。
- 落点：`specs/b11f1-send-fanout/spec.md:1409`（GAP-3）· FR-032 表 · §C.4。

## 下游承接（B27F1 / B9F1 / B10F1 → 本 feature · 只接线）

- **B27F1 W4（async 子图镜像）**：async 子图变体复用同一 wrapper / 补丁 config /
  扇出面（同步面为母版）；两形态（编译子图作节点 / 节点内调子图）、ns 贯穿、
  checkpointer 继承、`stream(subgraphs=True)` 扇出、resume 种子与冒泡写回在
  async 路径等效。
- **B9F1（async PARENT）**：`Command.PARENT` claim/delivery 的 async 母版 =
  上游 `_retry.py:753-777`；async 路径上父图 update/goto 投递、父 ns 信封、
  checkpoint 父层归属逐项等价。
- **B10F1 增量（跨层 map async 镜像）**：async `ainvoke` 上跨层多中断 `resume`
  map（by id）路由必须镜像——bundle 分发 / 种子 map 化 / fan-out 账本
  `task_key` 回填 / `_pending_interrupts` 如实计数（锚点 =
  `specs/b10f1-interrupt-resume/spec.md` 增量节 §九）。
- 落点：`specs/b27f1-subgraph/tasks.md:357`（W4）· `specs/b9f1-command-primitive/
  spec.md:1320` · `specs/b10f1-interrupt-resume/spec.md:1126,1158`。

## 下游承接（B29F1 → 本 feature · 2026-12-12/13 · 只接线）

- **超时计时强制（候选 ④ 裁决 A）**：B29F1 已交付三形态归一 / compile 拒绝 /
  `Send.timeout` 解析优先级 / `NodeTimeoutError` 载体与组合语义登记；**实际计时
  强制**（asyncio 取消 · `NodeTimeoutError` 抛点 · 失败尝试 writes 清除 · 每次
  尝试时钟重置 · retry / error_handler 组合顺序）随 B30F1 落地；sync 节点 timeout
  拒绝文案逐字保持（`fault-tolerance.md:174-176` · `_internal/_timeout.py:7-27`）。
- **`NodeCancelledError`（E-c）**：用户节点体自抛 `asyncio.CancelledError` ⇒
  上游 `_retry.py:777-793` 转 `NodeCancelledError`（`errors.py:168-188`）⇒ B30F1
  对位落地（是否进契约层见 Q3/Q5）。
- **idle 刷新信号**：`refresh_on="auto"` 五信号映射（无 LangChain callbacks）与
  `refresh_on="heartbeat"` 的 `runtime.heartbeat()` 冲突 ⇒ Q1 + clarify 实证。
- 落点：`specs/b29f1-node-policies/spec.md:149-215,526,575-596`。

## 下游承接（B31F1 → 本 feature · 2026-12-13 · 只接线）

- **store async 全套（义务 #13）**：母版指向 = 上游 `store/sqlite/aio.py`
  （`AsyncSqliteStore`）+ `store/base/__init__.py` async 变体族（`aget` /
  `abatch` / … · `BaseStore` 抽象 `abatch :745`）；`AsyncBatchedBaseStore`
  （`batch.py:58` · `_dedupe_ops :283`）为 `_dedupe_ops` 真实归属；freegraph
  同步面（`InMemoryStore` / `SqliteStore`）已就绪，async 面（P-18 / P-30）归
  B30F1；`Store` 协议 `batch` 已冻结 ops 族（`Op` / `Result`），async 面沿用。
- 落点：`specs/b31f1-store/spec.md:277,577,628` · `plan.md:357-359,462`。

## 下游承接（B7F3 / B8F3 → 本 feature · X-7 参照 · 只接线）

- `Runtime` 5 字段（`context` / `store` / `stream_writer` / `previous` /
  `execution_info`）在 async 节点注入面等价；X-7 原裁定「`heartbeat` /
  `server_info` / `control` 不交付（付费专用 · 全免费宗旨 · 裁定 18 · L-5）」——
  B30F1 因 `TimeoutPolicy(refresh_on="heartbeat")` 需核对 `heartbeat`（Q1）；
  `server_info` / `control` 仍不交付；不造恒假实现。
- 落点：`specs/b7f3-invoke-full-state/spec.md:255,664,1228,1316` · `COMPAT.md:38,41`。

## 下游承接（B28F1 / B22F1 / B23F1 / B21F1 → 本 feature · 只接线）

- **B28F1**：defer 语义（全图静默门 / join 通道 defer 变体 / `Send` 直触发例外 /
  `finished` 位语义）在 async 路径逐项镜像（`specs/b28f1-defer-global-finalizer/
  spec.md:376`）。
- **B22F1 / B23F1**：`get_graph` / `Graph.draw_mermaid` / `draw_mermaid_png` 为同步
  静态面 ⇒ **无 async 镜像义务**；`get_subgraphs` 保持内部（B34F1 裁定不公开）
  （`specs/b22f1-get-graph-mermaid/spec.md:877` · `specs/b23f1-draw-mermaid-png-
  offline/spec.md:656` E-20）。
- **B21F1**：OTLP 导出 = 同步语义 FR-013 锁定；上游内核零 OTLP ⇒ 无 async OTLP
  镜像义务；本 feature **不扩大**（`specs/b21f1-otlp-export/spec.md:1245`）。

## 下游承接（本 feature → B25F1 / B34F1 · 只接线）

- **B25F1（步 29 · 终验）**：终验 MUST 覆盖全部 async 最终 API 面与验收资产
  （`ainvoke` / `astream` / `astream_events` / 异步状态时间旅行 / 超时取消 /
  异步子图与跨层中断 / async fan-out / async checkpointer + store / 异步并发与
  取消语义）——沿用 B21F1 / B35F1 终验承接先例；本 feature 实现轮须同批更新
  B25F1 承接注记 / spec 覆盖清单。
- **B34F1（步 30 · 文档 / 示例 Feature）**：以本 feature 交付后的**最终 API 面**
  为准编写开发者文档 / 示例 / 文档化 JSON schema；不得写入未交付面或「留给 v2」
  措辞；本 feature 不写文档 Feature 本体。

## 依据

- `COMPAT.md`：:62（B30F1 行）· :113（串行步 28）· :117（重排注记）· :31（B2F1）·
  :37（B7F2）· :38（B7F3）· :39（B8F1）· :40（B8F2）· :41（B8F3）· :42（B9F1）·
  :43（B10F1）· :44（B11F1）· :45（B12F1）· :46（B14F1）· :47（B15F1）· :48
  （B16F1）· :53（B25F1）· :59（B27F1）· :60（B28F1）· :61（B29F1）· :63（B31F1）·
  :66（B34F1 · 文档 Feature · 步 30）· :142-151（依赖边）· `## v1 圆满清单`。
- `.specify/memory/constitution.md`：原则 I / II / IV / V / VI / VII / VIII /
  IX / X / XI / XII · v1.7.0 / v1.8.0 / v1.11.0 / v1.14.0 / v1.17.0 / v1.18.x。
- `harness/proposals/立项书.md`：§5.2 · §5.5 · §5.6 · §5.7 · §9.2 · §12 D2 ·
  E12。
- `harness/reports/图框架的行业定位.md`：§0 TL;DR · §1.1 · §2.1–§2.4 · §3.2 ·
  §4.2 · §6（分析框架；旧定位以 COMPAT v1 清单为准）。
- `harness/docs/oss/python/langgraph/`：`streaming.md` · `fault-tolerance.md` ·
  `interrupts.md` · `persistence.md` · `checkpointers.md` · `stores.md` ·
  `graph-api.md` · `use-graph-api.md`。
- `specs/b2f1-contracts-protocols/spec.md` FR-201 · `specs/b8f1-conditional-edges-
  fresh-read/spec.md` · `specs/b8f2-stream-modes/spec.md` · `specs/b12f1-
  concurrency-errors/spec.md` · `specs/b14f1-checkpointer-memory-saver/spec.md` I-4 ·
  `specs/b15f1-sqlite-saver-state-history/spec.md` 承接-5 · `specs/b16f1-update-
  state-time-travel/spec.md` D-06 · `specs/b11f1-send-fanout/spec.md` GAP-3 ·
  `specs/b27f1-subgraph/{spec.md,tasks.md}` W4 · `specs/b9f1-command-primitive/
  spec.md` · `specs/b10f1-interrupt-resume/spec.md` · `specs/b29f1-node-policies/
  spec.md` · `specs/b31f1-store/{spec.md,plan.md}` · `specs/b28f1-defer-global-
  finalizer/spec.md` · `specs/b22f1-get-graph-mermaid/spec.md` · `specs/b23f1-draw-
  mermaid-png-offline/spec.md` · `specs/b21f1-otlp-export/spec.md` ·
  `specs/b25f1-final-acceptance/spec.md`。
- 上游 `langgraph 1.2.11`：`pregel/main.py` · `pregel/_loop.py` · `pregel/_runner.py` ·
  `pregel/_retry.py` · `pregel/_executor.py` · `graph/_branch.py` · `graph/state.py` ·
  `_internal/_runnable.py` · `_internal/_timeout.py` · `errors.py` · `runtime.py` ·
  `checkpoint/base/__init__.py` · `checkpoint/memory/__init__.py` · `store/base/
  __init__.py` · `store/base/batch.py` · `store/memory/__init__.py` ·
  `stream/run_stream.py`（行号见 §5；specify 轮 MUST 重核）。
