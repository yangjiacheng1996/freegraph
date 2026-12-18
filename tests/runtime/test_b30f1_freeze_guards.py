# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · 冻结面负向守卫（恒绿 · FR-040 / FR-044 · F-1…F-14）。"""

from __future__ import annotations

import dataclasses
import inspect
from pathlib import Path

import freegraph.contracts as contracts
import freegraph.graph as facade
import freegraph.observability as observability
import freegraph.runtime as runtime
from freegraph.contracts.errors import NodeTimeoutError
from freegraph.contracts.types import Send, TimeoutPolicy

_SRC = Path(__file__).resolve().parents[2] / "src" / "freegraph"


def test_surface_counts_unchanged() -> None:
    assert len(runtime.__all__) == 32
    assert len(facade.__all__) == 11
    assert len(observability.__all__) == 8
    assert len(contracts.__all__) == 52


def test_sync_compiled_graph_methods_still_present() -> None:
    cls = facade.StateGraph
    assert cls is not None
    from freegraph._stategraph import CompiledGraph

    for name in (
        "invoke", "stream", "stream_events", "get_graph", "get_state",
        "get_state_history", "update_state", "bulk_update_state",
    ):
        assert callable(getattr(CompiledGraph, name)), name
    # 既有冻结签名抽样
    sig = inspect.signature(CompiledGraph.get_state)
    assert sig.parameters["subgraphs"].default is False
    sig2 = inspect.signature(CompiledGraph.update_state)
    assert sig2.parameters["task_id"].default is None


def _field_count(cls) -> int:
    if dataclasses.is_dataclass(cls):
        return len(dataclasses.fields(cls))
    return len(getattr(cls, "_fields", getattr(cls, "__slots__", ())))


def test_frozen_dataclass_field_counts() -> None:
    assert _field_count(contracts.RunConfig) == 9
    assert _field_count(contracts.PregelTask) == 7
    assert _field_count(contracts.StateSnapshot) == 8
    assert _field_count(contracts.StateUpdate) == 3
    assert _field_count(contracts.Span) == 11
    assert _field_count(contracts.TraceQuery) == 5
    from freegraph.observability import TraceRecord

    assert _field_count(TraceRecord) == 14


def test_timeout_and_send_carriers_unchanged() -> None:
    assert [f.name for f in dataclasses.fields(TimeoutPolicy)] == [
        "run_timeout", "idle_timeout", "refresh_on",
    ]
    assert "timeout" in {f.name for f in dataclasses.fields(Send)}
    assert not issubclass(NodeTimeoutError, TimeoutError)


def test_library_source_has_no_prohibited_runtime_calls() -> None:
    banned = ("asyncio.run(", "new_event_loop(", "threading.Thread(")
    for path in _SRC.rglob("*.py"):
        if path.name == "sqlite_store.py":
            continue  # 既有 B31F1 TTL sweeper 线程（同步面 · 非 async 内核新增）
        text = path.read_text(encoding="utf-8")
        for token in banned:
            if f"# {token}" in text:
                continue
            assert token not in text, f"{path.name} contains {token!r}"
    # 第三方 import 扫描（红线 · AST）
    import ast

    prohibited = ("langchain", "langgraph", "langsmith", "anyio", "aiosqlite", "asyncpg", "aiofiles", "httpx")
    for path in _SRC.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root not in prohibited, f"{path.name} imports {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                root = node.module.split(".")[0]
                assert root not in prohibited, f"{path.name} imports {node.module}"
