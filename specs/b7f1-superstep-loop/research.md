# B7F1 · Phase 0 研究记录（上游实测取证 + 决策登记）

**核实环境**：上游 `langgraph==1.2.11` · CPython **3.11.16**（临时 venv · **不进仓库依赖**）
—— 核实于 **2026-11-10**。
⚠️ **换上游版本后 MUST 重新核实全部行号**（宪法原则 VIII）。
⚠️ **取证环境隔离**：临时 venv 建在 `/tmp/opencode/lgvenv` ⇒ **仓库的 `pyproject.toml`
与 `Requires-Dist` 零改动** ⇒ 门禁 **G3 / G21 / G22 / G23** 恒绿（沿用 B5F2 的同款口径）。

> **本文件是「证据」载体，不是「判据」载体** —— 判据的唯一权威是
> [contracts/superstep-contract.md](./contracts/superstep-contract.md)；
> 本文件与 [contracts/upstream-parity.md](./contracts/upstream-parity.md) **MUST NOT** 被测试解析
> （测试**直接断言行为** ⇒ 避免「判据与实现同源 ⇒ 自证」的循环论证）。

---

## §1 上游实测取证（D-01…D-12）

### 核实方法（一次性采集）

```bash
# 临时 venv（仓库外）
python3 -m venv /tmp/opencode/lgvenv
/tmp/opencode/lgvenv/bin/pip install "langgraph==1.2.11"

# 关键函数的定义位置
grep -n "^def \|^async def \|^class " /tmp/opencode/lgvenv/lib/python3.11/site-packages/langgraph/pregel/_algo.py
# 触发判定 / 写入合并 / 步末清空 / versions_seen
sed -n '232,347p' .../langgraph/pregel/_algo.py     # apply_writes
sed -n '1260,1278p' .../langgraph/pregel/_algo.py    # _triggers
sed -n '392,516p' .../langgraph/pregel/_algo.py     # prepare_next_tasks
sed -n '1356,1392p' .../langgraph/pregel/_algo.py   # prepare_input（PULL 入参）
sed -n '599,700p'   .../langgraph/pregel/_loop.py    # tick（super-step 循环）
```

---

### D-01 · 触发判定 = 「**有值** ∧ **版本比较**」；无已消费记录时只看「**有值**」

**上游**：`langgraph/pregel/_algo.py:1260-1278`（`_triggers`）

```python
def _triggers(
    channels: Mapping[str, BaseChannel],
    versions: ChannelVersions,
    seen: ChannelVersions | None,
    null_version: V,
    proc: PregelNode,
) -> bool:
    if seen is None:
        for chan in proc.triggers:
            if channels[chan].is_available():
                return True
    else:
        for chan in proc.triggers:
            if channels[chan].is_available() and versions.get(  # type: ignore[operator]
                chan, null_version
            ) > seen.get(chan, null_version):
                return True
    return False
```

**结论**：上游的触发判定 = `is_available() ∧ (version > seen)`；**当该节点没有已消费记录时**
（`seen is None`）**只看 `is_available()`** —— 即「**有值即触发**」。
⇒ **本 feature 的裁定 21（「有值」即算已写过一次 ⇒ 记版本 1）是上游的逐字同构实现** ✔
⚠️ **2026-11-11 分析轮订正**（裁定 28 · **发起者批准**）：freegraph **实现** `is_available()` 这一合取项
（`has_value(s)`），且其层级为**逐触发源**（**不是**逐节点 AND）⇒ 与上游 `_triggers` **逐字同构**
（parity **P-02** 由「机制差异」改为「**逐字同构**」）。「清空**不是**写入 ⇒ 版本不推进」是 freegraph
让 `has_value` 变假（路由型通道步末被清空）的**实现手段**，**不**是替代该合取项。

**落点**：FR-002 · 裁定 21 · parity P-01 / P-03。

---

### D-02 · 「已消费版本」按**节点名**分组，在**写入合并阶段**更新

**上游**：`langgraph/pregel/_algo.py:264-271`（`apply_writes` 内）

```python
    # update seen versions
    for task in tasks:
        checkpoint["versions_seen"].setdefault(task.name, {}).update(
            {
                chan: checkpoint["channel_versions"][chan]
                for chan in task.triggers
                if chan in checkpoint["channel_versions"]
            }
        )
```

**结论**：上游的 `versions_seen` 结构 = **`节点名 → {通道 key → 版本}`** —— 与本 spec 的
**Key Entities「已消费版本（`versions_seen`）」逐字同构** ✔（裁定 4 / FR-004）。
⚠️ **时点差异**：上游在 **apply（合并）阶段**更新；freegraph 在 **plan（任务准备）阶段**消费
（⇒ 计划阶段就「消费掉」版本）。**差异的可观察后果**：上游若某轮**失败**（`apply_writes` 未被调用）
⇒ `versions_seen` **未更新** ⇒ 同一节点**下一轮仍会被触发**；freegraph 的 plan 阶段消费**已经发生**
⇒ 下一轮**不会**再触发。
⇒ 本 feature 的选择理由（**2026-11-11 分析轮订正**）：**FR-032（原子性）只约束「通道的正式值」**
（FR-032 的原文：「本轮产生的全部待写入 MUST 不被合并 ⇒ 通道的正式值 MUST 保持本轮开始前的样子」），
**并不约束** `versions_seen` ⇒ 原句「若已消费版本不回滚 ⇒ 状态与调度记录会不一致 ⇒ 所以不回滚」
是**非推论**，已删除。真正的取舍是：① 选 **apply（合并）阶段**消费 ⇒ 该阶段可能因出错**根本不到达**
⇒ 已准备的任务的版本**永久未消费** ⇒ 下一轮会**重复触发**同一节点 ⇒ 与 **FR-004**「同一版本 MUST NOT
重复触发同一节点」**直接冲突**；② 选 **plan（任务准备）阶段**消费 + 出错**回滚**已消费版本 ⇒ 需要在
调度状态上实现**事务性回滚**，而异常已向上传播、**运行终止** ⇒ 调度记录**无人在意** ⇒ 复杂度显著
上升而**收益为零**。⇒ **决策**：`versions_seen` 的消费点选在 **plan 阶段**，且**出错时已消费版本不**回滚**
（见 data-model §4.2 的**原子性边界**）⇒ 落成 **DR-1**（已知边界 · 登记不改判据）。
⚠️ **2026-11-10 分析轮订正**：本段原文写「**且在出错时随本轮一并作废**」⇒ 与
data-model §4.2（**不**回滚）· plan 的 Complexity Tracking（**不**回滚）· 本表 **DR-1**
（**不**回滚）**三处相反** ⇒ **以「不回滚」为准**（异常已向上传播 ⇒ 运行终止 ⇒ 调度记录
无人在意）⇒ 措辞已订正，**判据不变**。
**落点**：FR-004 · 裁定 16 · parity P-04 · DR-1。

---

### D-03 · 通道版本是**全局单调计数器**，所有通道共享

**上游**：`langgraph/pregel/_algo.py:273-284` + `:322-331`

```python
    # Find the highest version of all channels
    if get_next_version is None:
        next_version = None
    else:
        next_version = get_next_version(
            (max(checkpoint["channel_versions"].values())
             if checkpoint["channel_versions"] else None), None)
    ...
    for chan, vals in pending_writes_by_channel.items():
        if chan in channels:
            if channels[chan].update(vals) and next_version is not None:
                checkpoint["channel_versions"][chan] = next_version
```

**结论**：上游的「版本」= 一个**全局单调计数器** `next_version`（所有通道共享同一计数器），
**每写成功一次**（`update()` 返回真）就把它记到该通道上。
⇒ 本 feature 的**每通道独立版本**是**机制差异**（比较**只在同一通道内**进行 ⇒ 可观察等价）✔
⇒ 但**版本推进的时机**与上游**逐字一致**：`update()` 返回**真**才推进（FR-002）✔
**落点**：FR-002 · parity P-02。

---

### D-04 · 上游的**同轮执行顺序**是「**按节点名排序**」，不是声明顺序

**上游**：`langgraph/pregel/_algo.py:476-484`（`prepare_next_tasks` 内）

```python
    if updated_channels and trigger_to_nodes:
        triggered_nodes: set[str] = set()
        for channel in updated_channels:
            if node_ids := trigger_to_nodes.get(channel):
                triggered_nodes.update(node_ids)
        # Sort the nodes to ensure deterministic order
        candidate_nodes: Iterable[str] = sorted(triggered_nodes)
```

**结论**：上游为**确定性**（注释逐字「Sort the nodes to ensure deterministic order」），
但排序键是**节点名**；`apply_writes` 再按**任务路径**排一次（`_algo.py:258-259`
`tasks = sorted(tasks, key=lambda t: task_path_str(t.path[:3]))`，PULL 任务的路径是 `(PULL, 名字)`）
⇒ **上游的合并顺序 = 按节点名字典序**。
⚠️ **本 feature 的裁定 9 = 声明顺序**（发起者于 2026-11-10 澄清轮**主动选定**）⇒
**与上游存在可观察差异**：当两个节点在同轮写**同一个归约通道**、且归约器**不满足交换律**
（如 `operator.sub`）时，两侧的**合并顺序不同 ⇒ 结果不同**。
⇒ **登记为可观察差异**（parity **P-05**）⇒ **不改判据**（发起者已拍板）⇒ 落 **DR-2**（未来对齐点）。
**落点**：FR-013 · 裁定 9 · SC-013 · parity P-05 · DR-2。

---

### D-05 · 步末清空：**只清「本步未更新」的通道** ⇒ **本步写过的路由通道本轮不清**

**上游**：`langgraph/pregel/_algo.py:333-341`（`apply_writes` 内）

```python
    # Channels that weren't updated in this step are notified of a new step
    if bump_step:
        for chan in channels:
            if channels[chan].is_available() and chan not in updated_channels:
                if channels[chan].update(EMPTY_SEQ) and next_version is not None:
                    checkpoint["channel_versions"][chan] = next_version
                    if channels[chan].is_available():
                        updated_channels.add(chan)
```

配合 `channels/last_value.py:56-58` / `channels/binop.py:123-125`（两者对 `update([])` **no-op**）
与 `channels/ephemeral_value.py:56-61`（`update([])` ⇒ 清为 `MISSING`）。

**结论**：上游的有效规则 = 「步末对**本步未更新**的通道调 `update(EMPTY_SEQ)`」
⇒ 覆盖型 / 归约型 **no-op**（**值保留**）· 路由型 ⇒ **清空**
⇒ **本步被写入过的路由型通道，其值存活到下一轮**。
⚠️ **本 feature 的原 FR-014（步末对**全部**路由型通道调 `clear()`）与之不符** ⇒
**已回写 spec**：FR-014 收紧为「**只清『本轮未被写入的』路由型通道**」· SC-012 同步 ·
裁定 10 由 B **收紧为 C**（**只更正事实，未改任何判据**）。
**理由**：B8F1 的条件边路由要在**下一轮**读到「本节点本次写入」⇒ 路由通道的值**必须**存活到下一轮。
**落点**：FR-014 · SC-012 · 裁定 10 · 承接 H-2 · parity P-06 · spec 更正 **C-1**。

---

### D-06 · 未知通道的写入：上游 **warning + 静默忽略**；freegraph **显式失败**

**上游**：`langgraph/pregel/_algo.py:310-314`

```python
            else:
                logger.warning(
                    f"Task {task.name} with path {task.path} wrote to unknown channel {chan}, ignoring it."
                )
```

**结论**：上游**静默丢弃**未知 key（只 `logger.warning`）⇒ **与 C6「未知 key 报错」分叉**。
⇒ freegraph 抛 `InvalidUpdateError`（**L1 契约层已冻结**）是**与 C6 一致**、**与上游分叉**的选择
⇒ 沿用 **B5F2 的既有登记**（research **DR-2** · `specs/b5f2-sparse-state-read/contracts/`）。
**落点**：FR-007 · 裁定 7 · parity P-07。

---

### D-07 · 写入合并走**批量** `update(values)`；**未知 key 不进待写入**

**上游**：`langgraph/pregel/_algo.py:298-320`

```python
    # Group writes by channel
    pending_writes_by_channel: dict[str, list[Any]] = defaultdict(list)
    for task in tasks:
        for chan, val in task.writes:
            if chan in (NO_WRITES, PUSH, RESUME, INTERRUPT, RETURN, ERROR, ERROR_SOURCE_NODE):
                pass
            elif chan in channels:
                pending_writes_by_channel[chan].append(val)
            else:
                logger.warning(...)
    # Apply writes to channels
    updated_channels: set[str] = set()
    for chan, vals in pending_writes_by_channel.items():
        if chan in channels:
            if channels[chan].update(vals) and next_version is not None:
                ...
```

**结论**：上游**先按通道分组**、再**一次** `update(vals)` ⇒ **批量归约** ✔
⇒ **本 feature 的裁定 5（批量路径）与上游逐字同构** ✔
⚠️ 上游的 `NO_WRITES` / `PUSH` / `RESUME` / `INTERRUPT` / `RETURN` / `ERROR` 是**控制流保留通道名**
⇒ 属 **B9F1 / B10F1 / B12F1** 的落点 ⇒ 本 feature **零实现**（登记 parity P-08）。

**落点**：FR-005 · 裁定 5 · parity P-08。

---

### D-08 · 节点入参 = **该节点订阅的通道 ∩ 当前有值的通道**

**上游**：`langgraph/pregel/_algo.py:1356-1370`（`prepare_input`）

```python
    if isinstance(proc.channels, list):
        val: dict[str, Any] = {}
        for chan in proc.channels:
            if chan in channels:
                if channels[chan].is_available():
                    val[chan] = channels[chan].get()
            else:
                val[chan] = managed[chan].get(scratchpad)
```

**结论**：上游的节点入参 = **`proc.channels`（该节点的输入 schema）里 `is_available()` 的那些** ——
**既不是整张状态表，也不含无值通道** ⇒ 与 **C4** 逐字同构 ✔
⇒ **本 feature 的裁定 2 / FR-008 是上游的逐字同构实现** ✔
⇒ 且「**订阅**」在 freegraph 里**同时**是触发源与入参来源（裁定 2 的 ⚠️ 段）⇒ 与上游
（`proc.triggers` 与 `proc.channels` 同源）一致 ✔

**落点**：FR-008 · 裁定 2 · SC-009 · parity P-09。

---

### D-09 · 静态边编译成 **Branch** ⇒ 目标节点在**下一 tick** 执行

**上游**：`langgraph/graph/state.py:928`（`add_edge`）· `:1399`（`compiled.attach_branch(start, name, branch)`）
· `langgraph/pregel/_algo.py:800+`（`prepare_push_task_functional`）

**结论**：`add_edge(a, b)` 在编译期被挂成 `a` 的 **Branch** ⇒ `a` 执行完后产生一个 **PUSH 任务** ⇒
`b` 在**下一 tick**（= 下一 super-step）执行 ⇒
⇒ 本 feature 的「**边触发源**（源节点的执行版本）+1 ⇒ 目标节点下一轮被触发」**语义等价** ✔
（**机制差异**：上游用 Branch/PUSH 任务，freegraph 用版本号比较）。
**落点**：FR-003 · 裁定 3 · parity P-10。

---

### D-10 · 收敛判定：**空任务集 ⇒ 立即终止**

**上游**：`langgraph/pregel/_loop.py:657-660`（`tick`）

```python
        # if no more tasks, we're done
        if not self.tasks:
            self.status = "done"
            return False
```

**结论**：上游的终止判定**逐字**就是「本轮任务集为空 ⇒ done」✔ ⇒ **FR-010 与上游逐字同构** ✔
**落点**：FR-010 · SC-006 · parity P-11。

---

### D-11 · `recursion_limit` 缺省 = **25**

**上游**：`langchain_core/runnables/config.py:171`（`DEFAULT_RECURSION_LIMIT = 25`）·
`:268`（`recursion_limit=DEFAULT_RECURSION_LIMIT`）·
`langgraph/pregel/_loop.py:1701`（`self.stop = self.step + self.config["recursion_limit"] + 1`）

**结论**：上游缺省 **25** ✔ ⇒ **本 feature 的裁定 24（缺省 25）与上游逐字一致** ✔
⚠️ 上游的 `recursion_limit` 是**对外载体**（`RunnableConfig`）⇒ **freegraph 的载体归 B13F1**
（本 feature 只提供内核侧上限 + `GraphRecursionError`，FR-011）。

**落点**：FR-011 · 裁定 24 · SC-006 · parity P-12。

---

### D-12 · 上游另有两个**通道钩子**（`consume` / `finish`）与「最后一轮 `finish()`」

**上游**：`langgraph/channels/base.py:101`（`consume()` · 默认 no-op）· `:112`（`finish()` · 默认 no-op）
· `langgraph/channels/last_value.py:130-136`（`LastValue.consume()` · 仅当 `finished` 才清值）
· `:138-145`（`LastValue.finish()` · 置 `finished=True`）
· `langgraph/pregel/_algo.py:343-346`（最后一轮对**所有**通道调 `finish()`）

**结论**：上游把「**读过的通道消费掉**」与「**运行结束**」表达为**两个独立钩子**；
**B5F1 冻结的 `Channel` 抽象只有四个操作**（`update` / `get` / `is_available` / `clear`）
⇒ **MUST NOT** 给通道加钩子（冻结面）⇒
⇒ freegraph 的等价落点 = **步末对「本轮未被写入的路由型通道」调 `clear()`**（D-05）
⇒ 「运行结束时的 `finish()`」**本 feature 不实现**（语义属 **B7F3 / checkpoint**）⇒ 登记 parity **P-13**。

**落点**：FR-014 · FR-028 · parity P-13 · Out of Scope。

---

## §2 遗留登记（DR-1…DR-3 · **只登记 · 不改判据**）

| # | 遗留 | 性质 | 触发重新评估的条件 | 归属 |
|---|---|---|---|---|
| **DR-1** | `versions_seen` 的**消费时点**与上游不同（plan vs apply）；且**出错时**已消费版本**不回滚** | **机制差异**（可观察边界） | 若将来出现「失败后重试同一调度状态」的用法 ⇒ 需补回滚 | 本 feature（数据模型 §4 已写明**原子性边界**） |
| **DR-2** | 同轮执行顺序 = **声明顺序**（上游 = 节点名字典序）⇒ 非交换归约器的**合并顺序**两侧不同 | **可观察差异**（发起者已拍板） | 若与非交换归约器相关的用例出现 ⇒ 复核 | 本 feature（parity **P-05**）· 发起者裁定 9 |
| **DR-3** | 「最后一轮对所有通道调 `finish()`」与「读过的通道 `consume()`」两个上游钩子**未实现** | **机制差异**（语义归 checkpoint / 收官） | B7F3 交付 `invoke()` 的完整状态语义时 | **B7F3 / B14F1** |

---

## §3 spec 事实性更正（C-1 … · **只更正事实 · 未改任何判据**）

| # | spec 原文 | 实测结论 | 处置 |
|---|---|---|---|
| **C-1** | FR-014：「super-step 结束时，MUST **只**对**路由型**通道调用 `clear()`」 | 上游只清「**本步未更新**」的通道（`_algo.py:333-341`）⇒ **本步写过的路由通道本轮不清** | **已回写 spec**：FR-014 收紧 + SC-012 同步 + 裁定 10 由 B → **C**（**只补事实**，判据只收紧不放宽） |
| **C-2** | FR-002：「每个通道 MUST 维护**写入版本**」 | 通道对象**没有**版本位（B5F1 冻结的**四个只读属性**）⇒ 版本只能由**调度器**维护（裁定 21 已在澄清轮闭合） | **一致**（澄清轮已闭合，无需再改） |

> ⚠️ **本轮实测**除 C-1 外，**未发现其它与 spec 判据相抵触的事实** ⇒
> **SC-001…SC-025 全部仍成立**（C-1 属**收紧**，SC-012 的判据只变得更可判定）。

---

## §4 遗留的取证动作（**plan 阶段**已完成 · 转交 tasks 阶段取证）

| 动作 | 状态 | 落点 |
|---|---|---|
| 上游 `_triggers` / `prepare_next_tasks` / `apply_writes` 的**行号核实** | ✅ **已完成**（D-01…D-12 · `langgraph 1.2.11` · 2026-11-10） | contracts/upstream-parity.md |
| 上游的**可观察差异**是否需在**差分夹具**中比对 | ⚠️ **归 B8F1**（差分夹具的扩展属 B8F1 · Out of Scope） | 下游承接 **D-1** 的姊妹项 · 登记于 parity P-05 |
| `recursion_limit` 的**对外载体** | ⚠️ **归 B13F1**（FR-011 的 ⚠️ 段已声明） | 交接 |

---

> ⚠️ **2026-11-13 · B7F4 回溯修订**（**只加注记 · 不改历史**）：
> **R-1…R-10** 已落（**拆分而不删**）⇒ 本 feature 的**既有决策**（**DR-1…DR-12** 与 §4 的取证表）
> **原文逐字保留** ⇒ ⇒ 追加的落点：
> ① **R-1…R-6** ⇒ `contracts/superstep-contract.md`（**§1** / **§2.1** / **§3.1** / **§3.2** / **§4** / **§5.1** / **§7 I-12**）⇒
> ② **R-7** ⇒ `spec.md`（**FR-002** / **FR-013** / **Edge Cases**）⇒
> ③ **R-8** ⇒ `data-model.md`（**§3.2** / **§4.2** / **§6**）⇒
> ④ **R-9** ⇒ `tests/runtime/` 的 **10 个**冻结断言文件**逐字未变** ⇒
> ⑤ **R-10** ⇒ 本注记 + `tasks.md` 的同款注记 ⇒
> ⇒ ⇒ **多源口径**的**唯一权威** =
> `specs/b7f4-multisource-join/contracts/superstep-multisource-contract.md` ⇒
> ⇒ ⇒ **既有决策一条不改**（**只加注记**）⇒ ⇒ **发起者追认**（**PR-1…PR-8** · **一次**）落在
> `harness/verification/B7F4/manual-verification.md`。

---

## §5 `finish()` 收官阶段增量取证（D-13…D-19 · 2026-12-06 · 增量澄清轮 Q26–Q31 的实证支撑）

> **核实环境**：上游 `langgraph` **1.2.11**（仓库 `.venv` 实装 · `importlib.metadata` 实测 == `1.2.11`）
> —— 核实于 **2026-12-06**（`/speckit.clarify` 增量轮 + 本 plan 轮）。
> ⚠️ 本节**只更正 / 补充锚点与决策**，**不改** §1–§4 的任何历史取证（拆分而不删）。
> ⚠️ 判据 = spec 的 **FR-036…FR-040 / SC-027 / SC-028 / 裁定 38–43**；本节 = 证据。

### D-13 · 收官块是上游**唯一**调用点 · `bump_step` 是 `apply_writes` 的**内部计算**（非入参）

**上游**（`langgraph 1.2.11` · 2026-12-06 实测 · `grep -rn "finish()" pregel/` 仅命中一处）：

```python
# langgraph/pregel/_algo.py:259（apply_writes 内 · 函数签名无 bump_step 参数）
bump_step = any(t.triggers for t in tasks)

# langgraph/pregel/_algo.py:335-343（收官块 · 注释逐字）
# If this is (tentatively) the last superstep, notify all channels of finish
if bump_step and updated_channels.isdisjoint(trigger_to_nodes):
    for chan in channels:
        if channels[chan].finish() and next_version is not None:
            checkpoint["channel_versions"][chan] = next_version
            # unavailable channels can't trigger tasks, so don't add them
            if channels[chan].is_available():
                updated_channels.add(chan)
```

**结论**：① `bump_step` 为真 = 本批写入含**至少一个带触发源的真实任务**（null-task 输入写入 /
pending-writes 重放的触发源为空 ⇒ 为假 · 调用点证据：`pregel/main.py` 对
`PregelTaskWrites((), INPUT, null_writes, [])` 的调用）⇒ freegraph 对应物 =「**本轮是执行轮**
（任务集非空）」；② 收官 = **全部通道** `finish()`（`:337`）· 返回真 ⇒ 版本推进（`:339`）·
`is_available()` 真 ⇒ 入 updated 集（`:341-342`）。
**落点**：FR-036 / FR-037 · 裁定 39 / 40 · parity P-14 / P-15。

### D-14 · 递归上限与收官的交互：上游**触限步到不了 `apply_writes`** ⇒ 不收官

**上游**：`langgraph/pregel/_loop.py:607-609`（`tick()` **开头**）：

```python
if self.step > self.stop:
    self.status = "out_of_steps"
    return False
```

**freegraph 现状**（`src/freegraph/runtime/superstep.py` · 2026-12-06 实读）：
`run_super_steps` 循环在**执行轮之前**判 `state.step >= max_steps` ⇒ 抛 `GraphRecursionError`
（`:1905-1907`）；`run_super_step` 单轮入口同款前置判定（`:1783-1784`）⇒ **触限的轮根本不执行
⇒ 到不了合并 ⇒ 天然不收官** ⇒ **顺序口径（上限判定先于收官）已天然满足 · 零新增代码**。
**落点**：FR-036 ⚠️ · SC-027 ④ · parity P-16。

### D-15 · 静默检测谓词的 freegraph 侧对应物 =「dry-run：**下一轮触发判定结果为空**」（唯一非退化读法）

**问题**：上游字面条件 `updated_channels.isdisjoint(trigger_to_nodes)` 在 freegraph **纯边触发
模型**（P1-0-2 · 2026-11-12 · 通道触发源空间已删除 · `superstep.py:145-151` 注释实测）下
**无对应对象**（触发源恒为边 ⇒ 「触发源通道集」不存在）⇒ 机械照抄 ⇒ 合取项恒真 ⇒ 每轮都收官
（明显错误）。

**决策**：语义等价谓词 = **「本轮合并与步末清空完成后，用既有触发判定原语 dry-run 下一轮的
触发判定，结果为空」** ⇒ 不再产生新任务 ⇒ 收官。

**理由**：① **唯一非退化读法**（上游该条件的语义 = 「本轮更新不再产生新任务」——在 freegraph
里任务只由边触发源版本产生 ⇒ 该语义的可判定形式就是 dry-run 下一轮触发集）；
② **复用同一处触发判定实现**（`_determine_triggers` · `superstep.py:799` —— 内部走
`_trigger_groups` / `_is_triggered` · B7F4 的组口径自动继承）⇒ MUST NOT 另写第二套谓词
（FR-036 ⚠️）；③ **dry-run MUST NOT 消费版本** —— `_consume_versions`（`:820`）是独立函数
⇒ dry-run 只调 `_determine_triggers`、**不调** `_consume_versions` ⇒ 真到下一轮时消费照常发生
（判定与消费分离是既有结构 ⇒ 零改动）；④ **时序同构**：收官在**最后一个执行轮的步末**调用
（上游 `apply_writes` 内 · D-13）⇒ MUST NOT 推迟到空轮（那正是被否决的候选 B 的分叉点）。

**备选（已否决）**：A 字面 `isdisjoint`（退化恒真）；B「本轮无可触发任务即收官」（时序分叉：
收官推迟到空轮 · 上游在最后一个**执行轮**收官）；C 给通道加触发语义（破 P1-0-2 与 B28F1 边界）。

**「tentatively」的保留**：若收官使新通道可用并产生新任务 ⇒ 再跑一轮 —— 在**当前**纯边模型下
该分支为空转（通道可用性不触发节点 · 裁定 43）⇒ B28F1 交付通道可用性触发时，dry-run 谓词
MUST 随之扩展（**登记给 B28F1** · 本增量零越界）。
**落点**：FR-036 · 裁定 39 / 43 · 契约 §5.5。

### D-16 · 收官在循环中的落点 = **阶段 ⑤ 的尾部**（步末清空之后 · ⑥ 收尾之前）· 三个入口一致

**上游**：步末 `update(EMPTY_SEQ)`（`:326-333`）与收官 `finish()`（`:336-343`）**同在
`apply_writes` 内**、顺序固定 ⇒ freegraph 的同构落点 = 写入合并阶段（契约 §4 阶段 ⑤ ·
步末清空已归 §5.2 / 阶段 ⑤ 尾部 · 裁定 33）之后追加**收官子阶段 §5.5** ⇒ **阶段编号零重排**
（阶段模型唯一权威 = B12F1 契约 §3 ⇒ MUST NOT 动编号）。

**三个入口**（2026-12-06 实读）：`run_super_step`（单轮）/ `run_super_steps`（多轮 · `:1855+`）/
`run_graph`（图级 · `_run_graph_loop` `:2169+`）⇒ 收官条件评估与调用 MUST 走**同一个**内部
helper（实现形态归 tasks）⇒ 三入口语义一致（与裁定 33 对步末清空的同构处理一致）。
**出错轮不收官**：出错 ⇒ ⑤ 不执行（一个都不合并 · FR-032）⇒ 收官评估自然不发生。
**落点**：FR-036 / FR-038 · 契约 §4 注记 + §5.5。

### D-17 · 收官的版本推进与异常处置：调度器侧记旧值 ⇒ 异常时**版本回滚**（通道冻结面零改动）

**决策**：收官对每个通道 `finish()` 返回真 ⇒ 推进该通道写入版本（**FR-002 同一机制** ·
`SchedulerState.channel_versions` +1 · MUST NOT 引入第二套版本口径）；推进**前**在
**调度器本地**记录 `(通道, 旧版本)` ⇒ 收官环节任一异常 ⇒ **回滚这些版本**并原样传播异常
（FR-015 同款）⇒ 满足 FR-037 ⚠️「收官出错 MUST NOT 留幽灵触发」。

**理由**：① 通道内部状态（如 `finished` 位）**不可回滚**（B5F1 冻结面零改动 · 无 restore API）
⇒ 只回滚**调度器侧**的版本记录 ⇒ 版本与「调度器可见的值状态」同进同退；
② 上游**无此回滚**（异常直接从 `apply_writes` 传播 · 版本可能已推进）⇒ freegraph 在**错误
路径**上比上游更严 —— 与既有「完全原子」的**已登记机制差异**（plan Complexity Tracking /
裁定 22 ⚠️）**同族** ⇒ 登记为 **DR-4**（机制边界 · 只登记不改判据）；
③ 现网两个 AfterFinish 通道的 `finish()` 是纯条件置位（`last_value.py:138-144` /
`named_barrier_value.py:162-167` · 实测不抛）⇒ 回滚分支是**防御性**的（第三方自定义通道可抛）。
**落点**：FR-037 ⚠️ · SC-027 ⑥ · 契约 §5.5 · DR-4。

### D-18 · 差分对跑的夹具与场景（复用 B5F2 图级夹具 · 判词三态 · CI 钉 1.2.11）

**现状**（2026-12-06 实读 `tests/differential/`）：图级差分夹具已存在
（`runner.py` / `spec_builder.py` / `parity_probe.py` / `conftest.py` · B5F2 起 · 判词三态机制
SAME / DIFF / INCONCLUSIVE 已在 `test_differential.py` 与 `test_b5f1_channels_parity.py` 落地）。

**决策**：收官差分 = **载体通道场景**（`LastValueAfterFinish` / `NamedBarrierValueAfterFinish`
置于 `GraphSpec.channels` · 节点向其写入）两侧执行至收敛 ⇒ 断言**两侧共同可观察面**：
通道终态 / 通道版本 / 收敛轮次逐项相等（⇒ 覆盖「收官恰在最后一步发生一次」——上游若每轮误
收官则版本必然多跳）。CI 钉 `langgraph==1.2.11` + 本地缺席即 **skip（≠ fail）**。
⚠️ **端到端 defer 场景**（defer 节点静默后真正执行一次）MUST NOT 在本增量对跑 ——
freegraph 手写规格无 defer 接线（物理不可构造 · 裁定 43）⇒ **登记给 B28F1**。
**落点**：FR-039 · SC-028 · 裁定 41 / 43。

### D-19 · 既有冻结断言扫描清单 v0（承接义务 ① · 实读盘点 · tasks 轮实测定稿）

本增量**零公开面变更**（裁定 42）⇒ 导出面 / manifest 断言**预期零变红**；但收官新增代码会
触碰以下**既有断言面**（B5F1 增量教训：15 处 / 11 文件）：

| # | 断言面 | 落点（实读） | 预期影响 |
|---|---|---|---|
| 1 | 导出面精确集合 / 计数 | `tests/runtime/_runtime_export_manifest.py`（`SUPERSTEP_EXPORT_SYMBOLS`）· `tests/runtime/test_read_contract.py`（计数 · 现行口径：门面 **10** / 契约层 **27** / runtime **32**） | **零变更**（裁定 42 · 复核即可） |
| 2 | 契约守卫（解析契约不变量） | `tests/runtime/test_superstep_contract.py`（I-1…I-16） | **新增** I-17…I-20 的守卫条目（只增） |
| 3 | 纯净性门禁 | `tests/runtime/test_superstep_purity.py`（`run_in_subprocess` + `sys.modules`） | 收官路径**自动**被 `src/freegraph/**` 扫描覆盖 ⇒ 复核 + 补收官专项断言（FR-040 ② · 与 B5F1 FR-107 同口径） |
| 4 | 覆盖率基线 | quickstart §10（`superstep.py` 全文 100%） | 新增代码 MUST 100% 覆盖（FR-027 既有判据） |
| 5 | 一键验收脚本 | `harness/verification/B7F1/acceptance.py`（V1–V12） | **同批同步**（承接义务 ②）：新增 V13 / V14 闸口（quickstart 增量节） |
| 6 | COMPAT 机读段 | `COMPAT.md`（33 行 · B7F1 行 :36 · 功能域 B 行 :247） | 实现轮同批：只销 `finish()` · `checkpoint_ns` **不**越界销账 |

> ⚠️ 本表 = **v0 盘点**（plan 轮实读）⇒ tasks 轮 MUST 以**实跑变红清单**定稿（教训：盘点会漏）。

### §5 附 · 遗留登记的增量处置（DR-3 部分兑现 · 新增 DR-4）

| # | 处置 |
|---|---|
| **DR-3**（`consume()` / `finish()` 两钩子未实现） | **拆分而不删**：`finish()` 的**全局接线**由本增量兑现（D-13…D-17）⇒ DR-3 的 finish 半句**退役**；`consume()` 仍**未实现** ⇒ 归 **B7F3 / B14F1**（不变） |
| **DR-4**（新增 · 机制边界） | 收官异常时**只回滚调度器侧版本**、通道内部状态（如 `finished` 位）**不回滚**（冻结面零改动 · 上游同样不回滚）⇒ 触发重评条件 = 出现「收官中途失败后重跑同一调度状态」的用法 |
| **P-13 / parity 锚点** | P-13 的「收官钩子不实现」半句由增量附注**退役**（见 `contracts/upstream-parity.md` §1.5）；旧行号锚点（`:333-341` / `:343-346` / `base.py:101` / `:112`）保留为历史记录 ⇒ 权威锚点 = spec 增量节「行号级映射表」+ 本节 D-13（`:325-333` / `:335-343` / `base.py:112-121`） |
