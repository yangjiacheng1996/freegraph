# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L1 契约层 · **DeltaChannel 快照 blob 载体** —— 属 **B14F1 增量 2026-12-07**。

**职责**（裁定 16 ② · FR-113 · data-model EM-14 / EM-15）：

* :class:`_DeltaSnapshot` —— DeltaChannel 的快照 blob 载体：**单字段冻结数据类**
  （字段 ``value``）· **纯数据**（可 JSON 序列化 · C19 ③）；
* :class:`DeltaChannelHistory` —— ``get_delta_channel_history`` 的每通道返回条目
  （契约文档类型 · TypedDict 语义 · 上游 Beta · ``checkpoint/base/__init__.py:150-182``）。

**为什么住 L1**（research D-23）：L3 / L4 均只依赖 L1（层注册表）⇒ 本模块是
**唯一合规落点**；上游同位物 ``_DeltaSnapshot`` 亦住在 checkpoint 层的
``langgraph/checkpoint/serde/types.py``（``channels/delta.py:9`` 硬 import）⇒
**同层同位**。freegraph **不抄**该模块（零依赖红线 · 原则 XI「不抄依赖」）⇒
自写单字段类。

**写入方 / 读取方**（均不在本模块 · spec I-1 / FR-115）：

* 写入 = **L3**（上游对应 ``pregel/_checkpoint.py:201`` 的
  ``values[k] = _DeltaSnapshot(ch.get())``）⇒ ~~owner = **B7F1 余量 / B27F1**~~
  owner = **B27F1**（⚠️ 2026-12-15 收敛 · Q6 裁定 2026-12-14 · 双归属统一 ·
  F5 · 措辞独立于交付状态；落点重读 = L2 ``SchedulerState`` 账本 + 双触发
  谓词 · spec b27f1-subgraph）；
* 读取 = ``DeltaChannel.from_checkpoint``（上游 ``channels/delta.py:133-134``
  识别 ``_DeltaSnapshot(v)`` ⇒ 取 ``.value``）⇒ owner = **B5F1 补做**。

**命名纪律**：两个符号均为**下划线前缀语义的契约内部类型**——
``_DeltaSnapshot`` MUST NOT 进任何 ``__all__``（``contracts.__all__`` 符号数
**27 不变** · SC-109）；``DeltaChannelHistory`` 同理（data-model EM-15「不进公开面」）。

**Beta 纪律**（DR-7 · FR-116）：上游对 ``_DeltaSnapshot`` / ``DeltaChannelHistory``
的交互面全部标注 **Beta** ⇒ 换上游版本 MUST 重新核实全部锚点；已冻结的载荷形状
（``DeltaChannel.checkpoint()`` 恒 ``_MISSING`` · B5F1 契约 §8.7）照旧冻结。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, NotRequired, TypedDict

# ⚠️ 本模块**不设** ``__all__`` 导出：两个类型都不进任何公开面（SC-109 ·
# ``contracts.__all__`` 符号数 27 不变）。


@dataclass(frozen=True)
class _DeltaSnapshot:
    """DeltaChannel 快照 blob 载体 —— **单字段冻结数据类**（恰 1 个字段）。

    上游对位：``langgraph/checkpoint/serde/types.py`` 的 ``_DeltaSnapshot``
    （``langgraph 1.2.11`` · ``channels/delta.py:9`` / ``pregel/_checkpoint.py:14``
    硬 import）—— freegraph 自写单字段类以满足**零依赖红线**。

    **纯数据**：MUST 可 JSON 序列化（C19 ③ · 判据 I-24）。
    """

    value: Any
    """快照时刻的通道值（纯数据 · 可 JSON 序列化）。"""


class DeltaChannelHistory(TypedDict):
    """``get_delta_channel_history`` 的每通道返回条目（契约文档类型）。

    上游对位：``langgraph/checkpoint/base/__init__.py:150-182`` 的同名 TypedDict
    （**Beta** · 警告 ``:152-156`` · DR-7）。

    * ``writes`` —— **必有**；``PendingWrite`` 三元组
      ``(task_id, channel, value)`` 序列 · **旧→新**；
    * ``seed`` —— **仅命中最近有值祖先时出现**（MUST NOT 写 ``None``；
      缺席即「从头开始」）。
    """

    writes: list[tuple[str, str, Any]]
    seed: NotRequired[Any]
