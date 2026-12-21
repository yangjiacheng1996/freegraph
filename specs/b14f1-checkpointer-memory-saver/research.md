# Research · B14F1 · Checkpointer 协议 + `MemorySaver`（快照 + pending writes 双层持久化）

> **输入**：`spec.md`（**唯一权威** · 5 条澄清轮拍板 + 13 条形态锁定裁定 + FR-001…FR-035 +
> SC-001…SC-025 + P-01…P-21 + X-01…X-08）· 宪法 **v1.16.1** · 上游 `langgraph` **1.2.11**
> （取证于 **2026-11-22** · `.venv` 内安装 · 仅差分测试侧使用）。
>
> **判定纪律**（宪法原则 XI）：每条决策先问「上游怎么说」⇒ 上游有答案 ⇒ **照抄**；
> 只在**必须自研区**自研并**如实登记**（spec 的 X-01…X-08）。
> **形态纪律**（原则 XII）：内容照抄 + 形态取最优；快照与写入**分层**，调度账本**一等**，
> `CheckpointTuple` **恰好 3 字段**。

---

## §1 现状盘点（动手前的事实基线）

| # | 事实 | 取证 | 影响 |
|---|---|---|---|
| **F-01** | L1 `Checkpointer` 已是 **8 方法**的结构化协议（`runtime_checkable`），返回类型 `Any` | `src/freegraph/contracts/protocols.py:76-138` | 本 feature **只实现**，L1 零改动 |
| **F-02** | L1 `StateSnapshot` 是 **8 字段**的冻结 dataclass | `src/freegraph/contracts/types.py:260-311` | 读侧载体**直接复用**，零新增快照类型 |
| **F-03** | `RunConfig` 有 **9 字段**（含 `thread_id` / `configurable` / `context` / `metadata` / `tags`） | `src/freegraph/contracts/types.py:151-256` | `snapshot.config` 只承载 `thread_id` + `checkpoint_id`；`context=None` |
| **F-04** | `RunConfig.resolved_thread_id()` 接受顶层 `thread_id` 或 `configurable["thread_id"]` | `src/freegraph/contracts/types.py:245-256` | 统一用该入口取生效线程 id |
| **F-05** | 运行期已有 `run_graph` / `_first_graph` / `_resume_graph` / `_run_graph_loop` / `_run_round` | `src/freegraph/runtime/superstep.py:2060,2314,2410,2490` | 落盘接线的**既有唯一路径** |
| **F-06** | 挂起写已由 B10F1 / B13F1 落地：`_write_suspend` 调 `put` + `put_writes`；`_clear_static_suspension` 写 F-10 完成快照 | `src/freegraph/runtime/superstep.py:2337-2407` | 本 feature **只补**初始 / 每轮 / 错误轮；挂起写仅改为把 `put` 返回的显式 config 传给 `put_writes`，**不改**其快照 / metadata 语义（挂起快照 `tasks=()`） |
| **F-07** | `start_node_span` 已接受 `checkpoint_id` 参数，但运行期调用点传 `None` | `src/freegraph/runtime/_span_hook.py:140-170` · `superstep.py:1460` | 只需把当前 id 传入；`Span` 11 字段零改动 |
| **F-08** | `_run_round` 有三个调用点（`run_super_step` / `run_super_steps` / `_run_graph_loop`） | `superstep.py:1715,1839,2126` | 只增 **keyword-only** 私有参数，缺省不改既有调用 |
| **F-09** | `_run_round` 的 ⑥ 收尾点：真异常 `raise error` **先于** `raise GraphInterrupt(interrupts)` | `superstep.py:1590-1620` | 真异常同现时中断**不会**进入 `_run_graph_loop` ⇒ 需私有收集器 |
| **F-10** | `compile()` 当前接受 + 记录任意 `checkpointer`，不做类型校验 | `src/freegraph/_stategraph.py:1169-1220` | 本 feature 在 L3 边界补校验 |
| **F-11** | `freegraph.graph` 门面 **禁止** import L4 / L5（G18） | `tests/facade/_gatesupport.py` | `MemorySaver` **不**从门面转出 |
| **F-12** | `src/freegraph/persistence/` 已在层注册表登记为 **L4** | `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md` §1 | 新包零注册表改动；G25 可直接判 |
| **F-13** | 当前基线 **2111 passed / 8 skipped**（2026-11-22 实跑） | `.venv/bin/python -m pytest -q --tb=no` | 实施后必须回到全绿（除 skip） |
| **F-14** | README 的 `Checkpointer` 行写「返回类型与载荷形状挂起 B14F1」；边界段写「编译期不做类型校验」 | `README.md:122,167` | R-5：本 feature 落地后更新文档 + 测试文本 |
| **F-15** | `harness/demo/README.md` 的待锁定清单仍列 `MemorySaver` 模块路径；`graph_core.py` 的恢复段仍是 `soft(...)` | `harness/demo/README.md:101,121` · `harness/demo/graph_core.py:392-435` | FR-027：移除待锁定条目 + `soft→check` |

---

## §2 设计决策（D-01…D-20）

### D-01 · L4 包结构与公开面

- **Decision**：新增 `src/freegraph/persistence/`：
  - `__init__.py`：`__all__ = ["MemorySaver", "InMemorySaver", "CheckpointTuple"]`；
  - `_types.py`：`CheckpointTuple`；
  - `memory.py`：`MemorySaver` / `InMemorySaver = MemorySaver`。
  只 import `freegraph.contracts`（L1）+ 标准库；**不** import L2 / L3 / L5。
- **Rationale**：层注册表固定 L4 = `persistence`；门面 G18 禁止转出 L4；上游
  `langgraph.checkpoint.memory` 是独立子包 ⇒ 同构。`CheckpointTuple` 是读侧载体，
  与 `MemorySaver` 同包便于 `get_tuple` 返回。
- **Alternatives considered**：
  - 放 `freegraph.checkpoint` ⇒ 层注册表未登记；新增条目 = 改冻结面。
  - 放 `freegraph.graph` 门面 ⇒ G18 判红。
  - 把 `CheckpointTuple` 放 L1 ⇒ 破 L1 符号面（C19 只要求 `Any` 返回，不要新符号）。
  - 每个 saver 一个模块但共享 `_types` ⇒ 可；本 feature 只有内存 saver，保持最小。

### D-02 · 存储模型：快照 + 写入**分层**

- **Decision**：每 `thread_id` 一份 `_ThreadStore`：
  - `snapshots: dict[str, _StoredCheckpoint]`（快照 8 字段 + 调度账本）；
  - `order: list[str]`（插入序 · 便于 `list` 排序）；
  - `writes: dict[str, dict[tuple[str, int], _StoredWrite]]`（按 checkpoint id 分桶，
    桶内键 = `(task_id, idx)` · 上游同款）；
  - `next_seq: int`（顺位 id 生成）；
  - `latest_id: str | None`。
  `_StoredWrite` 保存 `task_id` / `channel` / `value` / `task_path` / `idx`
  （普通通道 `idx` = 本次调用内位置；保留通道 `idx` = `WRITES_IDX_MAP` 负值）。
- **Rationale**：快照用于「回到某一步」，pending writes 用于「崩溃后重放」⇒ **两种数据**；
  分开存储才能保证 `put_writes` 不污染 `values`，且 `get_tuple` 能按 checkpoint 精确取回。
- **Alternatives considered**：
  - 把写进快照的 `values` ⇒ 违反 FR-003 分层，且无法区分「已合并 / 未落地」。
  - 只存一个扁平列表 ⇒ 无法按 checkpoint 取回 / 删除 / 排序。
  - 用 `metadata` 塞 pending writes ⇒ 借位，违反原则 XII。

### D-03 · checkpoint 顺位 id

- **Decision**：每线程从 `1` 开始，格式 `f"{n:032d}"`；`get_tuple` / `list` / `before`
  按字符串序（== 数值序）比较；`delete_thread` 后重建从 `1` 开始。
- **Rationale**：标准库无 `uuid6`；零填充十进制字符串字典序 == 数值序，满足排序与
  `before` 过滤；内存 saver 无跨进程需求 ⇒ 计数器足够。上游用 `uuid6(clock_seq=step)`
  （`_checkpoint.py:31,209`）⇒ 登记 **X-01**。
- **Alternatives considered**：
  - `uuid4().hex` ⇒ 不可排序，`before` 需额外元数据。
  - `time.time_ns()` ⇒ 同纳秒冲突风险；时钟回拨风险。
  - `uuid1()` ⇒ 依赖 MAC / 时间，且非严格单调；跨平台差异。

### D-04 · 版本命名空间（`get_next_version`）

- **Decision**：`get_next_version(current, channel=None) -> int`：
  `current is None => 1`；`int` 且非 `bool` => `current + 1`；其它 => `TypeError`。
  `put` **原样保存** `metadata["scheduler"]`，**不**调用 `get_next_version` 改写调度版本。
- **Rationale**：B7F1 的 `channel_versions` / `node_versions` 是 `dict[str, int]`；
  上游 `BaseCheckpointSaver.get_next_version` 默认也是 `int+1`（`base/__init__.py:721-740`）。
  若照抄上游 `InMemorySaver` 的字符串形式（`memory/__init__.py:622-630`），会引入第二套
  版本命名空间，导致「触发判定所用版本」与「持久化版本」漂移 ⇒ 登记 **X-02**。
- **Alternatives considered**：
  - 字符串 `<32 位递增>.<16 位随机>` ⇒ 上游内存同款，但与 B7F1 整数版本不一致。
  - 双形态（int 入 int 出 / str 入 str 出）⇒ 增加歧义，SC-004 难判定。
  - 方法抛 `NotImplementedError` ⇒ 协议可用性下降，FR-005 不可满足。

### D-05 · 读侧载体 `CheckpointTuple`

- **Decision**：`@dataclass(frozen=True, slots=True)`，**恰好 3 个公开字段**：
  `snapshot: StateSnapshot` · `pending_writes: tuple[tuple[str, str, Any], ...]` ·
  `scheduler: dict[str, Any]`。不加上游 `.config` / `.checkpoint` / `.metadata` 别名。
- **Rationale**：B10F1 契约 §2 逐字要求三个具名属性；用户已确认选项 A。额外字段会产生
  「两套事实来源」，且上游 `checkpoint` 是 `Checkpoint` TypedDict，与 freegraph 的
  `StateSnapshot` 形态不同 ⇒ 不加别名更清晰。
- **Alternatives considered**：
  - 加上游只读别名 ⇒ 公开面变多，B15F1 需同步两套。
  - 加上游完整第二套结构 ⇒ 两套状态载体，维护成本高。
  - 返回普通 `dict` ⇒ 失去「具名属性」契约与 IDE 可读性。

### D-06 · `put` / `put_writes` 语义

- **Decision**：
  - `put(config, *, values, metadata) -> RunConfig`：校验 `Mapping`；**先深拷贝再落锁提交**；
    生成新 id；`parent_config` = 上一快照 config；返回 `RunConfig(thread_id=..., configurable={"checkpoint_id": id})`。
  - `put_writes(config, *, writes, task_id, task_path="") -> None`：目标 = `configurable["checkpoint_id"]`
    指定的快照（缺 key ⇒ `KeyError`；指定 id 不存在 ⇒ `ValueError` · X-07）；
    去重键 `(task_id, WRITES_IDX_MAP.get(channel, idx))`：普通通道跨调用同 `(task_id, idx)`
    首次生效，保留通道最后生效（**同调用内也覆盖**）；`.pending_writes` 按
    `(task_path, task_id, idx)` 升序（`writes_sort_key`）。
  - `list(config=None, *, filter=None, before=None, limit=None)`：`config=None` 全线程按存储
    **插入序**；同线程 id 降序；`filter` 匹配 metadata 顶层 key；`before` 排除
    `id >= before_id`；`limit<=0` 空；返回迭代器。
  - `get_tuple(config)`：按 `configurable["checkpoint_id"]` 取指定，否则最新；不存在 ⇒ `None`。
  - `delete_thread(thread_id)`：删快照 + 写入 + 内部状态；幂等。
  - `delete_for_runs` / `copy_thread`：存在，v1 `NotImplementedError`（上游内存 saver 同款）。
- **Rationale**：逐条对齐 B10F1 写侧契约与上游 `InMemorySaver` 的读写语义；`put` 返回带
  id 的 config 与上游 `put` 返回 `RunnableConfig` 同款，并给运行期提供 span `checkpoint_id`。
- **Alternatives considered**：
  - `put_writes` 隐式创建快照 ⇒ 历史里出现非执行快照，SC-001 计数不可判定。
  - 普通通道「最后生效」⇒ 与上游 `WRITES_IDX_MAP` 语义不符。
  - `put` 不返回 config ⇒ 运行期需再 `get_tuple` 取 id，多一次读且可能竞态。

### D-07 · `thread_id` 缺失 / 无效

- **Decision**：运行期 `effective_checkpointer` 在生效 `thread_id` 为 `None` / 空串时归一为
  `None`（不调用 saver）；直接调用 `MemorySaver` 的 `get_tuple` / `put` / `put_writes` /
  `list(config)` ⇒ `ValueError`。`list(None)` 不需要 `thread_id`。
- **Rationale**：SC-005 要求「注入 checkpointer 不改变执行结果」；无 `thread_id` 时无法定义
  会话，静默共享会话更危险。上游缺 `configurable["thread_id"]` 抛 `KeyError` ⇒ 本 feature
  用更明确的 `ValueError` ⇒ 登记 **X-03**。
- **Alternatives considered**：
  - 自动生成临时 `thread_id` ⇒ 用户拿不到 id，无法取回。
  - 固定匿名 id ⇒ 多个无会话运行共享状态。
  - 直接抛 `ValueError` ⇒ 改变「不挂 saver 也能跑」的既有行为（SC-005 红）。

### D-08 · 每轮快照持久化策略

- **Decision**：
  - **全新会话**：在第一个 `_run_round` **之前**写一条**惰性初始快照**（`next` = 第一轮触发集）；
    若先命中 `interrupt_before`，由挂起写**兼任**初始快照（不重复）。
  - **每轮执行完成**（合并成功后）：写一条每轮快照；`next` = 下一轮触发集（收敛 ⇒ `()`）；
    `interrupts=()`；`tasks` = 本轮 `PregelTask`；`scheduler` = `state.to_checkpoint()`。
  - **动态中断**：`_write_suspend` 的挂起写就是该轮快照；不再写每轮快照；`tasks=()`。
  - **静态 `interrupt_after`**：挂起写**代替**该轮每轮快照；`tasks=()`。
  - **静态 `interrupt_before`**：挂起写计入「待执行轮」；首轮前命中时兼作初始快照；`tasks=()`。
  - **`static_resume` 完成**：最后一轮跳过每轮 `put`，由 B13F1 的 `_clear_static_suspension`
    写一次 F-10 完成快照（不重复 / 不冲突）。
  - **收敛空轮**：不产生快照。
  - **会话连续 / 恢复**：不写新的初始快照；从历史快照的 id 开始，后续按每轮 / 挂起写。
- **Rationale**：用户已确认选项 A；该策略让 SC-001 / SC-015 的计数可判定，且不重复。
- **Alternatives considered**：
  - 每事件都写 ⇒ 历史出现重复快照。
  - 只写挂起快照 ⇒ 失去逐步历史。
  - 只写每轮快照、静态挂起复用上一轮 ⇒ 挂起现场不完整。

### D-09 · 「真异常 + 中断同现」的留痕机制

- **Decision**：新增 L2 私有 `runtime/_checkpoint.py` 的 `ContextVar`（如
  `_ROUND_INTERRUPTS`）作为**本轮中断收集器**。`_run_graph_loop` 在调用 `_run_round` 前
  set 收集器；`_run_round` 在 ⑥ 发现「有真异常 + 有中断」时，把
  `[(task_key, (payload,)), ...]` 写入收集器，然后**照旧** `raise error`；
  `_run_graph_loop` 捕获后，先用 `put_writes` 留痕，再原样 `raise error`。
  `_run_round` 的返回类型 / 既有异常对象**零改动**。
- **Rationale**：上游 `_runner.py:588-591` 在真异常抛出前写中断到 checkpoint；本 feature
  需要同样的**留痕**，但不能把中断塞进异常（B12F1 裁定 10 / 原则 XI ③）。
  contextvar 是纯内部机制，不改变用户可见行为。
- **Alternatives considered**：
  - 在异常上加私有属性 ⇒ 仍是「在异常上挂数据」，违反 B12F1 的「不自创留痕形态」精神。
  - 改 `_run_round` 返回私有结果对象 ⇒ 波及两个低层入口，改动面大。
  - 把中断写进 `SchedulerState` ⇒ 违反「不自创持久化载体」。

### D-10 · 节点 span 的 `checkpoint_id`

- **Decision**：`_run_round` 增 keyword-only `checkpoint_id: str | None = None`；
  `_bind` 调 `start_node_span(..., checkpoint_id=checkpoint_id)`。`_run_graph_loop` 维护
  `current_checkpoint_id`：
  - 全新会话：初始 `put` 返回的 config 的 id；
  - 恢复 / 会话连续：历史 `snapshot.config.configurable["checkpoint_id"]`；
  - 每个每轮 / 挂起写之后：更新为最新 `put` 返回的 id；
  - 无 saver / 无 thread_id：`None`。
- **Rationale**：`start_node_span` 已有该参数（F-07）；不新增 `Span` 字段、不改 B18F1 的
  子 span 继承逻辑。上游节点 span 的 `checkpoint_id` 也来自当前 checkpoint。
- **Alternatives considered**：
  - 在 `Span` 上加新字段 ⇒ 破 11 字段冻结面。
  - 运行期全局变量 ⇒ 并发不安全。
  - 在每个节点执行后查 `get_tuple` ⇒ 额外 O(N) 读，且与执行的 checkpoint 时点不一致。

### D-11 · `checkpoints` 事件数据源

- **Decision**：`MemorySaver(*, on_checkpoint: Callable[[StateSnapshot], None] | None = None)`。
  每次成功 `put` 后，**释放锁**，把一份**深拷贝**的 `StateSnapshot` 交给回调；回调异常
  吞掉（不传播、不回滚）。`list()` 提供历史枚举。**不**改 `StreamSession`。
- **Rationale**：用户确认选项 A；不依赖 L5；测试可直接计数；失败隔离与 trace sink 同款。
  D-2 只要求数据源；消费端接线归 B8F2 / B15F1。
- **Alternatives considered**：
  - 只给 `list()` ⇒ 运行中无法实时收到事件。
  - `subscribe()` / `iter_checkpoints()` ⇒ 需管理订阅生命周期，API 更大。
  - 内部事件队列 + `drain_events()` ⇒ 调用方需轮询，且队列无界增长风险。

### D-12 · `snapshot.config` 与 `context`

- **Decision**：`snapshot.config = RunConfig(thread_id=<生效 id>,
  configurable={"checkpoint_id": <新 id>})`；`context=None`；**不复制**调用方的
  `metadata` / `tags` / 其它 `configurable` 键。`metadata` 存 `put` 传入的深拷贝，
  **不**注入 `context`。恢复时不从快照还原 `context`。
- **Rationale**：上游 `InMemorySaver.put` 返回的 config 只含 `configurable` 的
  `thread_id` / `checkpoint_ns` / `checkpoint_id`；freegraph 无 `checkpoint_ns` ⇒
  最小形态 = `thread_id` + `checkpoint_id`。B8F3 D-1 / D-3 明确 `context` 不持久化。
- **Alternatives considered**：
  - 复制整个调用方 config ⇒ `context` 可能落盘，违反 B8F3。
  - 把 `context` 塞进 `configurable` ⇒ 明确禁止。
  - 把 `scheduler` 从 `metadata` 移除、只留 `.scheduler` ⇒ 违反 B10F1 的 metadata 形状。

### D-13 · 编译期 `checkpointer` 校验

- **Decision**：在 `_stategraph.py` 新增私有 `_validate_checkpointer(checkpointer)`：
  - `None` / `True` / `False` ⇒ 接受；
  - `isinstance(checkpointer, Checkpointer)` ⇒ 接受；
  - 其它 ⇒ `TypeError`（消息点名期望 `BaseCheckpointSaver` 等价物 / `True` / `False` / `None`）。
  `compile()` 在构造 `CompiledGraph` 前调用；**不改**记录方式。
- **Rationale**：B7F2 D-4 要求补上游同款校验；L3 不能 import L4（向上 import 违规），
  故校验用 L1 的 `runtime_checkable` 协议 + 私有函数。`True` / `False` 是上游允许的哨兵；
  freegraph v1 无子图，运行期视为无 saver（X-06）。
- **Alternatives considered**：
  - 在 L4 提供 `ensure_valid_checkpointer` 让 L3 import ⇒ L3 → L4 违规。
  - 改 L1 协议/新增函数 ⇒ 破 L1 符号面。
  - 只在运行期校验 ⇒ B7F2 D-4 未消解，用户错误延迟暴露。

### D-14 · 失败信号

- **Decision**：非法参数用内置 `TypeError` / `ValueError`，消息点名参数；深拷贝失败原异常
  传播；不新增 L1 异常；无 I/O ⇒ 无 `OSError` / 超时类失败。
- **Rationale**：spec 裁定 13；B1F1 的异常面零改动。
- **Alternatives considered**：
  - 新增 `CheckpointError` ⇒ 破 L1 异常面 / 需契约修订。
  - 吞掉深拷贝错误 ⇒ 存储半成品或共享引用，违反 FR-031。

### D-15 · 运行期归一化 `checkpointer`

- **Decision**：`run_graph` 入口调用 `effective_checkpointer(checkpointer, run_config)`：
  - `None` / `True` / `False` ⇒ `None`；
  - 生效 `thread_id` 为 `None` / 空串 ⇒ `None`；
  - 否则返回原对象（**鸭子类型**；**不在运行期判 `isinstance(..., Checkpointer)`**）。
  下游所有 `get_tuple` / `put` / `put_writes` 只看归一化后的值。
- **Rationale**：一处归一化，避免在每个调用点重复判 bool / thread_id；`True` / `False`
  不会在运行期触发 `AttributeError`；无 `thread_id` 时 SC-005 保持。
  **运行期不判协议**是刻意取舍：L2 的既有测试桩（`StubCheckpointer` / `_ProbeCheckpointer`）
  只实现恢复路径用到的 3 个方法（B7F3 的 F-05 冻结），若运行期判 8 方法会被归一为 `None`
  而破坏既有测试与差分；协议校验只在 **L3 `compile()`** 边界（FR-010）完成。
- **Alternatives considered**：
  - 运行期判 8 方法协议 ⇒ 既有 3 方法桩全部失效，红点不可控。
  - 每个调用点各自判断 ⇒ 容易漏；行为不一致。
  - 在 `CompiledGraph.invoke` 归一化 ⇒ L3 需知道 bool 语义；且 `run_graph` 仍可能被直接调用。

### D-16 · 初始快照的「惰性」实现

- **Decision**：`_run_graph_loop` 增 `is_fresh: bool`（仅 `_first_graph` 的 `history is None`
  路径为 `True`）。在static_before 检查之后、`_run_round` 之前，若 `is_fresh` 且尚未写初始
  快照 ⇒ `put_initial(...)`，并更新 `current_checkpoint_id`。static_before 命中时直接
  `_write_suspend(...)` 并返回，不写初始。
- **Rationale**：静态 before 首轮前命中时快照数应为 1（挂起写兼任初始），惰性写保证不重复。
- **Alternatives considered**：
  - 进入 `_run_graph_loop` 立即写初始 ⇒ 静态 before 首轮命中时出现 2 条，SC-001 红。
  - 不写初始 ⇒ SC-001 的「+1」缺少载体。

### D-17 · 每轮快照的 `next` 计算

- **Decision**：每轮合并成功后，先算 `next_nodes = _determine_triggers(spec, state)`（以及
  `state.fanout` 的目标）；若 `interrupt_after` 命中 ⇒ 用该 `next_nodes` 写挂起快照；
  否则写每轮快照；若 `next_nodes` 为空且无 fanout ⇒ 每轮快照的 `next=()`，下一轮循环收敛
  退出；`static_resume` 且收敛 ⇒ 跳过该每轮 `put`，由 F-10 写完成快照。
- **Rationale**：`next` 必须反映「下一步要执行的节点」，不能只写 `()`；`_determine_triggers`
  是既有纯函数（F-05），提前调用不改变状态。
- **Alternatives considered**：
  - 只在下一次循环顶部写上一轮快照 ⇒ 收敛时没有 `next=()` 的终态快照。
  - 每轮都写 `next=()` ⇒ B15F1 的 `get_state().next` 错误。

### D-18 · `put` 的原子性

- **Decision**：在锁外完成所有校验与深拷贝，构造 `_StoredCheckpoint` / 新 `StateSnapshot`；
  然后在锁内一次性更新 `snapshots` / `order` / `latest_id` / `next_seq`；最后释放锁并调用
  `on_checkpoint`。任一步失败 ⇒ 不修改存储。
- **Rationale**：FR-031 要求「要么完整提交，要么完全不变」；深拷贝在锁外可减少锁持有时间。
- **Alternatives considered**：
  - 先写存储再深拷贝 ⇒ 失败留下半成品。
  - 全程持锁深拷贝 ⇒ 锁持有时间长，回调可能阻塞。

### D-19 · 差分测试的组织

- **Decision**：新增 `tests/differential/test_b14f1_checkpoint_parity.py`，用
  `pytest.importorskip("langgraph")`；D-01…D-15 直接对跑 freegraph `MemorySaver` +
  `run_graph` 与上游 `InMemorySaver` + `StateGraph.compile()`；比较快照计数 / `values` /
  `next` / pending writes / 恢复结果 / 静态挂起 / fan-out / 屏障 / 真异常留痕 / 编译期校验。
  既有 `parity_probe.py` **只改** D-77 的判词（R-1），不改其它场景。
- **Rationale**：新文件隔离 checkpoint 语义，避免 2,700+ 行探针的耦合；上游缺席 skip 纪律不变。
- **Alternatives considered**：
  - 全部塞进 `parity_probe.py` ⇒ 改动面大、既有场景风险。
  - 只做 freegraph 内部测试 ⇒ 无法证明上游同款（宪法原则 XI）。

### D-20 · 行数与范围

- **Decision**：按 spec 的 1,200 行（实现 560 / 测试 640）排期；实施期实测超支 MUST 在
  `tasks.md` §行数预算表登记（R-7），**不**削减 FR / SC。
- **Rationale**：运行期接线 + 差分探针 + 冻结断言回溯修订可能超预算；透明登记优于悄悄超支。
- **Alternatives considered**：
  - 先砍测试 ⇒ 判据不可测（违反原则 VI）。
  - 先砍差分 ⇒ 无法证明上游同款（违反原则 XI）。

---

## §3 上游取证摘要（`langgraph` 1.2.11）

| 语义 | 锚点 |
|---|---|
| `PendingWrite` 三元组 / 排序 | `checkpoint/base/__init__.py:32` · `:185-196`（`writes_sort_key`） |
| `WRITES_IDX_MAP`（去重索引） | `checkpoint/base/__init__.py:815-824` |
| `Checkpoint` / `CheckpointTuple` | `checkpoint/base/__init__.py:93-147` |
| `BaseCheckpointSaver` 8 方法 | `checkpoint/base/__init__.py:199,262,277,301,324,344,355,374,721` |
| `InMemorySaver` / 别名 | `checkpoint/memory/__init__.py:34,634` |
| `get_tuple` / `list` / `put` / `put_writes` / `delete_thread` | `checkpoint/memory/__init__.py:239,321,430,476,514` |
| `get_next_version` | `checkpoint/base/__init__.py:721-740`（默认 int）· `checkpoint/memory/__init__.py:622-630`（字符串） |
| checkpoint id 生成 | `pregel/_checkpoint.py:31,209`（`uuid6`） |
| 中断写 pending writes / 真异常优先 / 合并中断 | `pregel/_runner.py:588-591,687,690` |
| `checkpoints` 事件 | `pregel/_loop.py:631-636` · `pregel/debug.py:144-185` |
| `StateSnapshot` 8 字段 | `types.py:684-701` |
| 编译期校验 | `types.py:109-118` · `graph/state.py:1179,1234` |
| 保留通道名 | `_internal/_constants.py:9,11,13,17` |
| `True` / `False` 运行期分支 | `pregel/main.py:2579-2583` |

---

## §4 与 spec 的对应

| research 决策 | spec 落点 |
|---|---|
| D-01 / D-05 | 裁定 1 / 3 · FR-001 / FR-009 / FR-011 |
| D-02 / D-06 | 裁定 6 · FR-003 / FR-013 / FR-015 / FR-016 |
| D-03 / D-04 | 裁定 4 · FR-005 · SC-004 |
| D-07 | 裁定 7 · FR-018 · X-03 |
| D-08 / D-16 / D-17 | 裁定 5 · FR-002 / FR-019 · SC-001 / SC-015 |
| D-09 | 裁定 10 · FR-021 · SC-018 |
| D-10 | 裁定 11 · FR-022 · SC-019 |
| D-11 | 裁定 11 · FR-023 · SC-020 |
| D-12 | 裁定 12 · FR-024 · SC-021 |
| D-13 | 裁定 2 · FR-010 · SC-013 |
| D-14 | 裁定 13 · FR-031 |
| D-15 | 裁定 2 / 7 · FR-007 / FR-018 |
| D-18 | FR-031 · SC-002 |
| D-19 | FR-033 / FR-035 · SC-025 |
| D-20 | R-7 · tasks 行数预算 |

---

## §5 增量研究（2026-12-07 · D-21…D-30）

> **历史基线**：§1–§4 是 2026-11-22 的取证与设计决策；**本节只补 delta，不改写历史**
> —— §1 的 F-01…F-15 · §2 的 D-01…D-20 · §3 锚点表 · §4 对应表**逐字保留**（含 D-06 里
> 「`delete_for_runs` / `copy_thread` v1 `NotImplementedError`」的历史记录，其现行口径以本节为准）。
> **上游版本**：`langgraph` **1.2.11** · 本节所有行号均为 **2026-12-07 重测真值**，
> 路径相对 `.venv/lib/python3.11/site-packages/`。
> **编号说明**：本节的 `D-21…D-30` 是 **research 决策编号**；spec 的「增量差分场景」
> `D-16…D-27` 是 **测试场景编号**（接 D-15 · 落 `tests/differential/`）—— 两套编号**互相独立**，MUST NOT 混用。

### 5.1 上游取证真值（2026-12-07 重测 · 取代 §3 中同点行号）

**十三法 · `langgraph/checkpoint/base/__init__.py`**：

| # | 成员 | 锚点 | 备注 |
|---|---|---|---|
| 1 | `config_specs` | `base/__init__.py:241` | `@property` = `:241` · `def` = `:242`；缺省 `return []` |
| 2 | `get` | `base/__init__.py:250` | 实现体即 `if value := self.get_tuple(config): return value.checkpoint` |
| 3 | `get_tuple` | `base/__init__.py:262` | |
| 4 | `list` | `base/__init__.py:277` | |
| 5 | `put` | `base/__init__.py:301` | |
| 6 | `put_writes` | `base/__init__.py:324` | |
| 7 | `delete_thread` | `base/__init__.py:344` | |
| 8 | `delete_for_runs` | `base/__init__.py:355` | docstring `:355-372` · 实现体 `raise NotImplementedError` |
| 9 | `copy_thread` | `base/__init__.py:374` | docstring `:374-396` · 实现体 `raise NotImplementedError` |
| 10 | `prune` | `base/__init__.py:398` | docstring `:398-439` · 实现体 `raise NotImplementedError` |
| 11 | `get_delta_channel_history` | `base/__init__.py:607` | 实现体 `:649-676` · Beta 警告 `:611-618` |
| 12 | `get_next_version` | `base/__init__.py:721` | 默认 int 命名空间（§2 D-04） |
| 13 | `with_allowlist` | `base/__init__.py:742` | 实现体 `:743-751` |

**载荷 / 元数据 / 写侧锚点**：

| 语义 | 锚点 |
|---|---|
| `Checkpoint` TypedDict（**7 字段** · `v` / `id` / `ts` / `channel_values` / `channel_versions` / `versions_seen` / `updated_channels`） | `checkpoint/base/__init__.py:93-125` |
| `CheckpointTuple`（**5 字段** NamedTuple · `config` / `checkpoint` / `metadata` / `parent_config` / `pending_writes`） | `checkpoint/base/__init__.py:140-147` |
| `DeltaChannelHistory`（`writes: list[PendingWrite]` 必有 + `seed: NotRequired[Any]` · Beta 警告） | `checkpoint/base/__init__.py:150-182`（Beta 警告 `:152-156`） |
| `CheckpointMetadata.counters_since_delta_snapshot`（`dict[str, tuple[int, int]]` = `(updates, supersteps)` · Beta 警告 · JSON 落盘为 2 元列表）· `run_id: str` | `checkpoint/base/__init__.py:62-81`（Beta 警告 `:65-67`）· `run_id` = `:60-61` |
| `get_delta_channel_history` 基类实现体（空 channels ⇒ `{}`；走 `parent_config` **非** `list(before=)`；`pending_writes` 逆序累积后整体 `reversed`；每通道在**最近有值祖先**处终止并以其作 `seed`；`seed` **仅命中时出现**；每祖先只访问一次） | `checkpoint/base/__init__.py:649-676` |
| `DeltaChannel` Beta 警告 | `channels/delta.py:29-37` |
| `from_checkpoint`（三形态：MISSING ⇒ 空实例 / `_DeltaSnapshot(v)` ⇒ 取 `.value` / 普通值（迁移）⇒ 直接用） | `channels/delta.py:118-137` |
| `replay_writes`（祖先写入旧→新**一次** reducer 调用；`Overwrite` 作重置点，只回放到其后的写入） | `channels/delta.py:139-157` |
| `checkpoint()` **恒返回 MISSING**（docstring `:196-200` 明写「Snapshot decisions live in `create_checkpoint`（which has the channel version）and write `_DeltaSnapshot(ch.get())` directly into `channel_values`」） | `channels/delta.py:193-202` |
| `_DeltaSnapshot` 的来源（`from langgraph.checkpoint.serde.types import _DeltaSnapshot`） | `channels/delta.py:9` |
| `_DeltaSnapshot` blob 的**实际写入点**（`values[k] = _DeltaSnapshot(ch.get())` · 在 `create_checkpoint` 内 · **不在 saver 内**） | `pregel/_checkpoint.py:201` |
| 快照触发（`updates >= ch.snapshot_frequency` **或** `supersteps >= DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT`（缺省 **5000**）） | `pregel/_checkpoint.py:50-79`（`delta_channels_to_snapshot`） |
| `finish()` 驱动版本推进（注释 `:335`「notify all channels of finish」· 判定 `:338` · 赋值 `:339`） | `pregel/_algo.py:335-343` |

**`InMemorySaver` 覆写面（`checkpoint/memory/__init__.py` · 全 **707** 行）**：

- **覆写**：`get_delta_channel_history :152`（性能覆写 · 实现体 `:155-232` · 注释 `:161-166` 说明
  「blob 是其祖先处的值、该祖先自己的 writes 仍被收集」）· `get_tuple :239` · `list :321` ·
  `put :430` · `put_writes :476` · `delete_thread :514` · `get_next_version :622`（**字符串**形式）。
- **未覆写**（实测调用**全部抛 `NotImplementedError`**）：`delete_for_runs` · `copy_thread` · `prune`。
- **走基类实现**：`config_specs` · `get` · `with_allowlist`。

**`DeltaChannel` 三条 docstring 语义规格**（自研三法的唯一依据 · D-21 / D-22 / D-27）：

| 方法 | docstring 规格 |
|---|---|
| `delete_for_runs`（`base:355-372`） | 删除**关联给定 run ID** 的全部 checkpoint 与 writes；含 `DeltaChannel` 警告——删除**仍活线程的祖先** `checkpoint_writes` 或**唯一的** `_DeltaSnapshot` blob 会破坏重建。 |
| `copy_thread`（`base:374-396`） | 把 source 的全部 checkpoint 与 writes 复制到 target；`DeltaChannel` **硬要求**——必须复制**完整父链**（全部祖先 checkpoint 及其 `checkpoint_writes`），只复制头快照会让 target 的 `DeltaChannel` 状态**不可重建**。 |
| `prune`（`base:398-439`） | `strategy` 两值：`"keep_latest"`（每命名空间只保留最新）/ `"delete"`（全部删除）。`DeltaChannel` 警告给出**三条安全策略**：① 从保留点回溯并保留到最近含 `_DeltaSnapshot` 的祖先及其 writes；② 在保留点上**强制写新快照**（重写 `channel_values[k] = _DeltaSnapshot(value)`）再裁剪；③ **跳过使用了 `DeltaChannel` 的线程**直到前两条实现。naive `keep_latest` 会切断祖先链 ⇒ delta 通道**静默重建为空**（不报错、`get_delta_channel_history` simply 不返回 `seed`）。 |

### 5.2 `COMPAT.md` 的「2026-12-04 订正」是**错误订正**（MUST 登记）

- `COMPAT.md:279`（「**B2F1 增量的上游行号订正**（2026-12-04 · 实测 `langgraph 1.2.11`）」）给出的
  `config_specs :219` / `get :227` / `prune :374` / `get_delta_channel_history :582` /
  `with_allowlist :713`，以及 `get_tuple :239` / `list :253` / `put :277` / `put_writes :300` /
  `delete_thread :320` / `delete_for_runs :331` / `copy_thread :350` / `get_next_version :692`
  —— **与实装 1.2.11 全部不符**，属**错误订正**，MUST NOT 再作为取证来源。
- 被它「订正」掉的 `COMPAT.md:46`（`## v1 圆满清单` 的 **B14F1** 行）所引
  `checkpoint/base/__init__.py:355,374,398,607,742` **反而正确**（== 本节 §5.1 的真值）。
- ⇒ **本文件 §5.1 是本 feature 的唯一行号权威**；`COMPAT.md` 的订正段与 `:46` 行的对齐
  属**实现轮同批文档修订**，且 MUST 以本节的实测行号为准（**MUST NOT** 反向以 `:279` 覆盖 `:46`）。

### 5.3 增量设计决策（D-21…D-30）

### D-21 · 三法自研的语义依据

- **Decision**：`delete_for_runs` / `copy_thread` / `prune` 上游 `InMemorySaver` **无实现**
  （实测三者均未覆写 · `memory/__init__.py` 全 707 行 · 基类只 `raise NotImplementedError`
  · `base/__init__.py:355` / `:374` / `:398`），但上游 **docstring 即语义规格**（§5.1 末表）
  ⇒ freegraph **按 docstring 自研真实现**，并登记 **X-09**「`DIFF · 上游无实现`」
  （**非**「更严」——上游是**能力缺位**）。
- **Rationale**：发起者 v1.0 圆满定义第 3 条「**数据可导出、可被调用**」的位阶**高于**
  「上游同构」的字面读法；与上游一致地抛异常 = **把 stub 换措辞** ⇒ COMPAT 功能域 **D 行永不销账**。
- **Alternatives considered**：
  - 只实现有上游实证的三法（`get` / `with_allowlist` / `get_delta_channel_history`），三法维持
    `NotImplementedError` 并请 COMPAT 回头改销账措辞 ⇒ **否决**：与 v1 圆满目标冲突。
  - 完全逐字同构（三法就是抛异常）⇒ **否决**：同上。
  - 越层照抄上游实现 ⇒ **否决**：违**零依赖红线**（宪法原则 XI「不抄依赖」）。
- **与 spec 的对应**：增量裁定 14 · FR-104 / FR-105 / FR-106 / FR-107 · X-09 · P-24…P-26 · SC-102 / SC-103。

### D-22 · `prune` 取哪条 `DeltaChannel` 安全策略

- **Decision**：取上游 `prune` docstring（`base/__init__.py:398-439`）给出的**第三条**——
  **跳过使用了 `DeltaChannel` 的线程**（直到前两条实现落地）。
- **Rationale**：第一条需要「保留到最近含 `_DeltaSnapshot` 的祖先」、第二条需要「重写 blob
  强制新快照」（`channel_values[k] = _DeltaSnapshot(value)`）——**两者都依赖写侧能力**
  （本增量未交付 · 见 spec 的 **L-1**）⇒ **只有第三条可独立成立**。
- **Alternatives considered**：
  - 第一条（回溯保留到最近含 `_DeltaSnapshot` 的祖先）⇒ **否决**：依赖写侧 · 本增量不可行。
  - 第二条（在保留点强制写新快照再裁剪）⇒ **否决**：同样依赖写侧 · 本增量不可行。
  - 不实现跳过（naive `keep_latest`）⇒ **否决**：接受**静默丢失**——上游点名的**最差结果**
    （祖先链被切断 · delta 通道静默重建为空 · 不报错 · `get_delta_channel_history` simply 不返回 `seed`）。
- **与 spec 的对应**：FR-106 / FR-107 · SC-104 · L-1（写侧时机归 B7F1 余量 / B27F1）。

### D-23 · `_DeltaSnapshot` 的落点

- **Decision**：住 **L1** `freegraph.contracts`——单字段**冻结数据类**（字段 `value` ·
  **下划线前缀** · **不进任何 `__all__`**）。
- **Rationale**：freegraph 层注册表（`specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md:100`）
  把 `src/freegraph/persistence/` 定为 **L4**、规则「**L4 只能向下依赖 L1 + 标准库**」；
  L3 同样只依赖 L1 ⇒ **L1 是唯一能被 L3 与 L4 同时消费的落点**。上游同位物 `_DeltaSnapshot`
  住 `langgraph/checkpoint/serde/types.py`（checkpoint 层）⇒ **同层同位**。
- **Alternatives considered**：
  - 住 L4 `persistence/` ⇒ **否决**：L3 要写 blob 就得 L3 import L4（层注册表禁止向上依赖）。
  - 住 L2 `runtime/` ⇒ **否决**：L4 读 blob 就得 L4 import L2（违 **G25**）。
  - 抄上游 `serde/types.py` 的模块布局 ⇒ **否决**：违零依赖红线（宪法原则 XI「不抄依赖」）。
- **与 spec 的对应**：增量裁定 16 · FR-115 ⑤ · I-1（写侧 owner）· 层注册表 L1 / L3 / L4 边界。

### D-24 · `prune` 跳过判定的数据载体

- **Decision**：`metadata["scheduler"]` 账本**加性增键** `delta_channels`（值 = 该线程用到的
  `DeltaChannel` 通道名集合）；**L3 调度侧写入**、`MemorySaver` **只读**（不解释内容）；
  **键缺席 ⇒ 整体跳过该线程**（保守缺省）。
- **Rationale**：`SchedulerState.to_checkpoint()`（`src/freegraph/runtime/superstep.py:315-352`）
  **不含 channels**；`DeltaChannel.checkpoint()` 恒 `MISSING`（`optional_channels.py:422` ·
  上游同点 `channels/delta.py:193-202`）⇒ 该通道**永远不进 `snapshot.values`** ⇒ freegraph
  现有存储**无从判定**。而裁定 9 / FR-019 已规定 `scheduler` 是**原样存取的纯数据账本**
  ⇒ 加性增键既**不违**裁定 8「不自创持久化载体」、也**不破**层边界（L4 不 import L2）。
  上游同位物 = `CheckpointMetadata.counters_since_delta_snapshot`（`base/__init__.py:62-81`）
  ⇒ **同层同位**。
- **Alternatives considered**：
  - 从 `snapshot.values` 推断 ⇒ **否决**：`DeltaChannel` 恒 `_MISSING`，推不出来（**已实测确认**）。
  - 新建独立持久化字段 ⇒ **否决**：违裁定 8「不自创载体」。
  - 不实现跳过 ⇒ **否决**：见 D-22（= 接受上游点名的最差结果）。
- **与 spec 的对应**：增量裁定 14 / 16 · FR-107 · 裁定 8 / 裁定 9 · I-10（跨 feature 接线 · v1 owner）· L-3。

### D-25 · `get` 的返回对位物

- **Decision**：`StateSnapshot | None`（命中 ⇒ 返回 `.snapshot` 的 **8 字段**；未命中 ⇒ `None`）。
- **Rationale**：上游 `get` 返回 `value.checkpoint`（`Checkpoint` · **7 字段** TypedDict ·
  `base/__init__.py:93-125` · 实现体 `:250`）；freegraph 的**逐字段对位物**是 `StateSnapshot`：
  `channel_values` ↔ `values`、`channel_versions` / `versions_seen` ↔ `scheduler` 同名键、
  `id` ↔ `config.configurable["checkpoint_id"]`、`ts` ↔ `created_at`。
- **Alternatives considered**：
  - `StateDict | None`（只返回稀疏状态）⇒ **否决**：丢 `id` / `created_at` / 父链 ⇒ 那不是 `get`
    而是**半个 `get_tuple`**；且与 spec 第一轮 FR-102 的「快照字典视图」措辞矛盾（**第二轮已订正**）。
  - 自造 7 字段 `Checkpoint` 对位 TypedDict ⇒ **否决**：新增公开类型 + 与已冻结的
    `CheckpointTuple` 三字段裁定（裁定 3 / B10F1 契约 §2）**重复造轮子**。
- **与 spec 的对应**：增量裁定 17（含第一轮 Q5 的**订正项**）· FR-102 · SC-101。

### D-26 · 返回类型收紧的运行期安全性（沙箱实测）

- **Decision**：`protocols.py` 加 `from __future__ import annotations` + `if TYPE_CHECKING:` 守卫块，
  十三法的返回类型 `Any` → **具体**（契约修订而非破冻结面）。
- **Rationale**（**沙箱实测** · CPython **3.11.16**）：
  ① `runtime_checkable` 的 `isinstance` **不受影响**（实测合规实现 `True` / 不合规 `False`）；
  ② CPython 3.11.16 的 Protocol **没有** `__protocol_attrs__` 属性 ⇒
  `tests/contracts/test_protocols.py::_protocol_methods` 走 **`vars()` 兜底路径**（按名字过滤）
  ⇒ **注解变更零影响**；③ `runtime/schema.py` 的 `get_type_hints` 只用于 **state schema**
  （TypedDict / dataclass / pydantic 鸭子），**不碰** protocols ⇒ 不受 `__future__` 影响。
- **⚠️ 附带纪律**：`config_specs` **MUST 保持 `return []`** —— 它是 property，CPython 3.11 的
  `runtime_checkable.__instancecheck__` 做**实例级 `hasattr`**（触发 getter，而 `hasattr` 只吞
  `AttributeError`）⇒ getter 抛异常会连带炸掉 `isinstance` 与 `compile(checkpointer=...)`
  （**D-26 补记 · 2026-12-06 CI 修复**）。
- **Alternatives considered**：
  - 运行期 import `CheckpointTuple` ⇒ **否决**：L1 import L4（违层注册表）。
  - 维持 `Any` 把收紧推后 ⇒ **否决**：B2F1 承接节已登记该义务，拖一步就要**再破一次冻结面**。
  - 用字符串字面量注解而不加 `__future__` ⇒ **否决**：`CheckpointTuple | None` 这种 PEP 604
    写法在 3.11 运行期求值需要**真实对象**。
- **与 spec 的对应**：增量裁定 17（载荷类型收紧 = 契约修订「只增 / 等价」三条）· FR-101（十三法**无 stub**）· 差分场景 **D-16**（`config_specs` 两侧均为 `[]`）· 上游 `base/__init__.py:241-242`。

### D-27 · `copy_thread(source, source)` 的处置

- **Decision**：**无操作**（返回 `None`、**不做任何事**），登记 **X-13**
  「freegraph 自创语义 · 上游无对位」。
- **Rationale**：上游该方法恒抛 `NotImplementedError`（`base/__init__.py:374-396`）⇒ **走不到此分支**
  ⇒ 无上游行为可比。无操作与已锁定的「`source` 不存在 ⇒ 无操作 · 不抛」**对称**，
  且保住 FR-105 的**幂等**要求。
- **Alternatives considered**：
  - 字面自复制 ⇒ **否决**：父链成环 / 快照翻倍 / 顺位 id 冲突，需额外的去环与重编号逻辑。
  - 抛 `ValueError`（STRICTER）⇒ **否决**：把无害误用变硬失败，与幂等纪律冲突。
- **与 spec 的对应**：第二轮 Q3 = A · FR-105 · X-13 · 差分场景 **D-22′**（判词 **`DIFF · 上游无对位`** · MUST NOT 记 SAME）。

### D-28 · `with_allowlist` 的等价形态

- **Decision**：`extra_allowlist` 为空 ⇒ **返回 `self`**；非空 ⇒ `copy.copy` **浅克隆** + 携带清单。
  **只交付方法面**，语义效果归 **B15F1**。
- **Rationale**：上游 `with_allowlist`（实现体 `base/__init__.py:743-751`）的逻辑是
  「serde 未变 ⇒ 返回 `self`；否则浅克隆 + 换 serde」。freegraph **无 msgpack serde**
  （用 `copy.deepcopy` · X-05）⇒ 无允许清单可派生 ⇒ 取**语义等价形态**。
  `self` 早退与浅克隆语义**逐字上游**。
- **Alternatives considered**：
  - 真做允许清单约束 ⇒ **否决**：freegraph 不做序列化（**B15F1 职责**）⇒ 会造**假效果**。
  - 抛 `NotImplementedError` ⇒ **否决**：那是本增量**要移除的六 stub 之一**。
- **与 spec 的对应**：FR-109 · SC-106 · **X-12** · P-28 · I-3 / I-7（B15F1 · **L-2**）· 上游 `:742-751`。

### D-29 · 差分测试的组织

- **Decision**：**双层对跑 + 判词分流**。
  ① **saver 级**：同一操作序列在 freegraph `MemorySaver` 与上游 `InMemorySaver` **两侧**跑
  ⇒ **十三法逐项对拍**。② **图级**：挂 checkpointer 的图跑完 ⇒ `get_state` / 历史 / 恢复对拍
  （**回归既有 D-01…D-15**）。判词按**实现来源**分流：**甲档**（`get` / `with_allowlist` /
  `get_delta_channel_history` / `config_specs`）⇒ **SAME**；**乙档三法**（`delete_for_runs` /
  `copy_thread` / `prune`）⇒ **`DIFF · 上游无实现`**。
- **Rationale**：`tests/differential/parity_probe.py` 已内建判词三态（`:82-83`：`SAME` /
  `STRICTER` / `DIFF`）与 `run_freegraph` / `run_upstream` 双侧执行器；
  `test_b14f1_checkpoint_parity.py` 已落 D-01…D-15（**15 个测试** · 上游缺席**整文件 skip**）。
  **硬判据：假 SAME 数 == 0** —— 给上游**不存在**的语义记 SAME = **用测试给自研代码背书**
  （违**原则 VIII 证据纪律**）。
- **Alternatives considered**：
  - 只做单测不对跑 ⇒ **否决**：违原则 XI「上游优先」，**stub 移除无判据**。
  - 只扩图级、不碰共享 `parity_probe.py` ⇒ **否决**：十三法的**逐方法行为**（尤其 `copy_thread`
    的完整父链）验不到。
- **与 spec 的对应**：FR-119 · SC-111 · 增量差分场景 **D-16…D-27** · R-8（探针扩展 ·
  **既有 15 场景的行为与判词逐字不变**）。

### D-30 · 行数与范围

- **Decision**：增量预算 **实现 ≈ 320 行**（六法真实现 + 回放原语 + `_DeltaSnapshot`）/
  **测试 ≈ 520 行**（单测 + 差分场景 D-16…D-27 + 零 import 门禁）⇒ 合计 **≈ 840 行**。
- **Rationale**：对照基线的 **2,753 行**（实现 986 / 测试 1,767 · 立项书预算 1,200）；
  本增量是**在同一批文件上增补**，**不新建包**。
  **纪律**：实施期**实测**后如实登记；**MUST NOT** 通过削减 FR / SC 来压行数
  （基线 R-7 的**同款纪律**）。
- **Alternatives considered**：
  - 砍差分测试压行数 ⇒ **否决**：stub 移除失去判据（违原则 VI / VIII）。
  - 砍 `_DeltaSnapshot` 与回放原语 ⇒ **否决**：`copy_thread` 的完整父链与 D-22 的跳过判定无从落地。
  - 新建独立包承接增量 ⇒ **否决**：层注册表零改动原则 + 无必要的冻结面扩张。
- **与 spec 的对应**：tasks 行数预算（R-7 同款）· R-8 / R-10 · SC-111 的验收前置。

---

## §6 增量研究（2026-12-21 · D-31…D-38 · CheckpointTupleShape 只读属性类型兼容修正）

> 规范性来源：spec `## 2026-12-21 B14F1 增量`（裁定 19 / 20 · FR-121…FR-124 ·
> SC-113…SC-115 · R-14…R-23）。本节是 **plan 阶段的研究与实证记录**
> （沙箱 / 本地实测 · 宪法原则 VIII 证据纪律 + v1.11.0 红点实测化义务）。
> 沙箱位置：`/tmp/opencode/b14f1-plan/`（一次性 · 不入仓库）。

### D-31 · 修法沙箱复核（根因复现 + 修复验证）

- **Decision**：缺陷根因**真实**（与 spec 增量 §0 记载一致）；裁定 19 的修法
  （镜像三成员改只读 `@property`）经**沙箱正负对照**验证有效。
- **Rationale**（2026-12-21 实测 · mypy **2.5.0 与 1.20.2 行为一致**）：
  - **负对照**（主仓库现行可变成员镜像 + 真实载体夹具 ·
    `MYPYPATH=src mypy --strict --follow-imports=silent <夹具>`）：**6 errors** ——
    `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` → `Checkpointer` 赋值不兼容
    （3 处）· `with_allowlist` 链（1 处）· `CheckpointTuple` → `CheckpointTupleShape`
    （2 处 · 含 `get_tuple` 消费点）；错误文案逐字
    `Protocol member CheckpointTupleShape.pending_writes expected settable variable,
    got read-only attribute` ⇒ 与 spec §0 根因记载逐字吻合。
  - **正对照**（沙箱镜像改只读 `@property` 版 · 同夹具同命令）：**Success · 0 errors**。
  - **最小隔离**（stdlib-only mini 实验）：mypy 对「可变变量 Protocol vs
    `@dataclass(frozen=True, slots=True)`」在 **2.5.0 与 1.20.2 均报错** ⇒ 非版本特例。
- **Alternatives considered**：
  - 改 `Checkpointer` 返回类型引用 ⇒ **否决**（spec 裁定 19 · 违 G25 / 裁定 17 收紧结论）。
  - L4 载体去 frozen ⇒ **否决**（载体零改动硬约束 · 裁定 3 / B10F1 契约 §2）。
- **与 spec 的对应**：裁定 19 · FR-121 · SC-113。

### D-32 · mypy 版本下界（不设上界钉死 · 大版本变化重核实）

- **Decision**：dev 组约束 = **`mypy>=1.20`**（不设 `<2` 上界）；mypy **大版本变化时
  MUST 重核实判据**（与 FR-035 / FR-116 的上游换版重核实同纪律）。
- **Rationale**：2026-12-21 实测 `expected settable variable` 检查行为在 **1.20.2 与
  2.5.0 一致**（负对照同复现 6 错 · 正对照同 0 错）⇒ 无版本悬崖；钉上界反而制造
  依赖债（大版本更新需发版协调）。
- **Alternatives considered**：钉 `mypy<2` ⇒ **否决**（无行为差异实证支撑）。
- **与 spec 的对应**：FR-123 · R-15。

### D-33 · 新静态夹具的落点（G2 合规分析）

- **Decision**：新夹具落 **`tests/persistence/fixtures/`**（如
  `tests/persistence/fixtures/type_conformance.py` · 无 `test_` 前缀 ⇒ pytest 不收集 ·
  **MUST 带署名头**（宪法原则 X 范围含 `tests/`）· 具体文件名由 tasks 轮定）。
- **Rationale**：G2 内部 import 档扫描范围 = **`src/freegraph/contracts/**` +
  `tests/contracts/**`**（`tests/contracts/test_architecture.py:330` 实测核对）⇒
  夹具 MUST NOT 落 `tests/contracts/**`；mypy 夹具需要**静态可见 import**
  （`importlib` 动态导入对 mypy 是 `Any` ⇒ 无法静态校验可赋值性 ⇒
  `test_shape_mirror_matches_l4_carrier_fields` 的 importlib 先例**不适用**于
  mypy 夹具）；`tests/persistence/**` 已有 import `freegraph.persistence` 的成熟先例
  且不在 G2 扫描面内。
- **Alternatives considered**：
  - 落 `tests/contracts/fixtures/` 沿用 importlib 先例 ⇒ **否决**（mypy 无法静态校验）。
  - 新建顶层 `tests/typecheck/` ⇒ **否决**（无必要的目录约定扩张 · persistence 语义已贴合）。
- **与 spec 的对应**：FR-123 · R-18。

### D-34 · 判据命令与 mypy 缓存隔离（本轮新实证的风险）

- **Decision**：判据命令 = `MYPYPATH=src mypy --strict --follow-imports=silent <夹具>`；
  pytest 封装用例 MUST 指定**独立 `--cache-dir`**（如 `tempfile.mkdtemp()`）。
- **Rationale**：2026-12-21 沙箱实测**实证发现**：正 / 负对照连续运行且不清
  `.mypy_cache` 时，负对照**假报 Success**（复用了正对照在不同 `MYPYPATH` 下写入的
  缓存）⇒ 缓存串扰可造成**假阴性**（门禁失效而无感知）；CI fresh checkout 无缓存
  天然免疫，但本机 / acceptance 脚本 MUST 单点隔离。`--follow-imports=silent`
  判定域 = 夹具本体（隔离无关存量 `src/` 源码报错 · 发起者验证 + 本轮复核一致）。
- **Alternatives considered**：要求每次运行前 `rm -rf .mypy_cache` ⇒ **否决**
  （脆弱易忘 · 独立 cache-dir 是代码级单点保证）。
- **与 spec 的对应**：FR-123 · R-16 · 风险 K-17。

### D-35 · `test_shape_mirror_matches_l4_carrier_fields` 的字段获取方式

- **Decision**：改为 **`vars()` 类字典识别 property**：
  `mirror_fields = {name for name, val in vars(CheckpointTupleShape).items() if isinstance(val, property)}`；
  原断言 `mirror_fields == carrier_fields == {"snapshot", "pending_writes", "scheduler"}`
  **逐字保留**。
- **Rationale**：`@property` 化后类 `__annotations__` 变空（**沙箱实测**：断言红
  `assert set() == {...}` · 且为**唯一**红点 · 无计划外变红）；`vars()` 识别与既有
  `_protocol_methods` 的 `vars()` 兜底路径（D-26 先例）同构 ⇒ 仓库惯用法一致；
  断言强度**不弱于**原断言（宪法 v1.14.0「替换 MUST NOT 弱于原断言」）。
- **Alternatives considered**：`__annotations__` + `__dict__` 双通道兼容取法 ⇒
  **否决**（双通道引入「两种形态都算过」的歧义 · 单 property 通道足够且更严）。
- **与 spec 的对应**：裁定 19 已知连带影响 · FR-124③ · R-16①。

### D-36 · CI 环境检测与 mypy 可用性断言

- **Decision**：用例以 `CI` / `GITHUB_ACTIONS` 环境变量判定 CI 环境；CI 环境下
  mypy 缺失 ⇒ **失败**（非 skip）；非 CI 且未装 mypy ⇒ skip（既有纪律保留）。
- **Rationale**：spec 裁定 20 第 4 条（发起者补充点 ④）—— 防 dev 组将来误删 mypy 时
  判据悄然退化为恒 skip；与 B7F1 的 acceptance 腐烂教训同源（承接义务 ②）。
- **与 spec 的对应**：FR-123④ · SC-115 · R-16②。

### D-37 · `external_impl.py` 修复范围（裁定 20 清单 + 本轮新发现 2 类 = 7 类 · 22 错）

- **Decision**：修复清单以 **2026-12-21 实测 22 errors 全量**为准（mypy 2.5.0 ·
  1.20.2 类别一致）：

  | 类 | 位置（实测） | 错误码 | 修复纪律 |
  |---|---|---|---|
  | Checkpointer async 十法缺注解 | `:133-144` | `no-untyped-def` ×10 | 按协议签名补全注解 |
  | Store async 六法缺注解 | `:219-229` | `no-untyped-def` ×6 | 同上 |
  | `get_tuple` 实现不符 | `:46`（实现返回 `dict \| None` · 注解 `CheckpointTupleShape \| None`） | `return-value` | **新增发现类**：实现改为符合 Shape 的小载体（MUST NOT 把注解放宽为 `Any` —— 违 SC-110 收紧方向） |
  | `list` 实现不符 | `:51`（实现返回 `list[str]` · 注解 `Iterator[CheckpointTupleShape]`） | `return-value` | **新增发现类**：同上 |
  | `put` 返回不符 | `:58`（`-> RunConfig` 而 `return None`） | `return-value` | 实现返回 `RunConfig`（语义不弱于原意） |
  | 未定义属性引用 | `:79` / `:84`（`_runs` / `_threads`） | `attr-defined` ×2 | `__init__` 补全定义 |
  | `get_next_version` 返回不符 | `:92`（`-> int` 而 `return str(...)`） | `return-value` | 实现改 `return next_version`（int · 合协议） |

- **Rationale**：dev 组加入 mypy 后 `test_mypy_strict_accepts_the_fixture` 由恒 skip
  转真跑 ⇒ 不修必红（**已实证**：2026-12-21 本机装 mypy 2.5.0 后该用例 FAILED ·
  22 errors 全量捕获）⇒ 修复与启用**同批**（FR-124 · MUST NOT 写永久红 CI）。
  裁定 20 第 3 条原列 5 类，本表**增补 2 类新发现**（`:46` / `:51` 实现-注解不符）——
  拆分而不删：原 5 类清单保留于 spec，本表为实现轮的**全量执行清单**。
- **Alternatives considered**：`# type: ignore` 消错 ⇒ **否决**（IR-8 / RED-17 明令
  禁止）；注解放宽为 `Any` ⇒ **否决**（放宽判据 · 违 SC-110 / 宪法 v1.14.0）。
- **与 spec 的对应**：FR-124① · R-17 · RED-20。

### D-38 · IR-8 / RED-17 的闭合关系（本增量 = 「待定」项的定案）

- **Decision**：2026-12-07 增量的 **IR-8**（「mypy 静态检查在 CI 可能真跑 · 处置
  **待定**」）与 **RED-17**（「用例在装 mypy 环境可能红 · 实施期验一次」）由本增量
  裁定 20 **闭合**：IR-8 处置 = dev 组加 mypy + `external_impl.py` 同批修复 +
  `--follow-imports=silent` + 独立缓存 + CI 可用性断言；RED-17 处置 = **RED-20
  定案版**（7 类 22 错清单 · 已实证 FAILED）。两项原「待定 / 验一次」状态**终止**，
  MUST NOT 再作开放项流转。
- **Rationale**：原处置即「实测后登记」⇒ 本轮已完成实测（D-31 / D-34 / D-37）；
  开放项不闭合 = 腐烂（B7F1 教训同款）。
- **与 spec 的对应**：裁定 20 · plan 增量登记项 IR-11。
