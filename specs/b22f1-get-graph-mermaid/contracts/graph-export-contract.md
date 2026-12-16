> **2026-11-20 后续修订（C25 正式作废）**：节点别名已移除；图导出继续使用内部节点名（`name == id`）。本契约中 alias 相关文字保留为历史。

<!-- authority: yes -->

# 图导出 / mermaid 契约（graph-export-contract.md）· B22F1

**Feature**: `specs/b22f1-get-graph-mermaid/` · **Date**: 2026-11-20
**契约性质**: **冻结面 · 唯一权威** —— `get_graph()` / `draw_mermaid()` / `Command` 泛型 /
`destinations` 的形状与机械判据
**上位权威**: [spec.md](../spec.md) · 本文件只把形状与判据**落细**，**不得**放宽 spec
**上游**: `langgraph 1.2.11`（锚点与实测见 [upstream-parity.md](./upstream-parity.md)）

> **机器标记**：`<!-- authority: yes -->`。下游 **B23F1** MUST 以本文件 §5 的文本口径为准。

---

## 0. 作用域

覆盖：

1. `CompiledGraph.get_graph(*, xray=False)` 的签名、返回类型与只读语义；
2. 节点表 / 边表的形状与顺序；
3. 条件边、节点声明边、join 边、终结 `END` 边的导出规则；
4. 可达性 / 去重 / metadata 的规则；
5. `Graph.draw_mermaid()` 的文本格式、安全 id、标签转义；
6. `Command` 泛型化与 `destinations` 的登记 / 推断 / 校验口径；
7. 上述面的失败信号与不变量。

**不覆盖**：`draw_mermaid_png()`（B23F1）· 子图（C26）· ~~别名~~（C25 已正式作废）·
checkpointer / store（B14F1 / v2）· trace（B18F1 / B19F1）。

---

## 1. `get_graph` 入口（**签名冻结**）

```python
def get_graph(self, *, xray: bool = False) -> Graph: ...
```

| # | 要求 |
|---|---|
| 1.1 | `xray` **仅关键字**、缺省 `False`；位置传参 ⇒ Python 自身 `TypeError` |
| 1.2 | 返回 `freegraph.contracts.graph.Graph`（**自有类型**） |
| 1.3 | `get_graph(xray=True)` 与 `get_graph(xray=False)` 在无子图时**逐项相等** |
| 1.4 | v1 对任意真值 / 假值 **不改变结果、不抛 `TypeError`**（签名兼容） |
| 1.5 | MUST NOT 增加 `config` 参数；MUST NOT 返回 `langchain_core` 类型 |
| 1.6 | MUST NOT 执行图 / 调用节点 / 调用 `invoke()` / `stream()` |
| 1.7 | MUST NOT 修改 `_spec` / `_builder_spec` / `_conditional_edges` |
| 1.8 | 每次返回**新** `Graph`（`Graph` 不可变；不得共享可变内部状态） |

---

## 2. 节点表

### 2.1 形状与顺序

```text
nodes = (
    Node(id="__start__", name="__start__"),
    Node(id=<业务节点 1>, name=<同名>, metadata=<按 §2.2>),
    ...
    Node(id=<业务节点 N>, name=<同名>, metadata=<按 §2.2>),
    Node(id="__end__", name="__end__"),
)
```

| # | 要求 |
|---|---|
| 2.1.1 | `__start__` 恒在首位；`__end__` 恒在末位 |
| 2.1.2 | 业务节点顺序 = `_spec.nodes` 的**声明顺序** |
| 2.1.3 | 业务节点 `name == id`（**C25 已正式作废**；无节点别名；`_NodeRecord` 无 `alias`） |
| 2.1.4 | **全部**业务节点都在表中（含不可达节点） |
| 2.1.5 | 不含路由通道（`branch:to:<target>`） |
| 2.1.6 | 不含 `_spec.channels` 中的非节点 key |

### 2.2 `metadata` 的填充（上游 `_draw.py:221-229` 同款）

对业务节点 `name`：

```python
meta = dict(builder_spec.node_records[name].metadata or {})
if builder_spec.node_records[name].defer:
    meta["defer"] = True
if name in interrupt_before and name in interrupt_after:
    meta["__interrupt"] = "before,after"
elif name in interrupt_before:
    meta["__interrupt"] = "before"
elif name in interrupt_after:
    meta["__interrupt"] = "after"
```

- `metadata` MUST 为**浅拷贝**（不得把用户映射原样交给 `Node`）。
- `__start__` / `__end__` 的 `metadata` = 空映射。
- `defer` 仅在 `True` 时出现；`__interrupt` 仅在命中时出现。

---

## 3. 边表

### 3.1 边的定义

每条边是 `Edge(source, target, conditional, condition)`：

| 来源 | `source` | `target` | `conditional` | `condition` |
|---|---|---|---|---|
| START 入口（`_spec.edges` 的 `"__start__"` 键） | `"__start__"` | 目标 | `False` | `None` |
| 静态单源边（`_spec.edges`） | 源节点 | 目标 | `False` | `None` |
| 静态 `END` 边（从 `_builder_spec.edges` 恢复） | 源节点 | `"__end__"` | `False` | `None` |
| join 边（`_spec.edges` 的 tuple 键） | 每个源各一条 | 目标 | `False` | `None` |
| `add_conditional_edges` | 源节点 | `targets` 每个目标 | `True` | `branch` |
| 节点声明（`destinations` / 推断） | 源节点 | 每个目标 | `True` | 标签或 `None` |
| 终结补边（§3.3） | 可达无出边节点 | `"__end__"` | `False` | `None` |

### 3.2 顺序

```text
START 入口 → 静态单源边（含 END）→ join 边 → 条件边 → 节点声明边 → 终结补边
```

- 组内目标按声明顺序 / `targets` 顺序 / 元组顺序。
- 最终边表必须**确定性**：同图同输入 ⇒ 同顺序。

### 3.3 终结补边

对每个 **可达**业务节点 `n`：

- 若已导出边中**没有** `source == n` 的边 ⇒ 补 `Edge(n, "__end__", False, None)`。
- 若 `n` 只有不可满足的 join 出边 ⇒ 视为无出边 ⇒ 补 `END`。
- **不补**上游「末步单源」条件 `END` 边（X-08）。

### 3.4 可达性

- `reachable = {"__start__"}`。
- 每条边先归一为 `_EdgeGroup(sources, target, ...)`：
  - 单源 / 条件 / 声明 = `sources` 为 1 元组；
  - join = `sources` 为元组键的**全部源**。
- 迭代至不动点：`∀ s ∈ sources: s ∈ reachable` ⇒ `target ∈ reachable`。
- **只导出可满足组**；不可达节点的出边不出现。
- `END` 是汇点；`__end__` 不再作为源（终结补边除外）。

### 3.5 去重

- 键 = `(source, target)`。
- 若重复：`conditional=True` 优先；同为普通 / 同为条件 ⇒ **先出现者**优先。
- `data` 不参与判重。
- 同一端点不得同时出现实线与虚线（上游 `add_edge` 同款）。

### 3.6 `END` 的写法

- 图内统一写 `"__end__"`（不是 `END` 常量以外的字符串）。
- `END` 只在以下位置出现：`target`、终结补边、`nodes` 的合成 `__end__`。
- 多源 join 的 `END` 目标被 B7F4 构造期拒绝（本 feature 不重复校验）。

---

## 4. `Command` 泛型 + `destinations`（T-1 / T-2 / T-3）

### 4.1 `Command[N]`

```python
N = TypeVar("N", bound=str)

@dataclass(frozen=True, slots=True, kw_only=True)
class Command(Generic[N]):
    goto: str | Send | Sequence[str | Send] | None = None
    update: Any | None = None
    resume: Any | None = None
    graph: str | None = None
    PARENT: ClassVar[Literal["__parent__"]] = "__parent__"
```

| # | 要求 |
|---|---|
| 4.1.1 | 字段名 / 顺序 / 类型 / 缺省 / 构造校验**逐字不变** |
| 4.1.2 | `Command.PARENT == "__parent__"`；不在 `__slots__` / `fields()` |
| 4.1.3 | `Command[Literal["b"]]` **可构造**（下标不抛） |
| 4.1.4 | `Command(goto=...)` 的运行期语义**不变**（B9F1 零改动） |
| 4.1.5 | `__all__` 不变；不新增顶层符号 |

### 4.2 `add_node(destinations=)`

```python
def add_node(
    self,
    node: str | Callable[..., Any],
    action: Callable[..., Any] | None = None,
    *,
    defer: bool = False,
    metadata: Mapping[str, Any] | None = None,
    destinations: dict[str, str] | tuple[str, ...] | None = None,
) -> Self: ...
```

| # | 要求 |
|---|---|
| 4.2.1 | 新关键字**仅** `destinations`；既有参数名 / 顺序 / 缺省不变 |
| 4.2.2 | 运行期接受任何**非 `str`** 的 `Sequence[str]`（含 list） |
| 4.2.3 | 运行期接受 `dict[str, str]`（键 = 目标，值 = 标签） |
| 4.2.4 | 运行期接受 `None`（= 使用返回注解推断） |
| 4.2.5 | `add_node` MUST 先判 `destinations is None`：`None` ⇒ 使用 §4.3 推断；**其余（含空序列 / 空 dict）** ⇒ 显式覆盖（不再用推断） |
| 4.2.6 | **仅影响图渲染**，MUST NOT 改变执行 / 触发 / 写入 |
| 4.2.7 | 声明目标 MUST 是已登记节点或 `END`；否则编译期 `ValueError` |
| 4.2.8 | 形态非法 ⇒ 登记期 `TypeError` |

### 4.3 类型推断（登记期）

| # | 要求 |
|---|---|
| 4.3.1 | 在 `add_node` 内对 `action` 做上游同款 guard：`isfunction(action)` / `ismethod(action)` / `ismethod(action.__call__)`；先取 `get_type_hints(action.__call__)`，再回退 `get_type_hints(action)` |
| 4.3.2 | 返回注解为 `Union` ⇒ 在其中找 `Command` 分支 |
| 4.3.3 | `get_origin(Command[...]) is Command` 且首参 origin 为 `Literal` ⇒ 取 `get_args` 值 |
| 4.3.4 | `NameError` / `TypeError` / `StopIteration` ⇒ **静默**（无声明） |
| 4.3.5 | 推断结果随 `_NodeRecord` 冻结；MUST NOT 在 `compile()` 重算 |
| 4.3.6 | 结果目标保留顺序；`END` 原样保留（导出时归一为 `__end__`） |

### 4.4 `_NodeRecord.destinations`

```python
destinations: tuple[tuple[str, str | None], ...] = ()
```

- 空元组 = 无声明（不是 `None`）。
- 归一后保序；`dict` 值 = 标签；序列 / 推断 = `None` 标签。
- 该字段是**图渲染声明**，**不**进入 `GraphSpec.edges`、**不**影响调度。

---

## 5. `draw_mermaid()`（**下游 B23F1 的唯一文本口径**）

### 5.1 入口

```python
def draw_mermaid(self) -> str: ...
```

| # | 要求 |
|---|---|
| 5.1.1 | 无参数；仅用 `self.nodes` / `self.edges` |
| 5.1.2 | 纯本地：零网络、零子进程、零环境变量、零第三方 |
| 5.1.3 | 对任何 `Graph`（含空图、`data=None`）**返回 `str`**，永不抛 |
| 5.1.4 | 确定性：同图同文本（逐字相等） |
| 5.1.5 | 输出 MUST 以 `graph TD;` 开头；**不含** YAML frontmatter ⚠️ **2026-12-16 修订（T-7 · 拆分而不删）：见 §9.1.1——frontmatter 常量块前置** |
| 5.1.6 | 输出 MUST 非空（空图 = 至少头部 + 换行） |

### 5.2 节点行

```text
\t{_safe_id(node.id)}["{label}"];
```

其中 `label` =
- **无 metadata**（或 metadata 全部不可渲染）⇒ `_escape_label(node.name)`；
- **有 metadata** ⇒ `_escape_label(node.name) + "<hr/><small><em>" + "<br/>".join(lines) + "</em></small>"`。

- `lines` = 每个 `key = value`（`key` / `value` **各自**先 `_escape_label`）；
  可渲染的值 = **标量**（`str`/`int`/`float`/`bool`）或**由标量组成的 `list` / `tuple` / `set`**
  （`set` **先排序**）⇒ 其余（映射 / 对象 / 嵌套容器）**静默跳过**（**上游同款** · `graph_mermaid.py:65-83`）。
- 顺序 = `Graph.nodes` 顺序；`lines` 内保持 `metadata` 的**插入序**。
- `_safe_id`：`[A-Za-z0-9_-]` 原样；其它 → `\` + 小写十六进制码点。
- `_escape_label`：见 §5.4。
- 普通名（`a` / `b`）字面出现 ⇒ SC-002。
- ⚠️ **多行用 `<br/>` 连接**（上游用**裸换行**）⇒ 本版**更严**（保持 §5.5.4「无裸换行」·
  **X-04**）。
- ⚠️ **2026-11-26 · 上游对齐批次 P4**：本条为 metadata 渲染的**新增**能力
  （上游 `graph_mermaid.py:183-188` 同款）；本版 `get_graph()` 写入的
  `defer` / `__interrupt` 标记与用户自定义 metadata **都会上图**。

### 5.3 边行

| 类型 | 格式 |
|---|---|
| 普通边 | `\t{src} --> {tgt};` |
| 条件边（`data` 非 `None`） | `\t{src} -. &nbsp;{escaped_data}&nbsp; .-> {tgt};` |
| 条件边（`data is None`） | `\t{src} -.-> {tgt};` |

- `src` / `tgt` = `_safe_id(source)` / `_safe_id(target)`。
- 条件边 MUST 为**虚线**；普通边 MUST 为**实线**。
- 标签文本 MUST 与节点标签同款转义（§5.4）。
- 顺序 = `Graph.edges` 顺序。

### 5.4 `_escape_label`（**顺序敏感**）

```text
1. "#" -> "#35;"
2. '"' -> "#quot;"
3. "\n" / "\r" -> "<br/>"
4. "<" -> "#lt;"
5. ">" -> "#gt;"
6. "&" -> "#amp;"
7. "|" -> "#124;"
8. "\\" -> "#92;"
9. 其它字符原样
```

> 必须先处理 `#`，否则后续生成的 `#quot;` 等实体会被二次转义。

### 5.5 合法性判据

| # | 判据 |
|---|---|
| 5.5.1 | 首行 == `graph TD;` ⚠️ **2026-12-16 修订（T-7）：见 §9.1.3——frontmatter 块起始 + `graph TD;` 存在且唯一** |
| 5.5.2 | 每条节点 / 边行以 `;` 结尾 ⚠️ **2026-12-16 修订（T-7）：见 §9.1.4——豁免行清单（frontmatter / classDef / `subgraph X` / `end`）** |
| 5.5.3 | 节点 id 只含 `[A-Za-z0-9_\\-]`（编码后） |
| 5.5.4 | 引号成对；无裸换行（换行已转 `<br/>`；metadata 多行亦用 `<br/>` 连接 · P4） |
| 5.5.5 | 条件边使用 `-.` / `.->`；普通边使用 `-->` |
| 5.5.6 | `condition is None` 的条件边无 `&nbsp;` 标签段 |
| 5.5.7 | 无 `mermaid.ink` / `http://` / `https://` 字样 |

---

## 6. 失败信号

| # | 场景 | 时机 | 信号 |
|---|---|---|---|
| 6.1 | `destinations` 非序列 / 非映射 / 元素非 `str` | `add_node` | 内置 `TypeError` |
| 6.2 | 声明目标不在节点表且非 `END` | `validate()` / `compile()` | 内置 `ValueError`（点名） |
| 6.3 | 注解无法解析 | `add_node` | **静默**（无声明） |
| 6.4 | `get_graph` 对合法编译产物 | 任意 | **不抛** |
| 6.5 | `draw_mermaid` 对任何 `Graph` | 任意 | **不抛** ⚠️ **2026-12-16 修订（T-7）：见 §9.5——收窄为「任何非病态 `Graph`」+ 新增 6.7 重名簇 `ValueError`** |
| 6.6 | 未知 `xray` 值 | 任意 | **不抛**（v1 忽略） |

---

## 7. 不变量（I-01…I-12）

| # | 不变量 | 判据 |
|---|---|---|
| I-01 | 返回类型 | `type(g).__module__ == "freegraph.contracts.graph"` 且 `type(g).__name__ == "Graph"` |
| I-02 | 节点集合 | == `{"__start__"} ∪ spec.nodes ∪ {"__end__"}` |
| I-03 | 伪节点名 | `__start__` / `__end__` 的 `id == name` |
| I-04 | 业务节点名 | `name == id`（C25 已作废；无别名） |
| I-05 | 边端点 | 所有 `source` / `target` 都在节点 id 集合 |
| I-06 | 条件标记 | 分支边 `conditional=True` 且 `condition` 非空 |
| I-07 | 去重 | 无重复 `(source,target)`；条件优先 |
| I-08 | 不可达 | 不可达节点无出边 |
| I-09 | 终结 | 可达无出边节点有 `→__end__` |
| I-10 | mermaid | 含全部 `node.name`；§5.5 全过 |
| I-11 | 只读 | 导出前后快照相等 |
| I-12 | xray | `True` / `False` 的 `nodes` / `edges` 逐项相等 |

---

## 8. 下游接口（B23F1）

B23F1 `draw_mermaid_png()` MUST：

1. 以 `graph.draw_mermaid()` 的返回值为**唯一** mermaid 输入；
2. 复用本契约 §5 的格式 / 转义（MUST NOT 另写生成器）；
3. 保留全部条件边 / 节点声明边 / join 边；
4. **MUST NOT** 访问 `mermaid.ink` 或任何外部域名；
5. 不改变本契约的文本格式（若必须改，走契约修订）。

---

## 9. 2026-12-16 增量修订（T-7 · 裁定 9）：对齐上游默认渲染

> **权威** = [spec.md](../spec.md) 增量节（裁定 9 · FR-030…FR-039 · T-7 ·
> 发起者 2026-12-16 追认）。**拆分而不删**：§5.1.5 / §5.5.1 / §5.5.2 / §6.5 原文保留，
> 以本节的「修订后口径」为准；上游母版 = `langchain-core 1.9.1
> graph_mermaid.py:131-292`（行号 2026-12-16 重核 · spec §1.1）。
> **B23F1 影响**：占位实现零影响（`draw_mermaid_png` 不解析文本 · 实测 E-24）；
> 未来真实渲染（B23F1 · B33F1 内核）消费本节 §9 新口径——frontmatter / `subgraph` /
> `classDef` 均为 mermaid 标准语法。

### 9.1 输出总体结构（修订 §5.1.5 / §5.5.1）

```text
---
config:
  flowchart:
    curve: linear
---
graph TD;
	<平铺区节点行>            ← 无 ":" 前缀的节点（M2 格式逐字保持）
	<边区：平铺边与簇块交错>   ← 顺序 = 前缀在 nodes 元组中的首现顺序
	subgraph <簇末段>
		<簇内节点行>
		<簇内边行>
		<嵌套簇（递归同款）>
	end
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

| # | 修订后口径 | 原口径（历史） |
|---|---|---|
| 9.1.1 | 输出以**固定 frontmatter 常量块**开头（硬编码文本 · 零依赖 · 上游 `:144-152` 默认形态），其后接 `graph TD;` | §5.1.5「以 `graph TD;` 开头；不含 YAML frontmatter」 |
| 9.1.2 | 输出以 **classDef 常量块**（`NodeStyles` 缺省三行 · `:289-291`）结尾；**无条件输出**（含空图） | ——（新增） |
| 9.1.3 | 合法性判据 5.5.1 修订：首两行为 frontmatter 分隔线 `---`；`graph TD;` 仍 MUST 存在且唯一 | §5.5.1「首行 == `graph TD;`」 |
| 9.1.4 | 合法性判据 5.5.2 修订（**豁免行清单**）：frontmatter 块各行 / classDef 各行 / `subgraph X` 行 / `end` 行**不以 `;` 结尾**；节点行 / 边行 `;` 判据**保持** | §5.5.2 全行 `;` |

### 9.2 簇框（新增 · FR-030）

| # | 口径 | 上游锚点 |
|---|---|---|
| 9.2.1 | 簇成员 = `Node.id` 按 `:` **前缀链分组**（最深前缀归簇；多级前缀 ⇒ 嵌套簇 · 只展开一级递归） | `:153-163` + `:254-261` |
| 9.2.2 | 簇标识 = 前缀**末段**（`prefix.rsplit(":",1)[-1]`）：`subgraph <末段>` … `end` | `:213` |
| 9.2.3 | **空簇**（簇内零边）与**孤立簇**（与父图无边相连）MUST 同样成簇（节点前缀分组派生的自然结果） | `:276-287` · E-19 / E-21 |
| 9.2.4 | 簇内节点行 = M2 格式（`["..."]` 容器 + `;`）+ first/last 形状规则（§9.3）；显示标签 = 既有 name/转义逻辑（B27F1 数据面 name = 裸名 ⇒ 与上游 `:175` 同形） | `:226-228` |
| 9.2.5 | 边行归簇：端点同簇的边入簇块；跨簇 / 跨层边（如 `sub:inner_b --> __end__`）留**平铺区**（上游边分组同款语义） | `:197-205` · E-17 |

### 9.3 first/last 形状 + `<p>` 规则（新增 · FR-034）

| # | 口径 | 上游锚点 |
|---|---|---|
| 9.3.1 | **唯一**无入边节点（first）：节点行 = `\t{id}(["{label}"]):::first;`；唯一无出边节点（last）同理 `:::last` | `:166-171` · `graph.py:462-481` |
| 9.3.2 | 检测失败（多或缺）⇒ 回落 M2 普通格式（无形状装饰、无类标记） | E-20 / E-22 |
| 9.3.3 | **first == last**（如单节点图）⇒ `:::last` 胜出（上游 `format_dict` 按序覆盖怪癖照抄） | `:168-171` |
| 9.3.4 | 裸名首尾字符均属 {`*`, `_`, `` ` ``} ⇒ 标签以 `<p>…</p>` 包裹（**转义后裸包** · 包裹标签不转义 · metadata 追加在包裹之后） | `:176-181` |
| 9.3.5 | 容器保持 `(["..."])`（**不**照抄上游裸括号 `([…])`——X-04 STRICTER · D-04 零回归） | 裁定 9 保持项 |

### 9.4 边标签折行（新增）

`data` 按空白分词 **>9 词** ⇒ 以 `&nbsp<br>&nbsp` 连接（**先分词 → 逐词 `_escape_label`
→ token 裸插**；分词基于原始文本 · 实体不被劈裂 · 上游 `:233-246` 同款语义）。

### 9.5 失败信号（修订 §6 · 拆分而不删）

| # | 场景 | 时机 | 信号 |
|---|---|---|---|
| 6.5′ | `draw_mermaid` 对任何**非病态** `Graph` | 任意 | **不抛**（§6.5 原口径保持 · 空图 / `data=None` 判词不变） |
| **6.7** | **簇末段重名**（两个及以上簇的末段冲突） | `draw_mermaid()` 输出前预扫描 | 内置 `ValueError`（消息点名重复簇名 · 上游 `:214-220` 类型同款 · 文案 freegraph 风 · 先例 B15F1） |

### 9.6 不变量增补（I-13…I-15）

| # | 不变量 | 判据 |
|---|---|---|
| I-13 | 全节点必现 | 输出文本对 `Graph.nodes` 每个 id 的 `_safe_id` 形**至少出现一次**（SC-002 扩展到簇内 / 回落形态） |
| I-14 | 确定性 | 同图多次调用逐字相等（含 frontmatter / classDef / 簇序 · SC-027） |
| I-15 | 零重造 | 簇框与外观为 `draw_mermaid` **单流程**产出；公开符号 / `__all__` / 签名字段零变化（FR-036 结构断言） |
