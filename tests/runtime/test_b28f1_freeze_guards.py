# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B28F1 · **冻结面负向守卫**（T003 · FR-009 / I-13 / data-model §4 F-1…F-9）。

⚠️ **实施轮订正（2026-12-12 · 拆分而不删）**：本文件原登记落点为
``tests/contracts/test_b28f1_contracts.py`` —— 但 ``tests/contracts/**`` 受
**G2 内部 import 档**纪律约束（MUST NOT import ``freegraph`` 顶层 /
``freegraph.runtime`` / ``freegraph.graph`` · ``test_architecture.py`` 门禁）
⇒ 实际落点迁至 ``tests/runtime/test_b28f1_freeze_guards.py``（判据零变化）。

先行于实现落地（TDD 负向断言）：本文件的断言在 **实现前后均 MUST 为绿**
（它们守卫的是「现状不变」）；行为红点见
``tests/runtime/test_b28f1_defer_gate.py``（RED-3）。

覆盖：

* F-6 · ``freegraph.runtime.__all__`` 长度 == 32 且集合不变（defer 通道类在位）；
* F-5 · ``add_node`` 签名 ``defer`` 关键字（keyword-only · 缺省 False）；
* F-7 · ``NodeSpec`` 前两位置参数 ``(subscribes, run)`` 顺序不变 ·
  新增字段（若有）MUST 带缺省（B9F1/B12F1 兼容扩展先例）；
* F-1 · B5F1 §8 类语义抽样（``LastValueAfterFinish`` update **复位** finished /
  ``NamedBarrierValueAfterFinish`` update **不复位** finished）；
* F-2 · B7F1 §5.5 收官行为抽样（静默 ⇒ 全通道 ``finish()`` + 版本推进）；
* F-5 · ``metadata["defer"]`` 形态（已交付 · 回归守卫）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import inspect
from typing import Any

from typing_extensions import TypedDict

import freegraph.runtime as rt
from freegraph.graph import START, StateGraph
from freegraph.runtime import GraphSpec, LastValue, NodeSpec, SchedulerState, run_super_steps
from freegraph.runtime.defer_channels import (
    LastValueAfterFinish,
    NamedBarrierValueAfterFinish,
)


# ── F-6 · runtime.__all__ 零变化 ──────────────────────────────────────


def test_runtime_all_is_frozen_at_32_with_defer_classes() -> None:
    """``runtime.__all__`` 长度 == 32 · defer 通道类在位（SC-008）。"""
    assert len(rt.__all__) == 32, rt.__all__
    assert "LastValueAfterFinish" in rt.__all__
    assert "NamedBarrierValueAfterFinish" in rt.__all__
    assert "NamedBarrierValue" in rt.__all__


# ── F-5 · add_node 签名冻结 ───────────────────────────────────────────


def test_add_node_defer_keyword_is_frozen() -> None:
    """``add_node`` 的 ``defer`` 关键字：keyword-only · 缺省 False（冻结面）。"""
    sig = inspect.signature(StateGraph.add_node)
    param = sig.parameters["defer"]
    assert param.kind is inspect.Parameter.KEYWORD_ONLY
    assert param.default is False


def test_get_graph_metadata_defer_shape_is_frozen() -> None:
    """``get_graph()`` 的 ``metadata["defer"]`` 形态（已交付 · 回归守卫）。"""

    class _S(TypedDict):
        x: int

    def fn(state: dict[str, Any]) -> dict[str, Any]:
        return {}

    builder = StateGraph(_S)
    builder.add_node("d", fn, defer=True)
    builder.add_edge(START, "d")
    graph = builder.compile().get_graph()
    node = next(n for n in graph.nodes if n.id == "d")
    assert node.metadata["defer"] is True


# ── F-7 · NodeSpec 兼容扩展纪律 ───────────────────────────────────────


def test_node_spec_positional_signature_and_defaults() -> None:
    """前两位置参数 ``(subscribes, run)`` 顺序不变 · 新增字段带缺省。"""
    sig = inspect.signature(NodeSpec.__init__)
    names = [name for name in sig.parameters if name != "self"]
    assert names[:2] == ["subscribes", "run"], names
    for name in names[2:]:
        assert (
            sig.parameters[name].default is not inspect.Parameter.empty
        ), f"NodeSpec.{name} MUST 带缺省（兼容扩展纪律）"
    # 两参构造在实现前后均可用
    spec = NodeSpec(subscribes=(), run=lambda state: {})
    assert spec.subscribes == ()


# ── F-1 · B5F1 §8 类语义抽样 ─────────────────────────────────────────


def test_last_value_after_finish_update_resets_finished() -> None:
    """``LastValueAfterFinish``：``update`` **复位** ``finished``（契约 §8.1）。"""
    channel = LastValueAfterFinish("ch", list)
    channel.update(["x"])
    assert channel.finish() is True
    channel.update(["y"])
    assert channel.finished is False


def test_named_barrier_value_after_finish_update_does_not_reset() -> None:
    """``NamedBarrierValueAfterFinish``：``update`` **不复位** ``finished``（§8.3）。"""
    channel = NamedBarrierValueAfterFinish("j", str, {"a", "b"})
    channel.update(["a", "b"])
    assert channel.finish() is True
    channel.update(["b"])  # 重复值 ⇒ 不新记账
    assert channel.finished is True


# ── F-2 · B7F1 §5.5 收官行为抽样 ─────────────────────────────────────


class _CountingFinish(LastValue):
    """探针通道：计数 ``finish()`` 调用（B7F1 I-17 同款手法）。

    ⚠️ 运行期实例由 ``_run_channels`` 经 ``from_checkpoint`` **新建**
    ⇒ 断言须取 ``state.channels[key]``（运行实例），非规格里的模板。
    """

    def __init__(self, key: str, value_type: Any = int) -> None:
        super().__init__(key, value_type)
        self.finish_calls = 0

    def finish(self) -> bool:
        self.finish_calls += 1
        return True


def test_quiet_finishes_all_channels_and_advances_versions() -> None:
    """静默 ⇒ 全通道 ``finish()`` + 版本推进（B7F1 §5.5 · 零改动守卫）。"""
    probe = _CountingFinish("ch")
    spec = GraphSpec(
        channels={"ch": probe},
        nodes={
            "__start__": NodeSpec(subscribes=(), run=lambda state: {}),
            "a": NodeSpec(subscribes=("ch",), run=lambda state: {"ch": 1}),
        },
        edges={"__start__": ("a",)},
    )
    state = SchedulerState()
    run_super_steps(spec, state)
    instance = state.channels["ch"]
    assert instance.finish_calls >= 1
    assert state.channel_versions.get("ch", 0) >= 1
