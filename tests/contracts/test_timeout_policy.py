# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B1F1 · ``TimeoutPolicy`` 的载体与 ``coerce`` 归一（FR-106 / SC-104 / I-18 / I-24）。"""

from __future__ import annotations

from dataclasses import FrozenInstanceError, fields
from datetime import timedelta

import pytest

from freegraph.contracts import TimeoutPolicy


def test_field_list_is_frozen() -> None:
    assert [f.name for f in fields(TimeoutPolicy)] == [
        "run_timeout",
        "idle_timeout",
        "refresh_on",
    ]


def test_is_frozen() -> None:
    policy = TimeoutPolicy(run_timeout=1.0)
    with pytest.raises(FrozenInstanceError):
        policy.run_timeout = 2.0  # type: ignore[misc]


def test_coerce_none() -> None:
    assert TimeoutPolicy.coerce(None) is None


def test_coerce_float() -> None:
    assert TimeoutPolicy.coerce(1.5) == TimeoutPolicy(run_timeout=1.5)


def test_coerce_timedelta_normalizes_to_seconds() -> None:
    assert TimeoutPolicy.coerce(timedelta(seconds=2)) == TimeoutPolicy(run_timeout=2.0)


def test_coerce_empty_policy_is_none() -> None:
    assert TimeoutPolicy.coerce(TimeoutPolicy()) is None


def test_coerce_timedelta_field_normalizes() -> None:
    assert TimeoutPolicy.coerce(
        TimeoutPolicy(run_timeout=timedelta(seconds=2))
    ) == TimeoutPolicy(run_timeout=2.0)


@pytest.mark.parametrize("value", [0, -1, 0.0, -0.5])
def test_coerce_non_positive_raises(value: float) -> None:
    with pytest.raises(ValueError):
        TimeoutPolicy.coerce(value)


def test_coerce_rejects_invalid_refresh_on() -> None:
    with pytest.raises(ValueError):
        TimeoutPolicy.coerce(TimeoutPolicy(refresh_on="bogus"))  # type: ignore[arg-type]


def test_construction_does_not_validate_values() -> None:
    """构造期不做值校验——非法 ``refresh_on`` / 非正超时只在 ``coerce`` 拒绝。"""
    assert TimeoutPolicy(refresh_on="bogus").refresh_on == "bogus"  # type: ignore[arg-type]
    assert TimeoutPolicy(run_timeout=-1).run_timeout == -1
