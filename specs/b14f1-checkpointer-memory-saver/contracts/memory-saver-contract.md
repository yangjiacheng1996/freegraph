# Contract · `MemorySaver` / `CheckpointTuple`（L4 公开面）

**Feature**: B14F1 · **Date**: 2026-11-22 · **Spec**: [../spec.md](../spec.md)
**Plan**: [../plan.md](../plan.md) · **Data model**: [../data-model.md](../data-model.md)
**Upstream**: `langgraph` 1.2.11 · `langgraph/checkpoint/base` + `checkpoint/memory`

> 本 contract 冻结 **L4 `freegraph.persistence`** 的公开面与存储语义。
> 运行期写盘时机见 [checkpoint-persistence-contract.md](./checkpoint-persistence-contract.md)。
> **不新增 L1 符号**；`Checkpointer` / `StateSnapshot` / `RunConfig` 的字段面**一字不改**。

---

## 1. 模块与导出面

```python
from freegraph.persistence import MemorySaver, InMemorySaver, CheckpointTuple
```

| 项 | 锁定值 |
|---|---|
| 包 | `src/freegraph/persistence/`（**L4** · 层注册表已登记） |
| 实现 | `memory.py`（`MemorySaver`）· `_types.py`（`CheckpointTuple`） |
| `__all__` | `["MemorySaver", "InMemorySaver", "CheckpointTuple"]` |
| 别名 | `InMemorySaver is MemorySaver`（**同一对象**） |
| 门面 | `freegraph.graph` **MUST NOT** 转出 `MemorySaver`（G18 · `facade-L1-L3` 不覆盖 L4） |
| 依赖 | 只 import `freegraph.contracts`（L1）+ 标准库；**MUST NOT** import L2 / L3 / L5 |
| 零出站 | 无网络 / 文件 / 环境变量 / 第三方包 |

---

## 2. 构造与协议

```python
class MemorySaver:
    def __init__(
        self,
        *,
        on_checkpoint: Callable[[StateSnapshot], None] | None = None,
    ) -> None: ...
```

| 规则 | 内容 |
|---|---|
| 必填参数 | **无** |
| `on_checkpoint` | 可调用或 `None`；非法 ⇒ `TypeError` |
| 锁 | 每实例一把 `threading.RLock`；公开方法串行化 |
| 定位 | 开发 / 调试；不保证跨进程 / 跨重启 |
| 协议 | 结构化满足 `freegraph.contracts.Checkpointer` 的 **8** 个方法 |

**8 方法存在性**（`runtime_checkable` 的 `isinstance` 判定）：

```text
get_tuple · list · put · put_writes · delete_thread
delete_for_runs · copy_thread · get_next_version
```

`delete_for_runs` / `copy_thread` 在 v1 **抛 `NotImplementedError`**（上游 `InMemorySaver`
未覆写、由基类抛出 · `base/__init__.py:355,374`）；存在性仍然满足协议。

---

## 3. 读侧载体 `CheckpointTuple`

```python
@dataclass(frozen=True, slots=True)
class CheckpointTuple:
    snapshot: StateSnapshot
    pending_writes: tuple[tuple[str, str, Any], ...]
    scheduler: dict[str, Any]
```

| 字段 | 约束 |
|---|---|
| `snapshot` | L1 `StateSnapshot` · **8 字段全部可读**；`config.configurable["checkpoint_id"]` 有值；`config.context is None`；`values` 稀疏；`next` / `tasks` / `interrupts` 是 `tuple` |
| `pending_writes` | `(task_id, channel, value)` 三元组 · 按 `(task_path, task_id, idx)` 升序（上游 `writes_sort_key`）· 只含该 checkpoint 的写入 |
| `scheduler` | `metadata["scheduler"]` 的深拷贝 · 纯数据 · JSON 可序列化 |

- **恰好 3 个公开字段**；不加上游 `.config` / `.checkpoint` / `.metadata` 别名。
- `get_tuple` 查不到 ⇒ **`None`**（不抛）。
- 返回的 `snapshot` / `pending_writes` / `scheduler` 都是**深拷贝**；调用方修改不影响存储。

---

## 4. `put` · 写快照

```python
def put(
    self,
    config: RunConfig,
    *,
    values: Mapping[str, Any],
    metadata: Mapping[str, Any],
) -> RunConfig: ...
```

| 规则 | 内容 |
|---|---|
| `values` | MUST 是 `Mapping` ⇒ 存**深拷贝**；否则 `TypeError` |
| `metadata` | MUST 是 `Mapping` ⇒ 存**深拷贝**；否则 `TypeError` |
| `thread_id` | 取 `config.resolved_thread_id()`；缺失 / 空串 ⇒ `ValueError` |
| 新 id | 每线程单调递增 32 位零填充十进制字符串 |
| 父链 | `parent_config` = 上一快照的 `config`；首个为 `None` |
| 返回 | `RunConfig(thread_id=生效 id, configurable={"checkpoint_id": 新 id})`；`context=None`；不复制调用方的 `metadata` / `tags` / 其它 `configurable` 键 |
| 快照组装 | 见 [checkpoint-persistence-contract.md](./checkpoint-persistence-contract.md) §3 |
| 原子性 | 一次 `put` 要么完整提交，要么存储完全不变 |
| 回调 | 提交并释放锁后调用 `on_checkpoint(深拷贝 snapshot)`；异常吞掉、不回滚 |
| 失败 | 深拷贝失败 ⇒ 原异常传播；无 I/O |

---

## 5. `put_writes` · 写待写入

```python
def put_writes(
    self,
    config: RunConfig,
    *,
    writes: Sequence[tuple[str, Any]],
    task_id: str,
    task_path: str = "",
) -> None: ...
```

| 规则 | 内容 |
|---|---|
| `writes` | `(channel, value)` 对的序列；`channel` MUST 是 `str`；否则 `TypeError` |
| `task_id` | MUST 是非空 `str`；否则 `TypeError` / `ValueError` |
| `task_path` | 缺省 `""`；内部保存；**不**出现在 `.pending_writes` 三元组 |
| 目标快照 | `config.configurable["checkpoint_id"]` 指定的（**上游同款**）；缺 key ⇒ `KeyError` |
| 无目标 | 指定 id 在本线程不存在 ⇒ `ValueError`（X-07）；**MUST NOT** 回退最新 |
| 去重 | 键 `(task_id, WRITES_IDX_MAP.get(channel, idx))`；普通通道跨调用同 `(task_id, idx)` **首次生效**；`__error__` / `__scheduled__` / `__interrupt__` / `__resume__` **最后一次生效**（覆盖） |
| 同调用内 | 保留通道重复 ⇒ **最后一次生效**；普通通道不同 `idx` ⇒ 全保留 |
| 顺序 | `.pending_writes` 按 `(task_path, task_id, idx)` 升序（上游 `writes_sort_key`） |
| 值 | 深拷贝 |
| 分层 | **MUST NOT** 修改任何快照的 `values` |

---

## 6. 查询 / 列表 / 删除

### 6.1 `get_tuple`

```python
def get_tuple(self, config: RunConfig) -> CheckpointTuple | None: ...
```

- `config.configurable["checkpoint_id"]` 有值 ⇒ 取该快照（不存在 ⇒ `None`）。
- 否则取该线程**最新**快照。
- 缺失 `thread_id` ⇒ `ValueError`。
- 未知线程 ⇒ `None`。

### 6.2 `list`

```python
def list(
    self,
    config: RunConfig | None = None,
    *,
    filter: Mapping[str, Any] | None = None,
    before: RunConfig | None = None,
    limit: int | None = None,
) -> Iterator[CheckpointTuple]: ...
```

| 参数 | 规则 |
|---|---|
| `config=None` | 全部线程；`thread_id` 按存储**插入序**（上游同款、不排序），同线程 checkpoint id **降序** |
| `config` 有 `thread_id` | 只列该线程 |
| `config.configurable["checkpoint_id"]` | 只列该 id |
| `filter` | 按 `metadata` 顶层 key 精确匹配（AND） |
| `before` | 排除 id **>= `before` 的 id**（同线程） |
| `limit` | `<= 0` ⇒ 空；否则最多 `limit` 条 |
| 返回 | **迭代器**；每项为深拷贝 `CheckpointTuple` |

### 6.3 `delete_thread`

```python
def delete_thread(self, thread_id: str) -> None: ...
```

- 删除该线程的**全部**快照 + 写入 + 内部状态（含计数器）。
- 幂等；未知线程 ⇒ 无操作。
- 不影响其它线程。
- `thread_id` 非 `str` ⇒ `TypeError`。

### 6.4 `delete_for_runs` / `copy_thread`

```python
def delete_for_runs(self, run_ids: Sequence[str]) -> None: ...
def copy_thread(self, source_thread_id: str, target_thread_id: str) -> None: ...
```

- **存在**（协议结构面）。
- ~~v1 **抛 `NotImplementedError`**（上游内存 saver 同款）。~~
- ~~运行级删除 / 线程复制属 B15F1 / B16F1 的存储后端职责。~~

> ⚠️ **【历史 · 已被 2026-12-07 增量取代 · 拆分而不删】**：两方法改为**自研真实现**
> （spec 增量裁定 14 / FR-104 / FR-105 · 偏离 **X-09**）⇒ 现行契约见
> **§13.1 `delete_for_runs`** 与 **§13.2 `copy_thread`**（本文件末尾增量节）。

---

## 7. 版本号

```python
def get_next_version(self, current: int | None, channel: None = None) -> int: ...
```

| 输入 | 输出 |
|---|---|
| `None` | `1` |
| `int` 且非 `bool` | `current + 1` |
| `bool` / `str` / 其它 | `TypeError` |

- `channel` 参数保留（上游兼容）；本 feature 忽略。
- **MUST NOT** 返回上游 `InMemorySaver` 的字符串形式。
- `put` **MUST NOT** 调用 `get_next_version` 改写 `metadata["scheduler"]` 的
  `channel_versions` / `node_versions` / `versions_seen`。
- checkpoint **顺位 id** 与 `get_next_version` 是**两个命名空间**：
  顺位 id = 每线程递增字符串；`get_next_version` = 调度版本 `int+1`。

---

## 8. `on_checkpoint` 数据源

```python
MemorySaver(on_checkpoint=callback)
```

| 规则 | 内容 |
|---|---|
| 时机 | 每次**成功** `put` 后，**恰一次** |
| 载荷 | `StateSnapshot` 的**深拷贝**；与 `get_tuple().snapshot` 同形（8 字段 · 同 id · 同 values / next / tasks / interrupts） |
| 锁 | 在释放 `RLock` 之后调用 |
| 异常 | 吞掉；不传播；不回滚已提交快照；不递归 |
| 与 `list()` | 同源；`list()` 是历史枚举 |
| 边界 | **不**接线 `stream(checkpoints)`；消费端归 B8F2 / B15F1；**MUST NOT** 伪造 stream 事件 |

---

## 9. 线程隔离 / 深拷贝 / 并发

| 项 | 规则 |
|---|---|
| 隔离 | `thread_id` 为一级键；不同线程的快照 / 写入 / 计数器互不可见 |
| 存入 | `put` / `put_writes` 深拷贝 |
| 取出 | `get_tuple` / `list` 返回深拷贝；`on_checkpoint` 收到深拷贝 |
| 深拷贝失败 | 原异常传播；不留下半成品；**MUST NOT** 退化为共享引用 |
| 并发 | 每实例 `RLock`；`put` / `get_tuple` / `list` / `delete_thread` 串行化；无数据串扰 |
| 回调重入 | `on_checkpoint` 在锁外 ⇒ 可安全再调用 saver；不死锁 |

---

## 10. 失败信号

| 场景 | 信号 |
|---|---|
| `values` / `metadata` 非 `Mapping` | `TypeError`（点名参数） |
| `writes` 元素 / `channel` 非法 | `TypeError` |
| `task_id` 非 `str` / 空 | `TypeError` / `ValueError` |
| `config` 缺 `thread_id` | `ValueError`（点名 `thread_id`） |
| `put_writes` 缺 `checkpoint_id` | `KeyError`（上游同款） |
| `put_writes` 指定 id 不存在 | `ValueError`（X-07） |
| `get_next_version` 非法 `current` | `TypeError`（比上游 base 对 `str` 的 `NotImplementedError` 更明确 · STRICTER） |
| `delete_thread` 非 `str` | `TypeError` |
| 深拷贝失败 | 原异常传播 |
| `delete_for_runs` / `copy_thread` | `NotImplementedError` |

- **MUST NOT** 新增 L1 异常类型。
- **MUST NOT** 做 I/O ⇒ 无 `OSError` / 超时 / 权限类失败。

---

## 11. 编译期注入（L3 · 与本 contract 相邻）

```python
g.compile(checkpointer=MemorySaver())
```

| 传入值 | 编译期 | 运行期落盘 |
|---|---|---|
| `None` | 接受 | 不落盘 |
| `True` / `False` | 接受并原样记录 | 不落盘（v1 无子图 · X-06） |
| 满足 L1 `Checkpointer` 协议的对象 | 接受 | 落盘 |
| 其它 | **`TypeError`** | —— |

- 校验在 **L3 `compile()`** 边界、用 **L1 的 `runtime_checkable` 协议**；
  **MUST NOT** 让 L3 import L4。
- 布尔判定 MUST 用 `isinstance(x, bool)`；**MUST NOT** 用 `x in (None, True, False)`
  （否则 `0 == False` / `1 == True` 会把数字误当合法值）。
- **接受面比上游更宽松**（X-08）：上游要求 `BaseCheckpointSaver` 子类，freegraph 接受任意
  满足 8 方法的鸭子类型对象（零依赖的必然取舍）。
- **运行期不再判 `isinstance`**：`effective_checkpointer` 只归一 `None` / `True` / `False` /
  `thread_id`（见 checkpoint-persistence-contract §1）。
- `CompiledGraph.checkpointer` 的记录方式零改动（B7F2 冻结面）。
- 该行为是 B7F2 偏离登记 X-4 的消解；差分 D-77 由 `DIFF` 改为 `SAME`。

---

## 12. 验收清单（与 spec FR / SC 对齐）

| # | 项 | 判定 | spec |
|---|---|---|---|
| 1 | `isinstance(MemorySaver(), Checkpointer)` | `True` | FR-001 · SC-006 |
| 2 | `InMemorySaver is MemorySaver` | `True` | FR-001 · SC-012 |
| 3 | `get_tuple` 三属性 | 存在 + 类型 | FR-011 · SC-007 |
| 4 | `snapshot` 8 字段 | 逐字段可读 | FR-012 · SC-008 |
| 5 | `put` / `put_writes` 关键字 | 逐字 | FR-013 · SC-002 |
| 6 | `__interrupt__` / `__resume__` | 逐字 | FR-014 · SC-009 |
| 7 | 指定 id 取回 | 命中 | FR-015 · SC-010 |
| 8 | `list` 过滤 / 排序 / 上限 | 逐项相等 | FR-016 · SC-010 |
| 9 | 深拷贝 / 线程隔离 | 修改返回值不污染 | FR-017 · SC-003 |
| 10 | 版本 | `int+1` + 调度版本不变 | FR-005 · SC-004 |
| 11 | `delete_thread` | 零残留 | FR-006 · SC-011 |
| 12 | `on_checkpoint` | 每次 `put` 一次 + 深拷贝 | FR-023 · SC-020 |
| 13 | 失败信号 | 内置异常 + 点名 | FR-031 / FR-032 |
| 14 | 编译期校验 | 非法 ⇒ `TypeError` | FR-010 · SC-013 |
| 15 | L4 依赖 | 只 L1 + stdlib | FR-008 · SC-024 |

---

# §13 增量契约（2026-12-07 · 十三法真实现）

> **规范性来源**：`spec.md` 的 `## 2026-12-07 B14F1 十三法真实现 + finished 载荷（增量）`
> （裁定 14…18 · FR-101…FR-120）。**冲突时以 spec 增量节为准。**
> **上游取证**：`langgraph 1.2.11` · **2026-12-07 重测**（行号见 §13.9）。

## 13.0 总则：实现来源分档

| 档 | 方法 | 口径 | 差分判词 |
|---|---|---|---|
| **甲 · 上游同构** | `get` · `with_allowlist` · `get_delta_channel_history` · `config_specs` | 与上游行为面逐字同构（含怪癖） | **SAME** |
| **乙 · 自研真实现** | `delete_for_runs` · `copy_thread` · `prune` | 按上游 **docstring 语义规格**自研 | **`DIFF · 上游无实现`**（X-09） |

**硬纪律**：`MemorySaver` 中 `raise NotImplementedError` 的出现次数 MUST == **0**（SC-101）。

## 13.1 `delete_for_runs(run_ids)` → `None`（乙档）

| 项 | 契约 |
|---|---|
| **语义** | 删除快照 `metadata["run_id"] ∈ run_ids` 的**全部**快照**及其 pending writes** |
| **载体** | 快照 `metadata` 的 `run_id` 键（上游 `CheckpointMetadata.run_id` · `base/__init__.py:60-61`） |
| **幂等** | `run_ids` 为空 / 无命中 ⇒ **无操作 · 不抛** |
| **隔离** | MUST NOT 影响其它 run / 其它线程 |
| **失败信号** | `run_ids` 非序列 / 元素非 `str` ⇒ `TypeError`（X-10 · STRICTER） |
| **当前限制** | freegraph 运行期**不写** `metadata["run_id"]`（`RunConfig.run_id` 运行期被忽略 · `contracts/types.py:358`）⇒ 本契约交付**能力面**；运行期填充归 **B16F1**（spec **L-4** / I-6）⇒ 测试用**手工构造** `metadata` 验证 |
| 判据 | FR-104 · SC-102 |

## 13.2 `copy_thread(source_thread_id, target_thread_id)` → `None`（乙档）

| 项 | 契约 |
|---|---|
| **语义** | 把 `source` 的全部快照复制到 `target` |
| **硬要求** | MUST 复制**完整父链** —— 全部祖先快照**及其 pending writes**（上游 docstring `base/__init__.py:388-396`：只复制头快照 ⇒ target 的 DeltaChannel 状态**不可重建**） |
| **保真** | MUST 保留原 `checkpoint_id` 与**父链指向**；pending writes 按 `(task_id, channel, value)` 与 `WRITES_IDX_MAP` 去重键一并复制 |
| **计数器** | `target` 的顺位 id 计数器**独立初始化** ⇒ 复制后 `source` 仍可继续写入而不串扰 |
| **幂等** | `source` 不存在 ⇒ **无操作 · 不抛** |
| **同线程** | `source == target` ⇒ **无操作**（**freegraph 自创语义** · 上游恒抛异常、走不到此分支 ⇒ **X-13** · MUST NOT 字面自复制 · MUST NOT 报错） |
| **失败信号** | 非 `str` 参数 ⇒ `TypeError`（X-10） |
| 判据 | FR-105 · SC-103 · 差分 **D-22**（父链）+ **D-22′**（同线程 · 判词 `DIFF · 上游无对位`） |

## 13.3 `prune(thread_ids, *, strategy="keep_latest")` → `None`（乙档）

| 项 | 契约 |
|---|---|
| **`strategy` 两值** | `"keep_latest"` ⇒ 每线程**只保留最新**快照（含其 pending writes）；`"delete"` ⇒ **删除全部** |
| **失败信号** | 其它 `strategy` ⇒ `ValueError`（点名支持集 · X-10 · STRICTER） |
| **原子性** | MUST NOT 在裁剪后留下「有快照无父链」的悬挂写入（同 FR-031 口径） |
| **DeltaChannel 安全** | MUST 取上游三条安全策略之一（`base/__init__.py:413-435`）；freegraph 取**第三条**「跳过使用了 `DeltaChannel` 的线程」（research **D-22**：第一/二条依赖写侧能力 · 本增量不可行） |
| **判定依据** | **`metadata["scheduler"]` 的 `delta_channels` 键**（加性新键 · 值为该线程用到的 DeltaChannel 通道名集合）；`MemorySaver` **只读**、MUST NOT 解释其内容 |
| **保守缺省** | **该键缺席 ⇒ 跳过该线程**（无法判定 ⇒ 不动 · **MUST NOT** 静默裁剪） |
| **禁止** | MUST NOT 新增持久化载体（合裁定 8）· MUST NOT import L2（G25）· MUST NOT 产生「静默重建为空」的 delta 通道 |
| **当前限制** | 写入方 = **L3 调度侧**（指名 v1 owner **B7F1 余量 / B27F1** · spec **I-10** / **L-3**）⇒ 接线前**所有线程走保守缺省** |
| 判据 | FR-106 / FR-107 · SC-104（含「静默丢失事件数 == 0」） |

## 13.4 `get(config)` → `StateSnapshot \| None`（甲档）

| 项 | 契约 |
|---|---|
| **语义** | 委托 `get_tuple(config)`：命中 ⇒ 返回其 **`.snapshot`**（L1 `StateSnapshot` 的 8 字段）；未命中 ⇒ **`None`**（**不抛**） |
| **上游对位** | 上游 `get` 返回 `value.checkpoint`（`Checkpoint` · 7 字段 TypedDict · `base/__init__.py:93-125`）；freegraph 的**逐字段对位物**：`channel_values`↔`values` · `channel_versions` / `versions_seen`↔`scheduler` 同名键 · `id`↔`config.configurable["checkpoint_id"]` · `ts`↔`created_at` |
| **订正** | spec 第一轮 Q5 曾写 `StateDict \| None` ⇒ **作废**（第二轮 Q2 = A · research **D-25**） |
| 判据 | FR-102 · SC-101 |

## 13.5 `config_specs`（property）→ `list`（甲档）

| 项 | 契约 |
|---|---|
| **值** | MUST 维持 **`return []`**（上游缺省同构 · `base/__init__.py:241-248`）⇒ **实证结论：缺省即真实现** |
| **硬纪律** | MUST NOT 改为抛异常 —— 它是 **property**，CPython 3.11 的 `runtime_checkable.__instancecheck__` 做**实例级 hasattr**（触发 getter · `hasattr` 只吞 `AttributeError`）⇒ getter 抛异常会**连带炸掉** `isinstance` 与 `compile(checkpointer=...)`（research **D-26** 补记 · 2026-12-06 CI 修复） |
| 判据 | FR-103 · 差分 **D-16** |

## 13.6 `get_delta_channel_history(*, config, channels)` → `Mapping[str, ...]`（甲档）

| 项 | 契约 |
|---|---|
| **返回契约** | 逐字同构上游 `base/__init__.py:649-676`：每通道一条 `{writes, seed?}` |
| **`writes`** | **旧→新**（`PendingWrite` 三元组序列）；`pending_writes` 逆序累积后整体 `reversed` |
| **`seed`** | **仅在命中最近有值祖先时出现**；未命中 ⇒ **不写该键**（**MUST NOT** 写 `None`） |
| **走法** | 走 **`parent_config`**（**非** `list(before=)`）⇒ 分叉线程只有**在路径上**的祖先参与；每祖先**只访问一次** |
| **seed 祖先自身** | MUST 参与 writes 收集（上游 `memory/__init__.py:161-166` 同款：「blob 是**其祖先处**的值 · 该祖先自己的 writes 仍被收集」） |
| **空入参** | `channels` 为空 ⇒ **`{}`**（上游早退 · `:648`） |
| **载体差异** | 上游读 `tup.checkpoint["channel_values"]`；freegraph 无该字段 ⇒ 读**稀疏状态 `values`**（**X-11**） |
| **Beta** | 上游标注 **Beta**（`base/__init__.py:611-618` · DR-7）⇒ 换版本 MUST 重核实（FR-116） |
| **当前限制** | 写侧未接线前 **`seed` 恒缺省**（`DeltaChannel.checkpoint()` 恒 `_MISSING` + blob 写入归 B7F1/B27F1）⇒ spec **L-1**；差分 **D-19** 判词为「**形状对拍**、非值对拍」 |
| 判据 | FR-108 · SC-105 |

## 13.7 `with_allowlist(extra_allowlist)` → `Checkpointer`（甲档）

| 项 | 契约 |
|---|---|
| **空清单** | MUST **返回 `self`**（`is` 同一对象 · 上游同款早退） |
| **非空** | MUST 返回 **`copy.copy` 浅克隆**（存储容器**不**深拷贝 · 与原实例**共享**底层数据 —— 该行为**照抄上游** `:743-751`） |
| **当前限制** | freegraph **无 msgpack serde**（X-05 / X-12）⇒ 本契约**只交付方法面**（浅克隆 + `self` 早退 + 携带清单），**无可观察语义效果**；作用面由 **B15F1** 兑现（spec **I-7** / **L-2**） |
| **禁止** | MUST NOT 制造**假效果**（SC-106 明列「制造假效果的数量 == 0」） |
| 判据 | FR-109 · SC-106 · 差分 **D-20** |

## 13.8 `finished` 载荷的透明存取（裁定 15）

| 项 | 契约 |
|---|---|
| **不透明性** | `MemorySaver` MUST NOT 解释 `finished` 语义 —— 通道 `checkpoint()` 产什么就存什么，取回**原样相等**（`==`） |
| **冻结载荷形状**（B5F1 契约 §8.1–§8.7） | `LastValueAfterFinish` ⇒ `(value, finished)`（无值 ⇒ `_MISSING` · `defer_channels.py:141-145`）· `NamedBarrierValueAfterFinish` ⇒ `(seen, finished)` · `NamedBarrierValue` ⇒ `seen` · `DeltaChannel` / `UntrackedValue` ⇒ 恒 `_MISSING` |
| **载体事实** | `SchedulerState.to_checkpoint()`（`superstep.py:315-352`）**不含 `channels`** ⇒ `finished` 随**稀疏状态 `values`** 走；`put` 对 `values` 深拷贝原样存取 |
| **版本位** | 上游形状 `pregel/_algo.py:338-339`（`finish()` 真 ⇒ `checkpoint["channel_versions"][chan] = next_version`）；freegraph 由 **B7F1 收官增量**交付 ⇒ 本增量只**核实 + 断言往返相等**；MUST NOT 引入第二套版本口径（沿用裁定 4 / SC-004） |
| **禁止** | MUST NOT 新增 `finished` 相关公开符号 / 查询面（语义消费归 **B28F1** · spec **I-2**） |
| 判据 | FR-110 / FR-111 / FR-112 · SC-107 / SC-108 |

## 13.9 DeltaChannel 快照面（裁定 16 · 按层可交付面拆分）

| 件 | 归属 | 契约 |
|---|---|---|
| **① 读侧** | **B14F1（本增量）** | §13.6 的 `get_delta_channel_history` |
| **② blob 载体** | **B14F1（本增量）** | `_DeltaSnapshot` —— **单字段冻结数据类**（字段 `value`）· 住 **L1** `freegraph.contracts`（research **D-23**：L3 / L4 均只依赖 L1 ⇒ 唯一合规落点；上游同位物住 `checkpoint/serde/types.py`）· **纯数据**（可 JSON 序列化 · C19 ③）· **下划线前缀** ⇒ **不进任何 `__all__`** |
| **③ 回放原语** | **B14F1（本增量）** | 「祖先写入旧→新**一次** `reducer` 调用 + `Overwrite` 作重置点」的 **L4 纯数据实现**（同构 `channels/delta.py:139-157`）；**reducer 由调用方以参数传入** ⇒ MUST NOT import L2 |
| **④ 写侧时机** | **B7F1 余量 / B27F1** | `snapshot_frequency` / `DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT` 双触发（`pregel/_checkpoint.py:50-79`）+ `counters_since_delta_snapshot` 推进 ⇒ spec **I-1** / **L-1** |
| **⑤ 通道识别** | **B5F1 补做** | `DeltaChannel.from_checkpoint` 识别 `_DeltaSnapshot` blob（上游 `delta.py:133-134`）⇒ spec **I-1** / FR-115 |

**Beta 漂移重核实（DR-7）**：`DeltaChannel`（`channels/delta.py:29-37`）·
`get_delta_channel_history`（`base:611-618`）· `DeltaChannelHistory`（`base:152-156`）·
`counters_since_delta_snapshot`（`base:65-67`）在上游**全部标注 Beta**
⇒ 换版本 MUST 重核实全部锚点；已冻结的载荷形状（恒 `_MISSING`）照旧冻结；
**MUST NOT** 因 Beta 而裁剪集成面。

## 13.10 上游锚点（2026-12-07 重测 · `langgraph/checkpoint/base/__init__.py`）

`config_specs :241` · `get :250` · `get_tuple :262` · `list :277` · `put :301` ·
`put_writes :324` · `delete_thread :344` · `delete_for_runs :355` · `copy_thread :374` ·
`prune :398` · `get_delta_channel_history :607`（实现体 `:649-676`）· `get_next_version :721` ·
`with_allowlist :742`（实现体 `:743-751`）。
其它：`Checkpoint` `:93-125`（7 字段）· `CheckpointTuple` `:140-147`（**5 字段**）·
`DeltaChannelHistory` `:150-182` · `counters_since_delta_snapshot` `:62-81` · `run_id` `:60-61`。

> ⚠️ **`COMPAT.md:279` 的「2026-12-04 实测订正」是错误订正**（其 `:219/:227/:374/:582/:713/…`
> 与实装 1.2.11 不符）；被它「订正」掉的 `COMPAT.md:46` 行锚点 `:355,374,398,607,742`
> **反而正确** ⇒ 同批回改（plan 增量 **IR-1**）。

## 13.11 增量验收清单（与 spec FR / SC 对齐）

| # | 项 | 判据 | spec |
|---|---|---|---|
| 16 | 六 stub 移除 | `NotImplementedError` 次数 == 0 | FR-101 · SC-101 |
| 17 | `get` 返回形状 | `StateSnapshot \| None` · 未命中不抛 | FR-102 · SC-101 |
| 18 | `config_specs` | `== []` 且 property 不抛 | FR-103 |
| 19 | `delete_for_runs` | 按 run 删除 + 幂等 + 隔离 | FR-104 · SC-102 |
| 20 | `copy_thread` | **完整父链** + 同线程无操作 | FR-105 · SC-103 |
| 21 | `prune` | 两策略 + 保守缺省 + 静默丢失 == 0 | FR-106 / FR-107 · SC-104 |
| 22 | `get_delta_channel_history` | `{writes,seed?}` · `seed` 缺键非 `None` | FR-108 · SC-105 |
| 23 | `with_allowlist` | 空 ⇒ `self`；非空 ⇒ 浅克隆共享 | FR-109 · SC-106 |
| 24 | `finished` 往返 | 相等率 100% · 解释分支 == 0 | FR-110 · SC-107 |
| 25 | `_DeltaSnapshot` | 单字段 · 不进 `__all__` · 可 JSON | FR-113 · SC-109 |
| 26 | 类型收紧 | `Any` == 0 · `TYPE_CHECKING` 生效 | FR-117 · SC-110 |
| 27 | 判词分流 | **假 SAME == 0** | FR-119 · SC-111 |
| 28 | 零依赖 | 第三方 import == 0 · G25 绿 | FR-120 · SC-112 |

---

## 14. 2026-12-21 增量：静态类型兼容（CheckpointTupleShape 只读属性 · 裁定 19 / 20）

> 规范性来源：spec `## 2026-12-21 B14F1 增量`。**运行期契约零变化** —— 本节只修订
> **静态类型面**（镜像成员声明形态）并新增**静态回归门禁**判据。

### 14.1 镜像成员声明形态（FR-121 · 裁定 19）

`CheckpointTupleShape` 三成员由可变变量声明改为**只读 `@property`** 声明：

```python
class CheckpointTupleShape(Protocol):
    @property
    def snapshot(self) -> StateSnapshot: ...
    @property
    def pending_writes(self) -> tuple[tuple[str, str, Any], ...]: ...
    @property
    def scheduler(self) -> dict[str, Any]: ...
```

- 字段名 / 类型 / 语义**逐字不变**（§3 读侧载体表继续有效）；L4 `CheckpointTuple`
  **零改动**（§3 的 `frozen=True, slots=True` 形态即最终形态）。
- 修订动机：mypy 结构性检查要求 Protocol 可变成员可写 ⇒ frozen dataclass 只读属性
  **不满足**可变成员镜像（`expected settable variable, got read-only attribute` ·
  research D-31 负对照 6 错实证）⇒ `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver`
  静态不满足 `Checkpointer`。
- 不变项：typing-only · 非 `runtime_checkable` · 不进任何 `__all__` · L1→L4 零 import
  （G25）· `Checkpointer` 十三法签名零改动（§5 / §6 的 `get_tuple` / `list` 返回类型
  继续引用镜像 · 收紧不放宽）。

### 14.2 静态兼容判据（FR-122 / FR-123 · SC-113）

| 判据 | 口径 |
|---|---|
| 三真实 saver → `Checkpointer` | `MYPYPATH=src mypy --strict --follow-imports=silent <夹具>` 报错数 == **0**（含 `with_allowlist` 链） |
| `CheckpointTuple` → `CheckpointTupleShape` | 同命令报错数 == **0**（含 `get_tuple` 返回消费点） |
| 夹具落点 | `tests/persistence/fixtures/`（G2 内部 import 档扫 `tests/contracts/**` ⇒ 不得落彼处 · research D-33） |
| 缓存隔离 | 用例 MUST 独立 `--cache-dir`（缓存串扰实证：负对照假报 Success · research D-34 / K-17） |
| CI 可用性 | CI 环境 mypy 缺失 ⇒ 用例**失败**（非 skip · SC-115） |
| 版本纪律 | `mypy>=1.20`（D-32）· 大版本变化 MUST 重核实判据 |

### 14.3 既有夹具修复义务（FR-124 · RED-20）

`tests/contracts/fixtures/external_impl.py` 在 `mypy --strict` 下现存 **22 errors /
7 类**（research D-37 全量清单 · 含裁定 20 原 5 类 + 新发现 `:46` / `:51` 实现-注解不符
2 类）⇒ 门禁启用与修复**同批**（MUST NOT 写永久红 CI）；修复 MUST NOT 用
`# type: ignore`、MUST NOT 把注解放宽为 `Any`（违 SC-110 收紧方向）。

### 14.4 增量验收清单（与 spec FR / SC 对齐 · 接 §13.11 第 28 行）

| # | 项 | 判据 | spec 条目 |
|---|---|---|---|
| 29 | 镜像只读声明 + 载体可赋性 | mypy 报错数 == 0（正对照实证） | FR-121 · SC-113 |
| 30 | 三 saver 静态满足 `Checkpointer` | mypy 报错数 == 0（含 allowlist 链） | FR-122 · SC-113 |
| 31 | 门禁不恒 skip + CI 可用性断言 | CI 真跑；mypy 缺失 ⇒ 失败 | FR-123 · SC-115 |
| 32 | 既有修复同批 + 冻结断言不弱 | 无永久红 CI；shape_mirror 断言逐字保留 | FR-124 · SC-114 |
| 33 | 运行期零回归 + 发行面零变化 | pytest ≥ 基线；`Requires-Dist` 仍空；`__all__` 27 不变 | SC-114 |
