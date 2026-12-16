# Feature Specification: B27F1 · 子图（C26）—— 编译图作节点 · `checkpoint_ns` 贯穿 · 跨层中断 / resume · `xray` · `Send` 跨层载体

**Feature Branch**: `b27f1-subgraph`（无 before_specify 钩子 · `.specify/extensions.yml` 未注册 ⇒ 未创建分支）

**Created**: 2026-12-14

**Status**: Ready for implement（上游锚点已 specify 轮重核 + 补充探针实跑 · Q1–Q4 + Q6 发起者已确认 2026-12-14 = 全部选项 A · 裁定表冻结 · analyze 轮 2026-12-14 七项发现全部修复（X1/C1/C2/C3/C4/C5/T1）· **analyze 轮二 2026-12-15：十二项发现（HIGH 2 / MEDIUM 6 / LOW 4）已全部修复——C1 `.subgraphs` 悬空承接 = 发起者裁定 Q7 选项 A · C2 真实模型轮处置登记（门禁 5 · B29F1 同款口径）· F1/F2/F4 锚点订正 · F3/F5 任务归属补全 · A1/I1/D1–D3 口径对齐** · 可进入 `/speckit.implement`）

**Input**: User description: "B27F1 · 子图（C26）—— 交付上游子图运行期的零依赖等价物 + 全部已登记承接面的兑现：① 子图作节点两形态（compiled subgraph 直接 `add_node` · 父子共享状态键直通 / 节点内调用子图 · 不同 schema 用户自写 wrapper）；② `checkpoint_ns` 贯穿 config → 调度 → checkpoint 载荷 → saver（B14F1 / B15F1 的 `ns` 载体余量销账 · `recast_checkpoint_ns` 等等价物照抄）；③ 父↔子状态 schema 映射（`input_schema` / `output_schema` 投影语义实证后照抄）；④ 跨层 `interrupt` / `resume`（子图内中断向上冒泡 · `Command(resume=...)` 按 ns 定向回投）；⑤ `get_graph(xray=True)` 递归数据面；⑥ `Send` 跨层载体（fan-out 在子图命名空间内的传播 · `Command.PARENT` 语义兑现归步 23 B9F1）；⑦ checkpointer 继承语义（`None` 继承父图 saver / `True` 继承旗标 · 与 B7F2 已签判据的再读裁定 Q4）；⑧ 已签名判据同批销账 / 再读（`ExecutionInfo.checkpoint_ns` / `get_state(subgraphs=)` / `stream(subgraphs=True)` ns / E-56b / L 表）。COMPAT 串行步 22 · U3 · 关键路径终点（最长链 7 步）· C26 契约兑现 · v1 圆满清单。"（全文 = `/speckit.specify` 提示词初稿 B27F1 · 本文件即其规格化落地）

## Clarifications

### Session 2026-12-14（specify 轮 · 提问通道已开启）

本 feature 触碰的**已签署口径最多**（承接清单 14 条 + Q4 已签判据再读；**analyze 轮二
2026-12-15 增补 #15 ⇒ 现 15 条** · C1/Q7）⇒ 按立项要求把
「哪些已签判据再读 / 哪些余量销账 / 哪些措辞重读」逐条列成**裁定表**如下 ·
**plan 不得再翻**。Q1–Q4 为立项初稿标注的 **MUST 问** 项 ⇒ 已于本轮经提问通道提交
发起者，**2026-12-14 全部确认 = 选项 A（即推荐裁定）**；Q5 为项目管理类**可代决** ⇒
按推荐（单 feature 全量交付）执行 · 发起者未推翻；**Q6（补充裁定 · DeltaChannel 写侧
归属 · 来源 = 承接清单 #9 的双 owner 悬置）** 同轮经提问通道提交 · **已确认 = 选项 A
（归 B27F1）**。

| # | 决策点 | COMPAT 内部张力 / 再读对象 | 推荐裁定（本轮提问选项） | 状态 |
|---|---|---|---|---|
| Q1 | `Command.PARENT` 边界 | :59 B27F1 行含「`Command.PARENT` 传播」vs :42 B9F1 行 =「`Command.PARENT` 兑现（依赖 B27F1）」且步 23 单列；:107 步 22 行**未列** PARENT | **B27F1 只交付运行期载体**（ns 层级 + 父图寻址能力就位 ⇒ 子图语境下 `PARENT` 槽位不再是「无子图能力缺口」）；**语义兑现与验收 = 步 23 B9F1**（与 :42 / 串行计划一致）；:59「传播」措辞销账时重读为「**载体级传播通道**」 | ✅ 已确认（2026-12-14 · A） |
| Q2 | 跨层中断 / resume 边界 | :59 与步 22 行都含「跨层中断」· :43 B10F1 余量行也写「子图跨层中断传播（依赖 B27F1）」 | **机制本体 = B27F1**（ns 定向的 interrupt 冒泡 / resume 回投）；B10F1 余量中**与子图正交**的部分（多中断 `resume` map by id）**不随本 feature 销账**；:43 行措辞销账时重读为「依赖登记」而非「余量移交」 | ✅ 已确认（2026-12-14 · A） |
| Q3 | `xray` 边界 | :59 / 步 22 行含 `xray` · :50 B22F1 余量行 =「`xray` 子图穿透（依赖 B27F1）」 | **B27F1 交付递归数据面**（子图结构载体 + `get_subgraphs` 等价物 ⇒ `get_graph(xray=True)` 能看到子图节点/边）；**渲染 / 样式 / PNG 消费面 = B22F1 / B23F1 既有能力**（零改动或仅消费核对） | ✅ 已确认（2026-12-14 · A） |
| Q4 | checkpointer 继承 + 已签判据再读 | 子图语境 `compile(checkpointer=True)` = 合法继承旗标（上游逐字）vs B7F2 增量（2026-12-14 **已签署**）钉死「根图 `True` ⇒ `RuntimeError`」；另 E-56b 注记（`KeyError('checkpoint_ns')` 不复制）owner = 本 feature | **根图判据一字不改**（B7F2 D-02 判词保持 · 上游同款）；子图内 `None` 继承 / `True` 旗标 = **上游逐字照抄**（实证 `main.py:1220` / `:1397-1412` / `:2807-2809`）；E-56b 路径在 ns 载体就位后**复核**：上游同款行为自然成立 ⇒ 按上游落地并回溯 B7F2 注记（拆分而不删）；freegraph 分层接缝导致形态差异 ⇒ 偏离登记 | ✅ 已确认（2026-12-14 · A） |
| Q5 | 规模切分 | 本 feature 体量 = v1 剩余最大单体之一（建议 ~3,000–5,000 行 · 6–10 人日） | **单 feature 全量交付**（C26 契约完整性优先 · 拆分会制造中间态冻结面）；若发起者要求更小增量 ⇒ 按「载体（ns + 作节点）→ 跨层（中断/resume）→ 导出（xray/Send）」三段切分 · 每段独立可验收（owner / 措辞不留 v2） | ✅ 代决维持（发起者未推翻） |
| Q6 | DeltaChannel 写侧归属（补充裁定） | COMPAT :46-47 与 b14f1 spec 增量裁定（Q2 / 第二轮 Q1）登记**双 owner**「B7F1 余量 / B27F1」（跨层缺口 I-1 / I-10）vs `harness/features/README.md`:197 **单手指名**「B27F1（`ns` 载体 + DeltaChannel 写侧 · 步 22 ⇒ L-1/L-3/L-4 生效）」；B7F1 已交付且其余量节未认领此项（「B7F1 余量」引用悬空） | **归 B27F1 本步**（与 README :197 口径一致；B27F1 = B30F1（async 仅镜像变体）前最后一个 runtime 步；v1 全部销账纪律 ⇒ 否则 delta 写侧永不接线）⇒ 写侧三件（双触发 blob + 通道识别 blob + scheduler 账本键写侧）入本步范围（FR-029 · I-1 / I-10 销账）；COMPAT :46-47 措辞销账时重读为「owner = B27F1」（拆分而不删） | ✅ 已确认（2026-12-14 · A） |
| Q7 | `.subgraphs` 悬空承接处置（analyze 轮二 2026-12-15 补充 · 发现编号 C1） | COMPAT :199（`GraphRunStream` 机读行）与 `contracts/run_stream.py:21/66/123` 登记 `.subgraphs` 恒空「**B27F1 承接**子图本体 · MUST NOT 伪造」（上游对位 = 真实能力 `stream/run_stream.py:65` `StreamChannel[SubgraphRunStream]`），但本 feature spec/plan/tasks/research/提示词初稿**五处零提及** ⇒ 承接清单漏登记 · 悬空风险（Q6 同构 · 违 v1.6.0「承接项不得无期限悬空」红线） | **选项 A（推荐 · 发起者已确认）**：v3 投影面**不随本步承接** —— 恒空 = 能力边界（与 `.messages` 恒空 FR-018 / `.extensions` 恒空同类 · R-1 wrapper 路线不天然产出 `SubgraphRunStream` 句柄 · C26 契约文本不含此项）⇒ ① COMPAT :199 + run_stream.py 三处注释**措辞重读**入销账批（拆分而不删）② **具名承接方 = B8F2 后续增量（sync v3 StreamMux）**（与 COMPAT :37 transformers 消费面同一登记 owner · 立项时登记 · SqliteStore / DD-22「owner = 后续增量」同款纪律）③ 承接裁定表按**第 15 条**记录三态。**范围零扩张** | ✅ 已确认（2026-12-15 · A） |

> **裁定落地纪律**：Q1–Q4 + Q6 已确认（2026-12-14 · 全部 A）· **Q7 已确认（2026-12-15 · A ·
> analyze 轮二补充）** ⇒ 本表 = **冻结裁定表**
> （plan / tasks 只消费 · 不得再翻）；
> 每处 COMPAT 销账措辞 MUST 与 Q1–Q4 / Q6–Q7 裁定一致（FR-023）；本 feature 的追认 = **一次签署 ·
> 处数 > 1 逐条列明**（v1.18.x 计数口径 · 落 `harness/verification/B27F1/manual-verification.md`）。

### 上游锚点重核记录（specify 轮 · 2026-12-14 · `langgraph 1.2.11`）

按立项要求「上游行号 MUST 在 specify 轮重新核实 · 不得沿用」⇒ 全部候选锚点已对**本地
user-site 实装**（`/home/ctyun/.local/lib/python3.12/site-packages/langgraph` · `pip show
langgraph` = 1.2.11）逐条重核。结果：✅ = 原锚点成立；✏️ = 订正（订正只增不改 · 拆分而不删）。

| 候选锚点（初稿） | 重核结果（2026-12-14） |
|---|---|
| `graph/state.py` add_node 对 `Pregel` 实例的分支 · `attach_node` | ✏️ **无 `attach_node` 符号**；机制 = `CompiledStateGraph` 即 `Pregel` 子类（`graph/state.py:1404-1406`）+ `PregelNode.subgraphs` 绑定（`pregel/_read.py:150` 字段 · `:187-199` 绑定时 `find_subgraph_pregel(bound)` ⇒ `subgraphs=[subgraph]`） |
| `use-subgraphs.md:30-39` 两形态表 | ✏️ 表实际在 **:34-37**（:34 表头 · :36 wrapper 形态 · :37 直接作节点形态）；形态小节 = :39（Call a subgraph inside a node）/ :225（Add a subgraph as a node） |
| `graph/state.py:1200-1204` compile docstring | ✅ :1200 = "If `None`, it may inherit the parent graph's checkpointer when used as a subgraph." |
| `pregel/main.py:1220` 区段 `CONFIG_KEY_CHECKPOINTER: recurse` | ✅ :1220（另有 :1343 同款实例 · `get_state` 递归路径） |
| `pregel/main.py:1397-1412` patch_configurable 传播 | ✅ :1397（读 `self.checkpointer`）· :1406（`CONFIG_KEY_CHECKPOINT_NS not in config[CONF]` 条件）· :1412（`patch_configurable(config, {CONFIG_KEY_CHECKPOINTER: checkpointer})`）；:1441-1456 / :1491-1506 同款 |
| `pregel/main.py:2807-2809` E-56b（`True` ⇒ `checkpoint_ns` 子图路径） | ✅ :2807 `if self.checkpointer is True:` → :2808 `ns = cast(str, config[CONF][CONFIG_KEY_CHECKPOINT_NS])`（**键缺席 ⇒ 此处 `KeyError('checkpoint_ns')`**）→ :2809 `recast_checkpoint_ns(ns)` |
| `_internal/_constants.py` `CONFIG_KEY_CHECKPOINT_NS` | ✅ `_internal/_constants.py:58` = `sys.intern("checkpoint_ns")`；分隔符 `NS_SEP = "|"`（:87）· `NS_END = ":"`（:89） |
| `recast_checkpoint_ns` | ✏️ 定义位 = `_internal/_config.py:38-50`（docstring "Remove task IDs from checkpoint namespace" · 按 `NS_SEP`/`NS_END` 剔除 task-id 段）；消费位 `pregel/main.py:63,1408,1422,1452,1466,1502,1555` · `pregel/_retry.py:22,622,757` |
| `pregel/_loop.py:910-919`（B10F1 行锚点） | ✅ 区段 :903-920 = `Command(resume)` 处理：无 checkpointer ⇒ `RuntimeError("Cannot use Command(resume=...) without checkpointer")`（:905-908）；resume map 按 xxh3-128 id 判定（:910-914 · `CONFIG_KEY_RESUME_MAP`）；多 pending interrupt 未带 id ⇒ `RuntimeError`（:916-920） |
| `graph/state.py:1464,1761`（`Command.PARENT`） | ✅ :1464 = 输出 mapper 的 PARENT 分支（`return None` · PARENT 命令不写本图输出键）；**:1761 = 节点返回 `Command(graph=PARENT)` ⇒ `raise ParentCommand(command)`**（冒泡机制核心） |
| `pregel/_io.py:58` | ✅ `map_command`：`if cmd.graph == Command.PARENT: raise InvalidUpdateError("There is no parent graph")`（:58-59 · **图输入侧**无父图失败路径）；`ParentCommand` 定义 = `errors.py:129`（⊂ `GraphBubbleUp` :50 · 家族 :54 `GraphDrained` / :102 `GraphInterrupt`） |
| `pregel/main.py:845-871`（`get_graph(xray=)` · `get_subgraphs`） | ✅ :845 def · :846 `xray: int \| bool = False` · :850-857 递归（`xray - 1` · `isinstance(xray, bool) or xray <= 0` ⇒ 原样透传 —— plan 轮实测 P-xray：`True` / 负 int = 不限深 · `0` = falsy 不穿透）· :859-870 `draw_graph(…, subgraphs=)`；`get_subgraphs(namespace=, recurse=)` = :1076-1113（:1096 `node.subgraphs[0]`） |
| `use-graph-api.md:2316-2464`（`xray`） | ✏️ 可视化节确起于 :2316（"## Visualize your graph"）✅ 但**该文档副本无 "xray" 字面**（grep 0 命中）⇒ `xray` 语义锚点 = 源码 `pregel/main.py:845-871` + C13 证据 `harness/demo/target.py:144`（`agent.get_graph(xray=True)`）；:2316 节保留为可视化面**文档锚点** |
| B8F2 `(ns, 四键信封)` 二元元组形状 | ✅ COMPAT :40 已登记（root `ns=()` · 单/多模式统一）⇒ 形状已冻结 · **ns 真实值本体**归本 feature |
| ns 运行时装配 | ✅（补充取证）`pregel/_algo.py:549,746,922,1092,1140,1233`（`parent_ns` 读取 + `task_checkpoint_ns` 注入）· `pregel/main.py:1203-1207`（`task_ns = f"{task.name}{NS_END}{task.id}"` · 有父 ns 则 `f"{parent_ns}{NS_SEP}{task_ns}"` · `get_state` 路径同款装配） |

> ⚠️ **行为断言 MUST 有实测支撑**（宪法原则 XI · 只读源码不足以支撑行为断言）⇒ 上表只钉
> **结构锚点**；行为级判词（通道打通方向 / ns 冒泡时序 / 复用安全 / 递归计数等）由实现轮
> `tests/differential/` 差分探针冻结（上游缺席即 skip · B5F2 纪律 · specify 轮补充探针
> 初证见下节）。

### Specify 轮补充探针（2026-12-14 · 上游 `langgraph 1.2.11` 实跑 · 行为对位初证）

按原则 XI「行为断言 MUST 有实测支撑」纪律 · specify 轮对上游实装跑了最小嵌套图探针
（场景可由本表描述复现 · 正式判词仍以实现轮 `tests/differential/` 差分用例为准 ·
本表 = 初证 · B28F1「specify 轮探针直接裁决」先例同款）：

| # | 探针 | 上游实测结果（2026-12-14 实跑） | 对本 spec 的意义 |
|---|---|---|---|
| E-a | `stream(subgraphs=True)` 双层 / 三层图 | 子层事件 ns = **一元元组** `('child:<task-uuid>',)`；三层 = `('mid:<uuid>', 'inner:<uuid>')`（**每层一个元素** · 元素 = `nodeName:taskId`）；根层 ns = `()` | **B8F2 已冻结形状（root `ns=()`）与上游同构** ⇒ FR-009「形状零破」与「ns 真实值」零张力 |
| E-b | saver / config 侧 ns 形态（同 E-a 运行） | 根 ns = **`''`（空字符串）**；单层 = `'child:<uuid>'`；三层 = `'mid:<uuid>\|inner:<uuid>'`（`NS_SEP="\|"` 连接） | config/saver 侧 ns = **字符串** · stream 侧 = **元组** ⇒ **上游双表征并存**（怪癖 · FR-005 / FR-009 MUST 各自逐字照抄 · MUST NOT 统一化） |
| E-c | 子图 `compile()` 无 checkpointer + 父图挂 saver | 子层 checkpoint（`ns='child:<uuid>'`）落入**父图 saver** | FR-019 继承语义上游行为**实测成立** |
| E-d | `get_state(cfg, subgraphs=True)` | 正常返回 `StateSnapshot`（完成态 `next=()` · tasks 空） | FR-010「显式失败 ⇒ 真实行为」对位成立（空态语义实测） |
| E-e | freegraph 现状显式失败守卫面盘点（源码核对） | `runtime/_state_read.py:57-59` + `runtime/superstep.py:3095-3098`（`checkpoint_ns` 非空 ⇒ `ValueError("checkpoint_ns is not supported in v1 (no subgraphs)")`）· `runtime/superstep.py:1700-1703`（`checkpoint_ns=""` 常量 · L-1）· `_stategraph.py:1401-1403`（`get_state(subgraphs=)` ⇒ `NotImplementedError`）· `_stategraph.py:1105-1136`（穿透管道 · root `ns=()`） | = FR-008 / FR-009 / FR-010 的**销账对位面** ⇒ 全部纳入冻结断言扫描（实测化 · 绿基线 → 变红清单 · v1.11.0） |

### 承接核对清单（15 条 · 原 14 + analyze 轮二 2026-12-15 增补 #15 · 宪法 v1.8.0 承接通则 · 立项/实现轮逐条核对）

| # | 来源 | 登记内容 | 本 spec 落点 |
|---|---|---|---|
| 1 | COMPAT :59（B27F1 行） | 关键内容全集：`checkpoint_ns` 贯穿 config / checkpoint / saver；父↔子状态 schema 映射；子图作为节点；跨层 `interrupt` / `resume`；`get_graph(xray=True)` 递归；`Command.PARENT` 传播；**fan-out `Send` 的跨层传播 / `Send(Command.PARENT)`** | FR-001…FR-021 · Q1 裁定约束 :59「传播」措辞 |
| 2 | COMPAT :107（步 22） | 子图作为节点；`checkpoint_ns`；跨层中断；`xray`（前置 = 步 8,9,10 ✅） | 本 feature 范围第一权威（US1–US7） |
| 3 | COMPAT :117 / :148 | 关键路径终点；下游 = B9F1（`PARENT`）· B10F1（跨层）· B22F1（`xray`） | FR-023 销账批 · SC-010 |
| 4 | COMPAT :36（B7F1 行） | `checkpoint_ns` 维度（**仍缺** · owner 登记 B7F1 · 依赖 B27F1 · 步 22）⇒ 调度侧消费面核对 | FR-005 / FR-006 · 销账措辞不得越界 |
| 5 | COMPAT :37（B7F2 行 · 2026-12-14 已签） | 上游 `True`+覆盖的子图路径 `KeyError('checkpoint_ns')`（`main.py:2807-2809` · E-56b）不复制 · **owner B27F1** ⇒ Q4 再读 | FR-020 / FR-021 · 偏离登记 X-01（预留） |
| 6 | COMPAT :38（B7F3 行） | `ExecutionInfo.checkpoint_ns` 常量 → **B27F1**（L-1） | FR-008 · SC 同批 |
| 7 | COMPAT :40（B8F2 行） | `subgraphs=True` v1 = `(ns, 四键信封)` 二元元组（root `ns=()`）· **子图运行期本体 → B27F1** | FR-009 · 形状零破 |
| 8 | COMPAT :42-43（B9F1 / B10F1 行） | `Command.PARENT` 兑现（依赖 B27F1 · 步 23）；子图跨层中断传播（依赖 B27F1）；多中断 `resume` map（by id） | Q1 / Q2 裁定 · FR-014 / FR-018 |
| 9 | COMPAT :46-47（B14F1 / B15F1 行） | `ns` 载体 → **B27F1**（不销账）；DeltaChannel 写侧时机 → B7F1 余量 / B27F1 | FR-007 / **FR-029** · Q6 = A 裁定（owner = B27F1 · I-1 / I-10 销账） |
| 10 | COMPAT :50（B22F1 行） | `xray` 子图穿透（依赖 B27F1） | Q3 裁定 · FR-015 / FR-016 |
| 11 | COMPAT :164（`Command` 机读行） | 语义段②：子图下 `graph=PARENT` = 上游真能力 · 本版无子图 = **能力缺口**（C26 · B27F1（v1）） | FR-018 · 回溯修订清单 |
| 12 | COMPAT :179（`CompiledGraph` 机读行） | `get_state(subgraphs=)` 仍为显式失败（→ B15F1 + **B27F1**） | FR-010 · 回溯修订清单 |
| 13 | `harness/features/README.md` :128 / :140 / :181 / :197 | B27F1 承接登记四处（DeltaChannel 潜在消费方 · `checkpoint_ns` 载体 · L-1 生效 · L-1/L-3/L-4 生效）· 另 :216 / :366 两处关联登记 | FR-008 / FR-022 · L 表同批销账 |
| 14 | B16F1 / B14F1 / B7F3 spec 的 L 表 | 「当前限制与判据生效条件」⇒ 同批核对销账 | FR-022 · 回溯修订清单 |
| 15 | COMPAT :199（`GraphRunStream` 机读行）+ `contracts/run_stream.py:21/66/123` | `.subgraphs` 恒空「**B27F1 承接**子图本体 · MUST NOT 伪造」（上游对位 = 真实能力 `stream/run_stream.py:65` `StreamChannel[SubgraphRunStream]`） | **analyze 轮二增补（C1 · Q7 = A · 2026-12-15 发起者确认）**：不随本步承接 · 恒空 = 能力边界 ⇒ 销账批措辞重读（COMPAT :199 + run_stream.py 三处）+ 具名承接方 = B8F2 后续增量（sync v3 StreamMux） |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 编译子图直接作节点 + 节点内调用两形态（Priority: P1）

作为用户，我可以把一张**编译好的子图**直接 `add_node` 进父图（父子**共享状态键** ⇒ 子图
直接读写父图同名通道 · 无需 wrapper），也可以在**节点函数内调用**子图（父子 schema
不同或需变换 ⇒ 我自写 wrapper 函数映射）。两形态的接受面与失败信号与上游 LangGraph
实证一致（上游表 `use-subgraphs.md:34-37` 逐字语义）。

**Why this priority**: 这是 **C26 契约本体**（「一个编译图可作为另一个图的节点」· Q8 报告
:275）与上游官方核心能力面（`use-subgraphs.md`）；发起者 v1 定义①「v1 对齐上游全部
runtime 能力」的直接判据；本 feature 其余一切（ns / 跨层中断 / xray / Send）都挂在这个
接受面上。

**Independent Test**: 与上游同款两形态图（共享键直通图 + wrapper 映射图）双跑对比——
节点执行序列 / 最终状态 / 失败信号逐项一致；即可独立交付与验收（MVP 切片）。

**Acceptance Scenarios**:

1. **Given** 父图与子图共享状态键（如同一 `messages` 通道），子图已 `compile()`，
   **When** `parent.add_node("child", compiled_subgraph)` 后运行父图，
   **Then** 子图节点执行、子图内部读写父图同名通道、最终状态与上游同场景对跑逐项一致
   （零 wrapper · 零新增用户代码）。
2. **Given** 父子 schema 不同（无共享键），用户按上游文档写 wrapper 节点函数
   （父状态 → 子图输入 · 子图输出 → 父状态），**When** 运行父图，
   **Then** 行为与上游同场景一致；子图在节点函数内可正常 invoke / stream。
3. **Given** 同一编译子图实例被复用于两个父图（或同一父图两个节点位置），**When** 分别
   运行，**Then** 行为与上游实测一致（复用是上游子图卖点之一 · 判定以实测探针为准）。
4. **Given** 非法形态（如向 `add_node` 传入不可调用对象），**When** 构建/运行，
   **Then** 失败信号与上游实证对齐（类型 / 时机逐字或已登记差异）。

---

### User Story 2 - `checkpoint_ns` 贯穿 config / checkpoint / saver（Priority: P1）

作为用户，挂上 checkpointer 运行嵌套图时，每个层级的 checkpoint 落在**各自的命名空间**
里：config 携带 `checkpoint_ns`、调度按上游格式装配、checkpoint 载荷带 ns 直达
MemorySaver / SqliteSaver；节点内通过 `Runtime.execution_info.checkpoint_ns` 看到自己的
**真实命名空间**（不再是常量 `""`）；`stream(subgraphs=True)` 的事件带**真实层级 ns**
（不再是恒 `()`）；`get_state(config, subgraphs=True)` 能取回**子图状态快照**（不再是
显式失败）。

**Why this priority**: `checkpoint_ns` 是上游 checkpoint 体系的命名空间维度——没有它，
跨层中断（US3）、`Command.PARENT` 载体（US6）、`xray` 定位（US5）全部悬空；同时它是
B14F1 / B15F1 / B7F3 / B8F2 / B2F1 五处已登记余量的**唯一销账载体**（COMPAT :36-40 /
:46-47）。

**Independent Test**: 双层图 + checkpointer 运行后直接断言 saver 载荷的 `checkpoint_ns`
字段、`ExecutionInfo.checkpoint_ns` 值、stream 事件 ns 元组、`get_state(subgraphs=True)`
快照——四项均可脱离其他 story 独立判定。

**Acceptance Scenarios**:

1. **Given** 父图（节点 = 编译子图）+ MemorySaver，**When** 运行并完成，
   **Then** saver 中父层与子层 checkpoint 各自携带正确的 `checkpoint_ns`（格式与上游
   逐字：`task.name` + `NS_END` + task-id 段 · 父 ns 前缀 + `NS_SEP` 连接），双后端
   （Memory / Sqlite）一致，Sqlite JSON 往返不丢 ns。
2. **Given** 声明 `Runtime` 注入的节点（根层与子图层各有），**When** 运行，
   **Then** `execution_info.checkpoint_ns` = **任务级全链 ns**（上游探针 P-EI 实测：根图
   节点 = `本节点名:task-id` 如 `'r:ced5…'`（非空）· 子图节点 = 根至本任务全链如
   `'child:<tid>|cn:<tid>'` · L-1 生效 · **原文「根图节点 = 根 ns」不精确 · plan 轮订正**）。
3. **Given** `stream(..., subgraphs=True)`，**When** 运行嵌套图，
   **Then** 每个事件为 `(ns, 信封)` 二元元组且 ns = 真实层级值（root = `()` 语义保持 ·
   B8F2 已冻结形状零破坏 · 既有根图路径零回归）。
4. **Given** 嵌套图运行后，**When** `get_state(config, subgraphs=True)`，
   **Then** 返回聚合子图状态的快照（上游 `main.py:1392-1466` 语义实证后对齐 ·
   显式失败销账 · `CompiledGraph` 机读行同批更新）。

---

### User Story 3 - 跨层 `interrupt` / `resume`（Priority: P1）

作为用户，子图内部调用 `interrupt(...)` 时，中断**向上冒泡**到顶层（携带 ns 层级标识，
我能分辨中断发生在哪一层）；我用 `Command(resume=...)` 恢复时，resume 值**按 ns 定向
回投**到发起中断的子图节点，从节点起点重跑——整条 HITL 旅程与上游同款。

**Why this priority**: 跨层中断是步 22 行明列项（COMPAT :107）与 :59 关键内容全集项；
上游 `GraphBubbleUp` 家族（`errors.py:50,102,129`）+ `Interrupt.from_ns`（`types.py:617`）
是子图运行期的本体机制；B10F1 机制的子图层扩展以此为本体（Q2 裁定边界）。

**Independent Test**: 双层图（子图节点内 `interrupt`）→ 顶层捕获 → `Command(resume=...)`
→ 续跑完成；与上游同场景对跑事件序列 / 最终状态逐项一致。

**Acceptance Scenarios**:

1. **Given** 子图节点内 `interrupt(value)`，父图挂 checkpointer，**When** 运行，
   **Then** 中断冒泡至顶层、中断载荷携带可定位层级的 ns 标识（上游
   `types.py:967-974` `Interrupt.from_ns(value, ns=…)` 语义）、与上游对跑一致。
2. **Given** 上述中断发生，**When** 以 `Command(resume=v)` 续跑，
   **Then** resume 值定向回投至子图内发起中断的节点、从其起点重跑、全流程完成，
   最终状态与上游一致。
3. **Given** 根图**未挂** checkpointer 时子图内 `interrupt` 后尝试 resume，**When** 运行，
   **Then** 失败信号与 B10F1 既有口径一致（类型差异已登记 · 上游对位
   `_loop.py:905-908` `RuntimeError` 文案母版）· 不静默降级。
4. **Given** 三层嵌套图（子中有子）内层中断，**When** 运行 / resume，
   **Then** 冒泡与回投逐层正确（ns 层级完整）。

---

### User Story 4 - checkpointer 继承语义（`None` 继承 / `True` 旗标 · Priority: P2）

作为用户，子图 `compile()` 时**不传 checkpointer**（`None`），作为子图运行时它
**继承父图的 saver**（上游 docstring `graph/state.py:1200` 语义）；子图显式传
`checkpointer=True` 时它是**继承旗标**（上游逐字 · 子图语境合法）；而**根图**传
`True` 仍然显式失败（B7F2 已签判据**一字不改** · 上游同款）。

**Why this priority**: 继承语义是「编译图作节点」自然可用的前提（否则 US1 的图无法
持久化）；同时它触碰 B7F2 已签判据与 E-56b 注记（Q4 · MUST 问）⇒ 必须在合入前钉死。

**Independent Test**: 子图不挂 checkpointer 的嵌套图运行后，saver 中出现子图层
checkpoint（继承生效）；根图 `checkpointer=True` 的 `RuntimeError` 回归断言保持绿。

**Acceptance Scenarios**:

1. **Given** 父图 `compile(checkpointer=saver)` · 子图 `compile()`（None），**When**
   运行嵌套图，**Then** 子图 checkpoint 落入父图 saver（继承 · 上游 docstring 语义 ·
   递归传播实证 `main.py:1220,1343,1397-1412`）。
2. **Given** 子图 `compile(checkpointer=True)`，**When** 作为子图运行，**Then** 按上游
   逐字 = 继承旗标合法（不触发根图失败路径）。
3. **Given** **根图** `compile(checkpointer=True)` 且无 config 覆盖，**When** 运行，
   **Then** `RuntimeError`（文案逐字 · B7F2 E-56 已签判据保持 · 回归断言同批）。
4. **Given** `checkpointer=True` + config 覆盖键组合的子图路径（E-56b 对位
   `main.py:2807-2809`），**When** ns 载体就位后复测，**Then** 按 Q4 裁定落地：上游
   同款行为自然成立 ⇒ 照抄 + 回溯 B7F2 注记；分层接缝形态差异 ⇒ 偏离登记 + 追认。

---

### User Story 5 - `get_graph(xray=True)` 递归数据面（Priority: P2）

作为用户，对嵌套图调用 `get_graph(xray=True)` 时，导出结构**穿透子图**——我能看到
子图内部的节点与边（`xray` 深度语义：正 int 递减 / `True` 或负 int 不限深 / `0`、
`False` falsy 不穿透 · 上游 `main.py:845-871` 逐字 · plan 轮探针 P-xray 订正）；渲染 /
样式 / PNG 消费面沿用 B22F1 / B23F1 既有能力（Q3 裁定 · 本 feature 只补「结构从哪来」）。

**Why this priority**: 可视化三点之①「mermaid 导出深度加深」（发起者 v1 定义②）；
C13 契约证据行 `target.py:144` 已钉 `get_graph(xray=True)` 为验收面；:50 B22F1 余量
依赖本 feature。

**Independent Test**: 嵌套图 `get_graph(xray=True)` 的节点/边集合包含子图内部结构，
与上游同场景结构对跑一致；`draw_mermaid()` 消费该结构零改动出图。

**Acceptance Scenarios**:

1. **Given** 父图含编译子图节点，**When** `get_graph(xray=True)`，
   **Then** 导出图包含子图内部节点/边（结构载体 = `get_subgraphs` 等价物 · 上游
   `main.py:1076-1113` 语义）。
2. **Given** 三层嵌套图，**When** `get_graph(xray=True)` 与 `get_graph(xray=1)` /
   `get_graph(xray=2)` / `get_graph(xray=0)`（≡ `xray=False`）分别调用，**Then** 深度语义
   与上游一致（正 int 递减 · `True` / 负 int 不限深 · `0` / `False` 不穿透 · plan 轮探针
   P-xray 订正——原文第二处 `xray=True` 系笔误）。
3. **Given** US5 导出的结构，**When** B22F1 `draw_mermaid()` / B23F1 PNG 面消费，
   **Then** 零改动或仅消费核对（Q3 裁定 · 渲染面不在本 feature 改动范围）。

---

### User Story 6 - `Send` 跨层载体 + `Command.PARENT` 载体通道（Priority: P2）

作为用户，fan-out `Send` 可以**以子图节点为目标**（在子图命名空间内传播 · B11F1 载体
+ 本 feature 接线）；子图语境下 `Command(graph=PARENT)` 的**运行期载体**（ns 层级 +
父图寻址能力）就位——**语义兑现与验收 = 步 23 B9F1**（Q1 裁定 · 本步销账措辞 =
「载体级传播通道」· 不得越界）。

**Why this priority**: COMPAT :59 关键内容全集含「fan-out `Send` 的跨层传播 /
`Send(Command.PARENT)`」；但步 22 行未列 PARENT ⇒ 边界按 Q1 裁定钉死，防止与步 23
重复销账。

**Independent Test**: `Send` 目标 = 子图节点的 fan-out 图运行行为与上游一致；子图节点
内构造 `Command(graph=PARENT)` 的载体行为（ns 定向通道）就位可判——PARENT 端到端语义
验收留给步 23。

**Acceptance Scenarios**:

1. **Given** 条件边 / 节点返回 `Send("child_node", arg)` 且目标为编译子图节点，
   **When** 运行，**Then** fan-out 行为与上游实证一致（载体级 · B11F1 描述符契约不破）。
2. **Given** 子图节点返回 `Command(graph=PARENT, …)`，**When** 运行，
   **Then** 载体行为与上游对位一致（上游 `state.py:1761` `raise ParentCommand(command)`
   冒泡机制 · `errors.py:129`）；**端到端 PARENT 语义验收不在本步**（步 23 B9F1 · Q1）。
3. **Given** 根图（无父图）语境输入 `Command(graph=PARENT)`，**When** 运行，
   **Then** 失败信号与上游对位（`_io.py:58-59` `InvalidUpdateError("There is no parent
   graph")` 母版 · 与 freegraph B9F1 既有 V-14 判据的关系在实现轮对位登记 · 不翻转已签
   口径）。

---

### User Story 7 - 已签判据同批销账与治理闭环（Priority: P3）

作为维护者 / 发起者，本 feature 完成后：承接清单 **15 条**（analyze 轮二订正 · 原 14 ·
#15 增补 = C1/Q7）逐条有销账或再读裁定记录；
COMPAT 的 B27F1 行 / 步 22 / 依赖边三行 / 功能域行 / 机读行**四条**（:164 / :179 / :198 /
**:199 · analyze 轮二增补 = Q7**）同批更新（措辞与 Q1–Q4 / Q6–Q7 裁定一致 · 拆分而不删 ·
判据不弱于原判据；**:117 关键路径行 = 历史事实保持不改** · A1）；B7F3 / B14F1 / B15F1 / B16F1 的
L 表同批核对；冻结断言按「绿基线 → 落地 → 变红清单实测化」流程处置；追认**一次签署 ·
逐条列明**落 `harness/verification/B27F1/manual-verification.md`。

**Why this priority**: 治理闭环是合入前提（未追认 MUST NOT 合入 · v1.18.x）但它不产生
runtime 价值 ⇒ P3；其判据（零遗漏 / 零回归 / 单签署）全部可机检或可人核。

**Independent Test**: 销账裁定表 15/15 条可追溯；全量回归对绿基线零非登记回退；
追认文件单签署且逐条列明全部处数。

**Acceptance Scenarios**:

1. **Given** 承接清单 15 条（含 analyze 轮二增补 #15 = Q7），**When** 实现轮结束，
   **Then** 每条有「销账 / 再读 / 措辞重读」三态之一的记录（零遗漏 · 落点可追溯；
   含 :117「历史事实保持」与 :199「措辞重读」两态记录 · A1/Q7）。
2. **Given** 实施前绿基线已记录，**When** 落地后跑全量套件，**Then** 变红断言逐条
   `文件:行号` + 变红原因入冻结断言清单（实测化 · v1.11.0）· 替换判据不弱于原判据
   （v1.14.0）。
3. **Given** 全部破冻结面处数 N，**When** 追认，**Then** 同一段文字逐条列明（每条带
   上游对照 + 理由 + 日期）并**一次签署**（v1.18.1 计数口径）。

---

### Edge Cases

- **同一编译子图实例复用**（两个父图 / 同一父图多节点位置）：上游「Reusing a set of
  nodes in multiple graphs」卖点 ⇒ 行为以实测探针钉死（并发 / 状态隔离边界）。
- **三层及以上嵌套**：ns 层级装配（`parent_ns + NS_SEP + task.name:NS_END:task.id` 链式）
  与 `xray` 深度语义（`True` / 负 int 不限深 · `0` / `False` 不穿透 · plan 轮 P-xray 订正）
  逐层正确。
- **父子同名键但归约器不同**：通道合并语义沿用既有通道层判据（B4F1 / B5F1）· 不在本子图
  机制内另立口径；实测对位上游。
- **子图内 `interrupt` 而根图无 checkpointer**：失败信号类型 / 文案与 B10F1 既有口径
  一致（上游对位 `_loop.py:905-908`）· 不静默降级。
- **E-56b 路径**（`checkpointer=True` + config 覆盖 · `main.py:2807-2809`）：ns 载体就位
  后 `KeyError('checkpoint_ns')` 是否自然打通 ⇒ Q4 复核（不静默翻转已签注记）。
- **`recursion_limit` 跨层计数**：子图 superstep 是否计入父图 limit（上游口径实测 ·
  B13F1 既有判据不弱化）。
- **`get_state(subgraphs=True)` 无子图 checkpoint**：空快照语义（Y-02 类型 DIFF 边界
  沿用 · 不新设口径）。
- **SqliteSaver ns 载荷 JSON 往返**：serde 差异边界表同批扩展（B15F1 X-05 同款纪律 ·
  不可互读形态显式失败）。
- **DeltaChannel 写侧时机**（COMPAT :46-47 原登记「B7F1 余量 / B27F1」双 owner ·
  `harness/features/README.md` :128 / :197）：**owner 已裁定 = B27F1（Q6 = A · 发起者
  2026-12-14）** ⇒ 归本步（FR-029 · I-1 / I-10 销账 · L-1/L-3/L-4 生效联动同批销账；
  原「立项核对定唯一 owner」路径已闭环）。
- **`Send` 目标为子图节点 + 子图内部再 fan-out**：两层 fan-out 叠加行为以实测钉死。
- **根图语境 `Command(graph=PARENT)`**：freegraph B9F1 既有判据（V-14）不翻转；与上游
  `_io.py:58-59` 失败路径的对位关系实现轮登记。
- **子图节点静态中断点**（`interrupt_before` / `interrupt_after` 施于子图节点名）：
  B13F1 既有判据在子图语境的行为对位上游实测。

## Upstream Parity *(mandatory — 宪法 v1.9.0 原则 XI「上游优先」)*

**Upstream version**: `langgraph` 1.2.11（取证于 2026-12-14 · 本地 user-site 实装
`/home/ctyun/.local/lib/python3.12/site-packages/langgraph` · 全部锚点 specify 轮重核 ·
重核记录见 Clarifications 节）

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | 编译图作节点（接受面） | `langgraph 1.2.11` `graph/state.py:1404-1406`（`CompiledStateGraph` = `Pregel` 子类）+ `pregel/_read.py:150,187-199`（`PregelNode.subgraphs` 绑定 · `find_subgraph_pregel`） | `add_node` 接受编译产物（US1 · FR-001）· 绑定载体对位 | SAME | 照抄（含接受面怪癖 · 实测钉死） |
| P-02 | 两形态通信 | `use-subgraphs.md:34-37`（表）· :39 / :225（小节） | 形态① 直接作节点（内核机制）· 形态② wrapper（用户函数 · 零新增机制） | SAME | 表语义逐字（上游答案 ⇒ 不问用户） |
| P-03 | `checkpoint_ns` 键名 | `_internal/_constants.py:58`（`sys.intern("checkpoint_ns")`） | config `configurable` 通道同名键（FR-005） | SAME | 键名逐字 |
| P-04 | ns 格式与装配 | `_internal/_constants.py:87,89`（`NS_SEP="\|"` / `NS_END=":"`）+ `pregel/_algo.py:549,746,922,1092,1140,1233` + `pregel/main.py:1203-1207` | 装配公式照抄（FR-005 · 怪癖含 task-id 段照抄） | SAME | 逐字照抄含怪癖 |
| P-05 | `recast_checkpoint_ns` | `_internal/_config.py:38-50`（剔 task-id 段） | 等价物照抄（FR-006） | SAME | 逐字 |
| P-06 | checkpointer 继承（None / True） | `graph/state.py:1200`（docstring）+ `pregel/main.py:1220,1343`（recurse 传播）+ `:1397-1412`（`patch_configurable`） | 子图 None 继承 / True 旗标 = 上游逐字（FR-019 / FR-020） | SAME | Q4 推荐裁定 · 上游逐字 |
| P-07 | E-56b 路径（True+覆盖 ⇒ `KeyError('checkpoint_ns')`） | `pregel/main.py:2807-2809` | B7F2 已签「不复制 · owner B27F1」⇒ ns 载体就位后复核（FR-021） | 待定（Q4） | 复核后钉 SAME 或登记 DIFF（见偏离登记 X-01 预留） |
| P-08 | 根图 `checkpointer=True` ⇒ `RuntimeError` | B7F2 E-56 已签（2026-12-14 · 上游同款文案逐字） | 根图判据**一字不改**（FR-020 · 回归断言同批） | SAME | 已签判据保持 · Q4 |
| P-09 | 跨层中断冒泡 | `errors.py:50,102`（`GraphInterrupt` ⊂ `GraphBubbleUp`）+ `types.py:967-974`（`raise GraphInterrupt((Interrupt.from_ns(value, ns=…),))`）+ `types.py:617`（`from_ns`） | 子图中断带 ns 冒泡（FR-011 · B1F1 `from_ns` 载体激活） | SAME | 照抄 |
| P-10 | resume 回投 | `pregel/_loop.py:903-920`（无 checkpointer ⇒ RuntimeError 文案母版 · resume-map by id · 多中断须 id） | ns 定向回投（FR-012）；**多中断 resume map by id 不随本步销账**（Q2 · 归 B10F1 余量） | SAME | 机制本体照抄；正交余量边界 = Q2 裁定 |
| P-11 | `Command.PARENT` | `types.py:848`（`PARENT="__parent__"` ClassVar · docstring :806）+ `graph/state.py:1464`（输出 mapper 分支）+ `:1761`（节点返回 ⇒ `raise ParentCommand`）+ `errors.py:129`（`ParentCommand` ⊂ `GraphBubbleUp`）+ `pregel/_retry.py:618-622,753-757`（`cmd.graph in (ns, recast(ns), task.name)` 路由）+ `pregel/_io.py:56-59`（输入侧无父图 ⇒ `InvalidUpdateError("There is no parent graph")`） | **载体级**就位（ns 层级 + 父图寻址 · FR-018）；语义兑现与验收 = 步 23 B9F1 | SAME | Q1 裁定：本步交付载体 · 不重复销账 :42 |
| P-12 | `xray` 递归导出 | `pregel/main.py:845-871`（`xray: int\|bool` · 正 int `xray-1` 递减 · `True` / 负 int 不限深 · `0` / `False` falsy 不穿透（plan 轮探针 P-xray 实测订正）· `draw_graph(subgraphs=)`）+ `:1076-1113`（`get_subgraphs`） | 递归数据面照抄（FR-015）；渲染面 = B22F1/B23F1 既有（FR-016 · Q3） | SAME | 数据面逐字；消费面零改动 |
| P-13 | `stream(subgraphs=True)` | `pregel/main.py:2616-2668`（签名）+ `:2933-2994`（子图事件路由） | B8F2 已交付 `(ns, 四键信封)` 形状 · ns 真实值本体落库（FR-009） | SAME | 形状冻结零破 · 值照抄 |
| P-14 | `get_state(subgraphs=True)` | `pregel/main.py:1392-1466`（recast + `get_subgraphs(namespace=recast, recurse=True)` 聚合） | 显式失败 ⇒ 真实行为（FR-010 · 机读行 :179 同批销账） | SAME | 照抄（Y-02 空快照边界沿用） |
| P-15 | `Send` 跨层 | B11F1 载体已交付（COMPAT :44）+ 上游 fan-out 施于子图节点行为（`pregel/_read.py` bound 子图 · 实测钉死） | fan-out 目标 = 子图节点（FR-017 · 载体级） | SAME | 行为实测后钉判词 |
| P-16 | `ExecutionInfo.checkpoint_ns` | `langgraph/runtime.py:27-52`（七字段 · B7F3 已对照） | 常量 `""` ⇒ 真实值（FR-008 · L-1 生效） | SAME | 照抄 |

### 差分场景组 *(mandatory)*

> 文件局部编号 D-01…（新独立 parity 文件 · B31F1 / B33F1 / B7F2 注入差分先例）；实现轮
> 全仓碰撞扫描留档；行为判词以**实测**为准（本表为候选集 · plan 轮固化）。

| # | 场景 | 断言（节点序列 / 最终状态 / 失败与否） | 判词 |
|---|---|---|---|
| D-01 | 编译子图直接作节点（共享键直通） | 节点执行序列 + 最终状态逐项一致 | SAME（目标） |
| D-02 | 不同 schema · 节点内 wrapper 调用 | 映射后最终状态一致 | SAME（目标） |
| D-03 | 同一子图实例复用两个父图 | 双跑行为一致（隔离边界实测） | 实测钉死 |
| D-04 | 双层图 MemorySaver 载荷 ns | `checkpoint_ns` 字段值 / 格式逐项一致 | SAME（目标） |
| D-05 | SqliteSaver ns 载荷 JSON 往返 | 往返后 ns 语义一致（serde 边界表对位） | SAME（目标） |
| D-06 | 子图内 `interrupt` 冒泡 + `Command(resume)` 回投 | 事件序列 + 最终状态一致 | SAME（目标） |
| D-07 | 三层嵌套中断 / resume | 逐层 ns 正确 · 完成态一致 | SAME（目标） |
| D-08 | 无 checkpointer + resume | 失败信号类型 / 文案对位（B10F1 口径） | 按既有登记 |
| D-09 | `stream(subgraphs=True)` ns 元组 | 每事件 ns = 真实层级 · root 语义保持 | SAME（目标） |
| D-10 | `get_graph(xray=True / 1 / 2 / False)` | 节点/边集合按深度语义一致 | SAME（目标） |
| D-11 | `get_state(subgraphs=True)` | 快照聚合语义一致（含无子图 checkpoint 空态） | SAME（目标） |
| D-12 | `Send` 目标 = 子图节点 fan-out | 执行序列 + 最终状态一致 | SAME（目标） |
| D-13 | 子图内 `Command(graph=PARENT)` 载体行为 | 与上游 `ParentCommand` 冒泡对位一致 | SAME（目标 · 语义验收归 B9F1） |
| D-14 | 子图 `compile(checkpointer=None)` 继承父图 saver | 子图层 checkpoint 落父 saver | SAME（目标） |
| D-15 | 子图 `compile(checkpointer=True)` 旗标 | 继承合法 · 行为对位 | SAME（目标） |
| D-16 | 根图 `checkpointer=True` ⇒ `RuntimeError`（回归） | 文案逐字 · B7F2 D-02 判词保持 | SAME（已签） |
| D-17 | E-56b 路径复测（True+覆盖 · ns 载体就位后） | 按 Q4 复核结果钉判词 | 待定（Q4） |
| D-18 | `recursion_limit` 跨层计数 | limit 触发行为对位上游 | 实测钉死 |
| D-19 | DeltaChannel 双触发快照 + 通道识别 blob + 账本键（Q6 = A） | blob 落位 / `get_delta_channel_history` 真实可读 / `prune` 判定生效 —— 与上游同场景对位 | SAME（目标） |

⇒ **落点**：`tests/differential/` **新独立 parity 文件**（如 `test_b27f1_subgraph_parity.py` ·
命名实现轮定）⇒ **CI 的 Linux 全量档真跑**（上游缺席即 skip · 沿用 B5F2 的「缺席即 skip」纪律）。

### 偏离登记 *(仅限三类 · 其余一律照抄)*

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| X-01 | （预留 · Q4 复核后定） | B7F2 E-56b 注记「`KeyError('checkpoint_ns')` 不复制」（owner B27F1） | 若 ns 载体落地后上游同款行为自然成立 ⇒ 本条撤销（注记保留 · 拆分而不删）；若 freegraph 分层接缝导致形态差异 ⇒ 按②（更严失败信号）或结构 DIFF 登记 + 理由 | B27F1 · 追认包一次签署逐条列明 |

> 预期新增偏离 = **0**（全 SAME 目标）；已签口径的**翻转**（如机读行「能力缺口 → 载体
> 就位」）走「回溯修订清单」而非偏离登记（判据不弱于原判据 · v1.14.0）。

### 破冻结面的回溯修订清单

| 冻结面 | 回溯修订位置 | 冻结断言处置 | 追认 |
|---|---|---|---|
| COMPAT :59（B27F1 行）· :107（步 22）· :148（依赖边三行）· 功能域行 B/C/D | `COMPAT.md` 对应行 | **拆分而不删**（历史注记保留 · 完成后状态更新 · 措辞与 Q1–Q4 一致） | `harness/verification/B27F1/manual-verification.md` 单签署 |
| COMPAT :164（`Command` 机读行）语义段② | 同行 | 「能力缺口（C26）」→「载体就位 · 语义兑现归步 23 B9F1」（判据不弱于原判据） | 同上 |
| COMPAT :179（`CompiledGraph` 机读行） | 同行 | 「`get_state(subgraphs=)` 仍为显式失败」→ 真实行为（**更强**） | 同上 |
| COMPAT :198（`ExecutionInfo` 机读行） | 同行 | 「`checkpoint_ns` 常量 `""`（L-1 → B27F1）」→ 真实值（**更强**） | 同上 |
| COMPAT :199（`GraphRunStream` 机读行）· `contracts/run_stream.py:21/66/123` | 同行 + 注释三处 | 「`.subgraphs` 恒空（B27F1 承接）」→ 能力边界现状 + 具名承接方（B8F2 后续增量 · sync v3 StreamMux）（**analyze 轮二增补 · Q7 = A** · 措辞重读 · 拆分而不删） | 同上 |
| COMPAT :117（关键路径行） | 同行 | **历史事实保持 · 不改措辞**（A1 · T040 三态记录「历史事实保持」） | 同上 |
| B7F3 spec L-1 · B14F1 / B15F1 spec `ns` 载体余量行 · B16F1 spec L 表 | 各 spec「当前限制与判据生效条件」表 | 生效条件落地 ⇒ 同批核对销账（原文保留为历史） | 同上 |
| B8F2 余量「子图运行期本体 → B27F1」（COMPAT :40 + b8f2 spec 增量节） | 同左 | 销账措辞与 Q1–Q3 裁定一致 | 同上 |
| B7F2 E-56b 注记（COMPAT :37 + b7f2 spec 增量节） | 同左 | Q4 复核结果落地（注记保留 · 拆分而不删） | 同上 |
| B22F1 余量「`xray` 子图穿透」（COMPAT :50）· B10F1 余量行（:43）· B9F1 行（:42） | 同左 | 按 Q1–Q3 裁定：数据面销账措辞 / 「依赖登记」重读 / 不重复销账 | 同上 |
| 冻结断言清单（全仓） | 实现轮**实测化**：绿基线 → 落地 → 变红断言逐条 `文件:行号` + 变红原因 | 替换 MUST NOT 弱于原断言（v1.14.0）· 变红归因先判「是否本 feature 落地形态导致」 | 同上 |

## Requirements *(mandatory)*

### Functional Requirements

**A. 子图作节点（两形态 · C26 本体）**

- **FR-001**: 系统 MUST 支持把编译产物（子图）直接作为 `add_node` 节点（形态①）：父子
  **共享状态键**时子图直接读写父图同名通道 · 零 wrapper；接受面与失败信号 MUST 与上游
  实证对齐（P-01 / P-02）。
- **FR-002**: 系统 MUST 支持在节点函数内调用子图（形态②）：父子 schema 不同或需变换时
  由用户 wrapper 函数映射（上游表 :36 语义）；子图作为编译产物 MUST 可被节点函数正常
  调用（invoke / stream）· 零新增机制。
- **FR-003**: 父↔子状态映射语义 MUST 与上游两形态表逐字对齐：同名键直通 / 不同键
  wrapper；`input_schema` / `output_schema` 投影语义 MUST 实证后照抄（含怪癖面）。
- **FR-004**: 同一编译子图实例 MUST 可复用于多个父图 / 多个节点位置；复用行为 MUST 与
  上游实测一致（隔离边界以探针钉死）。

**B. `checkpoint_ns` 贯穿**

- **FR-005**: 系统 MUST 提供 `checkpoint_ns` config 载体：键名逐字 `checkpoint_ns`
  （`CONFIG_KEY_CHECKPOINT_NS` 等价物）· ns 分隔符与装配公式逐字照抄（`NS_SEP="|"` /
  `NS_END=":"` · `task_ns = task.name:NS_END:task.id` · 父 ns 前缀链式）。
- **FR-006**: 系统 MUST 提供 `recast_checkpoint_ns` 等价物（剔除 task-id 段语义逐字 ·
  `_internal/_config.py:38-50` 母版）。
- **FR-007**: checkpoint 载荷 MUST 携带 `checkpoint_ns` 贯穿至 saver **双后端**
  （MemorySaver / SqliteSaver · B14F1 / B15F1 的 `ns` 载体余量销账）；Sqlite JSON serde
  差异边界表 MUST 同批扩展（B15F1 X-05 同款纪律）。
- **FR-008**: `ExecutionInfo.checkpoint_ns` MUST 从常量 `""` 变为**真实值 = 任务级全链
  ns**（上游同款：根图节点 = `本节点名:task-id` 段 · 子图节点 = `NS_SEP` 连接全链——
  探针 P-EI 实测 · B7F3 L-1 生效 · COMPAT :198 机读行同批更新）。
- **FR-009**: `stream(subgraphs=True)` 的 ns MUST 从恒 `()` 变为**真实层级值**（B8F2 已
  冻结的 `(ns, 四键信封)` 形状**零破** · root 语义保持 · 既有根图路径零回归）。
- **FR-010**: `get_state(config, subgraphs=True)` MUST 从显式失败变为**真实行为**（子图
  状态快照聚合 · 上游 `main.py:1392-1466` 语义实证后对齐 · COMPAT :179 机读行同批销账）。

**C. 跨层 `interrupt` / `resume`**

- **FR-011**: 子图内 `interrupt` MUST 向上冒泡至顶层且携带 ns 层级标识（上游
  `Interrupt.from_ns(value, ns)` 语义 · B1F1 已交付载体激活）。
- **FR-012**: `Command(resume=...)` MUST 按 ns **定向回投**至发起中断的子图节点（从节点
  起点重跑 · B10F1 机制的子图层扩展）。
- **FR-013**: 跨层中断的失败信号 MUST 与 B10F1 既有口径一致（类型差异已登记 · 本步不
  扩大登记面；上游文案母版 `_loop.py:905-908` 对位）。
- **FR-014**: 本步 MUST NOT 越界销账 B10F1 的**子图正交余量**（多中断 `resume` map by
  id）——Q2 裁定：机制本体归本 feature · 正交余量维持 B10F1 登记 · :43 行措辞销账时
  重读为「依赖登记」。

**D. `xray` 递归数据面**

- **FR-015**: `get_graph(xray=True)` MUST 递归穿透子图：`xray` 参数语义逐字
  （`int | bool` · 正 int `xray-1` 递减 · `True` / 负 int 不限深 · `0` / `False` falsy
  不穿透 · plan 轮探针 P-xray 订正）· 子图结构载体（`get_subgraphs` 等价物）就位 ⇒
  导出图可见子图内部节点/边。
- **FR-016**: 渲染 / 样式 / PNG 消费面 MUST 零改动或仅消费核对（B22F1 / B23F1 既有能力
  · Q3 裁定：本 feature 只补「结构从哪来」）。

**E. `Send` 跨层载体 + `Command.PARENT` 载体**

- **FR-017**: fan-out `Send` MUST 可以子图节点为目标（子图命名空间内传播 · 载体级 ·
  B11F1 描述符契约不破 · 行为与上游实测一致）。
- **FR-018**: `Command.PARENT` 的**运行期载体** MUST 就位（ns 层级 + 父图寻址能力 ⇒
  子图语境下 `PARENT` 槽位不再是「无子图能力缺口」）；**语义兑现与验收 = 步 23 B9F1**
  （Q1 裁定）· 本步销账措辞 MUST 写死为「载体级传播通道」· MUST NOT 重复销账 :42。

**F. checkpointer 继承语义（Q4）**

- **FR-019**: 子图 `compile(checkpointer=None)` 作为子图运行时 MUST **继承父图 saver**
  （上游 docstring `graph/state.py:1200` 语义 · 递归传播实证 `main.py:1220,1343,1397-1412`）。
- **FR-020**: 子图语境 `compile(checkpointer=True)` MUST 为合法**继承旗标**（上游逐字）；
  **根图** `True` ⇒ `RuntimeError` 已签判据 MUST **一字不改**（B7F2 D-02 判词保持 ·
  回归断言同批钉死）。
- **FR-021**: E-56b 路径（`main.py:2807-2809` 对位）MUST 在 ns 载体就位后**复核**并落地：
  上游同款行为自然成立 ⇒ 按上游落地 + 回溯 B7F2 注记（拆分而不删）；分层接缝形态差异
  ⇒ 偏离登记 + 追认（X-01 预留位）。

**G. 治理与纪律**

- **FR-022**: 承接核对清单 **15 条**（analyze 轮二订正 · 原「14 条」· #15 = C1/Q7 增补 ·
  拆分而不删）MUST 逐条核对并留裁定记录（销账 / 再读 / 措辞重读
  三态 · 拆分而不删 · 判据不弱于原判据 · acceptance 同批同步）。
- **FR-023**: COMPAT 销账批 MUST 一次完成：:59（B27F1 行）+ :107（步 22）+ :148（依赖边
  下游三行）+ 功能域行 + 机读行**四条**（:164 / :179 / :198 / **:199 · analyze 轮二增补
  = C1/Q7 `.subgraphs` 措辞重读**）；**:117（关键路径行）= 历史事实保持 · 不改措辞**
  （A1 · T040 三态记录）；全部措辞 MUST 与冻结裁定表（Q1–Q7）一致。
- **FR-024**: 追认 MUST **一次签署 · 处数 > 1 逐条列明**（每条带上游对照 + 理由 + 日期）
  · 落 `harness/verification/B27F1/manual-verification.md` · **未追认前 MUST NOT 合入**
  （v1.18.x 计数口径）。
- **FR-025**: 零依赖红线 MUST 保持：子图运行期 / ns 载体 / saver 载荷**零第三方 import**
  · `dependencies = []` 不变（宪法 v1.7.0 / v1.17.0 ·「缺组件不 pip」）。
- **FR-026**: 层纪律 MUST 保持：L2 → L1 / L3 → L1·L2 合法；**L3 内部禁横向 import**
  （G25 · 层注册表冻结 ⇒ 新增源文件 MUST 核对注册表或落既有文件）；新文件带署名头
  （G5 / G20 / G30）。
- **FR-027**: 差分场景组 MUST 落 `tests/differential/` 新独立 parity 文件 · 文件局部编号
  D-01… · 实现轮全仓碰撞扫描留档（B31F1 / B33F1 / B7F2 先例）。
- **FR-028**: 只读基准 MUST 零改动：`harness/demo/target.py`（G29）；`graph_core.py` 子图
  用例 MUST 以**新增用例组**落地（不改既有 A/B 组判据）。

**H. DeltaChannel 写侧接线（Q6 = A · 发起者 2026-12-14 确认）**

- **FR-029**: 系统 MUST 接线 DeltaChannel **写侧时机**（跨层缺口 **I-1 / I-10** 销账 ·
  owner = B27F1 · Q6 裁定）：① **双触发快照 blob 写入** —— `snapshot_frequency`（每 N 次
  update 触发 · 上游 `channels/delta.py:62,74` 缺省 1000）**或** superstep 计数达
  `DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT`（上游 `_internal/_config.py:33-35` 缺省 5000）·
  blob 写入位对位 `pregel/_checkpoint.py:50`（`delta_channels_to_snapshot`）；② **通道识别
  blob**（上游 `channels/delta.py:93` `value` 恒 `MISSING` ⇒ 识别需独立载体 · 对位
  `checkpoint/base/__init__.py:63` `counters_since_delta_snapshot`）；③ **scheduler 账本键
  写侧**（本线程用到的 DeltaChannel 通道名集合 · b14f1 第二轮 Q1 裁定对位 ⇒ `prune`
  跳过判定生效）。**零环境变量红线**：缺省值 1000 / 5000 = **源码内置常量**（上游
  `getenv` 读取不照抄 ⇒ 既有自研区①纪律 · `recursion_limit=10007` 内置先例同款 ·
  偏离随追认包同批登记）。接线后生效判据：`get_delta_channel_history` 的 seed 从恒缺省
  变**真实可读**（b14f1 第二轮 Q4 生效条件兑现）· L 表生效行（README :197「L-1 / L-3 /
  L-4 生效」）同批核对销账（FR-022）。

### Key Entities *(include if feature involves data)*

- **`checkpoint_ns`（命名空间载体）**：字符串 · 格式 = 各层 `task.name` + `NS_END` +
  task-id 段以 `NS_SEP` 链式连接（上游逐字 · 含 task-id 段怪癖）；贯穿 config →
  调度 → checkpoint 载荷 → saver → stream 事件 → `ExecutionInfo`。
- **子图节点绑定**：编译产物挂到父图节点的载体（bound + 子图集合 · `PregelNode.subgraphs`
  对位）；决定状态通道打通方向、`xray` 穿透来源与 checkpointer 继承路径。
- **跨层中断事件**：带 ns 层级标识的中断（`Interrupt.from_ns` 对位 · `GraphBubbleUp`
  家族冒泡）；resume 时按 ns 定向回投。
- **递归图结构（xray 数据面）**：`xray` 深度语义（`int | bool`）+ 子图结构集合
  （`get_subgraphs` 等价物）；渲染面（B22F1/B23F1）的唯一结构来源。
- **saver 载荷 ns 维度**：MemorySaver / SqliteSaver checkpoint 载荷中的 `checkpoint_ns`
  字段（serde 边界表同批扩展对象）。
- **`ExecutionInfo.checkpoint_ns`**：节点运行现场可见的真实命名空间值 = **任务级全链 ns**
  （根节点亦非空：`name:task-id` · 探针 P-EI · L-1 判据载体）。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 两形态子图 / 跨层中断 / `xray` / `Send` 跨层核心场景的差分判词 SAME 率 =
  **100%**（与上游同场景对跑：节点序列 / 最终状态 / 失败信号逐项一致；偏离清单为空或
  每条有登记理由）。
- **SC-002**: 承接核对清单 **15/15** 条（analyze 轮二订正 · 原 14/14 · #15 = C1/Q7）
  有销账或再读裁定记录（零遗漏 · 每条可追溯到裁定表与 COMPAT 行号）。
- **SC-003**: 双层图「子图中断 → 人工 resume → 全程完成」成功率 **100%** · 与上游同
  场景对跑事件序列 / 最终状态逐项一致。
- **SC-004**: 嵌套图运行期间子图内部产生的事件在 `stream(subgraphs=True)` 下 **100%**
  携带真实层级 ns（无 ns 缺失事件 = 0 · 根图既有事件路径零回归）。
- **SC-005**: `get_graph(xray=True)` 导出包含子图内部节点与边的比例 = **100%**（与上游
  同场景结构对跑一致 · 深度语义四形态齐验）。
- **SC-006**: 全量既有测试套件**零非登记回退**（实施前绿基线记录在案；落地后变红断言
  逐条实测化登记且处置为「拆分而不删 + 不弱于原判据」）。
- **SC-007**: **C26 契约兑现**（Q8 报告 active 清单 C1–C24 + C26–C27 全部兑现 · 报告
  状态列同批更新 · 「仅签名兼容，无子图穿透」旧定位注记按现状快照口径保留）。
- **SC-008**: 零新增第三方依赖（`dependencies = []` 不变 · 子图运行期 / ns 载体 / saver
  载荷零第三方 import · 依赖门禁绿）。
- **SC-009**: 追认**单签署**覆盖全部破冻结面处数（逐条列明 · 签署后合入解禁；处数与
  回溯修订清单一一对应）。
- **SC-010**: 完成后 COMPAT 串行表**步 22 状态更新** · 关键路径终点销账 · 步 23（B9F1）
  / 步 24（B10F1）/ 步 25（B22F1）解锁进入可开工状态（依赖边 :148 三行同批更新）。

## Assumptions

- **Q5 代决**：按推荐 = **单 feature 全量交付**（C26 契约完整性优先 · 拆分会制造中间态
  冻结面）；若发起者本轮推翻 ⇒ 按「载体（ns + 作节点）→ 跨层（中断/resume）→ 导出
  （xray/Send）」三段切分 · 每段独立可验收 · owner / 措辞不留 v2。
- **上游版本钉住** = `langgraph 1.2.11`（取证于 2026-12-14 · 本地 user-site 实装）；
  版本变化 ⇒ MUST 重新核实全部锚点并改写版本号（原则 XI 纪律③ · MUST NOT 沿用旧行号）。
- **B8F2 形状冻结前提**：`(ns, 四键信封)` 二元元组形状已交付冻结 ⇒ 本步只把 ns 从恒
  `()` 换为真实值（形状零破 · v1 缺省路径零回归 FR-042 同款纪律）。
- **组件来源**：渲染 / 序列化所需源码内置（圆满清单设计决定 4「缺组件不 pip」）⇒ 子图面
  零新增组件；saver 双后端为既有实现（B14F1 / B15F1）· 本步只加 ns 维度。
- **行为判据冻结方式**：行为级判词（通道打通 / ns 冒泡时序 / 复用安全 / 递归计数 /
  E-56b 形态）全部需**实测**支撑（原则 XI · 只读源码不足）⇒ 本 spec 只钉结构锚点与
  候选场景组 · 行为判词由实现轮差分探针冻结。
- **锚点订正记录**（拆分而不删 · 订正只增不改）：`use-subgraphs.md` 两形态表实际
  **:34-37**（初稿 :30-39）；`use-graph-api.md` 无 "xray" 字面（:2316 可视化节保留为
  文档锚点 · xray 语义以源码为准）；上游**无 `attach_node` 符号**（机制 =
  `PregelNode.subgraphs` 绑定）。
- **规模建议**：~3,000–5,000 行（实现 / 测试 / 文档）· 6–10 人日 = **建议值 · 立项
  核实**（子图 = 关键路径终点 + 四架构层联动 · v1 剩余最大单体之一）。
- **前置依赖**（全部 ✅ 已交付）：B7F1（步 8 · superstep + `checkpoint_ns` 维度余量登记）
  · B14F1（步 9）· B15F1（步 10）十三法真实现；承接面 B2F1 / B7F2 / B7F3 / B8F2 / B9F1 /
  B10F1 / B11F1 / B16F1 / B22F1 / B23F1 已交付（核对见承接清单表）。
- **DeltaChannel 写侧时机**（COMPAT :46-47 双 owner 登记「B7F1 余量 / B27F1」·
  `harness/features/README.md` :128 / :197）：**owner 裁定 = B27F1**（发起者 2026-12-14 ·
  Q6 = A · 与 README :197 口径一致 · 「B7F1 余量」引用悬空）⇒ 入本步范围（FR-029 ·
  I-1 / I-10 销账 · L-1/L-3/L-4 生效行同批核对）；COMPAT :46-47 措辞销账时重读为
  「owner = B27F1」（拆分而不删 · 承接清单 #9 / #13）。
- **范围边界（不交付 · owner 登记保持）**：`Command.PARENT` 语义兑现与验收（→ 步 23
  B9F1 · Q1）；多中断 `resume` map by id（→ B10F1 余量 · Q2 —— ✅ **2026-12-16
  B10F1 增量已兑现该余量**（跨层 map 路由 + 配套面 + fan-out 基础件 · 裁定 12…15 ·
  W2 红线 = 机制零重造兑现 · 详见 `specs/b10f1-interrupt-resume/spec.md` 增量节 ·
  W2 状态已回填 tasks · 本句为 B27F1 时点历史口径 · 拆分而不删）；`xray` 渲染 / 样式 / PNG
  消费面改动（→ B22F1 / B23F1 既有 · Q3 —— ✅ **2026-12-16 B22F1 增量已兑现该余量**
  （渲染消费核对：簇框 + 默认渲染外观对齐 · 裁定 9 · T-7 · 渲染引擎零重造 FR-036 ·
  数据面零改动 D-10 恒绿 · 详见 `specs/b22f1-get-graph-mermaid/spec.md` 增量节 ·
  W3 状态已回填 tasks · 本句为 B27F1 时点历史口径 · 拆分而不删）；`GraphRunStream.subgraphs` v3 投影面（→
  **Q7 = A 裁定 2026-12-15 · C1** · 恒空 = 能力边界（`.messages` FR-018 / `.extensions`
  同类）· owner = B8F2 后续增量（sync v3 StreamMux）· 本步零改动 · 措辞重读入销账批）；
  async 子图变体（→ B30F1 · 步 29）；fan-out
  导出描述符的验收覆盖（→ B25F1 终验 · 步 30）；`Get`/远程子图（`remote.py` `ParentCommand`
  消费路径）不在本版范围（上游 remote 平台向 · 全免费宗旨对位 B7F3 X-7 同款纪律 ·
  实现轮如触达则登记）。
- **后继接线**（宪法 v1.8.0 承接通则 · 本 feature 冻结的接口 / 口径由下一棒承接）：
  步 23 B9F1 MUST 按 FR-018 载体口径兑现 `Command.PARENT` 语义（不得重造 ns 载体）；
  ✅ **2026-12-15 B9F1 增量已兑现**（claim/delivery · 裁定 28–33 · 载体零重造 ·
  详见 `specs/b9f1-command-primitive/spec.md` 增量节 · W1 状态已回填 tasks）；
  步 24 B10F1 MUST 复用 FR-011/FR-012 的 ns 冒泡 / 回投机制实现 resume map（by id）；
  ✅ **2026-12-16 B10F1 增量已兑现**（机制零重造 · W2 红线 · 结构断言 I-19 把关 ·
  差分值对拍 DI-09…DI-13 + DI-09b）；
  步 25 B22F1 MUST 只消费 FR-015 的结构载体（渲染面零重造）——对应 plan/tasks MUST 留
  可勾选接线条目；
  ✅ **2026-12-16 B22F1 增量已兑现**（W3：只消费 xray 数据面 · 渲染面零重造 ·
  簇框 + 默认渲染外观 = 消费核对后的兑现（裁定 9 · T-7 · 追认 2026-12-16）·
  差分 XR-01…XR-07 结构投影对拍全绿 · 验收 A1–A8 全绿 · COMPAT :50 已销账（不重复销账）·
  详见 `specs/b22f1-get-graph-mermaid/spec.md` 增量节）。