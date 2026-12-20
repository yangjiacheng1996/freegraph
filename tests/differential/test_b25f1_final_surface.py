# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B25F1 · 最终面冻结守卫（B25F1-D-05 / D-06 · 2026-12-18 增量）。

⚠️ **纯本地断言**（freegraph 自有面，无上游对应物）⇒ **不适用**「上游缺席即
``pytest.skip``」纪律（spec §6 抬头纪律只适用于引用上游的场景）。
"""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC = _REPO_ROOT / "src"
_B25F1_DIR = _REPO_ROOT / "harness" / "verification" / "B25F1"
for _path in (_SRC, _B25F1_DIR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

_SNAPSHOT = (
    _REPO_ROOT / "specs" / "b2f2-public-api-facade" / "contracts" / "public-api-snapshot.txt"
)


# ── B25F1-D-05 · 最终面冻结守卫 ──────────────────────────────────────────


def test_d05_counts_frozen() -> None:
    import freegraph.contracts as contracts
    import freegraph.graph as graph
    import freegraph.observability as observability
    import freegraph.persistence as persistence
    import freegraph.runtime as runtime

    assert len(graph.__all__) == 11
    assert len(contracts.__all__) == 52
    assert len(runtime.__all__) == 32
    assert len(observability.__all__) == 8
    # 2026-12-20 B15F1 增量：8 → 9（+TypeCodec · X-11 · 只增不删）
    assert len(persistence.__all__) == 9


def test_d05_snapshot_matches_current_facade() -> None:
    assert _SNAPSHOT.is_file()
    import final_surface

    assert final_surface.verify_counts() == []


def test_d05_dependencies_empty_and_only_otlp_extra() -> None:
    data = tomllib.loads((_REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["dependencies"] == []
    assert set(data["project"].get("optional-dependencies", {})) == {"otlp"}


def test_d05_src_freegraph_zero_diff_vs_baseline() -> None:
    baseline = os.environ.get("B25F1_BASELINE_REF", "origin/main")
    probe = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"{baseline}^{{commit}}"],
        cwd=str(_REPO_ROOT),
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0:
        pytest.skip(
            f"基线 ref {baseline!r} 不可用（环境偏离登记）；快照/计数断言照常执行"
        )
    diff = subprocess.run(
        ["git", "diff", "--exit-code", baseline, "--", "src/freegraph"],
        cwd=str(_REPO_ROOT),
        capture_output=True,
        text=True,
    )
    assert diff.returncode == 0, diff.stdout[:2000]


# ── B25F1-D-06 · fan-out 5 键可重建（GAP-4 运行期证据）──────────────────


def test_d06_fanout_five_keys_reconstructible() -> None:
    import final_surface

    failures = final_surface.fanout_reconstructible_check()
    assert failures == [], "\n".join(failures)
