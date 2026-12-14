# B27F1 · 子图（C26）—— 编译图作节点 · `checkpoint_ns` 贯穿 · 跨层中断 / resume · `xray` · `Send` 跨层载体

> **本文件是 `/speckit.specify` 的提示词初稿。** 执行 `/speckit.specify` 时，
> 把下方「提示词正文」整段作为特性描述传入。
>
> | 项 | 值 |
> |---|---|
> | feature ID | `B27F1` |
> | 所属 功能块 | B27（子图 · v1 圆满清单新增 · 立项书 §3.3「追加 B27 起」· **立项书 §5.2 无本行** ⇒ COMPAT v1 圆满清单 = 唯一权威 · 立项时补行） |
> | 架构层 | L2 执行内核（子图运行期本体 = 嵌套调度的等价物）+ L3 接线（`StateGraph.add_node` 接受编译产物 · 上游两形态）+ L4 持久化（`checkpoint_ns` 贯穿 saver 载荷 · B14F1 / B15F1 的 `ns` 载体余量）+ L1 契约（**C26 兑现** · `ExecutionInfo.checkpoint_ns` 常量 `""` ⇒ 真实值 · `get_state(subgraphs=)` 显式失败销账） |
> | 里程碑 | v1 圆满清单 · **COMPAT 串行步 22**（U3 · 前置步 8 **B7F1** ✅ + 步 9 **B14F1** ✅ + 步 10 **B15F1** ✅）· ⚠️ **关键路径终点**（最长链 7 步：`2 B1F1 → 4 B2F1 → 7 B5F1 → 8 B7F1 → 9 B14F1 → 10 B15F1 → 22 B27F1` · COMPAT :117） |
> | 前置依赖 | **B7F1**（✅ superstep + `checkpoint_ns` 维度余量登记）+ **B14F1 / B15F1**（✅ 十三法真实现 · `ns` 载体不销账项）+ 大量已交付承接面：B7F2（compile 面 · E-56b 注记）· B8F2（`stream(subgraphs=True)` 的 `(ns, 信封)` 二元元组**形状**已交付 · 本体余量）· B9F1（`Command.PARENT` 槽位 · 语义段②缺口）· B10F1（interrupt / resume 机制）· B11F1（`Send` 载体）· B15F1/B16F1（状态历史 / 时间旅行）· B22F1（`get_graph` 已交付 · `xray` 签名占位） |
> | 后继 | **步 23 B9F1**（`Command.PARENT` 兑现 · COMPAT :42/:148）· **B10F1 余量**（多中断 `resume` map by id · :43）· **B22F1 余量**（`xray` 渲染消费 · :50 · 边界见 Q3）· **B30F1**（async 子图变体）· **B25F1**（最终验收覆盖子图） |
> | 规模 | 建议 ~3,000–5,000 行（实现 / 测试 / 文档）· 6–10 人日（**建议值 · 立项核实**；子图 = 关键路径终点 + 四架构层联动，为 v1 剩余最大单体之一） |
> | 建议 short-name | `b27f1-subgraph` |
> | MVP 必需（★） | **不可砍** —— 发起者 v1 定义①「v1 对齐上游 LangGraph **全部 runtime 能力**，不允许留给 v2」的直接判据（子图 = 上游官方核心能力面 · `use-subgraphs.md`）；**关键路径终点**；解锁步 23 + B10F1/B22F1 余量；**C26 契约**（active 清单 C1–C24 + C26–C27 之一）兑现 |

---

## 提示词正文

### 0. 治理语境（发起者 v1.0 大圆满定义 · 本 feature 的定位镜头）

发起者对 freegraph v1.0「大圆满」的定义（原文要点）：

1. **runtime 能力是第一目标**（80% 价值）：v1 阶段就必须对齐上游 LangGraph 的
   **全部 runtime 能力**，不允许留给后续 v2；并且**永远跟踪**上游与同类图框架——
   若本项目完结，日后发现更优秀的 runtime 设计，应积极更新本项目。
2. **可视化能力三点**：① 图可导出 mermaid；② 运行时事件流数据可导出、能加载到
   第三方平台（例如 LangFuse）；③ 不亲自实现交互式调试 IDE，但必须留下可调用的
   钩子 / 接口 / SDK。一句话：**数据可导出、可被调用** = 圆满。

**B27F1 在其中的位置**：

- **定义①（runtime 第一目标）**：子图 = 上游官方 runtime 核心能力（「子图可以嵌套
  复用」· `harness/reports/图框架的行业定位.md` :54）；`checkpoint_ns` 是上游
  checkpoint 体系的**命名空间维度**（贯穿 config / checkpoint / saver）——没有它，
  跨层中断、`Command.PARENT`、`xray` 全部悬空。本 feature 是 **C26 契约**的兑现
  （active 清单 = C1–C24 + C26–C27 · `harness/reports/Q8-图运行时最小契约.md` §3.4.1）。
- **定义②（可视化三点）**：① `get_graph(xray=True)` 子图穿透 = mermaid **导出深度的
  加深**（报告 :74 · `use-graph-api.md:2316-2464`）；② `stream(subgraphs=True)` 的
  `ns` 从恒 `()` 变为**真实层级值** = 运行时事件流**分层可导出**到 LangFuse（B8F2
  已交付 `(ns, 四键信封)` 二元元组**形状** · 本体归本 feature）；③ 「编译图作节点」
  本身 = **可组合 SDK 面**（第三方 IDE / RPA 工具可把子图当节点编排 · 报告 :13
  「分发开发：子图接口被尊重时父图无需知道子图细节」）。
- ⚠️ 报告（`图框架的行业定位.md`）的旧定位（:92「仅签名兼容，无子图穿透 · X-06/C26」）
  是 **freegraph 现状快照**，已被 COMPAT v1 圆满清单取代（B27F1 = v1 步 22 · v2 已
  取消）——报告仅取分析框架。

### 1. 目标

交付上游子图运行期的**零依赖等价物** + 全部已登记承接面的兑现：

1. **子图作节点（上游两形态 · `use-subgraphs.md:30-39` 逐字照抄）**：
   ① **compiled subgraph 直接 `add_node`**（父子**共享状态键** ⇒ 子图直接读写父图
   同名通道 · 无需 wrapper）；② **节点内调用子图**（父子 schema **不同**或需变换 ⇒
   用户自写 wrapper 函数映射）——两形态的接受面 / 失败信号 MUST 与上游实证对齐。
2. **`checkpoint_ns` 贯穿**：config（`configurable.checkpoint_ns` /
   `CONFIG_KEY_CHECKPOINT_NS`）→ 调度 → checkpoint 载荷 → saver（B14F1 / B15F1 的
   `ns` 载体余量销账）；`recast_checkpoint_ns` 等等价物照抄。
3. **父↔子状态 schema 映射**：同名键直通 / 不同键 wrapper 两形态（上游答案 ⇒ 不问
   用户 · 原则 XI）；`input_schema` / `output_schema` 投影语义实证后照抄。
4. **跨层 `interrupt` / `resume`**：子图内中断向上冒泡 · `Command(resume=...)` 按
   ns 定向回投（B10F1 机制的子图层扩展 · 边界见 Q2）。
5. **`get_graph(xray=True)` 递归**：子图结构可穿透导出（数据面 · 渲染面归 B22F1
   既有能力 · 边界见 Q3）。
6. **`Send` 跨层载体**：fan-out `Send` 在子图命名空间内的传播（COMPAT :59「fan-out
   `Send` 的跨层传播 / `Send(Command.PARENT)`」· `Command.PARENT` 的**语义兑现**归
   步 23 B9F1 · 边界见 Q1）。
7. **checkpointer 继承语义**：上游 `compile(checkpointer=None)` 在子图内**继承父图
   saver**（`graph/state.py:1200` docstring「it may inherit the parent graph's
   checkpointer when used as a subgraph」）+ `checkpointer=True` = **继承旗标**
   （子图语境合法）⇒ 与 B7F2 增量已签判据（根图 `True` ⇒ `RuntimeError`）的
   **再读裁定**见 Q4；`main.py:1220` 区段的 `CONFIG_KEY_CHECKPOINTER` 递归传播实证。
8. **已签名判据的同批销账 / 再读**（拆分而不删）：
   - `ExecutionInfo.checkpoint_ns` 常量 `""` ⇒ **真实值**（B7F3 L-1 · COMPAT :38）；
   - `get_state(subgraphs=)` 显式失败 ⇒ **真实行为**（B15F1 + B27F1 · CompiledGraph
     机读行「仍为显式失败」余量）；
   - `stream(subgraphs=True)` 的 `ns` 恒 `()` ⇒ 真实层级（B8F2 余量「子图运行期
     本体 → B27F1」）；
   - B7F2 E-56b 注记（上游 `True`+覆盖的子图路径 `KeyError('checkpoint_ns')` 不复制
     · owner B27F1）⇒ 子图落地后**复核**：`checkpoint_ns` 载体就位后该路径是否
     自然打通（Q4）；
   - B14F1 / B15F1 / B16F1 / B7F3 spec 的「当前限制与判据生效条件」表（L-1 等）
     同批核对销账。

### 2. 现状与承接核对清单（立项时逐条核对 · 宪法 v1.8.0 承接通则）

| # | 来源 | 登记内容 |
|---|---|---|
| 1 | COMPAT :59（B27F1 行） | 关键内容全集：`checkpoint_ns` 贯穿 config / checkpoint / saver；父↔子状态 schema 映射；子图作为节点；跨层 `interrupt` / `resume`；`get_graph(xray=True)` 递归；`Command.PARENT` 传播；**fan-out `Send` 的跨层传播 / `Send(Command.PARENT)`** |
| 2 | COMPAT :107（步 22） | 子图作为节点；`checkpoint_ns`；跨层中断；`xray`（前置 = 步 8,9,10 ✅） |
| 3 | COMPAT :117 / :148 | 关键路径终点；下游 = B9F1（`PARENT`）· B10F1（跨层）· B22F1（`xray`） |
| 4 | COMPAT :36（B7F1 行） | `checkpoint_ns` 维度（**仍缺** · owner 登记 B7F1 · 依赖 B27F1 · 步 22）⇒ 调度侧消费面核对 |
| 5 | COMPAT :37（B7F2 行 · 2026-12-14 已签） | 上游 `True`+覆盖的子图路径 `KeyError('checkpoint_ns')`（`main.py:2807-2809` · E-56b）不复制 · **owner B27F1** ⇒ Q4 再读 |
| 6 | COMPAT :38（B7F3 行） | `ExecutionInfo.checkpoint_ns` 常量 → **B27F1**（L-1） |
| 7 | COMPAT :40（B8F2 行） | `subgraphs=True` v1 = `(ns, 四键信封)` 二元元组（root `ns=()`）· **子图运行期本体 → B27F1** |
| 8 | COMPAT :42-43（B9F1 / B10F1 行） | `Command.PARENT` 兑现（依赖 B27F1 · 步 23）；子图跨层中断传播（依赖 B27F1）；多中断 `resume` map（by id）⇒ Q1 / Q2 边界 |
| 9 | COMPAT :46-47（B14F1 / B15F1 行） | `ns` 载体 → **B27F1**（不销账）；DeltaChannel 写侧时机 → B7F1 余量 / B27F1 |
| 10 | COMPAT :50（B22F1 行） | `xray` 子图穿透（依赖 B27F1）⇒ Q3 边界 |
| 11 | COMPAT :164（`Command` 机读行） | 语义段②：子图下 `graph=PARENT` = 上游真能力 · 本版无子图 = **能力缺口**（C26 · B27F1（v1）） |
| 12 | COMPAT :179（`CompiledGraph` 机读行） | `get_state(subgraphs=)` 仍为显式失败（→ B15F1 + **B27F1**） |
| 13 | `harness/features/README.md` :128 / :140 / :181 / :197 | B27F1 承接登记四处（DeltaChannel 潜在消费方 · `checkpoint_ns` 载体 · L-1 生效 · L-1/L-3/L-4 生效） |
| 14 | B16F1 / B14F1 / B7F3 spec 的 L 表 | 「当前限制与判据生效条件」⇒ 同批核对销账 |

### 3. 上游锚点候选（`langgraph 1.2.11` · ⚠️ specify 轮 MUST 逐条重核 · 不得沿用）

| 语义点 | 候选锚点（重核后写入 spec） |
|---|---|
| 子图作节点（compiled graph 进 `add_node`） | `langgraph/graph/state.py`（`add_node` 对 `Pregel` 实例的分支 · `attach_node`） |
| 两形态通信（wrapper vs 直接作节点） | `harness/docs/oss/python/langgraph/use-subgraphs.md:30-39`（表格式答案）+ 上游源码对应实现 |
| checkpointer 继承（`None` 子图继承 / `True` 旗标） | `graph/state.py:1200-1204`（compile docstring）· `pregel/main.py:1220` 区段（`CONFIG_KEY_CHECKPOINTER: recurse`）· `:1397-1412`（`patch_configurable` 传播）· `:2807-2809`（`True` ⇒ `checkpoint_ns` 子图路径 · E-56b） |
| `checkpoint_ns` 载体 | `langgraph/_internal/_constants.py`（`CONFIG_KEY_CHECKPOINT_NS`）· `recast_checkpoint_ns` · checkpoint / saver 载荷的 `checkpoint_ns` 字段（B14F1/B15F1 已对照过的 `checkpoint/base` 区段） |
| 跨层中断 / resume | `langgraph/pregel/_loop.py:910-919`（B10F1 行锚点 · 重核）· 中断按 ns 冒泡 / 定向回投的实现点 |
| `Command.PARENT` | `graph/state.py:1464,1761` · `pregel/_io.py:58`（COMPAT :42 锚点 · 重核）· `ParentCommand` 失败路径（B9F1 机读行语义段①） |
| `xray` 递归导出 | `pregel/main.py:845-871`（`get_graph(xray=)` · `get_subgraphs`）· `use-graph-api.md:2316-2464` |
| `Send` 跨层 | `Send` 在子图命名空间的构造 / 传播（B11F1 载体 + 上游 fan-out 子图行为实证） |
| `stream(subgraphs=True)` ns 真实值 | B8F2 已交付形状（`(ns, 信封)` 元组）⇒ 本体落库后 ns 来源实证 |

### 4. 硬性约束（继承仓库现行纪律 · 逐条 MUST）

- **零依赖红线**：子图运行期 / ns 载体 / saver 载荷零第三方 import（宪法 v1.7.0 /
  v1.17.0 · 「缺组件不 pip」）；`dependencies = []` 不变。
- **层纪律**：L2 → L1 合法；L3 → L1/L2 合法；**L3 内部禁横向 import**（G25 · 层注册表
  冻结 ⇒ 新增源文件须核对注册表或落既有文件）；新文件带署名头（G5/G20/G30）。
- **上游优先（原则 XI）**：两形态 / 继承语义 / ns 命名 / `PARENT` 行为一律**逐字照抄**
  （含怪癖）；上游无答案处 = 必须自研区四类 ⇒ 偏离登记 + 追认。
- **拆分而不删 + 判据不弱于原判据（宪法 v1.14.0）**：本 feature 会触碰大量**已签署**
  口径（B7F2 增量追认包 · B8F2 追认包 · B14F1/B15F1/B16F1 的 L 表 · `Command` /
  `CompiledGraph` / `ExecutionInfo` 机读行）⇒ 每处翻转 = 「历史注记保留 + 新判据
  更强或等价」+ 同批扫描冻结断言（承接义务①）+ acceptance 同批同步（承接义务②）。
- **追认纪律（v1.18.x）**：一个 feature 一次签署 · 处数 > 1 逐条列明 · 落
  `harness/verification/B27F1/manual-verification.md` · 未追认前 MUST NOT 合入。
- **差分编号**：新独立 parity 文件内**文件局部编号 D-01…**（B31F1 / B33F1 / B7F2
  注入差分先例）；实现轮全仓碰撞扫描留档。
- **只读基准**：`harness/demo/target.py` 零改动（G29）；`graph_core.py` 若需子图用例
  ⇒ 新增用例组（不改既有 A/B 组判据）。
- **COMPAT 销账口径**：完成后更新 B27F1 行（:59）+ 步 22（:107）+ 依赖边（:148 下游
  三行）+ 功能域行 + 相关机读行（`Command` 语义段② / `CompiledGraph`
  `get_state(subgraphs=)` / `ExecutionInfo.checkpoint_ns`）；**步 23 B9F1 的
  `Command.PARENT` 兑现不得在本步重复销账**（Q1 裁定后措辞写死）；B8F2 / B22F1 /
  B10F1 余量行的销账措辞 MUST 与 Q1–Q3 裁定一致。

### 5. 决策点候选（≤5 · 以下为 COMPAT 内部张力 / 已签判据再读项 · specify/clarify 轮拍板）

- **Q1（`Command.PARENT` 边界 · COMPAT 内部张力 · MUST 问）**：:59 B27F1 行含
  「`Command.PARENT` 传播」，但 :42 B9F1 行 = 「`Command.PARENT` 兑现（依赖 B27F1）」
  且**步 23 单列 B9F1**；步 22 行（:107）**未列** PARENT。
  **推荐**：**B27F1 只交付运行期载体**（ns 层级 + 父图寻址能力就位 ⇒ 子图语境下
  `PARENT` 槽位**不再**是「无子图能力缺口」）；**`Command.PARENT` 语义兑现与验收 =
  步 23 B9F1**（与 :42 / 串行计划一致）；:59 的「传播」措辞在销账时重读为「载体级
  传播通道」。理由：避免与步 23 重复销账 + 串行计划是唯一权威。
- **Q2（跨层中断 / resume 边界 · MUST 问）**：:59 与步 22 行都含「跨层中断」，而 :43
  B10F1 余量行也写「子图跨层中断传播（依赖 B27F1）」。
  **推荐**：**机制本体 = B27F1**（ns 定向的 interrupt 冒泡 / resume 回投）；B10F1 余量
  中**与子图正交**的部分（多中断 `resume` map by id）不随本 feature 销账；:43 行措辞
  在销账时重读为「依赖登记」而非「余量移交」。理由：步 22 行是本步范围的第一权威。
- **Q3（`xray` 边界 · MUST 问）**：:59 / 步 22 行含 `xray`，而 :50 B22F1 余量行 =
  「`xray` 子图穿透（依赖 B27F1）」。
  **推荐**：**B27F1 交付递归数据面**（子图结构载体 + `get_subgraphs` 等价物 ⇒
  `get_graph(xray=True)` 能看到子图节点/边）；**渲染 / 样式 / PNG 消费面 = B22F1 /
  B23F1 既有能力**（零改动或仅消费核对）。理由：B22F1/B23F1 已交付渲染面，本 feature
  只补「结构从哪来」。
- **Q4（checkpointer 继承 + 已签判据再读 · MUST 问）**：子图落地后，
  `compile(checkpointer=True)` 在**子图语境**是合法继承旗标（上游逐字），而 B7F2
  增量（2026-12-14 · **已签署**）钉死了「根图 `True` ⇒ `RuntimeError`」；另 E-56b
  的 `KeyError('checkpoint_ns')` 注记 owner = 本 feature。
  **推荐**：**根图判据一字不改**（D-02 判词保持 · 上游同款）；子图内 `None` 继承 /
  `True` 旗标 = **上游逐字照抄**（实证 `main.py:1220` / `:1397-1412` / `:2807-2809`）；
  E-56b 路径在 ns 载体就位后**复核**：若上游同款行为自然成立 ⇒ 按上游落地并回溯
  B7F2 注记（拆分而不删）；若 freegraph 分层接缝导致形态差异 ⇒ 偏离登记。理由：
  已签判据的再读 MUST 走「上游实证 + 追认」，不得静默翻转。
- **Q5（规模切分 · 项目管理类可代决）**：本 feature 体量 = v1 剩余最大之一。
  **推荐**：**单 feature 全量交付**（C26 契约完整性优先 · 拆分会制造中间态冻结面）；
  若发起者要求更小增量 ⇒ 按「载体（ns + 作节点）→ 跨层（中断/resume）→ 导出
  （xray/Send）」三段切分，每段独立可验收（owner / 措辞不留 v2）。

### 6. 先读这些文件（按顺序）

1. `COMPAT.md`：**B27F1 行**（:59）· **步 22**（:107）· 关键路径（:117）· 依赖边
   （:148）· B7F1/B7F2/B7F3/B8F2/B9F1/B10F1/B14F1/B15F1/B22F1 行（:36-:50）·
   `Command` / `CompiledGraph` / `ExecutionInfo` 机读行（:164/:179/:198）·
   `## v1 圆满清单` 设计决定（v2 取消 / runtime 第一目标 / 可视化三点 / 缺组件不 pip）
2. `.specify/memory/constitution.md`（原则 I / II / V / VII / VIII / X / **XI 上游优先
   含怪癖** / **XII 最优设计** · v1.7.0 / v1.8.0 / v1.11.0 / v1.12.0 / v1.14.0 / v1.18.x）
3. `harness/reports/Q8-图运行时最小契约.md` §3.4.1（**C26 契约**定义与 active 清单）
4. `harness/reports/图框架的行业定位.md`（:54 可组合性 / :74 xray / :92 现状快照 /
   :219-220 文档锚点 —— ⚠️ 旧定位已被 COMPAT v1 清单取代 · 仅取分析框架）
5. `harness/docs/oss/python/langgraph/use-subgraphs.md`（:30-39 两形态表）+
   `use-graph-api.md:2316-2464`（`xray`）
6. `specs/b7f2-compile/spec.md` 增量节（E-56b 注记 · Q4 输入）+
   `specs/b8f2-stream-modes/`（subgraphs 元组形状）+ `specs/b16f1-update-state-time-travel/spec.md`
   （L-1…L-4 表）+ `specs/b14f1-checkpointer-memory-saver/spec.md` /
   `specs/b15f1-sqlite-saver-state-history/spec.md`（`ns` 载体余量行）
7. `specs/b9f1-command-primitive/` + `specs/b10f1-interrupt-resume/` +
   `specs/b11f1-send-fanout/`（PARENT 槽位 / interrupt·resume 机制 / Send 载体的既有判据）
8. `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md`（层注册表 · 新文件核对）
9. 上游源码（`langgraph 1.2.11` · §3 锚点全部重核）

### 7. 使用备注

- **执行 `/speckit.specify` 时**：把「提示词正文」整段作为特性描述传入；并把
  `.specify/feature.json` 的 `feature_directory` 切换为 `specs/b27f1-subgraph`
  （确保前置脚本定位到新 feature）。
- 上游行号 **MUST 在 specify 轮重新核实**（本提示词锚点 = 2026-12-14 仓库现状 +
  COMPAT 既有取证 · 不得沿用为 spec 判据）。
- 本 feature 触碰的**已签署口径最多**（Q4 + 承接清单 14 条）⇒ clarify 轮 MUST 把
  「哪些已签判据再读 / 哪些余量销账 / 哪些措辞重读」逐条列成裁定表，plan 不得再翻。
- 串行位置：步 22 · **后继 = 步 23 B9F1**（`Command.PARENT` 兑现）；B27F1 是
  **关键路径终点** ⇒ 完成后 v1 剩余项全部进入「余量 / 并行」状态（B28F1 系已交付 ·
  B30F1 async · B34F1 SDK · B25F1 终验）。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 / 数据面 / IDE 边界；
  **旧定位已被 COMPAT v1 清单取代**）· `harness/docs/oss/python/langgraph/` 官方文档
  （`use-subgraphs.md` / `use-graph-api.md` / `checkpoint*.md` 对照）。