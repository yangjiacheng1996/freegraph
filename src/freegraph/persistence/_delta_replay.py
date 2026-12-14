# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L4 持久化层 · **DeltaChannel 回放原语** —— 属 **B14F1 增量 2026-12-07**
（裁定 16 ③ · FR-114 · contracts §13.9 ③）。

**职责**：把「祖先写入**旧→新一次** ``reducer`` 调用 + ``Overwrite`` 作重置点
（只回放到其后的写入）」落成 **L4 纯数据实现**——同构上游
``channels/delta.py:139-157`` 的 ``DeltaChannel.replay_writes``。

**层边界**（G25 · K-13）：**MUST NOT** import L2 —— ``reducer`` 由**调用方以
参数传入**；只 import L1 + 标准库。``Overwrite`` 的识别**不**依赖 L2 的
:mod:`freegraph.runtime.overwrite`（层注册表禁止 L4 → L2），而是**逐字镜像**
其三形态识别（``runtime/overwrite.py:78-99`` · 上游 ``channels/binop.py:31-51``）：

* **形态 ①** dataclass 实例 —— **鸭子类型**判定（``dataclasses.is_dataclass``
  + ``type == "__overwrite__"`` + 有 ``value`` 字段）；
* **形态 ②** 单键 dict ``{"__overwrite__": value}``（纯数据 · 字面量同款）；
* **形态 ③** JSON 剥型 dict ``{"value": …, "type": "__overwrite__"}``。

**公开面纪律**（FR-118 · SC-112）：本模块的符号**不进任何 ``__all__``**
（``persistence.__all__`` 仍为 3 符号）。

**跨层缺口登记**（spec I-1 / L-1 · FR-115 · T109）：

* ④ **写侧时机**（``snapshot_frequency`` / ``DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT``
  双触发 · 上游 ``pregel/_checkpoint.py:50-79`` · blob 写入点 ``:201``）⇒
  ~~owner = **B7F1 余量 / B27F1**~~ owner = **B27F1**（⚠️ 2026-12-15 收敛 ·
  Q6 裁定 2026-12-14 · F5 · **已交付**：双触发常量源码内置（零 env）+ blob
  写位 + 计数器账本 · spec b27f1-subgraph T042–T045）；
* ⑤ **通道识别 blob**（``DeltaChannel.from_checkpoint`` 识别 ``_DeltaSnapshot`` ·
  上游 ``channels/delta.py:133-134``）⇒ owner = **B5F1 补做**。
  本模块只交付 ①读侧（``MemorySaver.get_delta_channel_history``）②blob 载体
  （``freegraph.contracts._delta._DeltaSnapshot``）③本回放原语。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import copy
from dataclasses import is_dataclass
from typing import Any, Callable, Sequence

# 哨兵键字面量（与 L2 ``runtime/overwrite.py:50`` 的
# ``sys.intern("__overwrite__")`` 同款 · 上游 ``_internal/_constants.py:95``）——
# L4 MUST NOT import L2 ⇒ 以**字面量**镜像（纯数据比较 · 语义等价）。
_OVERWRITE = "__overwrite__"


def _get_overwrite(value: Any) -> tuple[bool, Any]:
    """识别 ``Overwrite`` 的**三形态**（上游 ``channels/binop.py:31-51`` 逐字）。

    返回 ``(is_overwrite, overwrite_value)``。⚠️ 形态 ① 在上游是
    ``isinstance(value, Overwrite)``；L4 禁止 import L2 ⇒ 以
    ``is_dataclass`` + 判别字段**鸭子类型**等价判定（见模块 docstring）。
    """
    if isinstance(value, dict):
        if len(value) == 1 and _OVERWRITE in value:
            return True, value[_OVERWRITE]
        if value.get("type") == _OVERWRITE and "value" in value:
            return True, value["value"]
    elif is_dataclass(value):
        if getattr(value, "type", None) == _OVERWRITE and hasattr(value, "value"):
            return True, value.value
    return False, None


def _replay_writes(
    writes: Sequence[tuple[str, str, Any]],
    reducer: Callable[[Any, list[Any]], Any],
    *,
    base: Any,
    empty: Callable[[], Any],
) -> Any:
    """祖先写入**旧→新一次** ``reducer`` 调用 + ``Overwrite`` 作重置点。

    同构上游 ``channels/delta.py:139-157`` 的 ``replay_writes``：

    * ``writes`` —— ``(task_id, channel, value)`` 三元组序列 · **旧→新**；
    * 若任一写入是 ``Overwrite``，序列中**最后一条**作重置点：其值成为新基值，
      **只有其后的写入**参与 ``reducer`` 调用（批式不变性：
      ``_replay_writes(ws, reducer, base=b, empty=e)`` == 逐条归约的结果）；
    * ``Overwrite`` 值为 ``None`` ⇒ 以 ``empty()`` 作新基值（上游 ``self.typ()``
      的纯数据对位 —— 工厂形态 ⇒ 每次重置得到**全新**空值，无共享）；
    * 空 ``writes`` ⇒ **原样返回** ``base``（不触 reducer）。

    **纯数据**：``reducer`` / ``base`` / ``empty`` 全部由调用方传入 ⇒
    本函数零 L2 依赖（G25）。
    """
    values = [v for _, _, v in writes]
    if not values:
        return base
    current = base
    start = 0
    for i, v in enumerate(values):
        is_ow, ow_value = _get_overwrite(v)
        if is_ow:
            current = copy.copy(ow_value) if ow_value is not None else empty()
            start = i + 1
    remaining = values[start:]
    return reducer(current, remaining) if remaining else current
