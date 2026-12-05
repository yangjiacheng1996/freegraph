# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B2F2 增量 · ``add_messages`` 差分场景（T048 · research D-32 判定表固化）。

与上游 ``langgraph 1.2.11`` **同场景对跑** · 判词三态（原则 XI）：

* **SAME×7**：① append（``message.py:215-234``）/ ② 同 id 替换含撤销删除标记
  （``:220-225``）/ ③ ``id=None`` 就地赋裸 uuid4（怪癖 ③ · ``:202-208``）/
  ④ 单个 Message coerce（``:188-192``）/ ⑤a 按 id 删（``:221-222,234``）/
  ⑤b ``REMOVE_ALL_MESSAGES`` 全删返回 ``right[idx+1:]``（``:209-213``）/
  ⑤c 未知 id ⇒ ``ValueError`` **同类型同文案**（``:227-230``）；
* **DIFF×3**：``format=`` 关键字（``:236-237,376-378``）/ dict 表示（``:193-201``）/
  零参 · 单参 curry（``:41-58``）——能力缺位 · 理由 = 零依赖红线（D-29）⇒
  freegraph 侧显式 ``TypeError``（fail-fast · MUST NOT 静默）。

**纪律**：

* 上游导入（``langgraph`` / ``langchain_core``）MUST 在**函数体内**（防共享 pytest
  进程 ``sys.modules`` 污染 —— ``conftest.py`` 模块 docstring 的仓库教训）⇒
  **缺席即 skip**（skip ≠ pass ⇒ 记入 ``harness/verification/B2F2/manual-verification.md``
  「遗留问题」节 · B4F1 D-18 同口径）；
* 消息 fixture = **langchain_core 消息对象**（实测边界：上游 ``convert_to_messages``
  **不接受** freegraph 鸭子 fixture）；场景 ③ MUST 显式 ``id=None`` 构造
  （langchain_core 1.9.1 构造时自动赋 ``lc_`` 前缀 id · 实测）；
* freegraph 侧的鸭子载体 / 失败面单测在 ``tests/facade/test_messages_state.py``
  （CI 可跑 · 零第三方依赖）；
* 判定表 = **固化快照**（增删改行 MUST 重新核实上游锚点 · 原则 XI ③）。
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest

from freegraph.contracts import REMOVE_ALL_MESSAGES, RemoveMessage
from freegraph.graph import add_messages as fg_add_messages


def _lc() -> Any:
    """``langchain_core.messages`` 模块（**函数体内导入** · 缺席即 skip）。"""
    pytest.importorskip("langchain_core")
    from langchain_core import messages as lc_messages

    return lc_messages


def _up() -> Any:
    """上游 ``add_messages``（**函数体内导入** · 缺席即 skip）。"""
    pytest.importorskip("langgraph")
    from langgraph.graph.message import add_messages as up_add_messages

    return up_add_messages


def _project(messages: Any) -> list[tuple[str, str, str | None]]:
    """确定性投影：``(类名, content, id)`` —— 跨实现比较用（鸭子透传 ⇒ 类名同款）。"""
    return [(type(m).__name__, str(m.content), m.id) for m in messages]


class TestMessagesParitySame:
    """SAME×7 —— 成功路径可观察状态照抄上游（原则 XI · 锚点 2026-12-06 核实）。"""

    def test_d1_append(self) -> None:
        """① append-only（``message.py:215-234``）⇒ SAME。"""
        lc, up = _lc(), _up()
        up_out = up(
            [lc.HumanMessage(content="a", id="1")],
            [lc.HumanMessage(content="b", id="2")],
        )
        fg_out = fg_add_messages(
            [lc.HumanMessage(content="a", id="1")],
            [lc.HumanMessage(content="b", id="2")],
        )
        assert _project(up_out) == _project(fg_out) == [
            ("HumanMessage", "a", "1"),
            ("HumanMessage", "b", "2"),
        ]

    def test_d2_same_id_replace_with_revoke(self) -> None:
        """② 同 id 替换 **含撤销删除标记**（``:220-225`` · ``:224`` discard）⇒ SAME。

        序列：``right = [RemoveMessage(id=1), 真实消息(id=1)]`` ⇒ 替换且不留删除。
        """
        lc, up = _lc(), _up()
        right_spec = [
            ("remove", "1"),
            ("msg", "revived"),
        ]

        def build():
            left = [lc.HumanMessage(content="old", id="1")]
            right = []
            for kind, payload in right_spec:
                if kind == "remove":
                    right.append(lc.RemoveMessage(id=payload))
                else:
                    right.append(lc.HumanMessage(content=payload, id="1"))
            return left, right

        up_left, up_right = build()
        fg_left, fg_right = build()
        up_out = up(up_left, up_right)
        fg_out = fg_add_messages(fg_left, fg_right)
        assert _project(up_out) == _project(fg_out) == [
            ("HumanMessage", "revived", "1")
        ]

    def test_d3_missing_id_inplace_uuid4(self) -> None:
        """③ 怪癖：``id=None`` ⇒ **就地**赋裸 ``uuid4``（``:202-208`` · 突变用户原对象）⇒ SAME。

        langchain_core 1.9.1 构造时自动赋 ``lc_`` 前缀 id（实测）⇒ MUST 显式
        ``id=None`` 才能触发该分支；freegraph 侧赋值形态 = ``str(uuid.uuid4())``
        （上游逐字 · **无 ``lc_`` 前缀**）。
        """
        lc, up = _lc(), _up()
        m_up = lc.HumanMessage(content="x", id=None)
        m_fg = lc.HumanMessage(content="x", id=None)
        assert m_up.id is None and m_fg.id is None

        up_out = up([m_up], [])
        fg_out = fg_add_messages([m_fg], [])

        # 突变发生在**用户原对象**上（透传 · 非拷贝）
        for m in (m_up, m_fg):
            assert m.id is not None, "怪癖 ③ 未触发（就地赋值缺失）"
            uuid.UUID(m.id)  # 可解析
            assert not m.id.startswith("lc_"), "赋值形态 MUST 为裸 uuid4（上游逐字）"
        assert len(up_out) == 1 and len(fg_out) == 1
        assert up_out[0] is m_up and fg_out[0] is m_fg  # 透传同一对象

    def test_d4_single_message_coerce(self) -> None:
        """④ ``right`` 为单个 Message（非 list）⇒ coerce（``:188-192``）⇒ SAME。"""
        lc, up = _lc(), _up()
        up_out = up([lc.HumanMessage(content="a", id="1")], lc.HumanMessage(content="b", id="2"))
        fg_out = fg_add_messages([lc.HumanMessage(content="a", id="1")], lc.HumanMessage(content="b", id="2"))
        assert _project(up_out) == _project(fg_out) == [
            ("HumanMessage", "a", "1"),
            ("HumanMessage", "b", "2"),
        ]

    def test_d5a_remove_by_id(self) -> None:
        """⑤a ``RemoveMessage`` 按 id 删（``:221-222,234``）⇒ SAME。"""
        lc, up = _lc(), _up()
        up_out = up(
            [lc.HumanMessage(content="a", id="1"), lc.HumanMessage(content="b", id="2")],
            [lc.RemoveMessage(id="1")],
        )
        fg_out = fg_add_messages(
            [lc.HumanMessage(content="a", id="1"), lc.HumanMessage(content="b", id="2")],
            [lc.RemoveMessage(id="1")],  # 上游载体 ⇒ freegraph 走名字级鸭子辅判（D-25）
        )
        assert _project(up_out) == _project(fg_out) == [("HumanMessage", "b", "2")]

    def test_d5b_remove_all(self) -> None:
        """⑤b ``REMOVE_ALL_MESSAGES`` 全删 ⇒ 返回 ``right[idx+1:]``（``:209-213``）⇒ SAME。"""
        lc, up = _lc(), _up()
        # sentinel 值本身的对跑（上游常量 vs freegraph 常量 · 逐字一致）
        from langgraph.graph.message import REMOVE_ALL_MESSAGES as up_sentinel

        assert up_sentinel == REMOVE_ALL_MESSAGES == "__remove_all__"

        up_out = up(
            [lc.HumanMessage(content="a", id="1")],
            [lc.RemoveMessage(id=up_sentinel), lc.HumanMessage(content="tail", id="9")],
        )
        fg_out = fg_add_messages(
            [lc.HumanMessage(content="a", id="1")],
            [lc.RemoveMessage(id=REMOVE_ALL_MESSAGES), lc.HumanMessage(content="tail", id="9")],
        )
        assert _project(up_out) == _project(fg_out) == [("HumanMessage", "tail", "9")]

    def test_d5c_remove_unknown_id_value_error(self) -> None:
        """⑤c 删除不存在的 id ⇒ ``ValueError`` **同类型同文案**（``:227-230``）⇒ SAME。"""
        lc, up = _lc(), _up()
        with pytest.raises(ValueError) as up_exc:
            up([lc.HumanMessage(content="a", id="1")], [lc.RemoveMessage(id="nope")])
        with pytest.raises(ValueError) as fg_exc:
            fg_add_messages([lc.HumanMessage(content="a", id="1")], [lc.RemoveMessage(id="nope")])
        # 原则 XI ①「逐字照抄（含异常类型家族）」⇒ 文案亦逐字（实测上游锚点 :229）
        assert str(fg_exc.value) == str(up_exc.value)
        assert "nope" in str(fg_exc.value)


class TestMessagesParityDiff:
    """DIFF×3 —— 能力缺位（零依赖红线 · D-29）：freegraph 侧显式失败 · MUST NOT 静默。"""

    def test_d8_format_keyword(self) -> None:
        """``format=`` 关键字：上游成功 / 非法值 ``ValueError``；freegraph 一律 ``TypeError``。

        判词 **DIFF（能力缺位 · 理由 = 零依赖红线）**——上游锚点 ``:236-237,376-378``
        （``_format_messages`` 内 lazy import ``convert_to_openai_messages`` · 上游该功能
        自身也要求另装 langchain-core ≥ 0.3.11）。
        """
        lc, up = _lc(), _up()
        a = lc.HumanMessage(content="a", id="1")
        b = lc.HumanMessage(content="b", id="2")
        # 上游：langchain-openai ⇒ 成功（dev 环境有 langchain-core）
        up_formatted = up([a], [b], format="langchain-openai")
        assert isinstance(up_formatted, list) and len(up_formatted) == 2
        # 上游：非法值 ⇒ ValueError
        with pytest.raises(ValueError):
            up([a], [b], format="bogus")
        # freegraph：两参签名 ⇒ 任何 format= 都显式 TypeError（fail-fast）
        with pytest.raises(TypeError):
            fg_add_messages([a], [b], format="langchain-openai")
        with pytest.raises(TypeError):
            fg_add_messages([a], [b], format="bogus")

    def test_d9_dict_representation(self) -> None:
        """dict 表示：上游**成功**（convert 成消息 · ``:193-201``）；freegraph 显式 ``TypeError``。

        判词 **DIFF（能力缺位 · 零依赖红线）**——⚠️ 上游接受 dict 是**成功路径**而非
        失败信号 ⇒ 不构成「更严」（D-29 订正登记 · 三态一致 v1.12.0）。
        """
        lc, up = _lc(), _up()
        up_out = up([], [{"role": "user", "content": "dict-repr"}])
        assert len(up_out) == 1 and up_out[0].content == "dict-repr"
        with pytest.raises(TypeError):
            fg_add_messages([], [{"role": "user", "content": "dict-repr"}])
        with pytest.raises(TypeError):
            fg_add_messages([], [("user", "tuple-repr")])

    def test_d10_curry_not_copied(self) -> None:
        """curry（``:41-58`` 包装器）：上游零参 ⇒ ``partial`` / 单参 ⇒ ``ValueError``；
        freegraph 零参 · 单参 ⇒ 原生 ``TypeError``。判词 **DIFF（能力缺位）**。

        ``partial`` 分支是 ``format`` 预绑定的载体 · freegraph 不支持 ``format``
        ⇒ curry 无存在理由（D-28 · 不照抄包装器）。
        """
        lc, up = _lc(), _up()
        a = lc.HumanMessage(content="a", id="1")
        partial = up()
        assert callable(partial)  # 上游：零参 ⇒ partial（成功路径）
        with pytest.raises(ValueError):
            up([a])  # 上游：单参 ⇒ ValueError
        with pytest.raises(TypeError):
            fg_add_messages()  # freegraph：原生 TypeError
        with pytest.raises(TypeError):
            fg_add_messages([a])


class TestFreegraphCarrierParity:
    """freegraph **自有载体**（``RemoveMessage`` / ``REMOVE_ALL_MESSAGES``）的行为面
    —— 上游载体不可导入 freegraph 侧（零依赖）⇒ 本组为 freegraph-only 断言
    （上游语义锚点见 D-5a/b/c · 行为一致性由上面 SAME×7 已锚）。"""

    def test_own_carrier_deletion(self) -> None:
        class Duck:
            def __init__(self, content: str, id: str | None = None) -> None:
                self.content = content
                self.id = id

        out = fg_add_messages(
            [Duck("a", id="1"), Duck("b", id="2")], [RemoveMessage(id="1")]
        )
        assert [m.content for m in out] == ["b"]
        out = fg_add_messages(
            [Duck("a", id="1")],
            [RemoveMessage(id=REMOVE_ALL_MESSAGES), Duck("tail", id="9")],
        )
        assert [m.content for m in out] == ["tail"]
