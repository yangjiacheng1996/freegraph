# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · 纯本地图渲染差分场景（D-01…D-10）。"""

from __future__ import annotations

from . import parity_probe


def test_render_parity_scenarios_meet_their_verdicts() -> None:
    results = parity_probe._run_render_scenarios()
    assert results, "渲染差分场景集为空"
    failures = [result for result in results if not result.ok]
    assert not failures, "\n".join(
        f"  ✘ {result.name}：{result.detail}" for result in failures
    )
