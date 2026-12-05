# Data Model: B5F1 · 通道抽象 + 三类通道

**Feature**: `B5F1` · **Spec**: [spec.md](./spec.md) · **Plan**: [plan.md](./plan.md)
**契约权威**: [contracts/channel-contract.md](./contracts/channel-contract.md)（**唯一权威**）

> **本文件的纪律**：字段名**逐字冻结**（spec FR-002 / FR-012 · 澄清轮 Q4）⇒ 本文件与 spec 一致；
> **不变量** MUST 可由单元测试直接断言。

---

## 1. 实体总览

```text
SchemaSpec (B4F1 产物 · 冻结)
    │  channels: Mapping[key → ChannelSpec]（保序）
    │  keys: Sequence[str]
    ▼
build_channels(schema_spec) ──► 通道集合: dict[str, Channel]（保序 · 可变）
                                    │
                                    ├─ LastValue                 （覆盖型 · 无归约器）
                                    ├─ BinaryOperatorAggregate   （归约型 · 有归约器）
                                    └─ EphemeralValue            （路由型 · 显式创建 · 不由 schema 派生）
```

---

## 2. 实体与字段（**字段名逐字冻结**）

### 2.1 `Channel`（抽象基类 · 唯一的读写单元）

| 字段 / 属性 | 类型 | 说明 | 冻结来源 |
|---|---|---|---|
| `key` | `str` | schema key；内部通道 MAY 为空串 | spec FR-002 |
| `value_type` | `Any` | **归约前的基类型 `T`**；与 B4F1 的 `ChannelSpec.value_type` **同名同义** | spec FR-002 / FR-012 |
| `value` | `Any` | 通道**当前值**（**只读**）；无值时**抛 `EmptyChannelError`**（与 `get()` 同义） | spec FR-002 · research D-04 |
| `reducer` | `Callable[[Any, Any], Any] \| None` | 归约器**引用**（**按引用**持有）；`LastValue` / `EphemeralValue` 恒为 `None` | spec FR-002 / FR-014 |

**构造签名（逐字冻结）**

| 类 | 构造签名 |
|---|---|
| `Channel` | `Channel(key: str, value_type: Any)` |
| `LastValue` | `LastValue(key: str, value_type: Any)` |
| `BinaryOperatorAggregate` | `BinaryOperatorAggregate(key: str, value_type: Any, reducer: Callable[[Any, Any], Any])` |
| `EphemeralValue` | `EphemeralValue(key: str, value_type: Any)` |

**方法（逐字冻结 · 4 个操作）**

| 方法 | 返回 | 语义 | 无值 / 异常行为 |
|---|---|---|---|
| `update(values: Sequence[Any]) -> bool` | `bool` | 把「本步的写入序列」并入通道 | **本次调用是否写入了值**（非空 ⇒ 恒真；空 ⇒ 假）· 多值冲突 ⇒ 抛 `InvalidChannelUpdateError` |
| `get() -> Any` | 当前值 | 取回通道当前值 | 无值 ⇒ 抛 `EmptyChannelError` |
| `is_available() -> bool` | `bool` | 判定「有值 / 无值」 | **恒不抛错** |
| `clear() -> bool` | `bool` | 把通道恢复到「无值」 | **状态是否真的变化**（已是「无值」⇒ 假）· **三类通道全部覆写**（默认实现 = 无操作 · 裁定 17 ①） |

**内部表示（实现细节 · 非契约面）**

| 私有槽 | 含义 |
|---|---|
| `_key` / `_value_type` / `_value` / `_reducer` | 4 个公开属性的存储（`__slots__` · research D-02） |
| `_MISSING`（**模块级** · `object()`） | 「无值」的哨兵（**MUST NOT** 用 `None` · research D-03） |

### 2.2 `LastValue`（覆盖型 · C3）

- **归约器**：**无**（`reducer is None`）· **空值**：**不推导**（初始「无值」）。
- **写入**：一次 `update` 收到**多于一个**值 ⇒ `InvalidChannelUpdateError`；收到**一个** ⇒ 覆盖。
- **清空**：`clear()` **覆写** ⇒ 「无值」（清空**不**等于「撤销最后一次写入」· 裁定 17 ①）。

### 2.3 `BinaryOperatorAggregate`（归约型 · C2）

- **归约器**：**按引用**持有（`channel.reducer is operator.add` MUST 成立 · FR-014）。
- **空值**：构造时按 `value_type` 推导（剥 `Annotated`/`Required`/`NotRequired` → 抽象容器映射 → `typ()`）；
  推导失败 ⇒ **初始「无值」**（构造**不**失败 · FR-006）。
- **写入**：`reducer(current, new)`；通道**无值** ⇒ **直存首个写入值**（**单值**写入时归约器调用次数 == **0**）。
- **清空**：`clear()` **覆写** ⇒ 「无值」（**不回到**初始空值 · 裁定 17 ①）。

### 2.4 `EphemeralValue`（路由型 · C7 / C8）

- **归约器**：**无** · **空值**：**不推导**（初始「无值」）· **不由 schema 派生**（显式创建）。
- **覆写** `clear()` ⇒ 回到「无值」；一次 `update` 收到**多于一个**值 ⇒ `InvalidChannelUpdateError`。
### 2.5 通道集合（`build_channels` 的返回值）

| 项 | 类型 | 说明 |
|---|---|---|
| 键 | `str` | schema key（**保序** · 与 `SchemaSpec.keys` 同序） |
| 值 | `Channel` | 每个 key **恰一个**通道 |
| 容器 | `dict[str, Channel]` | **保序**（3.7+）· **可变**（下游可增补内部通道 · research D-14） |

### 2.6 错误类型（L2 · 结构化字段逐字冻结）

| 错误类型 | 继承 | 结构化字段 | 触发时机 |
|---|---|---|---|
| `EmptyChannelError` | `FreegraphError`（**不**继承 `ValueError`） | `key: str` | 读取「无值」通道 |
| `InvalidChannelUpdateError` | `FreegraphError` **且** `ValueError` | `key: str` · `received_count: int` · `expected_count: int`（**恒为 1**） | 一次写入调用收到多于一个值 |

⚠️ 错误对象 **MUST NOT** 携带用户写入的**值本身**（FR-017 ⑥）· 消息只是**英文摘要**。

---

## 3. 状态机（每个通道类型一张）

### 3.1 通用状态

```text
                 write(values)                     clear()
      ┌────────┐ ─────────────► ┌────────┐   ┌──────────────► ┌────────┐
      │ 无值   │                 │ 有值   │   │  （覆写 ⇒ 无值） │ 无值   │
      └────────┘ ◄───────────── └────────┘   └────────────────┘
                    （三类通道同构 · 裁定 17 ①）
```

> **📌 步末调用范围（裁定 17 ②）**：本表冻结的是 **`clear()` 的语义**（三类一律 ⇒ 无值）；
> **步末对哪些通道调用**属调度层（**B7F1**）—— 与上游逐字同构的做法是**步末只清路由型**
> （上游的 `update(EMPTY_SEQ)` 对覆盖型 / 归约型是 **no-op** · 见 `upstream-parity` P-12 / S-05）。

### 3.2 `LastValue`（覆盖型）

| 起点 | 事件 | 终点 | 备注 |
|---|---|---|---|
| 无值 | `update([v])` | 有值（`v`） | 归约器调用次数 == 0 |
| 有值 | `update([v])` | 有值（`v`） | **覆盖**（旧值丢弃 · C3） |
| 任意 | `update([])` | **不变** | 返回假 |
| 任意 | `update([v1, v2, …])` | **不变** | 抛 `InvalidChannelUpdateError`（**先检测后写入**） |
| 有值 | `clear()` | **无值** | **覆写** ⇒ 无值（裁定 17 ①）· 返回真 |
| 无值 | `clear()` | 无值 | 无操作 · 返回假（幂等） |

### 3.3 `BinaryOperatorAggregate`（归约型）

| 起点 | 事件 | 终点 | 备注 |
|---|---|---|---|
| **有值（空值）** | `update([v])` | 有值（`reducer(空值, v)`） | 归约器调用次数 == 1 |
| 有值 | `update([v1, v2])` | 有值（`reducer(reducer(cur, v1), v2)`） | **按序**逐个归约 |
| **无值**（类型不可实例化） | `update([v])` | 有值（`v`，**直存**） | **归约器调用次数 == 0**（单值写入 · FR-007 ②） |
| 无值 | `update([v1, v2])` | 有值（`v1` 直存，再 `reducer(v1, v2)`） | 首个值直存，其余按序归约（调用次数 == 值数 − 1 · 裁定 17 ④） |
| 任意 | `update([])` | **不变** | 返回假 |
| 有值 | `clear()` | **无值** | ⚠️ **不回到**初始空值（FR-022 ③ · 裁定 17 ①）· 返回真 |
| 无值 | `clear()` | 无值 | 返回假（幂等） |
| 有值 | 归约器抛错 | **不变** | 异常向上传播 · 值未被改写（FR-008） |

### 3.4 `EphemeralValue`（路由型）

| 起点 | 事件 | 终点 | 备注 |
|---|---|---|---|
| 无值 | `update([v])` | 有值（`v`） | |
| 有值 | `update([v])` | 有值（`v`） | 覆盖为最新值 |
| 任意 | `update([])` | **不变** | 返回假（**清空走 `clear()`**，不靠空序列） |
| 任意 | `update([v1, v2, …])` | **不变** | 抛 `InvalidChannelUpdateError` |
| 有值 | `clear()` | **无值** | **覆写** ⇒ 无值（路由判定结果**不跨 super-step 残留**）· 返回真 |
| 无值 | `clear()` | 无值 | 返回假（幂等） |

---

## 4. 不变量（每条 MUST 有单元测试断言）

| # | 不变量 | 关联 |
|---|---|---|
| **I-1** | **公开**属性（4 个 `property`）集合**恰为** {`key`, `value_type`, `value`, `reducer`} **且** **实例槽位**集合 ⊆ {`_key`, `_value_type`, `_value`, `_reducer`}；MUST NOT 持节点 / 图 / 配置 / 时钟 / 句柄 / 锁；**子类 MUST NOT 引入新槽**（⇒ 实例 MUST NOT 拥有 `__dict__`）· **公开属性的收集 MUST 沿 MRO** | FR-013 ① · SC-009 · 澄清轮 Q15 · 裁定 17 ① |
| **I-2** | 通道**MUST NOT** 持有其它通道或状态表的引用 ⇒ ① **引用类型白名单**（直接引用集合中 MUST NOT 出现 `dict` / `SchemaSpec` / 其它 `Channel` 实例）；② `len(gc.get_referents(ch))` 与 schema 的 key 数**无关**（**辅助**判据 · **探针口径逐字冻结** · MUST NOT 用墙钟耗时 / 数行） | FR-013 ②③ · SC-022 ①③ · 澄清轮 Q15 · 裁定 17 ③ |
| **I-3** | 「无值」与「值为 `None`」**严格可分**：写入 `None` 后 `is_available()` 为真 | FR-011 ③ · SC-004 |
| **I-4** | `is_available()` **恒不抛错**；`get()` 在无值时**必抛** `EmptyChannelError` | FR-011 ①② · SC-004 |
| **I-5** | `value` 属性与 `get()` **同义**（无值时同样抛 `EmptyChannelError`）⇒ 不存在第三种语义 | research D-04 · SC-004 |
| **I-6** | `update()` 的返回值 = 「**本次调用是否写入了值**」：非空 ⇒ 恒真（哪怕值未变）；空 ⇒ 假 | FR-002 📌 · SC-020 |
| **I-7** | 一步内多值冲突时，通道**值不变**（**先检测后写入**） | FR-004 / FR-010 · SC-006 |
| **I-8** | 归约器抛错时，通道**值不变** | FR-008 · SC-006 |
| **I-9** | 归约器**按引用**持有：`channel.reducer is operator.add` | FR-014 · SC-010 |
| **I-10** | 归约型通道的**首次**写入（通道初始「无值」时）**单值**写入 ⇒ 归约器调用次数 == **0**（多值写入 ⇒ 首个直存、其余按序归约） | FR-007 ② · SC-007 · 裁定 17 ④ |
| **I-11** | 两个同类型归约型通道的**空值是不同对象**（共享次数 == 0） | FR-006 ④ · SC-007 |
| **I-12** | 清空后**一律**「无值」（**三类通道同构** · 含归约型）；清空**不**回到初始状态（规范性表述见 spec **FR-022 ③**） | FR-022 ③ · SC-023 · 裁定 17 ① |
| **I-13** | 覆盖型 / 路由型通道的**初始状态** = 「无值」；归约型 = 「有值（空值）」或（类型不可实例化时）「无值」 | FR-022 · SC-023 |
| **I-14** | 通道**浅引用**用户对象：写入后 `channel.value is 传入对象` | FR-024 · SC-025 |
| **I-15** | 通道**不校验**写入值的**类型**；**不重做**归约器二元性校验 | FR-024 ③ · FR-025 ④⑤ · SC-026 |
| **I-16** | 构造期：归约器**不可调用** ⇒ `TypeError`；「有归约器但归约器为空」⇒ `ValueError` | FR-025 ①② · SC-026 |
| **I-17** | 映射**保序**：产出通道的键序 == `SchemaSpec.keys` 序；通道数 == key 数 | FR-012 ④ · SC-008 |
| **I-18** | 映射产出的归约型通道，其 `reducer` **就是**规格里的那个引用（身份判定） | FR-012 ① · SC-008 |
| **I-19** | 导入本 feature 的模块：`sys.modules` 增量中非标准库条目数 == 0；环境变量读取 == 0；出站 == 0 | FR-015 · SC-005 |
| **I-20** | 通道**无同步原语**（无锁 / 无原子性保证）；写入入口**只有** `update()` 一个 | FR-023 · SC-024 |
| **I-21** | 错误对象的**结构化字段齐备**（`key`；冲突错误另有 `received_count` / `expected_count == 1`）；**不携带**用户写入的值 | FR-017 ④⑥ · SC-018 |
| **I-22** | 两个错误类型均可被 `except FreegraphError` 捕获；`EmptyChannelError` **不是** `ValueError` | FR-017 ③⑦ · SC-018 |
| **I-23** | 名字面逐字一致：4 操作 + 4 属性 + 4 类名 + 2 映射入口 + 2 错误名 | FR-002 / FR-012 / FR-017 · SC-019 |

---

## 5. 关系（Relationships）

| 关系 | 基数 | 说明 |
|---|---|---|
| `SchemaSpec` → `ChannelSpec` | 1 : N（保序） | B4F1 的冻结产物 |
| `ChannelSpec` → `Channel` | 1 : 1 | `build_channel(spec)`：**有归约器 ⇒ BinOp**；**无 ⇒ LastValue** |
| `SchemaSpec` → 通道集合 | 1 : N（保序） | `build_channels(spec)`；每 key **恰一个**通道 |
| `Channel` → 归约器 | 0..1 | **按引用**；仅归约型持有 |
| 通道 → 错误类型 | 0..1（每次调用至多一个） | 冲突 ⇒ `InvalidChannelUpdateError`；读无值 ⇒ `EmptyChannelError` |
| 路由通道（`EphemeralValue`） | **不由 schema 派生** | 显式创建（FR-012 ③） |

---

## 6. 与 B4F1 的**形态差异登记**（非冲突 · 各自用途不同）

| # | 差异 | B4F1 | B5F1 | 理由 |
|---|---|---|---|---|
| 1 | 集合容器的**可变性** | `SchemaSpec.channels` = **不可变**映射（`MappingProxyType`） | `build_channels(...)` = **可变** `dict` | B4F1 是**冻结的解析产物**；B5F1 返回**活的通道集合**（下游 B5F2 / B7F1 要在其上增补内部通道）· research **D-14** |
| 2 | 空值/默认值的**表示** | `reducer` 缺省 = `None` | 「无值」= **模块私有 sentinel** `_MISSING` | `None` 是**合法用户值** ⇒ 不能兼任「无值」标记（FR-011 ③ · research **D-03**） |
| 3 | 类型的**剥离口径** | 剥 `Required` / `NotRequired`（+ 保留 `Annotated` 元数据解析） | 剥 `Annotated` / `Required` / `NotRequired` | 通道消费的是**已解析的基类型**；但该基类型**仍可能**带 `Required` 包装（B4F1 的 `Annotated[Required[list], op]` 边缘形态）⇒ 必须能剥（research **D-05**） |

---

## 7. 增量实体（2026-12-06 · 通道面扩容 · Session 2026-12-06）

> 本节 = 增量实体（7 通道类 + `Overwrite` + `InvalidUpdateValueError`）的**逐符号冻结规格**
> —— 实施轮**机械套用**（契约文件 `channel-contract.md` §8 / §6-I-24+ 的终态内容以本节 +
> research D-18…D-25 为准 · 落盘时机 = 实现轮原子批 · plan D-25）。
> 上游锚点 = **2026-12-06 实测重核实**（`langgraph 1.2.11` · `.venv` CPython 3.11）。
> 通用纪律沿用基线 §2/§4（浅引用 · 无同步原语 · 构造无副作用 · 签名头 · 纯度白名单见 §7.10）。

### 7.0 通道侧协议面（通用 · P2-a 现状 + 本增量）

| 项 | 冻结内容 |
|---|---|
| 协议面（9 项） | `update` / `get` / `is_available` / `clear`（基线四操作）+ `consume` / `finish`（缺省 no-op 已在 · `channel.py:161-167`）+ `checkpoint` / `from_checkpoint`（**抽象** · 必须实现）+ `copy`（ABC 缺省 = `from_checkpoint(checkpoint())`） |
| 新类承继 | **直承 `Channel`**（ABC 零改动 · D-18）· 构造签名 = **`key` 在前**（`key: str` · `value_type: Any` · 增量 Q2 附带定论） |
| 槽位/属性 | 私有槽 + 只读 `property`（`EphemeralValue.guard` 先例 · D-19）· 基线公开 7 项 + 按类加性项（§7.10 注册表） |
| `clear()` 与 `consume()` | **语义分立不别名**（plan I-4）：`clear` = **无条件** ⇒ 无值（返回「是否发生复位」）；`consume` / `finish` = 上游**条件式**逐字 |
| 类型标注 | `typing.Self` / `typing_extensions` MUST NOT 用 ⇒ 返回标注 = 字符串前向引用（G17 · 关键事实 6） |

### 7.1 `LastValueAfterFinish`（defer 载体 · 上游 `last_value.py:81-151`）

| 项 | 冻结 |
|---|---|
| 构造 | `LastValueAfterFinish(key: str, value_type: Any)` |
| 槽位 / 属性加性 | `_finished` / `finished`（bool · 只读） |
| 初始 | `_value = _MISSING` · `finished = False` ⇒ `is_available()` 假（`:94-95`） |
| `update` | 空 ⇒ 假（`:123-124`）；非空 ⇒ **`finished = False` 复位** + `_value = values[-1]` + 真（`:126-128`）· **无 guard**（多值取末值 · 怪癖 · 对照 `LastValue` :59-64 有 guard） |
| `finish()` | 有值且非 finished ⇒ `finished = True` 返真；否则假（`:138-143`） |
| `get()` / `value` | `_value is _MISSING` **或非 finished** ⇒ `EmptyChannelError`；否则值（`:145-148` · `value` 属性同义 · 基线 D-04） |
| `is_available()` | 有值 **且** finished（`:150-151`） |
| `consume()` | finished ⇒ `finished = False` + `_value = _MISSING` + 真；否则假（`:130-136` ·「可用后即清除」） |
| `clear()` | 无条件复位双槽（`_value = _MISSING` + `finished = False`）；返回「是否发生复位」（`_value ≠ _MISSING` 或 `finished` ⇒ 真） |
| `checkpoint()` | `_MISSING` 或 `(value, finished)` 二元组（`:110-113` · 即 `tuple[Value, bool]` 形状） |
| `from_checkpoint()` | `_MISSING` ⇒ 空实例；否则按二元组恢复双槽（`:115-120`） |
| `copy()` | ABC 缺省（= `from_checkpoint(checkpoint())` 重建 · 上游未覆写 · 同构） |

### 7.2 `NamedBarrierValue`（屏障 · 上游 `named_barrier_value.py:13-81`）

| 项 | 冻结 |
|---|---|
| 构造 | `NamedBarrierValue(key: str, value_type: Any, names: set)`（`names` **按引用持有** · 上游 `:21-24` 同款 · 调用方构造后 MUST NOT 突变） |
| 槽位 / 属性加性 | `_names` / `names` + `_seen` / `seen`（均 set · 只读 property · 上游 `__slots__ = ("names","seen")` :16 对位） |
| 初始 | `_seen = set()`（**每实例新建**）⇒ `is_available()` = (`_seen == _names`)（空 `names` ⇒ **空真即可用** · 边界 MUST 入差分） |
| `update` | 逐值（`:56-67`）：∈ `names` 且 ∉ `seen` ⇒ `seen.add` + `updated=True`；∈ 且已 ∈ ⇒ 不记账；∉ ⇒ **`InvalidUpdateValueError(reason="not_in_names")`**（消息要点上游逐字 `At key '<key>': Value <value> not in <names>` · 结构化字段不带用户值）· 返回 `updated` |
| `get()` | `_seen != _names` ⇒ `EmptyChannelError`；**全收 ⇒ 返回 `None`**（`:69-72` · 怪癖：放行是信号非值） |
| `is_available()` | `_seen == _names`（`:74-75`） |
| `consume()` | 全收 ⇒ `_seen = set()`（**重绑新空集** · 上游 `:77-81` 同款）返真；否则假 |
| `finish()` | **不覆写**（ABC 缺省 no-op · 上游基类无 finish 覆写） |
| `clear()` | 无条件 `_seen = set()`；返回「是否发生复位」（`_seen` 非空 ⇒ 真） |
| `checkpoint()` | 返回 `_seen`（**按引用** · 上游 `:46-47` 同款 · MUST 覆写 —— ABC 缺省取 `get()` 而本类不全收时抛错） |
| `from_checkpoint()` | `_MISSING` ⇒ 空实例；否则 `_seen = checkpoint`（按引用赋值 · 上游 `:49-54` 逐字） |
| `copy()` | **覆写**：`_seen.copy()` 浅拷贝（上游 `:39-43` 同款） |

### 7.3 `NamedBarrierValueAfterFinish`（defer join 载体 · 上游 `named_barrier_value.py:84-167`）

| 项 | 冻结 |
|---|---|
| 构造 | `NamedBarrierValueAfterFinish(key: str, value_type: Any, names: set)`（与 7.2 同款 · 双类**各自直承** `Channel` · 非继承 · 上游 `:84-85` 实测） |
| 槽位 / 属性加性 | `_names` / `names` + `_seen` / `seen` + `_finished` / `finished`（上游 `:89`） |
| `update` | 与 7.2 逐字同（`:134-145` · `not_in_names` 同错误） |
| `finish()` | 非 finished 且全收 ⇒ `finished = True` 返真；否则假（`:162-167`） |
| `get()` | 非 finished **或**不全收 ⇒ `EmptyChannelError`；否则 `None`（`:147-150` · 怪癖同 7.2） |
| `is_available()` | finished **且**全收（`:152-153`） |
| `consume()` | finished 且全收 ⇒ `finished = False` + `_seen = set()` + 真；否则假（`:155-160`） |
| `clear()` | 无条件复位三槽（`_seen = set()` + `finished = False`）；返回「是否发生复位」 |
| `checkpoint()` | `(seen, finished)` 二元组（**MUST 覆写** · 上游 `:124-125`） |
| `from_checkpoint()` | `_MISSING` ⇒ 空实例；否则按二元组恢复（`:127-131`） |
| `copy()` | **覆写**：`_seen.copy()` + `finished`（上游 `:116-122` 同款） |
| defer 定位 | 上游 `graph/state.py:1563-1565`（`defer=True` 节点的 join 通道）⇒ B28F1 消费；**全局接线不在本增量**（FR-111） |

### 7.4 `AnyValue`（上游 `any_value.py:15-71`）

| 项 | 冻结 |
|---|---|
| 构造 | `AnyValue(key: str, value_type: Any)` · 槽位/属性加性 = **无**（基线 7 项） |
| `update` | 空 ⇒ **有值则清除返真、无值返假**（`:52-58` · 怪癖：空序列行为**逐类上游同款** —— 与 `EphemeralValue` 的 P2-a 口径同款（清除）· 与 `LastValue` / `BinOp`（无操作）不同 · 更替登记 #3 勘正版）；非空 ⇒ `_value = values[-1]` 返真（**无 guard** ·「假定多值全等」`:16-17` docstring） |
| `get()` / `is_available()` | 基线口径（`:63-69`） |
| `clear()` | 有值 ⇒ `_MISSING` 返真；否则假 |
| `checkpoint()` / `from_checkpoint()` | ABC 缺省口径（`checkpoint()` = 值或 `_MISSING` · 上游 `:71-72` 等价）；`from_checkpoint` 按载荷恢复（`:46-50`） |
| `copy()` | ABC 缺省（重建 + 浅共享 · 与上游 `:41-45` 可观察等价） |

### 7.5 `UntrackedValue`（上游 `untracked_value.py:15-73`）

| 项 | 冻结 |
|---|---|
| 构造 | `UntrackedValue(key: str, value_type: Any, guard: bool = True)`（上游 `:23`） |
| 槽位 / 属性加性 | `_guard` / `guard`（**`EphemeralValue.guard` 同款先例** · `channel.py:518-533`） |
| `update` | 空 ⇒ 假；`len(values) != 1` 且 `guard` ⇒ **`InvalidUpdateValueError(reason="guard_multi_value")`**（消息要点上游逐字 `:56-65`）；否则 `_value = values[-1]` 返真 |
| `get()` / `is_available()` | 基线口径（`:67-73`） |
| `clear()` | 有值 ⇒ `_MISSING` 返真；否则假 |
| `checkpoint()` | **恒返 `_MISSING`**（「never checkpointed」· 上游 `:48-49` · MUST 覆写） |
| `from_checkpoint()` | **不恢复值**（恒初始态 · 上游 `:51-54` 逐字）· 但 `guard` 随实例 |
| `copy()` | **覆写**：保值浅共享（上游 `:40-46` 同款 —— **不能**走 ABC 缺省，否则会丢值） |

### 7.6 `Topic`（上游 `topic.py:23-94`）

| 项 | 冻结 |
|---|---|
| 构造 | `Topic(key: str, value_type: Any, accumulate: bool = False)`（上游 `:36`） |
| 槽位 / 属性加性 | `_values`（list）/ `values` + `_accumulate`（bool）/ `accumulate` |
| `update` | 非 accumulate ⇒ **调用开头先清空**（`updated = bool(_values)` 计入返回 · 怪癖 `:77-85`）；写入值**一层 list 摊平**（`_flatten` `:13-18` 同款）；有摊平值 ⇒ `updated=True` + `extend`；返回 `updated` |
| `get()` | `_values` 非空 ⇒ **返回列表副本**（`list(...)` · 上游 `:87-90`）；否则 `EmptyChannelError`（freegraph 抛**带 `key` 的实例** · 上游抛类本身 `:91` ⇒ 机制差异登记 · 捕获行为无可观察差异） |
| `is_available()` | `bool(_values)`（`:93-94`） |
| `clear()` | `_values` 非空 ⇒ 清空返真；否则假 |
| `checkpoint()` | 返回 `_values`（按引用 · 上游 `:63-65` 同款 · MUST 覆写 —— ABC 缺省取 `get()` 会返回**副本**且空时抛错） |
| `from_checkpoint()` | `_MISSING` ⇒ 空实例；否则按 list 恢复（上游 `:66-75` 的 tuple **向后兼容分支不照抄** —— freegraph 无历史载荷形态 · 迁移 shim 非语义怪癖 · 登记） |
| `copy()` | **覆写**：`_values.copy()`（上游 `:52-58` 同款） |
| `accumulate=True` | 跨调用累积（`:78-81` 分支不触发） |

### 7.7 `DeltaChannel`（批式归约 · 上游 `delta.py:25-204` · **Beta** 治理登记 DR-7）

| 项 | 冻结 |
|---|---|
| 构造 | `DeltaChannel(key: str, value_type: Any, reducer: Callable[[Any, Sequence[Any]], Any], snapshot_frequency: int = 1000)`（`key` 在前 · freegraph 族；上游 `(reducer, typ, *, snapshot_frequency)` `:69-75`）· 校验：`snapshot_frequency <= 0` ⇒ **内置 `ValueError`**（`:77-79` · 基线 FR-025 口径）· 归约器不可调用 ⇒ `TypeError`（基线 FR-025 ①）· 类型归一 = 基线既有 `_strip_type_wrappers` + 抽象容器映射（`channel.py:321-378` 复用 · 上游 `:82-90` 同款 6 项） |
| 槽位 / 属性加性 | `_snapshot_frequency` / `snapshot_frequency`（`reducer` 属基线 7 项 · 按引用持有 · FR-014 同纪律） |
| 初始 | **无值**（`_value = _MISSING` · 上游 `:98`）· 空实例**写入期**推导（`:181`）—— 与基线 BinOp「构造期推导」（FR-006）**不同**（按类差异登记）；不可实例化 ⇒ 异常**向上传播**（上游同款 · MUST NOT 套用 FR-006③ 的「无值」语义） |
| `update` | 空 ⇒ 假（`:160-161`）；**先全批扫 `Overwrite`**：第二个 ⇒ `InvalidUpdateValueError(reason="double_overwrite")`（`:163-172`）；**存在 Overwrite ⇒ 整批不归约**：`_value = copy(overwrite_value)`（`copy.copy` 浅拷贝 · 上游 `:176-177`）若包装值为 `None` ⇒ `_value = typ()` 空实例（`:178-179` · 怪癖逐字）返真；否则 `_value = reducer(base, list(values))`（`base` = 当前值或写入期空实例 · `:181-183` · **批式签名 `(state, [writes])`** = 新归约形态 ⇒ `binary-criterion.md` 增行 · FR-108 ③） |
| 与 binop 的差异（登记） | binop：Overwrite **之前**的普通值照常归约、其后跳过（`binop.py:130-143`）；delta：**整批**被 Overwrite 取代（早退 · `:174-180`）⇒ 两者都逐字 · MUST NOT 互相「统一」 |
| `get()` / `is_available()` | 基线口径（`:185-191`） |
| `clear()` | 有值 ⇒ `_MISSING` 返真；否则假 |
| `consume()` / `finish()` | 不覆写（ABC 缺省 no-op · 上游无覆写） |
| `checkpoint()` | **恒返 `_MISSING`**（上游 `:193-204` · MUST 覆写）· 快照 blob 决策归 `create_checkpoint`（**B14F1** · DR-7） |
| `from_checkpoint()` | 最小形态：`_MISSING` ⇒ 空实例；否则按载荷恢复（`_DeltaSnapshot` 形状**冻结归 B14F1** · DR-7） |
| `copy()` | **覆写**：`copy.copy(_value)` 浅拷贝值（上游 `:104-110` 同款 · 非共享） |
| 不交付面 | `replay_writes` / `_DeltaSnapshot` / `get_delta_channel_history` 对接 / `counters_since_delta_snapshot` ⇒ **B14F1**（FR-104 · D-23） |

### 7.8 `Overwrite` + `OVERWRITE` + `_get_overwrite`（上游 `types.py:977-978,1016,1019` · `binop.py:31-51` · `_constants.py:95`）

| 项 | 冻结 |
|---|---|
| 载体 | `@dataclass(slots=True) class Overwrite` · **两字段**：`value: Any`（`:1016`）+ `type: Literal["__overwrite__"] = "__overwrite__"` 判别字段（`:1019` · dataclass 的 JSON 序列化结果 = 三形态中的形态 ③）· 落位 = `overwrite.py`（L2 · DIFF 登记：上游公开 `langgraph.types` 落位） |
| 哨兵键 | `OVERWRITE = sys.intern("__overwrite__")`（上游 `_constants.py:95` 同款） |
| 识别函数 | `_get_overwrite(value) -> tuple[bool, Any]` **三形态逐字**（`binop.py:31-51`）：① `isinstance(value, Overwrite)`（`:44`）⇒ `(True, value.value)`；② 单键 dict `{"__overwrite__": v}`（`:46-48`）⇒ `(True, v)`；③ `{"value": …, "type": "__overwrite__"}`（`:49-50`）⇒ `(True, value["value"])`；否则 `(False, None)` |
| 消费方 | `BinaryOperatorAggregate.update`（W2 · binop 语义）+ `DeltaChannel.update`（W4 · delta 语义）—— 共用同一函数（上游 `delta.py:13` 同款关系） |

### 7.9 `InvalidUpdateValueError`（新 L2 错误类型 · D-20）

| 项 | 冻结 |
|---|---|
| 继承 | `FreegraphError` **且** `ValueError`（与 `InvalidChannelUpdateError` / `InvalidSchemaError` 同款族） |
| 结构化字段 | `key: str` + `reason: str` —— `reason` = **冻结短码集** `{not_in_names, guard_multi_value, double_overwrite}`（只增不删 · 未来新触发点走「只增」） |
| 触发点（4） | ① 屏障非 `names` 值（`not_in_names`）② `UntrackedValue` guard 违例（`guard_multi_value`）③ binop 同批双 `Overwrite`（`double_overwrite`）④ delta 同批双 `Overwrite`（`double_overwrite`） |
| 消息（上游要点逐字 · **可**含值名） | ① `At key '<key>': Value <value> not in <names>` ② `At key '<key>': UntrackedValue(guard=True) can receive only one value per step. Use guard=False if you want to store any one of multiple values.` ③④ `Can receive only one Overwrite value per super-step.` |
| 纪律 | 结构化字段 **MUST NOT** 携带用户值（FR-017 ⑥ / E-3 同口径 —— 消息文本是摘要非字段）；`except FreegraphError` 可捕获；L2（不进契约层/门面） |

### 7.10 纯度白名单 · 按类注册表（FR-108 ④ · 实施轮扩展 `test_channel_purity.py` 的形态）

| 类 | 公开属性加性项（基线 7 项之外） | 槽位加性项（基线 4 槽 + 既有 `_guard` 之外） |
|---|---|---|
| `LastValueAfterFinish` | `finished` | `_finished` |
| `NamedBarrierValue` | `names` · `seen` | `_names` · `_seen` |
| `NamedBarrierValueAfterFinish` | `names` · `seen` · `finished` | `_names` · `_seen` · `_finished` |
| `AnyValue` | —（无加性） | —（无加性） |
| `UntrackedValue` | `guard` | `_guard` |
| `Topic` | `values` · `accumulate` | `_values` · `_accumulate` |
| `DeltaChannel` | `snapshot_frequency`（`reducer` 属基线 7 项） | `_snapshot_frequency` |
| **既有三类** | **不变**（断言修改数 == 0 · SC-106 / SC-108） | **不变** |

### 7.11 导出面（FR-110 · `runtime.__all__` **23 → 32**）

新增 **9** 符号（逐字冻结）：`LastValueAfterFinish` · `NamedBarrierValue` ·
`NamedBarrierValueAfterFinish` · `AnyValue` · `UntrackedValue` · `Topic` · `DeltaChannel` ·
`Overwrite` · `InvalidUpdateValueError`。
⚠️ 同批联动（W8 · 拆分而不删）：`_runtime_export_manifest.py`（集合清单 + `errors.__all__`
清单）· `test_invoke_full_state.py:213`（硬编码计数 23 → 32）· `channel-contract.md` §6
（I-24+ ⇒ `test_channel_contract.py:153`「恰为 23 条」同批改「恰为 N 条」）。
**公开面不变**：门面 10 / 契约层 27 / COMPAT 机读段 33 行（G7 / G15 零改动）。

### 7.12 增量不变量（I-24…I-32 · 预冻结 · 契约 §6 增行用 · 只增不改）

| # | 不变量 |
|---|---|
| I-24 | `LastValueAfterFinish` 可用性 = 有值 **且** finished；**新写入必复位 `finished`**（finish 后再写 ⇒ 又不可用）；`consume()` 后双槽复位（`last_value.py:126,130-136,150-151`） |
| I-25 | `NamedBarrierValue` 可用性 = `seen == names`；非 `names` 值 ⇒ `InvalidUpdateValueError(not_in_names)` 且 `seen` 不变；**全收 `get()` 返回 `None`**（怪癖）；空 `names` ⇒ 构造后即可用（`named_barrier_value.py:56-75`） |
| I-26 | `NamedBarrierValueAfterFinish` 可用性 = finished **且**全收；`consume()` 复位双槽；`finish()` 仅在全收时置位（`:147-167`） |
| I-27 | `AnyValue` **空序列 ⇒ 清除**（有值返真 / 无值返假）—— 空序列行为**逐类上游同款**（与 `EphemeralValue` 的 P2-a 口径同款 · 更替登记 #3 勘正版 · `any_value.py:52-58`） |
| I-28 | `Overwrite` ⇒ **覆盖而非归约**（归约器调用次数增量 == 0）· 同批第二个 ⇒ `InvalidUpdateValueError(double_overwrite)` · binop：**其后**普通值跳过；delta：**整批**被取代（两者逐字 · MUST NOT 统一）（`binop.py:132-143` · `delta.py:163-180`） |
| I-29 | `consume()` / `finish()` 缺省 no-op ⇒ 既有三类通道与第三方自定义通道**零改动**（`channel.py:161-167` · SC-106） |
| I-30 | `InvalidUpdateValueError.reason` ∈ 冻结短码集 `{not_in_names, guard_multi_value, double_overwrite}` · 结构化字段不带用户值 · `except FreegraphError` 可捕获 |
| I-31 | `UntrackedValue` 的 `checkpoint()` 恒 `_MISSING`（never checkpointed）· `from_checkpoint()` 不恢复值 · `copy()` 保值（`untracked_value.py:40-54`） |
| I-32 | `DeltaChannel`：批式归约 `reducer(state, [writes])` · `snapshot_frequency <= 0` 构造 `ValueError` · `checkpoint()` 恒 `_MISSING` · 空实例**写入期**推导（不可实例化 ⇒ 异常上传）（`delta.py:77-79,181-183,193-204`） |
