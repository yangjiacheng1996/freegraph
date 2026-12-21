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
仍是唯一运行期载体**（恰同 3 个字段 · B10F1 契约 §2 / B14F1 裁定 3）。本镜像
**不新增运行期载体**（合裁定 3「不加第二套结构」
——它没有实例、不参与 ``isinstance``、不被导出）。

**2026-12-21 订正（B14F1 增量 · spec 裁定 19 / 20 · mypy 实证）**：本 docstring
原断言「L4 ``CheckpointTuple`` **结构化地满足**本镜像」已**撤回** —— 成员按
**可变变量**声明（本模块初始形态）时，mypy 结构性检查要求 Protocol 的可变成员
必须可写，而 L4 的 ``@dataclass(frozen=True, slots=True)`` 字段是**只读属性**
⇒ ``CheckpointTuple`` **不满足**镜像（mypy 错误文案 ``Protocol member ...
expected settable variable, got read-only attribute`` · 负对照 **6 错**：三 saver
→ ``Checkpointer`` + allowlist 链 + 载体 + 消费点 · mypy 2.5.0 / 1.20.2 一致 ·
research **D-31**）⇒ 三成员改为**只读 ``@property``** 声明（typing-only ·
**运行期零变化**）；修后正对照 **0 错**（frozen dataclass 满足只读 property
Protocol）。上游 ``CheckpointTuple`` 是 ``NamedTuple``
（``langgraph/checkpoint/base/__init__.py:140-147`` · **只读属性语义**）⇒
只读镜像**更贴近上游形态**（宪法原则 XI）。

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

    **成员声明形态（2026-12-21 · 裁定 19）**：三成员为**只读 ``@property``**
    声明 —— frozen dataclass 的只读属性可满足本镜像；可变变量声明则**不可**
    （mypy ``expected settable variable`` · 根因见模块 docstring 订正段）。
    """

    @property
    def snapshot(self) -> StateSnapshot:
        """L1 :class:`~freegraph.contracts.types.StateSnapshot`（8 字段）。"""
        ...

    @property
    def pending_writes(self) -> tuple[tuple[str, str, Any], ...]:
        """``(task_id, channel, value)`` 三元组序列 · 按 ``(task_path, task_id, idx)`` 升序。"""
        ...

    @property
    def scheduler(self) -> dict[str, Any]:
        """调度账本（纯数据 · JSON 可序列化）。"""
        ...
