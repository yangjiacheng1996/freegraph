# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B2F1 · 2026-12-04 v1.0 契约完整性增量 —— 编译产物新参数的**向后兼容**与**显式失败**。

覆盖 tasks **T070**（spec SC-024 / FR-204 · research **D-26 / D-27**）：

① **向后兼容**：不带新参数的既有调用形态（``stream`` / ``get_state`` /
   ``update_state``）行为与改前一致（additive 关键字参数 · 零破坏）；
② **显式失败**：传**非缺省值**（``version="v2"`` / ``subgraphs=True`` /
   ``task_id=...``）抛 ``NotImplementedError`` 且**消息含 owner 名**
   （``B8F2`` / ``B15F1`` / ``B16F1`` · D-27 · 协议 ≡ 运行期一致）；
   ⚠️ **2026-12-10 B8F2 增量翻转（R-19 / R-20 · 拆分而不删）**：``stream`` 的
   ``version="v2"``（FR-038 统一信封）与 ``subgraphs=True``（FR-039 穿透）**已兑现**
   ⇒ 该两项的「显式失败」判据**由 T-6 销账作废**，改为断言真实行为；
   ``get_state(subgraphs=)`` / ``update_state(task_id=)`` 仍显式失败（owner =
   B15F1(+B27F1) / B16F1 · **本轮不动**）；
③ **既有 saver 仍满足协议**：``MemorySaver`` / ``SqliteSaver`` 的
   ``isinstance(..., Checkpointer)`` 为真（协议扩为十三后由**过渡 stub** 保住
   结构判定 · D-26），且调用四个普通新方法**显式失败**（非静默）；
   ``config_specs``（property）的 stub 为**上游缺省同款** ``return []``
   （2026-12-06 CI 修复 · D-26 补记——CPython 3.11 的 isinstance 会触发
   实例级 property getter，抛异常会炸掉 ``compile()``）。

**MUST NOT** 在本文件断言任何**行为实现**（``version="v2"`` 信封 / 子图穿透 /
``task_id`` 精确写入归 B8F2 / B15F1+B27F1 / B16F1）。
"""

from __future__ import annotations

import operator
import sqlite3
from typing import Annotated, TypedDict

import pytest

from freegraph.contracts import Checkpointer, RunConfig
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


# ── ② 非缺省值：stream 的 version/subgraphs 已兑现（B8F2 增量翻转）；
#    get_state 已兑现（B27F1 T020 增量翻转 · 2026-12-15 · 拆分而不删）；
#    update_state 仍显式失败（owner = B16F1 · 不动） ──


def test_stream_version_v2_now_produces_unified_envelope() -> None:
    """⚠️ **2026-12-10 B8F2 增量翻转（R-19 · 拆分而不删）**：原断言为
    ``version="v2"`` ⇒ ``NotImplementedError(match="B8F2")``（B2F1 增量 D-27
    显式失败判据），**由 T-6 销账作废**（B8F2 已兑现统一信封）⇒ 改断言真实
    行为（FR-038 · SC-024 · IS-26）：v2 统一信封键集（values 六键 / 其余五键）。

    **替换不弱于原断言**（宪法 v1.14.0）：原「显式失败」是行为留空的占位判据，
    现改为**正面断言确切键集 + 根命名空间**（更具体、更强）。
    """
    compiled = _compiled()
    events = list(compiled.stream({"log": []}, {"thread_id": "t"}, version="v2"))
    assert events, "version='v2' 应产出事件（已兑现 · 不再 NotImplementedError）"
    values_keys = {"type", "ns", "data", "interrupts", "run_id", "thread_id"}
    other_keys = {"type", "ns", "data", "run_id", "thread_id"}
    for e in events:
        assert set(e) in (values_keys, other_keys), f"v2 信封键集不符：{set(e)}"
        assert e["ns"] == (), "根图命名空间应为空元组"


def test_stream_subgraphs_true_now_yields_ns_envelope_tuples() -> None:
    """⚠️ **2026-12-10 B8F2 增量翻转（R-20 · 拆分而不删）**：原断言为
    ``subgraphs=True`` ⇒ ``NotImplementedError(match="B8F2")``（B2F1 增量 D-27），
    **由 T-6 销账作废**（B8F2 已兑现穿透机制 · 裁定 13 机制就绪）⇒ 改断言真实
    行为（FR-039 · SC-025 · IS-28）：v1 + subgraphs ⇒ ``(ns, 信封)`` 二元组 ·
    根 ``ns=()`` · 信封恰四键。

    **替换不弱于原断言**（宪法 v1.14.0）：改为正面断言二元组形态 + 信封键集。
    """
    compiled = _compiled()
    events = list(compiled.stream({"log": []}, {"thread_id": "t"}, subgraphs=True))
    assert events, "subgraphs=True 应产出事件（机制就绪 · 不再 NotImplementedError）"
    for e in events:
        assert isinstance(e, tuple) and len(e) == 2, f"应为 (ns, 信封) 二元组：{e!r}"
        ns, env = e
        assert ns == (), "根图命名空间应为空元组"
        assert set(env) == {"stream_mode", "payload", "run_id", "thread_id"}, (
            f"内层信封应恰为 v1 四键：{set(env)}"
        )


def test_get_state_subgraphs_non_default_raises_with_owner() -> None:
    # ⚠️ **2026-12-15 B27F1 增量兑现（T020 · RED-3 · 拆分而不删）**：原断言为
    # ``NotImplementedError(match="B15F1")``（B2F1 增量 D-27 家族的显式失败
    # 指向 owner）—— 守卫已**替换**为真实行为：``subgraphs=True`` ⇒ 子图
    # 聚合（task.state 挂载 · 递归 · 上游 ``main.py:1392-1466`` 母版对位）。
    # 本用例图**无子图节点** ⇒ 零开销路径原样返回（子图聚合判据由
    # ``tests/differential`` D-11 与 e2e 用例组承载）。
    # **替换不弱于原断言**（宪法 v1.14.0）：原「显式失败」是行为留空的占位
    # 判据，现改为**正面断言真实快照 + tasks 结构**（更具体、更强）。
    compiled = _compiled()
    compiled.invoke({"log": []}, {"thread_id": "t"})
    snapshot = compiled.get_state({"thread_id": "t"}, subgraphs=True)
    assert snapshot is not None
    assert snapshot.next == ()  # 终态
    assert all(task.state is None for task in snapshot.tasks)


def test_update_state_task_id_non_default_raises_with_owner() -> None:
    # ⚠️ **2026-12-11 B16F1 增量兑现（FR-027 · RED-Δ3 · 拆分而不删）**：原断言为
    # ``NotImplementedError(match="B16F1")``（B2F1 增量的显式失败指向 owner）——
    # 守卫已**替换**为真实行为：``task_id`` = 不透明 ``str`` 归属键（上游同款 ·
    # 无存在性校验 · ``main.py:1963-1969``）；断言翻转为「接受 + 归属标记」。
    # 测试名为历史标签（同 ``test_method_set_is_exactly_six`` 纪律）。
    # 本用例 thread "t" 无快照 ⇒ fresh ⇒ 入口点归属 ⇒ ``as_node`` 记 ``None``。
    compiled = _compiled()
    result = compiled.update_state(
        {"thread_id": "t"}, {"log": []}, task_id="task-1"
    )
    snapshot = compiled.get_state(result)
    assert snapshot is not None
    assert snapshot.metadata.get("_freegraph_task_writes") == (
        (None, "task-1"),
    )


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
        "协议扩为十三后 MemorySaver MUST 仍满足协议（B14F1 增量已交付十三法真实现）"
    )
    for name in _NEW_FIVE:
        # ⚠️ 用**类级**存在性检查：``config_specs`` 是 property，
        # ``hasattr(saver, ...)`` 会触发 getter（B14F1 增量前为 stub、
        # 现返回上游缺省同款 []）⇒ 类级检查最稳。
        assert hasattr(type(saver), name), f"MemorySaver MUST 有方法：{name}"


def test_sqlite_saver_still_satisfies_checkpointer_protocol() -> None:
    saver = SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))
    assert isinstance(saver, Checkpointer), (
        "协议扩为十三后 SqliteSaver MUST 仍满足协议"
        "（真实现已交付 · 2026-12-08 B15F1 增量 · spec 裁定 15）"
    )
    for name in _NEW_FIVE:
        # ⚠️ 措辞订正（B15F1 增量 2026-12-08 · RED-21）：原「过渡 stub」措辞
        # 已过期 ⇒ 五新法真实现已交付（拆分而不删 · 断言本身不变）。
        assert hasattr(type(saver), name), f"SqliteSaver MUST 有方法：{name}"


def test_memory_saver_new_methods_fail_explicitly() -> None:
    """B14F1 增量（2026-12-07 · RED-15 拆分而不删）：五新法的**真实现已兑现**
    （裁定 14 · 甲档上游同构 / 乙档自研 · X-09）⇒ 原判据「显式
    ``NotImplementedError``」**作废**，改为断言「各有真实现」：

    * ``config_specs == []``（**保持原断言不动** · 上游缺省同构 · D-26 补记：
      property getter 抛异常会炸 ``runtime_checkable`` 的 isinstance）；
    * ``get`` ⇒ 委托 ``get_tuple``：未命中 ⇒ ``None``（不抛 · FR-102）；
    * ``prune`` ⇒ 两策略生效 + **保守缺省**（``delta_channels`` 键缺席 ⇒
      跳过该线程 · FR-106 / FR-107）；
    * ``get_delta_channel_history`` ⇒ ``{writes, seed?}`` 形状（空 ``channels``
      ⇒ ``{}`` · FR-108）；
    * ``with_allowlist`` ⇒ 空清单 ⇒ ``self``（FR-109）。

    完整行为套件见 ``tests/persistence/test_memory_saver.py``（T102 / T106）。
    """
    saver = MemorySaver()
    assert saver.config_specs == [], (
        "config_specs MUST 返回上游缺省同款 []（3.11 兼容 · D-26 补记 · 真实现=缺省）"
    )
    # get：未命中 ⇒ None（不抛）· 命中 ⇒ StateSnapshot
    cfg = RunConfig(thread_id="t-increment")
    assert saver.get(cfg) is None
    returned = saver.put(cfg, values={"x": 1}, metadata={})
    snapshot = saver.get(returned)
    assert snapshot is not None and snapshot.values == {"x": 1}
    # prune：空 thread_ids ⇒ 无操作；未知线程 ⇒ 无操作（不抛）
    assert saver.prune(()) is None
    assert saver.prune(("no-such-thread",)) is None
    # get_delta_channel_history：空 channels ⇒ {}（上游同款早退）
    assert saver.get_delta_channel_history(config=cfg, channels=()) == {}
    # with_allowlist：空清单 ⇒ self（上游同款早退）
    assert saver.with_allowlist(()) is saver



def test_sqlite_saver_new_methods_fail_explicitly() -> None:
    """B15F1 增量（2026-12-08 · RED-20 拆分而不删）：五新法的**真实现已兑现**
    （spec 裁定 15 · 甲档上游同构 / 乙档自研 · 沿 B14F1 X-09 判词 · 语义母版 =
    ``MemorySaver``）⇒ 原判据「显式 ``NotImplementedError``」**作废**，改为
    断言「各有真实现」：

    * ``config_specs == []``（**保持原断言不动** · 上游缺省同构 · D-26 补记：
      property getter 抛异常会炸 ``runtime_checkable`` 的 isinstance）；
    * ``get`` ⇒ 委托 ``get_tuple``：未命中 ⇒ ``None``（不抛 · FR-102）；
    * ``prune`` ⇒ 两策略生效 + **保守缺省**（``delta_channels`` 键缺席 ⇒
      跳过该线程 · FR-106 / FR-107）；
    * ``get_delta_channel_history`` ⇒ ``{writes, seed?}`` 形状（空 ``channels``
      ⇒ ``{}`` · FR-108）；
    * ``with_allowlist`` ⇒ 空清单 ⇒ ``self``（FR-109）。

    完整六法行为套件见 ``tests/persistence/test_sqlite_saver_thirteen.py``。
    """
    saver = SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))
    assert saver.config_specs == [], (
        "config_specs MUST 返回上游缺省同款 []（3.11 兼容 · D-26 补记 · 真实现=缺省）"
    )
    # get：未命中 ⇒ None（不抛）· 命中 ⇒ StateSnapshot
    cfg = RunConfig(thread_id="t-sqlite-increment")
    assert saver.get(cfg) is None
    returned = saver.put(cfg, values={"x": 1}, metadata={})
    snapshot = saver.get(returned)
    assert snapshot is not None and snapshot.values == {"x": 1}
    # prune：空 thread_ids ⇒ 无操作；未知线程 ⇒ 无操作（不抛）
    assert saver.prune(()) is None
    assert saver.prune(("no-such-thread",)) is None
    # get_delta_channel_history：空 channels ⇒ {}（上游同款早退）
    assert saver.get_delta_channel_history(config=cfg, channels=()) == {}
    # with_allowlist：空清单 ⇒ self（上游同款早退）
    assert saver.with_allowlist(()) is saver
