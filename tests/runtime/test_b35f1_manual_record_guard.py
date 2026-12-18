# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B35F1 · 文档守卫：人工记录五段式 / 治理追认 / COMPAT 销账 / README 记录行。

⚠️ 本文件 **MUST 在 manual-verification 写就后**才加入（B21F1 B-16 教训：
提前加入 = 永久红）。守卫只判「记录在位且非占位」，MUST NOT 为转绿弱化断言。
"""

from __future__ import annotations

import re
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_RECORD = (
    _REPO_ROOT / "harness" / "verification" / "B35F1" / "manual-verification.md"
)
_ACCEPTANCE = (
    _REPO_ROOT / "harness" / "verification" / "B35F1" / "acceptance.py"
)
_COMPAT = _REPO_ROOT / "COMPAT.md"
_VERIFICATION_README = _REPO_ROOT / "harness" / "verification" / "README.md"
_EXAMPLES_README = _REPO_ROOT / "harness" / "examples" / "B21F1" / "README.md"


def _text(path: Path) -> str:
    assert path.is_file(), path
    return path.read_text(encoding="utf-8")


def test_record_has_five_sections_and_is_non_empty() -> None:
    text = _text(_RECORD)
    for section in ("## 1.", "## 2.", "## 3.", "## 4.", "## 5."):
        assert section in text, section
    assert len(text.strip()) > 3000
    assert "待填" not in text, "记录不得留占位（T032 写就义务）"


def test_record_covers_required_evidence() -> None:
    text = _text(_RECORD)
    for marker in (
        "B35F1 acceptance: PASS",
        "A1",
        "A6",
        "GAP-5",
        "专用 fan-out span",
        "5 必需键可见率 100%",
        "失败隔离",
        "零出站",
        "质量门禁 5",
        "追认",
        "B25F1",
        "Q4",
    ):
        assert marker in text, marker


def test_ratification_table_complete() -> None:
    """治理追认清单 A-1…A-5 五行在位（合入闸门 · spec tasks T032）。"""
    text = _text(_RECORD)
    for item in ("A-1", "A-2", "A-3", "A-4", "A-5"):
        assert item in text, item


def test_acceptance_script_exists_and_prints_pass() -> None:
    text = _text(_ACCEPTANCE)
    assert "B35F1 acceptance: PASS" in text
    assert "checks = " in text


def test_compat_settlement_notes_present() -> None:
    """COMPAT 销账注记（B-12 · 拆分而不删）：B34F1 精简后落在交付总账（步 15）+ 功能域 E。"""
    text = _text(_COMPAT)
    ledger = re.search(r"^## v1 完结状态\s*$(.*?)(?=^## |\Z)", text, re.S | re.M)
    assert ledger, "COMPAT.md 缺 v1 完结状态节"
    assert "B35F1 OTLP 验证" in ledger.group(1)  # 交付总账步 15 行
    assert "已交付销账" in ledger.group(1)  # 步 15 交付状态
    assert "OTLP 生产验证与三后端对接" in text  # 功能域 E 现状


def test_verification_readme_row_present() -> None:
    text = _text(_VERIFICATION_README)
    assert "B35F1/manual-verification.md" in text
    assert "B35F1 acceptance: PASS" in text


def test_examples_readme_fanout_section_present() -> None:
    """对接文档增量节（FR-008 ① · 拆分而不删）。"""
    text = _text(_EXAMPLES_README)
    for marker in (
        "5+1 键字段清单",
        "第四方通用口径",
        "as-of 2026-12-11",
        "不支持 gRPC",
        "退出码语义",
    ):
        assert marker in text, marker
