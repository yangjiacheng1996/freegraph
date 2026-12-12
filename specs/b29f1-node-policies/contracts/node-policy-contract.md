# Contract: 节点策略（B29F1 · retry / cache / error_handler / timeout / trace / input_schema）

<!-- authority: spec=b29f1-node-policies -->

**状态**: plan 轮契约草案（供 `/speckit.tasks` 与实现轮承接 · 负向守卫先行 · TDD）
**接线方式**: research R-1…R-12（三层平铺字段 · `_inner` 重试循环 · ③″ handler 批 ·
缺省进程内缓存 · 超时拒绝语义）
**判据来源**: 上游 `langgraph` 1.2.11 实测（spec clarify 轮探针 + research Q-1…Q-16）
+ spec FR-001…FR-012 / SC-001…SC-010 / D-01…D-26 条目

---

## §1 不变量（逐条可断言 · 实现前先行落地为红测试）

| # | 不变量 | 可判定方式 | 来源 |
|---|---|---|---|
| **I-1** | 重试成功路径：节点配 `retry_policy` 且前 K 次失败（K < `max_attempts`）第 K+1 次成功 ⇒ 节点体共执行 K+1 次（**计数含首次**）· 最终状态成功 · 异常不透出 | 执行计数 + 最终状态断言（seam 注入下）· 上游双跑 | FR-001 · D-01 |
| **I-2** | 重试耗尽 ⇒ 透传：持续失败至 `attempts >= max_attempts` ⇒ **原异常对象**透传（类型/消息不包装 · 不加 note 改写）· 无 handler ⇒ 冒泡为轮错误 | `pytest.raises` 同一性断言（`is` 比较）· 上游双跑 | FR-001 · D-02 |
| **I-3** | 不可重试 / 无策略 ⇒ 首败立即透传：排除清单异常（或 `retry_on` 判否）⇒ **零重试发生**（执行计数 == 1）· 无 `retry_policy` ⇒ 同 | 计数断言 · 上游双跑 | FR-001 · D-04 |
| **I-4** | `retry_on` 三形态判定：异常子类 ⇒ isinstance · 序列 ⇒ isinstance 元组 · callable ⇒ 调用；非法形态（非类/非序列/非 callable）⇒ `TypeError` 文案逐字 "retry_on must be an Exception class, a list or tuple of Exception classes, or a callable" | 判定矩阵断言 + 文案断言 · 上游双跑（`_retry.py:841-856`） | FR-001 · D-05 |
| **I-5** | 多策略首中即停：`Sequence[RetryPolicy]` 按序取首个 `retry_on` 命中者的退避/耗尽参数；单 `RetryPolicy` 归一为 1-元组 | 生效策略参数断言 · 上游双跑（`_retry.py:648-656` · `_read.py:190-193`） | FR-001 · D-06 |
| **I-6** | **固定组合顺序**：任何异常（含安全网 `ValueError` 面）⇒ 重试判定 ⇒ **耗尽后** handler 才运行（无 retry_policy ⇒ 立即）；事件序 == [尝试×N, handler] 逐字（文档 `:17`）· handler 收 `NodeError(node=失败节点名, error=原异常)` | 事件序断言（双侧同 patch）· 上游双跑 | FR-003 · D-07 |
| **I-7** | handler 语义：不自路由（handler 节点失败 ⇒ 原样冒泡无二次路由）· handler 失败 ⇒ **该异常成为轮错误**（原异常留 PregelTask.error 不参与 `_first_error`）· handler 自身经过重试（缺省 retry 继承生效）· handler 可返回 `Command`（update+goto 复用 B9F1） | 冒泡断言 + 错误同一性 + handler 计数 · 上游双跑（`_runner.py:171-174,303-308` · 文档 `:675-676`） | FR-003 · D-08/D-09 |
| **I-8** | 中断旁路：节点内 `interrupt()`（`GraphInterrupt`）⇒ 零重试 · 零 handler · 图照常暂停（resume 语义按 B10F1 既有契约） | 暂停断言 + handler 计数 == 0 · 上游双跑（文档 `:422-426`） | FR-001/003 · D-10 |
| **I-9** | 超时 coerce 时机与拒绝：`add_node(timeout=...)` / `set_node_defaults(timeout=...)` **调用时** ≤0 ⇒ `ValueError` 文案逐字 "{field} must be greater than 0"；任一节点 timeout 非 None ⇒ **`compile()` 时** `ValueError` 文案逐字 "Node timeouts are only supported for async nodes because sync Python execution cannot be safely cancelled in-process. Node {name!r} is sync."；⚠️ **实施轮修订登记（2026-12-12 · 上游探针订正 · 拆分而不删）**：原文「compile/validate 时（双入口同拒）」经探针实测订正 —— 上游 `StateGraph.validate()` **不拒绝**（timeout 检查属 compile 路径 `Pregel.validate` · `main.py:933-936`）⇒ freegraph 同款：**compile() 拒绝 · validate() 不拒绝**（同构登记） | 文案断言 + 时机断言 + validate-不拒绝断言 · 上游双跑（`state.py:776,334` · `_internal/_timeout.py:7-27` · 2026-12-12 探针） | FR-004 · D-11/D-12 |
| **I-10** | Send.timeout（GAP-1）：生效解析 = Send > 节点（省略 ⇒ 节点）；fan-out 任务生效 timeout 非 None ⇒ `_inner` **安全网 `ValueError`**（文案逐字 · 先于重试循环）· 描述符五键 + `timeout` 键恒在零变化 | 安全网断言 + 描述符形状断言 · 上游双跑（`_retry.py:580-583` · 文档 `:300`） | FR-004 · D-13/D-24 |
| **I-11** | 缓存三态：同输入第二次 ⇒ **节点体零执行** + writes 重放 + 最终状态一致（命中）；异输入 ⇒ 执行 + 写入（未命中）；ttl 过期 ⇒ 重新执行 | 执行计数三态断言 · 上游双跑（上游侧显式注入 `InMemoryCache` 基准） | FR-002 · D-14 |
| **I-12** | 缓存键派生：同输入同键 / 异输入异键 / 键序面怪癖逐字（`_freeze` Hashable 类级判定 ⇒ positional dict 序敏感 · kwargs / 直接冻结序无关 · 实测与上游逐字节一致）/ 自定义 `key_func` 生效 / 跨节点不串键（命名空间含节点名）/ 命中前提 = 无既有 writes（结构性） | 键派生 + 行为断言 · 上游双跑（`_internal/_cache.py:7-31` · `_algo.py:668-685`） | FR-002 · D-15 |
| **I-13** | 缓存 × handler 边界：`set_node_defaults(cache_policy=...)` **不适用**于 handler 节点（handler 每次执行零缓存）；handler 节点 B29F1 永不缓存（`cache_policy` 恒 None） | handler 执行计数断言 · 上游双跑（`state.py:1326-1333`） | FR-002/007 · D-16 |
| **I-14** | `set_node_defaults`：per-node 恒优先 · **compile 时应用**（与调用顺序无关）· 适用矩阵四行逐字（retry/timeout ⇒ 全部节点含 handler · cache/error_handler ⇒ 仅普通节点）· 缺省 handler 共享节点 `__default_error_handler__`（冲突文案逐字） | 矩阵逐行断言 · 上游双跑（`state.py:1288-1343` · 文档 `:468-481,553-558`） | FR-007 · D-17/D-18 |
| **I-15** | `add_sequence`：顺序组合 + 顺序边 + 链式 · 名字推断（`__name__` → 类名 → `TypeError "Unsupported node type: …"`）· 空 ⇒ `ValueError("Sequence requires at least one node.")` · 重名（含既有）⇒ `ValueError("Node names must be unique: …")` 文案逐字 | 文案 + 拓扑断言 · 上游双跑（`state.py:1032-1077,124-128`） | FR-008 · D-19/D-20 |
| **I-16** | `add_node` 六关键字：上游形状调用**零 `TypeError`** · 废弃别名 `retry=`/`input=` ⇒ deprecation warning + 映射（仅当正关键字 None）· 未知关键字 ⇒ 显式 `TypeError`（STRICTER 登记）· 签名快照更新 | 签名 + 告警捕获断言 · 上游双跑（`state.py:667-682,762-775`） | FR-009 · D-21 |
| **I-17** | `input_schema` 收窄：节点只收到 schema 键集（∩ 有值通道）· mapper：pydantic/dataclass ⇒ **模型实例**（`schema(**input)`）· TypedDict/其余 ⇒ dict · **无 schema 形态特判分支**（`parse_state_schema` 通用判据 · `__root__` 不实现 = B4F1 Q6） | 入参形态断言 + 代码走查 · 上游双跑（`state.py:1516-1524,1732-1745`） | FR-006 · D-22 |
| **I-18** | `trace_policy`：仅该节点自身 payload 的 `input_state`/`output_state` **值**被变换 · 运行期实值不变 · 键集不变 · 根/其它任务记录不变 · **无 policy ⇒ 字节级一致**（B18F1 守卫）· `omit_payload` 返回 `{}` | payload 内容断言 + 零回归断言 · 上游语义对位（`types.py:533-569` · `_read.py:230-245`） | FR-005 · D-23 |
| **I-19** | `node_attempt` 可观测性：随重试推进（1-indexed · attempt n 时节点内读到 n）· `node_first_attempt_time` 跨重试恒定（float · **无 retry_policy 亦填**） | 节点内读取断言 · 上游双跑（`_retry.py:585-612` · 文档 `:113-148`） | FR-001 · D-26 |
| **I-20** | 冻结面负向清单（data-model §4 F-1…F-12）逐项不变：`runtime.__all__`==32 / 门面==10 / `TimeoutPolicy` 形状 / `Send.timeout` 字段 / B7F1 §5.4 抽样 / B18F1 payload 键集 / `NodeSpec` 位置签名 / defer 门抽样 / checkpointer 载荷 / 持面（注记后 13） | 逐项负向断言（先行 · 恒绿守卫） | FR-011 |

---

## §2 判定式

见 [data-model.md](../data-model.md) §3（`Retryable` / `Backoff` / `SleepTime` /
`GiveUp` / `CacheKey` / `Hit` / `Store` / `EffectiveTimeout` / `SafetyNet` /
`RejectAtCompile` / `RouteToHandler` / `HandlerInput` / `NodeError` /
`ApplyDefault`）——**实现唯一口径 · 禁止第二套谓词**。

---

## §3 相位 ③″（handler 批）定义（新增相位的契约边界）

* **位置**：相位 ③（`run_tasks_concurrently` 返回）之后、PregelTask 快照
  （`superstep.py:1719-1741`）之前 —— 即**任何调度器/通道变更之前**（F-1 轮次
  原子性结构保证）；
* **触发判据**：`RouteToHandler(task)`（§1 I-6/I-7 · data-model §3）；
* **构造**：handler 任务 = `(顺延 task_id, handler 节点名, handler 节点名,
  handler NodeSpec, 失败任务 node_input)` + `NodeError` contextvar 绑定 +
  `task_timeouts` 平行数组同步顺延；
* **执行**：第二批 `run_tasks_concurrently`（handler 之间并发 · handler 自身经
  重试引擎 · 生效策略 = handler NodeSpec 的 retry_policy（含 defaults 继承））；
* **结果合并**：handler 成功 ⇒ `handled += {失败 task_id}`（`_first_error` 排除 ·
  ⑥ 不重抛）· handler writes/gotos 入正常提交路径；handler 失败 ⇒ 轮错误 =
  handler 异常（替换 · 原异常不参与选择）；
* **兄弟任务存续**（⚠️ **实施轮修订登记 · 2026-12-13 · 发起者拍板选项 A ·
  拆分而不删**）：handler **可达**（`error_handler_node` 非 `None`）失败的
  error **不取消**排队兄弟（`run_tasks_concurrently(routable_task_ids=…)`
  加性豁免面）⇒ 兄弟照常执行 + writes 落库 —— 上游同款（`_runner.py:330-333`
  `_should_stop_others` 仅对**未处理**失败停止 · Q-19 实测）。**未处理**失败
  ⇒ 取消排队兄弟语义**不变**（FR-009 · 裁定 22）。⚠️ 上游 executor 收尾
  **无条件重抛**原始异常为上游缺陷（**X-06** · Q-18 实测 · freegraph
  **不复现** —— 复现即违背本条「⑥ 不重抛」）；
* **三入口一致**：`run_graph` / `run_super_step(s)` / stream（`_stream_tick`）共用
  `_run_round` 单点 ⇒ ③″ 自动一致（B28F1 R-5 先例同款核对）。

---

## §4 公开面变更（加性 · 门禁同批）

* **契约层 31 → 38**：`RetryPolicy` / `default_retry_on` / `CachePolicy` /
  `TracePolicy` / `omit_payload` / `NodeError`（types.py）+ `NodeTimeoutError`
  （errors.py）+ `default_cache_key`（`_cache_key.py` **私有 · 不计数**）；
* **`add_node` 签名**：+`input_schema` / +`retry_policy` / +`cache_policy` /
  +`error_handler` / +`timeout` / +`trace_policy`（kw-only · 既有三关键字保留）；
  API 快照再生（`--update-api-snapshot`）；
* **`set_node_defaults` / `add_sequence`**：桩退役（签名 = 上游形状 ·
  `set_node_defaults(*, retry_policy, cache_policy, error_handler, timeout)`）；
* **`run_graph` / `_run_single_step` 等 L2 入口**：+`node_cache` kw 参数（缺省
  `None` · L2 内部面 · 不进 `__all__` 判据）；
* **不变面**：门面 10 · `runtime.__all__` 32 · `TimeoutPolicy` / `Send` 形状 ·
  checkpointer 协议 · stream 事件键集。

---

## §5 STRICTER / DIFF 登记（与 spec 偏离登记三态一致 · 原则 XI v1.12.0）

| # | 关系 | 判据 | 处置 |
|---|---|---|---|
| X-01 | DIFF（自研区 ①） | `default_retry_on` 上游硬 import httpx/requests（缺库 ⇒ `ImportError`）vs freegraph 鸭子降级（缺库不炸 · 装库一致） | spec 偏离登记在案 · 差分环境装库 ⇒ 判定面 SAME |
| X-02 | DIFF（自研区 ②） | 上游「无后端 ⇒ `cache_policy` 静默不生效」vs freegraph「缺省进程内后端 ⇒ 生效」 | B7F2 `compile(cache=)` 接管时同批注记（拆分而不删） |
| X-03 | 留档未启用 | 线程看门狗强制触发（候选 ④=B）——不符自研区四类 ⇒ 未采纳 | 论证留档 research/Clarifications · 发起者复议可重开 |
| X-04 | 能力边界 | graceful shutdown（`RunControl`/`GraphDrained`）上游有 · COMPAT 行未列 ⇒ 不交付 | 归属待核对（COMPAT 维护轮）· 不吸收不漏登 |
| S-01 | STRICTER | `add_node` 未知关键字 ⇒ 显式 `TypeError`（上游运行期静默忽略 · 类型检查面拒绝） | freegraph「非法输入显式失败」基线 + 原则 XI 失败信号可更严 |
| S-02 | **SAME**（2026-12-12 analyze 轮订正 · 原标 STRICTER 有误 · 拆分而不删） | 超时 coerce 时机 = `add_node`/`set_node_defaults` **调用时**（上游同款 `state.py:776,334`）· compile 拒绝（上游 `Pregel.validate` 同款 `main.py:933-936` · ⚠️ 2026-12-12 探针订正：上游 builder 级 `validate()` **不拒绝** · freegraph 同款不接）—— 行为面 **SAME**（非更严 · 对应 spec P-21/P-22 SAME · 三态标注一致） | I-9 断言承载（compile 拒绝 + validate-不拒绝） |

> 三态一致性核对：spec 对照表 DIFF 行（P-08/P-14/P-35）↔ X-01/X-02/X-04 一一对应；
> P-22/P-26/P-36 已裁决翻 SAME（X-03 留档）；STRICTER 仅 S-01（失败信号面 ·
> 行为面零偏离 · S-02 经 2026-12-12 analyze 轮订正为 SAME）；
