# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · 包内字体资产 / 打包边界。"""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path
import tomllib


def test_font_assets_are_importable_package_data() -> None:
    assets = files("freegraph.rendering._assets")
    assert assets.joinpath("__init__.py").is_file()
    atlas = assets.joinpath("font_atlas.bin")
    assert atlas.is_file()
    assert atlas.stat().st_size > 1_000_000
    assert assets.joinpath("LICENSE-DroidSansFallback.txt").is_file()
    assert assets.joinpath("LICENSE-DroidSans.txt").is_file()
    assert assets.joinpath("LICENSE-Baekmuk.txt").is_file()


def test_source_fonts_live_outside_the_package(repo_root: Path) -> None:
    assert (repo_root / "harness" / "assets" / "fonts" / "DroidSans.ttf").is_file()
    assert (
        repo_root / "harness" / "assets" / "fonts" / "DroidSansFallbackFull.ttf"
    ).is_file()
    assert (repo_root / "harness" / "assets" / "fonts" / "Baekmuk-dotum.ttf").is_file()
    assert not (repo_root / "src" / "freegraph" / "rendering" / "_assets" / "DroidSans.ttf").exists()


def test_manifest_includes_package_and_excludes_harness(repo_root: Path) -> None:
    data = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    wheel = data["tool"]["hatch"]["build"]["targets"]["wheel"]
    sdist = data["tool"]["hatch"]["build"]["targets"]["sdist"]
    assert wheel["packages"] == ["src/freegraph"]
    assert "src/freegraph" in sdist["only-include"]
    assert not any("harness" in item for item in sdist["only-include"])
