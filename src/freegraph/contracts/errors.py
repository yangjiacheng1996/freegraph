# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""freegraph 内核异常族 —— 本文件是该异常族的**唯一定义处**。

设计要点：

* 上层只捕获基类 :class:`FreegraphError` 即可兜住**全部**内核错误，
  无需逐个枚举子类（后续版本新增子类时，上层代码不必修改）。
* 基类名一旦冻结即**不得更改**；后续可**新增**子类，但基类名不变。
* 各子类暴露**结构化属性**（而非只给一段消息文本），
  上层取细节时**无须解析错误消息**。

本文件是内核异常族的唯一定义处；上层只捕获基类即可兜住全部内核错误；
后续可新增子类但基类名不得改。
"""

from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:  # pragma: no cover - 仅注解期 ⇒ 运行期零内部 import
    from freegraph.contracts.types import Interrupt


class FreegraphError(Exception):
    """freegraph 内核异常的**统一基类**。

    上层只需 ``except FreegraphError`` 即可兜住**全部**内核错误，
    无须逐个枚举子类——后续版本新增子类时，上层代码不必修改。

    刻意**不自定义** ``__init__``：它只做「类型锚点 + 统一捕获点」两件事，
    消息原样交给内置异常基类处理。

    基类名 ``FreegraphError`` 即**冻结面**，不得再改；
    后续可**新增**子类，但基类名不变。
    """


class InvalidUpdateError(FreegraphError):
    """节点返回了状态 schema 中**不存在**的 key。

    结构化属性：

    * ``invalid_keys`` —— 不认识的 key 列表（``tuple[str, ...]``，顺序保持）。

    错误消息**只是给人看的摘要**——上层取细节时 MUST NOT 需要解析消息，
    直接读 ``invalid_keys`` 即可。

    缺省摘要为**英文**（面向下游消费者与上游报错的逐条对照），
    且 MUST **点名**那些未知 key。
    """

    def __init__(
        self,
        invalid_keys: Iterable[str],
        *,
        message: str | None = None,
    ) -> None:
        self.invalid_keys: tuple[str, ...] = tuple(invalid_keys)
        super().__init__(
            message
            if message is not None
            else (
                "Invalid state update: unknown key(s) "
                f"{', '.join(repr(key) for key in self.invalid_keys)}"
            )
        )


class GraphRecursionError(FreegraphError):
    """图的**递归超限**。

    结构化属性：

    * ``recursion_limit`` —— 递归上限；
    * ``current_step`` —— 已达步数。

    错误消息**只是给人看的摘要**——上层取细节时 MUST NOT 需要解析消息。

    缺省摘要为**英文**，且 MUST 点名递归上限与已达步数。
    """

    def __init__(
        self,
        recursion_limit: int,
        current_step: int,
        *,
        message: str | None = None,
    ) -> None:
        self.recursion_limit = recursion_limit
        self.current_step = current_step
        super().__init__(
            message
            if message is not None
            else (
                "Graph recursion limit exceeded: "
                f"recursion_limit={self.recursion_limit}, "
                f"current_step={self.current_step}"
            )
        )


class GraphInterrupt(FreegraphError):
    """节点**主动中断**（**上游同款** · 2026-11-12 上游对齐 P3）。

    结构化属性：

    * ``payload`` —— 中断**序列**（``tuple[Interrupt, ...]``）· 一次异常可携带
      **多个**中断（上游同款 · 上游 ``langgraph/errors.py:102-107``
      的 ``GraphInterrupt(interrupts: Sequence[Interrupt] = ())``）
      ⇒ **C17** 的「元素须带 ``.value`` 与 ``.id``」由 ``Interrupt`` 承载
      （L1 的 ``Interrupt`` · 上游 ``langgraph/types.py:575-620`` 同款）。

    ⚠️ **异常实参**（``args[0]``）= 同一个中断序列（上游同款 · 上游把序列放进
    ``args[0]``）⇒ 两侧的取法都work。
    """

    def __init__(
        self,
        interrupts: "Sequence[Interrupt]" = (),
        *,
        message: str | None = None,
    ) -> None:
        self.payload: "tuple[Interrupt, ...]" = tuple(interrupts)
        # ⚠️ **上游同款**（上游 ``langgraph/errors.py:102-107``）：异常的**实参** = 中断序列
        # ⇒ ``exc.args[0]`` 就是**序列**（上游的取法）⇒ 附带 message 时作为**第二个**实参。
        if message is None:
            super().__init__(self.payload)
        else:
            super().__init__(self.payload, message)


class ParentCommand(FreegraphError):
    """**PARENT 命令载体** —— ``Command(graph=Command.PARENT)`` 的运行期载体。

    ⚠️ **2026-12-15 B27F1 增量（T035 · R-6 · 契约层 49 → 50 唯一计数变更）**：

    * 上游对位：``langgraph/errors.py:129`` ``ParentCommand(GraphBubbleUp)``
      （``args: tuple[Command]``）—— **结构 DIFF ② 登记**：freegraph 异常族
      无 ``GraphBubbleUp`` 家族 ⇒ ``ParentCommand ⊂ FreegraphError``
      （COMPAT :167 异常族判词保持 · 内核异常族兜住承诺）；
    * ``args[0]`` = 原 ``Command`` 对象（上游同款）· ``.command`` 便捷属性；
    * **载体级语义**（Q1 = A · 冻结裁定）：冒泡 + 父图寻址能力由 B27F1 提供；
      **claim/delivery 语义与端到端验收 = 步 23 B9F1**（本类只是载体信号 ·
      MUST NOT 携带投递含义 · COMPAT :164 语义段② 销账措辞 = 「载体级传播
      通道」）；
    * 触达面：**子图语境**节点返回 ``Command(graph=Command.PARENT)`` ⇒
      ``_normalize_command`` 改抬本类（上游 ``graph/state.py:1761`` 对位）；
      **根图语境 V-14 判词一字不改**（F-8 · 本类不触达）。
    """

    def __init__(self, command: Any) -> None:
        super().__init__(command)
        self.command = command


class NodeTimeoutError(FreegraphError):
    """**节点尝试超时** —— 上游对位（``langgraph/errors.py:190-237`` · B29F1 增量）。

    ⚠️ **不继承内置 ``TimeoutError``**（上游怪癖逐字照抄 · 原则 XI 纪律 ①）：内置
    ``TimeoutError`` 是 ``OSError`` 子类 ⇒ 会被 :func:`default_retry_on` 的排除清单
    排除 ⇒ 上游 docstring 逐字 "Does **not** inherit from the built-in
    `TimeoutError` (a subclass of `OSError`) so that the default `RetryPolicy`
    treats it as retryable"。⇒ 直接继承 ``FreegraphError``（≡ ``Exception``）⇒
    **默认可重试**（``FreegraphError`` 不在排除清单 12 类 · 结构性成立）。

    ⚠️ **不双继承 ``ValueError``**（否则破坏默认可重试性 · research R-5）。

    六字段同名同义（``node`` / ``timeout`` / ``run_timeout`` / ``idle_timeout`` /
    ``elapsed`` / ``kind``）+ idle / run 双消息模板**逐字**（上游 ``:213-231``
    对位）。⚠️ **本 feature 交付载体、不抛**（计时强制 = async 路径 · B30F1 承接 ·
    候选 ④ 裁决 A）；sync 拒绝 / 安全网抛的是内置 ``ValueError``（文案逐字 ·
    ``_internal/_timeout.py:7-27`` 对位 · 非本类）。
    """

    def __init__(
        self,
        node: str,
        elapsed: float,
        *,
        kind: Literal["idle", "run"],
        idle_timeout: float | None = None,
        run_timeout: float | None = None,
    ) -> None:
        if kind == "idle":
            if idle_timeout is None:
                raise ValueError("idle_timeout is required when kind='idle'")
            message = (
                f"Node '{node}' exceeded its idle timeout of "
                f"{idle_timeout:.3f}s without making progress "
                f"(elapsed: {elapsed:.3f}s)."
            )
            self.timeout: float = idle_timeout
        elif kind == "run":
            if run_timeout is None:
                raise ValueError("run_timeout is required when kind='run'")
            message = (
                f"Node '{node}' exceeded its run timeout of "
                f"{run_timeout:.3f}s (elapsed: {elapsed:.3f}s)."
            )
            self.timeout = run_timeout
        else:
            raise ValueError("kind must be 'idle' or 'run'")
        super().__init__(message)
        self.node = node
        self.elapsed = elapsed
        self.kind = kind
        self.idle_timeout = idle_timeout
        self.run_timeout = run_timeout


class NodeCancelledError(FreegraphError):
    """**节点体内自抛取消** —— 上游对位（``langgraph/errors.py:168`` · B30F1）。

    用户节点体自己 ``raise asyncio.CancelledError()``（``task.cancelling() == 0``）
    时由 async 执行层转换成本类 ⇒ 走**常规失败路径**（重试判定 / error_handler /
    快照）；框架自身的取消（兄弟失败传播 / 超时取消 · ``task.cancelling() >= 1``）
    **不转换**、原样传播。单参 ``node``（上游 ``NodeCancelledError(task.name)`` 同款）。
    """

    def __init__(self, node: str) -> None:
        super().__init__(f"Node '{node}' was cancelled from within its own body.")
        self.node = node


class InvalidNamespaceError(ValueError):
    """**非法命名空间** —— Store 寻址校验失败（B31F1 · C20 数据面）。

    上游对位：``langgraph/store/base/__init__.py:540-541``
    ``class InvalidNamespaceError(ValueError)`` —— **继承族逐字上游**：
    直接继承内置 ``ValueError`` · **不进** :class:`FreegraphError` 家族
    （上游同款归属 · 拆分登记：freegraph 异常族的「上层兜底」语义不覆盖 store 面）。

    校验 5 规则母版 = 上游 ``_validate_namespace``（``store/base/__init__.py:1263-1284``
    · 文案逐字对位 · **仅 ``put`` 路径调用**（:919）—— get / search / delete /
    list_namespaces / batch 直落不校验（B31F1 校验矩阵 Q-4 · D-08 钉死）：

    1. 空 namespace ⇒ ``"Namespace cannot be empty."``
    2. 非 str 元素 ⇒ ``"Invalid namespace label '{label}' found in {namespace}.
       Namespace labels must be strings, but got {type}."``
    3. 元素含 ``'.'`` ⇒ ``"...Namespace labels cannot contain periods ('.').\"``
    4. 空串元素 ⇒ ``"Namespace labels cannot be empty strings. Got {label} in {namespace}"``
    5. 首段 = ``"langgraph"`` 保留字 ⇒ ``'Root label for namespace cannot be
       "langgraph". Got: {namespace}'``
    """
