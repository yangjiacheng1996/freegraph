# B14F1 修改提示词（`/speckit.clarify` 用）—— `CheckpointTupleShape` 只读属性类型兼容修正

> **用途**：对**现有** B14F1 spec（Checkpointer 协议 + `MemorySaver` · 已交付 ·
> 含 2026-12-07 十三法真实现增量）做一次**增量修订**：修复 L1 私有形状镜像
> `CheckpointTupleShape` 与 L4 frozen dataclass `CheckpointTuple` 的静态类型不兼容，
> 使 freegraph 自身的 `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` 在静态类型上
> 真正满足公开协议 `Checkpointer`。
>
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
> **它不是新建 feature**：`CheckpointTupleShape` 的 owner 是 B14F1（见下文证据）。
>
> **执行前必须确认 active feature 是 B14F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b14f1-checkpointer-memory-saver` 结尾。
> 当前 `.specify/feature.json` 可能仍指向其他 feature；**如果指向的不是 B14F1，
> 请先停止并告知发起者切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B14F1（Checkpointer 协议 + `MemorySaver` · 已交付 · 含 2026-12-07 十三法
真实现增量）** 的现有 spec 做一次**增量修订**：修正 `CheckpointTupleShape` 的成员
声明，使 L4 frozen dataclass `CheckpointTuple` 结构性满足该 Protocol，从而
`SqliteSaver` / `AsyncSqliteSaver`（以及 `MemorySaver`）在静态类型上满足公开
`Checkpointer` 协议。

**缺陷证据（freegraph 实测 · 2026-12-21）**：

- `src/freegraph/contracts/_checkpoint_tuple.py` 的 `CheckpointTupleShape` 当前为：

  ```python
  class CheckpointTupleShape(Protocol):
      snapshot: StateSnapshot
      pending_writes: tuple[tuple[str, str, Any], ...]
      scheduler: dict[str, Any]
  ```

  三个成员按**可变变量**声明（缺省 `@property`）。
- `src/freegraph/persistence/_types.py` 的 `CheckpointTuple` 是
  `@dataclass(frozen=True, slots=True)`——其字段是**只读属性**。
- mypy 结构性检查要求 Protocol 的可变成员必须可写 ⇒
  `CheckpointTuple` **不满足** `CheckpointTupleShape`：
  - `SqliteSaver.get_tuple` / `aget_tuple` 返回 `CheckpointTuple | None`、`list` 返回
    `Iterator[CheckpointTuple]`（`src/freegraph/persistence/sqlite.py:339,366,1053`），
    与协议返回 `CheckpointTupleShape` 冲突；
  - `SqliteSaver.with_allowlist` 返回 `SqliteSaver`，而 `SqliteSaver` 因上述冲突静态
    不满足 `Checkpointer`，连带与协议 `with_allowlist -> Checkpointer` 冲突；
  - 结果：`SqliteSaver` / `AsyncSqliteSaver` 静态不满足 `Checkpointer`，下游 freechain
    的 `create_agent(checkpointer=SqliteSaver(...))` 会触发 mypy 报错，现有
    `tests/test_persistence.py` 只能以 `cast("Checkpointer", ...)` 绕过（freechain
    AGENTS.md Q27 要求不得保留临时适配/绕行）。
- **运行期无问题**：`isinstance(saver, Checkpointer)` / 图执行 / 持久化全部正常；
  缺陷仅存在于公开类型契约层。
- 最小修法已验证（mypy 夹具）：把 `CheckpointTupleShape` 三个成员改为**只读
  `@property`** 声明后，`@dataclass(frozen=True, slots=True)` 可满足 Protocol：

  ```python
  class CheckpointTupleShape(Protocol):
      @property
      def snapshot(self) -> StateSnapshot: ...
      @property
      def pending_writes(self) -> tuple[tuple[str, str, Any], ...]: ...
      @property
      def scheduler(self) -> dict[str, Any]: ...
  ```

**先读并核对的既有事实（不得与之矛盾）**：

- `COMPAT.md`：
  - **Checkpointer 协议行**（:129 · 十三法方法名逐字对齐 ·「返回类型收紧」· 实现
    `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` 真实现）；
  - **B14F1 行**（:66 · 十三法真实现 · `specs/b14f1-checkpointer-memory-saver/`）；
  - **B15F1 行**（:67 · `SqliteSaver` 真实现 · spec :1415 引用 `CheckpointTupleShape`
    形状镜像）；
  - **B2F1 行**（:61 · `Checkpointer` 十三法协议面原始 owner）；
  - 串行步 9（B14F1）/ 步 10（B15F1）/ 步 29（B30F1 async）。
- `specs/b14f1-checkpointer-memory-saver/spec.md`：
  - **增量裁定 17**（:1346 起 · 十三法载荷类型收紧走契约修订 · 方案 A = L1 私有
    形状镜像 `CheckpointTupleShape`）；
  - **FR-117**（:1479 · 十三法返回类型收紧）、**SC-110**（:1530 · `Any` 出现次数 == 0）；
  - 2026-12-07 增量节（:1085 起）· 增量回溯修订义务表（:1627 起 · R-2 `protocols.py`）·
    「当前限制与判据生效条件」· 下游承接 / 未见事项登记；
  - 形状镜像设计约束：**typing-only**、**不进任何 `__all__`**（契约层 27 不变）、
    **L1 → L4 零 import**（G25 门禁）、**L4 载体 `CheckpointTuple` 零改动**（仍是唯一
    运行期载体）、2 处运行期注解解析冻结测试（`test_architecture.py::TestPublicSymbolAnnotations` ·
    `test_protocols.py::TestAnnotationStructureFallback`）。
- `specs/b15f1-sqlite-saver-state-history/spec.md`：:1415 引用 `CheckpointTupleShape`
  形状镜像；`SqliteSaver` 十三法签名 / 序列化边界不因本轮改动而变。
- `specs/b30f1-async/spec.md`：async `aget_tuple` / `alist` 等返回类型使用同一
  `CheckpointTupleShape`；本轮修好形状后应确认异步面静态通过（预期无需改签名）。
- 当前实现（只读）：`src/freegraph/contracts/_checkpoint_tuple.py`、
  `src/freegraph/contracts/protocols.py:173,175,212,221`、
  `src/freegraph/persistence/_types.py:27`、`src/freegraph/persistence/sqlite.py`。
- 下游证据（只读参照）：`../freechain/AGENTS.md` Q27 / Q38、`../freechain/
  harness/weekly/2026W52.md` P2-17、`../freechain/tests/test_persistence.py` 的
  `cast("Checkpointer", ...)`。**不在 freegraph 仓库修改 freechain。**

### 2. 必须遵循的宪法与边界

- 原则 **I / II**：零 LangSmith / 内核纯净 / 零第三方运行时依赖（`dependencies = []`）；
  不得 import pydantic / 第三方类型检查库进运行时。
- 原则 **VII / VIII / XI / XII**：契约冻结、拆分而不删、上游优先、破冻结面走登记 +
  追认程序。
- **B14F1 形状镜像既有约束必须保留**：`CheckpointTupleShape` 仍为 L1 typing-only
  Protocol（非 `runtime_checkable`、不进 `__all__`、不新增运行期载体、不改 L4
  `CheckpointTuple`、不引入 L1 → L4 import、不触碰 G25 门禁与运行期注解冻结面）。
- 本次**只在 spec 层面工作**：
  - 修改 `specs/b14f1-checkpointer-memory-saver/spec.md`；
  - 在 spec 中登记后续需要同步的 `COMPAT.md` / 下游 spec（B15F1 / B30F1 / B2F1）/
    `harness/verification/B14F1/acceptance.py` / `plan.md` / `tasks.md` 的回溯义务；
  - **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
  - **不要**进入 `/speckit.implement`。

### 3. 必须新增/修订的内容（供 spec 增量节覆盖）

1. **背景与根因**：记录 `CheckpointTupleShape` 可变成员 vs frozen dataclass 只读属性
   导致的静态不兼容；明确运行期无影响、仅类型契约缺陷；给出 mypy 证据（`SqliteSaver` /
   `AsyncSqliteSaver` 不满足 `Checkpointer`）。
2. **增量裁定 / 决策**：把 `CheckpointTupleShape` 的三成员改为只读 `@property`
   （推荐）或 clarify 选定的等价方案；说明是否保持镜像 typing-only / 私有 / 不改
   `__all__` / 不改 L4 载体；说明 `CheckpointTuple` frozen 语义不变。
3. **功能需求（FR）**：形状镜像必须只读声明；`CheckpointTuple` 结构性满足镜像；
   全部 `Checkpointer` 声明的返回类型（`get_tuple` / `list` / `get` / async 家族 /
   `with_allowlist` 等）在 `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` 上静态
   可通过；不得放宽/删除既有静态返回类型收紧。
4. **成功标准（SC）**：可判定的静态回归判据（mypy / 既有类型检查门禁下
   `SqliteSaver` / `AsyncSqliteSaver` / `MemorySaver` 可直接赋给 `Checkpointer`；
   `CheckpointTuple` 可赋给 `CheckpointTupleShape`；下游 freechain 可移除 cast）；
   运行期零回归；`contracts.__all__` / G25 / 冻结注解解析测试不变。
5. **偏离/兼容矩阵与回溯义务**：登记 `COMPAT.md`（Checkpointer 行备注，若需要）/
   `specs/b15f1-...`（引用 `CheckpointTupleShape` 处知情）/ `specs/b30f1-async`
   （async 面静态回归）/ `harness/verification/B14F1/acceptance.py` / `plan.md` /
   `tasks.md` 的后续修订义务。
6. **验收与门禁**：明确静态类型检查的最小回归载体（若 freegraph 现有门禁无 mypy，
   由 clarify 决定新增最小类型检查夹具或契约断言），不引入第三方运行时依赖。
7. **当前限制与发布**：记录这是类型契约 patch（运行期零行为变化）；版本/发布与下游
   freechain 依赖下限调整作为后续承接义务（本轮不改版本号）。
8. **拆分而不删**：保留旧条文并追加修订注记，不覆盖历史。

### 4. 必须先问发起者的决策点（每次只问一个问题；中文；带推荐选项与理由）

请逐个提问，**最多 5 个**（`/speckit.clarify` 本身的限制）：

1. **Q1：修复形态**——如何修复静态不兼容？
   - **推荐**：仅将 `CheckpointTupleShape` 三字段改为只读 `@property`（typing-only
     Protocol 调整；不改 L4 `CheckpointTuple` / `Checkpointer` 签名 / 运行期）。
     mypy 夹具已证实 frozen dataclass 可满足只读 property Protocol。
   - 备选：修改 `Checkpointer` 返回类型引用（可能触及 L1/L4 分层与 G25，不推荐）。
2. **Q2：静态回归门禁载体**——freegraph 当前未见 mypy 配置；是否新增最小类型检查
   夹具/门禁？
   - **推荐**：在契约测试/验收脚本中增加类型赋值夹具（例如
     `saver: Checkpointer = SqliteSaver(...)` / `AsyncSqliteSaver(...)`）并用现有或
     最小 mypy 检查覆盖；保持零运行时依赖（mypy 仅 dev）。
   - 备选：仅以注释/手工验证记录，不新增门禁。
3. **Q3：形状镜像边界**——是否维持既有方案 A 约束（typing-only、非
   `runtime_checkable`、不进 `__all__`、不改 L4 载体、不引 L1→L4 import）？
   - **推荐**：全部维持；只改成员声明形态。
4. **Q4：下游同步范围**——B15F1 / B30F1 / B2F1 是否需要各自 spec 增量？
   - **推荐**：仅在本增量登记知情/回归义务，不新开 spec；确认
     `SqliteSaver` / `AsyncSqliteSaver` 签名无需改动。
5. **Q5：文档/COMPAT 与发布**——是否更新 `COMPAT.md` Checkpointer 行备注、以及
   patch 版本发布后通知下游 freechain 移除 cast？
   - **推荐**：COMPAT 仅补注记（行为语义不变）；发 patch 版本后由 freechain 提升依赖
     下限并删 cast。

### 5. 必须检查的冲突/旧口径

| 旧口径/现状 | 本次需要如何处置 |
|---|---|
| `_checkpoint_tuple.py` docstring 称 L4 `CheckpointTuple`「结构化地满足」镜像 | 实际 mypy 不满足（只读 vs 可变）；修正该表述并记录根因 |
| 增量裁定 17 / FR-117 / SC-110：返回类型收紧为 `CheckpointTupleShape` | 保留收紧结论；只修镜像声明，不放松返回类型约束 |
| 方案 A 约束：L1 私有镜像、不进 `__all__`、L4 零改动、G25 零 import | 严格保留，不因修类型引入 import/公开符号/运行期载体 |
| `Runtime` / `Protocol` 冻结的运行期注解解析测试 | 只读 property 仍为可运行期解析注解；不得破坏 `get_type_hints` 与协议结构断言 |
| B15F1 spec :1415 / B30F1 async 同用形状镜像 | 登记知情与静态回归义务；不改其运行时签名 |
| freechain 测试中的 `cast("Checkpointer", ...)` | 作为下游证据记录；本轮不改 freechain，发布后由 freechain 移除 |
| 本轮只改 spec | 不改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；不进入 `/speckit.implement` |

### 6. 本次输出要求

- 在 `specs/b14f1-checkpointer-memory-saver/spec.md` 追加带日期的增量节（例如
  `## 2026-12-21 B14F1 增量：CheckpointTupleShape 只读属性类型兼容修正`），按现有
  spec 风格写明：背景/根因、Clarifications、裁定/决策、增量 FR / SC、偏离与回溯义务、
  验收/测试/发布说明；
- 遵守「拆分而不删」；不新建 spec 文件夹；
- 完成后向发起者汇报：确认了哪些决策、修改了 spec 哪些章节、后续应执行
  `/speckit.plan` 还是先补 plan/tasks。

### 7. 使用备注

- 如果当前 active feature 不是 B14F1，先停止并告知用户切换 `.specify/feature.json`
  上下文，不要修改其他 feature spec。
- 本次仅修改 B14F1 spec；源码、测试、COMPAT、verification 脚本的同步属于后续实施前
  义务，在 spec 的回溯修订义务表中列全即可。
- 核心约束总结：**B14F1 主 owner / 只修 `CheckpointTupleShape` 成员声明为只读
  property / 不改运行期行为 / 不改 L4 载体与 `Checkpointer` 签名 / 保持方案 A 全部约束 /
  补静态回归 / 只改 spec。**
