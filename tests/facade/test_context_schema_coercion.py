# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B8F3 · 2026-12-10 增量 —— `context_schema` **保存与传输**（FR-025 · T046 · 先写先失败）。

契约权威：``specs/b8f3-node-alias-context/contracts/context-channel-contract.md`` §9 ·
spec FR-025（``context_schema`` 从「接受即丢弃」变 active · 第二位置参数 · 上游同款
``langgraph/graph/state.py:216-224``）· 传输 = ``_BuilderSpec`` 增字段（D-13 ·
``CompiledGraph`` 持有面 12 键冻结不动）。

组别：**保存与传输**（coerce 四分支的行为测试在 ``tests/runtime/test_context_coerce.py``
· T048；关键字 / 合并的行为测试在 ``tests/facade/test_context_channel.py`` · T050）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict

import pytest

from freegraph.graph import END, START, StateGraph


class _State(TypedDict):
    x: int


@dataclass
class _Ctx:
    user: str
    n: int = 1


def _compiled(builder: object) -> object:
    builder.add_node("n", lambda state: {"x": 1})
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    return builder.compile()


class TestContextSchemaSavedAndTransported:
    def test_second_positional_schema_is_saved_and_transportable(self) -> None:
        # FR-025：第二位置参数（上游同款）· 保存后经编译产物可传输至运行入口。
        builder = StateGraph(_State, _Ctx)
        compiled = _compiled(builder)
        assert compiled._builder_spec.context_schema is _Ctx

    def test_schema_default_is_none(self) -> None:
        # 缺省 ⇒ None（coerce 分支②的数据源；既有单参调用零变化）。
        compiled = _compiled(StateGraph(_State))
        assert compiled._builder_spec.context_schema is None

    def test_keyword_form_schema_also_saved(self) -> None:
        # 关键字形态与位置形态同值（上游同款：位置参数亦可关键字传入）。
        builder = StateGraph(_State, context_schema=_Ctx)
        compiled = _compiled(builder)
        assert compiled._builder_spec.context_schema is _Ctx

    def test_config_schema_keyword_is_rejected(self) -> None:
        # FR-025「不接」：freegraph 从无 config_schema 历史参数名 ⇒ 内置 TypeError
        # （上游 graph/state.py:225-232 的弃用警告分支不接）。
        with pytest.raises(TypeError):
            StateGraph(_State, config_schema=_Ctx)

    def test_single_arg_construction_unchanged(self) -> None:
        # 零回归：单参构造 + 常规建图流程不受影响。
        builder = StateGraph(_State)
        compiled = _compiled(builder)
        assert compiled.invoke({"x": 0}) == {"x": 1}
