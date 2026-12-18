# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B25F1 · SC-004 人工验收记录文档守卫。

* 常驻 CI：记录缺失 / 含占位 / 无真实轮证据 ⇒ `pytest.skip`（避免永久红 CI）；
* 发布 / 人工门禁：`B25F1_RECORD_STRICT=1` ⇒ 严格断言，无真实轮证据即失败。
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_RECORD = _REPO_ROOT / "harness" / "verification" / "B25F1" / "manual-verification.md"
_B14_RECORD = _REPO_ROOT / "harness" / "verification" / "B14F1" / "manual-verification.md"
_B14_ACCEPTANCE = _REPO_ROOT / "harness" / "verification" / "B14F1" / "acceptance.py"

_PLACEHOLDERS = ("待填", "TODO", "⬜")
_REAL_MARKERS = ("B25F1 real round", "真实模型轮", "真实轮")
_ENV_MARKERS = ("环境偏离", "environment_deviation", "凭据未配置")

#: 2026-12-18 增量轮追加前旧节的字节级 SHA-256（A-10 · 旧节不可回改）。
_OLD_SECTION_SHA256 = "3f4b21a64483c7a6feae785bb6fcf3666b4d0095858f61b6ecf746cd231dbc2e"
_INCREMENTAL_SEPARATOR = "\n---\n\n## 增量轮（2026-12-18".encode("utf-8")
_INCREMENTAL_HEADING = "## 增量轮（2026-12-18"
_INCREMENTAL_PASS_MARKER = "B25F1 real round increment: PASS"


def _strict() -> bool:
    return os.environ.get("B25F1_RECORD_STRICT") == "1"


def _gate(reason: str) -> None:
    if _strict():
        pytest.fail(reason)
    pytest.skip(reason)


def _text() -> str:
    if not _RECORD.is_file():
        _gate(f"人工验收记录不存在：{_RECORD}")
    return _RECORD.read_text(encoding="utf-8")


def _ready_text() -> str:
    text = _text()
    placeholders = [item for item in _PLACEHOLDERS if item in text]
    if placeholders:
        _gate(f"记录含占位符 {placeholders}（未收口）")
    if not any(marker in text for marker in _REAL_MARKERS):
        _gate("记录缺真实模型轮证据（仅 fake / 环境偏离）")
    if all(marker in text for marker in _ENV_MARKERS) and "B25F1 real round: PASS" not in text:
        _gate("记录只有环境偏离，缺真实模型轮 PASS 证据")
    return text


def test_record_is_complete() -> None:
    text = _ready_text()
    for section in ("## 1.", "## 2.", "## 3.", "## 4.", "## 5."):
        assert section in text, section
    for attachment in ("附件 1", "附件 2", "附件 3"):
        assert attachment in text, attachment
    assert len(text.strip()) > 1000


def test_record_covers_required_evidence() -> None:
    text = _ready_text()
    for marker in (
        "B15F1",
        "B16F1",
        "B20F1",
        "B20F2",
        "B21F1",
        "B23F1",
        "B24F1",
        "B14F1",
        "Y-01",
        "官方直连",
        "兼容网关",
    ):
        assert marker in text, marker
    assert "harness/verification/B14F1/manual-verification.md" in text
    assert "harness/verification/B14F1/acceptance.py" in text


def test_record_does_not_substitute_expected_for_actual() -> None:
    text = _ready_text()
    actual = text.split("## 3.", 1)[-1].split("## 4.", 1)[0]
    conclusion = text.split("## 4.", 1)[-1].split("## 5.", 1)[0]
    for section in (actual, conclusion):
        stripped = section.strip()
        assert stripped not in {"符合预期", "未验证", "符合预期。", "未验证。"}
        assert not stripped.startswith("符合预期")
        assert not stripped.startswith("未验证")


def test_record_legacy_issues_non_empty() -> None:
    text = _ready_text()
    legacy = text.split("## 5.", 1)[-1].split("## 附件", 1)[0]
    assert legacy.strip()
    assert "Y-01" in legacy


# ── 2026-12-18 增量轮守卫（T074 · A-10 旧节字节级不变 + A10 增量证据）────


def _incremental_section() -> str:
    raw = _RECORD.read_bytes()
    if _INCREMENTAL_SEPARATOR not in raw:
        _gate("增量新节缺失（2026-12-18 增量轮未追加）")
    return raw.split(_INCREMENTAL_SEPARATOR, 1)[1].decode("utf-8")


def test_incremental_old_section_bytes_unchanged() -> None:
    """A-10：2026-11-26 已签署旧节字节级不变；新节只追加。"""
    raw = _RECORD.read_bytes()
    assert _INCREMENTAL_SEPARATOR in raw, "增量新节缺失"
    old = raw.split(_INCREMENTAL_SEPARATOR, 1)[0]
    assert hashlib.sha256(old).hexdigest() == _OLD_SECTION_SHA256


def test_incremental_section_has_five_elements_and_evidence() -> None:
    """增量新节：五要素 + 四段证据 + GAP-5 销账记录（环境偏离或 PASS 均须显式）。"""
    section = _incremental_section()
    for marker in ("### 1.", "### 2.", "### 3.", "### 4.", "### 5."):
        assert marker in section, marker
    for marker in ("subgraph", "store_realdb", "otlp", "policies", "GAP-5 销账记录"):
        assert marker in section, marker
    assert len(section.strip()) > 500
    if _INCREMENTAL_PASS_MARKER not in section:
        # 环境偏离路径：必须写明已完成 / 未完成范围 + 增量验收阻断（MUST NOT 冒充通过）
        for marker in ("环境偏离", "已完成", "未完成", "未通过"):
            assert marker in section, marker
        assert "B25F1 real round increment: ENV" in section


def test_incremental_real_round_closed() -> None:
    """严格门禁：增量真实轮 PASS 证据存在性（常驻 CI 在新节未收口时 skip · v1.13.0）。"""
    section = _incremental_section()
    if _INCREMENTAL_PASS_MARKER not in section:
        _gate(
            "增量真实模型轮未执行（仅环境偏离，Q3=B 增量验收阻断）——"
            "配置凭据后运行 real_round_increment.py 并更新增量新节"
        )
    for marker in ("subgraph", "store_realdb", "otlp", "policies", "GAP-5 销账记录"):
        assert marker in section, marker
    assert "环境偏离：\n\n- 无" in section or "环境偏离：" in section
