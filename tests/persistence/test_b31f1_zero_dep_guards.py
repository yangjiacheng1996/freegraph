# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B31F1 · 商标 + 零依赖守卫（T049 · SC-013 · KR-12）。

① 本 feature 全部新文件 AST 无 ``orjson`` / ``sqlite_vec`` / ``langchain*`` /
``langgraph*`` / ``langsmith`` import；
② ``persistence`` 层全文无上游包名字面量（B14F1 X-09 门禁同口径 —— 该门禁
glob ``persistence/*.py`` 已自动覆盖新文件 · 本守卫双保险）；
③ SQL 用户函数注册名 = ``_freegraph_namespace_match``（P-29 商标改名）。
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "freegraph"

NEW_FILES = [
    SRC / "contracts" / "store.py",
    SRC / "persistence" / "store.py",
    SRC / "persistence" / "sqlite_store.py",
    SRC / "runtime" / "_store_context.py",
]

BANNED_IMPORT_ROOTS = ("langchain", "langgraph", "langsmith", "orjson", "sqlite_vec")


class TestZeroDependencyImports:
    """① AST import 扫描（全部新文件）。"""

    @pytest.mark.parametrize("path", NEW_FILES, ids=lambda p: p.name)
    def test_no_banned_imports(self, path: Path) -> None:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            modules: list[str] = []
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module]
            for m in modules:
                root = m.split(".")[0]
                assert root not in BANNED_IMPORT_ROOTS, f"{path}: banned import {m}"


class TestPersistenceLayerPurity:
    """② persistence 层全文门禁（双保险 · B14F1 既有门禁 glob 已覆盖）。"""

    @pytest.mark.parametrize(
        "name", ["store.py", "sqlite_store.py", "__init__.py"]
    )
    def test_no_upstream_package_literals(self, name: str) -> None:
        src = (SRC / "persistence" / name).read_text(encoding="utf-8")
        for banned in ("langgraph", "langchain", "langsmith", "orjson", "sqlite_vec"):
            assert banned not in src, f"persistence/{name}: banned literal {banned}"


class TestTrademarkRename:
    """③ SQL 用户函数注册名（P-29）。"""

    def test_ns_match_function_constant(self) -> None:
        from freegraph.persistence.sqlite_store import NS_MATCH_FUNCTION

        assert NS_MATCH_FUNCTION == "_freegraph_namespace_match"

    def test_function_actually_registered_and_working(self) -> None:
        """行为面：通配 prefix 匹配经用户函数生效（注册名可工作的间接判据）。"""
        import sqlite3

        from freegraph.contracts import ListNamespacesOp, MatchCondition
        from freegraph.persistence import SqliteStore

        conn = sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
        store = SqliteStore(conn)
        store.setup()
        store.put(("a", "v1"), "k", {"v": 1})
        store.put(("a", "v2"), "k", {"v": 1})
        hits = store.batch(
            [
                ListNamespacesOp(
                    match_conditions=(MatchCondition("prefix", ("a", "*")),)
                )
            ]
        )[0]
        assert hits == [("a", "v1"), ("a", "v2")]
        conn.close()
