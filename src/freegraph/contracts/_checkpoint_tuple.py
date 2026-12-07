# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L1 契约层 · **``CheckpointTuple`` 的形状镜像**（typing-only）—— 属
**B14F1 增量 2026-12-07**（裁定 17 的**实现订正** · IR-2 范围内）。

**为什么需要本模块**：L1 ``Checkpointer`` 协议的 ``get_tuple`` / ``list`` 返回
类型要收紧为「``CheckpointTuple | None``」（裁定 17 表），而具名载体
``CheckpointTuple`` 住 **L4** ``freegraph.persistence._types``。裁定 17 走法 2
原规划「``TYPE_CHECKING`` 守卫引入」——**沙箱实测（2026-12-07 · T090b）证明
该方案与三条冻结机制不相容**：

1. **G25 门禁**（``_gatekit.scan_imports``）扫描**全部** import（含
   ``TYPE_CHECKING`` 块内）⇒ L1 文件内的 L4 导入被判「反向 import」，且门禁
   修复指引明写「MUST NOT 引入豁免机制（FR-018）」；
2. **``test_architecture.py::TestPublicSymbolAnnotations``**（冻结）对 27 个
   契约符号跑**运行期** ``get_type_hints`` ⇒ TYPE_CHECKING-only 的名字
   ``NameError``；
3. **``test_protocols.py::TestAnnotationStructureFallback``**（冻结）的
   「夹具 vs 协议注解逐字相等」断言同样走运行期 ``get_type_hints``。

⇒ 订正：在 **L1** 定义**结构化形状镜像** :class:`CheckpointTupleShape`
（**typing-only** · 普通 ``Protocol`` · **非** ``runtime_checkable`` ·
**不进任何 ``__all__``**）；``protocols.py`` 以 **L1 → L1** 运行期导入引用它
（G25 合规 · 注解运行期可解析）。**L4 的 ``CheckpointTuple`` 数据类零改动、
仍是唯一运行期载体**；它**结构化地满足**本镜像（恰同 3 个字段 · B10F1 契约
§2 / B14F1 裁定 3）。本镜像**不新增运行期载体**（合裁定 3「不加第二套结构」
——它没有实例、不参与 ``isinstance``、不被导出）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from typing import Any, Protocol

from .types import StateSnapshot

# ⚠️ 本模块**不设** ``__all__`` 导出：``CheckpointTupleShape`` 不进任何公开面
# （``contracts.__all__`` 符号数 **27 不变** · 裁定 17 冻结面纪律）。


class CheckpointTupleShape(Protocol):
    """L4 ``CheckpointTuple`` 的**结构化形状镜像**（typing-only）。

    字段与 L4 载体**恰同**（B10F1 契约 §2 · B14F1 裁定 3 · 恰好 3 个公开字段）：

    =============== ==================================================== ==========
    成员             类型                                                语义
    =============== ==================================================== ==========
    ``snapshot``      ``freegraph.contracts.StateSnapshot``               8 字段快照
    ``pending_writes````tuple[tuple[str, str, Any], ...]``               三元组序列
    ``scheduler``     ``dict[str, Any]``                                 调度账本
    =============== ==================================================== ==========

    **非** ``runtime_checkable``：本镜像只服务**静态类型 / 注解解析**，
    运行期结构判定仍由 L1 ``Checkpointer`` 协议（方法名存在性）与 L4 载体
    自身承担。
    """

    snapshot: StateSnapshot
    """L1 :class:`~freegraph.contracts.types.StateSnapshot`（8 字段）。"""

    pending_writes: tuple[tuple[str, str, Any], ...]
    """``(task_id, channel, value)`` 三元组序列 · 按 ``(task_path, task_id, idx)`` 升序。"""

    scheduler: dict[str, Any]
    """调度账本（纯数据 · JSON 可序列化）。"""
