# B11F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B11F1 spec 做「**B1F1 载体对齐 + v1.0 runtime/export 完整性**」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B11F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b11f1-send-fanout` 结尾。
> `.specify/feature.json` 已切到 B11F1；**如果仍指向 B1F1 / 其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B11F1（`Send` 动态 fan-out / map-reduce）** 的现有 spec 做一次**增量修订**。B11F1
**已经交付**（`tasks.md` 95/95 已完成；fan-out 运行期已落地），本次不是重写，而是让 spec 与
**当前代码 / B1F1 2026-12-03 载体对齐 / COMPAT.md 的 B11F1 行（串行第 3 步）**一致，并
按 **v1.0 圆满定义**审计它的 runtime 完整性与「数据可导出 / 可被调用」能力。

本次 **只在 spec 层面工作**：

- 修改 `specs/b11f1-send-fanout/spec.md`；
- 在 spec 中登记对 `plan.md` / `tasks.md` / `contracts/send-contract.md` /
  `contracts/upstream-parity.md` / `COMPAT.md` / 下游 spec 的后续回溯修订义务；
- **不要**本轮直接改 `plan.md` / `tasks.md` / `src/` / `tests/`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（本次审计的镜头）

发起者 2026-12-04 的定义（逐条作为审计判据）：

1. **runtime 是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游 LangGraph 的全部
   runtime 能力**，**不允许留给后续 v2**；日后发现更优秀的 runtime 设计，应积极更新本项目。
2. **可视化必须做到三点**：
   - 图可以导出 **mermaid**；
   - **运行时事件流数据可导出**，能加载到第三方平台（如 **LangFuse**）；
   - 图框架**不亲自实现交互式调试 IDE**，但**必须留下可调用的钩子 / 接口 / SDK**，让后续
     开发者基于图框架开发自己的 IDE / RPA 工具。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B11F1 的边界**：B11F1 不负责全部 runtime 与全部可视化；它必须把自己范围内的
> **fan-out 任务 / 事件数据**做成**可导出、可被调用**，并把任何跨 feature 的 runtime 缺口
> 登记到 **v1 owner**（B27F1 / B29F1 / B30F1 / B34F1 / B35F1 等），**不得写成「v2」**。
> 参考 `harness/reports/图框架的行业定位.md` 的 L1/L2/L3 分层与「数据面」结论。

### 3. 先读这些文件（按顺序）

1. `harness/proposals/立项书.md`（定位 / 范围 / §5.3 契约 / §9 验收）
2. `.specify/memory/constitution.md`（原则 I / III / VII / XI / XII；尤其原则 XI「上游优先」）
3. `COMPAT.md` 的 **B11F1** 行、`## 4. 串行实施顺序` **第 3 步**、
   `## 4.3 依赖边` 的 `B1F1 → B11F1 / B9F1`、`## v1 圆满清单` 与 `B27F1 / B29F1 / B30F1 /
   B34F1 / B35F1` 的 v1 定位
4. `harness/reports/图框架的行业定位.md`（重点：§2 可视化的三层 · §2.3 v1 做到了哪 ·
   §6 对 freegraph 的定位结论）
5. `specs/b1f1-contracts-core/spec.md` 的 `## 2026-12-03 B1F1 载体对齐（增量）`
   （`Send` / `Command.goto` / `RunConfig` / `Interrupt` / `PregelTask` / `TimeoutPolicy`）
6. `specs/b11f1-send-fanout/spec.md`（**旧基线**，132KB；重点 H-1…H-4、P-01…P-14、X-1…X-6、
   F-1…F-14、FR-001…、SC-001…、Key Entities、Out of Scope、末尾的 2026-12-03 承接注记）
7. `specs/b11f1-send-fanout/plan.md` / `tasks.md`（只读；确认哪些是历史 / 已交付）
8. `specs/b11f1-send-fanout/contracts/send-contract.md` 与
   `contracts/upstream-parity.md`
9. 当前代码 / 测试（只读）：
   - `src/freegraph/contracts/types.py`（`Send` / `TimeoutPolicy` / `Command.goto`）
   - `src/freegraph/runtime/_fanout.py` / `runtime/superstep.py` / `runtime/_routing.py`
   - `tests/runtime/test_send_fanout.py` / `test_send_contract.py`
   - `tests/contracts/test_architecture.py`（L1 符号面 23）
   - `tests/differential/parity_probe.py`（D-29…D-37）
10. 下游 / 相邻 spec（只读其承接条款）：
    - B8F1（条件边返回 `Send`）
    - B9F1（`Command.goto` 解析）
    - B13F1（`recursion_limit` 计入 fan-out 轮）
    - B14F1 / B15F1（pending writes / `task_id` / 中断现场）
    - B18F1 / B19F1 / B20F1 / B20F2（span / trace / 导出）
    - B24F1（COMPAT 矩阵）
    - B27F1（子图）/ B29F1（节点策略 / `timeout`）/ B30F1（async）/ B34F1（IDE 接口 /
      SDK）/ B35F1（OTLP / LangFuse 对接）
11. 上游源码：`langgraph 1.2.11`
    - `langgraph/types.py` 的 `Send` / `Command` / `TimeoutPolicy`
    - `langgraph/pregel/_algo.py` 的 SEND/PUSH 任务、任务路径 / 顺序
    - `langgraph/graph/state.py` 的 `_control_branch` / `Send` 分派
    - 行号必须标注版本；**不得用其他补丁版的行号冒充 1.2.11**。

### 4. 必须知道的现状冲突（不要沿用旧 spec）

旧 B11F1 spec 是 **2026-11-14** 的冻结记录；B1F1 2026-12-03 已完成载体对齐，B11F1 spec 中
仍有旧口径。至少有以下冲突：

| 旧 B11F1 spec 的口径 | 当前代码 / 权威 |
|---|---|
| H-3 / P-02 / X-5：`Send` 是 **frozen + 不可哈希 + 无 `timeout`**，且「类型变更不属本 feature」 | B1F1 2026-12-03：`Send` **可变 + 可哈希 + `timeout: TimeoutPolicy \| None`**；**`TimeoutPolicy` 已是公开符号**；公开符号面 **23** |
| `Send` 只有 `node` / `arg` 两字段 | 现行三字段：`node` / `arg` / `timeout`（`timeout` keyword-only） |
| `Command.goto` 缺省 `None`（contracts/send-contract.md §6.2） | 现行缺省 **`()`**（`Command()` 合法；显式 `None` 仍容忍） |
| F-5 / contracts/send-contract.md §6.4：`freegraph.contracts.__all__` **20 → 21** | 现行 **23**（B1F1 的 `Interrupt` / `PregelTask` / `TimeoutPolicy` 等） |
| Key Entities：`Send` = 不可变记录（`node` / `arg`） | 现行 **可变 + 可哈希 + 三字段** |
| SC-014 / SC-015：断言「不可哈希」/「21 个符号」 | 现行应断言「可哈希 / `arg` 不可哈希时 hash 失败」/「23 个符号」 |
| Out of Scope：`Send` 的可变性 / 哈希性 / `timeout` 属「上游对齐批次 P3-8」 | 已由 **B1F1 2026-12-03 关闭**；B11F1 必须同步，不得再写「不属本 feature」 |
| Out of Scope：`async` 属 **v2** | `async` 属 **B30F1（v1 新 feature）**；不得写 v2 |
| 代码 / spec：`Send.node == Command.PARENT`「子图属 **v2** 能力」 | 子图属 **B27F1（v1 新 feature）**；不得写 v2 |
| Out of Scope：可观测面（trace/span）全部归 B19F1 | B11F1 **必须补 fan-out 任务 / 事件的导出数据契约**；B19F1/B20F1/B20F2/B35F1 承接落盘与第三方对接 |

**因此本次不是重写历史，而是「增量修订」**：

- 保留旧内容并标注「历史基线（2026-11-14）」；
- 新增「2026-12-04 B11F1 载体对齐与 v1.0 runtime/export 补全（增量）」章节；
- 任何旧断言与新结论冲突时，**替换该条为历史注记 + 新口径**，不要留下两套互相矛盾的 MUST；
- 不要删除历史，除非该条已被上游 / 代码彻底证伪且你给出替换位置。

### 5. B11F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B11F1 行（串行第 3 步）与 v1.0 圆满定义：

1. **载体对齐（随 B1F1）**：`Send` 可变 / 可哈希 / `timeout`；`Command.goto` 缺省 `()`；
   `TimeoutPolicy` 公开；L1 符号面 23。B11F1 **运行期 fan-out 语义不变**。
2. **`Send.timeout` 的运行期承接**：当前 `_FanOutTask` 只有 `target` / `arg` / `index` /
   `suppresses_static`，**不携带 `timeout`**。必须决定：B11F1 是否把 `timeout` 带入 fan-out
   任务元数据 / 导出数据；实际执行是否归 **B29F1（v1 第 18 步）**。
3. **数据可导出 / 可被调用**：fan-out 任务必须能被 `stream()` / `TraceSink` / `TraceRecord`
   / JSONL / 第三方（LangFuse）重建：至少需要 `producer_task_id` / `target` / `send_index` /
   `timeout` / `arg` 的 **JSON-safe** 投影；`arg` 可为任意对象 ⇒ 需要投影 / 钩子策略。
4. **v1 vs v2 重新分类**：把 B11F1 spec 中的 `async (v2)`、`子图 (v2)` 等改为对应的
   **v1 feature**（B30F1 / B27F1），并把跨 feature 缺口登记到 v1 owner。
5. **上游对齐审计**：更新 `P-02`（`Send` 载体）为 **SAME**，关闭 `X-5` / `F-7`（P3-8）；
   审计 `pregel/_algo.py` 的 fan-out 任务路径 / 顺序 / `PUSH_TRIGGER` 与当前实现。
6. **下游回溯**：B8F1 / B13F1 / B14F1 / B15F1 / B19F1 / B20F1 / B20F2 / B24F1 / B27F1 /
   B29F1 / B30F1 / B34F1 / B35F1 的承接条款。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出推荐选项和理由。
不要问上游已有明确答案的点；只问下面这些「上游没有唯一答案 / 与现有 feature 冲突 / v1.0 圆满定义需要拍板」的点。

#### Q1. `Send.timeout` 的运行期归属

上游 `Send.timeout` 是 `TimeoutPolicy | None`；freegraph 当前 fan-out 任务不携带 timeout，
超时执行原计划归 **B29F1（v1 第 18 步）**。

- **A（推荐）**：B11F1 把 `timeout` **带入 fan-out 任务元数据 / 导出数据**；实际执行归
  **B29F1（v1）**；B11F1 加「timeout 不被静默丢弃」的断言，并把 B29F1 登记为 v1 承接方；
- B：B11F1 现在就实现 `run_timeout` 的 fan-out 任务执行（扩大本 feature 范围，需新增运行时
  计时 / 取消 / 并发交互测试）；
- C：B11F1 继续忽略 timeout，留给 B29F1（会留下「载体有、运行期静默丢」的中间态，不推荐）。

#### Q2. fan-out 任务 / 事件的导出数据契约

`stream()` / `TraceSink` / `TraceRecord` 目前已有触发源/并发组等字段；v1.0 要求数据可导出到
LangFuse 等第三方。

- **A（推荐）**：B11F1 增补一个 **fan-out 描述符**（`producer_task_id` / `target` /
  `send_index` / `timeout` / `arg` 的 JSON-safe 投影），由 B19F1 / B20F1 / B20F2 / B35F1 承接
  落盘与第三方对接；
- B：只暴露 `target` / `task_id`（沿用当前 D-5 的最小口径，不满足「数据可导出」的完整性）；
- C：不新增字段，完全依赖 B19F1（B11F1 无导出契约，不推荐）。

#### Q3. `Send.arg` 的 JSON-safe 投影策略

`Send.arg` 可为任意对象（含不可哈希 / 非 JSON 对象）；导出到 trace / JSONL / LangFuse 需要策略。

- **A（推荐）**：**best-effort** 投影（优先 `to_jsonable()` / `dict` / 基本类型；否则
  `repr` 兜底），并保留一个**可替换的序列化钩子**；运行期 `arg` 本身仍逐字传递；
- B：严格 JSON——不可序列化即失败（会改变现有 fan-out 的接受面，不推荐）；
- C：不导出 `arg`（第三方无法重建 fan-out 载荷，不推荐）。

#### Q4. 跨子图 `Send` / `Command.PARENT` 的归属

当前 `Send.node == Command.PARENT` 抛 `NotImplementedError`，代码注释写「子图属 v2」；
但 `COMPAT.md` 的 **B27F1 是 v1 新 feature**（子图 / 跨层 `Send`）。

- **A（推荐）**：B11F1 只登记缺口，**B27F1（v1）** 承接跨子图 `Send` / `PARENT`；把
  「v2」措辞改为「B27F1（v1）」；
- B：B11F1 现在就实现跨子图 `Send`（扩大范围，且依赖 B27F1 的 `checkpoint_ns`）；
- C：保留 `NotImplementedError` 并继续写 v2（违反「v1 对齐全部 runtime」的定义）。

#### Q5. v1.0 runtime 缺口的边界

B11F1 只负责 `Send` fan-out；但 v1.0 要求 runtime 完整、无 v2 推迟。

- **A（推荐）**：B11F1 只补齐自己的 fan-out 运行期 / 导出；把 async / 子图 / 节点 timeout /
  IDE SDK / OTLP 第三方对接分别登记到 **B30F1 / B27F1 / B29F1 / B34F1 / B35F1（均为 v1）**，
  并逐条写明 owner 与验收；
- B：B11F1 吸收全部 runtime / 导出缺口（范围失控，不推荐）；
- C：继续把部分 runtime 留给 v2（与发起者定义冲突，不允许）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-04 B11F1 载体对齐与 v1.0 runtime/export 补全（增量）`；
   旧 `## Requirements` / `Upstream Parity` / `Key Entities` / `Out of Scope` 保留，
   但逐条标注哪些是历史、哪些被本增量替代。
2. **新增/修订的 FR 必须可测试**，至少覆盖：
   - `Send` 可变 / 可哈希 / `timeout`（含 `arg` 不可哈希时 `hash` 失败）的载体断言；
   - `Command.goto` 缺省 `()`、显式 `None` / 空序列的区分；
   - fan-out 任务携带 `timeout` / `producer_task_id` / `send_index` 的元数据；
   - fan-out 任务 / 事件的 JSON-safe 导出字段（按 Q2/Q3 决定）；
   - `Send.node == PARENT` 的归属（按 Q4 决定）；
   - v1 runtime 缺口 owner（按 Q5 决定）。
3. **不得新增未批准公开符号**；本轮不新增 `TimeoutPolicy`（B1F1 已新增）；若需要新增其它
   公开符号，必须在 spec 中明确「破 23 符号冻结面 + 发起者追认」。
4. **不得改已交付运行期语义**：`Send` fan-out 的落点、入参替代、N 次调用、并发、错误、
   写入归并、`task_id`、pending writes、中断等**保持现状**；新增的 timeout / 导出字段必须是
   **只增 / 不改变既有行为**，并写明承接方。
5. **v1.0 完整性**：B11F1 spec 中不得再把 runtime 能力写成「v2」；`async` / 子图 / 节点
   timeout / IDE SDK / OTLP 第三方对接必须分别落到 **B30F1 / B27F1 / B29F1 / B34F1 / B35F1
   （v1）**，并写明验收判据。
6. **数据可导出 / 可被调用**：必须给出 fan-out 任务在 `stream()` / `TraceSink` /
   `TraceRecord` / JSONL / 第三方（LangFuse）中的**数据契约**；不得只写「归 B19F1」而不给字段。
7. **上游证据**：每条上游引用标注 `langgraph 1.2.11` + `路径:行号`；更新
   `P-02` / `X-5` / `F-7`（P3-8）时给出 B1F1 2026-12-03 的对应位置。
8. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b11f1-send-fanout/contracts/send-contract.md`（§6.2 / §6.4 / §6.5）
   - `specs/b11f1-send-fanout/contracts/upstream-parity.md`（P-02 / P-09）
   - `specs/b2f1-contracts-protocols/contracts/public-api.md`
   - `specs/b2f2-public-api-facade/contracts/facade-api.md`
   - `COMPAT.md`（B11F1 行 / `Send` 行 / `TimeoutPolicy` 行）
   - `harness/verification/B11F1/manual-verification.md`（发起者追认）
   - `tests/runtime/test_send_fanout.py` / `test_send_contract.py`
   - `tests/differential/parity_probe.py`（D-29…D-37）
   - `tests/contracts/test_architecture.py`（L1 = 23）
   - `plan.md` / `tasks.md`
9. **不要**修改 `src/`、`tests/` 或 `plan.md` / `tasks.md`；本轮只产出 spec 修订。
10. **澄清完成后**：
    - 写回 `specs/b11f1-send-fanout/spec.md`；
    - 重新校验 `specs/b11f1-send-fanout/checklists/requirements.md`；
    - 在完成报告中列出「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B11F1 spec 不再包含与当前代码 / B1F1 2026-12-03 / COMPAT.md 冲突的「现行」MUST；
- 旧口径以历史注记保留，新口径有明确来源（COMPAT / B1F1 增量 / 上游行号 / 当前代码）；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：B11F1 相关的 runtime / 导出缺口逐条有 **v1 owner**（B27F1 / B29F1 /
  B30F1 / B34F1 / B35F1 或本 feature），**没有「留给 v2」的 runtime 项**；
- **数据可导出 / 可被调用**：fan-out 任务 / 事件的字段、JSON-safe 投影、stream / trace /
  JSONL / 第三方路径已写清；
- 列出下一棒要更新的文件与 feature：
  - `plan.md` / `tasks.md`
  - `contracts/send-contract.md` / `contracts/upstream-parity.md`
  - `specs/b2f1-contracts-protocols/contracts/public-api.md` / B2F2 facade-api
  - `COMPAT.md`
  - 受影响测试与下游 feature（B8F1 / B13F1 / B14F1 / B15F1 / B19F1 / B20F1 / B20F2 /
    B24F1 / B27F1 / B29F1 / B30F1 / B34F1 / B35F1）
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新 plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks 的同步放到下一步**。
- 如果当前 active feature 不是 B11F1，先停止并告知我，不要动其他 feature 的 spec。
- 本提示词只用于 B11F1；不要把它当 B1F1 或后续 feature 的通用提示词。
- 参考资料：`harness/reports/图框架的行业定位.md`（L1/L2/L3、数据面、IDE 边界）·
  `COMPAT.md` 的 B11F1 行 / 串行第 3 步 / v1 圆满清单。
