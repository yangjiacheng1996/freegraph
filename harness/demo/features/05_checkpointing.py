#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 05 · 检查点与多会话隔离（MemorySaver / SqliteSaver）证明脚本。

证明：``checkpointer`` 挂载后的按 ``thread_id`` 持久化 / 恢复 / 隔离；
``get_state`` / ``get_state_history``；``MemorySaver`` 与 ``SqliteSaver``
（随进程重启仍可恢复——重新打开同一 sqlite 文件验证）。

用法：``python harness/demo/features/05_checkpointing.py``
"""

from __future__ import annotations

import operator
import sqlite3
import sys
import tempfile
from pathlib import Path
from typing import Annotated, TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.graph import END, START, RunConfig, StateGraph  # noqa: E402
from freegraph.persistence import MemorySaver, SqliteSaver  # noqa: E402


class S(TypedDict):
    count: int
    log: Annotated[list[str], operator.add]


def main() -> int:
    rep = FeatureReport(
        "05-checkpointing",
        "检查点与多会话隔离（MemorySaver / SqliteSaver）",
        "挂上 checkpointer 后，图的每一步状态按 thread_id 持久化；不同会话彼此隔离；"
        "可查询当前快照与完整历史；SqliteSaver 落盘可跨进程恢复。",
        script="harness/demo/features/05_checkpointing.py",
        docs="05_checkpointing.md",
    )

    def bump(state: S) -> dict:
        return {"count": state.get("count", 0) + 1, "log": ["bump"]}

    def note(state: S) -> dict:
        return {"log": ["note"]}

    b = StateGraph(S)
    b.add_node("bump", bump)
    b.add_node("note", note)
    b.add_edge(START, "bump")
    b.add_edge("bump", "note")
    b.add_edge("note", END)

    # ── 1. MemorySaver：多会话隔离 + 复用同一线程续算 ──────────────────────
    rep.section("1. MemorySaver：按 thread_id 隔离 + 同线程状态延续")
    app = b.compile(checkpointer=MemorySaver())
    cfg_a = RunConfig(thread_id="alice")
    cfg_b = RunConfig(thread_id="bob")

    out_a1 = app.invoke({"count": 0, "log": []}, cfg_a)
    out_a2 = app.invoke({"count": out_a1["count"]}, cfg_a)     # 续算：count 1 → 2
    app.invoke({"count": 0, "log": []}, cfg_b)                  # bob 独立线程

    snap_a = app.get_state(cfg_a)
    snap_b = app.get_state(cfg_b)
    rep.check("同线程续算：alice 的 count 累计到 2", out_a2["count"] == 2, str(out_a2))
    rep.check("不同线程隔离：alice 与 bob 的快照互不串", snap_a.values["count"] == 2 and snap_b.values["count"] == 1,
              f"alice={snap_a.values} bob={snap_b.values}")
    rep.check("get_state 无快照线程返回 None（Y-02 DIFF）", app.get_state(RunConfig(thread_id="nobody")) is None)
    rep.table(["thread_id", "values", "next", "快照数"], [
        ["alice", str(snap_a.values), str(snap_a.next), str(len(list(app.get_state_history(cfg_a))))],
        ["bob", str(snap_b.values), str(snap_b.next), str(len(list(app.get_state_history(cfg_b))))],
    ], "线程状态表")

    # ── 2. get_state_history ──────────────────────────────────────────────
    rep.section("2. get_state_history：按 checkpoint 倒序的完整历史")
    history = list(app.get_state_history(cfg_a))
    rep.check("历史条数 > 1（每步一个 checkpoint）", len(history) > 1, str(len(history)))
    rep.table(["#", "checkpoint_id（截断）", "values.count", "next"],
              [[str(i), str(s.config.configurable.get("checkpoint_id", ""))[:16],
                str(s.values.get("count")), str(s.next)]
               for i, s in enumerate(history[:8])], "alice 历史（前 8 条）")

    # ── 3. SqliteSaver：落盘 + 重新打开连接恢复 ───────────────────────────
    rep.section("3. SqliteSaver：磁盘持久化，重开连接仍可恢复")
    with tempfile.TemporaryDirectory(prefix="freegraph-demo-sqlite-") as tmp:
        db_path = Path(tmp) / "checkpoints.sqlite"
        conn = sqlite3.connect(db_path, check_same_thread=False)
        saver = SqliteSaver(conn)
        app_sqlite = b.compile(checkpointer=saver)
        cfg_s = RunConfig(thread_id="carol")
        out_s1 = app_sqlite.invoke({"count": 0, "log": []}, cfg_s)
        conn.close()

        # 模拟进程重启：重新打开同一文件
        conn2 = sqlite3.connect(db_path, check_same_thread=False)
        saver2 = SqliteSaver(conn2)
        app_sqlite2 = b.compile(checkpointer=saver2)
        snap_s = app_sqlite2.get_state(cfg_s)
        rep.check("重开 sqlite 连接后历史快照仍在", snap_s is not None and snap_s.values["count"] == 1,
                  str(snap_s.values if snap_s else None))
        out_s2 = app_sqlite2.invoke({"count": snap_s.values["count"]}, cfg_s)
        rep.check("从磁盘快照续算（count 1 → 2）", out_s2["count"] == 2, str(out_s2))
        rep.check("SqliteSaver 历史与 MemorySaver 同构（get_state_history 可用）",
                  len(list(app_sqlite2.get_state_history(cfg_s))) > 1)
        conn2.close()
        rep.table(["saver", "thread_id", "落盘文件大小 (bytes)"],
                  [["SqliteSaver", "carol", str(db_path.stat().st_size)]], "磁盘检查点")

    # ── 4. 线程管理：copy_thread / delete_thread ──────────────────────────
    rep.section("4. 线程管理：copy_thread / delete_thread（Checkpointer 方法）")
    saver2 = MemorySaver()
    app2 = b.compile(checkpointer=saver2)
    app2.invoke({"count": 0, "log": []}, RunConfig(thread_id="src"))
    saver2.copy_thread("src", "dst")
    rep.check("copy_thread 复制线程历史", app2.get_state(RunConfig(thread_id="dst")) is not None)
    saver2.delete_thread("src")
    rep.check("delete_thread 删除后 get_state 返回 None",
              app2.get_state(RunConfig(thread_id="src")) is None)
    rep.check("被复制的 dst 线程不受影响", app2.get_state(RunConfig(thread_id="dst")) is not None)

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
