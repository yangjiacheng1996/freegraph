# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**可选四类通道语义**（`AnyValue` · `UntrackedValue` · `Topic` · `DeltaChannel`）
—— B5F1 增量 2026-12-06（T049 · **SC-104** · FR-104 · 不变量 I-27 / I-31 / I-32）。

**判据来源**（唯一权威）：``specs/b5f1-channels/data-model.md`` §7.4–§7.7 ·
spec 增量节 FR-104（含 **5 处怪癖中的 3 处**：``AnyValue`` 空序列清除 ·
``Topic`` 调用开头先清 · DeltaChannel「整批被 Overwrite 取代」与 binop 口径之差）。

**上游对照**（``langgraph 1.2.11`` · 2026-12-06 实测重核实）：
``channels/any_value.py:15-71`` · ``channels/untracked_value.py:15-73`` ·
``channels/topic.py:13-94`` · ``channels/delta.py:25-204``（**Beta** · :29-37 ·
治理登记 DR-7：快照集成面归 **B14F1** · 本文件只验**通道侧**）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import collections.abc
from typing import Annotated, Any

import pytest

from freegraph.runtime import (
    AnyValue,
    DeltaChannel,
    EmptyChannelError,
    InvalidUpdateValueError,
    Overwrite,
    Topic,
    UntrackedValue,
)
from freegraph.runtime.channel import MISSING

# ── AnyValue（§7.4）────────────────────────────────────────────────────────


def test_anyvalue_starts_unavailable() -> None:
    """SC-104：构造后「无值」（上游 :23-25）。"""
    channel = AnyValue("k", int)
    assert channel.is_available() is False
    with pytest.raises(EmptyChannelError):
        channel.get()


def test_anyvalue_update_takes_last_value_without_guard() -> None:
    """SC-104：存**末值**（「假定多值全等」· **无** guard · 上游 :52-61）。"""
    channel = AnyValue("k", int)
    assert channel.update([1]) is True
    assert channel.update([2]) is True
    assert channel.get() == 2
    assert channel.update([3, 4]) is True  # 一次多值 ⇒ 取末值、不报错
    assert channel.get() == 4


def test_anyvalue_empty_sequence_clears() -> None:
    """SC-104 怪癖（I-27 · 上游 :53-58）：**空序列 ⇒ 清除** —— 有值 ⇒ 置无值
    返**真**；无值 ⇒ 返**假**。（与 ``EphemeralValue`` 的 P2-a 口径同款 ·
    与 ``LastValue`` / ``BinaryOperatorAggregate`` 的 no-op 不同 —— 逐类上游
    同款 · 更替登记 #3 勘正版。）"""
    channel = AnyValue("k", int)
    assert channel.update([]) is False  # 无值 ⇒ 假
    channel.update([1])
    assert channel.update([]) is True  # 有值 ⇒ 清除、返真
    assert channel.is_available() is False
    assert channel.update([]) is False  # 再空 ⇒ 假（幂等）


def test_anyvalue_none_is_a_legal_value() -> None:
    """SC-104：写 ``None`` ⇒ 「有值」（基线 FR-011 ③ 纪律对新增类同样成立）。"""
    channel = AnyValue("k", object)
    channel.update([None])
    assert channel.is_available() is True
    assert channel.get() is None


def test_anyvalue_clear_and_idempotent() -> None:
    """SC-104：``clear()`` 无条件 ⇒ 无值 · 幂等（plan I-4 语义分立）。"""
    channel = AnyValue("k", int)
    channel.update([1])
    assert channel.clear() is True
    assert channel.is_available() is False
    assert channel.clear() is False


def test_anyvalue_checkpoint_roundtrip() -> None:
    """SC-104：``checkpoint()`` = 值或 ``MISSING``（ABC 缺省 ≡ 上游 :71-72）·
    ``from_checkpoint`` 按载荷恢复（:46-50 · **MISSING ⇒ 空实例**）· ``copy()``
    浅共享。"""
    channel = AnyValue("k", object)
    assert channel.checkpoint() is MISSING
    payload: dict[str, Any] = {"a": 1}
    channel.update([payload])
    assert channel.checkpoint() is payload
    restored = channel.from_checkpoint(payload)
    assert restored.get() is payload
    clone = channel.copy()
    assert clone.get() is payload
    empty = AnyValue("k", int).from_checkpoint(MISSING)
    assert empty.is_available() is False


def test_anyvalue_holds_no_reducer() -> None:
    """SC-104：``AnyValue`` 不持有归约器。"""
    assert AnyValue("k", int).reducer is None


# ── UntrackedValue（§7.5）──────────────────────────────────────────────────


def test_untracked_starts_unavailable_with_guard_default() -> None:
    """SC-104：构造后「无值」· ``guard`` 缺省**真**（上游 :23-26）。"""
    channel = UntrackedValue("k", int)
    assert channel.guard is True
    assert channel.is_available() is False
    with pytest.raises(EmptyChannelError):
        channel.get()


def test_untracked_guard_true_rejects_multi_value() -> None:
    """SC-104：``guard=True`` 一步多值 ⇒ ``InvalidUpdateValueError(reason=
    guard_multi_value)`` 且值**不变**（上游 :56-65 · 消息要点逐字）。"""
    channel = UntrackedValue("k", int)
    channel.update([1])
    with pytest.raises(InvalidUpdateValueError) as excinfo:
        channel.update([2, 3])
    assert excinfo.value.reason == "guard_multi_value"
    assert excinfo.value.key == "k"
    assert "only one value per step" in str(excinfo.value)
    assert channel.get() == 1  # 值不变


def test_untracked_guard_false_takes_last() -> None:
    """SC-104：``guard=False`` ⇒ 多值取**末值**不报错（上游 :56-65）。"""
    channel = UntrackedValue("k", int, guard=False)
    assert channel.guard is False
    assert channel.update([2, 3]) is True
    assert channel.get() == 3


def test_untracked_empty_update_is_no_op() -> None:
    """SC-104：空序列 ⇒ 无操作返假（上游 :56-58 —— 与 ``AnyValue`` 的清除
    怪癖**不同** · 逐类上游同款）。"""
    channel = UntrackedValue("k", int)
    assert channel.update([]) is False
    channel.update([1])
    assert channel.update([]) is False
    assert channel.get() == 1


def test_untracked_checkpoint_is_always_missing() -> None:
    """SC-104 / I-31：「never checkpointed」—— ``checkpoint()`` **恒** ``MISSING``
    （上游 :48-49 · MUST 覆写 ABC 缺省）。"""
    channel = UntrackedValue("k", int)
    channel.update([1])
    assert channel.checkpoint() is MISSING


def test_untracked_from_checkpoint_discards_value_keeps_guard() -> None:
    """SC-104 / I-31：``from_checkpoint`` **不恢复值**（恒初始态 · 上游
    :51-54）但 ``guard`` 随实例。"""
    channel = UntrackedValue("k", int, guard=False)
    channel.update([9])
    restored = channel.from_checkpoint(9)
    assert restored.is_available() is False
    assert restored.guard is False


def test_untracked_copy_preserves_value() -> None:
    """SC-104 / I-31：``copy()`` **保值**浅共享（上游 :40-46 · **MUST 覆写** ——
    走 ABC 缺省（``from_checkpoint(checkpoint())`` = ``from_checkpoint(MISSING)``）
    会**丢值**）。"""
    channel = UntrackedValue("k", object)
    payload: dict[str, Any] = {"u": 1}
    channel.update([payload])
    clone = channel.copy()
    assert clone.get() is payload
    assert clone.guard is True


def test_untracked_clear_and_idempotent() -> None:
    """SC-104：``clear()`` 无条件 ⇒ 无值 · 幂等。"""
    channel = UntrackedValue("k", int)
    channel.update([1])
    assert channel.clear() is True
    assert channel.is_available() is False
    assert channel.clear() is False


# ── Topic（§7.6）───────────────────────────────────────────────────────────


def test_topic_starts_unavailable_and_get_raises_instance_with_key() -> None:
    """SC-104：构造后不可用 · ``get()`` 抛 ``EmptyChannelError`` **实例（带
    ``key``）** —— 上游抛**类本身**（topic.py:91）⇒ 机制差异登记（捕获行为
    无可观察差异 · FR-017 冻结面优先）。"""
    channel = Topic("k", int)
    assert channel.is_available() is False
    with pytest.raises(EmptyChannelError) as excinfo:
        channel.get()
    assert excinfo.value.key == "k"


def test_topic_non_accumulate_clears_on_call_start() -> None:
    """SC-104 怪癖（上游 :77-85）：``accumulate=False`` ⇒ **每次 ``update``
    调用开头先清空**已积值（**清空调用计入返回值**）。"""
    channel = Topic("k", int)
    assert channel.update([1]) is True
    assert channel.values == [1]
    assert channel.update([2]) is True  # 开头先清 [1] ⇒ 积值只剩 [2]
    assert channel.values == [2]
    assert channel.update([]) is True  # 空批也「计入」清空 ⇒ 返真且积值清空
    assert channel.values == []
    assert channel.is_available() is False
    assert channel.update([]) is False  # 已空 ⇒ 返假


def test_topic_accumulate_true_keeps_values() -> None:
    """SC-104：``accumulate=True`` ⇒ 跨调用**累积**（上游 :78-81 分支不触发）。"""
    channel = Topic("k", int, accumulate=True)
    assert channel.accumulate is True
    assert channel.update([1]) is True
    assert channel.update([2]) is True
    assert channel.values == [1, 2]
    assert channel.update([]) is False  # 空批 ⇒ 无变化返假（不清空）
    assert channel.values == [1, 2]


def test_topic_flattens_one_level_only() -> None:
    """SC-104：写入值支持**一层 list 摊平**（上游 ``_flatten`` :13-18 同款）——
    嵌套 list **不再**展开。"""
    channel = Topic("k", int, accumulate=True)
    channel.update([[1, 2], 3])
    assert channel.values == [1, 2, 3]
    channel.update([[4, [5]]])
    assert channel.values == [1, 2, 3, 4, [5]]  # 只摊一层


def test_topic_get_returns_a_copy() -> None:
    """SC-104：``get()`` ⇒ 值**列表副本**（上游 :87-90）—— 改返回值不污染
    通道。"""
    channel = Topic("k", int, accumulate=True)
    channel.update([1])
    snapshot = channel.get()
    assert snapshot == [1]
    snapshot.append(99)
    assert channel.values == [1]


def test_topic_clear_and_idempotent() -> None:
    """SC-104：``clear()`` 无条件 ⇒ 清空 · 幂等。"""
    channel = Topic("k", int, accumulate=True)
    channel.update([1])
    assert channel.clear() is True
    assert channel.values == []
    assert channel.clear() is False


def test_topic_checkpoint_and_copy() -> None:
    """SC-104：``checkpoint()`` = 积值（**按引用** · 上游 :63-65 · MUST 覆写 ——
    ABC 缺省取 ``get()`` 会返**副本**且空时抛错）；``copy()`` = 列表**拷贝**
    （:52-58）；``from_checkpoint`` 按 list 恢复（:66-75 · **tuple 向后兼容
    分支不照抄** —— freegraph 无历史载荷形态 · data-model §7.6 登记）。"""
    channel = Topic("k", int, accumulate=True)
    channel.update([1, 2])
    assert channel.checkpoint() is channel.values
    clone = channel.copy()
    assert clone.values == [1, 2]
    assert clone.values is not channel.values
    restored = channel.from_checkpoint([7])
    assert restored.values == [7]
    empty = Topic("k", int).from_checkpoint(MISSING)
    assert empty.values == []


def test_topic_holds_no_reducer() -> None:
    """SC-104：``Topic`` 不持有归约器。"""
    assert Topic("k", int).reducer is None


# ── DeltaChannel（§7.7 · Beta 治理登记 DR-7）──────────────────────────────


def _recorder(calls: list[tuple[Any, list[Any]]]) -> Any:
    """批式归约收集器（断言**第二参是 list** · 基线签名 ``(state, [writes])``）。"""

    def reducer(state: Any, writes: list[Any]) -> Any:
        calls.append((state, list(writes)))
        return ("merged", state, tuple(writes))

    return reducer


def test_delta_construct_validation() -> None:
    """SC-104：构造校验 —— 归约器 ``None`` ⇒ ``ValueError`` · 不可调用 ⇒
    ``TypeError``（基线 FR-025 家族）· ``snapshot_frequency <= 0`` ⇒ 内置
    ``ValueError``（上游 :77-79 消息逐字）· 缺省 **1000**。"""
    with pytest.raises(ValueError):
        DeltaChannel("k", list, None)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        DeltaChannel("k", list, 3)  # type: ignore[arg-type]
    with pytest.raises(ValueError) as excinfo:
        DeltaChannel("k", list, _recorder([]), snapshot_frequency=0)
    assert "snapshot_frequency must be a positive int" in str(excinfo.value)
    assert DeltaChannel("k", list, _recorder([])).snapshot_frequency == 1000


def test_delta_starts_unavailable() -> None:
    """SC-104 / I-32：初始「**无值**」—— 空实例**写入期**推导（对照基线
    BinOp 的构造期推导 · data-model §7.7 按类差异）。"""
    channel = DeltaChannel("k", list, _recorder([]))
    assert channel.is_available() is False
    with pytest.raises(EmptyChannelError):
        channel.get()


def test_delta_batched_reduction_shape() -> None:
    """SC-104 / I-32：批式归约 ``reducer(state, [writes])`` —— **第二参是
    list**（收集器断言）；首写 ``base`` = 写入期空实例（上游 :181-183）。"""
    calls: list[tuple[Any, list[Any]]] = []
    channel = DeltaChannel("k", list, _recorder(calls))
    assert channel.update([1, 2]) is True
    assert calls == [([], [1, 2])]  # base = []（写入期推导）· writes 是 list
    assert channel.get() == ("merged", [], (1, 2))
    # 二次写入 ⇒ base = 当前值
    assert channel.update([3]) is True
    assert calls[1] == (("merged", [], (1, 2)), [3])


def test_delta_update_empty_is_no_op() -> None:
    """SC-104：空序列 ⇒ 无操作返假（上游 :160-161）。"""
    channel = DeltaChannel("k", list, _recorder([]))
    assert channel.update([]) is False
    assert channel.is_available() is False


def test_delta_overwrite_replaces_whole_batch() -> None:
    """SC-104 怪癖（I-32 · 上游 :174-180 **早退**）：批内存在 ``Overwrite`` ⇒
    **整批被取代**（``Overwrite`` **之前**的普通值也**不**归约 —— 与 binop
    的「之前照常归约」口径之差 · 两者都逐字 · MUST NOT 互相「统一」）。"""
    calls: list[tuple[Any, list[Any]]] = []
    channel = DeltaChannel("k", list, _recorder(calls))
    channel.update([1])  # 先建立一个值
    calls.clear()
    assert channel.update([2, Overwrite(value=["b"]), 3]) is True
    assert channel.get() == ["b"]  # 整批被取代
    assert calls == []  # 归约器一次都没被调


def test_delta_overwrite_none_value_yields_empty_instance() -> None:
    """SC-104（上游 :178-179）：``Overwrite(value=None)`` ⇒ 值 = **空实例**
    （``typ()``）而非 ``None``。"""
    channel = DeltaChannel("k", list, _recorder([]))
    channel.update([Overwrite(value=None)])
    assert channel.get() == []


def test_delta_double_overwrite_raises() -> None:
    """SC-104：同批第二个 ``Overwrite`` ⇒ ``InvalidUpdateValueError(reason=
    double_overwrite)``（上游 :163-172）且值**不变**。"""
    channel = DeltaChannel("k", list, _recorder([]))
    channel.update([1])
    before = channel.get()
    with pytest.raises(InvalidUpdateValueError) as excinfo:
        channel.update([Overwrite(value=[1]), Overwrite(value=[2])])
    assert excinfo.value.reason == "double_overwrite"
    assert "only one Overwrite value" in str(excinfo.value)
    assert channel.get() == before


def test_delta_checkpoint_always_missing_and_copy_semantics() -> None:
    """SC-104 / I-32：``checkpoint()`` **恒** ``MISSING``（上游 :193-204 ·
    快照 blob 决策归 B14F1）；``copy()`` = 值**浅拷贝**（上游 :104-110 ·
    非共享 —— 用**可变**值断言身份；不可变值（tuple）的 ``copy.copy``
    返同一对象是 CPython 常规语义）；``from_checkpoint`` 最小形态。"""
    channel = DeltaChannel("k", list, _recorder([]))
    channel.update([1])
    assert channel.checkpoint() is MISSING
    # 可变值（list）⇒ copy 是**新对象**（浅拷贝非共享）
    mutable_channel = DeltaChannel("k", list, lambda state, writes: list(state) + list(writes))
    mutable_channel.update([1])
    clone = mutable_channel.copy()
    value = mutable_channel.get()
    assert clone.get() == value
    assert clone.get() is not value  # 浅拷贝（非共享）
    # 元组值（不可变）⇒ copy.copy 返同一对象（常规语义 · 两侧上游同款）
    restored = channel.from_checkpoint(channel.get())
    assert restored.get() == channel.get()
    empty = DeltaChannel("k", list, _recorder([])).from_checkpoint(MISSING)
    assert empty.is_available() is False


def test_delta_uninstantiable_type_raises_at_write() -> None:
    """SC-104（上游 :181 同款）：值类型**不可实例化** ⇒ 写入期异常**向上传播**
    —— MUST NOT 套用基线 FR-006③ 的「无值」语义（data-model §7.7 按类差异）。"""
    channel = DeltaChannel("k", Any, _recorder([]))
    with pytest.raises(TypeError):
        channel.update([1])


def test_delta_normalizes_abstract_container_types() -> None:
    """SC-104：类型归一 = 基线既有剥离 + 抽象容器映射（``channel.py:321-378``
    复用 · 上游 :82-90 同款 6 项）—— ``Annotated[Sequence[int], …]`` ⇒
    写入期 ``base`` 是 ``list``。"""
    calls: list[tuple[Any, list[Any]]] = []
    channel = DeltaChannel(
        "k", Annotated[collections.abc.Sequence[int], "meta"], _recorder(calls)
    )
    channel.update([1])
    state = calls[0][0]
    assert state == []
    assert isinstance(state, list)


def test_delta_holds_reducer_by_reference() -> None:
    """SC-104：归约器**按引用**持有（基线 FR-014 纪律对 DeltaChannel 同样成立）。"""

    def reducer(state: Any, writes: list[Any]) -> Any:
        return state

    channel = DeltaChannel("k", list, reducer)
    assert channel.reducer is reducer


def test_delta_clear_and_idempotent() -> None:
    """SC-104：``clear()`` 无条件 ⇒ 无值 · 幂等（plan I-4 语义分立）。"""
    channel = DeltaChannel("k", list, _recorder([]))
    channel.update([1])
    assert channel.clear() is True
    assert channel.is_available() is False
    assert channel.clear() is False
