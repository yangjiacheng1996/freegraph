# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B16F1 · L1 注解 / 返回类别 / 导出面 / 零依赖 / 零 env / 零出站 / ARCH-1。"""

from __future__ import annotations

import importlib
from collections.abc import Mapping
from pathlib import Path
from typing import Any, TypedDict, get_type_hints

import pytest

from freegraph.contracts import CompiledGraph, RunConfig

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC = REPO_ROOT / "src" / "freegraph"
RUNTIME = SRC / "runtime"


def test_update_state_l1_annotation_and_return() -> None:
    hints = get_type_hints(CompiledGraph.update_state)
    assert hints["config"] == (RunConfig | Mapping[str, Any] | None)
    assert hints["return"] is RunConfig
    assert hints["values"] is not None
    assert hints["as_node"] == (str | None)


def test_update_state_is_delivered_and_returns_run_config() -> None:
    graph_module = importlib.import_module("freegraph.graph")
    END = graph_module.END
    START = graph_module.START
    StateGraph = graph_module.StateGraph
    MemorySaver = importlib.import_module("freegraph.persistence").MemorySaver

    class State(TypedDict):
        pass

    def node(state: dict) -> dict:
        return {}

    graph = StateGraph(State)
    graph.add_node("a", node)
    graph.add_edge(START, "a")
    graph.add_edge("a", END)

    no_saver = graph.compile()
    with pytest.raises(ValueError, match="No checkpointer set"):
        no_saver.update_state({"thread_id": "t"}, {})

    compiled = graph.compile(checkpointer=MemorySaver())
    compiled.invoke({}, {"thread_id": "t"})
    new_config = compiled.update_state({"thread_id": "t"}, {})
    assert isinstance(new_config, RunConfig)
    assert new_config.configurable["checkpoint_id"]


def test_no_new_l1_exception_types() -> None:
    contracts = importlib.import_module("freegraph.contracts")
    exported = set(getattr(contracts, "__all__", ()))
    exception_names = {
        name
        for name in exported
        if isinstance(getattr(contracts, name), type)
        and issubclass(getattr(contracts, name), BaseException)
    }
    # ⚠️ 2026-12-12 B29F1 增量基线更新：+``NodeTimeoutError``（合法加性 ·
    # ``contracts/errors.py`` 纪律 = 基类名冻结 / 子类可新增 · 上游对位 ·
    # 精确集合断言保持不弱化）
    # ⚠️ 2026-12-13 B31F1 增量基线更新：+``InvalidNamespaceError``（合法加性 ·
    # 上游 ``store/base/__init__.py:540`` 对位 · 继承族逐字 ``ValueError`` ·
    # **不进** ``FreegraphError`` 家族 · 精确集合断言保持不弱化）
    # ⚠️ 2026-12-15 B27F1 增量基线更新：+``ParentCommand``（合法加性 ·
    # 上游 ``errors.py:129`` 对位 · 父类适配 = 结构 DIFF ② · spec
    # b27f1-subgraph T035 · 精确集合断言保持不弱化）
    assert exception_names == {
        "FreegraphError",
        "InvalidUpdateError",
        "GraphRecursionError",
        "GraphInterrupt",
        "NodeTimeoutError",
        "InvalidNamespaceError",
        "ParentCommand",
        # ── 2026-12-18 B30F1 增量（合法加性）──
        "NodeCancelledError",
    }


def test_persistence_exports_and_facade_stay_unchanged() -> None:
    persistence = importlib.import_module("freegraph.persistence")
    # ⚠️ 2026-12-13 B31F1 增量基线更新：+InMemoryStore + SqliteStore（只增不删 ·
    # SqliteStore = 裁决 B 增量）
    # ⚠️ 2026-12-20 B15F1 增量基线更新：8 → 9（+TypeCodec · X-11 · 只增不删）
    assert set(persistence.__all__) == {
        "MemorySaver",
        "InMemorySaver",
        "CheckpointTuple",
        "SqliteSaver",
        "InMemoryStore",
        "SqliteStore",
        # ── 2026-12-18 B30F1 增量：6 → 8 ──
        "AsyncSqliteSaver",
        "AsyncSqliteStore",
        # ── 2026-12-20 B15F1 增量：8 → 9（+TypeCodec · X-11 · 只增不删）──
        "TypeCodec",
    }
    facade = importlib.import_module("freegraph.graph")
    assert not hasattr(facade, "MemorySaver")
    assert "MemorySaver" not in getattr(facade, "__all__", ())


def test_time_travel_module_is_l2_and_has_no_upper_or_third_party_imports() -> None:
    path = RUNTIME / "_time_travel.py"
    source = path.read_text(encoding="utf-8")
    forbidden = (
        "freegraph.persistence",
        "freegraph.graph",
        "freegraph._stategraph",
        "langchain",
        "langgraph",
        "langsmith",
    )
    for token in forbidden:
        assert f"import {token}" not in source, token
        assert f"from {token}" not in source, token


def test_runtime_and_persistence_have_no_env_or_egress() -> None:
    paths = [RUNTIME / "_time_travel.py", SRC / "persistence" / "memory.py", SRC / "persistence" / "sqlite.py"]
    for path in paths:
        source = path.read_text(encoding="utf-8")
        for token in ("os.environ", "getenv", "requests", "urlopen", "socket"):
            assert token not in source, (path.name, token)


def test_update_state_boundary_symbols_remain_unimplemented() -> None:
    """B14F1 增量（2026-12-07 · RED-14 拆分而不删）：``delete_for_runs`` /
    ``copy_thread`` 的**真实现**已交付（裁定 14 · X-09 · 判词
    ``DIFF · 上游无实现``）⇒ 原判据「抛 ``NotImplementedError``」**作废**，
    改为断言「两方法**成功返回 ``None``** 且**幂等**」+「``delete_for_runs``
    只删 ``metadata["run_id"]`` 命中的快照、其它 run / 线程不变」
    （SC-102 / SC-103 · 完整行为套件见 ``tests/persistence/test_memory_saver.py``
    的 T106 用例）；「方法存在」断言保留。
    ``update_state`` 的 ``task_id`` 行为边界**仍归 B16F1**（不由本增量销账）。
    ⚠️ **2026-12-11 B16F1 增量注记（拆分而不删）**：上行「``task_id`` 行为边界仍归
    B16F1」已销账——FR-027 兑现（不透明归属键 · ``_freegraph_task_writes`` 标记）；
    本测试体断言的是 persistence 侧行为（与 ``task_id`` 无关）⇒ **逐字不变**。
    """
    persistence = importlib.import_module("freegraph.persistence")
    saver = persistence.MemorySaver()
    # 「方法存在」断言保留
    assert callable(saver.delete_for_runs)
    assert callable(saver.copy_thread)
    # 成功返回 None（不再抛 NotImplementedError）
    assert saver.delete_for_runs([]) is None
    assert saver.copy_thread("a", "b") is None
    # 幂等（重复调用不抛 · SC-102 / SC-103）
    assert saver.delete_for_runs(["r-1", "r-2"]) is None
    assert saver.copy_thread("nonexistent-source", "target") is None
    # 只删命中 run 的快照、其它 run / 线程不变（SC-102）
    saver.put(
        RunConfig(thread_id="t-hit"),
        values={"x": 1},
        metadata={"run_id": "r-hit"},
    )
    saver.put(
        RunConfig(thread_id="t-other"),
        values={"x": 2},
        metadata={"run_id": "r-other"},
    )
    saver.delete_for_runs(["r-hit"])
    assert list(saver.list(RunConfig(thread_id="t-hit"))) == []
    assert len(list(saver.list(RunConfig(thread_id="t-other")))) == 1


