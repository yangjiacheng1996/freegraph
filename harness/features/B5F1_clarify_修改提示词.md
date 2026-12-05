# B5F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B5F1 spec 做「**v1.0 runtime 完整性 · 通道面扩容**」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B5F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b5f1-channels` 结尾。
> `.specify/feature.json` 已切到 B5F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B5F1（Channel 抽象 + 三类通道 · 已交付 · 2026-11-08 基线 · 17 条裁定）** 的现有
spec 做一次**增量修订**：让通道层对齐上游 LangGraph 的完整通道面（`COMPAT.md` 的
**B5F1 行**（:34 ·「新增 `LastValueAfterFinish` / `NamedBarrierValueAfterFinish`
（defer 必需）；可选 `Topic` / `AnyValue` / `UntrackedValue` / `DeltaChannel` /
`Overwrite`」）· v1 圆满清单 · **串行第 7 步**（:92 · 前置 = 第 4 步 B2F1 ✅ 已交付
（含 2026-12-04 增量））），即：

1. **新增 `LastValueAfterFinish`**（上游同款：只存最后收到的值、**只在 `finish()` 之后
   可用**、可用后即清除 · `BaseChannel[Value, Value, tuple[Value, bool]]`）；
2. **新增 `NamedBarrierValue` + `NamedBarrierValueAfterFinish`**（上游同款：等到**全部
   具名值**都收到才放行 · `names` / `seen` 集合）——注意 freegraph 现状**无该通道类**
   （B7F4 多源汇合边的屏障语义在 superstep 层实现 · `runtime/superstep.py:653` 注释引用
   了上游 `NamedBarrierValue` 语义）⇒ 基类落点与既有屏障的关系按 Q2 裁定；
3. **可选通道面与 `Overwrite` sentinel 的取舍**（`Topic` / `AnyValue` /
   `UntrackedValue` / `DeltaChannel` 四个上游通道类 + `langgraph.types.Overwrite`
   哨兵（上游 `channels/binop.py:44` 对它执行**覆盖而非归约** · freegraph 的
   `BinaryOperatorAggregate` 现状**不处理**它）——按 Q1 裁定范围）；
4. **defer 边界**（本增量 = **通道载体 + 通道级语义**；`finish()` 收官接线归
   **B7F1**（串行步 8）· defer 全局静默门 + checkpoint `finished` 位 + 去告警归
   **B28F1**（串行步 16 · 尚未立项）——按 Q5 裁定验收口径）；
5. **公开面裁定**（上游 `langgraph.channels` 是 **L2 内部 API**、不经图门面导出 ⇒
   freegraph 通道是否进公开面按 Q3 裁定）。

并按 **v1.0 圆满定义**审计它的完整性（通道层 = **runtime 状态语义的地基** ·
`COMPAT.md` 功能域 B 行的缺口「`LastValueAfterFinish` · `finish()` · `checkpoint_ns`」
中，本增量销「`LastValueAfterFinish`」并交付 `NamedBarrierValueAfterFinish`；
`finish()` / `checkpoint_ns` 的 owner 是 B7F1 · 不得写成「v2」）。
本次**只在 spec 层面工作**：

- 修改 `specs/b5f1-channels/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B5F1 行状态 · 串行步 7 · 功能域 B 行缺口销账）/
  下游 spec（**B7F1**（finish 消费方 · 已交付基线需承接注记）/ **B28F1**（defer 兑现 ·
  尚未立项 · 立项时核对）/ **B29F1**（`Topic` 等消费方 · 尚未立项）/ **B27F1**（子图 ·
  `DeltaChannel` 潜在消费方））/ `harness/verification/B5F1/acceptance.py`（**同批同步
  ——承接义务 ②**）/ `plan.md` / `tasks.md` 的后续回溯修订义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；项目完结后若发现更优秀的
   runtime 设计，应积极更新本项目（治理机制 = 宪法原则 XI「上游版本变化重新核实」+
   原则 XII「最优设计优先 · 破冻结面三条」+ COMPAT 维护规则——**机制已在，照章执行**）。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**；② **运行时事件流
   数据可导出**，能加载到第三方平台（如 **LangFuse**）；③ 图框架**不亲自实现交互式
   调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，让后续开发者基于图框架开发出
   自己的 IDE / RPA 工具。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B5F1 在其中的位置**：通道层是「状态如何累积 / 覆盖 / 放行」的**语义地基**——
> `LastValueAfterFinish` 是 defer（「全图静默后执行一次」）的**必需载体**（COMPAT
> B28F1 行明写）；没有它，步 8（B7F1 `finish()`）与步 16（B28F1 defer 兑现）都无从
> 落地 ⇒ 本增量是**串行步 7 的地基工程**，属「runtime 第一目标」的直接组成。
> **参考** `harness/reports/图框架的行业定位.md`（§2.1 可视化三层 / §2.3 freegraph v1
> 取证 / §6 定位结论）。⚠️ 该报告的旧定位已被 **COMPAT.md 的 v1 圆满清单**
> （2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 + 发起者本定义为准；报告仅取
> 分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B5F1 行**（:34）、§4.1 **串行步 7**（:92 · 前置步 4）、**B7F1 行**
   （:36 ·「`finish()` 收官阶段 + `defer` 全局静默门（依赖 B28F1）；`checkpoint_ns`
   维度（依赖 B27F1）」）、**B28F1 行**（:60 · defer 兑现的四件套）、**功能域 B 行**
   （:242 ·「缺 `LastValueAfterFinish` · `finish()` · `checkpoint_ns`」）、§0 已对齐
   基线（三类通道 API 已在列）、`## v1 圆满清单` 的设计决定（v2 取消 / runtime 第一
   目标 / 可视化三点 / **缺组件不 pip** / 数据可导出可被调用 = 圆满）
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净（鸭子类型 ·
   状态 schema 用标准 `Annotated` + 归约器，不得自带并行状态类型体系）/ VII 契约冻结 /
   VIII 证据与术语纪律 / X 兼容矩阵 + 署名头 / XI 上游优先（逐字 · 含怪癖 · 不抄依赖 ·
   版本重核实）/ XII 最优设计**；尤其 **v1.7.0 / v1.17.0**（零依赖发行元数据 ·
   `[otlp]` 唯一具名例外））
3. `specs/b5f1-channels/spec.md`（**旧基线 2026-11-08** · 1204 行 · 17 条裁定 ·
   4 个用户故事；重点：**通道抽象的既有裁定**（`Channel` ABC 方法集 / `C4` 稀疏读 /
   归约器语义）、**承接条款节**（:1186 · B4F1 增量登记）、Out of Scope 与 SC 系列）
4. `specs/b5f1-channels/contracts/channel-contract.md` +
   `specs/b5f1-channels/contracts/upstream-parity.md`（**已核实版本清单**——
   `langgraph==1.2.11` 逐字一致的权威记录 · 增量行号须与之同批重核实）
5. `specs/b4f1-schema-reducer-parse/spec.md` + `contracts/binary-criterion.md`
   （schema 接受面「是类 + 有 `__annotations__`」· `value_type` = 原始注解（P3 语义）·
   **判定表 §2 的 16 类二元性形态是权威表 · 只增不改**）
6. `specs/b7f1-superstep-loop/spec.md`（`finish()` 的**消费方**基线）+
   `specs/b7f4-multisource-join/`（多源汇合边 = 屏障语义的**既有实现载体**——
   `runtime/superstep.py:653` 注释引用上游 `NamedBarrierValue` 语义 · Q2 的裁定依据）
7. `harness/reports/图框架的行业定位.md`（**仅取分析框架** · 旧定位已被 COMPAT 取代）
8. 上游源码：`langgraph 1.2.11`（`.venv/lib/python3.11/site-packages/langgraph/` ·
   **2026-12-06 实测锚点** · 行号 MUST 在 clarify 轮**重新核实**，不得用其他补丁版
   的行号冒充）：
   - `langgraph/channels/last_value.py:81`（`class LastValueAfterFinish` · 语义：
     「Stores the last value received, but only made available after finish().
     Once made available, clears the value.」· `BaseChannel[Value, Value,
     tuple[Value, bool]]` · `__slots__ = ("value", "finished")` · `MISSING` 哨兵）
   - `langgraph/channels/named_barrier_value.py:13`（`class NamedBarrierValue` ·
     「waits until all named values are received before making the value available」·
     `names` / `seen`）与 `:84`（`class NamedBarrierValueAfterFinish`）
   - 可选四类：`channels/topic.py:23`（`Topic`）· `channels/any_value.py:15`
     （`AnyValue`）· `channels/untracked_value.py:15`（`UntrackedValue`）·
     `channels/delta.py:25`（`DeltaChannel`）
   - `Overwrite` sentinel：`langgraph/channels/binop.py:44`（`isinstance(value,
     Overwrite)` ⇒ **覆盖而非归约**）+ `langgraph/types.py` 的 `Overwrite` dataclass
   - `channels/__init__.py`（上游通道面导出清单——freegraph 的对照面）
   - 内部行为的具体行号（AfterFinish 的可用性判定 / 清除时机 / barrier 的 `seen`
     累积规则等）MUST 在 clarify 轮**逐条核实**后登记（宪法原则 VIII · 行为断言
     MUST 有实测支撑——原则 XI「上游锚点纪律」）
9. 当前代码 / 工件（只读）：`src/freegraph/runtime/channel.py`（现状：`Channel` ABC
   :79 + `LastValue` :249 + `BinaryOperatorAggregate` :380 + `EphemeralValue` :491 ·
   `__all__` 4 项）、`src/freegraph/runtime/mapping.py`、
   `src/freegraph/runtime/superstep.py:653`（屏障语义引用）、
   `harness/verification/B5F1/acceptance.py`（**149 条断言** · `channel.py` /
   `mapping.py` **覆盖率 100% 基线**——新通道代码 MUST 保持或同批更新 · 承接义务 ②）、
   `harness/verification/B5F1/manual-verification.md`

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 代码现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11） |
|---|---|
| B5F1 spec 标题与正文「**三类通道**」（`LastValue` / `BinaryOperatorAggregate` / `EphemeralValue`） | 上游通道面 = **9 个通道模块** + `Overwrite` sentinel（COMPAT B5F1 行 :34 · 增量扩容面按 Q1 裁定） |
| freegraph **无** `NamedBarrierValue` 通道类；B7F4 多源汇合边的屏障语义在 **superstep 层**实现（`superstep.py:653` 注释引用上游语义） | 上游用 `NamedBarrierValue` **通道类**承载屏障（消费方 `graph/state.py`）⇒ 基类是否补、与既有屏障如何分工按 **Q2** 裁定（clarify 轮须先实证 B7F4 屏障的实现载体） |
| freegraph 的 `BinaryOperatorAggregate` **不处理** `Overwrite`（grep 零命中） | 上游 `binop.py:44` 对 `Overwrite` 实例执行**覆盖而非归约** ⇒ 能力缺口候选：补（逐字）或登记 DIFF——按 **Q1** 范围裁定 |
| B5F1 验收脚本的 `channel.py` / `mapping.py` **覆盖率 100%** 基线 + 149 条断言 | 新通道代码落地后覆盖率基线 MUST **保持或同批更新**；acceptance.py MUST **同批同步**（承接义务 ② · 2026-12-06 features/README 注记——B2F2 增量教训：验收脚本不挂 CI ⇒ 腐烂） |
| `ChannelSpec` / `SchemaSpec` 冻结字段（B4F1 · **只增不删**）· `value_type` = 原始注解 | 本增量**不得改动**这些字段面；新通道若需新字段 ⇒ 走「只增」+ 登记 |
| `binary-criterion.md` §2 判定表（16 类）· §3 提取表（2 类） | **权威表只增不改**（既有测试断言行数）；新通道的 reducer 交互若产生新形态 ⇒ 增行 |
| 差分测试「缺席即 skip」纪律（`tests/differential/conftest.py`） | 沿用（CI 的 differential 组钉死 `langgraph==1.2.11` ⇒ CI 里差分**真实执行**——2026-12-06 B2F2 增量已验证该机制） |
| 通道层的公开面：**无裁定**（现状 = L2 内部 API · `runtime.__all__` 23 符号不含通道类？——clarify 轮实证 `runtime/__init__.py` 现状） | 上游 `langgraph.channels` **不经图门面导出** ⇒ Q3 裁定（推荐：内部 API · G7/G15 零改动 · 与 B4F1「零新增公开 API」先例同构） |

### 5. B5F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B5F1 行（串行第 7 步）与 v1.0 圆满定义：

1. **`LastValueAfterFinish`**（上游 `last_value.py:81` 同款：finish 前**不可用** ·
   可用后**即清除** · `tuple[Value, bool]` 形状 · `MISSING` 哨兵——通道级语义逐字）；
2. **`NamedBarrierValue` + `NamedBarrierValueAfterFinish`**（上游同款：具名值全收才
   放行 · 按 Q2 裁定与 B7F4 既有屏障的分工）；
3. **可选通道面**（`Topic` / `AnyValue` / `UntrackedValue` / `DeltaChannel` +
   `Overwrite` sentinel 的 binop 处理——按 Q1 裁定）；
4. **defer 边界登记**（本增量 = 载体 + 通道级语义；`finish()` 接线归 **B7F1** ·
   全局静默门 / `finished` 位 / 去告警归 **B28F1**——按 Q5 裁定验收口径）；
5. **差分测试**：新通道与上游 `langgraph 1.2.11` **同场景对跑**（通道级
   `update` / `get` / `save` / `update_from_checkpoint` 语义 · AfterFinish 的
   finish 前/后行为 · barrier 的 `seen` 累积——判词三态 · 判定表固化 · CI 钉
   `langgraph==1.2.11` 真实执行 + 本地缺席即 skip）；
6. **验收脚本同批同步**（`harness/verification/B5F1/acceptance.py`：新通道断言 +
   覆盖率基线处置——承接义务 ②）与**既有冻结断言扫描**（承接义务 ①：符号数 /
   通道清单 / 覆盖率等会变红的既有断言 MUST 在 spec 回溯义务表列全——B2F2 增量
   教训：20 文件 33 处）；
7. **下游承接登记**：B7F1（finish 消费方 · 承接注记）· B28F1（defer 兑现 · 立项时
   核对）· B29F1 / B27F1（可选通道的消费方 · 立项时核对）；
8. **零依赖红线断言**：通道实现路径 MUST NOT import 任何第三方（`runtime` 层纪律 ·
   AST / `sys.modules` 门禁 · 与 B4F1 FR-106 同口径 · `dependencies = []` 与宪法
   v1.7.0 / v1.17.0 **不变**；「缺组件不 pip」= COMPAT 设计决定 4）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点；只问下面这些「上游有多个可选形态 / 与现有冻结面或宪法
冲突 / v1.0 圆满定义需要拍板」的点。

#### Q1. 增量通道面的范围（必做 2 类之外的可选面）

上游通道面 = 9 模块 + `Overwrite` sentinel。COMPAT B5F1 行把
`Topic` / `AnyValue` / `UntrackedValue` / `DeltaChannel` / `Overwrite` 列为「**可选**」。

- **A（推荐）**：**一批全量**——`LastValueAfterFinish` + `NamedBarrierValue`（+AfterFinish）
  + 可选四类 + `Overwrite` 的 binop 处理，**一次补全上游通道面**。理由：① 全部是
  **纯数据小通道**（每个 ≈ 几十行 · 零依赖 · 无运行时上下文）——边际成本低；
  ② v1 清单口径下 B5F1 是通道面的**唯一 owner**（分两批 ⇒ B5F1 二次修订）；
  ③ 下游 B7F1（defer）/ B29F1（节点策略可能消费 `Topic`）/ B27F1（子图潜在消费
  `DeltaChannel`）/ B8F2（stream v2 潜在消费）按需取用，**地基一次到位**；
  ④ `Overwrite` 处理是上游 `binop.py:44` 的**既有行为面**（不补 = 与上游分叉的
  永久 DIFF，补 = 逐字）。
- **B**：**最小批**——只做必做 2 类（`LastValueAfterFinish` / `NamedBarrierValue` +
  AfterFinish），可选面登记为 **B5F1 余量**（v1 owner 不变、排期靠后）。理由：批次
  更小更快；代价 = B5F1 二次修订 + 下游若要 `Topic` 等需等待。
- **C**：自定义组合（你指定哪些进本批）。

#### Q2. `NamedBarrierValue` 基类的落点与 B7F4 既有屏障的关系

freegraph 现状：**无** `NamedBarrierValue` 通道类；B7F4 多源汇合边（AND / 屏障）在
**superstep 层**实现（`superstep.py:653` 注释引用上游 `NamedBarrierValue(str,
set(starts))` 语义）。上游：屏障由**通道类**承载（消费方 `graph/state.py`）。

- **A（推荐）**：**补基类 + AfterFinish 子类（上游同款双类）**，并在 clarify 轮
  **实证** B7F4 屏障的实现载体（superstep 边 vs 通道）后登记两者关系：若既有屏障
  独立于通道 ⇒ 新通道类按上游逐字实现、**不改动** B7F4 既有行为（并存 · 各自
  owner）；若语义重叠 ⇒ 登记「迁移候选」给后续步（不属本增量）。理由：上游同款
  双类是原则 XI 的默认；B7F4 已交付冻结面**只增不删**。
- **B**：**只补 AfterFinish 子类**（基类语义「已由 B7F4 覆盖」⇒ 登记 DIFF·结构差异）。
  代价：与上游通道面结构分叉；AfterFinish 无基类可继承时形状怎么走需要额外裁定。

#### Q3. 通道层的公开面与 COMPAT 登记

上游 `langgraph.channels` 是 **L2 内部 API**（`langgraph.graph` 门面**不**导出通道类）。
freegraph 现状：`runtime/__init__.py` 的 `__all__`（23 符号）是否含通道类——clarify
轮实证（预计含 `Channel` / `LastValue` 等 B5F1 交付时登记的内部导出）。

- **A（推荐）**：**维持 L2 内部 API**（上游同款）——G7（契约层 27）/ G15（门面 10）
  **零改动** · COMPAT 机读段**不新增行**（其判据 = 契约层 ∪ 门面层）· 下游承接以
  「承接条款 / 承接注记」登记到 B7F1 / B28F1 等 spec。与 B4F1 增量「零新增公开
  API ⇒ 矩阵零新增行」先例**同构**。
- **B**：进公开面（`runtime.__all__` 扩容或上契约层 + COMPAT 新增行）——与上游
  形态分叉 · 破 G7/G15 需追认 · 代价高；除非你有「freechain 直接消费通道类」的
  明确需求，否则不推荐。

#### Q4. 差分测试的场景深度

- **A（推荐）**：**通道级对跑**——每个新通道类与上游 1.2.11 同场景对跑
  （`update` / `get_value` / `save` / `update_from_checkpoint` 等**通道协议面**逐字
  + AfterFinish 的 finish 前/后行为 + barrier 的 `seen` 累积规则），判词三态 ·
  判定表固化快照 · 复用 `tests/differential/` 机制（CI 钉 `langgraph==1.2.11` 真实
  执行 · 本地缺席即 skip）。理由：原则 XI「可验证出口」的唯一自动化判据；B4F1 /
  B2F2 增量已两次验证该机制。
- **B**：只做单测（不与上游对跑）——违反原则 XI 的可验证出口，不推荐。

#### Q5. defer 边界的验收口径

`LastValueAfterFinish` 的名字里就有 AfterFinish——它的「可用」依赖 `finish()`
（上游 `BaseChannel` 协议的 finish 钩子）。freegraph 的 `finish()` 收官阶段归
**B7F1**（步 8）· 全局静默门 / `finished` 位 / 去告警归 **B28F1**（步 16）。

- **A（推荐）**：本增量验收 = **通道级**语义（`value` / `finished` 槽位 · 可用性
  判定 · 清除时机 · `MISSING` 哨兵——**逐字上游** · 单测可直接构造通道对象驱动，
  **不依赖**全局 finish 接线）；**全局 `finish()` 接线 / defer 静默门 / checkpoint
  `finished` 位 / 去告警明确登记 owner = B7F1 / B28F1**（spec 里写死归属，防
  「顺手实现」越界——B2F2 的「载体先行」先例同构）。
- **B**：本增量含 finish 接线——把 B7F1 的活拖进本批（边界越界 · 批次膨胀），
  不推荐。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B5F1 通道面扩容（增量）`；旧 `## 澄清与裁定` / 17 条裁定 / FR /
   SC / Key Entities / Out of Scope **保留**，但逐条标注哪些是历史、哪些被本增量
   替代（**不要留下两套互相矛盾的 MUST**）；
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 差分场景），至少覆盖：
   - `LastValueAfterFinish` 通道级语义逐条断言（finish 前不可用 / 可用后清除 /
     `tuple[Value, bool]` 形状 / `MISSING` 哨兵 · 上游锚点逐条标注）；
   - `NamedBarrierValue`（+AfterFinish）的具名值全收放行语义 + 与 B7F4 既有屏障的
     关系登记（按 Q2 裁定）；
   - 可选面按 Q1 裁定逐类断言（或登记为余量 + owner）；
   - `Overwrite` 的 binop 处理（若 Q1 纳入）：覆盖而非归约 · 上游 `binop.py:44` 同款；
   - **零依赖红线**：通道实现路径零 import 第三方（AST / `sys.modules` 门禁 ·
     与 B4F1 FR-106 同口径 · 依赖闭包空集恒绿）；
   - **既有冻结面不变**：`Channel` ABC 既有方法签名 · 三类既有通道行为逐字 ·
     `ChannelSpec` / `SchemaSpec` 字段只增不删 · `binary-criterion.md` §2/§3 权威表
     只增不改；
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / freechain 再说」；
   每条缺口给 **v1 owner**（本 feature / B7F1 / B28F1 / B29F1 / B27F1）；
4. **上游证据**：每条上游引用标注 `langgraph 1.2.11` + `路径:行号`（§3.8 已给
   2026-12-06 实测锚点；clarify 轮 MUST **重新核实**，不得沿用其他补丁版行号；
   行为断言 MUST 有实测支撑——原则 XI「上游锚点纪律」）；
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b5f1-channels/spec.md`（本轮落点）
   - `COMPAT.md`（B5F1 行状态 · 串行步 7 · 功能域 B 行「缺 `LastValueAfterFinish`」
     销账——**注意**：`finish()` / `checkpoint_ns` 两个缺口的 owner 是 B7F1，销账
     措辞不得越界）
   - `harness/verification/B5F1/acceptance.py` + `manual-verification.md`
     （**同批同步**——新通道断言 + 覆盖率基线处置 · 承接义务 ②）
   - `specs/b7f1-superstep-loop/`（finish 消费方的**承接注记**）· 下游 B28F1 /
     B29F1 / B27F1（尚未立项 ⇒ 「立项时核对承接」注记）
   - `src/freegraph/runtime/channel.py` / `mapping.py` / `superstep.py`（实现落点 ·
     登记给 tasks · 本轮不动）
   - `tests/`（单测 + 差分场景 + 零 import 门禁 + **既有冻结断言扫描清单**——
     承接义务 ①）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）；
7. **澄清完成后**：写回 `specs/b5f1-channels/spec.md`；重新校验
   `specs/b5f1-channels/checklists/requirements.md`（若存在）；在完成报告中列出
   「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B5F1 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 冲突的「现行」MUST；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：新通道逐条有 **v1 owner**；`finish()` / defer / `checkpoint_ns`
  的归属（B7F1 / B28F1）在 spec 中写死；**没有「留给 v2」的 runtime 项**；
- **零依赖红线不破**：与宪法 v1.7.0 / v1.17.0 一致（通道 = 纯标准库）；
- **承接义务三条已登记**：① 既有冻结断言扫描清单 ② acceptance.py 同批同步
  ③ 现行口径重读（门面 10 / 契约层 27 / runtime 23 / COMPAT 机读段 33 行）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B5F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B5F1 是 COMPAT §4.1 的**第 7 步**（前置 = 第 4 步 B2F1 ✅ 已交付，
  含 2026-12-04 增量）；**后继**：步 8 **B7F1**（`finish()` 收官 + defer 全局静默门）
  → 步 16 **B28F1**（defer 兑现 · 尚未立项）；可选通道的消费方 = B29F1（节点策略）/
  B27F1（子图）/ B8F2（stream v2）。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · 数据面 · IDE 边界；
  **注意旧定位已被 COMPAT v1 清单取代**）· `harness/docs/oss/python/langgraph/`
  官方文档（graph-api 等 · 通道语义的散文对照）· `COMPAT.md` 的 B5F1 / B7F1 / B28F1
  行 / 功能域 B 行 / 18 项覆盖表。
- **承接义务（2026-12-06 新增 · 生成后续 feature 提示词时必读——已固化在
  `harness/features/README.md` 状态注记）**：① 破冻结面的 feature MUST **同批扫描
  既有冻结断言**（B2F2 增量教训：20 文件 33 处变红需回填）；② MUST **同批同步对应
  `harness/verification/<feature>/acceptance.py`**（不挂 CI ⇒ 会腐烂）；③ 引用公开面
  时按**现行口径**重读（门面 10 / 契约层 27 / runtime 23 / 矩阵 33 行）。
- **B5F1 增量的既有承接**（已落 `specs/b5f1-channels/spec.md` 承接条款节 :1186）：
  B4F1 增量（2026-12-05）的「非 TypedDict schema 接受面」与本增量的通道层**正交**
  （schema 解析产通道规格 · 通道承载语义）⇒ 无需 schema 侧改动；`binary-criterion.md`
  判定表 §2（16 类）只增不改。
