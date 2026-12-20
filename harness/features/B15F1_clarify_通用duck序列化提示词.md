# B15F1 修改提示词（`/speckit.clarify` 用）——通用 duck-typed 持久化序列化

> **用途**：对**现有** B15F1 spec（`SqliteSaver` + `get_state` / `get_state_history` ·
> 已交付 · 2026-11-22 基线 + 2026-12-08 十三法/序列化增量）做一次**增量修订**：
> 在**零 pydantic 依赖、默认纯 JSON 兼容、反序列化受控**的前提下，为持久化边界增加
> **通用 duck-typed 序列化/反序列化能力**，使 freechain 的 Pydantic v2 消息对象等
> 可序列化对象能够通过 `SqliteSaver`（及 `AsyncSqliteSaver`）完成 checkpoint /
> time-travel / HITL 的往返。
>
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
> **它不是新建 feature**：序列化职责的 owner 是 B15F1（见下文证据）。
>
> **执行前必须确认 active feature 是 B15F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b15f1-sqlite-saver-state-history` 结尾。
> 当前 `.specify/feature.json` 可能仍指向其他 feature；**如果指向的不是 B15F1，
> 请先停止并告知发起者切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B15F1（`SqliteSaver` + 状态历史 · 已交付 · 前置 B14F1 等）** 的现有 spec 做一次
**增量修订**：为 freegraph 的持久化边界增加**不依赖 pydantic 的通用 duck-typed
序列化/反序列化能力**，以承接 freechain Q38 的阻塞项。

**背景与需求来源（freechain Q38）**：

- freechain v1 决定消息类基于 **Pydantic v2 BaseModel**（提供属性访问、dict/JSON
  构造校验、序列化接口；工具 schema 与 structured output 复用同一套校验体系）。
- freegraph 自身**不依赖 pydantic**；但当前：
  - freegraph `schema` 层已通过 duck-typing 接受 Pydantic schema（B4F1 · `model_fields`
    等属性探测，不 import pydantic）；
  - `add_messages` 只鸭子读取 `.id`，Pydantic 消息对象在**内存 State**中可流转；
  - 但 **B15F1 的 SQLite 持久化边界（`persistence/_json.py`）只接受纯 JSON**；
    Pydantic BaseModel 等非 JSON 原生对象在 `put` / `put_writes` 序列化时会触发
    `TypeError`（零写入）⇒ **SQLite checkpoint / time-travel / HITL 无法持久化
    Pydantic 消息对象**。
- freechain 明确拒绝方案 A（freechain 侧反复 dict ↔ Pydantic 转换），选择方案 B：
  **暂停 freechain，先在 freegraph 持久化边界补通用 duck-typed 序列化/反序列化能力**；
  freegraph 必须继续保持零第三方运行时依赖、零 pydantic import。
- 来源参考：`../freechain/AGENTS.md` 的 Q27 / Q38（只读参照，不在本仓库执行修改）。

即本次要新增/修订的能力：

1. **默认保持纯 JSON 行为兼容**：原有纯 JSON 载荷（以及既有 `Interrupt` channel-aware
   投影、`_DeltaSnapshot` 判别键编码）行为不变；
2. **通用 duck-typed 序列化协议**：允许通过显式注册/允许清单声明可序列化类型及其
   序列化/反序列化方法/函数（例如 `model_dump(mode="json")` / `model_validate` 或
   通用 `to_jsonable` / `from_jsonable` 鸭子协议），不 import pydantic，不要求
   pydantic 进入 `dependencies`；
3. **受控反序列化**：只按显式注册类型重建，禁止按 JSON 中任意模块路径自动 import /
   执行任意代码；未注册/不可序列化对象仍显式 `TypeError` + 零写入；
4. **嵌套与往返**：支持 `values` / `metadata` / pending write 载荷中的嵌套容器
   （dict/list/tuple 及注册对象嵌套），保证往返后字段语义一致（保留
   `content_blocks` / `tool_calls` / metadata 等；tuple/list 既有 JSON 归一差异
   不改变既有口径）；
5. **SQLite 同步与异步一致**：`SqliteSaver` 与 `AsyncSqliteSaver`（B30F1 薄包装/
   继承）共享同一序列化能力；`MemorySaver` 保持既有 deepcopy 行为零改动
   （Pydantic 对象在内存中本就可 deepcopy；B14F1 明确不拥有序列化）；
6. **保持零依赖红线**：`src/freegraph/**` 不得 import pydantic 或任何第三方包；
   `dependencies = []` 不变；不得使用 pickle / msgpack / 第三方 serde；保持
   `freegraph.persistence._json` 的原子性（编码失败零写入）。

**先读并核对的既有事实（不得与之矛盾）**：

- `COMPAT.md`：
  - B15F1 行 / 交付总账（B15F1 = `SqliteSaver` 十三法 + 状态历史 + `stream(checkpoints)`
    消费端）；
  - `SqliteSaver` 机读行（`部分等价（MIT 改编；json 序列化差异 · B15F1 X-05 差异
    边界表：纯 JSON 集两侧可互读 / Interrupt · _DeltaSnapshot 不可互读 / 清单外
    显式失败）· context 不持久化`）；
  - B14F1 行（MemorySaver 使用 deepcopy，序列化归 B15F1）；
  - B4F1 行（只做 schema 的 pydantic 鸭子接受，不是序列化 owner）；
  - B30F1（AsyncSqliteSaver）与 B16F1（time-travel 依赖 B15F1 JSON 边界）。
- `specs/b15f1-sqlite-saver-state-history/spec.md`：
  - **裁定 3**（存储载荷与序列化：标准库 JSON、不可序列化 `TypeError`、MUST NOT
    pickle/msgpack/第三方 serde、X-05）；
  - **2026-12-08 增量裁定 16**（`with_allowlist` 作用面 = JSON 序列化门禁；唯一可
    登记形态当前为 `_DeltaSnapshot`；清单外显式失败）、**裁定 17**（`_DeltaSnapshot`
    channel-aware 编码）、**serde 差异边界表**；
  - **FR-005 / FR-109 / FR-115 / FR-116 / FR-117** 及 **X-05 / X-09** 等偏离登记；
  - 既有约束：`SqliteSaver` 不暴露 serde 参数、`freegraph.persistence.__all__`
    / 公开符号面 / 两表 schema 为既有冻结面——若实现需要新增公开 API 或修改
    协议，必须明确提出「破冻结面」登记与追认，不能悄悄改。
- `specs/b14f1-checkpointer-memory-saver/spec.md`：
  - `MemorySaver` 使用 `copy.deepcopy`；明确「不实现运行时序列化/反序列化格式
    （B15F1 的 SQLite 后端负责）」；
  - `with_allowlist` 方法面属 B14F1、实际作用面归 B15F1（I-7/L-2 承接）。
- `specs/b4f1-schema-reducer-parse/spec.md`：
  - 只负责状态 schema 的 pydantic 鸭子接受（`model_fields` 等），明确不 import
    pydantic；**不处理持久化序列化**。
- `specs/b30f1-async/spec.md`：`AsyncSqliteSaver` 继承 `SqliteSaver`、通过
  `asyncio.to_thread` 委托同步实现；改 `_json.py`/`sqlite.py` 会自动影响它，需列
  回归/知情登记。
- `specs/b16f1-update-state-time-travel/spec.md`：时间旅行/`update_state` 继续适用
  B15F1 的 JSON 边界；修改后需列回归验证。
- 当前实现（只读）：`src/freegraph/persistence/_json.py`、`sqlite.py`、
  `memory.py`、相关测试（`tests/persistence/...`、`tests/differential/...`）与
  `harness/verification/B15F1/`。
- 上游参考（只读；不安装、不抄依赖）：上游 `JsonPlusSerializer` / msgpack 的
  serde 行为面（`langgraph-checkpoint-sqlite 3.1.1` / `langgraph-checkpoint`）
  作为对照；freegraph 仍保持标准库实现与零 pydantic 依赖；上游优先原则下需登记
  行为等价/DIFF 与理由。

### 2. 必须遵循的宪法与边界

- 原则 **I / II**：零 LangSmith / 内核纯净 / **零第三方运行时依赖**（`dependencies = []`；
  禁止 pydantic / pickle / msgpack / 第三方 serde 进入实现路径）；
- 原则 **VII / VIII / XI / XII**：契约冻结、证据与术语纪律、上游优先（不抄依赖）、
  最优设计（形态可变但需按破冻结面程序登记 + 追认）；
- 原则 **XII / 破冻结面三条**：若新增公开 API/符号（例如类型注册/允许清单 API）
  或修改 `Checkpointer` 协议、`freegraph.persistence.__all__`、门面导出面、
  既有冻结断言，必须在 spec 中登记：
  1. 变更内容与理由；
  2. 受影响 feature / 文件（至少：**B2F1**（Checkpointer 协议）、**B2F2**（门面/快照
     若新增公开符号）、**B30F1**（AsyncSqliteSaver 回归）、**B16F1**（time-travel
     回归）、**B24F1 / COMPAT.md**、`harness/verification/B15F1/acceptance.py`、
     `plan/tasks` 回溯义务）；
  3. 发起者追认；
- 本次**只在 spec 层面工作**：
  - 修改 `specs/b15f1-sqlite-saver-state-history/spec.md`；
  - 在 spec 中登记后续需要同步的 `COMPAT.md` / `contracts/` / `plan.md` / `tasks.md` /
    `harness/verification/B15F1/acceptance.py` / 上下游 feature spec（**本轮不改**
    代码、测试、COMPAT、plan/tasks，不进入 `/speckit.implement`）。

### 3. 必须新增/修订的内容（供 spec 增量节覆盖）

1. **需求与术语**：
   - 通用 duck-typed serde 的定义、注册/允许清单、序列化/反序列化流程、失败信号；
   - 既有 `Interrupt` / `_DeltaSnapshot` channel-aware 编码与新增机制的关系（保持兼容/
     判定键不冲突）；
   - 嵌套对象、tuple/list 归一、`_DeltaSnapshot`/`Interrupt` 的往返语义；
2. **功能需求（FR）**：
   - 默认纯 JSON 兼容（既有行为零回归）；
   - 注册类型序列化；注册类型反序列化；未注册对象 `TypeError` + 零写入；
   - 受控反序列化（不得任意 import；类型不存在/未知类型显式失败）；
   - 同步 `SqliteSaver` + `AsyncSqliteSaver` 一致；`MemorySaver` 零改动；
   - `with_allowlist` 的既有语义与新注册机制的关系（不制造假效果）；
   - 零 pydantic import / 零第三方依赖 / 原子性 / 并发/事务不变；
3. **成功标准（SC）**：
   - 纯 JSON 旧快照可读、旧行为测试全绿；
   - Pydantic 鸭子对象/自定义注册对象往返相等（用零依赖替身 + 可选真实 pydantic
     `importorskip` 测试；不写进依赖声明）；
   - 未注册非 JSON 对象 `TypeError` 且零写入；
   - `Interrupt`/`_DeltaSnapshot` 既有编码与读写兼容；
   - 异步 SQLite saver 与同步一致；time-travel / HITL 回归；
   - 零 pydantic/第三方 import 的 AST/`sys.modules`/TOML 门禁；
4. **偏离/兼容矩阵登记**：
   - 更新 X-05 的差异边界描述（新增“已注册 duck-typed 类型可往返”后，X-05 的可互读/
     不可互读集如何表述；保持与上游 msgpack serde 的差异与理由）；
   - 新登记项编号按现有 spec 规则顺延（如 X-10 / X-11 等，具体编号在 clarify/plan
     阶段确认，不得复用旧编号）；
   - 更新 `COMPAT.md` 的 `SqliteSaver` 行与 serde 差异边界表作为**后续回溯义务**；
5. **跨 feature 影响表**：
   - B15F1 主 owner；B2F1/B2F2（若新增公开符号/协议）、B30F1、B16F1、B24F1/COMPAT、
     B14F1（仅确认 MemorySaver 零改动）、B4F1（仅确认 schema 鸭子接受不受影响）、
     `harness/verification/B15F1/acceptance.py`、`plan.md` / `tasks.md`、文档；
6. **验收与测试**：
   - 需要新增/扩展的测试文件、差分场景、门禁清单（本轮在 spec 登记，不在本轮实现）；
   - 明确不新增 pydantic 依赖、不导入 pydantic；测试用 `importorskip` 规则沿用既有
     先例；
7. **当前限制/边界**：
   - 不允许任意 pickle；不实现 msgpack 互读；不改变 MemorySaver 行为；不改变
     `get_state*` 读取语义（除与序列化相关的值往返）；不引入网络/env 读取。

### 4. 必须先问发起者的决策点（每次只问一个问题；中文；带推荐选项与理由）

请逐个提问，**最多 5 个**（`/speckit.clarify` 本身的限制）；问题要可回答、选项清晰。
推荐在 clarify 轮就以下点形成结论并写入 spec：

1. **Q1：公开 API 形态**——如何暴露通用 duck-typed serde？
   - 推荐方向：在 `freegraph.persistence` 提供显式、受控的类型注册/允许清单 API
     （或 `SqliteSaver` 的显式注册入口），默认保持纯 JSON；不 import pydantic；
     若需新增公开符号，按破冻结面程序登记 B2F1/B2F2/COMPAT 追认。
   - 备选：仅扩展既有 `with_allowlist` 语义；或仅内部自动探测不改公开 API。
2. **Q2：注册与序列化协议的具体契约**——
   - 推荐方向：显式类型注册 + duck-typed 序列化/重建函数（支持 `to_jsonable` /
     `from_jsonable` 或 `model_dump(mode="json")` / `model_validate` 鸭子协议），
     反序列化只从显式注册表按类型标识重建，禁止任意模块路径 import。
   - 需确认：是否同时支持嵌套对象、判别键命名/版本、是否要求注册可序列化版本号；
     不支持/未注册对象的错误语义。
3. **Q3：`with_allowlist` 与既有 `_DeltaSnapshot`/`Interrupt` 的兼容边界**——
   - 推荐方向：既有 `_DeltaSnapshot` 判别编码、`Interrupt` channel-aware 编码、纯
     JSON 集行为原样保留；`with_allowlist` 既有 `self` 早退/浅克隆语义不变；
     新注册机制与 allowlist 的关系写死（明确是否扩展/并行）。
4. **Q4：后端与影响面范围**——
   - 推荐方向：`SqliteSaver` 为主，`AsyncSqliteSaver` 自动继承/共享；`MemorySaver`
     保持零改动（仅 deepcopy，不承担序列化）；同步/异步一致；B30F1/B16F1 追加回归
     义务，B2F1/B2F2/COMPAT 视公开 API 变更而定。
5. **Q5：测试与零依赖门禁的验收口径**——
   - 推荐方向：纯 JSON 旧数据向后兼容；真实 Pydantic 测试 `importorskip`（不写进
     `pyproject`）；零依赖替身做主判据；AST/`sys.modules`/TOML 零 pydantic 导入门禁；
     AST/依赖门禁确认无第三方 serde；roundtrip 包含嵌套 `content_blocks` /
     `tool_calls` / metadata。

> 不要在这些问题之外询问实现细节；clarify 轮只确定“要什么”并写回 spec。
> 每个问题附「为什么重要」；使用推荐选项时明确标注并给理由。

### 5. 必须检查的冲突/旧口径

| 旧口径/现状 | 本次需要如何处置 |
|---|---|
| `SqliteSaver` 当前纯 JSON，Pydantic BaseModel 进 State 在 SQLite `put` 时 `TypeError` | 新增通用 duck-typed serde，使已注册对象可往返；默认纯 JSON 行为不变 |
| B15F1 裁定 3 / FR-005 / FR-115：标准库 JSON；MUST NOT pickle/msgpack/第三方 serde | 保留零第三方/pickle/msgpack 禁令；将通用 duck-typed serde 设为**标准库内的自研扩展**并登记新增偏离/边界 |
| 裁决 16 / FR-109：`with_allowlist` 仅支持 `_DeltaSnapshot`；清单外显式失败 | 扩展/补充注册机制，但明确未注册对象仍显式失败，不制造假效果；保留旧路径 |
| FR-116：既有冻结面零改动 / 不暴露 serde 参数 / `persistence.__all__` 零变更 | 若新增公开 API/符号，必须登记破冻结面 + B2F1/B2F2/COMPAT 追认；若可零新增公开符号则写明理由 |
| B14F1：MemorySaver 不实现序列化，用 deepcopy | 不修改 MemorySaver；只在 B15F1 序列化边界实现；不把 pydantic 带入 MemorySaver |
| B4F1：pydantic 鸭子接受仅是 schema 层 | 不动 B4F1；不要把 B15F1 的序列化问题错误归到 B4F1 |
| B30F1：AsyncSqliteSaver 继承 SqliteSaver / to_thread | 同步/异步共享新 codec，列异步回归义务；不重复实现第二套序列化 |
| B16F1：time-travel 依赖 B15F1 JSON 边界 | 列时间旅行/历史/分叉/Pydantic 状态对象的回归义务 |
| COMPAT `SqliteSaver` 行：X-05 差异边界已写死 | 登记 COMPAT 更新义务与新边界（B24F1/COMPAT 维护），本轮仅写入 spec 的回溯义务表 |
| `spec` 本次只改 spec | 不改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；不进入 `/speckit.implement` |

### 6. 本次输出要求

- 在 `specs/b15f1-sqlite-saver-state-history/spec.md` 中追加一个带日期的增量节
  （例如 `## 2026-12-20 B15F1 增量：通用 duck-typed 持久化序列化`），并按现有 spec
  风格写明：
  1. 背景/目标与非目标；
  2. 新增/修订的 Clarifications（如适用）；
  3. 裁定/决策（Q1–Q5 的最终选择与理由）；
  4. 新增 FR / SC（可判定、可测试；带编号顺延，不覆盖旧编号）；
  5. 新增 Upstream Parity / 偏离登记（含 X-05 的新边界及新 X-编号）；
  6. 差分/测试/验收义务；
  7. 破冻结面与跨 feature 回溯义务表；
  8. 当前限制与 v1 owner（不得写“留给 v2”）；
- 遵守「拆分而不删」：旧条文保留并标注被增量取代而非覆盖历史；
- 不要把 Q38 当作新 feature；不要新建文件夹/新 spec；不要实现代码；
- 完成后向发起者汇报：确认了哪些决策、修改了 spec 的哪些章节、下一步应执行
  `/speckit.plan` 还是先更新 plan/tasks。

### 7. 使用备注

- 如果当前 active feature 不是 B15F1，先停止并告知用户切换 `.specify/feature.json`
  上下文，不要修改其他 feature spec。
- 本次仅修改 B15F1 spec；`COMPAT.md`、`contracts/`、`plan.md`、`tasks.md`、
  `harness/verification/B15F1/acceptance.py` 与源码测试的同步属于后续实施前义务，
  在 spec 的「回溯修订义务表」中列全即可。
- 核心约束总结：**B15F1 主 owner / 不新建 feature / 不 import pydantic / 默认纯 JSON
  兼容 / 显式注册 + 受控反序列化 / 不改变 MemorySaver / 同步异步 SQLite 一致 /
  零第三方依赖 / 只改 spec。**
