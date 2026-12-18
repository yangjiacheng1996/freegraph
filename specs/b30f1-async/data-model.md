# Data Model: B30F1 · async 全套（Phase 1）

**Date**: 2026-12-17 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

## 1. 新增公开实体（4 符号 + 1 字段）

### 1.1 `AsyncGraphRunStream`（L1 · `contracts/run_stream.py` · +1 符号）

`astream_events(input, config=None, *, version="v3", **kwargs: Any)` 的返回投影对象（await 取得）。

| 成员 | 形态 | 语义（上游对位 · AM-1 裁决 A = 镜像同步 `GraphRunStream`） |
|---|---|---|
| `values` | 属性 → 单消费者异步迭代器 | values 档事件投影（产出各 values 事件 `data` · 二次迭代 `RuntimeError`；对位同步 `GraphRunStream.values`） |
| `messages` | 属性 → 恒空异步迭代器 | **恒空**（对位同步 `GraphRunStream.messages`） |
| `subgraphs` | 属性 → 恒空异步迭代器 | **恒空**（owner = B8F2 后续增量 · X-06） |
| `extensions` | 属性（Mapping） | 恒空 dict（对位同步 :130-133） |
| `output()` | `async def` | 驱动到耗尽后返回最终值（幂等 · 上游 :537-555） |
| `interrupted()` / `interrupts()` | `async def` | 同上（幂等 · 上游 :557-578） |
| `__aiter__` | 异步迭代器 | 原始 v2 信封流 · **单消费者**（二次订阅 ⇒ `RuntimeError`） |
| `__aenter__` / `__aexit__` | async CM | 进入返回自身；退出 = `abort()`（上游 :526-535） |
| `abort()` | `async def` | 幂等中止（取消在途推进 · 关闭上游迭代器） |

内部结构：调用方驱动泵 + `asyncio.Condition` take-a-number（X-06 · 无后台任务/线程）。

### 1.2 `NodeCancelledError`（L1 · `contracts/errors.py` · +1 符号）

- 继承 `FreegraphError`（仓库异常家族基类）；上游对位 `errors.py:168`（上游为
  `Exception` 子类 · freegraph 归家族 = 既有纪律对位 `NodeTimeoutError` 先例）；
- 构造：`NodeCancelledError(node)`（上游 `NodeCancelledError(task.name)` 同款单参）；
- 语义：用户节点体自抛 `asyncio.CancelledError`（`task.cancelling() == 0`）的转换
  载体——进常规失败路径（重试判定 / error_handler / 快照）；框架取消（`cancelling()
  >= 1`）**不转换**、原样传播。

### 1.3 `AsyncSqliteSaver`（L4 · `persistence/aio.py` · +1 符号）

- **IC-1 裁决 A（协议接缝）**：`Checkpointer` 为 `@runtime_checkable` ⇒ 十法 async 的
  实现本家 = `SqliteSaver`（`persistence/sqlite.py` · `asyncio.to_thread(同步法)` 薄包装 ·
  `alist` = 物化后异步生成器 KR-9）——同步类 MUST 继续满足
  `isinstance(SqliteSaver(...), Checkpointer)` 与 `compile(checkpointer=SqliteSaver(...))`；
- `class AsyncSqliteSaver(SqliteSaver)`——独立同名子类（Q4=A）· 继承十法 async · 零逻辑
  复制；`from_conn_string(conn_string)` = async 上下文管理器（产出本类实例 · 上游
  `aio.py` 同形）；构造签名沿同步类。

### 1.4 `AsyncSqliteStore`（L4 · `persistence/aio.py` · +1 符号）

- **IC-1 裁决 A**：六法 async（`abatch` / `aget` / `asearch` / `aput` / `adelete` /
  `alist_namespaces`）的实现本家 = `SqliteStore`（`persistence/sqlite_store.py` ·
  `to_thread` 薄包装 · `abatch` = `to_thread(self.batch)`）——保住
  `isinstance(SqliteStore(...), Store)`；
- `class AsyncSqliteStore(SqliteStore)`——独立同名子类（Q4=A）· 继承六法 async ·
  `from_conn_string` async 上下文管理器对位；TTL sweeper 家族**不新增 async 变体**
  （同步面已有 · 不杜撰）。

### 1.5 `Runtime.heartbeat`（L1 · `contracts/runtime.py` · +1 字段）

| 字段 | 类型 | 缺省 | 语义 |
|---|---|---|---|
| `heartbeat` | `Callable[[], None]` | `_no_op_heartbeat`（模块私有 no-op） | 节点 `idle_timeout` 进度信号（`refresh_on="heartbeat"` 下唯一有效信号）；计时尝试外 no-op；**注入通道 = 私有 contextvar**（IC-2 裁决 A：`runtime/_execution_info.py` 加性 `_HEARTBEAT` / `bind_heartbeat` / `get_heartbeat` · 计时尝试期 `with bind_heartbeat(scope.touch)` · `_wrap_node_action` 构造 `Runtime` 时读 `get_heartbeat()`） |

`Runtime` 字段 5 → **6**（frozen / slots / kw_only 不变 · X-7 注记更新：
`server_info` / `control` 维持不交付 · `tests/facade/test_runtime_fields.py`
`_FORBIDDEN_FIELDS` 删 `heartbeat` 留 `server_info`/`control` · AST 扫描同步）。

## 2. 协议成员扩展（+23 · 纯抽象风格不变 · 签名逐字对位上游）

### 2.1 `Checkpointer` +恰十法（`contracts/protocols.py`）

| 方法 | 签名（冻结） | 上游锚点 |
|---|---|---|
| `aget` | `async def aget(config) -> Checkpoint \| None` | `:441` |
| `aget_tuple` | `async def aget_tuple(config) -> CheckpointTuple \| None` | `:453` |
| `alist` | `async def alist(config, *, filter=None, before=None, limit=None) -> AsyncIterator[CheckpointTuple]` | `:468` |
| `aput` | `async def aput(config, checkpoint, metadata, new_versions) -> RunConfig` | `:493` |
| `aput_writes` | `async def aput_writes(config, writes, task_id, task_path="") -> None` | `:516` |
| `adelete_thread` | `async def adelete_thread(thread_id) -> None` | `:536` |
| `adelete_for_runs` | `async def adelete_for_runs(run_ids) -> None` | `:547` |
| `acopy_thread` | `async def acopy_thread(source_thread_id, target_thread_id) -> None` | `:565` |
| `aprune` | `async def aprune(thread_ids, *, strategy="keep_latest") -> None` | `:585` |
| `aget_delta_channel_history` | `async def aget_delta_channel_history(*, config, channels) -> Mapping[str, DeltaChannelHistory]` | `:680` |

**不杜撰守卫**：`config_specs` / `get_next_version` / `with_allowlist` MUST NOT 出现
async 对应物（契约红测试断言 `not hasattr(Checkpointer, "aconfig_specs")` 等）。

**IC-1 裁决 A（runtime_checkable 协议接缝）**：`Checkpointer` / `Store` 为
`@runtime_checkable` ⇒ 同步类 `SqliteSaver` **亦承载**十法 async、`SqliteStore` **亦承载**
六法 async（`to_thread` 委托）——保证 `isinstance(SqliteSaver(...), Checkpointer)`（编译期
校验 `_stategraph.py:162`）与 `compile(checkpointer=SqliteSaver(...))` 零破坏；`MemorySaver`
（FR-015）/ `InMemoryStore`（FR-024）同批直接实现；`AsyncSqliteSaver` / `AsyncSqliteStore`
继承同步类（独立同名子类 · 见 §1.3/§1.4）。

### 2.2 `Store` +六法（`contracts/protocols.py`）

`abatch(ops) -> list[Result]`（抽象）+ `aget` / `asearch` / `aput` / `adelete` /
`alist_namespaces`（签名逐字对位上游 `:745,1027,1060,1145,1239,1253` · ops 族
`Op` / `Result` 沿用 B31F1 冻结面零改动）。

### 2.3 `CompiledGraph` +七 async 法（`contracts/protocols.py`）

`ainvoke` / `astream` / `astream_events` / `aget_state` / `aget_state_history` /
`aupdate_state` / `abulk_update_state`——签名与 L3 实现一致（contracts/
async-api-contract.md §1 冻结表）；既有八同步法零改动。

## 3. 内部实体（L2 私有 · 不进 `__all__`）

| 实体 | 模块 | 说明 |
|---|---|---|
| `_aworker(task_id, fn)` | `runtime/_async_concurrency.py` | 任务包装：任务级 with-绑定（ns / ExecutionInfo / scratchpad / NodeError）→ 单次调用 + `inspect.isawaitable` 检查 → `_TaskOutcome`（**复用同步载体** :70-94） |
| `arun_tasks_concurrently` | 同上 | Semaphore cap（沿 `_resolve_cap`）· 首败取消 → 等待全部 → TaskId 序 outcomes（**复用** `_first_error` / `attach_failure_notes` / `_collect_interrupts`） |
| `arun_with_retry` | `runtime/_async_retry.py` | 同步引擎 async 孪生（on_attempt / 直通 / 退避 / jitter / `_asleep`/`_uniform` seam） |
| `_TimedAttemptScope`（对位） | 同上 | 进度账本：`_last_progress` monotonic + `touch()`（~idle/4 限速）+ 四信号 guarded 包装 + heartbeat 绑定 |
| `_arun_with_timeout` | 同上 | run/idle 双 watchdog + `asyncio.wait(FIRST_COMPLETED)` + 超时清理序列 |
| `_is_user_raised_cancelled` | 同上 | `asyncio.current_task().cancelling() == 0`（上游 :315-334 逐字） |
| `arun_graph` / `arun_round` / `astream_tick` | `runtime/_async_loop.py` | 同步母版 copy-adapt（阶段②/②′/③/③″/⑥ 镜像 · defer 门/递归上限/中断/fan-out 全镜像 · X-07） |
| `_acall_route_function` | `runtime/_routing.py`（additive） | 条件边 async 求值（`.ainvoke` 优先 → 直调 → awaitable 检查） |
| `abulk_update_state` | `runtime/_time_travel.py`（additive） | 同步镜像 async 版（saver 调用全走 a* 法） |
| `_make_async_subgraph_runner` | `_stategraph.py`（L3 additive） | W4 镜像（十项职责 · `run`+`arun` 双入口挂载） |

## 4. 状态迁移

### 4.1 async attempt 生命周期（每重试尝试）

```
[提交] create_task(_aworker)（上下文自动复制 · 任务内 with-绑定）
  → [缓存检查] 命中 ⇒ 重放 writes · 零执行（B29F1 语义对位）
  → [timeout 解析] 生效 timeout = Send.timeout > 节点策略（None ⇒ 无计时路径）
  → [执行] 无 timeout：直接调用（+awaitable 检查）
           有 timeout：_arun_with_timeout（scope 建立 · 时钟起点 = 本 attempt 起点）
  → [成功] writes 提交 · on_attempt 已先行推进 · scope 关闭
  → [GraphInterrupt / ParentCommand] 直通（不重试 · 不计时错误）
  → [超时] scope.close() → writes.clear() → 任务 cancel + 排空
           → raise NodeTimeoutError(...) from TimeoutError → 进重试判定
  → [用户自抛 CancelledError（cancelling()==0）] → NodeCancelledError → 进重试判定
  → [框架取消（cancelling()>=1 · 兄弟失败触发）] → CancelledError 原样传播（任务标记取消）
  → [真异常] should_retry_on 判定 → 可重试：attempts+=1 · 退避 sleep（asyncio）→ 下一
             attempt（时钟重置）；不可重试/耗尽：透传 → 轮级 ⑥
```

### 4.2 轮级失败收敛（Q5=A 确定性）

```
任务集合执行中 → 首个真实失败（非 routable 中断 · 非框架取消标记）
  → cancel 全部未完成（未启动）任务
  → await 全部任务收尾（运行中任务等待完成 · 与同步 :259-266 对位）
  → 按 TaskId 序收集 outcomes（_TaskOutcome 复用）
  → 轮级 ⑥：_first_error(by_id)（同一函数）选首异常
           + attach_failure_notes（其余失败附注）+ _collect_interrupts
  → 唯一抛出点（superstep.py:2279-2321 结构的 async 孪生）
```

### 4.3 流生命周期（`astream` / `AsyncGraphRunStream`）

```
astream = 异步生成器（调用方驱动 · 惰性）
  StreamSession with-块进入（contextvars 绑定 · 静态断点拒绝 / Command 校验沿同步）
  → 每轮：astream_tick（arun_round 孪生）→ mode 分派（7 档 · messages 零发射）
  → v2 信封 / subgraphs (ns, 信封) 元组 / 子层事件先于父层排空
  → 消费方 break / 异常 / cancel ⇒ 生成器关闭（with-块逆序展开 · token 恢复）
AsyncGraphRunStream：消费触发泵推进（Condition take-a-number）· 耗尽置 _exhausted ·
  abort() 幂等中止 · __aexit__ = abort
```

## 5. 冻结面（F-1…F-14 · 零改动 · 恒绿守卫覆盖）

| # | 冻结面 | 位置 |
|---|---|---|
| F-1 | 同步 8 方法签名与行为（`invoke` / `stream` / `stream_events` / `get_graph` / `get_state` / `get_state_history` / `update_state` / `bulk_update_state`） | `_stategraph.py:1433-2008` |
| F-2 | 冻结数据类字段：`Span` 11 · `TraceSink` 3 · `TraceRecord` 14 · `TraceQuery` 5 · `RunConfig` 9 · `PregelTask` 7 · `StateSnapshot` 8 · `StateUpdate` 3 | contracts |
| F-3 | `Graph` / `Node` / `Edge` / `Command` / `Send`（含 `timeout`）/ `TimeoutPolicy` / `RetryPolicy` / `CachePolicy` / `TracePolicy` / `NodeError` 字段 | contracts/types.py |
| F-4 | `runtime.__all__ == 32` · 门面 11 · `observability.__all__ == 8` | 各 `__init__.py` |
| F-5 | B12F1 确定性口径（`_first_error` TaskId 序 · `attach_failure_notes` 文案 · 取消排队语义） | `_concurrency.py` / superstep.py |
| F-6 | B28F1 defer 门（静默门 / Send 直触发 / `finished` 位） | superstep.py / defer_channels.py |
| F-7 | B29F1 拒绝面：sync+timeout compile `ValueError` 文案 · `Send.timeout` sync 安全网文案（逐字） | `_stategraph.py:2368-2393` · `_retry.py:56-68` |
| F-8 | checkpointer 载荷形状（checkpoint / writes / delta 快照编码） | persistence |
| F-9 | v2 信封形状（values 六键 / 其余五键 + `run_id` / `thread_id`） | `_stategraph.py:1131-1160` |
| F-10 | fan-out 描述符（5 必需键 + 可选 `producer_node` · 导出公式） | `_fanout.py` |
| F-11 | 异常类型与消息（`GraphInterrupt` / `GraphRecursionError` / `NodeTimeoutError` 模板等） | contracts/errors.py |
| F-12 | `NodeFunc` 协议与节点注入面（`runtime` / `stream_writer` / `error` 签名检测） | protocols.py:44-102 |
| F-13 | `harness/demo/target.py`（只读基准 · diff == 0） | harness |
| F-14 | 既有测试断言（只增不改 · 拆分而不删） | tests/ |

**additive 修订面**（契约修订 + 一次追认 · 非冻结破坏）：`Checkpointer` / `Store` /
`CompiledGraph` 协议成员（+23）· `Runtime` +`heartbeat` · contracts `__all__`
50→52 · persistence `__all__` 6→8。

## 6. 校验规则（实现轮门禁映射）

| 规则 | 判定 | 门禁 |
|---|---|---|
| 零第三方依赖（`src/` import 扫描：`asyncio` / `inspect` / `contextvars` / `time` / `random` / `sqlite3` / `threading` 等标准库白名单内） | `dependencies == []` · 禁 `aiosqlite` / `anyio` / `langchain*` / `langgraph*` | G3 / G21 / G23 |
| 层纪律：新文件 `runtime/_async_*.py` → L2（目录条目自动命中）· `persistence/aio.py` → L4 · 层注册表零新条目 | G25 | G25 / G2 |
| 契约层零内部/第三方 import（`AsyncGraphRunStream` / `NodeCancelledError` / 协议扩展全在 contracts 内闭合） | AST | G2 |
| 署名头（新文件 G30） | 扫描 | G5 / G20 / G30 |
| 库内零 `asyncio.run` / 零 `new_event_loop` / 零 `Thread(`（`to_thread` 卸载为具名例外 · 扫描白名单登记） | AST/regex 扫描（WP-0 守卫） | 自建断言 |
| 三法不杜撰 async（`aconfig_specs` / `aget_next_version` / `awith_allowlist` 不存在） | 契约红测试 | WP-0 |
| **IC-1 接缝守卫**：`isinstance(SqliteSaver(...), Checkpointer)` True · `isinstance(SqliteStore(...), Store)` True · `compile(checkpointer=SqliteSaver(...))` 不抛 TypeError | 红测试 + 冻结守卫 | WP-0 / US3 |
| 心跳注入通道（IC-2）：`_HEARTBEAT` contextvar 仅计时尝试内非 no-op · `bind_heartbeat` with 退出恢复 token · `_wrap_node_action` 读取 | 单测 + 取消清理用例 | US2 |
| 同步公开面快照（F-1…F-4） | 冻结守卫恒绿 | WP-0 |