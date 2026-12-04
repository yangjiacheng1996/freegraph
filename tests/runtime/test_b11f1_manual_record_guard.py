# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B11F1 · **人工验证记录守卫**（SC-017 / SC-020 · T107）。

**判据**：

* `harness/verification/B11F1/manual-verification.md` **存在**且**五段式**齐全
  （环境 / 步骤 / 实际输出 / 结论 / 遗留问题）；
* **来源覆盖表逐项**：`A1–A3` + `SC-001…SC-029` + `FR-001…FR-033` **每项一行**
  （按区间概括视为**不合格**）；覆盖率 == **100%**（无来源项数 == 0）；
* 含「判定覆盖偏离登记」小节（宪法 v1.13.0 迁移条款）；
* 含**发起者追认**文字；**不含「待填」**。
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MANUAL = ROOT / "harness" / "verification" / "B11F1" / "manual-verification.md"

REQUIRED_SECTIONS = ("## 环境", "## 步骤", "## 实际输出", "## 结论", "## 遗留问题")


def _read() -> str:
    assert MANUAL.exists(), "manual-verification.md 缺失"
    return MANUAL.read_text(encoding="utf-8")


def test_five_section_structure_is_complete() -> None:
    """五段式小节齐全（原则 V · SC-017）。"""
    text = _read()
    missing = [s for s in REQUIRED_SECTIONS if s not in text]
    assert not missing, f"缺少小节：{missing}"


def test_source_coverage_table_is_per_item() -> None:
    """来源覆盖表 MUST 逐项：A1–A3 + SC-001…SC-029 + FR-001…FR-033 每项一行。"""
    text = _read()
    section = text.split("## 来源覆盖表", 1)
    assert len(section) == 2, "缺少「## 来源覆盖表」小节"
    body = section[1]

    expected = [f"FR-0{i:02d}" for i in range(1, 34)]
    expected += [f"SC-0{i:02d}" for i in range(1, 30)]
    expected += ["A1", "A2", "A3"]

    row_keys = set()
    for match in re.finditer(r"^\|\s*([A-Za-z0-9\-]+)\s*\|", body, re.M):
        row_keys.add(match.group(1))

    missing = [key for key in expected if key not in row_keys]
    assert not missing, f"来源覆盖表缺少逐项行：{missing}"

    # 按区间概括视为不合格：不得出现「SC-001…SC-022」式的合并行作为唯一覆盖
    assert not re.search(r"^\|\s*SC-001…SC-0\d+\s*\|", body, re.M), (
        "来源覆盖表存在区间概括行（SC-017：按区间概括视为不合格）"
    )


def test_coverage_is_complete_and_no_todo_markers() -> None:
    """覆盖率 == 100%（无来源项数 == 0）；不含「待填」。"""
    text = _read()
    assert "65/65 = 100%" in text, "缺少覆盖率 100% 的收口声明"
    assert "待填" not in text, "人工验证记录不得含「待填」"


def test_judgment_coverage_deviation_is_registered() -> None:
    """宪法 v1.13.0 迁移条款：判定覆盖偏离 MUST 显式登记。"""
    text = _read()
    assert "判定覆盖偏离登记" in text
    assert "test_b11f1_manual_record_guard.py" in text


def test_initiator_ratification_is_present() -> None:
    """发起者追认文字（F-1…F-14 · 唯一一次）MUST 落在同一文件。"""
    text = _read()
    assert "发起者追认" in text
    assert "杨家成" in text
    assert "F-1…F-14" in text or "F-1" in text
    # 本 feature 不发起第二次破冻面追认（SC-020）
    assert (
        "不发起第二次破冻面追认" in text
        or "不构成第二次破冻面追认" in text
        or "不再发起第二次追认" in text
    ), "缺少「不发起第二次破冻面追认」的声明"


@pytest.mark.parametrize("owner", ["B27F1", "B29F1", "B30F1", "B34F1", "B35F1"])
def test_v1_gap_owners_are_recorded(owner: str) -> None:
    """SC-028：v1 缺口逐条有 owner（无 v2）。"""
    text = _read()
    assert owner in text, f"manual-verification.md 缺少 v1 owner {owner}"
