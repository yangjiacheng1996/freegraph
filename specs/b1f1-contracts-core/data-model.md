# feature 1 · 数据模型（data-model.md）

**功能块**: B1F1 · 契约层骨架（四核心类型 + 异常体系 → **23 符号载体**）
**输入**: [spec.md](./spec.md) · [research.md](./research.md)
**Date**: 2026-11-05（**2026-12-03 载体对齐增量修订**）

> 本层**不含任何运行时行为**——无调度、无 channel、无状态读写。
> 下列「实体」全部是**类型定义**（值对象 / 记录），不是有生命周期的领域对象。
>
> **📌 2026-12-03 增量**：`Command` 不再有「三全空非法」状态；新增 `Send` / `TimeoutPolicy`；
> `Interrupt` / `PregelTask` 改为上游载体形态；`RunConfig` 扩为九字段、`StateSnapshot` 为八字段。
> 2026-11-05 的旧模型（四类型 / 8 符号 / 七字段 / 四字段）仅作历史基线。

---

## 实体总览

```text
   ┌──────────────────────────────┐
   │ StateDict (= dict[str, Any]) │  ← 别名，非新造类型
   │ 稀疏状态字典                  │
   └──────────────────────────────┘
        ▲                 ▲
        │ values          │ update
   ┌────┴─────────────┐   │
   │ StateSnapshot     │◄──┼── RunConfig（九字段，含 run_id / recursion_limit）
   │ （八字段·frozen）  │   │
   └───────────────────┘   │
                           │
   ┌───────────────────────┴──────────────────────────────┐
   │ Command（frozen）  goto: str | Send | Sequence[...] | None = () │
   │                    update / resume / graph            │
   │                    PARENT = "__parent__"              │
   └───────────────────────┬──────────────────────────────┘
                           │ goto 可含
                           ▼
   ┌──────────────────────────────────────────────────────┐
   │ Send（可变·可哈希）  node / arg / timeout: TimeoutPolicy | None │
   └───────────────────────┬──────────────────────────────┘
                           │ timeout
                           ▼
   ┌──────────────────────────────────────────────────────┐
   │ TimeoutPolicy（frozen） run_timeout / idle_timeout / refresh_on │
   └──────────────────────────────────────────────────────┘

   ┌──────────────────────────────┐        ┌──────────────────────────────┐
   │ Interrupt（非 frozen）        │◄───────┤ PregelTask（NamedTuple）      │
   │ value / id="placeholder-id"  │        │ id / name / path / error /   │
   │ from_ns / interrupt_id       │        │ interrupts / state / result  │
   └──────────────────────────────┘        └──────────────────────────────┘

   ┌──────────────────────────────────────────────────────┐
   │ FreegraphError（统一基类）                            │
   │  ├ InvalidUpdateError       .invalid_keys             │
   │  ├ GraphRecursionError      .recursion_limit / .current_step │
   │  └ GraphInterrupt           .payload: tuple[Interrupt, ...] │
   └──────────────────────────────────────────────────────┘
```

---

## 实体 1 · 状态字典（`StateDict`）

| 项 | 内容 |
|---|---|
| **形态** | **类型别名**，非新造类型：`StateDict: TypeAlias = dict[str, Any]` |
| **语义** | 图状态的**稀疏**映射 —— 只含「当前有值」的 key |
| **与 `dict[str, Any]` 的关系** | **完全等价**（同一类型，不是子类型） |
| **校验规则** | 无。freegraph 不校验键名是否在状态 schema 中 |

> **来源**：spec FR-002 / FR-014；宪法原则 II。

---

## 实体 2 · 流写入器（`StreamWriter`）

| 项 | 内容 |
|---|---|
| **形态** | `StreamWriter: TypeAlias = Callable[[Any], None]` |
| **语义** | 节点向 `custom` 流写自定义数据的可调用对象；无流时为 no-op |
| **来源** | 上游 `langgraph/types.py:138`；B8F2 |

---

## 实体 3 · 动态 fan-out 载荷（`Send`）

| 字段 | 类型 | 缺省 | 语义 |
|---|---|---|---|
| `node` | `str` | — | 目标节点名（运行期校验归 B11F1） |
| `arg` | `Any` | — | **逐字**传给目标节点的入参 |
| `timeout` | `TimeoutPolicy \| None` | `None` | 本次推送任务的超时策略（执行归 B29F1） |

**载体形态（2026-12-03）**

- **可变类**（`frozen=False`）—— 与上游一致；撤销 **Y-03**。
- **可哈希**：`hash((node, arg, timeout))`；**`arg` 不可哈希时 `hash(send)` 抛 `TypeError`**。
- `__eq__` 逐字段比较（含 `timeout`）；`__repr__` 在 `timeout is None` 时省略 `timeout`。
- 构造接受位置 `node, arg` 与关键字写法；**`timeout` 为 keyword-only**
  （`field(default=None, kw_only=True)`；上游 `Send.__init__(..., *, timeout=...)`），接受
  `float | timedelta | TimeoutPolicy | None` 并经 `TimeoutPolicy.coerce` 归一。

> **来源**：spec FR-101；research D-22；上游 `langgraph/types.py:704-792`。

---

## 实体 4 · 命令原语（`Command`）

| 字段 | 类型 | 缺省 | 语义 |
|---|---|---|---|
| `goto` | `str \| Send \| Sequence[str \| Send] \| None` | **`()`** | 跳转目标：节点名 / `Send`，或一组 |
| `update` | `Any \| None` | `None` | 要写入图状态的部分更新（dict / list/tuple of 2-tuples） |
| `resume` | `Any \| None` | `None` | 恢复值（与 `interrupt` 配对；`interrupt` 归 B10F1） |
| `graph` | `str \| None` | `None` | 目标图；`graph=Command.PARENT` = 最近的父图 |

| 类属性 | 值 | 语义 |
|---|---|---|
| `PARENT` | `"__parent__"`（`ClassVar[Literal["__parent__"]]`） | 「跳向最近的父图」哨兵；节点名 `__parent__` 为保留名 |

**填写规则（2026-12-03 现行）**

| 情形 | 结果 |
|---|---|
| 四语义位**全为 `None`** / `Command()` | **合法**（= 什么都不做）；**无构造期校验** |
| 任意组合（「跳转+写入」「恢复+跳转」等） | 合法，互不排斥 |
| 某位显式给了但为空（`update={}` / `goto=()`） | 合法，语义为「该位不产生动作」 |
| `Command()`（未给 `goto`） | `goto == ()` |
| `Command(goto=None)`（显式） | `goto is None`（容忍值；运行期同为「不跳转」） |
| `Command(goto=())`（显式空序列） | `goto == ()`（不跳转） |

**不变式**

- `Command` / `StateSnapshot` / `RunConfig` / `TimeoutPolicy` = `frozen=True`；`Command` 的
  `update` / `goto` 装可变容器 ⇒ **浅不可变**。
- `goto` **不归一化**：传元组存元组、传列表存列表。
- 运行期 `goto` 解析（含 `None` / 空序列 / `Send`）归 **B9F1**，本 feature 不改。

> **来源**：spec FR-102；research D-24；上游 `langgraph/types.py:798-848`。

---

## 实体 5 · 超时策略（`TimeoutPolicy` · **2026-12-03 新增公开符号**）

| 字段 | 类型 | 缺省 | 语义 |
|---|---|---|---|
| `run_timeout` | `float \| timedelta \| None` | `None` | 单次节点尝试的硬墙钟上限 |
| `idle_timeout` | `float \| timedelta \| None` | `None` | 无进展的最大时长 |
| `refresh_on` | `Literal["auto", "heartbeat"]` | `"auto"` | 刷新 `idle_timeout` 的信号来源 |

**载体形态**：`@dataclass(frozen=True, slots=True, kw_only=True)`。

**`coerce(value)`**

| 输入 | 输出 |
|---|---|
| `None` | `None` |
| `float` | `TimeoutPolicy(run_timeout=value)` |
| `timedelta` | `TimeoutPolicy(run_timeout=value.total_seconds())`（归一为 float 秒） |
| `TimeoutPolicy` | 校验 / 归一后返回 |
| 两项超时均为 `None` | `None` |
| 非正超时 / 非法 `refresh_on` | **`ValueError`** |

- **构造期不做值校验**；拒绝只发生在 `coerce`。
- **超时执行**归 **B29F1**；B1F1 不实现计时 / 取消。
- 公开符号面 **22 → 23**，需发起者追认。

> **来源**：spec FR-106；research D-23；上游 `langgraph/types.py:452-513`。

---

## 实体 6 · 中断信息（`Interrupt`）

| 字段 | 类型 | 缺省 | 语义 |
|---|---|---|---|
| `value` | `Any` | `None` | 中断时携带的值 |
| `id` | `str` | **`"placeholder-id"`** | 中断标识（可用于直接恢复） |

**载体形态（2026-12-03）**

- `@final @dataclass(init=False, slots=True)`（**非 frozen**）；自定义
  `__init__(value, id="placeholder-id")`。
- `from_ns(value, ns)` 类方法：`id = hashlib.blake2b(ns.encode("utf-8"), digest_size=16).hexdigest()`
  （与 B10F1 的 `make_interrupt_id` 同算法；上游 `xxh3_128` ⇒ **DIFF · 非更严**）。
- `interrupt_id` 属性返回 `.id` 并发 `DeprecationWarning`。
- **可变且不可哈希**（`eq=True`、`frozen=False` 的 dataclass 语义）。
- 上游 deprecated 的 `ns` 关键字**不承载**（v1 无历史包袱）。

> **来源**：spec FR-104；research D-26；上游 `langgraph/types.py:570-624`。

---

## 实体 7 · 任务定格（`PregelTask`）

```python
class PregelTask(NamedTuple):
    id: str
    name: str
    path: tuple[str | int | tuple, ...]      # 无缺省 · 必填
    error: Exception | None = None
    interrupts: tuple[Interrupt, ...] = ()
    state: RunConfig | StateSnapshot | None = None
    result: Any | None = None
```

- **`NamedTuple`**（上游同款）；支持位置构造、下标访问、解包。
- **`path` 必填**（无缺省）。
- 现有源码调用点已全部传 `path=`；仅测试构造需补 `path=()`。
- 生成归 **B8F2 / B12F1 / B14F1**。

> **来源**：spec FR-105；research D-27；上游 `langgraph/types.py:637-646`。

---

## 实体 8 · 状态快照（`StateSnapshot`）

| 字段 | 类型 | 语义 |
|---|---|---|
| `values` | `StateDict` | 该时刻的完整状态（稀疏映射） |
| `next` | `tuple[str, ...]` | 本步之后要执行的节点名；空元组 = 无后续节点 |
| `config` | `RunConfig` | 取回该快照所用的运行配置 |
| `metadata` | `Mapping[str, Any] \| None` | 附加信息（**可为 `None`** · 上游同款） |
| `created_at` | `str \| None` | 创建时刻（UTC ISO-8601 · **可为 `None`** · 上游同款） |
| `parent_config` | `RunConfig \| None` | 取父快照所用的配置（可为 `None`） |
| `tasks` | `tuple[PregelTask, ...]` | 本步任务列表 |
| `interrupts` | `tuple[Interrupt, ...]` | 本步发生的中断 |

**校验规则**

- 八字段**全部必填**（无缺省值）—— 不存在「字段缺失的快照」。
- `created_at` 的**值**可为 `None`；非 `None` 时格式约定为 UTC ISO-8601（构造期不校验）。
- 构造期**只拷 `metadata`**（`None` 时跳过），浅拷贝。
- 本 feature 不提供「生成快照」的功能（运行时的活）。

> **来源**：spec FR-004；上游 `langgraph/types.py:683-701`；B14F1 / B15F1。

---

## 实体 9 · 运行配置（`RunConfig`）

| 字段 | 类型 | 缺省 | 语义 |
|---|---|---|---|
| `thread_id` | `str \| None` | `None` | **会话**标识 |
| `context` | `Any` | `None` | 运行时上下文（独立通道 · C21） |
| `metadata` | `Mapping[str, Any]` | 空映射 | 附加信息（不参与标识） |
| `tags` | `Sequence[str]` | 空序列 | 附加标签（不参与标识） |
| `configurable` | `Mapping[str, Any]` | 空映射 | 上游同款「任意键值袋」 |
| `max_concurrency` | `int \| None` | `None` | 并发度上限 |
| `recursion_limit` | `int` | **`10007`** | 递归上限（上游有效默认） |
| `run_name` | `str \| None` | `None` | 运行名 |
| `run_id` | `uuid.UUID \| None` | `None` | 单次运行标识（**运行期仍忽略**） |

**校验规则**

- 九字段全部可选，均有缺省 ⇒ 构造无前置条件。
- **只做类型注解、不做值校验**：字符串 `run_id` / `None` 的 `recursion_limit` 仍被接受。
- **`from_dict` 默认严格**：未知键 ⇒ 抛 `FreegraphError`（消息点名该键）；
  `ignore_unknown=True` 走宽松。
- 构造时拷 `metadata` / `tags` / `configurable`（浅拷贝）。

**标识职责（现行）**

| 标识 | 产生方 | 用户可指定？ |
|---|---|---|
| `thread_id` = 会话标识 | 用户经 `RunConfig` 传入 | ✅ |
| `run_id` = 单次运行标识 | 运行期生成 `uuid4().hex` **字符串**；`RunConfig.run_id` **仍被忽略** | ❌（字段存在但运行期不采用） |

> **来源**：spec FR-103；research D-25；上游 `runnable/config.py:109,124` +
> `langgraph/_internal/_config.py:32`；运行期归 B8F2 / B18F1 / B13F1。

---

## 实体 10 · 异常体系

### 10.1 `FreegraphError`（基类）

| 项 | 内容 |
|---|---|
| **基类** | `Exception` |
| **职责** | 统一锚点；上层 `except FreegraphError` 兜住全部内核错误 |
| **稳定性** | 基类名冻结；后续可新增子类 |

### 10.2 三个子异常

| 类 | 触发场景 | 结构化属性 | 属性类型 |
|---|---|---|---|
| `InvalidUpdateError` | 节点返回了 schema 中不存在的 key | `invalid_keys` | `tuple[str, ...]` |
| `GraphRecursionError` | 递归超限 | `recursion_limit` / `current_step` | `int` / `int` |
| `GraphInterrupt` | 节点主动中断 | `payload` | **`tuple[Interrupt, ...]`**（P3 现行） |

**构造签名**

```text
InvalidUpdateError(invalid_keys: Iterable[str], *, message: str | None = None)
GraphRecursionError(recursion_limit: int, current_step: int, *, message: str | None = None)
GraphInterrupt(interrupts: Sequence[Interrupt] = (), *, message: str | None = None)
```

> **来源**：spec FR-006；上游 `langgraph/errors.py:102-107`。

---

## 实体间关系汇总

| 关系 | 类型 | 说明 |
|---|---|---|
| `StateSnapshot.values` → `StateDict` | 组合 | 快照持有稀疏状态字典 |
| `StateSnapshot.config` → `RunConfig` | 组合 | 快照持有产生它的运行配置 |
| `StateSnapshot.tasks` → `PregelTask` | 组合 | 元素类型已收紧 |
| `StateSnapshot.interrupts` → `Interrupt` | 组合 | 元素类型已收紧 |
| `PregelTask.interrupts` → `Interrupt` | 组合 | 任务内的中断 |
| `Command.goto` → `Send` | 组合 | 跳转目标可为 `Send` |
| `Send.timeout` → `TimeoutPolicy` | 组合 | 任务级超时策略 |
| `GraphInterrupt.payload` → `Interrupt` | 组合 | 异常携带中断序列 |
| `RunConfig` ← `dict[str, Any]` | 工厂 | `from_dict`；不继承 dict |
| `StateDict` ≡ `dict[str, Any]` | 别名 | 同一类型 |

---

## 不变式清单（供 tasks 与实现逐条对照）

| # | 不变式 | 判定方式 |
|---|---|---|
| I-01 | `StateDict` 与 `dict[str, Any]` 完全等价（别名） | `typing.get_origin(StateDict) is dict` 且 `StateDict == dict[str, Any]`；不得用 `is` / `isinstance` |
| **I-02** | **`Command()` 合法**（四语义位全空不抛错） | `Command()` 构造成功；`goto == ()` |
| I-03 | `Command` 各语义位可任意组合 | 逐一构造组合并断言成功 |
| I-04 | `Command.PARENT == "__parent__"` | 直接断言 |
| **I-05** | `Command` / `StateSnapshot` / `RunConfig` / `TimeoutPolicy` 构造后字段不可改；`Send` / `Interrupt` **可变** | `FrozenInstanceError` / 成功赋值 |
| I-06 | 记录类字段注解可被 `typing.get_type_hints` 完整解析 | 全量解析无异常、无残留字符串 |
| **I-07** | `StateSnapshot` **八字段**齐全且全部必填 | 逐字段构造 + 缺字段失败 |
| **I-08** | `created_at` 必填但**值可为 `None`** | 缺字段失败；`None` 合法 |
| I-09 | `RunConfig.from_dict` 默认对未知键抛 `FreegraphError` 并点名 | `{"threadId": "x"}` |
| I-10 | `RunConfig.from_dict(..., ignore_unknown=True)` 忽略未知键 | 多余键成功 |
| **I-11** | `RunConfig` **九字段**均有缺省；`recursion_limit == 10007` | `RunConfig()` |
| I-12 | 三个子异常派生自 `FreegraphError`，基类派生自 `Exception` | `issubclass` + `except` |
| I-13 | 三个子异常的结构化属性可直接读取 | `getattr` |
| **I-14** | `Command` 的「缺省 `()`」「显式 `None`」「显式空序列」可区分 | 三种构造断言 |
| **I-15** | 公开符号面恰为 **23** 个 | `__all__` 集合相等 |
| I-16 | `StateSnapshot.metadata` / `RunConfig.metadata` / `tags` / `configurable` 与调用方容器**不是同一对象** | `is not` |
| **I-17** | `Send` 可哈希；`arg` 不可哈希时 `hash` 抛 `TypeError` | `hash(Send(...))` / 列表 arg |
| **I-18** | `Send.timeout` 经 `coerce` 归一为 `TimeoutPolicy \| None` | `Send(timeout=1.5).timeout == TimeoutPolicy(run_timeout=1.5)` |
| **I-19** | `Interrupt(value).id == "placeholder-id"` | 直接断言 |
| **I-20** | `Interrupt.from_ns(v, ns)` 产出 32 位十六进制且可复现 | 两次调用相等 + 正则 |
| **I-21** | `Interrupt` 可变且不可哈希 | 赋值成功；`hash` 抛 `TypeError` |
| **I-22** | `PregelTask` 是 `NamedTuple`，`_fields` 七字段，缺 `path` 抛 `TypeError` | `issubclass(..., tuple)` + 构造 |
| **I-23** | `RunConfig` 注解 `run_id: uuid.UUID \| None` / `recursion_limit: int` | `get_type_hints` |
| **I-24** | `TimeoutPolicy.coerce`：标量 → 策略；非正 → `ValueError`；双 `None` → `None` | 断言 |
| **I-25** | `TimeoutPolicy` 在 `freegraph.contracts.__all__` 中 | 集合断言 |
