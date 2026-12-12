# Data Model: B29F1 · 节点策略

**Phase 1 产物** · 接线方式 = 三层平铺字段 + `_inner` 重试循环 + ③″ handler 批 +
缺省进程内缓存（research R-1…R-7）⇒ **零新增通道 · 零 checkpoint 载荷变更 · 零新增
持久化实体**。本文件登记：新增/变更的内存实体、任务状态迁移、判定式形式化、冻结面清单。

---

## §1 实体变更清单

### 1.1 L1 契约层（`src/freegraph/contracts/` · **加性登记 31 → 38**）

| 符号 | 落点 | 形态 | 语义锚点（上游 1.2.11） |
|---|---|---|---|
| `RetryPolicy` | `types.py` | **NamedTuple** · 六字段缺省逐字：`initial_interval=0.5` / `backoff_factor=2.0` / `max_interval=128.0` / `max_attempts=3` / `jitter=True` / `retry_on=default_retry_on` | `types.py:418-437`（含「本身是 Sequence」怪癖 ⇒ 归一逻辑照抄 `_read.py:190-193`） |
| `default_retry_on` | `types.py` | 函数 · `(exc) -> bool` | `_internal/_retry.py:1-28`（排除清单 12 类 + `ConnectionError` + HTTP 5xx · X-01 鸭子降级） |
| `CachePolicy` | `types.py` | frozen dataclass（kw_only slots · `Generic[KeyFuncT]` 对位）· `key_func=default_cache_key` / `ttl=None` | `types.py:521-530` |
| `TracePolicy` | `types.py` | frozen dataclass · `process_inputs=None` / `process_outputs=None` | `types.py:533-560`（docstring 三点逐字：只变换自身 run 记录 / 非脱敏 / 原始值非 kwargs） |
| `omit_payload` | `types.py` | 函数 · `(_value) -> dict[str, Any]`（返回 `{}`） | `types.py:561-569` |
| `NodeError` | `types.py` | frozen dataclass · `node: str` / `error: BaseException` | `errors.py:148-166`（**落 types.py**：freegraph 版图 types=载体 / errors=异常族 · NodeError 非异常） |
| `NodeTimeoutError` | `errors.py` | `FreegraphError` 子类（**不**双继承 `ValueError` · **不**继承内置 `TimeoutError`）· 字段 `node`/`timeout`/`run_timeout`/`idle_timeout`/`elapsed`/`kind` + idle/run 双消息模板 | `errors.py:190-230`（本 feature 交付载体**不抛** · 强制 = B30F1） |
| `default_cache_key` + `_freeze` | `_cache_key.py`（**新私有模块 · 不进 `__all__`**） | 函数 · pickle protocol 5 + `_freeze` 深度 10 / Mapping 排序键 / Sequence 化元组 / `tobytes` 面 | `_internal/_cache.py:7-31` 逐字 |

* 登记链：`contracts/__init__.py` `__all__` +7（「B29F1 增量」bucket）+ docstring
  注记 + `:5` 陈旧计数订正（30⇒38）· manifest `public-api.md` + parser bucket +
  12 处 pinned-31 backstop（research R-8 清单）。
* **门面 = 10 不变**（B7F3/B8F2/B16F1 先例链：载体 contracts-only）。

### 1.2 L3 `_NodeRecord`（`_stategraph.py:131-139` · **加性扩展**）

| 字段 | 类型 | 缺省 | 语义 |
|---|---|---|---|
| `input_schema` | `Any \| None` | `None` | 每节点输入收窄声明（R-6 · 通用判据消费） |
| `retry_policy` | `RetryPolicy \| Sequence[RetryPolicy] \| None` | `None` | 单策略或策略序列（原样存储 · 归一在搬运层） |
| `cache_policy` | `CachePolicy \| None` | `None` | 节点缓存策略 |
| `error_handler` | `Callable \| None` | `None` | handler callable（注册时即建隐藏记录） |
| `error_handler_node` | `str \| None` | `None` | 解析后的 handler 节点名（`__error_handler__{name}`） |
| `timeout` | `TimeoutPolicy \| None` | `None` | **调用时已 coerce**（add_node 即校验 · R-5） |
| `trace_policy` | `TracePolicy \| None` | `None` | span 记录变换 |
| `is_error_handler` | `bool` | `False` | 隐藏 handler 记录标志 |

* 扩展方式 = 带缺省尾字段（frozen dataclass · `context_schema` 先例 `:173-176`）⇒
  既有构造调用方零变化；
* `StateGraph` 实例属性加性：`_node_defaults`（`set_node_defaults` 存储 · compile 应用）。

### 1.3 L2 `NodeSpec`（`superstep.py:182-233` · **加性扩展**）

| 字段 | 类型 | 缺省 | 语义 |
|---|---|---|---|
| `retry_policy` | `tuple[RetryPolicy, ...] \| None` | `None` | **归一后**策略序列（搬运层归一 · 上游 `PregelNode` 同款） |
| `cache_policy` | `CachePolicy \| None` | `None` | 生效缓存策略（含 defaults 应用后） |
| `timeout` | `TimeoutPolicy \| None` | `None` | 结构性在位（本版 compile 拒绝非 None · B30F1 消费） |
| `trace_policy` | `TracePolicy \| None` | `None` | 生效 trace 策略 |
| `is_error_handler` | `bool` | `False` | handler 节点标志（路由排除判据） |
| `error_handler_node` | `str \| None` | `None` | handler 映射（`_run_round` ③″ 查表） |

* 位置签名 `(subscribes, run)` 逐字不变（`defer` 先例 `:221-226` 同款读法）；
  frozen ⇒ 构造后不可改写。
* **`subscribes` 语义扩展（零新字段）**：由「恒全键」变为「`input_schema` 键集 或
  全键」（R-6 · L2 收窄管道 `:906-922` 原样启用）。

### 1.4 L2 新私有模块（不进 `runtime.__all__` · `_concurrency.py` 先例）

* **`runtime/_retry.py`**：`run_with_retry(fn, policies, *, name, on_attempt)` 引擎 ·
  `should_retry_on(policy, exc)` · 模块级 seam `_sleep` / `_uniform`（生产 =
  `time.sleep` / `random.uniform`）· 安全网文案 helper（`sync_timeout_unsupported`
  对位 · `_internal/_timeout.py:21-27` 逐字）。
* **`runtime/_node_cache.py`**：`_InProcessNodeCache`（`threading.RLock` ·
  `get` 惰性过期即删 · `set(pairs: (ns,key) → (writes, ttl))` · `clear(namespaces)` ·
  值 = `_TaskOutcome.writes` 形状引用存储）· blake2b-128 摘要（`digest_size=16` ⇒
  32 位 hex）· 命名空间 `("__freegraph_cache_writes__", 节点名)`。

### 1.5 `CompiledGraph`（`_stategraph.py:718-759` · **持面 12 → 13**）

* 新私有键 `_node_cache`（构造时建缺省后端 · **每编译图实例** = 生命周期边界）；
* 与 `self.cache`（`compile(cache=)` 注入槽 · 现无消费方）**零交叉** —— B7F2 接管
  生效面（X-02 · 拆分而不删）；
* 守卫：`test_conditional_edge_contract.py:435` 12→13 增量注记（F-10 · N-12 ·
  **测试级快照加性更新** · 发起者 2026-12-12 拍板选项 A · 非 E-6 破冻结面）。

### 1.6 `_run_round` 平行数组（`superstep.py:1554-1606` · 局部）

* `task_timeouts: list[TimeoutPolicy | None]`（per-task 生效超时 · `trace_meta` /
  `fanout_descriptors` 平行数组先例 · **五元组 records 不扩**）；
* 相位 ③″ 产物：handler 任务追加进 `records` / `by_id` / 快照（task_id 顺延 ·
  task_key = handler 节点名）+ `handled: set[TaskId]`（上游 `_handled_exception_ids`
  对位）。

### 1.7 明确**不新增**的实体（负向清单）

| 不新增项 | 理由 |
|---|---|
| 新通道 / 新触发源 | 策略全部骑既有 NodeSpec/平行数组（裁定 3 零破） |
| checkpoint 载荷字段 | 缓存不落盘（F-12）· 调度账本零变更 |
| `runtime.__all__` 新符号 | 新模块全私有（32 不变 · B28F1 F-6 守卫零破） |
| 门面新导出 | 载体 contracts-only（10 不变 · 先例链） |
| 聚合策略对象 | 平铺字段 = 既有风格（R-1 · XII ③） |
| 第二套收窄载体 | `subscribes` 复用（R-6） |
| 第二套缓存值类型 | `_TaskOutcome.writes` 形状复用（R-4） |

---

## §2 任务状态迁移（策略注入后 · `_run_round` 视角）

```text
plan（相位 ②/②′：subscribes 收窄读 + versions 消费 + task_timeouts 收集）
  └→ exec（相位 ③ · _inner · 每任务）:
       ① 安全网检查：生效 timeout 非 None ⇒ raise ValueError（文案逐字 · 先于一切）
       ② 缓存检查（cache_policy 生效 ∧ 后端在位）：
            命中 ⇒ outcome.writes = 缓存条目（节点体零执行 · 零重试）→ 跳 ⑤
            未命中 ⇒ 继续
       ③ 重试循环（run_with_retry 包裹 fn）：
            attempt n：on_attempt(n) 重绑 ExecutionInfo（node_attempt=n ·
                       node_first_attempt_time 恒定）→ 调 fn
            GraphInterrupt ⇒ 直通（outcome.interrupts · 零重试）
            异常：should_retry_on 判否 / 无策略 / 无命中 ⇒ 透传（outcome.error）
                  判是 ∧ attempts < max_attempts ⇒ 退避 sleep（seam）→ 下一 attempt
                  attempts >= max_attempts ⇒ 透传（outcome.error · 原异常不包装）
       ④ 成功 ⇒ outcome.writes = 归一结果 · 写缓存后端（仅成功 · ttl 随策略）
       ⑤ trace payload 变换（trace_policy processors ⇒ input_state/output_state 值）
  └→ handler 批（相位 ③″ · 新增 · 快照之前）:
       对 outcome.error 非 None ∧ 非中断 ∧ error_handler_node 非 None：
            构造 handler 任务（input = 失败任务 node_input · NodeError contextvar 绑定）
            第二批 run_tasks_concurrently（handler 自身经重试引擎 · 自身 retry_policy）
            handler 成功 ⇒ handled += {失败 task_id}（自 _first_error 排除 ·
                          PregelTask.error 仍记录原异常 · handler writes/gotos 入提交路径）
            handler 失败 ⇒ 轮错误 = handler 异常（原异常不再参与 _first_error）
  └→ 快照（PregelTask · 含 handler 任务）→ ③′ verdict/routes/commit（error is None 门）
  └→ ④ collect → ⑤ merge（回滚不变）→ ⑥ finalize（handled 异常不重抛）
```

* **轮次原子性零破**：③/③″ 均位于任何调度器/通道变更之前（契约 §5.4 · F-1）；
* **中断旁路结构性**：`GraphInterrupt` 在 `_worker` 先捕获（error 恒 None）⇒ 不进
  ③″（E-a）；
* **handler 不自路由**：handler 节点 `error_handler_node` 恒 None ⇒ ③″ 查表排除。

---

## §3 判定式（实现唯一口径 · 禁止第二套谓词）

```text
# 重试（上游 _retry.py:644-682 同构）
Retryable(policy, exc) ≡ should_retry_on(policy.retry_on, exc)
  should_retry_on: Sequence ⇒ isinstance(exc, tuple(...)) · type ⇒ isinstance(exc, T) ·
                   callable ⇒ f(exc) · 其余 ⇒ TypeError（文案逐字）
EffectivePolicies(task) ≡ spec.nodes[task.target].retry_policy（缺省应用后 · tuple）
Backoff(n)             ≡ min(max_interval, initial_interval × backoff_factor^(n-1))
SleepTime(n)           ≡ Backoff(n) + uniform(0, 1)   （jitter=True 时 · 怪癖照抄）
GiveUp(attempts)       ≡ attempts >= max_attempts      （attempts 只计失败）

# 缓存（上游 _algo.py:668-685 + _loop.py:1549-1561,1613-1626 同构）
CacheKey(task, input)  ≡ (("__freegraph_cache_writes__", 节点名),
                          blake2b-128_hex(key_func(input) 字节))
Hit(task)              ≡ cache_policy 生效 ∧ 后端在位 ∧ CacheKey 命中 ∧ 未过期
Store(task, writes)    ≡ 任务成功 ∧ cache_policy 生效 ⇒ backend.set(key, writes, ttl)

# 超时（候选 ④ 裁决 A · 上游 _internal/_timeout.py + _retry.py:580-583 同构）
EffectiveTimeout(task) ≡ task.timeout if task.timeout is not None else node.timeout
SafetyNet(task)        ≡ EffectiveTimeout(task) is not None ⇒ ValueError（文案逐字 ·
                        先于重试循环）
RejectAtCompile()      ≡ 任一 node.timeout is not None ⇒ ValueError（文案逐字 ·
                        _validate_timeouts · validate()/compile() 双入口）

# handler 路由（上游 _runner.py:171-174 + fault-tolerance.md:17 同构）
RouteToHandler(task)   ≡ outcome.error 非 None ∧ ¬interrupted ∧
                        spec.nodes[task.target].error_handler_node is not None
HandlerInput(task)     ≡ task.node_input（上游 failed_task.input 同款）
NodeError(task, exc)   ≡ NodeError(node=task.target, error=exc)

# set_node_defaults 适用矩阵（上游 state.py:1288-1343 同构 · compile 时）
ApplyDefault(node, default):
  retry_policy / timeout ⇒ 全部节点（含 handler）· per-node 恒优先
  cache_policy / error_handler ⇒ 仅 ¬is_error_handler 节点 · per-node 恒优先
```

---

## §4 冻结面清单（F-1…F-12 · 负向守卫先行 · TDD 恒绿）

| # | 冻结面 | 内容 | 本 feature 处置 |
|---|---|---|---|
| F-1 | B7F1 循环契约 | 轮次原子性 §5.4 · 相位 ③′/⑤ `error is None` 门 · §5.5 收官 | 零改动（③″ 插入 ③ 与快照之间 · 提交门原样） |
| F-2 | B5F1 通道契约 | 通道四操作 · `finish()` 收官 | 零改动 |
| F-3 | B9F1 Command 契约 | update/goto/Send 归一 | 零改动（handler 复用） |
| F-4 | B11F1 Send 载体 + fan-out 描述符 | 五键 + `timeout` 键恒在 | 零改动（`task_timeouts` 平行数组 · 描述符原样） |
| F-5 | B18F1 span 契约 | payload 键集（**14 键实测**：span_id/task_id/run_id/thread_id/checkpoint_id/node/superstep/triggers/concurrency_group/barrier_groups/input_state/output_state/error/fanout · 「11 字段」系 Span 数据类口径 · 非 payload） | 零改动（trace_policy 只换值 · 键集不变 · 无 policy ⇒ 字节级一致） |
| F-6 | `TimeoutPolicy` 载体 | 三字段 + coerce（B1F1 冻结） | 零改写（直接消费） |
| F-7 | `runtime.__all__` == 32 | B28F1 F-6 守卫 | 零变化（新模块全私有） |
| F-8 | 门面 == 10 | G15/G16 | 零变化（载体 contracts-only） |
| F-9 | `NodeSpec` 位置签名 | `(subscribes, run)` 逐字 | 零变化（加性尾字段 · defer 先例读法） |
| F-10 | `CompiledGraph` 持面 | 12 键（`test_conditional_edge_contract.py:435`） | **12→13**（`_node_cache` · **既有测试守卫加性更新** · 发起者 2026-12-12 拍板选项 A = 测试级快照 · B28F1 RED-7 先例 · 拆分而不删 · 判据只可更严 · **非 E-6 破冻结面** · 无需追认 · 增量注记 N-12） |
| F-11 | B28F1 defer 门 | `_defer_gate_due` / 静默门 / Send 直触发 | 零改动（defer 节点 × 策略交叉仅探针） |
| F-12 | checkpointer 协议 / 载荷 | put/put_writes 形状 · 双后端 serde | 零改动（缓存不落盘） |

---

## §5 状态视图 / 可观察面增量

* `PregelTask`（快照）：**含 handler 任务**（独立 task_id / name / result · 失败任务
  的 `error` 保留原异常 · handled 不改快照可见性）；
* stream updates / values：handler 任务的写入照常入流（复用既有路径 · 零新事件类型）；
* `execution_info`：`node_attempt` 逐尝试推进（1-indexed）· `node_first_attempt_time`
  填实（float · 恒定）——**无 retry_policy 亦填**（上游 `run_with_retry` 无条件设置 ·
  L-3 销账 N-8/N-11）；
* `get_graph` / mermaid：隐藏 handler 节点导出面 = **KR-6 探针待钉**（Q-9 初查上游
  不过滤）；
* 缓存命中可见性：`stream` 的 updates 事件照常（命中重放 writes ⇒ 与执行成功同形 ·
  上游 `cached=True` 标记为上游内部面 · freegraph 不新增事件键 —— 登记）。
