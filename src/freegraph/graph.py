# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""freegraph 的**唯一公开 API 门面**。

本模块是 freegraph 对外的**唯一入口**（FR-001）——用户从这里取到
``StateGraph`` / ``START`` / ``END`` / ``Command`` / ``Send`` / ``interrupt`` /
``RunConfig`` / ``get_stream_writer`` / ``MessagesState`` / ``add_messages`` 共
**10 个**符号（导出面清单的**手写**权威是
``specs/b2f2-public-api-facade/contracts/facade-api.md`` §0）。
⚠️ **B31F1 增量（2026-12-13 · 拆分而不删）**：门面 10 → **11** ——
+``get_store``（Q4 代决 + 追认 X-03 · ``get_stream_writer`` 先例：L2 私有模块
载体 ``runtime/_store_context.py`` + 门面直接转出 · 上游 ``langgraph.config``
同名公开 API 对位）。

**零实现体**（FR-006 · 门禁 G14）：本模块内**没有任何** ``class`` /
``def`` / ``async def`` 语句——只做**导出**与**常量**。
实现体住在门面包内的私有模块（``_stategraph``）、
**L2 执行内核层**（``freegraph.runtime._interrupt``）与契约层
（``freegraph.contracts``）⇒ 门面是 ARCH-4「公开 API 面只经由 L1
导出」的执行手段，也是未来接线时**唯一需要改 import 行**的地方。

.. note::
   **MUST NOT** 使用 ``from __future__ import annotations``——该 future import
   会留下名为 ``annotations`` 的**公开绑定**，直接破坏「公开名 == 清单（现恰
   10 个）」的判据（``data-model.md`` R-3 · research D-02）。

**层归属**：门面是**跨层单元**（层 =「—」）——它的导出面按定义横跨 L1–L3，
故它是 ARCH-1 的**唯一例外**（可 import L1–L3，仍**不得** import L4 持久化 /
L5 可观测 · 门禁 G17 / G18）。

**当前行为**：``StateGraph`` 的**建图环节已由 B6F1 接线**
（``add_node`` / ``add_edge`` / ``add_conditional_edges`` / ``validate``）；
``compile()`` **已交付**（**B7F2**）；``invoke()`` **已交付**（**B7F3**）；
``stream()`` **已交付**（**B8F2**）；``interrupt`` **已接线**（**B10F1**）；
``get_stream_writer`` **已接线**（**B8F2**）⇒ 其实现体在 **L2** 的
``freegraph.runtime._stream_context`` ⇒ 门面**模块级** import
（**ARCH-1 的唯一例外** ``facade-L1-L3`` ⇒ 门面 → L2 **合法** · 门禁
G17 / G18 恒绿）。

⚠️ **``Send`` 的类型定义住在 L1**（``freegraph/contracts/types.py`` · 与
``Command`` 同模块 · **B11F1**）⇒ 本门面从 **L1** 转出；``src/freegraph/_primitives.py``
已随 B11F1 删除。
"""

from ._stategraph import StateGraph
from .contracts import Command, MessagesState, RunConfig, Send
from .contracts.message import add_messages
from .runtime._interrupt import interrupt
from .runtime._stream_context import get_stream_writer
from .runtime._store_context import get_store

START = "__start__"
END = "__end__"

__all__ = [
    "StateGraph",
    "START",
    "END",
    "Send",
    "interrupt",
    "Command",
    "RunConfig",
    "get_stream_writer",
    # ── B2F2 增量（2026-12-06 · 门面 8 → 10 · G7=27 / G15=10）──
    "MessagesState",
    "add_messages",
    # ── B31F1 增量（2026-12-13 · 门面 10 → 11 · Q4 代决 + 追认 X-03 ·
    #    get_stream_writer 先例：L2 私有模块载体 + 门面直接转出）──
    "get_store",
]
