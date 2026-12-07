# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B14F1 · checkpoint 差分场景（上游 ``langgraph`` 1.2.11）。

上游缺席 ⇒ 整个文件 skip。上游的 ``InMemorySaver`` 会额外保存一个
``__start__`` checkpoint（``metadata["step"] == -1``）⇒ 本文件在比较
「执行快照」时把它排除，使两边的**实际 super-step 快照**可比。
"""

from __future__ import annotations

from typing import Any, TypedDict

import pytest

pytest.importorskip("langgraph")

from langgraph.checkpoint.base import empty_checkpoint  # noqa: E402
from langgraph.checkpoint.memory import InMemorySaver as UpstreamSaver  # noqa: E402
from langgraph.graph import END, START, StateGraph as UpstreamGraph  # noqa: E402
from langgraph.types import Command as UpstreamCommand  # noqa: E402
from langgraph.types import Send as UpstreamSend  # noqa: E402
from langgraph.types import interrupt as upstream_interrupt  # noqa: E402

from freegraph.contracts import Command, RunConfig  # noqa: E402
from freegraph.graph import END as FG_END  # noqa: E402
from freegraph.graph import START as FG_START  # noqa: E402
from freegraph.graph import StateGraph as FG_Graph  # noqa: E402
from freegraph.graph import interrupt as fg_interrupt  # noqa: E402
from freegraph.graph import Send as FGSend  # noqa: E402
from freegraph.persistence import MemorySaver  # noqa: E402


class _State(TypedDict, total=False):
    x: Any


def _fg_linear() -> FG_Graph:
    builder = FG_Graph(_State)
    builder.add_node("a", lambda state: {"x": 1})
    builder.add_node("b", lambda state: {"x": 2})
    builder.add_edge(FG_START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", FG_END)
    return builder


def _up_linear() -> UpstreamGraph:
    builder = UpstreamGraph(_State)
    builder.add_node("a", lambda state: {"x": 1})
    builder.add_node("b", lambda state: {"x": 2})
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder


def _up_config(thread_id: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": thread_id}}


def _up_snapshots(saver: UpstreamSaver, config: dict[str, Any]):
    return [
        item
        for item in saver.list(config)
        if (item.metadata or {}).get("step", -1) >= 0
    ]


def _up_values(item: Any) -> dict[str, Any]:
    values = item.checkpoint.get("channel_values", {})
    return {key: value for key, value in values.items() if key == "x"}


def test_d01_single_node_snapshot_count() -> None:
    fg_saver = MemorySaver()
    fg_cfg = RunConfig(thread_id="d01")
    builder = FG_Graph(_State)
    builder.add_node("a", lambda state: {"x": 1})
    builder.add_edge(FG_START, "a")
    builder.add_edge("a", FG_END)
    builder.compile(checkpointer=fg_saver).invoke({"x": 0}, fg_cfg)
    assert len(list(fg_saver.list(fg_cfg))) == 2

    up_saver = UpstreamSaver()
    up_cfg = _up_config("d01")
    up_builder = UpstreamGraph(_State)
    up_builder.add_node("a", lambda state: {"x": 1})
    up_builder.add_edge(START, "a")
    up_builder.add_edge("a", END)
    up_builder.compile(checkpointer=up_saver).invoke({"x": 0}, up_cfg)
    assert len(_up_snapshots(up_saver, up_cfg)) == 2


def test_d02_two_node_snapshot_counts_and_values() -> None:
    fg_saver = MemorySaver()
    fg_cfg = RunConfig(thread_id="d02")
    _fg_linear().compile(checkpointer=fg_saver).invoke({"x": 0}, fg_cfg)
    fg_items = list(fg_saver.list(fg_cfg))
    assert len(fg_items) == 3
    assert [item.snapshot.values for item in fg_items] == [
        {"x": 2},
        {"x": 1},
        {"x": 0},
    ]

    up_saver = UpstreamSaver()
    up_cfg = _up_config("d02")
    _up_linear().compile(checkpointer=up_saver).invoke({"x": 0}, up_cfg)
    up_items = _up_snapshots(up_saver, up_cfg)
    assert len(up_items) == 3
    assert [_up_values(item) for item in up_items] == [
        {"x": 2},
        {"x": 1},
        {"x": 0},
    ]


def test_d03_get_tuple_latest_specified_and_unknown() -> None:
    fg_saver = MemorySaver()
    fg_cfg = RunConfig(thread_id="d03")
    _fg_linear().compile(checkpointer=fg_saver).invoke({"x": 0}, fg_cfg)
    latest = fg_saver.get_tuple(fg_cfg)
    assert latest is not None and latest.snapshot.values == {"x": 2}
    first_id = list(fg_saver.list(fg_cfg))[-1].snapshot.config.configurable["checkpoint_id"]
    specified = fg_saver.get_tuple(
        RunConfig(thread_id="d03", configurable={"checkpoint_id": first_id})
    )
    assert specified is not None and specified.snapshot.values == {"x": 0}
    assert fg_saver.get_tuple(
        RunConfig(thread_id="d03", configurable={"checkpoint_id": "999"})
    ) is None

    up_saver = UpstreamSaver()
    up_cfg = _up_config("d03")
    _up_linear().compile(checkpointer=up_saver).invoke({"x": 0}, up_cfg)
    up_latest = up_saver.get_tuple(up_cfg)
    assert up_latest is not None and _up_values(up_latest) == {"x": 2}
    up_first_id = _up_snapshots(up_saver, up_cfg)[-1].config["configurable"]["checkpoint_id"]
    up_specified = up_saver.get_tuple(
        {"configurable": {"thread_id": "d03", "checkpoint_id": up_first_id}}
    )
    assert up_specified is not None and _up_values(up_specified) == {"x": 0}
    assert up_saver.get_tuple(
        {"configurable": {"thread_id": "d03", "checkpoint_id": "999"}}
    ) is None


def test_d05_thread_isolation() -> None:
    fg_saver = MemorySaver()
    _fg_linear().compile(checkpointer=fg_saver).invoke(
        {"x": 0}, RunConfig(thread_id="d05-a")
    )
    _fg_linear().compile(checkpointer=fg_saver).invoke(
        {"x": 0}, RunConfig(thread_id="d05-b")
    )
    assert len(list(fg_saver.list(RunConfig(thread_id="d05-a")))) == 3
    fg_saver.delete_thread("d05-a")
    assert list(fg_saver.list(RunConfig(thread_id="d05-a"))) == []
    assert len(list(fg_saver.list(RunConfig(thread_id="d05-b")))) == 3

    up_saver = UpstreamSaver()
    _up_linear().compile(checkpointer=up_saver).invoke({"x": 0}, _up_config("d05-a"))
    _up_linear().compile(checkpointer=up_saver).invoke({"x": 0}, _up_config("d05-b"))
    assert len(_up_snapshots(up_saver, _up_config("d05-a"))) == 3
    up_saver.delete_thread("d05-a")
    assert list(up_saver.list(_up_config("d05-a"))) == []
    assert len(_up_snapshots(up_saver, _up_config("d05-b"))) == 3


def test_d07_interrupt_resume_parity() -> None:
    fg_seen: list[Any] = []

    def fg_ask(state):
        fg_seen.append(fg_interrupt("approve?"))
        return {"x": "yes"}

    fg_builder = FG_Graph(_State)
    fg_builder.add_node("ask", fg_ask)
    fg_builder.add_edge(FG_START, "ask")
    fg_builder.add_edge("ask", FG_END)
    fg_saver = MemorySaver()
    fg_cfg = RunConfig(thread_id="d07")
    fg_app = fg_builder.compile(checkpointer=fg_saver)
    fg_app.invoke({"x": 0}, fg_cfg)
    fg_out = fg_app.invoke(Command(resume="yes"), fg_cfg)
    assert fg_out["x"] == "yes" and fg_seen == ["yes"]

    up_seen: list[Any] = []

    def up_ask(state):
        up_seen.append(upstream_interrupt("approve?"))
        return {"x": "yes"}

    up_builder = UpstreamGraph(_State)
    up_builder.add_node("ask", up_ask)
    up_builder.add_edge(START, "ask")
    up_builder.add_edge("ask", END)
    up_saver = UpstreamSaver()
    up_cfg = _up_config("d07")
    up_app = up_builder.compile(checkpointer=up_saver)
    up_app.invoke({"x": 0}, up_cfg)
    up_out = up_app.invoke(UpstreamCommand(resume="yes"), up_cfg)
    assert up_out["x"] == "yes" and up_seen == ["yes"]


def test_d12_invalid_checkpointer_raises_type_error_on_both_sides() -> None:
    with pytest.raises(TypeError):
        _fg_linear().compile(checkpointer=object())
    with pytest.raises(TypeError):
        _up_linear().compile(checkpointer=object())


def test_d13_true_false_are_accepted_by_compile() -> None:
    for value in (True, False):
        assert _fg_linear().compile(checkpointer=value).checkpointer is value
        _up_linear().compile(checkpointer=value)


def test_d14_missing_thread_id_freegraph_skips_upstream_rejects() -> None:
    fg_saver = MemorySaver()
    out = _fg_linear().compile(checkpointer=fg_saver).invoke({"x": 0})
    assert out == {"x": 2}
    assert list(fg_saver.list(None)) == []

    up_saver = UpstreamSaver()
    with pytest.raises(Exception):
        _up_linear().compile(checkpointer=up_saver).invoke({"x": 0})


def test_d15_context_is_not_persisted_by_freegraph() -> None:
    fg_saver = MemorySaver()
    fg_cfg = RunConfig(thread_id="d15", context={"user": "a"})
    _fg_linear().compile(checkpointer=fg_saver).invoke({"x": 0}, fg_cfg)
    stored = fg_saver.get_tuple(fg_cfg)
    assert stored is not None
    assert stored.snapshot.config.context is None


def _normalized_pending(items) -> list[tuple[str, str, Any]]:
    normalized = []
    for task_id, channel, value in items:
        if isinstance(value, (list, tuple)):
            value = tuple(value)
        normalized.append((task_id, channel, value))
    return sorted(normalized, key=lambda item: (item[0], item[1], repr(item[2])))


def test_d04_put_writes_dedup_and_reserved_channels() -> None:
    fg_saver = MemorySaver()
    fg_cfg = fg_saver.put(RunConfig(thread_id="d04"), values={}, metadata={})
    for writes in ([("x", 1)], [("x", 2)], [("__interrupt__", ("p1",)), ("__interrupt__", ("p2",))]):
        fg_saver.put_writes(fg_cfg, writes=writes, task_id="n")
    fg_pending = fg_saver.get_tuple(fg_cfg).pending_writes

    up_saver = UpstreamSaver()
    up_cfg = {"configurable": {"thread_id": "d04", "checkpoint_ns": ""}}
    up_cfg = up_saver.put(up_cfg, empty_checkpoint(), {}, {})
    for writes in ([("x", 1)], [("x", 2)], [("__interrupt__", ("p1",)), ("__interrupt__", ("p2",))]):
        up_saver.put_writes(up_cfg, writes, "n")
    up_pending = up_saver.get_tuple(up_cfg).pending_writes

    assert _normalized_pending(fg_pending) == _normalized_pending(up_pending)


def test_d06_list_filter_before_and_limit() -> None:
    fg_saver = MemorySaver()
    fg_cfgs = [
        fg_saver.put(RunConfig(thread_id="d06"), values={"x": index}, metadata={"kind": kind})
        for index, kind in enumerate(("a", "b", "a"))
    ]
    fg_cfg = RunConfig(thread_id="d06")
    assert len(list(fg_saver.list(fg_cfg, filter={"kind": "a"}))) == 2
    assert len(list(fg_saver.list(fg_cfg, limit=2))) == 2
    assert len(list(fg_saver.list(fg_cfg, before=fg_cfgs[1]))) == 1

    up_saver = UpstreamSaver()
    up_base = {"configurable": {"thread_id": "d06", "checkpoint_ns": ""}}
    up_cfgs = []
    for kind in ("a", "b", "a"):
        up_cfgs.append(up_saver.put(up_base, empty_checkpoint(), {"kind": kind}, {}))
    assert len(list(up_saver.list(up_base, filter={"kind": "a"}))) == 2
    assert len(list(up_saver.list(up_base, limit=2))) == 2
    assert len(list(up_saver.list(up_base, before=up_cfgs[1]))) == 1


def test_d08_static_before_resume() -> None:
    fg_saver = MemorySaver()
    fg_cfg = RunConfig(thread_id="d08")
    fg_app = _fg_linear().compile(checkpointer=fg_saver, interrupt_before=["b"])
    fg_app.invoke({"x": 0}, fg_cfg)
    assert fg_app.invoke(Command(resume="x"), fg_cfg)["x"] == 2

    up_saver = UpstreamSaver()
    up_cfg = _up_config("d08")
    up_app = _up_linear().compile(checkpointer=up_saver, interrupt_before=["b"])
    up_app.invoke({"x": 0}, up_cfg)
    assert up_app.invoke(UpstreamCommand(resume="x"), up_cfg)["x"] == 2


def test_d09_send_fanout_interrupt_pending_writes() -> None:
    fg_builder = FG_Graph(_State)

    def fg_fan(state):
        return [FGSend("worker", {"n": 1}), FGSend("worker", {"n": 2})]

    def fg_worker(state):
        fg_interrupt("approve?")
        return {}

    fg_builder.add_node("fan", fg_fan)
    fg_builder.add_node("worker", fg_worker)
    fg_builder.add_edge(FG_START, "fan")
    fg_builder.add_edge("fan", "worker")
    fg_saver = MemorySaver()
    fg_cfg = RunConfig(thread_id="d09")
    fg_builder.compile(checkpointer=fg_saver).invoke({"x": 0}, fg_cfg)
    fg_pending = fg_saver.get_tuple(fg_cfg).pending_writes
    assert len([item for item in fg_pending if item[1] == "__interrupt__"]) == 2

    up_builder = UpstreamGraph(_State)

    def up_fan(state):
        return UpstreamCommand(
            goto=[UpstreamSend("worker", {"n": 1}), UpstreamSend("worker", {"n": 2})]
        )

    def up_worker(state):
        upstream_interrupt("approve?")
        return {}

    up_builder.add_node("fan", up_fan)
    up_builder.add_node("worker", up_worker)
    up_builder.add_edge(START, "fan")
    up_saver = UpstreamSaver()
    up_cfg = _up_config("d09")
    up_builder.compile(checkpointer=up_saver).invoke({"x": 0}, up_cfg)
    up_pending = _up_snapshots(up_saver, up_cfg)[0].pending_writes
    assert len([item for item in up_pending if item[1] == "__interrupt__"]) == 2


def test_d10_barrier_seen_and_single_target_run() -> None:
    fg_calls: list[str] = []
    fg_builder = FG_Graph(_State)
    for name in ("a", "b", "c"):
        fg_builder.add_node(name, lambda state, name=name: fg_calls.append(name) or {})
    fg_builder.add_edge(FG_START, "a")
    fg_builder.add_edge(FG_START, "b")
    fg_builder.add_edge(["a", "b"], "c")
    fg_builder.add_edge("c", FG_END)
    fg_saver = MemorySaver()
    fg_cfg = RunConfig(thread_id="d10")
    fg_app = fg_builder.compile(checkpointer=fg_saver, interrupt_before=["c"])
    fg_app.invoke({"x": 0}, fg_cfg)
    fg_app.invoke(Command(resume="x"), fg_cfg)
    assert fg_calls.count("c") == 1

    up_calls: list[str] = []
    up_builder = UpstreamGraph(_State)
    for name in ("a", "b", "c"):
        up_builder.add_node(name, lambda state, name=name: up_calls.append(name) or {})
    up_builder.add_edge(START, "a")
    up_builder.add_edge(START, "b")
    up_builder.add_edge(["a", "b"], "c")
    up_builder.add_edge("c", END)
    up_saver = UpstreamSaver()
    up_cfg = _up_config("d10")
    up_app = up_builder.compile(checkpointer=up_saver, interrupt_before=["c"])
    up_app.invoke({"x": 0}, up_cfg)
    up_app.invoke(UpstreamCommand(resume="x"), up_cfg)
    assert up_calls.count("c") == 1


def test_d11_true_error_with_interrupt_leaves_interrupt_pending_write() -> None:
    class Boom(RuntimeError):
        pass

    def fg_boom(state):
        raise Boom("boom")

    def fg_ask(state):
        fg_interrupt("approve?")
        return {}

    fg_builder = FG_Graph(_State)
    fg_builder.add_node("boom", fg_boom)
    fg_builder.add_node("ask", fg_ask)
    fg_builder.add_edge(FG_START, "boom")
    fg_builder.add_edge(FG_START, "ask")
    fg_saver = MemorySaver()
    fg_cfg = RunConfig(thread_id="d11")
    with pytest.raises(Boom):
        fg_builder.compile(checkpointer=fg_saver).invoke({"x": 0}, fg_cfg)
    assert any(
        channel == "__interrupt__"
        for _task, channel, _value in fg_saver.get_tuple(fg_cfg).pending_writes
    )

    def up_boom(state):
        raise Boom("boom")

    def up_ask(state):
        upstream_interrupt("approve?")
        return {}

    up_builder = UpstreamGraph(_State)
    up_builder.add_node("boom", up_boom)
    up_builder.add_node("ask", up_ask)
    up_builder.add_edge(START, "boom")
    up_builder.add_edge(START, "ask")
    up_saver = UpstreamSaver()
    up_cfg = _up_config("d11")
    with pytest.raises(Boom):
        up_builder.compile(checkpointer=up_saver).invoke({"x": 0}, up_cfg)
    assert any(
        channel == "__interrupt__"
        for _task, channel, _value in _up_snapshots(up_saver, up_cfg)[0].pending_writes
    )


# ══ 2026-12-07 增量 · D-16…D-27（FR-119 · SC-111 · 判词分流 · 假 SAME == 0）══
#
# ⚠️ **判词分流是硬判据**（research D-29 · K-10）：
# * **甲档**（``config_specs`` / ``get`` / ``get_delta_channel_history`` /
#   ``with_allowlist``）⇒ **SAME**（两侧结果 MUST 相等）；
# * **乙档三法**（``delete_for_runs`` / ``copy_thread`` / ``prune``）⇒
#   **``DIFF · 上游无实现``**（上游 ``InMemorySaver`` 未覆写、恒抛
#   ``NotImplementedError`` · X-09）——给上游不存在的语义记 SAME = 用测试给
#   自研代码背书（违原则 VIII）⇒ **MUST NOT 记假 SAME**。


def _d_scenario(name: str, verdict: str, ops, note: str = ""):
    from . import parity_probe

    Scenario = parity_probe.Scenario

    return Scenario(
        name=name,
        channels={},
        initial={},
        nodes={},
        edges={},
        verdict=verdict,
        note=note,
        saver_ops=list(ops),
    )


def test_d16_config_specs_parity_same() -> None:
    """**D-16 · 判词 SAME（甲档）**：``config_specs`` 两侧均为 ``[]``。"""
    from . import parity_probe

    run_saver_ops = parity_probe.run_saver_ops

    scenario = _d_scenario(
        "d16",
        "SAME",
        [("config_specs", lambda s: s.config_specs)],
        note="上游缺省同款 return []（base:241-248）· 缺省即真实现",
    )
    results = run_saver_ops(scenario)
    assert results == [("config_specs", True, results[0][2])], (
        f"假 SAME 检测失败（D-16 MUST 两侧一致）：{results}"
    )


def test_d17_get_miss_parity_same() -> None:
    """**D-17 · 判词 SAME（甲档）**：``get`` 未命中两侧均 ``None``（不抛）。"""
    from . import parity_probe

    run_saver_ops = parity_probe.run_saver_ops

    def _op(saver):
        if hasattr(saver, "_threads"):  # freegraph MemorySaver
            return saver.get(_fg_cfg("d17"))
        return saver.get({"configurable": {"thread_id": "d17", "checkpoint_ns": ""}})

    scenario = _d_scenario(
        "d17",
        "SAME",
        [("get-miss", _op)],
        note="上游 get 未命中 ⇒ None（base:250-258）· freegraph 同",
    )
    results = run_saver_ops(scenario)
    assert results[0][1] is True, f"D-17 两侧不一致：{results}"


def test_d18_delta_history_empty_channels_parity_same() -> None:
    """**D-18 · 判词 SAME（甲档）**：``get_delta_channel_history`` 空
    ``channels`` 两侧均 ``{}``（上游同款早退 · base:648）。"""
    from . import parity_probe

    run_saver_ops = parity_probe.run_saver_ops

    def _op(saver):
        if hasattr(saver, "_threads"):
            return saver.get_delta_channel_history(
                config=_fg_cfg("d18"), channels=()
            )
        return saver.get_delta_channel_history(
            config={"configurable": {"thread_id": "d18", "checkpoint_ns": ""}},
            channels=(),
        )

    scenario = _d_scenario(
        "d18",
        "SAME",
        [("empty-channels", _op)],
        note="空 channels ⇒ {}（上游早退同款）",
    )
    results = run_saver_ops(scenario)
    assert results[0][1] is True, f"D-18 两侧不一致：{results}"


def _fg_cfg(thread_id: str):
    from freegraph.contracts import RunConfig

    return RunConfig(thread_id=thread_id, configurable={})


def test_d19_delta_history_shape_no_seed_key() -> None:
    """**D-19 · 判词 SAME（形状对拍 · 非值对拍）**：有通道、无祖先值 ⇒
    ``{'c': {'writes': [...]}}`` 且**无 ``seed`` 键**（不是 ``None``）。

    ⚠️ **当前限制（L-1 · 第二轮 Q4）**：写侧未接线（blob 写入归 B7F1 余量 /
    B27F1 · I-1）⇒ ``seed`` 恒缺省 ⇒ 本场景只验**形状**；``seed`` 值判据在
    接线后自动生效（升级为值对拍）。
    """
    fg_saver = MemorySaver()
    cfg = fg_saver.put(_fg_cfg("d19"), values={}, metadata={})
    result = fg_saver.get_delta_channel_history(config=cfg, channels=["c"])
    assert set(result) == {"c"}
    assert "seed" not in result["c"], "seed 缺省时 MUST NOT 出现该键（MUST NOT 写 None）"
    assert result["c"]["writes"] == []

    up_saver = UpstreamSaver()
    from langgraph.checkpoint.base import empty_checkpoint

    up_cfg = up_saver.put(
        {"configurable": {"thread_id": "d19", "checkpoint_ns": ""}},
        empty_checkpoint(),
        {},
        {},
    )
    up_result = up_saver.get_delta_channel_history(config=up_cfg, channels=["c"])
    assert set(up_result) == {"c"}
    assert "seed" not in up_result["c"]
    # 形状对拍：两侧的 entry 键集一致（均无 seed）
    assert set(result["c"]) == set(up_result["c"])


def test_d20_with_allowlist_method_surface_only() -> None:
    """**D-20 · 判词 SAME（形态 · 只验方法面）**：``with_allowlist([])``
    freegraph 侧 ``is self``（上游同款早退）。

    ⚠️ **当前限制（L-2 · X-12）**：freegraph 无 msgpack serde ⇒ 允许清单的
    **语义效果**归 B15F1（I-7）⇒ 本场景只验方法面；**MUST NOT 制造假效果**。
    """
    fg_saver = MemorySaver()
    assert fg_saver.with_allowlist(()) is fg_saver

    up_saver = UpstreamSaver()
    # 上游 serde 未变 ⇒ 同样返回 self（base:742-751 早退同款）
    assert up_saver.with_allowlist(()) is up_saver


def test_d21_delete_for_runs_diff_upstream_unimplemented() -> None:
    """**D-21 · 判词 ``DIFF · 上游无实现``（乙档 · X-09）**：上游恒抛
    ``NotImplementedError``；freegraph 成功（自研真实现 · FR-104）。

    ⚠️ **MUST NOT 记 SAME** —— 上游是能力缺位（不是「行为一致」）。
    """
    up_saver = UpstreamSaver()
    with pytest.raises(NotImplementedError):
        up_saver.delete_for_runs(["r"])

    fg_saver = MemorySaver()
    assert fg_saver.delete_for_runs(["r"]) is None


def test_d22_copy_thread_diff_upstream_unimplemented() -> None:
    """**D-22 · 判词 ``DIFF · 上游无实现``（乙档 · X-09）**：上游恒抛；
    freegraph 复制**完整父链**（FR-105）。"""
    up_saver = UpstreamSaver()
    with pytest.raises(NotImplementedError):
        up_saver.copy_thread("a", "b")

    fg_saver = MemorySaver()
    fg_saver.put(_fg_cfg("d22-src"), values={"x": 1}, metadata={})
    assert fg_saver.copy_thread("d22-src", "d22-dst") is None
    assert len(list(fg_saver.list(_fg_cfg("d22-dst")))) == 1


def test_d22b_copy_thread_same_thread_diff_upstream_no_counterpart() -> None:
    """**D-22′ · 判词 ``DIFF · 上游无对位``（X-13 · freegraph 自创语义）**：
    ``source == target`` ⇒ freegraph **无操作**（快照数不变 · 不抛）；上游
    恒抛异常、**走不到此分支** ⇒ 无上游对位行为可比。

    ⚠️ **MUST NOT 记 SAME**（原则 VIII 证据纪律）。
    """
    up_saver = UpstreamSaver()
    with pytest.raises(NotImplementedError):
        up_saver.copy_thread("a", "a")

    fg_saver = MemorySaver()
    fg_saver.put(_fg_cfg("d22b"), values={"x": 1}, metadata={})
    before = len(list(fg_saver.list(_fg_cfg("d22b"))))
    assert fg_saver.copy_thread("d22b", "d22b") is None
    assert len(list(fg_saver.list(_fg_cfg("d22b")))) == before


def test_d23_prune_diff_upstream_unimplemented() -> None:
    """**D-23 · 判词 ``DIFF · 上游无实现``（乙档 · X-09）**：上游恒抛；
    freegraph 两策略生效 + DeltaChannel 线程跳过（FR-106 / FR-107）。"""
    up_saver = UpstreamSaver()
    with pytest.raises(NotImplementedError):
        up_saver.prune(["t"])

    fg_saver = MemorySaver()
    # 键缺席（delta_channels 未接线 · L-3）⇒ 保守缺省：跳过该线程
    fg_saver.put(_fg_cfg("d23"), values={"x": 1}, metadata={})
    assert fg_saver.prune(["d23"]) is None
    assert len(list(fg_saver.list(_fg_cfg("d23")))) == 1, "键缺席 ⇒ 整体跳过（K-11）"


def test_d24_finished_payload_roundtrip_self_proved() -> None:
    """**D-24 · 判词 SAME（自证 · 上游无对位通道）**：``finished`` 载荷
    ``put`` → ``get_tuple`` 后 ``==`` 原载荷；改写次数 == 0。

    上游无「同款通道载荷」可对拍（freegraph 的 defer 通道族是 B5F1 增量）⇒
    本场景为**自证**判词（两侧对拍不适用 · 如实标注）。
    """
    fg_saver = MemorySaver()
    payload = (["m1"], True)
    cfg = fg_saver.put(
        _fg_cfg("d24"), values={"ch": payload}, metadata={"next": ()}
    )
    found = fg_saver.get_tuple(cfg)
    assert found is not None
    assert found.snapshot.values["ch"] == payload
    assert found.snapshot.values["ch"][1] is payload[1]


def test_d25_graph_level_regression_with_saver() -> None:
    """**D-25 · 判词 SAME（图级回归）**：挂 saver 跑完 + 历史对拍——沿用
    D-01…D-15 口径（回归不破坏；上游 ``__start__`` 快照排除）。"""
    fg_saver = MemorySaver()
    fg_app = _fg_linear().compile(checkpointer=fg_saver)
    result = fg_app.invoke({"x": 0}, _fg_cfg("d25"))
    assert result["x"] == 2
    fg_history = list(fg_saver.list(_fg_cfg("d25")))
    assert len(fg_history) == 3  # 初始 + a 后 + b 后（D-02 口径）

    up_saver = UpstreamSaver()
    up_cfg = _up_config("d25")
    up_app = _up_linear().compile(checkpointer=up_saver)
    up_result = up_app.invoke({"x": 0}, up_cfg)
    assert up_result["x"] == 2
    up_history = _up_snapshots(up_saver, up_cfg)
    assert len(up_history) == len(fg_history)


def test_d26_delta_snapshot_carrier_diff_cross_layer() -> None:
    """**D-26 · 判词 ``DIFF``（跨层缺口 · I-1）**：``_DeltaSnapshot`` 载体
    可 JSON 序列化 + 回放原语重建值相等；**写侧时机不在本增量**
    （owner = B7F1 余量 / B27F1 · 通道识别 = B5F1 补做）。

    上游对位：``langgraph.checkpoint.serde.types._DeltaSnapshot``（同名单字段）。
    """
    import dataclasses
    import json
    import operator

    from langgraph.checkpoint.serde.types import (
        _DeltaSnapshot as UpDeltaSnapshot,
    )

    from freegraph.contracts._delta import _DeltaSnapshot
    from freegraph.persistence._delta_replay import _replay_writes

    # 载体形状对位：单字段 ``value``
    assert [f.name for f in dataclasses.fields(_DeltaSnapshot)] == ["value"]
    assert list(UpDeltaSnapshot._fields) == ["value"], (
        "上游对位为单字段 NamedTuple（serde/types.py）· freegraph 为单字段 dataclass"
    )
    # 可 JSON 序列化（纯数据 · C19 ③）
    snap = _DeltaSnapshot(value={"n": 1})
    assert json.loads(json.dumps(dataclasses.asdict(snap))) == {"value": {"n": 1}}
    # 回放原语重建值相等（批式不变性）
    writes = [("n0", "c", 2), ("n1", "c", 3)]
    assert _replay_writes(
        writes, operator.add, base=[1], empty=list
    ) == [1, 2, 3]
    # ⚠️ 写侧时机（何时写 blob）不在本增量 ⇒ 跨层缺口 DIFF（I-1 / L-1）


def test_d27_zero_dependency_gate_same() -> None:
    """**D-27 · 判词 SAME（门禁）**：``src/freegraph/persistence/**`` 的
    第三方 import 数 == 0（零依赖红线 · FR-120）。"""
    import ast
    import sys
    from pathlib import Path

    persistence_dir = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "freegraph"
        / "persistence"
    )
    offenders: list[str] = []
    for path in sorted(persistence_dir.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    continue
                roots = {(node.module or "").split(".")[0]}
            else:
                continue
            for root in roots:
                if (
                    root not in sys.stdlib_module_names
                    and root != "freegraph"
                ):
                    offenders.append(f"{path.name}: {root}")
    assert offenders == [], f"persistence 出现非标准库 / 非 freegraph import：{offenders}"
