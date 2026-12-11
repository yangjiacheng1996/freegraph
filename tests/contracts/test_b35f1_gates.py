# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B35F1 · FR-007 门禁汇总测试（SC-006 · tasks T029）。

覆盖：依赖闭包零变化（含「无新 extra」）· `THIRD_PARTY_NOTICES` 不变 ·
无自研编码 · `_otlp_fanout.py` 模块纪律（无网络 / 署名头 / `__all__`）。
与 G-1…G-10（`test_b35f1_contracts.py`）互补：本文件是 B35F1 的门禁汇总层。
"""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC = _REPO_ROOT / "src" / "freegraph"
_FANOUT = _SRC / "observability" / "_otlp_fanout.py"

#: B21F1 锁定的 `[otlp]` 声明（本 feature 零变化）
_OTLP_CLOSURE = [
    "opentelemetry-api>=1.20",
    "opentelemetry-sdk>=1.20",
    "opentelemetry-exporter-otlp-proto-grpc>=1.20",
]


def test_dependency_closure_zero_change_and_no_new_extra() -> None:
    """① 基础闭包空集 + `[otlp]` 声明逐字不变 + **无新 extra**（仍只有 otlp 一个）。"""
    with open(_REPO_ROOT / "pyproject.toml", "rb") as handle:
        data = tomllib.load(handle)
    assert data["project"]["dependencies"] == []
    extras = data["project"]["optional-dependencies"]
    assert set(extras) == {"otlp"}, f"本 feature MUST NOT 新增 extra: {sorted(extras)}"
    assert extras["otlp"] == _OTLP_CLOSURE


def test_third_party_notices_unchanged() -> None:
    """② `THIRD_PARTY_NOTICES` 在位且含 B21F1 闭包条目（零新增依赖 ⇒ 无新条目）。"""
    path = _REPO_ROOT / "THIRD_PARTY_NOTICES"
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    assert text.strip(), "THIRD_PARTY_NOTICES 不得为空"
    assert "opentelemetry" in text  # B21F1 闭包条目在位
    # 「不变」的强核验（git diff == 0）归 T037 全量审查 + G23 门禁复跑


def test_no_self_encoding_in_src() -> None:
    """⑤ 无自研编码：全 src 无 `SerializeToString` / `google.protobuf` import / `OTLPSpanExporter`。"""
    for path in sorted(_SRC.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        assert "SerializeToString" not in text, path
        assert "OTLPSpanExporter" not in text, path
        tree = ast.parse(text, filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith("google.protobuf"), path
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("google.protobuf"), path


def test_fanout_module_discipline() -> None:
    """④⑤ `_otlp_fanout.py` 模块纪律：无网络文本 · 署名头 · docstring 首语句 · `__all__` 冻结。"""
    text = _FANOUT.read_text(encoding="utf-8")
    lines = text.splitlines()
    # 署名头（宪法原则 X · 首行）
    assert lines[0].startswith("# Copyright (c) 2026 杨家成"), lines[0]
    # 无网络 / 无 gRPC（纯映射 · 传输归 _otlp_transport）
    for forbidden in ("socket", "requests", "grpc"):
        assert forbidden not in text, forbidden
    # docstring 是首个语句
    tree = ast.parse(text)
    first = tree.body[0]
    assert isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
    # __all__ 冻结（AST 解析 · 不 exec —— tests/contracts 不依赖 [otlp] 在场）
    all_value = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            getattr(target, "id", None) == "__all__" for target in node.targets
        ):
            all_value = ast.literal_eval(node.value)
    assert all_value == ["fanout_span_id_for", "map_fanout_span"]
