# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · 离线 / 零环境 / 零文件副作用。"""

from __future__ import annotations

import ast
from pathlib import Path
import socket

from freegraph.contracts.graph import Graph
from freegraph.rendering import render_png, render_svg


def _rendering_dir() -> Path:
    import freegraph.rendering as rendering

    return Path(rendering.__file__).resolve().parent


def test_render_is_offline(monkeypatch, full_graph: Graph, tmp_path: Path) -> None:
    calls = 0

    def _guard(*_args: object, **_kwargs: object) -> object:
        nonlocal calls
        calls += 1
        raise AssertionError("渲染器尝试出站")

    monkeypatch.setattr(socket, "socket", _guard)
    monkeypatch.chdir(tmp_path)
    svg = render_svg(full_graph)
    png = render_png(full_graph)
    assert svg.startswith("<svg")
    assert png.startswith(b"\x89PNG")
    assert calls == 0
    assert list(tmp_path.iterdir()) == []


def test_static_scan_for_forbidden_modules() -> None:
    forbidden_roots = {
        "socket",
        "http",
        "urllib",
        "requests",
        "httpx",
        "subprocess",
        "fontTools",
        "PIL",
        "matplotlib",
    }
    forbidden_names = {"environ", "getenv", "environb"}
    violations: list[str] = []
    for path in sorted(_rendering_dir().rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split(".")[0] in forbidden_roots:
                        violations.append(f"{path}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                root = (node.module or "").split(".")[0]
                if root in forbidden_roots:
                    violations.append(f"{path}: from {node.module}")
            elif isinstance(node, ast.Attribute):
                if (
                    node.attr in forbidden_names
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "os"
                ):
                    violations.append(f"{path}: os.{node.attr}")
            elif isinstance(node, ast.Name) and node.id in forbidden_names:
                violations.append(f"{path}: name {node.id}")
    assert violations == []
