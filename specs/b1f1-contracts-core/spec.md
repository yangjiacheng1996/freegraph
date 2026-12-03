# 功能块 Specification: 契约层骨架（四个核心类型 + 异常体系）

**Feature Branch**: `b1f1-contracts-core`

**Created**: 2026-11-05

**Status**: Draft

**Input**: User description: "B1F1 · 契约层骨架（`contracts/` 包 + 四个核心类型 + 异常体系）" —— 完整提示词正文见 `harness/features/B1F1_契约层骨架.md`。要点：交付 freegraph 的唯一数据与类型契约层（状态字典 / 命令原语 / 状态快照 / 运行配置 + 统一异常体系），本 feature 不交付任何运行时行为。

> **📌 历史基线声明（2026-12-03 补记）**
>
> 本文件自 `## User Scenarios & Testing` 至 `## Assumptions` 的正文（以及 2026-11-05 的
> Clarifications）是 **2026-11-05 的冻结记录**，现保留为**历史基线**。自 **2026-12-03** 起，
> 凡与 `src/freegraph/contracts/` 当前代码、`specs/b2f1-contracts-protocols/contracts/public-api.md`
> 或 `COMPAT.md` 的「B1F1 契约层 · 改」冲突的旧 MUST，均**已被**下方
> `## 2026-12-03 B1F1 载体对齐（增量）` **取代**；旧条只作历史注记，**不再具规范性**。
>
> **现行权威优先级**（冲突时从高到低）：
> **B2F1 `contracts/public-api.md`（公开符号面）> 本增量章节 > 当前代码 > 2026-11-05 旧基线**。

## Clarifications

### Session 2026-11-05

- Q: 命令原语的三个语义位（跳转、写入、恢复）应该遵守什么样的填写规则？ → A: 至少填一个：三个都为空（None）时构造即抛 `FreegraphError`；填了哪个生效哪个，三者可任意组合（含「跳转 + 写入」同填、「恢复 + 跳转」同填）。
- Q: 状态字典 `StateDict` 要不要支持 `StateDict[我的Schema]` 这种带参数的写法，好让编辑器能补全具体字段名？ → A: 不支持参数化。`StateDict` 保持与 `dict[str, Any]` 兼容的类型别名；需要字段补全的用户改用自己的 `TypedDict` 标注节点签名（状态形状本就是用户定义的，内核按鸭子类型不校验注解一致性）。
- Q: 用户手上的裸 dict 配置该用哪种方式转成运行配置 `RunConfig`，遇到 dict 里多出来的陌生键又该怎么处理？ → A: 提供 `RunConfig.from_dict(d)` 工厂：默认严格——未知键抛 `FreegraphError`（暴露拼写错误）；另提供 `ignore_unknown=True` 开关走宽松，供运行入口将来容忍 JSON 整包透传。
- Q: 状态快照 `StateSnapshot` 的七个字段各自应该是什么类型？尤其是时间戳用什么形式表示、`next` 用元组还是列表、`config` 是不是就是 `RunConfig`。 → A: `values: StateDict`、`next: tuple[str, ...]`、`config: RunConfig`、`metadata: Mapping[str, Any]`（初稿记为 `dict[str, Any]`，后按本会话「metadata 一律只读映射」的决策统一）、`created_at: str`（UTC 的 ISO-8601 字符串，必填）、`tasks: tuple[Any, ...]`、`interrupts: tuple[Any, ...]`。
- Q: 三个具名异常各自要携带哪些信息，好让上层捕获之后还能知道到底发生了什么？ → A: 三个异常各暴露结构化属性——`InvalidUpdateError` 给出「不认识的 key」列表、`GraphRecursionError` 给出「递归上限」与「已达步数」、`GraphInterrupt` 给出中断载荷（按契约 C17 带 `.value` 与 `.id`）；错误消息只是给人看的摘要。
- Q: `Command.PARENT` 这个常量应该是什么值、什么类型？ → A: 字符串哨兵 `"__parent__"`（与 LangGraph 同构：`PARENT: ClassVar[Literal["__parent__"]]`），类型简单、JSON 友好。
- Q: `goto` 字段应该接受什么？ → A: `goto: str | Sequence[str] | None`——单个目标用节点名字符串，一组目标用任意序列（元组、列表都收）；命令原语只在进程内节点间传递，不强制单一容器形态。
- Q: 三个异常的结构化属性应该叫什么名字？ → A: `InvalidUpdateError.invalid_keys`（未知 key 列表）、`GraphRecursionError.recursion_limit` + `.current_step`、`GraphInterrupt.payload`（中断载荷**对象**，按契约 C17 带 `.value` 与 `.id`——保持对象形态，将来载荷加字段不必改异常的 API）。
- Q: 状态快照的 `metadata` 字段类型最终取哪一个？ → A: 一律 `Mapping[str, Any]`（只读映射），与 `RunConfig` 统一；实现时持有 `dict` 实例，对外注解一律为 `Mapping`。
- Q: 容器防御性拷贝覆盖哪些字段？ → A: `StateSnapshot` **只拷 `metadata`**；`RunConfig` **拷 `metadata` + `tags`**；拷贝为**浅拷贝**（嵌套容器仍与调用方共享同一对象）。
- Q: 契约层的静态导入扫描是否允许包内相对导入？ → A: 允许——`freegraph.contracts` **内部**的相对导入（`from .types import ...`）合法；禁止指向顶层 `freegraph` 与任何包外 `freegraph.*`。
- Q: 源文件署名头是否覆盖测试文件？ → A: 覆盖——本仓库新增的**每一个** `.py`（含 `tests/` 下的测试文件）MUST 携带署名头；`py.typed` 与 `harness/demo/target.py` 按宪法例外清单处理。
- Q: 原则 IX 要求的「独立实现、非 LangChain Inc. 产品」声明何时补？ → A: 本 feature 随 API 兼容矩阵一并补入 `README.md`（FR-016）。
- Q: 契约层在构造时应该对传入的值做多少运行时校验？ → A: 只保留两条已冻结的构造规则（`Command()` 三语义位全空抛错、`RunConfig.from_dict` 遇未知键抛错），其余一律**只做类型注解、不在构造期校验值**——`created_at` 的 UTC ISO-8601 格式由生产者（各持久化后端）保证，不因格式不符而在构造期抛错。
- Q: 三个异常在未显式传入 `message` 时自动生成的那句摘要，应该用中文还是英文？ → A: **摘要用英文**（面向下游消费者与上游报错的逐条对照），**docstring 用中文**（沿用项目现有的文档惯例）——两者分开，避免对外文案与内部文档互相迁就。

### Session 2026-11-05（实现阶段 · 依赖剥离与最低版本上调）

> 本轮澄清发生在**实现阶段**（B1F1 编码期间）——起因是发起者复核依赖策略时
> 指出「依赖 `typing-extensions` 令人不爽」，遂展开评估。三条结论已回写 spec。

- Q: freegraph 是否真的需要 `typing-extensions`？最低 Python 版本该定多少？ → A: **不需要，且可以完全剥离**。实测（真 Python 3.10.21）：31 份 feature 提示词用到的 typing 构造只有 `Annotated` / `Protocol` / `TypedDict` / `runtime_checkable` / `get_type_hints`，**全部是 3.10 标准库成员**；`Self` / `NotRequired` / `TypeVarTuple` / `Unpack` / `LiteralString` / `dataclass_transform` / `asyncio.TaskGroup` / `ExceptionGroup` 出现 **0 次**（B12F1 FR-008 明写 v1 不引入 async）。缺口可用标准库惯用法闭合（`Self` → `TypeVar` bound 惯用法、`assert_never` → `NoReturn`、`Required`/`NotRequired` → 结构化识别）。→ **最低 Python 版本抬至 3.11**（3.11 一次性补齐 7 项 typing 构件，而 3.12 / 3.13 各只补 2 项，性价比最高），`typing-extensions` 从基础安装**剥离**，依赖闭包变为**空集**。
- Q: 剥离 `typing-extensions` 后，原先依赖它的最低版本理由（`Self` 在 3.10 可用）还成立吗？ → A: **不成立**——`typing.Self` 是 **3.11** 才进入标准库的（实测 3.10.21 无 `Self`）。立项书 §5.4（E18 / 第 190 行）当初把最低版本定为 ≥3.10 的理由写作「`typing.Protocol` / `TypeAlias` / `Self` 在 3.10 起可用」，该前提**经实测不成立**；且同一行本已写明「`typing-extensions` 只需兜底少数新特性，**不作为最低版本约束**」。
- Q: 抬高最低 Python 版本会缩小兼容面吗？与上游 LangGraph 的关系如何？ → A: **会窄一档**——LangGraph 要求 3.10+，freegraph 抬到 3.11+ 后要求比被替代物更新，方向上是兼容性倒退。**接受该代价**，因为 ① Python 3.10 已于 **2026-10 结束安全支持**（本轮定稿于 2026-11），为一个即将 v1.0 的新项目把底线定在已停止安全支持的 Python 上是更坏的决定；② 3.11 的 typing 增量 / 兼容面损失比最佳；③ LangGraph 自身在 3.10 EOL 后亦会跟进。**已冻结的公开面（8 个符号 / 字段名 / 字段注解 / 行为）完全不变**——本次只改**依赖声明**与**解释器版本下限**。

### Session 2026-12-03（B1F1 载体对齐 · 增量修订）

- Q: `RunConfig.recursion_limit` 的注解与默认值怎么定？ → A: **对齐上游有效默认 10007**：`recursion_limit: int = 10007`（上游 `langgraph/_internal/_config.py:32`；`RunnableConfig.recursion_limit: int` · `runnables/config.py:109`）；运行期 `resolve_limit` 不变，显式 `None` 仍按「未提供」容错，并回溯修订 B13F1 的 `int | None` / 「None = 未提供」措辞。
- Q: `RunConfig.run_id` 的注解与运行期怎么定？ → A: **注解对齐上游 `uuid.UUID | None`**（`runnables/config.py:124`）；运行期仍生成 `uuid4().hex` 字符串，且 `RunConfig.run_id` 仍被忽略（B8F2 X-5 / B18F1）——登记「注解对齐 / 运行期忽略」的 DIFF。
- Q: `Send.timeout` 用什么载体？ → A: **新增最小公开 `TimeoutPolicy`**（`run_timeout` / `idle_timeout` / `refresh_on`），`Send.timeout: TimeoutPolicy | None`；上游标量入参经 `TimeoutPolicy.coerce` 归一。公开符号面 **22 → 23**，需发起者追认；超时**执行**归 B29F1。
- Q: `PregelTask` / `Interrupt` 的载体严格度？ → A: **严格对齐上游**：`PregelTask` 改 `NamedTuple`（`path` 必填）；`Interrupt` 改非 frozen `@dataclass(init=False, slots=True)`，`id="placeholder-id"`，补 `from_ns` / `interrupt_id`。运行期生成归 B8F2 / B12F1 / B14F1 / B10F1。
- Q: B1F1 的测试 / 下游文档更新范围？ → A: **B1F1 同批更新**受影响测试与文档，合入时全量绿；B11F1 只补运行期 fan-out，不再重复改载体。

## 2026-12-03 B1F1 载体对齐（增量）

**性质**：对 2026-11-05 基线的**增量修订**（非重写）。**只改载体层，不改运行期语义**。
**来源**：`COMPAT.md` 的「B1F1 契约层 · 改」行（撤销 **Y-01** / **Y-03**）+ 上游
`langgraph 1.2.11` / `langchain-core 1.8.4`（`runnables/config.py:109,124`）。
**红线**：本节任何变更都 **MUST NOT** 改变运行期行为；每项载体变更均标注「运行期承接方」。

### A. 本轮澄清决策（Q1–Q5）

| # | 决策点 | 结论 | 依据 / 影响 |
|---|---|---|---|
| **Q1** | `recursion_limit` | **对齐上游有效默认 10007**：`RunConfig.recursion_limit: int = 10007` | 上游 `langgraph/_internal/_config.py:32`（`DEFAULT_RECURSION_LIMIT=10007`）+ `runnables/config.py:109`（`recursion_limit: int`）。运行期 `resolve_limit` 不变；显式 `None` 仍按「未提供」容错。**回溯修订 B13F1** 的 `int \| None` / 「None = 未提供」措辞。 |
| **Q2** | `RunConfig.run_id` | 注解对齐 **`uuid.UUID \| None`**；运行期仍生成 `uuid4().hex` **字符串**、`RunConfig.run_id` 仍被忽略 | 上游 `runnables/config.py:124`。登记 **DIFF**：注解对齐 / 运行期忽略（B8F2 **X-5** · B18F1）。 |
| **Q3** | `Send.timeout` | **新增最小公开 `TimeoutPolicy`**（`run_timeout` / `idle_timeout` / `refresh_on`）；`Send.timeout: TimeoutPolicy \| None`，标量入参经 `coerce` 归一 | 上游 `types.py:452-512` / `:755` / `:764-775`。**破 22 符号冻结面（22 → 23）· 需发起者追认**；超时**执行**归 **B29F1**。 |
| **Q4** | `PregelTask` / `Interrupt` 载体 | **严格对齐上游**：`PregelTask` → `NamedTuple`（`path` 必填）；`Interrupt` → 非 frozen `@dataclass(init=False, slots=True)` + `id="placeholder-id"` + `from_ns` + `interrupt_id` | 上游 `types.py:637-646` / `:570-624`。运行期生成归 B8F2 / B12F1 / B14F1 / B10F1。 |
| **Q5** | 测试 / 文档更新范围 | **B1F1 同批更新**受影响测试与文档，合入时全量绿；B11F1 只补运行期 fan-out | 宪法「MUST NOT 留下永久红的 CI」+「每 feature 可独立合入」。 |

### B. 现行 Functional Requirements（本增量新增 / 取代旧条）

> 编号自 **FR-101** 起，避免与 2026-11-05 的 FR-001…FR-016 混淆。凡与旧条冲突处，
> **以本节为准**；旧条已改为历史注记。

- **FR-101（`Send` 载体 · 撤销 Y-03）**：`Send` MUST 为**可变**类（`frozen=False`）、
  **可哈希**，字段为 `node: str` / `arg: Any` / `timeout: TimeoutPolicy | None = None`。
  构造 MUST 同时接受**位置** `node, arg` 与**关键字**写法；`timeout` MUST 为
  **keyword-only**（`field(default=None, kw_only=True)`；上游 `Send.__init__(..., *,
  timeout=...)` · `langgraph/types.py:764-775`），接受
  `float | timedelta | TimeoutPolicy | None` 并经 `TimeoutPolicy.coerce` 归一为
  `TimeoutPolicy | None`（**上游同款**）。
  `hash(send)` MUST 等于 `hash((node, arg, timeout))`；**当 `arg` 不可哈希时，
  `hash(send)` MUST 抛 `TypeError`**（**上游同款** · `types.py:778-779`）。
  相等语义 MUST 逐字段比较（含 `timeout`）；`repr` 在 `timeout is None` 时 MUST NOT
  显示 `timeout`（**上游同款**）。**运行期承接方**：fan-out 归 **B11F1**；超时执行归 **B29F1**；
  本 feature MUST NOT 实现任何超时计时 / 取消。

- **FR-102（`Command` 缺省与填写规则 · 撤销 Y-01 的缺省值部分）**：`goto` 的缺省值 MUST 由
  `None` 改为 **`()`**，注解冻结为
  `goto: str | Send | Sequence[str | Send] | None = ()`。`Command()` MUST 合法——
  四语义位全空**不再**抛 `FreegraphError`（**上游同款** · `types.py:798-848` 无构造期校验）。
  **三种载体值 MUST 可区分且语义如下**：
  | 写法 | `command.goto` | 语义 |
  |---|---|---|
  | `Command()` / `Command(update={...})`（未给 `goto`） | `()` | 未提供跳转 ⇒ 不跳转（缺省） |
  | `Command(goto=None)`（显式） | `None` | 显式「无跳转」⇒ 不跳转（容忍值） |
  | `Command(goto=())`（显式空序列） | `()` | 空目标序列 ⇒ 不跳转 |

  `None` 与 `()` 在运行期**同为「不跳转」**，但作为载体值**可区分**。注解保留 `| None`
  作为 freegraph 的**容忍值**（上游 `types.py:824` 的注解不含 `None`，但运行期同样接受）⇒
  登记该处为**非更严的注解 DIFF**。`graph` 槽位同属四语义位：`Command()` 下
  `graph is None`；`Command(graph=Command.PARENT)` 合法（**运行期语义归 B10F1**）。
  **运行期承接方**：**B9F1**（`_parse_goto_targets` 已同时
  处理 `goto is None` 与空 `Sequence`，本 feature MUST NOT 改它）。

- **FR-103（`RunConfig` 注解）**：九个字段与字段名 MUST 保持不变；其中两项注解 MUST 对齐
  上游：`run_id: uuid.UUID | None = None`（上游 `runnables/config.py:124`）与
  `recursion_limit: int = 10007`（上游 `runnables/config.py:109` + langgraph 有效默认
  `_internal/_config.py:32`）。其余字段注解不变：`thread_id: str | None` / `context: Any` /
  `metadata: Mapping[str, Any]` / `tags: Sequence[str]` / `configurable: Mapping[str, Any]` /
  `max_concurrency: int | None` / `run_name: str | None`。契约层 MUST **只做类型注解、不做值级校验**：
  传入 `run_id="..."`（字符串）或 `recursion_limit=None` MUST NOT 在构造期抛错。
  `RunConfig.from_dict` 的未知键判定 MUST 保持不变。**运行期承接方**：`run_id` 的事件 / span /
  trace 归 **B8F2 / B18F1 / B19F1**（运行时仍用 `uuid4().hex` 字符串、`RunConfig.run_id` 仍忽略）；
  `recursion_limit` 归 **B13F1**（`resolve_limit` 不变）。

- **FR-104（`Interrupt` 载体）**：`Interrupt` MUST 为
  **`@final @dataclass(init=False, slots=True)`（非 frozen）**，字段 `value: Any` / `id: str`；
  自定义 `__init__(value, id="placeholder-id")` MUST 支持 `Interrupt(value)` 与
  `Interrupt(value, id="...")`。`id` 缺省 MUST 为字符串 **`"placeholder-id"`**（上游同款 ·
  `types.py:570,602`）。MUST 提供 `from_ns(value, ns)` 类方法，其 `id` MUST 由
  `hashlib.blake2b(ns.encode("utf-8"), digest_size=16).hexdigest()` 生成（与 **B10F1** 的
  `make_interrupt_id` 同算法；上游用 `xxh3_128` ⇒ **DIFF · 非更严**）。MUST 提供
  `interrupt_id` 属性返回 `.id` 并发 `DeprecationWarning`（上游同款）。非 frozen ⇒
  **可变且不可哈希**（`eq=True` 且 `frozen=False` 的 dataclass 语义）；此点须在测试中显式断言。
  上游的 deprecated `ns` 关键字**不在 v1 承载**（v1 无历史包袱 ⇒ 不提供该兼容别名；无能力损失）。
  **运行期承接方**：中断生成 / 恢复归 **B10F1**；运行期始终传入真实 `id`，缺省值只服务
  用户构造的 / 缺 `id` 的载荷——既有「原样收集、不生成、不校验」行为 MUST NOT 改变。

- **FR-105（`PregelTask` 载体）**：`PregelTask` MUST 改为 **`NamedTuple`**，字段顺序冻结为
  `id: str` / `name: str` / `path: tuple[str | int | tuple, ...]`（**无缺省，必填**）/
  `error: Exception | None = None` / `interrupts: tuple[Interrupt, ...] = ()` /
  `state: RunConfig | StateSnapshot | None = None` / `result: Any | None = None`
  （**上游同款** · `types.py:637-646`）。MUST 支持位置构造、下标访问与解包。
  **运行期承接方**：任务生成归 **B8F2 / B12F1 / B14F1**。**现有源码调用点已全部显式传入
  `path=`**（`runtime/superstep.py` / `runtime/_state_read.py` / `persistence/_json.py`）⇒
  本项**不需要改运行期源码**；仅 `tests/persistence/test_sqlite_saver_json.py` 的两处测试构造
  缺 `path`，同批补 `path=()` 即可（见 FR-109）。

- **FR-106（`TimeoutPolicy` · 新增公开符号）**：系统 MUST 新增公开类型 `TimeoutPolicy`
  （`freegraph.contracts` 一层），载体为 **`@dataclass(frozen=True, slots=True, kw_only=True)`**，
  字段冻结为 `run_timeout: float | timedelta | None = None` /
  `idle_timeout: float | timedelta | None = None` /
  `refresh_on: Literal["auto", "heartbeat"] = "auto"`（**上游同款** · `types.py:452-482`）。
  MUST 提供 `coerce(value)` 类方法：`None → None`；`float → cls(run_timeout=value)`；
  `timedelta → cls(run_timeout=value.total_seconds())`；`TimeoutPolicy` → 校验并归一
  （**`timedelta` 字段归一为 float 秒**）；两项超时均为 `None → None`；非正的超时值 MUST 抛
  `ValueError`（**上游同款** · `types.py:484-513`）。**构造期边界**：`TimeoutPolicy(...)` 本身
  **不做值级校验**（与契约层「只注解、不校验」一致）；非正超时 / 非法 `refresh_on` 的
  **拒绝只发生在 `coerce`**。**实际超时执行**归 **B29F1**，本 feature MUST NOT 实现任何
  计时 / 取消 / 线程池逻辑。**导出面**：`TimeoutPolicy` 只在 `freegraph.contracts` 导出；
  **MUST NOT** 要求 `freegraph.graph` 门面转出（B2F2 门面快照不变）。**破 22 符号冻结面** ⇒
  公开符号面由 **22 → 23**，MUST 在 `harness/verification/B1F1/manual-verification.md`
  记录**发起者追认**。

- **FR-107（公开符号面）**：公开符号面的唯一权威是
  `specs/b2f1-contracts-protocols/contracts/public-api.md` §0。经本增量后符号面为
  **恰好 23 个**（= 现 22 个 + `TimeoutPolicy`）。`freegraph.contracts.__all__` MUST 与之
  **集合相等**。旧 FR-015 的「8 个 / MUST NOT 导出 `Send`」为**历史基线**：`Send` 已由
  **B11F1** 导出，`Interrupt` / `PregelTask` 已由上游对齐 P3 导出，`TimeoutPolicy` 由本增量新增。
  `interrupt` 仍 MUST NOT 作为 `freegraph.contracts` 的公开符号（由门面转出 · B10F1）。

- **FR-108（不得改运行期行为）**：本增量 MUST NOT 改变任何运行期行为。逐项承接方：
  `Send` fan-out = **B11F1**；`Send.timeout` 执行 = **B29F1**；`Command.goto` 解析 = **B9F1**；
  `Interrupt` 生成 / resume = **B10F1**；`RunConfig.run_id` 事件 / span = **B8F2 / B18F1 / B19F1**；
  `recursion_limit` 语义 = **B13F1**；`PregelTask` 生成 = **B8F2 / B12F1 / B14F1**。
  实现阶段的 `git diff` MUST 只落在 `contracts/` 载体与同批测试 / 文档，MUST NOT 触碰上述运行期模块。

- **FR-109（同批测试 / 文档更新 · Q5=A）**：B1F1 实现 MUST 同批更新受影响测试与文档，
  保证合入时全量绿。至少包括：
  - **载体断言**：`tests/contracts/test_types.py`（`Command().goto`、`RunConfig` 注解 / 默认值）·
    `tests/runtime/test_send_contract.py`（frozen / `__hash__ is None` → 可变 / 可哈希 / `timeout`）·
    `tests/facade/test_facade.py` 的 `TestSend`（frozen / unhashable / 字段 `node,arg` → 可变 /
    可哈希 / `node,arg,timeout`）· `tests/contracts/test_timeout_policy.py`（新建）·
    `tests/contracts/test_interrupt.py`（新建）· `tests/runtime/test_interrupt_parity.py`（新建 ·
    摘要对拍）。
  - **载体形态**：`tests/contracts/test_b19f1_contracts.py` 与
    `tests/contracts/test_b20f2_contracts.py`（`dataclasses.fields(PregelTask)` → `_fields`；
    `test_b19f1_contracts.py` 的 `contracts == 23`）· `tests/persistence/test_sqlite_saver_json.py`
    （两处 `PregelTask` 构造补 `path=()`）。
  - **DIFF 撤销**：`tests/differential/test_b24f1_matrix_parity.py`（`Y-01` / `Y-03` 断言改为
    「已撤销」）· `tests/contracts/test_b24f1_compat.py`（API 矩阵 `27 → 28`；`Command` 行的
    `Y-01` / `DIFF` 与 `Send` 行的 `不可变` / `Y-03` 断言同步）。
  - **公开符号面计数门禁（22 → 23）**：`tests/contracts/test_architecture.py`（**三处**：
    `len(symbols) == 22` 的解析器、`set(new) == ...` 的内联集合、`test_all_twenty_two...` 的
    `len(symbols) == 22`；并改 20/22 的 docstring）· `tests/runtime/test_command_purity.py`
    （`contracts == 22`）· `tests/runtime/test_parse_contract.py`（`len == 22`）·
    `tests/runtime/test_read_contract.py`（`CONTRACT_SYMBOL_COUNT = 22`）·
    `tests/runtime/test_interrupt_contract.py`（硬编码的 `expected_l1` 22 名集合）。
  - **门面快照**：`Send` / `Command` / `RunConfig` 的签名变化 ⇒ **必须**用
    `pytest tests/facade/test_api_snapshot.py --update-api-snapshot` 重新生成
    `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` 并提交；
    `TimeoutPolicy` 不进面门，但不是「快照不变」的理由。
  - **文档**：`README.md` 兼容矩阵 · `COMPAT.md` · 两份 `contracts/public-api.md`。

- **FR-110（回溯修订登记）**：下一棒（`/speckit.plan` 或更新 plan/tasks）MUST 回溯修订：
  `specs/b1f1-contracts-core/plan.md` / `tasks.md` ·
  `specs/b1f1-contracts-core/contracts/public-api.md`（**历史快照**：只加「已被本增量取代」的
  指路注记，**不改写 8 符号历史**）·
  `specs/b2f1-contracts-protocols/contracts/public-api.md`（22 → 23：§0 增 `TimeoutPolicy`、
  G7/G12、`Send` / `Interrupt` / `PregelTask` / `RunConfig` 行）·
  `COMPAT.md`（**撤销 Y-01 / Y-03** · 更新 B1F1 / B11F1 行与 `Command` / `Send` / `RunConfig` /
  `Interrupt` / `PregelTask` 行 · `## 4` 第 2 步 · `## 4.3` 依赖边说明）·
  `harness/verification/B1F1/manual-verification.md`（发起者追认）·
  下游 spec：**B9F1**（`goto` 缺省）· **B10F1**（`Interrupt` 载体）· **B11F1**（`Send` 载体）·
  **B13F1**（`recursion_limit: int = 10007` 与「None = 未提供」措辞）·
  **B18F1 / B19F1 / B20F1 / B20F2**（`run_id` 注解 / 运行期）· **B14F1 / B15F1**
  （`PregelTask` / checkpoint JSON 载荷）。

- **FR-111（来源与版本纪律）**：每条上游引用 MUST 标注**版本 + 路径:行号**：
  `Send` = `langgraph/types.py:704-792`；`Command` = `:821-824`；`Interrupt` = `:575-624`；
  `PregelTask` = `:637-646`；`TimeoutPolicy` = `:452-512`；
  `RunnableConfig.recursion_limit` = `langchain-core/runnables/config.py:109`；
  `RunnableConfig.run_id` = `:124`。目标核实环境为 **`langgraph 1.2.11` / `langchain-core 1.8.4`**；
  ⚠️ **版本透明**：本轮本地实测环境为 `langchain-core 1.6.3`（`langgraph 1.2.11`），其
  `config.py:109` / `:124` 与 COMPAT 的 1.8.4 口径一致；若 1.8.4 有行号位移，以 1.8.4 为准，
  plan 阶段 MUST 复核并同步行号/版本，**MUST NOT** 把 1.8.5 的行号冒充 1.8.4。

### C. 增量 Success Criteria

- **SC-101**：`Send` 可变（改 `node` 成功）、可哈希（相等对象同哈希）、`timeout` 归一为
  `TimeoutPolicy`；`arg` 不可哈希时 `hash(send)` 抛 `TypeError`；`repr` 在 `timeout is None`
  时不显示 `timeout`。
- **SC-102**：`Command().goto == ()`、`Command(goto=None).goto is None`、
  `Command(goto=()).goto == ()` 三者可区分；`Command()` 不抛错；无构造期校验。
- **SC-103**：`typing.get_type_hints(RunConfig)["run_id"]` 为 `uuid.UUID | None`、
  `["recursion_limit"]` 为 `int`；`RunConfig().recursion_limit == 10007`；
  字符串 `run_id` 与 `None` 的 `recursion_limit` 在构造期均不抛错；`from_dict` 行为不变。
- **SC-104**：`Interrupt(value).id == "placeholder-id"`；`Interrupt.from_ns(v, ns)` 产出
  32 位十六进制且可复现；`interrupt_id == id`（发 `DeprecationWarning`）；实例可变且不可哈希。
- **SC-105**：`PregelTask` 是 `tuple` 子类（`NamedTuple`），`_fields` 恰为七字段，
  支持位置构造 / 下标 / 解包；缺 `path` 构造抛 `TypeError`。
- **SC-106**：`TimeoutPolicy` 在 `freegraph.contracts.__all__` 中；公开符号面恰为 **23**；
  `Send(timeout=1.5).timeout == TimeoutPolicy(run_timeout=1.5)`；发起者追认已记录。
- **SC-107**：除载体断言同批更新外，既有运行期测试全量通过；`git diff` 未触碰运行期模块。

### D. 与旧基线的冲突对照（历史注记）

| 旧基线（2026-11-05） | 现行口径（2026-12-03 增量） |
|---|---|
| 公开符号面 8 个 | **23 个**（B2F1 public-api 为权威；本增量 +`TimeoutPolicy`） |
| 不导出 `Send` | 已导出 `Send`（B11F1）；`Interrupt` / `PregelTask` 已导出（P3） |
| `Command()` 三语义位全空必须抛 `FreegraphError` | **合法**（上游同款 · 无构造期校验）；`goto` 缺省 `()` |
| `RunConfig` 四字段 | **九字段**；`run_id: uuid.UUID \| None`、`recursion_limit: int = 10007` |
| 不含 `Interrupt` / `PregelTask` | 已存在；本轮按上游改为非 frozen `Interrupt` 与 `NamedTuple` `PregelTask` |
| `contracts/public-api.md` 写 8 / 20 个 | 历史快照；**权威是 B2F1 的 23 个** |
| `GraphInterrupt.payload` 是单个对象 | **`tuple[Interrupt, ...]` 序列**（P3 / B2F1 现行） |

### E. 留待 plan 的实现级事项（**非 spec 歧义**）

以下事项**不改变本 spec 的「要什么」**，只需在 `/speckit.plan` / 实现阶段拍板；故**不需要**
再跑一轮 `/speckit.clarify`：

1. **摘要算法共享（已定 · 2026-12-04）**：`Interrupt.from_ns` 与 B10F1 的
   `make_interrupt_id` 都用 blake2b-128；契约层不能 import 运行期（FR-008）。**选 ②**：
   保留两份实现 + 在 **`tests/runtime/test_interrupt_parity.py`** 加「同一 `ns` 产出相同 id」的
   对拍断言（T043）——放在 `tests/runtime/` 是因为 `tests/contracts/` 的架构门禁禁止内部层
   import；**不改运行期**。
2. **`Send.timeout` 的落盘投影（已定 · 2026-12-04）**：当前 `persistence/_json.py` **不序列化**
   `Send`（`Send` 只出现在路由 / 调度路径）⇒ **B1F1 不改持久化**；B14F1 / B15F1 若将来
   落盘 `Send`，须自行处理 `TimeoutPolicy`。
3. **静态类型不一致（已定 · 2026-12-04）**：`run_id: uuid.UUID | None` 与运行期字符串、
   `recursion_limit: int` 与显式 `None` 容错，会在类型检查器里显现。**B1F1 不启用类型检查门禁**；
   测试保留字符串 `run_id`（契约层不校验值），若将来加门禁再加 `# type: ignore`；
   **本 feature 不改运行期**。
4. **一处有意的注解 DIFF**：`Command.goto` 的注解**保留 `| None`**（FR-102），以便
   「显式 `None`」与「缺省 `()`」可区分（上游注解不含 `None`，但运行期同样接受）。
   若发起者要求注解也逐字对齐上游，须在 plan 前追加一次**载体制裁**（运行期仍不变）。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 外部项目直接引用状态与运行配置类型 (Priority: P1)

作为 freechain（LangChain 替代层）的开发者，我希望能只导入 freegraph 的契约层，
直接用「状态字典」与「运行配置」这两个类型来定义节点函数的签名，并在类型检查器里
得到补全——以便我不必猜测 freegraph 的状态形状，也不必为了一个类型注解就把整个图
运行时拖进我的依赖里。

**Why this priority**: 契约层是全部 31 个 feature 的前置地基。若这层不能被单独消费，
freechain 就被迫依赖 freegraph 的运行时实现，跨仓库分层（freegraph 内核 / freechain
框架）随之失效——这是本 feature 存在的第一理由。

**Independent Test**: 在一个只装了 freegraph 基础包、且未安装任何 LangChain 家族包的
环境中，执行一次状态类型与运行配置类型的导入，并用它标注一个节点函数的入参与返回值；
导入成功、类型检查通过、且过程中未加载任何图运行时 / 持久化 / 可观测相关模块，即算独立交付。

**Acceptance Scenarios**:

1. **Given** 一个仅安装了 freegraph 基础包的环境，**When** 导入状态字典类型与运行配置类型，**Then** 导入成功，且进程内已加载模块清单中不含任何图运行时、持久化、可观测相关模块。
2. **Given** 一个已写好的节点函数，**When** 用状态字典类型标注其入参、用运行配置类型标注其配置入参，**Then** 类型自省工具能完整解析这些注解且不报未定义。
3. **Given** 一个从 JSON 或环境读出的裸 dict 配置（键集为 `thread_id` / `context` / `metadata` / `tags`），**When** 需要转成运行配置类型，**Then** 存在一条明确的构造路径（`from_dict`），调用方无需逐字段搬运；默认路径在遇到已知九字段之外的陌生键时会明确报错，而不是悄悄丢掉。
4. **Given** 一个未安装 LangChain 家族任一包的环境，**When** 导入契约层的全部公开类型，**Then** 导入成功——契约层不因缺少 LangChain 家族而失效。
5. **Given** 一个用户自有的状态 schema（以标准 `TypedDict` 表达），**When** 把它交给图定义层使用，**Then** 用户无需继承任何 freegraph 基类即可使用。

---

### User Story 2 - 运行时实现者用统一异常语义表达失败 (Priority: P2)

作为内核实现者，我希望所有跨层失败都有统一基类与稳定名字
（`InvalidUpdateError` / `GraphRecursionError` / `GraphInterrupt`），
以便上层只捕获基类就能兜住全部内核错误——不必逐个枚举子类，
也不必担心后续补丁版本新增子类时漏捕获。

**Why this priority**: 异常体系是「基类 + 稳定子类名」的一次性冻结机会。
用户故事 1 解决「能引用类型」，用户故事 2 解决「能兜住失败」——
两者共同构成契约层的可用性下限；本 feature 不交付运行时，故 P2 的价值完全落在
「结构约束可被自动断言」上。

**Independent Test**: 断言三个具名异常都派生自同一基类、该基类派生自内置异常基类；
再验证「只捕获基类」即可捕获全部三者；并验证「节点返回了状态 schema 中不存在的 key」
这一场景的异常消息能指明那个未知 key。

**Acceptance Scenarios**:

1. **Given** 三个具名异常类型，**When** 逐个检查继承关系，**Then** 三者都派生自同一基类，且该基类派生自内置异常基类。
2. **Given** 任意一个具名异常的实例，**When** 只捕获该基类，**Then** 捕获成功，无一漏网。
3. **Given** 一个节点返回了状态 schema 中不存在的 key，**When** 运行时抛出对应异常，**Then** 异常消息指明那个未知 key。
4. **Given** 一个发生递归超限的运行，**When** 抛出递归超限异常，**Then** 异常可被基类捕获且消息含递归上限信息。
5. **Given** 一个节点主动中断，**When** 抛出中断异常，**Then** 异常可被基类捕获，且携带可被上层读取的中断载荷。

---

### User Story 3 - 契约层可被单独审计与冻结 (Priority: P3)

作为 freechain 的打包者，我希望能只依赖契约层本身（不触发运行时 / 持久化 / 可观测
任何代码），以便契约变更能被单独审计与冻结；作为 freegraph 的维护者，我希望能用
一条静态断言把「契约层不引用内部模块」这条红线，变成流水线里的失败条件而不是
口头约定。

**Why this priority**: 可审计性是本项目的核心资产（「可审计的契约」）。
P1/P2 交付「契约存在」，P3 交付「契约不被内部实现污染」——
若契约层内部偷偷引用了运行时，后续 30 个 feature 的分层将全部失守且无法被察觉。

**Independent Test**: 对契约层做静态扫描，断言其导入图中零条边指向 freegraph 内部模块；
再分别检查「仅导入顶层包」与「仅导入契约层」两种情况下的已加载模块清单。

**Acceptance Scenarios**:

1. **Given** 契约层已交付，**When** 扫描其全部源文件的导入关系，**Then** 没有任何一条指向 freegraph 内部模块（运行时 / 图定义 / 持久化 / 可观测等）。
2. **Given** 一个刚完成顶层包导入的进程，**When** 检查已加载模块清单，**Then** 清单中不含契约层 / 图定义 / 运行时 / 持久化 / 可观测任何子模块。
3. **Given** 一个只导入了契约层的进程，**When** 检查已加载模块清单，**Then** 清单中除顶层包与契约层外不含任何 freegraph 子模块。
4. **Given** 一次刻意引入内部模块引用的改动，**When** 流水线运行静态断言，**Then** 断言失败并阻断合入。

---

### Edge Cases

- **顶层包被导入、但其子模块未被连带加载**：此时访问子模块属性会失败（明确报错），而不是静默把整个内部层拉进内存——这正是「惰性」契约的可观察后果。
- **契约层导入时环境中恰好装有 LangChain 家族包**：契约层的存在与这些包**不得**改变任何行为（不得读取其环境变量、不得触发其遥测、不得受其影响）。
- **状态字典中某 key 的值为空（`None`）**：仍属于「当前有值的 key」，必须出现在节点入参中——与「空 channel 的 key 不得出现」是两件事，不可混淆。
- **用户用宽泛的 `StateDict` 标注、还是用自己的 `TypedDict` 标注节点签名**：两者都被接受，内核不校验注解与状态 schema 是否一致（鸭子类型）——因此「稀疏入参」这一事实 MUST NOT 由内核强制纠正，只由文档与类型注解的自觉使用承担。
- **命令原语的三个语义位全部缺省（历史基线 · 已被 FR-102 取代）**：2026-11-05 旧口径为「非法输入 · 构造即抛 `FreegraphError`」；**现行口径**为**合法**——上游 `Command` 无构造期校验，`Command()` = 什么都不做（见 FR-102）。
- **命令原语的语义位「显式给了但内容为空」**：合法，语义为「该位不产生动作」（例如 `update={}` 表示不写入任何状态、`goto=()` 表示不跳转）——与「未提供」（`None`）必须区分对待。⚠️ **2026-12-03**：`goto` 的**缺省值已是 `()`**（FR-102）⇒ 「未给 `goto`」与「显式 `goto=()`」载体值相同，均为空序列；只有**显式 `goto=None`** 才得到 `None`。
- **命令原语的「恢复」与「跳转」同时出现**：合法，两者是独立语义位，互不排斥。
- **用户把节点命名为 `__parent__`**（撞上父图哨兵值）：该名字视为**保留名**——运行时 MUST NOT 让它与「跳向父图」产生歧义（节点名校验归 **B7F2 / B9F1**，本 feature 只冻结「该名字属保留名」这一约定）。
- **命令原语的跳转目标为空**：等同于「不跳转」——`goto=()`（缺省或显式）与 `goto=None`（显式无跳转）在运行期同义，但载体值可区分（FR-102）。
- **快照的 `next` 为空元组**：表示该快照之后无待执行节点（运行已结束 / 等待外部输入）。
- **快照的 `created_at` 时区与格式（历史基线 · 现行口径见 FR-004 注记）**：格式约定仍为 UTC 的 ISO-8601；但**现行代码/上游**已把类型放宽为 `str | None`（上游同款 · `langgraph/types.py:694`），字段仍需显式传入（无缺省），值**可为 `None`**。
- **异常子类名单在未来版本新增**：基类名一旦冻结不得更改，上层只捕获基类即可继续工作。
- **契约层被以相对导入方式在包内引用**：行为须与绝对导入一致。
- **用户环境中恰好存在同名第三方包**：契约层的公开符号须使用绝对导入，不得被同名字符串劫持。
- **隔离环境安装 freegraph 基础包时**：不得因 extras 未安装而使契约层导入失败。
- **运行入口收到裸 dict 配置**（智能体上下文本就是 JSON，裸 dict 是常态）：须能无摩擦地转成运行配置，调用方不必逐字段搬运——这是本 feature 冻结「裸 dict 构造路径」的直接动因。
- **裸 dict 里出现已知九字段之外的陌生键**：默认路径 MUST 抛出 `FreegraphError` 并在消息中点名那个键（配置拼写错误 MUST 当场暴露，而非静默吞掉）；走 `ignore_unknown=True` 宽松开关时则忽略未知键。
- **`created_at` 的格式不符不在构造期报错**：本 feature 只冻结字段与格式约定（FR-004），契约层**不因 `created_at` 不匹配 UTC ISO-8601 而在构造期抛错**——格式合规是生产者（各持久化后端）的责任（构造期校验边界见 Assumptions）。
- **`Command(resume=None)` 与「恢复值为 `None`」不可区分**：`resume` 的缺省值即 `None`，故「恢复一个取值恰为 `None` 的中断」与「未提供恢复值」在当前注解（`resume: Any | None = None`）下无法区分。本 feature **不改该注解**（现行载体见 FR-102），此限制记在案——若将来需要区分，须走**契约修订**（与宪法 §Governance 的修订流程一致：说明「变更了什么 / 为什么 / 受影响的类型与特性 / 迁移方案」），并同步更新 `contracts/public-api.md` 的冻结面速查，不得就地改型。
- **`StateSnapshot.metadata` 传入 `None`（现行口径）**：`StateSnapshot.metadata` 的类型已放宽为 `Mapping[str, Any] | None`（上游同款 · `langgraph/types.py:692`）⇒ 传入 `None` **合法**，构造期的防御性拷贝在 `None` 时**跳过**（不执行 `dict(None)`）。`RunConfig.metadata` 仍为 `Mapping[str, Any]`（非可空）——两者**类型不同**，不得混用口径。

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 系统 MUST 提供契约层包，导入成功且不产生任何运行时副作用——不读环境变量、不发起网络请求、不加载任何内部层模块。
- **FR-002**: 系统 MUST 定义**状态字典**类型，表示图状态的**稀疏字典**（只包含当前有值的 key）；类型上 MUST 与 `dict[str, Any]` 兼容，MUST NOT 自造并行状态类型体系，MUST NOT 要求用户继承任何 freegraph 基类。**MUST NOT 支持按 schema 参数化**（不提供 `StateDict[MySchema]` 写法）——需要具体字段补全的用户改用自己的 `TypedDict` 标注节点签名；内核 MUST NOT 校验节点注解与状态 schema 的一致性（鸭子类型）。
- **FR-003（历史基线 · 2026-11-05 · 已被 FR-102 取代，不再具规范性）**: 旧口径为「命令原语三语义位至少填一个；三者全空即抛 `FreegraphError`；`goto: str | Sequence[str] | None`；本 feature 不导出 `Send`」。该口径已被上游 `langgraph 1.2.11`（`types.py:798-848` 无构造期校验）与当前代码证伪。**现行口径见 FR-102**：`Command()` 合法；`goto: str | Send | Sequence[str | Send] | None = ()`；`Command.PARENT == "__parent__"` 与「`__parent__` 是保留名」仍有效。原文存档于本文件 git 历史与 2026-11-05 冻结记录。
- **FR-004（历史基线 · 2026-11-05 · 现行为八字段）**: 旧口径为「七字段」；**现行** `StateSnapshot` 为 **八字段**（上游同款 · `langgraph/types.py:683-701`）：`values` / `next` / `config` / `metadata` / `created_at` / `parent_config` / `tasks` / `interrupts`，字段名与顺序即冻结面。类型：`metadata: Mapping[str, Any] | None`、`created_at: str | None`、`parent_config: RunConfig | None`、`tasks: tuple[PregelTask, ...]`、`interrupts: tuple[Interrupt, ...]`，其余同旧条。**运行期承接方**：B14F1 / B15F1。
- **FR-005（历史基线 · 2026-11-05 · 现行为九字段）**: 旧口径为「四字段」；**现行** `RunConfig` 为 **九字段**（见 FR-103）：`thread_id` / `context` / `metadata` / `tags` / `configurable` / `max_concurrency` / `recursion_limit` / `run_name` / `run_id`。`metadata` 为 `Mapping[str, Any]`、`tags` 为 `Sequence[str]`；MUST NOT 复用 LangChain 家族的运行配置类型（复用即把 `langsmith` 拖回依赖树）。
- **FR-006**: 系统 MUST 提供统一异常体系：一个统一基类 **`FreegraphError`** + `InvalidUpdateError`（节点返回了状态 schema 中不存在的 key）+ `GraphRecursionError`（递归超限）+ `GraphInterrupt`（节点主动中断）。三个子类 MUST 全部派生自 `FreegraphError`，`FreegraphError` MUST 派生自内置异常基类。基类名 `FreegraphError` 即冻结面，不得再改。**三个异常 MUST 各自暴露结构化属性，且属性名即冻结面**（错误消息只是给人看的摘要，上层 MUST NOT 需解析消息才能取到细节）：`InvalidUpdateError.invalid_keys` MUST 给出「状态 schema 中不存在的 key」列表（实现为 `tuple[str, ...]`，顺序保持）；`GraphRecursionError.recursion_limit` 与 `GraphRecursionError.current_step` MUST 分别给出「递归上限」与「已达步数」；`GraphInterrupt.payload` MUST 给出中断载荷**序列** `tuple[Interrupt, ...]`（**上游同款** · `langgraph/errors.py:102-107`），元素带 `.value` 与 `.id`（契约 **C17**）；异常实参 `args[0]` 即该序列。**`message` 缺省时自动生成的摘要 MUST 使用英文**（面向下游消费者与上游报错的逐条对照）；而三个异常类的 docstring 沿用项目现有的中文文档惯例。⚠️ **历史注记**：2026-11-05 旧口径「单个载荷对象」已被 P3 取代，仅作历史。
- **FR-007**: 契约层 MUST **零**第三方运行时依赖——基础安装（不含任何 extras 变体）的依赖闭包 MUST 为**空集**；MUST NOT 引入任何第三方运行时依赖。**最低 Python 版本为 3.11**（3.11 起 `Self` / `NotRequired` / `Required` / `TypeVarTuple` / `Unpack` / `LiteralString` / `dataclass_transform` 均在标准库内，故无需 `typing-extensions` 兜底；见 Clarifications 的「Session 2026-11-05（实现阶段 · 依赖剥离与最低版本上调）」）。
- **FR-008**: 契约层 MUST NOT import 任何 freegraph 内部模块（运行时 / 图定义 / 持久化 / 可观测等）。
- **FR-009**: 本层导出的全部类型 MUST 具备完整类型注解，且包 MUST 随发行产物发布 `py.typed`（PEP 561）。
- **FR-010**: 本 feature 新建的**每一个源文件 MUST 携带署名头**（宪法原则 X）：`# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph`（模块 docstring 仍 MUST 是首个语句）。**范围含仓库内新增的测试文件**（`tests/` 下的 `.py`）——原则 X 的「仓库内的脚本」按「本仓库新增的一切 `.py` 源文件」执行；例外仅 `py.typed` 与 `harness/demo/target.py`（宪法原文的例外清单）。
- **FR-011**: 顶层包 MUST 保持惰性——MUST 只暴露 `__version__` 等元信息，MUST NOT 导入契约层 / 图定义 / 运行时 / 持久化 / 可观测任何子模块；导入顶层包 MUST NOT 连带加载内部层。
- **FR-012（历史基线 · 2026-11-05 · 现行见 FR-107）**: 旧口径为「四个核心类型与异常体系」；**现行**「本层全部公开类型（**23 个**）」的最终定义（名称、字段、字段语义、表示形态）MUST 落盘并记入 feature 验收记录，作为后续 feature 的唯一引用基准。符号清单以 **B2F1 `contracts/public-api.md` §0** 为准。
- **FR-013**: 契约层 MUST NOT 读取任何环境变量（`LANGSMITH_*` / `LANGCHAIN_*` / `LANGGRAPH_CLOUD_LICENSE_KEY` 一律不读），MUST NOT 发起任何出站请求。
- **FR-014（历史基线 · 2026-11-05 · 现行表示形态见下）**: 旧口径为「四类型均不可变类 + 构造期两条校验」。**现行表示形态**：`StateDict` = 与 `dict[str, Any]` 兼容的类型别名；`Command` / `StateSnapshot` / `RunConfig` / `TimeoutPolicy` = **frozen dataclass**；**`Send` = 可变类**（FR-101）；**`Interrupt` = 非 frozen `dataclass(init=False, slots=True)`**（FR-104）；**`PregelTask` = `NamedTuple`**（FR-105）。`Command.PARENT == "__parent__"` 不变；`RunConfig.from_dict(d)` 的裸 dict 路径不变（键集以**现行九字段**为准；默认严格、未知键抛 `FreegraphError`；`ignore_unknown=True` 走宽松）。**构造期校验现行只剩一条**——`RunConfig.from_dict` 的未知键判定；`Command()` 三语义位全空的校验已删除（FR-102），其余值一律不校验。
- **FR-015（历史基线 · 2026-11-05 · 已被 FR-107 取代，不再具规范性）**: 旧口径为「公开符号面 = 四核心类型 + 异常体系（8 个）；MUST NOT 导出 `Send`」。**现行口径见 FR-107**：公开符号面由 **B2F1 `contracts/public-api.md` §0** 唯一维护，经本增量后为 **23 个**；`Send` 已导出（B11F1），`Interrupt` / `PregelTask` 已导出（P3），`TimeoutPolicy` 由本增量新增；`interrupt` 仍不属契约层公开符号（B10F1 门面转出）。
- **FR-016（历史基线 · 2026-11-05 · 现行符号数见 FR-107）**: 系统 MUST 落两份**活文档**：① 仓库根的 `THIRD_PARTY_NOTICES`；② `README.md` 的「API 兼容矩阵」章节——逐个列出本层**现行 23 个**公开符号，各自标注「行为等价 / 部分等价 / 不支持」并说明差异。两份文件 MUST 覆盖本 feature 引入的全部公开面与依赖；`README.md` MUST 另含**「独立实现、非 LangChain Inc. 产品」**的声明（宪法原则 IX）。本 feature 只负责**建立并填入本层内容**，**补全与定稿归 B24F1**（立项书 §5.2）。

### Key Entities

- **状态字典（`StateDict`）**: 图状态的稀疏映射，只含当前有值的 key；**表示形态 = 与 `dict[str, Any]` 兼容的类型别名（不支持按 schema 参数化）**；对应契约 C1 / C4 / C6；用户自有的状态 schema 由标准 `TypedDict`（或 Pydantic）表达，本类型只是「运行时传给节点的稀疏字典」的类型名。
- **命令原语（`Command`）**: 节点返回的命令，承载跳转 / 写入 / 恢复 / 目标图**四个语义位**（**可任意组合；`Command()` 合法**）；`goto: str | Send | Sequence[str | Send] | None = ()`（缺省 `()`；显式 `None` 容忍；可含 `Send`）；`update` / `resume` / `graph`（`graph=Command.PARENT` = 最近父图，运行期语义归 B10F1）；类级常量 `Command.PARENT` = 字符串哨兵 `"__parent__"`；**表示形态 = frozen dataclass**；对应契约 C16 / C17。**现行口径见 FR-102**。
- **状态快照（`StateSnapshot`）**: 某一时刻的状态 + 待执行节点 + 任务 + 中断的完整载体；**现行八字段** `values` / `next` / `config` / `metadata: Mapping[str, Any] | None` / `created_at: str | None` / `parent_config: RunConfig | None` / `tasks: tuple[PregelTask, ...]` / `interrupts: tuple[Interrupt, ...]`；**表示形态 = frozen dataclass**；对应契约 **C19**（checkpointer 协议所承载的**快照形状**——C19 本身是 checkpointer 协议，归 B2F1）。**现行口径见 FR-004 注记**。
- **运行配置（`RunConfig`）**: 单次运行的配置载体；**现行九字段**（见 FR-103）；`context` 是独立通道（不塞进 `configurable`，C21）；**表示形态 = frozen dataclass + `from_dict` 裸 dict 构造路径（默认严格、未知键抛错，可切宽松）**；`run_id: uuid.UUID | None`（运行期仍忽略）、`recursion_limit: int = 10007`；对应契约 C22。
- **内核异常基类（`FreegraphError`）**: 三个具名子异常的共同基类，派生自内置异常基类；上层只捕获它即可兜住全部内核错误。
- **`InvalidUpdateError`**: 节点返回了状态 schema 中不存在的 key；**结构化属性 = `invalid_keys`**（未知 key 列表）。
- **`GraphRecursionError`**: 递归超限；**结构化属性 = `recursion_limit`（递归上限）+ `current_step`（已达步数）**。
- **`GraphInterrupt`**: 节点主动中断；**结构化属性 = `payload`**——现行形态为 **`tuple[Interrupt, ...]` 序列**（上游同款 · `langgraph/errors.py:102-107`），元素为 `Interrupt`（带 `.value` / `.id`）。
- **`Interrupt`**: 一次中断的载荷；**非 frozen `dataclass(init=False, slots=True)`**；`value: Any` / `id: str = "placeholder-id"`；`from_ns(value, ns)` / `interrupt_id` 见 FR-104。
- **`PregelTask`**: 一个任务的定格；**`NamedTuple`**，七字段（`id` / `name` / `path`（必填）/ `error` / `interrupts` / `state` / `result`）见 FR-105。
- **`TimeoutPolicy`**: 节点尝试的超时策略载体；frozen dataclass，`run_timeout` / `idle_timeout` / `refresh_on` + `coerce`，见 FR-106。

### Out of Scope

- 不实现任何运行时行为：无调度、无 channel、无状态读写。
- 不实现 `invoke` 入口「容忍裸 dict 配置」这一运行时行为本身（属 **B7F3**）——本 feature 只冻结 `RunConfig` 提供了裸 dict 构造路径，使该行为将来落地时无需改动已冻结的类型形状。
- 不定义节点函数协议与 4 类协议（`Node` / `Checkpointer` / `TraceSink` / `Store`）——属 **B2F1**。
  > **后续更名注记（2026-11-06 · B2F1 澄清 Q1）**：上文的 `Node` 指**节点函数协议**，
  > 其名在 B2F1 已定为 **`NodeFunc`**（`Node` 一词此后**唯一**指图结构节点元素）——
  > 本行**保留原文**作为历史记录，权威口径见 `specs/b2f1-contracts-protocols/contracts/public-api.md` §1.1。
  - 注：`Store` 协议（**C20**）虽**仍冻结**，但 v1 无实现（B17 已砍，2026-11-05）——契约层保留它是为了 freechain 的设计输入不被破坏。
- 不定义公开 API 门面 `freegraph/graph.py`——属 **B2F2**。
- 不搭建 `pyproject.toml` 的 **extras 划分** / CI 门禁——属 **B3F1**（本 feature 只按 Clarifications「Session 2026-11-05（实现阶段 · 依赖剥离与最低版本上调）」把依赖白名单改为**空**并把 `requires-python` 抬至 3.11，**MUST NOT** 新增 extras、**MUST NOT** 新增第二发行包）。
- 不实现 `Send` / `interrupt` 的具体运行时语义；**现行** `Send` 已由本层导出（B11F1），`interrupt` 仍由门面转出（B10F1）；`Interrupt` / `PregelTask` / `TimeoutPolicy` 在本增量后均为本层公开符号（见 FR-107）。
- **不补全也不定稿** API 兼容矩阵与 `THIRD_PARTY_NOTICES` —— 本 feature 只建立两份活文档并填入本层内容（FR-016），补全与定稿归 **B24F1**（立项书 §5.2）。
- 不新增第二个发行包（D1 已拍板 2026-11-04：契约层 = 主发行包内的子模块）——`pyproject.toml` 保持单一发行包 `freegraph` + extras。
- 不为 freegraph 之外的项目实现任何 LangChain 替代能力（属 freechain 仓库）。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 在隔离环境（只安装 freegraph 基础包）执行契约层导入成功，且该导入的耗时与一次普通本地模块导入同量级（无网络往返、无磁盘上的额外加载动作）。
- **SC-002**: 递归展开 freegraph 自身声明的依赖后，**基础安装（不含任何 extras 变体）**的依赖闭包为**空集**——无 `langsmith` / `langchain*` / `langgraph*`，亦无 `typing-extensions`。（**extras 变体的闭包另按宪法依赖白名单校验**——只允许白名单内的包；extras 由 **B3F1** 引入，本 feature 尚无 extras。）
- **SC-003**: 静态扫描断言：契约层模块的导入图中**零**条指向 freegraph 内部模块的边（违反即流水线失败）。
- **SC-004（历史基线 · 现行见 SC-101…SC-106）**: 旧口径为「四个核心类型」；**现行**「本层全部公开类型的字段与注解 **100%** 覆盖」，可由标准类型自省工具完整解析（不出现未解析的字符串注解）。
- **SC-005（历史基线 · 现行见 SC-101…SC-106）**: 异常体系满足「三子异常同基类、基类派生自内置异常基类」的结构约束，且基类可被单独捕获（三者无一漏网）；三个异常的结构化属性（`invalid_keys` / `recursion_limit` 与 `current_step` / `payload`）MUST 可直接读取，无须解析错误消息。⚠️ **2026-12-03**：旧句「构造三个语义位全缺省的命令原语时抛出的错误同样可被基类捕获」**已失效**——`Command()` 现为合法（FR-102）。
- **SC-006**: **顶层包惰性**——导入顶层包后已加载模块清单中**不含**契约层 / 图定义 / 运行时 / 持久化 / 可观测；导入契约层后，已加载模块清单中**不含任何 freegraph 内部层模块**（契约层自身的子模块——如类型模块、异常模块——不受此限；另加标准库）。
- **SC-007**: 本 feature 新建的源文件 **100%** 携带署名头，且模块 docstring 为首个语句（静态扫描可判定）。
- **SC-008（历史基线 · 现行见 SC-106）**: 本层公开类型与异常体系的冻结记录（名称 / 字段 / 字段语义 / 表示形态）写入 feature 验收记录，后续 feature 引用时零歧义。

## Assumptions

- 状态 schema 由用户以标准 `TypedDict`（或 Pydantic）表达；freegraph 不要求用户继承任何基类（依据：C1「接受任意 schema，不要求继承任何基类」）。
- 状态字典采用**类型别名**而非新造类：这是「与 `dict[str, Any]` 兼容」的硬约束的直接推论——若它是独立类，用户节点函数注解 `state: StateDict` 收到普通 dict 时类型检查不通过。
- 自由链（freechain）侧的适配成本由发起者评估为可接受：转换发生在 freechain 边界、写一次约 5–10 行、且因字段清单在本 feature 冻结而不必再改；freechain 的终端用户看不到本层的运行配置类型。
- `invoke(input, config=None) -> dict` 返回**完整状态**；本 feature 只冻结「返回类型是状态字典」这一点（依据：C11）。
- `context` 是**独立通道**，不塞进 `configurable`（依据：C21）。
- **`run_id`（历史基线 · 2026-11-05；现行见 FR-103）**：旧口径为「运行期产物 · 不进 `RunConfig` 字段清单」。**现行**：`RunConfig` **已含** `run_id: uuid.UUID | None`（P3 + 本增量注解对齐）；但**运行期仍忽略该字段**，由运行时在每次 `invoke` / `stream` 开始时生成 `uuid4().hex` **字符串**（B8F2 X-5 / B18F1）⇒ 登记「注解对齐 / 运行期忽略」的 **DIFF**。
- `StateSnapshot` 的 `tasks` / `interrupts` 元素类型**已收紧**为 `PregelTask` / `Interrupt`（**上游同款** · P3）；本 feature 冻结字段名、字段类型与字段语义。
- **容器防御性拷贝（范围已定）**：`StateSnapshot` **只拷 `metadata`**（`metadata is None` 时跳过）；`RunConfig` **拷 `metadata` + `tags` + `configurable`**——各自拷为自身持有的新容器（`dict(...)` / `tuple(...)`），MUST NOT 与调用方传入的容器共用同一对象。拷贝为**浅拷贝**：嵌套容器仍与调用方共享同一对象——本 feature 不深拷。
- **拷贝策略的边界**：防御性拷贝**仅覆盖上列 `metadata` / `tags` / `configurable`**；`StateSnapshot.values`、`Command.update`、`Command.goto` 装的是可变容器，按「浅不可变」口径**不拷贝**（调用方事后修改其内容可被观察到）。`Send` 现为**可变类**（FR-101），不属于「不可变记录」，不适用本拷贝口径。
- **`metadata` 的可变性约定**：`RunConfig.metadata` 与 `StateSnapshot.metadata` **均为只读语义**；但类型不同——`RunConfig.metadata: Mapping[str, Any]`（非可空），`StateSnapshot.metadata: Mapping[str, Any] | None`（**可空** · 上游同款）。`tags` 统一为 `Sequence[str]`。需要新增键时由调用方**重建整个对象**，而非就地修改。
- **构造期校验边界（现行只剩一条）**：契约层在构造期**只执行一条已冻结的校验**——`RunConfig.from_dict` 遇未知键 ⇒ 抛 `FreegraphError`。⚠️ **2026-12-03**：旧条 ①「`Command()` 三语义位全为 `None` ⇒ 抛 `FreegraphError`」**已删除**（上游同款 · FR-102）。其余一律**只做类型注解、不校验值**：`created_at` 的格式、`thread_id` / `run_id` 的实际类型、`tags` 元素类型、`recursion_limit` 的 `None` 等**均不在构造期校验**——格式与类型由生产者与调用方保证。
- **`RunConfig` 九个字段的具体注解**（**自本 feature 起冻结**）：`thread_id: str | None` / `context: Any` / `metadata: Mapping[str, Any]` / `tags: Sequence[str]` / `configurable: Mapping[str, Any]` / `max_concurrency: int | None` / `recursion_limit: int`（缺省 **10007** · FR-103）/ `run_name: str | None` / `run_id: uuid.UUID | None`。冻结范围 = **字段注解本身**（`StateSnapshot` 为八字段）；后续 feature 只能**新增字段**、不得改动已有字段的注解。`tasks` / `interrupts` / `payload` 的元素类型已由 P3 收紧为 `PregelTask` / `Interrupt`。
- 顶层包沿用仓库既有形态（仅 `__version__` 元信息）；本 feature 不新增任何顶层导出符号。
- 隔离安装沿用仓库既有 `pyproject.toml`，但按 Clarifications「Session 2026-11-05（实现阶段 · 依赖剥离与最低版本上调）」把**必装依赖白名单改为空**（基础安装零第三方依赖）、`requires-python` 抬至 **3.11**；本 feature 不新增 extras、不新增发行包。
- 依赖闭包检查以 `importlib.metadata.requires()` 递归展开为准（宪法质量门禁第 2 条）。
- 「类型注解完整」的可判定口径 = 标准类型自省工具能解析出全部注解（含嵌套/继承成员），不依赖任何外部检查器；**`StateDict` 是类型别名而非类**，其可判定口径 = `typing.get_origin(StateDict) is dict` 且 `StateDict == dict[str, Any]`（**不得**用 `isinstance(x, StateDict)` 判定——参数化泛型不是合法的 `isinstance` 第二参数，会抛 `TypeError`）。

## 依据

- 立项书 §5.1（L1 契约层 · ARCH-1/2/3/4）、§5.2（B1F1 行）、§5.3（C1–C27 契约表）、§5.3.1（C22 / C23 字段级约定）、§5.4（4 类协议 + 4 种数据格式）、§5.5（依赖策略）、§9.1（7 项质量门禁）、§12 的 **D1 决议**（2026-11-04：v1 同包子模块 + 顶层包惰性约束）。
- 宪法 `.specify/memory/constitution.md`：原则 I（零 LangSmith 依赖）、原则 II（内核纯净）、原则 VI（规格驱动）、原则 VII（职责边界与内核契约）、原则 X（文档合规义务）。
- 契约权威：`harness/reports/Q8-图运行时最小契约.md` §3.4（C1–C27）+ §3.4.1（C27 增补 + C22 / C23 字段约定，2026-11-05 · D11）。
- 架构与 feature 拆解：`harness/prompts/guide.md` §2.3 / §4.3。
- 本 feature 提示词初稿：`harness/features/B1F1_契约层骨架.md`。
- **2026-12-03 载体对齐增量**：`COMPAT.md` 的「B1F1 契约层 · 改」行（撤销 Y-01 / Y-03）· 上游 `langgraph 1.2.11`（`types.py` 的 `Send` / `Command` / `Interrupt` / `PregelTask` / `TimeoutPolicy`）· `langchain-core 1.8.4`（`runnables/config.py:109,124`）· 当前代码 `src/freegraph/contracts/types.py` · 权威符号面 `specs/b2f1-contracts-protocols/contracts/public-api.md` §0。

---

## B22F1 追加注记（2026-11-20 · 发起者追认）

- **T-1**：`Command` 自本 feature 起**泛型化**（`Command[N]`）。字段（`goto` / `update` /
  `resume` / `graph`）、构造签名、`PARENT` 哨兵与运行期语义**逐字不变**；新增
  `Command[Literal[...]]` 下标能力，仅用于图渲染的类型推断。
- ⚠️ **2026-12-03 载体对齐增量优先**：本条中「逐字不变」的措辞**不再覆盖** `goto` 缺省值——
  现行 `goto` 缺省为 `()`（FR-102）；`Command` 仍为 frozen dataclass、`PARENT` 与运行期语义不变。
