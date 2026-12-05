# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B5F1 增量 · **通道级差分对跑**（T052 · SC-109 · FR-109 · research D-24）。

与上游 ``langgraph 1.2.11`` **同场景对跑**（通道级 · **无图** · 无持久化依赖）·
判词三态（原则 XI）· **判定表固化快照**（增删改行 MUST 重新核实上游锚点 ·
2026-12-06 档）。

**判定表（固化 · 27 场景 · 判词全 SAME）**：

* **S01–S04** ``LastValueAfterFinish``（``channels/last_value.py:81-151``）：
  基础流（finish 门 / consume 清除）/ 多值取末值（**无 guard 怪癖** :122-128）/
  新写入复位 finished（:126）/ checkpoint ``(value, finished)`` 往返（:110-120）。
* **S05–S08** ``NamedBarrierValue``（``named_barrier_value.py:13-81``）：seen 累积
  三规则 / 非 names 值抛错（:62-64）/ **全收 get 返 None 怪癖**（:69-72）/ 空 names
  空真 / checkpoint 按引用（:46-54）+ copy 拷贝（:39-43）。
* **S09–S11** ``NamedBarrierValueAfterFinish``（`:84-167``）：finish 门 /
  **update 不复位 finished 怪癖**（:134-145 · 对照 LVAAF :126）/ consume 双槽 /
  checkpoint ``(seen, finished)``（:124-131）。
* **S12–S14** ``AnyValue``（``any_value.py:15-71``）：末值 / **空序列清除怪癖**
  （:52-58）/ checkpoint 往返。
* **S15–S17** ``UntrackedValue``（``untracked_value.py:15-73``）：guard 抛错 /
  guard=False 取末值 / **checkpoint 恒 MISSING**（:48-49）+ copy 保值（:40-46）。
* **S18–S20** ``Topic``（``topic.py:13-94``）：**调用开头先清怪癖**（:77-85）/
  accumulate + 一层摊平（:13-18）/ get 返副本（:87-90）。
* **S21–S23 · S27** ``DeltaChannel``（``delta.py:25-204`` · **Beta** :29-37 ·
  治理登记 DR-7）：批式归约 ``(state, [writes])``（:181-183）/ Overwrite **整批
  取代** + 双 Overwrite 抛错（:159-180）/ checkpoint 恒 MISSING（:193-204）/
  类型归一等价（:82-90）。
* **S24–S25** ``BinaryOperatorAggregate`` 的 Overwrite 分支（``binop.py:123-144``）：
  覆盖而非归约（:139）+ 同批双 Overwrite 抛错（:132-138）+ **其后普通值跳过
  怪癖**（:142-143）。
* **S26** ``DeltaChannel`` 不可实例化类型 ⇒ 写入期 TypeError 上传（:181 同款）。

**归一化规则**（判词比较口径 · 基线 P-02 / P-04 先例）：

* 异常按**规范标签**归一：``EmptyChannelError`` ⇒ ``("raise","empty")`` ·
  两侧「无效更新」族（上游 ``InvalidUpdateError`` / freegraph
  ``InvalidUpdateValueError`` / ``InvalidChannelUpdateError``）⇒
  ``("raise","invalid-update")``（**异常类型名差异** = 已登记机制差异 ·
  不判 DIFF）· ``TypeError`` ⇒ ``("raise","typeerror")``；
* 哨兵归一：freegraph ``MISSING`` 与上游 ``MISSING`` 是**不同对象** ⇒ 按侧
  身份归一为 ``("missing",)``；
* ``Overwrite`` 载体类两侧各自（freegraph 自有 · 落位 L2 · FR-105 ① DIFF 登记）
  ⇒ 经 **per-side ctx** 注入构造，只比较**归约后可观察值**。

**排除面**（MUST NOT 误判为缺口 · 各有 owner）：``clear()`` 为 freegraph 特有
操作（上游无 · 单测钉）· **首值直存先于 Overwrite 识别**的实例泄漏怪癖
（``binop.py:126-128`` · 载体类不同 ⇒ 单测 ``test_overwrite_semantics.py`` 钉）·
``copy`` / ``checkpoint`` / ``from_checkpoint`` 的**持久化集成**（saver 存取 ·
B14F1）· ``Topic.from_checkpoint`` 的 tuple 向后兼容分支（freegraph 无历史
载荷形态 · 不照抄 · data-model §7.6）。

**纪律**：上游导入 MUST 在**函数体内**（``importorskip`` · 防共享 pytest 进程
``sys.modules`` 污染 —— conftest 模块级教训）⇒ **缺席即 skip**（skip ≠ pass ⇒
记入 ``harness/verification/B5F1/manual-verification.md``「遗留问题」节）；
判定表钉死 ``langgraph 1.2.11``（版本漂移 ⇒ skip 并要求重核实 · 原则 XI ③）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from collections import namedtuple
from typing import Any, Callable

import pytest

import freegraph.runtime as fg_runtime
from freegraph.runtime import Overwrite as fg_Overwrite
from freegraph.runtime.channel import MISSING as fg_MISSING

Scenario = namedtuple("Scenario", "id note fg up ops verdict")

#: 判定表钉死的上游版本（漂移 ⇒ skip + 要求重核实 · 原则 XI ③）。
PINNED_VERSION = "1.2.11"


def _up_channels() -> Any:
    """上游 ``langgraph.channels`` 模块（**函数体内导入** · 缺席即 skip）。"""
    pytest.importorskip("langgraph")
    from langgraph import channels

    return channels


def _up_missing() -> Any:
    """上游 ``MISSING`` 哨兵（函数体内导入）。"""
    pytest.importorskip("langgraph")
    from langgraph._internal._typing import MISSING

    return MISSING


def _up_overwrite() -> Any:
    """上游 ``Overwrite`` dataclass（函数体内导入）。"""
    pytest.importorskip("langgraph")
    from langgraph.types import Overwrite

    return Overwrite


def _fg_ctx() -> dict[str, Any]:
    return {"Overwrite": fg_Overwrite, "MISSING": fg_MISSING}


def _up_ctx() -> dict[str, Any]:
    return {"Overwrite": _up_overwrite(), "MISSING": _up_missing()}


def _require_pinned(version: str) -> None:
    if version != PINNED_VERSION:
        pytest.skip(
            f"判定表钉死 langgraph {PINNED_VERSION}（当前 {version}）⇒ "
            "锚点须重新核实（原则 XI ③）"
        )


def _normalize(result: Any, sentinel: Any) -> tuple[str, Any]:
    """哨兵按侧身份归一（两侧 MISSING 是不同对象）。"""
    if result is sentinel:
        return ("missing",)
    return ("value", result)


def _outcome(fn: Callable[[], Any], sentinel: Any) -> tuple[str, Any]:
    """执行并归一：值 / 缺失 / 规范异常标签。"""
    try:
        return _normalize(fn(), sentinel)
    except Exception as exc:  # noqa: BLE001 —— 归一化器：按类型名映射
        name = type(exc).__name__
        if name == "EmptyChannelError":
            return ("raise", "empty")
        if name in (
            "InvalidUpdateError",
            "InvalidUpdateValueError",
            "InvalidChannelUpdateError",
        ):
            return ("raise", "invalid-update")
        if isinstance(exc, TypeError):
            return ("raise", "typeerror")
        return ("raise", name)


def _delta_reducer(state: Any, writes: list[Any]) -> Any:
    """确定性批式归约器（两侧同用 · 结果可比较）。"""
    return (state, tuple(writes))


# ── 判定表（固化快照 · 判词全 SAME · 增删改 MUST 重核实锚点）───────────────

_SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        id="S01",
        note="LVAAF 基础流：finish 门 / consume 清除（last_value.py:123-151）",
        fg=lambda: fg_runtime.LastValueAfterFinish("k", int),
        up=lambda: _up_channels().LastValueAfterFinish(int),
        ops=[
            lambda c, ctx: c.update([1]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.finish(),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.consume(),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.finish(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S02",
        note="LVAAF 多值取末值（无 guard 怪癖 :122-128）+ 空序列 no-op",
        fg=lambda: fg_runtime.LastValueAfterFinish("k", int),
        up=lambda: _up_channels().LastValueAfterFinish(int),
        ops=[
            lambda c, ctx: c.update([1, 2]),
            lambda c, ctx: c.finish(),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update([]),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S03",
        note="LVAAF 新写入复位 finished（:126 · I-24）",
        fg=lambda: fg_runtime.LastValueAfterFinish("k", int),
        up=lambda: _up_channels().LastValueAfterFinish(int),
        ops=[
            lambda c, ctx: c.update([1]),
            lambda c, ctx: c.finish(),
            lambda c, ctx: c.update([2]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.finish(),
            lambda c, ctx: c.get(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S04",
        note="LVAAF checkpoint (value, finished) 往返 + copy（:110-120）",
        fg=lambda: fg_runtime.LastValueAfterFinish("k", int),
        up=lambda: _up_channels().LastValueAfterFinish(int),
        ops=[
            lambda c, ctx: c.checkpoint(),
            lambda c, ctx: c.update([7]),
            lambda c, ctx: c.checkpoint(),
            lambda c, ctx: c.finish(),
            lambda c, ctx: c.checkpoint(),
            lambda c, ctx: c.copy().checkpoint(),
            lambda c, ctx: c.from_checkpoint((3, False)).is_available(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S05",
        note="NBV seen 累积三规则 + 全收 get 返 None 怪癖 + finish no-op（:56-81）",
        fg=lambda: fg_runtime.NamedBarrierValue("k", str, {"a", "b"}),
        up=lambda: _up_channels().NamedBarrierValue(str, {"a", "b"}),
        ops=[
            lambda c, ctx: c.update(["a"]),
            lambda c, ctx: c.is_available(),
            lambda c, ctx: c.update(["a"]),
            lambda c, ctx: c.update(["b"]),
            lambda c, ctx: c.is_available(),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.finish(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S06",
        note="NBV 非 names 值抛错（规范标签归一 · :62-64）+ 状态不变",
        fg=lambda: fg_runtime.NamedBarrierValue("k", str, {"a", "b"}),
        up=lambda: _up_channels().NamedBarrierValue(str, {"a", "b"}),
        ops=[
            lambda c, ctx: c.update(["a"]),
            lambda c, ctx: c.update(["zz"]),
            lambda c, ctx: c.is_available(),
            lambda c, ctx: c.update(["b"]),
            lambda c, ctx: c.get(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S07",
        note="NBV 空 names 空真（vacuous）+ consume 后仍空真（I-25 边界）",
        fg=lambda: fg_runtime.NamedBarrierValue("k", str, set()),
        up=lambda: _up_channels().NamedBarrierValue(str, set()),
        ops=[
            lambda c, ctx: c.is_available(),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.consume(),
            lambda c, ctx: c.is_available(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S08",
        note="NBV checkpoint 按引用 seen + copy 拷贝 + from_checkpoint（:39-54）",
        fg=lambda: fg_runtime.NamedBarrierValue("k", str, {"a", "b"}),
        up=lambda: _up_channels().NamedBarrierValue(str, {"a", "b"}),
        ops=[
            lambda c, ctx: c.update(["a"]),
            lambda c, ctx: c.checkpoint(),
            lambda c, ctx: c.copy().checkpoint(),
            lambda c, ctx: c.from_checkpoint({"a", "b"}).is_available(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S09",
        note="NBAF finish 门 + get None + consume 双槽（:147-167）",
        fg=lambda: fg_runtime.NamedBarrierValueAfterFinish("k", str, {"a", "b"}),
        up=lambda: _up_channels().NamedBarrierValueAfterFinish(str, {"a", "b"}),
        ops=[
            lambda c, ctx: c.update(["a"]),
            lambda c, ctx: c.finish(),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update(["b"]),
            lambda c, ctx: c.finish(),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.consume(),
            lambda c, ctx: c.is_available(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S10",
        note="NBAF update 不复位 finished 怪癖（:134-145 · 对照 LVAAF :126）",
        fg=lambda: fg_runtime.NamedBarrierValueAfterFinish("k", str, {"a"}),
        up=lambda: _up_channels().NamedBarrierValueAfterFinish(str, {"a"}),
        ops=[
            lambda c, ctx: c.update(["a"]),
            lambda c, ctx: c.finish(),
            lambda c, ctx: c.update(["a"]),
            lambda c, ctx: c.is_available(),
            lambda c, ctx: c.get(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S11",
        note="NBAF checkpoint (seen, finished) 往返 + copy（:116-131）",
        fg=lambda: fg_runtime.NamedBarrierValueAfterFinish("k", str, {"a", "b"}),
        up=lambda: _up_channels().NamedBarrierValueAfterFinish(str, {"a", "b"}),
        ops=[
            lambda c, ctx: c.update(["a", "b"]),
            lambda c, ctx: c.finish(),
            lambda c, ctx: c.checkpoint(),
            lambda c, ctx: c.copy().checkpoint(),
            lambda c, ctx: c.from_checkpoint(({"a"}, False)).is_available(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S12",
        note="AnyValue 末值（无 guard · :52-61）",
        fg=lambda: fg_runtime.AnyValue("k", int),
        up=lambda: _up_channels().AnyValue(int),
        ops=[
            lambda c, ctx: c.update([1]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update([2, 3]),
            lambda c, ctx: c.get(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S13",
        note="AnyValue 空序列清除怪癖（:53-58 · I-27）",
        fg=lambda: fg_runtime.AnyValue("k", int),
        up=lambda: _up_channels().AnyValue(int),
        ops=[
            lambda c, ctx: c.update([]),
            lambda c, ctx: c.update([1]),
            lambda c, ctx: c.update([]),
            lambda c, ctx: c.is_available(),
            lambda c, ctx: c.update([]),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S14",
        note="AnyValue checkpoint 往返 + copy 浅共享（:46-50,71-72）",
        fg=lambda: fg_runtime.AnyValue("k", int),
        up=lambda: _up_channels().AnyValue(int),
        ops=[
            lambda c, ctx: c.checkpoint(),
            lambda c, ctx: c.update([5]),
            lambda c, ctx: c.checkpoint(),
            lambda c, ctx: c.from_checkpoint(6).get(),
            lambda c, ctx: c.copy().get(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S15",
        note="UntrackedValue guard 真多值抛错（规范标签 · :56-65）",
        fg=lambda: fg_runtime.UntrackedValue("k", int),
        up=lambda: _up_channels().UntrackedValue(int),
        ops=[
            lambda c, ctx: c.update([1]),
            lambda c, ctx: c.update([2, 3]),
            lambda c, ctx: c.get(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S16",
        note="UntrackedValue guard 假取末值 + 空序列 no-op（:56-65）",
        fg=lambda: fg_runtime.UntrackedValue("k", int, guard=False),
        up=lambda: _up_channels().UntrackedValue(int, guard=False),
        ops=[
            lambda c, ctx: c.update([2, 3]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update([]),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S17",
        note="UntrackedValue checkpoint 恒 MISSING + copy 保值 + from_checkpoint 弃值（:40-54）",
        fg=lambda: fg_runtime.UntrackedValue("k", int),
        up=lambda: _up_channels().UntrackedValue(int),
        ops=[
            lambda c, ctx: c.update([1]),
            lambda c, ctx: c.checkpoint(),
            lambda c, ctx: c.copy().get(),
            lambda c, ctx: c.from_checkpoint(9).is_available(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S18",
        note="Topic 非 accumulate 调用开头先清怪癖（:77-85）",
        fg=lambda: fg_runtime.Topic("k", int),
        up=lambda: _up_channels().Topic(int),
        ops=[
            lambda c, ctx: c.update([1]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update([2]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update([]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update([]),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S19",
        note="Topic accumulate 累积 + 一层摊平（:13-18,77-85）",
        fg=lambda: fg_runtime.Topic("k", int, accumulate=True),
        up=lambda: _up_channels().Topic(int, accumulate=True),
        ops=[
            lambda c, ctx: c.update([[1, 2], 3]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update([4]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update([]),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S20",
        note="Topic get 返副本（:87-90 · 两侧各返新 list）",
        fg=lambda: fg_runtime.Topic("k", int, accumulate=True),
        up=lambda: _up_channels().Topic(int, accumulate=True),
        ops=[
            lambda c, ctx: c.update([1]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.get() is not c.get(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S21",
        note="DeltaChannel 批式归约 (state, [writes])（:159-183）",
        fg=lambda: fg_runtime.DeltaChannel("k", list, _delta_reducer),
        up=lambda: _up_channels().DeltaChannel(_delta_reducer, list),
        ops=[
            lambda c, ctx: c.is_available(),
            lambda c, ctx: c.update([1, 2]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update([3]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update([]),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S22",
        note="DeltaChannel Overwrite 整批取代 + 双 Overwrite 抛错（:159-180）",
        fg=lambda: fg_runtime.DeltaChannel("k", list, _delta_reducer),
        up=lambda: _up_channels().DeltaChannel(_delta_reducer, list),
        ops=[
            lambda c, ctx: c.update([1]),
            lambda c, ctx: c.update([2, ctx["Overwrite"](value=["b"]), 3]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update(
                [ctx["Overwrite"](value=[1]), ctx["Overwrite"](value=[2])]
            ),
            lambda c, ctx: c.get(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S23",
        note="DeltaChannel checkpoint 恒 MISSING（:193-204）",
        fg=lambda: fg_runtime.DeltaChannel("k", list, _delta_reducer),
        up=lambda: _up_channels().DeltaChannel(_delta_reducer, list),
        ops=[
            lambda c, ctx: c.update([1]),
            lambda c, ctx: c.checkpoint(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S24",
        note="BinOp Overwrite 覆盖而非归约 + 双 Overwrite 抛错（:132-143）",
        fg=lambda: fg_runtime.BinaryOperatorAggregate("k", list, _list_add),
        up=lambda: _up_channels().BinaryOperatorAggregate(list, _list_add),
        ops=[
            lambda c, ctx: c.update([["a"]]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update([ctx["Overwrite"](value=["b"])]),
            lambda c, ctx: c.get(),
            lambda c, ctx: c.update(
                [ctx["Overwrite"](value=[1]), ctx["Overwrite"](value=[2])]
            ),
            lambda c, ctx: c.get(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S25",
        note="BinOp 怪癖：同批 Overwrite 其后普通值跳过（:142-143）",
        fg=lambda: fg_runtime.BinaryOperatorAggregate("k", list, _list_add),
        up=lambda: _up_channels().BinaryOperatorAggregate(list, _list_add),
        ops=[
            lambda c, ctx: c.update([["seed"]]),
            lambda c, ctx: c.update([["x"], ctx["Overwrite"](value=["b"]), ["y"]]),
            lambda c, ctx: c.get(),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S26",
        note="DeltaChannel 不可实例化类型 ⇒ 写入期 TypeError 上传（:181 同款）",
        fg=lambda: fg_runtime.DeltaChannel("k", Any, _delta_reducer),
        up=lambda: _up_channels().DeltaChannel(_delta_reducer, Any),
        ops=[
            lambda c, ctx: c.update([1]),
        ],
        verdict="SAME",
    ),
    Scenario(
        id="S27",
        note="DeltaChannel 类型归一等价（Annotated[Sequence[int]] ⇒ list base · :82-90）",
        fg=lambda: fg_runtime.DeltaChannel(
            "k", _annotated_sequence, _delta_reducer
        ),
        up=lambda: _up_channels().DeltaChannel(_delta_reducer, _annotated_sequence),
        ops=[
            lambda c, ctx: c.update([1]),
            lambda c, ctx: c.get(),
        ],
        verdict="SAME",
    ),
)


def _list_add(current: Any, new: Any) -> Any:
    """两侧共用的确定性归约器（list 拼接）。"""
    return list(current) + list(new)


from typing import Annotated  # noqa: E402  —— S27 夹具（模块级 typing 构件）
import collections.abc  # noqa: E402

_annotated_sequence = Annotated[collections.abc.Sequence[int], "meta"]


# ── 对跑执行器 ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("scenario", _SCENARIOS, ids=lambda s: s.id)
def test_channel_level_parity(scenario: Scenario, upstream_version: str) -> None:
    """SC-109：通道级同场景对跑 —— **计算判词 == 固化判词**（漂移即红）。"""
    _require_pinned(upstream_version)
    fg_channel = scenario.fg()
    up_channel = scenario.up()
    fg_ctx = _fg_ctx()
    up_ctx = _up_ctx()
    fg_out = [
        _outcome(lambda op=op: op(fg_channel, fg_ctx), fg_MISSING)
        for op in scenario.ops
    ]
    up_out = [
        _outcome(lambda op=op: op(up_channel, up_ctx), _up_missing())
        for op in scenario.ops
    ]
    computed = "SAME" if fg_out == up_out else "DIFF"
    assert computed == scenario.verdict, (
        f"判定表漂移：{scenario.id}（{scenario.note}）"
        f"\n  fg={fg_out}\n  up={up_out}"
    )


def test_verdict_table_is_frozen() -> None:
    """SC-109：判定表**固化**—— 场景数 == 27 · id 连续 S01…S27 · 判词全 SAME
    （增删改 MUST 重新核实上游锚点 · 原则 XI ③ · 2026-12-06 档）。"""
    assert len(_SCENARIOS) == 27
    assert [s.id for s in _SCENARIOS] == [f"S{n:02d}" for n in range(1, 28)]
    assert all(s.verdict == "SAME" for s in _SCENARIOS)
