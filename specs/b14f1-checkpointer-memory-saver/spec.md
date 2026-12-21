# Feature Specification: B14F1 · Checkpointer 协议 + `MemorySaver`（快照 + pending writes 双层持久化）

**Feature Branch**: `b14f1-checkpointer-memory-saver`（**未创建分支** —— 本仓库无 `.specify/extensions.yml`，无 `before_specify` 钩子；既有 feature 同样在 `main` 上开发）

**Created**: 2026-11-22

**Status**: Draft

**Input**: `harness/features/B14F1_Checkpointer协议与MemorySaver.md` —— 交付**检查点能力的第一段**：把 C19 协议落成第一个可用实现 `MemorySaver` —— 在每个 super-step 结束时把**状态快照**与**待写入（pending writes）**分别持久化，并提供按 `thread_id` 取回的能力。判定：**快照 + pending writes 双层持久化**。前置依赖 **B7F3**。

> **范围提醒**：本 feature 是 **L4 持久化层**的**第一段**，交付 **L1 `Checkpointer` 协议的完整实现** + **运行期每轮落盘接线** + **读侧最小契约**。它**不**交付 `SqliteSaver` / `get_state` / `get_state_history` / `update_state` / 时间旅行 / `Store` / Postgres / 跨进程共享（分别归 B15F1 / B15F1 / B16F1 / B16F1 / 已砍 B17 / v2 / v2）。`StateSnapshot` 的 **8 字段**、`Checkpointer` 协议的 **8 方法**、`RunConfig` 的 **9 字段**、`Span` 的 **11 字段**、`freegraph.graph` 门面符号面**一律不改**。
>
> ⚠️ **【历史口径 · 已被增量取代 · 拆分而不删】**（2026-12-07）：本段是 **2026-11-22 基线**的
> 范围声明。两处**已失效**：① 「`Checkpointer` 协议的 **8 方法**」⇒ 现为 **十三方法**
> （B2F1 增量 2026-12-04 冻结 · 现行判据 **FR-101**）；② 括号里的「**v2**」⇒ **v2 已取消**
> （COMPAT v1 清单设计决定 1 · 2026-11-26）⇒ 一律按 **v1 圆满清单**重读，**每条余量都有 v1 owner**
> （见增量裁定 18）。其余（`StateSnapshot` 8 字段 / `RunConfig` 9 字段 / `Span` 11 字段 /
> 门面符号面一律不改 / `SqliteSaver` 归 B15F1 / `Store` 归 B31F1）**继续有效**。
> 完整的取代清单见 `## Clarifications` 后的**增量取代注记（2026-12-07）**。

---

## 0. 第一性目标与口径来源

> **上游 `langgraph` 1.2.11 是唯一权威**（宪法 **原则 XI「上游优先」**）⇒ 本 spec 以「**与上游 checkpoint 行为面逐条同款**」为缺省口径 ⇒ **只在失败信号 / 已冻结的跨 feature 契约上**允许刻意分叉，且 MUST **如实标注**并写明理由。

| 项 | 值 | 依据 |
|---|---|---|
| **feature ID** | `B14F1` | 提示词抬头 |
| **所属功能块** | B14（Checkpointer 协议 + MemorySaver） | 同上 |
| **架构层** | **L4 持久化层**（`src/freegraph/persistence/**`）· ⚠️ **L4 只依赖 L1 + 标准库** ⇒ **MUST NOT** import L2 / L3 / L5（ARCH-1 / ARCH-3 · G25） | 提示词 §9 · `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md` §1 |
| **里程碑** | **M3 可诊断**（第 26 个） | 提示词抬头 |
| **前置依赖** | **B7F3**（`invoke()` 全状态 · 已交付） | 提示词抬头 |
| **规模（立项书口径）** | **1,200 行**（实现 560 / 测试 640）· 3 人日 | 提示词抬头 |
| **契约** | **C19**（检查点接口）· **C17**（中断原语）· **C16**（`Command`）· **C22**（`RunConfig`）· **C23**（span 必带 `checkpoint_id`）· **C21**（`context` 独立通道 · 不持久化） | `harness/reports/Q8-图运行时最小契约.md` §3.4 |
| **上游版本（钉住）** | `langgraph` **1.2.11**（取证于 **2026-11-22** · 本仓库 `.venv` 内安装） | `.venv/lib/python3.11/site-packages/langgraph/` |
| **上游取证命令** | `.venv/bin/python` + `langgraph.checkpoint.memory.InMemorySaver`（**仅开发期** · 不进发行面） | 宪法「依赖白名单」：上游只作**差分测试侧**依赖 |
| **门禁约束（G25 · 导入图）** | `src/freegraph/persistence/` 已登记为 **L4**；L4 只能向下依赖 **L1**（本 feature **不**使用 L2 / L3 能力）⇒ **MUST NOT** 横向依赖 L5（可观测层） | 层注册表 §0.2 规则 2 · §1 条目表 · G25 |

⚠️ **零出站 / 零环境变量 / 零第三方运行时依赖**（宪法原则 I / II / V）：
本 feature 的**生产代码** MUST NOT import `langchain` / `langchain-core` / `langgraph*` /
`langsmith` / 任何第三方包 ⇒ MUST NOT 读任何环境变量 ⇒ MUST NOT 有任何出站。
`MemorySaver` 的存储、时间源、拷贝、锁、ID 生成 MUST 全部用**标准库**。

⚠️ **协议方法集的事实订正（提示词 6 → 冻结面 8）**：提示词 §2 把方法集写成
`get_tuple` / `list` / `put` / `put_writes` / `delete_thread` / `get_next_version` **六个**；
但 **B2F1 已于 2026-11-12 上游对齐 P3 冻结为八个**（增 `delete_for_runs` / `copy_thread`，
见 `src/freegraph/contracts/protocols.py:76-138`）⇒ 本 feature MUST 实现**全部八个**
⇒ 提示词的六项清单是**上游对齐前的简写**，**不是**要缩减冻结面 ⇒ **L1 协议零改动**。

> ⚠️ **【历史 · 已被增量取代 · 拆分而不删】**（2026-12-07）：方法集自 **B2F1 增量
> （2026-12-04 · FR-202）** 起为 **十三**（增 `config_specs` / `get` / `prune` /
> `get_delta_channel_history` / `with_allowlist`）⇒ 现行口径 = **全部十三**（FR-101）；
> 「L1 协议零改动」仅对**符号集**成立 —— **返回类型的 `Any` 占位收紧是已登记义务**
> （B2F1 承接节 ③ · 增量裁定 17 / FR-117 · 走契约修订而非就地改型）。

⚠️ **`MemorySaver` 的定位**：**开发 / 调试**（与上游 `InMemorySaver` 一致），
**不适用于生产** ⇒ 生产 / 长期 / 跨重启场景由 **B15F1 的 `SqliteSaver`** 承担
⇒ 本 feature MUST NOT 把内存态实现宣传为「可跨进程 / 跨重启恢复」。

---

## Clarifications

### Session 2026-11-22

- Q: 对于「每创建一个 checkpoint 一条事件」的数据源，你希望 `MemorySaver` 采用哪一种公开形态?（FR-023 / 裁定 11） → A: **选项 A** —— 构造参数 `on_checkpoint` 回调（每次成功 `put` 恰调用一次）+ `list()` 历史枚举。
- Q: `get_next_version` 的返回类型，你希望采用哪一种?（FR-005 / SC-004 / 裁定 4） → A: **选项 A** —— 返回 `int`（`None → 1`，`k → k + 1`），与 B7F1 的调度版本同命名空间。
- Q: `get_tuple` 返回的读侧载体 `CheckpointTuple`，你希望它暴露哪些字段?（FR-011 / 裁定 3） → A: **选项 A** —— 恰好 3 个字段：`.snapshot` / `.pending_writes` / `.scheduler`。
- Q: 当用户挂了 `checkpointer` 但没有提供 `thread_id` 时，你希望系统怎么处理?（FR-018 / 裁定 7 / 偏离 X-03） → A: **选项 A** —— 运行期跳过全部落盘；直接调用 saver 时抛 `ValueError`。
- Q: 静态挂起（`interrupt_before` / `interrupt_after`）时，快照数量与「每轮快照」怎么衔接?（FR-019 / 裁定 5 / SC-001 / SC-015） → A: **选项 A** —— 初始惰性写；挂起写计入该轮；`interrupt_after` 用挂起写代替每轮快照；首轮前 `interrupt_before` 兼作初始快照；收敛空轮不写。

### Session 2026-12-07

> **增量范围**：十三法真实现补全 + `finished` 载荷持久化 + DeltaChannel 快照面
> （COMPAT **串行步 9** · 功能域 D 行销账 · v1.0 runtime 完整性）。规范性正文见文末
> `## 2026-12-07 B14F1 十三法真实现 + finished 载荷（增量）`。

- Q: 上游 `InMemorySaver` 对 `delete_for_runs` / `copy_thread` / `prune` 三法根本没有真实现（只有基类的 `NotImplementedError`），只有上游**接口文档**（含 `DeltaChannel` 警告）可依 —— 那么 B14F1 这三法要做到哪一档，才既不违背「上游同构」又能让功能域 D 行销账?（增量 Q1） → A: **选项 A** —— **三法自研真实现 + 登记 DIFF + 追认**：`get` / `with_allowlist` / `get_delta_channel_history` **逐字同构**上游；`delete_for_runs` / `copy_thread` / `prune` 按上游 **docstring 语义规格**自研（`copy_thread` 复制**完整父链**、`prune` 支持 `keep_latest` / `delete` 两策略且遵守上游 `DeltaChannel` 安全策略）；登记新偏离（「上游无实现 ⇒ 自研」）+ 走宪法 v1.8.0 追认；COMPAT 功能域 D 行**可销账**。**依据**（`langgraph 1.2.11` 实测）：`delete_for_runs` / `copy_thread` / `prune` = `checkpoint/base/__init__.py:355` / `:374` / `:398`（基类 docstring + `raise NotImplementedError`）· `checkpoint/memory/__init__.py`（全 707 行）**未覆写**该三法。
- Q: 上游的 `_DeltaSnapshot` blob 是「写快照的那一层」直接塞进 `channel_values` 的，而 freegraph 的 L4 持久化层按层注册表不得 import L2 调度器 —— 那么 DeltaChannel 快照面在 B14F1 里到底能闭合到哪一步，剩下的写侧归属谁?（增量 Q2） → A: **选项 A** —— **按层可交付面拆分 + 指名 v1 owner**：B14F1 交付 ① `get_delta_channel_history`（读侧）② `_DeltaSnapshot` **blob 载体**（住 **L1** · 唯一合规落点）③ 回放的 **L4 纯数据实现**（reducer 由调用方传入 · 零 L2 import）；**写侧时机**（`snapshot_frequency` / `DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT` 双触发）与**通道识别 blob** 指名 v1 owner（**B7F1 余量 / B27F1** + **B5F1 补做**）并登记跨层缺口 I-1，**不写「留给 v2」**；B5F1 契约 §8.12 I-8-3 回填为「①②③ 已兑现 + ④⑤ 指名 owner」。**依据**：`channels/delta.py:193-202`（`checkpoint()` 恒 `MISSING`）· `pregel/_checkpoint.py:201`（blob 写入在 `create_checkpoint`）· `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md:100`（L4 = `persistence` · G25）。
- Q: `MemorySaver` 存取 `(value, finished)` 这类通道载荷时，是应该原样存、原样取（不解释 `finished` 的含义），还是应该在持久层就识别这个位并提供「该会话是否还有未兑现的 defer 载荷」这类查询?（增量 Q3） → A: **选项 A** —— **saver 侧透明存取**：MUST NOT 解释 `finished` 语义（通道 `checkpoint()` 产什么就存什么 · 取回**原样相等**）；`channel_versions` 等版本位按上游形状（`pregel/_algo.py:338-339`）核实登记（往返相等）；`finished` 位的**语义消费**指名 **B28F1**（v1 · 步 16）；**不新增任何公开符号 / 查询面**。**依据**：`SchedulerState.to_checkpoint()`（`superstep.py:315-352`）**不含 `channels`** ⇒ `finished` 随稀疏状态 `values` 走；`defer_channels.py:141-145` 返回 `(value, finished)`；上游十三法**无** `finished` 查询面。
- Q: 本增量的差分测试要做到什么深度 —— 只跑图级场景对拍，还是再加一层「同一串 saver 操作在两边各跑一遍」的逐方法对拍（而且 `delete_for_runs` / `copy_thread` / `prune` 上游无实现，本来就没法对拍）?（增量 Q4） → A: **选项 A** —— **双层对跑 + 预判词分流**：① **saver 级**（同一操作序列两侧跑 ⇒ 十三法逐项对拍）② **图级**（挂 checkpointer 的图跑完 ⇒ `get_state` / 历史 / 恢复对拍）；判词按实现来源分流 —— 甲档（`get` / `with_allowlist` / `get_delta_channel_history` / `config_specs`）⇒ **SAME**，乙档三法 ⇒ **`DIFF · 上游无实现`**（**MUST NOT 记假 SAME**）+ 契约断言单测；判词三态 · 判定表固化 · CI 钉 `langgraph==1.2.11` · 缺席即 skip。**依据**：`tests/differential/parity_probe.py:82-83` 已内建判词三态 + `run_freegraph` / `run_upstream` 双侧执行器 · `test_b14f1_checkpoint_parity.py` 已落 D-01…D-15。
- Q: 十三法签名里的 `Any` 占位要怎么收紧 —— 换成具体的 freegraph 类型（需要引入 `TYPE_CHECKING` 守卫以避免 L1 import L4 的 `CheckpointTuple`），还是继续用 `Any` 把收紧推到下一轮?（增量 Q5） → A: **选项 A** —— **收紧走「契约修订 + 只增 / 等价」三条**：返回类型 `Any` → 具体（`get_tuple` → `CheckpointTuple | None` · `get` → `StateDict | None` · `list` → `Iterator[...]` · `put` → `RunConfig` · 五个 `None` 返回 · `config_specs` → `list` · `get_delta_channel_history` → `Mapping[str, DeltaChannelHistory]`（Beta 标注）· `with_allowlist` → `Checkpointer`）+ `from __future__ import annotations` + `TYPE_CHECKING` 守卫（**L1 不运行期 import L4**）+ `protocols.py` 与 `tests/contracts/test_protocols.py` **同批** + COMPAT 判据核对 + 承接义务 ① 全量扫描；`MemorySaver` 构造签名 / 导出面**零变更**。**依据**：Python 注解不参与运行期 `isinstance` ⇒ 运行时行为与「上游形状满足协议」结论零影响；`protocols.py:22-27` 现无 `__future__` / `TYPE_CHECKING`；上游 `CheckpointTuple` 是 5 字段 `NamedTuple`（`base/__init__.py:140-147`）⇒ 结构化满足 freegraph 的 3 字段要求。

### Session 2026-12-07（第二轮 · 残留歧义专拍）

> **触发**：第一轮 5 问闭环后自查发现 **4 处残留歧义**（判据不可实现 / 自相矛盾 / 判词未归类 /
> 判据空转）。本轮专门拍这 4 条，**不重开已拍板的裁定**（唯一例外：第一轮 Q5 的
> `get` 返回类型按本轮新证据**订正**，见第二轮 Q2）。

- Q: `prune` 要「跳过使用了 `DeltaChannel` 的线程」，但 freegraph 现有存储里没有任何字段能判断一个线程用了 DeltaChannel（`DeltaChannel.checkpoint()` 恒 `_MISSING` ⇒ 该通道永远不进 `snapshot.values`）—— 这个判定依据应该从哪里来?（第二轮 Q1） → A: **选项 A** —— **`scheduler` 账本加性增键**：L3 调度侧把「本线程用到的 DeltaChannel 通道名集合」写进 `metadata["scheduler"]`（**新键 · 加性 · 不改既有键**）；`MemorySaver` **原样存取**（零解释 · 沿用裁定 8 的不透明载荷纪律）；`prune` **只读该键**判定 ⇒ FR-107 原样成立；写入方指名 **v1 owner**（B7F1 余量 / B27F1）并登记跨 feature 接线（I-10）。**依据**：裁定 9 / FR-019 已规定 `scheduler` 为**原样存取的纯数据账本**；上游同位物 `counters_since_delta_snapshot` 亦住在 `CheckpointMetadata`（`checkpoint/base/__init__.py:62-81`）⇒ 同层同位、非自创载体。
- Q: `MemorySaver.get(config)` 该返回什么 —— 上游返回的是整个 `Checkpoint`（7 字段：`v` / `id` / `ts` / `channel_values` / `channel_versions` / `versions_seen` / `updated_channels`），而 freegraph 没有 `Checkpoint` 这个载体，所以得挑一个对位物：是整个 8 字段的 `StateSnapshot`，还是只返回稀疏状态字典?（第二轮 Q2） → A: **选项 A** —— **返回 `StateSnapshot | None`**：命中 ⇒ 返回 `.snapshot`（L1 的 8 字段快照 · 是上游 `Checkpoint` 的**逐字段对位物**：`channel_values`↔`values` · `channel_versions` / `versions_seen`↔`scheduler` 同名键）；未命中 ⇒ **`None`**。⇒ **订正第一轮 Q5 表中的 `get` → `StateDict | None`**（登记为增量裁定 17 的**订正项**，非破冻结面）；FR-102 的「快照字典视图」措辞随之作废。**依据**：上游 `Checkpoint` = `checkpoint/base/__init__.py:93-125`（7 字段 TypedDict）；返回稀疏状态字典会丢 `id` / `created_at` / 父链 ⇒ 那不是 `get` 而是半个 `get_tuple`。
- Q: `copy_thread(source, target)` 在 `source` 和 `target` 是同一个线程时该怎么做 —— 上游因为整个方法就是 `raise NotImplementedError`，从来走不到这个分支，所以这个行为完全没有上游依据，是 freegraph 自创的，需要定个性?（第二轮 Q3） → A: **选项 A** —— **无操作 + 登记自创语义**：`source == target` ⇒ 直接返回 `None`、不做任何事（幂等 · 与「`source` 不存在 ⇒ 无操作」**对称**）；**登记为新偏离 X-13**「freegraph 自创语义 · 上游无对位（上游该方法恒抛异常、走不到此分支）」；差分判词记 **`DIFF · 上游无对位`**。**理由**：字面自复制 ⇒ 父链成环 / 快照翻倍 / 顺位 id 冲突（需去环与重编号 · 复杂度爆炸）；报错 ⇒ 把无害误用变硬失败（与 FR-105 已锁定的幂等纪律冲突）。
- Q: `get_delta_channel_history` 现在**永远取不到 `seed`**（DeltaChannel 的值恒 `_MISSING`、不在 `snapshot.values` 里，而写侧 blob 归 B7F1/B27F1），`with_allowlist` 在 freegraph 也**没有可观察的语义效果**（允许清单不影响 `MemorySaver` 的可观察面）—— 这两个「当前只能验形状、验不到值」的限制，要不要在 spec 里显式写死?（第二轮 Q4） → A: **选项 A** —— **显式登记「当前限制 + 判据生效条件」**：① `get_delta_channel_history` 标注「**写侧未接线前 `seed` 恒缺省**」⇒ D-19 判词注明「**形状对拍**、非值对拍」；② `with_allowlist` 标注「**本增量只交付方法面**（浅克隆 + `self` 早退）· 语义效果由 **B15F1** 兑现」⇒ SC-106 明确只测这三项；③ 两者的**判据在写侧接线后自动生效**（登记生效条件 · 不留 v2）。**根因同一** = 写侧数据载体尚未接线（I-1 / I-10）。

### Session 2026-12-21

> **增量范围**：`CheckpointTupleShape` 只读属性类型兼容修正（**静态类型契约 patch · 运行期零行为变化**）。
> 规范性正文见文末 `## 2026-12-21 B14F1 增量：CheckpointTupleShape 只读属性类型兼容修正`。

- Q: `CheckpointTupleShape`（三成员按可变变量声明）与 L4 `CheckpointTuple`（frozen dataclass 只读属性）静态类型不兼容 —— mypy 判 `CheckpointTuple` 不满足镜像、`SqliteSaver` / `AsyncSqliteSaver` 静态不满足 `Checkpointer`、下游 freechain 只能以 `cast("Checkpointer", ...)` 绕行 —— 该如何修复?（增量 Q1） → A: **选项 A** —— 镜像三成员改为**只读 `@property`** 声明（typing-only Protocol 调整 · 运行期零变化 · L4 载体 / `Checkpointer` 十三法签名 / G25 / `__all__` / 分层零改动 · mypy 夹具实测 frozen dataclass 可满足只读 property Protocol）。备选 B（改 `Checkpointer` 返回类型引用）**否决** —— 触及 L1/L4 分层与 G25、与增量裁定 17 收紧结论相悖。**已知连带影响**：冻结测试 `test_shape_mirror_matches_l4_carrier_fields` 读镜像 `__annotations__`（改 property 后变空 ⇒ 会变红）⇒ 实现轮同批改字段获取方式且判据强度 MUST NOT 弱于原断言（宪法 v1.14.0）。规范性正文见文末增量节。
- Q: 修复落地后，「三个 saver 静态满足 `Checkpointer`、`CheckpointTuple` 静态满足 `CheckpointTupleShape`」应以什么载体成为可自动判定、且不悄悄回归的验收判据?（增量 Q2） → A: **选项 A + 4 点验收范围补充（发起者 2026-12-21）** —— 复用既有 `TestStaticTypeCheck` mypy 夹具机制做最小闭环：① `[dependency-groups] dev` 增加 `mypy`（仅开发期 · 不进 `Requires-Dist`/发行包 · CI 已装 dev 组（`ci.yml:88`）⇒ 自动生效、零 workflow 改动）；② 新增**真实载体静态夹具**（`MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` → `Checkpointer` · `CheckpointTuple` → `CheckpointTupleShape`），判据命令 = `MYPYPATH=src mypy --strict --follow-imports=silent <夹具>`（已验证 `--follow-imports=silent` 能隔离无关存量源码报错）；③ **既有 `external_impl.py` 夹具同批修复**（实测其注解不满足 `--strict`：async 十六法缺注解 / `get_next_version` 与 `put` 返回类型-实现不一致 / 未定义属性引用 ⇒ 只启用不修必转红）并给 `test_mypy_strict_accepts_the_fixture` 加 `--follow-imports=silent` —— 修复与启用**同一任务同批**（MUST NOT 写永久红 CI）；④ **加固采纳**：CI 环境断言 mypy 可导入（缺失 ⇒ 失败而非 skip），防 dev 组将来误删 mypy 时判据悄悄退化为恒 skip。规范性正文见文末增量节裁定 20。

---

> ⚠️ **增量取代注记（2026-12-07 · 拆分而不删）**：本 spec 的 `Session 2026-11-22` 澄清、
> **13 条形态锁定裁定**、**FR-001…FR-035**、**SC-001…SC-025**、**Key Entities**、
> **6 个用户故事**、`## Upstream Parity`、文末「B1F1 载体对齐」「B2F1 增量承接」**全部保留**。
> 但其中**以下条目已被 2026-12-07 增量取代**，按文末增量节重读，**MUST NOT** 再作为现行判据：
>
> | 历史条目 | 历史内容 | 现行口径（增量节） |
> |---|---|---|
> | 抬头「范围提醒」的「`Checkpointer` 协议的 **8 方法**…一律不改」 | 八方法 · 协议零改动 | **十三方法**（B2F1 增量 2026-12-04 已冻结）· 协议面按**增量 Q5** 走契约修订 |
> | 抬头「协议方法集的事实订正（6 → 8）」 | 六 → 八 | **八 → 十三**；「L1 协议零改动」仅对**符号集**成立，**返回类型收紧**是已登记义务（增量 Q5） |
> | 裁定 6 末条 · P-08 · FR-029 · SC-006 后半 · Out of Scope「不实现 `delete_for_runs` / `copy_thread` 的语义」· Assumptions 同名条 | 两方法 v1 **抛 `NotImplementedError`** 且登记 **SAME** | **真实现**（增量 Q1 = A · 自研 + 登记 DIFF）⇒ `NotImplementedError` 判据**作废** |
> | FR-001 的「结构化满足 **全部八个**方法」 | 八方法 | **全部十三**方法（`isinstance` 结构判定 + **无 stub**） |
> | 承接条款 **H-12**「L1 已冻结…`Checkpointer` 8 方法…一字不动」 | 八方法一字不动 | 符号集十三不动；**载荷 / 返回类型的 `Any` 占位按增量 Q5 收紧**（契约修订 · 非就地改型） |
> | Assumptions「无 async：freegraph v1 无 async」 | v1 无 async | **v1 有 async**（B30F1 · 串行步 29）；本增量仍**零 async 实现** |
>
> 未列入上表的条目（裁定 1–5 / 7–13 · 裁定 4 的**双命名空间版本号** · 裁定 3 的
> `CheckpointTuple` **三字段** · 裁定 13 的**失败信号** · FR-002…FR-035 的既有语义 ·
> SC-001…SC-025 的既有判据）**继续有效**，增量 MUST NOT 与之矛盾。

---

## 承接条款（上游 feature → 本 feature）

> **宪法「跨 feature 承接的接线通则」**：上游 feature 的规格中出现**指名本 feature**的
> 跨 feature 义务时，该条款 MUST 在本 spec 落成 **FR + 裁定**。
> **只接线 · MUST NOT 新增门禁编号 · MUST NOT 放宽任何门禁判据。**

| # | 承接方 | 里程碑 | 动作 | 来源 | 本 spec 落点 |
|---|---|---|---|---|---|
| **H-1** | **B10F1 → B14F1** | **M3** | **检查点读侧 / 写侧最小契约**：① `get_tuple(config)` 返回值 MUST 暴露 `.snapshot`（L1 `StateSnapshot` · 8 字段）· `.pending_writes`（`(task_id, channel, value)` 三元组序列）· `.scheduler`（纯数据 · JSON 可序列化）；② `put(config, values=..., metadata=...)` 写快照 · `put_writes(config, writes=..., task_id=..., task_path=...)` 写待写入（目标由 `configurable["checkpoint_id"]` 指定 · 缺 key ⇒ `KeyError`）；③ 保留通道名 `__interrupt__` / `__resume__` 逐字同款；④ 标准任务 `task_id` = 节点名；⑤ 挂起时 `metadata` 载荷 `next` / `interrupts` / `tasks` / `scheduler` **原样存取**；⑥ 人工验证补「恢复侧真跑一轮」；⑦ **B10F1 的 X-5**（「真异常 + 中断同现」时中断元组丢弃）在本 feature 落地后**自动消解** | `specs/b10f1-interrupt-resume/spec.md` FR-018 / FR-019 · 裁定 9 · SC-005 / SC-020 · 偏离登记 X-5 · 下游承接 D-1 / D-2 · `specs/b10f1-interrupt-resume/contracts/checkpoint-contract.md` §2…§6 | **FR-011…FR-014** · **FR-021** · **FR-026** · 裁定 3 / 6 / 10 |
| **H-2** | **B12F1 → B14F1** | **M3** | **跨进程 / 跨重启的会话隔离**：MUST 保证「同一 `thread_id` 的连续调用」与「不同 `thread_id` 的并行调用」状态互不干扰；会话状态按 `thread_id` 落在 checkpointer 上；**进程内**隔离由 B7F2 / B7F3 承担（每次 `invoke` 新建通道实例）⇒ 本 feature 只承担**持久侧**的隔离 | `specs/b12f1-concurrency-errors/spec.md` FR-024 · 裁定 23（已作废）· 下游承接 D-5 · 回溯修订 T-7 | **FR-004** · **FR-018** · 裁定 7 · SC-003 |
| **H-3** | **B12F1 → B14F1** | **M3** | **「真异常 + 中断同现」时的中断留痕**：上游把中断元组写进 checkpoint 的 pending writes（`_runner.py:588-591`）⇒ 即便真异常优先抛出（`:687`），待审批项也留痕 ⇒ 本 feature MUST 让中断元组随 pending writes 落盘 ⇒ MUST NOT 把这件事当「新能力」宣传；MUST NOT 为此在异常上加附注 / 落调度状态字段 | `specs/b12f1-concurrency-errors/spec.md` FR-014 · 裁定 10 · SC-013 · 偏离登记 X-4（消解条件）· 下游承接 D-6 | **FR-021** · 裁定 10 · SC-018 |
| **H-4** | **B13F1 → B14F1** | **M3** | **静态挂起持久化**：MUST 能原样存取静态挂起的快照 + 调度账本（`interrupts=()` · `suspension_kind` · `static_ack` · `next` 可为空）⇒ MUST NOT 要求「静态挂起也必须有动态中断载荷」；fan-out 载荷 MUST 随调度账本一起保存 / 还原；**F-10 的完成快照由 B13F1 写一次**，本 feature 的每轮末快照 MUST NOT 与之重复 / 冲突 | `specs/b13f1-static-interrupt-recursion-limit/spec.md` FR-007 / FR-016 · 裁定 9 / 10 · 下游承接 D-5 | **FR-019** · 裁定 5 / 9 · SC-015 |
| **H-5** | **B11F1 → B14F1** | **M3** | **`Send` 的 pending writes**：由 `Send` 产生的调用 MUST 与普通调用同款地进入 pending writes（标准 `task_id` = 节点名；fan-out `task_id` = `f"{节点名}:{TaskId}"`）⇒ MUST NOT 为 fan-out 另立载体；MUST 接受「一轮一个节点可有多个任务」 | `specs/b11f1-send-fanout/spec.md` FR-005 / FR-009 / FR-020 · 下游承接 D-3 · F-13 / F-14 | **FR-020** · 裁定 6 · SC-016 |
| **H-6** | **B7F4 → B14F1** | **M3** | **跨 checkpoint 的屏障状态持久化**：MUST 让「屏障的已消费状态」跨 checkpoint 存活（否则暂停后恢复 ⇒ 屏障被重放 ⇒ 目标被重复触发）⇒ MUST NOT 自创持久化载体（沿用调度状态里的 `seen` / `versions_seen`） | `specs/b7f4-multisource-join/spec.md` 承接条款 D-4 · 登记项 PR-4 · FR-004 / FR-016 | **FR-019** · 裁定 9 · SC-017 |
| **H-7** | **B7F2 → B14F1** | **M3** | **编译期 checkpointer 类型校验**：B7F2 只接受 + 记录 + 不报错；本 feature MUST 补上游同款的编译期校验（`ensure_valid_checkpointer` ⇒ `TypeError`）⇒ 校验口径由本 feature 冻结；`CompiledGraph.checkpointer` 是只读交接面，MUST NOT 要求 B7F2 改写记录方式 | `specs/b7f2-compile/spec.md` 下游承接 D-4 · FR-016 · 裁定 7 · 偏离登记 X-4 · SC-015 · `langgraph/types.py:109-118` | **FR-010** · 裁定 2 · SC-013 |
| **H-8** | **B8F2 → B14F1** | **M3** | **`checkpoints` 档的真实数据源**：B8F2 的 `checkpoints` 档 v1 恒为空序列（无伪造事件）⇒ 本 feature MUST 提供「每创建一个 checkpoint 一条事件」的数据源，并复用 `_loop.py:631-636` / `debug.py:144` 的「checkpoint 事件 vs `get_state()` 同形」口径；`StreamSession` 在 v1 忽略 `checkpointer`（不读/写快照、不触发恢复）；⚠️ **B15F1 起（✅ 已交付）**：`checkpoints` 档 carve-out（有 saver + `thread_id` 时由 B15F1 的 `StreamCheckpointWriter` 写盘并产事件），其余六档不变 | `specs/b8f2-stream-modes/spec.md` 下游承接 D-2 · FR-017 · 裁定 5 | **FR-023** · 裁定 11 · SC-020 |
| **H-9** | **B8F3 → B14F1** | **M3** | **`context` 不持久化**：MUST NOT 把 `context` 写入 checkpoint、MUST NOT 在恢复时从快照还原 `context`；checkpoint 契约 MUST NOT 为 `context` 预留持久化字段或「内存态恢复」旁路；MUST 以「`context` 已接线、alias 已移除」为前提，MUST NOT 回退到 `configurable` 承载 `context` | `specs/b8f3-node-alias-context/spec.md` 下游承接 D-1 / D-3 · FR-003 / FR-008 / FR-009 · 裁定 5 | **FR-024** · 裁定 12 · SC-021 |
| **H-10** | **B18F1 → B14F1** | **M3** | **`checkpoint_id` 补值**：节点 span 接受运行期 `checkpoint_id`（v1 `None`），模型 / 工具 span 从节点 span 继承 ⇒ 本 feature 挂接 checkpointer 后 MUST 通过既有运行期接缝把当前 checkpoint 标识填入**节点 span** ⇒ MUST NOT 回改 `Span` 的 11 字段 · MUST NOT 要求 B18F1 重写子 span 继承 | `specs/b18f1-span-production/spec.md` 下游承接 D-4 · plan D-05 · tasks T057 | **FR-022** · 裁定 11 · SC-019 |
| **H-11** | **B7F3 → B14F1** | **M3** | **checkpointer 的落盘职责**：B7F3 只透传编译产物持有的 `checkpointer`（MUST NOT 自己落盘 / 自己实现 saver）⇒ 落盘与 `MemorySaver` 归本 feature ⇒ 「挂起 → 恢复」路径在本 feature 落地后有正式载体；未挂 checkpointer 时 `Command(resume=...)` MUST 继续抛 `InterruptError(reason="checkpointer_required")` | `specs/b7f3-invoke-full-state/spec.md` 下游承接 D-4 · 契约 CF-04 | **FR-007** · **FR-028** · 裁定 2 / 7 · SC-014 |
| **H-12** | **B1F1 / B2F1 → B14F1** | **M1** | **L1 已冻结的类型与协议，本 feature 只实现 / 消费**：`StateSnapshot` 8 字段、`Checkpointer` 8 方法、`RunConfig` 9 字段、`Span` 11 字段、`Interrupt` / `PregelTask` 的类型面**一字不动**；`Checkpointer.get_tuple` 的返回结构挂起本 feature 解冻 ⇒ **L1 符号面零改动** | `src/freegraph/contracts/types.py:260-311` · `src/freegraph/contracts/protocols.py:76-138` · `src/freegraph/contracts/trace.py:27-92` | **FR-001** · **FR-011** · **FR-012** · **FR-025** · 裁定 1 / 3 |

---

## 形态锁定裁定（本 feature 必办 · `/speckit.plan` 与 `/speckit.implement` MUST 照此执行）

### 裁定 1 · `MemorySaver` 的模块路径

**锁定**：规范入口 = **`freegraph.persistence.MemorySaver`**。

| 项 | 锁定值 |
|---|---|
| 包目录 | `src/freegraph/persistence/`（**L4** · 层注册表已登记） |
| 公开路径 | `from freegraph.persistence import MemorySaver` |
| 实现文件 | `src/freegraph/persistence/memory.py`（**内部实现细节**；公开符号 `MemorySaver` / `InMemorySaver` / `CheckpointTuple` 的兼容矩阵行按 **D-07** 由 **B24F1 / B25F1** 增加；B14F1 只更新 `Checkpointer` 行） |
| 上游兼容别名 | `freegraph.persistence.InMemorySaver is MemorySaver`（**同一对象** · 照抄上游 `memory/__init__.py:634` 的别名习惯；**不**是第二套实现） |
| 构造签名 | `MemorySaver(*, on_checkpoint: Callable[[StateSnapshot], None] \| None = None)` —— 无必填参数；`on_checkpoint` 是 H-8 的**数据源**（见裁定 11） |
| 导出面 | `freegraph.persistence.__all__` = `["MemorySaver", "InMemorySaver", "CheckpointTuple"]`（`CheckpointTuple` 见裁定 3） |
| 门面 | `freegraph.graph`（门面）**MUST NOT** 转出 `MemorySaver`（`facade-L1-L3` 例外**不覆盖 L4** · G18）⇒ 用户从 `freegraph.persistence` 直接注入 |

**理由**：① 层注册表已把 L4 固定为 `persistence`；② 门面不得 import L4（G18），故不放在 `freegraph.graph`；
③ 与上游 `langgraph.checkpoint.memory` 的「独立持久化子包」定位同构；④ 模块路径一旦锁定，
`harness/demo/graph_core.py` 的硬断言与 `harness/demo/README.md` 的待锁定清单随之关闭。

### 裁定 2 · `compile(checkpointer=...)` 的注入与编译期校验

**锁定**：注入用法 = `g.compile(checkpointer=MemorySaver())`（**既有 B7F2 关键字** · 不改名）；
编译期校验在 **L3 `compile()` 边界**完成（**MUST NOT** 让 L3 import L4 —— L3 低于 L4，向上 import 违规）。

| 传入值 | 编译期 | 运行期落盘 |
|---|---|---|
| `None` | 接受 | 不落盘 |
| `True` / `False` | **接受并原样记录**（上游 `ensure_valid_checkpointer` 同款 · `types.py:109-118`） | **不落盘**（v1 无子图继承语义 · C26 属 v2）⇒ 视为「无 saver」，MUST NOT 抛 `AttributeError` |
| 满足 `freegraph.contracts.Checkpointer` 的对象 | 接受 | 落盘 |
| 其它对象 / 字符串 / 数字 | **抛 `TypeError`**，消息点名「期望 `BaseCheckpointSaver` 等价物、`True`、`False` 或 `None`」 | —— |

- 校验用 **L1 的 `runtime_checkable` 协议**（`isinstance(obj, Checkpointer)`）⇒ **零 L1 符号新增**；
  校验函数是 **L3 私有实现**（前导下划线），不进公开面。
- `CompiledGraph.checkpointer` 的**记录方式零改动**（B7F2 冻结面）⇒ 本 feature 只在构造前插入校验。
- 该行为是 **B7F2 偏离登记 X-4 的消解**：B7F2 的差分场景 D-77（非 saver 对象被接受）在本 feature 后
  **改为 `TypeError`** ⇒ 必须在 `tests/differential/` 与 B7F2 的执行记录中同步（**不是**新增偏离）。

### 裁定 3 · 读侧载体：`CheckpointTuple`

> **2026-11-22 澄清轮 · 用户确认选项 A**（恰好 3 个字段 · 不加上游别名 / 第二套结构）。

**锁定**：`get_tuple(config)` 返回 **`freegraph.persistence.CheckpointTuple`**（`frozen=True, slots=True`），
**恰好三个公开字段**（与 B10F1 契约 §2 逐字对应）：

| 字段 | 类型 | 语义 |
|---|---|---|
| `snapshot` | `freegraph.contracts.StateSnapshot` | L1 的 **8 字段**快照（见裁定 5 / FR-012） |
| `pending_writes` | `tuple[tuple[str, str, Any], ...]` | `(task_id, channel, value)` 三元组 · 按 `(task_path, task_id, idx)` 升序（上游 `writes_sort_key`）· 只含该 checkpoint 的写入 |
| `scheduler` | `dict[str, Any]` | 调度账本（纯数据 · JSON 可序列化）· `put` 的 `metadata["scheduler"]` **原样** |

- **不新增** `.config` / `.checkpoint` / `.metadata` 字段 ⇒ 与上游 `CheckpointTuple` 的形态差异
  是**已冻结的跨 feature 契约**（B10F1 `checkpoint-contract.md` §2），不是本 feature 的偏离。
- `get_tuple` 查不到 ⇒ **返回 `None`**（不抛异常）⇒ B10F1 视为「没有挂起的中断」。

### 裁定 4 · 版本号：**双命名空间**，不得互相改写

本 feature 涉及两种**不同**的版本，MUST 严格区分：

| 命名空间 | 载体 | 类型 | 谁维护 | 用途 |
|---|---|---|---|---|
| **调度版本** | `metadata["scheduler"]["channel_versions"]` / `node_versions` / `versions_seen` | `int` | **L2 调度器**（B7F1） | **触发判定**（`version(s) > seen`） |
| **checkpoint 顺位** | `CheckpointTuple.snapshot.config.configurable["checkpoint_id"]` | 每线程单调递增的 32 位零填充十进制字符串 | **`MemorySaver`** | `get_tuple` 取指定快照 / `list` 排序 / `before` 过滤 / span 的 `checkpoint_id` |

- **锁定**：`MemorySaver.put` MUST **原样保存** `metadata["scheduler"]`，**MUST NOT** 重新编号、
  归一化或调用 `get_next_version` 改写调度版本 ⇒ ⇒ **触发判定所用的版本 == 持久化后的版本**（SC-004）。
- **锁定**（**2026-11-22 澄清轮 · 用户确认选项 A**）：`get_next_version(current, channel=None)`
  返回 **`int`**：`current is None ⇒ 1`；`isinstance(current, int) 且非 bool ⇒ current + 1`；
  其它 ⇒ `TypeError`。⇒ 与 **B7F1 的 `dict[str, int]` 通道版本**同命名空间
  （**MUST NOT** 返回上游 memory 的字符串形式）。
  关系：**SAME** 上游 `BaseCheckpointSaver.get_next_version` 的默认整数语义（`base/__init__.py:721-740`）；
  **DIFF** 上游 `InMemorySaver` 的字符串覆写（`memory/__init__.py:622-630`）⇒ 登记 **X-02**。
- **锁定**：checkpoint 顺位 id 由 `MemorySaver` 每线程从 `1` 开始递增，格式 `f"{n:032d}"`
  ⇒ 字典序 == 数值序 ⇒ `list` / `before` 可排序。上游用 `uuid6`（`_checkpoint.py:31,209`）
  ⇒ 登记 **X-01**（标准库无 uuid6；单调计数器更适合内存 saver）。
- **跨 feature 断言**：同一次运行中，`get_tuple().scheduler["channel_versions"][ch]` == 该轮
  `SchedulerState.channel_versions[ch]`（逐 key 相等）；`get_next_version(prev)` == `prev + 1`。

### 裁定 5 · 每轮快照的持久化策略与计数

> **2026-11-22 澄清轮 · 用户确认选项 A**（初始惰性写；挂起写计入该轮；`interrupt_after` 代替该轮每轮快照；
> 首轮前 `interrupt_before` 兼作初始快照；收敛空轮不写）。

**锁定**：`MemorySaver` 只是存储；**写盘时机**由运行期接线（本 feature 在 L2/L3 的既有
`run_graph` 路径中，用**鸭子类型**调用 saver，**不 import L4**）负责。

| 时机 | 写什么 | `next` | `interrupts` / `tasks` | 备注 |
|---|---|---|---|---|
| **初始（round 0）** | `put` | 第一轮将执行的节点名 | `()` / `()` | **惰性**：在第一个 `_run_round` **之前**写；若先命中 `interrupt_before`，则该挂起写**兼任初始快照**（不重复写） |
| **每轮执行完成** | `put` | **下一轮**将执行的节点名；收敛 ⇒ `()` | `()` / 本轮 `tasks`（**历史 / 流数据源**；⚠️ 自 **B15F1** 起，`get_state` / `get_state_history` / `stream(checkpoints)` 的 `tasks` 由读取层按上游 **next-tasks** 重建，**MUST NOT** 直接使用本字段） | 在**写入合并成功之后**写 ⇒ 失败轮不写 |
| **动态中断挂起** | `put` + `put_writes` | 挂起快照的 `next`（可为空） | 本轮中断 / `()` | **该写就是本轮的快照**（不再另写每轮快照）；**挂起快照的 `tasks` 恒为 `()`**（与 B10F1 的冻结挂起写一致） |
| **静态 `interrupt_before` 挂起** | `put` | 待执行节点名 | `()` / `()` | 若**此前无任何快照**，它**兼任初始快照** |
| **静态 `interrupt_after` 挂起** | `put` | `next` | `()` / `()` | **代替**该轮的每轮快照（不重复）；**挂起快照的 `tasks` 恒为 `()`** |
| **静态恢复完成（F-10）** | `put`（由 B13F1 写一次） | `()` | `()` / `()` | 本 feature 的每轮策略 MUST NOT 与之重复 / 冲突 |

> ⚠️ **自 B15F1 起（✅ 已交付 · B15F1）**：本 feature 存储的 `tasks`（「每轮完成态」/ 挂起 `()`）
> 保留为**历史 / 流数据源**；**`CompiledGraph.get_state` / `get_state_history` /
> `stream(checkpoints)` 的 `tasks` MUST 由读取层按上游 next-tasks 语义重建**
> （`snapshot.next` + `.scheduler["fanout"]` + pending `__interrupt__`），**MUST NOT** 直接使用
> `snapshot.tasks`。B8F2 的 `stream(tasks)` 仍是「每完成一个 task 一条」的完成态事件，二者
> 语义边界写死。此为 B15F1 于 **2026-11-23** 按宪法原则 XII「最优设计优先」+ 原则 XI「上游优先」
> 作出的**回溯修订**（**拆分而不删**：原存储口径保留）。

**计数判据**：
- **正常跑完**的图：快照数 == **实际执行过的 super-step 轮数 + 1**（初始）。
  「实际执行过」= 至少跑了一个节点；**收敛空轮不产生快照**。
- **动态中断挂起**：快照数 == **含挂起轮在内的已执行轮数 + 1**（初始 + 每轮一个；挂起轮一个）。
- **静态挂起**：挂起快照**计入**该轮的快照；`interrupt_before` 在首轮前命中时，
  挂起快照**就是**初始快照 ⇒ 快照数 == **0 + 1**。
- 该策略 MUST NOT 改变图的**状态 / 节点执行次数 / 返回 dict**（SC-005）。

### 裁定 6 · `put` / `put_writes` 的写入语义

**锁定（读侧 / 写侧关键字逐字）**：

```
put(config, *, values, metadata) -> RunConfig
put_writes(config, *, writes, task_id, task_path="") -> None
```

- `put`：
  - `values` MUST 是 `Mapping` ⇒ 存**深拷贝**；`metadata` MUST 是 `Mapping` ⇒ 存**深拷贝**；否则 `TypeError`。
  - 为当前 `thread_id` 生成**新的 checkpoint 顺位 id**，`parent_config` = 上一快照的 `config`（首个为 `None`）。
    > ⚠️ **回溯修订（B16F1 · 2026-11-23 · 拆分而不删）**：自 B16F1 起，当
    > `config.configurable["checkpoint_id"]` 为**非空字符串**时，`parent_config` = 该 id
    > （显式父链，用于时间旅行分叉）；缺失 / 空串仍保持「上一快照（最新）」原语义。
    > 运行期常规写盘携带「当前 checkpoint id」作 parent，可观察行为不变。
    > 新口径见 `specs/b16f1-update-state-time-travel/spec.md` 裁定 3 / FR-017 / R-2。
  - 返回一个新的 `RunConfig`，其 `configurable["checkpoint_id"]` = 新 id（**上游同款**：`put` 返回带 id 的 config）；
    `thread_id` = 生效的 `thread_id`；`context` = `None`（见裁定 12）；**不**复制 `metadata` / `tags`。
  - 新快照的 8 字段按 FR-012 组装：`values` / `next` / `config` / `metadata` / `created_at` /
    `parent_config` / `tasks` / `interrupts`；后四者从 `metadata` 的 `next` / `tasks` / `interrupts` 取，
    缺省分别为 `()` / `()` / `()`；`metadata` 字段 = 原 `metadata` 深拷贝；`created_at` = 当前 UTC ISO-8601。
- `put_writes`：
  - `writes` = `(channel, value)` 对的序列；`channel` MUST 是 `str`；`task_id` MUST 是非空 `str`；
    `task_path` 缺省 `""`（内部保存，**不**出现在 `.pending_writes` 三元组里）。
  - 目标快照 MUST 由 `config.configurable["checkpoint_id"]` 指定（**上游同款**）：
    缺该 key ⇒ `KeyError`；该 id 在本线程不存在 ⇒ `ValueError`（更明确的失败信号 · 登记 **X-07**）。
    **MUST NOT** 隐式回退到「最新快照」⇒ **不**隐式创建快照。
  - 去重键**逐字照抄上游**：`inner_key = (task_id, WRITES_IDX_MAP.get(channel, idx))`
    （`WRITES_IDX_MAP = {__error__: -1, __scheduled__: -2, __interrupt__: -3, __resume__: -4}` ·
    `base/__init__.py:815-824`）。普通通道 `idx` = 本次调用内的位置 ⇒ 跨调用同 `(task_id, idx)`
    **首次写入生效**（后续忽略）；保留通道 ⇒ 负索引 ⇒ **最后一次生效**（覆盖，**同一次调用内也覆盖**）。
  - `.pending_writes` 返回**上游同款排序**：按 `(task_path, task_id, idx)` 升序
    （`writes_sort_key` · `base/__init__.py:185-196`）；值存**深拷贝**。
- `list(config=None, *, filter=None, before=None, limit=None)`：
  - `config=None` ⇒ 全部线程（`thread_id` 按存储**插入序** · 上游同款、不排序；同线程 checkpoint id **降序**）；
    `config` 有 `thread_id` ⇒ 只列该线程；`config.configurable["checkpoint_id"]` 有值 ⇒ 只列该 id。
  - `filter` 按 `metadata` 顶层 key 精确匹配（AND）；`before` 排除 id **>= before 的 id**（同线程）；
    `limit <= 0` ⇒ 空；否则最多 `limit` 条。返回**迭代器**（上游 `list` 同款）。
- `get_tuple(config)`：`configurable["checkpoint_id"]` 有值 ⇒ 取该快照（不存在 ⇒ `None`）；
  否则取该线程**最新**快照。`.pending_writes` 只含该快照的写入。
- `delete_thread(thread_id)`：删除该线程的**全部**快照 + 写入 + 内部状态；幂等；不影响其它线程；
  之后 `get_tuple` ⇒ `None`、`list` ⇒ 空。
- `delete_for_runs(run_ids)` / `copy_thread(source, target)`：**存在**（协议结构性要求），
  v1 **抛 `NotImplementedError`**（上游 `InMemorySaver` 未覆写、由基类抛出 · `base/__init__.py:355,374`）
  ⇒ 登记 **SAME**；本 feature **不**实现运行级删除 / 线程复制（属 B15F1 / B16F1 的存储后端职责）。
  > ⚠️ **【历史 · 已被增量裁定 14 取代 · 拆分而不删】**（2026-12-07 · 增量 Q1 = A）：
  > `delete_for_runs` / `copy_thread` / `prune` 改为**自研真实现**（按上游 docstring 语义规格 ·
  > 登记 **X-09** `DIFF · 上游无实现`）⇒ 本条的「抛 `NotImplementedError`」与「登记 SAME」
  > **MUST NOT** 再作现行判据；现行口径见 FR-104 / FR-105 / FR-106 / FR-107 · SC-102 / SC-103 / SC-104。

### 裁定 7 · `thread_id` 缺失 / 无效时的行为

> **2026-11-22 澄清轮 · 用户确认选项 A**（运行期跳过落盘；直接调用 saver 抛 `ValueError`）。

- **运行期**（`invoke` / `run_graph`）：生效 `thread_id`（`RunConfig.resolved_thread_id()`）为
  `None` / 空串时，**跳过全部 saver 调用**（不 `get_tuple`、不 `put`、不 `put_writes`）
  ⇒ ⇒ 图照常执行，结果与未注入 checkpointer **一致**（SC-005）⇒ **MUST NOT** 静默把 `None` 当成一个共享会话。
- **直接调用 `MemorySaver`**：`get_tuple` / `put` / `put_writes` / `list(config)` 遇到缺失
  `thread_id` ⇒ 抛 **`ValueError`**（点名 `thread_id`）；`list(None)` 不需要 `thread_id`。
  ⇒ 与上游「缺 `thread_id` 时明确失败（实测 `ValueError`）」的差异登记 **X-03**（更明确的失败信号）。
- `delete_thread` 的 `thread_id` MUST 是 `str`；非 `str` ⇒ `TypeError`。

### 裁定 8 · 隔离、拷贝与纯数据

- **线程隔离**：存储键至少含 `thread_id`；不同 `thread_id` 的快照 / 写入 / 计数器**互不可见**。
- **防御性拷贝**：`put` / `put_writes` 存入**深拷贝**；`get_tuple` / `list` 返回**深拷贝**
  （`snapshot` / `pending_writes` / `scheduler` 中的可变容器都不与内部存储共享）
  ⇒ 调用方修改返回值 MUST NOT 污染已存快照，也 MUST NOT 跨线程串扰。
- **可拷贝前提**：载荷 MUST 可被标准库 `copy.deepcopy`；不可拷贝的对象 ⇒ 原异常传播
  （**MUST NOT** 静默退化为共享引用）。`scheduler` 由 B10F1 保证 **JSON 可序列化**的纯数据；
  `MemorySaver` **不**额外做 JSON 编码（上游用 msgpack，本 feature 用深拷贝 ⇒ 登记 **X-05**）。
- **线程安全**：`MemorySaver` 的公开方法 MUST 在**每实例一把 `threading.RLock`** 下串行化
  （`on_checkpoint` 回调在释放锁**之后**调用）；并发 `put` / `get_tuple` / `list` / `delete_thread`
  MUST NOT 导致 `RuntimeError` 或数据串扰。
- **回调隔离**：`on_checkpoint` 抛出的异常 MUST NOT 传播给 `put` 的调用方、MUST NOT 回滚已提交的快照
  ⇒ 「一个观察者坏了不能拖垮落盘」（与 trace sink 的失败隔离同款）。

### 裁定 9 · 静态挂起 / fan-out / 屏障的**原样存取**

- `.snapshot.interrupts` 与 `.snapshot.tasks` 从 `metadata` 的 `interrupts` / `tasks` 取；
  **静态挂起允许 `interrupts == ()` 且 `next == ()`** ⇒ MUST NOT 要求「必须有动态中断载荷」。
- `.scheduler` MUST 原样保存 / 还原 `suspension_kind` / `static_ack` / `fanout` / `versions_seen` /
  `channel_versions` / `node_versions` / `dynamic_edges` 的全部既有键（含**屏障的 `seen`**）。
  ⇒ 屏障恢复后目标 MUST NOT 被重复触发（SC-017）。
- `task_id` 口径：标准任务 = **节点名**；fan-out = **`f"{节点名}:{TaskId}"`**
  ⇒ 同一轮同一节点可有**多个** `task_id` ⇒ MUST NOT 假设「一轮一个节点一个任务」。
- fan-out 载荷（目标 + 原样入参 + TaskId）MUST 随调度账本一起保存 / 还原；
  `MemorySaver` **不**解释 fan-out 结构（**不透明载荷**）。

### 裁定 10 · 「真异常 + 中断同现」的中断留痕

- 运行期在同一轮里既收集到**真异常**又收集到**中断**时，MUST **先**把该轮的每个中断元组
  经 `put_writes` 写入**该轮起点所用的 checkpoint**（失败轮不新建快照；`task_id` = 对应节点名 / fan-out task key；
  `channel = "__interrupt__"`；`value` = 该任务的中断元组），**然后**原样抛出真异常。
- 真异常的**类型 / 消息 / 对象 identity** MUST NOT 改变；MUST NOT **为中断留痕**用
  `add_note` / 调度状态字段「自创留痕」⇒ 该行为的唯一载体 = **pending writes**
  （上游同款 · `_runner.py:588-591`）；⚠️ B12F1 既有的其余并发失败附注
  （`attach_failure_notes` · X-2）是**另一件事**，MUST 保留。
- 该轮若尚无 `put`（失败轮不合并）⇒ pending writes 附着在**上一轮**（或初始）checkpoint 上
  ⇒ `get_tuple` 能读到 ⇒ **B10F1 / B12F1 的 X-5 / X-4 自动消解**。
- MUST NOT 把本项宣传为「新能力」——它只是上游本来就这样。

### 裁定 11 · `checkpoint_id` 进节点 span + `checkpoints` 事件数据源

- **span**：运行期 MUST 维护「当前 super-step 起点所用的 checkpoint id」（初始快照 id；
  后续轮 = 上一轮落盘后的 id）⇒ 通过 `start_node_span(..., checkpoint_id=<id>)` 的**既有参数**
  填入**节点 span**；模型 / 工具 span 继续从节点 span 继承。`Span` 的 11 字段**零改动**；
  未挂 checkpointer / `thread_id` 缺失 ⇒ `checkpoint_id is None`（合法现状）。
- **事件数据源**（**2026-11-22 澄清轮 · 用户确认选项 A**）：`MemorySaver` MUST 提供两条同源出口：
  1. `on_checkpoint(snapshot: StateSnapshot)` 构造参数（可选）——**每次成功的 `put` 恰调用一次**；
  2. `list()` 的历史枚举。
  ⇒ 两者给出的快照 MUST 与 `get_tuple().snapshot` **同形**（8 字段 · 同 id · 同 values / next / tasks / interrupts）。
- **边界**：本 feature **只交付数据源**；`stream(..., stream_mode="checkpoints")` 的**消费端接线**
  仍归 **B8F2 / B15F1**（B8F2 v1 忽略 `checkpointer`；⚠️ **B15F1 起（✅ 已交付）** `checkpoints` 档 carve-out）
  ⇒ 本 feature MUST NOT 伪造 stream 事件，
  MUST NOT 在 `StreamSession` 里另立一条 checkpoint 路径。该边界列入 **Out of Scope**（能力边界 · **非偏离**）。

### 裁定 12 · `context` 不持久化

- `MemorySaver` MUST NOT 读取、保存、还原、透出 `RunConfig.context`；
  `snapshot.config.context` MUST 为 `None`；`metadata` MUST NOT 由本 feature 注入 `context`。
- 恢复路径的 `context` 由调用方本次传入的 `RunConfig` 决定（B8F3 已接线）⇒ **不**从快照还原。
- MUST NOT 把 `context` 塞进 `snapshot.config.configurable`；MUST NOT 回退到 `configurable` 承载 `context`。

### 裁定 13 · `MemorySaver` 的失败信号（不新增异常类型）

- 非法参数（非 `Mapping` / 非 `str` / 缺 `thread_id` /
  `put_writes` 缺 `checkpoint_id` / 指定 id 不存在 /
  `get_next_version` 的非法 `current`）⇒ 使用**内置** `TypeError` / `ValueError` / `KeyError`
  （`put_writes` 缺 `checkpoint_id` 逐字上游 ⇒ `KeyError`；其余点名参数）。
- 不做 I/O、不读环境变量、不联网 ⇒ 不存在 `OSError` / 超时 / 权限类失败。
- 深拷贝失败 ⇒ 原异常传播（不包装）。
- **MUST NOT** 新增 L1 异常类型（B1F1 的异常面零改动）。

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 每一步的状态都被记下来了（Priority: P1）

作为用户，我跑完一张图后，希望能在**每一步**看到状态快照，从而复盘状态如何演进。

**Why this priority**：这是本 feature 的**判定核心**——「快照持久化」若不可用，后续所有状态历史 /
时间旅行都无从谈起。

**Independent Test**：用 `MemorySaver` 跑一张两节点的顺序图（`a → b`），
`list(RunConfig(thread_id="t"))` 的长度为 **3**（初始 + `a` 后 + `b` 后），
且每条的 `values` 与对应轮次的稀疏状态一致。

**Acceptance Scenarios**：

1. **Given** 一张 `a → b` 的图与 `thread_id="t"`，**When** `invoke` 正常跑完，
   **Then** 历史快照数 == 实际执行轮数 + 1，且最后一条 `next == ()`。
2. **Given** 同一张图，**When** 不注入 checkpointer 跑完，**Then** 无任何快照被创建，
   且返回的完整状态与注入时**逐字段相等**。
3. **Given** 两次不同 `thread_id` 的运行，**When** 分别 `list`，**Then** 各自只看到自己的快照。

---

### User Story 2 - 未落地的写入也被记下来了（Priority: P1）

作为实现者，我需要 pending writes 被单独保存，以便崩溃后能重放。

**Why this priority**：快照与 pending writes 是**两种不同的数据**；只存快照会丢失
「哪些任务的哪些写入还没合并」。

**Independent Test**：`put(config, values={"x": 1}, metadata={...})` 后，
`put_writes(config, writes=[("x", 2)], task_id="n", task_path="n")`，
`get_tuple(config).pending_writes == (("n", "x", 2),)`；快照的 `values` 仍为 `{"x": 1}`
（**分层**：写入不合并进快照）。

**Acceptance Scenarios**：

1. **Given** 一个已 `put` 的线程，**When** `put_writes` 写入 `(task_id, channel, value)`，
   **Then** `get_tuple` 返回的 `.pending_writes` **逐三元组**相等。
2. **Given** 同一 `(task_id, channel)` 被普通通道写入两次，**When** 取回，
   **Then** **首次**写入生效；保留通道 `__interrupt__` / `__resume__` 则**最后一次**生效。
3. **Given** 一个不存在的线程，**When** 直接 `put_writes`，**Then** 抛 `ValueError`（点名先 `put`）。

---

### User Story 3 - 按 thread 隔离不同会话（Priority: P1）

作为用户，我同时跑两个会话，希望它们的 checkpoint **互不干扰**。

**Why this priority**：B12F1 的 D-5 明确把**持久侧**的会话隔离归本 feature；
隔离破坏 = 会话串扰 = 数据污染。

**Independent Test**：`thread-1` 与 `thread-2` 各写两条快照；
`get_tuple` / `list` 只看到自己的；`delete_thread("thread-1")` 后 `thread-2` 的数据**逐字节不变**。

**Acceptance Scenarios**：

1. **Given** `thread-1` 与 `thread-2` 各有数据，**When** 分别 `get_tuple`，
   **Then** 返回的 `.snapshot.values` / `.pending_writes` 互不可见。
2. **Given** `thread-1` 有多条快照，**When** `delete_thread("thread-1")`，
   **Then** 该线程的快照 + 写入清零，`thread-2` 不受影响。
3. **Given** 两个线程并发 `put` / `get_tuple`，**When** 结束后检查，**Then** 无串扰、无异常。

---

### User Story 4 - 挂起后用真实的 `MemorySaver` 恢复（Priority: P2）

作为用户，我在节点里 `interrupt("approve?")` 挂起后，希望通过 `Command(resume="yes")`
从节点起点重跑并拿到恢复值——**恢复必须走 checkpointer**。

**Why this priority**：宪法原则 IV 已拍板「恢复 MUST 挂 checkpointer」；
本 feature 是该决策的**第一个可用载体**（B10F1 的 V-1 人工验证承接）。

**Independent Test**：`app = g.compile(checkpointer=MemorySaver())`；
第一次 `invoke(..., cfg)` 挂起；第二次 `invoke(Command(resume="yes"), cfg)` 跑完，
返回含 `answer=yes`，且**只重跑被中断节点、并从该节点起点重跑**（图不从起点重跑），
`interrupt()` 之后的代码只执行一次。

**Acceptance Scenarios**：

1. **Given** 一个会 `interrupt` 的节点与同一 `thread_id`，**When** 首次 `invoke` 挂起，
   **Then** 快照 + `__interrupt__` 待写入都已落盘。
2. **Given** 上述挂起态，**When** `invoke(Command(resume="yes"), cfg)`，
   **Then** **只重跑被中断节点**（从该节点起点重跑）、拿到 `resume` 值并跑完；
   **已完成节点不重复执行**；历史快照继续追加。
3. **Given** 未挂 checkpointer，**When** `invoke(Command(resume=...))`，
   **Then** 抛 `InterruptError(reason="checkpointer_required")`（**原样传播**）。

---

### User Story 5 - 静态挂起 / fan-out / 屏障跨 checkpoint 存活（Priority: P2）

作为实现者，我需要静态挂起（`interrupt_before` / `interrupt_after`）、`Send` fan-out
与多源屏障的现场能被原样存取，恢复后不重复触发、不丢任务。

**Why this priority**：B13F1 / B11F1 / B7F4 的 D-5 / D-3 / D-4 把这三类现场**指名**交给本 feature。

**Independent Test**：带静态断点的图挂起后 `get_tuple`，`.scheduler` 含
`suspension_kind` / `static_ack` / `fanout` / `versions_seen`；恢复后完成快照**只写一次**，
且屏障目标未被重复触发。

**Acceptance Scenarios**：

1. **Given** `interrupt_before=["b"]` 且 `a` 已跑完，**When** 挂起后 `get_tuple`，
   **Then** `.snapshot.next` 指向 `b`，`.scheduler["suspension_kind"] == "static_before"`，
   `.snapshot.interrupts == ()`。
2. **Given** 一个 `Send` fan-out 产生两个任务，**When** 挂起后检查 pending writes，
   **Then** 两个 `task_id` 分别为 `f"{node}:{id}"`，**不**共用节点名。
3. **Given** 一个多源屏障，**When** 在屏障前暂停再恢复，
   **Then** 已消费的 `seen` 保留，屏障目标**不**被第二次触发。

---

### User Story 6 - `checkpoint_id` 可关联到 span 与事件（Priority: P3）

作为用户，我希望每个节点 span 与每条 checkpoint 事件都带同一个 `checkpoint_id`，
从而把 trace 与状态历史对齐。

**Why this priority**：B18F1 的 D-4 与 B8F2 的 D-2 把这两个可观测出口指名交给本 feature；
它们是「可诊断」的关联键，但不影响主执行语义。

**Independent Test**：挂 `MemorySaver` + tracer 跑一张单节点图，
节点 span 的 `checkpoint_id` 非 `None` 且等于最新快照 config 里的 id；
构造时传 `on_checkpoint`，回调次数 == `put` 次数，载荷与 `get_tuple().snapshot` 同形。

**Acceptance Scenarios**：

1. **Given** 挂了 checkpointer + tracer，**When** 跑一个节点，**Then** 节点 span 的
   `checkpoint_id` == 该轮起点快照的 id；子 span 继承同一个值。
2. **Given** 未挂 checkpointer，**When** 跑同一张图，**Then** 节点 span 的
   `checkpoint_id is None`（合法 · 不伪造）。
3. **Given** 构造时传 `on_checkpoint`，**When** 每次 `put` 成功，
   **Then** 回调恰收到一条与 `get_tuple().snapshot` 同形的快照；回调抛错不影响落盘。

---

### Edge Cases

- **未知线程**：`get_tuple` ⇒ `None`；`list` ⇒ 空；`delete_thread` ⇒ 幂等、不抛。
- **空写入**：`put_writes(writes=[])` ⇒ 合法，不新增三元组。
- **无 checkpoint 的写入**：`put_writes` 缺 `checkpoint_id` ⇒ `KeyError`（上游同款）；
  指定 id 不存在 ⇒ `ValueError`（X-07）；**不隐式建快照、不取最新**。
- **重复写入**：普通通道跨调用同 `(task_id, idx)` 首次生效；保留通道最后一次生效
  （**同一次调用内也覆盖**）；普通通道同一次调用内的不同 `idx` 全保留。
- **`metadata` 缺键**：`next` / `interrupts` / `tasks` / `scheduler` 缺失 ⇒ 分别按 `()` / `()` / `()` / `{}` 处理。
- **`next` / `interrupts` / `tasks` 为 list**：归一为 `tuple`；`scheduler` 保持 `dict`。
- **`values` / `metadata` 非 `Mapping`**：`TypeError`（点名参数）。
- **深拷贝失败**：原异常传播，存储不留下半成品（一次 `put` 要么完整提交，要么完全不变）。
- **`thread_id` 缺失**：运行期跳过落盘；直接调用 saver ⇒ `ValueError`。
- **`thread_id` 为 `""`**：同「缺失」处理（空串不是合法会话标识）。
- **`get_next_version`**：`None ⇒ 1`；`0 ⇒ 1`；`k ⇒ k+1`；`"1"` / `True` ⇒ `TypeError`。
- **checkpoint id 排序**：`f"{n:032d}"` 的字典序与数值序一致；`before` 用同线程 id 比较。
- **`list(before=...)`**：排除 `id >= before_id` 的项；`before` 指向不存在的 id ⇒ 按字符串比较，不抛。
- **`list(limit=0)` / 负值**：空序列。
- **`list(filter=...)`**：只匹配 `metadata` 顶层 key；值按 `==` 比较。
- **`delete_thread` 后重建**：同 id 重新 `put` ⇒ 新线程、计数器从 1 开始、无旧数据。
- **`copy_thread` / `delete_for_runs`**：存在但抛 `NotImplementedError`（v1 边界）。
  ⚠️ **【历史 · 已被增量裁定 14 取代】**：改为**真实现** ⇒ 现行边界见增量 Edge Cases
  （幂等 / `source == target` 无操作 / 非 `str` ⇒ `TypeError` / `prune` 非法 `strategy` ⇒ `ValueError`）。
- **编译期非法 checkpointer**：`object()` / `"saver"` / `0` / `[]` ⇒ `TypeError`。
- **`checkpointer=True` / `False`**：编译接受、原样记录；运行期不落盘、不抛 `AttributeError`。
- **`checkpointer=None`**：运行期零 saver 调用；返回状态与注入时一致。
- **`context` 非空**：不得出现在 `snapshot.config` / `.scheduler` / pending writes 中。
- **静态挂起且 `interrupts=()`**：合法，不得被误判为「无挂起」。
- **`interrupt_before` 首轮前命中**：挂起快照兼任初始快照，快照数 == 1。
- **`interrupt_after` 命中**：挂起快照代替该轮每轮快照，不重复。
- **真异常 + 中断同现**：pending writes 有中断；抛出的异常对象 identity / 类型 / 消息不变。
- **fan-out 同轮多任务**：同一节点名可对应多个 `task_id`；不得互相覆盖。
- **屏障暂停恢复**：`seen` 保留；目标不重复触发。
- **回调抛错**：不影响 `put` 的返回值与已提交快照。
- **回调内再调用 saver**：锁已释放 ⇒ 不死锁（重入安全）。
- **并发**：两个线程同时 `put` / `get_tuple` ⇒ 串行化，无数据串扰。
- **上游版本漂移**：换 `langgraph` 版本后，本 spec 的全部行号 MUST 重新核实。

---

## Upstream Parity *(mandatory — 宪法原则 XI「上游优先」)*

**Upstream version**: `langgraph` **1.2.11**（取证于 **2026-11-22** · 本仓库 `.venv`）

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | 内存 saver 入口与别名 | `checkpoint/memory/__init__.py:34`（`InMemorySaver`）· `:634`（`MemorySaver = InMemorySaver`） | `freegraph.persistence.MemorySaver`；`InMemorySaver` 为同一对象别名（**模块路径由层注册表固定为 L4**；包名差异非行为偏离） | SAME | 层注册表固定 L4 = `persistence` |
| P-02 | pending write 三元组 / 排序 | `checkpoint/base/__init__.py:32`（`PendingWrite = tuple[str, str, Any]`）· `:185-196`（`writes_sort_key`） | `(task_id, channel, value)` 三元组；顺序按 `(task_path, task_id, idx)` 升序 | SAME | B10F1 契约 §2 · 实测 1.2.11 |
| P-03 | `get_tuple` 取最新 / 按 id | `checkpoint/memory/__init__.py:239-320` | 取最新；`configurable["checkpoint_id"]` 有值则取指定；不存在 ⇒ `None` | SAME | 上游同款 |
| P-04 | `list` 顺序 / 过滤 | `checkpoint/memory/__init__.py:321-427` | `config=None` 时线程按存储**插入序**；同线程 id 降序；`filter` / `before` / `limit` 同款 | SAME | 上游同款 · 实测 1.2.11 |
| P-05 | `put` 写快照 + 父链 + 返回新 config | `checkpoint/memory/__init__.py:430-473` · `:459` | 写快照 + `parent_config`；返回带新 `checkpoint_id` 的 `RunConfig`（关键字由 B10F1 冻结为 `values` / `metadata`，**属跨 feature 契约、非行为偏离**） | SAME | 跨 feature 契约已冻结 |
| P-06 | `put_writes` 去重 / 覆盖 | `checkpoint/memory/__init__.py:476-512` · `checkpoint/base/__init__.py:815-824`（`WRITES_IDX_MAP`） | 去重键 `(task_id, WRITES_IDX_MAP.get(channel, idx))`；普通通道跨调用同 `(task_id, idx)` 首次生效；保留通道最后生效（**同调用内也覆盖**） | SAME | 上游同款 · 实测 1.2.11 |
| P-07 | `delete_thread` | `checkpoint/memory/__init__.py:514-528` | 删除该线程快照 + 写入 + 内部状态；幂等 | SAME | 上游同款 |
| P-08 | `delete_for_runs` / `copy_thread` | `checkpoint/base/__init__.py:355-388`（基类 `NotImplementedError`）· `memory/__init__.py` 未覆写 | 方法存在；v1 抛 `NotImplementedError` | SAME | 上游内存 saver 同样未实现 |
| P-08′ | 同上（**2026-12-07 增量订正**） | `checkpoint/base/__init__.py:355`（`delete_for_runs`）· `:374`（`copy_thread`）· `:398`（`prune`）—— 实测三者 `InMemorySaver` **均未覆写**（`memory/__init__.py` 全 707 行）· 基类只有 docstring + `raise NotImplementedError` | **自研真实现**（FR-104 / FR-105 / FR-106 / FR-107） | **DIFF（X-09 · 上游无实现）** | 增量裁定 14（Q1 = A）· 取代 P-08 的 **SAME** 结论（「上游未实现」的**事实**仍成立） |
| P-09 | `get_next_version` | `checkpoint/base/__init__.py:721-740`（默认 `int+1`）· `memory/__init__.py:622-630`（字符串覆写） | `int+1`（`None ⇒ 1`） | DIFF（X-02） | 与 B7F1 的 `dict[str, int]` 同命名空间；**不**照抄 memory 的字符串覆写 |
| P-10 | checkpoint id 生成 | `pregel/_checkpoint.py:31,209`（`uuid6(clock_seq=step)`） | 每线程单调递增 32 位零填充十进制字符串 | DIFF | 标准库无 uuid6；内存 saver 用计数器即可排序 ⇒ **X-01** |
| P-11 | `StateSnapshot` 8 字段 | `langgraph/types.py:684-701` | L1 `StateSnapshot` 8 字段逐字同构 | SAME | B1F1 已冻结 |
| P-12 | 保留通道名 | `langgraph/_internal/_constants.py:9,11,13,17`（`INTERRUPT` / `RESUME` / `ERROR` / `SCHEDULED`） | `__interrupt__` / `__resume__` 逐字；`__error__` / `__scheduled__` 同款保留 | SAME | B10F1 契约 §5 |
| P-13 | 真异常 + 中断同现时中断留痕 | `pregel/_runner.py:588-591`（中断写 pending writes）· `:687`（真异常先抛）· `:690`（合并中断） | 先 `put_writes(__interrupt__, ...)`，再原样抛真异常 | SAME | 消解 B10F1 X-5 / B12F1 X-4 |
| P-14 | `checkpoints` 事件数据源 | `pregel/_loop.py:631-636`（`_emit("checkpoints", map_debug_checkpoint, ...)`）· `debug.py:144-185`（事件 vs `get_state()` 同形） | `on_checkpoint` + `list()` 提供同形数据源；stream 消费端归 B8F2 / B15F1 | SAME | D-2 只要求数据源；消费端接线属 Out of Scope（能力边界 · 非偏离） |
| P-15 | 编译期 checkpointer 校验 | `types.py:109-118`（`ensure_valid_checkpointer`）· `graph/state.py:1179,1234` | 接受 `None` / `True` / `False` / 满足 L1 `Checkpointer` 的**鸭子类型**对象；其它 ⇒ `TypeError` | DIFF（X-08） | **比上游更宽松**：上游要求 `BaseCheckpointSaver` 子类，freegraph 用 `runtime_checkable` 协议（零依赖必然取舍） |
| P-16 | 线程隔离的存储键 | `checkpoint/memory/__init__.py:93`（`storage[thread_id][checkpoint_ns][checkpoint_id]`） | `thread_id` 为一级键；不同线程互不可见 | SAME | B12F1 D-5 |
| P-17 | `MemorySaver` 的开发 / 调试定位 | `checkpoint/memory` 的文档与上游实践（仅内存、进程结束即丢失） | 明确定位为开发 / 调试；生产归 B15F1 | SAME | 发起者 2026-11-05 拍板 |
| P-18 | 缺失 `thread_id` | 上游挂 checkpointer 但缺 `thread_id` ⇒ 明确失败（实测 1.2.11 抛 `ValueError`；部分入口为 `KeyError`） | 运行期跳过落盘；直接调用 saver ⇒ `ValueError` | DIFF（更明确 / 更宽容） | SC-005（注入不改变执行结果）⇒ **X-03** |
| P-19 | `context` 的持久化 | 上游 `RunnableConfig` 可携带任意 `configurable`，checkpoint 会保存 config | 明确**不**持久化 `context`；`snapshot.config.context is None` | DIFF | B8F3 D-1 / D-3 ⇒ **X-04** |
| P-20 | 序列化 / 拷贝 | 上游 msgpack serde（`memory/__init__.py:93` 的 `serde`） | 标准库 `copy.deepcopy`（进程内内存实现） | DIFF | 零第三方依赖；B15F1 再做序列化 ⇒ **X-05** |
| P-21 | `checkpointer=True` / `False` 的**运行期**语义 | `types.py:100`（`Checkpointer` = `None` 或 `bool` 或 `BaseCheckpointSaver`）· `pregel/main.py:2579-2583`（`False` / `True` 的运行期分支） | 编译接受并记录；运行期视为「无 saver」（v1 无子图 · C26 属 v2） | DIFF | 保持 B7F2 的记录面不破；避免运行期 `AttributeError` ⇒ **X-06** |

### 差分场景组 *(mandatory — 落 `tests/differential/`)*

> 上游缺席 ⇒ **skip**（沿用 B5F2 / B9F1 的「缺席即 skip」纪律）；CI 的 Linux 全量档真跑。
>
> ⚠️ **上游的额外起点快照**：`langgraph 1.2.11` 的 `InMemorySaver` 会额外保存一个
> `__start__` checkpoint（`metadata["step"] == -1`）；差分比较「实际 super-step 快照」
> 时 MUST **排除**它（否则两边计数稳定差 1）。

| # | 场景 | 断言（节点序列 / 最终状态 / 失败与否） | 判词 |
|---|---|---|---|
| D-01 | 单节点图 + `MemorySaver` | 完成；快照数 == 1 + 1；`next=()` | SAME |
| D-02 | `a → b` 两节点图 | 完成；快照数 == 2 + 1；每轮 `values` 稀疏状态一致 | SAME |
| D-03 | `get_tuple` 取最新 / 指定 id | 两者返回的 `values` / `next` 与预期一致；未知 id ⇒ `None` | SAME |
| D-04 | `put_writes` 去重 / 覆盖 / 排序 | 普通通道跨调用同 `(task_id, idx)` 首次生效；保留通道最后生效（**同调用内也覆盖**）；`.pending_writes` 按 `(task_path, task_id, idx)` 升序 | SAME |
| D-05 | 两个 `thread_id` 并行 | 互不可见；`delete_thread` 只清一个 | SAME |
| D-06 | `list` 的 `filter` / `before` / `limit` | 结果集合 / 顺序 / 长度与上游同款；`config=None` 线程按**插入序** | SAME |
| D-07 | `interrupt` → `Command(resume=...)` | 完成；**只重跑被中断节点且从该节点起点重跑**；拿到 resume 值；已完成节点不重复执行 | SAME |
| D-08 | `interrupt_before` 挂起 → 恢复 | 挂起快照（`interrupts=()`）可恢复；完成快照只写一次 | SAME |
| D-09 | `Send` fan-out 挂起 | 多任务 `task_id` 各自唯一；pending writes 去重 / 排序与上游同款 | SAME |
| D-10 | 多源屏障暂停 → 恢复 | 目标不重复触发；`seen` 保留 | SAME |
| D-11 | 真异常 + 中断同现 | 抛真异常；pending writes 含中断元组 | SAME（上游留痕） |
| D-12 | 非法 checkpointer 编译 | 上游 `TypeError`；freegraph `TypeError` | SAME（B7F2 X-4 消解） |
| D-13 | `checkpointer=True` / `False` | 编译接受、记录；运行期不落盘；不抛 `AttributeError` | DIFF（X-06 · v1 无子图继承） |
| D-14 | 缺失 `thread_id` + checkpointer | 上游明确失败（实测 1.2.11 抛 `ValueError`）；freegraph 正常执行且不落盘 | DIFF（X-03） |
| D-15 | 非空 `context` | 上游可能写入 config；freegraph 快照中 `context is None` | DIFF（X-04） |

### 偏离登记 *(仅限三类 · 其余一律照抄)*

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| **X-01** | 自研区（内存实现细节） | P-10：checkpoint id 用每线程单调计数器，非上游 `uuid6` | 标准库无 `uuid6`；`f"{n:032d}"` 字典序 == 数值序，满足 `list` / `before`；换 B15F1 时 id 由 SQLite 后端自定 | 本 feature · B15F1 知情 |
| **X-02** | 自研区（版本命名空间） | P-09：`get_next_version` 返回 `int`，非上游 `InMemorySaver` 的字符串 | B7F1 的调度版本是 `int`；双命名空间会让「触发判定所用版本」与「持久化版本」漂移 ⇒ **统一为 int** | 本 feature · B15F1 知情 |
| **X-03** | 更明确的失败信号 / 更宽容的落盘 | P-18：缺失 `thread_id` 时运行期跳过落盘、直接调用 saver 抛 `ValueError`（上游明确失败 · 实测 `ValueError`） | SC-005 要求「注入 checkpointer 不改变执行结果」；无 `thread_id` 时无法定义会话，静默共享会话更危险 | 本 feature |
| **X-04** | 破已冻结契约面（B8F3 的 D-1 / D-3） | P-19：`context` **不**持久化（上游 config 可携带） | B8F3 已拍板 `context` 是运行期上下文、不是持久状态；B14F1 MUST NOT 为它预留字段 | **B8F3**（上游已冻结）· 本 feature **只执行** |
| **X-05** | 自研区（内存实现细节） | P-20：用 `copy.deepcopy` 而非 msgpack serde | 零第三方依赖；内存 saver 无需跨进程序列化；B15F1 的 SQLite 后端再定义序列化（JSON / 文本） | 本 feature · B15F1 知情 |
| **X-06** | 自研区（v1 能力边界） | P-21 的 `True` / `False`：上游有子图继承语义，freegraph v1 无子图（C26 属 v2）⇒ 编译接受、运行期视为无 saver | 保持 B7F2 的「接受 + 记录」不破；避免运行期 `AttributeError`；不新增子图能力 | **B7F2**（记录面不变）· C26（v2）—— ⚠️ **2026-12-14 B7F2 增量注记（拆分而不删）**：「运行期视为无 saver」的 **`True` 半已翻转**为上游逐字口径（`langgraph/pregel/main.py:2579-2586` · E-56）：根图 `True` ⇒ 运行期 `RuntimeError("checkpointer=True cannot be used for root graphs.")`（文案逐字）；**`False` 半不变**（无 saver）；编译接受 + 记录面**不变**（bool 放行）；上游 `True`+config 覆盖的**子图设置路径** `KeyError('checkpoint_ns')`（E-56b · `main.py:2807-2809`）不复制（owner B27F1 · C26 旧口径已按 COMPAT v1 清单重读）；本 feature 旧测试断言已同批拆分修复（`test_b14f1_step_snapshots.py` · 判据不弱于原判据）；判据 = `specs/b7f2-compile/contracts/compile-contract.md` §11.1 + B7F2 注入差分 D-01…D-05 |
| **X-07** | 更明确的失败信号 | P-06 / 裁定 6：`put_writes` 指定的 `checkpoint_id` 在本线程不存在 ⇒ `ValueError`（上游不校验、直接写入悬挂桶） | 与 X-03 同源：显式失败优于静默悬挂；缺 `checkpoint_id` 的 `KeyError` 仍逐字上游 | 本 feature · B15F1 知情 |
| **X-08** | 自研区（零依赖约束） | P-15：编译期接受任何满足 L1 `Checkpointer` 的鸭子类型对象（上游要求 `BaseCheckpointSaver` 子类） | 结构化的「零依赖」要求 preclude import 上游基类；协议是唯一可行的等价判定 | 本 feature · B7F2 知情 |

> **失败信号 STRICTER 清单（原则 XI 允许 · 均如实标注）**：
> ① `delete_thread(non-str)` ⇒ `TypeError`（上游无类型校验）；
> ② `get_next_version` 非 `int` / `bool` ⇒ `TypeError`（上游 base 对 `str` 抛 `NotImplementedError`）；
> ③ `put_writes` 指定 id 不存在 ⇒ `ValueError`（上游静默写入悬挂桶 · 见 X-07）。
> 三者均属**失败信号**而非成功路径行为面，**不**放宽任何既有判据。

### 破冻结面的回溯修订清单 *(若有)*

| 冻结面 | 回溯修订位置 | 冻结断言处置 | 追认 |
|---|---|---|---|
| **B7F2 的 X-4 / 差分 D-77**（编译期**不**校验 checkpointer） | `specs/b7f2-compile/spec.md` 的 X-4 消解条件 · `tests/differential/` 的 D-77 期望 | **拆分而不删**：D-77 的「上游抛 `TypeError`」保留；freegraph 列由「接受」改为「抛 `TypeError`」 | 本 feature 落地即消解（B7F2 的 D-4 已指名） |
| **B7F2 的测试期望**（`compile(checkpointer=object())` 不抛） | B7F2 的 `tests/` / 差分探针 | **拆分而不删**：保留「历史行为」注记；新增「B14F1 起抛 `TypeError`」断言 | 同上 |
| **B10F1 的 V-1**（恢复侧人工验证不可达成） | `harness/verification/B14F1/manual-verification.md` | **补齐实测输出**（中断 → `Command(resume=…)` → 跑完）；旧记录不作废，追加「恢复侧实测」段 | 本 feature 的人工验证记录 |
| **B8F2 的 D-2**（`checkpoints` 恒空） | `specs/b8f2-stream-modes/spec.md` 的下游承接状态 | **拆分而不删**：保留「v1 恒空」历史；新增「数据源已由 B14F1 提供；消费端接线待 B15F1」 | 本 feature 登记 · B15F1 承接 |
| **`harness/demo/README.md` 的待锁定清单** | 「`MemorySaver` 的模块路径 → B14F1 未定」一行 | **移除该条**；在验收脚本清单补「已锁定：`freegraph.persistence.MemorySaver`」 | 本 feature 交付物 |
| **`harness/demo/graph_core.py` 的软断言** | `case_interrupt_resume` 的 `soft(...)` | **改为 `check(...)`** + 挂真实 `MemorySaver`；「从节点起点重跑并拿到 resume 值」失败即 FAIL | 本 feature 交付物 |

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**：系统 MUST 提供 `freegraph.persistence.MemorySaver`，并**结构化满足** L1 的 `Checkpointer` 协议
  **全部八个**方法（`get_tuple` / `list` / `put` / `put_writes` / `delete_thread` /
  `delete_for_runs` / `copy_thread` / `get_next_version`）；`InMemorySaver` MUST 是同一对象的别名。
  > ⚠️ **【历史 · 已被增量取代 · 拆分而不删】**：方法集自 B2F1 增量（2026-12-04）起为
  > **全部十三**方法（增 `config_specs` / `get` / `prune` / `get_delta_channel_history` /
  > `with_allowlist`）⇒ 现行口径见 **FR-101**（十三方法 + **无 stub**）。
- **FR-002**：运行期 MUST 在**每个 super-step 结束时**写入状态快照（初始快照 + 每个**实际执行过**的轮一个；
  收敛空轮不写）；挂起轮的挂起写**计入**该轮，MUST NOT 与每轮快照重复（裁定 5）。
- **FR-003**：系统 MUST 把**单个任务的写入**（pending writes）与快照**分层**持久化；
  `put_writes` 的写入 MUST NOT 自动合并进快照的 `values`。
- **FR-004**：系统 MUST 按 `thread_id` 隔离快照与写入；不同 `thread_id` 的数据 MUST 互不可见。
- **FR-005**：系统 MUST 维护 checkpoint **顺位 id**（每线程单调递增 · 可排序）；
  `get_next_version` MUST 单调递增（`int+1` · **2026-11-22 用户确认选项 A**）；
  MUST NOT 改写调度器写入的 `channel_versions` / `node_versions` / `versions_seen`（裁定 4）。
- **FR-006**：系统 MUST 支持 `delete_thread(thread_id)`：删除该会话的**全部**快照与写入，幂等，
  不影响其它线程。
- **FR-007**：checkpointer MUST 可通过 `compile(checkpointer=...)` 注入（B7F2 已支持该关键字）；
  未注入（`None`）或注入 `True` / `False` 时，**单次执行**的结果 MUST 与注入真实 saver 时
  **语义一致**（不落盘）；**不含**显式恢复路径（`Command(resume=...)` 仍要求真实 saver，见 FR-028）。
- **FR-008**：系统 MUST NOT import `langchain` / `langchain-core` / `langgraph*` / `langsmith` / 任何第三方包；
  MUST NOT 读环境变量；MUST NOT 有任何出站；`src/freegraph/persistence/**` MUST 只 import **L1 + 标准库**。
- **FR-009**：`MemorySaver` 的模块路径 MUST 锁定为 `freegraph.persistence.MemorySaver`
  （实现文件 `src/freegraph/persistence/memory.py`；`InMemorySaver` 同对象别名）。
- **FR-010**：`compile()` MUST 在编译期校验 `checkpointer`：`None` / `True` / `False` /
  满足 `Checkpointer` 协议的对象 ⇒ 接受；其它 ⇒ `TypeError`（消息点名期望类型）；
  MUST NOT 改变 `CompiledGraph.checkpointer` 的记录方式。
- **FR-011**：`get_tuple(config)` MUST 返回 `CheckpointTuple`（或 `None`），且 MUST 暴露
  `.snapshot`（L1 `StateSnapshot`）· `.pending_writes`（`(task_id, channel, value)` 三元组序列）·
  `.scheduler`（纯数据字典）**三个具名属性**，**恰好三个公开字段**
  （**2026-11-22 用户确认选项 A** · 不加上游别名 / 第二套结构）。
- **FR-012**：`.snapshot` MUST 是 L1 的 `StateSnapshot`，**8 字段全部可读**：
  `values` / `next` / `config` / `metadata` / `created_at` / `parent_config` / `tasks` / `interrupts`；
  `next` / `tasks` / `interrupts` MUST 是 `tuple`；`metadata` MUST 是 `Mapping`；`parent_config` 首条为 `None`。
- **FR-013**：写侧关键字 MUST 逐字为 `put(config, values=..., metadata=...)` 与
  `put_writes(config, writes=..., task_id=..., task_path=...)`；`put` MUST 返回带新 `checkpoint_id` 的
  `RunConfig`；`put_writes` 的目标 MUST 由 `config.configurable["checkpoint_id"]` 指定
  （缺 key ⇒ `KeyError`；指定 id 不存在 ⇒ `ValueError` · X-07），**MUST NOT** 隐式取最新。
- **FR-014**：保留通道名 MUST 逐字为 `__interrupt__`（中断留痕）与 `__resume__`（恢复值）；
  `__error__` / `__scheduled__` MUST 作为上游同款保留名被接受（不解释）。
- **FR-015**：`MemorySaver` MUST 支持按 `config.configurable["checkpoint_id"]` 取指定快照；
  未给 id ⇒ 取最新；id 不存在 ⇒ `None`。
- **FR-016**：`list(config=None, *, filter=None, before=None, limit=None)` MUST 支持：
  `config=None` 全线程；`filter` 按 metadata 顶层 key；`before` 排除 `id >= before_id`；
  `limit <= 0` ⇒ 空；返回**迭代器**，最新在前。
- **FR-017**：系统 MUST 对存入 / 取出的 `values` / `metadata` / `pending_writes` / `scheduler`
  做**防御性深拷贝**；可变容器 MUST NOT 在存储与调用方之间共享。
- **FR-018**：运行期在生效 `thread_id` 为 `None` / 空串时 MUST 跳过全部 saver 调用
  （不 `get_tuple` / 不 `put` / 不 `put_writes`），执行结果与未注入 checkpointer 一致；
  **运行期归一化只判 `None` / `True` / `False` / `thread_id`，MUST NOT 在运行期判
  `isinstance(..., Checkpointer)`**（协议校验只在编译期 · FR-010）；
  直接向 `MemorySaver` 的 `get_tuple` / `put` / `put_writes` / `list(config)` 传入
  缺失 / 空 `thread_id` 的 config ⇒ `ValueError`（`list(None)` 仍合法；
  `put_writes` 缺 `checkpoint_id` ⇒ `KeyError`；**2026-11-22 用户确认选项 A**）。
- **FR-019**：系统 MUST 原样存取静态挂起现场（`interrupts=()` 合法 · `suspension_kind` ·
  `static_ack` · `next` 可为空）与调度账本的全部既有键（含屏障 `seen` 与 fan-out 载荷）；
  MUST NOT 为静态挂起额外要求动态中断载荷；**挂起快照的 `tasks` MUST 为 `()`**
  （与 B10F1 的冻结挂起写一致；仅「每轮执行完成」的 `put` 填本轮 `PregelTask`）；
  快照计数 MUST 按裁定 5 的「初始惰性写 + 挂起写计入该轮 + 不重复」策略
  （**2026-11-22 用户确认选项 A**）。⚠️ **自 B15F1 起**：存储的 `tasks` 仅作历史 / 流数据源；
  `get_state` / `get_state_history` / `stream(checkpoints)` 的 `tasks` MUST 由读取层按上游
  next-tasks 重建（见裁定 5 后注记；R-13 / B15F1 回溯修订）。
- **FR-020**：系统 MUST 接受标准任务 `task_id` = 节点名、fan-out `task_id` = `f"{节点名}:{TaskId}"`；
  MUST 接受同一轮同一节点有多个任务；MUST NOT 为 fan-out 另立持久化载体。
- **FR-021**：同一轮「真异常 + 中断同现」时，系统 MUST 先把该轮每个中断元组经
  `put_writes(round_start_config, writes=[("__interrupt__", (payload,))], task_id=..., task_path=...)`
  写入**该轮起点所用的** checkpoint（`round_start_config.configurable["checkpoint_id"]`
  = 该轮起点 id；失败轮**不新建快照**；附着在上一轮或初始快照上），再**原样**抛出真异常；
  MUST NOT 改变异常类型 / 消息 / identity；MUST NOT **为中断留痕**新增附注或调度状态字段
  （B12F1 既有的其余并发失败 `attach_failure_notes` MUST 保留）。
- **FR-022**：挂接 checkpointer 后，运行期 MUST 通过 `start_node_span(..., checkpoint_id=...)` 的
  **既有参数**把当前 checkpoint id 填入节点 span；模型 / 工具 span 继续继承；
  `Span` 的 11 字段 MUST NOT 改动；未挂 checkpointer ⇒ `checkpoint_id is None`。
- **FR-023**：`MemorySaver` MUST 提供「每创建一个 checkpoint 一条事件」的**数据源**：
  可选 `on_checkpoint(snapshot)`（每次成功 `put` 恰一次）+ `list()` 历史枚举；两者载荷 MUST 与
  `get_tuple().snapshot` **同形**。`stream(checkpoints)` 的消费端接线归 B8F2 / B15F1；
  本 feature MUST NOT 伪造 stream 事件。**（2026-11-22 澄清轮 · 用户确认选项 A）**
- **FR-024**：`MemorySaver` MUST NOT 读取 / 保存 / 还原 / 透出 `RunConfig.context`；
  `snapshot.config.context` MUST 为 `None`；MUST NOT 把 `context` 塞进 `configurable` 或 `metadata`。
- **FR-025**：本 feature MUST NOT 改动 L1 的 `Checkpointer` / `StateSnapshot` / `RunConfig` / `Span` /
  `Interrupt` / `PregelTask` 的符号面与字段；MUST NOT 新增 L1 异常类型。
- **FR-026**：`harness/verification/B14F1/manual-verification.md` MUST
  包含**恢复侧真跑一轮**的实测输出（真实 `MemorySaver`：`interrupt` → `Command(resume=…)` → 跑完），
  并含「环境 / 步骤 / 实际输出 / 结论 / 遗留问题」五段。
- **FR-027**：`harness/demo/README.md` MUST 移除「`MemorySaver` 的模块路径」待锁定条目；
  `harness/demo/graph_core.py` 的 `case_interrupt_resume` MUST 挂真实 `MemorySaver`
  并把对应 `soft(...)` 改为 `check(...)`（失败即 FAIL）。
- **FR-028**：未挂 checkpointer 时，`Command(resume=...)` MUST 继续抛
  `InterruptError(reason="checkpointer_required")`；本 feature MUST NOT 提供「不挂 checkpointer 也能恢复」
  的内存态旁路。
- **FR-029**：`delete_for_runs` / `copy_thread` MUST 作为方法存在（协议结构面）；
  v1 MUST 抛 `NotImplementedError`（上游内存 saver 同款）。
  > ⚠️ **【历史 · 已被增量裁定 14 取代 · 拆分而不删】**（增量 Q1 = A）：两方法改为**自研真实现**
  > ⇒ 现行口径见 **FR-104**（`delete_for_runs`）/ **FR-105**（`copy_thread`）· SC-102 / SC-103。
- **FR-030**：`MemorySaver` 的可变状态 MUST 由**每实例一把锁**保护；并发 `put` / `get_tuple` / `list` /
  `delete_thread` MUST NOT 串扰；`on_checkpoint` 回调 MUST 在锁外调用且其异常 MUST NOT 影响落盘。
- **FR-031**：一次 `put` MUST 原子提交（要么完整写入快照 + 父链 + 内部状态，要么完全不变）；
  深拷贝失败 ⇒ 原异常传播，存储 MUST NOT 留下半成品。
- **FR-032**：`MemorySaver` MUST NOT 做 I/O、MUST NOT 打开文件 / 网络 / 读环境变量；
  `created_at` MUST 用标准库 UTC 时钟生成。
- **FR-033**：系统 MUST 在 `tests/differential/` 落本 spec 的 D-01…D-15（上游缺席 ⇒ skip）；
  差分探针 MUST 覆盖快照数、pending writes 去重、thread 隔离、恢复、静态挂起、fan-out、屏障、
  真异常 + 中断、编译期校验、`context` 不持久化。
- **FR-034**：本 feature MUST NOT 改变图执行的语义：注入 / 不注入 checkpointer 的
  **单次执行**（节点执行序列、最终状态、错误信号）MUST 一致（`None` / `True` / `False` /
  无 `thread_id` 均跳过落盘，见 FR-007 / FR-018）；**不含**显式恢复路径（恢复要求真实 saver · FR-028）。
- **FR-035**：证据门禁：本 spec 的每条上游行为断言 MUST 带 **`langgraph` 1.2.11 + `路径:行号`**；
  换版本 MUST 重新核实全部锚点。

### Key Entities *(include if feature involves data)*

- **`Checkpointer`（协议）**：快照 + 历史持久化接口，**8 方法**；L1 已冻结（C19）。
  ⚠️ **【历史 · 已被增量取代】**：现为 **13 方法**（B2F1 增量 2026-12-04 冻结）；
  返回类型的 `Any` 占位按 **FR-117** 收紧为具体形状。
- **`_DeltaSnapshot`**（增量新增 · FR-113）：**单字段冻结数据类**（`value`）· 住 **L1**
  `freegraph.contracts` · **纯数据**（可 JSON 序列化）· **下划线前缀** ⇒ **不进任何 `__all__`**；
  DeltaChannel 的快照 blob 载体（上游同位物住 `checkpoint/serde/types.py`）。
- **`DeltaChannelHistory`**（增量新增 · FR-108）：`get_delta_channel_history` 的每通道返回条目
  —— `{writes: [...], seed?: ...}`（`writes` 旧→新 · `seed` 仅命中时出现）· 上游 **Beta**（DR-7）。
- **`MemorySaver`**：本 feature 的内存实现；按 `thread_id` 分区的快照 + pending writes 双层存储；
  开发 / 调试定位。
- **`CheckpointTuple`**：读侧载体，三个字段 `snapshot` / `pending_writes` / `scheduler`。
- **`StateSnapshot`**：L1 的 8 字段快照（`values` / `next` / `config` / `metadata` /
  `created_at` / `parent_config` / `tasks` / `interrupts`）。
- **待写入（pending writes）**：`(task_id, channel, value)` 三元组序列；与快照分层。
- **调度账本**：`metadata["scheduler"]` 的纯数据字典（`versions_seen` / `channel_versions` /
  `node_versions` / `dynamic_edges` / `fanout` / `suspension_kind` / `static_ack`）。
- **checkpoint 顺位 id**：每线程单调递增的 32 位零填充十进制字符串；`span.checkpoint_id` 的来源。
- **`RunConfig.thread_id`**：会话标识（C22）；缺省时运行期跳过落盘。

### 需求 ↔ 成功标准追溯表

| FR | SC | 判据 |
|---|---|---|
| FR-001 | SC-006 | 八方法存在 + `isinstance(..., Checkpointer)` |
| FR-002 | SC-001 / SC-005 | 快照计数 + 执行结果不变 |
| FR-003 | SC-002 | pending writes 分层取回 |
| FR-004 | SC-003 | 两 thread 互不可见 |
| FR-005 | SC-004 | 单调递增 + 调度版本不被改写 |
| FR-006 | SC-011 | 删除后零残留 |
| FR-007 | SC-005 / SC-014 | 注入前后一致；无 saver 不落盘 |
| FR-008 | SC-024 | 依赖 / 环境 / 出站门禁 |
| FR-009 | SC-012 | 模块路径可 import |
| FR-010 | SC-013 | 编译期 `TypeError` |
| FR-011 | SC-007 | 三属性齐全 |
| FR-012 | SC-008 | 8 字段 / 父链 |
| FR-013 | SC-002 / SC-008 | 关键字逐字 + `put` 返回 config |
| FR-014 | SC-009 | 保留通道名逐字 |
| FR-015 | SC-010 | 指定 id 取回 |
| FR-016 | SC-010 | 过滤 / 排序 / 上限 |
| FR-017 | SC-003 / SC-008 | 防御性拷贝 |
| FR-018 | SC-005 / SC-014 | 无 thread_id 跳过 |
| FR-019 | SC-015 / SC-017 | 静态挂起 / 屏障 |
| FR-020 | SC-016 | fan-out task_id |
| FR-021 | SC-018 | 真异常 + 中断留痕 |
| FR-022 | SC-019 | span checkpoint_id |
| FR-023 | SC-020 | 事件数据源 |
| FR-024 | SC-021 | context 不持久化 |
| FR-025 | SC-024 | L1 符号面零改动 |
| FR-026 | SC-022 | 人工验证记录 |
| FR-027 | SC-023 | demo 脚本硬断言 |
| FR-028 | SC-014 | 未挂 saver 的恢复失败信号 |
| FR-029 | SC-006 | 两方法存在且 v1 `NotImplementedError` |
| FR-030 | SC-003 | 并发隔离 |
| FR-031 | SC-002 | 原子提交 / 无半成品 |
| FR-032 | SC-024 | 零 I/O / 零环境变量 |
| FR-033 | SC-025 | 差分覆盖 |
| FR-034 | SC-005 | 执行语义不变 |
| FR-035 | SC-025 | 上游锚点齐全 |

#### 增量追溯表（2026-12-07 · FR-101…FR-120 ⇄ SC-101…SC-112）

| FR | SC | 判据 |
|---|---|---|
| FR-101 | SC-101 | 十三方法齐全 + `NotImplementedError` 次数 == 0 |
| FR-102 | SC-101 | `get` 未命中 ⇒ `None`（不抛）；命中 ⇒ `StateSnapshot` 8 字段 |
| FR-103 | SC-101 | `config_specs` == `[]`（property 不抛） |
| FR-104 | SC-102 | `delete_for_runs` 按 `metadata["run_id"]` 删除 + 幂等 |
| FR-105 | SC-103 | `copy_thread` **完整父链** + 幂等 |
| FR-106 | SC-104 | `prune` 两策略 + 非法值 `ValueError` + 原子 |
| FR-107 | SC-104 | `DeltaChannel` 线程**跳过**（静默丢失 == 0）+ 键缺席 ⇒ 整体跳过 |
| FR-108 | SC-105 | `{writes, seed?}` 契约 + 旧→新 + `seed` 键缺省而非 `None` |
| FR-109 | SC-106 | 空清单 ⇒ `self`；非空 ⇒ 浅克隆（共享容器） |
| FR-110 | SC-107 | `finished` 载荷**往返相等** 100% + 解释分支数 == 0 |
| FR-111 | SC-108 | `channel_versions` 逐 key 相等 + 第二套版本口径 == 0 |
| FR-112 | SC-108 | `finished` 公开符号新增数 == 0 |
| FR-113 | SC-109 | `_DeltaSnapshot` 单字段 + 不进 `__all__` + 可 JSON |
| FR-114 | SC-109 | 回放原语纯数据（L2 import 数 == 0） |
| FR-115 | SC-109 | 写侧时机 / 通道识别**指名 v1 owner**（不留 v2） |
| FR-116 | SC-111 | Beta 锚点重核实机制登记 + 载荷形状未裁剪 |
| FR-117 | SC-110 | `Any` 占位 == 0 + `TYPE_CHECKING` 守卫生效 |
| FR-118 | SC-110 / SC-112 | 构造签名 / `__all__` 差异 == 0 |
| FR-119 | SC-111 | 双层对跑 + **假 SAME == 0** + 缺席 skip |
| FR-120 | SC-112 | 零依赖红线 + G25 判绿 + `SqliteSaver` 零改动 |

### Out of Scope

- **不实现** `SqliteSaver` / 持久化文件后端 / `get_state` / `get_state_history`（归 B15F1）。
- **不实现** `update_state` / 时间旅行回放 / fork 分支（归 B16F1）。
- **不实现** `Store` / `MemoryStore`（B17 已砍 · 2026-11-05；C20 契约仍冻结、实现后补 v2）。
- **不实现** Postgres / 跨进程 / 跨机共享 thread（v2）。
- **不实现** `stream(checkpoints)` 的消费端接线（归 B8F2 / B15F1；本 feature 只交付数据源）。⏳ **B15F1 已交付（计划交付消费端；实现前仍为空）**。
- **不实现** async saver 方法（`aget` / `aput` / …；freegraph v1 无 async）。
  ⚠️ **【历史 · 措辞已订正】**：freegraph **v1 有 async**（**B30F1** · 串行步 29 · COMPAT :175）；
  **本 feature（含 2026-12-07 增量）仍零 async 实现** ⇒ 「不实现」的**归属**由「v1 无 async」
  改为「**归 B30F1**」（I-4）。
- **不实现** `delete_for_runs` / `copy_thread` 的语义（v1 只保留方法面）。
  ⚠️ **【历史 · 已被增量裁定 14 取代 · 拆分而不删】**：两方法的语义**已交付**
  （FR-104 / FR-105 · 自研真实现 · X-09）；`prune` 语义一并交付（FR-106 / FR-107）。
- **不实现** 子图的 checkpointer 继承（`True` / `False` 的子图语义 · C26 属 v2）。
- **不实现** 运行时序列化 / 反序列化格式（B15F1 的 SQLite 后端负责）。
- **不改变** 图执行语义、`freegraph.graph` 门面符号面、L1 契约面、`Span` 11 字段。

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**：**完成运行**的快照数 == **实际执行的 super-step 轮数 + 1**（初始快照）；
  收敛空轮产生 **0** 条快照；动态中断挂起时，快照数 == 含挂起轮的已执行轮数 + 1。
- **SC-002**：`put_writes` 写入的三元组经 `get_tuple().pending_writes` 取回后**逐项相等**
  （内容一致）；**去重 / 排序逐字上游**（普通通道跨调用同 `(task_id, idx)` 首次；
  保留通道最后生效（同调用内也覆盖）；顺序 = `(task_path, task_id, idx)` 升序）；
  快照 `values` 不因写入而改变；一次 `put` 失败时存储变化 == **0**。
- **SC-003**：`thread-1` 与 `thread-2` 的快照 / pending writes **互不可见**（交叉读取命中数 == 0）；
  `delete_thread` 后残留 == 0，另一线程数据逐项不变；并发读写串扰次数 == 0。
- **SC-004**：checkpoint id **严格单调递增**（每线程）；`get_next_version(None) == 1`、
  `get_next_version(k) == k + 1`；运行后 `.scheduler["channel_versions"]` 与调度器版本
  **逐 key 相等**（被改写的 key 数 == 0）。
- **SC-005**：对同一张图与**可深拷贝**的载荷，注入 / 不注入 checkpointer 的
  **单次执行**（节点执行序列、最终状态、错误信号）逐项相等（差异项 == 0）；无 `thread_id` 时
  注入 checkpointer 也**不改变**结果；**不含**显式恢复路径（恢复要求真实 saver）。
- **SC-006**：`isinstance(MemorySaver(), freegraph.contracts.Checkpointer) is True`；
  八个方法均可调用 / 可断言存在；`delete_for_runs` / `copy_thread` 在 v1 抛 `NotImplementedError`。
  > ⚠️ **【历史 · 已被增量取代 · 拆分而不删】**：现为**十三个**方法且 `raise NotImplementedError`
  > 出现次数 == **0**（**SC-101**）⇒ 本条的后半句 **MUST NOT** 再作现行判据。
- **SC-007**：`get_tuple(config)` 的返回值具名属性 `.snapshot` / `.pending_writes` / `.scheduler`
  三项全部存在；`.snapshot` 是 `StateSnapshot` 实例。
- **SC-008**：`.snapshot` 的 **8 字段**全部可读且类型正确；`parent_config` 链首条为 `None`、
  后续逐条指向前一快照；`next` / `tasks` / `interrupts` 是元组。
- **SC-009**：`__interrupt__` / `__resume__` 的字面量在写入与读回路径中**逐字一致**；
  `__error__` / `__scheduled__` 被接受且不被解释；保留通道在同一次调用内重复写入时
  **最后一次生效**（上游 `WRITES_IDX_MAP` 同款）。
- **SC-010**：`list` 的 `filter` / `before` / `limit` 组合结果与预期集合**逐项相等**；
  最新在前；`limit<=0` ⇒ 空；指定 `checkpoint_id` 的 `get_tuple` 命中率 == 100%（存在时）。
- **SC-011**：`delete_thread` 后 `get_tuple == None`、`list == []`、`put_writes` 无残留；
  重复删除抛异常次数 == 0。
- **SC-012**：`from freegraph.persistence import MemorySaver, InMemorySaver` 成功；
  `InMemorySaver is MemorySaver`；`freegraph.persistence` 对 L2 / L3 / L5 的 import 数 == 0。
- **SC-013**：`compile(checkpointer=<非法>)` 抛 `TypeError` 的比率 == 100%；
  `None` / `True` / `False` / `MemorySaver()` 被接受的比率 == 100%；`CompiledGraph.checkpointer`
  的记录值与传入值逐项相等（**记录方式未改**）。
- **SC-014**：未挂 checkpointer（`None` / `True` / `False`）或 `thread_id` 缺失时，
  saver 调用次数（`get_tuple` / `put` / `put_writes`）== 0；`Command(resume=...)` 在
  未挂 checkpointer 时抛 `InterruptError(reason="checkpointer_required")` 的比率 == 100%。
- **SC-015**：静态挂起（`interrupt_before` / `interrupt_after`）的 `suspension_kind` / `static_ack` /
  `fanout` / `next` 原样往返（差异项 == 0）；`interrupts=()` 的静态挂起可恢复；
  完成快照只写 **1** 次，与每轮快照重复次数 == 0。
- **SC-016**：`Send` fan-out 的每个任务在 pending writes 中有**唯一** `task_id`
  （形如 `f"{node}:{id}"`）；同一节点多任务互相覆盖次数 == 0；普通任务 `task_id` == 节点名。
- **SC-017**：多源屏障在暂停 → 恢复后，`seen` 保留；目标节点**重复触发次数 == 0**。
- **SC-018**：真异常 + 中断同现时，pending writes 含该轮中断元组（命中率 == 100%）；
  抛出的异常对象 **identity / 类型 / 消息**与未挂 saver 时逐项相等（改动次数 == 0）；
  异常上**新增附注数 == 0**，调度状态中**新增留痕字段数 == 0**。
- **SC-019**：挂 checkpointer + tracer 时，节点 span 的 `checkpoint_id` **非空**且等于该轮起点
  快照的 id（相等率 == 100%）；子 span 与节点 span 的 `checkpoint_id` 一致率 == 100%；
  未挂 checkpointer 时 `checkpoint_id is None` 的比率 == 100%；`Span` 字段数 == **11**（未变）。
- **SC-020**：`on_checkpoint` 回调次数 == 成功 `put` 次数；每次载荷与 `get_tuple().snapshot`
  同形（8 字段逐项一致）；回调抛错后 `put` 仍成功且已提交快照不回滚（回滚次数 == 0）；
  `stream(checkpoints)` 的伪造事件数 == 0。
- **SC-021**：`context` 在 `snapshot.config` / `metadata` / `.scheduler` / pending writes 中
  出现次数 == 0；`snapshot.config.context is None` 的比率 == 100%；恢复时从快照还原 `context`
  的次数 == 0。
- **SC-022**：`harness/verification/B14F1/manual-verification.md`
  存在；含**恢复侧真跑一轮**的非空实测输出；五段（环境 / 步骤 / 实际输出 / 结论 / 遗留问题）齐全
  （文档守卫断言）。
- **SC-023**：`harness/demo/README.md` 的待锁定清单中「`MemorySaver` 的模块路径」条目数 == 0；
  `graph_core.py` 的 `case_interrupt_resume` 中对应 `soft(` 调用数 == 0、`check(` 覆盖该断言；
  `python harness/demo/graph_core.py` 退出码 == **0**。
- **SC-024**：依赖树新增第三方包数 == 0；环境变量读取点 == 0；出站调用点 == 0；
  G25 对 `src/freegraph/persistence/**` 判绿；L1 符号面差异 == 0；新增门禁编号数 == 0。
- **SC-025**：差分场景 D-01…D-15 全部落 `tests/differential/`；上游缺席时 **skip**（不是 fail）；
  上游在场时通过率 == 100%；本 spec 的每条上游断言带版本 + `路径:行号`（缺失数 == 0）。

### 验收判据（立项书 §5.2 B14F1 小目标 · 逐条可判定）

> 小目标原文：**快照 + pending writes 双层持久化**

| # | 判据 | 判定方式 | 本 spec 的承载 |
|---|---|---|---|
| **A1** | 快照持久化 | 快照数量 == 轮数 + 1；`values` 内容可校验 | **SC-001 / SC-008** · FR-002 / FR-012 |
| **A2** | pending writes 持久化 | 写入后可取回（内容一致） | **SC-002** · FR-003 / FR-013 |
| **A3** | 按 thread 隔离 | 两 thread 互不可见 | **SC-003** · FR-004 / FR-018 |
| **A4** | `MemorySaver` 满足 `Checkpointer` 协议 | 结构化子类型检查 | **SC-006** · FR-001 / FR-029 |

---

## Assumptions

- **上游取证环境**：本机 `.venv` 已安装 `langgraph 1.2.11`；本 spec 的锚点均为 2026-11-22 实测核对；
  换版本 MUST 重新核实全部行号（宪法原则 VIII）。
- **spec 目录命名**：speckit 通用规则为 `NNN-<short-name>`；本仓库既有 feature 全部采用
  `<b<N>f<M>-<slug>`（宪法 v1.4.2 的目录约定）⇒ 本 feature 用
  `specs/b14f1-checkpointer-memory-saver`（**已偏离通用规则 · 已登记**）。
- **分支**：本仓库无 `.specify/extensions.yml` ⇒ 无 `before_specify` 钩子 ⇒ 不创建分支，在 `main` 上开发。
- **Python 基线**：3.11+；实现只用标准库（`copy` / `threading` / `datetime` / `collections.abc`）。
- **规模参考**：1,200 行（实现 560 / 测试 640）· 3 人日；若运行期接线与差分探针超预算，
  在 plan 的登记项中如实登记，**MUST NOT** 通过削减判据来压行数。
- **`MemorySaver` 的定位**：**开发 / 调试**；不保证跨进程 / 跨重启；生产 / 长期场景由 B15F1 承担
  （发起者 2026-11-05 拍板）。
- **`InMemorySaver` 别名**：为上游可读性保留，与 `MemorySaver` **同一对象**；不构成第二套实现。
- **无 async**：freegraph v1 无 async；`Checkpointer` 协议只声明同步方法（B2F1 已冻结）。
  ⚠️ **【历史 · 措辞已订正】**：freegraph **v1 有 async**（**B30F1** · 串行步 29）；
  本 feature **仍零 async 实现**（I-4）——「只声明同步方法」在**本 feature 的范围内**继续成立。
- **`delete_for_runs` / `copy_thread`**：v1 只保留方法面并抛 `NotImplementedError`（上游内存 saver 同款）；
  运行级删除 / 线程复制属 B15F1 / B16F1。
- **`context`**：B8F3 已接线；本 feature 明确**不**持久化、**不**从快照还原。
- **`stream(checkpoints)`**：B8F2 v1 忽略 `checkpointer`（⚠️ **B15F1 起 `checkpoints` 档 carve-out** · ✅ 已交付）；本 feature 只交付数据源，
  消费端接线属 B8F2 / B15F1（Out of Scope · 能力边界 · 非偏离）。✅ **B15F1 已交付**。
- **深拷贝**：状态载荷预期可被 `copy.deepcopy`；不可拷贝对象属用户侧异常，原异常传播。
- **无 `thread_id`**：运行期跳过落盘（X-03）；这是为 SC-005 服务的明确取舍，不是静默共享会话。
- **差分测试**：上游 `langgraph` 只在测试侧使用；生产依赖声明 MUST 保持 `dependencies = []`。
- **人工验证**：B10F1 的 V-1 由本 feature 补齐；记录 MUST 由执行者如实转录，禁止代签。

---

## 依据

- 立项书 §5.2（B14F1 行）、§5.3（C19 / C22 / C23）、§5.4（P2 `Checkpointer` 协议 + DF3 `StateSnapshot`）、
  §6.3（关键路径）、§9.1（门禁）。
- 源码参照（**langgraph 1.2.11**）：
  `langgraph/checkpoint/base/__init__.py`（`PendingWrite` / `Checkpoint` / `CheckpointTuple` /
  `BaseCheckpointSaver` / `get_next_version` / `WRITES_IDX_MAP`）·
  `langgraph/checkpoint/memory/__init__.py`（`InMemorySaver` / `get_tuple` / `list` / `put` /
  `put_writes` / `delete_thread` / `get_next_version` / `MemorySaver` 别名）·
  `langgraph/pregel/_checkpoint.py`（checkpoint id 生成）·
  `langgraph/pregel/_runner.py:588-591,687,690`（中断留痕 + 真异常优先）·
  `langgraph/pregel/_loop.py:631-636,1081`（`checkpoints` 事件 / `_put_checkpoint`）·
  `langgraph/pregel/debug.py:144-185`（`map_debug_checkpoint`）·
  `langgraph/types.py:109-118,684-701`（`ensure_valid_checkpointer` / `StateSnapshot`）·
  `langgraph/graph/state.py:1179,1234`（`compile` 的 checkpointer 关键字与校验）。
- 契约权威：`harness/reports/Q8-图运行时最小契约.md` §3.4（C19 / C17 / C22 / C23）。
- 跨 feature 接缝：`specs/b10f1-interrupt-resume/contracts/checkpoint-contract.md` §2…§6。
- 层与门禁：`specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md`（L4 = `persistence`）·
  `harness/prompts/guide.md` §2.3 / §3.5（L4 只依赖 L1）。
- 验收脚本约定：`harness/demo/README.md`（M3 待锁定形态清单 + 软断言清单）。

---

## 下游承接（本 feature → 下游 · 只接线 · 逐条最小改动）

| # | 承接方 | 里程碑 | 动作 | 本 spec 落点 |
|---|---|---|---|---|
| **D-01** | **B15F1** | **M3** | `SqliteSaver` MUST 复用本 feature 冻结的读侧载体（`.snapshot` / `.pending_writes` / `.scheduler`）、写侧关键字（`values` / `metadata` / `writes` / `task_id` / `task_path`）、**`put_writes` 目标由 `configurable["checkpoint_id"]` 指定（缺 key ⇒ `KeyError`）**、**pending writes 去重 / 排序（`WRITES_IDX_MAP` + `writes_sort_key`）**、checkpoint id 排序语义与 `context` 不持久化口径；`get_state` / `get_state_history` 的对外方法归 B15F1 | FR-011…FR-016 · FR-024 · 裁定 3 / 4 / 6 / 12 |
| **D-02** | **B15F1** | **M3** | `stream(checkpoints)` 的消费端接线由 B15F1 完成：消费本 feature 的 `on_checkpoint` / `list()` 数据源，事件与 `get_state()` 同形。✅ **B15F1 已交付**：有 saver + `thread_id` 时按本次运行产出；无 saver 仍空；只在 `checkpoints` mode 写 | FR-023 · 裁定 11 · Out of Scope（能力边界） |
| **D-03** | **B16F1** | **M3** | `update_state` / 时间旅行 MUST 以本 feature 的 checkpoint 顺位 id 与父链为定位依据；MUST NOT 另造 id 空间 | FR-005 · FR-012 · 裁定 4 / 5 |
| **D-04** | **B18F1** | **M3** | 节点 span 的 `checkpoint_id` 由本 feature 的运行期接缝填值；B18F1 MUST NOT 重新实现子 span 继承 | FR-022 · 裁定 11 |
| **D-05** | **B8F2** | **M3** | `checkpoints` 档的数据源已由本 feature 交付；消费端接线状态需在 B8F2 的执行记录中更新（**不改 B8F2 的其余六档语义**；`checkpoints` 档 carve-out 由 B15F1 承接） | FR-023 · 裁定 11 · Out of Scope（能力边界） |
| **D-06** | **B21F1** | **M3** | OTLP 导出 MAY 复用 `span.checkpoint_id` 与 checkpoint 事件；MUST NOT 要求本 feature 增删 `Span` 字段 | FR-022 / FR-023 |
| **D-07** | **B24F1 / B25F1** | **M4** | API 兼容矩阵 MUST 增加 `freegraph.persistence.MemorySaver` / `InMemorySaver` / `CheckpointTuple` 三行；`manual-verification.md` MUST 纳入发布前人工验收 | FR-009 / FR-026 |
| **D-08** | **B15F1 / B16F1** | **M3** | 本 feature 的 `delete_for_runs` / `copy_thread` 的 `NotImplementedError` 边界 MUST 在后端实现时重新评估（若 B15F1 实现，则不得回改本 feature 的 `MemorySaver` 行为） | FR-029 · 裁定 6 |
| **D-10** | **B15F1** | **M3** | **Sqlite 侧同款十三法真实现**（增量 I-3）：`SqliteSaver` MUST 照本增量的裁定 14（六法实现来源分档）/ 裁定 15（`finished` 透明存取）/ 裁定 16（DeltaChannel ①②③）实现，并承接 **X-12** 的允许清单作用面；本增量对 `src/freegraph/persistence/sqlite.py` **零改动** | 增量裁定 14…16 · FR-101…FR-116 · SC-112 |
| **D-11** | **B28F1 / B27F1 / B30F1 / B16F1 / B7F3** | **M3/M4** | 增量余量的 v1 owner 接线（增量 I-2 / I-4 / I-5 / I-6 / I-9）：`finished` 语义消费（B28F1）· `checkpoint_ns` 载体（B27F1）· async 十法（B30F1）· `run_id` 填充与 `update_state(task_id=)` 行为（B16F1）· `consume()` 运行期消费（B7F3）⇒ 立项 / 补做时**核对承接**（⚠️ 2026-12-09 · B7F3 增量侧状态：`Runtime` 注入 + 键集收口**已交付**（裁定 17–21）；I-9 的 `consume()` **未被本增量消费** —— 生效条件 = B28F1 口径 · 见 I-9 行注记） | 裁定 18 · FR-112 / FR-115 |
| **D-09** | **B15F1** | **M3** | **`tasks` 权威语义移交**：自 B15F1 起，`CompiledGraph.get_state` / `get_state_history` / `stream(checkpoints)` 的 `StateSnapshot.tasks` MUST 由 B15F1 读取层按上游 **next-tasks** 语义重建（`snapshot.next` + `.scheduler["fanout"]` + pending `__interrupt__`）；本 feature 存储的「本轮完成态」`tasks` 保留为历史 / 流数据源，**MUST NOT** 作为这些 API 的权威来源；B8F2 的 `stream(tasks)` 仍为完成态 | 裁定 5 后注记 · FR-019 · FR-020 |

---

## 下游承接状态（上游 → 本 feature 的核对）

| 来源 | 编号 | 状态 |
|---|---|---|
| **B10F1** | D-1 / D-2 · X-5 消解 | ✅ **已接线**（本 spec FR-011…FR-014 / FR-021 / FR-026） |
| **B12F1** | D-5 / D-6 | ✅ **已接线**（FR-004 / FR-018 / FR-021） |
| **B11F1** | D-3 | ✅ **已接线**（FR-020） |
| **B13F1** | D-5 | ✅ **已接线**（FR-019） |
| **B7F4** | D-4 | ✅ **已接线**（FR-019） |
| **B7F2** | D-4 | ✅ **已接线**（FR-010） |
| **B8F2** | D-2 | ✅ **已接线**（FR-023 · 数据源）· ✅ **B15F1 已交付（消费端）** |
| **B8F3** | D-1 / D-3 | ✅ **已接线**（FR-024） |
| **B18F1** | D-4 | ✅ **已接线**（FR-022） |
| **B7F3** | D-4 | ✅ **已接线**（FR-007 / FR-028） |

---

## 2026-12-03 B1F1 载体对齐（承接登记）

> B1F1 的载体变更已完成；本 feature 的运行期语义**不变**。

`PregelTask` 现为 **`NamedTuple`**（`path` 必填）；当前 `persistence/_json.py` **不序列化** `Send`
（若将来落盘 `Send`，须处理 `TimeoutPolicy`）。

---

## B2F1 增量承接（2026-12-04 · 对着已冻结的签名实现）

> 规范性来源：`specs/b2f1-contracts-protocols/spec.md` 的 `## 2026-12-04 B2F1 v1.0
> 契约完整性（增量）`（FR-202 · 下游承接登记表）· `data-model.md` §2.2 增量表 ·
> research D-21 / D-22 / D-26。

- **协议已扩为十三方法**（`Checkpointer` += `config_specs`（**property** · 上游
  `langgraph/checkpoint/base/__init__.py:219`）/ `get(config)`（`:227`）/
  `prune(thread_ids, *, strategy="keep_latest")`（`:374`）/
  `get_delta_channel_history(*, config, channels)`（`:582`）/
  `with_allowlist(extra_allowlist)`（`:713`））。
  > ⚠️ **【行号已订正 · 2026-12-07 重测 · 拆分而不删】**（本增量 §0.1 / 回溯义务 **R-1**）：
  > 上述 `:219 / :227 / :374 / :582 / :713` 沿自 `COMPAT.md:279` 的「2026-12-04 实测订正」，
  > 经本轮复核**与实装 1.2.11 不符**。真值：`config_specs :241` · `get :250` · `prune :398` ·
  > `get_delta_channel_history :607` · `with_allowlist :742`。⇒ **方法集与语义结论全部成立**，
  > 仅**行号**以 §0.1 为准；`src/freegraph/contracts/protocols.py` 的 docstring 内联行号同批订正。
- **本 feature（B14F1）的承接**：
  ① 为 `MemorySaver` 的**五个新增方法给出真实现**，并**移除过渡 stub**
  （现桩为 `raise NotImplementedError("... owner: B14F1")` · B2F1 增量同批所加 ·
  D-26——其唯一使命是保住 `compile()` 的 `isinstance` 结构判定；⚠️ 2026-12-06
  CI 修复：`config_specs`（property）的 stub 为**上游缺省同款** `return []` ·
  D-26 补记——其余四个显式失败）；
  ② `delete_for_runs` / `copy_thread` 的**真实现**（既有 stub 去除）；
  ③ 十三法的**载荷形状与返回类型**经**契约修订**流程冻结（`Any` 占位的收紧）。
- **验收判据**：`isinstance(MemorySaver(), Checkpointer)` 为真且**无 stub**；
  上游形状的 `BaseCheckpointSaver` 子类结构化满足协议；
  `tests/contracts/test_protocols.py` 的十三方法集断言恒绿。
- **async 变体不在本 feature**：归 **B30F1**（spec FR-201 · 上游 async 十法
  `:417,429,443,468,491,511,522,540,560,651` · ⚠️ **2026-12-07 实现轮行号订正**：
  该批号沿自 COMPAT 的「2026-12-04 实测订正」错误批次——重测真值
  `aget :441` / `aget_tuple :453` / `alist :468` / `aput :493` / `aput_writes :516` /
  `adelete_thread :536` / `adelete_for_runs :547` / `acopy_thread :565` / `aprune :585` /
  `aget_delta_channel_history :680` · 见 `research.md` §5.1 同款订正）。

---

## 2026-12-07 B14F1 十三法真实现 + finished 载荷（增量）

> **增量目标**：让持久化层对齐上游 LangGraph 的**十三方法完整实现面 + 通道载荷持久化集成**
> —— COMPAT **串行步 9**（前置 = 步 8 **B7F1 ✅ 已交付** 2026-12-06）·
> COMPAT **B14F1 行 :46** · **功能域 D 行 :249** 销账 · **v1.0 runtime 完整性**。
>
> **规范性来源**：本节（FR-101…FR-120 · 裁定 14…18 · X-09…**X-13** · P-22…P-30 ·
> D-16…D-27 · **I-1…I-10** · **R-1…R-13** 回溯义务 · **L-1…L-4** 当前限制）。
> 旧 `## Clarifications`（Session 2026-11-22）/ **13 条形态锁定裁定** / FR-001…FR-035 /
> SC-001…SC-025 / Key Entities / **6 个用户故事** / `## Upstream Parity` /
> 文末「B1F1 载体对齐」「B2F1 增量承接」**全部保留**；被取代的条目见抬头的
> **增量取代注记（2026-12-07 · 拆分而不删）**。
>
> ⚠️ **文档状态（2026-12-07 · 澄清轮后更新）**：**澄清轮**只改本 spec；
> `plan.md` / `tasks.md` / `research.md` / `data-model.md` / `quickstart.md` / `contracts/`
> **已于同日完成增量更新**（各自的「2026-12-07 增量」节）。
> **尚未改动**的是：`src/` / `tests/` / `COMPAT.md` / 其它 feature 的 spec
> ⇒ 全部落点仍登记在 §「增量回溯修订义务表」（**R-1…R-13**），由实现轮同批落地。
>
> ✅ **实现轮已完成（2026-12-07 · 同日）**：`src/` / `tests/` / `COMPAT.md` /
> 其它 feature 的登记落点（B5F1 契约 §8.12 · `harness/features/README.md` + 5 个
> 下游提示词 · 立项书 §4.6）**已全部落地**——R-1…R-13 逐条兑现（证据见
> `harness/verification/B14F1/manual-verification.md` 增量段 · T127 / T128 审计）。

### 增量 §0 · 上游实证复核（2026-12-07 实测 · `langgraph 1.2.11` · 本仓库 `.venv`）

> 宪法原则 VIII「证据与术语纪律」+ 原则 XI「上游锚点纪律」：本轮**重新核实**全部锚点，
> **不沿用**其它补丁版行号。

#### §0.1 十三法上游锚点（**实测订正** · `checkpoint/base/__init__.py`）

| 成员 | 实测行号 | 形态 | 上游实况（**实测**） |
|---|---|---|---|
| `config_specs` | **:241**（`@property` `:241` · `def` `:242`） | **property** | 缺省 `return []`（**有实现**） |
| `get` | **:250** | 方法 | `if value := self.get_tuple(config): return value.checkpoint`（**有实现**） |
| `get_tuple` | **:262** | 方法 | `raise NotImplementedError` |
| `list` | **:277** | 方法 | `raise NotImplementedError` |
| `put` | **:301** | 方法 | `raise NotImplementedError` |
| `put_writes` | **:324** | 方法 | `raise NotImplementedError` |
| `delete_thread` | **:344** | 方法 | `raise NotImplementedError` |
| **`delete_for_runs`** | **:355** | 方法 | docstring + **`raise NotImplementedError`**（⚠️ **上游无实现**） |
| **`copy_thread`** | **:374** | 方法 | docstring（含 **`DeltaChannel` 完整父链警告**）+ **`raise NotImplementedError`** |
| **`prune`** | **:398** | 方法（`*, strategy: str = "keep_latest"`） | docstring（`keep_latest` / `delete` 两策略 + **三条 `DeltaChannel` 安全策略**）+ **`raise NotImplementedError`** |
| `get_delta_channel_history` | **:607** | 方法（keyword-only） | **有实现**（走父链一次 · `:649-676`）· **Beta** 警告 `:611-618` |
| `get_next_version` | **:721** | 方法 | `str ⇒ NotImplementedError` · `None ⇒ 1` · 其余 `current + 1` |
| `with_allowlist` | **:742** | 方法 | **有实现**（msgpack 允许清单派生 + `copy.copy` 浅克隆 · `:743-751`） |

⚠️ **COMPAT 行号订正错误（本轮发现 · 回溯义务 R-1）**：`COMPAT.md:279`「**2026-12-04 实测订正**」
给出的 `:219 / :227 / :374 / :582 / :713 / :320 / :331 / :350 / :692` **与实装 1.2.11 不符**
（整体偏移 · **无一巧合命中** —— 含 `get_next_version` 的订正号 `:692` 亦不符 · 真值 `:721` · 以 §0.1 表为准 · 2026-12-07 analyse 轮订正）。**被它「订正」掉的 `COMPAT.md:46`
B14F1 行锚点 `:355,374,398,607,742` 反而是正确的**。⇒ `COMPAT.md:279` 的订正段与
`Checkpointer` 机读行（`COMPAT.md:175`）的行号列**均须按上表回改**（回溯义务 · 下一棒）。
本 spec 与 `src/freegraph/contracts/protocols.py` 的 docstring 内联行号（`:219/:227/:374/:582/:713`）
同批订正。

#### §0.2 上游 `InMemorySaver` 的十三法实况（`checkpoint/memory/__init__.py` · 全 707 行）

| 方法 | 上游 `InMemorySaver` | 实测调用结果 |
|---|---|---|
| `config_specs` | **未覆写**（走基类缺省） | `[]` |
| `get` | 未覆写（走基类 `:250` 实现） | `None`（空线程） |
| `get_delta_channel_history` | ✅ **覆写**（**:152** · 「父链只走一次」性能覆写 · `:155-232`） | `{'c': {'writes': []}}` |
| `get_tuple` / `list` / `put` / `put_writes` / `delete_thread` | ✅ 覆写（`:239` / `:321` / `:430` / `:476` / `:514`） | —— |
| `get_next_version` | ✅ 覆写（**:622** · 字符串形式） | `str`（`'000…001.0.4405…'`） |
| **`delete_for_runs`** | ❌ **未覆写** | **`NotImplementedError`** |
| **`copy_thread`** | ❌ **未覆写** | **`NotImplementedError`** |
| **`prune`** | ❌ **未覆写** | **`NotImplementedError`** |
| `with_allowlist` | 未覆写（走基类 `:742`） | 返回 saver 实例 |

⇒ **判词修正**：旧 `P-08` 记「`delete_for_runs` / `copy_thread` 上游同样未实现 ⇒ **SAME**」
**事实正确但结论作废** —— 本增量的裁定 **14**（增量 Q1 = A）判定「与上游一致地抛
`NotImplementedError`」**不满足 v1.0 圆满定义第 3 条「数据可导出、可被调用」**
⇒ 改为**自研真实现 + 登记 DIFF + 追认**。

#### §0.3 `finished` / 版本位 / DeltaChannel 的上游锚点

| 语义点 | 实测锚点（`langgraph 1.2.11`） |
|---|---|
| `finish()` 驱动版本推进 | `pregel/_algo.py:335-343` —— 注释 `:335`「notify all channels of finish」· `if channels[chan].finish() and next_version is not None:` `:338` · `checkpoint["channel_versions"][chan] = next_version` `:339` |
| `DeltaChannel.checkpoint()` | `channels/delta.py:193-202` —— **恒返回 `MISSING`**；docstring `:196-200` 明写「Snapshot decisions live in `create_checkpoint`（which has the channel version）and write `_DeltaSnapshot(ch.get())` directly into `channel_values`」 |
| **`_DeltaSnapshot` blob 的写入方** | `pregel/_checkpoint.py:201` —— `values[k] = _DeltaSnapshot(ch.get())`（在 `create_checkpoint` 内 · **不在 saver 内**） |
| `DeltaChannel.from_checkpoint` | `channels/delta.py:118-137` —— 三形态：`MISSING` ⇒ 空实例 · `_DeltaSnapshot(v)` ⇒ 取 `.value` · 普通值（迁移）⇒ 直接用 |
| `DeltaChannel.replay_writes` | `channels/delta.py:139-157` —— 祖先写入按**旧→新**一次 `reducer` 调用；`Overwrite` 为重置点（只回放到其后的写入） |
| `DeltaChannel` **Beta** | `channels/delta.py:29-37`（B5F1 治理登记 **DR-7**） |
| `_DeltaSnapshot` 类型 | `checkpoint/serde/types.py`（`from langgraph.checkpoint.serde.types import _DeltaSnapshot` · `channels/delta.py:9` · `pregel/_checkpoint.py:14`） |
| `DeltaChannelHistory` | `checkpoint/base/__init__.py:150-182` —— `TypedDict`：`writes: list[PendingWrite]`（必有 · 旧→新）+ `seed: NotRequired[Any]`（**Beta** 警告 `:152-156`） |
| `counters_since_delta_snapshot` | `checkpoint/base/__init__.py:62-81` —— `dict[str, tuple[int, int]]`（**Beta** · `(updates, supersteps)`）· JSON 落盘为 2 元列表 |
| 快照触发 | `pregel/_checkpoint.py:50-79`（`delta_channels_to_snapshot`）—— `updates >= ch.snapshot_frequency` **或** `supersteps >= DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT`（缺省 5000） |
| 基类走父链的返回契约 | `checkpoint/base/__init__.py:649-676` —— 每通道在**最近有值祖先**处终止并以该值作 `seed`；`pending_writes` 逆序累积后整体 `reversed`；走 `parent_config`（**非** `list(before=)`）⇒ 分叉线程只有**在路径上**的祖先参与 |

#### §0.4 freegraph 现状（本轮实测）

| 项 | 现状 | 锚点 |
|---|---|---|
| 六 stub | `delete_for_runs` / `copy_thread` / `get` / `prune` / `get_delta_channel_history` / `with_allowlist` 均 `raise NotImplementedError` | `src/freegraph/persistence/memory.py:368-372` · `:402-420` |
| `config_specs` | `return []`（**已是上游缺省同构** · D-26 补记） | `memory.py:397-400` |
| `get_next_version` | 已实现（`int+1` · 裁定 4 / X-02） | `memory.py:374` |
| 十三法签名 | `Any` 占位 · **无** `from __future__ import annotations` · **无** `TYPE_CHECKING` | `src/freegraph/contracts/protocols.py:22-27` |
| `SchedulerState.to_checkpoint` | **不含 `channels`**（只 `versions_seen` / `channel_versions` / `node_versions` / `dynamic_edges` / `fanout`） | `src/freegraph/runtime/superstep.py:315-352` |
| `_restore_channels` | **L3** · 按稀疏状态 `values` 重建通道实例 | `superstep.py:2062-2078` |
| `LastValueAfterFinish.checkpoint` | 返回 `(self._value, self._finished)` | `src/freegraph/runtime/defer_channels.py:141-145` |
| `DeltaChannel` | **已有**（`checkpoint()` 恒 `_MISSING` · `from_checkpoint` 最小形态）；`_DeltaSnapshot` / `replay_writes` / saver 对接**未交付** | `src/freegraph/runtime/optional_channels.py:301-435` · 模块注记 `:24-27` |
| `run_id` | `RunConfig.run_id: uuid.UUID \| None = None` · **运行期被忽略** | `src/freegraph/contracts/types.py:382` · 注记 `:358` |

---

### 增量裁定 14 · 三法自研真实现（增量 Q1 = A · 破冻结面追认）

**锁定**：`MemorySaver` 的**六个 stub 全部移除**，十三法**无一 stub**。实现来源分两档：

| 档 | 方法 | 口径 | 判词 |
|---|---|---|---|
| **甲 · 上游同构** | `get` · `with_allowlist` · `get_delta_channel_history` | 与上游**行为面逐字同构**（含怪癖）；`config_specs` **维持 `[]`**（= 上游缺省同构 · **实证即真实现**） | **SAME** |
| **乙 · 自研真实现** | `delete_for_runs` · `copy_thread` · `prune` | 按上游 **docstring 语义规格**自研（上游 `InMemorySaver` **未覆写** · 基类只 `raise NotImplementedError`） | **DIFF · 上游无实现**（X-09） |

**逐方法锁定语义**：

1. **`get(config)` → `StateSnapshot | None`**（**第二轮 Q2 = A · 2026-12-07 订正**）：
   委托 `get_tuple(config)`；命中 ⇒ 返回其 **`.snapshot`**（L1 `StateSnapshot` 的 **8 字段**）；
   未命中 ⇒ **`None`**（**不抛**）。
   **上游对位**：上游 `get` 返回 `value.checkpoint`（`Checkpoint` · 7 字段 TypedDict ·
   `checkpoint/base/__init__.py:93-125`）；freegraph 的**逐字段对位物**是 `StateSnapshot`：
   `channel_values` ↔ `values` · `channel_versions` / `versions_seen` ↔ `scheduler` 同名键 ·
   `id` ↔ `config.configurable["checkpoint_id"]` · `ts` ↔ `created_at`。
   > ⚠️ **订正登记**：第一轮 Q5 的裁定 17 表曾写 `get` → `StateDict | None`，
   > 与本条的「快照字典视图」**自相矛盾** ⇒ 现统一为 **`StateSnapshot | None`**；
   > FR-102 的「快照字典视图」措辞**作废**。此订正**不是**破冻结面（`Any` 仍未被任何调用方
   > 依赖具体形状 · 收紧方向不变）。
2. **`config_specs`（property）→ `list`**：维持 **`return []`** —— 上游缺省同构
   （`base/__init__.py:241-248`）⇒ **实证结论：缺省即真实现**，本增量**不补内容**。
   ⚠️ **MUST NOT** 改为抛异常（D-26 补记：CPython 3.11 的 `runtime_checkable` `isinstance`
   会触发实例级 property getter，抛异常炸掉 `compile()` 的结构判定）。
3. **`delete_for_runs(run_ids)` → `None`**（自研）：
   - **载体**：`run_id` 不住在 freegraph 的存储键里（`RunConfig.run_id` 运行期被忽略 ·
     `contracts/types.py:358`）⇒ 按上游 `CheckpointMetadata.run_id`（`base/__init__.py:60-61`）
     的**语义**，从**快照 `metadata` 的 `run_id` 键**判定归属；
   - **语义**：删除 `metadata["run_id"] ∈ run_ids` 的**全部**快照及其 pending writes；
     **不影响**其它 run / 其它线程；
   - **怪癖照抄**：**幂等**（空 `run_ids` / 无命中 ⇒ 无操作 · **不抛**）；
     `run_ids` 非序列 / 元素非 `str` ⇒ `TypeError`（裁定 13 的失败信号口径 · 登记 X-10 STRICTER）；
   - **余量**：freegraph 运行期**不写** `metadata["run_id"]`（`run_id` 语义落地属 **B16F1**）
     ⇒ 本方法交付的是**能力面**，运行期填充归 B16F1（登记 I-6 · **不留 v2**）。
4. **`copy_thread(source_thread_id, target_thread_id)` → `None`**（自研）：
   - **硬要求（上游 docstring `base/__init__.py:388-396`）**：MUST 复制**完整父链**
     —— 全部祖先快照 **及其 pending writes**；只复制头快照 ⇒ 目标线程的
     `DeltaChannel` 状态**不可重建**（无路径回到 `_DeltaSnapshot` 祖先）；
   - **语义**：`source` 的全部快照按**原 `checkpoint_id`** 复制（保序 · 保父链指向）；
     pending writes 按 `(task_id, channel, value)` 与 `WRITES_IDX_MAP` 去重键一并复制；
     **计数器**（顺位 id）独立初始化 ⇒ 复制后 `source` 仍可继续写入而不串扰；
   - **怪癖照抄**：**幂等**（`source` 不存在 ⇒ **无操作** · **不抛**）；
     **`source == target` ⇒ 无操作**（第二轮 Q3 = A · 2026-12-07 定性：**freegraph 自创语义**
     —— 上游恒抛 `NotImplementedError`、**走不到此分支** ⇒ 无上游对位 ⇒ 登记 **X-13** ·
     差分判词 **`DIFF · 上游无对位`**；**MUST NOT** 字面自复制（父链成环 / 快照翻倍 /
     顺位 id 冲突）· **MUST NOT** 报错（与幂等纪律冲突））；
     非 `str` 参数 ⇒ `TypeError`（X-10）。
5. **`prune(thread_ids, *, strategy="keep_latest")` → `None`**（自研）：
   - **`strategy` 两值**（上游 docstring `base/__init__.py:400-403`）：
     `"keep_latest"` ⇒ 每线程**只保留最新**快照（含其 pending writes）；
     `"delete"` ⇒ **删除全部**快照；
   - **失败信号**：**其它** `strategy` 值 ⇒ `ValueError`（点名支持集 · STRICTER · X-10）；
   - **`DeltaChannel` 安全策略（上游 docstring `:413-435` 三条 · MUST 至少取其一）**：
     freegraph 取**第三条**「**跳过使用了 `DeltaChannel` 的线程**」为**缺省安全行为**
     —— 因为 naive `keep_latest` 会切断祖先链 ⇒ 存活的「最新」快照极少本身是快照点
     ⇒ 其 delta 通道**静默重建为空**（**不报错** · `get_delta_channel_history`  simply 不返回
     `seed`）⇒ **静默数据丢失**是三者中最差的。
   - **判定依据（第二轮 Q1 = A · 2026-12-07 订正）**：判定用 **`metadata["scheduler"]` 账本的
     `delta_channels` 键**（**加性新键** · 值为**本线程用到的 DeltaChannel 通道名集合**）——
     ① **写入方** = **L3 调度侧**（指名 v1 owner：**B7F1 余量 / B27F1** · 接线登记 **I-10**）；
     ② **`MemorySaver` 只读该键**、MUST NOT 解释其内容（沿用裁定 8 的不透明载荷纪律）；
     ③ MUST NOT 新增持久化载体（沿用裁定 8「不自创载体」）· MUST NOT import L2（G25）；
     ④ **该键缺席时**（写侧尚未接线的线程）MUST 按**保守缺省**处置：**跳过该线程**
     （即「无法判定 ⇒ 不动」· **MUST NOT** 静默裁剪 ⇒ 静默丢失风险 == 0）；
     ⑤ 上游同位物 = `CheckpointMetadata.counters_since_delta_snapshot`
     （`checkpoint/base/__init__.py:62-81` · **Beta**）⇒ **同层同位、非自创**。
   - **MUST NOT** 在裁剪后留下「有快照无父链」的悬挂写入（原子性同 FR-031 口径）。
6. **`get_delta_channel_history(*, config, channels)` → `Mapping[str, ...]`**（上游同构）：
   逐字同构上游 `base/__init__.py:649-676` 的**返回契约**（每通道一条
   `{writes: [...], seed?: ...}` · `writes` 旧→新 · `seed` **仅命中时出现** ·
   走 `parent_config` 而非 `list(before=)` · 每祖先只访问一次）；
   **freegraph 载体差异**：上游读 `tup.checkpoint["channel_values"]`，freegraph 无该字段
   ⇒ 读**稀疏状态 `values`**（`snapshot.values`）作等价物（登记 X-11）；
   上游 `InMemorySaver` 的 `:152-232` 性能覆写（「blob 是**其祖先处**的值 · 该祖先自己的
   writes 仍被收集」· `:161-166`）⇒ **语义 MUST 同款**（seed 祖先自身的 writes 参与收集）。
   空 `channels` ⇒ **`{}`**（上游同款早退 · `:648`）。
7. **`with_allowlist(extra_allowlist)` → 同协议**（上游同构）：
   上游 `:742-751` = 「serde 未变 ⇒ **返回 `self`**；否则 `copy.copy` 浅克隆 + 换 serde」。
   freegraph **无 msgpack serde**（X-05 · 用 `copy.deepcopy`）⇒ 取**语义等价**形态：
   **浅克隆 + 携带附加允许清单**（`copy.copy` · 存储容器**不**深拷贝 · 与原实例共享底层
   数据的行为**照抄上游**）；`extra_allowlist` 为空 ⇒ **返回 `self`**（上游同款）。
   ⚠️ 允许清单在 freegraph 的**实际作用面**（哪些载荷可被序列化落盘）属 **B15F1** 的
   序列化职责 ⇒ 本增量交付**方法面 + 浅克隆语义**，登记 I-7。

**理由（裁定 14）**：① 发起者 v1.0 圆满定义第 3 条「**数据可导出、可被调用**」是
**发起者裁定**，位阶高于「上游同构」的字面读法；② 上游三法的 docstring 已给出**语义规格**
（`copy_thread` 的完整父链硬要求 · `prune` 的两策略 + 三条安全策略 · `delete_for_runs` 的
run 关联）⇒ 有设计依据，不是凭空自创；③ 与上游一致地抛 `NotImplementedError` = 把 stub
换个措辞 ⇒ COMPAT 功能域 D 行**永不销账** ⇒ 直接违背 v1 圆满目标；④ 如实登记 DIFF +
走追认 ⇒ 宪法原则 XI 的标注纪律不破。

---

### 增量裁定 15 · `finished` 位载荷的透明存取（增量 Q3 = A）

**锁定**：`MemorySaver` 对通道载荷 **MUST NOT 解释 `finished` 语义** —— 通道 `checkpoint()`
产什么就存什么，取回**原样相等**（`==`）。

- **载体事实**：`SchedulerState.to_checkpoint()`（L3 · `superstep.py:315-352`）产出的**调度账本**
  **不含 `channels`** ⇒ `finished` 位随**稀疏状态 `values`** 走；`MemorySaver.put` 对 `values`
  是深拷贝原样存取（裁定 8 / FR-017）⇒ **存取集成天然成立**，本增量交付的是**可判定的往返判据**。
- **冻结载荷形状**（B5F1 契约 §8.1–§8.7 · **已冻结 · 本增量只存取**）：
  | 通道 | `checkpoint()` 载荷 | 锚点 |
  |---|---|---|
  | `LastValueAfterFinish` | `(value, finished)` 二元组 · 无值 ⇒ `_MISSING` | `defer_channels.py:141-145` · 契约 §8.1 |
  | `NamedBarrierValueAfterFinish` | `(seen, finished)` 二元组 | 契约 §8.3 |
  | `NamedBarrierValue` | `seen` | 契约 §8.2 |
  | `DeltaChannel` / `UntrackedValue` | 恒 `_MISSING` | `optional_channels.py:422` · 契约 §8.5 / §8.7 |
- **版本位（上游形状 · 核实登记）**：`pregel/_algo.py:338-339` —— `finish()` 返回真时
  `checkpoint["channel_versions"][chan] = next_version`。freegraph 的对应机制**已由 B7F1
  收官增量交付**（`finish()` 全局接线 · 裁定 38–43）；本增量**只核实登记 + 断言往返相等**：
  `get_tuple().scheduler["channel_versions"]` 与写入时的 `SchedulerState.channel_versions`
  **逐 key 相等**（沿用 SC-004 判据 · **MUST NOT** 新增第二套版本口径）。
- **语义消费归 B28F1**（v1 · 串行步 16）：`finished` 位作为「defer 兑现时的门」的**消费面**
  **不在本增量**（I-2）。
- **MUST NOT** 新增任何公开符号 / 查询面（「该 thread 是否有未兑现的 finished 载体」
  之类的可观察性接口 = **越界做 B28F1** ⇒ 已否决 · 增量 Q3 = A）。

---

### 增量裁定 16 · DeltaChannel 快照面按层可交付面拆分（增量 Q2 = A）

**锁定**：B14F1 交付 **L4 可交付的三件**；**写侧时机 + 通道识别指名 v1 owner**（**不留 v2**）。

**架构事实**（决定拆分）：上游 `DeltaChannel.checkpoint()` **恒 `MISSING`**
（`channels/delta.py:193-202`）⇒ `_DeltaSnapshot` blob 的写入方是
**写快照的那一层**（上游 `pregel/_checkpoint.py:201` · **不在 saver 内**）。freegraph 的
对应位置是 **L3** `runtime/superstep.py`（`_restore_channels` `:2062` · `to_checkpoint` `:315`）；
层注册表把 `src/freegraph/persistence/` 定为 **L4**、规则「L4 只能向下依赖 L1 + 标准库」
（`specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md:100` · G25）⇒ **B14F1（L4）
MUST NOT** 自行决定 blob 写入时机。

| 件 | 归属 | 内容 | 状态 |
|---|---|---|---|
| **① 读侧** | **B14F1（本增量）** | `get_delta_channel_history` —— 父链走查 · `{writes, seed?}` 返回契约 · 每通道独立终止（裁定 14 第 6 条） | ✅ 本增量兑现 |
| **② blob 载体** | **B14F1（本增量）** | `_DeltaSnapshot` —— **单字段冻结数据类**（`value`）· **住 L1** `freegraph.contracts`（**L3 / L4 均只依赖 L1** ⇒ 唯一合规落点；上游同位物 `_DeltaSnapshot` 亦住在 checkpoint 层的 `serde/types.py` · `channels/delta.py:9`）· **纯数据**（可 JSON 序列化 · C19 ③）· **下划线前缀** ⇒ **不进公开面** | ✅ 本增量兑现 |
| **③ 回放原语** | **B14F1（本增量）** | 「祖先写入旧→新一次 `reducer` 调用 + `Overwrite` 作重置点」的 **L4 纯数据实现**（同构 `channels/delta.py:139-157`）—— **MUST NOT** import L2（reducer 由**调用方以参数传入**） | ✅ 本增量兑现 |
| **④ 写侧时机** | **v1 owner = B7F1 余量 / B27F1** | 「何时写 `_DeltaSnapshot`」（`snapshot_frequency` / `DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT` 双触发 · `pregel/_checkpoint.py:50-79`）+ `counters_since_delta_snapshot` 元数据推进 | ⏳ **跨层缺口**（I-1） |
| **⑤ 通道识别** | **v1 owner = B5F1 补做** | `DeltaChannel.from_checkpoint` 识别 `_DeltaSnapshot` blob（上游 `delta.py:133-134`）—— 现 freegraph 为**最小形态**（`optional_channels.py:426`） | ⏳ **跨 feature 缺口**（I-1） |

**B5F1 契约 §8.12 I-8-3 的回填口径**：由「saver 存取集成 → B14F1」改为
「**①②③ → B14F1 已兑现** · **④⑤ → 指名 v1 owner（B7F1 余量 / B27F1 · B5F1 补做）**」
—— **回填落实注记**登记为回溯义务 **R-3**。

**Beta 漂移重核实机制（DR-7 · 宪法原则 XI）**：`DeltaChannel` / `get_delta_channel_history` /
`DeltaChannelHistory` / `counters_since_delta_snapshot` 在上游**全部标注 Beta**
（`channels/delta.py:29-37` · `base/__init__.py:611-618` · `:152-156` · `:65-67`）
⇒ ① 上游换版本时**全部 Beta 面锚点 MUST 重新核实**（与 FR-035 同纪律）；
② 载荷形状已冻结的部分（B5F1 契约 §8.7 · 恒 `_MISSING`）**照旧冻结**；
③ **MUST NOT** 因 Beta 而裁剪集成面（I-8-3 指名的是完整集成面 · 增量 Q2 = A）。

---

### 增量裁定 17 · 十三法载荷类型收紧走契约修订（增量 Q5 = A）

**锁定**：L1 `Checkpointer` 十三法的 `Any` 占位**收紧为具体形状**，走**「契约修订 + 只增 / 等价」**三条。

| 成员 | 收紧后返回类型 | 上游对位（`base/__init__.py`） |
|---|---|---|
| `get_tuple` | `CheckpointTuple \| None` | `CheckpointTuple \| None`（`:262`） |
| `list` | `Iterator[CheckpointTuple]` | `Iterator[CheckpointTuple]`（`:277`） |
| `put` | `RunConfig` | `RunnableConfig`（`:301`） |
| `put_writes` | `None` | `None`（`:324`） |
| `delete_thread` / `delete_for_runs` / `copy_thread` / `prune` | `None` | `None`（`:344` / `:355` / `:374` / `:398`） |
| `get` | `StateSnapshot \| None`（**第二轮 Q2 = A 订正** · 原 `StateDict \| None` 作废） | `Checkpoint \| None`（`:250` · `Checkpoint` = `:93-125` 的 7 字段 TypedDict） |
| `config_specs`（property） | `list` | `list`（`:242`） |
| `get_delta_channel_history` | `Mapping[str, DeltaChannelHistory]` | 同名（`:607`）· **Beta 标注** |
| `with_allowlist` | `Checkpointer` | `BaseCheckpointSaver[V]`（`:742`） |

**走法三条**：

1. **只收紧 / 等价** ⇒ **调用方零破坏**：`Any` → 具体是**类型注解层**变更；Python 注解
   **不参与运行期 `isinstance`** ⇒ 运行时行为、`isinstance` 结构判定、以及
   「**上游形状的 saver 直接满足本协议**」的兼容结论**均零影响**（上游 `CheckpointTuple`
   是 5 字段 `NamedTuple`（`:140-147`）⇒ 结构化地**满足** freegraph 的 3 字段要求）。
2. **零依赖红线不破**：`get_tuple` / `list` 的具体返回类型要引用 `CheckpointTuple`，而它住
   **L4** ⇒ **MUST NOT 运行期 import** ⇒ 加 `from __future__ import annotations` +
   `if TYPE_CHECKING:` 守卫块（`protocols.py` 现**无**此二者 · `:22-27`）。
   ⚠️ **加 `from __future__ import annotations` MUST 与「文件内无运行期注解求值点」同批核实**
   （`tests/contracts/test_protocols.py` 的 `_protocol_methods` 反射路径 · 承接义务 ①）。
3. **同批同步 + 全量扫描**：`src/freegraph/contracts/protocols.py` 签名更新与
   `tests/contracts/test_protocols.py`（十三方法集断言 `:196-198` · 缺方法判假 `:200-201` ·
   fixture 实现面 `:256-260`）**同批**；`COMPAT.md` 的 `Checkpointer` 机读行判据核对；
   **承接义务 ①** 全量扫描既有冻结断言。

**冻结面纪律**：`MemorySaver` 的**构造签名 / 导出面零变更**（`__all__` 仍为
`["MemorySaver", "InMemorySaver", "CheckpointTuple"]` · 裁定 1）⇒ **不新增公开符号**。
`_DeltaSnapshot`（裁定 16 ②）与 `DeltaChannelHistory` 均为**下划线前缀 / 契约文档类型**
⇒ **不进 `__all__`**。

---

### 增量裁定 18 · 步 9 的范围边界与 owner 归属（增量 Q1 = A 的边界收口）

**本增量交付**（可独立验收）：**六法真实现 + `finished` 载荷持久化 + DeltaChannel 快照面
（①②③）+ 载荷类型收紧**。

**登记为余量 + owner（每条都有 v1 owner · ⚠️ MUST NOT 写成「留给 v2」）**：

| 余量 | v1 owner | 依据 | 本增量的处置 |
|---|---|---|---|
| `ns`（`checkpoint_ns`）载体 | **B27F1**（步 22） | 载体依赖子图 · 现无子图 ⇒ 硬做 = 越界或空转 | COMPAT 步 9「载荷加 `finished` / **`ns`**」的 **`ns` 不销账** |
| async 变体（`aget` / `aput` / … 十法） | **B30F1**（步 29） | 归属已裁定（COMPAT :175 · 本 spec FR-201 承接节） | COMPAT :46 的「async 变体」**不销账** · 本增量**零 async 实现** |
| `task_id`（`update_state(task_id=)` **行为**） | **B16F1**（步 14） | COMPAT :48 / :99 指名 B16F1；签名已由 B2F1 冻结（`:31`）· 运行期传非缺省值显式失败 | **只登记 owner · 不实现**（COMPAT 功能域 D 行「缺 `task_id`」**不由本增量销账**） |
| `run_id` 的运行期填充（`delete_for_runs` 的数据源） | **B16F1** | `RunConfig.run_id` 运行期被忽略（`contracts/types.py:358`） | 本增量只交付**能力面**（I-6） ⚠️ **2026-12-11 B16F1 增量销账（拆分而不删）**：`run_id` 运行期填充**已交付**（FR-032 · 同源单 join 键 · 裁定 13 · 写侧单点 `_checkpoint.py::_metadata` · L4 零改动 · X-07：`RunConfig.run_id` 维持忽略）——本行余量登记销账 |
| `finished` 位的**语义消费**（defer 兑现的门） | **B28F1**（步 16） | B5F1 契约 §8.12 I-8-2 | 本增量只交付**存取**（裁定 15） |
| DeltaChannel **写侧时机** + **通道识别 blob** | **B7F1 余量 / B27F1** + **B5F1 补做** | 层边界（裁定 16 ④⑤） | 本增量交付 ①②③（I-1） |
| `consume()` 运行期消费 | **B7F3** | DR-3 余量 | 只登记（⚠️ 2026-12-09 · B7F3 增量确认：owner 不变 · **生效条件 = B28F1（步 16）给出 `finished` 语义消费口径后接线并核对关系** · B7F3 增量 §6 **L-6**「不留死账」） |
| `SqliteSaver` 同款十三法真实现 | **B15F1**（步 10） | `src/freegraph/persistence/sqlite.py` 同款 stub | 本增量 **`SqliteSaver` 零改动** |
| Postgres 后端 | 立项书 :338（第三种后端 · 触发条件另议） | —— | 只登记 |

**判据**：**没有「留给 v2」的 runtime 项** —— 上表每行都有 v1 feature 编号（COMPAT v1 清单
的设计决定 1「取消原 v2 范围 · runtime 不允许留给后续版本」）。

---

### 增量 FR-101…FR-120

> 编号紧接 FR-035（FR-036…FR-100 留空未用）；裁定编号紧接裁定 13。

- **FR-101**：`MemorySaver` MUST 实现**全部十三**方法且 **MUST NOT 保留任何
  `NotImplementedError` stub**（`delete_for_runs` / `copy_thread` / `get` / `prune` /
  `get_delta_channel_history` / `with_allowlist` 六 stub 全部移除）；
  `isinstance(MemorySaver(), Checkpointer)` MUST 为真。
- **FR-102**：`get(config)` MUST 委托 `get_tuple`：命中 ⇒ 返回 **`.snapshot`**（L1 `StateSnapshot`
  的 8 字段 · 上游 `Checkpoint` 的逐字段对位物 · `base/__init__.py:93-125`）；未命中 ⇒ **`None`**
  （MUST NOT 抛异常）。⚠️ **第二轮 Q2 = A 订正**：第一轮 Q5 表的 `StateDict | None` **作废**。
- **FR-103**：`config_specs`（property）MUST 维持 `return []`（上游缺省同构 ·
  `checkpoint/base/__init__.py:241-248`）；MUST NOT 改为抛异常（`compile()` 的
  `runtime_checkable` 结构判定依赖它 · D-26 补记）。
- **FR-104**：`delete_for_runs(run_ids)` MUST 按快照 `metadata["run_id"]` 删除归属该 run 的
  **全部**快照及其 pending writes；MUST 幂等（空序列 / 无命中 ⇒ 无操作 · 不抛）；
  MUST NOT 影响其它 run / 线程；`run_ids` 非法（非序列 / 元素非 `str`）⇒ `TypeError`。
- **FR-105**：`copy_thread(source_thread_id, target_thread_id)` MUST 复制**完整父链**
  ——全部祖先快照 **及其 pending writes**（上游 docstring 硬要求 ·
  `checkpoint/base/__init__.py:388-396`）；MUST 保留原 `checkpoint_id` 与父链指向；
  MUST 幂等（`source` 不存在 ⇒ 无操作 · 不抛）；**`source == target` ⇒ 无操作**
  （第二轮 Q3 = A · **freegraph 自创语义** · 登记 **X-13** · MUST NOT 字面自复制 ·
  MUST NOT 报错）；非 `str` 参数 ⇒ `TypeError`。
- **FR-106**：`prune(thread_ids, *, strategy)` MUST 支持 `"keep_latest"`（每线程只保留最新
  快照 + 其 pending writes）与 `"delete"`（删除全部）两策略；其它 `strategy` ⇒ `ValueError`
  （点名支持集）；MUST 原子（裁剪后 MUST NOT 留下「有快照无父链」的悬挂写入）。
- **FR-107**：`prune` MUST 遵守上游 `DeltaChannel` 安全策略（`checkpoint/base/__init__.py:413-435`）
  —— 缺省**跳过使用了 `DeltaChannel` 的线程**；判定依据 MUST 是 **`metadata["scheduler"]` 的
  `delta_channels` 键**（第二轮 Q1 = A · 加性新键）；`MemorySaver` MUST **只读**该键且
  MUST NOT 解释其内容；MUST NOT 新增持久化载体、MUST NOT import L2（G25）；
  **该键缺席时 MUST 跳过该线程**（无法判定 ⇒ 不动）；MUST NOT 产生「静默重建为空」的 delta 通道。
  写入方（L3 调度侧）指名 v1 owner **B7F1 余量 / B27F1**（接线登记 **I-10**）。
- **FR-108**：`get_delta_channel_history(*, config, channels)` MUST 逐字同构上游返回契约
  （`checkpoint/base/__init__.py:649-676`）：每通道一条 `{writes, seed?}`；`writes` **旧→新**；
  `seed` **仅在命中最近有值祖先时出现**；走 `parent_config`（**非** `list(before=)`）；
  每祖先只访问一次；空 `channels` ⇒ `{}`；**seed 祖先自身的 writes MUST 参与收集**
  （上游 `memory/__init__.py:161-166` 同款）。
  ⚠️ **当前限制（第二轮 Q4 = A · 2026-12-07）**：**写侧未接线前 `seed` 恒缺省** ——
  `DeltaChannel.checkpoint()` 恒 `_MISSING`（值不进 `snapshot.values`）且 `_DeltaSnapshot`
  blob 的写入归 **B7F1 余量 / B27F1**（I-1）⇒ 本增量只交付**读侧走查 + 返回契约**；
  **`seed` 相关判据在写侧接线后自动生效**（登记于「当前限制与判据生效条件」节 · **不留 v2**）。
- **FR-109**：`with_allowlist(extra_allowlist)` MUST 返回**浅克隆**（`copy.copy` · 存储容器
  不深拷贝 · 与上游 `checkpoint/base/__init__.py:743-751` 同构）；`extra_allowlist` 为空 ⇒
  MUST **返回 `self`**（上游同款早退）。
  ⚠️ **当前限制（第二轮 Q4 = A · 2026-12-07）**：freegraph **无 msgpack serde**（X-05 / X-12）
  ⇒ 本增量**只交付方法面**（浅克隆 + `self` 早退 + 携带清单），**无可观察的语义效果**；
  **允许清单的实际作用面由 B15F1 的序列化职责兑现**（I-7）；作用面落地后 SC-106 的
  语义判据**自动生效**（**不留 v2**）。⚠️ **MUST NOT** 为本增量制造「假效果」。
- **FR-110**：`MemorySaver` MUST NOT 解释 `finished` 语义 —— 通道 `checkpoint()` 产出的载荷
  （`(value, finished)` / `(seen, finished)` / `seen` / `_MISSING`）MUST **原样存取**，
  取回后与写入值 `==` 相等（B5F1 契约 §8.1–§8.7 的冻结形状）。
- **FR-111**：`get_tuple().scheduler["channel_versions"]` MUST 与写入时的
  `SchedulerState.channel_versions` **逐 key 相等**（版本位上游形状
  `pregel/_algo.py:338-339` 核实登记）；MUST NOT 引入第二套版本口径（沿用 SC-004 / 裁定 4）。
- **FR-112**：`finished` 位的**语义消费**（defer 兑现的门）MUST NOT 在本增量实现 —— 归
  **B28F1**；本 feature MUST NOT 新增任何 `finished` 相关的公开查询面。
- **FR-113**：`_DeltaSnapshot` MUST 是**单字段冻结数据类**（`value`）· **住 L1**
  `freegraph.contracts`（L3 / L4 均只依赖 L1 ⇒ 唯一合规落点）· **纯数据**（可 JSON 序列化）·
  **下划线前缀** ⇒ **不进任何 `__all__`**；MUST NOT 引入第三方依赖。
- **FR-114**：DeltaChannel 回放原语 MUST 是 **L4 纯数据实现**（同构
  `langgraph/channels/delta.py:139-157`：祖先写入旧→新**一次** `reducer` 调用；
  `Overwrite` 作重置点，只回放到其后的写入）；reducer MUST 由**调用方以参数传入**
  ⇒ MUST NOT import L2。
- **FR-115**：DeltaChannel 的**写侧时机**（`snapshot_frequency` /
  `DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT` 双触发 · `pregel/_checkpoint.py:50-79`）与
  **通道对 `_DeltaSnapshot` blob 的识别**（`channels/delta.py:133-134`）MUST NOT 在本增量实现
  —— 分别指名 **B7F1 余量 / B27F1** 与 **B5F1 补做**（跨层 / 跨 feature 缺口 · I-1）。
- **FR-116**：DeltaChannel 相关的全部上游 Beta 面锚点 MUST 登记**漂移重核实机制**
  （`channels/delta.py:29-37` · `checkpoint/base/__init__.py:611-618` · `:152-156` · `:65-67`）；
  上游换版本时 MUST 重新核实（DR-7 · 与 FR-035 同纪律）；已冻结的载荷形状 MUST NOT 因 Beta 而裁剪。
- **FR-117**：L1 `Checkpointer` 十三法的返回类型 MUST 由 `Any` 收紧为增量裁定 17 表中的具体
  形状；MUST 以 `from __future__ import annotations` + `TYPE_CHECKING` 守卫实现
  ⇒ MUST NOT 运行期 import L4；MUST 与 `tests/contracts/test_protocols.py` **同批**更新。
- **FR-118**：收紧 MUST 是**只收紧 / 等价**（调用方零破坏）；`MemorySaver` 的**构造签名与
  `freegraph.persistence.__all__` MUST 零变更**（不新增公开符号）。
- **FR-119**：差分测试 MUST 双层对跑：① **saver 级**（同一操作序列在 freegraph `MemorySaver`
  与上游 `InMemorySaver` 两侧跑 ⇒ 十三法逐项对拍）；② **图级**（挂 checkpointer 的图跑完 ⇒
  `get_state` / 历史 / 恢复对拍）。判词 MUST 按实现来源分流：甲档 ⇒ **SAME**；
  乙档三法 ⇒ **`DIFF · 上游无实现`**（MUST NOT 记假 SAME）+ 契约断言单测。
  判词三态（`SAME` / `STRICTER` / `DIFF`）· 判定表固化 · CI 钉 `langgraph==1.2.11` ·
  上游缺席 ⇒ **skip**（不是 fail）。
- **FR-120**：零依赖红线 MUST 不破 —— 真实现路径零第三方 import（AST / `sys.modules` 门禁 ·
  `dependencies = []` 不变 · 与 B5F1 FR-107 / B7F1 FR-040 ② 同口径 · 宪法 v1.7.0 / v1.17.0
  「缺组件不 pip」）；`src/freegraph/persistence/**` MUST 只 import **L1 + 标准库**（G25）。

---

### 增量 SC-101…SC-112

- **SC-101**：`MemorySaver` 中 `raise NotImplementedError` 的出现次数 == **0**；
  十三方法逐个可调用且返回类型符合 FR-117 表（`isinstance(MemorySaver(), Checkpointer) is True`）。
- **SC-102**：`delete_for_runs` 后：归属被删 run 的快照数 == 0、其 pending writes 数 == 0；
  **其它 run / 线程的快照逐字节不变**；重复调用抛异常次数 == 0。
- **SC-103**：`copy_thread` 后：目标线程的快照数 == 源线程快照数、**父链逐环相等**、
  pending writes **逐项相等**；目标线程的 `get_delta_channel_history` 能取到与源线程
  **同形**的 `{writes, seed?}`（完整父链的可观察后果）；源线程复制后仍可继续写入且不串扰；
  **`source == target` 时快照数变化 == 0、异常抛出次数 == 0**（X-13 的无操作语义）。
- **SC-104**：`prune(strategy="keep_latest")` 后每线程快照数 == 1；`prune(strategy="delete")`
  后快照数 == 0；悬挂写入数 == 0；非法 `strategy` 抛 `ValueError` 的比率 == 100%；
  `scheduler["delta_channels"]` **非空**的线程被**跳过**（快照数不变）的比率 == 100%；
  **该键缺席**的线程被跳过（快照数不变）的比率 == 100%；
  **静默裁剪导致的 delta 数据丢失事件数 == 0**。
- **SC-105**：`get_delta_channel_history` 的返回形状与上游**逐字段一致**：
  `writes` 顺序 == 上游同序列的顺序；`seed` 缺省的通道**不出现** `seed` 键（不是 `None`）；
  空 `channels` ⇒ `{}`；分叉线程只走**在路径上**的祖先。
  ⚠️ **当前限制（第二轮 Q4 = A）**：写侧未接线前本条只验**形状**、**不验 `seed` 的值**
  （`seed` 恒缺省）；`seed` 值判据在 I-1 接线后自动生效。
- **SC-106**：`with_allowlist([])` 返回 **`self`**（`is` 同一对象）；
  `with_allowlist([("x",)])` 返回**不同对象**且其存储容器与原实例**共享**（浅克隆语义）。
  ⚠️ **当前限制（第二轮 Q4 = A）**：本条只测**上述三项**（`self` 早退 / 不同对象 / 容器共享）；
  允许清单的**语义效果**由 **B15F1** 兑现（I-7 · X-12），落地后语义判据自动生效；
  本增量**制造假效果的数量 MUST == 0**。
- **SC-107**：AfterFinish 载荷往返相等率 == **100%**：`LastValueAfterFinish` 的
  `(value, finished)` 与 `NamedBarrierValueAfterFinish` 的 `(seen, finished)` 经
  `put` → `get_tuple` 后 `==` 原载荷；`finished` 位在往返中被改写的次数 == 0；
  `MemorySaver` 对载荷的解释分支数 == 0（不解释 `finished`）。
- **SC-108**：`get_tuple().scheduler["channel_versions"]` 与调度器版本的差异 key 数 == 0
  （沿用 SC-004）；`finished` 相关公开符号新增数 == 0。
- **SC-109**：`_DeltaSnapshot` 的公开字段数 == 1（`value`）；它出现在 `freegraph.__all__` /
  `freegraph.contracts.__all__` / `freegraph.persistence.__all__` 中的次数 == **0**；
  其可 JSON 序列化性断言通过。
- **SC-110**：十三法返回类型中 `Any` 的出现次数 == **0**；
  `src/freegraph/contracts/protocols.py` 的运行期第三方 import 数 == 0；
  `tests/contracts/test_protocols.py` 的十三方法集断言恒绿；
  `from freegraph.contracts import Checkpointer` 在**未安装 L4** 的情形下可 import（`TYPE_CHECKING` 守卫生效）。
- **SC-111**：差分双层对跑的场景全部落 `tests/differential/`；甲档判词 == SAME 的比率 == 100%；
  乙档三法判词 == `DIFF · 上游无实现` 的场景数 >= 3；**假 SAME 数 == 0**；
  上游缺席时 skip 率 == 100%（不是 fail）。
- **SC-112**：依赖树新增第三方包数 == 0；环境变量读取点 == 0；出站调用点 == 0；
  G25 对 `src/freegraph/persistence/**` 判绿；`SqliteSaver` 改动行数 == **0**；
  `MemorySaver` 构造签名与 `__all__` 差异 == 0；新增门禁编号数 == 0。

---

### 增量偏离登记（X-09…X-13 · 接 X-08）

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| **X-09** | 破「上游同构」判据（自研） | 上游 `InMemorySaver` **未覆写** `delete_for_runs` / `copy_thread` / `prune`（基类 `raise NotImplementedError` · `base/__init__.py:355/374/398`），freegraph 给**真实现** | v1.0 圆满定义第 3 条「数据可导出、可被调用」；上游 docstring 已给语义规格（含 `DeltaChannel` 三条安全策略）⇒ 有设计依据；与上游一致地抛异常 = COMPAT 功能域 D 行永不销账 | **增量裁定 14（2026-12-07 Q1 = A）+ 宪法 v1.8.0 追认**；判词登记 `DIFF · 上游无实现`（**非「更严」** · 上游是能力缺位） |
| **X-10** | 更明确的失败信号 | `delete_for_runs` / `copy_thread` 的非 `str` 参数 ⇒ `TypeError`；`prune` 的非法 `strategy` ⇒ `ValueError`（上游无类型校验） | 与 X-03 / X-07 同源：显式失败优于静默；**不放宽**任何既有判据 | 本 feature · B15F1 知情 |
| **X-11** | 自研区（载体差异） | `get_delta_channel_history` 读 freegraph 的**稀疏状态 `values`**，而非上游的 `tup.checkpoint["channel_values"]`（freegraph 无该字段） | 返回契约逐字上游（`base/__init__.py:649-676`）；载体差异源于 `CheckpointTuple` 三字段冻结（裁定 3 / B10F1 契约 §2） | 本 feature · B15F1 知情 · B5F1 知情 |
| **X-12** | 自研区（零依赖约束） | `with_allowlist` 无 msgpack 允许清单可派生（上游 `:742-751` 走 `serde.with_msgpack_allowlist`）⇒ freegraph 取「浅克隆 + 携带清单」的语义等价形态 | 零第三方依赖（X-05 同源）；`self` 早退与浅克隆语义**逐字上游**；实际作用面属 B15F1 序列化职责 | 本 feature · **B15F1** 承接（I-7） |
| **X-13** | **freegraph 自创语义（上游无对位）** | `copy_thread(source, target)` 在 **`source == target`** 时取**无操作** —— 上游该方法恒抛 `NotImplementedError`（`base/__init__.py:374-396`）⇒ **走不到此分支** ⇒ 无上游对位行为可比 | **第二轮 Q3 = A**：字面自复制 ⇒ 父链成环 / 快照翻倍 / 顺位 id 冲突；报错 ⇒ 与 FR-105 已锁定的**幂等**纪律冲突且把无害误用变硬失败；无操作与「`source` 不存在 ⇒ 无操作」**对称** | 本 feature · 判词 **`DIFF · 上游无对位`**（**MUST NOT** 记 SAME · 原则 VIII 证据纪律）· B15F1 知情 |

### 增量 Upstream Parity 补充（P-22…P-30 · 接 P-21）

| # | 语义点 | 上游实现（`langgraph 1.2.11` · 路径:行号） | freegraph 口径 | 关系 |
|---|---|---|---|---|
| P-22 | `config_specs` 缺省 | `checkpoint/base/__init__.py:241-248`（`return []`） | 维持 `return []`（`memory.py:397-400`） | **SAME** |
| P-23 | `get` 委托 `get_tuple` | `checkpoint/base/__init__.py:250-258` | 委托 + 未命中 `None` | **SAME** |
| P-24 | `delete_for_runs` | `checkpoint/base/__init__.py:355-372`（docstring + `NotImplementedError`）· `memory/__init__.py` **未覆写** | **自研真实现**（FR-104） | **DIFF（X-09 · 含 X-10 STRICTER）** |
| P-25 | `copy_thread` | `checkpoint/base/__init__.py:374-396`（**完整父链**硬要求） | **自研真实现**（FR-105 · 同线程无操作） | **DIFF（X-09 / X-13 · 含 X-10 STRICTER）** |
| P-26 | `prune` | `checkpoint/base/__init__.py:398-439`（两策略 + 三条 `DeltaChannel` 安全策略） | **自研真实现**（FR-106 / FR-107 · 取第三条安全策略） | **DIFF（X-09 · 含 X-10 STRICTER）** |
| P-27 | `get_delta_channel_history` 返回契约 | `checkpoint/base/__init__.py:607-676`（Beta `:611-618`）· `DeltaChannelHistory` `:150-182` | 逐字同构 + freegraph 载体差异 | **SAME**（载体差异 → **X-11**） |
| P-28 | `with_allowlist` 浅克隆 | `checkpoint/base/__init__.py:742-751` | `self` 早退 + `copy.copy` 浅克隆 | **SAME**（serde 差异 → **X-12**） |
| P-29 | `finish()` 驱动版本推进 | `pregel/_algo.py:335-343`（`:338` 判定 · `:339` 赋值） | B7F1 已交付；本增量只核实 + 往返断言（FR-111） | **SAME** |
| P-30 | `_DeltaSnapshot` blob 的写入方 | `pregel/_checkpoint.py:201`（`create_checkpoint` 内 · **不在 saver**）· 触发 `:50-79` · `DeltaChannel.checkpoint()` 恒 `MISSING` `channels/delta.py:193-202` | B14F1 交付 ①读侧 ②blob 载体 ③回放原语；④写侧时机 ⑤通道识别指名 v1 owner（裁定 16） | **DIFF（跨层缺口 · I-1）** |

### 增量差分场景（D-16…D-27 · 接 D-15 · 落 `tests/differential/`）

> 上游缺席 ⇒ **skip**（沿用「缺席即 skip」纪律）；CI 钉 `langgraph==1.2.11`。
> ⚠️ 判词分流：甲档（P-22 / P-23 / P-27 / P-28）⇒ **SAME**；乙档（P-24 / P-25 / P-26）⇒
> **`DIFF · 上游无实现`**（**MUST NOT** 记 SAME）。

| # | 层 | 场景 | 断言 | 判词 |
|---|---|---|---|---|
| D-16 | saver | `config_specs` 两侧取值 | 均为 `[]` | SAME |
| D-17 | saver | `get` 命中 / 未命中 | 未命中均 `None`；命中侧形状各自对位 | SAME |
| D-18 | saver | `get_delta_channel_history` 空 `channels` | 均 `{}` | SAME |
| D-19 | saver | `get_delta_channel_history` 有通道 · 无祖先值 | `{'c': {'writes': [...]}}` · **无 `seed` 键**（非 `None`）· ⚠️ **形状对拍、非值对拍**（写侧未接线 ⇒ `seed` 恒缺省 · 第二轮 Q4） | SAME（形状） |
| D-20 | saver | `with_allowlist([])` 同一性 | freegraph `is self`；上游按 serde 判定 · ⚠️ **只验方法面**（语义效果归 B15F1 · 第二轮 Q4） | SAME（形态） |
| D-21 | saver | `delete_for_runs` 双侧行为 | 上游 **`NotImplementedError`**；freegraph 成功删除 | **DIFF（X-09）** |
| D-22 | saver | `copy_thread` 双侧行为 | 上游 **`NotImplementedError`**；freegraph 复制**完整父链** | **DIFF（X-09）** |
| D-22′ | saver | `copy_thread(source, source)` **同线程分支** | 上游 **走不到此分支**（恒抛）；freegraph **无操作**（幂等 · 快照数不变） | **DIFF · 上游无对位（X-13）** |
| D-23 | saver | `prune` 双侧行为 | 上游 **`NotImplementedError`**；freegraph 两策略生效 + `DeltaChannel` 线程跳过 | **DIFF（X-09）** |
| D-24 | saver | `finished` 载荷往返 | `put` → `get_tuple` 后 `==` 原载荷；`finished` 改写次数 == 0 | SAME（自证 · 上游无对位通道） |
| D-25 | 图 | 挂 saver 跑完 + `get_state` / 历史 / 恢复 | 沿用 D-01…D-15 口径（回归不破坏） | SAME |
| D-26 | 图 | `_DeltaSnapshot` 往返（①②③ 可交付面） | blob 载体可 JSON 序列化 + 回放原语重建值相等；**写侧时机不在本增量** | DIFF（跨层缺口 · I-1） |
| D-27 | saver | 零依赖门禁 | `src/freegraph/persistence/**` 的第三方 import 数 == 0 | SAME（门禁） |

---

### 增量当前限制与判据生效条件（2026-12-07 第二轮 Q4 = A · **每条都有 v1 生效条件 · 不留 v2**）

> **根因同一**：DeltaChannel / 允许清单的**写侧数据载体尚未接线**。本增量交付的是
> **读侧 + 方法面**；下列判据在写侧接线后 **自动生效**，MUST NOT 被读作「永久能力缺口」。

| # | 当前限制（本增量的可验边界） | 生效条件（v1 owner） | 接线后自动生效的判据 |
|---|---|---|---|
| **L-1** | `get_delta_channel_history` 的 **`seed` 恒缺省** —— `DeltaChannel.checkpoint()` 恒 `_MISSING`（值不进 `snapshot.values`）且 `_DeltaSnapshot` blob 的写入不在 saver 内 | **B7F1 余量 / B27F1**（写侧时机 · I-1）+ **B5F1 补做**（通道识别 blob · FR-115 ⑤） | SC-105 的 **`seed` 值判据** · D-19 升级为**值对拍** |
| **L-2** | `with_allowlist` **无可观察语义效果**（freegraph 无 msgpack serde · 允许清单不影响 `MemorySaver` 可观察面）· ⚠️ **生效注记（2026-12-08 · B15F1 增量回填）**：作用面**已由 B15F1 兑现**——`SqliteSaver` 侧 JSON serde「序列化门禁」等价语义（清单内 `_DeltaSnapshot` 判别键编码落盘 · 清单外不可表达形态 `put` 时显式失败 + 零写入 · 纯 JSON 集恒可序列化）⇒ **SC-106 语义判据自动生效**（判据形式见 `specs/b15f1-sqlite-saver-state-history/spec.md` 增量节 SC-106 / 裁定 16）；`MemorySaver` 侧无序列化面（H-8 零改动 · 门禁仅 Sqlite 侧 · B15F1 research D-26） | **B15F1**（序列化职责 · I-7 · X-12）· ✅ **已生效（2026-12-08）** | SC-106 的**语义判据**（允许清单真的约束可序列化载荷集）· ✅ **已激活** |
| **L-3** | `prune` 的 DeltaChannel 跳过依赖 `scheduler["delta_channels"]` 键 —— **该键缺席时按保守缺省跳过整个线程** | **B7F1 余量 / B27F1**（写入方 · I-10 · 第二轮 Q1） | SC-104 的**逐线程精确跳过**判据（缺席时的「整体跳过」退化为精确判定） |
| **L-4** | `delete_for_runs` 依赖 `metadata["run_id"]` —— **freegraph 运行期当前不写该键** ⇒ 能力面可用但无真实数据可删 | **B16F1**（`run_id` 运行期填充 · I-6） | SC-102 的**真实运行数据删除**判据（当前测试用**手工构造** `metadata` 验证能力面） |

**纪律**：① 上表**每行都有 v1 owner**（B7F1 / B27F1 / B15F1 / B16F1）⇒ **没有「留给 v2」的 runtime 项**；
② 本增量**MUST NOT** 为凑判据而越界实现写侧（会撞破第二轮 Q2 已拍板的层边界）；
③ **MUST NOT 制造假效果**（SC-106 明列「制造假效果的数量 == 0」）；
④ 接线方落地时 **MUST 核对本表**并把对应判据从「形状」升级为「值」（承接注记登记于 R-12）。

---

### 增量承接条款（本 feature ⇄ 外部 · 只接线 · 不新增门禁编号 · 不放宽判据）

| # | 方向 | 对方 | 动作 | 落点 |
|---|---|---|---|---|
| **I-1** | 本 feature → 外部 | **B5F1 补做 / B7F1 余量 / B27F1** | DeltaChannel 的**写侧时机**与**通道识别 blob**指名 v1 owner（跨层 / 跨 feature 缺口 · 裁定 16 ④⑤）—— ✅ **2026-12-15 B27F1 已交付**（写侧 = FR-029 双触发 + `_DeltaSnapshot` blob + 计数器账本 · owner 收敛 = **B27F1**（Q6 裁定 2026-12-14）· Sqlite serde 门禁边界登记见 COMPAT B15F1 行） | FR-115 · SC-109 · 回溯义务 R-3 |
| **I-2** | 本 feature → **B28F1** | `finished` 位的**语义消费**（defer 兑现的门） | 本增量只交付**存取**；消费面指名 B28F1（步 16） | FR-112 · SC-108 |
| **I-3** | 本 feature → **B15F1** | `SqliteSaver` 侧**同款十三法真实现** | 边界划清：本增量 `SqliteSaver` **零改动**；B15F1（步 10）照本增量的裁定 14 / 15 / 16 实现 Sqlite 侧 + `X-12` 的允许清单作用面 | SC-112 · FR-109 |
| **I-4** | 本 feature → **B30F1** | async 十法（`aget` / `aput` / … 真值 `:441,453,468,493,516,536,547,565,585,680` · 2026-12-07 重测订正） | 本增量**零 async 实现**；COMPAT :46 的「async 变体」**不销账** | 裁定 18 |
| **I-5** | 本 feature → **B27F1** | `checkpoint_ns`（`ns`）载体 | COMPAT 步 9 的「载荷加 `finished` / **`ns`**」中 **`ns` 不销账**；owner = B27F1（步 22）—— ✅ **2026-12-15 B27F1 已交付**（`_threads` 键 = `(thread_id, ns)` · D-04 结构判据） | 裁定 18 |
| **I-6** | 本 feature → **B16F1** | `run_id` 的**运行期填充** + `update_state(task_id=)` 行为 | 本增量只交付 `delete_for_runs` **能力面**（数据源 `metadata["run_id"]`）；COMPAT 功能域 D 行「缺 `task_id`」**不由本增量销账** | FR-104 · 裁定 18 |
| **I-7** | 本 feature → **B15F1** | `with_allowlist` 的**实际作用面**（序列化允许清单） | 本增量交付方法面 + 浅克隆语义；作用面属 B15F1 序列化职责 | FR-109 · X-12 |
| **I-8** | 本 feature ⇄ **B5F1** | B5F1 契约 §8.12 **I-8-3** 的**消费侧回填** | 「saver 存取集成 → B14F1」⇒ 改为「①②③ 已兑现 · ④⑤ 指名 v1 owner」 | FR-113…FR-115 · 回溯义务 R-3 |
| **I-9** | 本 feature → **B7F3** | `consume()` 运行期消费 | DR-3 余量 · 只登记 owner（⚠️ **2026-12-09 · B7F3 增量裁定 17 / L-6 回填**：`consume()` 运行期消费**仍为余量**——owner 保持 **B7F3 后续增量**（不改跨 feature 所有权 · 治理风险最小）· **生效条件 = B28F1（步 16 · `finished` 语义消费）给出消费口径后接线**，接线时与 B28F1 核对 `finished` / `consume()` 关系 · B7F3 增量 §6 L-6「不留死账」） | 裁定 18 |
| **I-10** | 本 feature → **B7F1 余量 / B27F1** | **`scheduler["delta_channels"]` 键的写入**（第二轮 Q1 = A） | L3 调度侧 MUST 把「本线程用到的 DeltaChannel 通道名集合」**加性写入** `metadata["scheduler"]`（**不改既有键**）；`MemorySaver` 只读；**写入方未接线时 `prune` 按保守缺省跳过该线程** ⇒ 不阻塞本增量验收 —— ✅ **2026-12-15 B27F1 已交付**（账本键写侧落地：L2 `SchedulerState.to_checkpoint` · 恒在键 · prune 跳过判定生效） | FR-107 · SC-104 · 裁定 14 第 5 条 |

---

### 增量回溯修订义务表（下一棒要更新的文件 · ⚠️ 本轮一律未动）

> **承接义务三条**（2026-12-06 B7F1 收官增量后现行）：
> ① 破冻结面的 feature MUST **同批扫描既有冻结断言**（B5F1 教训 **15 处 / 11 文件**）；
> ② MUST **同批同步** `harness/verification/<feature>/acceptance.py`（不挂 CI ⇒ 会腐烂 ·
> B7F1 教训 acceptance 腐烂 **7 类**）；
> ③ 引用公开面时按**现行口径**重读 —— 门面 **10** / 契约层 **27** / runtime **32** /
> COMPAT 机读段 **33** 行 · L1 协议**十三法**（`superstep.__all__` 与 `SchedulerState` 等
> 冻结面不动）。

| # | 文件 | 义务 | 时点 |
|---|---|---|---|
| **R-1** | `COMPAT.md` | **B14F1 行 :46 状态**（销账「`delete_for_runs` / `copy_thread` 真实现 + `prune` 等」；**async 不销**）· **串行步 9 :94**（状态更新）· **功能域 D 行 :249**（销账「`delete_for_runs` / `copy_thread` 真实现 + `prune` 等 5 方法」；**`task_id` 不销** · **async 不销** · **Store / Postgres 不销**）· ⚠️ **:279 的「2026-12-04 实测订正」行号列按 §0.1 回改**（订正错误登记）· **`Checkpointer` 机读行 :175** 的行号列同批回改（该文件**有**逐字 baseline 断言的是 `Store` 行 `:139-173`，`Checkpointer` 行**无** ⇒ 可改） | 实现轮同批 |
| **R-2** | `src/freegraph/contracts/protocols.py` | 十三法返回类型收紧（FR-117）+ `from __future__ import annotations` + `TYPE_CHECKING` 守卫 + docstring 内联行号按 §0.1 订正 | 实现轮同批 |
| **R-3** | `specs/b5f1-channels/contracts/channel-contract.md` §8.12 | **I-8-3 回填落实注记**（「saver 存取集成 → B14F1」⇒「①②③ 已兑现 · ④⑤ 指名 v1 owner」） | 实现轮同批 |
| **R-4** | `harness/verification/B14F1/acceptance.py` + `manual-verification.md` | **同批同步**（承接义务 ②）：新断言（SC-101…SC-112）+ 覆盖率基线处置 + **既有冻结断言扫描清单**（承接义务 ①：十三方法集断言 / **stub 存在性断言**（会变红）/ 计数断言 / 契约守卫） | 实现轮同批 |
| **R-5** | `src/freegraph/persistence/memory.py` | 实现落点（六 stub 移除 · 裁定 14 逐方法语义） | 实现轮 |
| **R-6** | `src/freegraph/contracts/_delta.py`（同层新模块 · **落点已拍板** · 不触碰 `types.py`） | `_DeltaSnapshot` 单字段冻结数据类（FR-113 · 住 L1 · 不进 `__all__`） | 实现轮 |
| **R-7** | `tests/contracts/test_protocols.py` | 十三方法集断言 / fixture 实现面 / 返回类型断言（`:196-198` · `:200-201` · `:256-260`）+ **`_protocol_methods` 反射路径与 `from __future__ import annotations` 的共存核实** | 实现轮同批 |
| **R-8** | `tests/differential/test_b14f1_checkpoint_parity.py` + `parity_probe.py` | D-16…D-27 落盘（saver 级对跑需扩展探针的可选字段 · **既有 15 场景行为与判词逐字不变**） | 实现轮 |
| **R-9** | `tests/` 零 import 门禁 | AST / `sys.modules` 门禁覆盖新增真实现路径（FR-120 · 与 B5F1 FR-107 / B7F1 FR-040 ② 同口径） | 实现轮同批 |
| **R-10** | `specs/b14f1-checkpointer-memory-saver/contracts/` | `checkpoint-persistence-contract.md` / `memory-saver-contract.md` / `upstream-parity.md` 的契约修订（P-22…P-30 · X-09…X-12 · 十三法载荷形状） | 实现轮同批 |
| **R-11** | `specs/b14f1-checkpointer-memory-saver/plan.md` + `tasks.md` | 增量任务化（本节的裁定 14…18 / FR-101…FR-120 / SC-101…SC-112 / R-1…R-11） | ✅ **已完成（2026-12-07 · plan 增量节 P14…P22 · tasks 增量 T090b…T128）** |
| **R-12** | 下游 feature 登记 | **B15F1**（I-3 / I-7 · Sqlite 侧边界 + 允许清单作用面 · **L-2 生效**）· **B28F1**（I-2 · `finished` 语义消费）· **B27F1**（I-5 · `ns` 载体 · **L-1 / L-3 生效**）· **B30F1**（I-4 · async）· **B16F1**（I-6 · `run_id` / `task_id` · **L-4 生效**）· **B7F1 余量**（I-1 / I-10 · DeltaChannel 写侧 + `delta_channels` 键 · **L-1 / L-3 生效**）· **B7F3**（I-9 · `consume()`）⇒「立项 / 补做时核对承接 + **核对「当前限制与判据生效条件」表**」注记 + `harness/features/README.md` 登记 + 对应提示词初稿承接注记（⚠️ 2026-12-09 · B7F3 增量侧状态同步：I-9 仍余量 · owner 保持 B7F3 后续增量 · 生效条件 = B28F1 口径 · B7F3 增量 §6 L-6「不留死账」） | 实现轮同批 |
| **R-13** | `harness/proposals/立项书.md` | §4.6 defer 行（:341 四方回溯清单）的 `finished` 位**存取侧已交付**注记 | 实现轮同批 |

### 增量完成判据（本 feature 的 Done）

1. `MemorySaver` 的十三法**无一 stub**，逐方法有上游锚点（`langgraph 1.2.11` + `路径:行号`）；
2. `finished` 载荷**往返相等**（SC-107 · 100%）+ 版本位逐 key 相等（SC-108）；
3. DeltaChannel 快照面 ①②③ 交付、④⑤ 指名 v1 owner（SC-109 · I-1）；
4. 十三法 `Any` 占位清零 + `TYPE_CHECKING` 守卫生效 + 构造 / 导出面零变更（SC-110）；
   `get` 返回 **`StateSnapshot | None`**（第二轮 Q2 订正 · 非 `StateDict`）；
5. 差分双层对跑落盘、**假 SAME 数 == 0**（SC-111）；`X-13` 的同线程分支判词 ==
   `DIFF · 上游无对位`（**MUST NOT** 记 SAME）；
6. `prune` 的 DeltaChannel 跳过按 `scheduler["delta_channels"]` 判定、**键缺席 ⇒ 整体跳过**
   （第二轮 Q1 = A · SC-104 · 静默丢失事件数 == 0）；
7. 零依赖红线不破 + `SqliteSaver` 零改动 + async 零实现（SC-112）；
8. **「当前限制与判据生效条件」L-1…L-4 全部登记且各有 v1 owner**（第二轮 Q4 = A）；
9. **回溯义务 R-1…R-13 全部登记且无「留给 v2」的 runtime 项**。

### 下一步

> ✅ **文档链已完成（2026-12-07）**：spec 增量节 → `plan.md` 增量节（P14a…P22 · IR-1…IR-8）
> → `tasks.md` 增量任务（**T090b…T128** · Phase 10…18）→ `research.md` §5（D-21…D-30）
> → `data-model.md` §8（EM-14…EM-16 · I-20…I-25）→ `contracts/` §12 / §13 →
> `quickstart.md` §16–§21。
>
> ✅ **实现已完成（2026-12-07 · `/speckit.implement` 全量跑完 T090b…T128）**：
> `src/` / `tests/` / `COMPAT.md` / 下游登记落点已同批落地（R-1…R-13 兑现 ·
> 证据与追认见 `harness/verification/B14F1/manual-verification.md` 增量段）。
> 全量回归 **3007 passed / 12 skipped**（skip 数未增加）· acceptance **67 条断言
> 全过** · 判词分流假 SAME == 0。
>
> ✅ **发起者追认已落盘（宪法 v1.9.0 ③ · 合入前 BLOCKING 已解除）**：
> `harness/verification/B14F1/manual-verification.md` 增量段「发起者追认」节
> （**T119** · 发起者 2026-12-07 会话授权 · 覆盖四处：**IR-2** L1 返回类型收紧
> （含 `CheckpointTupleShape` 实现订正 · 沙箱实测 + 会话拍板方案 A）·
> **IR-3 / X-09** 三法自研 · **IR-4 / X-13** 自创语义）。

---

> **承接注记（2026-12-20 · B15F1 通用 duck-typed 序列化增量 · 承接-8）**：
> B15F1 增量（`TypeCodec` / `with_registered_types` · 通用 duck-typed 持久化序列化）**未触碰
> 本 feature 任何判据** —— ① `MemorySaver` **零改动**（H-8 · 仍 `copy.deepcopy` · 不承担序列化 ·
> 已登记类型在内存后端本就可 deepcopy 流转）；② `with_allowlist` 方法面与语义**逐字不变**
> （B15F1 裁定 23 · 新登记机制与 allowlist **并行正交** · 不制造假效果 · SC-106 判据不变）。
> 详见 `specs/b15f1-sqlite-saver-state-history/spec.md` 增量节（2026-12-20）承接-8。

---

## 2026-12-21 B14F1 增量：CheckpointTupleShape 只读属性类型兼容修正

> **增量目标**：修复 L1 私有形状镜像 `CheckpointTupleShape` 与 L4 frozen dataclass
> `CheckpointTuple` 的**静态类型不兼容**，使 `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver`
> 在**静态类型层面**真正满足公开协议 `Checkpointer`（下游 freechain 可移除
> `cast("Checkpointer", ...)` 绕行 · 合其 AGENTS.md Q27「不允许临时适配层/绕行」纪律）。
>
> **性质**：**类型契约 patch —— 运行期零行为变化**（`isinstance` 结构判定 / 图执行 / 持久化
> 全部已正常；缺陷仅在公开类型契约层）。本轮**只修 spec**；`src/` / `tests/` / `COMPAT.md` /
> `plan.md` / `tasks.md` / 下游 spec 的同步属实现轮义务（见本节「增量回溯修订义务表」）。
>
> **规范性来源**：本节（增量裁定 19… · 增量 FR-121… · 增量 SC-113… · **R-14…** 回溯义务）。
> 既有全部条文（裁定 1…18 · FR-001…FR-035 / FR-101…FR-120 · SC-001…SC-025 / SC-101…SC-112 ·
> P-01…P-30 · X-01…X-13 · I-1…I-10 · R-1…R-13 · L-1…L-4）**全部保留**（拆分而不删）。

### 增量 §0 · 缺陷证据与根因（2026-12-21 实测 · freegraph 本仓库）

**根因**：`CheckpointTupleShape` 的三成员（`snapshot` / `pending_writes` / `scheduler`）当前按
**可变变量**声明（`src/freegraph/contracts/_checkpoint_tuple.py:60-67` · 缺省即可变成员语义）；
而 L4 `CheckpointTuple` 是 `@dataclass(frozen=True, slots=True)`
（`src/freegraph/persistence/_types.py:26-44`）—— frozen dataclass 的字段是**只读属性**。
mypy 结构性检查要求 Protocol 的可变成员必须可写 ⇒ `CheckpointTuple` **不满足**
`CheckpointTupleShape`。

**故障传导链**（全部实测锚点）：

| # | 症状 | 锚点 |
|---|---|---|
| 1 | `SqliteSaver.get_tuple` / `aget_tuple` 返回 `CheckpointTuple \| None`、`list` 返回 `Iterator[CheckpointTuple]` ⇒ 与协议返回 `CheckpointTupleShape` 冲突 | `src/freegraph/persistence/sqlite.py:339,1053` · `src/freegraph/contracts/protocols.py:173,175,212,221` |
| 2 | `SqliteSaver.with_allowlist` 返回 `SqliteSaver`，而 `SqliteSaver` 因症状 1 静态不满足 `Checkpointer` ⇒ 连带与协议 `with_allowlist -> Checkpointer` 冲突 | `src/freegraph/contracts/protocols.py:204-206` |
| 3 | ⇒ `SqliteSaver` / `AsyncSqliteSaver` **静态**不满足 `Checkpointer`；下游 freechain `create_agent(checkpointer=SqliteSaver(...))` 触发 mypy 报错，现有测试只能 `cast("Checkpointer", ...)` 绕行 | `../freechain/tests/test_persistence.py:38,127` · freechain AGENTS.md Q27 / Q28 / Q38（依赖下限 `freegraph>=0.0.6,<0.1`） |

**运行期影响：零** —— `isinstance(saver, Checkpointer)` / 图执行 / 持久化全部正常
（协议为 `runtime_checkable` 且只判方法名存在性 · Python 注解不参与运行期结构判定）。
缺陷**仅存在于公开类型契约层**。

**既有文档矛盾（实现轮订正对象）**：`_checkpoint_tuple.py` 模块 docstring 称 L4 载体
「**结构化地满足**本镜像」（`src/freegraph/contracts/_checkpoint_tuple.py:24-25`）——
在 mypy 口径下该表述**不成立**（只读 vs 可变）⇒ 实现轮 MUST 订正该表述并记录根因
（回溯义务 · 见义务表）。

**已验证修法（mypy 夹具 · 2026-12-21）**：把镜像三成员改为**只读 `@property`** 声明后，
`@dataclass(frozen=True, slots=True)` 的 `CheckpointTuple` 可满足该 Protocol：

```python
class CheckpointTupleShape(Protocol):
    @property
    def snapshot(self) -> StateSnapshot: ...
    @property
    def pending_writes(self) -> tuple[tuple[str, str, Any], ...]: ...
    @property
    def scheduler(self) -> dict[str, Any]: ...
```

### 增量裁定 19 · 镜像三成员改只读 `@property`（增量 Q1 = A · 类型契约 patch）

**锁定**：`CheckpointTupleShape` 的三成员 MUST 由可变变量声明改为**只读 `@property`**
声明（typing-only Protocol 调整）。备选 B（修改 `Checkpointer` 返回类型引用，如退回
`Any` 或直接引用 L4 具名载体）**否决** —— 触及 L1/L4 分层与 G25 门禁、且与增量裁定 17
「返回类型收紧」结论相悖。

**零改动面逐条锁定**（方案 A 全部既有约束保留 · 本轮只改成员声明形态）：

| 项 | 判据 |
|---|---|
| `CheckpointTupleShape` 定位 | 仍为 L1 **typing-only** Protocol · **非** `runtime_checkable` · **不进任何 `__all__`**（契约层 27 符号不变 · 裁定 17 冻结面纪律） |
| L4 载体 `CheckpointTuple` | **零改动** —— `frozen=True, slots=True` 语义不变 · 仍是唯一运行期载体（裁定 3 / 17） |
| `Checkpointer` 十三法签名 | **零改动** —— `get_tuple` / `list` / `aget_tuple` / `alist` 的返回类型仍引用 `CheckpointTupleShape`（**不**放宽 / **不**删除既有静态返回类型收紧 · 增量裁定 17 / FR-117 结论保留） |
| 分层 | **零** L1 → L4 import（G25 门禁不变 · `protocols.py` 仍 L1 → L1 运行期导入镜像） |
| 运行期注解解析冻结面 | 只读 `@property` 仍是可运行期解析的注解 ⇒ `get_type_hints` 路径与协议结构断言（`test_architecture.py::TestPublicSymbolAnnotations` · `test_protocols.py::TestAnnotationStructureFallback`）**MUST NOT** 被破坏 |
| 运行期行为 | **零变化** —— 不新增运行期载体 · `isinstance` 结构判定 / 持久化 / 图执行全部不变（SC-112 口径延续） |

**已知连带影响（实现轮 MUST 同批处置 · 判据强度 MUST NOT 弱于原断言 · 宪法 v1.14.0）**：
既有测试 `tests/contracts/test_protocols.py::TestIncrement20261207::test_shape_mirror_matches_l4_carrier_fields`
（`:701-720`）经 `CheckpointTupleShape.__annotations__` 读镜像字段集并断言
「镜像字段集 == L4 dataclass 字段集 == `{snapshot, pending_writes, scheduler}`」；
改为 `@property` 声明后该类的 `__annotations__` 变**空** ⇒ 该测试**会变红** ⇒ 实现轮
MUST 同批把镜像字段获取方式改为从类字典识别 `property` 成员（或等价方式），
**断言语义与强度逐字保留**（恰 3 字段 · 同名 · 与 L4 载体一致）。

### 增量裁定 20 · 静态回归门禁载体（增量 Q2 = A · 4 点验收范围补充）

**锁定**：复用既有 `TestStaticTypeCheck` 的 mypy 夹具机制做**最小闭环**；**不**新增门禁编号、
**不**放宽任何既有判据；零第三方**运行时**依赖（mypy 仅 dev）。否决项：选项 B（只加夹具不动
依赖 ⇒ CI 中恒 skip = 纸面判据）；选项 C（仅人工记录 ⇒ 与宪法 v1.11.0「判据级追溯」相悖）。

**四层锁定（发起者 2026-12-21 验收范围补充 · 逐条锁定）**：

1. **依赖组**：`[dependency-groups] dev` 增加 `mypy` —— 纪律三条与既有 dev 组同款：
   不是 extra ⇒ 不进 `Requires-Dist` ⇒ 基础安装闭包仍为空集（宪法 G3 / v1.7.0）；
   不进发行包 ⇒ 发行纯度门禁（`harness/scripts/check_dist_purity.py`）不受影响；
   CI 已执行 `uv pip install --python .venv --group dev`（`.github/workflows/ci.yml:88`）
   ⇒ **自动生效** · workflow 零改动。
2. **新增真实载体静态夹具**：覆盖面 = ① `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver`
   静态可赋给 `Checkpointer`；② `CheckpointTuple` 静态可赋给 `CheckpointTupleShape`
   （含 `get_tuple` / `list` / `aget_tuple` / `alist` 返回值的消费点与 `with_allowlist` 链）。
   **判据命令** = `MYPYPATH=src mypy --strict --follow-imports=silent --cache-dir=<独立临时目录> <夹具>`
   （2026-12-21 验证：`--follow-imports=silent` 能隔离无关存量源码报错 ⇒ 判定域 = 夹具本体；
   **独立 `--cache-dir` 是判据的一部分** —— mypy 增量缓存串扰已实证（负对照假报 Success ·
   research **D-34** / plan **K-17**）；CI fresh checkout 天然免疫，本机 / 用例 MUST 隔离）。
   夹具落点 MUST NOT 违反 G2（`tests/contracts/**` 内部 import 档）：置于其扫描目录之外、
   或沿用 `importlib` 动态导入先例（`test_shape_mirror_matches_l4_carrier_fields`）——
   落点由 plan 轮定。
3. **既有夹具同批修复（启用前置 · MUST NOT 写永久红 CI）**：实测确认
   `tests/contracts/fixtures/external_impl.py` 现行注解**不满足** `mypy --strict`（下表清单 ·
   2026-12-21 逐条核实）⇒ dev 组加入 mypy 使 `test_mypy_strict_accepts_the_fixture`
   **由恒 skip 转真跑**时必红 ⇒ 夹具修复与门禁启用 MUST **同一任务同批**；该用例同批加
   `--follow-imports=silent`（与第 2 条同 purpose：隔离存量源码报错）。修复纪律：注解修复
   MUST NOT 弱于原意（以协议签名为准 · 宪法 v1.14.0「替换不弱于原断言」同款精神）。

   | 实测缺陷（2026-12-21 · `external_impl.py`） | 位置 |
   |---|---|
   | B30F1 async 十法全部缺参数/返回注解（`disallow_untyped_defs` 必错） | `:133-144` |
   | Store async 六法全部缺注解 | `:219-230` |
   | `get_next_version` 注解 `-> int` 而实现 `return str(next_version)` | `:85-92` |
   | `put` 注解 `-> RunConfig` 而实现 `return None` | `:53-58` |
   | `delete_for_runs` / `copy_thread` 引用未定义属性 `self._runs` / `self._threads` | `:79,84` |

   > ⚠️ **清单增补注记（2026-12-21 · analyze 轮）**：上表 5 类为裁定时点的初始清单；其后实测
   > **增补 2 类**（`external_impl.py:46` / `:51` 实现-注解不符 —— `get_tuple` 实现返回
   > `dict | None` · `list` 实现返回 `list[str]`，均与已冻结注解冲突）⇒ 实现轮的**全量执行清单
   > MUST 以 research **D-37** 为准（**7 类 · 22 错**）；本表保留为历史记录（拆分而不删）。

4. **CI 可用性加固（采纳）**：用例在 CI 环境（`CI` / `GITHUB_ACTIONS` 环境变量置位）下
   MUST 断言 **mypy 可导入** ⇒ 缺失即**失败**（非 skip）⇒ dev 组将来误删 `mypy` 时 CI
   立刻变红可见，判据不悄然退化为恒 skip（与 acceptance 腐烂教训同源 · 承接义务 ②）；
   非 CI 环境维持「mypy 未装 ⇒ skip」既有纪律。

### 增量 FR-121…FR-124

> 编号紧接 FR-120；裁定编号紧接裁定 19。

- **FR-121**：`CheckpointTupleShape` 三成员 MUST 为**只读 `@property`** 声明（typing-only）；
  MUST 保持非 `runtime_checkable`、MUST NOT 进任何 `__all__`（契约层 27 不变）；L4
  `CheckpointTuple` MUST 零改动（`frozen=True, slots=True` 语义不变 · 仍是唯一运行期载体）；
  MUST NOT 引入 L1 → L4 import（G25）；`CheckpointTuple` MUST 静态可赋给
  `CheckpointTupleShape`（结构兼容成立）。
- **FR-122**：`Checkpointer` 十三法签名 MUST 零改动；`get_tuple` / `list` / `aget_tuple` /
  `alist` 的返回类型 MUST 继续引用 `CheckpointTupleShape`（MUST NOT 放宽 / 删除既有静态返回
  类型收紧 · 增量裁定 17 / FR-117 结论保留）；`MemorySaver` / `SqliteSaver` /
  `AsyncSqliteSaver` MUST 在 FR-123 门禁下静态通过 `Checkpointer` 可赋值（含
  `with_allowlist -> Checkpointer` 的链式冲突消除）。
- **FR-123**：静态回归门禁 MUST 按裁定 20 四层落地：dev 组加 `mypy`（仅 dev · 不进
  `Requires-Dist` · 不进发行包）；新增夹具覆盖三真实 saver → `Checkpointer` 与
  `CheckpointTuple` → `CheckpointTupleShape`；判据命令 MUST 为
  `MYPYPATH=src mypy --strict --follow-imports=silent --cache-dir=<独立临时目录> <夹具>`
  （缓存隔离依据 = research **D-34** · 缓存串扰已实证）；CI 环境 MUST 断言 mypy
  可导入（缺失 ⇒ 失败）；非 CI 无 mypy ⇒ skip（既有纪律保留）；夹具落点 MUST NOT 违反 G2。
- **FR-124**：门禁启用 MUST 与两处既有修复**同批**（MUST NOT 写永久红 CI）：①
  `external_impl.py` 注解修复（裁定 20 第 3 条缺陷清单 · 语义不弱于原意）；②
  `test_mypy_strict_accepts_the_fixture` 加 `--follow-imports=silent`；③
  `test_shape_mirror_matches_l4_carrier_fields` 的镜像字段获取改为 property 识别
  （裁定 19 已知连带影响 · 断言强度 MUST NOT 弱于原断言 · 宪法 v1.14.0）。

### 增量 SC-113…SC-115

- **SC-113**：门禁（dev 组安装环境 / CI）下，`MemorySaver` / `SqliteSaver` /
  `AsyncSqliteSaver` → `Checkpointer` 与 `CheckpointTuple` → `CheckpointTupleShape` 的
  mypy 报错数 == **0**；本 patch 发布后下游 freechain 的 `cast("Checkpointer", ...)`
  （2 处 · `../freechain/tests/test_persistence.py:38,127`）**可移除**（承接义务 · R-23）。
- **SC-114**：运行期零回归：pytest 全量通过数不低于既有基线、skip 数不增加；
  `isinstance(saver, Checkpointer)` 判定不变；G2 / G3 / G25 门禁判绿不变；
  `contracts.__all__` == 27 不变；`dependencies = []` 不变；发行元数据 `Requires-Dist`
  仍为空；2 处运行期注解解析冻结测试（`TestPublicSymbolAnnotations` ·
  `TestAnnotationStructureFallback`）恒绿。
  ⚠️ **事实订正（2026-12-21 · implement 轮 T140 审计 · 拆分而不删）**：`contracts.__all__ == 27`
  为 B2F1 时代的**历史数值** —— 现行实测 **52**（含 B31F1 / B27F1 等后续新增）；
  `persistence.__all__` 实测 **9**（plan / tasks 曾写「10 符号」系笔误）。**判据原意 =
  本增量对公开面零改动** —— 证据：`src/freegraph/contracts/__init__.py` 与
  `src/freegraph/persistence/__init__.py` 的 `git diff` == **0 行**（判据原意不变 · 零放宽）。
- **SC-115**：静态门禁 MUST NOT 退化为恒 skip：CI 环境下 mypy 用例**真实执行**（非 skip）；
  CI 环境 mypy 缺失 ⇒ 该用例**失败**（可用性断言显性暴露）。

#### 增量追溯表（2026-12-21 · FR-121…FR-124 ⇄ SC-113…SC-115）

| FR | SC | 判据 |
|---|---|---|
| FR-121 | SC-113 / SC-114 | 镜像只读声明 + `CheckpointTuple` 可赋性 0 错；冻结面零改动 |
| FR-122 | SC-113 | 协议签名零改动；三 saver `Checkpointer` 可赋值 0 错 |
| FR-123 | SC-113 / SC-115 | 门禁四层落地；CI 真跑 + 可用性断言 |
| FR-124 | SC-114 | 既有修复同批；无永久红 CI；冻结断言不弱于原 |

### 增量回溯修订义务表（2026-12-21 · 下一棒要更新的文件 · ⚠️ 本轮一律未动）

> 承接义务三条与 2026-12-07 增量同款：① 同批扫描既有冻结断言；② 同批同步
> `harness/verification/B14F1/acceptance.py`；③ 引用公开面按现行口径重读。

| # | 文件 | 义务 | 时点 |
|---|---|---|---|
| **R-14** | `src/freegraph/contracts/_checkpoint_tuple.py` | 三成员改只读 `@property`（裁定 19）+ 模块 docstring 订正：撤回「结构化地满足本镜像」断言、记录根因（可变 vs 只读 · mypy 实证 2026-12-21）与新声明形态 | 实现轮同批 |
| **R-15** | `pyproject.toml` | `[dependency-groups] dev` 增加 `mypy>=1.20` + 纪律注释（仅 dev · 不进 `Requires-Dist` · 不进发行包 · G3 · **版本下界依据 = research D-32**（1.20.2 / 2.5.0 双版本判定行为一致实证 · **mypy 大版本变化 MUST 重核实判据**）） | 实现轮同批 |
| **R-16** | `tests/contracts/test_protocols.py` | ① `test_shape_mirror_matches_l4_carrier_fields` 改 property 识别取镜像字段（强度不弱于原断言）；② `test_mypy_strict_accepts_the_fixture` 加 `--follow-imports=silent` + CI 环境 mypy 可用性断言（缺失 ⇒ 失败）；③ 新增真实载体静态可赋值用例（驱动 R-18 夹具） | 实现轮同批 |
| **R-17** | `tests/contracts/fixtures/external_impl.py` | 同批修复 `mypy --strict` 缺陷（裁定 20 第 3 条 · 5 类实测缺陷清单 · ⚠️ **全量执行清单以 research D-37 为准：7 类 · 22 错 · 含增补的 `:46` / `:51` 实现-注解不符 2 类**） | 实现轮同批 |
| **R-18** | 新增静态夹具文件（落点 plan 轮定 · MUST NOT 违反 G2） | 真实载体 / 真实 saver 静态可赋值断言（FR-123 ②） | 实现轮 |
| **R-19** | `COMPAT.md` | Checkpointer 协议行（:129）补注记：形状镜像成员为只读 `@property` 声明（类型契约 patch · 运行期语义不变 · 三 saver 静态满足 `Checkpointer`）；该行机读段无逐字 baseline 断言 ⇒ 可改（R-1 同口径） | 实现轮同批 |
| **R-20** | 下游 spec 知情登记（**不新开 spec** · 循 R-12 模式） | `specs/b15f1-sqlite-saver-state-history/spec.md` :1415 镜像引用处知情（`SqliteSaver` 十三法签名 / 序列化边界不变 · 静态兼容结论转绿）· `specs/b30f1-async/spec.md` async 面静态回归知情（`aget_tuple` / `alist` 同镜像 · 预期签名零改动）· B2F1（协议面原始 owner）知情（`Checkpointer` 签名零改动 · 仅镜像成员声明形态变化） | 实现轮同批 |
| **R-21** | `harness/verification/B14F1/acceptance.py` + `manual-verification.md` | 同批同步（承接义务 ②）：新增静态门禁断言（夹具 mypy 真跑 + CI 可用性）+ 人工验证记录五段（含 mypy 夹具实测输出 · 宪法 v1.13.0 守卫断言安排在记录写就之后） | 实现轮同批 |
| **R-22** | `plan.md` + `tasks.md` | 增量任务化（裁定 19 / 20 · FR-121…FR-124 · SC-113…SC-115 · R-14…R-21 · 判据级追溯：每条 SC 挂判定任务）—— ✅ **已兑现（2026-12-21 · plan / tasks 增量节已交付 · FR/SC 追溯双向机械核对通过）** | tasks 轮（已提前兑现） |
| **R-23** | 下游 freechain（承接 · **本仓库不改**） | 本 patch 发布后（**发布动作承接 = R-24 · 本行生效触发点 = R-24 完成**）freechain 提升依赖下限（现 `freegraph>=0.0.6,<0.1` · Q28 / Q38）并移除 `cast("Checkpointer", ...)` 2 处（`tests/test_persistence.py:38,127` · Q27 禁临时绕行纪律） | patch 发布后（R-24） |
| **R-24** | freegraph 侧 **patch 发布承接**（2026-12-21 analyze 轮补登 · **发起者决策 A**） | 发布动作链：① 版本号 `0.0.6` → **`0.0.7`**（`pyproject.toml` 的 `version` 与 `src/freegraph/__init__.py` 的 `__version__` **两处必须一致** · 立项书 §6.2.1 发版动作清单同款纪律）② git tag `v0.0.7` ③ 发布流水线（`.github/workflows/publish.yml` · `release: published` 触发 · 发行产物纯度门禁强制执行）④ **通知 freechain**（R-23 的生效触发点）。**前置**：本增量实现完成 + SC-113 / SC-114 / SC-115 + 全量回归（≥ 4072 passed · skip 不增）全绿。⚠️ **立项书 §6.2.1 D13**（「v1 期间只发两版 · 中间不发任何预发布版」）与 **0.0.5 / 0.0.6 实发事实脱节**（`pyproject` 现值 `0.0.6` · freechain 已要求 `>=0.0.6`）⇒ **登记待另行治理轮事实订正**（本轮不改立项书 · 发起者决策 A 2026-12-21） | 实现验收全绿后 |

### 增量验收与门禁（最小回归载体声明）

**载体** = 新增静态夹具（R-18）+ pytest 用例封装（R-16③）+ 判据命令
`MYPYPATH=src mypy --strict --follow-imports=silent <夹具>`；依赖路径 =
`[dependency-groups] dev` + CI 既有安装步骤（`ci.yml:88` · 零 workflow 改动）。
**不引入第三方运行时依赖**；**不新增门禁编号**；**不放宽**任何既有判据
（SC-110 / SC-112 / G25 / G2 / G3 全部照常生效）。

### 增量当前限制与发布（类型契约 patch · 本轮不改版本号）

| # | 当前限制 / 发布事实 | 说明 |
|---|---|---|
| **N-1** | **性质 = 类型契约 patch** | 运行期零行为变化（`isinstance` / 图执行 / 持久化不变）；版本号与发布动作**本轮不改** —— **freegraph 侧发布动作承接 = R-24**（0.0.7 + tag + 流水线 + 通知 freechain · 前置 = 本增量验收全绿）· **下游删 cast 承接 = R-23**（R-24 完成后触发）；立项书 §6.2.1 D13 的发布节奏声明与 0.0.5 / 0.0.6 发布事实脱节 ⇒ 待另行治理轮事实订正（发起者决策 A） |
| **N-2** | **门禁判定域 = 夹具本体** | `--follow-imports=silent` 隔离无关存量源码报错 ⇒ 本门禁 **MUST NOT** 被宣传为「全仓库 mypy 绿」；它只保证本增量的可赋值性判据 |
| **N-3** | **真跑条件** | 门禁仅在安装 dev 组的环境真跑（CI 满足）；非 CI 本机无 mypy ⇒ skip（既有纪律 · SC-115 只约束 CI 环境） |
| **N-4** | **启用前置** | R-14…R-18 MUST 同批落地（否则永久红 CI 或恒 skip · 裁定 20 第 3 条 / SC-115） |

### 增量完成判据（本增量的 Done）

1. 镜像三成员 == 只读 `@property`；`CheckpointTuple` → `CheckpointTupleShape` 的 mypy 报错数 == 0（SC-113）；
2. 三真实 saver → `Checkpointer` 的 mypy 报错数 == 0（含 `with_allowlist` 链 · SC-113）；
3. 门禁 CI 真跑 + mypy 可用性断言（缺失 ⇒ 失败）（SC-115 · FR-123 ④）；
4. 运行期零回归 + 冻结面全不变（`__all__` 27 / G25 / G2 / G3 / 2 处注解解析冻结测试）（SC-114）；
5. `external_impl.py` 修复完成且 `test_mypy_strict_accepts_the_fixture` 恒绿（FR-124 · 无永久红 CI）；
6. 回溯义务 R-14…R-24 全部登记（R-22 ✅ 已兑现 · R-24 = freegraph 侧发布承接 · 发起者决策 A 补登）；下游删 cast 为承接义务（R-23 · R-24 完成后触发 · 本轮不改版本号）。
