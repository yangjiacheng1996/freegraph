# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B24F1 · US4 COMPAT.md 覆盖 / 关键措辞 / Store baseline（FR-004 / FR-012 / FR-015 / SC-004）。"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

_FACADE_DIR = Path(__file__).resolve().parents[1] / "facade"
if str(_FACADE_DIR) not in sys.path:
    sys.path.insert(0, str(_FACADE_DIR))

import _gatesupport  # noqa: E402


def _compat(repo_root: Path) -> str:
    return (repo_root / "COMPAT.md").read_text(encoding="utf-8")


def _section(text: str, heading: str) -> str:
    match = re.search(rf"^{re.escape(heading)}\s*$(.*?)(?=^## |\Z)", text, re.S | re.M)
    assert match, f"缺少章节 {heading}"
    return match.group(1)


def _table_rows(section: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        if re.fullmatch(r"\|[\s\-|:]+\|", stripped):
            continue
        cells = [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", stripped.strip("|"))]
        if cells and cells[0] in {"#", "freegraph 符号", "行"}:
            continue
        rows.append(cells)
    return rows


def test_machine_section_is_exactly_two_layers(repo_root: Path) -> None:
    rows = _gatesupport.compat_matrix_rows(_compat(repo_root))
    # ⚠️ 2026-12-06 B2F2 增量基线更新：28 → 33（契约层 27 ∪ 门面层 10 · 去重交集 4）
    # ⚠️ 2026-12-09 B7F3 增量基线更新：33 → 35（契约层 27 → 29 · +Runtime / ExecutionInfo ·
    #    裁定 20 ① / DD-13 · 29 ∪ 10 · 去重交集 4 ⇒ 35）
    # ⚠️ 2026-12-10 B8F2 增量基线更新：35 → 36（契约层 29 → 30 · +GraphRunStream ·
    #    裁定 14 / T-8 · 30 ∪ 10 · 去重交集 4 ⇒ 36 · GraphRunStream 门面不转出）
    # ⚠️ 2026-12-11 B16F1 增量基线更新：36 → 37（契约层 30 → 31 · +StateUpdate ·
    #    Q2=A / T-1 · 31 ∪ 10 · 去重交集 4 ⇒ 37 · StateUpdate 门面不转出）
    # ⚠️ 2026-12-12 B29F1 增量基线更新：37 → 44（契约层 31 → 38 · +节点策略载体
    #    7 · 38 ∪ 10 · 去重交集 4 ⇒ 44 · 7 符号门面均不转出）
    # ⚠️ 2026-12-13 B31F1 增量基线更新：44 → 56（契约层 38 → 49 · +Store 载体
    #    11 · 门面 10 → 11 · +get_store · 49 ∪ 11 · 去重交集 4 ⇒ 56）
    # ⚠️ 2026-12-15 B27F1 增量基线更新：56 → 57（契约层 49 → 50 · +ParentCommand ·
    #    门面 11 不变 · 50 ∪ 11 · 去重交集 4 ⇒ 57）
    # ⚠️ 2026-12-18 B30F1 增量基线更新：57 → 59（契约层 50 → 52 · +AsyncGraphRunStream /
    #    NodeCancelledError · 门面 11 不变 · 52 ∪ 11 · 去重交集 4 ⇒ 59）
    assert len(rows) == 59
    assert all(len(cells) == 4 for _, cells in rows)
    names = [name for name, _ in rows]
    assert len(names) == len(set(names))


def test_18_items_are_complete(repo_root: Path) -> None:
    section = _section(_compat(repo_root), "## 18 项覆盖表")
    rows = _table_rows(section)
    assert len(rows) == 18
    assert [row[0] for row in rows] == [str(i) for i in range(1, 19)]
    assert all(len(row) == 6 and row[5] for row in rows)
    assert "多源汇合边" in rows[3][3]
    assert "B7F4" in rows[3][5]


def test_downstream_rows_are_complete(repo_root: Path) -> None:
    section = _section(_compat(repo_root), "## 下游承接行")
    rows = _table_rows(section)
    symbols = [row[0] for row in rows]
    expected = [
        "多源汇合边",
        "MemorySaver",
        "InMemorySaver",
        "CheckpointTuple",
        "SqliteSaver",
        "CompiledGraph.get_state",
        "CompiledGraph.get_state_history",
        "CompiledGraph.update_state",
        "时间旅行",
        "OtlpExporter",
    ]
    for needle in expected:
        assert any(needle in symbol for symbol in symbols), needle
    assert len(rows) == 10
    for symbol, degree in (
        ("SqliteSaver", "部分等价"),
        ("CompiledGraph.get_state", "部分等价"),
        ("CompiledGraph.get_state_history", "行为等价"),
        ("CompiledGraph.update_state", "部分等价"),
    ):
        row = next(row for row in rows if symbol in row[0])
        assert degree in row[1], (symbol, row)
    get_state = next(row for row in rows if "CompiledGraph.get_state" in row[0])
    assert "Y-02" in get_state[1]


def test_command_and_related_rows(repo_root: Path) -> None:
    rows = dict(_gatesupport.compat_matrix_rows(_compat(repo_root)))
    command = rows["Command"]
    assert command[2] == "部分等价"
    diff = command[3]
    for needle in ("Y-01", "已撤销", "X-06", "STRICTER", "X-2", "X-3", "P3", "99d43aa"):
        assert needle in diff, needle
    node_func = rows["NodeFunc"]
    assert node_func[2] == "不支持"
    for needle in ("命令列表", "Send", "list[Send]", "tuple[Send, ...]", "无上游同名协议"):
        assert needle in node_func[3], needle

    send = rows["Send"]
    for needle in ("fan-out", "运行期语义已落地", "可变", "Y-03", "已撤销", "L1"):
        assert needle in send[3], needle

    state_graph = rows["StateGraph"]
    for needle in ("interrupt_before", "interrupt_after", "recursion_limit"):
        assert needle in state_graph[3], needle

    graph = rows["Graph"]
    assert "占位 PNG" in graph[3]
    assert "[png]" in graph[3]

    compiled = rows["CompiledGraph"]
    for needle in ("Y-02", "None", "StateSnapshot", "v1 能力边界", "update_state"):
        assert needle in compiled[3], needle


def test_evidence_section_is_traceable(repo_root: Path) -> None:
    text = _compat(repo_root)
    evidence = _section(text, "## 证据与来源")
    for needle in (
        "Store",
        "协议等价",
        "v1 无实现",
        "tests/differential/test_differential.py",
        "tests/differential/test_b15f1_state_parity.py",
        "tests/differential/test_b16f1_time_travel_parity.py",
        "tests/differential/test_b24f1_matrix_parity.py",
    ):
        assert needle in evidence, needle


def test_store_machine_row_matches_baseline(repo_root: Path) -> None:
    current = dict(_gatesupport.compat_matrix_rows(_compat(repo_root))).get("Store")
    assert current is not None
    previous = None
    for ref in ("HEAD:COMPAT.md", "HEAD:README.md"):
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
            rows = dict(_gatesupport.compat_matrix_rows(proc.stdout))
        except AssertionError:
            continue
        if "Store" in rows:
            previous = rows["Store"]
            break
    if previous is None:
        pytest.skip("无 baseline 可取——Store 逐字不变判据不可执行")
    if current == previous:
        return
    # ⚠️ **2026-12-04 · B11F1 F-16 / T103（发起者授权代落地）**：`Store.batch` 的
    # 「挂起 v2」措辞改为 **B31F1（v1）**（v2 已取消 · 宪法 Governance 的修订流程）
    # —— 这是本行**唯一**的授权差异；其余内容仍 MUST 逐字保持既有。
    _AUTHORIZED_OLD = "`batch` 操作表示挂起 v2"
    _AUTHORIZED_NEW = "`batch` 操作归 **B31F1（v1）**"
    # ⚠️ 2026-12-13 B31F1 授权差异 #2（拆分而不删 · X-02 追认包 ① · v1.14.0
    # 替换不弱）：Store 机读行追加「B31F1 实现落地」事实段（InMemoryStore +
    # SqliteStore + get_store() + Runtime.store + compile(store=) 生效 + batch
    # ops 细化）—— 还原 = 移除该段。
    # ⚠️ 2026-12-13 B31F1 机制订正（拆分而不删）：B11F1 的 NEW→OLD 还原在
    # **HEAD 已含 NEW 措辞**的当下是过时机制（此前 ``current == previous``
    # 提前返回从未执行到它；本次机读行更新后首次执行即暴露）⇒ 改为
    # 「先移除 B31F1 段；若仍不等再补 B11F1 还原」的双世界稳健口径
    # （两种基线下都保持严格相等判据 —— 强度不弱于原断言）。
    _AUTHORIZED_B31F1_SEGMENT = (
        "；**2026-12-13 B31F1 实现落地**：`InMemoryStore`（`persistence/store.py`）+ `SqliteStore`（`persistence/sqlite_store.py` · 裁决 B 增量 · 零依赖适配）+ `get_store()`（门面 11）+ `Runtime.store` 注入 + `compile(store=)` 生效（裁定 14 翻转）+ `batch` ops 细化（FR-203）· 怪癖照抄（InMemoryStore TTL 不支持 / put value 不校验 / delete 静默）· spec `specs/b31f1-store/`"
    )
    reverted = [cell.replace(_AUTHORIZED_B31F1_SEGMENT, "") for cell in current]
    if reverted != previous:
        # 兼容旧基线世界（HEAD 仍为 OLD 措辞）：补做 B11F1 还原
        reverted = [cell.replace(_AUTHORIZED_NEW, _AUTHORIZED_OLD) for cell in reverted]
    assert reverted == previous, (
        "Store 机读行存在 B11F1 F-16（batch 措辞 v2 → B31F1（v1））与 "
        "B31F1（实现落地事实段）授权差异之外的改动：current != previous"
    )
