# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · 差分场景组（T021 US1 · T025 US2 · T028 US3 · T033 US4 · T038 US5）。

覆盖：D-01…D-06 · D-26（US1 重试）· D-07/D-08/D-10（US2 错误钩子）·
D-11/D-12（US3 超时）。⚠️ **D-09（handler 自身重试 · 缺省继承）后移 T038**
（依赖 US5/T035 ``set_node_defaults`` 适用矩阵 · 实施轮修订登记 · 拆分而不删）。

⚠️ **2026-12-12 T033/T038 增量**：+D-14/D-15（US4 缓存三态 / 键派生 · 上游侧
显式注入 ``InMemoryCache``）· +D-09/D-16（后移承接 · US5 矩阵）· +D-17…D-21
（US5 defaults 矩阵 / sequence / 六关键字）。

⚠️ **2026-12-13 T041 增量**：+D-23（US6 ``trace_policy`` payload 变换对位 ·
上游侧 = langchain callback ``on_chain_start``/``on_chain_end`` 捕获面 ·
freegraph 侧 = ``compile(tracer=sink)`` 记录面）。

⚠️ **2026-12-13 T044 增量**：+D-22（US7 ``input_schema`` 收窄键集 + mapper
形态对位 · dict vs 模型实例 · 图级承接探针判词登记）。

⚠️ **2026-12-13 T047 增量**：+D-13/D-24（US8 GAP-1 · ``Send.timeout`` 安全网
拒绝 / 正常执行对位 · 生效解析结构登记归 B30F1）。**X-05 偏离登记**（D-16 承载）：
上游把**失败节点的 error-channel writes** 也经 ``put_writes`` ⇒ ``cache.set``
入缓存（实测探针 · ``_loop.py:1610-1623`` + ``schedule_error_handler`` error
持久化面）⇒ 同输入二次调用命中 ⇒ 节点跳过 ⇒ 结果退化（实测 ``None``）；
freegraph **不复现**（spec I-11「失败不写」= 发起者已批准契约 · 且 freegraph
无 ``__error__`` channel writes 结构面 · 结构差异 · 详见
``harness/verification/B29F1/manual-verification.md`` §5）。

**上游缺席 ⇒ 整文件 skip**（B5F2 纪律 · 模块级 ``pytest.importorskip``）。

**双侧确定性**（research R-10）：进程级 patch ``time.sleep`` / ``random.uniform``
（上游侧 · ``langgraph/pregel/_retry.py:671-674`` 均模块属性调用 · call-time
解析可 patch）+ ``freegraph.runtime._retry._sleep`` / ``_uniform``（freegraph 侧
模块 seam · 同捕获列表 / 同定值）⇒ 间隔序列逐项对比可行 · 零真等 · 零随机面。

判词：SAME（逐字一致）—— 判词登记落本 docstring 与
``harness/verification/B29F1/manual-verification.md``。
"""

from __future__ import annotations

import random
import time
from typing import Any

import pytest

lg_graph = pytest.importorskip("langgraph.graph")
lg_types = pytest.importorskip("langgraph.types")

from freegraph.contracts import RetryPolicy as FGRetryPolicy  # noqa: E402
from freegraph.graph import END as FG_END  # noqa: E402
from freegraph.graph import START as FG_START  # noqa: E402
from freegraph.graph import StateGraph as FGStateGraph  # noqa: E402

import operator
from typing import Annotated, TypedDict


class _State(TypedDict):
    """两侧共享 schema（B28F1 同款 · freegraph ``parse_state_schema`` 需 TypedDict）。"""

    log: Annotated[list, operator.add]


_CONFIG: dict[str, Any] = {"max_concurrency": 1}


def _patch_seams(monkeypatch: pytest.MonkeyPatch, *, uniform_value: float = 0.0):
    """双侧 seam 注入：同捕获列表 + 同定值（返回 sleeps 捕获列表）。"""
    sleeps: list[float] = []
    monkeypatch.setattr(time, "sleep", sleeps.append)
    monkeypatch.setattr(random, "uniform", lambda a, b: uniform_value)
    import freegraph.runtime._retry as fg_retry

    monkeypatch.setattr(fg_retry, "_sleep", sleeps.append)
    monkeypatch.setattr(fg_retry, "_uniform", lambda a, b: uniform_value)
    return sleeps


# ─────────────────────────────────────────────────────────────────────────────
# D-01 · 重试成功路径（前 2 败 ConnectionError 后成 · max_attempts=3）
# ─────────────────────────────────────────────────────────────────────────────


def test_d01_retry_success_path(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    calls = {"fg": 0, "lg": 0}

    def make(side: str):
        def node(state: dict) -> dict:
            calls[side] += 1
            if calls[side] < 3:
                raise ConnectionError("transient")
            return {"log": ["ok"]}

        return node

    fg = FGStateGraph(_State)
    fg.add_node("n", make("fg"), retry_policy=FGRetryPolicy(max_attempts=3))
    fg.add_edge(FG_START, "n")
    fg.add_edge("n", FG_END)
    lg = lg_graph.StateGraph(_State)
    lg.add_node("n", make("lg"), retry_policy=lg_types.RetryPolicy(max_attempts=3))
    lg.add_edge(lg_graph.START, "n")
    lg.add_edge("n", lg_graph.END)

    r_fg = fg.compile().invoke({}, _CONFIG)
    r_lg = lg.compile().invoke({}, _CONFIG)
    assert calls["fg"] == 3, calls
    assert calls["lg"] == 3, calls
    assert r_fg == r_lg == {"log": ["ok"]}  # 判词 SAME · 最终状态一致


# ─────────────────────────────────────────────────────────────────────────────
# D-02 · 重试耗尽透传（持续失败 · 无 handler）
# ─────────────────────────────────────────────────────────────────────────────


def test_d02_retry_exhaustion_passthrough(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    calls = {"fg": 0, "lg": 0}

    def make(side: str):
        def node(state: dict) -> dict:
            calls[side] += 1
            raise ConnectionError("boom")

        return node

    fg = FGStateGraph(_State)
    fg.add_node("n", make("fg"), retry_policy=FGRetryPolicy(max_attempts=3))
    fg.add_edge(FG_START, "n")
    fg.add_edge("n", FG_END)
    lg = lg_graph.StateGraph(_State)
    lg.add_node("n", make("lg"), retry_policy=lg_types.RetryPolicy(max_attempts=3))
    lg.add_edge(lg_graph.START, "n")
    lg.add_edge("n", lg_graph.END)

    with pytest.raises(ConnectionError) as e_fg:
        fg.compile().invoke({}, _CONFIG)
    with pytest.raises(ConnectionError) as e_lg:
        lg.compile().invoke({}, _CONFIG)
    assert calls == {"fg": 3, "lg": 3}, calls  # 尝试 == max_attempts
    assert str(e_fg.value) == str(e_lg.value) == "boom"  # 消息透传不包装
    assert type(e_fg.value) is type(e_lg.value)  # 判词 SAME


# ─────────────────────────────────────────────────────────────────────────────
# D-03 · 退避间隔序列（确定性注入 · jitter 加性面）
# ─────────────────────────────────────────────────────────────────────────────


def test_d03_backoff_interval_sequence(monkeypatch) -> None:
    sleeps = _patch_seams(monkeypatch, uniform_value=0.0)
    calls = {"fg": 0, "lg": 0}

    def make(side: str):
        def node(state: dict) -> dict:
            calls[side] += 1
            raise ConnectionError("x")

        return node

    policy_kwargs = dict(
        initial_interval=0.5, backoff_factor=2.0, max_interval=128.0,
        max_attempts=4, jitter=False,
    )
    fg = FGStateGraph(_State)
    fg.add_node("n", make("fg"), retry_policy=FGRetryPolicy(**policy_kwargs))
    fg.add_edge(FG_START, "n")
    fg.add_edge("n", FG_END)
    lg = lg_graph.StateGraph(_State)
    lg.add_node("n", make("lg"), retry_policy=lg_types.RetryPolicy(**policy_kwargs))
    lg.add_edge(lg_graph.START, "n")
    lg.add_edge("n", lg_graph.END)

    fg_sleeps: list[float] = []
    lg_sleeps: list[float] = []
    # 分段捕获：先 freegraph（seams 已指向 sleeps 列表）
    with pytest.raises(ConnectionError):
        fg.compile().invoke({}, _CONFIG)
    fg_sleeps.extend(sleeps)
    sleeps.clear()
    with pytest.raises(ConnectionError):
        lg.compile().invoke({}, _CONFIG)
    lg_sleeps.extend(sleeps)

    assert calls == {"fg": 4, "lg": 4}, calls
    # 判词 SAME · 间隔序列 == min(max, initial × factor^(n-1))：[0.5, 1.0, 2.0]
    assert fg_sleeps == [0.5, 1.0, 2.0]
    assert lg_sleeps == [0.5, 1.0, 2.0]
    assert fg_sleeps == lg_sleeps


def test_d03b_jitter_additive_face(monkeypatch) -> None:
    # jitter 怪癖 = 加性 uniform(0,1)（上游 :671-673 · 定值 0.7 ⇒ 间隔 = interval + 0.7）
    sleeps = _patch_seams(monkeypatch, uniform_value=0.7)
    calls = {"fg": 0, "lg": 0}

    def make(side: str):
        def node(state: dict) -> dict:
            calls[side] += 1
            raise ConnectionError("x")

        return node

    fg = FGStateGraph(_State)
    fg.add_node("n", make("fg"), retry_policy=FGRetryPolicy(initial_interval=0.5, max_attempts=2))
    fg.add_edge(FG_START, "n")
    fg.add_edge("n", FG_END)
    lg = lg_graph.StateGraph(_State)
    lg.add_node("n", make("lg"), retry_policy=lg_types.RetryPolicy(initial_interval=0.5, max_attempts=2))
    lg.add_edge(lg_graph.START, "n")
    lg.add_edge("n", lg_graph.END)

    with pytest.raises(ConnectionError):
        fg.compile().invoke({}, _CONFIG)
    fg_sleeps = list(sleeps)
    sleeps.clear()
    with pytest.raises(ConnectionError):
        lg.compile().invoke({}, _CONFIG)
    lg_sleeps = list(sleeps)

    assert fg_sleeps == [pytest.approx(1.2)], fg_sleeps  # 0.5 + 0.7（加性怪癖）
    assert lg_sleeps == [pytest.approx(1.2)], lg_sleeps
    assert calls == {"fg": 2, "lg": 2}


# ─────────────────────────────────────────────────────────────────────────────
# D-04 · 不可重试异常（排除清单类 · 默判）⇒ 首败立即透传 · 零重试
# ─────────────────────────────────────────────────────────────────────────────


def test_d04_non_retryable_immediate(monkeypatch) -> None:
    sleeps = _patch_seams(monkeypatch)
    calls = {"fg": 0, "lg": 0}

    def make(side: str):
        def node(state: dict) -> dict:
            calls[side] += 1
            raise ValueError("nope")

        return node

    fg = FGStateGraph(_State)
    fg.add_node("n", make("fg"), retry_policy=FGRetryPolicy(max_attempts=5))
    fg.add_edge(FG_START, "n")
    fg.add_edge("n", FG_END)
    lg = lg_graph.StateGraph(_State)
    lg.add_node("n", make("lg"), retry_policy=lg_types.RetryPolicy(max_attempts=5))
    lg.add_edge(lg_graph.START, "n")
    lg.add_edge("n", lg_graph.END)

    with pytest.raises(ValueError):
        fg.compile().invoke({}, _CONFIG)
    with pytest.raises(ValueError):
        lg.compile().invoke({}, _CONFIG)
    assert calls == {"fg": 1, "lg": 1}, calls
    assert sleeps == []  # 零退避


# ─────────────────────────────────────────────────────────────────────────────
# D-05 · retry_on 三形态（子类 / 序列 / callable）+ 非法形态 TypeError 文案
# ─────────────────────────────────────────────────────────────────────────────


class _MyError(Exception):
    pass


def _run_form(retry_on: Any) -> tuple[int, int]:
    calls = {"fg": 0, "lg": 0}

    def make(side: str):
        def node(state: dict) -> dict:
            calls[side] += 1
            raise _MyError("x")

        return node

    fg = FGStateGraph(_State)
    fg.add_node("n", make("fg"), retry_policy=FGRetryPolicy(max_attempts=2, retry_on=retry_on))
    fg.add_edge(FG_START, "n")
    fg.add_edge("n", FG_END)
    lg = lg_graph.StateGraph(_State)
    lg.add_node("n", make("lg"), retry_policy=lg_types.RetryPolicy(max_attempts=2, retry_on=retry_on))
    lg.add_edge(lg_graph.START, "n")
    lg.add_edge("n", lg_graph.END)
    for app in (fg, lg):
        with pytest.raises(_MyError):
            app.compile().invoke({}, _CONFIG)
    return calls["fg"], calls["lg"]


def test_d05_retry_on_forms(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    assert _run_form(_MyError) == (2, 2)  # 子类形态
    assert _run_form((_MyError, KeyError)) == (2, 2)  # 序列形态
    assert _run_form(lambda e: isinstance(e, _MyError)) == (2, 2)  # callable 形态


def test_d05b_invalid_form_message_verbatim(monkeypatch) -> None:
    _patch_seams(monkeypatch)

    def node(state: dict) -> dict:
        raise ConnectionError("x")

    fg = FGStateGraph(_State)
    fg.add_node("n", node, retry_policy=FGRetryPolicy(max_attempts=2, retry_on=42))
    fg.add_edge(FG_START, "n")
    fg.add_edge("n", FG_END)
    lg = lg_graph.StateGraph(_State)
    lg.add_node("n", node, retry_policy=lg_types.RetryPolicy(max_attempts=2, retry_on=42))
    lg.add_edge(lg_graph.START, "n")
    lg.add_edge("n", lg_graph.END)

    with pytest.raises(TypeError) as e_fg:
        fg.compile().invoke({}, _CONFIG)
    with pytest.raises(TypeError) as e_lg:
        lg.compile().invoke({}, _CONFIG)
    assert str(e_fg.value) == str(e_lg.value)  # 判词 SAME · 文案逐字
    assert "retry_on must be an Exception class" in str(e_fg.value)


# ─────────────────────────────────────────────────────────────────────────────
# D-06 · 多策略首中即停
# ─────────────────────────────────────────────────────────────────────────────


def test_d06_multi_policy_first_match(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    calls = {"fg": 0, "lg": 0}

    def make(side: str):
        def node(state: dict) -> dict:
            calls[side] += 1
            raise ConnectionError("x")

        return node

    fg = FGStateGraph(_State)
    fg.add_node(
        "n",
        make("fg"),
        retry_policy=[
            FGRetryPolicy(retry_on=ValueError, max_attempts=9),  # 首序 · 不命中
            FGRetryPolicy(retry_on=ConnectionError, max_attempts=2),  # 命中
        ],
    )
    fg.add_edge(FG_START, "n")
    fg.add_edge("n", FG_END)
    lg = lg_graph.StateGraph(_State)
    lg.add_node(
        "n",
        make("lg"),
        retry_policy=[
            lg_types.RetryPolicy(retry_on=ValueError, max_attempts=9),
            lg_types.RetryPolicy(retry_on=ConnectionError, max_attempts=2),
        ],
    )
    lg.add_edge(lg_graph.START, "n")
    lg.add_edge("n", lg_graph.END)

    with pytest.raises(ConnectionError):
        fg.compile().invoke({}, _CONFIG)
    with pytest.raises(ConnectionError):
        lg.compile().invoke({}, _CONFIG)
    assert calls == {"fg": 2, "lg": 2}, calls  # 命中策略的 max_attempts 生效


# ─────────────────────────────────────────────────────────────────────────────
# D-26 · 尝试次数可观测性（node_attempt 逐尝试推进 + first_attempt_time 恒定）
# ─────────────────────────────────────────────────────────────────────────────


def test_d26_node_attempt_observability(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    seen: dict[str, list[Any]] = {"fg": [], "lg": []}

    def make(side: str):
        def node(state: dict, runtime: Any) -> dict:
            ei = runtime.execution_info
            seen[side].append(
                (ei.node_attempt, ei.node_first_attempt_time is None)
            )
            if len(seen[side]) < 3:
                raise ConnectionError("x")
            return {"log": ["ok"]}

        return node

    fg = FGStateGraph(_State)
    fg.add_node("n", make("fg"), retry_policy=FGRetryPolicy(max_attempts=3))
    fg.add_edge(FG_START, "n")
    fg.add_edge("n", FG_END)
    lg = lg_graph.StateGraph(_State)
    lg.add_node("n", make("lg"), retry_policy=lg_types.RetryPolicy(max_attempts=3))
    lg.add_edge(lg_graph.START, "n")
    lg.add_edge("n", lg_graph.END)

    fg.compile().invoke({}, _CONFIG)
    lg.compile().invoke({}, _CONFIG)

    # 判词 SAME · 逐尝试值一致（1-indexed 推进）
    assert [a for a, _ in seen["fg"]] == [a for a, _ in seen["lg"]] == [1, 2, 3]
    # first_attempt_time：两侧均已填实（非 None）· 恒定（跨尝试同值由单侧断言承载）
    assert all(not is_none for _, is_none in seen["fg"])
    assert all(not is_none for _, is_none in seen["lg"])


# ─────────────────────────────────────────────────────────────────────────────
# D-07 · 组合顺序（retry 耗尽 → handler · NodeError 上下文）
# ⚠️ 实施轮修订登记：D-07 判词「含超时异常入判定」的**计时强制面** = B30F1
#    承接（候选 ④ 裁决 A · sync 拒绝语义）⇒ 本差分承载「重试耗尽 → handler」
#    顺序面 + NodeError 上下文（超时异常入判定 = 结构性对位 · 登记）。
# ─────────────────────────────────────────────────────────────────────────────


def test_d07_composition_order_with_handler(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    from langgraph.errors import NodeError as LGNodeError

    events = {"fg": [], "lg": []}
    seen = {"fg": [], "lg": []}

    def make(side: str):
        def bad(state: dict) -> dict:
            events[side].append("attempt")
            raise ConnectionError("boom")

        def handler(state: dict, error):
            events[side].append(f"handler:{error.node}")
            seen[side].append((error.node, type(error.error).__name__, str(error.error)))
            return {"log": ["recovered"]}

        return bad, handler

    fg = FGStateGraph(_State)
    lg = lg_graph.StateGraph(_State)
    for side, app in (("fg", fg), ("lg", lg)):
        bad, handler = make(side)
        if side == "fg":
            app.add_node(
                "bad", bad,
                retry_policy=FGRetryPolicy(max_attempts=2),
                error_handler=handler,
            )
            app.add_edge(FG_START, "bad")
            app.add_edge("bad", FG_END)
        else:
            # 上游 handler 注解 = langgraph.errors.NodeError（类型注解注入）
            handler.__annotations__["error"] = LGNodeError
            app.add_node(
                "bad", bad,
                retry_policy=lg_types.RetryPolicy(max_attempts=2),
                error_handler=handler,
            )
            app.add_edge(lg_graph.START, "bad")
            app.add_edge("bad", lg_graph.END)

    r_fg = fg.compile().invoke({}, _CONFIG)
    r_lg = lg.compile().invoke({}, _CONFIG)
    # 文档 :17 逐字：先重试至耗尽 ⇒ handler 才运行
    assert events["fg"] == events["lg"] == ["attempt", "attempt", "handler:bad"]
    assert r_fg == r_lg == {"log": ["recovered"]}
    # NodeError 上下文一致（node / 异常类型 / 消息）
    assert seen["fg"] == seen["lg"] == [("bad", "ConnectionError", "boom")]


# ─────────────────────────────────────────────────────────────────────────────
# D-08 · handler 不自捕 + handler 失败冒泡（文档 :676）
# ─────────────────────────────────────────────────────────────────────────────


def test_d08_handler_failure_bubbles(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    from langgraph.errors import NodeError as LGNodeError

    calls = {"fg": 0, "lg": 0}

    def make(side: str):
        def bad(state: dict) -> dict:
            calls[side] += 1
            raise ConnectionError("original")

        def handler(state: dict, error) -> dict:
            raise ValueError("handler-boom")

        return bad, handler

    fg = FGStateGraph(_State)
    lg = lg_graph.StateGraph(_State)
    bad_fg, h_fg = make("fg")
    bad_lg, h_lg = make("lg")
    h_lg.__annotations__["error"] = LGNodeError
    fg.add_node("bad", bad_fg, error_handler=h_fg)
    fg.add_edge(FG_START, "bad")
    fg.add_edge("bad", FG_END)
    lg.add_node("bad", bad_lg, error_handler=h_lg)
    lg.add_edge(lg_graph.START, "bad")
    lg.add_edge("bad", lg_graph.END)

    with pytest.raises(ValueError) as e_fg:
        fg.compile().invoke({}, _CONFIG)
    with pytest.raises(ValueError) as e_lg:
        lg.compile().invoke({}, _CONFIG)
    # 文档 :676：handler 失败按「无 handler」冒泡（轮错误 = handler 异常）
    assert "handler-boom" in str(e_fg.value)
    assert str(e_fg.value) == str(e_lg.value)  # 判词 SAME
    assert calls == {"fg": 1, "lg": 1}  # handler 默认无重试（每侧恰一次）


# ─────────────────────────────────────────────────────────────────────────────
# D-10 · interrupt 绕过（零重试 · 零 handler · 图照常暂停 · 文档 :422-426）
# ─────────────────────────────────────────────────────────────────────────────


def test_d10_interrupt_bypasses_retry_and_handler() -> None:
    from freegraph.graph import interrupt as fg_interrupt
    from freegraph.persistence import MemorySaver
    from langgraph.checkpoint.memory import MemorySaver as LGMemorySaver
    from langgraph.types import interrupt as lg_interrupt

    calls = {"fg": {"bad": 0, "h": 0}, "lg": {"bad": 0, "h": 0}}

    def make(side: str, intr):
        def bad(state: dict) -> dict:
            calls[side]["bad"] += 1
            intr("need-human")

        def handler(state: dict, error) -> dict:
            calls[side]["h"] += 1
            return {}

        return bad, handler

    fg = FGStateGraph(_State)
    lg = lg_graph.StateGraph(_State)
    bad_fg, h_fg = make("fg", fg_interrupt)
    bad_lg, h_lg = make("lg", lg_interrupt)
    from langgraph.errors import NodeError as LGNodeError

    h_lg.__annotations__["error"] = LGNodeError
    fg.add_node(
        "bad", bad_fg, retry_policy=FGRetryPolicy(max_attempts=5), error_handler=h_fg
    )
    fg.add_edge(FG_START, "bad")
    fg.add_edge("bad", FG_END)
    lg.add_node(
        "bad", bad_lg, retry_policy=lg_types.RetryPolicy(max_attempts=5), error_handler=h_lg
    )
    lg.add_edge(lg_graph.START, "bad")
    lg.add_edge("bad", lg_graph.END)

    fg_app = fg.compile(checkpointer=MemorySaver())
    lg_app = lg.compile(checkpointer=LGMemorySaver())
    r_fg = fg_app.invoke({}, {"configurable": {"thread_id": "d10-fg"}})
    r_lg = lg_app.invoke({}, {"configurable": {"thread_id": "d10-lg"}})

    # 零重试 · 零 handler（中断经 GraphBubbleUp/GraphInterrupt 直通 · 文档逐字）
    assert calls == {"fg": {"bad": 1, "h": 0}, "lg": {"bad": 1, "h": 0}}
    # 图照常暂停：next = ('bad',)（2026-12-12 双侧探针在案 · 形态逐字一致）
    assert fg_app.get_state({"configurable": {"thread_id": "d10-fg"}}).next == ("bad",)
    assert lg_app.get_state({"configurable": {"thread_id": "d10-lg"}}).next == ("bad",)
    # 暂停返回形态：两侧均为 dict（freegraph InterruptResult 投影 / 上游含
    # ``__interrupt__`` 键 · 2026-12-12 双侧探针在案）
    assert isinstance(r_fg, dict) and isinstance(r_lg, dict)


# ─────────────────────────────────────────────────────────────────────────────
# D-11 · 超时三形态归一 + ≤0 ValueError 文案逐字（add_node 调用时机）
# ─────────────────────────────────────────────────────────────────────────────


def test_d11_timeout_coercion_messages_verbatim() -> None:
    from datetime import timedelta

    from langgraph.types import TimeoutPolicy as LGTimeoutPolicy

    # ① 正值三形态 = 两侧接受面（无错）
    for tv_fg, tv_lg in (
        (60, 60),
        (timedelta(seconds=5), timedelta(seconds=5)),
    ):
        b_fg = FGStateGraph(_State)
        b_fg.add_node("n", lambda s: {}, timeout=tv_fg)
        b_lg = lg_graph.StateGraph(_State)
        b_lg.add_node("n", lambda s: {}, timeout=tv_lg)
    # ② ≤0 各形态 ⇒ 两侧 ValueError 文案逐字一致
    cases = [
        (0, 0, "run_timeout must be greater than 0"),
        (-1, -1, "run_timeout must be greater than 0"),
        (timedelta(0), timedelta(0), "run_timeout must be greater than 0"),
    ]
    for tv_fg, tv_lg, expected in cases:
        with pytest.raises(ValueError) as e_fg:
            FGStateGraph(_State).add_node("n", lambda s: {}, timeout=tv_fg)
        with pytest.raises(ValueError) as e_lg:
            lg_graph.StateGraph(_State).add_node("n", lambda s: {}, timeout=tv_lg)
        assert str(e_fg.value) == str(e_lg.value) == expected  # 判词 SAME
    # ③ TimeoutPolicy 形态（两侧各自载体 · 文案同）
    from freegraph.contracts import TimeoutPolicy as FGTP2

    with pytest.raises(ValueError) as e_fg:
        FGStateGraph(_State).add_node("n", lambda s: {}, timeout=FGTP2(run_timeout=-1))
    with pytest.raises(ValueError) as e_lg:
        lg_graph.StateGraph(_State).add_node("n", lambda s: {}, timeout=LGTimeoutPolicy(run_timeout=-1))
    assert str(e_fg.value) == str(e_lg.value) == "run_timeout must be greater than 0"
    with pytest.raises(ValueError) as e_fg:
        FGStateGraph(_State).add_node("n", lambda s: {}, timeout=FGTP2(idle_timeout=0))
    with pytest.raises(ValueError) as e_lg:
        lg_graph.StateGraph(_State).add_node("n", lambda s: {}, timeout=LGTimeoutPolicy(idle_timeout=0))
    assert str(e_fg.value) == str(e_lg.value) == "idle_timeout must be greater than 0"


# ─────────────────────────────────────────────────────────────────────────────
# D-12 · sync 节点 + timeout ⇒ compile 拒绝（文案逐字）+ validate 不拒绝同构
# ─────────────────────────────────────────────────────────────────────────────


def test_d12_compile_rejection_verbatim() -> None:
    from datetime import timedelta

    from langgraph.types import TimeoutPolicy as LGTimeoutPolicy

    from freegraph.contracts import TimeoutPolicy as FGTimeoutPolicy

    for tv_fg, tv_lg in (
        (60, 60),
        (timedelta(seconds=5), timedelta(seconds=5)),
        (FGTimeoutPolicy(run_timeout=120, idle_timeout=30), LGTimeoutPolicy(run_timeout=120, idle_timeout=30)),
    ):
        fg = FGStateGraph(_State)
        fg.add_node("n", lambda s: {}, timeout=tv_fg)
        fg.add_edge(FG_START, "n")
        fg.add_edge("n", FG_END)
        lg = lg_graph.StateGraph(_State)
        lg.add_node("n", lambda s: {}, timeout=tv_lg)
        lg.add_edge(lg_graph.START, "n")
        lg.add_edge("n", lg_graph.END)

        with pytest.raises(ValueError) as e_fg:
            fg.compile()
        with pytest.raises(ValueError) as e_lg:
            lg.compile()
        # 判词 SAME · 文案逐字（2026-12-12 双侧探针在案）
        assert str(e_fg.value) == str(e_lg.value)
        assert "only supported for async nodes" in str(e_fg.value)
        assert "Node 'n' is sync." in str(e_fg.value)

    # validate() 不拒绝同构（上游探针 NO RAISE · freegraph 同款）
    fg2 = FGStateGraph(_State)
    fg2.add_node("n", lambda s: {}, timeout=60)
    fg2.add_edge(FG_START, "n")
    assert fg2.validate() is fg2
    lg2 = lg_graph.StateGraph(_State)
    lg2.add_node("n", lambda s: {}, timeout=60)
    lg2.add_edge(lg_graph.START, "n")
    lg2.validate()


# ─────────────────────────────────────────────────────────────────────────────
# D-14 · 缓存三态（命中 / 未命中 / ttl 过期）
# 基准口径：上游显式注入 ``InMemoryCache``（上游无后端 ⇒ 不生效 ·
# ``_loop.py:1549-1551``）vs freegraph 缺省后端（候选 ② 裁决 A）⇒ 行为基准同款。
# ⚠️ 实施轮修订登记：D-16（缺省 cache 不适用 handler）依赖 US5/T035
#    ``set_node_defaults`` ⇒ 后移 T038（拆分而不删）。
# ─────────────────────────────────────────────────────────────────────────────


class _CacheState(TypedDict):
    log: Annotated[list, operator.add]
    seed: int


def test_d14_cache_three_states() -> None:
    import time as _time

    from langgraph.cache.memory import InMemoryCache
    from langgraph.types import CachePolicy as LGCachePolicy

    from freegraph.contracts import CachePolicy as FGCachePolicy

    calls = {"fg": 0, "lg": 0}

    def make(side: str):
        def node(state: dict) -> dict:
            calls[side] += 1
            return {"log": [state["seed"]]}

        return node

    def build(policy, with_cache_kwarg: bool):
        fg = FGStateGraph(_CacheState)
        lg = lg_graph.StateGraph(_CacheState)
        fg.add_node("n", make("fg"), cache_policy=policy(True))
        lg.add_node("n", make("lg"), cache_policy=policy(False))
        fg.add_edge(FG_START, "n")
        fg.add_edge("n", FG_END)
        lg.add_edge(lg_graph.START, "n")
        lg.add_edge("n", lg_graph.END)
        fg_app = fg.compile()
        lg_app = lg.compile(cache=InMemoryCache()) if with_cache_kwarg else lg.compile()
        return fg_app, lg_app

    # ① 命中 + ② 未命中（ttl=60）
    fg_app, lg_app = build(
        lambda is_fg: FGCachePolicy(ttl=60) if is_fg else LGCachePolicy(ttl=60), True
    )
    r1_fg = fg_app.invoke({"log": [], "seed": 1}, _CONFIG)
    r1_lg = lg_app.invoke({"log": [], "seed": 1}, _CONFIG)
    assert r1_fg == r1_lg == {"log": [1], "seed": 1}
    assert calls == {"fg": 1, "lg": 1}  # 同输入二次 ⇒ 命中（零节点体执行）
    fg_app.invoke({"log": [], "seed": 1}, _CONFIG)
    lg_app.invoke({"log": [], "seed": 1}, _CONFIG)
    assert calls == {"fg": 1, "lg": 1}  # 仍命中
    r2_fg = fg_app.invoke({"log": [], "seed": 2}, _CONFIG)
    r2_lg = lg_app.invoke({"log": [], "seed": 2}, _CONFIG)
    assert r2_fg == r2_lg == {"log": [2], "seed": 2}
    assert calls == {"fg": 2, "lg": 2}  # 异输入 ⇒ 未命中 ⇒ 执行

    # ③ ttl 过期（ttl=1 + 真短等 · 双侧真实时钟同构 · B28F1 真等先例）
    fg_app2, lg_app2 = build(
        lambda is_fg: FGCachePolicy(ttl=1) if is_fg else LGCachePolicy(ttl=1), True
    )
    fg_app2.invoke({"log": [], "seed": 1}, _CONFIG)
    lg_app2.invoke({"log": [], "seed": 1}, _CONFIG)
    assert calls == {"fg": 3, "lg": 3}
    _time.sleep(1.15)  # ttl=1 ⇒ 过期
    fg_app2.invoke({"log": [], "seed": 1}, _CONFIG)
    lg_app2.invoke({"log": [], "seed": 1}, _CONFIG)
    assert calls == {"fg": 4, "lg": 4}  # 过期 ⇒ 双侧重新执行（判词 SAME）


# ─────────────────────────────────────────────────────────────────────────────
# D-15 · 缓存键派生（自定义 key_func 碰撞全命中 · 缺省键异输入未命中）
# ─────────────────────────────────────────────────────────────────────────────


def test_d15_cache_key_derivation() -> None:
    from langgraph.cache.memory import InMemoryCache
    from langgraph.types import CachePolicy as LGCachePolicy

    from freegraph.contracts import CachePolicy as FGCachePolicy

    calls = {"fg": 0, "lg": 0}

    def make(side: str):
        def node(state: dict) -> dict:
            calls[side] += 1
            return {"log": [state["seed"]]}

        return node

    fg = FGStateGraph(_CacheState)
    lg = lg_graph.StateGraph(_CacheState)
    fg.add_node(
        "n", make("fg"), cache_policy=FGCachePolicy(key_func=lambda *a, **k: "fixed")
    )
    lg.add_node(
        "n", make("lg"), cache_policy=LGCachePolicy(key_func=lambda *a, **k: "fixed")
    )
    fg.add_edge(FG_START, "n")
    fg.add_edge("n", FG_END)
    lg.add_edge(lg_graph.START, "n")
    lg.add_edge("n", lg_graph.END)
    fg_app = fg.compile()
    lg_app = lg.compile(cache=InMemoryCache())

    fg_app.invoke({"log": [], "seed": 1}, _CONFIG)
    lg_app.invoke({"log": [], "seed": 1}, _CONFIG)
    assert calls == {"fg": 1, "lg": 1}
    fg_app.invoke({"log": [], "seed": 2}, _CONFIG)
    lg_app.invoke({"log": [], "seed": 2}, _CONFIG)
    assert calls == {"fg": 1, "lg": 1}  # 自定义 key 碰撞 ⇒ 双侧全命中（判词 SAME）


# ─────────────────────────────────────────────────────────────────────────────
# D-09 ·（后移承接 · 原 T025 判词）handler 自身重试（缺省继承）
# 基准：上游矩阵行 1「retry ⇒ 全部节点含 handler」（state.py:1321-1324 ·
# fault-tolerance.md:555「Handlers should be retried on transient failures」·
# 上游探针实测 2026-12-12：事件序列逐项一致）。
# ─────────────────────────────────────────────────────────────────────────────


def test_d09_handler_self_retry_via_defaults(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    from langgraph.errors import NodeError as LGNodeError

    events = {"fg": [], "lg": []}

    def make(side: str):
        def bad(state: dict) -> dict:
            events[side].append("attempt")
            raise ConnectionError("boom")

        def handler(state: dict, error):
            events[side].append("h-attempt")
            if events[side].count("h-attempt") < 2:
                raise ConnectionError("handler-transient")
            events[side].append("h-ok")
            return {"log": ["recovered"]}

        return bad, handler

    bad_fg, h_fg = make("fg")
    bad_lg, h_lg = make("lg")

    fg = FGStateGraph(_State)
    fg.set_node_defaults(retry_policy=FGRetryPolicy(max_attempts=3))
    fg.add_node("bad", bad_fg, error_handler=h_fg)
    fg.add_edge(FG_START, "bad")
    fg.add_edge("bad", FG_END)

    lg = lg_graph.StateGraph(_State)
    h_lg.__annotations__["error"] = LGNodeError
    lg.set_node_defaults(retry_policy=lg_types.RetryPolicy(max_attempts=3))
    lg.add_node("bad", bad_lg, error_handler=h_lg)
    lg.add_edge(lg_graph.START, "bad")
    lg.add_edge("bad", lg_graph.END)

    r_fg = fg.compile().invoke({}, _CONFIG)
    r_lg = lg.compile().invoke({}, _CONFIG)
    # bad 无 per-node retry ⇒ 吃缺省 3 次；handler 首败（瞬态）⇒ 缺省重试第 2 次成
    assert events["fg"] == events["lg"] == [
        "attempt",
        "attempt",
        "attempt",
        "h-attempt",
        "h-attempt",
        "h-ok",
    ], events
    assert r_fg == r_lg == {"log": ["recovered"]}  # 判词 SAME


# ─────────────────────────────────────────────────────────────────────────────
# D-16 ·（后移承接 · 原 T029 判词 ⑤）缺省 cache 不适用 handler
# 基准：上游矩阵行 4（state.py:1326-1333 · 缓存 handler 结果不安全 ·
# fault-tolerance.md:557-558）。
# 形态：① **结构断言**（双侧同形）：普通节点吃缺省 cache · handler 节点
#    ``cache_policy is None``；② **行为面**（异输入 · 规避 X-05 quirk 面）：
#    每输入节点 + handler 各执行一次。
# ⚠️ 上游侧显式注入 ``InMemoryCache``（无后端 ⇒ 缓存不生效 ·
#    ``_loop.py:1549-1551``）；X-05 偏离登记见文件头 docstring。
# ─────────────────────────────────────────────────────────────────────────────


def test_d16_default_cache_not_applied_to_handler(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    from langgraph.cache.memory import InMemoryCache
    from langgraph.errors import NodeError as LGNodeError
    from langgraph.types import CachePolicy as LGCachePolicy

    from freegraph.contracts import CachePolicy as FGCachePolicy

    calls = {"fg": [0, 0], "lg": [0, 0]}  # [节点, handler]

    def make(side: str):
        def bad(state: dict) -> dict:
            calls[side][0] += 1
            raise RuntimeError("always-fails")

        def handler(state: dict, error):
            calls[side][1] += 1
            return {"log": ["recovered"]}

        return bad, handler

    bad_fg, h_fg = make("fg")
    bad_lg, h_lg = make("lg")

    fg = FGStateGraph(_State)
    fg.set_node_defaults(cache_policy=FGCachePolicy(ttl=60))
    fg.add_node("bad", bad_fg, error_handler=h_fg)
    fg.add_edge(FG_START, "bad")
    fg.add_edge("bad", FG_END)

    lg = lg_graph.StateGraph(_State)
    h_lg.__annotations__["error"] = LGNodeError
    lg.set_node_defaults(cache_policy=LGCachePolicy(ttl=60))
    lg.add_node("bad", bad_lg, error_handler=h_lg)
    lg.add_edge(lg_graph.START, "bad")
    lg.add_edge("bad", lg_graph.END)

    fg_app = fg.compile()
    lg_app = lg.compile(cache=InMemoryCache())

    # ① 结构断言（矩阵行 4 · 双侧同形）
    assert fg_app._spec.nodes["bad"].cache_policy is not None
    assert fg_app._spec.nodes["__error_handler__bad"].cache_policy is None
    assert lg_app.nodes["bad"].cache_policy is not None
    assert lg_app.nodes["__error_handler__bad"].cache_policy is None

    # ② 行为面（异输入 ⇒ 双侧均每输入执行 · 判词 SAME · 输入 seed 留存 ⇒
    #    reducer 累积 [seed, "recovered"]）
    for seed in ([1], [2]):
        r_fg = fg_app.invoke({"log": seed}, _CONFIG)
        r_lg = lg_app.invoke({"log": seed}, _CONFIG)
        assert r_fg == r_lg == {"log": [*seed, "recovered"]}, (r_fg, r_lg)
    assert calls == {"fg": [2, 2], "lg": [2, 2]}, calls


# ─────────────────────────────────────────────────────────────────────────────
# D-17 · per-node 恒优先 + compile 时应用（顺序无关）
# 基准：上游文档 fault-tolerance.md:470「order does not matter · applied at
# compile() time」+ state.py:1312「Per-node values always win」。
# ─────────────────────────────────────────────────────────────────────────────


def test_d17_per_node_priority_and_order_independence(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    calls = {"fg": {"pri": 0, "a": 0, "b": 0}, "lg": {"pri": 0, "a": 0, "b": 0}}

    def make(side: str, tag: str, fail_times: int):
        def node(state: dict) -> dict:
            calls[side][tag] += 1
            if calls[side][tag] <= fail_times:
                raise ConnectionError("transient")
            return {"log": ["ok"]}

        return node

    for side, is_fg in (("fg", True), ("lg", False)):
        retry3 = (
            FGRetryPolicy(max_attempts=3)
            if is_fg
            else lg_types.RetryPolicy(max_attempts=3)
        )
        retry1 = (
            FGRetryPolicy(max_attempts=1)
            if is_fg
            else lg_types.RetryPolicy(max_attempts=1)
        )
        mk_graph = FGStateGraph if is_fg else lg_graph.StateGraph
        start = FG_START if is_fg else lg_graph.START
        end = FG_END if is_fg else lg_graph.END

        # ① per-node 恒优先：defaults=3 · per-node=1 ⇒ 首败即透传（1 次）
        g = mk_graph(_State)
        g.set_node_defaults(retry_policy=retry3)
        g.add_node("n", make(side, "pri", 99), retry_policy=retry1)
        g.add_edge(start, "n")
        g.add_edge("n", end)
        with pytest.raises(ConnectionError):
            g.compile().invoke({}, _CONFIG)

        # ② 顺序无关 · 形态 A：defaults 先 · add_node 后（3 次后成）
        g = mk_graph(_State)
        g.set_node_defaults(retry_policy=retry3)
        g.add_node("n", make(side, "a", 2))
        g.add_edge(start, "n")
        g.add_edge("n", end)
        assert g.compile().invoke({}, _CONFIG) == {"log": ["ok"]}

        # ③ 顺序无关 · 形态 B：add_node 先 · defaults 后（同效）
        g = mk_graph(_State)
        g.add_node("n", make(side, "b", 2))
        g.set_node_defaults(retry_policy=retry3)
        g.add_edge(start, "n")
        g.add_edge("n", end)
        assert g.compile().invoke({}, _CONFIG) == {"log": ["ok"]}

    # 判词 SAME：优先 = 1 次 · 两形态均 3 次（2 败 1 成 · 缺省 max_attempts=3）
    assert calls["fg"] == calls["lg"] == {"pri": 1, "a": 3, "b": 3}, calls


# ─────────────────────────────────────────────────────────────────────────────
# D-18 · 适用矩阵行 2（timeout ⇒ 全部节点 ⇒ sync compile 拒绝）+
#        行 3（error_handler 缺省 ⇒ 仅普通节点 · per-node 恒优先）
# 行 1/行 4 ⇒ D-09 / D-16 承载（交叉引用注记）。
# 基准：state.py:1312-1337 · fault-tolerance.md:553-558 · 上游探针实测。
# ─────────────────────────────────────────────────────────────────────────────


def test_d18_matrix_timeout_and_handler_rows(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    from langgraph.errors import NodeError as LGNodeError

    # ── 行 2：defaults timeout ⇒ 全部节点 ⇒ sync compile 拒绝（双侧同文案）──
    errs = {}
    for side in ("fg", "lg"):
        if side == "fg":
            g = FGStateGraph(_State)
            g.set_node_defaults(timeout=60)
            g.add_node("n", lambda s: {"log": ["x"]})
            g.add_edge(FG_START, "n")
            g.add_edge("n", FG_END)
        else:
            g = lg_graph.StateGraph(_State)
            g.set_node_defaults(timeout=60)
            g.add_node("n", lambda s: {"log": ["x"]})
            g.add_edge(lg_graph.START, "n")
            g.add_edge("n", lg_graph.END)
        with pytest.raises(ValueError) as ei:
            g.compile()
        errs[side] = str(ei.value)
    assert errs["fg"] == errs["lg"]  # 判词 SAME · 双侧文案一致
    assert errs["fg"].startswith(
        "Node timeouts are only supported for async nodes"
    ), errs["fg"]

    # ── 行 3：error_handler 缺省 ⇒ 仅普通节点 · per-node 恒优先 ──
    # ⚠️ 形态登记（实施轮探针实测 2026-12-13）：
    #    ① 「扇出双失败」形态命中上游 executor 收尾重抛缺陷（**X-06** ·
    #       freegraph 不复现 · 发起者 2026-12-13 拍板选项 A）⇒ 行 3 判据改用
    #       **单任务轮双图**形态（每图恰一个失败节点 ⇒ 双侧同形可观察面）：
    #       图 1 = per-node own 恒优先 · 图 2 = 缺省 handler 兜底；
    #    ② 线性图 bad1(own)→bad2(缺省) 探针：**handled 失败的下游传播停止**
    #       （bad2 不执行 · 上游探针同款 · 双侧 SAME）⇒ ③ 段登记。
    calls = {"fg": {"own": 0, "default": 0}, "lg": {"own": 0, "default": 0}}

    def build_row3(side: str, with_own: bool):
        def bad(state: dict) -> dict:
            raise RuntimeError("one")

        def own_h(state: dict, error):
            calls[side]["own"] += 1
            return {"log": ["own"]}

        def default_h(state: dict, error):
            calls[side]["default"] += 1
            return {"log": ["default"]}

        own_a = own_h if side == "fg" else _annotate(own_h)
        default_a = default_h if side == "fg" else _annotate(default_h)

        if side == "fg":
            g = FGStateGraph(_State)
            start, end = FG_START, FG_END
        else:
            g = lg_graph.StateGraph(_State)
            start, end = lg_graph.START, lg_graph.END
        g.set_node_defaults(error_handler=default_a)
        kwargs = {"error_handler": own_a} if with_own else {}
        g.add_node("bad", bad, **kwargs)
        g.add_edge(start, "bad")
        g.add_edge("bad", end)
        return g.compile()

    # ① per-node 恒优先：own 接住 · 缺省不触发
    r1_fg = build_row3("fg", True).invoke({}, _CONFIG)
    r1_lg = build_row3("lg", True).invoke({}, _CONFIG)
    assert r1_fg == r1_lg == {"log": ["own"]}  # 判词 SAME
    # ② 缺省兜底：无 per-node ⇒ 缺省 handler 接住（矩阵行 3「仅普通节点」）
    r2_fg = build_row3("fg", False).invoke({}, _CONFIG)
    r2_lg = build_row3("lg", False).invoke({}, _CONFIG)
    assert r2_fg == r2_lg == {"log": ["default"]}  # 判词 SAME
    assert calls["fg"] == calls["lg"] == {"own": 1, "default": 1}, calls

    # ③ 线性图下游停传登记（handled 失败 ⇒ 下游不触发 · 双侧同款探针）
    lin = {"fg": {"default": 0}, "lg": {"default": 0}}

    def build_linear(side: str):
        def bad1(state: dict) -> dict:
            raise RuntimeError("one")

        def bad2(state: dict) -> dict:
            lin[side]["default"] += 1  # 恒不触发（停传判据）
            return {"log": ["bad2"]}

        def own_h(state: dict, error):
            return {"log": ["own"]}

        def default_h(state: dict, error):
            lin[side]["default"] += 1
            return {"log": ["default"]}

        own_a = own_h if side == "fg" else _annotate(own_h)
        default_a = default_h if side == "fg" else _annotate(default_h)
        if side == "fg":
            g = FGStateGraph(_State)
            g.add_node("bad1", bad1, error_handler=own_a)
            g.add_node("bad2", bad2)
            g.add_edge(FG_START, "bad1")
            g.add_edge("bad1", "bad2")
            g.add_edge("bad2", FG_END)
        else:
            g = lg_graph.StateGraph(_State)
            g.add_node("bad1", bad1, error_handler=own_a)
            g.add_node("bad2", bad2)
            g.add_edge(lg_graph.START, "bad1")
            g.add_edge("bad1", "bad2")
            g.add_edge("bad2", lg_graph.END)
        return g.compile()

    r3_fg = build_linear("fg").invoke({}, _CONFIG)
    r3_lg = build_linear("lg").invoke({}, _CONFIG)
    assert r3_fg == r3_lg == {"log": ["own"]}  # 下游停传 · 双侧同款（判词 SAME）
    assert lin["fg"] == lin["lg"] == {"default": 0}, lin


def _annotate(fn):
    """上游 handler 注解注入（``error: NodeError`` · D-07 同款先例）。"""
    from langgraph.errors import NodeError as LGNodeError

    fn.__annotations__["error"] = LGNodeError
    return fn


# ─────────────────────────────────────────────────────────────────────────────
# D-19 · add_sequence 正常路径（混合形态 + 顺序边 + 链式 + 执行序）
# 基准：state.py:1032-1077 · 上游文档 sequence 页。
# ─────────────────────────────────────────────────────────────────────────────


def test_d19_add_sequence_happy_path(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    events = {"fg": [], "lg": []}

    def mk(side: str, tag: str):
        def fn(state: dict) -> dict:
            events[side].append(tag)
            return {"log": [tag]}

        fn.__name__ = f"step_{tag}"  # 无名项 ⇒ __name__ 推断路径
        return fn

    fg = FGStateGraph(_State)
    lg = lg_graph.StateGraph(_State)
    # 混合形态：无名推断（step_a / step_c）+ 显式元组（b）
    assert fg.add_sequence(
        [mk("fg", "a"), ("b", mk("fg", "b")), mk("fg", "c")]
    ) is fg  # 链式返回 self
    assert lg.add_sequence(
        [mk("lg", "a"), ("b", mk("lg", "b")), mk("lg", "c")]
    ) is lg
    fg.add_edge(FG_START, "step_a")
    fg.add_edge("step_c", FG_END)
    lg.add_edge(lg_graph.START, "step_a")
    lg.add_edge("step_c", lg_graph.END)

    r_fg = fg.compile().invoke({}, _CONFIG)
    r_lg = lg.compile().invoke({}, _CONFIG)
    assert events["fg"] == events["lg"] == ["a", "b", "c"]  # 顺序边生效
    assert r_fg == r_lg == {"log": ["a", "b", "c"]}  # 判词 SAME（reducer 累积）


# ─────────────────────────────────────────────────────────────────────────────
# D-20 · add_sequence 失败文案（空序列 / 序列内重名 / 与既有重名 · 逐字）
# 基准：state.py:1055-1071 · 上游文案逐字（拆分而不删 · 与 T034 判据同源）。
# ─────────────────────────────────────────────────────────────────────────────


def test_d20_add_sequence_failure_messages() -> None:
    def dup_expected(name: str) -> str:
        return (
            f"Node names must be unique: node with the name '{name}' already exists. "
            "If you need to use two different runnables/callables with the same "
            "name (for example, using `lambda`), please provide them as tuples "
            "(name, runnable/callable)."
        )
    msgs: dict[str, dict[str, str]] = {
        "empty": {},
        "dup": {},
        "existing": {},
    }
    for side in ("fg", "lg"):
        mk_graph = FGStateGraph if side == "fg" else lg_graph.StateGraph
        # ① 空序列
        with pytest.raises(ValueError) as ei:
            mk_graph(_State).add_sequence([])
        msgs["empty"][side] = str(ei.value)
        # ② 序列内重名
        with pytest.raises(ValueError) as ei:
            mk_graph(_State).add_sequence(
                [("dup", lambda s: {}), ("dup", lambda s: {})]
            )
        msgs["dup"][side] = str(ei.value)
        # ③ 与既有节点重名
        g = mk_graph(_State)
        g.add_node("a", lambda s: {})
        with pytest.raises(ValueError) as ei:
            g.add_sequence([("a", lambda s: {})])
        msgs["existing"][side] = str(ei.value)

    assert msgs["empty"]["fg"] == msgs["empty"]["lg"] == (
        "Sequence requires at least one node."
    )
    assert msgs["dup"]["fg"] == msgs["dup"]["lg"] == dup_expected("dup")  # SAME
    assert msgs["existing"]["fg"] == msgs["existing"]["lg"] == dup_expected("a")


# ─────────────────────────────────────────────────────────────────────────────
# D-21 · add_node 六关键字上游形状零 TypeError + timeout compile 拒绝同文案
# 基准：上游 add_node 签名（state.py:776-800 区段 · 实测六关键字全在案）·
# I-16 / SC-007。
# ─────────────────────────────────────────────────────────────────────────────


def test_d21_six_keywords_zero_typeerror(monkeypatch) -> None:
    _patch_seams(monkeypatch)
    from langgraph.types import CachePolicy as LGCachePolicy
    from langgraph.types import TracePolicy as LGTracePolicy

    from freegraph.contracts import CachePolicy as FGCachePolicy
    from freegraph.contracts import TracePolicy as FGTracePolicy

    def fn(state: dict) -> dict:
        return {"log": ["ok"]}

    def h(state: dict, error):
        return {"log": ["h"]}

    errs: dict[str, str] = {}
    for side in ("fg", "lg"):
        if side == "fg":
            g = FGStateGraph(_State)
            g.add_node(
                "a",
                fn,
                input_schema=None,
                retry_policy=FGRetryPolicy(max_attempts=2),
                cache_policy=FGCachePolicy(ttl=5),
                error_handler=h,
                timeout=30,
                trace_policy=FGTracePolicy(),
            )
            g.add_edge(FG_START, "a")
            g.add_edge("a", FG_END)
        else:
            h = _annotate(h)
            g = lg_graph.StateGraph(_State)
            g.add_node(
                "a",
                fn,
                input_schema=None,
                retry_policy=lg_types.RetryPolicy(max_attempts=2),
                cache_policy=LGCachePolicy(ttl=5),
                error_handler=h,
                timeout=30,
                trace_policy=LGTracePolicy(),
            )
            g.add_edge(lg_graph.START, "a")
            g.add_edge("a", lg_graph.END)
        # add_node 零 TypeError（I-16）；compile ⇒ timeout sync 拒绝（I-9）
        with pytest.raises(ValueError) as ei:
            g.compile()
        errs[side] = str(ei.value)

    assert errs["fg"] == errs["lg"]  # 判词 SAME · 拒绝文案双侧一致
    assert errs["fg"].startswith("Node timeouts are only supported")


# ─────────────────────────────────────────────────────────────────────────────
# D-23 · trace_policy payload 变换对位（仅自身记录 · 实际值不变 · 非脱敏一致）
# 基准：上游 ``RunnableSeq(trace_inputs=…, trace_outputs=…)``
# （``_read.py:230-245`` · ``_runnable.py:684,715`` ``_trace_payload``）——
# 上游侧捕获面 = langchain callback；freegraph 侧 = tracer sink 记录面。
# ─────────────────────────────────────────────────────────────────────────────


def test_d23_trace_policy_payload_transform_parity() -> None:
    from langchain_core.callbacks import BaseCallbackHandler
    from langgraph.types import TracePolicy as LGTracePolicy

    from freegraph.contracts import TracePolicy as FGTracePolicy

    class _LgCap(BaseCallbackHandler):
        def __init__(self) -> None:
            self.starts: list[tuple[Any, Any]] = []
            self.ends: list[Any] = []

        def on_chain_start(self, serialized, inputs, *, name=None, **kw):
            self.starts.append((name, inputs))

        def on_chain_end(self, outputs, **kw):
            self.ends.append(outputs)

    class _FgSink:
        def __init__(self) -> None:
            self.records: list[Any] = []
            self.started: list[Any] = []
            self.ended: list[Any] = []

        def on_span_start(self, span):
            self.started.append(span)

        def on_span_end(self, span):
            self.ended.append(span)

        def on_trace_record(self, record):
            self.records.append(record)

    results: dict[str, Any] = {}
    cap = _LgCap()
    sink = _FgSink()

    for side in ("lg", "fg"):
        seen: list[Any] = []

        def a(state, _side=side):
            seen.append(("a_in", state["log"]))
            return {"log": ["a"]}

        def b(state, _side=side):
            seen.append(("b_in", state["log"]))
            return {"log": ["b"]}

        if side == "lg":
            policy = LGTracePolicy(
                process_inputs=lambda s: {"masked": True},
                process_outputs=lambda o: {"omitted": True},
            )
            g = lg_graph.StateGraph(_State)
            g.add_node("a", a, trace_policy=policy)
            g.add_node("b", b)
            g.add_edge(lg_graph.START, "a")
            g.add_edge("a", "b")
            g.add_edge("b", lg_graph.END)
            results[side] = g.compile().invoke(
                {"log": []}, {**_CONFIG, "callbacks": [cap]}
            )
        else:
            policy = FGTracePolicy(
                process_inputs=lambda s: {"masked": True},
                process_outputs=lambda o: {"omitted": True},
            )
            g = FGStateGraph(_State)
            g.add_node("a", a, trace_policy=policy)
            g.add_node("b", b)
            g.add_edge(FG_START, "a")
            g.add_edge("a", "b")
            g.add_edge("b", FG_END)
            results[side] = g.compile(tracer=sink).invoke({"log": []}, _CONFIG)

    # ① 实际值不变 + 最终状态一致（判词 SAME）
    assert results["fg"] == results["lg"] == {"log": ["a", "b"]}

    # ② a 节点记录被变换（双侧同值 · 非脱敏语义一致：记录 = processor 返回
    #    值原样 · 无任何附加脱敏）
    lg_a_start = next(p for _n, p in cap.starts if p == {"masked": True})
    assert {"omitted": True} in cap.ends
    rec_a = next(r for r in sink.records if r.node == "a")
    assert rec_a.input_state == lg_a_start == {"masked": True}
    assert rec_a.output_state == {"omitted": True}

    # ③ b 节点（无 policy）记录**原值**（双侧 · 变换不外溢）
    lg_b_start = next(p for _n, p in cap.starts if p == {"log": ["a"]})
    assert lg_b_start == {"log": ["a"]}
    rec_b = next(r for r in sink.records if r.node == "b")
    assert rec_b.input_state == {"log": ["a"]}
    assert rec_b.output_state == {"log": ["b"]}

    # ④ 根记录不受影响（上游 root start/end 原值 · freegraph span 照常）
    assert {"log": []} in [p for _n, p in cap.starts]  # 根 start 原值
    assert len(sink.started) >= 2  # freegraph span 面照常（a + b）


from dataclasses import dataclass as _dataclass  # noqa: E402（文件中部追加块惯例）


# ─────────────────────────────────────────────────────────────────────────────
# D-22 · input_schema 收窄键集 + mapper 形态对位（dict vs 模型实例）
# 基准：上游 ``state.py:1516-1524``（effective schema = node.input_schema or
# state_schema）· ``_pick_mapper`` / ``_coerce_state``（``:1732-1746``）·
# 2026-12-13 上游探针实测（① TypedDict 子集 dict · ② dataclass 实例 ·
# ⑦ 子集键无值 ⇒ 缺席）。
# ─────────────────────────────────────────────────────────────────────────────


class _Full2(TypedDict):
    x: int
    z: str


class _SubX(TypedDict):
    x: int


@_dataclass
class _DC2:
    x: int = 0
    z: str = ""


def test_d22_input_schema_narrowing_and_mapper_parity() -> None:
    seen = {"fg": [], "lg": []}

    def make(side: str):
        def node(state):
            seen[side].append(state)
            return {}

        return node

    # ① TypedDict 子集 ⇒ dict 收窄（z 排除）
    fg = FGStateGraph(_Full2)
    lg = lg_graph.StateGraph(_Full2)
    fg.add_node("n", make("fg"), input_schema=_SubX)
    lg.add_node("n", make("lg"), input_schema=_SubX)
    fg.add_edge(FG_START, "n")
    fg.add_edge("n", FG_END)
    lg.add_edge(lg_graph.START, "n")
    lg.add_edge("n", lg_graph.END)
    fg.compile().invoke({"x": 1, "z": "s"}, _CONFIG)
    lg.compile().invoke({"x": 1, "z": "s"}, _CONFIG)
    assert seen["fg"] == seen["lg"] == [{"x": 1}]  # 判词 SAME（dict 收窄）

    # ② dataclass input_schema ⇒ 模型实例（schema(**input) 同款）
    seen["fg"].clear()
    seen["lg"].clear()
    fg2 = FGStateGraph(_Full2)
    lg2 = lg_graph.StateGraph(_Full2)
    fg2.add_node("n", make("fg"), input_schema=_DC2)
    lg2.add_node("n", make("lg"), input_schema=_DC2)
    fg2.add_edge(FG_START, "n")
    fg2.add_edge("n", FG_END)
    lg2.add_edge(lg_graph.START, "n")
    lg2.add_edge("n", lg_graph.END)
    fg2.compile().invoke({"x": 1, "z": "s"}, _CONFIG)
    lg2.compile().invoke({"x": 1, "z": "s"}, _CONFIG)
    # 双侧均模型实例 + 字段值一致（判词 SAME）
    assert type(seen["fg"][0]) is _DC2
    assert type(seen["lg"][0]) is _DC2
    assert (seen["fg"][0].x, seen["fg"][0].z) == (
        seen["lg"][0].x,
        seen["lg"][0].z,
    ) == (1, "s")

    # ③ 图级 dataclass state_schema 承接探针（plan 登记项 2 · FR-104 缺口）：
    #    双侧节点入参 = 模型实例（判词 SAME · Q-16 影响面 ≈ 0 已复核）
    seen["fg"].clear()
    seen["lg"].clear()

    @_dataclass
    class _GDC:
        x: int = 0

    fg3 = FGStateGraph(_GDC)
    lg3 = lg_graph.StateGraph(_GDC)
    fg3.add_node("n", make("fg"))
    lg3.add_node("n", make("lg"))
    fg3.add_edge(FG_START, "n")
    fg3.add_edge("n", FG_END)
    lg3.add_edge(lg_graph.START, "n")
    lg3.add_edge("n", lg_graph.END)
    fg3.compile().invoke({"x": 1}, _CONFIG)
    lg3.compile().invoke({"x": 1}, _CONFIG)
    assert type(seen["fg"][0]) is _GDC
    assert type(seen["lg"][0]) is _GDC
    assert seen["fg"][0].x == seen["lg"][0].x == 1


# ─────────────────────────────────────────────────────────────────────────────
# D-13 · Send.timeout 运行期安全网（文案逐字 · 先于节点体 · 双侧同拒）
# 基准：上游 ``_retry.py:580-583``（``task.timeout`` 非 None ⇒
# ``sync_timeout_unsupported``）· ``_algo.py:1104`` 生效解析 ·
# 2026-12-13 上游探针实测（Command(goto=[Send(timeout=30)]) 形态）。
# ─────────────────────────────────────────────────────────────────────────────


class _SX(TypedDict, total=False):
    x: int


def test_d13_send_timeout_safety_net_parity() -> None:
    from langgraph.types import Command as LGCommand
    from langgraph.types import Send as LGSend

    from freegraph.graph import Command as FGCommand
    from freegraph.graph import Send as FGSend

    results: dict[str, tuple[str, list[int]]] = {}
    for side in ("fg", "lg"):
        calls: list[int] = []

        def n(state, _calls=calls):
            _calls.append(1)
            return {}

        if side == "fg":
            def fan(state):
                return FGCommand(goto=[FGSend("n", {"x": 1}, timeout=30)])

            g = FGStateGraph(_SX)
            g.add_node("fan", fan)
            g.add_node("n", n)
            g.add_edge(FG_START, "fan")
            g.add_edge("fan", FG_END)
            g.add_edge("n", FG_END)
            app = g.compile()
        else:
            def fan(state):
                return LGCommand(goto=[LGSend("n", {"x": 1}, timeout=30)])

            g = lg_graph.StateGraph(_SX)
            g.add_node("fan", fan)
            g.add_node("n", n)
            g.add_edge(lg_graph.START, "fan")
            g.add_edge("fan", lg_graph.END)
            g.add_edge("n", lg_graph.END)
            app = g.compile()

        with pytest.raises(ValueError) as ei:
            app.invoke({"x": 0}, _CONFIG)
        results[side] = (str(ei.value), calls)

    # 判词 SAME：双侧同文案（逐字）+ 节点体零执行（安全网先行）
    msg_fg, calls_fg = results["fg"]
    msg_lg, calls_lg = results["lg"]
    assert msg_fg == msg_lg
    assert msg_fg == (
        "Node timeouts are only supported for async nodes because sync Python "
        "execution cannot be safely cancelled in-process. Node 'n' is sync."
    )
    assert calls_fg == calls_lg == []


# ─────────────────────────────────────────────────────────────────────────────
# D-24 · Send.timeout 省略 ⇒ 正常执行（不拒绝 · 双侧对位）
# 生效解析 = Send > 节点（省略 ⇒ 节点）：编译图**节点侧恒 None**（compile
# 拒绝 · I-9）⇒ 完整双侧序观察（节点侧非 None）归 **B30F1**（结构登记 ·
# T045③ 同文 · 手工 spec 绕过路径承载 = ``test_b29f1_send_timeout.py``）。
# ─────────────────────────────────────────────────────────────────────────────


def test_d24_send_without_timeout_normal_parity() -> None:
    from langgraph.types import Command as LGCommand
    from langgraph.types import Send as LGSend

    from freegraph.graph import Command as FGCommand
    from freegraph.graph import Send as FGSend

    calls = {"fg": 0, "lg": 0}
    results: dict[str, Any] = {}
    for side in ("fg", "lg"):

        def n(state, _side=side):
            calls[_side] += 1
            return {"x": state.get("x", 0)}

        if side == "fg":
            def fan(state):
                return FGCommand(goto=[FGSend("n", {"x": 1})])

            g = FGStateGraph(_SX)
            g.add_node("fan", fan)
            g.add_node("n", n)
            g.add_edge(FG_START, "fan")
            g.add_edge("fan", FG_END)
            g.add_edge("n", FG_END)
            results[side] = g.compile().invoke({"x": 0}, _CONFIG)
        else:
            def fan(state):
                return LGCommand(goto=[LGSend("n", {"x": 1})])

            g = lg_graph.StateGraph(_SX)
            g.add_node("fan", fan)
            g.add_node("n", n)
            g.add_edge(lg_graph.START, "fan")
            g.add_edge("fan", lg_graph.END)
            g.add_edge("n", lg_graph.END)
            results[side] = g.compile().invoke({"x": 0}, _CONFIG)

    # 判词 SAME：双侧正常执行（零拒绝 · 各恰一次）
    assert calls == {"fg": 1, "lg": 1}, calls
    assert results["fg"] == results["lg"]
