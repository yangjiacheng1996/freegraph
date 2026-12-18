# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""门面的**七条架构门禁**（G14–G20）与它们的**八条自检**。

门禁定义见 ``specs/b2f2-public-api-facade/contracts/architecture-gates.md``：

======  ==============================================================  ==========================
门禁    含义                                                            spec 条目
======  ==============================================================  ==========================
G14     门面**零实现体**（AST 判据 + 语句白名单）                        FR-006/SC-004
G15     门面导出面**两处相等**（``__all__`` **且** 公开名集合）            FR-002/SC-003
G16     **API 快照**逐字节比对 + **可复现** + 更新入口**默认不生效**      FR-010/FR-011/SC-005
G17     门面**依赖卫生**（两档：内部 L4/L5 + 第三方 / 零环境变量 / 零 I/O）FR-014/SC-009
G18     门面的**模块加载面**（不横依赖 L4/L5 + 顶层包惰性）              FR-013/FR-014/SC-007
G19     兼容矩阵**覆盖门面清单符号**（manifest 驱动）                    FR-012/SC-012
G20     本 feature **新建源文件**的**署名头**                            FR-017/SC-014
======  ==============================================================  ==========================

**每条新增门禁 MUST 有自检**——故意造一处违规，门禁**确实报出**才算通过
（只测「合规时通过」的门禁等于没测）。**7 条门禁 ⇒ 8 条自检**
（**G15 的两段各一条**：子集段抓「多导出」· 集合相等段抓「漏导出」）。

**需要子进程的判定**（G18）**必须在子进程执行**——测试进程自身已导入 pytest。
"""

from __future__ import annotations

import ast
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from ._gatesupport import (
    COMPAT_RELPATH,
    CONTRACT_API_MANIFEST,
    CONTRACT_MANIFEST_ANCHOR,
    DEGREE_RANK,
    FACADE_MANIFEST,
    FACADE_MODULES,
    REPO_ROOT,
    SIGNED_SOURCE_FILES,
    SNAPSHOT_PATH,
    SRC_DIR,
    compare_snapshot,
    compat_matrix_rows,
    degree_rank,
    diff_line_count,
    env_and_io_violations,
    facade_body_violations,
    facade_re_export_violations,
    forbidden_loaded_modules,
    g15_equality_violations,
    g15_subset_violations,
    import_violations,
    loaded_freegraph_modules,
    parse_manifest_symbols,
    read_compat_text,
    run_in_subprocess,
    signature_header_violations,
)
from ._snapshot_tools import render_api_snapshot

#: 门面导出的清单中，**本 feature 补入兼容矩阵**的 5 个。
MATRIX_NEW_ROWS = {"StateGraph", "START", "END", "Send", "interrupt"}

#: 5 个新增行的「等价程度」逐符号取值（research D-17 · quickstart §8）。
MATRIX_NEW_EQUIVALENCE = {
    # ⚠️ **2026-11-26 · 上游对齐批次 P4**：由「行为等价」**下调**为「**部分等价**」——
    # 纠正此前的高估：六个上游同名构建方法里 `add_sequence` / `set_node_defaults`
    # **仍是显式桩**，且 `add_node` 的关键字集是上游的**子集** ⇒ 不构成「行为等价」。
    # （同批已把 `set_entry_point` / `set_conditional_entry_point` / `set_finish_point`
    # 交付为上游同款一行糖 ⇒ 桩数由 5 减为 2。）
    "StateGraph": "部分等价",
    "START": "行为等价",
    "END": "行为等价",
    "Send": "部分等价",
    "interrupt": "部分等价",
}

#: 5 个新增行的上游来源行号（核实环境 ``langgraph 1.2.11``）。
MATRIX_NEW_SOURCES = {
    "StateGraph": "langgraph/graph/state.py:131",
    "START": "langgraph/constants.py:30",
    "END": "langgraph/constants.py:28",
    "Send": "langgraph/types.py:704",
    "interrupt": "langgraph/types.py:851",
}

#: B24F1 的**定向例外**：允许 `Command` / `StateGraph` 走 `行为等价 → 部分等价`。
#: ⚠️ **2026-11-26 · 上游对齐批次 P4**（B24F1 Phase 10）：`StateGraph` 的「行为等价」
#: 系此前高估（6 个同名构建方法中 2 个是桩 + `add_node` 关键字是上游子集）⇒ **下调**为
#: 「部分等价」属**纠正**而非「退化」；`Command` 的例外是 B24F1 既有条目。
MATRIX_ROWS_UPDATABLE_BY_B24F1 = frozenset(
    {"Command", "StateGraph", "RunConfig", "Interrupt", "PregelTask"}
)


def _degree_downgrade_violations(
    previous: dict[str, str], current: dict[str, str], whitelist: set[str]
) -> list[tuple[str, str, str]]:
    """返回白名单行中**不合法的等价程度变化**。

    * ``Command``：仅允许 ``行为等价 → 部分等价``；
    * 其它白名单行：``current >= previous``。
    """
    violations: list[tuple[str, str, str]] = []
    for name in sorted(whitelist):
        if name not in previous:
            continue
        if name not in current:
            violations.append((name, previous[name], "<missing>"))
            continue
        prev_deg = degree_rank(previous[name])
        curr_deg = degree_rank(current[name])
        if name in MATRIX_ROWS_UPDATABLE_BY_B24F1:
            allowed = curr_deg == prev_deg or (
                prev_deg,
                curr_deg,
            ) == (DEGREE_RANK["行为等价"], DEGREE_RANK["部分等价"])
            if not allowed:
                violations.append((name, previous[name], current[name]))
        elif curr_deg < prev_deg:
            violations.append((name, previous[name], current[name]))
    return violations


def _read_compat(repo_root: Path) -> str:
    return (repo_root / COMPAT_RELPATH).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def manifest_symbols() -> set[str]:
    """门面导出面的**手写权威**（``facade-api.md`` §0 解析出的 7 个）。"""
    return parse_manifest_symbols(FACADE_MANIFEST)


def _facade_paths(repo_root: Path) -> list[Path]:
    return [repo_root / relative for relative in FACADE_MODULES]


# ── G14 · 门面零实现体 ─────────────────────────────────────────────────


class TestFacadeHasNoImplementationBody:
    """门禁 **G14** —— 门面模块内**零** ``class`` / ``def`` / ``async def``。"""

    def test_facade_module_has_no_implementation_body(self, repo_root: Path) -> None:
        """门面的语句白名单外**无任何**实现体（违规时报出**行号**）。"""
        path = repo_root / "src/freegraph/graph.py"
        violations = facade_body_violations(path)
        assert violations == [], "\n".join(violations)

    def test_selfcheck_detects_a_definition(self, tmp_path: Path) -> None:
        """**自检** —— 临时造一处 ``def`` ⇒ 门禁**确实报出**。"""
        path = tmp_path / "facade.py"
        path.write_text(
            '"""docstring"""\n'
            "\n"
            "def _helper() -> None:\n"
            "    pass\n",
            encoding="utf-8",
        )
        violations = facade_body_violations(path)
        assert violations, "门面内的 def 未被抓出"
        assert "_helper" in violations[0], violations

    def test_selfcheck_detects_a_class(self, tmp_path: Path) -> None:
        """**自检** —— 临时造一处 ``class`` ⇒ 门禁**确实报出**。"""
        path = tmp_path / "facade.py"
        path.write_text(
            '"""docstring"""\n'
            "\n"
            "class _Hidden:\n"
            "    pass\n",
            encoding="utf-8",
        )
        violations = facade_body_violations(path)
        assert violations, "门面内的 class 未被抓出"
        assert "_Hidden" in violations[0], violations


# ── G15 · 导出面两处相等 ───────────────────────────────────────────────


class TestExportSurfaceIsExact:
    """门禁 **G15** —— 导出面**两处相等**（子集段 + 集合相等段）。"""

    def test_subset_segment(self, manifest_symbols: set[str]) -> None:
        """**子集段**（始终启用）—— 导出面 MUST ⊆ §0 的 7 个。"""
        import freegraph.graph as graph

        exports = set(graph.__all__)
        public = {name for name in vars(graph) if not name.startswith("_")}
        violations = g15_subset_violations(exports, public, manifest_symbols)
        assert violations == [], f"导出面含清单外的符号：{violations}"

    def test_equality_segment(self, manifest_symbols: set[str]) -> None:
        """**集合相等段** —— 导出面 MUST **等于** §0 的 7 个（抓「漏导出」）。"""
        import freegraph.graph as graph

        exports = set(graph.__all__)
        public = {name for name in vars(graph) if not name.startswith("_")}
        violations = g15_equality_violations(exports, public, manifest_symbols)
        assert violations == [], f"导出面与 §0 清单的差集（对称差）：{violations}"

    def test_selfcheck_subset_detects_an_extra_export(
        self, manifest_symbols: set[str]
    ) -> None:
        """**自检（子集段）** —— 塞一个第 8 个公开名 ⇒ 门禁**确实报出**。"""
        allowed = set(manifest_symbols)
        exports = allowed | {"ExtraSymbol"}
        violations = g15_subset_violations(exports, exports, allowed)
        assert violations == ["ExtraSymbol"], violations

    def test_selfcheck_equality_detects_a_missing_export(
        self, manifest_symbols: set[str]
    ) -> None:
        """**自检（集合相等段）** —— 删掉一个导出符号 ⇒ 门禁**确实报出**。

        子集段抓不到这一类（子集**仍然成立**）⇒ 两条自检缺一不可。
        """
        exports = set(manifest_symbols) - {"Send"}
        violations = g15_equality_violations(exports, exports, manifest_symbols)
        assert violations == ["Send"], violations


# ── G16 · API 快照比对 ─────────────────────────────────────────────────


class TestApiSnapshotIsFrozen:
    """门禁 **G16** —— 快照逐字节比对 + 可复现 + 更新入口默认不生效。"""

    def test_snapshot_matches_the_committed_file(self) -> None:
        """生成结果 MUST 与入库快照**逐字节**相同（不一致 ⇒ 输出 diff）。"""
        import freegraph.graph as graph

        namespace = {
            key: value
            for key, value in vars(graph).items()
            if not key.startswith("_")
        }
        generated = render_api_snapshot(namespace)
        committed = SNAPSHOT_PATH.read_text(encoding="utf-8")
        ok, diff = compare_snapshot(committed, generated)
        assert ok, (
            "生成结果与入库快照不一致——MUST NOT 用「自动更新」掩盖（FR-011）。\n" + diff
        )

    def test_snapshot_is_reproducible(self) -> None:
        """同一份代码**两次生成 MUST 逐字节相同**（差异字节数 == 0）。"""
        import freegraph.graph as graph

        namespace = {
            key: value
            for key, value in vars(graph).items()
            if not key.startswith("_")
        }
        first = render_api_snapshot(namespace)
        second = render_api_snapshot(namespace)
        assert first == second
        assert len(first.encode("utf-8")) == len(second.encode("utf-8"))

    def test_update_entry_point_defaults_to_off(self) -> None:
        """更新入口 MUST **默认不生效**（spec FR-011 ①）。"""
        from . import conftest as facade_conftest

        assert facade_conftest.UPDATE_OPTION_DEFAULT is False

    def test_selfcheck_detects_a_broken_snapshot(self, tmp_path: Path) -> None:
        """**自检** —— 故意改坏入库快照 ⇒ 比对**确实失败**且 diff 非空。"""
        import freegraph.graph as graph

        namespace = {
            key: value
            for key, value in vars(graph).items()
            if not key.startswith("_")
        }
        generated = render_api_snapshot(namespace)
        broken = generated.replace("[constant] END = '__end__'", "[constant] END = 'x'")
        assert broken != generated
        ok, diff = compare_snapshot(generated, broken)
        assert not ok, "比对未能抓出改坏的快照"
        assert diff.strip(), "diff 为空"
        assert diff_line_count(generated, broken) >= 1


# ── G17 · 依赖卫生 ─────────────────────────────────────────────────────


class TestFacadeDependencyHygiene:
    """门禁 **G17** —— 门面**零**第三方 import / 零环境变量 / 零 I/O。"""

    def test_no_internal_l4_l5_import(self, repo_root: Path) -> None:
        """**内部档** —— 指向 L4 / L5 的 import 数 MUST == 0（L2 / L3 合法）。"""
        violations: list[str] = []
        for path in _facade_paths(repo_root):
            for violation in import_violations(path):
                if "内部层 import" in violation:
                    violations.append(violation)
        assert violations == [], "\n".join(violations)

    def test_no_third_party_import(self, repo_root: Path) -> None:
        """**第三方档** —— ``langchain*`` / ``langgraph*`` / ``langsmith`` /
        ``pydantic`` / ``typing_extensions`` 的 import 数 MUST == 0。"""
        violations: list[str] = []
        for path in _facade_paths(repo_root):
            for violation in import_violations(path):
                if "第三方 import" in violation:
                    violations.append(violation)
        assert violations == [], "\n".join(violations)

    def test_no_env_var_read_and_no_egress(self, repo_root: Path) -> None:
        """③ 环境变量读取数 MUST == 0；④ 出站 / 文件 I/O 调用数 MUST == 0。"""
        violations: list[str] = []
        for path in _facade_paths(repo_root):
            violations.extend(env_and_io_violations(path))
        assert violations == [], "\n".join(violations)

    def test_selfcheck_detects_an_env_var_read(self, tmp_path: Path) -> None:
        """**自检** —— 临时造一处 ``os.environ`` 读取 ⇒ 门禁**确实报出**。"""
        path = tmp_path / "mod.py"
        path.write_text(
            "import os\n"
            "\n"
            'KEY = os.environ["HOME"]\n',
            encoding="utf-8",
        )
        violations = env_and_io_violations(path)
        assert violations, "环境变量读取未被抓出"
        assert "环境变量读取" in violations[0], violations

    def test_selfcheck_detects_an_l4_import_only(self, tmp_path: Path) -> None:
        """**自检** —— L4 import 被抓出，而 L1 / L2 **不**被抓出。"""
        path = tmp_path / "mod.py"
        path.write_text(
            "from freegraph.persistence import Thing\n",
            encoding="utf-8",
        )
        violations = import_violations(path)
        assert violations, "L4（持久化）import 未被抓出"
        assert any("内部层 import" in v for v in violations), violations

        legal = tmp_path / "legal.py"
        legal.write_text(
            "from freegraph.contracts import Command\n"
            "from freegraph.runtime import Runtime\n"
            "from freegraph._stategraph import StateGraph\n",
            encoding="utf-8",
        )
        assert import_violations(legal) == [], import_violations(legal)


# ── G18 · 模块加载面 ───────────────────────────────────────────────────


class TestFacadeModuleLoadingSurface:
    """门禁 **G18** —— 门面**不横依赖** L4 / L5；顶层包**保持惰性**。"""

    def test_importing_the_facade_loads_no_l4_or_l5(self) -> None:
        """① 子进程 ``import freegraph.graph`` ⇒ 不含持久化 / 可观测层模块。"""
        loaded = loaded_freegraph_modules("import freegraph.graph")
        violations = forbidden_loaded_modules(
            loaded, ("freegraph.persistence", "freegraph.observability", "freegraph.rendering")
        )
        assert violations == [], f"门面连带加载了 L4 / L5：{violations}"

    def test_importing_the_facade_loads_the_contract_layer(self) -> None:
        """③ 子进程 ``from freegraph.graph import StateGraph`` ⇒
        ``freegraph.contracts`` **被加载**（门面**可以**依赖 L1 契约层）。"""
        loaded = loaded_freegraph_modules(
            "from freegraph.graph import StateGraph"
        )
        assert "freegraph.contracts" in loaded, loaded

    def test_top_level_package_does_not_reexport_the_facade(
        self, repo_root: Path
    ) -> None:
        """**源码文本**断言 —— 顶层包 MUST NOT 导入门面（FR-013）。

        **为何要源码文本判据**：``import freegraph`` 后 ``freegraph.*`` 子模块数
        **== 0** 那一条**由既有门禁 G1 直接产出**（其口径**已是**
        ``freegraph.*`` 全量 ⇒ 恰为 ``['freegraph']``）——G18 §1-② 已声明
        「**本条不另写断言**」，本门禁**不重复实现**。

        本断言查的是**更靠前**的一环：顶层包的**源码**里**根本没有**对门面的
        导入语句 ⇒ G1 的运行时结论有**因果链**上的根。
        """
        source = (repo_root / "src" / "freegraph" / "__init__.py").read_text(
            encoding="utf-8"
        )
        violations = facade_re_export_violations(source)
        assert violations == [], "\n".join(violations)

    def test_selfcheck_detects_a_top_level_reexport(self) -> None:
        """**自检** —— 临时造一处「顶层包 re-export 门面」⇒ 门禁**确实报出**。

        **不得真的改** ``__init__.py``（只喂源码文本）⇒ 零副作用。
        """
        violations = facade_re_export_violations(
            "from .graph import StateGraph\n"
            "from freegraph.graph import START\n"
            "__all__ = ['StateGraph', 'START']\n"
        )
        assert violations, "顶层包 re-export 门面未被报出"
        assert any("from .graph" in v for v in violations), violations
        assert any("from freegraph.graph" in v for v in violations), violations

        assert facade_re_export_violations("__version__ = '0.0.3'\n") == []

    def test_selfcheck_detects_a_forbidden_loaded_module(self) -> None:
        """**自检** —— 造一份「连带加载 L4」的模块 ⇒ 加载面**确实报出**。"""
        loaded = ["freegraph", "freegraph.contracts", "freegraph.persistence.store"]
        violations = forbidden_loaded_modules(
            loaded, ("freegraph.persistence", "freegraph.observability", "freegraph.rendering")
        )
        assert violations == ["freegraph.persistence.store"], violations

    def test_selfcheck_detects_a_facade_pulling_l4(self, tmp_path: Path) -> None:
        """**自检** —— 临时造一个「连带加载 L4」的门面 ⇒ 加载面**确实报出**。"""
        package = tmp_path / "fakepkg"
        package.mkdir()
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "persistence.py").write_text("THING = 1\n", encoding="utf-8")
        (package / "facade.py").write_text(
            "from .persistence import THING\n", encoding="utf-8"
        )
        import os
        import subprocess

        env = {**os.environ, "PYTHONPATH": str(tmp_path)}
        proc = subprocess.run(
            [sys.executable, "-c", "import fakepkg.facade"],
            env=env,
            cwd=str(tmp_path),
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert proc.returncode == 0, proc.stderr
        violations = forbidden_loaded_modules(
            ["fakepkg", "fakepkg.facade", "fakepkg.persistence"],
            ("fakepkg.persistence",),
        )
        assert violations == ["fakepkg.persistence"], violations


# ── G19 · 兼容矩阵覆盖 ─────────────────────────────────────────────────


class TestCompatMatrixCoversTheFacade:
    """门禁 **G19** —— 兼容矩阵覆盖门面清单符号（manifest 驱动）。

    除门面清单外，本门禁还承担**整表**的口径判定（矩阵的符号集合
    == 契约层清单 ∪ 门面层清单）——既有门禁 **G8** 的范围**只是**契约层
    清单（见 ``contracts/architecture-gates.md`` §3 的「分工不重叠」）。
    """

    def test_matrix_covers_every_facade_symbol(
        self, repo_root: Path, manifest_symbols: set[str]
    ) -> None:
        """门面清单符号 MUST 在矩阵里**各恰有一行**（多 / 少都失败）。"""
        text = _read_compat(repo_root)
        names = [name for name, _ in compat_matrix_rows(text)]
        counts = Counter(names)
        missing = sorted(name for name in manifest_symbols if counts[name] == 0)
        assert not missing, f"兼容矩阵缺门面层符号：{missing}"
        duplicated = sorted(
            name for name in manifest_symbols if counts[name] > 1
        )
        assert not duplicated, f"兼容矩阵的门面层符号出现多行：{duplicated}"

    def test_matrix_covers_exactly_the_two_layers(
        self, repo_root: Path, manifest_symbols: set[str]
    ) -> None:
        """**整表**口径 —— 矩阵的符号集合 == 契约层清单 ∪ 门面层清单。

        （抓「清单外符号」——既有门禁 G8 的范围**只是**契约层，故这条判据
        落在本门禁。）
        """
        text = _read_compat(repo_root)
        contract = parse_manifest_symbols(
            repo_root / CONTRACT_API_MANIFEST, anchor=CONTRACT_MANIFEST_ANCHOR
        )
        names = {name for name, _ in compat_matrix_rows(text)}
        assert names == contract | manifest_symbols, names ^ (contract | manifest_symbols)

    def test_new_rows_declare_equivalence_and_source(
        self, repo_root: Path
    ) -> None:
        """新增 5 行 MUST 逐符号标注**等价程度**并附**上游来源行号**。"""
        text = _read_compat(repo_root)
        rows = dict(compat_matrix_rows(text))
        for name, equivalence in MATRIX_NEW_EQUIVALENCE.items():
            assert name in rows, f"兼容矩阵缺 {name} 行"
            cells = rows[name]
            assert len(cells) == 4, f"兼容矩阵行 {name} 的列数不是 4：{cells}"
            assert cells[2] == equivalence, (
                f"兼容矩阵行 {name} 的「等价程度」应为 {equivalence!r}，"
                f"实得 {cells[2]!r}"
            )
            assert MATRIX_NEW_SOURCES[name] in cells[3], (
                f"兼容矩阵行 {name} 缺上游来源 {MATRIX_NEW_SOURCES[name]!r}"
            )

    #: **契约层矩阵行**中**经特批可更新**的行（**B9F1 · 裁定 21 · 登记项 R-7**）。
    #:
    #: ⚠️ **破 G8「既有行逐字未改」判据的唯一白名单** —— 2026-11-11 · 发起者特批：
    #: B9F1 交付了 `Command` 的**运行期语义**（`goto` / `update` / `Command.PARENT`）与
    #: **命令列表**形态 ⇒ 这两行的「差异说明」**必须**随之更新，否则矩阵**过期**
    #: （与原则 X 的「MUST 更新清单」相悖）。
    #: ⇒ **只放行这两行**；其余 **16** 行仍**逐字未改**（判据**只放宽一处**）。
    #: ⚠️ **等价程度（第三列）MUST NOT 变**（`Command` = 部分等价 · `NodeFunc` = 不支持）
    #: —— 本白名单**只放行「差异说明」列的措辞更新**。
    MATRIX_ROWS_UPDATABLE_BY_B9F1 = frozenset({"Command", "NodeFunc"})

    #: **契约层矩阵行**中**经特批可更新**的行（**B12F1 · 上游对齐 P3 · 需追认**）。
    #:
    #: ⚠️ **破 G8「既有行逐字未改」判据的第二处白名单** —— 2026-11-12 · 上游对齐：
    #: B12F1 把 L1 的四个类型**对齐上游**（`Command` 补 `graph` 槽位并删除构造期校验 ·
    #: `StateSnapshot` 补 `parent_config` 且两个字段放宽为可空 · `RunConfig` 补 5 个上游同款键 ·
    #: `GraphInterrupt` 的载荷改为**中断序列**）⇒ 这四行的「差异说明」与「等价程度」
    #: **必须**随之更新，否则矩阵**过期**（与原则 X 的「MUST 更新清单」相悖）。
    #: ⇒ **只放行这四行**；其余 **14** 行仍**逐字未改**（判据**只放宽四处**）。
    #: ⚠️ **等价程度（第三列）只允许**「部分等价 → 行为等价」这一**向好**的方向
    #: （本次四处**全部**向好）⇒ **MUST NOT** 变差。
    #: **B11F1 经特批可更新**的行（`Send` 的运行期语义 + `Command.goto` 可装 `Send`）。
    MATRIX_ROWS_UPDATABLE_BY_B11F1 = frozenset(
        {
            "Send",
            "Command",
            "NodeFunc",
            # ⚠️ 2026-12-04 · B11F1 F-16 / T103（发起者授权代落地）：`TimeoutPolicy`
            # 行补「B11F1 导出引用：fan-out 描述符的 timeout 字段原样携带该策略
            # （执行仍归 B29F1）」—— 事实性措辞更新 · **等价程度不变**（部分等价）。
            "TimeoutPolicy",
        }
    )

    MATRIX_ROWS_UPDATABLE_BY_B12F1 = frozenset(
        {
            "Command",
            "StateSnapshot",
            "RunConfig",
            "GraphInterrupt",
            "Checkpointer",
            "Store",
            "StateGraph",
        }
    )

    #: **契约层矩阵行**中**经特批可更新**的行（**B7F3 · 破冻结面 T-4 · 需追认**）。
    #:
    #: ⚠️ **破 G19「既有契约层矩阵行逐字未改」判据的第三处白名单** —— 2026-11-16：
    #: B7F3 交付了 ``CompiledGraph.invoke`` ⇒ ⇒ 该行的「差异说明」**必须**随之更新
    #: （``invoke`` 已交付 ⇒ 不再挂起 B7F3），否则矩阵**过期**（与原则 X 的「MUST 更新
    #: 清单」相悖）。
    #: ⇒ **只放行这一行**；其余**契约层**行仍**逐字未改**（判据**只放宽一处**）。
    #: ⚠️ **等价程度（第三列）MUST NOT 变差**：B7F3 放行时 ``CompiledGraph`` 保持
    #: **部分等价**（``invoke`` 已交付，``stream`` / ``get_state`` / ``get_state_history`` /
    #: ``update_state`` 尚未交付）；**B16F1 起**上述方法均已交付，但矩阵行仍按
    #: B7F3 的历史放行口径处理（不得据此擅自升为「行为等价」，定稿归 B24F1）。
    MATRIX_ROWS_UPDATABLE_BY_B7F3 = frozenset({"CompiledGraph"})

    #: **B22F1 · T-1 / T-5**：`Command` 泛型化 + `Graph.draw_mermaid` 追加 ⇒
    #: 这两行的「差异说明」必须更新；等价程度不得变差。
    MATRIX_ROWS_UPDATABLE_BY_B22F1 = frozenset({"Command", "Graph"})

    #: **B23F1 · T-1**：`Graph.draw_mermaid_png` 追加 ⇒ 该行的「差异说明」必须更新；
    #: 等价程度不得变差。只放行 `Graph` 一行。
    MATRIX_ROWS_UPDATABLE_BY_B23F1 = frozenset({"Graph"})

    #: **2026-12-11 · B16F1 增量（Q2=A · T-2 · 拆分而不删）**：``CompiledGraph``
    #: 行的 ``update_state(task_id=)`` **销账**（真实行为已交付 · FR-027）+
    #: 方法集 **七 → 八**（+``bulk_update_state`` · 上游 ``main.py:1590``）
    #: ⇒ 该行「差异说明」必须更新；``ExecutionInfo`` 行的 ``run_id`` **销账**
    #: （L-2 兑现 · FR-032 · 真实填充 = per-call 自生成同源单 join 键 · 裁定 13 ·
    #: X-07）⇒ 该行「差异说明」必须更新；**等价程度均不得变差**。
    MATRIX_ROWS_UPDATABLE_BY_B16F1 = frozenset({"CompiledGraph", "ExecutionInfo"})

    #: **2026-11-26 · 上游对齐批次 P4（发起者裁定 · 追认）**：
    #: `Edge` 第四字段**改名**为上游同槽位同名的 `data`（`condition` ⇒ `data`）
    #: + 字段**顺序**对齐上游 ⇒ 该行的「差异说明」必须更新；
    #: `Node` / `Graph` 两行的**上游行号**订正（`langchain_core/runnables/graph.py`
    #: 三行原引 `:255` / `:95` / `:65`，**各差 3**）⇒ 这两行的「差异说明」必须更新。
    #: **等价程度均不得变差**（本批三行的等价程度**一字未动**）。
    #: **2026-11-26 · 上游对齐批次 P4（B/C 类逐行复核 · 发起者裁定）**：
    #: `Edge` 改名 `data`；`Node` / `Graph` 行号订正；`StateGraph` 档位纠正；`Graph` metadata 渲染；
    #: `defer` 状态；`SqliteSaver` 行订正；`Command` 的 `PARENT` 三段语义；
    #: 以及 **B/C 类** 的逐行口径订正（`Checkpointer` / `Store` 行号与参数名、`RunConfig` 7+2 键、
    #: `Interrupt` / `PregelTask` 载体差异、`StateSnapshot` values 类型、`CompiledGraph` 的 `B7F3 X-1`、
    #: `Span` 必读、`NodeFunc` 更宽松、`Send` timeout/哈希）——**等价程度只降不升**（见下降级白名单）。
    MATRIX_ROWS_UPDATABLE_BY_P4 = frozenset({
        "Edge", "Node", "Graph", "StateGraph", "SqliteSaver",
        "Command", "StateSnapshot", "RunConfig", "Interrupt", "PregelTask",
        "NodeFunc", "Checkpointer", "CompiledGraph", "Span", "Send",
    })

    #: ⚠️ **B27F1 白名单** —— 2026-12-15 · 子图本体轮（spec b27f1-subgraph T038）：
    #: `GraphRunStream` 行「差异说明」列的 `.subgraphs` 措辞重读（Q7/C1：
    #: 「恒空（B27F1 承接）」→ 能力边界现状 + 具名承接方 = B8F2 后续增量
    #: （sync v3 StreamMux）· 承接清单第 15 条）。**只放行「差异说明」列措辞**；
    #: 等价程度列不变（部分等价保持 · 判据不弱化）。
    MATRIX_ROWS_UPDATABLE_BY_B27F1 = frozenset({"GraphRunStream"})

    #: **B34F1 白名单**（2026-12-18 · 文档 / 示例 Feature · 发起者要求精简 COMPAT.md）：
    #: 本 feature 对全部机读行做「语言精炼 · 删除过程性历史」的措辞重写（等价程度列
    #: **零变化**、符号集合**零变化**、必要裁决编号与上游来源锚点保留）。只放行
    #: 「差异说明」列措辞；等价程度仍受 `_degree_downgrade_violations` 约束。
    MATRIX_ROWS_UPDATABLE_BY_B34F1 = frozenset(
        {
            "AsyncGraphRunStream",
            "CachePolicy",
            "FreegraphError",
            "GetOp",
            "GraphRecursionError",
            "IndexConfig",
            "InvalidNamespaceError",
            "InvalidUpdateError",
            "Item",
            "ListNamespacesOp",
            "MatchCondition",
            "Message",
            "MessagesState",
            "NodeCancelledError",
            "NodeError",
            "NodeTimeoutError",
            "Op",
            "ParentCommand",
            "PutOp",
            "REMOVE_ALL_MESSAGES",
            "RemoveMessage",
            "Result",
            "RetryPolicy",
            "Runtime",
            "SearchItem",
            "SearchOp",
            "StateUpdate",
            "StreamWriter",
            "TracePolicy",
            "TraceQuery",
            "TraceSink",
            "default_retry_on",
            "omit_payload",
        }
    )

    def test_existing_contract_rows_are_unchanged(self, repo_root: Path) -> None:
        """**既有契约层行逐字未改** —— 与 git 中**上一版**逐字节比对。

        current 侧 = ``COMPAT.md``；baseline 侧按序取：
        ① ``HEAD:COMPAT.md``（存在且含机读段行）；
        ② 否则 ``HEAD:README.md``（迁移前旧矩阵）；
        ③ 两者都无矩阵行 ⇒ ``pytest.skip``。
        """
        contract = parse_manifest_symbols(
            repo_root / CONTRACT_API_MANIFEST, anchor=CONTRACT_MANIFEST_ANCHOR
        )
        current = {
            name: " | ".join(cells)
            for name, cells in compat_matrix_rows(_read_compat(repo_root))
            if name in contract
        }
        previous: dict[str, str] = {}
        source = ""
        for ref in (f"HEAD:{COMPAT_RELPATH}", "HEAD:README.md"):
            proc = subprocess.run(
                ["git", "show", ref],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                timeout=120,
            )
            if proc.returncode != 0:
                continue
            try:
                rows = compat_matrix_rows(proc.stdout)
            except AssertionError:
                continue
            candidate = {
                name: " | ".join(cells) for name, cells in rows if name in contract
            }
            if candidate:
                previous = candidate
                source = ref
                break
        if not previous:
            pytest.skip("无 git 历史版本可比对——「逐字未改」判据不可执行")

        whitelist = (
            self.MATRIX_ROWS_UPDATABLE_BY_B9F1
            | self.MATRIX_ROWS_UPDATABLE_BY_B11F1
            | self.MATRIX_ROWS_UPDATABLE_BY_B12F1
            | self.MATRIX_ROWS_UPDATABLE_BY_B7F3
            | self.MATRIX_ROWS_UPDATABLE_BY_B22F1
            | self.MATRIX_ROWS_UPDATABLE_BY_B23F1
            | self.MATRIX_ROWS_UPDATABLE_BY_B16F1
            | self.MATRIX_ROWS_UPDATABLE_BY_P4
            | self.MATRIX_ROWS_UPDATABLE_BY_B27F1
            | self.MATRIX_ROWS_UPDATABLE_BY_B34F1
        )
        changed = sorted(
            name
            for name in previous
            if name not in whitelist and previous[name] != current.get(name)
        )
        assert not changed, (
            f"既有契约层矩阵行被改动（baseline = {source}）：{changed}"
        )

        previous_degree = {
            name: previous[name].split(" | ")[2].strip() for name in previous
        }
        current_degree = {
            name: current[name].split(" | ")[2].strip()
            for name in current
            if len(current[name].split(" | ")) >= 3
        }
        violations = _degree_downgrade_violations(
            previous_degree, current_degree, whitelist
        )
        assert not violations, f"白名单行等价程度非法变化：{violations}"

    def test_selfcheck_rejects_send_and_command_downgrades(self) -> None:
        """**负向自检** —— Send 任意降级、Command 非定向降级都必须报出。"""
        assert _degree_downgrade_violations(
            {"Send": "行为等价"}, {"Send": "不支持"}, {"Send"}
        )
        assert _degree_downgrade_violations(
            {"Command": "部分等价"}, {"Command": "不支持"}, {"Command"}
        )
        assert _degree_downgrade_violations(
            {"Command": "行为等价"}, {"Command": "部分等价"}, {"Command"}
        ) == []

    def test_selfcheck_detects_a_missing_row(
        self, repo_root: Path, manifest_symbols: set[str]
    ) -> None:
        """**自检** —— 删掉一行 ⇒ 覆盖检查**确实报出**。"""
        text = _read_compat(repo_root)
        stripped = "\n".join(
            line
            for line in text.splitlines()
            if not line.strip().startswith("| `Send` |")
        )
        names = {name for name, _ in compat_matrix_rows(stripped)}
        missing = sorted(manifest_symbols - names)
        assert missing == ["Send"], missing


# ── G20 · 署名头 ───────────────────────────────────────────────────────


class TestSignatureHeaders:
    """门禁 **G20** —— 本 feature（含 2026-12-06 增量 · T051 清单增补）新建的
    13 个 ``.py`` MUST 带署名头。"""

    @pytest.mark.parametrize("relative_path", SIGNED_SOURCE_FILES)
    def test_file_carries_the_signature_header(
        self, repo_root: Path, relative_path: str
    ) -> None:
        """逐文件断言：首行**逐字**等于署名头，且 docstring 是**首个语句**。"""
        path = repo_root / relative_path
        assert path.is_file(), f"缺少文件：{relative_path}"
        violations = signature_header_violations(path)
        assert violations == [], "\n".join(violations)

    def test_selfcheck_detects_a_broken_header(self, tmp_path: Path) -> None:
        """**自检** —— 临时破坏署名头 ⇒ 门禁**确实报出**。"""
        path = tmp_path / "mod.py"
        path.write_text('"""docstring"""\n\nX = 1\n', encoding="utf-8")
        violations = signature_header_violations(path)
        assert violations, "缺署名头未被 G20 抓出"

        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert ast.get_docstring(tree) == "docstring"


# ── B2F2 增量（2026-12-06）· MessagesState / add_messages 门禁三件套 ──────
# T051 · SC-205 / SC-206 / SC-208（文档守卫）· 用例名钉死（quickstart §15.3 同口径）


def _snapshot_top_level_symbols() -> set[str]:
    """快照文件的**顶级条目**符号集合（``[class|function|constant] 名``）。"""
    import re as _re

    text = SNAPSHOT_PATH.read_text(encoding="utf-8")
    return set(
        _re.findall(r"^\[(?:class|function|constant)\] ([A-Za-z_][A-Za-z0-9_]*)", text, _re.M)
    )


class TestMessagesIncrementGates:
    """增量门禁三件套（T051）—— 依据 spec 增量节 FR-207 / FR-208 / SC-208。"""

    def test_messages_zero_import_gate(self) -> None:
        """**SC-205** 零依赖门禁：AST（载体+归约器模块与门面 · R2 同模块）+ 子进程 ``sys.modules``。"""
        paths = [
            SRC_DIR / "freegraph" / "contracts" / "message.py",
            SRC_DIR / "freegraph" / "graph.py",
        ]
        for path in paths:
            violations = import_violations(path)
            assert violations == [], "\n".join(violations)
        # 子进程口径（同进程 sys.modules 不可作依据 · G18 教训）
        out = run_in_subprocess(
            "import freegraph.graph, sys\n"
            "bad = [m for m in sys.modules if m.split('.')[0] in "
            "{'langchain', 'langgraph', 'langsmith', 'pydantic', 'typing_extensions'}]\n"
            "print('\\n'.join(sorted(bad)))"
        )
        assert out == "", f"import freegraph.graph 后 sys.modules 出现第三方包：{out}"

    def test_manifest_snapshot_matrix_sync(self) -> None:
        """**SC-206** 三处同步机读断言（G7 清单 / 门面清单 / 快照 / COMPAT · 缺一即红）。"""
        # ① 门面三处：__all__ == 门面清单 §0 == 快照顶级条目 == 增量冻结预期 10
        import freegraph.graph as facade_mod

        facade_manifest = parse_manifest_symbols(FACADE_MANIFEST)
        facade_all = set(facade_mod.__all__)
        assert facade_all == facade_manifest, "门面 __all__ 与 facade-api.md §0 清单不同步"
        assert _snapshot_top_level_symbols() == facade_all, "快照与门面导出面不同步"
        expected_facade_10 = {
            "StateGraph", "START", "END", "Send", "interrupt", "Command",
            "RunConfig", "get_stream_writer", "MessagesState", "add_messages",
            # ⚠️ 2026-12-13 B31F1 增量：10 → 11（+get_store · Q4 代决 + 追认 X-03 ·
            # 清单驱动纪律：本断言即「后续 feature 扩面时同批更新」的预期承载点）
            "get_store",
        }
        assert facade_all == expected_facade_10, (
            "门面导出面 != 增量冻结预期 10 名集合（SC-206 · 后续 feature 扩面时"
            "同批更新本断言 —— 清单驱动纪律）"
        )
        # ② 契约层两处：__all__ == B2F1 清单 §0 == 增量冻结预期 27
        import freegraph.contracts as contracts_mod

        contract_manifest = parse_manifest_symbols(
            CONTRACT_API_MANIFEST, anchor=CONTRACT_MANIFEST_ANCHOR
        )
        assert set(contracts_mod.__all__) == contract_manifest, (
            "契约层 __all__ 与 B2F1 public-api.md §0 清单不同步（G7）"
        )
        assert len(contract_manifest) == 52, (  # ⚠️ 2026-12-18 B30F1 增量：50 → 52（+AsyncGraphRunStream / NodeCancelledError） · ⚠️ 2026-12-15 B27F1 增量：49 → 50（+ParentCommand 载体 1 · T035 追认） · ⚠️ 2026-12-13 B31F1 增量：38 → 49（+Store 载体 11）
            f"G7 清单 != 50（实得 {len(contract_manifest)}）——增量冻结预期"
            "（⚠️ 2026-12-12 B29F1 增量：31 → 38 · 节点策略载体 7；"
            "此前 2026-12-11 B16F1 增量：30 → 31 · Q2=A / T-1 · StateUpdate；"
            "再此前 2026-12-10 B8F2 增量：29 → 30 · 裁定 14 / T-8）"
        )
        assert {"Message", "MessagesState", "RemoveMessage", "REMOVE_ALL_MESSAGES"} <= contract_manifest
        # ③ COMPAT：5 个新符号各恰一行（G19 取行源 · 缺行即红）
        rows = compat_matrix_rows(read_compat_text(REPO_ROOT))
        counts = Counter(sym for sym, _ in rows)
        for sym in (
            "MessagesState", "add_messages", "Message",
            "RemoveMessage", "REMOVE_ALL_MESSAGES",
        ):
            assert counts.get(sym) == 1, f"COMPAT 矩阵 '{sym}' 行数 != 1（SC-206 缺一即红）"

    def test_compat_messages_relationship_guard(self) -> None:
        """**SC-208 文档守卫断言**（宪法 v1.13.0 口径）：COMPAT ``add_messages`` 行
        「差异说明」列含与 demo ``operator.add`` 的语义关系表述（缺表述即红）。"""
        rows = compat_matrix_rows(read_compat_text(REPO_ROOT))
        row = next((cells for sym, cells in rows if sym == "add_messages"), None)
        assert row is not None, "COMPAT 矩阵缺 add_messages 行"
        joined = " ".join(row)
        assert "operator.add" in joined, "add_messages 行缺 operator.add 关系表述（SC-208）"
        assert "教学用" in joined, "add_messages 行缺「教学用最小归约器」关系表述（SC-208）"
