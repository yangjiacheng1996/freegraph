# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B25F1 · US4 文档守卫：迁移说明三类 + Y-01；README 收口；2026-12-18 增量守卫。"""

from __future__ import annotations

import re
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_B25F1_SPEC_DIR = _REPO_ROOT / "specs" / "b25f1-final-acceptance"
_MIGRATION = _REPO_ROOT / "harness" / "proposals" / "更名与迁移说明.md"
_README = _REPO_ROOT / "README.md"
_SPEC = _B25F1_SPEC_DIR / "spec.md"
_CONTRACT = _B25F1_SPEC_DIR / "contracts" / "docs-migration-contract.md"
_COMPAT = _REPO_ROOT / "COMPAT.md"
_ABS_COMPAT = "https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md"


def _text(path: Path) -> str:
    assert path.is_file(), path
    return path.read_text(encoding="utf-8")


def test_migration_guide_has_three_classes_and_y01() -> None:
    text = _text(_MIGRATION)
    for marker in (
        "同名直接可用",
        "同名但行为有差异",
        "需要改写",
        "Y-01",
        "Command.goto",
        "COMPAT.md",
    ):
        assert marker in text, marker
    assert _ABS_COMPAT in text or "COMPAT.md" in text


def test_readme_has_quickstart_promises_and_absolute_compat_link() -> None:
    text = _text(_README)
    for marker in (
        "## 快速上手",
        "零账号",
        "零出站",
        "零第三方运行时依赖",
        "独立实现",
        "非 LangChain Inc.",
        "## 能力 → freegraph 处置",
        _ABS_COMPAT,
    ):
        assert marker in text, marker


def test_readme_does_not_embed_full_compat_matrix() -> None:
    text = _text(_README)
    assert "18 项覆盖表" not in text
    assert "| `Command` |" not in text
    assert "| `CompiledGraph` |" not in text
    assert "| `Send` |" not in text


# ── 2026-12-18 增量守卫（A9 · FR-028 / FR-031 / SC-011）────────────────────


def test_incremental_historization_annotations_in_place() -> None:
    spec = _text(_SPEC)
    for marker in (
        "增量轮（2026-12-18）：实现落地——A6–A9 确定性档 PASS",
        "历史口径注记（2026-12-18 · 拆分而不删 · 原文保留）",
        "2026-12-18 增量替代（拆分而不删）",
        "**增量注记（2026-12-18）**",
        "## 2026-12-18 B25F1 v1.0 最终验收扩展",
    ):
        assert marker in spec, marker


def test_docs_migration_contract_has_incremental_reread() -> None:
    text = _text(_CONTRACT)
    assert "增量重读（2026-12-18" in text
    for marker in ("draw_mermaid_png", "Store", "update_state", "B34F1"):
        assert marker in text, marker


def test_compat_machine_rows_are_59() -> None:
    text = _text(_COMPAT)
    section = re.search(r"^## API 兼容矩阵\s*$(.*?)(?=^## |\Z)", text, re.S | re.M)
    assert section, "COMPAT.md 缺 API 兼容矩阵节"
    rows = re.findall(
        r"^\|\s*`([A-Za-z_][A-Za-z0-9_]*)`\s*\|", section.group(1), re.M
    )
    assert len(rows) == 59, f"机读段行数 {len(rows)} != 59"


def test_docs_stale_phrases_cleared() -> None:
    migration = _text(_MIGRATION)
    for stale in (
        "离线合法占位 PNG",
        "离线占位 PNG",
        "真实渲染归 v2",
        "v1 不支持 `Store`",
        "契约已冻结、v1 不实现",
        "v1 不支持（能力边界）",
        "v1 未提供（v2 范围）",
    ):
        assert stale not in migration, f"迁移说明残留 stale：{stale}"
    readme = _text(_README)
    for stale in (
        "`draw_mermaid_png` 仍占位到 B23F1",
        "PNG 占位渲染",
        "v1 不支持 `Store`",
        "完整 IDE 属 B26",
    ):
        assert stale not in readme, f"README 残留 stale：{stale}"


def test_b25f1_artifacts_do_not_implement_b34f1_docs() -> None:
    spec = _text(_SPEC)
    assert "文档级 owner = B34F1（步 30）" in spec
    b25f1_dir = _REPO_ROOT / "harness" / "verification" / "B25F1"
    assert not (b25f1_dir / "docs").exists()
    assert not list(b25f1_dir.glob("*.json"))
