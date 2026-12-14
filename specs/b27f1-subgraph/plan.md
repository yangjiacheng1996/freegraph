# Implementation Plan: B27F1 · 子图（C26）—— 编译图作节点 · `checkpoint_ns` 贯穿 · 跨层中断 / resume · `xray` · `Send` 跨层载体

**Branch**: `b27f1-subgraph` | **Date**: 2026-12-14 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/b27f1-subgraph/spec.md`
（含冻结裁定表 Q1–Q6 · **Q7（analyze 轮二 2026-12-15 · C1 `.subgraphs` 处置 = 选项 A）** ·
specify 轮锚点重核 + 补充探针 E-a…E-e · 本 plan 轮判别探针
P-xray / P-limit×3 / P-hitl / P-EI · 三路源码映射 = [research.md](./research.md) §1/§2）

## Summary

交付上游子图运行期的**零依赖等价物**（COMPAT 串行步 22 · 关键路径终点 · C26 契约兑现）：
编译图直接 `add_node`（共享键直通）+ 节点内调用（wrapper）两形态；`checkpoint_ns`
贯穿 config → 调度 → checkpoint 载荷 → saver 双后端；子图中断跨层冒泡 + `Command(resume)`
ns 定向回投；`get_graph(xray=True)` 拍平递归数据面；`Send`/`Command.PARENT` 载体级通道；
checkpointer 继承（`None`/`True` · 根图已签判据一字不改）；DeltaChannel 写侧三件
（Q6 = A）。**技术路线（research R-1 · 核心裁决）**：子图 = **节点 wrapper 调子图自有
执行入口**——L2 调度核心对子图**零感知**（上游 `task.proc` = bound runnable + writers
链同构），ns / checkpointer 继承 / stream 扇出全部经**补丁 config + contextvar** 注入；
可观察行为与上游 `langgraph` 1.2.11 逐字一致（specify + plan 两轮 10 项实测探针全部
映射 · research §3）；已签判据零翻转（翻转处 = 「显式失败 ⇒ 真实行为」**更强**方向 ·
R-12 清点）。

## Technical Context

**Language/Version**: Python 3.11（`.venv` · 仓库既有）

**Primary Dependencies**: 零依赖（`dependencies == []` 不变 · SC-008）；对照侧 =
`langgraph` 1.2.11（仅 `tests/differential/` 用 · 缺席即 skip · B5F2 纪律）

**Storage**: 无新增存储组件——saver 双后端加 **ns 维度**（Sqlite 表结构已含
`checkpoint_ns` 列且 PK 已含 ns · 仅打开查询 · 缺省 `''` 零回归）+ checkpoint metadata
加 delta 计数器键（additive · b14f1 第二轮 Q1 纪律）

**Testing**: pytest（`tests/` 全量回归 + `tests/differential/test_b27f1_subgraph_parity.py`
差分 D-01…D-19 + 单元/契约/持久化/facade 分层）；验收 = `harness/verification/B27F1/`
（五段式 + fake 轮转录 + 追认单签署）

**Target Platform**: Linux（CI 全量档）+ 本地开发机

**Project Type**: 图运行内核库（**L1 契约 +1 符号 · L2 执行内核 · L3 构建器/导出 ·
L4 持久化 —— 四架构层联动**）

**Performance Goals**: 无新增性能面（ns 装配 = O(嵌套深度) 字符串操作 · 每任务一次）

**Constraints**: 零出站 / 零 env（delta 缺省 1000/5000 **源码内置** · 上游 getenv 不照抄）/
零依赖变化；L3 内部禁横向 import（G25 · 新文件 `runtime/_ns.py` 由目录前缀注册覆盖 ⇒
注册表零改动）；`persistence/**` 禁上游包名字面量（B14F1 X-09 门禁）；新文件署名头
（G5/G20/G30 · 原则 X）；TDD 先红后绿 + 冻结面负向守卫先行

**Scale/Scope**: 建议 ~3,000–5,000 行（spec）——实现 ~1,200–2,000（WP-1…WP-7）·
测试 ~1,200–2,000（WP-0/WP-8 承载）· 文档与销账注记 ~600（WP-9）

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原则 | 判定 | 依据 |
|---|---|---|
| I 零 LangSmith / 零出站 | ✅ | 零新依赖 / 零网络 / 零 env（delta 缺省源码内置）；G27/G28 门禁照旧 |
| II 内核纯净 | ✅ | 仅标准库 + 包内；子图 = 自有 `CompiledGraph` 互操作 · 无 langchain 面 |
| III 验收契约 | ✅ | `harness/demo/target.py` 零改动（G29）；`add_node`/`compile`/`get_graph` 同名同签名保持（additive 加宽 · 既有调用零破坏） |
| IV 可诊断性 | ✅ | ns 层级使事件/checkpoint/中断**分层可定位**（可视化三点②的分层导出地基）；跨层 interrupt/resume 可用且 MUST 挂 checkpointer 口径不变 |
| V 人工验收 | ✅ | `harness/verification/B27F1/` 五段式 + fake 轮转录 + **§2.5 真实模型轮处置登记（门禁 5 · C2 修复 2026-12-15 · B29F1/B28F1 同款口径「不适用（显式登记 · MUST NOT 静默择一）」+ fake 轮替代口径 · B25F1 终验双跑覆盖真实模型面）** + 追认单签署（FR-024 · v1.18.x 计数口径） |
| VI 规格驱动 | ✅ | spec → plan → tasks；**SC 判据级映射**（v1.11.0）：SC-001→WP-8/D-01… · SC-002→WP-9/销账表 · SC-003→WP-4+WP-8/D-06·07 · SC-004→WP-2+WP-8/D-09 · SC-005→WP-5+WP-8/D-10 · SC-006→WP-0 守卫+全量回归 · SC-007→WP-9/Q8 状态列 · SC-008→WP-0 守卫+门禁 · SC-009→WP-9/WP-10 · SC-010→WP-9/COMPAT 更新——每条 SC 挂**测试/可执行判据**任务 |
| VII 职责边界 | ✅ | 仅内核 runtime + builder + persistence + contracts；无 freechain 面；C26 = active 契约清单兑现（不增删条目） |
| VIII 证据纪律 | ✅ | 全部行为断言带探针支撑（research §3 台账 10 项 · 2026-12-14 实跑）；锚点带版本 + `路径:行号`；P-EI/P-xray 订正已回溯 spec（拆分而不删注记在案） |
| IX 许可证红线 | ✅ | 零新依赖；无 Elastic-2.0 组件；上游 MIT 面仅行为对照（差分测试）· 零代码复制 |
| X 文档合规 | ✅ | 新文件署名头；COMPAT / features-README / Q8 报告同批更新；无第三方 ⇒ `THIRD_PARTY_NOTICES` 不变 |
| XI 上游优先 | ✅ | P-01…P-16 全 SAME 目标（P-07 = Q4 复核二分支已冻结）；行为断言全部实测；**新增偏离 = 0**（X-01 预留）；结构 DIFF 4 处逐条登记（R-2 task-id 段载体 / R-4 冒泡门旗标 / R-6 ParentCommand 父类 / R-7 发现面直接检查）⇒ 追认包一次签署列明 |
| XII 最优设计 | ✅ | 全部复用既有同语义载体（`RunConfig.configurable` / `__pregel_checkpointer` 分支② / `_DeltaSnapshot` L1 载体 / `CheckpointTuple` 三字段形状 / `Graph`·`Node` 模型零 schema 变更 / `from_ns` B1F1 载体激活）；破冻结面 5 处全清点（R-12）且判据**不弱于原判据**（v1.14.0） |

### 登记项（**plan 阶段必须如实登记**）

1. **结构 DIFF 4 处**（行为面同构 · 追认包逐条列明）：① 冒泡门 = 嵌套旗标 contextvar
   （上游 = `is_nested` 派生自 `CONFIG_KEY_TASK_ID` · `_loop.py:314`）；② `ParentCommand`
   父类 = `FreegraphError`（上游 ⊂ `GraphBubbleUp` · freegraph 异常族已签 COMPAT :167）；
   ③ 子图发现面 = `NodeRecord.action` 直接检查（上游 `find_subgraph_pregel` 深 BFS lambda
   非本地 · freegraph 无 RunnableSequence 载体不同构）；④ ns task-id 段载体 = freegraph
   既有 task-id（与上游 uuid 形态差异 ⇒ **段结构同构**判据 · 先例 = blake2b vs xxh3 登记）。
2. **V-14 文案过期措辞（analyze 轮二 F2/I1 订正 2026-12-15 · 原登记「:1027」为 if 行）**：
   实际文案在**两处** —— `superstep.py:1030`（`_normalize_command`）与 `:1151`
   （`Command.goto='__parent__'` 解析路径）「子图属 v2 能力（跨层传播归 C26 · v2）」
   ⇒ 两处同批修正（拆分而不删 · v2 已取消 · 判词本体不变）；**+ V-20 文案指针修正（I1）**：
   `_fanout.py:110`「归 B27F1（v1 · 当前未实现）」→「语义归 B9F1 · 载体已由 B27F1 交付」
   （拆分而不删 · raise 面与判词不变）。
3. **冻结面变更 5 处**（R-12 清点 · 全部「更强」或「加宽」方向）：契约层 49→50
   （+`ParentCommand`）· `get_graph` 签名 `bool`→`int|bool`（协议孪生 + snapshot 同批）·
   ns 守卫两处 `ValueError` 退役 · `get_state(subgraphs=)` `NotImplementedError` 退役 ·
   `_v2_envelope` ns 常量 ⇒ 真实值（形状零破）。
4. **D-18 边界数值分叉保持**（B28F1 R-3 既有登记：上游 3 / freegraph 2）⇒ 只比对形状 ·
   MUST NOT 顺手修。
5. **spec 订正回溯**（plan 轮探针驱动 · 已落）：xray `0`/`False` 不穿透 ×4 处 +
   `ExecutionInfo.checkpoint_ns` 任务级全链 ×3 处 + US5-2 笔误 + US5 描述段残留 ×1
   （tasks 轮补落）—— 均「拆分而不删」注记在案。
6. **G2 落点订正**（tasks 轮 · 2026-12-14 · b28f1 实施轮教训先例）：`tests/contracts/**`
   受 G2 内部 import 档约束（MUST NOT import `freegraph` 顶层 / runtime / graph ·
   `tests/contracts/test_architecture.py` 门禁）⇒ 冻结面守卫与不变量测试落点
   = **`tests/runtime/test_b27f1_freeze_guards.py`**（判据零变化 · 测试树已同批更新）。
7. **L1 契约层与 delta 注记过期面同批修正（analyze 轮二 F3/F5/C1 · 2026-12-15 · 全部零
   行为变化 · 拆分而不删）**：`contracts/runtime.py:57/96`（EI 注记「v1 恒 ""（L-1 →
   B27F1）」过期 · → T007③）· `contracts/protocols.py:328/350/362/372/387`（签名表行 +
   「子图实现属 v2」过期措辞 + get_state owner 注记 · → T031）· `contracts/types.py:240`
   （「v1 无子图」过期 +「归 B10F1」与 COMPAT :42/Q1「语义兑现 = 步 23 B9F1」不符笔误 ·
   → T035）· `contracts/run_stream.py:21/66/123`（`.subgraphs` 措辞重读 · Q7 · → T038）·
   `contracts/_delta.py:21` + `persistence/memory.py:520/598` + `persistence/sqlite.py:854`
   + `persistence/_delta_replay.py:27`（delta owner 双归属 → Q6 收敛「owner = B27F1」·
   措辞独立于交付状态 · → T038）。

### 质量门禁 5 合规执行

人工验证记录落 `harness/verification/B27F1/manual-verification.md`（五段式 + fake 轮
转录 + **§2.5 真实模型轮处置登记（门禁 5 · C2 修复 2026-12-15）**：B27F1 场景全部为
模型无关的确定性子图逻辑 ⇒ 真实模型轮**不适用**（显式登记 · MUST NOT 静默择一 ·
B29F1/B28F1 同款口径）· 替代口径 = fake 轮 / 脚本化确定性场景 + 差分全绿 ·
项目级真实模型面由 B25F1 终验双跑覆盖）；零出站证据按 G27 口径；
`acceptance.py` 一键验收；追认**单签署 · 处数逐条列明**
（未签署前 MUST NOT 合入）。

### 设计后复核（Phase 1 后）

见文末「Post-Design Constitution Re-Check」——全部通过（无新增违规）。

## Project Structure

### Documentation (this feature)

```text
specs/b27f1-subgraph/
├── plan.md              # 本文件
├── research.md          # Phase 0（§1/§2 映射 · §3 探针台账 · R-1…R-12）
├── data-model.md        # Phase 1（实体 · 补丁 config 键表 · 冻结面 F-1…F-12）
├── quickstart.md        # Phase 1（验证指南）
├── contracts/
│   ├── subgraph-runtime-contract.md  # 不变量 I-1…I-13 · 判定式
│   └── upstream-parity.md            # P-01…P-16 契约级副本 + 探针台账
└── tasks.md             # Phase 2（/speckit.tasks 产出 · 非本命令）
```

### Source Code (repository root)

```text
src/freegraph/
├── _stategraph.py                    # L3：add_node 编译产物分支（:1609/:1620 接受面）·
│                                     #   _build_spec 子图 wrapper（R-1）· get_graph 签名加宽
│                                     #   + 拍平/替换导出（R-7）· get_state(subgraphs=) 聚合
│                                     #   （FR-010/P-14 母版 main.py:1145-1227/1392-1466 ·
│                                     #   analyze 轮二 F4③ 订正 · 原登记「R-4」系误标）·
│                                     #   stream ns 真实值消费（:1135-1138 / :715 常量位）·
│                                     #   （⚠️ V-14/V-20 分支不在本文件 · 实测 0 命中 ·
│                                     #   = superstep.py/_fanout.py · F4① 订正）
├── contracts/
│   ├── errors.py                     # L1：+ParentCommand(FreegraphError)（49→50 · 追认）
│   ├── __init__.py                   # L1：__all__ 49→50（baseline 断言同批）
│   ├── protocols.py                  # L1：get_graph 签名孪生加宽（:419 · + :328 签名表行 /
│   │                                 #   :387「子图实现属 v2」过期措辞 / :350/362/372 owner
│   │                                 #   注记 · F3② · analyze 轮二增补）
│   ├── runtime.py                    # L1：ExecutionInfo.checkpoint_ns 注记订正（:57/96 ·
│   │                                 #   形状零改 · F3①）
│   ├── types.py                      # L1：:240 Command.graph 槽位注记订正（B9F1 笔误 ·
│   │                                 #   F3③ · analyze 轮二增补）
│   └── run_stream.py                 # L1：:21/66/123 .subgraphs 措辞重读（Q7/C1 ·
│                                     #   analyze 轮二增补）
├── runtime/
│   ├── _ns.py                        # L2 新：NS_SEP/NS_END · assemble_task_ns ·
│   │                                 #   recast_checkpoint_ns · ns_to_stream_tuple ·
│   │                                 #   parent_frame_ns · 嵌套旗标 contextvar（R-2/R-4）
│   ├── superstep.py                  # L2：ns 守卫退役（:3093-3099）· ExecutionInfo 真实值
│   │                                 #   （:1703）· 抑制门嵌套条件（:2720-2737）· _resume_graph
│   │                                 #   穿透（:3233-3362）· delta 计数器账本 · _normalize_command
│   │                                 #   子图语境分支 + V-14 文案两处（:1030/:1151 · F2 订正 ·
│   │                                 #   原登记 :1027）
│   ├── _interrupt.py                 # L2：from_ns id 派生激活（:220-266）· scratchpad ns 隔离
│   ├── _fanout.py                    # L2：V-20 子图语境通道 + 文案指针修正（:106-112 · I1 ·
│   │                                 #   analyze 轮二增补 —— 原树漏列 · F4②）
│   ├── _state_read.py                # L2：守卫退役（:57-59）+ ns 感知读取
│   ├── _checkpoint.py                # L2：config_for_checkpoint ns 键（:62-67）· delta blob 写
│   ├── _stream_context.py            # L2：DuplexStream 等价扇出适配器（R-9）
│   └── optional_channels.py          # L2：DeltaChannel 写侧配合（类形状零改动）
├── persistence/
│   ├── memory.py                     # L4：(thread, ns) 过滤 + config 合成 ns 键（:280-283 ·
│   │                                 #   + :520/598 delta owner 注记重读 · T038 · F5）
│   ├── sqlite.py                     # L4：开列（缺省 '' 零回归 · :312-330/:279-295/:384/
│   │                                 #   :434-443/:551-570）+ _snapshot_from_row ns（:248-277 ·
│   │                                 #   + :854 delta owner 注记重读 · T038 · F5）
│   ├── _delta_replay.py              # L4：:27 delta owner 注记重读（T038 · F5 · 读侧行为零改）
│   └── _json.py                      # L4：serde 边界表扩展（计数器 2 元 list）
└── （graph.py 门面 11 不变 · rendering/ 零改动 · contracts/graph.py 零改动）

tests/
├── differential/
│   └── test_b27f1_subgraph_parity.py # D-01…D-19（上游缺席 ⇒ skip · 前缀纪律）
├── runtime/
│   ├── test_b27f1_freeze_guards.py   # F-1…F-12 冻结面负向守卫（先行 · 恒绿 · ⚠️ 落点
│   │                                 #   = G2 import 档 ⇒ tests/contracts/** 不得 import
│   │                                 #   freegraph 顶层/runtime/graph · b28f1 实施轮教训先例）
│   ├── test_b27f1_ns.py              # ns 装配 / recast / 三表征 / 守卫退役
│   ├── test_b27f1_interrupt_ns.py    # 跨层中断冒泡 / resume 回投 / RESUMING
│   ├── test_b27f1_delta_write_side.py# FR-029 三件（双触发 / blob / 账本键 → prune 生效）
│   └── test_b27f1_manual_record_guard.py # 人工记录守卫（宪法 v1.13.0 · 记录写就之后）
├── facade/
│   ├── test_b27f1_subgraph_e2e.py    # 两形态端到端 / stream ns / 复用边界
│   ├── test_b27f1_inherit.py         # checkpointer 继承三件 + E-56b 复核
│   ├── test_b27f1_xray.py            # xray 四深度 / 拍平三条件 / 渲染消费核对
│   └── test_b27f1_send_parent.py     # Send 子图 + PARENT 载体 + 根图判词不翻转
└── persistence/
    └── test_b27f1_ns_roundtrip.py    # 双后端 ns 往返 + serde 边界表 + 存量零回归

harness/verification/B27F1/
├── acceptance.py                     # 一键验收（A1…A8）
└── manual-verification.md            # 五段式 + fake 轮转录 + 追认（单签署逐条列明）

harness/demo/graph_core.py            # 子图用例 = 新增用例组（既有 A/B 组判据零改动 · FR-028）

文档注记批（拆分而不删）:
COMPAT.md（:59 B27F1 行 / :107 步 22 / :148 依赖边 / :36-47 关联行 / 功能域行 B·C·D /
:164 Command / :179 CompiledGraph / :198 ExecutionInfo / **:199 GraphRunStream 机读行
（Q7/C1 · analyze 轮二增补）** 机读行四条 + **:117 关键路径行 = 历史事实保持不改（A1）**）·
**代码注记批（登记项 7 · F3/F5/C1 · 零行为变化 · T007③/T031/T035/T038 承担）** ·
harness/reports/Q8-图运行时最小契约.md（C26 状态列 :275）· harness/features/README.md
（:128/:140/:181/:197/:216/:366 承接行）· specs/b7f2-compile/（E-56b 注记）·
specs/b8f2-stream-modes/（余量行）· specs/b14f1·b15f1（ns 载体行 + serde 边界表）·
specs/b16f1（L 表）· specs/b7f3（L-1）·
specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt（签名加宽 + 计数 50）·
harness/proposals/立项书.md（§5.2 总表 **B27F1 行补行**（B31F1 :509 先例）+ :343/:554/:1221
三处「子图 = v2」旧表述**被取代历史注记**（B28F1 :347 defer 行先例））
```

**Structure Decision**: 四层联动全部落**既有分层目录**（L1 contracts / L2 runtime /
L3 _stategraph / L4 persistence）；**唯一新源文件 = `runtime/_ns.py`**（L2 · 层注册表
目录前缀 `src/freegraph/runtime/` 已覆盖 ⇒ 注册表零改动 · G25 合规）；渲染面
（`rendering/` · `contracts/graph.py` `draw_mermaid`）**零改动**（Q3 = A · 仅消费核对）；
门面 11 不变（子图能力全部经既有 `StateGraph.add_node` / `compile` / 方法面表达 ·
零新导出符号）。

## Design Decisions（摘要 · 详版见 [research.md](./research.md)）

| # | 决策 | 结论 |
|---|---|---|
| R-1 | 子图执行载体 | **节点 wrapper 调子图自有执行入口**（父循环零感知 · 上游 `task.proc` 同构）· 调度核心零子图分支 |
| R-2 | ns 载体 | L2 新 `runtime/_ns.py` · **三表征并存**（config 字符串 / stream 元组 / ExecutionInfo 任务级全链 · P-EI）MUST NOT 统一化 |
| R-3 | checkpointer 继承 | 复用 `__pregel_checkpointer` 覆盖键 ⇒ `_resolve_run_checkpointer` **分支②零改动**（四分支已签判据自然保持） |
| R-4 | 跨层中断冒泡 | **嵌套旗标门**（不引入 GraphBubbleUp 家族）+ 子层 `__interrupt__` 持久化写 + 根层抑制零改动 + 双层级事件（P-hitl） |
| R-5 | resume 回投 | RESUMING 旗标 + `__resume__` 写穿透嵌套 + 子层 `interrupt()` 消费 + `from_ns` id；**map by id 不交付**（Q2 → B10F1） |
| R-6 | PARENT 载体 | L1 +`ParentCommand(FreegraphError)`（49→50）+ 子图语境冒泡 + `parent_frame_ns` helper；**claim/delivery = 步 23 B9F1**（Q1）· 根图 V-14/V-20 判词一字不改 |
| R-7 | xray 数据面 | **拍平+替换**（`_draw.py:257-275` 三条件同构 · P-xray）· 签名 `bool`→`int|bool`（孪生+snapshot 同批）· `Node(id=路径, name=末段)` 显式可构造 · 渲染零改动 · 发现面=直接检查（DIFF 登记） |
| R-8 | saver ns 维度 | Sqlite **开列**（缺省 `''` 零回归）+ MemorySaver `(thread, ns)` 过滤 + `CheckpointTuple` 三字段**零改动**（ns 住 snapshot.config） |
| R-9 | stream 扇出 | **DuplexStream 等价物**（子事件双落 · ns 元组 = loop ns `split(NS_SEP)`）· B8F2 形状零破 · 顺序探针钉死 |
| R-10 | DeltaChannel 写侧 | 计数器账本 + 双触发谓词（1000/5000 **内置常量** · 零 env）+ `_DeltaSnapshot` blob 写 + `metadata["scheduler"]["delta_channels"]` 键 ⇒ prune 生效（Q6 = A） |
| R-11 | recursion_limit | **值继承 + 各 loop 独立计数**（P-limit×3）· freegraph 冻结口径保持（边界分叉 B28F1 R-3 登记维持） |
| R-12 | 治理批 | 契约面变更 5 处清点（全「更强/加宽」方向）· 冻结断言实测化（绿基线 3722/16）· 追认单签署 · COMPAT/Q8/README/L 表同批 |

## Work Packages（供 `/speckit.tasks` 展开）

### WP-0 · 负向守卫 + 红测试先行（TDD）

* 冻结面负向守卫（**恒绿** · B28F1 RED-3 口径）：`runtime.__all__ == 32` / 门面 11 /
  `CheckpointTuple` 3 字段 / `Graph`·`Node`·`Edge` schema / B8F2 元组形状 /
  `_resolve_run_checkpointer` 四分支判词 / 根图 `True` ⇒ RuntimeError 文案逐字 /
  根图语境 V-14·V-20 判词 / 无子图图行为基线（既有全套抽验）。
* 红测试（实现未动 ⇒ 红）：两形态端到端（US1）· ns 载荷/事件/快照（US2）· 跨层
  interrupt-resume（US3）· 继承（US4）· xray 四深度（US5）· Send 子图 + PARENT 载体
  （US6）· delta 写侧三件（FR-029）· `ParentCommand` 符号存在 · `get_graph(xray=1)` int 语义。

### WP-1 · ns 载体（R-2 · L2 地基）

* `runtime/_ns.py` 新文件（署名头 · 常量/装配/recast/元组转换/剥段/嵌套旗标）。
* `config_for_checkpoint`（`_checkpoint.py:62-67`）加 `checkpoint_ns` 键；
  `ExecutionInfo` 构造位（`superstep.py:1703`）常量 ⇒ 真实值（任务级全链）。
* 守卫退役：`_state_read.py:57-59` / `superstep.py:3093-3099`（显式失败 ⇒ 真实行为 ·
  判据更强 · 冻结断言同批处置）。

### WP-2 · `add_node` 接受面 + 子图 wrapper（R-1/R-3/R-9 · 核心 WP）

* L3 `add_node`：编译产物接受分支（`:1609/:1620` 位 · 非法形态失败信号对位上游实证）。
* `_build_spec`：`NodeRecord.action` 为编译产物 ⇒ `NodeSpec.run` = 子图 wrapper
  （补丁 config：ns 装配 / `__pregel_checkpointer` 继承 / stream 扇出适配器 / 嵌套旗标；
  `thread_id`/`recursion_limit` 继承不扣减）。
* `_stream_context.py`：DuplexStream 等价扇出（子事件双落 · ns 元组标注）。
* `_stategraph.py:1135-1138 / :715`：ns 常量 ⇒ 真实值（形状零破）。
* 输入过滤面 + 终值写回映射 = 实现轮探针钉死（research R-1 开放点 · D-01/D-02 判词）。

### WP-3 · saver ns 维度（R-8 · L4）

* SqliteSaver 五处查询开列（缺省 `''`）+ `_snapshot_from_row` ns 入 config。
* MemorySaver `(thread, ns)` 过滤 + `put` 合成 config 加 ns。
* `_json.py` serde 边界表同批扩展（B15F1 X-05 纪律）；`persistence/**` 署名纪律照旧。
* 存量数据/既有断言零回归核验（`tests/persistence/` 全量）。

### WP-4 · 跨层中断 / resume（R-4/R-5）

* 抑制门嵌套条件（`superstep.py:2720-2737`）：嵌套 ⇒ 子层 ns 持久化 `__interrupt__`
  写后重抬；根层行为零改动。
* `_interrupt.py`：`from_ns` id 派生激活（blake2b-128 DIFF 登记保持）+ scratchpad 按
  子层 ns 隔离。
* `_resume_graph`：`__resume__` 写穿透嵌套 + RESUMING 旗标传播 + 子层重入当延续。
* **边界**：map by id 零改动（Q2 → B10F1 · `_resume_graph:3295-3310` 既有路径不动）。

### WP-5 · `get_state(subgraphs=True)` + xray（R-7 · FR-010/FR-015）

* `get_state` 聚合（上游 `main.py:1145-1227/1392-1466` 母版：recurse 旗标 / 标记 config /
  嵌套 StateSnapshot / 裸 ns 自路由）；NotImplementedError 退役。
* `get_graph` 签名 `int|bool` 加宽（`protocols.py:419` 孪生 + `public-api-snapshot.txt` 同批）
  + `_export_graph` 拍平/替换（三条件 · `:` 前缀链 · 占位边重指 · 深度语义四形态）。
* `draw_mermaid` 消费核对（零改动 · `_safe_id` 对 `:` 转义抽验）。

### WP-6 · Send / PARENT 载体（R-6 · FR-017/FR-018）

* Send → 子图节点：经 WP-2 wrapper 自然落出（V-19 成员检查天然通过）+ 探针钉死。
* `ParentCommand` 落 L1（49→50 · baseline 同批 · + `contracts/types.py:240` 注记订正 · F3③）；
  `_normalize_command` / `validate_send`
  子图语境分支（冒泡 + `parent_frame_ns` 重写 helper）；根图语境 V-14/V-20 判词一字不改；
  V-14 过期文案修正**两处**（:1030/:1151 · F2）+ V-20 文案指针修正（I1）（拆分而不删）。
* **边界**：claim/delivery + 端到端验收 = 步 23 B9F1（Q1 · 销账措辞「载体级传播通道」写死）。

### WP-7 · DeltaChannel 写侧三件（R-10 · FR-029）

* 计数器账本（updates/supersteps · 增量规则照抄 `_loop.py:1111-1124/1154-1155`）。
* 双触发谓词（1000/5000 内置常量 · 零 env）+ `_DeltaSnapshot` blob 写 + version bump。
* `metadata["scheduler"]["delta_channels"]` 键写侧（L3 · additive）⇒ prune 生效核验。
* seed 真实可读（b14f1 第二轮 Q4 生效条件兑现）+ 计数器 serde 往返。

### WP-8 · 差分场景组（D-01…D-19）

* `tests/differential/test_b27f1_subgraph_parity.py`（前缀纪律 · `importorskip` 两式任一）。
* 判词以实测钉死（含 research 开放点：输入过滤面 / Send `__parent__` 对位 / 复用隔离 /
  事件顺序 / limit 形状）；D-17（E-56b）按 Q4 复核结果落；全仓 D- 编号碰撞扫描留档（FR-027）。

### WP-9 · 治理销账批（R-12 · FR-022/FR-023/FR-024）

* COMPAT 9 处行 + 机读行 3 条 + 功能域行；Q8 报告 C26 状态列；features/README 6 处；
  四个 spec 的 L 表/余量行/E-56b 注记；`public-api-snapshot.txt`。
* 冻结断言实测化：绿基线对照 ⇒ 变红清单逐条 `文件:行号` + 原因 + 处置（不弱于原判据）。
* 追认文件：单签署 · 逐条列明（结构 DIFF 4 处 + 冻结面 5 处 + 偏离 X-01 复核结果）。

### WP-10 · 验收

* `harness/verification/B27F1/acceptance.py`（A1…A8）+ `manual-verification.md` 五段式 +
  fake 轮转录；全量回归对照绿基线；门禁全绿（G25/G27/依赖白名单/署名头）。

### 实施顺序（关键路径）

```
WP-0（红+守卫）→ WP-1（ns 地基）→ WP-2（接受面+wrapper · 核心）
→ WP-3（saver）→ WP-4（中断/resume · 依赖 WP-3 的 saver 侧 T017/T018 ·
analyze 轮二 D2 订正 · 原登记「∥」与 tasks 依赖口径不符）
→ WP-5（state/xray）→ WP-6（Send/PARENT）
→ WP-7（delta · 可与 WP-5/6 并行 · 正交）→ WP-8（差分转绿）→ WP-9（销账）→ WP-10（验收）
```

## Green Baseline & Red List

* **Green Baseline**（实现前全量回归 · 宪法 v1.11.0 预登记 · 2026-12-14 实测）：
  **3722 passed, 16 skipped**（244.94s · `.venv/bin/python -m pytest tests/ -q` ·
  16 skip 均为 Windows 分支档）⇒ 实现后全量回归 MUST ≥ 该基线且零非登记回退。
* **Red List**（WP-0 预期先红清单 · 实现后必须全绿）：
  ① 两形态端到端（US1-1/2）② ns 载荷/事件/快照四件（US2-1…4）③ 跨层 interrupt-resume
  （US3-1/2/4）④ 继承三件（US4-1/2/4）⑤ xray 四深度（US5-1/2）⑥ Send 子图 + PARENT
  冒泡载体（US6-1/2）⑦ delta 写侧三件（FR-029）⑧ `ParentCommand` 符号 + `get_graph(xray=1)`
  int 语义 + 守卫退役断言。⚠️ 冻结面负向守卫为**恒绿**（实现前后均绿）⇒ **不在**先红清单。

## Risks & Mitigations

| # | 风险 | 缓解 |
|---|---|---|
| KR-1 | stream 扇出 × per-task `copy_context()`（`_concurrency.py:237`）交叉：子层事件跨线程可见性 / 父会话被污染 | R-9 适配器只挂扇出不改父会话；D-09 差分 + 既有 stream 断言零回归（FR-042 同款纪律） |
| KR-2 | 中断冒泡 × `_suspend`/`_write_suspend` 时序：子层持久化写重复或丢失 | I-5 不变量 + D-06/D-07；根层路径零改动（既有断言全绿即证） |
| KR-3 | Sqlite 开列回归面（存量数据 / 既有断言） | 缺省 `''` 逐字 = 既有行为；`tests/persistence/` 全量 + serde 边界表扩展同批 |
| KR-4 | xray 替换条件边界（单子图节点 / 首尾歧义 / 深度 0） | `_draw.py:257-275` 三条件同构 + D-10 四形态齐验（P-xray 已初证） |
| KR-5 | delta 写侧 × B28F1 `finished` 位 / scheduler 账本键并存 | additive 键纪律（b14f1 第二轮 Q1）+ metadata serde 往返断言 + I-11 |
| KR-6 | E-56b 复核二分支（Q4）落地不确定 | FR-021 探针先行（ns 载体就位即测）+ X-01 预留位 + 追认包覆盖两分支 |
| KR-7 | 冻结断言变红清单超预设（本 feature 触碰已签口径最多） | 绿基线 + 实测化清单（v1.11.0）+ 逐条「拆分而不删 + 不弱于原判据」处置（v1.14.0） |
| KR-8 | 子图实例复用状态突变（`CompiledGraph` 持有可变编译期状态） | wrapper 每次调用独立补丁 config（无共享可变态）+ D-03 复用探针钉死隔离边界 |

## Verification Plan

1. `pytest tests/ -q` 全量零非登记回退（对照 Green Baseline **3722/16**）；
2. `pytest tests/differential/ -k b27f1 -q` 差分 D-01…D-19 全过（或上游缺席 skip · 判词登记）；
3. `harness/verification/B27F1/acceptance.py` 全过（A1…A8）；
4. [quickstart.md](./quickstart.md) 冒烟脚本逐条通过；
5. 人工验证记录五段式 + fake 轮转录落盘 + 追认单签署（门禁 5 · 未签署 MUST NOT 合入）；
6. 门禁：G25 层方向 / G27 零出站 / 依赖白名单（`dependencies == []`）/ 署名头静态检查。

## Complexity Tracking

无宪法违规（Constitution Check 全 ✅）⇒ 本节省略。

## Post-Design Constitution Re-Check

Phase 1 设计完成后复核（2026-12-14）：

* 原则 XI：P-01…P-16 全 SAME 目标 · 新增偏离 = 0（X-01 预留 · Q4 复核二分支冻结）·
  行为断言全部实测支撑（10 项探针台账）· 结构 DIFF 4 处逐条登记 ✅；
* 原则 XII：全部复用既有同语义载体（R-12 ③ 零变更确认清单）；破冻结面 5 处均为
  「显式失败 ⇒ 真实行为」（更强）或「签名加宽」（additive）· 无次优形态保留 ✅；
* 原则 VI：SC-001…SC-010 全部挂接测试/可执行判据任务（Constitution Check 表映射）✅；
* 冻结面：data-model F-1…F-12 负向守卫先行（WP-0 恒绿清单）✅。

**结论：无违规 · 无需 Complexity Tracking 豁免。**

## Downstream Handoff（本 feature → 下游 · 宪法 v1.8.0 承接通则）

* **步 23 B9F1**：MUST 按 R-6 载体口径兑现 `Command.PARENT` **claim/delivery 语义**
  （`ParentCommand` 符号 + `parent_frame_ns` + 冒泡通道已就位 · **MUST NOT 重造 ns 载体**）；
  根图语境 V-14 判词已钉死（本步一字未改）；`:42` 行销账归该步（Q1）。
* **步 24 B10F1**：MUST 复用 R-4/R-5 机制实现多中断 `resume` map（by id）——落点 =
  `_resume_graph:3295-3310` 既有路径 + ns-hash 源（上游 `_algo.py:1312-1314` 对位 ·
  id 同源 = `from_ns` 派生）；`:43` 行按 Q2 重读为「依赖登记」。
* **步 25 B22F1**：MUST 只消费 R-7 xray 数据面（拍平结构 · `get_subgraphs` 等价物）·
  渲染面零重造（Q3）；`:50` 行销账措辞 = 「数据面已交付 · 渲染消费核对」。
* **B30F1**（async 步 29）：async 子图变体复用同一 wrapper / 补丁 config / 扇出面（镜像）。
* **B8F2 后续增量**（sync v3 StreamMux · 未立项）：MUST 承接 `GraphRunStream.subgraphs`
  v3 投影面（本步按 **Q7 = A** 不承接 · 恒空 = 能力边界现状 · COMPAT :199 +
  run_stream.py 措辞已入销账批重读 · 立项时登记 · SqliteStore / DD-22 同款纪律）。
* **B25F1**（终验步 30）：最终验收覆盖子图（fan-out 描述符 GAP-1…5 核验不变 ·
  真实模型轮双跑承接 · C2）。

> **可勾选落地** = [tasks.md](./tasks.md)「后继接线（可勾选）」节 **W1…W5**（宪法 v1.8.0
> :947 承接通则 + spec Assumptions「后继接线」· T038/T039 销账批完成后勾选）。

## 完成判据

- [ ] WP-0 红测试全部转绿（Red List ①…⑧）+ 冻结面负向守卫恒绿
- [ ] 全量回归零非登记回退（对照 Green Baseline 3722/16）
- [ ] D-01…D-19 差分全过（或上游缺席 skip · 判词登记 · 碰撞扫描留档）
- [ ] SC-001…SC-010 逐条可判定通过
- [ ] `harness/verification/B27F1/` 落盘（acceptance.py + 五段式 + fake 轮转录 + 追认单签署）
- [ ] R-12 销账批全部落盘（COMPAT 9 处 + 机读 **4 行**（+:199 · Q7）+ Q8 C26 + README 6 处 + 4 spec L 表 + snapshot + **L1/delta 注记修正批（登记项 7 · F3/F5/C1）** + **§2.5 真实模型轮处置登记（C2）**）
- [ ] 零依赖 / 零出站 / 零 env / `runtime.__all__` 32 不变 / 门面 11 不变 / `Graph` 模型零 schema 变更