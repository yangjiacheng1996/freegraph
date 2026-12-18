# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B25F1 · 一键验收脚本（``--skip-real``）退出码与末行。"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _REPO_ROOT / "harness" / "verification" / "B25F1" / "acceptance.py"
_SRC = _REPO_ROOT / "src"


def test_b25f1_acceptance_skip_real() -> None:
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("LANGSMITH_")
    }
    env.update(
        {
            "PYTHONPATH": str(_SRC),
            "PYTHONUTF8": "1",
            "PYTHONIOENCODING": "utf-8",
        }
    )
    proc = subprocess.run(
        [sys.executable, str(_SCRIPT), "--skip-real"],
        cwd=_REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=900,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode == 2:
        pytest.skip(f"B25F1 acceptance 环境未就绪：\n{output}")
    assert proc.returncode == 0, output
    assert output.strip().splitlines()[-1] == "B25F1 acceptance: PASS"
    # 增加增量步骤断言（只增；旧断言保留）
    for step in ("A6", "A7", "A8", "A9"):
        assert f"[{step}] PASS" in output, f"{step} 未出现 [PASS]：\n{output}"
    assert "SKIP=" in output or "跳过" in output or "聚合表" in output
    assert "GAP-5 销账记录草稿" in output


def test_a10_not_ready_exit_code_2() -> None:
    """2026-12-18 拍板 A：`--real` 档 A10 未就绪 rc=2 ⇒ 整体退出码 2（不折叠为 0/PASS）。"""
    if any(
        os.environ.get(key)
        for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "B25F1_BASE_URL")
    ):
        pytest.skip("真实模型凭据在位：--real 分支非确定性（人工门禁执行）")
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("LANGSMITH_")
    }
    env.update(
        {
            "PYTHONPATH": str(_SRC),
            "PYTHONUTF8": "1",
            "PYTHONIOENCODING": "utf-8",
        }
    )
    proc = subprocess.run(
        [sys.executable, str(_SCRIPT), "--real", "--suite", "A10"],
        cwd=_REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    assert proc.returncode == 2, output
    assert output.strip().splitlines()[-1] == "B25F1 acceptance: FAIL"


def test_gap_closure_passes() -> None:
    script = _SCRIPT.parent / "gap_closure.py"
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("LANGSMITH_")
    }
    env.update(
        {
            "PYTHONPATH": str(_SRC),
            "PYTHONUTF8": "1",
            "PYTHONIOENCODING": "utf-8",
        }
    )
    proc = subprocess.run(
        [sys.executable, str(script)],
        cwd=_REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode == 2:
        pytest.skip(f"gap_closure 环境未就绪：\n{output}")
    assert proc.returncode == 0, output
    assert output.strip().splitlines()[-1] == "B25F1 gap closure: PASS"
    assert "GAP-5 销账记录草稿" in output


def test_a7_classify_semantics() -> None:
    """A7 分类语义（T062）：缺席 skip / 超时 fail / 非零 fail / SKIP 可见 / 陈旧偏差登记。"""
    sys.path.insert(0, str(_SCRIPT.parent))
    import acceptance

    # 缺席 = skip 登记（非失败）
    rc, detail, skips, kind = acceptance._a7_classify("X", 0, "", missing=True)
    assert (rc, kind) == (0, "skip")
    # 超时 = 失败
    rc, detail, skips, kind = acceptance._a7_classify("X", 1, "", timed_out=True)
    assert (rc, kind) == (1, "fail")
    # 非零退出码 = 失败
    rc, detail, skips, kind = acceptance._a7_classify("X", 1, "boom")
    assert (rc, kind) == (1, "fail")
    # 退出码 0 + 无 PASS = 失败
    rc, detail, skips, kind = acceptance._a7_classify("X", 0, "no verdict")
    assert (rc, kind) == (1, "fail")
    # 退出码 0 + PASS + SKIP 计数可见
    rc, detail, skips, kind = acceptance._a7_classify(
        "X", 0, "[PASS] ok\n[SKIP] s\n跳过 1\nX acceptance: PASS"
    )
    assert rc == 0 and kind == "pass" and skips >= 1 and "SKIP=" in detail
    # 环境未就绪 = 2
    rc, detail, skips, kind = acceptance._a7_classify("X", 2, "ENV")
    assert (rc, kind) == (2, "env")
    # pytest 子进程：小写 passed 无 PASS 判词 ⇒ rc=0 通过 + skipped 可见
    rc, detail, skips, kind = acceptance._a7_classify(
        "diff", 0, "3 passed, 1 skipped in 1.20s", pytest_ok=True
    )
    assert rc == 0 and kind == "pass" and skips == 1 and "SKIP=1" in detail
    # 已登记陈旧偏差：全部 [FAIL] 行匹配 ⇒ STALE（可见，不算失败）
    stale_output = "[FAIL] V7 不提供 aupdate_state\nB16F1 acceptance: FAIL"
    rc, detail, skips, kind = acceptance._a7_classify("B16F1", 1, stale_output)
    assert (rc, kind) == (0, "stale") and "STALE" in detail
    # 未登记 [FAIL] ⇒ 失败
    rc, detail, skips, kind = acceptance._a7_classify(
        "B16F1", 1, "[FAIL] something new\nB16F1 acceptance: FAIL"
    )
    assert (rc, kind) == (1, "fail")
