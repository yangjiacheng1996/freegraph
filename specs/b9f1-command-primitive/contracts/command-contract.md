<!-- authority: yes -->

# 命令契约（Command Contract）—— B9F1 的**唯一权威**

**Feature**: `B9F1` · **Spec**: [../spec.md](../spec.md) · **Plan**: [../plan.md](../plan.md)
**核实环境**: CPython **3.12.3** · 上游 `langgraph` **1.2.11**（核实于 2026-11-11）

> **本文件是「`Command` 的运行期语义长什么样、怎么用」的**唯一权威**（沿用 B3F1 的层注册表先例：
> 机器可读 Markdown + `<!-- authority: yes -->` 标记；与 B7F1 的 `superstep-contract.md` /
> B5F1 的 `channel-contract.md` **同款形态**）。
> **spec** 讲「**要什么**」（需求与判据）· 本文件讲「**是什么**」（**逐字冻结的数据契约**）。
> ⚠️ 两者冲突时以 **spec** 为准（spec 是上位文档），并 MUST 回修本文件。
>
> **落位**：**L2**（`src/freegraph/runtime/`）· **导出面零新增**（`freegraph.runtime.__all__` **仍 20**）
> ⇒ `Command` 的对外导出沿用 **L1（18 符号面）** 与 **门面（7 符号面）** 的既有位置。
> ⚠️ **本契约 MUST NOT** 被测试**直接断言**其 Markdown 文本以外的「同源事实」——
> 测试**断言行为**（可观察语义）；本文件是**判据**，`upstream-parity.md` 是**证据**。

---

## 1. 抽象（**零新增公开面**）

| 项 | 契约 |
|---|---|
| 宿主模块 | `freegraph.runtime.superstep`（L2 · **既有文件 · 修改** · 不新增注册表条目） |
| 导出 | **零新增**（`freegraph.runtime.__all__` **仍 20** 个符号）—— 本 feature 是**行为**的交付，不是**名字**的交付 |
| 复用的类型 | `freegraph.contracts.types.Command`（**L1 已冻结** · `types.py:32-83`）· `Command.PARENT`（`types.py:64`） |
| 复用的错误 | `freegraph.contracts.errors.InvalidUpdateError`（L1 · `invalid_keys`）· `freegraph.runtime.errors.InvalidChannelUpdateError`（B5F1） |
| 依赖 | **只依赖标准库** + **L1** + **同目录既有模块**（`channel` / `read` / `errors`）⇒ 零第三方 |

---

## 2. 节点返回值（三形态 · **归一为一种内部形状**）

| 形态 | 语法 | 归一后的待写入 | 归一后的跳转目标 |
|---|---|---|---|
| **部分状态** | `dict` | 该 dict 的 items（键序 = 插入序） | （无） |
| **单条命令** | `Command` | `command.update`（若 `not None`）的 items | `command.goto`（若 `not None`） |
| **命令列表** | `list[Command \| dict]` | **按列表顺序**把各元素归入同一份 | 各条命令 `goto` 的**并集**（保序去重） |
| **无写入** | `None` | **零写入**（该位**不产生动作**） | （无） |

⚠️ **2026-11-12 上游对齐 P3**（**上游同款**）：
* **`None` 是合法形态**（**无写入**）—— 上游 `langgraph/graph/state.py:1459-1460`
  的 `if input is None: return None` ⇒ 原「`None` 属非法形态（V-9）」**已取消**；
* **空列表是**非法**形态**（**失败**）—— 上游的判据是
  `isinstance(input,(list,tuple)) and input and any(...)` ⇒ **空列表落 `else`**
  ⇒ 抛 `InvalidUpdateError("Expected dict, got []")`（上游 `graph/state.py:1488-1492`）
  ⇒ freegraph 抛内置 `TypeError`（**类型不同 · 语义等价**）⇒ 原「空列表 = 无操作」
  **已取消**。

**统一形状**（内部中间产物 · **不进公开面**）：

```text
{"writes": dict[str, tuple[Any, ...]], "gotos": tuple[str, ...], "fanout": tuple[Any, ...]}
```

> ⚠️ **2026-11-14 · B11F1 回溯修订 F-10 / F-14（拆分而不删）**：归一形状**增一个键** `fanout`
> （元素 = `_FanOutTask` · B11F1 的私有形状）；**既有 `writes` / `gotos` 两键与既有断言逐字不变**。
> `fanout` 来自 `Command.goto` 槽位里的 `Send` 元素（**不是边**）⇒ 运行期语义归 **B11F1**。

⚠️ **归一是唯一的新增概念** ⇒ 三种形态归一后**只有一种内部表示** ⇒
「未知 key 报错」「归约器语义」「批量合并」「原子性」**全部复用 B7F1 的同一条路径**。
⚠️ **`writes` MUST 是「每 key 一个**值序列**」**（**不是** `dict[str, Any]`）——
命令列表里**两条命令写同一个 key** 时，单值形态会**后者覆盖前者** ⇒ 违反「不覆盖」与「按列表顺序归约」
⇒ **2026-11-11 分析轮（发起者拍板 · Q1）** 冻结为**值序列** ⇒ 与 B7F1 的 `node_writes`
（节点 → 通道 key → **值序列**）**同构** ⇒ 合并路径**零改动**。

---

## 3. `goto` 的形态解析（**逐字**）

| 输入 | 解析结果 | 说明 |
|---|---|---|
| `None` | 无跳转 | 该位**未提供** |
| `str`（**先判 `isinstance(x, str)`**） | **一个**目标 | ⚠️ `str` 本身也是 `Sequence[str]` ⇒ **顺序判断会把它拆成字符序列**（L1 docstring 逐字点名） |
| `Sequence[str]`（非空） | **多个**目标（保序去重） | 每条目标各自成边 |
| `Send`（**2026-11-14 · B11F1 F-10 / F-14**） | **一个 fan-out 任务**（**不是**边目标 · 不消费触发源版本） | 上游同款（`graph/state.py:1768-1774`）· 运行期语义归 **B11F1** |
| `Sequence[str \| Send]`（非空） | **逐元素分派**：`str` → 边目标；`Send` → fan-out 任务（保序） | 上游同款；**MUST NOT** 把整个序列当同一种东西处理 |
| `Sequence[str]` / `Sequence[str \| Send]`（空） | 无跳转 | 「显式给了但内容为空」= **该位不产生动作** |
| 终止标记 `"__end__"` | **无跳转**（该位不产生动作） | 与门面的 `END` **逐字相等**；⚠️ **不终止整张图**（其它触发源照常推进）⇒ **终止是「收敛」的结果** |
| `Command.PARENT`（= `"__parent__"`） | **显式失败** | `NotImplementedError` · 点名「子图属 v2 能力」 |
| 其它 `str`（不在节点表 / 空串 / `START`） | **显式失败** | `ValueError` · 点名目标 |
| 其它类型 / 序列含非 `str` 且非 `Send`（**B11F1 F-10 / F-14**） | **显式失败** | `TypeError` |

⚠️ **终止标记以**字面量**判定**（L2 **MUST NOT** import 门面 · ARCH-1）⇒
门面的 `END` 值 MUST 与该字面量**逐字相等**（**可自动核对**）。

---

## 4. `update` 的形态解析（**逐字**）

| 输入 | 解析结果 |
|---|---|
| `None` | 无写入（该位**未提供**） |
| `dict`（**空**） | 无写入（该位**不产生动作**） |
| `dict`（非空） | 逐 key 归入待写入 |
| 其它类型 | **显式失败**（`TypeError`） |

---

## 5. 跳转的落点（**边触发源空间**）

| 项 | 契约 |
|---|---|
| 触发源标识 | `("e", 源节点名)` —— **边空间**（与通道空间 `("c", key)` **分离** · B7F1 裁定 3） |
| 版本 | 源节点的**执行版本**（每执行成功一次 +1）⇒ 与静态边**同款** |
| 判定式 | `version(s) > seen(N)[s]` —— **无「有值」门槛** ⇒ 目标**订阅的通道都没值也照跑** |
| 生效时机 | **下一轮**（本轮触发判定已过 ⇒ 本轮不产生新的触发） |
| 生命周期 | 由源节点的**最近一次执行**决定 ⇒ 再次执行且不给 `goto` ⇒ **旧目标被清空** |
| 与静态边 | **叠加**（静态边目标与 `goto` 目标**都**在下一轮被触发） |
| 目标的入参 | **正常稀疏读**的结果（= `read_channels(子映射)` · 子映射按**通道映射顺序**构造）⇒ **读得到**源节点本次 `update` 的内容 |

---

## 6. 写入合并（**与普通返回值同一条路径**）

| 规则 | 内容 |
|---|---|
| **一条路径** | 归一后的待写入交给**同一个**合并实现 ⇒ 未知 key / 归约器 / 覆盖型冲突 / 原子性 **全部复用** |
| **批量** | 每通道**一次** `Channel.update(values)`（B7F1 FR-005） |
| **归约型** | 按序逐个归约（列表写法 ⇒ **按列表顺序**） |
| **覆盖型多写** | **显式失败**（`InvalidChannelUpdateError` · B5F1 既有类型） |
| **未知 key** | **显式失败**（`InvalidUpdateError` · L1 · `invalid_keys` 列**全部**） |
| **归属** | 写入归到**返回它的那个节点**名下（`node_writes` 的**按节点分组**） |
| **原子性** | 本轮出错 ⇒ **全部**待写入不合并 · 通道值保持轮初 · **版本不推进** |

---

## 7. 失败信号（**分类** · 与 B7F1 的 V-1…V-8 同族）

| # | 场景 | 信号 | 消息 MUST 点名 |
|---|---|---|---|
| **V-9** | 返回值形态非法（**不含** `None` · **含空列表**） | `TypeError` | 返回值的类型 |
| **V-10** | 列表元素类型非法 | `TypeError` | 元素的类型 |
| **V-11** | `update` **既非 `dict`** **又非** list/tuple of 2-tuples | `TypeError` | `update` 的类型 |
| **V-12** | `goto` 形态非法 | `TypeError` | 元素的类型 |
| **V-13** | `goto` 目标不在节点表 / 空串 / `START` | `ValueError` | **该目标名** |
| **V-14** | `goto == Command.PARENT` | `NotImplementedError` | `__parent__` + 「子图属 v2 能力」 |
| **V-14'** | `Command.graph == Command.PARENT` | `NotImplementedError` | `__parent__` + 「子图属 v2 能力」 |

⚠️ **2026-11-12 上游对齐 P3**：**V-14'** 是**上游同款**（上游
`langgraph/graph/state.py:1761-1762` 抛 `ParentCommand` · 上游 `errors.py:129-133`）
⇒ freegraph **失败**而非静默 ⇒ 异常**类型**与上游不同（内置 `NotImplementedError`
vs 上游 `ParentCommand`）· **语义等价（都是失败）** ⇒ 与 **V-14** 同一口径。

⚠️ **V-13 与 V-14 MUST NOT 合并** ⇒ 「**写错了**」与「**合法但未实现**」**可区分**（SC-005）。

---

## 8. 可观察面（**四字段冻结面不动**）

| 项 | 契约 |
|---|---|
| `SuperStepResult` | 字段数 == **4**（`state` / `executed` / `node_writes` / `steps`）⇒ **MUST NOT** 为记录跳转而扩字段 |
| 跳转的证据 | ① **下一轮 `executed`** 里出现目标节点 · ② **L1 的 `StateSnapshot.next`**（「下一轮要执行的节点名」· 与上游 `types.py:688-689` **同款**） |
| `node_writes` | **按节点分组**（节点名 → 通道 key → 值序列）⇒ `Command.update` 归**源节点** |
| 可观测层 | 本 feature **零越界** ⇒ 触发源的暴露口径归 **B19F1**（下游承接 **D-3**） |

---

## 9. 不变量（**逐条可断言**）

| # | 不变量 | 可判定方式 |
|---|---|---|
| **I-1** | 返回值**只有四种合法形态**（`dict` / `Command` / 列表 / **`None`**）<br>⚠️ **2026-11-12 上游对齐 P3**：`None` 已合法（**无写入** · 上游 `graph/state.py:1459-1460`） | 形态穷举 + 非法形态 ⇒ `TypeError` |
| **I-2** | 三形态归一后**共用同一条合并路径** | 同一 key 三种写法 ⇒ 结果**逐项相等** |
| **I-3** | `Command.update` 归**源节点** | `node_writes` 的 key 集合 |
| **I-4** | 列表写入**按列表顺序**合并 | 与「按序逐条写入」**逐元素相等** |
| **I-5** | 列表里每条 `goto` **各自成边**<br>⚠️ **2026-11-14 · B11F1 回溯修订 F-14（拆分而不删）**：`goto` 槽位里的 **`Send` 元素**是**例外** —— 它产生 **fan-out 任务**（不是边 · 不消费触发源版本）；`str` 元素仍各自成边 | 全部 `str` 目标**都**被执行；`Send` 元素 ⇒ fan-out 任务数 == `Send` 条数 |
| **I-6** | 动态边**整体替换**<br>⚠️ **2026-11-14 · B11F1 回溯修订 F-14（拆分而不删）**：同一节点一轮内**多个任务**各产出 `gotos` 时，`dynamic_edges[目标]` 取 **TaskId 序最后一个**任务的产出（单任务场景原断言逐字保留） | 再次执行无 `goto` ⇒ 旧目标不再被触发；多任务 ⇒ 取 TaskId 最后任务 |
| **I-7** | 目标**下一轮**才被触发 | 同轮内目标未被执行 |
| **I-8** | 目标**无「有值」门槛** | 订阅通道无值仍被执行 |
| **I-9** | 目标入参 = **正常稀疏读** | 与 `read_channels(子映射)` **逐字相等** |
| **I-10** | 目标**读得到**本次 `update` | 目标入参含该内容 |
| **I-11** | 动态边与静态边**叠加** | 两个目标都被触发 |
| **I-12** | `END` **不跳转、不终止** | 静态边目标仍被执行 + 更新生效 |
| **I-13** | 空槽位（`update={}` / `goto=()`）= **无操作**<br>⚠️ **2026-11-12 上游对齐 P3**：**空列表 ≠ 无操作** ⇒ **失败**（上游同款） | 零写入 + 零跳转 + 计入执行记录 |
| **I-14** | 结果对象**四字段** | 字段数断言 |

---

## 10. 边界（本契约**不**规定的事）

| 项 | 归属 |
|---|---|
| `Command` 作为**图的输入**（`invoke(Command(resume=...))`） | **B7F3 / B10F1**（上游的 `map_command` 是**输入**路径） |
| `Command.resume` 的**恢复效果** | **B10F1**（下游承接 **D-2**） |
| `Send` 动态 fan-out | **B11F1** |
| 子图与 `Command.PARENT` 的**跨层传播** | **v2**（C26） |
| 触发源在 span 上的**暴露** | **B19F1**（下游承接 **D-3**） |
| 并发下的合并顺序 | **B12F1**（下游承接 **D-1**） |
| `compile()` / `invoke()` / `StateGraph` | **B7F2 / B7F3 / B6F1** |
| checkpoint / 状态历史 | **B14F1 / B15F1 / B16F1** |

---

## 11. 增量契约（2026-12-15 · `Command.PARENT` claim/delivery · I-15…I-23 续 §9）

> 权威同 §1（唯一权威）；编号续接 I-1…I-14（拆分而不删 · M1 各条**逐字不变**）。
> 行为契约全文见 spec 增量节 §3/§6；实现落点见 plan 增量节 / research §5。

- **I-15（投递主体 · 单跳）**：子图语境节点返回 `Command(graph=Command.PARENT, update=...)`
  ⇒ `update` MUST 投递**直接父图**通道（父图通道语义归约）；`goto` MUST 作用于父图
  （动态边 · producer = 载体节点名 · 「下一轮」同款）；多层嵌套 MUST 单跳逐层合成
  （MUST NOT 远程跳转）。上游锚点：`pregel/_retry.py:618-632` / `:753-777` ·
  `graph/state.py:1761-1762`（`langgraph 1.2.11` · 2026-12-15 重核）。
- **I-16（统一抬升 · 根语境冒泡）**：`graph=Command.PARENT` MUST **一律抬 `ParentCommand`**
  （根/子分支统一 · V-14 根分支退役 · **X-5**）；认领判据 = **`cmd.graph == Command.PARENT`
  哨兵 且 本任务为子图 wrapper 任务**（实现轮探针订正 · 任意非 PARENT 图值**不产生异常**
  ——槽位忽略 · 图内生效 · 上游同形 · 见 I-22）；无父帧 ⇒ 冒泡至调用方（`args[0]` = 原
  `Command`）；未 catch ⇒ invoke 显式失败（⊂ `FreegraphError`）。
- **I-17（stream 信封）**：投递产物 MUST 出现在**父 ns** updates 信封 · 键 = **载体节点名**；
  子层 ns MUST NOT 因该命令产生 updates 事件（上游 P4 对位）。
- **I-18（checkpoint 归属）**：投递值 MUST 写**父层 ns** checkpoint；子层 ns 快照 MUST NOT
  含投递值（上游 P5 对位 · ns 维度 = B27F1 `(thread_id, ns)` 键复用）。
- **I-19（resume 交互 · D-2 边界）**：投递 MUST 先于父图 interrupt 完成并随父层 checkpoint
  落盘；resume 流程不受扰动（恢复后节点读得到投递值 · P12）；`Command.resume` 槽位语义
  MUST 仍归 **B10F1**（本契约不规定 · MUST NOT 改写）。
- **I-20（列表兄弟各自生效 · Q6 = A）**：命令列表含 PARENT ⇒ PARENT 投递 + 兄弟写入
  **本轮合并进子图状态**（子层 checkpoint 可观察）后 re-raise 中断子图；`ParentCommand`
  抬升 = 控制流信号 ≠ 错误轮（§5 合并路径的**限定注记**：「出错轮不合并」仅适用真错误）；
  MUST NOT 发明「子图跑完再投递」时序（上游 P7 = 兄弟丢弃 · **X-7** 不照抄）。
- **I-21（跨图未知 key 更严）**：投递 `update` 含父图 schema 未知 key ⇒ MUST 抛
  `InvalidUpdateError`（`invalid_keys` 全列 · C6 同型 · 复用父图既有合并路径 ⇒ 零新增校验）；
  MUST NOT 静默丢弃（上游 P3 = 完全静默 · **X-6** STRICTER）；图内路径（§6）逐字不变。
- **I-22（负向判词保持）**：`Send(node="__parent__")` ⇒ V-19 / `goto="__parent__"` ⇒
  V-14-goto / `__parent__` 保留名 ⇒ 构造期 `ValueError` —— 三面**一字不改**（裁定 30 ·
  零翻转）；B27F1 已撤的子图语境 V-20 blanket 拒绝 MUST NOT 回退；`Command(graph=<任意
  非 PARENT 字符串>)` ⇒ **跟随上游：忽略槽位 · `goto`/`update` 照常图内生效 · 不抛错**
  （实现轮探针订正 · `graph/state.py:1761` 只检查 PARENT 哨兵 · 上游 ns/任务名路由不复制）。
- **I-23（载体零重造 + 计数恒定）**：认领/投递 MUST 复用 `ParentCommand` /
  `parent_frame_ns` / `_ns.py` 装配式（新增 ns 装配路径 == 0）；契约层 `__all__` == 50 ·
  门面 == 11 · runtime == 32 · 门禁 == 30（B27F1 W1 红线）。
