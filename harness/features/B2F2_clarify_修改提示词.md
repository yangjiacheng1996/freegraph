# B2F2 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B2F2 spec 做「**v1.0 runtime 完整性 · `MessagesState` / `add_messages`
> 导出**」的增量修订。本文件不是新 feature 的 `/speckit.specify` 初稿，而是给
> `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B2F2**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b2f2-public-api-facade` 结尾。
> `.specify/feature.json` 已切到 B2F2；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B2F2（公开 API 门面 `freegraph/graph.py` · 已交付 · 现行导出面 8 符号）** 的现有
spec 做一次**增量修订**：让门面对齐上游 LangGraph 的 `MessagesState` / `add_messages`
导出能力（`COMPAT.md` 的 **B2F2 行**（:32）· v1 圆满清单 · **串行第 6 步**（:91 ·
前置 = 第 2 步 B1F1 ✅ 已交付 + 第 5 步 B4F1 ✅ 已交付（含 2026-12-05 增量））），即：

1. **导出 `MessagesState`**（上游同款：`messages: Annotated[list[<消息载体>], add_messages]`）；
2. **导出 `add_messages`**（上游同款归约器 · 语义深度按 Q2）；
3. **消息类型载体**的零依赖承载方式（上游硬 import `langchain_core.messages` ⇒
   freegraph 只能以**最小内置载体 / 鸭子判定**承载同一行为面 · 按 Q1）；
4. **冻结面扩容的追认路线**（新增符号 ⇒ 破 G7 / G15 冻结面 · COMPAT 明写「需追认」·
   按 Q3）与配套工件联动（G7 清单 / API 快照 / 兼容矩阵新增行 / README）。

并按 **v1.0 圆满定义**审计它的完整性与「数据可导出 / 可被调用」的支撑面
（门面 = **「可被调用」的入口**：用户与后续 SDK（B34F1）都从门面进入）。
本次**只在 spec 层面工作**：

- 修改 `specs/b2f2-public-api-facade/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B2F2 行状态 · 串行步 6 · 功能域 A 行「无 `MessagesState`」
  销账 · 18 项覆盖表 #2 · 证据节「`MessagesState` / `add_messages` 不在本版」注记）/
  `harness/proposals/立项书.md`（如有涉及）/ 下游 spec（B34F1 SDK 若立项 ·
  B6F1 / B29F1 无涉则注记「无」）/ 测试（快照更新 + 差分 + 契约）/
  `plan.md` / `tasks.md` 的后续回溯修订义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（本次审计的镜头）

发起者的定义（逐条作为审计判据）：

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；日后发现更优秀的 runtime
   设计，应积极更新本项目。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**；② **运行时事件流
   数据可导出**，能加载到第三方平台（如 **LangFuse**）；③ 图框架**不亲自实现交互式
   调试 IDE**，但**必须留下可调用的钩子 / 接口 / SDK**，让后续开发者基于图框架开发
   出自己的 IDE / RPA 工具。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B2F2 的边界（关键）**：门面是 freegraph 的**唯一公开 API 入口**（跨层单元 ·
> 横跨 L1–L3 · ARCH-1 例外的唯一持有者 · 立项书 §5.1）。本增量是**导出面扩容 +
> 行为载体落地**：`MessagesState` 是**类型面**（用户建图的起点 schema），
> `add_messages` 是**行为面**（消息列表的归约器 —— 上游消息累积语义的 runtime 核心，
> 属「runtime 能力」⇒ **不允许留给 v2**）。它必须守住既有红线：
> ① **零第三方运行时依赖**（宪法原则 I / II · v1.7.0「v1.0 发行元数据零依赖包名」·
> v1.17.0「`[otlp]` 唯一具名例外」）⇒ 上游 `graph/message.py:14` **硬 import**
> `langchain_core.messages`（`AnyMessage` 等）⇒ freegraph **MUST NOT 照抄该 import**，
> 只能以**最小内置载体 / 鸭子判定**承载同一行为面（原则 XI「只抄行为面，不抄依赖」·
> 与 B4F1 增量 Q2 的 pydantic 鸭子判定**同构先例**）；
> ② **上游优先**（原则 XI）——成功路径的可观察状态 MUST 照抄上游（**含怪癖** ·
> 上游 `add_messages` 会给无 `id` 的消息**就地赋 `uuid4`**（突变用户对象）·
> `right` 支持**单个 Message**（非 list）· 支持 `RemoveMessage` / `REMOVE_ALL_MESSAGES`
> —— 是否照抄含怪癖按 Q2）；
> ③ **验收契约只读**（原则 III）——`harness/demo/target.py` **MUST NOT 改动**
> （它自建 `MessagesState`（`operator.add` 最小归约器）· 与本增量导出的上游同款
> `add_messages` 语义**不同** ⇒ 关系登记按 Q4，不改基准）。
> 任何 runtime 缺口必须登记到 **v1 owner**，**不得写成「v2」**。
>
> **参考** `harness/reports/图框架的行业定位.md`（§2.1 可视化三层 / §2.3 freegraph v1
> 取证 / §6 定位结论 —— 门面与 SDK 是「可被调用」的承载面）。⚠️ 该报告的旧定位已被
> **COMPAT.md 的 v1 圆满清单**（2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 +
> 发起者本定义为准；报告仅取分析框架。

### 3. 先读这些文件（按顺序）

1. `harness/proposals/立项书.md`（§5.2 的 **B2F2 行**（:473 · 跨层单元 · 560 行 ·
   小目标「`from freegraph.graph import StateGraph, START, END` 可用；签名快照入库」）·
   §5.1 **ARCH-1 例外**（门面横跨 L1–L3 · 允许 import L1–L3 · **不得** import L4 / L5）·
   **D1**（v1 同包子模块 + 顶层包惰性）· §5.3 契约 C1–C27（**C1 状态 schema** 与
   本增量的关系：`MessagesState` 是 C1 的**预置 schema 样例**，不改变 C1 判据））
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净（鸭子类型）/
   III 验收契约优先（`target.py` 只读）/ VII 契约冻结 / VIII 证据与术语纪律 /
   X 兼容矩阵 + 署名头 / XI 上游优先（照抄三条纪律：逐字 · 含怪癖 · 不抄依赖）/
   XII 最优设计**；尤其 **v1.7.0**（v1.0 发行元数据零依赖包名）与 **v1.17.0**
   （`[otlp]` 唯一具名例外）—— Q1 的裁定不得与之冲突，除非走 Governance 修宪）
3. `COMPAT.md`：**B2F2 行**（:32 · 「导出 `MessagesState` / `add_messages`（新增符号 ⇒
   破 G7/G15 冻结面，需追认；`add_messages` 需消息类型 ⇒ 最小内置或 freechain）」·
   上游依据 `graph/message.py:61,372`）、§4.1 **串行步 6**（:91 · 前置 2,5）、
   **功能域 A 行**（:241 · 「无 `MessagesState`」缺口）、**18 项覆盖表 #2**
   （`StateGraph(MessagesState)` 构造形态）、**证据节**的「`MessagesState` /
   `add_messages` 不在本版（2026-11-26 复核）」注记（本增量**取代**该注记）、
   `## v1 圆满清单` 的设计决定（v2 取消 / runtime 第一目标 / 可视化三点）
4. `harness/reports/图框架的行业定位.md`（§2.1 三层 · §2.3 freegraph v1 取证 · §6
   结论；**旧定位已被 COMPAT 取代**，仅取分析框架）
5. `specs/b2f2-public-api-facade/spec.md`（**旧基线 2026-11-07**；重点
   **裁定 1（导出面恰为 7 个符号）** · 裁定 2（`Send` / `interrupt` 类型面就位 ·
   契约层 18 符号面不变）· 裁定 7（`invoke` 属编译产物 · 只记录）·
   **「2026-12-04 现行口径」注记（门面 8 / 契约层 23 · 历史「7 / 18」按此重读）** ·
   **P3 回溯注记（冻结面以 `contracts/public-api-snapshot.txt` 为准）** ·
   **C25 作废注记** · SC 系列与快照测试判据）
6. 当前代码 / 契约（只读）：
   - `src/freegraph/graph.py`（门面 `__all__` **现行 8 符号**：`StateGraph` / `START` /
     `END` / `Send` / `interrupt` / `Command` / `RunConfig` / `get_stream_writer`）
   - `specs/b2f2-public-api-facade/contracts/public-api.md`（G7 的**清单驱动**期望值
     来源 · P3 起不再硬编码个数）· `contracts/public-api-snapshot.txt`（**冻结面权威**）
   - 门禁 **G7 / G15 / G19**（清单驱动 / 门面符号面 / 快照）与 `tests/` 的快照测试
   - `src/freegraph/runtime/schema.py`（B4F1 增量后的 `parse_state_schema`：
     「是类 + 有 `__annotations__`」通用判据 ⇒ `MessagesState` 天然落在接受面内 ·
     **已实证**）
7. 上游源码：`langgraph 1.2.11`（**2026-12-05 实测锚点** · 核实环境同
   `specs/b2f1-contracts-protocols/research.md` 头部；行号 MUST 在 clarify 轮**重新
   核实**，不得用其他补丁版的行号冒充）：
   - `langgraph/graph/message.py:61`（`def add_messages(left, right, *, format=...)` ——
     合并语义：默认 **append-only** · **同 `id` 则替换** · 无 `id` 的消息**就地赋
     `uuid4`**（突变用户对象 · 怪癖）· `right` 支持**单个 Message**（非 list）·
     `RemoveMessage` / `REMOVE_ALL_MESSAGES` 删除语义 · `format="langchain-openai"`
     参数**惰性**依赖 `langchain-core`（`_format_messages` 内 lazy import））
   - `langgraph/graph/message.py:372-373`（`class MessagesState(TypedDict):
     messages: Annotated[list[AnyMessage], add_messages]`）
   - ⚠️ `langgraph/graph/message.py:14`（上游**硬 import** `langchain_core.messages`
     的 `AnyMessage` 等）—— freegraph **零依赖红线 ⇒ MUST NOT 照抄该 import**，
     只能以**最小内置载体 / 鸭子判定**承载同一行为面（原则 XI「只抄行为面，不抄依赖」）
   - 内部行为的具体行号（id 赋值 / `RemoveMessage` 分支 / `format` 惰性导入）MUST 在
     clarify 轮**逐条重新核实**后登记（宪法原则 VIII）
8. 相邻 spec / 工件（只读其承接条款与实现归属）：
   - `specs/b4f1-schema-reducer-parse/spec.md` 增量节的 **B2F2 承接注记**
     （2026-12-05 · `MessagesState` 形态天然落在接受面内 · 零新增公开 API 是 B4F1 侧
     口径 —— **本增量是门面侧的合法扩容**，需追认 · Q3）
   - `specs/b4f1-schema-reducer-parse/contracts/binary-criterion.md`（`add_messages`
     作为归约器须过**二元性判据**：签名 `(left, right)` ⇒ 位置参数恰 2 ⇒ **可被接受** ·
     若带 `format` 关键字参数则**不计入**（FR-004 口径）⇒ 两种签名形态都过判据 ·
     差分场景登记）
   - **B34F1**（IDE 接口 / 钩子 / SDK · 尚未立项 · 门面的下游消费方——「可被调用」的
     SDK 承载面）· **B6F1 / B29F1**（`add_sequence` / `set_node_defaults` / `add_node`
     6 关键字——功能域 A 行的**其余**缺口 · **不属本增量** · 登记「无涉」即可）
   - `harness/demo/target.py`（**只读基准** · 原则 III · :59-61 自建 `MessagesState`
     （`operator.add`）· :122 从门面 import 3 个名字）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / COMPAT / 代码现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11） |
|---|---|
| B2F2 spec 裁定 1「导出面**恰为 7** 个符号」 | spec 已有「2026-12-04 现行口径」注记（门面 **8**：B8F2 增 `get_stream_writer`）；本增量再 **8 → 10**（+`MessagesState` +`add_messages`）⇒ 冻结面扩容须走 **Q3 追认路线**（G7 清单驱动更新 + 快照 + 兼容矩阵新增行） |
| COMPAT 证据节「`MessagesState` / `add_messages` **不在本版**（2026-11-26 复核）」 | **本增量取代该注记**：COMPAT B2F2 行（:32）+ v1 圆满清单（runtime 不允许留给 v2）⇒ 属 **v1**（串行步 6） |
| 上游 `graph/message.py:14` 硬 import `langchain_core.messages` | freegraph 零依赖红线（宪法 v1.7.0 / v1.17.0）⇒ **MUST NOT 照抄该 import**；消息载体按 **Q1**（最小内置 + 鸭子放行 / 纯鸭子 / freechain 三选一） |
| 上游 `add_messages` 带 `format="langchain-openai"` 参数（惰性依赖 langchain-core） | 零依赖红线下该参数**无法逐字承载** ⇒ 处置按 **Q2**（不支持并登记 DIFF / 其他），**不得**为此引入依赖或修宪 |
| `target.py:59-61` 自建 `MessagesState`（`operator.add` 最小归约器） | 原则 III **只读基准 · MUST NOT 改**；但上游 `MessagesState` 用的是 `add_messages`（append + id 合并）⇒ 与本增量导出符号的**语义关系**须登记（Q4），MUST NOT 把 demo 的 `operator.add` 读作上游同款 |
| 上游 `add_messages` 的**怪癖**（无 `id` 就地赋 `uuid4` · 突变用户对象；`right` 可单 Message；`RemoveMessage` 删除） | 原则 XI「成功路径可观察状态 MUST 照抄上游（**含怪癖**）」⇒ 照抄范围按 **Q2** 裁定并以**差分测试**锚定（判词三态 `SAME` / `STRICTER` / `DIFF`） |

### 5. B2F2 本次要覆盖的改动面

来自 `COMPAT.md` 的 B2F2 行（串行第 6 步）与 v1.0 圆满定义：

1. **导出 `MessagesState`**（上游 `message.py:372-373` 同款：
   `messages: Annotated[list[<载体·Q1>], add_messages]` · 类型面落点按 Q3）；
2. **导出 `add_messages`**（上游 `message.py:61` 同款归约器 · 语义深度按 Q2 ·
   二元性判据可接受性已预核实 · 见 §3.8）；
3. **消息类型载体**（按 Q1 · 零 import 是硬约束 · 用户环境的 langchain 消息对象
   （`AIMessage` / `HumanMessage` 等）**原样流转**——鸭子放行，freegraph 不需要懂
   消息类型（18 项覆盖表 #11 的既有纪律））；
4. **冻结面扩容追认路线**（按 Q3 · G7 清单驱动更新 + `public-api-snapshot.txt` 更新 +
   **兼容矩阵新增行**（等价程度 + 上游 `路径:行号` 证据）+ README 联动 +
   发起者**追认**文字落 `harness/verification/` 的落点登记）；
5. **差分测试**：`add_messages` 与上游 `langgraph 1.2.11` **同场景对跑**
   （append / 同 id 替换 / 无 id 赋 uuid / 单 Message / `RemoveMessage` 等场景 ·
   判词三态 · 原则 XI 的可验证出口 · 判定表为固化快照 · CI 不装 `langgraph` 的
   既有纪律沿用）；
6. **销账登记**：COMPAT 功能域 A 行「无 `MessagesState`」· 18 项覆盖表 #2 ·
   证据节「不在本版」注记 —— 三处的**修订义务**登记（本轮不改文件）；
7. **下游承接登记**：B34F1（SDK 消费门面 —— 「可被调用」的承载面）·
   B6F1 / B29F1（功能域 A 行其余缺口 · **无涉**注记）；
8. **零依赖红线断言**：门面与载体的实现路径 MUST NOT import `langchain*` /
   `langgraph*` / `langsmith` / `pydantic`（AST / `sys.modules` 门禁 · 与 B4F1 增量
   FR-106 同口径 · `dependencies = []` 与宪法 v1.7.0 / v1.17.0 **不变**）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点；只问下面这些「上游有多个可选形态 / 与现有冻结面或宪法
冲突 / v1.0 圆满定义需要拍板」的点。

#### Q1. 消息类型载体（零依赖红线下的唯一分歧点）

上游 `graph/message.py:14` **硬 import** `langchain_core.messages`（`AnyMessage` /
`RemoveMessage` 等）；freegraph 的宪法红线禁止 v1.0 引入任何 optional-dependencies
（`[otlp]` 唯一具名例外）。COMPAT B2F2 行给了两个方向：「**最小内置或 freechain**」。

- **A（推荐）**：**最小内置消息载体 + 鸭子放行**——内核定义**极小**的消息类型面
  （如 `RemoveMessage` 载体 + 「有 `.id` / `.content` / `.type` 属性即消息」的鸭子
  判定口径），**零 import**；用户环境的 langchain 消息对象**原样流转**（上游同款
  鸭子哲学 · 18 项覆盖表 #11「freegraph 不需要懂消息类型」的既有纪律）；
  `MessagesState` 的注解用内置载体类型（`py.typed` 契约价值）。
  ⇒ **不动宪法**；依赖闭包仍为空集；与 B4F1 增量 Q2 的 pydantic 鸭子判定**同构先例**。
- **B**：**纯鸭子、不内置任何载体**（注解用 `list[Any]` + 运行期属性探测）——最小改动，
  但 `MessagesState` 的类型信息弱（`py.typed` / IDE 补全价值受损），且 `RemoveMessage`
  无类型载体 ⇒ 与上游的行为面差一截。
- **C**：**freechain 提供**（freegraph 不内置）——与 COMPAT v1 圆满清单直接冲突
  （`MessagesState` 导出是 B2F2 行的 v1 义务；「不允许留给 v2 / 留给别的仓库」）。

#### Q2. `add_messages` 的语义对齐深度（含怪癖照抄范围）

上游行为面（`message.py:61` 起 · 2026-12-05 核实）：① 默认 **append-only**；
② **同 `id` 替换**；③ 无 `id` 的消息**就地赋 `uuid4`**（**突变用户对象** · 怪癖）；
④ `right` 支持**单个 Message**（非 list）；⑤ `RemoveMessage` / `REMOVE_ALL_MESSAGES`
删除语义；⑥ `format="langchain-openai"` 参数（**惰性**依赖 langchain-core 的
`convert_to_openai_messages`）。

- **A（推荐）**：**①–⑤ 全部照抄（含怪癖 ③ 的突变行为 · 原则 XI「含怪癖」）**；
  **⑥ `format` 参数不支持**——`add_messages(left, right)` 两参签名（零依赖红线下
  无法承载 openai 格式转换 · 上游该功能自身也要求另装 langchain-core）⇒ 在兼容矩阵
  **登记 DIFF（能力缺位 · 理由 = 零依赖红线）**；带 `format` 关键字的调用**显式失败**
  （fail-fast · 不静默忽略）。差分测试按 ①–⑤ 逐场景对跑锚定 `SAME`。
  理由：①–⑤ 是消息合并的 **runtime 核心语义**（80% 价值所在）；⑥ 是**格式转换便利
  功能**且硬依赖第三方 ⇒ 登记 DIFF 是红线内的诚实处置。
- **B**：**最小版**（只做 ① append）——与上游行为面分叉（②③⑤ 全缺）⇒ 违反
  「对齐全部 runtime 能力」· 除非有硬约束且登记 DIFF + 发起者追认，不推荐。
- **C**：**全量含 ⑥**——需要 langchain-core ⇒ 破零依赖红线（修宪成本 disproportionate
  · 与 B4F1 增量 Q2 的裁定先例一致：不修宪）。

#### Q3. 新符号的定义落点与追认路线

新增 `MessagesState` / `add_messages`（+ Q1 的载体类型）⇒ 门面 8 → **10**（+载体是否
进门面按本问）。COMPAT 明写「新增符号 ⇒ **破 G7/G15 冻结面，需追认**」。G7 自 P3 起
是**清单驱动**（期望值从 `contracts/public-api.md` §0 解析 ⇒ 更新清单即联动，不硬编码
个数）；冻结面权威 = `contracts/public-api-snapshot.txt`。

- **A（推荐）**：**类型进契约层 · 行为进 L2 · 门面导出**——载体类型 + `MessagesState`
  （类型面）定义在 **L1 契约层**（`py.typed` 契约价值 · G7 清单 23 → 24/25 更新）；
  `add_messages`（行为面）定义在 **L2 runtime**（与 `interrupt` 的既有先例同构：
  L2 函数 · 门面导出）；**追认路线** = 发起者**事前追认**（本 clarify 即追认载体）+
  G7 清单 / 快照 / 兼容矩阵新增行 / README 四件联动 + 追认文字落
  `harness/verification/` 的落点在 tasks 登记。
  理由：与 `Send` / `interrupt` / `TimeoutPolicy` 的既有分层先例**同构**（类型在 L1 /
  行为在 L2 / 门面统一导出）；G7 清单驱动 ⇒ 扩容成本可控。
- **B**：**门面本地定义**（契约层 23 不变 · 新符号只进 `graph.py`）——冻结面改动最小，
  但 `MessagesState` 作为**用户 schema 的类型面**不进 `freegraph.contracts` ⇒
  `py.typed` / 跨仓库接手方（freechain）拿不到类型契约 ⇒ 与 D1「类型信息是对外契约
  的一部分」（立项书 §5.5 表）相悖。
- **C**：**全部进契约层**（含 `add_messages` 行为）——行为函数进 L1 违反分层纪律
  （L1「只有类型没有行为」· B2F1 的既有边界）⇒ 不推荐。

#### Q4. `MessagesState` 导出形态与 `target.py` / demo 的关系登记

上游同款 = `class MessagesState(TypedDict): messages: Annotated[list[<载体>], add_messages]`。
而**只读基准** `harness/demo/target.py:59-61` 自建 `MessagesState`（注解用
`operator.add` 最小归约器 · 语义 = 纯 append · **无** id 合并 / `RemoveMessage`）。

- **A（推荐）**：**上游同款形态导出**（`Annotated[list[<载体·Q1>], add_messages]`）；
  `target.py` **一字不改**（原则 III）；在 spec / 兼容矩阵**登记语义关系**：
  demo 的 `operator.add` 是**教学用最小归约器**（纯 append · 二元性判据的验收载体），
  导出的 `add_messages` 是**上游同款完整语义**（append + id 合并 + 删除）——
  两者**并存不冲突**（`operator.add` 仍可用 · C2 契约不变），并注记
  「18 项覆盖表 #2 的 `StateGraph(MessagesState)` 构造形态**只保证构造形态**」的既有
  口径继续有效。
- **B**：导出 `operator.add` 版 `MessagesState`（与 demo 同款）——与上游行为面分叉
  （上游用 `add_messages`）⇒ 违反原则 XI，不推荐。
- **C**：本增量顺带把 `target.py` 改为 import 导出的 `MessagesState`——**破原则 III
  （验收契约只读）** ⇒ 绝对禁止。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-05 B2F2 MessagesState / add_messages 导出（增量）`；旧 `## Clarifications` /
   裁定 1…/ FR / SC / Key Entities / Out of Scope 保留，但逐条标注哪些是历史、
   哪些被本增量替代（**尤其裁定 1 的「恰为 7 个符号」与「2026-12-04 现行口径」注记
   要更正为与新口径一致**，不要留下两套互相矛盾的 MUST）。
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 差分场景），至少覆盖：
   - `MessagesState` 被**导出**且形态与上游同款（`messages` 注解 = `Annotated[list[载体],
     add_messages]` · 上游 `message.py:372-373` 同款）；
   - `add_messages` 被**导出**且过**二元性判据**（B4F1 判定表口径 · 位置参数恰 2）；
   - `add_messages` 的语义场景逐条断言（按 Q2 裁定的 ①–⑤ · 含怪癖 ③ 的突变行为 ·
     差分判词 `SAME` 锚定）；
   - **零依赖红线**：门面与载体实现路径**零 import** `langchain*` / `langgraph*` /
     `pydantic`（AST / `sys.modules` 门禁 · 与 B4F1 增量 FR-106 同口径 ·
     依赖闭包空集恒绿）；
   - 冻结面扩容的**机读断言**：G7 清单（`public-api.md` §0）· 快照
     （`public-api-snapshot.txt`）· 兼容矩阵新增行（符号集合变化 == 预期集合）三处
     **同步**（缺一即红）。
3. **零依赖红线**：内核与门面路径 MUST NOT import 任何第三方；
   `dependencies = []` 与「v1.0 发行元数据零依赖包名」（宪法 v1.7.0 / v1.17.0）
   **不变**；`typing` / `dataclasses` / `uuid` 是标准库 ✓。
4. **不得改已冻结的载体语义**：B1F1（`StateDict` / `RunConfig` / `StateSnapshot`）·
   B2F1 增量（契约面 23 符号）· 既有门面 8 符号的**既有字段面只增不删**
   （「拆分而不删」）；`target.py` / `graph_core.py` **只读**。
5. **v1.0 完整性**：spec 中不得再把 `MessagesState` / `add_messages` 写成
   「不在本版 / v2 / freechain 再说」；COMPAT 证据节的旧注记以「历史注记 + COMPAT
   为准」处理。
6. **上游证据**：每条上游引用标注 `langgraph 1.2.11` + `路径:行号`
   （§3.7 已给 2026-12-05 实测锚点；clarify 轮 MUST 重新核实，不得沿用其他补丁版
   行号；`add_messages` 内部行为——id 赋值 / `RemoveMessage` / `format` 惰性导入——
   的行号 MUST 逐条核实后登记）。
7. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b2f2-public-api-facade/spec.md`（本轮落点）
   - `COMPAT.md`（B2F2 行状态 · 串行步 6 · 功能域 A 行「无 `MessagesState`」销账 ·
     18 项覆盖表 #2 · 证据节「不在本版」注记作废）
   - `contracts/public-api.md`（G7 清单驱动期望值 · 按 Q3 裁定更新）·
     `contracts/public-api-snapshot.txt`（冻结面权威 · 新增符号的签名快照）
   - `README.md` / 兼容矩阵（**新增行**：`MessagesState` / `add_messages` 的等价程度 +
     上游 `路径:行号` 证据 + Q2 的 DIFF 登记（若裁定支持））
   - 下游 spec 承接条款：**B34F1**（SDK 消费门面 · 若已立项）·
     **B6F1 / B29F1**（无涉注记）
   - `tests/`（快照更新 + `add_messages` 差分场景 + 零 import 门禁断言 +
     冻结面三处同步断言）
   - `plan.md` / `tasks.md`（本 feature · 追认文字落点登记）
8. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
9. **澄清完成后**：写回 `specs/b2f2-public-api-facade/spec.md`；重新校验
   `specs/b2f2-public-api-facade/checklists/requirements.md`（若存在）；在完成报告中
   列出「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B2F2 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 冲突的「现行」MUST；
- **裁定 1 的「恰为 7 个符号」漂移已更正**（与「门面 8 → 10 · 追认路线」一致，
  历史口径以注记保留）；
- 旧口径以历史注记保留，新口径有明确来源（COMPAT / 上游行号 / 当前代码）；
- 4 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：`MessagesState` / `add_messages` / 消息载体逐条有 **v1 owner**
  （本 feature），**没有「留给 v2 / 留给 freechain」的 runtime 项**
  （Q2 的 `format` 缺位若裁定为 DIFF ⇒ 登记理由 = 零依赖红线，属**红线内诚实处置**，
  不是「留给 v2」）；
- **零依赖红线不破**：Q1 裁定与宪法 v1.7.0 / v1.17.0 一致（或修宪已走 Governance）；
- **冻结面扩容有追认路线**且 G7 / 快照 / 兼容矩阵三处联动的修订义务已登记；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B2F2，先停止并告知我，不要动其他 feature 的 spec。
- 本提示词只用于 B2F2；不要把它当其他 feature 的通用提示词。
- **串行位置**：B2F2 是 COMPAT §4.1 的**第 6 步**（前置 = 第 2 步 B1F1 ✅ + 第 5 步
  B4F1 ✅ 均已交付）；后继：**B34F1**（SDK 消费门面 · 「可被调用」承载面）·
  功能域 A 行的其余缺口（`add_sequence` / `set_node_defaults` / `add_node` 6 关键字）
  归 **B6F1 / B29F1**（不属本增量）。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · 数据面 · IDE 边界；
  **注意旧定位已被 COMPAT v1 清单取代**）· `COMPAT.md` 的 B2F2 行 / 串行第 6 步 /
  v1 圆满清单 / 功能域对照 A 行 / 18 项覆盖表 #2。
- **B4F1 增量的既有承接**（已落 `specs/b2f2-public-api-facade/spec.md` 的「承接注记」节）：
  `MessagesState` 形态天然落在 B4F1 增量后的 schema 接受面（「是类 + 有
  `__annotations__`」）内 ⇒ 本增量**无需** schema 侧任何改动；B4F1 的「零新增公开 API」
  是 **B4F1 侧**口径，**本增量是门面侧的合法扩容**（需追认 · Q3）。
