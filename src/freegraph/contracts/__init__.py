# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""freegraph 的**唯一数据与类型契约层**。

公开符号面**恰为 49 个**（见 ``contracts/public-api.md`` §0 · ⚠️ 2026-12-13 B31F1
增量 38 → 49 · 其间 2026-12-12 B29F1 增量 31 → 38 · 2026-12-11 B16F1 增量 30 → 31 ——
**只增不改** · 拆分而不删）——
⚠️ **2026-12-13 B31F1 增量**：新增 Store 载体 **11** 个 —— ``Item`` / ``SearchItem`` /
``GetOp`` / ``SearchOp`` / ``PutOp`` / ``ListNamespacesOp`` / ``MatchCondition`` /
``Op`` / ``Result`` / ``IndexConfig``（``store.py`` · 上游 ``langgraph/store/base`` 对位 ·
C20 数据面 · B2F1 FR-203 预授权的 ``batch`` ops 表示细化）+ ``InvalidNamespaceError``
（``errors.py`` · 上游 ``store/base/__init__.py:540`` 对位 · **继承族逐字 ``ValueError``** ·
**不进** ``FreegraphError`` 家族）⇒ **38 → 49**。门面 ``freegraph.graph`` **不转出**
⇒ 门面 11（仅 +``get_store`` · B31F1 Q4 追认）· ``_NotProvided`` **私有**（不进本包
``__all__`` · ``_cache_key.py`` 先例）· spec：``specs/b31f1-store/``。
⚠️ **2026-11-12 上游对齐 P3**：新增 ``Interrupt`` 与 ``PregelTask``（**上游同款** ·
上游 ``langgraph/types.py:575-620`` / ``:637-646``）⇒ **C17** 的 ``.value`` / ``.id``
终于有了**类型载体** ⇒ 快照的 ``tasks`` / ``interrupts`` 元素类型也随之上游化。
⚠️ **2026-12-03 载体对齐**：新增 ``TimeoutPolicy``（``Send.timeout`` 的类型载体）⇒
**22 → 23**。不多、不少；本层导出 ``Send``（**B11F1**），
仍**不导出** ``interrupt``（其运行期语义归 **B10F1** · 由门面转出）。
⚠️ **2026-12-06 B2F2 增量**：新增 ``Message`` / ``MessagesState`` / ``RemoveMessage`` /
``REMOVE_ALL_MESSAGES``（**23 → 27** · 上游 ``langgraph/graph/message.py`` 同款 ·
R2 裁决：``add_messages`` 与本层同模块定义但**公开出口仅门面**、**不进**本包
``__all__`` ⇒ G7 清单保持 27 · 详见 ``contracts/message.py`` docstring 与
``harness/verification/B2F2/manual-verification.md`` §7.2）。
⚠️ **2026-12-09 B7F3 增量**：新增 ``Runtime`` / ``ExecutionInfo``（节点签名注入 ·
上游 ``langgraph.runtime`` 同款 · **27 → 29** · 裁定 20 ① · DD-13 钉死 · **只增不改** ·
门面 ``freegraph.graph`` **不转出** ⇒ 门面 10 不变 · 追认并入 B7F3 增量轮追认包）。
⚠️ **2026-12-10 B8F2 增量**：新增 ``GraphRunStream``（``stream_events(version="v3")``
的返回投影 · 上游 ``langgraph.stream.run_stream`` 同款命名 · **29 → 30** · 裁定 14 ·
T-8 · **只增不改** · 门面 ``freegraph.graph`` **不转出** ⇒ 门面 10 不变 ·
beta 警告类型 ``GraphRunStreamBetaWarning`` **私有**（不进本包 ``__all__``）·
追认并入 B8F2 增量轮追认包 · 详见 ``contracts/run_stream.py`` docstring）。
⚠️ **2026-12-12 B29F1 增量**：新增节点策略载体 **7** 个 —— ``RetryPolicy`` /
``default_retry_on`` / ``CachePolicy`` / ``TracePolicy`` / ``omit_payload`` /
``NodeError``（``types.py`` · 上游 ``langgraph.types`` 对位）+ ``NodeTimeoutError``
（``errors.py`` · 上游 ``langgraph.errors`` 对位 · **不继承内置 ``TimeoutError``**
怪癖照抄）⇒ **31 → 38**。门面 ``freegraph.graph`` **不转出** ⇒ 门面 10 不变
（B7F3 / B8F2 / B16F1 先例链）· ``DeprecatedNodeKwargWarning`` **私有**（不进本包
``__all__`` · ``GraphRunStreamBetaWarning`` 先例）· ``default_cache_key`` 住私有
模块 ``_cache_key.py``（不进 ``__all__`` · 上游 ``_internal`` 面对位）·
spec：``specs/b29f1-node-policies/``。

本包**零** freegraph 内部 import、**零**第三方 import（仅标准库），
导入它不会连带加载任何内部层模块。
"""

from .errors import (
    FreegraphError,
    GraphInterrupt,
    GraphRecursionError,
    InvalidNamespaceError,
    InvalidUpdateError,
    NodeCancelledError,
    NodeTimeoutError,
    ParentCommand,
)
from .graph import Edge, Graph, Node
from .message import REMOVE_ALL_MESSAGES, Message, MessagesState, RemoveMessage
from .protocols import Checkpointer, CompiledGraph, NodeFunc, Store, TraceSink
from .run_stream import AsyncGraphRunStream, GraphRunStream
from .runtime import ExecutionInfo, Runtime
from .store import (
    GetOp,
    IndexConfig,
    Item,
    ListNamespacesOp,
    MatchCondition,
    Op,
    PutOp,
    Result,
    SearchItem,
    SearchOp,
)
from .trace import Span, TraceQuery
from .types import (
    CachePolicy,
    Command,
    Interrupt,
    NodeError,
    RetryPolicy,
    Send,
    PregelTask,
    RunConfig,
    StateDict,
    StateSnapshot,
    StateUpdate,
    StreamWriter,
    TimeoutPolicy,
    TracePolicy,
    default_retry_on,
    omit_payload,
)

__all__ = [
    "StateDict",
    "Command",
    "StateSnapshot",
    "RunConfig",
    "StreamWriter",
    "TimeoutPolicy",
    "Send",
    "Interrupt",
    "PregelTask",
    "FreegraphError",
    "InvalidUpdateError",
    "GraphRecursionError",
    "GraphInterrupt",
    "NodeFunc",
    "Checkpointer",
    "TraceSink",
    "Store",
    "CompiledGraph",
    "Graph",
    "Node",
    "Edge",
    "Span",
    "TraceQuery",
    # ── B2F2 增量（2026-12-06 · G7 清单 23 → 27 · R2）──
    "Message",
    "MessagesState",
    "RemoveMessage",
    "REMOVE_ALL_MESSAGES",
    # ── B7F3 增量（2026-12-09 · G7 清单 27 → 29 · 裁定 20 ① · DD-13）──
    "Runtime",
    "ExecutionInfo",
    # ── B8F2 增量（2026-12-10 · G7 清单 29 → 30 · 裁定 14 · T-8 · stream_events v3 投影）──
    "GraphRunStream",
    # ── B30F1 增量（2026-12-18 · G7 清单 50 → 52 · async 全套 · 上游同名对位）──
    "AsyncGraphRunStream",
    "NodeCancelledError",
    # ── B16F1 增量（2026-12-11 · G7 清单 30 → 31 · Q2=A · T-1 · bulk_update_state 载体）──
    "StateUpdate",
    # ── B29F1 增量（2026-12-12 · G7 清单 31 → 38 · 节点策略载体 · 上游 types/errors 对位）──
    "RetryPolicy",
    "default_retry_on",
    "CachePolicy",
    "TracePolicy",
    "omit_payload",
    "NodeError",
    "NodeTimeoutError",
    # ── B31F1 增量（2026-12-13 · G7 清单 38 → 49 · Store 载体 · 上游 store/base 对位）──
    "Item",
    "SearchItem",
    "GetOp",
    "SearchOp",
    "PutOp",
    "ListNamespacesOp",
    "MatchCondition",
    "Op",
    "Result",
    "IndexConfig",
    "InvalidNamespaceError",
    # ── B27F1 增量（2026-12-15 · G7 清单 49 → 50 · PARENT 载体 · 上游 errors.py:129 对位 ·
    #    结构 DIFF ② 登记：⊂ FreegraphError（无 GraphBubbleUp 家族）· 追认逐条列明）──
    "ParentCommand",
]
