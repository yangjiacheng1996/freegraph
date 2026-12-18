# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B30F1 · 红线守卫（零依赖 / 零出站 / 零悬挂 / 公开面）。"""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

import freegraph.contracts as contracts
import freegraph.graph as facade

_ROOT = Path(__file__).resolve().parents[2]
_SRC = _ROOT / "src" / "freegraph"


def test_dependencies_empty_and_no_new_extras() -> None:
    data = tomllib.loads((_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["dependencies"] == []
    extras = data["project"].get("optional-dependencies", {})
    assert set(extras) <= {"otlp", "differential", "dev"}


def test_public_async_symbols_exported() -> None:
    for name in (
        "AsyncGraphRunStream",
        "NodeCancelledError",
    ):
        assert name in contracts.__all__
    import freegraph.persistence as persistence

    for name in ("AsyncSqliteSaver", "AsyncSqliteStore"):
        assert name in persistence.__all__
    assert len(facade.__all__) == 11


def test_src_imports_only_stdlib_and_freegraph() -> None:
    stdlib_roots = {
        "abc", "asyncio", "collections", "concurrent", "contextlib",
        "contextvars", "copy", "dataclasses", "datetime", "enum", "functools",
        "hashlib", "inspect", "itertools", "json", "logging", "math", "os",
        "pathlib", "pickle", "random", "re", "sqlite3", "struct", "sys",
        "threading", "time", "typing", "uuid", "warnings", "weakref",
        "base64", "zlib", "io", "string", "textwrap", "traceback", "types",
        "__future__", "importlib", "signal", "atexit", "heapq", "bisect",
        "shutil", "tempfile", "unicodedata", "decimal", "fractions", "numbers",
        "operator", "statistics", "queue", "subprocess", "urllib", "socket",
        "email", "http", "secrets", "hmac", "fnmatch", "glob", "array",
        "numbers", "graphlib", "tokenize", "ast", "copyreg",
    }
    for path in _SRC.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            roots = []
            if isinstance(node, ast.Import):
                roots = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                roots = [node.module.split(".")[0]]
            for root in roots:
                if "otlp" in path.name:
                    continue  # B21F1 既有 [otlp] 可选 extra（唯一具名例外 · 惰性/可选导入）
                assert root in stdlib_roots or root == "freegraph", (
                    f"{path.name} imports {root}"
                )
