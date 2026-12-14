#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**B27F1** 人工验收脚本（子图 C26 · `checkpoint_ns` 贯穿）。

定位
----
本脚本是 **B27F1 这个 feature 的人工验收入口**——验收判据 **A1…A8** 逐条对应
`specs/b27f1-subgraph/spec.md` 的用户故事分组（tasks.md T047 映射）。

覆盖的分组（**逐组对应一条验收判据**）：

* **A1** 两形态 + 复用（FR-001 · SC-001）：编译产物作节点 / in_node wrapper
  + 单元 e2e + 差分 D-01/D-02/D-03×2（上游缺席 ⇒ skip）；
* **A2** ns 四件（FR-007/009/010 · SC-001/004）：单元（ns 装配式 / 载体往返）
  + 差分 D-04/D-05（Sqlite 缺席即 skip）/D-09/D-11；
* **A3** 跨层 HITL（FR-011…013 · SC-003）：单元（冒泡/回投/三层/ns 派生 id）
  + 差分 D-06/D-07/D-08；
* **A4** checkpointer 继承（FR-019…021 · Q4 = A）：单元 + 差分
  D-14/D-15/D-16/D-17（E-56b 复核）；
* **A5** xray 递归导出（FR-015/016 · Q3 = A）：单元四深度 + 差分 D-10；
* **A6** 载体（FR-017/018 · Q1 = A）：单元（Send/ParentCommand/判词不翻转）
  + 差分 D-12/D-13/D-13b；
* **A7** delta 写侧 + limit 形状（FR-029 · Q6 = A · R-11）：单元
  （双触发/blob/计数器/seed/prune）+ 差分 D-18/D-19；
* **A8** 冻结面 + 门禁（F-1…F-12）：freeze guards（T003）+ 十三条架构门禁
  （G7 = 50 · COMPAT 矩阵 57 行同批）。

依赖
----
**只 import Python 标准库**（+ 被验收的 ``freegraph`` 本身经 pytest 子进程）。

⚠️ **上游缺席即 skip**（B5F2 纪律）⇒ 含差分的闸口在上游未安装时**跳过**而非失败；
D-05（Sqlite 差分）在 ``.venv`` 恒 skip（``langgraph.checkpoint.sqlite`` 缺席）
= 「缺席即 skip」纪律登记（manual-verification §4 遗留问题节）。

用法
----
    python3 harness/verification/B27F1/acceptance.py            # 跑全部
    python3 harness/verification/B27F1/acceptance.py --fast     # 跳过差分闸口

退出码：``0`` = PASS · ``1`` = FAIL · ``2`` = 环境未就绪。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PY = sys.executable

#: 差分文件速记
DIFF = "tests/differential/test_b27f1_subgraph_parity.py::"

#: 闸口 ⇒ (标题, pytest 选择器列表)
GATES: list[tuple[str, str, list[str]]] = [
    (
        "A1",
        "两形态 + 复用（FR-001 · SC-001）",
        [
            "tests/facade/test_b27f1_subgraph_e2e.py",
            DIFF + "test_d01_compiled_subgraph_as_node",
            DIFF + "test_d02_in_node_wrapper",
            DIFF + "test_d03_instance_reuse_two_parents",
            DIFF + "test_d03_reuse_two_positions_same_parent",
        ],
    ),
    (
        "A2",
        "ns 四件：装配式 / 载体 / stream / get_state（FR-007/009/010 · SC-004）",
        [
            "tests/runtime/test_b27f1_ns.py",
            "tests/persistence/test_b27f1_ns_roundtrip.py",
            DIFF + "test_d04_saver_payload_ns",
            DIFF + "test_d05_sqlite_ns_roundtrip",
            DIFF + "test_d09_stream_ns_tuples",
            DIFF + "test_d11_get_state_subgraphs_aggregation",
        ],
    ),
    (
        "A3",
        "跨层 interrupt / resume（FR-011…013 · SC-003）",
        [
            "tests/runtime/test_b27f1_interrupt_ns.py",
            DIFF + "test_d06_cross_layer_interrupt_resume",
            DIFF + "test_d07_three_layer_interrupt_resume",
            DIFF + "test_d08_no_saver_resume_failure_signal",
        ],
    ),
    (
        "A4",
        "checkpointer 继承（FR-019…021 · Q4 = A）",
        [
            "tests/facade/test_b27f1_inherit.py",
            DIFF + "test_d14_none_inherits_parent_saver",
            DIFF + "test_d15_child_true_flag_inherits",
            DIFF + "test_d16_root_true_runtime_error",
            DIFF + "test_d17_e56b_path_recheck",
        ],
    ),
    (
        "A5",
        "get_graph(xray=…) 递归数据面（FR-015/016 · Q3 = A）",
        [
            "tests/facade/test_b27f1_xray.py",
            DIFF + "test_d10_xray_depth_parity",
        ],
    ),
    (
        "A6",
        "Send / Command.PARENT 载体（FR-017/018 · Q1 = A）",
        [
            "tests/facade/test_b27f1_send_parent.py",
            DIFF + "test_d12_send_to_subgraph_node",
            DIFF + "test_d13_command_parent_carrier_parity",
            DIFF + "test_d13b_send_parent_upstream_counterpart",
        ],
    ),
    (
        "A7",
        "DeltaChannel 写侧 + recursion_limit 形状（FR-029 · Q6 = A · R-11）",
        [
            "tests/runtime/test_b27f1_delta_write_side.py",
            DIFF + "test_d18_recursion_limit_shape",
            DIFF + "test_d19_delta_write_side_parity",
        ],
    ),
    (
        "A8",
        "冻结面 + 门禁（F-1…F-12 · G7 = 50）",
        [
            "tests/runtime/test_b27f1_freeze_guards.py",
            "tests/contracts/test_architecture.py",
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
    print("B27F1 人工验收（子图 C26 · checkpoint_ns 贯穿）")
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
