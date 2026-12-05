# 上游语义对照表（LangGraph → freegraph）—— B5F1 的**证据表**

**Feature**: `B5F1` · **Spec**: [../spec.md](../spec.md) · **契约权威**: [channel-contract.md](./channel-contract.md)

> **核实环境**：`langgraph` **1.2.11**（`…/site-packages/langgraph/`）· CPython **3.12.3**
> —— 核实于 **2026-11-08**。
> ⚠️ **换上游版本后 MUST 重新核实全部行号**（宪法原则 VIII · spec FR-021）⇒ **MUST NOT** 凭记忆沿用。
> **增量核实（2026-12-06 · Session 2026-12-06）**：增量锚点（P-13…P-20 与 §3 勘正行）
> **本轮逐条实测重核实**（`.venv` CPython 3.11 · `langgraph 1.2.11`）；基线行锚点本轮
> 抽查一致（`last_value` / `binop` / `ephemeral_value` / `pregel/_algo`）—— 换版本仍须
> **全部**重核实。

> **本表的用途与边界**：
> ① **证据表** —— 逐条标注「freegraph 的口径 ↔ 上游的实现 ↔ 上游行号」⇒ 满足 spec FR-021
> （与上游的语义对应**须标注源码行号**）与宪法原则 VIII；
> ② **MUST NOT** 被测试解析 —— 与 B4F1 的 `binary-criterion.md` **相反**：那一份是**判据**
> （测试必须解析它，否则判据与断言同源 ⇒ 自证），本份是**证据**（测试**直接断言行为**，
> 解析证据表反而会让人「照着表写实现」⇒ 判据与实现同源）。
> ③ **零依赖** —— 上游**不进**仓库依赖声明、不进 CI（沿用 B4F1 澄清 Q5 的口径）。

---

## 1. 对照表（§2 = 逐条对照 · **12 条** + 增量 **8 条**（P-13…P-20 · 2026-12-06））

| # | 语义点 | freegraph 口径 | 上游实现 | 上游行号（`langgraph 1.2.11`） | 差异 |
|---|---|---|---|---|---|
| P-01 | **覆盖语义** | `LastValue.update([v])` ⇒ 值 == `v`（旧值丢弃 · C3） | `self.value = values[-1]` | `channels/last_value.py:66` | **无** |
| P-02 | **一步内多值 ⇒ 失败** | 抛 `InvalidChannelUpdateError`；**值不变** | 抛 `InvalidUpdateError` | `channels/last_value.py:56-64` | 异常**类型名**不同（freegraph 自有类型） |
| P-03 | **写入空序列** | 无操作（返回假） | `if len(values) == 0: return False` | `channels/last_value.py:57-58` | **无** |
| P-04 | **有值 / 无值判定** | `is_available()`（恒不抛错）+ `get()` 抛 `EmptyChannelError` | `is_available()` / `get()` 抛 `EmptyChannelError` | `channels/last_value.py:69-75` | 异常**类型名**不同 |
| P-05 | **空值推导** | 剥 `Annotated`/`Required`/`NotRequired` → 抽象容器映射 → `typ()`；失败 ⇒ 初始「无值」 | `_strip_extras` → 抽象容器映射 → `try: typ() except Exception: MISSING` | `channels/binop.py:22-28` · `:82-92` | **剥离口径不同**（窄 vs 宽）⇒ **空值结果等价** |
| P-06 | **抽象容器映射** | `Sequence`/`MutableSequence`→`list`；`Set`/`MutableSet`→`set`；`Mapping`/`MutableMapping`→`dict` | 同 6 项 | `channels/binop.py:83-88` | **无** |
| P-07 | **首次写入的 `current`** | 通道**无值** ⇒ **直存**（归约器调用次数 == 0） | `if self.value is MISSING: self.value = values[0]` | `channels/binop.py:126-128` | **无** |
| P-08 | **归约调用形式** | `值 = reducer(写入前的值, 新值)`；多值**按序** | `self.value = self.operator(self.value, value)` | `channels/binop.py:143`（`update` 全段 `:123-144`） | **无** |
| P-09 | **归约失败不污染状态** | 赋值只在 reducer 返回后发生 ⇒ 值不变 | 同（同一行结构） | `channels/binop.py:143` | **无** |
| P-10 | **路由通道清空** | **显式** `clear()` ⇒ 无值 | 对本步未更新的通道调 `update(EMPTY_SEQ)` ⇒ `value = MISSING` | `channels/ephemeral_value.py:55-60` · `pregel/_algo.py:326-334` | **机制不同** ⇒ **可观察语义等价** |
| P-11 | **路由通道一步内多值** | 抛 `InvalidChannelUpdateError` | 抛 `InvalidUpdateError`（guard） | `channels/ephemeral_value.py:62-65` | 异常**类型名**不同 |
| P-12 | **清空语义（三类统一）** | 三类通道的 `clear()` **一律** ⇒ 无值 | **上游无 `clear()` 方法** —— 步末靠 `update(EMPTY_SEQ)`，而**三类通道反应不同**：覆盖型 **no-op**（值保留）· 归约型 **no-op**（值保留）· 路由型 ⇒ `MISSING` | `channels/base.py:19-121`（`BaseChannel` **无** `clear`）· `channels/last_value.py:56-58` · `channels/binop.py:123-125` · `channels/ephemeral_value.py:55-61` | **机制不同**（freegraph 新增显式操作）⇒ **可观察语义等价的落点是「步末调用哪些通道」**（**B7F1**：步末**只**清路由型 · 裁定 17 ② · contract §7 `B-2`） |

## 2. 调度层侧的对照（供 B7F1 / B5F2 参考 · 本 feature **不实现**）

| # | 语义点 | 上游实现 | 上游行号 | 对 freegraph 的含义 |
|---|---|---|---|---|
| S-01 | **本步写入批量交给通道** | `channels[chan].update(vals)` | `pregel/_algo.py:317-320` | ⇒ 通道的写入接口是**批量**（spec FR-002） |
| S-02 | **用 `update()` 的返回值判断「本步是否更新过通道」** | `if channels[chan].update(vals) … updated_channels.add(chan)` | `pregel/_algo.py:319-324` | ⇒ **`update()` 的返回值语义必须是「本次写了值」**（spec FR-002 📌 · 澄清轮 Q5） |
| S-03 | **C4 稀疏读 = 跳过抛 `EmptyChannelError` 的通道** | `read_channels` 捕获 `EmptyChannelError` 后 `pass` | `pregel/_io.py:38-53` | ⇒ B5F2 直接照搬该口径；本 feature 只保证「有值 / 无值」**完全可判定** |
| S-04 | **映射规则** | `_get_channel`：先剥 `Required`/`NotRequired` → 有归约器走 `_is_field_binop` → 否则 `LastValue` 兜底 | `graph/state.py:1850-1873` | ⇒ freegraph 的 `build_channel` 规则与之一致（spec FR-012） |
| S-05 | **步末清空哪些通道** | 步末**只**对**路由型**通道调 `clear()`（覆盖型 / 归约型**保留**其值） | 对本步未更新的通道调 `update(EMPTY_SEQ)`，而覆盖型 / 归约型对其 **no-op**（值保留） | `pregel/_algo.py:326-334` · `channels/last_value.py:56-58` · `channels/binop.py:123-125` | ⇒ **B7F1 的步末调用范围 MUST 与上游逐字同构**（否则覆盖型的「末值保留」/ 归约型的「累积保留」被抹掉 · 裁定 17 ② · contract §7 `B-2`） |
| P-13 | **`LastValueAfterFinish` 通道级语义**（增量 2026-12-06） | defer 载体：finish 前不可用 / 可用后即清除 / **新写入复位 `finished`** / 多值**取末值无 guard**（怪癖）/ `checkpoint` = `(value, finished)` | 上游同类逐字（含**无 guard** 怪癖 · 对照 `LastValue` 有 guard） | `channels/last_value.py:81-151` | **无**（异常类型名不同 = freegraph 自有类型 · P-02 同款处置） |
| P-14 | **`NamedBarrierValue` 全收放行** | `seen` 累积三规则 / 非 `names` 值显式失败 / **全收 `get()` 返 `None`**（怪癖）/ 空 `names` 空真 / `checkpoint()` 按引用 | 上游同类逐字 | `named_barrier_value.py:13-81` | **无**（同上） |
| P-15 | **`NamedBarrierValueAfterFinish`** | finish 门 / consume 复位双槽 / **`update` 不复位 `finished`**（怪癖） | 上游同类逐字（**各自直承** `BaseChannel` · 非继承） | `named_barrier_value.py:84-167` · 消费方 `graph/state.py:1561-1568` | **无** |
| P-16 | **`AnyValue`** | 末值无 guard / **空序列 ⇒ 清除**（怪癖 · 与 `EphemeralValue` P2-a 口径同款） | 上游同类逐字 | `any_value.py:15-71` | **无** |
| P-17 | **`UntrackedValue`** | guard 参数 / **`checkpoint()` 恒 `_MISSING`** / `copy()` 保值（MUST 覆写） | 上游同类逐字 | `untracked_value.py:15-73` | **无** |
| P-18 | **`Topic`** | 非 accumulate ⇒ **调用开头先清**（怪癖）/ 一层摊平 / `get()` 返副本 | 上游同类 —— 除 `get()` 空 ⇒ 上游**抛类本身**（`:91`）· freegraph 抛**实例（带 `key`）**（FR-017 冻结面优先） | `topic.py:13-94` | **机制差异**（捕获行为无可观察差异 · 裁定 6/17 先例） |
| P-19 | **`DeltaChannel` 通道侧** | 批式归约 `reducer(base, list(values))` / 批内 Overwrite ⇒ **整批取代** / `checkpoint()` 恒 `_MISSING` / 空实例写入期推导 | 上游通道侧逐字 —— **快照集成面**（`_DeltaSnapshot` / `replay_writes` / `get_delta_channel_history`）**不照抄**（归 B14F1 · 上游 `delta.py:8-19` 硬 import `langgraph.checkpoint.*` ⇒ 零依赖红线） | `delta.py:25-204`（**Beta** `:29-37` · 治理登记 DR-7） | **能力拆分**（通道侧 SAME · 集成面登记 B14F1） |
| P-20 | **`Overwrite` + binop 覆盖分支** | 三形态识别 / **覆盖而非归约** / 同批双 ⇒ 显式失败 / **其后普通值跳过**（怪癖 · 之前照常归约 · 抛错时值 = 首包装值）· 首值直存先于识别 | 上游逐字 | `binop.py:31-51,123-144` · `types.py:977-978,1016,1019` · `_internal/_constants.py:95` | **无**（异常类型名不同 = freegraph 自有类型 · 落位 L2 的 DIFF 登记） |

## 3. 上游「未实现」形态的**历史登记**（⚠️ 2026-12-06 增量**勘正** —— 逐行见「freegraph 处置」列）

| # | 形态 | 上游出处 | freegraph 处置 |
|---|---|---|---|
| N-01 | `Overwrite` 旁路值（单值覆盖） | `channels/binop.py:31-51`（`_get_overwrite`）· `types.py:977-978,1016,1019` | **已交付**（2026-12-06 增量 · FR-105 · 落位 L2 `overwrite.py` · 三形态 + 怪癖逐字 · 上游公开 `types` 落位的 **DIFF 登记** · 契约 §8.8）—— 原「不做」处置**作废**（DR-3 更替） |
| N-02 | `Topic` / `Barrier` / `AnyValue` / `NamedBarrierValue` | `channels/topic.py` · `channels/named_barrier_value.py` · `channels/any_value.py` | **已交付**（2026-12-06 增量 · FR-101…FR-104 · 7 类含 `UntrackedValue` / `DeltaChannel`；`Barrier` 无上游同名类 —— 对位 = `NamedBarrierValue`；**注解形态注入**仍属既有 Out of Scope（analyze 轮 C2 裁定 · 消费路径 = 显式构造）） |
| N-03 | 通道的 `copy()` / `checkpoint()` / `from_checkpoint()` | `channels/base.py:40-65` | **勘正**（2026-12-06）：通道侧协议方法**已在 P2-a（2026-11-12）落地**（freegraph `channel.py:131-167` · 本行自基线时已过时）；新通道的通道侧方法本增量交付（FR-101 ⑦ 等 · 契约 §8）；**持久化集成**（saver 存取载荷）仍归 **B14F1** |
| N-04 | `consume()` / `finish()` 钩子 | `channels/base.py:101-121` | **通道级已交付**（2026-12-06 增量 · ABC 缺省钩子 P2-a 时已在 · 新类覆写 `consume` / `finish` · FR-106 · 契约 §8.0）· **全局接线**仍归 **B7F1**（收官）/ **B28F1**（defer 门 · FR-111） |

---

## 4. 核实记录（可复现）

```bash
# 上游版本与路径
python3 -c "import importlib.metadata as m; print(m.version('langgraph'))"     # 1.2.11
python3 -c "import langgraph.channels, os; print(os.path.dirname(langgraph.channels.__file__))"

# 逐条行号复核（示例：P-07 的首次写入直存）
sed -n '123,144p'  …/site-packages/langgraph/channels/binop.py
sed -n '56,67p'    …/site-packages/langgraph/channels/last_value.py
sed -n '55,65p'    …/site-packages/langgraph/channels/ephemeral_value.py
sed -n '317,334p'  …/site-packages/langgraph/pregel/_algo.py
sed -n '38,53p'    …/site-packages/langgraph/pregel/_io.py
sed -n '1850,1873p'…/site-packages/langgraph/graph/state.py

# P-12 / S-05 的复核（上游**没有** clear()；三类通道对 update([]) 的反应不同）
grep -n "def clear" …/site-packages/langgraph/channels/*.py                       # ⇒ 无命中
sed -n '56,58p'    …/site-packages/langgraph/channels/last_value.py                # 覆盖型 ⇒ no-op
sed -n '123,125p'  …/site-packages/langgraph/channels/binop.py                    # 归约型 ⇒ no-op
sed -n '55,61p'    …/site-packages/langgraph/channels/ephemeral_value.py           # 路由型 ⇒ MISSING
```

> **📌 换版本纪律**：本表任一行号在**换 `langgraph` 版本**后 MUST **重新核实**，
> 并把「核实环境」一栏更新为新版本 + 新核实日期（宪法原则 VIII · spec FR-021）。
