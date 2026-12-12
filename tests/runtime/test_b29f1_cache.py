# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · US4 节点缓存判据测试（T029 · FR-002 · I-11…I-13）。

**TDD 先红**：本文件在 T030/T031/T032 落地前为红（缓存后端未接线）。

判据来源：上游 ``langgraph`` 1.2.11 实测（``cache/memory/__init__.py`` ·
``_loop.py:1549-1561,1613-1626`` · ``_algo.py:668-685`` · ``_internal/_cache.py:7-31``）。

⚠️ **实施轮修订登记**（拆分而不删）：T029 原清单 ⑤「handler 节点缺省 cache
不适用」依赖 US5/T035 ``set_node_defaults``（隐藏 handler 节点无公开 per-node
策略入口）⇒ 该判据后移 **T034**（差分 D-16 同移 T038）。其余判据（①②③④⑥⑦⑧）
本文件承载。
"""

from __future__ import annotations

from typing import TypedDict

import pytest

from freegraph.contracts import CachePolicy
from freegraph.graph import END, START, StateGraph


class _S(TypedDict):
    log: list


class _Seed(TypedDict):
    log: list
    seed: int


def _graph(node_fn, *, policy=None, schema=None):
    b = StateGraph(schema or _S)
    kwargs = {"cache_policy": policy} if policy is not None else {}
    b.add_node("n", node_fn, **kwargs)
    b.add_edge(START, "n")
    b.add_edge("n", END)
    return b


class TestCacheHitMiss:
    """I-11 · 三态：命中（零节点体执行 · writes 重放）/ 未命中 / 过期。"""

    def test_same_input_second_invoke_hits(self) -> None:
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            return {"log": ["run"]}

        app = _graph(node, policy=CachePolicy(ttl=60)).compile()
        r1 = app.invoke({"log": []})
        r2 = app.invoke({"log": []})
        assert calls["n"] == 1  # 命中 ⇒ 节点体零执行
        # writes 重放 ⇒ 每次 invoke 均从新状态起（无 checkpointer）⇒ 重放写入
        # 使两次终态**相同**（上游 cached 同款可观察面）
        assert r1 == r2 == {"log": ["run"]}

    def test_different_input_misses(self) -> None:
        calls = {"n": 0}
        seen: list[int] = []

        def node(s):
            calls["n"] += 1
            seen.append(s["seed"])
            return {"log": [s["seed"]]}

        app = _graph(node, policy=CachePolicy(ttl=60), schema=_Seed).compile()
        app.invoke({"log": [], "seed": 1})
        app.invoke({"log": [], "seed": 2})
        assert calls["n"] == 2  # 异输入 ⇒ 未命中 ⇒ 执行
        assert seen == [1, 2]

    def test_ttl_expiry_reruns(self, monkeypatch) -> None:
        # _now seam 注入（时钟可控 · 不真等）
        import freegraph.runtime._node_cache as nc

        clock = {"t": 1000.0}
        monkeypatch.setattr(nc, "_now", lambda: clock["t"])
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            return {"log": ["run"]}

        app = _graph(node, policy=CachePolicy(ttl=60)).compile()
        app.invoke({"log": []})
        assert calls["n"] == 1
        clock["t"] += 59  # 未过期
        app.invoke({"log": []})
        assert calls["n"] == 1  # 命中
        clock["t"] += 2  # 过期（1000+61 > 1000+60）
        app.invoke({"log": []})
        assert calls["n"] == 2  # 重新执行

    def test_ttl_none_never_expires(self, monkeypatch) -> None:
        import freegraph.runtime._node_cache as nc

        clock = {"t": 1000.0}
        monkeypatch.setattr(nc, "_now", lambda: clock["t"])
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            return {"log": ["run"]}

        app = _graph(node, policy=CachePolicy(ttl=None)).compile()
        app.invoke({"log": []})
        clock["t"] += 10**9  # 遥远未来
        app.invoke({"log": []})
        assert calls["n"] == 1  # 永不过期


class TestKeyDerivation:
    """I-12 · 键派生（同输入同键 / 异输入异键 / 自定义 key_func / 跨节点不串键）。"""

    def test_same_input_same_key_different_input_different_key(self) -> None:
        from freegraph.contracts._cache_key import default_cache_key
        from freegraph.runtime._node_cache import make_cache_key

        policy = CachePolicy()  # key_func 缺省 default_cache_key
        k1 = make_cache_key(policy, "n", {"a": 1})
        k2 = make_cache_key(policy, "n", {"a": 1})
        k3 = make_cache_key(policy, "n", {"a": 2})
        k4 = make_cache_key(policy, "other", {"a": 1})
        assert k1 == k2  # 同输入同键
        assert k1 != k3  # 异输入异键
        assert k1 != k4  # 跨节点不串键（命名空间含节点名）
        ns, digest = k1
        assert ns[0] == "__freegraph_cache_writes__" and ns[1] == "n"
        assert len(digest) == 32  # blake2b-128 ⇒ 32 位 hex（与上游 xxh3_128 同形态）
        int(digest, 16)  # 合法十六进制

    def test_custom_key_func_collision(self) -> None:
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            return {"log": ["run"]}

        app = _graph(
            node, policy=CachePolicy(key_func=lambda *a, **k: "fixed"), schema=_Seed
        ).compile()
        app.invoke({"log": [], "seed": 1})
        app.invoke({"log": [], "seed": 2})  # 自定义 key ⇒ 全命中
        assert calls["n"] == 1

    def test_two_nodes_same_input_no_cross_key(self) -> None:
        calls = {"a": 0, "b": 0}

        def na(s):
            calls["a"] += 1
            return {"log": ["a"]}

        def nb(s):
            calls["b"] += 1
            return {"log": ["b"]}

        b = StateGraph(_S)
        b.add_node("a", na, cache_policy=CachePolicy(ttl=60))
        b.add_node("b", nb, cache_policy=CachePolicy(ttl=60))
        b.add_edge(START, "a")
        b.add_edge("a", "b")
        b.add_edge("b", END)
        app = b.compile()
        app.invoke({"log": []})
        assert calls == {"a": 1, "b": 1}
        app.invoke({"log": []})
        assert calls == {"a": 1, "b": 1}  # 双节点各自命中（不串键）


class TestLifecycleAndGuards:
    """⑥ 生命周期 = 每编译图实例 · ⑦ 失败不写 · ⑧ 无策略零变化。"""

    def test_per_compiled_graph_lifecycle(self) -> None:
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            return {"log": ["run"]}

        builder = _graph(node, policy=CachePolicy(ttl=60))
        app1 = builder.compile()
        app2 = builder.compile()
        app1.invoke({"log": []})
        assert calls["n"] == 1
        app1.invoke({"log": []})
        assert calls["n"] == 1  # app1 命中
        app2.invoke({"log": []})
        assert calls["n"] == 2  # app2 **独立缓存** ⇒ 未命中
        app2.invoke({"log": []})
        assert calls["n"] == 2  # app2 命中

    def test_failure_not_cached(self) -> None:
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            raise ConnectionError("boom")

        # 无重试策略 ⇒ 首败即透传；缓存不得写入失败
        app = _graph(node, policy=CachePolicy(ttl=60)).compile()
        for _ in range(2):
            with pytest.raises(ConnectionError):
                app.invoke({"log": []})
        assert calls["n"] == 2  # 两次都执行 ⇒ 失败未入缓存

    def test_no_policy_graph_unchanged(self) -> None:
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            return {"log": ["run"]}

        app = _graph(node).compile()  # 无 cache_policy
        app.invoke({"log": []})
        app.invoke({"log": []})
        assert calls["n"] == 2  # 零策略 ⇒ 零缓存行为

    def test_backend_thread_safety_surface(self) -> None:
        # _InProcessNodeCache 面（RLock · get/set/clear · 上游 InMemoryCache 同构）
        from freegraph.runtime._node_cache import _InProcessNodeCache

        cache = _InProcessNodeCache()
        ns = ("__freegraph_cache_writes__", "n")
        cache.set({(ns, "k"): ({"writes": {"log": (["x"],)}}, 60)})
        assert cache.get([(ns, "k")]) == {(ns, "k"): {"writes": {"log": (["x"],)}}}
        cache.clear()
        assert cache.get([(ns, "k")]) == {}
        cache.set({(ns, "k2"): ("v", None)})
        cache.clear([ns])
        assert cache.get([(ns, "k2")]) == {}
