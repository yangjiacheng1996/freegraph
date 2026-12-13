# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B31F1 · US6 红测试（T041）—— `SqliteStore` 持久化（发起者 2026-12-13 裁决 B）。

判据：spec 增量节 US6 四场景 + SC-010…SC-012 · C-8…C-11 · X-05/X-06 ·
tasks T041 九项（①构造 ②迁移幂等 ③六方法链 ④TTL 双语义 ⑤sweeper ⑥跨实例持久
⑦向量面 ⑧json 边界 ⑨SQL 函数注册名）。
"""

from __future__ import annotations

import json
import sqlite3
import tempfile
import time
from pathlib import Path

import pytest

from freegraph.persistence import InMemoryStore, SqliteStore


def _fake_embed(texts: list[str]) -> list[list[float]]:
    return [[float(len(t)), 1.0] for t in texts]


@pytest.fixture
def mem_store() -> SqliteStore:
    conn = sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
    store = SqliteStore(conn)
    store.setup()
    yield store
    conn.close()


class TestConstruction:
    """① 构造 + from_conn_string（C-8 · 上游 :855-863 / :1012-1039 对位）。"""

    def test_from_conn_string_contextmanager(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "agent.db")
            with SqliteStore.from_conn_string(path) as store:
                store.setup()
                store.put(("t",), "k", {"v": 1})
                assert store.get(("t",), "k").value == {"v": 1}
            # finally close ⇒ 关闭后连接不可用
            with pytest.raises(sqlite3.ProgrammingError):
                store.conn.execute("SELECT 1")

    def test_from_conn_string_with_index(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "idx.db")
            with SqliteStore.from_conn_string(
                path, index={"embed": _fake_embed, "text_fields": ["text"]}
            ) as store:
                store.setup()
                store.put(("q",), "a", {"text": "hello"})
                ranked = store.search(("q",), query="hello", limit=10)
                assert ranked and ranked[0].score is not None

    def test_init_without_embed_raises(self) -> None:
        """上游 ``ensure_embeddings(None)`` 抛 ``ValueError("embed must be provided")``
        ⇒ 同款（:1493 `_ensure_index_config` 对位）。"""
        conn = sqlite3.connect(":memory:")
        with pytest.raises(ValueError, match="embed must be provided"):
            SqliteStore(conn, index={"dims": 2})
        conn.close()

    def test_supports_ttl_true(self) -> None:
        """`supports_ttl = True`（上游 :278/:853 · 与 InMemoryStore 分叉 = 各对其上游）。"""
        assert SqliteStore.supports_ttl is True
        assert InMemoryStore.supports_ttl is False


class TestSetupIdempotency:
    """② setup() 迁移幂等（D-19 · 上游 :1060-1127 对位）。"""

    def test_double_setup_is_idempotent(self, mem_store: SqliteStore) -> None:
        mem_store.setup()  # 第二次（is_setup 守卫 + 账本）
        assert mem_store.is_setup is True
        mem_store.put(("t",), "k", {"v": 1})
        assert mem_store.get(("t",), "k").value == {"v": 1}
        # 账本行数 = 迁移数（无重复）
        n = mem_store.conn.execute(
            "SELECT COUNT(*) FROM store_migrations"
        ).fetchone()[0]
        assert n == len(SqliteStore.MIGRATIONS)

    def test_reopen_same_db_file(self) -> None:
        """⑥ 跨实例持久：写 → 关 → 重开同文件读（D-16 同款单测面）。"""
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "persist.db")
            with SqliteStore.from_conn_string(path) as s1:
                s1.setup()
                s1.put(("mem",), "u1", {"name": "x"})
            with SqliteStore.from_conn_string(path) as s2:
                s2.setup()
                assert s2.get(("mem",), "u1").value == {"name": "x"}


class TestSixMethods:
    """③ 六方法 SQL 链（同 D-01 脚本 · C-1 语义对位）。"""

    def test_six_method_chain(self, mem_store: SqliteStore) -> None:
        s = mem_store
        s.put(("docs",), "k1", {"v": 1})
        item = s.get(("docs",), "k1")
        assert item.value == {"v": 1} and item.key == "k1"
        assert item.namespace == ("docs",)
        s.put(("docs", "sub"), "k2", {"v": 2})
        hits = s.search(("docs",), limit=10, offset=0)
        assert len(hits) == 2
        ns = s.list_namespaces()
        assert ("docs",) in ns and ("docs", "sub") in ns
        s.delete(("docs",), "k1")
        assert s.get(("docs",), "k1") is None

    def test_updated_at_desc_order(self, mem_store: SqliteStore) -> None:
        """SqliteStore 缺省 search 序 = ``updated_at DESC``（跨 store 怪癖差异 ·
        stores.md:93 对位 · 与 InMemoryStore 插入序不同 —— 各对其上游）。

        ⚠️ ``CURRENT_TIMESTAMP`` 秒级精度 ⇒ 同秒并列序未定义（上游同款怪癖）⇒
        两次 put 间隔 > 1s 保证时间戳可辨。
        """
        s = mem_store
        s.put(("o",), "old", {"v": 1})
        time.sleep(1.1)
        s.put(("o",), "new", {"v": 2})
        hits = s.search(("o",), limit=10)
        assert [h.key for h in hits] == ["new", "old"]

    def test_c20_protocol_satisfied(self, mem_store: SqliteStore) -> None:
        from freegraph.contracts import Store

        assert isinstance(mem_store, Store)


class TestTTLDualSemantics:
    """④ TTL 双语义并存（SC-011 · B1 裁决 · C-9）。"""

    def test_sqlite_ttl_no_raise_and_sweep(self, mem_store: SqliteStore) -> None:
        s = mem_store
        s.put(("t",), "k", {"v": 1}, ttl=0.01)  # 不抛（supports_ttl=True）
        assert s.get(("t",), "k") is not None  # swept 前仍可读
        # ⚠️ 上游怪癖照抄：expires_at 带小数秒 + 时区后缀 ⇒ 与 CURRENT_TIMESTAMP
        # （整秒）的字典序比较在**秒边界**生效 ⇒ 循环等待至 swept（deadline 5s）
        deadline = time.time() + 5.0
        swept = 0
        while time.time() < deadline:
            swept = s.sweep_ttl()
            if swept >= 1:
                break
            time.sleep(0.2)
        assert swept >= 1  # sweep 生效 ⇒ 删除
        assert s.get(("t",), "k") is None

    def test_inmemory_ttl_still_raises(self) -> None:
        """InMemoryStore 同操作仍抛（守卫不回退 · 两套语义并存）。"""
        with pytest.raises(NotImplementedError):
            InMemoryStore().put(("t",), "k", {"v": 1}, ttl=5)

    def test_sweeper_start_stop(self, mem_store: SqliteStore) -> None:
        """⑤ sweeper 启停（KR-11 时序容差 · 上游 :1145-1234 对位）。"""
        s = mem_store
        s.ttl_config = {"sweep_interval_minutes": 0.01}  # ~0.6s（测试加速）
        s.put(("t",), "k", {"v": 1}, ttl=0.01)
        fut = s.start_ttl_sweeper()
        deadline = time.time() + 5.0
        while time.time() < deadline and s.get(("t",), "k") is not None:
            time.sleep(0.1)
        assert s.get(("t",), "k") is None  # sweeper 自动删除
        assert s.stop_ttl_sweeper(timeout=2.0) is True


class TestVectorSurface:
    """⑦ 纯 Python 向量面（A2 · X-06 · C-10）。"""

    def test_duck_embedding_ranking(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "v.db")
            with SqliteStore.from_conn_string(
                path, index={"embed": _fake_embed, "text_fields": ["text"]}
            ) as s:
                s.setup()
                s.put(("q",), "a", {"text": "hello"})
                s.put(("q",), "b", {"text": "hello world"})
                ranked = s.search(("q",), query="hello", limit=10)
                assert ranked[0].key == "a"
                assert ranked[0].score is not None

    def test_text_fields_quirk_fields_ignored(self) -> None:
        """上游怪癖照抄：``_ensure_index_config`` 读 ``text_fields``（:1493）——
        传 ``fields``（文档示例键）被**静默忽略** ⇒ 回落整条 ``"$"``。"""
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "q.db")
            with SqliteStore.from_conn_string(
                path, index={"embed": _fake_embed, "fields": ["text"]}
            ) as s:
                s.setup()
                # fields 被忽略 ⇒ 整条 JSON 嵌入 ⇒ 向量维度按整条文本
                s.put(("q",), "a", {"text": "hello"})
                ranked = s.search(("q",), query="hello", limit=10)
                assert len(ranked) == 1  # 仍可检索（整条向量）

    def test_query_without_index_raises_x04(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "x.db")
            with SqliteStore.from_conn_string(path) as s:
                s.setup()
                s.put(("q",), "a", {"text": "hello"})
                with pytest.raises(ValueError, match="requires a store configured"):
                    s.search(("q",), query="hello")

    def test_distance_type_three_values(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "d.db")
            for dt in ("cosine", "l2", "inner_product"):
                with SqliteStore.from_conn_string(
                    path,
                    index={
                        "embed": _fake_embed,
                        "text_fields": ["text"],
                        "distance_type": dt,
                    },
                ) as s:
                    s.setup()
                    s.put((dt,), "a", {"text": "hello"})
                    s.put((dt,), "b", {"text": "hello world"})
                    ranked = s.search((dt,), query="hello", limit=10)
                    assert len(ranked) == 2


class TestJsonBoundary:
    """⑧ json 边界（X-05 · D-17 承载 · 文案不断言）。"""

    def test_non_serializable_raises_type_error(self, mem_store: SqliteStore) -> None:
        with pytest.raises(TypeError):
            mem_store.put(("t",), "k", {"obj": object()})

    def test_roundtrip_equivalence(self, mem_store: SqliteStore) -> None:
        """JSON 往返：dict 值 round-trip 相等（serde 边界）。"""
        mem_store.put(("t",), "k", {"n": 1, "s": "x", "l": [1, 2]})
        assert mem_store.get(("t",), "k").value == {"n": 1, "s": "x", "l": [1, 2]}


class TestTrademarkGuard:
    """⑨ SQL 函数注册名 = ``_freegraph_namespace_match``（P-29 · 宪法 IX）。"""

    def test_registered_function_name(self, mem_store: SqliteStore) -> None:
        # 用户函数注册于连接 ⇒ 经 prefix 匹配路径验证其工作
        mem_store.put(("a", "v1"), "k", {"v": 1})
        mem_store.put(("a", "v2"), "k", {"v": 1})
        hits = mem_store.batch(
            [
                __import__(
                    "freegraph.contracts", fromlist=["ListNamespacesOp", "MatchCondition"]
                ).ListNamespacesOp(
                    match_conditions=(
                        __import__(
                            "freegraph.contracts", fromlist=["MatchCondition"]
                        ).MatchCondition("prefix", ("a", "*")),
                    )
                )
            ]
        )[0]
        assert hits == [("a", "v1"), ("a", "v2")]

    def test_no_langgraph_literal_in_source(self) -> None:
        """KR-12：persistence/sqlite_store.py 全文无上游包名字面量（B14F1 X-09 门禁）。

        ⚠️ 落点注记（拆分而不删）：tasks/plan 原写 ``persistence/sqlite.py`` ——
        该路径已被 B15F1 ``SqliteSaver`` 占用 ⇒ 实际落点 = ``sqlite_store.py``
        （实施轮登记 · 见 tasks.md T042 注记）。
        """
        src = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "freegraph"
            / "persistence"
            / "sqlite_store.py"
        ).read_text(encoding="utf-8")
        for banned in ("langgraph", "langchain", "langsmith", "orjson", "sqlite_vec"):
            assert banned not in src, f"banned literal in sqlite_store.py: {banned}"
