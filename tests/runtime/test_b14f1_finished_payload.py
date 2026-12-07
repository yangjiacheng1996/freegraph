# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B14F1 增量（2026-12-07）· ``finished`` 位载荷的**透明存取**
（T110 / T111 · FR-110 / FR-111 / FR-112 · SC-107 / SC-108 · 裁定 15）。

判据：

* ① ``LastValueAfterFinish`` 的 ``(value, finished)`` 经 ``put`` → ``get_tuple``
  后 **``==`` 原载荷**；
* ② ``finished`` 位在往返中**不被改写**；
* ③ ``NamedBarrierValueAfterFinish`` 的 ``(seen, finished)`` 同款；
* ④ ``DeltaChannel`` / ``UntrackedValue`` 的 ``_MISSING`` 载荷往返一致；
* ⑤ ``get_tuple().scheduler["channel_versions"]`` 与写入时的
  ``SchedulerState.channel_versions`` **逐 key 相等**（版本位 · 不引入第二套
  口径）；
* ⑥ ``MemorySaver`` **无** ``finished`` 相关公开属性（``dir()`` 扫描 ·
  FR-112 · 语义消费归 B28F1）。

**载体事实**：``SchedulerState.to_checkpoint()``（``superstep.py:315-352``）
**不含 ``channels``** ⇒ ``finished`` 随**稀疏状态 ``values``** 走；``put`` 对
``values`` 深拷贝原样存取 ⇒ 本文件的断言验证「透明存取已天然成立」。
"""

from __future__ import annotations

from freegraph.contracts.types import RunConfig
from freegraph.persistence import MemorySaver
from freegraph.runtime.defer_channels import (
    LastValueAfterFinish,
    NamedBarrierValueAfterFinish,
)
from freegraph.runtime.optional_channels import DeltaChannel, UntrackedValue


def _cfg(thread_id: str = "t-fin") -> RunConfig:
    return RunConfig(thread_id=thread_id, configurable={})


def _roundtrip(saver: MemorySaver, thread_id: str, payload) -> object:
    """``put`` → ``get_tuple`` 往返 ``values`` 中的一个通道载荷。"""
    returned = saver.put(
        _cfg(thread_id),
        values={"ch": payload},
        metadata={"next": ()},
    )
    found = saver.get_tuple(returned)
    assert found is not None
    return found.snapshot.values["ch"]


# ── ①② LastValueAfterFinish ──────────────────────────────────────────


def test_last_value_after_finish_roundtrip() -> None:
    saver = MemorySaver()
    channel = LastValueAfterFinish("ch", list)
    channel.update(["m1"])  # 存**末值**（无 guard 怪癖）
    channel._finished = True  # 置位 finished（白盒 · 仅测试夹具用途）
    payload = channel.checkpoint()
    assert payload == ("m1", True)
    back = _roundtrip(saver, "t-lv", payload)
    assert back == payload, "往返后 MUST == 原载荷（SC-107 · 100%）"
    assert back[1] is payload[1], "finished 位在往返中 MUST NOT 被改写"


def test_last_value_after_finish_missing_roundtrip() -> None:
    """无值 ⇒ ``_MISSING`` 载荷**透明保存**（④ 的同族）。

    ⚠️ ``_MISSING`` 是裸 ``object()`` 哨兵（``channel.py:67``）——FR-017 的
    防御性**深拷贝**纪律下，裸哨兵的 identity / ``==`` 必然不保（deepcopy
    生成新对象）；且真实运行路径中稀疏状态**不含** ``_MISSING``（C4：空
    channel 的 key 不进 ``values``）⇒ 本用例判「**透明保存、无转换**」
    （类型不变 · 不归零 · 不剔除），不断言哨兵相等。
    """
    saver = MemorySaver()
    channel = LastValueAfterFinish("ch", list)
    payload = channel.checkpoint()
    back = _roundtrip(saver, "t-lvm", payload)
    assert type(back) is type(payload), "MUST 原样保存（无转换）"
    assert back is not None


# ── ③ NamedBarrierValueAfterFinish ───────────────────────────────────


def test_named_barrier_value_after_finish_roundtrip() -> None:
    saver = MemorySaver()
    channel = NamedBarrierValueAfterFinish("ch", set, {"a", "b"})
    channel.update(["a"])  # seen 累积（**不**复位 finished · 怪癖分立）
    payload = channel.checkpoint()
    assert isinstance(payload, tuple) and len(payload) == 2
    assert payload[0] == {"a"}
    back = _roundtrip(saver, "t-nb", payload)
    assert back == payload
    assert back[1] == payload[1], "finished 位不被改写"


# ── ④ DeltaChannel / UntrackedValue 恒 _MISSING ─────────────────────


def test_delta_and_untracked_missing_roundtrip() -> None:
    import operator

    from freegraph.runtime import UntrackedValue

    saver = MemorySaver()
    delta = DeltaChannel("ch", list, operator.add)
    untracked = UntrackedValue("ch2", list)
    delta_payload = delta.checkpoint()
    untracked_payload = untracked.checkpoint()
    # 恒 _MISSING（B5F1 契约 §8.5 / §8.7 · 已冻结）
    from freegraph.runtime.channel import _MISSING

    assert delta_payload is _MISSING
    assert untracked_payload is _MISSING
    # 透明保存（同 ② 的说明：裸哨兵在深拷贝下不保 identity —— 判「无转换」）
    back = _roundtrip(saver, "t-dm", delta_payload)
    assert type(back) is type(delta_payload)
    assert back is not None


# ── ⑤ 版本位（scheduler["channel_versions"] 逐 key 相等） ────────────


def test_scheduler_channel_versions_roundtrip() -> None:
    """``get_tuple().scheduler["channel_versions"]`` 与写入时逐 key 相等
    （SC-108 · 沿用 SC-004 判据 · MUST NOT 引入第二套版本口径）。"""
    saver = MemorySaver()
    channel_versions = {"ch": 3, "other": 7}
    versions_seen = {"n1": {"ch": 2}}
    saver.put(
        _cfg("t-ver"),
        values={"x": 1},
        metadata={
            "next": (),
            "scheduler": {
                "channel_versions": channel_versions,
                "versions_seen": versions_seen,
            },
        },
    )
    found = next(iter(saver.list(_cfg("t-ver"))))
    assert found.scheduler["channel_versions"] == channel_versions
    assert found.scheduler["versions_seen"] == versions_seen


# ── ⑥ 无 finished 公开查询面 ─────────────────────────────────────────


def test_no_finished_public_surface() -> None:
    """FR-112：``MemorySaver`` MUST NOT 新增任何 ``finished`` 相关的公开
    属性 / 方法（语义消费归 B28F1 · I-2）。"""
    saver = MemorySaver()
    public = [name for name in dir(saver) if not name.startswith("_")]
    offenders = [name for name in public if "finished" in name.lower()]
    assert offenders == [], f"MUST NOT 新增 finished 公开面：{offenders}"
