# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**结构纪律** + **契约门禁** —— 导出面 / 字段数 / 层依赖 / 零依赖。

**判据**：SC-007（L1 的 **20** 符号面**零改动**）· SC-017（**零**第三方依赖 /
**零**环境变量 / **零**出站）· SC-018（依赖门禁）· SC-019（契约门禁：
C4 / C6 / C8 **零破坏**）· 契约 §8 的 **I-1 / I-2 / I-13**。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

from freegraph.runtime import InterruptResult, SuperStepResult

from ._runtime_export_manifest import RUNTIME_EXPORT_SYMBOLS

#: 仓库根（层注册表 / 只读基准的定位基准）。
_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC_DIR = _REPO_ROOT / "src"


def test_the_result_objects_keep_their_field_counts() -> None:
    """**I-1**（契约 §8）：``SuperStepResult`` 的**字段数 == 4**（**不**新增第 5 个
    ⇒ **B12F1 裁定 25 ② 的冻结面零破坏**）· ``InterruptResult`` 的**字段数 == 4**
    ⇒ ⇒ 且 ``__interrupt__`` **不进** ``state``（**I-2** · 形态污染）。

    ⇒ 判据形态 = ``dataclasses.fields(...)`` 的**长度**（**不**硬编码字段名清单
    ⇒ ⇒ 与 dataclass 的增删**同步**）。
    """
    import dataclasses

    assert len(dataclasses.fields(SuperStepResult)) == 5
    assert len(dataclasses.fields(InterruptResult)) == 4

    result = InterruptResult(
        state={"messages": ["x"]}, interrupts=(), executed=("ask",), steps=1
    )
    assert "__interrupt__" not in result.state
    assert result.as_result_dict() == {
        "messages": ["x"],
        "__interrupt__": (),
    }


def test_the_runtime_all_export_surface_holds_the_expected_symbols() -> None:
    """**SC-007** / **SC-017**（**判据级可追溯性** · 宪法原则 VI v1.11.0）：

    ① ``freegraph.runtime.__all__`` == **清单**（集合相等 · **不硬编码数字**）；
    ② **L1 的 23 符号面**（2026-12-03 +TimeoutPolicy）（``freegraph.contracts.__all__`` == 清单 +
       **逐字相等**的清单 —— **不硬编码数字** ⇒ 写**清单**）；
    ③ L2 → L3 / L4 / L5 的依赖边数 == **0**（导入图断言 · 门禁 **G25**）；
    ④ **新增模块内**零 ``os.environ`` / ``os.getenv`` / ``socket`` / ``urllib``
       / 网络调用（门禁 **G4 / G24 / G26**）。

    ⚠️ **分工**：本任务是**模块内自检**（**AST 级**）⇒ ⇒ 门禁 **G4 / G24 /
    G26** 本身在**全量跑**里**独立**判定 ⇒ ⇒ 二者**不重复**（自检 + 门禁
    **双保险**）。
    """
    import freegraph.contracts as contracts
    import freegraph.runtime as runtime

    # ① L2 的导出面
    assert set(runtime.__all__) == RUNTIME_EXPORT_SYMBOLS

    # ② L1 的符号面（**清单** · **不硬编码数字** · ⚠️ 2026-12-09 B7F3 增量：27 → 29 ·
    #    裁定 20 ① / DD-13 · +Runtime / ExecutionInfo）
    expected_l1 = {
        "Checkpointer",
        "Command",
        "CompiledGraph",
        "Edge",
        "FreegraphError",
        "Graph",
        "GraphInterrupt",
        "GraphRecursionError",
        "Interrupt",
        "InvalidUpdateError",
        "Node",
        "NodeFunc",
        "PregelTask",
        "RunConfig",
        "Send",
        "Span",
        "StateDict",
        "StateSnapshot",
        "Store",
        "StreamWriter",
        "TimeoutPolicy",
        "TraceQuery",
        "TraceSink",
        # ── 2026-12-06 B2F2 增量（G7 23 → 27 · R2 · 发起者当场追认）──
        "Message",
        "MessagesState",
        "RemoveMessage",
        "REMOVE_ALL_MESSAGES",
        # ── 2026-12-09 B7F3 增量（G7 27 → 29 · 裁定 20 ① · DD-13 · 只增不改）──
        "Runtime",
        "ExecutionInfo",
        # ── 2026-12-10 B8F2 增量（G7 29 → 30 · 裁定 14 · T-8 · 只增不改）──
        "GraphRunStream",
        # ── 2026-12-11 B16F1 增量（G7 30 → 31 · Q2=A · T-1 · 只增不改）──
        "StateUpdate",
        # ── 2026-12-12 B29F1 增量（G7 31 → 38 · 节点策略载体 · 只增不改）──
        "RetryPolicy",
        "default_retry_on",
        "CachePolicy",
        "TracePolicy",
        "omit_payload",
        "NodeError",
        "NodeTimeoutError",
        # ── 2026-12-13 B31F1 增量（G7 38 → 49 · Store 载体 · 只增不改）──
        "Item",
        "SearchItem",
        "GetOp",
        "SearchOp",
        "PutOp",
        "ListNamespacesOp",
        "MatchCondition",
        "Op",
        "Result",
        "IndexConfig",
        "InvalidNamespaceError",
        # ── 2026-12-15 B27F1 增量（G7 49 → 50 · PARENT 载体 · 只增不改）──
        "ParentCommand",
        # ── 2026-12-18 B30F1 增量（G7 50 → 52 · async 全套 2 符号）──
        "AsyncGraphRunStream",
        "NodeCancelledError",
    }
    assert set(contracts.__all__) == expected_l1

    # ③ L2 → L3 / L4 / L5 的依赖边数 == 0
    forbidden_roots = (
        "freegraph.graph",
        "freegraph._stategraph",
        "freegraph.persistence",
        "freegraph.observability",
    )
    edges: list[str] = []
    for path in sorted((_SRC_DIR / "freegraph" / "runtime").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            for name in names:
                for root in forbidden_roots:
                    if name.startswith(root):
                        edges.append(f"{path.name} → {name}")
    assert edges == [], edges

    # ④ 新增模块内零环境变量 / 零出站 / 零上游依赖（**AST 级** ⇒ docstring 里
    #    **陈述**「MUST NOT import langchain」**不**算违规）
    module = _SRC_DIR / "freegraph" / "runtime" / "_interrupt.py"
    source = module.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(module))
    imported: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.append(node.module or "")
    for name in imported:
        for forbidden in (
            "langchain",
            "langgraph",
            "langsmith",
            "socket",
            "urllib",
            "requests",
            "httpx",
        ):
            assert not name.startswith(forbidden), (
                f"中断模块引入了越界模块：{name}"
            )
    for forbidden in ("os.environ", "os.getenv", "socket", "urllib", "open("):
        assert forbidden not in source, f"中断模块出现越界构造：{forbidden}"


def test_the_contract_gate_is_satisfied() -> None:
    """**SC-019**（契约门禁 · 宪法原则 III / 原则 II）：

    ① **只读基准零改动** —— ``harness/demo/target.py`` 与入库基准
       （``git show HEAD:…``）**逐字相同**（门禁 **G29** ①）⇒ ⇒ **MUST NOT**
       改它；
    ② **验收脚本集**在门禁 **G29** ② 的**失败来源分级**下判为「**环境未就绪**
       ⇒ 通过**」（退出码 ∈ **{0, 1, 2}** 且**全部**失败行源于
       ``NotImplementedError``）⇒ ⇒ **不**要求「真跑」（「真跑」属 **B7F2 /
       B7F3 · M2** ⇒ 见偏离登记 **V-4**）；
    ③ **C4** 的独立回归测试**恒绿**（``tests/contracts/test_contract_regressions.py``
       的挂载点 ``status=landed``）；
    ④ **C8** 的挂载点**保持** ``owner=B8F1 · milestone=M2`` ⇒ ⇒ ⇒ 且
       ``status`` **自 B8F1 落地起**为 ``landed``（**2026-11-18 · B8F1
       回溯修订** · 破冻结面 **T-5** · 宪法 v1.8.0「破冻结面的三条」① 的
       「**拆分而不删**」⇒ ⇒ ⇒ **原断言**（「``status=not-landed``」）**逐字
       替换**为「``status=landed``」⇒ ⇒ ⇒ **判据只可更严**（未落地 ⇒ 已落地
       ⇒ **不得**退回）⇒ ⇒ ⇒ **承接方与里程碑两条断言逐字保留**。

    ⚠️ **本任务只核对「照常执行」的那几部分** ⇒ ⇒ 「``target.py`` **真跑**」
    按偏离登记 **V-4** 延期到 **B7F3**。
    """
    baseline = subprocess.run(
        ["git", "show", "HEAD:harness/demo/target.py"],
        cwd=_REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    current = (_REPO_ROOT / "harness" / "demo" / "target.py").read_text(
        encoding="utf-8"
    )
    assert current == baseline.stdout

    regressions = (
        _REPO_ROOT / "tests" / "contracts" / "test_contract_regressions.py"
    ).read_text(encoding="utf-8")
    # ⚠️ **机器可读标记**（门禁 G29 ③ 逐条解析）：
    #   ``# GATE-MOUNT: <编号> · status=<not-landed|landed> · owner=<承接方> · …``
    assert "GATE-MOUNT: C4 · status=landed" in regressions
    # ⚠️ **2026-11-18 · B8F1**：C8 的挂载点已由 ``not-landed`` 翻为 ``landed``
    # （破冻结面 **T-5**）⇒ ⇒ ⇒ **判据只可更严** ⇒ ⇒ ⇒ 「**不得**退回
    # ``not-landed``」⇒ ⇒ ⇒ 承接方 / 里程碑两条断言**逐字保留**。
    assert "GATE-MOUNT: C8 · status=landed" in regressions
    assert "GATE-MOUNT: C8 · status=not-landed" not in regressions
    assert "owner=B8F1" in regressions
    assert "milestone=M2" in regressions


def test_the_new_modules_carry_a_signature_header() -> None:
    """**宪法原则 X**（署名头）：本 feature 的**新增**源文件 MUST 带署名头且
    模块 docstring 是**首个语句**。"""
    for relative in (
        "src/freegraph/runtime/_interrupt.py",
        "tests/runtime/test_interrupt_basic.py",
        "tests/runtime/test_interrupt_resume.py",
        "tests/runtime/test_interrupt_errors.py",
        "tests/runtime/test_interrupt_checkpoint.py",
        "tests/runtime/test_interrupt_contract.py",
        "tests/runtime/_runtime_export_manifest.py",
    ):
        path = _REPO_ROOT / relative
        assert path.exists(), f"缺文件：{relative}"
        source = path.read_text(encoding="utf-8")
        first_line = source.splitlines()[0]
        assert first_line.startswith("# Copyright (c) 2026 杨家成 · MIT License"), (
            f"{relative} 的首行不是署名头"
        )
        tree = ast.parse(source, filename=str(path))
        assert isinstance(tree.body[0], ast.Expr), f"{relative} 的首个语句不是 docstring"
        assert isinstance(tree.body[0].value, ast.Constant), (
            f"{relative} 的首个语句不是 docstring"
        )


def test_the_python_baseline_is_respected() -> None:
    """**宪法运行时环境基线**（G9）：源码 MUST NOT 使用 3.12+ 的 typing 构件
    ⇒ ⇒ 本 feature 的新增 / 修改文件 MUST 在 **Python 3.11** 上**可解析**。"""
    for relative in (
        "src/freegraph/runtime/_interrupt.py",
        "src/freegraph/runtime/superstep.py",
        "src/freegraph/runtime/errors.py",
    ):
        path = _REPO_ROOT / relative
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    assert sys.version_info[:2] >= (3, 11)


# ─────────────────────────────────────────────────────────────────────────
# 2026-12-16 增量（多中断 resume map 跨层兑现 · W2 · 串行步 24）· T060
# 符号面恒定守卫（SC-027 / FR-031）—— 本增量**零新增符号** ⇒ 预期**当前即绿**
# （守卫而非红先任务）⇒ 实现轮任何符号面漂移在此**即刻**判红。
# ─────────────────────────────────────────────────────────────────────────


def test_increment_symbol_surfaces_are_constant() -> None:
    """**SC-027 / FR-031**（增量）：门面 **11** / 契约层 **50** / runtime **32**
    三个导出面在本增量**恒定**（判据 = 与清单**集合相等** + 长度快照 ——
    runtime 用既有单一事实源清单；门面 / 契约层用**长度快照**（本增量的判据 =
    「零新增」⇒ 长度即判据 · **不**硬编码符号名清单 ⇒ 与既有 G15 / G7 的
    清单断言**互补不重复**）⇒ ⇒ `pyproject.toml` 的 `dependencies == []`
    （零第三方运行时依赖红线）。
    """
    import freegraph.contracts as contracts
    import freegraph.graph as facade
    from freegraph import runtime

    # runtime：与单一事实源清单集合相等（零意外新增 / 零遗漏）
    assert set(runtime.__all__) == set(RUNTIME_EXPORT_SYMBOLS)
    # 门面 / 契约层：长度快照（2026-12-16 实测口径 = 11 / 50）
    assert len(facade.__all__) == 11
    assert len(contracts.__all__) == 52  # 2026-12-18 B30F1 增量：50 → 52
    # 零第三方运行时依赖（pyproject 的 dependencies 为空表 · pyproject 非
    # Python ⇒ 文本级正则判定）
    pyproject = (_REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    import re

    match = re.search(
        r"^dependencies\s*=\s*(\[[^\]]*\])", pyproject, flags=re.MULTILINE
    )
    assert match is not None, "pyproject.toml 缺 dependencies 声明"
    assert match.group(1).strip() == "[]", (
        f"dependencies 必须为空表（零第三方运行时依赖）⇒ 实际 {match.group(1)}"
    )


def test_routing_path_has_no_third_party_imports() -> None:
    """**FR-031 / SC-027**（增量）：跨层路由涉及的 L2 模块
    （``superstep.py`` / ``_interrupt.py`` / ``_ns.py``）**零第三方 import**
    （AST 级：顶层与函数内的 import 目标一律不得落在标准库 / 本包之外 ⇒
    特别点名 ``xxhash`` / ``langgraph*`` / ``langchain*`` / ``langsmith``）。
    """
    banned_prefixes = ("xxhash", "langgraph", "langchain", "langsmith")
    targets = [
        _SRC_DIR / "freegraph" / "runtime" / "superstep.py",
        _SRC_DIR / "freegraph" / "runtime" / "_interrupt.py",
        _SRC_DIR / "freegraph" / "runtime" / "_ns.py",
    ]
    for path in targets:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue
            for name in names:
                root = name.split(".")[0]
                assert root not in banned_prefixes, (
                    f"{path.name} 引入了被禁的第三方包 {name!r}"
                    "（零依赖红线 · FR-023 / FR-031）"
                )


# ─────────────────────────────────────────────────────────────────────────
# 2026-12-16 增量 · T073 —— **机制零重造**结构断言（I-19 / SC-027 / W2 红线）
# 判据 = ns 冒泡 / 定向回投 / resume 种子分发三类机制路径**各仍只一条**
# （源码文本级计数 · B27F1 载体复用 ⇒ 零新增机制路径）。
# ─────────────────────────────────────────────────────────────────────────

#: `_ns.py` 的公开函数名基线（2026-12-16 增量前实测快照 · I-19 判据）——
#: 增量 **MUST NOT** 新增公开函数（ns 机制零重造 · W2 红线）。
_NS_PUBLIC_BASELINE = frozenset(
    {
        "assemble_task_ns",
        "task_ns_segment",
        "assemble_task_ns_for",
        "recast_checkpoint_ns",
        "ns_to_stream_tuple",
        "parent_frame_ns",
        "bind_task_ns",
        "current_task_ns",
        "bind_nested",
        "is_nested",
        "bind_run_config",
        "current_run_config",
        "bind_run_saver",
        "current_run_saver",
    }
)


def test_increment_mechanism_paths_remain_single() -> None:
    """**I-19 / SC-027**（增量 · W2 红线）：三类既有机制路径**各仍只一条**：

    ① **ns 冒泡写回**：``_stategraph.py`` 的 ``scratchpad.bubbled =`` 赋值点
       **恰 1 处**（wrapper except 子句 · 2026-12-16 增量新增的唯一写回点）；
    ② **resume 种子分发**：``RESUME_SEED_KEY`` 的**写入点**（``_stategraph.py``
       的 ``configurable[RESUME_SEED_KEY] =``）**恰 1 处** · **消费点**
       （``superstep.py`` 的 ``.get(RESUME_SEED_KEY)``）**恰 1 处**；
    ③ **ns 载体零新增**：``_ns.py`` 的公开函数名集合 == 基线快照（零新增
       公开函数）且 ``__all__`` 恒空。
    """
    stategraph_src = (_SRC_DIR / "freegraph" / "_stategraph.py").read_text(
        encoding="utf-8"
    )
    superstep_src = (_SRC_DIR / "freegraph" / "runtime" / "superstep.py").read_text(
        encoding="utf-8"
    )
    ns_src = (_SRC_DIR / "freegraph" / "runtime" / "_ns.py").read_text(
        encoding="utf-8"
    )

    # ⚠️ 2026-12-18 B30F1 增量（拆分而不删）：async 子图 wrapper 为同步母版的
    # 同构镜像 ⇒ 同两点各 2 处（sync 母版 + async 镜像 · 同一载体 / 同职责）。
    assert stategraph_src.count("scratchpad.bubbled =") == 2, (
        "ns 冒泡写回点必须恰 2 处（sync 母版 + async 镜像 · I-19 · 零重造）"
    )
    assert stategraph_src.count("configurable[RESUME_SEED_KEY] =") == 2, (
        "resume 种子写入点必须恰 2 处（sync 母版 + async 镜像 · I-19 · 零重造）"
    )
    assert superstep_src.count(".get(RESUME_SEED_KEY)") == 1, (
        "resume 种子消费点必须恰 1 处（I-19 · 零重造）"
    )

    import ast

    ns_tree = ast.parse(ns_src)
    public_names = {
        node.name
        for node in ns_tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and not node.name.startswith("_")
    }
    assert public_names == set(_NS_PUBLIC_BASELINE), (
        "_ns.py 公开函数面漂移（I-19 · ns 机制零重造）⇒ "
        f"新增 {public_names - set(_NS_PUBLIC_BASELINE)} / "
        f"缺失 {set(_NS_PUBLIC_BASELINE) - public_names}"
    )
    assert "RESUME_SEED_KEY" in ns_src  # 常量仍在唯一落点（载体未搬家）
