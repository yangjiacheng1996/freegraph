# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""freegraph 契约层 · **缺省缓存键派生**（B29F1 · 私有模块）。

⚠️ **本模块私有**（不进 ``freegraph.contracts.__all__`` · G7 清单计数不含本模块符号）
—— 上游对应物即内部面 ``langgraph/_internal/_cache.py``：仅作为
``CachePolicy.key_func`` 的缺省值被引用（上游文档面不展示用户 import）。

* :func:`default_cache_key` —— 上游**逐字对位**
  （``langgraph/_internal/_cache.py:26-31``）：
  ``pickle.dumps((_freeze(args), _freeze(kwargs)), protocol=5, fix_imports=False)``；
* :func:`_freeze` —— 上游**逐字对位**（``:7-24``）：深度 10 / Mapping
  **排序键**（``{"a":1,"b":2} == {"b":2,"a":1}``）/ Sequence 化元组 /
  ``tobytes`` 面（numpy / pandas 等）/ 已 Hashable 直返。

**依赖纪律**：只用标准库（``pickle``）⇒ 零第三方依赖（宪法原则 II / 零依赖红线）。
"""

from __future__ import annotations

from collections.abc import Hashable, Mapping, Sequence
from typing import Any


def _freeze(obj: Any, depth: int = 10) -> Hashable:
    """把任意对象冻结为可哈希形态（上游 ``_internal/_cache.py:7-24`` 逐字）。"""
    if isinstance(obj, Hashable) or depth <= 0:
        # already hashable, no need to freeze
        return obj
    elif isinstance(obj, Mapping):
        # sort keys so {"a":1,"b":2} == {"b":2,"a":1}
        return tuple(sorted((k, _freeze(v, depth - 1)) for k, v in obj.items()))
    elif isinstance(obj, Sequence):
        return tuple(_freeze(x, depth - 1) for x in obj)
    # numpy / pandas etc. can provide their own .tobytes()
    elif hasattr(obj, "tobytes"):
        return (
            type(obj).__name__,
            obj.tobytes(),
            obj.shape if hasattr(obj, "shape") else None,
        )
    return obj  # strings, ints, dataclasses with frozen=True, etc.


def default_cache_key(*args: Any, **kwargs: Any) -> str | bytes:
    """缺省缓存键函数 —— 由参数与关键字参数派生可哈希键（上游逐字对位）。"""
    import pickle

    # protocol 5 strikes a good balance between speed and size
    return pickle.dumps((_freeze(args), _freeze(kwargs)), protocol=5, fix_imports=False)
