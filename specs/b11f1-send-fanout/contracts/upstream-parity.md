# 与上游 LangGraph 的逐条对照（`Send` 的运行期语义）

**Spec**: [../spec.md](../spec.md) · **Research**: [../research.md](../research.md) · **Date**: 2026-11-14
**上游版本**: `langgraph` **1.2.11**（取证于 **2026-11-14** · `/home/ctyun/.local/lib/python3.12/site-packages/langgraph`）

> **原则 XI 的纪律**：① 每条上游行为断言 MUST 带 **版本 + `路径:行号`**；② **行为**断言 MUST 有
> **实测**支撑（**E-1…E-11** · 见 [../research.md](../research.md) §1）；③ 每条 MUST 标关系
> **SAME / STRICTER / DIFF**；④ 对照表与偏离登记的标注 MUST **逐字一致**（宪法 v1.12.0）。

---

## §1 逐条对照（**P-01…P-16** · 含 **P-10b / P-15 / P-16**）

| # | 语义点 | freegraph 口径 | 上游实现（版本 + `路径:行号`） | 关系 | 理由 |
|---|---|---|---|---|---|
| **P-01** | `Send` 的**形状**（`node` / `arg` / `timeout` · `timeout` keyword-only） | 三字段 · 位置 `node, arg` + keyword-only `timeout` | `langgraph/types.py:704-792`（类定义 `:704` · `__init__` `:757-776` · docstring `:711-718`） | ✅ **SAME** | 上游 docstring 逐字「The name of the target node…」/「The state or message to send…」/「Optional timeout policy…」⇒ 字段语义逐字对应；⚠️ 旧两字段口径为 2026-11-14 历史 |
| **P-02** | `Send` 的**可变性 / 哈希性 / `timeout`** | **可变 + 可哈希 + `timeout: TimeoutPolicy \| None`**（B1F1 2026-12-03）；`hash == hash((node,arg,timeout))`；`arg` 不可哈希 ⇒ `TypeError` | 上游**可变** + **可哈希** + 有 `timeout`（`types.py:704-792` · `__hash__` `:778-779` · `__eq__` `:786-792`） | ✅ **SAME** | **X-5 已关闭**（B1F1 2026-12-03 · COMPAT `Send` 行 / B1F1 FR-101）；旧 **DIFF** 仅历史注记 |
| **P-03** | **`Send` 的落点** | **下一轮**执行（与 `goto` 同族的**落点**）· 它是**派发任务**、**不登记为边触发源**（不消费触发源版本） | `pregel/_algo.py:962-965`（逐字「SEND tasks, executed in superstep n+1」· `PUSH_TRIGGER` `:986`） | ✅ **SAME** | 与 B9F1 裁定 1（`goto` 落**下一轮任务**）**同族**；fan-out 是**派发任务**（不是边触发源）⇒ 满足承接 **H-1** · 见 research **D-04** 的术语澄清 |
| **P-04** | **`Send` 的载体（上游形态）** | `Command.goto` **可装 `Send`**（单个 / 序列 / 与节点名**混装**）· 逐元素分派 | `graph/state.py:1749-1775`（`_control_branch` · `Send` → `TASKS` 写 `:1750-1751` · `goto` 里的 `Send` → `:1768-1770` · 逐元素 `:1768-1774`）· 注解 `types.py:824`（`Send \| Sequence[Send \| N] \| N`）· 写装配 `pregel/_write.py:172-192`（`:178-179`） | ✅ **SAME** | **澄清轮第 2 次 Q1 = B**（发起者）⇒ 上游有答案 ⇒ **照抄** ⇒ 原偏离 **X-2 已消解** |
| **P-05** | **入参形态**（arg 是否替代完整状态） | **替代**（arg **逐字** · 不合并 · 不按订阅过滤） | 实测 **E-3**（arg = 完整状态 ⇒ 目标只看到 arg 的 key）· 实测 **E-4**（arg = `{"n": 1}` ⇒ 目标只看到 `["n"]`） | ✅ **SAME** | 上游同款 ⇒ 提示词 §10 的风险项在此**写死** |
| **P-06** | **多次调用**（同一目标被多次调用） | **N 次独立调用**（N = `Send` 条数 · 不去重） | 实测 **E-1**：两个 `Send` ⇒ 目标**被调用两次** · 各自入参**逐字**正确 | ✅ **SAME** | map-reduce 的核心语义 |
| **P-07** | **目标节点不存在** | **显式失败**（`ValueError` · **同时点名产生者与目标**） | `pregel/_algo.py:978`（逐字「Ignoring unknown node name … in pending sends」）· 实测 **E-5**（流程**照跑完** · 目标**没跑**） | ⚠️ **STRICTER** | 原则 XI ②（上游自身的静默忽略 ⇒ 更严）· 偏离 **X-1** · 验收判据 **A3** |
| **P-08** | **fan-out 任务的并发** | 同轮并发（复用 B12F1 的并发器与上限） | 实测 **E-6**：两个 `Send` 各 sleep 0.3s ⇒ 总耗时 **0.308s** | ✅ **SAME** | 上游同款 |
| **P-09** | **节点直接返回 `list[Send]`** | **支持**（**载体 B**） | **不支持** · 实测 **E-7**（抛 `InvalidUpdateError("Expected dict, got [Send(...), Send(...)]")` · `graph/state.py:1488-1492`） | ⚠️ **DIFF** | **偏离登记 X-6** · **自研区 ③**（上游无该形态）· 理由 = **验收契约优先**（原则 III · `harness/demo/graph_core.py` 的 C18 用例） |
| **P-10** | **静态边 + `Send` 指向同一目标（载体 A）** | **叠加**（标准入参那次**照常发生**） | 实测 **E-2**：`Command(goto=[Send("worker", …)])` + 静态边 ⇒ worker **被调用 2** 次（一次标准入参 · 一次自定义） | ✅ **SAME** | 上游有答案 ⇒ **照抄** ⇒ 载体 A 在这一角落**无分叉** |
| **P-10b** | **静态边 + `Send` 指向同一目标（载体 B）** | **同一对至多一次 · `Send` 胜出**（只被 `Send` 调用 · N 次 · 全部自定义入参） | 上游**无此形态**（节点返回 `list[Send]` ⇒ 抛错 · 见 **P-09**）⇒ **无上游同场景** | ⚠️ **DIFF** | **偏离登记 X-3** · **自研区 ③** · 由**验收脚本**判定（C18 的 `worker` 以 `state['n']` 取值 ⇒ 标准入参那次**必须**被取代） |
| **P-11** | `Send` 的**类型落位** | **与 `Command` 同模块**（`freegraph/contracts/types.py` · **L1**）⇒ 门面**再导出** | 上游与 `Command` **同在** `langgraph/types.py`（`:704`） | ✅ **SAME** | **澄清轮第 2 次 Q1 = B** ⇒ 上游有答案 ⇒ **照抄** ⇒ 原偏离 **X-4 已消解** ⇒ ⚠️ 连带**修订立项书 §5.1 的分层裁定**（`Send` 从 L2 归 L1）⇒ **破 L1 冻结面** ⇒ **回溯修订 + 追认** |
| **P-12** | **一次返回里「既派发又写入」** | **能**（载体 A · `Command(goto=[Send…], update={…})` ⇒ 写入与派发**同时生效**） | 实测 **E-08**：产出 `{'messages': ['from-fan', 'w1', 'w2']}` ⇒ 两者同时生效 | ✅ **SAME** | **澄清轮第 2 次 Q1 = B** ⇒ 上游有答案 ⇒ **照抄** |
| **P-13** | **写入归并顺序** | **上游任务序**：标准触发任务按目标节点名序 → fan-out 任务按产生者任务序 · 载荷内 `Send` 序号；标准任务全部在前 | `pregel/_algo.py:253-256`（逐字「sort tasks on path, to ensure deterministic order for update application」）· 实测 **E-11** | ✅ **SAME** | **2026-11-14 复核更正**：原稿称「上游按完成时刻竞态」**不成立** ⇒ 上游有确定答案 ⇒ **照抄** |
| **P-14** | **fan-out 任务的任务标识 / 中断现场** | 标准任务 `task_id` = 节点名 · fan-out 任务 `task_id` = `f"{节点名}:{TaskId}"`；任务级中断现场按任务标识隔离 | 上游每个 PUSH 任务有**独立的任务路径 / task id**（`pregel/_algo.py:962-986`） | ✅ **SAME**（行为面） | 上游**有**「按任务区分」⇒ freegraph 原「一轮一个节点一个任务」是**缺项** ⇒ **F-13** 补齐 |
| **P-15** | **`Send.timeout` 进入 PUSH 任务** | **携带 + 导出** `timeout`（`null` = 未提供，键恒在）；**执行归 B29F1** | `pregel/_algo.py:1104`：`timeout=packet.timeout if packet.timeout is not None else proc.timeout`；`:1460` 重建 `Send` 保留 `timeout`；`types.py:711-718` docstring · **实测 E-12**（PUSH 任务 `timeout` 逐任务携带；同步节点 + timeout 上游抛 `ValueError`） | ✅ **SAME**（数据面）· **GAP-1 执行面归 B29F1** | 上游有同款「携带」⇒ 照抄数据面；执行面是 v1 缺口，owner = B29F1 |
| **P-16** | **PUSH 任务路径 / `send_index` / `PUSH_TRIGGER`** | `producer_task_id` + `send_index` 与上游 `parent task path` + `idx` **一一对应**；**不引入** `TASKS` / `PUSH_TRIGGER`（**结构差异 · 非行为偏离**） | `pregel/_algo.py:802-803`（路径含 parent task path + idx）· `:962-965`（`(PUSH, idx)`）· `:516` / `:986`（`PUSH_TRIGGER`）· `pregel/main.py:809` · **实测 E-13**（`path == ("__pregel_push", idx, False)`） | ✅ **SAME**（数据面）· **结构差异（非行为偏离）** | 数据面照抄上游语义；结构差异不影响可观察行为，**不构成偏离登记**（§5 留痕） |

---

## §2 分叉汇总（**3 条** · 全部**刻意** · 全部已登记）

| # | 分叉 | 判词 | 偏离登记 | 承接 |
|---|---|---|---|---|
| **1** | `Send` 目标不存在 ⇒ 上游**静默忽略** · freegraph **显式失败** | **STRICTER** | **X-1** | 原则 XI ② · 验收判据 **A3** |
| **2** | **节点直接返回 `list[Send]`** ⇒ 上游**抛错** · freegraph **支持** | **DIFF** | **X-6** | 自研区 ③ · 原则 III |
| **3** | **载体 B** 的「静态边 + `Send`」调用次数口径（上游**无此形态**） | **DIFF** | **X-3** | 自研区 ③ · 原则 III |

⚠️ **已消解的两条**（**澄清轮第 2 次 · 发起者拍板 B**）⇒ **编号留空**（保持历史引用可追溯）：
**X-2**（载体 DIFF ⇒ 上游写法**照抄支持**）· **X-4**（类型落位 DIFF ⇒ **照抄**上游的同模块落位）。
⚠️ **另有一条已关闭**：**P-02 / X-5** 的 `Send` 可变性 / 哈希性 / `timeout` **已于 2026-12-03 由 B1F1 关闭**（**SAME**）⇒ 现无现行分叉。

---

## §3 差分场景（**D-29…D-37 + D-145…D-147** · 落 `tests/differential/parity_probe.py`）

| # | 场景 | 断言（两侧） | 判词 |
|---|---|---|---|
| **D-29** | fan-out 到同一目标两次 · 各自不同入参 | 目标**执行 2 次** · 入参**逐字**相等 · 汇合结果相等 | **SAME** |
| **D-30** | `Send` 的 arg = 完整状态 | 目标**只**看到 arg 的 key | **SAME** |
| **D-31** | fan-out 的写入按归约器汇合 | 两侧汇合通道最终值**逐字相等**，且**顺序逐项相等**（上游 `apply_writes` 按任务路径排序 ⇒ 确定性 · 实测 **E-11**） | **SAME** |
| **D-32** | `Send` 目标**不存在** | 上游侧：**照跑完** · 目标没跑 · freegraph 侧：**抛错**且消息点名目标 ⇒ **MUST NOT** 逐字比对两侧 | **STRICTER** |
| **D-33** | 静态边 + `Send` 指向同一目标（**载体 A**） | 两侧**都**执行 **2** 次（标准入参 + 自定义） | **SAME** |
| **D-34** | fan-out 任务的**并发性** | 两侧的 N 次调用**重叠发生** | **SAME** |
| **D-35** | 节点直接返回 `list[Send]` | 上游侧：**抛错** · freegraph 侧：**正常 fan-out** ⇒ 拆成两侧各自的断言 | **DIFF** |
| **D-36** | 一次返回里「既派发又写入」（载体 A） | 两侧最终状态**逐字相等**（写入生效 **且** 两次 fan-out 生效） | **SAME** |
| **D-37** | 静态边 + `Send` 指向同一目标（**载体 B**） | 上游侧：**无此形态**（抛错）· freegraph 侧：目标被调用 **N** 次（**全部**自定义入参）⇒ 拆成两侧各自的断言 | **DIFF** |
| **D-145**（2026-12-04 新增） | `Send(timeout=1.5)` 的 fan-out 任务携带 | freegraph：任务元数据 / 描述符 `timeout` 逐字段等于 `TimeoutPolicy(run_timeout=1.5)`；上游：`packet.timeout` 进入 PUSH 任务（`_algo.py:1104`） | **SAME**（数据面）· 执行面归 B29F1 |
| **D-146**（2026-12-04 新增） | `producer_task_id` / `send_index` 与上游 `parent task path` + `idx` | freegraph：标准产生者 = 节点名、fan-out 产生者 = `节点名:TaskId`；`send_index` 只计 `Send`；上游：`(PUSH, parent task path, idx, …)` | **SAME**（数据面） |
| **D-147**（2026-12-04 新增） | 非 JSON / 循环引用 `arg` 的导出 | freegraph：导出描述符成功（`repr` 兜底），运行期 `arg` 仍逐字；上游：无「导出描述符」等价物 | **DIFF**（自研区 ③：描述符导出） |

> ⚠️ **编号纪律（2026-12-04 修复）**：**B13F1 已占用 D-38…D-49**（`parity_probe.py` 的静态中断 / recursion_limit 场景），
> 因此本 feature delta **MUST** 使用 **D-145…D-147**（当前最大 D-144 之后）；**MUST NOT** 复用 D-38…D-40。

⇒ **落点**：`tests/differential/parity_probe.py` ⇒ **CI 的 Linux 全量档真跑**
（上游缺席即 **skip** · 沿用 B5F2 的「缺席即 skip」纪律）。
⚠️ **载体 B 的两侧写法不同** ⇒ 用探针的 `nodes` / `nodes_upstream` **分裂字段**表达
（既有机制 · B12F1 已用）⇒ **MUST NOT** 为本 feature 另造一套探针框架。

---

## §4 实测基线（**13 组** · **E-1…E-13** · E-1…E-11 为 2026-11-14 本机实跑；E-12 / E-13 为 2026-12-04 delta 实测）

| # | 探针 | 关键输出 |
|---|---|---|
| **E-1** | 条件边返回两个 `Send` | 目标**被调用 2 次** · 入参 `{"n":1}` / `{"n":2}` |
| **E-2** | `Command(goto=[Send])` + 静态边 | worker **被调用 2 次**：`{'n': 1}` + `{'messages': [], 'items': []}` |
| **E-3** | arg = 完整状态 | worker 只看到 `{'messages': ['a'], 'items': [9], 'n': 1}` |
| **E-4** | arg = `{"n": 1}` | worker 只看到 `['n']` |
| **E-5** | 目标不存在 | `Ignoring unknown node name nope in pending sends` · 流程**照跑完** |
| **E-6** | 两个 `Send` 各 sleep 0.3s | 总耗时 **0.308s** |
| **E-7** | 节点返回 `list[Send]` | `InvalidUpdateError: Expected dict, got [Send(...), Send(...)]` |
| **E-8** | `Command(goto=[Send, Send], update={...})` | `{'messages': ['from-fan', 'w1', 'w2']}` |
| **E-9** | `Command.goto` 的注解 | `Send \| Sequence[Send \| N] \| N` |
| **E-10** | arg = `"not-a-dict"` | 目标**逐字**收到 `"not-a-dict"` |
| **E-11** | 两个产生者 · 目标乱序 · 完成顺序颠倒 | 10 次运行最终归约值恒为 `['w1','w2','w3','w4']` ⇒ **写入顺序确定**（产生者序 + `Send` 序）· `_algo.py:253-256` |
| **E-12** | `Command(goto=[Send("worker", {"n":1}, timeout=1.5), Send("worker", {"n":2})])` 的 PUSH 任务（2026-12-04） | 第一条 `timeout == TimeoutPolicy(run_timeout=1.5)`，第二条 `timeout is None` ⇒ `Send.timeout` **逐任务携带**；同步节点 + timeout 执行时上游抛 `ValueError: Node timeouts are only supported for async nodes…`（执行面归 **B29F1 / GAP-1**） |
| **E-13** | 上述 PUSH 任务的路径 / 序号（2026-12-04） | `PregelExecutableTask.path == ("__pregel_push", 0, False)` / `("__pregel_push", 1, False)` ⇒ `idx` = 载荷内 `Send` 序号（与 `send_index` 的 0 起口径一致）；`id` 为上游内部 UUID / 哈希，不是 `superstep:TaskId`（freegraph 的 I-EXPORT-4 是独立口径） |

⇒ 复核方法与脚本说明见 [../research.md](../research.md) §1 / §5（**探针不进仓库**）。

---

## §5 上游的**保留**机制名（freegraph **不**采用 · 仅登记）

| 上游机制 | 上游落点 | freegraph 的处置 |
|---|---|---|
| `TASKS` 通道（`Send` 的暂存通道） | `pregel/main.py:809`（`Topic(Send, accumulate=False)`）· `pregel/_algo.py:967-985` | **不引入** ⇒ freegraph 用**调度状态的一个字段**承载（更简单 · 无通道层）⇒ 机制差异 · **结构差异（非行为偏离）** · 已登记于 data-model §3 |
| `PUSH` 任务路径（`("__pregel_push", idx)`） | `pregel/_algo.py:964-986` | **不引入** ⇒ freegraph 的 fan-out 任务**不进**路径体系 ⇒ 同上 |
| `PUSH_TRIGGER` | `pregel/_algo.py:516` · `:986` | **不引入** ⇒ freegraph 的触发源**恒为边**（B7F1 的上游对齐 P1-0-2）⇒ 同上 |

---

## §6 取证纪律

1. **换上游版本 ⇒ MUST 重新核实全部行号**（宪法原则 VIII · FR-015）⇒ 清单见
   [../research.md](../research.md) §5。
2. **行为断言 MUST 有实测支撑** ⇒ 本文件的每条 **E** 都是**本机实跑**产物（探针**不进仓库**）。
3. **对照表与偏离登记的标注 MUST 逐字一致**（宪法 v1.12.0）⇒ 本文件 §1 的 **SAME / STRICTER / DIFF**
   与 spec 的偏离登记 **X-1 / X-3 / X-6** **逐字对应**（**X-2 / X-4 已消解** · **X-5 已关闭** · 2026-12-04）。
