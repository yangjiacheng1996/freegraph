# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **store 运行期上下文** —— 属 **B31F1**（内部模块）。

本模块是 ``Runtime.store`` / ``get_store()`` 的**唯一运行期载体**（``contextvars``）。
L2 私有模块 ⇒ ``__all__`` 恒空 ⇒ 不进 ``freegraph.runtime.__all__``（F-7 冻结 ·
``get_stream_writer`` 先例：公开 API 住私有模块 · 门面 ``freegraph.graph`` 直接转出）。

**上游对位**（langgraph 1.2.11 · 2026-12-13 核实）：

* ``langgraph/config.py:32-123`` ``get_store()`` =
  ``get_config()[CONF][CONFIG_KEY_RUNTIME].store`` —— freegraph 无
  ``CONFIG_KEY_RUNTIME`` 载体 ⇒ 独立 contextvar = **同构对位**（原则 XII：
  既有同语义载体穷举后确认 —— ``RunConfig`` 不携带 store · ``bind_context``
  只载 context · 无第二候选）；
* 上下文外失败信号 = 上游 ``config.py:29`` ``RuntimeError`` 文案**逐字**
  （D-09 双跑终判）；
* 无 store 图内返回 ``None``（上游 ``runtime.py:115`` ``store: BaseStore | None``
  · **MUST NOT**「修正」为抛错）。

**三态语义**（C-3）：

| 场景 | 行为 |
|---|---|
| 运行上下文内 · 图有 store | 返回该实例（``is runtime.store`` 同一） |
| 运行上下文内 · 图无 store | 返回 ``None`` |
| runnable 上下文外 | ``RuntimeError``（文案上游同款） |

**跨线程可见性**由执行器的每任务 ``copy_context()`` 提供（上游
``langgraph/pregel/_executor.py:64`` / ``:71`` · ``_stream_context.py`` 同款机制）
⇒ 本模块只负责把当前值放进上下文，不负责线程传播。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

__all__: list[str] = []

#: 未绑定哨兵 —— 区分「未绑定（⇒ RuntimeError / None）」与「绑定 None（⇒ None）」
_UNSET = object()

_STORE: ContextVar[Any] = ContextVar("freegraph_run_store", default=_UNSET)


@contextmanager
def bind_store(store: Any) -> Iterator[None]:
    """把 ``store`` 绑定到当前运行；退出时用 token **复原**（含异常路径）。

    L3 运行入口（``CompiledGraph.invoke`` / ``_stream_main_loop``）调用；
    与 ``bind_run_ids`` / ``bind_context`` 同层同形态（token 复原纪律）。
    """
    token = _STORE.set(store)
    try:
        yield
    finally:
        _STORE.reset(token)


def get_store() -> Any:
    """**公开 API**（门面 ``freegraph.graph`` 转出 · Q4 追认）—— 节点内取 store。

    三态（C-3）：实例 / ``None`` / ``RuntimeError``（文案上游 ``config.py:29``
    逐字 · D-09 双跑终判）。
    """
    value = _STORE.get()
    if value is _UNSET:
        raise RuntimeError("Called get_config outside of a runnable context")
    return value


def _get_store_or_none() -> Any:
    """**内部读**（``_wrap_node_action`` 的 ``Runtime.store`` 注入用）。

    未绑定 ⇒ ``None``（不抛 —— 直调节点 action 的既有单测零破坏 ·
    上游 ``Runtime.store`` 允许 ``None`` 同款）。
    """
    value = _STORE.get()
    return None if value is _UNSET else value
