# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · US2 错误钩子判据测试（T022 · FR-003 · I-6…I-8）。

**TDD 先红**：本文件在 T023/T024 落地前为红（③″ handler 批未接线）。

判据来源：上游 ``langgraph`` 1.2.11 实测（``fault-tolerance.md:17,347,675-676`` ·
``_runner.py:171-174,303-308`` · ``state.py:866-880`` · ``_algo.py:1201,1236-1238``）。

⚠️ **实施轮修订登记**（拆分而不删 · B28F1 先例）：T022 原清单 ⑤「handler 自身
经过重试（缺省继承）」依赖 US5/T035 的 ``set_node_defaults`` 适用矩阵（隐藏
handler 节点无公开 per-node 策略入口）⇒ 该判据后移 **T034/T038**（差分 D-09
同移 T038）。其余判据（①②③④⑥⑦⑨）本文件承载。
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

import pytest

from freegraph.contracts import Command, NodeError, RetryPolicy
from freegraph.graph import END, START, StateGraph, interrupt


class _S(TypedDict):
    log: list


def _no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    """重试退避面零真等（US1 seam）。"""
    import freegraph.runtime._retry as retry_mod

    monkeypatch.setattr(retry_mod, "_sleep", lambda s: None)
    monkeypatch.setattr(retry_mod, "_uniform", lambda a, b: 0.0)


class TestCompositionOrder:
    """I-6 · 固定组合顺序（文档 :17 逐字）+ NodeError 上下文。"""

    def test_handler_after_retry_exhaustion(self, monkeypatch) -> None:
        _no_sleep(monkeypatch)
        events: list[str] = []
        seen: list[NodeError] = []

        def bad(s):
            events.append("attempt")
            raise ConnectionError("boom")

        def handler(s, error: NodeError):
            events.append(f"handler:{error.node}")
            seen.append(error)
            return {"log": ["recovered"]}

        b = StateGraph(_S)
        b.add_node(
            "bad", bad, retry_policy=RetryPolicy(max_attempts=2), error_handler=handler
        )
        b.add_edge(START, "bad")
        b.add_edge("bad", END)
        r = b.compile().invoke({})
        # 文档 :17 逐字：先重试至耗尽 ⇒ handler 才运行
        assert events == ["attempt", "attempt", "handler:bad"]
        assert r["log"] == ["recovered"]
        assert len(seen) == 1
        assert seen[0].node == "bad"
        assert isinstance(seen[0].error, ConnectionError)
        assert str(seen[0].error) == "boom"

    def test_handler_immediate_without_retry_policy(self, monkeypatch) -> None:
        _no_sleep(monkeypatch)
        events: list[str] = []

        def bad(s):
            events.append("attempt")
            raise RuntimeError("x")

        def handler(s, error: NodeError):
            events.append("handler")
            return {}

        b = StateGraph(_S)
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        b.compile().invoke({})
        # 文档 :347「or immediately if no retry policy is configured」
        assert events == ["attempt", "handler"]

    def test_handler_without_error_annotation_still_runs(self) -> None:
        # NodeError 注入 = opt-in（文档 :368）⇒ 无注解签名照常运行
        calls = {"n": 0}

        def bad(s):
            raise RuntimeError("x")

        def handler(s):  # 无 error 注解
            calls["n"] += 1
            return {"log": ["plain"]}

        b = StateGraph(_S)
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        r = b.compile().invoke({})
        assert calls["n"] == 1
        assert r["log"] == ["plain"]

    def test_hidden_node_naming_and_conflict_message(self) -> None:
        def fn(s):
            return {}

        def h(s, error):
            return {}

        b = StateGraph(_S)
        b.add_node("a", fn, error_handler=h)
        assert "__error_handler__a" in b._nodes
        assert b._nodes["__error_handler__a"].is_error_handler is True

        b2 = StateGraph(_S)
        b2.add_node("__error_handler__a", fn)
        with pytest.raises(ValueError) as ei:
            b2.add_node("a", fn, error_handler=h)
        assert (
            str(ei.value)
            == "Auto-generated error handler node `__error_handler__a` already exists."
        )

    def test_error_handler_non_callable_typeerror(self) -> None:
        def fn(s):
            return {}

        with pytest.raises(TypeError, match="callable"):
            StateGraph(_S).add_node("a", fn, error_handler=42)


class TestCommandRouting:
    """handler 返回 Command(update+goto) ⇒ 补偿写入 + 路由（B9F1 复用 · :370-414）。"""

    def test_handler_command_goto_compensation(self) -> None:
        events: list[str] = []

        def bad(s):
            raise RuntimeError("x")

        def handler(s, error: NodeError):
            return Command(update={"log": ["compensated"]}, goto="fin")

        def fin(s):
            events.append("fin")
            return {}

        def nxt(s):
            events.append("nxt")  # bad 的静态下游 ⇒ **不得**执行（bad 未成功落回）
            return {}

        b = StateGraph(_S)
        b.add_node("bad", bad, error_handler=handler)
        b.add_node("fin", fin)
        b.add_node("nxt", nxt)
        b.add_edge(START, "bad")
        b.add_edge("bad", "nxt")
        r = b.compile().invoke({})
        assert r["log"] == ["compensated"]
        assert events == ["fin"]  # goto 路由生效 · 失败节点静态下游不触发


class TestHandlerFailure:
    """I-7 · handler 失败 ⇒ 该异常成为轮错误（文档 :676）+ 不自路由。"""

    def test_handler_failure_becomes_round_error(self, monkeypatch) -> None:
        _no_sleep(monkeypatch)

        def bad(s):
            raise ConnectionError("original")

        def handler(s, error: NodeError):
            raise ValueError("handler-boom")

        b = StateGraph(_S)
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        with pytest.raises(ValueError) as ei:
            b.compile().invoke({})
        assert "handler-boom" in str(ei.value)  # 轮错误 = handler 异常
        # 原异常**不**成为轮错误（superseded · I-7）

    def test_handled_round_snapshot_keeps_original_error(self) -> None:
        # E-j 观察面：handled 轮（handler 成功）⇒ tasks 快照 = 失败任务
        # （error = **原异常**保留）+ handler 任务（**独立任务** · 上游同构）。
        # ⚠️ 登记：handler **失败**轮不产出快照事件（轮在 ⑥ 前抛出 · stream
        # 无该轮事件）= freegraph 既有失败轮观察面 · 非本 feature 收窄。
        from freegraph.contracts import PregelTask

        def bad(s):
            raise ConnectionError("original")

        def handler(s, error: NodeError):
            return {"log": ["recovered"]}

        b = StateGraph(_S)
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        events = list(b.compile().stream({"log": []}, stream_mode="tasks"))
        tasks: list[PregelTask] = []
        for e in events:
            payload = e["payload"] if isinstance(e, dict) else e
            if isinstance(payload, PregelTask):
                tasks.append(payload)
        by_name = {t.name: t for t in tasks}
        assert "bad" in by_name, [t.name for t in tasks]
        assert "__error_handler__bad" in by_name, [t.name for t in tasks]
        assert isinstance(by_name["bad"].error, ConnectionError)
        assert str(by_name["bad"].error) == "original"  # 原异常快照保留
        # handler 任务成功落回 ⇒ error None + result 承载 handler 写入
        assert by_name["__error_handler__bad"].error is None

    def test_handler_not_rerouted_to_itself(self, monkeypatch) -> None:
        _no_sleep(monkeypatch)

        def bad(s):
            raise ConnectionError("x")

        def handler(s, error: NodeError):
            raise RuntimeError("handler-boom")

        b = StateGraph(_S)
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        with pytest.raises(RuntimeError, match="handler-boom"):
            b.compile().invoke({})
        # handler 节点自身失败 ⇒ 无二次路由（结构：handler 的
        # error_handler_node 恒 None · 上游 _runner.py:171-174 同款）


class TestInterruptBypass:
    """I-8 · interrupt 绕过 handler（零 handler 调用 · 图照常暂停）。"""

    def test_interrupt_bypasses_handler(self) -> None:
        calls = {"bad": 0, "handler": 0}

        def bad(s):
            calls["bad"] += 1
            interrupt("need-human")

        def handler(s, error: NodeError):
            calls["handler"] += 1
            return {}

        from freegraph.persistence import MemorySaver

        b = StateGraph(_S)
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        app = b.compile(checkpointer=MemorySaver())
        app.invoke({"log": []}, {"configurable": {"thread_id": "t-int-handler"}})
        assert calls == {"bad": 1, "handler": 0}  # 中断非异常 ⇒ 不进 handler 路由


class _SR(TypedDict):
    """reducer schema（兄弟写入可观察合并 · X-06 关联判据用）。"""

    log: Annotated[list, operator.add]


_CONFIG1: dict = {"max_concurrency": 1}  # 确定性执行序（提交序 = 节点名序）


class TestMultiTaskRoundSiblingSemantics:
    """③″ 兄弟任务存续语义（2026-12-13 发起者拍板选项 A · X-06 关联）。

    上游实测（2026-12-13 探针 · A/B/C 三形态）：同轮多任务时 **handled 失败的
    兄弟任务照常执行**（``_runner.py:330-333`` ``_should_stop_others`` 只在
    **未处理**失败时停止 ⇒ ``handled_exception_ids`` 豁免）⇒ freegraph 同款：
    handler 可达（``error_handler_node`` 非 ``None``）失败的 error **不取消**
    排队兄弟（修复前：任何 error 即取消 ⇒ 兄弟写入静默丢失）。

    ⚠️ **X-06 偏离登记**：上游 executor 收尾**无条件重抛**原始异常
    （``_executor.py:76-88`` done() 不把失败任务移出字典 · ``:110-119``
    ``__exit__`` 只豁免 ``CancelledError`` · ``SKIP_RERAISE_SET`` 仅在
    ``_should_stop_others`` 被检查 · 探针实测：A 形态「成功+失败带 handler」
    与 B 形态「双失败双 handler」均最终抛 ``RuntimeError``；C 形态单任务
    快路径正常）⇒ freegraph **不复现**收尾重抛（复现即违背 I-7「⑥ 不重抛」·
    疑似上游 bug · 详见 ``harness/verification/B29F1/manual-verification.md`` §5）。

    ⚠️ 守卫判据（不变面）：**未处理**失败 ⇒ 排队兄弟仍取消（FR-009 · 裁定 22
    「机制级」时序判据保持 · 只豁免 handler 可达失败）。
    """

    def test_routable_failure_sibling_continues(self) -> None:
        events: list[str] = []

        def good(s):
            events.append("good")
            return {"log": ["good"]}

        def bad(s):
            events.append("bad")
            raise RuntimeError("one")

        def handler(s, error: NodeError):
            events.append(f"handler:{error.node}")
            return {"log": ["handled"]}

        b = StateGraph(_SR)
        b.add_node("good", good)
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "good")
        b.add_edge(START, "bad")
        b.add_edge("good", END)
        b.add_edge("bad", END)
        r = b.compile().invoke({}, _CONFIG1)
        # 兄弟任务照常执行 + 其 writes 落库（不再静默丢失）+ handler 接管 · 无重抛
        assert events == ["bad", "good", "handler:bad"], events
        assert r["log"] == ["good", "handled"], r

    def test_two_failures_two_handlers(self) -> None:
        events: list[str] = []

        def bad1(s):
            events.append("bad1")
            raise RuntimeError("one")

        def bad2(s):
            events.append("bad2")
            raise RuntimeError("two")

        def h1(s, error: NodeError):
            events.append("h1")
            return {"log": ["h1"]}

        def h2(s, error: NodeError):
            events.append("h2")
            return {"log": ["h2"]}

        b = StateGraph(_SR)
        b.add_node("bad1", bad1, error_handler=h1)
        b.add_node("bad2", bad2, error_handler=h2)
        b.add_edge(START, "bad1")
        b.add_edge(START, "bad2")
        b.add_edge("bad1", END)
        b.add_edge("bad2", END)
        r = b.compile().invoke({}, _CONFIG1)
        # 双失败 ⇒ 双 handler 都执行（上游兄弟语义同款）· 无重抛
        assert sorted(events) == ["bad1", "bad2", "h1", "h2"], events
        assert sorted(r["log"]) == ["h1", "h2"], r

    def test_unhandled_failure_still_cancels_siblings(self) -> None:
        # 守卫：未处理失败 ⇒ 排队兄弟取消（FR-009 · 裁定 22 · 语义不变面）
        events: list[str] = []

        def aaa(s):
            events.append("aaa")
            raise RuntimeError("boom")

        def zzz(s):
            events.append("zzz")
            return {"log": ["zzz"]}

        b = StateGraph(_SR)
        b.add_node("aaa", aaa)  # 无 handler ⇒ 未处理
        b.add_node("zzz", zzz)
        b.add_edge(START, "aaa")
        b.add_edge(START, "zzz")
        b.add_edge("aaa", END)
        b.add_edge("zzz", END)
        with pytest.raises(RuntimeError):
            b.compile().invoke({}, _CONFIG1)
        # cap=1 · 提交序 aaa→zzz ⇒ zzz 排队未启动 ⇒ 取消 ⇒ 零执行
        assert events == ["aaa"], events
