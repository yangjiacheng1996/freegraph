<!-- authority: yes -->

# 通道契约（Channel Contract）—— B5F1 的**唯一权威**

**Feature**: `B5F1` · **Spec**: [../spec.md](../spec.md) · **Plan**: [../plan.md](../plan.md)
**核实环境**: CPython **3.12.3** · 上游 `langgraph` **1.2.11**（基线 2026-11-08）·
**增量核实环境**: `.venv` CPython **3.11** · `langgraph` **1.2.11**（**2026-12-06
实测重核实** · §8 全部锚点同批核实 · 换版本 MUST 重新核实）

> **本文件是「通道长什么样、怎么用」的**唯一权威**（沿用 B3F1 的层注册表先例：
> 机器可读 Markdown + `<!-- authority: yes -->` 标记）。
> **spec** 讲「**要什么**」（需求与判据）· 本文件讲「**是什么**」（**逐字冻结的数据契约**）。
> ⚠️ 两者冲突时以 **spec** 为准（spec 是上位文档），并 MUST 回修本文件
> （**裁定 17 ①** 据此把 §3.1 的 `clear()` 语义回修为「三类一律 ⇒ 无值」）。

---

## 1. 通道抽象（`Channel`）

| 项 | 契约 |
|---|---|
| 抽象基类 | `Channel`（`abc.ABC`）· 运行时**不可实例化** |
| 抽象方法 | `update(values)` · `get()` · `is_available()` |
| 默认实现 | `clear()` = **无操作**（返回假）· **本 feature 的三类通道全部覆写**它（§3） |
| 构造签名 | `Channel(key: str, value_type: Any)` |
| 属性（只读） | `key: str` · `value_type: Any` · `value: Any` · `reducer: Callable \| None` · `typ: Any` · `ValueType: Any` · `UpdateType: Any` |
| 公开属性集合 | **恰好** {`key`, `value_type`, `value`, `reducer`, `typ`, `ValueType`, `UpdateType`}（MUST NOT 更多）<br>⚠️ **2026-11-12 · 上游对齐 P2-a**：由**四项**扩为**七项**（**只增**）—— 新增 `typ` / `ValueType` / `UpdateType`（上游 `BaseChannel` 的同名成员 · `langgraph/channels/base.py:22,28-38`）⇒ 支撑「**每次运行新建通道实例**」的多会话隔离 |
| **上游同款的方法**（**2026-11-12 · P2-a**） | `copy()` · `checkpoint()` · `from_checkpoint(value)` · `consume()` · `finish()`（上游 `base.py:40-120`）⇒ 见 §2.1 |
| **路由型的 `guard`** | `EphemeralValue(key, value_type, guard=True)`（上游 `ephemeral_value.py:23-26`）⇒ `guard=False` 时**一步内多值不报错**、取**末值**（上游的路由用途） |

## 2. 四个操作的语义（**逐字冻结**）

> ⚠️ **2026-11-12 · 上游对齐 P2-a 补**：四个操作**保持不变**（冻结面**未动**）⇒ 另新增
> **§2.1 的上游同款方法**（**只增**）⇒ 目的是让「**每次运行新建通道实例**」得以实现
> （上游同款 · `langgraph/pregel/_checkpoint.py:229-277` 的 `channels_from_checkpoint`）
> ⇒ **多会话隔离**（同一份图规格可并发跑多次而互不干扰）。


| 操作 | 入参 | 返回 | 语义 | 失败行为 |
|---|---|---|---|---|
| `update` | `values: Sequence[Any]` | `bool` | 把「本步的写入序列」并入通道 | 一步内多值 ⇒ `InvalidChannelUpdateError`（**值不变**） |
| `get` | — | 当前值 | 取回通道当前值 | 无值 ⇒ `EmptyChannelError` |
| `is_available` | — | `bool` | 判定「有值 / 无值」 | **恒不抛错** |
| `clear` | — | `bool` | 把通道恢复到「无值」 | 无异常；已是「无值」⇒ 返回假 |

### 2.1 `update()` 返回值的口径（**冻结**）

- 返回「**本次调用是否写入了值**」；
- **写入序列非空 ⇒ 恒为真**（**哪怕**归约后的新值与旧值**逐字相等**）；
- **写入序列为空 ⇒ 为假**（且通道值**不变**）；
- **MUST NOT** 被解释为「通道的值是否发生了变化」；
- **MUST NOT** 被解释为「通道是否**处于**某个状态」。

> **上游对照**：`last_value.py:67` · `binop.py:144` · `ephemeral_value.py:68`（恒真）·
> `pregel/_algo.py:319-324`（调度层用它判断「本步通道是否被更新」）。

### 2.2 `clear()` 返回值的口径（**冻结**）

- 返回「**状态是否真的变化**」：从「有值」清成「无值」⇒ 真；已是「无值」⇒ 假。
- **三类通道一律**适用（裁定 17 ①）：从「有值」清成「无值」⇒ 真（覆盖型 / 归约型 / 路由型同构）。

## 3. 三类通道的语义

### 3.1 `LastValue`（覆盖型 · C3）

| 项 | 契约 |
|---|---|
| 归约器 | **无**（`reducer is None`）· **从不**调用任何归约器 |
| 初始状态 | **无值** |
| 空值推导 | **不推导** |
| 写入（1 个值） | **覆盖**（旧值丢弃）⇒ 值 == 该值 |
| 写入（多于 1 个值） | 抛 `InvalidChannelUpdateError`（**值不变**） |
| 写入（空序列） | 无操作（返回假） |
| `clear()` | **覆写** ⇒ **无值**（已是「无值」⇒ 无操作、返回假）· spec FR-009 / 裁定 17 ① |

### 3.2 `BinaryOperatorAggregate`（归约型 · C2）

| 项 | 契约 |
|---|---|
| 归约器 | **按引用**持有（`channel.reducer is operator.add`） |
| 空值推导 | ① 剥 `Annotated` / `Required` / `NotRequired`（逐层）→ ② 抽象容器映射（`Sequence`/`MutableSequence`→`list`；`Set`/`MutableSet`→`set`；`Mapping`/`MutableMapping`→`dict`）→ ③ `typ()`（成功 ⇒ 初始值为空实例；**失败 ⇒ 初始「无值」，构造不失败**） |
| 空值的**独立性** | 每次构造**新建** ⇒ 两个同类型通道的空值**不是同一对象** |
| 写入（有值） | `值 = reducer(写入前的值, 新值)`；多值**按序**逐个归约 |
| 写入（无值 · 首次） | **直存首个值**（**单值**写入时归约器调用次数 == **0**；多值写入 ⇒ 首个直存、其余按序归约 · 裁定 17 ④） |
| 归约器抛错 | 异常**向上传播**；通道值**不变** |
| 写入（空序列） | 无操作（返回假） |
| `clear()` | **覆写** ⇒ **无值**（**不回到**初始空值） |

### 3.3 `EphemeralValue`（路由型 · C7 / C8）

| 项 | 契约 |
|---|---|
| 归约器 | **无** |
| 初始状态 | **无值** |
| 空值推导 | **不推导** |
| 写入（1 个值） | 覆盖为最新值 |
| 写入（多于 1 个值） | 抛 `InvalidChannelUpdateError`（**值不变**） |
| 写入（空序列） | 无操作（返回假）—— ⚠️ **清空走 `clear()`**，不靠空序列 |
| `clear()` | **覆写** ⇒ **无值**（**清空后的终态**）；已是「无值」⇒ 返回假（幂等） |

## 4. 映射契约（B4F1 → 通道）

| 入口 | 入参 | 返回 | 语义 |
|---|---|---|---|
| `build_channel` | 一个 `ChannelSpec` | 一个 `Channel` | 有归约器 ⇒ `BinaryOperatorAggregate`（归约器**同一引用** · 值类型 = 规格的 `value_type`）；无归约器 ⇒ `LastValue` |
| `build_channels` | 一份 `SchemaSpec` | `dict[str, Channel]`（**保序** · **可变** · 下游可增补内部通道 · research D-14） | 每个 key **恰一个**通道；键序 == `SchemaSpec.keys` 序 |

**规则**

| # | 规则 |
|---|---|
| M-1 | schema → 通道的派生**只**经由上述两个入口（MUST NOT 由调用方拼装通道类） |
| M-2 | **路由通道不由 schema 派生** ⇒ `EphemeralValue` MUST 支持**直接实例化** |
| M-3 | 规格标注「有归约器」但归约器为**空** ⇒ 构造期抛**内置 `ValueError`** |
| M-4 | 映射**保序**；通道数 == key 数 |

## 5. 错误契约

| 错误类型 | 继承 | 结构化字段 | 触发 | 消息 |
|---|---|---|---|---|
| `EmptyChannelError` | `FreegraphError`（**仅**） | `key` | `get()` / `value` 读「无值」通道 | **英文摘要**（点名 key） |
| `InvalidChannelUpdateError` | `FreegraphError` **且** `ValueError` | `key` · `received_count` · `expected_count`（恒为 1） | 一次 `update` 收到多于一个值 | **英文摘要**（点名 key + 计数） |

**规则**

| # | 规则 |
|---|---|
| E-1 | 二者**定义在 L2**（`freegraph.runtime`）⇒ **不进**契约层 18 符号面 / 门面 7 符号面 |
| E-2 | 用户侧 `except FreegraphError` **均**能捕获；读字段 MAY 从 `freegraph.runtime` import 具体子类 |
| E-3 | 错误对象 **MUST NOT** 携带用户写入的**值本身**（只带 `key` 与计数） |
| E-4 | `EmptyChannelError` **MUST NOT** 继承 `ValueError`（「读到无值」是正常信号） |
| E-5 | 构造期的**编程错误**用**内置** `TypeError` / `ValueError`（MUST NOT 新增错误类型承载它） |

## 6. 状态与规模的不变量（**逐条可断言**）

| # | 不变量 |
|---|---|
| I-1 | **公开**属性（7 个 `property`）集合**恰为** {`key`, `value_type`, `value`, `reducer`, `typ`, `ValueType`, `UpdateType`} **且** **实例槽位**集合 ⊆ {`_key`, `_value_type`, `_value`, `_reducer`} ∪ {`_guard`}（澄清轮 **Q15** · MUST NOT 以 `dir()` / `vars()` 判定）· **子类 MUST NOT 引入新槽**（除 `EphemeralValue` 的 `_guard` · 上游同款）（⇒ 实例 MUST NOT 拥有 `__dict__` · 裁定 17 ①）· **公开属性的收集 MUST 沿 MRO**（`type(ch).__dict__` 只含该类自身定义的属性）<br>⚠️ **2026-11-12 · 上游对齐 P2-a**：由 4 项扩为 **7 项**（**只增** · 上游 `BaseChannel` 同名成员） |
| I-2 | 通道**不持有**其它通道 / 状态表的引用 ⇒ ① **引用类型白名单**（直接引用集合中 MUST NOT 出现 `dict` / `SchemaSpec` / 其它 `Channel` 实例 · 裁定 17 ③）；② `len(gc.get_referents(ch))` 与 schema 的 key 数**无关**（**辅助**判据 · **探针口径逐字冻结** · MUST NOT 用墙钟耗时 / 数行） |
| I-3 | 「无值」与「值为 `None`」严格可分 |
| I-4 | `is_available()` **恒不抛错**；`get()` 在无值时**必抛** `EmptyChannelError` |
| I-5 | `value` 属性与 `get()` **同义**（无值时同样抛 `EmptyChannelError`）⇒ 不存在第三种语义 |
| I-6 | `update()` 返回值 = 「本次调用是否写入了值」 |
| I-7 | 一步内多值冲突 ⇒ 值**不变** |
| I-8 | 归约器抛错 ⇒ 值**不变** |
| I-9 | 归约器**按引用**持有 |
| I-10 | 归约型通道的**首次**写入（通道无值时）**单值**写入 ⇒ 归约器调用次数 == **0**（多值写入 ⇒ 首个直存、其余按序归约 · 裁定 17 ④） |
| I-11 | 两个同类型归约型通道的空值**不是同一对象** |
| I-12 | 清空后**一律**「无值」（**三类通道同构** · 含归约型）；清空**不**回到初始状态（规范性表述见 spec **FR-022 ③**） |
| I-13 | 覆盖型 / 路由型初始「无值」；归约型初始「有值（空值）」或「无值」（类型不可实例化时） |
| I-14 | 通道**浅引用**用户对象（`channel.value is 传入对象`） |
| I-15 | 通道**不校验**写入值类型、**不重做**二元性校验 |
| I-16 | 构造期：不可调用的归约器 ⇒ `TypeError`；「有归约器但为空」⇒ `ValueError` |
| I-17 | 映射保序；通道数 == key 数 |
| I-18 | 归约型通道的 `reducer` **就是**规格里的引用 |
| I-19 | 导入无副作用（`sys.modules` 增量中非标准库条目数 == 0 · 环境变量读取 == 0 · 出站 == 0） |
| I-20 | 通道**无同步原语**；写入入口**只有** `update()`（**2026-11-12 · P2-a**：公开可调用项集合随上游同款方法扩为 {`update`, `get`, `is_available`, `clear`, `copy`, `checkpoint`, `from_checkpoint`, `consume`, `finish`} ⇒ 其中**写入**入口仍**只有** `update()`） |
| I-21 | 错误结构化字段齐备；**不携带**用户值 |
| I-22 | 二者均可被 `except FreegraphError` 捕获；`EmptyChannelError` **不是** `ValueError` |
| I-23 | 名字面逐字一致（4 操作 + 4 属性 + 4 类名 + 2 映射入口 + 2 错误名） |
| I-24 | `LastValueAfterFinish` 可用性 = 有值**且** finished；**新写入必复位 `finished`**；`consume()` 复位双槽；多值**取末值无 guard**（怪癖逐字 · `last_value.py:122-151`） |
| I-25 | `NamedBarrierValue` 可用性 = `seen == names`；非 `names` 值 ⇒ `InvalidUpdateValueError(not_in_names)` 且 `seen` 不变；**全收 `get()` 返回 `None`**（怪癖）；空 `names` ⇒ 空真即可用；`checkpoint()` 按引用返 `seen`（`named_barrier_value.py:56-75`） |
| I-26 | `NamedBarrierValueAfterFinish` 可用性 = finished **且**全收；`consume()` 复位双槽；`finish()` 仅在全收时置位；**`update` 不复位 `finished`**（怪癖 · `:134-167`） |
| I-27 | `AnyValue` **空序列 ⇒ 清除**（有值返真 / 无值返假）—— 空序列行为**逐类上游同款**（与 `EphemeralValue` 的 P2-a 口径同款 · spec 更替登记 #3 勘正版 · `any_value.py:52-58`） |
| I-28 | `Overwrite` ⇒ **覆盖而非归约**（归约器调用次数增量 == 0）· 同批第二个 ⇒ `InvalidUpdateValueError(double_overwrite)` · **binop**：其后普通值跳过（之前照常归约 · 抛错时值 = 首包装值）；**delta**：整批被取代（抛错时值不变）—— 两者都逐字 · MUST NOT 互相统一（`binop.py:132-143` · `delta.py:163-180`） |
| I-29 | `consume()` / `finish()` 缺省 no-op ⇒ 既有三类通道与第三方自定义通道**零改动**（ABC 现状 · `channel.py:161-167`） |
| I-30 | `InvalidUpdateValueError.reason` ∈ 冻结短码集 `{not_in_names, guard_multi_value, double_overwrite}` · 结构化字段**不携带**用户值 · `except FreegraphError` **且** `except ValueError` 可捕获 |
| I-31 | `UntrackedValue` 的 `checkpoint()` 恒 `_MISSING`（never checkpointed）· `from_checkpoint()` 不恢复值 · `copy()` **保值**（MUST 覆写 —— ABC 缺省会丢值）（`untracked_value.py:40-54`） |
| I-32 | `DeltaChannel`：批式归约 `reducer(state, [writes])` · `snapshot_frequency <= 0` ⇒ 构造 `ValueError` · `checkpoint()` 恒 `_MISSING` · 空实例**写入期**推导（不可实例化 ⇒ 异常向上传播 · MUST NOT 套用 FR-006③）（`delta.py:77-79,181-183,193-204`） |

> **完整不变量表**见 [../data-model.md](../data-model.md) §4（同一批条款的展开版）。

## 7. 边界（本契约**不**规定的事）

| # | 不规定 | 归属 |
|---|---|---|
| B-1 | 「读到无值的 key 时返回什么」（稀疏读出口径） | **B5F2** |
| B-2 | 何时调用 `clear()`（super-step 边界） | **B7F1**（调度层）· ⚠️ 步末 MUST **只**对**路由型**通道调用（覆盖型 / 归约型在步末**保留**其值，与上游 `update([])` 的 no-op 效果逐字同构 · 裁定 17 ②） |
| B-3 | 通道状态的 checkpoint / 复制 / 回滚 | **B14F1** |
| B-4 | 通道的**相等判定**与**可打印表示** | **B14F1**（research DR-1） |
| B-5 | `value_type` 的**类型可读文本**投影 | **B4F1** / **B14F1**（research DR-2） |
| B-6 | 上游的 `Overwrite` 旁路值 | **已交付**（2026-12-06 增量 · FR-105 · 落位 = L2 `overwrite.py` · 上游公开 `langgraph.types` 落位的 **DIFF 登记** · 见 §8.8；原「v1.0 不做」处置作废 · DR-3 更替） |

---

## 8. 增量契约面（2026-12-06 · 通道面扩容 · FR-101…FR-106 / FR-110）

> 本节 = 增量新类契约面（**机械套用 data-model §7.1–§7.11** · spec 增量节
> FR-101…FR-106 · 增量 Q1–Q5 = A · 上游锚点 **2026-12-06 实测重核实** ·
> `langgraph 1.2.11`）。**边界**：基线 §1–§7 冻结面**不变**（只增不删）——
> §6 不变量**只增**（I-24…I-32 · 上方已落）· 既有四操作 / 三类通道 / ABC
> **逐字不变**（ABC 零改动 —— 协议面缺省钩子 P2-a 已在 · `channel.py:131-167`）。
> ⚠️ §1 / §6-I-1 的「公开属性**恰为** 7 项」口径对**既有三类**继续成立；
> 新类按 **§8.10 按类加性注册表**扩展（只增 · `EphemeralValue.guard` 先例）。

### 8.0 通用面（新类共同纪律）

| 项 | 契约 |
|---|---|
| 承继 | 7 个新类**各自直承** `Channel`（上游双类**非继承**关系同款 · `named_barrier_value.py:13,84-85`）· ABC **零改动** |
| 构造签名 | **`key` 在前**（freegraph 冻结族 · `key: str` · `value_type: Any` · 增量 Q2 附带定论；上游 `(typ, ...)` 参数序不照抄） |
| 槽位/属性 | 私有槽 + 只读 `property`（`EphemeralValue.guard` 先例）· 加性项见 **§8.10** |
| 协议面（9 项） | `update` / `get` / `is_available` / `clear` + `consume` / `finish`（ABC 缺省 no-op）+ `copy` / `checkpoint` / `from_checkpoint`（**抽象** · MUST 实现） |
| `clear()` 与 `consume()`/`finish()` | **语义分立 · MUST NOT 别名**：`clear` = **无条件** ⇒ 无值（返回「是否发生复位」· 幂等）；`consume` / `finish` = 上游**条件式**逐字 |
| 返回标注 | 字符串前向引用（MUST NOT `typing.Self`(3.13+) / `typing_extensions`(G17)） |
| 消费路径 | **显式构造**（不由 schema 推导 · FR-108 ⑤ · 注解注入属既有 Out of Scope「通道注解形态」· analyze 轮 C2 裁定登记） |
| 依赖 | 只标准库 + 包内（FR-107 · AST/`sys.modules` 门禁 · `dependencies = []` 不变） |

### 8.1 `LastValueAfterFinish`（defer 载体 · 上游 `last_value.py:81-151`）

| 项 | 契约 |
|---|---|
| 构造 | `LastValueAfterFinish(key: str, value_type: Any)` |
| 加性项 | 属性 `finished` · 槽 `_finished` |
| 初始 | 无值 + `finished` 假（`:94-95`） |
| `update` | 空 ⇒ 假；非空 ⇒ **复位 `finished`** + 存**末值**（`:126-128`）· **无 guard**（怪癖 · 对照 `LastValue` :59-64） |
| `finish` / `get` / `is_available` | 有值且未 finished ⇒ 置位真（`:138-143`）；无值**或未 finished** ⇒ 抛（`:145-148`）；有值**且** finished（`:150-151`） |
| `consume` / `clear` | finished ⇒ 复位双槽真（`:130-136`）；`clear` = 无条件复位双槽 |
| `checkpoint` / `from_checkpoint` | `(value, finished)` 二元组 · 无值 ⇒ `_MISSING`（`:110-120`）· 按载荷重建 |
| `copy` | ABC 缺省（`from_checkpoint(checkpoint())` 重建 · 值浅共享 · 上游未覆写同款） |

### 8.2 `NamedBarrierValue`（屏障 · 上游 `named_barrier_value.py:13-81`）

| 项 | 契约 |
|---|---|
| 构造 | `NamedBarrierValue(key: str, value_type: Any, names: set)`（`names` **按引用** · `:21-24` · 调用方构造后 MUST NOT 突变） |
| 加性项 | 属性 `names` / `seen` · 槽 `_names` / `_seen`（初始 `seen` 每实例新建空集） |
| `update` | 逐值（`:56-67`）：新值 ⇒ 记账返真；重复 ⇒ **不记账**返假；非 `names` ⇒ `InvalidUpdateValueError(not_in_names)`（消息要点上游逐字 · 字段不带用户值）· ⚠️ 返回值 = 「本次是否**新记**了值」（上游 `updated` 语义 —— 非空全重复 ⇒ **假** · 与 FR-002「非空恒真」的**逐类差异**） |
| `get` / `is_available` | 不全收 ⇒ 抛；**全收 ⇒ `None`**（怪癖 `:69-72`）；`seen == names`（空 `names` **空真**） |
| `consume` / `clear` | 全收 ⇒ `seen` 重绑**新空集**真（`:77-81`）；`clear` = 无条件（`seen` 非空 ⇒ 真） |
| `finish` | **不覆写**（ABC 缺省 no-op · 上游基类无覆写） |
| `checkpoint` / `from_checkpoint` / `copy` | `checkpoint()` = `seen`（**按引用** · MUST 覆写 —— ABC 缺省取 `get()` 而本类不全收时抛错 · `:46-47`）；`from_checkpoint` 按 `seen` 重建（`:49-54`）；`copy()` = `seen.copy()`（`:39-43`） |

### 8.3 `NamedBarrierValueAfterFinish`（defer join 载体 · 上游 `:84-167`）

| 项 | 契约 |
|---|---|
| 构造 | `NamedBarrierValueAfterFinish(key: str, value_type: Any, names: set)`（与基类**各自直承** · 非继承） |
| 加性项 | 属性 `names` / `seen` / `finished` · 槽 `_names` / `_seen` / `_finished`（`:89`） |
| `update` | 与 §8.2 逐字同（`:134-145`）· **不复位 `finished`**（怪癖 · 对照 LVAAF `:126`） |
| `finish` / `get` / `is_available` / `consume` | 全收才置位（`:162-167`）；未 finished **或**不全收 ⇒ 抛（`:147-150`）；finished **且**全收（`:152-153`）；全收且 finished ⇒ 复位**双槽**（`:155-160`） |
| `clear` | 无条件复位三槽（`seen` 空 + `finished` 假） |
| `checkpoint` / `from_checkpoint` / `copy` | `(seen, finished)` 二元组（MUST 覆写 · `:124-131`）；按二元组重建；`copy()` = `seen.copy()` + `finished`（`:116-122`） |
| defer 定位 | 上游 `defer=True` 节点 join 通道载体（`graph/state.py:1563-1565`）⇒ **B28F1** 消费；本增量只交付载体 + 通道级语义（FR-111） |

### 8.4 `AnyValue`（上游 `any_value.py:15-71`）

| 项 | 契约 |
|---|---|
| 构造 | `AnyValue(key: str, value_type: Any)` · 加性项 = **无** |
| `update` | 空 ⇒ **有值则清除返真 / 无值返假**（怪癖 `:52-58` · I-27）；非空 ⇒ 存**末值**（**无 guard** ·「假定多值全等」`:16-17`） |
| 其余 | `get` / `is_available` / `clear` 基线口径；`checkpoint` = ABC 缺省（≡ 上游 `:71-72`）；`from_checkpoint` 按载荷恢复（`:46-50`）；`copy` = ABC 缺省（浅共享） |

### 8.5 `UntrackedValue`（上游 `untracked_value.py:15-73`）

| 项 | 契约 |
|---|---|
| 构造 | `UntrackedValue(key: str, value_type: Any, guard: bool = True)`（`:23`）· 加性项：属性 `guard` · 槽 `_guard` |
| `update` | 空 ⇒ 假；`guard` 真且多值 ⇒ `InvalidUpdateValueError(guard_multi_value)`（消息要点上游逐字 `:56-65` · 值不变）；否则存**末值** |
| `checkpoint` | **恒 `_MISSING`**（never checkpointed · `:48-49` · MUST 覆写） |
| `from_checkpoint` | **不恢复值**（恒初始态 · `:51-54`）· `guard` 随实例 |
| `copy` | **保值**浅共享（`:40-46` · **MUST 覆写** —— ABC 缺省会丢值） |

### 8.6 `Topic`（上游 `topic.py:23-94`）

| 项 | 契约 |
|---|---|
| 构造 | `Topic(key: str, value_type: Any, accumulate: bool = False)`（`:36`）· 加性项：属性 `values` / `accumulate` · 槽 `_values` / `_accumulate` |
| `update` | 非 accumulate ⇒ **调用开头先清**（清空调用**计入返回值** · 怪癖 `:77-85`）；写入值**一层 list 摊平**（`_flatten` `:13-18` 同款）；有摊平值 ⇒ 真 |
| `get` / `is_available` | 非空 ⇒ **列表副本**（`:87-90`）；空 ⇒ `EmptyChannelError` **实例（带 `key`）** —— 上游抛**类本身**（`:91`）⇒ **机制差异登记**（FR-017 冻结面优先 · 捕获行为无可观察差异 · 裁定 6/17 先例） |
| `clear` | 无条件清空（`_values` 非空 ⇒ 真） |
| `checkpoint` / `from_checkpoint` / `copy` | `checkpoint()` = `_values`（**按引用** · MUST 覆写 —— ABC 缺省取 `get()` 返副本且空时抛错 · `:63-65`）；`from_checkpoint` 按 list 恢复（**tuple 向后兼容分支不照抄** · 无历史载荷形态 · `:66-75`）；`copy()` = `_values.copy()`（`:52-58`） |

### 8.7 `DeltaChannel`（批式归约 · 上游 `delta.py:25-204` · **Beta** `:29-37` · 治理登记 DR-7）

| 项 | 契约 |
|---|---|
| 构造 | `DeltaChannel(key: str, value_type: Any, reducer: Callable[[Any, Sequence[Any]], Any], snapshot_frequency: int = 1000)` · 校验：归约器 `None` ⇒ `ValueError` / 不可调用 ⇒ `TypeError`（基线 FR-025 家族）· `snapshot_frequency <= 0` ⇒ 内置 `ValueError`（消息上游逐字 `:77-79`）· 加性项：属性 `snapshot_frequency` · 槽 `_snapshot_frequency`（`reducer` 属基线 7 项 · **按引用** FR-014） |
| 初始 | **无值**（`:98`）—— 空实例**写入期**推导（`:181` · 类型归一复用基线 `_strip_type_wrappers` + 抽象容器映射 · 上游 `:82-90` 同款 6 项）；**不可实例化 ⇒ 异常向上传播**（MUST NOT 套用 FR-006③） |
| `update` | 空 ⇒ 假；批内 `Overwrite`（第二个 ⇒ `InvalidUpdateValueError(double_overwrite)` `:163-172`）⇒ **整批被取代**（`copy.copy` 浅拷贝 · `None` 包装 ⇒ 空实例 `:174-180`）；否则 `reducer(base, list(values))`（`:181-183` · **批式签名** = 判定表 D 载体） |
| `checkpoint` | **恒 `_MISSING`**（`:193-204` · MUST 覆写）—— 快照 blob 决策归 `create_checkpoint` ⇒ **B14F1** |
| `from_checkpoint` / `copy` | 最小形态（按载荷恢复或空）；`copy()` = 值**浅拷贝**（`:104-110` · 非共享） |
| 不交付面 | `_DeltaSnapshot` / `replay_writes` / `get_delta_channel_history` 对接 / `counters_since_delta_snapshot` ⇒ **B14F1**（上游 `delta.py:8-19` 硬 import `langgraph.checkpoint.*` ⇒ **MUST NOT 照抄** · 原则 XI「不抄依赖」） |

### 8.8 `Overwrite` + 识别三形态（上游 `types.py:977-978,1016,1019` · `binop.py:31-51`）

| 项 | 契约 |
|---|---|
| 载体 | `@dataclass(slots=True) class Overwrite` · **两字段**：`value: Any` + `type: Literal["__overwrite__"] = "__overwrite__"` 判别字段（JSON 剥型后仍可识别 = 形态 ③ 来源）· 落位 = **L2 `overwrite.py`**（上游公开 `langgraph.types` 落位的 **DIFF 登记** · FR-105 ①） |
| 哨兵键 | `OVERWRITE = sys.intern("__overwrite__")`（上游 `_internal/_constants.py:95` 同款） |
| 识别 | `_get_overwrite` **三形态逐字**（`binop.py:31-51`）：① dataclass 实例（`:44`）② 单键 dict（`:46-48`）③ JSON 剥型 dict（`:49-50`） |
| binop 分支 | **覆盖而非归约**（`:139`）· 同批第二个 ⇒ `InvalidUpdateValueError(double_overwrite)`（`:132-138` · 消息逐字）· **怪癖：其后普通值跳过**（`:142-143` · 之前照常归约 · 抛错时值 = 首包装值）· 首值直存**先于**识别（`:126-128` · 无值通道 + 单值 Overwrite ⇒ 值 = Overwrite 实例本身 —— 怪癖逐字） |

### 8.9 `InvalidUpdateValueError`（新 L2 错误类型 · data-model §7.9 · plan I-5 ①）

| 项 | 契约 |
|---|---|
| 继承 | `FreegraphError` **且** `ValueError`（`InvalidSchemaError` / `InvalidChannelUpdateError` 同款族） |
| 字段 | `key: str` + `reason: str`（**封闭短码集** `{not_in_names, guard_multi_value, double_overwrite}` · 只增不删） |
| 触发点（4） | 屏障非 `names` 值 / `UntrackedValue` guard / binop 同批双 `Overwrite` / delta 同批双 `Overwrite` |
| 消息 | 缺省英文摘要或**上游要点逐字**（可含值名）· **结构化字段 MUST NOT 携带用户值**（FR-017 ⑥ / E-3 同纪律） |
| 纪律 | MUST NOT 复用 `InvalidChannelUpdateError`（FR-025 ③ 冻结）· 不进契约层/门面（G7 = 27 / G15 = 10 不变） |

### 8.10 纯度白名单 · 按类加性注册表（FR-108 ④ · SC-108）

| 类 | 公开属性加性项（基线 7 项之外） | 槽位加性项（基线 4 槽 + 既有 `_guard` 之外） |
|---|---|---|
| `LastValueAfterFinish` | `finished` | `_finished` |
| `NamedBarrierValue` | `names` · `seen` | `_names` · `_seen` |
| `NamedBarrierValueAfterFinish` | `names` · `seen` · `finished` | `_names` · `_seen` · `_finished` |
| `AnyValue` | —（无） | —（无） |
| `UntrackedValue` | `guard` | `_guard` |
| `Topic` | `values` · `accumulate` | `_values` · `_accumulate` |
| `DeltaChannel` | `snapshot_frequency`（`reducer` 属基线 7 项） | `_snapshot_frequency` |
| **既有三类** | **不变**（断言修改数 == 0） | **不变** |

### 8.11 导出面（FR-110 · `runtime.__all__` 23 → **32**）

新增 **9** 符号：`LastValueAfterFinish` · `NamedBarrierValue` ·
`NamedBarrierValueAfterFinish` · `AnyValue` · `UntrackedValue` · `Topic` ·
`DeltaChannel` · `Overwrite` · `InvalidUpdateValueError`（L2 内部导出 ·
**不进**兼容矩阵 · G7 = 27 / G15 = 10 零改动 · 机读段零新增行）。

### 8.12 增量边界（归属写死 · FR-111）

| # | 边界 | 归属 |
|---|---|---|
| I-8-1 | 全局 `finish()` 收官接线（super-step 收官阶段调用通道钩子）—— ✅ **已兑现 · 2026-12-06 B7F1 收官增量**（静默检测 + 全部通道 `finish()` + 版本推进 + 三入口一致 · 判据 = `specs/b7f1-superstep-loop/` spec 增量节 + 契约 §5.5 / I-17…I-20 · 验收 V13/V14 · **只回填注记 · 不改判据**） | **B7F1**（COMPAT :36 · 已交付） |
| I-8-2 | defer 全局静默门 / checkpoint `finished` 位 / 去告警 | **B28F1**（COMPAT :60 四件套 · 载体已交付） |
| I-8-3 | 通道载荷**持久化集成**（saver 存取 · `DeltaChannel` 快照回放 · `get_delta_channel_history`） | **B14F1**（载荷形状已冻结登记 §8.1/§8.2/§8.3/§8.7）· ✅ **2026-12-07 回填落实注记（B14F1 增量 · spec R-3 / I-8）**：按层可交付面拆分兑现——**① 读侧**（`get_delta_channel_history` · 父链走查 · `{writes, seed?}` 契约）/ **② blob 载体**（`freegraph.contracts._delta._DeltaSnapshot` 单字段冻结数据类）/ **③ 回放原语**（`persistence/_delta_replay.py` · reducer 由调用方传入 · 零 L2 import）⇒ **已由 B14F1 兑现**；**④ 写侧时机**（`snapshot_frequency` / `DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT` 双触发）⇒ owner = **B7F1 余量 / B27F1**；**⑤ 通道识别 blob**（`DeltaChannel.from_checkpoint` 识别 `_DeltaSnapshot`）⇒ owner = **B5F1 补做**（跨层 / 跨 feature 缺口 · B14F1 spec I-1 / L-1 · 接线前 `seed` 恒缺省 · 判据接线后自动生效）· ⚠️ **消费侧核对注记（2026-12-08 · B15F1 增量回填 · B15F1 spec R-3）**：`SqliteSaver` 侧的 `_DeltaSnapshot` **判别键编码能力已就位**（`{"__delta_snapshot__": <value>}` · `__interrupt__` channel-aware 先例同款 · 构造级往返相等已验证 · **不加 blobs 表**——上游 sqlite 后端实证亦为两表）⇒ ④⑤ 接线完成后 **Sqlite 侧能力自动可用（不返工）**；④⑤ owner 不变（B7F1 余量 / B27F1 · B5F1 补做） |
| I-8-4 | 通道注解形态注入（`Annotated[T, SomeChannel(...)]`） | 既有 Out of Scope（B4F1 裁定 13）· analyze 轮 C2 裁定：消费路径 = **显式构造** · 将来需要 ⇒ 另行裁定 |
| I-8-5 | 屏障载体迁移（B7F4 触发层 vs 通道类） | 「迁移候选」登记给后续步（增量 Q2 = A · v1 期治理 · **不是 v2**） |
