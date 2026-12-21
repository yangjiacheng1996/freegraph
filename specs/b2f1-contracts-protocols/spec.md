# 功能块 Specification: 5 个协议（4 类可插拔协议 `NodeFunc` / `Checkpointer` / `TraceSink` / `Store` + `CompiledGraph`）+ 5 个纯数据类（`Graph` / `Node` / `Edge` / `Span` / `TraceQuery`）

**Feature Branch**: `b2f1-contracts-protocols`

**Created**: 2026-11-06

**Status**: Draft

**Input**: User description: "B2F1 · 4 类协议（`Node` / `Checkpointer` / `TraceSink` / `Store`）+ 图结构数据类" —— 完整提示词正文见 `harness/features/B2F1_四类协议与图数据类.md`。要点：一次性定义齐 freegraph 的**全部对外协议**（4 类可插拔协议 + `CompiledGraph` 协议）、**图结构数据类**（`Graph` / `Node` / `Edge`）与 **span / trace 查询**的纯数据类型，并把 D11 已批准的 C27 条目与 C22 / C23 字段约定落进契约层；本 feature 是「接口契约冻结」的落点，**只有类型、没有行为**。
> **⚠️ 引文与最终口径的差异**（引文为 `/speckit.specify` 的原始输入，正文以澄清轮为准）：① 引文首项写作 `Node`，**经澄清 Q1 改名 `NodeFunc`**（`Node` 一词此后唯一指图结构节点元素）；② 引文只提「4 类协议 + 图结构数据类」，**实际交付面为 5 个协议 + 5 个纯数据类**（含 `CompiledGraph` / `Span` / `TraceQuery`，见 FR-012 的 10 个新增符号清单）。

## Clarifications

> 本节记录澄清轮的结论（问题与答案）。全部澄清项已闭合，正文**无未闭合的澄清标记残留**。

### Session 2026-11-06

- **Q1（`Node` 命名冲突 · 公开符号面）**：节点函数协议与图结构节点元素在提示词中**同名**
  （两者都叫 `Node`），而公开符号面只能有一个 `Node`。→ **A：图结构元素保留
  `Node` / `Edge`**（与上游 `langchain_core.runnables.graph` 同名，且 B22F1 的 SC-004
  已按「`Graph` / `Node` / `Edge` 类型名可判定」写死），**节点函数协议改名 `NodeFunc`**。
  理由：下游只有 B22F1 依赖图元素的名字，无任何下游依赖「节点函数协议」的名字；
  协议名与 4 类协议表的字面不符这一代价，在**冻结记录**中写明裁定即可。
  → 「`Node`」一词此后**唯一**指图结构节点元素。
- **Q2（`Span` 类型归属）**：`TraceSink` 协议的签名必须引用一个**已存在**的 span 类型，
  而「自有 `Span` 数据类」原被列为 B18F1 的交付物。→ **A：B2F1 落 `Span` 纯数据类**
  （含 C23 必带四项），**B18F1 只负责「生产」span（行为）**。理由：契约冻结要求字段面
  先冻结，否则 B19F1（`TraceSink` 接入）会踩在未冻结面上。→ B18F1 的交付物口径相应
  收窄为「span 生产接入」，类型字段面以本 feature 为准。
- **Q3（C27 的协议面范围）**：C27 要求「存储与查询 MUST 经由同一协议、后端可替换」，
  但 SC-001 与 §7 实体表只列 4 类协议 + `CompiledGraph` 协议。→ **A：本 feature 只落
  C27 的请求 / 返回纯数据结构**（`TraceQuery` + 结果集合 = span 列表），**不落第五个
  协议**；「同一协议」作为**约束文字**记入冻结记录与冻结对照表（C27 标「数据已冻结 /
  协议面挂起（B20F1）」）。理由：**协议面此刻定死，若后续 feature 增多导致要改，
  就是大面积返工**——把方法集留到有后端实现经验（B20F1 / B20F2）之后一次定准，
  风险最低。
- **Q4（图结构数据类的字段名与容器形态）**：`Graph` / `Node` / `Edge` 的字段名与容器
  形态最终定成什么？ → **A**：字段清单**逐字冻结**为 ——
  `Graph.nodes: tuple[Node, ...]` / `Graph.edges: tuple[Edge, ...]`；
  `Node.id`（节点名）/ `Node.name`（别名，缺省归一为 id）/ `Node.metadata`（可选附加信息）；
  `Edge.source` / `Edge.target` / `Edge.data: str | None`（边上的标签）/ `Edge.conditional: bool`。
  理由：保留上游 `langchain_core.runnables.graph`
  的**核心字段名**（`id` / `name` / `source` / `target` / `conditional`）作兼容锚点，
  同时**砍掉**装对象引用的 `data`（上游那里装的是可调用对象 / pydantic 对象，
  freegraph 的纯数据纪律装不下），容器用**不可变元组**（与不可变记录自洽）。
  > **2026-11-26 · 上游对齐批次 P4（回溯修订 · 发起者裁定）**：`Edge` 的第四个字段
  > **原名 `condition`**，**已改名**为上游的**同一槽位同名 `data`**
  > （上游 `langchain_core/runnables/graph.py:75`），字段**顺序**亦与上游
  > （`:71` / `:73` / `:75` / `:77`）**同名同序**；**类型收窄**保留
  > （上游 `Stringifiable | None` ⇒ 本版 `str | None`）⇒ **DIFF · 非更严**。
  > 依据 = 宪法原则 XI「照抄的三条纪律 ① **逐字**照抄（含上游的**命名**）」+
  > 上游对齐审计 B2F1 **P-14**（该差异原登记为 **① 类 · 照抄可消除** ⇒ **已消除**）。
  > ⚠️ 上面「**砍掉**装对象引用的 `data`」一句**仅指 `Node.data`**（装可调用对象 /
  > pydantic 对象）⇒ **`Edge` 的 `data` 槽位保留但收窄为 `str | None`**（只装标签）。

  > **上游对照 · `Edge` 字段集（2026-11-26 · 上游对齐批次 P4）**
  > —— 上游 `langchain_core.runnables/graph.py:68-78`（核实环境 `langchain-core 1.8.4`）：
  >
  > | 上游字段（`path:行号`） | 上游类型 | 本版字段 | 本版类型 | 判词 |
  > |---|---|---|---|---|
  > | `source`（`:71`） | `str` | `source` | `str` | **同名同义** |
  > | `target`（`:73`） | `str` | `target` | `str` | **同名同义** |
  > | `data`（`:75`） | `Stringifiable \| None` | **`data`** | `str \| None` | **同名同槽位** · **类型收窄** ⇒ **DIFF（非更严）** |
  > | `conditional`（`:77`） | `bool` | `conditional` | `bool` | **同名同义** |
  >
  > ⇒ **四字段同名同序**（**无**「多一个位」）；**唯一**残留差异 = `data` 的**类型收窄**
  > （上游可装任意可字符串化对象 ⇒ 本版只装**标签**）。
  > ⇒ 上游对齐审计 B2F1 **P-14** 的「`Edge` 用 `condition` 代替 `data`」**① 类已消除**。
- **Q5（`Checkpointer` 协议的冻结粒度）**：检查点协议在本 feature 冻结到多细（只冻结方法名
  与语义，还是连参数与返回结构一起定死）？ → **A：只冻结「方法名 + 语义 + 最小约束」**——
  恰为六个方法；读写面 MUST 能承载**检查点标识**；载荷 MUST 为**纯数据**；
  **参数与返回结构挂起 B14F1**。理由：风险最低——现在钉死形状，后期大概率返工；
  且 B14F1（内存）/ B15F1（SQLite）两个后端一起给出经验后再定形状更准；
  本 feature 仍守住「六方法齐全」这个可判定判据。冻结表 C19 标「协议面已冻结 /
  载荷形状挂起（B14F1）」。
  > **B2F1 第六轮复核补充（2026-11-06 · 发起者裁定）**：**冻结粒度上调为
  > 「方法名 + 语义 + 参数名 + 最小约束」**——**方法名与参数名已冻结**（逐字按
  > `data-model.md` §2.2：`get_tuple` / `list` / `put` / `put_writes` /
  > `delete_thread` / `get_next_version`，首参名 `config`、类型 `RunConfig`，
  > `delete_thread` 的参数名 `thread_id`、类型 `str`），理由同 Q8 的参数名裁定
  > （协议签名不写死参数名即无法实现，静态类型检查 SC-004 与对外文档都需要确切签名）；
  > **挂起的只有返回类型与载荷形状**（仍归 B14F1）。冻结表 C19 的标注相应改为
  > 「**已冻结 / 载荷形状挂起（B14F1）**」。
- **Q6（`Span` 数据类的字段清单与字段名）**：`Span` 的字段最终定成什么？ → **A：11 字段
  逐字冻结** —— `id`（span 唯一标识）/ `name`（span 名）/ `attributes`（属性，命名对齐
  `gen_ai.*`）/ `parent`（**父 span 的 `id`**，无父为空）/ `start_time` / `end_time`
  （UTC ISO-8601 字符串）/ `context`（附加上下文），**外加必带四项** `thread_id` /
  `run_id` / `node`（节点名）/ `checkpoint_id`。理由：三个 `_id` 名字是宪法原则 VII 与
  Q8 §3.4.1 已写死的；补 `id` 是因为「父级」必须靠**标识**引用（放对象引用则 JSON
  序列化落地不了，C27 第 ③ 条作废）；`node` 与既有 `Node.id`（节点名）对齐，
  避免同一概念两个词。
- **Q7（`Store` 协议的寻址形态与冻结粒度）**：`Store` 的「命名空间」长什么样（层级元组
  还是点分字符串）？ → **A：只冻结语义层** —— 恰为六个方法；命名空间 = **层级路径**
  （多段），键 = 字符串；取值 = **纯映射**（可 JSON 序列化）；**具体载体形态与
  `batch` 的操作表示挂起 v2**（v1 无实现）。理由：与 Q3 / Q5 一致的取舍——v1 无任何实现
  会用到这个形状，此刻定死只有返工风险、没有收益；「命名空间是层级路径」这一层语义
  已足够让 freechain 做设计输入。（注：上游存在**两套**并存口径——长期存储接口用层级
  元组 `langgraph/store/base/__init__.py:71`，检查点命名空间用字符串，freegraph 暂不
  选边，待有实现经验再定。）
  > **B2F1 第六轮复核补充（2026-11-06 · 发起者裁定）**：**冻结粒度上调为
  > 「方法名 + 语义 + 参数名 + 最小约束」**——**方法名与参数名已冻结**（逐字按
  > `data-model.md` §2.4：`get` / `search` / `put` / `delete` / `list_namespaces` /
  > `batch`；`namespace` / `key` / `value` / `namespace_prefix` / `prefix` / `ops`）；
  > **挂起的只有命名空间的载体类型与 `batch` 的操作表示**（仍归 v2）。
  > **参数名逐字对齐上游（兼容锚点 · 2026-11-06 第六轮复核核实）**：`search` 的首参名为
  > **`namespace_prefix`**、`list_namespaces` 的首参名为 **`prefix`**——二者是**上游
  > LangGraph 1.2.11 的原样命名**（核实 `langgraph/store/base/__init__.py`
  > `search(self, namespace_prefix, /, …)` / `list_namespaces(self, *, prefix=None, …)`），
  > freegraph **刻意逐字镜像**（D-09 的「保留上游核心名作兼容锚点」原则）⇒
  > **MUST NOT** 为「一个概念一个名字」而改名（① 改之即偏离上游；② 两者连**参数形态**都不同
  > ——`search` 的是位置参数、`list_namespaces` 的是关键字参数，本就不是同一个参数位）。
  > **上游的这个命名分歧在此显式登记**（宪法原则 VIII 的证据纪律）。
- **Q8（`CompiledGraph` 各方法的返回类别）**：编译产物协议里各方法返回什么、查不到状态时
  返回空值还是抛异常？ → **A：冻结到「方法名 + 语义 + 返回类别 + 参数名（占位名）」** ——
  `invoke` → **完整状态字典**；`stream` → **事件迭代器**（元素为纯数据字典，mode 取值为
  字符串，枚举归 B8F2）；`get_graph(xray=False)` → **`Graph`**；
  `get_state` → **状态快照，查不到时返回空值**（不抛异常）；
  `get_state_history` → 状态快照迭代器；`update_state(config, values, as_node=None)` →
  **状态快照**（**参数顺序同属冻结面**——逐字见 `data-model.md` §2.5）。**行为细节**归各自实现 feature（`invoke` → B7F3、`stream` → B8F2、
  状态查询 → B15F1、`update_state` → B16F1）。理由：与前三轮取舍一致；返回类别是
  freechain 写适配层的**最低必需信息**（再少就写不了）；「查不到返回空值、不抛异常」
  与本项目「不抛无谓异常、让上层兜住」的基调一致。
  > **B2F1 复核补充（2026-11-06 · 文档一致性复核）**：**参数名**原挂起各实现 feature，
  > 但协议签名**不写死参数名即无法实现**（静态类型检查 SC-004 与对外文档都需要确切签名），
  > 且四个下游 feature 各自实现在即、改名成本高 ⇒ 改为**参数名按
  > `data-model.md` §2.5 的签名**冻结**为**占位名**（`input` / `config` / `stream_mode` /
  > `xray` / `as_node`）；**行为语义**仍挂起；下游确需改名者走**契约修订**流程
  > （见 Assumptions「协议冻结的粒度」），MUST NOT 就地改型。
  > ⚠️ **回溯修订（B16F1 · 2026-11-23 · 拆分而不删）**：`update_state` 的**返回类别**自 B16F1 起
  > 改为 **`RunConfig`**（可继续执行的新分支 config），`config` 注解放宽为
  > `RunConfig | Mapping[str, Any] | None`；**参数名 / 顺序不变**，其余五方法与字段面零改动。
  > 原冻结注记保留为历史；新口径见 `specs/b16f1-update-state-time-travel/spec.md` 裁定 1 / R-1。
- **Q9（span 的「开始 → 结束」两次回调收到什么）**：两次回调收到的是不是同一个对象？
  → **A：`Span` 冻结为不可变记录** —— 开始回调收到「`end_time` 为空」的实例，
  结束回调收到**同 `id`、`end_time` 已填的新实例**，两次**按 `id` 配对**。
  理由：守住纯数据纪律（与 B1F1 已冻结的「不可变记录 + 字段级相等语义」一致）；
  「开始时的快照不会被事后改写」是可断言的性质（B19F1 的嵌套与配对测试依赖它）；
  配对正好复用已冻结的 `Span.id` 字段。
- **Q10（公开符号清单的冻结方式）**：契约层对外暴露的符号清单要不要在 spec 里逐字
  列出？ → **A：spec 逐字列出本 feature 新增的 10 个公开符号**，并声明**完整**清单
  （含 B1F1 已有的 8 个，共 18 个）的**唯一权威仍是 `contracts/public-api.md`**
  （沿用 B1F1 已定的口径）。理由：spec 自包含地写死「新增了什么」，冻结记录可直接引用；
  而完整清单**不复制**进 spec，避免两处手工维护漂移。新增 10 个 = `NodeFunc` /
  `Checkpointer` / `TraceSink` / `Store` / `CompiledGraph` / `Graph` / `Node` / `Edge` /
  `Span` / `TraceQuery`。
- **Q11（`TraceQuery` 的字段名）**：trace 查询请求结构的字段最终叫什么？ → **A：沿用
  span 侧已冻结的字段名口径** —— `run_id` / `thread_id` / `node`（与 span 侧**同名**）
  + `start_time` / `end_time`（时间范围，**UTC ISO-8601 字符串**，与 span 的起止字段同名）。
  五个字段**全部可空、可组合**；全空 = 取全部。理由：一个概念在项目里只有一个名字，
  是本项目「术语纪律」最省心的做法；时间字段名与 span 侧同名后，用户从 span 上读到
  的时间可直接当过滤条件用，零转换。
- **Q12（公开数据类的哈希语义）**：`Graph` / `Node` / `Edge` / `Span` 能不能放进 `set`
  或当字典的键？   → **A：明确不可哈希**，只保证「字段级相等」；文档 MUST 写明，
  用户需按 `id` 等标识自行去重。理由：这些类型含映射型容器（`metadata` /
  `attributes` / `context`），要可哈希就得把 Q4 / Q6 刚定下的字段清单推翻重做；
  「含容器的数据记录不可哈希」是常规代价（B1F1 的 `StateSnapshot` 早已如此并写进文档）。
  > **逐类理由（第五轮复核补记 · 2026-11-06）**：`Edge` 四字段**全是标量**、
  > `Graph` 的不可哈希来自**元素不可哈希**——二者并非「含映射字段」，
  > 故「不可哈希」对这两类**不是**「含映射字段」的自然结果，而是一条**显式约定**
  > （`Edge` 须显式 `__hash__ = None`，`Graph` 随元素不可哈希）——**逐类说明见 FR-006**。
- **Q13（四份交付物的落盘位置）**：冻结对照表 / 冻结记录 / 公开符号清单 / 人工验证记录
  分别落到哪些文件？ → **A：沿用仓库现成惯例** —— 公开符号清单（18 个）+ C1–C27 冻结
  对照表 + 冻结记录**合并**落 `specs/b2f1-contracts-protocols/contracts/public-api.md`
  （沿用 B1F1 的 `contracts/` 目录惯例），该文件 MUST 声明**取代**
  `specs/b1f1-contracts-core/contracts/public-api.md`（后者作为 B1F1 的历史快照保留、
  不再是权威）；人工验证记录落 `harness/verification/B2F1/manual-verification.md`。
  理由：不新增目录结构、与 B1F1 的交付形态对称，且「符号面 + 冻结状态」放同一文件最便于
  审计（对照表每一行都能指向同文件里的符号定义）。

### Session 2026-12-04

- **Q1（async 契约签名的冻结范围）**：B2F1 本轮（契约层 · 第 4 步）是否冻结 async 协议签名
  （`aget_tuple` / `aput` / `astream` / `ainvoke` …），还是只冻结 sync 签名？
  → **A：本轮只冻结 sync 协议签名**（Checkpointer 全方法 / Store `batch` /
  CompiledGraph 新参数，见 Q2–Q4 的最终裁定）；**async 签名留 B30F1**
  （COMPAT 串行第 29 步 ·「同步 API 冻结后」，随实现一起冻结，避免「现在冻结、
  25 步后大改」的返工风险）；B2F1 在 spec 中**登记 B30F1 为 async 契约 owner**
  并写明验收判据（见增量章节 FR-201）。
  理由：与 COMPAT 串行顺序一致；同时显式登记 owner，不留 v1 缺口
  （「v1 对齐全部 runtime」的圆满定义不因排期而破）。
  ⇒ **历史口径注记**：契约文件 / data-model 中「freegraph v1 无 async ⇒ 契约层
  MUST NOT 声明 async 成员」的表述是 **B2F1 交付时点**的历史基线——自 v1 圆满清单
  （2026-11-26 · v2 取消）起 **async 属 B30F1（v1）**，「v2 / 永不」措辞作废；
  但**本增量（B2F1 契约补全）仍不新增 async 成员**（签名冻结归 B30F1）⇒
  现行代码零改动，无即时冲突。
- **Q2（`Checkpointer` 新增 5 方法的签名粒度）**：`config_specs` / `get` / `prune` /
  `get_delta_channel_history` / `with_allowlist` 用什么粒度冻结？
  → **A：5 个都纳入协议；方法名 + 关键参数名逐字对齐上游 1.2.11**
  （`config_specs` / `get(config)` / `prune(thread_ids, *, strategy=)` /
  `get_delta_channel_history(*, config, channels)` / `with_allowlist(extra_allowlist)`）；
  **载荷 / 返回类型用 `Any` 占位**（同现有 4 个非逐字方法的做法）；**纯抽象、无默认实现**
  （freegraph 既有取舍）；**实现归 B14F1 / B15F1**。⇒ `Checkpointer` 已是 23 符号之一、
  只增方法 ⇒ **不破 G7 冻结面**。同时**更正 FR-002 的「六方法」漂移**为
  「现有八 + v1 新增五 = 恰为十三」（与契约 `public-api.md` / `COMPAT.md` 的八方法一致
  并前推）。理由：契约先行（下游 B14F1 / B15F1 可对稳定契约实现）；
  `Any` 占位与既有先例自洽、不扩符号面。
- **Q3（`Store.batch` 的操作表示）**：`batch` 契约本轮如何处理？
  → **A：B2F1 冻结 `batch` 的方法签名**（方法名 + **`ops` 参数名逐字对齐上游 1.2.11** ·
  `langgraph/store/base/__init__.py:733`）；**操作表示继续用 `Any` 占位**
  （细化归 **B31F1**）；**登记 B31F1 为 owner**（v1 · 串行第 20 步）。
  ⇒ `Store` 六方法不变、**不破符号面**。旧「挂起 v2」措辞**作废**（v2 已取消 ·
  2026-11-26 裁定）——`batch` 实现与 ops 细化均归 **B31F1（v1）**；
  `abatch` 归 **B30F1**（与 Q1 联动）。理由：与 Q2 的「Any 占位 + 实现 owner」
  同构；契约先行且不扩符号面。
- **Q4（`CompiledGraph` 的新参数）**：`stream(version=, subgraphs=)` /
  `get_state(subgraphs=)` / `update_state(task_id=)` 如何冻结？
  → **A：冻结为 additive 关键字参数**（keyword-only、带缺省 · 缺省行为与现状一致
  ⇒ **不破既有调用方**）；参数名与缺省逐字对齐上游 1.2.11
  （`pregel/main.py:2655` 的 `version="v1"` / `subgraphs=False` · `:1392` 的
  `subgraphs=False` · `:2515` 的 `task_id=None`）；实现 owner 逐条登记——
  **B8F2**（`version=` / `subgraphs=` / `stream_events` · v2 信封 `{type, ns, data}`）、
  **B15F1**（`get_state(subgraphs=)` · 运行期关联 **B27F1**）、
  **B16F1**（`update_state(task_id=)` + `bulk_update_state` / `StateUpdate`）；
  `astream_events` 归 **B30F1**。⇒ 零新增公开符号、G7 = 23 不变。
  导出链契约支撑（事件流 → LangFuse）以 FR-204 的字段清单冻结
  （v2 信封 / `run_id`+`thread_id` 共享 / fan-out 描述符 5 键 / `ns` 承载
  `checkpoint_ns`）。
- **Q5（L1 符号冻结面 · G7 / 23）**：本轮契约补全是否需要新增公开符号？
  → **A：零新增公开符号**——全部补充都是「既有协议（`Checkpointer` / `Store` /
  `CompiledGraph` 均已在 23 符号内）**增方法 / 增参数**」，载荷类型用 `Any` 占位
  （Q2 / Q3 / Q4 的一致裁定）；若实现 feature（**B14F1 / B16F1 / B31F1**）届时
  确需新数据类（`StateUpdate` / `ChannelHistory` / batch ops 类型等），由
  **那个 feature** 自行承担「**破 23 符号冻结面 + 发起者追认**」。
  ⇒ 本轮 **G7 = 23 不变**、`tests/contracts/test_architecture.py` **零改动**
  （其 `:515` / `:1615` 的「清单解析符号数 == 23」断言保持恒绿）。
  理由：冻结面是硬约束、必须在 spec 定清（不留 plan 阶段漂移）；新数据类本属
  实现 feature 的载荷、不该在契约补全轮扩面。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - freechain 只靠协议实现自己的持久化后端 (Priority: P1)

作为 freechain（LangChain 替代层）的开发者，我希望能拿到 freegraph 的**检查点协议**，
从而把 freegraph 产生的快照与待写入数据写进**我自己的**存储（比如 freechain 自带的
数据库层），而不必等待 freegraph 提供某种特定后端——以便跨仓库分层真正成立
（freechain 只依赖契约，不依赖 freegraph 的内部实现）。

**Why this priority**: 持久化是 freechain 的第一落地场景；若协议面缺失，freechain
只能等 freegraph 的具体后端就绪（或反向依赖 freegraph 内部模块），跨仓库分层即告失效。

**Independent Test**: 实现一个**只声明协议方法**的假检查点后端（不继承任何 freegraph
基类），把它交给静态类型检查器断言「是该协议的实例」，并断言运行时结构化子类型检查
同样接受它——即算独立交付。

**Acceptance Scenarios**:

1. **Given** 一个仅声明协议方法的假检查点后端，**When** 交给静态类型检查器判定，**Then** 判定通过（类型检查器接受其为该协议实例），且判定不要求显式继承。
2. **Given** 上述假后端，**When** 用运行时结构化子类型判定，**Then** 判定通过（用户无需显式继承即可满足协议）。
3. **Given** 一个**缺少其中任一方法**的假后端，**When** 做结构化子类型判定，**Then** 判定失败（协议面是「方法集合齐全」而非「鸭子类型宽松通过」）。
4. **Given** 只有 freegraph 基础包的环境（未装任何 LangChain 家族包），**When** 导入协议，**Then** 导入成功，依赖闭包为空集。

---

### User Story 2 - 上层注入自己的可观测接收端 (Priority: P2)

作为用户，我希望能传入一个实现了**可观测协议**的对象来接收运行轨迹，从而把 freegraph
的运行过程接到我已有的日志系统——以便我不必让 freegraph 引入任何 SDK 或服务。

**Why this priority**: 「不注入即零开销零外呼」是本项目的红线（宪法原则 I / IV）；
协议面是这条红线的落点，没有它，上层只能被迫接受 freegraph 自带的可观测形态。

**Independent Test**: 实现一个假接收端，收集「span 开始 / span 结束」两类回调，
断言它通过静态类型检查与运行时结构化子类型判定，并断言回调成对（异常路径下同样成对）。

**Acceptance Scenarios**:

1. **Given** 一个假接收端，**When** 交给静态类型检查器判定，**Then** 判定通过，且判定不要求显式继承。
2. **Given** 该假接收端，**When** 运行时发出「span 开始」与「span 结束」，**Then** 两次回调均被收到且携带同一个运行标识（一次运行一个运行标识）。
3. **Given** 一个**缺少「当前 span」方法**的假接收端，**When** 做结构化子类型判定，**Then** 判定失败。
4. **Given** **未注入**接收端的一次运行，**When** 检查回调次数与外部可见行为，**Then** 回调次数为 0、无任何出站、行为与注入前完全一致。

---

### User Story 3 - 图结构可被外部读取与绘制 (Priority: P3)

作为用户，我希望能拿到一个**自有类型**的图结构对象（节点 + 边），以便我自己渲染图、
生成文档配图或对图结构做结构断言（例如在 CI 里断言「3 个节点、2 条边」）——以便我不必
为了看一眼图结构就把 LangChain 家族拖进依赖树。

**Why this priority**: 图结构类型是本项目**唯一必须"重写而非复用"**的 LangChain 特有件；
复用即把 `langchain-core` → `langsmith` 拖回依赖树，直接破红线。

**Independent Test**: 构造一个含若干节点与边的图结构对象，断言它暴露节点集合与边集合、
集合元素是本层定义的纯数据类，且节点名 / 别名 / 边起止 / 边类型信息可读——即算独立交付。

**Acceptance Scenarios**:

1. **Given** 一个图结构对象，**When** 读取其节点集合与边集合，**Then** 两个集合均非空且元素为本层定义的纯数据类（不是外部类型）。
2. **Given** 一个带别名的节点，**When** 读取该节点，**Then** 节点名与别名均可读且互不混淆。
3. **Given** 一条普通边与一条条件边，**When** 读取边的起点 / 终点 / 类型，**Then** 起点终点为节点名、类型可区分普通边与条件边。
4. **Given** 一个未安装 LangChain 家族任一包的环境，**When** 导入并使用图结构类型，**Then** 全程成功，且依赖闭包不含任何 LangChain 家族包。

---

### User Story 4 - 契约清单可被一次性冻结与审计 (Priority: P4)

作为 freegraph 的维护者，我希望能拿到一份**逐条可判定**的契约冻结对照表（清单 C1–C27
每一条标注「已冻结 / 挂起」，D11 的修订条目另标「修订」），以便对外宣布「契约已冻结」有据可依；
作为 freechain 的设计者，我希望能查到**本地 trace 存储与查询**（C27）以及
**会话标识 / 运行标识的职责划分**（C22 / C23 字段约定）已经落到具体类型上，
以便据此设计，不必再逐条协商。

**Why this priority**: 与 P1 协议面同属「契约存在」这一层——协议面交付「可插拔的接口」，
冻结对照表交付「可被审计的契约全集」；二者共同构成后续 30 个 feature 的协作基础。

**Independent Test**: 在契约层中逐条查证 C27 的请求 / 返回结构与 C22 / C23 的字段约定
（运行标识不进运行配置的字段清单、span 必带四项关联键），再核对冻结对照表覆盖
C1–C27 全部条目且无遗漏——即算独立交付。

**Acceptance Scenarios**:

1. **Given** 契约层已交付，**When** 查询本地 trace 存储与查询的请求 / 返回结构，**Then** 两者均为本层定义的纯数据类型且可 JSON 序列化。
2. **Given** 运行配置类型，**When** 读取其字段清单，**Then** 「会话标识」在清单内、「单次运行标识」不在清单内。
3. **Given** span 类型的字段，**When** 逐项读取，**Then** 会话标识 / 单次运行标识 / 节点名 / 检查点标识四项均可读。
4. **Given** 冻结对照表，**When** 核对条目数，**Then** 覆盖清单 C1–C27 全部条目，每条均标注「已冻结 / 挂起」（D11 的 4 条修订另标「修订」）且无遗漏。

---

### User Story 5 - 跨仓库接手方能凭契约独立实现任何一项可插拔能力 (Priority: P5)

作为 freechain 或第三方集成方的开发者，我希望能**只拿到契约层**（不接触 freegraph 的
内部实现）就为「持久化 / 可观测 / 长期存储」三项能力各写一份自己的实现，
以便我的实现与 freegraph 未来换后端、改实现**互不影响**。

**Why this priority**: 这是「协议 + 纯数据」纪律的**端到端证明**——若三项协议不能被
同一份零依赖夹具同时实现，说明协议面之间存在耦合，跨仓库分层随时会破。

**Independent Test**: 一份**零内部依赖**的自测夹具同时实现检查点 / 可观测 / 长期存储
三项协议，通过静态类型检查与运行时结构化子类型判定；并在无任何 LangChain 家族包的
环境中导入契约层断言依赖闭包为空集——即算独立交付。

**Acceptance Scenarios**:

1. **Given** 一份同时实现三项协议的夹具，**When** 交给静态类型检查器，**Then** 三项协议全部判定通过。
2. **Given** 同一份夹具，**When** 用运行时结构化子类型判定逐项判定，**Then** 三项全部通过。
3. **Given** 一个只装了 freegraph 基础包的环境，**When** 导入契约层并使用三项协议，**Then** 导入成功、依赖闭包为空集、无任何副作用。

---

### Edge Cases

- **`Node` 一词的归属（已裁定）**：节点函数协议与图结构节点元素曾同名。现裁定：
  **图结构节点元素 = `Node` / `Edge`**（B22F1 依赖其名），**节点函数协议 = `NodeFunc`**。
  → 公开符号面 MUST NOT 出现第二个 `Node` 含义；后续 feature MUST NOT 复用 `NodeFunc`
  指代别的概念。
- **协议名只有名字、没有签名细节**：本 feature MUST 冻结到**「方法名 + 语义 + 参数名 +
  最小约束」级**（**方法名与参数名已冻结**——协议签名不写死参数名即无法实现；返回类型 /
  载荷 / 命名空间载体等**未冻结部分的粒度按协议分别裁定**，见各协议的 FR 与 Clarifications）——
  否则「契约冻结」名不副实；但**不实现任何方法体**——协议全是抽象方法，导入契约层
  不产生任何行为。
- **协议带默认实现 vs 纯抽象**：若为协议方法提供默认实现，则「实现方只声明部分方法」
  会静默通过结构化子类型判定，掩盖缺实现——本 feature 采用**纯抽象**（无默认实现）。
- **结构化子类型判定的宽松性**：结构化子类型判定只比对**方法名是否存在**，不比对签名
  ——因此「缺一个方法」必须判失败、「签名写错」判不出来。后者由静态类型检查承担
  （见 User Story 1 / 2 的独立验收）。
- **图的节点集合与边集合的元素类型**：MUST 是本层定义的纯数据类；
  MUST NOT 是「外部库的结构类型」——否则等于把依赖拖回来。
- **图结构数据类承载「图展示名」**：节点名唯一（C13）；`Node.name` 是**附加展示信息**，**不是 C25 节点注册别名**（C25 已正式作废），
  MUST NOT 与节点名互相覆盖；别名缺省时的可判定语义 MUST 明确（缺省 = 与节点名同值）。
- **条件边的信息承载**：条件边 MUST 能表达「这是条件边」以及条件信息；
  普通边与条件边 MUST 可区分——否则上层无法渲染分支。
- **未注入可观测接收端**：协议面 MUST NOT 引入「默认实现一个空接收端」的做法
  ——那是行为，属 B19F1；本 feature 只保证「不注入即无回调、无出站」。
- **检查点协议与「检查点标识」**：C23 要求 span 必带「检查点标识」，故检查点协议的
  读写面 MUST 能承载该标识；但其**具体载体形状**在本 feature 只冻结「是纯数据」，
  细化归 B14F1（见 Assumptions）。
- **单次运行标识由谁生成**：MUST 由运行时层生成，**MUST NOT** 进运行配置的字段清单
  （C22 · D11 已冻结）——因此本 feature MUST NOT 往运行配置上加任何字段。
- **「会话标识」缺省**：会话标识可为空（未指定会话）；单次运行标识 MUST NOT 为空。
- **span 的父子关系与 JSON 可序列化**：span 的 `parent` MUST 是**父 span 的标识（字符串）**
  而非对象引用——否则 C27 的「请求 / 返回结构 MUST JSON 可序列化」落不了地，
  嵌套调用树也须靠标识而非对象引用还原。
- **span 的时间字段形态**：起止时刻 MUST 用 **UTC 的 ISO-8601 字符串**（与
  `StateSnapshot.created_at` 同口径），避免各生产者各写各的格式导致时间线排序出错。
- **trace 存储与查询协议的方法体**：本 feature **不**定义该协议（Q3 裁定），
  实现与协议面归 B20F1 / B20F2；本 feature 只交付其请求 / 返回的**纯数据结构**。
- **协议层读环境变量**：契约层 MUST NOT 读任何环境变量（`LANGSMITH_*` / `LANGCHAIN_*` 等），
  MUST NOT 发起任何出站请求。
- **协议层 import 内部模块**：契约层内部相对导入合法；指向顶层 `freegraph` 或包外
  `freegraph.*` 的导入 MUST NOT 出现（B1F1 已定的口径，本 feature 沿用）。
- **同名第三方包劫持**：契约层的公开符号 MUST 使用包内绝对解析（`from .x import y`），
  MUST NOT 被环境中的同名字符串劫持。
- **下游拿到协议后想扩展**：协议**不提供**基类继承链（架构纪律 PD-1）——扩展靠组合
  或结构化子类型判定，不靠继承。
- **查询一个从未跑过的会话的状态**：`get_state` MUST 返回**空值语义**（空快照），
  MUST NOT 抛异常（Q8 裁定）——用户脚本不必到处兜异常；「空快照」的字段取值规则由
  B15F1 细化，但「不抛异常」这一条本 feature 已冻结。
- **`update_state` 写入的归属节点名不合法**（指向不存在的节点）：本 feature 只冻结
  「接受『待写入值 + 归属节点名』」这一形状，**校验规则归 B16F1**。
- **接收端在开始时把 span 存进列表，事后想补结束时刻**：MUST NOT 依赖「回头改那个对象」
  ——`Span` 不可变（Q9），结束时刻在**同 `id` 的新实例**上；接收端若需要完整记录，
  应在结束回调时用新实例覆盖或另存（按 `id` 配对）。
- **想把节点或 span 放进 `set` 去重**：MUST 失败（不可哈希，Q12）——用户须按
  `id` / `node` 等标识字段自行去重（例如 `{n.id for n in graph.nodes}`）。

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 系统 MUST 以**协议**（标准库的类型协议机制）定义**节点函数协议 `NodeFunc`** ——
  节点函数契约：`Callable[[StateDict], StateDict | Command | list[Command | StateDict] | None]`
  （入参为稀疏状态字典，返回部分状态字典 / 命令原语 / **命令列表** / 空值）。协议 MUST 支持**运行时结构化子类型判定**，
  用户无需显式继承即可满足。
  > **命名裁定（Q1）**：节点函数协议名为 **`NodeFunc`**；`Node` 一词专指**图结构节点元素**。
  > **⚠️ 回溯修订（2026-11-11 · B9F1 · 发起者特批 · 破 L1 冻结面）**：原口径为
  > `StateDict | Command | None`（**三形态**）⇒ **增补「命令列表」**（`list[Command | StateDict]`）
  > ⇒ **四形态**。**理由**：① 上游 LangGraph 的 `ToolNode` **自身即返回命令列表**
  > （多个工具各返回一个 `Command` ⇒ 汇总成列表返回 · `prebuilt/tool_node.py:890-920` 实测）
  > ⇒ freegraph **须与上游同款**；② 「命令列表」**不引入写者竞争**（一个节点的产出 · 按**列表顺序**
  > 串行生效）且**覆盖型通道的同轮重复写显式失败**（`InvalidChannelUpdateError`；上游同款：
  > `last_value.py:56-64` 的 `INVALID_CONCURRENT_GRAPH_UPDATE`）⇒ 语义**安全且可复现**；
  > ③ 协议 MUST 与运行时**一致**（否则「用 `NodeFunc` 标注的节点」在**类型层**无法表达列表返回）。
  > **不变**：C5 / C6 的**条目本身**（Q8 §3.4 为唯一权威）**一字未动**；变更的只是
  > `NodeFunc.__call__` 的**承载签名** ⇒ **G7 / G8 恒绿**（符号**集合**与**数量**不变）。

- **FR-002**: 系统 MUST 以协议定义**检查点协议 `Checkpointer`** ——
  MUST 支持运行时结构化子类型判定。MUST 只定义**类型与语义**，MUST NOT 提供任何方法体。
  **方法集（2026-12-04 增量修订 · 现行口径 · 恰为十三）**：
  `get_tuple` / `list` / `put` / `put_writes` / `delete_thread` / `delete_for_runs` /
  `copy_thread` / `get_next_version`（**现有八** · 快照取回 / 历史列举 / 快照写入 /
  待写入数据写入 / 会话删除 / 按运行删除 / 会话复制 / 版本号生成）
  \+ `config_specs` / `get` / `prune` / `get_delta_channel_history` / `with_allowlist`
  （**v1 新增五** · 见 FR-202 · 上游 `langgraph 1.2.11` ·
  `langgraph/checkpoint/base/__init__.py:219,227,374,582,713`）。
  > **历史基线（2026-11-06 · 已非规范）**：交付时点的方法集为「**恰为六个**」
  > （`get_tuple` / `list` / `put` / `put_writes` / `delete_thread` / `get_next_version`）；
  > **2026-11-12 上游对齐 P3** 增 `delete_for_runs` / `copy_thread` 为**八**
  > （契约 `public-api.md` §1.1 与 `COMPAT.md` 已同步 · **本条 FR 当时未跟进 = 已登记的漂移**）；
  > **2026-12-04 增量**（Q2 裁定 = A · FR-202）扩为**十三**。旧「六方法」口径仅作历史记录，
  > **不再具规范性**。
  **冻结粒度（Q5 裁定 · 2026-11-06 复核修订 · 2026-12-04 增量沿用并扩展）**——
  本 feature 冻结**方法名 + 语义 + 参数名 + 最小约束**：
  ① 方法集合**恰为**上述十三个（不多不少 · **集合相等**判定 · FR-007 口径）；
  ② **方法名与参数名冻结**——现有八逐字按 `data-model.md` §2.2
  （首参名 `config`、类型 `RunConfig`；`delete_thread` 的参数名 `thread_id`、类型 `str`；
  `delete_for_runs` 的参数名 `run_ids`；`copy_thread` 的参数名
  `source_thread_id` / `target_thread_id`）；v1 新增五**逐字对齐上游 1.2.11** 的
  方法名 + 关键参数名（FR-202 ①），载荷 / 返回类型以 `Any` 占位（FR-202 ②）——
  **参数名同属冻结面**（协议签名不写死参数名即无法实现，静态类型检查 SC-004 与对外文档
  都需要确切签名）；
  ③ **返回结构与快照 / 待写入数据的载荷形状挂起 B14F1** 细化（本 feature
  MUST NOT 为其新增专属载荷数据类）；
  ④ 读写面 MUST 能承载**检查点标识**（C23 要求 span 必带它）；
  ⑤ 快照 / 待写入数据的载荷 MUST 为**纯数据**（可 JSON 序列化）。

- **FR-003**: 系统 MUST 以协议定义**可观测接收端协议 `TraceSink`** —— 方法集合恰为
  `on_span_start` / `on_span_end` / `current_span`（span 开始 / span 结束 / 当前 span）。
  MUST 支持运行时结构化子类型判定；`current_span` 在无当前 span 时 MUST 返回空值语义
  （MUST NOT 抛异常）。
  **回调载荷语义（Q9 裁定）**：① `Span` MUST 是**不可变记录**；② `on_span_start`
  收到「`end_time` 为空」的实例；③ `on_span_end` 收到**同 `id`、`end_time` 已填的新实例**；
  ④ 两次回调 MUST 按 `id` 配对（同一次 span 的两次回调 `id` 相同）；
  ⑤ 开始时收到的实例 MUST NOT 在事后被改写（其 `end_time` 始终为空）。

- **FR-004**: 系统 MUST 以协议定义**长期存储协议 `Store`** —— 方法集合恰为
  `get` / `search` / `put` / `delete` / `list_namespaces` / `batch`，
  按「(命名空间, 键)」二元组寻址。MUST 支持运行时结构化子类型判定。
  **本 feature MUST 只定义协议，MUST NOT 提供任何实现**。
  契约条目 C20 仍**冻结**（它是 freechain 的设计输入）。
  > **⚠️ 2026-12-04 增量修订（现行口径）**：旧口径「v1 无长期存储实现、该能力
  > **实现后补（v2）**」中的「v2」措辞**作废**——**v2 已取消**（2026-11-26 发起者裁定 ·
  > `COMPAT.md` v1 圆满清单）：**`Store` 实现归 B31F1（v1 · 串行第 20 步）**
  > （`MemoryStore` / `Runtime.store` / `compile(store=)` 生效）；
  > `batch` 的**操作表示细化**同归 **B31F1**（FR-203 · `Any` 占位保持）。
  > 「本 feature（B2F1）不提供实现」这一边界**不变**。
  **冻结粒度（Q7 裁定 · 2026-11-06 复核修订）**：本 feature 冻结**方法名 + 语义 + 参数名 +
  最小约束** ——
  ① 方法集合**恰为**上述六个；② **方法名与参数名逐字按 `data-model.md` §2.4 冻结**
  （`get` / `search` / `put` / `delete` / `list_namespaces` / `batch`；`get` / `put` / `delete`
  的参数名 `namespace` / `key`（`put` 另有 `value`）、`search` 为 `namespace_prefix`、
  `list_namespaces` 为 `prefix`（**逐字镜像上游 LangGraph 1.2.11 的命名分歧**，见 Q7 的
  第六轮复核补充）、`batch` 为 `ops`（**上游同款** · FR-203 ·
  上游 `langgraph/store/base/__init__.py:733`）；**载体类型**以 `Any` 占位）；③ 命名空间 = **层级路径**（多段组成），**键 = 字符串**；
  ④ 取值 MUST 为**纯映射**（可 JSON 序列化）；⑤ 命名空间的**具体载体形态**（层级元组 /
  点分字符串）已于 **2026-11-12 上游对齐 P3 收紧为 `tuple[str, ...]`**（上游同款）；
  `batch` 的**操作表示**的细化归 **B31F1（v1）**（原「挂起 v2」措辞作废 · FR-203）；
  本增量 MUST NOT 为其新增专属数据类（不破 23 符号面）。

- **FR-005**: 系统 MUST 定义**编译产物协议 `CompiledGraph`** —— 编译产物的对外能力面
  恰为 `invoke` / `stream` / `get_graph` / `get_state` / `get_state_history` /
  `update_state`（执行 / 流式执行 / 图结构导出 / 当前状态 / 状态历史 / 状态更新）。
  MUST 支持运行时结构化子类型判定。
  **冻结粒度与返回类别（Q8 裁定）**：本 feature 冻结**方法名 + 语义 + 返回类别
  + 参数名（占位名）** ——
  ① `invoke` → **完整状态字典**；  ② `stream` → **事件迭代器**（**元素类型 = `dict[str, Any]`**（纯数据字典）；**mode 取值为字符串
  或字符串序列**（`str | Sequence[str]`，逐字签名见 `data-model.md` §2.5）；
  mode 的**枚举全集**归 **B8F2**）；③ `get_graph(xray=False)` → **`Graph`**
  （保留 `xray` 关键字，子图实现属 v2）；④ `get_state` → **状态快照**，**查不到时返回
  空值**（MUST NOT 抛异常）；⑤ `get_state_history` → **状态快照迭代器**；
  ⑥ `update_state(config, values, as_node=None)` → **状态快照**（接受「运行配置 + 待写入值
  + 归属节点名」）。**参数的名称与顺序同属冻结面**（逐字见 `data-model.md` §2.5）。
   > **2026-12-04 增量注记**：③ 的「子图实现属 v2」为历史口径——子图运行期归
   > **B27F1（v1 · 串行第 22 步）**（`xray` 穿透依赖 B27F1）；② `stream` 增
   > `version=` / `subgraphs=`、④ `get_state` 增 `subgraphs=`、⑥ `update_state` 增
   > `task_id=`（additive 关键字参数 · FR-204）。
  **参数名 = 冻结的占位名**（B2F1 复核裁定 · 逐字见 `data-model.md` §2.5）：
  各方法的参数名以 `data-model.md` §2.5 的签名**冻结**（`input` / `config` /
  `stream_mode` / `xray` / `as_node`）——理由：协议签名不写死参数名即无法实现，
  静态类型检查（SC-004）与对外文档都需要确切签名。
  **实现细节**（行为语义）MUST 挂起各自实现 feature（`invoke` → B7F3、
  `stream` → B8F2、状态查询 → B15F1、`update_state` → B16F1）；
  下游确需改参数名者 MUST 走**契约修订**流程，MUST NOT 就地改型。
  > ⚠️ **回溯修订（B16F1 · 2026-11-23 · 拆分而不删）**：⑥ 的**返回类别**自 B16F1 起
  > 由「状态快照」改为 **`RunConfig`**；原注记保留为历史。新口径见
  > `specs/b16f1-update-state-time-travel/spec.md` 裁定 1 / R-1。
  > **⚠️ 2026-12-04 增量修订（FR-204 · 只增参数、不破既有）**：`stream` 增
  > **`version=`**（缺省 `"v1"`）与 **`subgraphs=`**（缺省 `False`）、`get_state` 增
  > **`subgraphs=`**（缺省 `False`）、`update_state` 增 **`task_id=`**（缺省 `None`）
  > ——三组均为 **additive 关键字参数**（逐字对齐上游 `langgraph 1.2.11` ·
  > `pregel/main.py:2655 / :1392 / :2515`）；参数名冻结面由
  > `input` / `config` / `stream_mode` / `xray` / `as_node` **扩展**为再含
  > `version` / `subgraphs` / `task_id`；实现 owner：B8F2 / B15F1（+B27F1 运行期）/
  > B16F1（async 归 B30F1）；既有调用方零破坏。
  > **⚠️ 2026-12-10 销账注记（B8F2 增量 · 拆分而不删）**：`stream` 的 `version=` /
  > `subgraphs=` 行为实现**已交付**（v2 统一信封 E-19 · `subgraphs=True` 二元元组 ·
  > 显式失败销账 · FR-038 / FR-039 · v1 缺省路径零回归 FR-042）；`stream_events` 已经
  > 契约修订进入方法集（**六 → 七** · 只承载 v3 · X-7 · 返回 `GraphRunStream` · 契约层
  > 29 → 30）；**余量**：`get_state(subgraphs=)` / `update_state(task_id=)` 仍为显式失败
  > （owner 不变 · research D-27）；async（`astream_events` 等）→ B30F1。

- **FR-006**: 系统 MUST 定义**图结构数据类** —— `Graph`（图）/ `Node`（图节点元素）/
  `Edge`（边元素）。MUST 是**纯数据类**（不可变记录 + 字段级相等语义），MUST NOT 复用
  任何外部库的图结构类型（复用即把 LangChain 家族拖回依赖树，直接破红线）。
  **类型名 MUST 恰为 `Graph` / `Node` / `Edge`**（B22F1 的 SC-004 已按此写死）。
  **字段清单 MUST 逐字冻结为**（Q4 裁定）：
  - `Graph.nodes: tuple[Node, ...]`（节点集合）/ `Graph.edges: tuple[Edge, ...]`（边集合）
    —— **不可变元组**，元素为本层定义的纯数据类；
  - `Node.id: str`（**节点名**，唯一）/ `Node.name: str | None = None`（**别名**，缺省
    **归一为 `id`**——构造后恒为字符串）/ `Node.metadata: Mapping[str, Any]`（可选附加信息，
    可为空映射；构造期**浅拷贝**）；
  - `Edge.source: str`（起点节点名）/ `Edge.target: str`（终点节点名）/
    `Edge.data: str | None`（边上的**标签**；非条件边时为空）/
    `Edge.conditional: bool`（是否条件边）—— **字段顺序与上游
    `langchain_core.runnables.graph.Edge`（`:71` / `:73` / `:75` / `:77`）同名同序**
    （2026-11-26 · 上游对齐批次 P4 回溯修订：第四字段原名 `condition`，**已改名**
    为上游同槽位同名的 `data`；**类型收窄**保留 ⇒ 上游 `Stringifiable | None`
    ⇒ 本版 `str | None` ⇒ **DIFF · 非更严**）。
  MUST NOT 引入承载**对象引用**的字段（如上游 `Node` 的 `data`——装可调用对象 /
  pydantic 对象——纯数据纪律装不下；⚠️ **`Edge` 的 `data` 槽位只装 `str | None`**）。
  **相等与哈希语义（Q12 裁定）**：MUST 保证**字段级相等**（同字段值 → 相等）；
  MUST **不可哈希**（放入 `set` / 作字典键 MUST 失败）——`Node` / `Span` 因**含映射字段**，
  `Graph` 因**元素不可哈希**；**`Edge` 四字段全为标量**，dataclass 会自动生成 `__hash__`，
  故 MUST 靠**类体显式 `__hash__ = None`** 达成不可哈希（依据见 `data-model.md` §4.3）；
  用户按 `id` 等标识自行去重。

- **FR-007**: **全部**协议 MUST 支持运行时结构化子类型判定（`runtime_checkable` 语义），
  以便用户无需显式继承即可满足协议；且协议 MUST 为**纯抽象**（MUST NOT 提供会掩盖
  「缺实现」的默认方法体）。
  > **方法集的判定口径**：方法集合以**集合相等**判定；**MUST NOT** 把「成员的**定义顺序**」
  > 纳入冻结面——`typing.Protocol` 的成员集合是 `set`（CPython 3.11 / 3.12 实测：
  > `{'c','b','a'}`），其迭代顺序随 `PYTHONHASHSEED` 变化 ⇒ 按序断言必然 flaky。

- **FR-008**: 契约层 MUST NOT import 任何 freegraph 内部模块（运行时 / 图定义 / 持久化 /
  可观测等）；MUST NOT import `langchain` / `langchain-core` / `langgraph*` / `langsmith`。
  包**内部**相对导入合法（沿用 B1F1 口径）。

- **FR-009**: 系统 MUST 在本层落 **C27（本地 trace 存储与查询）**的**数据契约面**：
  ① **请求结构** —— 过滤条件：**运行标识** / **会话标识** / 时间范围 / 节点名，
  **四者可组合**、且**可全空**（空过滤器 = 取全部）；② **返回结构** —— 结果集合
  （span 列表）；③ 请求与返回结构 MUST **JSON 可序列化**（纯数据，不含不可序列化
  对象）；④ **「存储与查询 MUST 经由同一协议、后端可替换」**这一约束 MUST 以文字形式
  记入冻结记录与冻结对照表（协议面**挂起**，归 **B20F1**）；⑤ 表结构 / 文件格式 MUST
  视为**内部实现细节**（对外只暴露查询面）。
  **请求结构字段清单（Q11 裁定 · 逐字冻结 · 恰好 5 个）**：`run_id` / `thread_id` /
  `node`（**与 span 侧同名**）/ `start_time` / `end_time`（时间范围，**UTC ISO-8601
  字符串**，与 span 的起止字段同名）；五字段**全部可空、可组合**，全空 = 取全部。
  > **范围裁定（Q3）**：本 feature **MUST NOT** 定义「存储与查询」协议本身（第五个协议）
  > ——协议面此刻定死，后续 feature 增多导致要改即是大面积返工。

- **FR-010**: 系统 MUST 把 **C22 / C23 的字段约定**落进契约层的类型定义：
  ① **会话标识** = 会话级，由**运行配置**承载；**单次运行标识** = 运行级，由**运行时**
  在每次运行开始时生成，**MUST NOT** 进运行配置的字段清单（运行配置的字段清单已在
  B1F1 冻结为四字段，本 feature MUST NOT 增删）；② **span 必带四项**：会话标识 /
  单次运行标识 / 节点名 / 检查点标识（四项 MUST 可读；未挂检查点时检查点标识为空）；
  ③ 流式事件与可观测接收端收到的 span MUST **共享同一** 运行标识 / 会话标识。
  > **判定边界**：③ 是**跨 feature 的行为约定**——本 feature **零运行时**，故只以**契约文字**
  > 冻结（记入 `contracts/public-api.md` §2 的 C22 / C23 行与 §3 冻结记录）；
  > 其运行时断言分别归 **B8F2**（`stream` 事件）与 **B19F1**（`TraceSink` 接入）。
  > **归属裁定（Q2）**：**span 的纯数据类型由本 feature 冻结**（B18F1 只负责生产行为）；
  > span 的 `parent` MUST 为**父 span 的标识（字符串）**，起止时刻 MUST 为
  > **UTC 的 ISO-8601 字符串**——两者共同保证 span 可 JSON 序列化（C27 前提）。
  >
  > **字段清单（Q6 裁定 · 逐字冻结 · 共 11 字段）**：
  > `id`（span 唯一标识）/ `name`（span 名）/ `attributes`（属性，命名对齐 `gen_ai.*`）/
  > `parent`（**父 span 的 `id`**，无父为空）/ `start_time` / `end_time`（UTC ISO-8601
  > 字符串，`end_time` 未结束为空）/ `context`（附加上下文）+ **必带四项**
  > `thread_id`（会话标识，可空）/ `run_id`（单次运行标识，**MUST NOT** 为空）/
  > `node`（节点名）/ `checkpoint_id`（检查点标识，未挂检查点时为空）。
  > **不可变性（Q9 裁定）**：`Span` MUST 是**不可变记录**（字段不可改、字段级相等语义）；
  > `end_time` 在 span 结束前为空，结束后由**新实例**承载（见 FR-003 的回调载荷语义）。
  > **哈希语义（Q12 裁定）**：MUST **不可哈希**（放入 `set` / 作字典键 MUST 失败），
  > 只保证字段级相等。

- **FR-011**: 契约层 MUST **零**第三方运行时依赖（基础安装的依赖闭包 MUST 为空集）、
  MUST NOT 引入任何可选依赖（不得引入 Pydantic 等）；MUST NOT 读任何环境变量；
  MUST NOT 发起任何出站请求。

- **FR-012**: 全部公开符号 MUST 能**一次性取到**（导入契约层即可取到全部协议与数据类）；
  公开符号面 MUST **无同名歧义**（一个名字只对应一个含义）、MUST 可被静态类型工具
  完整解析（含嵌套注解，不出现未解析的字符串注解）；随发行产物发布类型标记文件
  （PEP 561）沿用 B1F1 既有形态。
  **新增符号清单（Q10 裁定 · 逐字冻结 · 恰好 10 个）**：本 feature MUST 新增且 MUST NOT
  超出以下公开符号 —— `NodeFunc`（节点函数协议）/ `Checkpointer`（检查点协议）/
  `TraceSink`（可观测接收端协议）/ `Store`（长期存储协议）/ `CompiledGraph`（编译产物协议）/
  `Graph`（图结构）/ `Node`（图节点元素）/ `Edge`（边元素）/ `Span`（span 类型）/
  `TraceQuery`（trace 查询请求结构）。  **完整清单（新增 10 个 + B1F1 已有 8 个 = 18 个）
  的唯一权威仍为 `contracts/public-api.md`**（沿用 B1F1 的口径），本 feature MUST 更新
  该清单；本 spec **不复制**完整清单（避免两处手工维护漂移）。
  **权威文件的位置（Q13 裁定）**：唯一权威 = `specs/b2f1-contracts-protocols/contracts/public-api.md`
  （本 feature 新建），其 MUST 声明**取代**
  `specs/b1f1-contracts-core/contracts/public-api.md`（后者作为 B1F1 的历史快照保留）。

  > ⚠️ **回溯注记（2026-11-13 · 上游对齐批次 P3 · 发起者已批准）**：本条记述的「**18 个**」
  > 是 **B2F1 交付时点**的公开符号面（8 + 10）⇒ **批次 P3**（`harness/proposals/上游对齐审计.md`
  > §3 · P3-2 / P3-4 / P3-5）把该面**扩为 20 个**（新增 `Interrupt` · `PregelTask` · **上游同款**）⇒
  > ⇒ **本条的判据一字未改**（FR-012 的「新增符号清单恰好 10 个」**不变** · G7 的「新增集合
  > == FR-012 的 10 个」子句**不变**）⇒ **只是「面」的总数由 18 变 20** ⇒
  > ⇒ **当前权威 = `contracts/public-api.md` §0（20 个）** ⇒ **不改写历史**（本条保留 18 的
  > 交付时点记述）· **登记见 `specs/b12f1-concurrency-errors/spec.md` 的 R-10**。

- **FR-013**: 本 feature MUST 产出**契约冻结对照表** —— 覆盖契约清单 **C1–C27 全部条目**，
  **「状态」列 MUST 为二态**（取值**恰为** `已冻结` / `挂起`，MUST NOT 带「已冻结（协议面）」这类
  限定词——限定词归「备注」列），并以**独立的「修订」列**标注 **D11 的修订条目**
  （C17 / C22 / C23 / C27；取值 `—` 或 `D11`，非空项 MUST **恰为** 这 4 条；**修订为正交标注，
  不计入「已冻结 / 挂起」的二态统计**），无遗漏；并 MUST 落**冻结记录**，至少写明四件事：
  ① C27 条目已落契约层（数据面已冻结、协议面挂起 B20F1）；② span 必带四项已在类型
  定义中体现；③ 单次运行标识的生成职责归属运行时层、不进运行配置；
  ④ **本 feature 的三项裁定**（① **命名**：`NodeFunc` / `Node` / `Edge` —— 「`Node`」一词此后
  **唯一**指图结构节点元素；② **范围**：C27 **不落**第五个协议（协议面挂起 B20F1）；
  ③ **粒度**：各协议的冻结粒度见 FR-002 / FR-004 / FR-005 —— 行为细节挂起各自实现 feature）。
  **落盘位置（Q13 裁定）**：冻结对照表 + 冻结记录 + 公开符号清单（18 个）MUST **合并**
  落 `specs/b2f1-contracts-protocols/contracts/public-api.md`（唯一权威文件，MUST 声明
  取代 B1F1 的同名文件）；MUST NOT 散落在多处。

- **FR-014**: 协议语义与上游同名能力的对应关系 MUST 附**来源**（契约条目号 /
  上游源码路径:行号）；本 feature MUST 产出**人工验证记录**，落
  `harness/verification/B2F1/manual-verification.md`（Q13 裁定 · 沿用 B1F1 的
  `harness/verification/` 惯例），内容须逐条核对 A1–A4 四项验收判据。
  > **无上游同名能力者怎么附来源**（B2F1 第二轮复核裁定 · 2026-11-06）：`NodeFunc` /
  > `TraceSink`（及数据类里的 `Span` / `TraceQuery`）在上游**没有同名能力** ⇒ 以
  > **契约条目号**（C5 / C6、C23 / C24、C27）作为来源，并注明「无上游同名符号」——
  > **MUST NOT** 指向一个不相干的上游位置充数（违反宪法原则 VIII 的证据纪律）。

- **FR-015**: 本 feature 新建的**每一个源文件 MUST 携带署名头**（宪法原则 X，
  格式沿用 B1F1 既有约定）；范围含仓库内新增的测试文件（例外清单沿用 B1F1）。

- **FR-016**: 本 feature MUST **只交付类型**：MUST NOT 实现任何协议的方法体、
  MUST NOT 实现任何长期存储后端、MUST NOT 接入可观测接收端、MUST NOT 定义公开门面
  （门面属 B2F2）、MUST NOT 引入子图实现、MUST NOT 定义「存储与查询」协议。
- **FR-017**: 本 feature MUST 在 `README.md` 的「API 兼容矩阵」章节**补入本层新增的
  10 个公开符号**（`NodeFunc` / `Checkpointer` / `TraceSink` / `Store` /
  `CompiledGraph` / `Graph` / `Node` / `Edge` / `Span` / `TraceQuery`），**逐符号**给出
  「对应上游符号 / 等价程度（行为等价 / 部分等价 / 不支持）/ 差异说明」，并附**上游源码
  来源**（`路径:行号`）；既有 8 行的内容 MUST NOT 改动。
  > **来源落位（2026-11-06 复核裁定）**：兼容矩阵**保持 4 列**（既有 8 行逐字不动 ⇒ 同表列数
  > 必须一致，**MUST NOT** 为来源单开一列）；「有上游同名符号者」的来源行号
  > **写进该行的「差异说明」单元格末尾**（与说明文字以 `；` 分隔）。
  **全库**兼容矩阵的**补全与定稿归 B24F1**——本 feature 只负责**填入本层内容**
  （宪法原则 X「每个扩展 API 兼容面的特性 MUST 更新两份清单」+ B1F1 FR-016 的既有口径）。
  `THIRD_PARTY_NOTICES` 因本 feature **零**新增第三方依赖，**无需新增登记**。
  > **来源标注的例外口径（B2F1 第二轮复核裁定 · 2026-11-06）**：本层 10 个符号中，
  > `NodeFunc` / `TraceSink` / `Span` / `TraceQuery` **在上游没有同名符号**——
  > 上游对应物是「以普通 `dict` 调用的节点函数」、LangChain 的 `callbacks` / `tracers`、
  > `RunTree` 之类的**非同名**物 ⇒ 该 4 行 MUST 在「对应上游符号」列写
  > 「**无上游对应**（自由设计）」，在差异说明列注明**契约条目号**
  > （C5 / C6、C23 / C24、C27），**MUST NOT** 硬凑行号（凑一个不相干的上游位置会
  > 污染证据纪律，违反宪法原则 VIII）；其余 6 行 MUST 附 `路径:行号`。
  > 该口径与 SC-021、门禁 G8、`contracts/public-api.md` §1.1 / §5 第 11 条**同口径**。

### 需求 ↔ 成功标准 追溯表

> 「每条 FR 都有可判定的验收口径」的索引。**判据**列为该 FR 的主要判定方式
> （SC 编号见下节；A1–A4 为验收判据）。
>
> **A1–A4 的定义**：**A1 协议齐全** / **A2 契约层可被单独消费** / **A3 ARCH-2 通过**
> （零内部依赖 + 零 `langchain*` import）/ **A4 D11 已批准且三项修订全部落地**
> ——原文见 feature 提示词 `harness/features/B2F1_四类协议与图数据类.md` §6
> （= 立项书 §5.2 的 B2F1 小目标），判据 ↔ SC 的映射见
> `specs/b2f1-contracts-protocols/quickstart.md` §4。

| FR | 主题 | 对应 SC | 主要判据 |
|---|---|---|---|
| FR-001 | 节点函数协议 `NodeFunc` | SC-001 / SC-004 / SC-007 | A1 |
| FR-002 | 检查点协议 `Checkpointer` | SC-001 / SC-004 / SC-007 | A1 |
| FR-003 | 可观测接收端协议 `TraceSink` | SC-001 / SC-004 / SC-007 / SC-008 / SC-016 | A1 |
| FR-004 | 长期存储协议 `Store`（只定义、无实现） | SC-001 / SC-004 / SC-007 | A1 |
| FR-005 | 编译产物协议 `CompiledGraph` | SC-001 / SC-007 / SC-015 | A1 |
| FR-006 | 图结构数据类 `Graph` / `Node` / `Edge` | SC-001 / SC-010 / SC-013 / SC-019 | A1 |
| FR-007 | 结构化子类型判定 + 纯抽象 | SC-007 / SC-008 | A1 |
| FR-008 | 零内部依赖 / 零 LangChain import | SC-002 / SC-003 | A2 / A3 |
| FR-009 | C27 数据契约面（请求 / 返回 + 约束） | SC-001 / SC-005 / SC-011 / SC-018 | A4 |
| FR-010 | C22 / C23 字段约定落地 | SC-005 / SC-011 / SC-014 / SC-016 / SC-019 | A4 |
| FR-011 | 零第三方依赖 / 零出站 / 零环境变量 | SC-002 | A2 |
| FR-012 | 公开符号面一次性可取 + 无同名歧义 + 新增 10 符号清单 | SC-001 / SC-010 / SC-017 | A1 |
| FR-013 | 冻结对照表（C1–C27）+ 冻结记录 | SC-006 / SC-020 | A4 |
| FR-014 | 证据来源 + 人工验证记录 | SC-012 / SC-020 | A1–A4 逐条核对 |
| FR-015 | 源文件署名头 | SC-009 | 静态扫描 |
| FR-016 | 只交付类型、无行为 | SC-008 | A1 |
| FR-017 | 兼容矩阵**填入本层 10 个符号** + 上游来源 | SC-021 | A1 |
| FR-201 | （增量）async 契约归属 B30F1 | SC-022 / SC-023 / SC-025 | 契约断言 + 文档守卫 |
| FR-202 | （增量）`Checkpointer` 恰为十三方法 | SC-022 | 集合相等 + 签名快照 |
| FR-203 | （增量）`Store.batch` 签名冻结 | SC-023 | 集合相等 + 签名快照 |
| FR-204 | （增量）`CompiledGraph` 新参数 + 导出链 —— ✅ **2026-12-10 B8F2 增量行为实现已销账**（`stream(version=)` / `stream(subgraphs=)` 显式失败销账 · `stream_events` + `GraphRunStream` 落地 · 契约层 29 → 30 · T-8 · 余量 `get_state(subgraphs=)` / `update_state(task_id=)` 仍显式失败 → B15F1+B27F1 / B16F1 · 详见 `specs/b8f2-stream-modes/` 增量节） | SC-024 / SC-025 | 签名快照 + 文档守卫 |
| FR-205 | （增量）G7 = 23 不变 | SC-026 | `__all__` 集合相等 |

### Key Entities

- **节点函数协议（`NodeFunc`）**: 节点函数的契约 —— `f(state) -> 部分状态 | 命令原语 | 空值`；
  协议面（鸭子类型）由执行内核消费；对应契约 C5 / C6；**命名经 Q1 裁定**
  （`Node` 专指图结构节点元素）。
- **检查点协议（`Checkpointer`）**: 快照 + 历史 + 待写入数据的持久化面；
  **十三个方法**（2026-12-04 增量 · 现行口径：现有八 `get_tuple` / `list` / `put` /
  `put_writes` / `delete_thread` / `delete_for_runs` / `copy_thread` /
  `get_next_version` + v1 新增五 `config_specs` / `get` / `prune` /
  `get_delta_channel_history` / `with_allowlist` · FR-202）；对应契约 C19；
  实现归 B14F1（内存）/ B15F1（SQLite）。
  > **历史基线**：交付时点为「六方法」（2026-11-06）→ 八（2026-11-12 P3）→
  > **十三**（2026-12-04 增量）；旧「六方法」记述不再具规范性。
- **可观测接收端协议（`TraceSink`）**: span 推送接收端（回调式，非拉取式）；
  三个方法（`on_span_start` / `on_span_end` / `current_span`）；对应契约 C23 / C24；
  接入归 B19F1。
- **长期存储协议（`Store`）**: 按「(命名空间, 键)」寻址的长期记忆面；六个方法
  （`get` / `search` / `put` / `delete` / `list_namespaces` / `batch`）；
  命名空间 = **层级路径**、取值 = **纯映射**（具体载体形态挂起 v2 · Q7）；
  对应契约 C20；**v1 只定义协议、无实现**。
  > **2026-12-04 增量注记**：「挂起 v2」为历史口径——命名空间载体已于 2026-11-12 P3
  > 收紧为 `tuple[str, ...]`（上游同款）；`batch` 操作表示细化与 `Store` 实现均归
  > **B31F1（v1）**（FR-203）；本条其余内容（六方法 / 寻址语义 / 纯映射取值）不变。
- **编译产物协议（`CompiledGraph`）**: 编译产物的对外能力面；六个方法
  （`invoke` / `stream` / `get_graph` / `get_state` / `get_state_history` /
  `update_state`）；返回类别已冻结（Q8）——完整状态字典 / 事件迭代器 / 图结构 /
  状态快照 ×3；对应契约 C10 / C11 / C12 / C13。
  > **2026-12-04 增量注记**：`stream(version=, subgraphs=)` /
  > `get_state(subgraphs=)` / `update_state(task_id=)` 三组 **additive 关键字参数**
  > 由本增量冻结（FR-204 · 上游同款参数名与缺省）；实现 owner：B8F2 /
  > B15F1（运行期关联 B27F1）/ B16F1；既有调用方零破坏。
- **图结构数据类（`Graph` / `Node` / `Edge`）**: 图结构的自有类型 —— 字段清单逐字冻结
  （Q4）：`Graph.nodes: tuple[Node, ...]` / `Graph.edges: tuple[Edge, ...]`；
  `Node.id`（节点名）/ `Node.name`（别名，缺省归一为 id）/ `Node.metadata`；
  `Edge.source` / `Edge.target` / `Edge.data`（边上的标签）/ `Edge.conditional`
  （⚠️ **2026-11-26 上游对齐 P4**：第四字段原名 `condition`，**已改名**为上游同槽位同名的
  `data` · **类型收窄**为 `str | None`）；
  对应契约 C13 / C14 / C15（C25 已正式作废）；**必须自有重写**，不得复用外部库类型；
  **不得有承载对象引用的字段**（上游的 `data` 被砍）；**不可哈希**（Q12）。
- **span 类型（`Span`）**: 可观测事件的数据载体 —— **11 字段逐字冻结**（Q6）：
  `id` / `name` / `attributes` / `parent`（父 span 的 id）/ `start_time` / `end_time` /
  `context` + **必带四项** `thread_id` / `run_id` / `node`（节点名）/ `checkpoint_id`；
  **不可变记录**（Q9）——结束由「同 id 的新实例」承载，两次回调按 `id` 配对；
  **不可哈希**（Q12），只保证字段级相等；
  对应契约 C23 / C24 与数据格式 DF4；**类型面经 Q2 裁定归本 feature**，生产行为归 B18F1。
- **trace 查询请求结构（`TraceQuery`）**: C27 的请求载体 —— **5 字段逐字冻结**（Q11）：
  `run_id` / `thread_id` / `node` / `start_time` / `end_time`（时间范围，UTC ISO-8601
  字符串）；全部可空、可组合，全空 = 取全部；MUST JSON 可序列化。
- **trace 查询结果结构**: C27 的返回载体 —— span 列表（有序集合），MUST JSON 可序列化。
- **会话标识 / 单次运行标识**: 两级标识 —— 会话级（由运行配置承载、用户可指定）/
  运行级（由运行时生成、用户 MUST NOT 指定或覆盖、一次运行一个）；对应契约 C22 /
  C23 字段约定（D11 已冻结）。

### Out of Scope

- 不实现任何协议的方法体 —— 只有类型，没有行为（实现分别归 B14F1 / B15F1 / B19F1 /
  B20F1 / B20F2）。
- **不定义「trace 存储与查询」协议**（Q3 裁定）—— 本 feature 只落其请求 / 返回纯数据
  结构；协议面与实现归 B20F1 / B20F2。
- **不提供任何长期存储实现**（v1 无 `Store` 实现；契约 C20 仍冻结，实现后补 v2）。
  > **2026-12-04 增量注记**：「实现后补（v2）」为历史口径——**v2 已取消**，
  > `Store` 实现（`MemoryStore` / `Runtime.store` / `compile(store=)` 生效）归
  > **B31F1（v1 · 串行第 20 步）**；B2F1 自身「不提供实现」的边界不变。
- 不定义公开门面 `freegraph/graph.py` —— 属 **B2F2**。
- 不实现子图（C26）—— v1 只保 `get_graph(xray=)` 的**签名兼容**，实现属 v2。
  > **2026-12-04 增量注记**：「实现属 v2」为历史口径——子图运行期归
  > **B27F1（v1 · 串行第 22 步）**（v2 已取消 · COMPAT v1 圆满清单）；
  > B2F1 自身「不实现子图」的边界不变。
- 不定义流式 mode 的具体枚举全集（C12 的 mode 命名在 **B8F2** 落地）——本 feature 只
  冻结 `stream` 的签名形状。
- 不实现检查点后端（内存 / SQLite）、不实现本地 trace 存储与查询后端、不实现 OTLP 导出。
- 不实现 span 的**生产**行为（属 B18F1）、不实现可观测接收端的**接入**（属 B19F1）。
- 不引入 Pydantic 等可选依赖；协议一律用标准库的类型协议机制。
- 不新增第二个发行包（契约层 = 主发行包内的子模块，D1 已拍板）。
- 不改运行配置的字段清单（B1F1 已冻结的四字段）、不改状态快照的字段清单。
- 不自研图渲染 / 图片渲染（属 B22F1 / B23F1）。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 4 类协议（`NodeFunc` / `Checkpointer` / `TraceSink` / `Store`）+
  编译产物协议 `CompiledGraph` + 3 个图结构数据类（`Graph` / `Node` / `Edge`）+
  span 类型 `Span` + trace 查询请求结构 `TraceQuery` **全部就位**，且**一次导入**契约层
  即可全部取到（逐个符号断言，不缺一）。
  > **返回结构的口径**：C27 的**返回结构 = span 列表**（`list[Span]`）——**不是独立公开符号**
  > （故公开符号面仍**恰为 18 个**；查询结果集以 `Span` 承载，见 FR-009 ②）。
- **SC-002**: 契约层可被**单独消费** —— 单独导入无任何副作用（不读环境变量、不发起
  出站、不加载任何内部层模块），基础安装的**依赖闭包为空集**（零第三方依赖）。
- **SC-003**: 静态扫描断言：契约层模块的导入图中**零**条指向 freegraph 内部模块的边、
  **零**条指向 `langchain*` / `langgraph*` / `langsmith` 的边（违反即失败）。
- **SC-004**: 一个**零内部依赖**的自测夹具能**同时**实现检查点协议 / 可观测接收端协议 /
  长期存储协议三项，并通过静态类型检查（证明协议确实可被外部实现，且三者互不冲突）。
- **SC-005**: D11 的三项修订结论**全部落地可查** —— ① C27 条目在契约层可查（请求 /
  返回结构 + JSON 可序列化 + 「同一协议、后端可替换」的约束文字）；② C23 字段约定在类型
  定义中可查（span 必带四项）；③ C22 标识约定在类型定义中可查（会话标识在运行配置的
  字段清单内、单次运行标识不在）。
- **SC-006**: 契约冻结对照表覆盖 **C1–C27 全部 27 条**，「状态」列取值 **MUST 恰为**
  `已冻结` / `挂起` 二者之一（**MUST NOT** 带限定词）、**「修订」为独立列**且其非空项
  **MUST 恰为** D11 的 4 条（C17 / C22 / C23 / C27；修订为**正交标注**，
  **不计入**「已冻结 / 挂起」的二态统计），**遗漏数 == 0**；且冻结记录写明 FR-013 的四件事。
- **SC-007**: 全部协议支持运行时结构化子类型判定：完整实现的夹具判定**通过**、
  缺任一方法的夹具判定**失败**（缺方法数 == 0 时不得通过）。
- **SC-008**: 契约层**零行为**：导入契约层后不产生任何可观测副作用（无文件写入、
  无网络、无后台线程）；全部协议方法**无默认实现**（协议面不含任何可执行方法体）。
- **SC-009**: 本 feature 新建的源文件 **100%** 携带署名头（静态扫描可判定）。
- **SC-010**: 公开符号面**无同名歧义**：契约层导出的符号中不存在两个含义不同的同名符号
  （名称冲突数 == 0；`Node` 只指图结构节点元素），且每个符号的类型注解可被标准类型
  自省工具完整解析。
- **SC-011**: span 与 trace 查询请求 / 返回结构 **100% 可 JSON 序列化**（`TraceQuery` 可直接序列化；
  `Span` 经 `dataclasses.asdict(span)` 后可被标准库序列化器直接序列化，不抛错）——这是 C27 的落地前提。
  **返回结构 = span 列表**（FR-009 ② / SC-001 注），故**一批 span 整体**亦 MUST 可序列化
  （断言口径：`json.dumps([<span 的纯数据形式>, ...])` 不抛错）。
- **SC-012**: **人工验证记录**已产出（落 `harness/verification/<feature>/manual-verification.md`），
  逐条核对 A1–A4 四项验收判据并给出结论；协议语义与上游同名能力的对应关系
  **100% 附来源**（无来源项数 == 0）。
- **SC-013**: 图结构数据类的**字段清单**与本 spec **逐字一致**（可逐字段断言）：
  `Graph` 两个集合 / `Node` 三个字段 / `Edge` 四个字段，字段名与类型逐一可断言；
  且**不存在**承载对象引用的字段（纯数据断言：字段值均可 JSON 序列化）。
- **SC-014**: span 的**字段清单**与本 spec **逐字一致**（11 字段，可逐字段断言），
  其中**必带四项**（`thread_id` / `run_id` / `node` / `checkpoint_id`）均可读；
  `parent` 为**标识字符串**（非对象引用）、起止时刻为 **UTC ISO-8601 字符串**
  （序列化断言：`dataclasses.asdict(span)` 可被标准库序列化器直接序列化）。
- **SC-015**: 编译产物协议六个方法的**返回类别**与本 spec **逐条一致**（可断言）：
  `invoke` → 完整状态字典；`stream` → 可迭代的事件序列（**元素类型 = `dict[str, Any]`**，
  **非** `Any`）；`get_graph` → `Graph`；`get_state` / `get_state_history` / `update_state` → 状态快照；
  > **2026-12-04 增量注记**：`update_state` 的返回类别自 B16F1 起为 **`RunConfig`**
  > （历史注记见 FR-005 / Q8 · 新口径以 `specs/b16f1-update-state-time-travel/spec.md`
  > 裁定 1 / R-1 为准）；`stream` / `get_state` / `update_state` 的新参数见 FR-204。
  且 `get_state` 的**返回类别**含**空值**（`StateSnapshot | None`）——
  即「查不到状态的会话时返回空值而非抛异常」的**协议面**已冻结。
  > **判定边界**：本 feature **零实现**（只有协议注解），故「查不到即返回空值、异常数 == 0」
  > 这条**运行时**判据归 **B15F1**（状态查询实现）判定；本 feature 只断言
  > **返回类别注解**（`get_state` 的返回注解含 `None`）——不可在本层判定的部分已显式划出，
  > 非忽略。
- **SC-016**: `Span` **不可变**（尝试改字段即失败）；开始回调收到的实例其 `end_time`
  **始终为空**（事后不被改写，断言 == 空）；结束回调收到的实例**标识相同**且
  `end_time` **已填**；两次回调按 `id` 可配对（配对成功率 100%）。
- **SC-017**: 契约层**新增**公开符号**恰好为** FR-012 所列 10 个（集合相等断言，
  多一个 / 少一个都判失败）；唯一权威文件
  `specs/b2f1-contracts-protocols/contracts/public-api.md` 的完整清单已更新为 18 个
  且与实际导出**集合相等**。
  > **判据落点（第五轮复核补记 · 2026-11-06）**：「新增恰为 **10** 个」这一子句的**机械判据**
  > = 门禁 **G7** 的「**新增集合 == FR-012 的 10 个**」子句——切分依据 = `public-api.md` §0 的
  > **分组注释**（「B1F1 已冻结的 8 个」/「B2F1 新增的 10 个」），实现落 `tasks.md` **T008**。
  > ⚠️ **回溯注记（2026-11-13 · 批次 P3）**：「**已更新为 18 个**」是 **B2F1 交付时点**的记述 ⇒
  > **批次 P3** 已把该面**扩为 20 个**（新增 `Interrupt` / `PregelTask`）⇒ ⇒ **本条的判据
  > 一字未改**（「新增集合 == FR-012 的 10 个」子句**恒成立**）⇒ ⇒ **当前权威 =
  > `public-api.md` §0（20 个）** ⇒ **不改写历史** · **登记见 `specs/b12f1-concurrency-errors/spec.md`
  > 的 R-10**。
- **SC-018**: `TraceQuery` 的**字段清单**与本 spec **逐字一致**（5 字段：`run_id` /
  `thread_id` / `node` / `start_time` / `end_time`），五字段**全部可空**且
  **可任意组合**（组合数穷举断言）；全空过滤器的语义为「取全部」；
  时间字段格式为 **UTC ISO-8601 字符串**（可序列化断言）。
- **SC-019**: `Graph` / `Node` / `Edge` / `Span` **不可哈希**（放进 `set` / 作字典键
  MUST 失败，异常数 == 0 判失败即通过）；**相等语义可用**（同字段值的两个实例相等，
  不同字段值不等）。
  **注**：`TraceQuery` **可哈希**——其五字段全为标量、无映射字段，**有意如此**，
  不属于「统一不可哈希」的四类（根因是含映射字段，不是禁令）。
- **SC-020**: 四份交付物（**公开符号清单** / **C1–C27 冻结对照表** / **冻结记录** /
  **人工验证记录**）**均已落盘且可被找到**（存在性断言）——按 Q13 裁定，前三份**合并**落
  ① `specs/b2f1-contracts-protocols/contracts/public-api.md`（含 18 个符号的完整清单
  **+** C1–C27 逐条对照 **+** 冻结记录）；第四份落
  ② `harness/verification/B2F1/manual-verification.md`（A1–A4 逐条核对结论）；
  且**权威唯一**（仓库内自称权威的公开符号清单文件数 == 1）。
- **SC-021**: `README.md` 的「API 兼容矩阵」章节覆盖本层新增的 **10 个符号**
  （逐符号断言：每个符号在矩阵中**恰有一行**，且该行含「对应上游符号 / 等价程度 /
  差异说明」三列）；  **有上游同名符号者**（`Checkpointer` / `Store` / `CompiledGraph` /
  `Graph` / `Node` / `Edge`）该行 MUST 另含**上游来源行号**（`路径:行号`，**写在「差异说明」
  单元格末尾**——兼容矩阵保持 4 列，**MUST NOT** 为来源单开一列），
  **无上游同名符号者**（`NodeFunc` / `TraceSink` / `Span` / `TraceQuery`）该行 MUST 在
  「对应上游符号」列写「**无上游对应**（自由设计）」、在差异说明列注明**契约条目号**
  （C5 / C6、C23 / C24、C27）——**MUST NOT** 硬凑行号；既有 8 行**逐字未改**
  （行数与内容断言）。
  > **判据边界**：门禁 **G8** 的机器判定与本条**同口径**
  > （见 `contracts/architecture-gates.md` G8）。

- **SC-022**（增量 · FR-201 / FR-202）: `Checkpointer` 协议成员集合与
  **十三个**方法名**集合相等**（`get_tuple` / `list` / `put` / `put_writes` /
  `delete_thread` / `delete_for_runs` / `copy_thread` / `get_next_version` /
  `config_specs` / `get` / `prune` / `get_delta_channel_history` /
  `with_allowlist` · 多一个 / 少一个都判失败）；新增五方法的方法名与关键参数名
  与上游 `langgraph 1.2.11` **逐字一致**（签名快照可判定）；协议成员中
  **async 成员数 == 0**。
- **SC-023**（增量 · FR-201 / FR-203）: `Store` 协议成员集合与**六个**方法名
  **集合相等**；`batch` 的首参名 == **`ops`**（逐字 · 上游 `:733` 同款）；
  协议成员中 **async 成员数 == 0**（`abatch` 归 B30F1）。
- **SC-024**（增量 · FR-204）: `CompiledGraph.stream` 签名含关键字参数
  `version`（缺省 `"v1"`）与 `subgraphs`（缺省 `False`）；`get_state` 含
  `subgraphs`（缺省 `False`）；`update_state` 含 `task_id`（缺省 `None`）——
  参数名与缺省值与上游 1.2.11 **逐字一致**（签名快照）；**既有调用形态
  （不带新参数）零破坏**（向后兼容断言）。
- **SC-025**（增量 · FR-201 / FR-204 的 owner 承接）: 下游 spec 的承接条款
  **齐备**（文档守卫断言）。**断言范围分两段**：
  ① **当前段（本增量落地时即可判定）**——已存在的 4 个下游 spec
  （**B8F2**（`specs/b8f2-stream-modes/`）/ **B14F1** / **B15F1** / **B16F1**）
  各含「对着本增量冻结的签名实现」的承接条款与验收判据（「下游承接登记」表
  逐行对应）；
  ② **待立项段（Deferred · 不在当前判定范围）**——**B27F1 / B30F1 / B31F1 / B35F1**
  是 COMPAT v1 圆满清单的**新 feature、spec 尚未立项**（目录不存在）⇒ 其承接条款
  （含 **B30F1** 的 async 4 条验收判据 FR-201 ①–④）以「下游承接登记」表的**登记文字**
  为准，**待各 feature 立项 spec 时兑现**；本增量 MUST NOT 为其创建文件或虚构判定。
  两段均 **MUST NOT** 出现把上述项写成「v2」的现行条款。
- **SC-026**（增量 · FR-205）: 公开符号面 **G7 = 23 不变** ——
  `freegraph.contracts.__all__` 与 `contracts/public-api.md` §0 的 23 个符号
  **集合相等**（既有断言零改动）；`tests/contracts/test_architecture.py`
  **零改动**（符号数断言恒绿）。

## Assumptions

- **契约层位置**：契约层是主发行包内的子模块（`freegraph/contracts/`），不拆独立发行包
  （D1 已拍板 2026-11-04）；本 feature 在该子模块内新增协议与数据类，MUST NOT 引入
  指向顶层包的依赖。
- **协议冻结的粒度（按协议分别裁定 · 2026-11-06 复核修订）**：本 feature 冻结到
  **「方法名 + 语义 + 参数名 + 最小约束」级** —— **方法名与参数名已冻结**（参数名同属冻结面：
  协议签名不写死参数名即无法实现，静态类型检查 SC-004 与对外文档都需要确切签名）；
  **按协议各自挂起**的只有：返回类型 / 载荷结构（`Checkpointer` → B14F1）、命名空间的载体类型
  与 `batch` 的操作表示（`Store` → v2）、行为语义（各自实现 feature）。
   > **2026-12-04 增量注记**：「`Store` → v2」为历史口径——命名空间载体已收紧为
   > `tuple[str, ...]`（2026-11-12 P3）；`batch` 操作表示细化归 **B31F1（v1）**（FR-203）；
   > `Checkpointer` 的挂起面扩展为「新增五方法的载荷 / 返回类型」（FR-202 · 仍归 B14F1）。
  **不实现方法体**。若后续 feature 需要增删方法或改签名，属**契约修订**
  （须说明「变更了什么 / 为什么 / 受影响的类型与特性 / 迁移方案」），MUST NOT 就地改型。
- **检查点协议的载荷形状**：本 feature 冻结「检查点读写面携带**检查点标识**且载荷为
  **纯数据**」这一约束 + **方法名与参数名**（Q5 裁定 + 2026-11-06 复核修订）；快照元组 /
  待写入数据的**具体字段形状与返回类型**由 **B14F1** 细化（本 feature 不新增专属载荷数据类，
  以免公开面无谓膨胀）。冻结对照表中 C19 标注为「已冻结 / 载荷形状挂起（B14F1）」。
- **长期存储协议的载荷形状**：取值为**纯映射**（可 JSON 序列化），MUST NOT 引入该协议的
  专属数据类；批量操作以「操作描述映射」表达；**方法名与参数名已冻结**，命名空间的具体载体形态
  与 `batch` 操作表示**挂起 v2**（Q7 裁定 + 2026-11-06 复核修订 · v1 无实现）。
   > **2026-12-04 增量注记**：「挂起 v2」作废——`batch` 操作表示细化与 `Store` 实现
   > 均归 **B31F1（v1）**（FR-203 · COMPAT v1 圆满清单 · 2026-11-26 裁定）。
- **编译产物协议的形状**（Q8 裁定）：返回类别已冻结 —— `invoke` 返回**完整状态字典**、
  `stream` 返回**事件迭代器**（**元素类型 = `dict[str, Any]`**）、`get_graph` 返回 **`Graph`**、
  `get_state` / `get_state_history` / `update_state` 返回**状态快照**
  （`get_state` 查不到时返回**空值**，不抛异常）；**参数名按 `data-model.md` §2.5
  冻结为占位名**（B2F1 复核裁定，见 Q8 补充），**行为细节挂起**
  `invoke` → B7F3、`stream` → B8F2、状态查询 → B15F1、`update_state` → B16F1；
  `stream` 的 mode 取值以字符串表达（枚举全集归 B8F2）；`get_graph` 保留 `xray` 关键字
  （子图实现属 v2）。
   > **2026-12-04 增量注记**：「子图实现属 v2」作废——子图运行期归 **B27F1（v1）**；
   > `stream` / `get_state` / `update_state` 的新参数见 FR-204（additive 关键字参数）。
- **协议与实现的关系**：协议**不提供基类继承链**（架构纪律 PD-1）——扩展靠组合或
  结构化子类型判定，不靠继承；用户 MUST NOT 被要求继承任何 freegraph 基类。
- **结构化子类型判定的已知局限**：结构化子类型判定只比对方法名是否存在，不比对签名 ——
  「签名写错」由静态类型检查承担，「缺方法」由结构化子类型判定承担。两者 MUST 并用
  （见 SC-004 / SC-007）。
- **span 的字段面（经 Q2 裁定归本 feature · Q6 逐字冻结）**：11 字段 = `id` / `name` /
  `attributes` / `parent` / `start_time` / `end_time` / `context` + 必带四项
  `thread_id` / `run_id` / `node` / `checkpoint_id`。属性命名对齐 OTel GenAI 语义约定
  （`gen_ai.*`），但 v1 **不引入** OTel SDK 运行时依赖（互操作归 B21F1 的可选 extra）。
  父级为**标识字符串**、时间为 **UTC ISO-8601 字符串**，二者共同保证可 JSON 序列化；
  **不可变**（Q9）——「结束时刻」由同标识的新实例承载，开始时的快照不会被事后改写。
- **运行标识的生成方**：单次运行标识由运行时层生成，MUST NOT 可由用户指定或覆盖；
  用户自带标识需求用会话标识 / 运行配置的附加信息 / 标签承担（C22 · D11 已冻结）。
- **C27 的过滤器集合**：四类过滤条件（运行标识 / 会话标识 / 时间范围 / 节点名）可组合，
  且查询 MUST 接受空过滤器（返回全部，上限与排序策略由实现 feature 决定）；
  **字段名已逐字冻结**（Q11）：`run_id` / `thread_id` / `node` / `start_time` /
  `end_time`，与 span 侧同名。
- **C27 协议面的挂起**：协议面（写入 / 查询方法集）由 **B20F1** 落 —— 本 feature 只落
  数据结构与约束文字；冻结对照表相应条目标「数据已冻结 / 协议面挂起」。
- **本 feature 不碰运行配置的形状**：运行配置的字段清单（B1F1 冻结的四字段）
  MUST NOT 增删 —— 「单次运行标识不进运行配置」这一约定以**不在字段清单中**的方式体现。
- **既有成果复用**：B1F1 已交付的状态字典 / 命令原语 / 状态快照 / 运行配置 / 异常体系
  直接复用，MUST NOT 重新定义或改动其字段。
- **字段清单的唯一权威与优先级**：本 feature 的**字段清单**（5 个数据类的字段名与类型）
  的**规范性来源 = 本 spec 的 FR-006 / FR-010 正文**（FR 是需求本体）；
  `specs/b2f1-contracts-protocols/contracts/public-api.md` §1.2 是其**唯一手工维护点**
  （供门禁 G7 / G13 解析与下游引用）；data-model / research / tasks 中的同款清单**只引用**、
  不得就地改写（避免五处并列抄写导致的漂移）。
  **优先级规则**：两处不一致时 MUST 以 **spec FR 正文**为准，并**同步修正**
  `public-api.md`（本轮复核已据此修正 `Node.name` 的类型口径：`str | None = None` +
  构造期归一为 `id`，见 FR-006）。
- **最小 Python 版本**：沿用 B1F1 结论（≥3.11；协议机制与类型自省能力均在标准库内，
  不需要额外的类型扩展包）。
- **对下游 feature 提示词的影响**（口径更新，非本 feature 的实现范围）：B18F1 的交付物
  收窄为「span **生产**行为」（类型面以本 feature 为准）；B22F1 的 `Graph` / `Node` /
  `Edge` 命名**不变**；B2F1 提示词中「4 类协议」的第 1 项名按 Q1 改为 `NodeFunc`。
  > **`CompiledGraph` 六方法的参数名冻结 ⇒ 四个下游 feature 必须以占位名为基线**
  > （**2026-11-06 全局复核补登**）：本 feature 已把参数名冻结为**占位名**
  > （`input` / `config` / `stream_mode` / `xray` / `as_node`，见 FR-005）⇒
  > **B7F3**（`invoke`）、**B8F2**（`stream`）、**B15F1**（`get_state` /
  > `get_state_history`）、**B16F1**（`update_state`）实现时 MUST 以这些占位名为基线；
  > 确需改名者走**契约修订**流程（宪法 §Governance），**MUST NOT 就地改型**。
  > ⚠️ **2026-11-22 · B15F1 回溯修订（✅ 已落地）**：`get_state` / `get_state_history` 的
  > `config` 注解**计划**自 B15F1 起放宽为 `RunConfig | Mapping[str, Any] | None`；
  > **返回类别不变**；参数名 / 空值语义不变。详见
  > `specs/b15f1-sqlite-saver-state-history/spec.md` 的 H-9 / FR-023。
  > **已完成的全局同步（2026-11-06）**：立项书 §5.4（P1 更名 `NodeFunc` + 新增 P5 /
  > DF5 / DF6 + DF4 补齐 11 字段 + 自有重写红线）· B18F1 提示词（`Span` 字段面归本
  > feature、11 字段逐字、MUST NOT 增删字段）· 立项书 §5.2 B2F1 行（补 `Span` /
  > `TraceQuery` ⇒ §5.2 与 §5.4 一致）。

## 复核记录（文档一致性复核 · 非需求条目）

> 本节记录 `/speckit.analyze` 的复核结论，**属过程记录而非需求**——刻意**不计入**
> Assumptions 的条目数（Assumptions = **16** 条）。

- **第二轮文档一致性复核（2026-11-06 · `/speckit.analyze`）**：本轮共 **22 项发现**
  （2 CRITICAL / 4 HIGH / 9 MEDIUM / 7 LOW）。**两项 CRITICAL 经判定均非本 spec 的设计缺陷**
  ——① G2 门禁的扫描范围（扩到 `tests/` 后 `import pytest` 恒违规）源于**门禁契约与任务描述**，
  spec 的 FR-008 / SC-003 本身口径正确（只约束契约层）；② 既有 G7 硬编码「恰 8 个」、
  而其更新被排到导出开始之后，属**任务排期**缺陷，spec 的 FR-012 / SC-017 已明确要求
  「与实际导出集合相等」。故**未开澄清轮**，直接就地修正 spec / plan / tasks 与契约文件。
  本轮对 **spec 正文**的改动仅三处**判据口径**（冻结面的**内容**未动）：
  ① **SC-001** 补「返回结构 = span 列表、**非独立公开符号**」；
  ② **SC-021** / **FR-017** 补「**有上游同名符号者才要求来源行号**，无对应者写
  「无上游对应」+ 契约条目号」；
  ③ 相应门禁（G7 分两段落地 / G8 口径）与 `contracts/public-api.md` §1.1 / §4 / §5
  **同步为同一口径**。
- **第三轮（全局一致性）复核（2026-11-06 · `/speckit.analyze`）**：读 `harness/proposals/立项书.md`
  与 Q8 后发现 **4 处全局漂移**（P1 仍写 `Node` / DF4 `Span` 仍写 6 字段 / 缺 `CompiledGraph`
  与图结构条目 / B18F1 提示词缺 `id`）——均**非**本 spec 的设计缺陷，已同步修正
  （详见 `plan.md` 的「全局一致性复核」小节）。
- **第四轮复核（2026-11-06 · `/speckit.analyze`）**：共 **19 项发现**
  （**0 CRITICAL** / 6 HIGH / 7 MEDIUM / 6 LOW）。**无 CRITICAL ⇒ 无 spec 设计缺陷**
  ⇒ **未开澄清轮**，直接就地修正文档。冻结面的**内容一字未动**，改动集中在四处：
  ① **FR-005 ⑥** 的 `update_state` 签名简写补上 `config`（**参数顺序同属冻结面**，
  原简写 `update_state(values, as_node=None)` 与 `data-model.md` §2.5 矛盾）；
  ② **FR-005 ②** 的 mode 类型口径与 `data-model.md` §2.5 统一为 `str | Sequence[str]`；
  ③ **SC-011** 补「返回结构 = span 列表 ⇒ 一批 span 整体亦可序列化」；
  ④ 标题与 Input 引文补齐「5 个协议 + 5 个纯数据类」口径（引文的 `Node` → `NodeFunc`）。
- **第五轮复核（2026-11-06 · `/speckit.analyze`）**：共 **14 项发现**
  （**1 CRITICAL** / 2 HIGH / 5 MEDIUM / 7 LOW）。**唯一的 CRITICAL 经判定为「任务排期缺陷」
  而非 spec 设计缺陷**——① C1：**G8 兼容矩阵门禁的测试改造在 tasks.md 中无落点**
  （spec FR-017 / SC-021 与门禁契约 G8 的口径**本就正确且一致**），且 T008 明令删除
  `PUBLIC_SYMBOLS` 常量而 `test_architecture.py:779` 仍在引用它 ⇒ 阶段 2 Checkpoint 必红；
  **处置 = 并入 T008 一并改造 G8**（不改需求正文）；② I1：`harness/prompts/guide.md` 的
  **P1 仍写 `Node`**（与 Q1 裁定撞名）——属**全局漂移**，本轮同步修正。
  > **落地中发现并修正的一处「自我引入的排序矛盾」**：把 G8 的改造放进 T008 时，若按
  > 「18 个符号逐个恰有一行」判定，则 T008~T033 之间 README 尚未补入本层 10 行 ⇒ **门禁恒红**
  > ⇒ 阶段 2 / 阶段 6 两个 Checkpoint 全都过不去。故 G8 **与 G7 同构地拆成两段**：
  > **子集段**（T008 · 始终启用）+ **集合相等段**（T033 写入 README 后启用）。
  ⇒ **未开澄清轮**（无 spec 设计缺陷），直接就地修正文档；**冻结面的内容一字未动**，
  改动集中在四处**判据口径**：① **FR-006** 的不可哈希**理由**逐类化
  （`Edge` 全为标量 ⇒ 须显式 `__hash__ = None`；`Graph` 随元素不可哈希）
  + **Q12** 补记；② **FR-013 / SC-006** 的对照表状态口径由「三态」改为
  「**已冻结 / 挂起**二态 + **修订**正交标注」（与 `public-api.md` §2 的统计行一致）；
  ③ **SC-017** 补「新增恰为 10 个」的**机械判据落点**（门禁 G7 的新增集合子句 · T008）；
  ④ `tasks.md` / `plan.md` / `architecture-gates.md` 的**计数与排期**同步（详见 plan 的
  第五轮复核小节）。

- **第六轮复核（2026-11-06 · `/speckit.analyze` · **21 项发现**
  （**0 CRITICAL** / 5 HIGH / 9 MEDIUM / 7 LOW））**：本轮把复核范围**扩到仓库现状**
  （`src/freegraph/contracts/`、`tests/contracts/test_architecture.py`、`README.md`、
  `harness/verification/`、立项书 §5.3.1 / §5.4）与**上游运行时的实测行为**
  （`typing.Protocol.__protocol_attrs__` 在 CPython 3.12.3 实测为 **`set`**）。**无 CRITICAL**
  ⇒ **未开澄清轮**，经发起者裁定两处后直接就地修正文档。**冻结面的内容除下述两处粒度
  澄清外一字未动**。
  > **发起者裁定（2026-11-06）**：① **`Checkpointer` / `Store` 的冻结粒度以
  > `data-model.md` §2.2 / §2.4 为准**——**方法名与参数名已冻结**（参数名同属冻结面），
  > 挂起的只有**返回类型 / 载荷结构**（`Checkpointer` → B14F1）与**命名空间载体类型 /
  > `batch` 操作表示**（`Store` → v2）；② **兼容矩阵的上游来源写进「差异说明」单元格末尾**，
  > **保持 4 列**（既有 8 行逐字不动 ⇒ 不可新增列）。

  | # | 裁定 | 落点 |
  |---|---|---|
  | 1 | **协议方法集改为「集合相等」判定**——`Protocol.__protocol_attrs__` 是 `set`（实测 `{'c','b','a'}`），按序断言必然 flaky；「成员定义顺序」MUST NOT 纳入冻结面 | spec FR-007 · tasks T010 ①② / T038 ① |
  | 2 | **兼容矩阵来源落位写死**（4 列 · 来源进「差异说明」末尾）⇒ 消除「新增第 5 列」与 FR-017「既有 8 行逐字不动」的冲突 | spec FR-017 / SC-021 · tasks T033 / T054 · public-api §1.1 / §5 第 11 条 |
  | 3 | **T056 改为「改造既有 `TestGateSelfCheck`」**——既有文件已含 G2 / G4 / G9 自检，T006 把 `scan_imports` 拆成两档后既有自检会「假绿 / 假红」 | tasks T006 末句 · T056 全文 |
  | 4 | **T054 的机械判据放宽为两个白名单**（10 个新符号行 + 「证据来源」小节追加行）⇒ 消除与 T033 的硬矛盾 | tasks T054 |
  | 5 | **冻结对照表「状态」列统一为二态 + 独立的「修订」列**（此前 public-api 表头写「三态」、表内带限定词、spec/tasks 写「二态 + 正交」，三套口径并存） | public-api §2 表 + 表头 · spec FR-013 / SC-006 · tasks T032③ |
  | 6 | **`Checkpointer` / `Store` 的参数名冻结**（按裁定 ①） | spec FR-002 / FR-004 · data-model §2.2 / §2.4 · tasks T012 / T013 / T015 / T043 |
  | 7 | **`test_architecture.py` 的门禁总览 docstring 纳入任务范围**（现状「八条架构门禁」+ G1–G8 表） | tasks T007 追加断言 · T008 ③ 追加条款 |
  | 8 | **`stream` 的元素类型冻结为 `dict[str, Any]`**（原 `Iterator[Any]` 与 FR-005②「纯数据字典」不等价） | spec FR-005 ② / SC-015 · data-model §2.5 · tasks T038 ④ / T039 |
  | 9 | **`Store` 的参数名逐字镜像上游**——`search` = `namespace_prefix`、`list_namespaces` = `prefix`（**上游 LangGraph 1.2.11 的原样命名**，核实 `langgraph/store/base/__init__.py`）⇒ **不改名**；上游的这个命名分歧**显式登记**（原则 VIII） | spec FR-004 / Q7 补充 · data-model §2.4 · research D-06 · tasks T013 / T015 / T043 |

  另修 6 处 LOW：public-api §2 表头「三态」→「二态 + 正交」· public-api 头部「4 类协议 + 图结构数据类」
  与「FR-001…FR-016」→「5 个协议 + 5 个纯数据类」/「FR-001…FR-017」· 契约三件套 + Phase 0/1 产物的
  **7 处标题术语**统一为「5 个协议 + 5 个纯数据类」· `quickstart.md` §2.5 的 G8 取行改为**章节内**
  （与门禁 G8 的 `COMPAT_MATRIX_PATTERN` 同口径）· T018 的 `copy.copy` 理由更正（真正不可序列化的是
  `MappingProxyType`）· checklists 的复核轮次记录补第 2 / 3 / 5 轮。**宪法无需修订**（无 MUST 违反项）。

## 依据

- 立项书 §5.2（B2F1 行）、§5.3（C1–C27 契约表）、§5.3.1（C22 / C23 字段级约定）、
  §5.4（4 类协议 + 4 种数据格式，含 DF4 `Span` 口径）、§5.5（依赖策略）、
  §5.8.1（可视化 12 项接口）、§5.8.3（三个接口缺口）、§9.1（质量门禁）、
  §12（D1 / D11 / D12 决议）。
- 宪法 `.specify/memory/constitution.md`：原则 I（零 LangSmith 依赖）、原则 II（内核纯净）、
  原则 VI（规格驱动）、原则 VII（契约清单以 Q8 为唯一权威 + 标识与关联键约定）、
  原则 VIII（证据纪律）、原则 IX（许可证与商标红线）、原则 X（文档合规义务）。
- 契约权威：`harness/reports/Q8-图运行时最小契约.md` §3.4（C1–C27）+ §3.4.1
  （C27 增补 + C22 / C23 字段约定，2026-11-05 · D11）+ §5（可执行启示）。
- 架构纪律：`harness/prompts/guide.md` §3.5（4 类协议 + 3 种数据格式 + 协议设计 5 条纪律）。
- 上游同名能力对照（证据）：检查点协议方法集 —— `langgraph/checkpoint/base/__init__.py:239`
  （`get_tuple`）/ `:253`（`list`）/ `:277`（`put`）/ `:300`（`put_writes`）/
  `:320`（`delete_thread`）/ `:692`（`get_next_version`）；长期存储协议方法集 ——
  `langgraph/store/base/__init__.py:733`（`batch`）/ `:756`（`get`）/ `:779`（`search`）/
  `:856`（`put`）/ `:937`（`delete`）/ `:946`（`list_namespaces`）；图结构类型 ——
  `langchain_core/runnables/graph.py:65`（`Edge`）/ `:95`（`Node`）/ `:255`（`Graph`）；
  编译产物能力面 —— `langgraph/pregel/main.py:845`（`get_graph`）/ `:1392`（`get_state`）/
  `:1480`（`get_state_history`）/ `:2515`（`update_state`）/ `:3783`（`invoke`）/
  `:2655`（`stream`）。
  **无上游同名符号者**：`NodeFunc` / `TraceSink` / `Span` / `TraceQuery` —— 以**契约条目号**
  为来源（C5 / C6、C23 / C24、C27），**MUST NOT** 指向不相干的上游位置
  （B2F1 第二轮复核裁定 · 与 FR-014 / FR-017 / SC-021 同口径）。
- 前置 feature 规格：`specs/b1f1-contracts-core/spec.md`（四个核心类型 + 异常体系 + 依赖纪律）。
- 相邻 feature 提示词：`harness/features/B18F1_Span数据类生产.md`（span 生产）、
  `harness/features/B19F1_TraceSink与current_span.md`（接收端接入）、
  `harness/features/B20F1_本地Trace存储JSONL.md` / `harness/features/B20F2_Trace查询API与SQLite后端.md`
  （C27 协议面与后端）、`harness/features/B22F1_get_graph与draw_mermaid.md`（图结构消费方）。
- 本 feature 提示词初稿：`harness/features/B2F1_四类协议与图数据类.md`。

## 2026-12-04 B2F1 v1.0 契约完整性（增量）

> **本节性质**：对已交付的 B2F1（协议冻结 · L1 公开符号面 23）做**增量修订**——
> 让协议签名对齐上游 LangGraph 的完整 runtime 能力面（`COMPAT.md` B2F1 行 ·
> 串行第 4 步 · 前置第 2 步 B1F1 已交付）· **只改 spec，不改 `src/` / `tests/` /
> `contracts/` / `data-model.md` / `plan.md` / `tasks.md`**（其余登记为后续回溯义务）。
> **审计镜头（发起者的 v1.0 圆满定义 · 2026-11-26 裁定）**：① runtime 是第一目标
> （v1 对齐上游全部 runtime 能力 · **不允许留给 v2**）；② 可视化三点——图可导出
> mermaid / **运行时事件流数据可导出**（可加载到 LangFuse 等第三方平台）/ 不亲自实现
> 交互式 IDE 但**必须留下可调用的钩子 / 接口 / SDK**；一句话：**数据可导出、可被调用**。
> **B2F1 的边界（关键）**：本 feature 是**契约层**——只有类型、没有行为；本节只**冻结
> 协议签名**，一切 runtime 缺口逐条登记到 **v1 owner**（B8F2 / B14F1 / B15F1 / B16F1 /
> B27F1 / B30F1 / B31F1 / B35F1），**MUST NOT 写成「v2」**。
> ⚠️ `harness/reports/图框架的行业定位.md` §6.3「Store 不进 v1 / IDE 属 v2（B26）」是
> **旧定位**，已被 `COMPAT.md` 的 v1 圆满清单取代——**Store 实现归 B31F1（v1）**、
> **IDE 只留 SDK 归 B34F1（v1）**；报告仅取「可视化三层」与「数据面」的分析框架。

### 决策记录（Session 2026-12-04 · 澄清结论）

| # | 决策点 | 裁定 | 落点 |
|---|---|---|---|
| Q1 | async 契约签名的冻结范围 | **A：本轮只冻结 sync 签名；async 签名登记 B30F1 为 owner** | FR-201 |
| Q2 | Checkpointer 新增 5 方法的签名粒度 | **A：5 个都纳入；方法名 + 关键参数名逐字对齐上游 1.2.11；载荷/返回 `Any` 占位；纯抽象；实现归 B14F1 / B15F1；不破 23 符号面** | FR-202 · FR-002（六→八→十三 更正） |
| Q3 | `Store.batch` 的操作表示 | **A：冻结方法签名（`ops` 逐字对齐上游）；操作表示 `Any` 占位（细化归 B31F1 · v1）；登记 B31F1 为 owner；不破符号面** | FR-203 · FR-004（「挂起 v2」作废） |
| Q4 | `CompiledGraph` 的新参数 | **A：additive 关键字参数（带缺省、不破既有调用方）；实现 owner：B8F2（`version=`/`subgraphs=`/`stream_events`）/ B15F1（`get_state(subgraphs=)`）/ B16F1（`update_state(task_id=)`）；`subgraphs=` 运行期关联 B27F1** | FR-204 · FR-005（参数面扩展注记） |
| Q5 | L1 符号冻结面（G7 / 23） | **A：零新增公开符号；G7 = 23 不变；新数据类需求由实现 feature（B14F1 / B16F1 / B31F1）各自承担「破面 + 追认」** | FR-205 · SC-026 |

### 增量需求（FR-2xx）

- **FR-201（async 契约签名的归属 · Q1 裁定 = A）**: 本增量 MUST **只冻结 sync 协议签名**
  （Checkpointer 全方法 / Store `batch` / CompiledGraph 新参数 · 见 FR-202–FR-204）；
  **MUST NOT** 在本轮冻结或新增任何 async 协议成员（`aget_tuple` / `aput` / `astream` /
  `ainvoke` / …）——契约层现行「无 async 成员」的状态**保持不变**。
  **B30F1 登记为 async 契约的唯一 owner**（COMPAT 串行第 29 步 ·「同步 API 冻结后」），
  其验收判据 MUST 在 B30F1 的 spec 中写明：① 为 `Checkpointer` 中**有上游 async
  对应物的各 sync 方法**（共十法 · 上游同款：`aget` / `aget_tuple` / `alist` / `aput` /
  `aput_writes` / `adelete_thread` / `adelete_for_runs` / `acopy_thread` / `aprune` /
  `aget_delta_channel_history` · 上游 `langgraph 1.2.11` ·
  `langgraph/checkpoint/base/__init__.py:417,429,443,468,491,511,522,540,560,651`）
  冻结对应的 async 变体签名——上游**无** async 对应物的三法
  （`config_specs` / `get_next_version` / `with_allowlist`）**MUST NOT** 杜撰 async 签名；
  ② 为 `Store.batch` 冻结 `abatch`（上游 `langgraph/store/base/__init__.py:745`）；
  ③ 为 `CompiledGraph` 冻结 `ainvoke` / `astream` / `aget_state` / `aupdate_state`
  （上游 `langgraph 1.2.11` · `langgraph/pregel/main.py:3960,3063,1436,2528`）；
  ④ async 签名的冻结 MUST 走**契约修订**流程（同步 API 定稿后一次冻结 · 避免「先冻后改」）。
  **历史注记**：契约文件 / data-model 中「v1 无 async」的措辞自 v1 圆满清单
  （2026-11-26 · v2 取消）起**作废重读**——async 属 **B30F1（v1）**；
  本增量的「本轮不新增 async 成员」是**排期裁定**，不是「永不交付」。
  **判定方式**（契约级断言）：① 本轮落地后 `Checkpointer` / `Store` / `CompiledGraph`
  的成员集合中 async 成员数 == 0；② B30F1 的 spec 含上述 ①–④ 的承接条款
  （spec 层可判定 · 文档守卫）。

- **FR-202（`Checkpointer` 协议补全 · Q2 裁定 = A）**: 系统 MUST 把 `Checkpointer`
  的方法集由现有**八**个扩为**恰为十三**——新增 `config_specs` / `get` / `prune` /
  `get_delta_channel_history` / `with_allowlist` **五个**（v1 新增）。冻结规则：
  ① **方法名 + 关键参数名逐字对齐上游 `langgraph 1.2.11`**——`config_specs`
  （`langgraph/checkpoint/base/__init__.py:219`）/ `get(config)`（`:227`）/
  `prune(thread_ids, *, strategy=)`（`:374`）/
  `get_delta_channel_history(*, config, channels)`（`:582`）/
  `with_allowlist(extra_allowlist)`（`:713`）；
  ② 载荷 / 返回类型以 **`Any` 占位**（同现有 4 个非逐字方法
  `list` / `put` / `put_writes` / `get_next_version` 的做法）——严格签名（载荷类型）
  留实现 feature 走**契约修订**流程；上游的 `config_specs` 是 **property**（`:219`），
  冻结形态取 property 还是普通方法属 **plan 阶段决策**（判据不弱化：方法名冻结）；
  ③ **纯抽象、无默认实现**（G10 不变——上游为这五方法提供了默认实现，freegraph
  的协议层沿用既有取舍，MUST NOT 提供方法体）；
  ④ **零新增公开符号**：`Checkpointer` 已在 23 符号清单内、只增方法 ⇒
  **G7 = 23 不变**（与 Q5 裁定联动 · 见 FR-205）；
  ⑤ **实现 owner = B14F1（MemorySaver · 串行第 9 步）/ B15F1（SqliteSaver · 第 10 步）**，
  验收判据：两个后端对**全部十三方法**给出真实现（`delete_for_runs` / `copy_thread`
  现为 `NotImplementedError`，其真实现同属 B14F1 / B15F1）；**上游形状的
  `BaseCheckpointSaver` 子类结构化满足本协议**（结构化子类型判定判真）。
  **契约级断言**（可测试）：`Checkpointer` 协议成员集合 ==
  `{get_tuple, list, put, put_writes, delete_thread, delete_for_runs, copy_thread,
  get_next_version, config_specs, get, prune, get_delta_channel_history,
  with_allowlist}`（**集合相等** · 成员定义顺序不入冻结面 · FR-007 口径）；
  新方法的方法名与关键参数名与上游 1.2.11 **逐字一致**（静态类型检查 / 签名快照）。

- **FR-203（`Store` 的 `batch` 契约 · Q3 裁定 = A）**: `Store` 的方法集合**保持六方法
  不变**（`get` / `search` / `put` / `delete` / `list_namespaces` / `batch` · FR-004）；
  本增量冻结 `batch` 的**方法签名**——方法名 + **`ops` 参数名逐字对齐上游
  `langgraph 1.2.11`**（`langgraph/store/base/__init__.py:733` ·
  `batch(ops) -> …`；现行 `def batch(self, ops: Any, *args, **kwargs) -> Any`
  已与该签名兼容 ⇒ **零代码改动**）。冻结规则：
  ① **操作表示继续用 `Any` 占位**（上游的 `Op` / `Result` 类型**本轮不细化**为公开
  数据类 ⇒ 不破 23 符号面 · 与 Q5 裁定联动 · 见 FR-205）；
  ② **B31F1 登记为 owner**（**v1** · 串行第 20 步 · `COMPAT.md`：`MemoryStore`
  （+ 可选 `SqliteStore`）/ `Runtime.store` / `compile(store=)` 生效 / `get_store()`），
  验收判据：**(a)** `ops` 的操作表示由 B31F1 经**契约修订**流程细化并冻结
  （若需新数据类 ⇒ 由 **B31F1** 承担「破 23 符号冻结面 + 发起者追认」，不归本增量）；
  **(b)** `MemoryStore.batch` 真实现且有差分场景；**(c)** `compile(store=...)`
  由「仅接受并 warning」变为**生效**；
  ③ **async 的 `abatch`** 归 **B30F1**（与 FR-201 联动 ·
  上游 `langgraph/store/base/__init__.py:745`）。
  **历史注记**：旧 spec / `data-model.md` §2.4 与 §6 第 2 条的「`batch` 操作表示
  **挂起 v2**」措辞**作废**——**v2 已取消**（2026-11-26 发起者裁定 · `COMPAT.md`），
  `batch` 实现归 **B31F1（v1）**；「挂起」的归属由 v2 改为 **B31F1（v1）**。
  **契约级断言**（可测试）：`Store` 协议成员集合 ==
  `{get, search, put, delete, list_namespaces, batch}`（集合相等）；
  `batch` 的首参名 == `ops`（逐字 · 静态类型检查 / 签名快照）。

- **FR-204（`CompiledGraph` 新参数冻结 · Q4 裁定 = A）**: 系统 MUST 为 `CompiledGraph`
  冻结三组 **additive 关键字参数**（keyword-only、**带缺省**、缺省行为与现状一致 ⇒
  **MUST NOT 破既有调用方**）；参数名与缺省**逐字对齐上游 `langgraph 1.2.11`**：
  ① `stream` 增 **`version`**（缺省 `"v1"` · **承载类型为 `str`**（research D-22 ·
  仅**参数名与缺省值**逐字对齐上游的 `Literal["v1", "v2"]` ·
  `langgraph/pregel/main.py:2655`））与 **`subgraphs`**（缺省 `False` · 上游同款）——
  返回类别不变（事件迭代器 `Iterator[dict[str, Any]]`）；
  ② `get_state` 增 **`subgraphs`**（缺省 `False` · 上游 `:1392` 逐字
  `get_state(config, *, subgraphs=False)`）——返回类别不变
  （`StateSnapshot | None` · B15F1 的空值语义不变）；
  ③ `update_state` 增 **`task_id`**（缺省 `None` · 上游 `:2515` 逐字
  `update_state(config, values, as_node=None, task_id=None)`）——返回类别不变
  （`RunConfig` · B16F1 现行口径）；
  ④ 三组参数全部为**关键字参数**（追加在既有签名之后）⇒ 既有位置 / 关键字调用
  零破坏（additive）；⑤ **零新增公开符号** ⇒ **G7 = 23 不变**（与 Q5 联动 · FR-205）。
  **实现 owner 与验收判据（逐条登记 · 全部为 v1）**：
  - `version="v2"` 统一信封 **`{type, ns, data}`** + `stream_events` ⇒ **B8F2**
    （串行第 13 步）；验收：`stream(version="v2")` 的事件元素为**纯数据字典**且
    信封键齐备（JSON 可序列化）；
  - ⚠️ **`stream_events` 的归属登记（消除隐含路径）**：`stream_events`（上游同款
    方法 · `langgraph 1.2.11` · `langgraph/pregel/main.py:3615` · 缺省
    `version="v2"` · 返回事件迭代器）**本轮不进入** `CompiledGraph` 方法集——
    FR-005 的「恰为六方法」在本轮**保持不变**；它将来由 **B8F2 经契约修订**
    进入方法集（**6 → 7** · 签名届时逐字对齐上游冻结；若需 `StreamEvent` 等
    新公开类型 ⇒ 由 **B8F2** 自担「破 23 符号冻结面 + 发起者追认」·
    与 FR-205 的破面转承同构）；`astream_events`（上游 `:3720`）归 **B30F1**
    （FR-201 联动）。
  - `stream(subgraphs=True)` 的运行期（子图事件穿透）⇒ **B8F2**；
    `get_state(subgraphs=True)` ⇒ **B15F1**；两者的**子图运行期**
    （`checkpoint_ns` 贯穿 config / checkpoint / saver）关联 **B27F1**（串行第 22 步）；
  - `update_state(task_id=)` + `bulk_update_state` / `StateUpdate` ⇒ **B16F1**
    （串行第 14 步）；验收：按 `task_id` 精确写入 · 分叉 / 回放对齐上游
    （`pregel/main.py:2515` 的上游同款委托 `bulk_update_state`）；
  - `astream_events` / async 全套 ⇒ **B30F1**（与 FR-201 联动）。
  **导出链的契约支撑（数据可导出 · 可被调用 · 硬性要求）**：
  `stream` 的 `version=` / `subgraphs=` 与 `stream_events`（B8F2 交付）构成
  「**运行时事件流可导出到第三方平台（LangFuse 等）**」的**契约入口**——
  契约字段冻结如下（本 feature 只冻结**文字 + 签名**、零实现）：
  ① `version="v2"` ⇒ 事件元素 = **统一信封 `{type, ns, data}`**（纯数据字典 ·
  JSON 可序列化）；② stream 事件与 `TraceSink` 的 span **共享同一
  `run_id` / `thread_id`**（FR-010 已冻结文字）⇒ 导出链可按 id 合并为一条时间线；
  ③ fan-out 导出描述符 **5 键** `producer_task_id` / `target` / `send_index` /
  `timeout` / `arg`（+ 可选 `producer_node`）——B11F1 增量 §C 已登记的契约 ·
  事件流 MUST 可重建该 5 键（GAP-4 ⇒ **B34F1** IDE SDK；GAP-5 ⇒ **B35F1** 的
  `freegraph.fanout.*` 5 必需键）；④ `subgraphs=True` ⇒ 事件的 `ns` 信封键承载
  子图命名空间（`checkpoint_ns`）⇒ 导出链可还原跨层调用树。
  **导出链的 v1 owner 链**：B8F2（事件生产 · 信封 / `stream_events`）→
  B19F1（`TraceSink` 接入）/ B20F1 · B20F2（本地 trace 存储与查询）→
  **B35F1**（OTLP 生产验证 · LangFuse / Phoenix / OpenLIT 对接）/ **B21F1**
  （OTLP 验收）——各 owner 的承接条款见下文「下游回溯登记」。
  **契约级断言**（可测试）：`stream` 的签名含关键字参数 `version`（缺省 `"v1"`）与
  `subgraphs`（缺省 `False`）；`get_state` 含 `subgraphs`（缺省 `False`）；
  `update_state` 含 `task_id`（缺省 `None`）——三者的参数名 / 缺省值与上游 1.2.11
  **逐字一致**（静态类型检查 / 签名快照）；既有调用形态（不带新参数）行为不变。

- **FR-205（L1 符号冻结面 · Q5 裁定 = A）**: 本增量的全部契约补全 MUST 是
  「**既有协议增方法 / 增参数**」——`Checkpointer` / `Store` / `CompiledGraph`
  均已在 23 符号清单内；载荷 / 返回类型 MUST 以 `Any` 占位或复用既有类型，
  **MUST NOT 新增任何公开符号**（新数据类如 `StateUpdate` / `ChannelHistory` /
  batch ops 类型一律不在本轮引入）。
  ⇒ **G7 = 23 不变**（`tests/contracts/test_architecture.py` 的清单驱动断言
  「符号数 == 23」**零改动、恒绿**）；G12（唯一权威）不受影响。
  **破面转承**：若实现 feature（**B14F1**（Checkpointer 载荷）/ **B16F1**
  （`StateUpdate`）/ **B31F1**（batch ops 类型））届时确需新数据类，由**那个
  feature** 自行承担「**破 23 符号冻结面 + 发起者追认**」（宪法原则 XII 的
  「破冻结面的三条」：登记 + 回溯修订 + 追认）——**不归本增量、不预先扩面**。
  **契约级断言**（可测试）：本轮落地后 `freegraph.contracts.__all__` 集合 ==
  `contracts/public-api.md` §0 的 23 个符号（集合相等 · G7 既有断言不变）。

### 与 B1F1 / B11F1 已冻结载体的兼容性（MUST NOT 冲突）

- **B1F1（2026-12-03 载体对齐 · 已交付）**：`Send`（可变 / 可哈希 / `timeout`）/
  `Command.goto`（缺省 `()`）/ `RunConfig`（九字段）/ `Interrupt` / `PregelTask`
  （`NamedTuple`）/ `TimeoutPolicy` 的**语义保持现状**——本增量是协议**只增**，
  MUST NOT 改动上述载体的任何字段 / 语义（`update_state(task_id=)` 的 `task_id`
  是**字符串参数**、不引入新 `task_id` 类型；`PregelTask` 已是 B1F1 载体、
  本增量不重定义）。
- **B11F1（fan-out 导出描述符 · 契约已登记）**：本增量的导出链条款（FR-204）
  **引用**其 5 键描述符（`producer_task_id` / `target` / `send_index` / `timeout` /
  `arg` + 可选 `producer_node`），MUST NOT 另立一套描述符字段。
- **注解放宽先例**：`CompiledGraph` 的参数注解已有 B7F3 / B8F2 / B15F1 / B16F1
  四次「只放宽、不收紧」的先例（见 `contracts/public-api.md` §1.1）——本增量的
  additive 参数沿用同一纪律（**只增、不破**）。

### 下游承接登记（v1 owner · 验收判据 · 全部为 v1 · MUST NOT 写 v2）

| 承接项 | owner（v1） | 串行步 | 验收判据 |
|---|---|---|---|
| `Checkpointer` 新增五方法的**实现** + `delete_for_runs` / `copy_thread` 真实现 + 载荷形状 | **B14F1**（MemorySaver） | 9 | 十三方法全实现；上游形状 `BaseCheckpointSaver` 子类结构化满足；载荷经契约修订冻结 |
| 同上（SQLite 后端） | **B15F1**（SqliteSaver） | 10 | 同上（serde 差异保留 · 登记 DIFF） |
| `get_state(subgraphs=)` 实现（签名本增量冻结） | **B15F1** | 10 | `subgraphs=True` 时返回子图状态；无快照返回空值语义不变 |
| 子图运行期（`checkpoint_ns` 贯穿 · `subgraphs=` 的运行期语义 · `xray` 穿透） | **B27F1** | 22 | 子图作为节点可运行；`stream(subgraphs=True)` 事件带 `ns`；跨层中断 |
| `stream(version="v2")` 统一信封 `{type, ns, data}` + `stream_events` | **B8F2** | 13 | v2 事件元素为纯数据字典、信封键齐备、JSON 可序列化；`stream_events` 可被外部迭代；**`stream_events` 进入 `CompiledGraph` 方法集（6→7）走 B8F2 的契约修订**（FR-204 归属登记 · 新公开类型如 `StreamEvent` ⇒ B8F2 自担破面 + 追认） |
| `update_state(task_id=)` + `bulk_update_state` / `StateUpdate` | **B16F1** | 14 | 按 `task_id` 精确写入；分叉 / 回放对齐上游（`pregel/main.py:2515`）；`StateUpdate` 若需新公开符号 ⇒ B16F1 自担破面 + 追认 |
| `Store.batch` 操作表示细化 + `MemoryStore` + `compile(store=)` 生效 + `Runtime.store` | **B31F1** | 20 | `batch` 真实现 + 差分场景；`store=` 由 warning 变生效；ops 类型若需新公开符号 ⇒ B31F1 自担破面 + 追认 |
| async 契约签名冻结（Checkpointer / Store / CompiledGraph 全部 async 变体）+ async 实现 | **B30F1** | 29 | FR-201 的 ①–④；同步 API 冻结后一次冻结、随实现交付 |
| OTLP 生产验证 + LangFuse / Phoenix / OpenLIT 对接（`freegraph.fanout.*` 5 必需键 · GAP-5） | **B35F1** | 15 | 本地 collector 实跑；导出 span 正确；三后端示例；失败隔离 |
| OTLP 验收落地 | **B21F1** | 27 | 依赖 B35F1；验收覆盖 |
| IDE 接口 / 钩子 / SDK（事件流可重建 fan-out 5 键 · GAP-4） | **B34F1** | 28 | 零出站、可被第三方进程调用；**不实现 IDE 前端本体** |

### 回溯修订登记（本轮**不改**、下一棒必须同步的文件）

> 本轮只落 spec；下列文件按「登记 → 下一棒（`/speckit.plan` + 实施）同步」执行。

| 文件 | 要同步的内容 |
|---|---|
| `specs/b2f1-contracts-protocols/spec.md` | **本轮落点**（本增量章节已落） |
| `specs/b2f1-contracts-protocols/contracts/public-api.md` | §1.1 协议表：`Checkpointer` 八→**十三**方法、`Store.batch` 注记、`CompiledGraph` 三组新参数；§2 的 C19 / C20 行备注更新；§5 移交表补 B8F2 / B15F1 / B16F1 / B27F1 / B30F1 / B31F1 / B35F1 承接行；**§0 的 23 符号不变** |
| `specs/b2f1-contracts-protocols/contracts/architecture-gates.md` | G7 / G12 判据**零改动**（符号面不变）；如需补「方法集十三」的断言说明，在该文件登记（**不改判据强度**） |
| `specs/b2f1-contracts-protocols/data-model.md` | §2.2 增五方法签名（逐字上游）；§2.4 的「挂起 v2」改 **B31F1（v1）**；§2.5 增 `version` / `subgraphs` / `task_id` 参数行；§6 挂起项表第 2 条的「v2」改 **B31F1（v1）** |
| `COMPAT.md` | B2F1 行状态更新；`Checkpointer` / `Store` / `CompiledGraph` 三机读行按「机读行冻结规则」经澄清节登记；⚠️ **B2F1 行的上游行号订正**（`checkpoint/base/__init__.py:242,250,398,607,742` → 实测 **`219,227,374,582,713`** · langgraph 1.2.11 · 2026-12-04 核实） |
| 下游 spec：**B8F2 / B14F1 / B15F1 / B16F1 / B27F1 / B30F1 / B31F1 / B35F1** | 各自「下游承接」块补「对着 B2F1 增量冻结的签名实现」条款（按上表验收判据） |
| `specs/b2f2-public-api-facade/contracts/facade-api.md` | 若门面导出面受新参数影响（`stream` / `get_state` / `update_state` 的门面签名）⇒ 同步 + API 快照重生成 |
| `tests/contracts/test_architecture.py` | **零改动**（L1 = 23 不变 · Q5 裁定）；方法集断言（十三）属实施轮的**新增测试**、归 plan/tasks |
| `plan.md` / `tasks.md` | 下一棒 `/speckit.plan` 落实施任务：协议源码增方法 / 增参数 + 契约级断言测试 + 上表文档同步 |

### 历史基线标注汇总（哪些是历史、哪些被本增量替代）

| 旧口径（历史基线） | 现行口径（本增量） |
|---|---|
| FR-002「方法集合恰为六」（2026-11-06 交付时点） | **恰为十三**（八 + 五 · FR-002 已更正 · FR-202） |
| Checkpointer「无 async · 契约层 MUST NOT 声明 async 成员」 | async 属 **B30F1（v1）**；本增量仍不加 async 成员（排期裁定 · FR-201） |
| Store「`batch` 操作表示挂起 v2」「实现后补（v2）」 | **v2 已取消**；实现与 ops 细化归 **B31F1（v1）**（FR-203 · FR-004 已注记） |
| CompiledGraph「无 `version` / `subgraphs` / `task_id` 参数」 | 三组 **additive 关键字参数**已冻结（FR-204 · FR-005 已注记） |
| 「子图实现属 v2」（FR-005 ③ / Out of Scope / Assumptions） | 子图运行期归 **B27F1（v1 · 串行第 22 步）**；`get_graph(xray=)` 签名兼容不变 |
| 「交互式 IDE 属 v2（B26）」「Store 不进 v1」（行业定位报告 §6.3 · 旧定位） | IDE 只留 SDK 归 **B34F1（v1）**；Store 实现归 **B31F1（v1）**（COMPAT v1 清单 · 2026-11-26 裁定） |

### 上游证据（本节引用 · 核实环境 `langgraph 1.2.11` · 2026-12-04 实测）

> 行号以 **2026-12-04 实装的 `langgraph 1.2.11`** 为准（宪法原则 XI 锚点纪律）；
> ⚠️ `COMPAT.md` B2F1 行所引 `checkpoint/base/__init__.py:242,250,398,607,742`
> 与实装版本实测行号**不一致**（实测 = `219 / 227 / 374 / 582 / 713`）⇒ 已登记为
> `COMPAT.md` 的**回溯修订义务**（见下文「回溯修订登记」）；本节一律以实测行号为准。

| 上游成员 | `路径:行号`（langgraph 1.2.11） |
|---|---|
| `BaseCheckpointSaver.config_specs`（property） | `langgraph/checkpoint/base/__init__.py:219` |
| `BaseCheckpointSaver.get(config)` | `langgraph/checkpoint/base/__init__.py:227` |
| `BaseCheckpointSaver.prune(thread_ids, *, strategy=)` | `langgraph/checkpoint/base/__init__.py:374` |
| `BaseCheckpointSaver.get_delta_channel_history(*, config, channels)` | `langgraph/checkpoint/base/__init__.py:582` |
| `BaseCheckpointSaver.with_allowlist(extra_allowlist)` | `langgraph/checkpoint/base/__init__.py:713` |
| async 变体（`aget` / `aget_tuple` / `alist` / `aput` / `aput_writes` / `adelete_thread` / `adelete_for_runs` / `acopy_thread` / `aprune` / `aget_delta_channel_history`） | `langgraph/checkpoint/base/__init__.py:417,429,443,468,491,511,522,540,560,651` |
| `BaseStore.batch(ops)` | `langgraph/store/base/__init__.py:733` |
| `BaseStore.abatch(ops)` | `langgraph/store/base/__init__.py:745` |
| `Pregel.get_state(config, *, subgraphs=False)` | `langgraph/pregel/main.py:1392` |
| `Pregel.get_state_history(config, ...)` | `langgraph/pregel/main.py:1480` |
| `Pregel.update_state(config, values, as_node=None, task_id=None)` | `langgraph/pregel/main.py:2515` |
| `Pregel.stream(..., subgraphs=False, version="v1")` | `langgraph/pregel/main.py:2655` |

---

## B30F1 → B2F1 承接兑现注记（2026-12-18 · FR-201 销账）

- **async 契约唯一 owner（FR-201）已兑现**（COMPAT 串行步 28 · 2026-12-18 人工验收通过）：
  - `Checkpointer` 恰十法 async（`aget` / `aget_tuple` / `alist` / `aput` / `aput_writes` /
    `adelete_thread` / `adelete_for_runs` / `acopy_thread` / `aprune` /
    `aget_delta_channel_history`）；`MemorySaver` / `SqliteSaver` 真实现 + IC-1 裁决 A
    （同步类亦承载 async 方法保住 `isinstance` 接缝）+ `AsyncSqliteSaver` 独立同名子类。
  - `Store` 六法 async（`abatch` + 便捷族）· `InMemoryStore` / `SqliteStore` /
    `AsyncSqliteStore` 真实现。
  - `CompiledGraph` 七 async 法（`ainvoke` / `astream` / `astream_events` / `aget_state` /
    `aget_state_history` / `aupdate_state` / `abulk_update_state`）。
- 契约层符号 50 → **52**（+`AsyncGraphRunStream` / `NodeCancelledError`）；persistence 6 →
  **8**（+`AsyncSqliteSaver` / `AsyncSqliteStore`）；`Runtime` 字段 5 → **6**（+`heartbeat`）；
  COMPAT 机读段 57 → **59** 行。详见 `specs/b30f1-async/` 与
  `harness/verification/B30F1/manual-verification.md`。

---

> **承接注记（2026-12-20 · B15F1 通用 duck-typed 序列化增量 · 承接-12 · 知情）**：
> B15F1 增量新增 `SqliteSaver.with_registered_types` 公开方法 + `TypeCodec` 公开符号（通用
> duck-typed 持久化序列化 · X-11 破冻结面已追认）—— **L1 `Checkpointer` 协议零改动**：
> `with_registered_types` / `TypeCodec` **不进** `Checkpointer` 协议（`SqliteSaver` 仍**结构化满足**
> 既有协议 · `isinstance` 判据不变）；门面 `freegraph.graph` **零新增**（G18 · `TypeCodec` 住
> `freegraph.persistence` · 不进门面）。本 feature 协议判据**零改动**（知情即可）。详见
> `specs/b15f1-sqlite-saver-state-history/spec.md` 增量节（2026-12-20）承接-12 + 破冻结面登记。

> **知情注记（2026-12-21 · B14F1 `CheckpointTupleShape` 只读属性类型兼容修正 · spec R-20）**：
> B14F1 增量（2026-12-21）把形状镜像 `CheckpointTupleShape` 三成员由可变变量声明改为
> **只读 `@property`** 声明（typing-only · **运行期行为零变化**）—— 本 feature 作为协议面
> 原始 owner 的冻结面：`Checkpointer` **十三法签名零改动**（返回类型仍引用镜像 ·
> 收紧不放宽 · 增量裁定 17 结论保留），变化仅在**私有镜像的成员声明形态**；
> `isinstance` 结构判定与运行期注解解析冻结面均不变。详见
> `specs/b14f1-checkpointer-memory-saver/spec.md` 增量节（裁定 19 / 20）。
