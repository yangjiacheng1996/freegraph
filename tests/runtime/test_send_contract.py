# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B11F1 · ``Send`` 的 L1 契约与门面转出。"""

from __future__ import annotations

import dataclasses
import typing

import pytest

import freegraph.contracts as contracts
import freegraph.graph as facade
from freegraph.contracts import Command, Send, TimeoutPolicy


def test_send_is_defined_in_l1_and_reexported_by_the_facade() -> None:
    assert facade.Send is contracts.Send
    assert Send.__module__ == "freegraph.contracts.types"
    assert "Send" in contracts.__all__


def test_send_shape_mutability_and_hashability() -> None:
    positional = Send("worker", {"n": 1})
    keyword = Send(node="worker", arg={"n": 1})
    assert positional == keyword
    assert dataclasses.is_dataclass(Send)
    assert Send.__dataclass_params__.frozen is False
    positional.node = "other"
    assert positional.node == "other"

    assert hash(Send("w", 1)) == hash(Send("w", 1))
    with pytest.raises(TypeError):
        hash(Send("w", [1]))  # arg 不可哈希 ⇒ hash 也失败

    assert repr(Send("w", 1)) == "Send(node='w', arg=1)"
    with_timeout = Send("w", 1, timeout=1.5)
    assert with_timeout.timeout == TimeoutPolicy(run_timeout=1.5)
    assert "timeout=" in repr(with_timeout)


def test_command_goto_annotation_widened_to_include_send() -> None:
    hint = typing.get_type_hints(Command)["goto"]
    args = typing.get_args(hint)
    assert str in args
    assert Send in args
    assert type(None) in args


def test_command_goto_four_writings_are_distinguishable() -> None:
    """T099 · FR-026 / SC-024 —— 四写法载体值可区分（运行期同为「不跳转」）。"""
    assert Command().goto == ()
    assert Command(update={}).goto == ()
    assert Command(goto=None).goto is None
    assert Command(goto=()).goto == ()
