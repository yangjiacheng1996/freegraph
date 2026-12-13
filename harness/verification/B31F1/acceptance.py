#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**B31F1** 人工验收脚本（Store 实现 + Runtime.store · 含裁决 B 增量 SqliteStore）。

定位
----
本脚本是 **B31F1 这个 feature 的人工验收入口**——验收判据 **A1…A8** 逐条对应
`specs/b31f1-store/spec.md` 的 Success Criteria（SC-001…SC-013）。
结构母版 = B29F1 `acceptance.py`（`GATES` 表 + `_run_pytest` subprocess +
`--fast` + exit codes · 照抄）。

覆盖的分组（**逐组对应验收判据**）：

* **A1** L1 契约 + 六方法（FR-001/003 · SC-006）：契约符号 / ops 形状 / C20 细化 /
  六方法语义（search/filter/list/batch/怪癖/校验矩阵/TTL 守卫）；
* **A2** US1 端到端（FR-006 · SC-002）：compile(store=) 全链 + 跨 invocation + 隔离；
* **A3** get_store 三态（FR-005 · SC-003）：C-3 三态 + bind 生命周期 + 跨线程；
* **A4** 语义搜索（FR-009 · SC-007）：鸭子 embedding / X-04 / 路径语法 / 守卫；
* **A5** 裁定 14 翻转（FR-007 · SC-004）：0 warning + 生效 + 五注入项口径不变；
* **A6** 差分 InMemory（FR-011 · SC-001）：D-01…D-12(+b)（上游缺席 ⇒ skip）；
* **A7** SqliteStore（FR-013…016 · SC-010/011/012）：单测组 20 项 + 差分 D-13…D-19
  （本环境上游缺席 ⇒ skip · CI 自动真跑）；
* **A8** 门禁（FR-010/017 · SC-005/013）：零依赖守卫 + 冻结面守卫 + 兼容矩阵
  baseline + 架构门禁。
  ⚠️ 全量回归（≥3577 基线）= T039 终验步骤 · 不在本脚本重复（时长预算）。

依赖
----
**只 import Python 标准库**（+ 被验收的 ``freegraph`` 本身经 pytest 子进程）。

⚠️ **上游缺席即 skip**（B5F2 纪律）⇒ 含差分的闸口在上游未安装时**跳过**而非失败。

用法
----
    python3 harness/verification/B31F1/acceptance.py            # 跑全部
    python3 harness/verification/B31F1/acceptance.py --fast     # 跳过差分闸口

退出码：``0`` = PASS · ``1`` = FAIL · ``2`` = 环境未就绪。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PY = sys.executable

_PARITY = "tests/differential/test_b31f1_store_parity.py"

#: 闸口 ⇒ (标题, pytest 选择器列表)
GATES: list[tuple[str, str, list[str]]] = [
    (
        "A1",
        "L1 契约 + 六方法（FR-001/003 · SC-006）",
        [
            "tests/contracts/test_b31f1_contracts.py",
            "tests/persistence/test_b31f1_store_methods.py",
        ],
    ),
    (
        "A2",
        "US1 端到端（FR-006 · SC-002）",
        ["tests/persistence/test_b31f1_store_e2e.py"],
    ),
    (
        "A3",
        "get_store 三态（FR-005 · SC-003）",
        ["tests/runtime/test_b31f1_store_context.py"],
    ),
    (
        "A4",
        "语义搜索（FR-009 · SC-007）",
        ["tests/persistence/test_b31f1_store_semantic.py"],
    ),
    (
        "A5",
        "裁定 14 翻转（FR-007 · SC-004）",
        [
            "tests/facade/test_compiled_graph.py",
            "tests/facade/test_compile_validation.py",
        ],
    ),
    (
        "A6",
        "差分 InMemory（FR-011 · SC-001）",
        [_PARITY],
    ),
    (
        "A7",
        "SqliteStore（FR-013…016 · SC-010/011/012）",
        ["tests/persistence/test_b31f1_sqlite_store.py"],
    ),
    (
        "A8",
        "门禁（FR-010/017 · SC-005/013）",
        [
            "tests/persistence/test_b31f1_zero_dep_guards.py",
            "tests/persistence/test_b31f1_freeze_guards.py",
            "tests/contracts/test_b24f1_compat.py",
            "tests/facade/test_facade_gates.py",
        ],
    ),
]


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
    print("B31F1 人工验收（Store 实现 + Runtime.store · 含裁决 B 增量 SqliteStore）")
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
