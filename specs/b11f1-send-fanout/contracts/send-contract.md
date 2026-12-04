# 运行期契约 · B11F1 · `Send` 的动态 fan-out（**逐字**）

**Spec**: [../spec.md](../spec.md) · **Data Model**: [../data-model.md](../data-model.md) · **Date**: 2026-11-14

> **纪律**：本契约只写**运行期可观察的行为** ⇒ **MUST NOT** 引入 spec 之外的语义。
> 一切判据以 `spec.md` 为**唯一权威**；本文件是它的**可执行化**。

---

## §1 两种载体（**双载体** · spec FR-001 · 裁定 1）

| 载体 | 写法 | 载荷来源 | 能否同时写状态 |
|---|---|---|---|
| **A（上游同款）** | `Command(goto=Send(...))` / `Command(goto=[Send(...), ...])` | `Command.goto` 槽位 | ✅ **能**（`update` 槽位同时生效 · 上游 E-8） |
| **B（验收脚本锁定）** | 节点**直接返回** `Send` / `list[Send]` | 节点的**返回值** | ❌ **不能**（一个返回值只能是一种形态） |

⚠️ **两者共用同一套 fan-out 语义**（落点 · 入参 · 次数 · 失败信号 · 并发）⇒ **零新概念**。

---

## §2 `goto` 槽位的**逐元素分派**（上游同款 · `graph/state.py:1768-1774`）

```
Command.goto = None            ⇒ 无跳转、无 fan-out
Command.goto = ()              ⇒ 无跳转、无 fan-out（该位不产生动作 · B9F1 裁定 10 同款）
Command.goto = "worker"        ⇒ 一个边目标（下一轮 · 标准入参）
Command.goto = Send("w", arg)  ⇒ 一个 fan-out 任务（下一轮 · arg 逐字）
Command.goto = ("a", Send("b", arg)) ⇒ 一个边目标 + 一个 fan-out 任务（**混装**合法 · 上游 E-9）
```

| 元素类型 | 产出 | 落点 | 入参 |
|---|---|---|---|
| `str`（节点名） | **边目标** ⇒ 下一轮以**边触发源**触发 | 下一轮 | **稀疏读**（订阅集 ∩ 有值集） |
| `Send` | **fan-out 任务** | 下一轮 | **`arg` 逐字** |
| 其它 | **显式失败**（`TypeError` · **V-16**） | — | — |

⚠️ **`str` MUST 先判**（`str` 本身也是 `Sequence[str]` ⇒ 顺序判断会把它拆成字符序列 · B9F1 同款）。
⚠️ **MUST NOT** 把整个序列当同一种东西处理（**逐元素**分派）。

---

## §3 fan-out 的**运行期流程**（**逐字**）

### 3.1 产生轮（**当前轮**）

| 步 | 动作 | 失败信号 |
|---|---|---|
| ① | 节点执行 ⇒ 归一返回值 ⇒ 取出 fan-out 载荷（载体 A 的 `goto` 里的 `Send` + 载体 B 的返回值） | 载体 B 的形态非法 ⇒ **V-15** |
| ② | **逐个**校验每个 `Send`：`node` 的类型 / 空串 / 在节点表 / 保留名 / 哨兵 | **V-17…V-21**（**当轮**失败） |
| ③ | 写调度状态：`fanout[产生者 TaskId] = _FanOut(producer=产生者节点名, producer_task_id=产生者任务持久化 id, tasks, suppresses_static)`（**按任务** · 不是按节点名）⇒ ⚠️ `_FanOutTask` **逐任务携带** `timeout`（2026-12-04 新增）· `suppresses_static`（**归一形状的载体信息源** · 同一执行内全部同值）；`_FanOut.producer_task_id` 由 `_commit_outcome` 的 `task_key` 捕获（`START` = `"__start__"`）；`_FanOut.suppresses_static` = **抑制判定的唯一聚合源**（MUST 由 `tasks` 聚合） | — |

⚠️ **校验在产生轮立即完成** ⇒ **MUST NOT** 推迟到下一轮（那会让产生节点的本轮写入先合并）。

### 3.2 下一轮（**fan-out 任务的执行轮**）

| 步 | 动作 |
|---|---|
| ① | **触发判定**：标准任务照旧（**节点名序**）；⚠️ **载体 B** 的 fan-out 覆盖 ⇒ 当**任一** `suppresses_static=True`、`producer == 静态边源节点`、`target == 当前节点` ⇒ 该**单元素**边触发组被**抑制**（**全部为标准执行则不抑制** · **其它 producer 的静态边不抑制** · **多源屏障组不抑制**） |
| ② | **fan-out 任务准备**：读 `fanout` ⇒ 按**产生者 TaskId 序 + 载荷内 `Send` 序号**逐个 `_FanOutTask` ⇒ 构造任务（目标节点 + **`arg` 逐字** + **`timeout`**）⇒ **不消费**任何触发源版本 ⇒ 构造后**清空旧载荷**（**一次性** · 上游 `TASKS` 每步清空） |
| ③ | **并发执行**：标准任务 + fan-out 任务**同一个**线程池 ⇒ 实际并发度 = `min(本轮任务数, min(32, cpu+4))` |
| ④ | **落回**：成功任务 ⇒ `node_versions[目标] += 1`（**+N**）· `dynamic_edges` 取 **TaskId 序最后一个**任务的产出 · 新产生的 fan-out 载荷按**产生者 TaskId** 记入 `fanout`（供**下一轮**消费） |
| ⑤ | **写入收集**：按**节点名分组** · 值序列按 **TaskId 序** ⇒ **归并顺序 = 上游任务序**（**标准触发任务按目标节点名序 → fan-out 任务按产生者 TaskId 序 · `Send` 序号**）⇒ **标准触发任务全部先于 fan-out 任务**（上游 `pregel/_algo.py:253-256` 的路径排序 · **P-13**） <br>⚠️ **含 fan-out 的轮**按 **TaskId 序**（标准任务在前）⇒ **取代** B7F1 I-12 / B12F1 §6 / I-8 的字面「节点名序」（**F-14**）|
| ⑥ | **写入合并**：**零改动**（每通道**一次** `Channel.update(values)` · 未知 key ⇒ `InvalidUpdateError`） |
| ⑦ | **收尾**：`executed` **逐次列出**（同节点可重复 · 顺序 = TaskId 序） |

---

## §4 结果槽的**键**（TaskId · research D-02）

```
TaskId = int   # 本轮任务的规范序号（0 起）
  · 标准触发任务 → 先分配 · 按目标节点名序
  · fan-out 任务 → 后分配 · 按产生者 TaskId 序 + 载荷内 Send 序号
```

⚠️ **标准触发任务全部先于 fan-out 任务**；fan-out 任务按**产生者任务**（不是节点名）排序
⇒ **同一节点在一轮内执行多次时，各次任务的载荷不会互相覆盖** ⇒ **确定性**
（上游 `apply_writes` 的路径排序 · `pregel/_algo.py:253-256` · **P-13** · 实测 **E-11**）。

⚠️ **MUST NOT** 用**节点名**做结果槽的键 ⇒ 同一节点在一轮内的多个任务会**互相覆盖**。
⚠️ **首个异常**的选取 = **扫结果槽的第一个**（TaskId 序）⇒ **不**依赖完成时刻的竞态
（B12F1 裁定 5 的确定性**零破坏**）。

---

## §5 调度状态与调度器口径

### 5.1 新增字段（**一个** · 带缺省值）

| 字段 | 类型 | 缺省 | 口径 |
|---|---|---|---|
| `fanout` | `dict[TaskId, _FanOut]` | `{}`（`default_factory`） | **产生者 TaskId** ⇒ 其产生的载荷（同一节点一轮内多次执行 ⇒ **各任务分别记录**）；`_FanOut` **带 `producer`（产生者节点名）** 供载体 B 抑制按 `(producer, target)` 匹配，且带 **`suppresses_static`（抑制判定的唯一聚合源）**；**下一轮消费后清空**（一次性）；再次执行即整体替换 |

⚠️ `SchedulerState()` 的**构造签名与名字逐字不变** ⇒ **B7F2 / B7F3 / B8F1 / B12F1 零改动**。
⚠️ **B11F1 交付时口径（历史）**：**不落盘**（`to_checkpoint` 不含它）⇒ 理由 = 载荷含**用户对象** ⇒ **DR-02**。

⚠️ **2026-11-15 · B13F1 F-3 回溯修订（拆分而不删）**：自 **B13F1** 起 `to_checkpoint` **增** `fanout` 键（静态挂起必须跨挂起保留 fan-out 现场 · B13F1 SC-009 / T076）⇒ B11F1 的「不含」历史断言保留并标注「**B13F1 F-3 起被拆分**」；`to_checkpoint` 仍是**纯数据**的承诺不变 ⇒ 非 JSON 兼容 `arg` 的持久化失败面归 **B14F1**（B13F1 DR-01）。

### 5.2 生命周期

| 事件 | 效果 |
|---|---|
| 产生者任务执行并产生 fan-out | `fanout[产生者 TaskId]` = 新载荷（同一任务**整体替换**） |
| 产生者任务**再次执行**且**不**产生 fan-out | 该任务的旧载荷被清空（**无幽灵 fan-out**） |
| fan-out 任务在下一轮被**构造** | 载荷被**消费** ⇒ 构造后**清空**（**一次性** · 上游 `TASKS` 的 `accumulate=False`）⇒ **MUST NOT** 在再下一轮重复触发 |

### 5.3 触发源版本

| 口径 | 内容 |
|---|---|
| fan-out 任务 | **不消费**任何触发源版本（它是「**派发**」不是「**触发**」） |
| 载体 B 的抑制 | 当**任一** `_FanOut.suppresses_static=True`（**唯一聚合判定源**）、`_FanOut.producer == 静态边源节点`、`target == 当前节点` ⇒ 其**单元素**边触发组（`("e", producer)`）在**触发判定**阶段被剔除 ⇒ 该目标**不被该静态边触发** ⇒ **同一对至多一次**（同一产生者一轮内多次执行且载体混合（**含 A/B 混合**）⇒ **任一载体 B 执行即抑制**；**全部标准执行则不抑制**；载体 A 的 Send 任务仍全部派发）；**其它 producer 的静态边不抑制**；**多源屏障组不抑制** |
| 载体 A | **不抑制** ⇒ 标准入参那次**照常发生**（**叠加** · 上游 E-2 同款） |

### 5.4 落回（D-09）

| 字段 | 口径 |
|---|---|
| `node_versions[目标]` | **按成功执行次数**递增（同一节点一轮内 N 次 ⇒ **+N**） |
| `dynamic_edges[目标]` | **TaskId 序最后一个**任务的 `gotos` |
| `fanout[产生者 TaskId]` | 该任务本次产生的 fan-out 载荷（供**下一轮**消费 · 消费后清空） |

### 5.5 `executed`（D-10）

| 口径 | 内容 |
|---|---|
| 成员 | **每个成功启动的任务**一个条目 ⇒ 同一节点名**可重复**（上游 `snapshot.tasks` **同款**） |
| 顺序 | **TaskId 序**（标准触发任务按目标节点名序 → fan-out 任务按产生者 TaskId 序 · `Send` 序号） |
| 被取消的任务 | **不计入**（从未被启动 · B12F1 裁定 22 同款） |

---

## §6 契约层（L1）的改动面（**2026-12-04 现行**）

| # | 改动 | 口径 |
|---|---|---|
| 6.1 | `Send` 的**类型定义**在 `freegraph/contracts/types.py`（**与 `Command` 同模块** · 照抄上游） | 门面 `freegraph.graph.Send` 的**导出名不变**，且 **`graph.Send is contracts.Send`（同一类对象）**；**现行载体**：**可变 + 可哈希 + 三字段**（`node` / `arg` / `timeout` · `timeout` keyword-only）——⚠️ 旧「字段 / 构造 / 哈希形态逐字不变（frozen）」是 **2026-11-14 历史**，已由 B1F1 2026-12-03 取代 |
| 6.2 | `Command.goto` 的注解与缺省 | `str \| Send \| Sequence[str \| Send] \| None = ()`；`Command()` 合法；显式 `None` 容忍；`()` / `None` / 未给三者**载体值可区分**、运行期同为「不跳转」 |
| 6.3 | `NodeFunc.__call__` 的返回联合 | **增补** `Send` / `list[Send]` / `tuple[Send, ...]` ⇒ 七形态（**协议 MUST 与运行时一致**）；`list[Command \| StateDict]` 与 `list[Send]` MUST **分开**，**MUST NOT** 写成 `list[Command \| StateDict \| Send]`（那会允许运行时必拒绝的混合列表） |
| 6.4 | `freegraph.contracts.__all__` | **23**（权威 = `public-api.md` §0；`Send` + `TimeoutPolicy` 在内）——⚠️ 旧「20 → 21」是 **2026-11-14 历史** |
| 6.5 | `NodeFunc` docstring / C5 注记 | **增补**「经 `Send` 调用的目标节点入参 = `arg` 原样（可为非 `dict` / `None`）⇒ 稀疏 `dict` 注记只适用于标准触发 / `goto`」（**F-11 / H3**） |
| **6.6** | **fan-out 描述符 / timeout 携带（2026-12-04 新增）** | 见 **§9**：5 个必需键 + JSON-safe 投影 + 5 条导出路径；`Send.timeout` **原样携带**（`null` = 未提供，键恒在）；**执行归 B29F1** |

⚠️ 6.1…6.6 是**破 L1 冻结面 / 导出面** ⇒ 走宪法 v1.8.0「破冻结面的三条」（回溯修订 + 上游对照 + **发起者追认**）。
⚠️ **现行**：L1 **23**；本 feature **不新增公开符号**；`TraceRecord.fanout` 是 **L5 字段**、不是公开符号。

---

## §7 校验规则与不变量（**索引**）

- **校验规则**（**V-15…V-24**）⇒ 见 [../data-model.md](../data-model.md) §5 + **§8.6**（**逐条**）。
- **不变量**（**I-1…I-14** + **I-EXPORT-1…I-EXPORT-6**）⇒ 见 [../data-model.md](../data-model.md) §6 + **§8.5**。

---

## §8 与既有 feature 的边界（**MUST NOT** 越界）

| 主题 | 归属 |
|---|---|
| 条件边返回 `Send` 的运行期语义 | **B8F1**（下游承接 **D-1** · **B8F1 已交付**；B11F1 仅负责 `START` 描述符导出） |
| 静态中断点 × fan-out | **B13F1**（下游承接 **D-7**） |
| pending writes 的持久化 | **B14F1**（下游承接 **D-3**） |
| `task_id` / 任务现场 / `.id` 的持久化口径 | **B10F1 契约回溯修订**（**F-13 / T-14**）· B14F1 / **B15F1** 承接（**D-3 / D-8**） |
| `TraceRecord.fanout` / JSONL / 查询 | **B19F1 / B20F1 / B20F2**（**F-28 / F-29 / F-30**） |
| OTLP / LangFuse（`freegraph.fanout.*`） | **B35F1**（+ **B21F1**，**GAP-5**） |
| `Send` 的**载体**（可变 / 可哈希 / `timeout`） | **B1F1 2026-12-03 已交付**（X-5 关闭）；本 feature **不再改载体** |
| `Send.timeout` 的**执行**（计时 / 取消 / 回退节点策略） | **B29F1（v1 第 18 步）**（**GAP-1**） |
| 跨子图 `Send` / `Command.PARENT` | **B27F1（v1 第 22 步）**（**GAP-2**）；本 feature 仅显式失败并点名 |
| async fan-out | **B30F1（v1 第 29 步）**（**GAP-3**） |
| IDE / RPA SDK | **B34F1（v1 第 28 步）**（**GAP-4**） |
| `recursion_limit` | **B13F1**（下游承接 **D-2**） |
| 构建器（`add_node` / `add_conditional_edges`） | **B6F1**（下游承接 **D-6**） |

---

## §9 2026-12-04 增量 · fan-out 描述符与导出契约（**逐字**）

> **权威**：spec 的 `## 2026-12-04 …（增量）` §C；本节是它的可执行化。
> **性质**：**只增**字段 / 路径；运行期 fan-out 语义**不变**。

### 9.1 描述符（canonical）

```json
{
  "producer_task_id": "fan",
  "producer_node": "fan",
  "target": "worker",
  "send_index": 0,
  "timeout": null,
  "arg": {"n": 1}
}
```

| 键 | 类型 | 必填 | 语义 |
|---|---|---|---|
| `producer_task_id` | `str` | ✅ | 节点任务 = 节点名；fan-out 任务 = `f"{节点名}:{TaskId}"`；`START` 条件边 = `"__start__"`。**来源 = `_FanOut.producer_task_id`**（产生轮由 `task_key` 捕获；下一轮直接读，不得重新推导） |
| `producer_node` | `str` | 可选 | 产生者节点名；`START` ⇒ `"__start__"` |
| `target` | `str` | ✅ | `Send.node` 逐字 |
| `send_index` | `int` | ✅ | 载荷内 **`Send` 序号**（0 起；不含 `goto` 节点名）；若产生者返回命令列表，在**整个 producer 结果的全部 `Send`** 上统一编号 0..N-1 |
| `timeout` | `object \| null` | ✅（键恒在） | `null` = 未提供；否则 `{"run_timeout": float \| null, "idle_timeout": float \| null, "refresh_on": "auto" \| "heartbeat"}` |
| `arg` | 任意 JSON 值 | ✅ | best-effort 投影（**非**运行期原对象） |

### 9.2 `timeout` / `producer_task_id` 携带

- `_FanOutTask` **增 `timeout: TimeoutPolicy | None`**；`_FanOut` **增 `producer_task_id: str`**
  （产生轮由 `_commit_outcome` 的 `task_key` 捕获；`START` = `"__start__"`）；`make_fanout` 从
  `send.timeout` 复制；`encode_fanout` / `decode_fanout` 保留 `timeout` / `producer_task_id`
  （`timeout` 缺键 ⇒ `None`，**不伪造**；**旧快照解码宽容**：`producer_task_id` 缺键 ⇒ **跳过该 `_FanOut`
  条目（其全部 tasks 不恢复）并 `warnings.warn` 记录诊断**，**MUST NOT** 因旧快照阻断恢复、**MUST NOT**
  伪造新值；**新生成描述符 / 导出副本** MUST 强制该键齐备）。
- L2 侧 `TaskTraceMeta` **增 `fanout` 字段**，`build_trace_payload` 原样输出；L5 侧
  `_producer.py` MUST 从 payload 读取 `fanout` 并传给 `TraceRecord.fanout`。
- **MUST NOT 静默丢弃**；`timeout=null` 表示未提供（**不是**「字段不存在」）。
- **执行归 B29F1**：`Send.timeout` 优先、缺省回退目标节点策略（上游 `_algo.py:1104`）。

### 9.3 `arg` 投影（best-effort）

JSON 原生 → 原值；非有限 float → `"NaN"` / `"Infinity"` / `"-Infinity"`；`to_jsonable()` → 递归；
Mapping → `dict[str, projected]`（键冲突后写覆盖）；list/tuple 保序；set 排序；其它 / 循环 / 超深 →
`repr`（`repr` 抛错 ⇒ `<类型名>`）；深度上限 32；**异常不中断运行**。
**运行期 `arg` 仍逐字传给目标节点**；投影只作用于导出副本。钩子为**内部**可替换函数，**不新增公开符号**。

### 9.4 导出路径

| 路径 | 字段 | owner |
|---|---|---|
| **L2 → L5 描述符链路** | `_span_hook.TaskTraceMeta.fanout` + `build_trace_payload` → `_producer.TraceRecord.fanout` | **B11F1**（L2 侧）· **B19F1**（L5 字段 / 构造） |
| `TraceRecord.fanout` | `Mapping[str, Any] \| None`；标准任务 `None`；**13 → 14**（位置在既有 13 字段后、缺省 `None`） | B19F1 |
| `TraceRecord.to_jsonable()` | `fanout` 原样；fan-out `input_state` 按 9.3 投影 | B19F1 |
| B20F1 JSONL | `kind="trace_record"` 行含 `fanout`；「13 字段」→ **14** | B20F1 |
| B20F2 查询 | 结果含 `fanout`；不重命名 / 不丢弃 | B20F2 |
| OTLP / LangFuse | `freegraph.fanout.producer_task_id` / `.producer_node` / `.target` / `.send_index` / `.timeout`（JSON 串）/ `.arg`（JSON 串） | B35F1 + B21F1 |
| `stream(mode="tasks")` | **不内联**；按 I-EXPORT-4 join | B8F2（边界） |

**I-EXPORT-4 公式**：标准 `task_id == name == path[0]`；fan-out `task_id == f"{name}:{path[-1]}"` 且
`PregelTask.id == f"{TraceRecord.superstep}:{path[-1]}"`。⚠️ `PregelTask.id` 含 `superstep:` 前缀，
**不是**持久化 `task_id`。

> **SC-027 判定分段**：**本地段（B11F1 / T100）**只断言 **L2** `TaskTraceMeta.fanout` /
> `build_trace_payload` / `_describe_fanout` / 运行期 `arg` / `PregelTask` 的 L2 侧公式；
> **`TraceRecord.fanout` / `TraceRecord.to_jsonable()` 属跨 feature 段**（B19F1），
> T107 集成测试在下游未落地时 `pytest.skip`。

### 9.5 不变量

- **I-EXPORT-1**：每个 fan-out 任务恰有 1 条描述符；标准任务 `None`。
- **I-EXPORT-2**：`timeout` 键恒在（`null` = 未提供）。
- **I-EXPORT-3**：`producer_task_id` / `target` / `send_index` 恒在。
- **I-EXPORT-4**：上述 join 公式 1:1。
- **I-EXPORT-5**：只增；既有 13 个 `TraceRecord` 字段名 / `Span` 11 字段名不改。
- **I-EXPORT-6**：fan-out `input_state` 与 `arg` 用同一投影；运行期对象不变。
