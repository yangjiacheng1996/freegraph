# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · 契约层 +7 符号判据测试（T011 · FR-001/002/004/005 · I-4 等）。

判据来源：上游 ``langgraph`` 1.2.11 实测锚点（spec P-01…P-10 / P-23 / P-27 / P-29 ·
contracts/node-policy-contract.md §1）。G2 纪律：本文件仅 import
``freegraph.contracts``（+ 标准库 + 差分环境装库 httpx / requests · X-01 前提）。
"""

from __future__ import annotations

import dataclasses
import sys
from collections.abc import Sequence

import pytest

from freegraph.contracts import (
    CachePolicy,
    NodeError,
    NodeTimeoutError,
    RetryPolicy,
    TracePolicy,
    default_retry_on,
    omit_payload,
)
from freegraph.contracts._cache_key import _freeze, default_cache_key
from freegraph.contracts.errors import FreegraphError
from freegraph.contracts.types import DeprecatedNodeKwargWarning


class TestRetryPolicyCarrier:
    """P-01 · 六字段同名同序同缺省逐字（上游 types.py:418-437）。"""

    def test_six_field_defaults_verbatim(self) -> None:
        p = RetryPolicy()
        assert p.initial_interval == 0.5
        assert p.backoff_factor == 2.0
        assert p.max_interval == 128.0
        assert p.max_attempts == 3
        assert p.jitter is True
        assert p.retry_on is default_retry_on

    def test_field_order_verbatim(self) -> None:
        assert RetryPolicy._fields == (
            "initial_interval",
            "backoff_factor",
            "max_interval",
            "max_attempts",
            "jitter",
            "retry_on",
        )

    def test_namedtuple_quirk_sequence(self) -> None:
        # 上游怪癖照抄：RetryPolicy 本身即 Sequence（_read.py:190-193 归一分支的成因）
        p = RetryPolicy()
        assert isinstance(p, tuple)
        assert isinstance(p, Sequence)

    def test_positional_construction(self) -> None:
        p = RetryPolicy(0.1, 3.0, 10.0, 5, False, ValueError)
        assert (p.initial_interval, p.backoff_factor, p.max_interval) == (0.1, 3.0, 10.0)
        assert p.max_attempts == 5 and p.jitter is False and p.retry_on is ValueError


class TestDefaultRetryOn:
    """P-08 · 判定面逐字（上游 _internal/_retry.py:1-28）+ X-01 鸭子降级。"""

    @pytest.mark.parametrize(
        "exc_type",
        [
            ValueError,
            TypeError,
            ArithmeticError,
            ImportError,
            LookupError,
            NameError,
            SyntaxError,
            RuntimeError,
            ReferenceError,
            StopIteration,
            StopAsyncIteration,
            OSError,
        ],
    )
    def test_exclusion_list_twelve_false(self, exc_type: type[BaseException]) -> None:
        assert default_retry_on(exc_type("x")) is False

    def test_connection_error_true_first(self) -> None:
        # ConnectionError 是 OSError 子类但**先判** ⇒ True（上游顺序）
        assert default_retry_on(ConnectionError("x")) is True

    @pytest.mark.parametrize("status", [500, 502, 503, 599])
    def test_httpx_5xx_true(self, status: int) -> None:
        httpx = pytest.importorskip("httpx")
        exc = httpx.HTTPStatusError(
            "boom",
            request=httpx.Request("GET", "http://x"),
            response=httpx.Response(status),
        )
        assert default_retry_on(exc) is True

    @pytest.mark.parametrize("status", [400, 404, 499])
    def test_httpx_4xx_false(self, status: int) -> None:
        httpx = pytest.importorskip("httpx")
        exc = httpx.HTTPStatusError(
            "boom",
            request=httpx.Request("GET", "http://x"),
            response=httpx.Response(status),
        )
        assert default_retry_on(exc) is False

    def test_requests_5xx_true_and_no_response_true(self) -> None:
        requests = pytest.importorskip("requests")
        resp = requests.Response()
        resp.status_code = 503
        assert default_retry_on(requests.HTTPError("boom", response=resp)) is True
        # 无 response ⇒ True（上游逐字）
        assert default_retry_on(requests.HTTPError("boom")) is True

    def test_other_exceptions_true(self) -> None:
        class MyError(Exception):
            pass

        assert default_retry_on(MyError("x")) is True
        assert default_retry_on(TimeoutError("x")) is False  # OSError 子类 ⇒ 排除
        # NodeTimeoutError 不继承内置 TimeoutError ⇒ 默认可重试（P-23 怪癖）
        nt = NodeTimeoutError("n", 1.0, kind="run", run_timeout=1.0)
        assert default_retry_on(nt) is True

    def test_x01_missing_libs_no_import_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # X-01 鸭子降级（零 import MRO 类名鸭子形态 · G2 第三方档）：
        # 即使 sys.modules 置 None（模拟缺库），判定路径不触发任何 import
        monkeypatch.setitem(sys.modules, "httpx", None)
        monkeypatch.setitem(sys.modules, "requests", None)
        assert default_retry_on(ConnectionError("x")) is True
        assert default_retry_on(ValueError("x")) is False
        assert default_retry_on(KeyError("x")) is False  # LookupError 子类

    def test_x01_subclass_fidelity(self) -> None:
        # MRO 鸭子对**子类**保真（上游 isinstance 同款语义）
        httpx = pytest.importorskip("httpx")

        class My5xx(httpx.HTTPStatusError):
            pass

        exc = My5xx(
            "boom",
            request=httpx.Request("GET", "http://x"),
            response=httpx.Response(503),
        )
        assert default_retry_on(exc) is True


class TestCachePolicyCarrier:
    """P-10 · 载体（上游 types.py:521-530）。"""

    def test_defaults(self) -> None:
        c = CachePolicy()
        assert c.key_func is default_cache_key
        assert c.ttl is None

    def test_frozen(self) -> None:
        c = CachePolicy(ttl=5)
        with pytest.raises(dataclasses.FrozenInstanceError):
            c.ttl = 6  # type: ignore[misc]

    def test_custom_key_func(self) -> None:
        c = CachePolicy(key_func=lambda *a, **k: "fixed", ttl=None)
        assert c.key_func("anything") == "fixed"

    def test_default_cache_key_semantics(self) -> None:
        # P-11 · 上游怪癖逐字（2026-12-12 双跑实测逐字节一致）：`_freeze` 的
        # `isinstance(obj, Hashable)` 为**类级**判定 ⇒ tuple（positional 包装）
        # 直返 ⇒ **positional dict 不排序键**（序敏感）· kwargs / 直接 Mapping
        # 冻结才走排序分支。实际缓存管道调用形态 = `key_func(val)`（positional ·
        # `_algo.py:670`）且 val 键序 = 通道映射序（确定性）⇒「同输入同键」成立。
        assert default_cache_key({"a": 1, "b": 2}) != default_cache_key({"b": 2, "a": 1})
        assert default_cache_key(**{"a": 1, "b": 2}) == default_cache_key(**{"b": 2, "a": 1})
        assert _freeze({"a": 1, "b": 2}) == _freeze({"b": 2, "a": 1})
        assert _freeze({"a": [1, 2]}) == (("a", (1, 2)),)
        # 异输入异键（positional 路径 = 实际缓存管道调用形态）
        assert default_cache_key({"a": 1}) != default_cache_key({"a": 2})
        # 返回 bytes（pickle protocol 5）
        assert isinstance(default_cache_key(1), bytes)


class TestTracePolicyCarrier:
    """P-27 · 载体（上游 types.py:533-560）。"""

    def test_defaults_none(self) -> None:
        t = TracePolicy()
        assert t.process_inputs is None
        assert t.process_outputs is None

    def test_frozen_and_kwargs(self) -> None:
        t = TracePolicy(process_inputs=omit_payload)
        assert t.process_inputs is omit_payload and t.process_outputs is None
        with pytest.raises(dataclasses.FrozenInstanceError):
            t.process_inputs = None  # type: ignore[misc]

    def test_omit_payload_returns_empty_dict(self) -> None:
        # P-29 · 上游 types.py:561-569 对位
        assert omit_payload("anything") == {}
        assert omit_payload(object()) == {}


class TestNodeErrorCarrier:
    """P-18 · 失败上下文载体（上游 errors.py:148-166）。"""

    def test_two_fields_positional(self) -> None:
        exc = ValueError("boom")
        e = NodeError("my_node", exc)
        assert e.node == "my_node"
        assert e.error is exc

    def test_frozen(self) -> None:
        e = NodeError("n", ValueError())
        with pytest.raises(dataclasses.FrozenInstanceError):
            e.node = "other"  # type: ignore[misc]


class TestNodeTimeoutErrorFamily:
    """P-23 · 家族载体（上游 errors.py:190-237 · 本 feature 交付不抛）。"""

    def test_six_fields_run_kind(self) -> None:
        e = NodeTimeoutError("n", 1.5, kind="run", run_timeout=1.0, idle_timeout=None)
        assert e.node == "n"
        assert e.elapsed == 1.5
        assert e.kind == "run"
        assert e.timeout == 1.0
        assert e.run_timeout == 1.0 and e.idle_timeout is None

    def test_idle_kind_message_template_verbatim(self) -> None:
        e = NodeTimeoutError("n", 2.0, kind="idle", idle_timeout=0.5)
        assert e.timeout == 0.5
        assert str(e) == (
            "Node 'n' exceeded its idle timeout of 0.500s without making "
            "progress (elapsed: 2.000s)."
        )

    def test_run_kind_message_template_verbatim(self) -> None:
        e = NodeTimeoutError("n", 1.5, kind="run", run_timeout=1.0)
        assert str(e) == (
            "Node 'n' exceeded its run timeout of 1.000s (elapsed: 1.500s)."
        )

    def test_kind_validation(self) -> None:
        with pytest.raises(ValueError, match="idle_timeout is required"):
            NodeTimeoutError("n", 1.0, kind="idle")
        with pytest.raises(ValueError, match="run_timeout is required"):
            NodeTimeoutError("n", 1.0, kind="run")

    def test_not_builtin_timeout_error_quirk(self) -> None:
        # 怪癖照抄：不继承内置 TimeoutError（OSError 子类 ⇒ 会被排除清单排除）
        e = NodeTimeoutError("n", 1.0, kind="run", run_timeout=1.0)
        assert not isinstance(e, TimeoutError)
        assert not isinstance(e, OSError)
        # 但属内核异常族（FreegraphError 兜住）+ 默认可重试
        assert isinstance(e, FreegraphError)
        assert default_retry_on(e) is True


class TestPrivateSymbols:
    """私有面登记（R-8 · G7 计数不含私有符号）。"""

    def test_deprecated_warning_private_and_base(self) -> None:
        import freegraph.contracts as contracts

        assert not hasattr(contracts, "__all__") or "DeprecatedNodeKwargWarning" not in contracts.__all__
        assert issubclass(DeprecatedNodeKwargWarning, DeprecationWarning)

    def test_cache_key_module_private(self) -> None:
        import freegraph.contracts as contracts

        assert "default_cache_key" not in contracts.__all__
        assert "_freeze" not in contracts.__all__

    def test_contract_surface_38(self) -> None:
        import freegraph.contracts as contracts

        assert len(contracts.__all__) == 52  # ⚠️ 2026-12-18 B30F1 增量：50 → 52（+AsyncGraphRunStream / NodeCancelledError） · ⚠️ 2026-12-13 B31F1 增量：38 → 49（+Store 载体 11）
