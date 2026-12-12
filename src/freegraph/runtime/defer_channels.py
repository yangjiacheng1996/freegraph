# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **defer 族通道**（defer 载体 + 屏障双类）—— 属 **B5F1 增量
2026-12-06**（通道面扩容 · W3 · FR-101 / FR-102 / FR-103 / FR-106）。

**类清单**（类名与上游逐字 · ``langgraph 1.2.11`` · 2026-12-06 实测重核实）：

* :class:`LastValueAfterFinish`（``channels/last_value.py:81-151``）——
  **defer 必需载体**（COMPAT B5F1 行 :34 · B28F1 四件套的载体 ·
  ``BaseChannel[Value, Value, tuple[Value, bool]]`` 的 checkpoint 形状）；
* :class:`NamedBarrierValue`（``channels/named_barrier_value.py:13-81``）——
  等到**全部具名值**都收到才放行（``names`` / ``seen``）；
* :class:`NamedBarrierValueAfterFinish`（``named_barrier_value.py:84-167``）——
  **defer join 通道载体**（上游消费方 ``graph/state.py:1561-1568``：多源汇合
  ``join:<源们>:<目标>`` 通道 · 目标 ``defer=True`` ⇒ AfterFinish 变体）。

**判据权威**：``specs/b5f1-channels/data-model.md`` §7.1–§7.3 · 契约
``channel-contract.md`` §8（不变量 I-24 / I-25 / I-26）。

⚠️ **边界**（FR-111 · 增量 Q5 = A）：本模块只交付**载体 + 通道级语义** ——
全局 ``finish()`` 收官接线归 **B7F1** · defer 全局静默门 / checkpoint
``finished`` 位 / 去告警归 **B28F1**（MUST NOT「顺手实现」越界）。

✅ **2026-12-12 · B28F1 已兑现注记**（拆分而不删）：defer 全局静默门已由
**B28F1** 交付（**版本门接线** · 发起者拍板选项 A ·
``specs/b28f1-defer-global-finalizer/research.md`` R-1）—— 门控复用**边触发源
版本账本**，本模块载体（``LastValueAfterFinish`` / ``NamedBarrierValueAfterFinish``）
**运行期不实例化**（与上方 B7F4 触发层屏障**并存**登记同款 · 迁移候选归后续
治理）；``finished`` 位语义经「载体层 + 调度账本层」双层承接核验
（SC-005 · Sqlite set 载荷 serde 边界显式登记）；去告警已交付。

⚠️ **与 B7F4 的关系**（增量 Q2 = A · 更替登记 #10）：B7F4 的**触发层**屏障
（``superstep._trigger_groups``「组内全」）与本模块的屏障通道类**并存**
（各自 owner · 触发层行为**零改动**）；语义重叠 ⇒ 「迁移候选」登记给后续步
（v1 期治理机制 · 原则 XI / XII + COMPAT 维护规则 · **不是 v2**）。

⚠️ **双类各自直承** :class:`~freegraph.runtime.channel.Channel`（**非**继承
关系 —— 上游 ``named_barrier_value.py:13`` 与 ``:84-85`` 实测）。

**怪癖登记**（原则 XI 逐字含怪癖 · MUST NOT「修正」）：

* ``LastValueAfterFinish``：**无**多值冲突 guard（一步多值取**末值** ·
  ``last_value.py:122-128`` · 对照 ``LastValue`` 的 guard :59-64）·
  ``update`` **复位** ``finished``（:126）；
* ``NamedBarrierValue``：全收时 ``get()`` 返回 **``None``**（:69-72 ——
  放行是**信号**不是值）；
* ``NamedBarrierValueAfterFinish``：``update`` **不复位** ``finished``
  （:134-145 · 与 ``LastValueAfterFinish`` 的 :126 复位**分立**）。

**依赖纪律**（FR-107）：只标准库 + freegraph 包内；MUST NOT import 任何
第三方（``langchain*`` / ``langgraph*`` / ``langsmith`` / ``pydantic`` /
``typing_extensions``）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .channel import Channel, _MISSING
from .errors import EmptyChannelError, InvalidUpdateValueError

__all__ = [
    "LastValueAfterFinish",
    "NamedBarrierValue",
    "NamedBarrierValueAfterFinish",
]


class LastValueAfterFinish(Channel):
    """**defer 载体**通道 —— 只存最后收到的值、**只在 ``finish()`` 之后可用**、
    可用后即清除（上游 docstring 逐字 ``last_value.py:84-85``）。

    **构造签名**（freegraph 冻结族 · data-model §7.1）::

        LastValueAfterFinish(key: str, value_type: Any)

    **怪癖**（逐字含怪癖）：**无**一步多值冲突 guard —— ``update([1, 2])``
    取**末值**不报错（对照 ``LastValue`` 有 guard · 上游本类 :122-128 无
    guard · 更替登记 #5 勘正版）；``update`` **复位** ``finished``（:126）
    ⇒ finish 后再写入 ⇒ 又不可用（I-24）。

    **checkpoint 载荷形状**（登记给 B14F1 的持久化集成）：``(value,
    finished)`` 二元组 · 无值 ⇒ ``_MISSING``（上游 :110-120 · 即
    ``BaseChannel[Value, Value, tuple[Value, bool]]`` 的第三类型参数）。

    **上游对照**：``channels/last_value.py:81-151``。
    """

    __slots__ = ("_finished",)

    def __init__(self, key: str, value_type: Any) -> None:
        """初始：无值 + ``finished`` 假（上游 :92-95）。"""
        super().__init__(key, value_type)
        self._finished: bool = False

    @property
    def finished(self) -> bool:
        """是否已 ``finish()``（上游槽 ``finished`` :87 对位 · §7.10 注册表）。"""
        return self._finished

    def update(self, values: Sequence[Any]) -> bool:
        """空序列 ⇒ 无操作返假（:123-124）；非空 ⇒ **复位 ``finished``** +
        存**末值**（:126-127 · 无 guard 怪癖）。"""
        if len(values) == 0:
            return False
        self._finished = False
        self._value = values[-1]
        return True

    def finish(self) -> bool:
        """有值且尚未 finished ⇒ 置位返真；否则返假（上游 :138-143）。"""
        if not self._finished and self._value is not _MISSING:
            self._finished = True
            return True
        return False

    def get(self) -> Any:
        """无值**或**未 finished ⇒ 抛 ``EmptyChannelError``（:145-148 ·
        「只在 finish 之后可用」）。"""
        if self._value is _MISSING or not self._finished:
            raise EmptyChannelError(self._key)
        return self._value

    def is_available(self) -> bool:
        """有值**且** finished（:150-151）。"""
        return self._value is not _MISSING and self._finished

    def consume(self) -> bool:
        """finished ⇒ 复位双槽（「可用后即清除」的清除动作 · :130-136）；
        否则返假。"""
        if self._finished:
            self._finished = False
            self._value = _MISSING
            return True
        return False

    def clear(self) -> bool:
        """**无条件**复位双槽（基线语义 · plan I-4 与 ``consume()`` 语义分立）·
        返回「是否发生复位」（幂等）。"""
        if self._value is _MISSING and not self._finished:
            return False
        self._value = _MISSING
        self._finished = False
        return True

    def checkpoint(self) -> Any:
        """``(value, finished)`` 二元组 · 无值 ⇒ ``_MISSING``（上游 :110-113）。"""
        if self._value is _MISSING:
            return _MISSING
        return (self._value, self._finished)

    def from_checkpoint(self, checkpoint: Any) -> "Channel":
        """按载荷重建（ABC 抽象方法 · :115-120 同款）。"""
        empty = type(self)(self._key, self._value_type)
        if checkpoint is not _MISSING:
            empty._value, empty._finished = checkpoint
        return empty


class NamedBarrierValue(Channel):
    """**屏障**通道 —— 等到**全部具名值**都收到才放行（上游 docstring 逐字
    ``named_barrier_value.py:14`` · ``names`` / ``seen`` 槽 :16）。

    **构造签名**（data-model §7.2 · ``key`` 在前 · ``names`` 语义上游逐字）::

        NamedBarrierValue(key: str, value_type: Any, names: set)

    **怪癖**：全收时 ``get()`` 返回 **``None``**（:69-72 —— 放行是**信号**
    不是值）。**边界**：``names`` 空集 ⇒ 空真（vacuous）即「全收」⇒ 构造后
    即可用（I-25）。

    **与 B7F4 的关系**（增量 Q2 = A）：本类 = 上游「屏障通道载体」的
    freegraph 对位（上游消费方 ``graph/state.py:1561-1568``）；B7F4 的触发层
    屏障**零改动** ⇒ 两套载体**并存**（各自 owner）。

    **上游对照**：``channels/named_barrier_value.py:13-81``。
    """

    __slots__ = ("_names", "_seen")

    def __init__(self, key: str, value_type: Any, names: set[Any]) -> None:
        """``names`` **按引用**持有（上游 :21-24 同款 · 调用方构造后 MUST NOT
        突变）；``seen`` 每实例**新建**空集。"""
        super().__init__(key, value_type)
        self._names = names
        self._seen: set[Any] = set()

    @property
    def names(self) -> set[Any]:
        """具名值集合（**按引用** · 上游槽 ``names`` 对位）。"""
        return self._names

    @property
    def seen(self) -> set[Any]:
        """已收到的具名值集合（上游槽 ``seen`` 对位）。"""
        return self._seen

    def update(self, values: Sequence[Any]) -> bool:
        """逐值判定（上游 :56-67）：∈ ``names`` 且 ∉ ``seen`` ⇒ 记账返真；
        重复 ⇒ **不重复记账**；∉ ``names`` ⇒ **显式失败**（消息要点上游
        逐字 · 结构化字段不带用户值 · FR-017 ⑥ 同纪律）。"""
        updated = False
        for value in values:
            if value in self._names:
                if value not in self._seen:
                    self._seen.add(value)
                    updated = True
            else:
                raise InvalidUpdateValueError(
                    self._key,
                    InvalidUpdateValueError.REASON_NOT_IN_NAMES,
                    message=(
                        f"At key '{self._key}': Value {value} "
                        f"not in {self._names}"
                    ),
                )
        return updated

    def get(self) -> Any:
        """不全收 ⇒ 抛 ``EmptyChannelError``；**全收 ⇒ 返回 ``None``**
        （:69-72 · 怪癖逐字）。"""
        if self._seen != self._names:
            raise EmptyChannelError(self._key)
        return None

    def is_available(self) -> bool:
        """``seen == names``（:74-75 · 空 ``names`` 空真）。"""
        return self._seen == self._names

    def consume(self) -> bool:
        """全收 ⇒ ``seen`` 重绑**新空集**返真（:77-81）；否则返假。"""
        if self._seen == self._names:
            self._seen = set()
            return True
        return False

    def clear(self) -> bool:
        """**无条件** ``seen`` 清空（plan I-4 语义分立）· 返回「是否发生复位」
        （``seen`` 非空 ⇒ 真 · 幂等）。"""
        if not self._seen:
            return False
        self._seen = set()
        return True

    def checkpoint(self) -> Any:
        """``seen``（**按引用** · 上游 :46-47 · **MUST 覆写** —— ABC 缺省取
        ``get()`` 而本类不全收时抛错）。"""
        return self._seen

    def from_checkpoint(self, checkpoint: Any) -> "Channel":
        """按 ``seen`` 重建（ABC 抽象方法 · :49-54 同款 · 按引用赋值）。"""
        empty = type(self)(self._key, self._value_type, self._names)
        if checkpoint is not _MISSING:
            empty._seen = checkpoint
        return empty

    def copy(self) -> "NamedBarrierValue":
        """``seen`` **拷贝**（上游 :39-43 同款 · MUST 覆写 —— ABC 缺省经
        ``from_checkpoint(checkpoint())`` 会**按引用共享**可变集合）。"""
        empty = type(self)(self._key, self._value_type, self._names)
        empty._seen = self._seen.copy()
        return empty


class NamedBarrierValueAfterFinish(Channel):
    """**defer join** 屏障通道载体（上游 ``named_barrier_value.py:84-167`` ·
    与 :class:`NamedBarrierValue` **各自直承**通道抽象 · **非**继承 —— 上游
    ``:84-85`` 实测）。

    **构造签名**（data-model §7.3）::

        NamedBarrierValueAfterFinish(key: str, value_type: Any, names: set)

    **defer 定位**（FR-103 ⑧ · FR-111）：上游 ``defer=True`` 节点的 join 通道
    载体（``graph/state.py:1563-1565``）⇒ **B28F1** 的 defer 兑现消费本类；
    本增量只交付**载体 + 通道级语义**（全局接线归 B7F1 · 静默门 / ``finished``
    位 / 去告警归 B28F1）。

    **怪癖**：``update`` **不复位** ``finished``（:134-145 · 对照
    ``LastValueAfterFinish`` 的 :126 复位）；全收时 ``get()`` 返回 ``None``
    （:147-150 · 同基类怪癖）。

    **checkpoint 载荷形状**（登记给 B14F1）：``(seen, finished)`` 二元组
    （:124-131）。
    """

    __slots__ = ("_names", "_seen", "_finished")

    def __init__(self, key: str, value_type: Any, names: set[Any]) -> None:
        super().__init__(key, value_type)
        self._names = names
        self._seen: set[Any] = set()
        self._finished: bool = False

    @property
    def names(self) -> set[Any]:
        """具名值集合（**按引用**）。"""
        return self._names

    @property
    def seen(self) -> set[Any]:
        """已收到的具名值集合。"""
        return self._seen

    @property
    def finished(self) -> bool:
        """是否已 ``finish()``（上游槽 ``finished`` :89 对位）。"""
        return self._finished

    def update(self, values: Sequence[Any]) -> bool:
        """``seen`` 累积规则与 :class:`NamedBarrierValue` **逐字同**（:134-145 ·
        **不**复位 ``finished`` —— 怪癖分立）。"""
        updated = False
        for value in values:
            if value in self._names:
                if value not in self._seen:
                    self._seen.add(value)
                    updated = True
            else:
                raise InvalidUpdateValueError(
                    self._key,
                    InvalidUpdateValueError.REASON_NOT_IN_NAMES,
                    message=(
                        f"At key '{self._key}': Value {value} "
                        f"not in {self._names}"
                    ),
                )
        return updated

    def finish(self) -> bool:
        """尚未 finished **且全收** ⇒ 置位返真；否则返假（:162-167）。"""
        if not self._finished and self._seen == self._names:
            self._finished = True
            return True
        return False

    def get(self) -> Any:
        """未 finished **或**不全收 ⇒ 抛 ``EmptyChannelError``；否则 ``None``
        （:147-150 · 怪癖同基类）。"""
        if not self._finished or self._seen != self._names:
            raise EmptyChannelError(self._key)
        return None

    def is_available(self) -> bool:
        """finished **且**全收（:152-153）。"""
        return self._finished and self._seen == self._names

    def consume(self) -> bool:
        """finished 且全收 ⇒ 复位**双槽**（:155-160）；否则返假。"""
        if self._finished and self._seen == self._names:
            self._finished = False
            self._seen = set()
            return True
        return False

    def clear(self) -> bool:
        """**无条件**复位三槽（plan I-4 语义分立）· 返回「是否发生复位」。"""
        if not self._seen and not self._finished:
            return False
        self._seen = set()
        self._finished = False
        return True

    def checkpoint(self) -> Any:
        """``(seen, finished)`` 二元组（:124-125 · **MUST 覆写** —— ABC 缺省
        取 ``get()`` 而本类未全收/未 finish 时抛错）。"""
        return (self._seen, self._finished)

    def from_checkpoint(self, checkpoint: Any) -> "Channel":
        """按二元组重建（ABC 抽象方法 · :127-131 同款）。"""
        empty = type(self)(self._key, self._value_type, self._names)
        if checkpoint is not _MISSING:
            empty._seen, empty._finished = checkpoint
        return empty

    def copy(self) -> "NamedBarrierValueAfterFinish":
        """``seen`` 拷贝 + ``finished``（上游 :116-122 同款 · MUST 覆写）。"""
        empty = type(self)(self._key, self._value_type, self._names)
        empty._seen = self._seen.copy()
        empty._finished = self._finished
        return empty
