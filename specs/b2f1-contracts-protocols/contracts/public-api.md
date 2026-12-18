<!-- authority: yes -->

# 公开 API 冻结契约（public-api.md）

**功能块**: B2F1 · 5 个协议 + 5 个纯数据类 · **Date**: 2026-11-06
**权威来源**: [spec.md](../spec.md)（FR-001…FR-017 + **13** 条澄清决策）·
[research.md](../research.md)（D-01…D-20）· [data-model.md](../data-model.md)
**契约性质**: **冻结面** —— 本文件列出的符号名、字段名、字段类型、方法集、语义
一经落地，后续 30 个 feature 全部引用；改名成本极高

> **📌 取代声明**：本文件**取代**
> `specs/b1f1-contracts-core/contracts/public-api.md` —— 后者作为 **B1F1 的历史快照**保留
> （其 8 符号清单与类型冻结记录**逐字不改**），但**不再是公开符号面的权威**。
> 仓库内自称权威的公开符号清单文件**恰为 1 个**（门禁 **G12** 断言）。

---

## 0. 公开符号面

```python
from freegraph.contracts import (
    # ── B1F1 已冻结的 8 个（历史快照见 b1f1-contracts-core/contracts/public-api.md）──
    StateDict,             # 状态字典（类型别名）
    Command,               # 命令原语
    StateSnapshot,         # 状态快照
    RunConfig,             # 运行配置
    FreegraphError,        # 内核异常基类
    InvalidUpdateError,    # ├ 节点返回了 schema 中不存在的 key
    GraphRecursionError,   # ├ 递归超限
    GraphInterrupt,        # └ 节点主动中断

    # ── B2F1 / B11F1 新增的 12 个（含 Send + B1F1 2026-12-03 的 TimeoutPolicy）──
    NodeFunc,              # 节点函数协议（Callable[[StateDict], StateDict | Command | list[Command | StateDict] | None]）
    Checkpointer,          # 检查点协议（13 方法 · 2026-12-04 增量：8 + 5 · 见 §1.1）
    TraceSink,             # 可观测接收端协议（3 方法）
    Store,                 # 长期存储协议（6 方法 · 实现归 B31F1（v1））
    CompiledGraph,         # 编译产物协议（6 方法）
    Graph,                 # 图结构
    Node,                  # 图节点元素
    Edge,                  # 边元素
    Span,                  # 可观测事件载体
    TraceQuery,            # trace 查询请求（C27 数据面）
    Send,                  # 动态 fan-out 载荷（目标节点 + 自定义入参）—— B11F1
    TimeoutPolicy,         # 超时策略（Send.timeout 的载体）—— B1F1 2026-12-03

    # ── B8F2 新增的 1 个 ──
    StreamWriter,          # 流写入器（Callable[[Any], None]）—— B8F2

    # ── B12F1 上游对齐新增的 2 个（P3 · 上游同款）──
    Interrupt,             # 中断信息（.value / .id）—— C17 的类型载体
    PregelTask,            # 一个任务的定格

    # ── B2F2 增量（2026-12-06）新增的 4 个（G7 23 → 27 · R2 裁决 · 发起者当场追认）──
    Message,               # 消息载体鸭子协议（只声明 id: str | None · 增量 Q1 / D-24）
    MessagesState,         # 预置消息 schema（C1 预置样例 · 上游 graph/message.py:372-373 同款 · D-27）
    RemoveMessage,         # 删除语义载体（单字段 id · 上游对位 langchain_core.messages.modifier · D-25）
    REMOVE_ALL_MESSAGES,   # 全删 sentinel（上游 graph/message.py:38 逐字 "__remove_all__" · D-26）
    # （add_messages 定义于 contracts/message.py 同模块但**公开出口仅门面** ·
    #  **不进本清单** ⇒ G7 保持 27 · R2 · 见 harness/verification/B2F2/manual-verification.md §7.2）

    # ── B7F3 增量（2026-12-09）新增的 2 个（G7 27 → 29 · 裁定 20 ① · DD-13 钉死 · 只增不改）──
    Runtime,               # 节点签名注入载体（5 访问器 · X-7：heartbeat/server_info/control 不交付）
    ExecutionInfo,         # 只读运行现场信息（七字段同名 · DD-16 载体映射）

    # ── B8F2 增量（2026-12-10）新增的 1 个（G7 29 → 30 · 裁定 14 · T-8 · 只增不改）──
    GraphRunStream,        # stream_events(version="v3") 的返回投影（上游 langgraph.stream.run_stream 同款命名 · X-7）

    # ── B16F1 增量（2026-12-11）新增的 1 个（G7 30 → 31 · Q2=A · T-1 · 只增不改）──
    StateUpdate,           # bulk_update_state 内层条目（上游 langgraph.types.StateUpdate 同款 NamedTuple · types.py:631-634）

    # ── B29F1 增量（2026-12-12）新增的 7 个（G7 31 → 38 · 节点策略载体 · 只增不改）──
    RetryPolicy,           # 重试策略载体（上游 langgraph.types.RetryPolicy 同款 NamedTuple · types.py:418-437 六字段缺省逐字）
    default_retry_on,      # 缺省重试判定（上游 _internal/_retry.py:1-28 对位 · X-01 零依赖鸭子降级）
    CachePolicy,           # 缓存策略载体（上游 types.py:521-530 对位 · key_func/ttl）
    TracePolicy,           # trace 策略载体（上游 types.py:533-560 对位 · 只变换自身 run 记录 · 非脱敏）
    omit_payload,          # TracePolicy 辅助（上游 types.py:561-569 对位 · 记录空载荷）
    NodeError,             # 失败上下文载体（上游 errors.py:148-166 对位 · frozen dataclass node/error）
    NodeTimeoutError,      # 节点超时异常（上游 errors.py:190-237 对位 · 不继承内置 TimeoutError 怪癖照抄 · 本 feature 交付不抛）

    # ── B31F1 增量（2026-12-13）新增的 11 个（G7 38 → 49 · Store 载体 · 上游 store/base 对位 · 只增不改）──
    Item,                  # 存储条目（上游 store/base/__init__.py:51-116 对位 · 五字段 + slots + eq/hash/dict/repr 逐字）
    SearchItem,            # 检索条目（上游 :118-160 对位 · score 槽 · 位置签名对位）
    GetOp,                 # batch 取项 op（上游 :157-199 对位 · namespace/key/refresh_ttl=True）
    SearchOp,              # batch 检索 op（上游 :203-306 对位 · 六字段缺省逐字）
    PutOp,                 # batch 写入 op（上游 :431-535 对位 · value 无缺省复核 · index/ttl）
    ListNamespacesOp,      # batch 列命名空间 op（上游 :368-428 对位）
    MatchCondition,        # 命名空间匹配条件（上游 :324-364 对位 · prefix/suffix + "*" 通配）
    Op,                    # batch 操作联合（上游 :537 逐字）
    Result,                # batch 结果联合（上游 :538 逐字）
    IndexConfig,           # 向量索引配置（上游 :578-671 对位 · embed = 鸭子 callable · X-01）
    InvalidNamespaceError, # 非法命名空间异常（上游 :540-541 对位 · 继承族逐字 ValueError · 不进 FreegraphError 家族）
    # ── B27F1 增量（2026-12-15）新增的 1 个（G7 49 → 50 · PARENT 载体 · 上游 errors.py:129 对位 · 只增不改 · 追认逐条列明）──
    ParentCommand,         # PARENT 命令载体（上游 errors.py:129 对位 · 结构 DIFF ②：⊂ FreegraphError · 载体级语义 Q1 = A · 投递归步 23 B9F1）
    # ── B30F1 增量（2026-12-18）新增的 2 个（G7 50 → 52 · async 全套 · 上游同名对位 · 只增不改）──
    AsyncGraphRunStream,   # astream_events(v3) 异步投影（上游 stream/run_stream.py:320 同名对位 · X-06 结构 · 门面不转出）
    NodeCancelledError,    # 节点自抛 CancelledError 载体（上游 errors.py:168 对位 · ⊂ FreegraphError · 门面不转出）
)
```

**恰好 38 个**。不多、不少：

> ⚠️ **2026-12-11 订正（B16F1 增量 · Q2=A · T-1 · 拆分而不删）**：B16F1 增量新增
> **`StateUpdate`**（`bulk_update_state` 的内层条目载体 · 上游 `langgraph 1.2.11` ·
> `types.py:631-634` 同款 `NamedTuple` · 门面**不**转出 ⇒ 门面 10 不变）
> ⇒ **公开符号面由 30 扩为 31**。本节是**唯一手工维护点**；新符号归「B16F1 增量」桶
> （清单驱动 ⇒ `test_architecture.py` 的 §0 解析器按注释前缀归桶）。**只增**，不删不改名
> 既有 30 个。追认并入 B16F1 增量轮追认包（`harness/verification/B16F1/manual-verification.md` 增量节 · T-1）。
> （**原文「恰好 30 个」为 2026-12-10 B8F2 增量时点值 · 拆分而不删。**）

> ⚠️ **2026-12-12 订正（B29F1 增量 · 拆分而不删）**：B29F1 增量新增节点策略载体
> **7 个**（`RetryPolicy` / `default_retry_on` / `CachePolicy` / `TracePolicy` /
> `omit_payload` / `NodeError` / `NodeTimeoutError` · 上游 `langgraph 1.2.11` ·
> types / errors 对位 · 门面**不**转出 ⇒ 门面 10 不变）⇒ **公开符号面由 31 扩为 38**。
> 新符号归「B29F1 增量」桶（清单驱动 ⇒ `test_architecture.py` 的 §0 解析器按注释前缀归桶）。
> **只增**，不删不改名既有 31 个。私有面登记：`DeprecatedNodeKwargWarning`
> （types.py · 不进 `__all__` · `GraphRunStreamBetaWarning` 先例）与
> `default_cache_key` / `_freeze`（`_cache_key.py` 私有模块 · 不进 `__all__` ·
> 上游 `_internal` 面对位）。spec：`specs/b29f1-node-policies/`。
> （**原文「恰好 31 个」为 2026-12-11 B16F1 增量时点值 · 拆分而不删。**）

> ⚠️ **2026-12-10 订正（B8F2 增量 · 发起者批准「大胆地破面」· 裁定 14 / T-8）**：B8F2 增量新增
> **`GraphRunStream`**（`stream_events(version="v3")` 的返回投影 · 上游
> `langgraph.stream.run_stream.GraphRunStream` 同款命名 · 门面**不**转出 ⇒ 门面 10 不变）
> ⇒ **公开符号面由 29 扩为 30**。本节是**唯一手工维护点**；新符号归「B8F2 增量」桶
> （清单驱动 ⇒ `test_architecture.py` 的 §0 解析器按注释前缀归桶）。**只增**，不删不改名
> 既有 29 个。beta 警告类型 `GraphRunStreamBetaWarning` **私有**（**不进**本清单）。
> 追认并入 B8F2 增量轮追认包（`harness/verification/B8F2/manual-verification.md` 增量节）。
> （**原文「恰好 29 个」为 2026-12-09 B7F3 增量时点值 · 拆分而不删。**）

> ⚠️ **2026-12-09 订正（B7F3 增量 · 发起者批准 · 裁定 20 ① / DD-13）**：B7F3 增量新增
> **`Runtime` / `ExecutionInfo`**（节点签名注入 · 上游 `langgraph.runtime` 同款 · 门面**不**转出）
> ⇒ **公开符号面由 27 扩为 29**。本节是**唯一手工维护点**；两新符号归「B7F3 增量」桶
> （清单驱动 ⇒ `test_architecture.py` 的 §0 解析器按注释前缀归桶）。**只增**，不删不改名
> 既有 27 个。追认并入 B7F3 增量轮新追认包（`harness/verification/B7F3/manual-verification.md`）。
> （**原文「恰好 27 个」为 2026-12-06 B2F2 增量时点值 · 拆分而不删。**）

> ⚠️ **2026-11-13 订正（上游对齐批次 P3 · 发起者已批准）**：本节清单原为 **18** 个
> （= B1F1 的 8 + B2F1 的 10）⇒ **批次 P3**（`harness/proposals/上游对齐审计.md` §3 · P3-2 / P3-4 / P3-5）
> 把 **L1 的公开符号面由 18 扩为 20**（新增 `Interrupt` · `PregelTask` · **上游同款**）⇒
> **本节的「恰好 N 个」文案随之由 18 改为 20** ⇒ ⇒ **G7 门禁恒绿**（**清单驱动** ⇒
> 判据取「本节清单」，**不硬编码个数** ⇒ 判据零改动）⇒
> ⇒ **登记**：见 `specs/b12f1-concurrency-errors/spec.md` 的 **R-10**（承接登记 ·
> 回溯修订已在本节与 `specs/b2f1-contracts-protocols/spec.md` 完成 ⇒ **不重复追认**）。
> ⇒ **B2F1 spec 的「18 个」为交付时点记述**（B2F1 交付时确为 18）⇒ **不改写历史**，
> 以**回溯注记**标明当前权威为本节。

> ⚠️ **2026-12-03 订正（B1F1 载体对齐增量 · 发起者已批准）**：B1F1 新增公开
> **`TimeoutPolicy`**（`Send.timeout` 的类型载体）⇒ **公开符号面由 22 扩为 23**。
> 本节是**唯一手工维护点**；`TimeoutPolicy` 计入「B2F1 / B11F1 新增」桶（清单驱动 ⇒
> `test_architecture.py` 的 §0 解析器按注释前缀归桶）。**只增**，不删既有 22 个。

> 本节是**公开符号面的唯一手工维护点** —— spec / plan / tasks / `README.md` 兼容矩阵中的同款
> 清单均以本节为准（spec FR-012）。

- `__all__` **集合相等**断言为这 23 个名字（集合断言才能抓住「偷偷多导出一个」）。（⚠️ 2026-12-09 订正：现行清单为 **29** 个——「23」为 2026-12-03 时点过期历史值 · 集合相等断言为**清单驱动** · 自动跟随）
- 契约层导出 `Send`（**B11F1**）但**不得**出现名为 `interrupt` 的公开符号（归 B10F1 · 由门面转出）。
- `import freegraph.contracts` **不得**连带加载任何 freegraph 内部层模块。

---

## 1. 冻结面速查

### 1.1 五个协议（**纯抽象**：方法体只有 `...`；`runtime_checkable`；无继承链）

| 协议 | 方法集（**恰为**） | 签名摘要 | 契约 |
|---|---|---|---|
| `NodeFunc` | `__call__` | `(state: StateDict) -> StateDict \| Command \| Send \| list[Command \| StateDict] \| list[Send] \| tuple[Send, ...] \| None` | C5 / C6 |
| `Checkpointer` | `get_tuple` / `list` / `put` / `put_writes` / `delete_thread` / **`delete_for_runs`** / **`copy_thread`** / `get_next_version` / **`config_specs`** / **`get`** / **`prune`** / **`get_delta_channel_history`** / **`with_allowlist`** | **方法名与参数名已冻结**（逐字见 `data-model.md` §2.2）；**返回类型占位**（`Any`）——**载荷形状挂起 B14F1**<br>⚠️ **2026-11-12 上游对齐 P3**：由**六**方法增为**八**（**只增**）—— 新增 `delete_for_runs` / `copy_thread`（**上游 required** · 上游 `langgraph/checkpoint/base/__init__.py:331,350`）⇒ **上游形状的 saver 直接满足本协议**<br>⚠️ **2026-12-04 增量（spec FR-202 · Q2=A）**：由**八**增为**恰为十三**——新增 `config_specs`（**property** · `:219`）/ `get(config)`（`:227`）/ `prune(thread_ids, *, strategy=)`（`:374`）/ `get_delta_channel_history(*, config, channels)`（`:582`）/ `with_allowlist(extra_allowlist)`（`:713`）；`Any` 占位、纯抽象；**实现归 B14F1 / B15F1**（两 saver 同批补过渡 stub · `config_specs` 按上游缺省返回 `[]`（2026-12-06 CI 修复 · research D-26 补记）· 其余四个 `NotImplementedError`）；async 变体归 **B30F1**（research D-24） | C19 |
| `TraceSink` | `on_span_start` / `on_span_end` / `current_span` | `(span: Span) -> None` ×2；`() -> Span \| None` | C23 / C24 |
| `Store` | `get` / `search` / `put` / `delete` / `list_namespaces` / `batch` | **方法名与参数名已冻结**（逐字见 `data-model.md` §2.4）；命名空间为层级路径<br>⚠️ **2026-11-12 上游对齐 P3**：命名空间类型由 `Any` **收紧**为 `tuple[str, ...]`（**上游同款** · 上游 `langgraph/store/base/__init__.py:311`）⇒ 上游形状的 store **直接满足**本协议；**不补**上游的**异步变体**（`abatch` 归 **B30F1**（v1）· research D-24）<br>⚠️ **2026-12-04 增量（spec FR-203 · Q3=A）**：`batch` 的**方法签名**（方法名 + `ops` 逐字对齐上游 `:733`）已冻结、**零代码改动**（现行签名已兼容）；**操作表示**（`Any` 占位）的细化与 `Store` 实现归 **B31F1（v1 · 串行第 20 步）**（原「挂起 v2」作废）<br>⚠️ **2026-12-13 B31F1 已交付（拆分而不删）**：`batch` 操作表示已细化为上游同款 `Op` / `Result` 具体类型（`contracts/store.py` · FR-203 预授权 · 仅注解 · 方法名/参数名零改动）；`Store` 实现已落地（`InMemoryStore` + `SqliteStore`（裁决 B 增量）+ `get_store()` + `Runtime.store` + `compile(store=)` 生效）；「取值 MUST 为纯映射（可 JSON 序列化）」= 对下游 freechain 的**设计输入**、**非运行期断言**（上游 put 实测不校验 · 重读注记）；「MemoryStore」为 COMPAT/本文件的**宽写**（上游实名 = `InMemoryStore` · 重读注记） | C20 |
| `CompiledGraph` | `invoke` / `stream` / **`stream_events`** / `get_graph` / `get_state` / `get_state_history` / `update_state` | 返回类别已冻结；**参数名按 `data-model.md` §2.5 冻结为占位名**（B2F1 复核裁定）· ⚠️ **协议注解自 B7F3 起放宽**（`input: StateDict \| Command \| None` + `config: RunConfig \| Mapping[str, Any] \| None` ⇒ 详见 `src/freegraph/contracts/protocols.py`）· ⚠️ **自 B8F2 起** `stream` 的 `stream_mode` 默认 `None`（解析为 `"updates"`）；原 `"values"` 仍合法 · ⚠️ **自 B15F1 起（✅ 已交付）**（**✅ 已交付**）`get_state` / `get_state_history` 的 `config` 注解放宽为 `RunConfig \| Mapping[str, Any] \| None`（返回类别不变）· ⚠️ **2026-12-04 增量（spec FR-204 · Q4=A）**：`stream` 增 **`version: str = "v1"`** 与 **`subgraphs: bool = False`**、`get_state` 增 **`subgraphs: bool = False`**、`update_state` 增 **`task_id: str \| None = None`**——**additive 关键字参数**（逐字对齐上游 `pregel/main.py:2655 / :1392 / :2515` · `version` 以 `str` 承载 · research D-22）；⚠️ **2026-12-10 B8F2 增量（拆分而不删）**：**方法集六 → 七**（+`stream_events` · 经契约修订进入 · research D-25 · 原「方法集保持六」= B2F1 时点历史口径）——`stream_events` **只承载 v3**（缺省 `"v3"` · 唯一合法值 · 返回 `GraphRunStream` 投影 · X-7）；`stream` 的 `version=` / `subgraphs=` 行为已交付（显式失败销账 · FR-038 / FR-039 · v1 缺省路径零回归 FR-042）；**仍为显式失败**：`get_state(subgraphs=)` / `update_state(task_id=)`；运行期实现类同批补同名缺省参数、非缺省值显式失败（research D-27）；行为实现归 **B8F2（✅）/ B15F1（+B27F1）/ B16F1** ⚠️ **2026-12-11 B16F1 增量销账（拆分而不删）**：**方法集七 → 八**（+`bulk_update_state(config, supersteps: Sequence[Sequence[StateUpdate]]) -> RunConfig` · 上游 `main.py:1590` 同款 · 顺序链 + 静态预校验 · T-2）；`update_state(task_id=)` **已销账**——真实行为已交付（不透明 `str` 归属键 + `_freegraph_task_writes` 归属标记 · FR-027 · 非 `str` 非 `None` ⇒ `TypeError`）；`StateUpdate` 入契约层公开面（**30 → 31** · §0 新增 · T-1）；上行「仍为显式失败」中 `update_state(task_id=)` 一项退役，**仍为显式失败**：`get_state(subgraphs=)`（→ B15F1+B27F1） | C10 / C11 / C12 / C13 |

**各协议的上游来源**（宪法原则 VIII · 证据门禁；FR-014 要求「协议语义与上游同名能力的
对应关系 MUST 附来源」）——
**核实环境：`langgraph 1.2.11` / `langchain-core 1.6.3`**（见 `research.md` 头部；
行号以该版本为准，引用时 MUST 标注版本）：

| 协议 | 上游来源（`路径:行号`） |
|---|---|
| `NodeFunc` | **无上游同名符号**（上游以普通 `dict` 调用节点函数，无同名协议类）· 契约 **C5 / C6**；最接近的上游物：`langgraph/graph/state.py`（Q8 §3.2.2 · E4）· 上游的 `ToolNode` **自身即返回命令列表**（`prebuilt/tool_node.py:890-920`）⇒ 本协议的「命令列表」形态与之同款 |
| `Checkpointer` | `langgraph/checkpoint/base/__init__.py:239`（`get_tuple`）/ `:253`（`list`）/ `:277`（`put`）/ `:300`（`put_writes`）/ `:320`（`delete_thread`）/ `:331`（`delete_for_runs`）/ `:350`（`copy_thread`）/ `:692`（`get_next_version`）· **2026-12-04 增量五法** `:219`（`config_specs`）/ `:227`（`get`）/ `:374`（`prune`）/ `:582`（`get_delta_channel_history`）/ `:713`（`with_allowlist`）· async 变体 `:417,429,443,468,491,511,522,540,560,651`（归 B30F1） |
| `TraceSink` | **无上游同名符号**（上游无 span 推送协议）· 契约 **C23 / C24**；最接近的上游物是 LangChain 的 `callbacks` / `tracers`（**非同名**物）——**MUST NOT** 以不相干的上游位置充数 |
| `Store` | `langgraph/store/base/__init__.py:733`（`batch`）/ `:756`（`get`）/ `:779`（`search`）/ `:856`（`put`）/ `:937`（`delete`）/ `:946`（`list_namespaces`） |
| `CompiledGraph` | `langgraph/pregel/main.py:3783`（`invoke`）/ `:2655`（`stream`）/ `:845`（`get_graph`）/ `:1392`（`get_state`）/ `:1480`（`get_state_history`）/ `:2515`（`update_state`） |

> **「无上游同名符号」怎么写（B2F1 第二轮复核裁定 · 2026-11-06）**：本层 10 个符号中
> `NodeFunc` / `TraceSink` / `Span` / `TraceQuery` 在上游**没有同名符号** ⇒
> README 兼容矩阵的该 4 行 MUST 写「**无上游对应**（自由设计）」+ **契约条目号**
> （C5 / C6、C23 / C24、C27），**MUST NOT** 硬凑行号（宪法原则 VIII 的证据纪律）。
> 与 spec FR-017 / SC-021、门禁 G8 **同口径**。
>
> **上游来源的落位（B2F1 第六轮复核裁定 · 2026-11-06）**：兼容矩阵**保持 4 列**
> （既有 8 行**逐字不动** ⇒ 同表列数必须一致，**MUST NOT** 为来源单开一列）；
> 「有上游同名符号者」的来源行号（`路径:行号`）**写进该行的「差异说明」单元格末尾**
> （与说明文字以 `；` 分隔）。

**五个纯数据类的上游对应**（与 §1.2 的字段清单配套；`README.md` 兼容矩阵的 5 个数据类行据此写来源）：

| 类型 | 上游对应 | 说明 |
|---|---|---|
| `Graph` / `Node` / `Edge` | `langchain_core/runnables/graph.py:255`（`Graph`）/ `:95`（`Node`）/ `:65`（`Edge`） | **同名但自有实现**——**不复用、不复制上游代码**（原则 IX：避免「声明兼容」被读成「暗示 affiliation」） |
| `Span` | **无上游同名符号** · 契约 **C23 / C24**（DF4） | 上游的近似物是 LangSmith 的 `RunTree`（**非同名**） |
| `TraceQuery` | **无上游同名符号** · 契约 **C27** | C27 是 freegraph 自有的本地 trace 查询契约 |

**协议面共同约定**：

- **纯抽象**：MUST NOT 有任何默认实现（否则缺实现的假实现会静默通过结构化子类型判定）——G10。
- **结构化子类型判定只比对方法名存在性**，不比对签名 ⇒ 「签名写错」由**静态类型检查**承担——G11。
- **零构造期校验 / 零方法体**：协议不定义任何行为。

### 1.2 五个纯数据类（`frozen=True` · `slots=True` · `kw_only=True`）

| 类型 | 字段 | 类型 | 缺省 | 契约 |
|---|---|---|---|---|
| `Node` | `id` | `str` | —（必填） | C13 |
| | `name` | `str \| None` | `None` → **归一为 `id`** | |
| | `metadata` | `Mapping[str, Any]` | 空映射 | |
| `Edge` | `source` | `str` | —（必填） | C13 / C14 |
| | `target` | `str` | —（必填） | |
| | `data` | `str \| None` | `None` | |
| | `conditional` | `bool` | `False` | |
| `Graph` | `nodes` | `tuple[Node, ...]` | `()` | C13 |
| | `edges` | `tuple[Edge, ...]` | `()` | |
| `Span` | `id` | `str` | —（必填） | C23 / C24 · DF4 |
| | `name` | `str` | —（必填） | |
| | `attributes` | `Mapping[str, Any]` | 空映射 | |
| | `parent` | `str \| None` | `None`（**父 span 的 id**，非对象引用） | |
| | `start_time` | `str` | —（必填，UTC ISO-8601） | |
| | `end_time` | `str \| None` | `None`（未结束时为空） | |
| | `context` | `Mapping[str, Any]` | 空映射 | |
| | `thread_id` | `str \| None` | `None`（**会话标识**） | C22 / C23 |
| | `run_id` | `str` | —（必填，**单次运行标识**） | |
| | `node` | `str` | —（必填，**节点名**） | |
| | `checkpoint_id` | `str \| None` | `None`（**检查点标识**） | |
| `TraceQuery` | `run_id` | `str \| None` | `None` | C27 |
| | `thread_id` | `str \| None` | `None` | |
| | `node` | `str \| None` | `None` | |
| | `start_time` | `str \| None` | `None`（UTC ISO-8601） | |
| | `end_time` | `str \| None` | `None`（UTC ISO-8601） | |

> ⚠️ **2026-11-26 · 上游对齐批次 P4（回溯修订 · 破 L1 冻结面 · 发起者裁定）**：
> `Edge` 的第四个字段**原名 `condition`**，**已改名**为上游
> `langchain_core.runnables.graph.Edge` 的**同一槽位同名** `data`（上游 `:75`），
> 字段**顺序**亦与上游（`:71` / `:73` / `:75` / `:77`）**同名同序**；
> **类型收窄**保留（上游 `Stringifiable | None` ⇒ 本版 `str | None`）⇒ **DIFF · 非更严**。
> 依据 = 宪法原则 XI「照抄的三条纪律 ① **逐字**照抄（含上游的**命名**）」+
> 上游对齐审计 B2F1 **P-14**（原登记为 **① 类 · 照抄可消除** ⇒ **已消除**）。
> ⚠️ **既有断言一条不删 ⇒ 拆分而不删**：`tests/contracts/test_graph.py` 的
> `EDGE_FIELDS` 断言**保留**，其**期望值**由 `["source","target","conditional","condition"]`
> 改为 `["source","target","data","conditional"]`（**同一条断言**、**新期望值**）。

### 1.3 冻结的行为与不变式

| 项 | 冻结内容 |
|---|---|
| 协议纯抽象 | 5 个协议的方法体**只有** `...`（G10） |
| 方法集的判定口径 | **集合相等**（G11）；**成员的定义顺序 MUST NOT 纳入冻结面**——`typing.Protocol` 的成员集合是 `set`（CPython 3.11 / 3.12 实测：`{'c','b','a'}`），顺序随 `PYTHONHASHSEED` 变化 |
| 结构化子类型判定 | 完整实现判**真**、缺任一方法判**假**（G11） |
| 数据类不可变性 | 构造后字段不可改（改即抛 `FrozenInstanceError`） |
| 容器防御性拷贝 | `Node.metadata` / `Span.attributes` / `Span.context` 浅拷贝；`Graph` 两个集合为元组 |
| 相等语义 | 五个数据类**字段级相等**（同字段值 → 相等） |
| 哈希语义 | `Node` / `Edge` / `Graph` / `Span` **统一不可哈希**（`Edge` 须显式 `__hash__ = None`）；`TraceQuery` 可哈希（**有意如此**） |
| span 生命周期 | 不可变；开始收「`end_time` 为空」实例、结束收**同 `id`、已填 `end_time` 的新实例**，按 `id` 配对；开始快照**不被事后改写** |
| 构造期校验 | **零值校验**——只做类型注解、缺省归一、容器浅拷贝；其余由生产者保证 |
| JSON 可序列化 | `TraceQuery` **可直接 JSON 序列化**；`Span` 经 `dataclasses.asdict(span)` 后 **100% 可 JSON 序列化**（C27 前提） |
| `get_state` 空值语义 | 查不到会话状态时返回**空值**，**MUST NOT** 抛异常 |
| `Node.name` 缺省语义 | 归一后**恒为字符串**（未给别名时等于 `id`） |
| `run_id` 的生成方 | **运行时**生成，MUST NOT 可由用户指定或覆盖；`RunConfig` 保留 `run_id` 字段但**运行时忽略**（B1F1 2026-12-03 现行：九字段） |

### 1.4 B2F2 增量新增的 4 个（2026-12-06 · G7 23 → 27 · R2 裁决 · 发起者当场追认）

| 符号 | 形态 | 定义位置 | 语义摘要 | 契约 |
|---|---|---|---|---|
| `Message` | `typing.Protocol`（**非** `runtime_checkable` · 运行期不强制） | `freegraph.contracts.message` | 消息载体的**鸭子协议**——只声明 `id: str \| None`（归约的关键判定）；用户环境 langchain 消息对象**结构兼容**、原样流转 | 增量 Q1 / D-24 |
| `MessagesState` | `typing.TypedDict`（**非** `typing_extensions` · G17 第三档） | `freegraph.contracts.message` | 预置消息 schema：`messages: Annotated[list[Message], add_messages]`（上游 `graph/message.py:372-373` 同款）；**C1 预置样例**（C1 判据不变）；注解**静态可解析**（`add_messages` 同模块 · R2） | 增量 Q3 / Q4 / D-27 |
| `RemoveMessage` | `@dataclass(frozen=True, slots=True, kw_only=True)`（形状随 §1.2 惯例）+ **显式 `__hash__ = None`** | `freegraph.contracts.message` | 删除语义**最小载体**：单字段 `id: str`（上游对位 `langchain_core.messages.RemoveMessage` 6 字段 → **1** 字段）；构造 `RemoveMessage(id="1")` / `RemoveMessage(id=REMOVE_ALL_MESSAGES)` | 增量 Q2 ⑤ / D-25 |
| `REMOVE_ALL_MESSAGES` | 模块级常量 `str` | `freegraph.contracts.message` | 全删 sentinel = `"__remove_all__"`（上游 `graph/message.py:38` **逐字**）；`RemoveMessage(id=REMOVE_ALL_MESSAGES)` ⇒ `add_messages` 返回 `right[idx+1:]` | 增量 Q2 ⑤ / D-26 |

> **`add_messages` 不在本清单**（G7 保持 27）：它定义于 `contracts/message.py` **同模块**
> （R2 裁决 · 上游 `langgraph/graph/message.py` 单模块镜像）但**公开出口仅门面**
> `freegraph.graph`（**不进** `contracts.__all__`）——门面清单见
> `specs/b2f2-public-api-facade/contracts/facade-api.md` §0（8 → 10）。

---

## 2. 契约清单 C1–C27 冻结对照表

> **「状态」二态**：**已冻结**（本 feature 落定冻结面）/ **挂起**（**已决策**归某 feature，
> 本处不定形状）。
> **「修订」是独立列**（取值 `—` 或 `D11`），**正交标注**（D11 的字段级修订，本 feature
> 已落进类型定义），**不计入**「已冻结 / 挂起」的二态统计。
> **「落地位置 / 挂起归属」列的两种语义**：**已冻结**行记**落地面**（哪个类型 / 方法
> 承载它）；**挂起**行记**v1 归属 feature**（与 `harness/proposals/立项书.md` §5.3 的
> 「归属 feature」列逐条一致）。
> **MUST NOT 擅自增删 active 条目**（宪法原则 VII）——本表覆盖 **active 26 条（C1–C24 + C26–C27）**；
> **C25 已正式作废**（历史编号保留不复用，不计入 active 统计）。

| # | 契约项 | 状态 | 修订 | 落地位置 / 挂起归属 | 备注 |
|---|---|---|---|---|---|
| C1 | 状态 schema | 挂起 | — | B4F1（类型于 B1F1 冻结） | `NodeFunc` 的入参类型用 `StateDict`（= `dict[str, Any]` 别名），**不自造状态类型体系** |
| C2 | 归约器机制 | 挂起 | — | B4F1 | — |
| C3 | 默认归约语义 | 挂起 | — | B5F1 | — |
| C4 | 稀疏状态 | 挂起 | — | B5F2 | 回归测试归 B5F2；本层只保证入参类型是普通 `dict` |
| C5 | **节点函数签名** | 已冻结 | — | `NodeFunc.__call__` | `(state: StateDict) -> StateDict \| Command \| Send \| list[Command \| StateDict] \| list[Send] \| tuple[Send, ...] \| None` |
| C6 | 节点返回值合并 | 已冻结 | — | `NodeFunc` 返回四形态 | **形态**已冻结（含 **命令列表** · B9F1 增补）；逐 key 归约语义**已落地**（B4F1 / B5F1） |
| C7 | 路由函数契约 | 挂起 | — | B8F1 | — |
| C8 | 条件边读状态 | 挂起 | — | B8F1 | 回归测试归 B8F1 |
| C9 | 起止标记 | 挂起 | — | B2F2（导出）/ B6F1（使用） | 门面归 B2F2 |
| C10 | **编译** | 已冻结 | — | `CompiledGraph` **七**方法（⚠️ 2026-12-10 B8F2 增量：六 → **七** · +`stream_events` · 原「六方法」= B2F1 时点历史口径 · 拆分而不删） | **协议面**已冻结；具体编译行为归 B7F2 |
| C11 | **执行** | 已冻结 | — | `CompiledGraph.invoke` → **完整状态字典** | **协议面**已冻结；行为归 B7F3 · ⚠️ **协议注解自 B7F3 起放宽**（`input` 收 `Command` / `None`；`config` 收 `RunConfig` / 普通映射） |
| C12 | 流式 | 已冻结 | — | `CompiledGraph.stream` → 事件迭代器 | **协议面**已冻结（元素类型 = `dict[str, Any]`）；**mode 枚举全集挂起 B8F2** |
| C13 | **图结构导出** | 已冻结 | — | `Graph` / `Node` / `Edge` 字段逐字 + `get_graph(xray=)` | **自有类型**，不复用 `langchain_core.runnables.graph` |
| C14 | mermaid 导出 | 挂起 | — | B22F1 | 消费 `Graph` / `Edge`（条件边可表达） |
| C15 | PNG 渲染 | 挂起 | — | B23F1 | — |
| C16 | 命令原语 | 已冻结 | — | `Command` + `NodeFunc` 引用它 | **B1F1 已冻结**；本 feature 不改 `Command` |
| C17 | 中断原语 | 挂起 | D11 | B10F1 | 恢复 MUST 挂 checkpointer ⇒ 本 feature 的 `Checkpointer` 协议面承载「检查点标识」 |
| C18 | 动态 fan-out | 已冻结 | — | v1（B11F1） | 本 feature 导出 `Send`（类型归 L1）；**运行期已交付（B11F1）** |
| C19 | **检查点接口** | 已冻结 | — | `Checkpointer` **十三**方法（2026-11-12 P3 由六增八 · **2026-12-04 增量由八增十三**） | **方法集 + 最小约束 + 参数名**已冻结（逐字见 `data-model.md` §2.2）；**载荷形状与返回类型挂起 B14F1**；新增五法的实现归 **B14F1 / B15F1**（async 归 B30F1） |
| C20 | 存储接口 | 已冻结 | — | `Store` 六方法 | **方法集 + 寻址语义 + 参数名**已冻结（逐字见 `data-model.md` §2.4）；~~**v1 无实现**（B17 已砍）~~（⚠️ **2026-12-13 B31F1 实现落地 · 拆分而不删**：`InMemoryStore` + `SqliteStore`（裁决 B 增量）+ `get_store()` + `Runtime.store` + `compile(store=)` 生效 + `batch` ops 细化 · spec `specs/b31f1-store/`）；命名空间载体形态 / `batch` 归 **B31F1（v1）** —— 已兑现 |
| C21 | 运行时上下文 | 已冻结 | — | `RunConfig.context` | **B1F1 已冻结**；独立通道，不塞 `configurable` |
| C22 | **运行配置** | 已冻结 | D11 | `RunConfig` **九字段**（`thread_id` / `context` / `metadata` / `tags` / `configurable` / `max_concurrency` / `recursion_limit` / `run_name` / `run_id`） | 标识职责划分已落进类型定义——`thread_id` 在 `RunConfig` 内；`run_id` 保留但**运行时忽略**（B1F1 2026-12-03 现行） |
| C23 | **可观测挂钩** | 已冻结 | D11 | `TraceSink` 三方法 + `Span` 11 字段 | **协议面 + span 字段**已冻结；span 必带 `thread_id` / `run_id` / 节点名（字段名 `node`）/ `checkpoint_id`；**缺 `run_id` 视为实现缺陷** |
| C24 | 当前 span 上下文 | 已冻结 | — | `TraceSink.current_span()` → `Span \| None` | **协议面**已冻结；嵌套实现归 B19F1 |
| ~~C25~~ | **节点命名（已作废）** | **2026-11-20 正式作废** | — | 编号保留不复用；`Node.name` 仅为图展示名 | 运行时别名已移除 |
| C26 | 子图 | 挂起 | — | **B27F1（v1）** | v1 只保 `get_graph(xray=)` **签名兼容**；跨子图运行期归 B27F1 |
| C27 | **本地 trace 存储与查询** | 已冻结 | D11 | `TraceQuery` 5 字段 + `Span` 11 字段 | **数据面**已冻结；「存储与查询同一协议、后端可替换」的**协议面挂起 B20F1**；本 feature 只落请求 / 返回结构与该约束文字 |

**统计**：**已冻结 15 条**（C5 / C6 / C10 / C11 / C12 / C13 / C16 / C18 / C19 / C20 / C21 / C22 /
C23 / C24 / C27）· **挂起 11 条**（C1 / C2 / C3 / C4 / C7 / C8 / C9 / C14 / C15 / C17 / C26）·
**「修订」列非空 4 处**（C17 / C22 / C23 / C27 · 正交标注，**不计入**二态统计）·
**active 26 条**（15 + 11 = 26）；**C25 已正式作废**（历史编号保留不复用，历史总数 27）·
**遗漏 0 条**（active 26 条全部登记）。

---

## 3. 冻结记录（spec FR-013 的四件事）

1. **C27 条目已落契约层** —— `TraceQuery`（5 字段）与 `Span`（11 字段）已定义；请求 / 返回
   结构 **100% 可 JSON 序列化**；「存储与查询 MUST 经由同一协议、后端可替换」以**约束文字**
   记入 §2 的 C27 行与 `research.md` D-15；**协议面挂起 B20F1**。
2. **span 必带字段已在类型定义中体现** —— `Span` 的 `thread_id` / `run_id` / `node` /
   `checkpoint_id` 四项**均可读**（§1.2）；`run_id` **必填**（缺它视为实现缺陷）。
3. **`run_id` 的生成职责归属运行时层** —— 由运行时在每次 `invoke` / `stream` 开始时生成，
   **MUST NOT** 可由用户指定或覆盖；`RunConfig` 保留 `run_id` 字段但**运行时忽略**（B1F1
   2026-12-03 现行：**九字段**；`run_id` 保留不增删语义）。
4. **本 feature 的三项裁定** ——
   ① **命名**：`NodeFunc`（节点函数协议）/ `Node`（图节点元素）/ `Edge`（边元素）——「`Node`」一词此后**唯一**
   指图结构节点元素；② **范围**：**不落**「存储与查询」第五个协议（C27 协议面挂起 B20F1）；
   ③ **粒度**：各协议的冻结粒度见 spec FR-002 / FR-004 / FR-005 —— `Checkpointer` 冻结
   **方法集 + 语义 + 参数名 + 最小约束**（**载荷形状与返回类型挂起 B14F1**）、
   `Store` 冻结**方法集 + 语义 + 参数名 + 寻址语义**（**载体形态 / `batch` 归 B31F1（v1）**）、
   `CompiledGraph` 冻结**返回类别 + 参数名（按 `data-model.md` §2.5 冻结为占位名）**——
   **行为细节**挂起各实现 feature。

---

## 4. 门禁摘要

架构门禁的完整定义见 [architecture-gates.md](./architecture-gates.md)（**G1–G13**）。
本 feature 的增量：

| 门禁 | 内容 | 状态 |
|---|---|---|
| G7 | 公开符号面**清单驱动**（期望值从本节 §0 解析 ⇒ **不硬编码个数**）⚠️ **2026-12-03 订正**：**当前为 23 个**（B1F1 新增 `TimeoutPolicy`；此前 P3 新增 `Interrupt` / `PregelTask`）⇒ 判据零改动；⚠️ **2026-12-06 B2F2 增量**：**当前为 27 个**（+`Message` / `MessagesState` / `RemoveMessage` / `REMOVE_ALL_MESSAGES` · R2 裁决 · 发起者当场追认 · `add_messages` 不进本清单 ⇒ 见 §1.4）；⚠️ **2026-12-09 B7F3 增量**：**当前为 29 个**（+`Runtime` / `ExecutionInfo` · 裁定 20 ① · DD-13 钉死 · 只增不改 · 门面不转出 ⇒ 门面 10 不变 · 追认并入 B7F3 增量轮追认包） | 本 feature 修改 |
| G8 | 文档合规门禁：**兼容矩阵逐符号覆盖 `public-api.md` §0 所列符号**（期望值从 §0 解析）；**保持 4 列**（既有 8 行逐字不动 ⇒ 不可新增列），**行内上游来源行号只对「有上游同名符号」的**新增 10 行**成立**——**写在「差异说明」单元格末尾**；**无上游同名符号者**——`NodeFunc` / `TraceSink` / `Span` / `TraceQuery`——写「无上游对应」+ 契约条目号） | 本 feature 修改（改为清单驱动 + 逐符号；**本 feature 起即可启用**——本层 10 行已在本 feature 补入） |
| G10 | 协议**纯抽象**（方法体只有 `...`） | 本 feature 新增 |
| G11 | 结构化子类型判定可用（完整实现判真 / 缺方法判假） | 本 feature 新增 |
| G12 | 公开符号面**唯一权威**（**机器标记** `<!-- authority: yes -->` 的清单文件数 == 1） | 本 feature 新增 |
| G13 | **纯数据纪律**（数据类字段不得含可调用 / 对象类型） | 本 feature 新增 |

---

## 5. 移交后续 feature

| # | 事项 | 归属 | 性质 |
|---|---|---|---|
| 1 | 检查点载荷的**具体字段形状 + 返回类型** + **新增五法的真实现**（含 `delete_for_runs` / `copy_thread` 去 stub） | **B14F1**（内存）/ **B15F1**（SQLite） | `Checkpointer` 的**方法集（十三）+ 语义 + 参数名**已冻结（2026-12-04 增量 · spec FR-202）；两 saver 的 5 个过渡 stub（research D-26）由其替换为真实现 |
| 2 | `Store` **操作表示**细化 + `MemoryStore` + `compile(store=)` 生效 | **B31F1（v1）** —— ✅ **2026-12-13 已交付**（拆分而不删：`batch` ops 细化 + `InMemoryStore`（「MemoryStore」= 宽写重读 · 上游实名 `InMemoryStore`）+ `SqliteStore`（裁决 B 增量）+ `compile(store=)` 生效 + `get_store()` + `Runtime.store` · spec `specs/b31f1-store/`） | `Store` 的方法集 + 语义 + 参数名已冻结（命名空间载体已于 2026-11-12 P3 收紧为 `tuple[str, ...]` · `batch` 签名已冻结 · spec FR-203）；契约 C20 仍冻结 |
| 3 | `stream()` 的 **mode 枚举全集** | **B8F2** | `stream` 的返回类别已冻结 |
| 4 | `CompiledGraph` 各方法的**行为细节与实现** | **B7F3 / B8F2 / B15F1 / B16F1** | 返回类别与**参数名**已冻结（占位名） |
| 5 | 「存储与查询」协议的方法集 | **B20F1** | C27 的数据面已冻结 |
| 6 | **span 的生产行为**（节点 / 工具 / 模型三级） | **B18F1** | `Span` 的**类型面**以本文件为准 |
| 7 | `TraceSink` 的**接入** + `current_span()` 的**嵌套实现** | **B19F1** | 协议面已冻结 |
| 8 | 子图实现（C26） | **B27F1（v1）** | v1 只保 `get_graph(xray=)` 签名兼容；跨子图运行期归 B27F1 |
| 9 | `mermaid` 文本 / PNG 渲染 | **B22F1 / B23F1** | 消费本文件的 `Graph` / `Edge` |
| 10 | 公开 API 门面 `freegraph/graph.py` | **B2F2** | 本 feature **不交付** |
| 11 | `README.md` **兼容矩阵**补本层 **10 个**新符号（等价判定：协议面 / 数据面分别标注；**保持 4 列**，**来源行号写进该行的「差异说明」单元格末尾**——既有 8 行逐字不动 ⇒ 不可新增列；**有上游同名符号者附来源行号，无对应者写「无上游对应」+ 契约条目号**） | **B24F1**（全库补全与定稿） | **本 feature 已填入本层 10 行**（FR-017 / SC-021）；B24F1 只做全库总校对与定稿 |
| 12 | `THIRD_PARTY_NOTICES` 的补登 | **B24F1** | 本 feature **零**新增第三方依赖 ⇒ **无需新增登记**（依赖登记表不变） |
| 13 | 架构断言接入 CI 流水线 | **B3F1** | 本 feature 只交付 pytest 断言；CI 须**先装包**，否则 G3 恒 skip |
| 14 | `Send` / `interrupt` 的导出 | `Send` 由 **B11F1** 导出（L1）；`interrupt` 仍由门面转出（B10F1） | 公开符号面 = **23** 个（B1F1 2026-12-03 后；含 `TimeoutPolicy`） |
| 15 | **B18F1 提示词**的交付物口径 | **B18F1** | 收窄为「span **生产**行为」（类型面以本文件为准） |
| 16 | **B22F1 提示词**的 `Graph` / `Node` / `Edge` 命名 | **B22F1** | **不变**（与本文件一致） |
| 17 | 契约层两个转出符号（`Command` / `RunConfig`）的**调用签名快照** | **B2F2**（已交付） | 门面 `freegraph.graph` 的 API 签名快照见 `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt`（**机器生成** · 由 `pytest tests/facade/test_api_snapshot.py --update-api-snapshot` 重新生成）——本文件的**字段语义与契约条目归属**仍是 `Command` / `RunConfig` 的权威，两处**各管一面、不重复** |
| 18 | **`stream_events` 进入 `CompiledGraph` 方法集（6 → 7）** · 签名逐字对齐上游 `pregel/main.py:3615` · `StreamEvent` 等新公开类型自担「破 23 符号面 + 追认」 | **B8F2**（经**契约修订**） | 2026-12-04 增量登记（spec FR-204 · research D-25）：本轮**不进**方法集 |
| 19 | **async 契约签名冻结**（Checkpointer 全部 async 变体 / `abatch` / `ainvoke` / `astream` / `aget_state` / `aupdate_state` / `astream_events`）+ async 实现 | **B30F1** | 2026-12-04 增量登记（spec FR-201 · research D-24）：验收判据见 FR-201 ①–④ |
| 20 | `stream(version=)` / `stream(subgraphs=)` / `get_state(subgraphs=)` / `update_state(task_id=)` 的**行为实现**（签名已冻结 · 运行期现为显式 `NotImplementedError`） | **B8F2 / B15F1（+B27F1 运行期）/ B16F1** | 2026-12-04 增量登记（spec FR-204 · research D-27）；导出链契约字段（v2 信封 `{type, ns, data}` / fan-out 描述符 5 键 / `run_id`+`thread_id` 共享）见 FR-204 |

---

## B22F1 追加注记（2026-11-20 · 发起者追认）

- **T-1**：`Command` 泛型化（`Command[N]`）。运行期字段 / 构造 / `PARENT` / 语义**逐字不变**；
  仅新增 `Command[Literal[...]]` 下标能力，供图渲染类型推断。
- **T-5**：`Graph` **追加** `draw_mermaid() -> str` 方法；`nodes` / `edges` 字段、构造签名、
  不可哈希、`__all__` **均不变**。
- **T-6**：`Edge` 不变式放宽——`add_conditional_edges` 分支边 `data` 仍 MUST 非空；
  节点声明的无标签边（`Command[Literal]` / `destinations` 序列）MAY 为 `None`
  （与上游 `Edge.data=None` 同款）。
  ⚠️ **2026-11-26 · 上游对齐批次 P4**：本条里的字段名由 `condition` **改名**为
  **上游同名的 `data`**（**同一槽位**）⇒ 上面的 `condition` 字样按本条**读作 `data`**。

---

## 上游对齐批次 P4 追加注记（2026-11-26 · 发起者裁定 · 破 L1 冻结面）

| # | 事项 | 处置 | 依据 |
|---|---|---|---|
| **P4-1** | `Edge` 第四字段**改名** `condition` ⇒ **`data`**（上游**同槽位同名**）· 字段**顺序**对齐上游（`:71` / `:73` / `:75` / `:77`） | **照抄上游命名**（宪法原则 XI 的「照抄的三条纪律 ①」）；**类型收窄**保留（上游 `Stringifiable | None` ⇒ 本版 `str | None`）⇒ **DIFF · 非更严** | 上游对齐审计 B2F1 **P-14**（① 类 · 照抄可消除 ⇒ **已消除**）· `harness/proposals/上游对齐审计.md` §2.2 |
| **P4-2** | `Edge` 的**不变式**与 **T-6** 的字段名同步 | `conditional=True` ⇒ `data` MUST 非空（分支边）；无标签声明边 `data is None` **合法**（上游同款） | B22F1 阶段 7 · T051 / T055 |
| **P4-3** | **既有断言一条不删 ⇒ 拆分而不删** | `tests/contracts/test_graph.py::TestEdge::test_field_list_is_exactly_four` **保留**，**期望值**改为 `["source","target","data","conditional"]`；**新增**断言「第四字段名 == 上游 `Edge` 的第三字段名」⇒ 把「同名同序」变成**可判定** | 本文件 §1.2 · 宪法原则 X（证据义务） |

---

## 2026-12-04 B2F1 v1.0 契约完整性增量注记（spec FR-201…FR-205 · Q1–Q5 裁定 = A）

> **性质**：对已交付 B2F1 的**增量修订**——协议签名对齐上游 `langgraph 1.2.11` 的
> 完整 runtime 能力面（`COMPAT.md` B2F1 行 · 串行第 4 步）。规范性来源 =
> `spec.md` 的 `## 2026-12-04 B2F1 v1.0 契约完整性（增量）`；决策台账 =
> `research.md` 的 **D-21…D-28**。

| # | 增量 | 冻结面影响 | owner / 备注 |
|---|---|---|---|
| 1 | `Checkpointer` 八 → **十三**方法（+`config_specs` / `get` / `prune` / `get_delta_channel_history` / `with_allowlist` · 逐字对齐上游 `checkpoint/base/__init__.py:219,227,374,582,713`） | **方法集冻结面扩大**（发起者 2026-12-04 澄清 Q2 批准）；**符号面不变** | 实现 B14F1 / B15F1；两 saver 同批过渡 stub（research D-26） |
| 2 | `Store.batch` 签名冻结（`ops` 逐字 · 上游 `store/base/__init__.py:733`）· 操作表示 `Any` 占位 | 零代码改动（现行签名已兼容） | 细化 + 实现归 **B31F1（v1）**；「挂起 v2」作废 |
| 3 | `CompiledGraph` 三组 **additive 关键字参数**（`stream(version=, subgraphs=)` / `get_state(subgraphs=)` / `update_state(task_id=)` · 上游 `pregel/main.py:2655,1392,2515`） | 参数面**只增**、既有调用零破坏；**方法集保持六** | 行为归 B8F2 / B15F1（+B27F1）/ B16F1；运行期同批同名缺省参数（research D-27） |
| 4 | **零新增公开符号** ⇒ **G7 = 23 不变**、G12 不变；`test_architecture.py` 符号数断言零改动 | 冻结面**不变** | Q5 裁定；新数据类需求由 B14F1 / B16F1 / B31F1 各自承担「破面 + 追认」 |
| 5 | **async 成员零新增**；`stream_events` 本轮不进方法集 | 不变 | async 契约归 **B30F1**（FR-201）；`stream_events` 由 **B8F2** 经契约修订进入（D-25） |
| 6 | ⚠️ **`COMPAT.md` 两行上游行号漂移**（B2F1 行 `:242,250,398,607,742` · Checkpointer 机读行 `:262,…` ——均与实装 1.2.11 实测不符） | — | 订正记入 `COMPAT.md`「证据与来源」节（机读行逐字冻结规则 · research D-28 · 先例：2026-11-26 Store 行号订正） |
