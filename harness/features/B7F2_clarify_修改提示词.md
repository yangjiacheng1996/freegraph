# B7F2 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B7F2 spec（`compile()` → `CompiledGraph` · 已交付 ·
> 2026-11 基线 · 裁定 3「公开属性面」/ 裁定 14「store warning」已被 **B31F1 翻转**
> （文末已有承接注记）· 6 个用户故事 · Out of Scope 节尚在）做「**compile 注入面
> 生效 · checkpointer=bool / cache / transformers · v1.0 runtime 完整性**」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B7F2**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b7f2-compile` 结尾。
> `.specify/feature.json` 已切到 B7F2；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B7F2（`compile()` → `CompiledGraph` · 已交付 · 前置 B6F1 / B2F1 · 后继
B7F3）** 的现有 spec 做一次**增量修订**：让 `compile()` 的**可选能力注入面**从
「接受并记录 · v1 无行为」对齐上游 LangGraph 的**真实生效**语义
（`COMPAT.md` 的 **B7F2 行**（:37 ·「`cache` 生效（节点结果缓存）；`store` 生效；
`checkpointer=True/False` 运行期语义；`transformers` 生效」· 上游锚点
`graph/state.py:1177-1188` · `pregel/main.py:2579-2583`）· **串行步 21**（:106 ·
「补」· 前置 = 步 18 **B29F1 ✅ 已交付** + 步 20 **B31F1 ✅ 已交付 2026-12-13**）·
**依赖边**（:151 ·「B31F1 → B7F2（`store` 生效）✅ 已兑现 · **B7F2 步 21 余量 =
`cache` / `transformers` / `checkpointer=bool`**」· :147 ·「B29F1 → B7F2 =
`compile(cache=)` 生效面承接（X-02 边界 · `_node_cache` 与之零交叉）」）），即：

1. **`checkpointer=True/False` 运行期语义**——上游逐字
   （`pregel/main.py:2579-2590` · 2026-12-13 实测）：`False` ⇒ 不用 checkpointer
   （归一为 `None`）；`True` ⇒ **根图 raise `RuntimeError`**（上游文案
   `"checkpointer=True cannot be used for root graphs."`）；`config` 可覆盖
   （`CONFIG_KEY_CHECKPOINTER`）；随后走 allowlist。当前 freegraph `compile()` 仅
   「原样持有」（`_stategraph.py` 的 `CompiledGraph.checkpointer`）⇒ 本增量补
   **运行期解释**（锚点行号 + 怪癖 MUST 在 clarify 轮重核 · 原则 XI「怪癖照抄」）；
2. **`cache=` 生效（节点结果缓存）**——`compile(cache=)` 是 **B29F1 明确移交的
   缓存后端注入点**（B29F1 spec 候选② :87-105 ·「持久化后端与 `compile(cache=)`
   注入归 B7F2」· 后端 = `src/freegraph/runtime/_node_cache.py` 的
   `_InProcessNodeCache`（上游 `InMemoryCache` 可观测面逐条照抄 · `get`/`set`/`clear`
   + `make_cache_key` · **引用存储无 serde** = 已登记结构差异））；上游
   `cache: BaseCache | None`（**实例对象** · 经 serde 序列化）⇒ `compile(cache=)`
   **接受的形态 + 与节点执行的接线 + 与 B29F1 节点级 `cache_policy` 的关系 + serde
   差异处置**是本增量核心决策（Q3）；
3. **`transformers=` 生效**——上游 `transformers: Sequence[Callable[[tuple[str, ...]], Any]] | None`
   （`compile` 关键字 · Pregel 属性名 `stream_transformers`（`pregel/main.py:831`）·
   freegraph 沿用 compile 关键字名 `transformers` = **X-12 命名差异**）；⚠️ **归属
   张力**：本 spec Out of Scope（:785）写「`transformers=` 的行为属 **B8F2**（流式
   转换器）」，但 COMPAT 步 21（:106）把「`transformers` 生效」列在 **B7F2** ⇒
   **语义（变换什么 · 在哪个阶段消费）+ 归属（B7F2 接线 vs B8F2 消费）+ B8F2 是否
   已部分兑现** MUST 在 clarify 轮上游实证后定（Q4）——**不得未实证就写死归属**；
4. **`store=` —— B31F1 已兑现，本增量只核对不重复实现**（`compile(store=)` 生效 +
   裁定 14 翻转 + warning 移除已交付 · 本 spec 文末已有承接注记 :184-185 / :200-201）
   ⇒ **MUST NOT** 在本增量重做 store 生效；只核对 B31F1 的交付与本增量的
   checkpointer / cache / transformers 处理**同口径**（同一「注入面生效」范式 ·
   含裁定翻转的「拆分而不删」+ 冻结断言同批扫描 + 追认包纪律）；
5. **`debug=` 仍属范围外**（行为归可观测层 B19F1 及以后 · Out of Scope :786 不变）·
   **async 面零实现**（`ache` / `atransformers` 等归 B30F1 · 串行步 29）。

并按 **v1.0 圆满定义**审计它的完整性（`compile()` 是用户注入能力的「**装配入口**」——
checkpointer / cache / store / transformers 从「接受并记录」到「真实生效」= runtime
能力从「API 就位」到「真正可用」的关键一步；COMPAT 步 21 的四注入项中 **store 已由
B31F1 兑现**，本增量销 **`checkpointer=bool` / `cache` / `transformers`** 三项）。
本次**只在 spec 层面工作**：

- 修改 `specs/b7f2-compile/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B7F2 行 :37 状态 · 串行步 21 :106 销账 · 功能域行
  销账）/ 下游 spec（**B7F3**（`invoke` 消费侧 · checkpointer=bool 的运行期解释若落
  运行期则与 B7F3 共担 · 边界划清）/ **B8F2**（若 Q4 实证 transformers 属流式消费）/
  **B29F1**（`_node_cache` 接线 · 缓存引擎已交付）/ **B14F1**（checkpointer 编译期
  校验 D-4 · 核对））/ `harness/verification/B7F2/acceptance.py`（**同批同步 ——
  承接义务 ②**）/ `plan.md` / `tasks.md` 的后续回溯修订义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；项目完结后若发现更优秀
   的 runtime 设计，应积极更新本项目（治理机制 = 宪法原则 XI「上游版本变化重新
   核实」+ 原则 XII「最优设计优先 · 破冻结面三条」+ COMPAT 维护规则——**机制已在，
   照章执行**）。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**；② **运行时事件流
   数据可导出**，能加载到第三方平台（如 **LangFuse**）；③ 图框架**不亲自实现交互式
   调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，让后续开发者基于图框架开发
   出自己的 IDE / RPA 工具。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B7F2 在其中的位置**：`compile()` 是图的「**装配入口**」——用户在这里完成
> 「能力注入」（checkpointer = 状态持久化 / cache = 结果复用 / store = 跨会话记忆 /
> transformers = 流变换）。其中 **store（数据导出源之一）已由 B31F1 兑现**；本增量
> 把 **checkpointer=bool / cache / transformers** 从「接受并记录 · 无行为」推到
> **真实生效** —— 这是 runtime 能力（第一目标 · 80% 价值）从「API 就位」到「真正
> 可用」的关键一步，直接支撑圆满定义第 1 条（对齐全部上游 runtime 能力）与第 3 条
> （cache / transformers 是「事件流数据可导出 / 可被调用」的 runtime 侧保障）。
> **参考** `harness/reports/图框架的行业定位.md`（§2.1 可视化三层 / §2.3 freegraph v1
> 取证 / 定位结论）。⚠️ 该报告的旧定位已被 **COMPAT.md 的 v1 圆满清单**
> （2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 + 发起者本定义为准；报告仅取
> 分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B7F2 行**（:37）、§4.1 **串行步 21**（:106 · 前置步 18 B29F1 ✅ +
   步 20 B31F1 ✅）、**依赖边**（:147 B29F1→B7F2 cache 承接 · :151 B31F1→B7F2 store
   已兑现 + **步 21 余量口径**）、`StateGraph` 机读行（:185 · compile 签名 +
   X-10 / X-11 / X-12 偏离）、`## v1 圆满清单` 的设计决定（v2 取消 / runtime 第一
   目标 / 可视化三点 / **缺组件不 pip** / 数据可导出可被调用 = 圆满）
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净 /
   V 人工验收 / VII 契约冻结 / VIII 证据与术语纪律 / X 兼容矩阵 + 署名头 /
   XI 上游优先（逐字 · 含怪癖 · 不抄依赖 · 版本重核实）/ XII 最优设计**；尤其
   **v1.7.0 / v1.17.0**（零依赖发行元数据 · `[otlp]` 唯一具名例外）· **v1.8.0**
   （破冻结面三条 · 跨 feature 承接接线通则）· **v1.11.0**（判据级追溯 + 冻结断言
   清单实测化）· **v1.12.0**（三态标注一致）· **v1.14.0**（冻结断言替换不弱于原判据）·
   **v1.18.x**（追认计数口径：一个 feature 一次签署 · 处数 > 1 逐条列明））
3. `specs/b7f2-compile/spec.md`（**旧基线** · 922 行 · 裁定 3「公开属性面」/
   裁定 14「store warning」（已被 B31F1 翻转 · 文末 :184-185 / :200-201 有注记）/
   X-3（store · 已翻转）/ X-10 / X-11 / X-12（transformers 命名）/ P-03c（公开属性
   上游锚点）/ P-17（其余编译选项「接受并记录 · v1 无行为」）/ D-78（已被 B31F1
   翻转为 SAME）/ Out of Scope（:774-791）/ FR-016 / SC-015）+ `contracts/` +
   `checklists/requirements.md` + `data-model.md` / `plan.md` / `tasks.md`（旧基线 ·
   本增量需回溯修订）
4. **B31F1 承接面**（store 已兑现的**先例范式** · 本增量必须同口径）：
   `specs/b31f1-store/spec.md`（增量节 · 裁定 14 翻转 · X-02 · 追认包合并一段）+
   `src/freegraph/_stategraph.py`（`compile()` 现状 + `bind_store` 接线 +
   `_wrap_node_action` 的 `Runtime.store` 注入）+ `harness/verification/B31F1/`
   （acceptance A1…A8 · manual-verification 追认段）—— **本增量的
   checkpointer / cache / transformers 生效应循 B31F1 的「注入面生效」范式**
   （裁定翻转的「拆分而不删」+ 冻结断言同批扫描 + 追认包纪律 + 差分对跑）
5. **B29F1 缓存承接面**：`specs/b29f1-node-policies/spec.md` 候选②（:87-105 ·
   「持久化后端与 `compile(cache=)` 注入归 B7F2」· X-02 边界 · `_node_cache` 与
   `compile(cache=)` 零交叉）+ `src/freegraph/runtime/_node_cache.py`
   （`_InProcessNodeCache` 的 `get`/`set`/`clear` + `make_cache_key` · 上游
   `InMemoryCache` 可观测面照抄 · **引用存储无 serde** = 已登记结构差异）+ B29F1 的
   节点级 `cache_policy` 用法（`add_node(cache_policy=...)`）
6. **B14F1 checkpointer 面**：`specs/b14f1-checkpointer-memory-saver/spec.md`
   （D-4 · 编译期类型校验归 B14F1）+ `src/freegraph/persistence/memory.py`
   （`MemorySaver` 十三法 · checkpointer 实例的真实现）
7. 上游源码：`langgraph 1.2.11`（**行号 MUST 在 clarify 轮重新核实**，不得用其他
   补丁版的行号冒充）：
   - **`graph/state.py`**：`compile` 签名（约 :1177 · `checkpointer` /
     `cache: BaseCache | None` / `store` / `transformers: Sequence[Callable[[tuple[str, ...]], Any]] | None`）·
     传给产物的段落（约 :1364-1368）
   - **`pregel/main.py`**：**checkpointer=bool 运行期语义**（约 :2579-2590 ·
     `False`→None / `True`→根图 `RuntimeError` / `config` 覆盖 / allowlist ·
     COMPAT :37 锚点 :2579-2583 · **本轮 MUST 重核**）· 公开属性（约 :814-831 ·
     `debug` :818 / `checkpointer` :819 / `store` :820 / `cache` :821 / `name` :830 /
     `stream_transformers` :831）
   - **`cache` 相关**：`BaseCache` 协议 + `InMemoryCache` 实现 + serde 路径（缓存
     生效语义 + freegraph `_InProcessNodeCache` 的**无 serde** 差异如何对位）
   - **`transformers` / `stream_transformers` 相关**：变换什么 · 在哪个阶段消费 ·
     与 streaming 的关系（**Q4 归属判定的关键实证** · MUST 实测支撑）
8. 当前代码 / 工件（只读）：`src/freegraph/_stategraph.py`（`compile()` 现状：
   `cache: Any` / `transformers: Any` **占位** + `CompiledGraph` 公开属性面 +
   `bind_store`）· `src/freegraph/runtime/_node_cache.py` · `tests/differential/`
   （既有差分夹具 + 判词三态机制）· `harness/docs/oss/python/langgraph/`
   （compile / streaming / cache 相关散文对照）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 代码 / 文档现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11 / B31F1 + B29F1 增量） |
|---|---|
| 裁定 14「其余五注入项（checkpointer / cache / transformers / debug / name）**只记录 + 文档写明** · MUST NOT 发警告」（:179） | **半翻转**：`store` 已被 B31F1 翻为「0 warning + 真实生效」（文末 :184-185 注记）；**checkpointer=bool / cache / transformers 仍是「只记录无行为」** ⇒ 本增量把它们推「真实生效」（裁定 14 的剩余半需重写 · **拆分而不删** · 旧措辞标注为历史） |
| Out of Scope :784「`cache=` 的行为 —— **v2 extras**」 | **v2 已取消**（COMPAT v1 圆满清单 · 2026-11-26）⇒ cache 需 v1 owner = **COMPAT 步 21 归 B7F2**（且 B29F1 候选② 已把 `compile(cache=)` 注入移交 B7F2） |
| Out of Scope :785「`transformers=` 的行为 —— 属 **B8F2**（流式转换器）」 | **与 COMPAT 步 21「transformers 生效」列在 B7F2 存在张力** ⇒ Q4 上游实证后裁定（B7F2 接线 vs B8F2 消费 vs 已部分兑现）—— **不得未实证就写死** |
| P-09 / X-3 / D-78：`store=`「v1 无实现 + 发 warning」 | **已被 B31F1 翻转**（`compile(store=)` 生效 + warning 移除 + D-78 判词 DIFF→SAME）⇒ 本增量**不得沿用旧口径**（spec 文末已有注记 · Out of Scope :783 的「Store v1 无实现」同属历史口径 · 需标注） |
| `compile()` 签名 `cache: Any` / `transformers: Any` **占位**（`_stategraph.py:2053`） | 生效可能涉及**类型收紧**（`cache` → 缓存协议类型 · `transformers` → `Sequence[Callable]`）⇒ 触碰 L1/签名冻结面 ⇒ 走 Q5（契约修订 · 宪法 v1.8.0） |
| 版本口径旧计数 | **承接义务 ③ 现行口径**（B31F1 后）：门面 **11** / 契约层 **49** / runtime **32** · COMPAT 机读段按**现行**重读 · L1 协议面（`tests/contracts/test_protocols.py` 恒绿）· `CompiledGraph` 公开属性面按裁定 3 + P-03c 现行重读 |

### 5. B7F2 本次要覆盖的改动面

来自 `COMPAT.md` 的 B7F2 行（:37 · 串行步 21 :106）与 v1.0 圆满定义：

1. **`checkpointer=True/False` 运行期语义**：上游逐字（`False`→None / `True`→根图
   `RuntimeError`（文案逐字）/ `config` 覆盖 / allowlist · 原则 XI 怪癖照抄）；
   **解释落 compile 阶段还是运行期（invoke/stream）阶段**按 Q2 裁定（上游在
   `pregel/main.py` 运行期 ⇒ 可能与 B7F3 共担 · 边界划清）；
2. **`cache=` 生效**：`compile(cache=)` = **缓存后端注入点**（B29F1 移交）—— 接受
   形态（Q3）+ 与 `_InProcessNodeCache` / 节点级 `cache_policy` 的接线 + **无 serde
   差异**的对位处置 + 零依赖红线（缓存后端不引入第三方 · 「缺组件不 pip」）；
3. **`transformers=` 生效**：语义 + 归属按 Q4 实证（X-12 命名差异沿用 compile
   关键字名 `transformers`）；
4. **`store=` 只核对**（B31F1 已兑现 · **不重复实现** · 与本增量同「注入面生效」
   口径核对一致）；
5. **差分测试**：与上游对跑（checkpointer=bool 的运行期行为 / cache 生效 /
   transformers（若归本增量）· 判词三态 · 判定表固化 · CI 钉 `langgraph==1.2.11`
   真实执行 + 本地缺席即 skip）；
6. **验收脚本同批同步**（`harness/verification/B7F2/acceptance.py` —— 承接义务 ② ·
   若该目录尚不存在则随实现轮建）+ **既有冻结断言扫描**（承接义务 ①：裁定 14 翻转
   先例 **4 处**（`test_compiled_graph.py` ×3 + `test_compile_validation.py` +
   `parity_probe.py` D-78）· B29F1 教训 ~20 处 pin · **MUST 在 spec 回溯义务表列全**
   —— 本增量会动的面：compile 签名 / `CompiledGraph` 公开属性 / 裁定 14 剩余半 /
   Out of Scope 三条 / P-17）；
7. **零依赖红线断言**：生效路径零第三方 import（AST / `sys.modules` 门禁 ·
   `dependencies = []` 不变 · 宪法 v1.7.0 / v1.17.0）；
8. **下游承接登记**：B7F3（checkpointer=bool 运行期解释共担 · 若落运行期）·
   B8F2（transformers 流式消费 · 若 Q4 归之）· B29F1（`_node_cache` 接线核对）·
   B14F1（checkpointer 编译期校验 D-4 核对）· B30F1（async 面）⇒ 「立项 / 补做时
   核对承接」注记 + `harness/features/README.md` 登记 + 对应提示词初稿承接注记。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点；只问下面这些「上游有多个可选形态 / 与现有冻结面或宪法
冲突 / v1.0 圆满定义需要拍板」的点。

#### Q1. 步 21 的范围边界（三项生效 + store 只核对 + 范围外项）

COMPAT 步 21 列「`cache` / `store` / `transformers` / `checkpointer=bool` 生效」，
但 `store` 已由 B31F1 兑现、`debug` 归可观测层、async 归 B30F1。

- **A（推荐）**：**本增量交付「`checkpointer=bool` 运行期语义 + `cache=` 生效 +
  `transformers=` 生效（若 Q4 归本增量）」三项**；`store=` **只核对不重复实现**
  （B31F1 已兑现）；`debug=` / async **明确范围外**（owner 登记）。理由：① 串行依赖
  现实 —— store 已有主，重做 = 越界；② 每步独立可验收（COMPAT 串行原则）；③ 与
  B31F1 的「注入面生效」范式同口径。
- **B**：连 `store=` 一起「再核对一遍并补测试」—— 与 B31F1 重复（不推荐，除非
  实证 B31F1 交付有缺口）。
- **C**：自定义组合（你指定）。

#### Q2. `checkpointer=bool` 语义的落点与深度

上游在**运行期**（`pregel/main.py:2579-2590`）解释 bool：`False`→None /
`True`→根图 `RuntimeError` / `config` 覆盖 / allowlist。freegraph `compile()` 现在
只「原样持有」。

- **A（推荐）**：**上游逐字全照抄**（含 `True`→根图 `RuntimeError` 怪癖 · 原则 XI
  「怪癖照抄」）；**解释落点**按上游同构放在**运行期**（`invoke`/`stream` 消费
  `CompiledGraph.checkpointer` 时）⇒ 与 **B7F3 共担**（B7F2 持有值 + 登记语义 ·
  B7F3 落地运行期解释 · 或本增量一并落地 —— clarify 轮与 B7F3 边界核对后定）。
  理由：① 上游就在运行期解释；② `True`→RuntimeError 是用户可观察怪癖，照抄 =
  零摩擦迁移；③ compile 阶段强行解释会偏离上游时序。
- **B**：compile 阶段即解释（`True` 在编译期就 raise）—— 与上游时序不符（上游是
  运行期 raise · 不推荐，除非实证上游确在编译期）。
- **C**：只做 `False`→None 最小面，`True`→RuntimeError 延迟 —— 怪癖裁剪 = 偏离
  上游（不推荐，除非实证）。

#### Q3. `cache=` 注入的形态（与 B29F1 `_node_cache` 的关系）

B29F1 已交付 `_InProcessNodeCache`（节点级 `cache_policy` 的后端 · 无 serde）；
`compile(cache=)` 是它移交的**后端注入点**。上游 `cache: BaseCache | None`（实例 ·
经 serde）。

- **A（推荐）**：`compile(cache=)` 接受**缓存后端实例**（freegraph 缓存协议类型 ·
  对位上游 `BaseCache`）；缺省 `None` = 不启用；与 B29F1 的 `_InProcessNodeCache`
  的关系 = **同一后端的两个注入面**（节点级 `cache_policy` 选策略 · `compile(cache=)`
  注入后端实例）—— 具体接线（`compile(cache=)` 是否覆盖 / 补充 `_node_cache` 的
  缺省后端）clarify 轮按上游 `pregel/_loop.py` 的 cache 消费点实证后定。**无 serde
  差异**如实登记（freegraph 引用存储 · 上游 serde · 可观察行为对位即可）。理由：
  ① B29F1 已明确移交；② 对位上游 `BaseCache` 实例形态；③ 零依赖（后端不引第三方）。
- **B**：`compile(cache=)` 只接受 bool（开/关缺省缓存）—— 与上游 `BaseCache` 实例
  形态不符（不推荐，除非实证上游只需开关）。
- **C**：自定义形态（你指定）。

#### Q4. `transformers=` 的语义与归属（B7F2 vs B8F2 · 上游实证）

本 spec Out of Scope（:785）写「transformers 属 B8F2」，COMPAT 步 21 列在 B7F2。
上游 `transformers: Sequence[Callable[[tuple[str, ...]], Any]]`（Pregel 属性
`stream_transformers`）。

- **A（推荐）**：**clarify 轮先上游实证**（transformers 变换什么 · 在哪个阶段消费 ·
  与 streaming 的关系 · B8F2 是否已部分兑现），再据实证定归属：若属流式消费且 B8F2
  未兑现 ⇒ 本增量只做 **compile 侧持有 + 传参**（消费归 B8F2 / B30F1）；若上游
  compile 侧就有消费 ⇒ 本增量落地生效。**不得未实证就写死**。理由：① 归属张力是
  真实的（Out of Scope vs COMPAT）；② 原则 VIII「行为断言 MUST 实测支撑」；
  ③ 避免越界做 B8F2 的流式面。
- **B**：直接归 B8F2（本增量只核对）—— 可能与 COMPAT 步 21 不符（需发起者确认）。
- **C**：直接归 B7F2 全落地 —— 未实证语义就落地 = 违反原则 VIII（不推荐）。

#### Q5. 类型收紧与冻结面（`cache: Any` / `transformers: Any` 占位）

`compile()` 签名的 `cache` / `transformers` 现为 `Any` 占位；生效可能涉及收紧为
具体类型（`cache` → 缓存协议 · `transformers` → `Sequence[Callable]`）。收紧 =
触碰 **L1 / 签名冻结面**（裁定 3 公开属性面 + G7/G8）。

- **A（推荐）**：**收紧走「契约修订 + 只增 / 等价」三条**（宪法 v1.8.0）—— 若收紧
  则 `compile()` 签名注解更新 + `tests/contracts/test_protocols.py` / 快照**同批** +
  COMPAT 判据核对 + **承接义务 ①** 全量扫描；`CompiledGraph` 的**公开属性名零变更**
  （裁定 3 + P-03c 不动）；X-12 命名差异（`transformers` vs 上游 `stream_transformers`）
  **维持**（签名冻结面）。理由：收紧若必要则按已登记程序走；公开面与命名差异是
  冻结面，不轻动。
- **B**：本轮不动类型（维持 `Any`）—— 若实证生效不需要收紧则此即答案（合理）；
  若需要收紧而拖延 = 留隐患。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B7F2 注入面生效（checkpointer=bool / cache / transformers · 增量）`；
   旧 `## Clarifications` / 裁定 3 / 裁定 14 / FR / SC / Key Entities / 6 个用户故事
   **保留**，但逐条标注哪些是历史、哪些被本增量替代（**不要留下两套互相矛盾的
   MUST**）；文末既有的「B31F1 store 生效」承接注记**原样保留**；Out of Scope 三条
   （cache / transformers / store）按「拆分而不删」标注为历史 + 指向本增量。
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 差分场景），至少覆盖：
   - `checkpointer=bool` 的运行期语义（`False`→None / `True`→根图 `RuntimeError`
     文案逐字 / `config` 覆盖 / allowlist —— 上游锚点逐条标注 `langgraph 1.2.11` +
     `路径:行号` · clarify 轮重核）；
   - `cache=` 生效（注入形态 + 与 `_node_cache` / `cache_policy` 接线 + 无 serde
     差异对位 + 零依赖）；
   - `transformers=`（按 Q4 实证结论 · 语义 + 归属 + X-12 命名）；
   - **零依赖红线**（生效路径零第三方 import · AST / `sys.modules` 门禁 ·
     `dependencies = []` 恒绿 · 「缺组件不 pip」）；
   - **既有冻结面**：裁定 3 公开属性名零变更；`compile()` 签名按 Q5；store 面
     **零重复实现**（B31F1 已兑现）；async **零实现**（B30F1）。
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / freechain 再说」；
   每条缺口给 **v1 owner**（本 feature / B7F3 / B8F2 / B29F1 / B14F1 / B30F1）。
4. **上游证据**：每条上游引用标注 `langgraph 1.2.11` + `路径:行号`（§3.7 已给锚点；
   clarify 轮 MUST **重新核实**，不得沿用其他补丁版行号；行为断言 MUST 有实测支撑
   —— 原则 XI「上游锚点纪律」· 尤其 checkpointer=bool 的 `True`→RuntimeError 时序 /
   cache 的消费点 / transformers 的变换对象与消费阶段）。
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b7f2-compile/spec.md`（本轮落点）
   - `COMPAT.md`（B7F2 行 :37 状态 · 串行步 21 :106 销账 · 功能域行销账 ——
     **注意**：`debug` / async / store（B31F1 已销）**不得**随之重复销账）
   - `harness/verification/B7F2/acceptance.py` + `manual-verification.md`
     （**同批同步** —— 承接义务 ② · 若目录尚不存在则随实现轮建）
   - 下游：**B7F3**（checkpointer=bool 运行期解释共担）/ **B8F2**（transformers
     流式消费 · 若 Q4 归之）/ **B29F1**（`_node_cache` 接线核对）/ **B14F1**
     （checkpointer 编译期校验 D-4 核对）/ **B30F1**（async）⇒ 「立项 / 补做时核对
     承接」注记 + `harness/features/README.md` 登记 + 对应提示词初稿承接注记
   - `src/freegraph/_stategraph.py`（实现落点 · 登记给 tasks · 本轮不动）·
     `src/freegraph/runtime/_node_cache.py`（cache 接线 · 本轮不动）
   - `tests/`（单测 + 差分场景 + 零 import 门禁 + **既有冻结断言扫描清单** ——
     承接义务 ①：裁定 14 翻转先例 4 处 · compile 签名 / 公开属性 / Out of Scope /
     P-17 相关断言 · B29F1 教训 ~20 处 pin）
   - `specs/b7f2-compile/contracts/`（若 Q5 = 收紧 · 契约修订同批）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
7. **澄清完成后**：写回 `specs/b7f2-compile/spec.md`；重新校验
   `specs/b7f2-compile/checklists/requirements.md`；在完成报告中列出「本轮问了哪些
   问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B7F2 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 冲突的「现行」MUST；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：checkpointer=bool / cache / transformers 的生效逐条有上游锚点；
  store（B31F1）/ debug（B19F1+）/ async（B30F1）的归属在本增量 spec 中写死；
  **没有「留给 v2」的 runtime 项**；
- **零依赖红线不破**：与宪法 v1.7.0 / v1.17.0 一致；
- **承接义务三条已登记**：① 既有冻结断言扫描清单 ② acceptance.py 同批同步
  ③ 现行口径重读（门面 **11** / 契约层 **49** / runtime **32** · COMPAT 机读段现行）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B7F2，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B7F2 是 COMPAT §4.1 的**第 21 步**（前置 = 第 18 步 **B29F1 ✅** +
  第 20 步 **B31F1 ✅**（2026-12-13 · 含裁决 B 增量 SqliteStore））；**后继**：
  步 22 **B27F1**（子图 · `checkpoint_ns` 载体）→ 步 23 **B9F1**（`Command.PARENT`）
  → 步 29 **B30F1**（async · 本增量的 async 面归之）。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · 数据面 · IDE 边界；
  **注意旧定位已被 COMPAT v1 清单取代**）· `harness/docs/oss/python/langgraph/`
  官方文档（compile / streaming / cache 相关散文对照）· `COMPAT.md` 的 B7F2 /
  B29F1 / B31F1 / B7F3 行 / 功能域行 / 覆盖表。
- **承接义务（B31F1 后现行）**：① 破冻结面的 feature MUST **同批扫描既有冻结断言**
  （B31F1 教训：裁定 14 翻转 4 处 + pin ~20 处 · 预登记非穷尽 ⇒ 实测收口）；
  ② MUST **同批同步对应 `harness/verification/<feature>/acceptance.py`**（不挂 CI
  ⇒ 会腐烂）；③ 引用公开面时按**现行口径**重读 —— 门面 **11** / 契约层 **49** /
  runtime **32** · COMPAT 机读段现行 · `CompiledGraph` 公开属性面按裁定 3 + P-03c。
- **B7F2 增量的既有承接**（已落 `specs/b7f2-compile/spec.md` 文末「B31F1 store 生效」
  注记）：store 生效 + 裁定 14 翻转已兑现 · 本增量**不重复** store · checkpointer /
  cache / transformers 的「接受并记录」旧口径（裁定 14 剩余半 / Out of Scope 三条 /
  P-17）按「拆分而不删」标注历史 · B29F1 候选② 已把 `compile(cache=)` 注入移交本
  feature。
