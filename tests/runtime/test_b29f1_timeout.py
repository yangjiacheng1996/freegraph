# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · US3 超时判据测试（T026 · FR-004 · I-9 · 候选 ④ 裁决 A）。

**TDD 先红**：本文件在 T027 落地前为红（compile 拒绝未接线）。

判据来源：上游 ``langgraph`` 1.2.11 **2026-12-12 探针实测**（本文件口径的权威）：

* ``add_node(timeout=≤0)`` ⇒ **调用时** ``ValueError``（字段名逐字
  "{field} must be greater than 0" · 上游 ``state.py:776`` coerce 时机）；
* sync 节点 + timeout ⇒ **``compile()`` 时** ``ValueError``（文案逐字 ·
  上游 ``main.py:933-936`` Pregel.validate 路径）；
* ⚠️ **上游 ``builder.validate()`` 不拒绝**（探针实测 NO RAISE · timeout 检查
  属 compile 路径）⇒ freegraph 同款：**不**接入 ``validate()``（原契约 I-9
  「双入口同拒」表述经探针订正 · 实施轮修订登记 · 拆分而不删）；
* 三形态（float / timedelta / TimeoutPolicy）正值为**接受面**（拒绝只发生在
  ≤0 coerce 与 compile）。

载体判据（NodeTimeoutError 六字段 / 双消息模板 / 不继承内置 TimeoutError /
默认可重试）= ``tests/contracts/test_b29f1_contracts.py``（T011）承载 ·
本文件仅做集成级复核（⑥）。
"""

from __future__ import annotations

from datetime import timedelta
from typing import TypedDict

import pytest

from freegraph.contracts import NodeTimeoutError, RetryPolicy, TimeoutPolicy
from freegraph.contracts.errors import FreegraphError
from freegraph.graph import END, START, StateGraph

_REJECT_MSG = (
    "Node timeouts are only supported for async nodes because sync Python "
    "execution cannot be safely cancelled in-process. Node 'n' is sync."
)


class _S(TypedDict):
    x: int


def _node(s):
    return {}


class TestCallTimeCoercion:
    """① add_node 调用时 coerce（≤0 ⇒ 当场 ValueError · 文案逐字）。"""

    @pytest.mark.parametrize(
        "tv",
        [0, -1, 0.0, timedelta(0), timedelta(seconds=-2), TimeoutPolicy(run_timeout=-1)],
    )
    def test_non_positive_raises_run_timeout_message(self, tv) -> None:
        with pytest.raises(ValueError) as ei:
            StateGraph(_S).add_node("n", _node, timeout=tv)
        assert str(ei.value) == "run_timeout must be greater than 0"

    def test_idle_timeout_zero_message(self) -> None:
        with pytest.raises(ValueError) as ei:
            StateGraph(_S).add_node("n", _node, timeout=TimeoutPolicy(idle_timeout=0))
        assert str(ei.value) == "idle_timeout must be greater than 0"

    @pytest.mark.parametrize(
        "tv", [60, timedelta(seconds=5), TimeoutPolicy(run_timeout=120, idle_timeout=30)]
    )
    def test_positive_three_forms_accepted(self, tv) -> None:
        # 三形态正值 = 接受面（拒绝发生在 compile · 见 TestCompileRejection）
        StateGraph(_S).add_node("n", _node, timeout=tv)


class TestCompileRejection:
    """② sync + timeout ⇒ compile 时 ValueError（文案逐字 · 候选 ④ 裁决 A）。"""

    @pytest.mark.parametrize(
        "tv", [60, timedelta(seconds=5), TimeoutPolicy(run_timeout=120, idle_timeout=30)]
    )
    def test_compile_rejects_three_forms(self, tv) -> None:
        b = StateGraph(_S)
        b.add_node("n", _node, timeout=tv)
        b.add_edge(START, "n")
        b.add_edge("n", END)
        with pytest.raises(ValueError) as ei:
            b.compile()
        assert str(ei.value) == _REJECT_MSG

    def test_first_violating_node_named(self) -> None:
        # 多节点：插入序首个违例节点被点名（上游 items() 序同款）
        b = StateGraph(_S)
        b.add_node("zz", _node, timeout=60)
        b.add_node("aa", _node, timeout=60)
        b.add_edge(START, "zz")
        with pytest.raises(ValueError) as ei:
            b.compile()
        assert "Node 'zz' is sync." in str(ei.value)

    def test_validate_does_not_reject_upstream_parity(self) -> None:
        """③ builder validate() **不拒绝**（上游 2026-12-12 探针实测 NO RAISE）。"""
        b = StateGraph(_S)
        b.add_node("n", _node, timeout=60)
        b.add_edge(START, "n")
        b.add_edge("n", END)
        assert b.validate() is b  # 同构登记：timeout 拒绝属 compile 路径

    def test_no_timeout_graph_compiles_normally(self) -> None:
        """⑤ 无 timeout 图零回归（编译 + 运行照常）。"""
        b = StateGraph(_S)
        b.add_node("n", _node)
        b.add_edge(START, "n")
        b.add_edge("n", END)
        app = b.compile()
        assert app.invoke({}) == {}


class TestCarrierRecheck:
    """⑥ NodeTimeoutError 载体集成级复核（细则判据 = T011 契约测试）。"""

    def test_family_shape_and_retryability(self) -> None:
        e = NodeTimeoutError("n", 1.5, kind="run", run_timeout=1.0)
        assert isinstance(e, FreegraphError)
        assert not isinstance(e, TimeoutError)  # 怪癖照抄
        assert (e.node, e.elapsed, e.kind, e.timeout) == ("n", 1.5, "run", 1.0)
        from freegraph.contracts import default_retry_on

        assert default_retry_on(e) is True  # 默认可重试（进入重试判定）

    def test_idle_kind_template(self) -> None:
        e = NodeTimeoutError("n", 2.0, kind="idle", idle_timeout=0.5)
        assert str(e) == (
            "Node 'n' exceeded its idle timeout of 0.500s without making "
            "progress (elapsed: 2.000s)."
        )
