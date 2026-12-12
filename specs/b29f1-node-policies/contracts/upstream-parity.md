# Upstream Parity: B29F1 · 节点策略

**上游版本**: `langgraph` **1.2.11**（`.venv` 实装 · 锚点 2026-12-12 三度核实 ·
clarify 轮探针 + plan 轮勘察 Q-1…Q-16 · 原则 XI：行为断言 MUST 有实测支撑）

> 本表是 spec「Upstream Parity」节的**契约级副本**（附 plan 接线引用 R-x）；两处
> MUST 保持三态标注逐字一致（宪法 v1.12.0）。完整理由列见 spec.md 同节。

## §1 语义点对照（P-01…P-36）

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径（plan 接线） | 关系 |
|---|---|---|---|---|
| P-01 | `RetryPolicy` 六字段缺省逐字 | `types.py:418-437`（NamedTuple） | 契约层加性 · 同名同序同缺省同形态（R-8） | SAME |
| P-02 | 尝试计数含首次（`attempts` 只计失败） | `pregel/_retry.py:658-662` | `_retry.py` 引擎同构（R-2） | SAME |
| P-03 | 退避 = `min(max_interval, initial × factor^(n-1))` | `_retry.py:663-668` | 同款公式（data-model §3 `Backoff`） | SAME |
| P-04 | jitter = **加性** `uniform(0,1)` 怪癖 | `_retry.py:671-673` | 照抄含怪癖（R-2 · seam 注入消随机面） | SAME |
| P-05 | `retry_on` 三形态 + 非法 `TypeError` 文案逐字 | `_retry.py:841-856` | `should_retry_on` 同构（R-2） | SAME |
| P-06 | 多策略首中即停 + 单策略归一 1-元组 | `_retry.py:648-656` · `_read.py:190-193` | 搬运层归一 tuple（R-1） | SAME |
| P-07 | 不可重试/无策略 ⇒ 立即透传不包装 | `_retry.py:644-645,654-655` | 同款（R-2） | SAME |
| P-08 | `default_retry_on` 判定面（**硬 import httpx/requests**） | `_internal/_retry.py:1-28` | 判定面同款 · 零依赖鸭子降级（R-8） | DIFF → **X-01** |
| P-09 | interrupt（`GraphBubbleUp`）绕过重试 | `_retry.py:632-633` · 文档 `:422-426` | `GraphInterrupt` 直通 + `_worker` catch 序（R-2/R-3） | SAME |
| P-10 | `CachePolicy` 载体（`key_func`/`ttl`） | `types.py:521-530` | 契约层加性同款（R-8） | SAME |
| P-11 | `default_cache_key` = pickle protocol 5 + `_freeze` | `_internal/_cache.py:7-31` | `contracts/_cache_key.py` 逐字（R-4） | SAME |
| P-12 | 缓存键两级派生（xxh3_128 摘要 + 命名空间） | `_algo.py:668-685` · `types.py:655-663` | blake2b-128 同形态摘要 + 节点名命名空间（非用户可见面 · R-4） | SAME |
| P-13 | 命中 ⇒ 零节点执行 · 重放 writes；写侧 = 任务成功 | `_loop.py:1549-1561,1613-1626` | `_inner` 缓存检查 + 成功后端写入（R-4） | SAME |
| P-14 | **后端必需**（无 `BaseCache` ⇒ 不生效） | `main.py:739,821,2599-2601` · `_loop.py:1549-1551` | 缺省进程内后端 ⇒ 生效（候选 ② 裁决 A · R-4） | DIFF → **X-02** |
| P-15 | handler 注册（`__error_handler__{node}` · 冲突 `ValueError`） | `state.py:866-880` | add_node 时同步建隐藏记录（R-3） | SAME |
| P-16 | 路由查表 · handler 不自路由 | `_runner.py:147-174` | `error_handler_node` 恒 None 对 handler（R-3） | SAME |
| P-17 | **固定组合顺序**（任何异常 → retry → 耗尽后 handler） | 文档 `:17` 逐字 · `_runner.py:204-231` | ③″ 相位（R-3 · I-6） | SAME |
| P-18 | `NodeError` 载体 + 类型注解注入 | `errors.py:148-166` · `_algo.py:1236-1238` | types.py 载体 + contextvar/签名注入（R-3/R-8） | SAME |
| P-19 | handler 自身经过 retry/timeout | `_runner.py:303-308` · 文档 `:553-558` | ③″ 第二批同引擎（R-3） | SAME |
| P-20 | handler 失败冒泡 · 每节点至多一 handler | 文档 `:675-676` | 轮错误替换（R-3 · I-7） | SAME |
| P-21 | 超时三形态归一 + ≤0 `ValueError` + 非法 `refresh_on` | `types.py:439-448,482-513`（**调用时机** `state.py:776,334`） | `TimeoutPolicy.coerce` 已冻结直接消费 · 时机同款（R-5） | SAME |
| P-22 | **sync + timeout ⇒ compile `ValueError` 拒绝**（文案逐字） | `main.py:933-936` · `_utils.py:135-137` · `_internal/_timeout.py:7-27` · 文档 `:174-176,674` | `_validate_timeouts` 拒绝（候选 ④ 裁决 A · R-5） | SAME |
| P-23 | `NodeTimeoutError` 家族（六字段 · 不继承内置 `TimeoutError`） | `errors.py:190-230` · 抛点 `_retry.py:496` | 契约载体对位（本 feature 不抛 · 强制 = B30F1 · R-5） | SAME（载体面） |
| P-24 | 超时×重试组合（时钟重置 + writes 清除） | 文档 `:192,273` · `_retry.py` 循环体 | 语义登记（writes 清除 = 自然满足 · R-2/R-5） | SAME |
| P-25 | `Send.timeout` 优先级（Send > 节点 · 省略 ⇒ 节点） | `types.py:720-722` docstring · 文档 `:286-300` | `EffectiveTimeout` 解析结构对位（R-5 · GAP-1 销账） | SAME |
| P-26 | Send.timeout 落 sync ⇒ 运行期安全网 `ValueError` | `_retry.py:580-583` | `task_timeouts` + `_inner` 安全网（R-5 · 先于重试） | SAME |
| P-27 | `TracePolicy` 载体（自身 run 记录 · 原始值 · 非脱敏） | `types.py:533-560` | 契约加性 + payload 后处理（R-7/R-8） | SAME |
| P-28 | trace 挂钩点（节点自身 run 记录组合层） | `_read.py:230-245` | `build_trace_payload` 消费点变换（B18F1 只读边界 · R-7） | SAME |
| P-29 | `omit_payload` 辅助 | `types.py:561-569` | 随交付（契约加性 · R-8） | SAME |
| P-30 | `input_schema` ⇒ `input_channels` 收窄 | `state.py:1516-1518,1531-1535` | `subscribes` 既有管道启用（R-6） | SAME |
| P-31 | mapper（`__root__` ⇒ None · pydantic/dataclass ⇒ `schema(**input)`） | `state.py:1732-1745` | `_wrap_node_action` 折入 + `_is_coercible_schema` 复用（R-6 · B4F1 承接） | SAME |
| P-32 | `set_node_defaults`（compile 应用 · per-node 优先 · 矩阵 · 不继承子图） | `state.py:272-335,1288-1343` · 文档 `:468-481,549-562` | 桩退役实装（R-9 · I-14） | SAME |
| P-33 | `add_sequence`（组合 + 推断 + 失败文案逐字） | `state.py:1032-1077,124-128` | 桩退役逐字搬运（R-9 · I-15） | SAME |
| P-34 | `add_node` 完整签名（六关键字 + `DeprecatedKwargs`） | `state.py:667-682,762-775` | 六关键字 + 别名映射照抄 + 未知键 STRICTER（R-9 · S-01） | SAME（关键字形态） |
| P-35 | graceful shutdown（`RunControl`/`GraphDrained`） | 文档 `:588-670` | COMPAT 行未列 ⇒ 不交付 · 归属待核对 | DIFF → **X-04** |
| P-36 | `node_attempt` 推进 + `node_first_attempt_time` 恒定 | `_retry.py:585-612` · 文档 `:113-148` | `on_attempt` 重绑（L-3 销账 · R-2 · I-19） | SAME |

**偏离登记**: X-01 / X-02 / X-04（+ X-03 留档未启用）——全部见 spec 偏离登记表与
contracts/node-policy-contract.md §5（三态标注逐字一致 · 宪法 v1.12.0）。

## §2 结构差异说明（内部接线 · 非语义偏离）

| freegraph 结构 | 上游对应物 | 说明 |
|---|---|---|
| `_run_round` 5-元组 + 平行数组（无任务类） | `PregelExecutableTask` | 策略骑 `NodeSpec` / `task_timeouts`（Q-1 · R-1/R-5） |
| 相位 ③″ handler 批 | `schedule_error_handler` + runner 再提交 | 同轮内独立任务语义对位（R-3） |
| `_inner` 重试循环 | `run_with_retry` 包裹 `proc.invoke` | 同窗口（任务执行内 · 提交门前）（R-2） |
| `_node_cache`（进程内 · 引用存储） | `BaseCache`/`InMemoryCache`（serde） | 可观测面照抄 · 序列化面归 B7F2（R-4 · KR-5） |
| payload 二键后处理 | `RunnableSeq(trace_inputs=, trace_outputs=)` | 挂钩点映射（B18F1 只读边界）（R-7） |
| `subscribes` 收窄 + mapper 折入 run | `input_channels` + `mapper` | 单管道对位（R-6） |

## §3 待探针清单（tasks 轮钉死 · 不静默）

| # | 探针 | 初查证据 | 承载 |
|---|---|---|---|
| KR-6 | 隐藏 handler 节点导出面（get_graph/mermaid 是否显示） | 上游 `get_graph` 不过滤 is_error_handler（`main.py:845-870` 全量传 draw_graph） | 差分 D-25 抽样 + manual-verification 登记 |
| E-b | resume-safe failures：handler 与 checkpoint 交互 | 上游文档 `:416-420`（失败溯源入 checkpoint） | tasks 轮探针 + 登记 |
| E-c | 节点体自抛 `asyncio.CancelledError`（sync 现状） | 上游转 `NodeCancelledError` 属 async 路径（`_retry.py:637-640`） | 显式登记（B30F1 对位） |
| E-g | 重试/handler 不消耗 recursion_limit step | 上游同轮内执行 | 探针 + 登记 |
