# freegraph 文档索引

> 面向开发者与 AI 编程助手（Claude Code / Codex / OpenCode / Cline 等）的官方文档。
> 全部为纯 Markdown，无隐藏格式；每个特性文档与 `harness/demo/features/` 下一个可运行
> 证明脚本一一对应，与根目录 [`COMPAT.md`](../COMPAT.md) 的「特性表」一一对应。
>
> README 语言版本（16 种）：简体中文（仓库根 `README.md`） · [English](../README.en.md) ·
> [日本語](../README.ja.md) · [繁體中文](../README.zh-TW.md) · [한국어](../README.ko.md) ·
> [Deutsch](../README.de.md) · [Français](../README.fr.md) · [Español](../README.es.md) ·
> [Português (Brasil)](../README.pt-BR.md) · [Русский](../README.ru.md) · [Polski](../README.pl.md) ·
> [Nederlands](../README.nl.md) · [Svenska](../README.sv.md) · [Türkçe](../README.tr.md) ·
> [العربية](../README.ar.md) · [فارسی](../README.fa.md)
> （`docs/` 正文当前以中文撰写；特性证明脚本与 schema 文档为语言中立素材。）

## 从这里开始

| 文档 | 读它了解 |
|---|---|
| [OverView.md](OverView.md) | freegraph 是什么、三条承诺、分层架构、特性全景、三大使用场景、不做什么 |
| [QuickStart.md](QuickStart.md) | 安装、最小图、状态 / 路由 / 持久化 / 流式 / 可视化 / 调试的最短路径 |

## 场景指南

| 指南 | 适用场景 |
|---|---|
| [guides/agent-loop.md](guides/agent-loop.md) | Agent Loop 开发：模型节点 + 工具节点 + 条件边 + 人工审批 + 持久化 |
| [guides/rpa-tooling.md](guides/rpa-tooling.md) | 可视化 RPA 工具开发：可靠编排内核、重试 / 超时 / 审批 / 回放 |
| [guides/workflow-ide.md](guides/workflow-ide.md) | 可视化工作流 IDE 开发：图结构、事件流、状态历史、trace 查询钩子 |

## 特性文档（与特性表 / 证明脚本一一对应）

| # | 特性文档 | 证明脚本（`harness/demo/features/`） |
|---|---|---|
| 1 | [01_graph_building.md](features/01_graph_building.md) 图构建与校验 | `01_graph_building.py` |
| 2 | [02_state_reducers.md](features/02_state_reducers.md) 状态与归约器 | `02_state_reducers.py` |
| 3 | [03_conditional_routing.md](features/03_conditional_routing.md) 条件路由 | `03_conditional_routing.py` |
| 4 | [04_streaming.md](features/04_streaming.md) 流式输出 | `04_streaming.py` |
| 5 | [05_checkpointing.md](features/05_checkpointing.md) 检查点与多会话 | `05_checkpointing.py` |
| 6 | [06_time_travel.md](features/06_time_travel.md) 时间旅行 | `06_time_travel.py` |
| 7 | [07_hitl.md](features/07_hitl.md) 人机协同（中断 / 恢复） | `07_hitl.py` |
| 8 | [08_command.md](features/08_command.md) Command 原语 | `08_command.py` |
| 9 | [09_fanout.md](features/09_fanout.md) Send 动态扇出 | `09_fanout.py` |
| 10 | [10_subgraphs.md](features/10_subgraphs.md) 子图与跨层 | `10_subgraphs.py` |
| 11 | [11_defer.md](features/11_defer.md) defer 全局收尾 | `11_defer.py` |
| 12 | [12_node_policies.md](features/12_node_policies.md) 节点策略 | `12_node_policies.py` |
| 13 | [13_runtime_context.md](features/13_runtime_context.md) Runtime 注入与上下文 | `13_runtime_context.py` |
| 14 | [14_store.md](features/14_store.md) Store 长期记忆 | `14_store.py` |
| 15 | [15_async.md](features/15_async.md) async 全套 | `15_async.py` |
| 16 | [16_observability.md](features/16_observability.md) 可观测性 | `16_observability.py` |
| 17 | [17_visualization.md](features/17_visualization.md) 图可视化 | `17_visualization.py` |
| 18 | [18_json_exchange.md](features/18_json_exchange.md) 图描述 JSON 交换格式 | `18_json_exchange.py` |
| 19 | [19_agent_loop.md](features/19_agent_loop.md) Agent 工具循环 | `19_agent_loop.py` |

运行全部证明脚本并生成汇总页：

```bash
python harness/demo/features/run_all.py
# 浏览器打开 harness/demo/features/out/INDEX.html
```

## 数据格式（JSON schema）

| 文档 | 内容 |
|---|---|
| [schemas/graph-exchange.md](schemas/graph-exchange.md) | 图描述交换格式（可编辑 JSON + 示例级反向构建 · B6F1 裁定 15 归并） |
| [schemas/event-stream.md](schemas/event-stream.md) | 流式事件 schema（7 mode / v2 信封 / v3 投影 / fan-out 5 键示例级重建） |
| [schemas/state-and-history.md](schemas/state-and-history.md) | 状态快照 / 历史 / 更新载荷的 JSON 形态 |
| [schemas/trace.md](schemas/trace.md) | trace / span 记录与 TraceQuery 的 JSON 形态 |

## 权威来源

- 兼容性逐符号矩阵与 v1 完结总账：[`COMPAT.md`](../COMPAT.md)
- 公开符号清单：`freegraph.graph`（门面 11 符号）与 `freegraph.contracts`（契约层 52 符号）
- 可观测性 / 渲染 / 持久化扩展包：`freegraph.observability` · `freegraph.rendering` · `freegraph.persistence`
