# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B35F1 · FR-006 零出站 / 零 env 不变量（US2 · SC-005 · B21F1 A4 生产验证语境复验）。

判据（tasks T018）：① import observability（`_otlp_fanout.py` 已存在）不加载
OTel/grpc；② 未注入 tracer 跑含 fan-out 的图 ⇒ 零记录 · 零出站 · 行为差异 0；
③ 设置 `OTEL_*` / `LANGSMITH_*` env 重跑 ⇒ 行为不变（零 env）；④ 缺 extra 时
构造 `OtlpExporter(endpoint=...)` ⇒ ImportError 时机断言（构造时 · 带安装提示）。

手法沿用 B21F1 `test_b21f1_default_off.py`（subprocess + sys.modules + Blocker）。
零出站的进程内判定由 ②③ 的 subprocess 断言承载；G27/G28 门禁复跑见 T019。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any, TypedDict

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC = _REPO_ROOT / "src"


class _State(TypedDict, total=False):
    x: int


def _fanout_graph(tracer: Any) -> Any:
    from freegraph.graph import END, START, Send, StateGraph

    builder = StateGraph(_State)
    builder.add_node(
        "fan",
        lambda state: [Send("worker", {"x": value}) for value in (1, 2, 3)],
    )
    builder.add_node("worker", lambda state: {})
    builder.add_edge(START, "fan")
    builder.add_edge("fan", "worker")
    builder.add_edge("worker", END)
    return builder.compile(tracer=tracer)


def _python(code: str, *, env_extra: dict[str, str] | None = None) -> str:
    env = {**os.environ, "PYTHONPATH": str(_SRC), "PYTHONUTF8": "1"}
    env.pop("LANGSMITH_TRACING", None)
    env.pop("LANGCHAIN_TRACING_V2", None)
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


_ENV_NOISE = {
    "OTEL_EXPORTER_OTLP_ENDPOINT": "http://127.0.0.1:4318",
    "OTEL_SERVICE_NAME": "should-not-be-read",
    "LANGSMITH_TRACING": "true",
}


def test_importing_observability_does_not_load_otel_or_grpc() -> None:
    """① `_otlp_fanout.py` 已存在的前提下，import 包不加载 OTel / grpc。"""
    output = _python(
        """
import sys
import freegraph.observability as observability
assert 'OtlpExporter' in observability.__all__
assert 'opentelemetry' not in sys.modules
assert 'grpc' not in sys.modules
print('ok')
"""
    )
    assert output == "ok"


def test_fanout_run_without_tracer_with_env_noise_stays_offline() -> None:
    """②③ 未注入 tracer 跑 fan-out 图 + env 噪声 ⇒ 行为不变 · 零 OTel import（零 env）。"""
    output = _python(
        """
from typing import TypedDict
from freegraph.graph import END, START, Send, StateGraph
class S(TypedDict, total=False):
    x: int
b = StateGraph(S)
b.add_node('fan', lambda s: [Send('worker', {'x': v}) for v in (1, 2, 3)])
b.add_node('worker', lambda s: {})
b.add_edge(START, 'fan')
b.add_edge('fan', 'worker')
b.add_edge('worker', END)
result = b.compile().invoke({'x': 0})
assert result.get('x') == 0, result
import sys
assert 'opentelemetry' not in sys.modules
assert 'grpc' not in sys.modules
print('ok')
""",
        env_extra=_ENV_NOISE,
    )
    assert output == "ok"


def test_fanout_graph_without_tracer_produces_zero_records(monkeypatch) -> None:
    """② 进程内：未注入 tracer ⇒ 零 TraceRecord 构造（链路不激活 · 行为差异 0）。"""
    from .conftest import TraceRecordConstructionCounter

    counter = TraceRecordConstructionCounter()
    counter.install(monkeypatch)
    result = _fanout_graph(None).invoke({"x": 0})
    assert result.get("x") == 0
    assert counter.count == 0


def test_constructing_endpoint_with_missing_extra_raises_import_error_only_then() -> None:
    """④ 缺 extra：图照常跑 · 构造 OtlpExporter 时才 ImportError（带安装提示）。"""
    output = _python(
        """
import importlib.abc
import sys

class Blocker(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'opentelemetry', 'grpc'}:
            raise ImportError('blocked by test')
        return None

sys.meta_path.insert(0, Blocker())
from typing import TypedDict
from freegraph.graph import END, START, Send, StateGraph
class S(TypedDict, total=False):
    x: int
b = StateGraph(S)
b.add_node('fan', lambda s: [Send('worker', {'x': v}) for v in (1, 2, 3)])
b.add_node('worker', lambda s: {})
b.add_edge(START, 'fan')
b.add_edge('fan', 'worker')
b.add_edge('worker', END)
assert b.compile().invoke({'x': 0})['x'] == 0
from freegraph.observability import OtlpExporter
try:
    OtlpExporter(endpoint='127.0.0.1:4317')
except ImportError as exc:
    assert 'freegraph[otlp]' in str(exc)
else:
    raise AssertionError('expected ImportError')
print('ok')
"""
    )
    assert output == "ok"
