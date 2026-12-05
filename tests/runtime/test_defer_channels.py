# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**defer 族通道语义**（`LastValueAfterFinish` · `NamedBarrierValue` ·
`NamedBarrierValueAfterFinish`）—— B5F1 增量 2026-12-06（T048 · **SC-101 / SC-102 /
SC-103 / SC-111** · FR-101 / FR-102 / FR-103 / FR-106 / FR-111）。

**判据来源**（唯一权威）：``specs/b5f1-channels/data-model.md`` §7.1–§7.3 ·
spec 增量节 FR-101…FR-103 · SC-101…SC-103 · SC-111 · 不变量 I-24 / I-25 / I-26。

**上游对照**（``langgraph 1.2.11`` · 2026-12-06 实测重核实）：
``channels/last_value.py:81-151`` · ``channels/named_barrier_value.py:13-81``（基类）
与 ``:84-167``（AfterFinish · **各自直承** ``BaseChannel`` · 非继承）·
消费方 ``graph/state.py:1561-1568``（多源汇合 ``join:<源们>:<目标>`` 通道 ·
``defer=True`` ⇒ AfterFinish 变体）。

⚠️ **通道级验收**（FR-111 · 增量 Q5 = A）：本文件全部用例以**直接构造通道对象**
驱动 —— **零依赖**全局 ``finish()`` 接线（全局接线归 **B7F1** · defer 静默门 /
``finished`` 位 / 去告警归 **B28F1**）。

**B7F4 零改动断言**（SC-103）：既有触发层屏障用例在其**原文件**重跑全绿
（``tests/runtime/test_superstep_*.py`` · 断言修改数 == 0 · **MUST NOT** 在本文件
复制屏障用例族）—— 本文件只以一条共存冒烟（载体独立性）+ 全量套件绿佐证。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from typing import Any

import pytest

from freegraph.runtime import (
    EmptyChannelError,
    InvalidChannelUpdateError,
    InvalidUpdateValueError,
    LastValue,
    LastValueAfterFinish,
    NamedBarrierValue,
    NamedBarrierValueAfterFinish,
)
from freegraph.runtime.channel import MISSING

# ── LastValueAfterFinish（§7.1 · SC-101 · FR-101）─────────────────────────


def test_lvaaf_starts_unavailable_and_not_finished() -> None:
    """SC-101 ①：构造后「无值」+ ``finished`` 假 ⇒ 不可用（§7.1 · 上游 :94-95）。"""
    channel = LastValueAfterFinish("k", int)
    assert channel.is_available() is False
    assert channel.finished is False
    with pytest.raises(EmptyChannelError):
        channel.get()


def test_lvaaf_update_takes_last_value() -> None:
    """SC-101 ②：写入存**末值**（覆盖语义 · 上游 :127 ``values[-1]``）。"""
    channel = LastValueAfterFinish("k", int)
    assert channel.update([1]) is True
    assert channel.update([2]) is True
    channel.finish()
    assert channel.get() == 2


def test_lvaaf_multi_value_single_call_takes_last_without_guard() -> None:
    """SC-101 怪癖（I-24 · 上游 :122-128 **无** guard）：一次调用多值 ⇒ **取末值
    不报错** —— 与 ``LastValue`` 的显式失败（FR-004 · :59-64）**并存**（更替登记 #5）。
    """
    channel = LastValueAfterFinish("k", int)
    assert channel.update([1, 2]) is True
    channel.finish()
    assert channel.get() == 2
    # 对照：LastValue 一步多值 ⇒ 显式失败（值不变）
    last_value = LastValue("k", int)
    with pytest.raises(InvalidChannelUpdateError):
        last_value.update([1, 2])


def test_lvaaf_update_empty_sequence_is_no_op() -> None:
    """SC-101：空序列 ⇒ 无操作返假（上游 :123-124）。"""
    channel = LastValueAfterFinish("k", int)
    assert channel.update([]) is False
    assert channel.is_available() is False


def test_lvaaf_finish_gate() -> None:
    """SC-101 ③：``finish()`` 有值且未 finished ⇒ 真；否则假（上游 :138-143）。"""
    channel = LastValueAfterFinish("k", int)
    assert channel.finish() is False  # 无值 ⇒ 假
    channel.update([7])
    assert channel.finish() is True
    assert channel.finish() is False  # 已 finished ⇒ 假


def test_lvaaf_get_raises_before_finish_and_works_after() -> None:
    """SC-101 ④：无值**或**未 finished ⇒ 抛错；finish 后返回末值（上游 :145-148 ·
    docstring「只在 finish 之后可用」:84-85）。"""
    channel = LastValueAfterFinish("k", int)
    with pytest.raises(EmptyChannelError):
        channel.get()
    channel.update([7])
    with pytest.raises(EmptyChannelError):
        channel.get()  # 有值但未 finish ⇒ 仍抛
    assert channel.is_available() is False
    channel.finish()
    assert channel.is_available() is True
    assert channel.get() == 7


def test_lvaaf_new_write_resets_finished() -> None:
    """SC-101 / I-24：**新写入必复位 ``finished``**（上游 :126）—— finish 后再写
    ⇒ 又不可用。"""
    channel = LastValueAfterFinish("k", int)
    channel.update([1])
    channel.finish()
    assert channel.is_available() is True
    channel.update([2])
    assert channel.finished is False
    assert channel.is_available() is False
    with pytest.raises(EmptyChannelError):
        channel.get()


def test_lvaaf_consume_clears_both_slots() -> None:
    """SC-101 ⑥ / I-24：``consume()`` ⇒ finished 复位 + 值清除（「可用后即清除」·
    上游 :130-136）；未 finished 时 consume ⇒ 假（无操作）。"""
    channel = LastValueAfterFinish("k", int)
    channel.update([1])
    assert channel.consume() is False  # 未 finished ⇒ 无操作
    channel.finish()
    assert channel.consume() is True
    assert channel.finished is False
    assert channel.is_available() is False
    with pytest.raises(EmptyChannelError):
        channel.get()
    assert channel.finish() is False  # 已清除 ⇒ 无值 ⇒ 假


def test_lvaaf_clear_unconditional_and_idempotent() -> None:
    """SC-101：``clear()`` = **无条件**复位双槽（plan I-4 语义分立）· 幂等。"""
    channel = LastValueAfterFinish("k", int)
    channel.update([1])  # 有值未 finish
    assert channel.clear() is True  # 发生了复位
    assert channel.finished is False
    assert channel.is_available() is False
    assert channel.clear() is False  # 幂等


def test_lvaaf_checkpoint_roundtrip() -> None:
    """SC-101 ⑦：``checkpoint()`` = ``(value, finished)`` 二元组 · 无值 ⇒
    ``MISSING``（上游 :110-120 · ``tuple[Value, bool]`` 形状）。"""
    channel = LastValueAfterFinish("k", int)
    assert channel.checkpoint() is MISSING
    channel.update([7])
    channel.finish()
    snapshot = channel.checkpoint()
    assert snapshot == (7, True)
    restored = channel.from_checkpoint(snapshot)
    assert restored.is_available() is True
    assert restored.get() == 7
    assert restored.finished is True
    empty = LastValueAfterFinish("k", int).from_checkpoint(MISSING)
    assert empty.is_available() is False


def test_lvaaf_copy_reconstructs_via_checkpoint() -> None:
    """SC-101：``copy()`` = ABC 缺省（``from_checkpoint(checkpoint())`` 重建 ·
    上游未覆写 · 值**浅共享**）。"""
    channel = LastValueAfterFinish("k", object)
    payload: dict[str, Any] = {"user": "data"}
    channel.update([payload])
    channel.finish()
    clone = channel.copy()
    assert clone.is_available() is True
    assert clone.get() is payload  # 浅共享（身份判定）


def test_lvaaf_value_property_synonymous_with_get() -> None:
    """SC-101 ⑧：``value`` 属性 ≡ ``get()``（未 finish ⇒ 抛错 · 基线 D-04）。"""
    channel = LastValueAfterFinish("k", int)
    channel.update([5])
    with pytest.raises(EmptyChannelError):
        _ = channel.value
    channel.finish()
    assert channel.value == 5


def test_lvaaf_holds_no_reducer() -> None:
    """SC-101：defer 载体**不持有**归约器（基线 FR-014 家族纪律）。"""
    assert LastValueAfterFinish("k", int).reducer is None


def test_defer_flow_is_channel_level_only() -> None:
    """SC-111（FR-111 · 增量 Q5 = A）：defer 载体的**通道级**全流程 —— 仅构造
    通道对象即可驱动 · **零依赖**全局 finish 接线（全局接线归 B7F1）。"""
    defer_channel = LastValueAfterFinish("defer:node_a", int)
    assert defer_channel.is_available() is False
    defer_channel.update([1])
    assert defer_channel.is_available() is False  # 未 finish
    assert defer_channel.finish() is True
    assert defer_channel.get() == 1
    assert defer_channel.consume() is True
    assert defer_channel.is_available() is False
    # 屏障侧载体（defer join 通道 · 上游 graph/state.py:1563-1565 对位）
    join = NamedBarrierValueAfterFinish("join:a+b:c", str, {"a", "b"})
    join.update(["a"])
    assert join.finish() is False  # 不全收 ⇒ finish 假
    join.update(["b"])
    assert join.finish() is True
    assert join.get() is None  # 怪癖：放行是信号非值
    assert join.consume() is True
    assert join.is_available() is False


# ── NamedBarrierValue（§7.2 · SC-102 · FR-102）────────────────────────────


def test_nbv_starts_unavailable() -> None:
    """SC-102：构造后 ``seen`` 空集 ⇒ 不全收 ⇒ 不可用（上游 :74-75）。"""
    channel = NamedBarrierValue("join:a+b:c", str, {"a", "b"})
    assert channel.is_available() is False
    with pytest.raises(EmptyChannelError):
        channel.get()


def test_nbv_seen_accumulation_and_duplicates() -> None:
    """SC-102 ②：``seen`` 累积三规则 —— 新值记账（返**真** · 上游 ``updated``
    语义）/ 重复值**不重复记账**（返**假**）/ 全收才放行（上游 :56-67）。

    ⚠️ 返回值口径 = 「本次是否**新记了值**」（上游 ``updated``）—— 非空但全
    重复 ⇒ 返假（与基线 FR-002「非空 ⇒ 恒真」的**逐类差异** · 上游逐字 ·
    契约 §8 在案）。"""
    channel = NamedBarrierValue("k", str, {"a", "b"})
    assert channel.update(["a"]) is True  # 新值记账 ⇒ 返真
    assert channel.is_available() is False
    assert channel.update(["a"]) is False  # 重复 ⇒ 不记账
    assert channel.update(["b"]) is True  # 全收 ⇒ 返真
    assert channel.is_available() is True


def test_nbv_unknown_value_raises_and_state_unchanged() -> None:
    """SC-102：非 ``names`` 值 ⇒ ``InvalidUpdateValueError(reason=not_in_names)``
    且 ``seen`` **不变**（上游 :62-64 抛 ``InvalidUpdateError`` · 消息要点含
    ``not in``）。"""
    channel = NamedBarrierValue("join:k", str, {"a"})
    channel.update(["a"])
    with pytest.raises(InvalidUpdateValueError) as excinfo:
        channel.update(["c"])
    assert excinfo.value.reason == "not_in_names"
    assert excinfo.value.key == "join:k"
    assert "not in" in str(excinfo.value)
    assert channel.is_available() is True  # seen 未被污染


def test_nbv_get_returns_none_when_complete() -> None:
    """SC-102 怪癖（I-25 · 上游 :69-72）：全收 ⇒ ``get()`` 返回 **``None``** ——
    放行是**信号**不是值（原则 XI 逐字含怪癖）。"""
    channel = NamedBarrierValue("k", str, {"a"})
    channel.update(["a"])
    assert channel.get() is None
    assert channel.value is None  # value 属性 ≡ get()（基线 D-04）


def test_nbv_empty_names_vacuously_available() -> None:
    """SC-102 ⑥（I-25 边界）：``names`` = 空集 ⇒ **空真**（vacuous）即「全收」
    ⇒ 构造后即可用（上游同构 · ``set() == set()``）。"""
    channel = NamedBarrierValue("k", str, set())
    assert channel.is_available() is True
    assert channel.get() is None
    assert channel.consume() is True


def test_nbv_consume_resets_seen() -> None:
    """SC-102 ⑤：全收后 ``consume()`` ⇒ ``seen`` 重绑**新空集**返真（上游
    :77-81）；不全收 ⇒ 假。"""
    channel = NamedBarrierValue("k", str, {"a"})
    assert channel.consume() is False  # 不全收
    channel.update(["a"])
    assert channel.consume() is True
    assert channel.is_available() is False


def test_nbv_clear_unconditional_and_idempotent() -> None:
    """SC-102：``clear()`` = 无条件 ``seen`` 清空（plan I-4 语义分立）· 幂等。"""
    channel = NamedBarrierValue("k", str, {"a", "b"})
    channel.update(["a"])
    assert channel.clear() is True  # seen 非空 ⇒ 复位发生
    assert channel.is_available() is False
    assert channel.clear() is False  # 已空 ⇒ 幂等


def test_nbv_finish_is_default_noop() -> None:
    """SC-102：基类**不覆写** ``finish()`` ⇒ ABC 缺省 no-op 返假（上游基类无
    finish 覆写 · FR-106 additive）。"""
    channel = NamedBarrierValue("k", str, {"a"})
    channel.update(["a"])
    assert channel.finish() is False
    assert channel.is_available() is True  # finish 不影响屏障基类的可用性


def test_nbv_checkpoint_and_copy() -> None:
    """SC-102 ⑦：``checkpoint()`` = ``seen``（**按引用** · 上游 :46-47 · MUST
    覆写 —— ABC 缺省取 ``get()`` 而本类不全收时抛错）；``copy()`` = ``seen``
    **拷贝**（上游 :39-43）；``from_checkpoint`` 按 ``seen`` 重建（:49-54）。"""
    channel = NamedBarrierValue("k", str, {"a", "b"})
    channel.update(["a"])
    assert channel.checkpoint() is channel.seen  # 按引用（上游同款）
    snapshot = channel.checkpoint()
    clone = channel.copy()
    assert clone.seen == snapshot
    assert clone.seen is not channel.seen  # copy 是拷贝
    restored = channel.from_checkpoint({"a"})
    assert restored.is_available() is False
    assert restored.seen == {"a"}
    empty = NamedBarrierValue("k", str, {"a"}).from_checkpoint(MISSING)
    assert empty.seen == set()


def test_nbv_names_held_by_reference() -> None:
    """SC-102 ①：``names`` **按引用**持有（上游 :21-24 同款 · 调用方构造后
    MUST NOT 突变 —— 契约注记）。"""
    names = {"a", "b"}
    channel = NamedBarrierValue("k", str, names)
    assert channel.names is names


def test_nbv_holds_no_reducer() -> None:
    """SC-102：屏障通道**不持有**归约器。"""
    assert NamedBarrierValue("k", str, {"a"}).reducer is None


# ── NamedBarrierValueAfterFinish（§7.3 · SC-103 · FR-103）─────────────────


def test_nbaf_finish_requires_all_seen() -> None:
    """SC-103 ③：``finish()`` 仅在**全收**时置位（上游 :162-167）。"""
    channel = NamedBarrierValueAfterFinish("k", str, {"a", "b"})
    channel.update(["a"])
    assert channel.finish() is False  # 不全收 ⇒ 假
    channel.update(["b"])
    assert channel.finish() is True
    assert channel.finish() is False  # 已 finished ⇒ 假


def test_nbaf_get_raises_before_finish_even_when_complete() -> None:
    """SC-103 ④：未 finished **或**不全收 ⇒ 抛错（上游 :147-150）；finish 后
    返回 ``None``（怪癖同 §7.2）。"""
    channel = NamedBarrierValueAfterFinish("k", str, {"a"})
    channel.update(["a"])
    with pytest.raises(EmptyChannelError):
        channel.get()  # 全收但未 finish
    assert channel.is_available() is False
    channel.finish()
    assert channel.is_available() is True
    assert channel.get() is None


def test_nbaf_consume_resets_both_slots() -> None:
    """SC-103 ⑥：``consume()`` ⇒ finished 复位 + seen 清空（上游 :155-160）；
    未 finished / 不全收 ⇒ 假。"""
    channel = NamedBarrierValueAfterFinish("k", str, {"a"})
    assert channel.consume() is False  # 未 finish
    channel.update(["a"])
    assert channel.consume() is False  # 不全收（即使 finish 过也不行——此处未 finish）
    channel.finish()
    assert channel.consume() is True
    assert channel.is_available() is False


def test_nbaf_update_after_finish_does_not_reset_finished() -> None:
    """SC-103 怪癖（上游 :134-145 **不**复位 ``finished`` · 对照
    ``LastValueAfterFinish`` 的 :126 复位）：finish 后再写入 ⇒ **仍可用**。"""
    channel = NamedBarrierValueAfterFinish("k", str, {"a"})
    channel.update(["a"])
    channel.finish()
    assert channel.is_available() is True
    assert channel.update(["a"]) is False  # 重复值 ⇒ 不记账
    assert channel.finished is True  # **不复位**（与 LVAAF 分立的怪癖）
    assert channel.is_available() is True


def test_nbaf_unknown_value_raises() -> None:
    """SC-103 ②：非 ``names`` 值 ⇒ ``InvalidUpdateValueError(not_in_names)``
    （累积规则与基类逐字同 · 上游 :134-145）。"""
    channel = NamedBarrierValueAfterFinish("k", str, {"a"})
    with pytest.raises(InvalidUpdateValueError) as excinfo:
        channel.update(["z"])
    assert excinfo.value.reason == "not_in_names"


def test_nbaf_clear_resets_three_slots() -> None:
    """SC-103：``clear()`` = 无条件复位三槽（seen 空 + finished 假）· 幂等。"""
    channel = NamedBarrierValueAfterFinish("k", str, {"a"})
    channel.update(["a"])
    channel.finish()
    assert channel.clear() is True
    assert channel.is_available() is False
    assert channel.finished is False
    assert channel.clear() is False


def test_nbaf_checkpoint_and_copy() -> None:
    """SC-103 ⑦：``checkpoint()`` = ``(seen, finished)``（MUST 覆写 · 上游
    :124-131）；``copy()`` = seen 拷贝 + finished（:116-122）；``names`` 属性
    **按引用**；``from_checkpoint(MISSING)`` ⇒ 空实例。"""
    channel = NamedBarrierValueAfterFinish("k", str, {"a"})
    channel.update(["a"])
    channel.finish()
    snapshot = channel.checkpoint()
    assert snapshot == ({"a"}, True)
    restored = channel.from_checkpoint(snapshot)
    assert restored.is_available() is True
    assert restored.get() is None
    clone = channel.copy()
    assert clone.seen == {"a"}
    assert clone.seen is not channel.seen
    assert clone.finished is True
    assert clone.names is channel.names  # names 按引用（§7.3）
    empty = NamedBarrierValueAfterFinish("k", str, {"a"}).from_checkpoint(MISSING)
    assert empty.is_available() is False
    assert empty.finished is False


def test_nbaf_holds_no_reducer() -> None:
    """SC-103：defer join 载体**不持有**归约器。"""
    assert NamedBarrierValueAfterFinish("k", str, {"a"}).reducer is None


# ── B7F4 共存（SC-103 · 增量 Q2 = A）──────────────────────────────────────


def test_b7f4_trigger_barrier_carrier_untouched() -> None:
    """SC-103（增量 Q2 = A · 更替登记 #10）：B7F4 的**触发层**屏障载体
    （``superstep._trigger_groups``「组内全」）**零改动** —— 新通道类与它
    **并存**：触发层模块 MUST NOT 引用新屏障通道类（载体独立性）。
    ⚠️ 既有触发层屏障用例族在其原文件重跑全绿由**全量套件**佐证（T069）·
    本文件 MUST NOT 复制屏障用例（T048 纪律）。"""
    import freegraph.runtime.superstep as superstep_module

    assert not hasattr(superstep_module, "NamedBarrierValue")
    assert not hasattr(superstep_module, "NamedBarrierValueAfterFinish")
