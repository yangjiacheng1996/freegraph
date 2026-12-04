# B4F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B4F1 spec 做「**v1.0 runtime 完整性 · 非 TypedDict schema 补全**」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B4F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b4f1-schema-reducer-parse` 结尾。
> `.specify/feature.json` 已切到 B4F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B4F1（状态 schema 解析 + 归约器提取 · `TypedDict` + `Annotated` → 通道规格 ·
已交付）** 的现有 spec 做一次**增量修订**：让 schema 接受面与**上游 LangGraph 的完整
runtime 能力**对齐（`COMPAT.md` 的 B4F1 行 · v1 圆满清单 · 串行第 5 步 · 前置第 2 步
B1F1 已交付），即：

1. **接受非 TypedDict schema**：`pydantic` 模型 / `dataclass` / `__root__`
   （无 `__annotations__` 的 schema ⇒ 单 `__root__` 通道）；
2. **`Required` / `NotRequired` 递归剥离**（上游 `channels/binop.py:22-30`
   `_strip_extras` 同款）；
3. **裁定 B4F1 ↔ B32F1 的「二选一」边界**并登记（COMPAT 两处均注「与 B4F1 的『补』
   二选一落地」）。

并按 **v1.0 圆满定义**审计它的完整性与「数据可导出 / 可被调用」的支撑面。
本次**只在 spec 层面工作**：

- 修改 `specs/b4f1-schema-reducer-parse/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B4F1 / B32F1 行）/ `harness/proposals/立项书.md`
  （C1 行 · D15 旧定位）/ 下游 spec（B5F1 / B29F1 / B2F2 / B32F1 若保留）/
  测试（差分 + 契约）/ `plan.md` / `tasks.md` 的后续回溯修订义务；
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

> **B4F1 的边界（关键）**：与 B2F1（纯契约层「只有类型没有行为」）不同，**B4F1 是
> L2 执行内核的行为层 feature**——本增量是**实现行为**（schema 接受 + 边界 coerce +
> 递归剥离 + 差分测试），不只是冻结签名。它必须守住两条既有红线：
> ① **零第三方运行时依赖**（宪法原则 I / II · v1.7.0「v1.0 发行元数据零依赖包名」·
> v1.17.0「`[otlp]` 唯一具名例外」）⇒ pydantic 的接受方式受 Q2 裁定约束；
> ② **上游优先**（原则 XI）——成功路径的可观察状态 MUST 照抄上游（含怪癖），
> 但**不抄上游的依赖**（上游 `graph/state.py:32` 硬 import pydantic ⇒ freegraph
> 只能以**鸭子判定**承载同一行为面）。
> 任何 runtime 缺口必须登记到 **v1 owner**，**不得写成「v2」**。
>
> **参考** `harness/reports/图框架的行业定位.md`（§2.1 可视化三层 / §2.3 freegraph v1
> 取证 / §6 定位结论）。⚠️ 该报告的旧定位（如「Pydantic 随 `[pydantic]` extra 归
> v2.0」一类表述）已被 **COMPAT.md 的 v1 圆满清单**（2026-11-26 · v2 取消）取代——
> 以 COMPAT v1 清单 + 发起者本定义为准；报告仅取分析框架。

### 3. 先读这些文件（按顺序）

1. `harness/proposals/立项书.md`（定位 / 范围 / §5.3 契约 **C1（状态 schema）/ C2
   （归约器机制）** / §12 **D15**（Pydantic 旧裁定 · **已被 COMPAT v1 清单取代**）/
   §5.2 的 B4F1 行与 B5F1 前置关系）
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净（鸭子类型）
   / VII 契约冻结 / VIII 证据与术语纪律 / XI 上游优先 / XII 最优设计**；尤其
   **v1.7.0**「v1.0 的 `pyproject.toml` MUST NOT 含 `[project.optional-dependencies]`」
   与 **v1.17.0**「`[otlp]` 唯一具名例外」——Q2 的裁定不得与之冲突，除非走
   Governance 修宪）
3. `COMPAT.md`：**B4F1 行**（v1 圆满清单 · 串行第 5 步）、**B32F1 行**（「与 B4F1 的
   『补』二选一落地（建议独立 feature，因要引入可选依赖）」）、`## 4.1 串行顺序表`
   （步 5 = B4F1 · 步 17 = B32F1）、`## 4.3 依赖边`（`B4F1 → B29F1 / B32F1`）、
   `## 功能域对照（宏观）` 的 **A 行**（「仅 TypedDict」= 现状缺口）、`## v1 圆满清单`
   的设计决定（v2 取消 / runtime 第一目标 / 可视化三点）
4. `harness/reports/图框架的行业定位.md`（§2.1 三层 · §2.3 freegraph v1 取证 · §6
   结论；**旧定位已被 COMPAT 取代**，见 §2 注记）
5. `specs/b4f1-schema-reducer-parse/spec.md`（**旧基线 2026-11-08**；重点
   **FR-001（TypedDict 唯一入口）/ FR-007（fail-fast 三类非法输入与原因码）/
   FR-006①（空值推导内部剥离 · Q15）/ 裁定 4（顶层 Required/NotRequired 剥离）/
   裁定 12（`__slots__` 伪 key）/ SC-001…SC-017 / Key Entities「通道规格」**）
6. 当前代码 / 契约（只读）：
   - `src/freegraph/runtime/schema.py`（`parse_state_schema`：**鸭子判定 TypedDict ⇒
     否则抛 `InvalidSchemaError(reason="not_a_state_schema")`**；按 key 遍历 ⇒
     **只剥顶层** `Required` / `NotRequired`（裁定 4）；`get_type_hints(include_extras=True)`）
   - `src/freegraph/runtime/channel.py`（**:322 起已有「逐层」剥离**
     `Annotated` / `Required` / `NotRequired`——**仅用于空值推导内部**（FR-006① ·
     Q15）⇒ 与 schema.py 的「顶层」口径**并存两套**）
   - `src/freegraph/runtime/errors.py`（`REASON_NOT_A_STATE_SCHEMA` 等原因码）
   - `tests/`（B4F1 的契约测试与判定表 · SC-004 口径）
7. 上游源码：`langgraph 1.2.11`（**2026-12-05 实测锚点** · 核实环境同
   `specs/b2f1-contracts-protocols/research.md` 头部；行号 MUST 在 clarify 轮**重新
   核实**，不得用其他补丁版的行号冒充）：
   - `langgraph/graph/state.py:1815-1823`（`_get_channels`：schema **无
     `__annotations__`** ⇒ 单 **`__root__`** 通道 · `allow_managed=False`）
   - `langgraph/graph/state.py:1853-1858`（`_get_channel`：**单层**剥
     `Required` / `NotRequired`（`__origin__ in (Required, NotRequired)` ⇒
     `__args__[0]`））
   - `langgraph/channels/binop.py:22-30`（`_strip_extras`：**递归**剥离
     `Annotated` / `Required` / `NotRequired`——COMPAT「**递归**剥离」措辞的实测
     锚点；递归 = 对 `__origin__` 继续剥直至不动点）
   - `langgraph/graph/state.py:1737`（`_pick_mapper`：`issubclass(schema, BaseModel)
     or is_dataclass(schema)` ⇒ `_coerce_state` 映射器）· `:1535` / `:1617`
     （**边界 coerce**：state dict → schema 类实例 · 注释原文 "coerce state dict to
     schema class (eg. pydantic model)"）· `:1950`（`BaseModel` 字段类型处理）·
     `:1377`（v2 stream 的 output/state mapper **仅 pydantic/dataclass**）
   - ⚠️ `langgraph/graph/state.py:32`（上游**硬 import** `pydantic` 的
     `BaseModel` / `TypeAdapter`）——freegraph **零依赖红线 ⇒ MUST NOT 照抄该
     import**，只能以鸭子判定承载同一行为面（原则 XI「只抄行为面，不抄依赖」）
8. 下游 / 相邻 spec（只读其承接条款与实现归属）：
   - **B5F1**（通道抽象 · C3 默认归约——非 TypedDict schema 的通道消费面）
   - **B29F1**（节点策略 · `input_schema` 每节点输入通道收窄——COMPAT 依赖边
     `B4F1 → B29F1`）
   - **B32F1**（非 TypedDict schema · **尚未立项**——Q1 裁定的另一方）
   - **B2F2**（公开门面 · `MessagesState` / 导出面——功能域 A 行的关联缺口）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧定位）

旧 B4F1 spec 是 **2026-11-08** 的冻结记录；COMPAT v1 圆满清单（2026-11-26 · v2
取消）要求 schema 接受面补全。至少有以下冲突 / 漂移：

| 旧口径（spec / 立项书 / 代码现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11） |
|---|---|
| 立项书 §5.3 **C1**：「**v1.0 仅 `TypedDict`** —— Pydantic 随 `[pydantic]` extra 归 **v2.0**（§12 **D15** + 宪法 v1.7.0）」 | **旧定位**（v2 已取消 · 2026-11-26 发起者裁定）⇒ COMPAT v1 清单：**非 TypedDict 属 v1**（B4F1 补 / B32F1 二选一）；C1 的「接受任意 schema，不要求继承任何基类」本就是契约本义 |
| spec FR-001 / `schema.py`：**非 TypedDict 一律抛 `not_a_state_schema`** | COMPAT B4F1 行：**接受 pydantic / dataclass / `__root__`**（上游 `state.py:1737,1815-1823` 同款）⇒ 接受面必须扩 |
| spec 裁定 4 / `schema.py`：只剥**顶层** `Required` / `NotRequired` | COMPAT B4F1 行：「**递归**剥离」（上游 `binop.py:22-30` `_strip_extras` 实测为**真递归**）⇒ 口径必须升级并与 `channel.py:322` 的既有「逐层」剥离**对齐** |
| B32F1 行：「可选 **`[pydantic]` extra**」 | **与宪法 v1.7.0 / v1.17.0 冲突**（v1.0 除 `[otlp]` 外 MUST NOT 有 optional-dependencies）⇒ 要么**纯鸭子判定零依赖**（推荐 · Q2），要么**修宪**（Governance · 发起者追认）——不得默默引入 extra |
| B4F1 与 B32F1 **二选一**未裁定（COMPAT 两处并存） | 本次 clarify **必须裁定**（Q1）并同步修订 COMPAT 两行（登记为回溯义务） |

### 5. B4F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B4F1 行（串行第 5 步）与 v1.0 圆满定义：

1. **`__root__` schema 接受**：无 `__annotations__` 的 schema ⇒ 单 **`__root__`**
   通道承载整个对象（上游 `state.py:1815-1823` 同款）；
2. **`dataclass` schema 接受**（标准库 `is_dataclass` · 上游 `:1737` 同款）+
   **边界 coerce**（上游 `_coerce_state` = `schema(**input)` · `:1535,1617` 同款 ·
   语义细节按 Q4）；
3. **pydantic 模型 schema 接受**（**机制按 Q2 裁定** · 行为面与上游同款 ·
   **零 pydantic import** 是硬约束）；
4. **`Required` / `NotRequired` 递归剥离**（上游 `binop.py:22-30` `_strip_extras`
   同款 · 与 `channel.py:322` 既有逐层剥离的**对齐方式按 Q3**）;
5. **B4F1 ↔ B32F1 边界裁定**（按 Q1）+ `COMPAT.md` 两行的修订义务登记；
6. **差分测试**：三类非 TypedDict schema 形态与上游 `langgraph 1.2.11` **同场景
   对跑**（判词三态 `SAME` / `STRICTER` / `DIFF` · 原则 XI 的可验证出口）；
7. **错误面调整**：`not_a_state_schema` 等原因码的扩展（按 Q5 · fail-fast 纪律
   不变）；
8. **下游影响登记**：B5F1（通道消费面）· B29F1（`input_schema`）· B2F2（导出面）·
   B32F1（若保留）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点；只问下面这些「上游有多个可选形态 / 与现有冻结面或宪法
冲突 / v1.0 圆满定义需要拍板」的点。

#### Q1. B4F1 ↔ B32F1 的「二选一」边界

COMPAT 给 B4F1 的处置是「**补**：接受 pydantic / dataclass / `__root__` + 递归剥离」，
又给 B32F1「**新**：非 TypedDict schema · 可选 `[pydantic]` extra · **与 B4F1 的『补』
二选一落地（建议独立 feature，因要引入可选依赖）**」。B32F1「建议独立」的**唯一理由**
是「要引入可选依赖」——若 Q2 选纯鸭子判定，该理由即消失。

- **A（推荐）**：**B4F1 全覆盖**非 TypedDict（pydantic 鸭子判定 + dataclass +
  `__root__` + 递归剥离）；**B32F1 合并 / 撤销**（`COMPAT.md` 的 B32F1 行与 §4.1
  步 17 相应修订 · 登记为回溯义务）。理由：一个能力不在两个 feature 重复落地；
  「独立 feature」的存在理由（可选依赖）在鸭子判定下不成立；串行步 17 随之取消。
- **B**：B4F1 只做 **`__root__` + dataclass + 递归剥离**（纯标准库部分）；pydantic
  留给 **B32F1**（按 schema 类型拆分二选一）。理由：B4F1 增量最小；但 pydantic 面
  推迟到步 17。
- **C**：两 feature 都保留、范围重叠（B32F1 变成 pydantic 专属增强）。不推荐——
  重复落地 + 依赖边界模糊。

#### Q2. pydantic 的接受机制（零依赖红线下的唯一分歧点）

上游 `graph/state.py:32` **硬 import pydantic**；freegraph 的宪法红线（原则 I / II ·
v1.7.0 · v1.17.0「`[otlp]` 唯一具名例外」）**禁止** v1.0 引入任何
optional-dependencies。

- **A（推荐）**：**纯鸭子判定、零 pydantic import**——内核路径以属性探测识别
  pydantic 模型（如 `model_fields` / `model_dump` / `model_validate`），**不 import
  pydantic**；与原则 II 的「消息 / 工具鸭子类型」**同构**；用户环境未装 pydantic ⇒
  该 schema **显式报错**（不静默）并在文档写明。⇒ **不动宪法**；依赖闭包仍为空集
  （G3 恒绿）；extras 预验证门禁（G21 / G23）不受扰。
- **B**：新增 **`[pydantic]` extra** ⇒ **必须修宪**（v1.7.0 / v1.17.0 的
  Governance 流程 + 发起者追认）。不推荐——为单一 schema 类型修宪成本 disproportionate；
  且上游有 pydantic ≠ freegraph 必须有（红线是产品承诺）。
- **C**：本轮**不接受** pydantic（只做 `__root__` + dataclass）。不推荐——与
  COMPAT B4F1 行直接冲突（违反「v1 对齐全部 runtime」）。

#### Q3. 递归剥离的口径与 `channel.py` 既有剥离的对齐

现状**两套并存**：`schema.py` 只剥**顶层** `Required` / `NotRequired`（裁定 4）；
`channel.py:322` 已有**逐层**剥离 `Annotated` / `Required` / `NotRequired`（仅用于
空值推导内部 · FR-006① / Q15）。上游实测：`state.py:1853-1858` 是**单层**剥离，
`binop.py:22-30` `_strip_extras` 是**真递归**（COMPAT「递归剥离」的锚点）。

- **A（推荐）**：**上游 `_strip_extras` 语义逐字照抄**（递归：`Required` /
  `NotRequired` 解包 + `Annotated` 剥离 · 直至不动点）；`schema.py` 的「顶层剥离」
  （裁定 4）**升级为递归并登记为历史**；与 `channel.py:322` **同源化**（单一实现、
  两处共用——或 schema 解析产出的「基类型」已剥净，channel 侧剥离退化为恒等)。
  理由：原则 XI 照抄纪律 + 消除双口径漂移。
- **B**：`schema.py` 保持顶层、`channel.py` 保持逐层（两套口径并存、显式登记适用
  面差异）。不推荐——「一个概念两套口径」正是本项目术语纪律要消灭的。
- **C**：递归 + 更激进（剥任意 `Generic` origin）。不推荐——上游不做（「顺手优化」
  违反原则 XI ②）。

#### Q4. 非 TypedDict schema 的状态形态与边界 coerce 语义

上游行为面：`_pick_mapper`（`state.py:1737`）对 `BaseModel` / `dataclass` schema
挂 `_coerce_state`（= `schema(**input)`）；`:1535,1617` 在**边界**把 state dict
coerce 回 schema 类；字段级归约器经字段上的 `Annotated[T, reducer]` 表达；
`__root__` schema ⇒ 单通道承载整对象。freegraph 的 **C4 稀疏状态**口径（节点入参
= 普通稀疏 `dict`）是按 `TypedDict` 定的。

- **A（推荐）**：**上游同款**——接受后**边界 coerce** 为 schema 实例：pydantic /
  dataclass schema 的节点入参 = **模型 / dataclass 实例**（非稀疏 dict）；
  `__root__` schema = 单通道承载整对象；字段级归约器 = 字段上的
  `Annotated[T, reducer]`。**C4 的适用面显式登记**（C4「稀疏 dict」口径适用于
  TypedDict；模型实例形态是**上游同款的适用面扩展**，由差分测试锚定
  `SAME`）。理由：原则 XI「成功路径的可观察状态 MUST 照抄上游」。
- **B**：简化——接受后**立即转 dict**（节点永远收 dict）。不推荐——与上游行为面
  分叉（成功路径可观察状态偏离），除非有硬约束且登记 `DIFF` + 发起者追认。
- **C**：本轮只做 `__root__` + dataclass 的 coerce，pydantic 字段级归约器推迟。
  不推荐——若 Q2 = A 则无推迟理由（同一实现路径）。

#### Q5. 错误面（fail-fast 原因码）的扩展

现状（FR-007 · 裁定 / Q3 / Q7）：三类非法输入 **fail-fast** + 结构化原因码
（`not_a_state_schema` / `reducer_not_binary` / `annotation_unresolvable`）+
「命中第一个问题即抛（MUST NOT 汇总）」。接受面扩大后：

- **A（推荐）**：**fail-fast 纪律不变** + **原因码扩展**——`not_a_state_schema`
  继续覆盖「完全无法识别的 schema」；为新增失败形态**增设具名原因码**（如
  「pydantic 模型字段注解不可解析」/「dataclass 无字段」/「`__root__` schema 携带
  归约器」等 · 上游有同款错误处**照抄其形态**、无则自研并登记）；SC-004 判定表
  同步扩展（覆盖面只增不减）。
- **B**：放宽为 warning + 降级（如忽略非法字段）。不推荐——与既有 fail-fast 纪律
  （Q3 裁定）冲突，且掩盖缺陷。
- **C**：沿用现有三个原因码、不扩展。不推荐——新失败形态无结构化归因，违反
  「可诊断性是一等功能」。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-05 B4F1 非 TypedDict schema（增量）`；旧 `## 澄清与裁定` /
   `FR-001…` / `SC-…` / Key Entities / Out of Scope 保留，但逐条标注哪些是历史、
   哪些被本增量替代（**尤其 FR-001 的「TypedDict 唯一入口」与裁定 4 的「顶层剥离」
   要更正为与新口径一致**，不要留下两套互相矛盾的 MUST）。
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 差分场景），至少覆盖：
   - `__root__` schema ⇒ **恰一条** `__root__` 通道（上游 `:1815-1823` 同款）；
   - `dataclass` / pydantic（按 Q2 机制）schema 被**接受**且解析出通道规格集；
   - 边界 coerce 语义按 Q4 裁定（实例形态 / 字段级归约器）；
   - `Required` / `NotRequired` **递归**剥离至不动点（按 Q3 口径 · 与
     `channel.py` 的对齐方式一致）；
   - **零 pydantic import**（AST / 门禁断言 · 与 G2 同口径 · 依赖闭包空集恒绿）；
   - 原因码扩展按 Q5（判定表覆盖面只增不减）。
3. **零依赖红线**：内核路径 MUST NOT import 任何第三方（pydantic 等）；
   `dependencies = []` 与「v1.0 发行元数据零依赖包名」（宪法 v1.7.0 / v1.17.0）
   **不变**；`dataclass` / `typing` 是标准库 ✓。
4. **不得改已冻结的载体语义**：B1F1（`StateDict` / `RunConfig` / `StateSnapshot`）
   与 B2F1 增量（契约面 23 符号）保持现状；`SchemaSpec` / 通道规格的**既有字段面
   只增不删**（「拆分而不删」）。
5. **v1.0 完整性**：spec 中不得再把 pydantic / dataclass / `__root__` 写成「v2 /
   以后再说」；立项书 C1 / D15 的旧定位以「历史注记 + COMPAT 为准」处理。
6. **上游证据**：每条上游引用标注 `langgraph 1.2.11` + `路径:行号`（§3.7 已给
   2026-12-05 实测锚点；clarify 轮 MUST 重新核实，不得沿用其他补丁版行号）。
7. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b4f1-schema-reducer-parse/spec.md`（本轮落点）
   - `COMPAT.md`（B4F1 行状态 · **B32F1 行按 Q1 裁定修订** · §4.1 步 5 / 步 17 ·
     功能域 A 行「仅 TypedDict」缺口销账）
   - `harness/proposals/立项书.md`（C1 行「v1.0 仅 TypedDict」旧定位注记 · D15）
   - 下游 spec 承接条款：**B5F1**（通道消费面）· **B29F1**（`input_schema`）·
     **B2F2**（导出面）· **B32F1**（若 Q1 保留）
   - `tests/`（差分场景 ×3 形态 + 契约判定表扩展 + 零 import 门禁断言）
   - `plan.md` / `tasks.md`
8. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
9. **澄清完成后**：写回 `specs/b4f1-schema-reducer-parse/spec.md`；重新校验
   `specs/b4f1-schema-reducer-parse/checklists/requirements.md`；在完成报告中列出
   「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B4F1 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 冲突的「现行」MUST；
- **FR-001 的「TypedDict 唯一入口」与裁定 4 的「顶层剥离」漂移已更正**（与
  「接受 pydantic / dataclass / `__root__` + 递归剥离」一致）；
- 旧口径以历史注记保留，新口径有明确来源（COMPAT / 上游行号 / 当前代码）；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：schema 接受面补全逐条有 **v1 owner**（本 feature / B5F1 /
  B29F1 / B2F2 / B32F1 若保留），**没有「留给 v2」的 runtime 项**；
- **零依赖红线不破**：Q2 裁定与宪法 v1.7.0 / v1.17.0 一致（或修宪已走 Governance）；
- **B4F1 ↔ B32F1 二选一已裁定**且 COMPAT 修订义务已登记；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B4F1，先停止并告知我，不要动其他 feature 的 spec。
- 本提示词只用于 B4F1；不要把它当其他 feature 的通用提示词。
- **串行位置**：B4F1 是 COMPAT §4.1 的**第 5 步**（前置 = 第 2 步 B1F1 · 已交付）；
  后继（依赖边 `COMPAT §4.3`）：`B4F1 → B29F1 / B32F1`；另 `立项书 §5.2` 登记
  `B5F1` 前置 = B4F1（通道消费面）。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · 数据面 · IDE 边界；
  **注意旧定位已被 COMPAT v1 清单取代**）· `COMPAT.md` 的 B4F1 / B32F1 行 /
  串行第 5 步 / v1 圆满清单 / 功能域对照 A 行。
