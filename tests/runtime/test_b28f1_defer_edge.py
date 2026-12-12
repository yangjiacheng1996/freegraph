# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B28F1 · **defer × 边缘语义**（T022① 账本层 · T023 US7 · I-7/I-8/I-9）。

覆盖（探针锚点见 research §8）：

* **账本层承接**（R-4 ②）：defer 门控消费记录（``versions_seen``）经
  ``to_checkpoint`` / ``from_checkpoint`` 往返相等；
* **E6** · interrupt / resume 后 defer 节点正常执行（双后端）；
* **E11** · time-travel 回放：从「源已跑、defer 未跑」checkpoint 续跑 ⇒
  d 正确执行一次；``snapshot.next`` 含 defer 节点（R-6 · 上游同款 ``('d',)``）；
* **E5 / R-3** · recursion_limit 冻结口径：门控轮计入执行轮 ⇒
  START→a→d(defer) 需 limit=2（freegraph 口径）；limit=1 抛
  ``GraphRecursionError``。⚠️ **既有分叉登记**：线性图边界值上游 3 /
  freegraph 2（**无 defer 亦分叉** · B7F1 §6「上限计执行轮」冻结口径 ·
  不归本 feature 修 · MUST NOT 静默择一）；
* **E7** · streaming（updates 档）：defer 节点产生独立事件；
* **KR-6** · update_state 后续跑：门控账本一致；
* **I-7** · ``interrupt_before`` / ``interrupt_after`` 命中 defer 节点 ⇒
  挂起 / 恢复正确。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import operator
from typing import Annotated

import pytest
from typing_extensions import TypedDict

from freegraph.contracts.types import RunConfig
from freegraph.graph import START, Command, StateGraph, interrupt
from freegraph.persistence import MemorySaver, SqliteSaver
from freegraph.runtime import SchedulerState
from freegraph.contracts.errors import GraphRecursionError


class State(TypedDict):
    log: Annotated[list, operator.add]


def _mk(name: str):
    def fn(state: dict) -> dict:
        return {"log": [name]}

    return fn


# ════════════════════════════════════════════════════════════════════
# T022① · 账本层承接（R-4 ②）
# ════════════════════════════════════════════════════════════════════


def test_versions_seen_ledger_roundtrip() -> None:
    """门控消费记录（versions_seen）经 to_checkpoint / from_checkpoint 往返相等。"""
    state = SchedulerState()
    state.versions_seen["d"] = {("e", "a"): 3}
    state.node_versions["a"] = 3
    state.channel_versions["ch"] = 5
    restored = SchedulerState.from_checkpoint(state.to_checkpoint())
    assert restored.versions_seen == state.versions_seen
    assert restored.node_versions == state.node_versions
    assert restored.channel_versions == state.channel_versions


def test_defer_interrupt_resume_memory_saver() -> None:
    """E6 · MemorySaver · interrupt 后 resume ⇒ defer 节点正常执行。"""
    saver = MemorySaver()

    def x(state: dict) -> dict:
        v = interrupt("need-input")
        return {"log": ["x:" + str(v)]}

    b = StateGraph(State)
    b.add_node("x", x)
    b.add_node("d", _mk("d"), defer=True)
    b.add_edge(START, "x")
    b.add_edge("x", "d")
    app = b.compile(checkpointer=saver)
    cfg = RunConfig(thread_id="e6-mem")
    first = app.invoke({"log": []}, cfg)
    assert "__interrupt__" in first
    second = app.invoke(Command(resume="go"), cfg)
    assert second["log"].count("d") == 1, second["log"]
    assert second["log"].index("d") > second["log"].index("x:go")


def test_defer_interrupt_resume_sqlite_saver(tmp_path) -> None:
    """E6 · SqliteSaver · 同款场景 ⇒ 结果与 MemorySaver 侧一致（US6-2）。"""
    with SqliteSaver.from_conn_string(str(tmp_path / "e6.sqlite")) as saver:

        def x(state: dict) -> dict:
            v = interrupt("need-input")
            return {"log": ["x:" + str(v)]}

        b = StateGraph(State)
        b.add_node("x", x)
        b.add_node("d", _mk("d"), defer=True)
        b.add_edge(START, "x")
        b.add_edge("x", "d")
        app = b.compile(checkpointer=saver)
        cfg = RunConfig(thread_id="e6-sqlite")
        first = app.invoke({"log": []}, cfg)
        assert "__interrupt__" in first
        second = app.invoke(Command(resume="go"), cfg)
        assert second["log"].count("d") == 1, second["log"]


def test_defer_node_internal_interrupt_resume_chain() -> None:
    """E6 变体 · **defer 节点内部** ``interrupt()`` ⇒ 挂起 → 恢复 → 完成。

    链路：x 中断 ⇒ resume（x 完成）⇒ 门控轮 d 执行 ⇒ d 内部再中断 ⇒
    resume ⇒ d 完成 ⇒ 收敛（门控不重复放行）。
    """
    saver = MemorySaver()

    def x(state: dict) -> dict:
        v = interrupt("x-need")
        return {"log": ["x:" + str(v)]}

    def d(state: dict) -> dict:
        v = interrupt("d-need")
        return {"log": ["d:" + str(v)]}

    b = StateGraph(State)
    b.add_node("x", x)
    b.add_node("d", d, defer=True)
    b.add_edge(START, "x")
    b.add_edge("x", "d")
    app = b.compile(checkpointer=saver)
    cfg = RunConfig(thread_id="e6-inner")
    r1 = app.invoke({"log": []}, cfg)
    assert "__interrupt__" in r1
    r2 = app.invoke(Command(resume="go"), cfg)
    assert r2["log"] == ["x:go"], r2["log"]
    assert "__interrupt__" in r2  # d 在门控轮内中断
    r3 = app.invoke(Command(resume="yes"), cfg)
    assert r3["log"] == ["x:go", "d:yes"], r3["log"]
    assert "__interrupt__" not in r3
    assert r3["log"].count("d:yes") == 1  # 门控不重复放行


# ════════════════════════════════════════════════════════════════════
# T023 ① · time-travel 回放（E11 · R-6）
# ════════════════════════════════════════════════════════════════════


def test_time_travel_replay_runs_defer_node() -> None:
    """E11 · 从「a 已跑、d 未跑」checkpoint 续跑 ⇒ d 正确执行一次。"""
    saver = MemorySaver()
    b = StateGraph(State)
    b.add_node("a", _mk("a"))
    b.add_node("d", _mk("d"), defer=True)
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    app = b.compile(checkpointer=saver)
    cfg = RunConfig(thread_id="e11")
    r = app.invoke({"log": []}, cfg)
    assert r["log"] == ["a", "d"]

    history = list(app.get_state_history(cfg))
    pending = [s for s in history if s.next == ("d",)]
    assert pending, "R-6：snapshot.next 应含 defer 节点（上游同款 ('d',)）"
    replayed = app.invoke(None, pending[0].config)
    assert replayed["log"] == ["a", "d"]


# ════════════════════════════════════════════════════════════════════
# T023 ② · recursion_limit 冻结口径（E5 · R-3）
# ════════════════════════════════════════════════════════════════════


def test_recursion_limit_gate_round_counts() -> None:
    """E5 · 门控轮计入执行轮 ⇒ START→a→d(defer) 需 limit=2（freegraph 口径）。

    ⚠️ R-3 既有分叉登记：同一图**上游**需 limit=3（无 defer 亦需 3 ——
    上游把入口 tick 计入 superstep 的计数口径；freegraph 按 B7F1 §6
    「上限计执行轮」冻结口径 ⇒ limit=2 即完成）。本断言按 **freegraph
    冻结口径**；分叉已显式登记（plan 登记项 1）· MUST NOT 静默择一。
    """
    b = StateGraph(State)
    b.add_node("a", _mk("a"))
    b.add_node("d", _mk("d"), defer=True)
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    app = b.compile()
    r = app.invoke({"log": []}, {"recursion_limit": 2})
    assert r["log"] == ["a", "d"]
    with pytest.raises(GraphRecursionError):
        app.invoke({"log": []}, {"recursion_limit": 1})


# ════════════════════════════════════════════════════════════════════
# T023 ③ · streaming（E7）
# ════════════════════════════════════════════════════════════════════


def test_stream_updates_defer_node_has_own_event() -> None:
    """E7 · updates 档 ⇒ defer 节点产生独立事件（跨轮）。"""
    b = StateGraph(State)
    b.add_node("a", _mk("a"))
    b.add_node("d", _mk("d"), defer=True)
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    app = b.compile()
    chunks = list(app.stream({"log": []}, stream_mode="updates"))
    names = [
        tuple(chunk["payload"].keys())
        for chunk in chunks
        if chunk["stream_mode"] == "updates"
    ]
    assert ("a",) in names
    assert ("d",) in names
    assert names.index(("d",)) > names.index(("a",))


# ════════════════════════════════════════════════════════════════════
# T023 ④ · update_state 后续跑（KR-6）
# ════════════════════════════════════════════════════════════════════


def test_update_state_then_resume_runs_defer() -> None:
    """KR-6 · update_state(as_node="a") 后续跑 ⇒ defer 节点经门控执行。"""
    saver = MemorySaver()
    b = StateGraph(State)
    b.add_node("a", _mk("a"))
    b.add_node("d", _mk("d"), defer=True)
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    app = b.compile(checkpointer=saver)
    cfg = RunConfig(thread_id="kr6")
    app.invoke({"log": []}, cfg)
    history = list(app.get_state_history(cfg))
    # 取「a 已跑、d 未跑」的分叉点：从该快照 update_state 续写
    pending = [s for s in history if s.next == ("d",)]
    assert pending, "R-6：分叉点快照 next 应含 d"
    base = pending[0]
    forked_config = app.update_state(base.config, {"log": ["a2"]}, as_node="a")
    forked = app.get_state(forked_config)
    assert "d" in forked.next, "update_state 后 next 口径应含 defer 到期节点"
    result = app.invoke(None, forked_config)
    assert result["log"].count("d") == 1, result["log"]


# ════════════════════════════════════════════════════════════════════
# T023 ⑤ · interrupt_before / interrupt_after 命中 defer 节点（I-7）
# ════════════════════════════════════════════════════════════════════


def test_interrupt_before_defer_node() -> None:
    """I-7 · ``interrupt_before=["d"]`` ⇒ 门控轮前挂起；恢复后 d 执行。"""
    saver = MemorySaver()
    b = StateGraph(State)
    b.add_node("a", _mk("a"))
    b.add_node("d", _mk("d"), defer=True)
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    app = b.compile(checkpointer=saver, interrupt_before=["d"])
    cfg = RunConfig(thread_id="ib")
    first = app.invoke({"log": []}, cfg)
    assert first["log"] == ["a"]
    snap = app.get_state(cfg)
    assert snap.next == ("d",), "挂起快照 next 应含 defer 节点"
    second = app.invoke(None, cfg)
    assert second["log"] == ["a", "d"]


def test_interrupt_after_defer_node() -> None:
    """I-7 · ``interrupt_after=["d"]`` ⇒ d 执行后挂起；next 为空 ⇒ 收敛。"""
    saver = MemorySaver()
    b = StateGraph(State)
    b.add_node("a", _mk("a"))
    b.add_node("d", _mk("d"), defer=True)
    b.add_edge(START, "a")
    b.add_edge("a", "d")
    app = b.compile(checkpointer=saver, interrupt_after=["d"])
    cfg = RunConfig(thread_id="ia")
    first = app.invoke({"log": []}, cfg)
    assert first["log"] == ["a", "d"]
    snap = app.get_state(cfg)
    assert snap.next == ()
