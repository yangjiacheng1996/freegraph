# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **运行现场上下文**（``_EXECUTION_INFO``）—— 属 **B7F3 增量**（内部模块）。

本模块是 ``ExecutionInfo``（节点签名注入 ``Runtime`` 的 ``execution_info`` 字段）在
运行期的**唯一载体**——与 :mod:`freegraph.runtime._context`（``bind_context`` 同款模式：
绑定 / ``finally`` token 复原）与 :mod:`freegraph.runtime._stream_context`（每任务
``bind_current_task``）**同款分层**（DD-14）：

* 绑定时机 = superstep **任务执行现场**（``superstep.py`` 的 ``_run_round._inner``——
  全部节点执行都经该闭包 ⇒ 挂起 / 恢复的重跑轮自动经**同一注入点** · FR-109）；
* 读取时机 = ``_stategraph.py`` 的 ``_wrap_node_action`` wrapper 在**调用时**惰性构造
  ``Runtime``（仅声明 ``runtime`` 参数的节点 ⇒ 未声明节点**零开销 · 零路径改动**）；
* 字段载体映射 = research **DD-16**（``checkpoint_id`` / ``task_id`` / ``thread_id``
  真实填充 · ``checkpoint_ns`` 常量 ``""`` · ``run_id`` 恒 ``None``（L-2 → B16F1）·
  ``node_attempt`` 常量 ``1`` / ``node_first_attempt_time`` 恒 ``None``（L-3））。

**关键边界**：

* 本模块私有 ⇒ ``__all__`` 恒空 ⇒ **不进** ``freegraph.runtime.__all__``（计数 32 不变 ·
  T058 analyse 轮订正）；
* **C4 红线**（FR-110）：本模块**不触碰**节点入参构造点（``with_context`` /
  ``read_channels``）——注入是**加性 kwarg**，不改既有入参构造；
* **MUST NOT** 另立第二套运行现场载体（原则 XII · 与 ``_stream_context`` 的
  ``copy_context()`` 每任务传播机制共用 ⇒ 跨线程可见性由执行器提供）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

from freegraph.contracts.runtime import ExecutionInfo
from freegraph.contracts.types import NodeError

__all__: list[str] = []

#: 当前任务的运行现场信息（缺省 ``None`` ⇒ 未绑定 / 非任务执行路径）。
_EXECUTION_INFO: ContextVar[ExecutionInfo | None] = ContextVar(
    "freegraph_execution_info", default=None
)

#: B29F1 · T023：错误处理任务的**失败上下文**（上游 ``CONFIG_KEY_NODE_ERROR``
#: ``langgraph/pregel/_algo.py:1236-1238`` 对位 · `_EXECUTION_INFO` 同款 token
#: 纪律）。缺省 ``None`` ⇒ 未绑定 / 非 handler 路径。
_NODE_ERROR: ContextVar[NodeError | None] = ContextVar(
    "freegraph_node_error", default=None
)


@contextmanager
def bind_execution_info(info: ExecutionInfo | None) -> Iterator[None]:
    """把当前任务的运行现场信息绑定到上下文；退出时用 token **复原**（含异常路径）。"""
    token = _EXECUTION_INFO.set(info)
    try:
        yield
    finally:
        _EXECUTION_INFO.reset(token)


def get_execution_info() -> ExecutionInfo | None:
    """返回当前任务的运行现场信息（未绑定 ⇒ ``None``）。"""
    return _EXECUTION_INFO.get()


@contextmanager
def bind_node_error(info: NodeError | None) -> Iterator[None]:
    """绑定错误处理任务的失败上下文（B29F1 · T023 · 退出时 token **复原**）。"""
    token = _NODE_ERROR.set(info)
    try:
        yield
    finally:
        _NODE_ERROR.reset(token)


def get_node_error() -> NodeError | None:
    """返回当前绑定的失败上下文（未绑定 ⇒ ``None`` · B29F1 · T023）。"""
    return _NODE_ERROR.get()


def set_execution_info(info: ExecutionInfo | None) -> None:
    """**裸置**（不取 token 不复原）—— B29F1 T019 重试逐尝试重绑专用。

    ⚠️ 语义：覆写当前值；复原由外层 :func:`bind_execution_info` CM 的 token
    负责（contextvars 语义：``reset(old_token)`` 复原旧值 · 不受其间裸置影响）。
    """
    _EXECUTION_INFO.set(info)


#: **B30F1 · IC-2 裁决 A**：超时进度信号（heartbeat）私有 contextvar。
#: 计时尝试期间由 ``_arun_with_timeout`` 以 ``bind_heartbeat(scope.touch)`` 绑定；
#: 尝试外未绑定 ⇒ ``get_heartbeat()`` 返回模块私有 no-op（上游 ``runtime.py:110`` 同款）。
_HEARTBEAT: ContextVar[Any] = ContextVar("freegraph_heartbeat", default=None)


def _no_op_heartbeat() -> None:
    """缺省 no-op 心跳（计时尝试外调用安全）。"""


@contextmanager
def bind_heartbeat(fn: Any) -> Iterator[None]:
    """计时尝试期间绑定心跳回调；退出时用 token **复原**（含取消路径）。"""
    token = _HEARTBEAT.set(fn)
    try:
        yield
    finally:
        _HEARTBEAT.reset(token)


def get_heartbeat() -> Any:
    """返回当前绑定的心跳回调（未绑定 ⇒ 模块私有 no-op）。"""
    bound = _HEARTBEAT.get()
    return bound if bound is not None else _no_op_heartbeat
