#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""B7F2 · ``compile()`` → ``CompiledGraph`` 一键验收。

    .venv/bin/python harness/verification/B7F2/acceptance.py

退出码：``0`` = PASS · ``1`` = FAIL · ``2`` = 环境未就绪。
A1–B4 段验收**编译期**判据（不执行节点）；**C1 段（2026-12-13/14 增量）**验收
注入面生效判据（FR-026…FR-032 · SC-017…SC-022 · **含运行期断言**：checkpointer
bool 语义 / cache 注入命中 / transformers 持有面 / 零依赖红线）。
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path
from typing import Any, TypedDict

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "src"))

try:
    from freegraph.graph import END, START, StateGraph
    from freegraph.runtime import GraphSpec, InvalidSchemaError
except ImportError as exc:  # pragma: no cover - 环境未就绪路径
    print(f"[环境未就绪] 无法导入 freegraph：{exc}")
    raise SystemExit(2) from exc

_FAILURES: list[str] = []
_CHECKS = 0

CAPABILITY_METHODS = (
    "invoke",
    "stream",
    "get_graph",
    "get_state",
    "get_state_history",
    "update_state",
)


def check(condition: Any, label: str) -> bool:
    global _CHECKS
    _CHECKS += 1
    if condition:
        print(f"[PASS] {label}")
        return True
    print(f"[FAIL] {label}")
    _FAILURES.append(label)
    return False


class State(TypedDict):
    count: int


def node(state: dict[str, Any]) -> dict[str, Any]:
    return {}


def router(state: dict[str, Any]) -> str:
    return "b"


def minimal_builder() -> StateGraph:
    graph = StateGraph(State)
    graph.add_node("a", node)
    graph.add_node("b", node)
    graph.add_edge(START, "a")
    graph.add_edge("a", "b")
    graph.add_edge("b", END)
    return graph


def compile_error(builder: StateGraph, *, field: str, value: Any) -> BaseException | None:
    try:
        builder.compile(**{field: value})
    except BaseException as exc:  # noqa: BLE001 - 验收只关心失败信号
        return exc
    return None


def _capture_warnings(call: Any) -> tuple[Any, list[warnings.WarningMessage]]:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        value = call()
    return value, caught


def a1_capability_surface() -> None:
    print("\n[A1 · 能力面]")
    compiled = minimal_builder().compile()
    check(compiled is not None, "A1 compile() 无参可调用")
    for name in CAPABILITY_METHODS:
        check(hasattr(compiled, name), f"A1 产物具备 {name}()")


def a2_a3_injections() -> None:
    print("\n[A2/A3 · 注入项]")
    try:
        minimal_builder().compile(checkpointer=None, store=None)
        check(True, "A2 compile(checkpointer=None, store=None) 被接受")
    except TypeError as exc:
        check(False, f"A2 compile(checkpointer=None, store=None) 被接受：{exc}")

    # ⚠️ **2026-12-14 修复（T069 · 拆分而不删 · 判据不弱于原判据）**：
    # 原断言「checkpointer=<任意对象> 被接受 + 身份保留」已被 **B14F1** 翻转为
    # `TypeError`（D-4 · X-4 消解 · 差分 D-77 新判据 · 更强）；原断言「store ⇒
    # 恰好 1 条 warning」已被 **B31F1** 翻转为「**0 warning + 真实生效**」
    # （X-02 · 更强判据 · 宪法 v1.14.0）。历史文字见 git 历史与
    # `specs/b7f2-compile/spec.md` 裁定 7 / 裁定 14 的历史注记。
    err = compile_error(minimal_builder(), field="checkpointer", value=object())
    check(
        isinstance(err, TypeError),
        "A3 checkpointer=<非法对象> ⇒ TypeError（B14F1 D-4 · 原判据已翻转）",
    )

    from freegraph.persistence import MemorySaver

    saver = MemorySaver()
    sentinel_store = object()
    compiled, caught = _capture_warnings(
        lambda: minimal_builder().compile(checkpointer=saver, store=sentinel_store)
    )
    check(compiled.checkpointer is saver, "A3 checkpointer 身份保留（合法实例）")
    check(compiled.store is sentinel_store, "A3 store 身份保留")
    check(
        len(caught) == 0,
        "A3 store 非 None ⇒ 0 条 warning（B31F1 X-02 翻转 · 原判据「恰好 1 条」已过期）",
    )
    _, caught_none = _capture_warnings(lambda: minimal_builder().compile(store=None))
    check(len(caught_none) == 0, "A3 store=None ⇒ 0 条 warning")


def b1_core_errors() -> None:
    print("\n[B1 · 3 类核心错误]")
    try:
        StateGraph(dict).compile()
    except InvalidSchemaError:
        check(True, "B1 非法 schema ⇒ InvalidSchemaError")
    else:
        check(False, "B1 非法 schema ⇒ InvalidSchemaError")

    graph = minimal_builder()
    graph.add_edge("a", "missing")
    try:
        graph.compile()
    except ValueError as raised:
        check("missing" in str(raised), "B1 未知静态边目标 ⇒ ValueError 点名")
    else:
        check(False, "B1 未知静态边目标 ⇒ ValueError 点名")

    graph = minimal_builder()
    graph.add_conditional_edges("nope", router, ["a"])
    try:
        graph.compile()
    except ValueError as raised:
        check("nope" in str(raised), "B1 未知条件边源 ⇒ ValueError 点名")
    else:
        check(False, "B1 未知条件边源 ⇒ ValueError 点名")

    graph = minimal_builder()
    graph.add_conditional_edges("a", router, {"x": "missing"})
    try:
        graph.compile()
    except ValueError as raised:
        check("missing" in str(raised), "B1 未知 path_map 目标 ⇒ ValueError 点名")
    else:
        check(False, "B1 未知 path_map 目标 ⇒ ValueError 点名")


def b2_static_interrupts() -> None:
    print("\n[B2 · 静态断点 6 形态]")
    compiled = minimal_builder().compile(interrupt_before=None)
    check(compiled.interrupt_before_nodes == (), "B2 None ⇒ ()")

    compiled = minimal_builder().compile(interrupt_before="*")
    check(compiled.interrupt_before_nodes == ("a", "b"), "B2 裸 * ⇒ 全部可执行节点")

    compiled = minimal_builder().compile(interrupt_before=["b", "a", "b"])
    check(compiled.interrupt_before_nodes == ("b", "a"), "B2 list ⇒ 保序去重")

    exc = compile_error(minimal_builder(), field="interrupt_before", value=("a",))
    check(isinstance(exc, TypeError), "B2 元组 ⇒ TypeError")

    exc = compile_error(minimal_builder(), field="interrupt_before", value="a")
    check(isinstance(exc, TypeError), "B2 裸非 * 字符串 ⇒ TypeError")

    exc = compile_error(minimal_builder(), field="interrupt_before", value=["nope"])
    check(
        isinstance(exc, ValueError) and "nope" in str(exc),
        "B2 未知节点 ⇒ ValueError 点名",
    )


def b3_end_filtering_and_v16() -> None:
    print("\n[B3 · END 过滤 / V-16 / 保留名]")
    compiled = minimal_builder().compile()
    check("b" not in compiled._spec.edges, "B3 单源 END 目标被整体移除")

    graph = minimal_builder()
    graph.add_edge(["a", "b"], END)
    try:
        graph.compile()
    except ValueError as raised:
        check("V-16" in str(raised), "B3 多源 END ⇒ V-16 ValueError")
    else:
        check(False, "B3 多源 END ⇒ V-16 ValueError")

    graph = StateGraph(State)
    graph.add_node("__parent__", node)
    graph.add_edge(START, "__parent__")
    graph.add_edge("__parent__", END)
    try:
        graph.compile()
    except ValueError as raised:
        check("__parent__" in str(raised), "B3 __parent__ ⇒ ValueError")
    else:
        check(False, "B3 __parent__ ⇒ ValueError")


def b4_snapshot_and_fields() -> None:
    print("\n[B4 · 快照 / 冻结字段 / 零调用]")
    graph = minimal_builder()
    first = graph.compile()
    second = graph.compile()
    check(first is not second, "B4 两次 compile 返回不同对象")
    before = list(first._spec.nodes)
    graph.add_node("late", node)
    check(list(first._spec.nodes) == before, "B4 编译后改图不影响已编译产物")
    check(isinstance(first._spec, GraphSpec), "B4 私有字段 _spec 是 GraphSpec")
    check(hasattr(first._builder_spec, "node_records"), "B4 私有字段 _builder_spec 完整")
    check(isinstance(first._conditional_edges, dict), "B4 私有字段 _conditional_edges 存在")
    # ⚠️ **2026-12-14 修复（T069 · 拆分而不删）**：12 → **13** 键 —— B29F1 增量
    # 加性新增 `_node_cache`（N-12 · 发起者 2026-12-12 拍板 · 测试级快照加性更新）；
    # 本增量（B7F2 注入面生效）**零新增实例键**（DD-21 两级回落为派生式）。
    check(
        set(vars(first))
        == {
            "_spec",
            "_builder_spec",
            "_conditional_edges",
            "_tracer",
            "_node_cache",
            "checkpointer",
            "store",
            "cache",
            "debug",
            "name",
            "transformers",
            "interrupt_before_nodes",
            "interrupt_after_nodes",
        },
        "B4 vars(compiled) 恰 13 键（B29F1 · 本增量零新增）",
    )

    counter: dict[str, int] = {}

    def counting_node(state: dict[str, Any]) -> dict[str, Any]:
        counter["node"] = counter.get("node", 0) + 1
        return {}

    graph = StateGraph(State)
    graph.add_node("n", counting_node)
    graph.add_edge(START, "n")
    graph.add_edge("n", END)
    graph.compile()
    check(counter == {}, "B4 编译期零用户函数调用")


class _CountingSaver:
    """记录 ``put`` 调用次数的合法鸭子 saver（C1 覆盖怪癖判定用 · 13 方法桩）。"""

    def __init__(self) -> None:
        self.puts = 0

    def get_tuple(self, config: Any) -> Any:
        return None

    def list(self, config: Any, *args: Any, **kwargs: Any) -> Any:
        return iter(())

    def put(self, config: Any, *args: Any, **kwargs: Any) -> Any:
        self.puts += 1
        return None

    def put_writes(self, config: Any, *args: Any, **kwargs: Any) -> Any:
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


class _StubCacheBackend:
    """``compile(cache=)`` 结构化契约桩（get / set / clear · 对位 ``BaseCache`` 同步面）。"""

    def __init__(self) -> None:
        self.gets = 0
        self.sets = 0
        self._store: dict[Any, Any] = {}

    def get(self, keys: Any) -> dict[Any, Any]:
        self.gets += 1
        return {k: self._store[k] for k in keys if k in self._store}

    def set(self, pairs: Any) -> None:
        self.sets += 1
        for k, (value, _ttl) in pairs.items():
            self._store[k] = value

    def clear(self, namespaces: Any = None) -> None:
        self._store.clear()


def _counting_cache_graph() -> tuple[Any, dict[str, int]]:
    """带 ``cache_policy`` 的计数节点图（缓存命中 ⇒ 节点不再执行）。"""
    from freegraph.contracts import CachePolicy

    runs = {"n": 0}

    def counting_node(state: dict[str, Any]) -> dict[str, Any]:
        runs["n"] += 1
        return {"count": state.get("count", 0) + 1}

    graph = StateGraph(State)
    graph.add_node("a", counting_node, cache_policy=CachePolicy())
    graph.add_edge(START, "a")
    graph.add_edge("a", END)
    return graph, runs


def c1_injection_activation() -> None:
    """C1 · 注入面生效增量验收（2026-12-13/14 · FR-026…FR-032 · SC-017…SC-022）。"""
    print("\n[C1 · 注入面生效（增量）]")

    # ── checkpointer=bool（FR-026 · SC-017）──
    compiled_true = minimal_builder().compile(checkpointer=True)
    check(compiled_true.checkpointer is True, "C1 checkpointer=True 被记录")

    def _bump_graph() -> StateGraph:
        """累积节点图（若 checkpoint 生效，第二次同 thread 运行会续跑 ⇒ count=2）。"""

        def bump(state: dict[str, Any]) -> dict[str, Any]:
            return {"count": state.get("count", 0) + 1}

        graph = StateGraph(State)
        graph.add_node("a", bump)
        graph.add_edge(START, "a")
        graph.add_edge("a", END)
        return graph

    compiled_false = _bump_graph().compile(checkpointer=False)
    check(compiled_false.checkpointer is False, "C1 checkpointer=False 被记录")

    try:
        minimal_builder().compile(checkpointer=True).invoke({"count": 0})
    except RuntimeError as raised:
        check(
            str(raised) == "checkpointer=True cannot be used for root graphs.",
            "C1 根图 True ⇒ RuntimeError 文案逐字（E-56a）",
        )
    else:
        check(False, "C1 根图 True ⇒ RuntimeError 文案逐字（E-56a）")

    first = compiled_false.invoke({"count": 0}, {"configurable": {"thread_id": "c1"}})
    second = compiled_false.invoke({"count": 0}, {"configurable": {"thread_id": "c1"}})
    check(
        first["count"] == 1 and second["count"] == 1,
        "C1 False ⇒ 无 saver（同 thread 不累积；累积 ⇒ 2 = checkpoint 生效）",
    )

    # 顺序怪癖：False 最优先 > config 覆盖 > True raise（E-56c/e）
    counting_off = _CountingSaver()
    compiled_false.invoke(
        {"count": 0},
        {"configurable": {"thread_id": "c1f", "__pregel_checkpointer": counting_off}},
    )
    check(counting_off.puts == 0, "C1 怪癖：False 压过 config 覆盖")
    counting_on = _CountingSaver()
    minimal_builder().compile(checkpointer=True).invoke(
        {"count": 0},
        {"configurable": {"thread_id": "c1t", "__pregel_checkpointer": counting_on}},
    )
    check(counting_on.puts > 0, "C1 config 覆盖生效（True 不 raise · DD-19）")

    try:
        list(minimal_builder().compile(checkpointer=True).stream({"count": 0}))
    except RuntimeError:
        check(True, "C1 stream True ⇒ 迭代时 RuntimeError")
    else:
        check(False, "C1 stream True ⇒ 迭代时 RuntimeError")

    # ── cache= 注入（FR-027 · SC-018）──
    graph_injected, runs_injected = _counting_cache_graph()
    backend = _StubCacheBackend()
    compiled_cache = graph_injected.compile(cache=backend)
    compiled_cache.invoke({"count": 0})
    compiled_cache.invoke({"count": 0})
    check(
        runs_injected["n"] == 1 and backend.sets >= 1,
        "C1 注入后端命中（第二次不执行 · 注入优先）",
    )

    graph_default, runs_default = _counting_cache_graph()
    compiled_default = graph_default.compile()
    compiled_default.invoke({"count": 0})
    compiled_default.invoke({"count": 0})
    check(
        runs_default["n"] == 1 and compiled_default.cache is None,
        "C1 cache=None ⇒ 缺省后端行为不变（X-02 保持）",
    )

    # ── transformers 持有面（FR-029 · SC-019 · DD-23）──
    sentinel = [lambda scope=None: None]
    compiled_t = minimal_builder().compile(transformers=sentinel)
    check(compiled_t.transformers is sentinel, "C1 transformers 身份保留（X-12）")
    try:
        compiled_t.stream_events({"count": 0}, transformers=[lambda scope=None: None])
    except TypeError:
        check(True, "C1 stream_events 仍拒绝 transformers kwarg（E-62 现状 · owner B8F2）")
    else:
        check(False, "C1 stream_events 仍拒绝 transformers kwarg（E-62 现状）")

    # ── allowlist 对位冒烟（DD-20 · E-58）──
    from freegraph.persistence import MemorySaver

    check(
        MemorySaver().with_allowlist(()) is not None,
        "C1 with_allowlist 冒烟（空清单早退 · allowlist 对位面在 B14F1）",
    )

    # ── 零依赖红线（FR-028 · SC-021 · 宪法 v1.7.0 / v1.17.0）──
    import tomllib

    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    check(
        data["project"].get("dependencies", []) == [],
        "C1 dependencies = [] 不变（缺组件不 pip）",
    )


def main() -> int:
    print("══ B7F2 · compile() → CompiledGraph 一键验收 ══")
    print(f"Python {sys.version.split()[0]}")
    a1_capability_surface()
    a2_a3_injections()
    b1_core_errors()
    b2_static_interrupts()
    b3_end_filtering_and_v16()
    b4_snapshot_and_fields()
    c1_injection_activation()
    print(f"\n共 {_CHECKS} 项断言 · 失败 {len(_FAILURES)} 项")
    if _FAILURES:
        for label in _FAILURES:
            print(f"  ✘ {label}")
        return 1
    print("结论：PASS（B7F2 编译期判据 + C1 注入面生效增量判据全部满足）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
