# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B10F1 增量 · **跨层多中断 `resume` map 差分**（DI-09…DI-13 · 值对拍上游）。

**载体注记（登记 · 拆分而不删）**：tasks T072 原文写「落
``tests/differential/parity_probe.py``」—— 该文件的 ``Scenario`` 是**扁平图**
模型（不支持子图）⇒ 跨层场景按 **B27F1 先例**（``test_b27f1_subgraph_parity.py``
抬头「新独立 parity 文件 · B31F1 / B33F1 / B7F2 注入差分先例」）落**本独立
文件**；**编号保持 DI-09…DI-13**（判词 / 缺席即 skip / 假 SAME == 0 纪律不变 ·
parity_probe 既有 95 条**逐字不变**）。

**编号纪律**：``DI-`` 前缀（与 parity_probe 的 DI-01…DI-08 不重号 —— 本文件
是**新文件局部**编号段 · B27F1 的 D-xx 先例同款消歧逻辑）。

上游 ``langgraph 1.2.11`` 缺席 ⇒ 整文件 skip（不是 fail · B5F2 纪律照旧）。
**值对拍**：同一「子图双中断 + map 恢复」图在两侧各跑 ⇒ 各节点恢复值 /
挂起状态 / 最终状态逐项对拍 ⇒ **假 SAME == 0**（两侧 id 算法不同
（blake2b vs xxh3 · X-4）⇒ **各侧用自己的 id** 提交 · 比的是**值**不是 id）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import operator
from typing import Annotated

import pytest
from typing_extensions import TypedDict

from freegraph.graph import END, START, StateGraph as FGStateGraph

lg_graph = pytest.importorskip("langgraph.graph")

LGStateGraph = lg_graph.StateGraph
LGSTART = lg_graph.START
LGEND = lg_graph.END


class _S(TypedDict):
    log: Annotated[list, operator.add]


def _ids_by_value(result: dict) -> dict[str, str]:
    items = list(result.get("__interrupt__") or ())
    return {item.value: item.id for item in items}


def _leaf(name: str, do_interrupt):
    def node(state: dict) -> dict:
        value = do_interrupt(f"ask-{name}")
        return {"log": [f"{name}={value}"]}

    return node


def _two_level(is_fg: bool, saver):
    """根 → sub（子图内 a、b 并行各中断一次）· 两侧同形。"""
    if is_fg:
        from freegraph.graph import interrupt as do_interrupt

        SG, start, end = FGStateGraph, START, END
    else:
        from langgraph.types import interrupt as do_interrupt

        SG, start, end = LGStateGraph, LGSTART, LGEND
    sub = SG(_S)
    sub.add_node("a", _leaf("a", do_interrupt))
    sub.add_node("b", _leaf("b", do_interrupt))
    sub.add_edge(start, "a")
    sub.add_edge(start, "b")
    sub.add_edge("a", end)
    sub.add_edge("b", end)
    root = SG(_S)
    root.add_node("sub", sub.compile())
    root.add_edge(start, "sub")
    root.add_edge("sub", end)
    return root.compile(checkpointer=saver)


def _fanout_two_level(is_fg: bool, saver):
    """fan-out × 跨层：`Send`→子图载体 ×2 · 各实例内部各中断一次（E-36）。"""
    if is_fg:
        from freegraph.graph import Command, Send, interrupt as do_interrupt

        SG, start, end = FGStateGraph, START, END
    else:
        from langgraph.types import (
            Command,
            Send,
            interrupt as do_interrupt,
        )

        SG, start, end = LGStateGraph, LGSTART, LGEND

    def fan(state: dict):
        return Command(goto=[Send("sub", {"log": []}), Send("sub", {"log": []})])

    sub = SG(_S)
    sub.add_node("a", _leaf("a", do_interrupt))
    sub.add_edge(start, "a")
    sub.add_edge("a", end)
    root = SG(_S)
    root.add_node("fan", fan)
    root.add_node("sub", sub.compile())
    root.add_edge(start, "fan")
    root.add_edge("sub", end)
    return root.compile(checkpointer=saver)


def _fg_saver():
    from freegraph.persistence import MemorySaver

    return MemorySaver()


def _lg_saver():
    from langgraph.checkpoint.memory import InMemorySaver

    return InMemorySaver()


def _fg_command(resume, update=None):
    from freegraph.graph import Command

    return Command(resume=resume, update=update) if update else Command(resume=resume)


def _lg_command(resume, update=None):
    from langgraph.types import Command

    return Command(resume=resume, update=update) if update else Command(resume=resume)


# ── DI-09 · 跨层双中断全量 map（值对拍 · SAME）──────────────────────────


def test_di09_crosslayer_full_map_value_parity() -> None:
    """**DI-09 / SC-023**（E-27 母版）：子图双中断 + 全量 map ⇒ 两侧
    **各节点各拿各值** · 无残留挂起 · 终态 log 逐项相等（**假 SAME == 0**）。
    """
    fg = _two_level(True, _fg_saver())
    up = _two_level(False, _lg_saver())
    cfg = {"configurable": {"thread_id": "di09"}}

    fg_susp = fg.invoke({"log": []}, cfg)
    up_susp = up.invoke({"log": []}, cfg)
    fg_ids, up_ids = _ids_by_value(fg_susp), _ids_by_value(up_susp)
    assert set(fg_ids) == set(up_ids) == {"ask-a", "ask-b"}, "挂起形态两侧必须一致"

    fg_done = fg.invoke(_fg_command({fg_ids["ask-a"]: "A", fg_ids["ask-b"]: "B"}), cfg)
    up_done = up.invoke(_lg_command({up_ids["ask-a"]: "A", up_ids["ask-b"]: "B"}), cfg)

    assert "__interrupt__" not in fg_done and "__interrupt__" not in up_done
    assert sorted(fg_done["log"]) == sorted(up_done["log"]), (
        f"DI-09 终态分叉: fg={fg_done['log']} up={up_done['log']}"
    )
    assert sorted(fg_done["log"]) == ["a=A", "b=B"], (
        f"值对拍锚（E-27）: fg={fg_done['log']}"
    )


def test_di09b_fanout_crosslayer_value_parity() -> None:
    """**DI-09b / 拍板 C-1**（E-36 母版）：fan-out × 跨层 ⇒ 两实例各拿各值
    · 两侧终态逐项相等。
    """
    fg = _fanout_two_level(True, _fg_saver())
    up = _fanout_two_level(False, _lg_saver())
    cfg = {"configurable": {"thread_id": "di09b"}}

    fg_susp = fg.invoke({"log": []}, cfg)
    up_susp = up.invoke({"log": []}, cfg)
    fg_items = list(fg_susp["__interrupt__"])
    up_items = list(up_susp["__interrupt__"])
    assert len(fg_items) == len(up_items) == 2, "两实例双中断两侧一致"

    fg_done = fg.invoke(
        _fg_command({fg_items[0].id: "V1", fg_items[1].id: "V2"}), cfg
    )
    up_done = up.invoke(
        _lg_command({up_items[0].id: "V1", up_items[1].id: "V2"}), cfg
    )
    assert "__interrupt__" not in fg_done and "__interrupt__" not in up_done
    assert sorted(fg_done["log"]) == sorted(up_done["log"]), (
        f"DI-09b 终态分叉: fg={fg_done['log']} up={up_done['log']}"
    )
    assert sorted(fg_done["log"]) == ["a=V1", "a=V2"], (
        f"值对拍锚（E-36）: fg={fg_done['log']}"
    )


# ── DI-10 · 部分 map + 二段补全（SAME）──────────────────────────────────


def test_di10_partial_map_then_complete() -> None:
    """**DI-10 / SC-024①**（E-28 母版）：部分 map ⇒ 未指定仍挂起（两侧
    一致）⇒ 旧 id 二段补全 ⇒ 终态值不串扰且两侧逐项相等。
    """
    fg = _two_level(True, _fg_saver())
    up = _two_level(False, _lg_saver())
    cfg = {"configurable": {"thread_id": "di10"}}

    fg_ids = _ids_by_value(fg.invoke({"log": []}, cfg))
    up_ids = _ids_by_value(up.invoke({"log": []}, cfg))

    fg_mid = fg.invoke(_fg_command({fg_ids["ask-a"]: "A"}), cfg)
    up_mid = up.invoke(_lg_command({up_ids["ask-a"]: "A"}), cfg)
    fg_pending, up_pending = _ids_by_value(fg_mid), _ids_by_value(up_mid)
    assert set(fg_pending) == set(up_pending) == {"ask-b"}, (
        f"DI-10 部分 map 后挂起形态分叉: fg={fg_pending} up={up_pending}"
    )
    assert fg_pending["ask-b"] == fg_ids["ask-b"], "未消费者的 .id 必须稳定（I-18）"

    fg_done = fg.invoke(_fg_command({fg_ids["ask-b"]: "B"}), cfg)
    up_done = up.invoke(_lg_command({up_ids["ask-b"]: "B"}), cfg)
    assert "__interrupt__" not in fg_done and "__interrupt__" not in up_done
    assert sorted(fg_done["log"]) == sorted(up_done["log"]) == ["a=A", "b=B"]


# ── DI-11 · 跨层空 dict（SAME）──────────────────────────────────────────


def test_di11_crosslayer_empty_dict() -> None:
    """**DI-11 / SC-024④**（E-30 母版）：空 dict ⇒ 两侧全部仍挂起 ·
    不报错 · 挂起形态（按 value）逐项一致。
    """
    fg = _two_level(True, _fg_saver())
    up = _two_level(False, _lg_saver())
    cfg = {"configurable": {"thread_id": "di11"}}

    fg_ids = _ids_by_value(fg.invoke({"log": []}, cfg))
    up_ids = _ids_by_value(up.invoke({"log": []}, cfg))

    fg_mid = fg.invoke(_fg_command({}), cfg)
    up_mid = up.invoke(_lg_command({}), cfg)
    assert set(_ids_by_value(fg_mid)) == set(_ids_by_value(up_mid)) == {
        "ask-a",
        "ask-b",
    }, "空 dict ⇒ 全部仍挂起（两侧一致）"
    assert _ids_by_value(fg_mid) == fg_ids, "空 dict 后 .id 逐字不变"


# ── DI-12 / DI-13 · 失败信号（STRICTER · X-2 / X-3 范围增补）────────────


def test_di12_non_id_key_freegraph_stricter() -> None:
    """**DI-12 / SC-025**（E-31① 母版 · 判词 **STRICTER**）：跨层挂起 > 1 +
    非 id 键 ⇒ freegraph 显式 ``ambiguous_resume``；上游**静默**（父层
    ``_pending_interrupts`` 只取 ``value[0].id`` 的怪癖 · 竞态投喂不可判定）
    ⇒ 差异 = 已登记的 STRICTER 方向（X-2 / X-3 范围增补 · 裁定 14）。
    """
    from freegraph.runtime.errors import InterruptError

    fg = _two_level(True, _fg_saver())
    up = _two_level(False, _lg_saver())
    cfg = {"configurable": {"thread_id": "di12"}}

    fg.invoke({"log": []}, cfg)
    up.invoke({"log": []}, cfg)

    with pytest.raises(InterruptError) as excinfo:
        fg.invoke(_fg_command({"not-an-id": "X"}), cfg)
    assert excinfo.value.reason == "ambiguous_resume"

    # 上游不抛（静默怪癖）⇒ STRICTER 判词的证据（MUST NOT 记假 SAME）
    up_result = up.invoke(_lg_command({"not-an-id": "X"}), cfg)
    assert isinstance(up_result, dict), "上游静默（不抛）= STRICTER 的对侧证据"


def test_di13_hexlookalike_key_freegraph_stricter() -> None:
    """**DI-13 / SC-025**（E-31③ 母版 · 判词 **STRICTER**）：32-hex **形似**
    键（非任何挂起 id）⇒ freegraph ``ambiguous_resume``（X-3 识别规则跨层
    复核成立）；上游误判为 map ⇒ 无人恢复 ⇒ 全体仍挂起（不报错）。
    """
    from freegraph.runtime.errors import InterruptError

    fg = _two_level(True, _fg_saver())
    up = _two_level(False, _lg_saver())
    cfg = {"configurable": {"thread_id": "di13"}}

    fg_ids = _ids_by_value(fg.invoke({"log": []}, cfg))
    up.invoke({"log": []}, cfg)

    with pytest.raises(InterruptError) as excinfo:
        fg.invoke(_fg_command({"0" * 32: "X"}), cfg)
    assert excinfo.value.reason == "ambiguous_resume"
    assert "0" * 32 not in fg_ids, "形似键不得被误认为挂起 id"

    up_result = up.invoke(_lg_command({"0" * 32: "X"}), cfg)
    assert set(_ids_by_value(up_result)) == {"ask-a", "ask-b"}, (
        "上游形似键 ⇒ 全体仍挂起（STRICTER 的对侧证据）"
    )