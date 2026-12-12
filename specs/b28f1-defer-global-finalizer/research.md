# Research: B28F1 · `defer` 全局 finalizer

**日期**: 2026-12-12 · **上游版本**: `langgraph` 1.2.11（`.venv` 实装 · 本轮回访复核）

本文件是 `/speckit.plan` Phase 0 产物：把 spec 遗留的全部决策点裁决为**可执行决定**
（Decision / Rationale / Alternatives）。全部行为断言均有**上游实测**支撑（原则 XI ·
只读源码不足）——探针编号 E1…E11（clarify 轮）与 P1…P3（plan 轮判别）见 §8。

---

## R-1（核心决策）· defer 静默门的接线方式 = **版本门接线**（选项 A · 发起者 2026-12-12 拍板）

**Decision**: defer 门**零新增通道**——门控直接复用既有「**边触发源版本账本**」
（`SchedulerState.versions_seen` / `node_versions` · B7F1 冻结面 · 已 checkpoint）：

* defer 节点从**常规触发判定**（`_determine_triggers`）中**排除**（不经普通边常规触发 ·
  FR-001 前半句）；
* 新增**门控到期判定** `_defer_gate_due(spec, state)`：defer 节点 d 到期 ⟺
  「常规触发集为空 ∧ fanout 为空（= 全图静默 · 与 `_finish_phase` 静默检测同一判据）」
  ∧「d 的触发组存在**已满足组**（`_satisfied_groups` 非空 · 即某入边源自 d 上次消费后
  已执行）」；
* 静默 ∧ 到期 ⇒ 门控轮执行 d（走既有标准任务路径：`_consume_versions` 消费版本 ·
  入参 = 稀疏读 · 写回 = 既有合并路径）⇒ 下一轮常规判定 → 再静默 → 门控无到期 → 收敛；
* `Send` 目标 = 既有 fanout 直触发（**立即** · 不消费版本 · 与门控独立计数 · E4）；
  `Command(goto)` 目标 = 既有动态边 ⇒ 被门控**推迟**到静默（P3）；
* checkpoint 的 `next` 口径追加门控到期节点（`_pending_next` 助点 · R-6）⇒
  `snapshot.next` 含 defer 节点（上游同款 · E11 历史实测 `('d',)`）⇒ resume/回放正确。

**Rationale**:

1. **可观察行为与上游逐字一致**——11 项上游探针（E1–E11）+ 3 项判别探针（P1–P3）
   在版本门口径下全部可复现（逐条映射见 §8）；上游的可观察机制（branch 通道
   `LastValueAfterFinish` + `finish()` 置可用）与版本门在**行为面**等价：
   「源已执行且尚未被 defer 节点消费」⟺「branch 通道已写入且未消费」；
   「全图静默」⟺「`finish()` 已置位」的时刻。
2. **宪法原则 XII ③**：「MUST 先穷举既有的、同语义的载体 ⇒ MUST NOT 在错误的位置上
   新增一个重复的载体（避免两处都有一份）」——边触发源版本账本就是**既有的、同语义的
   载体**（它已经精确编码「源节点自某节点上次消费后是否执行过」· B7F1/B7F4 冻结面）；
   再建平行 gate 通道 = 同一信息两处各一份。
3. **冻结面零改动**：提交路径（B7F1 轮次原子性 I-9）/ 状态视图（B7F3 CF-01 单点 ·
   B8F2 stream values）/ checkpoint 载荷（B14F1/B15F1）/ `runtime.__all__` /
   `add_node` 签名全部不动 ⇒ SC-007/SC-008 风险最低。
4. **先例**：B7F4 触发层屏障与 B5F1 屏障通道载体**并存**（各自 owner · 迁移归后续治理 ·
   `defer_channels.py:24-27` 登记）——版本门与 defer 载体通道的并存沿用同一治理模式。
5. **裁定 3 零破**：触发源**恒为边**（门控的「到期」判据 = 边触发源版本比较 ·
   `_trigger_groups` / `_satisfied_groups` 原样复用）⇒ 未引入通道触发源空间。

**Alternatives considered**:

* **选项 B · 载体通道接线（照抄上游结构）**：编译期为 defer 目标建
  `branch:to:<d>`（`LastValueAfterFinish`）/ `join:<源们>:<d>`
  （`NamedBarrierValueAfterFinish`）内部通道；源节点完成时调度器写哨兵值；门控读
  `is_available()`。**拒绝理由**：① 须改动三处冻结面——提交路径（写入必须并入轮次原子
  提交 · B7F1 I-9）、状态视图（内部通道会漏进 `_sparse_state` → invoke/get_state/stream
  · 上游实测**不含** branch 通道键 · 需新增过滤层 · B7F3/B8F2 面）、checkpoint 载荷
  （B14F1/B15F1 面）；② 实现量 ~2–3×（超出 ~300 行预算）；③ 与版本账本构成「两处一份」
  （原则 XII ③ 张力）；④ 回归风险显著（SC-007 零回退判据）。**发起者 2026-12-12
  拍板选项 A**。
* **把门控塞进 `_determine_triggers`（通道可用性触发）**：会破坏 `_finish_phase` 的
  静默检测（defer 节点在触发集内 ⇒ 永不静默 ⇒ `finish()` 永不运行 ⇒ 死锁）⇒ 拒绝。

**承接注记（拆分而不删 · 属 FR-010 文档任务）**:

* B7F1 契约 §5.5「tentatively」行的登记「B28F1 交付通道可用性触发时 dry-run 谓词 MUST
  随之扩展」⇒ **B28F1 实际交付 = 循环级门控**（非通道可用性触发）⇒ dry-run 谓词
  **不变**（defer 节点整体排除出常规触发集）⇒ 在 `specs/b7f1-superstep-loop/contracts/
  superstep-contract.md` §5.5 追加回溯注记。
* FR-003/FR-005 的**语义等价映射**（契约 `defer-gate-contract.md` §3 承载）：
  「join 通道 `NamedBarrierValueAfterFinish` 可用性」≡「触发层屏障组满足 ∧ 静默」；
  「`finished` 位消费」≡「门控消费版本账本」；载体类**已交付、运行期不实例化**
  （并存登记 · 迁移候选归后续治理 · 与 B7F4 同款）。
* SC-005 的承接核验口径见 R-4。

---

## R-2 · `Send` 与 `Command(goto)` 指向 defer 节点的时序判别

**Decision**: `Send` = **立即触发**（与常规任务同轮·fanout 路径）；`Command(goto)` =
**被静默门推迟**（全图静默后执行）。

**Rationale**（上游实测 · langgraph 1.2.11 · 2026-12-12）:

* **P2**（START→b + START→条件边 Send→d(defer)）：事件序 `[d, b]` ⇒ Send 目标**先于**
  并行分支执行 ⇒ 立即触发。
* **P3**（START→r(goto d) + START→b1→b2 · d defer）：事件序 `[b1, r, b2, d]` ⇒ d 在
  **全部常规分支完成后**才执行 ⇒ 被静默门推迟。
* 机制解释（源码佐证 · 行为以上述实测为准）：上游 goto 经 `_control_branch` writer 写
  入 `branch:to:<目标>` 通道（`graph/state.py:1497-1505`）⇒ defer 目标该通道 =
  `LastValueAfterFinish`（`:1526-1530`）⇒ 静默 `finish()` 后才可用；`Send` 走 PUSH 任务
  派发、**不写** branch 通道 ⇒ 不受门。
* 对 freegraph（版本门）：goto ⇒ 动态边 ⇒ defer 节点排除出常规触发 ⇒ 门控静默放行
  ✓；Send ⇒ fanout 直触发 ✓——**既有路径天然承载**，零新增机制。

**Alternatives considered**: 无（上游有答案 ⇒ 照抄 ⇒ 非决策点 · 纯判别）。

**影响**: spec 的 E10/P-10/FR-004/D-11 已按本判别订正（2026-12-12 · 拆分而不删）。

---

## R-3 · `recursion_limit` 计数口径的既有分叉（非 defer 引入）

**Decision**: D-07 按 freegraph **冻结口径**（B7F1 契约 §6「上限计执行轮」）断言；
与上游的**边界值分叉**登记为既有 DIFF（owner = B7F1/B13F1 · **不归 B28F1 修**）。

**Rationale**（上游实测 · 2026-12-12）:

* 线性图 START→a→e（**无 defer**）：上游 limit=2 抛 `GraphRecursionError` · limit=3 完成；
  freegraph limit=2 即完成 ⇒ **分叉与 defer 无关**（既有 · 源于上游把入口 tick 也计入
  superstep 的计数口径）。
* B7F1 契约 §6 已**冻结**「上限计执行轮（空轮不计）」为 freegraph 侧口径（裁定 30/34）
  ⇒ 本 feature MUST NOT 顺手改（冻结面）。
* **defer 轮的计数语义**（本 feature 要钉死的）：门控轮 = **执行轮** ⇒ 计入
  `SchedulerState.step`（走既有循环路径天然成立）⇒ defer 节点消耗上限配额（与上游
  「defer 轮次计入 superstep」语义同构 · E5）。

**Alternatives considered**: 在 B28F1 修齐上游边界计数 ⇒ 拒绝（破 B7F1 冻结口径 ·
越界 · 应另立治理项）。

---

## R-4 · SC-005「`finished` 位双后端承接核验」的执行口径

**Decision**: 承接核验 = 两层：

1. **载体层**（实质核验 · SC-005 主判据）：`LastValueAfterFinish` /
   `NamedBarrierValueAfterFinish` 的 `(value, finished)` / `(seen, finished)` 载荷在
   MemorySaver / SqliteSaver 双后端**往返相等**——B14F1/B15F1 已交付该能力
   （`tests/persistence/` 既有）⇒ 本 feature **复核 + 补缺**（发现缺口 = 已登记增量 ·
   登记 + 追认 · 拆分而不删）；
2. **调度账本层**（版本门接线下的实际持久化面）：`versions_seen`（含 defer 节点的门控
   消费记录）经 `SchedulerState.to_checkpoint` / `from_checkpoint` 双后端往返相等
   （defer + interrupt/resume 场景内断言 · D-05 承载）。

**Rationale**: 版本门接线（R-1）下 defer 路径运行期不实例化载体通道 ⇒ 载体层核验
证明的是「**承接基建完好**」（B14F1/B15F1 的交付物在 defer 语义下可用 · 未来载体接线
时即插即用）；调度账本层核验证明的是「**本 feature 实际依赖的持久化面完好**」。
两层合计 ⇒ SC-005「缺口 == 0」可判定。

**Alternatives considered**: 仅做载体层（忽略实际持久化面）⇒ 拒绝（判据空洞）；
仅做账本层 ⇒ 拒绝（B14F1/B15F1 承接核验落空）。

---

## R-5 · 三入口的门控接线范围

**Decision**: 门控接入 **`_run_graph_loop`**（`run_graph` 路径 · 含 invoke/stream/
resume/回放）与 **`run_super_steps`**（多轮收敛入口）两处循环；**`run_super_step`**
（单轮入口）**不接**门控。

**Rationale**:

* `run_super_step` 的契约 = 「跑**一轮** · `steps` 恒为 1」（B7F1 契约 §1 逐字冻结 ·
  裁定 34）⇒ 门控是**收敛循环层**的机制（「静默后是否再来一轮」），不属于单轮语义；
* `run_super_steps` 与 `_run_graph_loop` 共享 `_run_round`（收官已在 `_run_round` 内 ·
  B7F1 §5.5「三入口一致」）⇒ 门控助点 `_defer_gate_due` 为**同一实现**、两处调用 ⇒
  语义一致（与 B7F1「收官评估与调用 MUST 走同一个内部实现」同构）；
* 无 defer 节点的图：`_defer_gate_due` 恒返空 ⇒ 两循环行为**逐字不变**（负向守卫）。

**Alternatives considered**: `run_super_step` 也接（「静默即顺带跑掉门控」）⇒ 拒绝
（破单轮契约 · steps 恒 1 冻结面）。

---

## R-6 · checkpoint `next` 口径追加门控到期节点

**Decision**: 新增私有助点 `_pending_next(spec, state)`：

```
trig = _determine_triggers(spec, state)
if trig or state.fanout:  return trig          # 既有口径逐字不变
gated = _defer_gate_due(spec, state)            # 静默 ∧ 到期
return (*trig, *gated)                          # 无 defer 到期 ⇒ 与既有逐字相等
```

替换 `_run_graph_loop` 内**两处** `next_nodes` 计算点（put_step :2437 ·
interrupt_after :2430）；静态挂起点 :2332 的 `tuple(triggered)` **保持不动**（该点
triggered 非空、不走本助点）。

**Rationale**:

* 上游同款：E11 实测上游 checkpoint 历史含 `next == ('d',)`（「a 已跑、d 未跑」）⇒
  freegraph 的 `snapshot.next` 必须同口径含门控到期节点 ⇒ resume（`first_round` 机制 ·
  绕过触发判定直接执行）与 time-travel 回放（E11）才能正确续跑 defer 节点；
* `static_resume` 的 `skip_step_snapshot` 判据（`not next_nodes and not fanout`）在
  门控到期时 next 非空 ⇒ 快照照常写 ✓（不引入「门控节点被跳过快照」的新分叉）；
* 无 defer 图：助点返回与 `_determine_triggers` **逐字相等** ⇒ B10F1/B13F1/B14F1/
  B16F1 的 checkpoint 断言零回退。

**Alternatives considered**: 不动 next、resume 时重算门控 ⇒ 拒绝（`first_round` 为
None 的「会话连续轮」路径依赖 snapshot.next · 重算会引入第二套判定时机）。

---

## R-7 · join 语义等价映射（FR-003 的语义级承接）

**Decision**: 版本门接线下，「多源汇合 + defer 目标」的语义由**触发层屏障组 + 静默门**
等价承载（映射表落 `contracts/defer-gate-contract.md` §3）：

| 上游（载体通道口径） | freegraph（版本门口径） |
|---|---|
| `join:<源们>:<d>` = `NamedBarrierValueAfterFinish(str, set(starts))` | 触发组 `(e, s1)…(e, sn)` **组内全**（B7F4 既有 · `_trigger_groups`/`_satisfied_groups`） |
| join 通道 `seen == names`（全源已写） | 组内全部源版本 > 已消费版本（全源已执行） |
| `finish()` 置位（静默时） | 静默检测（`_finish_phase` 同一判据 · B7F1 §5.5） |
| `is_available()`（finished ∧ 全收） | 门控到期判定（静默 ∧ 已满足组非空） |
| 某个源没跑 ⇒ join 永不全收 ⇒ d 永不执行（E9/D-02） | 组永不满足 ⇒ d 永不到期 ⇒ 永不执行 ✓ |

**Rationale**: 两口径在**全部 12 个差分场景**上可观察行为一致（逐场景推演见
§8 映射表）；上游怪癖「`NamedBarrierValueAfterFinish.update` 不复位 `finished`」在
版本门口径下无对应物（版本只增不减 · 无「复位」语义需求）⇒ 无行为差异。

**Alternatives considered**: 选项 B 载体接线（R-1 已拒绝）。

---

## R-8 · 去告警与销账注记的落点清单（FR-006/FR-010 的执行地图）

**Decision**（调研结论 · 全部为增量注记 · 拆分而不删）:

| 落点 | 现状 | 处置 |
|---|---|---|
| `src/freegraph/_stategraph.py:1358-1370` | `warnings.warn`（「属 v2」前提） | **移除**告警调用；前提注释**改写为**替代依据（COMPAT 设计决定 1 + B28F1 行 · 保留历史注记文字） |
| `COMPAT.md:60`（B28F1 行）/ `:101`（步 16） | 「兑现 defer=True（去掉告警）」待办 | 销账注记（✅ + 交付摘要） |
| `COMPAT.md:36`（B7F1 行）「defer 全局静默门（归 B28F1）」 | 余量登记 | 销账注记 |
| `COMPAT.md:35`（**B6F1 行**「`defer=True` **兑现**（去告警）」） | 步 19 提前销账项 | **提前销账注记**（FR-010 点名 · 拆分而不删） |
| `COMPAT.md:185`（**API 兼容矩阵 `StateGraph` 行** · 「defer…运行期语义不兑现 ⇒ `warnings.warn`」） | 现状表述已被取代 | **销账注记**（FR-006 点名 · 拆分而不删；若 `tests/facade/test_facade_gates.py` 兼容矩阵守卫红 ⇒ 按 KEEP-5 纪律处置 · 该行在 `MATRIX_ROWS_UPDATABLE_BY_P4` 白名单内） |
| `specs/b6f1-stategraph-builder/contracts/upstream-parity.md` §4 **X-7** | defer 路由通道 DIFF 登记 | 销账注记（defer 已兑现 · 语义等价映射见 R-7） |
| `specs/b7f4-multisource-join/` **X-03**（defer 专用屏障 · 已知不支持） | 同上 | 销账注记 |
| `harness/proposals/立项书.md:341`（§4.6 defer 行） | 「未排 feature（v2 候选）」+ 两条历史注记 | 第三条历史注记（2026-12-12 · B28F1 已交付兑现） |
| `specs/b7f1-superstep-loop/contracts/superstep-contract.md` §5.5「tentatively」行 | 「B28F1 交付通道可用性触发时 dry-run 谓词 MUST 随之扩展」 | 回溯注记（实际交付 = 循环级门控 · 谓词不变 · R-1） |
| `src/freegraph/runtime/defer_channels.py:20-22` / `runtime/__init__.py:50` 边界登记 | 「静默门/finished 位/去告警归 B28F1」 | 追加「已兑现（B28F1 · 版本门接线 · R-1）」注记 |
| `specs/b28f1-defer-global-finalizer/spec.md` | E10/P-10/FR-004/D-11 时序表述 | **已订正**（2026-12-12 plan 轮 · 拆分而不删 · 见 R-2） |

---

## §8 · 上游探针证据台账（2026-12-12 · langgraph 1.2.11 · `.venv`）

| 探针 | 拓扑 | 实测结论 | 版本门等价性 |
|---|---|---|---|
| E1 | 条件边未选中 d 的源 | d 永不执行不报错 | 无已满足组 ⇒ 永不到期 ✓ |
| E2 | Send→d（无其他分支） | d 执行 | fanout 直触发 ✓ |
| E3 | 部分分支 + 独立边 + defer | d 恰好一次 | 静默 ∧ (e,b) 满足 ⇒ 一次 ✓ |
| E4 | Send + 普通边同指 d | d 执行 **2 次** | fanout 不消费版本 ⇒ 门控再放行一次 ✓ |
| E5 | recursion_limit 收紧 | defer 轮计入 | 门控轮 = 执行轮 ⇒ step +1 ✓（边界分叉见 R-3） |
| E6 | interrupt → resume | resume 后 d 执行 | snapshot.next 含 d（R-6）⇒ first_round 执行 ✓ |
| E7 | stream updates | d 独立 update 事件 | 门控轮走 `_run_round` 标准任务 ⇒ 既有 task 定格 ✓ |
| E8 | d 多条独立入边 | d 执行 1 次 | 多组同时满足 ⇒ 一轮消费 ✓ |
| E9 | 列表边 + defer 同施 | d 执行 1 次 | 屏障组内全 ⇒ 到期一次 ✓ |
| E10/P1/P3 | goto→d（含长分支判别） | d **静默后**执行 | 动态边 ⇒ 排除出常规触发 ⇒ 门控 ✓（R-2） |
| P2 | Send→d（并行分支判别） | d **立即**执行 | fanout 路径 ✓（R-2） |
| E11 | time-travel 回放 | 回放中 d 正确执行 | 账本往返 + next 口径（R-6）✓ |
| 附加 | 线性图 limit 边界（无 defer） | 上游 3 / freegraph 2 | 既有冻结分叉（R-3 · 不归本 feature） |
