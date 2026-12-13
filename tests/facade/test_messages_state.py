# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B2F2 增量 · ``MessagesState`` / ``add_messages`` 的导出面与行为断言（T049 + T050）。

覆盖的成功标准（spec 增量节）：

* **SC-201** ``MessagesState`` 被导出且形态一致（注解上游同款 · 归约器绑定 ·
  载体类型内置非 ``Any`` · ``StateGraph(MessagesState)`` 构造形态）；
* **SC-202** ``add_messages`` 被导出且过**二元性判据**（B4F1
  ``contracts/binary-criterion.md`` §1 口径：位置参数计数 == 2）+ 归约器提取
  （``parse_state_schema`` ⇒ ``has_reducer`` 且 ``reducer is add_messages``）；
* **SC-203** 行为 ①–⑤（含**怪癖 ③**：无 ``id`` 就地赋**裸 uuid4** · 突变用户原对象 ·
  MUST NOT 被「修正」；删除三分支；未知 id ⇒ ``ValueError`` 同类型）；
* **SC-204** 显式失败面（``format=`` 关键字 / dict 表示 / 元组表示 / 零参 / 单参
  ⇒ ``TypeError`` · **静默成功数 == 0**）；
* **SC-207** 载体族契约层可达（4 符号）+ **不在**门面 ``__all__``（门面保持 10）。

**鸭子 fixture**（``Duck`` 自定义小类）⇒ 本文件 **CI 可跑**（零第三方依赖）；
与上游的对跑在 ``tests/differential/test_b2f2_messages_parity.py``（缺席即 skip）。
"""

from __future__ import annotations

import inspect
import typing
import uuid

import pytest

import freegraph.graph as facade
from freegraph.contracts import (
    REMOVE_ALL_MESSAGES,
    Message,
    MessagesState,
    RemoveMessage,
)
from freegraph.graph import StateGraph, add_messages
from freegraph.runtime.schema import parse_state_schema


class Duck:
    """鸭子 fixture：带 ``.id`` / ``.content`` 的小类（freegraph 不需要懂消息类型）。"""

    def __init__(self, content: str, id: str | None = None) -> None:
        self.content = content
        self.id = id


# ── T049 · SC-201 / SC-202 / SC-207（导出面与形状）────────────────────


class TestMessagesStateExportShape:
    """SC-201：``MessagesState`` 导出且形态与上游同款（``message.py:372-373``）。"""

    def test_exported_by_facade(self) -> None:
        assert "MessagesState" in facade.__all__
        # 门面取到的就是契约层那个对象（FR-004 同口径 · is 判定）
        assert facade.MessagesState is MessagesState
        assert facade.add_messages is add_messages

    def test_annotation_shape_upstream_isomorphic(self) -> None:
        hints = typing.get_type_hints(MessagesState, include_extras=True)
        ann = hints["messages"]
        # 归约器绑定：__metadata__ 末位 is add_messages（同一对象）
        assert hasattr(ann, "__metadata__")
        assert ann.__metadata__[-1] is add_messages
        # 载体类型 = 内置载体（非 Any · FR-205 ③）
        elem = typing.get_args(ann.__origin__)[0]
        assert elem is Message
        assert elem is not typing.Any

    def test_state_graph_construction_form(self) -> None:
        """18 项覆盖表 #2：``StateGraph(MessagesState)`` 构造形态（只保证构造）。"""
        builder = StateGraph(MessagesState)
        assert builder is not None


class TestAddMessagesBinaryCriterion:
    """SC-202：二元性判据（B4F1 判定表 §1 口径）+ 归约器提取。"""

    def test_two_positional_parameters(self) -> None:
        params = inspect.signature(add_messages).parameters.values()
        positional = sum(
            p.kind
            in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
            for p in params
        )
        assert positional == 2
        # 参数名上游逐字（left / right · Principle XI ①）
        assert [p.name for p in params] == ["left", "right"]

    def test_reducer_extraction_from_messages_state(self) -> None:
        spec = parse_state_schema(MessagesState)
        channel = spec.channels["messages"]
        assert channel.has_reducer is True
        assert channel.reducer is add_messages


class TestCarrierReachability:
    """SC-207：载体族契约层可达 + 不进门面（门面保持 10）。"""

    def test_contracts_imports(self) -> None:
        # T049 的 SC-207 判据：4 符号一次性导入成功（模块级 import 已证）
        assert REMOVE_ALL_MESSAGES == "__remove_all__"
        carrier = RemoveMessage(id="1")
        assert carrier.id == "1"

    def test_carriers_not_in_facade(self) -> None:
        assert "Message" not in facade.__all__
        assert "RemoveMessage" not in facade.__all__
        assert "REMOVE_ALL_MESSAGES" not in facade.__all__
        assert "MessagesState" in facade.__all__  # 类型面进**门面**（Q3 ③）
        assert len(facade.__all__) == 11  # ⚠️ 2026-12-13 B31F1 增量：10 → 11（+get_store · Q4 追认 X-03）


# ── T050 · SC-203 / SC-204（行为 ①–⑤ + 显式失败面）───────────────────


class TestAddMessagesBehavior:
    """SC-203：语义 ①–⑤（上游 ``message.py:187-244`` 同款 · 鸭子 fixture · CI 可跑）。"""

    def test_append_and_inplace_uuid_quirk(self) -> None:
        """① append + ③ 怪癖：无 ``id`` ⇒ 就地赋**裸 uuid4**（突变用户原对象）。"""
        a, b = Duck("a"), Duck("b")
        out = add_messages([a], [b])
        assert len(out) == 2
        assert out[0] is a and out[1] is b  # 透传同一对象（非拷贝）
        for m in (a, b):
            assert m.id is not None, "怪癖 ③ 未触发（就地赋值缺失）"
            uuid.UUID(m.id)  # 可解析为 UUID
            assert not m.id.startswith("lc_"), "赋值形态 MUST 为裸 uuid4（上游逐字）"

    def test_same_id_replace_and_revoke_removal(self) -> None:
        """② 同 id 替换（含**撤销删除标记** · 上游 ``:224`` discard）。"""
        x = Duck("old", id="1")
        out = add_messages([x], [Duck("new", id="1")])
        assert len(out) == 1 and out[0].content == "new"

        out2 = add_messages(
            [Duck("old", id="1")],
            [RemoveMessage(id="1"), Duck("revived", id="1")],
        )
        assert len(out2) == 1 and out2[0].content == "revived"

    def test_single_message_coerce(self) -> None:
        """④ 单个 Message（非 list）⇒ coerce（上游 ``:188-192``）。"""
        out = add_messages([Duck("a", id="1")], Duck("b", id="2"))
        assert len(out) == 2
        out_left = add_messages(Duck("a", id="1"), [Duck("b", id="2")])
        assert len(out_left) == 2

    def test_remove_by_id(self) -> None:
        """⑤a ``RemoveMessage`` 按 id 删（自有载体 · isinstance 主判）。"""
        out = add_messages(
            [Duck("a", id="1"), Duck("b", id="2")], [RemoveMessage(id="1")]
        )
        assert [m.content for m in out] == ["b"]

    def test_remove_all_sentinel(self) -> None:
        """⑤b ``REMOVE_ALL_MESSAGES`` 全删 ⇒ 返回 ``right[idx+1:]``（上游 ``:209-213``）。"""
        out = add_messages(
            [Duck("a", id="1")],
            [RemoveMessage(id=REMOVE_ALL_MESSAGES), Duck("tail", id="9")],
        )
        assert [m.content for m in out] == ["tail"]

    def test_remove_unknown_id_raises_value_error(self) -> None:
        """⑤c 删除不存在的 id ⇒ ``ValueError``（上游**同类型** · 文案逐字 ``:229``）。"""
        with pytest.raises(ValueError) as excinfo:
            add_messages([Duck("a", id="1")], [RemoveMessage(id="nope")])
        assert "nope" in str(excinfo.value)


class TestAddMessagesFailureSurface:
    """SC-204：显式失败面（fail-fast · MUST NOT 静默 · D-29）。静默成功数 == 0。"""

    def test_format_keyword_raises(self) -> None:
        with pytest.raises(TypeError):
            add_messages([], [], format="langchain-openai")
        with pytest.raises(TypeError):
            add_messages([], [], format="bogus")

    def test_dict_representation_raises(self) -> None:
        with pytest.raises(TypeError):
            add_messages([], [{"role": "user", "content": "x"}])

    def test_tuple_representation_raises(self) -> None:
        with pytest.raises(TypeError):
            add_messages([], [("user", "x")])

    def test_zero_and_one_arg_raise(self) -> None:
        with pytest.raises(TypeError):
            add_messages()  # type: ignore[call-arg]
        with pytest.raises(TypeError):
            add_messages([])  # type: ignore[call-arg]

    def test_object_without_id_raises(self) -> None:
        """无 ``.id`` 属性的对象（鸭子判定的关键判定）⇒ 显式 ``TypeError``。"""

        class NoId:
            content = "x"

        with pytest.raises(TypeError):
            add_messages([], [NoId()])
