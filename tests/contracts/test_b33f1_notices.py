# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · 字体资产归属与许可证。"""

from __future__ import annotations

from pathlib import Path


def test_font_families_are_registered(repo_root: Path) -> None:
    text = (repo_root / "THIRD_PARTY_NOTICES").read_text(encoding="utf-8")
    for needle in (
        "Droid Sans Fallback",
        "Droid Sans",
        "Baekmuk",
        "Apache-2.0",
        "BSD",
        "Google",
        "Kim Jeong-hwan",
    ):
        assert needle in text, needle


def test_license_texts_exist(repo_root: Path) -> None:
    package = repo_root / "src" / "freegraph" / "rendering" / "_assets"
    for name in (
        "LICENSE-DroidSansFallback.txt",
        "LICENSE-DroidSans.txt",
        "LICENSE-Baekmuk.txt",
    ):
        assert (package / name).is_file(), name
        assert (repo_root / "harness" / "assets" / "fonts" / name).is_file(), name
