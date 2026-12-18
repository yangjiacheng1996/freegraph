# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L4 持久化层 · **SQLite 异步载体**（B30F1 · Q4=A · 上游 ``sqlite/aio.py`` 同名对位）。

``AsyncSqliteSaver(SqliteSaver)`` / ``AsyncSqliteStore(SqliteStore)`` —— 独立同名
子类（Q4=A 裁决）；async 十法/六法实现在同步类上（IC-1 裁决 A：``@runtime_checkable``
协议接缝 · 同步 ``isinstance`` 判据零破坏），本模块仅继承 + 提供 async
``from_conn_string`` 上下文管理器对位。零逻辑复制 · 零第三方依赖。
"""

from __future__ import annotations

import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from .sqlite import SqliteSaver
from .sqlite_store import SqliteStore

__all__: list[str] = ["AsyncSqliteSaver", "AsyncSqliteStore"]


class AsyncSqliteSaver(SqliteSaver):
    """SQLite checkpointer 的异步同名类（继承同步类 async 十法）。"""

    @classmethod
    @asynccontextmanager
    async def from_conn_string(
        cls,
        conn_string: str,
        *,
        on_checkpoint: Any = None,
    ) -> AsyncIterator["AsyncSqliteSaver"]:
        conn = sqlite3.connect(conn_string, check_same_thread=False)
        try:
            yield cls(conn, on_checkpoint=on_checkpoint)
        finally:
            conn.close()


class AsyncSqliteStore(SqliteStore):
    """SQLite store 的异步同名类（继承同步类 async 六法）。"""

    @classmethod
    @asynccontextmanager
    async def from_conn_string(
        cls,
        conn_string: str,
        *,
        index: Any = None,
        ttl: dict | None = None,
    ) -> AsyncIterator["AsyncSqliteStore"]:
        conn = sqlite3.connect(
            conn_string,
            check_same_thread=False,
            isolation_level=None,
        )
        try:
            yield cls(conn, index=index, ttl=ttl)
        finally:
            conn.close()
