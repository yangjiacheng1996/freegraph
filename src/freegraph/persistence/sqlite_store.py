# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 持久化层 · **`SqliteStore`** —— 上游同步面的**零依赖适配实现**（B31F1 增量 ·
发起者 2026-12-13 裁决 B：智能体持久化开箱即用 · 低并发 + SQL · 无中间件）。

上游母版（版本 1.2.11 · 2026-12-13 核实 · **行为面逐字照抄**；锚点一律写
「上游 + 仓内相对路径」—— B14F1 X-09 同口径门禁：``persistence/**`` 全文禁
上游包名字面量）：

* ``store/sqlite/base.py``：``MIGRATIONS :40-71`` / ``VECTOR_MIGRATIONS :73-88`` /
  ``BaseSqliteStore :273``（``supports_ttl = True :278``）/ ``SqliteStore :787``
  （``__init__ :855-882`` · ``from_conn_string :1012-1039`` · ``_cursor :1041`` ·
  ``setup :1060`` · ``sweep_ttl :1129`` · ``start_ttl_sweeper :1145`` ·
  ``stop_ttl_sweeper :1203`` · ``__del__`` · ``batch :1236`` · SQL 主链族）+
  helper 族（``_namespace_match :105`` · ``_escape_glob_literal`` ·
  ``_namespace_prefix_condition`` · ``_namespace_match_pattern`` ·
  ``_validate_filter_key`` · ``_row_to_item`` · ``_row_to_search_item`` ·
  ``_group_ops`` · ``_ensure_index_config :1484``）；
* 五方法包装器 = 上游 ``store/base/__init__.py`` ``BaseStore``（``get :756`` /
  ``search :779`` / ``put :856`` / ``delete :937`` / ``list_namespaces :946``）。

⚠️ **与上游的登记差异（全部已登记 · 拆分而不删母版语义）**：

* **X-05（自研区 ① · 零依赖红线）**：
  - 上游第三方 JSON 库 → stdlib ``json``（``_json_loads`` 的 ``Fragment`` 分支随
    替换消失；filter 复杂值文本比较 = ``json.dumps(separators=(",",":"))`` 紧凑
    形态对位上游紧凑输出；非序列化值 ⇒ ``TypeError`` 家族同款 · **文案 DIFF** ·
    D-17 承载）；
  - 上游第三方向量扩展 → **纯 Python 向量面**（A2 裁决）：``store_vectors`` 表
    结构照抄（上游本就是普通表 + BLOB）· BLOB = ``struct.pack`` float32（对位
    上游序列化字节形态）· 距离 = Python 侧（``distance_type``：``cosine`` 缺省 /
    ``l2`` / ``inner_product`` —— 上游 SQL 侧距离函数的 Python 等价 · X-06）·
    **不加载扩展**（上游的扩展加载调用不照抄）；
  - 第三方 embeddings 硬依赖 → **鸭子 callable**（``index["embed"]`` =
    ``fn(list[str]) -> list[list[float]]`` · 上游 ``ensure_embeddings`` 对位；
    ``embed`` 缺失 ⇒ ``ValueError("embed must be provided")`` 同款 · Q 探针实测）。
* **X-06（DIFF · 实现载体）**：向量检索 = SQL 侧 ``vec_distance_*`` → Python 侧
  评分（排序等价 + score 容差 · D-18 钉死）；上游 SQL 的 ``LIMIT limit*2`` 预扩 +
  max-pooling（``ROW_NUMBER rn=1``）+ ``LIMIT/OFFSET`` 终切 = Python 侧同构复刻；
  并列分次序 = Python 稳定排序（上游 SQL 并列序未定义 · 登记）。
* **怪癖照抄（原则 XI · MUST NOT 修正）**：
  - ``_ensure_index_config`` 读 **``text_fields``** 键（``:1493`` · 文档示例键
    ``fields`` 被上游**静默忽略** ⇒ 回落整条 ``"$"`` —— 上游文档/代码不一致怪癖）；
  - 过期项 **swept 前仍可读**（读取不过滤 · ``sweep_ttl`` DELETE 才删 · B1 裁决）；
  - 普通 search 缺省序 = ``updated_at DESC``（跨 store 怪癖差异 · ``stores.md:93``
    对位 · 与 InMemoryStore 插入序不同 —— 各对其上游）；
  - ``l2`` 分支 ``ORDER BY score DESC`` 作用于**原始距离**（上游语义照抄 ——
    距离大者靠前 · 不「修正」）；``inner_product`` = ``-1 * L1 距离``（上游同款）。
* **不交付**：``abatch`` / async 面（归 **B30F1** · P-30 · 上游 ``_AIO_ERROR_MSG``
  不照抄）；``SqliteIndexConfig`` = 空子类名对位（无新语义）。

**对应契约**：C-8…C-11（``specs/b31f1-store/contracts/store-contract.md`` 增量节）·
spec 增量节（FR-013…FR-017 · P-24…P-29 · D-13…D-19）。
"""

from __future__ import annotations

import concurrent.futures
import datetime
import json
import asyncio
import logging
import math
import re
import sqlite3
import struct
import threading
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from typing import Any, Literal, NamedTuple

from freegraph.contracts.errors import InvalidNamespaceError  # noqa: F401（re-export 面）
from freegraph.contracts.store import (
    GetOp,
    IndexConfig,
    Item,
    ListNamespacesOp,
    MatchCondition,
    Op,
    PutOp,
    Result,
    SearchItem,
    SearchOp,
)

from .store import _ensure_refresh, _ensure_ttl, _validate_namespace
from .store import get_text_at_path, tokenize_path

__all__ = ["SqliteStore", "SqliteIndexConfig"]

logger = logging.getLogger(__name__)

MIGRATIONS = [
    """
CREATE TABLE IF NOT EXISTS store (
    -- 'prefix' represents the doc's 'namespace'
    prefix text NOT NULL,
    key text NOT NULL,
    value text NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (prefix, key)
);
""",
    """
-- For faster lookups by prefix
CREATE INDEX IF NOT EXISTS store_prefix_idx ON store (prefix);
""",
    """
-- Add expires_at column to store table
ALTER TABLE store
ADD COLUMN expires_at TIMESTAMP;
""",
    """
-- Add ttl_minutes column to store table
ALTER TABLE store
ADD COLUMN ttl_minutes REAL;
""",
    """
-- Add index for efficient TTL sweeping
CREATE INDEX IF NOT EXISTS idx_store_expires_at ON store (expires_at)
WHERE expires_at IS NOT NULL;
""",
]

VECTOR_MIGRATIONS = [
    """
CREATE TABLE IF NOT EXISTS store_vectors (
    prefix text NOT NULL,
    key text NOT NULL,
    field_name text NOT NULL,
    embedding BLOB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (prefix, key, field_name),
    FOREIGN KEY (prefix, key) REFERENCES store(prefix, key) ON DELETE CASCADE
);
""",
]


class SqliteIndexConfig(IndexConfig):
    """向量索引配置（上游 ``sqlite/base.py:90-93`` 空子类名对位）。

    ⚠️ 怪癖照抄：实现读 **``text_fields``** 键（``:1493``）—— ``IndexConfig``
    文档键 ``fields`` 被**静默忽略**（回落整条 ``"$"``）。
    """


#: SQLite 用户函数名（**商标改名**：上游同名函数含上游包名 ⇒ 宪法 IX 禁令 ⇒
#: 改名承载 · P-29 DIFF 登记）—— 私有名注册（不覆盖用户的 ``REGEXP`` ·
#: 上游注释语义对位）。
NS_MATCH_FUNCTION = "_freegraph_namespace_match"


def _namespace_match(prefix: str | None, pattern: str) -> int:
    """``NS_MATCH_FUNCTION`` 的支撑实现（上游 :105-110 逐字）。"""
    if prefix is None:
        return 0
    return 1 if re.search(pattern, prefix) else 0


def _escape_glob_literal(text: str) -> str:
    """GLOB 元字符转义（上游逐字 · GLOB 无 ESCAPE 子句 ⇒ 字符类包裹）。"""
    return text.replace("[", "[[]").replace("*", "[*]").replace("?", "[?]")


def _namespace_to_text(namespace: tuple[str, ...]) -> str:
    """namespace 元组 → 点连文本（上游逐字）。"""
    return ".".join(namespace)


def _decode_ns_text(namespace: str) -> tuple[str, ...]:
    """点连文本 → namespace 元组（上游逐字）。"""
    return tuple(namespace.split("."))


def _namespace_prefix_condition(
    namespace_prefix: tuple[str, ...], column: str = "prefix"
) -> tuple[str, tuple[str, ...]]:
    """命名空间前缀 SQL 条件（上游逐字 · GLOB 而非 LIKE 的理由见上游 docstring）。"""
    if not namespace_prefix:
        return "TRUE", ()
    path = _namespace_to_text(namespace_prefix)
    condition = f"({column} = ? OR {column} GLOB ?)"
    return condition, (path, f"{_escape_glob_literal(path)}.*")


def _namespace_match_pattern(path: tuple[str, ...], match_type: str) -> str:
    """整段匹配正则（上游逐字 · ``*`` = 恰好一段 · prefix/suffix 锚定语义）。"""
    segments = ("[^.]+" if part == "*" else re.escape(part) for part in path)
    body = r"\.".join(segments)
    if match_type == "suffix":
        return rf"(^|\.){body}\Z"
    return rf"^{body}(\.|\Z)"


_FILTER_PATTERN = re.compile(r"^[a-zA-Z0-9_.-]+$")


def _validate_filter_key(key: str) -> None:
    """filter 键 SQL 注入防护（上游逐字含文案）。"""
    if not _FILTER_PATTERN.match(key):
        raise ValueError(
            f"Invalid filter key: '{key}'. Filter keys must contain only alphanumeric characters, underscores, dots, and hyphens."
        )


def _json_loads(content: bytes | str) -> Any:
    """行值反序列化（X-05：stdlib ``json`` · 上游 ``Fragment`` 分支随替换消失）。"""
    return json.loads(content)


def _json_dumps_compact(value: Any) -> str:
    """filter 复杂值文本比较（X-05：紧凑形态对位上游紧凑输出）。"""
    return json.dumps(value, separators=(",", ":"))


def _serialize_float32(vector: Sequence[float]) -> bytes:
    """向量 → BLOB（X-06：``struct.pack`` float32 · 对位上游 ``serialize_float32``
    的字节形态）。"""
    return struct.pack(f"<{len(vector)}f", *vector)


def _deserialize_float32(blob: bytes) -> list[float]:
    """BLOB → 向量（``_serialize_float32`` 的逆）。"""
    return list(struct.unpack(f"<{len(blob) // 4}f", blob))


def _distance_score(distance_type: str, query: Sequence[float], vec: Sequence[float]) -> float:
    """Python 侧距离评分（X-06 · 上游 SQL 侧 ``vec_distance_*`` 的等价复刻）：

    * ``cosine``（缺省）：score = 余弦相似度（上游 ``1.0 - vec_distance_cosine``
      = ``1.0 - (1 - cos_sim)`` = cos_sim）；
    * ``l2``：score = L2 距离**原始值**（上游 ``ORDER BY score DESC`` 作用于距离
      —— 怪癖照抄 · 距离大者靠前）；
    * ``inner_product``：score = ``-1 * L1 距离``（上游同款 —— 越大越好）。
    """
    if distance_type == "l2":
        return math.sqrt(sum((q - v) ** 2 for q, v in zip(query, vec, strict=False)))
    if distance_type == "inner_product":
        return -1.0 * sum(abs(q - v) for q, v in zip(query, vec, strict=False))
    # cosine（缺省 + 未知类型回落 —— 上游同款回落语义）
    dot = sum(q * v for q, v in zip(query, vec, strict=False))
    nq = math.sqrt(sum(q * q for q in query))
    nv = math.sqrt(sum(v * v for v in vec))
    return dot / (nq * nv) if nq > 0 and nv > 0 else 0.0


def _row_to_item(
    namespace: tuple[str, ...],
    row: dict[str, Any],
    *,
    loader: Callable[[bytes | str], dict[str, Any]] | None = None,
) -> Item:
    """行 → ``Item``（上游逐字 · X-05：loader 注解去 ``Fragment``）。"""
    val = row["value"]
    if not isinstance(val, dict):
        val = (loader or _json_loads)(val)

    kwargs = {
        "key": row["key"],
        "namespace": namespace,
        "value": val,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }

    return Item(**kwargs)


def _row_to_search_item(
    namespace: tuple[str, ...],
    row: dict[str, Any],
    *,
    loader: Callable[[bytes | str], dict[str, Any]] | None = None,
) -> SearchItem:
    """行 → ``SearchItem``（上游逐字 · score 解析容错同款）。"""
    loader = loader or _json_loads
    val = row["value"]
    score = row.get("score")
    if score is not None:
        try:
            score = float(score)
        except ValueError:
            logger.warning("Invalid score: %s", score)
            score = None
    return SearchItem(
        value=val if isinstance(val, dict) else loader(val),
        key=row["key"],
        namespace=namespace,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        score=score,
    )


def _group_ops(ops: Iterable[Op]) -> tuple[dict[type, list[tuple[int, Op]]], int]:
    """按类型分组（上游逐字）。"""
    grouped_ops: dict[type, list[tuple[int, Op]]] = defaultdict(list)
    tot = 0
    for idx, op in enumerate(ops):
        grouped_ops[type(op)].append((idx, op))
        tot += 1
    return grouped_ops, tot


class PreparedGetQuery(NamedTuple):
    """预编译 GET 查询（上游逐字）。"""

    query: str
    params: tuple
    namespace: tuple[str, ...]
    items: list
    kind: Literal["get", "refresh"]


#: X-04（STRICTER）失败文案（与 InMemoryStore 同款 · 无商标字样 · KR-12 兼容）
_QUERY_WITHOUT_INDEX = (
    "search(query=...) requires a store configured with `index` "
    "(an embedding callable); freegraph fails explicitly instead of "
    "silently ignoring the query (B31F1 X-04 · STRICTER vs upstream)."
)


class SqliteStore:
    """**SQLite 持久化 store** —— 上游同步面零依赖适配（C20 六方法 + TTL 真实面）。

    用法（freegraph 语境 · 上游 docstring 的第三方 embeddings 示例不照抄 · X-01）::

        with SqliteStore.from_conn_string("agent.db") as store:
            store.setup()  # 迁移（幂等）
            store.put(("users", "123"), "prefs", {"theme": "dark"})
            item = store.get(("users", "123"), "prefs")

    向量检索（鸭子 embedding · A2）::

        with SqliteStore.from_conn_string(
            "agent.db", index={"embed": my_embed_fn, "text_fields": ["text"]}
        ) as store:
            store.setup()
            store.put(("docs",), "d1", {"text": "..."})
            ranked = store.search(("docs",), query="...", limit=2)

    ⚠️ 怪癖照抄：``text_fields`` 键（非 ``fields``）/ 过期项 swept 前仍可读 /
    普通 search 缺省序 ``updated_at DESC`` / ``l2`` 分支距离降序（见模块头）。
    """

    MIGRATIONS = MIGRATIONS
    VECTOR_MIGRATIONS = VECTOR_MIGRATIONS
    #: TTL 真实面（上游 :278/:853 · B1 裁决 —— 与 InMemoryStore 的 False 分叉
    #: = 各对其上游 · SC-011 并存断言）
    supports_ttl = True
    index_config: SqliteIndexConfig | None = None
    ttl_config: dict | None = None

    def __init__(
        self,
        conn: sqlite3.Connection,
        *,
        deserializer: Callable[[bytes | str], dict[str, Any]] | None = None,
        index: SqliteIndexConfig | None = None,
        ttl: dict | None = None,
    ):
        self._deserializer = deserializer
        self.conn = conn
        # Registered here rather than in from_conn_string so a caller-supplied
        # connection also gets it.（上游注释对位 · 商标改名后的函数名）
        conn.create_function(NS_MATCH_FUNCTION, 2, _namespace_match, deterministic=True)
        self.lock = threading.Lock()
        self.is_setup = False
        self.index_config = index
        if self.index_config:
            self.embeddings, self.index_config = _ensure_index_config(self.index_config)
        else:
            self.embeddings: Callable[[list[str]], list[list[float]]] | None = None
        self.ttl_config = ttl
        self._ttl_sweeper_thread: threading.Thread | None = None
        self._ttl_stop_event = threading.Event()

    # ── C20 六方法包装器（上游 BaseStore 同款「组 op → batch」形态）──

    def get(
        self,
        namespace: tuple[str, ...],
        key: str,
        *,
        refresh_ttl: bool | None = None,
    ) -> Item | None:
        """取一项（未命中 ⇒ ``None`` · 上游 ``base:756-776``）。"""
        return self.batch(
            [GetOp(namespace, str(key), _ensure_refresh(self.ttl_config, refresh_ttl))]
        )[0]

    def search(
        self,
        namespace_prefix: tuple[str, ...],
        /,
        *,
        query: str | None = None,
        filter: dict[str, Any] | None = None,
        limit: int = 10,
        offset: int = 0,
        refresh_ttl: bool | None = None,
    ) -> list[SearchItem]:
        """前缀检索（上游 ``base:779-853`` 逐字签名）。

        ⚠️ X-04（STRICTER）：``query`` 非 ``None`` 而 store 无 index/embeddings ⇒
        显式失败（上游静默忽略 —— 缺陷类 · 更确定口径 · 与 InMemoryStore 同款）。
        """
        if query is not None and not (self.index_config and self.embeddings):
            raise ValueError(_QUERY_WITHOUT_INDEX)
        return self.batch(
            [
                SearchOp(
                    namespace_prefix,
                    filter,
                    limit,
                    offset,
                    query,
                    _ensure_refresh(self.ttl_config, refresh_ttl),
                )
            ]
        )[0]

    def put(
        self,
        namespace: tuple[str, ...],
        key: str,
        value: dict[str, Any],
        index: Literal[False] | list[str] | None = None,
        *,
        ttl: float | None = None,
    ) -> None:
        """写入 / 更新一项（上游 ``base:856-935`` · TTL 真实面 ⇒ 守卫不触发）。

        校验矩阵同款：**仅此处**调 ``_validate_namespace``（Q-4）。
        """
        _validate_namespace(namespace)
        if ttl is not None and not self.supports_ttl:  # pragma: no cover（本类恒 True）
            raise NotImplementedError(
                f"TTL is not supported by {self.__class__.__name__}. "
                f"Use a store implementation that supports TTL or set ttl=None."
            )
        self.batch(
            [
                PutOp(
                    namespace,
                    str(key),
                    value,
                    index=index,
                    ttl=_ensure_ttl(self.ttl_config, ttl),
                )
            ]
        )

    def delete(self, namespace: tuple[str, ...], key: str) -> None:
        """删除一项（上游 ``base:937-944`` · 未命中静默 · vectors 经 FK CASCADE）。"""
        self.batch([PutOp(namespace, str(key), None, ttl=None)])

    def list_namespaces(
        self,
        *,
        prefix: tuple[str, ...] | None = None,
        suffix: tuple[str, ...] | None = None,
        max_depth: int | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[tuple[str, ...]]:
        """列出命名空间（上游 ``base:946-999`` · prefix/suffix 组装 MatchCondition）。"""
        match_conditions = []
        if prefix:
            match_conditions.append(MatchCondition(match_type="prefix", path=prefix))
        if suffix:
            match_conditions.append(MatchCondition(match_type="suffix", path=suffix))

        op = ListNamespacesOp(
            match_conditions=tuple(match_conditions),
            max_depth=max_depth,
            limit=limit,
            offset=offset,
        )
        return self.batch([op])[0]

    # ── 连接 / 迁移 / TTL 生命周期 ──

    @classmethod
    @contextmanager
    def from_conn_string(
        cls,
        conn_string: str,
        *,
        index: SqliteIndexConfig | None = None,
        ttl: dict | None = None,
    ) -> Iterator[SqliteStore]:
        """连接字符串 → store（上游 ``:1012-1039`` 逐字 · check_same_thread=False +
        autocommit + finally close）。"""
        conn = sqlite3.connect(
            conn_string,
            check_same_thread=False,
            isolation_level=None,  # autocommit mode
        )
        try:
            yield cls(conn, index=index, ttl=ttl)
        finally:
            conn.close()

    @contextmanager
    def _cursor(self, *, transaction: bool = True) -> Iterator[sqlite3.Cursor]:
        """游标上下文（上游逐字 · 自动 setup + lock + BEGIN/COMMIT）。"""
        if not self.is_setup:
            self.setup()
        with self.lock:
            if transaction:
                self.conn.execute("BEGIN")

            cur = self.conn.cursor()
            try:
                yield cur
            finally:
                if transaction:
                    self.conn.execute("COMMIT")
                cur.close()

    def setup(self) -> None:
        """建表 + 迁移（上游 ``:1060-1127`` · 账本幂等 · X-06：不加载向量扩展）。"""
        with self.lock:
            if self.is_setup:
                return
            self.conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS store_migrations (
                    v INTEGER PRIMARY KEY
                )
                """
            )

            cur = self.conn.execute(
                "SELECT v FROM store_migrations ORDER BY v DESC LIMIT 1"
            )
            row = cur.fetchone()
            if row is None:
                version = -1
            else:
                version = row[0]

            for v, sql in enumerate(self.MIGRATIONS[version + 1 :], start=version + 1):
                self.conn.executescript(sql)
                self.conn.execute("INSERT INTO store_migrations (v) VALUES (?)", (v,))

            # X-06：向量表迁移保留（普通表）—— 上游的 enable_load_extension /
            # 扩展加载不照抄（零依赖红线）
            if self.index_config:
                self.conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS vector_migrations (
                        v INTEGER PRIMARY KEY
                    )
                    """
                )

                cur = self.conn.execute(
                    "SELECT v FROM vector_migrations ORDER BY v DESC LIMIT 1"
                )
                row = cur.fetchone()
                if row is None:
                    version = -1
                else:
                    version = row[0]

                for v, sql in enumerate(
                    self.VECTOR_MIGRATIONS[version + 1 :], start=version + 1
                ):
                    self.conn.executescript(sql)
                    self.conn.execute(
                        "INSERT INTO vector_migrations (v) VALUES (?)", (v,)
                    )

            self.is_setup = True

    def sweep_ttl(self) -> int:
        """删除过期项（上游 ``:1129-1143`` 逐字 · **过期项 swept 前仍可读** ——
        读取不过滤 · B1 裁决照抄）。"""
        with self._cursor() as cur:
            cur.execute(
                """
                DELETE FROM store
                WHERE expires_at IS NOT NULL AND expires_at < CURRENT_TIMESTAMP
                """
            )
            deleted_count = cur.rowcount
            return deleted_count

    def start_ttl_sweeper(
        self, sweep_interval_minutes: int | None = None
    ) -> concurrent.futures.Future[None]:
        """周期清扫（上游 ``:1145-1196`` 逐字 · daemon 线程 ``ttl-sweeper`` ——
        B1 裁决：FR-010「零后台线程」的**上游照抄具名例外** · 线程 ≠ 依赖）。"""
        if not self.ttl_config:
            future: concurrent.futures.Future[None] = concurrent.futures.Future()
            future.set_result(None)
            return future

        if self._ttl_sweeper_thread and self._ttl_sweeper_thread.is_alive():
            logger.info("TTL sweeper thread is already running")
            future = concurrent.futures.Future()
            future.add_done_callback(
                lambda f: self._ttl_stop_event.set() if f.cancelled() else None
            )
            return future

        self._ttl_stop_event.clear()

        interval = float(
            sweep_interval_minutes or self.ttl_config.get("sweep_interval_minutes") or 5
        )
        logger.info(f"Starting store TTL sweeper with interval {interval} minutes")

        future = concurrent.futures.Future()

        def _sweep_loop() -> None:
            try:
                while not self._ttl_stop_event.is_set():
                    if self._ttl_stop_event.wait(interval * 60):
                        break

                    try:
                        expired_items = self.sweep_ttl()
                        if expired_items > 0:
                            logger.info(f"Store swept {expired_items} expired items")
                    except Exception as exc:
                        logger.exception(
                            "Store TTL sweep iteration failed", exc_info=exc
                        )
                future.set_result(None)
            except Exception as exc:
                future.set_exception(exc)

        thread = threading.Thread(target=_sweep_loop, daemon=True, name="ttl-sweeper")
        self._ttl_sweeper_thread = thread
        thread.start()

        future.add_done_callback(
            lambda f: self._ttl_stop_event.set() if f.cancelled() else None
        )
        return future

    def stop_ttl_sweeper(self, timeout: float | None = None) -> bool:
        """停止清扫线程（上游 ``:1203-1234`` 逐字）。"""
        if not self._ttl_sweeper_thread or not self._ttl_sweeper_thread.is_alive():
            return True

        logger.info("Stopping TTL sweeper thread")
        self._ttl_stop_event.set()

        self._ttl_sweeper_thread.join(timeout)
        success = not self._ttl_sweeper_thread.is_alive()

        if success:
            self._ttl_sweeper_thread = None
            logger.info("TTL sweeper thread stopped")
        else:
            logger.warning("Timed out waiting for TTL sweeper thread to stop")

        return success

    def __del__(self) -> None:
        """GC 时确保清扫线程停止（上游逐字）。"""
        if hasattr(self, "_ttl_stop_event") and hasattr(self, "_ttl_sweeper_thread"):
            self.stop_ttl_sweeper(timeout=0.1)

    # ── batch 主链（上游 :1236-1276 结构对位）──

    def batch(self, ops: Iterable[Op]) -> list[Result]:
        """批量执行（上游逐字结构 · 单事务）。"""
        grouped_ops, num_ops = _group_ops(ops)
        results: list[Result] = [None] * num_ops

        with self._cursor(transaction=True) as cur:
            if GetOp in grouped_ops:
                self._batch_get_ops(
                    grouped_ops[GetOp], results, cur  # type: ignore[arg-type]
                )

            if SearchOp in grouped_ops:
                self._batch_search_ops(
                    grouped_ops[SearchOp], results, cur  # type: ignore[arg-type]
                )

            if ListNamespacesOp in grouped_ops:
                self._batch_list_namespaces_ops(
                    grouped_ops[ListNamespacesOp], results, cur  # type: ignore[arg-type]
                )
            if PutOp in grouped_ops:
                self._batch_put_ops(grouped_ops[PutOp], cur)  # type: ignore[arg-type]

        return results

    def _batch_get_ops(
        self,
        get_ops: Sequence[tuple[int, GetOp]],
        results: list[Result],
        cur: sqlite3.Cursor,
    ) -> None:
        """GET 批（上游逐字 · 按 namespace 分组 + refresh 先行 + 错误包装同款）。"""
        namespace_queries = defaultdict(list)
        for prepared_query in self._get_batch_GET_ops_queries(get_ops):
            namespace_queries[prepared_query.namespace].append(prepared_query)

        for namespace, queries in namespace_queries.items():
            for query in queries:
                if query.kind == "refresh":
                    try:
                        cur.execute(query.query, query.params)
                    except Exception as e:
                        raise ValueError(
                            f"Error executing TTL refresh: \n{query.query}\n{query.params}\n{e}"
                        ) from e

            for query in queries:
                if query.kind == "get":
                    try:
                        cur.execute(query.query, query.params)
                    except Exception as e:
                        raise ValueError(
                            f"Error executing GET query: \n{query.query}\n{query.params}\n{e}"
                        ) from e

                    rows = cur.fetchall()
                    key_to_row = {
                        row[0]: {
                            "key": row[0],
                            "value": row[1],
                            "created_at": row[2],
                            "updated_at": row[3],
                            "expires_at": row[4] if len(row) > 4 else None,
                            "ttl_minutes": row[5] if len(row) > 5 else None,
                        }
                        for row in rows
                    }

                    for idx, key in query.items:
                        row = key_to_row.get(key)
                        if row:
                            results[idx] = _row_to_item(
                                namespace, row, loader=self._deserializer
                            )
                        else:
                            results[idx] = None

    def _batch_put_ops(
        self,
        put_ops: Sequence[tuple[int, PutOp]],
        cur: sqlite3.Cursor,
    ) -> None:
        """PUT 批（上游逐字 · X-05：json 序列化 + X-06：struct.pack 向量）。"""
        queries, embedding_request = self._prepare_batch_PUT_queries(put_ops)
        if embedding_request:
            if self.embeddings is None:
                raise ValueError(
                    "Embedding configuration is required for vector operations "
                    f"(for semantic search). "
                    f"Please provide an embedding callable when initializing the {self.__class__.__name__}."
                )
            query, txt_params = embedding_request
            # X-01：鸭子直调（上游 embeddings.embed_documents([...])）
            vectors = self.embeddings([param[-1] for param in txt_params])

            vector_params = []
            for (ns, k, pathname, _), vector in zip(txt_params, vectors, strict=False):
                vector_params.extend(
                    [ns, k, pathname, _serialize_float32(vector)]
                )

            queries.append((query, vector_params))

        for query, params in queries:
            cur.execute(query, params)

    def _batch_search_ops(
        self,
        search_ops: Sequence[tuple[int, SearchOp]],
        results: list[Result],
        cur: sqlite3.Cursor,
    ) -> None:
        """SEARCH 批（上游逐字结构 · **X-06：向量分支 = Python 侧评分**）。"""
        prepared_queries, embedding_requests = self._prepare_batch_search_queries(
            search_ops
        )

        # X-01：鸭子直调 · 批量一次（上游 embed_documents 同款调用形态）
        query_embeddings: dict[int, list[float]] = {}
        if embedding_requests and self.embeddings:
            vectors = self.embeddings([query for _, query in embedding_requests])
            for (embed_req_idx, _), embedding in zip(
                embedding_requests, vectors, strict=False
            ):
                query_embeddings[embed_req_idx] = embedding

        for pos, ((original_op_idx, op), (query, params, needs_refresh, query_text)) in enumerate(
            zip(search_ops, prepared_queries, strict=False)
        ):
            if query_text is not None:
                # X-06 向量分支：SQL 取候选（JOIN 仅含向量条目）→ Python 评分 →
                # 降序 → LIMIT limit*2 预扩 → max-pooling → offset/limit 终切
                # （上游 SQL CTE 结构的同构复刻）
                cur.execute(query, params)
                rows = cur.fetchall()
                distance_type = (self.index_config or {}).get("distance_type", "cosine")
                qvec = query_embeddings.get(pos)
                scored: list[tuple[float, tuple]] = []
                for row in rows:
                    vec = _deserialize_float32(row[7]) if row[7] is not None else None
                    if vec is None or qvec is None:
                        continue
                    scored.append((_distance_score(distance_type, qvec, vec), row))
                scored.sort(key=lambda x: x[0], reverse=True)  # ORDER BY score DESC
                scored = scored[: op.limit * 2]  # 上游 scored CTE 预扩同款
                seen: set[tuple[str, str]] = set()
                kept: list[tuple[float, tuple]] = []
                for score, row in scored:
                    pool_key = (row[0], row[1])
                    if pool_key in seen:
                        continue  # max-pooling（上游 ROW_NUMBER rn=1 同款）
                    seen.add(pool_key)
                    kept.append((score, row))
                page = kept[op.offset : op.offset + op.limit]
                results[original_op_idx] = [
                    _row_to_search_item(
                        _decode_ns_text(row[0]),
                        {
                            "key": row[1],
                            "value": row[2],
                            "created_at": row[3],
                            "updated_at": row[4],
                            "expires_at": row[5] if len(row) > 5 else None,
                            "ttl_minutes": row[6] if len(row) > 6 else None,
                            "score": score,
                        },
                        loader=self._deserializer,
                    )
                    for score, row in page
                ]
                continue

            cur.execute(query, params)
            rows = cur.fetchall()

            if needs_refresh and rows and self.ttl_config:
                keys_to_refresh = [(row_data[0], row_data[1]) for row_data in rows]

                if keys_to_refresh:
                    updates_by_prefix = defaultdict(list)
                    for prefix_text, key_text in keys_to_refresh:
                        updates_by_prefix[prefix_text].append(key_text)

                    for prefix_text, key_list in updates_by_prefix.items():
                        placeholders = ",".join(["?"] * len(key_list))
                        update_query = f"""
                            UPDATE store
                            SET expires_at = DATETIME(CURRENT_TIMESTAMP, '+' || ttl_minutes || ' minutes')
                            WHERE prefix = ? AND key IN ({placeholders}) AND ttl_minutes IS NOT NULL
                        """
                        update_params = (prefix_text, *key_list)
                        try:
                            cur.execute(update_query, update_params)
                        except Exception as e:
                            logger.error(
                                f"Error during TTL refresh update for search: {e}"
                            )

            if "score" in query:  # 向量查询行（正常路径不会到这里 —— query_text 分支已接）
                items = [
                    _row_to_search_item(
                        _decode_ns_text(row[0]),
                        {
                            "key": row[1],
                            "value": row[2],
                            "created_at": row[3],
                            "updated_at": row[4],
                            "expires_at": row[5] if len(row) > 5 else None,
                            "ttl_minutes": row[6] if len(row) > 6 else None,
                            "score": row[7] if len(row) > 7 else None,
                        },
                        loader=self._deserializer,
                    )
                    for row in rows
                ]
            else:  # 常规检索（缺省序 updated_at DESC · 怪癖照抄）
                items = [
                    _row_to_search_item(
                        _decode_ns_text(row[0]),
                        {
                            "key": row[1],
                            "value": row[2],
                            "created_at": row[3],
                            "updated_at": row[4],
                            "expires_at": row[5] if len(row) > 5 else None,
                            "ttl_minutes": row[6] if len(row) > 6 else None,
                        },
                        loader=self._deserializer,
                    )
                    for row in rows
                ]

            results[original_op_idx] = items

    def _batch_list_namespaces_ops(
        self,
        list_ops: Sequence[tuple[int, ListNamespacesOp]],
        results: list[Result],
        cur: sqlite3.Cursor,
    ) -> None:
        """LIST 批（上游逐字）。"""
        queries = self._get_batch_list_namespaces_queries(list_ops)
        for (query, params), (idx, _) in zip(queries, list_ops, strict=False):
            cur.execute(query, params)
            results[idx] = [_decode_ns_text(row[0]) for row in cur.fetchall()]

    # ── SQL 预编译族（上游逐字 · X-05/X-06 注记处除外）──

    def _get_batch_GET_ops_queries(
        self, get_ops: Sequence[tuple[int, GetOp]]
    ) -> list[PreparedGetQuery]:
        """GET 预编译（上游逐字 · refresh 分支按 ``refresh_on_read`` 缺省 False）。"""
        namespace_groups = defaultdict(list)
        refresh_ttls = defaultdict(list)
        for idx, op in get_ops:
            namespace_groups[op.namespace].append((idx, op.key))
            refresh_ttls[op.namespace].append(getattr(op, "refresh_ttl", False))

        results = []
        for namespace, items in namespace_groups.items():
            _, keys = zip(*items, strict=False)
            this_refresh_ttls = refresh_ttls[namespace]
            refresh_ttl_any = any(this_refresh_ttls)

            select_query = f"""
                SELECT key, value, created_at, updated_at, expires_at, ttl_minutes
                FROM store
                WHERE prefix = ? AND key IN ({",".join(["?"] * len(keys))})
            """
            select_params = (_namespace_to_text(namespace), *keys)
            results.append(
                PreparedGetQuery(select_query, select_params, namespace, items, "get")
            )

            if (
                refresh_ttl_any
                and self.ttl_config
                and self.ttl_config.get("refresh_on_read", False)
            ):
                placeholders = ",".join(["?"] * len(keys))
                update_query = f"""
                    UPDATE store
                    SET expires_at = DATETIME(CURRENT_TIMESTAMP, '+' || ttl_minutes || ' minutes')
                    WHERE prefix = ? 
                    AND key IN ({placeholders})
                    AND ttl_minutes IS NOT NULL
                """
                update_params = (_namespace_to_text(namespace), *keys)
                results.append(
                    PreparedGetQuery(
                        update_query, update_params, namespace, items, "refresh"
                    )
                )

        return results

    def _prepare_batch_PUT_queries(
        self, put_ops: Sequence[tuple[int, PutOp]]
    ) -> tuple[
        list[tuple[str, Sequence]],
        tuple[str, Sequence[tuple[str, str, str, str]]] | None,
    ]:
        """PUT 预编译（上游逐字 · X-05：stdlib ``json.dumps`` 对位上游第三方 JSON 库）。"""
        dedupped_ops: dict[tuple[tuple[str, ...], str], PutOp] = {}
        for _, op in put_ops:
            dedupped_ops[(op.namespace, op.key)] = op

        inserts: list[PutOp] = []
        deletes: list[PutOp] = []
        for op in dedupped_ops.values():
            if op.value is None:
                deletes.append(op)
            else:
                inserts.append(op)

        queries: list[tuple[str, Sequence]] = []

        if deletes:
            namespace_groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
            for op in deletes:
                namespace_groups[op.namespace].append(op.key)
            for namespace, keys in namespace_groups.items():
                placeholders = ",".join(["?" for _ in keys])
                query = (
                    f"DELETE FROM store WHERE prefix = ? AND key IN ({placeholders})"
                )
                params = (_namespace_to_text(namespace), *keys)
                queries.append((query, params))

        embedding_request: tuple[str, Sequence[tuple[str, str, str, str]]] | None = None
        if inserts:
            values = []
            insertion_params = []
            vector_values = []
            embedding_request_params = []
            now = datetime.datetime.now(datetime.timezone.utc)

            for op in inserts:
                if op.ttl is None:
                    expires_at = None
                else:
                    expires_at = now + datetime.timedelta(minutes=op.ttl)
                values.append("(?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, ?, ?)")
                insertion_params.extend(
                    [
                        _namespace_to_text(op.namespace),
                        op.key,
                        json.dumps(op.value),  # X-05：stdlib json（对位上游第三方 JSON 库）
                        expires_at,
                        op.ttl,
                    ]
                )

            if self.index_config:
                for op in inserts:
                    if op.index is False:
                        continue
                    value = op.value
                    ns = _namespace_to_text(op.namespace)
                    k = op.key

                    if op.index is None:
                        paths = self.index_config["__tokenized_fields"]
                    else:
                        paths = [(ix, tokenize_path(ix)) for ix in op.index]

                    for path, tokenized_path in paths:
                        texts = get_text_at_path(value, tokenized_path)
                        for i, text in enumerate(texts):
                            pathname = f"{path}.{i}" if len(texts) > 1 else path
                            vector_values.append(
                                "(?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                            )
                            embedding_request_params.append((ns, k, pathname, text))

            values_str = ",".join(values)
            query = f"""
                INSERT OR REPLACE INTO store (prefix, key, value, created_at, updated_at, expires_at, ttl_minutes)
                VALUES {values_str}
            """
            queries.append((query, insertion_params))

            if vector_values:
                values_str = ",".join(vector_values)
                query = f"""
                    INSERT OR REPLACE INTO store_vectors (prefix, key, field_name, embedding, created_at, updated_at)
                    VALUES {values_str}
                """
                embedding_request = (query, embedding_request_params)

        return queries, embedding_request

    def _prepare_batch_search_queries(
        self, search_ops: Sequence[tuple[int, SearchOp]]
    ) -> tuple[
        list[
            tuple[str, list[Any], bool, str | None]
        ],  # queries, params, needs_refresh, query_text（X-06：向量分支标记）
        list[tuple[int, str]],  # idx, query_text pairs to embed
    ]:
        """SEARCH 预编译（上游逐字结构 · **X-06：向量分支 SQL 不含距离表达式** ——
        评分移 Python 侧；四元组第 4 位 = 向量查询文本标记）。"""
        queries = []
        embedding_requests = []

        for idx, (_, op) in enumerate(search_ops):
            filter_params: list[Any] = []
            filter_conditions = []
            if op.filter:
                for key, value in op.filter.items():
                    _validate_filter_key(key)

                    if isinstance(value, dict):
                        for op_name, val in value.items():
                            condition, filter_params_ = self._get_filter_condition(
                                key, op_name, val
                            )
                            filter_conditions.append(condition)
                            filter_params.extend(filter_params_)
                    else:
                        if isinstance(value, str):
                            filter_conditions.append(
                                "json_extract(value, '$." + key + "') = ?"
                            )
                            filter_params.append(value)
                        elif value is None:
                            filter_conditions.append(
                                "json_extract(value, '$." + key + "') IS NULL"
                            )
                        elif isinstance(value, bool):
                            filter_conditions.append(
                                "json_extract(value, '$."
                                + key
                                + "') = "
                                + ("1" if value else "0")
                            )
                        elif isinstance(value, (int, float)):
                            filter_conditions.append(
                                "json_extract(value, '$." + key + "') = ?"
                            )
                            filter_params.append(float(value))
                        else:
                            filter_conditions.append(
                                "json_extract(value, '$." + key + "') = ?"
                            )
                            # X-05：紧凑 JSON 文本对位上游紧凑输出
                            filter_params.append(_json_dumps_compact(value))

            # 向量检索分支（X-06：SQL 只取候选 + BLOB · 评分在 Python 侧）
            if op.query and self.index_config:
                embedding_requests.append((idx, op.query))

                filter_str = (
                    ""
                    if not filter_conditions
                    else " AND " + " AND ".join(filter_conditions)
                )
                if op.namespace_prefix:
                    ns_condition, ns_args_tuple = _namespace_prefix_condition(
                        op.namespace_prefix, column="s.prefix"
                    )
                    prefix_filter_str = f"WHERE {ns_condition} {filter_str} "
                    ns_args: Sequence = ns_args_tuple
                else:
                    ns_args = ()
                    if filter_str:
                        prefix_filter_str = f"WHERE {filter_str[5:]} "
                    else:
                        prefix_filter_str = ""

                # X-06：候选取数 SQL（上游 scored CTE 的「取数部分」——
                # 距离表达式 / ORDER / LIMIT 移 Python 侧同构复刻）
                base_query = f"""
                    SELECT s.prefix, s.key, s.value, s.created_at, s.updated_at,
                        s.expires_at, s.ttl_minutes, sv.embedding
                    FROM store s
                    JOIN store_vectors sv ON s.prefix = sv.prefix AND s.key = sv.key
                    {prefix_filter_str}
                    """
                params: list[Any] = list(ns_args) + list(filter_params)
            else:
                ns_condition, ns_args_tuple = _namespace_prefix_condition(
                    op.namespace_prefix
                )
                base_query = f"""
                    SELECT prefix, key, value, created_at, updated_at, expires_at, ttl_minutes, NULL as score
                    FROM store
                    WHERE {ns_condition}
                """
                params = list(ns_args_tuple)

                if filter_conditions:
                    params.extend(filter_params)
                    base_query += " AND " + " AND ".join(filter_conditions)

                base_query += " ORDER BY updated_at DESC"
                base_query += " LIMIT ? OFFSET ?"
                params.extend([op.limit, op.offset])

                logger.debug(f"Search query: {base_query}")
                logger.debug(f"Search params: {params}")

            needs_ttl_refresh = bool(
                op.refresh_ttl
                and self.ttl_config
                and self.ttl_config.get("refresh_on_read", False)
            )

            queries.append(
                (base_query, params, needs_ttl_refresh, op.query if op.query and self.index_config else None)
            )

        return queries, embedding_requests

    def _get_batch_list_namespaces_queries(
        self,
        list_ops: Sequence[tuple[int, ListNamespacesOp]],
    ) -> list[tuple[str, Sequence]]:
        """LIST 预编译（上游逐字 · 无通配 prefix 走索引路径 · 用户函数仅通配/后缀）。"""
        queries: list[tuple[str, Sequence]] = []

        for _, op in list_ops:
            where_clauses: list[str] = []
            params: list[Any] = []

            if op.match_conditions:
                for cond in op.match_conditions:
                    if cond.match_type in ("prefix", "suffix"):
                        if not cond.path:
                            continue
                        if cond.match_type == "prefix" and "*" not in cond.path:
                            condition, args = _namespace_prefix_condition(
                                tuple(cond.path)
                            )
                            where_clauses.append(condition)
                            params.extend(args)
                        else:
                            where_clauses.append(f"{NS_MATCH_FUNCTION}(prefix, ?) = 1")
                            params.append(
                                _namespace_match_pattern(cond.path, cond.match_type)
                            )
                    else:
                        logger.warning(
                            "Unknown match_type in list_namespaces: %s", cond.match_type
                        )

            where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

            if op.max_depth is not None:
                query = f"""
                    WITH RECURSIVE split(original, truncated, remainder, depth) AS (
                        SELECT
                            prefix          AS original,
                            ''              AS truncated,
                            prefix          AS remainder,
                            0               AS depth
                        FROM (SELECT DISTINCT prefix FROM store {where_sql})

                        UNION ALL

                        SELECT
                            original,
                            CASE
                                WHEN depth = 0
                                    THEN substr(remainder,
                                                1,
                                                CASE
                                                    WHEN instr(remainder, '.') > 0
                                                        THEN instr(remainder, '.') - 1
                                                    ELSE length(remainder)
                                                END)
                                ELSE
                                    truncated || '.' ||
                                    substr(remainder,
                                        1,
                                        CASE
                                            WHEN instr(remainder, '.') > 0
                                                THEN instr(remainder, '.') - 1
                                            ELSE length(remainder)
                                        END)
                            END                              AS truncated,
                            CASE
                                WHEN instr(remainder, '.') > 0
                                    THEN substr(remainder, instr(remainder, '.') + 1)
                                ELSE ''
                            END                              AS remainder,
                            depth + 1                       AS depth
                        FROM split
                        WHERE remainder <> ''
                            AND depth < ?
                    )
                    SELECT DISTINCT truncated AS prefix
                    FROM split
                    WHERE depth = ? OR remainder = ''
                    ORDER BY prefix
                    LIMIT ? OFFSET ?
                """
                params.extend([op.max_depth, op.max_depth, op.limit, op.offset])

            else:
                query = f"""
                    SELECT DISTINCT prefix
                    FROM store
                    {where_sql}
                    ORDER BY prefix
                    LIMIT ? OFFSET ?
                """
                params.extend([op.limit, op.offset])

            queries.append((query, tuple(params)))

        return queries

    def _get_filter_condition(self, key: str, op: str, value: Any) -> tuple[str, list]:
        """filter 操作符条件（上游逐字 · X-05：复杂值文本 = 紧凑 JSON）。"""
        _validate_filter_key(key)

        if op == "$eq":
            if isinstance(value, str):
                return f"json_extract(value, '$.{key}') = ?", [value]
            elif value is None:
                return f"json_extract(value, '$.{key}') IS NULL", []
            elif isinstance(value, bool):
                return f"json_extract(value, '$.{key}') = {1 if value else 0}", []
            elif isinstance(value, (int, float)):
                return f"json_extract(value, '$.{key}') = ?", [float(value)]
            else:
                return f"json_extract(value, '$.{key}') = ?", [
                    _json_dumps_compact(value)
                ]
        elif op == "$gt":
            if isinstance(value, (int, float)):
                return f"CAST(json_extract(value, '$.{key}') AS REAL) > ?", [
                    float(value)
                ]
            elif isinstance(value, str):
                return f"json_extract(value, '$.{key}') > ?", [value]
            else:
                return f"json_extract(value, '$.{key}') > ?", [_json_dumps_compact(value)]
        elif op == "$gte":
            if isinstance(value, (int, float)):
                return f"CAST(json_extract(value, '$.{key}') AS REAL) >= ?", [
                    float(value)
                ]
            elif isinstance(value, str):
                return f"json_extract(value, '$.{key}') >= ?", [value]
            else:
                return f"json_extract(value, '$.{key}') >= ?", [_json_dumps_compact(value)]
        elif op == "$lt":
            if isinstance(value, (int, float)):
                return f"CAST(json_extract(value, '$.{key}') AS REAL) < ?", [
                    float(value)
                ]
            elif isinstance(value, str):
                return f"json_extract(value, '$.{key}') < ?", [value]
            else:
                return f"json_extract(value, '$.{key}') < ?", [_json_dumps_compact(value)]
        elif op == "$lte":
            if isinstance(value, (int, float)):
                return f"CAST(json_extract(value, '$.{key}') AS REAL) <= ?", [
                    float(value)
                ]
            elif isinstance(value, str):
                return f"json_extract(value, '$.{key}') <= ?", [value]
            else:
                return f"json_extract(value, '$.{key}') <= ?", [_json_dumps_compact(value)]
        elif op == "$ne":
            if isinstance(value, str):
                return f"json_extract(value, '$.{key}') != ?", [value]
            elif value is None:
                return f"json_extract(value, '$.{key}') IS NOT NULL", []
            elif isinstance(value, bool):
                return f"json_extract(value, '$.{key}') != {1 if value else 0}", []
            elif isinstance(value, (int, float)):
                return f"json_extract(value, '$.{key}') != ?", [float(value)]
            else:
                return f"json_extract(value, '$.{key}') != ?", [_json_dumps_compact(value)]
        else:
            raise ValueError(f"Unsupported operator: {op}")

    # ── B30F1 增量（2026-12-18 · async 六法 · asyncio.to_thread 薄包装 · IC-1）──

    async def abatch(self, ops: Iterable[Op]) -> list[Result]:
        return await asyncio.to_thread(self.batch, ops)

    async def aget(
        self,
        namespace: tuple[str, ...],
        key: str,
        *,
        refresh_ttl: bool | None = None,
    ) -> Item | None:
        return await asyncio.to_thread(
            lambda: self.get(namespace, key, refresh_ttl=refresh_ttl)
        )

    async def asearch(
        self,
        namespace_prefix: tuple[str, ...],
        /,
        *,
        query: str | None = None,
        filter: dict[str, Any] | None = None,
        limit: int = 10,
        offset: int = 0,
        refresh_ttl: bool | None = None,
    ) -> list[SearchItem]:
        return await asyncio.to_thread(
            lambda: self.search(
                namespace_prefix,
                query=query,
                filter=filter,
                limit=limit,
                offset=offset,
                refresh_ttl=refresh_ttl,
            )
        )

    async def aput(
        self,
        namespace: tuple[str, ...],
        key: str,
        value: dict[str, Any],
        index: "Literal[False] | list[str] | None" = None,
        *,
        ttl: float | None = None,
    ) -> None:
        return await asyncio.to_thread(
            lambda: self.put(namespace, key, value, index, ttl=ttl)
        )

    async def adelete(self, namespace: tuple[str, ...], key: str) -> None:
        return await asyncio.to_thread(self.delete, namespace, key)

    async def alist_namespaces(
        self,
        *,
        prefix: tuple[str, ...] | None = None,
        suffix: tuple[str, ...] | None = None,
        max_depth: int | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[tuple[str, ...]]:
        return await asyncio.to_thread(
            lambda: self.list_namespaces(
                prefix=prefix,
                suffix=suffix,
                max_depth=max_depth,
                limit=limit,
                offset=offset,
            )
        )


def _ensure_index_config(
    index_config: SqliteIndexConfig,
) -> tuple[Any, SqliteIndexConfig]:
    """索引配置归一（上游 ``:1484-1512`` · **怪癖照抄：读 ``text_fields`` 键**
    —— 文档键 ``fields`` 被静默忽略 · X-01：鸭子 embedding 直存）。"""
    index_config = index_config.copy()
    tokenized: list[tuple[str, Literal["$"] | list[str]]] = []
    tot = 0
    text_fields = index_config.get("text_fields") or ["$"]
    if isinstance(text_fields, str):
        text_fields = [text_fields]
    if not isinstance(text_fields, list):
        raise ValueError(f"Text fields must be a list or a string. Got {text_fields}")
    for p in text_fields:
        if p == "$":
            tokenized.append((p, "$"))
            tot += 1
        else:
            toks = tokenize_path(p)
            tokenized.append((p, toks))
            tot += len(toks)
    index_config["__tokenized_fields"] = tokenized
    index_config["__estimated_num_vectors"] = tot
    # X-01：鸭子直存（上游 ensure_embeddings · embed 缺失 ⇒ ValueError 同款文案）
    embeddings = index_config.get("embed")
    if embeddings is None:
        raise ValueError("embed must be provided")
    return embeddings, index_config
