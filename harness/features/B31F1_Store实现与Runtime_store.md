# B31F1 · `Store` 实现 + `Runtime.store`（`InMemoryStore` · `get_store()` · `compile(store=)` 生效 · `batch` ops 细化）

> **本文件是 `/speckit.specify` 的提示词初稿。** 执行 `/speckit.specify` 时，
> 把下方「提示词正文」整段作为特性描述传入。
>
> | 项 | 值 |
> |---|---|
> | feature ID | `B31F1` |
> | 所属 功能块 | B31（Store · v1 圆满清单新增 · 编号按立项书 §3.3「追加 B27 起」暂定 · **立项书 §5.2 无本行** ⇒ COMPAT v1 圆满清单 = 唯一权威 · 立项时补行） |
> | 架构层 | L2 持久化层（`InMemoryStore` 实现 · 落点 `src/freegraph/persistence/` 与 `MemorySaver` 同处 · 层注册表核对）+ L1 契约（C20 `Store` 协议 `batch` ops 细化 · `Runtime.store` 字段激活）+ L3 接线（`compile(store=)` 生效 = **B7F2 裁定 14 翻转**）+ 契约层（`get_store()` contextvar · 上游 `config.py:32` 同款） |
> | 里程碑 | v1 圆满清单 · **COMPAT 串行步 20**（U3 批次标签 · 前置步 4 **B2F1** ✅ + 步 11 **B7F3** ✅ + 步 12 **B8F3** ✅ —— 全部已交付） |
> | 前置依赖 | **B2F1**（✅ `Store` 协议 C20 冻结 · `batch` 签名冻结 FR-203 · 操作表示细化归本 feature）+ **B7F3**（✅ `Runtime` 5 访问器已交付 · `store` 恒 `None`（B17 已砍 · 形状兼容 · FR-104）⇒ 本 feature 注入真实 store）+ **B7F2**（✅ `compile(store=)` 已接受 + **恰好 1 条 warning**（裁定 14 · X-3）⇒ 本 feature 翻转为生效）+ **B14F1**（✅ `MemorySaver` 同构先例 · `persistence/` 落点 · X-09 自研登记模式）+ **B8F3**（✅ `context=` 接线同构先例 · 注入模式参照） |
> | 后继 | **B7F2**（`store` 生效面 · 依赖边 COMPAT :151）· **B34F1**（IDE SDK · 步 28 · store 面是第三方工具的数据源之一 · 交换格式 owner 已拍板归 B34F1 系 · 2026-12-13）· **B30F1**（async store 方法 `aget` / `abatch` / … · 步 29）· **B27F1**（子图 × store 共享 · 步 22 · 立项时核对）· **B25F1**（最终验收覆盖 store） |
> | 规模 | 建议 ~2000 行（实现 ~700 / 测试 ~900 / 文档与示例 ~400）· 4–6 人日（**建议值 · 立项核实**；若 Q3 语义搜索纳入 ⇒ +~400 行） |
> | 建议 short-name | `b31f1-store` |
> | MVP 必需（★） | **不可砍** —— 发起者 v1.0 定义①「v1 阶段对齐上游 LangGraph 的**全部 runtime 能力**，不允许留给后续 v2」的直接判据（Store = 上游官方 runtime 能力面 · `stores.md` 为官方文档）；且解锁 **B7F2 `store` 生效面**（依赖边 COMPAT :151）+ COMPAT 串行步 20 关键路径 |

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

**B31F1 在其中的位置**：`Store` = **跨运行 / 跨会话的长期记忆**（上游官方能力面 ·
`stores.md`）——节点经 `runtime.store` 访问长期记忆、`get_store()` 经 contextvar 取用、
`compile(store=)` 是声明入口。它是「数据可导出、可被调用」的**持久化侧第一步**：
store 内容可被第三方工具经 `Runtime.store` / `get_store()` 读取（钩子面），也是
B34F1（IDE SDK）的数据源之一。**v1 必须交付（★）**——「Store 不进 v1」是行业报告的
**旧定位**（`harness/reports/图框架的行业定位.md` :201「硬边界：跨会话/跨图能力（Store）
不进 v1」），**已被 COMPAT v1 圆满清单取代**（B31F1 = v1 步 20 · v2 已取消 ·
COMPAT 设计决定 1）——报告仅取分析框架。

### 1. 目标

交付上游 `BaseStore` 的**零依赖内存实现 + 三条接线**，使 `compile(store=...)` 从
「接受 + warning」翻转为**真实生效**：

1. **`InMemoryStore`**（上游 `langgraph/store/memory/__init__.py:136` 同款 · 上游类名
   **就是 `InMemoryStore`** · 无 `MemoryStore` 别名——实测 2026-12-13）：
   六方法（`get` / `search` / `put` / `delete` / `list_namespaces` / `batch`）+
   `Item`（`value` / `key` / `namespace` / `created_at` / `updated_at` · 上游
   `store/base/__init__.py:51-80` 同款 `__slots__`）+ 失败信号逐字同款。
2. **`get_store()`**（上游 `langgraph/config.py:32` 同款）：节点 / task 内取 store ·
   contextvar 链 · runnable 上下文外 ⇒ `RuntimeError`（上游同款）。
3. **`Runtime.store` 注入**（B7F3 的 `store` 恒 `None` ⇒ 真实注入）：
   `CompiledGraph.store` → 每次运行的 `Runtime.store`（上游 `runtime.py:115` 字段 +
   `pregel/main.py:736-737` `Pregel.store` 同款流向）。
4. **`compile(store=)` 生效** = **B7F2 裁定 14 翻转**（「恰好 1 条 warning」⇒ 移除 +
   生效；B7F2 spec / acceptance / 冻结断言同批回溯——**拆分而不删**）。
5. **C20 `Store` 协议 `batch` ops 细化**（`Any` 占位 ⇒ 具体 `Op` / `Result` 类型 ·
   上游照抄）+ 协议 docstring「v1 无实现…（v2）」**过时措辞回溯**（v2 已取消）。

### 2. 背景与上下文

#### 2.1 上游锚点（`langgraph 1.2.11` · 2026-12-13 实测 · **specify 轮 MUST 重新核实**）

| 锚点 | 语义 |
|---|---|
| `store/memory/__init__.py:136` | `class InMemoryStore(BaseStore)` —— **上游类名 = `InMemoryStore`**（无 `MemoryStore` 别名） |
| `store/memory/__init__.py:183-195` | `__init__(*, index: IndexConfig \| None = None)` · `_data` / `_vectors` 双 dict · `index` 配置时 `ensure_embeddings`（embed.py 硬 import `langchain_core.embeddings` ⇒ **零依赖红线边界**） |
| `store/base/__init__.py:51-80` | `Item`（`__slots__ = ("value", "key", "namespace", "created_at", "updated_at")`） |
| `store/base/__init__.py:311` | `NamespacePath`（层级元组） |
| `store/base/__init__.py:733` / `:745` | `batch(ops: Iterable[Op]) -> list[Result]` / `abatch`（async ⇒ B30F1 边界） |
| `store/base/__init__.py:756` / `:784` / `:866` / `:952` / `:966` | `get` / `search` / `put` / `delete` / `list_namespaces`（`namespace_prefix` 位置参数 vs `prefix` 关键字参数——**上游命名分歧照抄不统一**） |
| `store/base/__init__.py:526` / `:563` / `:194` / `:301` | `ttl`（分钟 · best-effort 删除）/ `default_ttl` / `refresh_ttl` |
| `store/base/__init__.py:724-727` / `:935` / `:1222` | **`supports_ttl` 类标志（缺省 False）· 未启用 ⇒ `put(ttl=...)` 失败** —— ⚠️ **怪癖实测（2026-12-13）：上游 `InMemoryStore` 未启用 `supports_ttl` ⇒ TTL 不支持**（freegraph 照抄 · MUST NOT「修正」） |
| `store/base/batch.py:59` / `:289` | `AsyncBatchedBaseStore` / `_dedupe_ops`（batch 去重语义） |
| `config.py:32` | `get_store() -> BaseStore`（contextvar 链 · 上下文外 `RuntimeError`） |
| `runtime.py:115` / `:152-165` | `Runtime.store: BaseStore \| None` 字段 + 官方用法示例（`InMemoryStore()` + `compile(store=store)` + 节点内 `runtime.store`） |
| `pregel/main.py:736-737` | `Pregel.store`（compile 流向） |
| 官方文档 | `harness/docs/oss/python/langgraph/stores.md`（Basic usage / Listing items / **Semantic search :116** / Using in LangGraph :167）· `persistence.md` · `add-memory.md` |

#### 2.2 freegraph 现状（全部已交付 · 本 feature 的接线对象）

| 现状 | 锚点 |
|---|---|
| `Store` Protocol（C20 · 六方法 · namespace = `tuple[str, ...]`（P3 收紧）· `batch(ops: Any, ...)` 占位 · docstring「v1 无实现…（v2）」**过时**） | `src/freegraph/contracts/protocols.py:243` |
| `Runtime.store: Any = None`（B17 已砍 · 形状兼容 · 节点 `if runtime.store:` 恒 falsy · FR-104） | `src/freegraph/contracts/runtime.py:158` |
| `compile(store=...)` 接受 + **恰好 1 条 warning**（「v1 不支持 Store」）+ 记录（传入 `CompiledGraph` 但不生效） | `src/freegraph/_stategraph.py:2075-2089` |
| B7F2 裁定 14（`store=` ⇒ 恰好 1 条 warning · 其余注入项只记录不警告 · X-3 偏离） | `specs/b7f2-compile/spec.md` :179 |
| C20 冻结面（方法集 + 寻址语义 + 参数名 · `batch` 签名冻结 FR-203 · **操作表示细化归 B31F1**） | `specs/b2f1-contracts-protocols/contracts/public-api.md` :152 / :301 / :333 / :360 |
| `MemorySaver` 同构先例（`persistence/memory.py:122` · B14F1 X-09 自研登记模式） | `src/freegraph/persistence/` |
| COMPAT 行 | :63（B31F1 行）· :105（步 20）· :142（依赖边 · Runtime 平台向三字段不交付）· :151（`B31F1 → B7F2` store 生效）· :272（Store 澄清）· :178（Store 机读行 · 行号 2026-11-26 订正版） |

#### 2.3 冲突与怪癖清单（specify 轮必须处理）

1. **命名冲突**：COMPAT :63 / B2F1 契约写「`MemoryStore`」，上游实际类名 =
   **`InMemoryStore`**（无别名 · 实测）⇒ 原则 XI「逐字同名」⇒ 主名 `InMemoryStore`；
   COMPAT 措辞 = 宽写 ⇒ 登记重读注记（拆分而不删）· 是否补 `MemoryStore` 别名 = **候选 Q1**。
2. **行业报告旧定位**：:201「Store 不进 v1」已被 COMPAT v1 清单取代 ⇒ 报告仅取分析框架。
3. **C20 docstring「（v2）」过时**：v2 已取消 ⇒ 回溯修订（实现落地后补注）。
4. **TTL 怪癖**：上游 `InMemoryStore` 未启用 `supports_ttl` ⇒ TTL 不支持（`put(ttl=...)`
   失败）⇒ **照抄不修正**（原则 XI 怪癖登记 · 差分钉死）。
5. **embed 零依赖边界**：上游 `embed.py` 硬 import `langchain_core.embeddings` ⇒
   freegraph 语义搜索（若纳入 · Q3）= **鸭子类型** embedding callable（B29F1 X-01 同款模式）。

### 3. 用户场景（US 骨架 · specify 轮细化验收场景）

- **US1（P1）跨会话长期记忆**：`compile(store=InMemoryStore())` 后，节点内
  `runtime.store.put/get` 读写长期记忆；**跨 invocation / 跨线程**持久（上游
  `stores.md` §Using in LangGraph + `runtime.py:152-165` 示例同款）。
- **US2（P1）`get_store()` 取用**：节点 / task 内 `get_store()` 返回当前 store；
  runnable 上下文外 ⇒ `RuntimeError`（上游 `config.py:32` 同款）。
- **US3（P1）store 直接读写**：六方法直用（namespace 层级 `tuple[str, ...]` ·
  `search` 前缀检索 + `limit` · `list_namespaces` `prefix` 关键字 · `batch` 去重）。
- **US4（P1）上游代码零摩擦迁移**：`InMemoryStore` 命名 / 方法签名 / 失败信号
  （含 TTL 不支持）逐字同款 ⇒ 上游形状调用零改动。
- **US5（P2）声明面零副作用**：不传 `store=` ⇒ 零 warning / 零 store 实例化；
  传 `store=` ⇒ 生效（warning 面按 B7F2 裁定 14 翻转 · 拆分而不删）。

### 4. 功能需求（FR 骨架 · specify 轮细化为可测试条目）

- **FR-001（`InMemoryStore` 六方法）**：上游同款签名（`get(namespace, key)` /
  `search(namespace_prefix, *, limit, offset, filter?, refresh_ttl)` /
  `put(namespace, key, value, *, ttl?, index?)` / `delete(namespace, key)` /
  `list_namespaces(*, prefix, max_depth?, ...)` / `batch(ops)`）· `Item` 五字段同款 ·
  失败信号逐字（含 `supports_ttl` 未启用 ⇒ TTL 失败 · 怪癖照抄）。
- **FR-002（`search` 语义）**：前缀匹配 + 排序 + `limit` / `offset` + `filter`
  （若上游有）· 返回 Item 列表（上游 `:784` 对位）。
- **FR-003（`batch` ops 细化）**：`Any` 占位 ⇒ 具体 `Op` / `Result` 类型（上游
  `base/batch.py` 照抄）· 去重语义（`_dedupe_ops` 同款）· C20 契约同步细化（登记例外 ·
  **只细化表示、不改方法名 / 参数名**）。
- **FR-004（TTL 不支持怪癖）**：`supports_ttl` 缺省 False · `put(ttl=...)` /
  `search(refresh_ttl 生效条件)` 失败信号与上游 `:935` / `:1222` 同款。
- **FR-005（`get_store()`）**：contextvar 链（上游 `config.py:32` 同款）· 上下文外
  `RuntimeError` · 与 `get_stream_writer` 同款注入机制。
- **FR-006（`Runtime.store` 注入）**：`CompiledGraph.store` → 每次运行 `Runtime.store`
  （B7F3 的「恒 None」措辞回溯 · 形状不变 · 节点 `if runtime.store:` 从恒 falsy → 真实）。
- **FR-007（`compile(store=)` 生效）**：B7F2 裁定 14 翻转——warning 移除 + store 真实
  接线；**其余五个注入项（`checkpointer` / `cache` / `transformers` / `debug` / `name`）
  「只记录不警告」口径不变**；B7F2 spec / acceptance / 冻结断言同批同步（MUST 扫描
  断言「恰好 1 条 warning」的既有测试）。
- **FR-008（C20 回溯）**：协议 docstring「v1 无实现…（v2）」→「实现已落地（B31F1）」
  注记（拆分而不删）· `public-api.md` C20 行状态更新。
- **FR-009（候选 Q3 · 语义搜索）**：若纳入——可选 `index` 参数 + **鸭子 embedding
  callable**（零依赖 · 不 import langchain_core）+ 向量存取 + 相似度检索（上游
  `stores.md` §Semantic search 语义对位）；若不纳入 ⇒ 登记余量 + owner（不留 v2）。
- **FR-010（零依赖红线）**：零 `langchain*` / `langgraph*` / `langsmith` import ·
  零环境变量 · 零出站 · 零后台线程（TTL 不支持 ⇒ 无 best-effort 删除任务问题）。
- **FR-011（差分）**：上游双跑差分场景（六方法行为 / 失败信号 / batch 去重 / TTL 怪癖 /
  `get_store` 上下文）· 上游缺席即 skip。

### 5. 成功标准（SC 骨架 · specify 轮细化为可度量条目）

- **SC-001**：上游双跑差分全 SAME（六方法 + 失败信号 + batch 去重 + TTL 怪癖）。
- **SC-002**：`runtime.store` 端到端——节点内读写 · 跨 invocation 持久 · 跨线程隔离
  （store 实例作用域与上游一致 · 实测钉死）。
- **SC-003**：`get_store()` 行为与上游同款（上下文内返回 / 上下文外 `RuntimeError`）。
- **SC-004**：`compile(store=)` warning 移除 + 生效；B7F2 acceptance 同步全绿；
  其余五注入项口径不变。
- **SC-005**：零依赖门禁全绿（G21 / G23 / G25 / G26 / G27）。
- **SC-006**：命名 / 签名快照同款（`InMemoryStore` 六方法参数名逐字 · 含
  `namespace_prefix` vs `prefix` 分歧照抄）。
- **SC-007**：（若 Q3 纳入）语义搜索鸭子 embedding 端到端 + 零依赖守卫。

### 6. 验收判据（= COMPAT §2 B31F1 行 · 逐条可判定）

`InMemoryStore` 交付（六方法 + Item + 怪癖照抄）· `Runtime.store` 注入（B7F3 措辞回溯）·
`compile(store=)` 生效（B7F2 裁定 14 翻转 + acceptance 同步）· `get_store()` 交付 ·
`batch` ops 细化（C20 登记例外）· 差分 D-01…（specify 轮编号）· 人工验证五段式。

### 7. 关键实体与契约（冻结面清单 · MUST NOT 改写）

| 冻结面 | 内容 | 本 feature 的动作 |
|---|---|---|
| **C20 `Store` 协议** | 六方法名 + 参数名 + 寻址语义（`tuple[str, ...]`） | **只细化 `batch` ops 表示**（登记例外 · B2F1 FR-203 已预授权）· 方法名 / 参数名零改动 |
| **`Runtime` 5 访问器** | `context` / `store` / `stream_writer` / `previous` / `execution_info` | `store` 字段**激活**（形状不变 · 「恒 None」措辞回溯） |
| **`compile()` 签名** | `store` 关键字已存在（B7F2 冻结） | 零签名改动 · 只翻转 warning 面 |
| **B7F2 裁定 14** | `store=` ⇒ 恰好 1 条 warning · 其余五项只记录 | **翻转 = 登记回溯**（拆分而不删）· 其余五项口径不变 |
| **facade 快照（G7/G15）** | 门面 10 | 若 `get_store()` 进 facade ⇒ 10→11 · **追认**（候选 Q4）· `InMemoryStore` 不进 facade（`MemorySaver` 先例 · 上游亦非顶层导出） |

### 8. 边界（本 feature 明确不做）

- **`SqliteStore`** —— COMPAT 标「可选」· 上游无此类（必须自研区）⇒ 候选 Q2（建议不做 ·
  另行立项 / 后续增量 · 避免范围爆炸）。
- **async store 方法**（`aget` / `abatch` / `adelete` / `alist_namespaces` / `asearch`）——
  归 **B30F1**（async 全套 · 步 29 · B2F1 契约 :152 已登记「不补异步变体」）。
- **子图 × store 共享** —— 归 **B27F1**（步 22 · 上游子图共享 store · 立项时核对承接）。
- **语义缓存 / 向量持久化后端** —— 上游 store 无此概念（不带入）；向量持久化不在
  `InMemoryStore` 上游语义内。
- **TTL 启用** —— 上游 `InMemoryStore` 未启用 `supports_ttl` ⇒ freegraph 照抄「不支持」
  （MUST NOT 擅自启用 = 偏离上游）。
- 新增门禁编号零 · Store 与 checkpoint **正交**（不与 `MemorySaver` / `SqliteSaver` 合并职责）。

### 9. 红线与质量门禁

- **零依赖**（宪法 II / IX · v1.7.0 / v1.17.0）：零 `langchain*` / `langgraph*` import ·
  零环境变量 · 零出站 · 零后台线程；embedding（若纳入）= 鸭子 callable（B29F1 X-01 模式）。
- **证据纪律**（原则 VIII）：上游断言带 `路径:行号` + 双跑实测；行号 specify 轮重核实。
- **冻结面三条**（宪法 v1.8.0）：B7F2 裁定 14 翻转 = 登记回溯 + 同批扫描冻结断言
  （MUST 找全断言「恰好 1 条 warning」的测试）；facade 变化（若 Q4=A）= 追认。
- **署名头**（原则 X / G30）：新文件全覆盖（B29F1 run #98 教训）。
- **人工验收**（原则 V）：五段式 + 一键验收 + EV 登记。

### 10. 交付物与后续（回溯修订义务表 · specify/plan 轮登记 · 实现轮同批执行）

| # | 对象 | 义务 |
|---|---|---|
| 1 | `specs/b7f2-compile/` | 裁定 14 翻转注记（拆分而不删）+ acceptance 同步 + 「恰好 1 条 warning」冻结断言扫描 |
| 2 | `specs/b2f1-contracts-protocols/` | C20 `batch` ops 细化注记 + `public-api.md` :152 / :301 / :360 状态更新 + 「MemoryStore」措辞重读注记 |
| 3 | `src/freegraph/contracts/runtime.py` | `store` 恒 `None`（B17 已砍）措辞回溯（FR-104 关联 · 拆分而不删） |
| 4 | `src/freegraph/contracts/protocols.py` | C20 docstring「（v2）」过时措辞回溯 |
| 5 | `COMPAT.md` | B31F1 行销账 + Store 机读行（:178「协议等价 · v1 无实现」→ 实现落地 · 同批）+ 下游承接行 + 功能域行 + 「MemoryStore」措辞重读 |
| 6 | facade（若 Q4=A） | G7/G15 快照 + 追认包（`get_store()` · 10→11） |
| 7 | 立项书 | §5.2 补 B31F1 行（现无此行 · COMPAT = 唯一权威 · 立项时补） |
| 8 | 行业报告 | :201 旧定位「Store 不进 v1」重读注记（仅分析框架 · 不动正文） |
| 9 | `harness/verification/B31F1/` | acceptance + manual-verification（五段式） |

### 依据

- `COMPAT.md`：:63（B31F1 行）· :105（步 20 · 前置 4/11/12）· :142 / :151（依赖边）·
  :272（Store 澄清）· :178（Store 机读行 · 行号 2026-11-26 订正版）· `## v1 圆满清单` 设计决定。
- 上游源码（`langgraph 1.2.11` · 2026-12-13 实测 · specify 轮 MUST 重核实）：
  `store/memory/__init__.py:136,183-195` · `store/base/__init__.py:51-80,311,526,563,724-727,733,745,756,784,866,935,952,966,1222` ·
  `store/base/batch.py:59,289` · `store/base/embed.py` · `config.py:32` · `runtime.py:115,152-165` ·
  `pregel/main.py:736-737`。
- 官方文档：`harness/docs/oss/python/langgraph/stores.md`（§Basic usage / §Listing items /
  §Semantic search :116 / §Using in LangGraph :167）· `persistence.md` · `add-memory.md`。
- 既有契约：`specs/b2f1-contracts-protocols/contracts/public-api.md`（C20 · FR-203）·
  `specs/b7f2-compile/spec.md`（裁定 14 · X-3）· `src/freegraph/contracts/protocols.py:243`。
- 先例：B14F1（MemorySaver · X-09 自研登记）· B29F1（X-01 零依赖鸭子 · X-02 缓存边界）·
  B28F1（warning 移除 + 销账模式 · B7F2 裁定 14 翻转同款治理）。
- `harness/reports/图框架的行业定位.md`：**仅取分析框架**（:201 旧定位已被 COMPAT v1 清单取代）。

---

## 给 `/speckit.specify` 的执行提示

### clarify 收窄纪律（发起者 2026-12-13 指示 · MUST）

- **先自查上游**：上游有答案 ⇒ 照抄 ⇒ **不许问**；只问「上游没答案」的点
  （必须自研区 / 上游自身无定论）；MUST NOT 把「可以照抄但抄起来麻烦」的点当决策点。
- **项目管理类问题不必问**（按推荐选项直接执行）；**代码功能实现类问题 MUST 提问**
  （发起者可能讨论）。

### 决策点候选（≤5 · 以下 4 个为必须自研区 / 上游无唯一答案项）

- **Q1（命名与导出面 · 功能实现类 · MUST 问）**：上游类名 = `InMemoryStore`（无
  `MemoryStore` 别名 · 实测）· COMPAT/B2F1 文档写「MemoryStore」= 宽写。
  **推荐**：主名 **`InMemoryStore`**（原则 XI 逐字）· **不补** `MemoryStore` 别名
  （freegraph 无历史包袱 · 别名 = 额外契约面）· COMPAT 措辞登记重读注记；落点
  `src/freegraph/persistence/`（与 `MemorySaver` 同处 · 层注册表核对）· **不进 facade**
  （`MemorySaver` 先例 · 上游亦非顶层导出）。
- **Q2（`SqliteStore` 范围 · 项目管理类可代决）**：COMPAT 标「可选」· 上游无此类。
  **推荐**：**本 feature 不做**（主线 = `InMemoryStore` + 三接线；`SqliteStore` 另行立项 /
  后续增量 · 避免范围爆炸 · 与 B6F1 交换格式同款裁法）· 登记余量 + owner。
- **Q3（语义搜索 / embedding · 功能实现类 · MUST 问）**：上游 `InMemoryStore(index=...)`
  可选向量索引（`stores.md` §Semantic search）· `embed.py` 硬 import langchain_core ⇒
  零依赖红线 ⇒ 鸭子边界。**推荐**：**纳入最小面**（可选 `index` 参数 + 鸭子 embedding
  callable + 向量存取 + 相似度检索 · B29F1 X-01 同款模式 · v1 定义①「对齐全部上游
  runtime 能力」）；若发起者要求更小增量 ⇒ 延期（owner = 后续增量 · 不留 v2 措辞）。
- **Q4（facade 追认包 · 项目管理类可代决）**：`get_store()` 是否进 facade（10→11 ·
  G7/G15 破冻结面）。**推荐**：**进 facade + 一次追认**（`get_stream_writer` 先例 ·
  上游同名公开 API · 节点外工具链可取用 = 钩子面）。

### 其他执行要求

- 上游行号 **MUST 在 specify 轮重新核实**（本提示词锚点 = 2026-12-13 实测 · 不得沿用）。
- **TTL 怪癖**（上游 `InMemoryStore` 未启用 `supports_ttl` ⇒ 不支持）MUST 照抄登记 ·
  MUST NOT「修正」（原则 XI）。
- **B7F2 裁定 14 翻转**是本 feature 最大的跨 feature 动作 ⇒ 实现轮 MUST 同批扫描
  「恰好 1 条 warning」冻结断言（承接义务 ①）+ B7F2 acceptance 同步（承接义务 ②）。
- 差分场景编号从 D-01 起（本 feature 目录内独立编号 · 与 B29F1 D-01…D-26 不冲突——
  各 feature 目录独立）。
- 完成后更新 `COMPAT.md`（B31F1 行 + Store 机读行 + 下游承接 + 功能域）+ 串行步 20 销账。
