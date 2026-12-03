# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B1F1 · ``Interrupt`` 的上游载体与摘要对拍（FR-104 / SC-104 / I-19…I-21）。"""

from __future__ import annotations

import re

import pytest

from freegraph.contracts import Interrupt


def test_default_id_is_placeholder() -> None:
    assert Interrupt(value="v").id == "placeholder-id"


def test_positional_value_and_keyword_id() -> None:
    assert Interrupt("v", id="x").id == "x"


def test_from_ns_is_deterministic_and_32_hex() -> None:
    first = Interrupt.from_ns("v", "ns")
    second = Interrupt.from_ns("v", "ns")
    assert first.id == second.id
    assert re.fullmatch(r"[0-9a-f]{32}", first.id)


def test_interrupt_id_is_deprecated_alias() -> None:
    interrupt = Interrupt(value="v", id="x")
    with pytest.warns(DeprecationWarning):
        assert interrupt.interrupt_id == "x"


def test_is_mutable() -> None:
    interrupt = Interrupt(value="v")
    interrupt.value = "w"
    assert interrupt.value == "w"


def test_is_unhashable() -> None:
    with pytest.raises(TypeError):
        hash(Interrupt(value="v"))
