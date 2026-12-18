# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L4 持久化层 · **内存 checkpointer** —— 属 **B14F1**。

``MemorySaver`` 按 ``thread_id`` 分区保存**状态快照**与 **pending writes**，满足
L1 ``Checkpointer`` 的 **十三**个方法（2026-12-07 增量 · 裁定 14 —— 六 stub 全部
移除、**无一显式「未实现」失败 stub**）。它定位为**开发 / 调试**（与上游
``InMemorySaver`` 一致），不保证跨进程 / 跨重启；生产场景由 B15F1 的
``SqliteSaver`` 承担。

**依赖纪律**（L4）：只依赖 L1 ``freegraph.contracts`` + 标准库；MUST NOT import
L2 / L3 / L5；零第三方依赖、零环境变量、零出站。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import copy
from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any

from freegraph.contracts._delta import DeltaChannelHistory
from freegraph.contracts.types import RunConfig, StateSnapshot

from ._types import CheckpointTuple

__all__ = ["MemorySaver", "InMemorySaver"]


_WRITES_IDX_MAP = {
    "__error__": -1,
    "__scheduled__": -2,
    "__interrupt__": -3,
    "__resume__": -4,
}


@dataclass(frozen=True, slots=True)
class _StoredWrite:
    task_id: str
    channel: str
    value: Any
    task_path: str = ""
    idx: int = 0


@dataclass(frozen=True, slots=True)
class _StoredCheckpoint:
    snapshot: StateSnapshot
    metadata: dict[str, Any]
    created_at: str
    parent_config: RunConfig | None


@dataclass
class _ThreadStore:
    snapshots: dict[str, _StoredCheckpoint] = field(default_factory=dict)
    order: list[str] = field(default_factory=list)
    writes: dict[str, dict[tuple[str, int], _StoredWrite]] = field(
        default_factory=dict
    )
    next_seq: int = 1
    latest_id: str | None = None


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
    """**B27F1 · T017**：从 config 提取 ``checkpoint_ns``（缺键 / 空 / 非
    ``str`` ⇒ ``''`` = 既有行为逐字 · I-9 缺省零回归）。"""
    ns = _configurable(config).get("checkpoint_ns")
    return ns if isinstance(ns, str) else ""


def _as_tuple(value: Any) -> tuple[Any, ...]:
    if value is None:
        return ()
    if isinstance(value, tuple):
        return value
    return tuple(value)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemorySaver:
    """**进程内 checkpointer**（开发 / 调试定位）。

    存储模型：每个 ``thread_id`` 一份 :class:`_ThreadStore`；快照与 pending writes
    **分层**保存。所有公开方法在**每实例一把** ``threading.RLock`` 下串行化；
    ``on_checkpoint`` 在锁释放后调用，其异常被吞掉且不回滚已提交的快照。
    """

    def __init__(
        self,
        *,
        on_checkpoint: Any = None,
    ) -> None:
        if on_checkpoint is not None and not callable(on_checkpoint):
            raise TypeError("on_checkpoint must be callable or None")
        self._on_checkpoint = on_checkpoint
        self._lock = RLock()
        self._threads: dict[tuple[str, str], _ThreadStore] = {}
        # ⚠️ **2026-12-15 B27F1 增量（T017 · 拆分而不删）**：键 =
        # ``(thread_id, checkpoint_ns)`` —— ns 维度就位（I-9 · FR-007）；
        # 缺省 ``''`` = 既有行为逐字（存量零回归 · KEEP-4）。
        # 附加允许清单（``with_allowlist`` 携带 · X-12 / L-2 —— freegraph 无
        # msgpack serde ⇒ 本增量**只携带不消费**；作用面归 B15F1 · I-7）。
        self._extra_allowlist: tuple[tuple[str, ...], ...] = ()

    def _make_tuple(self, stored: _StoredCheckpoint, writes: Mapping[Any, _StoredWrite]) -> CheckpointTuple:
        pending = tuple(
            (item.task_id, item.channel, copy.deepcopy(item.value))
            for item in sorted(
                writes.values(),
                key=lambda item: (item.task_path, item.task_id, item.idx),
            )
        )
        scheduler = stored.metadata.get("scheduler")
        scheduler_copy = (
            copy.deepcopy(dict(scheduler))
            if isinstance(scheduler, Mapping)
            else {}
        )
        return CheckpointTuple(
            snapshot=copy.deepcopy(stored.snapshot),
            pending_writes=pending,
            scheduler=scheduler_copy,
        )

    def get_tuple(self, config: RunConfig) -> CheckpointTuple | None:
        thread_id = _require_thread_id(config)
        checkpoint_id = _checkpoint_id(config)
        ns = _checkpoint_ns(config)  # B27F1 · T017（I-9 寻址维度）
        with self._lock:
            store = self._threads.get((thread_id, ns))
            if store is None:
                return None
            target = checkpoint_id if checkpoint_id else store.latest_id
            if not target:
                return None
            stored = store.snapshots.get(str(target))
            if stored is None:
                return None
            writes = store.writes.get(str(target), {})
            return self._make_tuple(stored, writes)

    def list(
        self,
        config: RunConfig | None = None,
        *,
        filter: Mapping[str, Any] | None = None,
        before: RunConfig | None = None,
        limit: int | None = None,
    ) -> Iterator[CheckpointTuple]:
        if config is None:
            thread_id = None
        else:
            thread_id = _require_thread_id(config)

        if limit is not None and limit <= 0:
            return iter(())

        checkpoint_filter = _checkpoint_id(config)
        before_id = _checkpoint_id(before)

        with self._lock:
            # B27F1 · T017（I-9）：``config is None`` ⇒ 全量（thread, ns）；
            # 指定 thread ⇒ ``(thread, ns)``（ns 缺键 / 空 ⇒ ``''`` = 根维度 ·
            # 既有行为逐字）。
            if config is None:
                items = [(key[0], key[1], store) for key, store in self._threads.items()]
            else:
                store = self._threads.get((thread_id, _checkpoint_ns(config)))
                items = (
                    [(thread_id, _checkpoint_ns(config), store)]
                    if store is not None
                    else []
                )
            results: list[CheckpointTuple] = []
            remaining = limit
            for _key_thread, _ns, store in items:
                for checkpoint_id in sorted(store.snapshots.keys(), reverse=True):
                    if checkpoint_filter and checkpoint_id != checkpoint_filter:
                        continue
                    if before_id and checkpoint_id >= before_id:
                        continue
                    stored = store.snapshots[checkpoint_id]
                    metadata = stored.metadata
                    if filter and not all(
                        metadata.get(key) == value
                        for key, value in filter.items()
                    ):
                        continue
                    if remaining is not None:
                        remaining -= 1
                    results.append(
                        self._make_tuple(
                            stored,
                            store.writes.get(checkpoint_id, {}),
                        )
                    )
                    if remaining is not None and remaining <= 0:
                        return iter(results)
            return iter(results)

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

        values_copy = copy.deepcopy(dict(values))
        metadata_copy = copy.deepcopy(dict(metadata))
        # B27F1 · T017（I-9）：ns 维度（缺省 '' = 既有行为逐字）
        ns = _checkpoint_ns(config)

        with self._lock:
            store = self._threads.get((thread_id, ns))
            explicit = _configurable(config).get("checkpoint_id")
            explicit_id = (
                explicit if isinstance(explicit, str) and explicit else None
            )

            parent_config = None
            if explicit_id is not None:
                if store is None or explicit_id not in store.snapshots:
                    raise ValueError(
                        f"checkpoint_id {explicit_id!r} does not exist "
                        f"for thread {thread_id!r}"
                    )
                parent_config = store.snapshots[explicit_id].snapshot.config
            else:
                if store is None:
                    store = _ThreadStore()
                    self._threads[(thread_id, ns)] = store
                if store.latest_id is not None:
                    parent_config = store.snapshots[
                        store.latest_id
                    ].snapshot.config

            sequence = store.next_seq
            store.next_seq += 1
            checkpoint_id = f"{sequence:032d}"

            created_at = _now_iso()
            # B27F1 · T017（拆分而不删）：合成 config 加 ``checkpoint_ns`` 键
            # （原 ``{"checkpoint_id": …}`` · I-9 子层快照自描述）
            snapshot_config = RunConfig(
                thread_id=thread_id,
                configurable={
                    "checkpoint_id": checkpoint_id,
                    "checkpoint_ns": ns,
                },
            )
            snapshot = StateSnapshot(
                values=values_copy,
                next=_as_tuple(metadata_copy.get("next")),
                config=snapshot_config,
                metadata=metadata_copy,
                created_at=created_at,
                parent_config=parent_config,
                tasks=_as_tuple(metadata_copy.get("tasks")),
                interrupts=_as_tuple(metadata_copy.get("interrupts")),
            )
            stored = _StoredCheckpoint(
                snapshot=snapshot,
                metadata=metadata_copy,
                created_at=created_at,
                parent_config=parent_config,
            )
            store.snapshots[checkpoint_id] = stored
            store.order.append(checkpoint_id)
            store.latest_id = checkpoint_id

            # B27F1 · T017：返回值同带 ns（``_write_suspend`` 的
            # ``write_config = written`` 路径依赖 ⇒ put_writes 落同 ns 维度）
            result = RunConfig(
                thread_id=thread_id,
                configurable={
                    "checkpoint_id": checkpoint_id,
                    "checkpoint_ns": ns,
                },
            )

        callback = self._on_checkpoint
        if callback is not None:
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

        items: list[tuple[str, Any]] = []
        for item in writes:
            if not isinstance(item, (tuple, list)) or len(item) != 2:
                raise TypeError("writes must be a sequence of (channel, value)")
            channel, value = item
            if not isinstance(channel, str):
                raise TypeError("write channel must be a str")
            items.append((channel, copy.deepcopy(value)))

        with self._lock:
            # B27F1 · T017（I-9）：写入落 config 的 ns 维度
            store = self._threads.get((thread_id, _checkpoint_ns(config)))
            if store is None or str(checkpoint_id) not in store.snapshots:
                raise ValueError("checkpoint_id does not exist in this thread")
            bucket = store.writes.setdefault(str(checkpoint_id), {})
            for index, (channel, value) in enumerate(items):
                inner_index = _WRITES_IDX_MAP.get(channel, index)
                inner_key = (task_id, inner_index)
                if inner_index >= 0 and inner_key in bucket:
                    continue
                bucket[inner_key] = _StoredWrite(
                    task_id=task_id,
                    channel=channel,
                    value=value,
                    task_path=task_path,
                    idx=inner_index,
                )

    def delete_thread(self, thread_id: str) -> None:
        if not isinstance(thread_id, str):
            raise TypeError("thread_id must be a str")
        with self._lock:
            # B27F1 · T017：删除该 thread 的全部 ns 维度存储
            for key in [key for key in self._threads if key[0] == thread_id]:
                del self._threads[key]

    def delete_for_runs(self, run_ids: Sequence[str]) -> None:
        """按快照 ``metadata["run_id"]`` 删除归属这些 run 的全部快照及写入。

        **乙档 · 自研真实现**（裁定 14 第 3 条 · FR-104 · X-09）：上游
        ``InMemorySaver`` **未覆写**（基类只抛显式「未实现」失败 ·
        ``checkpoint/base/__init__.py:355-372``）⇒ 按上游 **docstring 语义规格**
        自研；差分判词 **`DIFF · 上游无实现`**（MUST NOT 记 SAME）。

        * 载体 = 快照 ``metadata`` 的 ``run_id`` 键（上游 ``CheckpointMetadata.run_id``
          · ``base/__init__.py:60-61``）；freegraph 运行期**不写**该键
          （``contracts/types.py:358``）⇒ 本方法是**能力面**，运行期填充归
          **B16F1**（spec L-4 / I-6）；
        * **幂等**（怪癖照抄）：空 ``run_ids`` / 无命中 ⇒ 无操作 · 不抛；
        * **隔离**：MUST NOT 影响其它 run / 其它线程；
        * 失败信号（X-10 · STRICTER）：``run_ids`` 非序列 / 元素非 ``str`` ⇒ ``TypeError``。
        """
        if isinstance(run_ids, (str, bytes)) or not isinstance(run_ids, Sequence):
            raise TypeError("run_ids must be a sequence of str")
        for item in run_ids:
            if not isinstance(item, str):
                raise TypeError("run_ids elements must be str")
        targets = set(run_ids)
        with self._lock:
            for store in self._threads.values():
                hit_ids = [
                    checkpoint_id
                    for checkpoint_id, stored in store.snapshots.items()
                    if stored.metadata.get("run_id") in targets
                ]
                for checkpoint_id in hit_ids:
                    del store.snapshots[checkpoint_id]
                    store.writes.pop(checkpoint_id, None)
                    if checkpoint_id in store.order:
                        store.order.remove(checkpoint_id)
                if store.snapshots:
                    store.latest_id = max(store.snapshots)
                else:
                    store.latest_id = None

    def copy_thread(self, source_thread_id: str, target_thread_id: str) -> None:
        """把 ``source`` 的**完整父链**（全部快照及其写入）复制到 ``target``。

        **乙档 · 自研真实现**（裁定 14 第 4 条 · FR-105 · X-09）：上游
        ``InMemorySaver`` **未覆写**（``base/__init__.py:374-396``）⇒ 按上游
        docstring **硬要求**自研——只复制头快照 ⇒ target 的 DeltaChannel 状态
        **不可重建**（无路径回到 ``_DeltaSnapshot`` 祖先）。

        * 保留原 ``checkpoint_id`` 与**父链指向**；pending writes 按
          ``(task_id, WRITES_IDX_MAP)`` 去重键一并复制；值**深拷贝**（FR-017）；
        * ``target`` 的顺位 id 计数器**独立初始化**（≥ 已复制最大 id + 1）⇒
          复制后 source / target 都可继续写入而不串扰、不覆盖；
        * **幂等**（怪癖照抄）：``source`` 不存在 ⇒ 无操作 · 不抛；
        * **同线程**：``source == target`` ⇒ **无操作**（X-13 · freegraph 自创语义
          —— 上游恒抛异常、走不到此分支 ⇒ 判词 ``DIFF · 上游无对位``）；
        * 失败信号（X-10）：非 ``str`` 参数 ⇒ ``TypeError``。
        """
        if not isinstance(source_thread_id, str):
            raise TypeError("source_thread_id must be a str")
        if not isinstance(target_thread_id, str):
            raise TypeError("target_thread_id must be a str")
        if source_thread_id == target_thread_id:
            return  # X-13 · 无操作（MUST NOT 字面自复制 · MUST NOT 报错）
        with self._lock:
            # B27F1 · T017：复制 source 的**全部 ns 维度**（根 + 子层 ·
            # 「完整父链」语义在 ns 维度的推广 · 各 ns 独立保留）
            source_keys = [
                key
                for key in self._threads
                if key[0] == source_thread_id
            ]
            if not source_keys:
                return  # 幂等 · 无操作
            for source_key in source_keys:
                ns = source_key[1]
                source = self._threads[source_key]
                target = self._threads.get((target_thread_id, ns))
                if target is None:
                    target = _ThreadStore()
                    self._threads[(target_thread_id, ns)] = target
                for checkpoint_id, stored in source.snapshots.items():
                    target.snapshots[checkpoint_id] = _StoredCheckpoint(
                        snapshot=copy.deepcopy(stored.snapshot),
                        metadata=copy.deepcopy(stored.metadata),
                        created_at=stored.created_at,
                        parent_config=stored.parent_config,
                    )
                    target.order.append(checkpoint_id)
                    bucket = source.writes.get(checkpoint_id)
                    if bucket:
                        target.writes[checkpoint_id] = {
                            key: _StoredWrite(
                                task_id=write.task_id,
                                channel=write.channel,
                                value=copy.deepcopy(write.value),
                                task_path=write.task_path,
                                idx=write.idx,
                            )
                            for key, write in bucket.items()
                        }
                if target.snapshots:
                    highest = max(int(item) for item in target.snapshots)
                    target.next_seq = max(target.next_seq, highest + 1)
                    target.latest_id = max(target.snapshots)

    def get_next_version(self, current: int | None, channel: None = None) -> int:
        if current is None:
            return 1
        if isinstance(current, bool) or not isinstance(current, int):
            raise TypeError("current must be an int or None")
        return current + 1

    # ── 2026-12-07 B14F1 增量 · 五新法真实现（裁定 14 · spec FR-101…FR-109）──
    # 上游 ``InMemorySaver`` 实况（2026-12-07 重测 · ``checkpoint/memory/__init__.py``
    # 全 707 行）：``get`` / ``get_delta_channel_history`` / ``with_allowlist`` /
    # ``config_specs`` 走基类实现或覆写（甲档 ⇒ 上游同构）；``delete_for_runs`` /
    # ``copy_thread`` / ``prune`` **未覆写**（乙档 ⇒ 按上游 docstring 语义规格自研 ·
    # X-09）。**MUST NOT 保留任何显式「未实现」失败 stub**（SC-101 ·
    # 判词口径 = 源码文本零出现 · quickstart §16 ①）。

    @property
    def config_specs(self) -> list:
        # 上游缺省同款（返回空列表 · ``base/__init__.py:241-248``）⇒
        # **实证结论：缺省即真实现**（裁定 14 第 2 条 · FR-103）。
        # ⚠️ MUST NOT 改为抛异常：它是 **property**，CPython 3.11 的
        # ``runtime_checkable.__instancecheck__`` 做实例级 hasattr（触发 getter ·
        # ``hasattr`` 只吞 ``AttributeError``）⇒ getter 抛异常会连带炸掉
        # ``isinstance`` 与 ``compile(checkpointer=...)``（research D-26 补记）。
        return []

    def get(self, config: RunConfig) -> StateSnapshot | None:
        """委托 :meth:`get_tuple`：命中 ⇒ 返回其 ``.snapshot``；未命中 ⇒ ``None``。

        **甲档 · 上游同构**（裁定 14 第 1 条 · FR-102 · 第二轮 Q2 = A 订正）：
        上游 ``get`` 返回 ``value.checkpoint``（``Checkpoint`` · 7 字段 TypedDict ·
        ``base/__init__.py:250-258``）；freegraph 的**逐字段对位物**是 L1
        ``StateSnapshot``（``channel_values``↔``values`` · ``channel_versions`` /
        ``versions_seen``↔``scheduler`` 同名键 · ``id``↔``config.configurable["checkpoint_id"]``
        · ``ts``↔``created_at``）。未命中 ⇒ ``None``（**不抛**）。
        """
        found = self.get_tuple(config)
        return found.snapshot if found is not None else None

    def prune(
        self, thread_ids: Sequence[str], *, strategy: str = "keep_latest"
    ) -> None:
        """按策略裁剪指定线程的快照。

        **乙档 · 自研真实现**（裁定 14 第 5 条 · FR-106 / FR-107 · X-09）：
        上游 ``InMemorySaver`` **未覆写**（``base/__init__.py:398-439``）⇒ 按上游
        docstring 语义规格自研。

        * ``"keep_latest"`` ⇒ 每线程**只保留最新**快照（含其 pending writes）；
          ``"delete"`` ⇒ **删除全部**；其它值 ⇒ ``ValueError``（X-10 · STRICTER）；
        * **DeltaChannel 安全策略**（上游三条中取**第三条**「跳过使用了
          DeltaChannel 的线程」· research D-22）：判定依据 = 快照
          ``metadata["scheduler"]`` 的 **``delta_channels`` 键**（加性新键 ·
          data-model EM-16 · 写入方 = 调度侧（⚠️ 2026-12-15 重读：落点 =
          L2 ``SchedulerState.to_checkpoint`` 账本键 · owner = **B27F1**
          （Q6 裁定 2026-12-14 · 双归属收敛 · F5）· spec I-10 / L-3）——
          本方法**只读**该键、MUST NOT 解释其内容；
        * **保守缺省**（K-11 安全底线）：该键**缺席 ⇒ 跳过该线程**
          （无法判定 ⇒ 不动 · MUST NOT 静默裁剪 ⇒ 静默丢失事件数 == 0）；
        * **原子性**（FR-031 口径）：裁剪在锁内一次完成，MUST NOT 留下
          「有快照无父链」的悬挂写入（快照与其写入桶同删）。
        """
        if strategy not in ("keep_latest", "delete"):
            raise ValueError(
                "strategy must be 'keep_latest' or 'delete' "
                f"(got {strategy!r})"
            )
        if isinstance(thread_ids, (str, bytes)) or not isinstance(thread_ids, Sequence):
            raise TypeError("thread_ids must be a sequence of str")
        for item in thread_ids:
            if not isinstance(item, str):
                raise TypeError("thread_ids elements must be str")
        with self._lock:
            # B27F1 · T017（I-9）：按 ``(thread, ns)`` 维度独立裁剪
            # （各 ns 一个存储单元 · 判定 / keep_latest / delete 逐单元同款）。
            for thread_id in thread_ids:
                thread_keys = [
                    key for key in self._threads if key[0] == thread_id
                ]
                for key in thread_keys:
                    store = self._threads[key]
                    if self._thread_delta_channels_verdict(store) is not False:
                        # None（键缺席 ⇒ 无法判定）/ True（在用）⇒ 一律跳过（保守缺省）
                        continue
                    if strategy == "delete":
                        del self._threads[key]
                        continue
                    # keep_latest：只保留最新快照（id 零填充 ⇒ 字典序 == 数值序）
                    if not store.snapshots:
                        continue
                    latest_id = max(store.snapshots)
                    for checkpoint_id in list(store.snapshots):
                        if checkpoint_id != latest_id:
                            del store.snapshots[checkpoint_id]
                            store.writes.pop(checkpoint_id, None)
                    store.order = [
                        item for item in store.order if item in store.snapshots
                    ]
                    store.latest_id = latest_id

    @staticmethod
    def _thread_delta_channels_verdict(store: _ThreadStore) -> bool | None:
        """``prune`` 的 DeltaChannel 判定（FR-107 · **只读** ``delta_channels`` 键）。

        返回 ``True``（线程在用 DeltaChannel · 有非空 ``delta_channels``）/
        ``False``（明确未用 · 所有含键快照的该键均为空）/
        ``None``（**键缺席** ⇒ 无法判定 ⇒ 调用方按保守缺省跳过）。
        """
        seen = False
        for stored in store.snapshots.values():
            scheduler = stored.metadata.get("scheduler")
            if isinstance(scheduler, Mapping) and "delta_channels" in scheduler:
                seen = True
                if scheduler["delta_channels"]:
                    return True
        return False if seen else None

    def get_delta_channel_history(
        self, *, config: RunConfig, channels: Sequence[str]
    ) -> Mapping[str, DeltaChannelHistory]:
        """走父链返回每通道的 ``{writes, seed?}``（**甲档 · 上游同构**）。

        逐字同构上游 ``checkpoint/base/__init__.py:649-676`` 的返回契约
        （FR-108 · Beta · DR-7）：

        * 每通道一条 ``{writes, seed?}``；``writes`` **旧→新**
          （各祖先的 ``pending_writes`` 逆序累积后整体 ``reversed``）；
        * ``seed`` **仅在命中最近有值祖先时出现**（MUST NOT 写 ``None``）；
          freegraph 读**稀疏状态 ``snapshot.values``** 作上游
          ``checkpoint["channel_values"]`` 的等价物（**X-11** · 载体差异）；
        * 走 **``parent_config``**（**非** ``list(before=)``）⇒ 分叉线程只有
          **在路径上**的祖先参与；每祖先**只访问一次**；
        * **seed 祖先自身的 writes MUST 参与收集**（上游
          ``memory/__init__.py:161-166`` 同款）；
        * 空 ``channels`` ⇒ ``{}``（上游同款早退 · ``:648``）。

        **当前限制**（spec L-1 · 第二轮 Q4 = A）：写侧未接线前（blob 写入归
        B7F1 余量 / B27F1 · I-1）``seed`` **恒缺省**——差分 D-19 判词为
        「形状对拍、非值对拍」；``seed`` 值判据在接线后自动生效。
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
                        collected[channel].append(
                            (write[0], write[1], write[2])
                        )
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
    ) -> MemorySaver:
        """返回**浅克隆**并携带附加允许清单（**甲档 · 上游同构**）。

        同构上游 ``checkpoint/base/__init__.py:742-751``（FR-109）：

        * ``extra_allowlist`` 为空 ⇒ **返回 ``self``**（上游同款早退）；
        * 非空 ⇒ ``copy.copy`` **浅克隆**（存储容器**不**深拷贝 · 与原实例
          **共享**底层数据 —— 该行为**照抄上游**）。

        **当前限制**（spec L-2 · X-12）：freegraph **无 msgpack serde** ⇒ 本方法
        只交付**方法面**（浅克隆 + ``self`` 早退 + 携带清单），**无可观察的语义
        效果**；允许清单的实际作用面由 **B15F1** 的序列化职责兑现（I-7）。
        **MUST NOT 制造假效果**（SC-106「== 0」）。
        """
        if not extra_allowlist:
            return self
        clone = copy.copy(self)
        clone._extra_allowlist = tuple(extra_allowlist)
        return clone

    # ── B30F1 增量（2026-12-18 · async 十法 · 直接委托同步法）──

    async def aget(self, config: RunConfig) -> StateSnapshot | None:
        hit = await self.aget_tuple(config)
        return hit.snapshot if hit is not None else None

    async def aget_tuple(self, config: RunConfig) -> CheckpointTuple | None:
        return self.get_tuple(config)

    async def alist(
        self,
        config: RunConfig | None = None,
        *,
        filter: Mapping[str, Any] | None = None,
        before: RunConfig | None = None,
        limit: int | None = None,
    ) -> Any:
        for item in self.list(config, filter=filter, before=before, limit=limit):
            yield item

    async def aput(
        self,
        config: RunConfig,
        *,
        values: Mapping[str, Any],
        metadata: Mapping[str, Any],
    ) -> RunConfig:
        return self.put(config, values=values, metadata=metadata)

    async def aput_writes(
        self,
        config: RunConfig,
        *,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        return self.put_writes(
            config, writes=writes, task_id=task_id, task_path=task_path
        )

    async def adelete_thread(self, thread_id: str) -> None:
        return self.delete_thread(thread_id)

    async def adelete_for_runs(self, run_ids: Sequence[str]) -> None:
        return self.delete_for_runs(run_ids)

    async def acopy_thread(
        self, source_thread_id: str, target_thread_id: str
    ) -> None:
        return self.copy_thread(source_thread_id, target_thread_id)

    async def aprune(
        self, thread_ids: Sequence[str], *, strategy: str = "keep_latest"
    ) -> None:
        return self.prune(thread_ids, strategy=strategy)

    async def aget_delta_channel_history(
        self, *, config: RunConfig, channels: Sequence[str]
    ) -> Mapping[str, DeltaChannelHistory]:
        return self.get_delta_channel_history(config=config, channels=channels)


InMemorySaver = MemorySaver
