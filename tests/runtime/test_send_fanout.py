# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B11F1 · ``Send`` 动态 fan-out 的运行期语义。"""

from __future__ import annotations

import operator

import pytest

from freegraph.graph import Command, Send, interrupt
from freegraph.runtime.channel import BinaryOperatorAggregate, LastValue
from freegraph.runtime.superstep import (
    GraphSpec,
    NodeSpec,
    SchedulerState,
    run_super_step,
    run_super_steps,
)


def _spec(nodes, edges, channels=None):
    return GraphSpec(
        channels=channels or {"out": BinaryOperatorAggregate("out", list, operator.add)},
        nodes=nodes,
        edges=edges,
    )


def test_carrier_b_calls_same_target_once_per_send_with_its_arg() -> None:
    calls = []

    def fan(state):
        return [Send("worker", {"n": 1}), Send("worker", {"n": 2})]

    def worker(state):
        calls.append(state)
        return {"out": [state["n"]]}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",), "fan": ("worker",)},
    )
    result = run_super_steps(spec, SchedulerState(), max_steps=10)
    assert sorted(calls, key=lambda item: item["n"]) == [{"n": 1}, {"n": 2}]
    assert result.state["out"] == [1, 2]
    assert result.executed.count("worker") == 2


def test_single_send_and_tuple_send_are_accepted() -> None:
    seen = []

    def single(state):
        return Send("worker", {"n": 1})

    def worker(state):
        seen.append(state["n"])
        return {}

    spec = _spec(
        {"fan": NodeSpec((), single), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",), "fan": ("worker",)},
    )
    run_super_steps(spec, SchedulerState(), max_steps=10)
    assert seen == [1]


def test_fanout_runs_next_round_and_payload_is_one_shot() -> None:
    rounds = []

    def fan(state):
        rounds.append("fan")
        return [Send("worker", {"n": 1})]

    def worker(state):
        rounds.append("worker")
        return {}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",), "fan": ("worker",)},
    )
    run_super_steps(spec, SchedulerState(), max_steps=10)
    assert rounds == ["fan", "worker"]


def test_carrier_b_suppresses_static_edge_standard_call() -> None:
    calls = []

    def fan(state):
        return [Send("worker", {"n": 1}), Send("worker", {"n": 2})]

    def worker(state):
        calls.append(state["n"])
        return {"out": [state["n"]]}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",), "fan": ("worker",)},
    )
    result = run_super_steps(spec, SchedulerState(), max_steps=10)
    assert sorted(calls) == [1, 2]
    assert result.executed.count("worker") == 2


def test_carrier_a_goto_send_overlays_static_edge() -> None:
    calls = []

    def fan(state):
        return Command(
            goto=[Send("worker", {"n": 1}), Send("worker", {"n": 2})],
            update={"msgs": ["from-fan"]},
        )

    def worker(state):
        calls.append(state.get("n", 0))
        return {"out": [state.get("n", 0)]}

    spec = GraphSpec(
        channels={
            "out": BinaryOperatorAggregate("out", list, operator.add),
            "msgs": BinaryOperatorAggregate("msgs", list, operator.add),
        },
        nodes={"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        edges={"__start__": ("fan",), "fan": ("worker",)},
    )
    result = run_super_steps(spec, SchedulerState(), max_steps=10)
    assert sorted(calls) == [0, 1, 2]
    assert result.state["msgs"] == ["from-fan"]


def test_carrier_a_mixed_goto_str_and_send() -> None:
    seen = []

    def fan(state):
        return Command(goto=["other", Send("worker", {"n": 3})])

    def other(state):
        seen.append("other")
        return {}

    def worker(state):
        seen.append(state["n"])
        return {}

    spec = _spec(
        {
            "fan": NodeSpec((), fan),
            "other": NodeSpec((), other),
            "worker": NodeSpec((), worker),
        },
        {"__start__": ("fan",)},
    )
    run_super_steps(spec, SchedulerState(), max_steps=10)
    assert set(seen) == {3, "other"}


def test_unknown_target_fails_and_names_producer_and_target() -> None:
    def fan(state):
        return Send("nope", {})

    spec = _spec({"fan": NodeSpec((), fan)}, {"__start__": ("fan",)})
    with pytest.raises(ValueError) as exc:
        run_super_steps(spec, SchedulerState(), max_steps=5)
    assert "fan" in str(exc.value)
    assert "nope" in str(exc.value)


@pytest.mark.parametrize(
    ("send", "exc_type"),
    [
        (Send(Command.PARENT, {}), NotImplementedError),
        (Send("__start__", {}), ValueError),
        (Send("__end__", {}), ValueError),
        (Send("", {}), ValueError),
        (Send(123, {}), TypeError),  # type: ignore[arg-type]
    ],
)
def test_reserved_and_invalid_targets(send, exc_type) -> None:
    def fan(state):
        return send

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), lambda s: {})},
        {"__start__": ("fan",)},
    )
    with pytest.raises(exc_type):
        run_super_steps(spec, SchedulerState(), max_steps=5)


def test_validate_send_rejects_non_send_element() -> None:
    from freegraph.runtime._fanout import validate_send

    with pytest.raises(TypeError):
        validate_send({"node": "worker"}, {"worker"}, "fan")


def test_payload_shape_errors() -> None:
    def empty(state):
        return []

    def mixed(state):
        return [Send("worker", {}), {"x": 1}]

    def bad_command_list(state):
        return [Send("worker", {}), Command()]

    for fn in (empty, mixed, bad_command_list):
        spec = _spec(
            {"fan": NodeSpec((), fn), "worker": NodeSpec((), lambda s: {})},
            {"__start__": ("fan",)},
        )
        with pytest.raises(TypeError):
            run_super_steps(spec, SchedulerState(), max_steps=5)


def test_fanout_writes_are_reduced_in_deterministic_order() -> None:
    def fan(state):
        return [Send("worker", {"n": 1}), Send("worker", {"n": 2})]

    def worker(state):
        return {"out": [state["n"]]}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",), "fan": ("worker",)},
    )
    first = run_super_steps(spec, SchedulerState(), max_steps=10).state["out"]
    for _ in range(3):
        assert run_super_steps(spec, SchedulerState(), max_steps=10).state["out"] == first


def test_fanout_round_is_atomic_on_error() -> None:
    def fan(state):
        return [Send("worker", {"n": 1}), Send("worker", {"n": 2})]

    def worker(state):
        if state["n"] == 2:
            raise RuntimeError("boom")
        return {"out": [state["n"]]}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",), "fan": ("worker",)},
    )
    state = SchedulerState()
    with pytest.raises(RuntimeError):
        run_super_steps(spec, state, max_steps=10)
    assert state.channel_versions.get("out", 0) == 0
    assert not state.channels["out"].is_available() or state.channels["out"].get() == []


def test_each_fanout_task_gets_an_independent_interrupt_id() -> None:
    def fan(state):
        return [Send("worker", {"n": 1}), Send("worker", {"n": 2})]

    def worker(state):
        interrupt({"n": state["n"]})
        return {}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",), "fan": ("worker",)},
    )
    with pytest.raises(Exception) as exc:
        run_super_steps(spec, SchedulerState(), max_steps=10)
    payload = exc.value.args[0]
    assert len(payload) == 2
    assert len({item.id for item in payload}) == 2


# ── 2026-12-04 delta（T096–T101）· 载体 / timeout / 描述符 / 投影 / join ─────
#
# SC-023…SC-028 的本地段判据；**MUST NOT** 直接断言 ``TraceRecord.fanout`` /
# ``to_jsonable()``（该字段代码归 B19F1 · T104 只登记契约）。


class _CaptureTracer:
    """L2 私有 tracer（测试侧）—— 记录 ``build_trace_payload`` 的载荷。"""

    wants_trace_records = True

    def __init__(self) -> None:
        self.records: list[dict] = []

    def on_span_start(self, span):
        pass

    def on_span_end(self, span):
        pass

    def current_span_id(self):
        return None

    def on_trace_record(self, payload):
        self.records.append(payload)


def _run_captured(spec, **kwargs):
    """绑定 run id + 捕获 tracer 后跑 ``run_super_steps``。"""
    from freegraph.runtime._span_hook import bind_span_tracer
    from freegraph.runtime._stream_context import bind_run_ids

    tracer = _CaptureTracer()
    with bind_run_ids("run-1", "thread-1"), bind_span_tracer(tracer):
        result = run_super_steps(spec, SchedulerState(), **kwargs)
    return result, tracer


def _fanout_records(tracer):
    return [p for p in tracer.records if p["fanout"] is not None]


@pytest.mark.parametrize(
    "command",
    [
        Command(),
        Command(goto=None),
        Command(goto=()),
        Command(update={}),
    ],
    ids=["default", "goto-none", "goto-empty", "update-only"],
)
def test_t099_command_goto_no_jump_at_runtime(command) -> None:
    """T099 · FR-026 —— 四写法运行期同为「不跳转」（载体值区分见契约侧用例）。"""
    calls = []

    def node(state):
        calls.append(1)
        return command

    spec = _spec({"n": NodeSpec((), node)}, {"__start__": ("n",)})
    result = run_super_steps(spec, SchedulerState(), max_steps=5)
    assert len(calls) == 1
    assert result.executed.count("n") == 1


def test_fanout_carries_timeout_and_descriptor_five_keys() -> None:
    """T100 · SC-026 / SC-027（本地段）—— timeout 不静默丢 + 描述符 5 键。

    ⚠️ **2026-12-13 B29F1 · T046 GAP-1 销账增量处置**（拆分而不删 · 原判据
    文本保留为下方历史注记 · 判据只可更严）：原判据「timeout fan-out 任务的
    trace 描述符携带 timeout 投影」—— T046 安全网在 **payload 构造之前**拒绝
    timeout 任务（零记录）⇒ 该观察面被运行期安全网判据取代：
    ① 无 timeout Send ⇒ 正常执行 + 描述符 timeout 键恒在且 ``None``（保持）；
    ② 带 timeout Send ⇒ **运行期 ``ValueError``**（文案逐字 · 上游
    ``_retry.py:580-583`` 对位 · B29F1 I-10 · 载体 coerce 面 = T045④ 承载）。

    原判据文本（历史 · 拆分而不删）：

        assert d0["timeout"] == {
            "run_timeout": 1.5,
            "idle_timeout": None,
            "refresh_on": "auto",
        }
        # （timeout 任务的 trace 记录携带投影 · T046 后该任务零记录）
    """
    seen = []

    def fan(state):
        # 无 timeout 形态（原带 timeout 首 Send 迁至下方安全网判据）
        return Command(goto=[Send("worker", {"n": 2})])

    def worker(state):
        seen.append(state)
        return {}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",)},
    )
    _, tracer = _run_captured(spec, max_steps=10)
    records = _fanout_records(tracer)
    assert len(records) == 1
    only = records[0]
    assert only["task_id"] == "worker:0"
    d0 = only["fanout"]
    assert d0["producer_task_id"] == "fan"
    assert d0["producer_node"] == "fan"
    assert d0["target"] == "worker"
    assert d0["send_index"] == 0
    # I-EXPORT-2：timeout 键恒在；未提供 ⇒ null（**不是**缺键）
    assert "timeout" in d0
    assert d0["timeout"] is None
    assert d0["arg"] == {"n": 2}

    # ② 安全网判据（T046 · 取代原 timeout 描述符 trace 判据 · 只可更严）
    def fan_t(state):
        return Command(goto=[Send("worker", {"n": 1}, timeout=1.5)])

    spec_t = _spec(
        {"fan": NodeSpec((), fan_t), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",)},
    )
    with pytest.raises(ValueError) as ei:
        _run_captured(spec_t, max_steps=10)
    assert str(ei.value) == (
        "Node timeouts are only supported for async nodes because sync Python "
        "execution cannot be safely cancelled in-process. Node 'worker' is sync."
    )
    # 运行期 arg 逐字传递（投影只作用于导出副本）—— ⚠️ 2026-12-13 T046 增量：
    # 带 timeout 的 Send 被安全网拒绝（worker 零执行）⇒ 仅无 timeout Send 到达
    # （原判据 ``sorted(...) == [1, 2]`` 保留为历史 · 拆分而不删）
    assert [s["n"] for s in seen] == [2]
    # SC-027（本地段）：每条载荷都带 fanout 键且 JSON-safe
    import json

    for p in tracer.records:
        assert "fanout" in p
        json.dumps(p["fanout"])


def test_fanout_input_state_uses_same_projection_as_descriptor() -> None:
    """T100 · I-EXPORT-6 —— fan-out 的 input_state 与描述符 arg 同一投影。"""
    seen = []

    def fan(state):
        return [Send("worker", {"n": 1})]

    def worker(state):
        seen.append(state)
        return {}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",)},
    )
    _, tracer = _run_captured(spec, max_steps=10)
    rec = _fanout_records(tracer)[0]
    assert rec["input_state"] == rec["fanout"]["arg"] == {"n": 1}


def test_fanout_arg_projection_best_effort() -> None:
    """T100 · SC-027 / FR-030 —— 非 JSON 对象 best-effort 投影；运行期原对象。"""

    class Weird:
        def __repr__(self) -> str:
            return "<Weird>"

    seen = []

    def fan(state):
        return [Send("worker", {"n": 1, "obj": Weird(), "set": {3, 1, 2}})]

    def worker(state):
        seen.append(state)
        return {}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",)},
    )
    _, tracer = _run_captured(spec, max_steps=10)
    d = _fanout_records(tracer)[0]["fanout"]
    assert d["arg"] == {"n": 1, "obj": "<Weird>", "set": [1, 2, 3]}
    import json

    json.dumps(d["arg"])
    # 运行期目标节点仍收到原对象（逐字未被投影替换）
    assert isinstance(seen[0]["obj"], Weird)
    assert seen[0]["set"] == {3, 1, 2}


def test_fanout_circular_arg_falls_back_to_repr() -> None:
    """T100 · FR-030 —— 循环引用 arg 以 repr 兜底；导出不抛错。"""
    cyclic: dict = {}
    cyclic["self"] = cyclic
    seen = []

    def fan(state):
        return [Send("worker", cyclic)]

    def worker(state):
        seen.append(state)
        return {}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",)},
    )
    _, tracer = _run_captured(spec, max_steps=10)
    d = _fanout_records(tracer)[0]["fanout"]
    # 循环点 ⇒ 该子树以 repr 兜底；外层结构仍为投影 dict（同一投影语义）
    assert d["arg"] == {"self": repr(cyclic)}
    import json

    json.dumps(d["arg"])
    assert seen[0] is cyclic or seen[0] == cyclic


def test_fanout_deep_arg_falls_back_to_repr() -> None:
    """T100 · FR-030 —— 超深度上限（32）⇒ repr 兜底；不抛错。"""
    deep: object = "leaf"
    for _ in range(40):
        deep = {"k": deep}

    def fan(state):
        return [Send("worker", deep)]

    def worker(state):
        return {}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",)},
    )
    _, tracer = _run_captured(spec, max_steps=10)
    d = _fanout_records(tracer)[0]["fanout"]
    # 超深 ⇒ 深度上限（32）处的子树以 repr 兜底；外层结构仍为投影 dict
    node: object = d["arg"]
    depth = 0
    while isinstance(node, dict) and depth < 100:
        node = node["k"]
        depth += 1
    assert depth == 32
    assert isinstance(node, str)
    import json

    json.dumps(d["arg"])


def test_export_join_formula_l2_side() -> None:
    """T100 · SC-027 / I-EXPORT-4 —— L2 侧 join 公式 1:1。"""

    def fan(state):
        return [Send("worker", {"n": 1}), Send("worker", {"n": 2})]

    def worker(state):
        return {}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",), "fan": ("worker",)},
    )
    result, tracer = _run_captured(spec, max_steps=10)
    by_task_id = {p["task_id"]: p for p in tracer.records}
    for task in result.tasks:
        if isinstance(task.path[-1], int):
            # fan-out 任务：本地任务标识 == f"{name}:{path[-1]}"
            local_id = f"{task.name}:{task.path[-1]}"
            assert local_id in by_task_id
            payload = by_task_id[local_id]
            assert task.id == f"{payload['superstep']}:{task.path[-1]}"
            assert payload["fanout"] is not None
        else:
            # 标准任务：name == path[0]；fanout 为 None（I-EXPORT-1）
            assert task.name == task.path[0]
            assert by_task_id[task.name]["fanout"] is None


def test_start_conditional_fanout_descriptor() -> None:
    """T100 · §C.1 —— START 条件边 fan-out 的 producer_task_id == "__start__"。"""
    from freegraph.runtime.channel import BinaryOperatorAggregate as _BA
    from freegraph.runtime.superstep import GraphSpec as _GS

    seen = []

    def worker(state):
        seen.append(state)
        return {}

    spec = _GS(
        channels={"out": _BA("out", list, operator.add)},
        nodes={"worker": NodeSpec((), worker)},
        edges={},
        conditional_edges={
            "__start__": (
                {
                    "branch": "condition",
                    "path": lambda state: [Send("worker", {"n": 7})],
                    "path_map": None,
                    "targets": (),
                    "route_channels": (),
                },
            )
        },
    )
    _, tracer = _run_captured(spec, max_steps=10)
    records = _fanout_records(tracer)
    assert len(records) == 1
    d = records[0]["fanout"]
    assert d["producer_task_id"] == "__start__"
    assert d["producer_node"] == "__start__"
    assert d["target"] == "worker"
    assert d["send_index"] == 0
    assert seen == [{"n": 7}]


def test_nested_fanout_producer_task_id() -> None:
    """T100 · FR-028 —— 嵌套 fan-out 的 producer_task_id = 产生者持久化 task_id。"""

    def fan(state):
        return [Send("worker", {"n": 1})]

    def worker(state):
        return [Send("worker2", {"m": state["n"]})]

    def worker2(state):
        return {}

    spec = _spec(
        {
            "fan": NodeSpec((), fan),
            "worker": NodeSpec((), worker),
            "worker2": NodeSpec((), worker2),
        },
        {"__start__": ("fan",)},
    )
    _, tracer = _run_captured(spec, max_steps=10)
    records = _fanout_records(tracer)
    gen1 = [p for p in records if p["fanout"]["target"] == "worker"]
    gen2 = [p for p in records if p["fanout"]["target"] == "worker2"]
    assert len(gen1) == 1
    assert len(gen2) == 1
    assert gen1[0]["fanout"]["producer_task_id"] == "fan"
    # 二代 fan-out 的产生者 = worker 的 fan-out 任务 ⇒ "worker:0"
    assert gen2[0]["fanout"]["producer_task_id"] == "worker:0"
    assert gen2[0]["fanout"]["producer_node"] == "worker"


def test_parent_failure_message_names_b27f1_without_v2() -> None:
    """T100 · FR-031 / SC-028 —— PARENT 消息点名 B27F1（v1）且不含「v2」。"""

    def fan(state):
        return Send(Command.PARENT, {})

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), lambda s: {})},
        {"__start__": ("fan",)},
    )
    with pytest.raises(NotImplementedError) as exc:
        run_super_steps(spec, SchedulerState(), max_steps=5)
    message = str(exc.value)
    assert "__parent__" in message
    assert "B27F1" in message
    assert "v2" not in message


@pytest.mark.parametrize(
    ("send", "exc_type", "needles"),
    [
        (Send(123, {}), TypeError, ("node", "int")),  # type: ignore[arg-type]
        (Send("", {}), ValueError, ("node", "empty")),
        (Send("__start__", {}), ValueError, ("__start__",)),
        (Send("__end__", {}), ValueError, ("__end__",)),
    ],
)
def test_reserved_and_sentinel_messages_name_slot_and_value(
    send, exc_type, needles
) -> None:
    """T100 · SC-013 —— 保留名 / 哨兵 / 形态非法的消息点名槽位与取值。"""

    def fan(state):
        return send

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), lambda s: {})},
        {"__start__": ("fan",)},
    )
    with pytest.raises(exc_type) as exc:
        run_super_steps(spec, SchedulerState(), max_steps=5)
    for needle in needles:
        assert needle in str(exc.value)


def test_single_goto_send_is_accepted() -> None:
    """T100 · FR-001 / SC-012 —— ``Command(goto=Send(...))``（单个）为合法载体。"""
    seen = []

    def fan(state):
        return Command(goto=Send("worker", {"n": 5}))

    def worker(state):
        seen.append(state["n"])
        return {}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",)},
    )
    _, tracer = _run_captured(spec, max_steps=10)
    assert seen == [5]
    records = _fanout_records(tracer)
    assert len(records) == 1
    assert records[0]["fanout"]["send_index"] == 0


def test_single_element_goto_list_is_accepted() -> None:
    """T100 · FR-001 / SC-012 —— ``Command(goto=[Send(...)])``（单元素 list）合法。"""
    seen = []

    def fan(state):
        return Command(goto=[Send("worker", {"n": 6})])

    def worker(state):
        seen.append(state["n"])
        return {}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",)},
    )
    _, tracer = _run_captured(spec, max_steps=10)
    assert seen == [6]
    assert len(_fanout_records(tracer)) == 1


def test_mixed_goto_send_index_is_zero_based_over_sends() -> None:
    """T100 · §C.1 —— 混合 goto 的 send_index 只计 Send（0 / 1）。"""

    def fan(state):
        return Command(
            goto=["other", Send("worker", {"n": 1}), Send("worker", {"n": 2})]
        )

    def other(state):
        return {}

    def worker(state):
        return {}

    spec = _spec(
        {
            "fan": NodeSpec((), fan),
            "other": NodeSpec((), other),
            "worker": NodeSpec((), worker),
        },
        {"__start__": ("fan",)},
    )
    _, tracer = _run_captured(spec, max_steps=10)
    records = _fanout_records(tracer)
    assert len(records) == 2
    assert sorted(p["fanout"]["send_index"] for p in records) == [0, 1]


def test_command_list_send_index_is_globally_numbered() -> None:
    """T100 · §C.1（Q6）—— 命令列表的 send_index 在整个 producer 结果统一编号。"""

    def fan(state):
        return [
            Command(goto=[Send("worker", {"n": 1}), Send("worker", {"n": 2})]),
            Command(goto=[Send("worker", {"n": 3})]),
        ]

    def worker(state):
        return {}

    spec = _spec(
        {"fan": NodeSpec((), fan), "worker": NodeSpec((), worker)},
        {"__start__": ("fan",)},
    )
    _, tracer = _run_captured(spec, max_steps=10)
    records = _fanout_records(tracer)
    assert len(records) == 3
    assert sorted(p["fanout"]["send_index"] for p in records) == [0, 1, 2]


def test_decode_fanout_skips_legacy_payload_without_producer_task_id() -> None:
    """T100 · FR-028（Q7）—— 旧快照缺键 ⇒ 跳过该条目 + warnings.warn；不伪造。"""
    from freegraph.runtime._fanout import decode_fanout

    legacy = {
        "0": {
            "producer": "fan",
            "suppresses_static": False,
            "tasks": [
                {
                    "target": "worker",
                    "arg": {"n": 1},
                    "index": 0,
                    "suppresses_static": False,
                }
            ],
        }
    }
    with pytest.warns(RuntimeWarning, match="producer_task_id"):
        restored = decode_fanout(legacy)
    assert restored == {}


def test_encode_decode_fanout_roundtrip_carries_timeout_and_producer_task_id() -> None:
    """T100 · FR-028 —— encode/decode 保留 timeout 与 producer_task_id。"""
    from freegraph.contracts import TimeoutPolicy
    from freegraph.runtime._fanout import (
        _FanOut,
        decode_fanout,
        encode_fanout,
        make_fanout,
    )

    tasks = make_fanout(
        "fan",
        [Send("worker", {"n": 1}, timeout=1.5), Send("worker", {"n": 2})],
        {"worker"},
        suppresses_static=False,
    )
    payload = {
        0: _FanOut(
            producer="fan",
            tasks=tasks,
            suppresses_static=False,
            producer_task_id="fan",
        )
    }
    encoded = encode_fanout(payload)
    assert encoded["0"]["producer_task_id"] == "fan"
    assert encoded["0"]["tasks"][0]["timeout"] == {
        "run_timeout": 1.5,
        "idle_timeout": None,
        "refresh_on": "auto",
    }
    assert encoded["0"]["tasks"][1]["timeout"] is None
    import json

    json.dumps(encoded)
    restored = decode_fanout(encoded)
    assert restored[0].producer_task_id == "fan"
    assert restored[0].tasks[0].timeout == TimeoutPolicy(run_timeout=1.5)
    assert restored[0].tasks[1].timeout is None


# ── 覆盖率补强（SC-016）· `_fanout.py` 投影辅助函数的防御分支 ───────────────


def test_project_arg_non_finite_floats_and_scalars() -> None:
    """FR-030 · ② —— 非有限 float ⇒ 字符串；有限 float / bool 原值。"""
    from freegraph.runtime._fanout import _project_arg

    assert _project_arg(float("nan")) == "NaN"
    assert _project_arg(float("inf")) == "Infinity"
    assert _project_arg(float("-inf")) == "-Infinity"
    assert _project_arg(1.5) == 1.5
    assert _project_arg(True) is True
    assert _project_arg(None) is None


def test_project_arg_to_jsonable() -> None:
    """FR-030 · ③ —— to_jsonable() 优先；异常 ⇒ repr 兜底。"""
    from freegraph.runtime._fanout import _project_arg

    class Good:
        def to_jsonable(self):
            return {"a": [1, 2]}

    class Bad:
        def to_jsonable(self):
            raise RuntimeError("boom")

    assert _project_arg(Good()) == {"a": [1, 2]}
    bad = Bad()
    assert _project_arg(bad) == repr(bad)


def test_project_arg_broken_containers_fall_back_to_repr() -> None:
    """FR-030 —— 容器迭代抛错 / repr 抛错 ⇒ 兜底；MUST NOT 中断导出。"""
    from collections.abc import Mapping as ABCMapping

    from freegraph.runtime._fanout import _project_arg

    class BrokenMapping(ABCMapping):
        def __getitem__(self, key):
            raise KeyError(key)

        def __iter__(self):
            raise RuntimeError("boom")

        def __len__(self):
            return 0

    class BrokenList(list):
        def __iter__(self):
            raise RuntimeError("boom")

    class BrokenSet(set):
        def __iter__(self):
            raise RuntimeError("boom")

    class BrokenRepr:
        def __repr__(self):
            raise RuntimeError("boom")

    mapping = BrokenMapping()
    assert _project_arg(mapping) == repr(mapping)
    broken_list = BrokenList()
    assert _project_arg(broken_list) == repr(broken_list)
    broken_set = BrokenSet()
    assert _project_arg(broken_set) == repr(broken_set)
    assert _project_arg(BrokenRepr()) == "<BrokenRepr>"


def test_project_timeout_timedelta_and_decode_timeout() -> None:
    """§C.3 —— timedelta ⇒ float 秒；解码宽容（形状损坏 ⇒ None）。"""
    from datetime import timedelta

    from freegraph.contracts import TimeoutPolicy
    from freegraph.runtime._fanout import _decode_timeout, _project_timeout

    policy = TimeoutPolicy(run_timeout=timedelta(seconds=5), idle_timeout=2.5)
    assert _project_timeout(policy) == {
        "run_timeout": 5.0,
        "idle_timeout": 2.5,
        "refresh_on": "auto",
    }
    assert _project_timeout(None) is None
    assert _decode_timeout(None) is None
    assert _decode_timeout("not-a-mapping") is None
    decoded = _decode_timeout(
        {"run_timeout": 1.5, "idle_timeout": None, "refresh_on": "heartbeat"}
    )
    assert decoded == TimeoutPolicy(run_timeout=1.5, refresh_on="heartbeat")


def test_decode_fanout_non_int_key_is_tolerated() -> None:
    """FR-028 —— 外层 key 不能转 int ⇒ 原样保留（缺键宽容 · 不阻断）。"""
    from freegraph.runtime._fanout import decode_fanout

    restored = decode_fanout(
        {
            "abc": {
                "producer": "fan",
                "producer_task_id": "fan",
                "tasks": [{"target": "worker", "arg": None, "index": 0}],
            }
        }
    )
    assert list(restored) == ["abc"]
    assert restored["abc"].tasks[0].target == "worker"
    assert restored["abc"].producer_task_id == "fan"
