# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B7F2 增量（2026-12-13/14）· 注入面生效差分场景组（T060 · D-01…D-05）。

覆盖：``specs/b7f2-compile/spec.md`` 增量节 FR-026 / SC-017（checkpointer=bool
运行期语义）与 plan 增量节 DD-19 / DD-25。

**编号纪律**：文件内**局部编号** ``D-01…D-08``（B31F1 / B33F1 先例 · DD-25）；
跨文档引用一律带限定词「**B7F2 注入差分 D-0x**」。⚠️ 全局 ``D-72`` 已占用
（B6F1 空图 · ``parity_probe.py:4498``）⇒ 不取四位前缀段。

**上游缺席 ⇒ 整文件 skip**（B5F2 纪律 · 模块级 ``pytest.importorskip``）；
CI 钉 ``langgraph==1.2.11`` 真跑。

判词登记（docstring · v1.12.0 三态一致）：

* **D-01** ``checkpointer=False`` ⇒ 两侧同「无 saver」（同 thread 两次运行不累积）：**SAME**；
* **D-02** ``checkpointer=True`` 根图 ⇒ 两侧同 ``RuntimeError`` 且文案**逐字**
  （``checkpointer=True cannot be used for root graphs.`` · 上游 ``main.py:2583-2584``）：**SAME**；
* **D-03** ``compile(None)`` + config 覆盖键 ``__pregel_checkpointer`` ⇒ 两侧同用覆盖
  saver（checkpoint 落盘）：**SAME**。⚠️ 附注（E-56b · 2026-12-14 探针实测）：上游
  ``True`` + 覆盖会进入 ``stream()`` 的**子图设置路径**（``main.py:2807-2809``）⇒ 裸
  config 触发 ``KeyError('checkpoint_ns')``；freegraph v1 **无子图**（B27F1）⇒ 不复制
  该路径（``True`` + 覆盖 ⇒ 采用覆盖值 · 单测
  ``test_compile_injection_activation.py::test_true_with_config_override_uses_override_saver``
  钉死 · owner B27F1）—— 该分叉**不在本差分比对**（比对基线 = ``compile(None)``）；
* **D-04** ``checkpointer=False`` + config 覆盖 ⇒ 两侧同「仍无 saver」（**False 最优先**
  怪癖 · 上游 ``_defaults`` 顺序逐字 · E-56c）：**SAME**；
* **D-05** 状态读取入口（``get_state``）的 bool 口径（R-20）：``False`` ⇒ 两侧同
  ``ValueError``（**SAME** · freegraph 消息更点名）；``True`` ⇒ 上游
  ``KeyError('checkpoint_ns')``（子图路径）vs freegraph ``ValueError``（``require_saver``
  显式失败）⇒ **DIFF**（note：``True`` 的完整语义 = 子图继承旗标 · freegraph v1 无子图
  · owner B27F1 · 判据按两侧各自注册口径钉死）；
* **D-06**（T063）``compile(cache=<后端实例>)`` + ``cache_policy`` 节点 ⇒ 重复输入
  命中（node runs 两侧同 = 2：1 命中 + 1 新输入）：**SAME**（可观察行为级 · 上游
  ``InMemoryCache`` serde 存储 vs freegraph 引用存储 = **结构差异**（E-63 · B29F1
  KR-5 已登记）⇒ 只比 runs，不比存储形态）；
* **D-07**（T063）``compile()`` 无 cache + ``cache_policy`` 节点 ⇒ 上游 runs=2
  （无后端 ⇒ 不缓存 · E-59b）vs freegraph runs=1（缺省进程内后端 ⇒ 命中 · **B29F1
  X-02 已登记**）⇒ **DIFF**（note：只注记引用 · **不重复登记**偏离）；
* **D-08**（T067）``transformers`` **持有面**：两侧 compile 后均可读回注入项
  （freegraph ``compiled.transformers`` · 上游 ``compiled.stream_transformers``）
  ⇒ **SAME**（持有行为级）。附注两条：① **X-12 命名差异**（freegraph 沿用 compile
  关键字名 ``transformers`` · 上游产物属性名 ``stream_transformers``）；② **形态
  差异**：上游归一为**元组**（``main.py:831-833`` ``tuple(stream_transformers or
  ())``）vs freegraph **身份保留**原对象（B7F2 裁定 3 持面口径）—— 只注记，
  消费面（``stream_events`` v3 StreamMux）owner = B8F2 / B30F1（DD-23 · E-61）。
"""

from __future__ import annotations

from typing import Any, TypedDict

import pytest

# ── 上游侧（缺席 ⇒ 整文件 skip）──
pytest.importorskip("langgraph.graph")
pytest.importorskip("langgraph.checkpoint.memory")

from langgraph.checkpoint.memory import InMemorySaver as UpInMemorySaver  # noqa: E402
from langgraph.graph import END as UP_END  # noqa: E402
from langgraph.graph import START as UP_START  # noqa: E402
from langgraph.graph import StateGraph as UPStateGraph  # noqa: E402

# ── freegraph 侧 ──
from freegraph.graph import END as FG_END  # noqa: E402
from freegraph.graph import START as FG_START  # noqa: E402
from freegraph.graph import StateGraph as FGStateGraph  # noqa: E402
from freegraph.persistence import MemorySaver as FgMemorySaver  # noqa: E402
from freegraph.runtime._recursion import resolve_config as fg_resolve_config  # noqa: E402

#: 上游 config 覆盖键字面值（research E-57 · ``langgraph/_internal/_constants.py:39``）。
_CHECKPOINTER_KEY = "__pregel_checkpointer"

#: D-02 的逐字文案（上游 ``main.py:2584``）。
_ROOT_GRAPH_MESSAGE = "checkpointer=True cannot be used for root graphs."


class _State(TypedDict):
    """两侧共享 schema（freegraph ``parse_state_schema`` 需 TypedDict）。"""

    count: int


def _bump(state: _State) -> dict[str, Any]:
    return {"count": state.get("count", 0) + 1}


def _fg_graph() -> Any:
    graph = FGStateGraph(_State)
    graph.add_node("a", _bump)
    graph.add_edge(FG_START, "a")
    graph.add_edge("a", FG_END)
    return graph


def _up_graph() -> Any:
    graph = UPStateGraph(_State)
    graph.add_node("a", _bump)
    graph.add_edge(UP_START, "a")
    graph.add_edge("a", UP_END)
    return graph


# ────────────────────────────────────────────────────────────────────────────
# D-01 checkpointer=False ⇒ 两侧同「无 saver」
# ────────────────────────────────────────────────────────────────────────────


def _d01_probe(compiled: Any) -> dict[str, Any]:
    config = {"configurable": {"thread_id": "d01"}}
    first = compiled.invoke({"count": 0}, config)
    second = compiled.invoke({"count": 0}, config)
    return {"first": first["count"], "second": second["count"]}


def test_d01_false_means_no_saver() -> None:
    """D-01：``False`` ⇒ 同 thread 两次运行都不累积（无 checkpoint 续跑）。SAME。"""
    fg = _d01_probe(_fg_graph().compile(checkpointer=False))
    up = _d01_probe(_up_graph().compile(checkpointer=False))
    assert fg == up == {"first": 1, "second": 1}


# ────────────────────────────────────────────────────────────────────────────
# D-02 checkpointer=True 根图 ⇒ 两侧同 RuntimeError（文案逐字）
# ────────────────────────────────────────────────────────────────────────────


def _d02_probe(compiled: Any) -> tuple[str, str]:
    try:
        compiled.invoke({"count": 0})
    except RuntimeError as exc:
        return ("RuntimeError", str(exc))
    return ("NO_RAISE", "")


def test_d02_true_root_graph_runtime_error() -> None:
    """D-02：根图 ``True`` ⇒ 两侧同 ``RuntimeError`` 且文案逐字。SAME。"""
    fg = _d02_probe(_fg_graph().compile(checkpointer=True))
    up = _d02_probe(_up_graph().compile(checkpointer=True))
    assert fg == up == ("RuntimeError", _ROOT_GRAPH_MESSAGE)


# ────────────────────────────────────────────────────────────────────────────
# D-03 compile(None) + config 覆盖 ⇒ 两侧同用覆盖 saver（E-56b 附注见 docstring）
# ────────────────────────────────────────────────────────────────────────────


def _d03_probe(compiled: Any, saver: Any, resolve: Any) -> dict[str, Any]:
    config = {"configurable": {"thread_id": "d03", _CHECKPOINTER_KEY: saver}}
    result = compiled.invoke({"count": 0}, config)
    checkpoint = resolve(saver, config)
    return {"count": result["count"], "checkpoint": checkpoint}


def test_d03_config_override_uses_saver() -> None:
    """D-03：``compile(None)`` + 覆盖键 ⇒ 覆盖 saver 生效（checkpoint 落盘）。SAME。"""
    fg_saver = FgMemorySaver()
    fg = _d03_probe(
        _fg_graph().compile(),
        fg_saver,
        lambda s, c: s.get_tuple(fg_resolve_config(c)) is not None,
    )
    up_saver = UpInMemorySaver()
    up = _d03_probe(
        _up_graph().compile(),
        up_saver,
        lambda s, c: s.get_tuple(c) is not None,
    )
    assert fg == up == {"count": 1, "checkpoint": True}


# ────────────────────────────────────────────────────────────────────────────
# D-04 False 最优先怪癖：False + 覆盖 ⇒ 两侧同「仍无 saver」
# ────────────────────────────────────────────────────────────────────────────


def test_d04_false_beats_config_override() -> None:
    """D-04：``False`` 压过 config 覆盖（上游 ``_defaults`` 顺序逐字）。SAME。"""
    fg_saver = FgMemorySaver()
    fg = _d03_probe(
        _fg_graph().compile(checkpointer=False),
        fg_saver,
        lambda s, c: s.get_tuple(fg_resolve_config(c)) is not None,
    )
    up_saver = UpInMemorySaver()
    up = _d03_probe(
        _up_graph().compile(checkpointer=False),
        up_saver,
        lambda s, c: s.get_tuple(c) is not None,
    )
    assert fg == up == {"count": 1, "checkpoint": False}


# ────────────────────────────────────────────────────────────────────────────
# D-05 状态读取入口的 bool 口径（R-20 · False=SAME / True=DIFF 注记）
# ────────────────────────────────────────────────────────────────────────────


def _d05_probe_get_state(compiled: Any) -> str:
    try:
        compiled.get_state({"configurable": {"thread_id": "d05"}})
    except Exception as exc:  # noqa: BLE001 - 差分只登记异常类型名
        return type(exc).__name__
    return "NO_RAISE"


def test_d05_state_read_bool_verdicts() -> None:
    """D-05：``get_state`` 的 bool 口径按**两侧各自注册判词**钉死。

    ``False`` ⇒ 两侧同 ``ValueError``（SAME）；``True`` ⇒ 上游
    ``KeyError``（子图路径 · E-56b 同源）vs freegraph ``ValueError``（DIFF · note ·
    owner B27F1）。
    """
    fg_false = _d05_probe_get_state(_fg_graph().compile(checkpointer=False))
    up_false = _d05_probe_get_state(_up_graph().compile(checkpointer=False))
    assert (fg_false, up_false) == ("ValueError", "ValueError")  # SAME

    fg_true = _d05_probe_get_state(_fg_graph().compile(checkpointer=True))
    up_true = _d05_probe_get_state(_up_graph().compile(checkpointer=True))
    assert fg_true == "ValueError"  # freegraph：require_saver 显式失败
    assert up_true == "KeyError"  # 上游：子图设置路径（DIFF · note · owner B27F1）


# ────────────────────────────────────────────────────────────────────────────
# D-06 / D-07 cache 注入与缺省口径（T063 · E-59 / E-63）
# ────────────────────────────────────────────────────────────────────────────


def _fg_cache_graph(counter: dict[str, int]) -> Any:
    from freegraph.contracts import CachePolicy as FgCachePolicy

    def node(state: _State) -> dict[str, Any]:
        counter["n"] = counter.get("n", 0) + 1
        return {"count": state.get("count", 0) + 1}

    graph = FGStateGraph(_State)
    graph.add_node("a", node, cache_policy=FgCachePolicy())
    graph.add_edge(FG_START, "a")
    graph.add_edge("a", FG_END)
    return graph


def _up_cache_graph(counter: dict[str, int]) -> Any:
    from langgraph.types import CachePolicy as UpCachePolicy

    def node(state: _State) -> dict[str, Any]:
        counter["n"] = counter.get("n", 0) + 1
        return {"count": state.get("count", 0) + 1}

    graph = UPStateGraph(_State)
    graph.add_node("a", node, cache_policy=UpCachePolicy())
    graph.add_edge(UP_START, "a")
    graph.add_edge("a", UP_END)
    return graph


def test_d06_injected_cache_backend_hit_parity() -> None:
    """D-06：注入缓存后端 ⇒ 重复输入命中（runs 两侧同）。SAME（行为级）。"""
    from freegraph.runtime._node_cache import _InProcessNodeCache
    from langgraph.cache.memory import InMemoryCache as UpInMemoryCache

    fg_counter: dict[str, int] = {}
    fg = _fg_cache_graph(fg_counter).compile(cache=_InProcessNodeCache())
    fg.invoke({"count": 0})
    fg.invoke({"count": 0})  # 命中注入后端
    fg.invoke({"count": 7})  # 新输入 ⇒ 执行
    assert fg_counter["n"] == 2

    up_counter: dict[str, int] = {}
    up = _up_cache_graph(up_counter).compile(cache=UpInMemoryCache())
    up.invoke({"count": 0})
    up.invoke({"count": 0})  # 命中（serde 存储 · 形态差异不比）
    up.invoke({"count": 7})
    assert up_counter["n"] == 2

    assert {"fg": fg_counter["n"], "up": up_counter["n"]} == {
        "fg": 2,
        "up": 2,
    }


def test_d07_default_backend_verdicts() -> None:
    """D-07：``compile()`` 无 cache ⇒ 上游不缓存（runs=2）vs freegraph 缺省命中
    （runs=1 · B29F1 X-02 已登记）⇒ DIFF · 只注记引用 · 不重复登记。"""
    fg_counter: dict[str, int] = {}
    fg_compiled = _fg_cache_graph(fg_counter).compile()
    fg_compiled.invoke({"count": 0})
    fg_compiled.invoke({"count": 0})
    assert fg_counter["n"] == 1  # freegraph：缺省进程内后端 ⇒ 命中（X-02）

    up_counter: dict[str, int] = {}
    up_compiled = _up_cache_graph(up_counter).compile()
    up_compiled.invoke({"count": 0})
    up_compiled.invoke({"count": 0})
    assert up_counter["n"] == 2  # 上游：无后端 ⇒ 不缓存（E-59b）

    # DIFF 判词钉死（note 见模块 docstring · owner 登记 = B29F1 X-02）
    assert (fg_counter["n"], up_counter["n"]) == (1, 2)


# ────────────────────────────────────────────────────────────────────────────
# D-08 transformers 持有面（T067 · E-61 · X-12 注记）
# ────────────────────────────────────────────────────────────────────────────


def _d08_placeholder(scope: Any = None) -> Any:
    """占位 transformer（持有面不实例化 · 消费属 B8F2 / B30F1）。"""
    return None


def test_d08_transformers_hold_surface_parity() -> None:
    """D-08：``transformers`` 持有面两侧可读回。SAME（X-12 命名 + 形态差异注记）。"""
    fg_sentinel = [_d08_placeholder]
    fg_compiled = _fg_graph().compile(transformers=fg_sentinel)
    fg_held = fg_compiled.transformers is fg_sentinel  # freegraph：身份保留

    up_sentinel = [_d08_placeholder]
    up_compiled = _up_graph().compile(transformers=up_sentinel)
    up_held = up_compiled.stream_transformers == tuple(up_sentinel)  # 上游：元组归一

    assert fg_held is True
    assert up_held is True
    # X-12 命名差异（注记）：freegraph 用 ``transformers``（compile 关键字同名）；
    # 上游产物属性名 = ``stream_transformers``。消费面 owner = B8F2 / B30F1。
    assert hasattr(fg_compiled, "transformers")
    assert not hasattr(fg_compiled, "stream_transformers")
    assert hasattr(up_compiled, "stream_transformers")
