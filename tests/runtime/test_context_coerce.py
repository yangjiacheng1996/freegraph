# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B8F3 · 2026-12-10 增量 —— ``coerce_context`` **四分支矩阵**（FR-026 · T048 · 先写先失败）。

契约权威：``contracts/context-channel-contract.md`` §9.3 · 上游
``langgraph/pregel/main.py:4337-4365``（``_coerce_context`` · 2026-12-10 重核）：

* ① ``value is None`` ⇒ ``None``；
* ② ``schema is None`` ⇒ 原样透传；
* ③ ``value`` 是 ``dict`` 且 schema 是 BaseModel（**鸭子类型**：``isinstance(schema, type)``
  + ``hasattr(schema, "model_fields")`` + ``callable`` · 裁定 8）或 dataclass
  （``dataclasses.is_dataclass``）⇒ ``schema(**value)`` **裸调用**；
* ④ 其余（含 TypedDict / 非 dict）⇒ 原样透传。

**失败信号** = schema 自身构造异常**原类型原消息直达**（上游裸调用 · E-07 实测 ·
MUST NOT 包装）。**零依赖红线**：freegraph 源码 MUST NOT import pydantic /
langchain-core（本文件的 import 扫描守卫即 SC-014 的判据载体）。

上游对照实测（research.md §8.3 · E-06…E-08b）：dataclass coerce 成实例 /
缺必填 ⇒ ``TypeError`` 原样直达 / TypedDict 透传 / 非 dict 透传。
"""

from __future__ import annotations

import ast
import dataclasses
from pathlib import Path
from typing import TypedDict

import pytest

import freegraph.runtime._context as _context_module
from freegraph.runtime._context import coerce_context


class _State(TypedDict):
    x: int


@dataclasses.dataclass
class _Ctx:
    user: str
    n: int = 1


class _DuckModel:
    """pydantic v2 替身（裁定 8：鸭子类型检测 · freegraph MUST NOT import pydantic）。"""

    model_fields: dict = {}

    def __init__(self, **kwargs: object) -> None:
        for key, value in kwargs.items():
            setattr(self, key, value)


class _TCtx(TypedDict):
    user: str


class TestCoerceContextFourBranches:
    def test_branch1_none_value_returns_none(self) -> None:
        assert coerce_context(None, None) is None
        assert coerce_context(_Ctx, None) is None

    def test_branch2_none_schema_passes_through(self) -> None:
        payload = {"user": "u1"}
        assert coerce_context(None, payload) is payload
        sentinel = object()
        assert coerce_context(None, sentinel) is sentinel

    def test_branch3_dict_with_dataclass_schema_coerces_to_instance(self) -> None:
        out = coerce_context(_Ctx, {"user": "u1", "n": 2})
        assert isinstance(out, _Ctx)
        assert out.user == "u1"
        assert out.n == 2

    def test_branch3_dict_with_duck_basemodel_schema_coerces(self) -> None:
        out = coerce_context(_DuckModel, {"user": "u1"})
        assert isinstance(out, _DuckModel)
        assert out.user == "u1"

    def test_branch4_typeddict_schema_passes_through(self) -> None:
        payload: dict = {"user": "u1"}
        assert coerce_context(_TCtx, payload) is payload

    def test_branch4_non_dict_value_passes_through(self) -> None:
        instance = _Ctx(user="direct")
        assert coerce_context(_Ctx, instance) is instance
        number = 42
        assert coerce_context(_Ctx, number) == number

    def test_branch4_non_class_schema_passes_through(self) -> None:
        # schema 不是类（用户误传实例）⇒ 鸭子检测 / is_dataclass 均不命中 ⇒ 透传。
        payload = {"user": "u1"}
        assert coerce_context(_Ctx(user="x"), payload) is payload


class TestCoerceContextFailureSignal:
    def test_missing_required_field_raises_original_exception(self) -> None:
        # E-07 同构：上游裸调用 ⇒ schema 自身 TypeError 原类型原消息直达。
        with pytest.raises(TypeError) as excinfo:
            coerce_context(_Ctx, {"n": 5})
        assert "user" in str(excinfo.value)
        assert "missing" in str(excinfo.value)

    def test_unexpected_keyword_raises_original_exception(self) -> None:
        with pytest.raises(TypeError):
            coerce_context(_Ctx, {"user": "u1", "bogus": 1})


class TestCoerceContextRedLines:
    def test_context_module_all_stays_empty(self) -> None:
        # D-14：coerce_context 是私有纯函数 ⇒ __all__ 仍 []（符号集零变化）。
        assert _context_module.__all__ == []

    def test_no_forbidden_imports_in_src(self) -> None:
        # SC-014 / FR-017：源码 import 扫描（ast · 只认 import 语句 · 不认散文提及）。
        forbidden = {"pydantic", "langchain", "langgraph", "langsmith"}
        src_root = Path(__file__).resolve().parents[2] / "src" / "freegraph"
        offenders: list[str] = []
        for path in sorted(src_root.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                modules: list[str] = []
                if isinstance(node, ast.Import):
                    modules.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        modules.append(node.module)
                for module in modules:
                    root = module.split(".")[0]
                    if root in forbidden:
                        offenders.append(f"{path.relative_to(src_root.parent.parent)}: {module}")
        assert not offenders, f"零依赖红线被违反：{offenders}"
