# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**收官阶段（`finish()` 全局接线）**的行为测试 —— 属 **B7F1 增量**（tasks T067）。

**判据权威**：``specs/b7f1-superstep-loop/spec.md`` 增量节（FR-036…FR-040 ·
SC-027 · 裁定 38–43）+ ``contracts/superstep-contract.md`` **§5.5 / I-17…I-20**。

**上游锚点**（``langgraph 1.2.11`` · 2026-12-06 实测核实 · research D-13…D-17）：
``pregel/_algo.py:335-343``（收官块 · 唯一调用点）· ``:259``（``bump_step``）·
``_loop.py:607-609``（触限步到不了 ``apply_writes``）。

**口径要点**（逐条对应 SC-027）：

* ① 静默检测成立 ⇒ **全部通道**收到 ``finish()``（探针计数 · I-17）；
* ② ``finish()`` 返回真 ⇒ 版本推进 == **FR-002 同一机制**（无第二套口径）；
* ③ 机制层三件事可观察（**MUST NOT** 断言「defer 节点真正执行一次」——
  裁定 43 · 归 B28F1）；
* ④ 触限轮 ``finish()`` 调用次数 == 0 且仍抛 ``GraphRecursionError``（I-18）；
* ⑤ 收官**不**清路由值（I-19 · SC-012 判据不变）；
* ⑥ 收官异常 ⇒ 已推进版本**逐项还原** + 异常**原样**传播（I-20 · DR-4）；
* 三入口（``run_super_step`` / ``run_super_steps`` / ``run_graph``）收官一致。

⚠️ **观察面 = 运行期实例**（P2-b · FR-005 ⚠️）：图规格里的通道是**模板**；
运行期实例由 ``SchedulerState.channels`` 持有（``from_checkpoint`` 新建）⇒
本文件的探针计数一律从 ``state.channels[key]`` 读取（**MUST NOT** 读模板）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from typing import Any, Sequence

import pytest

from freegraph.contracts.errors import GraphRecursionError
from freegraph.runtime import (
    EphemeralValue,
    GraphSpec,
    LastValue,
    LastValueAfterFinish,
    NamedBarrierValueAfterFinish,
    NodeSpec,
    SchedulerState,
    run_graph,
    run_super_step,
    run_super_steps,
)

# ── 探针通道（只加**计数** · 不改任何写入语义）────────────────────────


class _ProbeLastValue(LastValue):
    """``LastValue`` + ``finish()`` / 空序列 ``update()`` 计数（缺省语义不变）。"""

    def __init__(self, key: str, value_type: Any = object) -> None:
        super().__init__(key, value_type)
        self.finish_calls: int = 0
        self.empty_updates: int = 0

    def finish(self) -> bool:
        self.finish_calls += 1
        return False  # 缺省 no-op 同款（上游 base.py:112-121）

    def update(self, values: Sequence[Any]) -> bool:
        if len(values) == 0:
            self.empty_updates += 1
        return super().update(values)


class _ProbeTrueFinish(_ProbeLastValue):
    """``finish()`` 返回真（⇒ 版本推进 · SC-027 ②）。"""

    def finish(self) -> bool:
        self.finish_calls += 1
        return True


class _ProbeRaisingFinish(_ProbeLastValue):
    """``finish()`` 抛错（⇒ 版本回滚 + 原样传播 · SC-027 ⑥ · DR-4）。"""

    _ERROR = RuntimeError("boom-from-finish")

    def finish(self) -> bool:
        self.finish_calls += 1
        raise self._ERROR


class _ProbeEphemeral(EphemeralValue):
    """``EphemeralValue`` + ``clear()`` / 空序列 ``update()`` 计数。

    ⚠️ 签名与 ``EphemeralValue.from_checkpoint`` 的重建调用兼容
    （``type(self)(key, value_type, guard)`` · P2-b）。
    """

    def __init__(self, key: str, value_type: Any = object, guard: bool = True) -> None:
        super().__init__(key, value_type, guard)
        self.clear_calls: int = 0
        self.empty_updates: int = 0

    def clear(self) -> bool:
        self.clear_calls += 1
        return super().clear()

    def update(self, values: Sequence[Any]) -> bool:
        if len(values) == 0:
            self.empty_updates += 1
        return super().update(values)


# ── 图规格工厂与观察助手 ──────────────────────────────────────────────


def _two_round_spec() -> GraphSpec:
    """两轮图 ``__start__ → a → b`` · 全通道带探针（含一个**无覆写**通道）。"""
    return GraphSpec(
        channels={
            "msg": _ProbeLastValue("msg"),
            "plain": LastValue("plain", object),
            "tail": _ProbeLastValue("tail"),
        },
        nodes={
            "a": NodeSpec(subscribes=("msg",), run=lambda _s: {"msg": ["x"]}),
            "b": NodeSpec(subscribes=("msg",), run=lambda _s: {"tail": 1}),
        },
        edges={"__start__": ("a",), "a": ("b",)},
    )


def _finish_calls(state: SchedulerState) -> dict[str, int]:
    """从**运行期实例**读每通道的 ``finish()`` 计数（无实例 ⇒ 0）。"""
    return {
        key: getattr(channel, "finish_calls", 0)
        for key, channel in state.channels.items()
    }


# ── SC-027 ① / I-17 · 全通道覆盖 ─────────────────────────────────────


def test_sc027_1_finish_is_called_on_every_channel_exactly_once() -> None:
    """静默检测成立的一轮步末 ⇒ **全部通道**各收到 ``finish()`` **恰好一次**。

    ⚠️ 「恰好一次」同时钉死「MUST NOT 每轮收官」（中间轮收官 ⇒ 计数 ≥ 2）。
    图里另含一个**无覆写**的裸 ``LastValue`` 通道 ⇒ 缺省 no-op 照常工作。
    """
    spec = _two_round_spec()
    state = SchedulerState()
    run_super_steps(spec, state)
    counts = _finish_calls(state)
    assert counts["msg"] == 1
    assert counts["tail"] == 1


def test_sc027_1_no_finish_when_the_first_round_is_empty() -> None:
    """空首轮（``bump_step`` 为假的对位）⇒ **不收官**（上游 ``:336`` 同款）。"""
    spec = GraphSpec(
        channels={"probe": _ProbeLastValue("probe")},
        nodes={"a": NodeSpec(subscribes=(), run=lambda _s: {})},
        edges={},  # 无入口边 ⇒ 触发集恒空
    )
    state = SchedulerState()
    result = run_super_step(spec, state)
    # 公开入口以**空结果**收口（executed == ()）—— 空轮 ⇒ 收官评估自然不发生
    assert result is not None
    assert result.executed == ()
    assert all(count == 0 for count in _finish_calls(state).values())


# ── SC-027 ② · 版本推进 == FR-002 同一机制 ───────────────────────────


def test_sc027_2_finish_true_advances_the_version_via_the_same_mechanism() -> None:
    """``finish()`` 返回真 ⇒ ``channel_versions`` +1（**同一机制** · 无第二套）。

    ``tail`` 通道**从未被节点写入** ⇒ 它的版本只可能由收官推进。
    """
    spec = GraphSpec(
        channels={"msg": LastValue("msg", object), "tail": _ProbeTrueFinish("tail")},
        nodes={"a": NodeSpec(subscribes=("msg",), run=lambda _s: {"msg": ["x"]})},
        edges={"__start__": ("a",)},
    )
    state = SchedulerState()
    run_super_steps(spec, state)
    assert state.channels["tail"].finish_calls == 1
    assert state.channel_versions["tail"] == 1


# ── SC-027 ③ / 裁定 43 · 机制层三件事（载体通道）────────────────────


def test_sc027_3_last_value_after_finish_carrier_mechanism_layer() -> None:
    """``LastValueAfterFinish`` 载体：收官后**版本推进 + finished 翻转 + 可用**。

    ⚠️ 机制层判据（裁定 43）—— MUST NOT 断言「defer 节点真正执行一次」。
    """
    spec = GraphSpec(
        channels={"carrier": LastValueAfterFinish("carrier", object)},
        nodes={"a": NodeSpec(subscribes=(), run=lambda _s: {"carrier": "v"})},
        edges={"__start__": ("a",)},
    )
    state = SchedulerState()
    run_super_steps(spec, state)
    carrier = state.channels["carrier"]
    # 版本推进：写入 +1（合并阶段）+ finish +1（收官阶段）⇒ 同一机制叠加
    assert state.channel_versions["carrier"] == 2
    # is_available() 翻转：有值 且 finished
    assert carrier.finished is True
    assert carrier.is_available() is True


def test_sc027_3_named_barrier_after_finish_carrier_mechanism_layer() -> None:
    """``NamedBarrierValueAfterFinish`` 载体：全收 + 收官 ⇒ finished / 可用。"""
    # ⚠️ 两个源**分两轮**写入：同轮双写**无归约器**通道会被
    # `_reject_multi_writes` 合法拒绝（FR-005 ② 同款）⇒ 上游的
    # 「各源各写一条」在 freegraph 手写规格里的合法形态 = 分轮写入。
    spec = GraphSpec(
        channels={"join": NamedBarrierValueAfterFinish("join", object, {"a", "b"})},
        nodes={
            "a": NodeSpec(subscribes=(), run=lambda _s: {"join": "a"}),
            "b": NodeSpec(subscribes=("join",), run=lambda _s: {"join": "b"}),
        },
        edges={"__start__": ("a",), "a": ("b",)},
    )
    state = SchedulerState()
    run_super_steps(spec, state)
    join = state.channels["join"]
    assert join.finished is True
    assert join.is_available() is True
    # 写入 +1（第 1 轮）+ 写入 +1（第 2 轮）+ finish +1
    assert state.channel_versions["join"] == 3


# ── SC-027 ④ / I-18 · 触限轮不收官 ───────────────────────────────────


def test_sc027_4_no_finish_on_the_recursion_limited_run() -> None:
    """自环触限 ⇒ ``GraphRecursionError`` 照抛 且 ``finish()`` 调用次数 == 0。"""
    spec = GraphSpec(
        channels={"msg": LastValue("msg", object), "probe": _ProbeLastValue("probe")},
        nodes={"a": NodeSpec(subscribes=("msg",), run=lambda _s: {"msg": ["x"]})},
        edges={"__start__": ("a",), "a": ("a",)},  # 自环 ⇒ 永不静默
    )
    state = SchedulerState()
    with pytest.raises(GraphRecursionError):
        run_super_steps(spec, state, max_steps=2)
    assert all(count == 0 for count in _finish_calls(state).values())


# ── SC-027 ⑤ / I-19 · 收官不清路由值 ─────────────────────────────────


def test_sc027_5_finish_does_not_touch_routing_channels() -> None:
    """收官阶段**不**对路由型通道做任何清空（步末清空判据 SC-012 不变）。

    计数窗口 = 全程：步末清空走 ``update([])``（P2-a 机制）⇒ 只应发生
    **1** 次（第 2 轮步末 · 本轮未写入且仍有值）；收官若误清 ⇒ 第 2 次。
    """
    spec = GraphSpec(
        channels={"msg": LastValue("msg", object), "route": _ProbeEphemeral("route")},
        nodes={
            "a": NodeSpec(
                subscribes=("msg",), run=lambda _s: {"msg": ["x"], "route": "r"}
            ),
            "b": NodeSpec(subscribes=("msg",), run=lambda _s: {}),
        },
        edges={"__start__": ("a",), "a": ("b",)},
    )
    state = SchedulerState()
    run_super_steps(spec, state)
    route = state.channels["route"]
    # 第 1 轮步末：route 本轮被写入 ⇒ 不清；第 2 轮步末：清一次
    assert route.empty_updates == 1
    assert route.clear_calls == 0
    # 收官发生在第 2 轮步末之后 ⇒ 清空计数未被收官追加
    assert route.is_available() is False


# ── SC-027 ⑥ / I-20 · 收官异常 ⇒ 版本回滚 + 原样传播 ─────────────────


def test_sc027_6_finish_error_rolls_back_advanced_versions_and_propagates() -> None:
    """收官环节抛错 ⇒ 已推进版本**逐项还原** + 异常对象**原样**传播。

    通道映射顺序：``t_first``（finish 返真 ⇒ 先推进）在 ``z_bad``（抛错）
    之前 ⇒ 回滚必须把 ``t_first`` 的版本还原到**合并后**的样子（从未写入
    ⇒ 无版本记录）。
    """
    spec = GraphSpec(
        channels={"t_first": _ProbeTrueFinish("t_first"), "z_bad": _ProbeRaisingFinish("z_bad")},
        nodes={"n": NodeSpec(subscribes=(), run=lambda _s: {})},
        edges={"__start__": ("n",)},
    )
    state = SchedulerState()
    with pytest.raises(RuntimeError) as excinfo:
        run_super_steps(spec, state)
    assert excinfo.value is _ProbeRaisingFinish._ERROR  # 原样传播（FR-015 同款）
    # 回滚：t_first 的版本记录还原到收官前（从未写入 ⇒ 无记录）
    assert state.channel_versions.get("t_first", 0) == 0
    counts = _finish_calls(state)
    assert counts["t_first"] == 1
    assert counts["z_bad"] == 1

    # 回滚的**另一分支**：通道在收官前**已有版本**（被写过）⇒ 还原到旧值
    # （I-20 的「值未变、版本前进」== 0 在已有版本通道上的对位）
    written = LastValue("written", object)
    advancer = _ProbeTrueFinish("advancer")
    spec2 = GraphSpec(
        channels={
            "written": written,
            "advancer": advancer,
            "z_bad2": _ProbeRaisingFinish("z_bad2"),
        },
        nodes={"n": NodeSpec(subscribes=(), run=lambda _s: {"advancer": "v"})},
        edges={"__start__": ("n",)},
    )
    state2 = SchedulerState()
    with pytest.raises(RuntimeError):
        run_super_steps(spec2, state2)
    # advancer：写入 +1（合并）→ 收官推进到 +2 → 回滚还原到 +1
    assert state2.channel_versions["advancer"] == 1
    # written 从未被写入 ⇒ 收官也不该给它留版本记录
    assert "written" not in state2.channel_versions


# ── 三入口一致性（契约 §5.5 · research D-16）─────────────────────────


def test_three_entries_produce_identical_finish_calls() -> None:
    """``run_super_step``（循环到收敛）/ ``run_super_steps`` / ``run_graph``
    对同一规格 ⇒ 每通道的 ``finish()`` 调用集合与次数**逐项相等**。"""
    state_a = SchedulerState()
    run_super_steps(_two_round_spec(), state_a)

    state_b = SchedulerState()
    spec_b = _two_round_spec()
    iterations = 0
    while True:
        result = run_super_step(spec_b, state_b)
        assert result is not None
        if not result.executed:  # 空轮 ⇒ 已收敛（公开入口以空结果收口）
            break
        iterations += 1
        assert iterations < 100

    state_c = SchedulerState()
    run_graph(_two_round_spec(), state=state_c)

    counts_a = _finish_calls(state_a)
    counts_b = _finish_calls(state_b)
    counts_c = _finish_calls(state_c)
    assert counts_a == counts_b == counts_c
    assert counts_a["msg"] == 1
    assert counts_a["tail"] == 1


# ── 确定性（I-11 同款口径在收官上的延伸）────────────────────────────


def test_repeating_the_same_spec_gives_equal_finish_observables() -> None:
    """同一份规格跑两次（独立 ``SchedulerState``）⇒ 收官可观察量逐项相等。"""
    state_a = SchedulerState()
    result_a = run_super_steps(_two_round_spec(), state_a)
    state_b = SchedulerState()
    result_b = run_super_steps(_two_round_spec(), state_b)
    assert _finish_calls(state_a) == _finish_calls(state_b)
    assert _finish_calls(state_a)["msg"] == 1
    assert result_a.executed == result_b.executed
    assert result_a.state == result_b.state
