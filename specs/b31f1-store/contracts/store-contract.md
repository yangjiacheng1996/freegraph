# Contract: B31F1 · Store 契约面（`InMemoryStore` · `get_store()` · batch ops）

**Date**: 2026-12-13 · **Plan 轮 Phase 1 产出**

> 母版 = `langgraph` 1.2.11（research Q-1…Q-16 · spec P-01…P-19）。
> 本文件是**实现契约**（tasks / implement 轮的消费面）；上游行号如需换版 MUST 全表重核。

## C-1 · `InMemoryStore` 六方法签名（逐字冻结面）

```python
class InMemoryStore:  # L2 persistence/store.py · Q1 裁决：主名逐字 · 无别名

    supports_ttl: bool = False          # 继承缺省 · MUST NOT 覆写（怪癖 · FR-004）

    def __init__(self, *, index: IndexConfig | None = None) -> None: ...
        # memory:183 逐字 · index 配置时预计算 __tokenized_fields（memory:196-201 同款）
        # embeddings = 鸭子 embed callable 归一（R-9 · 不 import langchain）

    def get(self, namespace: tuple[str, ...], key: str, *,
            refresh_ttl: bool | None = None) -> Item | None: ...
        # base:756-776 · 未命中 ⇒ None · 不校验 namespace

    def search(self, namespace_prefix: tuple[str, ...], /, *,
               query: str | None = None, filter: dict[str, Any] | None = None,
               limit: int = 10, offset: int = 0,
               refresh_ttl: bool | None = None) -> list[SearchItem]: ...
        # base:779-853 · namespace_prefix 位置限定 / 逐字
        # 缺省序 = namespace 插入序 × key 插入序（Q-6）· query 需 index（X-04 STRICTER）

    def put(self, namespace: tuple[str, ...], key: str,
            value: dict[str, Any], index: Literal[False] | list[str] | None = None,
            *, ttl: float | None | _NotProvided = _NOT_PROVIDED) -> None: ...
        # base:856-935 · index 是位置/关键字双可（上游非 kw-only）· ttl kw-only
        # 校验：_validate_namespace（仅此处 · Q-4）+ TTL 守卫（ttl 非 None 非哨兵 ⇒
        # NotImplementedError 文案 base:921-923 逐字 · 类名插值 InMemoryStore）

    def delete(self, namespace: tuple[str, ...], key: str) -> None: ...
        # base:937-944 · 经 PutOp(value=None) · 未命中静默 · _data/_vectors 双清理

    def list_namespaces(self, *, prefix: tuple[str, ...] | None = None,
                        suffix: tuple[str, ...] | None = None,
                        max_depth: int | None = None, limit: int = 100,
                        offset: int = 0) -> list[tuple[str, ...]]: ...
        # base:946-999 · prefix/suffix 组装 MatchCondition · sorted 字典序 ·
        # max_depth ⇒ set 去重（Q-8）

    def batch(self, ops: Iterable[Op]) -> list[Result]: ...
        # base:733 逐字 · 语义 = _prepare_ops（Q-5）：逐位 results +
        # PutOp (ns,key) 折叠 + 未知 op ValueError · ⚠️ 不经 _dedupe_ops（Q-13）
```

**双向兼容判据**（FR-001）：`isinstance(InMemoryStore(), freegraph.contracts.Store)`
为 `True`（`runtime_checkable` 属性判定）；上游形状 store 同样满足 C20。

## C-2 · C20 `Store` 协议细化（最小面 · R-7）

- 仅 `batch` 注解：`ops: Any` → `ops: Iterable[Op]` · `-> Any` → `-> list[Result]`；
  `*args, **kwargs` 承接保留（FR-203 字面签名零改动）；运行期语义零变化
  （`runtime_checkable` 只查属性存在）。
- 其余五方法注解零改动；docstring「v1 无实现…（v2）」回溯注记（拆分而不删）。

## C-3 · `get_store()` 三态契约（FR-005 · D-09）

| 场景 | 行为 | 依据 |
|---|---|---|
| 运行上下文内 · 图有 store | 返回该实例（`is runtime.store` 同一） | 上游 `config.py:123` |
| 运行上下文内 · 图无 store | 返回 `None`（**MUST NOT** 抛错——上游字段 `None` 同款） | `runtime.py:115` |
| runnable 上下文外 | `RuntimeError("Called get_config outside of a runnable context")`（文案逐字 · 双跑钉死） | `config.py:29` |

- 机制：`_STORE` contextvar（`_UNSET` 哨兵三态）· `bind_store` 于 L3 运行入口
  （invoke + `_stream_main_loop`）· `copy_context` 跨线程可见（既有）·
  **MUST NOT** 另立第二条路径（FR-005 · `_stream_context.py` 单载体纪律同款）。
- facade：`freegraph.graph.get_store`（10→11 · X-03）；`runtime.__all__` 32 不变。

## C-4 · `Runtime.store` 注入契约（FR-006）

- `compile(store=s)` ⇒ 节点声明 `runtime` 参数 ⇒ `runtime.store is s`；
  未传 ⇒ `runtime.store is None`（既有 `if runtime.store:` 代码零破坏）。
- 注入读 = `_get_store_or_none()`（调用期 · `_wrap_node_action` 内 ·
  `stream_writer` / `execution_info` 同构三访问器）。

## C-5 · batch ops 语义（FR-003 · D-06）

- `GetOp` / `SearchOp` / `ListNamespacesOp`：**逐位**产出结果（重复 op 各自执行、
  各自占结果位）；`PutOp`：按 `(namespace, key)` dict **折叠（后者覆盖）**、
  结果位 `None`；未知类型 ⇒ `ValueError(f"Unknown operation type: {type(op)}")`。
- ⚠️ 订正登记（research Q-13）：`_dedupe_ops` 属 `AsyncBatchedBaseStore`（B30F1）·
  **不在本路径** —— spec FR-003/D-06 措辞按注记订正（拆分而不删）。

## C-6 · 语义搜索鸭子边界（FR-009 · X-01 / X-04）

- `index={"embed": fn, "fields": [...], "dims": n}` —— `fn(texts: list[str])
  -> list[list[float]]`（上游 `EmbeddingsFunc` 同型 · 上游实测接受 plain callable ·
  Q-11）；query 向量 = `fn([text])[0]`（`EmbeddingsLambda.embed_query` 同构）。
- 写入侧：`index=None` ⇒ 用 `fields` 缺省；`index=False` ⇒ 本条不索引；
  `list[str]` ⇒ 路径索引（`get_text_at_path` 语法：`a.b` / `arr[0]` / `arr[-1]` /
  `arr[*]` · Q-12 照抄）。
- 检索侧：余弦降序 + max-pooling + `offset/limit` 池上切片 + scoreless 补位
  （`memory:302-372` 逐段照抄 · 纯 Python · 无 numpy · 无 ThreadPoolExecutor）。
- **X-04（STRICTER）**：`query` 非 `None` 而 store 无 index/embeddings ⇒
  freegraph 显式失败（文案 tasks 轮定稿）· 上游静默忽略（自研区 ② 登记）。

## C-7 · 失败信号逐字清单（照抄面）

| # | 信号 | 文案母版 |
|---|---|---|
| 1 | TTL 不支持 | `TTL is not supported by InMemoryStore. Use a store implementation that supports TTL or set ttl=None.`（`base:921-923` · 类名插值） |
| 2 | 空 namespace | `Namespace cannot be empty.`（`base:1265`） |
| 3 | 非 str 元素 | `Invalid namespace label '{label}' found in {namespace}. Namespace labels must be strings, but got {type}.`（`base:1267-1270`） |
| 4 | 含 `.` 元素 | `...Namespace labels cannot contain periods ('.').`（`base:1272-1273`） |
| 5 | 空串元素 | `Namespace labels cannot be empty strings. Got {label} in {namespace}`（`base:1275-1276`） |
| 6 | `langgraph` 首段 | `Root label for namespace cannot be "langgraph". Got: {namespace}`（`base:1278-1280`） |
| 7 | 未知 op | `Unknown operation type: {type(op)}`（`memory:401`） |
| 8 | 未知 filter 操作符 | `Unsupported operator: {operator}`（`memory:590-591`） |
| 9 | 未知 match 类型 | `Unsupported match type: {match_type}`（`memory:547-548`） |
| 10 | `get_store` 上下文外 | `Called get_config outside of a runnable context`（`config.py:29`） |

⚠️ 全部文案以 **D 差分双跑实测**为最终判词来源（读码 = 设计输入）。

---

## 增量节（2026-12-13 · SqliteStore · 发起者裁决 B · C-8…C-11）

### C-8 · `SqliteStore` 签名（上游 `sqlite/base.py` 无依赖适配 · 逐字冻结面）

```python
class SqliteStore:  # L2 persistence/sqlite.py · 上游 :787 对位
    supports_ttl = True                       # :278/:853 · 与 InMemoryStore 分叉 = 各对其上游

    def __init__(self, conn: sqlite3.Connection, *,
                 deserializer: Callable[[bytes | str], dict[str, Any]] | None = None,
                 # ⚠️ 上游注解含 orjson.Fragment（:858-861）→ 去 Fragment（X-05）
                 index: SqliteIndexConfig | None = None,
                 ttl: TTLConfig | None = None) -> None: ...
        # :855-863 · 每连接注册 SQL 函数 _freegraph_namespace_match（上游 _langgraph_… ·
        # 商标改名 :96-103 · P-29 DIFF）+ threading.Lock（:871）

    @classmethod
    def from_conn_string(cls, conn_string: str, *, index=None, ttl=None) \
            -> Iterator[SqliteStore]: ...
        # :1012-1039 contextmanager · check_same_thread=False + isolation_level=None
        # （autocommit）+ finally conn.close() · 逐字

    def setup(self) -> None: ...          # :1060 · MIGRATIONS/VECTOR_MIGRATIONS 幂等
                                          # + store_migrations 账本（:1073/:1102）
    def batch(self, ops: Iterable[Op]) -> list[Result]: ...   # :1236 · SQL 主链
    def sweep_ttl(self) -> int: ...       # :1129-1143 · DELETE expires_at < now
    def start_ttl_sweeper(self, sweep_interval_minutes: int | None = None)
            -> concurrent.futures.Future[None]: ...            # :1145 · daemon 线程
    def stop_ttl_sweeper(self, timeout: float | None = None) -> bool: ...  # :1203
    # 六方法 get/search/put/delete/list_namespaces 经 BaseSqliteStore 对位 C-1 同签名
```

### C-9 · TTL 语义（B1 照抄 · 与 C-1 的 InMemoryStore 守卫并存）

- `put(ttl=m)`：`SqliteStore` **不抛**（`supports_ttl=True`）· `expires_at = now + m`
  （op 级 `:384` / config 级 `:324,:924,:1417`）；`InMemoryStore` 仍抛 `NotImplementedError`
  —— **两套语义并存断言**（SC-011 · 各对其上游 · MUST NOT「统一」）。
- 过期可读性：**swept 前 `get` 仍返回条目**（读取不过滤 —— 上游语义）；
  `sweep_ttl()` / sweeper 线程删除后 ⇒ `get` 返回 `None`（D-14/D-15 时序容差钉死）。
- `TTLConfig`：`default_ttl` / `refresh_on_read`（上游 `base:563+` 对位）。

### C-10 · 纯 Python 向量面（A2 · X-05/X-06）

- 表 = `store_vectors`（上游普通表照抄）· BLOB = `struct.pack` float32 序列
  （对位 `sqlite_vec.serialize_float32` 字节形态）。
- 距离：`distance_type` ∈ {`cosine`（缺省）, `l2`, `inner_product`}（`:506-518` 语义对位）
  · Python 侧计算 · 排序/max-pooling/补位对位 `InMemoryStore._batch_search`（同一实现复用）。
- embedding = 鸭子 callable（复用 C-6 边界 · 零 langchain）。
- `search(query=...)` 无 index ⇒ 与 C-6 同口径显式失败（X-04 同款延伸）。

### C-11 · json 边界（X-05 · D-17）

- stdlib `json.dumps/loads` 对位 orjson（值域 = JSON 可序列化 dict · C20 设计输入）；
- 非序列化值 put：上游 orjson 抛 `TypeError`（文案 A）· freegraph json 抛 `TypeError`
  （文案 B）⇒ **异常类型家族同款 · 文案 DIFF 登记**（D-17 判词）；
- `deserializer` 注入参数保留（逃生口 · 行为照抄）。
