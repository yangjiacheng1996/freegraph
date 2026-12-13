# Research: B31F1 · Store 实现 + Runtime.store

**Date**: 2026-12-13 · **Plan 轮 Phase 0 产出**（`/speckit.plan`）

> 纪律：上游断言 = `langgraph` **1.2.11**（`~/.local/lib/python3.12/site-packages/langgraph/`）
> `路径:行号` + **实测**支撑（原则 XI 锚点纪律）；spec 的 P-01…P-19 已在 specify 轮核实，
> 本文件只登记 **plan 轮新增探针（Q-1…Q-20）** 与 **设计决策（R-1…R-12）**。
> 行为断言最终以**双跑差分**为准（本文件的单侧读码/实测只作设计输入）。

## 0. 设计决策（R-1…R-12）

### R-1 · 实现落点与导入面

- **决策**：新公开模块 `src/freegraph/persistence/store.py`（与 `memory.py` 同处 ·
  `MemorySaver` 同构先例 B14F1）· `persistence/__init__.py` 的 `__all__` **追加**
  `InMemoryStore`（用户导入面 = `from freegraph.persistence import InMemoryStore` ·
  spec Q1 裁决补记）· **不进 facade**（Q1 = A）。
- **理由**：Q1 裁决（发起者 2026-12-13）· `persistence/` = L2 持久化层注册落点 ·
  `memory.py` 已承载 checkpointer 语义 ⇒ store 另起一模块（不混职责 · 边界 §8「Store 与
  checkpoint 正交」）。
- **备选**：并入 `memory.py`（拒：职责混合 · 文件膨胀）；`runtime/` 下落点（拒：层归属错误
  —— store 是持久化面非执行面 · 提示词架构层明示 L2 持久化层）。

### R-2 · L1 契约载体与计数链

- **决策**：新公开模块 `src/freegraph/contracts/store.py` —— **10 符号**：
  `Item` / `SearchItem` / `GetOp` / `SearchOp` / `PutOp` / `ListNamespacesOp` /
  `MatchCondition` / `Op` / `Result` / `IndexConfig`（上游 `store/base/__init__.py` 对位 ·
  Q-1/Q-2/Q-3）；`contracts/errors.py` **追加** `InvalidNamespaceError(ValueError)`
  —— **继承族逐字上游**（`ValueError` · **不进** `FreegraphError` 家族 · 上游
  `store/base/__init__.py:540` `class InvalidNamespaceError(ValueError)` 实测）。
  ⇒ contracts `__all__` **38 → 49**（bucket 注释「B31F1 增量」· `contracts/__init__.py`
  先例 :27-34）+ **门禁全链条同批**（B29F1 R-8 的 14 处先例：manifest
  `specs/b2f1-contracts-protocols/contracts/public-api.md` + `test_architecture.py` parser
  bucket + pinned-38 实测 **10 处**（Q-18）+ `__init__` docstring 计数 +
  `test_command_purity.py:293` payload 计数）。
- **NotProvided 哨兵**：上游 `put(ttl=...)` 的 `NOT_PROVIDED` 缺省哨兵
  （`store/base/__init__.py:45-48` `class NotProvided` + 单例）⇒ freegraph 以
  **模块私有** `_NotProvided` / `_NOT_PROVIDED` 承载于 `contracts/store.py`（不进
  `__all__` · `_cache_key.py` 私有先例）—— SC-006 判据是**参数名**逐字，哨兵类型是
  实现细节（上游 `NotProvided` 亦非用户面语义）。
- **不引入**：`NamespacePath` 别名（C20 冻结 `tuple[str, ...]` · P-04 既有裁定不回改）·
  `TTLConfig`（TTL 面不交付 · `put` 守卫先抛 · 引入即死代码）。
- **理由**：FR-003（`batch` ops 细化为具体类型）⇒ `Op` / `Result` 必须可被用户标注
  （公开面）；`Item` / ops 族是 C20 签名引用载体；计数链一次走完（B29F1 先例 · 分两批
  ⇒ 永久红窗口）。
- **备选**：放 `types.py`（拒：已 ~1900 行 · `message.py` / `graph.py` / `trace.py`
  领域模块先例 ⇒ 新领域模块 `store.py`）；ops 类型放 L2（拒：C20 协议在 L1 ·
  签名引用类型必须同层可见）。

### R-3 · `InMemoryStore` 语义母版（照抄面清单）

- **决策**：逐字照抄以下上游单元（**行为面** · 不抄依赖）：
  - `store/memory/__init__.py`：`InMemoryStore`（`:136-476` 全体方法：`batch :206` /
    `_filter_items :238` / `_batch_search :302` / `_prepare_ops :375` /
    `_apply_put_ops :404` / `_extract_texts :418` / `_insertinmem_store :446` /
    `_handle_list_namespaces :460`）+ 模块级 `_cosine_similarity :493` /
    `_does_match :525` / `_compare_values :551` / `_apply_operator :577`；
  - `store/base/__init__.py`：`Item :51` / `SearchItem :118` / ops 族（R-2）/
    `_validate_namespace :1263`（仅在 `put` 调用 · Q-4）/ TTL 守卫 `:920-924`；
  - `store/base/embed.py`：`get_text_at_path :233` / `tokenize_path :333`（**纯标准库**
    逻辑 · 可整段照抄 · 仅 `:17` 的 `langchain_core.embeddings` import 是 X-01 边界）。
- **订正 ①（`_dedupe_ops` 不在照抄面）**：`_dedupe_ops`（`store/base/batch.py:283`）
  属 `AsyncBatchedBaseStore`（`:58` · async-only 后端适配层 · **B30F1 边界**）——
  `InMemoryStore.batch` **不经它**（实测读码 + 调用链核实 Q-13）。`InMemoryStore` 的
  重复 op 可观察语义 = `_prepare_ops`：`GetOp` / `SearchOp` / `ListNamespacesOp`
  **逐位产出结果** · `PutOp` 按 `(namespace, key)` dict **折叠（后者覆盖）** ·
  未知 op ⇒ `ValueError(f"Unknown operation type: {type(op)}")`（`:400-402`）。
  ⇒ spec FR-003 / D-06 的「与 `_dedupe_ops` 同款」措辞按「上游实测订正」登记
  （**拆分而不删** · 双跑为准；tasks 轮在 spec 增补注记行）。
- **订正 ②（零后台线程）**：上游 `_embed_search_queries`（`memory:268-285`）用
  `concurrent.futures.ThreadPoolExecutor` 并发 `embed_query` ⇒ freegraph 鸭子版
  **同步直调**（FR-010 零后台线程红线）——可观察结果同款（同步/并发只影响时序），
  线程数更少 ⇒ X-01 边界注记（非新偏离类别）。
- **numpy 边界**：上游 `_check_numpy`（`:480-491`）有 numpy 加速分支 + 
  「NumPy not found」提示。freegraph **MUST NOT** import numpy（零依赖）⇒ 纯 Python
  `_cosine_similarity` 即兼容面（**.venv 实测无 numpy** ⇒ 双跑两侧同为纯 Python
  路径 · Q-15）；「NumPy not found」提示**不照抄**（freegraph 永不走 numpy 路径 ·
  提示即误导）—— 登记为通知面差异（非行为面 · 原则 XI「成功路径可观察状态」不含
  环境建议打印）。
- **TTL 怪癖**：`supports_ttl` 恒 `False`（`InMemoryStore` 无覆写 · Q-9）；
  `put(ttl=非 None 非 NOT_PROVIDED)` ⇒ `NotImplementedError`（文案 `:921-923` 逐字 ·
  类名插值 `InMemoryStore` 两侧同名 ⇒ 文案全同）；`ttl=None` **不抛**（守卫条件
  `ttl not in (NOT_PROVIDED, None)`）。
- **校验矩阵（Q-4）**：`_validate_namespace` 5 规则（空 namespace / 非 str 元素 /
  含 `.` / 空串元素 / 首段 = `"langgraph"` 保留字）· **仅 `put` 调用**
  （`base:919`）⇒ `get` / `search` / `delete` / `list_namespaces` / `batch(PutOp)`
  **不校验**（`batch` 直落 `_prepare_ops` 无守卫）—— D-08 差分按此矩阵钉死
  （**不是**「所有方法都校验」）。

### R-4 · `get_store()` 机制（contextvar 单载体）

- **决策**：新 L2 私有模块 `src/freegraph/runtime/_store_context.py`：
  - `_STORE: ContextVar`（缺省 = 模块级 `_UNSET` 哨兵 —— **区分「未绑定」与「绑定
    None」**）；
  - `bind_store(store)`（contextmanager · token 复原 · `_context.py:47-54`
    `bind_context` 同款形态）；
  - `get_store()`（**公开** · 三态：绑定且有 store ⇒ 该实例；绑定且 store 为
    `None` ⇒ `None`；**未绑定 ⇒ `RuntimeError`**（文案上游 `config.py:29` 逐字
    `"Called get_config outside of a runnable context"` · D-09 双跑钉死）；
  - `_get_store_or_none()`（**内部读** · 未绑定 ⇒ `None` —— 供 `_wrap_node_action`
    用 · 直接调用节点 action 的既有单测零破坏）。
- **绑定落点（L3 运行入口 · 2 处）**：`CompiledGraph.invoke`（`_stategraph.py:964`
  `bind_run_ids` 同层 `with` 块）+ `CompiledGraph._stream_main_loop`（stream /
  stream_events 共同内环）⇒ `bind_store(self.store)`。
  **不**穿 `run_graph(node_cache=)` 式参数链（拒：store 是 `CompiledGraph` 属性 ·
  L3 已知 · 穿 4 个 L2 入口参数面更大；`bind_store` 与 `bind_run_ids` 同层同形态 ·
  先例一致）。跨线程可见性 = 执行器每任务 `copy_context()` 既有机制
  （`_stream_context.py` docstring「设计要点」第 2 条 · 零新增）。
- **`get_stream_writer` 先例链**：L2 私有模块（`__all__` 空 ⇒ `runtime.__all__` 32
  不变 · B28F1 F-6 守卫零破）+ `graph.py` 直接 import（facade 面）。
- **上游机制对位**：上游 `get_store() = get_config()[CONF][CONFIG_KEY_RUNTIME].store`
  （`config.py:123` · Q-16）—— freegraph 无 `CONFIG_KEY_RUNTIME` 载体 ⇒ 独立
  contextvar = **同构对位**（原则 XII：既有同语义载体穷举后确认 —— `RunConfig` 不携带
  store · `bind_context` 只载 context · 无第二候选）。

### R-5 · `Runtime.store` 注入

- **决策**：`_stategraph.py:777` `store=None` ⇒ `store=_get_store_or_none()`
  （调用期读 · `Runtime` frozen dataclass 形状零改动 · FR-106「零第三方 import」
  照常 —— `_store_context` 是包内 L2 模块）+ `contracts/runtime.py:158` docstring
  「恒 `None`（B17 已砍）」回溯注记（拆分而不删）。
- **理由**：与 `stream_writer=get_stream_writer()` / `execution_info=get_execution_info()`
  同一「调用期 contextvar 读」模式（`:775-781` 实测）⇒ 三访问器同构（原则 XII）。

### R-6 · `compile(store=)` 生效 + B7F2 裁定 14 翻转

- **决策**：删除 `_stategraph.py:2075-2080` warning 块（**拆分而不删**：原位留
  「B31F1 翻转注记」注释指向 X-02）；`CompiledGraph` 持 store 面（`:861` ctor /
  `:874` 赋值）**已存在零改动**；其余五注入项「只记录不警告」口径零触碰。
- **冻结断言同批**（4 处 · spec 义务表 #1 · Q-18 复核）：
  `tests/facade/test_compiled_graph.py` 三测试（`test_store_non_none_emits_exactly_one_warning`
  :205 / `test_store_none_emits_zero_warnings` :212 /
  `test_non_store_injections_emit_zero_warnings` :217 —— 后两者口径不变）+
  `tests/differential/parity_probe.py` `store_warning_count`（`:4588,4707,4716,4758`
  · D-78 双侧翻转后均 0 ⇒ 判词 DIFF→SAME 注记）+ `specs/b7f2-compile/`（spec 裁定 14 /
  FR-016 / SC-015 注记 + tasks T011/T019 注记 + research.md:161 文档面）。
  ⚠️ `store_identity_kept`（parity_probe :4592 · sentinel 同一性）**不受影响**
  （翻转后仍同一）—— 保持不动。
- **替换强度**（宪法 v1.14.0）：「恰好 1 条 warning」⇒「**0 条 + store 生效**」
  （端到端读写断言）= **更强**判据。

### R-7 · C20 协议 `batch` 细化（最小面）

- **决策**：`protocols.py:296` `batch(self, ops: Any, *args, **kwargs) -> Any` ⇒
  **仅注解** `ops: Iterable[Op]` · `-> list[Result]`；`*args, **kwargs` 承接
  **保留**（FR-203 冻结的字面签名面 = 方法名 + `ops` 逐字 ⇒ 零改动最稳）·
  `runtime_checkable` 只查属性存在 ⇒ 运行期语义零变化。其余五方法协议注解
  **零改动**（C20 冻结面 · 只细化 ops 表示 = FR-003 授权面）。
  docstring「v1 无实现…（v2）」回溯注记（FR-008 · 拆分而不删）。
- **双向兼容判据**（FR-001）：`isinstance(InMemoryStore(), Store)` 通过 +
  上游形状 store 亦满足协议（`runtime_checkable` 结构判定）。

### R-8 · facade 10 → 11

- **决策**：`graph.py` `__all__` += `get_store`（10 → 11 · 从
  `runtime._store_context` import）+ docstring 更新；`== 10` 断言 **3 处**同批
  （`test_invoke_full_state.py:254` / `test_messages_state.py:113` /
  `test_runtime_fields.py:236`）+ `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt`
  再生（B29F1 先例）；追认包 ②（X-03）。`runtime.__all__` 32 不变。

### R-9 · 语义搜索鸭子边界（Q3 = A）

- **决策**：`InMemoryStore(*, index: IndexConfig | None = None)` —— `IndexConfig`
  = `TypedDict(total=False)`：`dims: int` / `embed: <鸭子 callable>` /
  `fields: list[str]`（上游 `store/base/__init__.py:578` 对位 · `embed` 类型 =
  **鸭子**而非上游 `Embeddings | func | str`）。鸭子 callable 形态 =
  `fn(texts: list[str]) -> list[list[float]]`（上游 `EmbeddingsFunc` 同型 ·
  **上游实测**：plain callable 直传 `index={'embed': fake}` 可跑通
  —— `.venv` 2026-12-13 实测 · langchain-core 1.9.1 经 `EmbeddingsLambda` 包装 ·
  Q-11）；query 向量 = `fn([text])[0]`（上游 `EmbeddingsLambda.embed_query`
  `:182-195` 同构「documents([text])[0]」）。`__tokenized_fields` 预处理 /
  `tokenize_path` / `get_text_at_path` / `_extract_texts` / `_insertinmem_store` /
  余弦检索 = 上游照抄（R-3 母版）。
- **`query` 无 index 行为（STRICTER · X-04 增补登记）**：上游无 `index_config` 时
  `query` 被**静默忽略**（`_embed_search_queries` 返空 ⇒ `_batch_search` 走无分数
  分支 —— 读码 :268-285/:312 推导 + tasks 轮上游探针实测钉死）。freegraph 按
  spec Edge Cases 已定口径 ⇒ **显式失败**（`ValueError` 文案 tasks 轮定稿 ·
  登记类别 = 自研区 ②「上游静默忽略类缺陷 ⇒ 更确定口径」· **STRICTER**）。
  ⇒ tasks 轮 MUST 在 spec 偏离登记表增补 **X-04** 行（拆分而不删 · 三态一致
  v1.12.0：对照表补 P-20 行 SAME→STRICTER 注记）。

### R-10 · 差分注入形态

- **决策**：`tests/differential/test_b31f1_store_parity.py`（B29F1 单文件骨架）：
  fg/up 成对场景函数 + 判词 docstring；上游缺席 ⇒ skip（B5F2 纪律）。
  - **D-12 双侧同一 fake**：`def fake(texts): return [[float(len(t)), 1.0] for t in texts]`
    类的确定性实现（上游已实测接受 callable · Q-11）⇒ 真双跑；
  - **分数比较** = 排序等价 + 容差（`pytest.approx` 或 rank 断言）—— 纯 Python 双侧
    当前一致（.venv 无 numpy · Q-15），容差防未来 numpy 分支浮点差；
  - **时间字段**（`created_at` / `updated_at`）不逐值比较（时钟差）⇒ 比较
    类型 / 单调性 / ISO 序列化形状（`Item.dict()` 键集）。
- **环境**：差分环境 `.venv` 已有 langgraph 1.2.11 + langchain-core 1.9.1
  （**仅测试侧** · 不进 freegraph 依赖树 —— G3 门禁只查 `dependencies` · 既有差分
  同纪律）。

### R-11 · 边缘场景归属表（spec Edge Cases → 承载）

| spec 边缘场景 | 承载 |
|---|---|
| 图外 `CompiledGraph.store` 可读 vs `get_store()` RuntimeError | 单测（US1-4 / US2-2）+ D-09 |
| put 同 key 覆盖（`updated_at` 刷新 / `created_at` 保持） | 单测 + D-02 |
| get 未命中 ⇒ `None` / delete 未命中静默 | 单测 + D-03 |
| 非法 namespace（仅 put 校验矩阵） | 单测 + D-08（矩阵版） |
| TTL 怪癖（`supports_ttl=False` · 文案逐字 · `ttl=None` 不抛） | 单测 + D-07 |
| `query` 无 index ⇒ 显式失败（STRICTER · X-04） | 单测 + 差分判词登记（STRICTER 行） |
| 同实例跨线程共享 / 异实例隔离 | 单测 + D-11 |
| put value 不校验（上游同款） | 单测（防「顺手加校验」回归） |
| 子图 × store 共享 | 边界外（B27F1 · 不承诺 · 登记） |

### R-12 · 销账清单（义务表 10 项 → 落点）

| # | 义务（spec） | 落点 WP |
|---|---|---|
| 1 | B7F2 裁定 14 翻转 + 4 处断言 | WP-4 / WP-6 |
| 2 | B2F1 public-api.md（:36/:152/:165/:301/:333/:360/:416 · Q-18 补全 2 处）+ 双措辞重读注记 | WP-4 / WP-6 |
| 3 | `runtime.py:158` 措辞回溯 | WP-1 |
| 4 | `protocols.py` C20 docstring + batch 注解 | WP-1 |
| 5 | COMPAT 6 处 + `test_store_machine_row_matches_baseline` 同批 | WP-4 / WP-6 |
| 6 | facade 10→11 + 快照再生 + 追认包 ② | WP-3 / WP-7 |
| 7 | 立项书 §5.2 补行 | WP-6 |
| 8 | 行业报告 :201 重读注记 | WP-6 |
| 9 | `harness/verification/B31F1/`（五段式 + 追认文字 ×2 + 文档守卫） | WP-7 |
| 10 | 差分 D-01…D-12 | WP-5 |

## 探针台账（Q-1…Q-20 · 2026-12-13 · langgraph 1.2.11）

| # | 探针 | 结论（`路径:行号`） |
|---|---|---|
| Q-1 | `Item` / `SearchItem` 形状 | `Item.__slots__` 五元（`base:65`）+ `dict()`（`:100-113` · ISO 时间）+ `__repr__`（`:115-116`）；`SearchItem(Item)` + `score` 槽（`:118-160`）⇒ 三者全照抄（SC-006） |
| Q-2 | ops NamedTuple 字段与缺省 | `GetOp(namespace, key, refresh_ttl=True)`（`:157-199`）；`SearchOp(namespace_prefix, filter=None, limit=10, offset=0, query=None, refresh_ttl=True)`（`:203-306`）；`ListNamespacesOp(match_conditions=None, max_depth=None, limit=100, offset=0)`（`:368-428`）；`PutOp(namespace, key, value, index=None, ttl=None)`（`:431-535` · 注意 `value` / `index` 无 `=` 缺省差异以实装为准 · tasks 轮逐字段复核）；`MatchCondition(match_type, path)`（`:333-364` · `NamespaceMatchType = Literal["prefix","suffix"]` `:324`） |
| Q-3 | `Op` / `Result` / 异常族 | `Op = GetOp \| SearchOp \| PutOp \| ListNamespacesOp`（`:537`）；`Result = Item \| list[Item] \| list[SearchItem] \| list[tuple[str, ...]] \| None`（`:538`）；`InvalidNamespaceError(ValueError)`（`:540-541`） |
| Q-4 | namespace 校验矩阵 | `_validate_namespace`（`:1263-1284`）5 规则 + 文案逐字；调用点 = **仅** `put :919` / `aput :1180` ⇒ `batch` 直落不校验（R-3 矩阵） |
| Q-5 | batch 主链 | `InMemoryStore.batch`（`memory:206-218`）= `_prepare_ops` → search → embed puts → apply puts；`_prepare_ops`（`:375-402`）逐位 results + PutOp dict 折叠 + 未知 op `ValueError(f"Unknown operation type: {type(op)}")`（`:400-402`） |
| Q-6 | search 顺序与 filter | `_filter_items`（`:238-265`）遍历 `self._data`（**namespace 插入序**）× `_data[ns].items()`（**key 插入序**）；filter = `_compare_values`（`:551-575` · dict 递归 / `$` 前缀走 `_apply_operator :577-591`（`$eq/$ne/$gt/$gte/$lt/$lte` · 未知 ⇒ `ValueError(f"Unsupported operator: {operator}")`）/ list 逐元素 / 标量 `==`） |
| Q-7 | query 检索 | `_batch_search`（`:302-372`）：query 且有向量 ⇒ 余弦降序 + **max-pooling**（同 (ns,key) 取最高分）+ `offset:offset+limit` 池上切片 + scoreless 补位；无 query ⇒ `candidates[offset:offset+limit]`（`score=None`） |
| Q-8 | list_namespaces | `_handle_list_namespaces`（`:460-477`）：match_conditions 全 AND（`_does_match :525-548` · 支持 `*` 通配）→ `max_depth` ⇒ `{ns[:depth]}` **set 去重 + sorted** ⇒ `sorted(namespaces)`（**元组字典序**）⇒ `[offset:offset+limit]`；`list_namespaces` 门面把 prefix/suffix 组装成 `MatchCondition` 元组（`base:986-999`） |
| Q-9 | TTL 守卫 | `supports_ttl: bool = False`（`base:727` · `InMemoryStore` 无覆写 grep 零命中）；守卫 `base:920-924`：`ttl not in (NOT_PROVIDED, None)` ⇒ `NotImplementedError(f"TTL is not supported by {self.__class__.__name__}. Use a store implementation that supports TTL or set ttl=None.")`；`NOT_PROVIDED` 哨兵 `base:45-48` |
| Q-10 | delete 语义 | `base:937-944`：`self.batch([PutOp(namespace, str(key), None, ttl=None)])`；`_apply_put_ops`（`memory:404-416`）`value is None` ⇒ `_data` / `_vectors` 双 pop · 未命中静默；**非 None ⇒ 整条 Item 替换**（新 `created_at` —— ⚠️ 与「覆盖保 created_at」的关系：`_apply_put_ops` 每次 put 都新建 `Item(created_at=now)` ⇒ **spec Edge Case「created_at 保持」与上游实装疑似不符** ⇒ D-02 双跑实测钉死 · 以双跑为准 · tasks 轮复核后如不符则 spec 注记订正） |
| Q-11 | 鸭子 embedding 上游可用性 | **`.venv` 实测**（2026-12-13）：`InMemoryStore(index={'embed': fake, 'fields': ['$']})` + plain callable ⇒ put/search(query) 全链跑通（langchain-core 1.9.1 `EmbeddingsLambda` 包装 · `embed.py:109-231`）⇒ D-12 真双跑成立 |
| Q-12 | 路径提取纯标准库 | `get_text_at_path`（`embed.py:233-331` · 支持 `a.b` / `arr[0]` / `arr[-1]` / `arr[*]`）+ `tokenize_path`（`:333-`）—— 纯 stdlib · 可整段照抄（`:17` import 除外 = X-01） |
| Q-13 | `_dedupe_ops` 归属 | `batch.py:283-320` · 仅 `AsyncBatchedBaseStore`（`:58`）消费 ⇒ **不在 `InMemoryStore` 路径**（R-3 订正 ① · spec FR-003/D-06 措辞注记） |
| Q-14 | 查询 embedding 线程 | `memory:268-285` `ThreadPoolExecutor` 并发 `embed_query` ⇒ freegraph 同步直调（R-3 订正 ② · FR-010） |
| Q-15 | numpy 分支 | `_check_numpy`（`memory:480-491` · lru_cache）+ 「NumPy not found」提示；**.venv 实测无 numpy** ⇒ 双侧纯 Python 路径（R-3 · R-10 容差口径） |
| Q-16 | `get_store` 上游机制 | `config.py:123` `return get_config()[CONF][CONFIG_KEY_RUNTIME].store`；上下文外 ⇒ `get_config` 抛 `RuntimeError("Called get_config outside of a runnable context")`（`config.py:29`）；图内无 store ⇒ 字段 `None` ⇒ 返回 `None`（`runtime.py:115` `store: BaseStore \| None`） |
| Q-17 | freegraph 接线勘察 | `Runtime` 构造点 = `_stategraph.py:775-781`（`store=None` @ :777）；`CompiledGraph` 持 store 面已存在（`:861` ctor / `:874` 赋值）；warning 块 = `:2075-2080`；`bind_run_ids` with 块 = `:964`（invoke）· stream 内环 = `_stream_main_loop`；`get_stream_writer` 先例 = L2 私有模块（`runtime/_stream_context.py` · `__all__` 空）+ `graph.py` 直接 import |
| Q-18 | 冻结断言全量定位 | contracts pinned-38 = **10 处**（`test_command_purity:293` / `test_parse_contract:448` / `test_conditional_edge_surface:79` / `test_channel_contract:362` / `test_conditional_edge_contract:428` / `test_architecture:550,1705` / `test_b14f1_contracts:145` / `test_b29f1_contracts:282` / `test_b16f1_increment_contracts:74`）；facade `== 10` = 3 处（Q-17 行）；B7F2 测试 = `test_compiled_graph.py:205/212/217`；parity_probe = `:4588/4707/4716/4758` + `store_identity_kept :4592`（不动）；`test_store_machine_row_matches_baseline` = `test_b24f1_compat.py:148+`（机读行 baseline · 授权差异清单 +B31F1）；public-api.md 补充 2 处（`:36` 导出注释 / `:416` 冻结表 · spec 义务表 #2 原列 4 处 ⇒ 实测 6 处） |
| Q-19 | Green Baseline | **3577 passed, 9 skipped**（190.09s · `.venv/bin/python -m pytest tests/ -q` · 2026-12-13 plan 轮实测 · 9 skip 均 Windows 档） |
| Q-20 | 差分环境依赖 | `.venv`：langgraph 1.2.11 + langchain-core 1.9.1（仅测试侧 · freegraph `dependencies == []` 不变 · G3 门禁零影响） |

## 遗留到 tasks 轮的复核项（不静默）

1. **Q-10 疑点**：上游 `_apply_put_ops` 对覆盖 put 也新建 `Item(created_at=now)`
   ⇒ spec Edge Case「覆盖保 `created_at`」可能**不成立** —— D-02 双跑实测钉死；
   如实测为「覆盖也刷新 created_at」⇒ spec 注记订正（拆分而不删 · 以双跑为准）。
2. **Q-2 字段缺省**：`PutOp.value` 的缺省形态（实装显示 `value: dict | None` 无
   `=` · tasks 轮以 `inspect.signature` 逐字段对表）。
3. **X-04 增补**：spec 偏离登记表 + 对照表 P-20 行（R-9 · STRICTER 登记）。
4. **`_stream_main_loop` 绑定行号**：tasks 轮定位精确行（stream / stream_events /
   `stream(version="v3")` 三入口共内环的核实）。

---

## 增量节（2026-12-13 · 发起者裁决 B：SqliteStore 纳入 · 探针 Q-21…Q-30）

> 裁决与两项适配决策（A2 纯 Python 向量面 · B1 sweeper 照抄含线程）见 spec 增量节。
> 母版 = `langgraph/store/sqlite/base.py`（1514 行）+ `aio.py`（async ⇒ B30F1 不勘察实现细节）。

| # | 探针 | 结论（`sqlite/base.py` 行号） |
|---|---|---|
| Q-21 | 类与构造 | `SqliteStore(BaseSqliteStore, BaseStore)`（`:787`）· `__init__(conn, *, deserializer=None, index: SqliteIndexConfig\|None=None, ttl: TTLConfig\|None=None)`（`:855-863`）· `from_conn_string` contextmanager（`:1012-1039` · `check_same_thread=False` + `isolation_level=None` autocommit + finally `conn.close()`）· `SqliteIndexConfig(IndexConfig)` = **空子类**（`:90-93`）· `distance_type` 经 `index_config.get("distance_type", "cosine")` 读取（`:506` · `cosine`/`l2`/`inner_product` · `:508-518`） |
| Q-22 | schema 与迁移 | `MIGRATIONS`（`:40-71`）：`store` 表（prefix/key/value/created_at/updated_at + PK(prefix,key)）+ prefix 索引 + `expires_at`/`ttl_minutes` ALTER + 部分索引；`VECTOR_MIGRATIONS`（`:73-88`）：`store_vectors`（prefix/key/field_name/embedding **BLOB** + PK 三元 + FK CASCADE）—— **上游就是普通表**，sqlite-vec 仅查询期供函数；迁移账本 `store_migrations`（`:1073`）/ `vector_migrations`（`:1102`）幂等 |
| Q-23 | TTL 真实面 | `supports_ttl = True`（`BaseSqliteStore:278` + `SqliteStore:853`）· `sweep_ttl()` DELETE `WHERE expires_at < CURRENT_TIMESTAMP`（`:1129-1143`）· **读取不过滤过期**（swept 前仍可读 —— 全文件无读取侧 expires 过滤）· put 侧 `SET expires_at = DATETIME(CURRENT_TIMESTAMP, '+' \|\| ttl_minutes \|\| ' minutes')`（`:324,:924,:1417`）+ op 级 `expires_at = now + timedelta(minutes=op.ttl)`（`:384`） |
| Q-24 | sweeper 线程 | `threading.Thread(target=_sweep_loop, daemon=True, name="ttl-sweeper")`（`:1194`）· `start_ttl_sweeper(sweep_interval_minutes=None) -> Future`（`:1145`）· `stop_ttl_sweeper(timeout=None) -> bool`（`:1203`）· 循环内 `sweep_ttl()` + logger.info/exception（`:1180-1192`）· `threading.Lock` 连接锁（`:871`） |
| Q-25 | orjson 用途 | `import orjson`（`:14` 顶层硬依赖）· `_json_loads(content: bytes\|str\|orjson.Fragment)`（`:192-205` · Fragment 分支）· loader 类型注解含 Fragment（`:212,:234,:860`）⇒ **机械替换 stdlib json**：loads 语义对位 · Fragment 类型随替换消失（仅 orjson 生态产物）· 非序列化值报错文案 DIFF（X-05 · D-17） |
| Q-26 | sqlite_vec 用途 | `import sqlite_vec`（`:15`）· `sqlite_vec.load(self.conn)`（`:1098` · setup 期）· `serialize_float32`（`:1358,:1391` 写入）· `vec_distance_cosine/L2/L1` SQL 表达式（`:509-518` 查询）⇒ A2 适配 = 表照抄（普通表 BLOB）+ `struct.pack` float32 + Python 侧距离（X-06） |
| Q-27 | 命名空间匹配函数 | `NS_MATCH_FUNCTION = "_langgraph_namespace_match"`（`:96-103` · 每连接 `conn.create_function(..., deterministic=True)` 注册 `:870` · 注释明示不覆盖用户 REGEXP）⇒ **商标改名** `_freegraph_namespace_match`（宪法 IX · P-29 DIFF） |
| Q-28 | batch 主链 | `batch(ops)`（`:1236`）SQL 侧实现（prepared queries · `PreparedGetQuery` `:265` · GLOB 转义 `_escape_glob_literal` `:110+`）—— 六方法语义对位 C20 的 SQL 载体 |
| Q-29 | async 面 | `AsyncSqliteStore`（`aio.py` 23449 字节）⇒ 归 B30F1（P-30 · 不纳入本增量） |
| Q-30 | 规模核对 | base.py 1514 行（含 docstring/注释）· 同步面适配后预估 ~900–1200 行（去 orjson/vec 分支 + docstring 重写）；`grep -c def` 方法面 = 构造/setup/sweep/start/stop/batch/from_conn_string/_cursor 等 |

**遗留到 tasks 轮的复核项（增量）**：
5. **GLOB vs 前缀匹配细节**：`_escape_glob_literal` + `_namespace_match`（regex）双机制
   的调用面分工（prefix 参数 vs pattern）—— tasks 轮实现时以 D-05 等价脚本双跑钉死；
6. **`deserializer` 参数语义**：上游允许用户注入 loader（Fragment 联合类型）——
   freegraph 版类型注解去 Fragment（X-05 注记）· 行为照抄；
7. **迁移账本版本语义**：`store_migrations` 记录格式（版本号 vs SQL 文本 hash）——
   照抄上游（`:1073+` 读码确认）· D-19 幂等钉死。
