# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **``Overwrite`` 哨兵与其识别** —— 属 **B5F1 增量 2026-12-06**
（通道面扩容 · W1 · FR-105 ①②）。

**为什么是独立小模块**（plan I-4 · research D-21）：``channel.py`` 的
``BinaryOperatorAggregate.update``（binop 覆盖分支 · W2）与
``optional_channels.py`` 的 ``DeltaChannel.update``（delta 覆盖分支）**都**要用
识别函数 ⇒ 内聚到独立叶子模块是**唯一无循环依赖**的落位（上游把哨兵放
``langgraph/types.py`` · 识别函数放 ``channels/binop.py`` —— freegraph 合一模块 ·
单一职责）。

**判据权威**：``specs/b5f1-channels/data-model.md`` §7.8。

**上游对照**（``langgraph 1.2.11`` · 2026-12-06 实测重核实）：

* ``Overwrite`` dataclass：**两字段** = ``value: Any``（``types.py:1016``）+
  ``type`` 判别字段（缺省 ``"__overwrite__"`` · ``:1019`` —— dataclass 被 JSON
  序列化剥型后仍可被识别 = 形态 ③ 的来源）· ``@dataclass(slots=True)``
  （``:977``）；
* 哨兵键 ``OVERWRITE = sys.intern("__overwrite__")``
  （``langgraph/_internal/_constants.py:95`` 同款）；
* ``_get_overwrite`` **三形态**识别逐字（``channels/binop.py:31-51``）：
  ① dataclass 实例（:44）② 单键 dict ``{"__overwrite__": value}``（:46-48）
  ③ JSON 剥型 dict ``{"value": …, "type": "__overwrite__"}``（:49-50）。

**落位 DIFF 登记**（FR-105 ① · analyze 轮 C2 同批）：上游把 ``Overwrite`` 放
**公开** ``langgraph.types``；freegraph 放 **L2**（``freegraph.runtime`` 导出 ·
增量 Q3 = A「公开面零变更」一致）⇒ 语义逐字 · 落位收窄（若将来需公开面 ⇒
另行追认）。

**依赖纪律**（FR-107）：只标准库（``sys`` / ``dataclasses`` / ``typing``）·
**零** freegraph 内部 import（叶子模块）· MUST NOT import 任何第三方。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Any, Literal

__all__ = [
    "OVERWRITE",
    "Overwrite",
]

#: 哨兵键（上游 ``langgraph/_internal/_constants.py:95`` ``sys.intern`` 同款）。
OVERWRITE = sys.intern("__overwrite__")


@dataclass(slots=True)
class Overwrite:
    """**旁路归约器**、把包装值**直接写入**通道的哨兵（B5F1 增量 · FR-105）。

    **上游逐字**（``langgraph/types.py:977-978,1016,1019`` · ``langgraph
    1.2.11`` · 2026-12-06 实测重核实）：**两字段** ——

    * ``value`` —— 要直接写入通道的值（**旁路**任何归约器）；
    * ``type`` —— 判别字段（缺省 ``"__overwrite__"``）：让 dataclass 被
      JSON 序列化剥型后仍可被识别（= :mod:`freegraph.runtime.overwrite`
      三形态中的形态 ③）。

    同一 super-step 内对同一通道收到**多个** ``Overwrite`` ⇒ 显式失败
    （上游 ``InvalidUpdateError`` · freegraph 对位
    :class:`freegraph.runtime.errors.InvalidUpdateValueError` ·
    ``binop.py:132-138`` 同款）。
    """

    value: Any
    """要直接写入通道的值（旁路任何归约器）。"""

    type: Literal["__overwrite__"] = "__overwrite__"
    """判别字段（JSON 剥型后仍可识别 · 上游 ``types.py:1019`` 同款）。"""


def _get_overwrite(value: Any) -> tuple[bool, Any]:
    """识别 ``Overwrite`` 的**三形态**（上游 ``binop.py:31-51`` **逐字**）。

    返回 ``(is_overwrite, overwrite_value)``：

    * **形态 ①** dataclass 实例（``isinstance`` · 上游 :44）；
    * **形态 ②** 单键 dict ``{"__overwrite__": value}``（上游 :46-48）；
    * **形态 ③** JSON 剥型 dict ``{"value": …, "type": "__overwrite__"}``
      （上游 :49-50 —— dataclass 自身被序列化的结果）；
    * 其余 ⇒ ``(False, None)``。

    ⚠️ 三形态**全部**逐字实现（research D-22）：形态 ②③ 是上游的**成功路径**
    ⇒ 只实现形态 ① 会与上游分叉（判词 DIFF 而非 STRICTER）。
    """
    if isinstance(value, Overwrite):
        return True, value.value
    if isinstance(value, dict):
        if len(value) == 1 and OVERWRITE in value:
            return True, value[OVERWRITE]
        if value.get("type") == OVERWRITE and "value" in value:
            return True, value["value"]
    return False, None
