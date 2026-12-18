# B34F1 人工验收记录（文档 / 示例 Feature · 串行步 30）

> 特性：**B34F1 IDE 文档与示例**（2026-12-17 重定性为文档 / 示例 Feature · 零 `src/` 改动 ·
> 零新增公开符号 · 零出站）。本记录分两部分：**代理预跑证据**（确定性 smoke）与
> **发起者人工验收清单**（逐个运行特性证明脚本 + 人眼观察 HTML 报告，见 §3.2）。

## 1. 环境

| 项 | 值 |
|---|---|
| 运行时间 | 2026-12-18 |
| 仓库 | `yangjiacheng1996/freegraph`（`/path/to/freegraph`） |
| Python | 3.11（仓库 `.venv`） |
| freegraph | `0.0.5`（可编辑安装） |
| 第三方依赖 | 无（基础安装零依赖；特性证明脚本只 import `freegraph` + 标准库 + 本地 `_featurekit.py`） |
| 上游对照 | `langgraph 1.2.11` / `langchain-core 1.8.4`（差分测试基准） |

## 2. 步骤

```bash
# ① 一键跑全部 19 个特性证明脚本并生成汇总页
.venv/bin/python harness/demo/features/run_all.py

# ② 逐个运行（人工验收推荐；每个脚本生成同名 HTML 报告）
.venv/bin/python harness/demo/features/01_graph_building.py
# ... 01 … 19（脚本清单见 COMPAT.md「特性表」/ harness/demo/features/run_all.py --list）

# ③ 浏览器打开报告
#   harness/demo/features/out/INDEX.html        （汇总页）
#   harness/demo/features/out/<NN-slug>.html    （单特性报告 · 含可视化）
#   17 可视化报告内嵌 PNG：out/17-visualization.png / out/17-visualization-custom.png

# ④ 文档可达性抽查（可选）
#   docs/README.md · docs/OverView.md · docs/QuickStart.md
#   docs/guides/{agent-loop,rpa-tooling,workflow-ide}.md
#   docs/features/01…19_*.md · docs/schemas/{graph-exchange,event-stream,state-and-history,trace}.md

# ⑤ 关联守卫（文档 / 矩阵 / 门禁）
.venv/bin/python -m pytest tests/contracts/test_b24f1_compat.py tests/contracts/test_architecture.py \
  tests/facade/test_facade_gates.py tests/runtime/test_b25f1_docs_guard.py \
  tests/runtime/test_b35f1_manual_record_guard.py tests/runtime/test_b11f1_delta_guard.py -q
.venv/bin/python harness/scripts/gates/gate_G29_contract_carrier.py --check-compat
```

退出码约定（与根部验收脚本一致）：`0` = PASS · `1` = 断言失败 · `2` = 环境未就绪。

## 3. 实际输出

### 3.1 代理预跑结果（2026-12-18 · 19/19 PASS · 退出码 0）

```text
共 19 个特性证明脚本
========================================================================
  [PASS] 01_graph_building.py  (0.36s)  rc=0
  [PASS] 02_state_reducers.py  (0.30s)  rc=0
  [PASS] 03_conditional_routing.py  (0.26s)  rc=0
  [PASS] 04_streaming.py  (0.32s)  rc=0
  [PASS] 05_checkpointing.py  (0.40s)  rc=0
  [PASS] 06_time_travel.py  (0.32s)  rc=0
  [PASS] 07_hitl.py  (0.27s)  rc=0
  [PASS] 08_command.py  (0.25s)  rc=0
  [PASS] 09_fanout.py  (0.30s)  rc=0
  [PASS] 10_subgraphs.py  (0.31s)  rc=0
  [PASS] 11_defer.py  (0.25s)  rc=0
  [PASS] 12_node_policies.py  (1.32s)  rc=0
  [PASS] 13_runtime_context.py  (0.28s)  rc=0
  [PASS] 14_store.py  (0.41s)  rc=0
  [PASS] 15_async.py  (0.43s)  rc=0
  [PASS] 16_observability.py  (0.53s)  rc=0
  [PASS] 17_visualization.py  (0.63s)  rc=0
  [PASS] 18_json_exchange.py  (0.34s)  rc=0
  [PASS] 19_agent_loop.py  (0.30s)  rc=0
========================================================================
结果：19/19 PASS · 汇总页：harness/demo/features/out/INDEX.html
```

HTML 报告已生成（`harness/demo/features/out/`）：19 份 `<NN-slug>.html` + `INDEX.html` +
`17-visualization.png` + `17-visualization-custom.png`。

### 3.2 发起者人工验收清单（逐个运行脚本 · 人眼观察）

| # | 脚本 | 观察重点 | 代理预跑 | 人工验收 |
|---|---|---|---|---|
| 1 | `01_graph_building.py` | 15 断言 PASS · mermaid 文本含 prepare/upper/finish | PASS | ☐ |
| 2 | `02_state_reducers.py` | reducer 累加 vs 覆盖 · MessagesState 替换 · dataclass/鸭子 schema · 稀疏返回 | PASS | ☐ |
| 3 | `03_conditional_routing.py` | fresh 读路由表 · path_map dict/list · END · 多目标并行 | PASS | ☐ |
| 4 | `04_streaming.py` | 7 mode 事件表 · v2 信封 · stream_events 投影 | PASS | ☐ |
| 5 | `05_checkpointing.py` | thread 隔离 · history · SqliteSaver 重开恢复 · copy/delete | PASS | ☐ |
| 6 | `06_time_travel.py` | 历史表 · 重放 · update_state 分叉 · 原快照保留 | PASS | ☐ |
| 7 | `07_hitl.py` | interrupt 挂起 → resume · 静态断点 · 双中断 resume map | PASS | ☐ |
| 8 | `08_command.py` | Command(update+goto) 双分支 · 命令列表 · 非法目标失败 | PASS | ☐ |
| 9 | `09_fanout.py` | Send map-reduce · 5 键描述符重建表 · tasks 不内联断言 | PASS | ☐ |
| 10 | `10_subgraphs.py` | 子图作节点 · xray mermaid 簇框 · 跨层中断 · Command.PARENT | PASS | ☐ |
| 11 | `11_defer.py` | defer 只执行一次且在最后 · fan-out 协同 | PASS | ☐ |
| 12 | `12_node_policies.py` | 重试 3 次 · handler 路由 · 缓存 1 次 · timeout 拒绝 · 输入收窄 · trace 脱敏 · defaults | PASS | ☐ |
| 13 | `13_runtime_context.py` | UserContext coerce · execution_info 表 · store/writer 同实例 | PASS | ☐ |
| 14 | `14_store.py` | put/get/search/list · batch 结果表 · compile(store) · SqliteStore 重开 | PASS | ☐ |
| 15 | `15_async.py` | ainvoke/astream/astream_events · 异步状态四法 · 超时 NodeTimeoutError · AsyncSqliteSaver | PASS | ☐ |
| 16 | `16_observability.py` | trace_record/span 行 · TraceQuery 过滤 · chat/execute_tool 属性 · OTLP 接线块 | PASS | ☐ |
| 17 | `17_visualization.py` | **浏览器打开看内嵌 PNG**（两张）· mermaid 文本 · xray 簇框 · metadata 标签 | PASS | ☐ |
| 18 | `18_json_exchange.py` | 导出 JSON → 反向构建等价 · 编辑 JSON 生效 · 往返稳定 | PASS | ☐ |
| 19 | `19_agent_loop.py` | 5 步循环事件表 · 消息轨迹 6 条 · 最终答案 42 · checkpointer 回放 | PASS | ☐ |

> 人工验收方法：逐个运行脚本 → 浏览器打开 `out/<NN-slug>.html` → 对照上表「观察重点」
> 看证明点（全 ✔）、数据表与可视化。发现任何不符预期之处 ⇒ 记入 §5 并修复后复跑。

### 3.3 文档 / 矩阵 / 门禁预跑

- `pytest tests/` 全量：**4045 passed · 21 skipped · 0 failed**（含 COMPAT 守卫 + 文档守卫 +
  差分测试；G27 监测下同一结果）；
- 质量门禁 G21–G30 全 PASS（G27 零出站：框架出站 = 0；G28 断网等价 · G29 契约载体 ·
  G30 署名头覆盖率 100% · 新增 21 个 `.py` 文件均带署名头）；
- `gate_G29_contract_carrier.py --check-compat`：严格判定通过（COMPAT 覆盖契约 ∪ 门面两层 ·
  `Command` = 部分等价 · README 仅指针）；
- 人工复核：`COMPAT.md` 已按发起者要求精简（约 122 KB → 约 42 KB），新增 `## 特性表`（19 行 ·
  与 `harness/demo/features/` 脚本及 `docs/features/` 文档一一对应），删除过程性历史叙述，
  保留现行事实 + 可溯源锚点 + 全部机读段（59 行）/ 18 项覆盖表 / 下游承接行 / 证据与来源。

## 4. 结论

- **代理预跑：PASS**（19/19 特性证明脚本 PASS · 文档 / 矩阵 / 门禁守卫全绿 · 零 `src/`
  改动 · 零新增公开符号 · 零出站）。
- **发起者人工验收**：（逐个跑完 §3.2 后在此签署）

  > 人工验收结论：☐ 通过　☐ 有问题（记入 §5）　　签署：__________　日期：__________

## 5. 遗留问题 / 观察记录

### 5.1 验收过程中发现并已修正（在 demo 编写 / COMPAT 梳理阶段）

1. **COMPAT.md 过期事实修正**：`Runtime` 行旧措辞称 `heartbeat` 不交付、缺失/不符；
   实际 B30F1 已交付 `Runtime.heartbeat`（Q1=A · 6 字段），已更新为「已交付；
   `server_info` / `control` 不交付」。`NodeTimeoutError` 行旧称「载体不抛」→ 更新为
   「async 超时计时强制时真实抛出（B30F1）」。
2. **子图共享 reducer 键怪癖**（非缺陷）：父节点已写入的 reducer 键在子图合并时会出现
   两次——已与上游 `langgraph 1.2.11` 双跑确认输出逐字一致（上游同款怪癖），在
   `10_subgraphs.py` 与 `docs/features/10_subgraphs.md` 明确告知。
3. **Store `batch` 排序怪癖**（非缺陷）：同批 `GetOp`/`SearchOp` 看不到同批 `PutOp`
   写入——与上游 `InMemoryStore.batch` 逐字一致，在 `14_store.py` 与特性文档说明。
4. **README / 文档示例修正**：旧 README 最小图示例使用裸 dict 作 schema
   （`StateGraph({"value": int})`）——freegraph 要求 TypedDict / dataclass / 鸭子类 schema
   （`InvalidSchemaError`）。已统一改为 `TypedDict` 并在 QuickStart 明示该约束；文档内
   Python 代码块全部通过 `ast.parse` 且关键示例已实际执行验证。
5. **HTML 报告可读性改进**：证明点（✔/✘）按节内联渲染在各自报告卡片中（而非仅顶部汇总），
   `17_visualization.html` 内嵌两张本地渲染 PNG。

### 5.2 向上游对齐口径提交的观察项（供发起者裁定 · 本 feature 未改 `src/`）

- **`stream()` / `astream()` 的 checkpoint 写入仅在 `stream_mode` 含 `"checkpoints"`**：
  这是 B8F2 FR-028 / B15F1 H-12 的**冻结语义**（其余六档忽略 checkpointer）；
  而上游 `langgraph 1.2.11` 在任意 `stream_mode` 下都会持久化快照（已实测对比）。
  本 feature 按「零 `src/` 改动」纪律**未改动**，在 `15_async.py`、`docs/features/04_streaming.md`、
  `docs/features/05_checkpointing.md` 等处如实记录该边界，并保留在 `COMPAT.md`
  `CompiledGraph` 行的差异说明中。若发起者要求严格对齐上游，建议另立 runtime 增量
  （改动 `_stream_main_loop` / async 循环 + 对应冻结契约与测试）。
- **`stream_events()` 的 `.subgraphs` 恒空**：B27F1 明确不承接（能力边界现状 · 承接方已登记），
  文档如实说明。

### 5.3 本次交付物清单（B34F1）

| 交付 | 位置 |
|---|---|
| COMPAT.md 精简 + 特性表 + v1 完结总账 | `COMPAT.md` |
| 特性证明脚本（19 个）+ 共享报告工具包 + 总运行器 + HTML 报告 | `harness/demo/features/`（产物 `out/` 已加入 `.gitignore`） |
| 开发者文档（总览 / 快速上手 / 3 篇场景指南 / 19 篇特性文档 / 4 篇 JSON schema / 索引） | `docs/` |
| README 更新 | `README.md` |
| 示例级图描述交换格式（B6F1 裁定 15 归并）+ GAP-4 5 键示例级重建 | `docs/schemas/graph-exchange.md` · `docs/schemas/event-stream.md` §5 · `18_json_exchange.py` · `09_fanout.py` |
| 关联守卫同步（B34F1 机读行措辞白名单 / Store 事实断言 / B35F1 注记落点） | `tests/facade/test_facade_gates.py` · `tests/contracts/test_b24f1_compat.py` · `tests/runtime/test_b35f1_manual_record_guard.py` |
