#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B14F1 · 一键验收脚本（Checkpointer + ``MemorySaver``）。

一条命令跑完本 feature 的机械验收：

    .venv/bin/python harness/verification/B14F1/acceptance.py

覆盖：协议 / 快照计数 / pending writes / 动态恢复 / 静态挂起 / context /
编译期校验 / span ``checkpoint_id`` / ``on_checkpoint`` / 线程隔离。

**只依赖标准库 + ``freegraph`` 本身**；退出码 ``0`` = PASS · ``1`` = FAIL
· ``2`` = 环境未就绪。
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, TypedDict

REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPO_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

try:
    from freegraph.contracts import Checkpointer, Command, RunConfig
    from freegraph.graph import END, START, StateGraph, interrupt
    from freegraph.observability import invoke_model
    from freegraph.persistence import InMemorySaver, MemorySaver
except ImportError as exc:  # pragma: no cover - 环境未就绪路径
    print(f"[环境未就绪] 无法导入 freegraph：{exc}")
    raise SystemExit(2) from exc


class _State(TypedDict, total=False):
    x: Any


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


class _Receiver:
    def __init__(self) -> None:
        self.started: list[Any] = []
        self.ended: list[Any] = []

    def on_span_start(self, span: Any) -> None:
        self.started.append(span)

    def on_span_end(self, span: Any) -> None:
        self.ended.append(span)

    def current_span_id(self) -> str | None:
        return self.started[-1].id if self.started else None


class _Model:
    def invoke(self, value: Any) -> str:
        return "ok"


def _linear() -> StateGraph:
    builder = StateGraph(_State)
    builder.add_node("a", lambda state: {"x": 1})
    builder.add_node("b", lambda state: {"x": 2})
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder


def v1_protocol() -> None:
    """协议面 + **2026-12-07 增量**：方法名列表 **8 → 13**（RED-16 / IR-6 ·
    承接义务 ②）+ 六法真实现抽样断言（SC-101…SC-112 的抽样）。"""
    saver = MemorySaver()
    check(isinstance(saver, Checkpointer), "V1 MemorySaver 满足 Checkpointer 协议")
    check(InMemorySaver is MemorySaver, "V1 InMemorySaver is MemorySaver")
    for name in (
        "get_tuple",
        "list",
        "put",
        "put_writes",
        "delete_thread",
        "delete_for_runs",
        "copy_thread",
        "get_next_version",
        # ── 2026-12-07 增量五法（十三法无 stub · SC-101）──
        "get",
        "prune",
        "get_delta_channel_history",
        "with_allowlist",
    ):
        check(callable(getattr(saver, name)), f"V1 方法存在：{name}")
    # config_specs 是 **property**（getattr 触发 getter 返回列表 ⇒ 不用 callable 判）
    import inspect as _inspect

    check(
        isinstance(_inspect.getattr_static(type(saver), "config_specs"), property),
        "V1 方法存在：config_specs（property 形态）",
    )
    # SC-101：MemorySaver **可执行路径**零 raise NotImplementedError（AST 判定 ·
    # docstring / 注释里的文字不误判）
    tree = _inspect.getsource(type(saver))
    import ast as _ast

    raises_nie = [
        node
        for node in _ast.walk(_ast.parse(tree))
        if isinstance(node, _ast.Raise)
        and _ast.unparse(node.exc).startswith("NotImplementedError")
    ]
    check(not raises_nie, "V1 增量 MemorySaver 源码零 raise NotImplementedError")
    # SC-101 / FR-103：config_specs == []（上游缺省同构 · getter 不炸）
    check(saver.config_specs == [], "V1 增量 config_specs == []")
    # SC-101 / FR-102：get 未命中 ⇒ None（不抛）
    check(saver.get(RunConfig(thread_id="v1-miss")) is None, "V1 增量 get 未命中 ⇒ None")
    # SC-105 / FR-108：get_delta_channel_history 空 channels ⇒ {}
    check(
        saver.get_delta_channel_history(config=RunConfig(thread_id="v1-dh"), channels=()) == {},
        "V1 增量 delta history 空 channels ⇒ {}",
    )
    # SC-106 / FR-109：with_allowlist([]) ⇒ self
    check(saver.with_allowlist(()) is saver, "V1 增量 with_allowlist([]) is self")
    # SC-102 / FR-104：delete_for_runs 幂等（空入参不抛）
    check(saver.delete_for_runs([]) is None, "V1 增量 delete_for_runs([]) 幂等")
    # SC-103 / FR-105：copy_thread 同线程无操作（X-13）
    check(saver.copy_thread("v1-same", "v1-same") is None, "V1 增量 copy_thread 同线程无操作")
    # SC-104 / FR-106：prune 非法 strategy ⇒ ValueError
    try:
        saver.prune(["v1"], strategy="bogus")
    except ValueError:
        check(True, "V1 增量 prune 非法 strategy 抛 ValueError")
    else:
        check(False, "V1 增量 prune 非法 strategy 未抛错")


def v9_increment_thirteen_methods() -> None:
    """**2026-12-07 增量** · 乙档三法行为 + 甲档载体 + ``finished`` 透明存取
    （SC-102 / SC-103 / SC-104 / SC-107 抽样）。"""
    saver = MemorySaver()
    # SC-102：delete_for_runs 只删命中 run
    saver.put(RunConfig(thread_id="v9"), values={"x": 1}, metadata={"run_id": "r1"})
    saver.put(RunConfig(thread_id="v9"), values={"x": 2}, metadata={"run_id": "r2"})
    saver.delete_for_runs(["r1"])
    remaining = list(saver.list(RunConfig(thread_id="v9")))
    check(len(remaining) == 1 and remaining[0].snapshot.metadata["run_id"] == "r2", "V9 delete_for_runs 只删命中 run")
    # SC-103：copy_thread 完整父链
    base = saver.put(RunConfig(thread_id="v9-c"), values={"x": 1}, metadata={})
    base_id = base.configurable["checkpoint_id"]
    saver.put(RunConfig(thread_id="v9-c", configurable={"checkpoint_id": base_id}), values={"x": 2}, metadata={})
    saver.copy_thread("v9-c", "v9-copy")
    copied = list(saver.list(RunConfig(thread_id="v9-copy")))
    check(len(copied) == 2, "V9 copy_thread 复制完整父链（2 快照）")
    # SC-104：prune 保守缺省（delta_channels 键缺席 ⇒ 跳过）
    before = len(list(saver.list(RunConfig(thread_id="v9-c"))))
    saver.prune(["v9-c"], strategy="keep_latest")
    check(len(list(saver.list(RunConfig(thread_id="v9-c")))) == before, "V9 prune 键缺席 ⇒ 整体跳过")
    # SC-107：finished 载荷透明存取（(value, finished) 往返 ==）
    payload = (["m1"], True)
    cfg = saver.put(RunConfig(thread_id="v9-fin"), values={"ch": payload}, metadata={"next": ()})
    found = saver.get_tuple(cfg)
    check(found is not None and found.snapshot.values["ch"] == payload, "V9 finished 载荷往返相等")
    # SC-109：_DeltaSnapshot 单字段 + 不进 __all__
    import dataclasses

    from freegraph.contracts import __all__ as _contracts_all
    from freegraph.contracts._delta import _DeltaSnapshot

    check([f.name for f in dataclasses.fields(_DeltaSnapshot)] == ["value"], "V9 _DeltaSnapshot 单字段")
    check("_DeltaSnapshot" not in _contracts_all, "V9 _DeltaSnapshot 不进 contracts.__all__")


def v2_snapshots_and_writes() -> None:
    saver = MemorySaver()
    cfg = RunConfig(thread_id="v2")
    _linear().compile(checkpointer=saver).invoke({"x": 0}, cfg)
    items = list(saver.list(cfg))
    check(len(items) == 3, "V2 a→b 快照数 == 3")
    check(items[0].snapshot.values == {"x": 2}, "V2 最新快照值正确")
    check(items[-1].snapshot.next == ("a",), "V2 初始快照 next 正确")

    cfg2 = saver.put(cfg, values={"x": 1}, metadata={"next": ()})
    saver.put_writes(cfg2, writes=[("x", 2)], task_id="n", task_path="n")
    stored = saver.get_tuple(cfg2)
    check(stored is not None, "V2 get_tuple 命中指定 id")
    check(stored is not None and stored.snapshot.values == {"x": 1}, "V2 pending writes 不污染 values")
    check(stored is not None and stored.pending_writes == (("n", "x", 2),), "V2 pending writes 取回")


def v3_dynamic_resume() -> None:
    seen: list[Any] = []
    builder = StateGraph(_State)

    def ask(state: _State) -> _State:
        seen.append(interrupt("approve?"))
        return {"x": "yes"}

    builder.add_node("ask", ask)
    builder.add_edge(START, "ask")
    builder.add_edge("ask", END)
    saver = MemorySaver()
    cfg = RunConfig(thread_id="v3")
    app = builder.compile(checkpointer=saver)
    first = app.invoke({"x": 0}, cfg)
    check("__interrupt__" in first, "V3 首次 invoke 挂起")
    check(len(list(saver.list(cfg))) == 2, "V3 动态挂起快照数 == 2")
    stored = saver.get_tuple(cfg)
    check(stored is not None and stored.snapshot.tasks == (), "V3 挂起快照 tasks == ()")
    check(
        stored is not None
        and any(channel == "__interrupt__" for _t, channel, _v in stored.pending_writes),
        "V3 挂起态有 __interrupt__ pending write",
    )
    second = app.invoke(Command(resume="yes"), cfg)
    check(second.get("x") == "yes", "V3 恢复得到 resume 值")
    check(seen == ["yes"], "V3 只重跑被中断节点")
    check(len(list(saver.list(cfg))) == 3, "V3 恢复后快照数 == 3")


def v4_static_before() -> None:
    saver = MemorySaver()
    cfg = RunConfig(thread_id="v4")
    app = _linear().compile(checkpointer=saver, interrupt_before=["a"])
    first = app.invoke({"x": 0}, cfg)
    check("__interrupt__" in first, "V4 首轮前静态挂起")
    items = list(saver.list(cfg))
    check(len(items) == 1, "V4 首轮前静态挂起快照数 == 1")
    check(items[0].snapshot.next == ("a",), "V4 挂起快照 next 指向待执行节点")
    check(items[0].snapshot.tasks == (), "V4 挂起快照 tasks == ()")
    check(items[0].scheduler.get("suspension_kind") == "static_before", "V4 suspension_kind == static_before")
    app.invoke(Command(resume="ignored"), cfg)
    check(list(saver.list(cfg))[0].snapshot.next == (), "V4 恢复后收敛")


def v5_context_not_persisted() -> None:
    saver = MemorySaver()
    cfg = RunConfig(thread_id="v5", context={"user": "a"})
    _linear().compile(checkpointer=saver).invoke({"x": 0}, cfg)
    stored = saver.get_tuple(cfg)
    check(stored is not None and stored.snapshot.config.context is None, "V5 snapshot.config.context is None")
    check(stored is not None and "context" not in stored.snapshot.metadata, "V5 metadata 不含 context")


def v6_compile_validation() -> None:
    for value in (None, True, False, MemorySaver()):
        try:
            _linear().compile(checkpointer=value)
        except Exception as exc:  # noqa: BLE001
            check(False, f"V6 合法 checkpointer 被拒：{value!r} / {exc}")
        else:
            check(True, f"V6 合法 checkpointer 被接受：{type(value).__name__}")
    for value in (object(), "saver", [], 0, 1, 0.0):
        try:
            _linear().compile(checkpointer=value)
        except TypeError:
            check(True, f"V6 非法 checkpointer 抛 TypeError：{value!r}")
        except Exception as exc:  # noqa: BLE001
            check(False, f"V6 非法 checkpointer 抛错类型不对：{type(exc).__name__}")
        else:
            check(False, f"V6 非法 checkpointer 未抛错：{value!r}")


def v7_span_checkpoint_id() -> None:
    def node(state: _State) -> _State:
        invoke_model(_Model(), "hello")
        return {"x": 1}

    builder = StateGraph(_State)
    builder.add_node("a", node)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    saver = MemorySaver()
    cfg = RunConfig(thread_id="v7")
    receiver = _Receiver()
    builder.compile(checkpointer=saver, tracer=receiver).invoke({"x": 0}, cfg)
    node_span = next(span for span in receiver.started if span.node == "a")
    model_span = next(span for span in receiver.started if span is not node_span)
    initial = list(saver.list(cfg))[-1].snapshot
    initial_id = initial.config.configurable["checkpoint_id"]
    check(node_span.checkpoint_id == initial_id, "V7 节点 span.checkpoint_id == 初始快照 id")
    check(model_span.checkpoint_id == initial_id, "V7 子 span 继承 checkpoint_id")
    check(model_span.parent == node_span.id, "V7 子 span parent == 节点 span id")


def v8_on_checkpoint_and_isolation() -> None:
    seen = []
    saver = MemorySaver(on_checkpoint=lambda snapshot: seen.append(snapshot.values))
    cfg1 = RunConfig(thread_id="v8-a")
    cfg2 = RunConfig(thread_id="v8-b")
    _linear().compile(checkpointer=saver).invoke({"x": 0}, cfg1)
    _linear().compile(checkpointer=saver).invoke({"x": 0}, cfg2)
    check(len(seen) == 6, "V8 on_checkpoint 每次成功 put 恰一次")
    check(list(saver.list(cfg1))[0].snapshot.values == {"x": 2}, "V8 thread-a 数据正确")
    saver.delete_thread("v8-a")
    check(list(saver.list(cfg1)) == [], "V8 delete_thread 清空目标线程")
    check(len(list(saver.list(cfg2))) == 3, "V8 delete_thread 不影响其它线程")


def v10_static_type_gate() -> None:
    """**2026-12-21 增量** · 静态类型门禁（SC-113 / SC-115 · spec R-21 · RED-21 扩检）。

    判据命令（FR-123 · research **D-34** —— 独立 ``--cache-dir`` 是判据的一部分：
    mypy 缓存串扰已实证「负对照假报 Success」）::

        MYPYPATH=src mypy --strict --follow-imports=silent --cache-dir=<独立临时目录> <夹具>

    对象 = ① 外部实现夹具（RED-20 · 7 类 22 错修复验证 · research D-37）
    ② 真实载体 / 真实 saver 夹具（SC-113 · 三 saver → ``Checkpointer`` ·
    ``CheckpointTuple`` → ``CheckpointTupleShape`` · allowlist 链 · 消费点）。

    **mypy 未装且非 CI** ⇒ 本组断言不执行（非 CI skip 纪律 · SC-115 只约束 CI；
    CI 环境的「缺失 ⇒ 失败」由 pytest 用例 ``_require_mypy`` 承担 · D-36）。
    """
    import importlib.util
    import os
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    repo_root = Path(__file__).resolve().parents[3]
    if importlib.util.find_spec("mypy") is None:
        print(
            "  [V10] mypy 未安装 ⇒ 静态门禁断言组不执行"
            "（非 CI skip 纪律 · SC-115 只约束 CI 环境）"
        )
        return
    env = {**os.environ, "MYPYPATH": str(repo_root / "src")}
    for target in (
        "tests/contracts/fixtures/external_impl.py",
        "tests/persistence/fixtures/type_conformance.py",
    ):
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "mypy",
                "--strict",
                "--follow-imports=silent",
                "--cache-dir",
                tempfile.mkdtemp(prefix="freegraph-mypy-"),
                str(repo_root / target),
            ],
            env=env,
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=300,
        )
        check(
            proc.returncode == 0,
            f"V10 mypy --strict 0 错：{target}",
        )


def main() -> int:
    print("══ B14F1 · Checkpointer + MemorySaver · 一键验收 ══")
    for case in (
        v1_protocol,
        v2_snapshots_and_writes,
        v3_dynamic_resume,
        v4_static_before,
        v5_context_not_persisted,
        v6_compile_validation,
        v7_span_checkpoint_id,
        v8_on_checkpoint_and_isolation,
        v9_increment_thirteen_methods,
        v10_static_type_gate,
    ):
        try:
            case()
        except Exception as exc:  # noqa: BLE001 - 单组失败不中断其余组
            check(False, f"{case.__name__} 未抛异常即完成：{type(exc).__name__}: {exc}")

    print(f"\n共 {_CHECKS} 条断言 · 失败 {len(_FAILURES)} 条")
    if _FAILURES:
        for label in _FAILURES:
            print(f"  - {label}")
        print("B14F1 acceptance: FAIL")
        return 1
    print("B14F1 acceptance: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
