# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B27F1 · ns 载体红测试（T005 · **先红** · TDD · data-model §2 判定式）。

**判据权威**：``contracts/subgraph-runtime-contract.md`` I-1 / I-2 ·
``data-model.md`` §1.1（三表征）/ §2.1…§2.3（装配判定式 · 上游逐字）。

⚠️ TDD 纪律：本文件在 T006（``runtime/_ns.py``）/ T007（EI 真实值）/
T008（守卫退役）落地前**必须红**；落地后全绿。
"""

from __future__ import annotations

from typing import Any

import pytest


# ── ① assemble_task_ns 判定式（data-model §2.1 逐字 · I-1）──────────────


def test_assemble_task_ns_formula() -> None:
    """``checkpoint_ns(task) = parent_ns + NS_SEP + name``（parent_ns=="" 无前缀段）
    ⇒ ``task_checkpoint_ns = checkpoint_ns + NS_END + task_id``（上游
    ``_algo.py:615/624`` 逐字）。"""
    from freegraph.runtime._ns import NS_END, NS_SEP, assemble_task_ns

    assert NS_SEP == "|"
    assert NS_END == ":"
    # 根 loop 任务（parent_ns == ""）⇒ 无前缀段
    assert assemble_task_ns("", "r", "seg1") == f"r{NS_END}seg1"
    # 子 loop 任务（parent_ns = 父任务 task_checkpoint_ns）⇒ 链式
    assert assemble_task_ns("child:segC", "cn", "segN") == "child:segC|cn:segN"


def test_ns_key_name_verbatim() -> None:
    """键名逐字 ``checkpoint_ns``（上游 ``_internal/_constants.py:58``）。"""
    from freegraph.runtime._ns import CHECKPOINT_NS_KEY

    assert CHECKPOINT_NS_KEY == "checkpoint_ns"


# ── ② recast_checkpoint_ns ≡ 上游表达式（_internal/_config.py:38-50）────


def test_recast_checkpoint_ns() -> None:
    """剔 task-id 段与数字段（上游表达式逐字等价）。"""
    from freegraph.runtime._ns import recast_checkpoint_ns

    # 上游母版：NS_SEP.join(part.split(NS_END)[0] for part in ns.split(NS_SEP)
    #            if not part.isdigit())
    assert recast_checkpoint_ns("child:abc|cn:def") == "child|cn"
    assert recast_checkpoint_ns("child:abc") == "child"
    assert recast_checkpoint_ns("") == ""
    # 纯数字段剔除（上游 isdigit 分支）· 各段取 NS_END 首（剔 task-id 段）
    assert recast_checkpoint_ns("a:1|b:2") == "a|b"
    assert recast_checkpoint_ns("mid:x|7|inner:y") == "mid|inner"


# ── ③ 三表征并存（I-2 · MUST NOT 统一化 · P-EI/E-a/E-b 实证）────────────


def test_three_representations_distinct() -> None:
    """config/saver 侧 = ``str`` · stream 侧 = ``tuple``（每层一元素）·
    EI 侧 = 任务级全链 ``str`` —— 互不换算（I-2 · 任何统一化 = 违例）。"""
    from freegraph.runtime._ns import ns_to_stream_tuple

    # config/saver 侧：str 形态（装配函数返回 str）
    from freegraph.runtime._ns import assemble_task_ns

    cfg_side = assemble_task_ns("child:s1", "cn", "s2")
    assert isinstance(cfg_side, str)
    # stream 侧：tuple（split(NS_SEP) · 上游 _loop.py:367-371）
    stream_side = ns_to_stream_tuple("child:s1|inner:s2")
    assert stream_side == ("child:s1", "inner:s2")
    assert isinstance(stream_side, tuple)
    # 根：config 侧 '' · stream 侧 ()
    assert ns_to_stream_tuple("") == ()
    # EI 侧：str 全链（与 config 侧同型但语义位不同 · 不换算）
    ei_side = assemble_task_ns("", "r", "s0")
    assert isinstance(ei_side, str)
    assert ei_side != "".join(stream_side)  # 形态不可互推（MUST NOT 统一化）


def test_ns_to_stream_tuple_root() -> None:
    """root ns ``''`` ⇒ 流侧 ``()``（B8F2 root 语义保持 · F-6）。"""
    from freegraph.runtime._ns import ns_to_stream_tuple

    assert ns_to_stream_tuple("") == ()


# ── ④ 守卫退役（checkpoint_ns 非空不再 ValueError · RED-2/RED-4 联动）──


def test_resolve_read_config_accepts_ns() -> None:
    """``resolve_read_config`` 不再拒绝非空 ``checkpoint_ns``（T008 退役 ·
    ns 感知读取放行）。"""
    from freegraph.runtime._state_read import resolve_read_config

    resolved = resolve_read_config(
        {"thread_id": "t", "configurable": {"checkpoint_ns": "sub"}}
    )
    assert resolved.configurable.get("checkpoint_ns") == "sub"


def test_first_graph_replay_ns_guard_retired() -> None:
    """``_first_graph`` 显式重放路径的 ns 守卫退役（T007 · superstep.py
    :3093-3099 位）—— 非空 ns 不再 ``ValueError("…no subgraphs")``。

    判据：源码中守卫文案消失（拆分而不删注记在案）+ 行为面由 RED-6 处置
    承载（重放未知 ns ⇒ "does not exist" ValueError · 真实行为）。
    """
    import inspect

    from freegraph.runtime import superstep

    source = inspect.getsource(superstep._first_graph)
    assert "checkpoint_ns is not supported in v1" not in source


# ── ⑤ EI 任务级全链（根节点非空 · P-EI 判词 · RED-1 联动）──────────────


def test_execution_info_checkpoint_ns_real_value() -> None:
    """``ExecutionInfo.checkpoint_ns`` = **任务级全链 ns**（根节点亦非空 =
    ``'节点名:task-id'`` 段结构 · P-EI · L-1 生效 · T007）。"""
    from typing_extensions import TypedDict

    from freegraph.graph import START, END, StateGraph

    class S(TypedDict):
        x: int

    seen: list[Any] = []

    def node(state: S, runtime: Any = None) -> S:
        seen.append(runtime.execution_info.checkpoint_ns)
        return {"x": state["x"]}

    builder = StateGraph(S)
    builder.add_node("r", node)
    builder.add_edge(START, "r")
    builder.add_edge("r", END)
    compiled = builder.compile()
    compiled.invoke({"x": 1})

    assert seen, "节点应看到 execution_info"
    ns = seen[0]
    assert isinstance(ns, str)
    assert ns != "", "P-EI：根图节点 ns 亦非空（原「根 ns」表述不精确 · 已订正）"
    # 段结构判据：name:segment（DIFF ④ · 字节形态与上游 uuid 差异已登记）
    assert ":" in ns
    name, _segment = ns.split(":", 1)
    assert name == "r"
    assert _segment  # 段非空


def test_execution_info_nested_full_chain() -> None:
    """子图节点 EI ns = **根至本任务全链**（``NS_SEP`` 连接 · 每段 ``name:seg``）。

    ⚠️ 依赖 T011/T012（add_node 编译产物分支 + wrapper）—— 在 US1 落地前红。
    """
    from typing_extensions import TypedDict

    from freegraph.graph import START, END, StateGraph

    class S(TypedDict):
        x: int

    seen: list[tuple[str, str]] = []

    def child_node(state: S, runtime: Any = None) -> S:
        seen.append(("child", runtime.execution_info.checkpoint_ns))
        return {"x": state["x"]}

    sub = StateGraph(S)
    sub.add_node("cn", child_node)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)

    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    par.compile().invoke({"x": 1})

    assert seen, "子图节点应执行"
    ns = seen[0][1]
    assert "|" in ns, f"子图节点 ns 应为全链（含父段）: {ns!r}"
    frames = ns.split("|")
    assert len(frames) == 2
    for frame in frames:
        assert ":" in frame and frame.split(":", 1)[0] and frame.split(":", 1)[1]


# ── ⑥ parent_frame_ns（data-model §2.4 · PARENT 载体 helper · T036 消费）──


def test_parent_frame_ns() -> None:
    """``parent_frame_ns``：剥当前帧段（上游 ``_retry.py:544-570`` 语义对位 ·
    freegraph 段结构无独立数字段 ⇒ 三段剥段坍缩为一段）。"""
    from freegraph.runtime._ns import parent_frame_ns

    assert parent_frame_ns("child:s1|cn:s2") == "child:s1"
    assert parent_frame_ns("child:s1") == ""
    assert parent_frame_ns("") == ""
