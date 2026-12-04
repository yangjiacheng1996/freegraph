# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B2F1 · 2026-12-04 v1.0 契约完整性增量 —— 编译产物新参数的**向后兼容**与**显式失败**。

覆盖 tasks **T070**（spec SC-024 / FR-204 · research **D-26 / D-27**）：

① **向后兼容**：不带新参数的既有调用形态（``stream`` / ``get_state`` /
   ``update_state``）行为与改前一致（additive 关键字参数 · 零破坏）；
② **显式失败**：传**非缺省值**（``version="v2"`` / ``subgraphs=True`` /
   ``task_id=...``）抛 ``NotImplementedError`` 且**消息含 owner 名**
   （``B8F2`` / ``B15F1`` / ``B16F1`` · D-27 · 协议 ≡ 运行期一致）；
③ **既有 saver 仍满足协议**：``MemorySaver`` / ``SqliteSaver`` 的
   ``isinstance(..., Checkpointer)`` 为真（协议扩为十三后由**过渡 stub** 保住
   结构判定 · D-26），且调用五个新方法**显式失败**（非静默）。

**MUST NOT** 在本文件断言任何**行为实现**（``version="v2"`` 信封 / 子图穿透 /
``task_id`` 精确写入归 B8F2 / B15F1+B27F1 / B16F1）。
"""

from __future__ import annotations

import operator
import sqlite3
from typing import Annotated, TypedDict

import pytest

from freegraph.contracts import Checkpointer
from freegraph.graph import END, START, StateGraph
from freegraph.persistence import MemorySaver, SqliteSaver


class _State(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _node_a(state: dict) -> dict:
    return {"x": 1, "log": ["a"]}


def _node_b(state: dict) -> dict:
    return {"log": ["b"]}


def _linear() -> StateGraph:
    graph = StateGraph(_State)
    graph.add_node("a", _node_a)
    graph.add_node("b", _node_b)
    graph.add_edge(START, "a")
    graph.add_edge("a", "b")
    graph.add_edge("b", END)
    return graph


def _compiled() -> object:
    return _linear().compile(checkpointer=MemorySaver())


# ── ① 向后兼容（不带新参数 · 行为与改前一致） ─────────────────────────


def test_backcompat_invoke_without_new_params() -> None:
    compiled = _compiled()
    result = compiled.invoke({"log": []}, {"thread_id": "t"})
    assert result["x"] == 1
    assert result["log"] == ["a", "b"]


def test_backcompat_stream_without_new_params() -> None:
    compiled = _compiled()
    events = list(compiled.stream({"log": []}, {"thread_id": "t"}))
    assert events, "缺省 stream 调用 MUST 产出事件（行为与改前一致）"


def test_backcompat_get_state_and_update_state_without_new_params() -> None:
    compiled = _compiled()
    compiled.invoke({"log": []}, {"thread_id": "t"})
    snapshot = compiled.get_state({"thread_id": "t"})
    assert snapshot is not None
    # ``as_node`` 是 B16F1 既有语义（历史 ambiguous 时 MUST 显式指定）——
    # 与本增量的 additive 参数无关，照既有调用形态传入。
    new_config = compiled.update_state(
        {"thread_id": "t"}, {"log": ["c"]}, as_node="b"
    )
    assert new_config is not None


# ── ② 非缺省值 → 显式 NotImplementedError · 消息含 owner（D-27） ──────


def test_stream_version_non_default_raises_with_owner() -> None:
    compiled = _compiled()
    with pytest.raises(NotImplementedError, match="B8F2"):
        list(compiled.stream({"log": []}, {"thread_id": "t"}, version="v2"))


def test_stream_subgraphs_non_default_raises_with_owner() -> None:
    compiled = _compiled()
    with pytest.raises(NotImplementedError, match="B8F2"):
        list(compiled.stream({"log": []}, {"thread_id": "t"}, subgraphs=True))


def test_get_state_subgraphs_non_default_raises_with_owner() -> None:
    compiled = _compiled()
    with pytest.raises(NotImplementedError, match="B15F1"):
        compiled.get_state({"thread_id": "t"}, subgraphs=True)


def test_update_state_task_id_non_default_raises_with_owner() -> None:
    compiled = _compiled()
    with pytest.raises(NotImplementedError, match="B16F1"):
        compiled.update_state({"thread_id": "t"}, {"log": []}, task_id="task-1")


def test_stream_version_v1_default_is_accepted() -> None:
    """缺省值 ``version="v1"`` **显式传入**也 MUST 走既有路径（缺省 == 显式缺省）。"""
    compiled = _compiled()
    events = list(
        compiled.stream({"log": []}, {"thread_id": "t"}, version="v1")
    )
    assert events


# ── ③ 既有 saver 仍满足十三方法协议（D-26 · stub 保结构判定） ─────────

_NEW_FIVE = (
    "config_specs",
    "get",
    "prune",
    "get_delta_channel_history",
    "with_allowlist",
)


def test_memory_saver_still_satisfies_checkpointer_protocol() -> None:
    saver = MemorySaver()
    assert isinstance(saver, Checkpointer), (
        "协议扩为十三后 MemorySaver MUST 仍满足协议（过渡 stub · D-26）"
    )
    for name in _NEW_FIVE:
        # ⚠️ 用**类级**存在性检查：``config_specs`` 是 property，
        # ``hasattr(saver, ...)`` 会触发 getter（stub 抛 NotImplementedError，
        # hasattr 只吞 AttributeError）⇒ 显式失败语义由下方
        # ``test_*_new_methods_fail_explicitly`` 单独判定。
        assert hasattr(type(saver), name), f"MemorySaver MUST 有过渡 stub：{name}"


def test_sqlite_saver_still_satisfies_checkpointer_protocol() -> None:
    saver = SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))
    assert isinstance(saver, Checkpointer), (
        "协议扩为十三后 SqliteSaver MUST 仍满足协议（过渡 stub · D-26）"
    )
    for name in _NEW_FIVE:
        assert hasattr(type(saver), name), f"SqliteSaver MUST 有过渡 stub：{name}"


def test_memory_saver_new_methods_fail_explicitly() -> None:
    """五个新方法的调用 MUST **显式失败**（非静默 · 真实现归 B14F1）。"""
    saver = MemorySaver()
    with pytest.raises(NotImplementedError):
        saver.config_specs  # noqa: B018 - property 访问即断言
    with pytest.raises(NotImplementedError):
        saver.get(None)
    with pytest.raises(NotImplementedError):
        saver.prune(("t",))
    with pytest.raises(NotImplementedError):
        saver.get_delta_channel_history(config=None, channels=())
    with pytest.raises(NotImplementedError):
        saver.with_allowlist(())


def test_sqlite_saver_new_methods_fail_explicitly() -> None:
    """同上（真实现归 B15F1）。"""
    saver = SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))
    with pytest.raises(NotImplementedError):
        saver.config_specs  # noqa: B018
    with pytest.raises(NotImplementedError):
        saver.get(None)
    with pytest.raises(NotImplementedError):
        saver.prune(("t",))
    with pytest.raises(NotImplementedError):
        saver.get_delta_channel_history(config=None, channels=())
    with pytest.raises(NotImplementedError):
        saver.with_allowlist(())
