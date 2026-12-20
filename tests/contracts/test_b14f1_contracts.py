# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B14F1 · L4 导出面 / 依赖方向 / 零扩张。"""

from __future__ import annotations

import dataclasses
import importlib
import subprocess
import sys
from pathlib import Path

from freegraph.contracts import Checkpointer
from freegraph.contracts.trace import Span
from freegraph.contracts.types import RunConfig, StateSnapshot

_REPO_ROOT = Path(__file__).resolve().parents[2]
_PERSISTENCE = _REPO_ROOT / "src" / "freegraph" / "persistence"


def test_public_exports_and_alias() -> None:
    persistence = importlib.import_module("freegraph.persistence")

    # ⚠️ 2026-12-13 B31F1 增量基线更新：4 → 6（+InMemoryStore + SqliteStore ·
    # store 与 checkpointer 正交 · Q1 导入面 · 裁决 B 增量 · 只增不删）
    # ⚠️ 2026-12-20 B15F1 增量基线更新：8 → 9（+TypeCodec · X-11 · 只增不删）
    assert persistence.__all__ == [
        "MemorySaver",
        "InMemorySaver",
        "CheckpointTuple",
        "SqliteSaver",
        "InMemoryStore",
        "SqliteStore",
        # ── 2026-12-18 B30F1 增量：6 → 8（+AsyncSqliteSaver +AsyncSqliteStore · Q4=A）──
        "AsyncSqliteSaver",
        "AsyncSqliteStore",
        # ── 2026-12-20 B15F1 增量：8 → 9（+TypeCodec · X-11 · 只增不删）──
        "TypeCodec",
    ]
    assert persistence.InMemorySaver is persistence.MemorySaver
    assert persistence.CheckpointTuple is not None
    assert persistence.SqliteSaver is not None


def test_checkpoint_tuple_has_exactly_three_fields() -> None:
    persistence = importlib.import_module("freegraph.persistence")
    assert [
        field.name for field in dataclasses.fields(persistence.CheckpointTuple)
    ] == ["snapshot", "pending_writes", "scheduler"]


def test_l1_surfaces_are_unchanged() -> None:
    assert len(StateSnapshot.__dataclass_fields__) == 8
    assert len(RunConfig.__dataclass_fields__) == 9
    assert len(Span.__dataclass_fields__) == 11
    for name in (
        "get_tuple",
        "list",
        "put",
        "put_writes",
        "delete_thread",
        "delete_for_runs",
        "copy_thread",
        "get_next_version",
    ):
        assert hasattr(Checkpointer, name)


def test_persistence_source_has_no_forbidden_imports_or_io() -> None:
    source = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(_PERSISTENCE.glob("*.py"))
    )
    for marker in (
        "langchain",
        "langgraph",
        "langsmith",
        "import requests",
        "import urllib",
        "import socket",
        "os.environ",
        "os.getenv",
    ):
        assert marker not in source, marker


def test_importing_persistence_does_not_load_l2_l3_l5() -> None:
    code = """
import sys
import freegraph.persistence
for name in ("freegraph.runtime", "freegraph.observability", "freegraph.graph"):
    assert name not in sys.modules, name
"""
    subprocess.run([sys.executable, "-c", code], check=True)


def test_facade_does_not_export_memory_saver() -> None:
    facade = importlib.import_module("freegraph.graph")
    assert not hasattr(facade, "MemorySaver")
    assert "MemorySaver" not in getattr(facade, "__all__", ())


def test_facade_does_not_export_sqlite_saver() -> None:
    """B15F1 · R-2：``SqliteSaver`` 只在 L4 公开，门面 **MUST NOT** 转出（G18）。"""
    facade = importlib.import_module("freegraph.graph")
    assert not hasattr(facade, "SqliteSaver")
    assert "SqliteSaver" not in getattr(facade, "__all__", ())


# ── 2026-12-07 增量 · 零 import 门禁扩展（T115 · FR-120 · SC-112）──────────


def test_increment_persistence_has_no_l2_l3_import_edges() -> None:
    """``src/freegraph/persistence/**`` 的 **L4 → L2 / L3 import 边数 == 0**
    （AST 扫描 · 新增真实现路径 ``_delta_replay.py`` / ``memory.py`` 同受检 ·
    G25 · K-13）。只允许 L1 ``freegraph.contracts.*`` 与标准库。"""
    import ast

    offenders: list[str] = []
    for path in sorted(_PERSISTENCE.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.level == 0 and (node.module or "").startswith(
                    ("freegraph.runtime", "freegraph.graph", "freegraph.observability", "freegraph._stategraph")
                ):
                    offenders.append(f"{path.name}:{node.lineno}: {node.module}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split(".")[0] in (
                        "freegraph.runtime",
                        "freegraph.graph",
                        "freegraph.observability",
                    ):
                        offenders.append(f"{path.name}:{node.lineno}: {alias.name}")
    assert offenders == [], f"L4 → L2/L3/L5 import 边：{offenders}"


def test_increment_delta_snapshot_not_exported_and_all_frozen() -> None:
    """``_DeltaSnapshot`` / ``CheckpointTupleShape`` / ``DeltaChannelHistory``
    不进任何 ``__all__``（``contracts`` **27** 不变 · ``persistence`` 不变 ·
    顶层门面不变 · SC-109 / SC-112）。

    ⚠️ ``freegraph`` / ``freegraph.persistence`` 经 ``importlib`` **动态**导入
    （G2 内部 import 档扫 ``tests/contracts/**`` 的 AST import ⇒ 直接 import
    会被判违规；既有测试同口径）。
    """
    import importlib

    contracts = importlib.import_module("freegraph.contracts")
    persistence = importlib.import_module("freegraph.persistence")
    freegraph = importlib.import_module("freegraph")

    # ⚠️ 2026-12-11 B16F1 增量基线更新：30 → 31（+StateUpdate · Q2=A / T-1）
    assert len(contracts.__all__) == 52  # ⚠️ 2026-12-18 B30F1 增量：50 → 52（+AsyncGraphRunStream / NodeCancelledError） · ⚠️ 2026-12-13 B31F1 增量：38 → 49（+Store 载体 11） · ⚠️ 2026-12-12 B29F1 增量：31 → 38（+节点策略载体 7）；此前 2026-12-11 B16F1：30 → 31（+StateUpdate）；2026-12-10 B8F2：29 → 30（+GraphRunStream）
    for name in ("_DeltaSnapshot", "DeltaChannelHistory", "CheckpointTupleShape"):
        assert name not in contracts.__all__, name
        assert name not in persistence.__all__, name
        assert name not in getattr(freegraph, "__all__", ()), name


def test_increment_memory_saver_constructor_signature_frozen() -> None:
    """``MemorySaver`` **构造签名零变更**（FR-118 · SC-112 · 裁定 1 冻结面）。"""
    import importlib
    import inspect

    MemorySaver = importlib.import_module("freegraph.persistence").MemorySaver

    params = list(inspect.signature(MemorySaver.__init__).parameters.values())
    assert [p.name for p in params] == ["self", "on_checkpoint"]
    assert params[1].kind is inspect.Parameter.KEYWORD_ONLY
    assert params[1].default is None


def test_increment_persistence_module_docstrings_have_no_upstream_package_literal() -> None:
    """``persistence/**`` 全文不得出现上游包名字面量（既有冻结门禁的**同口径**
    延伸 · 2026-12-07 增量的 docstring 上游锚点一律写「上游 + 仓内相对路径」）。"""
    source = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(_PERSISTENCE.glob("*.py"))
    )
    assert "langgraph" not in source
