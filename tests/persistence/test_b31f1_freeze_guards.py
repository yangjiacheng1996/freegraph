# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B31F1 · 冻结面负向守卫（T002 · **恒绿** · B28F1 T003 先例 · G2 纪律）。

断言「现状不变」—— 实现前后均绿；**不在**先红清单（tasks.md 基线表 ⚠️ 注）。
逐项对应 data-model §3 冻结面 F-1…F-10。
"""

from __future__ import annotations

import inspect
from pathlib import Path

import freegraph.contracts as contracts
import freegraph.runtime as runtime_pkg
from freegraph.contracts import Runtime, Store

# ── F-10 母集：B29F1 时点的 38 符号（只增不改 ⇒ 恒为本 49 的子集）──
_PRE_B31F1_38 = {
    "StateDict",
    "Command",
    "StateSnapshot",
    "RunConfig",
    "StreamWriter",
    "TimeoutPolicy",
    "Send",
    "Interrupt",
    "PregelTask",
    "FreegraphError",
    "InvalidUpdateError",
    "GraphRecursionError",
    "GraphInterrupt",
    "NodeFunc",
    "Checkpointer",
    "TraceSink",
    "Store",
    "CompiledGraph",
    "Graph",
    "Node",
    "Edge",
    "Span",
    "TraceQuery",
    "Message",
    "MessagesState",
    "RemoveMessage",
    "REMOVE_ALL_MESSAGES",
    "Runtime",
    "ExecutionInfo",
    "GraphRunStream",
    "StateUpdate",
    "RetryPolicy",
    "default_retry_on",
    "CachePolicy",
    "TracePolicy",
    "omit_payload",
    "NodeError",
    "NodeTimeoutError",
}


class TestFreezeGuards:
    """F-1…F-10 恒绿守卫。"""

    def test_f7_runtime_all_is_32(self) -> None:
        """F-7：``runtime.__all__`` == 32（B28F1 F-6 守卫延续 · B31F1 零改动）。"""
        assert len(runtime_pkg.__all__) == 32

    def test_f1_c20_six_method_signatures(self) -> None:
        """F-1：C20 六方法名 + 参数名（SC-006 快照母版 · B31F1 只细化 batch 注解）。"""
        expected = {
            "get": ["self", "namespace", "key"],
            "search": ["self", "namespace_prefix"],
            "put": ["self", "namespace", "key", "value"],
            "delete": ["self", "namespace", "key"],
            "list_namespaces": ["self"],
            "batch": ["self", "ops"],
        }
        for name, params in expected.items():
            sig = inspect.signature(getattr(Store, name))
            actual = [p.name for p in sig.parameters.values()]
            assert actual[: len(params)] == params, f"C20.{name} 签名漂移：{actual}"

    def test_f2_runtime_frozen_five_accessors(self) -> None:
        """F-2：``Runtime`` frozen dataclass · 5 访问器同名（形状零改动）。"""
        assert Runtime.__dataclass_params__.frozen is True
        fields = [f.name for f in Runtime.__dataclass_fields__.values()]
        assert fields == [
            "context",
            "store",
            "stream_writer",
            "previous",
            "execution_info",
            # ── 2026-12-18 B30F1 增量（Q1=A）：+heartbeat 第 6 字段 ──
            "heartbeat",
        ]

    def test_f3_compile_signature_has_store(self) -> None:
        """F-3：``compile()`` 签名含 ``store=``（B7F2 冻结 · B31F1 零签名改动）。

        （``freegraph/__init__`` 为惰性空壳（D1 决议）⇒ 经 ``freegraph.graph`` 取。）
        """
        from freegraph.graph import StateGraph

        sig = inspect.signature(StateGraph.compile)
        assert "store" in sig.parameters

    def test_f10_pre_b31f1_symbols_zero_deletion(self) -> None:
        """F-10：既有 38 契约符号零删除（B31F1 只增不改）。"""
        assert _PRE_B31F1_38 <= set(contracts.__all__)

    def test_f9_parity_probe_store_identity_kept_mechanism(self) -> None:
        """F-9：parity_probe ``store_identity_kept`` 机制在位（T029 后仍不动）。"""
        probe = (
            Path(__file__).resolve().parents[2]
            / "tests"
            / "differential"
            / "parity_probe.py"
        )
        text = probe.read_text(encoding="utf-8")
        assert "store_identity_kept" in text

    def test_f5_facade_is_11(self) -> None:
        """F-5（B31F1 后态）：门面 11 导出（T016 已翻转 · 本守卫同批更新 ——
        拆分而不删：原「当前态 10」判据由 T017 的 3 处断言注记承载）。"""
        import freegraph.graph as facade

        assert len(facade.__all__) == 11
