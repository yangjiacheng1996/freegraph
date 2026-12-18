#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B25F1 · GAP-1…GAP-5 最终验收闭合探针（A8 · 2026-12-18 增量）。

判据（spec §4 闭合表）：
* **GAP-1**：同步 `Send.timeout` 拒绝面（compile 拒绝 + 运行期安全网）+ async 计时强制
  （`NodeTimeoutError` · Send.timeout 优先于节点策略）；
* **GAP-2**：跨子图 `Send` → 子图节点 + `Command.PARENT` 跨层端到端；
* **GAP-3**：async fan-out 描述符与同步同构；
* **GAP-4**：fan-out 5 键可重建（运行期可调用面 · 与 D-06 同源逻辑复用）；
  「运行期可调用面已闭合 · 文档级 owner = B34F1（步 30）」；
* **GAP-5**：消费 B35F1 / B21F1 证据 + **GAP-5 销账记录草稿**（销账归属 = B25F1 ·
  不重复上游销账 · 不回改上游记录）；`[otlp]` 缺席 ⇒ wire 级子项 skip。

退出码：``0 = PASS`` · ``1 = 断言失败`` · ``2 = 环境未就绪``。
最后一行 MUST 打印 ``B25F1 gap closure: PASS|FAIL|ENV``。
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import operator
import sys
import tempfile
from pathlib import Path
from typing import Annotated, Any, TypedDict

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_ENV = 2

REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPO_ROOT / "src"
B25F1_DIR = Path(__file__).resolve().parent
for _path in (SRC_DIR, B25F1_DIR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

FANOUT_REQUIRED_KEYS = ("producer_task_id", "target", "send_index", "timeout", "arg")
FANOUT_OPTIONAL_KEYS = ("producer_node",)

GAP5_EVIDENCE: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "harness/verification/B35F1/manual-verification.md",
        ("GAP-5", "5 必需键可见率 100%", "checks = 51"),
    ),
    (
        "harness/verification/B35F1/acceptance.py",
        ("A5", "freegraph.fanout.producer_task_id"),
    ),
    (
        "harness/verification/B21F1/manual-verification.md",
        ("SC-016", "SC-017", "Phoenix", "LangFuse"),
    ),
    (
        "specs/b35f1-otlp-production-validation/contracts/fanout-otlp-mapping-contract.md",
        ("freegraph.fanout.producer_task_id", "freegraph.fanout.arg"),
    ),
)


def _gap1() -> list[str]:
    """GAP-1：同步 Send.timeout 拒绝面 + async 计时强制。"""
    from freegraph.contracts import NodeTimeoutError, Send, TimeoutPolicy
    from freegraph.graph import END, START, StateGraph

    failures: list[str] = []

    class S(TypedDict, total=False):
        n: int

    def sync_node(state: dict) -> dict:
        return {"n": 1}

    # ① 同步节点 + TimeoutPolicy ⇒ compile 拒绝
    builder = StateGraph(S)
    builder.add_node("a", sync_node, timeout=TimeoutPolicy(run_timeout=0.05))
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    try:
        builder.compile()
        failures.append("GAP-1: 同步节点 timeout 未在 compile 拒绝")
    except ValueError as exc:
        if "Node timeouts are only supported for async nodes" not in str(exc):
            failures.append(f"GAP-1: compile 拒绝文案异常：{exc}")

    # ② Send.timeout → 同步目标 ⇒ 运行期安全网 ValueError
    def route_sync(state: dict) -> Send:
        return Send("t", {"n": 0}, timeout=TimeoutPolicy(run_timeout=0.02))

    builder = StateGraph(S)
    builder.add_node("t", sync_node)
    builder.add_conditional_edges(START, route_sync, ["t"])
    builder.add_edge("t", END)
    try:
        asyncio.run(builder.compile().ainvoke({"n": 0}))
        failures.append("GAP-1: 同步 Send.timeout 未触发运行期安全网")
    except ValueError as exc:
        if "timeouts are only supported for async nodes" not in str(exc):
            failures.append(f"GAP-1: 安全网文案异常：{exc}")

    # ③ Send.timeout → async 目标 ⇒ NodeTimeoutError（优先于节点策略 5.0s）
    async def slow(state: dict) -> dict:
        await asyncio.sleep(5)
        return {"n": 1}

    async def route_async(state: dict) -> Send:
        return Send("t", {"n": 0}, timeout=TimeoutPolicy(run_timeout=0.02))

    builder = StateGraph(S)
    builder.add_node("t", slow, timeout=TimeoutPolicy(run_timeout=5.0))
    builder.add_conditional_edges(START, route_async, ["t"])
    builder.add_edge("t", END)
    try:
        asyncio.run(builder.compile().ainvoke({"n": 0}))
        failures.append("GAP-1: async Send.timeout 未触发超时")
    except NodeTimeoutError as exc:
        if getattr(exc, "run_timeout", None) != 0.02:
            failures.append(
                f"GAP-1: run_timeout 期望 0.02，实得 {getattr(exc, 'run_timeout', None)!r}"
            )
    except Exception as exc:  # noqa: BLE001
        failures.append(f"GAP-1: async 超时异常类型异常 {type(exc).__name__}: {exc}")

    return failures


def _gap2() -> list[str]:
    """GAP-2：Send → 子图节点 + Command.PARENT 跨层端到端。"""
    from freegraph.graph import END, START, Command, Send, StateGraph

    failures: list[str] = []

    class S(TypedDict, total=False):
        x: int
        log: Annotated[list[str], operator.add]

    def sn(state: dict) -> dict:
        return {"x": state["x"] + 1, "log": ["sn"]}

    sub = StateGraph(S)
    sub.add_node("sn", sn)
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)

    builder = StateGraph(S)
    builder.add_node("a", lambda state: {"log": ["a"]})
    builder.add_node("child", sub.compile())

    def route(state: dict) -> list[Send]:
        return [Send("child", {"x": 5, "log": ["sent"]})]

    builder.add_conditional_edges("a", route, ["child"])
    builder.add_edge(START, "a")
    builder.add_edge("child", END)
    out = builder.compile().invoke({"x": 0, "log": []})
    if (
        out.get("x") != 6
        or "sn" not in out.get("log", [])
        or "sent" not in out.get("log", [])
    ):
        failures.append(f"GAP-2: Send→子图结果异常 {out!r}")

    def child_cmd(state: dict) -> Command:
        return Command(graph=Command.PARENT, update={"log": ["from-child"]})

    sub2 = StateGraph(S)
    sub2.add_node("cc", child_cmd)
    sub2.add_edge(START, "cc")
    sub2.add_edge("cc", END)
    parent = StateGraph(S)
    parent.add_node("child", sub2.compile())
    parent.add_edge(START, "child")
    parent.add_edge("child", END)
    out2 = parent.compile().invoke({"x": 0, "log": []})
    if "from-child" not in out2.get("log", []):
        failures.append(f"GAP-2: Command.PARENT 未投递 {out2!r}")

    return failures


def _gap3() -> list[str]:
    """GAP-3：async fan-out 描述符与同步同构。"""
    from freegraph.graph import END, START, Command, Send, StateGraph
    from freegraph.observability import FileTraceStore

    failures: list[str] = []

    class S(TypedDict, total=False):
        x: int
        log: Annotated[list[str], operator.add]

    def fan(state: dict) -> Command:
        return Command(goto=[Send("w", {"x": 1}), Send("w", {"x": 2})])

    async def afan(state: dict) -> Command:
        return Command(goto=[Send("w", {"x": 1}), Send("w", {"x": 2})])

    def worker(state: dict) -> dict:
        return {}

    async def aworker(state: dict) -> dict:
        return {}

    sync_builder = StateGraph(S)
    sync_builder.add_node("fan", fan)
    sync_builder.add_node("w", worker)
    sync_builder.add_edge(START, "fan")
    sync_builder.add_edge("w", END)

    async_builder = StateGraph(S)
    async_builder.add_node("fan", afan)
    async_builder.add_node("w", aworker)
    async_builder.add_edge(START, "fan")
    async_builder.add_edge("w", END)

    with tempfile.TemporaryDirectory() as raw_sync, tempfile.TemporaryDirectory() as raw_async:
        sync_store = FileTraceStore(raw_sync)
        async_store = FileTraceStore(raw_async)
        sync_builder.compile(tracer=sync_store).invoke({"x": 0, "log": []})
        asyncio.run(
            async_builder.compile(tracer=async_store).ainvoke({"x": 0, "log": []})
        )
        sync_desc = [
            row["fanout"]
            for row in sync_store.query()
            if row.get("kind") == "trace_record" and row.get("fanout")
        ]
        async_desc = [
            row["fanout"]
            for row in async_store.query()
            if row.get("kind") == "trace_record" and row.get("fanout")
        ]
    if len(sync_desc) != 2 or len(async_desc) != 2:
        failures.append(
            f"GAP-3: fan-out 描述符数 sync={len(sync_desc)} async={len(async_desc)} != 2"
        )
    elif _canonical(sync_desc) != _canonical(async_desc):
        # 并发完成顺序不保证稳定（同步 = 线程池 / 异步 = 事件循环）⇒ 按描述符内容做
        # **与顺序无关**的多重集比较（禁止直接比较 list 顺序 —— macOS 上曾偶发误报）。
        failures.append(f"GAP-3: async 与同步描述符不同构\n  sync={sync_desc!r}\n  async={async_desc!r}")
    return failures


def _canonical(descriptors: list[dict[str, Any]]) -> list[str]:
    """把描述符列表规范化成与顺序无关的可比较形态（多重集 · 排序后的 JSON 文本）。"""
    return sorted(
        json.dumps(item, sort_keys=True, ensure_ascii=False, default=str)
        for item in descriptors
    )


def _gap4() -> list[str]:
    """GAP-4：fan-out 5 键可重建（运行期可调用面证据 · 与 D-06 同源逻辑复用）。"""
    import final_surface

    return final_surface.fanout_reconstructible_check()


def _gap5() -> tuple[list[str], list[str], list[str], str]:
    """GAP-5：消费上游证据 + 销账记录草稿（销账归属 = B25F1）。"""
    failures: list[str] = []
    evidence_lines: list[str] = []
    skips: list[str] = []
    for rel, markers in GAP5_EVIDENCE:
        path = REPO_ROOT / rel
        if not path.is_file():
            failures.append(f"GAP-5: 证据文件缺失 {rel}")
            continue
        text = path.read_text(encoding="utf-8")
        missing = [marker for marker in markers if marker not in text]
        if missing:
            failures.append(f"GAP-5: {rel} 缺标记 {missing!r}")
        else:
            evidence_lines.append(f"{rel} ✓ ({', '.join(markers)})")

    if importlib.util.find_spec("opentelemetry") is None:
        skips.append("GAP-5 wire 级 OTLP 子项：环境缺 [otlp] ⇒ skip（记录不判失败）")

    draft = "\n".join(
        [
            "### GAP-5 销账记录草稿（B25F1 终验 · 2026-12-18）",
            "- 上游 owner 已交付事实：B35F1 GAP-5 映射（`freegraph.fanout.*` 5 必需键 "
            f"{list(FANOUT_REQUIRED_KEYS)} + 可选 {list(FANOUT_OPTIONAL_KEYS)} · 专用 "
            "fan-out span 载体）+ B21F1 增量 SC-016 Phoenix / SC-017 LangFuse 真实例证据",
            "- 证据资产："
            + " · ".join(f"`{rel}`" for rel, _ in GAP5_EVIDENCE),
            "- B25F1 终验判定：**closed**（消费上游证据 · 不重复上游销账 · 不回改上游记录）",
            "- 销账归属：**B25F1**（B35F1 :15 已裁定）",
        ]
    )
    return failures, evidence_lines, skips, draft


def run_checks() -> tuple[list[str], list[dict[str, Any]]]:
    """运行 GAP-1…GAP-5；返回 (failures, results)。"""
    failures: list[str] = []
    results: list[dict[str, Any]] = []
    for gap_id, fn in (
        ("GAP-1", _gap1),
        ("GAP-2", _gap2),
        ("GAP-3", _gap3),
        ("GAP-4", _gap4),
    ):
        errs = fn()
        results.append(
            {
                "gap_id": gap_id,
                "verdict": "fail" if errs else "closed",
                "failures": errs,
                "write_off": False,
            }
        )
        failures.extend(f"{gap_id}: {err}" for err in errs)

    gap5_failures, gap5_evidence, gap5_skips, draft = _gap5()
    results.append(
        {
            "gap_id": "GAP-5",
            "verdict": "fail" if gap5_failures else "closed",
            "failures": gap5_failures,
            "write_off": True,
            "evidence": gap5_evidence,
            "skips": gap5_skips,
            "draft": draft,
        }
    )
    failures.extend(f"GAP-5: {err}" for err in gap5_failures)
    return failures, results


def main(argv: list[str] | None = None) -> int:
    try:
        import freegraph  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        print(f"[ENV] 缺依赖：{type(exc).__name__}: {exc}")
        print("B25F1 gap closure: ENV")
        return EXIT_ENV

    failures, results = run_checks()
    for item in results:
        print(f"{item['gap_id']}: {item['verdict']}")
        for failure in item["failures"]:
            print(f"  - {failure}")
        for line in item.get("evidence", ()):
            print(f"  evidence: {line}")
        for skip in item.get("skips", ()):
            print(f"  skip: {skip}")
    print("GAP-4: 运行期可调用面已闭合 · 文档级 owner = B34F1（步 30）")
    for item in results:
        if item.get("draft"):
            print(item["draft"])
    if failures:
        print(f"failures = {len(failures)}")
        print("B25F1 gap closure: FAIL")
        return EXIT_FAIL
    print("B25F1 gap closure: PASS")
    return EXIT_PASS


if __name__ == "__main__":
    raise SystemExit(main())
