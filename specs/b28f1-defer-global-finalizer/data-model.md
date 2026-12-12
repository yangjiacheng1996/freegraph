# Data Model: B28F1 · `defer` 全局 finalizer

**Phase 1 产物** · 接线方式 = 版本门（research R-1 · 发起者 2026-12-12 拍板）⇒
**零新增持久化实体 · 零新增通道 · 零 checkpoint 载荷变更**。本文件登记：新增/变更的
内存实体、门控判定的形式化定义、状态迁移、以及冻结面清单。

---

## §1 实体变更清单

### 1.1 `NodeSpec`（L2 · `runtime/superstep.py` · **加性扩展**）

| 字段 | 类型 | 缺省 | 语义 |
|---|---|---|---|
| `defer` | `bool` | `False` | 该节点为 defer 节点：不经普通边常规触发；仅在「全图静默 ∧ 门控到期」时执行（FR-001） |

* **扩展方式** = 带缺省的第三字段（关键字可用 · 位置参数 `(subscribes, run)` 逐字不变）
  ⇒ **构造签名对既有调用方零变化**（B9F1 `SchedulerState.dynamic_edges` / B12F1 同款
  先例 · 契约 §1「构造签名逐字冻结」的兼容扩展读法）；
* 不可变（frozen dataclass）⇒ 构造后不可改写（与既有字段同纪律）；
* 无新校验规则（defer 节点无入边 ⇒ 永不执行 · **不报错** · E1 语义 ⇒ 不是失败路径）。

### 1.2 `_NodeRecord`（L3 · `_stategraph.py` · **零改动**）

`defer: bool` 字段已存在（:137 · `add_node` 关键字登记）⇒ 本 feature 只做
**搬运**：`_build_spec()` 构造 `NodeSpec` 时传 `defer=record.defer`。

### 1.3 版本账本（`SchedulerState` · **零改动 · 语义复用**）

门控到期判定的**唯一数据源**（既有字段 · 既有 checkpoint 编码）：

* `versions_seen[node][("e", source)]` —— 节点上次消费某触发源的版本；
* `node_versions[source]` —— 源节点执行成功版本（每成功一次 +1）；
* `to_checkpoint` / `from_checkpoint` —— 已含上述账本（B7F1/B12F1 既有 ·
  SqliteSaver JSON 往返 B15F1 既有）⇒ **defer 门控状态自动获得双后端持久化**
  （SC-005 调度账本层 · research R-4 ②）。

### 1.4 明确**不新增**的实体（负向清单）

| 不新增项 | 理由 |
|---|---|
| gate/branch/join 内部通道 | R-1 选项 A（版本账本 = 同语义既有载体 · 原则 XII ③） |
| `SchedulerState` 新字段 | 门控到期 = 纯判定（账本 + 边表可推出）⇒ 无状态可存 |
| checkpoint 载荷新键 | 同上（`versions_seen` 既有编码承载） |
| `runtime.__all__` 新符号 | 无新公开符号（SC-008） |
| 新错误类型 / 新告警 | defer 路径无新失败信号（E1：无触发源 ⇒ 不执行不报错） |

---

## §2 门控判定的形式化定义（契约级 · 供实现与测试共用）

记号：`D` = `{n ∈ nodes : NodeSpec[n].defer}`（defer 节点集 · 节点表序）；
`Groups(n)` = `_trigger_groups(spec, state, n)`（B7F4 组口径 · 含动态边 · 含
suppresses_static 抑制）；`Satisfied(n)` = `_satisfied_groups(state, n, Groups(n))`
（判定式逐字沿用 B7F1 §3.2：∃ 组 g : ∀ s ∈ g : version(s) > seen(n)[s]）。

```text
Quiet(state)      ≡ ¬_determine_triggers(spec, state) ∧ ¬state.fanout
                   （与 _finish_phase 静默检测同一判据 · B7F1 §5.5 · 零第二套谓词）

GateDue(n, state) ≡ n ∈ D ∧ Satisfied(n) ≠ []

门控轮触发集     ≡ [n for n in D if GateDue(n, state)]   （节点名序 · 升序）

主循环接线（_run_graph_loop / run_super_steps）：
    triggered = _determine_triggers(...)          # defer 节点已被排除（§3.1）
    if ¬triggered ∧ ¬fanout:
        gated = 门控轮触发集
        if ¬gated: break                          # 既有收敛出口（逐字不变）
        triggered = gated                         # ⇒ 门控轮（走既有 _run_round）
    ...（步数上限 / interrupt_before / 执行 / checkpoint 全部走既有路径）
```

**不变式**（详表见 `contracts/defer-gate-contract.md`）：

* 门控轮 = **标准任务轮**（无 fanout 载荷 · TaskId 分配 / 入参稀疏读 / 版本消费 /
  写回合并 / 步末清空 / 收官评估全部复用既有阶段 ②–⑥）；
* 门控轮计入 `SchedulerState.step`（= 执行轮 · recursion_limit 消耗配额 · E5/R-3）；
* 门控执行后 `_consume_versions` 消费已满足组 ⇒ 同版本不重复触发（B7F1 I-3 同款）。

---

## §3 行为迁移（defer 节点的生命周期）

```text
登记期   add_node(..., defer=True) → _NodeRecord.defer=True → NodeSpec.defer=True
         （去告警后零告警 · metadata["defer"] 保持 · FR-006/007）

常规轮   defer 节点 ∈ 常规触发判定被排除 ⇒ 普通边写入不触发它（FR-001 前半）
         Send(d) ⇒ fanout 直触发（立即 · 独立计数 · E4/P2）
         goto→d  ⇒ 动态边登记 ⇒ 仍被门控推迟（P3）

静默门   Quiet ∧ GateDue ⇒ 门控轮执行 d（恰好一次 · FR-002 静默门口径）
         输入 = 既有稀疏读（subscribes ∩ 有值 · 与常规节点同款 · 上游同款：
         defer 节点读状态通道 · branch 通道值仅信号）
         Quiet ∧ ¬GateDue ⇒ 收敛出口（既有 break · 零改动）

无源情形 源从未执行 ⇒ Satisfied 恒空 ⇒ 永不执行不报错（E1/D-09）

持久化   snapshot.next 含门控到期节点（_pending_next · R-6）
         resume/回放 ⇒ first_round 直接执行 d（E6/E11）
         门控消费记录 ∈ versions_seen ⇒ 双后端往返（R-4 ②）
```

---

## §4 冻结面清单（MUST NOT 改写 · FR-009 负向守卫逐项）

| # | 冻结面 | 来源 | 本 feature 的处置 |
|---|---|---|---|
| F-1 | B5F1 通道契约 §8（`LastValueAfterFinish` / `NamedBarrierValueAfterFinish` 类语义） | `specs/b5f1-channels/contracts/channel-contract.md` §8 | **零改动**（载体不实例化 · 并存登记） |
| F-2 | B7F1 契约 §5.5（`_finish_phase` 本体：静默检测 / 全通道 finish / 版本推进 / 异常回滚）+ I-17…I-20 | `specs/b7f1-superstep-loop/contracts/superstep-contract.md` | **零改动**（只消费；§5.5「tentatively」行追加回溯注记 · R-8） |
| F-3 | B14F1 / B15F1 序列化面（checkpoint 载荷形状） | 两 feature 契约 | **零改动**（无新载荷键） |
| F-4 | 纯边触发模型（裁定 3 · 契约 §3.1：触发源恒为边 · 通道触发源空间已删除） | superstep.py:147-154 | **零破**（门控判据 = 边触发源版本比较） |
| F-5 | `add_node` 签名 / `metadata["defer"]` 形态 | `_stategraph.py:1302/432-433` | **零改动**（仅移除告警调用 + 前提注记改写） |
| F-6 | `runtime.__all__`（32 符号） | `runtime/__init__.py` | **零变化** |
| F-7 | `NodeSpec` 构造签名（位置参数 `(subscribes, run)`） | B7F1 契约 §1 | **兼容扩展**（带缺省第三字段 · B9F1/B12F1 先例 · 既有调用方零改动） |
| F-8 | `run_super_step` 单轮语义（`steps` 恒 1） | B7F1 契约 §1 · 裁定 34 | **零改动**（不接门控 · R-5） |
| F-9 | B7F3 CF-01 状态视图单点 / B8F2 stream 档 | 两 feature 契约 | **零改动**（无内部通道 ⇒ 无泄漏面） |
