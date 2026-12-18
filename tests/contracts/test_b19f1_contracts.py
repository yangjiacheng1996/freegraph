# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B19F1 · 冻结面零改动 + L5 导出面（契约层测试不 import 内部层）。"""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import sys
from pathlib import Path

from freegraph.contracts import PregelTask, RunConfig, Span, TraceSink


def _field_names(cls) -> set[str]:
    return {field.name for field in dataclasses.fields(cls)}


def test_frozen_dataclasses_are_unchanged() -> None:
    assert _field_names(Span) == {
        "id",
        "name",
        "attributes",
        "parent",
        "start_time",
        "end_time",
        "context",
        "thread_id",
        "run_id",
        "node",
        "checkpoint_id",
    }
    assert _field_names(RunConfig) == {
        "thread_id",
        "context",
        "metadata",
        "tags",
        "configurable",
        "max_concurrency",
        "recursion_limit",
        "run_name",
        "run_id",
    }
    assert len(PregelTask._fields) == 7


def test_tracesink_has_exactly_three_methods() -> None:
    names = {name for name in vars(TraceSink) if not name.startswith("_")}
    assert names == {"on_span_start", "on_span_end", "current_span"}


def test_public_symbol_surfaces_are_unchanged(src_dir: Path) -> None:
    code = """
import json
import freegraph.contracts as contracts
import freegraph.graph as graph
import freegraph.runtime as runtime
from freegraph.runtime import SuperStepResult
import dataclasses
print(json.dumps({
    "graph": len(graph.__all__),
    "contracts": len(contracts.__all__),
    "runtime": len(runtime.__all__),
    "steps": len(dataclasses.fields(SuperStepResult)),
}))
"""
    env = {**os.environ, "PYTHONPATH": str(src_dir)}
    proc = subprocess.run(
        [sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=120
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    # ⚠️ 2026-12-06 B2F2 增量基线更新：graph 8 → 10 · contracts 23 → 27（R2）
    # ⚠️ 2026-12-06 B5F1 增量基线更新：runtime 23 → 32（通道面扩容 +9 · data-model §7.11）
    # ⚠️ 2026-12-09 B7F3 增量基线更新：contracts 27 → 29（+Runtime / ExecutionInfo · 裁定 20 ① · DD-13）
    # ⚠️ 2026-12-10 B8F2 增量基线更新：contracts 29 → 30（+GraphRunStream · 裁定 14 / T-8）
    # ⚠️ 2026-12-11 B16F1 增量基线更新：contracts 30 → 31（+StateUpdate · Q2=A / T-1）
    # ⚠️ 2026-12-12 B29F1 增量基线更新：contracts 31 → 38（+节点策略载体 7 ·
    #    RetryPolicy/default_retry_on/CachePolicy/TracePolicy/omit_payload/NodeError/
    #    NodeTimeoutError · 门面不转出 ⇒ graph 10 不变）
    # ⚠️ 2026-12-13 B31F1 增量基线更新：contracts 38 → 49（+Store 载体 11）
    #    · 门面 10 → 11（+get_store · Q4 追认 X-03）
    # ⚠️ 2026-12-15 B27F1 增量基线更新：contracts 49 → 50（+ParentCommand ·
    #    PARENT 载体 · spec b27f1-subgraph T035 · F-3 唯一计数变更 · 门面 11 不变）
    assert payload == {"graph": 11, "contracts": 52, "runtime": 32, "steps": 5}
