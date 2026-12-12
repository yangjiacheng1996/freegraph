# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · US7 `input_schema` 收窄判据测试（T042 · FR-006 · I-17）。

**TDD 先红**：本文件在 T043（`_build_spec` subscribes 收窄 + `_wrap_node_action`
mapper 折入）落地前为红（``input_schema`` 现仅存储未消费）。

判据来源：上游 ``langgraph`` 1.2.11 实测（2026-12-13 探针 · ``state.py:1516-1524``
``_pick_mapper`` / ``:1732-1746`` ``_coerce_state``）：

* ① TypedDict 子集 ⇒ dict 收窄（**∩ 有值通道** · 探针 ⑦：无值键缺席）；
* ② dataclass / pydantic ⇒ **模型实例**（``schema(**input)`` 同款）；
* ③ TypedDict ⇒ dict 原样；
* ④ 普通类（有 ``__annotations__``）⇒ 与 TypedDict 同判（**无 schema 形态
  特判** · ``_is_state_schema`` 通用判据 = 「有 ``__annotations__``」·
  ``__root__`` 不实现 = B4F1 Q6 原样 · 本文件不承载）；
* ⑤ 非法 ⇒ freegraph **STRICTER**：B4F1 原因码 ``InvalidSchemaError``
  fail-fast（上游 = UserWarning + 静默跳过 · S-01 族登记）；
* ⑥ 图级 dataclass/pydantic ``state_schema`` 承接（plan 登记项 2 · B4F1
  FR-104 缺口承接 · Q-16 影响面 ≈ 0 复核清单化）：节点入参 dict → **模型
  实例**（上游 ``state.py:1516`` 结构）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict

import pytest

from freegraph.graph import END, START, StateGraph
from freegraph.runtime.errors import InvalidSchemaError


class _Full(TypedDict):
    x: int
    z: str


class _SubX(TypedDict):
    x: int


@dataclass
class _DC:
    x: int = 0
    z: str = ""


class TestNodeLevelNarrowing:
    """①②③④ · 节点级 ``input_schema`` 收窄 + mapper 形态。"""

    def test_typeddict_subset_narrows_keys(self) -> None:
        seen: list = []

        def node(s):
            seen.append(dict(s))
            return {"x": s["x"]}

        b = StateGraph(_Full)
        b.add_node("n", node, input_schema=_SubX)
        b.add_edge(START, "n")
        b.add_edge("n", END)
        b.compile().invoke({"x": 1, "z": "s"})
        # ③ dict 原样 + ① 只含 schema 键（z 被排除）
        assert seen == [{"x": 1}]

    def test_subset_intersection_with_valued_channels(self) -> None:
        # ① ∩ 有值通道：schema 键在 state 中**无值** ⇒ 缺席（上游探针 ⑦ 同款）
        seen: list = []

        def node(s):
            seen.append(dict(s))
            return {}

        class _SubXZ(TypedDict):
            x: int
            z: str

        b = StateGraph(_Full)
        b.add_node("n", node, input_schema=_SubXZ)
        b.add_edge(START, "n")
        b.add_edge("n", END)
        b.compile().invoke({"x": 1})  # z 无值
        assert seen == [{"x": 1}], seen

    def test_dataclass_input_schema_yields_instance(self) -> None:
        seen: list = []

        def node(s):
            seen.append(s)
            return {}

        b = StateGraph(_Full)
        b.add_node("n", node, input_schema=_DC)
        b.add_edge(START, "n")
        b.add_edge("n", END)
        b.compile().invoke({"x": 1, "z": "s"})
        # ② 模型实例（schema(**input) 同款 · 上游探针 ② 同款）
        assert isinstance(seen[0], _DC)
        assert seen[0].x == 1 and seen[0].z == "s"

    def test_pydantic_input_schema_yields_instance(self) -> None:
        pydantic = pytest.importorskip("pydantic")

        class _PM(pydantic.BaseModel):
            x: int = 0
            z: str = ""

        seen: list = []

        def node(s):
            seen.append(s)
            return {}

        b = StateGraph(_Full)
        b.add_node("n", node, input_schema=_PM)
        b.add_edge(START, "n")
        b.add_edge("n", END)
        b.compile().invoke({"x": 1, "z": "s"})
        assert isinstance(seen[0], _PM)
        assert seen[0].x == 1 and seen[0].z == "s"

    def test_plain_class_uses_generic_criterion(self) -> None:
        # ④ 普通类（有 __annotations__）⇒ 与 TypedDict 同判（无特判分支）
        class _PlainX:
            x: int  # 仅 x（少于 _Full ⇒ 收窄可区分 · 防全等假绿）

        seen: list = []

        def node(s):
            seen.append(dict(s))
            return {}

        b = StateGraph(_Full)
        b.add_node("n", node, input_schema=_PlainX)
        b.add_edge(START, "n")
        b.add_edge("n", END)
        b.compile().invoke({"x": 1, "z": "s"})
        # 通用判据消费（parse_state_schema「有 __annotations__」）⇒ 收窄到
        # 类注解键集（dict 形态 · 非模型实例 —— 非 dataclass/pydantic）
        assert seen == [{"x": 1}], seen


class TestInvalidSchemaFailFast:
    """⑤ 非法 input_schema ⇒ B4F1 原因码 fail-fast（STRICTER · S-01 族）。

    ⚠️ 上游 = ``UserWarning("Invalid state_schema: 42...")`` + 节点**静默
    跳过**（2026-12-13 探针实测 · 无抛出）⇒ freegraph 采 B4F1 既有哲学：
    **显式失败**（``InvalidSchemaError`` · 原因码机器可读）。
    """

    def test_non_schema_input_schema_fails_fast(self) -> None:
        b = StateGraph(_Full)
        b.add_node("n", lambda s: {}, input_schema=42)
        b.add_edge(START, "n")
        b.add_edge("n", END)
        with pytest.raises(InvalidSchemaError) as ei:
            b.compile()
        assert ei.value.key is None
        assert ei.value.reason == "not_a_state_schema"


class TestGraphLevelCoercionAdoption:
    """⑥ 图级 dataclass state_schema 承接（plan 登记项 2 · FR-104 缺口）。

    上游 ``state.py:1516``：``input_schema = node.input_schema or
    builder.state_schema`` ⇒ 图级 dataclass/pydantic schema 的节点入参 =
    **模型实例**（``_coerce_state``）。freegraph 现状（T043 前）= dict ⇒
    本用例先红 · T043 折入 mapper 后转绿（Q-16 影响面 ≈ 0 已复核）。
    """

    def test_graph_level_dataclass_yields_instance(self) -> None:
        seen: list = []

        def node(s):
            seen.append(s)
            return {}

        @dataclass
        class _GDC:
            x: int = 0

        b = StateGraph(_GDC)
        b.add_node("n", node)
        b.add_edge(START, "n")
        b.add_edge("n", END)
        b.compile().invoke({"x": 1})
        assert isinstance(seen[0], _GDC), type(seen[0])
        assert seen[0].x == 1