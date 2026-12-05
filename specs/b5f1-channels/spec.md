# 功能块 Specification: B5F1 · Channel 抽象 + `LastValue` + `BinaryOperatorAggregate` + `EphemeralValue`

**Feature Branch**: `b5f1-channels`（**未创建分支** —— 本仓库无 `.specify/extensions.yml`
⇒ 无 `before_specify` 钩子；既有 5 个 feature（B1F1 / B2F1 / B2F2 / B3F1 / B4F1）同样在 `main` 上开发）

**Created**: 2026-11-08

**Status**: Draft

> **📌 增量修订注记（2026-12-06）**：本 spec 已做「**通道面扩容 · v1.0 runtime 完整性**」
> 增量修订（Session 2026-12-06 · **增量 Q1–Q5** 全部裁定 = A）⇒ 见
> 「**2026-12-06 B5F1 通道面扩容（增量 · v1.0 runtime 完整性）**」节。基线（2026-11-08 ·
> 裁定 1–17 · FR-001…FR-027 · SC-001…SC-028 · Out of Scope）**整体保留为历史**；凡冲突处以
> **增量节为准**（被更替条款的逐条清单见增量节「冻结面与既有口径的更替登记」——
> 含 FR-018 / Out of Scope 的就地标注）。本轮**只改 spec**（实现 / COMPAT / acceptance.py /
> plan / tasks 的同步 = 后续义务 · 见增量节「回溯修订义务登记」）。

**Input**: User description: "B5F1 · Channel 抽象 + `LastValue` + `BinaryOperatorAggregate` + `EphemeralValue`"
—— 完整提示词正文见 `harness/features/B5F1_Channel抽象与三类通道.md`。要点：交付 freegraph 的**通道抽象**
与三类通道实现 —— **无归约器 → 覆盖**（`LastValue`）、**有归约器 → 归约**（`BinaryOperatorAggregate`）、
**每 super-step 清空**（`EphemeralValue`，供路由通道使用）；通道是状态的**唯一读写单元**，
让「覆盖 vs 归约」这条语义只有**一个**实现点。本 feature **只交付通道层**：
稀疏状态读取属 **B5F2**，调度循环属 **B7F1**，`StateGraph` 构建器属 **B6F1**。

---

## 澄清与裁定

> 本节记录本 feature 的**裁定**（提示词未逐字规定、或与仓库既有冻结面 / 上游行为存在张力处的取舍）。
> 全部裁定均已闭合，正文**无未闭合的澄清标记残留**。

### Session 2026-12-06（增量 · 通道面扩容 · v1.0 runtime 完整性）

> 本节 = **增量修订轮**（发起者提示词「B5F1 修改提示词 · v1.0 runtime 完整性 · 通道面扩容」）。
> 触发 = `COMPAT.md` **B5F1 行**（:34 ·「新增 `LastValueAfterFinish` / `NamedBarrierValueAfterFinish`
> （defer 必需）；可选 `Topic` / `AnyValue` / `UntrackedValue` / `DeltaChannel` / `Overwrite`」）+
> §4.1 **串行步 7**（:92 · 前置步 4 B2F1 ✅ 已交付）+ `## v1 圆满清单` 设计决定
> （v2 取消 · runtime 第一目标 · 缺组件不 pip · 数据可导出可被调用 = 圆满）。
> **编号约定**：本轮澄清问题编号 = **增量 Q1…增量 Q5**（与基线轮 Q1–Q15 **独立** · 对应发起者
> 提示词的 Q1–Q5）；增量需求 / 成功标准编号 = **FR-101… / SC-101…**（与 B4F1 增量同款编号法）。
> **上游锚点纪律**：本增量引用的全部上游行号均于**本轮实测重核实**（`langgraph 1.2.11` ·
> `.venv` CPython 3.11 · Session 2026-12-06）⇒ MUST NOT 沿用其他补丁版行号（宪法原则 VIII / XI）。

- **增量 Q1（增量通道面的范围 · 必做 2 类之外的可选面）** → **A（一批全量）** ——
  **问题**：本次扩容是把上游通道面**一批补全**（`LastValueAfterFinish` + `NamedBarrierValue`
  （+AfterFinish）+ 可选四类 `Topic` / `AnyValue` / `UntrackedValue` / `DeltaChannel` +
  `Overwrite` 哨兵的 binop 处理），还是只做必做 2 类的**最小批**、可选面留作 B5F1 余量？
  **候选**：A 一批全量（选定）· B 最小批（仅 `LastValueAfterFinish` + `NamedBarrierValue`
  （+AfterFinish）· 可选面登记为余量）· C 自定义组合。
  **理由**：① 全部是**纯数据小通道**（每个 ≈ 几十行 · 零依赖 · 无运行时上下文）⇒ 边际成本低；
  ② v1 圆满清单口径下 B5F1 是通道面的**唯一 owner** ⇒ 分两批 = B5F1 二次修订；
  ③ 下游 B7F1（defer）/ B29F1（节点策略可能消费 `Topic`）/ B27F1（子图潜在消费
  `DeltaChannel`）/ B8F2（stream v2 潜在消费）按需取用 ⇒ **地基一次到位**；
  ④ `Overwrite` 处理是上游 `channels/binop.py:44` 的**既有行为面**（不补 = 与上游分叉的
  **永久 DIFF** · 补 = 逐字）—— v1 圆满清单不允许 runtime 能力缺口留给 v2。
  **落点**：增量节「增量需求」FR-101…（逐类通道语义 + `Overwrite` binop 处理）·
  「冻结面与既有口径的更替登记」（FR-018 / Out of Scope 的 `Topic` / `Barrier` / `Overwrite`
  排除条款被更替）· SC-101…（逐类断言 + 差分场景）。

- **增量 Q2（`NamedBarrierValue` 基类的落点与 B7F4 既有屏障的关系）** → **A（补基类 +
  AfterFinish 双类 · 与 B7F4 触发层屏障并存）** ——
  **问题**：freegraph 现状**无**屏障通道类（B7F4 多源汇合边的 AND / 屏障语义在
  **superstep 触发层**实现）；上游用 `NamedBarrierValue` **通道类**承载屏障。本次要不要把
  基类与 `NamedBarrierValueAfterFinish` **一起补**（上游同款双类），还是只补 AfterFinish
  一个类、把基类语义登记为「已由 B7F4 覆盖」的结构差异？
  **候选**：A 补双类并存（选定）· B 只补 `NamedBarrierValueAfterFinish`（基类登记 DIFF）。
  **本轮实证（澄清轮实测 · 宪法原则 VIII）**：
  ① **B7F4 屏障载体 = 触发层**：`src/freegraph/runtime/superstep.py` 的 `_trigger_groups`
  「**组内全**（AND / 屏障）· 组间任一」（:725）· :653 注释引上游
  `NamedBarrierValue(str, set(starts))` 的去重语义 · :833「未满足的组不记账 ⇒ 屏障后来齐了
  仍能再次触发」——**无通道类参与**；B7F4 **H-4** 冻结「屏障语义 MUST 完全由触发层实现 ⇒
  `Channel` 四个操作逐字不变」；
  ② **上游双类各自直承 `BaseChannel[Value, Value, set[Value]]`**（非继承关系 ·
  `named_barrier_value.py:13` 与 `:84-85`）⇒「只补 AfterFinish」不存在「无基类可继承」的
  形状问题，但会把基类留成**永久结构 DIFF**；
  ③ **上游消费方** `graph/state.py:1561-1568`：多源汇合边注册 `join:<源们>:<目标>` 通道 ——
  目标节点 `defer=True` ⇒ `NamedBarrierValueAfterFinish(str, set(starts))`（:1564）·
  否则 ⇒ `NamedBarrierValue(str, set(starts))`（:1568）⇒ **defer 必需 AfterFinish 变体**
  （COMPAT B5F1 行 :34 明载）。
  **理由**：① 上游同款双类是原则 XI「上游优先 · 逐字（含怪癖）」的默认形态，COMPAT B5F1 行
  把双类都列为交付面；② 两者**载体独立**（B7F4 = 触发层 · 上游 = 通道类）⇒ 补双类与既有
  屏障**并存**即可 ⇒ B7F4 已交付冻结面**零改动**（只增不删）；③ v1 圆满清单不允许 runtime
  能力缺口（含结构缺口）留给 v2；④ 若后续步骤发现两套载体语义重叠 ⇒ 登记「**迁移候选**」
  给后续步（**不属本增量** · 本增量 MUST NOT 改动 B7F4 的触发层屏障行为）。
  **附带定论（构造形状 · 有既有先例 ⇒ 不再设问）**：新通道类的构造签名沿用 freegraph 既有
  冻结面口径（`key` 在前的 `(key, value_type, ...)` 形态 · 与 `LastValue(key, value_type)`
  同族）+ 上游语义逐字的 `names` 参数 —— 上游构造为 `(typ, names)`（`named_barrier_value.py:21`）·
  freegraph 基线已确立「参数序随 freegraph 冻结面 · 语义随上游逐字」的先例（`Channel(key, value_type)`
  vs 上游 `BaseChannel(typ, key="")`）⇒ 构造参数序属 L2 内部形状、非语义契约。
  **落点**：增量节「增量需求」FR-1xx（`NamedBarrierValue` + `NamedBarrierValueAfterFinish`
  语义逐条 + 与 B7F4 的关系登记）· 「冻结面与既有口径的更替登记」（Out of Scope 的
  「`NamedBarrierValue` 等其它通道类型 —— v1.0 只需三类」被更替）· B7F4 承接注记
  （「迁移候选」通道 · 回溯修订义务登记）。

- **增量 Q3（通道层的公开面与 COMPAT 登记）** → **A（维持 L2 内部 API · 上游同款）** ——
  **问题**：新增通道类要不要进 freegraph 的**公开面**（契约层 / 图门面 + COMPAT 机读段
  新增行），还是维持 **L2 内部 API**（与既有通道类同款处置）？
  **候选**：A 维持 L2 内部 API（选定）· B 进公开面（`runtime.__all__` 扩容并上契约层 +
  COMPAT 新增行）。
  **本轮实证（澄清轮实测）**：
  ① freegraph 既有 4 个通道符号（`Channel` / `LastValue` / `BinaryOperatorAggregate` /
  `EphemeralValue`）**已在** `src/freegraph/runtime/__init__.py` 的 `__all__`（**23 符号**）
  里；该包 docstring 自我声明「**L2 内部 API · 用户可 import 但不承诺稳定性**」；
  ② 上游 `langgraph.channels` 导出 11 符号（`channels/__init__.py:14-29`）但 `langgraph.graph`
  门面**不**导出通道类 ⇒ L2 内部 API 是上游同款形态；
  ③ COMPAT 机读段判据 = **契约层 ∪ 门面层**（现行口径：门面 **10** / 契约层 **27** /
  runtime **23** / 矩阵 **33** 行）⇒ 通道类不上契约层 / 门面层 ⇒ 矩阵**零新增行**。
  **理由**：① 与 B4F1 增量「零新增公开 API ⇒ 矩阵零新增行」先例**同构**；
  ② G7（契约层 27）/ G15（门面 10）**零改动**、无需追认；
  ③ 进公开面与上游形态分叉 · 破 G7/G15 代价高，且无「freechain 直接消费通道类」的明确需求；
  ④ 下游承接（B7F1 / B28F1 / B29F1 / B27F1）以「承接条款 / 承接注记」登记到各自 spec
  （尚未立项 ⇒ 「立项时核对承接」）。
  **连带义务（承接义务 ① · 同批扫描）**：`runtime.__all__` 由 **23 → 扩容**会触碰
  **既有冻结断言**（符号数 / 通道清单类断言 · B2F2 增量教训：20 文件 33 处变红）⇒
  MUST 在实现轮**同批扫描**既有冻结断言并回填（扫描清单登记入「回溯修订义务登记」）；
  `runtime/__init__.py` 的 docstring（B5F1 段通道清单 + 「零新增公开 API」计数口径）
  MUST 同批更新（实现轮义务 · 本轮不动 `src/`）。
  **落点**：增量节「增量需求」（公开面口径条款）· 「回溯修订义务登记」（承接义务 ①③）·
  SC-1xx（公开面零变更断言：G7 = 27 / G15 = 10 / 矩阵行数不变）。

- **增量 Q4（差分测试的场景深度）** → **A（通道级对跑 · 复用既有差分机制）** ——
  **问题**：新通道的差分验证深度，定为「与上游 `langgraph 1.2.11` **通道级同场景对跑**」，
  还是只写 freegraph 单测、不与上游对跑？
  **候选**：A 通道级对跑（选定）· B 只做单测（违反原则 XI 的可验证出口）。
  **本轮实证（澄清轮实测）**：
  ① 机制**已存在**：`tests/differential/conftest.py` 的「**缺席即 skip**」纪律
  （`pytest.importorskip("langgraph")` · :5 / :27 / :32）· CI 的 differential 组钉死
  `langgraph==1.2.11` ⇒ CI 里差分**真实执行**（2026-12-06 B2F2 增量已验证 · 判词 SAME×7 ·
  `tests/differential/test_b2f2_messages_parity.py`）；
  ② 上游通道协议面（对跑的**逐字对照面** · `channels/base.py`）：`copy` :40 ·
  `checkpoint` :49 · `from_checkpoint` :61 · `get` :70 · `is_available` :75 · `update` :90 ·
  `consume` :101（缺省 no-op 返假）· `finish` :112（缺省 no-op 返假）。
  **对跑场景（逐类）**：
  - `LastValueAfterFinish`：finish **前**不可用（`get` 抛 / `is_available` 假）·
    `finish()` 后可用 · **新写入复位 `finished`**（`last_value.py:126`）·
    `consume()` 清除（:130-136）· 空序列 no-op（:123-124）；
  - `NamedBarrierValue`（+AfterFinish）：`seen` 累积规则（只记 `names` 内的值 ·
    重复值不重复记账 · 非 `names` 值抛错）· 全收才放行 · `consume` 复位 ·
    AfterFinish 的 `finish` / `consume` 双槽行为；
  - `Overwrite` 旁路（binop）：**覆盖而非归约**（`binop.py:139`）· 同批第二个 `Overwrite`
    抛错（:132-138）· **怪癖：同批 `Overwrite` 之后的普通值被跳过不归约**（:142-143 ·
    原则 XI「含怪癖」逐字）· 三种识别形态（dataclass 实例 / 单键 `{"__overwrite__": …}` /
    JSON 剥型形态 · `_get_overwrite` :31-51）；
  - 可选四类（`Topic` / `AnyValue` / `UntrackedValue` / `DeltaChannel`）：各自协议面
    同场景对跑。
  **理由**：① 原则 XI「可验证出口」的**唯一自动化判据**；② 机制已验证两次（B4F1 / B2F2）⇒
  边际成本最低；③ 通道级对跑**无需图**——直接构造通道对象喂同一写入 / 读取 / finish /
  consume 序列 ⇒ 成本远低于图级差分；④ 判词三态（**SAME / DIFF / STRICTER**）+ 判定表
  固化快照是仓库既有纪律。
  **落点**：增量节「增量需求」（差分条款）· SC-1xx（差分判词表固化 + 缺席即 skip +
  CI 钉 1.2.11 真实执行）· 「回溯修订义务登记」（`tests/differential/` 新增对跑文件 ·
  本轮不动 `tests/`）。

- **增量 Q5（defer 边界的验收口径）** → **A（通道级验收 · 归属写死）** ——
  **问题**：`LastValueAfterFinish` / `NamedBarrierValueAfterFinish` 的验收边界 —— 本增量只验
  **通道级语义**（`value` / `finished` 槽位 · 可用性判定 · 清除时机 · `MISSING` 哨兵 ——
  单测直接构造通道对象驱动 · **不依赖**全局 finish 接线），还是把全局 `finish()` 接线拖进本批？
  **候选**：A 通道级验收（选定）· B 本增量含 finish 接线（边界越界 · 批次膨胀）。
  **理由**：① 通道级语义**可独立验收** —— 上游 `finish` / `consume` 本就是**通道协议钩子**
  （`channels/base.py:101-121` · 缺省 no-op 返假）⇒ 单测直接构造通道对象调用即可驱动全部
  语义，无需图、无需全局接线；② 全局接线归属**已有权威记载** —— COMPAT B7F1 行（:36 ·
  「`finish()` 收官阶段 + `defer` 全局静默门（依赖 B28F1）」）· B28F1 行（:60 · 「`LastValueAfterFinish`
  通道 + `finish()` 收官阶段 + checkpoint `finished` 位 + 去告警」四件套）⇒ spec **写死归属**
  防「顺手实现」越界；③ 与 B2F2「**载体先行**」先例同构（载体与接线分批 · 各自 owner）；
  ④ 三段分工正好对齐 COMPAT：本增量 = **载体**（步 7）· B7F1 = **接线**（步 8）·
  B28F1 = **兑现**（步 16）。
  **落点**：增量节 FR-106（通道级钩子 · additive）· FR-111（defer 边界与归属）· SC-111 ·
  「v1.0 完整性审计」表的 B7F1 / B28F1 行 · B7F1 承接注记（回溯修订义务登记项 3）。

### Session 2026-11-08

> 本节含**四轮澄清**：**第一轮 Q1–Q3**（初稿阶段）· **第二轮 Q4–Q8**（`/speckit.clarify` 第一轮）·
> **第三轮 Q9–Q13**（`/speckit.clarify` 第二轮）· **第四轮 Q14–Q15**（`/speckit.analyze` 阶段 ·
> 裁定 15 / 16）· 每条含**背景 / 候选项 / 选定项 / 理由 / 落点**。
> **📌 轮次记法**：每条问答的括注标的是「**该轮澄清在本 feature 内的序号**」（Q4–Q8 = 第二轮、
> Q9–Q13 = 第三轮）⇒ 与上方总表的「澄清轮次」一一对应（裁定 17 为本轮 `/speckit.analyze` 补充）。

- **Q1（通道的「写入」接口形态 · 同一步内多值写入怎么办）** → **A（镜像上游：批量写入 + 冲突显式报错）** ——
  通道的写入操作接收「**本步的写入序列**」；`LastValue` / `EphemeralValue` 在**一次写入调用**中收到多于一个值时
  **显式失败**（抛 `InvalidChannelUpdateError`）；`BinaryOperatorAggregate` 把序列**逐个归约**。
  **候选**：A 批量 + 冲突报错（选定）· B 批量 + 静默取末值 · C 单值写入 + 冲突判定归 B7F1。
  **理由**：① 提示词 §2 与宪法原则 II 都要求「状态语义 MUST 与 LangGraph 行为等价」，而上游
  `LastValue.update` 在一步内多值时**显式报错**（`langgraph/channels/last_value.py:56-67`）——
  A 是**唯一**与上游同构的选项；② 提示词 §1 的核心价值是「**收敛**」——若一步内多值冲突的判定被推给
  调度层（C），则「写入语义」重新散落到两处，收敛目标落空；③ B 的「静默取末值」会让
  「两个节点同时写同一个 key」这一**用户错误**被静默吞掉 —— 与本仓库「非法输入 MUST 显式失败」的既有
  立场一致（B4F1 裁定 1：「抛错，绝不静默降级」）；④ 代价（新增 1 个 L2 错误类型 + 冲突用例）可控，
  且错误类型落在 L2 ⇒ 公开面零变更（与 B4F1 裁定 2 同构）。
  **落点**：FR-001 · FR-002 · FR-004 · FR-010 · FR-017 · 裁定 1 · 裁定 2 · SC-006 · Edge Cases。

- **Q2（`BinaryOperatorAggregate` 的「空值」与首次写入语义）** → **A（上游等价：按类型推导空值）** ——
  构造时按通道的**值类型**推导「空值」（可实例化 ⇒ 初始即「有值」且值为空值；不可实例化 ⇒ 初始「无值」）；
  首次写入：通道**有值** ⇒ `reducer(空值, new)`；通道**无值** ⇒ **直存 `new`、不调归约器**。
  **候选**：A 上游等价（选定）· B 首次一律直存 · C 首次一律以空值参与归约（推导失败则报错）。
  **理由**：① 提示词 §10 把这条列为**首要风险**（「首次写入时 `current` 取什么」选错 ⇒ `operator.add` 的结果
  与上游差一个前缀元素）⇒ 必须逐字对齐上游，容不得「差不多」；② 上游是**两个分支**
  （`langgraph/channels/binop.py:89-92` 的空值推导 + `:126-128` 的「无值 ⇒ 首值直存」），
  任何「统一成一种」的简化（B / C）都会在某一类类型上与上游不等价；③ 证据侧的硬要求：
  Q8 契约 C4 行的实测证据是「`NODE_INPUT_KEYS: ['messages']`」——
  `messages`（BinOp · `operator.add`）**从一开始就出现在节点入参里**（值为空列表），
  而 `llm_calls`（LastValue）**不出现** ⇒ 这条实测直接锁定「BinOp 通道自始有值」的口径
  （B / C 两种口径都会让 `messages` 缺席 ⇒ 与上游实测矛盾）。
  **落点**：FR-005 · FR-006 · FR-007 · FR-008 · 裁定 3 · 裁定 4 · SC-002 · SC-007 · Edge Cases。

- **Q3（「有值 / 无值」的可判定区分用什么形态表达）** → **A（布尔判定 + 读取抛错）** ——
  通道提供布尔型「有无值」判定；读取在无值时抛**显式错误**（`EmptyChannelError`）；
  「值为 `None`」与「无值」**严格可区分**。
  **候选**：A 判定 + 抛错（选定）· B 读取带默认值参数 · C 读取返回专有哨兵对象。
  **理由**：① 上游是「`is_available()` + `get()` 抛 `EmptyChannelError`」
  （`langgraph/channels/last_value.py:69-75`；`langgraph/pregel/_io.py:38-53` 的
  `read_channels` 正是靠捕获 `EmptyChannelError` 来实现 C4 的稀疏入参）⇒ A 与上游同构，
  B5F2 直接照搬该读取口径即可；② 提示词 SC-003 明写「**不是 `None` 冒充有值**」⇒ B 与 C 都要求调用方
  额外区分「默认值恰好是 `None`」的情形，A 用**两个正交信号**（判定 + 抛错）把这件事彻底消歧；
  ③ B5F2 的读取层（「读到无值的 key 时返回什么」）是**读取层**的责任（提示词 §7 口径提醒），
  本 feature 只负责「如实表达有值 / 无值」⇒ A 恰好停在这条边界上。
  **落点**：FR-011 · FR-017 · 裁定 5 · SC-003 · SC-004 · Edge Cases。

### 裁定（17 条 · 与提示词 / 上游 / 仓库既有冻结面之间的取舍）

- **裁定 1（通道抽象 = 一个抽象基类 + 三类操作 · 名字逐字冻结）**：
  通道抽象 MUST 提供**四**个操作（**三类语义**：写入 / 读取 / 清空 + 一个判定）：
  `update(values)` / `get()` / `is_available()` / `clear()`（详见 FR-002）。
  三类通道 MUST 承自该抽象，MUST NOT 另立读写路径 —— 这是提示词 §1「收敛」的**唯一实现点**。
  抽象基类的**类名**冻结为 `Channel`（freegraph 命名风格：不加 `Base` 前缀 · 与 B4F1 的
  `ChannelSpec` / `SchemaSpec` 同族）；三个实现类名沿用提示词字面：`LastValue` /
  `BinaryOperatorAggregate` / `EphemeralValue`。
  **理由**：① 名字是**跨 feature 契约**（B5F2 读取层 / B7F1 调度层 / B8F1 路由层都要 import）⇒
  逐字冻结，避免三个 feature 各写各的；② 仓库既有先例支持（B1F1 四个核心类型 / B2F1 五个协议与五个
  纯数据类 / B4F1 六个字段名 **全部逐字冻结**）。
  **落点**：FR-001 · FR-002 · Key Entities「通道（抽象）」。

- **裁定 2（一步内多值冲突 = 显式失败 · 新增 `InvalidChannelUpdateError`）**：
  `LastValue` / `EphemeralValue` 在**一次** `update` 调用中收到多于一个值时 MUST 抛
  `InvalidChannelUpdateError`（继承 `FreegraphError` **且**继承 `ValueError` · 落在 L2）。
  `BinaryOperatorAggregate` 不冲突 —— 它把序列**逐个归约**。
  **上游对照**：`last_value.py:56-67`（`LastValue`）· `ephemeral_value.py:62-65`（`EphemeralValue` 的 guard）
  · `binop.py:123-144`（`BinaryOperatorAggregate` 逐个归约）。
  **落点**：FR-004 · FR-010 · FR-017 · SC-006。

- **裁定 3（BinOp 的空值推导 = 按类型推导 · 不可实例化 ⇒ 初始无值）**：
  空值推导 MUST 走「剥离 typing 包装 → 抽象容器映射到具体类型 → 尝试构造空实例」三步；
  **构造失败 MUST NOT 让通道构造失败**，而是让该通道**初始为「无值」**。
  **上游对照**：`binop.py:82-92`（`Sequence/MutableSequence → list` · `Set/MutableSet → set` ·
  `Mapping/MutableMapping → dict` · `try: self.value = typ() except Exception: self.value = MISSING`）。
  **落点**：FR-006 · SC-007。

- **裁定 4（BinOp 首次写入的 `current` = 分支口径 · 上游 `binop.py:126-128`）**：
  ① 通道**有值**（含初始空值）⇒ `current` = 通道当前值，保存 `reducer(current, new)`；
  ② 通道**无值** ⇒ **直存 `new`**，MUST NOT 调用归约器（**单值**写入时归约器调用次数 == **0**）。
  **这是提示词 §10 风险点的正面回答**：freegraph MUST 与上游**逐条同构**，MUST NOT 自造「统一语义」。
  **落点**：FR-007 · SC-002 · SC-007。

- **裁定 5（「有值 / 无值」= 判定 + 抛错两个正交信号）**：
  `is_available()` 恒不抛错；`get()` 在无值时抛 `EmptyChannelError`；
  **写入 `None` 后 `is_available()` MUST 为真**（「值为 `None`」≠「无值」）。
  **上游对照**：`last_value.py:69-75` · `binop.py:146-152` · `ephemeral_value.py:70-76` ·
  `langgraph/checkpoint/base/__init__.py:745-749`（`EmptyChannelError` 定义）·
  `langgraph/pregel/_io.py:38-53`（C4 稀疏入参靠捕获该错误实现）。
  **落点**：FR-011 · FR-017 · SC-003 · SC-004。

- **裁定 6（清空 = 显式 `clear()` 操作；`update([])` 对三类通道一律是无操作）**：
  通道抽象的「清空」是一个**独立操作** `clear()`（默认实现 = 无操作、返回 `False`），
  **三类通道全部覆写**它（清空 ⇒ 「无值」· FR-009 · **裁定 17 ①** 收敛）。
  **与上游的机制差异（登记）**：上游靠「对本步未更新的通道调用 `update(EMPTY_SEQ)`」
  （`langgraph/pregel/_algo.py:326-334`）来让 `EphemeralValue` 在步末清空（`ephemeral_value.py:55-60`）；
  freegraph 改为**显式 `clear()`**（由调度层在步末调用）。
  **可观察语义等价**（值同样不跨步残留），但**机制不同** ⇒ 登记为差异项，不进兼容矩阵新增行
  （本 feature 零新增公开 API）。
  **落点**：FR-009 · FR-002 · 引文差异说明 ③ · **裁定 17 ① ②**（本轮分析轮补充：三类通道对
  `update([])` 的上游反应**各不相同** ⇒ 等价落点是「步末调用哪些通道」）。

- **裁定 7（错误类型落 L2 · 捕获走基类 · 结构化字段 · 不进公开面）**：
  `EmptyChannelError`（继承 `FreegraphError`）与 `InvalidChannelUpdateError`
  （继承 `FreegraphError` **且** `ValueError`）MUST 定义在 **L2**（`src/freegraph/runtime/`），
  MUST NOT 进入契约层 18 符号面 / 门面 7 符号面 ⇒ **公开面零变更**；
  用户侧 `except FreegraphError` MUST 捕获到二者；需要读结构化字段的上层 MAY 从
  `freegraph.runtime` import 具体子类（**L2 子包** · 与 B4F1 裁定 14 同一口径）。
  **落点**：FR-017 · SC-018 · Assumptions「冻结面零改动」。

- **裁定 8（schema → 通道的映射规则）**：
  ① 通道规格标注「有归约器」⇒ `BinaryOperatorAggregate`（归约器 = 规格里的**同一引用** · 身份判定）；
  ② 通道规格标注「无归约器」⇒ `LastValue`；
  ③ **路由通道 ⇒ `EphemeralValue`，但 MUST NOT 由 schema 推导** —— 路由通道**不是 schema key**
  （它承载的是「条件边的判定结果」· C7 / C8）⇒ MUST 支持**显式请求**创建；
  ④ 映射 MUST **保序**（按 schema 的 key 顺序），每个 key 恰产出一个通道。
  **上游对照**：`langgraph/graph/state.py:1850-1873`（`_get_channel`：先剥 `Required`/`NotRequired`
  → 有归约器走 `_is_field_binop` → 否则 `LastValue` 兜底 `:1871-1873`）。
  **落点**：FR-012 · SC-008。

- **裁定 9（通道只持纯数据 + 归约器引用）**：
  通道 MUST 只持有：**schema key** / **值类型** / **当前值** / **归约器引用**。
  MUST NOT 持有或感知：节点、图结构、运行配置、调度信息、时钟、文件句柄、连接、协程、锁。
  **落点**：FR-013 · SC-009。

- **裁定 10（归约器按引用持有）**：
  归约器 MUST 按引用持有（MUST NOT 包装 / 复制 / 部分应用）⇒ `channel.reducer is operator.add` MUST 成立。
  **落点**：FR-014 · SC-010。

- **裁定 11（依赖与 I/O 纪律 · 零副作用）**：
  只依赖**标准库**；MUST NOT import `langchain` / `langchain-core` / `langgraph*` / `langsmith` /
  `pydantic` / `typing_extensions`；MUST NOT 读环境变量；零出站、零文件 I/O；
  导入本模块 MUST NOT 产生 import 副作用（`sys.modules` 增量中非标准库条目数 == 0）。
  **落点**：FR-015 · SC-005。

- **裁定 12（层纪律 · ARCH-1 / ARCH-3）**：
  新增代码 MUST 落在**已登记**的 L2 路径（`src/freegraph/runtime/` · 层注册表已登记）⇒
  层注册表**零改动**；L2 MUST 只向下依赖 L1（`freegraph.contracts`），MUST NOT import L3 / L4 / L5。
  **落点**：FR-016 · SC-011。

- **裁定 13（不越界）**：
  本 feature MUST NOT 实现：稀疏状态读取（B5F2）· 调度循环 / super-step（B7F1）·
  `StateGraph` 构建器（B6F1）· checkpoint 写入与通道复制（B14F1）· `Topic` / `Barrier` 等通道类型 ·
  `add_messages` 等 LangChain 特有归约器（freechain 层）· `Overwrite` 旁路值。
  **落点**：FR-018 · Out of Scope。

- **裁定 14（纯单元可测 ⇒ 覆盖率与负向用例要求最高 · 人工门禁 + 证据门禁）**：
  本 feature **没有图可跑** ⇒ 判据 MUST 全部以单元测试落地，且覆盖率取证 MUST 达 100%（行 + 分支），
  取证 MUST 在**开发期**完成并记入人工验证记录（v1.0 依赖面为零 ⇒ MUST NOT 把覆盖率工具写进仓库依赖声明）；
  人工验证记录 MUST 落 `harness/verification/B5F1/manual-verification.md`（**五段式**），
  并含**来源覆盖表**（每条判据标注上游 `路径:行号` + 核实版本 / 澄清条号 / 宪法条款号）。
  **落点**：FR-019 · FR-020 · FR-021 · SC-013 · SC-014 · SC-015。

- **Q4（`/speckit.clarify` 第二轮 · 下游可依赖的契约冻结范围）** → **A（全冻结）** ——
  **问题**：下游的 **B5F2**（稀疏读取）· **B7F1**（调度循环）· **B8F1**（路由）三个 feature 都要直接使用
  通道类；构造签名、属性名、schema→通道的映射入口函数名，要不要现在**逐字冻结**成跨 feature 契约？
  **候选**：A 全冻结（选定）· B 只冻结四个操作（构造 / 属性 / 入口名留给 plan）·
  C 冻结构造与属性、入口名留给 plan。
  **理由**：① 这三个下游 feature **都还没开工** ⇒ 现在冻结的返工成本最低，等它们各写完再统一
  就要改三处；② 与仓库既有惯例一致（B1F1 四个核心类型 / B2F1 五个协议与五个纯数据类 /
  B4F1 六个字段名 **全部逐字冻结**）；③ 冻结发生在 **L2 内部 API** 内
  （`freegraph.runtime`）⇒ **不触碰**契约层 18 符号面与门面 7 符号面，公开面仍零变更。
  **落点**：FR-002（新增「构造签名与属性名」冻结表）· FR-012（新增「映射入口」冻结）·
  Key Entities「通道（抽象）」· **新增 SC-019** · 追溯表 FR-002 / FR-012 行。

- **Q5（`/speckit.clarify` 第二轮 · `update()` 的返回值语义）** → **A（本次写了值即真）** ——
  **问题**：写入操作 `update()` 的布尔返回值，应该表示「本次调用写了值」还是「通道的值真的变了」？
  **候选**：A 本次写了值即真（选定）· B 值真的变了才算真 · C 不返回布尔、只返回 `None`。
  **理由**：① 上游同一信号的语义是「**这次有写入**」（`last_value.py:67` · `binop.py:144` ·
  `ephemeral_value.py:68`），而上游调度层用它判断「本步通道是否被更新、要不要触发下游任务」
  （`pregel/_algo.py:319-324`）⇒ **与上游逐字同构**是唯一安全解；
  ② B 会让「写了但值相同」的通道**不触发下游任务**（静默调度差异），
  C 则把这个现成信号丢掉、把差异点留给 B7F1 自己再造一个。
  **落点**：FR-002（`update` 行返回值口径 + 📌 口径说明块）· **新增 SC-020** · 追溯表 FR-002 行。

- **Q6（`/speckit.clarify` 第二轮 · A1 的折叠基准起点）** → **A（从通道初始值（空值）起折）** ——
  **问题**：验收判据 A1 里「逐次归约」的折叠起点，应从**通道初始值（空值）**起，还是从**第一个写入值**起？
  **候选**：A 从初始值起折（选定）· B 从首值起折 · C 两条基准都要求成立。
  **理由**：① 上游的真实语义是 `operator(current, new)`，而 `current` = **写入前的通道值**
  （首次即空值）⇒ A 与上游 `binop.py:143` **逐字同构**，是唯一不会让判据本身失真的写法；
  ② 在 `operator.add` + 列表这个例子里 A 与 B **结果相同**（元素相同）⇒ 提示词 A1 的字面表述
  与 A **不冲突**；③ B 会在 `max` / `mul` 这类归约器上与上游分叉；④ C 把「哪些归约器与空值折叠等价」
  变成一道新的判断题，反而制造歧义。
  **落点**：SC-002（📌 折叠起点说明）· **新增 SC-021** · 追溯表 FR-005 行。

- **Q7（`/speckit.clarify` 第二轮 · 写入冲突错误的结构化字段）** → **A（key + received_count + expected_count）** ——
  **问题**：`InvalidChannelUpdateError` 的结构化字段该带哪些？
  **候选**：A `key` + `received_count` + `expected_count`（选定）· B 只带 `key` · C 再额外带上收到的值。
  **理由**：① B4F1 已踩过「字段太少 ⇒ 上层只能解析消息文本」的坑（消息措辞会变成事实上的 API 契约），
  故 MUST 把字段清单**逐字冻结**；② A 的三个字段恰好够上层分支处理，
  且 `expected_count`（恒为 1）让「一步只能写一个值」这条规则在错误里**自解释**；
  ③ C 会把用户数据卷进错误对象（可能含敏感内容）⇒ 明确排除；
  ④ 顺带把「继承关系」写死：`EmptyChannelError` **只**继承 `FreegraphError`
  （「读到无值」是正常信号，不应是 `ValueError`；上游亦只继承 `Exception`），
  `InvalidChannelUpdateError` 继承 `FreegraphError` **且** `ValueError`（与 B4F1 同款）。
  **落点**：FR-017（结构化字段表 + 继承关系写死）· SC-018（收紧）· 追溯表 FR-017 行。

- **Q8（`/speckit.clarify` 第二轮 · 规模 / 性能口径）** → **A（补可判定的规模口径）** ——
  **问题**：要不要给通道补一条「规模 / 性能口径」（禁止随 schema key 数线性劣化）？
  **候选**：A 补可判定的规模口径（选定）· B 不补 · C 只写定性描述。
  **理由**：① 下游 **B7F1** 的调度循环会对**每个通道**做写入与读取 ⇒ 通道一旦不小心扫整张状态表，
  性能会随 key 数线性劣化，而这种劣化在「key 少」的测试里**看不出来**；
  ② 判据 MUST 用**计数探针**（触及次数）而不是**墙钟耗时**（CI 机器快慢差异 ⇒ 假红）——
  这与仓库既有「零出站断言用 socket 监测夹具」的取样思路一致；
  ③ 结构性口径（MUST NOT 持有其它通道 / 状态表引用）比时间口径更稳：它让「遍历全体 key」
  在**结构上不可能**，而不是靠测出来；
  ④ C 的「常数级」在无人给判据时会退化成各人各解 ⇒ 不采用。
  **落点**：FR-013（新增 ②③ 规模口径 · 裁定 17 ③ 补白名单判据）· **新增 SC-022** · 追溯表 FR-013 行。

- **Q9（`/speckit.clarify` 第三轮 · 三类通道的初始状态）** → **A（按类型分三档写死）** ——
  **问题**：三类通道的初始状态（「从没写过」时算「有值」还是「无值」）统一怎么定？
  **候选**：A 按类型分三档（选定）· B 所有通道初始一律「无值」· C 所有通道初始一律「有值」。
  **理由**：① **本条同时收敛一处现存的口径冲突** —— SC-004 原写「从未写入 ⇒ 无值」，
  而 FR-006 写「归约型通道自始有值（空值）」，二者对归约型通道**互相矛盾** ⇒ 必须定一个；
  ② A 与上游**逐字同构**，并保留上一轮 Q2 的裁定与那条实测证据（Q8 契约 C4 行：
  「`NODE_INPUT_KEYS: ['messages']`」⇒ 归约型 key **自始**在节点入参里）；
  ③ B 会推翻 Q2 且改变 C4 的入参形状；C 会推翻 C3 的覆盖语义起点，且让「从未写过的 key」
  也进节点入参 ⇒ C4 失守。
  **附带定论**：`clear()` 的终态一律是「**无值**」（归约型通道清空后**不**回到初始空值）；
  v1.0 **不提供**「恢复到初始状态」的操作 —— 将来 checkpoint 回滚（**B14F1**）若需要，
  再另立**独立**操作，MUST NOT 复用 `clear()`。
  **落点**：**新增 FR-022** · SC-004（口径修正 + ③ 清空终态）· **新增 SC-023** ·
  Edge Cases +1 条（归约型通道被清空）· 追溯表 FR-011 / FR-022 行 + 反向覆盖注记。

- **Q10（`/speckit.clarify` 第三轮 · 谁能写通道 / 要不要线程安全）** → **A（只允许调度层写 · 不承诺线程安全）** ——
  **问题**：通道对象谁能写？以及要不要承诺线程安全？
  **候选**：A 只允许调度层写 + 不承诺线程安全（选定）· B 要求线程安全 · C 不写这条边界。
  **理由**：① 提示词 §1 的立意是「状态的写入**只有一条路径**」——若用户能直接抓通道来写，
  就等于**绕过**了「覆盖 / 归约 / 冲突判定」这唯一一处实现，提示词想消除的那类静默破坏
  会从后门回来 ⇒ 这条边界正是本 feature 该收敛的东西；
  ② v1 的写入只发生在**单线程**调度循环里（B7F1），加锁属**提前优化**，且会让
  「通道只能被单线程用」这条事实蒙上歧义；
  ③ 「不写」等于默认允许 ⇒ C 不采用。
  **附带定论**：通道 MUST **NOT** 引入任何同步原语（与「只持纯数据」一致）；
  通道 MUST **NOT** 出现在契约层 / 门面符号面 ⇒ 「用户直接写通道」在公开面上**不可达**。
  **落点**：**新增 FR-023** · **新增 SC-024** · Edge Cases +2 条 · 追溯表 FR-023 行。

- **Q11（`/speckit.clarify` 第三轮 · 通道存值时复制不复制）** → **A（浅引用 · 不复制）** ——
  **问题**：通道存用户写入的值时，是直接存原对象，还是复制一份？
  **候选**：A 浅引用不复制（选定）· B 容器类做浅拷贝 · C 深拷贝。
  **理由**：① 上游是**直接存原对象**（`last_value.py:66` 的 `self.value = values[-1]`；
  `binop.py:143` 存的是**归约器的返回值**）⇒ A 是与上游同构的唯一解；
  ② B / C 会让「节点返回的对象就是状态里的对象」这条直觉失效，且 C 引入
  「对象不可拷贝 ⇒ 写入失败」这种上游没有的失败模式；
  ③ A 的副作用（用户就地修改会反映到通道持有的值上）是 **Python 的常规引用语义**、
  **不是缺陷** ⇒ 写进 spec 说明即可，MUST NOT 由通道「修正」。
  **落点**：**新增 FR-024** · **新增 SC-025** · Edge Cases +2 条 · 追溯表 FR-024 行。

- **Q12（`/speckit.clarify` 第三轮 · 构造期的防御性校验）** → **A（构造期失败 · 用内置异常）** ——
  **问题**：通道构造时参数不合法（如归约器不可调用），要当场报错吗？用什么错？
  **候选**：A 构造期失败 + 内置 `TypeError` / `ValueError`（选定）· B 新增第三个 L2 错误类型 ·
  C 不校验。
  **理由**：① 上一轮冻结了构造签名 ⇒ 通道可被**直接实例化**，这条路径必须有人管；
  「非法输入 MUST 显式失败」是本仓库既有立场（B4F1 裁定 1）⇒ C 不采用；
  ② 这是「**调用方用错了 API**」的编程错误，不是运行期状态问题 ⇒ 用内置异常恰当；
  为它开一个内核错误类型会**扩大公开面**且要同步异常族文档与门禁快照 ⇒ B 不采用；
  ③ `InvalidChannelUpdateError` 的语义**只**覆盖「写入冲突」，复用会污染它 ⇒ 明确禁止复用；
  ④ 顺带定论：通道层 MUST **NOT** 重做**二元性校验**（B4F1 已做）——
  重复校验就是**第二个判定点**，违背「收敛」。
  **落点**：**新增 FR-025** · **新增 SC-026** · Edge Cases +2 条 · 追溯表 FR-025 行。

- **Q13（`/speckit.clarify` 第三轮 · 独立验收脚本）** → **A（补落 `acceptance.py`）** ——
  **问题**：要不要给本 feature 补一份独立验收脚本 `harness/verification/B5F1/acceptance.py`
  （一条命令跑完全部验收判据）？
  **候选**：A 补落（选定）· B 不落（只交 pytest + 人工记录）。
  **理由**：① `harness/verification/README.md` 标注该脚本**可选**，但同时明确记着
  **B4F1 当初被判为「不落」，是发起者要求「一条命令跑完全部验收」之后才补上的**——
  本 feature 的判据形态（纯计算 · 无图可跑 · 零第三方依赖）与 B4F1 **完全同款** ⇒ 应同样补落；
  ② 评审者不必自己拼 pytest 命令；
  ③ 该脚本**不替代** pytest 断言与门禁脚本（后者是机器门禁，前者是面向人的同口径对照）。
  **落点**：**新增 FR-026** · **新增 SC-027** · 追溯表 FR-026 行（判据 A1–A3）。

- **Q14（`/speckit.analyze` 轮 · 覆盖率判据的**范围**）** → **A（只管本 feature 新增代码）** ——
  **问题**：SC-015 的「行 / 分支覆盖 100%」到底管多大范围？
  **候选**：A 只管本 feature 新增/修改的代码（选定）· B 整个 `runtime/` 包必须 100% ·
  C 先给 B4F1 补基线再谈本 feature。
  **理由**：① **实测事实**：B4F1 **从未设过**行/分支覆盖判据、**无 100% 基线**
  （grep 其 spec / tasks 无「行覆盖」）⇒ 按 B 的口径，B5F1 会被前一个 feature 的历史债**阻断**；
  ② 「本 feature 交付到位没有」本就该只看**本 feature 的代码**；
  ③ C 会让本 feature 的判据在基线出来前**悬空** ⇒ 不采用。
  **落点**：SC-015（判据收窄 + 📌 口径边界）· FR-019 ②（同步）· `tasks.md` T036（取证命令两个数字）。

- **Q15（`/speckit.analyze` 轮 · 「持有」的判定口径 + 规模探针 + 参数化证据）** → **A（口径写死 + 探针写死 + 纳入参数化测试）** ——
  **问题（三处）**：① FR-013 / SC-009 的「通道实例**持有**的属性 ⊆ {4 项}」在实现用 `__slots__` 私有槽时**不可判定**
  （`vars()` 不存在、`dir()` 含方法与继承属性）；② SC-022 的「触及的状态条目数」**没给探针**；
  ③ 立项书 **S5 ③**「属性 / 参数化测试：枚举 reducer 类型 × 通道组合」**无承接方**。
  **候选**：① A 两个信号（公开 property 集合 + 实例槽位集合）· B 只写公开属性 · C 只写槽位；
  ② A 探针 = `len(gc.get_referents(channel))`（选定）· B 计时 · C 数行；
  ③ A 纳入 B5F1（选定）· B 登记到 B5F2/B8F1 · C 轻量抽样。
  **理由**：① 三个候选里只有 A 能**同时**表达「对外可见的 4 个属性」与「物理上只牵住 4 个槽位」
  （research D-02 的实现形态已定 `__slots__`）⇒ 断言写法唯一；
  ② 计时在 CI 上**假红**、数行**耦合实现细节** ⇒ 只有结构探针既稳又可判定（research D-12 已实测
  N=1/100/1000 恒定）；③ B5F1 是「通道 × 归约器」的**唯一落点** ⇒ S5 第三层证据 MUST 落在此；
  B 的「登记到 B5F2/B8F1」不成立（那两个 feature 的**差分夹具**是「同一张图跑两个框架」，
  **不等于**「枚举 reducer × 通道的组合」）。
  **落点**：FR-013 ① · SC-009 · SC-022 ③（探针逐字冻结）· FR-002 表（「属性 · `value`」的无值行为 +
  「抽象基类构造」行的不可实例化注）· SC-005（写死导入 `freegraph.runtime`）·
  **新增 FR-027 / SC-028**（参数化组合测试）· `tasks.md` T031（新增任务）· research **D-16**。
  > **📌 本轮分析轮的补充（裁定 17）**：① ② 的口径**已按裁定 17 收紧** ——
  > ① 追加「子类 MUST NOT 引入新槽」（否则 `__dict__` 破防）+ MRO 收集 `property` 的写法；
  > ② 追加**引用类型白名单**为主判据（计数探针**降为辅助** —— 实测其对「持有状态表」不敏感）；
  > ③ 的落点不变。

- **裁定 15（覆盖率判据的范围 = 只管本 feature 新增/修改的代码）**：
  SC-015 / FR-019 ② 的「行 / 分支覆盖 == 100%」MUST 写死为「**本 feature 新增/修改的代码**」
  （`channel.py` / `mapping.py` 全文 + `errors.py` / `__init__.py` 的**新增部分**）；
  `src/freegraph/runtime/` **整包**的覆盖率 MUST **一并记录**、但 MUST **NOT** 作为**阻断判据**。
  **依据**：① **实测事实** —— B4F1 **从未设过**行/分支覆盖判据、**无 100% 基线**
  （其 spec / tasks 无「行覆盖」字样）⇒ 若按整包判，B5F1 会被**前一个 feature 的历史债阻断**；
  ② 「本 feature 交付到位没有」本就该只看**本 feature 的代码**；
  ③ 澄清轮 **Q14** 的选定项（候选 A）。
  **落点**：SC-015（判据 + 📌 口径边界）· FR-019 ② · plan Constraints 表 · tasks **T036** ·
  quickstart §8 ③。

- **裁定 16（「持有」的口径写死 + 规模探针写死 + 立项书 S5 ③ 的落点 = 本 feature）**：
  ① **「持有」**（FR-013 / SC-009）MUST 写死为**两个**信号 —— **公开**属性（4 个 `property`）集合
  **恰为** {`key`, `value_type`, `value`, `reducer`} **且** **实例槽位**集合
  ⊆ {`_key`, `_value_type`, `_value`, `_reducer`}（实现用 `__slots__` ⇒ `vars()` 不存在、
  `dir()` 含方法与继承属性 ⇒ 二者**均不可**作判据）；
  ② **规模探针**（SC-022 ③）MUST **逐字冻结** = `len(gc.get_referents(channel))`
  （MUST **NOT** 用墙钟耗时 —— CI 假红；MUST **NOT** 数「执行了多少行」—— 耦合实现细节）；
  ③ 立项书 §4.2 **S5**「语义等价」的**第三层证据**（「属性 / 参数化测试：枚举 reducer 类型 × 通道组合」）
  **纳入本 feature** ⇒ 新增 **FR-027 / SC-028**（组合数 ≥ 12 · **MUST NOT** 用 `skip` / `xfail` 掩盖）。
  **依据**：① ①② 均为**可判定性**的补齐（其余 SC 都给了具体口径，唯独这两条没有）；
  ③ S5 第三层证据此前**无承接方**（其落点说明只把**差分夹具**指给 B5F2 / B8F1，而差分夹具是
  「同一张图跑两个框架」≠「枚举 reducer × 通道的组合」），而 B5F1 是「**通道 × 归约器**」的
  **唯一落点** ⇒ MUST 落在此；澄清轮 **Q15** 的选定项。
  **落点**：FR-013 ① · SC-009 · SC-022 ③ · **FR-027 / SC-028** · contracts I-1 / I-2 ·
  data-model I-1 / I-2 · tasks **T029 / T031** · research **D-16** · plan Constraints 表。

- **裁定 17（清空语义 = 三类一律「无值」；上游等价落在「步末调用哪些通道」· 本轮分析轮补）**：
  ① **清空语义统一**：三类通道的 `clear()` MUST **一律**把通道清到「无值」（FR-009 · FR-022 ③ ·
  SC-004 ③ · SC-023 ④ · contracts I-12）—— **覆盖型 MUST 覆写** `clear()`（此前 contract §3.1 写
  「无操作 ⇒ 值不变」，与 spec 的四处「清空后一律为无值」**互斥**，本裁定以 **spec 为上位文档**回修之）；
  ② **上游逐类实测**（research D-17）：上游**没有** `clear()`（`channels/base.py` 的 `BaseChannel`
  无该方法）⇒ 三类通道的「清空」在 freegraph 是**新增的显式操作**；上游的步末重置靠
  `update(EMPTY_SEQ)`（`pregel/_algo.py:326-334`），而**三类通道对 `update([])` 反应不同** ——
  `LastValue` no-op（`last_value.py:57-58`）· `BinOp` no-op（`binop.py:124-125`）·
  `EphemeralValue` 清空为 `MISSING`（`ephemeral_value.py:55-61`）；
  ⇒ **可观察语义等价的落点是「调度层在步末对哪些通道调用 `clear()`」**（**B7F1** 的职责）：
  步末 MUST **只**对**路由型**通道调用 `clear()`（覆盖型 / 归约型在步末**保留**其值，
  与上游 `update([])` 的 no-op 效果逐字同构）⇒ 落在 contract §7 `B-2` 与 `upstream-parity` 新增行；
  ③ **规模探针的补充判据**：SC-022 ① MUST 另以**引用类型白名单**判定（直接引用集合中 MUST NOT 出现
  `dict` / `SchemaSpec` / 其它 `Channel` 实例）—— 实测计数探针对「持有整张状态表」**不敏感**
  （N=1 与 N=1000 计数同为 6）⇒ 计数相等**降为辅助**判据；
  ④ **归约器调用次数 == 0** MUST 限定为**单值**写入（上游「无值 + 多值」时首个直存、其余仍归约 ·
  实测 `operator` 被调 1 次 · `binop.py:126-128` + `:143`）；
  ⑤ **分支覆盖 MUST 以 `--branch` 取证**（无 `--branch` 时 `coverage report` 不输出 Branch 列 ⇒
  分支覆盖无从判定）；「新增部分」MUST 以**差分口径**判定（`git diff -U0` 的新增行号 ∩
  `coverage json` 的 `executed_lines` / `executed_branches`）—— 文件级 report 无法区分既有行与新增行。
  **依据**：本轮 `/speckit.analyze` 的 20 项发现中，①②③④⑤ 均属**可判定性 / 上游等价**的补齐
  （与 Q8 / Q14 / Q15 同一性质）；**无**任何一条要求改变本 feature 的**交付面**或**语义方向**。
  **落点**：FR-002（默认实现的括注）· FR-006 ① · FR-007 ② · FR-009（重写为三类统一）· FR-012 ② ·
  FR-013 ① · FR-019 ② · SC-004 ③ · SC-007 · SC-022 ①② · SC-023 ④ · contracts §1 / §2.2 / §3.1 /
  §3.2 / §6（I-2 / I-12）/ §7（`B-2`）· upstream-parity **P-12 / S-05** · data-model §2.1 / §3.1 /
  §3.2 / §3.3 / §4（I-1 / I-2 / I-10 / I-12）· research **D-17** · tasks **T007 / T012 / T015 / T019 /
  T024 / T029 / T036** · plan Constraints 表 · quickstart §7 / §8 ③。

### 引文差异说明（与引文的逐条差异 · 供人工评审核对）

| # | 引文表述 | 本 spec 的口径 | 理由 |
|---|---|---|---|
| ① | FR-001「读取（get / read）」 | **冻结为 `get`** | 名字是跨 feature 契约（B5F2 / B7F1 / B8F1 都要 import）⇒ 只留一个（裁定 1） |
| ② | FR-003「首次写入时 `current` 取该通道的『空值』语义」 | **拆成两条分支**（可实例化 ⇒ `reducer(空值, new)`；不可实例化 ⇒ 直存 `new`） | 上游本就是两条分支（`binop.py:89-92` + `:126-128`）；「统一成一种」都会与上游不等价（Q2） |
| ③ | FR-004「每次 super-step 结束时被清空」 | **通道只提供显式 `clear()`**（三类一律 ⇒ 无值）；**步末调用哪些通道由调度层决定**（步末**只**清路由型） | 通道 MUST NOT 感知 super-step 边界（提示词 FR-006 的纪律）；上游用「`update(空序列)`」达成同一可观察效果（裁定 6 / 裁定 17 ②） |
| ④ | SC-003「不是 `None` 冒充有值」 | **「无值」= 判定为假 + 读取抛错**（两个正交信号） | 与上游同构；`None` 与「无值」严格可分（Q3 / 裁定 5） |
| ⑤ | §1「通道是状态的唯一读写单元」 | 本 feature 交付**通道层**；「唯一读写单元」在 **B7F1 调度落地**后成立 | 提示词 §8 边界：本 feature 无图可跑，调度属 B7F1 |
| ⑥ | §7「路由专用 → Ephemeral」 | 路由通道**不由 schema 推导**，MUST 支持**显式请求**创建 | 路由通道不是 schema key（C7 / C8 的判定结果是运行期产物）⇒ 裁定 8 ③ |

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 计数型 key 每次被覆盖（Priority: P1）

作为用户，我的 schema 里有 `llm_calls: int`（**无归约器**）。我希望节点写 `llm_calls: 1` 之后，
下一个节点读到的是 `1` 而不是 `2`——以便 `llm_calls` 真的是「调用了几次」这个计数，
而不是一个越滚越大的累加总数。

**Why this priority**: 这是本 feature 的**小目标本体**（立项书 §5.2 的 B5F1 小目标：
「无归约器 key 被覆盖」）⇒ 不成立则整个 B5 功能块不成立。
且它是 `harness/demo/target.py:81`（`state.get('llm_calls', 0)`）能工作的前提之一。

**Independent Test**: 拿一个「无归约器」通道连续写入两个不同值（**两次独立的写入调用**），
断言读取结果是**后者**；再断言该通道**从未调用过任何归约器**。

**Acceptance Scenarios**:

1. **Given** 一个「无归约器」通道（值类型 `int`），**When** 写入 `1` 再写入 `2`，
   **Then** 读取结果 == `2`（**不是** `3`、不是 `1`）。
2. **Given** 同一通道，**When** 只写入 `1`，**Then** 读取结果 == `1`，
   且该通道的归约器**为空**（从未有过归约器被调用）。
3. **Given** 同一通道，**When** 在**一次**写入调用里给出两个值，
   **Then** MUST **显式失败**（抛出可捕获的通道更新错误），MUST NOT 静默取末值。
4. **Given** 同一通道，**When** 用**空**写入序列调用写入，**Then** 通道值**保持不变**，
   且该次写入**报告为「无变化」**。

---

### User Story 2 - 消息型 key 累积追加（Priority: P2）

作为用户，我的 schema 里有 `messages: Annotated[list, operator.add]`。我希望两个节点先后写入消息后，
读取结果是**拼接后的完整列表**——以便对话历史不会被后一次写入冲掉。

**Why this priority**: 这是本 feature 的**小目标本体**（立项书 §5.2 的 B5F1 小目标：
「归约器 `operator(current, new)` 语义一致」）⇒ 不成立则整个 B5 功能块不成立。
它同时是「有归约器 ⇒ 归约」这条契约（C2）的**唯一**载体。

**Independent Test**: 拿一个带 `operator.add` 归约器的通道写入两次，断言读取结果
**逐元素等于** `operator.add` 对同一序列的**逐次归约**结果。

**Acceptance Scenarios**:

1. **Given** 一个带 `operator.add` 归约器、值类型为 `list` 的通道，
   **When** 先写入 `[m1]` 再写入 `[m2]`，**Then** 读取结果 == `[m1, m2]`
   （**逐元素相等**，且**不含**任何多余的前缀元素）。
2. **Given** 同一通道，**When** 检查其归约器，**Then** 它**就是** `operator.add` **本身**
   （**身份**判定，不是相等判定）—— 任何包装 / 复制都会让本条失败。
3. **Given** 一个带归约器、值类型为 `int` 的通道，**When** 写入 `5` 再写入 `3`，
   **Then** 读取结果 == `8`（`reducer(5, 3)`）⇒ 归约**对累计值**同样成立，
   不是只对列表成立。
4. **Given** 一个带归约器的通道，**When** 归约器在归约过程中抛错，
   **Then** 该异常 MUST **向上传播**，且通道的值 MUST **保持不变**（失败不留半写状态）。

---

### User Story 3 - 路由结果不跨轮残留（Priority: P3）

作为实现者，我希望**路由通道**的判定结果在每个 super-step 结束后被清空，从而第二轮的路由
不受第一轮影响——以便「上一轮选了 A 分支」不会让「本轮本该选 B 分支」被历史污染。

**Why this priority**: 路由污染是**静默**的分支错误：图会走错分支，但没有任何报错。
它供 **B8F1**（条件边路由）使用 ⇒ 本 feature 只需交付「可清空的通道」这一件东西，
**清空时机**由调度层决定。

**Independent Test**: 往路由通道写一个值 ⇒ 触发清空 ⇒ 断言通道回到「无值」
（判定为假 + 读取抛错），且**不是**上一次的值、也**不是** `None` 冒充有值。

**Acceptance Scenarios**:

1. **Given** 一个路由通道，**When** 写入一个判定结果，**Then** 读取结果 == 该判定结果。
2. **Given** 同一通道，**When** 触发清空，**Then** 通道回到「**无值**」——
   「有值」判定为假，且读取**抛出**通道空错误（MUST NOT 返回上一次的值、MUST NOT 返回 `None`）。
3. **Given** 同一通道，**When** 清空**之后**再写入一个新值，**Then** 通道重新变为「有值」，
   且新值**就是**刚写入的那个（清空**不**留下残余状态）。
4. **Given** 同一通道，**When** 在**一次**写入调用里给出两个值，**Then** MUST **显式失败**
   （路由判定结果是单值的 ⇒ 两个值是用户错误）。

---

### User Story 4 - 状态语义只有一处实现点（Priority: P4）

作为实现者，我希望**所有**状态的写入、合并、读取都经由**同一个通道接口**，
以便「覆盖 vs 归约 vs 清空」这条语义**只有一处**实现——将来出问题时，
「归约器覆盖规则写错」这类静默破坏会被**限制在一个地方**，而不是散落在调度层、读取层、构建层。

**Why this priority**: 这是本 feature 的**架构收益**（提示词 §1「收敛」），也是 **B5F2 / B7F1 / B8F1**
能安全复用同一套语义的前提。放在 P4 是因为它**依附于** P1–P3 的三类实现：
抽象先立，三类实现再各自落位。

**Independent Test**: 写一个**只依赖通道抽象**的第三方通道实现（测试内自定义），
断言它能被同一个映射入口创建、被同一套读取 / 清空流程使用——证明抽象**真的**是可替换的实现单元。

**Acceptance Scenarios**:

1. **Given** 通道抽象的四个操作，**When** 用一个**自定义**子类实现它们，
   **Then** 该子类 MUST 能被创建、被写入、被读取、被清空，且**不需要**改动抽象或既有三类通道。
2. **Given** 任意通道实例，**When** 检查它持有的东西，**Then** 它 MUST **只**持有
   schema key、值类型、当前值、归约器引用——MUST NOT 持有节点、图结构、运行配置、时钟或句柄。
3. **Given** 一份 schema 的解析结果，**When** 按 schema key 映射到通道，
   **Then** 「有归约器」的 key ⇒ 归约型通道、「无归约器」的 key ⇒ 覆盖型通道、
   **每个 key 恰一个**通道、且映射顺序与 schema 的 key 顺序**一致**。
4. **Given** 任意通道，**When** 读取一个「无值」通道，**Then** MUST 抛**明确的通道空错误**
   （MUST NOT 静默返回 `None`）⇒ 读取方**永远**能区分「无值」与「值为 `None`」。

---

### Edge Cases

- **「无归约器」通道写入 `None`**：`None` 是**合法值** ⇒ 写入后通道「**有值**」，
  读取返回 `None`；这与「从未写入过的空通道」**严格可区分**（裁定 5 · SC-004）。
- **「无归约器」通道在一次写入调用里收到两个值**：MUST 抛 `InvalidChannelUpdateError`
  （**不**静默取末值）—— 两个节点在同一步写同一个 key 是**用户错误**，值得显式暴露（裁定 2）。
- **写入调用给出**空**序列**：一律**无操作**（返回「无变化」），通道值 MUST 保持不变。
  > **📌 机制差异登记**：上游对「本步无写入」的通道调用 `update(空序列)`
  > （`langgraph/pregel/_algo.py:326-334`）——freegraph 的 `update([])` 是**纯无操作**，
  > 清空一律走 `clear()`（裁定 6）。
- **归约型通道的值类型**不可实例化**（如 `typing.Any`、抽象类、联合类型）：
  通道**初始为「无值」**；**首次写入直存新值**（**单值**写入时归约器调用次数 == **0**）；
  第二次写入才进入归约（裁定 3 / 4）。
- **归约型通道的值类型**是抽象容器**（`collections.abc.Sequence` / `Set` / `Mapping` 及其可变版本）：
  MUST 先映射到具体类型再取空值（`Sequence → list` · `Set → set` · `Mapping → dict`）⇒
  空值分别为 `[]` / `set()` / `{}`（上游 `binop.py:83-88`）。
- **值类型带 typing 包装**（`Annotated[...]` / `Required[...]` / `NotRequired[...]`）：
  空值推导 MUST **先剥离**包装（上游 `_strip_extras` 口径 · `binop.py:22-28`）⇒
  `Required[list]` 的空值是 `[]` 而不是「无值」。
- **归约器抛错**：异常 MUST 向上传播；通道值 MUST **保持不变**（写入失败不留半写状态）。
- **归约器不是二元函数**（签名不符）：**通道不做校验** —— 二元性是 **B4F1 解析期**的责任
  （B4F1 FR-004 / FR-007 ②）⇒ 运行期只表现为调用时的 `TypeError`（向上传播）。
  > **📌 口径**：通道 MUST NOT 自造一套二元性校验（会形成第二处判定点，违背「收敛」）。
- **归约器返回值是 `None`**：通道值变为 `None`，但通道仍「**有值**」。
- **两个归约型通道的值类型相同**：各自的空值 MUST 是**独立实例**（两个 `list` 型通道 MUST NOT
  共享同一个空列表）⇒ 一个通道的归约 MUST NOT 污染另一个（FR-006 ④）。
- **归约器有状态**（闭包 / 可变默认参数）：按引用持有并**按序**调用；状态归用户负责，
  通道 MUST NOT 复制 / 重置归约器状态。
- **同一个归约器被两个 key 共用**：两条通道各自持有**同一引用**。
- **归约型通道被清空**：清空后 MUST 停在「**无值**」，**不回到**初始空值
  （v1.0 无「恢复到初始状态」的操作 —— FR-022 ③）；此后写入按 FR-007 的情形 ① 处理
  （此时通道**无值** ⇒ 首次写入**直存新值**（**单值**写入时归约器调用次数 == **0**））。
- **覆盖型通道被清空**：清空后 MUST 停在「**无值**」（FR-009 · 三类一律），
  且**不回到**「写入前那个值」——`clear()` 不是「撤销最后一次写入」。
- **路由通道连续清空两次**：第二次 MUST 报告「无变化」（幂等 · 不抛错）。
- **路由通道清空后立即写入**：新值生效，通道恢复「有值」——清空**不**留下残余状态。
- **路由通道在一次写入调用里收到两个值**：MUST 抛 `InvalidChannelUpdateError`。
- **通道的 key 为空串**：合法（内部通道可以没有 schema key）⇒ 错误消息里的 key 名可能为空串，
  但错误对象 MUST 仍带结构化字段（key + 原因）。
- **通道不感知运行期**：通道实例 MUST NOT 持有节点 / 图 / 运行配置 / 时钟 / 句柄（裁定 9）。
- **有人绕过通道直接改状态**：MUST **无路可走** —— 通道不是公开 API（不在契约层 / 门面符号面），
  且写入入口只有 `update()` 一个（澄清轮 Q10）⇒ 「绕过通道的写入路径」不存在。
- **两个线程同时写同一个通道**：**不被支持**（通道不承诺线程安全）⇒ v1 内核的调度循环
  MUST 保持**单线程**写入（FR-023 ②）。
- **用户就地修改了写入的那个对象**（例如 `state["messages"].append(x)`）：
  通道持有的值**会跟着变**（浅引用 · FR-024 ①）—— Python 的常规语义，MUST NOT 被通道「修正」。
- **写入一个不可拷贝的对象**：MUST **不抛错**（通道不做深拷贝 ⇒ 不存在「拷贝失败」这种失败模式）。
- **构造时传入不可调用的归约器**（如 `3`）：MUST 在**构造点**抛 `TypeError`
  （MUST NOT 拖到第一次写入才炸 · FR-025 ①）。
- **构造时传入「不是二元」的归约器**（如 `lambda a: a`）：MUST **NOT** 在构造期报错 ——
  二元性由 **B4F1** 判定，通道层不重复校验（FR-025 ④）；运行期表现为调用时的 `TypeError`。
- **上游版本漂移**：本 spec 引用的上游行号核实环境为 **`langgraph 1.2.11`**
  （实测于 CPython 3.12.3）⇒ 换版本后行号 MUST 重新核实，MUST NOT 凭记忆沿用（宪法原则 VIII）。

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001（通道抽象 · 唯一读写单元 · 可替换）**：系统 MUST 提供统一的**通道抽象**，
  作为状态读写的**唯一**实现单元；抽象 MUST 至少包含三类语义的操作 ——
  **写入**（把一批写入值并入通道）、**读取**（取回当前值）、**清空**（恢复到「无值」）——
  外加一个「有值 / 无值」判定。三类通道 MUST 承自该抽象，MUST NOT 各自另立一套读写路径
  （**收敛** · 提示词 §1）。抽象基类的类名 MUST 冻结为 `Channel`；三个实现类名 MUST 为
  `LastValue` / `BinaryOperatorAggregate` / `EphemeralValue`（裁定 1）。

- **FR-002（操作面 · 名字与语义逐字冻结）**：通道抽象 MUST 提供下列 **4** 个操作，
  **名字与语义逐字冻结**（跨 feature 契约 —— B5F2 / B7F1 / B8F1 据此消费）：

  | 操作 | 语义 | 返回 | 无值 / 异常行为 |
  |---|---|---|---|
  | `update(values)` | 把「本步的写入序列」并入通道 | `bool`：**本次调用是否写入了值** | 空序列 ⇒ **无操作**，返回假 |
  | `get()` | 取回通道当前值 | 当前值 | 「无值」⇒ 抛 `EmptyChannelError` |
  | `is_available()` | 判定「有值 / 无值」 | `bool` | **恒不抛错** |
  | `clear()` | 把通道恢复到「无值」 | `bool`：**是否发生状态变化** | 已是「无值」⇒ **无操作**，返回假 |

  调用方 MUST 仅凭该抽象使用通道；MUST NOT 依赖任何具体子类。
  `clear()` 的**默认实现 MUST 是无操作**（⇒ 未覆写它的**第三方自定义通道**在步末**不会**被清空）；
  但本 feature 的**三类通道 MUST 全部覆写**它（⇒ 清空后一律「无值」· FR-009）。

  > **📌 `update()` 返回值的口径（澄清轮 Q5）**：返回值 MUST 表示「**本次调用是否写入了值**」，
  > MUST **NOT** 被解释为「**通道的值是否发生了变化**」——
  > 写入序列**非空 ⇒ 恒为真**（哪怕归约后的新值与旧值**逐字相等**）；
  > **空序列 ⇒ 假**。
  > **理由**：上游的同一信号是「这次有写入」（`last_value.py:67` · `binop.py:144` ·
  > `ephemeral_value.py:68`），而上游调度层正是用它判断「本步这个通道是否被更新、
  > 要不要触发下游任务」（`langgraph/pregel/_algo.py:319-324`）⇒ 语义 MUST 与上游**逐字同构**，
  > 否则 B7F1 照抄上游用法时会出现「写了但值相同 ⇒ 不触发下游任务」的**静默调度差异**。
  > （对照：`clear()` 的返回值仍是「**状态是否真的变化**」——从「有值」清成「无值」为真，
  > 已是「无值」则为假。）

  **构造签名与属性名（同样逐字冻结 · 澄清轮 Q4）** —— 下游的 **B5F2 / B7F1 / B8F1** 都要直接使用通道类，
  故构造方式与属性名一并冻结，避免三个下游 feature 各挑一套名字：

  | 项 | 冻结内容 |
  |---|---|
  | 抽象基类构造 | `Channel(key: str, value_type: Any)` —— ⚠️ 该行冻结的是**子类**的**构造形状**；抽象基类本身**运行时不可实例化**（`abc.ABC` + `@abstractmethod`） |
  | `LastValue` 构造 | `LastValue(key: str, value_type: Any)` |
  | `BinaryOperatorAggregate` 构造 | `BinaryOperatorAggregate(key: str, value_type: Any, reducer: Callable[[Any, Any], Any])` |
  | `EphemeralValue` 构造 | `EphemeralValue(key: str, value_type: Any)` |
  | 属性 · `key` | `str` —— schema key（内部通道 MAY 为空串） |
  | 属性 · `value_type` | 值类型对象 —— **归约前的基类型 `T`**，与 B4F1 冻结的通道规格字段 `value_type` **同名同义** |
  | 属性 · `value` | 通道**当前值** —— MUST 以**只读**方式暴露（外部 MUST NOT 能改写；读取当前值一律走 `get()`）；**无值时 MUST 抛 `EmptyChannelError`**（与 `get()` **同义** —— MUST NOT 返回 `None`，否则会出现「有值 / 无值」之外的第三种语义 · SC-004） |
  | 属性 · `reducer` | 归约器**引用** —— `LastValue` / `EphemeralValue` 恒为**空**（不持有归约器） |

  ① 构造 MUST **无副作用**（MUST NOT 写日志 / 读环境变量 / 分配外部资源 / 发起 I/O）；
  ② `value_type` MUST **只**用于推导空值（FR-006）与承载类型信息，MUST NOT 用于**校验**写入值的类型
  （类型不匹配的处置属 **B7F3** 的入参校验）。

- **FR-003（`LastValue` · 覆盖语义 · C3）**：`LastValue` MUST 在写入时**覆盖**旧值
  （丢弃左值 · C3）：写入后通道的值 == 该次写入的值；读取 MUST 返回最近一次写入的值；
  MUST **从不**调用归约器（`LastValue` MUST 不持有归约器）。

- **FR-004（`LastValue` · 一步内多值 ⇒ 显式失败）**：`LastValue` 在**一次** `update` 调用中
  收到多于一个值时 MUST **显式失败**（抛 `InvalidChannelUpdateError`），
  MUST NOT 静默取末值、MUST NOT 静默丢弃多余值。空序列 MUST 是无操作（FR-002）。

- **FR-005（`BinaryOperatorAggregate` · 归约语义 · C2）**：`BinaryOperatorAggregate` MUST 在每次写入时
  计算 `new_value = reducer(current, new)` 并把 **`new_value`**（不是 `new`）作为通道的新值保存；
  `current` MUST 取**写入前**通道的值。归约 MUST **按序**进行（序列中的值依次与当前值归约）。

- **FR-006（`BinaryOperatorAggregate` · 空值推导）**：`BinaryOperatorAggregate` MUST 在构造时按其
  **值类型**推导「空值」，顺序 MUST 为：
  ① **剥离** `Annotated` / `Required` / `NotRequired` 包装（逐层剥到实类型）；
     > **📌 剥离的适用范围（澄清轮 Q15 补 · research D-05 / D-17）**：剥离**仅**发生在**空值推导**
     > （`_derive_empty_value`）内部；通道暴露的 `value_type` 属性 MUST **原样**等于 B4F1 的
     > `ChannelSpec.value_type`（实测 `Annotated[Required[list], op]` ⇒ B4F1 给出
     > `typing.Required[list]` —— **顶层** `Required` 不递归剥离 · research DR-9）⇒
     > 二者的**区别仅在「推导用实类型」vs「暴露原样类型」**，MUST NOT 把暴露值也剥掉。
  ② **抽象容器映射**：`collections.abc.Sequence` / `MutableSequence` → `list`；
     `Set` / `MutableSet` → `set`；`Mapping` / `MutableMapping` → `dict`；
  ③ **尝试构造空实例**：成功 ⇒ 该通道的**初始值** = 该空实例（且通道自始「**有值**」）；
     失败（抛任何异常）⇒ 该通道**初始为「无值」**。
  空值推导失败 MUST **NOT** 让通道构造失败（构造 MUST NOT 抛错）。
  ④ 空值 MUST 是**每次构造新建的独立实例**（MUST NOT 跨通道共享同一个可变对象）——
     否则两个归约型通道会共享同一个空列表，一个通道的归约结果会污染另一个
     （上游同为每实例新建：`binop.py:89-92` 的 `typ()` 每次调用都产生新对象）。

- **FR-007（`BinaryOperatorAggregate` · 首次写入的 `current`）**：`BinaryOperatorAggregate` 的写入
  MUST 分两种情形：
  ① 通道**有值**（含 FR-006 推导出的初始空值）⇒ `current` = 通道当前值 ⇒ 保存 `reducer(current, new)`；
  ② 通道**无值**（值类型不可实例化 ⇒ 首次写入）⇒ MUST **直接保存 `new`**，
     MUST **NOT** 调用归约器（**单值**写入时归约器调用次数 == **0**）；此后写入回到情形 ①。
  > **📌 多值写入的限定（research D-17 实测 · 上游 `binop.py:126-128` + `:143`）**：
  > 上游在「无值 + 一次收到多个值」时**只把首个值直存**，**其余值仍逐个归约**
  > （实测 `update(['a','b'])` ⇒ `operator` 被调用 **1** 次）⇒
  > **「调用次数 == 0」仅对单值写入成立**；多值写入的调用次数 == **值数 − 1**，
  > 且**首个值不参与归约**（与上游逐字同构 · data-model §3.3 的对应行）。
  > **📌 这是提示词 §10 风险点的正面回答**：MUST 与上游**逐条同构**
  > （`langgraph/channels/binop.py:89-92` + `:126-128`），MUST NOT 自造「统一语义」。

- **FR-008（`BinaryOperatorAggregate` · 归约失败不得污染状态）**：归约器抛错时，异常 MUST **向上传播**，
  且通道的值 MUST **保持不变**（写入失败 MUST NOT 留下半写状态）。

- **FR-009（`clear()` 的清空语义 · 三类通道统一）**：三类通道的 `clear()` MUST **一律**把通道清到「**无值**」
  （`is_available()` 为假、`get()` 抛 `EmptyChannelError`；已是「无值」⇒ **无操作**、返回**假** · FR-002）：
  - `LastValue`（覆盖型）MUST **覆写** `clear()` ⇒ 清空后为「无值」；
  - `BinaryOperatorAggregate`（归约型）MUST **覆写** `clear()` ⇒ 清空后为「无值」，且 **NOT** 回到初始空值
    （FR-022 ③）；
  - `EphemeralValue`（路由型）MUST **覆写** `clear()` ⇒ 清空后为「无值」。
  清空 MUST NOT 影响其它通道；**清空时机由调用方（调度层）决定** —— 通道 MUST NOT 自行感知
  super-step 边界（MUST NOT 持有时钟 / 步计数器）。
  > **📌 与上游的逐类对照（research D-17 实测 · 澄清轮 Q15 补）**：上游**没有** `clear()` 方法
  > （`langgraph/channels/base.py` 的 `BaseChannel` 无该方法）⇒ 三类通道的「清空」在 freegraph 是
  > **新增的显式操作**；上游的步末重置靠 `update(EMPTY_SEQ)`
  > （`langgraph/pregel/_algo.py:326-334`），而**三类通道对 `update([])` 的反应各不相同**：
  > `LastValue` ⇒ **无操作**（`last_value.py:57-58`）· `BinaryOperatorAggregate` ⇒ **无操作**
  > （`binop.py:124-125`）· `EphemeralValue` ⇒ **清空为 `MISSING`**（`ephemeral_value.py:55-61`）。
  > ⇒ **可观察语义等价的落点是「调度层在步末调用 `clear()` 的通道集合」**（B7F1 的职责）：
  > 步末 MUST **只**对**路由型**通道调用 `clear()`（覆盖型 / 归约型在步末**保留**其值，
  > 与上游 `update([])` 的 no-op 效果逐字同构）—— 本 feature 只**冻结 `clear()` 的语义**
  > （三类一律 ⇒ 无值），**步末调用范围**归 **B7F1**（见 contract §7 `B-2`）。

- **FR-010（`EphemeralValue` · 写入语义）**：`EphemeralValue` 的写入 MUST 把通道值**覆盖**为最新写入值；
  在**一次** `update` 调用中收到多于一个值时 MUST **显式失败**（抛 `InvalidChannelUpdateError`）；
  空序列 MUST 是无操作（FR-002）。

- **FR-011（有值 / 无值的可判定区分 · C4 的基础）**：系统 MUST 提供「通道无值」与「通道有值」的
  **完全可判定**区分（不存在第三种模糊状态）：
  ① `is_available()` 在「有值」时为真、在「无值」时为假，MUST **恒不抛错**；
  ② `get()` 在「无值」时 MUST 抛 `EmptyChannelError`，MUST **NOT** 返回 `None` 冒充有值；
  ③ 「值为 `None`」MUST 与「无值」**严格可区分** —— 写入 `None` 后 `is_available()` MUST 为真。

- **FR-012（schema → 通道的映射规则）**：B4F1 的解析结果 MUST 能**按 schema key 映射到通道类型**，
  映射 MUST 由**单一入口**完成（接受一个通道规格 ⇒ 返回一个通道实例），
  MUST NOT 由调用方各自拼装通道类：
  ① 通道规格标注「**有归约器**」⇒ MUST 产出 `BinaryOperatorAggregate`，其归约器 MUST 是规格里的
     **同一引用**（**身份**判定），其值类型 MUST 是规格里的值类型；
  ② 通道规格标注「**无归约器**」⇒ MUST 产出 `LastValue`；
  ③ **路由通道** MUST 产出 `EphemeralValue`，但 MUST **NOT** 由 schema 推导
     （路由通道不是 schema key）⇒ MUST 支持**显式请求**创建；
  ④ 映射 MUST **保序**（按 schema 的 key 顺序）；每个 key MUST **恰**产出一个通道。
  > **📌 与 B4F1 的冻结字段对接**：通道规格的字段名（`key` / `value_type` / `reducer` / `has_reducer` /
  > `semantics` / `required`）已由 **B4F1 FR-020** 逐字冻结 ⇒ 本 feature MUST 按该形状消费，
  > MUST NOT 另立一套字段名。

  **映射入口（名字逐字冻结 · 澄清轮 Q4）**：schema → 通道的派生 MUST 只经由下列两个入口
  （都在 `freegraph.runtime` 的导出面）：
  ① `build_channel(spec) -> Channel` —— 接受**一个**通道规格，返回**一个**通道实例；
  ② `build_channels(schema_spec) -> dict[str, Channel]` —— 接受**一份**规格集，返回
     「key → 通道」的**保序**映射（**可变** `dict` · 下游 B5F2 / B7F1 要在其上**增补内部通道**
     · research D-14 · 契约 §4）。
  路由通道（`EphemeralValue`）**不属于** schema 派生 ⇒ MUST 支持直接实例化（FR-002 的构造签名）。

- **FR-013（通道只持纯数据 + 归约器引用）**：通道 MUST **只**持有：schema key、值类型、当前值、
  归约器引用；MUST **NOT** 持有或感知：节点、图结构、运行配置、调度信息、时钟、文件句柄、连接、
  协程、锁（提示词 FR-006 · 裁定 9）。
  ① **「持有」的判定口径（澄清轮 Q15）**：MUST 写死为**两个**信号 ——
     **公开**属性（4 个 `property`）集合 **恰为** {`key`, `value_type`, `value`, `reducer`}，
     且**实例槽位**集合 ⊆ {`_key`, `_value_type`, `_value`, `_reducer`}（`__slots__` 私有槽 · 名字逐字冻结）；
     MUST NOT 以 `dir()` 全集或 `vars()` 判定（前者含方法与继承属性、后者在 `__slots__` 下不存在）。
     > **📌 补充（research D-17 实测）**：**子类 MUST NOT 引入新槽**（⇒ 子类 MUST 声明
     > `__slots__ = ()`）—— 否则子类实例会自带 `__dict__`，实测可写入**任意属性**
     > （`ch.arbitrary = 42` 成功）⇒ 通道**可持有** 4 项之外的数据 ⇒ ①② 均失守。
     > **公开属性的收集口径**：MUST 沿 **MRO** 收集 `property`（`type(ch).__dict__` **只**含该类自身
     > 定义的属性 —— 属性定义在基类时取到的是**空集** ⇒ 断言 MUST 用
     > `{n for c in type(ch).__mro__ for n, v in c.__dict__.items() if isinstance(v, property)}`）。
  ② **规模口径（澄清轮 Q8）**：通道 MUST **NOT** 持有**其它通道**或**状态表**的引用 ——
     ⇒ 结构上**不可能**遍历全体 key；单通道的写入 / 读取 / 清空 MUST 只触及**该通道自身**的状态；
  ③ 由此派生的可判定形式：「schema 有 N 个 key」与「schema 只有 1 个 key」两种情形下，
     **单通道**的写入 / 读取 / 清空所触及的状态条目数 MUST **相同**（**不随 key 数增长**）——
     判定 MUST 用**计数探针**（触及次数 / 访问次数），MUST **NOT** 用**墙钟耗时**（CI 上会假红）。

- **FR-014（归约器按引用持有）**：归约器 MUST **按引用**持有 —— MUST NOT 包装、复制、部分应用或以任何
  方式替换 ⇒ `channel.reducer is operator.add` MUST 成立（**身份**判定）。

- **FR-015（依赖与 I/O 纪律 · 零副作用）**：本层 MUST 只依赖**标准库**；
  MUST **NOT** import `langchain` / `langchain-core` / `langgraph*` / `langsmith` / `pydantic` /
  `typing_extensions`；MUST **NOT** 读取**任何**环境变量；MUST **零出站**、零文件 I/O；
  导入本 feature 的模块 MUST **NOT** 产生 import 副作用。

- **FR-016（层纪律 · ARCH-1 / ARCH-3）**：本 feature 属 **L2 执行内核层**；新增代码 MUST 落在
  **已登记**的 L2 路径（层注册表已登记 `src/freegraph/runtime/` = L2）⇒ 层注册表 MUST **零改动**；
  L2 MUST 只向下依赖 **L1 契约层**，MUST NOT import L3 / L4 / L5。

- **FR-017（错误类型 · 落 L2 · 捕获走基类 · 结构化字段）**：本 feature MUST 新增两个错误类型，
  MUST **定义在 L2**（`src/freegraph/runtime/`），MUST **NOT** 进入契约层 18 符号面 /
  门面 7 符号面（**公开面零变更**）：
  ① `EmptyChannelError` —— 读取「无值」通道时抛出；MUST 继承 `FreegraphError`；
  ② `InvalidChannelUpdateError` —— 一次写入调用中收到多于一个值时抛出；
     MUST 继承 `FreegraphError` **且**继承 `ValueError`；
  ③ 用户侧 `except FreegraphError` MUST 能捕获到二者；需要读结构化字段的上层 MAY 从
     **`freegraph.runtime`** import 具体子类（L2 子包 · 与 B4F1 裁定 14 同一口径）；
  ④ 错误对象 MUST 暴露**结构化字段**，字段清单**逐字冻结**（澄清轮 Q7）：

  | 错误类型 | 字段 | 含义 |
  |---|---|---|
  | `EmptyChannelError` | `key` | 出错通道的 key |
  | `InvalidChannelUpdateError` | `key` | 出错通道的 key |
  | `InvalidChannelUpdateError` | `received_count` | 本次写入调用收到的**值个数** |
  | `InvalidChannelUpdateError` | `expected_count` | 期望的值个数（**恒为 1**） |

  ⑤ 消息文本只是**英文摘要**，上层 MUST **无须解析消息**即可取到全部细节；
  ⑥ 错误对象 MUST **NOT** 携带用户写入的**值本身**（只带计数与 key）——
  错误类型不是数据通道，不得把用户数据卷进错误对象；
  ⑦ `EmptyChannelError` MUST **只**继承 `FreegraphError`（MUST **NOT** 继承 `ValueError`）——
  「读到无值」是稀疏状态下的**正常信号**（上游 `EmptyChannelError` 亦只继承 `Exception`），
  若它是 `ValueError`，用户既有的 `except ValueError` 会把它一并吞掉。
  `InvalidChannelUpdateError` MUST 继承 `FreegraphError` **且**继承 `ValueError`
  （与 B4F1 的 `InvalidSchemaError` 同款：既是内核错误，也是「传进来的东西不对」）。

- **FR-018（不越界）**：本 feature MUST **NOT** 实现：稀疏状态读取（B5F2）·
  调度循环 / super-step（B7F1）· `StateGraph` 构建器（B6F1）· checkpoint 写入与通道复制（B14F1）·
  `Topic` / `Barrier` 等通道类型 · `add_messages` 等 LangChain 特有归约器（freechain 层）·
  `Overwrite` 旁路值。
  > ⚠️ **增量更替（2026-12-06 · 增量 Q1 / Q2 = A）**：本条中「`Topic` / `Barrier` 等通道
  > 类型」与「`Overwrite` 旁路值」两项**已被增量节更替** —— 增量交付 `LastValueAfterFinish` /
  > `NamedBarrierValue`（+AfterFinish）/ `Topic` / `AnyValue` / `UntrackedValue` /
  > `DeltaChannel` / `Overwrite` 处理（FR-101…FR-105 · `Barrier` 无上游同名类、对位 =
  > `NamedBarrierValue`）；**其余项（稀疏读取 / 调度循环 / 构建器 /
  > `add_messages`）继续有效**（`copy` / `checkpoint` / `from_checkpoint` 已在 ABC（P2-a
  > 现状）⇒ 新通道的通道侧方法**本增量交付**；**持久化集成**仍归 B14F1 · plan 轮勘正）。
  > 逐条清单见增量节「冻结面与既有口径的更替登记」#1 #2 #7。

- **FR-019（纯单元可测 · 覆盖率与负向用例）**：本 feature 的判据 MUST **全部**以**单元测试**落地
  （无图可跑 ⇒ 不得以「跑图通过」替代）：
  ① MUST 覆盖三类通道的**正向**路径与**负向**路径 —— 负向至少含：一步内多值冲突（`LastValue` /
     `EphemeralValue`）、读取「无值」通道、归约器抛错、空值推导失败（类型不可实例化）；
  ② **本 feature 新增/修改的代码**（`channel.py` / `mapping.py` 全文 + `errors.py` / `__init__.py` 的
     **新增部分**）的**行覆盖与分支覆盖 MUST 均为 100%**（本 feature 无「可跑图」兜底 ⇒ 覆盖率要求最高），
     **整包** `src/freegraph/runtime/` 的覆盖率 MUST **记录但 MUST NOT 阻断**（澄清轮 **Q14** · B4F1 无基线），
     取证 MUST 在**开发期**完成并**记入人工验证记录**（v1.0 依赖面为零 ⇒ MUST NOT 把覆盖率工具
     写进仓库的依赖声明）；
     > **📌 取证口径（research D-17 实测 · 澄清轮 Q14 补）**：**分支覆盖 MUST 以 `--branch` 取证**
     > （实测：无 `--branch` 时 `coverage report` **不输出 Branch 列** ⇒ 分支覆盖**无从判定**）；
     > `errors.py` / `__init__.py` 的「**新增部分**」MUST 以**差分口径**判定 ——
     > 用 `git diff -U0` 取**新增行号集合**，与 `coverage json` 的 `executed_lines` /
     > `executed_branches` 求交（未覆盖的新增行 / 新增分支数 MUST == **0**）；
     > **文件级** `coverage report` **无法**区分「既有行」与「新增行」⇒ MUST NOT 以它单独作判据。
  ③ MUST 存在**一个**「只依赖通道抽象」的自定义通道实现用例，以证明抽象**真的**可替换（US4）。

- **FR-020（人工门禁 + 证据门禁）**：本 feature MUST 产出人工验证记录，落
  **`harness/verification/B5F1/manual-verification.md`**，逐条核对 **A1–A3** 三项验收判据并给出结论；
  记录 MUST 采用仓库既有的**五段式**结构（环境 / 步骤 / 实际输出 / 结论 / 遗留问题，
  见 `harness/verification/README.md`），第 3 节 MUST 粘贴**真实输出**，未实跑的项 MUST 显式记入
  「遗留问题」（MUST NOT 伪造输出）；记录 MUST 含**来源覆盖表**（宪法原则 VIII）——
  每条判据标注来源（上游 `路径:行号` + 核实版本 / 澄清条号 / 宪法条款号）。

- **FR-021（与上游的语义对应 · 证据门禁的具体化）**：三类通道的每条语义 MUST 标注上游**源码行号**
  （核实环境 **`langgraph 1.2.11`**）：覆盖语义、一步内多值冲突、空值推导、首次写入的 `current`、
  清空语义、「有值 / 无值」判定 —— 缺标注项数 == **0**；换上游版本后 MUST 重新核实，
  MUST NOT 凭记忆沿用（宪法原则 VIII）。

- **FR-022（通道的初始状态 · 三档写死）**：通道 MUST 在构造完成后处于下列**初始状态**之一
  （澄清轮 Q9 —— 收敛 SC-004 与 FR-006 之间的口径冲突）：
  ① **覆盖型**（`LastValue`）与**路由型**（`EphemeralValue`）⇒ 初始「**无值**」
     （`is_available()` 为假、`get()` 抛 `EmptyChannelError`）；
  ② **归约型**（`BinaryOperatorAggregate`）⇒ 初始「**有值**」，其值 = FR-006 推导出的**空值**；
     **仅当**值类型**不可实例化**时才是「无值」（FR-006 ③）；
  ③ **清空后的状态**一律为「**无值**」⇒ 清空后的归约型通道**不回到**其初始状态；
     v1.0 **不提供**「恢复到初始状态」的操作 —— 将来若 checkpoint 回滚需要它（**B14F1**），
     再另立**独立**操作，MUST **NOT** 复用 `clear()`。

- **FR-023（写入权限与并发 · 澄清轮 Q10）**：
  ① **写入只有一条路径**：通道的写入 MUST **只**由调度层发起（下游 **B7F1**）；
     用户代码 MUST **NOT** 直接持有 / 写入通道对象 —— 通道属 **L2 内部 API**，
     不是用户可获得的对象；绕过通道的写入路径 MUST **NOT** 存在
     （否则「覆盖 vs 归约」的唯一实现点会被绕开 · 提示词 §1 的「收敛」目标落空）。
  ② **不承诺线程安全**：通道 MUST **NOT** 提供锁 / 原子性保证；并发访问 MUST 被禁止 ——
     v1 内核的写入只发生在**单线程**的调度循环里。通道 MUST NOT 引入任何同步原语
     （与 FR-006 / FR-013 的「只持纯数据」一致）。

- **FR-024（值的引用语义 · 澄清轮 Q11）**：通道 MUST **直接持有**用户写入的对象 ——
  MUST **NOT** 复制、转换、冻结或包装它（归约型通道持有的是**归约器返回的那个对象**）。
  ① 因此「用户就地修改该对象」**会**反映到通道持有的值上 —— 这是 Python 的**常规引用语义**，
     不是缺陷，MUST NOT 被通道「修正」；
  ② 通道 MUST **NOT** 因「值不可拷贝」而让写入失败（MUST NOT 做深拷贝 ⇒ 无此失败模式）；
  ③ 通道 MUST **NOT** 校验写入值的**类型**（`value_type` 只用于推导空值与承载类型信息 ·
     FR-002 ②）。

- **FR-025（构造期的防御性校验 · 澄清轮 Q12）**：通道 MUST 在**构造时**对**明显非法**的参数
  **显式失败**（MUST NOT 把错误拖到第一次写入才暴露）：
  ① 归约器**不是可调用对象** ⇒ MUST 抛内置 `TypeError`；
  ② 参数缺失 / 自相矛盾（如「标注有归约器但归约器为空」）⇒ MUST 抛内置 `ValueError`；
  ③ MUST **NOT** 新增 L2 错误类型来承载它（不扩大公开面）——
     这是「**调用方用错了 API**」的编程错误，不是运行期状态问题；
     `InvalidChannelUpdateError` 的语义**只**覆盖「写入冲突」（FR-017），MUST NOT 被复用；
  ④ MUST **NOT** 重做**归约器二元性**校验（那是 **B4F1** 的职责 · B4F1 FR-004 / FR-007 ②）——
     通道层重复校验就是**第二个判定点**，违背「收敛」；
  ⑤ MUST **NOT** 校验写入值的**类型**（FR-024 ③）。

- **FR-026（独立验收脚本 · 澄清轮 Q13）**：本 feature MUST 产出**独立验收脚本**
  `harness/verification/B5F1/acceptance.py`：
  ① MUST **零第三方依赖**（只 import 标准库 + 被验收的 freegraph 本身）· **单文件** ·
     **一条命令**跑完全部验收判据（A1–A3 + 本 feature 的内部 SC）；
  ② MUST 支持 `--record <file>`，产出**五段式**（环境 / 步骤 / 实际输出 / 结论 / 遗留问题）
     的 markdown 片段，MUST 可直接并入 `manual-verification.md`；
  ③ MUST 采用仓库既有的**两态运行**约定（环境已安装 freegraph ⇒ 测发行产物；
     未安装 ⇒ 自动把 `<repo>/src` 插入 `sys.path` 测源码树）与退出码约定
  （`0` = PASS · `1` = FAIL · `2` = 环境未就绪）；
  ④ MUST **NOT** 替代 pytest 断言与门禁脚本（两者是**机器门禁**，本脚本是**面向人**的同口径对照）；
  ⑤ 人工验证记录 `manual-verification.md` 仍是**必落**件（宪法原则 V / 门禁 5）。

- **FR-027（参数化组合测试 · 立项书 S5 ③）**：系统 MUST 提供一组**参数化组合测试**
  （`pytest.mark.parametrize`），枚举「**归约器类型** × **通道类型**」的组合 ——
  ① 归约器：`operator.add` / `max` / 一个**自定义**二元函数；通道：`LastValue` /
  `BinaryOperatorAggregate` / `EphemeralValue` ⇒ 组合数 **≥ 12**；
  ② 每组 MUST 自带**相容的值类型**（`operator.add`+`list` · `max`+`int` · 自定义+`tuple`）——
     归约器与值类型**不得**配成不兼容组合（否则断言的是「归约器报错」而非「语义恒成立」）；
  ③ MUST 断言四条语义在**所有组合**下恒成立：覆盖型写入 ⇒ 读到**末值**；归约型写入序列 ==
     **从初始值起**的逐次归约（基准按该组的 `value_type` 推导）；路由型清空后 ⇒ **无值**；
     一步内多值 ⇒ **显式失败**且**值不变**；
  ④ MUST **NOT** 用 `skip` / `xfail` 掩盖组合（**被跳过的组合数 == 0**）。
  **理由**：立项书 §4.2 **S5**「语义等价」的**第三层证据**（「属性 / 参数化测试：枚举 reducer 类型 ×
  通道组合」）在本 feature 之前**无承接方**（其落点说明只把**差分夹具**指给 B5F2 / B8F1），
  而 B5F1 正是「**通道 × 归约器**」的**唯一落点** ⇒ 该层证据 MUST 落在此（澄清轮 **Q15** ③）。

### 需求 ↔ 成功标准 追溯表

> **A1–A3 的定义**（= 立项书 §5.2 的 B5F1 小目标 · 下表「主要判据」列一律指**验收判据** A1–A3）：
> **A1** 归约器 `operator(current, new)` 语义一致 ·
> **A2** 无归约器 key 被覆盖 ·
> **A3** 路由通道每 super-step 清空。
>
> **A1–A3 的 Q8 条号映射**（FR-020 要求人工验证记录的「来源覆盖表」标 **Q8 条号** ⇒ 本表提供该映射）：
> **A1** → **Q8 §3.4 C2（归约器机制）** ·
> **A2** → **Q8 §3.4 C3（默认归约语义）** ·
> **A3** → **Q8 §3.4 C7（路由函数契约）+ C8（条件边读状态）**。
> （其余 SC 属**本 feature 的内部判据** ⇒ 来源标「本 spec FR-xxx」+ 宪法条款号。）
>
> ⚠️ **编号多义提示（**四套**编号 · 同名不同义）**：
> ① **验收判据 A1–A3**（本 spec / 引文 §6 / 立项书 §5.2）·
> ② **执行闸口 A1–A5**（`tasks.md`）·
> ③ **quickstart 验收闸口 V1–V9**（`quickstart.md`）·
> ④ **宪法门禁 G1–G30**（`harness/scripts/gates/`）
> ⇒ 引用时 MUST 带限定语（「验收判据 A1」/「执行闸口 A1」/「quickstart 闸口 V1」/「门禁 G21」）。

| FR | 主题 | 对应 SC | 主要判据 |
|---|---|---|---|
| FR-001 | 通道抽象（唯一读写单元 · 可替换） | SC-017 / SC-009 | — |
| FR-002 | 操作面（4 个操作 + 构造签名 + 属性名 **逐字冻结** · 澄清轮 Q4） | SC-001 / SC-003 / SC-004 / SC-006 / **SC-019** / **SC-020** | 验收判据 A2 / A3 |
| FR-003 | `LastValue` 覆盖语义（C3） | SC-001 | **验收判据 A2** |
| FR-004 | `LastValue` 一步内多值 ⇒ 显式失败 | SC-006 | 验收判据 A2 |
| FR-005 | `BinaryOperatorAggregate` 归约语义（C2） | SC-002 / **SC-021** | **验收判据 A1** |
| FR-006 | BinOp 空值推导（剥离 / 抽象容器 / 实例化） | SC-007 | 验收判据 A1 |
| FR-007 | BinOp 首次写入的 `current`（两分支） | SC-002 / SC-007 | **验收判据 A1** |
| FR-008 | 归约失败不得污染状态 | SC-006 / SC-016 | 验收判据 A1 |
| FR-009 | `EphemeralValue` 清空语义 | SC-003 | **验收判据 A3** |
| FR-010 | `EphemeralValue` 写入语义 | SC-003 / SC-006 | 验收判据 A3 |
| FR-011 | 有值 / 无值的可判定区分（C4 基础） | SC-003 / SC-004 / **SC-023** | — |
| FR-012 | schema → 通道的映射规则（+ **映射入口名冻结** · 澄清轮 Q4） | SC-008 / **SC-019** | — |
| FR-013 | 通道只持纯数据 + 归约器引用（+ **规模口径** · 澄清轮 Q8） | SC-009 / **SC-022** | — |
| FR-014 | 归约器按引用持有 | SC-010 | 验收判据 A1 |
| FR-015 | 依赖与 I/O 纪律 · 零副作用 | SC-005 | — |
| FR-016 | 层纪律（ARCH-1 / ARCH-3） | SC-011 | — |
| FR-017 | 错误类型（落 L2 · 捕获走基类 · 结构化字段**逐字冻结** · 澄清轮 Q7） | SC-018 | — |
| FR-018 | 不越界 | SC-012 | — |
| FR-019 | 纯单元可测 · 覆盖率与负向用例 | SC-015 / SC-017 | 验收判据 A1 / A2 / A3 |
| FR-020 | 人工验证记录 + 来源覆盖表 | SC-013 | 验收判据 A1 / A2 / A3 |
| FR-021 | 与上游的语义对应（行号标注） | SC-014 | 验收判据 A1 / A2 / A3 |
| FR-022 | 通道的初始状态（三档写死 · 澄清轮 Q9） | SC-004 / **SC-023** | — |
| FR-023 | 写入权限与并发（只允许调度层写 · 不承诺线程安全 · 澄清轮 Q10） | **SC-024** | — |
| FR-024 | 值的引用语义（浅引用 · 不复制 · 不校验类型 · 澄清轮 Q11） | **SC-025** | — |
| FR-025 | 构造期的防御性校验（当场失败 · 内置异常 · 不重做二元性 · 澄清轮 Q12） | **SC-026** | — |
| FR-026 | 独立验收脚本（`acceptance.py` · 零依赖 · 一条命令跑完 · 澄清轮 Q13） | **SC-027** | 验收判据 A1 / A2 / A3 |
| FR-027 | **参数化组合测试**（归约器 × 通道 · 立项书 S5 ③ · 澄清轮 Q15） | **SC-028** | 验收判据 A1 / A2 |

> **反向覆盖**：**SC-001 ~ SC-028 每个 SC 至少被一条 FR 映射**（SC-016 ← FR-008 · SC-019 ← FR-002 / FR-012 · SC-020 ← FR-002 · SC-021 ← FR-005 / FR-007 · SC-022 ← FR-013 · SC-023 ← FR-011 / FR-022 · SC-024 ← FR-023 · SC-025 ← FR-024 · SC-026 ← FR-025 · SC-027 ← FR-026 · SC-028 ← FR-027）·
> 逐条任务映射见 `tasks.md` 文末「附录 · 任务 ↔ spec 追溯表」。

### Key Entities

- **通道（抽象 · `Channel`）**：状态的**唯一读写单元**；提供 4 个冻结操作
  （`update` / `get` / `is_available` / `clear`）+ 4 个冻结属性
  （`key` / `value_type` / `value` / `reducer`）；构造签名逐字冻结
  （`Channel(key, value_type)`，归约型子类多一个 `reducer` 参数）；
  **可替换**的实现单元（FR-001 / FR-002 · 裁定 1 · 澄清轮 Q4）。
- **`LastValue`**：**无归约器 ⇒ 覆盖**（C3）；只持有 key / 值类型 / 当前值；不持有归约器。
- **`BinaryOperatorAggregate`**：**有归约器 ⇒ `reducer(current, new)`**（C2）；
  持有 key / 值类型 / 当前值 / **归约器引用**；构造时按类型推导**空值**（或判定为「无值」）。
- **`EphemeralValue`**：**路由通道**，每 super-step 清空（供 **B8F1** 使用）；
  持有 key / 值类型 / 当前值；`clear()` 覆写为「清空 ⇒ 无值」。
- **值（value）**：通道持有的**纯数据**（用户写入的对象，MUST NOT 被通道复制 / 转换 / 校验类型）。
- **归约器（reducer）**：`reducer(current, new) -> value`（C2）；**按引用**持有
  （MUST NOT 被包装 / 复制）；二元性由 **B4F1** 判定，通道**不做**校验。
- **空值（empty value）**：归约型通道的**初始值** —— 按值类型推导（剥离 typing 包装 →
  抽象容器映射 → 构造空实例）；推导失败 ⇒ 通道初始「**无值**」（FR-006）。
- **有值 / 无值（availability）**：通道的**二值状态** —— 「有值」= 存在当前值（含值为 `None`）；
  「无值」= 从未写入 / 已被清空；由 `is_available()` 判定、由 `get()` 抛错表达（FR-011）。
- **通道规格（`ChannelSpec` · B4F1 的冻结产物）**：本 feature 的**映射输入** ——
  字段 `key` / `value_type` / `reducer` / `has_reducer` / `semantics` / `required`
  （B4F1 FR-020 逐字冻结）⇒ 本 feature MUST 按该形状消费。
- **通道更新错误（`InvalidChannelUpdateError`）**：一次写入调用中收到多于一个值时的**显式失败**信号
  —— 结构化字段含出错通道的 key；消息只是英文摘要。
- **通道空错误（`EmptyChannelError`）**：读取「无值」通道时的**显式失败**信号。

### Out of Scope

- **稀疏状态读取**（「读到无值的 key 时返回什么」· C4）—— 属 **B5F2**；
  本 feature 只负责**如实表达**「有值 / 无值」（提示词 §7 口径提醒）。
- **调度循环 / super-step**（含「一个 super-step 内多次写入如何合并」的落地）—— 属 **B7F1**；
  本 feature 只交付**通道侧**的多值冲突判定与清空操作。
- **`StateGraph` 构建器**（把映射规则接进建图 API）—— 属 **B6F1**。
- **checkpoint 写入 / 通道复制（`copy` / `checkpoint` / `from_checkpoint`）** —— 属 **B14F1**。
  ⚠️ **收敛（2026-12-06 plan 轮勘正 · P2-a 现状 · 更替登记 #7）**：通道侧协议方法已在
  ABC（`channel.py:131-159` · `from_checkpoint` 为抽象方法）⇒ 新通道的通道侧方法**本增量
  交付**；**持久化集成**（saver 存取载荷）归 B14F1。
- **`Topic` / `Barrier` / `AnyValue` / `NamedBarrierValue` 等其它通道类型** —— v1.0 只需三类。
  ⚠️ **已被 2026-12-06 增量更替（增量 Q1 / Q2 = A · 更替登记 #1）**：本增量交付
  `Topic` / `AnyValue` / `UntrackedValue` / `DeltaChannel` / `NamedBarrierValue`
  （+AfterFinish）/ `LastValueAfterFinish`（增量节 FR-101…FR-104）；`Barrier` 无上游同名
  通道类（上游对位 = `NamedBarrierValue` · freegraph 的对位载体 = B7F4 触发层屏障 · 并存）。
- **`add_messages` 等 LangChain 特有归约器** —— 属 freechain 层。
- **`Overwrite` 旁路值**（上游 `binop.py:31-51` 的单值覆盖旁路）—— 不在最小契约 C1–C27 内。
  ⚠️ **已被 2026-12-06 增量更替（增量 Q1 = A · 更替登记 #2）**：本增量交付 `Overwrite`
  载体（L2 · 上游 `types.py:977-978` 形状逐字）与 `BinaryOperatorAggregate` 的覆盖处理
  （上游 `channels/binop.py:44` 同款 · 含「同批 Overwrite 后普通值跳过」怪癖 ·
  增量节 FR-105）。
- **通道注解形态**（`Annotated[T, SomeChannel]` 的通道注入）—— 属 LangGraph 特有机制，v1.0 不支持
  （B4F1 裁定 13）。
- **节点入参的组装**（哪些 key 进节点入参）—— 属 **B5F2**（C4）。
- **兼容矩阵的新增行** —— 本 feature **零新增公开 API** ⇒ 兼容矩阵**零新增行**
  （须在人工验证记录中明确记「无新增」以区别于「漏更新」）。
- **CI 流水线的挂载** —— 归 **B3F1**（既有门禁 G1–G30）；本 feature 只交付 pytest 断言。
- **第三方依赖的引入** —— 本 feature MUST **零新增**（含 `pydantic` / `typing_extensions` / `langgraph`）。

---

## 2026-12-06 B5F1 通道面扩容（增量 · v1.0 runtime 完整性）

> **本节 = 2026-12-06 增量修订**（Session 2026-12-06 · 增量 Q1–Q5 · 逐字见
> 「澄清与裁定 · Session 2026-12-06」）。触发 = `COMPAT.md` B5F1 行（:34）+ §4.1 串行步 7（:92）
> + `## v1 圆满清单`（v2 取消 · runtime 第一目标）。
> **与基线的关系**：基线（2026-11-08 · 裁定 1–17 · FR-001…FR-027 · SC-001…SC-028 ·
> Out of Scope）**整体保留为历史**；凡与本节冲突的旧口径以**本节为准**
> （被更替条款的逐条清单见「冻结面与既有口径的更替登记」⇒ 不留两套互相矛盾的 MUST）。
> **范围（增量 Q1 = A · 一批全量）**：① `LastValueAfterFinish`；② `NamedBarrierValue` +
> `NamedBarrierValueAfterFinish`；③ 可选四类 `Topic` / `AnyValue` / `UntrackedValue` /
> `DeltaChannel`；④ `Overwrite` 哨兵的 binop 覆盖处理（上游 `channels/binop.py:44` 同款）；
> ⑤ defer 边界的**载体 + 通道级语义**（全局接线归 B7F1 / B28F1 · 按增量 Q5 裁定）；
> ⑥ 公开面维持 L2 内部 API（按增量 Q3 裁定）。**零依赖红线不变**（通道 = 纯标准库 ·
> 宪法 v1.7.0 / v1.17.0 · `dependencies = []` 不变）。

### 增量裁定（增量 Q1–Q5 · 逐字见「澄清与裁定 · Session 2026-12-06」）

- **增量 Q1 = A（一批全量）**：本增量一次补全上游通道面 —— `LastValueAfterFinish` +
  `NamedBarrierValue`（+AfterFinish）+ `Topic` / `AnyValue` / `UntrackedValue` / `DeltaChannel` +
  `Overwrite` 的 binop 处理；**不登记「B5F1 余量」**（v1 清单口径下 B5F1 是通道面唯一 owner）。

- **增量 Q2 = A（补基类 + AfterFinish 双类 · 与 B7F4 并存）**：`NamedBarrierValue` 与
  `NamedBarrierValueAfterFinish` **都补**（上游同款双类 · 各自直承通道抽象 · 语义逐字）；
  B7F4 的触发层屏障（`_trigger_groups`「组内全」）**零改动** ⇒ 两套载体**并存**（各自 owner ·
  B7F4 H-4 冻结面不破）；语义重叠处登记「**迁移候选**」给后续步（不属本增量）。
  构造签名沿用 freegraph 既有冻结面口径（`key` 在前 · `names` 参数语义上游逐字）。

- **增量 Q3 = A（维持 L2 内部 API）**：新通道类进 `runtime.__all__`（L2 内部导出 · 与既有
  4 个通道符号同款处置）；**G7（契约层 27）/ G15（门面 10）零改动** · COMPAT 机读段
  **不新增行**（判据 = 契约层 ∪ 门面层）；下游承接以 spec 承接条款 / 注记登记。
  连带义务：`runtime.__all__` 扩容触碰既有冻结断言 ⇒ 承接义务 ① 同批扫描。

- **增量 Q4 = A（通道级对跑）**：每个新通道类与上游 1.2.11 **同场景对跑**（通道协议面
  `update` / `get` / `is_available` / `checkpoint` / `from_checkpoint` / `copy` / `consume` /
  `finish` 逐字 + AfterFinish 的 finish 前/后行为 + barrier 的 `seen` 累积 + `Overwrite`
  覆盖旁路含「同批 Overwrite 后普通值被跳过」怪癖）；判词三态（SAME / DIFF / STRICTER）·
  判定表固化快照 · 复用 `tests/differential/` 机制（CI 钉 `langgraph==1.2.11` 真实执行 ·
  本地缺席即 skip）。
  > 📌 **对跑面的范围收口（FR-109 写死 · 2026-12-06 plan 轮勘正）**：对跑面 = **通道级
  > 协议面**（`update` / `get` / `is_available` / `consume` / `finish` + 基线特有 `clear` +
  > **`copy` / `checkpoint` / `from_checkpoint`** —— 后三者已在 ABC（P2-a 现状 ·
  > `channel.py:131-159`）⇒ 通道级往返**无持久化依赖**可直接对跑 · 载荷形状见 FR-101 ⑦ /
  > FR-102 ⑦ / FR-103 ⑦ / FR-104）；**持久化集成**（saver 存取载荷 · `DeltaChannel` 快照
  > 回放 · `get_delta_channel_history`）归 **B14F1**（其对跑登记承接 · 回溯义务项 5 ·
  > 详见「更替登记」末「勘正登记」）。

- **增量 Q5 = A（通道级验收 · 归属写死）**：本增量验收 = **通道级语义**（`value` / `finished`
  槽位 · 可用性判定 · 清除时机 · `MISSING` 哨兵 —— 逐字上游 · 单测直接构造通道对象驱动 ·
  **不依赖**全局 finish 接线）+ 通道级 `finish()` / `consume()` 钩子（FR-106）；
  **全局 `finish()` 收官接线 → B7F1**（COMPAT :36 · 串行步 8）·
  **defer 全局静默门 / checkpoint `finished` 位 / 去告警 → B28F1**（COMPAT :60 四件套 ·
  串行步 16 · 尚未立项 ⇒ 立项时核对承接）—— 归属在 spec **写死**，防「顺手实现」越界。

### 增量需求（FR-101…FR-111 · 与旧 FR 并存 · 冲突处以本节为准）

> **上游证据总注**：本节全部行号 = **本轮（Session 2026-12-06）实测重核实** ·
> `langgraph 1.2.11`（`.venv` CPython 3.11）—— MUST NOT 沿用其他补丁版行号（宪法原则 VIII / XI ·
> 基线 FR-021 同一纪律）。`MISSING` = 上游 `langgraph._internal._typing.MISSING` 哨兵
> （freegraph 以基线「无值」表示对位 · 见 FR-108 ④ 的纯度口径扩展）。

- **FR-101（`LastValueAfterFinish` · defer 必需载体 · 通道级语义逐字）**：系统 MUST 新增
  `LastValueAfterFinish` 通道类（类名与上游逐字 · `channels/last_value.py:81`）。构造签名沿用
  freegraph 冻结族：`LastValueAfterFinish(key: str, value_type: Any)`。语义逐条（上游锚点）：
  ① **初始**：无值（`value` = `MISSING` 对位 · `last_value.py:94`）+ `finished` = 假（`:95`）；
  ② **`update`**：空序列 ⇒ 无操作返假（`:123-124`）；非空 ⇒ **先把 `finished` 复位为假**
  （`:126`）再**存末值** `values[-1]`（`:127`）返真 —— **MUST NOT 加多值冲突报错**（上游本类
  **无** guard · 对照 `LastValue` 有 guard `:59-64` ⇒ 原则 XI「逐字含怪癖」· 基线 FR-004 的
  约束对象**仅** `LastValue` · 更替登记 #5）；
  ③ **`finish()`**：有值且尚未 finished ⇒ `finished` = 真返真；否则返假（`:138-143`）；
  ④ **`get()`**：无值**或**未 finished ⇒ 抛 `EmptyChannelError`；否则返回值（`:145-148`）
  ⇒「**只在 finish 之后可用**」（docstring 逐字 `:84-85`）；
  ⑤ **`is_available()`**：有值**且** finished（`:150-151`）；
  ⑥ **`consume()`**：finished ⇒ `finished` = 假 + 值清除（「**可用后即清除**」的清除动作 ·
  `:130-136`）；否则返假；
  ⑦ **checkpoint 载荷**（通道侧协议 · **本增量交付** —— 2026-12-06 plan 轮勘正 · 见
  「更替登记」末「勘正登记」）：`checkpoint()` 返回 `(value, finished)` 二元组；
  无值 ⇒ `_MISSING`（`:110-113` · 即上游 `BaseChannel[Value, Value, tuple[Value, bool]]`
  的第三类型参数 · COMPAT B5F1 行）；`from_checkpoint()` 按载荷重建（**MUST 实现** ——
  ABC 抽象方法 · `channel.py:150-159` 现状）；**持久化集成**（saver 存取载荷）归
  **B14F1**（更替登记 #7 勘正版）；
  ⑧ `value` 属性沿用基线 FR-002 口径（只读 · 不可用时抛 `EmptyChannelError` —— 可用性判定
  以 ⑤ 为唯一口径）。

- **FR-102（`NamedBarrierValue` · 具名值全收放行 · 与 B7F4 并存）**：系统 MUST 新增
  `NamedBarrierValue` 通道类（类名逐字 · `channels/named_barrier_value.py:13`）。构造签名：
  `NamedBarrierValue(key: str, value_type: Any, names: set)`（`key` 在前 · `names` 语义上游逐字
  · 上游 `(typ, names)` `:21` —— 参数序随 freegraph 冻结族 · 增量 Q2 附带定论）。语义逐条：
  ① 槽位 `names` / `seen`（上游 `__slots__` `:16`）；初始 `seen` = 空集（`:24`）；
  ② **`update`**（`:56-67`）：逐值判定 —— ∈ `names` 且 ∉ `seen` ⇒ `seen.add` + `updated` = 真；
  ∈ `names` 且 ∈ `seen` ⇒ **不重复记账**（不影响返回值）；∉ `names` ⇒ **显式失败**（上游
  `InvalidUpdateError` · 消息要点 `At key '<key>': Value <value> not in <names>` `:62-64` ——
  freegraph 的**错误类型选择 = plan 决策**（**已决** ⇒ plan I-5①：`InvalidUpdateValueError` ·
  data-model §7.9 · tasks T054 · 命名待 T070 发起者追认）· 约束：MUST 显式失败 · MUST NOT 静默 ·
  MUST NOT 破坏 `InvalidChannelUpdateError` 的冻结字段语义（FR-017 ④）· 差分钉上游消息要点）；
  ③ **`get()`**：`seen` ≠ `names` ⇒ 抛 `EmptyChannelError`；**全收 ⇒ 返回 `None`**
  （`:69-72` · **上游怪癖**：屏障通道的「值」恒为 `None` —— 放行是**信号**不是值 ·
  原则 XI 逐字含怪癖）；
  ④ **`is_available()`**：`seen` == `names`（`:74-75`）；
  ⑤ **`consume()`**：全收 ⇒ `seen` = 空集复位返真；否则返假（`:77-81`）；
  ⑥ **边界**：`names` = 空集 ⇒ 空真（vacuous）即「全收」⇒ 构造后即可用（上游同构 ·
  MUST 入差分场景与 Edge Cases）；
  ⑦ **checkpoint 载荷**（通道侧 · 本增量交付 · 勘正见「更替登记」末「勘正登记」）：
  `checkpoint()` 返回 `seen` 集合 —— **MUST 覆写**（ABC 缺省实现取 `get()` · 而本类
  `get()` 不全收时抛错 · 上游 `:46-49` 直接返回 `seen`）；`from_checkpoint()` MUST 实现
  （按 `seen` 重建 · `:49-54`）；持久化集成归 B14F1；
  ⑧ **与 B7F4 的关系（增量 Q2 = A）**：本类 = 上游「屏障通道载体」的 freegraph 对位
  （上游消费方 `graph/state.py:1561-1568` · 多源汇合边 `join:<源们>:<目标>` 通道）；
  B7F4 的**触发层**屏障（`superstep.py` `_trigger_groups`「组内全」:725）**零改动** ⇒
  两套载体**并存**（各自 owner）；语义重叠 ⇒ 登记「**迁移候选**」给后续步（**不属本增量** ·
  v1 期治理机制 = 原则 XI / XII + COMPAT 维护规则 · **不是「留给 v2」**）。

- **FR-103（`NamedBarrierValueAfterFinish` · defer join 通道载体）**：系统 MUST 新增
  `NamedBarrierValueAfterFinish` 通道类（类名逐字 · `named_barrier_value.py:84` ·
  与基类**各自直承**通道抽象 · 非继承关系 —— 上游 `:84-85` 实测）。构造签名同 FR-102
  （上游 `(typ, names)` `:94`）。语义逐条：
  ① 槽位 `names` / `seen` / `finished`（上游 `__slots__` `:89`）；
  ② **`update`**：`seen` 累积规则与 FR-102 ② 逐字同（`:134-145`）；
  ③ **`finish()`**：尚未 finished 且全收 ⇒ `finished` = 真返真；否则返假（`:162-167`）；
  ④ **`get()`**：未 finished **或**不全收 ⇒ 抛 `EmptyChannelError`；否则返回 `None`
  （`:147-150` · 怪癖同 FR-102 ③）；
  ⑤ **`is_available()`**：finished **且**全收（`:152-153`）；
  ⑥ **`consume()`**：finished 且全收 ⇒ `finished` = 假 + `seen` = 空集返真；否则返假
  （`:155-160`）；
  ⑦ **checkpoint 载荷**（通道侧 · 本增量交付 · 勘正见「更替登记」末「勘正登记」）：
  `checkpoint()` 返回 `(seen, finished)` 二元组（**MUST 覆写** · ABC 缺省取 `get()` 而
  不全收时抛错 · 上游 `:124-126`）；`from_checkpoint()` MUST 实现（`:127-131`）；
  持久化集成归 B14F1；
  ⑧ **defer 定位（增量 Q5 = A）**：上游 `defer=True` 节点的 join 通道载体
  （`graph/state.py:1563-1565` 实测）⇒ **B28F1** 的 defer 兑现消费本类；本增量只交付
  **载体 + 通道级语义**（全局接线归 B7F1 · 静默门 / `finished` 位 / 去告警归 B28F1 ·
  FR-111）。

- **FR-104（可选四类 · 增量 Q1 = A 一批全量）**：系统 MUST 新增下列四类（类名逐字 ·
  语义逐字含怪癖 · 构造签名沿用 freegraph 冻结族 + 上游语义参数）：
  - **`AnyValue`**（`channels/any_value.py:15`）：存**末值**（「假定多值全等」· **无**多值
    冲突报错 `:52-61`）；**怪癖：空序列 ⇒ 清除**（有值 ⇒ 置无值返真；无值 ⇒ 返假
    `:53-58` —— 空序列行为**逐类上游同款**：与 `EphemeralValue` 的 P2-a 口径同款
    （清除）· 与 `LastValue` / `BinaryOperatorAggregate`（无操作）不同 · 更替登记 #3
    勘正版）；`get` / `is_available` 同基线口径（`:63-69`）。
  - **`UntrackedValue`**（`channels/untracked_value.py:15`）：存**末值** · **永不 checkpoint**
    （`checkpoint()` 载荷恒为 `_MISSING` · 上游 `:48-49` · **通道侧本增量交付** ·
    持久化集成归 B14F1 · plan 轮勘正）；构造带 `guard: bool = True`
    （上游 `:23`）：`guard` = 真且一步多值 ⇒ **显式失败**（上游消息要点 `UntrackedValue(guard=True)
    can receive only one value per step…` `:56-65`）；`guard` = 假 ⇒ 取末值不报错。
  - **`Topic`**（`channels/topic.py:23`）：可配置 PubSub 主题 · 构造带 `accumulate: bool = False`
    （上游 `:36`）；**非 accumulate ⇒ 每次 `update` 调用开头先清空已积值**（清空调用计入返回值 ·
    `:77-85` · 怪癖逐字）；写入值支持**一层 list 摊平**（`_flatten` `:13-18`）；`get` ⇒ 值列表
    副本或 `EmptyChannelError`（上游**抛类本身** `:91` —— freegraph 按基线 FR-017 抛**带结构化
    `key` 的实例** ⇒ **机制差异登记** · 捕获行为无可观察差异 · 同裁定 6 / 17 先例）；
    `accumulate` = 真 ⇒ 跨调用累积。
  - **`DeltaChannel`**（`channels/delta.py:25`）：**批式归约通道** —— 归约器签名
    `(state, [write1, write2, ...]) -> new_state`（**非**基线二元 `(a, b)` · **新归约形态** ⇒
    `binary-criterion.md` §2 / §3 权威表**只增**行义务 · 既有行号与测试断言不变 · FR-108 ③）；
    `update`（`:159-183`）：空 ⇒ 返假；批内 `Overwrite`（第二个 ⇒ 显式失败 `:163-172`）⇒
    **直接覆盖**（`copy` 语义 · `None` 包装值 ⇒ 空实例 `:174-180`）；否则
    `reducer(当前值或空值, 全批 list)`（`:181-183`）；构造校验 `snapshot_frequency <= 0` ⇒
    `ValueError`（`:77-79` · 缺省 1000）；**checkpoint 面拆分**（plan 轮勘正 · 见
    「更替登记」末「勘正登记」）：通道侧 `checkpoint()` 恒返 `_MISSING`（上游
    `:193-204` · **本增量交付**）+ `from_checkpoint()` 最小形态（按载荷恢复或 `_MISSING` ·
    ABC 抽象方法 MUST 实现）；**delta 快照集成面**（`_DeltaSnapshot` blob 形状 ·
    `replay_writes` `:139` · saver 的 `get_delta_channel_history` 对接 —— B2F1 已留过渡
    stub · `counters_since_delta_snapshot` 元数据）按基线裁定**归 B14F1**（持久化集成 ·
    更替登记 #7 勘正版）⇒ 本增量交付**通道载体 + 通道级归约语义 + 构造校验 +
    通道侧 checkpoint 面**；上游标该类 **Beta**（`delta.py:29-37` warning 逐字在案）⇒
    **治理登记**：
    上游版本变化 MUST 重新核实（原则 XI · COMPAT 维护规则）—— **不是「留给 v2」**。

- **FR-105（`Overwrite` 哨兵 + binop 覆盖处理 · 上游 `binop.py:44` 同款）**：
  ① **载体**：freegraph 自有 `Overwrite`（零依赖红线 ⇒ MUST NOT import `langgraph.types`；
    形状逐字：`@dataclass(slots=True)` · **两字段** = `value: Any`（`types.py:1016`）+
    `type` 判别字段（缺省 `"__overwrite__"` · `:1019` —— dataclass 被 JSON 序列化剥型后
    仍可被 reducer 识别 = 下方 ② 形态 ③ 的来源 · 类本体 `:977-978`）；
    **落点 = L2**（`freegraph.runtime` 导出 · 与增量 Q3 = A「公开面零变更」一致）⇒ 与上游
    `langgraph.types` **公开落位**的差异**登记 DIFF**（语义逐字 · 落位收窄；若 freechain 将来
    需公开面 ⇒ 另行追认 —— v1 owner = 该追认动作 · **能力本身本增量已交付** · 非「留给 v2」）；
  ② **识别三形态逐字**（`_get_overwrite` `binop.py:31-51`）：dataclass 实例（`:44`）·
    单键 dict `{"__overwrite__": value}`（`:46-48` · 哨兵键 `"__overwrite__"` · 上游
    `_internal/_constants.py:95` `sys.intern` 同款）· JSON 剥型形态
    `{"value": …, "type": "__overwrite__"}`（`:49-50`）；
  ③ **binop 处理 = 覆盖而非归约**：`BinaryOperatorAggregate.update` 收到 `Overwrite` ⇒
    值 := 包装值 · **MUST NOT 调用归约器**（`binop.py:139-140`）；**同批第二个 `Overwrite`
    ⇒ 显式失败**（`:132-138` · 上游消息要点 `Can receive only one Overwrite value per
    super-step.`）；**怪癖：同批 `Overwrite` 之后的普通值被跳过不归约**（`:142-143`
    `if not seen_overwrite:` · 原则 XI 逐字含怪癖）；
  ④ **与既有基线的交互**：FR-006（空值推导）/ FR-007（首值直存 + 逐个归约）**不变** ——
    `Overwrite` 处理叠加在既有 `update` 分支之上（`:126-128` 首值直存先行 · 与上游同构）；
  ⑤ `DeltaChannel` 的 `Overwrite` 分支共用同一识别函数（FR-104 · `delta.py:13` import 实测 ·
    `:159-172`）。

- **FR-106（通道级 `finish()` / `consume()` 钩子 · additive · 既有签名零改动）**：
  ① 新通道类 MUST 提供**通道级** `finish()` / `consume()` 钩子（语义逐字按类 · 上游缺省
    no-op 返假 `channels/base.py:101-121`）；
  ② 钩子的落点形态（抽象基类默认钩子 vs 具体类实现）由 **plan** 定；约束：**既有四操作
    （`update` / `get` / `is_available` / `clear`）的签名与语义逐字不变** · 既有三类通道
    **可观察行为零改动**（缺省 no-op ⇒ 第三方自定义通道不受影响 · SC-017 可替换性回归不变）；
  ③ freegraph 特有 `clear()` 与上游 `consume()` 的映射：新通道的 `clear()` 语义 = 基线语义
    （清空 ⇒ 无值）· 与上游 `consume()` 的清除效果同构；方法面组合由 plan 定 · **可观察语义
    MUST 与上游逐字**；
  ④ **边界（增量 Q5 = A）**：钩子**仅通道级** —— 全局 `finish()` 收官接线归 **B7F1** ·
    defer 全局静默门 / checkpoint `finished` 位 / 去告警归 **B28F1**（FR-111）⇒ 本 feature
    MUST NOT「顺手实现」全局接线。

- **FR-107（零依赖红线 · 延伸到新代码 · 与 B4F1 FR-106 同口径）**：新通道实现路径 MUST NOT
  import 任何第三方（**AST 扫描 + `sys.modules` 门禁** · 依赖闭包空集恒绿）；基线 FR-015 /
  SC-005 口径适用于全部新增模块；`dependencies = []` 与宪法 **v1.7.0 / v1.17.0 不变**；
  「**缺组件不 pip**」= COMPAT 设计决定 4。注：上游 `DeltaChannel` import
  `langgraph.checkpoint.*` / `typing_extensions`（`delta.py:8-19` 实测）⇒ freegraph 实现 MUST
  以**标准库等价物**替代（checkpoint 集成面归 B14F1 ⇒ 本增量**不产生**该依赖面）。

- **FR-108（既有冻结面不变 · 只增不删）**：
  ① `Channel` 抽象**既有四操作**的签名与语义逐字不变；既有三类通道（`LastValue` /
    `BinaryOperatorAggregate` / `EphemeralValue`）行为逐字不变（含 `clear()` / 空值推导 /
    首写分支 / 多值 guard）；
  ② `ChannelSpec` / `SchemaSpec` 字段（B4F1 FR-020 冻结）**只增不删** —— 新通道若需新规格
    字段 ⇒ 走「只增」+ 登记（**本增量预判：无需 schema 侧改动** —— 新通道与路由通道同款
    **显式创建** · 不由 schema 推导 · 见 ⑤）；
  ③ `binary-criterion.md` §2（16 类）/ §3（2 类）权威表**只增不改** —— `DeltaChannel` 的
    批式归约器是**新归约形态** ⇒ 增行义务已登记（既有行号 / 测试断言不变）；
  ④ **纯度口径的加性扩展**（FR-013 ① / SC-009 / SC-022）：公开属性集合与实例槽位白名单按
    **新类注册表**加性扩展（AfterFinish 族 + `finished` · 屏障族 + `names` / `seen` ·
    `Topic` 族 + `values` / `accumulate` · `UntrackedValue` 族 + `guard` · `DeltaChannel` 族 +
    `reducer` / `snapshot_frequency`）—— **既有三类通道的断言不变**（其集合仍恰为基线值）；
  ⑤ **映射入口零改动**：`build_channel` / `build_channels` 行为不变 —— 新通道**不由 schema
    推导**（同路由通道先例 · 上游消费方也是显式构造 · `graph/state.py:1561-1568`）。

- **FR-109（差分测试 · 通道级对跑 · 增量 Q4 = A）**：每个新通道类 MUST 与上游 `langgraph
  1.2.11` **同场景对跑**：交付面协议（`update` / `get` / `is_available` / `consume` /
  `finish` + 基线特有 `clear`）+ AfterFinish 的 finish 前/后行为 + barrier 的 `seen` 累积
  （含空 `names` 空真边界）+ `Overwrite` 旁路（含「同批 Overwrite 后普通值跳过」怪癖）+
  可选四类各自语义；**判词三态（SAME / DIFF / STRICTER）** · **判定表固化快照**；复用
  `tests/differential/` 机制（**缺席即 skip** · CI differential 组钉 `langgraph==1.2.11`
  真实执行）。`copy` / `checkpoint` / `from_checkpoint` **已在 ABC**（P2-a 现状 ·
  `channel.py:131-159` · plan 轮勘正）⇒ 对跑面**含其通道级行为**（`checkpoint()` 载荷
  形状 · `from_checkpoint()` 往返重建 · `copy()` 浅共享 —— **无持久化依赖** · 与上游
  `base.py:40-65` 直接可比）；**持久化集成**（saver 存取载荷 · `DeltaChannel` 快照回放 ·
  `get_delta_channel_history`）归 **B14F1**（其对跑登记承接）。

- **FR-110（公开面与 COMPAT 登记 · 增量 Q3 = A）**：新通道类进 `runtime.__all__`
  （**L2 内部导出** · 与既有 4 个通道符号同款处置 · 该包自我声明「不承诺稳定性」）；
  **G7（契约层 27）/ G15（门面 10）零改动**；COMPAT 机读段**不新增行**（判据 = 契约层 ∪
  门面层）；下游承接以「承接条款 / 承接注记」登记（B7F1 / B28F1 / B29F1 / B27F1 / B8F2 /
  B14F1）。**承接义务 ①**：`runtime.__all__` 由 **23 → 扩容**触碰既有冻结断言（符号数 /
  通道清单 / 覆盖率类）⇒ 实现轮 MUST **同批扫描**并回填（扫描清单登记于「回溯修订义务
  登记」项 7）。

- **FR-111（defer 边界与归属 · 增量 Q5 = A）**：本增量交付 = **载体 + 通道级语义**；验收 =
  **通道级**（单测直接构造通道对象驱动 · MUST NOT 依赖全局 finish 接线）；归属写死 ——
  全局 `finish()` 收官接线 → **B7F1**（COMPAT :36 · 串行步 8 · 承接注记见回溯义务项 3）·
  defer 全局静默门 / checkpoint `finished` 位 / 去告警 → **B28F1**（COMPAT :60 四件套 ·
  串行步 16 · 尚未立项 ⇒ 立项时核对承接）；本 feature MUST NOT 实现全局接线（防越界 ·
  B2F2「载体先行」先例同构）。
  ⚠️ **落实注记（2026-12-06 · B7F1 `finish()` 收官增量 · 回填）**：本条指名的
  「**全局 `finish()` 收官接线 → B7F1」**已由 **B7F1 收官增量**兑现 —— 静默检测
  （dry-run 下一轮触发判定为空 · 上游 `pregel/_algo.py:336` 语义同构）+ **全部通道**
  `finish()` + 版本推进（FR-002 同一机制 · 异常回滚 · DR-4）+ 三入口一致 · 判据 =
  `specs/b7f1-superstep-loop/` 的 spec 增量节（FR-036…FR-040 · SC-027/028 · 裁定 38–43）
  + 契约 §5.5 + I-17…I-20 · 验收 V13/V14（`specs/b5f1-channels/contracts/channel-contract.md`
  §8.12 的 **I-8-1** 行同步回填）。defer 四件套余量归属不变（B28F1 / B14F1+B15F1 /
  B6F1 / B27F1）。**只加注记 · 不改本 spec 任何判据。**

### 增量成功标准（SC-101…SC-112）

- **SC-101（`LastValueAfterFinish` 通道级语义）**：FR-101 ①–⑧ 逐条断言命中率 == **100%**
  —— finish 前 `get` 抛错 / `is_available` 为假 · finish 后可用 · `consume` 后即清除 ·
  **新写入复位 `finished`**（finish 后再写入 ⇒ 又不可用）· 一步多值**取末值不报错**（怪癖
  断言：与 `LastValue` 抛错行为**并存**）· 空序列无操作 · `(value, finished)` 形状登记存在 ·
  `MISSING` 对位哨兵语义；差分对跑判词入固化表（FR-109）。
- **SC-102（`NamedBarrierValue`）**：`seen` 累积三规则（新值记账 / 重复值不记账 / 非 `names`
  值**显式失败**且值不变）+ 全收才放行 + **`get` 返回 `None` 怪癖**（放行信号非值）+
  `consume` 复位 + **空 `names` 空真边界**（构造后即可用）—— 命中率 == **100%**；差分对跑。
- **SC-103（`NamedBarrierValueAfterFinish`）**：`finish` / `consume` 双槽语义逐条（③–⑥）
  命中率 == **100%** + 差分对跑 + **B7F4 零改动断言**：触发层屏障的既有行为与既有差分场景
  **全绿**（断言修改数 == **0** · 并存不改判）。
- **SC-104（可选四类）**：每类至少 **1 正 + 1 负**用例 —— `AnyValue`（末值覆盖 / **空序列
  清除怪癖**两分支）· `UntrackedValue`（guard 真多值失败 / guard 假取末值 / checkpoint 载荷
  恒无值）· `Topic`（accumulate 假「调用即清」/ accumulate 真累积 / 一层 list 摊平 / 空值
  抛错）· `DeltaChannel`（批式归约 `reducer(state, [writes])` / 批内 Overwrite 覆盖 / 第二个
  Overwrite 失败 / `snapshot_frequency <= 0` 构造 `ValueError`）—— 命中率 == **100%**；
  逐类差分对跑。
- **SC-105（`Overwrite`）**：覆盖而非归约（该值对应的**归约器调用次数增量 == 0**）· 同批
  第二个 Overwrite 显式失败率 == **100%** · **同批 Overwrite 后普通值被跳过**（怪癖断言 ·
  最终值 == Overwrite 包装值）· 识别三形态各 ≥ 1 例 · 与既有 FR-006 / FR-007 分支的叠加
  行为与上游一致（差分判词入表）。
- **SC-106（钩子 additive）**：既有三类通道**可观察行为零改动** —— 既有断言全绿且**修改数
  == 0**；第三方自定义通道（未覆写钩子 ⇒ 缺省 no-op）的可替换性回归（SC-017）**全绿**。
- **SC-107（零依赖）**：新增模块的 AST 第三方 import 数 == **0** · `sys.modules` 增量中非
  标准库条目数 == **0**（口径同 SC-005）· `dependencies = []` 不变（构建元数据核验）。
- **SC-108（冻结面）**：既有四操作签名逐字一致率 == **100%** · `ChannelSpec` / `SchemaSpec`
  字段删除数 == **0** · `binary-criterion.md` §2 / §3 既有行未改（`DeltaChannel` 新行**已登记**
  增行义务）· 既有三类通道纯度断言（FR-013 ① / SC-009）**不变且绿**（新类白名单扩展为
  **加性** · 更替登记 #4）。
- **SC-109（差分）**：新通道类对跑覆盖率 == **100%**（**全部**新增类入表）· 判定表固化快照
  存在 · 「缺席即 skip」机制回归绿 · CI differential 组钉 `langgraph==1.2.11`（版本核验）。
- **SC-110（公开面）**：G7 == **27** · G15 == **10** · COMPAT 机读段新增行数 == **0** ·
  `runtime.__all__` 扩容清单登记在案 · **既有冻结断言扫描清单完备**（承接义务 ① ·
  扫描覆盖：符号数 / 通道清单 / 覆盖率 / 纯度白名单四类断言源）。
- **SC-111（defer 边界）**：通道级验收**不依赖全局接线**且全绿 · 本 feature 交付中「全局
  finish 接线 / 静默门 / 去告警」的实现数 == **0**（归属断言：B7F1 / B28F1 条款在案）。
- **SC-112（acceptance.py 同批同步 · 承接义务 ②）**：`harness/verification/B5F1/acceptance.py`
  的新通道断言全绿 · 覆盖率基线（SC-015 口径）**保持或同批更新**（新模块纳入 100% 基线 ·
  既有 149 条断言的处置登记：拆分而不删）· `manual-verification.md` 五段式 + 来源覆盖表
  同批更新（新增条目全部带本轮重核实的上游锚点）。

### 冻结面与既有口径的更替登记（增量 vs 历史）

> 基线（2026-11-08）条款**整体保留为历史**；下表逐条标注**被本增量更替 / 收敛 / 保留**的口径
> ⇒ 正文不留两套互相矛盾的 MUST。未列入本表的基线条款**全部继续有效**。

| # | 历史条款（基线） | 历史口径 | 现行口径（2026-12-06 增量后） | 依据 |
|---|---|---|---|---|
| 1 | 裁定 13 · FR-018 · Out of Scope「`Topic` / `Barrier` 等通道类型 MUST NOT 实现」 | v1.0 只需三类通道 | **被更替**：本增量交付 `LastValueAfterFinish` / `NamedBarrierValue`（+AfterFinish）/ `Topic` / `AnyValue` / `UntrackedValue` / `DeltaChannel`（`Barrier` 无上游同名类 —— 上游对位 = `NamedBarrierValue` · 登记） | 增量 Q1 / Q2 = A · FR-101…FR-104 |
| 2 | Out of Scope「`Overwrite` 旁路值不做」 | 不在最小契约 C1–C27 内 | **被更替**：FR-105 交付（上游 `channels/binop.py:44` 同款 · 三形态 + 怪癖逐字 · 落位 L2 的 DIFF 登记） | 增量 Q1 = A |
| 3 | FR-002「空序列 ⇒ 无操作返假」 | 对全部通道普适 | **勘正（2026-12-06 实现轮 · P2-a 现状实证）**：空序列行为**逐类上游同款** —— `LastValue` / `BinaryOperatorAggregate` ⇒ 无操作（返假）· `EphemeralValue` ⇒ **清除**（有值返真 · P2-a 现状 · 基线语义测试 `test_channel_semantics.py:376-390` 已钉）· `AnyValue` ⇒ **清除**（上游 `any_value.py:52-58` · 与 Ephemeral 同款）⇒ FR-002「空序列 ⇒ 无操作」的字面**实际仅对 `LastValue` / `BinOp` 成立**（基线 FR-002 / Edge Cases 的措辞债属 **P2-a 轮遗留** · 不属本增量 · 已上报待处置）；新类**无「登记例外」**（与 Ephemeral 同款 · 原 #3 表述作废） | FR-104 · 实现轮实证 |
| 4 | FR-013 ① / SC-009 / SC-022 纯度白名单（公开属性恰 4 · 槽位 ⊆ 4） | 既有三类通道口径 | **加性扩展**：新类按注册表扩展（`finished` / `names` / `seen` / `values` / `accumulate` / `guard` / `snapshot_frequency` 等）· **既有三类通道的断言不变** | FR-108 ④ |
| 5 | FR-004「一步内多值 ⇒ 显式失败」 | `LastValue` / `EphemeralValue` | **约束对象不变 + 新类例外登记**：`LastValueAfterFinish` **不加** guard（上游本类无 guard · `last_value.py:122-128` 实测 · 取末值）· `UntrackedValue` 的 guard 由构造参数控制（缺省真）· `AnyValue` 无 guard（假定多值全等） | 原则 XI 逐字含怪癖 |
| 6 | SC-012 / FR-018「契约层 **18** / 门面 **7**」 | 2026-11-08 基线计数 | **按现行口径重读**（承接义务 ③）：门面 **10** / 契约层 **27** / runtime **23**（本增量扩容）/ COMPAT 机读段 **33** 行；「零新增公开 API ⇒ 矩阵零新增行」的**结论不变** | B1F1 / B2F1 / B2F2 增量 |
| 7 | Out of Scope「`copy` / `checkpoint` / `from_checkpoint` 属 B14F1」 | 基线口径（2026-11-08） | **收敛（plan 轮勘正 · P2-a 现状）**：通道侧协议方法**已在 P2-a（2026-11-12）进入 ABC**（`channel.py:131-167` · `from_checkpoint` 为抽象方法 · 调度器 `superstep.py:640-645` 已用于每轮新建实例 · 契约 I-20 已列 9 个可调用项）⇒ 新通道的 `checkpoint()` / `from_checkpoint()` / `copy()` = **本增量交付**（载荷形状见 FR-101 ⑦ 等 · 对跑面含之 · FR-109）；**持久化集成**（saver 存取载荷 · `DeltaChannel` 快照回放）仍归 **B14F1** | P2-a 实测 · 见下「勘正登记」 |
| 8 | `upstream-parity.md` N-01 / N-02 / N-03 / N-04 行（「不做」） | 基线证据表 | **实现轮同批修订**：N-01（`Overwrite`）→ 已交付 · N-02（`Topic` / `NamedBarrierValue` / `AnyValue`）→ 已交付 · N-04（`consume` / `finish` 钩子）→ 通道级已交付（ABC 缺省已在 · P2-a）· N-03（`copy` / `checkpoint` / `from_checkpoint`）→ **勘正**：通道侧已在 P2-a 实现（该行自基线时已过时）· 新通道通道侧方法本增量交付 · 持久化集成仍归 B14F1 | 回溯义务项 8 · 勘正登记 |
| 9 | 标题 / 正文「**三类通道**」框架 | 历史框架 | **历史保留**：通道面对齐上游 **9 模块 + `Overwrite` 哨兵**（本增量交付后 · 类名逐字上游） | COMPAT B5F1 行 :34 |
| 10 | B7F4 **H-4**「MUST NOT 新增通道类型」（屏障 = 触发层实现） | 对 **B7F4 自身**的约束 | **B7F4 自身不变**（H-4 对其继续有效）；本增量的通道类与触发层屏障**并存**（B7F4 行为零改动）· 迁移候选登记给后续步（v1 期治理 · 非 v2） | 增量 Q2 = A · SC-103 |

> **📌 勘正登记（2026-12-06 · `/speckit.plan` 轮发现并修正 · 宪法原则 VIII）**：clarify 轮
> 未实证 **P2-a（2026-11-12 上游对齐）**后 `Channel` ABC 的现状 —— 实证现状：`copy()` /
> `checkpoint()` / `consume()` / `finish()` **缺省实现** + **`from_checkpoint()` 抽象方法**
> 已在（`src/freegraph/runtime/channel.py:131-167` · 调度器 `superstep.py:628-646`
> `_run_channels` 已用其每轮新建实例 · 契约 I-20 已列 9 个可调用项）。原增量表述
> 「`copy` / `checkpoint` / `from_checkpoint` 方法本体归 B14F1 · 本增量只冻结登记载荷形状」
> **与代码现状不符**（`from_checkpoint` 不实现则新通道类**无法实例化** —— ABC 抽象方法）
> ⇒ 已同批勘正：FR-101 ⑦ / FR-102 ⑦ / FR-103 ⑦ / FR-104（UntrackedValue · DeltaChannel）/
> FR-109 / 增量裁定 Q4 📌 注记 / 本表 #7 #8 / v1 审计表 / 回溯义务项 5 · 6 / FR-018 注记 /
> Out of Scope「checkpoint 写入」条。**勘正后口径**：通道侧协议方法（`checkpoint()` 载荷 ·
> `from_checkpoint()` 重建 · `copy()` 浅共享）= **本增量交付**（无持久化依赖 · 对跑面含之）；
> **持久化集成**（saver 存取载荷 · `DeltaChannel` 快照回放 · `get_delta_channel_history`）
> = **B14F1**。
> **另勘正（第 16 处 · plan 轮实测）**：`Overwrite` 字段形状为**两字段** —— `value: Any`
> （`types.py:1016`）+ `type: Literal["__overwrite__"] = "__overwrite__"` 判别字段
> （`:1019` · dataclass 自身的 JSON 序列化结果即三形态中的形态 ③）⇒ FR-105 ① 的
> 「单字段 `value`」表述已同批订正（plan W1 同步）。

### v1.0 完整性审计（圆满定义镜头 · 逐条给 v1 owner · 无「留给 v2」）

> 镜头 = 发起者 v1.0 圆满定义（**runtime 第一目标** · v2 已取消 · 数据可导出可被调用 = 圆满）。
> 通道层 = 「状态如何累积 / 覆盖 / 放行」的**语义地基**（`LastValueAfterFinish` 是 defer 的
> **必需载体** —— COMPAT B28F1 行 :60 明载）。缺口清单对齐 `COMPAT.md` 功能域 B 行（:247 ·
> 「缺 `LastValueAfterFinish` · `finish()` · `checkpoint_ns`」）—— **本增量只销第一缺口**；
> `finish()` / `checkpoint_ns` 的 owner 是 **B7F1** · 销账措辞 MUST NOT 越界。

| 缺口 / 能力项 | v1 owner | 本增量的动作 |
|---|---|---|
| `LastValueAfterFinish`（通道载体） | **本增量（B5F1）** | FR-101 交付 ⇒ 功能域 B 行该缺口**销账**（COMPAT 更新归下一棒 · 义务项 1） |
| `NamedBarrierValueAfterFinish`（defer 必需） | **本增量（B5F1）** | FR-103 交付（上游 `graph/state.py:1563-1565` 的 defer join 载体对位） |
| `NamedBarrierValue`（基类） | **本增量（B5F1）** | FR-102 交付（增量 Q2 = A 双类 · 与 B7F4 触发层屏障并存） |
| `Topic` / `AnyValue` / `UntrackedValue` / `DeltaChannel` | **本增量（B5F1）** | FR-104 交付；消费方立项时核对承接：**B29F1**（节点策略 / `Topic`）· **B27F1**（子图 / `DeltaChannel` 潜在）· **B8F2**（stream v2 潜在） |
| `Overwrite` 旁路 | **本增量（B5F1）** | FR-105 交付（落位 L2 的 DIFF 登记 · 公开化追认 = 将来动作 · 能力已交付） |
| `finish()` 收官接线（全局） | **B7F1**（串行步 8 · COMPAT :36） | 本增量只交付**通道级钩子**（FR-106）· B7F1 承接注记（义务项 3） |
| defer 全局静默门 / checkpoint `finished` 位 / 去告警 | **B28F1**（串行步 16 · COMPAT :60 四件套 · 尚未立项） | 载体已交付 ⇒ 立项时核对承接（义务项 5） |
| `checkpoint_ns` 维度 | **B7F1**（依赖 B27F1 · COMPAT :36） | **不属本增量** · 销账措辞不得越界（本行即防越界声明） |
| 新通道的通道侧 `checkpoint()` / `from_checkpoint()` / `copy()`（协议方法） | **本增量（B5F1）** | P2-a 现状已在 ABC ⇒ 本增量交付（FR-101 ⑦ / FR-102 ⑦ / FR-103 ⑦ / FR-104 · 对跑面含之 · FR-109） |
| `DeltaChannel` delta 快照集成（`_DeltaSnapshot` / `replay_writes` / `get_delta_channel_history` 真实现）+ saver 载荷持久化 | **B14F1**（B2F1 已留协议 stub） | 本增量只交付通道侧 `checkpoint()` 恒 `_MISSING` + 最小 `from_checkpoint()` |
| 屏障载体迁移（触发层 vs 通道类） | **后续步裁定**（v1 期治理机制：原则 XI / XII + COMPAT 维护规则 · **不是 v2**） | 「迁移候选」登记（增量 Q2 = A · SC-103 零改动断言） |
| `DeltaChannel` 上游 Beta 面漂移 | **本增量登记 + 原则 XI 常设**（上游版本变化重新核实） | FR-104 治理登记（`delta.py:29-37` Beta warning 在案） |
| 通道注解形态注入（`Annotated[T, SomeChannel(...)]`） | **后续治理**（B29F1 / B27F1 立项时核对 · COMPAT 维护规则 · **analyze 轮 C2 裁定 · 发起者批准 2026-12-06**） | **登记为已知 DIFF**：上游 `_is_field_channel`（`graph/state.py:1864,1876-1901` · 含 DeltaChannel 参数化特判 `:1881-1893`）支持注解注入（通道实例或子类均可）· freegraph 基线 Out of Scope（B4F1 裁定 13）= 不支持 ⇒ 本增量 7 类的消费路径 = **显式构造**（上游 defer/join 接线本身也是显式构造 `graph/state.py:1561-1568` ⇒ **不阻塞 B28F1 / B7F1**）· 将来若需 schema 注解声明 ⇒ 另行裁定（触 B4F1 解析层 · 不属本增量） |

**审计结论**：上表**无一行**写「留给 v2 / freechain 再说」（v2 已取消 —— COMPAT v1 圆满清单
设计决定 1）；每个缺口都有 **v1 owner**；可视化三点（mermaid / 事件流导出 / IDE 钩子）不属
通道层职责（owner 分别为 B22F1 / B35F1+B8F2 / B34F1 · 本增量不触碰）。

### 回溯修订义务登记（本轮只改 spec · 以下均为后续义务）

> 本轮（Session 2026-12-06）**只改本 spec**；下列义务按「下一棒」排序登记 ——
> `plan.md` / `tasks.md` 同步归 **`/speckit.plan`**（下一棒），其余归实现轮与后续 feature。

1. **`COMPAT.md`**（下一棒 / 实现轮）：B5F1 行（:34）状态更新（增量交付范围逐类列明）·
   §4.1 串行步 7（:92）状态 · 功能域 B 行（:247）「缺 `LastValueAfterFinish`」**销账**
   （⚠️ `finish()` / `checkpoint_ns` 两缺口 owner 是 **B7F1** · 销账措辞 **MUST NOT 越界**）·
   B7F1 行（:36）/ B28F1 行（:60）承接注记。
2. **`harness/verification/B5F1/acceptance.py` + `manual-verification.md`**（实现轮
   **同批同步** · **承接义务 ②** —— 验收脚本不挂 CI ⇒ 会腐烂 · B2F2 增量教训）：新通道断言
   全量补入 · 覆盖率基线处置（SC-015 口径：`channel.py` / `mapping.py` 的 100% 基线**保持或
   同批更新**纳入新模块 · 既有 **149 条**断言的处置 = **拆分而不删** · B2F1 收尾先例）·
   五段式 + 来源覆盖表更新（新增条目全部带**本轮重核实**的上游锚点）。
3. **`specs/b7f1-superstep-loop/spec.md`**（finish 消费方 · **承接注记**）：现行 spec 无
   `finish()` 条款（本轮实证）⇒ 新立承接节：通道级 `finish()` / `consume()` 钩子已可用
   （FR-106 形状）· 全局收官接线是 B7F1 的职责（COMPAT :36）· defer 边界（FR-111）。
4. **`specs/b7f4-multisource-join/spec.md`**（承接注记）：`NamedBarrierValue` 通道类与
   触发层屏障**并存**（增量 Q2 = A）· H-4「不新增通道类型」是对 B7F4 **自身**的约束、
   继续有效 · 本增量对 B7F4 行为**零改动** · 「迁移候选」登记给后续步。
5. **尚未立项的下游**（「**立项时核对承接**」注记 · 登记入 `harness/features/README.md`）：
   **B28F1**（defer 四件套 · 载体 = FR-101 / FR-103）· **B29F1**（`Topic` 等消费方 / 每节点
   输入通道收窄）· **B27F1**（`DeltaChannel` 潜在消费方 / 子图）· **B8F2**（stream v2 潜在
   消费方）· **B14F1**（saver 载荷持久化 + `DeltaChannel` delta 快照集成
   （`replay_writes` / `get_delta_channel_history` 真实现）—— 新通道的通道侧协议方法已按
   P2-a 现状 + FR-101 ⑦ 等在本增量交付 · plan 轮勘正）。
   ⚠️ **通道注解形态注入**（analyze 轮 C2 裁定 · v1 审计表已增行）：本增量 7 类的消费路径 =
   **显式构造**（上游 defer/join 接线亦为显式构造 · 不阻塞 B28F1 / B7F1）· **B29F1 / B27F1
   立项时**若消费需要 schema 注解声明（`Annotated[T, SomeChannel(...)]` · 上游
   `graph/state.py:1864,1876-1901`）⇒ **另行裁定**（触 B4F1 解析层 · 不属本增量）。
6. **`src/freegraph/runtime/`**（实现落点 · 登记给 tasks · **本轮不动**）：新模块（划分冻结
   于 plan I-4：`overwrite.py` / `defer_channels.py` / `optional_channels.py`）· `channel.py`
   （`BinaryOperatorAggregate.update` 的 `Overwrite` 分支 · additive）· `errors.py`（+ 新错误
   类型 · additive · 见 plan I-4 / I-5）· `mapping.py`（**零改动**核验 · FR-108 ⑤）·
   `__init__.py`（`__all__` 扩容 + docstring 通道清单与计数口径更新）· `superstep.py`
   （**零改动** · 触发层屏障是既有 · 迁移候选不属本增量）。
7. **`tests/`**（**本轮不动**）：单测（新通道逐类断言 · SC-101…SC-106）· 差分场景
   （`tests/differential/` 新增对跑文件 · FR-109）· 零 import 门禁（FR-107 · AST /
   `sys.modules`）· **既有冻结断言扫描清单**（**承接义务 ①** —— 符号数 / 通道清单 /
   覆盖率 / 纯度白名单四类断言源 · B2F2 增量教训 **20 文件 33 处**变红需回填 ⇒ 同批扫描、
   **拆分而不删**）。
8. **`specs/b5f1-channels/contracts/`**（实现轮同批）：`channel-contract.md`（新类契约面 +
   钩子口径）· `upstream-parity.md`（N-01 / N-02 / N-04 行修订 · 新增 P-13+ 对照行 ·
   「核实环境」更新为**本轮实测**记录 · 更替登记 #8）。
9. **`plan.md` / `tasks.md`**（本 feature · 下一棒 **`/speckit.plan`**）：增量任务化
   （FR-101…FR-111 / SC-101…SC-112 进追溯表）；**plan 决策点**（本轮明确留给 plan ·
   约束已冻结）：① 屏障「非 `names` 值」的错误类型选择（约束：显式失败 · MUST NOT 破坏
   `InvalidChannelUpdateError` 冻结字段 · 差分钉上游消息要点）② `finish` / `consume` 钩子的
   落点形态（ABC 默认钩子 vs 具体类）③ `clear()` / `consume()` 的方法面组合 ④ 新模块的
   文件划分 ⑤ `Overwrite` dataclass 的模块落位（L2 内 · FR-105 ①）。
10. **承接义务三条登记**（2026-12-06 · `harness/features/README.md` 已固化）：
    **①** 破冻结面的 feature MUST **同批扫描既有冻结断言**（见项 7）· **②** MUST
    **同批同步对应 `acceptance.py`**（见项 2）· **③** 引用公开面时按**现行口径**重读 ——
    **门面 10 / 契约层 27 / runtime 23 / COMPAT 机读段 33 行**（SC-012 的旧「18 / 7」计数
    按此重读 · 更替登记 #6）。
11. **`harness/proposals/立项书.md` 历史注记 ×2**（实现轮同批 · **analyze 轮 C1 裁定 ·
    发起者批准 2026-12-06** · 先例 = 立项书 :430（B2F2）/ :522, :1227（B4F1））：给
    **:476 §5.2 B5F1 行**（特性名 / 1,060 行 / 小目标列 —— 增量交付范围以 COMPAT 与本 spec
    增量节为准）与 **:341 §4.6 defer 行**（前提 ③「通道集**恰三类**（B5F1）·
    `Channel.finish()` 为 no-op 且**从不被调用**」—— 通道集现为 **10 类** · 新类覆写
    `finish` · B28F1 已按 COMPAT 排期）两处追加「⚠️ 2026-12-06 历史注记
    （**立项时点口径**）」⇒ 注记文字实现轮拟稿（tasks **T065** 同批）· 发起者于 T070
    追认签署时顺带过目。

### 增量追溯（FR-101… ↔ SC-101…）

| FR | 主题 | 对应 SC | 上游锚点（本轮重核实 · `langgraph 1.2.11`） |
|---|---|---|---|
| FR-101 | `LastValueAfterFinish` 通道级语义 | SC-101 / SC-109 | `channels/last_value.py:81-151` |
| FR-102 | `NamedBarrierValue` 全收放行 | SC-102 / SC-109 | `channels/named_barrier_value.py:13-81` |
| FR-103 | `NamedBarrierValueAfterFinish` + B7F4 关系 | SC-103 / SC-109 | `named_barrier_value.py:84-167` · `graph/state.py:1561-1568` |
| FR-104 | 可选四类（`AnyValue` / `UntrackedValue` / `Topic` / `DeltaChannel`） | SC-104 / SC-109 | `any_value.py:15-71` · `untracked_value.py:15-73` · `topic.py:13-94` · `delta.py:25-204` |
| FR-105 | `Overwrite` 哨兵 + binop 覆盖处理 | SC-105 / SC-109 | `channels/binop.py:31-51` · `:123-144` · `types.py:977-978` · `_internal/_constants.py:95` |
| FR-106 | 通道级 `finish` / `consume` 钩子（additive） | SC-106 | `channels/base.py:101-121`（缺省 no-op） |
| FR-107 | 零依赖红线（延伸新代码） | SC-107 | 宪法 v1.7.0 / v1.17.0 · COMPAT 设计决定 4 |
| FR-108 | 既有冻结面不变（只增不删） | SC-108 | 基线 FR-013 ① / FR-017 / B4F1 FR-020 |
| FR-109 | 差分测试（通道级对跑） | SC-109 | `tests/differential/conftest.py`（缺席即 skip）· CI 钉 1.2.11 |
| FR-110 | 公开面与 COMPAT 登记（L2 内部） | SC-110 / SC-112 | 上游 `channels/__init__.py:14-29`（门面不导出）· G7 / G15 |
| FR-111 | defer 边界与归属（B7F1 / B28F1） | SC-111 | COMPAT :36 / :60 |

> **反向覆盖**：SC-101…SC-112 每条至少被一条 FR（或回溯义务项）映射 ——
> SC-112 ← FR-110 + 回溯修订义务登记项 2（承接义务 ②）；其余逐行对应如上。

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001（验收判据 A2）**：无归约器通道连续两次写入（**两次独立的写入调用**）后，
  读取结果 == **最后一次**写入值的命中率 == **100%**；该通道的归约器**调用次数 == 0**
  （「无归约器 ⇒ 覆盖」不得走归约路径）。
- **SC-002（验收判据 A1）**：归约型通道写入序列的结果 == `operator.add` 对同一序列的**逐次归约**结果，
  **逐元素相等**的命中率 == **100%**；对照基准 MUST 用 `operator.add` 本身，MUST NOT 用
  「与上游实时对照」代替（上游不进本 feature 的 CI · 沿用 B4F1 澄清 Q5 的口径）。
  > **📌 折叠起点（澄清轮 Q6）**：基准 MUST 是「**从通道初始值（推导出的空值）起逐次折叠**」——
  > 即 `reducer(reducer(空值, v1), v2)`，与上游 `binop.py:143` 的 `operator(current, new)`
  > **逐字同构**（`current` = 写入前的通道值，首次即空值）。
  > 提示词 A1 的字面写法「`operator.add(first, second)`」在 `operator.add` + 列表这一**具体用例**里
  > 与它**结果相同**（元素相同）⇒ 两者**不冲突**；但对 `max` / `mul` 这类与「空值折叠」不等价的归约器
  > **会分叉** ⇒ MUST NOT 把「从首值起折」当作基准。
- **SC-003（验收判据 A3）**：路由通道清空后：「有值」判定为真的次数 == **0**、
  读取返回上一次值的次数 == **0**、读取返回 `None` 冒充有值的次数 == **0**
  （MUST 抛通道空错误）；清空后再写入 ⇒ 恢复「有值」且新值 == 刚写入的值（命中率 == **100%**）。
- **SC-004**：通道的「有值 / 无值」判定 **100% 可判定**，**不存在第三种模糊状态** ——
  ① **覆盖型 / 路由型**通道的三种输入（从未写入 / 写入 `None` / 写入非 `None`）的判定结果 MUST 分别为
     「无值 / 有值 / 有值」，读取行为 MUST 分别为「抛错 / 返回 `None` / 返回该值」；
  ② **归约型**通道的「从未写入」MUST 按 FR-006 / FR-022 走（**自始「有值」**，值为空值）——
     「无值」与「值为 `None`」被混判的次数 == **0**；
  ③ **清空后**的通道 MUST 一律判定为「无值」（**含归约型通道** —— 清空 ≠ 回到初始状态 · FR-022 ③）。
- **SC-005**：三类通道的实现对 `langchain*` / `langsmith` / `langgraph*` / `pydantic` /
  `typing_extensions` 的**引用数 == 0**；导入 **`freegraph.runtime`**（L2 入口 · **逐字冻结**）后，
  `sys.modules` 增量中
  **非标准库**条目数 == **0**（「非标准库」口径 = 不在 `sys.stdlib_module_names` 中且不是 freegraph
  自身模块）；**环境变量读取次数 == 0**；**出站连接次数 == 0**。
- **SC-006**：一步内多值写入的处置 —— `LastValue` / `EphemeralValue` **抛错率 == 100%**，
  「静默取末值」的次数 == **0**；`BinaryOperatorAggregate` 对同一批值的归约结果
  == 逐个归约结果（逐元素相等）；归约器抛错时「通道值被改变」的次数 == **0**。
- **SC-007**：空值推导的正确率 == **100%**，覆盖面至少含 6 类：
  `list → []` · `int → 0` · `str → ""` · `dict → {}` ·
  `collections.abc.Sequence → []`（抽象容器映射）· **不可实例化类型 ⇒ 初始「无值」且首次写入
  直存新值（**单值**写入时归约器调用次数 == **0**）**；
  另：**两个同类型归约型通道的空值 MUST 是不同对象**（共享次数 == 0）——
  一个通道的归约 MUST NOT 污染另一个（FR-006 ④）。
- **SC-008**：schema → 通道映射的正确率 == **100%**（含「有归约器 ⇒ 归约型通道」·
  「无归约器 ⇒ 覆盖型通道」· 「路由通道 ⇒ 路由型通道」三类各 ≥ 1 例）；
  映射产出的通道数 == schema 的 key 数；映射顺序与 schema 的 key 顺序**一致**的命中率 == **100%**；
  归约器的**引用保持率 == 100%**（`channel.reducer is operator.add`）。
- **SC-009**：通道纯净性 —— 「持有」MUST 写死为**两个**可判定口径（澄清轮 **Q15**）：
  ① **公开**属性（4 个 `property`）的集合 MUST **恰为** {`key`, `value_type`, `value`, `reducer`}
     （MUST NOT 以 `dir()` 全集判定 —— 实现用 `__slots__` 私有槽）；
  ② **实例槽位**的集合 MUST ⊆ {`_key`, `_value_type`, `_value`, `_reducer`}（私有实现细节 · 名字逐字冻结）；
  持有节点 / 图结构 / 运行配置 / 时钟 / 句柄 / 锁的通道数 == **0**。
- **SC-010**：归约器的**引用保持率 == 100%**（MUST NOT 被包装 / 复制 / 部分应用）。
- **SC-011**：本 feature 新增代码的 import 图中，**L2 → L3 / L4 / L5 的边数 == 0**
  （层注册表**零改动**）；新增源文件的**署名头覆盖率 == 100%**。
- **SC-012**：本 feature **零新增公开 API** ⇒ 契约层公开符号面仍**恰为 18 个**、门面仍**恰为 7 个**；
  兼容矩阵**新增行数 == 0**（并在人工验证记录中显式记「无新增」）。
  （「公开面」的判定口径沿用 B4F1 裁定 6 ③ —— `freegraph.runtime` 的导出属 **L2 内部 API**，
  **不进**兼容矩阵。）
- **SC-013**：人工验证记录**存在**且五段式小节齐全（环境 / 步骤 / 实际输出 / 结论 / 遗留问题），
  **A1–A3 逐条有结论**；来源覆盖表对**全部**判据的覆盖率 == **100%**（无来源项数 == 0）。
- **SC-014**：三类通道的语义与上游的对应关系 MUST 逐条标注源码行号 ——
  缺标注的语义条目数 == **0**（覆盖语义 / 一步内多值冲突 / 空值推导 / 首次写入的 `current` /
  清空语义 / 有值无值判定 **六类**，逐条标注 `路径:行号` + 核实版本）。
- **SC-015**：**本 feature 新增/修改的代码**（`channel.py` / `mapping.py` 全文 + `errors.py` / `__init__.py`
  的**新增部分**）的**行覆盖 == 100%** 且**分支覆盖 == 100%**（覆盖率实测输出 MUST 记入人工验证记录
  的第 3 节「实际输出」；MUST NOT 把覆盖率工具写进仓库依赖声明 —— v1.0 依赖面为零）。
  > **📌 口径边界（澄清轮 Q14）**：`src/freegraph/runtime/` **整包**的覆盖率 MUST **一并记录**，
  > 但 MUST **NOT** 作为本 feature 的**阻断判据** ——
  > B4F1 的既有模块（`schema.py` / `reducer.py` / `errors.py`）**从未设过覆盖率判据**、无 100% 基线
  > ⇒ 本 feature MUST **NOT** 承担其历史债。
- **SC-016**：负向用例的存在性与全绿 —— 「一步内多值冲突」·「读取无值通道」·「归约器抛错」·
  「空值推导失败」四类负向用例 MUST 存在且全绿（每类 ≥ 1 例），每例 MUST 断言**显式失败**
  （MUST NOT 断言「静默通过」）。
- **SC-017**：可替换性 —— 用**只依赖通道抽象**的自定义通道子类实现，MUST 能在**不改动**抽象与既有三类
  通道的前提下被创建 / 写入 / 读取 / 清空（用例全绿）⇒ 抽象**真的**是可替换的实现单元。
- **SC-018**：两个错误类型的**捕获成功率 == 100%**（`except FreegraphError` 均可捕获）；
  结构化字段齐备率 == **100%**（`EmptyChannelError` 带 `key`；`InvalidChannelUpdateError` 带
  `key` / `received_count` / `expected_count`，且 `expected_count` == **1**）；
  错误对象携带**用户写入的值**的次数 == **0**（澄清轮 Q7）。
- **SC-019（跨 feature 的名字面 · 澄清轮 Q4）**：本 feature 冻结的**名字面**逐字一致率 == **100%** ——
  四个操作名（`update` / `get` / `is_available` / `clear`）· 四个属性名
  （`key` / `value_type` / `value` / `reducer`）· 四个类名（`Channel` / `LastValue` /
  `BinaryOperatorAggregate` / `EphemeralValue`）· 两个映射入口名
  （`build_channel` / `build_channels`）· 两个错误类型名（`EmptyChannelError` /
  `InvalidChannelUpdateError`）；「下游 feature 能按本 spec 的名字直接 import 并调用」的用例 MUST 全绿
  （至少覆盖：按冻结构造签名建通道 · 读 `key` / `value_type` / `value` / `reducer` ·
  经 `build_channel` / `build_channels` 拿到通道）。
  > **📌 口径**：这些名字属 **L2 内部 API**（`freegraph.runtime`）⇒ **不进**兼容矩阵、
  > **不计入** SC-012 的「公开面」统计（与 B4F1 裁定 6 ③ 同一口径）。
- **SC-020（`update()` 返回值口径 · 澄清轮 Q5）**：写入操作的返回值 MUST 表示「**本次调用是否写入了值**」，
  断言 MUST 覆盖三种情形且逐条成立 —— ① 写入序列**非空** ⇒ 返回**真**
  （含「归约后新值与旧值**逐字相等**」的情形）；② 写入序列**为空** ⇒ 返回**假**且通道值不变；
  ③ 一步内多值冲突而**显式失败**时 MUST **抛出**错误（MUST NOT 以返回值「假」代替失败）。
  「返回值被误读为『值是否变化』」的用例数 == **0**。
- **SC-021（A1 的折叠基准 · 澄清轮 Q6）**：A1 的对照基准 MUST 为「**从通道初始值起逐次折叠**」；
  用例 MUST 覆盖**两类归约器**并逐条成立 ——
  ① **与空值折叠等价**的归约器（如 `operator.add` + 列表）：通道结果 ==
     `reducer(reducer(空值, v1), v2)`，且与「从首值起折」的写法**结果相同**（二者不冲突）；
  ② **与空值折叠不等价**的归约器（如 `max`）：通道结果 == `reducer(reducer(空值, v1), v2)`，
     且与「从首值起折」的结果**允许不同**（此时 MUST 以**空值起折**为准）。
  「以『从首值起折』为基准而误判失败」的用例数 == **0**。
- **SC-022（规模口径 · 澄清轮 Q8 / Q15）**：① 持有**其它通道 / 状态表**引用的通道数 == **0**（⇒ 结构上无法遍历全体 key）；② 「schema 有 N 个 key」（N ≥ 100）与「schema 只有 1 个 key」两种情形下，**单通道**的写入 / 读取 / 清空所触及的状态条目数 MUST **相同**（差异 == 0）；③ 该判定 MUST 以**计数探针**实现 —— 探针口径 **逐字冻结** = `len(gc.get_referents(channel))`（通道的**直接引用**对象数 · research D-12），MUST **NOT** 以**墙钟耗时**实现（否则 CI 假红），MUST **NOT** 数「执行了多少行」（耦合实现细节）。
  > **📌 ① 的可判定形式（澄清轮 Q15 补 · research D-17）**：计数探针**只能**证明「引用数不随 key 数增长」，
  > **检不出**「引用了整张状态表但计数恒定」的情形（实测：持有整张 `dict` 的通道在 N=1 与 N=1000 时
  > 计数**同为 6** ⇒ 计数相等**不**蕴含「未持有状态表」）⇒ ① MUST 另以**引用类型白名单**判定 ——
  > 通道的直接引用集合中 MUST **不出现** `dict` / `SchemaSpec` / 其它 `Channel` 实例
  > （⇒ 结构上不可能遍历全体 key）· **计数相等**降为**辅助**判据（守住「不随 key 数增长」这一较弱命题）。
- **SC-023（初始状态 · 三档 · 澄清轮 Q9）**：三类通道的**初始状态**逐条成立，命中率 == **100%** ——
  ① 覆盖型 / 路由型通道构造后 `is_available()` 为假、`get()` 抛 `EmptyChannelError`；
  ② 归约型通道构造后 `is_available()` 为真、其值 == 推导出的**空值**；
  ③ 值类型**不可实例化**的归约型通道构造后 `is_available()` 为假；
  ④ 三类通道 `clear()` 之后 `is_available()` **一律**为假（**含归约型**），
     且归约型通道清空后的值 **NOT** 等于其初始空值（清空 ≠ 回到初始状态）。
- **SC-024（写入权限与并发 · 澄清轮 Q10）**：① 通道实例持有**锁 / 同步原语**的数量 == **0**
  （不承诺线程安全 ⇒ 不引入同步原语）；② 通道对外**不提供**任何绕过 `update()` 的写入入口
  （写入入口的条数 == 1 · 且只能经由 `update()`）；③ 通道 MUST **NOT** 出现在契约层 18 符号面 /
  门面 7 符号面（⇒ 用户拿不到通道对象，「直接写通道」在公开面上不可达）。
- **SC-025（值的引用语义 · 澄清轮 Q11）**：① 写入一个对象后，通道持有的值 MUST 与传入对象
  **是同一个对象**（身份判定 `is`）—— 复制次数 == **0**；② 归约型通道写入后，通道持有的值 MUST
  与**归约器的返回值**是同一对象（身份判定）；③ 写入一个**不可拷贝**的对象
  （如持有不可拷贝成员的自定义类）MUST **不抛错**（深拷贝失败模式出现次数 == **0**）；
  ④ 通道 MUST **NOT** 因写入值的类型与 `value_type` 不符而抛错（类型校验次数 == **0**）。
- **SC-026（构造期校验 · 澄清轮 Q12）**：① 归约器**不是可调用对象**时构造 MUST 抛
  **内置 `TypeError`**（抛错率 == 100%，且错误 MUST 在**构造点**抛出、MUST NOT 拖到写入时）；
  ② 「标注有归约器但归约器为空」时构造 MUST 抛**内置 `ValueError`**（抛错率 == 100%）；
  ③ 通道层执行**二元性校验**的次数 == **0**（归约器不是二元函数时，MUST **NOT** 在构造期报错 ——
     该判定属 B4F1）；④ 本 feature **新增**的 L2 错误类型数 == **2**
  （`EmptyChannelError` / `InvalidChannelUpdateError` —— 构造期校验**不新增**错误类型）。
- **SC-027（独立验收脚本 · 澄清轮 Q13）**：`harness/verification/B5F1/acceptance.py` MUST **存在**
  且可运行；其断言**全绿**（失败断言数 == 0）；`--record` 产出的片段 MUST 含**五段式**小节
  （环境 / 步骤 / 实际输出 / 结论 / 遗留问题）；脚本 MUST **零第三方依赖**
  （其 import 中非标准库且非 freegraph 自身的条目数 == 0）。

- **SC-028（参数化组合 · 立项书 S5 ③）**：FR-027 的参数化组合测试 MUST 存在且全绿 ——
  枚举的**组合数 ≥ 12**（断言 == 100% 覆盖 FR-027 列出的 3 × 3 归约器 / 通道维度）·
  **被 `skip` / `xfail` 掩盖的组合数 == 0** · 四条语义（末值覆盖 / 从初始值起归约 / 清空后无值 /
  一步内多值显式失败）在**所有组合**下**同时**成立（逐组合断言 == 100%）。

---

## Assumptions

- **权威顺序**：宪法 > 立项书 > 本 feature 提示词初稿 > 仓库现状。
  本 spec 的裁定 1–16 即按此顺序解决引文与上位文档的冲突；引文的原文本（如 FR-001 的
  「get / read」）**保留在裁定记录中**以便追溯，但**不构成规范**。
- **规模参考**：1,060 行（实现 520 / 测试 540）· 3 人日（引文表格值，作为 plan 的输入而非本 spec 的约束）。
- **spec 目录命名**：沿用仓库既有的「**feature ID 前缀**」约定（`specs/b5f1-channels`），
  与 `harness/features/B5F1_*.md` / `harness/verification/B5F1/` 的 feature ID 对齐 ——
  `.specify/init-options.json` 的 `feature_numbering: sequential` 通用算法在本仓库**未被使用**
  （既有 5 个 spec 目录均无数字前缀）⇒ **显式偏离记录**（口径：仓库一致性优先）。
- **分支**：本仓库**无** `.specify/extensions.yml` ⇒ 无 `before_specify` 钩子 ⇒ 本次**不创建 git 分支**；
  与 B1F1 / B2F1 / B2F2 / B3F1 / B4F1 一致（均在 `main` 上提交）。
- **Python 基线**：`>= 3.11`；typing 构件上限 = **3.11**
  （3.12+ 构件如 `TypeAliasType` / `override` / `ReadOnly` / `TypeIs` / PEP 695 `type` 语句禁用）。
- **内核依赖面**：**零第三方依赖**；`typing_extensions` **不在**内核依赖面；
  `langgraph` **仅本机参考读物 / 对照工具**（**不写进仓库**、**不进 CI** —— 沿用 B4F1 澄清 Q5 的口径）。
  核实环境 = **`langgraph 1.2.11`**（实测于 CPython 3.12.3，路径
  `…/site-packages/langgraph/channels/`）。
- **上游行号的引用纪律**：换版本后 MUST 重新核实，MUST NOT 凭记忆沿用（宪法原则 VIII · FR-021）。
- **代码落位**：L2 = `src/freegraph/runtime/`（层注册表**已登记**）⇒ 层注册表零改动；
  具体的模块划分（B4F1 已用 `schema.py` / `reducer.py` / `errors.py`）由 plan 定。
- **通道类的命名**：`Channel`（抽象）/ `LastValue` / `BinaryOperatorAggregate` / `EphemeralValue` ——
  **已在本 spec 冻结**（裁定 1 · FR-001）；具体构造签名与实现形态由 plan 定。
- **值的类型校验**：通道 MUST **NOT** 校验写入值的类型（值类型只用于**推导空值**）⇒
  类型不匹配的处置属运行期（`B7F1` 之后的调度层 / `B7F3` 的入参校验）。
- **既有冻结面零改动**：契约层 18 符号面（B1F1 / B2F1）、门面 7 符号面（B2F2）、
  层注册表（B3F1）—— 本 feature **一字不动**。
- **人工验证记录**：采用仓库既有的**五段式** + **来源覆盖表**（宪法原则 V / VIII）；
  未实跑的项 MUST 显式记入「遗留问题」（MUST NOT 伪造输出）。
- **覆盖率取证**：v1.0 依赖面为零 ⇒ 覆盖率工具**不进仓库依赖**；实测输出记入人工验证记录即可。
- **前置依赖**：**B4F1**（通道规格 `ChannelSpec` / `SchemaSpec` 的字段名已冻结）·
  **后续解锁**：**B5F2**（稀疏状态读取 · C4 回归测试落点）→ **B7F1**（调度循环）→ **B8F1**（条件边路由）。

---

## 依据

- 立项书 §5.1（分层 · **ARCH-1** 依赖方向铁律）· §5.2（**B5F1 行**：L2 执行内核层 / M1 /
  前置 B4F1 / 1,060 行 / 3 人日 / 小目标「归约器 `operator(current, new)` 语义一致；无归约器 key 被覆盖」）
  · §5.3（**C1** 状态 schema / **C2** 归约器机制 / **C3** 默认归约语义 / **C4** 稀疏状态 /
  **C7** 路由函数契约 / **C8** 条件边读状态）· §5.4（协议纪律）· **D15**（v1.0 依赖面为零 ⇒
  通道语义**降级为标准库 / 自研替代**）。
- 契约权威：`harness/reports/Q8-图运行时最小契约.md` §3.4 契约清单
  **C1**（每个 key 映射到一个 channel）· **C2**（`reducer(current, new)` · 恰好 2 个位置参数）·
  **C3**（无 reducer → 覆盖，左值丢弃）· **C4**（节点入参只含有值的 key）·
  **C7**（路由函数契约）· **C8**（条件边读 fresh 状态）；
  §3.2.1（归约器提取机制 · 默认归约器 = 覆盖 · `operator(current, new)` 调用语义）。
- 源码参照（**核实环境：`langgraph 1.2.11`**，实测于 CPython 3.12.3）：
  `langgraph/channels/base.py:19-121`（`BaseChannel` 抽象面：`update` / `get` / `is_available` /
  `checkpoint` / `from_checkpoint` / `copy` / `consume` / `finish`）·
  `langgraph/channels/last_value.py:20-78`（`LastValue`：初始 `MISSING` `:27-29` ·
  **一步内多值报错** `:56-67` · `get` 无值抛错 `:69-72` · `is_available` `:74-75`）·
  `langgraph/channels/binop.py:65-155`（`BinaryOperatorAggregate`：**空值推导**（抽象容器映射
  `:83-88` · `try: typ() except → MISSING` `:89-92`）· **首次写入直存 + 逐个归约** `:123-144` ·
  `get` / `is_available` `:146-152`）·
  `langgraph/channels/ephemeral_value.py:15-79`（`EphemeralValue`：**一步内多值报错（guard）**
  `:62-65` · **步末清空**（`update(空序列)`）`:55-60` · `get` / `is_available` `:70-76`）·
  `langgraph/graph/state.py:1850-1873`（`_get_channel`：先剥 `Required` / `NotRequired` →
  有归约器走 BinOp → 否则 `LastValue` 兜底 `:1871-1873`）·
  `langgraph/pregel/_algo.py:317-320`（把本步写入**批量**交给 `channel.update(vals)`）·
  `:326-334`（对本步未更新的通道调用 `update(空序列)` ⇒ `EphemeralValue` 被清空）·
  `langgraph/pregel/_io.py:38-53`（`read_channels`：捕获 `EmptyChannelError` 即跳过 ⇒
  **C4 稀疏入参的判定口径**）·
  `langgraph/checkpoint/base/__init__.py:745-749`（`EmptyChannelError` 定义）。
- 宪法 `.specify/memory/constitution.md`：**原则 I**（零环境变量 · 零出站）·
  **原则 II**（内核纯净 · 「状态 schema 使用标准 `Annotated` + 归约器表达」·
  「状态语义 MUST 与 LangGraph 行为等价」· C4 / C8 须有独立回归测试）·
  **原则 III**（验收契约优先 · `target.py` 是**只读**基准）·
  **原则 V**（人工验收是最终验收标准 · 五段式）· **原则 VI**（规格驱动开发）·
  **原则 VII**（职责边界 · C1–C27 契约清单为唯一权威）·
  **原则 VIII**（证据与术语纪律 · `本地路径:行号` 标注）·
  **原则 X**（兼容矩阵 + 署名头 + `THIRD_PARTY_NOTICES`）·
  「依赖白名单 / 黑名单」（**包层白名单 v1.7.0** · v1.0 零第三方依赖 · 核心层黑名单）·
  「运行时环境基线」（**最低版本 3.11 / typing 构件上限 3.11**）·「质量门禁」七项。
- 前置 feature 规格与契约：`specs/b4f1-schema-reducer-parse/spec.md`（`ChannelSpec` 六个字段名的
  逐字冻结 · FR-020 · 裁定 2 / 6 / 14）· `specs/b4f1-schema-reducer-parse/contracts/binary-criterion.md`
  （二元性判据的**唯一权威** —— 本 feature MUST NOT 另立判据）·
  `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md`（**`src/freegraph/runtime/` = L2** ·
  本 feature 零改动）· `specs/b3f1-scaffold-ci-gates/contracts/architecture-gates.md`（G1–G30）。
- 验收契约（**只读**）：`harness/demo/target.py:59-61`
  （`messages: Annotated[list[AnyMessage], operator.add]` · `llm_calls: int`）·
  `target.py:81`（`state.get('llm_calls', 0)`）·
  Q8 契约 C4 行的实测证据「`NODE_INPUT_KEYS: ['messages']`」
  ⇒ **BinOp 通道自始「有值」（空列表）、LastValue 通道自始「无值」** —— Q2 / 裁定 4 的实测依据。
- 本 feature 提示词初稿：`harness/features/B5F1_Channel抽象与三类通道.md`。

---

## 承接条款（2026-12-05 · B4F1 增量登记 · 只登记不改判据）

> 来源 = `specs/b4f1-schema-reducer-parse/spec.md` 增量节（Q4 / Q6 · FR-104）·
> `contracts/schema-parse-contract.md` §7。本条款**不改动** B5F1 的既有判据，
> 只登记跨 feature 承接（宪法 v1.8.0 · D16 接线通则）。

1. **非 TypedDict schema 的通道消费面**：B4F1 增量后，`parse_state_schema` 的接受面为
   「是类 + 有 `__annotations__`」（P3 通用判据）⇒ B5F1 的 `LastValue` /
   `BinaryOperatorAggregate` 将收到 **dataclass / pydantic（鸭子）/ 普通注解类** 的字段注解
   —— 消费侧**无需**任何特判（字段级 `Annotated[T, reducer]` 与 TypedDict 同机制）。
2. **`__root__` 通道不存在**（Q6 = A · 2026-12-05）：3.10+ 上「无 `__annotations__` 的类」
   ⇒ 0 条通道（与上游 SAME）；非类对象被 B4F1 显式拒绝（STRICTER · 登记）⇒
   B5F1 **MUST NOT** 实现 / 预留 `__root__` 通道的任何消费分支。
3. **边界 coerce 的执行**（FR-104）：pydantic / dataclass schema 的**节点入参 = 模型 /
   dataclass 实例**（上游 `_coerce_state` = `schema(**input)` 同款 ·
   `langgraph/graph/state.py:1737,1745,1535,1617`）—— **执行归 B5F2 / B7F1**（节点边界）；
   B5F1 只消费通道规格，**MUST NOT** 在通道层做 coerce。
4. **C4 适用面**：C4「节点入参 = 普通稀疏 `dict`」口径**仅适用于 TypedDict**；
   模型实例形态是上游同款的适用面扩展（差分锚定 `SAME` · B4F1 增量 SC-104）。
