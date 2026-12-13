# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B31F1 · US3 语义搜索测试（T022）—— 鸭子 embedding 最小面（Q3 = A）。

判据：spec FR-009 / SC-007 · C-6 · X-01（鸭子边界）/ X-04（query 无 index
显式失败 STRICTER）· 上游 ``stores.md`` §Semantic search 语义对位 ·
路径语法 Q-12（``a.b`` / ``arr[0]`` / ``arr[-1]`` / ``arr[*]``）。
"""

from __future__ import annotations

import ast
import warnings
from pathlib import Path

import pytest

from freegraph.persistence import InMemoryStore

REPO_SRC = Path(__file__).resolve().parents[2] / "src" / "freegraph"

#: 确定性 fake embedding（双侧差分 D-12 同款 · 长度基向量）
def fake_embed(texts: list[str]) -> list[list[float]]:
    return [[float(len(t)), 1.0] for t in texts]


def _indexed_store() -> InMemoryStore:
    return InMemoryStore(index={"embed": fake_embed, "fields": ["$"], "dims": 2})


class TestDuckEmbeddingSearch:
    """鸭子 callable 全链：put 向量化 + search(query) 相似度排序。"""

    def test_put_vectorizes_and_query_ranks(self) -> None:
        s = InMemoryStore(index={"embed": fake_embed, "fields": ["text"], "dims": 2})
        s.put(("q",), "a", {"text": "hello"})
        s.put(("q",), "b", {"text": "hello world"})
        ranked = s.search(("q",), query="hello", limit=10)
        assert len(ranked) == 2
        assert all(r.score is not None for r in ranked)
        # fields=["text"] ⇒ 嵌入文本 = 裸值："hello"（len 5）与 query 向量
        # [5,1] 完全同向 ⇒ score = 1.0（"hello world" [11,1] 次之）
        assert ranked[0].key == "a"
        assert ranked[0].score == pytest.approx(1.0, rel=1e-6)
        assert ranked[1].score < ranked[0].score

    def test_query_without_index_raises_x04(self) -> None:
        """X-04（STRICTER）：query 无 index ⇒ 显式失败（上游静默忽略是对位反例）。"""
        s = InMemoryStore()
        with pytest.raises(ValueError, match="requires a store configured"):
            s.search(("q",), query="hello")

    def test_query_without_index_via_batch_raises_x04(self) -> None:
        """X-04 同口径：batch 直落 SearchOp(query=...) 亦显式失败。"""
        from freegraph.contracts import SearchOp

        s = InMemoryStore()
        with pytest.raises(ValueError, match="requires a store configured"):
            s.batch([SearchOp(("q",), query="hello")])

    def test_index_false_item_not_indexed(self) -> None:
        s = _indexed_store()
        s.put(("q",), "a", {"text": "hello"})
        s.put(("q",), "b", {"text": "hello"}, index=False)
        # b 不向量化 ⇒ query 检索走 scoreless 补位（score None）
        ranked = s.search(("q",), query="hello", limit=10)
        scores = {r.key: r.score for r in ranked}
        assert scores["a"] is not None
        assert scores["b"] is None

    def test_index_list_paths(self) -> None:
        """``index=["field"]`` 路径索引（仅该字段参与向量化）。"""
        s = InMemoryStore(index={"embed": fake_embed, "dims": 2})
        s.put(("q",), "a", {"title": "hello", "body": "ignored-long-body"})
        ranked = s.search(("q",), query="hello", limit=10)
        assert len(ranked) == 1
        assert ranked[0].score is not None


class TestPathSyntax:
    """路径语法（Q-12 · ``get_text_at_path`` 纯标准库照抄面）。"""

    def test_dotted_and_array_paths(self) -> None:
        from freegraph.persistence.store import get_text_at_path, tokenize_path

        obj = {
            "meta": {"title": "T"},
            "arr": [10, 20, 30],
        }
        assert get_text_at_path(obj, "meta.title") == ["T"]
        assert get_text_at_path(obj, "arr[0]") == ["10"]
        assert get_text_at_path(obj, "arr[-1]") == ["30"]
        assert get_text_at_path(obj, "arr[*]") == ["10", "20", "30"]
        assert get_text_at_path(obj, "$") == [
            __import__("json").dumps(obj, sort_keys=True, ensure_ascii=False)
        ]
        assert tokenize_path("a.b[0]") == ["a", "b", "[0]"]


class TestZeroLangchainGuard:
    """③ 零 ``langchain*`` import 守卫（AST 扫描本 feature 新文件 · SC-007/013 邻接）。"""

    def test_no_langchain_or_langgraph_imports(self) -> None:
        banned_prefixes = ("langchain", "langgraph", "langsmith", "orjson", "sqlite_vec")
        files = [
            REPO_SRC / "contracts" / "store.py",
            REPO_SRC / "persistence" / "store.py",
            REPO_SRC / "runtime" / "_store_context.py",
        ]
        for f in files:
            tree = ast.parse(f.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                modules: list[str] = []
                if isinstance(node, ast.Import):
                    modules = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    modules = [node.module]
                for m in modules:
                    root = m.split(".")[0]
                    assert root not in banned_prefixes, f"{f}: banned import {m}"
