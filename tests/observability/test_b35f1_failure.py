# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B35F1 · FR-005 失败隔离四形态（US3 · SC-004 · B21F1 A4 wire 级复验）。

判据（tasks T020 · SC-004 逐字）：运行成功率 100% · 终态与无故障基线差异 0 ·
无异常泄漏到用户面 · 四路诊断面记录（on_error / export_errors / last_error /
WARNING）· fan-out 门控（节点失败 ⇒ 缓冲丢弃 + fan-out 不尝试 · 无孤儿导出；
fan-out 失败 ⇒ 节点 span 不受影响 · 逐 span 隔离）。

契约：`contracts/receiver-stub-contract.md` §2。wire 用例标
``linux_only`` + ``full_install``；进程内门控用例随 ``[otlp]``（缺席即 skip）。
"""

from __future__ import annotations

from typing import Any, TypedDict

import pytest

pytest.importorskip("grpc")
pytest.importorskip("opentelemetry")

from freegraph.graph import END, START, Send, StateGraph  # noqa: E402
from freegraph.observability import OtlpExporter  # noqa: E402

from ._b35f1_receiver import GrpcStubReceiver  # noqa: E402


class _State(TypedDict, total=False):
    x: int


def _fanout_graph(tracer: Any) -> Any:
    builder = StateGraph(_State)
    builder.add_node(
        "fan",
        lambda state: [Send("worker", {"x": value}) for value in (1, 2, 3)],
    )
    builder.add_node("worker", lambda state: {})
    builder.add_edge(START, "fan")
    builder.add_edge("fan", "worker")
    builder.add_edge("worker", END)
    return builder.compile(tracer=tracer)


_BASELINE = {"x": 0}


# ── wire 级四形态（gRPC stub 注入）────────────────────────────────────


@pytest.mark.linux_only
@pytest.mark.full_install
def test_fault_unreachable_graph_still_completes() -> None:
    """形态 1：端点不可达（未监听端口）⇒ 图照常跑完 · 失败仅记录。"""
    errors: list[BaseException] = []
    exporter = OtlpExporter(
        endpoint="127.0.0.1:1", insecure=True, timeout=0.5, on_error=errors.append
    )
    result = _fanout_graph(exporter).invoke({"x": 0})
    assert result == _BASELINE  # 终态与无故障基线差异 0
    assert exporter.export_errors > 0
    assert exporter.last_error is not None
    assert len(errors) == exporter.export_errors  # on_error 与计数一致


@pytest.mark.linux_only
@pytest.mark.full_install
def test_fault_timeout_graph_still_completes() -> None:
    """形态 2：读取超时（servicer 阻塞 + 短 timeout）⇒ 同上 · 阻塞不泄漏。"""
    receiver = GrpcStubReceiver()
    receiver.fault = "timeout"
    receiver.start()
    try:
        errors: list[BaseException] = []
        exporter = OtlpExporter(
            endpoint=receiver.endpoint,
            insecure=True,
            timeout=0.1,
            on_error=errors.append,
        )
        result = _fanout_graph(exporter).invoke({"x": 0})
        assert result == _BASELINE
        assert exporter.export_errors > 0
        assert exporter.last_error is not None
        assert len(errors) == exporter.export_errors
    finally:
        receiver.stop()  # 释放阻塞 handler（资源不泄漏）


@pytest.mark.linux_only
@pytest.mark.full_install
def test_fault_reject_after_n_partial_failure_isolated() -> None:
    """形态 3：半程拒绝（第 n 个请求起返错）⇒ 前半成功后半失败 · 逐 span 隔离。

    ``reject_after:1``：fan 节点 span（恒为请求 1 · superstep 顺序）成功；
    3 个 worker 节点 span 全被拒 ⇒ 其 fan-out 按孤儿门控**不尝试**（wire 级
    验证 D-06：到达的 4 个请求全是节点 span · 零 fan-out 到达）。
    """
    receiver = GrpcStubReceiver()
    receiver.fault = "reject_after:1"
    receiver.start()
    try:
        errors: list[BaseException] = []
        exporter = OtlpExporter(
            endpoint=receiver.endpoint,
            insecure=True,
            timeout=5.0,
            on_error=errors.append,
        )
        result = _fanout_graph(exporter).invoke({"x": 0})
        assert result == _BASELINE
        # 4 次导出尝试（fan 1 + worker 3）：fan 成功 · 3 worker 被拒 ⇒ 3 失败
        assert exporter.export_errors == 3
        assert len(receiver.views()) == 4  # 全部到达（到达 ≠ 成功）
        views = receiver.views()
        assert not any(v.name.startswith("fanout ") for v in views)  # 孤儿门控
        assert len(errors) == 3
    finally:
        receiver.stop()


@pytest.mark.linux_only
@pytest.mark.full_install
def test_fault_raise_midway_graph_still_completes() -> None:
    """形态 4：导出中途异常（servicer raise ⇒ UNKNOWN）⇒ 同上。

    4 个节点 span 全失败 ⇒ fan-out 按孤儿门控不尝试（到达 4 · 失败 4）。
    """
    receiver = GrpcStubReceiver()
    receiver.fault = "raise_midway"
    receiver.start()
    try:
        errors: list[BaseException] = []
        exporter = OtlpExporter(
            endpoint=receiver.endpoint,
            insecure=True,
            timeout=5.0,
            on_error=errors.append,
        )
        result = _fanout_graph(exporter).invoke({"x": 0})
        assert result == _BASELINE
        assert exporter.export_errors == 4  # 4 节点全失败（fan-out 未尝试 · 孤儿门控）
        views = receiver.views()
        assert len(views) == 4
        assert not any(v.name.startswith("fanout ") for v in views)
        assert len(errors) == 4
    finally:
        receiver.stop()


# ── 进程内门控（孤儿防护 + fan-out 失败隔离 · 确定性注入）─────────────


class _AlwaysFailingExporter:
    """节点 + fan-out 导出全部 raise ⇒ 验证孤儿门控（节点失败 ⇒ fan-out 不尝试）。"""

    def __init__(self) -> None:
        self.calls = 0
        self.fanout_calls = 0

    def export(self, spans: Any) -> Any:
        self.calls += 1
        if any(span.name.startswith("fanout ") for span in spans):
            self.fanout_calls += 1
        raise RuntimeError("injected export failure")


class _FanoutOnlyFailingExporter:
    """仅 fan-out 导出 raise ⇒ 验证逐 span 隔离（fan-out 失败 ⇒ 节点不受影响）。"""

    def __init__(self) -> None:
        self.spans: list[Any] = []
        self.fanout_failures = 0

    def export(self, spans: Any) -> Any:
        if any(span.name.startswith("fanout ") for span in spans):
            self.fanout_failures += 1
            raise RuntimeError("injected fan-out failure")
        self.spans.extend(spans)
        return None


def test_orphan_guard_node_failure_means_fanout_not_attempted() -> None:
    """门控：节点 span 导出失败 ⇒ 缓冲丢弃 + fan-out **不尝试**（无孤儿导出）。"""
    stub = _AlwaysFailingExporter()
    exporter = OtlpExporter(exporter=stub)
    result = _fanout_graph(exporter).invoke({"x": 0})
    assert result == _BASELINE
    assert stub.calls == 4  # 仅 4 个节点 span 尝试（fan 1 + worker 3）
    assert stub.fanout_calls == 0  # 节点全失败 ⇒ fan-out 零尝试（孤儿门控）
    assert exporter.export_errors == 4
    assert exporter.last_error is not None


def test_fanout_failure_does_not_affect_node_spans() -> None:
    """隔离：fan-out 导出失败 ⇒ 节点 span 不受影响（逐 span 隔离 · Edge Cases）。"""
    stub = _FanoutOnlyFailingExporter()
    exporter = OtlpExporter(exporter=stub)
    result = _fanout_graph(exporter).invoke({"x": 0})
    assert result == _BASELINE
    assert stub.fanout_failures == 3  # 3 个 fan-out 全部尝试且失败
    assert len(stub.spans) == 4  # 4 个节点 span 全部成功导出
    assert exporter.export_errors == 3  # 仅 fan-out 失败计数
    assert not any(span.name.startswith("fanout ") for span in stub.spans)
