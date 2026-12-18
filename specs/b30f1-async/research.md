# Research: B30F1 · async 全套（Phase 0 · 决策台账 + 勘察台账 + 探针台账）

**Date**: 2026-12-17 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

本文件解决 plan Technical Context 的全部未知项。三类内容：

1. **决策台账 R-1…R-12**（Decision / Rationale / Alternatives）——spec Q1–Q5 裁决的
   工程落地方式；
2. **勘察台账**（freegraph 同步架构 14 点 + 上游 `langgraph 1.2.11` async API 15 点 ·
   2026-12-17 双侧勘察 · 全部带行号证据）；
3. **探针台账 PR-1…PR-10**（行为断言的运行时实测清单 · tasks 轮承载 · 宪法「只读源码
   不足以支撑行为断言」）。

---

## 一、决策台账（R-1…R-12）

### R-1 · async 执行内核落点与共享策略

- **Decision**: L2 新增三个私有模块——`runtime/_async_concurrency.py`（并发收敛）/
  `runtime/_async_retry.py`（重试 + 超时）/ `runtime/_async_loop.py`（轮次/循环/任务
  调用）；轮次与循环的**阶段结构照同步母版 copy-adapt**（`_run_round` 阶段②/②′/③/③″/
  ⑥ 与 `_run_graph_loop` 轮骨架逐项镜像）；**纯逻辑全部直接复用**：通道/归约/触发
  （`runtime/channel.py` 等）、`_first_error` / `attach_failure_notes` /
  `_collect_interrupts`（superstep.py:2279-2349）、fan-out 账本（`runtime/_fanout.py`）、
  defer 门、递归上限（`runtime/_recursion.py`）、v2 信封（`_stategraph.py:_v2_envelope`）、
  `StreamSession`（`runtime/_stream.py`）、`_checkpoint.py` helper 族。同步侧**零改动**
  （仅 `_routing.py` / `_time_travel.py` additive）。
- **Rationale**: ① 上游 `_algo.py` 零 `async def`（2026-12-17 实测）证明「规划共享、
  执行分叉」是上游同款分工——但上游共享的前提是 `_algo` **预先拆分**；freegraph 同步侧
  `_run_round`（superstep.py:1661-2321）是单体同步函数，重拆会触碰已冻结同步行为面
  （FR-040 红线 · Green Baseline 3922 在案）。② 复用面足够大（选择/信封/账本/门控/
  通道全纯函数）使可漂移面收敛到「任务提交与等待」一层。③ D-01/D-22 双跑对拍 = 漂移
  守卫。登记为 X-07（结构性 DIFF · 可观察行为 SAME）。
- **Alternatives considered**: ① 大重构抽纯函数共享（触碰同步冻结面 · 否决）；
  ② 线程池包装同步引擎跑 async 门面（无法原生 await async 节点 / 无法真取消超时 ·
  Q2 已否决）；③ 单一大文件 `_async_kernel.py`（三模块按职责拆分 = 同步侧
  `_retry`/`_concurrency`/`superstep` 分工的对位 · 否决合并）。

### R-2 · 确定性失败语义实现（Q5=A 落地）

- **Decision**: `arun_tasks_concurrently(tasks, *, cap, routable_task_ids)` 返回与同步
  `run_tasks_concurrently`（`_concurrency.py:185-268`）**同形的 outcomes 列表**
  （`_TaskOutcome` 复用 · TaskId 序）。内部：每任务 `asyncio.create_task(_aworker(...))`
  （任务内 with-块做任务级绑定）· `asyncio.Semaphore(cap)` 门控（cap 沿 `_resolve_cap`
  · `_concurrency.py:97-111` 复用）· 首个真实失败（非 routable 中断）⇒ cancel 全部未
  完成任务 → **await 全部任务收尾** → 按 TaskId 序收集 outcomes → 交回轮级 ⑥ 抛出点
  （复用同步同一 `_first_error(by_id)` / `attach_failure_notes` / `_collect_interrupts`）。
  `GraphInterrupt` 不即时抛、收集进 outcomes（同步 `_worker:131-137` 先例对位）。
- **Rationale**: 「同一选择函数 = 同一确定性保证」——不造第二套失败语义（原则 XII）；
  与上游 FIRST_COMPLETED 即时抛（`_runner.py:482-484,650-697` set 迭代序）的差异 =
  已裁决的 STRICTER（P-25 · 发起者拍板「确定性比上游更严格」）。
- **Alternatives considered**: ① 照抄上游 done-set 即时选择（放弃 B12F1 冻结判据 ·
  Q5 否决）；② `asyncio.TaskGroup`（首异常即取消全部 + 异常聚合语义与 B12F1
  「等待收尾 + 节点名/TaskId 序选择」不同构 · 否决）；③ 首败即抛不等待（残留悬挂 task ·
  违 FR-007 · 否决）。

### R-3 · async 重试 / 超时引擎（GAP-1 计时强制）

- **Decision**: `runtime/_async_retry.py` 逐字对位上游：
  - `arun_with_retry(fn, policies, *, name, on_attempt)`（上游 `_retry.py:685-838`
    结构）：`on_attempt` 无条件推进含首尝试（同步 `_retry.py:118-119` 对位）·
    `GraphInterrupt` / `ParentCommand` 直通 · 多策略首中即停 · 不可重试透传 · 退避公式
    `min(max_interval, initial × factor^(attempts-1))` · 加性 jitter `+ _uniform(0,1)`
    怪癖照抄 · `await _asleep(sleep_time)` seam（同步 `_sleep` seam 对位 · monkeypatch
    可换）；
  - `_arun_with_timeout`（上游 `:422-517`）：进度账本（`_last_progress` monotonic 时间戳
    + `touch()` 以 ~idle/4 限速 · 上游 `_TimedAttemptScope:128-223` 对位）+ run watchdog
    （`await asyncio.sleep(run_timeout)` 后 raise · 上游 `:417-419`）+ idle watchdog
    （remaining 计算 sleep · 上游 `:215-223`）+ `asyncio.wait({bg, *watchdogs},
    FIRST_COMPLETED)` + 超时序列 `scope.close()` → `task.writes.clear()` → `bg.cancel()`
    → `raise NodeTimeoutError(...) from exc`（上游 `:486-502` 逐字序）；
  - **每 attempt 时钟重置**：`_start_timed_attempt` 每轮重建（上游 `:732-736`）；
  - `refresh_on="auto"` 五信号映射：guarded send（state writes）/ guarded stream
    （async stream chunks）/ guarded call（子任务调度）/ stream-writer 调用四信号
    直接对位（上游 `:225-271`）；第五信号 = LangChain callback（freegraph 无生态 ⇒
    X-03 登记）；`refresh_on="heartbeat"` ⇒ 计时尝试期间 `with bind_heartbeat(scope.touch)`
    （私有 contextvar · IC-2 裁决 A · 仿 execution_info/node_error 先例）；
  - `NodeCancelledError` 判别：`_is_user_raised_cancelled()` = 照抄上游 `:315-334`
    （`asyncio.current_task().cancelling() == 0` ⇒ 用户自抛 ⇒
    `raise NodeCancelledError(name) from exc`；`>= 1` ⇒ 框架取消传播）；
  - sync 目标安全网：沿用同步 `sync_timeout_unsupported` 抛点结构（superstep.py:1914-1915
    对位 · async 路径同样先于重试循环检查「生效 timeout 非 None 且目标为同步节点」）。
- **Rationale**: 全部结构有上游行号级母版 ⇒ 照抄（原则 XI）；seam 注入 = B29F1 先例
  延续（测试确定性）；sync 拒绝面（compile `ValueError` 文案）零弱化。
- **Alternatives considered**: ① `asyncio.timeout` / `timeout()` 上下文（3.11 可用但
  与上游 watchdog 结构不同构 · idle 语义无对位 · 否决）；② 复用同步 `run_with_retry`
  包 `to_thread`（无法取消 · Q2 否决）；③ idle 信号只做 heartbeat 不做 auto（与上游
  能力缺口不符 · 否决）。

### R-4 · `CompiledGraph` 异步门面（L3 · +8 方法）

- **Decision**: `_stategraph.py` additive：
  - `ainvoke(input, config=None, *, context=None)`：同步 `invoke`（:1433-1518）的异步
    对位——`_takeover_context_config` / `bind_run_ids` / `trace_run_scope` / `bind_store`
    with 块复用 → `arun_graph` → `InterruptResult.as_result_dict()` 或 `result.state`
    同形收尾。**不采用**上游 astream 全耗尽收敛式（`main.py:4066-4134`）——freegraph
    冻结的 `invoke` 可观察形态（终态字典 / `__interrupt__` 合并 / 异常透传）以同步面为
    准（FR-008 同参同终态），双跑 D-01 对拍钉死；
  - `astream(...)`：异步生成器；version 校验 / `_normalize_stream_modes` 复用同步纯
    函数；`_astream_main_loop` / `_astream_main_loop_tagged` = `_stream_main_loop`
    （:1690-1858）/ tagged（:1589-1622）的异步孪生——`StreamSession` with-块、7 mode
    分派、`_v2_envelope`、子层排空（子层先于父层）逻辑逐项镜像；`messages` mode 保持
    零发射点（同步现状对位 · 登记项 7）；
  - `astream_events(input, config=None, *, version="v3", **kwargs: Any)`：**普通 def 返回
    awaitable**（上游 `:3743-3780` v3 分支同形：`return self._aevents_impl(...)`）；
    v3-only 校验 / `**kwargs` 显式 `TypeError` 拒绝 / beta 警告沿同步 `stream_events`
    （:1657-1681）；驱动源 = `_astream_main_loop(input, config, ("values",), run_id)` +
    `_v2_envelope`（同步 :1686-1688 对位）→ 构造 `AsyncGraphRunStream`；
  - `aget_state(config, *, subgraphs=False)`：同步 `get_state`（:1881-1922）对位——
    `resolve_read_config` / `require_saver` 复用 + **`await saver.aget_tuple`** +
    `assemble_snapshot` 复用 + `_aggregate_subgraph_states` async 变体（子图递归 await
    子图 `aget_state`）；
  - `aget_state_history(config, *, filter=None, before=None, limit=None)`：异步生成器
    ——`async for c in saver.alist(...)` + `assemble_snapshot` 逐项产出（同步 :1924-1952
    对位）；
  - `aupdate_state` / `abulk_update_state`：委托 `runtime/_time_travel.py` 新增
    `abulk_update_state` async 镜像（`update_state` ≡ bulk 单条目恒等式同款 ·
    :1954-2008 对位）；内部 saver 调用全走 `aget_tuple` / `aput` / `aput_writes`
    （FR-017 · spy 断言）。
- **Rationale**: 「签名与同步面同参 + await/async 迭代」（spec 目标 2）；FR-012 不扩
  上游未承接参数（`interrupt_before` / `durability` / `control` / `print_mode` 等一律
  不加）。
- **Alternatives considered**: ① ainvoke 走上游 astream 收敛式（freegraph invoke 冻结
  形态优先 · 否决）；② `aget_state_history` 返回 list（spec 明示异步迭代器 · 否决）。

### R-5 · `AsyncGraphRunStream`（L1 新符号 · X-06）

- **Decision**: `contracts/run_stream.py` 新增 `AsyncGraphRunStream`：公开面**逐字**对位
  上游，**投影类型镜像同步 `GraphRunStream`**（AM-1 裁决 A）：`values` = 单消费者异步
  迭代器属性（产出 values 事件的 `data` · 二次迭代 `RuntimeError`）· `messages` /
  `subgraphs` = 恒空异步迭代器 · `extensions` = 空 Mapping · 协程 `output()` /
  `interrupted()` / `interrupts()`（先驱动到耗尽再取值 · 幂等 · 上游 `:537-578`）· `__aiter__`
  （原始 v2 信封单消费者）· `__aenter__` 返回自身 / `__aexit__` = `abort()`（上游
  `:526-535`）· 单消费者二次订阅 ⇒ `RuntimeError`（同步 `_single_consumer` :140-157
  对位）；内部 = 同步 `GraphRunStream` 缓冲泵（:82-86 `_drive`）的异步对位：
  调用方驱动（无后台任务）· 惰性（消费触发推进）· `asyncio.Condition` take-a-number
  （上游 `:385,437-453` 同款·保证同一时刻至多一个 `__anext__` 在途）。`.subgraphs` /
  `.messages` 恒空（B8F2 边界）。
- **Rationale**: 上游 StreamMux/StreamChannel 多路复用器服务于 `transformers` /
  `LifecycleTransformer` / 控制面消费方——freegraph v1 全部不承载（X-05）⇒ 复制 =
  死代码；可观察面不变 ⇒ X-06 结构 DIFF 登记。
- **Alternatives considered**: ① 完整复制 StreamMux + StreamChannel（死代码面大 ·
  违原则 XII · 否决）；② async def astream_events（`await graph.astream_events(...)`
  语义与上游 v3 overload `Awaitable[AsyncGraphRunStream]` 不同形 · 否决）。

### R-6 · `Checkpointer` async 恰十法 + `MemorySaver`

- **Decision**: `contracts/protocols.py` `Checkpointer` +恰十法（签名**逐字**对位上游
  `checkpoint/base/__init__.py:441-719`：`aget(config)` / `aget_tuple(config)` /
  `alist(config, *, filter, before, limit)` 异步生成器 / `aput(config, checkpoint,
  metadata, new_versions)` / `aput_writes(config, writes, task_id, task_path="")` /
  `adelete_thread(thread_id)` / `adelete_for_runs(run_ids)` / `acopy_thread(source_thread_id,
  target_thread_id)` / `aprune(thread_ids, *, strategy="keep_latest")` /
  `aget_delta_channel_history(*, config, channels)`）；freegraph 协议**纯抽象风格不变**
  （不复制上游 `aget` 的默认委托体与 `aget_delta_channel_history` 基类实现——实现由
  各 saver 提供）。`MemorySaver` +十法 = **直接委托同步法**（上游 `InMemorySaver`
  实测直调无 executor：`aget_tuple` → `self.get_tuple` 等 · 勘察 §8 · 怪癖照抄）；
  `alist` = 同步 `list` 包异步生成器（上游 `:546-566` 同款）；**自研三法
  （`adelete_for_runs` / `acopy_thread` / `aprune`）freegraph 补齐实现**（直接委托同步
  自研法——上游 `InMemorySaver` 未覆写三法属上游自身缺口，freegraph B14F1 X-09 已交付
  同步真实现 ⇒ async 面对位补齐 · FR-015 明示）；`with_allowlist` / `config_specs` /
  `get_next_version` **不杜撰** async（FR-014）。**IC-1 裁决 A**：`SqliteSaver` 同步类
  亦承载同款十法 async（`to_thread` 委托）——因 `Checkpointer` 是 `@runtime_checkable`
  协议 ⇒ 保住 `isinstance(SqliteSaver, Checkpointer)`（`_stategraph.py:162` 编译期校验）
  与 `compile(checkpointer=SqliteSaver(...))`（FR-040 零破坏）；`AsyncSqliteSaver`
  继承之。
- **Rationale**: 「上游有答案 ⇒ 照抄」+「判据不弱于原判据」（自研同步法不得 async 面
  缺位）双纪律的交集处置。
- **Alternatives considered**: ① 协议带默认委托体（破坏 freegraph「纯抽象无默认实现」
  既有风格 · COMPAT :176 在案 · 否决）；② `to_thread` 卸载 MemorySaver（无阻塞 I/O ·
  徒增线程切换 · 上游也直调 · 否决）。

### R-7 · `AsyncSqliteSaver` / `AsyncSqliteStore`（Q4=A · `persistence/aio.py`）

- **Decision**: **IC-1 裁决 A（协议接缝）**：`Checkpointer` 为 `@runtime_checkable` 协议
  ⇒ async 十法的实现本家 = `SqliteSaver`（`persistence/sqlite.py` · `to_thread` 薄包装 ·
  `alist` 物化后异步生成器 · 单连接 + `threading.Lock`（sqlite.py:188）+
  `check_same_thread=False`（:207）+ WAL 模型复用 · `isinstance(SqliteSaver, Checkpointer)`
  与同步 `compile(checkpointer=SqliteSaver(...))` 零破坏）；新文件
  `src/freegraph/persistence/aio.py`（L4 · 目录条目自动命中 · G30 署名头）：
  `AsyncSqliteSaver(SqliteSaver)` / `AsyncSqliteStore(SqliteStore)` 独立同名子类（Q4=A ·
  继承同步类 async 十法/六法 · 零逻辑复制）+ `from_conn_string` = async 上下文管理器
  对位（产出 Async 子类实例 · 上游 `aio.py` 同形）。`SqliteStore`（`sqlite_store.py`）
  同批承载六法 async（`abatch` = `to_thread(self.batch)` · 其余薄包装 ·
  `isinstance(SqliteStore, Store)` 零破坏）。`alist` 语义注记：一次性物化 vs 上游流式
  产出 · 结果一致 · 内存面登记 KR-9。`persistence/__init__.py` `__all__` 6→8。
- **Rationale**: 零依赖红线（禁 `aiosqlite`）下 `to_thread` 是标准库唯一正解（Q4 子项
  裁决）；类形态照抄上游同名类（Q4=A 发起者裁决 · 理由留档：async 是独立体系）；
  继承 = 零逻辑复制（原则 XII）；同步类承载 async 方法 = 协议 runtime_checkable 接缝
  的必需处置（IC-1 裁决 A）。
- **Alternatives considered**: ① 既有类挂 async 方法且无独立同名类（Q4 用户裁决否决
  ——独立同名类保留，且同步类同时承载以满足协议）；② `aiosqlite`（红线禁止）；
  ③ 每方法独立 executor（默认 executor 即 `to_thread` 底层 · 无收益）；④ 只在独立类
  实现并放宽编译期校验（破坏冻结 `isinstance` 判据 · IC-1 否决）。

### R-8 · `Store` async 六法 + `InMemoryStore`

- **Decision**: `contracts/protocols.py` `Store` +`abatch(ops)` 抽象成员 + 五便捷法
  （`aget` / `asearch` / `aput` / `adelete` / `alist_namespaces` · 签名逐字对位上游
  `store/base/__init__.py:745,1027,1060,1145,1239,1253`）；纯抽象风格不变（上游便捷法
  的默认 `abatch` 委托体不复制——实现由各 store 提供，委托**链**照抄：`aget` → 校验 →
  `GetOp` → `abatch([op])[0]` 等，上游勘察 §9）。`InMemoryStore` +六法直接实现：复用
  `_prepare_ops` / `_batch_search` / `_apply_put_ops` 等纯 helper（store.py:658-738）；
  embedding 同步鸭子 callable ⇒ `await asyncio.to_thread(embed_fn, text)`（= 上游
  `run_in_executor` 语义对位 · 勘察 §11 · FR-024 兼容口径钉死）；`adelete` =
  `PutOp(value=None)` 同款（上游 `:1250-1251`）；**IC-1 裁决 A**：`SqliteStore` 同步类
  亦承载六法 async（`abatch` = `to_thread(self.batch)` · 其余五法委托链对位 ·
  去重语义随同步 `batch` 既有实现 · 上游 `_dedupe_ops` `batch.py:289-335` 语义对位核验
  入探针 PR-8）；`AsyncSqliteStore` 继承之。
- **Rationale**: 同步面六法已交付（B31F1）⇒ async 面 = 委托链 + 卸载 · 零语义重写。
- **Alternatives considered**: ① `AsyncBatchedBaseStore` 队列攒批复制（上游该类服务
  跨线程同步→异步桥 · freegraph 无此场景 · 死代码 · 否决）；② embedding 直调不卸载
  （可能阻塞循环 · 与上游语义不符 · 否决）。

### R-9 · `Runtime.heartbeat`（Q1=A 落地）

- **Decision**: `contracts/runtime.py` `Runtime` dataclass +第 6 字段
  `heartbeat: Callable[[], None] = field(default=_no_op_heartbeat)`（`_no_op_heartbeat`
  模块私有 · 上游 `runtime.py:110,209` 逐字对位）；frozen/slots/kw_only 不变；无
  `_RuntimeOverrides` / `Runtime.replace` 新增（上游内部类不复制）。**心跳注入通道 =
  私有 contextvar（IC-2 裁决 A）**：`runtime/_execution_info.py` 加性追加 `_HEARTBEAT`
  contextvar + `bind_heartbeat` / `get_heartbeat`（仿 `_EXECUTION_INFO` / `_NODE_ERROR`
  先例 · 缺省 = no-op 可调用）；`_arun_with_timeout` 在计时尝试期间
  `with bind_heartbeat(scope.touch)`（with 退出恢复 token）；`_wrap_node_action` 构造
  `Runtime` 时填 `heartbeat=get_heartbeat()`（尝试外 no-op）。X-7 注记（B7F3 spec 增量节
  + `contracts/runtime.py` docstring）+ `test_runtime_fields.py` 冻结断言加性更新
  （5→6 字段 · `_FORBIDDEN_FIELDS` 删 `heartbeat` 留 `server_info`/`control` · AST 扫描
  同步 · 拆分而不删）。
- **Rationale**: 上游实证 heartbeat 缺省即 no-op 免费能力（非平台付费面）⇒ X-7
  「付费专用」前提不成立（Clarifications 节留档）。
- **Alternatives considered**: ① 维持 X-7 不交付（`refresh_on="heartbeat"` 无法兑现 ·
  与 runtime 全对齐冲突 · Q1 否决）；② 独立心跳机制（更复杂 · Q1 否决）。

### R-10 · 条件边 async 与同步鸭子 `Runnable`（B8F1 余量）

- **Decision**: `runtime/_routing.py` additive（同步函数体零改动）：
  - 同步路径 `call_route_function`（:181-206）扩展：`path` 为**鸭子 `Runnable`**
    （`hasattr(path, "invoke")` 且非普通函数/lambda/method）⇒ 走 `path.invoke(...)`
    （双参判别沿 `_accepts_config` 规则 :209-220：鸭子 `.invoke` 第二参名 == `config`
    ⇒ `path.invoke(fresh_view, config=config)` 否则 `path.invoke(fresh_view)`）；
    普通函数路径零变化；
  - 新增 `_acall_route_function(path, fresh_view, config)`（async）：判别序 =
    ① 鸭子且有 `.ainvoke` ⇒ `await path.ainvoke(...)`（双参同规则）；② async callable
    （`inspect.iscoroutinefunction` 或 `__call__` 为 coroutine function——上游
    `is_async_callable:528-536` 逐字对位）或调用返回 awaitable ⇒ `await`（FR-003 单次
    调用 + awaitable 检查同款）；③ 其余同步 callable / 鸭子 `.invoke` ⇒ 直接调用
    （事件循环内 · FR-003 上游怪癖照抄）；
  - `_async_loop` 路由求值阶段（阶段③′）调 `_acall_route_function`；fresh 读构造
    （`local_read(..., fresh=True)` :166）/ 每边一次求值 / `resolve_route_result`
    解析全复用；零 langchain import。
- **Rationale**: 上游 `_aroute`（`_branch.py:169-190`）恒双参调 `path.ainvoke` +
  `RunnableCallable` 内部消化单双参——freegraph 无 `RunnableCallable` 载体 ⇒ 判别规则
  前置到调用点（X-01 鸭子降级同款处置）。
- **Alternatives considered**: ① 引入 freegraph 版 `RunnableCallable` 包装（新载体 ·
  违「不造第二套」 · 否决）；② async 路径同步 path 走 `to_thread`（违 FR-003 已裁决 ·
  否决）。

### R-11 · 子图 / 跨层中断 / fan-out 镜像（W4 / B9F1 / B10F1 / GAP-3）

- **Decision**:
  - `_stategraph.py` 新增 `_make_async_subgraph_runner`（`_make_subgraph_runner`
    :291-416 的 W4 镜像 · 十项职责逐项：父 ns → 子 ns / 父 saver 补丁 / stream 扇出 /
    嵌套旗标 / 子图执行入口（流式语境 ⇒ 子图 `_astream_main_loop` 不持久化 · 非流式 ⇒
    `arun_graph` 持久化谱系——同步双路径 :374-388 对位）/ 父键过滤 / resume 种子 /
    冒泡载荷写回 / 输出过滤）；`_build_spec`（:2605-2621）对 `CompiledGraph` action
    的包装改为**同时挂 `run`（同步）与 `arun`（异步）**两入口——async 执行路径调
    `arun`，同步路径调 `run`（既有行为零变化）；
  - 任务调用协议（`_async_loop` 内）：`result = fn(*args, **kwargs)`；
    `inspect.isawaitable(result)` ⇒ `result = await result`（单次调用 · 零依赖鸭子 ·
    覆盖 async def / 返回 awaitable / 同步三种形态 · FR-003）；
  - `Command.PARENT` async claim/delivery：照抄上游 `_retry.py:753-772` 判别结构
    （claim 判据 `cmd.graph in (ns, recast, task.name)` → writers 就地投递；
    `cmd.graph == Command.PARENT` → `replace(cmd, graph=父ns)` 改写后冒泡）——freegraph
    同步侧 `_guarded` 认领钩子（superstep.py:2001-2032）为母版 · async 孪生；
  - 跨层多中断 `resume` map（by id）：bundle 分发 / 种子 map 化 / `task_key` 回填 /
    `_pending_interrupts` 计数全复用 `_ns.py` / `_interrupt.py` / `_fanout.py` 既有
    载体（contextvars 在 asyncio 任务间天然传递 · 勘察 §3 `copy_context` 先例）；
  - GAP-3 fan-out：`_fanout.py` 账本零改动（`make_fanout` / `renumber_fanout` /
    `encode_fanout` 纯函数复用）；描述符导出公式同一（5 必需键 + 可选
    `producer_node`）；`Send.timeout` 优先级解析沿 `task_timeouts` 平行数组结构
    （superstep.py:1785-1788 对位）；`stream(mode="tasks")` 不内联描述符（§C.4）。
- **Rationale**: 「不得另造第二套机制」（FR-029 明示）；载体全部复用。
- **Alternatives considered**: ① wrapper 运行期探测事件循环选路（非确定性 · 否决）；
  ② 子图统一走 `arun`（同步路径回退破坏 FR-040 · 否决）。

### R-12 · 契约修订与计数链条

- **Decision**: contracts `__all__` 50→**52**（+`AsyncGraphRunStream` ·
  +`NodeCancelledError`）；persistence `__all__` 6→**8**（+`AsyncSqliteSaver` ·
  +`AsyncSqliteStore`）；协议成员 +23（Checkpointer 10 / Store 6 / CompiledGraph 7）；
  `Runtime` +1 字段（heartbeat · 数据类字段非独立符号）；runtime `__all__` **32 不变** /
  门面 **11 不变**。全链条：`public-api-snapshot.txt` 再生 + `tests/facade/
  test_api_snapshot.py` + manifest `public-api.md` bucket + COMPAT 机读段 + API 矩阵行
  （Checkpointer :176 / Store :178 / StateGraph :185 / Send :188 / TimeoutPolicy :189 /
  NodeTimeoutError :206 行注记）+ **一次追认**（`harness/verification/B30F1/
  manual-verification.md` 签署 · 未签署前 MUST NOT 合入）。计数在实现轮重测（参考值：
  门面 11 / 契约层 50 / runtime 32 / observability 8 · 2026-12-17 实测确认）。
- **Rationale**: B16F1（14 处）/ B29F1（12 backstop）先例全链条清单。
- **Alternatives considered**: 无（治理纪律非分叉）。

---

## 二、勘察台账（2026-12-17 · 双侧 · 全部带行号）

### 2.1 freegraph 同步架构（代理勘察 · 14 点摘要）

| # | 事实 | 证据（文件:行号） |
|---|---|---|
| F-1 | `CompiledGraph` 8 公开方法：`invoke`:1433 / `stream`:1520 / `stream_events`:1624 / `get_graph`:1860 / `get_state`:1881 / `get_state_history`:1924 / `update_state`:1954 / `bulk_update_state`:1989；13 实例键 | `_stategraph.py:1341-1391` |
| F-2 | 流式主循环 `_stream_main_loop`:1690-1858（轮循环 :1753 · tick :1761 · mode 分派 :1774-1858）；tagged 孪生 :1589-1622（子层先于父层 :1618-1622）；v2 信封 `_v2_envelope`:1131-1160 | `_stategraph.py` |
| F-3 | 子图 wrapper：`_make_subgraph_runner`:291-416（流式/非流式双路径 :374-388）；装配点 `_build_spec`:2605-2621；`__freegraph_subgraph__` 标记 :415 | `_stategraph.py` |
| F-4 | `run_graph`:3392-3402（签名含 `node_cache=`）；`_run_graph_loop`:2935-3190；`_run_round`:1661-2321（`_bind._inner`:1845-1999 · `_on_attempt`:1875-1882 · sync 安全网 :1914-1915 · ③″ handler 批 :2075-2172 · ⑥ 唯一抛出点 :2279-2321）；`max_concurrency` 生效点 :2036-2066 | `runtime/superstep.py` |
| F-5 | B12F1 确定性口径：`run_tasks_concurrently`:185-268（FIRST_COMPLETED :242 · 墙钟首败 cancel pending :254 · 运行中等待 :259 · outcomes 按 TaskId 序 :268）；`_first_error`:2324-2341（**TaskId 序最靠前**）；`attach_failure_notes`:162-182；`_resolve_cap`:97-111（缺省 `min(32, cpu+4)`） | `_concurrency.py` / `superstep.py` |
| F-6 | contextvars 传播 = `copy_context()` 整体快照（`ctx.run(_worker, ...)` :237-238 · 无逐 var 枚举 · wrapper 可写机制依赖该继承） | `_concurrency.py:237-238` · superstep.py:1604 注记 |
| F-7 | 同步重试引擎：seam `_sleep`/`_uniform`:52-53 · `run_with_retry`:94-100（on_attempt 无条件推进 :118-119 · 中断/PARENT 直通 :122-133 · 加性 jitter :156-158） | `runtime/_retry.py` |
| F-8 | contextvar 族：`_CONTEXT` / `_STORE`（三态哨兵）/ `_EXECUTION_INFO` + `_NODE_ERROR` / `_SPAN_TRACER` / `_RUN`+`_TASK`（中断双表）/ `_TASK_NS`+`_NESTED`+`_RUN_CONFIG`+`_RUN_SAVER` / `_STREAM_WRITER` 等 9 个 | `_context.py` 等六模块 |
| F-9 | 协议现状：`Checkpointer` 十三法（async 注记 :147-149 预告归 B30F1）· `Store` 六法（:259）· `CompiledGraph` 八法 · 无 `Runtime` 协议（数据类）；`Runtime` 5 字段（frozen slots kw_only） | `contracts/protocols.py:105-457` · `contracts/runtime.py:133-184` |
| F-10 | `GraphRunStream` 公开面：`output`/`interrupts`/`interrupted`/`values`/`messages`（恒空）/`subgraphs`（恒空）/`extensions`/`__iter__` · `_drive` 缓冲泵 :82-86 · 单消费者 :140-157 | `contracts/run_stream.py:51-157` |
| F-11 | `NodeTimeoutError` 六字段载体已交付（构造 `(node, elapsed, *, kind, idle_timeout, run_timeout)` · 双消息模板 · 不继承 `TimeoutError` · 「交付不抛」注记 :170-172） | `contracts/errors.py:156-208` |
| F-12 | Sqlite 线程安全模型：单连接 :186 · `threading.Lock` :188 · 临界区 8 处 · `check_same_thread=False` :207 · WAL :216 | `persistence/sqlite.py` |
| F-13 | Store 同步面：`InMemoryStore` 六法 + 纯 helper（`_prepare_ops`:658 / `_batch_search`:584 / `_apply_put_ops`:693）；`SqliteStore` 六法 + `batch`:674 + TTL sweeper | `persistence/store.py` / `sqlite_store.py` |
| F-14 | 条件边：`call_route_function`:181-206（`_accepts_config` 双参判别 :209-220 · fresh 读一次 :166）；`route_config` = 原始 config 透传 | `runtime/_routing.py` · superstep.py:2223-2230 |
| F-15 | 时间旅行：`bulk_update_state`:82-112（saver 直调）；`get_state`/`get_state_history` 不经 `_time_travel`（门面直调 saver + `assemble_snapshot`） | `runtime/_time_travel.py` · `_stategraph.py:1881-1952` |
| F-16 | 层注册表：`runtime/`→L2 / `persistence/`→L4 目录条目自动命中（零新条目）；G2 = contracts 零内部/第三方 import；同层 import 例外仅 L1/L6（runtime 单元内 import 沿既有先例） | `layer-registry.md:37-45,94-103` |
| F-17 | 差分 skip 纪律：函数体内 importorskip（conftest.py:9-13 · 模块级污染 `sys.modules` 观测）；`upstream_version` 夹具 conftest.py:25-33 | `tests/differential/conftest.py` |
| F-18 | 门面 11 符号（`graph.py:55-70`）；`persistence.__all__` 6；`observability.__all__` 8；contracts 50 / runtime 32（2026-12-17 实测） | 各 `__init__.py` |

### 2.2 上游 `langgraph 1.2.11` async API（代理勘察 · 15 点摘要）

| # | 事实 | 证据 |
|---|---|---|
| U-1 | `ainvoke:4013-4134`：astream 全耗尽收敛式（v1 values 改 `["updates","values"]` 收中断 :4094）· 参数面远宽于 freegraph（`print_mode`/`durability`/`control` 等 FR-012 不承接） | `pregel/main.py` |
| U-2 | `astream:3063-3080` 签名（`stream_mode` 缺省 None → 回退 values） | `pregel/main.py` |
| U-3 | `astream_events:3743-3780`：普通 def · v3 分支 `return self._apregel_stream_v3(...)`（awaitable）· v3 拒绝自有 kwargs :387-395 · `_apregel_stream_v3:3561-3612` 构造 `AsyncGraphRunStream(graph_aiter, mux)` | `pregel/main.py` |
| U-4 | `AsyncGraphRunStream:320-582`：caller-driven pump · `asyncio.Condition` take-a-number :437-453 · `__aexit__`=abort :529-535 · `output()`/`interrupted()`/`interrupts()` 先驱动到耗尽 :537-578 · `__aiter__` 委托 mux 事件日志 :580 · 单消费者在 StreamChannel（二次订阅 RuntimeError） | `stream/run_stream.py` |
| U-5 | `aget_state:1436-1478`（`await checkpointer.aget_tuple` :1472）/ `aget_state_history:1533-1588`（`alist` 异步生成器 :1580）/ `aupdate_state:2528-2541`（单行委托 abulk）/ `abulk_update_state:2056+`（完整 async 镜像 · `aget_tuple`/`aput`/`aput_writes`） | `pregel/main.py` |
| U-6 | `AsyncPregelLoop:1722-1988`：继承同步 `PregelLoop` 全部纯方法 · async 特有仅 `a*` 前缀新增（`amatch_cached_writes`/`aaccept_push`/`aschedule_error_handler`/`_checkpointer_put_after_previous`/`__aenter__`/`__aexit__`）· `put_writes` 唯一 override | `pregel/_loop.py` |
| U-7 | async 并发：`AsyncBackgroundExecutor:122-211`（Semaphore :135-140 · `gated`:214-217 = `async with semaphore: await coro` · `create_task(coro, context=copy_context())` · `__aexit__` cancel+wait+重抛 :186-211） | `pregel/_executor.py` |
| U-8 | `atick:360-572`：单任务快速路径 :392-445 · 多任务 `asyncio.wait(FIRST_COMPLETED)` :482 · `_panic_or_proceed:650-697` 按 **set 迭代序**取首未处理异常（不确定性来源）· 中断收集后合成 :683-690 | `pregel/_runner.py` |
| U-9 | `arun_with_retry:685-838`：缓存短路入口 :714 · `_start/_finish_timed_attempt` per-attempt :732-752 · `asyncio.sleep` :830 · `cancelling()` 判别 `_is_user_raised_cancelled:315-334` · ParentCommand claim/delivery :753-772 | `pregel/_retry.py` |
| U-10 | `_arun_with_timeout:422-517` + `_TimedAttemptScope:128-223`（monotonic `_last_progress` · touch ~idle/4 限速 :195-209 · 五路信号 guarded send/stream/call/stream_writer/callback :225-312 · heartbeat 绑定 :178-187） | `pregel/_retry.py` |
| U-11 | Checkpointer 十法签名（`aget:441` 唯一默认委托体 · `alist:468` 异步生成器桩 · `aput_writes:516` 含 `task_path=""` · `aprune:585` 含 `strategy="keep_latest"` · `aget_delta_channel_history:680` 独立实现）；基类零 `@abstractmethod` | `checkpoint/base/__init__.py` |
| U-12 | `InMemorySaver` async 面 = 直接同步委托（无 executor · docstring 与实现不符的怪癖）· 未覆写 `adelete_for_runs`/`acopy_thread`/`aprune`（命中基类 NotImplementedError） | `checkpoint/memory/__init__.py:234-620` |
| U-13 | `Store.abatch:745` 抽象 · 五便捷法全经 `abatch` 委托（`aget:1027` 链示例 :1047-1058 · `adelete:1239` = `PutOp(None)`） | `store/base/__init__.py` |
| U-14 | `AsyncBatchedBaseStore:59-286`（队列攒批 + 单后台任务 · 同步法 `@_check_loop` 拒绝循环内调用）· `_dedupe_ops:289-335`（读 op 相等去重 · PutOp 按 (namespace,key) 后写覆盖） | `store/base/batch.py` |
| U-15 | `InMemoryStore.abatch:221-234`（无锁 · 复用 `_prepare_ops` 助手 · `await embeddings.aembed_documents`）· `_aembed_search_queries:296-309`（`aembed_query` gather · 同步 embed 经 `run_in_executor` 包装）· `Runtime.merge` heartbeat 同一性判定 `runtime.py:251-253` · `_aroute:169-190`（恒双参 `path.ainvoke`）· `is_async_callable:528-536` · `aget_graph:873`/`aget_subgraphs:1115`/`aclear_cache:4155` 均非纯薄委托（X-04 不公开裁定不受影响） | 各上游模块 |

---

## 三、探针台账（行为断言运行时实测 · tasks 轮承载 · 缺席即 skip 纪律同差分）

> 宪法：「行为断言 MUST 有实测支撑（只读源码不足以支撑）」。以下为 spec/plan 中
> 「待钉死」项的实测清单——全部在 tasks 轮以**真跑上游 1.2.11 + freegraph 对拍**承载，
> 判词落差分 docstring；不静默、不凭推理写死。

| # | 探针 | 承载 | 关联 |
|---|---|---|---|
| PR-1 | `ainvoke` 终态/异常/`__interrupt__` 与 `invoke` 等价（含 v1 values 中断收集中游行为对照） | D-01 | P-01 / R-4 |
| PR-2 | `astream` 7 mode × v2 信封 × subgraphs 事件序列对拍（含 `messages` 零发射点两侧一致） | D-08 | P-02 / 登记项 7 |
| PR-3 | `astream_events(v3)` 投影事件对拍 + 单消费者 `RuntimeError` 文案 + `__aexit__`=abort 语义 | D-09 | P-03 / R-5 |
| PR-4 | `run_timeout` / `idle_timeout` / `refresh_on` 真跑计时（`NodeTimeoutError` 六字段 · `kind`/`elapsed` · writes 清除 · 时钟重置 · 先触发者生效） | D-04 / D-05 | P-11 / R-3 |
| PR-5 | `Send.timeout` 优先级双路径 + sync 目标安全网文案逐字 | D-06 | P-11 / FR-019 |
| PR-6 | 用户自抛 `CancelledError` ⇒ `NodeCancelledError`（`cancelling()` 判别两侧行为对位）+ 框架取消传播 | D-07 | P-12 / P-25 / R-3 |
| PR-7 | 首败取消兄弟 + 异常选择确定性（freegraph 确定性口径 vs 上游 FIRST_COMPLETED 差异实测留档） | D-03 | P-25 / R-2 |
| PR-8 | `abatch` 去重语义对拍（读 op 相等去重 · PutOp 后写覆盖 · 结果顺序还原） | D-13 | P-19 / R-8 |
| PR-9 | `Command.PARENT` async claim/delivery（claim 判据三形态 + 父 ns 改写）与跨层 resume map（`task_key` 回填 / `_pending_interrupts` 计数） | D-15 / D-16 | P-23 / P-24 / R-11 |
| PR-10 | `refresh_on="auto"` 四信号（writes / stream chunks / 子任务调度 / stream-writer）逐信号触发 idle 时钟刷新的实测（callback 信号缺席 = X-03 证据） | D-05 扩展 | P-26 / X-03 |

---

## 四、未知项收敛声明

plan Technical Context 无 NEEDS CLARIFICATION 项：

- 语言/版本/依赖/存储/测试/平台/类型：仓库既有事实（F-1…F-18 + pyproject）；
- 全部架构分叉已由 spec Q1–Q5 裁决 + 本台账 R-1…R-12 落地（无遗留开放选择）；
- 行为断言的实测支撑 = 探针台账 PR-1…PR-10（tasks 轮承载 · 不静默）；
- 上游未安装包（`langgraph-checkpoint-sqlite` / `langgraph.store.sqlite`）：类形态与
  方法面按 B15F1 / B31F1 既有取证 + 上游同构推断处已显式标注（R-7「语义注记」），
  实现轮若可获源码再核（不据推理写死判词）。