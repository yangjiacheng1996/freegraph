# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B31F1 · US3 测试（T018）—— store 六方法直接读写语义。

判据：spec US3 五场景 · SC-001 邻接 · C-1/C-5/C-7 · 上游母版语义
（search 插入序 Q-6 / filter 操作符族 / list_namespaces sorted / batch 折叠 /
put value 不校验 / delete 静默）。

⚠️ TDD 记录：L2 引擎（T011 + search/list/batch 链环）先于本测试落地
（Foundational 务实序的延续）—— 本测试落地即绿；红→绿纪律在 US1（T010）
已严格执行，此处为验证性承载。
"""

from __future__ import annotations

import pytest

from freegraph.contracts import (
    GetOp,
    InvalidNamespaceError,
    ListNamespacesOp,
    MatchCondition,
    PutOp,
    SearchOp,
    Store,
)
from freegraph.persistence import InMemoryStore


class TestSearchSemantics:
    """search：前缀 / 顺序（插入序）/ filter 操作符族 / limit / offset。"""

    def test_prefix_isolation(self) -> None:
        s = InMemoryStore()
        s.put(("docs", "a"), "k1", {"v": 1})
        s.put(("docs", "b"), "k2", {"v": 2})
        s.put(("other",), "k3", {"v": 3})
        hits = s.search(("docs",), limit=10, offset=0)
        assert len(hits) == 2
        assert {h.namespace for h in hits} == {("docs", "a"), ("docs", "b")}

    def test_default_order_is_insertion_order(self) -> None:
        """缺省序 = namespace 插入序 × key 插入序（Q-6 · D-04 判词来源）。"""
        s = InMemoryStore()
        s.put(("z",), "k1", {"v": 1})
        s.put(("a",), "k2", {"v": 2})
        s.put(("a",), "k0", {"v": 0})
        hits = s.search((), limit=10)
        assert [(h.namespace, h.key) for h in hits] == [
            (("z",), "k1"),
            (("a",), "k2"),
            (("a",), "k0"),
        ]

    def test_filter_exact_and_operators(self) -> None:
        s = InMemoryStore()
        s.put(("f",), "a", {"score": 5, "status": "active"})
        s.put(("f",), "b", {"score": 1, "status": "draft"})
        assert len(s.search(("f",), filter={"status": "active"})) == 1
        assert len(s.search(("f",), filter={"score": {"$gt": 4}})) == 1
        assert len(s.search(("f",), filter={"score": {"$gte": 5}})) == 1
        assert len(s.search(("f",), filter={"score": {"$lt": 5}})) == 1
        assert len(s.search(("f",), filter={"score": {"$lte": 5}})) == 2
        assert len(s.search(("f",), filter={"score": {"$eq": 1}})) == 1
        assert len(s.search(("f",), filter={"score": {"$ne": 1}})) == 1

    def test_unknown_filter_operator_raises(self) -> None:
        s = InMemoryStore()
        s.put(("f",), "a", {"score": 5})
        with pytest.raises(ValueError, match="Unsupported operator"):
            s.search(("f",), filter={"score": {"$bogus": 1}})

    def test_limit_offset_pagination(self) -> None:
        s = InMemoryStore()
        for i in range(5):
            s.put(("p",), f"k{i}", {"v": i})
        page = s.search(("p",), limit=2, offset=2)
        assert len(page) == 2
        assert all(h.score is None for h in page)  # 无 query ⇒ score None


class TestListNamespaces:
    """list_namespaces：sorted 字典序 / max_depth set 去重 / prefix / suffix / 通配。"""

    def test_sorted_and_prefix(self) -> None:
        s = InMemoryStore()
        s.put(("docs", "b"), "k", {"v": 1})
        s.put(("docs", "a"), "k", {"v": 1})
        s.put(("other",), "k", {"v": 1})
        assert s.list_namespaces() == [("docs", "a"), ("docs", "b"), ("other",)]
        assert s.list_namespaces(prefix=("docs",)) == [("docs", "a"), ("docs", "b")]

    def test_max_depth_set_dedup(self) -> None:
        s = InMemoryStore()
        s.put(("x", "y", "z"), "k", {"v": 1})
        s.put(("x", "y", "w"), "k", {"v": 1})
        assert s.list_namespaces(max_depth=2) == [("x", "y")]

    def test_suffix_and_wildcard_via_batch(self) -> None:
        s = InMemoryStore()
        s.put(("a", "v1"), "k", {"v": 1})
        s.put(("a", "v2"), "k", {"v": 1})
        hits = s.batch(
            [ListNamespacesOp(match_conditions=(MatchCondition("suffix", ("v1",)),))]
        )[0]
        assert hits == [("a", "v1")]
        hits2 = s.batch(
            [ListNamespacesOp(match_conditions=(MatchCondition("prefix", ("a", "*")),))]
        )[0]
        assert hits2 == [("a", "v1"), ("a", "v2")]


class TestBatchSemantics:
    """batch：逐位 results / PutOp 折叠 / 未知 op ValueError（订正 ① · Q-13）。"""

    def test_positional_results_and_put_collapse(self) -> None:
        s = InMemoryStore()
        s.put(("b",), "pre", {"v": 0})  # 批前已存在的键
        results = s.batch(
            [
                PutOp(("b",), "x", {"v": 9}),  # 结果位 None
                PutOp(("b",), "x", {"v": 10}),  # 同 (ns,key) 折叠：后者覆盖
                GetOp(("b",), "x"),  # 逐位结果 —— ⚠️ get 看到**批前**状态
                # （_prepare_ops 先于 _apply_put_ops · 上游同款 memory:206-218）
                # ⇒ x 批前不存在 ⇒ None
                GetOp(("b",), "pre"),  # 批前已存在 ⇒ 取到批前值
                SearchOp(("b",), limit=5),  # 逐位结果（list[SearchItem]）
                ListNamespacesOp(limit=10),  # 逐位结果（list[tuple]）
            ]
        )
        assert results[0] is None
        assert results[1] is None
        assert results[2] is None  # 批前状态：x 不存在（上游同款语义）
        assert results[3].value == {"v": 0}  # 批前值（put 未生效于本批 get）
        assert isinstance(results[4], list)
        assert isinstance(results[5], list)
        # 批后落盘：折叠后者覆盖
        assert s.get(("b",), "x").value == {"v": 10}

    def test_unknown_op_raises(self) -> None:
        s = InMemoryStore()
        with pytest.raises(ValueError, match="Unknown operation type"):
            s.batch(["not-an-op"])  # type: ignore[list-item]

    def test_c20_protocol_satisfied(self) -> None:
        """FR-001 双向兼容：``isinstance(InMemoryStore(), Store)`` True。"""
        assert isinstance(InMemoryStore(), Store)


class TestQuirkGuards:
    """怪癖三条守卫（MUST NOT「修正」）：put value 不校验 / delete 静默 / 未命中 None。"""

    def test_put_value_not_validated(self) -> None:
        """上游实测接受任意对象值 / 非 dict（2026-12-13 · clarify 实测）。"""
        s = InMemoryStore()
        s.put(("t",), "k1", {"obj": object()})  # 非 JSON 可序列化值
        assert s.get(("t",), "k1") is not None
        s.put(("t",), "k2", "bare-string")  # type: ignore[arg-type] —— 非 dict
        item = s.get(("t",), "k2")
        assert item is not None
        assert item.value == "bare-string"

    def test_delete_miss_silent_and_get_miss_none(self) -> None:
        s = InMemoryStore()
        assert s.get(("t",), "nope") is None
        s.delete(("t",), "nope")  # 静默
        s.put(("t",), "k", {"v": 1})
        s.delete(("t",), "k")
        assert s.get(("t",), "k") is None


class TestNamespaceValidationMatrix:
    """校验矩阵（Q-4 · D-08）：仅 put 校验 · 5 规则文案逐字。"""

    def test_put_validates_five_rules(self) -> None:
        s = InMemoryStore()
        cases = [
            ((), "Namespace cannot be empty."),
            (("a.b",), "cannot contain periods"),
            (("",), "cannot be empty strings"),
            ((1,), "must be strings"),  # type: ignore[arg-type]
            (("langgraph", "x"), 'cannot be "langgraph"'),
        ]
        for ns, fragment in cases:
            with pytest.raises(InvalidNamespaceError) as excinfo:
                s.put(ns, "k", {"v": 1})  # type: ignore[arg-type]
            assert fragment in str(excinfo.value), f"{ns!r}: {excinfo.value}"

    def test_other_methods_do_not_validate(self) -> None:
        """get / search / delete / list_namespaces / batch 直落不校验（上游同款）。

        ⚠️ defaultdict 副作用同款：``get((), "k")`` 会创建空 ``()`` 命名空间条目
        （上游 ``memory:381`` 同款）⇒ 各断言用**独立 store 实例**隔离观察面。
        """
        s1 = InMemoryStore()
        assert s1.get((), "k") is None  # 不抛（空 namespace 不校验）
        s2 = InMemoryStore()
        assert s2.search((), limit=1) == []  # 不抛
        s3 = InMemoryStore()
        s3.delete((), "k")  # 静默
        s4 = InMemoryStore()
        assert s4.list_namespaces() == []
        s5 = InMemoryStore()
        # batch 直落：GetOp 空 namespace 不抛
        assert s5.batch([GetOp((), "k")])[0] is None


class TestTTLGuard:
    """TTL 怪癖（P-11 · D-07）：supports_ttl=False · 文案逐字 · ttl=None 不抛。"""

    def test_put_ttl_raises_verbatim(self) -> None:
        s = InMemoryStore()
        with pytest.raises(NotImplementedError) as excinfo:
            s.put(("t",), "k", {"v": 1}, ttl=5)
        assert str(excinfo.value) == (
            "TTL is not supported by InMemoryStore. "
            "Use a store implementation that supports TTL or set ttl=None."
        )

    def test_ttl_none_and_default_do_not_raise(self) -> None:
        s = InMemoryStore()
        s.put(("t",), "k", {"v": 1})
        s.put(("t",), "k2", {"v": 2}, ttl=None)
        assert s.get(("t",), "k2") is not None

    def test_refresh_ttl_accepted_but_noop(self) -> None:
        s = InMemoryStore()
        s.put(("t",), "k", {"v": 1})
        assert s.get(("t",), "k", refresh_ttl=True) is not None
        assert s.search(("t",), refresh_ttl=False) is not None
