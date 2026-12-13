#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""B7F2 上游取证脚本 —— 复现 ``research.md`` §1 的 **E-25…E-55** 与 §7 的 **E-56…E-64**
（2026-12-13 增量 · 注入面生效取证）。

**只在开发 / 人工复核时运行**（依赖已安装的 ``langgraph``）；缺席即干净跳过。
每条观测打印一行 ``E-xx: <结果>`` ⇒ 供人工与 ``research.md`` 逐条核对。

用法::

    .venv/bin/python harness/verification/B7F2/probe_upstream.py
"""

from __future__ import annotations

import importlib.metadata
import logging
import warnings
from typing import Any, Callable, TypedDict


def _skip(reason: str) -> None:
    print(f"[SKIP] {reason}")


def _state() -> Any:
    from langgraph.graph import StateGraph

    class State(TypedDict):
        x: int

    graph = StateGraph(State)
    graph.add_node("a", lambda state: {})
    graph.add_edge("__start__", "a")
    graph.add_edge("a", "__end__")
    return graph


def _probe(eid: str, fn: Callable[[], Any]) -> None:
    try:
        print(f"{eid}: {fn()!r}")
    except Exception as exc:  # noqa: BLE001 - 取证脚本只打印观测结果
        print(f"{eid}: ERROR {type(exc).__name__}: {exc}")


def main() -> int:
    try:
        import langgraph  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        _skip(f"langgraph 不可用：{exc}")
        return 0

    print(f"langgraph {importlib.metadata.version('langgraph')}")

    import langgraph.graph as lg_graph

    _probe("E-25", lambda: sorted(getattr(lg_graph, "__all__", ())))
    _probe("E-26", lambda: hasattr(lg_graph, "CompiledStateGraph"))
    _probe("E-27", lambda: type(_state().compile()).__name__)
    _probe(
        "E-28",
        lambda: type(_state().compile(checkpointer=None, store=None)).__name__,
    )
    _probe("E-29", lambda: _state().compile(checkpointer=object()))
    _probe("E-30", lambda: type(_state().compile(store=object())).__name__)

    compiled = _state().compile()
    _probe(
        "E-31",
        lambda: [
            name
            for name in (
                "checkpointer",
                "store",
                "cache",
                "debug",
                "name",
                "interrupt_before_nodes",
                "interrupt_after_nodes",
                "nodes",
                "channels",
                "builder",
            )
            if hasattr(compiled, name)
        ],
    )
    _probe(
        "E-32",
        lambda: [
            name
            for name in (
                "invoke",
                "stream",
                "get_graph",
                "get_state",
                "get_state_history",
                "update_state",
            )
            if hasattr(compiled, name)
        ],
    )
    _probe(
        "E-33",
        lambda: (compiled.debug, compiled.name, compiled.interrupt_before_nodes, compiled.interrupt_after_nodes),
    )
    _probe("E-34", lambda: type(_state().compile(interrupt_before="*")).__name__)
    _probe("E-35", lambda: _state().compile(interrupt_before=["*"]))
    _probe("E-36", lambda: type(_state().compile(interrupt_before="")).__name__)
    _probe("E-37", lambda: _state().compile(interrupt_before="a"))
    _probe("E-38", lambda: _state().compile(interrupt_before=("a",)))
    _probe("E-39", lambda: _state().compile(interrupt_before=["nope"]))
    _probe("E-40", lambda: type(_state().compile(interrupt_before=["a"])).__name__)

    def _e41() -> Any:
        graph = _state()
        graph.compile()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            graph.add_node("late", lambda state: {})
        return len(caught)

    _probe("E-41", _e41)

    def _e42() -> Any:
        graph = _state()
        first = graph.compile()
        second = graph.compile()
        return first is not second

    _probe("E-42", _e42)
    _probe("E-43", lambda: (sorted(compiled.channels), sorted(compiled.nodes)))

    from langgraph.graph import END, StateGraph

    def _e44() -> Any:
        class State(TypedDict):
            x: int

        graph = StateGraph(State)
        graph.add_edge("__start__", END)
        return type(graph.compile()).__name__

    _probe("E-44", _e44)
    _probe("E-45", lambda: _state().compile(interrupt_after=("a",)))
    _probe("E-46", lambda: _state().compile(interrupt_before={"a"}))
    _probe("E-47", lambda: _state().compile(interrupt_before="*").interrupt_before_nodes)
    _probe(
        "E-48",
        lambda: (
            _state().compile(interrupt_before=["a"], interrupt_after=["a"]).interrupt_before_nodes,
            _state().compile(interrupt_before=["a"], interrupt_after=["a"]).interrupt_after_nodes,
        ),
    )

    def _e49_e50() -> Any:
        graph = _state()
        graph.compile()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            with _capture_logs() as records:
                graph.add_node("late", lambda state: {})
        return (len(caught), len(records), records[0] if records else "")

    _probe("E-49/E-50", _e49_e50)

    def _e51() -> Any:
        class State(TypedDict):
            x: int

        return StateGraph(State).compile()

    _probe("E-51", _e51)

    def _e52() -> Any:
        class State(TypedDict):
            x: int

        graph = StateGraph(State)
        graph.add_node("a", lambda state: {})
        graph.add_edge("__start__", "a")
        graph.add_edge("a", "ghost")
        return graph.compile()

    _probe("E-52", _e52)

    sentinel = object()
    _probe("E-53", lambda: _state().compile(store=sentinel).store is sentinel)
    _probe("E-54", lambda: _state().compile(debug=True).debug)
    _probe("E-55", lambda: _state().compile(name="my-graph").name)

    # ── 2026-12-13 增量取证（注入面生效 · E-56…E-64 · research.md §7）──
    _probe_increment()
    return 0


def _repo_text(relpath: str) -> str:
    """读取仓库内文件文本（E-60 / E-62 / E-64 的**代码锚点**核对用）。"""
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    return (root / relpath).read_text(encoding="utf-8")


def _probe_increment() -> None:
    """2026-12-13 增量：E-56…E-64（上游行为 + 仓库代码锚点）。"""
    import inspect

    from langgraph._internal._constants import (  # noqa: PLC0415
        CONFIG_KEY_CACHE,
        CONFIG_KEY_CHECKPOINTER,
    )

    # E-57 · config 键字面值（freegraph 零 langgraph import ⇒ 落字面量）
    _probe("E-57", lambda: (CONFIG_KEY_CHECKPOINTER, CONFIG_KEY_CACHE))

    from langgraph.checkpoint.memory import InMemorySaver  # noqa: PLC0415

    # E-56 · checkpointer bool 四分支顺序（False 最优先 > config > True raise > 透传）
    def _e56a_true_raise() -> str:
        try:
            _state().compile(checkpointer=True).invoke({"x": 1})
        except RuntimeError as exc:
            return f"RuntimeError: {exc}"
        return "NO RAISE"

    _probe("E-56a", _e56a_true_raise)

    def _e56b_true_with_override() -> str:
        # 实测（2026-12-13）：`True` + config 覆盖 ⇒ _defaults 用覆盖值**不 raise**，
        # 但随后 `stream()` 的**子图设置路径**（main.py:2807-2809
        # `if self.checkpointer is True: ns = config[CONF][CONFIG_KEY_CHECKPOINT_NS]`）
        # 要求 `checkpoint_ns` ⇒ 裸 thread_id 的 config 触发 **KeyError('checkpoint_ns')**。
        # ⇒ `True` 的语义 = 子图继承旗标；freegraph v1 无子图（B27F1）⇒ 该路径不复制，
        # 差异登记见 spec 增量节 / 差分 D-05 note。
        saver = InMemorySaver()
        graph = _state().compile(checkpointer=True)
        config = {"configurable": {"thread_id": "t1", CONFIG_KEY_CHECKPOINTER: saver}}
        try:
            graph.invoke({"x": 1}, config)
        except KeyError as exc:
            return f"KeyError: {exc} (subgraph setup path · main.py:2807-2809)"
        return "NO RAISE"

    _probe("E-56b", _e56b_true_with_override)

    def _e56e_none_with_override() -> str:
        # config 覆盖的正常路径：compile(None) + 覆盖键 ⇒ 用覆盖 saver（子图路径不触发）
        saver = InMemorySaver()
        graph = _state().compile()
        config = {"configurable": {"thread_id": "t1", CONFIG_KEY_CHECKPOINTER: saver}}
        graph.invoke({"x": 1}, config)
        return f"override used, checkpoint={saver.get_tuple(config) is not None}"

    _probe("E-56e", _e56e_none_with_override)

    def _e56c_false_with_override() -> str:
        saver = InMemorySaver()
        graph = _state().compile(checkpointer=False)
        config = {"configurable": {"thread_id": "t1", CONFIG_KEY_CHECKPOINTER: saver}}
        graph.invoke({"x": 1}, config)
        return f"False wins (no raise), checkpoint={saver.get_tuple(config) is not None}"

    _probe("E-56c", _e56c_false_with_override)

    def _e56d_saver_without_configurable() -> str:
        try:
            _state().compile(checkpointer=InMemorySaver()).invoke({"x": 1})
        except ValueError as exc:
            return f"ValueError: {str(exc)[:72]}"
        return "NO RAISE"

    _probe("E-56d", _e56d_saver_without_configurable)

    # E-58 · allowlist 仅在 serde 严格模式生效（main.py:838-843）
    def _e58() -> bool:
        from langgraph.pregel.main import Pregel  # noqa: PLC0415

        return "STRICT_MSGPACK_ENABLED" in inspect.getsource(
            Pregel._apply_checkpointer_allowlist
        )

    _probe("E-58", _e58)

    # E-59 · cache 消费点（compile(cache=) 实例 ⇒ cache_policy 节点命中；None ⇒ 不生效）
    def _build_counting(cache: Any) -> tuple[Any, dict[str, int]]:
        from langgraph.graph import END, START, StateGraph  # noqa: PLC0415
        from langgraph.types import CachePolicy  # noqa: PLC0415

        class CounterState(TypedDict):
            x: int

        counter = {"n": 0}

        def node(state: CounterState) -> dict[str, Any]:
            counter["n"] += 1
            return {}

        graph = StateGraph(CounterState)
        graph.add_node("a", node, cache_policy=CachePolicy())
        graph.add_edge(START, "a")
        graph.add_edge("a", END)
        return graph.compile(cache=cache), counter

    def _e59_hit() -> str:
        from langgraph.cache.memory import InMemoryCache  # noqa: PLC0415

        graph, counter = _build_counting(InMemoryCache())
        graph.invoke({"x": 1})
        graph.invoke({"x": 1})
        graph.invoke({"x": 2})
        return f"node runs={counter['n']} (expect 2: hit on repeat)"

    _probe("E-59a", _e59_hit)

    def _e59b_none_no_cache() -> str:
        graph, counter = _build_counting(None)
        graph.invoke({"x": 1})
        graph.invoke({"x": 1})
        return f"node runs={counter['n']} (expect 2: no backend ⇒ no caching)"

    _probe("E-59b", _e59b_none_no_cache)

    def _e59c_config_override() -> bool:
        from langgraph.pregel.main import Pregel  # noqa: PLC0415

        src = inspect.getsource(Pregel._defaults)
        return "CONFIG_KEY_CACHE" in src and "self.cache" in src

    _probe("E-59c", _e59c_config_override)

    # E-61 · transformers：compile 只持有（stream_transformers）；消费在 stream_events v3
    def _e61a_hold() -> bool:
        compiled = _state().compile(transformers=[object])
        return compiled.stream_transformers == (object,)

    _probe("E-61a", _e61a_hold)

    def _e61b_consumption() -> bool:
        # 实测（2026-12-13）：compiled_factories 的消费点在 `_pregel_stream_v3` /
        # `_apregel_stream_v3`（stream_events 的分派实现）⇒ 按实际方法名核对。
        from langgraph.pregel.main import Pregel  # noqa: PLC0415

        src = inspect.getsource(Pregel._pregel_stream_v3)
        return "compiled_factories" in src and "StreamMux" in src

    _probe("E-61b", _e61b_consumption)

    # E-63 · InMemoryCache = serde 存储（enc, val, expiry）
    def _e63() -> str:
        from langgraph.cache.memory import InMemoryCache  # noqa: PLC0415

        cache = InMemoryCache()
        cache.set({(("ns",), "k"): ({"v": 1}, None)})
        entry = next(iter(cache._cache.values()))["k"]
        return f"stored={type(entry[0]).__name__}+{type(entry[1]).__name__} (serde)"

    _probe("E-63", _e63)

    # E-60 / E-62 / E-64 · 仓库代码锚点（freegraph 侧现状 · 只读核对）
    def _e60() -> bool:
        src = _repo_text("src/freegraph/_stategraph.py")
        return "_node_cache = _InProcessNodeCache()" in src and (
            "node_cache=self._node_cache" in src
        )

    _probe("E-60", _e60)

    def _e62() -> bool:
        src = _repo_text("src/freegraph/_stategraph.py")
        return "does not carry the parameter(s)" in src

    _probe("E-62", _e62)

    def _e64() -> bool:
        lines = _repo_text(
            "specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt"
        ).splitlines()
        compile_line = next(
            (ln for ln in lines if "[method] compile(" in ln), ""
        )
        return "transformers: Any" in compile_line

    _probe("E-64", _e64)


class _capture_logs:
    """上下文管理器：捕获根 logger 上的 ``logging`` 记录。"""

    def __init__(self) -> None:
        self.records: list[str] = []
        self._handler: logging.Handler | None = None

    def __enter__(self) -> list[str]:
        records = self.records

        class _Handler(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                records.append(record.getMessage())

        self._handler = _Handler()
        logging.getLogger().addHandler(self._handler)
        return records

    def __exit__(self, *exc: Any) -> None:
        if self._handler is not None:
            logging.getLogger().removeHandler(self._handler)


if __name__ == "__main__":
    raise SystemExit(main())
