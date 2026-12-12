#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**B2F2** 人工验收脚本（公开 API 门面 + API 签名快照 + 顶层包惰性）。

定位
----
本脚本是 **B2F2 这个 feature 的人工验收入口**——**开发期**（v1.0 之前）逐 feature
验收用；**v1.0 完成后的端到端验收**在 `harness/demo/`。

它把 B2F2 的验收判据 **A1–A4** 与关键成功标准 **SC-001 / SC-002 / SC-003 /
SC-005 / SC-006 / SC-007 / SC-008 / SC-009 / SC-010 / SC-011 / SC-012 /
SC-013 / SC-014 / SC-015 / SC-016 / SC-017 / SC-018 + 增量 SC-201…SC-208**
逐条落成**可判定的断言**，跑一遍就知道「门面到底交付到位没有」。

覆盖的分组：

* **A1** 门面的 10 个符号齐备 · 可导入 · ``START`` / ``END`` 取值 · 构造与**已接线**语义
* **A2** API 签名快照**已入库**且与门面**逐字节一致**（+ **可复现**）
* **A3** **顶层包惰性**（``import freegraph`` 不连带加载任何子模块）
* **A4** **B2F2 增量**（``MessagesState`` / ``add_messages`` · SC-201…SC-208 · 2026-12-06）
* **形状门禁** 门面**零实现体** · **依赖卫生**（零第三方 / 零环境变量 / 零 I/O）
* **冻结面审计** 兼容矩阵（**唯一权威 = ``COMPAT.md``** · G8 / G19 取行源）覆盖门面
  10 个符号 · 契约层 27 个符号面

> ⚠️ **2026-12-06 基线同步更新**：本脚本此前停留在 M0 交付时点（7 符号 · 未接线语义 ·
> Send 冻结 · 契约层 20 · 矩阵从 README 取行）——现同步到**现行冻结面**：门面 **10**
> （B8F2 +1 · B2F2 增量 +2）· 契约层 **27**（含 B2F2 增量 +4 · R2）· Send = **可变 +
> 可哈希 + timeout**（B1F1 2026-12-03 · Y-03 撤销）· 四方法与 ``interrupt`` **已接线**
> （B6F1 / B7F2 / B10F1 · 未接线语义判据作废）· schema 接受面 =「是类 + 有
> ``__annotations__``」（B4F1 · 校验在 compile 期 fail-fast）· 依赖闭包判据**过滤
> extras**（``[otlp]`` 唯一具名例外 · 宪法 v1.17.0）· 新增 **A4** 增量验收节。

> ⚠️ **2026-12-09 基线同步更新（B7F3 增量）**：契约层符号面 **27 → 29**（+``Runtime`` /
> ``ExecutionInfo`` · 裁定 20 ① · DD-13 · 只增不改）· 门面 **10** 不变（不转出）·
> SC206 / SC015 / SC207 的计数断言与标签同批更新。

依赖
----
**只 import Python 标准库**（+ 被验收的 ``freegraph`` 本身）——**零第三方依赖**。

两态运行
--------
| 情形 | 行为 |
|---|---|
| 当前环境**已安装** freegraph | 测**发行产物**（依赖闭包那条判据可真跑） |
| 当前环境**未安装** | 自动把 ``<repo>/src`` 插入 ``sys.path``（源码优先），测**源码树**；依赖闭包那条判**不判失败**，标「◌ 环境未就绪」 |

用法
----
    python3 harness/verification/B2F2/acceptance.py                    # 跑全部
    python3 harness/verification/B2F2/acceptance.py --record out.md    # 同时生成验收记录片段
    python3 harness/verification/B2F2/acceptance.py --require-installed # 把「未安装」判为失败

退出码：``0`` = PASS · ``1`` = FAIL · ``2`` = 环境未就绪。
"""

from __future__ import annotations

import argparse
import ast
import difflib
import os
import platform
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
SPEC_DIR = REPO_ROOT / "specs" / "b2f2-public-api-facade"
CONTRACTS_DIR = SPEC_DIR / "contracts"
FACADE_MANIFEST = CONTRACTS_DIR / "facade-api.md"
SNAPSHOT_PATH = CONTRACTS_DIR / "public-api-snapshot.txt"
README = REPO_ROOT / "README.md"
#: 兼容矩阵的**唯一权威**（G8 / G19 的取行源 · COMPAT.md「维护规则」）。
COMPAT = REPO_ROOT / "COMPAT.md"
SIGNATURE_HEADER = (
    "# Copyright (c) 2026 杨家成 · MIT License · "
    "https://github.com/yangjiacheng1996/freegraph"
)

#: 门面导出面的 **10 个**符号（**手写**权威在 ``facade-api.md`` §0 ·
#: ⚠️ 2026-12-06 B2F2 增量：8 → 10 · +``MessagesState`` +``add_messages`` · R2）。
EXPECTED_SYMBOLS = {
    "StateGraph",
    "START",
    "END",
    "Command",
    "Send",
    "interrupt",
    "RunConfig",
    "get_stream_writer",
    # ── 2026-12-06 B2F2 增量 ──
    "MessagesState",
    "add_messages",
}

#: 本 feature（含增量）**新建**的 12 个 ``.py``（门禁 G20 的扫描清单 · 与
#: ``tests/facade/_gatesupport.py`` 的 ``SIGNED_SOURCE_FILES`` 同步 ·
#: ⚠️ 2026-12-06：``_primitives.py`` 已随 B11F1 删除 · +3 个增量新文件）。
SIGNED_SOURCE_FILES = (
    "src/freegraph/graph.py",
    "src/freegraph/_stategraph.py",
    "tests/facade/__init__.py",
    "tests/facade/conftest.py",
    "tests/facade/_gatesupport.py",
    "tests/facade/_snapshot_tools.py",
    "tests/facade/test_facade.py",
    "tests/facade/test_api_snapshot.py",
    "tests/facade/test_facade_gates.py",
    # ── 2026-12-06 B2F2 增量（T051 G20 清单增补 · R2）──
    "src/freegraph/contracts/message.py",
    "tests/facade/test_messages_state.py",
    "tests/differential/test_b2f2_messages_parity.py",
)

#: 门面**零实现体**的门禁判据（AST）。
FORBIDDEN_BODY_STATEMENTS = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)

#: 门面**零**第三方 import / 零环境变量 / 零出站（门禁 G17 的两档判据）。
FORBIDDEN_THIRD_PARTY = ("langchain", "langgraph", "langsmith", "pydantic")
FORBIDDEN_LAYERS = ("persistence", "observability")
FORBIDDEN_ENV_ATTRS = ("environ", "environb", "getenv")
FORBIDDEN_IO_MODULES = ("socket", "urllib", "http", "subprocess")

#: 兼容矩阵的章节定位（**不扫全文**）。
COMPAT_MATRIX_PATTERN = re.compile(
    r"^## API 兼容矩阵\s*$(.*?)(?=^## |\Z)", re.S | re.M
)

#: 导入开销预算（FR-019 / SC-018）。
IMPORT_BUDGET_SECONDS = 0.120


# ─────────────────────────────────────────────────────────────────────────────
# 极简断言框架（与 harness/verification/B2F1/acceptance.py 同款：单文件可独立运行）
# ─────────────────────────────────────────────────────────────────────────────
_CHECKS = 0
_FAILED: list[str] = []
_SOFT: list[str] = []
_SECTION = ""


def section(title: str) -> None:
    global _SECTION
    _SECTION = title
    print(f"\n[{title}]")


def check(cond: object, label: str, detail: str = "") -> bool:
    global _CHECKS
    _CHECKS += 1
    ok = bool(cond)
    if not ok:
        _FAILED.append(f"{_SECTION} · {label}" + (f" — {detail}" if detail else ""))
    print(f"  {'✔' if ok else '✘'} {label}" + (f"  ({detail})" if detail and not ok else ""))
    return ok


def soft(cond: object, label: str, note: str = "") -> bool:
    """**环境未就绪**的检查：不判失败，只标注「待环境就绪」。"""
    global _CHECKS
    _CHECKS += 1
    ok = bool(cond)
    if not ok:
        _SOFT.append(f"{_SECTION} · {label}" + (f" — {note}" if note else ""))
    print(f"  {'✔' if ok else '◌'} {label}" + (f"  ({note})" if note and not ok else ""))
    return ok


def eq(actual: object, expected: object, label: str) -> bool:
    return check(actual == expected, label, f"期望 {expected!r}，实际 {actual!r}")


# ─────────────────────────────────────────────────────────────────────────────
# 加载门面
# ─────────────────────────────────────────────────────────────────────────────
def _load_facade() -> tuple[Any, str]:
    """导入 ``freegraph.graph``，返回 ``(模块, 模式说明)``。"""
    try:
        import freegraph.graph as graph

        return graph, "发行产物（当前环境已安装 freegraph）"
    except ImportError:
        src = REPO_ROOT / "src"
        if not src.is_dir():
            raise
        sys.path.insert(0, str(src))
        import freegraph.graph as graph

        return graph, f"源码树（{src} 已注入 sys.path）"


def _installed() -> bool:
    """当前环境**是否已安装** freegraph。"""
    try:
        import importlib.metadata as md

        md.version("freegraph")
    except Exception:  # noqa: BLE001
        return False
    return True


def _dependency_closure(pkg: str) -> set[str]:
    """展开 ``pkg`` 的**依赖闭包**（不含 ``pkg`` 自身）。"""
    from importlib.metadata import requires as _requires

    def _deps(name: str) -> list[str]:
        try:
            specs = _requires(name) or []
        except Exception:  # noqa: BLE001
            return []
        out: list[str] = []
        for spec in specs:
            # ⚠️ 2026-12-06：**过滤 extras 条件依赖**——「基础安装的依赖闭包」
            # 不含 optional extra（``[otlp]`` 是唯一具名例外 · 宪法 v1.17.0 ·
            # B21F1）；原实现把 ``extra == "otlp"`` 的 spec 也计入 ⇒ 在带
            # extras 的环境里**假红**。
            if "extra" in spec:
                continue
            head = spec.split(";")[0]
            dep = head.split("[")[0].split(">")[0].split("<")[0].split("=")[0].strip()
            if dep:
                out.append(dep)
        return out

    seen: set[str] = set()
    stack = _deps(pkg)
    while stack:
        name = stack.pop()
        key = name.lower().replace("_", "-")
        if key in seen:
            continue
        seen.add(key)
        stack.extend(_deps(name))
    return seen


# ─────────────────────────────────────────────────────────────────────────────
# A1 · 门面的 7 个符号齐备
# ─────────────────────────────────────────────────────────────────────────────
def case_facade_surface(graph: Any) -> None:
    section("A1 · 门面导出面（10 个符号）+ 常量取值")

    exports = set(graph.__all__)
    public = {name for name in vars(graph) if not name.startswith("_")}
    eq(sorted(exports), sorted(EXPECTED_SYMBOLS), "SC003 __all__ 恰为 10 个符号")
    eq(public, EXPECTED_SYMBOLS, "SC003 模块内公开名集合恰为同一集合")
    for name in sorted(EXPECTED_SYMBOLS):
        check(hasattr(graph, name), f"符号 {name} 可从门面直接取到")
    eq(graph.START, "__start__", "SC002 START == '__start__'")
    eq(graph.END, "__end__", "SC002 END == '__end__'")
    check(type(graph.START) is str and type(graph.END) is str, "SC002 两个常量均为 str")


def case_reexported_identity(graph: Any) -> None:
    section("A1 · 契约层转出对象的**同一性**（FR-004）")
    import freegraph.contracts as contracts

    check(graph.Command is contracts.Command, "Command 是契约层的同一对象（非副本 / 非子类）")
    check(graph.RunConfig is contracts.RunConfig, "RunConfig 是契约层的同一对象")


def case_constructor_and_wired(graph: Any) -> None:
    """构造语义（零校验 · 校验在 compile 期）+ **已接线**语义。

    ⚠️ **2026-12-06 基线同步**：原「未接线语义」判据（四方法 + ``interrupt`` 一律抛
    ``NotImplementedError``）是 **M0 交付时点**的口径——接线已由 **B6F1**（构建）/
    **B7F2**（compile）/ **B10F1**（interrupt）交付 ⇒ 判据同步为「**已接线**：
    不再抛未接线异常 + 显式失败语义」（行为深度的完整验收归各接线 feature 自己的
    acceptance）。schema 接受面 =「是类 + 有 ``__annotations__``」（**B4F1** ·
    非法 schema 在 **compile 期** fail-fast ⇒ ``InvalidSchemaError``）。
    """
    section("A1 · 构造语义与**已接线**语义（2026-12-06 基线同步）")

    instance = graph.StateGraph({"count": 0})
    check(instance is not None, "SC010 StateGraph(schema) 构造成功（构造期零校验）")
    private = [k for k in vars(instance) if not k.startswith("_")]
    eq(private, [], "SC016 实例封装：vars 全部私有（无公开属性泄漏）")
    check("_schema" in vars(instance), "SC010 schema 存于私有 _schema")
    # ⚠️ **2026-11-12 上游对齐 P3**：构造签名**逐字对齐上游**
    # （``state_schema`` / ``context_schema`` / … · 上游 ``langgraph/graph/state.py:216-224``）
    # ⇒ **第二个位置参数** = ``context_schema``（**可选**）⇒ **合法** ⇒ 越界点顺延到**第三个**。
    two = graph.StateGraph({"count": 0}, {"user": "x"})
    check(two is not None, "SC010 StateGraph(schema, context_schema) 构造成功（上游同款）")
    try:
        graph.StateGraph({"count": 0}, {"user": "x"}, "extra")
        check(False, "SC010 StateGraph(schema, ctx, extra) 抛 TypeError", "未抛异常")
    except TypeError:
        check(True, "SC010 StateGraph(schema, ctx, extra) 抛 TypeError")

    # B4F1：非法 schema（非类）在 **compile 期** 显式拒绝（fail-fast · MUST NOT 静默）
    try:
        instance.compile()
        check(False, "SC010/B4F1 非法 schema 的 compile 显式失败", "未抛异常（静默）")
    except Exception as exc:  # noqa: BLE001
        eq(type(exc).__name__, "InvalidSchemaError",
           "SC010/B4F1 非法 schema 的 compile ⇒ InvalidSchemaError（显式失败）")

    # 已接线（B6F1 / B7F2）：构建方法**不再**抛未接线异常
    wired = graph.StateGraph(graph.MessagesState)
    check(wired.add_node("n", lambda state: {}) is wired, "SC011 add_node 已接线（链式返回自身 · B6F1）")
    wired.add_edge(graph.START, "n")
    check(True, "SC011 add_edge 已接线（B6F1）")
    wired.add_conditional_edges("n", lambda s: graph.END, [graph.END])
    check(True, "SC011 add_conditional_edges 已接线（B8F1）")
    compiled = wired.compile()
    check(compiled is not None and hasattr(compiled, "invoke"), "SC011 compile 已接线（B7F2 · 产物带 invoke）")

    # interrupt 已接线（B10F1）：图运行外显式失败（InterruptError · MUST NOT 未接线异常）
    try:
        graph.interrupt("x")
        check(False, "SC011 interrupt 在图运行外显式失败", "未抛异常")
    except Exception as exc:  # noqa: BLE001
        eq(type(exc).__name__, "InterruptError",
           "SC011 interrupt 已接线（B10F1 · 图运行外 ⇒ InterruptError 显式失败）")


def case_send_semantics(graph: Any) -> None:
    """Send 的**现行冻结面**（B1F1 2026-12-03 · Y-03 撤销）：可变 + 可哈希 + timeout。

    ⚠️ **2026-12-06 基线同步**：原判据（不可变 / 显式 ``__hash__ = None``）是
    **B1F1 载体对齐前**的口径——现行面 = **上游同款**（可变 · 可哈希 · ``timeout``
    字段 · COMPAT ``Send`` 行）；``arg`` 不可哈希 ⇒ ``hash`` 抛 ``TypeError``
    （``facade-api.md`` §2）。
    """
    section("A1 · Send 的可变 / 可哈希 / timeout / 两种调用形态（B1F1 对齐面）")

    positional = graph.Send("w", 1)
    keyword = graph.Send(node="w", arg=1)
    eq(positional, keyword, "SC017 位置与关键字两种形态等价")
    positional.node = "other"
    check(positional.node == "other", "SC017 Send 可变（改属性成功 · 上游同款 · Y-03 撤销）")
    check(hash(graph.Send("w", 1)) is not None, "SC017 Send 可哈希（arg 可哈希时 · 上游同款）")
    try:
        hash(graph.Send("w", {"n": 1}))
        check(False, "SC017 arg 不可哈希 ⇒ hash 抛 TypeError", "hash 成功")
    except TypeError:
        check(True, "SC017 arg 不可哈希 ⇒ hash 抛 TypeError")
    check(graph.Send("w", 1).timeout is None, "SC017 timeout 字段缺省 None")
    check(hasattr(graph.Send, "timeout"), "SC017 timeout 字段存在（B1F1 载体）")


# ─────────────────────────────────────────────────────────────────────────────
# A2 · API 签名快照
# ─────────────────────────────────────────────────────────────────────────────
def _render_snapshot(graph: Any) -> str:
    """用测试侧的渲染器重现快照文本（**纯函数**）。"""
    sys.path.insert(0, str(REPO_ROOT / "tests"))
    from facade._snapshot_tools import render_api_snapshot  # noqa: PLC0415

    namespace = {
        key: value for key, value in vars(graph).items() if not key.startswith("_")
    }
    return render_api_snapshot(namespace)


def case_snapshot(graph: Any) -> None:
    section("A2 · API 签名快照（入库 + 逐字节一致 + 可复现）")
    check(SNAPSHOT_PATH.is_file(), f"SC005 快照文件已入库：{SNAPSHOT_PATH}")
    if not SNAPSHOT_PATH.is_file():
        return
    raw = SNAPSHOT_PATH.read_bytes()
    check(not raw.startswith(b"\xef\xbb\xbf"), "SC006 快照为 UTF-8（无 BOM）")
    check(b"\r\n" not in raw, "SC006 快照换行为 LF")
    check(raw.endswith(b"\n"), "SC006 快照末行带换行")
    generated = _render_snapshot(graph)
    committed = SNAPSHOT_PATH.read_text(encoding="utf-8")
    if committed != generated:
        diff = "".join(
            difflib.unified_diff(
                committed.splitlines(keepends=True),
                generated.splitlines(keepends=True),
                fromfile="committed",
                tofile="generated",
            )
        )
        check(False, "SC005 生成结果与入库快照逐字节一致", diff[:800])
    else:
        check(True, "SC005 生成结果与入库快照逐字节一致")
    check(_render_snapshot(graph) == generated, "SC006 快照可复现（两次生成逐字节相同）")
    top_level = {
        match.group(1) for match in re.finditer(r"(?m)^\[\w+\] (\w+)", committed)
    }
    eq(top_level, set(graph.__all__), "SC006 快照的顶级条目集合 == 当前导出面")


# ─────────────────────────────────────────────────────────────────────────────
# A3 · 顶层包惰性 + 门面模块加载面
# ─────────────────────────────────────────────────────────────────────────────
def _loaded_modules(code: str) -> list[str]:
    """子进程执行 ``code`` ⇒ 已加载的 ``freegraph*`` 模块清单。"""
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    snippet = (
        f"{code}\n"
        "import sys, json\n"
        "print(json.dumps(sorted(m for m in sys.modules if m.startswith('freegraph'))))"
    )
    proc = subprocess.run(
        [sys.executable, "-c", snippet],
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        return []
    import json

    return json.loads(proc.stdout.strip())


def case_lazy_loading() -> None:
    section("A3 · 顶层包惰性 + 门面的模块加载面")
    loaded = _loaded_modules("import freegraph")
    eq(loaded, ["freegraph"], "A3 import freegraph 只加载自身（不连带加载子模块）")

    loaded = _loaded_modules("import freegraph.graph")
    forbidden = [
        name
        for name in loaded
        if name.startswith("freegraph.persistence") or name.startswith("freegraph.observability")
    ]
    eq(forbidden, [], "SC008 门面不横依赖 L4（持久化）/ L5（可观测）")
    check("freegraph.graph" in loaded, "SC007 门面模块被加载")

    loaded = _loaded_modules("from freegraph.graph import StateGraph")
    check("freegraph.contracts" in loaded, "SC007 门面可以依赖 L1 契约层（contracts 被加载）")


def case_dependency_closure(require_installed: bool) -> None:
    section("A3 · 依赖闭包为空集（零第三方运行时依赖）")
    if not _installed():
        soft(
            not require_installed,
            "基础安装的依赖闭包为空集",
            "本环境未安装 freegraph ⇒ 该判据不可执行（请在隔离 venv 里 pip install . 后重跑）",
        )
        return
    eq(_dependency_closure("freegraph"), set(), "基础安装的依赖闭包为空集")


# ─────────────────────────────────────────────────────────────────────────────
# 形状门禁：零实现体 / 依赖卫生 / 署名头
# ─────────────────────────────────────────────────────────────────────────────
def case_facade_shape() -> None:
    section("形状门禁 · 门面零实现体 + 依赖卫生 + 署名头")
    facade = REPO_ROOT / "src" / "freegraph" / "graph.py"
    tree = ast.parse(facade.read_text(encoding="utf-8"), filename=str(facade))
    bodies = [
        node.name
        for node in ast.walk(tree)
        if isinstance(node, FORBIDDEN_BODY_STATEMENTS)
    ]
    eq(bodies, [], "SC004 门面零实现体（class / def / async def == 0）")

    third_party: list[str] = []
    layers: list[str] = []
    env_reads: list[str] = []
    # ⚠️ 2026-12-06：_primitives.py 已随 B11F1 删除 · +contracts/message.py（R2 归约器路径）
    for relative in ("graph.py", "_stategraph.py", "contracts/message.py"):
        path = REPO_ROOT / "src" / "freegraph" / relative
        module = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(module):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root.startswith(FORBIDDEN_THIRD_PARTY):
                        third_party.append(f"{relative}: {alias.name}")
                    if root in FORBIDDEN_IO_MODULES:
                        third_party.append(f"{relative}: {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                target = node.module or ""
                parts = [part for part in target.split(".") if part]
                segment = parts[1] if parts and parts[0] == "freegraph" and len(parts) > 1 else (parts[0] if parts else "")
                if segment in FORBIDDEN_LAYERS:
                    # ⚠️ **R-1 登记例外**（2026-11-21 发起者批准 · 层注册表
                    # ``trace-wiring-L3-L5`` · G25）：``_stategraph.py``（L3）**局部**
                    # import ``observability._inject``（L5）仅限 tracer 注入——
                    # 静态扫描须放行该登记例外（运行期由 G18 子进程判据兜住：
                    # 局部 import ⇒ ``import freegraph.graph`` 不加载 L5）。
                    registered_exception = (
                        relative == "_stategraph.py" and target == "observability._inject"
                    )
                    if not registered_exception:
                        layers.append(f"{relative}: {target}")
                if target.split(".")[0].startswith(FORBIDDEN_THIRD_PARTY):
                    third_party.append(f"{relative}: {target}")
            elif isinstance(node, ast.Attribute):
                if (
                    node.attr in FORBIDDEN_ENV_ATTRS
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "os"
                ):
                    env_reads.append(f"{relative}: os.{node.attr}")
    eq(third_party, [], "SC009 门面零第三方 import / 零出站模块 import")
    eq(layers, [], "SC009 门面不横向依赖 L4 / L5")
    eq(env_reads, [], "SC009 门面零环境变量读取")

    bad_headers = []
    for relative in SIGNED_SOURCE_FILES:
        path = REPO_ROOT / relative
        if not path.is_file():
            bad_headers.append(f"{relative}（文件缺失）")
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        if not lines or lines[0] != SIGNATURE_HEADER:
            bad_headers.append(f"{relative}（首行非署名头）")
            continue
        module = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        if not ast.get_docstring(module):
            bad_headers.append(f"{relative}（缺模块 docstring）")
    eq(bad_headers, [], "SC014 本 feature（含增量）新建的 12 个文件均带署名头 + 模块 docstring")


# ─────────────────────────────────────────────────────────────────────────────
# 冻结面审计：兼容矩阵 / 契约层未受影响
# ─────────────────────────────────────────────────────────────────────────────
def case_frozen_surface(graph: Any) -> None:
    """冻结面审计 · ⚠️ 2026-12-06 基线同步：矩阵权威源 = **COMPAT.md**（唯一权威 ·
    G8 / G19 取行源 · 其「维护规则」明定 README MUST NOT 复制矩阵）· 契约层 20 → **27**。"""
    section("冻结面审计 · 兼容矩阵覆盖 + 契约层符号面")
    readme = COMPAT.read_text(encoding="utf-8")
    match = COMPAT_MATRIX_PATTERN.search(readme)
    if not check(match is not None, "COMPAT.md 有「## API 兼容矩阵」章节（唯一权威矩阵）"):
        return
    rows = []
    for line in match.group(1).splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.split("|")[1:-1]]
        if not cells:
            continue
        symbol = re.fullmatch(r"`([A-Za-z_][A-Za-z0-9_]*)`", cells[0])
        if not symbol:
            continue
        rows.append((symbol.group(1), cells))
    names = [name for name, _ in rows]
    missing = sorted(EXPECTED_SYMBOLS - set(names))
    eq(missing, [], "SC012 兼容矩阵覆盖门面的 10 个符号")
    duplicated = sorted({name for name in names if names.count(name) > 1})
    eq(duplicated, [], "SC012 兼容矩阵无重复行")
    for name, cells in rows:
        # 「差异说明」里可能出现**转义管道**（``str \| None``）⇒ 单元格数 ≥ 4
        check(len(cells) >= 4, f"兼容矩阵行 {name} 至少 4 列", f"实得 {len(cells)}")

    import freegraph.contracts as contracts

    # ⚠️ 2026-12-09 B7F3 增量基线更新：27 → 29（+Runtime / ExecutionInfo · 裁定 20 ① · DD-13）
    # ⚠️ 2026-12-10 B8F2 增量基线更新：29 → 30（+GraphRunStream · 裁定 14 / T-8）
    eq(len(contracts.__all__), 38, "SC015 契约层公开符号面恰为 38 个（2026-12-12 B29F1 增量 · +节点策略载体 7；此前 2026-12-11 B16F1 增量 · Q2=A / T-1 · 31；2026-12-10 B8F2 增量 · 裁定 14 / T-8 · 30；再此前 29 · 27 · 2026-12-06 B2F2 增量 · R2）")
    check(
        hasattr(contracts, "Send") and "interrupt" not in contracts.__all__,
        "SC015 契约层导出 Send（B11F1）· 仍不导出 interrupt（门面专属出口）",
    )


def case_import_budget() -> None:
    section("A3 · 导入开销预算（FR-019 / SC-018）")
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    # 预热一次（排除首次 .pyc 落盘噪声）
    subprocess.run(
        [sys.executable, "-c", "import freegraph.graph"],
        env=env,
        capture_output=True,
        timeout=120,
    )
    samples = []
    for _ in range(3):
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                "import time; t=time.perf_counter(); import freegraph.graph; "
                "print(time.perf_counter()-t)",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if proc.returncode != 0:
            check(False, "导入耗时实测失败", proc.stderr.strip()[:300])
            return
        samples.append(float(proc.stdout.strip()))
    best = min(samples)
    check(
        best < IMPORT_BUDGET_SECONDS,
        f"SC018 import freegraph.graph 墙钟 < 120 ms（暖机 best-of-3 = {best * 1000:.1f} ms）",
        f"实测 {best:.6f} s · ⚠️ 本判据为**冻结判据**（FR-019 · MUST NOT 放宽）——"
        "官方测量环境 = **隔离 bare venv + 空闲机器**；在本开发机（负载波动）上属**边界项**"
        "（实测样本 111–131 ms 波动）⇒ 失败时请在隔离环境复测，或把「导入链瘦身」登记为"
        "后续 feature（见 manual-verification §7.3 发现 / §7.7）",
    )


# ─────────────────────────────────────────────────────────────────────────────
# A4 · B2F2 增量（MessagesState / add_messages · SC-201…SC-208 · 2026-12-06）
# ─────────────────────────────────────────────────────────────────────────────
def _parse_manifest_symbols(path: Path, anchor: str) -> set[str]:
    """解析清单 §0 的符号集合（与 ``facade-api.md`` §0 解析规则同口径：
    锚点块内 · 跳注释 · 每行取首段标识符）。"""
    text = path.read_text(encoding="utf-8")
    blocks = re.findall(r"```[A-Za-z0-9_+-]*\n(.*?)```", text, re.S)
    candidates = [b for b in blocks if b.lstrip().startswith(anchor)]
    if len(candidates) != 1:
        raise AssertionError(f"{path} §0 锚点块应恰有 1 个，实得 {len(candidates)}")
    symbols: set[str] = set()
    for line in candidates[0].splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        name = stripped.split(",")[0].split("#")[0].strip()
        # ⚠️ 锚点行本身（``from ... import (``）与收尾 ``)`` 不是符号——
        # 与 ``_gatesupport.parse_manifest_symbols`` 的规则②「丢弃锚点行」同口径
        # （以「合法标识符」判定，非法即跳过）。
        if name and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            symbols.add(name)
    return symbols


def _compat_matrix_rows() -> list[tuple[str, list[str]]]:
    """COMPAT.md「## API 兼容矩阵」的数据行 → ``(符号, 单元格)``。"""
    match = COMPAT_MATRIX_PATTERN.search(COMPAT.read_text(encoding="utf-8"))
    rows: list[tuple[str, list[str]]] = []
    if not match:
        return rows
    for line in match.group(1).splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.split("|")[1:-1]]
        m = re.fullmatch(r"`([A-Za-z_][A-Za-z0-9_]*)`", cells[0]) if cells else None
        if m:
            rows.append((m.group(1), cells))
    return rows


def case_messages_increment(graph: Any) -> None:
    """A4 · B2F2 增量验收（SC-201…SC-208 · spec 增量节 · 2026-12-06 交付）。"""
    section("A4 · B2F2 增量（MessagesState / add_messages · SC-201…SC-208）")
    import inspect
    import typing
    import uuid as uuid_mod

    import freegraph.contracts as contracts
    from freegraph.contracts import (
        REMOVE_ALL_MESSAGES,
        Message,
        MessagesState,
        RemoveMessage,
    )
    from freegraph.graph import add_messages
    from freegraph.runtime.schema import parse_state_schema

    # ── SC-201 形态 ──
    check("MessagesState" in graph.__all__, "SC201 MessagesState 由门面导出")
    ann = typing.get_type_hints(MessagesState, include_extras=True)["messages"]
    metadata = getattr(ann, "__metadata__", ())
    check(bool(metadata) and metadata[-1] is add_messages,
          "SC201 注解 __metadata__ 末位 is add_messages（同一对象）")
    elem = typing.get_args(ann.__origin__)[0]
    check(elem is Message and elem is not typing.Any,
          "SC201 注解载体类型 = 内置 Message（非 Any · FR-205 ③）")
    check(graph.StateGraph(MessagesState) is not None,
          "SC201 StateGraph(MessagesState) 构造形态（18 项覆盖表 #2）")

    # ── SC-202 二元性判据 + 归约器提取 ──
    params = inspect.signature(add_messages).parameters.values()
    n_pos = sum(
        p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        for p in params
    )
    eq(n_pos, 2, "SC202 位置参数计数 == 2（B4F1 二元性判据）")
    eq([p.name for p in params], ["left", "right"], "SC202 参数名上游逐字（left / right）")
    channel = parse_state_schema(MessagesState).channels["messages"]
    check(channel.has_reducer and channel.reducer is add_messages,
          "SC202 归约器提取（has_reducer · reducer is add_messages）")

    # ── SC-203 行为 ①–⑤（鸭子 fixture · CI 可跑）──
    class Duck:
        def __init__(self, content: str, id: str | None = None) -> None:
            self.content = content
            self.id = id

    a, b = Duck("a"), Duck("b")
    out = add_messages([a], [b])
    check(len(out) == 2 and out[0] is a and out[1] is b, "SC203 ① append + 透传同一对象")
    check(a.id is not None and b.id is not None
          and uuid_mod.UUID(a.id) is not None and not a.id.startswith("lc_"),
          "SC203 ③ 怪癖：就地赋裸 uuid4（突变用户原对象 · 照抄不修正）")
    out = add_messages([Duck("old", id="1")], [Duck("new", id="1")])
    check(len(out) == 1 and out[0].content == "new", "SC203 ② 同 id 替换")
    out = add_messages([Duck("old", id="1")],
                       [RemoveMessage(id="1"), Duck("revived", id="1")])
    check(len(out) == 1 and out[0].content == "revived", "SC203 ② 同 id 替换（含撤销删除标记）")
    out = add_messages([Duck("a", id="1")], Duck("b", id="2"))
    check(len(out) == 2, "SC203 ④ 单个 Message coerce")
    out = add_messages([Duck("a", id="1"), Duck("b", id="2")], [RemoveMessage(id="1")])
    check([m.content for m in out] == ["b"], "SC203 ⑤a 按 id 删")
    out = add_messages([Duck("a", id="1")],
                       [RemoveMessage(id=REMOVE_ALL_MESSAGES), Duck("t", id="9")])
    check([m.content for m in out] == ["t"], "SC203 ⑤b 全删返回 right[idx+1:]")
    eq(REMOVE_ALL_MESSAGES, "__remove_all__", "SC203 ⑤b sentinel 值上游逐字")
    try:
        add_messages([Duck("a", id="1")], [RemoveMessage(id="nope")])
        check(False, "SC203 ⑤c 未知 id ⇒ ValueError", "未抛异常")
    except ValueError:
        check(True, "SC203 ⑤c 未知 id ⇒ ValueError（上游同类型）")

    # ── SC-204 显式失败面（fail-fast · 静默成功数 == 0）──
    for label, call in (
        ("format= 关键字", lambda: add_messages([], [], format="langchain-openai")),
        ("dict 表示", lambda: add_messages([], [{"role": "user", "content": "x"}])),
        ("零参调用", lambda: add_messages()),
        ("单参调用", lambda: add_messages([])),
    ):
        try:
            call()
            check(False, f"SC204 {label} ⇒ 显式 TypeError", "未抛异常（静默）")
        except TypeError:
            check(True, f"SC204 {label} ⇒ 显式 TypeError")

    # ── SC-205 零依赖门禁（AST + 子进程 sys.modules）──
    bad: list[str] = []
    for rel in ("src/freegraph/contracts/message.py", "src/freegraph/graph.py"):
        path = REPO_ROOT / rel
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split(".")[0].startswith(FORBIDDEN_THIRD_PARTY):
                        bad.append(f"{rel}: {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                root = (node.module or "").split(".")[0]
                if root.startswith(FORBIDDEN_THIRD_PARTY):
                    bad.append(f"{rel}: {node.module}")
    eq(bad, [], "SC205 增量实现路径零第三方 import（AST）")
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    proc = subprocess.run(
        [sys.executable, "-c",
         "import freegraph.graph, sys\n"
         "bad=[m for m in sys.modules if m.split('.')[0] in "
         "{'langchain','langgraph','langsmith','pydantic','typing_extensions'}]\n"
         "print('\\n'.join(sorted(bad)))"],
        env=env, capture_output=True, text=True, timeout=120,
    )
    eq(proc.stdout.strip(), "", "SC205 子进程 import 后 sys.modules 无第三方条目")

    # ── SC-206 三处同步（清单 / 快照 / 矩阵 · 缺一即红）──
    facade_manifest = _parse_manifest_symbols(FACADE_MANIFEST, "from freegraph.graph import (")
    eq(set(graph.__all__), facade_manifest, "SC206 门面 __all__ == facade-api.md §0 清单")
    eq(len(facade_manifest), 10, "SC206 门面清单恰 10（增量冻结预期）")
    top_level = {
        m.group(1) for m in re.finditer(r"(?m)^\[\w+\] (\w+)",
                                         SNAPSHOT_PATH.read_text(encoding="utf-8"))
    }
    eq(top_level, set(graph.__all__), "SC206 快照顶级条目 == 门面导出面")
    b2f1_manifest = REPO_ROOT / "specs" / "b2f1-contracts-protocols" / "contracts" / "public-api.md"
    contract_manifest = _parse_manifest_symbols(b2f1_manifest, "from freegraph.contracts import (")
    eq(set(contracts.__all__), contract_manifest, "SC206 contracts __all__ == B2F1 public-api.md §0 清单")
    # ⚠️ 2026-12-09 B7F3 增量基线更新：27 → 29（+Runtime / ExecutionInfo · 裁定 20 ① · DD-13）
    # ⚠️ 2026-12-10 B8F2 增量基线更新：29 → 30（+GraphRunStream · 裁定 14 / T-8）
    # ⚠️ 2026-12-11 B16F1 增量基线更新：30 → 31（+StateUpdate · Q2=A / T-1 · 清单驱动）
    eq(len(contract_manifest), 31, "SC206 G7 清单恰 31（2026-12-11 B16F1 增量基线 · 原 30 · 2026-12-10 B8F2 · 增量冻结预期）")
    rows = _compat_matrix_rows()
    names = [name for name, _ in rows]
    for sym in ("MessagesState", "add_messages", "Message", "RemoveMessage", "REMOVE_ALL_MESSAGES"):
        eq(names.count(sym), 1, f"SC206 COMPAT 矩阵 '{sym}' 恰一行")

    # ── SC-207 载体族可达 + 不进门面 ──
    check(all(hasattr(contracts, n) for n in
              ("Message", "MessagesState", "RemoveMessage", "REMOVE_ALL_MESSAGES")),
          "SC207 载体族契约层可达（4 符号）")
    check(not ({"Message", "RemoveMessage", "REMOVE_ALL_MESSAGES"} & set(graph.__all__)),
          "SC207 载体不在门面 __all__")
    check("add_messages" not in contracts.__all__,
          "SC207 add_messages 不在 contracts.__all__（R2：门面专属出口 · G7=30 · ⚠️ 2026-12-10 B8F2 增量基线 · 原 G7=29 · 27）")

    # ── SC-208 target.py 零改动 + COMPAT 语义关系守卫 ──
    proc = subprocess.run(
        ["git", "diff", "--exit-code", "--", "harness/demo/target.py"],
        cwd=REPO_ROOT, capture_output=True,
    )
    eq(proc.returncode, 0, "SC208 target.py diff 为空（只读基准 · 原则 III）")
    row = next((cells for name, cells in rows if name == "add_messages"), None)
    check(row is not None and "operator.add" in " ".join(row) and "教学用" in " ".join(row),
          "SC208 COMPAT add_messages 行含语义关系表述（operator.add = 教学用最小归约器）")


# ─────────────────────────────────────────────────────────────────────────────
# 汇总 + 记录
# ─────────────────────────────────────────────────────────────────────────────
def finish(title: str) -> int:
    print(f"\n── {title} 汇总 ──")
    print(f"硬断言 {_CHECKS} 条 · 通过 {_CHECKS - len(_FAILED)} · 失败 {len(_FAILED)}")
    for item in _FAILED:
        print(f"  ✘ {item}")
    if _SOFT:
        print(f"待环境就绪 {len(_SOFT)} 条（不判失败）：")
        for item in _SOFT:
            print(f"  ◌ {item}")
    print("结论：" + ("PASS" if not _FAILED else "FAIL"))
    return 0 if not _FAILED else 1


def build_record(mode: str, verdict: str, rc: int) -> str:
    out: list[str] = []
    out.append("# B2F2 验收记录（由 `harness/verification/B2F2/acceptance.py` 生成）")
    out.append("")
    out.append("## 1. 环境")
    out.append("")
    out.append("| 项 | 内容 |")
    out.append("|---|---|")
    out.append(f"| 操作系统 | {platform.system()} {platform.release()} ({platform.machine()}) |")
    out.append(f"| Python | {sys.version.split()[0]}（`{sys.executable}`） |")
    out.append(f"| 运行模式 | {mode} |")
    out.append(f"| 工作目录 | `{os.getcwd()}` |")
    out.append("| 依赖 | 本脚本**仅** Python 标准库（零第三方） |")
    out.append("")
    out.append("## 2. 步骤")
    out.append("")
    out.append("```bash")
    out.append("python3 harness/verification/B2F2/acceptance.py")
    out.append("```")
    out.append("")
    out.append("## 3. 实际输出")
    out.append("")
    out.append("```text")
    out.append(_CAPTURE.getvalue().rstrip() or "（无输出）")
    out.append("```")
    out.append("")
    out.append("## 4. 结论")
    out.append("")
    out.append(f"**验收结论：{verdict}**（退出码 {rc}）")
    out.append("")
    out.append("## 5. 遗留问题")
    out.append("")
    out.append("⬜ 待填")
    out.append("")
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="B2F2 人工验收脚本")
    parser.add_argument("--record", help="把验收记录片段写到该路径")
    parser.add_argument(
        "--require-installed",
        action="store_true",
        help="要求当前环境**已安装** freegraph（否则依赖闭包判据判失败）",
    )
    args = parser.parse_args()

    global _CAPTURE
    import io

    _CAPTURE = io.StringIO()
    _real_stdout = sys.stdout

    class _Tee:
        def write(self, text: str) -> int:
            _real_stdout.write(text)
            _CAPTURE.write(text)
            return len(text)

        def flush(self) -> None:
            _real_stdout.flush()

    sys.stdout = _Tee()

    print("══ acceptance · B2F2 公开 API 门面 + API 签名快照 ══")
    graph, mode = _load_facade()
    started = time.monotonic()

    cases = (
        ("case_facade_surface", lambda: case_facade_surface(graph)),
        ("case_reexported_identity", lambda: case_reexported_identity(graph)),
        ("case_constructor_and_wired", lambda: case_constructor_and_wired(graph)),
        ("case_send_semantics", lambda: case_send_semantics(graph)),
        ("case_snapshot", lambda: case_snapshot(graph)),
        ("case_lazy_loading", case_lazy_loading),
        (
            "case_dependency_closure",
            lambda: case_dependency_closure(args.require_installed),
        ),
        ("case_facade_shape", case_facade_shape),
        ("case_frozen_surface", lambda: case_frozen_surface(graph)),
        ("case_import_budget", case_import_budget),
        ("case_messages_increment", lambda: case_messages_increment(graph)),
    )
    for name, case in cases:
        try:
            case()
        except Exception as exc:  # noqa: BLE001
            check(False, f"用例组 {name} 未抛异常即完成", f"{type(exc).__name__}: {exc}")

    rc = finish("B2F2 人工验收")
    print(f"  · 耗时 {time.monotonic() - started:.1f}s")
    sys.stdout = _real_stdout

    if args.record:
        path = Path(args.record)
        path.parent.mkdir(parents=True, exist_ok=True)
        verdict = "PASS" if rc == 0 else "FAIL"
        path.write_text(build_record(mode, verdict, rc), encoding="utf-8")
        print(f"验收记录片段已写入：{path}")

    return rc


_CAPTURE: Any = None

if __name__ == "__main__":
    raise SystemExit(main())
