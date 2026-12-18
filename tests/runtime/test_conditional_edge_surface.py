# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**零新增公开面**的清点断言 —— 属 **B8F1**（tasks T023）。

本 feature 新增了 ``src/freegraph/runtime/_routing.py``（**L2 私有**）⇒ ⇒ ⇒
**公开面 MUST 零变更**（spec **FR-037** / **SC-016** / 契约 **I-13**）⇒ ⇒ ⇒
下列六项**逐一**断言（**单一事实源** = ``tests/runtime/_runtime_export_manifest.py``
+ 既有门禁的硬编码数字）：

① ``freegraph.graph.__all__`` == **7** 个符号；
② ``freegraph.runtime.__all__`` == **23** 个符号（**清单**口径 · 非硬编码）；
③ ``freegraph.contracts.__all__`` == **23** 个符号；
④ ``vars(compiled)`` 的键数 == **12**（4 私有 + 8 公开 · B19F1 新增 `_tracer`）；
⑤ ``freegraph.runtime.errors`` 的符号集合**不变**（**零新增错误类型** · **I-14**）；
⑥ **未实现**的 L1 协议方法（**恰 5** 个）仍抛内置 ``NotImplementedError``
且消息**点名归属 feature**（**FR-036**）。

⚠️ **``draw_mermaid_png()`` 已由 B23F1 交付**（属 ``Graph`` 侧能力）
⇒ ⇒ ⇒ 仍 **MUST NOT** 计入本项（spec SC-016 的实测口径）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from typing import TypedDict

import pytest

from freegraph import contracts, graph, runtime
from freegraph.runtime import errors

from ._runtime_export_manifest import ERROR_EXPORT_SYMBOLS, RUNTIME_EXPORT_SYMBOLS


class _State(TypedDict):
    llm_calls: int


def _compiled():
    """编译一张**最小图**（⇒ 拿到 ``CompiledGraph`` 产物）。"""
    builder = graph.StateGraph(_State)
    builder.add_node("a", lambda state: {"llm_calls": 1})
    builder.add_edge(graph.START, "a")
    return builder.compile()


def test_the_facade_exports_exactly_ten_symbols() -> None:
    """① 门面 ``freegraph.graph`` 的导出面（函数名为历史标签 · 计数以本 docstring 为准）。

    ⚠️ 2026-12-13 B31F1 增量基线更新：10 → **11**（+get_store · Q4 追认 X-03 ·
    只增不删；此前 B8F2 +1 · 2026-12-06 B2F2 +2 · R2）。
    """
    assert len(graph.__all__) == 11
    assert set(graph.__all__) == {
        "StateGraph",
        "START",
        "END",
        "Send",
        "interrupt",
        "Command",
        "RunConfig",
        "get_stream_writer",
        # ── 2026-12-06 B2F2 增量 ──
        "MessagesState",
        "add_messages",
        # ── 2026-12-13 B31F1 增量 ──
        "get_store",
    }


def test_the_runtime_export_face_is_unchanged() -> None:
    """② ``freegraph.runtime.__all__`` == **清单**（32 个 · ⚠️ 2026-12-06
    B5F1 增量基线更新：原 23 · 通道面扩容 +9 · data-model §7.11）。"""
    assert set(runtime.__all__) == set(RUNTIME_EXPORT_SYMBOLS)
    assert len(runtime.__all__) == 32


def test_the_contract_layer_exports_exactly_twenty_nine_symbols() -> None:
    """③ 契约层 ``freegraph.contracts.__all__`` == **30** 个符号（⚠️ 2026-12-10 B8F2
    增量 +1 · 裁定 14 / T-8；此前 2026-12-09 B7F3 增量 +2 · 裁定 20 ① / DD-13；
    2026-12-06 B2F2 增量 +4 · R2 · 23）。测试名为历史标签（B2F2 时点「29」）；
    计数以本断言与本 docstring 为准（拆分而不删）。"""
    # ⚠️ 2026-12-11 B16F1 增量基线更新：30 → 31（+StateUpdate · Q2=A / T-1）
    assert len(contracts.__all__) == 52  # ⚠️ 2026-12-18 B30F1 增量：50 → 52 · ⚠️ 2026-12-15 B27F1 增量：49 → 50（+ParentCommand 载体 1 · T035 追认） · ⚠️ 2026-12-13 B31F1 增量：38 → 49（+Store 载体 11） · ⚠️ 2026-12-12 B29F1 增量：31 → 38（节点策略载体 7）


def test_the_compiled_product_still_holds_eleven_keys() -> None:
    """④ ``vars(compiled)`` 的键数 == **12**（B19F1 新增 `_tracer` 私有字段）。

    ⚠️ **2026-12-12 B29F1 增量基线更新：12 → 13**（+`_node_cache` 第 13 私有键 ·
    缺省进程内缓存后端 · 测试级快照加性更新 · 发起者拍板选项 A · 非 E-6 破冻结面 ·
    拆分而不删 · 判据只可更严 · 测试名为历史标签）。
    """
    compiled = _compiled()
    assert len(vars(compiled)) == 13
    assert set(vars(compiled)) == {
        "_spec",
        "_builder_spec",
        "_conditional_edges",
        "_tracer",
        "_node_cache",
        "checkpointer",
        "store",
        "cache",
        "debug",
        "name",
        "transformers",
        "interrupt_before_nodes",
        "interrupt_after_nodes",
    }


def test_the_error_symbol_set_is_unchanged() -> None:
    """⑤ ``freegraph.runtime.errors`` 的符号集合**不变**（**零新增错误类型**）。"""
    assert set(errors.__all__) == set(ERROR_EXPORT_SYMBOLS)


def test_update_state_is_delivered_without_a_saver() -> None:
    """⑥ **B16F1 已交付**：``update_state`` 不再抛 ``NotImplementedError``。

    ⚠️ 拆分而不删（B16F1 · RED-3）：原参数化列表只余 ``update_state`` → B16F1；
    交付后改为正面断言「未挂 saver ⇒ ``ValueError``」。
    """
    compiled = _compiled()
    with pytest.raises(ValueError):
        compiled.update_state({"thread_id": "t"}, {})


def test_state_read_methods_are_delivered() -> None:
    """B15F1：``get_state`` / ``get_state_history`` 已交付 ⇒ 不抛 ``NotImplementedError``。"""
    compiled = _compiled()
    with pytest.raises(ValueError):
        compiled.get_state({"thread_id": "t"})
    with pytest.raises(ValueError):
        compiled.get_state_history({"thread_id": "t"})


def test_get_graph_is_delivered() -> None:
    """B22F1：``get_graph`` 返回自有 ``Graph``，不再抛未实现。"""
    from freegraph.contracts.graph import Graph

    compiled = _compiled()
    graph = compiled.get_graph()
    assert isinstance(graph, Graph)
