# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B1F1 · §E1 摘要对拍：``Interrupt.from_ns`` 与 B10F1 ``make_interrupt_id`` 同算法。

本用例放在 ``tests/runtime/`` 而不是 ``tests/contracts/``：它需要 import
``freegraph.runtime._interrupt``，而契约层的架构门禁禁止 ``tests/contracts``
出现内部层 import。**不改运行期**，只做对拍。
"""

from __future__ import annotations

from freegraph.contracts import Interrupt
from freegraph.runtime._interrupt import make_interrupt_id


def test_from_ns_matches_b10f1_digest() -> None:
    ns = "node:abc"
    assert Interrupt.from_ns("v", ns).id == make_interrupt_id(ns)
