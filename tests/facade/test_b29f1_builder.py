# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · US5 构建器判据测试（T034 · FR-007/008/009 · I-14…I-16）。

**TDD 先红**：本文件在 T035/T036 落地前为红（桩未退役）。

判据来源：上游 ``langgraph`` 1.2.11 实测（``state.py:272-335,1032-1077,1288-1343`` ·
``fault-tolerance.md:468-481,553-562``）。

⚠️ **实施轮修订登记**（拆分而不删）：后移承接 T029⑤「handler 节点缺省 cache
不适用」判据（⑤ 组）+ D-09「handler 自身重试」行为判据（⑥ 组）。

⑧「not inherited by subgraphs」= B27F1 缺席下的**登记项**（无行为可测 ·
承载落 ``harness/verification/B29F1/manual-verification.md`` §5 · 本文件 docstring
同记）。
"""

from __future__ import annotations

from typing import TypedDict

import pytest

from freegraph.contracts import (
    CachePolicy,
    NodeError,
    RetryPolicy,
    TimeoutPolicy,
    TracePolicy,
)
from freegraph.graph import END, START, StateGraph


class _S(TypedDict):
    log: list


def _no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    import freegraph.runtime._retry as retry_mod

    monkeypatch.setattr(retry_mod, "_sleep", lambda s: None)
    monkeypatch.setattr(retry_mod, "_uniform", lambda a, b: 0.0)


def _node(tag: str):
    def fn(s):
        return {"log": [tag]}

    fn.__name__ = f"fn_{tag}"  # 名字推断判据用（__name__ 路径）
    return fn


class TestDefaultsMatrix:
    """I-14 · 适用矩阵（文档 :553-558 四行）+ per-node 恒优先 + 顺序无关。"""

    def test_retry_default_applies_to_regular_node(self, monkeypatch) -> None:
        _no_sleep(monkeypatch)
        calls = {"n": 0}

        def bad(s):
            calls["n"] += 1
            if calls["n"] < 3:
                raise ConnectionError("x")
            return {"log": ["ok"]}

        b = StateGraph(_S)
        b.set_node_defaults(retry_policy=RetryPolicy(max_attempts=3))
        b.add_node("bad", bad)  # 无 per-node retry ⇒ 吃缺省
        b.add_edge(START, "bad")
        b.add_edge("bad", END)
        assert b.compile().invoke({})["log"] == ["ok"]
        assert calls["n"] == 3

    def test_per_node_overrides_default(self, monkeypatch) -> None:
        _no_sleep(monkeypatch)
        calls = {"n": 0}

        def bad(s):
            calls["n"] += 1
            raise ConnectionError("x")

        b = StateGraph(_S)
        b.set_node_defaults(retry_policy=RetryPolicy(max_attempts=9))
        b.add_node("bad", bad, retry_policy=RetryPolicy(max_attempts=1))  # per-node 恒优先
        b.add_edge(START, "bad")
        with pytest.raises(ConnectionError):
            b.compile().invoke({})
        assert calls["n"] == 1  # per-node 的 1 生效（非缺省的 9）

    def test_order_independent(self, monkeypatch) -> None:
        _no_sleep(monkeypatch)
        calls_a = {"n": 0}
        calls_b = {"n": 0}

        def make(calls):
            def bad(s):
                calls["n"] += 1
                if calls["n"] < 2:
                    raise ConnectionError("x")
                return {"log": ["ok"]}

            return bad

        # 形态 1：defaults 先 · add_node 后
        b1 = StateGraph(_S)
        b1.set_node_defaults(retry_policy=RetryPolicy(max_attempts=2))
        b1.add_node("bad", make(calls_a))
        b1.add_edge(START, "bad")
        # 形态 2：add_node 先 · defaults 后（文档 :470 顺序无关）
        b2 = StateGraph(_S)
        b2.add_node("bad", make(calls_b))
        b2.set_node_defaults(retry_policy=RetryPolicy(max_attempts=2))
        b2.add_edge(START, "bad")
        r1 = b1.compile().invoke({})
        r2 = b2.compile().invoke({})
        assert r1 == r2 == {"log": ["ok"]}
        assert calls_a["n"] == calls_b["n"] == 2

    def test_cache_default_applies_and_not_to_handler(self, monkeypatch) -> None:
        # 矩阵行 4：cache 缺省 ⇒ 仅普通节点（handler 不适用 · T029⑤ 后移承接）
        calls = {"n": 0, "h": 0}

        def bad(s):
            calls["n"] += 1
            raise RuntimeError("x")

        def handler(s, error: NodeError):
            calls["h"] += 1
            return {"log": ["recovered"]}

        b = StateGraph(_S)
        b.set_node_defaults(cache_policy=CachePolicy(ttl=60))
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        app = b.compile()
        app.invoke({})
        app.invoke({})  # 同输入二次
        # 节点失败不写缓存 ⇒ 二次仍执行节点；handler **无缺省缓存** ⇒ 每次执行
        assert calls == {"n": 2, "h": 2}, calls

    def test_error_handler_default_applies_and_per_node_wins(self) -> None:
        # 矩阵行 3：error_handler 缺省 ⇒ 仅普通节点 · per-node 恒优先
        calls = {"default": 0, "own": 0}

        def bad(s):
            raise RuntimeError("x")

        def default_h(s, error: NodeError):
            calls["default"] += 1
            return {"log": ["default"]}

        def own_h(s, error: NodeError):
            calls["own"] += 1
            return {"log": ["own"]}

        b = StateGraph(_S)
        b.set_node_defaults(error_handler=default_h)
        b.add_node("bad", bad, error_handler=own_h)  # per-node 优先
        b.add_edge(START, "bad")
        r = b.compile().invoke({})
        assert r["log"] == ["own"]
        assert calls == {"default": 0, "own": 1}

    def test_timeout_default_rejects_compile(self) -> None:
        # 矩阵行 2：timeout 缺省 ⇒ 全部节点（含 handler）⇒ sync 拒绝必炸
        b = StateGraph(_S)
        b.set_node_defaults(timeout=60)
        b.add_node("n", _node("n"))
        b.add_edge(START, "n")
        with pytest.raises(ValueError, match="only supported for async nodes"):
            b.compile()

    def test_handler_gets_default_retry(self, monkeypatch) -> None:
        # D-09 后移承接：handler 自身经过重试（缺省继承 · 文档 :555「Handlers
        # should be retried on transient failures」）
        _no_sleep(monkeypatch)
        calls = {"h": 0}

        def bad(s):
            raise ConnectionError("original")

        def handler(s, error: NodeError):
            calls["h"] += 1
            if calls["h"] < 2:
                raise ConnectionError("handler-transient")
            return {"log": ["recovered"]}

        b = StateGraph(_S)
        b.set_node_defaults(retry_policy=RetryPolicy(max_attempts=3))
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        r = b.compile().invoke({})
        assert r["log"] == ["recovered"]
        assert calls["h"] == 2  # handler 首败重试 ⇒ 第 2 次成功

    def test_default_handler_shared_node_collision_message(self) -> None:
        # 共享缺省 handler 节点 __default_error_handler__ 冲突文案逐字
        def h(s, error: NodeError):
            return {}

        b = StateGraph(_S)
        b.add_node("__default_error_handler__", _node("x"))  # 用户手占名
        b.set_node_defaults(error_handler=h)
        b.add_node("n", _node("n"))
        b.add_edge(START, "n")
        with pytest.raises(ValueError) as ei:
            b.compile()
        assert (
            str(ei.value)
            == "Auto-generated default error handler node "
            "`__default_error_handler__` already exists."
        )

    def test_chaining_returns_self(self) -> None:
        b = StateGraph(_S)
        assert b.set_node_defaults(retry_policy=RetryPolicy()) is b


class TestAddSequence:
    """I-15 · 顺序组合 + 名字推断 + 失败文案逐字。"""

    def test_basic_sequence_mixed_forms(self) -> None:
        # 混合形态：无名推断（__name__ 路径 · helper 已设 ``fn_`` 前缀）+ 显式元组
        b = StateGraph(_S)
        assert b.add_sequence(
            [_node("a"), ("named_b", _node("b")), _node("c")]
        ) is b
        # 登记面：三节点（推断名 fn_a / fn_c + 显式名 named_b）+ 顺序边（恰两条）
        assert {"fn_a", "named_b", "fn_c"} <= set(b._nodes)
        assert len(list(b._edges)) == 2  # fn_a→named_b · named_b→fn_c

    def test_execution_order(self) -> None:
        events: list[str] = []

        def mk(tag):
            def fn(s):
                events.append(tag)
                return {"log": [tag]}

            fn.__name__ = f"fn_{tag}"
            return fn

        b = StateGraph(_S)
        # 显式元组名（名字推断路径由 mixed_forms / class_callable 两用例承载）
        b.add_sequence([("a", mk("a")), ("b", mk("b")), ("c", mk("c"))])
        b.add_edge(START, "a")
        b.add_edge("c", END)
        r = b.compile().invoke({})
        assert events == ["a", "b", "c"]
        # 终态 = 末节点写（plain list 通道无 reducer ⇒ 覆盖语义 · 上游同款）
        assert r["log"] == ["c"]

    def test_name_inference_class_callable(self) -> None:
        class Callable_:
            def __call__(self, s):
                return {"log": ["cls"]}

        b = StateGraph(_S)
        b.add_sequence([Callable_()])
        assert "Callable_" in b._nodes  # 类名推断路径

    def test_empty_sequence_message_verbatim(self) -> None:
        with pytest.raises(ValueError) as ei:
            StateGraph(_S).add_sequence([])
        assert str(ei.value) == "Sequence requires at least one node."

    def test_duplicate_message_verbatim(self) -> None:
        expected = (
            "Node names must be unique: node with the name 'dup' already exists. "
            "If you need to use two different runnables/callables with the same name "
            "(for example, using `lambda`), please provide them as tuples "
            "(name, runnable/callable)."
        )
        with pytest.raises(ValueError) as ei:
            StateGraph(_S).add_sequence([("dup", _node("x")), ("dup", _node("y"))])
        assert str(ei.value) == expected

    def test_duplicate_with_existing_node_message_verbatim(self) -> None:
        expected = (
            "Node names must be unique: node with the name 'a' already exists. "
            "If you need to use two different runnables/callables with the same name "
            "(for example, using `lambda`), please provide them as tuples "
            "(name, runnable/callable)."
        )
        b = StateGraph(_S)
        b.add_node("a", _node("a"))
        with pytest.raises(ValueError) as ei:
            b.add_sequence([("a", _node("z"))])
        assert str(ei.value) == expected


class TestSixKeywordsAndStubRetirement:
    """I-16 · 六关键字零 TypeError + 桩退役 + 废弃别名。"""

    def test_upstream_shape_zero_typeerror(self) -> None:
        def fn(s):
            return {}

        def h(s, error: NodeError):
            return {}

        b = StateGraph(_S)
        # 上游形状全关键字（timeout 接受面在 add_node · compile 拒绝归 I-9 判据）
        b.add_node(
            "a",
            fn,
            input_schema=None,
            retry_policy=RetryPolicy(max_attempts=2),
            cache_policy=CachePolicy(ttl=5),
            error_handler=h,
            timeout=30,
            trace_policy=TracePolicy(),
        )
        assert "a" in b._nodes and "__error_handler__a" in b._nodes

    def test_stub_retired(self) -> None:
        b = StateGraph(_S)
        # 桩退役：不再抛 NotImplementedError · 且可用
        b.add_sequence([("a", _node("a"))])
        b.set_node_defaults(retry_policy=RetryPolicy(max_attempts=2))
        assert "a" in b._nodes

    def test_deprecated_aliases_warning_and_mapping(self) -> None:
        import warnings

        from freegraph.contracts.types import DeprecatedNodeKwargWarning

        def fn(s):
            return {}

        b = StateGraph(_S)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            b.add_node("a", fn, retry=RetryPolicy(max_attempts=7), input=_S)
        messages = [str(w.message) for w in caught]
        assert any("retry" in m and "retry_policy" in m for m in messages)
        assert any("input" in m and "input_schema" in m for m in messages)
        assert all(issubclass(w.category, DeprecatedNodeKwargWarning) for w in caught)
        assert b._nodes["a"].retry_policy == RetryPolicy(max_attempts=7)
        assert b._nodes["a"].input_schema is _S

    def test_unknown_kwarg_typeerror_stricter(self) -> None:
        # S-01 STRICTER：上游运行期静默忽略 ⇒ freegraph 显式失败
        with pytest.raises(TypeError, match="bogus"):
            StateGraph(_S).add_node("a", _node("a"), bogus=1)
