# harness/demo —— 验收脚本集

本目录是 freegraph 的**验收靶场**，含两类脚本 + 一个特性证明脚本子目录：

| 脚本 | 性质 | 依赖 | 改它需要谁批准 |
|---|---|---|---|
| `target.py` | **只读基准**（LangGraph Quickstart 的机械替换版） | 自带 `langchain.*` | 不可改（宪法原则 III：只换包名、不改脚本） |
| 其余 5 个根脚本 | **可演进的验收脚本** | **只 import `freegraph` + 标准库**（`acceptance.py` 例外：会调起 target fake 旁路） | 随内核演进，每次 v1 交付前必须全绿 |
| `features/`（B34F1） | **特性证明脚本**——与 `COMPAT.md` 的「特性表」**一一对应**（19 个特性 / 19 个脚本） | `freegraph` + 标准库 + 本地 `_featurekit.py`；运行后在 `features/out/` 生成 HTML 报告 | 随特性表同步演进（新增特性必须同步加脚本与文档） |

## 特性证明脚本（`features/` · B34F1）

`COMPAT.md` 的 `## 特性表` 列出 19 个开发者可见特性，每个特性对应 `features/` 下一个
**证明脚本**（`NN_<slug>.py`）和 `docs/features/` 下一份开发者文档。脚本运行后：

- 控制台打印断言结果与数据表（退出码 `0` = PASS · `1` = 断言失败 · `2` = 环境未就绪）；
- 在 `features/out/<NN-slug>.html` 生成自包含 HTML 报告（含证明点清单、数据表、mermaid /
  PNG 等可视化），供人眼验收。

```bash
python harness/demo/features/run_all.py          # 顺序跑全部 19 个并生成 out/INDEX.html
python harness/demo/features/run_all.py --list   # 只看清单
python harness/demo/features/01_graph_building.py  # 单跑一个（人工验收推荐逐个运行）
```

| # | 脚本 | 特性 |
|---|---|---|
| 1 | `features/01_graph_building.py` | 图构建与校验 |
| 2 | `features/02_state_reducers.py` | 状态与归约器 |
| 3 | `features/03_conditional_routing.py` | 条件路由 |
| 4 | `features/04_streaming.py` | 流式输出 |
| 5 | `features/05_checkpointing.py` | 检查点与多会话 |
| 6 | `features/06_time_travel.py` | 时间旅行 |
| 7 | `features/07_hitl.py` | 人机协同（中断 / 恢复） |
| 8 | `features/08_command.py` | Command 原语 |
| 9 | `features/09_fanout.py` | Send 动态扇出 |
| 10 | `features/10_subgraphs.py` | 子图与跨层 |
| 11 | `features/11_defer.py` | defer 全局收尾 |
| 12 | `features/12_node_policies.py` | 节点策略 |
| 13 | `features/13_runtime_context.py` | Runtime 注入与上下文 |
| 14 | `features/14_store.py` | Store 长期记忆 |
| 15 | `features/15_async.py` | async 全套 |
| 16 | `features/16_observability.py` | 可观测性 |
| 17 | `features/17_visualization.py` | 图可视化 |
| 18 | `features/18_json_exchange.py` | 图描述 JSON 交换格式 |
| 19 | `features/19_agent_loop.py` | Agent 工具循环 |

> `features/_featurekit.py` 是这 19 个脚本共用的报告收集器（标准库 only，输出控制台 +
> HTML）。与根部五件验收脚本的「刻意内联单文件」惯例不同：特性证明脚本以**可读性 /
> 一致性**优先，共用本地工具包，仍不引入任何第三方包。`features/out/` 是运行产物，不入库。

## 为什么要拆成「前置 + 后置」

`target.py` 验证的是**生态兼容性**——freegraph 能不能和 LangChain 的模型 / 工具对象
一起跑。它自带 `langchain.*` 导入，因此**无法回答**「内核的图能力本身站不站得住」。

所以另立一组**零第三方依赖**的脚本，只用 `freegraph` 与 Python 标准库：

* 顺带**直接验证**「零第三方运行时依赖」这条对外承诺（立项书 §5.5 / S1）——不必只靠
  「依赖树扫描」这种间接证据；
* 证明内核的图语义**独立成立**，不是因为「蹭了 LangChain 才跑得起来」。

## 脚本清单

| 脚本 | 验证什么 | 覆盖契约 | 对应 feature |
|---|---|---|---|
| `graph_core.py` | **图运行时内核**（前置用例） | C1–C24（**C20 = `Store` 契约已冻结、v1 不实现**——B17 已砍；C25 已正式作废） | B4F1–B13F1、M1+M2 |
| `agent_loop.py` | **Agent 工具循环**——`target.py` 的零依赖等价物 | C4·C7·C8·C11·C16·C17 | B7F3·B8F1·B8F2·B9F1·B10F1 |
| `visualization.py` | **图导出与可视化**（mermaid / PNG / 流式） | C12–C15·C26 | B8F2·B22F1·B23F1 |
| `diagnostics.py` | **可诊断性验收**（trace / checkpoint / 时间旅行） | C23 / C27 等 | B25F1（M3 形态已锁定） |
| `acceptance.py` | **人工验收编排器**（自身也 import 并执行 freegraph）：前置自检 + 最小图可执行 + **零出站断言** + 串跑四组 + target fake **旁路**（不计入四组）+ 生成《人工验收记录》 | —— | B25F1 |

执行顺序（**内核在前、兼容在后**）：

```
acceptance(自检+零出站) → graph_core → agent_loop → visualization → diagnostics → target(fake · 旁路)
```

## 怎么跑

```bash
python harness/demo/acceptance.py                      # 全部（推荐入口）
python harness/demo/graph_core.py                      # 单组
python harness/demo/acceptance.py --suite core,viz,diagnostics  # 只跑指定组
python harness/demo/acceptance.py --suite target               # 只跑 target fake 旁路
python harness/demo/acceptance.py --record harness/verification/freegraph/manual-verification.md
```

**退出码约定**（CI 好用）：

| 码 | 含义 |
|---|---|
| `0` | PASS |
| `1` | **断言失败**——有契约没兑现 |
| `2` | **环境未就绪**——`freegraph` 还没实现 / 没装 |

> `2` 与 `1` 必须分开：内核还没开工时 CI 应该显示「环境未就绪」而不是「验收失败」。

## 硬断言 vs 软断言

脚本里的检查分两类，输出用不同标记：

* **✔ 硬断言** —— **章程已锁定形态**的检查，失败即判 FAIL。
  依据：§4.3 的 18 项 API 元素、C9 的 `START`/`END` 取值、C10 的 `compile()` 与
  `checkpointer=`/`store=` 关键字、C11 的 `invoke(input, config)` 与完整状态、
  C12 的 7 种 `stream_mode` 名、C13/C14/C15 的 `get_graph`/`draw_mermaid`/`draw_mermaid_png`、
  C16 的 `Command(goto=, update=, resume=)`、C17 的 `__interrupt__`、C18 的 `Send`、
  C22 的 `RunConfig` 九字段、C7 的 list/dict 两种 `path_map`。
* **◌ 软断言** —— **语义由章程规定、但调用形态尚未拍板**的检查，**不判失败**，
  只标注「待锁定」。当前零处（C25 节点别名已于 2026-11-20 正式作废；
  `add_node(..., alias=...)` 现抛 `TypeError`）。

* **◌ 依赖未交付 feature 的软断言**（**B7F3 起** · **2026-11-16**）—— 这类检查的
  **形态已经锁定**，只是**所依赖的能力尚未交付**⇒ ⇒ **不判失败**，但**每条都具名
  承接方**⇒ ⇒ **不是**「本 feature 未验证」的托词。

  | 检查 | 未交付的能力 | 承接方 |
  |---|---|---|
  | A5 条件边与 fresh 读（C7 / C8） | **条件边路由求值** | **B8F1** |
  | A6 的 C16 段（`Command(update=)` 经条件边到达） | **条件边路由求值** | **B8F1** |
  | agent_loop 的 B1 / B2 / B3（工具循环 · tool_call 形状 · 审批插入） | **条件边路由求值** | **B8F1** |

  > ⚠️ **B7F3（2026-11-16）**：这批软断言**按 T011 的首次执行实测红点**登记
  > ⇒ ⇒ **MUST NOT** 顺手降级与本 feature 无关的红点（实测暴露的 **2** 条**陈旧断言**
  > ⇒ ⇒ **事实订正**，**不是**降级：`graph_core.py` 的 `not hasattr(cfg, "configurable")`
  > ⇒ 改为 `cfg.configurable == {}`；`RunConfig.tags` 的期望 `['t1']` ⇒ 改为 `('t1',)`）。

* ✅ **B7F2 已交付 `compile()`（2026-11-16）**：A3 组（`compile()` 无参可调用 /
  `checkpointer=`/`store=` 关键字）现在**真跑通过**。

* ✅ **B7F3 已交付 `invoke()`（2026-11-16）**：`invoke()` 已接线 ⇒ 就绪探针
  （`_invoke_ready()` · 键在 `NotImplementedError` 上）**自动切换** ⇒ ⇒ `graph_core.py`
  与 `agent_loop.py` 现在**跑完全部用例组**并以**退出码 0** 结束（**不是** 2）。
  ⚠️ 仍为软断言的**4 组**（条件边路由 / `stream()` / 工具循环 / 恢复载体）见上表
  ⇒ ⇒ `visualization.py` 的 V1–V6 现在**全部真跑**
  （`get_graph` / `draw_mermaid` 已由 **B22F1**、`draw_mermaid_png` 已由 **B23F1**、
  `stream` 已由 **B8F2** 交付）。

* ✅ **B14F1 已交付 `MemorySaver`（2026-11-22）——C17 恢复段已升级为硬断言**：
  `graph_core.py` 的 `case_interrupt_resume` 已挂真实 `MemorySaver`，两次 `invoke`
  使用同一 `RunConfig(thread_id=...)`，并把原 `soft(...)` 改为 `check(...)`。
  **恢复路径 MUST NOT 有「不挂 checkpointer 也能恢复」的内存态旁路**；未挂
  checkpointer 时调用恢复 MUST 抛明确异常。

## 断言框架是刻意内联的

每个脚本都自带一份约 40 行的断言框架（`check` / `soft` / `eq` / `section` / `finish`），
**故意不抽公共模块**——这样每个脚本都能**单文件独立运行**，且
「只 import `freegraph` 和标准库」这条约束是**字面成立**的（可被静态扫描直接证明）。

## 可诊断性脚本（M3 · 已由 B25F1 交付）

**trace / checkpointer / time-travel** 的验收脚本 `diagnostics.py` 已交付，
并纳入 `acceptance.py` 编排（缺失判失败，不得跳过）。其 API 形态锁定记录：

| 待锁定的形态 | 依据 |
|---|---|
| `compile(tracer=...)` 注入 `TraceSink` | **已锁定（B19F1）**：见 `specs/b19f1-tracesink-current-span/spec.md` §「注入点形态裁定」 |
| 本地 trace 存储目录的参数名 | **已锁定（B20F1）**：`FileTraceStore(directory=...)`，见 `specs/b20f1-local-trace-jsonl/spec.md` §「形态锁定裁定」 |
| 本地 trace 查询 API 与 SQLite 后端 | **已锁定（B20F2）**：`query(TraceQuery \| None) -> list[dict]`（JSONL / SQLite 同一签名）+ `SqliteTraceStore(database=...)`；表结构 / 文件格式是内部实现细节，Studio 只走 `query()` |
| `MemorySaver` 的模块路径 | **已锁定（B14F1）**：`freegraph.persistence.MemorySaver`（`InMemorySaver` 同一对象别名） |
| `update_state(...)` 的签名 | **已锁定（B16F1）**：`(config, values, as_node=None) -> RunConfig`；见 `specs/b16f1-update-state-time-travel/spec.md` 裁定 1 |
| OTLP 导出的注入形态 | **已锁定（B21F1）**：`compile(tracer=OtlpExporter(...))`（`endpoint=` gRPC 或 `exporter=` 官方 `SpanExporter`）；默认关闭、无默认端点；示例见 `harness/examples/B21F1/` |

**原则**：*验收脚本与它所验收的能力的 API 形态一起定*——
章程已锁形态的（M1/M2）现在就写；章程未锁形态的（M3）**随定义它的 feature 一起写**，
否则就是在赌接口长什么样，赌错了要重写一千行。

`diagnostics.py` 已按上述锁定形态落地（B25F1），只 import `freegraph` + 标准库；
覆盖 trace（JSONL / SQLite + `query()` 过滤）/ checkpoint（`MemorySaver` / `SqliteSaver` +
历史）/ 时间旅行（重放 / 分叉 / 中断组合）。

## 与 target.py 的关系

`agent_loop.py` 是 `target.py` 的**零依赖镜像**：两条路径跑的是同一个
tool-calling 循环，**应当给出逐字段一致的最终状态**（`messages` 长度、
`llm_calls` 计数、工具结果）。两者不一致 = 有 bug。

`target.py` 的双跑（CI fake 注入 / 人工真实模型）由立项书 §9.2 驱动：
`acceptance.py` 以**旁路步骤**运行 `harness/verification/B25F1/fake_round.py`
（结果记录但**不计入四组 verdict**）；A1 的正式判定由
`harness/verification/B25F1/acceptance.py` 承担。真实模型轮由
`harness/verification/B25F1/real_round.py` 人工执行。
