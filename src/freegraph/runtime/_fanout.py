# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **动态 fan-out 内部形状与校验** —— 属 **B11F1**（私有模块）。

本模块承载 ``Send`` 的**运行期语义**所需的内部形状、校验与任务构造：

* :class:`_FanOutTask` —— **一个** ``Send`` 对应的任务（目标 + 逐字入参 + 序号 +
  载体标志 + **timeout**）；
* :class:`_FanOut` —— **一个产生者任务**的 fan-out 载荷（``producer`` + tasks +
  聚合载体标志 + **producer_task_id**）；
* :data:`TaskId` —— 本轮任务的**规范序号**（``int`` · 0 起）；
* :func:`make_fanout` / :func:`validate_send` / :func:`renumber_fanout`；
* :func:`encode_fanout` / :func:`decode_fanout` —— 调度账本的纯数据编解码；
* :func:`_describe_fanout` / :func:`_project_arg` / :func:`_project_timeout`
  —— **导出描述符**（B11F1 delta · spec §C）与 ``arg`` 的 best-effort JSON-safe
  投影（FR-030 · §C.2）。

⚠️ **timeout 只携带、不执行**：fan-out 任务把 ``Send.timeout`` 带入任务元数据 /
导出描述符（键恒在 · ``null`` = 未提供 · **不静默丢**）；但**计时 / 取消 / 回退
目标节点策略**等**执行**归 **B29F1**（GAP-1）—— 在 B29F1 落地前传入 ``timeout``
**不会**让任务提前超时。

**契约权威**：``specs/b11f1-send-fanout/contracts/send-contract.md`` 与
``specs/b11f1-send-fanout/data-model.md`` §3.1 / §5 / §8。

⚠️ **2026-12-13 B29F1 销账**（拆分而不删 · N-9）：上方「timeout 只携带、
不执行」的**拒绝面**已兑现 —— T046：``task_timeouts`` 平行数组承载 +
生效解析（Send > 节点 · 上游 ``_algo.py:1104``）+ ``_inner`` 运行期安全网
``ValueError``（先于重试循环 · 上游 ``_retry.py:580-583`` 同款）；
**计时 / 取消**面仍归 **B30F1**（native-async · X-03 留档）。

**依赖纪律**：只依赖标准库与 L1 的 ``freegraph.contracts`` ⇒ 零第三方依赖。
**本模块私有** ⇒ 不进 ``freegraph.runtime.__all__``。
"""

from __future__ import annotations

import math
import warnings
from collections.abc import Container, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import timedelta
from typing import Any

from freegraph.contracts.types import Command, Send, TimeoutPolicy

from ._ns import is_nested  # B27F1 · T036：V-20 子图语境通道判据

__all__: list[str] = []

#: 本轮任务的**规范序号**（0 起 · ``int`` 字典序即 TaskId 序）。
TaskId = int

_START_MARKER = "__start__"
_END_MARKER = "__end__"
_PARENT = Command.PARENT

#: ``arg`` 投影的**深度上限**（FR-030 · 超限 ⇒ ``repr`` 兜底）。
_MAX_PROJECTION_DEPTH = 32


@dataclass(frozen=True, slots=True)
class _FanOutTask:
    """一个 fan-out 任务（**一个** ``Send`` ⇒ **一个**任务）。

    ``timeout``（2026-12-04 delta）—— 原样携带 ``Send.timeout``；``None`` =
    未提供（**不静默丢** · 描述符里键恒在 · 值为 ``null``）。**执行**归 B29F1
    （⚠️ 2026-12-13 销账：拒绝面已兑现 · T046 安全网 · 计时/取消仍归 B30F1）。

    ``task_key``（**2026-12-16 增量** · B10F1 W2 / FR-027 · 拆分而不删）——
    **挂起轮的任务级键**（``f"{target}:{TaskId}"``）；``None`` = 常规在途载荷
    （键 = 位置式派生 · 既有语义不变）。**唯一生产点** = 挂起轮对被中断
    fan-out 实例的**账本回填**（``superstep._refill_interrupted_fanout``）
    ⇒ 恢复轮按**显式键**重建（与 pending 留痕的 ``task_id`` 对位 ⇒
    E-35 的 ``KeyError`` 与参数丢失双修复）。零存量 ⇒ 编解码自由扩展。
    """

    target: str
    arg: Any
    index: int
    suppresses_static: bool
    timeout: TimeoutPolicy | None = None
    task_key: str | None = None


@dataclass(frozen=True, slots=True)
class _FanOut:
    """一个**产生者任务**的 fan-out 载荷（键 = 产生者 TaskId）。

    ``producer_task_id``（2026-12-04 delta · FR-028）—— **产生者任务**的持久化
    ``task_id``（标准任务 = 节点名；fan-out 任务 = ``f"{节点名}:{TaskId}"``；
    ``START`` = ``"__start__"``）。产生轮由 ``task_key`` 捕获并存入；下一轮
    **直接读取** · **MUST NOT** 仅凭 ``producer`` 节点名 + TaskId 重新推导。
    """

    producer: str
    tasks: tuple[_FanOutTask, ...]
    suppresses_static: bool
    producer_task_id: str = ""


def validate_send(send: Any, node_names: Container[str], producer: str) -> None:
    """校验一个 ``Send`` 的目标（V-17…V-21）· **产生轮立即失败**。"""
    if not isinstance(send, Send):
        raise TypeError(
            f"Node {producer!r} returned a non-Send fan-out element: "
            f"{type(send).__name__} (V-15)"
        )
    node = send.node
    if not isinstance(node, str):
        raise TypeError(
            f"Send.node must be str, got {type(node).__name__} (V-17)"
        )
    if node == "":
        raise ValueError("Send.node must not be empty (V-18)")
    if node == _PARENT:
        # ── B27F1 · T036（R-6⑥ · I1 · Q1 = A · 拆分而不删）：**子图语境**
        # ⇒ V-20 blanket 拒绝不再触发（「不再 blanket 拒绝」通道 = 落入
        # 下方 V-19 未知目标显式失败 · freegraph 对 Send 目标的既有更严
        # 基线保持 · 上游对位 = warning + ignore · 探针 D-13 2026-12-15
        # 实证 · 判词 DIFF 登记）；**根语境判词不改** —— V-20 raise 保持 ·
        # 文案指针修正（「归 B27F1（当前未实现）」⇒ 语义归 B9F1 · 载体
        # 已由 B27F1 交付）。claim/delivery = 步 23 B9F1（MUST NOT 越界）。──
        if not is_nested():
            # FR-031 / SC-028：点名承接方 · **MUST NOT** 出现「v2」
            raise NotImplementedError(
                "Send.node == Command.PARENT ('__parent__') is not supported "
                "in this version: Command.PARENT 语义兑现归 B9F1（步 23 · "
                "运行期载体已由 B27F1 交付）(V-20)"
            )
        # 子图语境：落入 V-19（"__parent__" 不在节点表 ⇒ 显式失败）
    if node in (_START_MARKER, _END_MARKER):
        raise ValueError(
            f"Send.node {node!r} is a sentinel, not a callable node (V-21)"
        )
    if node not in node_names:
        raise ValueError(
            f"节点 {producer!r} 的 Send 指向了不存在的节点 {node!r} (V-19)"
        )


def make_fanout(
    producer: str,
    sends: Iterable[Any],
    node_names: Container[str],
    *,
    suppresses_static: bool,
) -> tuple[_FanOutTask, ...]:
    """把一串 ``Send`` 归一为**逐任务的** fan-out 任务（保序 · 逐字入参）。

    ``index`` = 载荷内 **``Send`` 序号**（0 起 · 不含 ``goto`` 里的节点名）；
    产生者结果若由多条 ``Command`` 聚合而成，**MUST** 再经
    :func:`renumber_fanout` 在**整个 producer 结果**上统一重编号（FR-028）。
    """
    tasks: list[_FanOutTask] = []
    for index, send in enumerate(sends):
        validate_send(send, node_names, producer)
        tasks.append(
            _FanOutTask(
                target=send.node,
                arg=send.arg,
                index=index,
                suppresses_static=suppresses_static,
                timeout=send.timeout,
            )
        )
    return tuple(tasks)


def renumber_fanout(
    tasks: Iterable[_FanOutTask],
) -> tuple[_FanOutTask, ...]:
    """在**整个 producer 结果**上把 ``index`` 统一重编号为 0..N-1（FR-028）。

    ⚠️ 命令列表里多条 ``Command`` 各自产出 fan-out 时，各条的 ``index`` 都从 0
    起 ⇒ 聚合后**必须**整体重编号（``send_index`` 只计 ``Send`` 元素 · 全载荷
    唯一）。既有顺序（产生者任务序 → 载荷内 ``Send`` 序）**保持不变**。
    """
    return tuple(
        replace(task, index=index) for index, task in enumerate(tasks)
    )


def _projection_seconds(value: float | timedelta | None) -> float | None:
    """把 ``timedelta`` 归一为 float 秒（导出投影用 · 非校验语义）。"""
    if value is None:
        return None
    if isinstance(value, timedelta):
        return value.total_seconds()
    return value


def _project_timeout(policy: TimeoutPolicy | None) -> dict[str, Any] | None:
    """``TimeoutPolicy`` → 纯 dict（§C.3）；``None`` → ``None``（**键恒在**）。"""
    if policy is None:
        return None
    return {
        "run_timeout": _projection_seconds(policy.run_timeout),
        "idle_timeout": _projection_seconds(policy.idle_timeout),
        "refresh_on": policy.refresh_on,
    }


def _decode_timeout(raw: Any) -> TimeoutPolicy | None:
    """编码 dict → ``TimeoutPolicy``（解码宽容 · 形状损坏 ⇒ ``None`` · 不伪造）。

    ⚠️ ``TimeoutPolicy`` 构造**不做值校验**（契约层「只注解、不校验」）⇒ 这里
    无需 try/except；形状损坏（非 mapping）⇒ ``None``（**不伪造** · FR-028）。
    """
    if raw is None or not isinstance(raw, Mapping):
        return None
    return TimeoutPolicy(
        run_timeout=raw.get("run_timeout"),
        idle_timeout=raw.get("idle_timeout"),
        refresh_on=raw.get("refresh_on", "auto"),
    )


def _safe_repr(value: Any) -> str:
    """``repr`` 兜底；``repr`` 本身抛错 ⇒ ``<类型名>``（FR-030）。"""
    try:
        return repr(value)
    except Exception:  # noqa: BLE001
        return f"<{type(value).__name__}>"


def _project_arg(value: Any, _depth: int = 0, _seen: tuple[int, ...] = ()) -> Any:
    """``arg`` 的 **best-effort JSON-safe 投影**（FR-030 · §C.2 · 确定性优先级）。

    ① ``None`` / ``bool`` / ``int`` / ``str`` / 有限 ``float`` ⇒ 原值；
    ② 非有限 ``float`` ⇒ ``"NaN"`` / ``"Infinity"`` / ``"-Infinity"``；
    ③ 有可调用 ``to_jsonable()`` ⇒ 调用后递归投影（异常 ⇒ ``repr``）；
    ④ ``Mapping`` ⇒ ``dict``（键转 ``str`` · 冲突按插入序后者覆盖）；
    ⑤ ``list`` / ``tuple`` ⇒ 保序 ``list``；``set`` / ``frozenset`` ⇒ 按
      ``(type 名, repr)`` 排序的 ``list``；
    ⑥ 其余（含 dataclass / bytes / 自定义对象 / 循环引用 / 超深）⇒ ``repr``。

    ⚠️ **只作用于导出副本**：运行期 ``arg`` 仍是原对象、逐字传给目标节点；
    任何异常 / 超深 / 循环 ⇒ ``repr`` 兜底 · **MUST NOT** 抛错中断导出。
    """
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if math.isnan(value):
            return "NaN"
        if math.isinf(value):
            return "Infinity" if value > 0 else "-Infinity"
        return value
    if _depth >= _MAX_PROJECTION_DEPTH:
        return _safe_repr(value)
    if isinstance(value, (Mapping, list, tuple, set, frozenset)):
        marker = id(value)
        if marker in _seen:
            return _safe_repr(value)
        _seen = _seen + (marker,)
    to_jsonable = getattr(value, "to_jsonable", None)
    if callable(to_jsonable):
        try:
            return _project_arg(to_jsonable(), _depth + 1, _seen)
        except Exception:  # noqa: BLE001
            return _safe_repr(value)
    if isinstance(value, Mapping):
        projected: dict[str, Any] = {}
        try:
            for key, item in value.items():
                projected[str(key)] = _project_arg(item, _depth + 1, _seen)
        except Exception:  # noqa: BLE001
            return _safe_repr(value)
        return projected
    if isinstance(value, (list, tuple)):
        try:
            return [_project_arg(item, _depth + 1, _seen) for item in value]
        except Exception:  # noqa: BLE001
            return _safe_repr(value)
    if isinstance(value, (set, frozenset)):
        try:
            ordered = sorted(
                value, key=lambda item: (type(item).__name__, _safe_repr(item))
            )
            return [_project_arg(item, _depth + 1, _seen) for item in ordered]
        except Exception:  # noqa: BLE001
            return _safe_repr(value)
    return _safe_repr(value)


def _describe_fanout(
    *,
    producer_task_id: str,
    producer_node: str,
    target: str,
    send_index: int,
    timeout: TimeoutPolicy | None,
    arg: Any,
) -> dict[str, Any]:
    """构造 fan-out 任务的**规范描述符**（spec §C.1 · 5 必需键 + 可选 ``producer_node``）。

    ⚠️ ``arg`` 是 **best-effort 投影**（:func:`_project_arg`）· **不是**运行期
    原对象；``timeout`` 键**恒在**（``null`` = 未提供 · I-EXPORT-2）。
    """
    return {
        "producer_task_id": producer_task_id,
        "producer_node": producer_node,
        "target": target,
        "send_index": send_index,
        "timeout": _project_timeout(timeout),
        "arg": _project_arg(arg),
    }


def encode_fanout(fanout: Mapping[TaskId, _FanOut]) -> dict[str, Any]:
    """把 fan-out 账本编码为**纯数据**（JSON 可序列化 · F-3）。

    外层 key = ``str(TaskId)``（JSON 对象的 key 只能是字符串）；``arg`` **原样**
    保存 ⇒ 非 JSON 兼容对象的持久化失败面归 B14F1（DR-01）；
    ``producer_task_id`` / ``timeout``（2026-12-04 delta · FR-028）**必须**保留
    （``timeout`` 缺键 ⇒ ``None`` · **不伪造**）。
    """
    return {
        str(producer_id): {
            "producer": payload.producer,
            "producer_task_id": payload.producer_task_id,
            "suppresses_static": payload.suppresses_static,
            "tasks": [
                {
                    "target": task.target,
                    "arg": task.arg,
                    "index": task.index,
                    "suppresses_static": task.suppresses_static,
                    "timeout": _project_timeout(task.timeout),
                    # 2026-12-16 增量（FR-027）：挂起轮回填的显式任务级键
                    # （None = 常规在途 · 键恒在 ⇒ 解码侧免探测）
                    "task_key": task.task_key,
                }
                for task in payload.tasks
            ],
        }
        for producer_id, payload in fanout.items()
    }


def decode_fanout(data: Mapping[str, Any] | None) -> dict[Any, _FanOut]:
    """还原 fan-out 账本（缺键宽容 · 外层 key 能转 ``int`` 则转）。

    防御性解码：单个载荷形状损坏 ⇒ 跳过该条，不因**旧快照 / 手工数据**阻断恢复。

    ⚠️ **旧快照解码宽容**（FR-028 · 2026-12-04 修复轮 Q7）：缺 ``producer_task_id``
    （或非 ``str``）的**旧载荷** ⇒ **跳过该 ``_FanOut`` 条目（其全部 tasks 不
    恢复）并 ``warnings.warn`` 记录诊断**；**MUST NOT** 因旧快照阻断恢复 ·
    **MUST NOT** 伪造新值。该宽容**只限解码** —— 新生成描述符 / 导出副本仍
    MUST 携带该键（V-23）。
    """
    restored: dict[Any, _FanOut] = {}
    for raw_key, raw in (data or {}).items():
        if not isinstance(raw, Mapping):
            continue
        producer_task_id = raw.get("producer_task_id")
        if not isinstance(producer_task_id, str):
            warnings.warn(
                "Skipping legacy fan-out payload without producer_task_id "
                "(B11F1 FR-028 compatibility rule)",
                RuntimeWarning,
                stacklevel=2,
            )
            continue
        try:
            producer_id: Any = int(raw_key)
        except (TypeError, ValueError):
            producer_id = raw_key
        tasks: list[_FanOutTask] = []
        for item in raw.get("tasks") or ():
            if not isinstance(item, Mapping):
                continue
            target = item.get("target")
            if not isinstance(target, str):
                continue
            tasks.append(
                _FanOutTask(
                    target=target,
                    arg=item.get("arg"),
                    index=int(item.get("index", len(tasks))),
                    suppresses_static=bool(
                        item.get(
                            "suppresses_static",
                            raw.get("suppresses_static", False),
                        )
                    ),
                    timeout=_decode_timeout(item.get("timeout")),
                    # 2026-12-16 增量：缺键宽容（旧数据 / 手工数据 ⇒ None =
                    # 常规在途 · 位置式键 · 与既有语义一致 · MUST NOT 警告）
                    task_key=(
                        item.get("task_key")
                        if isinstance(item.get("task_key"), str)
                        else None
                    ),
                )
            )
        restored[producer_id] = _FanOut(
            producer=str(raw.get("producer", "")),
            tasks=tuple(tasks),
            suppresses_static=bool(raw.get("suppresses_static", False)),
            producer_task_id=producer_task_id,
        )
    return restored
