#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B16F1 · 一键验收脚本（``update_state`` + 时间旅行回放）。

一条命令跑完本 feature 的机械验收：

    .venv/bin/python harness/verification/B16F1/acceptance.py

覆盖：L1 签名 / 返回载体 / 无 saver 失败；L4 显式父链（双后端）；
``update_state`` C6 合并 / 父链 / 原历史不变；任意历史 checkpoint 重放；
正常终态 no-op；branch anchor；分叉不写额外 anchor；静态 / 动态中断组合；
``Command(resume)`` 最新快照；context 不持久化；能力边界；双后端一致性；
零 env / 零出站 / ARCH-1。

**只依赖标准库 + ``freegraph`` 本身**；退出码 ``0`` = PASS · ``1`` = FAIL ·
``2`` = 环境未就绪。
"""

from __future__ import annotations

import operator
import sqlite3
import sys
from pathlib import Path
from typing import Annotated, Any, TypedDict

REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPO_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

try:
    from freegraph.contracts import Command, InvalidUpdateError, RunConfig, StateUpdate
    from freegraph.graph import END, START, StateGraph, interrupt
    from freegraph.persistence import MemorySaver, SqliteSaver
except ImportError as exc:  # pragma: no cover - 环境未就绪路径
    print(f"[环境未就绪] 无法导入 freegraph：{exc}")
    raise SystemExit(2) from exc


class _State(TypedDict):
    x: int
    log: Annotated[list, operator.add]


_FAILURES: list[str] = []
_CHECKS = 0


def check(condition: Any, label: str) -> bool:
    global _CHECKS
    _CHECKS += 1
    if condition:
        print(f"[PASS] {label}")
        return True
    print(f"[FAIL] {label}")
    _FAILURES.append(label)
    return False


def _a(state: dict) -> dict:
    return {"log": ["a"], "x": 1}


def _b(state: dict) -> dict:
    return {"log": ["b"]}


def _c(state: dict) -> dict:
    return {"log": ["c"]}


def _linear() -> StateGraph:
    graph = StateGraph(_State)
    graph.add_node("a", _a)
    graph.add_node("b", _b)
    graph.add_node("c", _c)
    graph.add_edge(START, "a")
    graph.add_edge("a", "b")
    graph.add_edge("b", "c")
    graph.add_edge("c", END)
    return graph


def _ask(state: dict) -> dict:
    interrupt({"ask": "approve"})
    return {"log": ["answered"]}


def _interrupting() -> StateGraph:
    graph = StateGraph(_State)
    graph.add_node("a", _a)
    graph.add_node("ask", _ask)
    graph.add_edge(START, "a")
    graph.add_edge("a", "ask")
    graph.add_edge("ask", END)
    return graph


def _history(compiled, thread_id: str = "t") -> list:
    return list(compiled.get_state_history({"thread_id": thread_id}))


def _id(config: RunConfig) -> str:
    value = config.configurable["checkpoint_id"]
    assert isinstance(value, str)
    return value


def _run(graph: StateGraph, saver: Any, input: dict | None = None, thread_id: str = "t"):
    compiled = graph.compile(checkpointer=saver)
    compiled.invoke(input or {"log": []}, {"thread_id": thread_id})
    return compiled


def _projection(snapshot: Any) -> tuple[dict, tuple]:
    return dict(snapshot.values), tuple(snapshot.next)


def v1_l1_surface_and_failures() -> None:
    saver = MemorySaver()
    compiled = _run(_linear(), saver)
    fork = compiled.update_state({"thread_id": "t"}, {"x": 2}, as_node="a")
    check(isinstance(fork, RunConfig), "V1 update_state 返回 RunConfig")
    check(bool(fork.configurable["checkpoint_id"]), "V1 返回新 checkpoint_id")

    no_saver = _linear().compile()
    try:
        no_saver.update_state({"thread_id": "t"}, {"x": 1})
    except ValueError as exc:
        check("No checkpointer set" in str(exc), "V1 未挂 saver ⇒ ValueError")
    else:
        check(False, "V1 未挂 saver 未抛错")

    for call, exc_type, label in (
        (lambda: compiled.update_state({}, {"x": 1}), ValueError, "V1 缺 thread_id ⇒ ValueError"),
        (lambda: compiled.update_state("t", {"x": 1}), TypeError, "V1 裸 str config ⇒ TypeError"),
        (lambda: compiled.update_state({"thread_id": "t"}, None), TypeError, "V1 values=None ⇒ TypeError"),
        (
            lambda: compiled.update_state(
                {"thread_id": "t", "configurable": {"checkpoint_id": "9" * 32}},
                {"x": 1},
            ),
            ValueError,
            "V1 不存在 checkpoint_id ⇒ ValueError",
        ),
    ):
        try:
            call()
        except exc_type:
            check(True, label)
        except Exception as exc:  # noqa: BLE001
            check(False, f"{label}（实际 {type(exc).__name__}）")
        else:
            check(False, f"{label}（未抛错）")


def _saver_factories() -> list[tuple[str, Any]]:
    return [
        ("memory", lambda: MemorySaver()),
        (
            "sqlite",
            lambda: SqliteSaver(
                sqlite3.connect(":memory:", check_same_thread=False)
            ),
        ),
    ]


def v2_put_explicit_parent_dual_backend() -> None:
    for name, factory in _saver_factories():
        saver = factory()
        cfg = RunConfig(thread_id="p")
        first = saver.put(cfg, values={"n": 1}, metadata={"next": ()})
        second = saver.put(cfg, values={"n": 2}, metadata={"next": ()})
        branch = saver.put(
            RunConfig(
                thread_id="p",
                configurable={"checkpoint_id": _id(first)},
            ),
            values={"n": 3},
            metadata={"next": ()},
        )
        snapshot = saver.get_tuple(branch).snapshot
        check(snapshot.parent_config is not None and _id(snapshot.parent_config) == _id(first), f"V2 {name} 显式父链")
        check(_id(branch) > _id(second), f"V2 {name} 新 id = MAX+1")
        before = len(list(saver.list(cfg)))
        try:
            saver.put(
                RunConfig(
                    thread_id="p",
                    configurable={"checkpoint_id": "9" * 32},
                ),
                values={"n": 4},
                metadata={"next": ()},
            )
        except ValueError:
            check(len(list(saver.list(cfg))) == before, f"V2 {name} 不存在父 id ⇒ 原子失败")
        else:
            check(False, f"V2 {name} 不存在父 id 未抛错")


def v3_update_state_merge_and_history() -> None:
    saver = MemorySaver()
    compiled = _run(_linear(), saver)
    base = next(s for s in _history(compiled) if s.next == ("b",))
    before = _history(compiled)
    original = {_id(s.config): _projection(s) for s in before}

    fork = compiled.update_state(
        base.config, {"x": 99, "log": ["fork"]}, as_node="a"
    )
    branch = compiled.get_state(fork)
    check(branch is not None and branch.values["x"] == 99, "V3 覆盖型通道生效")
    check(branch is not None and branch.values["log"] == ["a", "fork"], "V3 归约型通道追加")
    check(branch is not None and _id(branch.parent_config) == _id(base.config), "V3 parent_config = 基准")
    check(_history(compiled)[1:] == before, "V3 原历史快照不变")
    check(
        all(
            _projection(compiled.get_state({"thread_id": "t", "configurable": {"checkpoint_id": key}}))
            == value
            for key, value in original.items()
        ),
        "V3 按 id 取回原快照逐项不变",
    )

    before_unknown = _history(compiled)
    try:
        compiled.update_state(base.config, {"nope": 1})
    except InvalidUpdateError:
        check(_history(compiled) == before_unknown, "V3 未知 key ⇒ InvalidUpdateError 且存储零变化")
    else:
        check(False, "V3 未知 key 未抛错")


def v4_replay_and_normal_terminal() -> None:
    compiled = _run(_linear(), MemorySaver())
    original = _history(compiled)
    originals = {_id(s.config): _projection(s) for s in original}

    for snapshot in original:
        if not snapshot.next:
            continue
        result = compiled.invoke(None, snapshot.config)
        check(result["log"] == ["a", "b", "c"], f"V4 从 {snapshot.next} 重放到一致终态")
    check(
        all(
            _projection(compiled.get_state({"thread_id": "t", "configurable": {"checkpoint_id": key}}))
            == value
            for key, value in originals.items()
        ),
        "V4 重放后原快照逐项不变",
    )

    final = _history(compiled)[0]
    before = len(_history(compiled))
    compiled.invoke(None, final.config)
    check(len(_history(compiled)) == before, "V4 正常终态重放 no-op（零新快照）")


def v5_anchor_and_fork_no_extra_anchor() -> None:
    compiled = _run(_linear(), MemorySaver())
    base = next(s for s in _history(compiled) if s.next == ("b",))
    before = _history(compiled)
    compiled.invoke(None, base.config)
    after = _history(compiled)
    check(len(after) - len(before) == 3, "V5 非 no-op replay = anchor + b + c")
    anchor = after[2]
    check(_id(anchor.parent_config) == _id(base.config), "V5 anchor parent = 基准")

    before_fork = _history(compiled)
    fork = compiled.update_state(base.config, {"x": 3}, as_node="a")
    compiled.invoke(None, fork)
    after_fork = _history(compiled)
    check(
        len(after_fork) - len(before_fork) == 3,
        "V5 update_state 分叉 + 执行 = 分支快照 + b + c（无额外 anchor）",
    )
    check(_id(after_fork[1].parent_config) == _id(fork), "V5 首条执行快照 parent = 分支快照")


def v6_static_and_dynamic_interrupts() -> None:
    saver = MemorySaver()
    static = _linear().compile(checkpointer=saver, interrupt_before=["b"])
    static.invoke({"log": []}, {"thread_id": "s"})
    paused = _history(static, "s")[0]
    check(paused.next == ("b",), "V6 静态挂起 next == ('b',)")
    check(saver.get_tuple(paused.config).scheduler["suspension_kind"] == "static_before", "V6 suspension_kind = static_before")
    result = static.invoke(None, paused.config)
    check(result["log"] == ["a", "b", "c"], "V6 静态快照 replay 保留 ack 并完成")

    static2 = _linear().compile(checkpointer=MemorySaver(), interrupt_before=["b"])
    static2.invoke({"log": []}, {"thread_id": "s2"})
    paused2 = _history(static2, "s2")[0]
    fork = static2.update_state(paused2.config, {"x": 9}, as_node="a")
    branch = static2.get_state(fork)
    check(
        branch is not None
        and branch.metadata["suspension_kind"] is None
        and branch.metadata["static_ack"] is None,
        "V6 update_state 新分支清空静态标记",
    )
    static2.invoke(None, fork)
    check(_history(static2, "s2")[0].next == ("b",), "V6 新分支后继再次命中静态断点")

    dsaver = MemorySaver()
    dynamic = _interrupting().compile(checkpointer=dsaver)
    dynamic.invoke({"log": []}, {"thread_id": "d"})
    pause = _history(dynamic, "d")[0]
    old_pending = dsaver.get_tuple(pause.config).pending_writes
    check(bool(old_pending), "V6 动态中断 pending 非空")
    replay = dynamic.invoke(None, pause.config)
    check("__interrupt__" in replay, "V6 动态中断 replay 再次暂停")
    check(dsaver.get_tuple(pause.config).pending_writes == old_pending, "V6 原 pending 零变化")
    resumed = dynamic.invoke(Command(resume="ok"), {"thread_id": "d"})
    check(resumed["log"] == ["a", "answered"], "V6 Command(resume) 恢复最新暂停点")
    check(dsaver.get_tuple(pause.config).pending_writes == old_pending, "V6 恢复后原 pending 仍不变")


def v7_context_and_capability_boundaries() -> None:
    saver = MemorySaver()
    compiled = _run(_linear(), saver)
    base = next(s for s in _history(compiled) if s.next == ("b",))
    fork = compiled.update_state(
        RunConfig(
            thread_id="t",
            context={"secret": 1},
            configurable={"checkpoint_id": _id(base.config)},
        ),
        {"x": 4},
    )
    snapshot = compiled.get_state(fork)
    check(snapshot is not None and snapshot.config.context is None, "V7 context 不进入新快照 config")
    check("secret" not in repr(snapshot.metadata), "V7 context 不进入 metadata")

    # ⚠️ 2026-12-11 analyze 轮修复（RED-Δ7 · 拆分而不删）：原断言为 `TypeError`
    # （2026-11-23 核心轮口径：`task_id` 参数不存在）——B2F1 增量（2026-12-04）起
    # 签名冻结 additive `task_id=` 关键字、运行期传非缺省值显式 `NotImplementedError`
    # （指向 owner B16F1 · spec FR-204），本段未同批更新 ⇒ analyze 轮实测发现既存红
    # （74 条断言失败 1 条）。本修复恢复「显式失败指向 owner」口径；
    # **B16F1 增量实现（tasks T072 / T076）后本段再翻转为真实行为断言**
    # （task_id 精确写入 + `_freegraph_task_writes` 归属标记 · spec T-3 冻结断言清单已含本段）。
    #
    # ⚠️ **2026-12-11 B16F1 增量实现（FR-027 · RED-Δ7 第二段翻转 · 拆分而不删）**：
    # 守卫已**替换**为真实行为——`task_id` = 不透明 `str` 归属键（上游同款 ·
    # 无存在性校验 · `main.py:1963-1969`）；断言翻转为「接受 + 归属标记」
    # （两段历史注记全保留：TypeError → NotImplementedError → 真实行为）。
    task_result = compiled.update_state(
        {"thread_id": "t"}, {}, as_node="a", task_id="task"
    )
    task_snapshot = compiled.get_state(task_result)
    check(task_snapshot is not None, "V7 task_id 真实行为返回新快照")
    check(
        task_snapshot is not None
        and task_snapshot.metadata.get("_freegraph_task_writes")
        == (("a", "task"),),
        "V7 task_id 归属标记 _freegraph_task_writes == ((a, task),)",
    )
    for name in ("get_state_tree", "get_branches", "aupdate_state"):
        check(not hasattr(compiled, name), f"V7 不提供 {name}")


def v8_dual_backend_consistency() -> None:
    def sequence(saver: Any) -> list[tuple]:
        graph = _linear()
        compiled = graph.compile(checkpointer=saver)
        compiled.invoke({"log": []}, {"thread_id": "d"})
        base = next(s for s in _history(compiled, "d") if s.next == ("b",))
        fork = compiled.update_state(base.config, {"log": ["fork"]}, as_node="a")
        compiled.invoke(None, fork)
        return [
            (
                _projection(snapshot),
                None
                if snapshot.parent_config is None
                else _id(snapshot.parent_config),
            )
            for snapshot in _history(compiled, "d")
        ]

    memory = sequence(MemorySaver())
    sqlite = sequence(
        SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))
    )
    check(memory == sqlite, "V8 MemorySaver ↔ SqliteSaver 8 字段 / 父链 / 历史顺序一致")


def v9_zero_env_egress_arch() -> None:
    runtime = REPO_ROOT / "src" / "freegraph" / "runtime"
    persistence = REPO_ROOT / "src" / "freegraph" / "persistence"
    for path in (
        runtime / "_time_travel.py",
        runtime / "superstep.py",
        runtime / "_stream_checkpoint.py",
        persistence / "memory.py",
        persistence / "sqlite.py",
    ):
        source = path.read_text(encoding="utf-8")
        for token in ("os.environ", "getenv", "urlopen", "requests", "socket"):
            check(token not in source, f"V9 {path.name} 不含 {token}")
    travel = (runtime / "_time_travel.py").read_text(encoding="utf-8")
    for token in ("freegraph.persistence", "freegraph.graph", "freegraph._stategraph", "langchain", "langgraph", "langsmith"):
        check(
            f"import {token}" not in travel and f"from {token}" not in travel,
            f"V9 _time_travel.py 不 import {token}",
        )
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    check("dependencies = []" in pyproject, "V9 dependencies 仍为空集")


def v10_task_id_and_bulk() -> None:
    """SC-019 / SC-020（2026-12-11 增量 · FR-027 / FR-028 · Q2=A）。"""
    saver = MemorySaver()
    compiled = _run(_linear(), saver)
    cfg = {"thread_id": "t"}

    # task_id 归属标记 + 缺省路径无标记（SC-019 · IS-Δ1）
    result = compiled.update_state(cfg, {"x": 9}, as_node="a", task_id="T-1")
    snapshot = compiled.get_state(result)
    check(
        snapshot is not None
        and snapshot.metadata.get("_freegraph_task_writes") == (("a", "T-1"),),
        "V10 task_id 归属标记 ((a, T-1))",
    )
    plain = compiled.update_state(cfg, {"x": 8}, as_node="a")
    plain_snapshot = compiled.get_state(plain)
    check(
        plain_snapshot is not None
        and "_freegraph_task_writes" not in plain_snapshot.metadata,
        "V10 缺省路径无归属标记（零回归）",
    )

    # 类型校验（D-169 · STRICTER · X-05 同源）+ 合法 str 无对应任务静默
    try:
        compiled.update_state(cfg, {"x": 1}, as_node="a", task_id=123)  # type: ignore[arg-type]
    except TypeError:
        check(True, "V10 task_id 非 str ⇒ TypeError")
    else:
        check(False, "V10 task_id 非 str 未抛 TypeError")
    silent = compiled.update_state(cfg, {"x": 7}, as_node="a", task_id="no-such-task")
    check(
        compiled.get_state(silent) is not None,
        "V10 合法 str 无对应任务静默（上游同款）",
    )

    # bulk 委托同款（SC-020 · IS-Δ2 · 上游 main.py:2526）
    saver2 = MemorySaver()
    single = _run(_linear(), saver2, thread_id="t-single")
    bulked = _run(_linear(), saver2, thread_id="t-bulk")
    r1 = single.update_state({"thread_id": "t-single"}, {"log": ["Z"]}, as_node="a")
    r2 = bulked.bulk_update_state(
        {"thread_id": "t-bulk"}, [[StateUpdate({"log": ["Z"]}, "a")]]
    )
    s1 = single.get_state(r1)
    s2 = bulked.get_state(r2)
    check(
        s1 is not None and s2 is not None and _projection(s1) == _projection(s2),
        "V10 update_state ≡ bulk[[StateUpdate]] 委托同款",
    )

    # 顺序链（SC-020）：N superstep ⇒ N 新快照 · 值按序累积
    history_before = len(_history(compiled))
    chain = compiled.bulk_update_state(
        cfg,
        [
            [StateUpdate({"log": ["S1"]}, "a")],
            [StateUpdate({"log": ["S2"]}, "b")],
        ],
    )
    snap = compiled.get_state(chain)
    log = list(snap.values["log"]) if snap is not None else []
    check(
        snap is not None and len(_history(compiled)) == history_before + 2,
        "V10 N superstep ⇒ N 新快照",
    )
    check(
        "S1" in log and "S2" in log and log.index("S1") < log.index("S2"),
        "V10 值按序累积（顺序链）",
    )

    # 静态预校验零写入（IS-Δ3）
    hist = len(_history(compiled))
    try:
        compiled.bulk_update_state(
            cfg,
            [
                [StateUpdate({"log": ["ok"]}, "a")],
                [StateUpdate({"missing": 1}, "b")],
            ],
        )
    except InvalidUpdateError:
        check(
            len(_history(compiled)) == hist,
            "V10 静态失败零写入（IS-Δ3 整批预校验）",
        )
    else:
        check(False, "V10 未知 key 未抛 InvalidUpdateError")


def v11_none_end_and_fresh() -> None:
    """SC-021 / SC-022（2026-12-11 增量 · FR-030 / FR-031 · Q3=A）。"""
    saver = MemorySaver()
    compiled = _run(_linear(), saver)
    cfg = {"thread_id": "t"}
    base = compiled.get_state(cfg)

    # None+END 清空任务（SC-021）
    hist_before = len(_history(compiled))
    result = compiled.update_state(cfg, None, as_node=END)
    snap = compiled.get_state(result)
    check(snap is not None and snap.next == (), "V11 None+END ⇒ next == ()")
    check(
        snap is not None and base is not None and snap.values == base.values,
        "V11 None+END 值透传（无值写入）",
    )
    check(
        len(_history(compiled)) == hist_before + 1,
        "V11 只追加不回滚",
    )

    # None 无 END ⇒ TypeError（既有信号保留）
    try:
        compiled.update_state(cfg, None)
    except TypeError:
        check(True, "V11 None 无 END ⇒ TypeError（既有信号保留）")
    else:
        check(False, "V11 None 无 END 未抛 TypeError")

    # 多条含 None+END ⇒ InvalidUpdateError（上游 :1673-1676 同款）
    try:
        compiled.bulk_update_state(
            cfg,
            [[StateUpdate(None, END), StateUpdate({"log": ["x"]}, "b")]],
        )
    except InvalidUpdateError:
        check(True, "V11 多条含 None+END ⇒ InvalidUpdateError")
    else:
        check(False, "V11 多条 None+END 未抛 InvalidUpdateError")

    # fresh-thread 初始化（SC-022 · FR-004 行 3 判据翻转 T-3）
    fresh = _linear().compile(checkpointer=MemorySaver())
    f_result = fresh.update_state({"thread_id": "fresh"}, {"x": 5})
    f_snap = fresh.get_state(f_result)
    check(
        f_snap is not None and f_snap.next == ("a",),
        "V11 fresh ⇒ 入口点归属（next = 入口）",
    )
    out = fresh.invoke(None, f_result)
    other = _linear().compile(checkpointer=MemorySaver())
    out2 = other.invoke({"x": 5}, {"thread_id": "fresh2"})
    check(out == out2, "V11 fresh 续跑终态与全新会话一致")

    # 单节点兜底优先（F2 补钉）
    single_graph = StateGraph(_State)
    single_graph.add_node("only", _a)
    single_graph.add_edge(START, "only")
    single_graph.add_edge("only", END)
    single = single_graph.compile(checkpointer=MemorySaver())
    s_result = single.update_state({"thread_id": "s-fresh"}, {"x": 1})
    s_snap = single.get_state(s_result)
    check(
        s_snap is not None and s_snap.next == (),
        "V11 单节点图 fresh ⇒ 单节点兜底（next = 后继 = ()）",
    )


def v12_run_id_l2() -> None:
    """SC-023（2026-12-11 增量 · FR-032 · 裁定 13 · X-07 · Q5=A）。"""
    captured: list = []

    def node(state: dict, runtime=None) -> dict:
        if runtime is not None:
            captured.append(runtime.execution_info)
        return {"log": ["a"], "x": 1}

    graph = StateGraph(_State)
    graph.add_node("a", node)
    graph.add_edge(START, "a")
    graph.add_edge("a", END)

    saver = MemorySaver()
    compiled = graph.compile(checkpointer=saver)
    events = list(
        compiled.stream(
            {"log": [], "x": 0},
            {"thread_id": "t-del"},
            stream_mode=("values", "checkpoints"),
        )
    )
    env_ids = {e["run_id"] for e in events}
    check(len(env_ids) == 1, "V12 信封 run_id 唯一")
    run_id = env_ids.pop() if env_ids else None
    check(isinstance(run_id, str) and bool(run_id), "V12 run_id 非空 str")
    check(
        bool(captured) and captured[-1].run_id == run_id,
        "V12 ExecutionInfo.run_id 与信封同值（IS-Δ5）",
    )
    snap = compiled.get_state({"thread_id": "t-del"})
    check(
        snap is not None and snap.metadata.get("run_id") == run_id,
        "V12 快照 metadata 同值（写侧单点 _metadata）",
    )

    # 无 run 上下文 ⇒ 键在值 None（R-Δ2 · 写入率 100% = 键存在率）
    direct = compiled.update_state({"thread_id": "t-direct"}, {"x": 1})
    d_snap = compiled.get_state(direct)
    check(
        d_snap is not None
        and "run_id" in d_snap.metadata
        and d_snap.metadata["run_id"] is None,
        "V12 无上下文 ⇒ 键在值 None",
    )

    # delete_for_runs 真实数据（IS-Δ7 · 非手工构造 metadata）
    compiled2 = graph.compile(checkpointer=saver)
    list(
        compiled2.stream(
            {"log": [], "x": 0},
            {"thread_id": "t-keep"},
            stream_mode=("values", "checkpoints"),
        )
    )
    saver.delete_for_runs([run_id])  # type: ignore[arg-type]
    check(
        list(saver.list(RunConfig(thread_id="t-del"))) == [],
        "V12 delete_for_runs 真实数据命中删除",
    )
    check(
        len(list(saver.list(RunConfig(thread_id="t-keep")))) >= 1,
        "V12 他 run 零影响",
    )

    # RunConfig.run_id 注入零生效（IS-Δ6 · X-07 · B2F1 D11 承继）
    captured.clear()
    events2 = list(
        compiled2.stream(
            {"log": [], "x": 0},
            RunConfig(thread_id="t-inject", run_id="injected"),
            stream_mode=("values", "checkpoints"),
        )
    )
    ids2 = {e["run_id"] for e in events2}
    check(
        len(ids2) == 1 and "injected" not in ids2,
        "V12 注入 run_id 零生效（信封仍自生成）",
    )


def main() -> int:
    print("══ B16F1 · update_state + 时间旅行回放 · 一键验收 ══")
    for case in (
        v1_l1_surface_and_failures,
        v2_put_explicit_parent_dual_backend,
        v3_update_state_merge_and_history,
        v4_replay_and_normal_terminal,
        v5_anchor_and_fork_no_extra_anchor,
        v6_static_and_dynamic_interrupts,
        v7_context_and_capability_boundaries,
        v8_dual_backend_consistency,
        v9_zero_env_egress_arch,
        v10_task_id_and_bulk,
        v11_none_end_and_fresh,
        v12_run_id_l2,
    ):
        try:
            case()
        except Exception as exc:  # noqa: BLE001 - 单组失败不中断其余组
            check(False, f"{case.__name__} 未抛异常即完成：{type(exc).__name__}: {exc}")

    print(f"\n共 {_CHECKS} 条断言 · 失败 {len(_FAILURES)} 条")
    if _FAILURES:
        for label in _FAILURES:
            print(f"  - {label}")
        print("B16F1 acceptance: FAIL")
        return 1
    print("B16F1 acceptance: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
