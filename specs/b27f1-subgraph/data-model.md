# Data Model · B27F1 子图（C26）

**功能块**: B27F1 · **Date**: 2026-12-14（plan 轮 Phase 1 产物）
**权威来源**: [spec.md](./spec.md)（Key Entities · FR-001…FR-029）· [research.md](./research.md)
（R-1…R-12 · §2 上游机制映射）· [contracts/subgraph-runtime-contract.md](./contracts/subgraph-runtime-contract.md)
（不变量 I-1…I-13）

---

## 1. 实体

### 1.1 `checkpoint_ns`（命名空间载体 · 三表征并存 · R-2）

| 表征 | 形态 | 根 | 子层示例 | 权威锚点（上游） |
|---|---|---|---|---|
| **config / saver 侧** | `str`（`configurable["checkpoint_ns"]`） | `''` | `'child:<tid>'` · 三层 `'mid:<tid>\|inner:<tid2>'` | `_constants.py:58` · 装配 `_algo.py:615/624` |
| **stream 事件侧** | `tuple[str, ...]`（每层一元素 · 元素 = `name:task-id`） | `()` | `('child:<tid>',)` · 三层 `('mid:<tid>', 'inner:<tid2>')` | `_loop.py:367-371`（`split(NS_SEP)`）· P-hitl/E-a |
| **`ExecutionInfo` 侧** | `str` = **任务级全链 ns**（含本任务段） | 根节点 = `'r:<tid>'`（**非空**） | `'child:<tid>\|cn:<tid2>'` | `_algo.py:694-700` · **P-EI 实测** |

**常量**（逐字照抄）：`NS_SEP = "|"`（`_constants.py:87`）· `NS_END = ":"`（`:89`）·
键名 `"checkpoint_ns"`（`:58`）。
**纪律**：三表征 MUST NOT 统一化（上游怪癖 · 原则 XI 纪律② · 探针 E-a/E-b/P-EI 实证）。

### 1.2 子图节点绑定（wrapper · R-1）

- **builder 侧**：`_NodeRecord.action` = 编译产物（`CompiledGraph`）——`add_node` 新接受分支。
- **L2 载体**：`NodeSpec.run` = **子图 wrapper**（不新增 NodeSpec 字段 · `run` callable 语义不变）。
- **wrapper 职责**（每次调用独立构造 · KR-8 无共享可变态）：
  ① 父任务 ns → 装配子任务 ns（`assemble_task_ns`）；② 父已解析 saver → `__pregel_checkpointer`
  补丁（R-3 · 分支②透传）；③ stream 扇出适配器绑定（R-9）；④ 嵌套旗标置位（R-4）；
  ⑤ 调子图自有执行入口；⑥ 子图终值 → 节点结果（既有合并路径）。
- **发现面**（R-7⑤）：`get_subgraphs` 等价物 = 遍历节点记录**直接检查** `CompiledGraph`
  （上游深 BFS 不复制 · 结构 DIFF 登记）。

### 1.3 子任务补丁 config 键表（上游 `_algo.py:737-746` 对位 · freegraph 载体）

| 键 | 语义 | freegraph 载体 |
|---|---|---|
| `checkpoint_ns` | 子任务级全链 ns（装配式见 §2.1） | `RunConfig.configurable`（自由键 · 既有） |
| `__pregel_checkpointer` | 父图**已解析** saver（继承） | 既有键（`_stategraph.py:152` · B7F2） |
| `__pregel_resuming` | 延续旗标（R-5②） | 新增 configurable 内部键（双下划线先例同款） |
| （内部）stream 扇出适配器 | 子事件双落父队列（R-9） | contextvar（`_stream_context.py` 族扩展） |
| （内部）嵌套旗标 | 抑制门条件（R-4①） | contextvar（`_ns.py` 新） |
| `thread_id` / `recursion_limit` | **继承不补丁不扣减**（上游 merge_configs :711-714） | 既有 config 归一 |

### 1.4 跨层中断事件（R-4 · P-hitl 实证形状）

- 载荷：`Interrupt(value, id)`——id = **ns 派生**（`from_ns` 语义 · blake2b-128 · 与上游
  xxh3 的 DIFF 登记保持 · B1F1/COMPAT :171）；子任务 ns = 输入。
- 事件形状：中断轮 `subgraphs=True` 流 = **子层与根层各一条 `__interrupt__` 信封事件**
  （同一 Interrupt · 顺序：子层先）；根 `invoke` **不抛**（挂起态返回 · B10F1 口径保持）。
- 持久化：子层 `__interrupt__` pending writes 落**子层 ns**（子层挂起态可恢复的基础）。

### 1.5 resume 路由（R-5）

根 `Command(resume=v)` ⇒ `__resume__` put_writes（既有路径）⇒ 嵌套穿透：子层任务准备
扫描**自身 ns** pending writes 取全局 `(NULL_TASK_ID, RESUME)` 写（上游 `_algo.py:1291-1298`
对位）⇒ 子层 `interrupt()` 消费 scratchpad resume（从节点起点重跑）。
**不交付**：map by id（Q2 → B10F1 · `:3295-3310` 既有路径零改动）。

### 1.6 xray 拍平结构（R-7 · P-xray 实证）

- 节点：`Node(id="父名:子id[:孙id…]", name=末段, metadata=…)`——`Node.__post_init__` 仅
  `name is None` 归一（`contracts/graph.py:209-219`）⇒ 显式 name 可构造 · **零 schema 变更**。
- **替换三条件**（`_draw.py:257-275` 同构）：子图节点数 > 1 ∧ 占位存在 ∧ trim 首尾哨兵后
  首尾唯一；不满足 ⇒ 保留占位节点（`data` 语义位 = 编译产物引用）。
- 边：端点 id 同缀重写 · 占位边重指到 trim 后首尾。
- 深度语义：正 int 递减（`xray-1`）· `True`/负 int 不限 · `0`/`False` 不穿透（falsy）。

### 1.7 saver ns 维度（R-8）

- `CheckpointTuple` **三字段形状零改动**（ns 住 `snapshot.config.configurable`）。
- Sqlite：列已在（PK `(thread_id, checkpoint_ns, checkpoint_id)`）⇒ 查询开列 · **缺省
  `''` = 既有行为逐字**（存量零回归）；`_snapshot_from_row` 重建 config 含 ns。
- Memory：过滤键 `(thread_id, ns)`；`put` 合成 config 加 ns 键。
- serde：ns = 纯字符串（JSON 安全）；delta 计数器 = 2 元 list（`_json.py` 边界表同批扩展）。

### 1.8 DeltaChannel 写侧实体（R-10 · FR-029）

| 实体 | 形态 | 对位（上游） |
|---|---|---|
| 计数器账本 | `dict[通道名, (updates, supersteps)]`（metadata 持久化 · 2 元 list serde） | `counters_since_delta_snapshot`（`base/__init__.py:63-86` · 增量 `_loop.py:1111-1124` · 归零 `:1154-1155`） |
| 快照 blob | `_DeltaSnapshot(value)`（L1 载体已在 · `contracts/_delta.py:45-57`） | `_checkpoint.py:201`（version bump 同批） |
| 账本键 | `metadata["scheduler"]["delta_channels"]` = 通道名集合（additive · prune 读侧零改动） | b14f1 第二轮 Q1 裁定（freegraph 自有对位） |
| 触发常量 | `snapshot_frequency` 缺省 1000（property 已在）· `DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT` = **5000 源码内置**（零 env） | `delta.py:74` · `_config.py:33-35`（getenv 不照抄 · 自研区①） |

## 2. 装配判定式（逐字照抄位）

### 2.1 任务 ns 装配（上游 `_algo.py:615/624`）

```
checkpoint_ns(task)      = parent_ns + NS_SEP + node_name        （parent_ns == "" 时无前缀段）
task_checkpoint_ns(task) = checkpoint_ns(task) + NS_END + task_id
```

- 根 loop 的 `parent_ns` = `''`（非嵌套重置 · `_loop.py:341-345`）；
- 子 loop 的 config ns = 其父任务的 `task_checkpoint_ns`。

### 2.2 `recast_checkpoint_ns`（上游 `_internal/_config.py:38-50` 逐字）

```
NS_SEP.join(part.split(NS_END)[0] for part in ns.split(NS_SEP) if not part.isdigit())
```

（剔 task-id 段与数字段。）

### 2.3 stream ns 元组（上游 `_loop.py:367-371`）

```
ns_tuple = () if loop_ns == "" else tuple(loop_ns.split(NS_SEP))
```

### 2.4 父帧剥段（`parent_frame_ns` · 上游 `_retry.py:544-570` 语义）

剥尾数字段 → 剥当前帧段 → 剥尾数字（PARENT 命令逐帧上行时的 ns 重写）。

### 2.5 xray 深度（上游 `main.py:850-857`）

```
child_xray = xray if (isinstance(xray, bool) or xray <= 0) else xray - 1
穿透条件   = bool(xray)   # 0 / False ⇒ 不穿透（P-xray 订正）
```

## 3. 状态迁移（跨层中断生命周期 · P-hitl 实证）

```
运行 → 子层 interrupt() 无 resume ⇒ raise GraphInterrupt((Interrupt(ns 派生 id),))
     → 子层不抑制（嵌套旗标）⇒ 子层 ns 持久化 __interrupt__ 写 → 重抬
     → 根层捕获（既有路径）⇒ 根 __interrupt__ 事件 + 挂起态返回（invoke 不抛）
resume：根 Command(resume=v) ⇒ __resume__ put_writes ⇒ 子层重入（RESUMING 旗标 · 当延续）
     → 子层任务准备扫描自身 ns 取 resume 写 ⇒ interrupt() 返回 v（节点起点重跑）
     → 完成态：saver = 根 ns ''×N + 子 ns 'child:<tid>'×M（P-hitl 形状）
```

## 4. 校验规则（继承 + 新增）

- ns 为纯字符串（JSON 安全）· 段结构 = `name:task-id`（task-id 载体 = freegraph 既有
  task-id · 字节形态差异登记结构 DIFF · R-2）。
- `add_node` 编译产物分支的非法形态失败信号与上游实证对齐（D-01 判词）。
- delta 计数器增量规则：supersteps 恒 +1 · updates 仅写入轮 +1 · exiting 防双计 ·
  快照后归零（上游 `_loop.py:1111-1124/1154-1155` 逐字）。
- xray 替换三条件缺一 ⇒ 保留占位（MUST NOT 强行拍平）。

## 5. 冻结面清单（F-1…F-12 · WP-0 负向守卫逐项覆盖）

| # | 冻结面 | 本 feature 处置 |
|---|---|---|
| F-1 | `runtime.__all__ == 32` | **零变更**（`_ns.py` 私有模块不导出） |
| F-2 | 门面 `__all__ == 11` | **零变更** |
| F-3 | `contracts.__all__ == 49` | **49 → 50**（+`ParentCommand` · 追认 + baseline 同批 · 唯一计数变更） |
| F-4 | `CheckpointTuple` 恰 3 公开字段（B14F1） | **零变更**（ns 住 snapshot.config） |
| F-5 | `Graph`/`Node`/`Edge` schema（B2F1/B22F1） | **零 schema 变更**（xray 用显式 `Node(id, name)` 构造） |
| F-6 | B8F2 `(ns, 四键信封)` 元组形状 + root `ns=()` | **形状零破**（ns 常量 ⇒ 真实值 · v2 信封 `ns` 键同批） |
| F-7 | `_resolve_run_checkpointer` 四分支判词（B7F2 已签） | **一字不改**（继承走分支② · 根图 `True` ⇒ RuntimeError 回归断言同批钉死） |
| F-8 | 根图语境 V-14 / V-20 判词（B9F1 已签） | **判词不改**（子图语境新增分支 · 根语境失败信号保持 · 过期文案「v2」修正属措辞批） |
| F-9 | `_suspend`/`_write_suspend` 根层挂起路径（B10F1） | **零改动**（仅加嵌套条件分支） |
| F-10 | Sqlite 表结构（B15F1 · PK 已含 ns 列） | **零 schema 变更**（仅查询开列 · 缺省 `''`） |
| F-11 | `metadata["scheduler"]` 账本不透明存取纪律（B14F1 裁定 9） | **additive 键**（`delta_channels` · 既有键零改动） |
| F-12 | `harness/demo/target.py`（G29）+ `graph_core.py` A/B 组判据 | **零改动**（子图用例 = 新增用例组） |

## 6. 与 spec 的追溯

| spec 条目 | 本模型落点 |
|---|---|
| FR-001…004（两形态/映射/复用） | §1.2 · §1.3（输入过滤/写回 = 实现轮探针 · R-1 开放点） |
| FR-005…010（ns 贯穿六件） | §1.1 · §1.7 · §2.1–2.3 · §1.8（EI） |
| FR-011…014（跨层中断/resume） | §1.4 · §1.5 · §3 |
| FR-015/016（xray） | §1.6 · §2.5 |
| FR-017/018（Send/PARENT 载体） | §1.3 · §2.4 · F-8 |
| FR-019…021（继承/E-56b） | §1.3 · F-7 |
| FR-029（delta 写侧） | §1.8 · §4 |