# Implementation Plan: B8F3 · `context` 独立通道 + `RunConfig` 运行期接线（alias 已移除）

> ⚠️ **2026-12-10 增量**：本 plan 已含增量修订节 **`# 2026-12-10 增量：context= 关键字
> 接线 + context_schema 校验 / coerce（L-7 / L-8）`**（文末）——增量轮以该节 + spec 的
> Session 2026-12-10 / 裁定 7…11 为准；基线节全部保留（拆分而不删）。

**Branch**: `b8f3-node-alias-context`（**未创建分支** —— 本仓库无 `.specify/extensions.yml`
⇒ 无 `before_plan` 钩子；既有 feature 同样在 `main` 上开发）
| **Date**: 2026-11-20 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/b8f3-node-alias-context/spec.md`

**Feature ID**: `B8F3`（M2 图定义与对外 API · **第 22 个** · 前置：**B7F3**；
承接 **B7F3 / B8F1 / B8F2 / B1F1 / B2F1**；本 feature 完成后 **M2 收口**）

> **范围提醒（2026-11-20 发起者拍板）**：C25 节点别名**正式作废**（不是「v1 暂不实现」的注记）；
> 编号**保留为历史墓碑、不复用**；C26/C27 **不重编号**；**active 契约清单 = C1–C24 + C26–C27**。
> 本 feature 只交付 `context` 独立通道（C21）与 `RunConfig` 运行期接线（C22）。
> alias 移除的跨 feature 修订属 **T-2…T-7 / R-1…R-7**，与本 feature 的实现同批交付。
> 宪法版本：**1.16.0（MINOR）**；changelog 必须同批更新。

---

## Summary

交付 freegraph 的**运行期上下文独立通道**：

| 交付物 | 语义 | 关键规则 |
|---|---|---|
| **`context` 来源** | `RunConfig.context`（C22）是唯一来源 | `invoke` / `stream` 共用 `resolve_config()`；**不新增** `context=` 关键字 |
| **运行期载体** | L2 私有 run-scoped `ContextVar` | 新私有模块 `_context.py`；`run_graph` 与 `StreamSession` 在运行入口绑定 / 复原 |
| **节点视图** | 标准节点入参 `state.context` | `context is None` ⇒ 精确 `dict`；非 `None` ⇒ 带只读 `.context` 的 `dict` 子类（映射内容仍可变） |
| **状态隔离** | `context` 不进状态 | 不进 channels / 归约 / `invoke` 终态 / `values` 载荷 / checkpoint |
| **路由隔离** | fresh 视图无 context | 路由第二参 `config` 可携带 `RunConfig.context`（原始 config） |
| **`Send` 边界** | `Send.arg` 为 `dict` 时同样包装 | 非 `dict` 的 `Send.arg` 原样传递，不承诺 `.context` |
| **alias 移除** | `add_node` 无 `alias`、`_NodeRecord` 无 `alias` | `add_node(..., alias=...)` ⇒ `TypeError`；C25 正式作废、编号保留不复用 |
| **契约修订** | C25 / B6F1 / B2F2 / B22F1 / B7F2 / B8F2 / 验收脚本 | C25 正式作废（active = C1–C24 + C26–C27；编号不复用）；历史文字保留；代码 / 签名 / 测试按「彻底移除」处理 |
| **差分场景** | D-137…D-144 | SAME 5 / DIFF 2 / STRICTER 1；上游缺席即 skip |
| **人工门禁** | `harness/verification/B8F3/manual-verification.md` | context / RunConfig / alias 移除实测 + T-1…T-7 追认 |

**技术方案（关键落点）**：

| 环节 | 落点 |
|---|---|
| 运行期上下文载体 | **新增** `src/freegraph/runtime/_context.py`（私有 · `__all__ = []`）· `ContextVar[Any]` + `bind_context()` / `get_context()` |
| 节点视图 | `_context.py` 的 `_ContextState(dict)`（只读 `.context`）+ `with_context(view)` / `with_context_arg(arg)` |
| 节点入参 | `superstep.py:784-800` 的 `_node_input`：`read_channels(...)` 后按需包装 |
| fan-out 入参 | `superstep.py:1328-1340`：`Send.arg` 为 `dict` 时按需包装；非 `dict` 原样 |
| invoke 绑定 | `superstep.py:2244` 的 `run_graph`：在 `bind_run(table)` 外层/同层绑定 `bind_context(run_config.context)` |
| stream 绑定 | `runtime/_stream.py:74-118` 的 `StreamSession.__enter__`：`bind_context(run_config.context)`；`__exit__` 复原 |
| RunConfig | **零改动**（`contracts/types.py:180-260` 九字段已含 `context`） |
| alias 移除（builder） | `_stategraph.py:83-89`（`_NodeRecord` 去掉 `alias`）· `:834-890`（`add_node` 去掉 `alias`） |
| alias 移除（文档） | `README.md:114` · `src/freegraph/contracts/graph.py:152` · `harness/demo/*` · 相关 specs |
| 零新增公开面 | `freegraph.runtime.__all__` 仍 **23**；L1 / L3 符号集不变；无新依赖 |

**零新增**：运行时依赖 · 公开 L2 符号 · 错误类型 · 新公开关键字。
**破冻结面**：T-1（C4 注记）+ T-2…T-7（C25 移除 / B6F1 / B2F2 / B22F1 / 验收脚本 / alias 交接注记）
⇒ 并入**唯一一次**追认。

---

## Technical Context

**Language/Version**: Python **≥ 3.11**（`requires-python = ">=3.11"`）；
允许 `contextvars` / `dataclasses` / `collections.abc` / `typing`。
**MUST NOT** 使用 3.12+ 的 `TypeAliasType` / `override` / `TypeIs` / PEP 695 `type`。

**Primary Dependencies**: **运行时零第三方依赖**（`dependencies = []`）。
开发期：`pytest`（既有 `dev`）· 差分：`langgraph==1.2.11`（既有 `differential` 组）。
`pyproject.toml` **零改动** ⇒ G3 / G21 / G22 / G23 恒绿。

**Storage**: N/A（`context` **不持久化**；checkpoint 归 B14F1）。
**Testing**: pytest —— `tests/facade/`（公开 `invoke` / `stream` / `RunConfig` 行为）·
`tests/runtime/`（L2 `_node_input` / contextvar / 路由视图 / fan-out 边界）·
`tests/differential/parity_probe.py`（D-137…D-144）·
`tests/runtime/test_acceptance_script.py`（验收脚本真跑）。

**Target Platform**: Linux / macOS / Windows · CPython 3.11+ · 零出站。
**Project Type**: library（发行名 = 导入名 = `freegraph`）。

**Performance Goals**: **N/A（不设墙钟预算）** —— context 绑定 / 视图包装均为 O(1)；
不引入 I/O / 网络 / 线程。MUST NOT 用耗时做断言（CI 假红）。

**Constraints**（主要来自 spec 的 MUST 条目）：

| 约束 | spec 条目 |
|---|---|
| 只依赖标准库；MUST NOT import `langchain*` / `langgraph*` / `langsmith` | FR-017 |
| 零出站 / 零环境变量 / 导入无副作用 | FR-017 · SC-008 |
| `context` 只来自 `RunConfig.context`；不新增 `invoke/stream(context=...)` | FR-002 · SC-001 |
| `context` 不进状态 / 归约 / `invoke` 终态 / `values` 载荷 / checkpoint | FR-003 · SC-001 |
| 节点经 `getattr(state, "context", None)` 读到同一对象 | FR-004 · SC-001 |
| `context is None` ⇒ 精确 `dict`；非 `None` ⇒ 带只读 `.context` 的 `dict` 子类（映射内容仍可变） | FR-005 · SC-006 |
| 路由 fresh 视图无 context；第二参 `config` 可携带 `RunConfig.context` | FR-006 · SC-005 |
| `context` 不塞 `configurable`、不从 `configurable["context"]` 读取 | FR-007 · SC-003 |
| `invoke` / `stream` 同一套解析；不跨运行泄漏 | FR-008 |
| 不实现 `context_schema`；不持久化 `context` | FR-009 |
| 独立 run-scoped 私有载体；不改 `run_graph` / `run_super_step` / `run_super_steps` / `_stream_tick` 签名；零新增公开 L2 入口 | FR-010 |
| `add_node` 无 `alias`；`_NodeRecord` / `_BuilderSpec` 无 `alias` | FR-011 / FR-012 · SC-004 |
| C25 正式作废；active = C1–C24 + C26–C27；stream / 图导出 / `PregelTask.name` 只用内部节点名 | FR-013 / FR-014 · SC-004 |
| C25 用例 / README / 测试移除；C21 软断言升级为硬断言 | FR-015 / FR-020 · SC-009 / SC-010 |
| C4 / C6 / C8 / C11 不破坏；无 context 时 `type(state) is dict` 逐字不变 | FR-019 · SC-006 |
| 契约修订按 T-2…T-7；C25 正式作废、编号不复用 | FR-022 · SC-012 |
| 差分 D-137…D-144 · 上游缺席即 skip | SC-007 |
| 新源文件署名头 + docstring 首语句 | 宪法原则 X · G30 |
| 人工验证五段式 + 追认文字 | 宪法原则 V · SC-011 |

> **无 NEEDS CLARIFICATION**：`context` 的上游形态（`context=` + `Runtime.context`）已实测；
> freegraph 的 `RunConfig.context` / `state.context` 是已登记的 **X-1**；alias 已由用户
> 2026-11-20 明确移除。所有未知点均已在 spec 的 Clarifications / Assumptions 收敛。

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 宪法条款 | 门禁化落点 | 状态 |
|---|---|---|
| 原则 I（零 LangSmith / 零出站 / 零环境变量） | FR-017 · G24 / G26 / G27 / G4 | 通过 |
| 原则 II（零 LangChain · 状态语义等价） | 零新增依赖 · C4 / C6 / C8 / C11 · P-01…P-11 · D-137…D-144 | 通过 |
| 原则 III（验收契约优先 · `target.py` 只读） | `target.py` **零改动**；验收走 `graph_core.py` / `acceptance.py` | 通过 |
| 原则 IV（可诊断性 · 可视化不阻断） | `context` 不进入事件 / 状态；既有 stream / graph export 零影响 | 通过 |
| 原则 V（人工验收） | `harness/verification/B8F3/manual-verification.md` + T-1…T-7 追认 | 通过（计划交付） |
| 原则 VI（规格驱动 · 判据级覆盖） | spec FR-001…FR-022 / SC-001…SC-012 · tasks 追溯 | 通过（plan/tasks 落地） |
| 原则 VII（职责边界 · C21 / C22 / C25） | C21 / C22 接线；C25 **正式作废**（active 清单 C1–C24 + C26–C27；编号不复用）；宪法 **1.16.0 MINOR + changelog**（T-2） | 通过（T-2 已前移到 Setup；宪法 1.16.0 + changelog） |
| 原则 VIII（证据与术语） | `research.md` E-01…E-05 + 上游 `路径:行号`；无推测 | 通过 |
| 原则 IX（许可证 / 商标） | 零新增依赖 ⇒ `THIRD_PARTY_NOTICES` 零变更 | 通过 |
| 原则 X（署名头 / 文档） | 新私有模块带署名头；README / API 矩阵同步 | 通过 |
| 原则 XI（上游优先） | `context` 形态登记 X-1；alias 移除与上游「无 alias」一致；alias 传参失败信号 STRICTER（X-3） | 通过 |
| 原则 XII（最优设计 / 零重复载体） | 单一 `ContextVar` 载体 + 单一 `_ContextState` 视图；不把 context 塞进 channels / configurable | 通过 |
| 立项书 ARCH-1（L3 只依赖 L1 / L2） | `_context.py` 属 L2 私有；L3 只经既有公开入口消费 | 通过 |
| 运行时基线（3.11 · typing 上限） | Technical Context 逐项 ≤ 3.11 · G9 | 通过 |
| 依赖白名单 / 黑名单 | 零新增运行时依赖 | 通过 |
| 跨 feature 承接（v1.8.0） | H-1…H-5；W-1…W-4 撤回；D-1…D-4 | 通过（**T-1…T-7**） |
| 质量门禁 3 / 4 / 5 | C4 回归保持；`target.py` 不可达（PNG 属 B23F1）；人工验证记录 | 通过 |
| 发布门禁 | 不接入（B24F1）；新增代码在 `src/` · 零依赖 | 通过 |

### 登记项 G-1（**唯一一次追认** · T-1…T-7 共用）

**依据**：宪法 v1.8.0「破冻结面的三条」——① 回溯修订（契约 + spec + 冻结断言，
**保留历史 / 拆分而不删**）② 上游对照表写明「上游有 ⇒ freegraph 原先缺」或
「上游无 ⇒ 自研区」③ 发起者追认（落 `harness/verification/B8F3/manual-verification.md`，
**未追认前 MUST NOT 合入**）⇒ 追认次数每 feature **≤ 1 次**。

| # | 冻结面 | 处置 | 追认 |
|---|---|---|---|
| **T-1** | B5F2 / B7F1 的 C4「节点入参是普通 `dict`」 | **只补注记**：无 context ⇒ 精确 `dict`；有 context ⇒ 带只读 `.context` 的 `dict` 子类，映射内容仍可变、映射语义不变 | 并入 G-1 |
| **T-2** | C25（节点别名）· Q8 active 清单 / 宪法 / 立项书 §5.2 / §5.3 / §9.2 / 宪法 changelog | **正式移除**：C25 从 active 清单移除、编号保留不复用；C26/C27 不重编号；宪法 1.16.0 + changelog；立项书 B8F3 行改为 C21/C22；未来 alias 使用新编号（如 C28） | 并入 G-1 |
| **T-3** | B6F1 `add_node(alias=)` / `_NodeRecord.alias` | **移除**：参数 / 字段 / 测试 / 合同同步 | 并入 G-1 |
| **T-4** | B2F2 门面 `add_node(..., alias=None)` / 兼容矩阵 | **移除**：签名 / 矩阵 / research / checklist 同步 | 并入 G-1 |
| **T-5** | B22F1「别名归 B8F3 / v1 不解析」注记 | **只补注记**：别名已移除；图导出 `name == id` 不变 | 并入 G-1 |
| **T-6** | 验收脚本 / README / 测试的 C25 用例 | **移除**：`case_node_alias` / C25 软断言行 / 相关断言 | 并入 G-1 |
| **T-7** | B6F1 / B7F2 / B8F2 的 alias 交接注记 | **撤回 / 收缩**：B8F2 D-1 收缩为「只用内部节点名」 | 并入 G-1 |

---

## Project Structure

### Documentation (this feature)

```text
specs/b8f3-node-alias-context/
├── plan.md                         # 本文件
├── spec.md                         # 权威 spec（alias 已移除）
├── research.md                     # Phase 0：决策 + 上游实测 + 代码锚点
├── data-model.md                   # Phase 1：实体 / 不变量 / 生命周期
├── quickstart.md                   # Phase 1：可执行验证指南
├── contracts/
│   ├── context-channel-contract.md # C21 / C22 运行期接线契约
│   ├── alias-removal-contract.md   # alias 移除的签名 / 字段 / 失败信号
│   └── upstream-parity.md          # P / E / D / X / T 对照
├── checklists/requirements.md      # 规格质量清单
└── tasks.md                        # Phase 2 输出（/speckit.tasks 生成，本命令不创建）
```

### Source Code (repository root)

```text
src/freegraph/
├── _stategraph.py                  # 移除 _NodeRecord.alias / add_node(alias=)
├── graph.py                        # 门面导出；无签名改动
├── contracts/
│   ├── types.py                    # RunConfig 九字段（零改动）
│   ├── graph.py                    # Node 文档去掉 C25 引用
│   └── protocols.py                # 无签名改动
├── runtime/
│   ├── _context.py                 # 新增：ContextVar + _ContextState + bind/get
│   ├── _stream.py                  # StreamSession 绑定 / 复原 context
│   ├── superstep.py                # _node_input 包装；run_graph 绑定；fan-out 边界
│   ├── _stream_context.py          # 既有流式上下文；不改
│   └── __init__.py                 # 公开 23 符号不变
└── ...

tests/
├── facade/
│   ├── test_context_channel.py     # 新增：公开 invoke / stream / RunConfig
│   ├── test_stategraph_builder.py  # 改：alias 移除 / TypeError / 无 alias 字段
│   └── ...
├── runtime/
│   ├── test_context_channel.py     # 新增：L2 _node_input / route / fan-out / C4
│   ├── test_acceptance_script.py   # 改：README 不再保留 C25；C21 硬断言
│   ├── test_context_manual_record_guard.py # 新增：人工记录守卫（T039）
│   └── ...
├── contracts/
│   ├── test_graph.py               # Node.name 是展示名，不是 C25 别名（不变）
│   └── test_c25_retirement.py      # 新增：C25 正式作废守卫（T038）
└── differential/
    └── parity_probe.py             # 移除 D-74 alias；新增 D-137…D-144

harness/
├── demo/
│   ├── graph_core.py               # 删 case_node_alias；C21 soft -> check
│   ├── README.md                   # 删 C25 软断言行 / A10；更新覆盖 C1–C24
│   └── acceptance.py               # 更新 core 覆盖描述
└── verification/
    └── B8F3/manual-verification.md # 新增：实测 + 零出站 + T-1…T-7 追认

README.md                           # 删 StateGraph 行的 alias / C25
```

**Structure Decision**：单项目库（`src/` + `tests/` + `harness/`）；L3 → L2 → L1 方向不变；
`_context.py` 是 **L2 私有模块**（`__all__ = []`），不进入 `freegraph.runtime.__all__`；
无新子包 / 无新公开模块。

---

## Complexity Tracking

| 复杂度 | 为什么需要 | 更简单的替代为什么被拒绝 |
|---|---|---|
| 新增 L2 私有 `_context.py` | `context` 必须同时服务 `invoke` 与 `stream`，且不能进入状态 / `RunConfig.configurable` | 复用 `_stream_context.py`（流式专用）⇒ invoke 不经过它；复用 `configurable` ⇒ 违反 C21 / 拖回 `langchain-core` |
| 新增 `_ContextState(dict)` | 提示词已冻结 `getattr(state, "context", None)`，同时 C4 要求无 context 时精确 `dict` | 把 `context` 放进状态字典 ⇒ 破坏 schema / 归约 / C4；把 state 换成非 dict 包装 ⇒ 破坏 C4 |
| `Send.arg` 的 dict / 非 dict 边界 | `Send.arg` 是任意对象；只有 dict 能安全附加 `.context` | 包装所有对象 ⇒ 改变用户对象类型 / 身份；完全不包装 ⇒ dict 形态的 fan-out 失去 context |
| C25 移除的跨 feature 修订（T-2…T-7） | 用户明确判断 alias 无真实收益，要求彻底移除；保留 no-op 会误导 | 保留 no-op 关键字 ⇒ 用户以为可用；保留 alias 语义 ⇒ 继续维护无收益的命名空间 |

---

## Phase 0: Outline & Research

**输出**：[research.md](./research.md)

已解决的关键未知点（无 `NEEDS CLARIFICATION`）：

| # | 未知点 | 决策 |
|---|---|---|
| 1 | `context` 的运行期载体 | 新 L2 私有 `ContextVar`（`_context.py`）；`run_graph` / `StreamSession` 绑定 |
| 2 | 节点如何读到 context | 标准节点入参包装为带只读 `.context` 的 `dict` 子类；`context is None` 时保持精确 `dict` |
| 3 | 路由是否能看到 context | fresh 状态视图不能；第二参 `config` 可携带 `RunConfig.context` |
| 4 | `Send.arg` 的 context | `dict` ⇒ 包装；非 `dict` ⇒ 原样（v1 边界） |
| 5 | alias 移除后的失败信号 | `add_node(alias=...)` ⇒ `TypeError`；不静默忽略 |
| 6 | C25 历史文字 | 保留 + 注记「正式作废、编号不复用」；不删除历史 |
| 7 | 是否新增公开面 | 否；`runtime.__all__` 23 不变；无新依赖 |
| 8 | 测试策略 | facade + runtime + differential + demo/acceptance + manual |

**上游实测**：E-01（alias 静默忽略）· E-02（`Runtime.context`）· E-03（updates 内部名）·
E-04（图导出内部名）· E-05（路由视图无 context）。详见 [research.md](./research.md) §2。

---

## Phase 1: Design & Contracts

**输出**：[data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

### 1. 数据模型

- `RunConfig`：九字段不变；`context` 是唯一来源。
- `_ContextState(dict)`：只读 `.context`；映射内容 == 稀疏状态；不出现 `"context"` 键。
- `_CONTEXT`：L2 私有 `ContextVar[Any]`，默认 `None`。
- `_NodeRecord`：去掉 `alias`；保留 `name` / `action` / `defer` / `metadata` / `destinations`。
- `add_node`：去掉 keyword-only `alias`；其余参数不变。
- `Node.name`：图展示字段，**不是** C25 别名；保持现状。

### 2. 契约

| 契约 | 内容 |
|---|---|
| [context-channel-contract.md](./contracts/context-channel-contract.md) | 来源 / 节点视图 / 路由 / invoke / stream / 生命周期 / 禁止行为 |
| [alias-removal-contract.md](./contracts/alias-removal-contract.md) | `add_node` 签名 / `_NodeRecord` 字段 / 失败信号 / 不变量 / 受影响面 |
| [upstream-parity.md](./contracts/upstream-parity.md) | P-01…P-11 / E-01…E-05 / D-137…D-144 / X-1…X-3 / T-1…T-7 |

### 3. Quickstart

[quickstart.md](./quickstart.md) 提供：定向 pytest、全量 pytest、demo / acceptance、
差分场景、人工验证、零出站检查、alias 移除检查。

---

## Work Breakdown（供 `/speckit.tasks` 拆解）

> 本命令不创建 `tasks.md`；以下分组是任务拆解的输入。

### Phase A：契约修订（T-1…T-7 / R-1…R-7）

- A0：**正式修订宪法 1.16.0（MINOR）+ constitution-changelog v1.16.0 + `harness/prompts/init_constitution.md` 同步**：C25 从 active 清单移除、编号不复用、C26/C27 不重编号。
- A1：Q8 active 清单 + C25 墓碑；立项书 §5.2 B8F3 行 / §5.3 C25 行 / §9.2 graph_core / 架构图同步。
- A2：B6F1 契约 / data-model / spec 去掉 `alias`；撤回 D-3。
- A3：B2F2 门面 / 兼容矩阵 / research / checklist 去掉 `alias`。
- A4：B22F1 图导出注记去掉「别名归 B8F3」；保持 `name == id`。
- A5：B7F2 / B8F2 的 alias 交接注记撤回 / 收缩。
- A6：README / demo / acceptance / 测试的 C25 引用清理。

### Phase B：alias 移除（代码）

- B1：`_NodeRecord` 去掉 `alias`；`add_node` 去掉 `alias`。
- B2：确认 `add_node(alias=...)` 抛 `TypeError`，失败不修改构建器状态。
- B3：`contracts/graph.py` 的 `Node` 文档去掉 C25 引用（保留 `Node.name` 展示语义）。
- B4：更新 `tests/facade/test_stategraph_builder.py`（alias 移除 / 其余记录不变）。
- B5：移除 `tests/differential/parity_probe.py` 的 D-74 alias 场景。
- B6：`harness/demo/graph_core.py` / README / `acceptance.py` / `test_acceptance_script.py`
  清理 C25；C21 软断言升级为硬断言。

### Phase C：context 载体与节点视图

- C1：新增 `runtime/_context.py`（`ContextVar` / `bind_context` / `get_context` / `_ContextState` / `with_context` / `with_context_arg`）。
- C2：`_node_input` 包装标准节点入参。
- C3：`_run_round` 包装 `dict` 形态的 `Send.arg`；非 `dict` 原样。
- C4：`run_graph` 绑定 / 复原 context（invoke 路径）。
- C5：`StreamSession` 绑定 / 复原 context（stream 路径）。
- C6：确认路由 fresh 视图不包装；第二参 `config` 仍为原始 config。

### Phase D：context 测试

- D1：`tests/facade/test_context_channel.py`：invoke / stream / RunConfig / 无 `context=` 关键字。
- D2：`tests/runtime/test_context_channel.py`：`_node_input` / C4 / route / fan-out / 生命周期。
- D3：C4 回归：无 context ⇒ `type(state) is dict`；有 context ⇒ `isinstance` + 映射相等。
- D4：`tests/differential/parity_probe.py` 新增 D-137…D-144。
- D5：确认既有 `tests/runtime/test_conditional_edges.py:918`（路由视图无 context）保持绿。

### Phase E：验收 / 文档 / 人工门禁

- E1：`harness/demo/graph_core.py` C21 `soft(...)` ⇒ `check(...)` / `eq(...)`。
- E2：`harness/demo/acceptance.py` core 套件真跑通过。
- E3：`harness/verification/B8F3/manual-verification.md`（五段式 + 实测输出 + 零出站 + T-1…T-7 追认）。
- E4：README 兼容矩阵 / demo README 覆盖描述同步。
- E5：全量 pytest + 依赖门禁 + 零出站门禁。

---

## Pre-registered Red List（实施时逐条核对）

> 预登记依据 = 代码 / 文档 grep 实测；实施后 MUST 逐条归因，**MUST NOT** 只凭本表追认。

| # | 位置 | 预期变化 | 处置 |
|---|---|---|---|
| RD-01 | `tests/facade/test_stategraph_builder.py:61-77` | `record.alias` / `add_node(alias=)` | 改为 `TypeError` + 无 `alias` 字段；`defer` / `metadata` / 单 callable 断言保留 |
| RD-02 | `tests/differential/parity_probe.py:4139-4162,4220` | D-74 alias 场景 | 移除；D-142 在新 context 组覆盖「alias 传参 ⇒ TypeError」 |
| RD-03 | `tests/runtime/test_acceptance_script.py:59-65` | README「保留 C25」+ `当前一处` 断言 | 改为「C25 已移除」并同步 `当前一处`；新增 C21 硬断言检查 |
| RD-04 | `harness/demo/README.md:25,70,83` | C1–C25 / C25 软断言 / A10 行 | 改为 C1–C24；删除 C25 / A10 行；更新「软断言」段 |
| RD-05 | `harness/demo/acceptance.py:70` | `C1–C25` 描述 | 改为 `C1–C24` |
| RD-06 | `harness/demo/graph_core.py:31,563-602,660` | alias 头注释 / `case_node_alias` / `main` 注册 | 删除；C21 段改为硬断言 |
| RD-07 | `README.md:114` | `add_node(... alias=None ...)` / C25 | 删除 alias / C25；其余兼容矩阵不变 |
| RD-08 | `src/freegraph/contracts/graph.py:152` | `Node` 文档「C13 / C25」 | 改为 C13；注明 `Node.name` 是展示名，不是 C25 别名 |
| RD-09 | `tests/runtime/test_superstep_contract.py:204-227` | I-1 `type(state) is dict` | **保持绿**（无 context 时精确 dict） |
| RD-10 | `tests/runtime/test_conditional_edges.py:918` | 路由视图无 context | **保持绿**（不包装 route view） |
| RD-11 | `tests/contracts/test_types.py:350,364` | `RunConfig.context` | **保持绿**（字段零改动） |
| RD-12 | `harness/demo/graph_core.py` C21 段 | `soft(...)` | 改 `check(...)` / `eq(...)`；C21 真绿 |

**MUST NOT 变红**：`harness/demo/target.py`（只读基准）· `tests/differential/test_differential.py`
（B5F2 线性替身）· C4 / C6 / C8 / C11 既有回归 · `freegraph.runtime.__all__` 23 符号。

---

## Risks & Mitigations

| 风险 | 缓解 |
|---|---|
| `dict` 子类改变节点入参的 `type`，误伤 `type(state) is dict` 断言 | 仅在 `context is not None` 时包装；无 context 保持精确 `dict`；新增 C4 回归双断言 |
| `context` 泄漏到状态 / `values` / invoke 终态 | 只在 `_node_input` 包装视图；`_full_state` / channels / reducers 零改动；测试断言键集 |
| `context` 跨运行泄漏（contextvar 未复原） | `bind_context` 用 token + `finally` 复原；`run_graph` / `StreamSession` 两侧测试连续两次运行 |
| `Send.arg` 非 dict 无法附加 `.context` | 明确 v1 边界：只对 `dict` 包装；非 dict 原样；差分 / 单测覆盖 |
| alias 移除波及大量测试 / 文档 | 先做 T-2…T-7 文档修订，再改代码；按 RD-01…RD-12 逐条归因；不删除历史事实。C25 采用**墓碑式移除**：编号保留不复用、C26/C27 不重编号，避免改写已发布事实。 |
| 路由第二参 `config` 与 fresh 视图混淆 | 契约写死：fresh 视图无 context；第二参是原始 config；测试分别断言 |
| 契约修订未追认就合入 | T-1…T-7 追认文字落 `harness/verification/B8F3/manual-verification.md`；CI/人工门禁 |

---

## Baseline

- **测试收集（2026-11-20）**：`1742 tests collected`（`pytest --collect-only -q`）。
- **实施前 MUST**：记录 `pytest -q` 的真实 passed / skipped / failed / 耗时；实施后逐条归因
  RD-01…RD-12。**MUST NOT** 以本 plan 的收集数替代真实绿基线。

---

## Phase 1 Re-check（设计后）

| 宪法条款 | 复检结果 |
|---|---|
| I / II（零依赖 / 零出站） | `_context.py` 只用 `contextvars` / `collections.abc` / `typing`；零新增依赖 |
| III（target.py 只读） | 零改动 |
| IV（可诊断性） | context 不进入 stream 事件 / 图导出；既有诊断面零回归 |
| V（人工验收） | manual-verification 计划已列 |
| VI（规格驱动） | 本 plan + data-model + contracts + quickstart 与 spec FR/SC 一一对应 |
| VII（C21 / C22 / C25） | C21 / C22 接线；C25 **正式作废**（active = C1–C24 + C26–C27；编号不复用）+ 宪法 1.16.0 + changelog（T-2） |
| VIII（证据） | research 的 E-01…E-05 与上游 `路径:行号` 可复核 |
| IX / X（许可证 / 署名） | 零新增依赖；新文件带署名头 |
| XI（上游优先） | context 形态 X-1；alias 移除与上游无 alias 一致；alias 传参 STRICTER X-3 |
| XII（最优设计） | 单一 contextvar + 单一视图；不重复载体 |
| ARCH-1 | L3 → L2 → L1；`_context.py` 私有 |
| 冻结面 | T-1…T-7 已登记，唯一一次追认 |

---

# 2026-12-10 增量：`context=` 关键字接线 + `context_schema` 校验 / coerce（L-7 / L-8 · 串行步 12）

> **性质**：**增量修订**（拆分而不删）—— 上文 2026-11-20 基线**全部保留**（核心已交付：
> C21 / C22 · tasks 43/43 · 追认 2026-11-20 / 2026-11-26 已签署）；本节只**新增 / 订正**
> 增量部分。**冲突时以 spec 的 Session 2026-12-10 + 增量裁定 7…11 为准**
> （FR-023…FR-027 / SC-013…SC-016 / D-153…D-157 / T-8…T-10 · P-12 / P-13）。
> **编号防撞名**：增量红点 = **RD-13…RD-21**（续基线 RD-01…RD-12 · RD-20 / RD-21 为
> tasks 轮补登记 · 2026-12-10 analyze）· 增量任务分组 = **Phase 9…16**（= IF-0…IF-8
> 的 tasks 展开 · 2026-12-10 analyze 订正；早期草稿曾称 "Phase F…H"）· 增量追认包 =
> **G-2**（基线 G-1 已签署、不动）· 增量风险 = **IR-#**（基线风险表不动）。

## 增量 Summary

| 交付物 | 语义 | 关键规则 |
|---|---|---|
| **`context=` 关键字** | `invoke` / `stream` 各加 keyword-only `context=None`（裁定 7 · 上游同款 `main.py:3783-3843` / `:2616-2660`） | additive · 既有调用零变化；落**既有** run-scoped 载体；FR-003 / 007 / 008 / 010 判据逐字不变 |
| **数据源合并** | **关键字优先 · `RunConfig.context` 兜底 · 不报错**（裁定 9 · L-7 生效条件原文） | 门面层 `resolve_config`（只读）+ `dataclasses.replace` 替换 config；L2 零改动 |
| **`context_schema` 激活** | `StateGraph.__init__` 第二位置参数从「接受即丢弃」变 active（FR-025 · 上游同款 `graph/state.py:216-224`） | 传输 = `_BuilderSpec` 增字段（`CompiledGraph` 持有面 12 键不动）；`config_schema` 弃用兼容**不接** |
| **coerce 四分支** | 运行入口「先合并 → 再 coerce → 落既有 `bind_context`」（FR-026 · 上游 `_coerce_context` `:4337-4365` 逐条对齐） | BaseModel **鸭子类型**检测（`model_fields` · 裁定 8）· dataclass `is_dataclass` · TypedDict / 非 dict 透传 · **失败 = 原异常直达**（E-07 实测） |
| **零回归** | 接管条件 = `context is not None or schema is not None`；皆假 ⇒ config 逐字节原样（D-15） | SC-013 零回归判据的**构造性证明**；既有测试（无 schema 图）不接触新路径 |
| **零新增面** | 符号集零变化：门面 10 / 契约层 29 / runtime 32 / 持有面 12 键 / 机读段 35 行 | `coerce_context` 是 `_context.py` 私有函数（`__all__` 仍 `[]`）；`context=` 是参数不是符号 |
| **追认包 G-2** | T-8…T-10（B7F3 契约 §1 签名冻结 / facade 快照与纯度守卫 / 验收登记面）| **新一轮独立额度**（B7F3 增量轮先例 · 裁定 11）· 发起者签署一次 · 落验收轮 |
| **差分场景** | D-153…D-157（值等价 × 2 + coerce × 3）| 判词全 SAME ⇒ 总分布 13 条 = SAME 11 / DIFF 1 / STRICTER 1 |

**技术方案（增量关键落点 · 依据 = [research.md](./research.md) §7 D-11…D-16）**：

| 环节 | 落点 |
|---|---|
| 关键字形参 | `_stategraph.py:727`（invoke）/ `:788`（stream）各加 `*, ..., context=None` |
| 合并 + coerce + 替换 | 门面 `_stategraph.py`：接管条件成立时 `rc = resolve_config(config)` → `merged = coerce_context(schema, 关键字 or rc.context)` → `config = dataclasses.replace(rc, context=merged)`；否则原样 |
| schema 保存 / 传输 | `StateGraph.__init__`（`:1094-1105`）保存 → `_BuilderSpec`（`:162-169`）增 `context_schema: Any = None` → `_build_spec`（`:1375-`）写入 → `CompiledGraph` 经 `_builder_spec` 读取 |
| coerce 纯函数 | `runtime/_context.py` 新增 `coerce_context(schema, value)`（私有 · `__all__` 仍 `[]` · 门面 import 有先例：`observability._inject`） |
| L1 协议注解 | `contracts/protocols.py:348-361` 增 `context` 关键字（T-8 · additive） |
| L2 执行内核 | **零改动**——`run_graph`（`superstep.py:2661`）/ `StreamSession`（`_stream.py:105`）的 `bind_context(run_config.context)` 自动拾取合并值；`GraphSpec`（构造签名冻结）/ `StreamSession` / `bind_context` 全部不动 |
| RunConfig / 载体 / 视图 | **零改动**（`_CONTEXT` / `_ContextState` / `with_context` 原样服务合并后的值） |

## 增量 Technical Context（与基线的差异）

- **语言 / 依赖**：不变——Python ≥ 3.11 · 运行时零第三方依赖；新增使用
  `dataclasses.is_dataclass` / `dataclasses.replace`（均标准库）；**MUST NOT** import
  pydantic（鸭子类型检测 · 裁定 8 · 守卫测试扫源码）。
- **测试增量**（⚠️ 2026-12-10 analyze 轮订正 · 以 tasks 为准）：
  `tests/facade/test_context_channel.py`（**翻转 1 个既有测试** RD-13 + 新增关键字 /
  合并 / 优先级组 · T050）· `tests/facade/test_context_schema_coercion.py`（新增：
  schema **保存与传输**组 · T046）· `tests/runtime/test_context_coerce.py`（新增：
  coerce **四分支 + 失败信号 + import 扫描守卫** · T048）·
  `tests/differential/parity_probe.py`（D-153…D-157 独立场景组 + D-138 判词修订
  RD-20 · T056）· `tests/differential/test_parity_probe.py`（分布断言更新 RD-21 +
  新组判词测试 · T057）· `tests/facade/test_api_snapshot.py`（快照更新 · T-9 · T055）。
- **基线**：实施前 MUST 记录 `pytest -q` 真实绿基线（基线节同款要求）。

## 增量 Constitution Check

| 宪法条款 | 门禁化落点 | 状态 |
|---|---|---|
| 原则 I / II（零依赖 / 零出站） | `coerce_context` 只用标准库（`dataclasses.is_dataclass`）；pydantic 仅鸭子检测、MUST NOT import（守卫扫描）；关键字路径零 I/O | 通过 |
| 原则 V（人工验收） | manual-verification **增量节**：关键字 / coerce / 优先级实测 + T-8…T-10 签署（验收轮） | 通过（计划交付） |
| 原则 VI（判据级覆盖） | SC-013…SC-016 各挂测试任务（Phase 9…16 拆解输入）；SC-016 的文档守卫断言安排在记录写就之后（v1.13.0） | 通过（tasks 落地） |
| 原则 VIII（拆分而不删） | FR-002 / FR-009 / H-1 / Assumptions / Out of Scope / 契约 §0/§1.1/§6/§8 / invoke docstring 全部「原文保留 + 增补注记」 | 通过（spec 已落 · 契约本批落） |
| 原则 XI（上游优先） | 关键字形态 / coerce 四分支 / 失败信号 / 参数位置全部照抄上游（`:3783-3843` / `:2616-2660` / `:4337-4365` / `:216-224` · 2026-12-10 重核 · E-06…E-08b 实测）；三态标注双侧一致（P-03 / P-12 / P-13 / D-138 / D-153…157） | 通过 |
| 原则 XII（最优设计 / 零重复载体） | 单一 `ContextVar` 载体不变；coerce 归位唯一载体模块 `_context.py`；合并经既有 `RunConfig.context` 字段、**不新增旗标 / 第二条通道**（D-12 被否备选的判据） | 通过 |
| 冻结面三条 | **G-2 = T-8…T-10**（新一轮 · 独立额度 · 裁定 11）：① 冻结断言实测化清单（research §8.4 + 下节 RD-13…RD-21）② 回溯修订「保留历史 + 注记」③ 发起者签署一次（验收轮） | 通过（登记完成 · 签署待验收轮） |
| ARCH-1 | 门面 import `runtime._context`（私有跨层有先例 `observability._inject`）；L2 反向零依赖门面 | 通过 |
| 符号集零变化 | 门面 10 / 契约层 29 / runtime 32 / 持有面 12 键 / 机读段 35 行——全部不动（义务 ③ 已重核 ✓）；若实现轮发现需新增公开符号 ⇒ MUST 升级问发起者 | 通过 |

### 登记项 G-2（**新一轮追认** · T-8…T-10 共用 · 裁定 11）

> 依据 = B7F3 增量轮先例（2026-12-09 · 方案 A · 「增量轮 = 独立闭环 = 独立额度」·
> 已登记其 §9.5.3 待宪法修订）。基线 G-1（T-1…T-7）已签署、**不动**。
> 明细表见 spec §5-增量；此处只登记 plan 侧执行序：**先代码 + 测试 → 再冻结面注记 →
> 最后验收轮签署**；未签署前 MUST NOT 合入。

## 增量 Project Structure（新增 / 修改 / 核对）

```text
src/freegraph/
├── _stategraph.py                  # 改：invoke/stream 关键字 + 接管路径；StateGraph 保存
│                                   #     schema；_BuilderSpec 增字段；docstring 注记（T-8）
├── contracts/
│   ├── protocols.py                # 改：L1 invoke/stream 注解增 context（T-8 · additive）
│   └── types.py                    # 核对：RunConfig 零改动
└── runtime/
    └── _context.py                 # 改：新增私有纯函数 coerce_context（__all__ 仍 []）

tests/
├── facade/
│   ├── test_context_channel.py     # 改：翻转 RD-13 + 新增关键字 / 合并 / 优先级组（T050）
│   ├── test_context_schema_coercion.py  # 新增：schema 保存与传输组（T046 · 带署名头）
│   ├── test_api_snapshot.py        # 改：快照更新入口（T-9 · T055）
│   └── test_invoke_purity.py       # 核对：逐字不变且保持绿（T-9）
├── runtime/
│   └── test_context_coerce.py      # 新增：coerce 四分支 + 失败信号 + import 守卫（T048 · 带署名头）
└── differential/
    ├── parity_probe.py             # 改：D-153…D-157 独立组 + D-138 判词修订（T056 · RD-20）
    └── test_parity_probe.py        # 改：分布断言更新（T057 · RD-21）+ 新组判词测试

specs/b7f3-invoke-full-state/
├── contracts/invoke-contract.md    # 改：§1 签名行增补注记（T-8 · 历史保留）
└── spec.md                         # 改：§6 L-7 / L-8 销账 + 接线注记回登（T-10）

harness/verification/B8F3/
├── acceptance.py                   # 改：同批同步（关键字 / coerce / 优先级断言 · T-10）
└── manual-verification.md          # 改：增量节（实测输出 + T-8…T-10 签署 · 验收轮）

COMPAT.md                           # 改：:41 / :97 销账注记（T-10 · 机读段行集合不变）
```

**Structure Decision**：无新文件（`src/` 侧）；无新子包；无新公开模块；
`_context.py` 仍 L2 私有。

## 增量 Phase 0: Research（摘要 · 详见 [research.md](./research.md) §7…§9）

| # | 决策 | 一句话 |
|---|---|---|
| D-11 | 关键字形态 | `invoke` / `stream` 各加 keyword-only `context=None`（两入口同批 · 裁定 7） |
| D-12 | 传输架构 | 门面「合并 + coerce + `dataclasses.replace` 替换 config」；**L2 零改动**；否掉外层绑定（contextvar None/未绑定不可区分）/ `GraphSpec` 字段（构造签名冻结）/ `StreamSession` kwarg（不对称） |
| D-13 | schema 传输 | `_BuilderSpec` 增 `context_schema: Any = None`（持有面 12 键不动） |
| D-14 | coerce 实现 | `_context.py` 私有纯函数 `coerce_context` 四分支 · BaseModel 鸭子检测 · 裸调用原异常直达 |
| D-15 | 接管条件 | `context is not None or schema is not None` 才接管；皆假 ⇒ 逐字节原样（零回归构造性证明） |
| D-16 | 失败顺序 | 接管路径 `resolve_config` 前移（同函数同信号）；缺省路径逐字不变 |

**上游实测增量**：E-06（dataclass coerce 成实例）· E-07（缺必填 ⇒ `TypeError` 原样
直达）· E-08（TypedDict 透传）· E-08b（非 dict 透传）——四分支 + 失败信号全部真跑闭环。

## 增量 Phase 1: Design（摘要）

- **data-model.md**：增「§8 2026-12-10 增量实体与不变量」（`context_schema` 实体化 ·
  合并生命周期 · `coerce_context` 契约面 · 接管条件不变量）。
- **contracts/context-channel-contract.md**：增「§9 增量修订（2026-12-10）」+ 对被翻转
  行（§0 表 2 行 / §1.1 第 3 条 / §6「TypeError」行 / §8 第 3 条）的**就地注记**
  （原文保留）。
- **quickstart.md**：增「§9 增量验证（2026-12-10）」——关键字 / coerce / 优先级 /
  零回归 / 追认状态五组可执行验证。
- **contracts/upstream-parity.md**：已随 clarify 轮双侧同改（裁定 10）——本增量轮
  **不再动**（除非实现轮发现判词漂移）。

## 增量 Green Baseline & Red List（宪法 v1.11.0 · 实测预登记 · 续 RD-01…RD-12）

> 预登记依据 = 2026-12-10 代码 grep 实测；实施后 MUST 逐条归因。

| # | 位置 | 当前事实（2026-12-10 实测） | 增量处置 |
|---|---|---|---|
| **RD-13** | `tests/facade/test_context_channel.py:100-108` | `test_context_keyword_is_not_an_invoke_or_stream_parameter` 断言 `invoke/stream(context=...)` ⇒ `TypeError` | **翻转**（拆分而不删：旧测试改名保留为「历史断言已翻转」注记或就地改写 + 注记）⇒ 新断言 = 关键字可达、节点读到值 |
| **RD-14** | `contracts/context-channel-contract.md` §0:14-15 / §1.1:39 / §6:165 / §8:3 | 「不新增 `context=` 关键字」× 4 处 | 就地注记 + §9 增量节（本 plan 同批已落） |
| **RD-15** | `src/freegraph/_stategraph.py:727-735`（invoke docstring「签名（逐字冻结 · 契约 §1）」）+ `protocols.py:348-361`（L1 注解） | 冻结文本 / 注解在位 | T-8：additive 扩展 + 增补注记（历史文本保留）；签名断言**只可更严** |
| **RD-16** | `specs/b7f3-invoke-full-state/contracts/invoke-contract.md:20-21` | §1 签名行「逐字冻结」 | T-8：追加增补注记（历史签名列保留） |
| **RD-17** | `tests/facade/test_api_snapshot.py` | 签名快照比对 / 更新入口在位 | T-9：按既有更新入口机制同批更新（`context` 入快照）；纯度守卫 `test_invoke_purity.py` **逐字不变**且保持绿 |
| **RD-18** | `harness/verification/B8F3/acceptance.py`（302 行 · A1…A4） | 既有断言在位 | T-10：同批**新增**关键字 / coerce / 优先级断言（SC-013…SC-015）；既有 A1…A4 **逐字不变** |
| **RD-19** | `COMPAT.md` :41 / :97 · `specs/b7f3-invoke-full-state/spec.md` §6 L-7 / L-8 | 余量登记在位 | T-10：销账注记 + 接线注记回登（机读段行集合不变） |
| **RD-20**（tasks 轮补登记 · 2026-12-10 analyze） | `tests/differential/parity_probe.py:6119-6125` | D-138 判词条目 `DIFF`（X-1 旧口径） | 裁定 10：修订为 `SAME`（值等价）+ note 更新；原 note 保留（拆分而不删）· T056 |
| **RD-21**（tasks 轮补登记 · 2026-12-10 analyze） | `tests/differential/test_parity_probe.py:119-127` | 分布断言 `SAME 5 / DIFF 2 / STRICTER 1`（len 8） | D-138 并入 SAME ⇒ `SAME 6 / DIFF 1 / STRICTER 1`（len 8 不变）· 就地更新 + 注记 · T057 |
| **RD-22**（实现轮回写 · T044 义务 · 2026-12-10） | `tests/facade/test_facade.py`（`test_constructor_has_no_side_effect` + `test_compile_does_not_mutate_the_builder` 的 `vars(graph)` 精确集合断言） | 预跑时绿；实现后**实测将红**（`StateGraph` 新增私有属性 `_context_schema`） | 已修：两处期望集合各**增加** `"_context_schema"`（只可更严 · 精确集合不弱化）+ 注记 · 归因完毕 |
| **RD-23**（实现轮回写 · T044 义务 · 2026-12-10） | `tests/facade/test_runtime_purity.py:99`（`_context` import 行具名复核断言） | 预跑时绿；实现后**实测将红**（import 行变为 `coerce_context, get_context`） | 已修：断言更新为新行全文（具名清单**扩展** · 不弱化为前缀匹配）+ 注记 · 归因完毕 |

**MUST NOT 变红（增量核对清单）**：`test_invoke_purity.py` 三守卫 · C4 / I-1
（`test_superstep_contract.py`）· 路由视图断言 · `RunConfig` 九字段测试 ·
`freegraph.runtime.__all__` **32** · `freegraph.contracts.__all__` **29** ·
门面 `__all__` **10** · `CompiledGraph` 持有面 **12 键** · `GraphSpec` 构造签名 ·
`harness/demo/target.py`（只读）· 基线 RD-09…RD-12。

## 增量 Implementation Sequencing（IF-0…IF-8 · 供 `/speckit.tasks` 展开）

| # | 步骤 | 内容 | 判据 |
|---|---|---|---|
| **IF-0** | 绿基线 | `pytest -q` 真实基线记录（passed / skipped / failed） | plan 基线节同款要求 |
| **IF-1** | schema 保存与传输 | `StateGraph.__init__` 保存 → `_BuilderSpec` 增字段 → `_build_spec` 写入（FR-025） | 单测：`StateGraph(S, Ctx)` 后 compiled 可读回 schema；无 schema 缺省 `None` |
| **IF-2** | `coerce_context` 纯函数 | `_context.py` 新增（四分支 · 鸭子检测 · 裸调用 · D-14）+ 单测（含 dataclass / TypedDict / 非 dict / `None` × `None` 矩阵 + **源码 import 扫描守卫**） | SC-014 分支矩阵全绿；`__all__` 仍 `[]` |
| **IF-3** | invoke 关键字 + 接管路径 | `_stategraph.py:727` 签名 + 合并 / coerce / replace（D-12 / D-15 / D-16）| SC-013 / SC-015；RD-13 翻转后的新断言绿 |
| **IF-4** | stream 关键字 | `_stategraph.py:788` 同款（FR-024）；`Send` / `Command` 路径不受影响 | SC-013（stream 侧） |
| **IF-5** | 冻结面注记（代码侧） | `protocols.py` 注解（T-8）+ invoke/stream docstring 增补注记 + B7F3 invoke-contract §1 注记（RD-15 / RD-16） | 拆分而不删；签名断言只增不减 |
| **IF-6** | 测试与快照 | RD-13 翻转移除旧断言依赖 · `test_context_schema_coercion.py` 新增 · `test_api_snapshot.py` 更新（T-9）· 纯度守卫核对 | T-9 全绿；守卫零放宽 |
| **IF-7** | 差分 D-153…D-157 | `parity_probe.py` 新增五场景（上游缺席即 skip · 既有机制） | SC-007 增量口径（13 条分布） |
| **IF-8** | 验收登记面（T-10） | `acceptance.py` 同步（RD-18）· manual-verification 增量节（实测输出占位 + 签署留验收轮）· COMPAT :41 / :97 销账（RD-19）· B7F3 §6 回登 | SC-016 的自动部分绿；签署部分待发起者 |

## 增量 Risks & Mitigations（IR-#）

| # | 风险 | 缓解 |
|---|---|---|
| **IR-1** | 接管路径提前 `resolve_config` 改变非法 config 的抛出位置 | D-16：同一函数、同信号（类型 / 消息逐字同）；缺省路径不接触；测试断言失败信号同款 |
| **IR-2** | 鸭子检测误判（用户自定义类恰有 `model_fields` 属性） | 检测三条件（`isinstance(schema, type)` + `hasattr` + `callable`）+ 误判后果 = 走 `schema(**ctx)` 构造（用户类的自然行为）；差分探针用 dataclass 分支（零依赖可复现 · D-155） |
| **IR-3** | mapping 形态 config + 关键字 ⇒ 路由第二参见到的是合并后 `RunConfig` 副本（对象身份变化） | 仅接管路径发生（关键字 opt-in）；H-2 / FR-006 语义保持（config 携带 context）；契约 §9 写明；测试断言两形态 |
| **IR-4** | coerce 失败发生在 `bind_run` 之后（接管路径 L2 内）导致绑定残留 | 失败信号在门面 `run_graph` 调用**之前**产生（coerce 先于 L2 进入）⇒ 无残留；stream 侧 coerce 亦在 `StreamSession` 构造前；测试断言失败后载体复原 |
| **IR-5** | 快照 / 签名断言更新弱于原断言 | 宪法 v1.14.0：替换只可更严（新增 `context` 存在性 + 缺省 `None` 断言 · T-8 / RD-17） |
| **IR-6** | `acceptance.py` 与实现不同批 ⇒ 验收缺口 | 承接义务 ②（spec §5-增量）：T-10 与 IF-8 同批；MUST NOT 延后 |

## 增量 Complexity Tracking

| 复杂度 | 为什么需要 | 更简单的替代为什么被拒绝 |
|---|---|---|
| 门面层接管路径（合并 + coerce + replace） | `run_graph` / `run_super_step*` 签名冻结（FR-010）⇒ 关键字值必须有传输载体；`RunConfig` 是唯一既有合法载体 | 外层绑定 + 内层跳过（contextvar 无法区分 None / 未绑定 ⇒ 需旗标 = 实质第二条通道）· `GraphSpec` 字段（再破一个逐字冻结面 · 超出追认清单）· `StreamSession` kwarg（invoke 路径无对传输位 · 逻辑分裂） |
| `_BuilderSpec` 增字段 | `CompiledGraph` 持有面 12 键冻结（DD-13）⇒ schema 不能成为第 13 个属性 | 新属性（破冻结）· 模块级注册表（全局状态 · 违反零副作用） |
| 鸭子类型检测 | 零依赖红线（FR-017）⇒ MUST NOT import pydantic 做 `issubclass` | 只支持 dataclass（弱于上游 · 违背总纲① · 裁定 8 已否）· `try: import pydantic`（违反红线） |

## 增量 Notes（覆盖基线 Notes 的对应条）

1. 基线 Summary 表中「**`context` 来源 = `RunConfig.context` 唯一来源 / 不新增
   `context=` 关键字**」「契约修订 … 唯一一次追认」两行按 2026-12-10 增量**重读**：
   关键字已归本轮（裁定 7 · FR-023/024）；追认 = G-1（已签署）+ **G-2**（新一轮）。
2. 基线 Technical Context 约束表中「`context` 只来自 `RunConfig.context`；不新增
   `invoke/stream(context=...)`」（FR-002 行）与「不实现 `context_schema`」（FR-009 行）
   已被 L-7 / L-8 翻转 ⇒ 以增量节 + spec 修订注记为准（原文保留）。
3. 基线 Red List RD-01…RD-12 与 Phase A…E 属**已交付核心**——本轮**不动**；
   增量只走 RD-13…RD-21 与 Phase 9…16（IF-0…IF-8 的 tasks 展开）。
4. 本轮**只到 plan / 设计工件**；实现与签署分属实现轮与验收轮（T-8…T-10 未签署前
   MUST NOT 合入）。
