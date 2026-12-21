# Data Model · B14F1 · Checkpointer 协议 + `MemorySaver`

**Spec**: [spec.md](./spec.md)（**唯一权威**）· **Plan**: [plan.md](./plan.md) ·
**Contracts**: [memory-saver-contract.md](./contracts/memory-saver-contract.md) /
[checkpoint-persistence-contract.md](./contracts/checkpoint-persistence-contract.md)

> 本文件只描述**数据**，不描述行为（行为归 contracts）。
> **不变量**：`StateSnapshot` 8 字段、`Checkpointer` 8 方法、`RunConfig` 9 字段、
> `Span` 11 字段、`Interrupt` / `PregelTask` 的类型面**逐字不改**；
> 本 feature **只新增 L4 的 `CheckpointTuple` 与 L2 私有的存储 / 接线载体**。

---

## 1. 实体总览

| # | 实体 | 层 | 归属 | 新增？ | 说明 |
|---|---|---|---|---|---|
| **EM-01** | `Checkpointer` | L1 | B2F1（冻结） | ❌ 只实现 | 8 方法协议 |
| **EM-02** | `StateSnapshot` | L1 | B1F1（冻结） | ❌ 只消费 | 8 字段快照 |
| **EM-03** | `RunConfig` | L1 | B1F1（冻结） | ❌ 只消费 | 9 字段运行配置 |
| **EM-04** | `Interrupt` / `PregelTask` | L1 | B1F1（冻结） | ❌ 只消费 | 中断 / 任务载体 |
| **EM-05** | `MemorySaver` | L4 | **本 feature** | ✅ 新增 | 内存实现 |
| **EM-06** | `InMemorySaver` | L4 | **本 feature** | ✅ 新增（别名） | `MemorySaver` 同一对象 |
| **EM-07** | `CheckpointTuple` | L4 | **本 feature** | ✅ 新增 | 读侧载体（恰好 3 字段） |
| **EM-08** | `_ThreadStore` | L4 私有 | **本 feature** | ✅ 新增 | 每线程的存储根 |
| **EM-09** | `_StoredCheckpoint` | L4 私有 | **本 feature** | ✅ 新增 | 内部快照记录 |
| **EM-10** | `_StoredWrite` | L4 私有 | **本 feature** | ✅ 新增 | 内部待写入记录 |
| **EM-11** | `CheckpointId` | L4 私有 | **本 feature** | ✅ 新增（值对象） | 32 位零填充十进制字符串 |
| **EM-12** | **调度账本** | L2（既有） | B7F1 / B10F1 / B13F1 | ❌ 只存取 | `metadata["scheduler"]` / `.scheduler` |
| **EM-13** | **pending write 三元组** | L1 / 协议载荷 | B10F1（形状） | ❌ 只存取 | `(task_id, channel, value)` |
| **EM-14** | `_DeltaSnapshot` | **L1** | **本增量（2026-12-07）** | ✅ 新增 | DeltaChannel 快照 blob 载体（**单字段** · 下划线 · **不进 `__all__`**） |
| **EM-15** | `DeltaChannelHistory` | 契约文档类型 | **本增量** | ✅ 新增 | `get_delta_channel_history` 的每通道返回条目（Beta · DR-7） |
| **EM-16** | **`scheduler["delta_channels"]`** | L2 账本加性键 | **本增量**（写入方 = L3） | ✅ 新增键 | `prune` 的 DeltaChannel 跳过判定依据 |

> ⚠️ **EM-01 的方法集**：表中「8 方法协议」是 **2026-11-22 基线**口径；自 B2F1 增量
> （2026-12-04）起为 **13 方法** ⇒ 见本文件末尾「§8 增量实体（2026-12-07）」。

---

## 2. 公开实体（**逐字冻结**）

### EM-05 · `MemorySaver`

```python
class MemorySaver:
    def __init__(
        self,
        *,
        on_checkpoint: Callable[[StateSnapshot], None] | None = None,
    ) -> None: ...

    # Checkpointer（8 方法）
    def get_tuple(self, config: RunConfig) -> CheckpointTuple | None: ...
    def list(
        self,
        config: RunConfig | None = None,
        *,
        filter: Mapping[str, Any] | None = None,
        before: RunConfig | None = None,
        limit: int | None = None,
    ) -> Iterator[CheckpointTuple]: ...
    def put(
        self,
        config: RunConfig,
        *,
        values: Mapping[str, Any],
        metadata: Mapping[str, Any],
    ) -> RunConfig: ...
    def put_writes(
        self,
        config: RunConfig,
        *,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None: ...
    def delete_thread(self, thread_id: str) -> None: ...
    def delete_for_runs(self, run_ids: Sequence[str]) -> None: ...  # v1 NotImplementedError
    def copy_thread(self, source_thread_id: str, target_thread_id: str) -> None: ...  # v1 NotImplementedError
    def get_next_version(self, current: int | None, channel: None = None) -> int: ...
```

| 项 | 约束 |
|---|---|
| 模块路径 | `freegraph.persistence.MemorySaver` |
| 别名 | `freegraph.persistence.InMemorySaver is MemorySaver` |
| 构造 | 无必填参数；`on_checkpoint` 可调用或 `None`；非法 ⇒ `TypeError` |
| 线程安全 | 每实例一把 `threading.RLock`；公开方法串行化 |
| 回调 | `on_checkpoint` 在锁外调用；收到**深拷贝** `StateSnapshot`；异常吞掉 |
| 失败信号 | 内置 `TypeError` / `ValueError`；深拷贝失败原样传播；无 I/O |
| 定位 | 开发 / 调试；不保证跨进程 / 跨重启 |

### EM-06 · `InMemorySaver`

- **同一对象别名**（`InMemorySaver is MemorySaver`），不是第二套实现。
- 保留原因：与上游 `langgraph.checkpoint.memory.InMemorySaver` 的可读性对齐。

### EM-07 · `CheckpointTuple`

```python
@dataclass(frozen=True, slots=True)
class CheckpointTuple:
    snapshot: StateSnapshot
    pending_writes: tuple[tuple[str, str, Any], ...]
    scheduler: dict[str, Any]
```

| 字段 | 类型 | 约束 |
|---|---|---|
| `snapshot` | `StateSnapshot` | 8 字段全部可读；`values` 稀疏；`next` / `tasks` / `interrupts` 是元组；`config.configurable["checkpoint_id"]` 有值；`config.context is None` |
| `pending_writes` | 三元组元组 | `(task_id, channel, value)` · 排序 = `(task_path, task_id, idx)` 升序（上游 `writes_sort_key`）· 只含该 checkpoint 的写入 |
| `scheduler` | `dict[str, Any]` | 纯数据 · JSON 可序列化 · `metadata["scheduler"]` 的深拷贝 |

- **恰好 3 个公开字段**；不加上游 `.config` / `.checkpoint` / `.metadata` 别名。
- 返回值中的可变容器是**深拷贝**，不与内部存储共享。

---

## 3. 内部实体（L4 私有）

### EM-08 · `_ThreadStore`

```python
@dataclass
class _ThreadStore:
    snapshots: dict[str, _StoredCheckpoint] = field(default_factory=dict)
    order: list[str] = field(default_factory=list)          # 插入序（旧 → 新）
    writes: dict[str, dict[tuple[str, int], _StoredWrite]] = field(default_factory=dict)
    next_seq: int = 1
    latest_id: str | None = None
```

| 字段 | 约束 |
|---|---|
| `snapshots` | key = `CheckpointId`；value = 完整内部记录 |
| `order` | 与 `snapshots` 的 key 集合一致；`list` 时按 id 降序 |
| `writes` | key = `CheckpointId`；桶内 key = `(task_id, idx)`（上游 `WRITES_IDX_MAP` 同款） |
| `next_seq` | 下一个顺位号；`delete_thread` 后重建从 1 开始 |
| `latest_id` | 最新快照 id；`get_tuple` 的缺省目标 |

### EM-09 · `_StoredCheckpoint`

```python
@dataclass(frozen=True, slots=True)
class _StoredCheckpoint:
    snapshot: StateSnapshot
    metadata: dict[str, Any]      # put 的 metadata 深拷贝（含 scheduler）
    created_at: str               # UTC ISO-8601
    parent_config: RunConfig | None
```

- `snapshot` 是**已组装**的 L1 `StateSnapshot`；`values` / `metadata` / `tasks` / `interrupts` 已深拷贝。
- `metadata` 保留原始键（含 `next` / `interrupts` / `tasks` / `scheduler` / `suspension_kind` / `static_ack`）。
- `created_at` 只在 `put` 时生成一次。

### EM-10 · `_StoredWrite`

```python
@dataclass(frozen=True, slots=True)
class _StoredWrite:
    task_id: str
    channel: str
    value: Any                    # 深拷贝
    task_path: str = ""
    idx: int = 0                  # 普通通道 = 本次调用内位置；保留通道 = WRITES_IDX_MAP 负值
```

| 字段 | 约束 |
|---|---|
| `idx` | 普通通道 = 本次调用内位置；保留通道 = `WRITES_IDX_MAP` 负值；决定去重键与排序 |
| `task_id` | 标准任务 = 节点名；fan-out = `f"{节点名}:{TaskId}"` |
| `channel` | 通道名；保留通道 `__interrupt__` / `__resume__` / `__error__` / `__scheduled__` |
| `value` | 任意可深拷贝对象；不并入快照的 `values` |
| `task_path` | 内部保存；**不**出现在 `.pending_writes` 三元组里；参与排序 |

### EM-11 · `CheckpointId`

- **类型**：`str`（32 位零填充十进制，如 `00000000000000000000000000000001`）。
- **生成**：每线程 `next_seq` 递增；`f"{n:032d}"`。
- **排序**：字典序 == 数值序；`list` / `before` 直接比较字符串。
- **生命周期**：`delete_thread` 后该线程的计数器重置（重新从 1 开始）。
- **用途**：`snapshot.config.configurable["checkpoint_id"]` · `span.checkpoint_id` ·
  `get_tuple` / `list` / `before` 的定位键。

---

## 4. 消费实体（零改动）

### EM-02 · `StateSnapshot`（L1 · 8 字段）

| 字段 | 来源 / 组装规则 |
|---|---|
| `values` | `put` 的 `values` 深拷贝（稀疏状态） |
| `next` | `metadata["next"]`，缺省 `()`；归一为 `tuple` |
| `config` | `RunConfig(thread_id=生效 id, configurable={"checkpoint_id": 新 id})`；`context=None` |
| `metadata` | `put` 的 `metadata` 深拷贝（含 `scheduler`） |
| `created_at` | `datetime.now(timezone.utc).isoformat()` |
| `parent_config` | 上一快照的 `config`；首个为 `None` |
| `tasks` | `metadata["tasks"]`，缺省 `()`；归一为 `tuple` |
| `interrupts` | `metadata["interrupts"]`，缺省 `()`；归一为 `tuple` |

### EM-12 · 调度账本（`metadata["scheduler"]` / `.scheduler`）

| 键 | 类型 | 来源 |
|---|---|---|
| `versions_seen` | `{节点名: [[kind, ident, 版本], ...]}` | `SchedulerState.to_checkpoint()` |
| `channel_versions` | `{通道: int}` | 同上 |
| `node_versions` | `{节点: int}` | 同上 |
| `dynamic_edges` | `{节点: [目标, ...]}` | 同上 |
| `fanout` | `{str(TaskId): {...}}` | 同上（B13F1 F-3） |
| `suspension_kind` | `str \| None` | B13F1 F-9 |
| `static_ack` | `Mapping \| None` | B13F1 F-9 |

- `MemorySaver` **只原样存取**，不解释内部结构、不改写 `channel_versions`。
- `.scheduler` = `metadata["scheduler"]` 的深拷贝；`snapshot.metadata["scheduler"]` 同时保留。

### EM-13 · pending write 三元组

- `(task_id, channel, value)`；`task_id` / `channel` 是 `str`；`value` 任意可深拷贝对象。
- 保留通道名：`__interrupt__`（中断留痕）· `__resume__`（恢复值）·
  `__error__` / `__scheduled__`（上游同款保留名，接受但不解释）。
- 去重键 = `(task_id, WRITES_IDX_MAP.get(channel, idx))`；普通通道跨调用同 `(task_id, idx)` 首次生效，
  保留通道最后生效（同调用内也覆盖）。
- `.pending_writes` 排序 = `(task_path, task_id, idx)` 升序；**不含** `task_path`（只在内部保存）。
- 写入目标 = `config.configurable["checkpoint_id"]`（缺 key ⇒ `KeyError` · X-07）。

---

## 5. 不变量（MUST 始终成立）

| # | 不变量 |
|---|---|
| **I-01** | 不同 `thread_id` 的 `_ThreadStore` 完全独立；交叉读取命中数 == 0。 |
| **I-02** | `snapshots` 的 key 集合 == `order` 的集合；`latest_id` 是其中最新加入的 id（或 `None`）。 |
| **I-03** | 每个 `CheckpointId` 在其线程内**严格单调递增**；`delete_thread` 后重置。 |
| **I-04** | `snapshot.config.configurable["checkpoint_id"]` == 该记录的 id；`snapshot.config.context is None`。 |
| **I-05** | `snapshot.parent_config` 是上一条快照的 `config`；首条为 `None`。 |
| **I-06** | `.pending_writes` 只含该 checkpoint 的写入；顺序 = `(task_path, task_id, idx)` 升序（上游 `writes_sort_key`）。 |
| **I-07** | `put_writes` **不**修改任何快照的 `values`；快照与写入分层。 |
| **I-08** | 所有存入 / 取出的可变容器都是**深拷贝**；调用方修改返回值不影响存储。 |
| **I-09** | 一次 `put` 要么完整提交，要么存储完全不变（无半成品）。 |
| **I-10** | `metadata["scheduler"]` 的 `channel_versions` / `node_versions` / `versions_seen` 与调度器写入值逐 key 相等。 |
| **I-11** | `context` 在 `snapshot.config` / `metadata` / `.scheduler` / pending writes 中出现次数 == 0。 |
| **I-12** | `on_checkpoint` 每次成功 `put` 恰调用一次，且收到深拷贝；回调异常不回滚。 |
| **I-13** | 无 `thread_id` 的运行期不调用 saver；直接调用 saver 时 `ValueError`。 |
| **I-14** | `delete_for_runs` / `copy_thread` 存在但 v1 `NotImplementedError`。 |
| **I-15** | `put_writes` 目标必须由 `config.configurable["checkpoint_id"]` 指定；缺 key ⇒ `KeyError`；指定 id 不存在 ⇒ `ValueError`（X-07）；**MUST NOT** 回退到最新快照。 |

---

## 6. 生命周期 / 状态转换

### 6.1 `MemorySaver` 的线程生命周期

```text
（无）
  │ put(thread_id="t")  ← 初始 / 每轮 / 挂起快照
  ▼
active(thread_id="t")
  │ put / put_writes / get_tuple / list
  ├─ delete_thread("t") → （无）  ← 计数器重置
  └─ delete_for_runs / copy_thread → NotImplementedError（状态不变）
```

### 6.2 一次运行的快照序列（`thread_id="t"`）

| 事件 | 写入 | 说明 |
|---|---|---|
| 全新会话开始 | `put_initial`（或静态 before 的挂起写） | `next` = 第一轮触发集 |
| 第 1 轮合并成功 | `put_step` | `next` = 第二轮触发集 / `()` |
| 第 2 轮动态中断 | `put` + `put_writes`（挂起写） | 本次写入即该轮快照；`tasks=()`（挂起快照不产任务） |
| 恢复 | 无新初始快照 | 从历史 id 继续；用 `history.snapshot.config`（含 checkpoint_id）写 `__resume__` |
| 恢复轮合并成功 | `put_step` | `next` = 后续触发集 / `()`；`tasks` = 本轮 `PregelTask` |
| 静态 after 挂起 | `put`（挂起写） | 代替该轮每轮快照；`tasks=()` |
| 静态恢复完成 | `_clear_static_suspension` 的 F-10 写 | 只写一次；跳过最后一轮每轮 `put` |
| 真异常 + 中断 | 仅 `put_writes(__interrupt__)` | **不**写新快照；附着上一快照 |

### 6.3 pending writes 的去重状态

```text
（空）
  │ put_writes(writes=[(ch, v)], task_id=T)   ← 普通通道（idx=0）
  ▼
stored[(T, 0)] = (ch, v)                       ← 跨调用同 (T, 0) 普通写入忽略
  │ put_writes(writes=[("__interrupt__", (p,))], task_id=T)
  ▼
stored[(T, -3)] = ("__interrupt__", (p,))      ← 保留通道覆盖
  │ 同一调用内同保留通道两次
  ▼
stored[(T, -3)] = 第二条                        ← 最后一次生效（同调用内也覆盖）
  │ 同一调用内普通通道两次（idx=0 / idx=1）
  ▼
两条 _StoredWrite（idx 不同）                   ← 普通通道全保留
```

---

## 7. 与 spec / contracts 的对应

| 实体 / 不变量 | spec | contract |
|---|---|---|
| `MemorySaver` 8 方法 | FR-001 · SC-006 | memory-saver-contract §2 |
| `CheckpointTuple` 3 字段 | FR-011 · SC-007 | memory-saver-contract §3 |
| `StateSnapshot` 8 字段 | FR-012 · SC-008 | checkpoint-persistence-contract §3 |
| pending writes 分层 | FR-003 · SC-002 | memory-saver-contract §4 |
| checkpoint id / 版本 | FR-005 · SC-004 | memory-saver-contract §5 |
| 线程隔离 / 深拷贝 | FR-004 / FR-017 · SC-003 | memory-saver-contract §6 |
| 无 `thread_id` | FR-018 · SC-014 | checkpoint-persistence-contract §7 |
| 静态 / F-10 / fan-out / 屏障 | FR-019 / FR-020 · SC-015 / SC-016 / SC-017 | checkpoint-persistence-contract §4 / §6 |
| 真异常 + 中断 | FR-021 · SC-018 | checkpoint-persistence-contract §5 |
| span `checkpoint_id` | FR-022 · SC-019 | checkpoint-persistence-contract §8 |
| 事件数据源 | FR-023 · SC-020 | memory-saver-contract §7 |
| `context` 不持久化 | FR-024 · SC-021 | checkpoint-persistence-contract §9 |

---

# §8 增量实体（2026-12-07 · 十三法真实现）

> **规范性来源**：`spec.md` 增量节（裁定 14…18 · FR-101…FR-120）。
> 基线 §1–§7 **全部保留**；本节只**新增**。上游取证：`langgraph 1.2.11` · **2026-12-07 重测**。

## 8.1 EM-14 · `_DeltaSnapshot`（L1 · 新增）

| 项 | 值 |
|---|---|
| **层** | **L1** `freegraph.contracts`（**唯一合规落点** —— L3 / L4 均只依赖 L1 · research **D-23**） |
| **形态** | **单字段冻结数据类**（`@dataclass(frozen=True)`） |
| **字段** | 恰 **1** 个：`value: Any` |
| **命名** | **下划线前缀** ⇒ **不进任何 `__all__`**（`contracts.__all__` 符号数 **27 不变**） |
| **纯数据** | MUST 可 JSON 序列化（C19 ③ · 判据 **I-24**） |
| **上游对位** | `langgraph/checkpoint/serde/types.py` 的 `_DeltaSnapshot`（`channels/delta.py:9` / `pregel/_checkpoint.py:14` 硬 import）⇒ **同层同位**；freegraph **不抄**该模块（零依赖红线 · 原则 XI「不抄依赖」）⇒ 自写单字段类 |
| **写入方** | **L3**（上游对应 `pregel/_checkpoint.py:201` 的 `values[k] = _DeltaSnapshot(ch.get())`）⇒ **不在 saver 内** ⇒ 归 **B7F1 余量 / B27F1**（**I-1** / **L-1**） |
| **读取方** | `DeltaChannel.from_checkpoint`（上游 `channels/delta.py:133-134` 识别 `_DeltaSnapshot(v)` ⇒ 取 `.value`）⇒ 归 **B5F1 补做** |
| 判据 | FR-113 · SC-109 · **I-24** |

## 8.2 EM-15 · `DeltaChannelHistory`（契约文档类型 · 新增）

| 项 | 值 |
|---|---|
| **形态** | `TypedDict` 语义（上游同名 · `checkpoint/base/__init__.py:150-182`） |
| **字段** | `writes: list[PendingWrite]`（**必有** · **旧→新**）+ `seed: NotRequired[Any]`（**仅命中时出现** · MUST NOT 写 `None`） |
| **Beta** | 上游标注 **Beta**（`:152-156` · DR-7）⇒ 换版本 MUST 重核实（FR-116） |
| **落点** | **不进公开面**（协议返回类型用 `Mapping[str, ...]` 表达；具体形状由契约文档冻结） |
| 判据 | FR-108 · SC-105 |

## 8.3 EM-16 · `scheduler["delta_channels"]`（L2 账本加性键 · 新增）

| 项 | 值 |
|---|---|
| **载体** | `metadata["scheduler"]`（既有纯数据账本 · 裁定 9 / FR-019 已规定**原样存取**） |
| **键** | **`delta_channels`**（**加性新键** · MUST NOT 改既有键） |
| **值** | 该线程用到的 **DeltaChannel 通道名集合** |
| **写入方** | **L3 调度侧**（指名 v1 owner **B7F1 余量 / B27F1** · **I-10**） |
| **读取方** | `MemorySaver.prune`（**只读** · MUST NOT 解释内容） |
| **保守缺省** | **键缺席 ⇒ `prune` 跳过该线程**（无法判定 ⇒ 不动 · MUST NOT 静默裁剪） |
| **为什么需要** | `SchedulerState.to_checkpoint()`（`superstep.py:315-352`）**不含 `channels`** + `DeltaChannel.checkpoint()` 恒 `_MISSING`（`optional_channels.py:422`）⇒ 该通道**永不进 `snapshot.values`** ⇒ 现有存储**无从判定**（research **D-24** 取证链） |
| **上游对位** | `CheckpointMetadata.counters_since_delta_snapshot`（`base/__init__.py:62-81` · `(updates, supersteps)` · **Beta**）⇒ **同层同位、非自创载体**（合裁定 8） |
| 判据 | FR-107 · SC-104 · **I-22** |

## 8.4 `MemorySaver` 六法的行为契约（增量 · 接 §2.5）

| 方法 | 返回 | 幂等 | 失败信号 | 当前限制 |
|---|---|---|---|---|
| `get` | `StateSnapshot \| None` | 只读 | 未命中 ⇒ `None`（**不抛**） | —— |
| `config_specs` | `[]`（property） | 只读 | **MUST NOT 抛**（property getter 抛会炸 `isinstance`） | —— |
| `delete_for_runs` | `None` | ✅ | 非序列 / 非 `str` ⇒ `TypeError` | **L-4**：`metadata["run_id"]` 运行期不写（B16F1） |
| `copy_thread` | `None` | ✅（含 `source == target` ⇒ 无操作 · **X-13**） | 非 `str` ⇒ `TypeError` | 硬要求：**完整父链** |
| `prune` | `None` | ✅ | 非法 `strategy` ⇒ `ValueError` | **L-3**：键缺席 ⇒ 整体跳过 |
| `get_delta_channel_history` | `Mapping[str, DeltaChannelHistory]` | 只读 | 空 `channels` ⇒ `{}` | **L-1**：`seed` 恒缺省 |
| `with_allowlist` | `Checkpointer`（`self` 或浅克隆） | —— | —— | **L-2**：无可观察语义效果（B15F1） |

## 8.5 增量不变量（接 §5 的 I-nn · 详见 checkpoint-persistence-contract §12.5）

| # | 不变量 |
|---|---|
| **I-20** | `MemorySaver` 对通道载荷**零解释**（`finished` / `seen` / `_MISSING` 一律不透明）；往返 `==` 相等 |
| **I-21** | `raise NotImplementedError` 在 `MemorySaver` 中出现次数 == **0** |
| **I-22** | `prune` 后无「有快照无父链」的悬挂写入；`delta_channels` 键缺席的线程**永不被裁剪** |
| **I-23** | `copy_thread` 后 target 父链与 source **逐环相等**；`source == target` 时快照数变化 == 0 |
| **I-24** | `_DeltaSnapshot` 出现在任何 `__all__` 的次数 == 0；字段数 == 1；可 JSON 序列化 |
| **I-25** | `persistence/**` 的第三方 import 数 == 0；L4 → L2 / L3 的 import 边数 == 0 |

## 8.6 生命周期影响（增量 · 接 §6）

**§6.1 线程生命周期**新增两条终态：
- `delete_for_runs(run_ids)` ⇒ 命中 `metadata["run_id"]` 的快照进入「已删除」终态（其 pending writes 一并清除）；
- `prune(thread_ids, strategy)` ⇒ 未命中 `delta_channels` 保护且非保守缺省跳过的线程，按策略进入「已裁剪」终态。

**§6.3 pending writes 的去重状态**新增一条：`copy_thread` 复制的是**去重后**的 writes
（按 `WRITES_IDX_MAP` 去重键 `(task_id, idx)`）⇒ target 侧的去重状态与 source **逐项相等**。

## 8.7 与 spec / contracts 的对应（增量）

| 本文件 | spec 增量条目 | contracts |
|---|---|---|
| EM-14 `_DeltaSnapshot` | FR-113 · SC-109 | memory-saver-contract §13.9 ② |
| EM-15 `DeltaChannelHistory` | FR-108 · SC-105 | memory-saver-contract §13.6 |
| EM-16 `delta_channels` 键 | FR-107 · SC-104 | checkpoint-persistence-contract §12.3 |
| §8.4 六法行为契约 | FR-101…FR-109 | memory-saver-contract §13.1–§13.7 |
| §8.5 不变量 I-20…I-25 | SC-101…SC-112 | checkpoint-persistence-contract §12.5 |

---

## 9. 2026-12-21 增量：CheckpointTupleShape 成员声明形态修订（零新增运行期实体）

> 规范性来源：spec `## 2026-12-21 B14F1 增量`（裁定 19 / 20 · FR-121…FR-124）。
> **本增量零新增运行期实体 / 零字段变更** —— 只修订既有 typing-only 实体的**成员声明
> 形态**，并引入 **dev 工具链实体**（不进发行面）。

### 9.1 `CheckpointTupleShape`（L1 typing-only 镜像 · 声明形态修订）

| 项 | 2026-12-07 现状 | 2026-12-21 增量 |
|---|---|---|
| 成员声明形态 | 3 个**可变变量**注解（`_checkpoint_tuple.py:60-67`） | 3 个**只读 `@property`** 声明（字段名 / 返回类型 / 语义**逐字不变**） |
| 静态兼容性 | L4 `CheckpointTuple`（frozen dataclass 只读属性）**不满足**镜像（mypy `expected settable variable, got read-only attribute` · research D-31 负对照 6 错 · mypy 2.5.0/1.20.2 一致） | **满足**（D-31 正对照 0 错） |
| 运行期形态 | 字段在类 `__annotations__` 中 | `__annotations__` 变**空**；字段识别改 `vars()` property 识别（D-35 · 仅测试侧获取方式） |
| 不变项 | typing-only · 非 `runtime_checkable` · 不进任何 `__all__`（契约层 27 不变）· L4 载体零改动 · L1→L4 零 import（G25） | 逐项保留（裁定 19 零改动面表） |

### 9.2 dev 工具链实体（新增 · 不进发行面）

| 实体 | 载体 | 约束 |
|---|---|---|
| `mypy`（dev 工具） | `[dependency-groups] dev` 新增键 `mypy>=1.20`（D-32） | 不是 extra ⇒ 不进 `Requires-Dist` ⇒ 不进发行包 ⇒ `dependencies = []` 不变（G3 / G21）；安装路径 = CI 既有 `--group dev`（`ci.yml:88` · workflow 零改动） |
| 静态一致性夹具 | `tests/persistence/fixtures/` 新文件（D-33 落点） | 静态 import L1 + L4 · 署名头 MUST（原则 X）· 无 `test_` 前缀（pytest 不收集）· 仅作 mypy 判定对象 · 运行时不执行 |

### 9.3 与 spec / contracts 的对应（增量）

| 本文件 | spec 增量条目 | contracts |
|---|---|---|
| §9.1 镜像声明形态 | FR-121 · 裁定 19 | memory-saver-contract §14 |
| §9.2 dev 工具链 | FR-123 · 裁定 20 | memory-saver-contract §14 |
