# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B31F1 · L1 契约层新符号红测试（T009 · G2 纪律：**仅 import `freegraph.contracts`**）。

判据：spec SC-006（命名 / 签名快照同款）· contracts/store-contract.md C-1/C-2 ·
上游母版 `langgraph/store/base/__init__.py`（1.2.11 · 2026-12-13 核实）。

⚠️ TDD 记录：L1 载体（T003/T004）先于本测试落地（Foundational 阶段的务实序）——
本测试落地即绿；**红→绿纪律在故事阶段严格执行**（T010/T015/T018/T022/T027/T041）。
"""

from __future__ import annotations

import inspect
from datetime import datetime, timezone
from typing import get_type_hints

import freegraph.contracts as contracts
from freegraph.contracts import (
    FreegraphError,
    GetOp,
    IndexConfig,
    InvalidNamespaceError,
    Item,
    ListNamespacesOp,
    MatchCondition,
    Op,
    PutOp,
    Result,
    SearchItem,
    SearchOp,
    Store,
)


class TestNewSymbolsExist:
    """新 11 符号存在性 + `__all__` 计数（38 → 49）。"""

    def test_all_eleven_symbols_exported(self) -> None:
        expected = {
            "Item",
            "SearchItem",
            "GetOp",
            "SearchOp",
            "PutOp",
            "ListNamespacesOp",
            "MatchCondition",
            "Op",
            "Result",
            "IndexConfig",
            "InvalidNamespaceError",
        }
        assert expected <= set(contracts.__all__)

    def test_contract_count_is_49(self) -> None:
        assert len(contracts.__all__) == 52  # 2026-12-18 B30F1：50 → 52


class TestItemShape:
    """`Item` 五字段 + `__slots__` + eq/hash/dict/repr（上游 :51-116 对位）。"""

    def test_slots_are_exactly_five(self) -> None:
        assert Item.__slots__ == (
            "value",
            "key",
            "namespace",
            "created_at",
            "updated_at",
        )

    def test_kwonly_construction_and_tuple_cast(self) -> None:
        now = datetime(2026, 12, 13, tzinfo=timezone.utc)
        item = Item(
            value={"v": 1},
            key="k",
            namespace=("docs", "a"),
            created_at=now,
            updated_at=now,
        )
        assert item.namespace == ("docs", "a")
        assert item.value == {"v": 1}

    def test_iso_string_deserialization_branch(self) -> None:
        item = Item(
            value={"v": 1},
            key="k",
            namespace=("d",),
            created_at="2026-12-13T00:00:00+00:00",
            updated_at="2026-12-13T00:00:01+00:00",
        )
        assert isinstance(item.created_at, datetime)
        assert item.updated_at > item.created_at

    def test_kwonly_enforced(self) -> None:
        try:
            Item({"v": 1}, "k", ("d",), datetime.now(), datetime.now())  # type: ignore[misc]
        except TypeError:
            return
        raise AssertionError("Item MUST be kw-only（上游 :67-75 对位）")

    def test_eq_and_hash(self) -> None:
        now = datetime(2026, 12, 13, tzinfo=timezone.utc)
        a = Item(value={"v": 1}, key="k", namespace=("d",), created_at=now, updated_at=now)
        b = Item(value={"v": 1}, key="k", namespace=("d",), created_at=now, updated_at=now)
        assert a == b
        assert hash(a) == hash(b)
        assert a != object()

    def test_dict_and_repr(self) -> None:
        now = datetime(2026, 12, 13, tzinfo=timezone.utc)
        item = Item(value={"v": 1}, key="k", namespace=("d",), created_at=now, updated_at=now)
        d = item.dict()
        assert d["namespace"] == ["d"]
        assert d["created_at"] == now.isoformat()
        assert repr(item).startswith("Item(")


class TestSearchItemShape:
    """`SearchItem` 位置签名 + score 槽（上游 :118-160 对位）。"""

    def test_positional_signature(self) -> None:
        params = list(inspect.signature(SearchItem.__init__).parameters)
        assert params == [
            "self",
            "namespace",
            "key",
            "value",
            "created_at",
            "updated_at",
            "score",
        ]

    def test_score_slot_and_dict(self) -> None:
        now = datetime(2026, 12, 13, tzinfo=timezone.utc)
        si = SearchItem(("d",), "k", {"v": 1}, now, now, 0.5)
        assert si.score == 0.5
        assert "score" in si.dict()
        assert SearchItem.__slots__ == ("score",)
        assert isinstance(si, Item)


class TestOpsSignatures:
    """ops 四元字段名 / 顺序 / 缺省逐字（SC-006 快照 · 上游 :157/:203/:368/:431）。"""

    def test_get_op(self) -> None:
        sig = inspect.signature(GetOp)
        assert list(sig.parameters) == ["namespace", "key", "refresh_ttl"]
        assert sig.parameters["refresh_ttl"].default is True

    def test_search_op(self) -> None:
        sig = inspect.signature(SearchOp)
        assert list(sig.parameters) == [
            "namespace_prefix",
            "filter",
            "limit",
            "offset",
            "query",
            "refresh_ttl",
        ]
        assert sig.parameters["limit"].default == 10
        assert sig.parameters["offset"].default == 0
        assert sig.parameters["query"].default is None
        assert sig.parameters["filter"].default is None
        assert sig.parameters["refresh_ttl"].default is True

    def test_put_op(self) -> None:
        sig = inspect.signature(PutOp)
        assert list(sig.parameters) == ["namespace", "key", "value", "index", "ttl"]
        # value 无缺省（research 遗留项 2 闭环 · inspect 对上游复核）
        assert sig.parameters["value"].default is inspect.Parameter.empty
        assert sig.parameters["index"].default is None
        assert sig.parameters["ttl"].default is None

    def test_list_namespaces_op(self) -> None:
        sig = inspect.signature(ListNamespacesOp)
        assert list(sig.parameters) == [
            "match_conditions",
            "max_depth",
            "limit",
            "offset",
        ]
        assert sig.parameters["limit"].default == 100
        assert sig.parameters["offset"].default == 0

    def test_match_condition(self) -> None:
        assert list(inspect.signature(MatchCondition).parameters) == [
            "match_type",
            "path",
        ]

    def test_op_result_unions(self) -> None:
        import typing

        op_args = set(typing.get_args(Op))
        assert op_args == {GetOp, SearchOp, PutOp, ListNamespacesOp}
        result_args = set(typing.get_args(Result))
        assert Item in result_args
        # SearchItem 经 list[SearchItem] 承载（联合成员 = Item / list 形态 / None）
        assert list[SearchItem] in result_args
        assert type(None) in result_args


class TestIndexConfig:
    """`IndexConfig` 键集 + 鸭子 embed（X-01）。"""

    def test_keys(self) -> None:
        assert set(IndexConfig.__annotations__) == {"dims", "embed", "fields"}

    def test_embed_is_duck_callable_annotation(self) -> None:
        hints = get_type_hints(IndexConfig)
        # 鸭子形态：Callable[[list[str]], list[list[float]]]（无 langchain 类型）
        assert "Callable" in str(hints["embed"])


class TestInvalidNamespaceError:
    """继承族逐字 `ValueError` · **不进** `FreegraphError` 家族（上游 :540）。"""

    def test_value_error_subclass(self) -> None:
        assert issubclass(InvalidNamespaceError, ValueError)

    def test_not_freegraph_error(self) -> None:
        assert not issubclass(InvalidNamespaceError, FreegraphError)


class TestC20ProtocolRefinement:
    """C20 `batch` 注解细化（FR-203 预授权）+ `runtime_checkable` 仍工作。"""

    def test_batch_annotations_refined(self) -> None:
        from collections.abc import Iterable

        hints = get_type_hints(Store.batch)
        # 类型别名经 get_type_hints 展开为联合 ⇒ 直接对象比较（更严）
        assert hints["ops"] == Iterable[Op]
        assert hints["return"] == list[Result]

    def test_runtime_checkable_still_works(self) -> None:
        class _FakeStore:
            def get(self, *a: object, **k: object) -> object: ...
            def search(self, *a: object, **k: object) -> object: ...
            def put(self, *a: object, **k: object) -> object: ...
            def delete(self, *a: object, **k: object) -> object: ...
            def list_namespaces(self, *a: object, **k: object) -> object: ...
            def batch(self, ops: object = (), *a: object, **k: object) -> object: ...
            # ── 2026-12-18 B30F1 async 六法（协议扩成员）──
            async def aget(self, *a, **k): ...
            async def asearch(self, *a, **k): ...
            async def aput(self, *a, **k): ...
            async def adelete(self, *a, **k): ...
            async def alist_namespaces(self, *a, **k): ...
            async def abatch(self, *a, **k): ...

        assert isinstance(_FakeStore(), Store)
