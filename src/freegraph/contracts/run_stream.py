# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""L1 契约层 · ``stream_events`` 的 **v3 类型化投影载体**（B8F2 增量 · FR-040 · D-19）。

本模块承载 ``CompiledGraph.stream_events(version="v3")`` 的返回对象
:class:`GraphRunStream`（命名逐字对齐上游 ``langgraph.stream.run_stream.GraphRunStream``
· 原则 XI 纪律①）——**内容照抄上游 + 形态去版本 baggage**（原则 XII · 裁定 12 · X-7）：

* **调用方驱动泵**：无后台线程 · 惰性（构造不执行图 · 首次投影访问 / 迭代才驱动）；
* **多投影同源并发读**：读一个投影 MUST NOT 消耗另一投影的事件（上游同款 fan-out）；
* **迭代器投影单消费者**：``.values`` / 原始迭代二次迭代 ⇒ ``RuntimeError``
  （上游同款 · 无 ``tee``——控制面 v1 不承载）；**值投影幂等**（``.output`` /
  ``.interrupts`` / ``.interrupted`` 可多次读）；
* **原始迭代** = v2 统一信封事件流（values 档 · freegraph 自有载体 · 与上游 v3 wire
  协议不同 · 投影面才是同款契约面）。

⚠️ **零依赖红线**（原则 I / II）：本模块只用标准库 · **MUST NOT** import
``langchain*`` / ``langgraph*``；beta 警告由 :class:`GraphRunStreamBetaWarning`
（freegraph 自有等价物 · 对齐上游 ``LangChainBetaWarning``）承载。

⚠️ **投影数据源边界**（与既有判据一致）：``.messages`` 恒空（FR-018 · 无 LLM 源 ·
freechain）；``.subgraphs`` 恒空（⚠️ 2026-12-15 B27F1 措辞重读 · Q7/C1：B27F1
**不承接** v3 投影面 ⇒ 恒空 = **能力边界现状** · 具名承接方 = B8F2 后续增量
（sync v3 StreamMux）· 承接清单第 15 条）；``.extensions`` 恒空
（无用户 transformer）。**MUST NOT** 伪造数据。

**契约权威**：``specs/b8f2-stream-modes/contracts/stream-contract.md`` §11.3 ·
``specs/b8f2-stream-modes/data-model.md`` §9.2。
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any, Iterator

__all__: list[str] = ["GraphRunStream", "AsyncGraphRunStream"]

#: 投影 mapper 的「跳过此事件」哨兵。
_SKIP = object()


class GraphRunStreamBetaWarning(UserWarning):
    """v3 流式协议的 **beta 警告**（freegraph 自有等价物）。

    对齐上游 ``langchain_core`` 的 ``LangChainBetaWarning``（「The v3 streaming
    protocol on Pregel is experimental」）——但 **MUST NOT** import langchain-core
    （原则 I / II 零依赖红线 · X-7）。在 ``stream_events()`` **调用时**发出
    （对齐上游 E-23）。**私有**（不进 ``__all__`` · 用户经 ``UserWarning`` /
    消息捕获）。
    """


class GraphRunStream:
    """``stream_events(version="v3")`` 的返回对象 —— v3 类型化投影（FR-040）。

    包装一个 **v2 统一信封事件迭代器**（values 档 · 由 ``_stream_main_loop`` 驱动），
    在其上暴露上游同款的类型化投影。事件在首次驱动时缓冲（fan-out 分发），故多投影
    互不消耗；迭代器投影单消费者（二次迭代抛 :class:`RuntimeError`）。

    投影面（data-model §9.2）：

    ================== ============= ==================================================
    成员                形态          语义
    ================== ============= ==================================================
    ``.output``         值（幂等）    最后一条 values 事件 ``data``（终态 · ``invoke`` 同款）
    ``.values``         迭代器        各 values 事件 ``data``（状态快照流 · **单消费者**）
    ``.messages``       迭代器        恒空（FR-018 · 无 LLM 源）
    ``.interrupts``     值（幂等）    收尾 values 事件 ``interrupts`` 键的 Interrupt 元组
    ``.interrupted``    值（幂等）    bool（运行是否因中断暂停）
    ``.subgraphs``      迭代器        恒空（Q7/C1 · B27F1 不承接 · 承接方 = B8F2 后续增量）
    ``.extensions``     Mapping       恒空（无用户 transformer）
    原始 ``iter()``      迭代器        v2 统一信封事件（**单消费者**）
    ================== ============= ==================================================
    """

    __slots__ = ("_iter", "_buffer", "_consumed")

    def __init__(self, event_iter: Iterator[dict[str, Any]]) -> None:
        self._iter = event_iter
        self._buffer: list[dict[str, Any]] | None = None
        self._consumed: set[str] = set()

    # ── 调用方驱动泵（无后台线程 · 惰性） ──────────────────────────────
    def _drive(self) -> list[dict[str, Any]]:
        """推进底层迭代器并缓冲全部事件（首次驱动时一次性 fan-out）。"""
        if self._buffer is None:
            self._buffer = list(self._iter)
        return self._buffer

    # ── 值投影（幂等 · 可多次读） ──────────────────────────────────────
    @property
    def output(self) -> Any:
        """最终输出 = 最后一条 values 事件 ``data``（终态 · ``invoke`` 同款 · _full_state 单点）。"""
        for event in reversed(self._drive()):
            if event.get("type") == "values":
                return event["data"]
        return None

    @property
    def interrupts(self) -> tuple[Any, ...]:
        """中断载荷 = 收尾 values 事件 ``interrupts`` 键（无中断 ⇒ ``()``）。"""
        for event in reversed(self._drive()):
            if event.get("type") == "values":
                return tuple(event.get("interrupts") or ())
        return ()

    @property
    def interrupted(self) -> bool:
        """运行是否因中断暂停（B10F1 语义）。"""
        return bool(self.interrupts)

    # ── 迭代器投影（单消费者） ─────────────────────────────────────────
    @property
    def values(self) -> Iterator[Any]:
        """状态快照流 = 各 values 事件 ``data``（**单消费者** · 二次迭代抛 ``RuntimeError``）。"""
        return self._single_consumer(
            "values", lambda e: e["data"] if e.get("type") == "values" else _SKIP
        )

    @property
    def messages(self) -> Iterator[Any]:
        """LLM 消息流 —— **恒空**（FR-018 · 无 LLM 源 · freechain · MUST NOT 伪造）。"""
        return iter(())

    @property
    def subgraphs(self) -> Iterator[Any]:
        """子图运行流 —— **恒空**（⚠️ 2026-12-15 措辞重读 · Q7/C1：B27F1
        **不承接** v3 投影面 ⇒ 恒空 = 能力边界现状 · 具名承接方 = B8F2
        后续增量（sync v3 StreamMux）· MUST NOT 伪造）。"""
        return iter(())

    @property
    def extensions(self) -> dict[str, Any]:
        """自定义 transformer 投影 —— **恒空**（v1 无用户 transformer）。"""
        return {}

    def __iter__(self) -> Iterator[dict[str, Any]]:
        """原始事件流 = v2 统一信封事件（values 档 · **单消费者**）。"""
        return self._single_consumer("raw", lambda e: e)

    # ── 单消费者守卫 ───────────────────────────────────────────────────
    def _single_consumer(
        self, name: str, mapper: Any
    ) -> Iterator[Any]:
        """构造单消费者迭代器投影：二次迭代 ⇒ ``RuntimeError``（上游同款）。"""

        def _gen() -> Iterator[Any]:
            if name in self._consumed:
                raise RuntimeError(
                    f"projection {name!r} is single-consumer (already iterated); "
                    "freegraph v1 无 tee（控制面不承载 · 契约 §11.3）"
                )
            self._consumed.add(name)
            for event in self._drive():
                result = mapper(event)
                if result is not _SKIP:
                    yield result

        return _gen()

class AsyncGraphRunStream:
    """``astream_events(version="v3")`` 的**异步投影对象**（**B30F1** · 上游
    ``langgraph/stream/run_stream.py:320`` 同名对位 · X-06 结构）。

    ``stream = await graph.astream_events(inp, version="v3")`` 取得；投影类型
    **镜像同步 :class:`GraphRunStream`**（AM-1 裁决 A）：

    * ``values`` —— 单消费者**异步迭代器**属性（各 values 事件的 ``data``）；
    * ``messages`` / ``subgraphs`` —— 恒空异步迭代器（B8F2 边界）；
    * ``extensions`` —— 恒空 Mapping；
    * ``output()`` / ``interrupted()`` / ``interrupts()`` —— 幂等**异步协程**
      （先驱动到耗尽再取值 · 上游 ``:537-578`` 同款）；
    * ``__aiter__`` —— 原始 v2 统一信封事件（单消费者）；
    * ``__aenter__`` 返回自身 · ``__aexit__`` = ``abort()``（幂等）。

    **惰性**（构造不驱动源迭代器 · 首次投影访问 / 迭代才驱动 · 调用方驱动泵 ·
    无后台任务 / 线程 / 事件循环）。投影在首次驱动时一次性缓冲（fan-out 分发）。
    """

    __slots__ = ("_source", "_buffer", "_consumed", "_closed")

    def __init__(self, event_aiter: AsyncIterator[dict[str, Any]]) -> None:
        self._source: AsyncIterator[dict[str, Any]] | None = event_aiter
        self._buffer: list[dict[str, Any]] | None = None
        self._consumed: set[str] = set()
        self._closed = False

    # ── 调用方驱动泵（无后台任务 · 惰性） ──────────────────────────────
    async def _adrive(self) -> list[dict[str, Any]]:
        """推进底层异步迭代器并缓冲全部事件（首次驱动时一次性 fan-out）。"""
        if self._buffer is None:
            buf: list[dict[str, Any]] = []
            source = self._source
            try:
                if source is not None:
                    async for event in source:
                        buf.append(event)
            finally:
                self._source = None
                aclose = getattr(source, "aclose", None)
                if aclose is not None:
                    await aclose()
            self._buffer = buf
        return self._buffer

    # ── 值投影（异步协程 · 幂等） ──────────────────────────────────────
    async def output(self) -> Any:
        """最终输出 = 最后一条 values 事件 ``data``（终态 · 惰性驱动到耗尽）。"""
        for event in reversed(await self._adrive()):
            if event.get("type") == "values":
                return event["data"]
        return None

    async def interrupts(self) -> tuple[Any, ...]:
        """中断载荷 = 收尾 values 事件 ``interrupts`` 键（无中断 ⇒ ``()``）。"""
        for event in reversed(await self._adrive()):
            if event.get("type") == "values":
                return tuple(event.get("interrupts") or ())
        return ()

    async def interrupted(self) -> bool:
        """运行是否因中断暂停（B10F1 语义）。"""
        return bool(await self.interrupts())

    # ── 迭代器投影（单消费者） ─────────────────────────────────────────
    @property
    def values(self) -> AsyncIterator[Any]:
        """状态快照流 = 各 values 事件 ``data``（**单消费者** · 二次迭代抛 ``RuntimeError``）。"""
        return self._single_consumer(
            "values",
            lambda e: e["data"] if e.get("type") == "values" else _SKIP,
        )

    @property
    def messages(self) -> AsyncIterator[Any]:
        """LLM 消息流 —— **恒空**（B8F2 边界 · MUST NOT 伪造）。"""

        async def _empty() -> AsyncIterator[Any]:
            if False:  # pragma: no cover
                yield None

        return _empty()

    @property
    def subgraphs(self) -> AsyncIterator[Any]:
        """子图运行流 —— **恒空**（owner = B8F2 后续增量 · X-06）。"""

        async def _empty() -> AsyncIterator[Any]:
            if False:  # pragma: no cover
                yield None

        return _empty()

    @property
    def extensions(self) -> dict[str, Any]:
        """自定义 transformer 投影 —— **恒空**（v1 无用户 transformer）。"""
        return {}

    def __aiter__(self) -> AsyncIterator[dict[str, Any]]:
        """原始事件流 = v2 统一信封事件（values 档 · **单消费者**）。"""
        return self._single_consumer("raw", lambda e: e)

    # ── async 上下文管理器（退出 = abort · 上游 :526-535 同款） ─────────
    async def __aenter__(self) -> AsyncGraphRunStream:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.abort()

    async def abort(self) -> None:
        """幂等中止：关闭上游迭代器并释放缓冲（安全可重复调用）。"""
        if self._closed:
            return
        self._closed = True
        source = self._source
        self._source = None
        aclose = getattr(source, "aclose", None)
        if aclose is not None:
            await aclose()

    # ── 单消费者守卫 ───────────────────────────────────────────────────
    def _single_consumer(self, name: str, mapper: Any) -> AsyncIterator[Any]:
        async def _agen() -> AsyncIterator[Any]:
            if name in self._consumed:
                raise RuntimeError(
                    f"projection {name!r} is single-consumer (already iterated); "
                    "freegraph v1 无 tee（控制面不承载 · 契约 §11.3）"
                )
            self._consumed.add(name)
            for event in await self._adrive():
                result = mapper(event)
                if result is not _SKIP:
                    yield result

        return _agen()
