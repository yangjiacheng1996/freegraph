# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""消息类型面 + 归约器 —— **L1 契约层**（B2F2 增量 · 2026-12-06）。

**上游 ``langgraph/graph/message.py`` 单模块结构的精确镜像**（原则 XI ①「逐字照抄
含命名/结构」）：``Message`` / ``RemoveMessage`` / ``REMOVE_ALL_MESSAGES`` /
``add_messages`` / ``MessagesState`` 同模块承载。

**R2 裁决**（2026-12-06 · 发起者当场追认 · 详见
``harness/verification/B2F2/manual-verification.md`` §7.2）：``add_messages`` 与载体
同模块落 **L1**——原「类型 L1 / 行为 L2」两层分置与 SC-201（注解须静态持有函数
对象）× ARCH-1（L1 零内部 import）**联合不可满足**；``add_messages`` 是**纯函数**
（零运行时上下文 · ``interrupt`` 须 L2 的理由对其不成立）。**公开出口仍仅门面**：
``add_messages`` **不进** ``contracts.__all__``（G7 清单当时 27 不变 · ⚠️ 现行为 **29**
（B7F3 增量 +`Runtime` / `ExecutionInfo`）· `add_messages` 仍**不进**清单）。

**零依赖红线**（宪法 v1.7.0 / v1.17.0 · spec 增量 FR-207）：仅标准库
（``typing`` / ``dataclasses`` / ``uuid``）· MUST NOT 照抄上游 ``message.py:14-22``
的 ``langchain_core.messages`` 硬 import（原则 XI「只抄行为面，不抄依赖」）·
**零 freegraph 内部 import**（ARCH-1 · L1 规则）。

**鸭子放行**（增量 Q1 · 18 项覆盖表 #11「freegraph 不需要懂消息类型」· 宪法原则
II）：用户环境的 langchain 消息对象（``AIMessage`` / ``HumanMessage`` 等）**原样
流转**——归约的关键判定 = ``.id`` 的可读 / 可写（上游的合并 / id 赋值 / 删除语义
同样只依赖 ``.id`` · ``message.py:202-233`` · 2026-12-06 实测）。
"""

import uuid
from dataclasses import dataclass
from typing import Annotated, Any, Protocol, TypedDict


class Message(Protocol):
    """消息载体的**鸭子协议**（最小：只声明 ``id`` · research D-24）。

    **运行期不强制**（非 ``runtime_checkable`` · 鸭子属性访问）——类型检查交给
    用户的 IDE / mypy；用户环境的 langchain 消息对象（有 ``.id``）**结构兼容**、
    原样流转。``RemoveMessage``（``id: str``）亦结构兼容（``str`` ⊑ ``str | None``）。
    """

    id: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class RemoveMessage:
    """删除语义的**最小载体**（单字段 ``id`` · research D-25）。

    上游对位 = ``langchain_core.messages.RemoveMessage``（pydantic 模型 · 6 字段）
    ——freegraph 零依赖版取**最小载体**（删除语义只读 ``.id``；上游其余 5 个字段
    均有缺省且不参与判定）。``frozen``（值对象）· ``kw_only``（契约层 dataclass
    惯例 · 上游 pydantic 模型亦不接受位置构造）· **显式不可哈希**（上游
    ``BaseModel`` 默认不可哈希 · 实测 + ``ChannelSpec`` / ``SchemaSpec`` 纪律同构）。

    构造：``RemoveMessage(id="1")`` / ``RemoveMessage(id=REMOVE_ALL_MESSAGES)``。
    """

    id: str

    __hash__ = None


REMOVE_ALL_MESSAGES = "__remove_all__"
"""全删 sentinel（上游 ``langgraph/graph/message.py:38`` **逐字** · research D-26）。"""


def _is_remove_message(message: Any) -> bool:
    """删除判定面（research D-25 · 增量 Q1 ①「实施轮冻结」的初版口径）：

    * **主判**：``isinstance``（freegraph 内置载体）；
    * **辅判**：上游载体的**名字级鸭子**（``type(m).__name__ == "RemoveMessage"``
      ——零依赖红线不可 import langchain 载体 ⇒ 只能名字级判定；用户环境的
      ``langchain_core`` ``RemoveMessage`` 对象由此**鸭子放行**并享受删除语义。
      误报边界（用户自定义同名类）由实施轮差分钉死并登记）。
    """
    return isinstance(message, RemoveMessage) or type(message).__name__ == "RemoveMessage"


def _validate_messages(messages: Any) -> None:
    """鸭子校验：元素 MUST 有**可读的 ``.id``**（归约的关键判定 · D-24）。

    无 ``.id`` 的形态（dict / ``(role, content)`` 元组 / 无属性对象等）⇒ **显式
    ``TypeError``**（fail-fast · 零新增公开错误类型 · research D-29）——上游经
    ``convert_to_messages`` 把消息样表示 coerce 成消息（``message.py:193-201``）·
    freegraph 零依赖版 **MUST NOT 照抄**该转换 ⇒ 此类形态显式失败（判词 DIFF ·
    能力缺位 · 理由 = 零依赖红线）。
    """
    for m in messages:
        if not hasattr(m, "id"):
            raise TypeError(
                "add_messages 只接受带可读 `.id` 属性的消息对象（鸭子放行 · "
                f"freegraph 不需要懂消息类型）；收到无 `.id` 的 "
                f"{type(m).__name__!r} —— 消息样表示（dict / 元组）不照抄上游"
                "（零依赖红线 · research D-29 · 判词 DIFF）"
            )


def add_messages(
    left: list[Message] | Message,
    right: list[Message] | Message,
) -> list[Message]:
    """消息归约器（上游 ``langgraph/graph/message.py:61,187-244`` 同款 · 语义 ①–⑤ 逐字）。

    语义（上游锚点 2026-12-06 核实 · 差分对跑见
    ``tests/differential/test_b2f2_messages_parity.py``）：

    ① 默认 **append-only**（``right`` 的新消息追加到 ``left`` 尾部 · ``:215-234``）；
    ② **同 ``id`` 替换**（含**撤销删除标记**——``right`` 中同 id 的真实消息替换
      既有项并撤销其删除标记 · ``:220-225``）；
    ③ 无 ``id`` 的消息**就地赋 ``str(uuid.uuid4())``**（``left`` / ``right`` 两侧
      都赋 · **突变用户原对象** · 怪癖照抄 · 原则 XI ②「MUST NOT 顺手优化上游
      怪癖」· ``:202-208``）；
    ④ ``left`` / ``right`` 支持**单个 Message**（非 list ⇒ coerce 成 1 元素 list ·
      ``:188-192``）；
    ⑤ **删除语义**：``RemoveMessage(id=X)`` 删 X（``:221-222,234``）；
      ``RemoveMessage(id=REMOVE_ALL_MESSAGES)`` ⇒ 返回 ``right[idx+1:]``
      （``:209-213``）；**删除不存在的 id ⇒ ``ValueError``**（文案上游逐字 ·
      ``:227-230``）。

    **显式失败面**（research D-29 · 内置 ``TypeError`` · MUST NOT 静默）：
    消息样表示（dict / ``(role, content)`` 元组）等无 ``.id`` 的形态 ·
    ``format=`` 关键字（两参签名 ⇒ 非预期关键字 · 上游该功能自身也要求另装
    langchain-core）· 零参 / 单参调用（**无包装器** · 上游 ``:41-58`` 的 curry
    语义不照抄 —— ``partial`` 分支是 ``format`` 预绑定的载体 · research D-28）。

    **纯函数**：零 I/O · 零环境变量 · 不出站（FR-014 同向）。
    """
    # ④ 单个 Message coerce（上游 :188-192 逐字）
    if not isinstance(left, list):
        left = [left]  # type: ignore[assignment]
    if not isinstance(right, list):
        right = [right]  # type: ignore[assignment]

    # 鸭子校验（D-29：无 .id 的形态 ⇒ 显式 TypeError · MUST NOT 静默）
    _validate_messages(left)
    _validate_messages(right)

    # ③ 无 id ⇒ 就地赋裸 uuid4（上游 :202-208 · left / right 两侧 · 怪癖照抄）
    #    ⑤ 全删 sentinel 检测与 id 赋值同循环（上游 :206-210 同款顺序 · 含
    #    「sentinel 之后的消息也先被赋 id 再随全删分支丢弃」的怪癖）
    remove_all_idx: int | None = None
    for m in left:
        if m.id is None:
            m.id = str(uuid.uuid4())
    for idx, m in enumerate(right):
        if m.id is None:
            m.id = str(uuid.uuid4())
        if _is_remove_message(m) and m.id == REMOVE_ALL_MESSAGES:
            remove_all_idx = idx

    if remove_all_idx is not None:
        return right[remove_all_idx + 1 :]

    # ①②⑤ merge 主体（上游 :215-234 逐字）
    merged = list(left)
    merged_by_id: dict[Any, int] = {m.id: i for i, m in enumerate(merged)}
    ids_to_remove: set[Any] = set()
    for m in right:
        existing_idx = merged_by_id.get(m.id)
        if existing_idx is not None:
            if _is_remove_message(m):
                ids_to_remove.add(m.id)
            else:
                ids_to_remove.discard(m.id)
                merged[existing_idx] = m
        else:
            if _is_remove_message(m):
                raise ValueError(
                    f"Attempting to delete a message with an ID that doesn't exist ('{m.id}')"
                )
            merged_by_id[m.id] = len(merged)
            merged.append(m)
    merged = [m for m in merged if m.id not in ids_to_remove]
    return merged


class MessagesState(TypedDict):
    """预置消息 schema（**C1 预置样例** · 上游 ``message.py:372-373`` 同款）。

    注解**静态可解析**（R2）：``add_messages`` 与 ``MessagesState`` **同模块** ⇒
    类定义时注解直接持有函数对象（SC-201 的 ``is`` 判据成立 · 无需跨层 import ·
    无字符串前向引用 · 无运行期补丁）。

    形态天然落在 B4F1 增量后的 ``parse_state_schema`` 接受面内（「是类 + 有
    ``__annotations__``」· ``src/freegraph/runtime/schema.py:259`` · 已实证 ·
    schema 侧零改动）。与上游的差异（登记进兼容矩阵）：``typing.TypedDict``
    （上游 ``typing_extensions``）+ 元素类型 = freegraph 内置载体 ``Message``
    （上游 ``AnyMessage`` 是 langchain_core 类联合 · 零依赖红线不可照抄）。
    """

    messages: Annotated[list[Message], add_messages]
