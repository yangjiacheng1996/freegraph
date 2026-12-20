# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L4 持久化层 · **读侧载体** —— 属 **B14F1**。

本模块只定义 :class:`CheckpointTuple`：`MemorySaver.get_tuple` / `MemorySaver.list`
返回的**恰好三个公开字段**载体。它**不**提供上游的 ``.config`` / ``.checkpoint`` /
``.metadata`` 别名（B10F1 的跨 feature 契约）。

**依赖纪律**（L4）：只依赖 L1 ``freegraph.contracts`` + 标准库；MUST NOT import
L2 / L3 / L5；零第三方依赖、零环境变量、零出站。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from freegraph.contracts.types import StateSnapshot

__all__ = ["CheckpointTuple", "TypeCodec"]


@dataclass(frozen=True, slots=True)
class CheckpointTuple:
    """**检查点读侧载体**（B14F1 · 恰好三个公开字段）。

    ================ =========================================== ==========================
    字段             类型                                        语义
    ================ =========================================== ==========================
    ``snapshot``     ``StateSnapshot``                           L1 的 8 字段快照
    ``pending_writes`` ``tuple[tuple[str, str, Any], ...]``       ``(task_id, channel, value)``
    ``scheduler``    ``dict[str, Any]``                          调度账本（纯数据）
    ================ =========================================== ==========================

    不新增上游 ``CheckpointTuple`` 的 ``.config`` / ``.checkpoint`` / ``.metadata``
    别名；形态由 B10F1 ``checkpoint-contract.md`` §2 冻结。
    """

    snapshot: StateSnapshot
    pending_writes: tuple[tuple[str, str, Any], ...]
    scheduler: dict[str, Any]


@dataclass(frozen=True, slots=True)
class TypeCodec:
    """**通用 duck-typed 登记项**（B15F1 2026-12-20 增量 · spec 裁定 20 · Q1=A）。

    :meth:`SqliteSaver.with_registered_types` 的**不可变**登记项：声明 ``cls``
    可经 SQLite 持久化边界序列化 / 反序列化。字段校验（research D-29）：``cls``
    MUST 为 ``type``；显式 ``encoder`` / ``decoder`` 非 ``None`` 时 MUST 可调用；
    显式 ``type_id`` MUST 为非空 ``str``。

    编 / 解码解析顺序（裁定 21 · research D-30）：显式 ``encoder`` → duck
    ``to_jsonable()`` → pydantic v2 duck ``model_dump(mode="json")``（解码侧对称：
    显式 ``decoder`` → ``from_jsonable`` → ``model_validate``）。**本模块只做字段
    校验**；鸭子探测（``inspect.getattr_static`` · 零 import）与重建归 ``_json``。

    保留类型（``Interrupt`` / ``_DeltaSnapshot`` 及其子类）**MUST NOT** 经本登记项
    登记（专用通道 · 校验归 ``with_registered_types`` · 裁定 20）。
    """

    cls: type
    encoder: Callable[[Any], Any] | None = None
    decoder: Callable[[Any], Any] | None = None
    type_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.cls, type):
            raise TypeError(f"TypeCodec.cls must be a type, got {type(self.cls).__name__}")
        if self.encoder is not None and not callable(self.encoder):
            raise TypeError("TypeCodec.encoder must be callable or None")
        if self.decoder is not None and not callable(self.decoder):
            raise TypeError("TypeCodec.decoder must be callable or None")
        if self.type_id is not None and (not isinstance(self.type_id, str) or not self.type_id):
            raise ValueError("TypeCodec.type_id must be a non-empty str or None")

    @property
    def resolved_type_id(self) -> str:
        """显式 ``type_id`` 或缺省 ``module.qualname``（裁定 21 · L-6 改名稳定用）。"""
        if self.type_id is not None:
            return self.type_id
        return f"{self.cls.__module__}.{self.cls.__qualname__}"
