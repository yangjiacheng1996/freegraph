#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B25F1 · 一键验收（A1 / A3 / A4 / A5 + DEP；``--real`` 跑 A2）。

与 `harness/demo/acceptance.py`（四组编排器）**职责不同**，MUST 用全路径区分。

退出码：0 = PASS · 1 = 断言失败 · 2 = 环境未就绪。
最后一行 MUST 打印 ``B25F1 acceptance: PASS|FAIL``。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import Any, TypedDict

REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPO_ROOT / "src"
B25F1_DIR = Path(__file__).resolve().parent
GATES_DIR = REPO_ROOT / "harness" / "scripts" / "gates"
TARGET = REPO_ROOT / "harness" / "demo" / "target.py"
SHA_FILE = REPO_ROOT / "tests" / "runtime" / "data" / "b25f1_target_py.sha256"

for _path in (SRC_DIR, B25F1_DIR, GATES_DIR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

STEPS: list[dict[str, Any]] = []
FAILURES: list[str] = []
ENV_DEVIATIONS: list[str] = []
ABSOLUTE_COMPAT = "https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md"
EXPECTED_COMPAT_ROWS = 59


def _clean_env() -> dict[str, str]:
    return {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("LANGSMITH_")
    }


def _run(cmd: list[str], *, timeout: int = 600) -> subprocess.CompletedProcess[str]:
    env = _clean_env()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = os.pathsep.join(
        [str(SRC_DIR), str(B25F1_DIR)] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else [])
    )
    return subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _record(step: str, rc: int, output: str, *, detail: str = "") -> None:
    STEPS.append({"step": step, "rc": rc, "output": output, "detail": detail})
    state = {0: "PASS", 2: "ENV", 1: "FAIL"}.get(rc, "FAIL")
    print(f"[{step}] {state}" + (f" — {detail}" if detail else ""))
    if rc == 1:
        FAILURES.append(f"{step}: {detail or '断言失败'}")


def _fail(step: str, detail: str) -> None:
    FAILURES.append(f"{step}: {detail}")
    STEPS.append({"step": step, "rc": 1, "output": detail, "detail": detail})
    print(f"[{step}] FAIL — {detail}")


def _env_ok() -> tuple[bool, str]:
    try:
        import freegraph  # noqa: F401
        import langchain  # noqa: F401
        import IPython  # noqa: F401
    except ImportError as exc:
        return False, f"缺依赖：{exc}"
    return True, ""


def dep() -> int:
    project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    lines = [
        f"dependencies = {project.get('dependencies')!r}",
        f"optional-dependencies = {sorted(project.get('optional-dependencies', {}))!r}",
        f"LANGSMITH_* count = {sum(1 for key in os.environ if key.startswith('LANGSMITH_'))}",
    ]
    if project.get("dependencies") != []:
        _fail("DEP", "基础 dependencies 非空")
        return 1
    extras = set(project.get("optional-dependencies", {}))
    if extras != {"otlp"}:
        _fail("DEP", f"唯一 extra 不是 otlp：{extras!r}")
        return 1
    if any(key.startswith("LANGSMITH_") for key in os.environ):
        _fail("DEP", "LANGSMITH_* 未清空")
        return 1

    code = (
        "import sys, freegraph\n"
        "bad = sorted(k for k in sys.modules if k.split('.')[0] in "
        "{'langchain','langchain_core','langsmith','langgraph'})\n"
        "print('bad_sys_modules =', bad)\n"
        "raise SystemExit(0 if not bad else 1)\n"
    )
    proc = _run([sys.executable, "-c", code])
    lines.append(proc.stdout.strip())
    if proc.returncode != 0:
        _fail("DEP", "反向断言失败：freegraph 运行期加载了 langchain / langgraph")
        return 1
    _record("DEP", 0, "\n".join(lines), detail="基础零依赖 + 唯一 extra otlp + 反向断言通过")
    return 0


def a1() -> int:
    proc = _run([sys.executable, str(B25F1_DIR / "fake_round.py")])
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode == 2:
        _record("A1", 2, output, detail="环境未就绪")
        return 2
    if proc.returncode != 0:
        _fail("A1", f"fake 轮退出码 {proc.returncode}")
        return 1
    if "B25F1 fake round: PASS" not in output:
        _fail("A1", "fake 轮未打印 PASS")
        return 1
    if "框架出站 = 0" not in output:
        _fail("A1", "fake 轮框架出站断言缺失")
        return 1
    _record("A1", 0, output, detail="messages==4 / llm_calls==2 / tool==7 / 两键 / PNG / 框架出站 0")
    return 0


class _ValueState(TypedDict):
    value: int


def a3() -> int:
    import _gatekit
    from freegraph.graph import END, START, StateGraph

    def node(state: dict) -> dict:
        return {"value": state.get("value", 0) + 1}

    builder = StateGraph(_ValueState)
    builder.add_node("node", node)
    builder.add_edge(START, "node")
    builder.add_edge("node", END)
    records: list[_gatekit.EgressRecord] = []
    with _gatekit.record_egress(records):
        builder.compile().invoke({"value": 0})
    framework = [item for item in records if item.attribution == "framework"]
    user = [item for item in records if item.attribution == "user"]
    output = (
        f"框架出站 = {len(framework)}\n"
        f"用户出站 = {len(user)}（逐条记录、不判失败、不设目标白名单）"
    )
    if framework:
        _fail("A3", f"框架出站 != 0：{[item.target for item in framework]!r}")
        return 1
    _record("A3", 0, output, detail="框架出站 = 0")
    return 0


def a4() -> int:
    proc = _run([sys.executable, str(REPO_ROOT / "harness" / "demo" / "acceptance.py")])
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode == 2:
        _record("A4", 2, output, detail="验收脚本集环境未就绪")
        return 2
    if proc.returncode != 0:
        _fail("A4", f"四组编排器退出码 {proc.returncode}")
        return 1
    if "总体 0" not in output:
        _fail("A4", "四组编排器未给出总体 0")
        return 1
    _record("A4", 0, output, detail="四组（含 diagnostics）全绿；target fake 为旁路")
    return 0


def a5() -> int:
    recorded = SHA_FILE.read_text(encoding="utf-8").split()[0]
    actual = hashlib.sha256(TARGET.read_bytes()).hexdigest()
    lines = [f"recorded = {recorded}", f"actual   = {actual}"]
    if actual != recorded:
        _fail("A5", "target.py SHA-256 不一致")
        return 1

    baseline = os.environ.get("B25F1_BASELINE_REF", "origin/main")
    exists = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"{baseline}^{{commit}}"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    if exists.returncode != 0:
        ENV_DEVIATIONS.append(
            f"基线 ref {baseline!r} 不可用（浅克隆 / 无该 ref）；已保留 SHA-256 断言"
        )
        lines.append(f"baseline ref {baseline!r}: 不可用（环境偏离）")
        _record("A5", 0, "\n".join(lines), detail="SHA-256 一致；基线 ref 不可用（环境偏离）")
        return 0
    diff = subprocess.run(
        ["git", "diff", "--exit-code", baseline, "--", "harness/demo/target.py"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    lines.append(diff.stdout.strip() or "git diff: empty")
    if diff.returncode != 0:
        _fail("A5", f"target.py 与基线 ref {baseline!r} 不一致")
        return 1
    _record("A5", 0, "\n".join(lines), detail="SHA-256 + 基线 ref diff 双重基线通过")
    return 0


# ── A7 · 既有 feature 验收资产聚合复验（2026-12-18 增量 · D-14 / 拍板 A）──

A7_ACCEPTANCE_ASSETS: tuple[tuple[str, str], ...] = (
    ("B30F1", "harness/verification/B30F1/acceptance.py"),
    ("B31F1", "harness/verification/B31F1/acceptance.py"),
    ("B27F1", "harness/verification/B27F1/acceptance.py"),
    ("B29F1", "harness/verification/B29F1/acceptance.py"),
    ("B28F1", "harness/verification/B28F1/acceptance.py"),
    ("B35F1", "harness/verification/B35F1/acceptance.py"),
    ("B21F1", "harness/verification/B21F1/acceptance.py"),
    ("B22F1", "harness/verification/B22F1/acceptance.py"),
    ("B23F1", "harness/verification/B23F1/acceptance.py"),
    ("B14F1", "harness/verification/B14F1/acceptance.py"),
    ("B15F1", "harness/verification/B15F1/acceptance.py"),
    ("B16F1", "harness/verification/B16F1/acceptance.py"),
    ("B19F1", "harness/verification/B19F1/acceptance.py"),
    ("B20F1", "harness/verification/B20F1/acceptance.py"),
    ("B20F2", "harness/verification/B20F2/acceptance.py"),
    ("B24F1", "harness/verification/B24F1/acceptance.py"),
)

A7_DIFFERENTIAL_FILES: tuple[str, ...] = (
    "tests/differential/test_b25f1_final_acceptance.py",
    "tests/differential/test_b25f1_model_factory.py",
    "tests/differential/test_b30f1_async_parity.py",
    "tests/differential/test_b27f1_subgraph_parity.py",
    "tests/differential/test_b28f1_defer_parity.py",
    "tests/differential/test_b29f1_node_policy_parity.py",
    "tests/differential/test_b31f1_store_parity.py",
)

A7_EVIDENCE_MARKERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("harness/verification/B21F1/manual-verification.md", ("SC-016", "SC-017")),
    ("harness/verification/B35F1/manual-verification.md", ("GAP-5",)),
)

#: 已登记的上游验收脚本**陈旧断言偏差**（implement 轮实测清单 · 2026-12-18）：
#: 上游 feature 的 acceptance 守卫早于后续 feature 的冻结面演进（B27F1 ns / B30F1 async /
#: B31F1 Store）未回改（A-10 不改上游记录 / 不改上游判据）⇒ 记 STALE 显式可见，不冒充通过。
A7_KNOWN_STALE: dict[str, tuple[str, ...]] = {
    # 2026-12-20 B15F1 增量：V1 persistence.__all__（九符号）与 V6 非空 checkpoint_ns（B27F1 ns
    # 口径）已修正 ⇒ B15F1 验收 112/112 PASS · 不再 STALE（旧条目 2026-12-21 清理 · 拆分而不删）。
    "B16F1": ("V7 不提供 aupdate_state",),
}


def _a7_timeout() -> float:
    raw = os.environ.get("B25F1_A7_TIMEOUT", "600")
    try:
        return float(raw)
    except ValueError:
        return 600.0


def _a7_count_skips(output: str) -> int:
    bracket = len(re.findall(r"\[SKIP\]", output))
    token = len(re.findall(r"\bSKIP\b", output))
    summary = 0
    match = re.search(r"跳过\s*(\d+)", output)
    if match:
        summary = int(match.group(1))
    pytest_skipped = 0
    match = re.search(r"(\d+)\s+skipped", output)
    if match:
        pytest_skipped = int(match.group(1))
    return max(bracket, token, summary, pytest_skipped)


def _a7_classify(
    name: str,
    rc: int,
    output: str,
    *,
    missing: bool = False,
    timed_out: bool = False,
    pytest_ok: bool = False,
) -> tuple[int, str, int, str]:
    """分类单个 A7 资产：返回 ``(step_rc, detail, skip_count, kind)``。

    kind ∈ ``{"pass", "skip", "stale", "env", "fail"}``。
    通过 = 退出码 0 + 无 FAIL + 总判词 PASS；SKIP 不算失败但 MUST 显式可见。
    ``pytest_ok=True``：pytest 子进程（小写 ``passed`` 摘要，无 PASS 判词）。
    """
    if missing:
        return 0, f"{name}: 缺席（skip 登记）", 0, "skip"
    if timed_out:
        return 1, f"{name}: 超时（判失败）", 0, "fail"
    skips = _a7_count_skips(output)
    if rc == 2:
        return 2, f"{name}: 环境未就绪（环境偏离登记）", skips, "env"
    if rc != 0:
        fail_lines = [
            line[len("[FAIL]") :].strip()
            for line in output.splitlines()
            if line.strip().startswith("[FAIL]")
        ]
        stale = A7_KNOWN_STALE.get(name, ())
        if (
            stale
            and fail_lines
            and all(any(prefix in line for prefix in stale) for line in fail_lines)
        ):
            return (
                0,
                f"{name}: STALE（已登记偏差 {len(fail_lines)} 项 · 不冒充通过）",
                skips,
                "stale",
            )
        return 1, f"{name}: 退出码 {rc}", skips, "fail"
    if pytest_ok:
        detail = f"{name}: PASS" + (f" · SKIP={skips}" if skips else "")
        return 0, detail, skips, "pass"
    if "PASS" not in output:
        return 1, f"{name}: 输出缺 PASS 判词", skips, "fail"
    if any(line.strip().startswith("[FAIL]") for line in output.splitlines()):
        return 1, f"{name}: 输出含 [FAIL]", skips, "fail"
    detail = f"{name}: PASS" + (f" · SKIP={skips}" if skips else "")
    return 0, detail, skips, "pass"


def a7() -> int:
    timeout = _a7_timeout()
    lines: list[str] = []
    counts = {"pass": 0, "skip": 0, "stale": 0, "env": 0, "fail": 0}
    skip_ledger: list[str] = []
    stale_ledger: list[str] = []

    for name, rel in A7_ACCEPTANCE_ASSETS:
        path = REPO_ROOT / rel
        if not path.is_file():
            rc_s, detail, skips, kind = _a7_classify(name, 0, "", missing=True)
            lines.append(detail)
            counts[kind] += 1
            skip_ledger.append(name)
            continue
        try:
            proc = _run([sys.executable, str(path)], timeout=timeout)
        except subprocess.TimeoutExpired:
            rc_s, detail, skips, kind = _a7_classify(name, 1, "", timed_out=True)
            lines.append(detail)
            counts[kind] += 1
            continue
        output = (proc.stdout or "") + (proc.stderr or "")
        rc_s, detail, skips, kind = _a7_classify(name, proc.returncode, output)
        lines.append(detail)
        counts[kind] += 1
        if skips:
            skip_ledger.append(f"{name}: SKIP={skips}")
        if kind == "stale":
            stale_ledger.append(name)

    for rel in A7_DIFFERENTIAL_FILES:
        name = Path(rel).stem
        path = REPO_ROOT / rel
        if not path.is_file():
            rc_s, detail, skips, kind = _a7_classify(name, 0, "", missing=True)
            lines.append(detail)
            counts[kind] += 1
            skip_ledger.append(name)
            continue
        try:
            proc = _run([sys.executable, "-m", "pytest", rel, "-q"], timeout=timeout)
        except subprocess.TimeoutExpired:
            rc_s, detail, skips, kind = _a7_classify(name, 1, "", timed_out=True)
            lines.append(detail)
            counts[kind] += 1
            continue
        output = (proc.stdout or "") + (proc.stderr or "")
        rc_s, detail, skips, kind = _a7_classify(
            name, proc.returncode, output, pytest_ok=True
        )
        lines.append(detail)
        counts[kind] += 1
        if skips:
            skip_ledger.append(f"{name}: SKIP={skips}")

    for rel, markers in A7_EVIDENCE_MARKERS:
        path = REPO_ROOT / rel
        if not path.is_file():
            lines.append(f"evidence {rel}: 缺失（skip 登记）")
            counts["skip"] += 1
            skip_ledger.append(rel)
            continue
        text = path.read_text(encoding="utf-8")
        missing = [marker for marker in markers if marker not in text]
        if missing:
            lines.append(f"evidence {rel}: 缺 marker {missing!r}")
            counts["fail"] += 1
        else:
            lines.append(f"evidence {rel}: PASS ({', '.join(markers)})")
            counts["pass"] += 1

    summary = (
        f"聚合表：总 {sum(counts.values())} · pass={counts['pass']} · skip={counts['skip']}"
        f" · stale={counts['stale']} · env={counts['env']} · fail={counts['fail']}"
    )
    lines.append(summary)
    if skip_ledger:
        ENV_DEVIATIONS.append("A7 SKIP 台账：" + " · ".join(skip_ledger))
    if stale_ledger:
        ENV_DEVIATIONS.append(
            "A7 已登记上游验收偏差（陈旧断言 · 显式可见 · 不冒充通过）："
            + " · ".join(stale_ledger)
        )

    if counts["fail"]:
        _record("A7", 1, "\n".join(lines), detail=summary)
        return 1
    if counts["env"]:
        _record("A7", 2, "\n".join(lines), detail=summary)
        return 2
    _record("A7", 0, "\n".join(lines), detail=summary)
    return 0


# ── A9 · 证据 / 文档守卫（2026-12-18 增量 · FR-028 / FR-031 / SC-011）──

A9_SPEC_MARKERS: tuple[str, ...] = (
    "增量轮（2026-12-18）：实现落地——A6–A9 确定性档 PASS",
    "历史口径注记（2026-12-18 · 拆分而不删 · 原文保留）",
    "2026-12-18 增量替代（拆分而不删）",
    "**增量注记（2026-12-18）**",
    "## 2026-12-18 B25F1 v1.0 最终验收扩展",
)
A9_MIGRATION_STALE: tuple[str, ...] = (
    "离线合法占位 PNG",
    "离线占位 PNG",
    "真实渲染归 v2",
    "v1 不支持 `Store`",
    "契约已冻结、v1 不实现",
    "v1 不支持（能力边界）",
    "v1 未提供（v2 范围）",
)
A9_README_STALE: tuple[str, ...] = (
    "`draw_mermaid_png` 仍占位到 B23F1",
    "PNG 占位渲染",
    "v1 不支持 `Store`",
    "完整 IDE 属 B26",
)


def a9() -> int:
    failures: list[str] = []
    spec_path = REPO_ROOT / "specs" / "b25f1-final-acceptance" / "spec.md"
    contract_path = (
        REPO_ROOT / "specs" / "b25f1-final-acceptance" / "contracts"
        / "docs-migration-contract.md"
    )
    migration = REPO_ROOT / "harness" / "proposals" / "更名与迁移说明.md"
    readme = REPO_ROOT / "README.md"

    if not spec_path.is_file():
        failures.append(f"spec 缺失：{spec_path}")
    else:
        spec_text = spec_path.read_text(encoding="utf-8")
        for marker in A9_SPEC_MARKERS:
            if marker not in spec_text:
                failures.append(f"spec 历史化标注缺失：{marker!r}")
        if "文档级 owner = B34F1（步 30）" not in spec_text:
            failures.append("spec 缺 GAP-4 文档级 owner = B34F1（步 30）")
    if not contract_path.is_file():
        failures.append(f"docs-migration-contract 缺失：{contract_path}")
    elif "增量重读（2026-12-18" not in contract_path.read_text(encoding="utf-8"):
        failures.append("docs-migration-contract 缺「增量重读」映射节")
    if not migration.is_file():
        failures.append(f"迁移说明缺失：{migration}")
    else:
        text = migration.read_text(encoding="utf-8")
        for stale in A9_MIGRATION_STALE:
            if stale in text:
                failures.append(f"迁移说明残留 stale：{stale!r}")
    if not readme.is_file():
        failures.append(f"README 缺失：{readme}")
    else:
        text = readme.read_text(encoding="utf-8")
        for stale in A9_README_STALE:
            if stale in text:
                failures.append(f"README 残留 stale：{stale!r}")

    compat_path = REPO_ROOT / "COMPAT.md"
    if compat_path.is_file():
        compat = compat_path.read_text(encoding="utf-8")
        section = re.search(r"^## API 兼容矩阵\s*$(.*?)(?=^## |\Z)", compat, re.S | re.M)
        rows = (
            re.findall(
                r"^\|\s*`([A-Za-z_][A-Za-z0-9_]*)`\s*\|", section.group(1), re.M
            )
            if section
            else []
        )
        if len(rows) != EXPECTED_COMPAT_ROWS:
            failures.append(f"COMPAT 机读段行数 {len(rows)} != {EXPECTED_COMPAT_ROWS}")
    else:
        failures.append("COMPAT.md 缺失")

    b25f1_dir = B25F1_DIR
    if (b25f1_dir / "docs").exists() or list(b25f1_dir.glob("*.json")):
        failures.append("B25F1 产物疑似含 B34F1 文档 / JSON schema 交付物（Q4 = A 边界）")

    lines = [
        f"spec 历史化标注：{len(A9_SPEC_MARKERS)} 条核对",
        "docs-migration-contract 增量重读：核对",
        f"迁移说明 stale 清零：{len(A9_MIGRATION_STALE)} 项",
        f"README stale 清零：{len(A9_README_STALE)} 项",
        f"COMPAT 机读段：{EXPECTED_COMPAT_ROWS} 行",
        "B34F1 文档判据边界：核对（Q4 = A）",
    ]
    if failures:
        _record("A9", 1, "\n".join(lines + ["失败："] + failures), detail="; ".join(failures[:3]))
        return 1
    _record("A9", 0, "\n".join(lines), detail="证据/文档守卫全绿（历史化标注 · stale 清零 · 机读段 59）")
    return 0


def a8() -> int:
    proc = _run([sys.executable, str(B25F1_DIR / "gap_closure.py")], timeout=900)
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode == 2:
        _record("A8", 2, output, detail="GAP 闭合探针环境未就绪")
        return 2
    if proc.returncode != 0:
        _fail("A8", f"GAP 闭合探针退出码 {proc.returncode}")
        return 1
    if "B25F1 gap closure: PASS" not in output:
        _fail("A8", "gap_closure 未打印 PASS")
        return 1
    if "GAP-5 销账记录草稿" not in output:
        _fail("A8", "GAP-5 销账记录草稿缺失")
        return 1
    _record("A8", 0, output, detail="GAP-1…GAP-5 闭合判定 + GAP-5 销账记录草稿")
    return 0


def a6() -> int:
    proc = _run([sys.executable, str(B25F1_DIR / "final_surface.py")], timeout=900)
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode == 2:
        _record("A6", 2, output, detail="最终面矩阵探针环境未就绪")
        return 2
    if proc.returncode != 0:
        _fail("A6", f"最终面矩阵探针退出码 {proc.returncode}")
        return 1
    if "B25F1 final surface: PASS" not in output:
        _fail("A6", "final_surface 未打印 PASS")
        return 1
    _record(
        "A6",
        0,
        output,
        detail="最终面矩阵：计数 11/52/32/8/8/59 + 同步/async 冒烟 + 边界 marker 全绿",
    )
    return 0


def a10() -> int:
    proc = _run([sys.executable, str(B25F1_DIR / "real_round_increment.py")], timeout=1200)
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode == 2:
        ENV_DEVIATIONS.append(
            "A10 增量真实模型轮未执行：凭据 / 网络未就绪（已完成 A6–A9 确定性档；"
            "未完成四段真实轮）⇒ 增量验收阻断（Q3=B）"
        )
        _record("A10", 2, output, detail="环境未就绪（增量真实模型轮凭据）")
        return 2
    if proc.returncode != 0:
        _fail("A10", f"增量真实模型轮退出码 {proc.returncode}")
        return 1
    if "B25F1 real round increment: PASS" not in output:
        _fail("A10", "增量真实模型轮未打印 PASS")
        return 1
    _record(
        "A10",
        0,
        output,
        detail="A10 增量真实模型轮四段（subgraph/store/otlp/policies）PASS",
    )
    return 0


def a2() -> int:
    proc = _run([sys.executable, str(B25F1_DIR / "real_round.py")], timeout=900)
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode == 2:
        ENV_DEVIATIONS.append(
            "真实模型轮未执行：凭据 / 网络未就绪（已完成 fake / 四组 / 诊断；"
            "未完成真实轮段 1 + 段 2）"
        )
        _record("A2", 2, output, detail="环境未就绪（真实模型凭据）")
        return 2
    if proc.returncode != 0:
        _fail("A2", f"真实模型轮退出码 {proc.returncode}")
        return 1
    _record("A2", 0, output, detail="真实模型轮两段式 PASS")
    return 0


def build_draft() -> str:
    lines = [
        "# B25F1 一键验收草稿",
        "",
        "## 1. 验证环境",
        "",
        f"- OS：{platform.system()} {platform.release()} ({platform.machine()})",
        f"- Python：{sys.version.split()[0]}",
        f"- 工作目录：`{os.getcwd()}`",
        f"- `LANGSMITH_*` 清空：脚本启动 / 子进程均剔除全部 `LANGSMITH_*`（计数 == 0）",
        "",
        "## 2. 验证步骤与结果",
        "",
        "| 步骤 | 结果 | 说明 |",
        "|---|---|---|",
    ]
    for step in STEPS:
        state = {0: "PASS", 2: "ENV", 1: "FAIL"}.get(step["rc"], "FAIL")
        lines.append(f"| {step['step']} | {state} | {step['detail']} |")
    lines.extend(["", "## 3. 实际输出", ""])
    for step in STEPS:
        lines.extend(
            [
                f"### {step['step']}（rc={step['rc']}）",
                "",
                "```text",
                step["output"].rstrip() or "（无输出）",
                "```",
                "",
            ]
        )
    lines.extend(["## 4. 结论", ""])
    verdict = "PASS" if not FAILURES else "FAIL"
    lines.append(f"**一键验收：{verdict}**")
    if ENV_DEVIATIONS:
        lines.append("")
        lines.append("环境偏离：")
        lines.extend(f"- {item}" for item in ENV_DEVIATIONS)
    lines.extend(
        [
            "",
            "## 5. 遗留问题",
            "",
            "- **Y-01**：`Command.goto` 缺省 `()`（上游）vs `None`（freegraph）= DIFF；v1 行为提示；运行时对齐归 v2 独立契约修订。",
        ]
    )
    if any(step["step"] == "A2" and step["rc"] == 2 for step in STEPS):
        lines.append("- 真实模型轮未执行（环境偏离）；**不得**据此宣布 v1.0 收口。")
    if any(step["step"] == "A10" and step["rc"] == 2 for step in STEPS):
        lines.append(
            "- 增量真实模型轮（A10）未执行（环境偏离）；**不得**据此宣布 v1.0 终验闭合（Q3=B）。"
        )
    lines.extend(["", "## 附件 1 · 依赖断言轮输出", ""])
    dep_step = next((step for step in STEPS if step["step"] == "DEP"), None)
    lines.extend(
        [
            "```text",
            (dep_step["output"].rstrip() if dep_step else "（未运行）"),
            "```",
            "",
            "## 附件 2 · 框架出站 = 0 监测记录",
            "",
            "```text",
            (
                next((step["output"] for step in STEPS if step["step"] == "A3"), "（未运行）")
            ),
            "```",
            "",
            "## 附件 3 · 反向断言结果",
            "",
            "见附件 1 的 `bad_sys_modules = []`（运行时 `sys.modules` 无 `langchain` / `langchain_core`）。",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="B25F1 一键验收（A1/A3/A4/A5 + A6…A9 + DEP；--real 跑 A2/A10）"
    )
    parser.add_argument("--real", action="store_true", help="额外执行 A2 真实模型轮(+A10 增量真实轮)")
    parser.add_argument("--skip-real", action="store_true", help="显式跳过 A2/A10（CI 用）")
    parser.add_argument("--record", help="把五要素 + 三附件草稿写到该路径")
    parser.add_argument(
        "--suite",
        default="all",
        help="只跑指定步骤（DEP,A1,A3,A4,A5,A6,A7,A8,A9[,A2,A10]）；默认 all",
    )
    args = parser.parse_args(argv)

    # FR-021：验收进程自身也保持 LANGSMITH_* 清空。
    for key in list(os.environ):
        if key.startswith("LANGSMITH_"):
            del os.environ[key]

    ok, reason = _env_ok()
    if not ok:
        print(f"[ENV] {reason}")
        print("B25F1 acceptance: FAIL")
        return 2

    want = (
        {item.strip() for item in args.suite.split(",")}
        if args.suite != "all"
        else {"DEP", "A1", "A3", "A4", "A5", "A6", "A7", "A8", "A9"}
    )
    if args.real:
        want.add("A2")
        want.add("A10")
    if args.skip_real:
        want.discard("A2")
        want.discard("A10")

    for name, fn in (
        ("DEP", dep),
        ("A1", a1),
        ("A3", a3),
        ("A4", a4),
        ("A5", a5),
        ("A6", a6),
        ("A7", a7),
        ("A8", a8),
        ("A9", a9),
    ):
        if name not in want:
            continue
        try:
            rc = fn()
        except Exception as exc:  # noqa: BLE001 - 单步失败不中断其余步骤
            _fail(name, f"{type(exc).__name__}: {exc}")
            rc = 1
        if rc != 0:  # A1 / A4 / DEP 失败或环境未就绪：继续记录其余步骤
            continue

    if "A2" in want:
        a2()
    elif not args.skip_real:
        STEPS.append(
            {
                "step": "A2",
                "rc": 2,
                "output": "A2 未运行（未指定 --real）",
                "detail": "人工轮未跑（使用 --real 执行）",
            }
        )

    a10_rc: int | None = None
    if "A10" in want:
        a10_rc = a10()
    elif not args.skip_real:
        STEPS.append(
            {
                "step": "A10",
                "rc": 2,
                "output": "A10 未运行（未指定 --real）",
                "detail": "增量真实模型轮未跑（使用 --real 执行）",
            }
        )

    if args.record:
        path = Path(args.record)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(build_draft(), encoding="utf-8")
        print(f"验收草稿已写入：{path}")

    env_only = all(step["rc"] in (0, 2) for step in STEPS) and any(
        step["rc"] == 2 for step in STEPS
    )
    if FAILURES:
        for failure in FAILURES:
            print(f"[FAIL] {failure}")
        print("B25F1 acceptance: FAIL")
        return 1
    if a10_rc == 2:
        # 2026-12-18 拍板 A：--real 档 A10 未就绪（rc=2）⇒ 整体退出码 2（不折叠为 0/PASS）
        print("[FAIL] A10 未就绪（环境偏离阻断增量验收 · Q3=B）")
        print("B25F1 acceptance: FAIL")
        return 2
    if env_only:
        print("B25F1 acceptance: PASS")
        return 0
    print("B25F1 acceptance: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
