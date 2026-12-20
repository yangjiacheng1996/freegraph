#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B15F1 · 一键验收脚本（``SqliteSaver`` + ``get_state`` / ``get_state_history``）。

一条命令跑完本 feature 的机械验收：

    .venv/bin/python harness/verification/B15F1/acceptance.py

覆盖：协议 / 导出面 / CRUD / 列表 / 删除 / 版本 / 生命周期 / 跨实例与跨进程持久化 /
``get_state`` 8 字段 / pending 合并口径 / next-tasks / 动态与静态挂起 / 历史倒序与
按 id 相等 / ``checkpoints`` 流式事件 / 并发 / 零 env 零出站 /
**2026-12-08 增量：十三法真实现抽样（SC-101…SC-112 · V13 组）** /
**2026-12-20 增量：通用 duck-typed 序列化抽样（SC-113…SC-121 · V14 组）**。

**只依赖标准库 + ``freegraph`` 本身**；退出码 ``0`` = PASS · ``1`` = FAIL ·
``2`` = 环境未就绪。
"""

from __future__ import annotations

import operator
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Annotated, Any, TypedDict

REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPO_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

try:
    from freegraph.contracts import Checkpointer, RunConfig, StateSnapshot
    from freegraph.graph import END, START, StateGraph, interrupt
    from freegraph.persistence import SqliteSaver
except ImportError as exc:  # pragma: no cover - 环境未就绪路径
    print(f"[环境未就绪] 无法导入 freegraph：{exc}")
    raise SystemExit(2) from exc


class _State(TypedDict):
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


def _linear() -> StateGraph:
    builder = StateGraph(_State)
    builder.add_node("a", lambda state: {"log": ["a"]})
    builder.add_node("b", lambda state: {"log": ["b"]})
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder


def _interrupting() -> StateGraph:
    def ask(state: dict) -> dict:
        interrupt({"ask": "approve"})
        return {"log": ["asked"]}

    builder = StateGraph(_State)
    builder.add_node("ask", ask)
    builder.add_edge(START, "ask")
    builder.add_edge("ask", END)
    return builder


def _meta(next_nodes: tuple[str, ...] = ()) -> dict[str, Any]:
    return {"next": next_nodes, "interrupts": (), "tasks": (), "scheduler": {"fanout": {}}}


def v1_protocol_and_exports() -> None:
    import freegraph.graph as facade
    import freegraph.persistence as persistence

    saver = SqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))
    check(isinstance(saver, Checkpointer), "V1 SqliteSaver 满足 Checkpointer 协议")
    # ⚠️ 2026-12-08 增量（T093 · RED-22′ 同批扩检 · 承接义务 ②）：8 → **13** 方法
    # （``config_specs`` 是 property ⇒ 类级存在性 + 值检查，不进 callable 循环）
    for name in (
        "get_tuple",
        "list",
        "put",
        "put_writes",
        "delete_thread",
        "delete_for_runs",
        "copy_thread",
        "get_next_version",
        "get",
        "prune",
        "get_delta_channel_history",
        "with_allowlist",
    ):
        check(callable(getattr(saver, name)), f"V1 方法存在：{name}")
    check(hasattr(type(saver), "config_specs"), "V1 方法存在：config_specs（property）")
    check(saver.config_specs == [], "V1 config_specs == []（上游缺省同构）")
    check("SqliteSaver" in persistence.__all__, "V1 persistence.__all__ 含 SqliteSaver")
    # ⚠️ 2026-12-13 B31F1 增量基线更新（拆分而不删 · 加性）：原「四符号零变更」
    # 判据保留为子集 —— B31F1 追加 InMemoryStore + SqliteStore（裁决 B 增量 ·
    # store 与 checkpointer 正交 · Q1 导入面）⇒ 判据升级为「原四符号逐字保持 +
    # 新增两符号」六符号精确集合（强度不弱于原断言）。
    # ⚠️ 2026-12-20 B15F1 增量基线更新（RED-28 · 拆分而不删 · 加性）：六符号旧断言
    # 已漂移（B30F1 追加 AsyncSqliteSaver / AsyncSqliteStore 后未同批刷新 · RED-22′
    # 同款腐烂再发）⇒ 刷新为**九符号**精确集合（现状八符号逐字保留 + TypeCodec ·
    # X-11 · 发起者 2026-12-20 追认 · 只增不删纪律不变）。V14 组（SC-113…SC-121）
    # 见下方 ``v14_duck_typed_serde``（实现轮 T117 新增）。
    check(
        persistence.__all__
        == [
            "MemorySaver",
            "InMemorySaver",
            "CheckpointTuple",
            "SqliteSaver",
            "InMemoryStore",
            "SqliteStore",
            "AsyncSqliteSaver",
            "AsyncSqliteStore",
            "TypeCodec",
        ],
        "V1 persistence.__all__（现状八符号逐字保留 + TypeCodec · 九符号精确集合 · X-11）",
    )
    check(not hasattr(facade, "SqliteSaver"), "V1 门面不转出 SqliteSaver（G18）")


def v2_crud_list_delete_version() -> None:
    saver = SqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))
    cfg = RunConfig(thread_id="v2")
    c1 = saver.put(cfg, values={"n": 1}, metadata=_meta(("a",)))
    c2 = saver.put(cfg, values={"n": 2}, metadata=_meta())
    check(c1.configurable["checkpoint_id"] == f"{1:032d}", "V2 首个 id == 1")
    check(c2.configurable["checkpoint_id"] == f"{2:032d}", "V2 第二个 id == 2")
    latest = saver.get_tuple(cfg)
    check(latest is not None and latest.snapshot.values == {"n": 2}, "V2 get_tuple 取最新")
    check(
        latest is not None
        and latest.snapshot.parent_config is not None
        and latest.snapshot.parent_config.configurable["checkpoint_id"] == f"{1:032d}",
        "V2 parent_config 指向上一快照",
    )
    ids = [item.snapshot.config.configurable["checkpoint_id"] for item in saver.list(cfg)]
    check(ids == sorted(ids, reverse=True), "V2 list 按 checkpoint_id 倒序")
    check(len(list(saver.list(cfg, limit=1))) == 1, "V2 limit 生效")
    check(list(saver.list(cfg, limit=0)) == [], "V2 limit<=0 ⇒ 空")
    check(saver.get_next_version(4) == 5, "V2 get_next_version int+1")
    saver.delete_thread("v2")
    saver.delete_thread("v2")
    check(saver.get_tuple(cfg) is None, "V2 delete_thread 幂等且清空")


def v3_persistence_across_instances(tmpdir: str) -> None:
    path = str(Path(tmpdir) / "accept.db")
    with SqliteSaver.from_conn_string(path) as saver:
        saver.put(RunConfig(thread_id="v3"), values={"n": 7}, metadata=_meta())
    with SqliteSaver.from_conn_string(path) as saver:
        stored = saver.get_tuple(RunConfig(thread_id="v3"))
        check(stored is not None and stored.snapshot.values == {"n": 7}, "V3 跨实例取回旧快照")


def v4_cross_process(tmpdir: str) -> None:
    path = str(Path(tmpdir) / "cross.db")
    with SqliteSaver.from_conn_string(path) as saver:
        saver.put(RunConfig(thread_id="v4"), values={"n": 9}, metadata=_meta())
    script = (
        "from freegraph.contracts import RunConfig\n"
        "from freegraph.persistence import SqliteSaver\n"
        f"with SqliteSaver.from_conn_string({path!r}) as s:\n"
        "    t = s.get_tuple(RunConfig(thread_id='v4'))\n"
        "    print(t.snapshot.values['n'])\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=False
    )
    check(
        completed.returncode == 0 and completed.stdout.strip().endswith("9"),
        "V4 新 Python 子进程取回旧快照（退出码 0）",
    )


def v5_get_state_fields_and_next_tasks() -> None:
    saver = SqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))
    compiled = _linear().compile(checkpointer=saver)
    compiled.invoke({"log": []}, {"thread_id": "v5"})
    snapshot = compiled.get_state({"thread_id": "v5"})
    check(isinstance(snapshot, StateSnapshot), "V5 get_state 返回 StateSnapshot")
    check(snapshot is not None and snapshot.values == {"log": ["a", "b"]}, "V5 values 正确")
    check(snapshot is not None and snapshot.next == (), "V5 收敛 next == ()")
    check(snapshot is not None and snapshot.tasks == (), "V5 收敛 tasks == ()（next-tasks）")
    check(snapshot is not None and snapshot.config.context is None, "V5 config.context is None")
    check(snapshot is not None and bool(snapshot.config.configurable["checkpoint_id"]), "V5 checkpoint_id 非空")


def v6_config_failures() -> None:
    saver = SqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))
    compiled = _linear().compile(checkpointer=saver)
    compiled.invoke({"log": []}, {"thread_id": "v6"})
    for call, exc_type, label in (
        (lambda: compiled.get_state(None), ValueError, "V6 None ⇒ ValueError（缺 thread_id）"),
        (lambda: compiled.get_state({}), ValueError, "V6 缺 thread_id ⇒ ValueError"),
        (lambda: compiled.get_state("t"), TypeError, "V6 裸 str ⇒ TypeError"),
    ):
        try:
            call()
        except exc_type:
            check(True, label)
        except Exception as exc:  # noqa: BLE001
            check(False, f"{label}（实际 {type(exc).__name__}）")
        else:
            check(False, f"{label}（未抛错）")
    # 2026-12-20 漂移修正（归 B27F1 口径 · 拆分而不删）：非空 `checkpoint_ns` **不再是
    # 失败用例** —— B27F1 子图 `ns` 载体落地后已退役「非空 ns ⇒ ValueError」守卫
    # （见 `tests/runtime/test_b27f1_ns.py` §④ · T008 退役 · 非空 ns 不再 ValueError）；
    # ns 现为合法查询维度，`get_state` 对不存在的 ns 返回 `None`（X-01「查不到返回空值 ·
    # MUST NOT 抛异常」）。旧断言「非空 ns ⇒ ValueError」为 B27F1 前口径，此处更新为现行
    # 行为（发起者 2026-12-20 授权处理该漂移）。
    ns_state = compiled.get_state(
        {"thread_id": "v6", "configurable": {"checkpoint_ns": "sub"}}
    )
    check(
        ns_state is None,
        "V6 非空 checkpoint_ns ⇒ None（B27F1 ns 合法维度 · 守卫已退役 · X-01 查不到返回空值）",
    )
    no_saver = _linear().compile()
    try:
        no_saver.get_state({"thread_id": "v6"})
    except ValueError as exc:
        check("No checkpointer set" in str(exc), "V6 未挂 saver ⇒ ValueError（No checkpointer set）")
    except Exception as exc:  # noqa: BLE001
        check(False, f"V6 未挂 saver 抛错类型不对：{type(exc).__name__}")
    else:
        check(False, "V6 未挂 saver 未抛错")


def v7_pending_merge() -> None:
    saver = SqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))
    compiled = _linear().compile(checkpointer=saver, interrupt_before=["b"])
    compiled.invoke({"log": []}, {"thread_id": "v7"})
    latest = saver.get_tuple(RunConfig(thread_id="v7"))
    assert latest is not None
    latest_id = latest.snapshot.config.configurable["checkpoint_id"]
    write_cfg = RunConfig(thread_id="v7", configurable={"checkpoint_id": latest_id})
    saver.put_writes(write_cfg, writes=[("log", ["pending-b"])], task_id="b")
    saver.put_writes(write_cfg, writes=[("log", ["pending-a"]), ("__error__", "ignored")], task_id="a")
    merged = compiled.get_state({"thread_id": "v7"})
    check(
        merged is not None and merged.values["log"] == ["a", "pending-b"],
        "V7 无 id ⇒ 仅合并 next 中任务（b）的 pending",
    )
    by_id = compiled.get_state(
        {"thread_id": "v7", "configurable": {"checkpoint_id": latest_id}}
    )
    check(by_id is not None and by_id.values["log"] == ["a"], "V7 有 id ⇒ 不合并")
    history_first = list(compiled.get_state_history({"thread_id": "v7"}))[0]
    check(history_first.values["log"] == ["a"], "V7 历史 ⇒ 不合并")


def v8_dynamic_and_static_interrupts() -> None:
    saver = SqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))
    compiled = _interrupting().compile(checkpointer=saver)
    result = compiled.invoke({"log": []}, {"thread_id": "v8d"})
    expected = tuple(result["__interrupt__"])
    snapshot = compiled.get_state({"thread_id": "v8d"})
    check(snapshot is not None and snapshot.interrupts == expected, "V8 动态中断：interrupts 与 __interrupt__ 一致")
    check(
        snapshot is not None
        and len(snapshot.tasks) == 1
        and snapshot.tasks[0].name == "ask"
        and snapshot.tasks[0].interrupts == expected,
        "V8 动态中断：tasks 为 next-tasks 且带 interrupts",
    )

    saver2 = SqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))
    static = _linear().compile(checkpointer=saver2, interrupt_before=["b"])
    static.invoke({"log": []}, {"thread_id": "v8s"})
    st = static.get_state({"thread_id": "v8s"})
    check(st is not None and st.next == ("b",), "V8 静态挂起：next 指向待执行节点")
    check(st is not None and st.interrupts == (), "V8 静态挂起：interrupts == ()")
    check(
        st is not None and len(st.tasks) == 1 and st.tasks[0].id == "b" and st.tasks[0].interrupts == (),
        "V8 静态挂起：tasks 为 next-tasks 且 interrupts == ()",
    )


def v9_history() -> None:
    saver = SqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))
    compiled = _linear().compile(checkpointer=saver)
    compiled.invoke({"log": []}, {"thread_id": "v9"})
    history = list(compiled.get_state_history({"thread_id": "v9"}))
    check(len(history) == len(list(saver.list(RunConfig(thread_id="v9")))), "V9 历史数量 == saver.list")
    ids = [item.config.configurable["checkpoint_id"] for item in history]
    check(ids == sorted(ids, reverse=True), "V9 历史 checkpoint_id 严格递减")
    first = history[0]
    by_id = compiled.get_state(
        {"thread_id": "v9", "configurable": {"checkpoint_id": first.config.configurable["checkpoint_id"]}}
    )
    check(by_id is not None and by_id.values == first.values and by_id.tasks == first.tasks, "V9 get_state(id) 与历史同 id 逐字段相等")


def v10_stream_checkpoints() -> None:
    saver = SqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))
    compiled = _linear().compile(checkpointer=saver)
    events = list(compiled.stream({"log": []}, {"thread_id": "v10"}, stream_mode="checkpoints"))
    check(events != [], "V10 checkpoints 事件非空")
    check(
        all(set(event) == {"stream_mode", "payload", "run_id", "thread_id"} for event in events),
        "V10 事件四键齐全",
    )
    check(all(isinstance(event["payload"], StateSnapshot) for event in events), "V10 payload 是 StateSnapshot")
    check(len(events) == len(list(saver.list(RunConfig(thread_id="v10")))), "V10 事件数 == 成功 put 次数")
    no_saver = _linear().compile()
    check(list(no_saver.stream({"log": []}, {"thread_id": "v10"}, stream_mode="checkpoints")) == [], "V10 无 saver ⇒ 0 条")


def v11_concurrency() -> None:
    saver = SqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))
    errors: list[BaseException] = []

    def worker(worker_id: int) -> None:
        try:
            for index in range(4):
                saver.put(
                    RunConfig(thread_id="v11"),
                    values={"w": worker_id, "i": index},
                    metadata=_meta(),
                )
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(worker_id,)) for worker_id in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    ids = [
        item.snapshot.config.configurable["checkpoint_id"]
        for item in saver.list(RunConfig(thread_id="v11"))
    ]
    check(not errors, "V11 并发无异常")
    check(len(ids) == 32 and len(set(ids)) == 32, "V11 并发 checkpoint id 唯一")
    check(not any("database is locked" in str(exc) for exc in errors), "V11 无 database is locked 泄漏")


def v12_zero_env_zero_egress() -> None:
    persistence = REPO_ROOT / "src" / "freegraph" / "persistence"
    for name in ("sqlite.py", "_json.py"):
        source = (persistence / name).read_text(encoding="utf-8")
        for token in ("os.environ", "getenv", "urlopen", "requests", "socket"):
            check(token not in source, f"V12 {name} 不含 {token}")


def v13_increment_thirteen_methods() -> None:
    """2026-12-08 增量（T093 · SC-101…SC-112 抽样断言）。"""
    import dataclasses
    import sqlite3

    from freegraph.contracts._delta import _DeltaSnapshot

    persistence_dir = REPO_ROOT / "src" / "freegraph" / "persistence"

    # SC-101：源码文本零 stub + MemorySaver 零改动守卫（H-8）
    for name in ("sqlite.py", "_json.py", "memory.py"):
        source = (persistence_dir / name).read_text(encoding="utf-8")
        check("NotImplementedError" not in source, f"V13 {name} 源码零 NotImplementedError")

    def _mk() -> SqliteSaver:
        return SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))

    saver = _mk()
    cfg = RunConfig(thread_id="v13")

    # SC-102：get 委托 + delete_for_runs 能力面（手工 metadata · L-2）
    check(saver.get(RunConfig(thread_id="nope")) is None, "V13 get 未命中 ⇒ None")
    c1 = saver.put(cfg, values={"n": 1}, metadata={"run_id": "r1"})
    c2 = saver.put(cfg, values={"n": 2}, metadata={"run_id": "r2"})
    snap = saver.get(c1)
    check(snap is not None and snap.values == {"n": 1}, "V13 get 命中 ⇒ snapshot")
    check(saver.delete_for_runs(["r1"]) is None, "V13 delete_for_runs 幂等不抛")
    left = [t.snapshot.metadata.get("run_id") for t in saver.list(cfg)]
    check(left == ["r2"], "V13 delete_for_runs 只删命中 run")

    # SC-103：copy_thread 完整链 + 同线程无操作 + 计数器独立
    saver.copy_thread("v13", "v13-dst")
    check(len(list(saver.list(RunConfig(thread_id="v13-dst")))) == 1, "V13 copy_thread 复制快照")
    before = len(list(saver.list(cfg)))
    check(saver.copy_thread("v13", "v13") is None, "V13 copy_thread 同线程无操作")
    check(len(list(saver.list(cfg))) == before, "V13 同线程行数不变")
    new_cfg = saver.put(RunConfig(thread_id="v13-dst"), values={"n": 9}, metadata={})
    check(saver.get(new_cfg).values == {"n": 9}, "V13 目标线程可续写（计数器独立）")

    # SC-104：prune 两策略 + 键缺席跳过 + 非法 strategy
    s2 = _mk()
    for i in (1, 2, 3):
        s2.put(
            RunConfig(thread_id="p"),
            values={"n": i},
            metadata={"scheduler": {"delta_channels": []}},
        )
    s2.prune(["p"], strategy="keep_latest")
    check(len(list(s2.list(RunConfig(thread_id="p")))) == 1, "V13 prune keep_latest 只留最新")
    s2.put(RunConfig(thread_id="q"), values={"n": 1}, metadata={})
    s2.put(RunConfig(thread_id="q"), values={"n": 2}, metadata={})
    s2.prune(["q"], strategy="delete")
    check(len(list(s2.list(RunConfig(thread_id="q")))) == 2, "V13 prune 键缺席 ⇒ 整体跳过")
    try:
        s2.prune(["p"], strategy="bogus")
        check(False, "V13 非法 strategy ⇒ ValueError")
    except ValueError:
        check(True, "V13 非法 strategy ⇒ ValueError")

    # SC-105：get_delta_channel_history 形状（L-1 · seed 恒缺省）
    history = s2.get_delta_channel_history(
        config=RunConfig(thread_id="p", configurable={"checkpoint_id": "0" * 32}), channels=()
    )
    check(history == {}, "V13 delta history 空 channels ⇒ {}")
    tup = next(iter(s2.list(RunConfig(thread_id="p"))))
    h = s2.get_delta_channel_history(config=tup.snapshot.config, channels=("ch",))
    check("seed" not in h.get("ch", {"writes": []}), "V13 seed 缺省不出现键（L-1）")

    # SC-106 / SC-107：门禁 + _DeltaSnapshot 判别键往返
    check(saver.with_allowlist(()) is saver, "V13 with_allowlist([]) ⇒ self")
    clone = saver.with_allowlist([("freegraph.contracts._delta._DeltaSnapshot",)])
    check(clone is not saver and clone.conn is saver.conn, "V13 浅克隆（conn 共享）")
    payload = _DeltaSnapshot(value={"k": [1, 2]})
    gc = clone.put(cfg, values={"d": payload}, metadata={})
    back = clone.get_tuple(gc).snapshot.values["d"]
    check(back == payload and isinstance(back, _DeltaSnapshot), "V13 清单内往返相等")
    rows_before = _row_count(saver)
    try:
        saver.put(cfg, values={"d": _DeltaSnapshot(value=1)}, metadata={})
        check(False, "V13 清单外 ⇒ TypeError")
    except TypeError:
        check(_row_count(saver) == rows_before, "V13 清单外显式失败 + 零写入")

    # SC-108：finished 二元组 JSON 往返（tuple/list 归一口径）
    pair_cfg = saver.put(cfg, values={"pair": ("v", True)}, metadata={})
    pair_back = saver.get(pair_cfg).values["pair"]
    check(pair_back == ["v", True], "V13 finished 二元组往返（tuple ⇒ list 归一）")

    # SC-109：事务失败注入零残留（commit 失败 ⇒ rollback）
    s3 = _mk()
    s3.put(RunConfig(thread_id="src"), values={"n": 1}, metadata={})
    failing = SqliteSaver(_FailingCommit(s3.conn))
    try:
        failing.copy_thread("src", "dst")
        check(False, "V13 事务失败应抛")
    except Exception:
        cursor = s3.conn.cursor()
        try:
            count = cursor.execute(
                "SELECT COUNT(*) FROM checkpoints WHERE thread_id='dst'"
            ).fetchone()[0]
        finally:
            cursor.close()
        check(count == 0, "V13 事务失败回滚零残留")

    # SC-111：上游 sqlite saver 保持未安装（缺组件不 pip）
    try:
        from importlib.metadata import version

        version("langgraph-checkpoint-sqlite")
        check(False, "V13 上游 sqlite saver 未安装")
    except Exception:
        check(True, "V13 上游 sqlite saver 未安装")


class _FailingCommit:
    """commit() 抛 ⇒ 验证事务回滚（SC-109 抽样）。"""

    def __init__(self, conn: Any) -> None:
        self._conn = conn

    def __getattr__(self, name: str) -> Any:
        return getattr(self._conn, name)

    def commit(self) -> None:
        raise __import__("sqlite3").OperationalError("injected commit failure")


def _row_count(saver: SqliteSaver) -> int:
    cursor = saver.conn.cursor()
    try:
        return int(cursor.execute("SELECT COUNT(*) FROM checkpoints").fetchone()[0])
    finally:
        cursor.close()


def v14_duck_typed_serde() -> None:
    """2026-12-20 增量（T117 · SC-113…SC-121 抽样断言 · 通用 duck-typed 序列化）。"""
    import asyncio

    from freegraph.persistence import TypeCodec

    class Money:
        def __init__(self, cents: int = 0) -> None:
            self.cents = cents

        def to_jsonable(self) -> dict:
            return {"cents": self.cents}

        @classmethod
        def from_jsonable(cls, data: dict) -> "Money":
            return cls(data["cents"])

        def __eq__(self, other: object) -> bool:
            return isinstance(other, Money) and other.cents == self.cents

    def _mk() -> SqliteSaver:
        return SqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))

    # SC-118：with_registered_types 语义（空 ⇒ self · 非空 ⇒ 浅克隆 · 原实例不变）
    s = _mk()
    check(s.with_registered_types(()) is s, "V14 with_registered_types(()) ⇒ self")
    clone = s.with_registered_types([TypeCodec(Money)])
    check(clone is not s and clone.conn is s.conn, "V14 非空 ⇒ 浅克隆（conn 共享）")
    check(s._registered_types == (), "V14 原实例登记表不变")
    # SC-121：__all__ 九符号 + 门面恒 11（G18）
    import freegraph.graph as facade
    import freegraph.persistence as persistence

    check(len(persistence.__all__) == 9, "V14 persistence.__all__ == 9 符号")
    check("TypeCodec" in persistence.__all__, "V14 persistence.__all__ 含 TypeCodec")
    check(len(facade.__all__) == 11, "V14 门面 freegraph.graph 恒 11 符号（G18）")
    check("TypeCodec" not in facade.__all__, "V14 门面不转出 TypeCodec（G18）")

    # SC-114：已登记类型三通道往返（values / metadata / pending writes）
    saver = clone
    cfg = saver.put(
        RunConfig(thread_id="v14"),
        values={"price": Money(199), "n": 1, "t": (1, 2)},
        metadata={"label": Money(5), "next": ()},
    )
    got = saver.get_tuple(cfg)
    check(got is not None, "V14 get_tuple 非空")
    v = got.snapshot.values if got else {}
    check(isinstance(v.get("price"), Money) and v.get("price") == Money(199), "V14 values 往返 isinstance + 相等")
    check(v.get("n") == 1 and v.get("t") == [1, 2], "V14 纯 JSON 不受影响（tuple ⇒ list · X-05）")
    md = got.snapshot.metadata if got else {}
    check(isinstance(md.get("label"), Money) and md.get("label") == Money(5), "V14 metadata 嵌套载荷往返")
    cid = got.snapshot.config.configurable["checkpoint_id"] if got else None
    saver.put_writes(RunConfig(thread_id="v14", configurable={"checkpoint_id": cid}),
                     writes=[("ch", Money(7))], task_id="t1")
    pend = saver.get_tuple(RunConfig(thread_id="v14")).pending_writes
    check(any(val == Money(7) for _, _, val in pend), "V14 pending write 往返")
    raw = saver.conn.execute("SELECT state_values FROM checkpoints WHERE thread_id='v14'").fetchone()[0]
    check("__type_codec__" in raw, "V14 落盘含 __type_codec__ 判别键")

    # SC-113：默认纯 JSON 零回归（未登记 saver 正常读写）
    plain = _mk()
    pcfg = plain.put(RunConfig(thread_id="v14p"), values={"n": 1, "t": (1, 2)}, metadata={"k": "v"})
    pgot = plain.get_tuple(pcfg)
    check(pgot.snapshot.values == {"n": 1, "t": [1, 2]} and pgot.snapshot.metadata["k"] == "v",
          "V14 默认纯 JSON 零回归（SC-113）")

    # SC-117：未登记非 JSON 对象 ⇒ TypeError + 零写入
    class Unregistered:
        pass

    before = _row_count(plain)
    try:
        plain.put(RunConfig(thread_id="v14u"), values={"x": Unregistered()}, metadata={})
        check(False, "V14 未登记应抛 TypeError")
    except TypeError:
        check(_row_count(plain) == before, "V14 未登记 ⇒ TypeError + 零写入（SC-117）")

    # SC-116：读侧未登记 ⇒ ValueError · 畸形包装 ⇒ ValueError
    from freegraph.persistence import _json

    reader = _mk()  # 未登记
    try:
        _json.decode_values(raw)
        check(False, "V14 读侧未登记应抛 ValueError")
    except ValueError:
        check(True, "V14 读侧未登记 ⇒ ValueError（SC-116 · L-5）")
    for bad in ('{"__type_codec__": "x"}', '{"__type_codec__": {"type": 1}}'):
        try:
            _json.decode_values('{"k": ' + bad + "}")
            check(False, f"V14 畸形包装应抛 ValueError：{bad}")
        except ValueError:
            check(True, "V14 畸形包装 ⇒ ValueError（SC-116）")

    # SC-115：显式 encoder 优先（鸭子方法不被调用）
    calls: list = []

    class Both:
        def to_jsonable(self):
            calls.append("duck")
            return {}

        @classmethod
        def from_jsonable(cls, data):
            return cls()

    explicit = TypeCodec(Both, encoder=lambda b: {"via": "explicit"}, decoder=lambda d: Both())
    es = _mk().with_registered_types([explicit])
    ecfg = es.put(RunConfig(thread_id="v14e"), values={"b": Both()}, metadata={})
    es.get_tuple(ecfg)
    check(calls == [], "V14 显式函数优先 · 鸭子不被调用（SC-115）")

    # SC-119：async 一致（AsyncSqliteSaver 继承 · aput/aget_tuple 往返）
    from freegraph.persistence import AsyncSqliteSaver

    a = AsyncSqliteSaver(__import__("sqlite3").connect(":memory:", check_same_thread=False))
    a = a.with_registered_types([TypeCodec(Money)])

    async def _arun():
        acfg = await a.aput(RunConfig(thread_id="v14a"), values={"m": Money(3)}, metadata={})
        return await a.aget_tuple(acfg)

    agot = asyncio.run(_arun())
    check(agot.snapshot.values["m"] == Money(3) and isinstance(agot.snapshot.values["m"], Money),
          "V14 AsyncSqliteSaver 继承往返一致（SC-119）")


def main() -> int:
    print("══ B15F1 · SqliteSaver + get_state / get_state_history · 一键验收 ══")
    with tempfile.TemporaryDirectory() as tmpdir:
        for case in (
            v1_protocol_and_exports,
            v2_crud_list_delete_version,
            v5_get_state_fields_and_next_tasks,
            v6_config_failures,
            v7_pending_merge,
            v8_dynamic_and_static_interrupts,
            v9_history,
            v10_stream_checkpoints,
            v11_concurrency,
            v12_zero_env_zero_egress,
            v13_increment_thirteen_methods,
            v14_duck_typed_serde,
        ):
            try:
                case()
            except Exception as exc:  # noqa: BLE001 - 单组失败不中断其余组
                check(False, f"{case.__name__} 未抛异常即完成：{type(exc).__name__}: {exc}")
        for case_with_tmp in (v3_persistence_across_instances, v4_cross_process):
            try:
                case_with_tmp(tmpdir)
            except Exception as exc:  # noqa: BLE001
                check(False, f"{case_with_tmp.__name__} 未抛异常即完成：{type(exc).__name__}: {exc}")

    print(f"\n共 {_CHECKS} 条断言 · 失败 {len(_FAILURES)} 条")
    if _FAILURES:
        for label in _FAILURES:
            print(f"  - {label}")
        print("B15F1 acceptance: FAIL")
        return 1
    print("B15F1 acceptance: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
