# Async API Contract: B30F1 · 冻结签名与不变量

**Date**: 2026-12-17 | **上游母版**: `langgraph 1.2.11`（`.venv` py3.11 实装 ·
2026-12-17 勘察） | **纪律**: 签名逐字冻结走契约修订 + 一次追认（v1.18.x · 未签署
前 MUST NOT 合入）· 拆分而不删 · 判据不弱于原判据。

## 1. `CompiledGraph` 异步门面（L3 实现 = L1 协议成员 · 8 方法）

> 参数名与同步冻结面同参（FR-012：不扩上游未承接参数——`print_mode` / `output_keys` /
> `interrupt_before` / `interrupt_after` / `durability` / `control` / `debug` 一律
> **不承接**；`astream_events` 的 `**kwargs: Any` 仅作**显式拒绝**用（非空 ⇒
> `TypeError` · 与同步 `stream_events:1667-1673` 同口径），不承载任何上游附加参数）。

```python
async def ainvoke(self, input, config=None, *, context=None) -> dict: ...

async def astream(self, input, config=None, *, stream_mode=None, version="v1",
                  subgraphs=False, context=None) -> AsyncIterator: ...   # async generator
# 注：astream 为异步生成器函数（async def + yield）——调用即返回异步生成器（与同步
# stream 的「调用即返回迭代器」对位 · 消费方 async for 驱动）。

def astream_events(self, input, config=None, *, version="v3", **kwargs: Any)
    -> Awaitable[AsyncGraphRunStream]: ...
# 普通 def 返回 awaitable（上游 main.py:3743-3780 v3 分支同形）：
#   stream = await graph.astream_events(inp, version="v3")
# version != "v3" ⇒ ValueError（沿同步 stream_events 校验 :1657-1665 口径）
# **kwargs 非空 ⇒ TypeError（同文案口径 · :1667-1673 对位）+ beta 警告沿同步 :1675-1681

async def aget_state(self, config, *, subgraphs=False) -> StateSnapshot | None: ...

def aget_state_history(self, config, *, filter=None, before=None, limit=None)
    -> AsyncIterator[StateSnapshot]: ...   # async generator（async def + yield）
# 异步生成器函数（消费方 async for）

async def aupdate_state(self, config, values, as_node=None, *, task_id=None) -> RunConfig: ...

async def abulk_update_state(self, config, supersteps) -> RunConfig: ...
```

**不变量**：

- **I-1** `ainvoke` 与 `invoke` 同图双跑：终态逐键一致 · 异常类型/消息一致 ·
  `__interrupt__` 形态一致 · checkpointer 落盘一致（D-01）。
- **I-2** `astream` 事件序列 / 信封形状 / `(ns, 信封)` 元组与同步 `stream` 逐项一致
  （7 mode · v2 含 `run_id`/`thread_id` · `messages` 零发射点两侧一致）（D-08）。
- **I-3** `astream_events` v3-only；`.subgraphs` / `.messages` 恒空；单消费者二次
  订阅 ⇒ `RuntimeError`；`__aexit__` = abort（D-09）。
- **I-4** 状态四法结果与同步对应方法逐项一致（分支树 / `parent_config` / `task_id` /
  时间戳）；调用链经 saver 的 **a\* 法**（spy 断言同步法零旁路 · FR-017）（D-12）。
- **I-5** 全部 async API 在调用方事件循环运行：库内零 `asyncio.run` / 零
  `new_event_loop` / 零后台线程（`asyncio.to_thread` 仅用于 Q4 裁决的 SQLite 卸载）。

## 2. `Checkpointer` 协议 async 成员（恰十法 · L1）

签名冻结表见 data-model §2.1（逐字对位上游 `checkpoint/base/__init__.py:441-719`）。

- **I-6** async 成员**恰十法**：`aget` / `aget_tuple` / `alist` / `aput` /
  `aput_writes` / `adelete_thread` / `adelete_for_runs` / `acopy_thread` / `aprune` /
  `aget_delta_channel_history`。
- **I-7** 三法**不杜撰**：`aconfig_specs` / `aget_next_version` / `awith_allowlist`
  MUST NOT 存在（协议红测试断言）。
- **I-8** `MemorySaver` 十法真实现（零 `NotImplementedError` stub）· 语义 = 同步法
  逐法同款（直接委托 · 上游 `InMemorySaver` 实测同款）· 自研三法（`delete_for_runs` /
  `copy_thread` / `prune`）async 等价补齐（FR-015）· `with_allowlist` 克隆传递。
- **I-9** `AsyncSqliteSaver` 十法真实现（`to_thread` 卸载 · 单连接 + Lock 模型复用 ·
  `alist` 物化+逐项产出）· `on_checkpoint` / ns / delta history 语义同款（D-11）·
  **IC-1 裁决 A**：十法实现本家 = `SqliteSaver`（同步类亦承载 async 十法 ⇒
  `isinstance(SqliteSaver(...), Checkpointer)` 与 `compile(checkpointer=SqliteSaver(...))`
  零破坏）· `AsyncSqliteSaver(SqliteSaver)` 继承之 + async `from_conn_string`。

## 3. `Store` 协议 async 成员（+6 · L1）

`abatch(ops) -> list[Result]` + `aget` / `asearch` / `aput` / `adelete` /
`alist_namespaces`（签名逐字对位上游 `store/base/__init__.py:745,1027,1060,1145,
1239,1253` · ops 族 `Op`/`Result` 沿用 B31F1 冻结）。

- **I-10** `InMemoryStore` 六法真实现：与同步面逐项等价（namespace 校验 / `Item` /
  TTL / 过滤 / 分页 / 排序 / `IndexConfig` 搜索 / 失败信号）· embedding 同步鸭子 ⇒
  `to_thread` 卸载（FR-024）。
- **I-11** `AsyncSqliteStore` 六法真实现（`to_thread` 卸载 · 去重语义随同步 `batch`
  · PR-8 对拍）（D-13）· **IC-1 裁决 A**：六法实现本家 = `SqliteStore`（同步类亦承载
  async 六法 ⇒ `isinstance(SqliteStore(...), Store)` 零破坏）· `AsyncSqliteStore(SqliteStore)`
  继承之 + async `from_conn_string`。
- **I-12** 异步节点内 `runtime.store` / `get_store()` 真实可用（contextvars 任务间
  传递）（US3-5）。

## 4. `AsyncGraphRunStream`（L1 新符号 · X-06）

公开面冻结表见 data-model §1.1。

- **I-13** 取得方式：`stream = await graph.astream_events(inp, version="v3")`（上游
  v3 overload `Awaitable[AsyncGraphRunStream]` 同形）。
- **I-14** 可作 async 上下文管理器（`async with stream`）；退出 = abort（幂等）。
- **I-15** **投影类型镜像同步 `GraphRunStream`（AM-1 裁决 A）**：`values` = 单消费者
  异步迭代器属性（产出各 values 事件 `data` · 二次迭代 `RuntimeError`）· `output()` /
  `interrupted()` / `interrupts()` 为异步协程（先驱动到耗尽再取值 · 幂等）；`__aiter__`
  异步迭代产出原始 v2 信封；事件与同步 `stream_events` 对拍一致（D-09）。
- **I-16** 单消费者：二次 `__aiter__` 或二次订阅 `values` ⇒ `RuntimeError`（文案对位同步
  `_single_consumer` :140-157 口径 · 各投影独立消费槽）。
- **I-17** `messages` / `subgraphs` = 恒空异步迭代器 · `extensions` = 空 Mapping
  （B8F2 边界 · 不越界）。
- **I-18** 惰性：不消费不推进；无后台任务 / 线程 / 事件循环。

## 5. `NodeCancelledError`（L1 新符号）

- **I-19** 用户节点体自抛 `asyncio.CancelledError`（`task.cancelling() == 0`）⇒
  转换 `NodeCancelledError(node)` · 进常规失败路径（重试 / handler / 快照）；
- **I-20** 框架取消（`cancelling() >= 1`：兄弟失败 / 超时取消 / 调用方 cancel）⇒
  原样传播不转换（D-07 / D-21）。

## 6. `Runtime.heartbeat`（L1 · +1 字段）

- **I-21** `heartbeat: Callable[[], None]` 缺省 `_no_op_heartbeat`（no-op）；
  `Runtime` 6 字段 frozen/slots/kw_only；
- **I-22** `refresh_on="heartbeat"` 时超时引擎在计时尝试期间
  `with bind_heartbeat(scope.touch)`（私有 contextvar · IC-2 裁决 A · 退出恢复 token ·
  尝试外 no-op）· `_wrap_node_action` 构造 `Runtime` 时读 `get_heartbeat()`；`server_info` /
  `control` 维持不交付（X-7 注记更新 · `_FORBIDDEN_FIELDS` 删 `heartbeat` 留二者）。

## 7. 超时与并发不变量（GAP-1 / GAP-3 · Q5=A）

- **I-23** `run_timeout` / `idle_timeout` 真计时：超时 ⇒ attempt 取消 · writes 清除 ·
  `NodeTimeoutError`（六字段 · `kind` ∈ {"idle","run"} · `elapsed`）· 每 attempt 时钟
  重置 · 先触发者生效（D-04 / D-05）。
- **I-24** `Send.timeout` > 目标节点策略 > 回落；sync 目标安全网 `ValueError` 文案
  逐字保持；sync 节点 + timeout compile 拒绝文案逐字保持（D-06）。
- **I-25** 组合顺序：任何异常（含 `NodeTimeoutError` / `NodeCancelledError`）⇒ retry
  判定 ⇒ 耗尽后才 `error_handler`（D-10）。
- **I-26** 确定性失败收敛（Q5=A · STRICTER）：首败取消未启动兄弟 → 等待全部收尾 →
  TaskId 序选首异常 + 其余附注（复用同步同一选择函数）· 与上游 FIRST_COMPLETED 差异
  登记 P-25（D-03）。
- **I-27** `max_concurrency` 上限违例 == 0（Semaphore cap · 缺省 `min(32, cpu+4)` 沿
  `_resolve_cap`）（D-02）。
- **I-28** 零残留：超时/取消/异常路径后残留 writes == 0 · 悬挂 task == 0 · 未 await
  协程 == 0（SC-003 / SC-004 · 每用例 loop 巡检）。

## 8. 条件边（B8F1 余量）

- **I-29** 同步路径 `path` 三形态可用：普通 callable / 同步鸭子 `Runnable`（具
  `.invoke` · 零 langchain import）/（async 路径）async callable；
- **I-30** async 路径判别序：`.ainvoke` 优先 await → async callable / awaitable 返回
  await → 同步 callable 直调（事件循环内 · FR-003）；双参注入沿 `_accepts_config`
  规则；
- **I-31** 返回值解析（`path_map` / 序列 / `END` / `Send` / 未知目标显式失败）·
  fresh 读 · 每边一次求值与 B8F1 判据零弱化（D-18）。

## 9. 子图 / 跨层 / fan-out（W4 / B9F1 / B10F1 / GAP-3）

- **I-32** async 子图两形态与同步逐项等价（ns / saver 继承 / 输出过滤 / stream 扇出 /
  resume 种子 / 冒泡写回）（D-14）；
- **I-33** `Command.PARENT` async claim/delivery 等价（claim 判据 / 父 ns 改写 /
  checkpoint 父层归属）（D-15）；
- **I-34** 跨层 `resume` map：bundle 分发 / 种子 map / `task_key` 回填 /
  `_pending_interrupts` 计数一致（不另造第二套机制）（D-16）；
- **I-35** async fan-out：N 并发 / 顺序 / 错误 / 中断等价 · 描述符 5 必需键 + 可选
  `producer_node` 同一导出公式 · `stream(mode="tasks")` 不内联描述符（D-17）。

## 10. 上下文 / 可观测（L5 边界）

- **I-36** contextvars 运行级 8 项（run_id / thread_id / context / store / stream
  writer / ExecutionInfo / ns / 子图收集器）任务间正确传递；任务级 scratchpad 隔离
  且父循环可读（D-20）；
- **I-37** span / `TraceRecord` / `trace_policy` async 路径同构（run_id/thread_id/
  父子关联保持）；同步回调 / 存储不改型（零 async OTLP · X-05）。

## 11. 红线（全组 MUST · 恒绿守卫）

- **I-38** 同步面零破坏（F-1…F-14 · data-model §5）；`dependencies == []`；零出站；
  `target.py` diff == 0；G1–G30 全绿（D-22 + 全量回归对照 Green Baseline 3922/21）。