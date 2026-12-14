# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **可选四类通道**（``AnyValue`` / ``UntrackedValue`` /
``Topic`` / ``DeltaChannel``）—— 属 **B5F1 增量 2026-12-06**（通道面扩容 ·
W4 · FR-104 · 增量 Q1 = A 一批全量）。

**类清单**（类名与上游逐字 · ``langgraph 1.2.11`` · 2026-12-06 实测重核实）：

* :class:`AnyValue`（``channels/any_value.py:15-71``）—— 存末值（「假定多值
  全等」）· **怪癖：空序列 ⇒ 清除**（:52-58）；
* :class:`UntrackedValue`（``channels/untracked_value.py:15-73``）—— 存末值 ·
  **永不 checkpoint**（:48-49）· ``guard`` 参数（:23 · 缺省真）；
* :class:`Topic`（``channels/topic.py:23-94``）—— 可配置 PubSub 主题 ·
  **怪癖：非 accumulate ⇒ 每次 ``update`` 调用开头先清**（:77-85）· 一层
  list 摊平（``_flatten`` :13-18）；
* :class:`DeltaChannel`（``channels/delta.py:25-204``）—— **批式归约**
  ``reducer(state, [writes])``（:181-183 · **非**基线二元 ``(a, b)`` ·
  ``binary-criterion.md`` 判定表 D 增行的载体）· **Beta**（上游 :29-37
  warning 逐字在案 · 治理登记 DR-7：上游版本变化 MUST 重新核实）。

**判据权威**：``specs/b5f1-channels/data-model.md`` §7.4–§7.7 · 契约
``channel-contract.md`` §8（不变量 I-27 / I-31 / I-32）。

⚠️ **``DeltaChannel`` 的交付面拆分**（FR-104 · plan D-23）：本模块只交付
**通道侧**（批式归约 + Overwrite 分支 + 构造校验 + ``checkpoint()`` 恒
``_MISSING`` + 最小 ``from_checkpoint()``）；**delta 快照集成面**
（``_DeltaSnapshot`` blob / ``replay_writes`` / saver 的
``get_delta_channel_history`` 对接）按基线裁定归 **B14F1**（上游
``delta.py:8-19`` import ``langgraph.checkpoint.*`` ⇒ **MUST NOT 照抄** ——
原则 XI「不抄依赖」· 零依赖红线 FR-107）。

⚠️ **消费路径**（analyze 轮 C2 裁定 · v1 审计表在案）：四类**不由 schema
推导**（FR-108 ⑤ · 上游注解注入 ``_is_field_channel`` 的 freegraph 对位属
既有 Out of Scope「通道注解形态」· 消费路径 = **显式构造**）。

**依赖纪律**（FR-107）：只标准库（``copy`` / ``collections.abc`` /
``typing``）+ freegraph 包内；MUST NOT import 任何第三方。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import copy as _copy
from collections.abc import Callable, Sequence
from typing import Any

from .channel import (
    Channel,
    _ABSTRACT_CONTAINER_MAP,
    _MISSING,
    _strip_type_wrappers,
)
from .errors import EmptyChannelError, InvalidUpdateValueError
from .overwrite import _get_overwrite

__all__ = [
    "AnyValue",
    "DeltaChannel",
    "Topic",
    "UntrackedValue",
]


class AnyValue(Channel):
    """存**末值**的通道 —— 「假定多值全等」（上游 docstring 逐字
    ``any_value.py:16-17`` · **无**多值冲突 guard）。

    **构造签名**（data-model §7.4）::

        AnyValue(key: str, value_type: Any)

    **怪癖**（I-27 · 上游 :52-58 逐字）：**空序列 ⇒ 清除** —— 有值 ⇒ 置无值
    返**真**；无值 ⇒ 返**假**。（与 ``LastValue`` / ``BinaryOperatorAggregate``
    的空序列 no-op **不同** · 与 ``EphemeralValue`` 的 P2-a 口径同款 ——
    空序列行为**逐类上游同款** · 更替登记 #3 勘正版。）

    **上游对照**：``channels/any_value.py:15-71``。
    """

    __slots__ = ()

    def update(self, values: Sequence[Any]) -> bool:
        """空序列 ⇒ **清除**怪癖（:52-58）；非空 ⇒ 存**末值**（:59-61 · 无
        guard）。"""
        if len(values) == 0:
            if self._value is _MISSING:
                return False
            self._value = _MISSING
            return True
        self._value = values[-1]
        return True

    def get(self) -> Any:
        """无值 ⇒ 抛 ``EmptyChannelError``（:63-66）。"""
        if self._value is _MISSING:
            raise EmptyChannelError(self._key)
        return self._value

    def is_available(self) -> bool:
        """恒不抛错（:68-69）。"""
        return self._value is not _MISSING

    def clear(self) -> bool:
        """**无条件** ⇒ 无值（plan I-4 语义分立）· 返回「是否发生复位」。"""
        if self._value is _MISSING:
            return False
        self._value = _MISSING
        return True

    def from_checkpoint(self, checkpoint: Any) -> "Channel":
        """按载荷重建（ABC 抽象方法 · 上游 :46-50 同款）。"""
        empty = type(self)(self._key, self._value_type)
        if checkpoint is not _MISSING:
            empty._value = checkpoint
        return empty


class UntrackedValue(Channel):
    """存**末值**、**永不 checkpoint** 的通道（上游 docstring 逐字
    ``untracked_value.py:16`` · ``guard`` 参数 :23）。

    **构造签名**（data-model §7.5）::

        UntrackedValue(key: str, value_type: Any, guard: bool = True)

    * ``guard=True``（缺省）且一步多值 ⇒ **显式失败**（上游 :56-65 · 消息
      要点逐字）；``guard=False`` ⇒ 取**末值**；
    * ``checkpoint()`` **恒** ``_MISSING``（「never checkpointed」· 上游
      :48-49 · I-31）；
    * ``copy()`` **保值**（上游 :40-46 · **MUST 覆写** —— ABC 缺省经
      ``from_checkpoint(checkpoint())`` = ``from_checkpoint(_MISSING)`` 会
      **丢值**）；
    * ``from_checkpoint()`` **不恢复值**（恒初始态 · 上游 :51-54 · 但
      ``guard`` 随实例）。

    **上游对照**：``channels/untracked_value.py:15-73``。
    """

    __slots__ = ("_guard",)

    def __init__(self, key: str, value_type: Any, guard: bool = True) -> None:
        super().__init__(key, value_type)
        self._guard: bool = guard

    @property
    def guard(self) -> bool:
        """是否禁止一步多值（``EphemeralValue.guard`` 同款先例 · §7.10）。"""
        return self._guard

    def update(self, values: Sequence[Any]) -> bool:
        """空序列 ⇒ 无操作返假（:56-58）；``guard`` 真且多值 ⇒ 显式失败
        （:59-63 · 值不变）；否则存**末值**。"""
        if len(values) == 0:
            return False
        if len(values) != 1 and self._guard:
            raise InvalidUpdateValueError(
                self._key,
                InvalidUpdateValueError.REASON_GUARD_MULTI_VALUE,
                message=(
                    f"At key '{self._key}': UntrackedValue(guard=True) can "
                    "receive only one value per step. Use guard=False if you "
                    "want to store any one of multiple values."
                ),
            )
        self._value = values[-1]
        return True

    def get(self) -> Any:
        """无值 ⇒ 抛 ``EmptyChannelError``（:67-70）。"""
        if self._value is _MISSING:
            raise EmptyChannelError(self._key)
        return self._value

    def is_available(self) -> bool:
        """恒不抛错（:72-73）。"""
        return self._value is not _MISSING

    def clear(self) -> bool:
        """**无条件** ⇒ 无值 · 返回「是否发生复位」。"""
        if self._value is _MISSING:
            return False
        self._value = _MISSING
        return True

    def checkpoint(self) -> Any:
        """**恒** ``_MISSING``（「never checkpointed」· 上游 :48-49 · MUST
        覆写 ABC 缺省）。"""
        return _MISSING

    def from_checkpoint(self, checkpoint: Any) -> "Channel":
        """**不恢复值**（恒初始态 · 上游 :51-54 逐字）· ``guard`` 随实例。"""
        return type(self)(self._key, self._value_type, self._guard)

    def copy(self) -> "UntrackedValue":
        """**保值**浅共享（上游 :40-46 · MUST 覆写 —— ABC 缺省会丢值）。"""
        empty = type(self)(self._key, self._value_type, self._guard)
        empty._value = self._value
        return empty


def _flatten(values: Sequence[Any]) -> Any:
    """**一层 list 摊平**生成器（上游 ``topic.py:13-18`` **逐字**）—— 嵌套
    list **不再**展开。"""
    for value in values:
        if isinstance(value, list):
            yield from value
        else:
            yield value


class Topic(Channel):
    """可配置 **PubSub 主题**通道（上游 docstring 逐字 ``topic.py:25-28``）。

    **构造签名**（data-model §7.6）::

        Topic(key: str, value_type: Any, accumulate: bool = False)

    * **怪癖**（上游 :77-85 逐字）：非 ``accumulate`` ⇒ **每次 ``update``
      调用开头先清空**已积值（**清空调用计入返回值**）；
    * 写入值支持**一层 list 摊平**（``_flatten`` :13-18）；
    * ``get()`` ⇒ 值**列表副本**（:87-90）· 空 ⇒ ``EmptyChannelError``
      **实例（带 ``key``）** —— 上游抛**类本身**（:91）⇒ **机制差异登记**
      （freegraph 基线 FR-017 冻结面优先 · 捕获行为无可观察差异 · 同裁定
      6 / 17 先例）；
    * ``checkpoint()`` **MUST 覆写**（按引用返 ``_values`` · 上游 :63-65 ——
      ABC 缺省取 ``get()`` 会返**副本**且空时抛错）；
    * ``from_checkpoint()`` 的 **tuple 向后兼容分支不照抄**（上游 :66-75 ——
      freegraph 无历史载荷形态 · 迁移 shim 非语义怪癖 · data-model §7.6
      登记）。

    **上游对照**：``channels/topic.py:23-94``。
    """

    __slots__ = ("_values", "_accumulate")

    def __init__(self, key: str, value_type: Any, accumulate: bool = False) -> None:
        super().__init__(key, value_type)
        self._values: list[Any] = []
        self._accumulate: bool = accumulate

    @property
    def values(self) -> list[Any]:
        """已积值列表（上游槽 ``values`` 对位 · **按引用**）。"""
        return self._values

    @property
    def accumulate(self) -> bool:
        """是否跨调用累积（上游槽 ``accumulate`` 对位）。"""
        return self._accumulate

    def update(self, values: Sequence[Any]) -> bool:
        """非 ``accumulate`` ⇒ **调用开头先清**（怪癖 · :78-81）；一层摊平
        （:13-18）；有摊平值 ⇒ 记账返真。"""
        updated = False
        if not self._accumulate:
            updated = bool(self._values)
            self._values = []
        flat_values = tuple(_flatten(values))
        if flat_values:
            updated = True
            self._values.extend(flat_values)
        return updated

    def get(self) -> Any:
        """非空 ⇒ **列表副本**（:87-90）；空 ⇒ 抛 ``EmptyChannelError``
        **实例（带 key）**（上游抛类本身 ⇒ 机制差异登记）。"""
        if self._values:
            return list(self._values)
        raise EmptyChannelError(self._key)

    def is_available(self) -> bool:
        """``bool(values)``（:93-94）。"""
        return bool(self._values)

    def clear(self) -> bool:
        """**无条件**清空 · 返回「是否发生复位」。"""
        if not self._values:
            return False
        self._values = []
        return True

    def checkpoint(self) -> Any:
        """``_values``（**按引用** · 上游 :63-65 · MUST 覆写）。"""
        return self._values

    def from_checkpoint(self, checkpoint: Any) -> "Channel":
        """按 list 恢复（ABC 抽象方法 · tuple 向后兼容分支**不照抄**）。"""
        empty = type(self)(self._key, self._value_type, self._accumulate)
        if checkpoint is not _MISSING:
            empty._values = checkpoint
        return empty

    def copy(self) -> "Topic":
        """``_values`` **拷贝**（上游 :52-58 同款）。"""
        empty = type(self)(self._key, self._value_type, self._accumulate)
        empty._values = self._values.copy()
        return empty


class DeltaChannel(Channel):
    """**批式归约**通道（上游 docstring ``delta.py:26-63`` · **Beta** :29-37 ·
    治理登记 DR-7）。

    **构造签名**（data-model §7.7 · ``key`` 在前 · freegraph 冻结族）::

        DeltaChannel(
            key: str,
            value_type: Any,
            reducer: Callable[[Any, Sequence[Any]], Any],
            snapshot_frequency: int = 1000,
        )

    * **归约器签名** ``(state, [write1, write2, ...]) -> new_state`` ——
      **非**基线二元 ``(a, b)``（**新归约形态** · ``binary-criterion.md``
      判定表 D 增行的载体 · FR-108 ③）· **按引用**持有（FR-014 同纪律）；
    * **初始「无值」**（上游 :98）—— 空实例**写入期**推导（:181 · 对照基线
      BinOp 的构造期推导 · data-model §7.7 按类差异）；**不可实例化** ⇒
      异常**向上传播**（MUST NOT 套用 FR-006③ 的「无值」语义）；
    * 类型归一 = 基线既有 ``_strip_type_wrappers`` + 抽象容器映射
      （``channel.py:321-378`` 复用 · 上游 :82-90 同款 6 项）；
    * 批内 ``Overwrite``（第二个 ⇒ 显式失败 · :163-172）⇒ **整批被取代**
      （:174-180 早退 · ``copy.copy`` 浅拷贝 · ``None`` 包装 ⇒ 空实例 ——
      与 binop 的「之前照常归约 / 之后跳过」口径之差 · I-28 · 两者都逐字 ·
      MUST NOT 互相「统一」）；
    * ``checkpoint()`` **恒** ``_MISSING``（:193-204 · 快照 blob 决策归
      ``create_checkpoint`` ⇒ **B14F1**）；``from_checkpoint()`` 最小形态；
    * 构造校验：归约器 ``None`` ⇒ ``ValueError`` · 不可调用 ⇒ ``TypeError``
      （基线 FR-025 家族）· ``snapshot_frequency <= 0`` ⇒ 内置 ``ValueError``
      （上游 :77-79 消息逐字）。

    **上游对照**：``channels/delta.py:25-204``（Beta · 快照集成面归 B14F1）。
    """

    __slots__ = ("_snapshot_frequency",)

    def __init__(
        self,
        key: str,
        value_type: Any,
        reducer: Callable[..., Any],
        snapshot_frequency: int = 1000,
    ) -> None:
        """构造校验（基线 FR-025 家族 + 上游 :77-79）· 初始「无值」。"""
        if reducer is None:
            raise ValueError(
                f"Channel {key!r} is declared with a reducer but the reducer is empty"
            )
        if not callable(reducer):
            raise TypeError(
                f"Channel {key!r} reducer must be a callable, "
                f"got {type(reducer).__name__}"
            )
        if snapshot_frequency <= 0:
            raise ValueError(
                f"snapshot_frequency must be a positive int, got {snapshot_frequency}"
            )
        super().__init__(key, value_type)
        self._reducer = reducer
        self._snapshot_frequency: int = snapshot_frequency

    @property
    def snapshot_frequency(self) -> int:
        """快照频率（每 N 次更新写快照 blob · 决策归 B14F1 · §7.10 注册表）。"""
        return self._snapshot_frequency

    def _base_value(self) -> Any:
        """写入期空实例推导（上游 :181 同款）：剥离 + 抽象容器映射后
        ``typ()`` —— **不可实例化 ⇒ 异常向上传播**（MUST NOT 套用
        FR-006③ 的「无值」语义 · data-model §7.7）。"""
        stripped = _strip_type_wrappers(self._value_type)
        concrete = _ABSTRACT_CONTAINER_MAP.get(stripped, stripped)
        return concrete()

    def update(self, values: Sequence[Any]) -> bool:
        """空 ⇒ 返假（:160-161）；批内 ``Overwrite`` ⇒ **整批被取代**
        （:163-180 · 第二个 ⇒ 显式失败）；否则**批式归约**
        ``reducer(base, list(values))``（:181-183）。"""
        if not values:
            return False
        overwrite_idx: int | None = None
        for index, value in enumerate(values):
            is_overwrite, _ = _get_overwrite(value)
            if is_overwrite:
                if overwrite_idx is not None:
                    raise InvalidUpdateValueError(
                        self._key,
                        InvalidUpdateValueError.REASON_DOUBLE_OVERWRITE,
                    )
                overwrite_idx = index
        if overwrite_idx is not None:
            _, overwrite_value = _get_overwrite(values[overwrite_idx])
            self._value = (
                _copy.copy(overwrite_value)
                if overwrite_value is not None
                else self._base_value()
            )
            return True
        base = self._base_value() if self._value is _MISSING else self._value
        self._value = self._reducer(base, list(values))  # type: ignore[misc]
        return True

    def get(self) -> Any:
        """无值 ⇒ 抛 ``EmptyChannelError``（:185-188）。"""
        if self._value is _MISSING:
            raise EmptyChannelError(self._key)
        return self._value

    def is_available(self) -> bool:
        """恒不抛错（:190-191）。"""
        return self._value is not _MISSING

    def clear(self) -> bool:
        """**无条件** ⇒ 无值 · 返回「是否发生复位」。"""
        if self._value is _MISSING:
            return False
        self._value = _MISSING
        return True

    def checkpoint(self) -> Any:
        """**恒** ``_MISSING``（:193-204 · 快照 blob 决策归
        ``create_checkpoint`` ⇒ **B14F1** · MUST 覆写）。"""
        return _MISSING

    def from_checkpoint(self, checkpoint: Any) -> "Channel":
        """最小形态：按载荷恢复或空实例（``_DeltaSnapshot`` 形状冻结归
        **B14F1** · DR-7）。"""
        empty = type(self)(
            self._key, self._value_type, self._reducer, self._snapshot_frequency
        )
        if checkpoint is not _MISSING:
            empty._value = checkpoint
        return empty

    def copy(self) -> "DeltaChannel":
        """值**浅拷贝**（上游 :104-110 同款 · 非共享 —— 与 ``UntrackedValue``
        的保值共享**分立** · 两处都逐字）。"""
        new = type(self)(
            self._key, self._value_type, self._reducer, self._snapshot_frequency
        )
        new._value = self._value if self._value is _MISSING else _copy.copy(self._value)
        return new


# ── B27F1 · T043：DeltaChannel 写侧时机（R-10 · FR-029 · Q6 = A · I-11）──
#
# 上游母版：``pregel/_checkpoint.py:50-71`` ``delta_channels_to_snapshot``
# （纯谓词 · 无变更）+ ``_internal/_config.py:33-35``
# ``DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT``。
#
# ⚠️ **零环境变量红线**（自研区① · ``recursion_limit=10007`` 内置先例同款）：
# 上游经 ``getenv("LANGGRAPH_DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT", "5000")``
# 读取 —— freegraph **MUST NOT** 读任何环境变量 ⇒ **源码内置常量**。

#: 快照双触发的 superstep 上限（上游 ``_internal/_config.py:33-35`` 缺省
#: **5000** · 源码内置 · 零 env）。
DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT = 5000


def delta_channels_to_snapshot(
    channels: Any,
    counters_since_delta_snapshot: Any,
) -> set[str]:
    """**双触发快照谓词**（上游 ``pregel/_checkpoint.py:50-71`` **逐字**对位 ·
    纯函数 · 无变更）。

    通道快照时机 = ``updates >= ch.snapshot_frequency`` **或**
    ``supersteps >= DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT``；**不可用**
    （无值）通道不触发（上游 ``is_available()`` 守卫同款）。
    """
    result: set[str] = set()
    for name, ch in channels.items():
        if not isinstance(ch, DeltaChannel) or not ch.is_available():
            continue
        updates, supersteps = counters_since_delta_snapshot.get(name, (0, 0))
        if (
            updates >= ch.snapshot_frequency
            or supersteps >= DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT
        ):
            result.add(name)
    return result
