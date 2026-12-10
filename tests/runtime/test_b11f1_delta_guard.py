# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B11F1 · **delta 守卫**（SC-029 · T107）—— 2026-12-04 增量的文件 / 内容 / 状态守卫。

**判据**（spec SC-029 / FR-033）：

* §F 回溯修订登记的文件**存在**且含**必需内容**（Q1–Q8 · PR-15 owner · GAP-1…GAP-5）；
* `tasks.md` 的 **T096–T106 必须 `[X]`**（T107 自身运行中**不判红**）；
* **MUST NOT** 以审计 / 写记录任务代替本守卫（本文件就是可执行判定）。
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC_DIR = ROOT / "specs" / "b11f1-send-fanout"


def _read(path: Path) -> str:
    assert path.exists(), f"缺失文件：{path.relative_to(ROOT)}"
    return path.read_text(encoding="utf-8")


def test_delta_contracts_carry_required_content() -> None:
    """§F F-17 / F-18：本 feature 契约含描述符 / timeout / 23 符号 / P-15 / P-16。"""
    send = _read(SPEC_DIR / "contracts" / "send-contract.md")
    for needle in ("fan-out 描述符", "producer_task_id", "send_index", "timeout",
                   "list[Send]", "23"):
        assert needle in send, f"send-contract.md 缺少 {needle!r}"

    parity = _read(SPEC_DIR / "contracts" / "upstream-parity.md")
    for needle in ("P-15", "P-16", "X-5", "SAME", "D-145", "D-147"):
        assert needle in parity, f"upstream-parity.md 缺少 {needle!r}"
    # X-5 已关闭（不再是现行分叉）
    assert "已关闭" in parity


def test_downstream_contracts_carry_fanout_field() -> None:
    """§F F-27…F-31：下游契约已登记 fan-out 字段 / OTLP 映射（代码归各 owner）。"""
    b19_spec = _read(ROOT / "specs" / "b19f1-tracesink-current-span" / "spec.md")
    assert "fanout" in b19_spec
    b19_contract = _read(
        ROOT / "specs" / "b19f1-tracesink-current-span"
        / "contracts" / "trace-record-contract.md"
    )
    assert "fanout" in b19_contract and "14" in b19_contract
    b20f1 = _read(
        ROOT / "specs" / "b20f1-local-trace-jsonl" / "contracts"
        / "jsonl-record-contract.md"
    )
    assert "fanout" in b20f1
    b20f2 = _read(
        ROOT / "specs" / "b20f2-trace-query-sqlite" / "contracts"
        / "query-api-contract.md"
    )
    assert "fanout" in b20f2
    b21 = _read(
        ROOT / "specs" / "b21f1-otlp-export" / "contracts"
        / "span-to-otlp-mapping-contract.md"
    )
    assert "freegraph.fanout" in b21
    b18 = _read(ROOT / "specs" / "b18f1-span-production" / "spec.md")
    assert "B35F1" in b18 or "fan-out" in b18


def test_public_api_files_carry_current_baselines() -> None:
    """§F F-19 / F-20：B2F1 = 27 符号 + 七形态；B2F2 = 门面 10（⚠️ 2026-12-06 B2F2 增量 · R2；此前 23 / 8）。"""
    b2f1 = _read(
        ROOT / "specs" / "b2f1-contracts-protocols" / "contracts" / "public-api.md"
    )
    assert "恰好 30 个" in b2f1  # ⚠️ 2026-12-10 B8F2 增量基线更新（29 → 30 · 裁定 14 / T-8；此前「恰好 29 个」= B7F3 时点值 · 27 = B2F2 时点值 · 文档历史注记中仍在）
    assert "list[Send]" in b2f1
    b2f2 = _read(
        ROOT / "specs" / "b2f2-public-api-facade" / "contracts" / "facade-api.md"
    )
    assert "恰好 10 个" in b2f2  # ⚠️ 2026-12-06 B2F2 增量基线更新（原「恰好 8 个」）


def test_compat_matrix_records_contract_not_landed() -> None:
    """§F F-21 / F-32：COMPAT 记录「契约已登记；实现待 T097/T098」而非「已落地」。"""
    compat = _read(ROOT / "COMPAT.md")
    assert "契约已登记" in compat
    assert "导出描述符已落地" not in compat


def test_spec_delta_sections_complete() -> None:
    """spec 含 FR-025…FR-033 / SC-023…SC-029 / GAP-1…GAP-5 与 v1 owner。"""
    spec = _read(SPEC_DIR / "spec.md")
    for i in range(25, 34):
        assert f"FR-0{i}" in spec, f"spec 缺少 FR-0{i}"
    for i in range(23, 30):
        assert f"SC-0{i}" in spec, f"spec 缺少 SC-0{i}"
    for gap in ("GAP-1", "GAP-2", "GAP-3", "GAP-4", "GAP-5"):
        assert gap in spec, f"spec 缺少 {gap}"
    for owner in ("B27F1", "B29F1", "B30F1", "B34F1", "B35F1"):
        assert owner in spec, f"spec 缺少 v1 owner {owner}"


def test_data_model_and_quickstart_carry_delta() -> None:
    """§F F-26：data-model §8（I-EXPORT / V-22…V-24）与 quickstart §12 已更新。"""
    data_model = _read(SPEC_DIR / "data-model.md")
    for needle in ("I-EXPORT-1", "I-EXPORT-2", "I-EXPORT-3", "I-EXPORT-4",
                   "I-EXPORT-5", "I-EXPORT-6", "V-22", "V-23", "V-24"):
        assert needle in data_model, f"data-model.md 缺少 {needle!r}"
    quickstart = _read(SPEC_DIR / "quickstart.md")
    assert "## 12" in quickstart


def test_parity_probe_has_delta_scenarios() -> None:
    """§F F-24：parity_probe.py 含 D-29…D-37 与 D-145…D-147（不重编号）。"""
    probe = _read(ROOT / "tests" / "differential" / "parity_probe.py")
    for needle in ("D-29", "D-37", "D-145", "D-146", "D-147"):
        assert needle in probe, f"parity_probe.py 缺少 {needle!r}"
    # 编号纪律：不得复用 D-38…D-40 作为本 feature delta
    assert "D-145 · Send(timeout=1.5)" in probe


def test_manual_verification_records_q1_to_q8_and_gaps() -> None:
    """§F F-22：manual-verification.md 含 Q1–Q8 决策记录与 GAP owner。"""
    manual = _read(ROOT / "harness" / "verification" / "B11F1"
                   / "manual-verification.md")
    for needle in ("Q1", "Q5", "Q6", "Q7", "Q8", "GAP-1", "GAP-5",
                   "B27F1", "B29F1", "B30F1", "B34F1", "B35F1"):
        assert needle in manual, f"manual-verification.md 缺少 {needle!r}"


def test_task_status_t096_to_t106_are_done() -> None:
    """SC-029：T096–T106 必须 `[X]`（T107 自身运行中不判红）。"""
    tasks = _read(SPEC_DIR / "tasks.md")
    status: dict[int, str] = {}
    for match in re.finditer(r"^- \[([ X])\] T(\d{3})", tasks, re.M):
        status[int(match.group(2))] = match.group(1)
    not_done = [
        tid for tid in range(96, 107)
        if status.get(tid) not in ("X", "x")
    ]
    assert not not_done, f"T096–T106 未完成：{not_done}"
