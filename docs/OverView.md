# freegraph 总览（OverView）

> 面向开发者与 AI 编程助手的项目总览。读完本文应能回答：freegraph 是什么、
> 能做什么、怎么分层、从哪里开始、不做什么。项目中文名「**飞瓜**」（与 freegraph 谐音）。

![freegraph · 飞瓜 标志](assets/logo.svg)

## 1. 一句话定位

**freegraph 是一个零第三方运行时依赖的图运行时（graph runtime）**——用
`StateGraph` 把会中断、会分支、要审批、要重放的多步流程写成可执行、可持久化、
可流式观察、可时间旅行、可导出的程序。API 与上游 LangGraph 同名同签名（逐符号
兼容性见 [`COMPAT.md`](../COMPAT.md)），便于迁移与互操作。

三条对外承诺：

| 承诺 | 含义 |
|---|---|
| **零账号** | 无需账号、API key 或 license key |
| **零出站** | freegraph **自身**不主动发起任何出站连接，且不阻断用户代码出网 |
| **零第三方运行时依赖** | `pip install freegraph` 后 site-packages 里只有 freegraph 自己（唯一可选 extra：`[otlp]`） |

**独立实现声明**：freegraph 为独立实现、非 LangChain Inc. 产品；与 LangChain /
LangGraph / LangSmith 无从属、授权或合作关系。文中提及上游名称仅为描述 API
兼容目标，不构成 affiliation。

## 2. 价值 80% 在运行时

图框架的品类是「可中断、可恢复、可观测的多步流程运行时」（durable execution /
orchestration），不是画图工具：

- **状态**：显式 schema（TypedDict / dataclass / 鸭子类）+ `Annotated` reducer；
- **控制流**：条件边、并行、`Send` 动态扇出、`Command`、子图、`defer` 收尾；
- **持久化**：checkpoint（内存 / SQLite）+ 多会话隔离 + 长期记忆 Store；
- **人机协同**：`interrupt()` 暂停、`Command(resume=)` 恢复（指定 id / resume map）；
- **时间旅行**：历史快照、回放、`update_state` 改写与分叉；
- **可靠性**：重试 / 缓存 / 错误钩子 / 超时 / 输入收窄 / trace 策略；
- **异步**：native-asyncio 全套镜像（`ainvoke` / `astream` / 异步状态四法）；
- **可观测**：本地 trace / span 存储与查询 + OTLP 导出到第三方平台。

## 3. 可视化只做三件事

按 v1 圆满定义（2026-11-26），freegraph **不做**交互式 IDE 前端本体，只交付数据面与钩子：

1. **图结构可导出**：`get_graph().draw_mermaid()`（纯文本、零出站）与
   `get_graph().draw_mermaid_png()`（纯本地真实渲染、零依赖、零出站）；
2. **运行时事件流可导出到第三方**：`stream()` 7 mode + `stream_events()` v3 投影 +
   trace / span + `OtlpExporter`（Langfuse / Phoenix / OpenLIT）；
3. **可被第三方进程调用**：`get_state_history` / `update_state` / `interrupt` 恢复 /
   trace 查询 / JSON schema + 示例级图描述交换格式——足够第三方开发自己的 IDE / RPA 工具。

**数据可导出、可被调用 = 圆满。**

## 4. 分层架构

```
freegraph.graph         ← 唯一公开门面：StateGraph / START / END / Send / Command /
                          interrupt / RunConfig / get_stream_writer / MessagesState /
                          add_messages / get_store（11 符号）
freegraph.contracts     ← 契约层：类型与协议（52 符号：数据载体 / Checkpointer /
                          Store / Graph 数据类 / Stream 投影 / 错误族）
freegraph.runtime       ← L2 执行内核：superstep 循环 / 通道 / 路由 / 重试 / 中断 /
                          ns / schema 解析（内部）
freegraph.persistence   ← L4 持久化：MemorySaver / SqliteSaver / AsyncSqliteSaver /
                          InMemoryStore / SqliteStore / AsyncSqliteStore
freegraph.observability ← L5 可观测：FileTraceStore / SqliteTraceStore / OtlpExporter /
                          SpanProducer / invoke_model / invoke_tool / current_span
freegraph.rendering     ← 图渲染内核：render_svg / render_png / RenderOptions（纯本地）
```

各层内部模块是私有实现细节；**开发者只需从 `freegraph.graph` 取门面符号**，需要
数据类 / 协议 / 持久化 / 可观测 / 渲染时再从对应子包导入。

## 5. 特性全景（19 项，每项有可运行证明脚本）

| # | 特性 | 你能做什么 | 证明脚本（`harness/demo/features/`） | 文档 |
|---|---|---|---|---|
| 1 | 图构建与校验 | `StateGraph` 声明节点 / 边 / 条件边 / 糖方法 / `validate` | `01_graph_building.py` | [features/01_graph_building.md](features/01_graph_building.md) |
| 2 | 状态与归约器 | TypedDict / dataclass / 鸭子类 schema；reducer；`MessagesState` | `02_state_reducers.py` | [features/02_state_reducers.md](features/02_state_reducers.md) |
| 3 | 条件路由 | `path_map` 三形态、`END`、多目标并行 | `03_conditional_routing.py` | [features/03_conditional_routing.md](features/03_conditional_routing.md) |
| 4 | 流式输出 | 7 mode、v2 信封、`custom` writer、v3 投影 | `04_streaming.py` | [features/04_streaming.md](features/04_streaming.md) |
| 5 | 检查点与多会话 | `MemorySaver` / `SqliteSaver`、thread 隔离、历史 | `05_checkpointing.py` | [features/05_checkpointing.md](features/05_checkpointing.md) |
| 6 | 时间旅行 | 回放、`update_state`、分叉、`bulk_update_state` | `06_time_travel.py` | [features/06_time_travel.md](features/06_time_travel.md) |
| 7 | 人机协同 | `interrupt` / `Command(resume=)` / 静态断点 / resume map | `07_hitl.py` | [features/07_hitl.md](features/07_hitl.md) |
| 8 | Command 原语 | `update` + `goto`、命令列表 | `08_command.py` | [features/08_command.md](features/08_command.md) |
| 9 | Send 动态扇出 | map-reduce、fan-out 5 键描述符重建 | `09_fanout.py` | [features/09_fanout.md](features/09_fanout.md) |
| 10 | 子图与跨层 | 子图作节点、`xray`、跨层中断、`Command.PARENT` | `10_subgraphs.py` | [features/10_subgraphs.md](features/10_subgraphs.md) |
| 11 | defer 全局收尾 | `defer=True` 全图静默后执行一次 | `11_defer.py` | [features/11_defer.md](features/11_defer.md) |
| 12 | 节点策略 | 重试 / 缓存 / 错误钩子 / 超时 / 输入收窄 / trace 策略 | `12_node_policies.py` | [features/12_node_policies.md](features/12_node_policies.md) |
| 13 | Runtime 注入与上下文 | `runtime: Runtime`、`context=`、`context_schema`、`get_store` | `13_runtime_context.py` | [features/13_runtime_context.md](features/13_runtime_context.md) |
| 14 | Store 长期记忆 | `InMemoryStore` / `SqliteStore`、搜索、batch、TTL | `14_store.py` | [features/14_store.md](features/14_store.md) |
| 15 | async 全套 | `ainvoke` / `astream` / 异步状态 / 超时强制 / 异步 saver | `15_async.py` | [features/15_async.md](features/15_async.md) |
| 16 | 可观测性 | trace / span / 查询 / 模型工具 span / OTLP | `16_observability.py` | [features/16_observability.md](features/16_observability.md) |
| 17 | 图可视化 | mermaid 文本、本地 PNG、`xray`、metadata | `17_visualization.py` | [features/17_visualization.md](features/17_visualization.md) |
| 18 | 图描述 JSON 交换格式 | 可编辑 JSON 导出 + 示例级反向构建 | `18_json_exchange.py` | [features/18_json_exchange.md](features/18_json_exchange.md) |
| 19 | Agent 工具循环 | MessagesState + 条件边 + 工具节点 + checkpointer | `19_agent_loop.py` | [features/19_agent_loop.md](features/19_agent_loop.md) |

一键运行全部证明脚本并生成 HTML 汇总页：

```bash
python harness/demo/features/run_all.py
# 输出：harness/demo/features/out/INDEX.html（逐个特性报告 out/<id>.html）
```

## 6. 三大使用场景（配套指南）

| 场景 | 你在做什么 | 先读 |
|---|---|---|
| **Agent Loop 开发** | 模型节点 + 工具节点循环、人工审批、会话持久化、流式输出 | [guides/agent-loop.md](guides/agent-loop.md) |
| **可视化 RPA 工具** | 把可靠编排内核嵌进自己的 RPA / 自动化产品（审批、重试、回放、事件流） | [guides/rpa-tooling.md](guides/rpa-tooling.md) |
| **可视化工作流 IDE** | 基于图结构 / 事件流 / 状态历史 / trace 查询构建自己的调试前端 | [guides/workflow-ide.md](guides/workflow-ide.md) |

## 7. 数据格式与导出（第三方可读）

- 图结构：`get_graph()` → `Graph` 数据类 → mermaid / PNG / **交换 JSON**
  （[schemas/graph-exchange.md](schemas/graph-exchange.md)）；
- 运行时事件流：`stream()`（7 mode · v2 信封）与 `stream_events()`（v3 投影）→
  [schemas/event-stream.md](schemas/event-stream.md)；
- 状态快照 / 历史 / 更新：`get_state` / `get_state_history` / `update_state` →
  [schemas/state-and-history.md](schemas/state-and-history.md)；
- trace / span：`FileTraceStore` / `SqliteTraceStore` / `OtlpExporter` →
  [schemas/trace.md](schemas/trace.md)。

所有 JSON schema 都是**文档化规范**（不是额外核心 API）；需要程序化辅助函数时，
参考对应证明脚本里的示例级实现（如 `18_json_exchange.py` 的导出 / 反向构建函数）。

## 8. 已知边界与设计取舍

- **交互式 IDE 前端本体不做**：只交付数据面、事件流与钩子。
- **不引入 langchain-core 依赖**：回调走自有 `TraceSink`；消息走鸭子协议；
  `Runnable` 走同步鸭子 `.invoke` 形态。
- **`stream()` 的 checkpoint 写入仅在 `stream_mode="checkpoints"`**（B8F2 FR-028 /
  B15F1 H-12 冻结语义；`invoke` / `ainvoke` 总是持久化）。
- **节点超时计时强制仅 async 支持**：sync 节点配 `timeout=` 会在运行期显式拒绝。
- **`get_state` 无快照返回 `None`**（上游返回空 `StateSnapshot` · Y-02 DIFF）。
- **本地持久化只有内存与 SQLite**（无 Postgres 等第三方驱动后端）。
- **SPI 差异**：`Interrupt.id` 摘要用 `blake2b-128`（上游 `xxh3_128`）；
  失败信号类型有个别差异（如 `InterruptError`）。
- 逐符号差异与裁定依据以 [`COMPAT.md`](../COMPAT.md) 为准。
