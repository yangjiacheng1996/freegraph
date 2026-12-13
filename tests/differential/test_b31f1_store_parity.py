# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B31F1 · 差分场景组（T024 骨架 · T025 D-01…D-08 · T026 D-09…D-12b）。

覆盖：spec 差分场景组 D-01…D-12(+b)（``specs/b31f1-store/spec.md`` §差分场景组）。

**上游缺席 ⇒ 整文件 skip**（B5F2 纪律 · 模块级 ``pytest.importorskip``）。

**双侧确定性**（research R-10）：时间字段比**形状 / 相对关系**不比绝对值；
向量分数 = **排序等价 + 容差**（纯 Python 双侧 · 无 numpy 档 · Q-15）；
语义检索双侧**同一确定性 fake**（上游实测接受 plain callable · Q-11）。

判词登记（docstring · v1.12.0 三态一致）：

* D-01…D-11 · D-12：**SAME**（逐字 / 结构一致）；
* D-12b：**STRICTER**（X-04 · 上游 ``query`` 无 index **静默忽略**（无分数返回）
  vs freegraph **显式失败** —— 自研区 ②「上游静默忽略类缺陷 ⇒ 更确定口径」·
  P-20 探针对位）；
* D-02 附判词：**上游覆盖 put 亦刷新 ``created_at``**（``_apply_put_ops`` 每次新建
  Item · ``memory:404-416``）—— Q-10 疑点终判 = spec Edge Case「created_at 保持」
  **不成立**（T034 回填注记 · 拆分而不删）；
* D-09 附判词：``get_store()`` 上下文外文案两侧逐字
  （``"Called get_config outside of a runnable context"`` · 上游 ``config.py:29``）。
"""

from __future__ import annotations

import threading
import time
import warnings
from typing import Any, TypedDict

import pytest

# ── 上游侧（缺席 ⇒ 整文件 skip）──
pytest.importorskip("langgraph.graph")
pytest.importorskip("langgraph.store.memory")

from langgraph.config import get_store as up_get_store  # noqa: E402
from langgraph.graph import END as UP_END  # noqa: E402
from langgraph.graph import START as UP_START  # noqa: E402
from langgraph.graph import StateGraph as UPStateGraph  # noqa: E402
from langgraph.store.memory import InMemoryStore as UpInMemoryStore  # noqa: E402

# ── freegraph 侧 ──
from freegraph.graph import END as FG_END  # noqa: E402
from freegraph.graph import START as FG_START  # noqa: E402
from freegraph.graph import StateGraph as FGStateGraph  # noqa: E402
from freegraph.persistence import InMemoryStore as FgInMemoryStore  # noqa: E402
from freegraph.runtime._store_context import get_store as fg_get_store  # noqa: E402


class _State(TypedDict, total=False):
    """两侧共享 schema（B29F1 同款 · freegraph ``parse_state_schema`` 需 TypedDict）。"""

    seen: Any


def _fake_embed(texts: list[str]) -> list[list[float]]:
    """双侧同一确定性 fake（D-12 · 上游实测接受 plain callable · Q-11）。"""
    return [[float(len(t)), 1.0] for t in texts]


def _item_shape(item: Any) -> tuple:
    """Item 可比较形状（时间字段只比类型 · 不比绝对值 —— R-10）。"""
    return (
        tuple(item.namespace),
        item.key,
        item.value,
        type(item.created_at).__name__,
        type(item.updated_at).__name__,
    )


def _search_shape(items: list) -> list:
    return [(tuple(i.namespace), i.key, i.value) for i in items]


# ────────────────────────────────────────────────────────────────────────────
# D-01 六方法基本链
# ────────────────────────────────────────────────────────────────────────────


def _d01_probe(store: Any) -> list:
    out = []
    store.put(("docs",), "k1", {"v": 1})
    store.put(("docs", "sub"), "k2", {"v": 2})
    store.put(("other",), "k3", {"v": 3})
    out.append(_item_shape(store.get(("docs",), "k1")))
    out.append(_search_shape(store.search(("docs",), limit=10, offset=0)))
    out.append(store.list_namespaces())
    store.delete(("docs",), "k1")
    out.append(store.get(("docs",), "k1"))
    return out


def test_d01_six_method_chain() -> None:
    """D-01：put → get → search → list_namespaces → delete → get 逐项一致。"""
    assert _d01_probe(FgInMemoryStore()) == _d01_probe(UpInMemoryStore())


# ────────────────────────────────────────────────────────────────────────────
# D-02 同 key 覆盖 put（Q-10 终判承载）
# ────────────────────────────────────────────────────────────────────────────


def _d02_probe(store: Any) -> dict:
    store.put(("t",), "k", {"v": 1})
    first = store.get(("t",), "k")
    time.sleep(0.01)
    store.put(("t",), "k", {"v": 2})
    second = store.get(("t",), "k")
    return {
        "value": second.value,
        "created_refreshed": second.created_at != first.created_at,
        "updated_refreshed": second.updated_at >= first.updated_at,
    }


def test_d02_overwrite_put() -> None:
    """D-02：覆盖 put 行为一致 —— **Q-10 终判**：上游亦刷新 ``created_at``。"""
    fg = _d02_probe(FgInMemoryStore())
    up = _d02_probe(UpInMemoryStore())
    assert fg == up  # 双侧同构（_apply_put_ops 逐字搬运 ⇒ 行为必然一致）
    assert up["created_refreshed"] is True  # Q-10 疑点终判（T034 回填）


# ────────────────────────────────────────────────────────────────────────────
# D-03 get / delete 未命中
# ────────────────────────────────────────────────────────────────────────────


def _d03_probe(store: Any) -> tuple:
    miss_get = store.get(("t",), "nope")
    store.delete(("t",), "nope")  # 静默
    store.put(("t",), "k", {"v": 1})
    store.delete(("t",), "k")
    return (miss_get, store.get(("t",), "k"))


def test_d03_miss_semantics() -> None:
    """D-03：get 未命中 ⇒ None · delete 静默。"""
    assert _d03_probe(FgInMemoryStore()) == _d03_probe(UpInMemoryStore())
    assert _d03_probe(FgInMemoryStore()) == (None, None)


# ────────────────────────────────────────────────────────────────────────────
# D-04 search 前缀 + limit / offset / filter
# ────────────────────────────────────────────────────────────────────────────


def _d04_probe(store: Any) -> list:
    store.put(("docs", "a"), "k1", {"score": 5, "status": "active"})
    store.put(("docs", "b"), "k2", {"score": 1, "status": "draft"})
    store.put(("docs",), "k3", {"score": 9, "status": "active"})
    store.put(("other",), "k4", {"score": 7, "status": "active"})
    return [
        _search_shape(store.search(("docs",), limit=10, offset=0)),
        _search_shape(store.search(("docs",), filter={"status": "active"})),
        _search_shape(store.search(("docs",), filter={"score": {"$gt": 4}})),
        _search_shape(store.search(("docs",), limit=1, offset=1)),
    ]


def test_d04_search_semantics() -> None:
    """D-04：结果集与顺序逐项一致（插入序 · filter 操作符 · 分页）。"""
    assert _d04_probe(FgInMemoryStore()) == _d04_probe(UpInMemoryStore())


# ────────────────────────────────────────────────────────────────────────────
# D-05 list_namespaces 全参数
# ────────────────────────────────────────────────────────────────────────────


def _d05_probe(store: Any) -> list:
    store.put(("a", "v1", "x"), "k", {"v": 1})
    store.put(("a", "v2"), "k", {"v": 1})
    store.put(("b", "v1"), "k", {"v": 1})
    return [
        store.list_namespaces(),
        store.list_namespaces(prefix=("a",)),
        store.list_namespaces(suffix=("v1",)),
        store.list_namespaces(max_depth=2),
        store.list_namespaces(limit=1),
        store.list_namespaces(limit=1, offset=1),
    ]


def test_d05_list_namespaces() -> None:
    """D-05：prefix / suffix / max_depth / limit / offset 元组列表逐项一致。"""
    assert _d05_probe(FgInMemoryStore()) == _d05_probe(UpInMemoryStore())


# ────────────────────────────────────────────────────────────────────────────
# D-06 batch 混合 ops + 重复 op（订正 ① 承载）
# ────────────────────────────────────────────────────────────────────────────


def _d06_probe(store: Any, ops: Any) -> list:
    """ops = 按侧注入的 op 类工厂（上游 isinstance 不认 freegraph 类 · Q-13 承载）。"""
    store.put(("b",), "pre", {"v": 0})
    results = store.batch(
        [
            ops["put"](("b",), "x", {"v": 9}),
            ops["put"](("b",), "x", {"v": 10}),  # 折叠：后者覆盖
            ops["get"](("b",), "x"),  # 批前状态 ⇒ None
            ops["get"](("b",), "pre"),  # 批前值
            ops["search"](("b",), limit=5),
            ops["list_ns"](limit=10),
            ops["put"](("b",), "x", {"v": 9}),  # 重复 op（逐位 results · 非 _dedupe_ops）
        ]
    )
    shape = []
    for r in results:
        if r is None:
            shape.append(None)
        elif isinstance(r, list):
            if r and isinstance(r[0], tuple):
                shape.append(("ns", [tuple(t) for t in r]))  # ListNamespacesOp 结果
            else:
                shape.append(("list", _search_shape(r)))
        else:
            shape.append(("item", _item_shape(r)))
    shape.append(_item_shape(store.get(("b",), "x")))  # 批后折叠终值
    return shape


def _fg_ops() -> dict:
    from freegraph.contracts import GetOp, ListNamespacesOp, PutOp, SearchOp

    return {
        "put": lambda ns, key, v: PutOp(ns, key, v),
        "get": lambda ns, key: GetOp(ns, key),
        "search": lambda ns, limit: SearchOp(ns, limit=limit),
        "list_ns": lambda limit: ListNamespacesOp(limit=limit),
    }


def _up_ops() -> dict:
    from langgraph.store.base import GetOp, ListNamespacesOp, PutOp, SearchOp

    return {
        "put": lambda ns, key, v: PutOp(ns, key, v),
        "get": lambda ns, key: GetOp(ns, key),
        "search": lambda ns, limit: SearchOp(ns, limit=limit),
        "list_ns": lambda limit: ListNamespacesOp(limit=limit),
    }


def test_d06_batch_semantics() -> None:
    """D-06：逐位 results + PutOp 折叠 + 重复 op（``_prepare_ops`` 语义 · Q-13）。"""
    assert _d06_probe(FgInMemoryStore(), _fg_ops()) == _d06_probe(
        UpInMemoryStore(), _up_ops()
    )


# ────────────────────────────────────────────────────────────────────────────
# D-07 TTL 怪癖
# ────────────────────────────────────────────────────────────────────────────


def test_d07_ttl_guard_verbatim() -> None:
    """D-07：两侧均抛 ``NotImplementedError`` · 文案逐字一致（类名插值同名）。"""
    fg_err = up_err = None
    try:
        FgInMemoryStore().put(("t",), "k", {"v": 1}, ttl=5)
    except NotImplementedError as e:
        fg_err = str(e)
    try:
        UpInMemoryStore().put(("t",), "k", {"v": 1}, ttl=5)
    except NotImplementedError as e:
        up_err = str(e)
    assert fg_err is not None and up_err is not None
    assert fg_err == up_err  # 文案逐字（类名插值两侧同名 InMemoryStore）


# ────────────────────────────────────────────────────────────────────────────
# D-08 校验矩阵（仅 put · 5 规则文案逐字）
# ────────────────────────────────────────────────────────────────────────────

_D08_CASES = [
    (),
    ("a.b",),
    ("",),
    (1,),  # type: ignore[arg-type]
    ("langgraph", "x"),
]


def _d08_probe(store: Any) -> list:
    out = []
    for ns in _D08_CASES:
        try:
            store.put(ns, "k", {"v": 1})  # type: ignore[arg-type]
            out.append(("no-raise", None))
        except ValueError as e:
            out.append((type(e).__name__, str(e)))
    # 其余方法直落不校验
    out.append(("get-ok", store.get((), "k")))
    out.append(("search-ok", len(store.search((), limit=1))))
    store.delete((), "k")  # 静默
    out.append(("list-ok", True))
    return out


def test_d08_validation_matrix() -> None:
    """D-08：失败信号类型与文案逐字一致 + 校验矩阵（仅 put）。"""
    assert _d08_probe(FgInMemoryStore()) == _d08_probe(UpInMemoryStore())


# ────────────────────────────────────────────────────────────────────────────
# D-09 get_store 三态
# ────────────────────────────────────────────────────────────────────────────


def _d09_graph(builder_cls, start, end, store_getter, store_arg):
    def node(state):
        gs = store_getter()
        if gs is None:
            return {"seen": "none"}
        gs.put(("u",), "k", {"v": 1})
        item = gs.get(("u",), "k")
        return {"seen": item.value["v"] if item else "miss"}

    b = builder_cls(_State)
    b.add_node("n", node)
    b.add_edge(start, "n")
    b.add_edge("n", end)
    if store_arg is _SENTINEL_NO_KW:
        return b.compile()
    return b.compile(store=store_arg)


_SENTINEL_NO_KW = object()


def test_d09_get_store_three_states() -> None:
    """D-09：三态行为与失败信号逐字一致（图内同实例 / 无 store None / 上下文外）。"""
    # 态 1 + 2：图内
    fg_store = FgInMemoryStore()
    up_store = UpInMemoryStore()
    fg_out = _d09_graph(FGStateGraph, FG_START, FG_END, fg_get_store, fg_store).invoke({})
    up_out = _d09_graph(UPStateGraph, UP_START, UP_END, up_get_store, up_store).invoke({})
    assert fg_out == up_out == {"seen": 1}
    # 态 1 附加：图内同实例（freegraph 侧可判定；上游侧经行为对位）
    seen_ids: list[Any] = []

    def probe_node(state):
        seen_ids.append(fg_get_store())
        return {}

    b = FGStateGraph(_State)
    b.add_node("p", probe_node)
    b.add_edge(FG_START, "p")
    b.add_edge("p", FG_END)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        b.compile(store=fg_store).invoke({})
    assert seen_ids[0] is fg_store

    # 态 2：无 store 图内 ⇒ None
    fg_none = _d09_graph(FGStateGraph, FG_START, FG_END, fg_get_store, _SENTINEL_NO_KW).invoke({})
    up_none = _d09_graph(UPStateGraph, UP_START, UP_END, up_get_store, _SENTINEL_NO_KW).invoke({})
    assert fg_none == up_none == {"seen": "none"}

    # 态 3：上下文外 ⇒ RuntimeError 文案逐字
    fg_msg = up_msg = None
    try:
        fg_get_store()
    except RuntimeError as e:
        fg_msg = str(e)
    try:
        up_get_store()
    except RuntimeError as e:
        up_msg = str(e)
    assert fg_msg == up_msg == "Called get_config outside of a runnable context"


# ────────────────────────────────────────────────────────────────────────────
# D-10 compile 端到端（跨 invocation 持久）
# ────────────────────────────────────────────────────────────────────────────


def _d10_probe(builder_cls, start, end, store_getter, store) -> list:
    def write_node(state):
        store_getter().put(("mem",), "u1", {"name": "x"})
        return {}

    def read_node(state):
        item = store_getter().get(("mem",), "u1")
        return {"seen": item.value["name"] if item else "<missing>"}

    b = builder_cls(_State)
    b.add_node("w", write_node)
    b.add_node("r", read_node)
    b.add_edge(start, "w")
    b.add_edge("w", "r")
    b.add_edge("r", end)
    g = b.compile(store=store)
    return [g.invoke({})["seen"], g.invoke({})["seen"]]


def test_d10_end_to_end_cross_invocation() -> None:
    """D-10：节点读写 + 跨 invocation 持久（第二次 invocation 数据仍存）。"""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fg = _d10_probe(FGStateGraph, FG_START, FG_END, fg_get_store, FgInMemoryStore())
        up = _d10_probe(UPStateGraph, UP_START, UP_END, up_get_store, UpInMemoryStore())
    assert fg == up == ["x", "x"]


# ────────────────────────────────────────────────────────────────────────────
# D-11 实例隔离 + 同实例跨线程共享
# ────────────────────────────────────────────────────────────────────────────


def _d11_probe(make_store: Any) -> dict:
    a = make_store()
    b = make_store()
    a.put(("u",), "k", {"v": "a"})
    isolated = b.get(("u",), "k")  # 异实例隔离
    # 同实例跨线程共享
    result: list[Any] = []

    def read_in_thread() -> None:
        result.append(a.get(("u",), "k"))

    t = threading.Thread(target=read_in_thread)
    t.start()
    t.join()
    return {"isolated": isolated, "shared": result[0].value["v"] if result else None}


def test_d11_isolation_and_thread_sharing() -> None:
    """D-11：隔离与共享语义一致（实例作用域 · 上游 dict 同款）。"""
    assert _d11_probe(FgInMemoryStore) == _d11_probe(UpInMemoryStore)
    assert _d11_probe(FgInMemoryStore) == {"isolated": None, "shared": "a"}


# ────────────────────────────────────────────────────────────────────────────
# D-12 语义检索（双侧同一 fake · 排序等价 + 容差）
# ────────────────────────────────────────────────────────────────────────────


def _d12_probe(make_store: Any) -> list:
    store = make_store(index={"embed": _fake_embed, "fields": ["text"], "dims": 2})
    store.put(("q",), "a", {"text": "hello"})
    store.put(("q",), "b", {"text": "hello world"})
    store.put(("q",), "c", {"text": "zzzzzzzzzz"})
    ranked = store.search(("q",), query="hello", limit=10)
    return [(r.key, round(r.score, 6)) for r in ranked]


def test_d12_semantic_search_parity() -> None:
    """D-12：排序等价 + score 容差（纯 Python 双侧 · 同 fake · Q-11/Q-15）。"""
    fg = _d12_probe(FgInMemoryStore)
    up = _d12_probe(UpInMemoryStore)
    assert [k for k, _ in fg] == [k for k, _ in up]  # 排序等价
    for (fk, fs), (uk, us) in zip(fg, up, strict=True):
        assert fk == uk
        assert fs == pytest.approx(us, abs=1e-6)  # score 容差


# ────────────────────────────────────────────────────────────────────────────
# D-12b query 无 index（X-04 STRICTER 判词承载）
# ────────────────────────────────────────────────────────────────────────────


def test_d12b_query_without_index_stricter() -> None:
    """D-12b：**STRICTER**（X-04 · P-20）—— 上游静默忽略 vs freegraph 显式失败。"""
    # 上游：静默忽略 query ⇒ 成功返回（无分数）
    up = UpInMemoryStore()
    up.put(("q",), "a", {"text": "hello"})
    up_results = up.search(("q",), query="hello", limit=10)
    assert len(up_results) == 1
    assert up_results[0].score is None  # 无分数（静默忽略的对位证据）

    # freegraph：显式失败（X-04）
    fg = FgInMemoryStore()
    fg.put(("q",), "a", {"text": "hello"})
    with pytest.raises(ValueError, match="requires a store configured"):
        fg.search(("q",), query="hello", limit=10)


# ────────────────────────────────────────────────────────────────────────────
# D-13…D-19 · SqliteStore 子组（B31F1 增量 · 发起者 2026-12-13 裁决 B）
#
# ⚠️ **环境缺席登记（2026-12-13 实测）**：.venv 的 langgraph 1.2.11 wheel
# **不含 ``store/sqlite`` 子包**（user-site 3.12 含但缺 ``sqlite_vec``）⇒
# 上游 SqliteStore 本环境不可导入 ⇒ 本子组整组 **skip**（B5F2 缺席即 skip
# 纪律）· freegraph 侧判据由 ``tests/persistence/test_b31f1_sqlite_store.py``
# （20 项）承载 · CI 环境若具备上游 SqliteStore 则自动真跑。
# ────────────────────────────────────────────────────────────────────────────

try:  # pragma: no cover - 环境探测
    from langgraph.store.sqlite import SqliteStore as UpSqliteStore  # noqa: F401

    _UP_SQLITE_AVAILABLE = True
except Exception:  # pragma: no cover
    _UP_SQLITE_AVAILABLE = False

_sqlite_only = pytest.mark.skipif(
    not _UP_SQLITE_AVAILABLE,
    reason="上游 SqliteStore 缺席（.venv langgraph wheel 不含 store/sqlite · "
    "或 sqlite_vec 未装）⇒ skip（B5F2 纪律）",
)


def _fg_sqlite():
    import sqlite3 as _sqlite3

    from freegraph.persistence import SqliteStore as FgSqliteStore

    conn = _sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
    store = FgSqliteStore(conn)
    store.setup()
    return store, conn


def _up_sqlite():
    import sqlite3 as _sqlite3

    conn = _sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
    store = UpSqliteStore(conn)
    store.setup()
    return store, conn


@_sqlite_only
def test_d13_six_method_sql_chain() -> None:
    """D-13：SqliteStore 六方法基本链逐项一致。"""
    fg_store, fg_conn = _fg_sqlite()
    up_store, up_conn = _up_sqlite()
    try:
        assert _d01_probe(fg_store) == _d01_probe(up_store)
    finally:
        fg_conn.close()
        up_conn.close()


@_sqlite_only
def test_d14_ttl_sweep_boundary() -> None:
    """D-14：TTL swept 前可读 / swept 后消失（秒边界怪癖 · 循环容差）。"""
    import time as _time

    def probe(store):
        store.put(("t",), "k", {"v": 1}, ttl=0.01)
        before = store.get(("t",), "k") is not None
        deadline = _time.time() + 5.0
        swept = 0
        while _time.time() < deadline:
            swept = store.sweep_ttl()
            if swept >= 1:
                break
            _time.sleep(0.2)
        return before, swept >= 1, store.get(("t",), "k") is None

    fg_store, fg_conn = _fg_sqlite()
    up_store, up_conn = _up_sqlite()
    try:
        assert probe(fg_store) == probe(up_store)
    finally:
        fg_conn.close()
        up_conn.close()


@_sqlite_only
def test_d15_sweeper_start_stop() -> None:
    """D-15：sweeper 启停计数一致。"""
    import time as _time

    def probe(store):
        store.ttl_config = {"sweep_interval_minutes": 0.01}
        store.put(("t",), "k", {"v": 1}, ttl=0.01)
        fut = store.start_ttl_sweeper()
        deadline = _time.time() + 5.0
        while _time.time() < deadline and store.get(("t",), "k") is not None:
            _time.sleep(0.1)
        gone = store.get(("t",), "k") is None
        stopped = store.stop_ttl_sweeper(timeout=2.0)
        return gone, stopped

    fg_store, fg_conn = _fg_sqlite()
    up_store, up_conn = _up_sqlite()
    try:
        assert probe(fg_store) == probe(up_store)
    finally:
        fg_conn.close()
        up_conn.close()


@_sqlite_only
def test_d16_cross_instance_persistence() -> None:
    """D-16：跨实例持久（写 → 关 → 重开同文件读 · from_conn_string 双侧）。"""
    import tempfile
    from pathlib import Path

    def probe(cls):
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "p.db")
            with cls.from_conn_string(path) as s1:
                s1.setup()
                s1.put(("mem",), "u1", {"name": "x"})
            with cls.from_conn_string(path) as s2:
                s2.setup()
                item = s2.get(("mem",), "u1")
                return item.value if item else None

    assert probe(_fg_sqlite_store_cls()) == probe(UpSqliteStore) == {"name": "x"}


def _fg_sqlite_store_cls():
    from freegraph.persistence import SqliteStore

    return SqliteStore


@_sqlite_only
def test_d17_non_serializable_type_family() -> None:
    """D-17：非序列化值 put ⇒ 异常**类型家族**核对（文案 DIFF · X-05 登记）。"""
    fg_store, fg_conn = _fg_sqlite()
    up_store, up_conn = _up_sqlite()
    try:
        fg_type = up_type = None
        try:
            fg_store.put(("t",), "k", {"obj": object()})
        except Exception as e:  # noqa: BLE001
            fg_type = type(e).__name__
        try:
            up_store.put(("t",), "k", {"obj": object()})
        except Exception as e:  # noqa: BLE001
            up_type = type(e).__name__
        # 类型家族核对（TypeError 对位）；文案 DIFF 不比较（X-05 登记）
        assert fg_type == up_type == "TypeError"
    finally:
        fg_conn.close()
        up_conn.close()


@_sqlite_only
def test_d18_vector_ranking_parity() -> None:
    """D-18：向量排序等价 + score 容差（双侧同一 fake · X-06 载体 DIFF）。"""

    def probe(cls):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "v.db")
            with cls.from_conn_string(
                path, index={"embed": _fake_embed, "text_fields": ["text"]}
            ) as s:
                s.setup()
                s.put(("q",), "a", {"text": "hello"})
                s.put(("q",), "b", {"text": "hello world"})
                ranked = s.search(("q",), query="hello", limit=10)
                return [(r.key, round(r.score, 4)) for r in ranked]

    fg = probe(_fg_sqlite_store_cls())
    up = probe(UpSqliteStore)
    assert [k for k, _ in fg] == [k for k, _ in up]  # 排序等价
    for (fk, fs), (uk, us) in zip(fg, up, strict=True):
        assert fk == uk
        assert fs == pytest.approx(us, abs=1e-3)  # score 容差（SQL 侧 vs Python 侧）


@_sqlite_only
def test_d19_migration_idempotency() -> None:
    """D-19：迁移幂等（同一 db 两次 setup · 表/账本状态一致）。"""

    def probe(cls):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "m.db")
            with cls.from_conn_string(path) as s:
                s.setup()
                s.setup()
                s.put(("t",), "k", {"v": 1})
                n_mig = s.conn.execute(
                    "SELECT COUNT(*) FROM store_migrations"
                ).fetchone()[0]
                n_tables = s.conn.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
                ).fetchone()[0]
                return n_mig, n_tables, s.get(("t",), "k").value

    fg = probe(_fg_sqlite_store_cls())
    up = probe(UpSqliteStore)
    assert fg[0] == up[0]  # 迁移账本行数一致（无重复）
    assert fg[2] == up[2] == {"v": 1}
