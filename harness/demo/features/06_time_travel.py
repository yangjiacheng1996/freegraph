#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 06 · 时间旅行（历史查询 / 回放 / update_state / 分叉）证明脚本。

证明：从历史 checkpoint 回放（``invoke(None, snapshot.config)``）；
``update_state(...)`` 改写状态并返回新 config；分叉不污染原线程历史；
``bulk_update_state`` 顺序链批量更新。

用法：``python harness/demo/features/06_time_travel.py``
"""

from __future__ import annotations

import operator
import sys
from pathlib import Path
from typing import Annotated, TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import END, START, RunConfig, StateGraph  # noqa: E402
from freegraph.persistence import MemorySaver  # noqa: E402


class S(TypedDict):
    value: int
    steps: Annotated[list[str], operator.add]


def main() -> int:
    rep = FeatureReport(
        "06-time-travel",
        "时间旅行（历史回放 / 改写状态 / 分叉）",
        "每一步兜有 checkpoint：可从任意历史快照重放、用 update_state 改写状态再续跑、"
        "分叉出新时间线而不污染原历史；bulk_update_state 支持顺序批量改写。",
        script="harness/demo/features/06_time_travel.py",
        docs="06_time_travel.md",
    )

    def step_a(state: S) -> dict:
        return {"value": state["value"] + 1, "steps": ["a"]}

    def step_b(state: S) -> dict:
        return {"value": state["value"] * 10, "steps": ["b"]}

    def step_c(state: S) -> dict:
        return {"value": state["value"] + 5, "steps": ["c"]}

    b = StateGraph(S)
    b.add_node("a", step_a)
    b.add_node("b", step_b)
    b.add_node("c", step_c)
    b.add_edge(START, "a")
    b.add_edge("a", "b")
    b.add_edge("b", "c")
    b.add_edge("c", END)
    app = b.compile(checkpointer=MemorySaver())
    cfg = RunConfig(thread_id="travel")

    final = app.invoke({"value": 1, "steps": []}, cfg)
    rep.check("原始执行：(1+1)*10+5 = 25", final["value"] == 25, str(final))
    rep.code(f"最终状态：{final}", "原始执行结果")

    history = list(app.get_state_history(cfg))
    original_final = history[0]
    original_final_id = original_final.config.configurable.get("checkpoint_id")
    rows = []
    for i, snap in enumerate(history):
        rows.append([str(i), str(snap.values), str(snap.next)])
    rep.table(["#", "values", "next"], rows, "完整历史（倒序 · 最新在前）")

    # ── 1. 回放：从中间快照重新执行 ───────────────────────────────────────
    rep.section("1. 回放：从「a 之后」的快照重放")
    after_a = next(s for s in history if s.values.get("steps") == ["a"])
    resumed = app.invoke(None, after_a.config)
    rep.check("从 a 之后重放得到同一最终结果（确定性重放）",
              resumed["value"] == 25 and resumed["steps"] == ["a", "b", "c"], str(resumed))
    rep.table(["快照", "values", "重放结果"],
              [["after_a（next=('b',)）", str(after_a.values), str(resumed)]], "重放")

    # ── 2. update_state：改写历史状态再续跑（分叉）────────────────────────
    rep.section("2. update_state：从 after_a 分叉（a 后把 value 改成 7）")
    new_cfg = app.update_state(after_a.config, {"value": 7}, as_node="a")
    rep.check("update_state 返回新的 RunConfig（fork 起点）", new_cfg is not None)
    forked = app.invoke(None, new_cfg)
    rep.check("分叉时间线：(7)*10+5 = 75", forked["value"] == 75, str(forked))
    rep.check("分叉包含 b / c 新步骤（steps=['a','b','c']）", forked["steps"] == ["a", "b", "c"], str(forked))

    # 分叉不污染原历史：旧快照原样保留（仍可重放回 25），新时间线追加在同一线程历史中
    all_history = list(app.get_state_history(cfg))
    preserved = [
        s for s in all_history
        if s.config.configurable.get("checkpoint_id") == original_final_id
    ]
    rep.check("分叉不污染原历史：原最终快照（同一 checkpoint_id）仍在历史中且值未变",
              len(preserved) == 1 and preserved[0].values["value"] == 25 and preserved[0].values["steps"] == ["a", "b", "c"],
              str(preserved[0].values if preserved else "missing"))
    rep.check("分叉后历史变长（新时间线追加在同一线程历史中）",
              len(all_history) > len(history), f"{len(history)} → {len(all_history)}")
    replay_original = app.invoke(None, preserved[0].config)
    rep.check("原快照单独重放仍得 25（旧时间线未受影响）", replay_original["value"] == 25, str(replay_original))
    latest = app.get_state(cfg)
    rep.table(["时间线", "value", "steps"], [
        ["分叉（update_state 返回的新 config · 最新快照）", str(latest.values["value"]), str(latest.values["steps"])],
        ["原快照重放（保留的历史 checkpoint）", str(replay_original["value"]), str(replay_original["steps"])],
    ], "时间线对比")

    # ── 3. bulk_update_state：两次顺序更新 ────────────────────────────────
    rep.section("3. bulk_update_state：按 superstep 顺序链批量改写")
    from freegraph.contracts import StateUpdate  # noqa: PLC0415

    bulk_cfg = app.bulk_update_state(
        after_a.config,
        [
            [StateUpdate(values={"value": 2}, as_node="a")],
            [StateUpdate(values={"value": 3}, as_node="a")],
        ],
    )
    bulk_out = app.invoke(None, bulk_cfg)
    rep.check("顺序链后写生效（value=3 ⇒ 3*10+5 = 35）", bulk_out["value"] == 35, str(bulk_out))

    # ── 4. 指定 task_id 精确回退（update_state(task_id=)）─────────────────
    rep.section("4. 精确回退：update_state(task_id=) 找到赢家任务")
    rows = []
    for i, snap in enumerate(history):
        for task in snap.tasks:
            rows.append([str(i), snap.values.get("steps") and snap.values["steps"][-1] or "-", task.name, task.id])
    rep.table(["快照#", "步骤", "pending task.name", "task.id"], rows[:6], "任务归属键")
    rep.note("update_state(config, values, task_id=...) 可用 task.id 精确归属某任务的写入位置。")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
