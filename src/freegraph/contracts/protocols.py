# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""契约层的**五个协议**——可插拔能力的类型契约面。

本模块定义 5 个协议：

* :class:`NodeFunc` —— 节点函数协议；
* :class:`Checkpointer` —— 检查点协议（**十三**方法 · 2026-12-07 增量收紧返回类型）；
* :class:`TraceSink` —— 可观测接收端协议（3 方法）；
* :class:`Store` —— 长期存储协议（6 方法）；
* :class:`CompiledGraph` —— 编译产物能力面（6 方法）。

**纯抽象、无默认实现、无继承链**——协议不提供任何方法体（方法体只有 ``...``），
也不提供基类可供继承；扩展靠组合或结构化子类型判定（架构纪律 PD-1）。

> **为何 MUST 纯抽象**：默认实现会让「只声明部分方法」的假实现**静默通过**
> 结构化子类型判定，把「缺实现」这一真实缺陷掩盖到运行时（FR-007 / 门禁 G10）。

本模块**零** freegraph 内部 import、**零**第三方 import（仅标准库）。
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Collection, Iterable, Iterator, Mapping, Sequence
from typing import Any, Protocol, runtime_checkable

from ._checkpoint_tuple import CheckpointTupleShape
from ._delta import DeltaChannelHistory
from .graph import Graph
from .run_stream import AsyncGraphRunStream, GraphRunStream
from .store import Op, Result
from .trace import Span
from .types import Command, RunConfig, Send, StateDict, StateSnapshot, StateUpdate

__all__ = [
    "NodeFunc",
    "Checkpointer",
    "TraceSink",
    "Store",
    "CompiledGraph",
]


@runtime_checkable
class NodeFunc(Protocol):
    """**节点函数协议** —— 图的每个节点由一个满足本协议的可调用对象实现。

    ============== ============================================ ==========
    成员           签名                                          语义
    ============== ============================================ ==========
    ``__call__``   ``(state: StateDict) -> StateDict | Command | Send | list[Command | StateDict] | list[Send] | tuple[Send, ...] | None`` 节点函数
    ============== ============================================ ==========

    **入参**：**稀疏**状态字典（只含「当前有值」的 key）。

    **返回**：**部分状态字典**（待归约的新状态）/ **命令原语**
    （跳转 / 写入 / 恢复）/ **命令列表**（多条命令按**列表顺序**依次生效）/
    **动态 fan-out 载荷**（``Send`` / ``list[Send]`` / ``tuple[Send, ...]`` · B11F1）/
    **空值**（不写状态）。

    .. note::
       **返回联合为「七形态」**（B11F1 · F-11 · 2026-12-04 修复）：
       ``StateDict`` / ``Command`` / ``Send`` / ``list[Command | StateDict]`` /
       ``list[Send]`` / ``tuple[Send, ...]`` / ``None``。⚠️ **两个 list 形态 MUST
       分开**：``list[Command | StateDict]``（命令列表 · B9F1）与 ``list[Send]``
       （fan-out 载荷 · B11F1）**不得**合并成 ``list[Command | StateDict | Send]``
       —— 运行期**拒绝** ``Send`` 与 ``Command``/``dict`` 混装的列表（V-9 / V-10），
       合并形态会让**类型层允许运行时必拒绝的混合列表**（协议 / 运行时分歧）。

    .. note::
       **「命令列表」形态**（``list[Command | StateDict]``）由 **B9F1** 增补
       （**2026-11-11 · 发起者特批 · 破本协议的 L1 冻结面**）—— 上游 LangGraph 的
       ``ToolNode`` **自身即返回该形态**（多个工具各返回一个 ``Command`` ⇒ 汇总成列表返回），
       故本协议 MUST 与运行时**一致**（否则「用 ``NodeFunc`` 标注的节点」在**类型层**
       无法表达列表返回）。
       ``StateDict`` 即 ``dict[str, Any]`` ⇒ 与 B9F1 的 ``list[Command | dict]`` **逐字等价**。

    .. note::
       **``Send`` 入参例外**（**B11F1** · **H3**）：经 ``Send`` 调用的目标节点入参是
       ``Send.arg`` **原样**（可为非 ``dict`` / ``None``）⇒ 上方「稀疏状态字典」的注记
       **只适用于标准触发 / ``goto``**。

    .. note::
       ``isinstance(f, NodeFunc)`` 对**任意可调用对象**恒为真（因其自带
       ``__call__``）——该判定的价值是「不是可调用对象时判失败」，**不是**
       「是不是合法节点函数」。「合法节点函数」由**静态类型检查**判定。

    **对应契约**：C5（节点函数签名）/ C6（返回值合并——逐 key 归约语义归
    B4F1 / B5F1，本协议只冻结返回形态）。
    """

    def __call__(
        self, state: StateDict
    ) -> (
        StateDict
        | Command
        | Send
        | list[Command | StateDict]
        | list[Send]
        | tuple[Send, ...]
        | None
    ): ...


@runtime_checkable
class Checkpointer(Protocol):
    """**检查点协议** —— 持久化后端的**最小能力面**。

    ================ ==================================== ==============================
    成员             签名                                 语义
    ================ ==================================== ==============================
    ``get_tuple``    ``(config: RunConfig) -> CheckpointTupleShape | None``        取回**最新**快照
    ``list``         ``(config: RunConfig, ...) -> Iterator[CheckpointTupleShape]``   列举**历史**快照
    ``put``          ``(config: RunConfig, ...) -> RunConfig``   写入一个**快照**
    ``put_writes``   ``(config: RunConfig, ...) -> None``   写入**待写入数据**
    ``delete_thread`` ``(thread_id: str) -> None``           删除某**会话**的全部数据
    ``delete_for_runs`` ``(run_ids: Sequence[str]) -> None`` 删除若干**运行**的数据
    ``copy_thread``  ``(source_thread_id: str, target_thread_id: str) -> None`` 复制一个**会话**的数据
    ``get_next_version`` ``(...) -> int``                  生成**下一个版本号**
    ``config_specs`` ``() -> list``（**property**）          配置字段规格
    ``get``          ``(config: RunConfig) -> StateSnapshot | None``        取回**单个检查点**
    ``prune``        ``(thread_ids: Sequence[str], *, strategy: str = "keep_latest") -> None`` 按策略裁剪
    ``get_delta_channel_history`` ``(*, config: RunConfig, channels: Sequence[str]) -> Mapping[str, DeltaChannelHistory]`` 增量通道历史
    ``with_allowlist`` ``(extra_allowlist: Collection[tuple[str, ...]]) -> Checkpointer`` 派生带附加允许清单的浅克隆
    ================ ==================================== ==============================

    ⚠️ **2026-11-12 上游对齐 P3**（**上游同款** · 上游 ``langgraph/checkpoint/base/__init__.py``）：
    新增 ``delete_for_runs``（**:355**）与 ``copy_thread``（**:374**）—— 这两个在**上游是
    **必须实现**的**（无默认实现）⇒ **上游形状的 saver 若缺它们就**结构化**不满足本协议**
    ⇒ 补上后 **上游的 ``BaseCheckpointSaver`` 子类可直接满足本协议** ⇒ **兼容性闭环**。
    ⚠️ **2026-12-04 v1.0 契约完整性增量**（spec FR-202 · Q2 裁定 = A · 上游同款 ·
    ``langgraph 1.2.11``）：方法集由**八**扩为**恰为十三**——新增 ``config_specs``
    （**:241** · **property** 形态照抄 · research D-21）/ ``get``（**:250**）/
    ``prune``（**:398**）/ ``get_delta_channel_history``（**:607**）/ ``with_allowlist``
    （**:742**）；**方法名 + 关键参数名逐字对齐上游**。
    ⚠️ **行号订正（2026-12-07 · B14F1 增量 T096 · spec R-1 / IR-1）**：本 docstring
    原引的 ``:219 / :227 / :374 / :582 / :713 / :331 / :350`` 沿自 ``COMPAT.md:279``
    的「2026-12-04 实测订正」——该批号**与实装 1.2.11 不符**（整体偏移）；真值以
    **上表为准**（2026-12-07 重测 · ``research.md`` §5.1）。
    **实现 owner = B14F1 / B15F1**——``MemorySaver`` 的十三法真实现已由 **B14F1
    增量（2026-12-07）交付**（六 stub 全部移除 · 无一 ``NotImplementedError``）；
    ``SqliteSaver`` 仍为 stub（owner = B15F1）。``config_specs`` 按**上游缺省**
    返回 ``[]``（2026-12-06 CI 修复 · research D-26 补记：CPython 3.11 的
    ``runtime_checkable`` isinstance 会触发实例级 property getter，抛异常会炸掉
    ``compile()``）。

    ⚠️ **不补**上游的**异步变体**（``aget`` / ``aput`` / …）—— async 契约签名归
    **B30F1**（v1 · 串行第 29 步 · spec FR-201 / research D-24）；本协议**当前**
    MUST NOT 声明 async 成员（排期裁定 · 非「永不交付」）。

    **返回类型已于 2026-12-07 增量收紧**（B14F1 · 裁定 17 · IR-2 已追认）——
    原签名中的 ``Any`` **不是**「随便什么」，而是「返回结构与载荷形状尚未冻结」
    的显式标记；收紧走**契约修订**流程（宪法 §Governance），不是就地改型。
    ⚠️ **实现订正（T090b 沙箱实测 · 2026-12-07）**：``get_tuple`` / ``list`` 的
    具体返回类型以 **L1 私有形状镜像** :class:`~freegraph.contracts._checkpoint_tuple.CheckpointTupleShape`
    承载（typing-only · 结构化镜像 L4 ``CheckpointTuple`` 的恰 3 字段 · 不进任何
    ``__all__``）——原规划的「``TYPE_CHECKING`` 守卫引入 L4 具名载体」与 **G25
    门禁**（扫描全部 import · FR-018 禁豁免机制）及 **2 处冻结的运行期注解解析
    测试**不相容（``test_architecture.py::TestPublicSymbolAnnotations`` ·
    ``test_protocols.py::TestAnnotationStructureFallback``）⇒ 订正为 **L1 → L1
    运行期导入**；L4 载体零改动、仍是唯一运行期载体。

    **已冻结的三条最小约束**：

    ① 方法集合**恰为**上述**十三**个（不多不少 · **2026-11-12 上游对齐 P3** 由六增八 ·
    **2026-12-04 增量**由八增十三）；
    ② 读写面 MUST 能承载**检查点标识**（C23 要求 span 必带它）；
    ③ 载荷 MUST 为**纯数据**（可 JSON 序列化）。

    **对应契约**：C19。
    """

    def get_tuple(self, config: RunConfig) -> CheckpointTupleShape | None: ...

    def list(self, config: RunConfig, *args: Any, **kwargs: Any) -> Iterator[CheckpointTupleShape]: ...

    def put(self, config: RunConfig, *args: Any, **kwargs: Any) -> RunConfig: ...

    def put_writes(self, config: RunConfig, *args: Any, **kwargs: Any) -> None: ...

    def delete_thread(self, thread_id: str) -> None: ...

    def delete_for_runs(self, run_ids: Sequence[str]) -> None: ...

    def copy_thread(self, source_thread_id: str, target_thread_id: str) -> None: ...

    def get_next_version(self, *args: Any, **kwargs: Any) -> int: ...

    # ── 2026-12-04 v1.0 契约完整性增量五法（spec FR-202 · 上游 langgraph 1.2.11）──

    @property
    def config_specs(self) -> list: ...

    def get(self, config: RunConfig) -> StateSnapshot | None: ...

    def prune(
        self, thread_ids: Sequence[str], *, strategy: str = "keep_latest"
    ) -> None: ...

    def get_delta_channel_history(
        self, *, config: RunConfig, channels: Sequence[str]
    ) -> Mapping[str, DeltaChannelHistory]: ...

    def with_allowlist(
        self, extra_allowlist: Collection[tuple[str, ...]]
    ) -> Checkpointer: ...

    # ── B30F1 增量（2026-12-18 · 上游 async 十法对应物 · 上游无对应物的三法不杜撰）──

    async def aget(self, config: RunConfig) -> StateSnapshot | None: ...

    async def aget_tuple(self, config: RunConfig) -> CheckpointTupleShape | None: ...

    async def alist(
        self,
        config: RunConfig | None = None,
        *,
        filter: Mapping[str, Any] | None = None,
        before: RunConfig | None = None,
        limit: int | None = None,
    ) -> AsyncIterator[CheckpointTupleShape]: ...

    async def aput(
        self,
        config: RunConfig,
        *,
        values: Mapping[str, Any],
        metadata: Mapping[str, Any],
    ) -> RunConfig: ...

    async def aput_writes(
        self,
        config: RunConfig,
        *,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None: ...

    async def adelete_thread(self, thread_id: str) -> None: ...

    async def adelete_for_runs(self, run_ids: Sequence[str]) -> None: ...

    async def acopy_thread(
        self, source_thread_id: str, target_thread_id: str
    ) -> None: ...

    async def aprune(
        self, thread_ids: Sequence[str], *, strategy: str = "keep_latest"
    ) -> None: ...

    async def aget_delta_channel_history(
        self, *, config: RunConfig, channels: Sequence[str]
    ) -> Mapping[str, DeltaChannelHistory]: ...


@runtime_checkable
class TraceSink(Protocol):
    """**可观测接收端协议** —— 上层把自己的接收端注入进来的最小能力面。

    ================== ==================== ==================================
    成员                签名                   语义
    ================== ==================== ==================================
    ``on_span_start``  ``(span: Span) -> None``  一个 span **开始**
    ``on_span_end``    ``(span: Span) -> None``  一个 span **结束**
    ``current_span``   ``() -> Span | None``     **当前** span
    ================== ==================== ==================================

    **回调载荷语义**（D-07 · Q9）：

    * 开始回调收到的是「``end_time`` **为空**」的实例；
    * 结束回调收到的是**同 ``id``、``end_time`` **已填**的新实例**；
    * 两次回调按 **``id`` 配对**；
    * **开始时收到的实例 MUST NOT 在事后被改写**（其 ``end_time`` 始终为空）。

    ``current_span()`` 在**无当前 span**时返回**空值**，**MUST NOT** 抛异常。

    **「不注入即零开销零外呼」**：本协议**不提供**任何默认实现——运行时若未
    注入 sink，**不得**创建「空接收端」对象（那是行为，属 B19F1）。

    **对应契约**：C23（可观测挂钩）/ C24（当前 span 上下文）。
    """

    def on_span_start(self, span: Span) -> None: ...

    def on_span_end(self, span: Span) -> None: ...

    def current_span(self) -> Span | None: ...


@runtime_checkable
class Store(Protocol):
    """**长期存储协议** —— 跨运行、跨会话的键值存储能力面。

    ==================== ================================ ==========================
    成员                 签名                              语义
    ==================== ================================ ==========================
    ``get``              ``(namespace, key) -> Any``        按 (命名空间, 键) 取一项
    ``search``           ``(namespace_prefix, ...) -> Any``  在命名空间前缀下检索
    ``put``              ``(namespace, key, value) -> Any``  写入一项
    ``delete``           ``(namespace, key) -> Any``        删除一项
    ``list_namespaces``  ``(*, prefix, ...) -> Any``        列出命名空间

    ⚠️ **2026-11-12 上游对齐 P3**（**上游同款** · 上游 ``langgraph/store/base/__init__.py``）：
    命名空间由 ``Any`` **收紧**为 ``tuple[str, ...]``（上游的 ``NamespacePath`` 是
    **层级元组** · 上游 `:311`）⇒ 上游形状的 store **直接满足**本协议。
    ⚠️ **不补**上游的**异步变体**（``abatch`` / ``aget`` / …）—— freegraph v1 **无 async**。
    ``batch``            ``(ops, ...) -> Any``              **批量**执行多个操作
    ==================== ================================ ==========================

    **寻址语义**：命名空间 = **层级路径**（多段组成），键 = **字符串**；
    取值 MUST 为**纯映射**（可 JSON 序列化）。

    **命名空间的**具体载体形态**（层级元组 / 点分字符串）与 ``batch`` 的
    **操作表示**挂起 v2——故 ``batch`` 的载荷类型以 ``Any`` 占位；
    ⚠️ **2026-11-12 上游对齐 P3**：``namespace`` / ``namespace_prefix`` / ``prefix``
    **已收紧**为 ``tuple[str, ...]``（上游同款 · 上游 ``store/base/__init__.py:311``）。

    .. note::
       ``namespace_prefix`` 与 ``prefix`` **是两个不同的参数名**，逐字镜像
       上游 LangGraph 1.2.11（``search`` 的是**位置参数**、``list_namespaces``
       的是**关键字参数**）——下游实现 MUST 照抄，**不得**为「一个概念一个名字」
       而统一（兼容锚点失效）。

    **v1 无实现**：本协议只定义类型；契约 C20 仍冻结，实现后补（v2）。
    ⚠️ **B31F1 回溯注记（2026-12-13 · 拆分而不删）**：「v1 无实现…（v2）」为 B17 砍除
    时点的**历史口径** —— v2 已取消（COMPAT v1 圆满清单设计决定 1 · :272）且
    **实现已落地（B31F1）**：``InMemoryStore``（``persistence/store.py``）+
    ``SqliteStore``（``persistence/sqlite.py`` · 发起者 2026-12-13 裁决 B 增量）·
    ``compile(store=)`` 生效 · ``get_store()`` · ``Runtime.store`` 真实注入。
    ``batch`` 的 ops 表示已细化（FR-203 预授权 · 见方法注解）。

    **对应契约**：C20。
    """

    def get(self, namespace: tuple[str, ...], key: str) -> Any: ...

    def search(
        self, namespace_prefix: tuple[str, ...], *args: Any, **kwargs: Any
    ) -> Any: ...

    def put(self, namespace: tuple[str, ...], key: str, value: Any) -> Any: ...

    def delete(self, namespace: tuple[str, ...], key: str) -> Any: ...

    def list_namespaces(
        self, *, prefix: tuple[str, ...] | None = None, **kwargs: Any
    ) -> Any: ...

    def batch(
        self, ops: Iterable[Op], *args: Any, **kwargs: Any
    ) -> list[Result]: ...
    # ⚠️ **B31F1 细化（2026-12-13 · FR-203 预授权 · 拆分而不删）**：``ops`` 由 ``Any``
    # 占位细化为上游同款 ``Iterable[Op]``（``store/base/__init__.py:733`` 对位）·
    # 返回 ``list[Result]``（:733）—— **仅注解**：方法名 / 参数名（``ops`` 逐字）/
    # ``*args, **kwargs`` 承接**零改动**（FR-203 冻结不破 · R-7）；``runtime_checkable``
    # 只查属性存在 ⇒ 运行期语义零变化。操作表示 = ``contracts/store.py`` 的
    # ``GetOp`` / ``SearchOp`` / ``PutOp`` / ``ListNamespacesOp`` 四元 + ``Op`` /
    # ``Result`` 联合（P-12）。

    # ── B30F1 增量（2026-12-18 · async 六法 · 同步面委托链照抄）──

    async def aget(
        self,
        namespace: tuple[str, ...],
        key: str,
        *,
        refresh_ttl: bool | None = None,
    ) -> Any: ...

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
    ) -> Any: ...

    async def aput(
        self,
        namespace: tuple[str, ...],
        key: str,
        value: dict[str, Any],
        index: "bool | list[str] | None" = None,
        *,
        ttl: Any = None,
    ) -> None: ...

    async def adelete(self, namespace: tuple[str, ...], key: str) -> None: ...

    async def alist_namespaces(
        self,
        *,
        prefix: tuple[str, ...] | None = None,
        suffix: tuple[str, ...] | None = None,
        max_depth: int | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[tuple[str, ...]]: ...

    async def abatch(self, ops: Iterable[Op]) -> list[Result]: ...


@runtime_checkable
class CompiledGraph(Protocol):
    """**编译产物协议** —— 图编译后可执行对象的**能力面**（7 方法）。

    =================== ================================================== ==========================
    成员                 签名                                                返回类别
    =================== ================================================== ==========================
    ``invoke``           ``(input, config=None) -> StateDict``                **完整状态字典**
                         ⚠️ **自 B7F3 起已交付 / 放宽**（``input: StateDict | Command | None``
                         · ``config: RunConfig | Mapping[str, Any] | None``）
    ``stream``           ``(input, config=None, *, stream_mode="values", version="v1", subgraphs=False)``   **事件迭代器**
                         ``-> Iterator[dict[str, Any]]``
    ``stream_events``    ``(input, config=None, *, version="v3")``            **v3 类型化投影**
                         ``-> GraphRunStream`` ⚠️ **自 B8F2 增量起**（只承载 v3 · 裁定 12 · X-7）
    ``get_graph``        ``(*, xray: int | bool = False) -> Graph``          **图结构**
    ``get_state``        ``(config) -> StateSnapshot | None``                **状态快照**
    ``get_state_history`` ``(config) -> Iterator[StateSnapshot]``            **状态快照迭代器**
    ``update_state``     ``(config, values, as_node=None) -> RunConfig`` **新分支运行配置**
                         ⚠️ **自 B16F1 起**：``config: RunConfig | Mapping[str, Any] | None``
                         · 返回类别由 ``StateSnapshot`` 改为 ``RunConfig``
    ``bulk_update_state`` ``(config, supersteps) -> RunConfig``              **新分支运行配置**
                         ⚠️ **自 B16F1 增量（2026-12-11）起**：第 **8** 方法（T-2 ·
                         上游 ``main.py:1590`` 同款 · 外层 superstep 顺序链 + 内层同轮多条目）
    =================== ================================================== ==========================

    **已冻结**：七个方法的**返回类别** + **参数名**（占位名，见下注）
    + ``get_state`` 的**空值语义**（**查不到返回空值**，MUST NOT 抛异常）。

    ⚠️ **2026-12-04 v1.0 契约完整性增量**（spec FR-204 · Q4 裁定 = A · 上游同款 ·
    ``langgraph 1.2.11``）：三组 **additive 关键字参数**——``stream`` 增
    ``version: str = "v1"``（上游 ``pregel/main.py:2655`` 的 ``Literal["v1","v2"]``
    以 ``str`` 承载 · research D-22）与 ``subgraphs: bool = False``；``get_state``
    增 ``subgraphs: bool = False``（上游 ``:1392``）；``update_state`` 增
    ``task_id: str | None = None``（上游 ``:2515``）。**既有调用方零破坏**；
    **方法集保持六**（``stream_events`` 由 B8F2 经契约修订进入 · research D-25）；
    运行期实现类同批补**同名缺省参数**、传非缺省值**显式 ``NotImplementedError``**
    指向 owner（research D-27）；行为实现归 **B8F2 / B15F1（+B27F1）/ B16F1**。

    ⚠️ **2026-12-10 B8F2 增量（spec FR-040 · 裁定 12 · T-7 · 拆分而不删）**：
    **方法集 6 → 7**——``stream_events(input, config=None, *, version="v3") ->
    GraphRunStream`` 经契约修订**已进入**（上行「方法集保持六」为 B2F1 增量时点历史
    口径）。**只承载 v3**（缺省 ``"v3"`` · 唯一合法值 · ``"v1"``/``"v2"``/其他 ⇒
    调用时 ``ValueError`` · 非 ``str`` ⇒ ``TypeError`` · X-7 · 裁定 12）；上游 v3
    其余参数（``interrupt_before``/``interrupt_after``/``control``/``transformers``）
    v1 **不承载**（传入 ⇒ 显式 ``TypeError``）。同时 ``stream`` 的 ``version="v2"``
    统一信封（FR-038）与 ``subgraphs=True`` 穿透（FR-039）**已兑现**——上行
    「传非缺省值显式 ``NotImplementedError``」对 ``stream`` 的这两个参数**已销账**
    （T-6）；``get_state(subgraphs=)`` / ``update_state(task_id=)`` 仍指向
    B15F1(+B27F1) / B16F1（不变）。

    ⚠️ **2026-12-11 B16F1 增量（spec FR-028 / FR-027 · Q2=A · T-2 · 拆分而不删）**：
    **方法集 7 → 8**——``bulk_update_state(config, supersteps:
    Sequence[Sequence[StateUpdate]]) -> RunConfig`` 经契约修订**已进入**（上游
    ``langgraph 1.2.11`` · ``pregel/main.py:1590`` 同款；委托关系冻结
    ``update_state ≡ bulk_update_state(config, [[StateUpdate(...)]])``）。上行
    「方法集保持六」/「已冻结：七个方法」分别为 B2F1 / B8F2 增量时点**历史口径**；
    ``update_state(task_id=)`` 的**行为实现由本增量兑现**（FR-204 行为位 · 裁定 12
    · 上行「仍指向 B16F1」对该参数**已销账**；``get_state(subgraphs=)`` 仍指向
    B15F1(+B27F1) 不变）。

    ⚠️ **2026-12-15 B27F1 增量（spec FR-010 / FR-015 · T020/T031 · 拆分而不删）**：
    ① ``get_state(subgraphs=True)`` 的**行为实现已兑现**（子图聚合 ·
    task.state 挂载 · 上游 ``main.py:1392-1466`` 母版对位）⇒ 上行两处
    「仍指向 B15F1(+B27F1)」对该参数**已销账**（历史口径保留）；
    ② ``get_graph(xray=)`` 由「签名兼容」升级为**递归数据面**（``int |
    bool`` 加宽 · 拍平/替换 · I-8/R-7 · 上游 ``main.py:845-871`` +
    ``_draw.py:257-275`` 对位）⇒ 下行「子图实现属 v2 / 只保签名兼容」
    为**被取代历史注记**（v2 已取消 · COMPAT v1 圆满清单）。

    **``stream`` 的元素类型 = ``dict[str, Any]``**（**纯数据字典**，非 ``Any``）；
    ``stream_mode`` 的取值是**字符串**，**mode 枚举全集挂起 B8F2**。

    **``get_state`` 的空值语义**：查不到会话状态时返回**空值**，**MUST NOT**
    抛异常。

    **参数名的口径**：上表签名中的参数名（``input`` / ``config`` /
    ``stream_mode`` / ``xray`` / ``as_node``）**冻结为占位名**——协议签名不写死
    参数名即无法实现，静态类型检查（SC-004）与对外文档都需要确切签名。
    下游 feature 确需改名者 MUST 走**契约修订**流程，MUST NOT 就地改型。

    **挂起**：各方法的**行为细节与实现** —— ``invoke`` → **B7F3（已交付 · 签名已放宽）**、``stream`` →
    B8F2（mode 枚举）、状态查询 → B15F1（已交付）、``update_state`` → B16F1（已交付）。
    **子图实现属 v2**（C26）；v1 只保 ``get_graph(xray=)`` 的**签名兼容**。
    ⚠️ **上行末句为被取代历史注记（2026-12-15 B27F1 · 拆分而不删）**：子图
    已交付（C26 兑现 · ``get_state(subgraphs=)`` 真实行为 + ``get_graph
    (xray=int|bool)`` 递归数据面）；「v2」措辞随 COMPAT v1 圆满清单作废。

    **对应契约**：C10（编译）/ C11（执行）/ C12（流式）/ C13（图结构导出）。
    """

    def invoke(
        self,
        input: StateDict | Command | None,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        context: Any = None,
    ) -> StateDict: ...

    def stream(
        self,
        input: StateDict,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        stream_mode: str | Sequence[str] | None = None,
        version: str = "v1",
        subgraphs: bool = False,
        context: Any = None,
    ) -> Iterator[dict[str, Any]]: ...

    def stream_events(
        self,
        input: StateDict,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        version: str = "v3",
    ) -> GraphRunStream: ...

    def get_graph(self, *, xray: int | bool = False) -> Graph: ...

    def get_state(
        self, config: RunConfig | Mapping[str, Any] | None, *, subgraphs: bool = False
    ) -> StateSnapshot | None: ...

    def get_state_history(
        self, config: RunConfig | Mapping[str, Any] | None
    ) -> Iterator[StateSnapshot]: ...

    def update_state(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        # ⚠️ 2026-12-11 B16F1 增量（FR-030 · 注解放宽 · 拆分而不删）：`None` **仅**
        # 与 `as_node=END` 搭配（清空任务形态 · 上游 main.py:1668-1730 同款）；
        # 其余 `None` 仍 `TypeError`（运行期校验不变 · 原注解 `StateDict` 为历史口径）。
        values: StateDict | None,
        as_node: str | None = None,
        *,
        task_id: str | None = None,
    ) -> RunConfig: ...

    def bulk_update_state(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        supersteps: Sequence[Sequence[StateUpdate]],
    ) -> RunConfig: ...

    # ── B30F1 增量（2026-12-18 · async 七法 · 与同步同参 + await/async 迭代）──

    async def ainvoke(
        self,
        input: StateDict | Command | None,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        context: Any = None,
    ) -> StateDict: ...

    def astream(
        self,
        input: StateDict,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        stream_mode: str | Sequence[str] | None = None,
        version: str = "v1",
        subgraphs: bool = False,
        context: Any = None,
    ) -> AsyncIterator[dict[str, Any]]: ...

    def astream_events(
        self,
        input: StateDict,
        config: RunConfig | Mapping[str, Any] | None = None,
        *,
        version: str = "v3",
        **kwargs: Any,
    ) -> Any: ...

    async def aget_state(
        self, config: RunConfig | Mapping[str, Any] | None, *, subgraphs: bool = False
    ) -> StateSnapshot | None: ...

    def aget_state_history(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        *,
        filter: Mapping[str, Any] | None = None,
        before: RunConfig | Mapping[str, Any] | None = None,
        limit: int | None = None,
    ) -> AsyncIterator[StateSnapshot]: ...

    async def aupdate_state(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        values: StateDict | None,
        as_node: str | None = None,
        *,
        task_id: str | None = None,
    ) -> RunConfig: ...

    async def abulk_update_state(
        self,
        config: RunConfig | Mapping[str, Any] | None,
        supersteps: Sequence[Sequence[StateUpdate]],
    ) -> RunConfig: ...
