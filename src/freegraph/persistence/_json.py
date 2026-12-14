# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L4 持久化层 · **纯数据 JSON 编解码** —— 属 **B15F1**（内部模块）。

`SqliteSaver` 用标准库 ``json`` 持久化 checkpoint 载荷；本模块集中处理
「纯数据 ⇒ JSON 字符串 ⇒ 纯数据 / L1 对象」的**唯一**转换点：

* ``values`` / ``metadata`` 的普通键 ⇒ 标准 JSON（tuple 往返为 list · X-05）；
* **冻结字段** ``next`` / ``tasks`` / ``interrupts`` ⇒ 读回重建 tuple / 对象；
* ``PregelTask`` / ``Interrupt`` ⇒ JSON 安全投影；
* pending write 的 ``__interrupt__`` 通道 ⇒ **channel-aware** 投影
  （``Interrupt → {"value", "id"}``），其余通道仍按纯 JSON。

**原子性**：所有编码在**任何 SQL 写入之前**完成 ⇒ 不可序列化 ⇒ ``TypeError``
且该次调用**零写入**。

**依赖纪律**（L4）：只依赖 L1 ``freegraph.contracts`` + 标准库；零第三方、零 env、零出站。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from freegraph.contracts._delta import _DeltaSnapshot
from freegraph.contracts.types import Interrupt, PregelTask

__all__: list[str] = []

# ── 2026-12-15 B27F1 · T019：serde 边界表同批扩展（X-05 纪律 · 不可互读
# 形态显式失败口径**不变** · B15F1 裁定 16/17 门禁原样）────────────────
#
# ① **``checkpoint_ns`` 纯字符串确认**（I-9 / FR-007）：ns 走 **config 路径**
#    （``snapshot.config.configurable`` + Sqlite ``checkpoint_ns`` 列 TEXT），
#    **不进** values / metadata / writes 的 JSON 载荷 ⇒ 天然 JSON 安全 ·
#    零编解码改动（``_snapshot_from_row`` 从行列重建 · T018）。
# ② **delta 计数器 2 元 list 预登记**（FR-029 · T043 联动）：计数器账本
#    ``dict[通道名, (updates, supersteps)]`` 经 ``metadata`` 通用通道持久化
#    ⇒ 编码 = tuple→list（``dumps`` 标准 JSON 语义 · X-05 同款）· 解码 =
#    list 原样（消费侧归一为 2 元 tuple · T043 承载）⇒ **无需新增判别键 /
#    无需清单登记**（纯 JSON 可表达集 · K-16「MUST NOT 因清单收窄」同款）。
# ③ **门禁不变**：``_DeltaSnapshot`` 判别键 + 允许清单门禁（:36-116）逐字
#    原样 —— blob 写入（T043）沿用 ``encode_values`` / ``encode_write_value``
#    既有通道（``with_allowlist`` 口径不变 · B15F1 X-05）。

#: 需要 channel-aware 编码的保留通道名（与 B14F1 冻结口径逐字一致）。
_INTERRUPT_CHANNEL = "__interrupt__"

# ── 2026-12-08 B15F1 增量 · `_DeltaSnapshot` 判别键编码 + 序列化门禁 ──
# （spec 裁定 16 / 17 · research D-21 / D-22 / D-25 · FR-109 / FR-110）
#
# * **判别键形态**：`_DeltaSnapshot` 值编码为 `{"__delta_snapshot__": <value>}`，
#   读回重建为 `_DeltaSnapshot` 实例（`__interrupt__` 先例 :33/:49/:58 同款）；
# * **门禁**（裁定 16 · X-09 本 spec）：附加允许清单登记「额外允许序列化的载荷
#   形态」；**清单外且 JSON 不可原生表达**的形态（`_DeltaSnapshot` 是 dataclass ·
#   非 JSON 原生）⇒ `TypeError` 显式失败（该次调用零写入 —— 编码先于任何 SQL）；
#   **纯 JSON 可表达集恒可序列化**（MUST NOT 因清单收窄 · K-16）；
# * **条目匹配**（research D-21 · PD-1）：上游 `extra_allowlist` 为点分类型路径
#   前缀语义；条目（字符串元组）中**任一字符串**是注册路径的**前缀或全等** ⇒ 命中；
# * **未知条目忽略**（research D-22 · PD-2 · additive 允许面非校验面）。

#: `_DeltaSnapshot` 的注册类型路径（research D-21 · 条目匹配的唯一注册形态）。
_DELTA_SNAPSHOT_PATH = "freegraph.contracts._delta._DeltaSnapshot"

#: `_DeltaSnapshot` 的判别键（编码形态 `{"__delta_snapshot__": <value>}`）。
_DELTA_SNAPSHOT_KEY = "__delta_snapshot__"


def _allowlist_permits_delta_snapshot(extra_allowlist: Any) -> bool:
    """附加允许清单是否命中唯一可登记形态 ``_DeltaSnapshot``（research D-21）。

    匹配规则 = 上游点分类型路径**前缀 / 全等**语义：条目元组中任一字符串是
    :data:`_DELTA_SNAPSHOT_PATH` 的前缀或全等 ⇒ 命中。**未知条目忽略**
    （PD-2 · 不报错不告警 · 行为与空清单一致）。
    """
    if not extra_allowlist:
        return False
    for entry in extra_allowlist:
        if isinstance(entry, (str, bytes)):
            entry = (entry,)
        if not isinstance(entry, (tuple, list)):
            continue  # PD-2 · 未知条目忽略
        for item in entry:
            if isinstance(item, str) and (
                _DELTA_SNAPSHOT_PATH == item
                or _DELTA_SNAPSHOT_PATH.startswith(item)
            ):
                return True
    return False


def _project_delta(value: Any, extra_allowlist: Any) -> Any:
    """递归把 ``_DeltaSnapshot`` 投影为判别键形态（门禁 · 裁定 16）。

    * 命中清单 ⇒ ``{"__delta_snapshot__": <value 投影>}``；
    * **清单外** ⇒ ``TypeError``（显式失败 · 确定性 · 该次调用零写入）；
    * 纯 JSON 可表达集**原样通过**（MUST NOT 因清单收窄 · K-16）。
    """
    if isinstance(value, _DeltaSnapshot):
        if not _allowlist_permits_delta_snapshot(extra_allowlist):
            raise TypeError(
                "_DeltaSnapshot is not JSON serializable: it is not in the "
                "serialization allowlist; use with_allowlist(...) to permit it"
            )
        return {
            _DELTA_SNAPSHOT_KEY: _project_delta(value.value, extra_allowlist)
        }
    if isinstance(value, Mapping):
        return {key: _project_delta(item, extra_allowlist) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_project_delta(item, extra_allowlist) for item in value]
    return value


def _rebuild_delta(value: Any) -> Any:
    """判别键形态 ⇒ ``_DeltaSnapshot`` 实例（解码侧 · 无需清单 · 与
    ``__interrupt__`` 解码同款对称）。

    ⚠️ **已知边界**（K-17 · ``__interrupt__`` 先例同款）：用户数据恰含单键
    ``__delta_snapshot__`` 的 dict 会被误重建 —— 判别键解码只在 values / writes
    的通道路径生效，不新增机制。
    """
    if isinstance(value, Mapping):
        if len(value) == 1 and _DELTA_SNAPSHOT_KEY in value:
            return _DeltaSnapshot(value=_rebuild_delta(value[_DELTA_SNAPSHOT_KEY]))
        return {key: _rebuild_delta(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_rebuild_delta(item) for item in value]
    return value


def _reject_default(obj: Any) -> Any:
    """``json.dumps(default=...)`` —— 不可序列化 ⇒ ``TypeError``。"""
    raise TypeError(
        "payload is not JSON serializable: "
        f"{type(obj).__name__} is not a pure-data value"
    )


def dumps(obj: Any) -> str:
    """把**纯数据**编码为 JSON 字符串（不可序列化 ⇒ ``TypeError``）。"""
    return json.dumps(obj, ensure_ascii=False, default=_reject_default)


def encode_interrupt(interrupt: Interrupt) -> dict[str, Any]:
    """``Interrupt`` ⇒ ``{"value", "id"}``（JSON 安全投影）。"""
    if not isinstance(interrupt, Interrupt):
        raise TypeError(
            f"__interrupt__ payload must be Interrupt, got {type(interrupt).__name__}"
        )
    return {"value": interrupt.value, "id": interrupt.id}


def decode_interrupt(data: Mapping[str, Any]) -> Interrupt:
    """``{"value", "id"}`` ⇒ ``Interrupt``。"""
    if not isinstance(data, Mapping):
        raise TypeError("interrupt payload must be a mapping")
    return Interrupt(value=data.get("value"), id=str(data.get("id", "")))


def _normalize_interrupts(value: Any) -> tuple[Interrupt, ...]:
    """把 ``Interrupt`` / ``Interrupt`` 序列归一为 ``tuple[Interrupt, ...]``。"""
    if isinstance(value, Interrupt):
        return (value,)
    if isinstance(value, (tuple, list)):
        items = tuple(value)
    else:
        raise TypeError(
            "__interrupt__ payload must be an Interrupt or a sequence of Interrupt"
        )
    for item in items:
        if not isinstance(item, Interrupt):
            raise TypeError(
                "__interrupt__ payload must contain only Interrupt objects, "
                f"got {type(item).__name__}"
            )
    return items


def encode_task(task: PregelTask) -> dict[str, Any]:
    """``PregelTask`` ⇒ JSON 安全投影。

    v1 持久化快照**不含**异常对象 / 子图状态 ⇒ ``error`` 与 ``state`` MUST 为
    ``None``（否则 ``TypeError``）；``result`` MUST 可 JSON 序列化。
    """
    if not isinstance(task, PregelTask):
        raise TypeError(
            f"tasks must contain PregelTask, got {type(task).__name__}"
        )
    if task.error is not None:
        raise TypeError("PregelTask.error must be None for a persisted snapshot")
    if task.state is not None:
        raise TypeError("PregelTask.state must be None for a persisted snapshot")
    return {
        "id": task.id,
        "name": task.name,
        "path": list(task.path),
        "interrupts": [encode_interrupt(item) for item in task.interrupts],
        "result": task.result,
    }


def decode_task(data: Mapping[str, Any]) -> PregelTask:
    """JSON 投影 ⇒ ``PregelTask``（``path`` / ``interrupts`` 重建为 tuple）。"""
    if not isinstance(data, Mapping):
        raise TypeError("task payload must be a mapping")
    raw_path = data.get("path") or []
    interrupts = tuple(
        decode_interrupt(item) for item in (data.get("interrupts") or [])
    )
    return PregelTask(
        id=str(data.get("id", "")),
        name=str(data.get("name", "")),
        path=tuple(raw_path),
        error=None,
        interrupts=interrupts,
        state=None,
        result=data.get("result"),
    )


def encode_metadata(metadata: Mapping[str, Any]) -> str:
    """把 ``put`` 的 ``metadata`` 编码为 JSON（冻结字段按对象投影）。"""
    if not isinstance(metadata, Mapping):
        raise TypeError("metadata must be a Mapping")
    projected: dict[str, Any] = dict(metadata)
    if "next" in projected:
        projected["next"] = list(projected["next"] or ())
    if "interrupts" in projected:
        projected["interrupts"] = [
            encode_interrupt(item)
            for item in _normalize_interrupts(projected["interrupts"])
        ]
    if "tasks" in projected:
        projected["tasks"] = [
            encode_task(item) for item in (projected["tasks"] or ())
        ]
    return dumps(projected)


def decode_metadata(raw: str) -> dict[str, Any]:
    """JSON 字符串 ⇒ ``metadata`` 字典（``next`` / ``tasks`` / ``interrupts`` 重建）。"""
    data = json.loads(raw)
    if not isinstance(data, Mapping):
        raise TypeError("decoded metadata must be a JSON object")
    result: dict[str, Any] = dict(data)
    if "next" in result:
        result["next"] = tuple(result["next"] or ())
    if "interrupts" in result:
        result["interrupts"] = tuple(
            decode_interrupt(item) for item in (result["interrupts"] or ())
        )
    if "tasks" in result:
        result["tasks"] = tuple(
            decode_task(item) for item in (result["tasks"] or ())
        )
    return result


def encode_values(
    values: Mapping[str, Any], *, extra_allowlist: Any = ()
) -> str:
    """把 ``values`` 编码为 JSON（标准 JSON 语义 · tuple → list）。

    2026-12-08 增量：``_DeltaSnapshot`` 走判别键投影（门禁 · 裁定 16）——
    清单内 ⇒ 编码；清单外 ⇒ ``TypeError``（零写入）；纯 JSON 集不受影响。
    """
    if not isinstance(values, Mapping):
        raise TypeError("values must be a Mapping")
    return dumps(_project_delta(dict(values), extra_allowlist))


def decode_values(raw: str) -> dict[str, Any]:
    """JSON 字符串 ⇒ ``values`` 字典（判别键 ⇒ ``_DeltaSnapshot`` 重建）。"""
    data = json.loads(raw)
    if not isinstance(data, Mapping):
        raise TypeError("decoded values must be a JSON object")
    return dict(_rebuild_delta(dict(data)))


def encode_write_value(
    channel: str, value: Any, *, extra_allowlist: Any = ()
) -> str:
    """编码一条 pending write 的 ``value``（``__interrupt__`` 走 channel-aware；
    其余通道含 ``_DeltaSnapshot`` 判别键投影 · 门禁同 :func:`encode_values`）。"""
    if channel == _INTERRUPT_CHANNEL:
        items = _normalize_interrupts(value)
        return dumps([encode_interrupt(item) for item in items])
    return dumps(_project_delta(value, extra_allowlist))


def decode_write_value(channel: str, raw: str) -> Any:
    """解码一条 pending write 的 ``value``（``__interrupt__`` 重建为 tuple；
    其余通道含判别键 ⇒ ``_DeltaSnapshot`` 重建）。"""
    data = json.loads(raw)
    if channel == _INTERRUPT_CHANNEL:
        return tuple(decode_interrupt(item) for item in (data or []))
    return _rebuild_delta(data)
