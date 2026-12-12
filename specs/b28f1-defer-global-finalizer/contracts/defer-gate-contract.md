# Contract: defer 全局静默门（B28F1 · 版本门接线）

<!-- authority: spec=b28f1-defer-global-finalizer -->

**状态**: plan 轮契约草案（供 `/speckit.tasks` 与实现轮承接 · 负向守卫先行 · TDD）
**接线方式**: 版本门（research R-1 · 发起者 2026-12-12 拍板）
**判据来源**: 上游 `langgraph` 1.2.11 实测（探针台账 research §8）+ spec FR/SC/D 条目

---

## §1 不变量（逐条可断言 · 实现前先行落地为红测试）

| # | 不变量 | 可判定方式 | 来源 |
|---|---|---|---|
| **I-1** | `defer=True` 节点经普通边（静态/条件/动态）**不产生常规触发**：非静默时刻的常规触发集中恒不含 defer 节点 | 探针通道/事件序：常规轮执行集 ∩ defer 节点集 == ∅（直到静默门放行） | FR-001 · E3 |
| **I-2** | 全图静默 ∧ 门控到期 ⇒ defer 节点在门控轮**恰好执行一次**；执行后其已满足组版本被消费（同版本不重复触发） | 执行计数 == 1 + 二次静默不再放行 | FR-002 · E3/E8 |
| **I-3** | 入边源**从未执行** ⇒ defer 节点永不执行且**不报错**（运行正常收敛） | 执行计数 == 0 + 无异常 | E1/D-09 · P-09 |
| **I-4** | `Send(d)` 直触发**立即**执行（与常规任务同轮）且与门控触发**独立计数**：Send + 普通边并存 ⇒ 共执行 2 次 | 执行序列与上游逐项一致（`[a, d(send), d(gate)]` 序） | E4/P2/D-10 |
| **I-5** | `Command(goto=<d>)` 的目标 d **被静默门推迟**：在全部常规分支完成后执行（事件序上 d 最后） | 判别拓扑（goto + 并行长分支）事件序 == 上游 `[b1, r, b2, d]` 同构 | P3/D-11 |
| **I-6** | 列表形边（多源屏障）+ `defer=True` 同施：任一源未执行 ⇒ d 永不执行不报错；全源执行 ⇒ d 恰好一次 | 两拓扑执行计数（0 / 1）与上游一致 | E9/D-12 · D-02 |
| **I-7** | defer 门控轮 = 执行轮：计入 `SchedulerState.step`（消耗 recursion_limit 配额）；`run_super_step` 单轮语义（steps 恒 1）不受门控影响 | step 计数断言 + 单轮入口 steps == 1 | E5/R-3 · R-5/F-8 |
| **I-8** | checkpoint `next` 口径：静默 ∧ 门控到期时 `snapshot.next` 含该 defer 节点（上游同款 `('d',)`）；resume / time-travel 回放后 d 正确执行 | 双后端（MemorySaver / SqliteSaver）next 断言 + 回放执行断言 | E6/E11/D-05/D-06 · R-6 |
| **I-9** | 门控轮走既有标准任务路径：入参 = 稀疏读（`subscribes ∩ 有值`）· 写回并入既有合并（轮次原子性 I-9-B7F1 不变）· task 定格进入 stream updates 事件 | 入参键集断言 + 失败轮原子性回归 + stream 事件断言 | E7 · FR-008 |
| **I-10** | `add_node(..., defer=True)` **零告警**（`warnings.catch_warnings` 捕获数 == 0）；`get_graph()` 的 `metadata["defer"]` 保持 True；mermaid 渲染 defer 标记回归 | 捕获计数 == 0 + metadata 断言 | FR-006/007 · SC-004 |
| **I-11** | **无 defer 节点的图行为逐字不变**：`_defer_gate_due` 恒返空集 ⇒ 两循环（`_run_graph_loop` / `run_super_steps`）与 `_pending_next` 对无 defer 图返回与改动前**逐项相等** | 全量既有回归零回退（Green Baseline）+ `_pending_next` 等价断言 | SC-007 |
| **I-12** | 三入口一致：门控助点为**同一实现**（`_run_graph_loop` 与 `run_super_steps` 共用 `_defer_gate_due`）；`run_super_step` 不接门控 | 同图同状态双入口执行序列一致 | R-5 · B7F1 §5.5 同构 |
| **I-13** | 冻结面负向清单（data-model §4 F-1…F-9）逐项不变：B5F1 §8 / B7F1 §5.5+I-17…I-20 / B14F1·B15F1 载荷 / 裁定 3 / `add_node` 签名 / `runtime.__all__` / `NodeSpec` 位置签名 / 单轮语义 / 状态视图单点 | 逐项负向断言（先行于实现） | FR-009 |

---

## §2 判定式（实现唯一口径 · 禁止第二套谓词）

```text
Quiet      ≡ ¬_determine_triggers(spec, state) ∧ ¬state.fanout        # 与 _finish_phase 同判据
GateDue(n) ≡ NodeSpec[n].defer ∧ _satisfied_groups(state, n, _trigger_groups(...)) ≠ []
门控轮触发集 ≡ [n ∈ defer 节点（节点名序）: GateDue(n)]
```

* MUST 复用 `_trigger_groups` / `_satisfied_groups`（B7F1 §3.2 / B7F4 组口径自动继承 ·
  含动态边与 suppresses_static 抑制）；
* MUST NOT 新增通道触发源空间（裁定 3 · F-4）；
* MUST NOT 改动 `_finish_phase` 本体（F-2）。

---

## §3 join 语义等价映射表（FR-003 的语义级承接 · research R-7）

| 上游（载体通道口径 · `state.py:1561-1568`） | freegraph（版本门口径） | 等价依据 |
|---|---|---|
| `join:<源们>:<d>` = `NamedBarrierValueAfterFinish(str, set(starts))` | 触发组 `(e,s1)…(e,sn)` 组内全（B7F4 既有） | 全源「已写」⟺ 全源「已执行且未消费」 |
| `seen == names`（全收） | 组内全部源 `version > seen` | 同上 |
| `finish()` 置位（静默时 · `_algo.py:336-343`） | 静默检测（`_finish_phase` 同判据） | 同时点 |
| `is_available()`（finished ∧ 全收） | 门控到期（Quiet ∧ GateDue） | 同放行条件 |
| 某源没跑 ⇒ 永不全收 ⇒ d 永不执行（E9） | 组永不满足 ⇒ 永不到期 | 同结果 |
| 怪癖：`update` 不复位 `finished` | 版本只增不减（无复位语义需求） | 无行为差异 |

> 载体类（`LastValueAfterFinish` / `NamedBarrierValueAfterFinish`）**已交付、运行期不
> 实例化** —— 与 B7F4 触发层屏障/屏障通道载体**并存**同款治理（`defer_channels.py:24-27`
> 先例 · 迁移候选归后续治理 · MUST NOT 在本 feature 顺手迁移）。

---

## §4 与既有契约的关系

| 既有契约 | 关系 |
|---|---|
| B7F1 `superstep-contract.md` §3（触发判定）/ §5.5（收官）/ §6（收敛） | **只消费**；§5.5「tentatively」行追加回溯注记（实际交付 = 循环级门控 · dry-run 谓词不变） |
| B5F1 `channel-contract.md` §8 | 零改动（载体并存 · SC-005 载体层核验见 research R-4 ①） |
| B14F1 / B15F1 序列化面 | 零改动（门控状态经既有 `versions_seen` 编码往返） |
| B9F1（Command）/ B11F1（Send） | 零改动（fanout 直触发与动态边路径原样承载 I-4/I-5） |
| B10F1（interrupt）/ B13F1（静态断点）/ B16F1（update_state/回放） | 零改动（门控轮复用既有挂起/快照/恢复路径；I-8 覆盖） |
