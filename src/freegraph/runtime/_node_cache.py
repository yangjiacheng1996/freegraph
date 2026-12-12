# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **节点缓存缺省后端**（B29F1 · 私有模块 · 不进 ``runtime.__all__``）。

上游对位（research R-4 · 候选 ② 裁决 A）：

* :class:`_InProcessNodeCache` —— 上游 ``langgraph/cache/memory/__init__.py``
  ``InMemoryCache`` **可观测面逐条照抄**：``threading.RLock`` 线程安全 /
  ``get`` 惰性过期**即删** / ``set`` ttl ⇒ expiry = now + ttl · ``None`` ⇒ 永不过期 /
  ``clear(namespaces)``；
* :func:`make_cache_key` —— 上游 ``_algo.py:668-685`` 键派生两级对位：
  ``key_func(input)`` → 摘要 → 命名空间。⚠️ **零依赖替代**：上游摘要 =
  ``xxh3_128_hexdigest`` ⇒ 本版 = **blake2b-128**（``digest_size=16`` ⇒ 32 位十六进制 ·
  同形态 · B1F1 ``Interrupt.id`` 先例口径）；命名空间 = ``("__freegraph_cache_writes__",
  节点名)``（上游 ``(CACHE_NS_WRITES, identifier(proc) or "__dynamic__", name)`` 映射 ·
  节点名唯一 ⇒ identifier 面由节点名承载 · 登记）；
* **值 = 归一结果三元组**（``{"writes", "gotos", "fanout"}`` · 上游缓存 task writes 面 ·
  freegraph 归一分离 gotos/fanout ⇒ 缓存三元组保持「命中 = 重放完整 outcome」等价 ·
  结构映射登记）· **引用存储无 serde**（上游 InMemoryCache 经 serde 序列化 ·
  进程内面无序列化 —— 序列化面归 B7F2 持久化后端 · KR-5 登记）。

**seam 注入面**（research R-10 同款纪律）：模块级 :data:`_now`（调用时解析 ·
monkeypatch 可替换 · 缺省 = ``time.time`` · 生产语义零变化）。

**依赖纪律**：只用标准库（``hashlib`` / ``threading`` / ``time``）+ L1 契约。
"""

from __future__ import annotations

import hashlib
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from freegraph.contracts.types import CachePolicy

__all__: list[str] = []

#: 命名空间 / 完整键类型别名（上游 ``langgraph/cache/base`` 同款形状）。
Namespace = tuple[str, ...]
FullKey = tuple[Namespace, str]

#: 缺省后端命名空间前缀（上游 ``CACHE_NS_WRITES`` 对位 · 字面登记）。
_CACHE_NS_ROOT = "__freegraph_cache_writes__"

#: 时钟 seam（调用时解析 · 测试可注入 · 生产 = ``time.time`` · R-10 纪律）。
_now: Callable[[], float] = time.time


class _InProcessNodeCache:
    """**进程内缓存后端** —— 上游 ``InMemoryCache`` 可观测面照抄（B29F1 · T030）。

    * ``get(keys)`` —— 命中返回值 dict；**过期条目即删**（惰性 · 上游同款）；
    * ``set(pairs)`` —— ``{(ns, key): (value, ttl)}`` · ``ttl=None`` ⇒ 永不过期；
    * ``clear(namespaces)`` —— ``None`` ⇒ 全清；否则逐命名空间清；
    * 线程安全 = ``threading.RLock``（上游同款）。

    ⚠️ 值为**引用存储**（无 serde · KR-5 登记 · 序列化面归 B7F2）。
    """

    def __init__(self) -> None:
        self._cache: dict[Namespace, dict[str, tuple[Any, float | None]]] = {}
        self._lock = threading.RLock()

    def get(self, keys: Sequence[FullKey]) -> dict[FullKey, Any]:
        """命中返回值 dict（过期 ⇒ 即删 + 不返回 · 上游 ``InMemoryCache.get`` 同款）。"""
        with self._lock:
            if not keys:
                return {}
            now = _now()
            values: dict[FullKey, Any] = {}
            for ns_tuple, key in keys:
                ns = Namespace(ns_tuple)
                if ns in self._cache and key in self._cache[ns]:
                    value, expiry = self._cache[ns][key]
                    if expiry is None or now < expiry:
                        values[(ns, key)] = value
                    else:
                        del self._cache[ns][key]
            return values

    def set(self, pairs: Mapping[FullKey, tuple[Any, int | None]]) -> None:
        """写入 ``(value, ttl)`` 条目（上游 ``InMemoryCache.set`` 同款）。"""
        with self._lock:
            now = _now()
            for (ns, key), (value, ttl) in pairs.items():
                if ttl is not None:
                    expiry: float | None = now + ttl
                else:
                    expiry = None
                if ns not in self._cache:
                    self._cache[ns] = {}
                self._cache[ns][key] = (value, expiry)

    def clear(self, namespaces: Sequence[Namespace] | None = None) -> None:
        """清缓存（``None`` ⇒ 全清 · 上游同款）。"""
        with self._lock:
            if namespaces is None:
                self._cache.clear()
            else:
                for ns in namespaces:
                    self._cache.pop(ns, None)


def make_cache_key(
    cache_policy: CachePolicy, node_name: str, node_input: Any
) -> FullKey:
    """**缓存键两级派生** —— 上游 ``_algo.py:668-685`` 对位（B29F1 · T030）。

    ① ``args_key = cache_policy.key_func(node_input)``（缺省
    :func:`~freegraph.contracts._cache_key.default_cache_key` · pickle protocol 5 ·
    键序面怪癖照抄 —— positional dict 序敏感 · contracts I-12 登记）；
    ② 摘要 = **blake2b-128** hex（32 位 · 上游 ``xxh3_128_hexdigest`` 同形态替代 ·
    零依赖 · B1F1 先例）；命名空间 = ``(_CACHE_NS_ROOT, 节点名)``。
    """
    args_key = cache_policy.key_func(node_input)
    raw = args_key.encode() if isinstance(args_key, str) else args_key
    digest = hashlib.blake2b(raw, digest_size=16).hexdigest()
    return ((_CACHE_NS_ROOT, node_name), digest)
