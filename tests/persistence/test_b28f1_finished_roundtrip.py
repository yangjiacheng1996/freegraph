# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B28F1 · **`finished` 位载体层承接核验**（T021 · SC-005 · R-4 ①）。

复核 B14F1（MemorySaver）/ B15F1（SqliteSaver）已交付的**透明存取**：

* ① ``LastValueAfterFinish`` 的 ``(value, finished)`` 双后端 put → get
  **往返相等**；
* ② ``NamedBarrierValueAfterFinish`` 的 ``(seen, finished)``：MemorySaver
  **往返相等**；SqliteSaver 侧命中 **B15F1 X-05 已登记 serde 边界**
  （标准库 JSON · 纯数据白名单**不含 set** · ``_json.py`` 无 set 处理）
  ⇒ **非 B28F1 缺口**：版本门（R-1）的 defer 路径**不实例化载体**，
  本 feature 实际持久化面 = 调度账本（``versions_seen`` · 纯 JSON 安全 ·
  见 ``test_b28f1_defer_edge.py`` 账本层核验）。该边界**显式登记**于
  ``harness/verification/B28F1/manual-verification.md`` 遗留问题节
  （FR-008「MUST NOT 静默择一」同款纪律）；
* ③ 缺口处置：发现缺口 ⇒ 按 FR-005 走「登记 + 追认」增量（拆分而不删）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from freegraph.contracts.types import RunConfig
from freegraph.persistence import MemorySaver, SqliteSaver
from freegraph.runtime.defer_channels import (
    LastValueAfterFinish,
    NamedBarrierValueAfterFinish,
)


def _cfg(thread_id: str = "t-b28f1") -> RunConfig:
    return RunConfig(thread_id=thread_id, configurable={})


def _roundtrip(saver: Any, thread_id: str, payload: Any) -> Any:
    """``put`` → ``get_tuple`` 往返 ``values`` 中的一个通道载荷。"""
    written = saver.put(
        _cfg(thread_id),
        values={"ch": payload},
        metadata={"next": ()},
    )
    found = saver.get_tuple(written if written is not None else _cfg(thread_id))
    assert found is not None
    return found.snapshot.values["ch"]


def _memory_saver() -> Any:
    return MemorySaver()


@pytest.fixture()
def sqlite_saver(tmp_path: Path):
    with SqliteSaver.from_conn_string(str(tmp_path / "b28f1.sqlite")) as saver:
        yield saver


# ── ① LastValueAfterFinish · (value, finished) ───────────────────────


def test_last_value_after_finish_roundtrip_memory() -> None:
    saver = _memory_saver()
    channel = LastValueAfterFinish("ch", list)
    channel.update(["m1", "m2"])  # 存**末值**（无 guard 怪癖 · 契约 §8.1）
    channel.finish()
    payload = channel.checkpoint()
    assert payload == ("m2", True)  # update 存 values[-1]（怪癖逐字）
    returned = _roundtrip(saver, "mem-1", payload)
    assert returned == payload  # 往返相等 · SC-005


def test_last_value_after_finish_roundtrip_sqlite(sqlite_saver: Any) -> None:
    channel = LastValueAfterFinish("ch", list)
    channel.update(["s1"])
    channel.finish()
    payload = channel.checkpoint()
    returned = _roundtrip(sqlite_saver, "sqlite-1", payload)
    # ⚠️ B15F1 X-05 既有口径：标准库 JSON serde ⇒ **tuple → list**（不保 tuple
    # 类型 · 值逐元素相等）⇒ 按 JSON 归一形态比较（与 B15F1 判词同款）。
    assert returned == list(payload), returned


def test_last_value_after_finish_unfinished_roundtrip(sqlite_saver: Any) -> None:
    """未 finished 载荷（update 复位后的形态）亦往返相等（怪癖保持）。"""
    channel = LastValueAfterFinish("ch", list)
    channel.update(["u1"])
    channel.finish()
    channel.update(["u2"])  # update **复位** finished（契约 §8.1）
    payload = channel.checkpoint()
    assert payload == ("u2", False)
    returned = _roundtrip(sqlite_saver, "sqlite-2", payload)
    assert returned == list(payload), returned  # X-05 tuple → list 口径


# ── ② NamedBarrierValueAfterFinish · (seen, finished) ────────────────


def test_named_barrier_after_finish_roundtrip_memory() -> None:
    saver = _memory_saver()
    channel = NamedBarrierValueAfterFinish("j", str, {"a", "b"})
    channel.update(["a", "b"])
    channel.finish()
    payload = channel.checkpoint()
    assert payload == ({"a", "b"}, True)
    returned = _roundtrip(saver, "mem-2", payload)
    assert returned == payload


def test_named_barrier_after_finish_sqlite_serde_boundary(sqlite_saver: Any) -> None:
    """**已登记 serde 边界**（B15F1 X-05 · 显式登记 · MUST NOT 静默择一）。

    ``seen`` 为 **set** ⇒ SqliteSaver 标准库 JSON serde **不支持**
    （纯数据白名单不含 set · ``_json.py`` 无 set 处理）⇒ ``TypeError``。
    **非 B28F1 缺口**：版本门 defer 路径不实例化载体（R-1）· 实际持久化面
    = 调度账本（纯 JSON）⇒ 登记落 manual-verification 遗留问题节。
    本用例把边界**钉成断言**（未来若 serde 扩容 ⇒ 本用例红 ⇒ 触发治理）。
    """
    channel = NamedBarrierValueAfterFinish("j", str, {"a", "b"})
    channel.update(["a"])
    payload = channel.checkpoint()  # ({"a"}, False) · set 载荷
    with pytest.raises(TypeError, match="set"):
        sqlite_saver.put(
            _cfg("sqlite-3"),
            values={"ch": payload},
            metadata={"next": ()},
        )
    # 怪癖守卫（载体层 · 与 serde 无关）：AfterFinish 的 update **不复位** finished
    channel.update(["b"])
    assert channel.finish() is True
