# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B7F3 增量 · **节点签名注入 `Runtime`** —— 注入行为单测（T062 · SC-021）。

**共享夹具**：``tests/facade/_invoke_support.py``（零重复造）。

**判据**：spec 增量节 **FR-107**（上游同款签名检测 · 注解不参与 · ``VALID_KINDS``）·
**FR-108**（注入值构造 · 无假效果）· **FR-109**（挂起/恢复重跑轮同一注入点）·
**SC-021** · **SC-027**（C4 口径不破 —— 入参仍稀疏由既有套件恒绿兜底 · iR-6）·
research **DD-14 / DD-15**（注入落点 = ``_wrap_node_action`` 加性扩展 · stream
自动生效无第二接线）。

⚠️ 本文件是 **iR 清单外的新增文件**（T062 · 与 T063 分文件 · MUST NOT 并入 ——
并行示例的同文件冲突纪律）。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from freegraph.contracts import Command, ExecutionInfo, Runtime, RunConfig
from freegraph.graph import END, START, StateGraph, interrupt

from ._invoke_support import State, StubCheckpointer


def _compile_single(node: Callable[..., Any]) -> Any:
    """``START→a→END`` 单节点图（载体）。"""
    builder = StateGraph(State)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder.compile()


class TestInjectionBehavior:
    """FR-107 · SC-021 —— 声明 ``runtime`` 参数的节点收到 ``Runtime`` 实例。"""

    def test_declared_node_receives_runtime_instance(self) -> None:
        """声明 ``runtime`` 参数的节点 ⇒ 收到 :class:`Runtime` **整对象**（非逐属性 kwarg）。"""
        seen: list[Any] = []

        def a(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            seen.append(runtime)
            return {"messages": ["a"]}

        out = _compile_single(a).invoke({"messages": ["seed"]})
        assert out["messages"] == ["seed", "a"]
        assert len(seen) == 1
        rt = seen[0]
        assert isinstance(rt, Runtime)
        # 5 字段基线（FR-108 · 无假效果 —— 详细逐项断言归 T063 / test_runtime_fields）
        assert isinstance(rt.execution_info, ExecutionInfo)
        assert rt.store is None
        assert rt.previous is None

    def test_undeclared_node_path_unchanged(self) -> None:
        """**未声明** ``runtime`` 的节点 ⇒ 调用路径**逐字不变**（回归恒绿的结构保证）。"""
        calls: list[str] = []

        def a(state: dict[str, Any]) -> dict[str, Any]:
            calls.append("a")
            return {"messages": ["a"]}

        out = _compile_single(a).invoke({"messages": ["seed"]})
        assert calls == ["a"]
        assert out["messages"] == ["seed", "a"]
        assert "llm_calls" not in out  # 键集口径 = 有值 key 集（FR-111 · iR-11 同款）

    def test_annotation_three_forms_all_inject(self) -> None:
        """**类型注解不参与匹配**（上游 ``ANY_TYPE`` 怪癖照抄 · U-8）⇒ 三形态一律注入。

        ⚠️ SC-021 的「用例数 == 3」判据载体：无注解 / ``Runtime`` 注解 / 任意错误注解。
        """
        seen: list[Any] = []

        def truly_unannotated(state: dict[str, Any], runtime) -> dict[str, Any]:  # noqa: ANN001
            seen.append(runtime)
            return {"messages": ["x"]}

        def runtime_annotated(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            seen.append(runtime)
            return {"messages": ["x"]}

        def wrong_annotation(state: dict[str, Any], runtime: int) -> dict[str, Any]:
            seen.append(runtime)
            return {"messages": ["x"]}

        for node in (truly_unannotated, runtime_annotated, wrong_annotation):
            seen.clear()
            _compile_single(node).invoke({"messages": ["seed"]})
            assert len(seen) == 1, node.__name__
            assert isinstance(seen[0], Runtime), node.__name__

    def test_positional_only_not_injected(self) -> None:
        """``POSITIONAL_ONLY`` 形态**不注入**（``VALID_KINDS`` 同款 · U-6/U-8）。"""
        seen: list[Any] = []

        def a(state: dict[str, Any], runtime: Any = "DEFAULT", /) -> dict[str, Any]:  # noqa: ANN001
            seen.append(runtime)
            return {"messages": ["a"]}

        _compile_single(a).invoke({"messages": ["seed"]})
        assert seen == ["DEFAULT"]  # 未被注入 ⇒ 节点看到自己的缺省值

    def test_context_passthrough(self) -> None:
        """``Runtime.context`` = ``RunConfig.context`` **透传**（C21 · 裁定 20 ③ · 同一对象）。"""
        seen: list[Any] = []
        ctx = {"user": "u1", "nested": {"k": [1, 2]}}

        def a(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            seen.append(runtime)
            return {"messages": ["a"]}

        _compile_single(a).invoke({"messages": ["seed"]}, RunConfig(context=ctx))
        assert seen[0].context is ctx

    def test_resume_round_reinjects_runtime(self) -> None:
        """**挂起/恢复轮**：``Command(resume=...)`` 重跑 MUST 经**同一注入点**正常注入（FR-109）。"""
        seen: list[Any] = []
        stub = StubCheckpointer()

        def asker(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            seen.append(runtime)
            answer = interrupt("approve?")
            return {"messages": [f"answer={answer}"]}

        builder = StateGraph(State)
        builder.add_node("ask", asker)
        builder.add_edge(START, "ask")
        builder.add_edge("ask", END)
        app = builder.compile(checkpointer=stub)
        config = RunConfig(thread_id="t-rt-inject")

        first = app.invoke({"messages": []}, config)
        assert "__interrupt__" in first
        second = app.invoke(Command(resume="yes"), config)
        assert "answer=yes" in second["messages"]
        # 挂起轮 1 次 + 重跑轮 1 次 ⇒ 每轮都注入（MUST NOT 为恢复轮另立路径或跳过）
        assert len(seen) == 2
        assert all(isinstance(r, Runtime) for r in seen)

    def test_stream_path_injects_runtime(self) -> None:
        """``stream()`` 路径**自动**获得注入（DD-15 · 编译期包装 ⇒ 无第二接线）。"""
        seen: list[Any] = []

        def a(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            seen.append(runtime)
            return {"messages": ["a"]}

        events = list(_compile_single(a).stream({"messages": ["seed"]}))
        assert events  # 流有产出
        assert len(seen) == 1
        assert isinstance(seen[0], Runtime)
