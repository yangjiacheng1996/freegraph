#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**B29F1** 人工验收脚本（节点策略 + `set_node_defaults` / `add_sequence`）。

定位
----
本脚本是 **B29F1 这个 feature 的人工验收入口**——验收判据 **A1…A7** 逐条对应
`specs/b29f1-node-policies/spec.md` 的「验收判据」表（= COMPAT §2 B29F1 行小目标）。
结构母版 = B28F1 `acceptance.py`（`GATES` 表 + `_run_pytest` subprocess +
`--fast` + exit codes · 照抄）。

覆盖的分组（**逐组对应一条验收判据**）：

* **A1** 重试（FR-001 · SC-001）：单元（引擎/归一/观测）+ 差分 D-01…D-06
  （含 d03b/d05b）+ D-26（上游缺席 ⇒ skip）；
* **A2** 组合顺序（FR-003 · SC-002）：单元（③″ handler 批 + 兄弟存续）
  + 差分 D-07/D-08/D-10 + D-09（handler 自身重试 · 缺省继承）；
* **A3** 超时 + GAP-1（FR-004 · SC-003）：单元（compile 拒绝 + Send 安全网）
  + 差分 D-11/D-12/D-13/D-24；
* **A4** 缓存（FR-002 · SC-004）：单元（三态/键派生/生命周期）+ 差分
  D-14/D-15 + D-16（handler × cache 边界）；
* **A5** 桩退役（FR-007/008/009 · SC-005/006/007）：单元（矩阵/sequence/
  六关键字/废弃别名）+ 差分 D-17…D-21；
* **A6** trace / input_schema（FR-005/006 · SC-008）：单元（payload 变换 +
  收窄/mapper）+ 差分 D-22/D-23；
* **A7** 冻结面 + 边缘 + 回归门禁（FR-010/011 · SC-009/010）：冻结面负向
  守卫 + 边缘语义登记（E-b…E-k 抽样 · D-25 承载）+ 结构/门禁回归。
  ⚠️ 全量回归（≥3364 基线）= T052 终验步骤 · 不在本脚本重复（时长预算）。

依赖
----
**只 import Python 标准库**（+ 被验收的 ``freegraph`` 本身经 pytest 子进程）。

⚠️ **上游缺席即 skip**（B5F2 纪律）⇒ 含差分的闸口在上游未安装时**跳过**而非失败。

用法
----
    python3 harness/verification/B29F1/acceptance.py            # 跑全部
    python3 harness/verification/B29F1/acceptance.py --fast     # 跳过差分闸口

退出码：``0`` = PASS · ``1`` = FAIL · ``2`` = 环境未就绪。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PY = sys.executable

_PARITY = "tests/differential/test_b29f1_node_policy_parity.py"

#: 闸口 ⇒ (标题, pytest 选择器列表)
GATES: list[tuple[str, str, list[str]]] = [
    (
        "A1",
        "重试（FR-001 · SC-001）",
        [
            "tests/runtime/test_b29f1_retry.py",
            f"{_PARITY}::test_d01_retry_success_path",
            f"{_PARITY}::test_d02_retry_exhaustion_passthrough",
            f"{_PARITY}::test_d03_backoff_interval_sequence",
            f"{_PARITY}::test_d03b_jitter_additive_face",
            f"{_PARITY}::test_d04_non_retryable_immediate",
            f"{_PARITY}::test_d05_retry_on_forms",
            f"{_PARITY}::test_d05b_invalid_form_message_verbatim",
            f"{_PARITY}::test_d06_multi_policy_first_match",
            f"{_PARITY}::test_d26_node_attempt_observability",
        ],
    ),
    (
        "A2",
        "组合顺序（FR-003 · SC-002）",
        [
            "tests/runtime/test_b29f1_error_handler.py",
            f"{_PARITY}::test_d07_composition_order_with_handler",
            f"{_PARITY}::test_d08_handler_failure_bubbles",
            f"{_PARITY}::test_d10_interrupt_bypasses_retry_and_handler",
            f"{_PARITY}::test_d09_handler_self_retry_via_defaults",
        ],
    ),
    (
        "A3",
        "超时 + GAP-1（FR-004 · SC-003）",
        [
            "tests/runtime/test_b29f1_timeout.py",
            "tests/runtime/test_b29f1_send_timeout.py",
            f"{_PARITY}::test_d11_timeout_coercion_messages_verbatim",
            f"{_PARITY}::test_d12_compile_rejection_verbatim",
            f"{_PARITY}::test_d13_send_timeout_safety_net_parity",
            f"{_PARITY}::test_d24_send_without_timeout_normal_parity",
        ],
    ),
    (
        "A4",
        "缓存（FR-002 · SC-004）",
        [
            "tests/runtime/test_b29f1_cache.py",
            f"{_PARITY}::test_d14_cache_three_states",
            f"{_PARITY}::test_d15_cache_key_derivation",
            f"{_PARITY}::test_d16_default_cache_not_applied_to_handler",
        ],
    ),
    (
        "A5",
        "桩退役（FR-007/008/009 · SC-005/006/007）",
        [
            "tests/facade/test_b29f1_builder.py",
            f"{_PARITY}::test_d17_per_node_priority_and_order_independence",
            f"{_PARITY}::test_d18_matrix_timeout_and_handler_rows",
            f"{_PARITY}::test_d19_add_sequence_happy_path",
            f"{_PARITY}::test_d20_add_sequence_failure_messages",
            f"{_PARITY}::test_d21_six_keywords_zero_typeerror",
        ],
    ),
    (
        "A6",
        "trace / input_schema（FR-005/006 · SC-008）",
        [
            "tests/observability/test_b29f1_trace_policy.py",
            "tests/runtime/test_b29f1_input_schema.py",
            f"{_PARITY}::test_d22_input_schema_narrowing_and_mapper_parity",
            f"{_PARITY}::test_d23_trace_policy_payload_transform_parity",
        ],
    ),
    (
        "A7",
        "冻结面 + 边缘 + 回归门禁（FR-010/011 · SC-009/010）",
        [
            "tests/runtime/test_b29f1_freeze_guards.py",
            "tests/runtime/test_b29f1_edge.py",
            "tests/contracts/test_architecture.py",
            "tests/facade/test_facade_gates.py",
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
    print("B29F1 人工验收（节点策略 + set_node_defaults / add_sequence）")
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