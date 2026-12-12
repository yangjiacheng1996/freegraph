# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · US8 `Send.timeout` GAP-1 判据测试（T045 · FR-004 · I-10）。

**TDD 先红**：本文件在 T046（fan-out timeout 平行数组 + `_inner` 安全网）
落地前为红（``Send.timeout`` 现仅携带不执行 —— GAP-1 · `_fanout.py:18-21`）。

判据来源：上游 ``langgraph`` 1.2.11 实测（``_retry.py:580-583`` 安全网 ·
``_algo.py:1104`` 生效解析 ``packet.timeout if not None else proc.timeout`` ·
``_algo.py:758`` 标准任务 ``timeout=proc.timeout``）。

⚠️ **B30F1 承接登记**（③ 结构断言的边界）：编译图中**节点级** timeout 恒
``None``（compile 拒绝 · I-9）⇒ 「Send > 节点」的完整双侧观察（节点侧非
``None`` 的生效序）只能在**手工 spec 绕过路径**（``run_super_step(s)`` · 无
compile 校验）观察 ⇒ 本文件承载该绕过路径；**计时 / 取消 / 回退执行**归
B30F1（native-async · X-03 留档）。
"""

from __future__ import annotations

import operator
from typing import TypedDict

import pytest

from freegraph.contracts import Command, RetryPolicy, Send, TimeoutPolicy
from freegraph.graph import END, START, StateGraph
from freegraph.runtime._fanout import _FanOut, _FanOutTask, _describe_fanout
from freegraph.runtime._fanout import decode_fanout as _decode_fanout
from freegraph.runtime._fanout import encode_fanout as _encode_fanout
from freegraph.runtime.channel import BinaryOperatorAggregate
from freegraph.runtime.superstep import (
    GraphSpec,
    NodeSpec,
    SchedulerState,
    run_super_step,
)


class _S(TypedDict, total=False):
    x: int


def _no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    import freegraph.runtime._retry as retry_mod

    monkeypatch.setattr(retry_mod, "_sleep", lambda s: None)
    monkeypatch.setattr(retry_mod, "_uniform", lambda a, b: 0.0)


#: 上游文案逐字（``_internal/_timeout.py:7-27`` · kind 缺省 "Node"）。
_MSG_N = (
    "Node timeouts are only supported for async nodes because sync Python "
    "execution cannot be safely cancelled in-process. Node 'n' is sync."
)


def _fanout_graph(timeout_kw: dict):
    """fan →(Send)→ n 图（timeout_kw 注入 Send）。"""
    calls: list[int] = []

    def fan(state):
        return Command(goto=[Send("n", {"x": 1}, **timeout_kw)])

    def n(state):
        calls.append(1)
        return {}

    b = StateGraph(_S)
    b.add_node("fan", fan)
    b.add_node("n", n)
    b.add_edge(START, "fan")
    b.add_edge("fan", END)
    b.add_edge("n", END)
    return b.compile(), calls


class TestSendTimeoutSafetyNet:
    """①②⑤ · 运行期安全网（先于重试循环 · 文案逐字）。"""

    def test_send_timeout_rejected_at_runtime(self) -> None:
        app, calls = _fanout_graph({"timeout": 30})
        with pytest.raises(ValueError) as ei:
            app.invoke({"x": 0})
        assert str(ei.value) == _MSG_N  # 文案逐字（I-10）
        assert calls == []  # 安全网先于节点体（上游 run_with_retry 代码序）

    def test_send_without_timeout_runs_normally(self) -> None:
        # ② 省略 + 节点无 timeout ⇒ 正常执行（不拒绝 · 基线守卫）
        app, calls = _fanout_graph({})
        app.invoke({"x": 0})
        assert calls == [1]

    def test_safety_net_precedes_retry_loop(self, monkeypatch) -> None:
        # ⑤ 配 retry_policy 亦**立即拒**（安全网先于重试循环 · 上游同款代码序）
        _no_sleep(monkeypatch)
        calls: list[int] = []

        def fan(state):
            return Command(goto=[Send("n", {"x": 1}, timeout=5)])

        def n(state):
            calls.append(1)
            return {}

        b = StateGraph(_S)
        b.add_node("fan", fan)
        b.add_node("n", n, retry_policy=RetryPolicy(max_attempts=3))
        b.add_edge(START, "fan")
        b.add_edge("fan", END)
        b.add_edge("n", END)
        with pytest.raises(ValueError) as ei:
            b.compile().invoke({"x": 0})
        assert str(ei.value) == _MSG_N
        assert calls == []  # 零尝试（重试循环未进入）


class TestEffectiveResolution:
    """③ 生效解析 = Send > 节点（省略 ⇒ 节点）· 手工 spec 绕过路径观察。

    ⚠️ B30F1 承接登记见文件头（编译图节点侧恒 None ⇒ 完整双侧序归 B30F1）。
    """

    def test_node_timeout_bypass_path_rejected(self) -> None:
        # 手工 spec（无 compile 校验 · 上游 :758 同款绕过面）⇒ 节点 timeout
        # 亦触发安全网（生效解析「省略 ⇒ 节点」的节点侧观察）
        def n(state):
            return {}

        spec = GraphSpec(
            channels={"out": BinaryOperatorAggregate("out", list, operator.add)},
            nodes={"n": NodeSpec((), n, timeout=TimeoutPolicy(run_timeout=5))},
            edges={"__start__": ("n",)},
        )
        with pytest.raises(ValueError) as ei:
            run_super_step(spec, SchedulerState())
        assert str(ei.value) == _MSG_N


class TestDescriptorShape:
    """④ 描述符键集 + ``timeout`` 键恒在（F-4 零变化 · 回归守卫）。"""

    def test_descriptor_timeout_key_always_present(self) -> None:
        d_none = _describe_fanout(
            producer_task_id="fan",
            producer_node="fan",
            target="n",
            send_index=0,
            timeout=None,
            arg={"x": 1},
        )
        assert {"producer_task_id", "producer_node", "target", "send_index",
                "timeout", "arg"} <= set(d_none)
        assert d_none["timeout"] is None  # 键恒在 · null = 未提供

        d_set = _describe_fanout(
            producer_task_id="fan",
            producer_node="fan",
            target="n",
            send_index=0,
            timeout=TimeoutPolicy(run_timeout=5),
            arg={"x": 1},
        )
        assert d_set["timeout"] is not None  # 提供 ⇒ 投影 dict（非 None）


class TestEncodeDecodeRoundTrip:
    """⑥ 导出编解码往返（timeout 投影回归 · FR-028 键必须保留）。"""

    def test_timeout_roundtrip(self) -> None:
        policy = TimeoutPolicy(run_timeout=5)
        ledger = {
            7: _FanOut(
                producer="fan",
                tasks=(
                    _FanOutTask(
                        target="n", arg={"x": 1}, index=0,
                        suppresses_static=False, timeout=policy,
                    ),
                    _FanOutTask(
                        target="m", arg={"x": 2}, index=1,
                        suppresses_static=False, timeout=None,
                    ),
                ),
                suppresses_static=False,
                producer_task_id="fan",
            )
        }
        decoded = _decode_fanout(_encode_fanout(ledger))
        tasks = decoded[7].tasks
        assert tasks[0].timeout == policy  # 有值 ⇒ 原样恢复
        assert tasks[1].timeout is None  # 无值 ⇒ None（不伪造）