# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**外部实现夹具** —— 零内部依赖的可插拔能力实现样本。

本文件只允许 ``from freegraph.contracts import ...`` 与标准库 import
——架构门禁 **G2** 的「内部 import 档」扫 ``tests/contracts/**``（含本目录），
「第三方 import 档」扫本目录 ⇒ 夹具若引入 LangChain 家族或任何第三方包即报错。

存在的意义：让「协议可被外部实现」这条判据**可被静态扫描判定**，
而不是靠人读代码（research D-20）。

**全部方法 MUST 写全类型注解**——``mypy --strict`` 的
``disallow_untyped_defs`` 会把漏注解直接判错（SC-004）。
**参数名 MUST 与协议逐字相同**；返回类型自 **2026-12-07 B14F1 增量**（裁定 17 ·
IR-2）起**已冻结** ⇒ 夹具注解**跟随协议**收紧（``CheckpointTupleShape`` 为 L1
私有形状镜像 · typing-only）；其余**未冻结部分**（载荷 / 命名空间载体）
仍用 ``Any`` 占位，与协议侧保持一致。

**2026-12-21 修复记录（B14F1 增量 · spec R-17 · research D-37 · RED-20）**：
dev 组加入 ``mypy>=1.20`` 后本夹具由「恒 skip」转 ``--strict`` **真跑** ⇒
同批修复全部 **7 类 22 错**：① Checkpointer async 十法缺注解 ⇒ 按协议签名
逐字补全；② Store async 六法缺注解 ⇒ 同①；③ ``get_tuple`` 实现返回 ``dict``
与注解 ``CheckpointTupleShape | None`` 不符 ⇒ 改返回 ``_FixtureTuple``（符合
镜像的最小载体）；④ ``list`` 实现返回 ``list[str]`` 与
``Iterator[CheckpointTupleShape]`` 不符 ⇒ 同③；⑤ ``put`` 注解 ``-> RunConfig``
而实现 ``return None`` ⇒ 改返回 ``RunConfig``；⑥ ``delete_for_runs`` /
``copy_thread`` 引用未定义属性 ``_runs`` / ``_threads`` ⇒ ``__init__`` 补全；
⑦ ``get_next_version`` 注解 ``-> int`` 而实现 ``return str(...)`` ⇒ 改返回
``int``。修复纪律：**MUST NOT** ``# type: ignore`` 消错 · **MUST NOT** 把注解
放宽为 ``Any``（宪法 v1.14.0 · K-19）。
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from freegraph.contracts import (
    Checkpointer,
    RunConfig,
    Span,
    StateSnapshot,
    Store,
    TraceSink,
)
from freegraph.contracts._checkpoint_tuple import CheckpointTupleShape
from freegraph.contracts._delta import DeltaChannelHistory
from freegraph.contracts.store import Op, Result


@dataclass(frozen=True)
class _FixtureTuple:
    """符合 ``CheckpointTupleShape`` 的**最小载体**（仅夹具用 · 三只读属性）。

    2026-12-21 增量（裁定 19 连带 · research D-37 类③④）：镜像成员为**只读
    ``@property``** 后，``get_tuple`` / ``list`` 的返回值 MUST 是结构符合镜像
    的载体 —— 原实现返回 ``dict`` / ``list[str]`` 不过 ``mypy --strict``。
    """

    snapshot: StateSnapshot
    pending_writes: tuple[tuple[str, str, Any], ...]
    scheduler: dict[str, Any]


def _empty_snapshot() -> StateSnapshot:
    """最小 ``StateSnapshot``（8 字段全空 / 缺省 · **无业务含义** · 仅夹具用）。"""
    return StateSnapshot(
        values={},
        next=(),
        config=RunConfig(),
        metadata=None,
        created_at=None,
        parent_config=None,
        tasks=(),
        interrupts=(),
    )


async def _empty_history() -> AsyncIterator[CheckpointTupleShape]:
    """空历史的 async 迭代器（夹具 stub · 模块级私有）。

    2026-12-21 修复（RED-20 连带 · research D-37 类①的形态细化）：协议的
    ``alist`` 是**协程函数**（调用返回 ``Coroutine[..., AsyncIterator[...]]``）
    ⇒ **async generator 形态**（方法体直接 ``yield``）与协议在 mypy 结构检查下
    **不兼容**（已实证）⇒ 夹具改用「协程返回 async 迭代器」形态（调用方
    ``await alist(...)`` 的协议不变 · 空历史语义不变）。
    """
    if False:  # pragma: no cover —— 仅为保持 async generator 形态
        yield _FixtureTuple(
            snapshot=_empty_snapshot(),
            pending_writes=(),
            scheduler={},
        )


class InMemoryCheckpointer:
    """假 **Checkpointer** —— 内存字典存储 + 版本号自增。

    **不继承任何 freegraph 基类**——只靠「结构化子类型」满足协议，
    这正是「协议可被外部实现」的证明。
    """

    def __init__(self) -> None:
        """初始化内存存储。"""
        self._snapshots: dict[str, dict[str, Any]] = {}
        self._writes: dict[str, list[Any]] = {}
        self._versions: dict[str, int] = {}
        # 2026-12-21 增量（research D-37 类⑥）：补全 ``delete_for_runs`` /
        # ``copy_thread`` 引用的属性定义（原为未定义属性 · attr-defined 必错）。
        self._runs: dict[str, Any] = {}
        self._threads: dict[str, dict[str, Any]] = {}

    def get_tuple(self, config: RunConfig) -> CheckpointTupleShape | None:
        """取回**最新**快照（2026-12-21 修复：返回符合镜像的最小载体或 ``None``）."""
        thread_id = config.thread_id or ""
        stored = self._snapshots.get(thread_id)
        if stored is None:
            return None
        return _FixtureTuple(
            snapshot=_empty_snapshot(),
            pending_writes=(),
            scheduler=dict(stored),
        )

    def list(self, config: RunConfig, *args: Any, **kwargs: Any) -> Iterator[CheckpointTupleShape]:
        """列举**历史**快照（2026-12-21 修复：返回符合镜像载体的迭代器）."""
        thread_id = config.thread_id or ""
        stored = self._snapshots.get(thread_id)
        if not stored:
            return iter(())
        return iter(
            [
                _FixtureTuple(
                    snapshot=_empty_snapshot(),
                    pending_writes=(),
                    scheduler={},
                )
                for _ in stored
            ]
        )

    def put(self, config: RunConfig, *args: Any, **kwargs: Any) -> RunConfig:
        """写入一个**快照**（2026-12-21 修复：按注解返回 ``RunConfig`` · 原 ``return None``）."""
        thread_id = config.thread_id or ""
        payload = args[0] if args else kwargs.get("checkpoint")
        self._snapshots.setdefault(thread_id, {})["latest"] = payload
        return RunConfig(thread_id=config.thread_id)

    def put_writes(self, config: RunConfig, *args: Any, **kwargs: Any) -> None:
        """写入**待写入数据**（pending writes）。"""
        thread_id = config.thread_id or ""
        payload = args[0] if args else kwargs.get("writes")
        self._writes.setdefault(thread_id, []).append(payload)
        return None

    def delete_thread(self, thread_id: str) -> None:
        """删除某**会话**的全部快照与写入。"""
        self._snapshots.pop(thread_id, None)
        self._writes.pop(thread_id, None)
        self._versions.pop(thread_id, None)
        return None


    def delete_for_runs(self, run_ids: Sequence[str]) -> Any:
        """删除若干**运行**的数据（**上游同款** · 上游
        ``langgraph/checkpoint/base/__init__.py:355``（2026-12-07 重测订正））。"""
        for run_id in run_ids:
            self._runs.pop(run_id, None)

    def copy_thread(self, source_thread_id: str, target_thread_id: str) -> Any:
        """复制一个**会话**的数据（**上游同款** · 上游
        ``langgraph/checkpoint/base/__init__.py:374``（2026-12-07 重测订正））。"""
        self._threads[target_thread_id] = dict(self._threads.get(source_thread_id, {}))
    def get_next_version(self, *args: Any, **kwargs: Any) -> int:
        """生成**下一个版本号**（单调递增 · 2026-12-21 修复：按注解返回 ``int`` · 原 ``return str(...)``）."""
        thread_id = kwargs.get("thread_id") or (args[0] if args else "")
        if thread_id is None:
            thread_id = ""
        next_version = self._versions.get(thread_id, 0) + 1
        self._versions[thread_id] = next_version
        return next_version

    # ── 2026-12-04 v1.0 契约完整性增量（spec FR-202 · tasks T069）──────────
    # 夹具只需**结构判定为真**（runtime_checkable 只比对方法名存在性）——
    # 故三个方法以 NotImplementedError 占位即可（显式失败、非静默）。

    @property
    def config_specs(self) -> Any:
        """配置字段规格（**上游同款** property · 上游
        ``langgraph/checkpoint/base/__init__.py:241``（2026-12-07 重测订正） 的缺省返回 ``[]``）。"""
        return []

    def get(self, config: RunConfig) -> Any:
        """取回**单个检查点**（上游 ``:250`` 同款语义 · 2026-12-07 重测订正：委托 ``get_tuple``
        取其 ``checkpoint``；本夹具的快照即字典 ⇒ 原样返回、无则 ``None``）。"""
        return self.get_tuple(config)

    def prune(self, thread_ids: Sequence[str], *, strategy: str = "keep_latest") -> Any:
        """按策略裁剪若干会话的检查点（上游 ``:398``）——夹具未实现行为，
        **显式失败**（``MemorySaver`` 的真实现已由 **B14F1 增量 2026-12-07 交付**；
        本夹具是「模拟外部实现」的对照物、**不是** ``MemorySaver`` ⇒ 判据不变 ·
        ``SqliteSaver`` 侧真实现归 B15F1）。"""
        raise NotImplementedError("prune is not implemented in the test fixture")

    def get_delta_channel_history(
        self, *, config: RunConfig, channels: Sequence[str]
    ) -> Any:
        """取增量通道历史（上游 ``:607``）——夹具未实现行为，**显式失败**
        （``MemorySaver`` 侧已由 B14F1 增量交付）。"""
        raise NotImplementedError(
            "get_delta_channel_history is not implemented in the test fixture"
        )

    def with_allowlist(self, extra_allowlist: Any) -> Any:
        """派生带附加允许清单的浅克隆（上游 ``:742``）——夹具未实现行为，
        **显式失败**（``MemorySaver`` 侧已由 B14F1 增量交付）。"""
        raise NotImplementedError(
            "with_allowlist is not implemented in the test fixture"
        )

    # ── B30F1 async 十法（stub · 夹具仅满足结构化协议）──
    # 2026-12-21 增量（research D-37 类①）：按 ``protocols.py`` Checkpointer async
    # 十法签名**逐字**补全注解（mypy --strict ``disallow_untyped_defs``）——
    # 参数名 / 顺序 / 类型与协议一致；stub 语义不变（显式空返回 · 非静默）。

    async def aget(self, config: RunConfig) -> StateSnapshot | None:
        """取回单个快照（夹具 stub · 显式 ``None``）."""
        return None

    async def aget_tuple(self, config: RunConfig) -> CheckpointTupleShape | None:
        """取回检查点元组（夹具 stub · 显式 ``None``）."""
        return None

    async def alist(
        self,
        config: RunConfig | None = None,
        *,
        filter: Mapping[str, Any] | None = None,
        before: RunConfig | None = None,
        limit: int | None = None,
    ) -> AsyncIterator[CheckpointTupleShape]:
        """列举历史（夹具 stub · 空历史 · **协程形态**兼容协议 · 2026-12-21 修复）."""
        return _empty_history()

    async def aput(
        self,
        config: RunConfig,
        *,
        values: Mapping[str, Any],
        metadata: Mapping[str, Any],
    ) -> RunConfig:
        """写快照（夹具 stub · 返回原 config）."""
        return config

    async def aput_writes(
        self,
        config: RunConfig,
        *,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        """写待写入数据（夹具 stub）."""
        return None

    async def adelete_thread(self, thread_id: str) -> None:
        """删除线程（夹具 stub）."""
        return None

    async def adelete_for_runs(self, run_ids: Sequence[str]) -> None:
        """删除运行（夹具 stub）."""
        return None

    async def acopy_thread(
        self, source_thread_id: str, target_thread_id: str
    ) -> None:
        """复制线程（夹具 stub）."""
        return None

    async def aprune(
        self, thread_ids: Sequence[str], *, strategy: str = "keep_latest"
    ) -> None:
        """裁剪（夹具 stub）."""
        return None

    async def aget_delta_channel_history(
        self, *, config: RunConfig, channels: Sequence[str]
    ) -> Mapping[str, DeltaChannelHistory]:
        """取增量通道历史（夹具 stub · 空映射）."""
        return {}



class InMemoryStore:
    """假 **Store** —— 内存命名空间 + 键值存储。

    **不继承任何 freegraph 基类**——只靠「结构化子类型」满足协议。
    """

    def __init__(self) -> None:
        """初始化内存存储。"""
        self._data: dict[tuple[str, ...], dict[str, Any]] = {}

    @staticmethod
    def _as_path(namespace: Any) -> tuple[str, ...]:
        """把命名空间**载体**归一为**层级路径**元组。"""
        if namespace is None:
            return ()
        if isinstance(namespace, str):
            return tuple(part for part in namespace.split(".") if part)
        return tuple(str(part) for part in namespace)

    def get(self, namespace: tuple[str, ...], key: str) -> Any:
        """按 **(命名空间, 键)** 取一项。"""
        return self._data.get(self._as_path(namespace), {}).get(key)

    def search(
        self, namespace_prefix: tuple[str, ...], *args: Any, **kwargs: Any
    ) -> Any:
        """在命名空间**前缀**下检索多项。"""
        prefix = self._as_path(namespace_prefix)
        hits: list[dict[str, Any]] = []
        for path, bucket in self._data.items():
            if path[: len(prefix)] == prefix:
                hits.append({"namespace": path, "items": dict(bucket)})
        return hits

    def put(self, namespace: tuple[str, ...], key: str, value: Any) -> Any:
        """写入一项。"""
        self._data.setdefault(self._as_path(namespace), {})[key] = value
        return None

    def delete(self, namespace: tuple[str, ...], key: str) -> Any:
        """删除一项。"""
        bucket = self._data.get(self._as_path(namespace))
        if bucket is not None:
            bucket.pop(key, None)
        return None

    def list_namespaces(
        self, *, prefix: tuple[str, ...] | None = None, **kwargs: Any
    ) -> Any:
        """列出命名空间（层级路径）。"""
        prefix_path = self._as_path(prefix)
        return [
            path
            for path in self._data
            if path[: len(prefix_path)] == prefix_path
        ]

    def batch(
        self, ops: Iterable[Op], *args: Any, **kwargs: Any
    ) -> list[Result]:
        """**批量**执行多个操作。

        ⚠️ 2026-12-13 B31F1：注解随 C20 `batch` 细化同步（`ops: Any` ⇒
        `Iterable[Op]` · 返回 ⇒ `list[Result]` · FR-203 预授权 · 签名形状零变化）。
        """
        results: list[Any] = []
        for op in ops or []:
            results.append(op)
        return results

    # ── B30F1 async 六法（stub · 同步面委托链照抄）──
    # 2026-12-21 增量（research D-37 类②）：按 ``protocols.py`` Store async 六法
    # 签名**逐字**补全注解（mypy --strict ``disallow_untyped_defs``）。
    async def aget(
        self,
        namespace: tuple[str, ...],
        key: str,
        *,
        refresh_ttl: bool | None = None,
    ) -> Any:
        """取一项（夹具 stub · 委托同步面）."""
        return self.get(namespace, key)
    async def asearch(
        self,
        namespace_prefix: tuple[str, ...],
        /,
        *,
        query: str | None = None,
        filter: dict[str, Any] | None = None,
        limit: int = 10,
        offset: int = 0,
        refresh_ttl: bool | None = None,
    ) -> Any:
        """前缀检索（夹具 stub · 委托同步面）."""
        return self.search(namespace_prefix)
    async def aput(
        self,
        namespace: tuple[str, ...],
        key: str,
        value: dict[str, Any],
        index: bool | list[str] | None = None,
        *,
        ttl: Any = None,
    ) -> None:
        """写一项（夹具 stub · 委托同步面 · 2026-12-21 修复 no-any-return）."""
        self.put(namespace, key, value)
        return None
    async def adelete(self, namespace: tuple[str, ...], key: str) -> None:
        """删除一项（夹具 stub · 委托同步面 · 2026-12-21 修复 no-any-return）."""
        self.delete(namespace, key)
        return None
    async def alist_namespaces(
        self,
        *,
        prefix: tuple[str, ...] | None = None,
        suffix: tuple[str, ...] | None = None,
        max_depth: int | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[tuple[str, ...]]:
        """列命名空间（夹具 stub · 委托同步面 · 2026-12-21 修复 no-any-return）."""
        return list(self.list_namespaces(prefix=prefix))
    async def abatch(self, ops: Iterable[Op]) -> list[Result]:
        """批量执行（夹具 stub · 委托同步面）."""
        return self.batch(ops)



class RecordingTraceSink:
    """假 **TraceSink** —— 记录 ``on_span_start`` / ``on_span_end`` 的调用序列。

    **不继承任何 freegraph 基类**——只靠「结构化子类型」满足协议。
    """

    def __init__(self) -> None:
        """初始化调用记录。"""
        self.started: list[str] = []
        self.ended: list[str] = []
        self.end_times: list[str | None] = []
        self.spans: list[Span] = []

    def on_span_start(self, span: Span) -> None:
        """记录一次 span **开始**。"""
        self.started.append(span.id)
        self.spans.append(span)

    def on_span_end(self, span: Span) -> None:
        """记录一次 span **结束**。"""
        self.ended.append(span.id)
        self.end_times.append(span.end_time)
        self.spans.append(span)

    def current_span(self) -> Span | None:
        """返回**当前** span；本夹具恒无当前 span ⇒ 返回**空值**（不抛异常）。"""
        return None


def make_partial_checkpointer(missing: str) -> Any:
    """造一个**缺 ``missing`` 方法**的 checkpointer 实例（用于判假用例）。

    缺方法变体的「存在性」本身即判定依据——``isinstance`` MUST 判**假**。
    """
    namespace: dict[str, Any] = {}
    for name in (
        "get_tuple",
        "list",
        "put",
        "put_writes",
        "delete_thread",
        "get_next_version",
    ):
        if name == missing:
            continue
        namespace[name] = lambda self, *args, **kwargs: None
    return type("PartialCheckpointer", (), namespace)()


def make_partial_store(missing: str) -> Any:
    """造一个**缺 ``missing`` 方法**的 store 实例（用于判假用例）。"""
    namespace: dict[str, Any] = {}
    for name in (
        "get",
        "search",
        "put",
        "delete",
        "list_namespaces",
        "batch",
    ):
        if name == missing:
            continue
        namespace[name] = lambda self, *args, **kwargs: None
    return type("PartialStore", (), namespace)()


def make_partial_trace_sink(missing: str) -> Any:
    """造一个**缺 ``missing`` 方法**的 trace sink 实例（用于判假用例）。"""
    namespace: dict[str, Any] = {}
    for name in ("on_span_start", "on_span_end", "current_span"):
        if name == missing:
            continue
        namespace[name] = lambda self, *args, **kwargs: None
    return type("PartialTraceSink", (), namespace)()


# ── 协议一致性断言（SC-004 · 「证明协议确实可被外部实现」）─────────────


def _takes_checkpointer(value: Checkpointer) -> None:
    """形参标注为**协议类型** ⇒ mypy 静态校验调用点传入的实现确实满足协议。"""


def _takes_trace_sink(value: TraceSink) -> None:
    """形参标注为**协议类型** ⇒ mypy 静态校验调用点传入的实现确实满足协议。"""


def _takes_store(value: Store) -> None:
    """形参标注为**协议类型** ⇒ mypy 静态校验调用点传入的实现确实满足协议。"""


def prove_protocol_conformance(
    checkpointer: Checkpointer, sink: TraceSink, store: Store
) -> None:
    """把三个实现**传给协议类型的形参**——静态验证它们确实满足协议。

    **仅编译夹具文件不构成「协议可被外部实现」的证明**——本函数就是那道
    一致性断言的落点（``mypy --strict`` 会在这里静态校验三者的可赋值性）。
    """
    _takes_checkpointer(checkpointer)
    _takes_trace_sink(sink)
    _takes_store(store)


def prove_conformance_with_concrete_implementations() -> None:
    """用**具体实现类**调用一致性断言——``mypy`` 在此处静态校验三者满足协议。"""
    prove_protocol_conformance(
        InMemoryCheckpointer(), RecordingTraceSink(), InMemoryStore()
    )
