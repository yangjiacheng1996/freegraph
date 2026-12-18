# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B7F2 编译测试的共享夹具（最小合法图 / 注入哨兵 / 警告捕获 / 归一化摘要）。"""

from __future__ import annotations

import warnings
from contextlib import contextmanager
from typing import Any, Iterator

from freegraph.graph import END, START, StateGraph

from ._builder_support import (  # noqa: F401 - 供测试模块复用
    CallCounter,
    RichState,
    State,
    node_a,
    node_b,
    router,
    unnamed_router,
)


def build_minimal_graph(
    *,
    state_schema: Any = State,
    conditional: bool = False,
) -> StateGraph:
    """构造一张最小合法图（``START → a`` + ``a → b`` / 条件边 + ``b → END``）。"""
    graph = StateGraph(state_schema)
    graph.add_node("a", node_a)
    graph.add_node("b", node_b)
    graph.add_edge(START, "a")
    if conditional:
        graph.add_conditional_edges("a", router, ["b", END])
    else:
        graph.add_edge("a", "b")
    graph.add_edge("b", END)
    return graph


def build_two_node_graph() -> StateGraph:
    """别名：2 节点最小图（A1 判据使用）。"""
    return build_minimal_graph()


#: 注入项哨兵（**身份保留**由 `is` 断言）。
SENTINEL_CHECKPOINTER = object()


class _DummyCheckpointer:
    """B14F1 编译期校验用的**合法** 13 方法鸭子类型 saver。

    ⚠️ **2026-12-04 增量（spec FR-202 · research D-26）**：协议扩为十三法后，
    本桩同批补过渡 stub（`config_specs` 按上游缺省返回 `[]` · 其余四个 ``NotImplementedError`` 显式失败 · 2026-12-06 CI 修复）——否则
    ``compile()`` 的 ``isinstance`` 校验会拒绝本桩。
    ⚠️ **2026-12-07 B14F1 增量后记（IR-7）**：``MemorySaver`` 的十三法真实现
    **已交付**（本桩是「鸭子类型 dummy · 供 compile() 校验用」的夹具、**不是**
    ``MemorySaver`` ⇒ 桩本身合法、判据不变 · **MUST NOT** 改成真实现）。
    """

    def get_tuple(self, config: Any) -> Any:
        return None

    def list(self, config: Any, *args: Any, **kwargs: Any) -> Any:
        return iter(())

    def put(self, config: Any, *args: Any, **kwargs: Any) -> Any:
        return None

    def put_writes(self, config: Any, *args: Any, **kwargs: Any) -> Any:
        return None

    def delete_thread(self, thread_id: str) -> None:
        return None

    def delete_for_runs(self, run_ids: Any) -> None:
        raise NotImplementedError

    def copy_thread(self, source_thread_id: str, target_thread_id: str) -> None:
        raise NotImplementedError

    def get_next_version(self, *args: Any, **kwargs: Any) -> int:
        return 1

    # ── 2026-12-04 增量五法（过渡 stub · 显式失败）──────────────────────
    # ⚠️ 2026-12-06 CI 修复（research D-26 补记）：``config_specs`` 是 property，
    # CPython 3.11 的 runtime_checkable isinstance 会触发实例级 getter ⇒
    # 抛异常会炸掉 isinstance ⇒ 改为**上游缺省同款** ``return []``；
    # 其余四个普通方法维持显式失败。

    @property
    def config_specs(self) -> Any:
        return []

    def get(self, config: Any) -> Any:
        raise NotImplementedError

    def prune(self, thread_ids: Any, *, strategy: str = "keep_latest") -> Any:
        raise NotImplementedError

    def get_delta_channel_history(self, *, config: Any, channels: Any) -> Any:
        raise NotImplementedError

    def with_allowlist(self, extra_allowlist: Any) -> Any:
        raise NotImplementedError

    # ── 2026-12-18 B30F1 async 十法 stub（协议扩成员 · IC-1 接缝）──
    async def aget(self, config: Any) -> Any: return None
    async def aget_tuple(self, config: Any) -> Any: return None
    async def alist(self, config: Any = None, **kwargs: Any) -> Any:
        if False:
            yield None
    async def aput(self, config: Any, **kwargs: Any) -> Any: return config
    async def aput_writes(self, config: Any, **kwargs: Any) -> Any: return None
    async def adelete_thread(self, thread_id: str) -> None: return None
    async def adelete_for_runs(self, run_ids: Any) -> None: return None
    async def acopy_thread(self, s: str, t: str) -> None: return None
    async def aprune(self, thread_ids: Any, *, strategy: str = "keep_latest") -> None: return None
    async def aget_delta_channel_history(self, *, config: Any, channels: Any) -> Any: return {}


#: 满足 L1 ``Checkpointer`` 的**合法**注入项（B14F1 起编译期会校验）。
DUMMY_CHECKPOINTER = _DummyCheckpointer()
SENTINEL_STORE = object()
SENTINEL_CACHE = object()
SENTINEL_TRANSFORMERS = object()


@contextmanager
def capture_warnings() -> Iterator[list[warnings.WarningMessage]]:
    """捕获 ``warnings.warn``（**记录全部**，不改变条数）。"""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        yield caught


def _channel_signature(channel: Any) -> tuple[Any, ...]:
    return (
        type(channel).__name__,
        channel.key,
        repr(channel.value_type),
        getattr(channel, "reducer", None),
        getattr(channel, "guard", None),
    )


def normalized_summary(compiled: Any) -> dict[str, Any]:
    """产物的**结构等价**摘要（通道按类型 / reducer / key 比较，不比对象身份）。"""
    spec = compiled._spec
    return {
        "keys": tuple(sorted(vars(compiled))),
        "checkpointer": compiled.checkpointer,
        "store": compiled.store,
        "cache": compiled.cache,
        "debug": compiled.debug,
        "name": compiled.name,
        "transformers": compiled.transformers,
        "interrupt_before": compiled.interrupt_before_nodes,
        "interrupt_after": compiled.interrupt_after_nodes,
        "channels": tuple(
            (key, _channel_signature(channel)) for key, channel in spec.channels.items()
        ),
        "nodes": tuple(
            (name, tuple(node.subscribes), getattr(node.run, "__name__", ""))
            for name, node in spec.nodes.items()
        ),
        "edges": tuple((key, tuple(targets)) for key, targets in spec.edges.items()),
        "conditional_edges": tuple(
            (
                source,
                tuple(
                    (
                        item["branch"],
                        item["path_map"],
                        item["targets"],
                        item["route_channels"],
                        getattr(item["path"], "__name__", ""),
                    )
                    for item in items
                ),
            )
            for source, items in compiled._conditional_edges.items()
        ),
    }
