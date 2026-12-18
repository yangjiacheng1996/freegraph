# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B25F1 · 最终面矩阵探针守卫（A6 · T057）。

判据：
* ``harness/verification/B25F1/final_surface.py`` 退出码 0 + 末行 PASS；
* 计数 / 快照不匹配 ⇒ 退出码 1（不静默）；
* ``0 / 1 / 2`` 可区分（环境未就绪 ⇒ 2）；
* 边界登记 marker 锚点（6 条常量）在位。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_B25F1_DIR = _REPO_ROOT / "harness" / "verification" / "B25F1"
_SCRIPT = _B25F1_DIR / "final_surface.py"
_SRC = _REPO_ROOT / "src"
_SNAPSHOT = (
    _REPO_ROOT / "specs" / "b2f2-public-api-facade" / "contracts" / "public-api-snapshot.txt"
)


def _load():
    if str(_B25F1_DIR) not in sys.path:
        sys.path.insert(0, str(_B25F1_DIR))
    if str(_SRC) not in sys.path:
        sys.path.insert(0, str(_SRC))
    import final_surface

    return final_surface


def _env(**overrides: str) -> dict[str, str]:
    env = {key: value for key, value in os.environ.items() if not key.startswith("LANGSMITH_")}
    env.update(
        {
            "PYTHONUTF8": "1",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONPATH": str(_SRC),
        }
    )
    env.update(overrides)
    return env


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(_SCRIPT), *args],
        cwd=_REPO_ROOT,
        env=_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
    )


def test_final_surface_passes() -> None:
    proc = _run()
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode == 2:
        pytest.skip(f"final_surface 环境未就绪：\n{output}")
    assert proc.returncode == 0, output
    assert output.strip().splitlines()[-1] == "B25F1 final surface: PASS"


def test_verify_counts_happy_path() -> None:
    fs = _load()
    assert fs.verify_counts() == []


def test_tampered_snapshot_detected_in_process(tmp_path: Path) -> None:
    fs = _load()
    bad = tmp_path / "bad-snapshot.txt"
    text = _SNAPSHOT.read_text(encoding="utf-8")
    assert "StateGraph" in text
    bad.write_text(text.replace("[class] StateGraph", "[class] StateGraph_TAMPERED", 1), encoding="utf-8")
    failures = fs.verify_counts(snapshot_path=bad)
    assert failures, "篡改快照后 verify_counts MUST 报失败（不静默）"


def test_tampered_snapshot_exit_code_1(tmp_path: Path) -> None:
    bad = tmp_path / "bad-snapshot.txt"
    shutil.copyfile(_SNAPSHOT, bad)
    bad.write_text(bad.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
    proc = _run("--snapshot", str(bad))
    output = (proc.stdout or "") + (proc.stderr or "")
    assert proc.returncode == 1, output
    assert output.strip().splitlines()[-1] == "B25F1 final surface: FAIL"


def test_env_not_ready_exit_code_2(monkeypatch: pytest.MonkeyPatch) -> None:
    fs = _load()
    assert (fs.EXIT_PASS, fs.EXIT_FAIL, fs.EXIT_ENV) == (0, 1, 2)
    monkeypatch.setattr(fs, "_env_ready", lambda: (False, "缺依赖：模拟"))
    assert fs.main([]) == 2


def test_boundary_markers_are_anchored() -> None:
    fs = _load()
    assert len(fs.BOUNDARY_MARKERS) == 6
    assert fs.check_boundaries() == []


def test_boundary_markers_detect_missing_file(tmp_path: Path) -> None:
    fs = _load()
    missing = tmp_path / "does-not-exist.py"
    failures = fs.check_boundaries(markers=(("模拟边界", missing, ("x",)),))
    assert failures
