# freegraph

![freegraph · 飞瓜 标志](docs/assets/logo.svg)

> **freegraph（飞瓜）· 零依赖的图运行时（Graph Runtime）** —— 把会中断、要审批、需重放的多步流程，写成可靠的图程序。

![freegraph badges](docs/assets/badges.svg)

**简体中文** · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **状态**：v1.0 能力已全部交付；发行序列仍为 `0.0.x` 占位版，将于 v1.0 打包时离开该序列。

> **独立实现声明**：freegraph 为**独立实现、非 LangChain Inc. 产品**——
> 与 LangChain / LangGraph / LangSmith 无从属、授权或合作关系。
> 文中出现的相关名称仅为描述 **API 兼容目标**（同名 API 便于迁移），
> 不暗示任何 affiliation；逐符号的等价程度见仓库根 **`COMPAT.md`**（唯一权威矩阵）。

![freegraph 总览：零依赖图运行时](docs/assets/hero.svg)

三条对外承诺：

| 承诺 | 含义 |
|---|---|
| **零账号** | 无需任何账号、API key 或 license key |
| **零出站** | freegraph **自身**不主动发起任何出站连接，且**不阻断用户代码**出网 |
| **零第三方运行时依赖** | 基础安装**不装任何第三方包**——`pip install freegraph` 后 site-packages 里只有 freegraph 自己 |

## 为什么选 freegraph

- **80% 的价值在运行时**：状态归约、条件路由、并行扇出、子图、中断恢复、检查点持久化、
  时间旅行、节点级重试 / 缓存 / 超时、长期记忆 Store、async 全套——不是画图工具，
  而是可中断、可恢复、可观测的多步流程执行内核。
- **数据可导出、可被调用**：图结构可导出 mermaid 文本 / 本地真实 PNG / JSON 交换格式；
  运行时事件流与 trace 可导出到第三方平台（OTLP → Langfuse / Phoenix / OpenLIT）；
  状态历史与 trace 查询 API 留给第三方开发自己的 IDE / RPA 工具。
- **零负担**：零第三方运行时依赖、零出站、零账号；Python ≥ 3.11，标准库即可运行。

| 你在构建… | freegraph 提供 |
|---|---|
| Agent Loop | 消息状态、工具循环、人工审批、会话记忆、流式输出 |
| RPA / 自动化工具 | 可靠编排内核：重试 / 超时 / 审批 / 断点续跑 / 回放审计 |
| 可视化工作流 IDE | 图结构、实时事件流、状态历史、trace 查询钩子与 JSON 交换格式 |

## 架构一览

```
freegraph.graph         ← 唯一公开门面：StateGraph / START / END / Send / Command /
                          interrupt / RunConfig / get_stream_writer / MessagesState /
                          add_messages / get_store
freegraph.contracts     ← 契约层：数据载体 / Checkpointer / Store / Graph 数据类 / 流投影 / 错误族
freegraph.runtime       ← 执行内核：superstep 循环 · 通道 · 路由 · 重试 · 中断 · 调度
freegraph.persistence   ← 持久化：MemorySaver / SqliteSaver / AsyncSqliteSaver /
                          InMemoryStore / SqliteStore / AsyncSqliteStore
freegraph.observability ← 可观测：trace 存储与查询 · OTLP 导出 · 模型 / 工具子 span
freegraph.rendering     ← 渲染内核：本地 SVG / PNG 渲染（零依赖 · 零出站）
```

开发者只需从 `freegraph.graph` 取门面符号；需要数据类 / 持久化 / 可观测 / 渲染时再从对应子包导入。

## 19 个核心特性（图文逐个看）

> 按推荐顺序逐个介绍——**先看最吸引人的 Agent 工具循环**，再看运行时各项能力。
> 每张配图都由 freegraph 自带的本地渲染器直接绘制（SVG / PNG 同一内核 · 零出站 · 零第三方依赖）；
> 每项都配有一份可运行证明脚本（运行后生成 HTML 报告）。
> 一键全跑：`python harness/demo/features/run_all.py` → 浏览器打开 `harness/demo/features/out/INDEX.html`。

| 配图 | 特性（简介 + 文档 + 证明脚本） |
|---|---|
| ![图：Agent 工具循环（Agent Loop）](docs/assets/feature-19-agent-loop.svg) | ⭐ **Agent 工具循环（Agent Loop）**<br>项目最核心的场景：模型节点按需发出 `tool_calls`，条件边路由到工具节点执行并回填 ToolMessage，再回到模型，直到给出最终答案；全程可流式观察、可挂 checkpointer 持久化、可插入人工审批。<br>[文档](docs/features/19_agent_loop.md) · [证明脚本](harness/demo/features/19_agent_loop.py) |
| ![图：图构建与校验](docs/assets/feature-01-graph-building.svg) | **图构建与校验**<br>用与上游同名的 `StateGraph` 声明节点、静态边、条件边、多源汇合边与一行糖；构建期校验 + 非法输入显式失败，`compile()` 之前不执行任何节点。<br>[文档](docs/features/01_graph_building.md) · [证明脚本](harness/demo/features/01_graph_building.py) |
| ![图：状态与归约器](docs/assets/feature-02-state-reducers.svg) | **状态与归约器**<br>TypedDict / dataclass / 鸭子类三种 schema；`Annotated` reducer 归约与普通字段覆盖；内置 `MessagesState` + `add_messages` 按消息 id 追加 / 替换 / 删除。<br>[文档](docs/features/02_state_reducers.md) · [证明脚本](harness/demo/features/02_state_reducers.py) |
| ![图：条件路由](docs/assets/feature-03-conditional-routing.svg) | **条件路由**<br>按运行时状态动态选下一步：路由函数看到源节点本次写入（fresh 读），支持 `path_map` 三形态、返回 `END` 终止、返回序列同轮多目标并行。<br>[文档](docs/features/03_conditional_routing.md) · [证明脚本](harness/demo/features/03_conditional_routing.py) |
| ![图：流式输出](docs/assets/feature-04-streaming.svg) | **流式输出**<br>`stream()` 七种 mode（values / updates / checkpoints / tasks / debug / messages / custom）、v2 统一信封、节点内 `get_stream_writer()` 推送自定义事件、`stream_events()` 流式投影。<br>[文档](docs/features/04_streaming.md) · [证明脚本](harness/demo/features/04_streaming.py) |
| ![图：检查点与多会话](docs/assets/feature-05-checkpointing.svg) | **检查点与多会话**<br>`MemorySaver` / `SqliteSaver` 按 `thread_id` 持久化与隔离快照，支持 `get_state` / `get_state_history`、线程复制 / 删除；`SqliteSaver` 落盘可跨进程恢复；**通用 duck-typed 序列化**（`TypeCodec` + `with_registered_types`）让已登记类型（如 Pydantic 消息对象）落盘往返——**零 pydantic 依赖 · 受控反序列化（只查登记表 · 绝不按路径 import）**。<br>[文档](docs/features/05_checkpointing.md) · [证明脚本](harness/demo/features/05_checkpointing.py) |
| ![图：时间旅行](docs/assets/feature-06-time-travel.svg) | **时间旅行**<br>任意历史快照可重放；`update_state` 改写状态并分叉新时间线而不污染原历史；`bulk_update_state` 支持按 superstep 顺序链批量改写。<br>[文档](docs/features/06_time_travel.md) · [证明脚本](harness/demo/features/06_time_travel.py) |
| ![图：人机协同（中断 / 恢复）](docs/assets/feature-07-hitl.svg) | **人机协同（中断 / 恢复）**<br>节点内 `interrupt(payload)` 挂起并落盘，外部用 `Command(resume=value)` 恢复；支持 `interrupt_before` / `interrupt_after` 静态断点与并行多中断按 id 定向恢复（resume map）。<br>[文档](docs/features/07_hitl.md) · [证明脚本](harness/demo/features/07_hitl.py) |
| ![图：Command 原语](docs/assets/feature-08-command.svg) | **Command 原语**<br>节点返回 `Command(update=..., goto=...)` 一次完成状态更新与动态路由；支持返回命令列表（多目标并行）与 `Command(resume=...)` 恢复。<br>[文档](docs/features/08_command.md) · [证明脚本](harness/demo/features/08_command.py) |
| ![图：Send 动态扇出](docs/assets/feature-09-fanout.svg) | **Send 动态扇出**<br>运行期决定并行分支数：返回 `Send` / `list[Send]` 做 map-reduce，结果经 reducer 汇总；fan-out 任务的 5 键描述符可从 trace + tasks 流重建。<br>[文档](docs/features/09_fanout.md) · [证明脚本](harness/demo/features/09_fanout.py) |
| ![图：子图与跨层](docs/assets/feature-10-subgraphs.svg) | **子图与跨层**<br>把编译好的子图当父图节点复用，共享同名状态；`get_graph(xray=True)` 展开子图；子图内 `interrupt` 冒泡到父层，`Command.PARENT` 把控制流交回父图。<br>[文档](docs/features/10_subgraphs.md) · [证明脚本](harness/demo/features/10_subgraphs.py) |
| ![图：defer 全局收尾](docs/assets/feature-11-defer.svg) | **defer 全局收尾**<br>`add_node(..., defer=True)` 的节点等全图静默后只执行一次，适合汇总 / 清理 / 通知类收尾；与 Send 扇出、并行分支协同。<br>[文档](docs/features/11_defer.md) · [证明脚本](harness/demo/features/11_defer.py) |
| ![图：节点策略](docs/assets/feature-12-node-policies.svg) | **节点策略**<br>`add_node` 六关键字：`retry_policy` 重试、`cache_policy` 缓存、`error_handler` 失败接管、`timeout` 超时、`input_schema` 输入收窄、`trace_policy` 记录裁剪。<br>[文档](docs/features/12_node_policies.md) · [证明脚本](harness/demo/features/12_node_policies.py) |
| ![图：Runtime 注入与上下文](docs/assets/feature-13-runtime-context.svg) | **Runtime 注入与上下文**<br>节点声明 `runtime: Runtime` 即获注入：读到本次调用的 `context`（`context_schema` 鸭子 coerce）、`execution_info`、`store` 与 `stream_writer`；另有 `get_store()` / `get_stream_writer()` 上下文访问器。<br>[文档](docs/features/13_runtime_context.md) · [证明脚本](harness/demo/features/13_runtime_context.py) |
| ![图：Store 长期记忆](docs/assets/feature-14-store.svg) | **Store 长期记忆**<br>命名空间键值长期记忆：`InMemoryStore` / `SqliteStore` 支持搜索、批量 ops、TTL；`compile(store=...)` 注入后节点经 `runtime.store` / `get_store()` 使用。<br>[文档](docs/features/14_store.md) · [证明脚本](harness/demo/features/14_store.py) |
| ![图：async 全套](docs/assets/feature-15-async.svg) | **async 全套**<br>native-asyncio 执行内核：`ainvoke` / `astream` / `astream_events`、异步状态四法、async fan-out、超时计时强制与心跳、`AsyncSqliteSaver` / `AsyncSqliteStore`。<br>[文档](docs/features/15_async.md) · [证明脚本](harness/demo/features/15_async.py) |
| ![图：可观测性](docs/assets/feature-16-observability.svg) | **可观测性**<br>本地 trace / span 存储与 `TraceQuery` 查询；`invoke_model` / `invoke_tool` 生成 OTel GenAI semconv 子 span；`OtlpExporter` 导出到 Langfuse / Phoenix / OpenLIT。<br>[文档](docs/features/16_observability.md) · [证明脚本](harness/demo/features/16_observability.py) |
| ![图：图可视化](docs/assets/feature-17-visualization.svg) | **图可视化**<br>`get_graph().draw_mermaid()` 纯文本零出站；`draw_mermaid_png()` 本地真实渲染（零依赖）；`xray` 展开子图；节点 metadata / defer / 静态断点标记上图。<br>[文档](docs/features/17_visualization.md) · [证明脚本](harness/demo/features/17_visualization.py) |
| ![图：图描述 JSON 交换格式](docs/assets/feature-18-json-exchange.svg) | **图描述 JSON 交换格式**<br>把图结构导出为编辑器友好的可编辑 JSON（节点 / 边 / 条件边标签 / metadata），并可从 JSON 反向构建回 `StateGraph`——给 IDE / RPA 工具的交换协议。<br>[文档](docs/features/18_json_exchange.md) · [证明脚本](harness/demo/features/18_json_exchange.py) |

## 快速上手

```bash
# 基础安装（零第三方运行时依赖）
pip install freegraph

# 可选：OTLP gRPC 导出（唯一具名 extra）
pip install "freegraph[otlp]"
```

最小图：

```python
from typing import TypedDict
from freegraph.graph import END, START, StateGraph

class State(TypedDict):
    value: int

def add_one(state: State) -> dict:
    return {"value": state.get("value", 0) + 1}

graph = StateGraph(State)
graph.add_node("add_one", add_one)
graph.add_edge(START, "add_one")
graph.add_edge("add_one", END)
print(graph.compile().invoke({"value": 0}))   # {'value': 1}
```

完整入门（状态 / 条件路由 / 中断恢复 / 时间旅行 / 流式 / 可视化 / trace / async）见
**[`docs/QuickStart.md`](docs/QuickStart.md)**。

## 开发者文档

| 文档 | 内容 |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | 项目总览：定位 / 三条承诺 / 分层架构 / 特性全景 / 三大场景 / 边界 |
| [`docs/QuickStart.md`](docs/QuickStart.md) | 快速上手：安装 → 最小图 → 状态 / 路由 / 持久化 / 时间旅行 / 流式 / async |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Agent Loop 开发指南 |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | 可视化 RPA 工具开发指南 |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | 可视化工作流 IDE 开发指南 |
| [`docs/features/`](docs/README.md) | 19 篇特性文档（与证明脚本、`COMPAT.md` 特性表一一对应） |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | 文档化 JSON schema：图描述交换格式 / 事件流 / 状态历史 / trace 查询 |

文档为纯 Markdown，面向人类与 AI 编程助手（Claude Code / Codex / OpenCode / Cline 等）直接阅读；
入口索引见 [`docs/README.md`](docs/README.md)。

**设计与原理全部公开**：仓库还包含立项书、调研报告、项目宪法与全部规格说明（`specs/`），
以及 `harness/demo/` 的验收脚本与 `harness/demo/features/` 的 19 个特性证明脚本。
**发行包本身是干净的**：PyPI 上的 freegraph 只含 `src/freegraph/` 下的包代码与必要元数据
（README / LICENSE / pyproject.toml）——仓库里的报告、提示词、文档与验收脚本不会被 `import` 引入；
发布流水线有纯度门禁对此做断言。

## 可观测属性

> 属性命名对齐 OpenTelemetry GenAI semconv（Apache-2.0）；默认只写下列**最小集**，
> 内容类属性（`gen_ai.input.messages` 等）默认不采集。

| span 层级 | 写入的属性 | 说明 |
|---|---|---|
| 节点级 | **空映射** | 节点身份由 `name` / `node` 字段表达 |
| 模型级 | `gen_ai.operation.name`（恒 `chat`）· `gen_ai.request.model`（可读时） | 模型名来源：对象 `model_name` → `model`；读不到则省略 |
| 工具级 | `gen_ai.operation.name`（`execute_tool`）· `gen_ai.tool.name`（空串也写）· `gen_ai.tool.call.id`（调用方显式提供且非空时） | 名称格式：`execute_tool <tool.name>` |
| 通用 | `error.type`（仅模型 / 工具失败时写；值为 `type(exc).__name__` / `_OTHER`） | 节点 span 即使失败也不写 `error.type` |

> 模型 span 名称：`chat <model>`（可读模型名时）或 `chat`；节点 span 名称 = 节点内部名。
> 不写已弃用的 `gen_ai.system`；provider 标识如未来写入只使用 `gen_ai.provider.name`。

## OTLP 导出（可选 `[otlp]`）

安装：`pip install "freegraph[otlp]"`。把 freegraph 自有的 `Span` 以**标准 OTLP** 导出到用户**显式提供**的端点 / 导出器；
默认关闭、无默认端点、不读环境变量、导出失败不阻断图执行。

```python
from freegraph.observability import OtlpExporter

# 端点模式（gRPC；本地明文示例）
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# 导出器模式（例如用户自装官方 HTTP exporter）
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` 只接受 `host:port`（不带 URL scheme）；`insecure=False` 默认 TLS。
- `headers` / `timeout` 仅端点模式；`exporter=` 模式由用户对象自行负责 TLS / 认证。
- `[otlp]` 只含官方 gRPC 协议实现 + OTel SDK；**不含** `certifi` / HTTP exporter 元包。
- 三个后端示例：[`harness/examples/`](harness/examples/)（OpenLIT / Langfuse / Phoenix）。

**能力分工 / 重叠说明**：freegraph 负责**本地运行时诊断**（图视图、状态快照、
checkpoint / 时间旅行、交互式调试）；OpenLIT / Langfuse / Phoenix 负责**外部 trace
浏览 / 分析 / 评测 / Prompt 管理**——重叠是**分层互补**，不是替代关系。
**三示例并列、无默认推荐**。

**已知失效风险**：OpenLIT 旧路径 `openlit.io/docs` 404，现行文档为
`https://docs.openlit.io/latest/overview`（as-of 2026-11-24）；OTel 后端 API / 版本变更
可能使示例失效；HTTP exporter 是**用户侧依赖**（其闭包含 `certifi`（MPL-2.0），不进
freegraph 的 `[otlp]`）；Phoenix 为 Elastic-2.0 ⇒ **只连不嵌**。

## 运行期语义与已知边界

- **`invoke()` 返回值**：键集 == 有值 key 集（无值 key 省略 · 与上游 LangGraph 同款），
  **可安全回喂**作下一次 `invoke()` 输入；归约型 key 的类型空值（`[]` / `0`）原样保留。
- **checkpointer 的行为已由 `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` 落地**：按 `thread_id`
  持久化 / 隔离 / 恢复；配合 `get_state` / `get_state_history` / `update_state` 支持回放、改写与分叉
  ——时间旅行已交付。
- **`SqliteSaver` 序列化边界**：默认纯 JSON（零第三方依赖 · 不可序列化对象 `TypeError` + 零写入）；
  **通用 duck-typed 序列化**（`TypeCodec` + `with_registered_types` · 2026-12-20 增量）让**显式登记**的
  类型（如 Pydantic v2 消息对象）落盘往返——已登记类型经 `{"__type_codec__": …}` 判别包装编码、读回
  按登记 `type_id` 重建；**读侧需登记同一 `type_id`**（否则显式 `ValueError`）、**未登记对象仍 `TypeError`
  + 零写入**、反序列化**只查实例登记表（绝不按 JSON 路径 import / eval）**；与 `with_allowlist` 并行正交、
  `MemorySaver`（deepcopy）不受影响。详见 `COMPAT.md` `SqliteSaver` 机读行与 `specs/b15f1-*` 增量节。
- **Store 已交付**：`compile(store=...)` + `InMemoryStore` / `SqliteStore` / `AsyncSqliteStore`，
  节点内经 `Runtime.store` 或 `get_store()` 使用。
- **流式**：`stream()` 支持 7 种 mode；`version="v2"` 统一信封
  `{type, ns, data, ...}`（values 档另有 `interrupts`），全部档带 `run_id` / `thread_id`；
  `subgraphs=True` 产出 `(ns, event)`；`stream_events()` 返回 `GraphRunStream`（v3 投影）；
  **`stream()` 的 checkpoint 写入仅在 `stream_mode` 含 `"checkpoints"` 时发生**（正式持久化请用
  `invoke` / `ainvoke`）。
- **async 全套**：`ainvoke` / `astream` / `astream_events` / 异步状态四法 / 异步 saver 与 store；
  超时计时强制（`NodeTimeoutError`）与心跳仅 async 路径支持（同步图会显式拒绝）。
- **可视化**：`draw_mermaid()` 文本与 `draw_mermaid_png()` 本地真实渲染均零出站；
  `get_graph(xray=True)` 展开子图；交互式 IDE 前端本体不做（只留数据面与钩子）。

## 能力 → freegraph 处置

> **freegraph 是且永远是免费开源项目（MIT）· 零第三方运行时依赖 · 没有任何付费档、没有商业化或收费计划。**
> 下表「LangGraph Platform」列指**第三方商业产品**的能力（其服务通常须绑定云端／账号），仅作能力对照参考、**与 freegraph 无关**；最右列才是 freegraph 的本地处置（全部免费）。表体复刻立项书 §3.2 定稿（as-of **2026-11-01**），随范围变更更新。

| 能力 | LangGraph Platform | freegraph v1 |
|---|---|---|
| Tracing / Monitoring / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ 不做（评测平台范畴） |
| 本地图结构可视化（mermaid） | ✅ | ✅ 做（零出站；内置 SVG/PNG 渲染内核，`draw_mermaid_png` 本地真实渲染） |
| 本地 trace 记录 / thread / trajectory | ✅ | ✅ 做（本地存储） |
| 状态快照 + checkpoint 历史 + time-travel | ✅ | ✅ 做 |
| 交互式图运行时 IDE（node/edge 可交互图视图 + 运行时事件流联动） | ✅ | ❌ 不做：交互式 IDE 前端本体不做（只留可调用接口 / 事件流 / 文档化 schema） |
| 本地图运行时诊断**能力层**（mermaid 图视图 + trace 查询 + 回放 API，不含任何前端 UI 代码） | ✅ | ✅ 做（v1 三件套，能力层优先） |
| Deployment 托管与扩缩 / Engine / Insights / Tuned Evaluators / Bulk export | ✅ | ❌ 永不做 |
| Fleet / Sandboxes / LLM Gateway（免费但必出站） | ✅ | ❌ 永不做 |

## 依赖面

**基础安装零依赖**——`pip install freegraph` 的 `dependencies` 为空；最低 Python **3.11**。
发行元数据里**唯一**的可选依赖是 `[otlp]`（OTLP gRPC 导出，默认不装）：

```bash
pip install freegraph          # site-packages 里只有 freegraph 自己
pip install "freegraph[otlp]"  # 可选：OTLP gRPC 导出
```

> 另有四个可选 extra（结构化状态 schema / checkpoint 序列化 / 可观测内核 / PNG 渲染）已在仓库内
> 完成许可证预验证，将在 v2.0 评估是否需要进入发行元数据；**它们都不是内核的必要条件**。

## 开发与验收

> **合入前 CI 必须全绿**——多平台矩阵覆盖全量测试套件与 10 条质量门禁（脚本在
> `harness/scripts/gates/`）。

```bash
uv venv --python 3.11
uv pip install --python .venv --group dev
uv pip install --python .venv -e .
uv run --no-project --python .venv python -m pytest tests/ -ra
uv run --no-project --python .venv python harness/scripts/gates/gate_G21_dependencies.py

# 特性证明脚本（19 个特性 · 逐个生成 HTML 报告）
python harness/demo/features/run_all.py
# 根部验收脚本（图内核 / Agent Loop / 可视化 / 诊断）
python harness/demo/acceptance.py
```

- 特性证明脚本清单与 HTML 报告说明：[`harness/demo/README.md`](harness/demo/README.md)；
- 人工验收记录与证据：`harness/verification/`。

## API 兼容矩阵

> **唯一权威**的逐符号 / 逐项兼容矩阵位于仓库根
> [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md)。
> README **只保留**本指针与「能力 → freegraph 处置」表，**不维护第二份完整矩阵**。
>
> **兼容意图为互操作，不构成 affiliation** —— freegraph 与 LangChain / LangGraph / LangSmith
> **无从属、授权或合作关系**，亦未使用其商标、logo、品牌色或官方文案。
>
> `COMPAT.md` 另含：**特性表**（开发者能力 ↔ 证明脚本 ↔ 开发者文档 · 19 行一一对应）、
> v1 完结状态与交付总账、Q3 覆盖表、下游承接行、证据与来源、维护规则。

## English

- **Independent implementation**: FreeGraph is an independent implementation and is **not a LangChain Inc. product**; it is not affiliated with, authorized by, or partnered with LangChain, LangGraph, or LangSmith.
- **Three promises**: zero account (including zero license key), zero egress from FreeGraph itself, and zero third-party runtime dependencies for the base install.
- **Install**: `pip install freegraph` installs no third-party runtime dependency; `pip install "freegraph[otlp]"` optionally adds the OTLP gRPC exporter.
- **Capabilities**: the v1 runtime covers the Graph API (StateGraph / conditional edges / Send fan-out / Command / subgraphs / defer / node policies / Store / async), state snapshots / checkpoint history / time travel, human-in-the-loop interrupts, local trace query, offline graph visualization (mermaid + real local PNG), and OTLP export. The interactive Studio IDE front end is out of scope; developer docs, runnable feature demos and documented JSON schemas (including an example-level graph exchange format) are in `docs/`.
- **Developer docs**: start at [`docs/OverView.md`](docs/OverView.md) and [`docs/QuickStart.md`](docs/QuickStart.md).
- **Per-symbol compatibility**: see [`COMPAT.md`](COMPAT.md) for the authoritative behavior-equivalence matrix.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
