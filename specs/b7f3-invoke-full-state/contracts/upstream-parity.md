<!-- authority: yes -->

# 上游对照底稿（Upstream Parity）—— B7F3

**Feature**: `B7F3` · **Spec**: [../spec.md](../spec.md) · **契约**: [invoke-contract.md](./invoke-contract.md)
**上游版本**: `langgraph` **1.2.11** + `langchain-core` **1.7.6**（取证于 2026-11-16 ·
`.venv/lib/python3.11/site-packages/`）
**上游同款依据**: 宪法 v1.12.0 原则 XI「上游优先」· 原则 VIII「证据纪律」

> **纪律**：① 每条上游行为断言 MUST 带 **版本 + `路径:行号`**；② **行为**断言 MUST 有**实测**支撑
> （本底稿 §1 的 **E-1…E-11**）；③ 同一分叉在「上游对照」与「偏离登记」两处的标注 MUST
> **逐字一致**（原则 XI 末条）；④ 「上游有、freegraph v1 没有」= **能力尚未交付**
> ⇒ 走 Out of Scope / 下游承接，**MUST NOT** 记为偏离。

---

## 1. 实测台账（E-1…E-11）

| # | 夹具 | 观察（**逐字**） | 结论 |
|---|---|---|---|
| **E-1** | `invoke({"messages": []})` | `{'messages': ['x']}` | 上游**省略**无值 key ⇒ 键集 ≠ schema 全集 |
| **E-2** | 节点返回 `{"messages": ["x"], "nope": 1}` | **不抛错**、**无告警** | 上游**静默忽略**未知 key |
| **E-3** | `invoke({"messages": [], "bogus": 1})` | **不抛错** | 上游**静默忽略**未知输入 key（只 `logger.warning`） |
| **E-4** | 节点 `raise Boom("原始消息 payload")` | 上抛 `__main__.Boom` · 消息「原始消息 payload」· `args == ('原始消息 payload',)` | 上游**原类型 + 原消息**传播 |
| **E-5** | `invoke(out1)`（把返回值原样回喂） | 节点看到 `{'messages': ['x'], 'llm_calls': 1}` | 上游回喂**安全**（省略 ⇒ 不注入 `None`）⇒ 对照 freegraph ⇒ **回喂会注入 `None`** |
| **E-6** | `invoke({...}, {"bogus_key": 1, "recursion_limit": 5})` | **不抛错** | 上游**忽略**未知 config 键 |
| **E-7** | `invoke(None)`（无 checkpointer） | `langgraph.errors.EmptyInputError`「Received no input for `__start__`」 | 上游在**新会话** + `input=None` ⇒ **显式失败**；freegraph ⇒ **照常跑**（B10F1 FR-013 末行） |
| **E-8** | 源码 + 构造 | `LastValue` ⇒ `MISSING`；`BinaryOperatorAggregate` ⇒ `typ()` | ~~上游的「类型空值」**只作内部初值**，**从不出现在返回字典里**~~ ⚠️ **2026-12-09 部分订正（见 E-11 实跑实测）**：「从不出现在返回字典里」**仅对 `LastValue` 成立**；`BinaryOperatorAggregate` 的类型空值**会**出现在返回字典里（实测 `counter: 0`）⇒ 上游键集口径 = 「**稀疏在位 ⇒ 保留**」 |
| **E-11** | 实跑对拍（2026-12-09 修复轮补测 · `.venv` 的 `langgraph 1.2.11` 沙箱） | schema = `{messages: Annotated[list, operator.add], counter: Annotated[int, operator.add], plain: int}` · 节点只写 `messages` · `invoke({"messages": ["seed"]})`；对照：显式写 `{"messages": []}` 且节点不写 | 返回键集 = `['messages', 'counter']` · **`counter: 0`（未写的归约型 ⇒ 类型空值出现在返回字典）** · `plain` 被省略（未写的 LastValue/覆盖型）；对照实测：显式写入的 `messages: []` **仍在** ⇒ 上游键集口径 = 「**稀疏在位 ⇒ 保留（类型空值算有值）· 缺席 ⇒ 省略**」⇒ freegraph 翻转后实现 = 「稀疏视图按 schema key 投影（保序）」即逐字同款 ⇒ ⇒ 落点：定 **FR-111 归约型消歧条款**（spec 增量节 §4）+ **D-152** 判词（SAME）+ **订正 E-8** + 既有「未写归约型保留类型空值」用例翻转后**恒绿不改写**（不入 iR-2 范围） |
| **E-9** | 源码 | `main.py:3913-3957` ⇒ `values` 档取最后一个 chunk ⇒ `return latest` | 上游返回**最终状态**（非增量） |
| **E-10** | 源码 + 构造 | ① `invoke({"messages": ["seed"], "llm_calls": 0})`（schema 里 `messages` 在前）⇒ 返回键序 = **`['messages','llm_calls']`** ② 把 schema 顺序**反转**后再 invoke ⇒ `['llm_calls','messages']` ③ `add_edge(["a","b"], "c")` + `START→a` / `START→b` ⇒ 返回 `{'messages': ['seed','a','b','c'], 'llm_calls': 0}` | ① 上游按「**schema 声明顺序**」返回（**不是** `['llm_calls','messages']`）② 顺序随 schema 声明顺序走 ③ **多源汇合（屏障）**的目标写入出现在**所有**源之后（**上游同款** · **静态多源边** · **非**条件边路由）|

---

## 2. 上游对照表（P-01…P-14）

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 | 偏离 |
|---|---|---|---|---|---|---|
| **P-01** | `invoke` 的**方法名与入参形态** | `langgraph/pregel/main.py:3836-3838`（`input: InputT \| Command \| None`）· `:3839`（`config: RunnableConfig \| None = None`） | 同款：`input` 接受「状态字典 / `Command` / `None`」；`config` 为第二位置参数、缺省 `None` | SAME | 上游同款 ⇒ 原则 III 第 6 项 | — |
| **P-02** | 返回**完整状态**而非增量 | `main.py:3913-3944` · `:3946-3955`（`return latest`）· `pregel/_io.py:100-115` | 同款：最终状态（初始 + 全部新增） | SAME | 原则 XI 照抄 · 实测 E-9 | — |
| **P-03** ⚠️**【历史 · 2026-12-09 增量裁定 19 翻转 · 拆分而不删 · 翻转登记见 §5.2】** | 返回**键集** = **在位**的 output channel（口径 = **稀疏视图在位** · **E-11 实测**：未写归约型的类型空值**在**（`counter: 0`）· 未写 LastValue **缺席**被省略） | `pregel/_io.py:38-53`（`skip_empty=True` ⇒ `except EmptyChannelError: pass`）· `graph/state.py:127-131`（`output_channels` = output schema 的 key）· **实测 E-1 / E-5 / E-8 / E-11** | ~~返回**全部 schema key**（含从未写入者 ⇒ 覆盖型值 = `None` · 归约型保留类型空值 … 禁回喂禁令）~~ ⇒ **自 2026-12-09 起：同款省略**（FR-111 · 键集 = **稀疏视图在位** key 集 · schema 声明顺序 · 归约型类型空值**原样保留**（E-11）· 回喂安全） | ~~**STRICTER**~~ ⇒ **SAME**（2026-12-09） | 原理由（X-1）保留为历史；现行口径 = 原则 XI 照抄（E-11 实测定口径） | ~~**X-1**~~ ⇒ 已翻转（§5.2） |
| **P-04** | 节点返回**未知 key** | **实测 E-2**（静默忽略）· `langgraph/errors.py:90-99`（`InvalidUpdateError` **不由**该路径抛出） | 抛 `InvalidUpdateError` 且消息**点名**违规 key | **STRICTER** | 原则 XI「失败信号 MAY 更严」+ C6 红线 | **X-2** |
| **P-05** | 初始输入含**未知 key** | `pregel/_io.py:81-97`（只 `logger.warning`）· **实测 E-3** | 沿用 L2 既有口径 ⇒ `InvalidUpdateError` | **STRICTER** | 同上；行为源自 B7F1 FR-007 ⇒ 本 feature 只透传 | **X-3** |
| **P-06** | 节点抛**真异常** | **实测 E-4** | 同款：原始类型 + 原始消息；不包装 / 不吞掉 | SAME | 原则 XI 照抄 | — |
| **P-07** | **中断**的对外形态 | `main.py:3949-3954`（`{**latest, INTERRUPT: interrupts}`）· `_internal/_constants.py:9` · 值 = **list** | `{**state, "__interrupt__": interrupts}` · 值 = **tuple** | DIFF（仅值形态） | 已由 **B10F1** 登记并追认 ⇒ 只透传 | **X-4**（已登记） |
| **P-08** | `config` 的**载体类型** | `main.py:3839`（`RunnableConfig`） | `RunConfig \| Mapping[str, Any] \| None`（双形态） | DIFF（载体面 · 非更严） | freegraph 的对应物是 L1 的 `RunConfig`（B2F1 冻结）⇒ 双形态是本项目已锁定形态 | — |
| **P-09** | `recursion_limit` | `_internal/_config.py:32`（缺省 `10007`，**读环境变量**）· `main.py:2563-2564` · `:3002-3011` | dict 形态**原样**透传；缺省**硬编码** `10007`（零环境变量）；超限抛 `GraphRecursionError`（不包装） | DIFF（缺省来源 · 非更严） | 零环境变量红线 ⇒ 已由 **B13F1** 登记 ⇒ 只透传（行为面 **SAME**）| **X-5**（已登记） |
| **P-10** | `max_concurrency` | `langchain_core/runnables/config.py:103-108` · `:659-675` | `RunConfig.max_concurrency`（同名同义 · `types.py:216`）· 缺省 `None` ⇒ `min(32, cpu+4)` ⇒ ⇒ ⚠️ **2026-11-16 clarify 轮（Q2 = B）**：旋钮的**读取点也落在 L2**（`run_graph` 关键字优先 · `config` 兜底）⇒ ⇒ 与上游**更同款** | SAME | 上游同款 ⇒ 裁定 13 · L1 的 `RunConfig` **零改动** · L2 的改动属**兼容扩展**（回溯修订 **T-3**） | — |
| **P-11** | 编译产物只持通道**规格** · 每次运行**新建实例** | `channels/last_value.py:50-54` · `channels/base.py:61-64` | 同款：每次 `invoke` 新建通道实例 | SAME | 上游同款 ⇒ 「一次编译、多会话隔离」天然成立 | — |
| **P-12** | 能力面（6 方法） | `main.py:845` / `:1392` / `:1480` / `:2515` / `:2616+` / `:3783+` | 6 方法**全部存在**；本 feature **只**交付 `invoke` ⇒ 其余 5 个仍抛内置 `NotImplementedError` 且**点名归属 feature** | DIFF（未就绪者的失败信号 · 非更严） | 方法面是 B2F1 冻结的协议（**SAME**）；未就绪者的失败信号已由 B7F2 冻结 | — |
| **P-13** | `invoke` 的**入口形态**（关键字面） | `main.py:3836-3850`（上游另有 `context` / `stream_mode` / `print_mode` / `output_keys` / `interrupt_before` / `interrupt_after` / `durability` / `control` / `version`） | `invoke(input, config=None)` ⇒ **已实现面**逐字一致；**无**上游的其它关键字（v1 不实现）⇒ ⚠️ `interrupt_before` / `interrupt_after` 在 freegraph 走 `compile(...)`（B13F1）· `context` 走 `RunConfig.context`（C21）⇒ 其余归 **B8F2 / v2 extras** | SAME（已实现面） | 「上游有、v1 没有」= **能力尚未交付** ⇒ 走 Out of Scope / 下游承接 ⇒ **MUST NOT** 记为偏离 | — |
| **P-14** | **`input=None`（无 checkpointer 的新会话）** | **实测 E-7** ⇒ 抛 `EmptyInputError`「Received no input for `__start__`」· `pregel/_loop.py` 的首轮入参校验 | **照常跑**（不写任何通道，图从入口起跑）⇒ ⇒ **比上游更宽松** | DIFF（阶段性差异 · 非更严 · 更宽松） | **行为源自 B10F1 FR-013 的末两行（已冻结）** ⇒ 本 feature **只透传** ⇒ ⇒ 若要向上游对齐 ⇒ 归 **B10F1** 的回溯修订 | **X-6** |

---

## 3. 差分场景（D-92…D-102）

> **落点**：`tests/differential/parity_probe.py` ⇒ **新增 `InvokeScenario` 模型**（与既有
> `CompileScenario` 同款）⇒ 接入 `run_all()` ⇒ 上游缺席即 **skip**（沿用 B5F2 的「缺席即 skip」纪律）。

| # | 场景 | 断言（返回键集 / 值 / 失败与否） | 判词 | 实测依据 |
|---|---|---|---|---|
| **D-92** | 最小图 + `invoke({"messages": ["seed"]})` | 两侧返回的 `messages` **逐字相等**（初始 + 全部新增） | SAME | E-9 |
| **D-93** | 初始输入含**全部** schema key | 两侧返回的**键集**逐字相等（`['messages','llm_calls']` · **上游按 schema 声明顺序**） | SAME | E-1 / **E-10** |
| **D-94** ⚠️**【历史 · 2026-12-09 裁定 19 翻转 · 代码层**原地改写**（iR-8 · 用户拍板 2026-12-09 · 拆分而不删）】** | 初始输入**缺**一个**覆盖型（无归约器）** schema key（如 `llm_calls` · 该 key 从未被写）⇒ ⚠️ **MUST** 用**覆盖型** key（归约型类目由 **D-152** 单独对拍 · E-11） | ~~上游**省略**该 key；freegraph **保留**该 key（值 `None`）⇒ 键集**不等**~~ ⇒ **现行：两侧键集逐字相等（均省略无值覆盖型 key）** | ~~**STRICTER**（X-1）~~ ⇒ **SAME**（2026-12-09） | E-1 / E-8 / **E-11** |
| **D-95** | 节点返回**未知 key** | 上游**不抛错**；freegraph 抛 `InvalidUpdateError` 且消息含该 key 名 | **STRICTER**（X-2） | E-2 |
| **D-96** | 初始输入含**未知 key** | 上游**不抛错**；freegraph 抛 `InvalidUpdateError` | **STRICTER**（X-3） | E-3 |
| **D-97** | 节点抛**真异常** | 两侧都抛**原异常**（类型与消息**逐字一致**） | SAME | E-4 |
| **D-98** | `config = {"recursion_limit": 3}` + 自环图 | 两侧都抛 `GraphRecursionError`；freegraph `.recursion_limit == 3` | SAME | 源码 `main.py:3002-3011` |
| **D-99** | 同一张编译图**连续两次** `invoke` | 两侧**都不累积**（第二次的结果**不含**第一次的新增） | SAME | P-11 |
| **D-100** | 同一张编译图**并发两次** `invoke` | 两侧**都不串扰**（两次结果**互不含**对方的值） | SAME | P-11 |
| **D-101** | 中断后 `invoke` 的结果 | 两侧都含 `__interrupt__` 键、元素逐字一致；freegraph = **tuple**、上游 = **list** | DIFF（仅值形态 · X-4 透传） | P-07 |
| **D-102** | **多源汇合（屏障）**：`add_edge(["a", "b"], "c")` + 两个源 | 两侧的**最终状态**逐字相等（`messages` 含 `seed,a,b,c`）⇒ ⇒ 屏障目标 `c` 的写入出现在**所有**源之后 | SAME | **E-10**（上游同款 · 静态多源边） |

⇒ **共 11 条**（D-92…D-102）⇒ ⇒ **判词分布**：**SAME 7**（D-92 / D-93 / D-97 / D-98 / D-99 / D-100 / **D-102**）
+ **STRICTER 3**（D-94 / D-95 / D-96）+ **DIFF 1**（D-101）⇒ ⇒ ⚠️ **STRICTER 的三条 MUST 各自带 `note`**
（`test_the_verdict_vocabulary_is_closed` 会强制检查）。
⚠️ **2026-12-09 裁定 19 翻转**：D-94 ⇒ SAME（**代码层原地改写 · iR-8** · 用户拍板 2026-12-09）
⇒ D-92…D-102 **现行分布 = SAME 8 / STRICTER 2（D-95 / D-96）/ DIFF 1** · 增量场景 **D-148…D-152** 见 §5.3。

---

## 4. 偏离登记（X-1…X-6）

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| **X-1** ⚠️**【历史 · 已被 2026-12-09 增量裁定 19 翻转 · 拆分而不删 · 本行偏离不再成立 · 翻转登记见 §5.2】** | ~~**STRICTER**（成功路径的可观察状态 · 原则 XI ② 类）~~ ⇒ **SAME**（2026-12-09 · 键集对齐上游「稀疏在位 ⇒ 保留 · 缺席 ⇒ 省略」· E-11 实测定口径） | **返回键集**：上游只返回**有值**的 output channel（`pregel/_io.py:38-53` · 实测 E-1 / E-8）⇒ freegraph 返回**全部 schema key**（无值者填 `None` ⇒ ⚠️ **仅覆盖型（无归约器）通道**适用；**归约型**通道未写时其稀疏视图里**已有**「类型空值」（`[]` / `0`）⇒ ⇒ **MUST NOT** 改写成 `None` · 契约 R-06） | 原则 III 第 7 项 + C11；上游的「省略」让「键是否存在」取决于「恰好有没有写过值」⇒ 用户被迫写 `.get(k, default)` ⇒ freegraph 让「**键一定在**」成为可依赖的事实 ⇒ ⇒ 属原则 XI ② 类 ⇒ ⇒ ⚠️ **已知代价**：返回值**不可**原样回喂（上游因省略而安全 · E-5）⇒ 以**文档禁令**消化（FR-009 · SC-020）⇒ ⇒ **用户 2026-11-16 拍板确认接受** | 本 feature 内闭合 · 追认文字落 `harness/verification/B7F3/manual-verification.md` · 差分 **D-94** 锁住 |
| **X-2** | **STRICTER**（失败信号） | 节点返回未知 key：上游**静默忽略**（E-2）⇒ freegraph 抛 `InvalidUpdateError` 且消息点名 | 原则 XI「失败信号 MAY 更严」+ C6 红线；「拼错的 key 无声地少跑」⇒ 差分 **D-95** 锁住 | 本 feature 内闭合 · 同上追认文字 |
| **X-3** | **STRICTER**（失败信号） | 初始输入含未知 key：上游只告警并忽略（`pregel/_io.py:81-97` · E-3）⇒ freegraph 抛 `InvalidUpdateError` | 同上；行为**已由 B7F1 FR-007 冻结** ⇒ 本 feature **只透传** ⇒ 差分 **D-96** 锁住 | 本 feature 内闭合（行为源自 B7F1） |
| **X-4** | **DIFF**（仅值形态 · 非更严） | `__interrupt__` 的值 = **tuple**（上游 = **list**） | 已由 **B10F1** 登记并追认 ⇒ 本 feature **只透传** ⇒ **不新增登记项** | **B10F1**（已追认） |
| **X-5** | **DIFF**（缺省来源 · 非更严） | `recursion_limit` 缺省**硬编码** `10007`（上游读环境变量） | 零环境变量红线（原则 I）· 已由 **B13F1** 登记 ⇒ **不新增登记项** | **B13F1**（已追认） |
| **X-6** | **DIFF**（阶段性差异 · 非更严 · **更宽松**） | `input=None`（无 checkpointer 的新会话）：上游抛 `EmptyInputError`（E-7）⇒ freegraph **照常跑** | **行为源自 B10F1 FR-013 的末两行（已冻结）** ⇒ 本 feature **只透传** ⇒ ⇒ ⚠️ 「更宽松」**不属**原则 XI 的「失败信号 MAY 更严」⇒ ⇒ ⇒ **如实登记、不掩盖**；⇒ 若要向上游对齐 ⇒ 归 **B10F1** 的回溯修订（**不是**本 feature 的义务） | **B10F1**（FR-013 已冻结）· 本 feature **不追认** |

> ⚠️ **三态标注一致性**（原则 XI 末条 · 2026-11-16 analyse 轮 · **D-C 决策** · M6）：本表 **STRICTER / DIFF** 标注与 §2 对照表的
> **对应行逐字一致**；每条偏离都有对照表的对应行（**X-1↔P-03** · **X-2↔P-04** · **X-3↔P-05** ·
> **X-4↔P-07** · **X-5↔P-09** · **X-6↔P-14**）⇒ ⇒ **判据零放宽**。
> ⇒ ⇒ ⚠️ **严格三态**（机械可判定）：§2 对照表的「关系」列与 §4 偏离登记的「类别」列**逐字相等**
> （`SAME` / `STRICTER` / `DIFF` 三态之一）⇒ ⇒ 一行含**多处分叉**时，复合关系在**理由**列**拆分说明**
> ⇒ ⇒ ⇒ **无孤行 / 无漏行**。

---

## 5. 增量对照（2026-12-09 · U-1…U-11 / P-03 翻转 / X-1 翻转 / X-7 / D-148…D-152 · ⚠️ 2026-12-09 修复轮重编号：D-103…D-147 已被 B8F1/B8F2/B8F3/B11F1 占用 · `parity_probe.py` 实测）

> **规范性来源**：`spec.md` 增量节 §0（上游证据 · `langgraph 1.2.11` · 2026-12-08/09 venv 重核）。
> **双份维护同步义务**：本文件与 spec 的 Upstream Parity 表 / 偏离登记是同一内容的两处落点
> ⇒ 本次 P-03 / D-94 / X-1 的翻转**已双侧同改**（spec 侧 + 本文件 §2 / §3 / §4 / §5 ·
> 2026-12-09 修复轮同批落齐双侧历史注记）。

### 5.1 对照行增补（P-15… · 续 P-14）

| # | 语义点 | 上游锚点（重核 · 2026-12-08/09） | freegraph 口径 | 关系 |
|---|---|---|---|---|
| P-15 | `Runtime` 类形态与 5 访问器 | `runtime.py:125`（`Generic[ContextT]` dataclass）· `:126-131`（docstring 5 访问器） | L1 `freegraph.contracts.Runtime`（5 字段 · 冻结） | SAME（5 访问器面） |
| P-16 | `Runtime` 字段全集 8 个 | `runtime.py:198-233`（`context`/`store`/`stream_writer`/`heartbeat`/`previous`/`execution_info`/`server_info`/`control`） | **只交付 5 个**（`heartbeat`/`server_info`/`control` 不交付 · 付费专用 · 全免费宗旨） | **DIFF（能力边界 · 未交付 · 非更严 · X-7）** |
| P-17 | `ExecutionInfo` 冻结数据类 7 字段 | `runtime.py:26-52`（frozen + slots · `patch()`） | L1 对位冻结数据类 · 载体映射 DD-16（4 真实 + 3 常量/`None`） | SAME（形状）+ DIFF（值语义项 · L-2/L-3 注记） |
| P-18 | 注入机制 = 签名检测 | `_internal/_runnable.py:168`（`KWARGS_CONFIG_KEYS`）· `:214-218`（`runtime` 条目 `ANY_TYPE`）· `:248`（`VALID_KINDS`）· `:338-364`（检测）· `:394-417`（整对象注入） | `_stategraph.py:609` `_wrap_node_action` 加性扩展（writer 先例同款 · ⚠️ 2026-12-09 修复轮行号订正）+ `_EXECUTION_INFO` contextvar（DD-14） | SAME（含怪癖：注解不参与 · `POSITIONAL_ONLY`/`*args` 不注入） |
| P-19 | `previous` 节点侧语义 | `runtime.py:219-222`（「previous return value for the given thread · only functional API + checkpointer」） | 恒 `None`（StateGraph 侧两侧同款） | SAME |
| P-20 | `Runtime` 顶层导出形态 | 实测 `hasattr(langgraph, "Runtime") == False`（U-9） | `from freegraph.contracts import Runtime`（门面不转出） | SAME（使用形态：公开模块 import） |

### 5.2 翻转登记（拆分而不删）

- **P-03 / X-1 / D-94**：`STRICTER ⇒ SAME`（裁定 19 · 键集对齐上游「**稀疏在位 ⇒ 保留 · 缺席 ⇒ 省略**」· **E-11 实测**定口径 · 增量轮新追认）；
  回喂禁令解除（E-5 同款）。差分 **D-94 判词翻转**（SAME · **代码层原地改写 · iR-8** · 用户拍板 2026-12-09 · 原「由 **D-104** 接管值对拍」方案取消——改写后的 D-94 即键集对拍）。
- **X-7（新增）**：`DIFF（能力边界 · 未交付 · 非更严）`——`Runtime` 8 字段 vs 5 字段（付费专用三项 ·
  owner 参照覆盖表 :142 → B31F1 / B34F1 · MUST NOT 记 STRICTER）。

### 5.3 增量差分场景（D-148…D-152 · 落点 parity_probe 扩展 + `tests/differential/test_invoke_runtime_parity.py` · DD-18 · 缺席即 skip · ⚠️ 2026-12-09 修复轮重编号：原拟 D-103…D-107 与既有占用碰撞）

| # | 场景 | 判词 |
|---|---|---|
| D-148 | 节点声明 `runtime` 参数 · 两侧实跑 · 字段集/值逐项对照 | SAME（形状）+ DIFF（能力边界项注记） |
| ~~D-104~~ | **取消**（2026-12-09 修复轮：与**原地改写后的 D-94** 场景完全重复 ⇒ 键集对拍由 D-94 承载 · iR-8 · 用户拍板） | — |
| D-149 | 返回值原样回喂 ⇒ 两侧都不抛错 | SAME |
| D-150 | 挂起后 `Command(resume=)` 恢复轮注入 | SAME |
| D-151 | 未声明 `runtime` 的节点 ⇒ 两侧逐字一致（零侵入） | SAME |
| **D-152** | 初始输入缺一个**归约型** key ⇒ 两侧键集对拍（**均保留类型空值** · **E-11** 实测：上游返回 `counter: 0`） | SAME |
