# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B16F1 增量（2026-12-11）· **L-2 `run_id` 运行期填充**测试（T073 · FR-032 · SC-023）。

覆盖（spec FR-032 / 裁定 13 · contracts §13 · research R-Δ2/R-Δ8 · X-07）：

* **同源单 join 键**：信封 `run_id` == `ExecutionInfo.run_id` == 快照
  `metadata["run_id"]`（IS-Δ5 · 有 run 上下文时非 `None` 比率 100%）；
* **无 run 上下文**（普通 invoke 无 tracer / `update_state` 直调）⇒
  `metadata["run_id"]` **键在值 `None`**（R-Δ2 · 冻结断言
  `test_no_tracer_never_binds_run_id` 承继：无 tracer 不绑定）；
* `delete_for_runs` 以**真实数据**命中删除（非手工构造 metadata · IS-Δ7）；
* `RunConfig.run_id` 注入的**生效次数 == 0**（IS-Δ6 · X-07 · B2F1 D11 承继）；
* 两侧 saver 同批（Sqlite JSON 往返保键保值）。

⚠️ **写盘路径注记**：stream 仅在 `stream_mode` 含 ``"checkpoints"`` 时写盘
（`StreamCheckpointWriter` 激活条件 · B8F2 冻结面）⇒ 真实值路径用
`stream_mode=("values", "checkpoints")`；普通 invoke（无 tracer）不绑定
run_id ⇒ `None`（键在 · R-Δ2）。

TDD：本文件先写（红）→ T074 实现后转绿。
"""

from __future__ import annotations

import operator
import sqlite3
from typing import Annotated, TypedDict

from freegraph.contracts import ExecutionInfo, RunConfig
from freegraph.graph import END, START, StateGraph
from freegraph.persistence import MemorySaver, SqliteSaver


class _State(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _graph(captured: list) -> StateGraph:
    graph = StateGraph(_State)

    def a(state: dict, runtime=None) -> dict:
        if runtime is not None:
            captured.append(runtime.execution_info)
        return {"x": 1, "log": ["a"]}

    graph.add_node("a", a)
    graph.add_edge(START, "a")
    graph.add_edge("a", END)
    return graph


# ── 同源单 join 键（IS-Δ5 · stream 上下文）────────────────────────────


def test_stream_envelope_execution_info_metadata_same_run_id() -> None:
    captured: list[ExecutionInfo] = []
    compiled = _graph(captured).compile(checkpointer=MemorySaver())
    events = list(
        compiled.stream(
            {"x": 0, "log": []},
            {"thread_id": "t"},
            stream_mode=("values", "checkpoints"),
        )
    )
    envelope_ids = {event["run_id"] for event in events}
    assert len(envelope_ids) == 1
    run_id = envelope_ids.pop()
    assert isinstance(run_id, str) and run_id
    # ExecutionInfo 同值（节点执行现场）
    assert captured, "node must capture execution_info"
    assert captured[-1].run_id == run_id
    # 快照 metadata 同值（写侧单点 _metadata · checkpoints 档写盘）
    snapshot = compiled.get_state({"thread_id": "t"})
    assert snapshot is not None
    assert snapshot.metadata.get("run_id") == run_id


def test_invoke_without_context_run_id_none_key_present() -> None:
    """普通 invoke（无 tracer · 无 stream）⇒ 无 run 上下文 ⇒ `None`
    （**键在** · R-Δ2 · 冻结断言 ``test_no_tracer_never_binds_run_id`` 承继）；
    ExecutionInfo 与快照 metadata **同源一致**（IS-Δ5）。"""
    captured: list[ExecutionInfo] = []
    compiled = _graph(captured).compile(checkpointer=MemorySaver())
    compiled.invoke({"x": 0, "log": []}, {"thread_id": "t"})
    assert captured
    info = captured[-1]
    snapshot = compiled.get_state({"thread_id": "t"})
    assert snapshot is not None
    assert "run_id" in snapshot.metadata  # 键恒在（写入率 100% = 键存在率）
    assert info.run_id == snapshot.metadata["run_id"]  # 同源一致


def test_sqlite_roundtrip_keeps_run_id() -> None:
    """两侧 saver 同批：Sqlite JSON 往返保键保值（真实值路径）。"""
    captured: list[ExecutionInfo] = []
    saver = SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))
    compiled = _graph(captured).compile(checkpointer=saver)
    list(
        compiled.stream(
            {"x": 0, "log": []},
            {"thread_id": "t-sqlite"},
            stream_mode=("values", "checkpoints"),
        )
    )
    snapshot = compiled.get_state({"thread_id": "t-sqlite"})
    assert snapshot is not None
    run_id = captured[-1].run_id
    assert isinstance(run_id, str) and run_id
    assert snapshot.metadata.get("run_id") == run_id


# ── 无 run 上下文（R-Δ2）──────────────────────────────────────────────


def test_update_state_direct_metadata_run_id_key_present_none() -> None:
    compiled = _graph([]).compile(checkpointer=MemorySaver())
    result = compiled.update_state({"thread_id": "t-direct"}, {"x": 1})
    snapshot = compiled.get_state(result)
    assert snapshot is not None
    # 键恒在（写入率 100% = 键存在率）· 无 run 上下文 ⇒ 值 None
    assert "run_id" in snapshot.metadata
    assert snapshot.metadata["run_id"] is None


# ── delete_for_runs 真实数据（IS-Δ7）──────────────────────────────────


def test_delete_for_runs_with_real_runtime_data() -> None:
    captured: list[ExecutionInfo] = []
    saver = MemorySaver()
    compiled = _graph(captured).compile(checkpointer=saver)
    list(
        compiled.stream(
            {"x": 0, "log": []},
            {"thread_id": "t-del"},
            stream_mode=("values", "checkpoints"),
        )
    )
    list(
        compiled.stream(
            {"x": 0, "log": []},
            {"thread_id": "t-keep"},
            stream_mode=("values", "checkpoints"),
        )
    )
    run_id = captured[0].run_id  # t-del 那次 stream 的运行（captured[1] = t-keep）
    assert isinstance(run_id, str) and run_id
    # 确认命中的是真实运行期数据（非手工构造）
    kept = compiled.get_state({"thread_id": "t-keep"})
    assert kept is not None and kept.metadata.get("run_id") != run_id

    saver.delete_for_runs([run_id])

    assert list(saver.list(RunConfig(thread_id="t-del"))) == []
    assert len(list(saver.list(RunConfig(thread_id="t-keep")))) >= 1
    # 幂等（重复调用不抛）
    assert saver.delete_for_runs([run_id]) is None


# ── RunConfig.run_id 注入零生效（IS-Δ6 · X-07）────────────────────────


def test_run_config_run_id_injection_has_no_effect() -> None:
    captured: list[ExecutionInfo] = []
    compiled = _graph(captured).compile(checkpointer=MemorySaver())
    events = list(
        compiled.stream(
            {"x": 0, "log": []},
            RunConfig(thread_id="t-inject", run_id="injected-uuid"),
            stream_mode=("values", "checkpoints"),
        )
    )
    envelope_ids = {event["run_id"] for event in events}
    assert len(envelope_ids) == 1
    run_id = envelope_ids.pop()
    # 注入值零生效（信封仍为自生成 · ExecutionInfo / metadata 同源）
    assert run_id != "injected-uuid"
    assert captured[-1].run_id == run_id
    snapshot = compiled.get_state({"thread_id": "t-inject"})
    assert snapshot is not None
    assert snapshot.metadata.get("run_id") == run_id
