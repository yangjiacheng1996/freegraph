# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · 边缘语义登记测试（T048 · FR-010 · R-11 清单 E-a…E-k 抽样承载）。

判据来源：research **R-11** 处置清单（E-a…E-k 逐场景）+ 上游 ``langgraph``
1.2.11 探针实测（2026-12-13）。

**承载范围**（tasks T048 ①…⑧）：

* ① E-b resume-safe failures 探针（handler × checkpointer · 失败溯源落点 =
  ``PregelTask.error`` 快照 · ③″ 在快照前）—— 结构差异登记见用例 docstring；
* ② E-c 节点体自抛 ``asyncio.CancelledError``（sync 现状 = ``BaseException``
  中止面 · B30F1 对位注记）；
* ③ E-g 重试 / handler 不消耗 recursion_limit step（同轮内 · trace superstep
  同值探针）；
* ④ E-h ``max_concurrency`` 槽位语义（重试序列占任务槽 · 上游同构）；
* ⑤ E-i streaming 三入口一致（``_stream_tick`` 路径策略生效）；
* ⑥ E-j handler 失败可观察细节（trace record 面 · 与既有 ``PregelTask``
  快照面互补 —— 快照面已由 ``test_b29f1_error_handler.py`` 承载）；
* ⑦ E-k 隐藏 handler 节点导出面（KR-6 · 上游探针同款**不过滤**）；
* ⑧ D-25 边缘矩阵抽样（retry × cache × handler × streaming × 并发 组合）。

**不在本文件承载**（既有归属）：E-a（D-10 差分钉死）· E-d（X-04 不做）·
E-e（B27F1 缺席登记 · manual-verification §5）· E-f（D-16 钉死）。
"""

from __future__ import annotations

import asyncio
import operator
from typing import Annotated, TypedDict

import pytest

from freegraph.contracts import CachePolicy, NodeError, RetryPolicy
from freegraph.graph import END, START, StateGraph
from freegraph.persistence.memory import MemorySaver


class _TraceSink:
    """trace record 捕获端（tests/observability ``RecordingSink`` 的最小对位）。"""

    def __init__(self) -> None:
        self.records: list = []
        self.started: list = []
        self.ended: list = []

    def on_span_start(self, span) -> None:
        self.started.append(span)

    def on_span_end(self, span) -> None:
        self.ended.append(span)

    def on_trace_record(self, record) -> None:
        self.records.append(record)


class _S(TypedDict):
    log: list


class _SR(TypedDict):
    """reducer schema（④ 并发双节点同轮写 log 用）。"""

    log: Annotated[list, operator.add]


def _no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    import freegraph.runtime._retry as retry_mod

    monkeypatch.setattr(retry_mod, "_sleep", lambda s: None)
    monkeypatch.setattr(retry_mod, "_uniform", lambda a, b: 0.0)


class TestResumeSafeFailures:
    """① E-b · handler × checkpointer 探针（文档 :416-420 对位）。

    ⚠️ **结构差异登记**（拆分而不删 · X-05/X-06 关联）：上游 resume-safe 机制
    = **error channel writes 持久化**（``schedule_error_handler`` 先落
    ``__error__`` / ``__error_source_node__`` 再跑 handler · resume 时不重执行
    失败节点）；freegraph **无 ``__error__`` channel writes 结构面** ⇒
    失败溯源落点 = **``PregelTask.error`` 快照**（③″ 在快照前 · 本用例钉死）
    + trace record ``error`` 字段。B30F1 / 持久化后端（B7F2+）若引入 error
    channel 面需重新对位。
    """

    def test_handler_round_with_checkpointer_resumable(self) -> None:
        def bad(s):
            raise ConnectionError("original")

        def handler(s, error: NodeError):
            return {"log": ["recovered"]}

        b = StateGraph(_S)
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        b.add_edge("bad", END)
        app = b.compile(checkpointer=MemorySaver())

        r = app.invoke({"log": []}, {"thread_id": "t"})
        assert r == {"log": ["recovered"]}
        # 快照可读（handled 轮不破坏 resume 状态）
        snap = app.get_state({"thread_id": "t"})
        assert snap is not None
        # 同 thread 二次调用（已完成线程 · 无 pending）⇒ 终态返回
        # （B15F1/B16F1 resume 语义域 · 本用例只钉「handled 轮不破坏 resume」）
        r2 = app.invoke({"log": ["more"]}, {"thread_id": "t"})
        assert r2 == {"log": ["recovered"]}, r2

    def test_failure_provenance_in_task_snapshot(self) -> None:
        # 失败溯源落点 = PregelTask.error（③″ 在快照前）—— 与
        # test_handled_round_snapshot_keeps_original_error 同源判据的
        # **checkpointer 在场**变体（E-b 判据面）。
        from freegraph.contracts import PregelTask

        def bad(s):
            raise ConnectionError("original")

        def handler(s, error: NodeError):
            return {"log": ["recovered"]}

        b = StateGraph(_S)
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        b.add_edge("bad", END)
        app = b.compile(checkpointer=MemorySaver())
        tasks: list[PregelTask] = []
        for e in app.stream({"log": []}, {"thread_id": "t"}, stream_mode="tasks"):
            payload = e["payload"] if isinstance(e, dict) else e
            if isinstance(payload, PregelTask):
                tasks.append(payload)
        by_name = {t.name: t for t in tasks}
        assert isinstance(by_name["bad"].error, ConnectionError)
        assert str(by_name["bad"].error) == "original"


class TestCancelledErrorSyncSemantics:
    """② E-c · 节点体自抛 ``asyncio.CancelledError`` 登记。

    sync 现状：``CancelledError`` 是 ``BaseException``（py3.8+）⇒ **不进**
    ``_worker`` 结果槽（只捕 ``Exception``）⇒ ``future.result()`` 重抛 ⇒
    **中止整轮**（重试引擎 ``except Exception`` 同样不拦）⇒ 普通异常之外的
    ``BaseException`` 中止面同款。上游对位：async 路径转
    ``NodeCancelledError``（``_retry.py:637-640``）⇒ **B30F1 承接**（显式
    登记 · MUST NOT 静默）。
    """

    def test_cancelled_error_propagates_without_retry(self, monkeypatch) -> None:
        _no_sleep(monkeypatch)
        calls = {"n": 0}

        def cancel_node(s):
            calls["n"] += 1
            raise asyncio.CancelledError()

        b = StateGraph(_S)
        b.add_node("n", cancel_node, retry_policy=RetryPolicy(max_attempts=3))
        b.add_edge(START, "n")
        b.add_edge("n", END)
        with pytest.raises(asyncio.CancelledError):
            b.compile().invoke({"log": []})
        assert calls["n"] == 1  # BaseException ⇒ 零重试（不进结果槽）


class TestRecursionLimitNotConsumed:
    """③ E-g · 重试 attempt / handler 任务**不消耗** recursion_limit step。

    同轮内完成（上游同款）⇒ trace record 的 ``superstep`` 字段：失败任务与
    其 handler **同值**；重试序列不推进 superstep。
    """

    def test_retry_and_handler_share_superstep(self) -> None:
        calls = {"n": 0}

        def bad(s):
            calls["n"] += 1
            raise ConnectionError("boom")

        def handler(s, error: NodeError):
            return {"log": ["recovered"]}

        b = StateGraph(_S)
        b.add_node("bad", bad, retry_policy=RetryPolicy(max_attempts=2),
                   error_handler=handler)
        b.add_edge(START, "bad")
        b.add_edge("bad", END)
        sink = _TraceSink()
        # recursion_limit 收紧到 3 ⇒ 重试 2 次 + handler 仍须完成（不占 step）
        r = b.compile(tracer=sink).invoke(
            {"log": []}, {"recursion_limit": 3}
        )
        assert r == {"log": ["recovered"]}
        assert calls["n"] == 2
        recs = {rec.node: rec for rec in sink.records}
        assert recs["bad"].superstep == recs["__error_handler__bad"].superstep


class TestMaxConcurrencySlot:
    """④ E-h · 重试序列**占用任务槽位**（一任务一线程至其重试耗尽 · 上游同构）。"""

    def test_retry_sequence_occupies_slot(self, monkeypatch) -> None:
        _no_sleep(monkeypatch)
        events: list[str] = []

        def make(tag: str, fail_times: int):
            def fn(s):
                # 每次**尝试**一条事件（fn 被重试引擎重复调用 · 计数跨调用）
                events.append(tag)
                if events.count(tag) <= fail_times:
                    raise ConnectionError("transient")
                return {"log": [tag]}

            return fn

        b = StateGraph(_SR)  # reducer（同轮双写合法）
        b.add_node("a", make("a", 2), retry_policy=RetryPolicy(max_attempts=3))
        b.add_node("b", make("b", 0))
        b.add_edge(START, "a")
        b.add_edge(START, "b")
        b.add_edge("a", END)
        b.add_edge("b", END)
        # cap=1 ⇒ a 的整个重试序列在一个槽内完成（2 败 1 成）⇒ b 全程等待
        b.compile().invoke({"log": []}, {"max_concurrency": 1})
        assert events == ["a", "a", "a", "b"], events


class TestStreamingPolicyEffective:
    """⑤ E-i · streaming 路径 ③″/策略同窗口生效（三入口一致 · B28F1 R-5）。"""

    def test_stream_path_handler_effective(self) -> None:
        def bad(s):
            raise ConnectionError("boom")

        def handler(s, error: NodeError):
            return {"log": ["recovered"]}

        b = StateGraph(_S)
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        b.add_edge("bad", END)
        chunks = list(b.compile().stream({"log": []}, stream_mode="updates"))
        # handler 写入经正常提交路径出现在 updates 流中
        flat = str(chunks)
        assert "recovered" in flat
        assert any(isinstance(c, dict) for c in chunks)


class TestHandlerFailureTraceRecord:
    """⑥ E-j · trace record 面补充观察（与既有 ``PregelTask`` 快照面互补）。

    既有承载：``test_b29f1_error_handler.py::TestHandlerFailure``
    （轮错误 = handler 异常 + 快照保留原异常）。本用例 = **trace record**
    观察面：handler 失败轮的失败任务记录 ``error`` = **原异常**（记录在
    ③″ 前已构造 · handler 失败不改写）。
    """

    def test_trace_record_keeps_original_error_on_handler_failure(self) -> None:
        def bad(s):
            raise ConnectionError("original")

        def handler(s, error: NodeError):
            raise RuntimeError("handler-boom")

        b = StateGraph(_S)
        b.add_node("bad", bad, error_handler=handler)
        b.add_edge(START, "bad")
        b.add_edge("bad", END)
        sink = _TraceSink()
        with pytest.raises(RuntimeError):
            b.compile(tracer=sink).invoke({"log": []})
        rec = next(r for r in sink.records if r.node == "bad")
        assert isinstance(rec.error, ConnectionError)
        assert str(rec.error) == "original"


class TestHiddenHandlerNodeExport:
    """⑦ E-k · KR-6 导出面探针（隐藏 handler 节点 ``get_graph`` 显示与否）。

    ⚠️ **KR-6 销账**（2026-12-13 上游探针实测）：上游
    ``CompiledStateGraph.get_graph()`` **不过滤**隐藏 handler 节点（节点列
    表逐字含 ``__error_handler__bad`` · ``main.py:845-870`` 初查证实）⇒
    freegraph 同款**不过滤**（判词 SAME · 差分免承载）。
    """

    def test_get_graph_shows_hidden_handler_node(self) -> None:
        b = StateGraph(_S)
        b.add_node("bad", lambda s: {}, error_handler=lambda s, e: {})
        b.add_edge(START, "bad")
        b.add_edge("bad", END)
        g = b.compile().get_graph()
        ids = [n.id for n in g.nodes]
        assert "__error_handler__bad" in ids  # 上游同款不过滤
        assert "bad" in ids


class TestEdgeMatrixSampling:
    """⑧ D-25 · 边缘矩阵抽样（retry × cache × handler × streaming × 并发）。"""

    def test_policy_matrix_sampling_streaming(self, monkeypatch) -> None:
        _no_sleep(monkeypatch)
        calls = {"n": 0, "h": 0}

        def flaky(s):
            calls["n"] += 1
            if calls["n"] == 1:
                raise ConnectionError("transient")
            return {"log": ["ok"]}

        def handler(s, error: NodeError):
            calls["h"] += 1
            return {"log": ["h"]}

        b = StateGraph(_S)
        b.add_node(
            "n",
            flaky,
            retry_policy=RetryPolicy(max_attempts=3),
            cache_policy=CachePolicy(ttl=60),
            error_handler=handler,
        )
        b.add_edge(START, "n")
        b.add_edge("n", END)
        app = b.compile()
        # streaming 入口 · cap=1 · 首invoke：重试第 2 次成（handler 不触发）
        chunks = list(app.stream({"log": []}, {"max_concurrency": 1},
                                 stream_mode="updates"))
        assert "ok" in str(chunks)
        assert calls == {"n": 2, "h": 0}
        # 二次 invoke（同输入）⇒ 缓存命中（节点体零执行）
        app.invoke({"log": []}, {"max_concurrency": 1})
        assert calls == {"n": 2, "h": 0}  # 命中 ⇒ 不再执行 · handler 仍零触发