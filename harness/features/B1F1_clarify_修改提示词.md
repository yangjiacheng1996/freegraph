# B1F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B1F1 spec 做「上游对齐 / 载体修正」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B1F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b1f1-contracts-core` 结尾。
> 当前 `.specify/feature.json` 可能仍指向 B33F1；**如果不是 B1F1，请先停止，让我切换
> feature 上下文**，不要在 B33F1 的 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B1F1 契约层**的现有 spec 做一次**增量修订**，目标是让 B1F1 与
`COMPAT.md` 的「B1F1 契约层 · 改」以及上游 `langgraph 1.2.11` /
`langchain-core 1.8.4` 的载体形态对齐，同时**不破坏**当前已经交付的运行时行为。

本次 **只在 spec 层面工作**：

- 修改 `specs/b1f1-contracts-core/spec.md`；
- 必要时在 spec 中登记对 `plan.md` / `tasks.md` / `contracts/public-api.md` /
  `COMPAT.md` 的后续回溯修订义务；
- **不要**本轮直接改 `plan.md` / `tasks.md` / 源码；
- **不要**进入 `/speckit.implement`。

### 2. 先读这些文件（按顺序）

1. `harness/proposals/立项书.md`（定位 / 范围 / §5.3 契约 / §9 验收）
2. `.specify/memory/constitution.md`（原则 I / III / VII / IX / XI / XII）
3. `COMPAT.md` 的 **B1F1** 行、`## 4. 串行实施顺序` 第 2 步、
   `## 4.3 依赖边` 的 `B1F1 → B11F1 / B9F1`
4. `specs/b1f1-contracts-core/spec.md`（**旧基线**）
5. `specs/b1f1-contracts-core/plan.md` / `tasks.md`（只读；确认哪些是历史）
6. `specs/b1f1-contracts-core/contracts/public-api.md`
7. `specs/b2f1-contracts-protocols/contracts/public-api.md`（**当前公开符号面的唯一权威**）
8. `src/freegraph/contracts/types.py`
9. 当前相关测试：
   - `tests/contracts/test_types.py`
   - `tests/contracts/test_errors.py`
   - `tests/runtime/test_send_contract.py`
   - `tests/runtime/test_command_*`
   - `tests/runtime/test_superstep_errors.py`
   - `tests/contracts/test_b19f1_contracts.py` / `test_b20f2_contracts.py`
   - `tests/differential/test_b24f1_matrix_parity.py`
10. 下游 spec（只读其承接条款）：
    - B9F1（`Command.goto` 运行期）
    - B10F1（`Interrupt` / resume）
    - B11F1（`Send` fan-out）
    - B13F1（`recursion_limit` 语义）
    - B14F1 / B15F1（checkpoint / JSON 载荷）
    - B18F1 / B19F1 / B20F1 / B20F2（`run_id` / span / trace）
11. 上游源码：`langgraph 1.2.11` + `langchain-core 1.8.4`
    - `langgraph/types.py` 的 `Send` / `Command` / `Interrupt` / `PregelTask`
    - `langchain_core/runnables/config.py` 的 `RunnableConfig`
    - 行号以 B1F1 spec 的 P 表要求为准；**不要用 1.8.5 的行号冒充 1.8.4**。

### 3. 必须知道的现状冲突（不要沿用旧 spec）

旧 `specs/b1f1-contracts-core/spec.md` 是 **2026-11-05** 的冻结记录，
现在已经与代码和后续 feature 冲突。至少有以下冲突：

| 旧 spec 的口径 | 当前代码 / 权威 |
|---|---|
| 公开符号面 8 个 | `freegraph.contracts.__all__` 已是 **22 个** |
| 不导出 `Send` | 当前已导出 `Send`（B11F1） |
| `Command()` 三语义位全空必须抛 `FreegraphError` | 当前 `Command()` **合法**（上游同款，无构造期校验） |
| `RunConfig` 四字段 | 当前 **9 字段** |
| 不含 `Interrupt` / `PregelTask` | 当前已存在 |
| `contracts/public-api.md` 仍写 8 / 20 个 | 实际权威是 B2F1 的 22 个 |

**因此本次不是重写历史，而是“增量修订”**：

- 在 spec 中保留旧内容并明确标注「历史基线（2026-11-05）」；
- 新增「2026-12-03 B1F1 载体对齐」增量章节；
- 任何旧断言与新结论冲突时，**替换该条为历史注记 + 新口径**，不要留下两套互相矛盾的 MUST；
- 不要删除历史，除非该条已被上游 / 代码彻底证伪且你给出替换位置。

### 4. B1F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B1F1 行：

1. `Send`：**可变 + 可哈希 + `timeout`**（撤销 Y-03）；
2. `Command.goto`：缺省值从 `None` → `()`（撤销 Y-01）；
3. `RunConfig` 注解：`run_id: uuid.UUID | None`、`recursion_limit: int`；
4. `Interrupt`：补 `from_ns` / `interrupt_id`，`id` 缺省 `placeholder-id`；
5. `PregelTask`：载体对齐。

但请注意：**这些改动是载体层，不应顺手改运行期语义**。运行期分别属于：

- `Send` fan-out：B11F1
- `Command.goto` 解析：B9F1
- `Interrupt` 生成 / resume：B10F1
- `RunConfig.run_id` 事件 / span：B8F2 / B18F1 / B19F1
- `PregelTask` 生成：B8F2 / B12F1 / B14F1

### 5. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出推荐选项和理由。
不要问上游已有明确答案的点；只问下面这些「上游没有唯一答案 / 与现有 feature 冲突」的点。

#### Q1. `recursion_limit` 的注解与默认值

上游 `RunnableConfig` 是 `recursion_limit: int`；但 B13F1 已冻结
`RunConfig.recursion_limit: int | None = None`，并把 `None` 定义为「未提供」，
默认落回 10007。

- A（推荐）：保留 `int | None` / 默认 `None`，在 COMPAT / spec 登记 **DIFF**；
- B：改成 `int` + 默认 10007，并回溯修订 B13F1 的「None = 未提供」；
- C：保留 `int | None`，另增独立的「有效上限」字段（不推荐，增加第二载体）。

#### Q2. `RunConfig.run_id` 的注解与运行期

上游是 `uuid.UUID | None`；freegraph 当前运行期生成 `uuid4().hex` 字符串，
且 `RunConfig.run_id` 被忽略（B8F2 X-5 / B18F1）。

- A（推荐）：只把**注解**改为 `uuid.UUID | None`；运行期仍用字符串、
  `RunConfig.run_id` 仍被忽略；登记「注解对齐 / 运行期忽略」的 DIFF；
- B：保留 `run_id: str | None`，在 COMPAT 登记 DIFF；
- C：把运行期 run_id 全量迁移为 `uuid.UUID`（会波及 stream / span / trace / 存储，
  不推荐在本 feature 做）。

#### Q3. `Send.timeout` 的载体

上游 `Send.timeout` 是 `TimeoutPolicy | None`；freegraph 目前没有公开
`TimeoutPolicy`（节点 timeout 属 B29F1）。

- A（推荐）：B1F1 先加 `timeout: float | timedelta | None = None`，
  不新增公开 `TimeoutPolicy`；完整策略留给 B29F1；
- B：B1F1 新增最小公开 `TimeoutPolicy`（会扩大 22 符号冻结面，需要额外追认）；
- C：B1F1 先不加 `timeout`，只做可变 / 可哈希；与 COMPAT 的 B1F1 行不一致。

#### Q4. `PregelTask` / `Interrupt` 的载体严格度

上游 `PregelTask` 是 `NamedTuple`；`Interrupt` 是 `dataclass(init=False, slots=True)`
（非 frozen），`id` 缺省 `placeholder-id`，有 `from_ns` / `interrupt_id`。
当前 freegraph 两者都是 `frozen dataclass`。

- A（推荐，最小改动）：保留 `frozen dataclass`，只补 `Interrupt.from_ns` /
  `interrupt_id` / `id="placeholder-id"`；`PregelTask` 字段对齐但保留 dataclass；
  登记「载体形态 DIFF」；
- B（严格对齐）：`PregelTask` 改 `NamedTuple`，`Interrupt` 改非 frozen；
  同步更新 `dataclasses.fields` 等下游测试；
- C：只补字段，不改任何载体形态（可能不足以满足 COMPAT 的「载体对齐」）。

#### Q5. B1F1 的测试 / 下游文档更新范围

载体一改，现有测试会红（`Send` frozen / `__hash__ is None`、`Command().goto is None`、
`Interrupt` id、`dataclasses.fields(PregelTask)`、B24F1 矩阵的 `Command.goto` DIFF 等）。

- A（推荐）：B1F1 **同批更新**受影响测试与文档，保证 B1F1 合入时全量绿；
  B11F1 只补运行期 fan-out，不再重复改载体；
- B：B1F1 只改载体，测试留给 B11F1 / B9F1 / B10F1 各自更新（会留下中间红，
  不推荐）；
- C：先只改 `contracts/types.py`，其余全部后续（不推荐，会破坏「每 feature 可独立合入」）。

### 6. 修改 spec 的硬性要求

1. **增量而不是重写**：在 spec 顶部或合适位置新增：
   `## 2026-12-03 B1F1 载体对齐（增量）`；
  旧 `## Requirements` 等章节保留，但逐条标注哪些是历史、哪些被本增量替代。
2. **新增/修订的 FR 必须可测试**，至少覆盖：
   - `Send` 可变 / 可哈希 / `timeout`（含「arg 不可哈希时 `hash` 也失败」的上游同款边界）；
   - `Command.goto` 缺省 `()`，并与 `None` / 空序列的语义区分；
   - `RunConfig` 注解（按 Q2 决定）；
   - `Interrupt.from_ns` / `interrupt_id` / `id` 缺省（按 Q4 决定）；
   - `PregelTask` 载体（按 Q4 决定）；
   - `recursion_limit` 语义（按 Q1 决定）。
3. **不得新增未批准的公开符号**；如 Q3 选 B 新增 `TimeoutPolicy`，必须在 spec 中
   明确「破 22 符号冻结面 + 追认」。
4. **不得改运行期行为**；每一条载体变更都要写明「运行期承接方」：
   B9F1 / B10F1 / B11F1 / B13F1 / B18F1 / B19F1 / B20F1 / B20F2。
5. **不得把旧 spec 直接当权威**：如果旧 spec 与当前代码 / B2F1 public-api 冲突，
   以当前代码 + B2F1 public-api + COMPAT 为准，并把旧条改为历史注记。
6. **冻结面流程**：在 spec 中登记需要回溯修订的文件：
   - `specs/b1f1-contracts-core/contracts/public-api.md`
   - `specs/b2f1-contracts-protocols/contracts/public-api.md`
   - `tests/facade/test_api_snapshot.py`（若受影响）
   - `COMPAT.md` 的 `Y-01` / `Y-03` 与相关行
   - `harness/verification/B1F1/manual-verification.md` 的发起者追认
7. **不要**修改 `src/`、`tests/` 或 `plan.md` / `tasks.md`；本轮只产出 spec 修订。
8. **澄清完成后**：
   - 写回 `specs/b1f1-contracts-core/spec.md`；
   - 重新校验 `checklists/requirements.md`；
   - 在完成报告中列出「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 7. 完成标准

- B1F1 spec 不再包含与当前代码 / B2F1 public-api 冲突的「现行」MUST；
- 旧口径以历史注记保留，新口径有明确的来源（COMPAT / 上游行号 / 现有代码）；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- 列出下一棒要更新的文件与 feature：
  - `plan.md` / `tasks.md`
  - `contracts/public-api.md` / B2F1 public-api
  - `COMPAT.md`
  - 受影响测试与下游 feature
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新 plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks 的同步放到下一步**。
- 如果当前 active feature 不是 B1F1，先停止并告知我，不要动 B33F1 的 spec。
- 本提示词只用于 B1F1；不要把它当 B33F1 或后续 feature 的通用提示词。
