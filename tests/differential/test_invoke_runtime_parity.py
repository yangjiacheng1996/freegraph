# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""差分探针 · **B7F3 增量场景组**（D-148…D-152 · T068② / DD-18 · SC-028）。

**落点依据**：spec 增量节 §8（「落点 ``parity_probe.py`` 同款纪律 + 新文件
``tests/differential/test_invoke_runtime_parity.py``」）· contracts/
``upstream-parity.md`` §5.3（场景表 + D-148 复合判词口径）。

**纪律**（与 ``test_parity_probe.py`` 同款）：

* **上游缺席即 skip**（沿用 B5F2 · **不是失败**）；
* **判词三态**（``SAME`` / ``STRICTER`` / ``DIFF``）· STRICTER / DIFF MUST 带
  ``note``（词汇封闭自检见本文件末条用例）；
* **假 SAME == 0** —— D-148 是**复合判词**（形状 SAME + 能力边界 DIFF 项）⇒
  差异项**全部**是已登记偏离（X-7 / L-1 / L-3 / P-17）· **不入** SAME 投影且
  在 ``note`` 里逐字写明（§5.3 口径）；
* 编号 = **D-148…D-152**（⚠️ 2026-12-09 修复轮重编号：原拟 D-103…D-107 与
  B8F1 / B8F2 / B8F3 / B11F1 既有占用碰撞 · 原 D-104「键集对拍」与原地改写后
  的 D-94 重复 ⇒ 取消）。

**上游取证基线**（2026-12-09 · ``langgraph 1.2.11`` · venv 实跑）：StateGraph
节点声明 ``runtime`` 参数 ⇒ 收到 ``langgraph.runtime.Runtime``（8 字段 ·
``previous`` / ``store`` / ``run_id`` / ``thread_id`` 无会话时 ``None`` ·
``execution_info`` **真实填充**：``checkpoint_id`` / ``checkpoint_ns`` /
``task_id`` 为 uuid 形态 · ``node_first_attempt_time`` 为 float）⇒ D-148 的
投影对拍以此为据（原则 XI：行为断言须实测）。
"""

from __future__ import annotations

import dataclasses
import operator
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any, TypedDict

import pytest


# ─────────────────────────────────────────────────────────────────────────────
# 缺席即 skip（沿用 B5F2 纪律 · 与 test_parity_probe.py 同款）
# ─────────────────────────────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def upstream_version() -> str:
    """上游 ``langgraph`` 的已安装版本（**缺席 ⇒ skip** · 不是失败）。"""
    try:
        from importlib.metadata import version

        return version("langgraph")
    except Exception:  # pragma: no cover - 缺席即 skip 分支
        pytest.skip("上游 langgraph 缺席 ⇒ skip（B5F2「缺席即 skip」纪律）")


# ─────────────────────────────────────────────────────────────────────────────
# 场景载荷 schema（两侧同款）
# ─────────────────────────────────────────────────────────────────────────────


class _RtState(TypedDict):
    """D-148…D-151 载体 schema（仅 ``messages`` ⇒ 键集两侧逐字可比）。"""

    messages: Annotated[list, operator.add]


class _CounterState(TypedDict):
    """D-152 载体 schema（``counter`` = **归约型** int ⇒ 类型空值 ``0``）。"""

    messages: Annotated[list, operator.add]
    counter: Annotated[int, operator.add]


def _linear_builder(schema: Any, node: Callable[..., Any]) -> Any:
    """``START→a→END`` 单节点图（freegraph 侧）。"""
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(schema)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder.compile()


def _up_linear_builder(schema: Any, node: Callable[..., Any]) -> Any:
    """``START→a→END`` 单节点图（上游侧）。"""
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(schema)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder.compile()


# ─────────────────────────────────────────────────────────────────────────────
# D-148 · Runtime 注入字段对照（复合判词 · 自定义投影比较）
# ─────────────────────────────────────────────────────────────────────────────

_D148_NOTE = (
    "复合判词（contracts/upstream-parity.md §5.3）：**形状 SAME**（5 访问器同名 · "
    "execution_info 七字段同名 · context / store / previous / ei_thread_id / "
    "ei_run_id / ei_node_attempt / out_keys 两侧一致 · writer 两侧 callable）"
    "＋ **能力边界 DIFF 项如实注记** —— X-7：heartbeat / server_info / control "
    "不交付（上游 8 字段 · 平台向 /「付费专用」字段 · runtime.py:230-233）；"
    "L-1：checkpoint_ns 恒 \"\"（上游真实填充 · owner B27F1）；L-3："
    "node_first_attempt_time 恒 None（上游真实填充）"
    "⚠️ **2026-12-12 B29F1 销账**：L-3 该项已兑现 —— 填实 float"
    "（重试引擎接线 · 上游 _retry.py:585-612 同构 · 无策略亦无条件设置 · "
    "判据由 tests/runtime/test_b29f1_retry.py 承载 · 本 DIFF 项退役 · "
    "原文保留为历史 · 拆分而不删）；task_id 类型适配"
    "（freegraph int · 上游 str）；checkpoint_id 未挂 checkpointer 时 None"
    "（上游真实填充）。**假 SAME == 0**：全部差异项均为已登记偏离"
    "（X-7 / L-1 / L-3 / P-17）· 不入 SAME 投影且在本 note 逐字写明。"
)


def _fg_d148() -> dict[str, Any]:
    """freegraph 侧：声明 ``runtime`` 的节点收到注入 ⇒ 投影载荷。"""
    from freegraph.contracts import Runtime
    from freegraph.graph import END, START, StateGraph

    seen: list[Any] = []

    def a(state: dict[str, Any], runtime: Any) -> dict[str, Any]:
        seen.append(runtime)
        return {"messages": ["a"]}

    builder = StateGraph(_RtState)
    builder.add_node("a", a)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    out = builder.compile().invoke({"messages": []})

    rt = seen[0]
    assert isinstance(rt, Runtime), "freegraph 侧 MUST 注入 freegraph.contracts.Runtime"
    ei = rt.execution_info
    assert ei is not None
    return {
        "fields": sorted(f.name for f in dataclasses.fields(rt)),
        "context": rt.context,
        "store": rt.store,
        "previous": rt.previous,
        "writer_callable": callable(rt.stream_writer),
        "ei_fields": sorted(f.name for f in dataclasses.fields(ei)),
        "ei_thread_id": ei.thread_id,
        "ei_run_id": ei.run_id,
        "ei_node_attempt": ei.node_attempt,
        "out_keys": list(out),
    }


def _up_d148() -> dict[str, Any]:
    """上游侧：同场景 ⇒ 同形状投影载荷。"""
    from langgraph.graph import END, START, StateGraph
    from langgraph.runtime import Runtime

    seen: list[Any] = []

    def a(state: dict[str, Any], runtime: Any) -> dict[str, Any]:
        seen.append(runtime)
        return {"messages": ["a"]}

    builder = StateGraph(_RtState)
    builder.add_node("a", a)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    out = builder.compile().invoke({"messages": []})

    rt = seen[0]
    assert isinstance(rt, Runtime), "上游侧 MUST 注入 langgraph.runtime.Runtime"
    ei = rt.execution_info
    assert ei is not None, "上游 StateGraph 节点侧 execution_info 实跑填充（2026-12-09 取证）"
    return {
        "fields": sorted(f.name for f in dataclasses.fields(rt)),
        "context": rt.context,
        "store": rt.store,
        "previous": rt.previous,
        "writer_callable": callable(rt.stream_writer),
        "ei_fields": sorted(f.name for f in dataclasses.fields(ei)),
        "ei_thread_id": ei.thread_id,
        "ei_run_id": ei.run_id,
        "ei_node_attempt": ei.node_attempt,
        "out_keys": list(out),
    }


def _compare_d148(fg: dict[str, Any], up: dict[str, Any]) -> None:
    """D-148 投影比较（SAME 面逐字一致 + X-7 边界**精确**核对）。

    ⚠️ 2026-12-18 B30F1 增量（拆分而不删 · Q1=A）：``heartbeat`` 由「X-7 不交付」
    改判为交付（超时进度信号 · 缺省 no-op）⇒ freegraph 恰 **6** 字段 · 与上游 8 字段
    的差集恰为 ``{server_info, control}``。
    """
    # ① X-7 能力边界：freegraph 恰 6 字段 · 上游恰 8 字段 · 差集恰为剩余平台向两项
    assert len(fg["fields"]) == 6, fg["fields"]
    assert set(fg["fields"]) < set(up["fields"]), (fg["fields"], up["fields"])
    assert (
        set(up["fields"]) - set(fg["fields"])
        == {"server_info", "control"}
    ), set(up["fields"]) - set(fg["fields"])
    # ② SAME 投影：形状与可比值项两侧一致（差异项**不入**投影 · 见 note）
    for key in (
        "context",
        "store",
        "previous",
        "writer_callable",
        "ei_fields",
        "ei_thread_id",
        "ei_run_id",
        "ei_node_attempt",
        "out_keys",
    ):
        assert fg[key] == up[key], (key, fg[key], up[key])


# ─────────────────────────────────────────────────────────────────────────────
# D-149 · 回喂安全（FR-112 · 上游实测 E-5 同款）
# ─────────────────────────────────────────────────────────────────────────────


def _fg_d149() -> dict[str, Any]:
    from freegraph.graph import END, START, StateGraph

    builder = StateGraph(_RtState)
    builder.add_node("a", lambda state: {"messages": ["a"]})
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    app = builder.compile()
    out1 = app.invoke({"messages": []})
    out2 = app.invoke(out1)  # 原样回喂 ⇒ MUST NOT 抛错（FR-112）
    return {"out1": out1, "out2": out2}


def _up_d149() -> dict[str, Any]:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(_RtState)
    builder.add_node("a", lambda state: {"messages": ["a"]})
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    app = builder.compile()
    out1 = app.invoke({"messages": []})
    out2 = app.invoke(out1)
    return {"out1": out1, "out2": out2}


# ─────────────────────────────────────────────────────────────────────────────
# D-150 · 挂起/恢复轮注入（FR-109 · 重跑轮经同一注入点）
# ─────────────────────────────────────────────────────────────────────────────


def _fg_d150() -> dict[str, Any]:
    from freegraph.contracts import Command, Runtime
    from freegraph.graph import END, START, StateGraph, interrupt
    from freegraph.persistence import MemorySaver

    seen: list[Any] = []
    answers: list[Any] = []

    def asker(state: dict[str, Any], runtime: Any) -> dict[str, Any]:
        seen.append(runtime)
        answer = interrupt("approve?")
        answers.append(answer)
        return {"messages": [f"answer={answer}"]}

    builder = StateGraph(_RtState)
    builder.add_node("ask", asker)
    builder.add_edge(START, "ask")
    builder.add_edge("ask", END)
    app = builder.compile(checkpointer=MemorySaver())
    config = {"configurable": {"thread_id": "d150-fg"}}
    first = app.invoke({"messages": []}, config)
    assert "__interrupt__" in first
    second = app.invoke(Command(resume="yes"), config)
    assert all(isinstance(r, Runtime) for r in seen), "重跑轮 MUST 经同一注入点（FR-109）"
    return {
        "rounds": len(seen),
        "all_runtime": True,
        "answers": answers,
        "final_messages": second["messages"],
    }


def _up_d150() -> dict[str, Any]:
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.runtime import Runtime
    from langgraph.types import Command, interrupt

    seen: list[Any] = []
    answers: list[Any] = []

    def asker(state: dict[str, Any], runtime: Any) -> dict[str, Any]:
        seen.append(runtime)
        answer = interrupt("approve?")
        answers.append(answer)
        return {"messages": [f"answer={answer}"]}

    builder = StateGraph(_RtState)
    builder.add_node("ask", asker)
    builder.add_edge(START, "ask")
    builder.add_edge("ask", END)
    app = builder.compile(checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "d150-up"}}
    first = app.invoke({"messages": []}, config)
    assert "__interrupt__" in first
    second = app.invoke(Command(resume="yes"), config)
    assert all(isinstance(r, Runtime) for r in seen)
    return {
        "rounds": len(seen),
        "all_runtime": True,
        "answers": answers,
        "final_messages": second["messages"],
    }


# ─────────────────────────────────────────────────────────────────────────────
# D-151 · 未声明 runtime 的节点 ⇒ 零侵入（两侧逐字一致）
# ─────────────────────────────────────────────────────────────────────────────


def _fg_d151() -> dict[str, Any]:
    app = _linear_builder(_RtState, lambda state: {"messages": ["a"]})
    return {"out": app.invoke({"messages": ["seed"]})}


def _up_d151() -> dict[str, Any]:
    app = _up_linear_builder(_RtState, lambda state: {"messages": ["a"]})
    return {"out": app.invoke({"messages": ["seed"]})}


# ─────────────────────────────────────────────────────────────────────────────
# D-152 · 未写**归约型** key ⇒ 两侧键集对拍（E-11 · 类型空值均保留）
# ─────────────────────────────────────────────────────────────────────────────


def _fg_d152() -> dict[str, Any]:
    app = _linear_builder(_CounterState, lambda state: {"messages": ["a"]})
    out = app.invoke({"messages": ["seed"]})  # counter 从未被写
    return {
        "keys": list(out),
        "counter": out["counter"],
        "messages": out["messages"],
    }


def _up_d152() -> dict[str, Any]:
    app = _up_linear_builder(_CounterState, lambda state: {"messages": ["a"]})
    out = app.invoke({"messages": ["seed"]})
    return {
        "keys": list(out),
        "counter": out["counter"],
        "messages": out["messages"],
    }


# ─────────────────────────────────────────────────────────────────────────────
# 场景注册表（判词三态 · compare 为**可选字段** —— B14F1 R-8 模式 ·
# 缺省 None ⇒ 载荷**逐字相等**比较；D-148 复合判词用自定义投影比较）
# ─────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class RuntimeParityScenario:
    """一个增量差分场景（``fg`` / ``up`` 各返回**投影载荷** dict）。"""

    scenario_id: str
    name: str
    verdict: str
    note: str
    fg: Callable[[], dict[str, Any]]
    up: Callable[[], dict[str, Any]]
    #: **可选字段**（缺省 ``None`` ⇒ 两侧载荷逐字相等）—— 复合判词（D-148）用
    #: 自定义比较（SAME 面逐字一致 + 已登记差异项在 ``note`` 如实注记）。
    compare: Callable[[dict[str, Any], dict[str, Any]], None] | None = None


RUNTIME_SCENARIOS: tuple[RuntimeParityScenario, ...] = (
    RuntimeParityScenario(
        "D-148", "Runtime 注入字段对照", "SAME", _D148_NOTE, _fg_d148, _up_d148,
        _compare_d148,
    ),
    RuntimeParityScenario("D-149", "回喂安全", "SAME", "", _fg_d149, _up_d149),
    RuntimeParityScenario("D-150", "恢复轮注入", "SAME", "", _fg_d150, _up_d150),
    RuntimeParityScenario("D-151", "未声明节点零侵入", "SAME", "", _fg_d151, _up_d151),
    RuntimeParityScenario("D-152", "未写归约型键集对拍", "SAME", "", _fg_d152, _up_d152),
)


# ─────────────────────────────────────────────────────────────────────────────
# 用例
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "scenario", RUNTIME_SCENARIOS, ids=[s.scenario_id for s in RUNTIME_SCENARIOS]
)
def test_runtime_parity_scenario(upstream_version: str, scenario: RuntimeParityScenario) -> None:
    """同场景对跑 ⇒ 按判词比较（SAME ⇒ 投影/载荷一致 · 缺席即 skip 由 fixture 承担）。"""
    fg = scenario.fg()
    up = scenario.up()
    if scenario.compare is None:
        assert fg == up, (
            f"{scenario.scenario_id}（{scenario.name}）判词 SAME ⇒ 两侧载荷 MUST 逐字一致："
            f"fg={fg!r} ≠ up={up!r}"
        )
    else:
        scenario.compare(fg, up)


def test_verdict_vocabulary_is_closed_and_d148_note_complete() -> None:
    """**词汇封闭 + 复合判词完整性**（与 ``test_parity_probe.py`` 同款纪律）。"""
    for scenario in RUNTIME_SCENARIOS:
        assert scenario.verdict in {"SAME", "STRICTER", "DIFF"}, scenario
        if scenario.verdict in {"STRICTER", "DIFF"}:
            assert scenario.note, f"{scenario.scenario_id} MUST 带理由（note）"
    # D-148 = 复合判词 ⇒ note MUST 逐字写明全部已登记差异项（假 SAME == 0 的守卫）
    d148 = next(s for s in RUNTIME_SCENARIOS if s.scenario_id == "D-148")
    assert d148.compare is not None
    for token in ("X-7", "L-1", "L-3", "heartbeat", "server_info", "control"):
        assert token in d148.note, token
    # 分布自检：共 5 条 · 全 SAME（D-148 的 DIFF 项以 note 注记 · 不占判词位）
    assert len(RUNTIME_SCENARIOS) == 5
    assert {s.scenario_id for s in RUNTIME_SCENARIOS} == {
        "D-148",
        "D-149",
        "D-150",
        "D-151",
        "D-152",
    }
