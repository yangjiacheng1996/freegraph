#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B25F1 · 最终面矩阵探针（A6 · 2026-12-18 增量）。

三层断言（spec §3.1 / §3.2 / §3.3）：

1. **计数 / 冻结面（三方一致）**：运行时 ``__all__`` 长度 / API 快照逐字节 /
   COMPAT 机读段行数 == 2026-12-18 实测值（门面 11 · 契约 52 · runtime 32 ·
   observability 8 · persistence 8 · 机读段 59）；``dependencies == []``；
   唯一 extra = ``otlp``。
2. **同步 + async 关键 API 冒烟**（纯标准库 + freegraph 本体；fake / 确定性；
   零网络；``[otlp]`` 缺席即 skip）。
3. **边界登记 marker 核对**（内置 6 条边界常量 → contracts/runtime.py ·
   contracts/run_stream.py · pyproject.toml · COMPAT.md · specs/b29f1 spec）。

退出码：``0 = PASS`` · ``1 = 断言失败`` · ``2 = 环境未就绪``。
最后一行 MUST 打印 ``B25F1 final surface: PASS|FAIL|ENV``。
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import importlib.util
import json
import operator
import re
import sys
import tempfile
import tomllib
import warnings
from pathlib import Path
from typing import Annotated, Any, TypedDict

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_ENV = 2

REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPO_ROOT / "src"
SNAPSHOT_PATH = (
    REPO_ROOT / "specs" / "b2f2-public-api-facade" / "contracts" / "public-api-snapshot.txt"
)
SNAPSHOT_TOOLS_PATH = REPO_ROOT / "tests" / "facade" / "_snapshot_tools.py"
COMPAT_PATH = REPO_ROOT / "COMPAT.md"
PYPROJECT_PATH = REPO_ROOT / "pyproject.toml"
B29F1_SPEC = REPO_ROOT / "specs" / "b29f1-node-policies" / "spec.md"

EXPECTED_COUNTS: dict[str, int] = {
    "freegraph.graph": 11,
    "freegraph.contracts": 52,
    "freegraph.runtime": 32,
    "freegraph.observability": 8,
    "freegraph.persistence": 9,  # 2026-12-20 B15F1 增量：8 → 9（+TypeCodec · X-11）
}
EXPECTED_COMPAT_ROWS = 59

#: 边界登记 marker 锚点（2026-12-18 拍板 A）——6 条边界常量。
BOUNDARY_MARKERS: tuple[tuple[str, Path, tuple[str, ...]], ...] = (
    (
        "X-7 · Runtime.server_info / control 不交付",
        REPO_ROOT / "src" / "freegraph" / "contracts" / "runtime.py",
        ("server_info", "control", "不交付"),
    ),
    (
        ".subgraphs 投影恒空",
        REPO_ROOT / "src" / "freegraph" / "contracts" / "run_stream.py",
        (".subgraphs", "恒空"),
    ),
    (
        "[otlp] 唯一可选 extra",
        PYPROJECT_PATH,
        ("otlp = [", "opentelemetry-api"),
    ),
    (
        "get_subgraphs 保持内部不公开",
        COMPAT_PATH,
        ("get_subgraphs", "不公开"),
    ),
    (
        "条件边 Runnable 为同步鸭子",
        COMPAT_PATH,
        ("同步鸭子",),
    ),
    (
        "graceful shutdown 不交付（B29F1 X-04）",
        B29F1_SPEC,
        ("X-04", "graceful shutdown", "RunControl"),
    ),
)

_FANOUT_REQUIRED_KEYS = frozenset(
    {"producer_task_id", "target", "send_index", "timeout", "arg"}
)


class _S(TypedDict, total=False):
    x: int
    log: Annotated[list[str], operator.add]


def _env_ready() -> tuple[bool, str]:
    try:
        import freegraph  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        return False, f"缺依赖：{type(exc).__name__}: {exc}"
    return True, ""


def _load_snapshot_tools() -> Any:
    spec = importlib.util.spec_from_file_location(
        "_b25f1_snapshot_tools", SNAPSHOT_TOOLS_PATH
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"无法加载快照渲染器：{SNAPSHOT_TOOLS_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _compat_machine_rows(text: str) -> list[str]:
    section = re.search(r"^## API 兼容矩阵\s*$(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not section:
        return []
    return re.findall(
        r"^\|\s*`([A-Za-z_][A-Za-z0-9_]*)`\s*\|", section.group(1), re.M
    )


def verify_counts(snapshot_path: Path | None = None) -> list[str]:
    """层①：计数 / 冻结面（三方一致 + 依赖面）。返回失败列表（空 = PASS）。"""
    failures: list[str] = []
    path = snapshot_path or SNAPSHOT_PATH

    for mod_name, expected in EXPECTED_COUNTS.items():
        try:
            module = importlib.import_module(mod_name)
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{mod_name}: import 失败 {type(exc).__name__}: {exc}")
            continue
        names = list(getattr(module, "__all__", []))
        if len(names) != expected:
            failures.append(f"{mod_name}.__all__ 长度 {len(names)} != {expected}")

    try:
        tools = _load_snapshot_tools()
        import freegraph.graph as graph

        namespace = {k: v for k, v in vars(graph).items() if not k.startswith("_")}
        rendered = tools.render_api_snapshot(namespace)
        if not path.is_file():
            failures.append(f"快照文件不存在：{path}")
        else:
            expected_text = path.read_text(encoding="utf-8")
            if rendered != expected_text:
                failures.append(f"快照不一致：{path}（逐字节不同）")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"快照校验失败：{type(exc).__name__}: {exc}")

    try:
        compat = COMPAT_PATH.read_text(encoding="utf-8")
        rows = _compat_machine_rows(compat)
        if len(rows) != EXPECTED_COMPAT_ROWS:
            failures.append(
                f"COMPAT 机读段行数 {len(rows)} != {EXPECTED_COMPAT_ROWS}"
            )
    except Exception as exc:  # noqa: BLE001
        failures.append(f"COMPAT 机读段校验失败：{type(exc).__name__}: {exc}")

    try:
        project = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))["project"]
        if project.get("dependencies") != []:
            failures.append(f"dependencies 非空：{project.get('dependencies')!r}")
        extras = set(project.get("optional-dependencies", {}))
        if extras != {"otlp"}:
            failures.append(f"optional-dependencies 不是唯一 otlp：{sorted(extras)!r}")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"pyproject 校验失败：{type(exc).__name__}: {exc}")

    return failures


def check_boundaries(
    markers: tuple[tuple[str, Path, tuple[str, ...]], ...] | None = None,
) -> list[str]:
    """层③：边界登记 marker 核对。返回失败列表（空 = PASS）。"""
    failures: list[str] = []
    for name, path, needles in markers if markers is not None else BOUNDARY_MARKERS:
        if not Path(path).is_file():
            failures.append(f"边界 marker 文件缺失：{name} -> {path}")
            continue
        text = Path(path).read_text(encoding="utf-8")
        for needle in needles:
            if needle not in text:
                failures.append(
                    f"边界 marker 缺失：{name} -> {Path(path).relative_to(REPO_ROOT)} 缺 {needle!r}"
                )
    return failures


# ── 层②：同步 + async 关键 API 冒烟（纯标准库 + freegraph）──────────────


def _smoke_invoke_stream() -> None:
    from freegraph.contracts import GraphRunStream
    from freegraph.graph import END, START, StateGraph, get_stream_writer

    def a(state: dict) -> dict:
        get_stream_writer()({"line": "a"})
        return {"x": 1, "log": ["a"]}

    builder = StateGraph(_S)
    builder.add_node("a", a)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    app = builder.compile()

    out = app.invoke({"x": 0, "log": []})
    assert out == {"x": 1, "log": ["a"]}, out

    modes = ("values", "updates", "custom", "tasks", "debug", "messages", "checkpoints")
    always_events = {"values", "updates", "custom", "tasks", "debug"}
    values_keys = {"type", "ns", "data", "interrupts", "run_id", "thread_id"}
    other_keys = {"type", "ns", "data", "run_id", "thread_id"}
    for mode in modes:
        events = list(app.stream({"x": 0, "log": []}, stream_mode=mode, version="v2"))
        if mode in always_events:
            assert events, f"stream mode {mode} 无事件"
        expect = values_keys if mode == "values" else other_keys
        for env in events:
            assert set(env) == expect, f"mode={mode} keys={set(env)}"
            assert env["type"] == mode, f"mode={mode} type={env['type']}"

    # v1 + subgraphs=True ⇒ (ns, 信封) 二元组；v2 信封自带 ns 键
    wrapped = list(
        app.stream({"x": 0, "log": []}, stream_mode="values", subgraphs=True)
    )
    assert wrapped
    for item in wrapped:
        assert isinstance(item, tuple) and len(item) == 2 and item[0] == ()
    v2_ns = list(
        app.stream(
            {"x": 0, "log": []}, stream_mode="values", version="v2", subgraphs=True
        )
    )
    assert v2_ns and all(env["ns"] == () for env in v2_ns)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert app.stream_events({"x": 0, "log": []}, version="v3").output == out
        run = app.stream_events({"x": 0, "log": []}, version="v3")
        assert list(run.messages) == []
        run = app.stream_events({"x": 0, "log": []}, version="v3")
        assert list(run.subgraphs) == []
        run = app.stream_events({"x": 0, "log": []}, version="v3")
        assert dict(run.extensions) == {}
        assert isinstance(
            app.stream_events({"x": 0, "log": []}, version="v3"), GraphRunStream
        )


def _smoke_state_four() -> None:
    from freegraph.contracts import StateUpdate
    from freegraph.graph import END, START, StateGraph
    from freegraph.persistence import MemorySaver

    builder = StateGraph(_S)
    builder.add_node("a", lambda s: {"x": s.get("x", 0) + 1})
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    app = builder.compile(checkpointer=MemorySaver())
    cfg = {"configurable": {"thread_id": "b25f1-fs-state"}}
    app.invoke({"x": 0}, cfg)
    snap = app.get_state(cfg)
    assert snap is not None and snap.values.get("x") == 1
    history = list(app.get_state_history(cfg))
    assert history
    fork = app.update_state(cfg, {"x": 5}, as_node="a")
    assert fork is not None
    forked = app.get_state(fork)
    assert forked is not None and forked.values.get("x") == 5
    bulk = app.bulk_update_state(cfg, [[StateUpdate({"x": 9}, "a", None)]])
    assert bulk is not None


def _smoke_interrupt_command() -> None:
    from freegraph.graph import END, START, Command, StateGraph, interrupt
    from freegraph.persistence import MemorySaver

    def ask(state: dict) -> dict:
        val = interrupt({"ask": "ok?"})
        return {"x": int(val)}

    builder = StateGraph(_S)
    builder.add_node("ask", ask)
    builder.add_edge(START, "ask")
    builder.add_edge("ask", END)
    app = builder.compile(checkpointer=MemorySaver())
    cfg = {"configurable": {"thread_id": "b25f1-fs-int"}}
    paused = app.invoke({"x": 0}, cfg)
    assert "__interrupt__" in paused
    out = app.invoke(Command(resume=7), cfg)
    assert out.get("x") == 7, out


def _smoke_fanout_and_parent() -> None:
    from freegraph.graph import END, START, Command, Send, StateGraph

    def fan(state: dict) -> Command:
        return Command(
            goto=[
                Send("w", {"x": 1, "log": ["s1"]}),
                Send("w", {"x": 2, "log": ["s2"]}),
            ]
        )

    def worker(state: dict) -> dict:
        return {"log": [f"w{state.get('x')}"]}

    builder = StateGraph(_S)
    builder.add_node("fan", fan)
    builder.add_node("w", worker)
    builder.add_edge(START, "fan")
    builder.add_edge("w", END)
    out = builder.compile().invoke({"x": 0, "log": []})
    assert {"w1", "w2"} <= set(out["log"]), out

    # Command.PARENT 跨层投递（B9F1 增量 · GAP-2）
    def child_cmd(state: dict) -> Command:
        return Command(graph=Command.PARENT, update={"log": ["from-child"]})

    sub = StateGraph(_S)
    sub.add_node("cc", child_cmd)
    sub.add_edge(START, "cc")
    sub.add_edge("cc", END)

    parent = StateGraph(_S)
    parent.add_node("child", sub.compile())
    parent.add_edge(START, "child")
    parent.add_edge("child", END)
    parent_out = parent.compile().invoke({"x": 0, "log": []})
    assert "from-child" in parent_out["log"], parent_out


def _smoke_subgraph_two_forms() -> None:
    from freegraph.graph import END, START, StateGraph

    def inner_node(state: dict) -> dict:
        return {"x": state.get("x", 0) + 10, "log": ["inner"]}

    sub = StateGraph(_S)
    sub.add_node("inner", inner_node)
    sub.add_edge(START, "inner")
    sub.add_edge("inner", END)
    compiled_sub = sub.compile()

    # 形态①：编译子图直接作节点
    p1 = StateGraph(_S)
    p1.add_node("sub", compiled_sub)
    p1.add_edge(START, "sub")
    p1.add_edge("sub", END)
    out1 = p1.compile().invoke({"x": 1, "log": []})
    assert out1.get("x") == 11, out1

    # 形态②：节点内调用子图（wrapper）
    def wrap(state: dict) -> dict:
        result = compiled_sub.invoke({"x": state.get("x", 0), "log": []})
        return {"x": result.get("x", 0), "log": ["wrapper"]}

    p2 = StateGraph(_S)
    p2.add_node("wrap", wrap)
    p2.add_edge(START, "wrap")
    p2.add_edge("wrap", END)
    out2 = p2.compile().invoke({"x": 2, "log": []})
    assert out2.get("x") == 12, out2


def _smoke_defer() -> None:
    from freegraph.graph import START, StateGraph

    def mk(name: str):
        return lambda state: {"log": [name]}

    builder = StateGraph(_S)
    builder.add_node("a", mk("a"))
    builder.add_node("d", mk("d"), defer=True)
    builder.add_node("e", mk("e"))
    builder.add_node("f", mk("f"))
    builder.add_edge(START, "a")
    builder.add_edge("a", "d")
    builder.add_edge("a", "e")
    builder.add_edge("e", "f")
    out = builder.compile().invoke({"log": []})
    assert out["log"].count("d") == 1 and out["log"].index("d") > out["log"].index("f"), out


def _smoke_node_policies() -> None:
    from freegraph.contracts import (
        CachePolicy,
        RetryPolicy,
        TimeoutPolicy,
        TracePolicy,
    )
    from freegraph.graph import END, START, StateGraph

    # retry_policy
    attempts = {"n": 0}

    def flaky(state: dict) -> dict:
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise ConnectionError("transient")
        return {"x": 1}

    b = StateGraph(_S)
    b.add_node(
        "r",
        flaky,
        retry_policy=RetryPolicy(max_attempts=2, initial_interval=0.0, jitter=False),
    )
    b.add_edge(START, "r")
    b.add_edge("r", END)
    assert b.compile().invoke({"x": 0})["x"] == 1
    assert attempts["n"] == 2

    # cache_policy
    calls = {"n": 0}

    def cached(state: dict) -> dict:
        calls["n"] += 1
        return {"x": 3}

    b = StateGraph(_S)
    b.add_node("c", cached, cache_policy=CachePolicy(ttl=60))
    b.add_edge(START, "c")
    b.add_edge("c", END)
    app = b.compile()
    assert app.invoke({"x": 0}) == app.invoke({"x": 0})
    assert calls["n"] == 1

    # error_handler
    from freegraph.contracts import NodeError

    def boom(state: dict) -> dict:
        raise RuntimeError("boom")

    def handler(state: dict, error: NodeError) -> dict:
        return {"x": 42}

    b = StateGraph(_S)
    b.add_node("e", boom, error_handler=handler)
    b.add_edge(START, "e")
    b.add_edge("e", END)
    assert b.compile().invoke({"x": 0})["x"] == 42

    # timeout（async 节点 · 计时执行冒烟）
    async def fast_async(state: dict) -> dict:
        await asyncio.sleep(0)
        return {"x": 7}

    b = StateGraph(_S)
    b.add_node("t", fast_async, timeout=TimeoutPolicy(run_timeout=1.0))
    b.add_edge(START, "t")
    b.add_edge("t", END)
    assert asyncio.run(b.compile().ainvoke({"x": 0}))["x"] == 7

    # trace_policy（需 tracer 才触发；FileTraceStore 本地无网络）
    from freegraph.observability import FileTraceStore

    seen: list[Any] = []

    def node(state: dict) -> dict:
        return {"x": 1}

    b = StateGraph(_S)
    b.add_node(
        "p",
        node,
        trace_policy=TracePolicy(
            process_inputs=lambda value: (seen.append(("in", value)) or value),
            process_outputs=lambda value: value,
        ),
    )
    b.add_edge(START, "p")
    b.add_edge("p", END)
    with tempfile.TemporaryDirectory() as raw:
        store = FileTraceStore(raw)
        assert b.compile(tracer=store).invoke({"x": 0})["x"] == 1
    assert seen

    # input_schema 收窄
    class Sub(TypedDict):
        x: int

    received: list[Any] = []

    def narrowed(state: dict) -> dict:
        received.append(dict(state))
        return {"log": ["narrow"]}

    b = StateGraph(_S)
    b.add_node("i", narrowed, input_schema=Sub)
    b.add_edge(START, "i")
    b.add_edge("i", END)
    out = b.compile().invoke({"x": 4, "log": ["seed"]})
    assert out.get("log") == ["seed", "narrow"], out
    assert set(received[0]) <= {"x"}

    # set_node_defaults + add_sequence
    b = StateGraph(_S)
    b.set_node_defaults(
        retry_policy=RetryPolicy(max_attempts=2, initial_interval=0.0, jitter=False)
    )
    b.add_sequence(
        [
            ("s1", lambda s: {"log": ["s1"]}),
            ("s2", lambda s: {"log": ["s2"]}),
        ]
    )
    b.add_edge(START, "s1")
    b.add_edge("s2", END)
    out = b.compile().invoke({"log": []})
    assert out["log"] == ["s1", "s2"], out


def _smoke_visualization() -> None:
    from freegraph.graph import END, START, StateGraph

    sub = StateGraph(_S)
    sub.add_node("inner", lambda s: {"x": 1})
    sub.add_edge(START, "inner")
    sub.add_edge("inner", END)

    builder = StateGraph(_S)
    builder.add_node("sub", sub.compile())
    builder.add_edge(START, "sub")
    builder.add_edge("sub", END)
    app = builder.compile()

    graph = app.get_graph(xray=True)
    assert graph.nodes, "get_graph(xray=True) 无节点"
    mermaid = app.get_graph(xray=True).draw_mermaid()
    assert isinstance(mermaid, str) and mermaid.strip()
    png = app.get_graph(xray=True).draw_mermaid_png()
    assert isinstance(png, bytes) and png.startswith(b"\x89PNG\r\n\x1a\n")

    # 真实渲染（内容相关）：不同图形 PNG 字节不同
    other = StateGraph(_S)
    other.add_node("a", lambda s: {})
    other.add_node("b", lambda s: {})
    other.add_edge(START, "a")
    other.add_edge("a", "b")
    other.add_edge("b", END)
    png2 = other.compile().get_graph().draw_mermaid_png()
    assert png2.startswith(b"\x89PNG\r\n\x1a\n") and png2 != png


def _smoke_observability() -> None:
    from freegraph.contracts import TraceQuery
    from freegraph.graph import END, START, StateGraph
    from freegraph.observability import FileTraceStore, SqliteTraceStore

    builder = StateGraph(_S)
    builder.add_node("a", lambda s: {"x": 1, "log": ["a"]})
    builder.add_edge(START, "a")
    builder.add_edge("a", END)

    with tempfile.TemporaryDirectory() as raw:
        root = Path(raw)
        for store in (FileTraceStore(root / "file"), SqliteTraceStore(root / "t.sqlite3")):
            app = builder.compile(tracer=store)
            app.invoke({"x": 0, "log": []})
            assert store.query(TraceQuery())

    # OTLP（可选 extra；缺席即 skip —— 不判失败）
    try:
        from freegraph.observability import OtlpExporter
    except ImportError:
        return

    class _RecordingExporter:
        def __init__(self) -> None:
            self.spans: list[Any] = []

        def export(self, spans: Any) -> None:
            self.spans.extend(list(spans))

        def shutdown(self) -> None:
            return None

    exporter = OtlpExporter(exporter=_RecordingExporter())
    assert exporter is not None


def _smoke_persistence_store() -> None:
    from freegraph.contracts import ExecutionInfo, Runtime
    from freegraph.graph import END, START, StateGraph, get_store
    from freegraph.persistence import (
        InMemoryStore,
        MemorySaver,
        SqliteSaver,
        SqliteStore,
    )

    assert len(Runtime.__dataclass_fields__) == 6
    assert len(ExecutionInfo.__dataclass_fields__) == 7

    store = InMemoryStore()
    seen: list[Any] = []

    def node(state: dict, runtime: Any = None) -> dict:
        seen.append(runtime)
        seen.append(get_store())
        return {"x": 1}

    builder = StateGraph(_S)
    builder.add_node("n", node)
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    app = builder.compile(store=store)
    app.invoke({"x": 0}, {"configurable": {"thread_id": "b25f1-fs-store"}})
    assert seen and seen[0] is not None and seen[0].store is store
    assert seen[1] is store
    assert seen[0].heartbeat() is None

    store.put(("ns",), "k", {"v": 1})
    item = store.get(("ns",), "k")
    assert item is not None and item.value == {"v": 1}
    assert store.search(("ns",))

    with tempfile.TemporaryDirectory() as raw:
        root = Path(raw)
        with SqliteSaver.from_conn_string(str(root / "cp.sqlite3")) as saver:
            app2 = builder.compile(checkpointer=saver)
            cfg = {"configurable": {"thread_id": "b25f1-fs-sqlite"}}
            app2.invoke({"x": 0}, cfg)
            assert app2.get_state(cfg) is not None
        with SqliteStore.from_conn_string(str(root / "store.sqlite3")) as sstore:
            sstore.put(("ns",), "sk", {"v": 2})
            got = sstore.get(("ns",), "sk")
            assert got is not None and got.value == {"v": 2}
    assert MemorySaver() is not None


def _smoke_async() -> None:
    from freegraph.contracts import (
        AsyncGraphRunStream,
        NodeCancelledError,
        StateUpdate,
    )
    from freegraph.graph import END, START, StateGraph
    from freegraph.persistence import (
        AsyncSqliteSaver,
        AsyncSqliteStore,
        MemorySaver,
    )

    async def slow(state: dict) -> dict:
        await asyncio.sleep(0.001)
        return {"x": state.get("x", 0) + 1, "log": ["async"]}

    builder = StateGraph(_S)
    builder.add_node("a", slow)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    app = builder.compile()

    async def main() -> None:
        out = await app.ainvoke({"x": 0, "log": []})
        assert out.get("x") == 1 and out.get("log") == ["async"], out

        events = [
            event
            async for event in app.astream(
                {"x": 0, "log": []}, stream_mode="values", version="v2"
            )
        ]
        assert events and events[-1]["type"] == "values"
        wrapped = [
            event
            async for event in app.astream(
                {"x": 0, "log": []},
                stream_mode="values",
                version="v2",
                subgraphs=True,
            )
        ]
        assert wrapped and all(
            isinstance(event, dict) and event.get("ns") == () for event in wrapped
        )

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            run = await app.astream_events({"x": 0, "log": []}, version="v3")
            assert isinstance(run, AsyncGraphRunStream)
            assert await run.output() == out
            run = await app.astream_events({"x": 0, "log": []}, version="v3")
            assert [item async for item in run.messages] == []
            run = await app.astream_events({"x": 0, "log": []}, version="v3")
            assert await run.interrupted() is False
            assert await run.interrupts() == ()

        # 异步状态四法（MemorySaver）
        builder2 = StateGraph(_S)
        builder2.add_node("a", slow)
        builder2.add_edge(START, "a")
        builder2.add_edge("a", END)
        app2 = builder2.compile(checkpointer=MemorySaver())
        cfg = {"configurable": {"thread_id": "b25f1-fs-async-state"}}
        await app2.ainvoke({"x": 0, "log": []}, cfg)
        snap = await app2.aget_state(cfg)
        assert snap is not None and snap.values.get("x") == 1
        hist = [item async for item in app2.aget_state_history(cfg)]
        assert hist
        fork = await app2.aupdate_state(cfg, {"x": 5}, as_node="a")
        assert fork is not None
        bulk = await app2.abulk_update_state(cfg, [[StateUpdate({"x": 6}, "a", None)]])
        assert bulk is not None

        # AsyncSqliteSaver / AsyncSqliteStore 构造冒烟（真实文件）
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            async with AsyncSqliteSaver.from_conn_string(str(root / "a.sqlite3")) as saver:
                app3 = builder2.compile(checkpointer=saver)
                cfg3 = {"configurable": {"thread_id": "b25f1-fs-asqlite"}}
                await app3.ainvoke({"x": 0, "log": []}, cfg3)
                assert await app3.aget_state(cfg3) is not None
            async with AsyncSqliteStore.from_conn_string(str(root / "s.sqlite3")) as astore:
                await astore.aput(("ns",), "ak", {"v": 9})
                got = await astore.aget(("ns",), "ak")
                assert got is not None and got.value == {"v": 9}

    asyncio.run(main())
    assert issubclass(NodeCancelledError, Exception)


_SMOKE_CHECKS: tuple[tuple[str, Any], ...] = (
    ("invoke/stream 7 mode/v2/subgraphs/stream_events", _smoke_invoke_stream),
    ("state 四法 + StateUpdate + task_id", _smoke_state_four),
    ("interrupt + Command", _smoke_interrupt_command),
    ("Send fan-out + Command.PARENT", _smoke_fanout_and_parent),
    ("subgraph 两形态", _smoke_subgraph_two_forms),
    ("defer 全局 finalizer", _smoke_defer),
    ("node policies 六能力 + defaults/sequence", _smoke_node_policies),
    ("get_graph(xray) + draw_mermaid + 真实 PNG", _smoke_visualization),
    ("trace/query + OTLP 构造", _smoke_observability),
    ("Runtime/ExecutionInfo + 持久化/store", _smoke_persistence_store),
    ("async 最终面（ainvoke/astream/astream_events/状态四法/sqlite）", _smoke_async),
)


def run_smoke_checks() -> list[str]:
    """层②：同步 + async 关键 API 冒烟。返回失败列表（空 = PASS）。"""
    failures: list[str] = []
    for name, check in _SMOKE_CHECKS:
        try:
            check()
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: {type(exc).__name__}: {exc}")
    return failures


# ── GAP-4 / D-06 共享：fan-out 5 键可重建 ───────────────────────────────


def fanout_reconstructible_check() -> list[str]:
    """fan-out 5 键可重建（GAP-4 运行期证据 · D-06 同源逻辑复用）。

    判定：
    * ``TraceRecord.fanout`` 5 必需键（``producer_task_id`` / ``target`` /
      ``send_index`` / ``timeout`` / ``arg``）+ 可选 ``producer_node``；
    * ``TraceRecord.task_id == f"{target}:{send_index}"`` 且 ``PregelTask.name ==
      target`` · ``tuple(PregelTask.path) == (target, send_index)``（关联公式）；
    * 标准任务 ``fanout is None``；
    * ``stream(mode="tasks")`` 不内联描述符（``producer_task_id`` /
      ``freegraph.fanout`` 不出现在事件中）。
    """
    from freegraph.contracts import PregelTask
    from freegraph.graph import END, START, Command, Send, StateGraph
    from freegraph.observability import FileTraceStore

    failures: list[str] = []

    def fan(state: dict) -> Command:
        return Command(
            goto=[
                Send("worker", {"x": 1}),
                Send("worker", {"x": 2}),
            ]
        )

    builder = StateGraph(_S)
    builder.add_node("fan", fan)
    builder.add_node("worker", lambda state: {})
    builder.add_edge(START, "fan")
    builder.add_edge("worker", END)

    with tempfile.TemporaryDirectory() as raw:
        store = FileTraceStore(raw)
        app = builder.compile(tracer=store)
        events = list(app.stream({"x": 0, "log": []}, stream_mode="tasks"))
        rows = store.query()

    tasks = [
        event["payload"]
        for event in events
        if isinstance(event.get("payload"), PregelTask)
    ]
    records = [row for row in rows if row.get("kind") == "trace_record"]
    fanout_records = [row for row in records if row.get("fanout") is not None]
    if len(fanout_records) != 2:
        failures.append(f"fan-out trace_record 数 {len(fanout_records)} != 2")
    for record in fanout_records:
        descriptor = record["fanout"]
        if not isinstance(descriptor, dict):
            failures.append(f"fanout 描述符非 dict：{descriptor!r}")
            continue
        missing = sorted(_FANOUT_REQUIRED_KEYS - set(descriptor))
        if missing:
            failures.append(f"fanout 缺必需键：{missing}")
            continue
        if "producer_node" in descriptor and not isinstance(
            descriptor["producer_node"], str
        ):
            failures.append("fanout producer_node 不是 str")
        target = descriptor["target"]
        send_index = descriptor["send_index"]
        expected_task_id = f"{target}:{send_index}"
        if record.get("task_id") != expected_task_id:
            failures.append(
                f"TraceRecord.task_id {record.get('task_id')!r} != {expected_task_id!r}"
            )
        matched = [
            task
            for task in tasks
            if task.name == target and tuple(task.path) == (target, send_index)
        ]
        if not matched:
            failures.append(
                f"无 PregelTask 匹配 target={target!r} path=({target!r}, {send_index})"
            )

    standard = [row for row in records if row.get("node") == "fan"]
    if not standard or any(row.get("fanout") is not None for row in standard):
        failures.append("标准任务 fanout MUST 为 None")

    dump = json.dumps(events, ensure_ascii=False, default=str)
    if "producer_task_id" in dump or "freegraph.fanout" in dump:
        failures.append('stream(mode="tasks") 事件内联了 fan-out 描述符')

    return failures


# ── CLI ────────────────────────────────────────────────────────────────


def _run_all(snapshot_path: Path | None = None) -> tuple[list[str], list[dict[str, Any]]]:
    results: list[dict[str, Any]] = []
    count_failures = verify_counts(snapshot_path=snapshot_path)
    results.append({"layer": "counts/freeze", "failures": count_failures})
    boundary_failures = check_boundaries()
    results.append({"layer": "boundary markers", "failures": boundary_failures})
    smoke_failures = run_smoke_checks()
    results.append({"layer": "sync+async smoke", "failures": smoke_failures})
    flat = [f"[counts] {item}" for item in count_failures] + [
        f"[boundary] {item}" for item in boundary_failures
    ] + [f"[smoke] {item}" for item in smoke_failures]
    return flat, results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="B25F1 最终面矩阵探针（A6）")
    parser.add_argument("--snapshot", help="快照文件覆盖路径（测试用）")
    parser.add_argument("--src-dir", default=None, help="src 目录覆盖（测试用）")
    args = parser.parse_args(argv)

    src_dir = Path(args.src_dir) if args.src_dir else SRC_DIR
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))

    ok, reason = _env_ready()
    if not ok:
        print(f"[ENV] {reason}")
        print("B25F1 final surface: ENV")
        return EXIT_ENV

    failures, results = _run_all(
        snapshot_path=Path(args.snapshot) if args.snapshot else None
    )
    for item in results:
        state = "PASS" if not item["failures"] else "FAIL"
        print(f"[{item['layer']}] {state}")
        for failure in item["failures"]:
            print(f"  - {failure}")
    if failures:
        print(f"failures = {len(failures)}")
        print("B25F1 final surface: FAIL")
        return EXIT_FAIL
    print("B25F1 final surface: PASS")
    return EXIT_PASS


if __name__ == "__main__":
    raise SystemExit(main())
