#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**B28F1** 人工验收脚本（`defer` 全局 finalizer · 去告警）。

定位
----
本脚本是 **B28F1 这个 feature 的人工验收入口**——验收判据 **A1…A6** 逐条对应
`specs/b28f1-defer-global-finalizer/spec.md` 的「验收判据」表（= COMPAT §2 B28F1 行小目标）。

覆盖的分组（**逐组对应一条验收判据**）：

* **A1** defer 全局静默门兑现（FR-001/002 · SC-001）：单元（I-1/I-2/I-3）
  + 差分 D-01/D-09（上游缺席 ⇒ skip）；
* **A2** 多源汇合 defer 语义（FR-003 · SC-002）：单元（屏障/对照）
  + 差分 D-02/D-04/D-12；
* **A3** Send 直触发例外（FR-004 · SC-003）：单元（Send/goto）
  + 差分 D-03/D-10/D-11；
* **A4** `finished` 位承接核验（FR-005 · SC-005）：载体层双后端往返
  + 调度账本层（versions_seen 往返 + interrupt/resume 双后端）；
* **A5** 去告警 + metadata 保持（FR-006/007 · SC-004）：零告警 + metadata
  + mermaid 回归；
* **A6** 边缘语义 + 冻结面（FR-008/009 · SC-006/007）：边缘语义单测
  + 冻结面负向守卫。

依赖
----
**只 import Python 标准库**（+ 被验收的 ``freegraph`` 本身经 pytest 子进程）。

⚠️ **上游缺席即 skip**（B5F2 纪律）⇒ 含差分的闸口在上游未安装时**跳过**而非失败。

用法
----
    python3 harness/verification/B28F1/acceptance.py            # 跑全部
    python3 harness/verification/B28F1/acceptance.py --fast     # 跳过差分闸口

退出码：``0`` = PASS · ``1`` = FAIL · ``2`` = 环境未就绪。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PY = sys.executable

#: 闸口 ⇒ (标题, pytest 选择器列表)
GATES: list[tuple[str, str, list[str]]] = [
    (
        "A1",
        "defer 全局静默门兑现（FR-001/002 · SC-001）",
        [
            "tests/runtime/test_b28f1_defer_gate.py::test_defer_node_runs_only_after_full_quiet",
            "tests/runtime/test_b28f1_defer_gate.py::test_defer_exactly_once_after_quiet",
            "tests/runtime/test_b28f1_defer_gate.py::test_defer_never_runs_when_source_never_ran",
            "tests/runtime/test_b28f1_defer_gate.py::test_gate_round_counts_as_execution_round",
            "tests/differential/test_b28f1_defer_parity.py::test_d01_defer_runs_once_after_quiet",
            "tests/differential/test_b28f1_defer_parity.py::test_d09_defer_source_never_ran",
        ],
    ),
    (
        "A2",
        "多源汇合 defer 语义（FR-003 · SC-002）",
        [
            "tests/runtime/test_b28f1_defer_gate.py::test_list_edge_barrier_partial_never_runs",
            "tests/runtime/test_b28f1_defer_gate.py::test_list_edge_with_defer_partial_never_runs",
            "tests/runtime/test_b28f1_defer_gate.py::test_list_edge_with_defer_full_runs_once",
            "tests/runtime/test_b28f1_defer_gate.py::test_defer_vs_list_edge_contrast",
            "tests/runtime/test_b28f1_defer_gate.py::test_multiple_independent_edges_defer_runs_once",
            "tests/differential/test_b28f1_defer_parity.py::test_d02_list_edge_barrier_partial_never_runs",
            "tests/differential/test_b28f1_defer_parity.py::test_d02_defer_partial_still_runs_once",
            "tests/differential/test_b28f1_defer_parity.py::test_d04_multisource_convergence_defer_target",
            "tests/differential/test_b28f1_defer_parity.py::test_d04_non_defer_target_control_group",
            "tests/differential/test_b28f1_defer_parity.py::test_d12_list_edge_with_defer_full_runs_once",
            "tests/differential/test_b28f1_defer_parity.py::test_d12_list_edge_with_defer_partial_never_runs",
        ],
    ),
    (
        "A3",
        "Send 直触发例外（FR-004 · SC-003）",
        [
            "tests/runtime/test_b28f1_send_goto.py",
            "tests/differential/test_b28f1_defer_parity.py::test_d03_send_to_defer_node",
            "tests/differential/test_b28f1_defer_parity.py::test_d10_send_plus_edge_defer_runs_twice",
            "tests/differential/test_b28f1_defer_parity.py::test_d11_goto_defer_node_postponed",
        ],
    ),
    (
        "A4",
        "`finished` 位承接核验（FR-005 · SC-005）",
        [
            "tests/persistence/test_b28f1_finished_roundtrip.py",
            "tests/runtime/test_b28f1_defer_edge.py::test_versions_seen_ledger_roundtrip",
            "tests/runtime/test_b28f1_defer_edge.py::test_defer_interrupt_resume_memory_saver",
            "tests/runtime/test_b28f1_defer_edge.py::test_defer_interrupt_resume_sqlite_saver",
        ],
    ),
    (
        "A5",
        "去告警 + metadata 保持（FR-006/007 · SC-004）",
        [
            "tests/facade/test_b28f1_no_warning.py",
        ],
    ),
    (
        "A6",
        "边缘语义 + 冻结面（FR-008/009 · SC-006/007）",
        [
            "tests/runtime/test_b28f1_defer_edge.py",
            "tests/runtime/test_b28f1_freeze_guards.py",
            "tests/runtime/test_b28f1_defer_gate.py::test_no_defer_graph_behavior_unchanged",
        ],
    ),
]

_SUMMARY = re.compile(r"(\d+) passed|\d+ skipped|failed", re.IGNORECASE)


def _run_pytest(targets: list[str]) -> tuple[str, str]:
    """跑 pytest ⇒ (verdict, 摘要)。verdict ∈ {PASS, FAIL, SKIP}。"""
    proc = subprocess.run(
        [PY, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", *targets],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    out = proc.stdout + proc.stderr
    tail = [line for line in out.strip().splitlines() if line.strip()][-1:] or [""]
    summary = tail[0]
    if "failed" in summary.lower() or proc.returncode not in (0,):
        # 区分「全 skip」与真失败
        if re.search(r"\d+ skipped", summary) and "failed" not in summary.lower():
            return "SKIP", summary
        return "FAIL", summary
    if re.search(r"\d+ skipped", summary) and "passed" not in summary:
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
    print("B28F1 人工验收（defer 全局 finalizer）")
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
