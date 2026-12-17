# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B21F1 · SC-010 文档守卫：人工记录 / B25F1 承接 / README / 示例 README。"""

from __future__ import annotations

from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_RECORD = _REPO_ROOT / "harness" / "verification" / "B21F1" / "manual-verification.md"
_ACCEPTANCE = _REPO_ROOT / "harness" / "verification" / "B21F1" / "acceptance.py"
_B25F1 = _REPO_ROOT / "harness" / "features" / "B25F1_双跑验收与迁移说明.md"
_README = _REPO_ROOT / "README.md"
_EXAMPLES_README = _REPO_ROOT / "harness" / "examples" / "B21F1" / "README.md"


def _text(path: Path) -> str:
    assert path.is_file(), path
    return path.read_text(encoding="utf-8")


def test_record_has_five_sections_and_is_non_empty() -> None:
    text = _text(_RECORD)
    for section in ("## 1.", "## 2.", "## 3.", "## 4.", "## 5."):
        assert section in text, section
    assert len(text.strip()) > 1000
    assert "待填" not in text


def test_record_covers_required_evidence() -> None:
    text = _text(_RECORD)
    for marker in (
        "B21F1 acceptance: PASS",
        "显式端点",
        "最小 gRPC",
        "默认关闭",
        "失败隔离",
        "三示例",
        "protobuf",
        "质量门禁 5",
        "发起者书面追认",
        "B25F1",
    ):
        assert marker in text, marker


def test_acceptance_script_exists() -> None:
    assert _ACCEPTANCE.is_file()
    assert "B21F1 acceptance: PASS" in _text(_ACCEPTANCE)


def test_b25f1_downstream_clause_is_wired() -> None:
    text = _text(_B25F1)
    assert "下游承接（B21F1" in text
    assert "OTLP" in text
    assert "OtlpExporter" in text


def test_readme_and_examples_readme_markers() -> None:
    readme = _text(_README)
    for marker in ("OTLP 导出（B21F1", "freegraph[otlp]", "无默认推荐"):
        assert marker in readme, marker
    examples = _text(_EXAMPLES_README)
    for marker in (
        "能力分工 / 重叠",
        "无默认推荐",
        "OpenLIT 旧路径 404",
        "docs.openlit.io",
        "as-of",
        "HTTP exporter 是**用户侧依赖**",
        "只连不嵌",
    ):
        assert marker in examples, marker


def test_incremental_section_and_sc017_evidence() -> None:
    """B21F1 增量（2026-12-17）· SC-017 守卫（记录写就后加入 · B-16 先例）。

    二选一终态均可判定（FR-043 纪律 · 不永久红）：
    - **真跑证据**：`§6-5` LangFuse 证据段非空（`trace_id` / span 数 / `确认方式` 标记）；
    - **兜底追认**：原因 + 替代证据 + 待补验证项 + 发起者追认 四标记齐全。
    """
    text = _text(_RECORD)
    assert "## 6. 2026-12-17 增量节" in text
    section = text.split("## 6. 2026-12-17 增量节", 1)[1]

    evidence_markers = ("trace_id", "observations", "确认方式")
    has_evidence = (
        "### 6-5" in section
        and "LangFuse" in section
        and all(marker in section for marker in evidence_markers)
    )
    fallback_markers = ("原因", "替代证据", "待补验证项", "发起者追认")
    has_fallback = all(marker in section for marker in fallback_markers)
    assert has_evidence or has_fallback, (
        "SC-017：§6-5 须含 LangFuse 真实例证据标记"
        "（trace_id / observations / 确认方式）或兜底追认四件套"
    )
