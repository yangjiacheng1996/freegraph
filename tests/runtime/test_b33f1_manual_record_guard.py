# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · 人工验证记录守卫。"""

from __future__ import annotations

from pathlib import Path

_SECTIONS = (
    "## 1. 验证环境",
    "## 2. 验证步骤",
    "## 3. 实际输出",
    "## 4. 结论",
    "## 5. 遗留问题",
)


def test_manual_record_is_complete(repo_root: Path) -> None:
    path = repo_root / "harness" / "verification" / "B33F1" / "manual-verification.md"
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    for section in _SECTIONS:
        assert section in text, section
    for item in ("A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9"):
        assert item in text, item
    assert "B33F1 acceptance: PASS" in text
