# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L4 持久化层 · **公开包**。

公开面（B31F1 本体五个符号 · ``SqliteStore`` 随 Phase 7.5 增量追加为第六个 ·
**2026-12-20 B15F1 增量追加 ``TypeCodec`` 为第九个** · X-11 · 只增不删）：

* :class:`MemorySaver` —— 进程内 checkpointer（开发 / 调试定位）；
* ``InMemorySaver`` —— ``MemorySaver`` 的同一对象别名；
* :class:`CheckpointTuple` —— ``get_tuple`` / ``list`` 的读侧载体；
* :class:`SqliteSaver` —— 磁盘持久化 checkpointer（B15F1 · 标准库 ``sqlite3``）；
* :class:`InMemoryStore` —— 零依赖内存 **store**（B31F1 · C20 六方法 ·
  上游 ``InMemoryStore`` 同构 · 跨 invocation 持久 · 进程内语义）；
* （Phase 7.5 追加）:class:`SqliteStore` —— 磁盘持久化 **store**（B31F1 增量 ·
  发起者 2026-12-13 裁决 B · 上游同步面**无依赖适配** · 跨进程持久 + TTL 真实面）；
* （2026-12-20 B15F1 增量追加）:class:`TypeCodec` —— **通用 duck-typed 持久化登记项**
  （不可变 · 配合 :meth:`SqliteSaver.with_registered_types` · 裁定 20 · X-11 ·
  门面 ``freegraph.graph`` **MUST NOT** 转出 · G18）。

⚠️ **B31F1 注记（2026-12-13 · 拆分而不删）**：store 与 checkpointer **正交**
（不与 ``MemorySaver`` / ``SqliteSaver`` 合并职责 · spec 边界 §8）；两 store
**不进门面** ``freegraph.graph``（Q1 裁决：上游亦非顶层导出 · ``MemorySaver``
先例）；``get_store()`` 进门面（Q4 追认 · 10→11）。

**依赖纪律**（L4）：只依赖 L1 ``freegraph.contracts`` + 标准库；MUST NOT import
L2 / L3 / L5；零第三方依赖、零环境变量、零出站。门面 ``freegraph.graph``
**MUST NOT** 转出本包符号（G18）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from ._types import CheckpointTuple, TypeCodec
from .aio import AsyncSqliteSaver, AsyncSqliteStore
from .memory import InMemorySaver, MemorySaver
from .sqlite import SqliteSaver
from .sqlite_store import SqliteStore
from .store import InMemoryStore

__all__ = [
    "MemorySaver",
    "InMemorySaver",
    "CheckpointTuple",
    "SqliteSaver",
    "InMemoryStore",
    "SqliteStore",
    "AsyncSqliteSaver",
    "AsyncSqliteStore",
    "TypeCodec",
]
