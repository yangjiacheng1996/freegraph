# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 执行内核层 · **``checkpoint_ns`` 命名空间载体** —— 属 **B27F1**（内部模块）。

本模块是 ns 常量 / 装配判定式 / 剥段 / 流侧元组转换 / **任务 ns 现场**
（contextvar）/ **嵌套旗标**（contextvar）的**唯一落点**（research R-2/R-4 ·
data-model §2 · 契约 I-1/I-2）。

**契约权威**：``specs/b27f1-subgraph/contracts/subgraph-runtime-contract.md``
（I-1 装配式 · I-2 三表征并存）· ``data-model.md`` §1.1 / §2.1…§2.4。

**设计要点**（逐条附来源）：

* **三常量逐字**（上游 ``_internal/_constants.py:58/87/89``）：
  ``NS_SEP = "|"`` · ``NS_END = ":"`` · 键名 ``"checkpoint_ns"``
  （``sys.intern`` 不照抄 —— 自由字符串即可 · 行为面无差）；
* **三表征并存 MUST NOT 统一化**（上游怪癖 · 原则 XI 纪律② · 探针 E-a/E-b/
  P-EI 实证）：config/saver 侧 = ``str`` · stream 事件侧 = ``tuple``（每层一
  元素）· ``ExecutionInfo`` 侧 = 任务级全链 ``str``（**根节点亦非空**）；
* **task-id 段载体**（结构 DIFF ④ · B27F1 实现轮裁定 · 2026-12-15）：
  = ``blake2b(f"{thread_id}|{task_key}")`` 32 位十六进制 —— ⚠️ **MUST NOT**
  用轮内 ``TaskId``（int · 每轮重排）：挂起轮与恢复轮的 TaskId 可漂移
  （兄弟节点并发触发时 ≠ 0）⇒ 子层挂起态将**不可发现**（resume 断链）。
  ``task_key``（标准任务 = 节点名 · fan-out = ``f"{节点名}:{TaskId}"``）
  跨轮稳定 ⇒ 段稳定 ⇒ 子层 ns 跨「挂起 → 恢复」一致（上游同款可发现性 ·
  探针 2026-12-15 实证：上游 ``__resume__`` 写穿透至 ``child:<task-id>`` ns
  且该 ns 跨轮不变）。与上游 uuid 的字节形态差异 = 已登记结构 DIFF
  （先例 = blake2b vs xxh3 · R-2）；
* **嵌套旗标**（R-4① · 上游 ``is_nested`` 门 ``_loop.py:314/1336`` 对位）：
  结构 DIFF ① 登记 —— freegraph 无 ``TASK_ID`` config 键对位物 ⇒ 以
  contextvar 旗标承载（行为面同构 · wrapper 绑定 · 抑制门消费）；
* **内部 config 键**（双下划线先例 ``__pregel_checkpointer`` 同款）：
  ``__pregel_resume_seed__``（resume 值种子 · R-5②）· ``__pregel_resuming__``
  （延续旗标 · 上游 ``CONFIG_KEY_RESUMING`` 对位）。

**依赖纪律**（L2）：只依赖标准库（``contextvars`` / ``hashlib`` /
``contextlib``）；MUST NOT import L3/L4；零第三方、零环境变量、零出站。
私有模块 ⇒ ``__all__`` 恒空（不进 ``freegraph.runtime.__all__`` · F-1）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import contextlib
import contextvars
import hashlib
from collections.abc import Iterator
from typing import Any

__all__: list[str] = []

# ── 常量（上游 _internal/_constants.py:58/87/89 逐字）──────────────────

#: ns 层分隔符（上游 :87 ``NS_SEP = sys.intern("|")``）。
NS_SEP = "|"

#: ns 段内「节点名 : task-id」分隔符（上游 :89 ``NS_END = sys.intern(":")``）。
NS_END = ":"

#: config ``configurable`` 通道键名（上游 :58 ``sys.intern("checkpoint_ns")``）。
CHECKPOINT_NS_KEY = "checkpoint_ns"

# ── 内部 config 键（双下划线先例 ``__pregel_checkpointer`` 同款）────────

#: resume 值种子键（R-5② · wrapper → 子层 ``_first_graph`` 的恢复值通道）。
RESUME_SEED_KEY = "__pregel_resume_seed__"

#: 延续旗标键（R-5② · 上游 ``CONFIG_KEY_RESUMING`` 对位 · 子层把重入当延续）。
RESUMING_KEY = "__pregel_resuming__"


# ── 装配判定式（data-model §2 · 上游逐字）──────────────────────────────


def assemble_task_ns(parent_ns: str, name: str, task_id: Any) -> str:
    """任务级全链 ns 两段式装配（上游 ``_algo.py:615/624`` **逐字** · I-1）::

        checkpoint_ns(task)      = parent_ns + NS_SEP + name
                                   （parent_ns == "" 时无前缀段）
        task_checkpoint_ns(task) = checkpoint_ns(task) + NS_END + task_id

    * ``parent_ns`` —— 本 loop 的 ns（根 loop = ``''`` · 子 loop = 父任务的
      ``task_checkpoint_ns`` · 上游 ``_loop.py:341-345`` 非嵌套重置同款）；
    * ``name`` —— 节点名；``task_id`` —— **task-id 段**（载体 =
      :func:`task_ns_segment` · 结构 DIFF ④）。
    """
    base = f"{parent_ns}{NS_SEP}{name}" if parent_ns else name
    return f"{base}{NS_END}{task_id}"


def task_ns_segment(thread_id: Any, task_key: str) -> str:
    """ns 的 **task-id 段**（结构 DIFF ④ · 本模块 docstring「段载体」条）。

    = ``hashlib.blake2b(f"{thread_id}|{task_key}", digest_size=16)`` ⇒
    **32 位十六进制**（与上游 ``xxh3_128`` 同长度 · 字节形态差异已登记）。

    ⚠️ **跨轮稳定**是硬判据（resume 再入可发现子层挂起态）⇒ MUST NOT 改用
    轮内 ``TaskId``（漂移 ⇒ 断链 · 见 docstring「段载体」条的探针实证）。
    ``thread_id`` 为 ``None``（无会话）⇒ ``"None"`` 字面参与派生（确定性）。
    """
    payload = f"{thread_id}|{task_key}".encode("utf-8")
    return hashlib.blake2b(payload, digest_size=16).hexdigest()


def assemble_task_ns_for(
    thread_id: Any, loop_ns: str, name: str, task_key: str
) -> str:
    """``assemble_task_ns`` 的调度侧便捷形（段 = :func:`task_ns_segment`）。"""
    return assemble_task_ns(loop_ns, name, task_ns_segment(thread_id, task_key))


def recast_checkpoint_ns(ns: str) -> str:
    """剔 task-id 段与数字段（上游 ``_internal/_config.py:38-50`` **逐字**）::

        NS_SEP.join(part.split(NS_END)[0] for part in ns.split(NS_SEP)
                    if not part.isdigit())
    """
    return NS_SEP.join(
        part.split(NS_END)[0] for part in ns.split(NS_SEP) if not part.isdigit()
    )


def ns_to_stream_tuple(ns: str) -> tuple[str, ...]:
    """stream 事件侧 ns 元组（上游 ``_loop.py:367-371`` 对位 · I-2）::

        () if ns == "" else tuple(ns.split(NS_SEP))
    """
    return () if ns == "" else tuple(ns.split(NS_SEP))


def parent_frame_ns(ns: str) -> str:
    """父帧 ns（PARENT 命令逐帧上行时的 ns 重写 · 上游 ``_retry.py:544-570``
    语义对位 · data-model §2.4）。

    上游三步（剥尾数字段 → 剥当前帧段 → 剥尾数字）在 freegraph 段结构下
    **坍缩为一步**：freegraph 的段 = ``name:seg``（无独立数字段）⇒ 去掉最后
    一个 ``NS_SEP`` 段即父帧；无段 ⇒ ``''``（根 · 无父帧）。
    """
    if NS_SEP not in ns:
        return ""
    return ns.rsplit(NS_SEP, 1)[0]


# ── 任务 ns 现场（contextvar · EI / interrupt id 派生的唯一读取点）──────

_TASK_NS: contextvars.ContextVar[str] = contextvars.ContextVar(
    "freegraph_ns_task", default=""
)


@contextlib.contextmanager
def bind_task_ns(ns: str) -> Iterator[None]:
    """在**单个任务执行**期间绑定其任务级全链 ns（``_run_round`` 消费）。"""
    token = _TASK_NS.set(ns)
    try:
        yield
    finally:
        _TASK_NS.reset(token)


def current_task_ns() -> str:
    """当前任务的 ns（未绑定 ⇒ ``''`` · 低层直调路径的宽容缺省）。"""
    return _TASK_NS.get()


# ── 嵌套旗标（R-4① · 抑制门消费 · 结构 DIFF ① 登记）────────────────────

_NESTED: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "freegraph_ns_nested", default=False
)


@contextlib.contextmanager
def bind_nested() -> Iterator[None]:
    """wrapper 在**子图执行**期间置位（子层抑制门据此改「持久化 + 重抬」）。"""
    token = _NESTED.set(True)
    try:
        yield
    finally:
        _NESTED.reset(token)


def is_nested() -> bool:
    """当前执行是否处于嵌套（子图）语境（根语境恒 ``False`` · F-9 零改动）。"""
    return _NESTED.get()


# ── 运行现场载体（R-1 · 「补丁 config + contextvar 注入」的 config 侧）──
#
# ⚠️ **MUST NOT 另立显式传参的第二套载体**（``NodeSpec.run`` 签名冻结 =
# 只收状态字典）⇒ 父运行现场经 contextvar 对 wrapper 可见（每任务
# ``copy_context()`` 继承 ⇒ worker 线程可读 · B8F2 既有机制）。

#: 当前运行的 ``RunConfig``（run_graph / stream 内环绑定 · wrapper 读父现场）。
_RUN_CONFIG: contextvars.ContextVar[Any] = contextvars.ContextVar(
    "freegraph_ns_run_config", default=None
)

#: 当前运行的**已解析** saver（run_graph 绑定 effective 值 · stream v1 不
# 参与 ⇒ 缺省 ``None`` ⇒ 子图无持久化 · 与 stream v1 语义一致）。
_RUN_SAVER: contextvars.ContextVar[Any] = contextvars.ContextVar(
    "freegraph_ns_run_saver", default=None
)


@contextlib.contextmanager
def bind_run_config(run_config: Any) -> Iterator[None]:
    """绑定当前运行的 ``RunConfig``（token reset · 异常路径复原）。"""
    token = _RUN_CONFIG.set(run_config)
    try:
        yield
    finally:
        _RUN_CONFIG.reset(token)


def current_run_config() -> Any:
    """当前运行的 ``RunConfig``（未绑定 ⇒ ``None``）。"""
    return _RUN_CONFIG.get()


@contextlib.contextmanager
def bind_run_saver(saver: Any) -> Iterator[None]:
    """绑定当前运行的**已解析** saver（``effective_checkpointer`` 口径）。"""
    token = _RUN_SAVER.set(saver)
    try:
        yield
    finally:
        _RUN_SAVER.reset(token)


def current_run_saver() -> Any:
    """当前运行的已解析 saver（无 ⇒ ``None``）。"""
    return _RUN_SAVER.get()
