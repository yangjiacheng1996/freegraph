# Research: B29F1 · 节点策略（retry / cache / error_handler / timeout / trace / input_schema）

**日期**: 2026-12-12 · **上游版本**: `langgraph` 1.2.11（`.venv` 实装 · 本轮三度复核）

本文件是 `/speckit.plan` Phase 0 产物：把 spec 移交 plan 的全部实现决策点裁决为
**可执行决定**（Decision / Rationale / Alternatives）。上游行为断言全部带
**版本 + 路径:行号** 锚点（原则 XI · clarify 轮已实测支撑 · 本轮为接线面勘察：
执行路径 / 构建器 / 契约层 / 测试 harness 三张勘察图 + 定向复核探针）。

---

## R-1（核心）· 策略载体的形态与落点 = **三层平铺字段**（不造聚合对象）

**Decision**: 六关键字的策略按既有分层平铺落点，**不新设聚合载体**：

* **L3 `_NodeRecord`**（`_stategraph.py:131-139` · frozen dataclass）加性扩字段
  （带缺省 · `context_schema` 先例 `:173-176`）：`input_schema` / `retry_policy` /
  `cache_policy` / `error_handler`（callable）/ `error_handler_node`（str | None ·
  隐藏节点解析名）/ `timeout`（**调用时已 coerce** · R-5）/ `trace_policy` /
  `is_error_handler`（bool · 隐藏 handler 记录用）；
* **L2 `NodeSpec`**（`superstep.py:182-233` · frozen）加性扩字段（带缺省 · 位置签名
  `(subscribes, run)` 逐字不变 · **`defer` 字段先例 `:221-226`** · B9F1/B12F1 先例链）：
  `retry_policy`（**归一为 tuple** · 上游 `PregelNode` 同款归一 `_read.py:190-193`）/
  `cache_policy` / `timeout` / `trace_policy` / `is_error_handler` / `error_handler_node`；
* **搬运点唯一**：`_build_spec` 的 `NodeSpec(...)` 构造点（`_stategraph.py:1594-1602` ·
  src/ 内唯一构造点 · 勘察证实）；
* **执行层消费点**：`_bind._inner`（`superstep.py:1621-1690` · 重试 / 缓存检查 /
  timeout 安全网 / node_attempt 重绑 / trace payload 变换）+ 新增**相位 ③″**
  （handler 任务批 · R-3）。
* **`input_schema` 收窄不新增字段**：直接改 `NodeSpec.subscribes`（L2 收窄管道
  **已存在**：`_node_input` `superstep.py:906-922` = `subscribes ∩ 有值通道` 稀疏读）+
  mapper 编译期折入 `run`（`_wrap_node_action` 扩展 · R-6）。

**Rationale**:

1. **`defer` 先例链**（B28F1 · `superstep.py:221-226` 注记在案）：frozen dataclass 加
   带缺省字段 ⇒ 既有构造调用方零变化；B29F1 沿用同一读法。
2. **执行层无任务对象类**：freegraph 的任务 = `_run_round` 内 5-元组
   `(task_id, task_key, target, node, node_input)`（`superstep.py:1554-1606`）+ 平行数组
   （`trace_meta` / `fanout_descriptors` 先例）⇒ 策略必须骑 `NodeSpec`（per-node）或
   平行数组（per-task · 仅 `task_timeouts` 一例 · R-5）。
3. **原则 XII ③**：不造第二份载体——`subscribes` 已是收窄判据的唯一载体（不另设
   `input_channels` 字段）；`_TaskOutcome` 已是结果载体（缓存条目 = 其 `writes` 形状 ·
   R-4 · 不另设缓存值类型）。
4. 聚合对象（`NodePolicies` dataclass）被否：多一层间接、无语义收益、破坏
   `NodeSpec` 平铺字段风格（`defer` / B28F1 先例均为平铺）。

**Alternatives considered**: ① 聚合载体（否 · 见上）；② 策略进 `SchedulerState`
（否 · checkpoint 污染 · 调度账本冻结面）；③ 策略进 `GraphSpec`（否 · 编译期纯数据结构
· 缓存等运行期对象不得入内 · R-4 改走 `run_graph` 参数贯穿）。

---

## R-2 · 重试引擎接线 = **`_inner` 内循环**（相位 ③ 窗口 · 新私有模块 `runtime/_retry.py`）

**Decision**:

* 新私有模块 `runtime/_retry.py`（下划线 · **不进 `runtime.__all__`** · `_concurrency.py`
  先例 · G30 署名头）承载：`run_with_retry(fn, policies, *, name, on_attempt)` 引擎 +
  `should_retry_on(policy, exc)`（上游 `_should_retry_on` `_retry.py:841-856` 同构：
  `Sequence` ⇒ isinstance 元组 / `Exception` 子类 ⇒ isinstance / callable ⇒ 调用 /
  其余 ⇒ `TypeError` 文案逐字）；
* **接线点 = `_bind._inner`**（`superstep.py:1621-1690`）：重试循环包裹 `fn_plain()` /
  `fn_raw()` 调用（span 生命周期在外层不变 ⇒ span 覆盖整个重试序列 · 上游同款：
  `node_first_attempt_time` 恒定 ⇒ 单 run 多 attempt）；
* **语义逐条对位上游 `run_with_retry`**（`_retry.py:573-682`）：`attempts` 只计失败 ·
  先 `+=1` 再判 `attempts >= max_attempts`（`:658-662` · 总尝试含首次 == `max_attempts`）·
  退避 = `min(max_interval, initial_interval × backoff_factor^(attempts-1))`（`:663-668`）·
  **jitter 怪癖照抄** = `interval + uniform(0, 1)`（加性 · `:671-673` · MUST NOT 修正）·
  多策略按序**首中即停**（`:648-656`）· 无策略 / 无命中 ⇒ 立即透传**不包装**
  （`:644-645,654-655`）· **`GraphInterrupt` 直通**（re-raise 不进重试判定 · 上游
  `GraphBubbleUp` 同款 `:632-633` · 文档 `:422-426` 逐字）；
* **「清除失败尝试 writes」= 自然满足**（登记）：freegraph 任务结果是纯函数返回值 ·
  ③′/⑤ 提交以 `error is None` 为门（`superstep.py:1758,1778,1804` · 契约 §5.4 整轮
  原子）⇒ 重试间无任何落地状态可清 · 与上游 `task.writes.clear()`（`:617` 循环体）
  **可观察等价**；
* **sleep / rng seam**（全仓首个注入面 · 候选 ③ 裁决 A）：模块级名字 `_sleep` /
  `_uniform`（调用时解析 · `monkeypatch.setattr` 可注入 · 生产 = `time.sleep` /
  `random.uniform` **零变化**）；单测走 seam（不全局 patch）· 差分双侧走进程级
  patch `time.sleep` / `random.uniform`（R-10）；
* **node_attempt 可观测性**（L-3 销账 · 候选 ③ 裁决纳入）：`_inner` 的 ExecutionInfo
  绑定（`superstep.py:1640-1651` · `node_attempt=1` 硬编码 `:1646`）改为经 `on_attempt`
  钩子**逐尝试重绑**（`dataclasses.replace` · `bind_execution_info` token 纪律同
  `_execution_info.py:46-53`）：`node_attempt = attempts+1`（1-indexed · 上游
  `_retry.py:594-612` 同款）+ `node_first_attempt_time = 循环起始 time.time()`（恒定 ·
  文档 `:141-142`）；**无 retry_policy 亦填**（上游 `run_with_retry` 无条件设置）。

**Rationale**: 相位 ③ 是**唯一**不违反轮次原子性的窗口（相位 ② 已消费
`versions_seen`（`:1529` · DR-1）· ③′/⑤ 以 error 为门）；`_worker` 的 catch 序
（`GraphInterrupt` 先于 `Exception` · `_concurrency.py:129-137`）是契约承重面 ·
重试循环在 `_inner` 内直通中断 ⇒ catch 序零改动。

**Alternatives considered**: ① 包在 `NodeSpec.run` 层（否 · run 是纯 callable · 策略
是运行期解析 · 且破坏 `_execute_node_pure` 单点不变量）；② 包在 `_worker` 层（否 ·
`_concurrency.py` 是 B12F1 承重面 · worker 无策略上下文）；③ `_execute_node_pure`
内嵌（否 · 该函数是「纯执行 + 归一」语义 · 混入策略破坏 B19F1 raw 捕获契约）。

---

## R-3 · 错误钩子 = **独立 handler 任务（新相位 ③″ · 第二批执行）**

**Decision**:

* **注册**（add_node 时 · 上游时序同款 `state.py:866-880`）：`add_node(name, fn,
  error_handler=h)` ⇒ 同步创建隐藏 `_NodeRecord` `__error_handler__{name}`
  （`is_error_handler=True` · `input_schema` = 失败节点的 resolved schema · 上游
  `:877` 同款）· 名冲突 ⇒ `ValueError` 文案逐字 "Auto-generated error handler node
  `{handler_node_name}` already exists."（`:868-871`）；主记录 `error_handler_node`
  = 隐藏名；
* **缺省 handler**（compile 时 · 上游 `state.py:1288-1311` 同款）：
  `set_node_defaults(error_handler=h)` 首次使用时创建共享隐藏节点
  `__default_error_handler__`（上游常量 `_DEFAULT_ERROR_HANDLER_NODE` =
  `state.py:99` · 冲突文案 `:1293-1296` 逐字）· 仅施加于**无自带 handler 的普通节点**
  （矩阵见 R-9）；
* **执行**：`_run_round` 相位 ③（`run_tasks_concurrently` 返回）与 PregelTask 快照
  （`:1719-1741`）之间插入**相位 ③″**：对每个 `outcome.error` 非 None 且非中断且
  `error_handler_node` 非 None 的任务 ⇒ 构造 handler 任务（**input = 失败任务的
  node_input** · 上游 `prepare_node_error_handler_task` 传 `failed_task.input`
  `_algo.py:1201` 同款 · task_id 顺延 · task_key = handler 节点名）⇒ 第二批
  `run_tasks_concurrently`（handler 之间并发 · **handler 自身经过重试引擎** ·
  上游 `_runner.py:303-308` 同款）；
* **结果语义**：handler 成功 ⇒ 失败任务异常打 **handled 标记**（上游
  `_handled_exception_ids` 同款 · `_runner.py:167-170`）——自 `_first_error`
  （`:1842-1848`）排除 · PregelTask.error **仍记录原异常**（快照可见性保留）·
  handler 的 writes/gotos 走正常提交路径（**复用 B9F1 Command 语义零改动**）；
  handler 失败 ⇒ **该异常成为轮错误**（文档 `:676` "propagates as if the node had
  no handler" 同款 · 原异常不再参与 `_first_error`）；
* **不自路由**：handler 节点自身失败 ⇒ 不再路由（`error_handler_node` 对 handler
  节点恒 None · 上游 `_should_route_to_error_handler` `_runner.py:171-174` 同款）；
* **NodeError 注入**：contextvar `_NODE_ERROR`（`_EXECUTION_INFO` 先例同款 ·
  `_execution_info.py:41-58`）围绕 handler 任务调用绑定 `NodeError(node=失败节点名,
  error=原异常)`（上游 `CONFIG_KEY_NODE_ERROR` `_algo.py:1236-1238` 对位）+
  `_wrap_node_action` 签名检测扩展（`NodeError` 注解 ⇒ 运行期注入 · B7F3
  writer/runtime 注入先例 `_stategraph.py:649-715`）；
* **中断结构性旁路**：`GraphInterrupt` 在 `_worker` 先于 `Exception` 被捕获
  （`_concurrency.py:131-135`）⇒ `outcome.error` 恒 None ⇒ 天然不进 handler 路由
  （P-09 / D-10 结构性满足 · 零额外代码）。

**Rationale**: 上游 handler = **独立任务**（独立 task_id / PregelTask / metadata /
span · `prepare_node_error_handler_task` 全量构造）⇒ 单任务内联折叠会丢 handler
任务在 stream / snapshot / span 的可见性（可观察面分叉）；③″ 位于任何调度器/通道
变更之前 ⇒ 轮次原子性零破（契约 §5.4）。

**Alternatives considered**: ① `_inner` 内同步内联 handler（否 · 可观察面分叉 ·
见上）；② handler 进下一轮（否 · 上游同轮内执行 · 文档 `:17` 判词）。

**待探针（KR-6）**: 隐藏 handler 节点的**导出面**（`get_graph` / mermaid 是否显示
`__error_handler__*`）——初查上游 `get_graph` 未过滤 `is_error_handler`
（`main.py:845-870` 全量 nodes 传 `draw_graph`）⇒ tasks 轮上游探针钉死 + 差分承载。

---

## R-4 · 缓存 = **缺省进程内后端（每编译图实例）+ 新私有模块 `runtime/_node_cache.py`**

**Decision**:

* **后端**：`_InProcessNodeCache`（`runtime/_node_cache.py` · 私有 · 不进 `__all__`）：
  `threading.RLock` 线程安全 / get 惰性过期**即删** / `set` ttl ⇒ expiry = now + ttl ·
  `ttl=None` 永不过期 / `clear(namespaces)` —— 可观测面**逐条照抄上游 `InMemoryCache`**
  （`langgraph/cache/memory/__init__.py` 实装 · clarify 轮已核）；
* **值 = `_TaskOutcome.writes` 形状**（`dict[channel → tuple(values)]`）· **引用存储无
  serde**（上游 InMemoryCache 经 serde 序列化 · freegraph 进程内面无序列化 ——
  序列化面归 B7F2 持久化后端 · 登记：命中/未命中/ttl 可观察面同款）；
* **键两级派生**：① `default_cache_key(input)` = `pickle.dumps((_freeze(args),
  _freeze(kwargs)), protocol=5, fix_imports=False)` + `_freeze` 深度 10 / Mapping 排序键 /
  Sequence 化元组 / `tobytes` 面（上游 `_internal/_cache.py:7-31` **逐字照抄** · 落
  `contracts/_cache_key.py` 私有模块 · `CachePolicy.key_func` 缺省值引用 · 不进
  `__all__`）；② 摘要 = **blake2b-128**（`digest_size=16` ⇒ 32 位十六进制 · 与上游
  `xxh3_128_hexdigest` 同形态 · 零依赖替代先例 = B1F1 `Interrupt.id`）+ 命名空间
  `("__freegraph_cache_writes__", 节点名)`（上游 `(CACHE_NS_WRITES, identifier(proc)
  or "__dynamic__", name)` `_algo.py:671-680` 映射 · freegraph 节点名唯一 ⇒ identifier
  面由节点名承载 · 登记）；
* **持有与贯穿**：`CompiledGraph.__init__` 建 `_node_cache`（**第 13 私有键** · 持有面
  守卫 `test_conditional_edge_contract.py:435` 12→13 **增量注记** · 本 feature 唯一
  授权的持面加性变更）⇒ `invoke` / stream / `run_super_steps` 各调用链经
  **`run_graph(node_cache=...)` 新参数**贯穿至 `_run_round`（`GraphSpec` 纯数据纪律
  不破 · R-1 Alternatives ③）；裸 L2 入口缺省 `None` ⇒ 无后端 = 不缓存（与上游
  无后端面同构 · 登记）；**与 `self.cache`（`compile(cache=)` 注入槽 ·
  `_stategraph.py:1641,740,753` 现无消费方）零交叉** —— B7F2 接管生效面（X-02 边界
  注记 · 拆分而不删）；
* **执行点**：`_inner` 重试循环**之前**查后端（命中 ⇒ 节点体零执行 ·
  `outcome.writes` = 缓存条目 · **零重试发生** —— 上游 `match_cached_writes` 先于
  `arun_with_retry` 首尝试 `_loop.py:1549-1561,700-706` 同款）；miss ⇒ 执行且**成功时**
  写后端（时机 = 任务成功 · 上游 `put_writes` ⇒ `cache.set` `_loop.py:1613-1626` 同款；
  失败 / 中断 ⇒ 不写）；
* **命中前提**「任务无既有 writes」（上游 `_loop.py:1552-1556` 过滤）= freegraph 常规
  任务 writes 恒空 ⇒ 结构性满足（登记）；
* **生命周期 = 每编译图实例**（候选 ② 裁决 · 两次 compile 不串扰 · 多会话隔离原则
  承接）；缓存**不落盘**（checkpointer 载荷零变更 · F-12）。

**Rationale**: 勘察证实 freegraph **常规任务 writes 无持久化基座**（`put_writes` 仅
服务 `__interrupt__` / `__resume__` · `superstep.py:2641-2647,3043-3062`）⇒ 无既有
载体可复用（原则 XII ③ 穷举后确认必须新建）；`_node_cache` 走运行期参数而非
`GraphSpec` 字段 ⇒ 编译期纯数据结构不被污染。

**Alternatives considered**: ① 复用 `put_writes`（否 · 无基座 · 见上）；② 进
`SchedulerState`（否 · checkpoint 污染）；③ 进 `GraphSpec`（否 · 纯数据纪律）；
④ 直接激活 `self.cache` 槽（否 · 会提前交付 B7F2 的 `compile(cache=)` 生效项 ⇒
边界越界）。

---

## R-5 · 超时 = **调用时 coerce + compile 拒绝 + Send 运行期安全网**（候选 ④ 裁决 A）

**Decision**:

* **调用时 coerce**：`add_node(timeout=...)` / `set_node_defaults(timeout=...)` 调用
  即 `TimeoutPolicy.coerce`（≤0 ⇒ `ValueError` 文案逐字 "{field} must be greater
  than 0" · 上游 `state.py:776,334` 同款时机）；
* **compile 拒绝**：`compile()` 门区新增**首位**校验（**先于** `_build_spec` ·
  **上游同序**：`Pregel.validate()` 第一语句 = timeout 检查先于 `validate_graph` ·
  `main.py:933-936` ⇒ 多问题并存图错误优先级同款 · ⚠️ 2026-12-12 探针订正：
  上游 builder 级 `validate()` **不拒绝**（NO RAISE）⇒ freegraph `validate()`
  不接 · 同构登记 · 拆分而不删）
  `_validate_timeouts`：任一节点 `timeout` 非 None ⇒ `ValueError`，文案**逐字**
  "Node timeouts are only supported for async nodes because sync Python execution
  cannot be safely cancelled in-process. Node {name!r} is sync."（上游
  `_internal/_timeout.py:7-27` + `main.py:933-936` + `_utils.py:135-137` 对位）⇒
  `compile()` 拒绝 · `validate()` 不拒绝（探针订正在案）；本版**无 native async** ⇒ 拒绝面 = 全面
  （B30F1 接 native-async 检测 · `NodeSpec.timeout` 字段结构性在位 · 届时直接消费）；
* **Send.timeout（GAP-1）**：`_run_round` 相位 ②′ 的 `fanout_pending` 六元组已携带
  timeout（`superstep.py:1542-1551`）但 `records` 五元组**不带** ⇒ 新增**平行数组
  `task_timeouts`**（`trace_meta` / `fanout_descriptors` 平行数组先例 · 五元组不扩
  ——元组形状被多处解包消费）；生效解析 = `task.timeout if task.timeout is not None
  else node.timeout`（**Send > 节点** · 上游 `Send` docstring 逐字 "If omitted, the
  target node's timeout policy is used" `types.py:720-722` · 本版 node.timeout 恒
  None（compile 拒绝）⇒ 可观察面 = 安全网）；fan-out 任务生效 timeout 非 None ⇒
  `_inner` **安全网 `ValueError`**（文案逐字同款 · 上游 `_retry.py:580-583` ·
  **先于重试循环** —— 上游安全网在 `run_with_retry` 头部）；
* **优先级完整观察面登记**：Send > 节点 的「二选一生效」在 sync-only 下不可观察
  （两种取值都导向拒绝/安全网）⇒ 结构性对位 + 登记 · 完整观察面 = B30F1（async ·
  上游文档 `:286-300`）；
* **`NodeTimeoutError` 家族载体**（本 feature 交付类定义 · **不抛** —— 计时强制归
  B30F1）：六字段 `node` / `timeout` / `run_timeout` / `idle_timeout` / `elapsed` /
  `kind`（`"idle"|"run"`）+ idle/run 双消息模板（上游 `errors.py:190-230` 对位）·
  **不继承内置 `TimeoutError`**（怪癖照抄：内置为 `OSError` 子类 ⇒ 会被
  `default_retry_on` 排除 ⇒ 上游 docstring 逐字说明）· freegraph 落点 =
  `contracts/errors.py`（内核异常族 · 「后续可新增子类」纪律 `:33-34`）·
  `FreegraphError` 单继承（**不**双继承 `ValueError`——否则破坏默认可重试性）·
  可重试性结构性成立（`FreegraphError` 不在排除清单 12 类）；
* **超时 × 重试组合语义**（文档 `:192,273` 逐字：时钟重置 + writes 清除）= 登记 +
  载体级断言（强制面 B30F1 落地后差分承接）。

**Rationale**: 候选 ④ 裁决 A（上游有定论 ⇒ 照抄）；安全网先于重试 = 上游代码序
（`run_with_retry` 头部拒绝）；平行数组 = 五元组解包消费面零改动。

**Alternatives considered**: ① 线程看门狗强制（候选 ④=B · 已否 · X-03 留档）；
② `records` 五元组扩成六元组（否 · 解包消费面多处 · 平行数组先例更稳）；
③ NodeTimeoutError 落 `runtime/errors.py`（否 · 用户可捕面 = 上游 `langgraph.errors`
对位 ⇒ 契约层）。

---

## R-6 · `input_schema` 收窄 + mapper = **`subscribes` 复用 + `_wrap_node_action` 扩展**（候选 ⑥ 裁决）

**Decision**:

* **收窄**：`add_node(input_schema=X)` ⇒ `parse_state_schema(X)` **通用判据**
  （「是类 + 有 `__annotations__`」· `schema.py:229-259` · B4F1 FR-104 承接 ·
  **无 schema 形态特判** · `__root__` 不实现 = B4F1 Q6 口径原样）⇒ `NodeSpec.subscribes`
  = X 键集（L2 既有收窄管道 `superstep.py:906-922` **原样启用** · 零改动）；解析失败
  ⇒ B4F1 原因码 fail-fast 机制复用（`InvalidSchemaError`）；
* **mapper**：**effective schema**（= `node.input_schema or state_schema` · 上游
  `state.py:1516` 结构照抄）经 `_is_coercible_schema` 鸭子检测（dataclass /
  pydantic-v2 `model_fields` 探测 · `_context.py:104-116` **先例复用** · 零 import）
  ⇒ 真 ⇒ `schema(**state)`（上游 `_coerce_state` `:1743-1745` 同款）编译期折入
  `_wrap_node_action` 的 `wrapped`（`_stategraph.py:649-715` 扩展 · writer/runtime
  注入先例）；TypedDict / 其余 ⇒ None（dict 原样）；`["__root__"]` 特例不实现（Q6）；
* **B4F1 图级缺口承接**（登记 · 拆分而不删）：effective-schema 结构 ⇒ 图级
  pydantic/dataclass `state_schema` 的节点入参形态由 dict **变为模型实例**（上游
  对位）——B4F1 FR-104 登记「coerce 执行归 B5F2 / B7F1 读侧」而两者实未实现
  （勘察证实：`read.py` / `_node_input` 无 schema 形态分支）⇒ **B29F1 同批承接销账**
  （B4F1 契约文档增量注记 · 承接方 = B29F1）；影响面初查：现有测试中**无**以模型
  schema 构图并 invoke 的用例（6 个 dataclass/BaseModel 命中文件皆为载体自检 ·
  tasks 轮复核清单化）；
* **新 schema 登记链**：节点级 `input_schema` 为**收窄声明**（不注册为图状态通道 ·
  上游 `_add_schema` `state.py:923-925` 的登记面 = 图级 schema 表 · freegraph 对位 =
  `parse_state_schema` 独立解析缓存 · 不影响 `state_channels` 全集）。

**Rationale**: 半套 mapper（仅节点级）= 两套语义（原则 XII 禁）；上游结构 = 单管道
（effective schema 一处判定）；`subscribes` 复用 = 零第二套收窄载体（XII ③）。

**Alternatives considered**: ① 仅节点级 mapper（否 · 两套语义 + 与上游结构不符）；
② 新设 `NodeSpec.mapper` 字段（否 · mapper 折入 `run` 即可 · 少一个 L2 字段）；
③ 收窄走新通道（否 · `subscribes` 即既有唯一收窄判据）。

---

## R-7 · `trace_policy` = **payload 记录面变换（`build_trace_payload` 后处理）**（候选 ⑤ 裁决）

**Decision**:

* `NodeSpec.trace_policy` 加性字段；`_inner` 的 payload 构造点（`superstep.py:1672-1675`）
  对 **该任务自身** payload 应用 processors：`process_inputs` ⇒ `payload["input_state"]` ·
  `process_outputs` ⇒ `payload["output_state"]`（None ⇒ 原值**字节级不变**）；
* **「只变换节点自身 run 记录」结构性满足**：freegraph 每任务 payload = 该节点自身
  span 记录（`TaskTraceMeta` per-task · `superstep.py:1554-1606`）· 无子 run 结构 ·
  根 span 独立 ⇒ 「不影响子 run / 根 run」天然成立（上游 docstring 逐字对位 ·
  `types.py:533-547`）；
* **运行期实值不变**：payload = 导出副本（I-EXPORT-6 `_project_arg` 先例同款）；
  fan-out 节点次序 = 先既有 `_project_arg` 投影（I-EXPORT-6 不变量优先）后 processors
  （登记 · 差分承载 · spec Edge Cases 在案）；
* **冻结面守卫**：无 `trace_policy` ⇒ payload 键集与值逐字不变（B18F1 契约本体零
  改动 · F-5）；payload **键集不变**（processors 只换值 · 不增删键）；
* `omit_payload` = 契约加性符号（上游 `types.py:561-569` 对位 · 返回 `{}` ·
  「保留 span 与时序、丢弃载荷」docstring 照抄）；
* **不加脱敏语义**（上游 "Not intended to redact secrets" 逐字 · docstring 登记 ·
  MUST NOT 加戏）。

**Rationale**: 勘察定案 processors 作用面 = payload 二键（clarify ⑤）；后处理 =
零侵入（`build_trace_payload` 本体不动 · `_inner` 消费点变换）。

**Alternatives considered**: ① 变换 `node_input` / 返回值本体（否 · 违反「实际输入
输出不变」上游判词）；② 改 `build_trace_payload` 签名（否 · B19F1/B18F1 承重面 ·
后处理零侵入更稳）。

---

## R-8 · 契约层登记 **31 → 38**（+7 · 门禁全链条同批）

**Decision**:

* **`contracts/types.py` +6**：`RetryPolicy`（**NamedTuple** · 六字段缺省逐字
  `types.py:418-437` 对位 · 含「RetryPolicy 本身是 Sequence」怪癖 ⇒ 归一逻辑照抄）/
  `default_retry_on`（**公开** · 上游文档 `:99` 展示用户 import · X-01 鸭子降级：
  httpx / requests 分支 try-import 守卫 · 缺库不 `ImportError` · 装库环境行为与上游
  一致）/ `CachePolicy`（frozen dataclass kw_only slots · `Generic[KeyFuncT]` 形态
  对位 · `key_func` 缺省 = `default_cache_key`）/ `TracePolicy`（frozen dataclass）/
  `omit_payload` / `NodeError`（frozen dataclass `node` / `error` · 上游 `errors.py:148-166`
  对位 · **落 types.py**：freegraph 版图中 types = 载体 / errors = 异常族 —— NodeError
  非异常 · 载体纪律归 types）；
* **`contracts/_cache_key.py`（新私有模块 · 不进 `__all__`）**：`default_cache_key` +
  `_freeze`（上游 `_internal/_cache.py:7-31` 逐字 · R-4）；
* **`contracts/errors.py` +1**：`NodeTimeoutError(FreegraphError)`（R-5 · 六字段 +
  双消息模板）；
* **登记链（B16F1「14 处同批」先例）**：`contracts/__init__.py` `__all__` +7 +
  「B29F1 增量」bucket 注释 + docstring 增量注记（**顺带订正 `:5` 陈旧计数
  「恰为 30」⇒ 38** · 勘察发现）→ manifest `specs/b2f1-contracts-protocols/contracts/
  public-api.md` 新 bucket + 计数 31→38 → `tests/contracts/test_architecture.py`
  parser bucket elif（`:513-534`）+ expected 集合（`:553-581`）+ 两处 `== 31`
  （`:546-549` · `:1681`）→ 其余 **10 处 pinned-31** 断言（勘察清单：
  `test_protocols.py:633` / `test_b14f1_contracts.py:145` /
  `test_b16f1_increment_contracts.py:74` / `test_facade_gates.py:791` /
  `test_conditional_edge_contract.py:428` / `test_channel_contract.py:362` /
  `test_conditional_edge_surface.py:79` / `test_command_purity.py:292` /
  `test_parse_contract.py:448` / `test_delta_replay.py:143`）→ API 快照再生
  （`public-api-snapshot.txt:39-45` add_node / add_sequence / set_node_defaults
  签名行变化 · `--update-api-snapshot` 再生 + 自检核对）；
* **runtime.__all__ = 32 不变**（B28F1 F-6 守卫 `test_runtime_all_is_frozen_at_32`
  零破 · 新模块全下划线私有）；**门面 = 10 不变**（B7F3 / B8F2 / B16F1 先例链：
  新载体一律 contracts-only）；
* **warning 类别**（`retry=` / `input=` 废弃别名 · R-9）：freegraph 自有 · 落点循
  `GraphRunStreamBetaWarning` 先例（`contracts/run_stream.py` 定义 · **不进
  `__all__`**）· 精确命名与归属 = tasks 轮定（登记为执行点）。

**Rationale**: 上游公开面 = `langgraph.types`（RetryPolicy / default_retry_on /
CachePolicy / TracePolicy / omit_payload）+ `langgraph.errors`（NodeError /
NodeTimeoutError）⇒ 契约层对位 7 符号；门禁链条 = B16F1 已趟平的加性注册模式。

**Alternatives considered**: ① NodeError 落 errors.py（否 · 该文件纪律 = 异常族唯一定义处
`:3-14` · NodeError 非异常）；② 载体进门面（否 · 先例链一致拒绝）；③
default_cache_key 进 `__all__`（否 · 上游 `_internal` 面 · 用户组合需求经
`key_func` 参数满足）。

---

## R-9 · `set_node_defaults` / `add_sequence` / `add_node` 六关键字 = **桩退役三件套**

**Decision**:

* **`set_node_defaults`**（桩退役 · `:1501-1510`）：builder 实例属性 `_node_defaults`
  （加性）· 四关键字 kw-only（`retry_policy` / `cache_policy` / `error_handler` /
  `timeout` · timeout **调用时 coerce**）· **compile 时应用**于 `_build_spec`
  （上游 `state.py:1288-1343` 结构照抄）：per-node 恒优先 · 适用矩阵逐行对位
  （文档 `:553-558`）——`retry_policy` / `timeout` ⇒ **全部节点含 handler** ·
  `cache_policy` / `error_handler` ⇒ **仅普通节点**（理由文案逐字登记：「缓存错误
  处理节点的结果不安全」「处理器不得自捕」· `state.py:1326-1333` 注释同款）· 与调用
  顺序无关（文档 `:470` 逐字）· 「not inherited by subgraphs」（`state.py:281-282` ·
  B27F1 缺席下如实登记）；
* **`add_sequence`**（桩退役 · `:1453-1455`）：上游 `state.py:1032-1077` **逐字搬运**
  ——空 ⇒ `ValueError("Sequence requires at least one node.")` · `(name, node)` 元组
  或名字推断（`__name__` → 类名 → `TypeError(f"Unsupported node type: {type(node)}")` ·
  `:124-128`）· 重名（**含与既有节点** · 检查先于 `add_node` ⇒ 上游文案优先于 freegraph
  既有 "already present"）⇒ `ValueError` "Node names must be unique: …" 文案逐字 ·
  按序 `add_node` + 顺序 `add_edge` · 链式返回 self；
* **`add_node` 六关键字**（`:1302-1310` 扩展 · kw-only · 既有三关键字保留）：
  `input_schema` / `retry_policy`（`RetryPolicy | Sequence[RetryPolicy] | None`）/
  `cache_policy` / `error_handler` / `timeout`（调用时 coerce）/ `trace_policy` ⇒
  上游形状调用零 `TypeError`；**废弃别名**：`retry=` / `input=` ⇒ deprecation warning +
  别名映射（仅当正关键字为 None · 上游 `state.py:762-775` 照抄 · warning 类别 = R-8）；
  **其余未知关键字 ⇒ 显式 `TypeError`**（STRICTER 登记 · freegraph「非法输入显式失败」
  基线 + 原则 XI 失败信号可更严）；
* **桩退役测试翻转**（拆分而不删）：`tests/facade/test_facade.py:42-44`
  （`NOT_DELIVERED_PATTERN`）+ `:256-282`（`TestRemainingBuilderMethodsNotWired`）·
  `tests/facade/test_stategraph_validation.py:240-248` —— 旧断言保留为历史 · 期望值
  按「已交付」改写 + 增量注记；
* **handler 缺省与 per-node handler 并存**：per-node 优先（矩阵行 3 · 文档 `:483-535`
  示例语义）；共享缺省 handler 节点仅创建一次（冲突文案 R-3）。

**Rationale**: 上游三处实现全部有完整对位源码（行号锚点在案）⇒ 逐字搬运面；桩退役
测试翻转遵循「拆分而不删 · 判据只可更严」纪律。

**Alternatives considered**: ① `add_sequence` 复用 freegraph 既有 "already present"
文案（否 · 上游文案逐字优先 · 检查序同款）；② 未知关键字静默忽略（上游运行期行为 ·
否 —— STRICTER 登记更契合 freegraph 基线且上游类型检查面本就拒绝）。

---

## R-10 · 差分与确定性注入策略 = **双侧进程级 patch + freegraph 侧 seam**

**Decision**:

* **文件**：`tests/differential/test_b29f1_node_policy_parity.py`（B28F1 骨架照抄：
  模块级 `pytest.importorskip` · `_CONFIG = {"max_concurrency": 1}` 双侧串行化 ·
  镜像构建（同款 `_State` TypedDict + 同款节点对象）· `_assert_parity` 断言助手 ·
  D-01…D-26 场景命名 · 分叉登记写 docstring）；
* **双侧确定性**（重试时序 D-01/D-03）：测试进程级 `monkeypatch` **`time.sleep`**
  （捕获间隔序列）+ **`random.uniform`**（定值 · 消 jitter 随机面）⇒ 上游侧
  （`_retry.py:674` `time.sleep` / `:671-673` `random.uniform` 均模块属性调用）与
  freegraph 侧（`_retry.py` seam 缺省指向同两函数）**同进程同 patch 双确定** ⇒
  间隔序列逐项对比可行；
* **freegraph 单测**：走 `runtime/_retry.py` 模块级 `_sleep` / `_uniform` seam
  （`monkeypatch.setattr` · observability conftest install-pattern 先例 · 不全局
  patch）；
* **上游侧缓存基准**（D-14…D-16）：上游显式注入 `InMemoryCache`（上游无后端 ⇒
  不生效 · `_loop.py:1549-1551` 实测）vs freegraph 缺省后端 ⇒ 行为基准同款（X-02）；
* **超时注入面**：freegraph 侧安全网/拒绝为同步 raise（无计时依赖）⇒ 零注入需求；
  上游侧同（sync 拒绝 / 安全网）；
* **纪律**：上游缺席 ⇒ 整文件 skip（既有纪律）· G28 离线可跑（langgraph 离线 import
  实测在案 · B5F2 T035 先例）· 判词登记（SAME/STRICTER/DIFF + 理由）落 docstring +
  `harness/verification/B29F1/manual-verification.md`。

**Rationale**: 候选 ③ 裁决 A（生产语义不变 · 测试不真等）；勘察证实全仓无既有
clock seam ⇒ 本 feature 建首个（生产路径零变化）；双侧同 patch = 差分对比的
唯一无 flaky 路径。

**Alternatives considered**: ① 只注入 freegraph 侧（否 · 上游侧真 sleep ⇒ 间隔不可比）；
② 真等待 + 容差（否 · flaky + 慢 · 候选 ③ 已否）。

---

## R-11 · 边缘语义登记清单（FR-010 · 逐场景处置）

| # | 场景 | 处置 |
|---|---|---|
| E-a | interrupt 绕过 retry/handler | 结构性满足（R-3 · `_worker` catch 序）· D-10 差分钉死 |
| E-b | resume-safe failures（文档 `:416-420`） | handler 与 checkpoint 交互探针（tasks 轮）：失败溯源在 freegraph 的落点 = PregelTask.error 快照（③″ 在快照前）⇒ 探针钉死后登记 |
| E-c | 节点体自抛 `asyncio.CancelledError` | sync 现状：随普通异常走重试判定（上游转 `NodeCancelledError` 属 async 路径 `_retry.py:637-640`）⇒ 显式登记（B30F1 对位承接）· MUST NOT 静默 |
| E-d | graceful shutdown（`RunControl` / `GraphDrained`） | 不做（X-04 · COMPAT 行未列 · 归属待核对 · 不吸收不漏登） |
| E-e | 子图缺席（not inherited by subgraphs） | 如实登记（`state.py:281-282` 逐字 · B27F1 承接） |
| E-f | handler × cache | handler 节点 B29F1 **永不缓存**（隐藏节点 `cache_policy` 恒 None + 图级面无 · 矩阵行 4 结构性满足）· D-16 钉死 |
| E-g | recursion_limit | 重试 attempt / handler 任务**不消耗 step**（同轮内 · 上游同款）· 登记 + 探针 |
| E-h | max_concurrency | 重试序列占用任务槽位（一任务一线程至其重试耗尽 · 上游同构）· 登记 |
| E-i | streaming 路径 | ③″ 同窗口生效（`_run_round` 单点接线 · 三入口一致 · B28F1 R-5 先例）· 探针 |
| E-j | handler 失败的可观察细节 | 轮错误 = handler 异常（R-3）· 原异常留在 PregelTask.error（快照可见）· 差分钉死 |
| E-k | 隐藏 handler 节点导出面 | KR-6 探针（上游初查不过滤 · `main.py:845-870`）· 差分承载 |

---

## R-12 · 销账注记落点清单（FR-012 · 拆分而不删）

| # | 落点 | 内容 |
|---|---|---|
| N-1 | `COMPAT.md` `:61`（B29F1 行）| 交付销账注记（七条目 + GAP-1） |
| N-2 | `COMPAT.md` `:103`（步 18 行）| 串行步销账 |
| N-3 | `COMPAT.md` `:35`（B6F1 行）| 余量注记（六关键字 + 两桩已提前交付 · 候选 ① 口径） |
| N-4 | `COMPAT.md` `:185`（StateGraph 行）| 六关键字缺口 + 两桩缺口销账（能力缺口 → 已交付） |
| N-5 | `COMPAT.md` `:188-189`（Send / TimeoutPolicy 行）| GAP-1 销账（「执行归 B29F1」→ 已兑现 · 计时强制归 B30F1 注记） |
| N-6 | `COMPAT.md` `:145-147`（依赖边）+ `:250`（功能域 A 行）+ `:280`（Y-03 注） | 同步 |
| N-7 | G8/G19 机读段 | 新契约符号行（7 符号 · 行覆盖门禁） |
| N-8 | `contracts/runtime.py:71-74,99-103` | L-3 销账（node_attempt / node_first_attempt_time 推进 · 增量注记） |
| N-9 | `runtime/_fanout.py:18-21,59` + `contracts/types.py:91,142,152-153` | GAP-1 / 「超时执行归 B29F1」注记销账（拆分而不删） |
| N-10 | `specs/b4f1-schema-reducer-parse/` 契约文档 | FR-104 图级 coerce 缺口承接注记（R-6 · 承接方 = B29F1） |
| N-11 | `tests/facade/test_runtime_fields.py:113-138` + `tests/differential/test_invoke_runtime_parity.py:25`（D-148） | node_first_attempt_time None→float 断言更新 + 差分分叉注记翻转（拆分而不删） |
| N-12 | `tests/runtime/test_conditional_edge_contract.py:435` | 持面 12→13 增量注记（F-10 = 既有测试守卫加性更新 · 选项 A 裁决 · 非 E-6 破冻结面） |
| N-13 | `contracts/__init__.py:5` | 陈旧计数「恰为 30」订正 ⇒ 38（R-8） |
| N-14 | `harness/verification/B29F1/` | acceptance.py（A1…A7）+ manual-verification.md 五段式 + fake 轮转录 |

---

## 探针台账（本轮 plan 勘察 · 全部带锚点）

| # | 探针 | 结论（锚点） |
|---|---|---|
| Q-1 | freegraph 任务对象形态 | 5-元组 + 平行数组 · 无任务类（`superstep.py:1554-1606`）⇒ 策略骑 NodeSpec / 平行数组（R-1/R-5） |
| Q-2 | NodeSpec.run 调用点 | 仅 `_execute_node_pure` / `_with_raw`（`superstep.py:1123,1134`）· `_inner` 绑定（`:1703-1704`）⇒ 重试接线窗口 = `_inner`（R-2） |
| Q-3 | 轮原子性窗口 | ③′/⑤ 以 `error is None` 为门（`:1758,1778,1804`）· ② 已消费 versions（`:1529`）⇒ ③/③″ 为唯一安全窗口（R-2/R-3） |
| Q-4 | 常规任务 writes 持久化 | 无（put_writes 仅 `__interrupt__`/`__resume__` · `:2641-2647,3043-3062`）⇒ 缓存必须新基座（R-4） |
| Q-5 | 收窄管道 | `subscribes ∩ 有值通道` 已存在（`:906-922`）· 构建器恒全键（`_stategraph.py:1593-1602`）⇒ input_schema = 构建器侧接线（R-6） |
| Q-6 | 模型 coerce 现状 | 全仓零实现（唯一先例 `coerce_context`/`_is_coercible_schema` · `_context.py:104-141`）⇒ B4F1 FR-104 缺口在案 · B29F1 承接（R-6） |
| Q-7 | 上游 handler 任务 input | = `failed_task.input`（`_algo.py:1201`）+ 独立 task_id/metadata/cache_key（`:1136-1185`）⇒ ③″ 构造口径（R-3） |
| Q-8 | 上游缺省 handler 节点名 | `__default_error_handler__`（`state.py:99` · 冲突文案 `:1293-1296`）⇒ R-3/R-9 |
| Q-9 | 上游 get_graph 过滤面 | 初查**不过滤** is_error_handler（`main.py:845-870` 全量传 draw_graph）⇒ KR-6 探针钉死 |
| Q-10 | 上游 InMemoryCache 语义 | RLock / 惰性过期即删 / ttl=None 永不过期 / clear(namespaces)（`cache/memory/__init__.py` 实装）⇒ R-4 照抄母版 |
| Q-11 | 上游 coerce 时机 | add_node `state.py:776` / set_node_defaults `:334` 调用时 ⇒ R-5 |
| Q-12 | 上游废弃关键字 | `DeprecatedKwargs` = 空 TypedDict（`_internal/_typing.py:49-50`）· `retry=`/`input=` ⇒ warning + 别名（`state.py:762-775`）⇒ R-9 |
| Q-13 | 契约层计数现状 | `__all__` = 31（manifest 驱动 + 12 处 pinned backstop）· `contracts/__init__.py:5` 陈旧「30」⇒ R-8/N-13 |
| Q-14 | 既有 node_first_attempt_time 断言 | `test_runtime_fields.py:138` 断 None · D-148 差分登记 float 分叉 ⇒ N-11 翻转 |
| Q-15 | 注入 seam 现状 | 全仓 src/ 零 clock/rng seam（`time.time_ns` 直用 · `_span_hook.py:148`）⇒ 本 feature 建首个（R-10） |
| Q-16 | 测试影响面（R-6 图级 coerce） | 无模型 schema 构图 invoke 的既有用例（6 命中文件皆载体自检）⇒ 影响面 ≈ 0 · tasks 轮复核 |
| Q-17 | **实施轮探针**（2026-12-12 · US4/T038）：上游失败节点 error-channel writes 入缓存 | 上游把失败节点的 `__error__` / `__error_source_node__` writes 经 `put_writes` ⇒ `cache.set` 入缓存（`_loop.py:1610-1623` + `schedule_error_handler` error 持久化面 · 无 handler 时同样入缓存 · 实测）⇒ 同输入二次调用命中 ⇒ 节点跳过 ⇒ 结果退化（实测 `None`）。freegraph **不复现**（I-11「失败不写」= 已批准契约 · 且无 `__error__` channel writes 结构面）⇒ **X-05 偏离登记** |
| Q-18 | **实施轮探针**（2026-12-13 · US5/T038）：上游 executor 收尾无条件重抛 | `_executor.py:76-88` done() 不把失败任务移出字典 · `:110-119` `__exit__` 只豁免 `CancelledError` · `SKIP_RERAISE_SET` 仅在 `_should_stop_others` 被检查 ⇒ **同轮 ≥2 任务 + 失败被 handler 接管 ⇒ 最终仍抛原始异常**（A「成功+失败带 handler」/ B「双失败双 handler」实测均抛；C 单任务快路径正常）⇒ **X-06 偏离登记**（freegraph 不复现 · 复现即违背 I-7「⑥ 不重抛」· 疑似上游 bug） |
| Q-19 | **实施轮探针**（2026-12-13 · US5/T038）：上游 handled 失败的兄弟任务语义 | `_runner.py:330-333` `_should_stop_others` 对 `handled_exception_ids` 豁免 ⇒ **handled 失败不停止兄弟**（B 形态双 handler 都执行 · 实测）⇒ freegraph `run_tasks_concurrently` 原「任何 error 即取消兄弟」为**契约空白面**（I-7/③″ 未明确）⇒ **发起者 2026-12-13 拍板选项 A**：handler 可达（`error_handler_node` 非 None）失败不取消兄弟（`routable_task_ids` 加性参数 · 未处理失败取消语义不变 · 红测试 = `test_b29f1_error_handler.py::TestMultiTaskRoundSiblingSemantics`） |
