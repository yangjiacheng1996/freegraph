# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B15F1 · 导出面 / 依赖方向 / L1 注解 / 零 env / 零出站。"""

from __future__ import annotations

import importlib
from pathlib import Path
from collections.abc import Mapping
from typing import Any, get_type_hints

from freegraph.contracts import CompiledGraph, RunConfig

REPO_ROOT = Path(__file__).resolve().parents[2]
PERSISTENCE = REPO_ROOT / "src" / "freegraph" / "persistence"


def test_public_exports() -> None:
    persistence = importlib.import_module("freegraph.persistence")
    assert "SqliteSaver" in persistence.__all__
    assert persistence.SqliteSaver is not None

    facade = importlib.import_module("freegraph.graph")
    assert not hasattr(facade, "SqliteSaver")
    assert "SqliteSaver" not in getattr(facade, "__all__", ())


def test_l4_does_not_import_upper_layers() -> None:
    forbidden = (
        "freegraph.runtime",
        "freegraph.observability",
        "freegraph.graph",
        "freegraph._stategraph",
        "langchain",
        "langgraph",
        "langsmith",
    )
    for path in PERSISTENCE.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        for token in forbidden:
            assert f"import {token}" not in source, (path.name, token)
            assert f"from {token}" not in source, (path.name, token)


def test_sqlite_saver_has_no_env_or_egress() -> None:
    for name in ("sqlite.py", "_json.py"):
        source = (PERSISTENCE / name).read_text(encoding="utf-8")
        for token in (
            "os.environ",
            "getenv",
            "requests",
            "urlopen",
            "socket",
        ):
            assert token not in source, (name, token)


def test_l1_config_annotations_are_widened() -> None:
    expected = RunConfig | Mapping[str, Any] | None
    for method in (CompiledGraph.get_state, CompiledGraph.get_state_history):
        hints = get_type_hints(method)
        assert hints["config"] == expected
    # return annotations unchanged (get_state still returns StateSnapshot | None)
    state_return = str(get_type_hints(CompiledGraph.get_state)["return"])
    assert "StateSnapshot" in state_return
    assert "None" in state_return


def test_no_new_contract_exceptions() -> None:
    contracts = importlib.import_module("freegraph.contracts")
    exported = set(getattr(contracts, "__all__", ()))
    exception_names = {
        name
        for name in exported
        if isinstance(getattr(contracts, name), type)
        and issubclass(getattr(contracts, name), BaseException)
    }
    # B15F1 MUST NOT add new L1 exception types (frozen surface).
    # ⚠️ 2026-12-12 B29F1 增量基线更新：+``NodeTimeoutError``（**合法加性** ——
    # ``contracts/errors.py`` 冻结纪律 = 「基类名不得更改；后续可**新增**子类」·
    # 上游 ``langgraph.errors.NodeTimeoutError`` 对位 · spec P-23）；
    # 精确集合断言保持不弱化。
    # ⚠️ 2026-12-13 B31F1 增量基线更新：+``InvalidNamespaceError``（**合法加性** ——
    # 上游 ``langgraph/store/base/__init__.py:540`` 对位 · **继承族逐字 ``ValueError``** ·
    # **不进** ``FreegraphError`` 家族（上游归属对位）· spec b31f1-store C-7）；
    # 精确集合断言保持不弱化。
    # ⚠️ 2026-12-15 B27F1 增量基线更新：+``ParentCommand``（**合法加性** ——
    # 上游 ``langgraph/errors.py:129`` ``ParentCommand ⊂ GraphBubbleUp`` 对位 ·
    # 父类适配 = 结构 DIFF ②（freegraph 挂 ``FreegraphError`` 族）· spec
    # b27f1-subgraph T035 · 追认逐条列明）；精确集合断言保持不弱化。
    assert exception_names == {
        "FreegraphError",
        "InvalidUpdateError",
        "GraphRecursionError",
        "GraphInterrupt",
        "NodeTimeoutError",
        "InvalidNamespaceError",
        "ParentCommand",
        # ── 2026-12-18 B30F1 增量（合法加性 · 上游 errors.py:168 对位）──
        "NodeCancelledError",
    }


# ── 2026-12-08 B15F1 增量 · 十三法真实现 + 序列化面（T089 · SC-111 / SC-112）──

_THIRTEEN = (
    "config_specs",
    "get",
    "get_tuple",
    "list",
    "put",
    "put_writes",
    "delete_thread",
    "delete_for_runs",
    "copy_thread",
    "get_next_version",
    "prune",
    "get_delta_channel_history",
    "with_allowlist",
)


def test_no_third_party_imports_in_implementation_paths() -> None:
    """① 真实现路径零第三方 import（AST 门禁 · FR-115 · 宪法 v1.7.0 / v1.17.0）。

    允许根 = 标准库（``sys.stdlib_module_names``）+ ``freegraph`` + 相对 import
    （同层内部模块 · 层注册表允许 · G25 不产生跨层边）。
    """
    import ast
    import sys

    allowed_roots = set(sys.stdlib_module_names) | {"freegraph"}
    # 2026-12-20 B15F1 增量：同批扫 `_types.py`（TypeCodec 新模块 · FR-126 ·
    # 白名单隐含排除 pydantic / msgpack / pickle —— 非 stdlib 即违规）。
    for name in ("sqlite.py", "_json.py", "_types.py"):
        tree = ast.parse((PERSISTENCE / name).read_text(encoding="utf-8"), filename=name)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root in allowed_roots, (name, alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.level > 0:
                    continue  # 相对 import（同层内部模块）
                root = (node.module or "").split(".")[0]
                assert root in allowed_roots, (name, node.module)


def test_thirteen_methods_present_and_source_has_no_stub() -> None:
    """② 十三方法存在 + 源码文本零 ``NotImplementedError``（SC-101 · 承接义务
    ③ 现行口径：L1 协议**十三法**）。

    ⚠️ ``freegraph.persistence`` 经 ``importlib`` 动态导入（G2 内部 import 档：
    ``tests/contracts/**`` MUST NOT 直接 import 包外 ``freegraph.*``）。
    """
    import sqlite3

    from freegraph.contracts import Checkpointer

    persistence = importlib.import_module("freegraph.persistence")
    saver = persistence.SqliteSaver(
        sqlite3.connect(":memory:", check_same_thread=False)
    )
    assert isinstance(saver, Checkpointer)
    for name in _THIRTEEN:
        assert hasattr(type(saver), name), f"SqliteSaver MUST 有方法：{name}"
    for name in ("sqlite.py", "_json.py"):
        source = (PERSISTENCE / name).read_text(encoding="utf-8")
        assert "NotImplementedError" not in source, name


def test_persistence_all_unchanged() -> None:
    """③ ``freegraph.persistence.__all__``（FR-116 · 基线四符号逐字保留）。

    ⚠️ 2026-12-13 B31F1 增量基线更新：4 → 6（+InMemoryStore + SqliteStore ·
    只增不删 —— 基线四符号逐字保留纪律不变 · SqliteStore = 裁决 B 增量）。
    ⚠️ 2026-12-20 B15F1 增量基线更新：8 → 9（+TypeCodec · X-11 · 发起者 2026-12-20
    追认 · 只增不删 —— 原八符号逐字保留纪律不变）。
    """
    persistence = importlib.import_module("freegraph.persistence")
    assert persistence.__all__ == [
        "MemorySaver",
        "InMemorySaver",
        "CheckpointTuple",
        "SqliteSaver",
        "InMemoryStore",
        "SqliteStore",
        # ── 2026-12-18 B30F1 增量：6 → 8 ──
        "AsyncSqliteSaver",
        "AsyncSqliteStore",
        # ── 2026-12-20 B15F1 增量：8 → 9（+TypeCodec · X-11 · 只增不删）──
        "TypeCodec",
    ]


def test_memory_saver_untouched() -> None:
    """④ ``MemorySaver`` 零改动守卫（H-8 · SC-112）：源码文本零
    ``NotImplementedError`` + 六法真实现锚点存在（2026-12-07 B14F1 增量交付）。
    """
    source = (PERSISTENCE / "memory.py").read_text(encoding="utf-8")
    assert "NotImplementedError" not in source
    for anchor in (
        "def delete_for_runs",
        "def copy_thread",
        "def prune",
        "def get(self",
        "def get_delta_channel_history",
        "def with_allowlist",
        "def config_specs",
    ):
        assert anchor in source, anchor


def test_upstream_sqlite_saver_not_installed() -> None:
    """⑤ 上游 ``langgraph-checkpoint-sqlite`` 保持**未安装**（FR-115 · uv 缓存
    只读参照 · 「缺组件不 pip」· 宪法 v1.7.0 / v1.17.0）。"""
    from importlib.metadata import PackageNotFoundError, version

    try:
        version("langgraph-checkpoint-sqlite")
        installed = True
    except PackageNotFoundError:
        installed = False
    assert not installed, "上游 sqlite saver MUST NOT 安装（只读源码参照）"


# ══ 2026-12-20 B15F1 增量 · 通用 duck-typed 序列化门禁（T116 · SC-116 / SC-120 / SC-121）══


def test_duck_serde_decode_path_no_arbitrary_import() -> None:
    """⑥ 受控反序列化红线（K-20 · FR-122 · SC-116）：``persistence/**`` 解码路径
    零 ``importlib`` / ``__import__`` / ``eval`` / ``exec``（AST 静态断言）。

    通用 duck-typed serde 的受控边界：只按**执行读取实例的登记表** ``type_id`` 重建，
    **MUST NOT** 按 JSON 中任意字符串导入模块 / 执行代码。
    """
    import ast

    forbidden_calls = {"__import__", "eval", "exec"}
    forbidden_roots = {"importlib"}
    for path in sorted(PERSISTENCE.glob("*.py")):
        name = path.name
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=name)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden_roots, (name, alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    assert node.module.split(".")[0] not in forbidden_roots, (name, node.module)
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in forbidden_calls, (name, node.func.id)


def test_duck_serde_dependencies_empty_and_only_otlp() -> None:
    """⑦ 零依赖红线（FR-126 · SC-120）：``dependencies == []`` ·
    ``[project.optional-dependencies]`` 键集 == ``{"otlp"}``（pydantic MUST NOT 进入）。
    """
    import tomllib

    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert data["dependencies"] == []
    assert set(data.get("optional-dependencies", {})) == {"otlp"}


def test_duck_serde_facade_zero_new_and_memory_untouched() -> None:
    """⑧ 冻结面（FR-125 · SC-121 · G18 / H-8）：门面 ``freegraph.graph`` 恒 11 符号
    （``TypeCodec`` / ``with_registered_types`` **MUST NOT** 转出）；``MemorySaver``
    源文件零 ``with_registered_types``（deepcopy 行为不变）。
    """
    facade = importlib.import_module("freegraph.graph")
    assert len(facade.__all__) == 11
    assert "TypeCodec" not in facade.__all__
    assert not hasattr(facade, "with_registered_types")
    # MemorySaver 无登记入口（H-8 · 零改动）
    assert not hasattr(importlib.import_module("freegraph.persistence").MemorySaver, "with_registered_types")
