# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B7F3 增量 · **字段载体断言**（T063 · SC-022 / SC-023）—— 独立文件。

⚠️ **MUST NOT 并入** ``test_runtime_injection.py``（T062/T063 均标 ``[P]`` ·
并入即重演 FND-B5/B10 的同文件冲突模式 —— 2026-12-09 修复轮定案）。

**判据**：spec 增量节 **FR-102**（``ExecutionInfo`` 七字段盘点表 · DD-16 载体映射）·
**FR-103**（``stream_writer`` 复用 ``get_stream_writer()`` 同一载体 · 无第二流路径）·
**FR-104 / FR-105**（``store`` / ``previous`` 恒 ``None`` · 假效果 == 0）·
**SC-022 / SC-023** · 裁定 18（5 字段 · X-7 三项不交付）。
"""

from __future__ import annotations

import ast
import dataclasses
from collections.abc import Callable
from pathlib import Path
from typing import Any

from freegraph.contracts import ExecutionInfo, Runtime, RunConfig
from freegraph.graph import END, START, StateGraph
from freegraph.runtime._stream_context import get_stream_writer

from ._invoke_support import State

#: **仓库根**（AST 扫描用）。
_REPO_ROOT = Path(__file__).resolve().parents[2]

#: **X-7 不交付字段**（裁定 18 · 假效果 == 0 的判词）。
# B30F1 · Q1=A：heartbeat 已交付（超时进度信号）；余下两字段维持 X-7 不交付
_FORBIDDEN_FIELDS = ("server_info", "control")


def _run_single(node: Callable[..., Any], *, config: Any = None) -> Any:
    """``START→a→END`` 单节点图载体。"""
    builder = StateGraph(State)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder.compile().invoke({"messages": ["seed"]}, config)


class TestStreamWriterCarrier:
    """FR-103 · SC-022 —— 与 ``get_stream_writer()`` 的**同一实例语义**。"""

    def test_same_identity_without_stream(self) -> None:
        """无流 ⇒ 与 ``get_stream_writer()`` 的 **no-op 同一对象**（不抛异常）。"""
        captured: dict[str, Any] = {}

        def a(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            captured["runtime_writer"] = runtime.stream_writer
            captured["direct_writer"] = get_stream_writer()
            return {"messages": ["a"]}

        _run_single(a)
        assert captured["runtime_writer"] is captured["direct_writer"]
        captured["runtime_writer"]("any-value")  # no-op ⇒ 不抛异常

    def test_same_identity_with_stream(self) -> None:
        """有流 ⇒ 与 ``get_stream_writer()`` 的 **binder 同一对象**（同一载体）。"""
        captured: dict[str, Any] = {}

        def a(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            captured["runtime_writer"] = runtime.stream_writer
            captured["direct_writer"] = get_stream_writer()
            return {"messages": ["a"]}

        builder = StateGraph(State)
        builder.add_node("a", a)
        builder.add_edge(START, "a")
        builder.add_edge("a", END)
        events = list(builder.compile().stream({"messages": ["seed"]}))
        assert events
        assert captured["runtime_writer"] is captured["direct_writer"]

    def test_no_second_stream_path_exists(self) -> None:
        """**第二条流路径存在数 == 0**（SC-022）——``Runtime`` 模块不定义任何 writer 工厂。"""
        source = (
            _REPO_ROOT / "src" / "freegraph" / "contracts" / "runtime.py"
        ).read_text(encoding="utf-8")
        tree = ast.parse(source)
        function_names = {
            node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
        }
        assert not any("writer" in name.lower() for name in function_names), (
            "contracts/runtime.py MUST NOT 定义 writer 工厂（复用唯一载体 · FR-103）"
        )


class TestAlwaysNoneFields:
    """FR-104 / FR-105 · SC-023 —— ``store`` / ``previous`` 恒 ``None``（假效果 == 0）。"""

    def test_store_and_previous_always_none(self) -> None:
        seen: list[Any] = []

        def a(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            seen.append(runtime)
            return {"messages": ["a"]}

        _run_single(a, config=RunConfig(thread_id="t-fields", context={"k": 1}))
        assert seen
        for rt in seen:
            assert rt.store is None
            assert rt.previous is None


class TestExecutionInfoFields:
    """FR-102 · DD-16 盘点表逐项断言（真实填充 ×3 · 常量 / ``None`` ×4）。"""

    def test_constant_and_none_fields(self) -> None:
        """``checkpoint_ns == ""`` · ``run_id is None`` · ``node_attempt == 1`` ·
        ``node_first_attempt_time is None``（L-1 / L-2 / L-3 登记项）。

        ⚠️ **2026-12-11 B16F1 增量语义注记（FR-032 · RED-Δ8 · 拆分而不删）**：
        上行 ``run_id is None`` 的**语义**已由 B7F3 时点的「恒 ``None``（L-2 登记）」
        变为「**无 run 上下文 ⇒ ``None``**（R-Δ2）」——L-2 已兑现：有 stream / tracer
        上下文时 ``run_id`` **真实填充**（= per-call 自生成 · 同源单 join 键 ·
        裁定 13 · 真实值判据由 ``tests/runtime/test_b16f1_run_id.py`` 承载）；
        本用例 ``_run_single`` 为**无 tracer 普通 invoke** ⇒ 不绑定 ⇒ 值仍 ``None``
        （**断言值不变** · 冻结断言 ``test_no_tracer_never_binds_run_id`` 承继）。
        ``checkpoint_ns`` / ``node_attempt`` / ``node_first_attempt_time`` 三行登记项
        **逐字不变**（L-1 / L-3 · owner 不变）。

        ⚠️ **2026-12-12 B29F1 增量语义注记（RED-1 · L-3 销账 · 拆分而不删）**：
        上行「``node_first_attempt_time`` 逐字不变（L-3）」**已兑现翻转** ——
        重试引擎接线（``runtime/_retry.py`` · ``_inner`` 逐尝试重绑 · 上游
        ``_retry.py:585-612`` 同构）⇒ 本用例（无策略单次尝试）的
        ``node_first_attempt_time`` 由 ``None`` 变 **float**（循环起始
        ``time.time()`` · 恒定）；``node_attempt`` 单次尝试仍 == 1（**断言不变** ·
        多尝试推进判据由 ``tests/runtime/test_b29f1_retry.py`` 承载）。
        ``checkpoint_ns``（L-1 → B27F1）登记不变。

        ⚠️ **2026-12-15 B27F1 增量语义注记（RED-1 · L-1 销账 · 拆分而不删）**：
        上行 ``checkpoint_ns == ""`` **已兑现翻转**（P-EI 实测 · L-1 生效）——
        ``checkpoint_ns`` = **任务级全链 ns**（根节点亦非空 = ``'节点名:task-id段'``
        · task-id 段载体 = 结构 DIFF ④ 登记 · blake2b 派生跨轮稳定）。本用例
        （节点 ``a`` · 无 saver 普通 invoke）的断言翻转为**段结构判据**
        （``'a:<段>'`` 非空 · 判据只可更严：原「恒空」是能力边界断言，现锁
        「非空 + 段结构 + 节点名对位」）；全链 / 嵌套判据由
        ``tests/runtime/test_b27f1_ns.py`` 承载。
        """
        seen: list[Any] = []

        def a(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            seen.append(runtime)
            return {"messages": ["a"]}

        _run_single(a)
        info = seen[0].execution_info
        assert isinstance(info, ExecutionInfo)
        # B27F1（RED-1 · L-1 销账）：常量 "" → 任务级全链 ns（段结构判据 ·
        # 原判词「恒空」保留为历史注记 · 见 docstring）
        assert info.checkpoint_ns, "P-EI：根图节点 ns 亦非空"
        _ns_name, _ns_segment = info.checkpoint_ns.split(":", 1)
        assert _ns_name == "a"
        assert _ns_segment
        # 无 run 上下文（无 tracer）⇒ None（语义注记见 docstring · RED-Δ8）
        assert info.run_id is None
        assert info.node_attempt == 1
        # B29F1（RED-1 · L-3 销账）：None → float（上游 run_with_retry 无条件设置同款）
        assert isinstance(info.node_first_attempt_time, float)

    def test_filled_fields(self) -> None:
        """真实填充项：``task_id`` 为 ``int``（freegraph ``TaskId``）· ``thread_id`` 按
        ``resolved_thread_id`` 口径（无会话 ⇒ ``None``）· ``checkpoint_id`` 未挂
        checkpointer ⇒ ``None``（挂上 ⇒ ``str``）。"""
        seen: list[Any] = []

        def a(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            seen.append(runtime)
            return {"messages": ["a"]}

        _run_single(a, config=RunConfig(thread_id="t-fields"))
        info = seen[0].execution_info
        assert isinstance(info.task_id, int)
        assert info.thread_id == "t-fields"
        assert info.checkpoint_id is None or isinstance(info.checkpoint_id, str)

        seen.clear()
        _run_single(a)
        assert seen[0].execution_info.thread_id is None  # 无会话 ⇒ None


class TestNoFakeEffectFields:
    """SC-023 · 裁定 18（X-7）—— ``server_info`` / ``control`` 不存在（heartbeat 自 B30F1 交付）。"""

    def test_forbidden_fields_absent_from_type_face(self) -> None:
        """类型面：dataclass 字段集合**恰为**冻结清单（AST 无关的运行时判定）。"""
        runtime_fields = {f.name for f in dataclasses.fields(Runtime)}
        assert runtime_fields == {
            "context",
            "store",
            "stream_writer",
            "previous",
            "execution_info",
            # ── 2026-12-18 B30F1 增量（Q1=A）：+heartbeat 第 6 字段 ──
            "heartbeat",
        }
        info_fields = {f.name for f in dataclasses.fields(ExecutionInfo)}
        assert info_fields == {
            "checkpoint_id",
            "checkpoint_ns",
            "task_id",
            "thread_id",
            "run_id",
            "node_attempt",
            "node_first_attempt_time",
        }

    def test_forbidden_fields_raise_attribute_error(self) -> None:
        """实例面：访问 X-7 三字段 ⇒ ``AttributeError``（能力缺口 · **非假效果**）。"""
        seen: list[Any] = []

        def a(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            seen.append(runtime)
            return {"messages": ["a"]}

        _run_single(a)
        rt = seen[0]
        for name in _FORBIDDEN_FIELDS:
            assert not hasattr(rt, name), name
            try:
                getattr(rt, name)
            except AttributeError:
                pass
            else:  # pragma: no cover
                raise AssertionError(f"runtime.{name} MUST NOT 存在（X-7）")

    def test_ast_scan_of_contracts_runtime_module(self) -> None:
        """AST 扫描：``contracts/runtime.py`` 的**代码标识符**不含 X-7 三字段名
        （docstring 中的说明文字除外 ⇒ 只扫 ``Name`` / 字段赋值节点）。"""
        source = (
            _REPO_ROOT / "src" / "freegraph" / "contracts" / "runtime.py"
        ).read_text(encoding="utf-8")
        tree = ast.parse(source)
        code_names: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                code_names.add(node.id)
            elif isinstance(node, ast.keyword) and node.arg:
                code_names.add(node.arg)
        for name in _FORBIDDEN_FIELDS:
            assert name not in code_names, name

    def test_facade_does_not_reexport_runtime(self) -> None:
        """裁定 20 ①：门面 ``freegraph.graph`` **不转出** ``Runtime``（门面 10 不变）。"""
        import freegraph.graph as facade

        assert "Runtime" not in facade.__all__
        assert "ExecutionInfo" not in facade.__all__
        assert len(facade.__all__) == 11  # ⚠️ 2026-12-13 B31F1 增量：10 → 11（+get_store · Q4 追认 X-03）
