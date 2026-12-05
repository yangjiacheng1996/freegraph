# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**``Overwrite`` 哨兵 + binop 覆盖处理** —— B5F1 增量 2026-12-06（T050 ·
**SC-105** · FR-105 · 不变量 I-28）。

**判据来源**（唯一权威）：``specs/b5f1-channels/data-model.md`` §7.8–§7.9 ·
spec 增量节 FR-105（识别**三形态** + **覆盖而非归约** + 同批双 ``Overwrite`` 失败 +
**怪癖：同批 ``Overwrite`` 之后的普通值被跳过**）· plan I-5 ①（错误类型已决）。

**上游对照**（``langgraph 1.2.11`` · 2026-12-06 实测重核实）：
``channels/binop.py:31-51``（``_get_overwrite`` 三形态）· ``:123-144``（``update``
的 Overwrite 分支 · 消息要点 :135）· ``types.py:977-978,1016,1019``（**两字段**
dataclass · ``type`` 判别字段）· ``_internal/_constants.py:95``（哨兵键
``sys.intern("__overwrite__")``）。``DeltaChannel`` 的 Overwrite 分支**共用**
同一识别函数（上游 ``delta.py:13`` 同款关系 · 其行为断言在
``test_optional_channels.py`` · I-32）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from typing import Any

import pytest

from freegraph.contracts.errors import FreegraphError
from freegraph.runtime import (
    BinaryOperatorAggregate,
    InvalidUpdateValueError,
    Overwrite,
)
from freegraph.runtime.overwrite import OVERWRITE, _get_overwrite

# ── Overwrite 载体（§7.8）──────────────────────────────────────────────────


def test_overwrite_dataclass_shape() -> None:
    """SC-105 ①：``Overwrite`` = ``@dataclass(slots=True)`` **两字段** ——
    ``value: Any`` + ``type`` 判别字段（缺省 ``"__overwrite__"`` · 上游
    ``types.py:1016,1019``）· slots ⇒ 无 ``__dict__``。"""
    ow = Overwrite(value=["b"])
    assert ow.value == ["b"]
    assert ow.type == "__overwrite__"
    assert not hasattr(ow, "__dict__")
    assert Overwrite(value=[1]) == Overwrite(value=[1])  # dataclass 等值


def test_overwrite_sentinel_key() -> None:
    """SC-105 ②：哨兵键 ``OVERWRITE == "__overwrite__"``（上游
    ``_internal/_constants.py:95`` ``sys.intern`` 同款）。"""
    assert OVERWRITE == "__overwrite__"


def test_get_overwrite_three_forms() -> None:
    """SC-105 ②：**三形态**识别逐字（上游 ``binop.py:31-51`` · D-22）——
    ① dataclass 实例（:44）② 单键 dict（:46-48）③ JSON 剥型 dict（:49-50）。"""
    ow = Overwrite(value="b")
    assert _get_overwrite(ow) == (True, "b")
    assert _get_overwrite({"__overwrite__": "b"}) == (True, "b")
    assert _get_overwrite({"value": "b", "type": "__overwrite__"}) == (True, "b")


def test_get_overwrite_negative_forms() -> None:
    """SC-105：非 Overwrite ⇒ ``(False, None)`` —— 普通值 / 多键 dict /
    缺 ``value`` 键的剥型形态都**不**误判。"""
    assert _get_overwrite("plain") == (False, None)
    assert _get_overwrite({"__overwrite__": "b", "extra": 1}) == (False, None)
    assert _get_overwrite({"type": "__overwrite__"}) == (False, None)
    assert _get_overwrite({"value": "b"}) == (False, None)


# ── binop 覆盖处理（FR-105 ③ · 上游 binop.py:123-144）────────────────────


def _counting_reducer(counter: list[int]) -> Any:
    def reducer(current: Any, new: Any) -> Any:
        counter.append(1)
        return current + [new] if isinstance(current, list) else (current, new)

    return reducer


def test_binop_overwrite_bypasses_reducer() -> None:
    """SC-105 ③（I-28）：**覆盖而非归约** —— Overwrite 值的归约器调用次数
    增量 == **0**（上游 :139-140）。"""
    counter: list[int] = []
    channel = BinaryOperatorAggregate("k", list, _counting_reducer(counter))
    channel.update([["a"]])  # 首值直存（FR-007 · 不调归约器）
    calls_before = len(counter)
    assert channel.update([Overwrite(value=["b"])]) is True
    assert channel.get() == ["b"]
    assert len(counter) == calls_before  # 归约器调用次数增量 == 0


def test_binop_double_overwrite_in_one_batch_raises() -> None:
    """SC-105：同批**第二个** Overwrite ⇒ ``InvalidUpdateValueError(reason=
    double_overwrite)``（上游 :132-138 · 消息要点逐字）。

    ⚠️ 抛错时的值 = **第一个** Overwrite 的包装值（上游 :139 先赋值、:138 后
    抛 —— 逐字同款 · MUST NOT「修正」为事务语义；``DeltaChannel`` 是**先扫描
    后赋值** ⇒ 那边抛错时值不变 · 两者口径之差都逐字 · I-28）。"""
    counter: list[int] = []
    channel = BinaryOperatorAggregate("k", list, _counting_reducer(counter))
    channel.update([["a"]])
    with pytest.raises(InvalidUpdateValueError) as excinfo:
        channel.update([Overwrite(value=["b"]), Overwrite(value=["c"])])
    assert excinfo.value.reason == "double_overwrite"
    assert str(excinfo.value) == "Can receive only one Overwrite value per super-step."
    assert channel.get() == ["b"]  # 第一个 Overwrite 已应用（上游逐字）


def test_binop_values_after_overwrite_are_skipped() -> None:
    """SC-105 怪癖（I-28 · 上游 :142-143 ``if not seen_overwrite:``）：同批
    Overwrite **之后**的普通值被**跳过**不归约；**之前**的普通值照常归约。"""
    counter: list[int] = []
    channel = BinaryOperatorAggregate("k", list, _counting_reducer(counter))
    channel.update([["seed"]])  # 建立一个值（首值直存）
    counter.clear()
    # 批 = [x, Overwrite, y] ⇒ x 归约 1 次 · Overwrite 覆盖 · y 跳过
    assert channel.update([["x"], Overwrite(value=["b"]), ["y"]]) is True
    assert channel.get() == ["b"]
    assert len(counter) == 1  # 只有 x 被归约（y 被跳过）


def test_binop_first_value_direct_store_precedes_overwrite_inspection() -> None:
    """SC-105 怪癖（上游 :126-128 首值直存**先于** Overwrite 识别 · FR-105 ④）：
    无值通道 + 单值 ``Overwrite`` ⇒ 值 = **Overwrite 实例本身**（上游同款 ——
    首值分支不做识别 · MUST NOT「修正」）。"""
    counter: list[int] = []
    channel = BinaryOperatorAggregate("k", Any, _counting_reducer(counter))
    ow = Overwrite(value="b")
    assert channel.is_available() is False  # Any 不可实例化 ⇒ 初始无值
    assert channel.update([ow]) is True
    assert channel.get() is ow  # 首值直存 = Overwrite 实例本身（怪癖逐字）
    assert counter == []  # 归约器未被调用


def test_binop_dict_form_overwrite() -> None:
    """SC-105：单键 dict 形态（形态 ②）在 binop 上同样生效。"""
    counter: list[int] = []
    channel = BinaryOperatorAggregate("k", list, _counting_reducer(counter))
    channel.update([["a"]])
    assert channel.update([{"__overwrite__": ["c"]}]) is True
    assert channel.get() == ["c"]


def test_binop_existing_branches_not_regressed() -> None:
    """SC-105 / FR-105 ④：既有分支**逐字不变** —— 空值推导（构造期）· 首值直存 ·
    逐个归约 · 空序列 no-op（基线 SC-002 / SC-007 的增量内冒烟 · 全量回归由
    T069 佐证）。"""
    import operator

    channel = BinaryOperatorAggregate("k", list, operator.add)
    assert channel.get() == []  # 空值推导（构造期 · FR-006）
    assert channel.update([]) is False  # 空序列 no-op
    channel.update([["a"]])  # 首值直存
    assert channel.get() == ["a"]
    channel.update([["b"]])  # 逐个归约
    assert channel.get() == ["a", "b"]


# ── InvalidUpdateValueError 错误契约（§7.9）───────────────────────────────


def test_invalid_update_value_error_family() -> None:
    """SC-105 / §7.9：双重继承（``FreegraphError`` **且** ``ValueError``）·
    ``reason`` **封闭取值域**（3 码 · 只增不删）· 结构化字段**不携带**用户值。"""
    assert issubclass(InvalidUpdateValueError, FreegraphError)
    assert issubclass(InvalidUpdateValueError, ValueError)
    assert InvalidUpdateValueError.REASONS == frozenset(
        {"not_in_names", "guard_multi_value", "double_overwrite"}
    )
    err = InvalidUpdateValueError("k", "not_in_names")
    assert err.key == "k"
    assert err.reason == "not_in_names"
    # 字段不携带用户值（消息文本可含值名 —— 上游要点逐字 · data-model §7.9）
    assert "secret" not in f"{err.key}{err.reason}"
    # 捕获族：except FreegraphError / except ValueError 均可捕获
    with pytest.raises(FreegraphError):
        raise err
    with pytest.raises(ValueError):
        raise err
    # 缺省摘要（不传 message）⇒ 每个 reason 分支 + 未知 reason 兜底逐一覆盖
    # （_update_value_summary · 调用点显式传上游逐字消息的**另一**路径）
    summaries = {
        reason: str(InvalidUpdateValueError("k", reason))
        for reason in InvalidUpdateValueError.REASONS
    }
    assert summaries["double_overwrite"] == (
        "Can receive only one Overwrite value per super-step."
    )
    assert "not in" in summaries["not_in_names"]
    assert "one value per step" in summaries["guard_multi_value"]
    assert "unknown_reason" in str(InvalidUpdateValueError("k", "unknown_reason"))
