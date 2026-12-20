# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L4 持久化层 · **SQLite checkpointer** —— 属 **B15F1**。

``SqliteSaver`` 用标准库 ``sqlite3`` 把 checkpoint（快照 + pending writes）落到
本地文件或 ``:memory:``，满足 L1 ``Checkpointer`` 的 **十三**个方法（2026-12-08
B15F1 增量 · spec 裁定 15 —— **六 stub 全部移除、无一显式「未实现」失败 stub**；
乙档三法自研 · 沿 B14F1 X-09 判词 · 语义母版 = ``MemorySaver`` 逐法同款）；
定位是 freegraph **面向真实使用的默认后端**（零第三方依赖、零配置、可跨重启）。

**核心口径**（详见 ``specs/b15f1-sqlite-saver-state-history/spec.md``）：

* **B14F1 冻结面逐字复用**：``put`` / ``put_writes`` 关键字、``CheckpointTuple``
  三字段、checkpoint 顺位 id（每线程 ``f"{n:032d}"``）、``.pending_writes`` 按
  ``(task_path, task_id, idx)`` 升序、``context`` 不持久化（**= 上游同款** · 2026-11-26 实测）；
* **上游同款连接模型**：单连接 + 每实例一把 ``threading.Lock`` +
  ``check_same_thread=False`` + ``PRAGMA journal_mode=WAL``；支持 ``:memory:``；
* **序列化**：标准库 ``json``（``._json``）；``__interrupt__`` 走 channel-aware 投影；
  不可序列化 ⇒ ``TypeError`` 且**零写入**；
* **失败信号**：``sqlite3.Error`` 子类**原样传播**，单次写操作原子回滚。

**依赖纪律**（L4）：只依赖 L1 ``freegraph.contracts`` + 标准库；MUST NOT import
L2 / L3 / L5；零第三方依赖、零环境变量、零出站。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import asyncio
import copy
import json
import re
import sqlite3
import threading
from collections.abc import Collection, Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

from freegraph.contracts._delta import DeltaChannelHistory, _DeltaSnapshot
from freegraph.contracts.types import Interrupt, RunConfig, StateSnapshot

from . import _json
from ._types import CheckpointTuple, TypeCodec
from .memory import _WRITES_IDX_MAP

__all__ = ["SqliteSaver"]


_FILTER_KEY_RE = re.compile(r"^[a-zA-Z0-9_.-]+$")


def _delta_channels_verdict(rows: Sequence[Sequence[Any]]) -> bool | None:
    """``prune`` 的 DeltaChannel 判定（spec FR-107 · **只读** ``delta_channels`` 键）。

    语义母版 = ``MemorySaver._thread_delta_channels_verdict``（``memory.py:561``）。
    返回 ``True``（线程在用 DeltaChannel · 有非空 ``delta_channels``）/
    ``False``（明确未用 · 所有含键快照的该键均为空）/
    ``None``（**键缺席** ⇒ 无法判定 ⇒ 调用方按保守缺省跳过 · K-14）。

    ``rows`` = ``(checkpoint_id, state_metadata)`` 行序列（调用方已按线程取好）。
    """
    seen = False
    for row in rows:
        try:
            metadata = json.loads(row[1])
        except ValueError:
            metadata = None  # 损坏行 ⇒ 视为无键（不静默裁剪的保守方向由 None 兜底）
        scheduler = (
            metadata.get("scheduler") if isinstance(metadata, Mapping) else None
        )
        if isinstance(scheduler, Mapping) and "delta_channels" in scheduler:
            seen = True
            if scheduler["delta_channels"]:
                return True
    return False if seen else None


def _resolved_thread_id(config: Any) -> str | None:
    resolver = getattr(config, "resolved_thread_id", None)
    if callable(resolver):
        value = resolver()
        return value if isinstance(value, str) else None
    if isinstance(config, Mapping):
        configurable = config.get("configurable")
        if isinstance(configurable, Mapping):
            nested = configurable.get("thread_id")
            if isinstance(nested, str):
                return nested
        value = config.get("thread_id")
        return value if isinstance(value, str) else None
    return None


def _require_thread_id(config: Any) -> str:
    thread_id = _resolved_thread_id(config)
    if not thread_id:
        raise ValueError("config.configurable['thread_id'] is required")
    return thread_id


def _configurable(config: Any) -> Mapping[str, Any]:
    value = getattr(config, "configurable", None)
    if isinstance(value, Mapping):
        return value
    if isinstance(config, Mapping):
        value = config.get("configurable")
        if isinstance(value, Mapping):
            return value
    return {}


def _checkpoint_id(config: Any) -> Any:
    if config is None:
        return None
    return _configurable(config).get("checkpoint_id")


def _checkpoint_ns(config: Any) -> str:
    """**B27F1 · T018**：从 config 提取 ``checkpoint_ns``（缺键 / 空 / 非
    ``str`` ⇒ ``''`` = 既有行为逐字 · I-9 缺省零回归 · 表结构零改动 F-10）。"""
    ns = _configurable(config).get("checkpoint_ns")
    return ns if isinstance(ns, str) else ""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


_MISSING = object()


def _json_extract(data: Any, key: str) -> Any:
    """简化版 ``json_extract(data, '$.a.b')`` —— 点分路径逐层取值。"""
    current = data
    for part in key.split("."):
        if isinstance(current, Mapping) and part in current:
            current = current[part]
        else:
            return _MISSING
    return current


def _canonical(value: Any) -> str:
    return _json.dumps(value)


def _filter_value_matches(actual: Any, expected: Any) -> bool:
    """按上游 ``_metadata_predicate`` 的取值口径比较。"""
    if expected is None:
        return actual is _MISSING or actual is None
    if isinstance(expected, bool):
        target = 1 if expected else 0
        return actual is not _MISSING and actual == target
    if isinstance(expected, (dict, list)):
        if actual is _MISSING:
            return False
        try:
            return _canonical(actual) == _canonical(expected)
        except TypeError:
            return False
    return actual is not _MISSING and actual == expected


def _metadata_matches(metadata: Mapping[str, Any], predicate: Mapping[str, Any]) -> bool:
    for key, expected in predicate.items():
        if not _FILTER_KEY_RE.match(key):
            raise ValueError(f"Invalid filter key: {key!r}")
        actual = _json_extract(metadata, key)
        if not _filter_value_matches(actual, expected):
            return False
    return True


class SqliteSaver:
    """**SQLite checkpointer**（磁盘持久化 · 上游同步 saver 的零依赖移植）。"""

    def __init__(
        self,
        conn: sqlite3.Connection,
        *,
        on_checkpoint: Any = None,
    ) -> None:
        if on_checkpoint is not None and not callable(on_checkpoint):
            raise TypeError("on_checkpoint must be callable or None")
        self.conn = conn
        self._on_checkpoint = on_checkpoint
        self._lock = threading.Lock()
        self._setup_done = False
        # 2026-12-08 增量：序列化门禁的附加允许清单（spec 裁定 16 · FR-109）。
        # ``with_allowlist`` 浅克隆时替换；缺省空 ⇒ 门禁按「清单外不可表达形态
        # 显式失败」运行（纯 JSON 集恒可序列化 · 不因空清单收窄）。
        self._extra_allowlist: tuple[tuple[str, ...], ...] = ()
        # 2026-12-20 B15F1 增量：通用 duck-typed 登记表（spec 裁定 20 · FR-118 ·
        # X-11）。``with_registered_types`` 浅克隆时替换（**原实例零变化**）；缺省
        # 空 ⇒ 纯 JSON 快路径（FR-119 · 行为与 2026-12-08 基线逐字节一致）。
        self._registered_types: tuple[TypeCodec, ...] = ()
        self._registered_codecs: Any = _json._EMPTY_REGISTRY

    # ── 构造入口（上游同款）─────────────────────────────────────────

    @classmethod
    @contextmanager
    def from_conn_string(
        cls,
        conn_string: str,
        *,
        on_checkpoint: Any = None,
    ) -> Iterator["SqliteSaver"]:
        """用 ``sqlite3.connect(conn_string, check_same_thread=False)`` 打开，
        退出 ``with`` 时关闭连接（上游 ``closing`` 同款）。"""
        conn = sqlite3.connect(conn_string, check_same_thread=False)
        try:
            yield cls(conn, on_checkpoint=on_checkpoint)
        finally:
            conn.close()

    # ── setup / 事务 ────────────────────────────────────────────────

    def _ensure_setup(self) -> None:
        """首次操作建表（WAL + ``checkpoints`` / ``writes``）· 调用方持锁。"""
        if self._setup_done:
            return
        cursor = self.conn.cursor()
        try:
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS checkpoints ("
                " thread_id TEXT NOT NULL,"
                " checkpoint_ns TEXT NOT NULL DEFAULT '',"
                " checkpoint_id TEXT NOT NULL,"
                " parent_checkpoint_id TEXT,"
                " state_values TEXT NOT NULL,"
                " state_metadata TEXT NOT NULL,"
                " created_at TEXT NOT NULL,"
                " PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)"
                ")"
            )
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS writes ("
                " thread_id TEXT NOT NULL,"
                " checkpoint_ns TEXT NOT NULL DEFAULT '',"
                " checkpoint_id TEXT NOT NULL,"
                " task_id TEXT NOT NULL,"
                " idx INTEGER NOT NULL,"
                " task_path TEXT NOT NULL DEFAULT '',"
                " channel TEXT NOT NULL,"
                " value TEXT NOT NULL,"
                " PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)"
                ")"
            )
            self.conn.commit()
        except BaseException:
            self.conn.rollback()
            raise
        finally:
            cursor.close()
        self._setup_done = True

    def _snapshot_from_row(self, row: Sequence[Any]) -> tuple[StateSnapshot, dict[str, Any]]:
        thread_id = row[0]
        # B27F1 · T018（I-9）：ns 列（row[1]）入 config（子层快照自描述 ·
        # 与 MemorySaver.put 合成口径同款）
        ns = row[1] if isinstance(row[1], str) else ""
        checkpoint_id = row[2]
        parent_id = row[3]
        values = _json.decode_values(row[4], registry=self._registered_codecs)
        metadata = _json.decode_metadata(row[5], registry=self._registered_codecs)
        created_at = row[6]
        snapshot_config = RunConfig(
            thread_id=thread_id,
            configurable={
                "checkpoint_id": checkpoint_id,
                "checkpoint_ns": ns,
            },
        )
        parent_config = (
            RunConfig(
                thread_id=thread_id,
                configurable={
                    "checkpoint_id": parent_id,
                    "checkpoint_ns": ns,
                },
            )
            if parent_id
            else None
        )
        snapshot = StateSnapshot(
            values=values,
            next=tuple(metadata.get("next") or ()),
            config=snapshot_config,
            metadata=metadata,
            created_at=created_at,
            parent_config=parent_config,
            tasks=tuple(metadata.get("tasks") or ()),
            interrupts=tuple(metadata.get("interrupts") or ()),
        )
        return snapshot, metadata

    def _load_writes(
        self, thread_id: str, ns: str, checkpoint_id: str
    ) -> tuple[tuple[str, str, Any], ...]:
        # B27F1 · T018（I-9）：开列（原硬编码 ``checkpoint_ns=''`` ·
        # 缺省 '' 逐字 = 既有行为）
        cursor = self.conn.cursor()
        try:
            rows = cursor.execute(
                "SELECT task_id, channel, value FROM writes"
                " WHERE thread_id=? AND checkpoint_ns=? AND checkpoint_id=?"
                " ORDER BY task_path, task_id, idx",
                (thread_id, ns, checkpoint_id),
            ).fetchall()
        finally:
            cursor.close()
        return tuple(
            (task_id, channel, _json.decode_write_value(
                channel, value, registry=self._registered_codecs
            ))
            for task_id, channel, value in rows
        )

    def _make_tuple(
        self, row: Sequence[Any]
    ) -> CheckpointTuple:
        snapshot, metadata = self._snapshot_from_row(row)
        # B27F1 · T018：pending writes 按行内 ns 维度读取
        pending = self._load_writes(row[0], row[1] if isinstance(row[1], str) else "", row[2])
        scheduler = metadata.get("scheduler")
        scheduler_copy = copy.deepcopy(dict(scheduler)) if isinstance(scheduler, Mapping) else {}
        return CheckpointTuple(
            snapshot=copy.deepcopy(snapshot),
            pending_writes=pending,
            scheduler=scheduler_copy,
        )

    # ── 8 方法协议 ──────────────────────────────────────────────────

    def get_tuple(self, config: RunConfig) -> CheckpointTuple | None:
        thread_id = _require_thread_id(config)
        checkpoint_id = _checkpoint_id(config)
        ns = _checkpoint_ns(config)  # B27F1 · T018（I-9 开列）
        with self._lock:
            self._ensure_setup()
            cursor = self.conn.cursor()
            try:
                if checkpoint_id:
                    row = cursor.execute(
                        "SELECT * FROM checkpoints"
                        " WHERE thread_id=? AND checkpoint_ns=? AND checkpoint_id=?",
                        (thread_id, ns, str(checkpoint_id)),
                    ).fetchone()
                else:
                    row = cursor.execute(
                        "SELECT * FROM checkpoints"
                        " WHERE thread_id=? AND checkpoint_ns=?"
                        " ORDER BY checkpoint_id DESC LIMIT 1",
                        (thread_id, ns),
                    ).fetchone()
            finally:
                cursor.close()
            if row is None:
                return None
            return self._make_tuple(row)

    def list(
        self,
        config: RunConfig | None = None,
        *,
        filter: Mapping[str, Any] | None = None,
        before: RunConfig | None = None,
        limit: int | None = None,
    ) -> Iterator[CheckpointTuple]:
        if filter is not None and not isinstance(filter, Mapping):
            raise TypeError("filter must be a Mapping or None")
        if before is not None and not isinstance(before, (RunConfig, Mapping)):
            raise TypeError("before must be a RunConfig, Mapping, or None")
        if limit is not None and (isinstance(limit, bool) or not isinstance(limit, int)):
            raise TypeError("limit must be an int or None")
        if filter is not None:
            for key in filter:
                if not isinstance(key, str) or not _FILTER_KEY_RE.match(key):
                    raise ValueError(f"Invalid filter key: {key!r}")

        thread_id = None if config is None else _require_thread_id(config)
        if limit is not None and limit <= 0:
            return iter(())

        checkpoint_filter = _checkpoint_id(config)
        before_id = _checkpoint_id(before)

        with self._lock:
            self._ensure_setup()
            cursor = self.conn.cursor()
            try:
                # B27F1 · T018（I-9 开列）：指定 thread ⇒ ``(thread, ns)``
                # （ns 缺键 / 空 ⇒ '' = 根维度 · 既有行为逐字）；
                # ``config is None`` ⇒ 全量 ``(thread, ns)`` 对。
                if thread_id is not None:
                    pairs = [(thread_id, _checkpoint_ns(config))]
                else:
                    pairs = [
                        (row[0], row[1])
                        for row in cursor.execute(
                            "SELECT thread_id, checkpoint_ns FROM checkpoints"
                            " GROUP BY thread_id, checkpoint_ns"
                            " ORDER BY MIN(rowid)"
                        ).fetchall()
                    ]
                results: list[CheckpointTuple] = []
                remaining = limit
                for current_thread, current_ns in pairs:
                    rows = cursor.execute(
                        "SELECT * FROM checkpoints"
                        " WHERE thread_id=? AND checkpoint_ns=?"
                        " ORDER BY checkpoint_id DESC",
                        (current_thread, current_ns),
                    ).fetchall()
                    for row in rows:
                        cid = row[2]
                        if checkpoint_filter and cid != str(checkpoint_filter):
                            continue
                        if before_id and cid >= str(before_id):
                            continue
                        if filter:
                            metadata = _json.decode_metadata(
                                row[5], registry=self._registered_codecs
                            )
                            if not _metadata_matches(metadata, filter):
                                continue
                        if remaining is not None:
                            remaining -= 1
                        results.append(self._make_tuple(row))
                        if remaining is not None and remaining <= 0:
                            return iter(results)
                return iter(results)
            finally:
                cursor.close()

    def put(
        self,
        config: RunConfig,
        *,
        values: Mapping[str, Any],
        metadata: Mapping[str, Any],
    ) -> RunConfig:
        thread_id = _require_thread_id(config)
        if not isinstance(values, Mapping):
            raise TypeError("values must be a Mapping")
        if not isinstance(metadata, Mapping):
            raise TypeError("metadata must be a Mapping")

        values_json = _json.encode_values(
            values,
            extra_allowlist=self._extra_allowlist,
            registry=self._registered_codecs,
        )
        metadata_json = _json.encode_metadata(
            metadata, registry=self._registered_codecs
        )
        explicit = _checkpoint_id(config)
        explicit_id = explicit if isinstance(explicit, str) and explicit else None
        # B27F1 · T018（I-9 开列 · 缺省 '' = 既有行为逐字）
        ns = _checkpoint_ns(config)
        parent_id: str | None = None

        with self._lock:
            self._ensure_setup()
            cursor = self.conn.cursor()
            try:
                max_row = cursor.execute(
                    "SELECT MAX(checkpoint_id) FROM checkpoints"
                    " WHERE thread_id=? AND checkpoint_ns=?",
                    (thread_id, ns),
                ).fetchone()
                max_id = max_row[0] if max_row else None
                parent_id = max_id
                if explicit_id is not None:
                    exists = cursor.execute(
                        "SELECT 1 FROM checkpoints"
                        " WHERE thread_id=? AND checkpoint_ns=? AND checkpoint_id=?",
                        (thread_id, ns, explicit_id),
                    ).fetchone()
                    if exists is None:
                        raise ValueError(
                            f"checkpoint_id {explicit_id!r} does not exist "
                            f"for thread {thread_id!r}"
                        )
                    parent_id = explicit_id
                sequence = int(max_id) + 1 if max_id else 1
                checkpoint_id = f"{sequence:032d}"
                created_at = _now_iso()
                cursor.execute(
                    "INSERT INTO checkpoints"
                    " (thread_id, checkpoint_ns, checkpoint_id, parent_checkpoint_id,"
                    "  state_values, state_metadata, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        thread_id,
                        ns,
                        checkpoint_id,
                        parent_id,
                        values_json,
                        metadata_json,
                        created_at,
                    ),
                )
                self.conn.commit()
            except BaseException:
                self.conn.rollback()
                raise
            finally:
                cursor.close()

        # B27F1 · T018：返回值 / 回调快照 config 同带 ns（与 MemorySaver
        # 同款 · ``_write_suspend`` 的 ``write_config = written`` 路径依赖）
        result = RunConfig(
            thread_id=thread_id,
            configurable={
                "checkpoint_id": checkpoint_id,
                "checkpoint_ns": ns,
            },
        )
        callback = self._on_checkpoint
        if callback is not None:
            snapshot = StateSnapshot(
                values=_json.decode_values(values_json, registry=self._registered_codecs),
                next=tuple(metadata.get("next") or ()),
                config=result,
                metadata=_json.decode_metadata(metadata_json, registry=self._registered_codecs),
                created_at=created_at,
                parent_config=(
                    RunConfig(
                        thread_id=thread_id,
                        configurable={
                            "checkpoint_id": parent_id,
                            "checkpoint_ns": ns,
                        },
                    )
                    if parent_id
                    else None
                ),
                tasks=tuple(metadata.get("tasks") or ()),
                interrupts=tuple(metadata.get("interrupts") or ()),
            )
            try:
                callback(copy.deepcopy(snapshot))
            except Exception:
                pass
        return result

    def put_writes(
        self,
        config: RunConfig,
        *,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        thread_id = _require_thread_id(config)
        configurable = _configurable(config)
        try:
            checkpoint_id = configurable["checkpoint_id"]
        except KeyError:
            raise KeyError("checkpoint_id") from None
        if not checkpoint_id:
            raise KeyError("checkpoint_id")
        if not isinstance(task_id, str):
            raise TypeError("task_id must be a str")
        if not task_id:
            raise ValueError("task_id must be non-empty")
        if not isinstance(task_path, str):
            raise TypeError("task_path must be a str")

        encoded: list[tuple[int, str, str]] = []
        for index, item in enumerate(writes):
            if not isinstance(item, (tuple, list)) or len(item) != 2:
                raise TypeError("writes must be a sequence of (channel, value)")
            channel, value = item
            if not isinstance(channel, str):
                raise TypeError("write channel must be a str")
            inner_index = _WRITES_IDX_MAP.get(channel, index)
            encoded.append(
                (
                    inner_index,
                    channel,
                    _json.encode_write_value(
                        channel,
                        value,
                        extra_allowlist=self._extra_allowlist,
                        registry=self._registered_codecs,
                    ),
                )
            )

        with self._lock:
            self._ensure_setup()
            cursor = self.conn.cursor()
            try:
                # B27F1 · T018（I-9 开列）：存在性检查与写入均落 ns 维度
                ns = _checkpoint_ns(config)
                exists = cursor.execute(
                    "SELECT 1 FROM checkpoints"
                    " WHERE thread_id=? AND checkpoint_ns=? AND checkpoint_id=?",
                    (thread_id, ns, str(checkpoint_id)),
                ).fetchone()
                if exists is None:
                    raise ValueError("checkpoint_id does not exist in this thread")
                for inner_index, channel, value_json in encoded:
                    verb = "INSERT OR REPLACE" if inner_index < 0 else "INSERT OR IGNORE"
                    cursor.execute(
                        f"{verb} INTO writes"
                        " (thread_id, checkpoint_ns, checkpoint_id, task_id, idx,"
                        "  task_path, channel, value)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            thread_id,
                            ns,
                            str(checkpoint_id),
                            task_id,
                            inner_index,
                            task_path,
                            channel,
                            value_json,
                        ),
                    )
                self.conn.commit()
            except BaseException:
                self.conn.rollback()
                raise
            finally:
                cursor.close()

    def delete_thread(self, thread_id: str) -> None:
        if not isinstance(thread_id, str):
            raise TypeError("thread_id must be a str")
        with self._lock:
            self._ensure_setup()
            cursor = self.conn.cursor()
            try:
                cursor.execute(
                    "DELETE FROM writes WHERE thread_id=?", (thread_id,)
                )
                cursor.execute(
                    "DELETE FROM checkpoints WHERE thread_id=?", (thread_id,)
                )
                self.conn.commit()
            except BaseException:
                self.conn.rollback()
                raise
            finally:
                cursor.close()

    def delete_for_runs(self, run_ids: Sequence[str]) -> None:
        """按快照 ``metadata["run_id"]`` 删除归属这些 run 的全部快照行及 writes 行。

        **乙档 · 自研真实现**（spec 裁定 15 第 2 条 · FR-104 · 沿 B14F1 X-09）：
        上游 ``SqliteSaver`` 3.1.1 **未覆写**（基类只抛 · 2026-12-08 uv 缓存实证）
        ⇒ 按上游 docstring 语义规格自研；**语义母版 = ``MemorySaver``
        （``memory.py:373``）逐法同款**，载体 = 行 + 事务。

        * 载体 = 快照 ``metadata`` 的 ``run_id`` 键（从 JSON ``state_metadata``
          列解析）；freegraph 运行期**不写**该键 ⇒ 本方法是**能力面**（L-2 ·
          运行期填充归 **B16F1**）；
        * **幂等**：空 ``run_ids`` / 无命中 ⇒ 无操作 · 不抛；
        * **隔离**：MUST NOT 影响其它 run / 其它线程；
        * 失败信号（沿 B14F1 X-10 · STRICTER）：``run_ids`` 非序列 / 元素非
          ``str`` ⇒ ``TypeError``；
        * **事务**（裁定 18 · FR-113）：每方法一个事务 · 失败 ``ROLLBACK`` ·
          无半成品。
        """
        if isinstance(run_ids, (str, bytes)) or not isinstance(run_ids, Sequence):
            raise TypeError("run_ids must be a sequence of str")
        for item in run_ids:
            if not isinstance(item, str):
                raise TypeError("run_ids elements must be str")
        targets = set(run_ids)
        if not targets:
            return  # 幂等 · 无操作
        with self._lock:
            self._ensure_setup()
            cursor = self.conn.cursor()
            try:
                # B27F1 · T018：行级 ns 维度（SELECT 带 ns · DELETE 按行删）
                rows = cursor.execute(
                    "SELECT thread_id, checkpoint_ns, checkpoint_id,"
                    " state_metadata FROM checkpoints"
                ).fetchall()
                hits: list[tuple[str, str, str]] = []
                for thread_id, ns, checkpoint_id, metadata_raw in rows:
                    try:
                        metadata = json.loads(metadata_raw)
                    except ValueError:
                        metadata = None  # 损坏行 ⇒ 不命中（不静默删）
                    run_id = (
                        metadata.get("run_id")
                        if isinstance(metadata, Mapping)
                        else None
                    )
                    if run_id in targets:
                        hits.append((thread_id, ns, checkpoint_id))
                for thread_id, ns, checkpoint_id in hits:
                    cursor.execute(
                        "DELETE FROM writes"
                        " WHERE thread_id=? AND checkpoint_ns=? AND checkpoint_id=?",
                        (thread_id, ns, checkpoint_id),
                    )
                    cursor.execute(
                        "DELETE FROM checkpoints"
                        " WHERE thread_id=? AND checkpoint_ns=? AND checkpoint_id=?",
                        (thread_id, ns, checkpoint_id),
                    )
                self.conn.commit()
            except BaseException:
                self.conn.rollback()
                raise
            finally:
                cursor.close()

    def copy_thread(self, source_thread_id: str, target_thread_id: str) -> None:
        """把 ``source`` 的**完整父链**（全部快照行 + 全部 writes 行）复制到 ``target``。

        **乙档 · 自研真实现**（spec 裁定 15 第 3 条 · FR-105 · 沿 B14F1 X-09）：
        上游 ``SqliteSaver`` 3.1.1 **未覆写**（2026-12-08 实证）⇒ 按上游 docstring
        **硬要求**（``checkpoint/base/__init__.py:388-396``）自研；**语义母版 =
        ``MemorySaver``（``memory.py:412``）逐法同款**。

        * **完整父链**：全部快照行（保留原 ``checkpoint_id`` 与父链指向）+
          全部 writes 行（只复制头快照 ⇒ target 的 DeltaChannel 状态不可重建）；
        * **计数器独立**：``put`` 的顺位 id = 目标线程自身 ``MAX+1`` ⇒ 复制后
          source / target 都可继续写入而不串扰、不覆盖（无需显式计数器）；
        * **幂等**：``source`` 不存在 ⇒ 无操作 · 不抛；
        * **同线程**：``source == target`` ⇒ **无操作**（沿 B14F1 X-13 ·
          MUST NOT 字面自复制 · MUST NOT 报错）；
        * 失败信号（沿 B14F1 X-10）：非 ``str`` 参数 ⇒ ``TypeError``；
        * **事务**（裁定 18 · FR-113）：每方法一个事务 · 失败 ``ROLLBACK``。
        """
        if not isinstance(source_thread_id, str):
            raise TypeError("source_thread_id must be a str")
        if not isinstance(target_thread_id, str):
            raise TypeError("target_thread_id must be a str")
        if source_thread_id == target_thread_id:
            return  # X-13 · 无操作（MUST NOT 字面自复制 · MUST NOT 报错）
        with self._lock:
            self._ensure_setup()
            cursor = self.conn.cursor()
            try:
                # B27F1 · T018：复制 source 的**全部 ns 维度**（根 + 子层 ·
                # 「完整父链」语义在 ns 维度的推广 · INSERT 已保留 ns 列）
                exists = cursor.execute(
                    "SELECT 1 FROM checkpoints"
                    " WHERE thread_id=? LIMIT 1",
                    (source_thread_id,),
                ).fetchone()
                if exists is None:
                    return  # 幂等 · 无操作
                cursor.execute(
                    "INSERT OR REPLACE INTO checkpoints"
                    " (thread_id, checkpoint_ns, checkpoint_id, parent_checkpoint_id,"
                    "  state_values, state_metadata, created_at)"
                    " SELECT ?, checkpoint_ns, checkpoint_id, parent_checkpoint_id,"
                    "  state_values, state_metadata, created_at"
                    " FROM checkpoints WHERE thread_id=?",
                    (target_thread_id, source_thread_id),
                )
                cursor.execute(
                    "INSERT OR REPLACE INTO writes"
                    " (thread_id, checkpoint_ns, checkpoint_id, task_id, idx,"
                    "  task_path, channel, value)"
                    " SELECT ?, checkpoint_ns, checkpoint_id, task_id, idx,"
                    "  task_path, channel, value"
                    " FROM writes WHERE thread_id=?",
                    (target_thread_id, source_thread_id),
                )
                self.conn.commit()
            except BaseException:
                self.conn.rollback()
                raise
            finally:
                cursor.close()

    def get_next_version(self, current: int | None, channel: None = None) -> int:
        if current is None:
            return 1
        if isinstance(current, bool) or not isinstance(current, int):
            raise TypeError("current must be an int or None")
        return current + 1

    # ── 2026-12-08 B15F1 增量 · 五新法真实现（spec 裁定 15 · FR-101…FR-109）──
    # ⚠️ **拆分而不删（历史注记）**：下方原为 2026-12-04 B2F1 增量的**过渡 stub**
    # （显式「未实现」失败 · 消息 owner 点名 B15F1 · research D-26），用于
    # 保住 ``isinstance(..., Checkpointer)`` 的结构判定。**2026-12-08 已交付真实现**
    # （本增量 · 六 stub 全部移除 · SC-101「源码文本零出现」）。
    # ⚠️ ``config_specs`` 的 **property 纪律**保留（research D-26 补记）：它是
    # **property**——CPython **3.11** 的 ``runtime_checkable.__instancecheck__``
    # 做**实例级 hasattr**（触发 getter）⇒ getter 抛异常会连带炸掉 ``isinstance``
    # 与 ``compile(checkpointer=...)`` ⇒ MUST 维持上游缺省同款 ``return []``。

    @property
    def config_specs(self) -> list:
        # 上游缺省同款（返回空列表 · ``checkpoint/base/__init__.py:241-248``）⇒
        # **缺省即真实现**（spec FR-103 · 与 ``MemorySaver`` 同款）。
        return []

    def get(self, config: RunConfig) -> StateSnapshot | None:
        """委托 :meth:`get_tuple`：命中 ⇒ 返回其 ``.snapshot``；未命中 ⇒ ``None``。

        **甲档 · 上游同构**（spec FR-102 · 上游基类 ``checkpoint/base/__init__.py:250-258``
        · sqlite saver 未覆写 ⇒ 走基类 · 2026-12-08 实证）；语义母版 =
        ``MemorySaver.get``（``memory.py:493``）。
        """
        found = self.get_tuple(config)
        return found.snapshot if found is not None else None

    def prune(
        self, thread_ids: Sequence[str], *, strategy: str = "keep_latest"
    ) -> None:
        """按策略裁剪指定线程的快照行（含其 writes 行）。

        **乙档 · 自研真实现**（spec 裁定 15 第 4 条 · FR-106 / FR-107 · 沿 B14F1
        X-09）：上游 ``SqliteSaver`` 3.1.1 **未覆写**（2026-12-08 实证）⇒ 按上游
        docstring 语义规格自研；**语义母版 = ``MemorySaver.prune``
        （``memory.py:506``）逐法同款**。

        * ``"keep_latest"`` ⇒ 每线程**只保留最新**快照（含其 writes 行）；
          ``"delete"`` ⇒ **删除全部**；其它值 ⇒ ``ValueError``（沿 B14F1 X-10）；
        * **DeltaChannel 安全策略**（上游三条中取第三条 · spec FR-107）：判定依据
          = 快照 ``metadata["scheduler"]`` 的 **``delta_channels`` 键**（只读 ·
          MUST NOT 解释内容 · MUST NOT 新增载体 · MUST NOT import L2）；
        * **保守缺省**（K-14 安全底线 · B14F1 K-11 同款）：该键**缺席 ⇒ 跳过该
          线程**（无法判定 ⇒ 不动 · 静默丢失事件数 == 0）；
        * **事务**（裁定 18 · FR-113）：每方法一个事务 · 失败 ``ROLLBACK`` ·
          MUST NOT 留下悬挂 writes 行。
        """
        if strategy not in ("keep_latest", "delete"):
            raise ValueError(
                "strategy must be 'keep_latest' or 'delete' "
                f"(got {strategy!r})"
            )
        if isinstance(thread_ids, (str, bytes)) or not isinstance(
            thread_ids, Sequence
        ):
            raise TypeError("thread_ids must be a sequence of str")
        for item in thread_ids:
            if not isinstance(item, str):
                raise TypeError("thread_ids elements must be str")
        with self._lock:
            self._ensure_setup()
            cursor = self.conn.cursor()
            try:
                # B27F1 · T018（I-9）：按 ``(thread, ns)`` 维度独立裁剪
                # （各 ns 一组行 · 判定 / keep_latest / delete 逐组同款）
                for thread_id in thread_ids:
                    ns_rows = cursor.execute(
                        "SELECT DISTINCT checkpoint_ns FROM checkpoints"
                        " WHERE thread_id=? ORDER BY checkpoint_ns",
                        (thread_id,),
                    ).fetchall()
                    for (ns,) in ns_rows:
                        rows = cursor.execute(
                            "SELECT checkpoint_id, state_metadata FROM checkpoints"
                            " WHERE thread_id=? AND checkpoint_ns=?",
                            (thread_id, ns),
                        ).fetchall()
                        if not rows:
                            continue  # 未知线程 ⇒ 无操作（幂等）
                        if _delta_channels_verdict(rows) is not False:
                            # None（键缺席 ⇒ 无法判定）/ True（在用）⇒ 一律跳过
                            continue
                        if strategy == "delete":
                            cursor.execute(
                                "DELETE FROM writes"
                                " WHERE thread_id=? AND checkpoint_ns=?",
                                (thread_id, ns),
                            )
                            cursor.execute(
                                "DELETE FROM checkpoints"
                                " WHERE thread_id=? AND checkpoint_ns=?",
                                (thread_id, ns),
                            )
                            continue
                        # keep_latest：只保留最新快照（id 零填充 ⇒ 字典序 == 数值序）
                        latest_id = max(row[0] for row in rows)
                        cursor.execute(
                            "DELETE FROM writes"
                            " WHERE thread_id=? AND checkpoint_ns=?"
                            " AND checkpoint_id<>?",
                            (thread_id, ns, latest_id),
                        )
                        cursor.execute(
                            "DELETE FROM checkpoints"
                            " WHERE thread_id=? AND checkpoint_ns=?"
                            " AND checkpoint_id<>?",
                            (thread_id, ns, latest_id),
                        )
                self.conn.commit()
            except BaseException:
                self.conn.rollback()
                raise
            finally:
                cursor.close()

    def get_delta_channel_history(
        self, *, config: RunConfig, channels: Sequence[str]
    ) -> Mapping[str, DeltaChannelHistory]:
        """走父链返回每通道的 ``{writes, seed?}``（**甲档 · 上游同构**）。

        逐字同构上游返回契约（``checkpoint/base/__init__.py:649-676`` · spec
        FR-108）；**语义母版 = ``MemorySaver.get_delta_channel_history``
        （``memory.py:578``）逐法同款**（父链走查 · ``parent_config`` 从行重建）：

        * 每通道一条 ``{writes, seed?}``；``writes`` **旧→新**；
        * ``seed`` **仅在命中最近有值祖先时出现**（MUST NOT 写 ``None``）；
          读**稀疏状态 ``snapshot.values``** 作上游 ``channel_values`` 等价物
          （沿 B14F1 X-11）；
        * 走 **``parent_config``**（非 ``list(before=)``）；每祖先只访问一次；
        * **seed 祖先自身的 writes 参与收集**；空 ``channels`` ⇒ ``{}``。

        **当前限制**（spec L-1）：~~写侧未接线前 ``seed`` **恒缺省**（blob 写入归
        B7F1 余量 / B27F1）⇒ 只验形状、不验值；值判据接线后自动生效。~~
        ⚠️ **2026-12-15 B27F1 重读（拆分而不删）**：写侧已交付（owner =
        **B27F1** · Q6 裁定 2026-12-14 · FR-029 · 双触发 + ``_DeltaSnapshot``
        blob + 计数器账本）⇒ ``seed`` **可真实可读**（命中最近有值祖先时）；
        「恒缺省」为接线前历史状态 · Sqlite 侧 serde 门禁边界见 §1 B15F1 行。
        """
        if not channels:
            return {}
        collected: dict[str, list[tuple[str, str, Any]]] = {
            channel: [] for channel in channels
        }
        seed_by_channel: dict[str, Any] = {}
        remaining = set(channels)
        target = self.get_tuple(config)
        cursor = target.snapshot.parent_config if target is not None else None
        while cursor is not None and remaining:
            ancestor = self.get_tuple(cursor)
            if ancestor is None:
                break
            if ancestor.pending_writes:
                for write in reversed(ancestor.pending_writes):
                    channel = write[1]
                    if channel in remaining:
                        collected[channel].append((write[0], write[1], write[2]))
            for channel in list(remaining):
                values = ancestor.snapshot.values
                if isinstance(values, Mapping) and channel in values:
                    seed_by_channel[channel] = values[channel]
                    remaining.discard(channel)
            cursor = ancestor.snapshot.parent_config
        result: dict[str, DeltaChannelHistory] = {}
        for channel in channels:
            entry: DeltaChannelHistory = {
                "writes": list(reversed(collected[channel]))
            }
            if channel in seed_by_channel:
                entry["seed"] = seed_by_channel[channel]
            result[channel] = entry
        return result

    def with_allowlist(
        self, extra_allowlist: Collection[tuple[str, ...]]
    ) -> SqliteSaver:
        """返回**浅克隆**并携带附加允许清单（**甲档方法面 · 作用面按裁定 16**）。

        同构上游 ``checkpoint/base/__init__.py:742-751``（spec FR-109）：

        * ``extra_allowlist`` 为空 ⇒ **返回 ``self``**（上游同款早退）；
        * 非空 ⇒ ``copy.copy`` **浅克隆**（``conn`` / 锁 / 存储句柄**共享** ·
          照抄上游）+ 携带 ``_extra_allowlist``。

        **实际作用面**（spec 裁定 16 · X-09 本 spec · I-7 / L-2 兑现）：JSON
        serde 的「**序列化门禁**」——``put`` / ``put_writes`` 序列化时，清单外且
        JSON 不可原生表达的形态（``_DeltaSnapshot``）⇒ ``TypeError`` 显式失败 +
        **零写入**；纯 JSON 可表达集**恒可序列化**（不因清单收窄）。落地后
        B14F1 的 SC-106 语义判据**自动生效**。**MUST NOT 制造假效果**。
        """
        if not extra_allowlist:
            return self
        clone = copy.copy(self)
        clone._extra_allowlist = tuple(extra_allowlist)
        return clone

    def with_registered_types(
        self, type_codecs: Collection[TypeCodec]
    ) -> SqliteSaver:
        """返回**浅克隆**并携带通用 duck-typed 登记表（裁定 20 · Q1=A · X-11）。

        语义仿 ``with_allowlist``（空早退 / 浅克隆 · 上游 ``base:750`` 同款）：

        * ``type_codecs`` 为空 ⇒ **返回 ``self``**（同款早退）；
        * 非空 ⇒ ``copy.copy`` **浅克隆**（``conn`` / 锁 / 存储句柄**共享** ·
          **原实例零变化**）+ 携带**独立登记表**（链式调用以当前表为基底并集
          追加 · 不覆盖原实例）。

        **登记面 = 校验面**（research D-29 · ``with_allowlist`` 的「未知条目忽略」
        PD-2 口径**不适用**）：参数非 ``Collection`` / ``None`` / 字符串 / 含非
        ``TypeCodec`` 元素 ⇒ ``TypeError``；重复登记（同 ``cls`` / 同 ``type_id``）
        或登记保留类型（``Interrupt`` / ``_DeltaSnapshot`` 及其子类）⇒ ``ValueError``；
        编 / 解码任一侧缺省鸭子协议不可用 ⇒ ``TypeError``（点名 ``cls``）。
        **不静默覆盖**（需替换 ⇒ 在新 saver 上登记）。

        与 ``with_allowlist`` **并行正交**（裁定 23）：登记即授权（不查询允许清单）；
        两方法任意顺序链式调用互不覆盖。
        """
        # ① 登记面 = 校验面（种类错误 ⇒ TypeError · research D-29）
        if (
            type_codecs is None
            or isinstance(type_codecs, (str, bytes))
            or not isinstance(type_codecs, Collection)
        ):
            raise TypeError("type_codecs must be a Collection[TypeCodec]")
        new_codecs = tuple(type_codecs)
        for codec in new_codecs:
            if not isinstance(codec, TypeCodec):
                raise TypeError(
                    f"type_codecs must contain only TypeCodec, "
                    f"got {type(codec).__name__}"
                )
        # ② 空集合 ⇒ 返回 self（仿 with_allowlist 早退）
        if not new_codecs:
            return self
        # ③ 合并 + 保留 / 重复校验（值错误 ⇒ ValueError · 原实例零变化）
        merged = self._registered_types + new_codecs
        seen_cls: set[type] = set()
        seen_ids: set[str] = set()
        for codec in merged:
            if issubclass(codec.cls, (Interrupt, _DeltaSnapshot)):
                raise ValueError(
                    f"cannot register reserved type {codec.cls.__name__} via "
                    "with_registered_types (dedicated channel: __interrupt__ / "
                    "with_allowlist)"
                )
            resolved_id = codec.resolved_type_id
            if codec.cls in seen_cls:
                raise ValueError(f"duplicate registration for type {codec.cls.__name__}")
            if resolved_id in seen_ids:
                raise ValueError(f"duplicate type_id {resolved_id!r}")
            seen_cls.add(codec.cls)
            seen_ids.add(resolved_id)
        # ④ 解析校验（编 / 解码任一侧缺鸭子协议 ⇒ TypeError · research D-30）
        resolved = _json._resolve_codecs(merged)
        # ⑤ 浅克隆 + 携带（原实例零变化 · conn / 锁共享）
        clone = copy.copy(self)
        clone._registered_types = merged
        clone._registered_codecs = resolved
        return clone

    # ── B30F1 增量（2026-12-18 · async 十法 · asyncio.to_thread 薄包装 · IC-1）──

    async def aget(self, config: RunConfig) -> StateSnapshot | None:
        return await asyncio.to_thread(self.get, config)

    async def aget_tuple(self, config: RunConfig) -> CheckpointTuple | None:
        return await asyncio.to_thread(self.get_tuple, config)

    async def alist(
        self,
        config: RunConfig | None = None,
        *,
        filter: Mapping[str, Any] | None = None,
        before: RunConfig | None = None,
        limit: int | None = None,
    ) -> Any:
        items = await asyncio.to_thread(
            lambda: list(
                self.list(config, filter=filter, before=before, limit=limit)
            )
        )
        for item in items:
            yield item

    async def aput(
        self,
        config: RunConfig,
        *,
        values: Mapping[str, Any],
        metadata: Mapping[str, Any],
    ) -> RunConfig:
        return await asyncio.to_thread(
            lambda: self.put(config, values=values, metadata=metadata)
        )

    async def aput_writes(
        self,
        config: RunConfig,
        *,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        return await asyncio.to_thread(
            lambda: self.put_writes(
                config, writes=writes, task_id=task_id, task_path=task_path
            )
        )

    async def adelete_thread(self, thread_id: str) -> None:
        return await asyncio.to_thread(self.delete_thread, thread_id)

    async def adelete_for_runs(self, run_ids: Sequence[str]) -> None:
        return await asyncio.to_thread(self.delete_for_runs, run_ids)

    async def acopy_thread(
        self, source_thread_id: str, target_thread_id: str
    ) -> None:
        return await asyncio.to_thread(
            self.copy_thread, source_thread_id, target_thread_id
        )

    async def aprune(
        self, thread_ids: Sequence[str], *, strategy: str = "keep_latest"
    ) -> None:
        return await asyncio.to_thread(
            lambda: self.prune(thread_ids, strategy=strategy)
        )

    async def aget_delta_channel_history(
        self, *, config: RunConfig, channels: Sequence[str]
    ) -> Mapping[str, DeltaChannelHistory]:
        return await asyncio.to_thread(
            lambda: self.get_delta_channel_history(config=config, channels=channels)
        )
