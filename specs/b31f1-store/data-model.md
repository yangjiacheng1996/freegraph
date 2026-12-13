# Data Model: B31F1 · Store 实现 + Runtime.store

**Date**: 2026-12-13 · **Plan 轮 Phase 1 产出**（`/speckit.plan`）

> 上游母版 = `langgraph` 1.2.11 `store/base/__init__.py` + `store/memory/__init__.py`
> （research Q-1…Q-16）。字段名 / 类型 / 缺省 = **逐字对位**（SC-006）；
> 「校验」列区分 **运行期断言**（上游有 ⇒ 照抄）与 **设计输入**（上游无 ⇒ 不校验）。

## 1. 实体

### 1.1 `Item`（存储条目 · L1 `contracts/store.py`）

| 字段 | 类型 | 语义 | 上游锚点 |
|---|---|---|---|
| `value` | `dict[str, Any]` | 存储数据（**不校验**可序列化性 —— 上游实测接受任意对象 / 非 dict · R-3） | `base:51-97` |
| `key` | `str` | 命名空间内唯一标识 | 同上 |
| `namespace` | `tuple[str, ...]` | 层级路径（构造时 `tuple()` 强转 —— 反序列化对位） | 同上 |
| `created_at` | `datetime` | 创建时间（ISO 字符串入参 ⇒ `fromisoformat` 分支照抄） | 同上 |
| `updated_at` | `datetime` | 最后更新时间 | 同上 |

- 形态：`__slots__` 五元（`base:65` 逐字）· kw-only 构造 · `dict()`（ISO 时间键集）·
  `__repr__`（`Item(k=v, ...)` 形态）—— 三者全照抄（Q-1）。
- **状态迁移**：put 新 key ⇒ 新建（`created_at = updated_at = now(UTC)`）；
  put 同 key ⇒ **整条替换**（`_apply_put_ops` 每次新建 Item · `memory:404-416` ——
  ⚠️ spec Edge Case「覆盖保 created_at」待 D-02 双跑钉死 · research 遗留项 1）。

### 1.2 `SearchItem(Item)`（检索条目）

- `__slots__ = ("score",)`（`base:118-124`）· 构造 = Item 五字段 + `score: float | None`
- 位置签名对位：`(namespace, key, value, created_at, updated_at, score=None)`
  —— **注意与 `Item` 的 kw-only 不同**（`SearchItem.__init__` 是位置参数 · 上游实装
  `base:126-133` 逐字）。
- `score` 语义：query 检索 = 余弦分；无 query = `None`。
- `dict()` 追加 `"score"` 键（`base:155-158`）。

### 1.3 ops 族（`Op` 四元 · L1）

| 类型 | 字段（顺序逐字） | 上游锚点 |
|---|---|---|
| `GetOp` | `namespace: tuple[str, ...]` · `key: str` · `refresh_ttl: bool = True` | `base:157-199` |
| `SearchOp` | `namespace_prefix: tuple[str, ...]` · `filter: dict \| None = None` · `limit: int = 10` · `offset: int = 0` · `query: str \| None = None` · `refresh_ttl: bool = True` | `base:203-306` |
| `ListNamespacesOp` | `match_conditions: tuple[MatchCondition, ...] \| None = None` · `max_depth: int \| None = None` · `limit: int = 100` · `offset: int = 0` | `base:368-428` |
| `PutOp` | `namespace` · `key` · `value: dict \| None` · `index: Literal[False] \| list[str] \| None = None` · `ttl: float \| None = None`（缺省形态 tasks 轮 `inspect.signature` 复核 · research 遗留项 2） | `base:431-535` |
| `MatchCondition` | `match_type: Literal["prefix", "suffix"]` · `path: tuple[str, ...]` | `base:324,333-364` |

- `Op = GetOp | SearchOp | PutOp | ListNamespacesOp`（`base:537`）·
  `Result = Item | list[Item] | list[SearchItem] | list[tuple[str, ...]] | None`
  （`base:538`）—— 类型别名逐字。
- 全部 `NamedTuple`（上游同款 · 可位置构造 / `.index()` 去重语义依赖值相等）。

### 1.4 `IndexConfig`（向量索引配置 · L1 · 鸭子化）

| 键 | 类型（freegraph） | 上游对位 |
|---|---|---|
| `dims` | `int` | `base:578+` 同名 |
| `embed` | **鸭子 callable** `fn(list[str]) -> list[list[float]]`（**不**上游 `Embeddings \| func \| str` 联合 —— X-01） | `embed.py:34-107` `EmbeddingsFunc` 同型 |
| `fields` | `list[str]`（json path 语法 · `get_text_at_path` 支持面） | 同名 |

- `TypedDict(total=False)`（上游同款形态）；**私有派生键** `__tokenized_fields`
  （构造时预处理写入 —— 上游 `memory:196-201` 同款 · 内部键非用户面）。

### 1.5 `InMemoryStore`（L2 `persistence/store.py`）

- `__slots__ = ("_data", "_vectors", "index_config", "embeddings")`（`memory:176-181`
  逐字 —— 注释「Do not change their names」上游同款遵守）。
- `_data: dict[tuple[str, ...], dict[str, Item]]`（namespace 插入序 × key 插入序 =
  search 缺省序 · Q-6）；`_vectors: dict[ns, dict[key, dict[path, list[float]]]]`。
- `supports_ttl = False`（继承缺省 · **不覆写** —— Q-9 怪癖）。
- 六方法 + `batch` = C20 兑现（R-7 双向兼容判据）。

### 1.6 运行期载体（L2 `runtime/_store_context.py` · 私有模块）

| 载体 | 形态 | 语义 |
|---|---|---|
| `_STORE` | `ContextVar`（缺省 = `_UNSET` 哨兵） | 三态区分：未绑定 / 绑定 None / 绑定实例 |
| `bind_store(store)` | contextmanager（token 复原 · `bind_context` 同款） | L3 运行入口绑定（invoke + `_stream_main_loop` · R-4） |
| `get_store()` | 公开函数（facade 转出） | 三态：实例 / `None` / `RuntimeError`（文案 `config.py:29` 逐字） |
| `_get_store_or_none()` | 内部读 | 未绑定 ⇒ `None`（`_wrap_node_action` 用 · 直调单测零破坏） |

## 2. 校验与失败信号矩阵（照抄面 · D-07 / D-08 钉死）

| 方法 | namespace 校验 | 失败信号 | 上游锚点 |
|---|---|---|---|
| `put` | ✅ `_validate_namespace`（5 规则） | `InvalidNamespaceError`（`ValueError` 族）· `put(ttl=非None)` ⇒ `NotImplementedError`（文案 `:921-923` 逐字） | `base:919-924` |
| `get` / `search` / `delete` / `list_namespaces` / `batch` | ❌ **不校验**（batch 直落 `_prepare_ops`） | 未知 op ⇒ `ValueError(f"Unknown operation type: {type(op)}")`（`memory:400-402`）；`_apply_operator` 未知操作符 ⇒ `ValueError(f"Unsupported operator: {op}")`（`memory:590-591`）；`_does_match` 未知类型 ⇒ `ValueError(f"Unsupported match type: {t}")`（`memory:547-548`） | Q-4 / Q-5 / Q-6 / Q-8 |
| `search(query=...)` 无 index | — | **freegraph 显式失败**（STRICTER · X-04 · 上游静默忽略 —— R-9） | 偏差登记 |

`_validate_namespace` 5 规则文案（`base:1263-1284` 逐字）：空 namespace /
非 str 元素（含类型名插值）/ 元素含 `.` / 空串元素 / 首段 = `"langgraph"` 保留字。

## 3. 冻结面清单（本 feature 的触碰登记）

| # | 冻结面 | 本 feature 动作 | 追认 |
|---|---|---|---|
| F-1 | C20 `Store` 协议：方法集 + 参数名 + 寻址语义 | **仅** `batch` 注解细化（`ops: Iterable[Op]` · `-> list[Result]` · FR-203 预授权）· 其余五方法零改动 | 预授权（无需） |
| F-2 | `Runtime` 5 访问器（frozen dataclass） | 字段形状零改动 · `store=None` ⇒ 调用期读（R-5）· docstring 回溯 | 无需（措辞回溯） |
| F-3 | `compile()` 签名（`store=` 已存在） | 零签名改动 · 只删 warning 块 | X-02 追认包 ① |
| F-4 | B7F2 裁定 14（恰好 1 条 warning） | **翻转**（0 条 + 生效 = 更强判据）· 4 处断言同批 | X-02 追认包 ① |
| F-5 | facade `__all__` = 10 | 10 → 11（+`get_store`）· 3 处断言 + 快照再生 | X-03 追认包 ② |
| F-6 | contracts `__all__` = 38 | 38 → 49（**加性** · B29F1 先例 = 门禁链加性更新非破冻结） | 无需（加性增量） |
| F-7 | `runtime.__all__` = 32（B28F1 F-6 守卫） | **零改动**（`get_store` 不进 · `_store_context.__all__` 空先例） | — |
| F-8 | COMPAT Store 机读行逐字 baseline（`test_b24f1_compat.py:148+`） | 机读行更新 + baseline 断言授权差异清单 +B31F1（v1.14.0 替换不弱） | X-02 追认包 ①（并入说明） |
| F-9 | parity_probe `store_identity_kept`（`:4592`） | **不动**（翻转后 sentinel 同一性保持） | — |
| F-10 | `Item` 之外的既有契约符号（38 个） | 零改动（只加不改） | — |

## 4. 关系图（文字版）

```
compile(store=InMemoryStore())                    [L3 _stategraph.compile]
  └─ CompiledGraph.store（持面 · 已存在 :874）
       ├─ invoke / _stream_main_loop ⇒ bind_store(self.store)   [L3 入口 · R-4]
       │     └─ _STORE contextvar（copy_context 跨线程可见 · 既有）
       │           ├─ _wrap_node_action ⇒ Runtime(store=_get_store_or_none())  [节点注入]
       │           └─ get_store()（公开 · 三态）                  [节点内直取]
       └─ 用户直用：InMemoryStore 六方法 ⇄ C20 Store 协议（双向兼容）
              └─ batch(ops: Iterable[Op]) -> list[Result]        [ops 细化 · FR-003]
```

---

## 增量节（2026-12-13 · SqliteStore · 发起者裁决 B）

### 7. `SqliteStore`（L2 `persistence/sqlite.py` · 上游同步面无依赖适配）

- 构造：`(conn: sqlite3.Connection, *, deserializer=None, index: SqliteIndexConfig | None = None, ttl: TTLConfig | None = None)`（上游 `:855-863` 逐字 · `deserializer` 注解去 `orjson.Fragment` · X-05）+ `from_conn_string(conn_string, *, index, ttl)` contextmanager（`check_same_thread=False` + autocommit + finally close · `:1012-1039`）。
- 内部：`threading.Lock`（连接锁 `:871`）· `_ttl_sweeper_thread` / `_ttl_stop_event`（`:879-880`）· `index_config` / `embeddings`（鸭子 callable · 复用 §1.4 边界）· `ttl_config`。
- `supports_ttl = True`（`:278,853` · **与 InMemoryStore 的 False 并存不悖** —— 各对其上游）。
- 持久性：**跨进程重启**（db 文件）—— 与 `InMemoryStore` 进程内语义正交（spec 增量 US6）。

### 8. 存储 schema（照抄上游 `:40-88` · SQL DDL 逐字）

| 表 | 列 | 说明 |
|---|---|---|
| `store` | `prefix text NOT NULL` / `key text NOT NULL` / `value text NOT NULL` / `created_at` / `updated_at`（DEFAULT CURRENT_TIMESTAMP）/ `expires_at TIMESTAMP`（ALTER 增）/ `ttl_minutes REAL`（ALTER 增）· PK `(prefix, key)` + `store_prefix_idx` + `idx_store_expires_at`（部分索引 WHERE expires_at IS NOT NULL） | namespace 存为 `prefix` 字符串（上游编码函数照抄） |
| `store_vectors` | `prefix` / `key` / `field_name` / `embedding BLOB` / 时间戳二列 · PK `(prefix, key, field_name)` + FK CASCADE | **上游即普通表**；A2 = BLOB 序列化 `struct.pack` float32（对位 `serialize_float32`）+ Python 侧距离 |
| `store_migrations` / `vector_migrations` | 迁移账本（`:1073,:1102`） | 幂等 `setup()`（D-19） |

### 9. TTL 状态机（照抄 · B1 裁决）

```
put(ttl=m) ──► expires_at = now + m minutes（op 级 :384 / config 级 :324,:924,:1417）
   │  （supports_ttl=True ⇒ 不抛 —— 与 InMemoryStore 守卫分叉 = 各对其上游）
   ▼
过期项【swept 前仍可读】（读取不过滤 —— 上游语义照抄）
   │
   ├─ sweep_ttl()：DELETE WHERE expires_at < CURRENT_TIMESTAMP（:1129-1143）
   └─ start_ttl_sweeper(interval)：daemon 线程 "ttl-sweeper" 周期 sweep（:1145-1196）
        └─ stop_ttl_sweeper(timeout) -> bool（:1203）
```

### 10. 冻结面增量（承接 §3 · F-11…F-13）

| # | 冻结面 | 动作 |
|---|---|---|
| F-11 | `persistence/__init__.py` `__all__` | += `InMemoryStore` + `SqliteStore`（同批 · Q1 导入面同款） |
| F-12 | `THIRD_PARTY_NOTICES` | += langgraph（MIT · LangChain, Inc.）—— 首个源码引入登记（义务 #11 · 只加不改既有行） |
| F-13 | FR-010「零后台线程」措辞 | 修订注记（InMemoryStore 零线程不变 · SqliteStore sweeper = 上游照抄具名例外 · 义务 #14 · 拆分而不删） |

### 11. 商标纪律载体（宪法 IX）

- SQL 函数名：`_langgraph_namespace_match`（上游 `:96`）⇒ **`_freegraph_namespace_match`**（改名 = 可观察差异 ⇒ P-29 DIFF · D 判词承载）；
- 新文件标识符/字符串常量面 MUST 无 `langgraph` 字样（证据引用格式 `langgraph/…:行号` 注释除外 —— KR-12 守卫）。
