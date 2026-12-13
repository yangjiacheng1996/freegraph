# Feature Specification: B31F1 · `Store` 实现 + `Runtime.store`（`InMemoryStore` · `get_store()` · `compile(store=)` 生效 · `batch` ops 细化）

**Feature Branch**: `b31f1-store`（无 before_specify 钩子 · `.specify/extensions.yml` 未注册 ⇒ 未创建分支）

**Created**: 2026-12-13

**Status**: Draft（2026-12-13 specify 轮完成 · 上游锚点已全部重新核实 · **Q1 / Q2 / Q3 / Q4 全部裁决** —— Q1 / Q3 = 发起者拍板 A · Q2 / Q4 = 项目管理类按推荐代决 · clarify 自查 3 项残留全部处置（含治理项 = 发起者拍板选项 A：宪法修订轮先行）· 零 [NEEDS CLARIFICATION] 残留 · **下一步 = `/speckit.constitution`（原则 VII 事实订正）→ `/speckit.plan`**）
· ⚠️ **2026-12-13 增量**：发起者裁决 B = **SqliteStore 纳入本 feature**（Q2 原裁决被推翻 ·
拆分而不删）+ 两项适配拍板（A2 纯 Python 向量面 · B1 sweeper 照抄含线程）+ 事实订正
（「上游无 SqliteStore」为错误断言）—— 全部落**文末增量节**（FR-013…FR-018 ·
P-24…P-30 · X-05/X-06 · D-13…D-19 · SC-010…SC-013 · US6 · 义务 #11…#14）。
· ✅ **2026-12-13 plan / tasks 已交付 · analyze 轮修复批次落盘**（M1–M8 / L1–L5 共 14 项 ·
发起者批准 · 全部注记式）· **下一步 = `/speckit.implement`**（analyze 订正（L2）：原 Status
「下一步 = constitution → plan」已过时 —— 宪法 v1.18.2 与 plan/tasks 均已完成）。

**Input**: User description: "B31F1 · `Store` 实现 + `Runtime.store` —— 交付上游 `BaseStore` 的零依赖内存实现 `InMemoryStore`（六方法 + `Item` + 失败信号逐字同款 · 含 TTL 不支持怪癖照抄）+ `get_store()`（contextvar 链 · 上下文外 `RuntimeError`）+ `Runtime.store` 真实注入（B7F3 的恒 `None` 措辞回溯）+ `compile(store=)` 生效（**B7F2 裁定 14 翻转** · warning 移除 + acceptance 同批同步）+ C20 `Store` 协议 `batch` ops 细化（`Any` 占位 ⇒ 具体 `Op` / `Result` 类型 · FR-203 预授权）。COMPAT 串行步 20（U3 · 前置步 4 B2F1 ✅ + 步 11 B7F3 ✅ + 步 12 B8F3 ✅）· v1 圆满清单 · 上游 Parity 主调 **SAME**（原则 XI：上游有 ⇒ 照抄 · 含怪癖）· 解锁 B7F2 `store` 生效面（依赖边 COMPAT :151）· MVP 必需（★ 不可砍）。"

## Clarify 候选（预登记证据档 · 2026-12-13）

> 收窄纪律（发起者 2026-12-13 指示 · MUST）：**先自查上游 ⇒ 上游有答案 ⇒ 照抄 ⇒ 不许问**；
> 只问「上游没答案」的点（必须自研区 / 上游自身无定论）。项目管理类问题按推荐直接执行；
> 代码功能实现类问题 MUST 提问（发起者可能讨论）。
> 本轮全部上游断言已于 **2026-12-13 对 `langgraph` 1.2.11 实装重新核实**
> （`~/.local/lib/python3.12/site-packages/langgraph/` · 原则 XI「换版本 MUST 重新核实」同款纪律）。

| 候选 | 类型 | 状态 | 结论 |
|---|---|---|---|
| **Q1** 命名与导出面 | 功能实现类 · MUST 问 | ✅ **已裁决 = A**（发起者 2026-12-13） | 主名 `InMemoryStore` · 不补别名 · 不进 facade |
| **Q2** `SqliteStore` 范围 | 项目管理类 · 可代决 | ✅ **已代决 = 不做** | 见下方 Q2 |
| **Q3** 语义搜索 / embedding | 功能实现类 · MUST 问 | ✅ **已裁决 = A**（发起者 2026-12-13） | 纳入最小面（鸭子 embedding · X-01） |
| **Q4** `get_store()` 是否进 facade | 项目管理类 · 可代决 | ✅ **已代决 = 进 facade + 一次追认** | 见下方 Q4 |

### Q1（命名与导出面）· ✅ **已裁决 = A**（发起者 2026-12-13 拍板 · 标记位 FR-001 已回填）

**裁决**：主名 **`InMemoryStore`**（原则 XI 逐字同名）· **不补** `MemoryStore` 别名 ·
落点 `src/freegraph/persistence/`（与 `MemorySaver` 同处 · 层注册表核对）· **不进 facade**
（上游亦非顶层导出 · `MemorySaver` 先例）· COMPAT / B2F1 的「MemoryStore」宽写登记**重读注记**
（拆分而不删 · 义务表 #2 / #5）。**用户导入面**（clarify 自查补记）=
`from freegraph.persistence import InMemoryStore`（`persistence/__init__.py` 的 `__all__`
追加 · `MemorySaver` 同型先例 `persistence/__init__.py:22,25`）。

**上游实测证据（2026-12-13 · `langgraph` 1.2.11）**：

- 上游类名 = **`InMemoryStore`**（`store/memory/__init__.py:136` `class InMemoryStore(BaseStore)`）·
  **无 `MemoryStore` 别名**（全模块 grep 无此名 · 2026-12-13 实测）；
- 上游导出路径 = `langgraph.store.memory.InMemoryStore`（**非顶层导出**）；
- COMPAT :63 / :105 与 B2F1 契约文档写「`MemoryStore`」= **宽写**（与上游实名不符）。

**选项**：

| 选项 | 内容 | 影响 |
|---|---|---|
| **A（推荐）** | 主名 **`InMemoryStore`**（原则 XI 逐字同名）· **不补** `MemoryStore` 别名 · 落点 `src/freegraph/persistence/`（与 `MemorySaver` 同处）· **不进 facade**（上游亦非顶层导出 · `MemorySaver` 先例）· COMPAT「MemoryStore」措辞登记重读注记（拆分而不删） | 与上游逐字一致（零摩擦迁移判据 SC-006 成立）；契约面最小；COMPAT 宽写走「重读注记」而非改名 |
| B | 主名 `InMemoryStore` + 补 `MemoryStore` 别名 | 兼容 COMPAT 字面 · 但别名 = 额外契约面（上游无 · 违背「逐字照抄」默认值）· 需偏离登记 |

### Q2（`SqliteStore` 范围）· ✅ 已代决 = **本 feature 不做**（项目管理类 · 按推荐执行）
· ⚠️ **2026-12-13 已被发起者裁决 B 推翻（SqliteStore 纳入本 feature）** —— 拆分而不删 ·
原裁决与原文保留于下 · 终局裁决与全部依据见文末「增量节（SqliteStore 纳入）」

**依据**：COMPAT :63 标「可选」· 上游**无此类**（必须自研区 · 上游 `store/` 下无 Sqlite 实现）⇒
无上游锚点可照抄 ⇒ 自研范围爆炸风险；与 B6F1 交换格式同款裁法（另行立项 / 后续增量）。
**处置**：登记余量 + owner（`SqliteStore` = 后续增量 · **不留 v2 措辞**）· COMPAT :63 行「可选
`SqliteStore`」随本 feature 销账时登记「未交付 · owner = 后续增量」。
⚠️ **事实订正（2026-12-13 · 原则 VIII · 拆分而不删）**：上文「上游无此类 / 上游 `store/` 下无
Sqlite 实现」**对 langgraph 1.2.11 不成立** —— 实测 `langgraph/store/sqlite/`（`base.py` 1514 行
+ `aio.py`）就在 core 内（`SqliteStore` / `AsyncSqliteStore` · `supports_ttl=True` ·
`sqlite/base.py:278,853`）；正确表述 = **上游有此类但非零依赖**（顶层硬 import `orjson` +
`sqlite_vec` + `threading`）⇒ 逐字照抄触碰宪法 I / II ⇒ freegraph 若做 = **无依赖适配版**
（必须自研区 ① 适配类 · 非「上游没有」）。

### Q3（语义搜索 / embedding）· ✅ **已裁决 = A**（发起者 2026-12-13 拍板 · 标记位 FR-009 已回填）

**裁决**：**纳入最小面** —— 可选 `index` 参数 + **鸭子 embedding callable**（零依赖 · 不 import
langchain_core · B29F1 X-01 同款模式）+ `_vectors` 向量存取 + `search(query=...)` 相似度检索
（上游 `stores.md` §Semantic search 语义对位）· 偏离登记 **X-01**（自研区 ①）·
SC-007 / D-12 生效（+~400 行预算已计入）。

**上游实测证据（2026-12-13 · `langgraph` 1.2.11）**：

- 上游 `InMemoryStore.__init__(*, index: IndexConfig | None = None)`（`store/memory/__init__.py:183`）·
  `index` 配置时走 `ensure_embeddings`；`_data` / `_vectors` 双 dict（`:176-195`）；
- 上游 `store/base/embed.py:17` **硬 import** `from langchain_core.embeddings import Embeddings`
  ⇒ 照抄 embed 模块 = **触碰零依赖红线**（宪法 I / II）⇒ freegraph 只能走**鸭子类型**边界
  （B29F1 X-01 零依赖鸭子先例 · 自研区 ①）；
- 官方文档 `harness/docs/oss/python/langgraph/stores.md` §Semantic search（:116 起）·
  `InMemoryStore` docstring 内嵌示例（`store/memory/__init__.py:13-76`：`embed_texts` 鸭子 callable）。

**选项**：

| 选项 | 内容 | 影响 |
|---|---|---|
| **A（推荐）** | **纳入最小面**：可选 `index` 参数 + **鸭子 embedding callable**（零依赖 · 不 import langchain_core）+ `_vectors` 向量存取 + 相似度检索（上游 `stores.md` §Semantic search 语义对位）· 偏离登记 X-01（自研区 ①：embed 硬依赖替换为鸭子边界） | 兑现 v1 定义①「对齐全部上游 runtime 能力」；+~400 行；`search(query=...)` 全参数面可用 |
| B | **延期**：本 feature 只交付无 `index` 的最小 `InMemoryStore`（`search` 的 `query` 参数不接受 / 显式失败指向 owner）· 语义搜索登记余量 + owner = 后续增量（不留 v2 措辞） | 规模 −~400 行；「全部 runtime 能力」判据留缺口（发起者需明示接受） |

### Q4（facade 追认包）· ✅ 已代决 = **`get_store()` 进 facade + 一次追认**（项目管理类 · 按推荐执行）

**依据**：`get_stream_writer` 先例（freegraph facade `src/freegraph/graph.py` 已导出 · 上游同名公开
API `langgraph.config.get_store`）· 节点外工具链可取用 = 「数据可导出、可被调用」钩子面（v1 定义②）。
**处置**：facade `__all__` 10 → 11 · G7/G15 快照破冻结面 = **一次追认**（宪法 v1.8.0 上限内）·
追认文字落 `harness/verification/B31F1/manual-verification.md`；`InMemoryStore` **不进** facade
（`MemorySaver` 先例 · 上游亦非顶层导出 · Q1 推荐项）。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 跨会话长期记忆（Priority: P1）

用户以 `compile(store=InMemoryStore())` 声明 store 后，图节点内经 `runtime.store` 读写**跨运行、
跨会话**的长期记忆（上游 `stores.md` §Using in LangGraph + `runtime.py:152-173` 官方示例同款场景：
`store.put(("users",), "user_123", {...})` → 节点内 `runtime.store.get(("users",), user_id)`）。
同一 store 实例在**多次 invocation 之间**保持数据（进程生命周期内）；不同 store 实例互相隔离。

**Why this priority**: Store = 上游官方 runtime 能力面 · 发起者 v1.0 定义①的直接判据（★ 不可砍）；
且本 story 打通 `compile(store=)` → `CompiledGraph.store` → `Runtime.store` 全链 = COMPAT 串行步 20
关键路径 + B7F2 `store` 生效面解锁（依赖边 COMPAT :151）。

**Independent Test**: 编译两张图共享同一 `InMemoryStore` 实例（或同一图两次 invocation），
节点写入 → 另一节点 / 另一次运行读出；全程无需 checkpointer（Store 与 checkpoint 正交）。

**Acceptance Scenarios**:

1. **Given** `store = InMemoryStore()` 且 `graph = builder.compile(store=store)`，节点 A 内
   `runtime.store.put(("users",), "u1", {"name": "x"})`，**When** 节点 B（同图后续节点）
   `runtime.store.get(("users",), "u1")`，**Then** 取回同值 `Item`（`value == {"name": "x"}`）。
2. **Given** 同上一轮已写入，**When** 再次 `graph.invoke(...)`（第二次 invocation），节点内
   `runtime.store.get(("users",), "u1")`，**Then** 仍取回（跨 invocation 持久 · 实例作用域）。
3. **Given** 两个独立 `InMemoryStore` 实例（或同一 store 的不同 namespace），**When** 分别读写，
   **Then** 互不可见（隔离性 · 上游实例作用域同款）。
4. **Given** `compile()` 未传 `store=`，**When** 节点内访问 `runtime.store`，**Then** 为 `None`
   （节点 `if runtime.store:` 分支安全跳过 —— 既有代码零破坏）。

### User Story 2 - `get_store()` 节点内取用（Priority: P1）

用户在节点函数内调用 `get_store()`（不经 `runtime` 参数）取回当前 store 并直接读写
（上游 `config.py:32-123` 官方示例同款）。在 runnable 上下文（节点 / task 执行）之外调用
⇒ `RuntimeError`（上游同款 —— 上游实现 = `get_config()[CONF][CONFIG_KEY_RUNTIME].store`，
复用 `get_config` 的 contextvar 链与失败信号）。

**Why this priority**: `get_store()` 是上游公开 API 同名面（US4 零摩擦迁移判据的组成）；
与 `get_stream_writer` 同款注入机制（freegraph 已有同构载体）。

**Independent Test**: 节点内 `get_store()` 返回与 `runtime.store` **同一实例**；模块顶层
（无运行上下文）直接调用 ⇒ 断言抛 `RuntimeError`。

**Acceptance Scenarios**:

1. **Given** `compile(store=store)` 的图，节点内调用 `get_store()`，**Then** 返回该 `store`
   （与 `runtime.store` 同一对象）。
2. **Given** 无运行上下文（模块顶层 / 普通函数内），**When** 调用 `get_store()`，
   **Then** 抛 `RuntimeError`（上游 `config.py:29` 同款失败信号 —— 文案逐字重核实钉死）。
3. **Given** 未传 `store=` 的图，节点内调用 `get_store()`，**Then** 返回 `None`
   （上游 `Runtime.store: BaseStore | None` 同款 —— 返回类型注解为 `BaseStore` 但实际可为 `None`，
   上游实测行为钉死 · **MUST NOT**「修正」为抛错）。

### User Story 3 - store 六方法直接读写（Priority: P1）

用户不经图、直接实例化 `InMemoryStore()` 并使用六方法：`get` / `search` / `put` / `delete` /
`list_namespaces` / `batch`（namespace = `tuple[str, ...]` 层级路径 · `search` 前缀检索 +
`limit` / `offset` / `filter` · `list_namespaces` 的 `prefix` 关键字 · `batch` 接受 op 列表并
去重）。方法签名 / 参数名 / 返回形状与上游 1.2.11 逐字一致（含 `namespace_prefix` 位置参数 vs
`prefix` 关键字参数的**上游命名分歧照抄不统一**）。

**Why this priority**: 六方法 = C20 协议冻结面的实现兑现；直接读写是 US1 / US2 的底层能力；
`batch` ops 细化（FR-003）是本 feature 的契约层交付物。

**Independent Test**: 纯 store 单测（不编译图）：put → get → search → list_namespaces → delete →
get(None) 全链 + batch 混合 ops + 去重语义 + TTL 失败信号。

**Acceptance Scenarios**:

1. **Given** 空 store，**When** `put(("docs",), "k1", {"v": 1})` 后 `get(("docs",), "k1")`，
   **Then** 返回 `Item`（`value` / `key` / `namespace` / `created_at` / `updated_at` 五字段 ·
   `__slots__` 同款）。
2. **Given** 已写入 `("docs", "a")` 与 `("docs", "b")` 与 `("other",)`，**When**
   `search(("docs",), limit=10, offset=0)`，**Then** 只返回 `("docs", …)` 前缀下条目
   （`filter` 键值过滤同款语义 · `SearchItem` 形状对位）。
3. **Given** 同上数据，**When** `list_namespaces(prefix=("docs",))`，**Then** 返回
   `(("docs", "a"), ("docs", "b"))`（排序 / `max_depth` / `limit` / `offset` 上游同款）。
4. **Given** 已写入条目，**When** `delete(("docs",), "k1")` 后 `get`，**Then** 返回 `None`。
5. **Given** 一个 op 列表（`GetOp` / `SearchOp` / `PutOp` / `ListNamespacesOp` 混合 + 重复 op），
   **When** `batch(ops)`，**Then** 结果按 op 顺序逐一对位 + 重复 op 语义与上游同款
   （差分 **D-06** 钉死 · ⚠️ **2026-12-13 analyze 订正（M2/L1）**：实为 `_prepare_ops` 语义 ——
   PutOp `(ns,key)` 折叠 + 其余逐位 + 未知 op `ValueError`；`_dedupe_ops` 属
   `AsyncBatchedBaseStore`/B30F1 · **不在本路径**（research Q-13）· 原引「`_dedupe_ops` 同款 /
   D-0x」保留为历史）。

### User Story 4 - 上游代码零摩擦迁移（Priority: P1）

已按上游 API 编写的代码（`from langgraph.store.memory import InMemoryStore` 形状 → 只换包名）
在 freegraph 上**零改动**运行：类名 `InMemoryStore`、六方法参数名（含 `namespace_prefix` vs
`prefix` 分歧）、`Item` 字段、TTL 不支持的失败信号（`NotImplementedError` 文案含类名插值）、
`get_store()` 的 `RuntimeError`，全部逐字同款。

**Why this priority**: 原则 XI「逐字照抄」+ US4 是本项目立项判据（只换包名不改脚本）在
store 面的直接延伸；怪癖（TTL 不支持）是兼容性面的一部分，MUST NOT「修正」。

**Independent Test**: 上游 ↔ freegraph 同场景双跑差分（D-01 起 · 上游缺席即 skip）。

**Acceptance Scenarios**:

1. **Given** 同一段六方法调用脚本，**When** 分别对上游 `InMemoryStore` 与 freegraph
   `InMemoryStore` 执行，**Then** 返回值 / 异常类型 / 异常文案（类名插值位除外——类名本身逐字
   相同 ⇒ 文案应全同）逐项一致。
2. **Given** `put(("x",), "k", {...}, ttl=5)`，**When** 两侧执行，**Then** 均抛
   `NotImplementedError`（`supports_ttl = False` 缺省 · `InMemoryStore` 未启用 —— 怪癖照抄）。

### User Story 5 - 声明面零副作用 + warning 翻转（Priority: P2）

不传 `store=` ⇒ 零 warning / 零 store 实例化 / `runtime.store` 为 `None`；传 `store=` ⇒
**生效**（B7F2 裁定 14 翻转：「恰好 1 条 warning」移除）；其余五个注入项
（`checkpointer` / `cache` / `transformers` / `debug` / `name`）「只记录不警告」口径**不变**。

**Why this priority**: 接线面收口；P2 因其依赖 US1 的 store 本体先行成立。

**Independent Test**: 编译期 warning 计数断言（翻转后：传 store ⇒ 0 条；五注入项单独传 ⇒ 仍 0 条）
+ B7F2 既有 acceptance 同批同步后全绿。

**Acceptance Scenarios**:

1. **Given** `compile()`（无 `store=`），**When** 编译，**Then** 零 warning、`CompiledGraph.store is None`。
2. **Given** `compile(store=InMemoryStore())`，**When** 编译，**Then** **零 warning**（裁定 14 翻转后）
   且 `CompiledGraph.store` 为传入实例、节点内 `runtime.store` 可见。
3. **Given** 仅传 `checkpointer=` / `cache=` / `transformers=` / `debug=` / `name=` 之一，
   **When** 编译，**Then** 零 warning（既有口径不变 · 断言不回退）。

### Edge Cases

- **`runtime.store` 在图外**：节点外直接访问 `CompiledGraph.store` 属性可读（记录面）；
  运行上下文外 `get_store()` ⇒ `RuntimeError`（非 `None`）——两条路径失败信号不同，均上游同款。
- **`put` 同 key 覆盖**：上游同款「更新」（`updated_at` 刷新；⚠️ **2026-12-13 analyze 订正（M3）**：
  `created_at` 保持为**疑点**非定论 —— research Q-10：上游 `_apply_put_ops`（`memory:404-416`）
  每次新建 Item · 疑似覆盖也刷新 `created_at` ⇒ 以 T025 D-02 双跑为终判 · T034 回填注记）。
  ✅ **T034 终判（2026-12-13 · D-02 双跑实测）**：上游覆盖 put **亦刷新 `created_at`**
  （`created_refreshed=True` 双侧一致）⇒ 原「`created_at` 保持」措辞**不成立**（已按双跑订正 ·
  拆分而不删）；freegraph `_apply_put_ops` / `INSERT OR REPLACE` 同款行为（D-02 SAME）。
- **`get` 未命中**：返回 `None`（非抛错、非空 Item）。
- **`delete` 未命中 key**：静默（上游 `delete` 经 `PutOp(ns, key, None, ttl=None)` 实现 ·
  不抛错——实测钉死）。
- **非法 namespace**（空元组 / 非字符串元素）：上游 `_validate_namespace` 失败信号逐字对位。
- **TTL 怪癖**：`supports_ttl = False`（`store/base/__init__.py:727` 缺省 · `InMemoryStore` 无覆写
  —— 2026-12-13 实测）⇒ `put(ttl=...)` 抛 `NotImplementedError`（`:920-924` 文案逐字）·
  `get/search` 的 `refresh_ttl` 参数接受但**无 TTL 可刷新**（忽略语义对位）。**MUST NOT 启用 TTL**。
- **`search(query=...)` × Q3（已裁决 = A）**: 鸭子 embedding 全参数面交付；embedding callable
  缺失而传 `query` ⇒ 显式失败（**MUST NOT** 静默忽略——静默忽略 = 上游缺陷类 · 更严登记）。
- **store 线程可见性**：同一实例跨线程共享（无 per-thread 隔离——上游 dict 同款）；
  「跨线程隔离」指**不同实例**互不可见（SC-002 措辞以此为准 · 上游实测钉死）。
- **`put` 的 value 非纯映射 / 非 JSON 可序列化**：上游**不校验**（2026-12-13 clarify 自查实测：
  `put` 接受任意对象值、甚至非 dict 裸字符串）⇒ **照抄不校验**（SAME · 原则 XI 行为面逐字）；
  C20 docstring「取值 MUST 为纯映射（可 JSON 序列化）」= 对下游 freechain 的**设计输入**、
  **非运行期断言** —— 该措辞登记重读注记（义务表 #2 · 拆分而不删）· **MUST NOT** 因该措辞
  新增校验（= 偏离上游行为面）。
- **子图 × store 共享**：归 B27F1（边界外 · 本 feature 不承诺）。

## Upstream Parity *(mandatory — 宪法 v1.9.0 原则 XI「上游优先」)*

**Upstream version**: `langgraph` **1.2.11**（取证于 2026-12-13 · `~/.local/lib/python3.12/site-packages/langgraph/` ·
本表全部行号为本轮**重新核实**值 —— 立项提示词锚点中若干行号与实装有 ±1–11 偏移，已按下表订正并保留原引注记）

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | 类名与继承 | `store/memory/__init__.py:136` `class InMemoryStore(BaseStore)` · 无 `MemoryStore` 别名 | 主名 `InMemoryStore` · 实现 L1 `Store` 协议（结构化子类型 · B7F2 裁定 2 先例） | SAME | 原则 XI 逐字 |
| P-02 | 构造签名 | `store/memory/__init__.py:183` `__init__(*, index: IndexConfig \| None = None)` · `__slots__` 四元（`:176-181`） | 同款（`index` 面已裁决纳入 · Q3 = A） | SAME | — |
| P-03 | `Item` 五字段 | `store/base/__init__.py:51-88`（`__slots__` `:65`：`value` / `key` / `namespace` / `created_at` / `updated_at` · namespace 强转 tuple · ISO 字符串反序列化分支） | 五字段 + `__slots__` 同款 | SAME | — |
| P-04 | `NamespacePath` | `store/base/__init__.py:311` `tuple[str \| Literal["*"], ...]` | freegraph C20 已收紧 `tuple[str, ...]`（P3 · 既有冻结） | SAME | 既有裁定不回改 |
| P-05 | `batch` 签名 | `store/base/__init__.py:733` `batch(ops: Iterable[Op]) -> list[Result]` | C20 `batch` ops 由 `Any` 占位 ⇒ 细化为上游 `Op` / `Result` 同款联合类型 | SAME | FR-203 预授权（只细化表示 · 方法名 / 参数名零改动） |
| P-06 | `get` 签名 | `store/base/__init__.py:756-776`（`namespace, key, *, refresh_ttl=None` → `Item \| None`） | 逐字同款 | SAME | — |
| P-07 | `search` 签名 | `store/base/__init__.py:779-853`（`namespace_prefix` **位置限定** `/` · `query` / `filter` / `limit=10` / `offset=0` / `refresh_ttl` → `list[SearchItem]`） | 逐字同款（含位置限定符）· `query` 面已裁决交付（Q3 = A） | SAME | 命名分歧（`namespace_prefix` vs `prefix`）照抄不统一 |
| P-08 | `put` 签名 + TTL 守卫 | `store/base/__init__.py:856-935` · `:920-924` `NotImplementedError`（文案含 `{self.__class__.__name__}` 插值） | 逐字同款（文案逐字 · 类名插值 = `InMemoryStore`） | SAME | — |
| P-09 | `delete` 实现路径 | `store/base/__init__.py:937-944`（经 `PutOp(ns, str(key), None, ttl=None)` · 未命中静默） | 行为同款（实现路径可不同 · 可观察行为逐字对位） | SAME | — |
| P-10 | `list_namespaces` 签名 | `store/base/__init__.py:946-970`（`*, prefix, suffix, max_depth, limit=100, offset=0` → `list[tuple[str, ...]]`） | 逐字同款 | SAME | — |
| P-11 | `supports_ttl` 缺省 | `store/base/__init__.py:727` `supports_ttl: bool = False` · `InMemoryStore` 无覆写（2026-12-13 实测 grep 零命中） | 照抄「不支持 TTL」· **MUST NOT 修正** | SAME | 怪癖 = 兼容性面（原则 XI 纪律 ②） |
| P-12 | op / result 类型 | `store/base/__init__.py:157/203/368/431`（`GetOp` / `SearchOp` / `ListNamespacesOp` / `PutOp` NamedTuple）· `:537` `Op =` 四元联合 · `:538` `Result = Item \| list[Item] \| list[SearchItem] \| list[tuple[str, ...]] \| None` · `:118` `SearchItem(Item)` | 同款类型族（落点 L1 契约层 · 具体载体 plan 轮定） | SAME | — |
| P-13 | batch 去重 | `store/base/batch.py:283` `_dedupe_ops`（立项提示词原引 `:289` · 本轮订正 `:283`） | 去重语义同款（差分钉死）⚠️ **analyze 订正（M2/Q-13）**：`_dedupe_ops` 属 `AsyncBatchedBaseStore`（B30F1）· **不在 InMemoryStore 路径** —— 实际语义 = `_prepare_ops`（PutOp 折叠 / 其余逐位 / 未知 op ValueError）· D-06 双跑钉死 | SAME | — |
| P-14 | `get_store()` 实现机制 | `config.py:32-123`：`return get_config()[CONF][CONFIG_KEY_RUNTIME].store` · 上下文外 ⇒ `get_config` 的 `RuntimeError`（`config.py:29`）· 无 store 图内返回 `None` | 与 `get_stream_writer` 同款注入机制（FR-005）· 失败信号 / `None` 行为逐字对位 | SAME | — |
| P-15 | `Runtime.store` 字段 | `runtime.py:115` `store: BaseStore \| None` · 官方示例 `:152-173` | `Runtime.store` 字段激活（形状不变 · 「恒 `None`」措辞回溯） | SAME | — |
| P-16 | compile → store 流向 | `pregel/main.py:736`（字段）/ `:774`（ctor 参数）/ `:820`（赋值）/ `:1188,1311,…`（逐次运行注入） | `CompiledGraph.store` → 每次运行 `Runtime.store` 同款流向 | SAME | — |
| P-17 | embed 依赖 | `store/base/embed.py:17` **硬 import** `langchain_core.embeddings` | 鸭子 embedding callable（Q3 = A 已裁决纳入）· 零 langchain import | DIFF | 自研区 ①（零依赖红线 · X-01）；语义对位 `stores.md` §Semantic search |
| P-18 | `abatch` 等 async 变体 | `store/base/__init__.py:745` `abatch`（及 `aget` 等） | **不交付**（归 B30F1 · B2F1 契约 :152 既有登记） | DIFF | 既有裁定（v1 无 async）· 非本 feature 偏离 |
| P-19 | facade 导出面 | 上游 `InMemoryStore` 非顶层导出 · `get_store` 在 `langgraph.config` | `get_store()` 进 freegraph facade（10→11 · Q4 追认）· `InMemoryStore` 不进 | DIFF | freegraph facade 约定（`get_stream_writer` 先例）· Q4 追认 |
| P-20 | `query` 无 index 的行为（**T034 增补** · X-04 对位） | `memory:268-285` `_embed_search_queries` 无 `index_config` ⇒ 返空 ⇒ `_batch_search` 走无分数分支（**静默忽略 query** · D-12b 双跑实测钉死：上游成功返回无分数条目） | **显式失败**（`ValueError` · 文案 tasks 定稿） | **STRICTER** | 自研区 ②（上游静默忽略类缺陷 ⇒ 更确定口径）· X-04 · 发起者可复议 |

### 差分场景组 *(mandatory)*

> 落点 ~~`tests/differential/parity_probe.py`~~ **`tests/differential/test_b31f1_store_parity.py`**
> （新文件 · B29F1 单文件骨架 · **2026-12-13 analyze 订正（M1）**：原写 parity_probe.py 有误 ——
> 该文件仅承载 D-78 同步 = T029）⇒ CI 的 Linux 全量档真跑（上游缺席即 skip ·
> B5F2 纪律）。编号本 feature 目录内独立（D-01 起）。**全部场景 2026-12-13 已完成上游侧实测预核**
> 的行为以「实测钉死」标注；实施轮 MUST 以双跑复核替代单侧读码断言。

| # | 场景 | 断言（行为 / 失败信号 / 判词） | 判词 |
|---|---|---|---|
| D-01 | 六方法基本链：put → get → search → list_namespaces → delete → get | 返回值逐字段一致（Item 五字段 / SearchItem / namespace 元组序列） | SAME |
| D-02 | 同 key 覆盖 put | `updated_at` 刷新 · 值更新 · **`created_at` 终判 = 覆盖亦刷新**（T034 · D-02 双跑实测 `created_refreshed=True` 双侧一致 · Q-10 疑点闭环 · 原写「保持——实测钉死」撤回 · 拆分而不删） | SAME |
| D-03 | get / delete 未命中 | `get` → `None` · `delete` 静默无异常 | SAME |
| D-04 | `search` 前缀 + limit / offset / filter | 结果集与顺序逐项一致（含 filter 键值过滤） | SAME |
| D-05 | `list_namespaces` prefix / suffix / max_depth / limit / offset | 元组列表逐项一致 | SAME |
| D-06 | batch 混合 ops + 重复 op 去重 | 结果按序对位 · 去重行为与 `_dedupe_ops` 同款 | SAME |
| D-07 | `put(ttl=5)` TTL 怪癖 | 两侧均抛 `NotImplementedError` · 文案逐字一致 | SAME |
| D-08 | 非法 namespace（空元组 / 非 str 元素） | 失败信号类型与文案逐字一致（`_validate_namespace` 对位） | SAME |
| D-09 | `get_store()` 三态：图内（= runtime.store 同实例）/ 图内无 store（`None`）/ 上下文外（`RuntimeError`） | 三态行为与失败信号逐字一致 | SAME |
| D-10 | `compile(store=)` 端到端：节点 `runtime.store` 读写 + 跨 invocation 持久 | 节点可观察行为一致 · 第二次 invocation 数据仍存 | SAME |
| D-11 | 不同 store 实例隔离 / 同实例跨线程共享 | 隔离与共享语义一致（实例作用域） | SAME |
| D-12 | `index` + 鸭子 embedding：写入向量化 + `search(query=...)` 相似度检索（Q3 = A · 已裁决纳入） | 向量存取与检索结果语义对位（embedding 为确定性 fake · 排序 / 相似度行为一致） | SAME（embed 载体 = DIFF · 见 X-01） |
| D-12b | `query` 无 index（**2026-12-13 analyze 补行（M4）** · X-04 承载） | 上游成功（无分数返回 · 静默忽略 query）vs freegraph 显式失败 ⇒ 判词 **STRICTER** 显式登记（P-20 探针实测钉死） | STRICTER |

### 偏离登记 *(仅限三类 · 其余一律照抄)*

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| X-01 | 自研区 ①（零依赖红线） | 上游 `embed.py:17` 硬 import `langchain_core.embeddings`（P-17 DIFF） | 宪法 I / II 零依赖红线 ⇒ embedding 走鸭子 callable（B29F1 X-01 同款模式）；只抄行为面不抄依赖 | B31F1 本体登记 · 无需追认（红线优先是自研区明文授权 · Q3 = A 已裁决纳入） |
| X-02 | 破冻结面（B7F2 裁定 14 翻转） | 「`store=` ⇒ 恰好 1 条 warning」（B7F2 spec :179 · X-3 偏离 · FR-016 / SC-015 / T011 / T019） | v2 已取消 + Store 实现落地 ⇒ warning 语义过期（「警告永不过期」前提已失效）；COMPAT :272 v1 圆满清单裁定取代 | B31F1 登记回溯（拆分而不删）+ B7F2 spec / acceptance / 冻结断言同批同步 + 发起者追认 ≤ 1 次 |
| X-03 | 破冻结面（facade 10→11 · Q4 代决） | G7 / G15 门面快照「10 导出」 | `get_store()` 进 facade（`get_stream_writer` 先例 · 钩子面） | 一次追认（`harness/verification/B31F1/manual-verification.md`） |
| X-04 | 自研区 ②（上游静默忽略类缺陷 ⇒ 更确定口径）· **STRICTER** | 上游 `search(query=...)` 无 index 时**静默忽略** query（`_embed_search_queries` 返空 ⇒ 无分数分支 · 读码 `memory:268-285`/`memory:312` + D-12b 双跑实测钉死：上游成功返回无分数条目） | freegraph **显式失败**（`ValueError` · 文案含 "requires a store configured"）—— 配置错误静默吞掉 = 缺陷类；更确定口径（**2026-12-13 T034 增补 · 拆分而不删** · D-12b 判词 STRICTER 承载） | B31F1 本体登记 · 无需追认（自研区 ② 明文授权）· 发起者可复议（复议 = 改照抄 + 本表注记） |

> 三态一致性自检（宪法 v1.12.0）：X-01 ↔ P-17（DIFF ↔ 自研区）· X-02 / X-03 为冻结面翻转 / 追认项
> （非上游语义分叉 · 不产生对照表行）· P-18 / P-19 的 DIFF 分别由既有裁定（B2F1 :152）与 Q4 追认承接。

### 破冻结面的回溯修订清单

| 冻结面 | 回溯修订位置 | 冻结断言处置 | 追认 |
|---|---|---|---|
| B7F2 裁定 14（恰好 1 条 warning） | `specs/b7f2-compile/spec.md`（裁定 14 / FR-016 / SC-015 / 引文差异 4 / Session 记录）+ `specs/b7f2-compile/tasks.md` T011 / T019 注记 | **拆分而不删**；既有断言扫描 MUST 找全（预扫命中 **4 处**：`tests/facade/test_compiled_graph.py:210`「v1 不支持 Store」+ T019 warning 计数测试 + `specs/b7f2-compile/research.md:161` 文档面 + **`tests/differential/parity_probe.py:4588,4707,4758` 的 `store_warning_count` 差分冻结断言（D-78 · 2026-12-13 clarify 自查补扫 · 初版漏列）**）· 替换 MUST NOT 弱于原断言（宪法 v1.14.0：翻转为「传 store ⇒ **0 条** + 生效」为**更强**判据） | 本 feature 追认包 ①（X-02） |
| C20 `Store` 协议 docstring（「v1 无实现…（v2）」+ `batch(ops: Any)` 占位） | `src/freegraph/contracts/protocols.py:243` docstring（拆分而不删 · 补「实现已落地（B31F1）」注记）+ `specs/b2f1-contracts-protocols/contracts/public-api.md` :152 / :301 / :333 / :360 状态更新 | batch 签名冻结（FR-203）**不破**（只细化 ops 表示 · 方法名 / 参数名零改动） | B2F1 FR-203 预授权（无需新追认） |
| `Runtime.store`「恒 `None`（B17 已砍）」措辞 | `src/freegraph/contracts/runtime.py:158` docstring（拆分而不删 · FR-104 关联） | 字段形状零改动（`store: Any = None` 不动或仅注记）· 无冻结断言依赖「恒 None」语义（实施轮扫描确认） | 无需追认（措辞回溯） |
| COMPAT `Store` 机读行（:178「协议等价 · v1 无实现」） | `COMPAT.md` :178 + :63（B31F1 行销账）+ :105（步 20 销账）+ :142 / :151（依赖边）+ :260（功能域行）+ :272（Store 澄清）+ :291（证据节） | ⚠️ `tests/contracts/test_b24f1_compat.py:148-173` `test_store_machine_row_matches_baseline`（唯一授权差异 = B11F1 batch 措辞）⇒ 机读行更新会同批**打破该冻结断言** ⇒ 断言按 v1.14.0「替换不弱于原断言」更新（逐字 baseline 机制保留 · 授权差异清单 +B31F1 条目） | 本 feature 追认包 ①（并入 X-02 说明） |
| facade 快照（G7 / G15 · 10 导出） | `src/freegraph/graph.py` `__all__` 10 → 11（+`get_store`） | 快照断言同批更新（11） | 本 feature 追认包 ②（X-03 · ≤ 1 次上限内） |
| 立项书 §5.2（无 B31F1 行） | `harness/proposals/立项书.md` §5.2 补行（COMPAT v1 圆满清单 = 唯一权威 · 立项时补） | 无冻结断言 | 无需追认（补行） |
| 行业报告旧定位（:201 附近「Store 不进 v1」） | `harness/reports/图框架的行业定位.md` 重读注记（仅分析框架 · 不动正文） | 无冻结断言 | 无需追认（注记） |
| **宪法原则 VII 条文**（「freegraph v1 MUST NOT 提供 Store……实现后补（v2）」· `constitution.md:300-303`） | **独立 `/speckit.constitution` 修订轮先行**（处置 = 事实订正：「v1 MUST NOT 提供 Store（v2）」→「Store 实现归 B31F1 · COMPAT v1 圆满清单设计决定 1 取代旧定位」· 先例可循：宪法 1.15.1 / 1.15.2 / 1.16.1 事实订正 PATCH 系列）· 修订完成前 **MUST NOT** 进入 `/speckit.plan` | 无冻结断言 · 但实现/验收轮的宪法一致性核查以修订后正文为权威 | **处置 = 发起者 2026-12-13 拍板选项 A**（clarify 自查残留项 ③） |

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001（`InMemoryStore` 六方法）**: 系统 MUST 提供 `InMemoryStore`（上游同名 · `src/freegraph/persistence/` 落点 ·
  与 `MemorySaver` 同处），实现六方法且签名逐字对位上游 1.2.11（P-06 / P-07 / P-08 / P-10 / P-05）：
  `get(namespace, key, *, refresh_ttl=None)` / `search(namespace_prefix, /, *, query=None, filter=None, limit=10, offset=0, refresh_ttl=None)` /
  `put(namespace, key, value, *, ttl, index…)` / `delete(namespace, key)` /
  `list_namespaces(*, prefix=None, suffix=None, max_depth=None, limit=100, offset=0)` /
  `batch(ops)`；`Item` 五字段 + `__slots__` 同款（P-03）；满足 C20 `Store` 协议
  （`runtime_checkable` 判定通过 · 上游形状 store 亦可反向满足 = 双向兼容判据）。
  ⚠️ 导出名 **已裁决（Q1 = A · 发起者 2026-12-13）**：主名 **`InMemoryStore`** · **不补**
  `MemoryStore` 别名 · 不进 facade（COMPAT / B2F1「MemoryStore」宽写 = 重读注记 · 义务表 #2 / #5）。
- **FR-002（`search` 语义）**: `search` MUST 前缀匹配 namespace（`namespace_prefix` 逐层前缀）·
  支持 `filter` 键值过滤（值含于条目 value 的对位语义 · 上游实测钉死）· `limit`（缺省 10）/
  `offset`（缺省 0）分页 · 返回 `Item` 列表（`SearchItem` 形状对位 · `score` 字段承载语义 ——
  仅 `query` 语义检索路径 · Q3 = A 已裁决纳入）。
  排序 / 缺省序 MUST 与上游双跑一致（D-04）。
- **FR-003（`batch` ops 细化）**: C20 `Store.batch` 的 `ops: Any` 占位 MUST 细化为上游同款
  `Op` / `Result` 具体类型（P-12：`GetOp` / `SearchOp` / `PutOp` / `ListNamespacesOp` NamedTuple 四元 +
  `Op` / `Result` 联合）· 重复 op 语义与上游同款（D-06 · ⚠️ **analyze 订正（M2/Q-13）**：实为
  `_prepare_ops` 语义（折叠/逐位/未知 op）· `_dedupe_ops` 属 `AsyncBatchedBaseStore`/B30F1 ·
  不在本路径）· 方法名 / 参数名（`ops` 逐字）零改动
  （FR-203 冻结不破）· C20 docstring 同步注记（拆分而不删）。
- **FR-004（TTL 不支持怪癖）**: `InMemoryStore` MUST NOT 启用 TTL（`supports_ttl` 维持 `False`）；
  `put(ttl=<非 None>)` MUST 抛 `NotImplementedError` 且文案与上游 `store/base/__init__.py:920-924` 逐字同款
  （含类名插值 `InMemoryStore`）；`get` / `search` / `list_namespaces` 的 `refresh_ttl` 参数 MUST 接受
  但按「无 TTL 可刷新」语义对位（D-07 差分钉死）。**MUST NOT**「顺手修正」启用 TTL。
- **FR-005（`get_store()`）**: 系统 MUST 提供 `get_store()`：节点 / task 运行上下文内返回当前
  `Runtime.store`（与 `runtime.store` 同一实例）；无 store 图内返回 `None`（P-14 上游实测）；
  runnable 上下文外抛 `RuntimeError`（文案上游同款）；注入机制 MUST 与 `get_stream_writer` 同款
  contextvar 链（MUST NOT 另立第二条路径）；`get_store()` MUST 进 facade（Q4 代决 · 10→11 追认）。
- **FR-006（`Runtime.store` 注入）**: `compile(store=...)` 传入的实例 MUST 经 `CompiledGraph.store`
  → 每次运行注入 `Runtime.store`（P-16 流向同款）；`Runtime` 字段形状零改动；`runtime.py:158`
  「恒 `None`（B17 已砍）」docstring MUST 同批回溯注记（拆分而不删 · FR-104 关联）。
- **FR-007（`compile(store=)` 生效 + 裁定 14 翻转）**: 传 `store=` MUST 真实生效（US1 全链）且
  MUST NOT 再发「v1 不支持 Store」warning（B7F2 裁定 14 翻转 · X-02）；不传 `store=` ⇒ 零 warning /
  零实例化 / `CompiledGraph.store is None`；其余五注入项（`checkpointer` / `cache` / `transformers` /
  `debug` / `name`）「只记录不警告」口径 MUST 不变；B7F2 spec / acceptance / 冻结断言 MUST 同批同步
  （扫描义务：「恰好 1 条 warning」断言找全 —— 预扫命中 `tests/facade/test_compiled_graph.py:210`
  + T019 计数测试 + `research.md:161`）；替换断言 MUST NOT 弱于原断言（宪法 v1.14.0）。
- **FR-008（C20 回溯）**: `protocols.py:243` docstring「v1 无实现…（v2）」MUST 修订为「实现已落地
  （B31F1）」注记（拆分而不删）；`specs/b2f1-contracts-protocols/contracts/public-api.md` C20 相关行
  （:152 / :301 / :333 / :360）状态 MUST 同批更新。
- **FR-009（语义搜索 · Q3 = A 已裁决 · 发起者 2026-12-13）**: MUST 交付**最小面**——可选 `index`
  参数（上游 `IndexConfig` 语义对位）+ **鸭子 embedding callable**（零 langchain import · 自研区 ①
  · X-01 登记 · B29F1 X-01 模式）+ `_vectors` 向量存取 + `search(query=...)` 相似度检索
  （上游 `stores.md` §Semantic search 语义对位 · 确定性 fake embedding 下与上游双跑对位 = D-12）；
  embedding callable 的判定面 = 可调用 + 返回向量序列的鸭子（MUST NOT 强制类型 / MUST NOT import
  `langchain_core`）。
- **FR-010（零依赖红线）**: 本 feature 全部新代码 MUST 零 `langchain*` / `langgraph*` / `langsmith`
  import · 零环境变量 · 零出站 · 零后台线程（TTL 不支持 ⇒ 无 best-effort 删除任务问题）；门禁
  G21 / G23 / G25 / G26 / G27 MUST 全绿。
  ⚠️ **增量修订（2026-12-13 裁决 B · 义务 #14 · analyze 补内联指针（M7））**：「零后台线程」限
  `InMemoryStore` 与主链 —— `SqliteStore` TTL sweeper = **上游照抄具名例外**（FR-014 · B1 裁决 ·
  线程 ≠ 依赖 · 不触宪法 I/II/IX）；「TTL 不支持 ⇒ 无删除任务」仅对 `InMemoryStore` 成立
  （`SqliteStore` `supports_ttl=True` · 两 store 各对其上游）。
- **FR-011（差分）**: MUST 交付 D-01…D-12**(+b)** 双跑差分场景（上游缺席即 skip ·
  (+b) = D-12b STRICTER 承载行 · analyze 补（M4））；
  行为断言 MUST 以双跑实测支撑（只读源码不足以支撑 —— 原则 XI 锚点纪律）。
- **FR-012（署名头 / 人工验收）**: 新文件 MUST 携带署名头（原则 X / G30 · B29F1 run #98 教训）；
  MUST 交付五段式人工验证记录 + 一键验收 + EV 登记（`harness/verification/B31F1/`）；
  COMPAT.md MUST 同批销账（B31F1 行 + Store 机读行 + 下游承接 + 功能域 + 步 20）+ 立项书 §5.2 补行
  + 行业报告 :201 重读注记。

### Key Entities

- **`InMemoryStore`**: 零依赖内存 store 实现 —— 命名空间（`tuple[str, ...]` 层级路径）→ key → 条目
  的进程内存储；可选向量索引（Q3 = A 已裁决纳入 · 鸭子 embedding）；生命周期 = 调用方持有（实例作用域）。
- **`Item` / `SearchItem`**: 存储条目 —— `value`（纯映射 · 可 JSON 序列化）/ `key` / `namespace` /
  `created_at` / `updated_at` 五字段；`SearchItem` 为其对位子类型。
- **`Op` / `Result`**: batch 操作请求与结果的类型族（`GetOp` / `SearchOp` / `PutOp` /
  `ListNamespacesOp` · `Op` 四元联合 · `Result` 五元联合）—— C20 `batch` 占位的细化载体。
- **`Runtime.store`**: 节点侧 store 句柄（每任务执行可见 · 与 `get_store()` 同实例）。
- **`CompiledGraph.store`**: 编译产物的 store 记录面（compile 注入 · 运行期逐次分发）。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 上游双跑差分 D-01…D-12 在 CI Linux 全量档**全部 SAME** + **D-12b STRICTER
  显式登记**（analyze 补（M4）· X-04 承载）
  （六方法行为 / 失败信号 / batch 语义 / TTL 怪癖 / `get_store` 三态 / 语义检索 · 0 未登记例外）。
- **SC-002**: `runtime.store` 端到端可判定：节点内读写 ✓ · 跨 invocation 持久 ✓ · 实例隔离 ✓
  （D-10 / D-11 全绿；未传 store 时 `runtime.store is None` 回归零破坏）。
- **SC-003**: `get_store()` 三态与上游逐项一致（图内同实例 / 图内无 store `None` / 上下文外
  `RuntimeError` · D-09 全绿）。
- **SC-004**: `compile(store=)` 翻转判据全绿：传 store ⇒ 0 warning + 生效；不传 ⇒ 0 warning；
  五注入项 0 warning 口径不变；B7F2 既有 acceptance 同批同步后**全绿**（无永久红）；
  「恰好 1 条 warning」冻结断言替换强度 ≥ 原判据。
- **SC-005**: 零依赖门禁 G21 / G23 / G25 / G26 / G27 全绿；新增依赖 = 0；
  `pip show langchain-core` / `langsmith` 在依赖树中仍为缺席。
- **SC-006**: 命名 / 签名快照同款：`InMemoryStore` 六方法参数名逐字（含 `namespace_prefix` 位置限定
  vs `prefix` 关键字分歧）· `Item` 五字段 · TTL 失败文案逐字 —— 快照断言全绿。
- **SC-007**（Q3 = A · 已裁决纳入）: 语义搜索端到端（鸭子 fake embedding 确定性输出）：`put(index=…)` 向量化 +
  `search(query=…)` 相似度排序与上游语义对位（D-12 全绿）+ 零 langchain import 守卫绿。
- **SC-008**: 人工验收记录（五段式）落 `harness/verification/B31F1/manual-verification.md` 且含
  fake / 真实两轮实测输出 + 文档守卫断言（宪法 v1.13.0：守卫安排在记录写就之后）；
  追认包（X-02 / X-03）文字落同一记录。
- **SC-009**: COMPAT.md 销账完成：B31F1 行（:63）· 步 20（:105）· Store 机读行（:178 · 含
  `test_store_machine_row_matches_baseline` 同批更新）· 功能域行（:260）· Store 澄清（:272）·
  依赖边（:142 / :151）全部同批一致；立项书 §5.2 补行；行业报告 :201 重读注记。

## Assumptions

1. **Q2 代决**（项目管理类）：`SqliteStore` 本 feature 不做 —— 上游无此类（必须自研区）·
   COMPAT 标「可选」；余量 + owner = 后续增量登记（不留 v2 措辞）。发起者可复议。
   ⚠️ **2026-12-13 已被发起者裁决 B 推翻**（SqliteStore 纳入本 feature · 且「上游无此类」
   经实修为错误断言 —— 见 Q2 节事实订正 + 文末增量节）—— 拆分而不删 · 本条保留为历史。
2. **Q4 代决**（项目管理类）：`get_store()` 进 facade（10→11 · `get_stream_writer` 先例 ·
   一次追认 X-03）；`InMemoryStore` 不进 facade（上游亦非顶层导出 · `MemorySaver` 先例）。发起者可复议。
3. **store 持久性边界**：`InMemoryStore` = 进程内内存（重启即失）—— 上游同款语义；
   「跨会话持久」指**同一实例生命周期内**跨 invocation / 跨节点（非进程重启）。
4. **前置全部已交付**：B2F1（C20 冻结 + FR-203 预授权）/ B7F3（`Runtime` 5 访问器）/
   B7F2（`compile(store=)` 接受面）/ B14F1（`persistence/` 落点 + X-09 模式）/ B8F3（注入先例）
   —— 2026-12-13 仓库现状核实成立。
5. **治理权威**：「Store 不进 v1」为行业报告旧定位（:201 附近）· 已被 COMPAT v1 圆满清单取代
   （:272「v2 已取消，`Store` 实现归 B31F1」· 设计决定 1）。⚠️ **宪法原则 VII 条文
   （「v1 MUST NOT 提供 Store……实现后补（v2）」）与本 feature 正面冲突 —— 处置 = 发起者
   2026-12-13 拍板选项 A**：**独立 `/speckit.constitution` 修订轮先行**（原则 VII 事实订正 ·
   PATCH 级 · 先例可循）· **修订完成前 MUST NOT 进入 `/speckit.plan`**（已登记
   破冻结面回溯修订清单末行）。
6. **上游版本**：langgraph 1.2.11（2026-12-13 核实）；上游换版 ⇒ 全部锚点 MUST 重新核实（原则 XI）。
7. **行号订正**：立项提示词锚点与 1.2.11 实装的偏移已在本 spec 逐条订正（`batch.py:283`（原引 :289）·
   `put` TTL 守卫 `:920-924`（原引 :935）· `search` def `:779`（原引 :784）· `list_namespaces` def
   `:946`（原引 :952/:966）等）—— 原引号在交付物注记中保留（拆分而不删）。
8. **差分 skip 纪律**：上游缺席（差分环境无 langgraph 安装）⇒ 相应场景 skip（B5F2 纪律）；
   本机已实装 1.2.11 ⇒ CI 全量档可真跑。

## 交付物与回溯修订义务表（实现轮同批执行 · specify 轮登记）

| # | 对象 | 义务 | 承接 FR / SC |
|---|---|---|---|
| 1 | `specs/b7f2-compile/` | 裁定 14 翻转注记（拆分而不删）+ acceptance 同步 + 「恰好 1 条 warning」冻结断言扫描（预扫命中 **4 处**：`tests/facade/test_compiled_graph.py:210` + T019 计数测试 + `research.md:161` + `tests/differential/parity_probe.py:4588,4707,4758` 的 `store_warning_count` 差分断言 D-78） | FR-007 / SC-004 / X-02 |
| 2 | `specs/b2f1-contracts-protocols/` | C20 `batch` ops 细化注记 + `public-api.md` :152 / :301 / :333 / :360 状态更新 + 「MemoryStore」措辞重读注记 + 「取值 MUST 为纯映射」措辞重读注记（= 设计输入 · 非运行期断言 · 上游 put 实测不校验） | FR-003 / FR-008 / Q1 |
| 3 | `src/freegraph/contracts/runtime.py` | `store` 恒 `None`（B17 已砍）措辞回溯（FR-104 关联 · 拆分而不删） | FR-006 |
| 4 | `src/freegraph/contracts/protocols.py` | C20 docstring「（v2）」过时措辞回溯 + `batch` ops 类型注记 | FR-001 / FR-003 / FR-008 |
| 5 | `COMPAT.md` | B31F1 行（:63）销账 + Store 机读行（:178 · 含 `test_store_machine_row_matches_baseline` 同批更新）+ 下游承接行（:151 侧）+ 功能域行（:260）+ 步 20（:105）+ Store 澄清（:272）+ 「MemoryStore」措辞重读 | FR-012 / SC-009 |
| 6 | facade（Q4 代决 = 进） | `src/freegraph/graph.py` `__all__` 10→11（+`get_store`）+ G7/G15 快照更新 + 追认包（X-03） | FR-005 / SC-008 |
| 7 | `harness/proposals/立项书.md` | §5.2 补 B31F1 行（现无此行 · COMPAT = 唯一权威） | FR-012 / SC-009 |
| 8 | `harness/reports/图框架的行业定位.md` | :201 附近旧定位「Store 不进 v1」重读注记（仅分析框架 · 不动正文） | FR-012 |
| 9 | `harness/verification/B31F1/` | acceptance + manual-verification（五段式 · fake / 真实两轮 + 零出站 socket 观测 + 追认文字） | SC-008 |
| 10 | `tests/differential/` | D-01…D-12 双跑差分 + 缺席即 skip | FR-011 / SC-001 |

---

## 增量节（2026-12-13 · 发起者裁决 B：`SqliteStore` 纳入本 feature）

> **裁决记录**（发起者 2026-12-13 · 本会话拍板 · 原文要点）：
> 「图框架常用于智能体开发，而智能体是一种低并发的、急需数据库和 SQL 语句的应用，
> sqlite 能够保证这些的同时，无需用户建立中间件，使得智能体可以开箱即用。所以在众多
> store 中我觉得有必要实现 sqlite store。本项目依旧零依赖，所以需要引入其他项目的
> 源码到本项目中。」⇒ **B = `SqliteStore`（无依赖适配版）纳入 B31F1**。
> 两项适配决策点同轮拍板：**A2 = 纯 Python 向量面**（去 `sqlite_vec` · 与
> `InMemoryStore` 纯 Python 路径同形态）· **B1 = TTL sweeper 照抄含 daemon 线程**
> （FR-010「零后台线程」措辞同批修订 · 线程 ≠ 依赖 · 不触宪法红线）。
> 原 Q2「不做」裁决**被本裁决推翻**（拆分而不删 · 见 Q2 节注记）。

### 增量 · 事实基础（2026-12-13 实测 · `langgraph` 1.2.11 · `langgraph/store/sqlite/`）

| 面 | 上游实况（`路径:行号`） | 对 freegraph 的意义 |
|---|---|---|
| 类与规模 | `SqliteStore(BaseSqliteStore, BaseStore)`（`sqlite/base.py:787`）· base.py **1514 行** + `aio.py`（async ⇒ B30F1） | 同步面 = 本增量对象 |
| 构造 | `__init__(conn: sqlite3.Connection, *, deserializer=None, index: SqliteIndexConfig\|None=None, ttl: TTLConfig\|None=None)`（`:855-882`）· `from_conn_string(conn_string, *, index, ttl)` contextmanager（`:1012-1039` · `check_same_thread=False` + autocommit + finally close） | **纯标准库 `sqlite3`** ✓ 零依赖兼容 |
| Schema | `store` 表（prefix/key/value/created_at/updated_at + PK + prefix 索引 + `expires_at`/`ttl_minutes` 列 + 部分索引）+ `store_vectors` 表（prefix/key/field_name/embedding BLOB + FK CASCADE）+ `store_migrations`/`vector_migrations` 迁移账本（`:43-90,1073,1102`） | **`store_vectors` 上游就是普通表 + BLOB** —— sqlite-vec 只在**查询期**提供 `vec_distance_*` SQL 函数（`:509-518` + `:1098` `sqlite_vec.load`）⇒ A2 适配 = 表结构可照抄 · 距离函数移 Python |
| TTL | `supports_ttl = True`（`:278,:853`）· **过期项在 swept 前仍可读**（读取不过滤 · `:1139` 仅 DELETE 过滤）· daemon **sweeper 线程** `ttl-sweeper`（`:1194` · `start_ttl_sweeper(sweep_interval_minutes)` `:1145` / `stop_ttl_sweeper(timeout)` `:1203` / `sweep_ttl()` `:1129`） | B1 照抄 ⇒ TTL 是**真实能力面**（与 `InMemoryStore` 的 `supports_ttl=False` 怪癖并存不悖 —— 各对其上游） |
| JSON | `orjson`（dumps/loads + `orjson.Fragment` 部分序列化 · `:14,192-205`） | 机械替换 stdlib `json`（X-05）· 失败文案 DIFF 注记 |
| 向量 | `sqlite_vec`（`serialize_float32` `:1358,1391` · `vec_distance_cosine/L2/L1` `:509-518` · `distance_type` 配置 `cosine`（缺省）/`l2`/`inner_product` `:506-518`） | A2 = Python 侧余弦（与 InMemoryStore 路径同形态）· `distance_type` 语义对位（X-06） |
| 并发 | `threading.Lock`（连接锁 `:871`）+ sweeper 线程（B1 照抄） | 锁照抄；线程 = B1 裁决 |
| 命名空间匹配 | 每连接注册 SQL 用户函数 `_langgraph_namespace_match`（`NS_MATCH_FUNCTION` `:96-103` · 注释明示不覆盖 `REGEXP`） | ⚠️ **函数名 MUST 改** `_freegraph_namespace_match`（宪法 IX 商标纪律）⇒ 连接内省可观察差异 ⇒ DIFF 登记（P-29） |
| 方法面 | `setup()`（迁移 · `:1060`）/ `batch`（`:1236`）/ `sweep_ttl` / `start_ttl_sweeper` / `stop_ttl_sweeper` / `from_conn_string` / `_cursor`（事务上下文） | 六方法经 `batch` 主链对位 C20（同 `InMemoryStore` 机制） |

### 增量 · User Story 6 - 智能体持久化开箱即用（Priority: P1 · 增量新增）

用户以 `SqliteStore.from_conn_string("agent.db")`（或自带 `sqlite3.Connection`）获得
**跨进程重启持久**的 store（智能体长期记忆的数据库形态 · 无需任何中间件）：`compile(store=...)`
接线与 US1 完全同构；TTL 真实生效（过期项 swept 前仍可读 · swept 后消失 —— 上游语义照抄）；
语义检索 = 纯 Python 向量面（鸭子 embedding · 与 `InMemoryStore` 同形态）。

**Independent Test**: 纯 store 单测（两个 store 实例先后打开同一 db 文件 ⇒ 数据跨实例
持久）+ 差分子组（D-13 起）。

**Acceptance Scenarios**:

1. **Given** `SqliteStore.from_conn_string(tmp.db)` 写入条目，**When** 关闭后重开同一
   文件，**Then** 条目仍可读（跨进程持久 · 与 `InMemoryStore` 的进程内语义正交）。
2. **Given** `put(ns, k, v, ttl=0.01)` + 等待过期 + `sweep_ttl()`，**Then** 条目消失；
   **未 sweep 前** `get` 仍可读（上游语义 · 照抄）。
3. **Given** 无 sweeper（未调 `start_ttl_sweeper`），**When** `put(ttl=...)`，**Then**
   不抛错且条目按 TTL 标记过期（`supports_ttl=True` · 与 `InMemoryStore` 的
   `NotImplementedError` 怪癖**并存不悖** —— 各对其上游）。
4. **Given** `index={"embed": duck_fn, "fields": [...]}`，**When** `put` + `search(query=...)`，
   **Then** Python 侧余弦排序返回 `SearchItem`（score 承载 · A2 形态）。

### 增量 · Functional Requirements

- **FR-013（`SqliteStore` 六方法 + 构造面）**: 系统 MUST 提供 `SqliteStore`
  （`src/freegraph/persistence/sqlite.py` · 上游 `sqlite/base.py` 同步面**无依赖适配照抄**）：
  构造签名逐字对位（`conn` + kw-only `deserializer` / `index` / `ttl` · `:855-863`）+
  `from_conn_string` contextmanager（`check_same_thread=False` + autocommit + finally
  close · `:1012-1039` 逐字）+ `setup()` 迁移（`store_migrations` 账本幂等 · `:1060+`）+
  六方法（经 `batch` 主链对位 C20 · SQL 侧语义照抄：prefix 匹配 / GLOB 转义 /
  `_cursor` 事务）· `SqliteIndexConfig`（上游空子类对位）+ `distance_type` 配置
  （`cosine` 缺省 / `l2` / `inner_product` · `:506-518` 语义对位）。
  导出面 = `from freegraph.persistence import SqliteStore`（`persistence/__init__.py`
  `__all__` 追加 · 与 `InMemoryStore` 同批）。
- **FR-014（TTL 真实能力面 · B1 裁决）**: `SqliteStore.supports_ttl` MUST 为 `True`
  （上游 `:278,:853`）；`put(ttl=...)` MUST NOT 抛 `NotImplementedError`（与
  `InMemoryStore` 怪癖并存 —— 各对其上游）；过期语义 MUST 照抄上游 =
  **swept 前仍可读**（读取不过滤）+ `sweep_ttl()` DELETE 过滤 + daemon sweeper 线程
  （`start_ttl_sweeper(sweep_interval_minutes=None)` / `stop_ttl_sweeper(timeout=None)` ·
  线程名 `ttl-sweeper` · `:1145-1234` 逐字）；`TTLConfig`（`default_ttl` /
  `refresh_on_read` · 上游 `base:563+`）语义对位。**FR-010「零后台线程」措辞同批修订**
  （= `InMemoryStore` 零线程不变 · `SqliteStore` TTL sweeper 为**上游照抄的具名例外** ·
  线程 ≠ 依赖 · 不触宪法 I / II / IX）。
- **FR-015（纯 Python 向量面 · A2 裁决 · X-05/X-06）**: MUST 去除 `sqlite_vec`
  （零依赖红线）—— 表结构照抄（`store_vectors` 上游即普通表 + BLOB）· 向量序列化 =
  `struct.pack` float32（对位 `sqlite_vec.serialize_float32` 的字节形态）· 距离计算 =
  **Python 侧**（cosine 缺省 / l2 / inner_product 按 `distance_type` · 与
  `InMemoryStore` 纯 Python 余弦路径 + 鸭子 embedding 同形态 · 复用本 feature
  `contracts/store.py` 的鸭子边界）· 排序 / max-pooling / 补位语义对位
  `InMemoryStore._batch_search`（上游 SQL 侧 `vec_distance_*` 的 Python 等价）。
- **FR-016（orjson → stdlib json 机械替换 · X-05）**: `orjson` MUST 替换为 stdlib
  `json`（dumps/loads 语义对位；`orjson.Fragment` 分支随替换消失 —— 该类型仅存在于
  orjson 生态）；`deserializer` 参数保留（类型注解去 `orjson.Fragment`）；**失败信号
  文案 DIFF**：上游 orjson 对非序列化值的报错文案 ≠ stdlib `json` ⇒ 差分按
  「异常类型同款（`TypeError` 家族核对）+ 文案 DIFF 登记」判词承载（**D-17** ·
  analyze 订正（L1）：原写「D-1x」为占位）。
- **FR-017（源码引入登记 · 原则 X 义务 · 首个先例）**: 本增量为 freegraph **首个
  「引入上游源码适配」** ⇒ `THIRD_PARTY_NOTICES` MUST 登记 langgraph（MIT ·
  LangChain, Inc.）条目（含「适配自 `langgraph/store/sqlite/base.py`」说明）；
  API 兼容矩阵（COMPAT）Store 行同批更新；商标纪律：SQL 函数名
  `_langgraph_namespace_match` MUST 改 `_freegraph_namespace_match`（宪法 IX ·
  DIFF 登记 P-29）· 上游文案不整段照抄（行为照抄 + 必要结构）。
- **FR-018（差分扩展）**: MUST 交付 D-13…D-19（SqliteStore 子组 · 见增量差分表）；
  上游缺席即 skip 纪律不变。

### 增量 · Upstream Parity（P-24…P-30 · 母版 `langgraph/store/sqlite/base.py` 1.2.11）

| # | 语义点 | 上游实现 | freegraph 口径 | 关系 |
|---|---|---|---|---|
| P-24 | 构造 + from_conn_string | `:855-863` / `:1012-1039`（check_same_thread=False + autocommit） | 逐字照抄 | SAME |
| P-25 | schema + 迁移账本 | `:43-90`（store/store_vectors 表 + MIGRATIONS/VECTOR_MIGRATIONS + `store_migrations` 幂等） | 照抄（store_vectors = 普通表 —— 上游本就普通表） | SAME |
| P-26 | TTL 真实面 | `supports_ttl=True`（`:278,853`）+ swept 前可读 + `sweep_ttl` DELETE 过滤（`:1129-1143`） | 照抄 | SAME |
| P-27 | sweeper 线程 | daemon `ttl-sweeper`（`:1194`）+ start/stop（`:1145-1234`） | 照抄（B1 裁决 · FR-010 措辞修订登记） | SAME |
| P-28 | JSON 编解码 | `orjson`（`:14,192-205` · Fragment） | stdlib `json`（X-05）· 失败文案 DIFF 登记 | DIFF（载体） |
| P-29 | 向量检索 | `sqlite_vec` SQL 侧 `vec_distance_*`（`:509-518`）+ `serialize_float32`（`:1358`）+ 每连接注册 `_langgraph_namespace_match`（`:96-103`） | Python 侧余弦（A2 · X-06）+ `struct.pack` + 函数名改 `_freegraph_namespace_match`（商标纪律） | DIFF（实现载体 + 函数名 · 排序语义对位） |
| P-30 | async 面 | `AsyncSqliteStore`（`aio.py`） | **不交付**（归 B30F1 · 同 P-18 纪律） | DIFF（既有裁定） |

### 增量 · 偏离登记（X-05 / X-06 · 承接 spec X-01…X-04）

| # | 类别 | 判据 | 理由 | 承接 |
|---|---|---|---|---|
| X-05 | 自研区 ①（零依赖红线） | 上游硬 import `orjson`（`:14`）+ `sqlite_vec`（`:15`） | 宪法 I / II ⇒ stdlib `json` + `struct.pack` + Python 向量面（B29F1 X-01 / 本 feature X-01 同款模式）；THIRD_PARTY_NOTICES 登记（FR-017） | B31F1 增量本体 · 无需追认（红线优先 = 自研区明文授权 · 发起者裁决 B 在案） |
| X-06 | DIFF（实现载体 · 排序语义对位） | 上游 SQL 侧 `vec_distance_*`（P-29） | A2 裁决（发起者 2026-12-13）= Python 侧等价实现 · 与 `InMemoryStore` 纯 Python 路径同形态；性能/规模差异如实登记 | D-18 差分钉死排序等价 + 容差；发起者复议入口在案 |

三态一致性自检（v1.12.0）：X-05 ↔ P-28/P-29（DIFF）· X-06 ↔ P-29（DIFF）·
P-27 线程 = FR-010 措辞修订（非上游语义分叉）· P-30 由既有裁定承接。

### 增量 · 差分场景（D-13…D-19 · 落 `tests/differential/test_b31f1_store_parity.py` 追加）

| # | 场景 | 断言 | 判词 |
|---|---|---|---|
| D-13 | SqliteStore 六方法基本链（同 D-01 脚本换 store） | Item 五字段 / 结果逐项一致 | SAME |
| D-14 | TTL：`put(ttl=0.01)` + 过期等待 + `sweep_ttl()` | swept 前 get 可读 · swept 后 None（时序容差） | SAME |
| D-15 | sweeper 生命周期：start → 自动过期删除 → stop | 删除计数 + 停止后不再扫 | SAME |
| D-16 | 跨进程/跨实例持久：写 → 关 → 重开同文件读 | 条目一致（`from_conn_string` 两侧） | SAME |
| D-17 | 非序列化值 put | 异常类型家族核对（`TypeError` 对位）· 文案 DIFF 注记 | DIFF（文案 · X-05） |
| D-18 | 向量检索（同 D-12 的确定性 fake · 双侧同配置） | 排序等价 + score 容差（SQL 侧 vs Python 侧浮点差） | SAME（载体 DIFF · X-06） |
| D-19 | 迁移幂等：同一 db 两次 `setup()` | 表/账本状态一致 · 无重复迁移 | SAME |

### 增量 · Success Criteria

- **SC-010**: SqliteStore 差分 D-13…D-19 全过（SAME 主调 · D-17 文案 DIFF / D-18 载体
  DIFF 显式判词登记 · 0 未登记例外）。
- **SC-011**: TTL 真实面行为与上游一致（swept 前可读 / swept 后消失 / sweeper 启停 /
  `supports_ttl=True`）· 且 `InMemoryStore` 的 TTL 怪癖守卫**不回退**（两套语义并存断言）。
- **SC-012**: 纯 Python 向量面排序与 `InMemoryStore` 路径一致（同 fake 同数据 ⇒ 同排序）
  + `distance_type` 三值语义对位。
- **SC-013**: `THIRD_PARTY_NOTICES` 含 langgraph 条目 + 零依赖门禁全绿维持
  （`dependencies == []` · G21/G23/G25/G26/G27 · 新文件无 `orjson`/`sqlite_vec`/
  `langchain*`/`langgraph*` import —— AST 守卫）。

### 增量 · 边界更新（拆分而不删）

- 原「`SqliteStore` 不做（Q2 代决）」边界 ⇒ **被裁决 B 推翻**（本节即终局）；
  原「登记余量 + owner = 后续增量」处置随之作废。
- `AsyncSqliteStore` / async 方法 ⇒ 仍归 **B30F1**（P-30 · 不变）。
- 「语义缓存 / 向量持久化后端」原边界中「向量持久化不在 `InMemoryStore` 上游语义内」
  不变；`SqliteStore` 的向量持久化 = 上游 `store_vectors` 表语义照抄（A2 载体）。
- 子图 × store 共享 ⇒ 仍归 B27F1（两 store 同此边界）。

### 增量 · 义务表追加（#11…#14 · 承接原表 #1…#10）

| # | 对象 | 义务 | 承接 |
|---|---|---|---|
| 11 | `THIRD_PARTY_NOTICES` | langgraph（MIT · LangChain, Inc.）条目 + 「适配自 `langgraph/store/sqlite/base.py`」说明（首个源码引入先例） | FR-017 · SC-013 |
| 12 | `COMPAT.md` | Store 机读行（:178）追加 `SqliteStore` 交付事实 + :63 行「可选 SqliteStore」销账 + 功能域行 :260（原「无 Store」句）—— 与义务 #5 同批原子（baseline 断言授权差异一次覆盖） | FR-017 · SC-009/010 |
| 13 | B30F1 承接 | `AsyncSqliteStore`（`aio.py`）+ store async 全套的 SqliteStore 侧母版指向 | P-30 · Downstream |
| 14 | FR-010 措辞修订 | 「零后台线程」⇒「`InMemoryStore` 零线程不变 · `SqliteStore` TTL sweeper = 上游照抄具名例外（B1 裁决 · 线程 ≠ 依赖）」—— 本 spec 内注记 + tasks/plan 同步 | FR-014 · P-27 |

### 增量 · 规模更新

原 ~2000 行（4–6 人日）⇒ **~3200–3800 行（6–9 人日 · 建议值 · tasks 轮核实）**：
实现 +~900–1200（`persistence/sqlite.py` 同步面适配 + Python 向量面 + TTL/sweeper）·
测试 +~700–900（D-13…D-19 + 单测组 + TTL 时序）· 文档与注记 +~150（THIRD_PARTY_NOTICES +
COMPAT + 增量注记）。MUST NOT 削减判据换行数纪律不变。

