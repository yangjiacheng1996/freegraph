# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B7F2 增量（2026-12-13/14）· `cache=` 后端注入生效（T061 · FR-027 / FR-028 · SC-018 / SC-021）。

判据来源：``specs/b7f2-compile/spec.md`` 增量节 FR-027 / FR-028 / SC-018 / SC-021 ·
plan 增量节 DD-21（两级回落：注入后端优先 · 缺省回落 B29F1 ``_InProcessNodeCache``）·
research §7 E-59 / E-63（上游 cache 消费点 + serde 形态）。

⚠️ serde 差异（E-63 · B29F1 KR-5 已登记）：freegraph 后端 = **引用存储无 serde**；
上游 ``InMemoryCache`` = ``(str, bytes, expiry)`` serde 存储 ⇒ 验收只比**可观察行为**
（命中 / 未命中 / TTL / clear / 零依赖），MUST NOT 为对齐 serde 引入第三方包。
"""

from __future__ import annotations

import ast
import time
from pathlib import Path
from typing import Any, TypedDict

from freegraph.contracts import CachePolicy
from freegraph.graph import END, START, StateGraph
from freegraph.runtime import _node_cache as _node_cache_mod


class CounterState(TypedDict):
    count: int


class _RecordingBackend:
    """记录 ``get`` / ``set`` / ``clear`` 调用的注入后端（结构化契约对位）。

    语义镜像 ``_InProcessNodeCache``（``get`` 返回**解包值** · ``set`` 收
    ``(value, ttl)`` 对 · 过期即删）—— 即 ``compile(cache=)`` 的**结构化契约**：
    ``get`` / ``set`` / ``clear`` 三方法（spec FR-027 · 对位上游 ``BaseCache``
    同步面 ``langgraph/cache/base/__init__.py:15-48``）。
    """

    def __init__(self) -> None:
        self.gets = 0
        self.sets = 0
        self.clears = 0
        self._store: dict[Any, tuple[Any, float | None]] = {}

    def get(self, keys: Any) -> dict[Any, Any]:
        self.gets += 1
        now = time.time()
        out: dict[Any, Any] = {}
        for key in keys:
            if key in self._store:
                value, expiry = self._store[key]
                if expiry is None or now < expiry:
                    out[key] = value
                else:
                    del self._store[key]
        return out

    def set(self, pairs: Any) -> None:
        self.sets += 1
        now = time.time()
        for key, (value, ttl) in pairs.items():
            self._store[key] = (value, None if ttl is None else now + ttl)

    def clear(self, namespaces: Any = None) -> None:
        self.clears += 1
        if namespaces is None:
            self._store.clear()
            return
        for ns in namespaces:
            for key in list(self._store):
                if key[0] == ns:
                    del self._store[key]


def _counting_graph(counter: dict[str, int]) -> StateGraph:
    """带 ``cache_policy`` 的计数节点图（缓存命中 ⇒ 节点**不再执行**）。"""

    def node(state: CounterState) -> dict[str, Any]:
        counter["n"] = counter.get("n", 0) + 1
        return {"count": state.get("count", 0) + 1}

    graph = StateGraph(CounterState)
    graph.add_node("a", node, cache_policy=CachePolicy())
    graph.add_edge(START, "a")
    graph.add_edge("a", END)
    return graph


# ────────────────────────────────────────────────────────────────────────────
# ① 注入后端优先：compile(cache=<实例>) ⇒ 注入后端被消费（命中 / 写入）
# ────────────────────────────────────────────────────────────────────────────


def test_injected_backend_is_consumed_on_hit() -> None:
    counter: dict[str, int] = {}
    backend = _RecordingBackend()
    compiled = _counting_graph(counter).compile(cache=backend)
    first = compiled.invoke({"count": 0})
    second = compiled.invoke({"count": 0})
    # 第二次同输入 ⇒ 注入后端命中 ⇒ 节点不再执行。
    assert first["count"] == 1
    assert second["count"] == 1
    assert counter.get("n") == 1, "注入后端命中后节点 MUST NOT 再执行"
    assert backend.gets >= 2
    assert backend.sets >= 1


def test_injected_backend_miss_on_different_input() -> None:
    counter: dict[str, int] = {}
    backend = _RecordingBackend()
    compiled = _counting_graph(counter).compile(cache=backend)
    compiled.invoke({"count": 0})
    compiled.invoke({"count": 5})
    assert counter.get("n") == 2, "不同输入 ⇒ 未命中 ⇒ 节点各执行一次"
    assert backend.sets >= 2


def test_injected_backend_clear() -> None:
    counter: dict[str, int] = {}
    backend = _RecordingBackend()
    compiled = _counting_graph(counter).compile(cache=backend)
    compiled.invoke({"count": 0})
    compiled.invoke({"count": 0})
    assert counter.get("n") == 1
    backend.clear()
    compiled.invoke({"count": 0})
    assert counter.get("n") == 2, "clear 后 ⇒ 重新执行"
    assert backend.clears == 1


# ────────────────────────────────────────────────────────────────────────────
# ③ TTL 过期 ⇒ 未命中（注入后端 · 时钟 seam 确定化）
# ────────────────────────────────────────────────────────────────────────────


def test_ttl_expiry_misses(monkeypatch: Any) -> None:
    # TTL seam = ``_node_cache._now``（B29F1 R-10 纪律）⇒ 走**缺省后端**验证；
    # 注入后端的 set/get 契约由①覆盖（其 TTL 语义 = 后端自身实现职责）。
    clock = {"t": 1000.0}
    monkeypatch.setattr(_node_cache_mod, "_now", lambda: clock["t"])
    counter: dict[str, int] = {}

    graph = StateGraph(CounterState)

    def node(state: CounterState) -> dict[str, Any]:
        counter["n"] = counter.get("n", 0) + 1
        return {"count": state.get("count", 0) + 1}

    graph.add_node("a", node, cache_policy=CachePolicy(ttl=5))
    graph.add_edge(START, "a")
    graph.add_edge("a", END)

    compiled = graph.compile()
    compiled.invoke({"count": 0})
    clock["t"] = 2000.0  # 越过 ttl=5
    compiled.invoke({"count": 0})
    assert counter.get("n") == 2, "TTL 过期 ⇒ 未命中 ⇒ 重新执行"


# ────────────────────────────────────────────────────────────────────────────
# ② cache=None ⇒ 缺省 _InProcessNodeCache 行为不变（B29F1 X-02 回归）
# ────────────────────────────────────────────────────────────────────────────


def test_default_backend_unchanged_when_cache_is_none() -> None:
    counter: dict[str, int] = {}
    compiled = _counting_graph(counter).compile()
    assert compiled.cache is None
    compiled.invoke({"count": 0})
    compiled.invoke({"count": 0})
    assert counter.get("n") == 1, "缺省后端命中（B29F1 X-02 口径不变）"
    compiled._node_cache.clear()
    compiled.invoke({"count": 0})
    assert counter.get("n") == 2, "clear 缺省后端 ⇒ 重新执行"


# ────────────────────────────────────────────────────────────────────────────
# ④ 零依赖红线（SC-021 · 宪法 v1.7.0 / v1.17.0 · 「缺组件不 pip」）
# ────────────────────────────────────────────────────────────────────────────

_STDLIB_ROOTS = frozenset(
    {
        "__future__",
        "collections",
        "contextlib",
        "dataclasses",
        "datetime",
        "inspect",
        "types",
        "typing",
        "uuid",
        "warnings",
    }
)


def test_stategraph_has_no_third_party_absolute_imports() -> None:
    """AST 扫描：``_stategraph.py`` 的**绝对** import 根全部 ∈ 标准库白名单。"""
    source = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "freegraph"
        / "_stategraph.py"
    ).read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                assert root in _STDLIB_ROOTS, f"非标准库绝对 import：{alias.name}"
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module is not None:
                root = node.module.split(".")[0]
                assert root in _STDLIB_ROOTS, f"非标准库绝对 import：{node.module}"


def test_pyproject_dependencies_empty() -> None:
    """``dependencies = []`` 不变（发行元数据零依赖 · 宪法 v1.7.0）。"""
    import tomllib

    pyproject = (
        Path(__file__).resolve().parents[2] / "pyproject.toml"
    )
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    assert data["project"].get("dependencies", []) == []
