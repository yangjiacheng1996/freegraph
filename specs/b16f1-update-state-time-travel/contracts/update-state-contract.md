# Contract · `update_state`（状态更新 + 分叉）

**Feature**: B16F1 · **Date**: 2026-11-23 · **Spec**: [../spec.md](../spec.md)
**Plan**: [../plan.md](../plan.md) · **Data model**: [../data-model.md](../data-model.md)
**Upstream**: `langgraph 1.2.11` · `pregel/main.py:1590-2054` / `:2515-2526` ·
`use-time-travel.md:78-123`

> 本 contract 冻结 **L1 `CompiledGraph.update_state`** 的对外面，以及 **L2 私有**
> `runtime/_time_travel.py` 的行为边界。实现代码落 L2；L3 只编排；L4 只提供
> `put` / `put_writes` 存储渠道（鸭子类型，不 import `freegraph.persistence`）。

---

## 1. 调用形态（锁定）

```python
update_state(
    config: RunConfig | Mapping[str, Any] | None,
    values: StateDict,
    as_node: str | None = None,
) -> RunConfig
```

| 项 | 锁定值 |
|---|---|
| 方法位置 | `freegraph.graph` 门面返回的编译产物（L3 `CompiledGraph`） |
| `config` | `RunConfig` / 普通映射 / `None`；**MUST NOT** 裸 `str` / 数字（`TypeError`）；`None` 仅在类型层接受（解析后缺 `thread_id` ⇒ `ValueError`） |
| `values` | `Mapping`（任意 Mapping 运行时复制为 dict）；非 Mapping / `None` ⇒ `TypeError` |
| `as_node` | `str \| None`；非 `str` / `None` ⇒ `TypeError`；不存在 / 歧义 ⇒ `InvalidUpdateError` |
| 返回 | `RunConfig`：`thread_id` = 生效 thread；`configurable["checkpoint_id"]` = 新 id；`context` = `None` |
| saver | 只用 `compile(checkpointer=...)`；`None` / `True` / `False` ⇒ `ValueError("No checkpointer set")` |
| 导出 | 不新增模块级导出；门面符号面零改动 |

**L1 协议改动（R-1 · 已追认）**：`contracts/protocols.py` 的 `update_state`
`config` 注解放宽、返回类别改为 `RunConfig`；其余五方法 / 字段面 / 异常类型不变。

---

## 2. 基准定位

```text
cfg = resolve_read_config(config)          # thread_id / checkpoint_ns 校验
explicit_id = checkpoint_id_of(cfg)        # configurable["checkpoint_id"] 非空 str
base = saver.get_tuple(cfg)                # 显式 id ⇒ 该快照；否则最新
```

| 情况 | 行为 |
|---|---|
| 显式 id 存在 | 以该 `StateSnapshot` 为基准 |
| 显式 id 不存在 | `ValueError`（点名 `checkpoint_id`） |
| 无显式 id，thread 有快照 | 以该 thread 最新快照为基准 |
| 无显式 id，thread 不存在 / 空 | `ValueError`（点名 `thread_id` / 无基准） |
| `checkpoint_ns` 非空 | `ValueError`（v1 无子图） |

- **MUST NOT** 静默新建 thread / 写初始快照 / 回退到 latest（显式 id 场景）。

---

## 3. 处理流水线（L2）

```text
1. state = SchedulerState.from_checkpoint(base.scheduler)
2. _restore_channels(spec, state, base.snapshot.values)   # 深拷贝语义
3. state.fanout.clear()                                   # 不继承基准 pending fan-out
4. node = resolve_as_node(state, spec, as_node)           # §4
5. writes = {key: (value,) for key, value in values.items()}
6. gotos, fanout = _evaluate_source_routes(
       spec, state, node, writes,
       channels=_run_channels(spec, state),
       route_config=raw_config)                           # C8 / 条件边
7. _commit_outcome(
       spec, state, task_id=0, target=node,
       outcome=_TaskOutcome(writes=writes, gotos=(), error=None,
                            interrupts=(), fanout=()),
       extra_gotos=gotos, extra_fanout=fanout)            # 本地 TaskId=0；node_versions / dynamic_edges / fanout
8. _merge_writes(spec, state, [(node, node, writes)])     # C6 合并 + channel_versions
9. _clear_step_end(spec, state, written)                  # 路由通道清理（同普通执行）
10. next_nodes = tuple(_determine_triggers(spec, state))  # 标准触发目标
11. new_cfg = saver.put(
       config_for_checkpoint(cfg, base_id),
       values=_sparse_state(spec, state),
       metadata=_metadata(state, next_nodes, tasks=(), interrupts=(),
                           suspension_kind=None, static_ack=None))
12. return new_cfg
```

**关键约束**：

- **不执行** `as_node` 节点函数；只跑 writers / 条件边。
- 合并 / 路由 / 触发全部复用 `superstep.py` 的正常执行路径；**MUST NOT** 另写第二套。
- 合并 / 路由 / `put` 失败 ⇒ 原异常传播；存储**零变化**（`put` 之前不写存储）。
- `context` 不参与任何步骤。

---

## 4. `as_node` 解析

| 情形 | 结果 |
|---|---|
| 显式 `str` 且存在于 `spec.nodes` | 使用 |
| 显式但不存在 | `InvalidUpdateError`（消息点名节点） |
| 非 `str` / `None` | `TypeError` |
| 省略，图恰 **1 个节点** | 使用该节点（上游兜底） |
| 省略，`versions_seen` 有唯一最后更新者 | 使用该节点 |
| 省略，最后更新者并列 | `InvalidUpdateError("Ambiguous update, specify as_node")` |
| 省略，`versions_seen` 无节点记录 | `InvalidUpdateError`（同款） |

> 推断镜像上游 `main.py:1875-1935`（单节点兜底 + `versions_seen` 最后更新者）。
> **MUST NOT** 用 `node_versions` / 「入口节点」作为回退；v1 无 `input_channels`，
> 上游该兜底列能力边界（spec 裁定 9）。

---

## 5. 合并语义（C6）

| 通道 | 结果 |
|---|---|
| 覆盖型 | 新值覆盖 |
| 归约型 | `Channel.update([value])`（如 `old + value`） |
| 未知 key | `InvalidUpdateError`（`invalid_keys` 保序） |
| 单 key 多值 | 不可能（`Mapping`） |

- 合并只操作**副本**；基准快照 / pending writes 零变化。
- 归约器异常 / 不可深拷贝 ⇒ 原异常；存储零变化。
- 合并顺序 = 通道映射顺序（与普通执行同款）。

---

## 6. 新快照（8 字段）

| 字段 | 值 |
|---|---|
| `values` | C6 合并后的完整稀疏状态 |
| `next` | `as_node` 后继（标准触发目标；`tuple[str, ...]`；可为 `()`） |
| `config` | 新 `RunConfig`（`thread_id` + 新 id；`context is None`） |
| `metadata` | `next` / `interrupts=()` / `tasks=()` / `suspension_kind=None` / `static_ack=None` / `scheduler` |
| `created_at` | UTC ISO-8601（新值） |
| `parent_config` | **基准快照 config** |
| `tasks` | `()` |
| `interrupts` | `()` |
| pending writes | **初始空**（不复制基准）；该分支快照**兼任本分支 anchor**，可承载首轮 pending 留痕，但 MUST NOT 回写原历史快照 |

- **静态标记清空**：`suspension_kind=None`、`static_ack=None`；后继再次命中静态断点
  ⇒ 正常再次暂停（与静态快照 replay 保留 ack 明确不同）。
- **anchor 兼任**：从该分支快照 `invoke(None, fork_config)` **MUST NOT** 再追加 anchor；
  历史增量 = 分支快照 + 执行快照。
- **fan-out**：目标落 `.scheduler["fanout"]`，`next` 可为 `()`；读取层按 B15F1
  next-tasks 重建任务。

---

## 7. 失败信号

| 场景 | 异常 | 消息要点 |
|---|---|---|
| 未挂 saver | `ValueError` | 含 `No checkpointer set` |
| 缺 / 空 `thread_id` | `ValueError` | 点名 `thread_id` |
| 裸 `str` / 数字 config | `TypeError` | — |
| 显式 `checkpoint_id` 不存在 | `ValueError` | 点名 `checkpoint_id` |
| thread 不存在 / 无基准 | `ValueError` | 点名 `thread_id` / 无基准 |
| `checkpoint_ns` 非空 | `ValueError` | v1 无子图 |
| `values` 非 `Mapping` | `TypeError` | — |
| 未知 state key | `InvalidUpdateError` | `invalid_keys` |
| `as_node` 非 `str` / `None` | `TypeError` | — |
| `as_node` 不存在 | `InvalidUpdateError` | 点名节点 |
| `as_node` 歧义 / 无历史 | `InvalidUpdateError` | 含 `Ambiguous update, specify as_node` |
| 合并 / 深拷贝失败 | 原异常 | — |

- MUST NOT 新增 L1 异常类型；失败时存储零变化。

---

## 8. 使用示例（契约形态）

```python
# 1) 跑完 / 中断后取历史
history = list(graph.get_state_history({"thread_id": "t"}))
before_b = next(s for s in history if s.next == ("b",))

# 2) 分叉：覆盖型 + 归约型
fork_cfg = graph.update_state(before_b.config, {"x": 99, "messages": ["try-b"]})

# 3) 继续执行
result = graph.invoke(None, fork_cfg)

# 4) 原历史仍完整；新分支首条 parent_config == before_b.config
assert list(graph.get_state_history({"thread_id": "t"}))[0].parent_config is not None
```

> 以上只示对外形态；具体节点 / schema 由 `quickstart.md` 的可执行场景给出。

---

# 增量契约（2026-12-11 · FR-027…FR-032 · §1…§8 原文保留为历史口径）

> 拆分而不删：§1 的「锁定签名」为 2026-11-23 核心轮口径；本节增补后的**现行签名**
> 以 §9 为准。规范权威 = spec 裁定 11…13 + FR-027…FR-032。

## 9. 签名增补（现行 · B2F1 FR-204 行为位兑现 · 签名零破）

```python
update_state(
    config: RunConfig | Mapping[str, Any] | None,
    values: StateDict | None,          # None 仅与 as_node=END 搭配（§11）
    as_node: str | None = None,
    *,
    task_id: str | None = None,        # 不透明归属键（§12）
) -> RunConfig
```

| 增补项 | 锁定值 |
|---|---|
| `values=None` | **仅** `as_node=END` 时合法（§11）；其余 ⇒ `TypeError`（§1 原规则保留） |
| `task_id` | `str \| None`；非 `str` 非 `None` ⇒ `TypeError`（点名）；合法 `str` 无对应任务 ⇒ **静默**（上游同款 · MUST NOT 自造失败信号） |
| 委托 | `update_state(...)` ≡ `bulk_update_state(config, [[StateUpdate(values, as_node, task_id)]])`（上游 `main.py:2526` 逐字同款 · 共用实现体） |

## 10. fresh-thread 初始化（FR-031 · 判据翻转 T-3）

- 该 thread 无任何快照**且**无显式 `checkpoint_id` ⇒ **初始化成功**（FR-004 行 3 翻转；
  显式 id 不存在仍 `ValueError` · 未挂 saver 仍 `ValueError` · ns 非空仍 `ValueError`）；
- `as_node` 省略 ⇒ 入口点归属：值经 `_apply_input_writes`（C6 同款 · 未知 key ⇒
  `InvalidUpdateError`）直写通道 ⇒ 新快照 `next` = **入口节点集合**；
- `as_node` 显式 ⇒ 既有校验 / 合并 / 后继管道以空基准运行；
- 首条快照：id = 该 thread 首个顺位；`parent_config` = 入参 config（无 id · 同
  `put_initial` 口径）；`tasks == ()` · `interrupts == ()` · 静态标记清空。

## 11. `values=None + as_node=END` 清空任务（FR-030）

- 新快照：**无值写入**（基准 `values` 原样透传）· `next == ()` · `tasks == ()` ·
  `interrupts == ()` · 静态标记清空 · 只追加不回滚；
- **`task_id` 在该路径忽略**（上游同款：清空分支不走任务归属 · 不写归属标记）；
- 同一 superstep 多条含 `None+END` ⇒ `InvalidUpdateError`（上游 `:1673-1676` 要点同款）；
- fresh thread + `None+END` ⇒ 首条空快照（上游 `saved is None` 守卫同款）；
- `values=None` + `as_node ≠ END`（含省略）⇒ `TypeError`（既有信号保留）。

## 12. `bulk_update_state` 与 `StateUpdate`（FR-028 / FR-029 · Q2=A / Q4=B）

```python
# 契约层（第 31 符号 · contracts/types.py · NamedTuple）
class StateUpdate(NamedTuple):
    values: StateDict | None
    as_node: str | None = None
    task_id: str | None = None

# CompiledGraph 第 8 方法（协议 + L3 薄委托 · 门面 10 不变）
bulk_update_state(
    config: RunConfig | Mapping[str, Any] | None,
    supersteps: Sequence[Sequence[StateUpdate]],
) -> RunConfig
```

- **外层顺序链**：第 i 个 superstep 基准 = 第 i-1 次 `put` 返回 config ⇒ N superstep
  ⇒ N 条新快照、父链接续（裁定 3 机制复用）；
- **内层同轮多条目**：每条 `as_node` **必填**（缺省 ⇒ `InvalidUpdateError`「as_node is
  required…」要点）；顺序作用于同一 state 副本；`next` = 全部条目应用后触发判定一次；
- **元素转换**：`StateUpdate` 实例或 3 元序列鸭子接受；非序列 / 非 3 元 ⇒ `TypeError`；
- **静态预校验**（整批先于循环）：外层空 / 内层空 ⇒ `ValueError`（点名 · 上游
  `:1619-1623`）+ 类型 / `as_node` 存在 / 未知 key / None+END 规则 ⇒ **静态失败零写入**；
- **原子性边界**：单 superstep 内失败 ⇒ 该 superstep 零变化；**跨 superstep 非原子**
  （已提交保留 · 上游同款 · IS-Δ4）；
- **`task_id` 归属**（§9 同款）：非 `None` 条目记入 metadata 内部标记键
  `_freegraph_task_writes`（`(as_node, task_id)` 插入序 · data-model §11.2）；
  「pending task 完成语义」**不移植**（R-Δ1 语义边界 · 差分 D-164 判词注记）。

## 13. L-2 `run_id` 契约（FR-032 · 裁定 13 · X-07）

- `ExecutionInfo.run_id` = `current_stream_ids()[0]`（节点执行现场 · 与信封 / span
  同值；无绑定 ⇒ `None`）；
- 快照 `metadata["run_id"]` = 同一值（`_metadata()` 单点 · 三写盘路径全覆盖 ·
  **L4 零改动**；无 run 上下文 ⇒ 键在值 `None` · R-Δ2）；
- `delete_for_runs` 判定逻辑零变化（数据源接通 · IS-Δ7）；
- `RunConfig.run_id` **维持忽略**（注入生效次数 == 0 · IS-Δ6 · B2F1 D11 承继）；
- 上游差异（回填用户 config 值）= **X-07** 已登记 DIFF；解冻路径 = 另轮破 B2F1 D11。

## 14. 失败信号增补（裁定 8 家族内 · MUST NOT 新增 L1 异常类型）

| 场景 | 信号 |
|---|---|
| `task_id` 非 `str` 非 `None` | `TypeError`（点名 · X-05 同源 STRICTER 附注 · D-169） |
| `supersteps` 空列表 / 任一内层空列表 | `ValueError`（点名 · 上游 `:1619-1623` 同款） |
| `StateUpdate` 元素非 `StateUpdate` / 非 3 元序列 | `TypeError` |
| 内层多条缺 `as_node` | `InvalidUpdateError`（上游 `:1941-1944` 同款） |
| 同 superstep 多条含 `None+END` | `InvalidUpdateError`（上游 `:1673-1676` 同款） |
| `values=None` + `as_node ≠ END` | `TypeError`（既有 · 保留） |
| 其余 | §1…§8 全部失败信号**逐字不变** |
