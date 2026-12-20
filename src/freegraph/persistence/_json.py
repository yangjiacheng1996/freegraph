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

import inspect
import json
from collections.abc import Callable, Mapping
from typing import Any

from freegraph.contracts._delta import _DeltaSnapshot
from freegraph.contracts.types import Interrupt, PregelTask

from ._types import TypeCodec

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

#: 已登记 duck-typed 类型的判别键（2026-12-20 B15F1 增量 · 裁定 22 ·
#: 线形 `{"__type_codec__": {"type": <type_id>, "value": <encoded>}}` ·
#: 与 `__interrupt__` / `__delta_snapshot__` 三键互不复用 · FR-121）。
_TYPE_CODEC_KEY = "__type_codec__"


class _ResolvedCodec:
    """登记时解析完成的 codec 条目（research D-30 · 缓存避免逐次编码 ``getattr``）。"""

    __slots__ = ("cls", "type_id", "encode", "decode")

    def __init__(
        self,
        cls: type,
        type_id: str,
        encode: Callable[[Any], Any],
        decode: Callable[[Any], Any],
    ) -> None:
        self.cls = cls
        self.type_id = type_id
        self.encode = encode
        self.decode = decode


class _Registry:
    """不可变登记表（``type(obj)`` 精确匹配 + ``type_id`` 反查 · research D-28）。"""

    __slots__ = ("by_cls", "by_type_id")

    def __init__(
        self,
        by_cls: dict[type, _ResolvedCodec],
        by_type_id: dict[str, _ResolvedCodec],
    ) -> None:
        self.by_cls = by_cls
        self.by_type_id = by_type_id


#: 空登记表 = 零开销纯 JSON 快路径（research D-31 · FR-119 · 默认行为逐字节不变）。
_EMPTY_REGISTRY = _Registry({}, {})


def _class_attr_callable(cls: type, name: str) -> bool:
    """类属性可调用探测（``inspect.getattr_static`` · 零 ``__getattr__`` 副作用 ·
    零 import · research D-30）—— 供 ``to_jsonable`` / ``model_dump``：
    实例方法 / classmethod / staticmethod 均可。
    """
    attr = inspect.getattr_static(cls, name, None)
    if attr is None:
        return False
    if isinstance(attr, (classmethod, staticmethod)):
        return callable(getattr(attr, "__func__", None))
    return callable(attr)


def _class_attr_is_classlevel(cls: type, name: str) -> bool:
    """是否 classmethod / staticmethod（``from_jsonable`` / ``model_validate`` MUST
    类级 · research D-30）—— 普通实例方法无法以 ``cls.`` 语法调用（无实例可用）
    ⇒ 登记时拒绝。
    """
    attr = inspect.getattr_static(cls, name, None)
    return isinstance(attr, (classmethod, staticmethod)) and callable(
        getattr(attr, "__func__", None)
    )


def _resolve_encoder(codec: TypeCodec) -> Callable[[Any], Any]:
    """编码解析（裁定 21 顺序）：显式 ``encoder`` → ``to_jsonable()`` →
    ``model_dump(mode="json")``；均不可用 ⇒ ``TypeError``（点名 ``cls`` · D-29）。
    """
    if codec.encoder is not None:
        return codec.encoder
    cls = codec.cls
    if _class_attr_callable(cls, "to_jsonable"):
        return lambda obj: obj.to_jsonable()
    if _class_attr_callable(cls, "model_dump"):
        return lambda obj: obj.model_dump(mode="json")
    raise TypeError(
        f"TypeCodec for {cls.__name__}: no encoder "
        "(provide encoder= or define to_jsonable() / model_dump())"
    )


def _resolve_decoder(codec: TypeCodec) -> Callable[[Any], Any]:
    """解码解析（裁定 21 顺序）：显式 ``decoder`` → ``from_jsonable`` →
    ``model_validate``；后两者 MUST classmethod / staticmethod（research D-30）；
    均不可用 ⇒ ``TypeError``（点名 ``cls``）。
    """
    if codec.decoder is not None:
        return codec.decoder
    cls = codec.cls
    if _class_attr_is_classlevel(cls, "from_jsonable"):
        return lambda data: cls.from_jsonable(data)
    if _class_attr_is_classlevel(cls, "model_validate"):
        return lambda data: cls.model_validate(data)
    raise TypeError(
        f"TypeCodec for {cls.__name__}: no decoder "
        "(provide decoder= or define classmethod/staticmethod "
        "from_jsonable() / model_validate())"
    )


def _resolve_codecs(registry: Any) -> _Registry:
    """``Sequence[TypeCodec]``（或已解析 ``_Registry``）⇒ 不可变登记表。

    * ``_Registry`` ⇒ 原样返回（幂等 · ``with_registered_types`` 缓存避免逐次重解析）；
    * 空 ⇒ :data:`_EMPTY_REGISTRY`（零开销纯 JSON 快路径 · research D-31 · FR-119）；
    * 非空 ⇒ 逐项解析 encoder / decoder（任一侧缺 ⇒ ``TypeError`` · research
      D-29 / D-30 · 登记时校验由 ``with_registered_types`` 同批完成）。
    """
    if isinstance(registry, _Registry):
        return registry
    codecs = tuple(registry)
    if not codecs:
        return _EMPTY_REGISTRY
    by_cls: dict[type, _ResolvedCodec] = {}
    by_type_id: dict[str, _ResolvedCodec] = {}
    for codec in codecs:
        resolved = _ResolvedCodec(
            codec.cls,
            codec.resolved_type_id,
            _resolve_encoder(codec),
            _resolve_decoder(codec),
        )
        by_cls[codec.cls] = resolved
        by_type_id[codec.resolved_type_id] = resolved
    return _Registry(by_cls, by_type_id)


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


def _project(value: Any, extra_allowlist: Any, reg: _Registry) -> Any:
    """递归把载荷投影为纯 JSON（已登记类型 + ``_DeltaSnapshot`` 联合通道）。

    * **已登记类型精确匹配**（``type(obj)`` 命中 ``reg.by_cls`` · 子类须单独登记 ·
      裁定 21）⇒ ``encoder(obj)`` ⇒ ``{"__type_codec__": {"type": <type_id>,
      "value": <递归投影>}}``（编码器输出**再递归投影一次** · 嵌套注册对象不遗漏）；
    * ``_DeltaSnapshot`` 命中清单 ⇒ ``{"__delta_snapshot__": <value 投影>}``；
      **清单外** ⇒ ``TypeError``（显式失败 · 确定性 · 该次调用零写入 · 裁定 16）；
    * 纯 JSON 可表达集**原样通过**（MUST NOT 因清单收窄 · K-16）；
    * **空登记表**（``reg.by_cls`` 空）⇒ 登记分支整体跳过 = 零开销纯 JSON 快路径
      （research D-31 · FR-119 默认行为逐字节不变）。
    """
    cls = type(value)
    if reg.by_cls and cls in reg.by_cls:
        resolved = reg.by_cls[cls]
        encoded = resolved.encode(value)
        return {
            _TYPE_CODEC_KEY: {
                "type": resolved.type_id,
                "value": _project(encoded, extra_allowlist, reg),
            }
        }
    if isinstance(value, _DeltaSnapshot):
        if not _allowlist_permits_delta_snapshot(extra_allowlist):
            raise TypeError(
                "_DeltaSnapshot is not JSON serializable: it is not in the "
                "serialization allowlist; use with_allowlist(...) to permit it"
            )
        return {
            _DELTA_SNAPSHOT_KEY: _project(value.value, extra_allowlist, reg)
        }
    if isinstance(value, Mapping):
        return {key: _project(item, extra_allowlist, reg) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_project(item, extra_allowlist, reg) for item in value]
    return value


def _project_delta(value: Any, extra_allowlist: Any) -> Any:
    """兼容包装：空登记表（= 2026-12-08 基线行为 · FR-119）。"""
    return _project(value, extra_allowlist, _EMPTY_REGISTRY)


def _rebuild_codec(wrapper: Any, reg: _Registry) -> Any:
    """``__type_codec__`` 包装 ⇒ 登记表重建（**受控反序列化** · 裁定 22）。

    * 畸形（内层非映射 / 键非恰 ``{type, value}`` / ``type`` 非 ``str``）⇒ ``ValueError``；
    * 未知 ``type_id``（含读侧实例未登记 · L-5）⇒ ``ValueError``（点名 ·
      **MUST NOT** 静默返回 dict · **MUST NOT** 按路径 import / ``eval`` / ``exec``）；
    * 解码器返回值 MUST 为登记 ``cls`` 的实例（否则 ``TypeError``）；
    * 解码器自身异常**原样传播**（MUST NOT 吞掉或降级为 dict）。
    """
    if not isinstance(wrapper, Mapping):
        raise ValueError("__type_codec__ wrapper inner value must be a mapping")
    keys = set(wrapper.keys())
    if keys != {"type", "value"}:
        raise ValueError(
            f"__type_codec__ wrapper must have exactly 'type' and 'value' keys, "
            f"got {sorted(keys)!r}"
        )
    type_id = wrapper["type"]
    if not isinstance(type_id, str):
        raise ValueError("__type_codec__ wrapper 'type' must be a str")
    resolved = reg.by_type_id.get(type_id)
    if resolved is None:
        raise ValueError(
            f"unknown registered type {type_id!r}: not registered on this saver; "
            "cannot deserialize (read side must register the same type_id)"
        )
    decoded_value = _rebuild(wrapper["value"], reg)
    result = resolved.decode(decoded_value)
    if not isinstance(result, resolved.cls):
        raise TypeError(
            f"decoder for registered type {type_id!r} returned "
            f"{type(result).__name__}, expected {resolved.cls.__name__}"
        )
    return result


def _rebuild(value: Any, reg: _Registry) -> Any:
    """JSON 形态 ⇒ 纯数据 / L1 对象（已登记类型 + ``_DeltaSnapshot`` 联合重建）。

    ⚠️ **已知边界**（K-17 / K-19 同款 · ``__interrupt__`` 先例）：用户数据恰含单键
    ``__type_codec__`` / ``__delta_snapshot__`` 的 dict 会被误重建 —— 保留键约定 ·
    不新增第二套转义机制。
    """
    if isinstance(value, Mapping):
        if len(value) == 1 and _TYPE_CODEC_KEY in value:
            return _rebuild_codec(value[_TYPE_CODEC_KEY], reg)
        if len(value) == 1 and _DELTA_SNAPSHOT_KEY in value:
            return _DeltaSnapshot(value=_rebuild(value[_DELTA_SNAPSHOT_KEY], reg))
        return {key: _rebuild(item, reg) for key, item in value.items()}
    if isinstance(value, list):
        return [_rebuild(item, reg) for item in value]
    return value


def _rebuild_delta(value: Any) -> Any:
    """兼容包装：空登记表（= 2026-12-08 基线行为 · FR-119）。"""
    return _rebuild(value, _EMPTY_REGISTRY)


def _reject_default(obj: Any) -> Any:
    """``json.dumps(default=...)`` —— 不可序列化 ⇒ ``TypeError``。"""
    raise TypeError(
        "payload is not JSON serializable: "
        f"{type(obj).__name__} is not a pure-data value"
    )


def dumps(obj: Any) -> str:
    """把**纯数据**编码为 JSON 字符串（不可序列化 ⇒ ``TypeError``）。"""
    return json.dumps(obj, ensure_ascii=False, default=_reject_default)


def encode_interrupt(interrupt: Interrupt, *, registry: Any = ()) -> dict[str, Any]:
    """``Interrupt`` ⇒ ``{"value", "id"}``（JSON 安全投影）。

    2026-12-20 增量：``value`` 走**通用投影**（``registry`` · 已登记类型嵌套载荷 ·
    裁定 22 · ``Interrupt → {"value","id"}`` 投影不变）；空 registry ⇒ 纯 JSON 快路径
    （FR-119）。
    """
    if not isinstance(interrupt, Interrupt):
        raise TypeError(
            f"__interrupt__ payload must be Interrupt, got {type(interrupt).__name__}"
        )
    reg = _resolve_codecs(registry)
    return {"value": _project(interrupt.value, (), reg), "id": interrupt.id}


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


def encode_task(task: PregelTask, *, registry: Any = ()) -> dict[str, Any]:
    """``PregelTask`` ⇒ JSON 安全投影。

    v1 持久化快照**不含**异常对象 / 子图状态 ⇒ ``error`` 与 ``state`` MUST 为
    ``None``（否则 ``TypeError``）；``result`` MUST 可 JSON 序列化。

    2026-12-20 增量：``result`` 与 ``interrupts`` 嵌套载荷走**通用投影**（``registry`` ·
    裁定 22）；空 registry ⇒ 纯 JSON 快路径（FR-119）。
    """
    if not isinstance(task, PregelTask):
        raise TypeError(
            f"tasks must contain PregelTask, got {type(task).__name__}"
        )
    if task.error is not None:
        raise TypeError("PregelTask.error must be None for a persisted snapshot")
    if task.state is not None:
        raise TypeError("PregelTask.state must be None for a persisted snapshot")
    reg = _resolve_codecs(registry)
    return {
        "id": task.id,
        "name": task.name,
        "path": list(task.path),
        "interrupts": [encode_interrupt(item, registry=registry) for item in task.interrupts],
        "result": _project(task.result, (), reg),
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


def encode_metadata(metadata: Mapping[str, Any], *, registry: Any = ()) -> str:
    """把 ``put`` 的 ``metadata`` 编码为 JSON（冻结字段按对象投影）。

    2026-12-20 增量：非冻结键 + 冻结字段嵌套载荷（``Interrupt.value`` /
    ``PregelTask.result``）走**通用投影**（``registry`` · 裁定 22）；``next`` /
    ``interrupts`` / ``tasks`` 自身投影不变；空 registry ⇒ 纯 JSON 快路径（FR-119）。
    """
    if not isinstance(metadata, Mapping):
        raise TypeError("metadata must be a Mapping")
    reg = _resolve_codecs(registry)
    projected: dict[str, Any] = dict(metadata)
    if "next" in projected:
        projected["next"] = list(projected["next"] or ())
    if "interrupts" in projected:
        projected["interrupts"] = [
            encode_interrupt(item, registry=registry)
            for item in _normalize_interrupts(projected["interrupts"])
        ]
    if "tasks" in projected:
        projected["tasks"] = [
            encode_task(item, registry=registry) for item in (projected["tasks"] or ())
        ]
    return dumps(_project(projected, (), reg))


def decode_metadata(raw: str, *, registry: Any = ()) -> dict[str, Any]:
    """JSON 字符串 ⇒ ``metadata`` 字典（``next`` / ``tasks`` / ``interrupts`` 重建）。

    2026-12-20 增量：整体先走**通用重建**（``registry`` · 已登记类型嵌套载荷重建 ·
    裁定 22），再重建冻结字段；空 registry ⇒ 纯 JSON 快路径（FR-119）。
    """
    reg = _resolve_codecs(registry)
    data = _rebuild(json.loads(raw), reg)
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
    values: Mapping[str, Any], *, extra_allowlist: Any = (), registry: Any = ()
) -> str:
    """把 ``values`` 编码为 JSON（标准 JSON 语义 · tuple → list）。

    2026-12-08 增量：``_DeltaSnapshot`` 走判别键投影（门禁 · 裁定 16）——
    清单内 ⇒ 编码；清单外 ⇒ ``TypeError``（零写入）；纯 JSON 集不受影响。

    2026-12-20 增量：``registry`` 已登记类型走通用投影（裁定 21 / 22 ·
    ``type(obj)`` 精确匹配 ⇒ ``__type_codec__`` 包装）；空 registry ⇒ 纯 JSON 快路径
    （FR-119）。
    """
    if not isinstance(values, Mapping):
        raise TypeError("values must be a Mapping")
    reg = _resolve_codecs(registry)
    return dumps(_project(dict(values), extra_allowlist, reg))


def decode_values(raw: str, *, registry: Any = ()) -> dict[str, Any]:
    """JSON 字符串 ⇒ ``values`` 字典（判别键 ⇒ ``_DeltaSnapshot`` / 已登记类型重建）。"""
    reg = _resolve_codecs(registry)
    data = json.loads(raw)
    if not isinstance(data, Mapping):
        raise TypeError("decoded values must be a JSON object")
    return dict(_rebuild(data, reg))


def encode_write_value(
    channel: str, value: Any, *, extra_allowlist: Any = (), registry: Any = ()
) -> str:
    """编码一条 pending write 的 ``value``（``__interrupt__`` 走 channel-aware；
    其余通道含 ``_DeltaSnapshot`` 判别键投影 · 门禁同 :func:`encode_values`）。

    2026-12-20 增量：``registry`` 已登记类型走通用投影（裁定 22 · 含
    ``__interrupt__`` 通道的 ``Interrupt.value`` 嵌套载荷）；空 registry ⇒ 纯 JSON
    快路径（FR-119）。
    """
    reg = _resolve_codecs(registry)
    if channel == _INTERRUPT_CHANNEL:
        items = _normalize_interrupts(value)
        return dumps([encode_interrupt(item, registry=registry) for item in items])
    return dumps(_project(value, extra_allowlist, reg))


def decode_write_value(channel: str, raw: str, *, registry: Any = ()) -> Any:
    """解码一条 pending write 的 ``value``（``__interrupt__`` 重建为 tuple；
    其余通道含判别键 ⇒ ``_DeltaSnapshot`` / 已登记类型重建）。"""
    reg = _resolve_codecs(registry)
    data = _rebuild(json.loads(raw), reg)
    if channel == _INTERRUPT_CHANNEL:
        return tuple(decode_interrupt(item) for item in (data or []))
    return data
