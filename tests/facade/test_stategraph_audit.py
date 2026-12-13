# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B6F1 增量审计轮（2026-12-13）· spec 增量节 §2 取证点 B1…B9 测试化（tasks T068 / IF-7b）。

对应判据：``specs/b6f1-stategraph-builder/spec.md`` 增量节 §2（签名级 + 行为级双轨 ·
``langgraph 1.2.11`` 行号本轮重核实）· FR-022…FR-027 验收锚点 · 裁定 12…16。

**性质**：本文件的测试是**已交付行为的追溯性冻结判据**（接力交付 B29F1 / B28F1 / P4 的
判据锚点补登 · 零新实现）。上游缺席 ⇒ 上游对比类测试 skip（沿用仓库既有纪律）。
散文对照：``harness/docs/oss/python/langgraph/graph-api.md`` ·
``fault-tolerance.md:468-481,553-562``（``set_node_defaults`` 矩阵四行）。
"""

from __future__ import annotations

import inspect
import warnings
from typing import Any, TypedDict

import pytest

from freegraph.contracts.types import (
    CachePolicy,
    DeprecatedNodeKwargWarning,
    RetryPolicy,
    TimeoutPolicy,
    TracePolicy,
)
from freegraph.graph import END, START, StateGraph

# 10 个公开方法（spec 增量 §0 · 差集空集实测 2026-12-13）
TEN_PUBLIC_METHODS = frozenset(
    {
        "add_conditional_edges",
        "add_edge",
        "add_node",
        "add_sequence",
        "compile",
        "set_conditional_entry_point",
        "set_entry_point",
        "set_finish_point",
        "set_node_defaults",
        "validate",
    }
)


class State(TypedDict):
    count: int


def node_a(state: State) -> dict[str, Any]:
    return {"count": 1}


def node_b(state: State) -> dict[str, Any]:
    return {"count": 2}


def router(state: State) -> str:
    return "node_a"


class _HasNameOnly:
    """只有 ``.name``、无 ``__name__`` 的 callable（D-70 / E-21 形态）。"""

    name = "should_not_be_used"

    def __call__(self, state: State) -> dict[str, Any]:
        return {"count": 0}


def _public_callables(cls: type) -> set[str]:
    """公开可调用成员名（下划线前缀与不可调用属性除外）。"""
    return {
        name
        for name, value in inspect.getmembers(cls)
        if not name.startswith("_") and callable(value)
    }


def _minimal_graph() -> StateGraph:
    """START → a → END 的最小有效图（validate 可过）。"""
    g = StateGraph(State)
    g.add_node("a", node_a)
    g.add_edge(START, "a")
    g.add_edge("a", END)
    return g


# ── §2.1 构造参数（四参数 · 签名级）────────────────────────────────────


def test_constructor_signature_four_params() -> None:
    """§2.1：构造签名 = state_schema / context_schema / * input_schema / output_schema。"""
    params = inspect.signature(StateGraph.__init__).parameters
    names = [name for name in params if name != "self"]
    assert names[0] == "state_schema"
    assert names[1] == "context_schema"
    assert params["input_schema"].kind is inspect.Parameter.KEYWORD_ONLY
    assert params["output_schema"].kind is inspect.Parameter.KEYWORD_ONLY


def test_constructor_forms_and_config_schema_rejected() -> None:
    """§2.1 / N-02：四参数形态接受；第三位置参数与 config_schema= ⇒ TypeError。"""
    StateGraph(State)  # 单位置参数
    StateGraph(State, None)  # context_schema 第二位置参数（B8F3 FR-025 激活）
    StateGraph(State, input_schema=State, output_schema=State)  # 关键字形态
    with pytest.raises(TypeError):
        StateGraph(State, None, State)  # 第三个位置参数（FR-001 ②）
    with pytest.raises(TypeError):
        StateGraph(State, config_schema=State)  # N-02 · B8F3 FR-025 不接


# ── §2.2 公开方法面（10 方法 · 差集空集回归守卫）──────────────────────


def test_public_method_surface_matches_upstream() -> None:
    """N-01：freegraph 与上游 StateGraph 公开方法面差集 = 空集（双向 · 回归守卫）。"""
    pytest.importorskip("langgraph")
    from langgraph.graph import StateGraph as UpstreamStateGraph

    ours = _public_callables(StateGraph)
    theirs = _public_callables(UpstreamStateGraph)
    assert ours - theirs == set(), f"freegraph 多出: {ours - theirs}"
    assert theirs - ours == set(), f"上游多出: {theirs - ours}"
    assert ours == TEN_PUBLIC_METHODS


def test_ten_methods_present() -> None:
    """§2.2：10 个公开方法全部存在且可调用（无需上游）。"""
    surface = _public_callables(StateGraph)
    assert TEN_PUBLIC_METHODS <= surface


# ── B1 · compile() 关键字面 ────────────────────────────────────────────


def test_compile_keyword_surface() -> None:
    """B1 / N-06：checkpointer 可位置 + 上游七关键字 keyword-only；tracer = freegraph additive。"""
    ours = inspect.signature(StateGraph.compile).parameters
    names = [name for name in ours if name != "self"]
    assert names[0] == "checkpointer"
    expected = {"checkpointer", "cache", "store", "interrupt_before", "interrupt_after", "debug", "name", "transformers"}
    assert expected <= set(names)
    assert set(names) - expected == {"tracer"}, "tracer 是已登记的 freegraph additive（N-06）"
    for kw in ("cache", "store", "interrupt_before", "interrupt_after", "debug", "name", "transformers"):
        assert ours[kw].kind is inspect.Parameter.KEYWORD_ONLY

    pytest.importorskip("langgraph")
    from langgraph.graph import StateGraph as UpstreamStateGraph

    theirs = inspect.signature(UpstreamStateGraph.compile).parameters
    their_names = [name for name in theirs if name != "self"]
    assert set(their_names) <= set(names), "上游关键字必须是 freegraph 的子集"
    assert their_names[0] == names[0] == "checkpointer"


# ── B2 · validate() 顺序（源 → 入口 → 目标 → interrupt）───────────────


def test_validate_order_source_before_entrypoint() -> None:
    """B2 / FR-006：源存在性（②）先于入口存在性（③）。"""
    g = StateGraph(State)
    g.add_edge("ghost", "a")  # 单源前向引用合法（FR-003 ②）；无 START 入口
    with pytest.raises(ValueError) as excinfo:
        g.validate()
    message = str(excinfo.value)
    assert "ghost" in message, "源错误应先于入口错误报出"
    assert "entrypoint" not in message


def test_validate_order_entrypoint_before_target() -> None:
    """B2 / D-71 族：入口存在性（③）先于目标存在性（④）。"""
    g = StateGraph(State)
    g.add_node("a", node_a)
    g.add_edge("a", "ghost")  # 无 START 入口 + 未知目标
    with pytest.raises(ValueError) as excinfo:
        g.validate()
    message = str(excinfo.value)
    assert "entrypoint" in message or "START" in message
    assert "ghost" not in message


def test_validate_interrupt_checked_after_structure() -> None:
    """B2 / D-61 族：interrupt 校验在结构校验之后；未知节点 ⇒ ValueError 点名。"""
    g = _minimal_graph()
    with pytest.raises(ValueError, match="nope"):
        g.validate(interrupt=["nope"])


def test_empty_node_table_stricter_x5() -> None:
    """B2 / X-5（维持 · 裁定 14）：START → END 空图 ⇒ freegraph ValueError（上游通过）。"""
    g = StateGraph(State)
    g.add_edge(START, END)
    with pytest.raises(ValueError):
        g.validate()


# ── B3 · 保留字符集 ────────────────────────────────────────────────────


def test_reserved_chars_rejected() -> None:
    """B3：节点名含 | / : ⇒ ValueError（上游保留字符 · _constants.py:87/:89）。"""
    g = StateGraph(State)
    with pytest.raises(ValueError):
        g.add_node("a|b", node_a)
    with pytest.raises(ValueError):
        g.add_node("a:b", node_a)


# ── B4 / B5 · 节点名推断 ───────────────────────────────────────────────


def test_node_name_inference() -> None:
    """B4 / D-70 族：函数取 __name__；callable 实例取类型名；``.name`` 不参与。"""
    g = StateGraph(State)
    g.add_node(node_a)  # 单 callable 形态 ⇒ "node_a"
    obj = _HasNameOnly()
    g.add_node(obj)  # ⇒ 类型名 "_HasNameOnly"（.name = "should_not_be_used" 不参与 · B5 怪癖登记）
    assert "node_a" in g._nodes
    assert "_HasNameOnly" in g._nodes
    assert "should_not_be_used" not in g._nodes


# ── B6 · 一行糖三件套 ≡ 边糖等价 ──────────────────────────────────────


def test_sugar_entry_finish_point_equivalence() -> None:
    """B6 / FR-025：set_entry_point / set_finish_point ≡ add_edge(START, key) / add_edge(key, END)。"""
    g_sugar = StateGraph(State)
    g_sugar.add_node("a", node_a)
    assert g_sugar.set_entry_point("a") is g_sugar
    assert g_sugar.set_finish_point("a") is g_sugar

    g_explicit = StateGraph(State)
    g_explicit.add_node("a", node_a)
    g_explicit.add_edge(START, "a")
    g_explicit.add_edge("a", END)

    assert g_sugar.validate() is g_sugar
    assert g_explicit.validate() is g_explicit
    assert g_sugar._build_spec().edges == g_explicit._build_spec().edges


def test_sugar_conditional_entry_point_equivalence() -> None:
    """B6 / FR-025：set_conditional_entry_point(path, path_map) ≡ add_conditional_edges(START, ...)。"""
    g_sugar = StateGraph(State)
    g_sugar.add_node("a", node_a)
    g_sugar.add_node("node_a", node_a)
    g_sugar.set_conditional_entry_point(router, ["a"])

    g_explicit = StateGraph(State)
    g_explicit.add_node("a", node_a)
    g_explicit.add_node("node_a", node_a)
    g_explicit.add_conditional_edges(START, router, ["a"])

    spec_sugar = g_sugar._build_spec().conditional_edges
    spec_explicit = g_explicit._build_spec().conditional_edges
    assert len(spec_sugar) == len(spec_explicit) == 1
    s, e = spec_sugar[0], spec_explicit[0]
    assert (s.source, s.branch, s.path_map, s.targets) == (e.source, e.branch, e.path_map, e.targets)
    assert s.source == START


# ── B7 · add_sequence 失败文案逐字 ────────────────────────────────────


def test_add_sequence_empty_message_verbatim() -> None:
    """B7 / FR-023：空序列 ⇒ ValueError 文案逐字（上游 state.py:1055-1056）。"""
    g = StateGraph(State)
    with pytest.raises(ValueError) as excinfo:
        g.add_sequence([])
    assert str(excinfo.value) == "Sequence requires at least one node."


def test_add_sequence_duplicate_message_verbatim() -> None:
    """B7 / FR-023：重名 ⇒ ValueError 文案逐字（上游 state.py:1065-1069 · B29F1 D-20）。"""
    g = StateGraph(State)
    g.add_node("node_a", node_a)
    with pytest.raises(ValueError) as excinfo:
        g.add_sequence([node_a])  # 推断名 "node_a" 与既有点重名
    assert str(excinfo.value) == (
        "Node names must be unique: node with the name 'node_a' already exists. "
        "If you need to use two different runnables/callables with the same name "
        "(for example, using `lambda`), please provide them as tuples "
        "(name, runnable/callable)."
    )


def test_add_sequence_happy_path_and_chain() -> None:
    """B7 / D-19 族：callable / 元组混排 · 顺序边 · 链式返回。"""
    g = StateGraph(State)
    assert g.add_sequence([node_a, ("second", node_b)]) is g
    assert set(g._nodes) == {"node_a", "second"}
    # 内部容器形态是实现细节（列表存储 · _build_spec() 元组化）⇒ 按值断言
    assert tuple(g._edges["node_a"]) == ("second",)


# ── B8 · set_node_defaults（记录面 · per-node 恒优先载体）─────────────


def test_set_node_defaults_record_and_per_node_slots() -> None:
    """B8 / FR-024：图级缺省入 _node_defaults；per-node 值独立槽位记录（恒优先载体）。"""
    g = StateGraph(State)
    defaults_retry = RetryPolicy()
    assert g.set_node_defaults(retry_policy=defaults_retry) is g
    assert g._node_defaults["retry_policy"] is defaults_retry

    node_retry = RetryPolicy(max_attempts=5)
    g.add_node("a", node_a, retry_policy=node_retry)
    assert g._nodes["a"].retry_policy is node_retry
    # per-node 槽位与图级缺省分离 ⇒ compile 时 per-node 恒优先（B29F1 D-17 的运行期面）
    assert g._node_defaults["retry_policy"] is not g._nodes["a"].retry_policy


def test_set_node_defaults_timeout_coerce_immediate() -> None:
    """B8：timeout 调用时 coerce（≤0 ⇒ ValueError · 上游 state.py:334/:776 时机）。"""
    g = StateGraph(State)
    with pytest.raises(ValueError, match="greater than 0"):
        g.set_node_defaults(timeout=0)
    with pytest.raises(ValueError, match="greater than 0"):
        g.add_node("a", node_a, timeout=-1)


# ── B9 · 缺 action / 多传 action（X-4 维持）───────────────────────────


def test_missing_action_typeerror() -> None:
    """B9 / X-4（维持 · 裁定 14）：str 节点缺 action ⇒ TypeError（上游 RuntimeError）。"""
    g = StateGraph(State)
    with pytest.raises(TypeError):
        g.add_node("a")


def test_single_callable_with_action_typeerror() -> None:
    """B9 / X-4 / D-66：单 callable 形态多传 action ⇒ TypeError（上游静默忽略不承接）。"""
    g = StateGraph(State)
    with pytest.raises(TypeError):
        g.add_node(node_a, node_b)


# ── FR-022 · 六关键字 + 废弃别名 + 未知关键字 ─────────────────────────


def test_six_keywords_accepted_and_recorded() -> None:
    """FR-022：六关键字上游形状调用零 TypeError；登记形态一致（B29F1 D-21 锚点）。"""
    retry = RetryPolicy()
    cache = CachePolicy()
    trace = TracePolicy()
    g = StateGraph(State)
    g.add_node(
        "a",
        node_a,
        input_schema=State,
        retry_policy=retry,
        cache_policy=cache,
        error_handler=node_b,
        timeout=5.0,
        trace_policy=trace,
    )
    record = g._nodes["a"]
    assert record.input_schema is State
    assert record.retry_policy is retry
    assert record.cache_policy is cache
    assert record.error_handler is node_b
    assert isinstance(record.timeout, TimeoutPolicy)  # 调用时 coerce（上游 :776 时机）
    assert record.trace_policy is trace
    # error_handler ⇒ 隐藏节点 __error_handler__{name}（上游 state.py:866-880 同款）
    assert any(name.startswith("__error_handler__") for name in g._nodes)


def test_deprecated_aliases_warn_and_map() -> None:
    """FR-022：废弃别名 retry= / input= ⇒ warning + 映射（上游 state.py:761-776 照抄）。"""
    retry = RetryPolicy()
    g = StateGraph(State)
    with pytest.warns(DeprecatedNodeKwargWarning, match="retry"):
        g.add_node("a", node_a, retry=retry)
    assert g._nodes["a"].retry_policy is retry

    with pytest.warns(DeprecatedNodeKwargWarning, match="input"):
        g.add_node("b", node_a, input=State)
    assert g._nodes["b"].input_schema is State


def test_unknown_kwarg_typeerror() -> None:
    """FR-022 / B29F1 S-01：未知关键字 ⇒ TypeError（上游运行期静默忽略不承接 · STRICTER）。"""
    g = StateGraph(State)
    with pytest.raises(TypeError):
        g.add_node("a", node_a, bogus_kwarg=1)


# ── FR-026 · defer 去告警（B28F1）─────────────────────────────────────


def test_defer_no_warning_and_recorded() -> None:
    """FR-026：add_node(defer=True) 零告警（B28F1 已移除）；defer 记录在案。"""
    g = StateGraph(State)
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # 任何告警 ⇒ 异常
        g.add_node("a", node_a, defer=True)
    assert g._nodes["a"].defer is True
