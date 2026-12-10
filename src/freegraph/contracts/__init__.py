# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""freegraph 的**唯一数据与类型契约层**。

公开符号面**恰为 30 个**（见 ``contracts/public-api.md`` §0 · ⚠️ 2026-12-10 B8F2
增量 29 → 30）——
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

本包**零** freegraph 内部 import、**零**第三方 import（仅标准库），
导入它不会连带加载任何内部层模块。
"""

from .errors import FreegraphError, GraphInterrupt, GraphRecursionError, InvalidUpdateError
from .graph import Edge, Graph, Node
from .message import REMOVE_ALL_MESSAGES, Message, MessagesState, RemoveMessage
from .protocols import Checkpointer, CompiledGraph, NodeFunc, Store, TraceSink
from .run_stream import GraphRunStream
from .runtime import ExecutionInfo, Runtime
from .trace import Span, TraceQuery
from .types import (
    Command,
    Interrupt,
    Send,
    PregelTask,
    RunConfig,
    StateDict,
    StateSnapshot,
    StateUpdate,
    StreamWriter,
    TimeoutPolicy,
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
    # ── B16F1 增量（2026-12-11 · G7 清单 30 → 31 · Q2=A · T-1 · bulk_update_state 载体）──
    "StateUpdate",
]
