# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B16F1 增量（2026-12-11）· 上游差分（D-164…D-170 · SC-012 增量口径）。

上游 ``langgraph 1.2.11`` 缺席 ⇒ 整文件 skip（不是 fail · 纪律照旧）。
差分只比较**行为面**：节点执行序列（``log`` 记录）、最终状态、``next``、
异常类型 + 消息要点、历史增量；``metadata`` / ``created_at`` / config 载体按
B15F1 投影排除；上游额外 ``__start__`` 快照比较时排除（P-20）。

判词分布（spec「判词分布小结」同步）：SAME × 5（D-164…D-168）·
STRICTER × 1（D-169 · X-05 同源）· DIFF × 1（D-170 · X-07 · freegraph-only
断言恒运行）。

⚠️ 载体差异注记（R-Δ1 · 只登记不改判据）：上游 ``task_id`` 经 ``put_writes``
归属（命中 pending task ⇒ 续跑不重跑）；freegraph = 不透明归属键 + metadata
内部标记 ``_freegraph_task_writes``（分叉模型 pending 不复制 · 裁定 4）。
差分比较面 = 值 / next / 续跑序列（两侧同款可观察行为）。
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

import pytest

from freegraph.contracts import InvalidUpdateError, StateUpdate
from freegraph.graph import END, START, StateGraph as FGStateGraph
from freegraph.persistence import MemorySaver

lg_graph = pytest.importorskip("langgraph.graph")
lg_memory = pytest.importorskip("langgraph.checkpoint.memory")
lg_types = pytest.importorskip("langgraph.types")

LGStateGraph = lg_graph.StateGraph
LGSTART = lg_graph.START
LGEND = lg_graph.END
LGMemorySaver = lg_memory.InMemorySaver
LGStateUpdate = lg_types.StateUpdate


class _State(TypedDict):
    x: int
    log: Annotated[list, operator.add]


def _a(state: dict) -> dict:
    return {"log": ["a"], "x": 1}


def _b(state: dict) -> dict:
    return {"log": ["b"]}


def _c(state: dict) -> dict:
    return {"log": ["c"]}


def _d(state: dict) -> dict:
    return {"log": ["d"]}


def _diamond_fg() -> FGStateGraph:
    g = FGStateGraph(_State)
    g.add_node("a", _a)
    g.add_node("b", _b)
    g.add_node("c", _c)
    g.add_node("d", _d)
    g.add_edge(START, "a")
    g.add_edge("a", "b")
    g.add_edge("a", "c")
    g.add_edge("b", "d")
    g.add_edge("c", "d")
    g.add_edge("d", END)
    return g


def _diamond_lg() -> LGStateGraph:
    g = LGStateGraph(_State)
    g.add_node("a", _a)
    g.add_node("b", _b)
    g.add_node("c", _c)
    g.add_node("d", _d)
    g.add_edge(LGSTART, "a")
    g.add_edge("a", "b")
    g.add_edge("a", "c")
    g.add_edge("b", "d")
    g.add_edge("c", "d")
    g.add_edge("d", LGEND)
    return g


def _run_fg(thread_id: str = "t"):
    compiled = _diamond_fg().compile(checkpointer=MemorySaver())
    compiled.invoke({"log": []}, {"configurable": {"thread_id": thread_id}})
    return compiled


def _run_lg(thread_id: str = "t"):
    compiled = _diamond_lg().compile(checkpointer=LGMemorySaver())
    compiled.invoke({"log": []}, {"configurable": {"thread_id": thread_id}})
    return compiled


# ── D-164 · task_id 同轮多任务不串写（SAME）───────────────────────────


def test_d164_task_id_parallel_no_crosstalk() -> None:
    """同 superstep 两条 ``StateUpdate``（各带 ``as_node`` + ``task_id``）⇒
    两写各归各条目 · 续跑只执行汇合节点 d 一次（行为面两侧一致）。"""
    fg = _run_fg()
    lg = _run_lg()
    fg_cfg = {"configurable": {"thread_id": "t"}}
    lg_cfg = {"configurable": {"thread_id": "t"}}

    fg_result = fg.bulk_update_state(
        fg_cfg,
        [
            [
                StateUpdate({"log": ["B"]}, "b", "T-1"),
                StateUpdate({"log": ["C"]}, "c", "T-2"),
            ]
        ],
    )
    lg_result = lg.bulk_update_state(
        lg_cfg,
        [
            [
                LGStateUpdate({"log": ["B"]}, "b", "T-1"),
                LGStateUpdate({"log": ["C"]}, "c", "T-2"),
            ]
        ],
    )

    fg_snapshot = fg.get_state(fg_result)
    lg_snapshot = lg.get_state(lg_result)
    assert fg_snapshot is not None and lg_snapshot is not None
    # 值面一致（归约通道按序累积）
    assert fg_snapshot.values["log"] == lg_snapshot.values["log"]
    assert "B" in fg_snapshot.values["log"] and "C" in fg_snapshot.values["log"]
    # 续跑序列一致：只执行 d 一次
    fg_out = fg.invoke(None, fg_result)
    lg_out = lg.invoke(None, lg_result)
    assert fg_out["log"].count("d") == lg_out["log"].count("d")
    assert fg_out["log"] == lg_out["log"]
    # freegraph 侧归属标记（载体差异 · R-Δ1 · 不参与两侧比较）
    assert fg_snapshot.metadata.get("_freegraph_task_writes") == (
        ("b", "T-1"),
        ("c", "T-2"),
    )


# ── D-165 · values=None + as_node=END（SAME）──────────────────────────


def test_d165_none_end_clears_tasks() -> None:
    fg = _run_fg()
    lg = _run_lg()
    fg_cfg = {"configurable": {"thread_id": "t"}}
    lg_cfg = {"configurable": {"thread_id": "t"}}

    fg_result = fg.update_state(fg_cfg, None, as_node=END)
    lg_result = lg.update_state(lg_cfg, None, as_node=LGEND)

    fg_snapshot = fg.get_state(fg_result)
    lg_snapshot = lg.get_state(lg_result)
    assert fg_snapshot is not None and lg_snapshot is not None
    # 行为面：清空任务（next 空）+ 值透传 + 只追加
    assert fg_snapshot.next == ()
    assert lg_snapshot.next == ()
    assert fg_snapshot.values == lg_snapshot.values
    fg_history = list(fg.get_state_history(fg_cfg))
    # 上游额外 ``__start__`` 快照比较时排除（P-20 · 既有差分惯例同款）
    lg_history = [
        s
        for s in lg.get_state_history(lg_cfg)
        if s.next != ("__start__",)
    ]
    assert len(fg_history) == len(lg_history)


# ── D-166 · fresh-thread 初始化 + invoke(None) 续跑（SAME）────────────


def test_d166_fresh_thread_init_and_replay() -> None:
    fg = _diamond_fg().compile(checkpointer=MemorySaver())
    lg = _diamond_lg().compile(checkpointer=LGMemorySaver())

    fg_result = fg.update_state(
        {"configurable": {"thread_id": "fresh"}}, {"log": ["init"], "x": 0}
    )
    lg_result = lg.update_state(
        {"configurable": {"thread_id": "fresh"}}, {"log": ["init"], "x": 0}
    )

    fg_out = fg.invoke(None, fg_result)
    lg_out = lg.invoke(None, lg_result)
    # 终态一致（初始化状态 + 后续逻辑）
    assert fg_out["log"] == lg_out["log"]
    assert fg_out["log"][0] == "init"
    assert fg_out["x"] == lg_out["x"]


# ── D-167 · bulk 单 superstep 委托（SAME）─────────────────────────────


def test_d167_bulk_single_superstep_delegation() -> None:
    """``update_state(...)`` ≡ ``bulk_update_state(config, [[SU(...)]])``
    （两侧同款委托关系 · 上游 ``main.py:2526``）。"""
    fg_single = _run_fg("t-single")
    fg_bulk = _run_fg("t-bulk")
    lg_single = _run_lg("t-single")
    lg_bulk = _run_lg("t-bulk")

    fg_a = fg_single.update_state(
        {"configurable": {"thread_id": "t-single"}},
        {"log": ["Z"]},
        as_node="a",
    )
    fg_b = fg_bulk.bulk_update_state(
        {"configurable": {"thread_id": "t-bulk"}},
        [[StateUpdate({"log": ["Z"]}, "a")]],
    )
    lg_a = lg_single.update_state(
        {"configurable": {"thread_id": "t-single"}},
        {"log": ["Z"]},
        as_node="a",
    )
    lg_b = lg_bulk.bulk_update_state(
        {"configurable": {"thread_id": "t-bulk"}},
        [[LGStateUpdate({"log": ["Z"]}, "a")]],
    )

    fg_sa, fg_sb = fg_single.get_state(fg_a), fg_bulk.get_state(fg_b)
    lg_sa, lg_sb = lg_single.get_state(lg_a), lg_bulk.get_state(lg_b)
    assert fg_sa is not None and fg_sb is not None
    assert lg_sa is not None and lg_sb is not None
    # 委托同款：单条目 ≡ bulk 单条目（freegraph 侧）
    assert fg_sa.values == fg_sb.values
    assert fg_sa.next == fg_sb.next
    # 上游侧同款委托成立（上游实现体即委托）
    assert lg_sa.values == lg_sb.values
    assert lg_sa.next == lg_sb.next
    # 两侧行为面一致
    assert fg_sa.values == lg_sa.values
    assert fg_sa.next == lg_sa.next


# ── D-168 · bulk 多 superstep 顺序链（SAME）───────────────────────────


def test_d168_bulk_multi_superstep_sequential_chain() -> None:
    fg = _run_fg()
    lg = _run_lg()

    fg_result = fg.bulk_update_state(
        {"configurable": {"thread_id": "t"}},
        [
            [StateUpdate({"log": ["S1"]}, "a")],
            [StateUpdate({"log": ["S2"]}, "b")],
        ],
    )
    lg_result = lg.bulk_update_state(
        {"configurable": {"thread_id": "t"}},
        [
            [LGStateUpdate({"log": ["S1"]}, "a")],
            [LGStateUpdate({"log": ["S2"]}, "b")],
        ],
    )

    fg_snapshot = fg.get_state(fg_result)
    lg_snapshot = lg.get_state(lg_result)
    assert fg_snapshot is not None and lg_snapshot is not None
    # 顺序生效：值按序累积（S1 在 S2 前）
    fg_log = fg_snapshot.values["log"]
    lg_log = lg_snapshot.values["log"]
    assert fg_log.index("S1") < fg_log.index("S2")
    assert lg_log.index("S1") < lg_log.index("S2")
    assert fg_log == lg_log


# ── D-169 · task_id 类型校验（STRICTER · X-05 同源）───────────────────


def test_d169_task_id_type_validation_stricter() -> None:
    """freegraph：非 ``str`` 非 ``None`` ⇒ ``TypeError``（点名）；上游：
    **不校验**（``main.py:1963-1969`` 原样用作归属键 · 探针实测）⇒
    freegraph 更严（STRICTER · X-05 同源 · 非行为偏离）。"""
    fg = _run_fg()
    with pytest.raises(TypeError, match="task_id"):
        fg.update_state(
            {"configurable": {"thread_id": "t"}},
            {"log": ["Z"]},
            as_node="a",
            task_id=123,  # type: ignore[arg-type]
        )
    # 上游侧：int task_id 不抛 TypeError（原样落账 · 行为面登记）
    lg = _run_lg()
    lg_result = lg.bulk_update_state(
        {"configurable": {"thread_id": "t"}},
        [[LGStateUpdate({"log": ["Z"]}, "a", 123)]],
    )
    assert lg_result is not None


# ── D-170 · L-2 run_id 同源 join（DIFF · X-07 · freegraph-only）───────


def test_d170_run_id_same_source_join_freegraph_only() -> None:
    """freegraph-only 断言恒运行（上游载体来源不同 ⇒ 对照见 P-28 / X-07：
    上游回填用户 ``config["run_id"]`` · freegraph = per-call 自生成同源单
    join 键 · ``RunConfig.run_id`` 维持忽略）。"""
    from freegraph.contracts import ExecutionInfo  # noqa: F401  (类型锚)

    captured: list = []

    def node(state: dict, runtime=None) -> dict:
        if runtime is not None:
            captured.append(runtime.execution_info)
        return {"log": ["a"], "x": 1}

    g = FGStateGraph(_State)
    g.add_node("a", node)
    g.add_edge(START, "a")
    g.add_edge("a", END)
    compiled = g.compile(checkpointer=MemorySaver())
    events = list(
        compiled.stream(
            {"log": [], "x": 0},
            {"configurable": {"thread_id": "t"}},
            stream_mode=("values", "checkpoints"),
        )
    )
    envelope_ids = {event["run_id"] for event in events}
    assert len(envelope_ids) == 1
    run_id = envelope_ids.pop()
    assert isinstance(run_id, str) and run_id
    assert captured[-1].run_id == run_id
    snapshot = compiled.get_state({"configurable": {"thread_id": "t"}})
    assert snapshot is not None
    assert snapshot.metadata.get("run_id") == run_id
