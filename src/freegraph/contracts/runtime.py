# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""freegraph 契约层的**节点签名注入类型**（``Runtime`` / ``ExecutionInfo``）。

**属 B7F3 增量（2026-12-09 · 裁定 17–21 · DD-13 钉死）**——与上游公开模块
``langgraph.runtime`` **同层同位**（上游两者均可从 ``langgraph.runtime`` import ·
不进上游顶层导出 · U-9 实测 ``hasattr(langgraph, "Runtime") == False`` ⇒ freegraph
门面 ``freegraph.graph`` **不转出** · 用户使用 ``from freegraph.contracts import Runtime``）。

* :class:`ExecutionInfo` —— 只读运行现场信息（上游 ``runtime.py:27-52`` 对位 ·
  frozen + slots 同款 · 七字段同名）；
* :class:`Runtime` —— 节点签名注入载体（上游 ``runtime.py:125`` 对位 ·
  frozen + slots + kw_only 同款 · **5 访问器**同名同义）。

**注入机制**（FR-107 · 上游同款签名检测 · U-6/U-8）：节点函数声明名为 ``runtime``
的参数（形态 ∈ ``(POSITIONAL_OR_KEYWORD, KEYWORD_ONLY)``）⇒ 每次执行收到
:class:`Runtime` **整对象**；**类型注解不参与匹配**（上游 ``ANY_TYPE`` 怪癖照抄 ·
``_internal/_runnable.py:214-218``）。接线落点 = ``_stategraph.py`` 的
``_wrap_node_action`` 加性扩展（DD-14）· 运行现场经 L2 ``_EXECUTION_INFO``
contextvar 在任务执行现场绑定（T058）。

⚠️ **不交付** ``heartbeat`` / ``server_info`` / ``control``（**X-7** · DIFF 能力边界 ·
上游多出的三项是**平台向 /「付费专用」字段**（``runtime.py:230-233`` docstring 实证）⇒
交付它们违反本项目「全免费」宗旨 · 裁定 18 · owner 参照 COMPAT 覆盖表 → **B31F1 /
B34F1**（平台化立项时核对））⇒ 节点访问 ``runtime.heartbeat`` = ``AttributeError``
（**能力缺口 · 非假效果** · MUST NOT 补恒假实现）。

**零依赖红线**（FR-106）：本模块**零** freegraph 内部层 import（仅包内 ``.types``）·
**零**第三方 import（仅标准库）⇒ 契约层仍可被外部项目单独消费（ARCH-2）；
**MUST NOT** import ``BaseStore`` 或任何上游类型（``store`` 用 ``Any`` 注解 · 恒
``None`` —— B17 ``Store`` 已砍 · 形状兼容：节点 ``if runtime.store:`` 恒 falsy · 安全）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .types import StreamWriter


def _no_op_heartbeat() -> None:
    """``Runtime.heartbeat`` 的缺省 no-op（上游 ``runtime.py:110`` 同款）。

    ⚠️ **2026-12-18 B30F1 增量（Q1=A · 拆分而不删）**：``heartbeat`` 由「X-7 不交付」
    改判为**交付**——上游实测缺省即 ``_no_op_heartbeat``（免费 no-op 进度信号 ·
    非平台付费面）⇒ 用于 ``TimeoutPolicy(refresh_on="heartbeat")`` 的 idle 时钟
    手动刷新（计时尝试外 no-op）；``server_info`` / ``control`` 维持不交付。
    """


@dataclass(frozen=True, slots=True)
class ExecutionInfo:
    """**只读运行现场信息** —— 当前 thread / run / node 执行的元数据。

    上游对位：``langgraph/runtime.py:27-52``（frozen dataclass + ``slots=True``
    同款 · 七字段**同名**）· 载体映射 = research **DD-16**（真实填充 ×3 ·
    常量 / ``None`` ×4 + L-1/L-2/L-3 登记）。

    ============================= ================ ============================
    字段                            类型             处置（v1）
    ============================= ================ ============================
    ``checkpoint_id``              ``str | None``   **真实填充**（运行现场取 ·
                                                    未挂 checkpointer ⇒ ``None``；
                                                    上游为必填 ``str``）
    ``checkpoint_ns``              ``str``          **真实填充**（任务级全链 ns ·
                                                    **L-1 已兑现 2026-12-15
                                                    B27F1**：根节点 = ``'节点名:
                                                    task-id段'`` 非空 · 子图节点
                                                    = 全链 · P-EI 实测。历史：
                                                    原常量 ``""``（无 ns 载体 ·
                                                    L-1 → B27F1 登记））
    ``task_id``                    ``int | None``   **真实填充**（freegraph
                                                    ``TaskId`` = ``int`` · 上游为
                                                    ``str`` · 类型适配 = 载体驱动）
    ``thread_id``                  ``str | None``   **真实填充**（无会话 ⇒ ``None``
                                                    · 上游同款语义）
    ``run_id``                     ``str | None``   恒 ``None``（运行期忽略 ·
                                                    **L-2 → B16F1** 填充）
                                                    ⚠️ **2026-12-11 B16F1 增量
                                                    （FR-032 · L-2 兑现 · 拆分而不删）
                                                    ：已真实填充** = 当前 run 的
            run_id（stream 层 per-call 自生成 · 与信封 / span / 快照 metadata
            同源单 join 键 · 裁定 13 · X-07：``RunConfig.run_id`` 维持忽略）；
            无 run 上下文 ⇒ ``None``
    ``node_attempt``               ``int``          常量 ``1``（无重试载体 ·
                                                    **L-3** · ``retry_policy``
                                                    能力缺口 · B2F1 登记）
                                                    ⚠️ **2026-12-12 B29F1 增量
                                                    （L-3 销账 · 拆分而不删）：
                                                    已随重试推进（1-indexed ·
                                                    上游 ``_retry.py:585-612``
                                                    同构 · 无策略恒 1）**
    ``node_first_attempt_time``    ``float | None`` 恒 ``None``（同 L-3）
                                                    ⚠️ **2026-12-12 B29F1 增量
                                                    （L-3 销账 · 拆分而不删）：
                                                    已填实 float（循环起始
                                                    ``time.time()`` · 跨重试恒定
                                                    · 无策略亦设置 · 上游同款
                                                    无条件）**
    ============================= ================ ============================

    ⚠️ **MUST NOT 为无载体字段造假效果**（FR-108 · B14F1 / B15F1 同款纪律）——
    常量 / ``None`` 行都有具名 owner 与生效条件（spec 增量节 §6 L-1…L-3）。
    """

    checkpoint_id: str | None
    """当前执行的 checkpoint id（未挂 checkpointer ⇒ ``None``）。"""

    checkpoint_ns: str
    """当前执行的 checkpoint 命名空间（**任务级全链 ns** · 根节点亦非空 =
    ``'节点名:task-id段'`` · ⚠️ **2026-12-15 B27F1 增量（L-1 兑现 · 拆分而不
    删）**：原 v1 恒 ``""``（L-1 → B27F1 登记）——现真实填充 · P-EI 实测 ·
    task-id 段载体 = 结构 DIFF ④ 登记）。"""

    task_id: int | None
    """当前任务 id（freegraph ``TaskId`` = ``int`` · 载体 ``_CURRENT_TASK``）。"""

    thread_id: str | None = None
    """当前 thread id（无会话 ⇒ ``None`` · 上游同款语义）。"""

    run_id: str | None = None
    """当前 run id（v1 恒 ``None`` · L-2 → B16F1 填充。⚠️ **2026-12-11 B16F1
    增量（FR-032 · L-2 兑现 · 拆分而不删）**：已**真实填充** = stream 层
    per-call 自生成 run_id（同源单 join 键 · 裁定 13）；无 run 上下文 ⇒
    ``None``；``RunConfig.run_id`` 维持忽略（X-07 · B2F1 D11 承继））。"""

    node_attempt: int = 1
    """节点第几次执行尝试（1-indexed · v1 恒 ``1`` · L-3）。

    ⚠️ **2026-12-12 B29F1 增量（L-3 销账 · 拆分而不删）**：已随重试**逐尝试
    推进**（1-indexed · 上游 ``_retry.py:594-612`` ``node_attempt=attempts+1``
    同构）；无重试策略恒 ``1``（上游同款 · 引擎无条件触发首尝试绑定）。"""

    node_first_attempt_time: float | None = None
    """首次尝试时间（v1 恒 ``None`` · L-3）。

    ⚠️ **2026-12-12 B29F1 增量（L-3 销账 · 拆分而不删）**：已填实 **float**
    （任务执行循环起始 ``time.time()`` · **跨重试恒定** · 上游 ``_retry.py:586``
    同款 · 无重试策略亦设置 —— 上游 ``run_with_retry`` 无条件设置）。"""


@dataclass(frozen=True, slots=True, kw_only=True)
class Runtime:
    """**节点签名注入载体** —— 打包运行期上下文与工具（上游 ``Runtime`` 对位）。

    上游对位：``langgraph/runtime.py:125``（``Generic[ContextT]`` dataclass ·
    ``@dataclass(**_DC_KWARGS)`` = frozen + slots + kw_only 同款）· docstring 承诺的
    **5 个访问器**（``context`` / ``store`` / ``stream_writer`` / ``previous`` /
    ``execution_info`` · U-1）同名同义；freegraph 以 ``Any`` 注解承载（零依赖优先 ·
    FR-101「``Generic[ContextT]`` 对位——用 ``Any`` 注解亦可」）。

    * ``context`` —— **``RunConfig.context`` 透传**（C21 既有载体 · 裁定 20 ③ ·
      运行期经 ``runtime/_context.py`` 的 ``get_context()`` 取）；上游同款
      ``invoke(..., context=...)`` 关键字归 **B8F3**（L-7 · additive 扩展）；
    * ``store`` —— **恒 ``None``**（B17 已砍 · 形状兼容 · FR-104 ·
      **MUST NOT** import ``BaseStore``）；
    * ``stream_writer`` —— **复用** ``get_stream_writer()`` 同一载体
      （``runtime/_stream_context.py`` · FR-103 · **MUST NOT** 另立第二条流路径；
      注入实例**恒**携带真实载体（无流时 = 同款 no-op）；独立构造缺省 ``None``
      —— 契约层不能引用 L2 的 no-op · 节点侧注入路径不受影响）；
    * ``previous`` —— **恒 ``None``**（上游语义实证：functional API + checkpointer
      专用 · ``runtime.py:219-222`` docstring · U-3 ⇒ StateGraph 节点侧**两侧同款**
      ``None`` · freegraph v1 无 functional API · L-4 非缺口）；
    * ``execution_info`` —— 任务执行现场构造（:class:`ExecutionInfo` · T058
      contextvar 透出 · FR-108）。

    **不变量**：冻结（frozen · 节点侧只读）· 每任务执行构造一份（**惰性** ·
    仅声明 ``runtime`` 参数的节点 · KR-3）· 挂起/恢复的重跑轮经**同一注入点**
    正常注入（FR-109）。
    """

    context: Any = None
    """本次运行的 ``RunConfig.context``（透传 · C21）。"""

    store: Any = None
    """store 句柄（v1 **恒 ``None``** · B17 已砍 · 形状兼容）。

    ⚠️ **B31F1 回溯注记（2026-12-13 · 拆分而不删 · FR-104 关联）**：「恒 ``None``」
    为 B17 砍除 Store 时点的**历史口径** —— 自 B31F1 起 ``compile(store=...)`` 传入的
    实例经 ``CompiledGraph.store`` → 每次运行**真实注入**本字段（P-16 流向同款 ·
    上游 ``runtime.py:115`` ``store: BaseStore | None``）；未传 ``store=`` ⇒ 仍 ``None``
    （节点 ``if runtime.store:`` 分支安全跳过 · 既有代码零破坏）。**字段形状零改动**
    （``Any = None`` 不动 · F-2 冻结面）。
    """

    stream_writer: StreamWriter | None = None
    """流写入器（与 ``get_stream_writer()`` 同一载体 · 注入实例恒有真实值）。"""

    previous: Any = None
    """上一返回值（v1 **恒 ``None``** · 上游 functional API 专用 · U-3）。"""

    execution_info: ExecutionInfo | None = None
    """运行现场信息（任务执行现场构造 · DD-16 载体映射）。"""

    heartbeat: Callable[[], None] = _no_op_heartbeat
    """超时进度信号（**B30F1 · Q1=A** · 上游 ``runtime.py:209`` 同款缺省 no-op）。

    ``TimeoutPolicy(refresh_on="heartbeat")`` 下节点调用本函数手动刷新
    ``idle_timeout`` 时钟；计时尝试之外调用为 no-op。由 async 执行层经私有
    contextvar 在计时尝试期间绑定（尝试外回落本缺省 no-op）。"""
