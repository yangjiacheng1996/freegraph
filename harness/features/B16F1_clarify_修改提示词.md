# B16F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B16F1 spec（`update_state` + 时间旅行回放 · **核心已交付**——
> 线性重放 + 分叉（`invoke(None, snapshot.config)`）+ branch anchor + C6 归约合并 ·
> tasks 57/57 `[X]` · `harness/verification/B16F1/`（acceptance.py +
> manual-verification.md）在案 · **spec Status = "Draft" 已过期** · FR-001…FR-026 ·
> SC-001…SC-018 · 裁定 1…10 · Upstream Parity P-01…P-23 · X-01…X-08 ·
> 文末已有「B2F1 增量承接」节（2026-12-04 · :920-939 · 本增量余量的规范来源））做
> 「**`update_state(task_id=)` 行为 + `bulk_update_state` / `StateUpdate` ·
> 裁定 9「v1 能力边界」按 v1 圆满总纲重裁 · L-2 `run_id` 运行期填充**」的**增量修订**
> （COMPAT 串行步 14 · B2F1 FR-204 余量落地）。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B16F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b16f1-update-state-time-travel` 结尾。
> `.specify/feature.json` 已切到 B16F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B16F1（`update_state` + 时间旅行回放 · 核心已交付 · 前置 B15F1 / B14F1 /
B10F1 / B13F1 / B7F3 等 · 后继按 COMPAT 串行步 = 步 15 B35F1）** 的现有 spec 做
一次**增量修订**：把 **`update_state(task_id=)` 的行为实现**、**`bulk_update_state` /
`StateUpdate` 载体**（COMPAT 串行步 14 · B2F1 FR-204 的「新参数行为 → B16F1」·
spec 文末「B2F1 增量承接」节 :920-939 是其规范来源），并把**裁定 9「v1 的能力边界」
逐条按 v1 圆满总纲重裁**（旧 spec 把 `task_id` / `values=None+END` / fresh-thread /
并行多分支等标注「留待 v2」——与发起者总纲①「v1 对齐上游全部 runtime 能力 ·
不允许留给后续 v2」直接冲突），同时处置 **L-2 `run_id` 运行期填充**（COMPAT :197
登记 owner = B16F1）。依据：

- **`COMPAT.md`**：:48（B16F1 行：「`update_state(task_id=)`；`bulk_update_state` /
  `StateUpdate`；分叉 / 回放全对齐 · 锚点 `pregel/main.py:2515,1590`」）· :99（串行步
  14：「`update_state(task_id=)`；`bulk_update_state` · 前置 = 步 10 B15F1 ✅」）·
  :31（B2F1 行：余量「新参数行为 → B8F2（✅）/ B15F1（+B27F1）/ **B16F1**」）·
  :178（机读段 `CompiledGraph` 行：「`update_state` 无 `task_id` / 时间旅行线性重放 =
  **v1 能力边界**（非『更严』· B16F1）」+「`update_state` 的 `task_id` **v1 能力边界
  仍在**（行为归 B16F1），失败信号由裸 `TypeError` 升级为显式失败」）· :197
  （`ExecutionInfo` 行：「`run_id` 恒 `None`（**L-2 → B16F1**）」）· :144（覆盖表
  「B16F1 → B34F1」）· :47（B15F1 行：「`run_id` 运行期填充 → **B16F1**（不销）」）。
- **`specs/b16f1-update-state-time-travel/spec.md` 「B2F1 增量承接」节（:920-939）**
  ——本轮余量的权威清单：① **`update_state(task_id=...)` 的行为实现**（协议签名已由
  B2F1 增量冻结 · additive 关键字参数 `task_id: str | None = None`）；配套
  **`bulk_update_state`** 与 **`StateUpdate`** 载体（上游同款委托：`update_state` ≡
  `bulk_update_state(config, [[StateUpdate(values, as_node, task_id)]])`）；
  ② 现状：运行期传非 `None` 的 `task_id` **显式 `NotImplementedError`**（消息指向
  B16F1）——落地时以真实行为**替换**该守卫；③ 若 `StateUpdate` 等需要**新公开
  符号** ⇒ 由本 feature 自担「破符号冻结面 + 发起者追认」；验收判据 = 按 `task_id`
  精确写入（多任务同轮时不串写）+ 分叉 / 回放对齐上游同款委托语义 + 既有
  「v1 能力边界」测试的 `task_id` 断言随实现落地**再次更新**（显式失败 → 真实行为 ·
  拆分而不删）。
- **上游锚点（`langgraph 1.2.11` · `.venv` 实测 · 2026-12-11 · 行号以 clarify 轮
  重核为准）**：
  - `pregel/main.py:2515`：`Pregel.update_state(config, values: dict|Any|None,
    as_node=None, task_id=None) -> RunnableConfig`（`task_id` 在位 · 与 B2F1 冻结
    签名一致）；
  - `pregel/main.py:1590`：`Pregel.bulk_update_state(config, supersteps:
    Sequence[Sequence[StateUpdate]]) -> RunnableConfig`——**多 superstep 批量更新**
    （外层 = superstep 序列 · 内层 = 同轮任务列表）；**实测在用户面
    `CompiledStateGraph` 上是公开方法**（`hasattr(app, "bulk_update_state") == True`）；
  - `langgraph/types.py:631`：`StateUpdate` = **`NamedTuple`**（三字段
    `values: dict|None` / `as_node: str|None = None` / `task_id: str|None = None`）；
  - **行为探针（2026-12-11 实测 · clarify 轮 MUST 复跑并入 spec）**：
    ① `update_state(cfg, None, as_node=END)` ⇒ **成功**——产生新 checkpoint
    （`metadata.source='update'` · `tasks=()` · 历史不rollback）；
    ② **fresh-thread** `update_state({"thread_id": <新>}, {...})` ⇒ **成功**——
    直接初始化新 thread 的状态（无需先 `invoke`）；
    ③ `bulk_update_state(cfg, [[StateUpdate({...}, "node")]])` 单 superstep 委托
    ⇒ 生效（与 `update_state` 同款语义）；
    ④ 上游 `Runtime` 对象**无直接 `.run_id` 属性**（实测 `AttributeError`）——
    `run_id` 的载体 = `ExecutionInfo` 字段（`langgraph/runtime.py:27-52` 七字段
    同名 · COMPAT :197）⇒ **上游 `run_id` 进入执行现场的链路（contextvar / config
    传递 / 何帧填充）clarify 轮 MUST 实测**——这是 L-2 的接线对象；
  - 官方文档：`harness/docs/oss/python/langgraph/use-time-travel.md`（:7-14 fork
    定义 · :78-99 fork = `update_state` on prior checkpoint + `invoke(None)` ·
    :84「不回滚 thread · 原历史完整」· :104-110 `as_node` 推断 + 并行分支歧义 ⇒
    `InvalidUpdateError` · :167-197 中断间分叉改答案）。
- **freegraph 现状（实测 · 2026-12-11）**：
  - `src/freegraph/_stategraph.py:1219-1246`：`update_state` 已带 `task_id` 参数
    （B2F1 冻结）；传非 `None` ⇒ 显式 `NotImplementedError`（消息点名 owner: B16F1 ·
    「task_id 精确写入 + bulk_update_state / StateUpdate」）⇒ 本轮以真实行为
    **替换**该守卫；
  - `values=None` ⇒ `TypeError`；fresh-thread `update_state` ⇒ `ValueError`
    （裁定 2 / FR-005「起点不存在即失败」）；`bulk_update_state` / `StateUpdate`
    **不存在**；
  - `tests/facade/test_b16f1_update_state.py:209` `test_v1_capability_boundaries`
    断言上述全部边界（含 `get_state_tree` / `get_branches` / `aupdate_state`
    不存在）⇒ 边界重裁后对应断言**翻转**（拆分而不删）；
  - `src/freegraph/contracts/runtime.py:87`：`ExecutionInfo.run_id: str | None =
    None` **恒 `None`**（L-2 · B7F3 轮登记「`run_id` 恒 `None` → B16F1」）；
    `Runtime.execution_info` 访问器已在（B7F3）；
  - `run_id` 在 **stream 层已存在**（B8F2：四键信封带 `run_id` / `thread_id` ·
    `_STREAM_RUN_ID` contextvar · 导出链 V23 已用）——**L-2 缺的是节点侧
    `ExecutionInfo.run_id` 的填充与 `delete_for_runs` 的真实数据**（两处 `run_id`
    来源是否同一 · clarify 轮 MUST 实测说明）；
  - `harness/verification/B16F1/`（acceptance.py + manual-verification.md）在案。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就必须对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；并且**永远跟踪**上游与
   同类图框架——若本项目完结后发现更优秀的 runtime 设计，应积极更新本项目。
   治理机制 = 宪法原则 XI「上游版本变化重新核实」+ 原则 XII「最优设计优先 ·
   破冻结面三条」+ COMPAT 维护规则——**机制已在，照章执行**。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**（B22F1 已交付）；
   ② **运行时事件流数据可导出**，能加载到第三方平台（如 **LangFuse**）；③ 图框架
   **不亲自实现交互式调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，让后续
   开发者基于图框架开发出自己的 IDE / RPA 工具。一句话：**数据可导出、可被调用**，
   图框架就算圆满。
3. **B16F1 在其中的位置**：时间旅行 = 「可回放 / 可审计」runtime 能力的收口——
   ① `update_state(task_id=)` + `bulk_update_state` = 上游**并行任务修正**的
   runtime 原语（RPA 场景「审批节点改单值再续跑」的直接支撑）；② fork / replay
   （已交付）+ 本轮边界重裁 = 「回到任意一步、改一个值、重跑」的**完整闭环**；
   ③ L-2 `run_id` 填充 = trace 侧与执行现场的**可关联性**（「数据可导出」的
   join 键之一 · 与 B8F2 导出链同轴）。**参考**
   `harness/reports/图框架的行业定位.md`（§1.2 痛点五「可回放 / 可观测」·
   §2.1 可视化三层之 L2「运行时可视化」· §4.2 RPA 增益 4「回放 / 时间旅行 / 审计」
   ——本轮定位的论据）。⚠️ 该报告的旧定位已被 **COMPAT.md 的 v1 圆满清单**
   （2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 + 发起者本定义为准；报告仅取
   分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：:48（B16F1 行）· :99（串行步 14）· :31（B2F1 行余量分派）·
   :178（机读段 `CompiledGraph` 行 · 「显式失败指向 owner」现行为契约 + 「v1 能力
   边界」措辞）· :197（`ExecutionInfo` 行 · L-2 登记）· :144（覆盖表 B16F1 →
   B34F1）· :47（B15F1 行「run_id 运行期填充 → B16F1 不销」）· v1 圆满清单 ·
   机读段（`CompiledGraph.<method>` 行名口径）。
2. `specs/b16f1-update-state-time-travel/spec.md` **全文**——尤其：「B2F1 增量
   承接」节（:920-939 · 本轮权威清单）· **裁定 9「v1 的能力边界」（:287-301 ·
   本轮重裁对象 · 八行边界表逐条）**· 裁定 1（签名冻结）/ 裁定 2（基准定位）/
   裁定 5（重放入口）/ 裁定 8（失败信号）/ 裁定 10（branch anchor）· FR-005
   （起点不存在即失败——**与 fresh-thread 重裁直接冲突的既有判据**）· FR-019
   （MUST NOT 清单——本轮部分兑现）· Upstream Parity **P-17**（task_id / None+END /
   fresh-thread 三合一能力边界）/ **P-22**（并发多分支）/ P-01（返回载体）·
   X-06（终态 replay 上游缺陷登记）· 下游承接 :895-918（D 域 + 接线状态表）·
   **Status = "Draft" 已过期**（§4.1）。
3. `specs/b16f1-update-state-time-travel/contracts/`（**四份**：`update-state-contract.md`
   · `time-travel-contract.md` · `put-parent-contract.md` · `upstream-parity.md`）
   ——三态标注**双份维护**（spec 的 Parity 表与 contracts/upstream-parity.md 修订时
   必须双侧同改）。
4. `specs/b2f1-contracts-protocols/spec.md` 的 `## 2026-12-04 B2F1 v1.0 契约完整性
   （增量）` 节（**FR-204 规范来源** · 下游承接登记表 · research D-27）+
   `contracts/public-api.md` §1.1（`update_state(task_id=)` 冻结签名原文 ·
   「仍为显式失败」现文）——「签名冻结 + 行为归 B16F1」的转承原文。
5. `specs/b14f1-checkpoint-protocol/` 与 `specs/b15f1-sqlite-saver/` 的 spec 增量节
   中 **L-2 登记行**（「`run_id` 运行期填充 → B16F1（不销）」原文 ·
   `delete_for_runs` 真实数据受益面）。
6. `specs/b7f3-invoke-full-state/spec.md`：`_EXECUTION_INFO` contextvar（DD-16 载体
   映射）· 「`run_id` 恒 `None` → B16F1」登记原文 · `Runtime` / `ExecutionInfo`
   七字段（裁定 17-21）。
7. `harness/verification/B16F1/`（acceptance.py + manual-verification.md）——确认
   **已交付部分的验收边界**（线性重放 / 分叉 / anchor / C6 合并 / context 不持久化）；
   本轮增量是**新的追认议题**（见 §6 Q5 关联与 §7.6）。
8. `harness/features/B8F2_clarify_修改提示词.md` +
   `harness/features/B8F3_clarify_修改提示词.md`：**模板先例**（本轮提示词的结构 /
   纪律口径与其一致；B8F2 增量轮 2026-12-10 刚走完「clarify → plan → tasks → TDD
   实现 → 签署 → CI 全绿（#88 7/7）」全流程，可作流程参照）。
9. `harness/features/B16F1_update_state与时间旅行.md`：初稿提示词——只作**历史
   事实**，MUST NOT 作为本轮交付要求（与 spec 冲突处以 spec 为准）。
10. `harness/reports/图框架的行业定位.md`（§1.2 / §2.1 / §2.2 / §4.2 · 分析框架 ·
    注意旧定位已被 COMPAT v1 清单取代）。
11. 上游锚点重核（`.venv` · `langgraph 1.2.11`）：`pregel/main.py:2515`
    （update_state）· `:1590`（bulk_update_state）· `:1668-1730`（values=None+END ·
    spec P-17 引）· `:1650-1666`（fresh-thread `saved is None` 分支 · P-17 引）·
    `types.py:631`（StateUpdate）· `langgraph/runtime.py:27-52`（ExecutionInfo 七
    字段）。**clarify 轮 MUST 重核行号与语义 + 复跑四项行为探针**（§1 上游锚点节 ·
    宪法原则 XI）：① task_id 并行场景（多任务同轮不串写）；② values=None+END；
    ③ fresh-thread 初始化；④ bulk 多 superstep + 上游 `run_id` 填充链路。
12. 现行代码：`src/freegraph/_stategraph.py:1219-1246`（update_state + 守卫）·
    `src/freegraph/contracts/protocols.py:400`（update_state 冻结签名）·
    `src/freegraph/contracts/runtime.py:63-139`（ExecutionInfo.run_id 恒 None ·
    Runtime.execution_info）· `src/freegraph/runtime/_stream.py`（`_STREAM_RUN_ID` ·
    L-2 接线参照）· `src/freegraph/persistence/`（`delete_for_runs` · L-2 受益面 ·
    MemorySaver / SqliteSaver）· `src/freegraph/runtime/superstep.py`
    （`_EXECUTION_INFO` 绑定帧 · B7F3 DD-16）。

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

1. **spec Status 行 = "Draft" 已过期**：核心已交付（tasks 57/57 `[X]` ·
   `harness/verification/B16F1/` 记录在案）⇒ 本轮 MUST 把 Status 更新为
   「已交付 + 增量修订中」（或仓库现行等价口径）。
2. **裁定 9「v1 的能力边界」八行表与发起者总纲①正面冲突**——本轮重裁对象。
   逐行现状（2026-12-11 实测）：① `task_id` 不暴露 ⇒ **已承诺本轮**（B2F1 FR-204 ·
   COMPAT 步 14）；② `values=None+END` 不支持（`TypeError`）⇒ **上游实测成功**；
   ③ fresh-thread 不支持（`ValueError` · 依据 = FR-005「起点不存在即失败」）⇒
   **上游实测成功**；④ `input_channels` 省略 `as_node` 兜底不提供（v1 无 input
   channel · research D-03）；⑤ `stream()` 回放不支持（「B8F2 stream v1 不读
   saver」——⚠️ 该理由基于 B8F2 增量前旧口径，clarify 轮 MUST 重读）；⑥ 分支树 /
   多分支枚举 API 不提供（上游也无独立 API）；⑦ async `aupdate_state` 不提供
   （→ B30F1 · owner 不变但按总纲①须在 v1 串行内交付）；⑧ Store / Postgres 不提供
   （Store → B31F1 · Postgres 属第三方 saver 包面）。⇒ 每行 MUST 重裁并写明处置
   （实现 / 保留 + 理由 / owner 转承）——**决策点 Q3 / Q4**。
3. **FR-005「起点不存在即失败」是既有冻结判据**：若 Q3 重裁为「fresh-thread
   初始化实现」⇒ 这是对既有判据的**翻转**——MUST 走「破冻结面三条」（冻结断言
   实测化清单 + 基线绿 + 发起者追认），**MUST NOT** 以「判据放宽」名义静默改写
   （宪法 v1.11.0 教训）；冻结断言清单至少含
   `tests/facade/test_b16f1_update_state.py::test_v1_capability_boundaries` +
   `test_update_state_requires_saver_and_existing_base`。
4. **「破 23 符号冻结面」措辞已过期**（spec :934 · B2F1 承接节原文）：现行口径 =
   门面 **10** / 契约层 **30** / runtime **32** / compiled 持有面 **12 键** /
   COMPAT 机读段 **36 行** / `CompiledGraph` 方法集 **7**（2026-12-11 B8F2 增量后
   实测）。且本轮 `StateUpdate`（若公开 · Q2 关联）与 `bulk_update_state` 入方法集
   （若 Q2 = A）是**真正的公开符号 / 方法新增** ⇒ 符号计数**会变**，clarify 轮
   MUST 重数、列进破面清单并升级问发起者（追认包 · §6 关联）。
5. **B2F1 FR-204「非缺省值显式 `NotImplementedError`」是现行有效契约**
   （COMPAT :178 机读段行 + B2F1 `public-api.md` §1.1「仍为显式失败」行 +
   `_stategraph.py` 守卫消息）⇒ 落地真实行为 = 「**兑现**已冻结签名的行为位」
   （签名不破——参数早已在），但**契约文字行**（COMPAT :178 / B2F1 public-api
   §1.1 / B16F1 spec 裁定 9 相关行）MUST 同批销账注记；是否另构成追认包 ⇒
   随 Q1 / 追认包议题一并裁定。
6. **`task_id` 的类型口径差异**：上游 `task_id: str`；freegraph `TaskId = int`
   （COMPAT :197 `ExecutionInfo` 行已登记「类型适配 = 载体驱动」）而 B2F1 冻结的
   `update_state` 签名是 `task_id: str | None = None`（对齐上游）⇒ **写入目标
   （`PregelTask.id` · int）与入参（str）的映射口径**是本轮必须实测钉死的语义点
   （上游 `task_id` 如何匹配到 pending task · clarify 轮实测 + 写入 spec）。
7. **差分场景编号续接**：本 spec 核心轮自有差分用了 D-01…D-0x（早期口径）；
   **全局差分编号已占用至 D-163**（D-121…D-136 = B8F2 核心 · D-137…D-144 = B8F3
   核心 · D-145…D-152 = B7F3 增量 · D-153…D-157 = B8F3 增量 · D-158…D-163 = B8F2
   增量）⇒ B16F1 增量 MUST 从 **D-164…** 续接（MUST NOT 复用已占用 / 已作废编号 ·
   C25 教训）。
8. **本 spec 编号域续接**（2026-12-11 实测现值）：FR → **FR-027…** · SC →
   **SC-019…** · 裁定 → **裁定 11…** · X → **X-09…**（本 spec 域现最大 X-08 ·
   注意 X 编号域 per-spec）· Parity P → **P-24…**（现最大 P-23）· 下游承接 D 域
   以本 spec 现值续接（:895-918 接线表实测 · clarify 轮先厘清「下游承接 D-0x」与
   「差分 D-1xx」两域归属再续）· T 域：本 spec 现**无** T 项 ⇒ 本轮追认包从
   **T-1（本 spec 自有域）**起（B8F3 先例：T 编号 per-spec）。
9. **上游版本注记**：`langgraph 1.2.11` 不变；`langchain-core` 已漂移
   **1.7.6 → 1.9.1**（B8F3 / B8F2 轮注记同款）——本轮若涉 checkpoint 序列化面
   （`delete_for_runs` / L-2）MUST 重核 langgraph-checkpoint 侧行为并在 spec 注记。
10. **L-2 与 B8F2 导出链的 `run_id` 是两处**：stream 层 `run_id`（四键信封 ·
    `_STREAM_RUN_ID` · per-call 生成）已存在且导出链 V23 已消费；L-2 缺的是
    **节点侧 `ExecutionInfo.run_id`**（恒 None）与 **`delete_for_runs` 的真实
    数据**（saver 侧 run_id 持久化）⇒ clarify 轮 MUST 实测说明三者的同源 / 异步
    关系并钉死接线方案（否则「同一 run 的事件流可 join 到 trace 与快照」不成立）。

### 5. B16F1 本次要覆盖的改动面（增量修订范围）

1. **`update_state(task_id=)` 行为**（FR-204 兑现 · 本轮核心）：
   - 按 `task_id` **精确写入**目标 pending task（多任务同轮不串写）· 委托语义与
     上游同款（`update_state` ≡ `bulk_update_state(config, [[StateUpdate(...)]])`）；
   - `task_id` 入参（str）与 `PregelTask.id`（freegraph TaskId = int）的映射口径
     钉死（§4.6）；未知 / 已完成 task_id 的失败信号对齐上游（裁定 8 家族内）；
   - `_stategraph.py:1241-1246` 守卫以真实行为替换（拆分而不删）；
   - `test_v1_capability_boundaries` 的 `task_id` 断言翻转（显式失败 → 真实行为）。
2. **`bulk_update_state` + `StateUpdate`**（形态 = 决策点 Q2）：
   - `StateUpdate` = 上游同款 `NamedTuple(values, as_node, task_id)`（若公开 ⇒
     契约层 30 → 31 · G7 清单驱动 · 破面 + 追认）；
   - `bulk_update_state(config, supersteps)` 的 superstep 深度 = 决策点 Q4；
   - 若入 `CompiledGraph` 方法集 ⇒ 7 → 8（协议 + 机读段 + 守卫断言同批）。
3. **裁定 9 边界重裁**（八行逐条 · 决策点 Q3 / Q4）：
   - `values=None + as_node=END`（清空任务）与 fresh-thread 初始化——若实现 ⇒
     FR-005 / 裁定 2 相关判据翻转走「破冻结面三条」+ 对应测试翻转；
   - 保留项（分支树 / stream 回放重读 / input_channels 兜底 / async / Store /
     Postgres）MUST 逐行写明处置 + 理由 + owner（登记不实现节）。
4. **L-2 `run_id` 运行期填充**（范围 = 决策点 Q5）：
   - `ExecutionInfo.run_id` 由恒 `None` 升真实值（`_EXECUTION_INFO` 绑定帧接线 ·
     B7F3 DD-16 载体映射不变）；
   - `delete_for_runs` 真实数据（saver 侧 run_id 持久化——MemorySaver / SqliteSaver
     两侧同批）；
   - 与 stream 层 `run_id` 的同源关系写明（§4.10）。
5. **契约 / 文档销账同批**：COMPAT :48 / :99 / :178（「显式失败」「v1 能力边界」
   措辞）· B2F1 `public-api.md` §1.1「仍为显式失败」行 · B16F1 spec Status /
   裁定 9 / FR-019 / P-17 / P-22 · `harness/verification/B16F1/acceptance.py`
   同批新增判据（task_id 精确写入 / 边界重裁项 / L-2 · 既有项逐字不变）。
6. **差分场景 D-164…**：task_id 并行写入 / values=None+END / fresh-thread /
   bulk 委托 / L-2 run_id 对齐（判词分布小结同步 · 上游缺席即 skip 纪律照旧）。

### 6. 必须先问我的决策点（最多 5 个）

> 提问时给出推荐选项，语言中文。

#### Q1. 范围：三件是否同批落地？

`update_state(task_id=)` 行为 + `bulk_update_state` / `StateUpdate` + 裁定 9 边界
重裁（含 L-2 视 Q5）是否一轮做完？

- **A（推荐）**：**同批**——三件同属「时间旅行 + 并行修正」一个闭环（B2F1 承接节
  原文即捆绑表述）；L-2 视 Q5 决定同批或拆分。
- B：拆两轮（先 task_id+bulk · 后边界重裁）——闭环拉长 · 边界测试两次翻转，仅作
  兜底选项。

#### Q2. `bulk_update_state` / `StateUpdate` 的形态与公开面？

上游 `bulk_update_state` 是 `CompiledStateGraph` 公开方法（实测）；`StateUpdate`
是 `langgraph.types` 公开 `NamedTuple`。

- **A（推荐）**：**上游同款全量**——`bulk_update_state` 入 `CompiledGraph` 方法集
  （7 → 8 · 协议 + 机读段 + 守卫同批）+ `StateUpdate` 入契约层公开面（30 → 31）
  ——「可被调用」的 SDK 面（总纲②）+ 上游同名同签名（原则 XII）；破面走追认包。
- B：`StateUpdate` 公开、`bulk_update_state` 不做方法（模块级函数或不做）——
  与上游形态 DIFF · 仅作兜底。
- C：两者都不公开（`update_state(task_id=)` 内部实现）——最小破面，但与上游
  「数据可被调用」相悖，仅作兜底。

#### Q3. 裁定 9 边界重裁的深度（`values=None+END` / fresh-thread）？

上游两形态实测均可用（§1 探针①②）；旧 spec 标「留待 v2」与总纲①冲突；但
fresh-thread 实现 = 翻转 FR-005「起点不存在即失败」既有判据（破冻结面三条流程）。

- **A（推荐）**：**两形态都实现**——总纲①「不允许留给 v2」；FR-005 / 裁定 2 相关
  判据按「破冻结面三条」翻转（冻结断言实测化 + 基线绿 + 追认包）；边界测试翻转
  拆分而不删；其余保留行（分支树 / stream 回放 / input_channels / async / Store /
  Postgres）逐行登记处置。
- B：只实现 `values=None+END`、fresh-thread 保留——判据翻转动线最小，但「半对齐」
  状态本身是新的能力边界（与总纲①仍有张力），仅作兜底。
- C：全部保留（只兑现 task_id）——直接违反总纲①，MUST NOT 选。

#### Q4. `bulk_update_state` 的 superstep 深度（并行 / 多分支对齐度）？

上游 `supersteps: Sequence[Sequence[StateUpdate]]` 原生支持跨 superstep 批量；
freegraph L2 并发已交付（B12F1）但「跨 superstep 批量写入」调度面未验证。

- **A（推荐）**：clarify 轮**先实测**上游多 superstep 行为 + 评估 freegraph L2
  现状，再在 plan 轮定「全量对齐」vs「单 superstep + 多分支 DIFF 登记」——实测
  驱动，避免拍脑袋；spec 本轮只写判据框架 + 两种候选形态。
- B：直接全量对齐（风险：L2 调度不支持多分支写入时实现轮返工）。
- C：直接单 superstep + DIFF 登记（可能低估对齐度 · P-22 判词提前定死）。

#### Q5. L-2 `run_id` 运行期填充是否同批？

COMPAT :197 / B15F1 :47 均登记 owner = B16F1；改动面 = `_EXECUTION_INFO` 接线 +
saver 两侧持久化 + `delete_for_runs` 真实数据。

- **A（推荐）**：**同批**——L-2 是「数据可导出」join 键的收口（与 B8F2 导出链
  同轴）且改动面可控；三处 `run_id`（stream 层 / ExecutionInfo / saver 持久化）
  的同源关系一轮钉死。
- B：拆分到 B16F1 后续小增量（B16F1 主轮只做 task_id + bulk + 边界重裁）——
  闭环更小，但 L-2 承接登记要再挂一棒。

### 7. 修改 spec 的硬性要求

1. **拆分而不删**（原则 VIII）：所有被翻转 / 兑现的旧文字（spec 裁定 9 表 /
   FR-019 / P-17 / P-22 · COMPAT :178 机读行与 :48 行 · B2F1 public-api §1.1
   「仍为显式失败」行 · Status 行）**原文保留** + 追加「增量修订（日期）：由
   FR-204 兑现 / Q# 裁定 ⇒ 见 FR-027…」式注记；历史事实 MUST NOT 重写。
2. **三态标注一致**：spec 的 Upstream Parity 表与
   `contracts/upstream-parity.md` 是**双份维护**——任何判词（SAME / STRICTER /
   DIFF）变更 MUST 双侧同改、逐字一致；上游锚点 MUST 带 `路径:行号` 且 clarify 轮
   重核（版本 `langgraph 1.2.11` + `langchain-core 1.9.1` 漂移注记）。
3. **判据只可更严不可放宽**：已交付核心的既有判据（线性重放 no-op / branch
   anchor / C6 归约合并 / context 不持久化 / `values` MUST 是 Mapping 的失败信号
   家族 / 57 任务验收面）**逐字不变**；本轮新增判据不得弱化任何既有断言。**例外
   通道**：Q3 若裁定翻转 FR-005 / 裁定 2 的「起点不存在即失败」——那不是「放宽」
   而是「对齐上游的判据翻转」，MUST 走破冻结面三条（冻结断言实测化清单 + 基线绿 +
   发起者追认）并登记 DIFF / 裁定编号，MUST NOT 静默改写。
4. **编号纪律**：FR / 裁定 / SC / D / X / P / T 一律**续接**本 spec 现行最大值
   （§4.7 / §4.8 · 差分从 **D-164…** 起——全局 D-121…D-163 已被占用）；MUST NOT
   复用已作废编号（C25 教训）；差分场景保持「判词分布」小结同步。
5. **上游优先**：每个新 FR 的语义点先对上游取证（task_id 并行实测 / values=None+END
   / fresh-thread / bulk 多 superstep / run_id 填充链路 · **实测优先于文档与旧
   注记**）；上游没有答案的才进 §6 决策点。
6. **冻结面盘点（现行口径 · clarify 轮重核）**：门面 **10** / 契约层 **30** /
   runtime **32** / compiled 持有面 **12 键** / COMPAT 机读段 **36 行** /
   `CompiledGraph` 方法集 **7**——⚠️ 本轮 `StateUpdate` 公开（视 Q2）与
   `bulk_update_state` 入方法集（视 Q2）= **符号 / 方法计数预期变化** ⇒ MUST
   重数、逐项列入破面清单（追认包 · 本 spec T 域从 T-1 起）；持有面 12 键若因
   新方法 / 新属性变化 MUST 同批注记。
7. **承接义务三条同批登记**：① 冻结断言扫描清单（沙箱实测 · `task_id` 守卫
   `NotImplementedError` 断言 · `test_v1_capability_boundaries` /
   `test_update_state_requires_saver_and_existing_base` · facade 快照面重核 ·
   `harness/verification/B16F1/acceptance.py` · COMPAT :178 机读行 · B2F1
   public-api §1.1）② `harness/verification/B16F1/acceptance.py` 同批同步义务
   ③ 现行口径重读结果（含符号计数变化）。
8. **登记不实现**：async 家族（`aupdate_state` 等 → B30F1 · COMPAT 串行步 29）·
   子图运行期（B27F1）· `get_state(subgraphs=)`（B15F1+B27F1）· SDK / RPA
   产品化（B34F1）· OTLP / LangFuse 对接（B35F1 = 串行步 15 后继）· Store
   （B31F1）——Out of Scope 节按现状保留 + 追加本轮新 Out of Scope（含 Q3 / Q4
   重裁后的保留行）。

### 8. 完成标准

- B16F1 spec 不再包含与本轮冲突的「现行」`NotImplementedError` / 「留待 v2」/
  「能力边界」表述（裁定 9 表 / FR-019 / Status / COMPAT :178 相关句全部有修订
  注记且指向新 FR）；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **上游完整性**：`update_state(task_id=)` / `bulk_update_state` 多 superstep /
  `StateUpdate` NamedTuple / `values=None+END` / fresh-thread 初始化 / 上游
  `run_id` 填充链路逐条有上游锚点（`langgraph 1.2.11` + `路径:行号` · clarify 轮
  重核 + 实测）；**没有「留给 v2」的 runtime 项**（总纲①——保留行 MUST 逐行写明
  「上游有无对应 + owner + 为何不属 v1 runtime 缺口」）；
- **P-17 / P-22 等旧判词按实测重读**且 spec 与 `contracts/upstream-parity.md`
  双侧逐字一致；新增差分场景 **D-164…** 判词分布小结同步；
- **既有行为零回归**的判据写明：线性重放 / 分叉 / branch anchor / C6 合并 /
  context 不持久化 / `task_id=None` 缺省路径的全部可观察行为逐字不变（57 任务
  验收面 + `harness/verification/B16F1/acceptance.py` 既有项）；
- **破冻结面 / 兑现面清单 + 追认包**列出（本 spec T 域 T-1… 续接 · Q2 / Q3 裁定
  形态 · 含符号 / 方法计数变化明细）；
- **编号续接表**（FR-027… / SC-019… / D-164… / X-09… / P-24… / 裁定 11…）与
  判词分布小结列出；
- 列出下一棒要更新的文件与 feature（plan / tasks / COMPAT :48 / :99 / :178 /
  B2F1 public-api §1.1 销账 / verification B16F1 acceptance.py / B30F1 + B34F1 +
  B35F1 承接注记）；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先
  更新 plan / tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec（含 `contracts/upstream-parity.md` 双侧
  同改）而不能改 plan / tasks / COMPAT，这是预期行为：本轮只把「要什么」定清楚；
  **plan / tasks / COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B16F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B16F1 是 COMPAT §4.1 的**第 14 步**（前置 = 第 10 步 **B15F1 ✅**
  2026-12-08 增量已交付 + 第 13 步 **B8F2 ✅** 2026-12-10 增量已交付（T-6…T-8 已
  签署 · CI #88 7/7 全绿））；后继按串行表 = 步 15 **B35F1**（OTLP 验证 · 真
  collector 实跑 + Langfuse / Phoenix / OpenLIT 对接）。
- 参考资料：`harness/reports/图框架的行业定位.md`（§1.2 痛点五可回放 / §2.1 三层 /
  §4.2 RPA 增益 4；**注意旧定位已被 COMPAT v1 清单取代**）·
  `harness/docs/oss/python/langgraph/use-time-travel.md`（fork 语义官方文档）·
  `COMPAT.md` 的 B16F1 / B2F1 / B15F1 / ExecutionInfo 行 · 机读段 · 覆盖表 :144。
- **承接义务（现行）**：① 破冻结面 / 兑现面的 feature MUST 同批扫描既有冻结断言；
  ② MUST 同批同步 `harness/verification/B16F1/acceptance.py`；③ 引用公开面按
  现行口径重读——门面 **10** / 契约层 **30** / runtime **32** / 持有面 **12 键** /
  机读段 **36** 行 / 方法集 **7**（本轮符号 / 方法计数**预期变化**——视 Q2）。
- **B16F1 增量的既有承接**：spec「B2F1 增量承接」节（:920-939）是规范来源——
  task_id 行为 + bulk_update_state / StateUpdate + 守卫替换 + 边界断言更新；
  B2F1 FR-204 的「显式失败指向 owner」文字行落地后 MUST 同批销账注记；L-2 的
  owner 登记见 COMPAT :197 / B15F1 COMPAT :47 / B7F3 spec。
- **流程参照**：B8F2 增量轮（2026-12-10 → 12-11）刚走完「clarify → analyze →
  plan → tasks → TDD 实现（红绿闭环）→ 人工验收签署 → 提交 push → CI 全绿
  （#88 7/7）」全流程——本轮照此推进。
- **敏感数据红线**：本轮任何提交 MUST NOT 含密钥 / token；`.env` / `.venv` 已被
  `.gitignore` 覆盖。