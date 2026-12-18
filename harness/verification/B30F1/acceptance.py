#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**B30F1** 人工验收脚本（async 全套 · GAP-3 · GAP-1 计时强制）。

A1…A10 闸口逐条对应 `specs/b30f1-async/spec.md` 验收判据表（A1…A10）。
结构母版 = B29F1 acceptance.py（GATES 表 + _run_pytest subprocess + --fast + exit codes）。

用法：``python3 harness/verification/B30F1/acceptance.py [--fast]``
退出码：0 = PASS · 1 = FAIL · 2 = 环境未就绪。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PY = sys.executable

_PARITY = "tests/differential/test_b30f1_async_parity.py"

GATES: list[tuple[str, str, list[str]]] = [
    ("A1", "ainvoke 异步执行等价", [
        "tests/runtime/test_b30f1_freeze_guards.py",
        "tests/facade/test_b30f1_async_facade.py",
        f"{_PARITY}::test_d01_ainvoke_final_state_parity",
    ]),
    ("A2", "astream / astream_events 异步流式", [
        "tests/facade/test_b30f1_async_facade.py",
        f"{_PARITY}::test_d08_astream_v2_envelope_parity",
        f"{_PARITY}::test_d09_astream_events_v3_parity",
    ]),
    ("A3", "异步并发 / 取消 / 失败语义", [
        "tests/runtime/test_b30f1_async_concurrency.py",
        f"{_PARITY}::test_d02_max_concurrency_peak_parity",
        f"{_PARITY}::test_d03_failure_determinism_stricter",
    ]),
    ("A4", "超时执行（GAP-1 / GAP-3）", [
        "tests/runtime/test_b30f1_async_timeout.py",
        "tests/runtime/test_b30f1_async_retry.py",
        "tests/runtime/test_b30f1_async_cancel.py",
        f"{_PARITY}::test_d04_run_timeout_parity",
    ]),
    ("A5", "异步 checkpointer + 状态时间旅行", [
        "tests/persistence/test_b30f1_async_saver.py",
        "tests/facade/test_b30f1_async_facade.py",
    ]),
    ("A6", "异步 Store 全套", [
        "tests/persistence/test_b30f1_async_store.py",
        f"{_PARITY}::test_d13_async_store_parity",
    ]),
    ("A7", "异步子图 / 跨层中断 / fan-out", [
        "tests/runtime/test_b30f1_async_subgraph.py",
    ]),
    ("A8", "条件边 async / 同步鸭子 Runnable", [
        "tests/runtime/test_b30f1_async_routing.py",
        f"{_PARITY}::test_d18_conditional_async_edge_parity",
    ]),
    ("A9", "上下文 / 可观测 / 注入", [
        "tests/runtime/test_b30f1_async_context.py",
    ]),
    ("A10", "零依赖 / 零回归 / 契约与门禁", [
        "tests/contracts/test_b30f1_contracts.py",
        "tests/facade/test_b30f1_async_redlines.py",
        "tests/contracts/test_architecture.py",
    ]),
]


def _run_pytest(targets: list[str]) -> tuple[str, str]:
    proc = subprocess.run(
        [PY, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", *targets],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    out = proc.stdout + proc.stderr
    lines = [line for line in out.strip().splitlines() if line.strip()]
    summary = lines[-1] if lines else ""
    if proc.returncode != 0:
        return "FAIL", summary
    if re.search(r"\d+ skipped", summary) and not re.search(r"\d+ passed", summary):
        return "SKIP", summary
    return "PASS", summary


def main() -> int:
    fast = "--fast" in sys.argv
    results: list[tuple[str, str, str, str]] = []
    for gid, title, targets in GATES:
        if fast and any("differential" in t for t in targets):
            non_diff = [t for t in targets if "differential" not in t]
            if not non_diff:
                results.append((gid, title, "SKIP", "--fast"))
                continue
            verdict, summary = _run_pytest(non_diff)
            results.append((gid, title, verdict, summary + "（--fast 跳过差分）"))
            continue
        verdict, summary = _run_pytest(targets)
        results.append((gid, title, verdict, summary))

    failures = sum(1 for r in results if r[2] == "FAIL")
    skipped = sum(1 for r in results if r[2] == "SKIP")
    print("=" * 78)
    print("B30F1 人工验收（async 全套）")
    print("=" * 78)
    for gid, title, verdict, detail in results:
        mark = {"PASS": "[PASS]", "FAIL": "[FAIL]", "SKIP": "[SKIP]"}[verdict]
        print(f"{mark} {gid:4} {title}")
        print(f"       {detail}")
    print("-" * 78)
    verdict = "FAIL" if failures else "PASS"
    print(f"总闸口 {len(results)} · 失败 {failures} · 跳过 {skipped} ⇒ **{verdict}**")
    print("=" * 78)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
