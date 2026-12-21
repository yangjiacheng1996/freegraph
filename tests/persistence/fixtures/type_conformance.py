# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B14F1 2026-12-21 增量 · **真实载体 / 真实 saver 的静态可赋值性夹具**（仅 mypy 判定对象）。

判据命令（spec FR-123 · 裁定 20 · research **D-34** —— 独立 ``--cache-dir`` 是
判据的一部分：mypy 增量缓存串扰已实证「负对照假报 Success」）::

    MYPYPATH=src mypy --strict --follow-imports=silent \
        --cache-dir=<独立临时目录> tests/persistence/fixtures/type_conformance.py

覆盖面（FR-123② / SC-113）：

① ``MemorySaver`` / ``SqliteSaver`` / ``AsyncSqliteSaver`` 静态可赋给
   ``Checkpointer``（含 ``with_allowlist -> Checkpointer`` **链**判据）；
② ``CheckpointTuple``（L4 frozen dataclass）静态可赋给 ``CheckpointTupleShape``
   （L1 **只读 property** 镜像 · 裁定 19）+ ``get_tuple`` 返回值的三成员消费点。

本模块**不被 pytest 收集**（无 ``test_`` 前缀）· 运行期不执行；pytest 封装用例 =
``tests/contracts/test_protocols.py::TestStaticTypeCheck``（spec R-16③）。
"""

from __future__ import annotations

from freegraph.contracts import Checkpointer, RunConfig
from freegraph.contracts._checkpoint_tuple import CheckpointTupleShape
from freegraph.persistence import (
    AsyncSqliteSaver,
    CheckpointTuple,
    MemorySaver,
    SqliteSaver,
)


def _accepts(saver: Checkpointer) -> None:
    """形参标注为**协议类型** ⇒ mypy 静态校验调用点传入的实现确实满足协议."""


def check_memory_saver() -> None:
    """``MemorySaver()`` 静态可赋给 ``Checkpointer``."""
    _accepts(MemorySaver())


def check_sqlite_saver(saver: SqliteSaver) -> None:
    """``SqliteSaver`` 静态可赋给 ``Checkpointer``."""
    _accepts(saver)


def check_async_sqlite_saver(saver: AsyncSqliteSaver) -> None:
    """``AsyncSqliteSaver`` 静态可赋给 ``Checkpointer``."""
    _accepts(saver)


def check_with_allowlist_chain(saver: SqliteSaver) -> None:
    """``with_allowlist`` 链：返回值静态可赋给 ``Checkpointer``（协议声明）."""
    derived: Checkpointer = saver.with_allowlist([])
    _accepts(derived)


def check_tuple_shape(t: CheckpointTuple) -> None:
    """L4 载体静态可赋给 L1 形状镜像（本增量的核心判据 · FR-121）."""
    shape: CheckpointTupleShape = t


def check_get_tuple_consumption(saver: SqliteSaver, config: RunConfig) -> None:
    """``get_tuple`` 返回消费点：镜像的三只读成员可读（FR-121 / FR-122）."""
    tup = saver.get_tuple(config)
    if tup is not None:
        shape: CheckpointTupleShape = tup
        _ = shape.snapshot, shape.pending_writes, shape.scheduler
