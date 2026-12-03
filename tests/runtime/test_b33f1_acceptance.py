# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · 一键验收脚本真跑。"""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys


def test_acceptance_script_passes(repo_root: Path) -> None:
    script = repo_root / "harness" / "verification" / "B33F1" / "acceptance.py"
    proc = subprocess.run(
        [sys.executable, str(script)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(repo_root),
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "B33F1 acceptance: PASS" in proc.stdout
