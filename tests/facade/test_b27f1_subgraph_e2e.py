# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B27F1 · US1 端到端红测试（T010 · **先红** · TDD · spec US1 验收场景 1…4）。

**判据权威**：``specs/b27f1-subgraph/spec.md`` US1 · quickstart §1.1/§1.2 ·
上游实证（探针 2026-12-15：输入 = 共享键交集 · 输出 = 父键过滤 ·
``add_node("x", 42)`` / ``add_node(42)`` ⇒ ``TypeError``（类型一致 · 文案差异
已登记）· ``add_node(compiled)`` 单形态上游接受）。

⚠️ TDD：T011（add_node 接受面）/ T012（wrapper）落地前 US1-1/US1-3 必红；
US1-2（形态② 零新增机制）与 US1-4 的既有失败信号**今天就绿**（回归锚）。
"""

from __future__ import annotations

import operator
from typing import Annotated, Any

import pytest
from typing_extensions import TypedDict


class S(TypedDict):
    x: int


class M(TypedDict):
    """模块级归约 schema（局部类的 ``Annotated`` 无法被 get_type_hints 解析）。"""

    log: Annotated[list[str], operator.add]


def _child() -> Any:
    """标准小子图（``x + 1`` · 形态① 素材）。"""
    from freegraph.graph import END, START, StateGraph

    sub = StateGraph(S)
    sub.add_node("sn", lambda s: {"x": s["x"] + 1})
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)
    return sub.compile()


def _parent(child: Any, name: str = "child") -> Any:
    from freegraph.graph import END, START, StateGraph

    par = StateGraph(S)
    par.add_node(name, child)
    par.add_edge(START, name)
    par.add_edge(name, END)
    return par.compile()


# ── US1-1 · 形态① 编译子图直接作节点（共享键直通 · 零 wrapper）──────────


def test_us1_1_shared_key_passthrough() -> None:
    """US1-1：共享状态键 ⇒ 子图直接读写父图同名通道 · 终态与上游一致。

    上游对位（quickstart §1.1 同款场景）：``{"x": 1}`` ⇒ ``{"x": 2}``。
    """
    pc = _parent(_child())
    out = pc.invoke({"x": 1})
    assert out == {"x": 2}
    # 返回值可安全回喂纪律保持（B7F3 FR-112 同款：键集 = 有值 key 集）
    assert set(out) == {"x"}


def test_us1_1_reducer_channel_passthrough() -> None:
    """US1-1 增强：归约通道（``operator.add``）跨层直通 —— **上游怪癖照抄**
    （原则 XI 纪律② · 探针 2026-12-15 实证）：子见共享键全量 ⇒ 子终值含
    父值 ⇒ 写回经父 reducer 再归约 ⇒ ``['root', 'root', 'child']``（上游
    同款「重复」· MUST NOT「顺手修」）。"""
    from freegraph.graph import END, START, StateGraph

    sub = StateGraph(M)
    sub.add_node("sn", lambda s: {"log": ["child"]})
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)

    par = StateGraph(M)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)

    out = par.compile().invoke({"log": ["root"]})
    # 上游对位（探针同款场景）：{'log': ['root', 'root', 'child']}
    assert out == {"log": ["root", "root", "child"]}


def test_us1_1_shared_keys_with_extra_parent_key() -> None:
    """US1-1 边界：父有子无的键 ⇒ 原样直通（上游探针 B：``y`` 不受影响）。"""
    from freegraph.graph import END, START, StateGraph

    class P(TypedDict):
        x: int
        y: int

    class C(TypedDict):
        x: int

    sub = StateGraph(C)
    sub.add_node("sn", lambda s: {"x": s["x"] + 1})
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)

    par = StateGraph(P)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)

    out = par.compile().invoke({"x": 1, "y": 5})
    assert out == {"x": 2, "y": 5}


def test_us1_1_child_extra_key_dropped() -> None:
    """US1-1 边界：子有父无的键 ⇒ 终值过滤丢弃（上游探针 B：``z=99`` 不出现 ·
    MUST NOT 触发未知键失败 —— 上游 ``output_keys`` 过滤同款）。"""
    from freegraph.graph import END, START, StateGraph

    class P(TypedDict):
        x: int

    class C(TypedDict):
        x: int
        z: int

    sub = StateGraph(C)
    sub.add_node("sn", lambda s: {"x": s["x"] + 1, "z": 99})
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)

    par = StateGraph(P)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)

    out = par.compile().invoke({"x": 1})
    assert out == {"x": 2}
    assert "z" not in out


# ── US1-2 · 形态② 节点内调用（wrapper · 零新增机制 · 今天就绿 = 回归锚）──


def test_us1_2_in_node_invoke_different_schema() -> None:
    """US1-2：父子 schema 不同 ⇒ 用户 wrapper 函数映射（上游
    ``use-subgraphs.md:36`` 形态 · freegraph 零新增机制 ⇒ B27F1 前已可用）。"""
    from freegraph.graph import END, START, StateGraph

    class P(TypedDict):
        v: str

    class C(TypedDict):
        w: str

    sub = StateGraph(C)
    sub.add_node("sn", lambda s: {"w": s["w"].upper()})
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)
    subc = sub.compile()

    def wrapper(state: P) -> P:
        out = subc.invoke({"w": state["v"]})
        return {"v": out["w"]}

    par = StateGraph(P)
    par.add_node("wrap", wrapper)
    par.add_edge(START, "wrap")
    par.add_edge("wrap", END)

    assert par.compile().invoke({"v": "hi"}) == {"v": "HI"}


# ── US1-3 · 同一编译子图实例复用（两个父图 / 两个节点位置）──────────────


def test_us1_3_reuse_two_parents() -> None:
    """US1-3：同一编译子图实例挂进两个父图 ⇒ 行为一致（KR-8 无共享可变态 ·
    上游「Reusing a set of nodes in multiple graphs」卖点 · 隔离边界实测）。"""
    child = _child()
    out_a = _parent(child, name="child").invoke({"x": 1})
    out_b = _parent(child, name="other").invoke({"x": 10})
    assert out_a == {"x": 2}
    assert out_b == {"x": 11}


def test_us1_3_reuse_two_positions_same_parent() -> None:
    """US1-3：同一父图两个节点位置复用同一实例 ⇒ 各自独立执行。"""
    from freegraph.graph import END, START, StateGraph

    child = _child()
    par = StateGraph(S)
    par.add_node("c1", child)
    par.add_node("c2", child)
    par.add_edge(START, "c1")
    par.add_edge("c1", "c2")
    par.add_edge("c2", END)

    assert par.compile().invoke({"x": 0}) == {"x": 2}


def test_us1_3_reuse_with_checkpointer_threads_isolated() -> None:
    """US1-3 + saver：复用实例 + 两会话 ⇒ 行为一致（ns 维度隔离判据归
    T016/T021 · 此处锁端到端不串扰）。"""
    from freegraph.graph import END, START, StateGraph
    from freegraph.persistence import MemorySaver

    child = _child()
    saver = MemorySaver()
    par = StateGraph(S)
    par.add_node("child", child)
    par.add_edge(START, "child")
    par.add_edge("child", END)
    compiled = par.compile(checkpointer=saver)
    assert compiled.invoke({"x": 1}, {"thread_id": "t1"}) == {"x": 2}
    assert compiled.invoke({"x": 1}, {"thread_id": "t2"}) == {"x": 2}


# ── US1-4 · 非法形态失败信号（类型一致 · 文案差异已登记）────────────────


def test_us1_4_invalid_action_type() -> None:
    """US1-4：``add_node("x", 42)`` ⇒ ``TypeError``（上游同类型 · freegraph
    自有文案 = 既有签制口径 · 差异登记 D-01 note）。"""
    from freegraph.graph import StateGraph

    par = StateGraph(S)
    with pytest.raises(TypeError, match="requires a callable action"):
        par.add_node("x", 42)


def test_us1_4_invalid_node_type() -> None:
    """US1-4：``add_node(42)`` ⇒ ``TypeError``。"""
    from freegraph.graph import StateGraph

    par = StateGraph(S)
    with pytest.raises(TypeError, match="must be a str or a callable"):
        par.add_node(42)


def test_us1_4_single_compiled_form_accepted() -> None:
    """US1-4：``add_node(compiled)`` 单形态 ⇒ 上游接受（探针 A3）⇒ freegraph
    同接受（名字推断走既有链：``CompiledGraph`` 无 ``__name__`` ⇒ 类型名）。"""
    from freegraph.graph import END, START, StateGraph

    par = StateGraph(S)
    par.add_node(_child())  # 不抛 ⇒ 接受
    par.add_edge(START, "CompiledGraph")
    par.add_edge("CompiledGraph", END)
    exported = par.compile().get_graph()
    names = {node.name for node in exported.nodes}
    assert "CompiledGraph" in names  # 既有推断链（type(node).__name__）


# ── T015 · wrapper 边界 / 静态中断点 / 三层 ns 链 ─────────────────────


def test_t015_static_interrupt_point_on_subgraph_node() -> None:
    """T015 / Edge Case：静态中断点施于子图节点名 ⇒ **天然命中**
    （``runtime/_static.py`` 成员语义 · 该文件零改动 · B13F1 判据对位）。

    ⚠️ 静态挂起的恢复需要 checkpointer（根层既有语义 · 状态持久化）——
    无 saver 时 ``invoke(None)`` = 新会话再挂起（既有行为 · 非本子图机制）。
    """
    from freegraph.graph import END, START, StateGraph
    from freegraph.persistence import MemorySaver

    par = StateGraph(S)
    par.add_node("child", _child())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    compiled = par.compile(checkpointer=MemorySaver(), interrupt_before=["child"])

    suspended = compiled.invoke({"x": 1}, {"thread_id": "t"})
    # 静态挂起：子图未执行（x 不变）· 恢复后完成
    assert suspended["x"] == 1
    resumed = compiled.invoke(None, {"thread_id": "t"})
    assert resumed["x"] == 2


def test_t015_static_interrupt_after_subgraph_node() -> None:
    """T015：``interrupt_after`` 施于子图节点名 ⇒ 子图执行后静态挂起。"""
    from freegraph.graph import END, START, StateGraph
    from freegraph.persistence import MemorySaver

    par = StateGraph(S)
    par.add_node("child", _child())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    compiled = par.compile(
        checkpointer=MemorySaver(), interrupt_after=["child"]
    )

    first = compiled.invoke({"x": 1}, {"thread_id": "t"})
    assert first["x"] == 2  # 子图已执行
    assert compiled.invoke(None, {"thread_id": "t"})["x"] == 2  # 恢复 = 终态


def test_t015_kr8_wrapper_no_shared_mutable_state() -> None:
    """T015 / KR-8：wrapper 每次调用独立构造补丁 config（无共享可变态）——
    同一子图实例跨多次父图运行 ⇒ 结果互不污染。"""
    from freegraph.graph import END, START, StateGraph
    from freegraph.persistence import MemorySaver

    child = _child()  # 单实例 · 无 checkpointer（compile()）
    saver = MemorySaver()

    par_a = StateGraph(S)
    par_a.add_node("child", child)
    par_a.add_edge(START, "child")
    par_a.add_edge("child", END)

    par_b = StateGraph(S)
    par_b.add_node("child", child)
    par_b.add_edge(START, "child")
    par_b.add_edge("child", END)

    compiled_a = par_a.compile(checkpointer=saver)
    compiled_b = par_b.compile(checkpointer=saver)

    # 交替运行（同 saver · 不同 thread）⇒ 各自独立
    assert compiled_a.invoke({"x": 1}, {"thread_id": "ka"}) == {"x": 2}
    assert compiled_b.invoke({"x": 5}, {"thread_id": "kb"}) == {"x": 6}
    assert compiled_a.invoke({"x": 1}, {"thread_id": "ka2"}) == {"x": 2}


def test_t015_three_layer_ns_chain() -> None:
    """T015 / Edge Case：三层嵌套 ⇒ 最内层节点 EI ns = **三帧全链**
    （``mid:<seg>|inner:<seg>|leaf:<seg>`` · E-a 形状的 EI 侧对位 ·
    每段 ``name:segment``）。"""
    from freegraph.graph import END, START, StateGraph

    seen: list[str] = []

    def leaf(state: S, runtime: Any = None) -> S:
        seen.append(runtime.execution_info.checkpoint_ns)
        return {"x": state["x"]}

    inner = StateGraph(S)
    inner.add_node("leaf", leaf)
    inner.add_edge(START, "leaf")
    inner.add_edge("leaf", END)

    mid = StateGraph(S)
    mid.add_node("inner", inner.compile())
    mid.add_edge(START, "inner")
    mid.add_edge("inner", END)

    par = StateGraph(S)
    par.add_node("mid", mid.compile())
    par.add_edge(START, "mid")
    par.add_edge("mid", END)
    par.compile().invoke({"x": 1})

    assert seen, "最内层节点应执行"
    ns = seen[0]
    frames = ns.split("|")
    assert len(frames) == 3, f"三帧全链: {ns!r}"
    for frame, expected_name in zip(frames, ("mid", "inner", "leaf")):
        name, segment = frame.split(":", 1)
        assert name == expected_name
        assert segment  # 段非空（task-id 段载体 · 结构 DIFF ④）


# ── T022 · stream ns e2e（FR-009 · I-10 · P-hitl 顺序判词）─────────────


def _two_layer_plain():
    from freegraph.graph import END, START, StateGraph

    sub = StateGraph(S)
    sub.add_node("sn", lambda s: {"x": s["x"] + 1})
    sub.add_edge(START, "sn")
    sub.add_edge("sn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    return par.compile()


def test_t022_subgraph_events_carry_real_ns() -> None:
    """T022：``stream(subgraphs=True)`` ⇒ 子层事件带**真实层级 ns**
    （``('child:<seg>',)`` · 每层一元素 · E-a 形状）· root ``()`` 保持 ·
    **子层事件先于父层**（P-hitl 顺序判词）。"""
    compiled = _two_layer_plain()
    events = list(
        compiled.stream(
            {"x": 0}, stream_mode="updates", subgraphs=True
        )
    )
    assert events
    for event in events:
        assert isinstance(event, tuple) and len(event) == 2
    child_events = [e for e in events if e[0]]  # 非空 ns = 子层
    root_events = [e for e in events if not e[0]]  # () = 根层
    assert child_events, "应有子层事件"
    assert root_events, "应有根层事件"
    # 子层 ns 形状：单元素 'child:<seg>'
    for ns, _env in child_events:
        assert len(ns) == 1
        name, segment = ns[0].split(":", 1)
        assert name == "child" and segment
    # 顺序：全部子层事件先于根层事件（P-hitl）
    first_root_idx = next(i for i, e in enumerate(events) if not e[0])
    last_child_idx = max(
        i for i, e in enumerate(events) if e[0]
    )
    assert last_child_idx < first_root_idx


def test_t022_non_subgraphs_path_unchanged() -> None:
    """T022 / I-10：非 ``subgraphs=True`` 路径**零改动**（裸信封 · 子层
    事件弃置 = 既有行为）。"""
    compiled = _two_layer_plain()
    events = list(compiled.stream({"x": 0}, stream_mode="updates"))
    assert events
    for envelope in events:
        assert isinstance(envelope, dict)  # 裸信封（非二元组）
        assert set(envelope) == {
            "stream_mode",
            "payload",
            "run_id",
            "thread_id",
        }


def test_t022_values_mode_ns_consistent() -> None:
    """T022：多 mode（values/updates）ns 一致（同一事件流双档同 ns）。"""
    compiled = _two_layer_plain()
    events = list(
        compiled.stream(
            {"x": 0}, stream_mode=["values", "updates"], subgraphs=True
        )
    )
    child_ns = {e[0] for e in events if e[0]}
    assert child_ns, "应有子层事件"
    for ns in child_ns:
        assert len(ns) == 1 and ns[0].startswith("child:")


def test_t022_v2_envelope_real_ns() -> None:
    """T022 / F-6：v2 统一信封 ``ns`` 键 = **真实层级值**（``subgraphs=True`` ·
    键集 / 顺序零变 · 根 ``()`` 保持）。"""
    compiled = _two_layer_plain()
    events = list(
        compiled.stream(
            {"x": 0}, stream_mode="updates", version="v2", subgraphs=True
        )
    )
    assert events
    child_seen = False
    root_seen = False
    for envelope in events:
        assert isinstance(envelope, dict)
        assert "ns" in envelope
        if envelope["ns"]:
            child_seen = True
            assert len(envelope["ns"]) == 1
        else:
            root_seen = True
    assert child_seen and root_seen


def test_t020_get_state_subgraphs_aggregation() -> None:
    """T020 / FR-010：``get_state(subgraphs=True)`` ⇒ 子图节点的 task
    ``.state`` 挂**子图聚合快照**（values/next/中断值 · 上游探针 C 形状）·
    缺省 ``subgraphs=False`` 路径零变化。"""
    from freegraph.graph import START, END, StateGraph, interrupt
    from freegraph.persistence import MemorySaver

    def cn(state: S) -> S:
        v = interrupt("need")
        return {"x": state["x"] + v}

    sub = StateGraph(S)
    sub.add_node("cn", cn)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    compiled = par.compile(checkpointer=MemorySaver())
    cfg = {"configurable": {"thread_id": "t-agg"}}
    compiled.invoke({"x": 1}, cfg)

    # 缺省路径零变化（无 task.state 挂载判据面 · 仅锁不抛 + 快照在位）
    plain = compiled.get_state(cfg)
    assert plain is not None

    snap = compiled.get_state(cfg, subgraphs=True)
    assert snap is not None
    assert tuple(snap.next) == ("child",)
    child_tasks = [t for t in snap.tasks if t.name == "child"]
    assert child_tasks, "子图节点 task 必须在位"
    child_state = child_tasks[0].state
    assert child_state is not None, "task.state 应挂子图聚合快照"
    assert child_state.values == {"x": 1}
    assert tuple(child_state.next) == ("cn",)
    assert tuple(i.value for i in child_state.interrupts) == ("need",)
    assert tuple(i.value for i in snap.interrupts) == ("need",)
    # 子层快照 config 携带 ns（自描述 · I-9）
    assert child_state.config.configurable.get("checkpoint_ns", "").startswith(
        "child:"
    )


def test_t022_interrupt_round_dual_layer_events() -> None:
    """T022 / I-5.3 / P-hitl：中断轮 ``subgraphs=True`` 流 = **子层与根层
    各一条** ``__interrupt__`` 信封事件（同一 Interrupt · **子层先**）·
    根 ``invoke`` 不抛（挂起态返回 · 姊妹判据见 test_b27f1_interrupt_ns）。"""
    from freegraph.graph import START, END, StateGraph, interrupt
    from freegraph.persistence import MemorySaver

    def cn(state: S) -> S:
        v = interrupt("need")
        return {"x": state["x"] + v}

    sub = StateGraph(S)
    sub.add_node("cn", cn)
    sub.add_edge(START, "cn")
    sub.add_edge("cn", END)
    par = StateGraph(S)
    par.add_node("child", sub.compile())
    par.add_edge(START, "child")
    par.add_edge("child", END)
    compiled = par.compile(checkpointer=MemorySaver())

    events = list(
        compiled.stream(
            {"x": 1},
            {"configurable": {"thread_id": "t-dual"}},
            stream_mode="updates",
            subgraphs=True,
        )
    )
    interrupt_events = [
        (ns, env)
        for ns, env in events
        if env["stream_mode"] == "updates"
        and "__interrupt__" in env["payload"]
    ]
    assert len(interrupt_events) == 2, (
        f"中断轮应恰有子层+根层各一条 __interrupt__: {interrupt_events}"
    )
    (child_ns, child_env), (root_ns, root_env) = interrupt_events
    assert child_ns, "子层事件 ns 非空（先）"
    assert root_ns == (), "根层事件 ns = ()（后）"
    child_items = child_env["payload"]["__interrupt__"]
    root_items = root_env["payload"]["__interrupt__"]
    assert len(child_items) == 1 and len(root_items) == 1
    # 同一 Interrupt（值一致 · id 一致 —— stream 路径无持久化 ⇒ 同一载荷对象）
    assert child_items[0].value == root_items[0].value == "need"
    assert child_items[0].id == root_items[0].id
