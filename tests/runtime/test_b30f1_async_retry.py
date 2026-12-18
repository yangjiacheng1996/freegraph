# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · async 重试 / 超时引擎单元测试（I-23 / I-25 · D-04 / D-10 单元侧）。"""

from __future__ import annotations

import asyncio

import pytest

from freegraph.contracts import RetryPolicy
from freegraph.contracts.errors import NodeTimeoutError
from freegraph.runtime import _async_retry as ar
from freegraph.runtime._retry import should_retry_on


def test_arun_with_retry_succeeds_after_failures() -> None:
    calls = {"n": 0}

    async def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise ConnectionError("retry")
        return "ok"

    out = asyncio.run(
        ar.arun_with_retry(
            flaky,
            [RetryPolicy(max_attempts=3, initial_interval=0.0, jitter=False)],
            name="n",
        )
    )
    assert out == "ok" and calls["n"] == 3


def test_arun_with_retry_exhaustion_passthrough() -> None:
    async def always():
        raise ValueError("nope")

    with pytest.raises(ValueError, match="nope"):
        asyncio.run(
            ar.arun_with_retry(
                always,
                [RetryPolicy(max_attempts=2, initial_interval=0.0, jitter=False)],
                name="n",
            )
        )


def test_non_retryable_passthrough_no_retry() -> None:
    calls = {"n": 0}

    async def bad():
        calls["n"] += 1
        raise ValueError("x")

    with pytest.raises(ValueError):
        asyncio.run(
            ar.arun_with_retry(
                bad,
                [RetryPolicy(max_attempts=3, initial_interval=0.0, jitter=False, retry_on=ConnectionError)],
                name="n",
            )
        )
    assert calls["n"] == 1


def test_on_attempt_advances_and_first_time_constant() -> None:
    seen: list[tuple[int, float]] = []

    async def bad():
        raise ConnectionError("x")

    def _on(attempt, first):
        seen.append((attempt, first))

    with pytest.raises(ConnectionError):
        asyncio.run(
            ar.arun_with_retry(
                bad,
                [RetryPolicy(max_attempts=3, initial_interval=0.0, jitter=False)],
                name="n",
                on_attempt=_on,
            )
        )
    assert [a for a, _ in seen] == [1, 2, 3]
    assert len({f for _, f in seen}) == 1


def test_sleep_seam_and_jitter(monkeypatch) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds):
        slept.append(seconds)

    monkeypatch.setattr(ar, "_asleep", fake_sleep)
    monkeypatch.setattr(ar, "_uniform", lambda a, b: 0.5)

    async def always():
        raise ConnectionError("x")

    with pytest.raises(ConnectionError):
        asyncio.run(
            ar.arun_with_retry(
                always,
                [RetryPolicy(max_attempts=2, initial_interval=1.0, jitter=True)],
                name="n",
            )
        )
    assert slept == [pytest.approx(1.5)]


def test_timeout_policy_run_timeout_raises_six_field_error() -> None:
    from freegraph.contracts.types import TimeoutPolicy

    async def slow():
        await asyncio.sleep(5)

    with pytest.raises(NodeTimeoutError) as exc:
        asyncio.run(
            ar._attempt_with_timeout(
                slow, TimeoutPolicy(run_timeout=0.03), name="node-a"
            )
        )
    err = exc.value
    assert err.kind == "run" and err.node == "node-a"
    assert err.elapsed >= 0.02 and err.run_timeout == 0.03
    assert not isinstance(err, TimeoutError)


def test_timeout_policy_idle_timeout_and_heartbeat_refresh() -> None:
    from freegraph.contracts.types import TimeoutPolicy

    async def slow_no_progress():
        await asyncio.sleep(5)

    with pytest.raises(NodeTimeoutError) as exc:
        asyncio.run(
            ar._attempt_with_timeout(
                slow_no_progress, TimeoutPolicy(idle_timeout=0.03), name="node-b"
            )
        )
    assert exc.value.kind == "idle"

    from freegraph.runtime._execution_info import get_heartbeat

    async def progressing():
        hb = get_heartbeat()
        for _ in range(5):
            await asyncio.sleep(0.02)
            hb()
        return "done"

    out = asyncio.run(
        ar._attempt_with_timeout(
            progressing,
            TimeoutPolicy(idle_timeout=0.05, refresh_on="heartbeat"),
            name="node-c",
        )
    )
    assert out == "done"


def test_should_retry_on_contract_unchanged() -> None:
    assert should_retry_on(RetryPolicy(), ConnectionError()) is True
    assert should_retry_on(RetryPolicy(), ValueError()) is False
