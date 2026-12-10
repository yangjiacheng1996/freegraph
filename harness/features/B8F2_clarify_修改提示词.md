# B8F2 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B8F2 spec（`stream` 多模式流式 · **核心已交付**——七种 mode +
> 四键信封 + D-121…D-136 · tasks 75/75 `[X]` · `harness/verification/B8F2/` 验收记录在案 ·
> **spec Status = "Draft" 已过期** · FR-001…FR-037 · SC-001…SC-023 · 承接 H-1…H-9 /
> D-1…D-4 · 裁定见 spec 裁定表 · X-1…X-6 · T-1…T-5 · 文末已有「B2F1 增量承接」节
> （2026-12-04 · :989-1013 · 本增量余量的规范来源））做
> 「**`stream` v2 统一信封 + `subgraphs=` 事件穿透 + `stream_events` 方法集（6 → 7）·
> v1.0 runtime 完整性**」的**增量修订**（COMPAT 串行步 13 · B2F1 FR-204 余量落地）。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B8F2**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b8f2-stream-modes` 结尾。
> `.specify/feature.json` 已切到 B8F2；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B8F2（`stream` 多模式流式 · 核心已交付 · 前置 B7F3 / B2F1 / B12F1 等 ·
后继按 COMPAT 串行步 = 步 14 B16F1）** 的现有 spec 做一次**增量修订**：把
**`stream(version="v2")` 统一信封**、**`stream(subgraphs=True)` 事件穿透**、
**`stream_events` 进入 `CompiledGraph` 方法集（6 → 7）** 三件余量落地
（COMPAT 串行步 13 · B2F1 FR-204 的「新参数行为 → B8F2」· spec 文末
「B2F1 增量承接」节 :989-1013 是其规范来源），并按「B2F1 签名已冻结 +
核心已交付」重读旧条目。依据：

- **`COMPAT.md`**：:40（B8F2 行：「`version="v2"` 统一信封 `{type, ns, data}`；
  `stream(subgraphs=)`；`stream_events` / `astream_events`」· 锚点 `types.py`
  （`StreamPart`）· `streaming.md:88-100`）· :98（串行步 13：「v2 信封；`subgraphs=`；
  `stream_events`」· 前置 = 步 11 B7F3 ✅）· :31（B2F1 行：余量「新参数行为 →
  **B8F2** / B15F1（+B27F1）/ B16F1」）· :178（机读段 `CompiledGraph` 行：
  `version=` / `subgraphs=` 签名已冻结 · 「运行期传**非缺省值显式
  `NotImplementedError`** 指向 owner（B8F2 …）· research D-27」）· :143（覆盖表
  「B8F2 → B34F1」）· :62（B30F1 = async 全套 ⇒ `astream_events` owner）。
- **`specs/b8f2-stream-modes/spec.md` 「B2F1 增量承接」节（:989-1013）**——本轮
  余量的权威清单：① v2 信封 ⇒ 事件元素 = 统一信封 `{type, ns, data}`（纯数据字典 ·
  JSON 可序列化）· 落地时以真实行为**替换** `NotImplementedError` 守卫；②
  `subgraphs=True` 事件穿透行为归本 feature · 子图运行期（`checkpoint_ns`）关联
  **B27F1** · `ns` 信封键承载子图命名空间（FR-204 ④ 导出链可还原跨层调用树）；
  ③ `stream_events` 进入方法集走**契约修订**流程（签名届时逐字对齐上游
  `pregel/main.py:3615` · 缺省 `version="v2"`）· 若需 `StreamEvent` 等新公开符号
  ⇒ 本 feature 自担「破符号冻结面 + 发起者追认」（D-25）· `astream_events`
  （上游 `:3720` · clarify 轮重核）归 **B30F1**；④ 导出链验收判据（FR-204 ·
  数据可导出）：v2 事件 JSON 可序列化 / 事件与 `TraceSink` span 共享同一
  `run_id` / `thread_id` / fan-out 导出描述符 5 键可从事件流重建
  （GAP-4 ⇒ B34F1 · GAP-5 ⇒ B35F1）。
- **上游锚点（`langgraph 1.2.11` · `.venv` 实测 · 2026-12-10 · 行号以 clarify 轮
  实测为准）**：
  - `pregel/main.py:2616-2660`：`stream` 重载组 + 实现（`version` / `subgraphs`
    参数在位）；**v2 信封实测（values 档）= 四键**
    `{'type': 'values', 'ns': (), 'data': {...}, 'interrupts': ()}`——⚠️ COMPAT :40
    行写三键 `{type, ns, data}`，**实测多一键 `interrupts`** ⇒ 以实测为准，
    clarify 轮 MUST 实测**全部七档**（values / updates / messages / custom /
    checkpoints / tasks / debug）的信封键集并写入 spec（见 §4.3 / §6 Q5）；
  - `langgraph/types.py:343`：`StreamPart = TypeAliasType(...)`（按 `type` 键的
    disjoint union）+ 七个 TypedDict（`ValuesStreamPart` / `UpdatesStreamPart` /
    `MessagesStreamPart` / `CustomStreamPart` / `CheckpointStreamPart` /
    `TasksStreamPart` / `DebugStreamPart` · `types.py:57-63` `__all__` 可见）；
  - `stream(subgraphs=True)` 实测（无子图）：事件形态变为 **`(ns, chunk)` 二元组**
    （根图 `ns = ()` · 实测首元素 `((), {'x': 0})`）⇒ 「穿透机制」与「子图事件
    存在性」是两件事（子图运行期本体 = B27F1 未交付）；
  - `pregel/main.py:3615-3660`：`stream_events` 重载组（3615 / 3625 / 3638）+
    实现（缺省 `version="v2"` · v1/v2 ⇒ `StreamEvent` dict · v3 ⇒ `GraphRunStream`）；
    **实测怪癖（MUST 照抄或经决策点裁定）**：同步 `stream_events(version="v1")`
    与 `("v2")` **本身抛 `NotImplementedError`**（委托 `Runnable.stream_events`
    被拒 · 消息 "Use astream_events() for v1/v2, or stream_events(version='v3')
    on a supported subclass"）；**`version="v3"`** 在 Pregel 上可用但上游显式
    **beta**（`LangChainBetaWarning: The v3 streaming protocol on Pregel is
    experimental`）· 返回 `GraphRunStream`（类型化投影 `.messages` / `.output` ·
    实测 `output = {'x': 1}`）；
  - 官方文档：`harness/docs/oss/python/langgraph/streaming.md:88-100`（v2 统一
    信封 = `StreamPart` dict · 每 mode 一个 TypedDict · union 可类型收窄）·
    `harness/docs/oss/python/langgraph/event-streaming.md`（stream_events 是
    「recommended in-process streaming model」· 示例全部 `version="v3"`）；
  - `astream_events`（spec 引 `:3720` · clarify 轮重核）⇒ **B30F1**（async 全套 ·
    COMPAT :62）——本轮登记不实现。
- **freegraph 现状（实测 · 2026-12-10）**：
  - `src/freegraph/_stategraph.py:854-857`：`stream` 的 `version != "v1" or
    subgraphs` ⇒ 显式 `NotImplementedError`（消息点名 owner: B8F2 · B2F1 FR-204
    **签名已冻结** · research D-27）⇒ 本轮以真实行为**替换**该守卫；
  - `CompiledGraph` 现**六方法**（`stream_events` 不存在 · 进入方法集 = 6 → 7 ·
    真正的公开面新增——与 B8F3「参数不是符号」不同 ⇒ 符号计数会变 · 见 §7.6）；
  - B8F2 核心已交付：七种 mode · 四键信封（v1 事件）· `custom` 轮末批量（X-6）·
    D-121…D-136 差分 · tasks 75/75 `[X]`；
  - 事件产生在 L2（`runtime/_stream.py` `StreamSession` / `_stream_events` L3 主
    循环）；`TraceSink` / span 家族已交付（B18F1 / B19F1 / B20F1）——FR-204 ②
    「事件与 span 共享 `run_id` / `thread_id`」的接线对象已在；
  - `harness/verification/B8F2/`（acceptance.py + manual-verification.md）在案。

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
3. **B8F2 在其中的位置**：串行步 13 的三件余量正是「数据可导出、可被调用」在
   **stream 侧**的 runtime 收口——① v2 统一信封 = **数据可导出**的标准载体
   （JSON 可序列化 · 七档同构 · 第三方平台可直接消费）；② `stream_events` =
   **可被调用**的 SDK 钩子层入口（上游官方推荐的 in-process 流式模型 · IDE / RPA
   开发者基于它构建自己的工具）；③ FR-204 导出链验收 ①②③（JSON 可序列化 /
   与 `TraceSink` 同 `run_id`·`thread_id` / fan-out 5 键可重建）= 「数据可导出」
   的**可判定判据**。**参考** `harness/reports/图框架的行业定位.md`（§0 TL;DR /
   §2.1 可视化三层 / §2.2-2.3 上游与 freegraph 取证 / §3 图框架提供哪一层 /
   §4 RPA 增益——IDE 边界与「数据面优先」的论据）。
   ⚠️ 该报告的旧定位已被 **COMPAT.md 的 v1 圆满清单**（2026-11-26 · v2 取消）
   取代——以 COMPAT v1 清单 + 发起者本定义为准；报告仅取分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：:31（B2F1 行 · 余量分派）· :40（B8F2 行）· :98（串行步 13）·
   :143（覆盖表 B8F2 → B34F1）· :178（机读段 `CompiledGraph` 行 · 签名冻结 +
   「显式失败指向 owner」现行为契约）· :62（B30F1 = async）· v1 圆满清单 ·
   机读段（`CompiledGraph.<method>` 行名口径）。
2. `specs/b8f2-stream-modes/spec.md` **全文**——尤其：「B2F1 增量承接」节
   （:989-1013 · 本轮权威清单）· 承接条款 H-1…H-9（H-1 = `values` 档与 `invoke`
   逐字同款 · `_full_state` 单点）与下游承接 D-1…D-4 · 裁定表 · FR-001…FR-037 ·
   SC-001…SC-023 · D-121…D-136 · X-1…X-6 · T-1…T-5 · Edge Cases ·
   Upstream Parity §1…§5（含 P-16「v2 信封也不带 run_id / thread_id」对照）·
   **Status = "Draft" 已过期**（§4.1）。
3. `specs/b8f2-stream-modes/contracts/stream-contract.md` +
   `contracts/upstream-parity.md`（三态标注**双份维护**——修订时必须双侧同改）。
4. `specs/b2f1-contracts-protocols/spec.md` 的 `## 2026-12-04 B2F1 v1.0 契约完整性
   （增量）` 节（**FR-204 规范来源** · 下游承接登记表 · research D-22 / D-25 /
   D-27）——「签名冻结 + 行为归 B8F2」的转承原文。
5. `specs/b7f3-invoke-full-state/spec.md`：`stream(values)` 与 `invoke` 逐字同款
   （H-1 / D-1 · `_full_state` 单点）· `Runtime` 已存在（裁定 17-21）· §6 余量表
   （L 系列——确认无 stream 侧余量遗漏）。
6. `harness/verification/B8F2/`（acceptance.py + manual-verification.md）——确认
   **已交付部分的验收边界**；本轮增量是**新的追认议题**（见 §6 Q4）。
7. `harness/features/B8F3_clarify_修改提示词.md`：**模板先例**（本轮提示词的
   结构 / 纪律口径与其一致；「使用备注」的承接义务三条同样适用；B8F3 增量轮
   2026-12-10 刚走完「clarify → plan → tasks → TDD 实现 → 签署」全流程，可作
   流程参照）。
8. `harness/features/B8F2_stream多模式流式.md`：初稿提示词——只作**历史事实**，
   MUST NOT 作为本轮交付要求（与 spec 冲突处以 spec 为准）。
9. `harness/reports/图框架的行业定位.md`（§0 / §2.1 / §2.2 / §2.3 / §3 / §4 ·
   分析框架 · 注意旧定位已被 COMPAT v1 清单取代）。
10. 上游锚点重核（`.venv` · `langgraph 1.2.11`）：`pregel/main.py:2616-2660`
    （stream）· `:3615-3660`（stream_events）· `:3720`（astream_events · spec 引 ·
    重核）· `types.py:343`（StreamPart）· 文档 `streaming.md:88-100` /
    `event-streaming.md`。**clarify 轮 MUST 重核行号与语义 + 补实测**（宪法原则
    XI）：① v2 信封**七档**键集（values 档已实测 = 四键含 `interrupts`）；
    ② `subgraphs=True` 的 `(ns, chunk)` 形态；③ `stream_events` v1 / v2 / v3
    三信号（v1/v2 = `NotImplementedError` · v3 = `GraphRunStream` + beta 警告）。
11. 现行代码：`src/freegraph/_stategraph.py:836-865`（stream + 守卫）·
    `src/freegraph/runtime/_stream.py`（StreamSession · 事件产生）·
    `src/freegraph/contracts/protocols.py`（`CompiledGraph` 六方法注解）·
    `src/freegraph/observability/`（TraceSink 家族 · FR-204 ② 接线对象）。

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

1. **spec Status 行 = "Draft" 已过期**：核心已交付（tasks 75/75 `[X]` ·
   `harness/verification/B8F2/` 记录在案）⇒ 本轮 MUST 把 Status 更新为
   「已交付 + 增量修订中」（或仓库现行等价口径）。
2. **spec 余量节（:995-1007）与上游实测存在语义张力**：余量节写「`stream_events`
   签名届时逐字对齐上游 `pregel/main.py:3615` · 缺省 `version="v2"`」——但
   **上游实测**：同步 `stream_events` 的 v1 / v2 **本身抛 `NotImplementedError`**
   （上游怪癖 · 委托 `Runnable.stream_events` 被拒），只有 **v3**（上游显式 beta ·
   `GraphRunStream` 类型化投影）真正可用。⇒ 「逐字对齐」在本轮必须重读为
   「**照抄上游怪癖面**（原则 XI 纪律①②：含缺陷与怪癖）」还是「提供实际可用的
   等价面」——**这是上游行为已实测、但 freegraph 落地范围没有答案的点** ⇒ 决策点
   **Q2**。
3. **v2 信封键集口径漂移**：COMPAT :40 行写三键 `{type, ns, data}`；**实测 values
   档为四键**（多 `interrupts` · 空元组）⇒ 以实测为准（上游唯一权威）；clarify 轮
   MUST 实测七档并把逐档键集写入 spec · COMPAT :40 行同批订正（注记式 · 原则 VIII）。
   另注意 `interrupts` 为元组 ⇒ 「JSON 可序列化」判据须写明 tuple → list 的
   序列化口径（FR-204 ①）。
4. **「符号冻结面 23」措辞已过期**：spec 余量节（:1004 · D-25）写「破 **23** 符号
   冻结面」——现行口径 = 门面 **10** / 契约层 **29** / runtime **32** / compiled
   持有面 **12 键** / COMPAT 机读段 **35 行**（2026-12-10 实测）。且
   `stream_events` 进入方法集 + `StreamPart` 家族 / `GraphRunStream`（若 Q2 = A）
   是**真正的公开符号新增**（与 B8F3「参数不是符号」不同）⇒ 符号计数**会变**，
   clarify 轮 MUST 重数、列进破面清单并升级问发起者（决策点 **Q4** 关联）。
5. **B2F1 FR-204「非缺省值显式 `NotImplementedError`」是现行有效契约**
   （COMPAT :178 机读段行 + B2F2 facade 契约可能同文）⇒ 落地真实行为 =
   「**兑现**已冻结签名的行为位」（签名不破——参数早已在），但**契约文字行**
   （COMPAT :178 / facade-api / B2F1 spec 相关行）MUST 同批销账注记；是否
   另构成追认包 ⇒ 决策点 **Q4**。
6. **`subgraphs=True` 的行为面边界**：子图**运行期本体**（`checkpoint_ns` · C26）
   归 **B27F1**（未交付）⇒ 本轮的正当形态 = 「**穿透机制就绪**：事件形态
   `(ns, chunk)` + `ns` 信封键按实测同款 · 根图 `ns = ()` · v1 无子图事件」+
   B27F1 承接注记（「子图落地时穿透自动生效」）⇒ 范围表述进决策点 **Q3**。
7. **async 家族不越界**：`astream` / `astream_events`（上游 `:3720` · 重核）=
   **B30F1**（COMPAT :62 · async 全套）⇒ 本轮 Out of Scope 注记「登记不实现」。
8. **差分场景编号续接**：本 spec 已用 D-121…D-136；**D-137…D-144 = B8F3 核心 ·
   D-145…D-152 = B7F3 增量 · D-153…D-157 = B8F3 增量**（均已占用）⇒ B8F2 增量
   MUST 从 **D-158…** 续接（MUST NOT 复用已作废 / 已占用编号 · C25 教训）。
9. **本 spec 编号域续接**（现行最大值 · 2026-12-10 实测）：FR → **FR-038…** ·
   SC → **SC-024…** · X → **X-7…**（本 spec 域现最大 X-6 · 注意 X 编号域
   per-spec · B7F3 的 X-7 是其自有域）· T → **T-6…**（现最大 T-5）· 裁定 →
   以 spec 裁定表实测最大值续接（spec 内存在跨域引用如「裁定 19 / 25」，
   MUST 以本 spec 裁定表为准）。
10. **上游版本注记**：`langgraph 1.2.11` 不变；`langchain-core` 已漂移
    **1.7.6 → 1.9.1**（B8F3 轮注记同款）——B8F2 增量若涉 `Runnable.stream_events`
    委托链（Q2 相关）MUST 重核 langchain-core 侧行为并在 spec 注记漂移事实。

### 5. B8F2 本次要覆盖的改动面（增量修订范围）

1. **v2 统一信封**（`stream(version="v2")` · FR-204 ①）：
   - 七档（values / updates / messages / custom / checkpoints / tasks / debug）
     的事件元素 = 统一信封（**逐档键集以 clarify 轮实测为准**——values 档实测
     四键 `{type, ns, data, interrupts}`）· 纯数据字典 · **JSON 可序列化**
     （tuple → list 口径写明）；
   - `version="v1"` 缺省路径**逐字不变**（零回归判据：不传 `version` / 不传
     `subgraphs` / 不调 `stream_events` 的全部可观察行为不变）；
   - 信封与 v1 四键信封的关系 = **按 `version` 切换形态**（不混用 · 上游同款）；
   - `values` 档仍复用 `_full_state` 单点（H-1 / D-1 · MUST NOT 另写补齐逻辑）。
2. **`subgraphs=True` 事件穿透**（FR-204 ④ · 范围表述见 Q3）：
   - 事件形态 = `(ns, chunk)` 二元组（实测同款 · 根图 `ns = ()`）；
   - `ns` 信封键承载子图命名空间 ⇒ 导出链可还原跨层调用树（FR-204 ④）；
   - 子图**运行期本体** = B27F1（`checkpoint_ns`）——承接注记「穿透机制就绪 ·
     子图落地自动生效」· MUST NOT 在本轮实现子图执行；
   - 缺省 `False` 路径逐字不变。
3. **`stream_events` 进入方法集（6 → 7）**（契约修订流程 · D-25）：
   - 签名逐字对齐上游 `main.py:3615`（含缺省 `version="v2"`）；
   - **版本面行为按 Q2 裁定落地**（上游实测：v1 / v2 = `NotImplementedError`
     怪癖 · v3 = `GraphRunStream` beta）；
   - 新公开符号（`StreamPart` 家族 / `GraphRunStream` 等 · 视 Q2）= 破面清单 +
     追认包（Q4）· L1 协议（`protocols.py` `CompiledGraph`）同批扩展；
   - `astream_events` → **B30F1** 登记不实现（Out of Scope 注记）。
4. **导出链验收判据硬化**（FR-204 · 「数据可导出」的可判定形式）：
   ① v2 事件 JSON 可序列化；② 事件与 `TraceSink` span 共享同一
   `run_id` / `thread_id`；③ fan-out 导出描述符 5 键
   （`producer_task_id` / `target` / `send_index` / `timeout` / `arg` + 可选
   `producer_node`）可从事件流重建（GAP-4 ⇒ B34F1 · GAP-5 ⇒ B35F1 的承接注记）。
5. **旧条目重读与翻转**（拆分而不删）：spec 余量节「现状：显式
   `NotImplementedError`」等文字 + COMPAT :178 / B2F1 / B2F2 契约「显式失败」
   文字行加修订注记并指向新 FR；Status 更新；Upstream Parity 表按「v2 信封 /
   subgraphs / stream_events」重读并更新三态判词（双侧同改：spec §1/§3/§4 表 +
   `contracts/upstream-parity.md`）；P-16（v2 信封不带 run_id / thread_id）按
   实测重读。
6. **编号续接**（§4.9）：FR-038… · SC-024… · 裁定续接 · **D-158…** · X-7… ·
   T-6…；差分场景保持「判词分布」小结同步。
7. **冻结面扫描与承接义务三条**（宪法现行）：① 破冻结面 / 兑现面的**既有断言
   同批扫描**（至少：`stream` 守卫的 `NotImplementedError` 断言测试 ·
   `tests/facade/test_api_snapshot.py` 快照（`CompiledGraph` 不在门面快照——
   B8F3 轮已核实——但 `stream_events` 新方法是否进快照面 MUST 重核）·
   `harness/verification/B8F2/acceptance.py` 守卫 · COMPAT :178 机读行）；
   ② MUST **同批同步** `harness/verification/B8F2/acceptance.py`；③ 引用公开面
   按**现行口径**重读——门面 **10** / 契约层 **29** / runtime **32** / compiled
   持有面 **12 键** / COMPAT 机读段 **35 行**（clarify 轮重核；本轮因
   `stream_events` 入方法集，**符号计数预期变化**——与 B8F3「零变化」不同，
   MUST 重数并列入 Q4 破面清单）。
8. **登记不实现**（MUST NOT 越界）：async 家族（`astream` / `astream_events` ·
   B30F1）· 子图运行期本体（C26 / `checkpoint_ns` · B27F1）· SDK / RPA 钩子层
   产品化（B34F1）· OTLP / LangFuse 后端对接（B35F1 / B21F1 已交付面）·
   `get_state(subgraphs=)` / `update_state(task_id=)`（owner = B15F1+B27F1 /
   B16F1 · B2F1 行分派）——Out of Scope 节按现状保留 + 追加本轮新 Out of Scope。

### 6. 必须先问我的决策点（最多 5 个）

> 纪律：宪法原则 XI「上游有答案 ⇒ 照抄 ⇒ 不问用户」。**只问上游没有答案的**；
> 每个问题给推荐项 + 理由，我拍板后写进「Clarifications」新会话节。

#### Q1. 范围：三件余量是否全部同批落地？

- **A（推荐）**：v2 信封 + `subgraphs=` 穿透 + `stream_events` 方法集**三件同批**——
  COMPAT 串行步 13 就是这三件（:98）；发起者总纲①「v1 对齐上游全部 runtime
  能力、不留余量账」；三件共享同一实现面（事件信封 / L3 主循环 / 方法集），
  分批会三次触碰同一冻结面。
- B：拆批（如先 v2 信封 + subgraphs、`stream_events` 另轮）——再造余量账，
  违背总纲①。

#### Q2. `stream_events` 的版本面：上游同步 v1/v2 本身抛错、只有 v3（beta）可用——落地范围怎么定？

上游实测（2026-12-10）：同步 `stream_events(version="v1"/"v2")` ⇒
`NotImplementedError`（"Use astream_events() for v1/v2, or
stream_events(version='v3') on a supported subclass"）；`version="v3"` ⇒
`GraphRunStream`（类型化投影 `.messages` / `.output` · 上游显式 beta ·
`LangChainBetaWarning`）。spec 余量节写「缺省 `version="v2"` + 签名逐字对齐」
——与实测并读 = 「照抄怪癖」与「可用面」冲突。

- **A（推荐）**：**怪癖面照抄 + v3 投影本轮落地**——缺省 `version="v2"` 与
  v1/v2 的同款 `NotImplementedError` **逐字照抄**（原则 XI 纪律①②：含缺陷与
  怪癖 · 失败信号同款）；**v3 = `GraphRunStream` 等价投影本轮实现**
  （上游官方推荐的 in-process 流式模型 · 总纲②「可被调用」SDK 钩子的核心载体；
  新公开符号面 = 破面 + 追认 Q4；beta 警告以 freegraph 自有等价物承载——
  MUST NOT import langchain-core）。差分探针：v1/v2 失败信号同款 + v3 投影
  行为对拍。
- B：怪癖面照抄 + **v3 登记余量**（owner = B34F1 SDK 钩子轮）——不破新符号面，
  但「可被调用」的钩子层在 v1 留空，违背总纲①精神（v3 是上游推荐模型）。
- C：freegraph 自有事件投影（不照抄怪癖 · 直接给可用面）——偏离「上游唯一
  权威」，仅作兜底选项。
- （无论选哪个：`astream_events` 归 B30F1 不变。）

#### Q3. `subgraphs=True` 的范围表述：子图运行期本体（B27F1）未交付时怎么立判据？

- **A（推荐）**：**机制就绪**——事件形态 `(ns, chunk)` + `ns` 信封键按上游实测
  同款实现；v1 无子图 ⇒ 根图 `ns = ()`、无子图事件（判据 = 形态 + 根命名空间 +
  缺省 `False` 零变化）；B27F1 承接注记「子图落地时穿透自动生效 · `ns` 承载
  命名空间」（FR-204 ④ 导出链判据按此重读）。
- B：`subgraphs=True` 继续 `NotImplementedError` 直到 B27F1——签名已冻结却
  行为留空，与「兑现冻结契约」的方向相反，且 FR-204 ④ 的 `ns` 判据无从落地。

#### Q4. 本轮增量是否构成新的追认包？破面清单怎么立？

`stream_events` 入方法集（6 → 7）+ 新公开符号（`StreamPart` 家族 /
`GraphRunStream` · 视 Q2）= **真正的公开面新增**（符号计数会变——与 B8F3
「参数不是符号」不同）；`NotImplementedError` → 真实行为 = FR-204 的「兑现」
（签名不破）但 COMPAT :178 / facade 契约 / B2F1 spec 的「显式失败」文字行
需同批销账注记。

- **A（推荐）**：**构成新追认包**——按「增量轮 = 独立闭环 = 独立额度」先例
  （B7F3 2026-12-09 / B8F3 2026-12-10 · 已登记待宪法修订收编）⇒ 破面清单续接
  **T-6…**（本 spec 域现最大 T-5）+ 发起者本人签署一次；clarify 轮只列清单，
  签署留在验收轮。
- B：论证「纯兑现 + 登记」不需追认——与两轮增量先例不一致，MUST NOT 未经
  发起者同意走此路径。

#### Q5. 「事件流数据可导出到第三方平台（如 LangFuse）」在 v1 的落点边界？

总纲②要求事件流可加载到 LangFuse 等第三方平台；上游没有「LangFuse 适配」的
答案（freegraph 自有面）；现有交付面：OTLP 导出（B21F1）/ OTLP 验证与后端对接
（B35F1）/ SDK 钩子（B34F1）· 本轮交付 v2 信封（JSON 可序列化）+ FR-204 ②
（与 `TraceSink` 同 `run_id`）。

- **A（推荐）**：本轮只**固化可导出的数据面**（v2 信封 JSON 可序列化 + 同
  `run_id`·`thread_id` + fan-out 5 键可重建）；**LangFuse 适配器等第三方对接
  不归 B8F2**（owner = B35F1 OTLP 验证 / B34F1 SDK 钩子层）——B8F2 提供的是
  「可导出」的**标准载体**，平台适配是消费端。
- B：本轮附带最小 LangFuse exporter——越界（拖入第三方协议面 · 与 B35F1 职责
  重叠），仅作兜底选项。

### 7. 修改 spec 的硬性要求

1. **拆分而不删**（原则 VIII）：所有被翻转 / 兑现的旧文字（spec 余量节「现状：
   显式 `NotImplementedError`」· COMPAT :178 机读行 · B2F1 / B2F2 契约相关行 ·
   Status 行）**原文保留** + 追加「增量修订（日期）：由 FR-204 兑现 / Q# 裁定
   ⇒ 见 FR-038…」式注记；历史事实 MUST NOT 重写。
2. **三态标注一致**：spec 的 Upstream Parity 表与 `contracts/upstream-parity.md`
   是**双份维护**——任何判词（SAME / STRICTER / DIFF）变更 MUST 双侧同改、
   逐字一致；上游锚点 MUST 带 `路径:行号` 且 clarify 轮重核（版本 1.2.11 ·
   含 `langchain-core 1.9.1` 漂移注记）。
3. **判据只可更严不可放宽**：v1 缺省事件形态 / D-121…D-136 判词 / FR-012 /
   FR-015（`values` 归一 `_full_state` 单点）/ FR-010 家族隔离 / X-6（custom
   轮末批量）等既有判据**逐字不变**；新增判据（v2 信封 / `ns` / `stream_events`）
   不得弱化任何既有断言。
4. **编号纪律**：FR / 裁定 / SC / D / X / T 一律**续接**本 spec 现行最大值
   （§4.9 · D 从 **D-158…** 起——全局 D-137…D-157 已被 B8F3 / B7F3 占用）；
   MUST NOT 复用已作废编号（C25 教训）；差分场景保持「判词分布」小结同步。
5. **上游优先**：每个新 FR 的语义点先对上游取证（v2 七档信封实测 / `subgraphs`
   `(ns, chunk)` 形态 / `stream_events` v1/v2/v3 三信号 · **实测优先于文档与
   旧注记**）；上游没有答案的才进 §6 决策点。
6. **冻结面盘点（现行口径 · clarify 轮重核）**：门面 **10** / 契约层 **29** /
   runtime **32** / compiled 持有面 **12 键** / COMPAT 机读段 **35 行** /
   L1 协议十三法——⚠️ 本轮 `stream_events` 入方法集 + 新公开符号（视 Q2）=
   **符号计数预期变化**（与 B8F3「零变化」不同）⇒ MUST 重数、逐项列入破面
   清单（Q4）；`CompiledGraph` 持有面 12 键若因新方法 / 新属性变化 MUST 同批
   注记。
7. **承接义务三条同批登记**：① 冻结断言扫描清单（沙箱实测 · `stream` 守卫
   `NotImplementedError` 断言 · facade 快照面重核 · `harness/verification/B8F2/
   acceptance.py` · COMPAT :178 机读行 · B2F1 / B2F2 契约「显式失败」行）
   ② `harness/verification/B8F2/acceptance.py` 同批同步义务 ③ 现行口径重读
   结果（含符号计数变化）。
8. **登记不实现**：async 家族（B30F1）· 子图运行期（B27F1）· SDK / RPA 产品化
   （B34F1）· OTLP / LangFuse 对接（B35F1）· `get_state(subgraphs=)` /
   `update_state(task_id=)`（B15F1+B27F1 / B16F1）——Out of Scope 节按现状保留 +
   追加本轮新 Out of Scope。

### 8. 完成标准

- B8F2 spec 不再包含与本轮冲突的「现行」`NotImplementedError` / 「不实现」
  表述（余量节 / Status / COMPAT :178 相关句全部有修订注记且指向新 FR）；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **上游完整性**：v2 信封**七档**键集 / `subgraphs` `(ns, chunk)` 形态 /
  `stream_events` v1/v2/v3 三信号 / `StreamPart` 家族逐条有上游锚点
  （`langgraph 1.2.11` + `路径:行号` · clarify 轮重核 + 实测）；
  **没有「留给 v2」的 runtime 项**（总纲①）；
- **P-16 等旧判词按实测重读**且 spec 与 `contracts/upstream-parity.md`
  双侧逐字一致；新增差分场景 **D-158…** 判词分布小结同步；
- **既有行为零回归**的判据写明：`version="v1"` 缺省（不传 `subgraphs` /
  不调 `stream_events`）的全部可观察行为逐字不变（v1 四键信封 / D-121…D-136 /
  `values` 归一单点）；
- **破冻结面 / 兑现面清单 + 追认包**列出（T-6… 续接 · Q4 裁定形态 · 含符号
  计数变化明细）；
- **编号续接表**（FR-038… / SC-024… / D-158… / X-7… / T-6…）与判词分布小结列出；
- 列出下一棒要更新的文件与 feature（plan / tasks / COMPAT :40 / :98 / :178 /
  verification B8F2 README + acceptance.py / B2F1 + B2F2 契约销账注记 /
  B27F1 + B30F1 + B34F1 + B35F1 承接注记）；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先
  更新 plan / tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec（含 `contracts/upstream-parity.md` 双侧
  同改）而不能改 plan / tasks / COMPAT，这是预期行为：本轮只把「要什么」定清楚；
  **plan / tasks / COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B8F2，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B8F2 是 COMPAT §4.1 的**第 13 步**（前置 = 第 11 步 **B7F3 ✅**
  2026-12-09 增量已交付 + 第 12 步 **B8F3 ✅** 2026-12-10 增量已交付（G-2 已签署 ·
  CI #87 7/7 全绿））；后继按串行表 = 步 14 **B16F1**（时间旅行 · L-2 `run_id`
  owner · `update_state(task_id=)` 行为）。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · 数据面 · IDE
  边界；**注意旧定位已被 COMPAT v1 清单取代**）· `harness/docs/oss/python/
  langgraph/streaming.md:88-100`（v2 信封）与 `event-streaming.md`（stream_events）
  官方文档 · `COMPAT.md` 的 B8F2 / B2F1 行 · 机读段 · 覆盖表 :143。
- **承接义务（现行）**：① 破冻结面 / 兑现面的 feature MUST 同批扫描既有冻结断言；
  ② MUST 同批同步 `harness/verification/B8F2/acceptance.py`；③ 引用公开面按
  现行口径重读——门面 **10** / 契约层 **29** / runtime **32** / 持有面 **12 键** /
  机读段 **35** 行（本轮符号计数**预期变化**——`stream_events` 入方法集）。
- **B8F2 增量的既有承接**：spec「B2F1 增量承接」节（:989-1013）是规范来源——
  v2 信封 / `subgraphs=` / `stream_events` 三件 + FR-204 导出链验收 ①②③；
  B2F1 FR-204 的「显式失败指向 owner」文字行落地后 MUST 同批销账注记。
- **流程参照**：B8F3 增量轮（2026-12-10）刚走完「clarify → analyze → plan →
  tasks → TDD 实现（红绿闭环）→ 签署 → CI 全绿」全流程——本轮照此推进。
- **敏感数据红线**：本轮任何提交 MUST NOT 含密钥 / token；`.env` / `.venv` 已被
  `.gitignore` 覆盖。