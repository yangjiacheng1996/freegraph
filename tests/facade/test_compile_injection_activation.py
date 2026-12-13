# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B7F2 增量（2026-12-13/14）· `checkpointer=bool` 运行期语义生效（T058 · FR-026 · SC-017）。

判据来源：``specs/b7f2-compile/spec.md`` 增量节 FR-026 / SC-017 ·
``research.md`` §7 E-56…E-58（上游 ``langgraph 1.2.11`` 实测）·
plan 增量节 DD-19（顺序怪癖：``False`` 最优先 > config 覆盖 > ``True`` raise > 透传）。

⚠️ 上游怪癖登记（E-56b · 2026-12-14 探针实测）：上游 ``True`` + config 覆盖会进入
``stream()`` 的**子图设置路径**（``main.py:2807-2809``）⇒ 裸 config 触发
``KeyError('checkpoint_ns')``；freegraph v1 **无子图**（B27F1）⇒ 不复制该路径，
``True`` + 覆盖 ⇒ **采用覆盖值且不 raise**（差异登记于差分 D-03 note）。
"""

from __future__ import annotations

from typing import Any, TypedDict

import pytest

from freegraph.contracts import RunConfig
from freegraph.graph import END, START, StateGraph

# 上游 config 键字面值（research E-57 · langgraph/_internal/_constants.py:39）
_CHECKPOINTER_KEY = "__pregel_checkpointer"


class CounterState(TypedDict):
    """可观察累积的状态 schema（``bump`` 每次 +1）。"""

    count: int


def bump(state: CounterState) -> dict[str, Any]:
    return {"count": state.get("count", 0) + 1}


class _CountingSaver:
    """记录 ``put`` / ``put_writes`` 调用次数的合法鸭子 saver（13 方法桩）。"""

    def __init__(self) -> None:
        self.puts = 0
        self.put_writes = 0

    def get_tuple(self, config: Any) -> Any:
        return None

    def list(self, config: Any, *args: Any, **kwargs: Any) -> Any:
        return iter(())

    def put(self, config: Any, *args: Any, **kwargs: Any) -> Any:
        self.puts += 1
        return None

    def put_writes(self, config: Any, *args: Any, **kwargs: Any) -> Any:
        self.put_writes += 1
        return None

    def delete_thread(self, thread_id: str) -> None:
        return None

    def delete_for_runs(self, run_ids: Any) -> None:
        raise NotImplementedError

    def copy_thread(self, source_thread_id: str, target_thread_id: str) -> None:
        raise NotImplementedError

    def get_next_version(self, *args: Any, **kwargs: Any) -> int:
        return 1

    @property
    def config_specs(self) -> Any:
        return []

    def get(self, config: Any) -> Any:
        raise NotImplementedError

    def prune(self, thread_ids: Any, *, strategy: str = "keep_latest") -> Any:
        raise NotImplementedError

    def get_delta_channel_history(self, *, config: Any, channels: Any) -> Any:
        raise NotImplementedError

    def with_allowlist(self, extra_allowlist: Any) -> Any:
        raise NotImplementedError


def _graph() -> StateGraph:
    graph = StateGraph(CounterState)
    graph.add_node("a", bump)
    graph.add_edge(START, "a")
    graph.add_edge("a", END)
    return graph


def _override_config(saver: Any, thread_id: str = "t1") -> dict[str, Any]:
    return {"configurable": {"thread_id": thread_id, _CHECKPOINTER_KEY: saver}}


# ────────────────────────────────────────────────────────────────────────────
# ① 编译期：bool 被接受且记录（身份保留）
# ────────────────────────────────────────────────────────────────────────────


def test_compile_accepts_bool_and_records_identity() -> None:
    compiled_true = _graph().compile(checkpointer=True)
    compiled_false = _graph().compile(checkpointer=False)
    assert compiled_true.checkpointer is True
    assert compiled_false.checkpointer is False


# ────────────────────────────────────────────────────────────────────────────
# ② 运行期：False ⇒ 无 saver 语义（同 thread 两次运行状态不互通 · 零持久化）
# ────────────────────────────────────────────────────────────────────────────


def test_invoke_false_means_no_saver() -> None:
    compiled = _graph().compile(checkpointer=False)
    config = {"configurable": {"thread_id": "t-false"}}
    first = compiled.invoke({"count": 0}, config)
    second = compiled.invoke({"count": 0}, config)
    # 若 checkpoint 生效，第二次会从 thread 状态续跑 ⇒ count 累积为 2；
    # 无 saver ⇒ 每次全新状态 ⇒ 两次都恰为 1。
    assert first["count"] == 1
    assert second["count"] == 1


# ────────────────────────────────────────────────────────────────────────────
# ③④ 运行期：True ⇒ 根图 RuntimeError（文案逐字 · invoke / stream / stream_events）
# ────────────────────────────────────────────────────────────────────────────


def test_invoke_true_raises_root_graph_runtime_error() -> None:
    compiled = _graph().compile(checkpointer=True)
    with pytest.raises(
        RuntimeError,
        match=r"^checkpointer=True cannot be used for root graphs\.$",
    ):
        compiled.invoke({"count": 0})


def test_stream_true_raises_on_iteration() -> None:
    compiled = _graph().compile(checkpointer=True)
    with pytest.raises(
        RuntimeError,
        match=r"^checkpointer=True cannot be used for root graphs\.$",
    ):
        list(compiled.stream({"count": 0}))


def test_stream_events_true_raises_on_iteration() -> None:
    compiled = _graph().compile(checkpointer=True)
    with pytest.raises(
        RuntimeError,
        match=r"^checkpointer=True cannot be used for root graphs\.$",
    ):
        list(compiled.stream_events({"count": 0}))


# ────────────────────────────────────────────────────────────────────────────
# ⑤⑥⑦ config 覆盖（顺序怪癖：False 最优先 > config 覆盖 > True raise）
# ────────────────────────────────────────────────────────────────────────────


def test_true_with_config_override_uses_override_saver() -> None:
    # freegraph 口径（E-56b 差异注记）：不复制上游子图路径的 KeyError ⇒ 采用覆盖值。
    saver = _CountingSaver()
    compiled = _graph().compile(checkpointer=True)
    result = compiled.invoke({"count": 0}, _override_config(saver))
    assert result["count"] == 1
    assert saver.puts > 0


def test_true_with_run_config_override_uses_override_saver() -> None:
    saver = _CountingSaver()
    compiled = _graph().compile(checkpointer=True)
    config = RunConfig(
        thread_id="t-runconfig",
        configurable={_CHECKPOINTER_KEY: saver},
    )
    compiled.invoke({"count": 0}, config)
    assert saver.puts > 0


def test_false_with_config_override_still_no_saver() -> None:
    # 怪癖：False **最优先**（压过 config 覆盖 · 上游 _defaults 顺序逐字）。
    saver = _CountingSaver()
    compiled = _graph().compile(checkpointer=False)
    result = compiled.invoke({"count": 0}, _override_config(saver))
    assert result["count"] == 1
    assert saver.puts == 0


def test_none_with_config_override_uses_override_saver() -> None:
    # E-56e 对位：compile(None) + 覆盖 ⇒ 用覆盖 saver（子图路径不触发）。
    saver = _CountingSaver()
    compiled = _graph().compile()
    compiled.invoke({"count": 0}, _override_config(saver))
    assert saver.puts > 0


# ────────────────────────────────────────────────────────────────────────────
# ⑧ 状态读取 / 时间旅行入口：bool ⇒ 既有 require_saver 口径不变（R-20 / T058⑦）
# ────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("flag", (True, False))
def test_state_read_entries_keep_require_saver_verdict(flag: bool) -> None:
    compiled = _graph().compile(checkpointer=flag)
    config = {"configurable": {"thread_id": "t-read"}}
    with pytest.raises(ValueError, match="No checkpointer set"):
        compiled.get_state(config)
    with pytest.raises(ValueError, match="No checkpointer set"):
        compiled.get_state_history(config)
    with pytest.raises(ValueError, match="No checkpointer set"):
        compiled.update_state(config, {"count": 9})


# ────────────────────────────────────────────────────────────────────────────
# ⑨ 零警告纪律：bool 注入不发 warning（B31F1 后口径 · 五注入项 0 warning 不变）
# ────────────────────────────────────────────────────────────────────────────


def test_bool_injection_emits_no_warnings() -> None:
    import warnings

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        _graph().compile(checkpointer=True)
        _graph().compile(checkpointer=False)
    assert [w for w in caught if _CHECKPOINTER_KEY in str(w.message)] == []
    assert len(caught) == 0
