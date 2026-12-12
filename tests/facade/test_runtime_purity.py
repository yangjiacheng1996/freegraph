# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B7F3 增量 · **零依赖门禁扩展**（T067 · SC-026）—— Runtime 路径。

**判据**：spec 增量节 **FR-106**（``Runtime`` / ``ExecutionInfo`` 的模块与注入路径
MUST 零第三方 import · **MUST NOT** import ``BaseStore`` / 上游任何类型）·
**SC-026**（与 FR-024 / SC-011 / SC-012 **同判法**扩展到 Runtime 路径：
AST 扫描 + ``sys.modules`` 快照 + ``dependencies = []`` 不变）。

**扫描域**（Runtime 路径的三个载体文件）：

* ``src/freegraph/contracts/runtime.py``（L1 · 类型本体）；
* ``src/freegraph/runtime/_execution_info.py``（L2 · 运行现场 contextvar）；
* ``src/freegraph/_stategraph.py`` 的 ``_wrap_node_action``（L3 · 注入接线 ——
  该文件整体已被既有门禁覆盖，这里只复核 **Runtime 相关 import 行**）。
"""

from __future__ import annotations

import ast
import sys
import tomllib
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]

#: **禁止家族**（零依赖红线 · 与 ``test_invoke_purity._THIRD_PARTY`` 同判法 + 扩展）。
_FORBIDDEN_FAMILIES = (
    "langchain",
    "langchain_core",
    "langgraph",
    "langsmith",
    "opentelemetry",
    "pydantic",
    "requests",
    "httpx",
)

#: **Runtime 路径的载体文件**（AST 扫描域）。
_RUNTIME_PATH_FILES = (
    "src/freegraph/contracts/runtime.py",
    "src/freegraph/runtime/_execution_info.py",
)


def _imported_modules(source: str) -> list[str]:
    """提取一棵 AST 里全部 ``import`` / ``from ... import`` 的模块名。"""
    tree = ast.parse(source)
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                modules.append(node.module)
    return modules


class TestRuntimePathZeroDependency:
    """SC-026 · FR-106 —— AST 扫描 + ``sys.modules`` + ``dependencies``。"""

    def test_runtime_path_modules_are_forbidden_free(self) -> None:
        """Runtime 路径载体文件 MUST NOT import 任何禁止家族 / ``BaseStore``。"""
        for rel in _RUNTIME_PATH_FILES:
            source = (_REPO_ROOT / rel).read_text(encoding="utf-8")
            for module in _imported_modules(source):
                root = module.split(".")[0]
                assert not any(
                    root == family or root.startswith(family + "_")
                    for family in _FORBIDDEN_FAMILIES
                ), f"{rel} import 了禁止家族：{module}"
            # BaseStore / 上游类型名 MUST NOT 出现在 import 语句里（docstring 说明除外）
            tree = ast.parse(source)
            imported_names = {
                alias.name
                for node in ast.walk(tree)
                if isinstance(node, (ast.Import, ast.ImportFrom))
                for alias in node.names
            }
            assert "BaseStore" not in imported_names, rel

    def test_stategraph_runtime_imports_are_clean(self) -> None:
        """``_stategraph.py`` 的 Runtime 相关 import 行 MUST 只指向本包（L1/L2）。"""
        source = (_REPO_ROOT / "src" / "freegraph" / "_stategraph.py").read_text(
            encoding="utf-8"
        )
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if "runtime" in node.module or "contracts" in node.module:
                    # 相对 import（level > 0）⇒ 包内 ✓；绝对 import ⇒ 只允许 freegraph.*
                    assert node.level > 0 or node.module.split(".")[0] == "freegraph", (
                        f"跨包 import：{node.module}（level={node.level}）"
                    )
        # 具名复核：Runtime / get_execution_info / get_context / coerce_context
        # 的 import 源（2026-12-10 增量 RD-23：``_context`` 行增加具名
        # ``coerce_context``——只可更严：具名清单扩展 · 不弱化为前缀匹配）。
        # 2026-12-13 B29F1 增量（T043 · RD-22/RD-23 模式同款）：``_context``
        # 行增加具名 ``_is_coercible_schema``（input_schema mapper 鸭子检测
        # 复用 · 只可更严：具名清单扩展 · 拆分而不删）。
        assert "from .contracts import" in source  # Runtime 经包内 contracts
        assert "from .runtime._execution_info import get_execution_info" in source
        # ⚠️ 历史断言保留为注记（拆分而不删 · 2026-12-13 B29F1 T043）：
        #    原 ``assert "from .runtime._context import coerce_context, get_context"
        #    in source`` —— import 行经具名清单扩展后**非子串兼容**，转为下方
        #    更严断言（具名四元组逐项在案 · 判据只可更严）。
        assert (
            "from .runtime._context import _is_coercible_schema, coerce_context, get_context"
            in source
        )

    def test_sys_modules_snapshot_after_runtime_injection(self) -> None:
        """注入路径实跑后 ``sys.modules`` **零**新增第三方家族（同 SC-012 判法）。"""
        from freegraph.contracts import Runtime
        from freegraph.graph import END, START, StateGraph

        from ._invoke_support import State

        seen: list[Any] = []

        def a(state: dict[str, Any], runtime: Runtime) -> dict[str, Any]:
            seen.append(runtime)
            return {"messages": ["a"]}

        builder = StateGraph(State)
        builder.add_node("a", a)
        builder.add_edge(START, "a")
        builder.add_edge("a", END)

        before = set(sys.modules)
        builder.compile().invoke({"messages": ["seed"]})
        added = {name for name in set(sys.modules) - before}
        assert len(seen) == 1 and isinstance(seen[0], Runtime)
        assert not any(
            name == family or name.startswith(family + ".")
            for name in added
            for family in _FORBIDDEN_FAMILIES
        ), f"Runtime 注入路径引入了第三方模块：{sorted(added)[:10]}"

    def test_base_install_dependencies_still_empty(self) -> None:
        """``dependencies = []`` **不变**（v1.0 零依赖承诺 · 宪法 v1.7.0/v1.17.0）。"""
        data = tomllib.loads((_REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        project = data.get("project", {})
        dependencies: list[Any] = project.get("dependencies", [])
        assert dependencies == [], f"基础安装依赖必须为空集，实得 {dependencies}"
        # 唯一具名例外 = [otlp]（宪法 v1.17.0）⇒ 不得借机新增其它必装依赖
