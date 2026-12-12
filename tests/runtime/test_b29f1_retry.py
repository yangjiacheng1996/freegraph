# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · US1 重试引擎判据测试（T017 · FR-001 · I-1…I-5 · I-8 · I-19）。

**TDD 先红**：本文件在 T018/T019 落地前为红（引擎未接线）。

纪律（research R-2 / R-10）：**不真等** —— 全部退避面经
``freegraph.runtime._retry`` 模块级 seam（``_sleep`` / ``_uniform`` ·
monkeypatch 注入 · 调用时解析）；生产语义不变（缺省 = ``time.sleep`` /
``random.uniform``）。

判据来源：上游 ``langgraph`` 1.2.11 实测锚点（spec P-01…P-09 / P-36 ·
contracts/node-policy-contract.md §1 I-1…I-5）。
"""

from __future__ import annotations

from typing import TypedDict

import pytest

from freegraph.contracts import RetryPolicy
from freegraph.graph import END, START, StateGraph, interrupt


class _S(TypedDict):
    log: list


def _patch_seams(monkeypatch: pytest.MonkeyPatch, *, uniform_value: float = 0.0):
    """seam 注入：``_sleep`` 捕获间隔 + ``_uniform`` 定值（不真等 · 消随机面）。"""
    import freegraph.runtime._retry as retry_mod

    sleeps: list[float] = []
    monkeypatch.setattr(retry_mod, "_sleep", sleeps.append)
    monkeypatch.setattr(retry_mod, "_uniform", lambda a, b: uniform_value)
    return sleeps


def _build(node_fn, *, policy=None, schema=None):
    b = StateGraph(schema or _S)
    kwargs = {"retry_policy": policy} if policy is not None else {}
    b.add_node("n", node_fn, **kwargs)
    b.add_edge(START, "n")
    b.add_edge("n", END)
    return b.compile()


class TestRetrySuccessPath:
    """I-1 · 尝试计数含首次 · 成功收敛。"""

    def test_two_failures_then_success_counts_three(self, monkeypatch) -> None:
        sleeps = _patch_seams(monkeypatch)
        calls = {"n": 0}

        def flaky(s):
            calls["n"] += 1
            if calls["n"] < 3:
                raise ConnectionError("transient")
            return {"log": ["ok"]}

        app = _build(flaky, policy=RetryPolicy(max_attempts=3))
        r = app.invoke({})
        assert r["log"] == ["ok"]
        assert calls["n"] == 3  # 尝试计数含首次 == max_attempts 语义
        assert len(sleeps) == 2  # 两次退避

    def test_backoff_interval_sequence(self, monkeypatch) -> None:
        sleeps = _patch_seams(monkeypatch)

        def always_fail(s):
            raise ConnectionError("x")

        policy = RetryPolicy(
            initial_interval=0.5,
            backoff_factor=2.0,
            max_interval=128.0,
            max_attempts=4,
            jitter=False,
        )
        with pytest.raises(ConnectionError):
            _build(always_fail, policy=policy).invoke({})
        # P-03 · backoff = min(max_interval, initial × factor^(attempts-1))
        # attempts 只计失败：4 次尝试 ⇒ 3 次退避 [0.5, 1.0, 2.0]
        assert sleeps == [0.5, 1.0, 2.0]

    def test_max_interval_clamp(self, monkeypatch) -> None:
        sleeps = _patch_seams(monkeypatch)

        def always_fail(s):
            raise ConnectionError("x")

        policy = RetryPolicy(
            initial_interval=100.0,
            backoff_factor=2.0,
            max_interval=128.0,
            max_attempts=4,
            jitter=False,
        )
        with pytest.raises(ConnectionError):
            _build(always_fail, policy=policy).invoke({})
        assert sleeps == [100.0, 128.0, 128.0]  # 夹取面逐字

    def test_jitter_additive_quirk(self, monkeypatch) -> None:
        sleeps = _patch_seams(monkeypatch, uniform_value=0.7)

        def always_fail(s):
            raise ConnectionError("x")

        policy = RetryPolicy(initial_interval=0.5, max_attempts=2)  # jitter 缺省 True
        with pytest.raises(ConnectionError):
            _build(always_fail, policy=policy).invoke({})
        # P-04 · jitter 怪癖 = **加性** uniform(0,1) 秒（MUST NOT「修正」）
        assert sleeps == [pytest.approx(0.5 + 0.7)]


class TestRetryExhaustion:
    """I-2 · 耗尽透传：原异常对象（身份）· 不包装。"""

    def test_passthrough_identity(self, monkeypatch) -> None:
        _patch_seams(monkeypatch)
        boom = ConnectionError("boom")
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            raise boom

        with pytest.raises(ConnectionError) as ei:
            _build(node, policy=RetryPolicy(max_attempts=3)).invoke({})
        assert ei.value is boom  # 原异常对象透传（`is` 同一性）
        assert calls["n"] == 3  # attempts == max_attempts 后放弃


class TestNonRetryable:
    """I-3 · 不可重试 / 无策略 ⇒ 首败立即透传 · 零重试。"""

    def test_valueerror_exclusion_no_retry(self, monkeypatch) -> None:
        sleeps = _patch_seams(monkeypatch)
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            raise ValueError("nope")

        with pytest.raises(ValueError):
            _build(node, policy=RetryPolicy(max_attempts=5)).invoke({})
        assert calls["n"] == 1
        assert sleeps == []

    def test_no_policy_no_retry(self, monkeypatch) -> None:
        sleeps = _patch_seams(monkeypatch)
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            raise ConnectionError("x")

        with pytest.raises(ConnectionError):
            _build(node).invoke({})
        assert calls["n"] == 1
        assert sleeps == []

    def test_retry_on_callable_false_no_retry(self, monkeypatch) -> None:
        sleeps = _patch_seams(monkeypatch)
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            raise ConnectionError("x")

        with pytest.raises(ConnectionError):
            _build(node, policy=RetryPolicy(max_attempts=5, retry_on=lambda e: False)).invoke({})
        assert calls["n"] == 1
        assert sleeps == []


class TestRetryOnForms:
    """I-4 · 三形态判定 + 非法形态 TypeError 文案逐字。"""

    def test_exception_subclass_form(self, monkeypatch) -> None:
        _patch_seams(monkeypatch)

        class MyError(Exception):
            pass

        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            raise MyError("x")

        with pytest.raises(MyError):
            _build(node, policy=RetryPolicy(max_attempts=2, retry_on=MyError)).invoke({})
        assert calls["n"] == 2  # 子类命中 ⇒ 重试

    def test_sequence_form(self, monkeypatch) -> None:
        _patch_seams(monkeypatch)

        class MyError(Exception):
            pass

        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            raise MyError("x")

        with pytest.raises(MyError):
            _build(node, policy=RetryPolicy(max_attempts=3, retry_on=(MyError, KeyError))).invoke({})
        assert calls["n"] == 3

    def test_callable_form(self, monkeypatch) -> None:
        _patch_seams(monkeypatch)

        class MyError(Exception):
            pass

        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            raise MyError("x")

        with pytest.raises(MyError):
            _build(
                node,
                policy=RetryPolicy(max_attempts=2, retry_on=lambda e: isinstance(e, MyError)),
            ).invoke({})
        assert calls["n"] == 2

    def test_invalid_form_typeerror_message_verbatim(self, monkeypatch) -> None:
        _patch_seams(monkeypatch)

        def node(s):
            raise ConnectionError("x")

        with pytest.raises(
            TypeError,
            match=(
                "^retry_on must be an Exception class, a list or tuple of "
                "Exception classes, or a callable$"
            ),
        ):
            _build(node, policy=RetryPolicy(max_attempts=2, retry_on=42)).invoke({})


class TestMultiPolicy:
    """I-5 · 多策略按序首中即停。"""

    def test_first_match_wins(self, monkeypatch) -> None:
        _patch_seams(monkeypatch)
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            raise ConnectionError("x")

        policies = [
            RetryPolicy(retry_on=ValueError, max_attempts=9),  # 首序 · 不命中
            RetryPolicy(retry_on=ConnectionError, max_attempts=2),  # 命中 ⇒ 其参数生效
        ]
        with pytest.raises(ConnectionError):
            _build(node, policy=policies).invoke({})
        assert calls["n"] == 2  # 第二策略的 max_attempts 生效（非首序的 9）


class TestAttemptEdge:
    """max_attempts 边界（E · tasks T017 ⑥）。"""

    def test_max_attempts_1_no_retry(self, monkeypatch) -> None:
        _patch_seams(monkeypatch)
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            raise ConnectionError("x")

        with pytest.raises(ConnectionError):
            _build(node, policy=RetryPolicy(max_attempts=1)).invoke({})
        assert calls["n"] == 1

    def test_max_attempts_0_first_failure_exhausts(self, monkeypatch) -> None:
        _patch_seams(monkeypatch)
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            raise ConnectionError("x")

        with pytest.raises(ConnectionError):
            _build(node, policy=RetryPolicy(max_attempts=0)).invoke({})
        assert calls["n"] == 1


class TestNodeAttemptObservability:
    """I-19 · node_attempt 逐尝试推进（1-indexed）+ first_attempt_time 恒定。"""

    def test_attempt_advances_and_time_constant(self, monkeypatch) -> None:
        _patch_seams(monkeypatch)
        seen: list[tuple[int, object]] = []

        def node(s, runtime):
            seen.append(
                (
                    runtime.execution_info.node_attempt,
                    runtime.execution_info.node_first_attempt_time,
                )
            )
            if len(seen) < 3:
                raise ConnectionError("x")
            return {"log": ["ok"]}

        app = _build(node, policy=RetryPolicy(max_attempts=3))
        app.invoke({})
        assert [a for a, _ in seen] == [1, 2, 3]  # 1-indexed 推进
        first = seen[0][1]
        assert isinstance(first, float)  # None → float（L-3 销账）
        assert all(t == first for _, t in seen)  # 跨重试恒定

    def test_no_policy_still_fills_first_attempt_time(self, monkeypatch) -> None:
        _patch_seams(monkeypatch)
        seen: list[object] = []

        def node(s, runtime):
            seen.append(runtime.execution_info.node_first_attempt_time)
            return {"log": ["ok"]}

        _build(node).invoke({})  # 无 retry_policy
        assert isinstance(seen[0], float)  # 上游 run_with_retry 无条件设置 ⇒ 同款


class TestInterruptBypass:
    """I-8 · interrupt 绕过重试（GraphInterrupt 直通 · 零重试）。"""

    def test_graph_interrupt_bypasses_retry(self, monkeypatch) -> None:
        sleeps = _patch_seams(monkeypatch)
        calls = {"n": 0}

        def node(s):
            calls["n"] += 1
            interrupt("need-human")

        from freegraph.persistence import MemorySaver

        b = StateGraph(_S)
        b.add_node("n", node, retry_policy=RetryPolicy(max_attempts=5))
        b.add_edge(START, "n")
        app = b.compile(checkpointer=MemorySaver())
        app.invoke({}, {"configurable": {"thread_id": "t-int-retry"}})  # 挂起（无异常）
        assert calls["n"] == 1  # 零重试
        assert sleeps == []
