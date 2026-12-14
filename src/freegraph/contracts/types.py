# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""freegraph 契约层的**核心类型** + ``StreamWriter`` 类型别名。

本模块定义后续全部 feature 都会引用的类型地基：

* :data:`StateDict` —— 状态字典（类型别名，与 ``dict[str, Any]`` 完全等价）；
* :data:`StreamWriter` —— 流写入器（类型别名，``Callable[[Any], None]``）；
* :class:`TimeoutPolicy` —— 超时策略（``run_timeout`` / ``idle_timeout``）；
* :class:`Send` —— 动态 fan-out 载荷（目标节点 + 自定义入参 + 超时策略）；
* :class:`Command` —— 命令原语（跳转 / 写入 / 恢复 / 目标图四个语义位）；
* :class:`Interrupt` —— 中断信息（``value`` / ``id``）；
* :class:`PregelTask` —— 一个任务的定格（``NamedTuple``）；
* :class:`StateSnapshot` —— 状态快照（某一时刻的完整定格）；
* :class:`RunConfig` —— 运行配置（单次运行的配置载体）。
* **B29F1 增量**（2026-12-12 · 节点策略载体 · 上游 ``langgraph.types`` /
  ``langgraph.errors`` 对位）：:class:`RetryPolicy` / :func:`default_retry_on` /
  :class:`CachePolicy` / :class:`TracePolicy` / :func:`omit_payload` /
  :class:`NodeError` + 私有 :class:`DeprecatedNodeKwargWarning`（不进 ``__all__`` ·
  ``GraphRunStreamBetaWarning`` 先例）。

本模块**零** freegraph 内部 import、**零**第三方 import（仅标准库），
因此可被外部项目单独消费（如 freechain 只取契约而不拖进运行时）。
"""

import hashlib
import uuid
import warnings
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field, fields
from datetime import timedelta
from typing import (
    Any,
    ClassVar,
    Generic,
    Literal,
    NamedTuple,
    TypeAlias,
    TypeVar,
    final,
)

from ._cache_key import default_cache_key
from .errors import FreegraphError

StateDict: TypeAlias = dict[str, Any]
"""**状态字典** —— 图状态的**稀疏**映射，只含「当前有值」的 key。

刻意做成**类型别名**而非新造类：节点函数注解 ``state: StateDict``
收到普通 dict 时类型检查必须通过（FR-002 / FR-014）。
**不支持**按 schema 参数化（``StateDict[MySchema]`` 是非法写法）——
需要具体字段补全的用户改用自己的 ``TypedDict`` 标注节点签名。
"""

N = TypeVar("N", bound=str)
"""**命令目标类型参数**（仅用于 ``Command[Literal[...]]`` 的图渲染推断）。"""

StreamWriter: TypeAlias = Callable[[Any], None]
"""**流写入器** —— 节点向 ``custom`` 流写自定义数据的可调用对象。

**上游同款**（``langgraph/types.py:138``）：``Callable[[Any], None]``。
由 :func:`freegraph.graph.get_stream_writer` 取得；无流时为 no-op。
"""


def _coerce_timeout_seconds(
    value: float | timedelta | None, *, field_name: str
) -> float | None:
    """把 ``float`` / ``timedelta`` 归一为**正数秒**（上游同款）。

    非正值 MUST 抛 ``ValueError``；``None`` 原样返回。
    """
    if value is None:
        return None
    seconds = value.total_seconds() if isinstance(value, timedelta) else float(value)
    if seconds <= 0:
        raise ValueError(f"{field_name} must be greater than 0")
    return seconds


@dataclass(frozen=True, slots=True, kw_only=True)
class TimeoutPolicy:
    """**超时策略** —— 节点尝试级超时的载体（**上游同款** · 2026-12-03 增量）。

    ================== ==================================== ==========
    字段               类型                                  缺省
    ================== ==================================== ==========
    ``run_timeout``    ``float | timedelta | None``          ``None``
    ``idle_timeout``   ``float | timedelta | None``          ``None``
    ``refresh_on``     ``Literal["auto", "heartbeat"]``       ``"auto"``
    ================== ==================================== ==========

    **构造期不做值校验**（与契约层「只注解、不校验」一致）；非正超时 /
    非法 ``refresh_on`` 的**拒绝只发生在** :meth:`coerce`。``coerce`` 把
    ``timedelta`` 字段归一为 **float 秒**（上游 ``langgraph/types.py:484-513``）。

    ⚠️ **超时执行**归 **B29F1**；本类只承载策略，不实现计时 / 取消。
    ⚠️ **2026-12-13 B29F1 销账**（拆分而不删）：拒绝面已兑现（T046 安全网 ·
    生效 timeout 非 ``None`` ⇒ ``_inner`` ``ValueError`` · 先于重试循环）；
    **计时 / 取消**面仍归 **B30F1**（native-async · X-03 留档）。
    """

    run_timeout: float | timedelta | None = None
    idle_timeout: float | timedelta | None = None
    refresh_on: Literal["auto", "heartbeat"] = "auto"

    @classmethod
    def coerce(
        cls, value: "float | timedelta | TimeoutPolicy | None"
    ) -> "TimeoutPolicy | None":
        """**归一**一个超时值（**上游同款** · ``langgraph/types.py:484-513``）。

        * ``None`` → ``None``；
        * ``float`` → ``TimeoutPolicy(run_timeout=value)``；
        * ``timedelta`` → ``TimeoutPolicy(run_timeout=value.total_seconds())``；
        * ``TimeoutPolicy`` → 校验 / 归一（``timedelta`` 字段归一为 float 秒）；
        * 两项超时均为 ``None`` → ``None``；
        * 非正超时 / 非法 ``refresh_on`` → ``ValueError``。
        """
        if value is None:
            return None
        if isinstance(value, TimeoutPolicy):
            run_timeout = value.run_timeout
            idle_timeout = value.idle_timeout
            refresh_on = value.refresh_on
        else:
            run_timeout = value
            idle_timeout = None
            refresh_on = "auto"

        if refresh_on not in ("auto", "heartbeat"):
            raise ValueError("refresh_on must be 'auto' or 'heartbeat'")

        run_seconds = _coerce_timeout_seconds(run_timeout, field_name="run_timeout")
        idle_seconds = _coerce_timeout_seconds(idle_timeout, field_name="idle_timeout")
        if run_seconds is None and idle_seconds is None:
            return None
        return cls(
            run_timeout=run_seconds,
            idle_timeout=idle_seconds,
            refresh_on=refresh_on,
        )


@dataclass(slots=True, eq=False)
class Send:
    """**动态 fan-out 的载荷** —— 把某个 ``arg`` 投递给目标节点 ``node``。

    * ``node`` —— 目标节点名（**必须是图中存在的节点** · 运行期校验归 B11F1）；
    * ``arg`` —— **逐字**传给目标节点的入参（**不校验** · 可为任意对象 / ``None``）；
    * ``timeout`` —— 本次推送任务的超时策略（**keyword-only** · 执行归 B29F1 ·
      ⚠️ 2026-12-13 销账：拒绝面已兑现（T046 安全网）· 计时/取消仍归 B30F1）。

    **2026-12-03 上游对齐**：本类为**可变类**（非 frozen）、**可哈希**；
    ``hash`` 为 ``hash((node, arg, timeout))`` ⇒ **``arg`` 不可哈希时 ``hash``
    抛 ``TypeError``**（上游同款 · ``langgraph/types.py:778``）。``repr`` 在
    ``timeout is None`` 时不显示 ``timeout``（上游同款）。

    .. note::
       **本版仅携带 ``timeout``**（2026-12-04 delta · B11F1）：fan-out 任务会把该
       策略带入任务元数据 / 导出描述符（键恒在 · ``null`` = 未提供 · **不静默丢**）；
       但**计时 / 取消 / 回退目标节点策略**等**执行**归 **B29F1**（GAP-1）——
       在 B29F1 落地前传入 ``timeout`` **不会**让任务提前超时。

       ⚠️ **2026-12-13 B29F1 销账**（拆分而不删 · N-9）：GAP-1 的**拒绝面**
       已兑现 —— 生效解析（Send > 节点 · 上游 ``_algo.py:1104`` 同款）+
       ``_inner`` 运行期安全网 ``ValueError``（文案逐字 · 先于重试循环 ·
       上游 ``_retry.py:580-583`` 代码序同款 · T046）；**计时 / 取消**面仍归
       **B30F1**（native-async · X-03 留档）。
    """

    node: str
    arg: Any
    timeout: TimeoutPolicy | None = field(default=None, kw_only=True)

    def __post_init__(self) -> None:
        self.timeout = TimeoutPolicy.coerce(self.timeout)

    def __hash__(self) -> int:
        return hash((self.node, self.arg, self.timeout))

    def __eq__(self, value: object) -> bool:
        return (
            isinstance(value, Send)
            and self.node == value.node
            and self.arg == value.arg
            and self.timeout == value.timeout
        )

    def __repr__(self) -> str:
        if self.timeout is None:
            return f"Send(node={self.node!r}, arg={self.arg!r})"
        return (
            f"Send(node={self.node!r}, arg={self.arg!r}, "
            f"timeout={self.timeout!r})"
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Command(Generic[N]):
    """**命令原语** —— 节点返回的命令，承载三个语义位。

    ============== ==================================== ==========
    字段            类型                                   缺省
    ============== ==================================== ==========
    ``goto``       ``str | Send | Sequence[str | Send] | None``  ``()``
    ``update``     ``StateDict | None``                    ``None``
    ``resume``     ``Any | None``                          ``None``
    ``graph``      ``str | None``                          ``None``
    ============== ==================================== ==========

    **填写规则（冻结 · 2026-11-12 上游对齐 P3 + 2026-12-03 增量）**：各语义位
    **可任意组合**（「跳转 + 写入」「恢复 + 跳转」均合法），互不排斥；**MUST NOT**
    再要求「至少填一个」—— 上游 ``Command`` **无任何构造期校验**
    （``langgraph/types.py:798-848``）⇒ 四位全为 ``None`` **合法**（= 什么都不做）。
    **2026-12-03**：``goto`` 缺省由 ``None`` 改为 **``()``**（撤销 Y-01）；显式
    ``goto=None`` 仍**容忍**；两者在运行期同为「不跳转」，但作为载体值可区分。
    某位**显式给了但内容为空**（``update={}`` / ``goto=()``）亦合法，
    语义为「该位不产生动作」——与「未提供」（``None``）**严格区分**。

    **浅不可变**：对象本身不可改（``frozen=True``），但 ``update`` 装的是 dict、
    ``goto`` 装列表时**其内容仍可变**。

    **``goto`` 不归一化**：传元组存元组、传列表存列表（与冻结注解逐字一致）。

    .. note::
       运行时（B9F1）解释 ``goto`` 时 MUST 先判 ``isinstance(x, str)`` ——
       ``str`` 本身也是 ``Sequence[str]``，顺序判断会把它拆成字符序列。
    """

    goto: str | Send | Sequence[str | Send] | None = ()
    #: ⚠️ **2026-11-12 上游对齐 P3**：``update`` 放宽为 ``Any | None``（**上游同款** ·
    #: 上游 ``langgraph/types.py:822``）⇒ 运行期**接受**的形态随之放宽为
    #: **dict** · **list/tuple of 2-tuples**（上游 ``types.py:836-840``）· 其余形态
    #: **仍显式失败**（**比上游更严** · 上游把它们塞进 ``__root__`` 通道 ⇒ 静默丢弃）。
    update: Any | None = None
    resume: Any | None = None
    #: ``graph`` —— 目标图（上游同款 · ``langgraph/types.py:821``）⇒
    #: ``graph=Command.PARENT`` 表示「跳向最近的父图」（上游的跨层传播写法）。
    #: ⚠️ **2026-12-15 B27F1 增量（T035 · 拆分而不删）**：原注记「freegraph v1
    #: **无子图** ⇒ 该槽位的**运行期语义**归 **B10F1**（**不越界**）」—— 前半
    #: 已过期（子图已交付）；后半与 COMPAT :42 / Q1 冻结裁定不符（笔误订正：
    #: 语义兑现 = 步 23 **B9F1**）。现状：B27F1 交付**运行期载体**
    #: （``ParentCommand`` 冒泡 · ns 层级 + 父图寻址）；语义兑现与验收 =
    #: 步 23 B9F1（Q1 · 本槽位不因载体就位而携带投递语义）。
    graph: str | None = None

    PARENT: ClassVar[Literal["__parent__"]] = "__parent__"
    """「跳向最近的父图」的字符串哨兵值。

    类属性（``ClassVar``）而**非**实例字段——dataclass 不会把它当字段，
    ``slots=True`` 也不会为它留槽位。节点名 ``__parent__`` 视为**保留名**
    （校验归 B7F2 / B9F1）。
    """

    # ⚠️ **2026-11-12 上游对齐 P3**：**无构造期校验**（上游 ``Command`` 同款 ·
    # ``langgraph/types.py:798-848`` 只有 ``__repr__`` 与 ``_update_as_tuples``）⇒
    # 原「三个语义位全空即抛 ``FreegraphError``」的校验**已删除**（原为裁定 21 的产物）。

    def __repr__(self) -> str:
        """**上游同款**（``langgraph/types.py:826-831``）—— 跳过**假值**字段。

        ⚠️ **2026-11-12 上游对齐 P3**：原先用 dataclass 的默认 ``repr``
        （会把 ``None`` 字段全列出来）⇒ 与上游**不同款** ⇒ 改为上游口径。
        """
        contents = ", ".join(
            f"{key}={value!r}" for key, value in asdict(self).items() if value
        )
        return f"Command({contents})"


@final
@dataclass(init=False, slots=True)
class Interrupt:
    """**中断信息** —— 一次中断的载荷（**上游同款** · 2026-12-03 增量）。

    ============== ============ ====================================
    字段            类型          语义
    ============== ============ ====================================
    ``value``      ``Any``       中断时携带的值（用户给的内容）
    ``id``         ``str``       中断的标识（可用于**直接恢复**这一次中断）
    ============== ============ ====================================

    ⚠️ **契约 C17**：中断结果的元素 MUST 带 ``.value`` 与 ``.id`` ⇒ 本类就是该结构的
    **载体**。

    **2026-12-03 上游对齐**：非 frozen ``@dataclass(init=False, slots=True)``；
    自定义 ``__init__(value, id="placeholder-id")``；``id`` 缺省
    **``"placeholder-id"``**（上游同款 · ``langgraph/types.py:570,602``）。
    ``from_ns(value, ns)`` 用标准库 ``hashlib.blake2b``（digest_size=16）派生
    **32 位十六进制** ``id``（与 **B10F1** 的 ``make_interrupt_id`` 同算法；
    上游用 ``xxh3_128`` ⇒ DIFF · 非更严）。``interrupt_id`` 是 ``id`` 的
    deprecated 别名（发 ``DeprecationWarning``）。非 frozen ⇒ **可变且不可哈希**。
    """

    value: Any
    id: str

    def __init__(self, value: Any, id: str = "placeholder-id") -> None:
        self.value = value
        self.id = id

    @classmethod
    def from_ns(cls, value: Any, ns: str) -> "Interrupt":
        """由**命名空间**派生 ``id``（与 B10F1 ``make_interrupt_id`` 同算法）。"""
        digest = hashlib.blake2b(
            ns.encode("utf-8"), digest_size=16
        ).hexdigest()
        return cls(value=value, id=digest)

    @property
    def interrupt_id(self) -> str:
        """``id`` 的 deprecated 别名（上游同款）。"""
        warnings.warn(
            "`interrupt_id` is deprecated. Use `id` instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.id


class PregelTask(NamedTuple):
    """**一个任务的定格** —— 某一时刻某个任务的记录（**上游同款** · 2026-12-03 增量）。

    ==================== ================================== ==============
    字段                  类型                                缺省
    ==================== ================================== ==============
    ``id``               ``str``                             —（必填）
    ``name``             ``str``                             —（必填）
    ``path``             ``tuple[str | int | tuple, ...]``   —（**必填**）
    ``error``            ``Exception | None``                ``None``
    ``interrupts``       ``tuple[Interrupt, ...]``           空元组
    ``state``            ``RunConfig | StateSnapshot | None`` ``None``
    ``result``           ``Any | None``                      ``None``
    ==================== ================================== ==============

    ⚠️ **上游同款**（``langgraph/types.py:637-646`` 的 ``PregelTask`` NamedTuple）⇒
    本类为 ``NamedTuple``（**可位置构造 / 下标 / 解包**）；``path`` **无缺省**。
    """

    id: str
    name: str
    path: tuple[str | int | tuple, ...]
    error: Exception | None = None
    interrupts: tuple[Interrupt, ...] = ()
    state: "RunConfig | StateSnapshot | None" = None
    result: Any | None = None


class StateUpdate(NamedTuple):
    """**一条状态更新条目** —— ``bulk_update_state`` 的内层元素（B16F1 增量 · FR-029）。

    ==================== ============================ ================== ==============
    字段                 类型                          缺省               说明
    ==================== ============================ ================== ==============
    ``values``           ``StateDict | None``         —（必填位）         ``None`` **仅**
                                                                          与 ``as_node=END``
                                                                          搭配（FR-030）
    ``as_node``          ``str | None``               ``None``            内层多条时必填
    ``task_id``          ``str | None``               ``None``            不透明归属键
    ==================== ============================ ================== ==============

    ⚠️ **上游同款**（``langgraph 1.2.11`` · ``types.py:631-634`` 的 ``StateUpdate``
    NamedTuple · 三字段**同名同序同缺省**）⇒ 本类为 ``NamedTuple``（**可位置构造 /
    下标 / 解包** · 3 元序列结构兼容 —— ``bulk_update_state`` 的转换判据 ·
    research §7 R-Δ4 / R-Δ7）；委托关系冻结：
    ``update_state ≡ bulk_update_state(config, [[StateUpdate(values, as_node, task_id)]])``
    （上游 ``pregel/main.py:2526`` 逐字同款）。
    """

    values: "StateDict | None"
    as_node: "str | None" = None
    task_id: "str | None" = None


@dataclass(frozen=True, slots=True, kw_only=True)
class RunConfig:
    """**运行配置** —— 单次运行的配置载体。

    ==================== ============================ ==========
    字段                 类型                          缺省
    ==================== ============================ ==========
    ``thread_id``       ``str | None``                ``None``
    ``context``         ``Any``                       ``None``
    ``metadata``        ``Mapping[str, Any]``         空映射
    ``tags``            ``Sequence[str]``             空序列
    ``configurable``    ``Mapping[str, Any]``         空映射
    ``max_concurrency`` ``int | None``                ``None``
    ``recursion_limit`` ``int``                       ``10007``
    ``run_name``        ``str | None``                ``None``
    ``run_id``          ``uuid.UUID | None``          ``None``
    ==================== ============================ ==========

    九字段**全部可选**，构造无前置条件。``thread_id`` 是**会话**标识
    （用户可指定）；``context`` 是**运行时上下文的独立通道**（C21），
    **不**塞进 ``configurable``；``metadata`` 与 ``tags`` 只作附加信息、
    **不参与标识**。

    ⚠️ **2026-11-12 上游对齐 P3**：新增 ``configurable`` / ``max_concurrency`` /
    ``recursion_limit`` / ``run_name`` / ``run_id`` 五个键（**上游同款** · 上游
    ``langchain_core/runnables/config.py:98,103,109,115,124``）⇒ **下游 langchain 传的
    ``RunnableConfig`` 可**原样**落进本类型 ⇒ 兼容性闭环。
    ⚠️ **2026-12-03 增量**：``recursion_limit: int = 10007``（上游有效默认 ·
    ``langgraph/_internal/_config.py:32``）、``run_id: uuid.UUID | None``（上游注解）；
    运行期**不校验值**、``run_id`` 仍被运行时忽略（B8F2 / B18F1）。
    ⚠️ 上游把 ``thread_id`` 放在 ``configurable`` **子字典**里（``langgraph/_internal/_constants.py:52``）⇒
    freegraph 保留**顶层** ``thread_id``（B1F1 的冻结面）**并**接受 ``configurable["thread_id"]``
    ⇒ 两种写法都work ⇒ 见 :meth:`resolved_thread_id`。

    **浅不可变**：对象本身不可改（``frozen=True``），但 ``metadata`` 装的是 dict，
    其内容仍可变。

    .. warning::
       **本类不可哈希** —— ``hash()`` 抛 ``TypeError``（因 ``metadata`` 装的是 dict）。
       不可变记录通常按值比较而非按哈希存入集合。

    **容器防御性拷贝**：构造时把 ``metadata`` / ``tags`` 拷为自身持有的新容器
    （``dict(...)`` / ``tuple(...)``），**浅拷贝**——嵌套容器仍与调用方共享同一对象。
    """

    thread_id: str | None = None
    context: Any = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    tags: Sequence[str] = field(default_factory=tuple)
    configurable: Mapping[str, Any] = field(default_factory=dict)
    max_concurrency: int | None = None
    recursion_limit: int = 10007
    run_name: str | None = None
    run_id: uuid.UUID | None = None

    def __post_init__(self) -> None:
        """构造期把 ``metadata`` / ``tags`` 拷为自身持有的新容器。

        ``frozen=True`` 下普通赋值会抛 ``FrozenInstanceError``，
        故 MUST 用 ``object.__setattr__``。拷贝为**浅拷贝**。

        本方法**不校验值**——``thread_id`` 的实际类型、``tags`` 的元素类型等
        均不在构造期校验（只做类型注解）。
        """
        object.__setattr__(self, "metadata", dict(self.metadata))
        object.__setattr__(self, "tags", tuple(self.tags))
        object.__setattr__(self, "configurable", dict(self.configurable))

    def resolved_thread_id(self) -> str | None:
        """返回**生效的**会话标识（**上游同款** · 2026-11-12 上游对齐 P3）。

        ⚠️ 上游把 ``thread_id`` 放在 ``configurable`` **子字典**里
        （``langgraph/_internal/_constants.py:52``）⇒ freegraph 两种写法都接受：
        ``configurable["thread_id"]`` **优先**于**顶层** ``thread_id``
        ⇒ 下游 langchain 原样传的 ``RunnableConfig`` 无需改写。
        """
        nested = self.configurable.get("thread_id")
        if isinstance(nested, str):
            return nested
        return self.thread_id

    @classmethod
    def from_dict(
        cls,
        d: Mapping[str, Any],
        *,
        ignore_unknown: bool = False,
    ) -> "RunConfig":
        """从**裸 dict** 构造运行配置。

        智能体上下文本就是 JSON，用户手上天然是裸 dict——有了这条路，
        运行入口将来（归 B7F3）就能容忍裸 dict 传入，调用方不必逐字段搬运。

        * **默认严格**：``d`` 中出现九字段之外的键时抛 :class:`FreegraphError`，
          消息**点名该键**——当场暴露 ``threadId`` 这类拼写错误，
          而不是静默吞掉（那会表现为「会话没记住」，极难查的 bug）。
        * **``ignore_unknown=True``** 走宽松：忽略未知键，正常构造。

        未知键的比对以 ``dataclasses.fields(cls)`` 为准——**不得**硬编码一份
        字段名清单（那会与 dataclass 脱节、迟早漂移）。
        """
        known = {f.name for f in fields(cls)}
        unknown = [key for key in d if key not in known]
        if unknown and not ignore_unknown:
            listed = ", ".join(repr(key) for key in unknown)
            raise FreegraphError(
                f"Unknown key(s) for RunConfig: {listed}. "
                f"Valid keys are: {', '.join(sorted(known))}. "
                "Pass ignore_unknown=True to ignore unknown keys."
            )
        return cls(**{key: value for key, value in d.items() if key in known})


@dataclass(frozen=True, slots=True, kw_only=True)
class StateSnapshot:
    """**状态快照** —— 某一时刻的完整定格。

    ==================== ============================ ====================
    字段                  类型                          语义
    ==================== ============================ ====================
    ``values``           ``StateDict``                 该时刻的完整状态（稀疏映射）
    ``next``             ``tuple[str, ...]``           本步之后要执行的节点名
    ``config``           ``RunConfig``                 取回该快照所用的运行配置
    ``metadata``         ``Mapping[str, Any] | None``  附加信息（**可为 None**）
    ``created_at``       ``str | None``                创建时刻（UTC ISO-8601 · **可为 None**）
    ``parent_config``    ``RunConfig | None``          取**父快照**所用的配置（**可为 None**）
    ``tasks``            ``tuple[PregelTask, ...]``    本步任务列表
    ``interrupts``       ``tuple[Interrupt, ...]``     本步发生的中断
    ==================== ============================ ====================

    八字段**全部必填**（无缺省值）——不存在「字段缺失的快照」。
    ``next`` 的**空元组** = 无后续节点。``created_at`` 与 ``metadata`` 的**类型可空**
    （**上游同款** · 上游 ``langgraph/types.py:692,694``）⇒ 契约层**不**强制它们非空。
    ⚠️ **2026-11-12 上游对齐 P3**：新增 ``parent_config``（上游 ``types.py:696``）·
    ``created_at`` / ``metadata`` 放宽为**可空**（上游 ``types.py:692,694``）·
    ``tasks`` / ``interrupts`` 的元素类型**收紧**为 ``PregelTask`` / ``Interrupt``
    （上游 ``types.py:698,700``）⇒ 字段集合与上游**逐字同构**。

    **浅不可变**：对象本身不可改（``frozen=True``），但 ``values`` /
    ``metadata`` 装的是可变容器，其内容仍可变。

    **容器防御性拷贝**：构造时**只拷** ``metadata``（快照**没有** ``tags`` 字段）
    ——``dict(...)``，**浅拷贝**。
    """

    values: StateDict
    next: tuple[str, ...]
    config: RunConfig
    metadata: Mapping[str, Any] | None
    created_at: str | None
    parent_config: RunConfig | None
    tasks: tuple[PregelTask, ...]
    interrupts: tuple[Interrupt, ...]

    def __post_init__(self) -> None:
        """构造期**只拷** ``metadata``（``dict(...)``，浅拷贝；**可为 None** ⇒ 不拷）。

        ``frozen=True`` 下普通赋值会抛 ``FrozenInstanceError``，
        故 MUST 用 ``object.__setattr__``。

        本方法**不校验值**——``created_at`` 的格式不符**不抛错**
        （格式合规是生产者、即各持久化后端的责任）。
        """
        if self.metadata is not None:
            object.__setattr__(self, "metadata", dict(self.metadata))


# ── B29F1 增量（2026-12-12 · 节点策略载体 · 上游 langgraph.types / errors 对位）──


def _http_lib_error(exc: BaseException, *, lib: str, cls_name: str) -> bool:
    """**零 import 鸭子判定** —— 异常类 MRO  walk 匹配 ``lib.cls_name``。

    ⚠️ **X-01 实现形态**（G2 第三方档硬约束 · ``ALLOWED_THIRD_PARTY`` 为空集）：
    上游 ``default_retry_on`` 函数顶部**硬 import** httpx / requests
    （``_internal/_retry.py:2-3`` · 缺库 ⇒ ``ImportError``）—— 契约层 **MUST NOT**
    含任何第三方 import 语句（G2 AST 全扫描 · 含函数内惰性 import）⇒ 本实现以
    **MRO 类名鸭子**替代（``type(exc).__mro__`` 逐类比对 ``__module__`` 顶层包 +
    ``__name__``）：

    * 装库环境：真实 ``httpx.HTTPStatusError`` / ``requests.HTTPError``（**含子类** ·
      MRO 命中）⇒ 判定与上游 isinstance 逐字一致；
    * 缺库环境：该库异常类型**不可能出现** ⇒ 分支恒 dead ⇒ 无 ``ImportError``
      （上游会炸 · 本实现更确定口径 = 自研区 ② 登记）。

    病态边缘登记：response 存在但无 ``status_code`` ⇒ 本实现返回 ``False``
    （上游抛 ``AttributeError`` · 更确定口径 · 同上登记）。
    """
    root = lib
    for klass in type(exc).__mro__:
        module = getattr(klass, "__module__", "") or ""
        if module.split(".")[0] == root and klass.__name__ == cls_name:
            return True
    return False


def default_retry_on(exc: Exception) -> bool:
    """**缺省重试判定** —— 上游逐字对位（``langgraph/_internal/_retry.py:1-28``）。

    判定面（上游顺序保持 · 上游 ``langgraph.types`` 公开导出 · 官方文档
    ``fault-tolerance.md:99`` 展示用户 import）：

    1. ``ConnectionError`` ⇒ ``True``；
    2. httpx ``HTTPStatusError`` ⇒ 5xx ⇒ ``True``；
    3. requests ``HTTPError`` ⇒ 5xx ⇒ ``True``（无 response ⇒ ``True``）；
    4. 排除清单 12 类（``ValueError`` / ``TypeError`` / ``ArithmeticError`` /
       ``ImportError`` / ``LookupError`` / ``NameError`` / ``SyntaxError`` /
       ``RuntimeError`` / ``ReferenceError`` / ``StopIteration`` /
       ``StopAsyncIteration`` / ``OSError``）⇒ ``False``；
    5. 其余 ⇒ ``True``。

    ⚠️ **X-01 零依赖鸭子降级**（spec 偏离登记 X-01 · 自研区 ①②）：HTTP 分支以
    :func:`_http_lib_error` **零 import MRO 类名鸭子**实现（G2 第三方档硬约束 ·
    契约层 MUST NOT 含第三方 import 语句）—— 装库环境行为与上游逐字一致 ·
    缺库环境不炸且分支恒 dead。差分环境两库实装（httpx 0.29.0 / requests 2.34.2
    在案 · 2026-12-12）⇒ 判定面差分可验 SAME。
    """
    if isinstance(exc, ConnectionError):
        return True
    if _http_lib_error(exc, lib="httpx", cls_name="HTTPStatusError"):
        status = getattr(getattr(exc, "response", None), "status_code", None)
        return isinstance(status, int) and 500 <= status < 600
    if _http_lib_error(exc, lib="requests", cls_name="HTTPError"):
        response = getattr(exc, "response", None)
        if response is None:
            return True
        status = getattr(response, "status_code", None)
        return isinstance(status, int) and 500 <= status < 600
    if isinstance(
        exc,
        (
            ValueError,
            TypeError,
            ArithmeticError,
            ImportError,
            LookupError,
            NameError,
            SyntaxError,
            RuntimeError,
            ReferenceError,
            StopIteration,
            StopAsyncIteration,
            OSError,
        ),
    ):
        return False
    return True


class RetryPolicy(NamedTuple):
    """**重试策略载体** —— 上游逐字对位（``langgraph/types.py:418-437`` · NamedTuple）。

    六字段同名同序同缺省（⚠️ 怪癖逐字 · 原则 XI 纪律 ②）：

    ================== ================= ==========================================
    字段               缺省              语义
    ================== ================= ==========================================
    ``initial_interval`` ``0.5``         首次重试前秒数
    ``backoff_factor``   ``2.0``         每次重试后间隔乘数
    ``max_interval``     ``128.0``       两次重试间最大秒数
    ``max_attempts``     ``3``           最大尝试次数（**含首次**）
    ``jitter``           ``True``        间隔加随机抖动（**加性** ``uniform(0,1)``
                                         秒 · 执行侧照抄 · MUST NOT「修正」）
    ``retry_on``         ``default_retry_on`` 异常类 / 类序列 / callable
    ================== ================= ==========================================

    ⚠️ **NamedTuple 怪癖照抄**：``RetryPolicy`` 本身即 ``Sequence``（上游同款 ·
    上游 ``PregelNode`` 的 ``isinstance(retry_policy, RetryPolicy)`` 归一分支
    ``_read.py:190-193`` 正因如此）⇒ 归一在搬运层（``_build_spec``）做 ·
    载体自身零逻辑。
    """

    initial_interval: float = 0.5
    backoff_factor: float = 2.0
    max_interval: float = 128.0
    max_attempts: int = 3
    jitter: bool = True
    retry_on: (
        type[Exception] | Sequence[type[Exception]] | Callable[[Exception], bool]
    ) = default_retry_on


KeyFuncT = TypeVar("KeyFuncT", bound=Callable[..., str | bytes])


@dataclass(frozen=True, slots=True, kw_only=True)
class CachePolicy(Generic[KeyFuncT]):
    """**缓存策略载体** —— 上游对位（``langgraph/types.py:521-530``）。

    * ``key_func`` —— 从节点输入派生缓存键（缺省 :func:`default_cache_key` ·
      上游 ``_internal/_cache.py:26-31`` 逐字 · 私有模块 ``_cache_key`` 引用）；
    * ``ttl`` —— 缓存条目存活秒数（``None`` = 永不过期 · 上游同款）。

    **构造期不做值校验**（与契约层「只注解、不校验」纪律一致 · 上游
    ``_DC_KWARGS`` = kw_only + slots + frozen 同款）。
    """

    key_func: KeyFuncT = default_cache_key  # type: ignore[assignment]
    ttl: int | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class TracePolicy:
    """**Trace 策略载体** —— 上游对位（``langgraph/types.py:533-560``）。

    docstring 三点对位（上游语义逐字）：

    1. **只变换节点自身 run 的记录**（child runs / root run 不受影响）；
    2. **Not intended to redact secrets**（明文非脱敏 · freegraph MUST NOT
       加脱敏语义 —— spec FR-005）；
    3. 处理器收节点**原始输入输出值**（非归一化 kwargs dict）· 返回要记录的值。
    """

    process_inputs: Callable[[Any], Any] | None = None
    """可选 callable —— 输入记录前变换（可省略 / 摘要大载荷）。"""

    process_outputs: Callable[[Any], Any] | None = None
    """可选 callable —— 输出记录前变换（可省略 / 摘要大载荷）。"""


def omit_payload(_value: Any) -> dict[str, Any]:
    """``TracePolicy`` 辅助 —— 记录空载荷、整体丢弃值（上游逐字对位 ``types.py:561-569``）。

    Use as ``process_inputs`` and/or ``process_outputs`` on a ``TracePolicy`` to keep a node's
    span and its timing while omitting its inputs/outputs from the trace.
    """
    return {}


@dataclass(frozen=True, slots=True)
class NodeError:
    """**失败上下文载体** —— 上游对位（``langgraph/errors.py:148-166`` · frozen dataclass）。

    经**类型注解**注入（handler 签名带 ``NodeError`` 注解 ⇒ 运行期注入 · 上游
    ``_algo.py:1236-1238`` ``CONFIG_KEY_NODE_ERROR`` 对位 · freegraph =
    contextvar + 签名注入 · research R-3）。

    ⚠️ **落点 = 本文件（types.py）而非 errors.py**：freegraph 版图 = types 载体 /
    errors 异常族（``contracts/errors.py`` 自述「内核异常族的唯一定义处」）——
    ``NodeError`` 非异常（上游落 ``errors.py`` · 模块布局差异登记 · 语义面逐字）。
    """

    node: str
    """Name of the node whose execution failed."""

    error: BaseException
    """The exception raised by the failed node."""


class DeprecatedNodeKwargWarning(DeprecationWarning):
    """**节点注册废弃关键字告警**（freegraph 自有 · **私有** —— 不进 ``__all__``）。

    上游 ``LangGraphDeprecatedSinceV05`` 对位物（langchain-core 类别 · 零依赖红线
    不可 import · ``GraphRunStreamBetaWarning`` 先例口径）：``add_node(retry=...)``
    / ``add_node(input=...)`` **调用时**发出（上游 ``state.py:762-775`` 同款 ·
    别名映射仅当正关键字为 ``None``）。
    """
