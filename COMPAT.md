# 兼容矩阵 · freegraph ↔ LangGraph（v1.0）

> 本文件是 freegraph 与上游 LangGraph 兼容性的**唯一权威**矩阵；`README.md` 只保留指针。
> **兼容意图为互操作，不构成 affiliation** —— freegraph 与 LangChain / LangGraph / LangSmith
> **无从属、授权或合作关系**，亦未使用其商标、logo、品牌色或官方文案。

## 特性表（开发者能力 ↔ 证明脚本 ↔ 开发者文档）

> 列出**开发者能用本项目做什么**。每行与 `harness/demo/features/` 下一个证明脚本
> **一一对应**（脚本运行后在同目录 `out/` 生成同名 HTML 报告，供人眼验收）。
> 一键全跑：`python harness/demo/features/run_all.py`（汇总页 `out/INDEX.html`）。
> 逐特性开发者文档位于 `docs/features/`（编写格式面向人类与 AI 编程助手）。

| # | 特性 | 开发者能做什么 | 证明脚本 | 开发者文档 |
|---|---|---|---|---|
| 1 | 图构建与校验 | 用 `StateGraph` 声明节点 / 静态边 / 条件边 / 多源汇合边；`validate` / `compile`；非法输入显式失败 | [01_graph_building.py](harness/demo/features/01_graph_building.py) | [01_graph_building.md](docs/features/01_graph_building.md) |
| 2 | 状态与归约器 | 用 TypedDict / dataclass / 鸭子类声明状态；`Annotated` reducer；`MessagesState` / `add_messages` | [02_state_reducers.py](harness/demo/features/02_state_reducers.py) | [02_state_reducers.md](docs/features/02_state_reducers.md) |
| 3 | 条件路由 | 运行时动态路由：`path_map` 三形态、返回 `END`、返回序列多目标并行 | [03_conditional_routing.py](harness/demo/features/03_conditional_routing.py) | [03_conditional_routing.md](docs/features/03_conditional_routing.md) |
| 4 | 流式输出 | `stream()` 七种 mode、`version="v2"` 信封、`get_stream_writer()`、`stream_events()`（v3 投影） | [04_streaming.py](harness/demo/features/04_streaming.py) | [04_streaming.md](docs/features/04_streaming.md) |
| 5 | 检查点与多会话 | `MemorySaver` / `SqliteSaver` 按 `thread_id` 持久化、隔离、历史查询、跨进程恢复 | [05_checkpointing.py](harness/demo/features/05_checkpointing.py) | [05_checkpointing.md](docs/features/05_checkpointing.md) |
| 6 | 时间旅行 | 历史快照回放、`update_state` 改写、分叉、`bulk_update_state` 顺序链 | [06_time_travel.py](harness/demo/features/06_time_travel.py) | [06_time_travel.md](docs/features/06_time_travel.md) |
| 7 | 人机协同（中断 / 恢复） | `interrupt()` 挂起 + `Command(resume=)` 恢复；静态断点；并行多中断按 id 定向恢复 | [07_hitl.py](harness/demo/features/07_hitl.py) | [07_hitl.md](docs/features/07_hitl.md) |
| 8 | Command 原语 | 节点返回 `Command(update=, goto=)` 同时更新状态与路由；命令列表；非法目标显式失败 | [08_command.py](harness/demo/features/08_command.py) | [08_command.md](docs/features/08_command.md) |
| 9 | Send 动态扇出 | `Send` / `list[Send]` 运行期 map-reduce；fan-out 5 键描述符示例级重建（GAP-4） | [09_fanout.py](harness/demo/features/09_fanout.py) | [09_fanout.md](docs/features/09_fanout.md) |
| 10 | 子图与跨层 | 编译子图作节点、`xray` 拍平、跨层中断、`Command.PARENT` 交回父图 | [10_subgraphs.py](harness/demo/features/10_subgraphs.py) | [10_subgraphs.md](docs/features/10_subgraphs.md) |
| 11 | defer 全局收尾 | `add_node(..., defer=True)` 全图静默后执行一次（汇总 / 清理 / 通知） | [11_defer.py](harness/demo/features/11_defer.py) | [11_defer.md](docs/features/11_defer.md) |
| 12 | 节点策略 | `retry_policy` / `cache_policy` / `error_handler` / `timeout` / `input_schema` / `trace_policy`；`set_node_defaults` | [12_node_policies.py](harness/demo/features/12_node_policies.py) | [12_node_policies.md](docs/features/12_node_policies.md) |
| 13 | Runtime 注入与上下文 | 节点声明 `runtime: Runtime` 得注入；`context=` + `context_schema` coerce；`get_store()` / `get_stream_writer()` | [13_runtime_context.py](harness/demo/features/13_runtime_context.py) | [13_runtime_context.md](docs/features/13_runtime_context.md) |
| 14 | Store 长期记忆 | `InMemoryStore` / `SqliteStore` 命名空间键值 + 搜索 + batch + TTL；`compile(store=)` 注入 | [14_store.py](harness/demo/features/14_store.py) | [14_store.md](docs/features/14_store.md) |
| 15 | async 全套 | `ainvoke` / `astream` / `astream_events` / 异步状态四法 / async fan-out / 超时强制 / 异步 saver | [15_async.py](harness/demo/features/15_async.py) | [15_async.md](docs/features/15_async.md) |
| 16 | 可观测性 | 本地 trace / span 记录与 `TraceQuery` 查询；`invoke_model` / `invoke_tool` 子 span；`OtlpExporter` 导出到第三方 | [16_observability.py](harness/demo/features/16_observability.py) | [16_observability.md](docs/features/16_observability.md) |
| 17 | 图可视化 | `draw_mermaid()` 文本（零出站）、`draw_mermaid_png()` 本地真实 PNG、`xray`、metadata 渲染 | [17_visualization.py](harness/demo/features/17_visualization.py) | [17_visualization.md](docs/features/17_visualization.md) |
| 18 | 图描述 JSON 交换格式 | 编辑器友好的可编辑 JSON 导出 + 示例级反向构建（B6F1 裁定 15 余量归并） | [18_json_exchange.py](harness/demo/features/18_json_exchange.py) | [18_json_exchange.md](docs/features/18_json_exchange.md) |
| 19 | Agent 工具循环 | 经典 Agent Loop：MessagesState + 条件边 + 工具节点 + checkpointer（核心使用场景） | [19_agent_loop.py](harness/demo/features/19_agent_loop.py) | [19_agent_loop.md](docs/features/19_agent_loop.md) |

**数据交换 JSON schema（文档化 · `docs/schemas/`）**：图描述交换格式
[graph-exchange.md](docs/schemas/graph-exchange.md) · 事件流
[event-stream.md](docs/schemas/event-stream.md) · 状态快照与历史
[state-and-history.md](docs/schemas/state-and-history.md) · trace 查询
[trace.md](docs/schemas/trace.md)。

## v1 完结状态

### 圆满定义（2026-11-26 · 发起者裁定 · 现行有效）

1. **取消原 v2 范围，扩建 v1**：runtime 是唯一第一目标——v1 MUST 对齐上游 LangGraph 的全部
   runtime 能力，不允许留给后续版本。
2. **可视化只做三件事**：① `draw_mermaid()` 文本可导出（零出站）；② 运行时事件流可导出到
   第三方（OTLP → Langfuse / Phoenix / OpenLIT）；③ 不实现交互式 IDE 本体，但留下可调用的
   接口 / 钩子 / 数据格式（B34F1 文档 / 示例 / JSON schema）。
3. **缺组件不 pip**：渲染 / 序列化所需源码内置；**零第三方运行时依赖**（唯一可选 extra `[otlp]`）。
4. **数据可导出、可被调用 = 圆满**。

### 交付总账（30 步全部闭环 · 2026-12-18）

| 步 | feature | 交付 | 规格（specs/） |
|---|---|---|---|
| 1 | B33F1 纯本地图渲染器 | ✅ 自研零依赖 SVG/PNG 渲染内核 | `b33f1-local-graph-renderer/` |
| 2 | B1F1 契约层 | ✅ `Send` 可变/可哈希/timeout · `Command.goto` 默认 `()` · `RunConfig` 注解 · `Interrupt`/`PregelTask` 载体 | `b1f1-contracts-core/` |
| 3 | B11F1 Send | ✅ fan-out 语义 + 描述符契约（5 键 + 可选 `producer_node`） | `b11f1-send-fanout/` |
| 4 | B2F1 协议 / 图数据类 | ✅ `Checkpointer` 十三法 · `Store.batch` · `CompiledGraph` 新参数签名 | `b2f1-contracts-protocols/` |
| 5 | B4F1 schema | ✅ pydantic 鸭子 / dataclass 接受；`__root__` 按 Q6 不实现 | `b4f1-schema-reducer-parse/` |
| 6 | B2F2 门面 | ✅ 导出 `MessagesState` / `add_messages`（门面 10） | `b2f2-public-api-facade/` |
| 7 | B5F1 通道 | ✅ 通道面扩至 10 类 + `Overwrite` + AfterFinish 族 | `b5f1-channels/` |
| 8 | B7F1 superstep | ✅ `finish()` 收官阶段全局接线 + 版本推进 | `b7f1-superstep-loop/` |
| 9 | B14F1 MemorySaver | ✅ 十三法真实现（含 `delete_for_runs` / `copy_thread` / `prune`） | `b14f1-checkpointer-memory-saver/` |
| 10 | B15F1 SqliteSaver | ✅ 十三法真实现 + 状态历史 + `stream(checkpoints)` 消费端 + **通用 duck-typed 序列化（2026-12-20 增量 · `TypeCodec` / `with_registered_types` · 零 pydantic · 受控反序列化）** | `b15f1-sqlite-saver-state-history/` |
| 11 | B7F3 invoke | ✅ 节点注入 `Runtime` / `ExecutionInfo`；返回值省略无值 key（可安全回喂） | `b7f3-invoke-full-state/` |
| 12 | B8F3 context | ✅ `context=` 关键字 + `context_schema` coerce + 优先级 | `b8f3-node-alias-context/` |
| 13 | B8F2 stream | ✅ `version="v2"` 信封 + `subgraphs=True` + `stream_events`（v3-only） | `b8f2-stream-modes/` |
| 14 | B16F1 时间旅行 | ✅ `update_state(task_id=)` / `bulk_update_state` / `StateUpdate` / 分叉回放 | `b16f1-update-state-time-travel/` |
| 15 | B35F1 OTLP 验证 | ✅ 生产验证 + GAP-5 fan-out 5 键映射 + 三后端对接 + 失败隔离（已交付销账） | `b35f1-otlp-production-validation/` |
| 16 | B28F1 defer | ✅ `defer=True` 全局静默门语义兑现（去告警） | `b28f1-defer-global-finalizer/` |
| 17 | ~~B32F1 非 TypedDict schema~~ | ❌ 已撤销（并入 B4F1 增量） | — |
| 18 | B29F1 节点策略 | ✅ 六关键字 + 重试 / 缓存 / 错误钩子 / trace 策略 + `set_node_defaults` / `add_sequence` | `b29f1-node-policies/` |
| 19 | B6F1 构建器 | ✅ 提前销账（B29F1 / B28F1 交付）· 余量（交换格式）归 B34F1 | `b6f1-stategraph-builder/` |
| 20 | B31F1 Store | ✅ `InMemoryStore` + `SqliteStore` + `get_store()` + `Runtime.store` + `compile(store=)` 生效 | `b31f1-store/` |
| 21 | B7F2 compile | ✅ `cache` / `checkpointer=bool` 生效；`transformers` 注入面 | `b7f2-compile/` |
| 22 | B27F1 子图 | ✅ 子图作节点 / `checkpoint_ns` / 跨层中断 / `xray` / `ParentCommand` 载体 | `b27f1-subgraph/` |
| 23 | B9F1 Command.PARENT | ✅ claim/delivery 兑现（父子投递 + 根语境冒泡） | `b9f1-command-primitive/` |
| 24 | B10F1 interrupt | ✅ 跨层 `resume` map（按 id）+ 失败信号 + fan-out 挂起恢复 | `b10f1-interrupt-resume/` |
| 25 | B22F1 mermaid | ✅ `xray` 渲染消费对齐（簇框 + 默认渲染外观） | `b22f1-get-graph-mermaid/` |
| 26 | B23F1 PNG | ✅ `draw_mermaid_png()` 真实渲染接线 + 簇盒布局（占位退役） | `b23f1-draw-mermaid-png-offline/` |
| 27 | B21F1 OTLP | ✅ 验收落地：Phoenix wire 级真跑 + LangFuse 真实例证据 | `b21f1-otlp-export/` |
| 28 | B30F1 async | ✅ async 全套（ainvoke / astream / astream_events / 异步状态 / 超时 / 心跳 / 异步 saver 与 store） | `b30f1-async/` |
| 29 | B25F1 验收 | ✅ 终验扩展 A6–A10（最终面矩阵 / GAP 闭合 / 真实模型轮） | `b25f1-final-acceptance/` |
| 30 | **B34F1 文档与示例** | ✅ 本文件梳理 + 特性表 + 19 个特性证明脚本（HTML）+ 开发者文档 + JSON schema + 示例级交换格式（零 `src/` 改动） | `—`（文档 / 示例 Feature） |

**当前结论**：runtime 行为面已对齐上游 LangGraph（含 async 全套与子图 / 中断 / 策略 / Store）；
可视化三点全部交付（mermaid + 本地 PNG / 事件流 + OTLP 导出 / 可调用数据面 + JSON schema +
示例级交换格式）；数据可导出、可被调用。**v1 完结**。

### 功能域对照（宏观）

| 功能域 | 上游 | 本版现状 | 去向 |
|---|---|---|---|
| **A 图构建与 schema** | 完整 | 构建器 / 三元糖 / `validate` / `add_sequence` / `set_node_defaults` / `add_node` 六关键字 / 非 TypedDict schema / `MessagesState` **已对齐** | 已交付（B4F1 / B6F1 / B2F2 / B29F1） |
| **B 状态·通道·执行内核** | 完整 | 触发模型 / 顺序 / 递归上限 / 多会话隔离 / 10 类通道 / 多源屏障 / 整轮原子 / 显式失败 / `finish()` 收官 **已对齐** | 已交付（B5F1 / B7F1 / B28F1 / B27F1） |
| **C 控制流与高级原语** | 完整 | 条件边 / 汇合 / `Send` fan-out / `Command` / `Command.PARENT` / 子图 / `defer` **已对齐** | 已交付（B8F1 / B9F1 / B11F1 / B27F1 / B28F1） |
| **D 中断·持久化·时间旅行** | 完整 | 静态中断 / `interrupt` / checkpointer 双后端 + async / `get_state(_history)` / `update_state` / `bulk_update_state` / Store **已对齐**；无 Postgres（第三方驱动 ⇒ 不做） | 已交付（B10F1 / B14F1 / B15F1 / B16F1 / B30F1 / B31F1） |
| **E 流式与可观测** | 完整（LangSmith） | 7 mode / v2 信封 / v3 投影 / trace·span·本地存储·OTLP 生产验证与三后端对接 **已对齐** | 已交付（B8F2 / B18F1–B21F1 / B35F1 / B30F1） |
| **F 可视化·交付·文档** | 完整（含 Studio） | mermaid 文本（含 `xray`）/ 本地真实 PNG / 文档化 JSON schema / 示例级交换格式 / 开发者文档 / 特性证明脚本 **已交付**；交互式 IDE 前端本体不做（留数据面与钩子） | 已交付（B22F1 / B23F1 / B33F1 / B34F1） |

## API 兼容矩阵

> **兼容意图为互操作，不构成 affiliation** —— freegraph 与 LangChain / LangGraph / LangSmith
> 无从属、授权或合作关系。
>
> 等价程度：**行为等价** / **部分等价** / **不支持**。每行差异说明附上游 `路径:行号`
> 或对应 feature 证据锚点（以 `langgraph 1.2.11` / `langchain-core 1.8.4` 为准；
> 既有行保留原引用版本）。历史裁定编号（`X-nn` / `Y-nn` / `P3` / `D-nn`）可在对应
> `specs/<feature>/` 中溯源。

| freegraph 符号 | 对应上游符号 | 等价程度 | 差异说明 |
|---|---|---|---|
| `StateDict` | （LangGraph 1.2.19 无同名公开符号） | 行为等价 | 与 `dict[str, Any]` 完全等价；上游把同一形状内联为 `dict[str, Any]`，未单列类型名 |
| `Command` | `langgraph.types.Command` | 部分等价 | 字段同名同义（`goto` / `update` / `resume` / `graph` · 上游 `langgraph/types.py:821-824`）；泛型 `Command[N]`，`N` 上界 `str`（上游 `Hashable`）；**仅关键字构造**（上游可位置构造）；`goto` 缺省 `()`（**Y-01 已撤销** · B1F1）；`goto` 可装节点名或 `Send`；`update` 接受 dict 或 2-tuple 列表；无构造期校验（`Command()` 合法 · 上游同款）；节点可返回命令列表；**运行期语义已落地**（B9F1：`goto` / `update` / `Command.PARENT` 子图多跳投递（C26）+ 根语境 `ParentCommand` 冒泡）；非法 `goto` 目标 / 非 dict `update` / 跨图未知 key 显式失败 = **STRICTER**（**X-06** · **X-2** / **X-3**）；`goto="__parent__"` 上游 warning + 忽略 ⇒ 本版显式失败（STRICTER）。等价程度列已由 B24F1 纠漂移恢复（原被上游对齐批次 **P3** · commit `99d43aa` 误改） |
| `StateSnapshot` | `langgraph.types.StateSnapshot` | 行为等价 | 8 字段同名同序（上游 `langgraph/types.py:683-701`）；`created_at` / `metadata` 可空（上游同款）；`tasks` / `interrupts` 元素为 `PregelTask` / `Interrupt`；`config` / `parent_config` 为自有 `RunConfig`（上游 `RunnableConfig`）；`values` 收紧为 `StateDict`（上游更宽） |
| `RunConfig` | `langchain_core.runnables.RunnableConfig` | 部分等价 | 9 字段：7 个与上游同名（`tags` / `metadata` / `max_concurrency` / `recursion_limit` / `run_name` / `run_id` / `configurable` · 上游 `langchain_core/runnables/config.py:80-90,98-124`）；`thread_id` 在顶层（上游在 `configurable` 内 · `resolved_thread_id()` 两种写法都解析）；`context` 独立通道（上游无）；**不含 `callbacks`**（上游 `:92` ⇒ 回调走自有 `TraceSink`）；注解对齐（`run_id: uuid.UUID 或 None` / `recursion_limit: int = 10007`），运行期忽略 `run_id`；`metadata` / `tags` / `configurable` 更宽松（Mapping / Sequence） |
| `FreegraphError` | （无对应） | 不支持 | freegraph 自创统一基类——上游三个错误分属三条继承树，无法只捕获一个基类兜住全部内核错误 |
| `InvalidUpdateError` | `langgraph.errors.InvalidUpdateError` | 部分等价 | 同名同触发条件；额外暴露 `.invalid_keys` |
| `GraphRecursionError` | `langgraph.errors.GraphRecursionError` | 部分等价 | 同名同触发条件；额外暴露 `.recursion_limit` / `.current_step` |
| `GraphInterrupt` | `langgraph.errors.GraphInterrupt` | 行为等价 | 同名同触发条件；`.payload` 是中断序列（上游 `langgraph/errors.py:102-107`），`args[0]` 同款；元素为带 `.value` / `.id` 的 `Interrupt`；可被 `except Exception` 捕获 |
| `Interrupt` | `langgraph.types.Interrupt` | 部分等价 | `.value` / `.id` 同名同义；非 frozen dataclass（`slots=True`）、`id` 缺省 `placeholder-id`、带 `from_ns` / `interrupt_id`（上游 `langgraph/types.py:575-620`）；`.id` 摘要用 `blake2b-128`（上游 `xxh3_128` ⇒ DIFF · 同长 32 位十六进制 · 零第三方依赖；B10F1 Q2 决定保留）；上游 deprecated `ns` 不承载；跨层多中断按 id 路由已落地（B10F1） |
| `PregelTask` | `langgraph.types.PregelTask` | 部分等价 | 七字段同名同义（`id` / `name` / `path` / `error` / `interrupts` / `state` / `result` · 上游 `langgraph/types.py:637-646`）；`NamedTuple`（可位置构造 / 下标 / 解包）、`path` 必填；`state` 用自有 `RunConfig`（上游 `RunnableConfig`） |
| `StateUpdate` | `langgraph.types.StateUpdate` | 行为等价 | 三字段同名同序同缺省（`values` / `as_node` / `task_id` · 上游 `langgraph/types.py:631-634`）；`NamedTuple`；`update_state ≡ bulk_update_state(config, [[StateUpdate(...)]])`；`values=None` 仅与 `as_node=END` 搭配；门面不转出 |
| `StreamWriter` | `langgraph.types.StreamWriter` | 行为等价 | `Callable[[Any], None]` 类型别名（上游 `langgraph/types.py:138`）；由 `get_stream_writer()` 取得 · 无流时 no-op · 节点签名声明 `writer` 时按关键字注入 |
| `NodeFunc` | 无上游对应（自由设计） | 不支持 | 契约 C5 / C6（节点函数签名 / 返回值合并）；上游无同名协议类；返回形态：部分状态字典 / 命令原语 / **命令列表** / `Send` / `list[Send]` / `tuple[Send, ...]` / 空值；**无上游同名协议**；更宽松：节点返回纯 `list[dict]` 本版接受（上游仅列表含 `Command` 才走命令分支 ⇒ 抛 `InvalidUpdateError`） |
| `Checkpointer` | `langgraph.checkpoint.base.BaseCheckpointSaver` | 行为等价 | **十三法**方法名逐字对齐（`config_specs` / `get` / `get_tuple` / `list` / `put` / `put_writes` / `delete_thread` / `delete_for_runs` / `copy_thread` / `prune` / `get_next_version` / `get_delta_channel_history` / `with_allowlist` · 上游 `langgraph/checkpoint/base/__init__.py:241,250,262,277,301,324,344,355,374,398,607,721,742`）；含 async 十法（B30F1）；纯抽象无默认实现（上游为带实现基类）；4 个参数沿用 `*args, **kwargs` 承接但上游形状满足协议；返回类型收紧（形状镜像 `CheckpointTupleShape` 成员为**只读 `@property`** 声明 · 2026-12-21 类型契约 patch · 运行期语义零变化 · 三 saver **静态**满足本协议 · B14F1 SC-113）；实现：`MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` 真实现（无一 stub） |
| `TraceSink` | 无上游对应（自由设计） | 不支持 | 契约 C23 / C24（可观测挂钩 / 当前 span 上下文）；上游 `callbacks` / `tracers` 是非同名物 |
| `Store` | `langgraph.store.base.BaseStore` | 行为等价 | 六方法与参数名逐字镜像上游（`search` 的 `namespace_prefix` 位置参数、`list_namespaces` 的 `prefix` 关键字参数——命名分歧照抄；上游 `langgraph/store/base/__init__.py:733,756,779,856,937,946`）；命名空间 `tuple[str, ...]`（上游 `NamespacePath` · `:311`）；`batch` + ops 族（`GetOp` / `SearchOp` / `PutOp` / `ListNamespacesOp`）；含 async 六法（B30F1）；实现：`InMemoryStore` / `SqliteStore` / `AsyncSqliteStore` + `Runtime.store` 注入 + `get_store()` + `compile(store=)` 生效（B31F1）· 怪癖照抄（InMemoryStore TTL 不支持 / put value 不校验 / delete 静默） |
| `CompiledGraph` | `langgraph.pregel.Pregel` | 部分等价 | 八方法：`invoke` / `stream` / `stream_events` / `get_state` / `get_state_history` / `update_state` / `bulk_update_state` / `get_graph` + 异步七法（`ainvoke` / `astream` / `astream_events` / `aget_state` / `aget_state_history` / `aupdate_state` / `abulk_update_state`）；上游 `langgraph/pregel/main.py:3783,2655,845,1392,1480,2515,1590`；`invoke` 键集 = 有值 key 集（无值 key 省略 · 可安全回喂）；`stream` 支持 `version="v2"` / `subgraphs=True` / 7 mode；**stream 的 checkpoint 写入仅在 `checkpoints` 档**（B8F2 FR-028 / B15F1 H-12 冻结语义）；`stream_events` 只承载 v3；`get_state` 无快照返回 `None` vs 上游空 `StateSnapshot`（**Y-02** DIFF）；`update_state(task_id=)` 与 `get_state(subgraphs=)` 均已交付（无遗留 **v1 能力边界**）；`get_state_history` 无 checkpointer 抛 `ValueError`（文案不同） |
| `Graph` | `langchain_core.runnables.graph.Graph` | 部分等价 | 同名但自有实现（节点 / 边集合为不可变元组）；`draw_mermaid()` 纯本地零出站（frontmatter / classDef / 簇框 / 体育场形 / metadata 渲染 · 上游 `langchain_core/runnables/graph.py:258` · `graph_mermaid.py:183-188`）；标签容器 `["..."]` + 转义 = STRICTER（X-04）· 签名无参（X-11）；`draw_mermaid_png()` 本地真实渲染（B23F1 接线 `rendering.render_png` · 零依赖 · 无参 · 历史口径：v1.0 占位 PNG，旧 `[png]` extra 升级路径已随 v2 取消而退役） |
| `Node` | `langchain_core.runnables.graph.Node` | 部分等价 | 同名自有实现；`id == name == 节点名`（与上游 LangGraph 导出 `langgraph/pregel/_draw.py:231` 逐字同构）；`name` 缺省归一为 `id`；`metadata` 为纯映射（上游 `Node.data` 装可调用对象 / pydantic 对象）；无 `data` 字段（上游 `langchain_core/runnables/graph.py:98`） |
| `Edge` | `langchain_core.runnables.graph.Edge` | 部分等价 | 同名自有实现；四字段同名同序（`source` / `target` / `data` / `conditional` · 上游 `langchain_core/runnables/graph.py:71,73,75,77`）；`data` 类型收窄为 `str 或 None`（上游 `Stringifiable 或 None` ⇒ DIFF · 非更严）；不可哈希（上游 NamedTuple 可哈希） |
| `Span` | 无上游对应（自由设计） | 不支持 | 契约 C23 / C24 · 数据格式 DF4——11 字段、必读 `thread_id` / `run_id` / `node` / `checkpoint_id`（其中 `thread_id` / `checkpoint_id` 可空）；上游近似物为 LangSmith `RunTree`（非同名） |
| `TraceQuery` | 无上游对应（自由设计） | 不支持 | 契约 C27（本地 trace 存储与查询）——5 字段全可空、可组合，全空 = 取全部 |
| `StateGraph` | `langgraph.graph.StateGraph` | 部分等价 | 构造与构建方法参数名逐字对齐（上游 `langgraph/graph/state.py:131,216-224,667-682,928,982-989,1032-1077,1177-1188`）；`add_node` 支持六关键字策略（`input_schema` / `retry_policy` / `cache_policy` / `error_handler` / `timeout` / `trace_policy` + 废弃别名 `retry=` / `input=`）与 `defer=True`（全局静默门语义已兑现 · 无告警）；`add_sequence` / `set_node_defaults` / `validate` 已交付；`compile(checkpointer=, cache=, store=, interrupt_before=, interrupt_after=, debug=, name=, transformers=, tracer=)`（`checkpointer=True/False` 运行期语义上游逐字 · `cache=` 两级回落 · `transformers` 仅持有面）；`interrupt_before` / `interrupt_after` / `recursion_limit` 支持；条件边 `path` 接受可调用：async callable + **同步鸭子** `Runnable`（`.invoke` 形态 · 零依赖）；非法输入显式失败（空图 / 未知目标 / 缺 action / 未知关键字 = STRICTER） |
| `START` | `langgraph.constants.START` | 行为等价 | 值 `'__start__'` 与语义一致（上游 `langgraph/constants.py:30`） |
| `END` | `langgraph.constants.END` | 行为等价 | 值 `'__end__'` 与语义一致（上游 `langgraph/constants.py:28`） |
| `Send` | `langgraph.types.Send` | 部分等价 | 形状等价（`node` / `arg` / `timeout` · 上游 `langgraph/types.py:704`）；**可变 + 可哈希**（**Y-03 已撤销** · B1F1）；类型定义住 **L1**；**fan-out 运行期语义已落地**（B11F1 · `Send` / `list[Send]` / `tuple[Send, ...]`）；fan-out 导出描述符**契约已登记**（B11F1 · 5 必需键 + 可选 `producer_node` · 消费侧 = B34F1 示例级重建 GAP-4；`stream(mode="tasks")` 不内联描述符）；`Send.timeout` 计时强制仅 async 支持（B30F1 · sync 显式拒绝） |
| `TimeoutPolicy` | `langgraph.types.TimeoutPolicy` | 部分等价 | 载体同名同义（`run_timeout` / `idle_timeout` / `refresh_on` · 上游 `langgraph/types.py:452-513`）；`coerce` 把 `timedelta` 归一为 float 秒；fan-out 描述符的 `timeout` 字段原样携带；计时 / 取消在 async 路径生效（B30F1 · `NodeTimeoutError`），sync 路径显式拒绝（能力边界） |
| `get_stream_writer` | `langgraph.config.get_stream_writer` | 行为等价 | 返回当前 `StreamWriter`；无流时 no-op（上游 `langgraph/config.py:126`） |
| `interrupt` | `langgraph.types.interrupt` | 部分等价 | 形状等价（`value` 位置或关键字 · 上游 `langgraph/types.py:851`）；挂起抛 `GraphInterrupt`（载荷 1-元组）· 恢复返回值（从节点起点重跑 · 不保存局部变量）· 恢复 MUST 挂 checkpointer；失败信号类型不同（上游内置 `RuntimeError` ⇒ 本版 `InterruptError` · 消息要点同款）；`.id` 摘要 `blake2b-128`（上游 `xxh3_128`）；跨层 `resume` map 按 id 路由已兑现（B10F1 · 非 id 键 + 挂起 > 1 ⇒ `ambiguous_resume` · 上游静默怪癖不复制） |
| `MessagesState` | `langgraph.graph.MessagesState` | 行为等价 | `messages: Annotated[list[Message], add_messages]`（上游 `langgraph/graph/message.py:372-373`）；`typing.TypedDict`（上游 `typing_extensions`）；元素为内置载体 `Message`（上游 `AnyMessage` 类联合 · 鸭子兼容 · 零依赖） |
| `add_messages` | `langgraph.graph.add_messages` | 部分等价 | 语义 ①–⑤ 逐字一致（append-only / 同 id 替换 / 无 id 就地赋 `uuid4` 怪癖照抄 / 单消息 coerce / `RemoveMessage` + `REMOVE_ALL_MESSAGES` 删除 · 上游 `langgraph/graph/message.py:61,187-244`）；DIFF×3：`format=` 不支持（显式 `TypeError`）、包装器 curry 不照抄、消息样表示（dict / 元组）拒绝（显式 `TypeError`）；签名两参 `add_messages(left, right)`；demo 的 `operator.add` = 教学用最小归约器（并存不冲突 · 不可读作上游同款） |
| `Message` | （无上游对应 / 自由设计） | 不支持 | 消息载体鸭子协议（只声明 `id: str 或 None`）；上游对位 `AnyMessage` 是 langchain_core 类联合；运行期不强制 |
| `RemoveMessage` | `langchain_core.messages.RemoveMessage` | 部分等价 | 最小载体单字段 `id: str`（上游 pydantic 六字段 · 上游引用锚点 `langgraph/graph/message.py:19`）；`frozen` + `kw_only` + 显式不可哈希；删除判定 = isinstance 主判 + 名字级鸭子辅判（langchain 载体鸭子放行） |
| `REMOVE_ALL_MESSAGES` | `langgraph.graph.message.REMOVE_ALL_MESSAGES` | 行为等价 | 值 `"__remove_all__"` 逐字一致（上游 `langgraph/graph/message.py:38`）；模块级常量 · 门面不转出（公开出口 = 契约层） |
| `Runtime` | `langgraph.runtime.Runtime` | 部分等价 | 5 访问器同名同义（`context` / `store` / `stream_writer` / `previous` / `execution_info` · 上游 `langgraph/runtime.py:125-131`）+ `heartbeat`（B30F1 · Q1=A · async 长任务续期）；frozen + slots + kw_only；`server_info` / `control` 不交付（X-7 · 平台向 / 付费专用字段 · 全免费宗旨）；`store` 在 `compile(store=...)` 时注入（B31F1）；`previous` 恒 `None`（上游 functional API 专用 · 两侧同款） |
| `ExecutionInfo` | `langgraph.runtime.ExecutionInfo` | 部分等价 | 七字段同名（上游 `langgraph/runtime.py:27-52`）；`task_id: int`（上游 `str`）；`checkpoint_id` 可 `None`；`run_id` / `checkpoint_ns` / `node_attempt` / `node_first_attempt_time` 均真实填充（B16F1 / B27F1 / B30F1） |
| `GraphRunStream` | `langgraph.stream.run_stream.GraphRunStream` | 部分等价 | `stream_events(version="v3")` 返回投影（上游 `langgraph/stream/run_stream.py:37` · beta）；投影面冻结（`.output` / `.values` / `.messages` / `.interrupts` / `.interrupted` / `.subgraphs` / `.extensions`）；调用方驱动泵 · 单消费者；`.messages` 恒空（无 LLM 源）· `.subgraphs` 恒空（能力边界现状 · 具名承接方 = B8F2 后续增量）；原始迭代 = freegraph v2 统一信封；beta 警告 `GraphRunStreamBetaWarning`（自有） |
| `AsyncGraphRunStream` | `langgraph.stream.run_stream.AsyncGraphRunStream` | 行为等价（X-06 结构） | `astream_events(version="v3")` 的异步投影（`await` 取得）；投影类型镜像同步版（`output()` / `interrupted()` / `interrupts()` 协程 · `values` 等异步迭代器 · `subgraphs` 恒空）；惰性无后台任务；内部不复制 StreamMux（X-06 结构 DIFF · 可观察面 SAME · 上游 `stream/run_stream.py:320`） |
| `NodeCancelledError` | `langgraph.errors.NodeCancelledError` | 行为等价 | 节点体内自抛 `asyncio.CancelledError`（`task.cancelling()==0`）转换载体；单参 `node`；继承 `FreegraphError`（上游 `Exception` 子类 · 家族适配）；上游 `errors.py:168` |
| `RetryPolicy` | `langgraph.types.RetryPolicy` | 行为等价 | NamedTuple 六字段同名同序同缺省逐字（`initial_interval=0.5` / `backoff_factor=2.0` / `max_interval=128.0` / `max_attempts=3` / `jitter=True` / `retry_on=default_retry_on` · 上游 `types.py:418-437`）；NamedTuple 怪癖照抄 |
| `default_retry_on` | `langgraph._internal._retry.default_retry_on` | 部分等价 | 判定面同款（`ConnectionError` / httpx 5xx / requests 5xx / 排除清单 12 类 / 其余 ⇒ True · 上游 `_internal/_retry.py:1-28`）；X-01 零依赖鸭子降级：不 import httpx/requests，零 import 类名鸭子判定 |
| `CachePolicy` | `langgraph.types.CachePolicy` | 行为等价 | frozen dataclass（kw_only + slots）；`key_func` 缺省 `default_cache_key`（pickle protocol 5 + `_freeze` 深度 10 逐字 · 键序怪癖照抄）；`ttl=None` 永不过期（上游 `types.py:521-530`） |
| `TracePolicy` | `langgraph.types.TracePolicy` | 行为等价 | frozen dataclass · `process_inputs` / `process_outputs` 缺省 `None`；只变换节点自身 run 记录；收原始输入输出值；明文非脱敏（上游 `types.py:533-560` 逐字） |
| `omit_payload` | `langgraph.types.omit_payload` | 行为等价 | 记录空载荷（返回 `{}`）整体丢弃值 · 保留 span 与时序（上游 `types.py:561-569`） |
| `NodeError` | `langgraph.errors.NodeError` | 行为等价 | frozen dataclass 两字段 `node` / `error`；handler 类型注解注入；落点 `contracts/types.py`（上游 `errors.py:148-166`） |
| `NodeTimeoutError` | `langgraph.errors.NodeTimeoutError` | 部分等价 | 同名六字段同名同义（`node` / `timeout` / `run_timeout` / `idle_timeout` / `elapsed` / `kind`）+ 双消息模板逐字（上游 `errors.py:190-237`）；不继承内置 `TimeoutError`（可重试面 · 上游同款）；继承 `FreegraphError`；async 超时计时强制时真实抛出（B30F1）；sync 拒绝抛内置 `ValueError`（文案逐字） |
| `Item` | `langgraph.store.base.Item` | 行为等价 | `__slots__` 五元（`value` / `key` / `namespace` / `created_at` / `updated_at`）+ kw-only 构造 + namespace 强转 tuple + ISO 反序列化分支 + `__eq__` / `__hash__` / `dict()` / `__repr__` 全形态逐字（上游 `store/base/__init__.py:51-116`） |
| `SearchItem` | `langgraph.store.base.SearchItem` | 行为等价 | `Item` 子类 + `score` 槽；位置签名构造（与 `Item` kw-only 不同 · 上游逐字）；`dict()` 追加 `score`（上游 `langgraph/store/base/__init__.py:118-160`） |
| `GetOp` | `langgraph.store.base.GetOp` | 行为等价 | NamedTuple `namespace` / `key` / `refresh_ttl=True` 逐字（上游 `langgraph/store/base/__init__.py:157-199`） |
| `SearchOp` | `langgraph.store.base.SearchOp` | 行为等价 | NamedTuple 六字段同名同序同缺省（`namespace_prefix` / `filter=None` / `limit=10` / `offset=0` / `query=None` / `refresh_ttl=True` · 上游 `langgraph/store/base/__init__.py:203-306`） |
| `PutOp` | `langgraph.store.base.PutOp` | 行为等价 | NamedTuple `namespace` / `key` / `value` / `index=None` / `ttl=None`；`value=None` = 删除标记（上游 `langgraph/store/base/__init__.py:431-535`） |
| `ListNamespacesOp` | `langgraph.store.base.ListNamespacesOp` | 行为等价 | NamedTuple `match_conditions=None` / `max_depth=None` / `limit=100` / `offset=0`（上游 `langgraph/store/base/__init__.py:368-428`） |
| `MatchCondition` | `langgraph.store.base.MatchCondition` | 行为等价 | NamedTuple `match_type`（`"prefix"` / `"suffix"`）/ `path`（可含 `"*"` 通配 · 上游 `langgraph/store/base/__init__.py:324-364`） |
| `Op` | `langgraph.store.base.Op` | 行为等价 | 类型别名 = 四元联合（`GetOp` ∪ `SearchOp` ∪ `PutOp` ∪ `ListNamespacesOp` · 上游 `langgraph/store/base/__init__.py:537`） |
| `Result` | `langgraph.store.base.Result` | 行为等价 | 类型别名 = 五元联合（`Item` ∪ `list[Item]` ∪ `list[SearchItem]` ∪ `list[tuple[str, ...]]` ∪ `None` · 上游 `langgraph/store/base/__init__.py:538`） |
| `IndexConfig` | `langgraph.store.base.IndexConfig` | 部分等价 | 同名 TypedDict（`dims` / `embed` / `fields` · 上游 `langgraph/store/base/__init__.py:578-671`）；**刻意差异 X-01**：`embed` 为鸭子 callable（上游四形态联合 · 硬 import langchain_core 红线）；query 向量 = `fn([text])[0]`（上游 `embed.py:182-195` 同构） |
| `InvalidNamespaceError` | `langgraph.store.base.InvalidNamespaceError` | 行为等价 | 异常类 · 继承族 `ValueError`（不进 `FreegraphError` 家族 · 上游对位）；5 规则文案母版 `_validate_namespace`（上游 `store/base/__init__.py:540-541,1263-1284`） |
| `ParentCommand` | `langgraph.errors.ParentCommand` | 部分等价 | PARENT 命令载体 · `args[0]` = 原 `Command` + `.command` 便捷属性（上游 `errors.py:129-134`）；父类适配为 `FreegraphError`（上游 `GraphBubbleUp` ⇒ 结构 DIFF）；子图语境节点返回 `Command(graph=Command.PARENT)` 投递父图（B9F1 claim/delivery 已兑现 · 多跳逐层合成 + 根语境冒泡）· 跨图未知 key 更严（X-6） |
| `get_store` | `langgraph.config.get_store` | 行为等价 | 门面符号（第 11 个）：图内有 store ⇒ 同实例 · 图内无 store ⇒ `None` · 上下文外 ⇒ `RuntimeError`（文案逐字 · 上游 `config.py:29,123`）；载体 = L2 `runtime/_store_context.py` contextvar |

## 18 项覆盖表

> Q3 §3.4 的 18 个 `target.py` API 元素；编号与义务以 Q3 为唯一权威。

| # | target.py API 元素 | 上游是否直接提供 | freegraph 处置 | 等价程度 | 证据 |
|---|---|---|---|---|---|
| 1 | `from freegraph.graph import StateGraph, START, END` | ✅ | 同名导出（`START='__start__'` / `END='__end__'`） | 行为等价 | Q3 §3.4 #1 |
| 2 | `StateGraph(MessagesState)` | ✅ | 只传 schema 一个位置参数 · 已导出 `MessagesState`（B2F2） | 行为等价 | Q3 §3.4 #2 · B2F2 增量 |
| 3 | `add_node(name, fn)` | ✅ | 位置参数 `(str, Callable)` | 行为等价 | Q3 §3.4 #3 |
| 4 | `add_edge(src, dst)` | ✅ | `(str \| list[str], str)` · 链式返回 · **多源汇合边支持** | 行为等价 | Q3 §3.4 #4 · B7F4 D-6 |
| 5 | `add_conditional_edges(src, path_fn, path_map)` | ✅ | `path_map` 支持 list / dict / `None` | 行为等价 | Q3 §3.4 #5 · B8F1 |
| 6 | `compile()` | ✅ | 无参可调用；另接受 `interrupt_before` / `interrupt_after` 等上游关键字 | 行为等价 | Q3 §3.4 #6 · B13F1 D-8 |
| 7 | `compiled.invoke({"messages": [...]})` | ✅ | 返回完整状态 dict（有值 key 集 · 可安全回喂） | 行为等价 | Q3 §3.4 #7 |
| 8 | `Annotated[list[AnyMessage], operator.add]` 归约器 | ✅ | 二元 reducer `(a,b)->c` | 行为等价 | Q3 §3.4 #8 |
| 9 | `state.get('llm_calls', 0)` | ✅ | 节点入参是普通 dict | 行为等价 | Q3 §3.4 #9 |
| 10 | 节点返回部分 state 的合并规则 | ✅ | 有 reducer 则归约；无 reducer 则覆盖 | 行为等价 | Q3 §3.4 #10 |
| 11 | `state["messages"][-1].tool_calls` | ✅ | 鸭子类型读取；freegraph 不需要懂消息类型 | 行为等价 | Q3 §3.4 #11 |
| 12 | `if last_message.tool_calls:` 真值判定 | ✅ | 空 list ⇒ falsy（鸭子类型） | 行为等价 | Q3 §3.4 #12 |
| 13 | `get_graph(xray=True).draw_mermaid_png()` | ✅ | 同名方法；本地真实渲染（B23F1 · 零出站）；签名零参（X-01 DIFF） | 部分等价 | Q3 §3.4 #13 · B23F1 D-3 |
| 14 | `display(Image(...))` | ❌（IPython，脚本自身） | 不属 freegraph 范围；不阻断脚本（原样承载） | 行为等价 | Q3 §3.4 #14 |
| 15 | `init_chat_model(...)` | ❌（`langchain` 层） | 不属 freegraph 范围（归 freechain；原样承载） | 行为等价 | Q3 §3.4 #15 |
| 16 | `@tool` / `tool.name` / `tool.invoke` | ❌（`langchain` 层） | 仅原样承载工具对象（鸭子类型），不做类型转换 | 行为等价 | Q3 §3.4 #16 |
| 17 | `tool.invoke(tool_call["args"])` | ❌（脚本自身逻辑） | 不属 freegraph 范围（原样承载） | 行为等价 | Q3 §3.4 #17 |
| 18 | `ToolMessage(...)` | ❌（`langchain.messages`） | 原样流转该对象，不做类型转换 | 行为等价 | Q3 §3.4 #18 |

## 下游承接行

> 本段行**不参与**机读段的符号集合判据；下游行名统一写作 `CompiledGraph.<method>`。

| 行 | 等价程度 | 证据 / 来源 |
|---|---|---|
| 多源汇合边 `add_edge([a, b], c)` | 行为等价 | B7F4 D-6 · `langgraph/graph/state.py:928` |
| `MemorySaver` | 行为等价 | B14F1 D-07 |
| `InMemorySaver` | 行为等价（与 `MemorySaver` 同一对象 / 别名） | B14F1 D-07 |
| `CheckpointTuple` | 行为等价（恰三公开字段） | B14F1 D-07 |
| `SqliteSaver` | 部分等价（MIT 改编；`json` 序列化差异 · B15F1 X-05 差异边界表：纯 JSON 集两侧可互读 / `Interrupt` · `_DeltaSnapshot` 不可互读 / **已登记 duck-typed 类型经 `with_registered_types` 显式登记后可往返（读侧需同登记 · 2026-12-20 增量 · X-10 / X-11）** / 清单外显式失败）· `context` 不持久化 = 上游同款 | B15F1 D-04 |
| `CompiledGraph.get_state` | 部分等价（**Y-02**：无快照返回 `None` vs 上游空 `StateSnapshot`） | B15F1 D-04 |
| `CompiledGraph.get_state_history` | 行为等价（排序 / `filter` / `before` / `limit` 对齐上游 · P-04 / P-05） | B15F1 D-04 |
| `CompiledGraph.update_state` | 部分等价（返回 `RunConfig` · `as_node` · `task_id` 已交付 · 分叉不污染原历史） | B16F1 D-01 |
| 时间旅行重放 / 分叉 | 部分等价（`invoke(None, snapshot.config)` + `update_state` + `Command(resume)` · 分叉追加同线程历史） | B16F1 D-01 |
| `OtlpExporter` | 不支持（无上游对应 / 自由设计；Upstream Parity 关系 = DIFF） | B21F1 D-1 |

## 证据与来源

- **上游版本口径**：新增 / 复核行与差分测试以 `langgraph 1.2.11` / `langchain-core 1.8.4` 为准；
  既有行保留原引用版本（如 `StateDict` 的 `1.2.19`）。每行 `路径:行号` 与声明版本一致。
- **差分场景**：覆盖映射落在 `tests/differential/test_differential.py` /
  `tests/differential/test_b15f1_state_parity.py` / `tests/differential/test_b16f1_time_travel_parity.py` /
  `tests/differential/test_b21f1_otlp_parity.py` / `tests/differential/test_b24f1_matrix_parity.py`
  的真实场景名；不得把 `G-xx` 直接当测试用例名。
- **Store 澄清（历史）**：Store 曾登记「协议等价 · v1 无实现（`compile(store=...)` 仅接受并
  warning）· `batch` 归 B31F1」——2026-12-13 B31F1 已交付实现（`InMemoryStore` + `SqliteStore` +
  `get_store()` 门面 11 + `Runtime.store` 注入 + `compile(store=)` 生效 + `batch` ops 细化；
  怪癖照抄）；旧口径为历史。B30F1 已补 async 六法与 `AsyncSqliteStore`。
- **证据锚点**：逐 feature 裁定 / 差分（D-nn）/ 偏离（X-nn）见 `specs/<feature>/`；人工验收记录见
  `harness/verification/<FEATURE>/manual-verification.md`；特性证明脚本与 HTML 报告见
  `harness/demo/features/`（本文件 `## 特性表`）。
- **B34F1 文档 / 示例 Feature（2026-12-18）**：本次按发起者要求精简本文件（删除过程性历史叙述，
  保留现行事实与可溯源锚点）并新增 `## 特性表`；零 `src/` 改动、零新增公开符号、零出站。
  交付：开发者文档 `docs/`（OverView / QuickStart / 指南 / 特性文档 / JSON schema）+ 19 个特性
  证明脚本（含 HTML 报告）+ 示例级图描述交换格式（B6F1 裁定 15 余量归并）+ GAP-4 示例级重建
  fan-out 5 键（仍不在 `stream(mode="tasks")` 内联描述符）。`get_subgraphs` 保持内部**不公开**
  （裁定 10 = Q2 A · B34F1 核对保持 · 公开面只有 `get_graph(xray=...)`）。
- **已撤销 / 登记口径**：`Y-01` / `Y-03` 已撤销（B1F1）；`Y-02` 保留为 DIFF（B15F1）；
  `Y-0n` 是本矩阵自造的全局登记号（与各 feature spec 的 `X-nn` 不同源）。
- **`COMPAT.md` / `THIRD_PARTY_NOTICES` MUST NOT 进入 wheel / sdist**（`harness/scripts/check_dist_purity.py`）。

## 维护规则

- 新增公开符号 / 兼容面 / 上游版本变化 ⇒ 同一个 feature 更新 `## API 兼容矩阵` 与
  `## v1 完结状态 / 交付总账`。
- `README.md` MUST 链接本文件（**绝对 GitHub URL**：
  `https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md`），MUST NOT 复制完整矩阵。
- G8 / G19 / G29 的取行源均为本文件的 `## API 兼容矩阵` 章节；门禁编号零新增。
- 新增开发者可见特性 ⇒ MUST 在 `## 特性表` 增加一行，并配齐 **一对一** 的证明脚本
  （`harness/demo/features/NN_*.py`）与开发者文档（`docs/features/NN_*.md`）；JSON 交换结构
  变更 ⇒ 同步 `docs/schemas/` 与对应证明脚本。
- `## 功能域对照（宏观）` 是汇总视图（不参与 G8 / G19）；变更时 MUST 与交付总账、机读段三者不矛盾。
