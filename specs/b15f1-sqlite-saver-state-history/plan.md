# Implementation Plan: B15F1 · `SqliteSaver` + `get_state` / `get_state_history`

**Branch**: `b15f1-sqlite-saver-state-history`（**未创建分支** —— 本仓库无 `.specify/extensions.yml`，无 `before_plan` 钩子；既有 feature 同样在 `main` 上开发）

**Date**: 2026-11-22（2026-11-23 修订） | **Spec**: [spec.md](./spec.md)（**唯一权威** · 含 **6** 条 clarify 拍板（2026-11-22 ×3 + 2026-11-23 ×3）+ **13** 条形态锁定裁定 + **37** 条 FR + **27** 条 SC）

**Input**: Feature specification from `specs/b15f1-sqlite-saver-state-history/spec.md`

**Feature ID**: `B15F1`（M3 可诊断 · **第 28 个**（对齐 `harness/features/README.md` 开发序）· 前置：**B14F1**；承接 **B10F1 / B12F1 / B11F1 / B13F1 / B8F3 / B14F1 / B7F3 / B8F2**）

> **范围提醒**：本 feature 是 **L4 持久化层的磁盘后端** + **L1 `CompiledGraph` 的对外状态读取面** +
> **`checkpoints` 流式档的消费端**。
> **不实现** `update_state` / 时间旅行（B16F1）· `Store`（B17 已砍）· Postgres / async（v2）·
> trace 存储（B20F1 / B20F2）· 子图（C26 · v2）· 运行级删除 / 线程复制（v1 继续 `NotImplementedError`）。
> **MUST NOT** 改变图执行语义；**MUST** 保持运行时依赖闭包为空集。
> `StateSnapshot` 8 字段、`Checkpointer` 8 方法、`RunConfig` 9 字段、`Interrupt` / `PregelTask`
> 字段面、门面符号面 **一律不改**；L1 只放宽 `get_state` / `get_state_history` 的 `config` 注解；
> **L1 方法签名参数个数不变**（`filter` / `before` / `limit` 是 L3 实现体的 keyword-only 扩展）。

---

## Summary

交付三件事：

| # | 交付物 | 语义 | 关键规则 |
|---|---|---|---|
| **①** | **`freegraph.persistence.SqliteSaver`** | 标准库 `sqlite3` 的磁盘 checkpointer | 上游同款 `SqliteSaver(conn)` / `from_conn_string(...)`；单连接 + `threading.Lock` + WAL；`:memory:` 支持；8 方法协议；**复用 B14F1 的 id 空间 / 写侧关键字 / `CheckpointTuple` 三字段** |
| **②** | **`CompiledGraph.get_state` / `get_state_history`** | 对外状态读取面 | `config` 接受 `RunConfig \| Mapping \| None`；最新 / 按 id；历史按 `checkpoint_id` **倒序**；`values` 的 pending 合并按上游（无 id 合并 / 有 id 不合并）；`tasks` 采用上游 **next-tasks** 语义（`next` + `.scheduler["fanout"]` + pending `__interrupt__`），`interrupts` 按任务顺序展平 |
| **③** | **`stream(..., stream_mode="checkpoints")` 消费端** | 本次运行产生的 checkpoint 事件 | 四键信封 + `payload = StateSnapshot`；每次成功 `put` 一条；无 saver / 无 `thread_id` ⇒ 0 条；**不**伪造历史 |

**技术路线（零第三方依赖 · 零出站 · 零环境变量）**：

| 环节 | 落点 |
|---|---|
| L4 公开面 | **新增** `src/freegraph/persistence/sqlite.py`；`__init__.py` 只增 `SqliteSaver` |
| 序列化 | **新增** `src/freegraph/persistence/_json.py`：纯数据 JSON 编码 / 解码；`tuple` → list；`Interrupt` / `PregelTask` 重建 |
| 上游移植 | 以 `langgraph-checkpoint-sqlite 3.1.1`（MIT · uv 缓存）的**同步** `SqliteSaver` 为蓝本：`setup()` / WAL / `cursor()` / `from_conn_string` / `threading.Lock`；**替换** serde 为 JSON；**保留** B14F1 的 `put` 关键字 / id 生成 / `task_path` 排序 |
| 状态读取 | **新增** L2 私有 `src/freegraph/runtime/_state_read.py`：config 校验 / saver 校验 / pending 合并 / **next-tasks 重建**（`next` + `.scheduler["fanout"]`）/ `interrupts` 投影 / 历史组装（由 L3 `_stategraph` 调用；L2 与 `superstep.py` / `_recursion.py` 同一层注册条目，内部 import 不产生层边） |
| pending 合并 | **新增** L2 私有 `merge_pending_writes(spec, values, pending_writes)`（放在 `runtime/superstep.py`，复用 `_restore_channels` + `Channel.update`） |
| 流式写盘 | **新增** L2 私有 `src/freegraph/runtime/_stream_checkpoint.py`：`StreamCheckpointWriter`（初始 / 每轮 / 挂起 / 错误轮写盘 + 读回快照） |
| 流式接线 | **修改** `runtime/_stream.py`（可选 saver / writer）· `_stategraph.py`（`stream` 传 saver；`_stream_events` 发 `checkpoints` 事件） |
| L1 注解 | **修改** `contracts/protocols.py` 的 **2 处** `config` 注解；L1 方法签名（参数个数）**不变**；走「登记 + 回溯修订 + 发起者追认」 |
| 测试 | 新增 `tests/persistence/` + `tests/runtime/test_b15f1_*` + `tests/contracts/test_b15f1_*` + `tests/differential/test_b15f1_*`；修改 3 处「未实现」冻结断言 + 1 处 `__all__` |
| 人工验收 | **新增** `harness/verification/B15F1/manual-verification.md`（五段式 + 跨进程 / 历史枚举 / 中断投影 / 并发） |
| 文档 | `README.md` 的 `CompiledGraph` / `Checkpointer` 行更新；**不新增**兼容矩阵行（B24F1 定稿） |

**明确边界（不是偏离，是能力边界）**：

- `stream` 只有 **`checkpoints` mode** 才写 saver；其它六档保持 B8F2 v1 的「忽略 checkpointer」语义。
- `stream + saver` **不恢复历史**（B8F2 v1 的 input 规则不变）；只把本次运行的新快照追加到该 thread。
- `stream` 仍拒绝静态断点 / `Command` 输入（B8F2 v1 口径不变）。
- `SqliteSaver` 的 `delete_for_runs` / `copy_thread` 继续 `NotImplementedError`。
- `SqliteSaver` 的 schema / SQL / 索引 / `created_at` 存储方式属内部实现细节。

---

## Technical Context

**Language/Version**: Python **≥ 3.11**（本机 `.venv` 3.11.16）；只用标准库
`sqlite3` / `json` / `os` / `pathlib` / `re` / `threading` / `datetime` / `contextlib` /
`collections.abc` / `dataclasses` / `typing`。**MUST NOT** 使用 3.12+ 的
`override` / `TypeIs` / `TypeAliasType` / PEP 695。

**Primary Dependencies**: **零第三方运行时依赖**（`dependencies = []`）。
开发期 `pytest` 既有；差分侧仅钉 `langgraph==1.2.11`（`.venv` 已装）。
`langgraph-checkpoint-sqlite 3.1.1` 源码在 uv 缓存中，**不安装进 `.venv`**；
`pyproject.toml` **零改动** ⇒ G3 / G21 / G23 恒绿。

**Storage**: 本地 **SQLite 文件**（或 `:memory:`）· 单连接 + 每实例锁 + WAL。
本地 trace 的 SQLite（B20F2）是**另一套存储**，MUST NOT 共用表 / 文件 / 连接。

**Testing**: pytest ——
`tests/persistence/test_sqlite_saver.py`（协议 / CRUD / list / delete / 版本 / 生命周期）·
`tests/persistence/test_sqlite_saver_failures.py`（失败 / 原子性 / filter 校验）·
`tests/persistence/test_sqlite_saver_json.py`（JSON / tuple / `Interrupt` / `PregelTask`）·
`tests/persistence/test_sqlite_saver_concurrency.py`（同实例多线程 · Windows 必跑）·
`tests/persistence/test_b15f1_cross_process.py`（子进程取回）·
`tests/facade/test_b15f1_state_read.py`（`get_state` / 历史 / pending 合并 / tasks / interrupts / config）·
`tests/runtime/test_b15f1_stream_checkpoints.py`（`checkpoints` 事件）·
`tests/contracts/test_b15f1_contracts.py`（导出 / 依赖方向 / L1 注解 / 零 env / 零出站）·
`tests/runtime/test_b15f1_manual_record_guard.py`（SC-020 文档守卫）·
`tests/differential/test_b15f1_state_parity.py`（D-01…D-21；上游不可导入 ⇒ skip）。

**Target Platform**: Linux / macOS / Windows · CPython 3.11+ · 零出站。
`sqlite3` 的 WAL / 文件锁在 Windows 上由现有 `windows-2025` CI 真跑。

**Project Type**: library（发行名 = 导入名 = `freegraph`）。

**Performance Goals**: **N/A（不设墙钟预算）**。v1 以**正确性 / 上游对齐**优先；
本 feature 不设吞吐 / 延迟断言；MUST NOT 用耗时做 CI 断言。

**Scale/Scope**: 低并发（同实例多线程 + 少量实例）· 单文件 SQLite · 快照数 = 每线程
`put` 次数 · 历史枚举无分页（`limit` 由调用方给）。**不承诺**高并发 / 跨进程严格串行。

**Constraints**（主要来自 spec）：

| 约束 | spec 条目 |
|---|---|
| 零第三方 / 零 env / 零出站；L4 只**依赖** L1 + 标准库（同层内部 import 按层注册表允许） | FR-002 · SC-005 |
| 上游同款 `SqliteSaver(conn)` / `from_conn_string`；`:memory:`；单连接 + 锁 + WAL | FR-003 / FR-004 / FR-011 · 裁定 2 |
| 读侧三字段 / 写侧五关键字 / `put_writes` 目标 / 去重 / 排序复用 B14F1 | FR-006 / FR-007 / FR-008 · 裁定 5 |
| checkpoint id 复用 B14F1（每线程 32 位单调 + 父链） | FR-009 · 裁定 4 |
| 纯数据 JSON；tuple / `Interrupt` / `PregelTask` 重建；非 JSON ⇒ `TypeError` | FR-005 · 裁定 3 · X-05 |
| `get_state` 无 id 合并 pending / 有 id 不合并；历史不合并 | FR-015 / FR-017 · 裁定 8 · SC-025 |
| `tasks` 为上游 next-tasks（`next` + `.scheduler["fanout"]`）；`interrupts` 按任务顺序展平；节点名序 / TaskId 序 | FR-018 / FR-037 · 裁定 8 / 13 · SC-008 / SC-027 |
| 历史按 `checkpoint_id` 倒序；条目数 == `put` 次数 | FR-017 · 裁定 9 · SC-001 |
| 无 saver / 缺 `thread_id` / 非空 `checkpoint_ns` 的失败信号 | FR-014 · SC-015 |
| `stream(checkpoints)` 四键信封 + `StateSnapshot` payload；无伪造 | FR-022 · 裁定 10 · SC-014 |
| L1 只放宽 2 处 `config` 注解；无新 L1 异常 | FR-023 / FR-036 · SC-023 |
| 并发 / Windows；`database is locked` 不泄漏 | FR-011 / FR-027 · SC-004 |
| 跨进程持久化子进程用例 | FR-028 · SC-003 / SC-019 |
| 人工验证五段式 | FR-029 · SC-020 |
| 差分 D-01…D-21；上游缺席 skip | FR-026 · SC-018 |

> **无未决澄清**：spec 的 6 条 clarify 拍板（2026-11-22 ×3 + 2026-11-23 ×3） + 13 条形态锁定裁定已收敛全部未决点；
> 本 plan 只落设计决策与实现顺序。

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 宪法条款 | 门禁化落点 | 状态 |
|---|---|---|
| **原则 I · 零 LangSmith / 零出站 / 零环境变量** | 零新增依赖；无 env / 网络 / 出站；G24 / G26 / G27 | ✅ 通过 |
| **原则 II · 内核纯净** | 不 import `langchain*` / `langgraph*` / `langsmith`；L4 只依赖 L1 + stdlib（同层内部 import 允许）；L2 状态读取（`runtime/_state_read.py`）不 import L4；L3 `_stategraph` 只 import L2 | ✅ 通过 |
| **原则 III · 验收契约优先** | `harness/demo/target.py` **零改动**；门面 8 符号面零改动；C4 / C6 / C8 回归保持 | ✅ 通过 |
| **原则 IV · 可诊断性** | `get_state` / `get_state_history` 可枚举；`tasks` 承载节点名；恢复仍必须挂 saver；`checkpoints` 事件可消费 | ✅ 通过 |
| **原则 V · 人工验收** | `harness/verification/B15F1/manual-verification.md` 五段式 + 跨进程 / 并发实测 + **fake 轮 + 真实模型轮（本 feature 自跑；B25F1 仅复验）** | ✅ 计划交付（门禁 5 合规） |
| **原则 VI · 规格驱动** | spec FR-001…FR-037 / SC-001…SC-027 全部可追溯；tasks 由 `/speckit.tasks` 展开 | ✅ 通过 |
| **原则 VII · 职责边界** | 只做 C19 的 SQLite 实现 + C10 的状态读取 + `checkpoints` 档；不做 Store / 时间旅行 / Postgres / async | ✅ 通过 |
| **原则 VIII · 证据与术语** | spec P-01…P-25 / D-01…D-21 / X-01…X-08 带版本 + `路径:行号`；术语「快照 / pending writes / 调度账本 / 顺位 id」统一 | ✅ 通过 |
| **原则 IX · 许可证 / 商标** | 新增代码 = 对 `langgraph-checkpoint-sqlite 3.1.1`（MIT）同步 saver 的**改编** ⇒ `THIRD_PARTY_NOTICES` §1 增加 1 条归属（保留原始版权 / 许可）；运行时依赖仍为零；不复制其 `aiosqlite` / `sqlite-vec` / `langchain_core` 依赖 | ✅ 通过（§1 登记） |
| **原则 X · 文档 / 署名头** | 新增 L4 / L3 / L2 文件带**本项目**署名头；`THIRD_PARTY_NOTICES` §1 保留上游 MIT 版权；README 更新；`manual-verification.md` | ✅ 计划交付 |
| **原则 XI · 上游优先** | 25 条语义点逐条对照；X-01 / X-03 / X-04 / X-05 / X-07 / X-08 有效偏离已登记（**X-04 仅指 `checkpoints` 事件载荷**；`__start__` 排除不占编号）；X-02 / X-06 已撤销；差分 D-01…D-21；**`tasks` 采用上游 next-tasks**（R-13） | ✅ 通过（含已登记偏离） |
| **原则 XII · 最优设计优先** | 复用 B14F1 载体（`StateSnapshot` / `CheckpointTuple` / 调度账本）；不另造第二套快照 / id；**`tasks` 彻底改为上游 next-tasks**（2026-11-23 决策），`PregelTask` 复用 L1 已有类型 | ✅ 通过 |

### 登记项（**plan 阶段必须如实登记**）

| # | 类别 | 内容 | 处置 | 追认 |
|---|---|---|---|---|
| **R-1** | **消解 B15F1 的冻结断言** | `tests/facade/test_compiled_graph.py::test_each_unready_method_raises_not_implemented_naming_owner`、`tests/runtime/test_conditional_edge_surface.py::test_the_unimplemented_protocol_methods_still_name_their_owner`、`tests/facade/test_facade.py::test_compile_returns_a_product_but_capability_methods_are_not_implemented` 都断言 `get_state` / `get_state_history` 抛 `NotImplementedError` ⇒ 本 feature 后**必红** | **拆分而不删**：保留 `update_state` 的「未实现 + 点名 B16F1」断言；`get_state` / `get_state_history` 改为「已实现」正面断言（无 saver ⇒ `ValueError`；有 saver ⇒ 返回 `StateSnapshot`） | **不需要**（属宪法 v1.11.0 基线 / 冻结断言拆分，**不占 v1.9.0 追认额度** · 不是门禁偏离 · 不是 L1 冻结面） |
| **R-2** | **导出面精确集合** | `tests/contracts/test_b14f1_contracts.py` 断言 `persistence.__all__ == ["MemorySaver","InMemorySaver","CheckpointTuple"]`；并断言门面无 `MemorySaver` | **只增不改**：新增 `SqliteSaver`；门面同时断言无 `SqliteSaver`；既有 3 符号逐字保留 | **不需要**（只增 · 不占追认额度） |
| **R-3** | **L1 `config` 注解放宽** | `contracts/protocols.py:288-290` 的 `get_state` / `get_state_history` 仍为 `RunConfig`；spec H-9 要求本 feature 走「登记 + 回溯修订 + 发起者追认」 | 改为 `RunConfig \| Mapping[str, Any] \| None`；**L1 方法签名（参数个数）不变**：`get_state_history` 的 `filter` / `before` / `limit` 只是 L3 实现体的 keyword-only 扩展；同步 `_stategraph.py` 方法注解；在 `specs/b2f1-contracts-protocols/spec.md` 的签名表「拆分而不删」；追认文字落 `harness/verification/B15F1/manual-verification.md` | **本 feature 落地时登记**（每 feature 追认 ≤ 1 次） |
| **R-4** | **B8F2 `checkpoints` 档边界（含 FR-028）** | B8F2 v1 的 `checkpoints` 恒空；且 B8F2 **FR-028** 要求 `StreamSession` MUST 忽略 `checkpointer`（不读/写快照）——现行原文为「**非 `checkpoints` 六档**语义不得被改变」。`tests/facade/test_stream_modes.py::test_checkpoints_and_messages_are_empty` 在**无 saver** 时仍应通过 | **拆分而不删**：无 saver / 无 `thread_id` ⇒ 仍 0 条；有 saver + `thread_id` ⇒ 本次运行每 `put` 一条；**非 `checkpoints` 六档语义零改动**。B8F2 **FR-028**（及其 `SC`）按 spec「破冻结面回溯修订清单」改为「六档忽略 + `checkpoints` 档 carve-out」（与 B14F1 H-8 同源），由 T057 落地 | **本 feature 登记**（B8F2 冻结面回溯 · spec 回溯修订清单） |
| **R-5** | **stream 不恢复历史** | B8F2 v1 的 `stream` 不恢复执行 / 不触发恢复；本 feature 只补 `checkpoints` 写盘。⚠️ writer 的 `prepare()` **允许**读最新 `checkpoint_id` 以设置本次首条快照的父链（这不是恢复） | 锁定：`stream` 只在 `"checkpoints" in modes` 时写 saver；**不恢复历史 / 不把历史快照并入本次事件**、不改变 `input` / 静态断点 / `Command` 的既有边界；只追加本次运行快照。**spec FR-022 / 裁定 10 已写明该边界** | **不需要**（能力边界 · 已写入 spec） |
| **R-6** | **pending writes 的只读合并** | `get_state` 需要把 pending writes 合并进 `values`，但 L4 不能应用归约器；L3 可依赖 L2 | 新增 L2 私有 `merge_pending_writes(spec, values, pending_writes)`：重建通道 → 按 `.pending_writes` 顺序 `Channel.update` → 稀疏读；**不推进版本 / 不写存储**；未知 key ⇒ `InvalidUpdateError`（与运行期同款） | **不需要**（L3 复用 L2 · ARCH-1 不变） |
| **R-7** | **stream 写盘的落点** | `_stream_tick` 当前只跑单轮，不写 saver；`run_graph` 的写盘逻辑在 `_run_graph_loop` | 新增 L2 私有 `StreamCheckpointWriter`，复用 `put_initial` / `put_step` / `_write_suspend` / `put_error_interrupts` / `_determine_triggers`；**不**改 `_stream_tick` 的既有签名（新增 writer 包装）。**spec H-7 / FR-022 已允许**该私有 writer 与 `get_tuple(written)` 等价读回 | **不需要**（私有实现 · 行为面只增 checkpoints） |
| **R-8** | **文件权限 / 生命周期** | spec 选择上游口径：跟随 OS 默认 / umask；`from_conn_string` 关闭连接；`SqliteSaver(conn)` 不关闭调用方连接 | 不额外收紧 `0o600`；不提供额外 `close()`；`from_conn_string` 用 `closing(...)` | **不需要**（spec 已锁定） |
| **R-9** | **行数 / 范围登记** | 立项书 1,240 行（实现 620 / 测试 620）；**2026-11-23 next-tasks 重建 + B14F1 回溯修订**已扩大范围 ⇒ 实际规模必然上调 | 实施期实测；在 tasks 的行数预算表**如实登记**（预估 +200~400 行测试 / 实现）；**不削减任何 FR / SC** | **已登记（实施期复核）** |
| **R-10** | **零新增门禁编号** | 本 feature 不新增 G 编号；只复用既有 G3 / G7 / G8 / G16 / G18 / G19 / G21 / **G22** / G23 / G24 / G25 / G26 / G27 / G30。**执行口径**：G21 / **G22** / G23 / G24 / G25 / G26 / G27 / G30 由 tasks T061 显式运行；G8 / G30 另由 T065 复核；G3 / G7 / G16 / G18 / G19 由全量 `pytest` 的既有契约 / 门禁用例**隐式覆盖**（不另设独立入口） | 计划 / 任务 / 实现均不得引入新门禁编号 | **不需要** |
| **R-11** | **第三方代码归属** | 同步 SQLite saver 的存储 / 连接 / WAL / setup / filter 代码改编自 `langgraph-checkpoint-sqlite 3.1.1`（MIT） | `THIRD_PARTY_NOTICES` §1 增加一行：项目 / 来源 / `MIT` / 「改编」/ 修改说明 / 原始版权声明；**不**新增运行时依赖；源文件仍带本项目署名头 | **计划交付**（原则 X） |
| **R-12** | **质量门禁 5 合规** | 宪法原则 V / 立项书 §9.1 门禁 5 要求人工验证含真实模型一轮；B15F1 具备运行时前置，MUST 自跑真实模型轮 | **不登记偏离**：B15F1 执行 fake 轮 + 真实模型轮；真实模型轮使用 `harness/demo/target.py` 或等价固定脚本，记录模型端点 / 调用次数 / 零出站归因；**B25F1 只做跨 feature 复验**（不是替代）；`tasks.md` T058/T059/T067 守卫 | **已确认（发起者 2026-11-23 选择「B15F1 补真实模型轮」）** |
| **R-13** | **破 B14F1 的 `tasks` 冻结面（next-tasks）** | 2026-11-23 决策：`StateSnapshot.tasks` 彻底改用上游 next-tasks（原则 XII 最优设计 + 原则 XI 上游优先）。B14F1 的「每轮完成态 / 挂起 `tasks=()`」降级为**存储 / 流数据源**；`get_state` / `get_state_history` / `stream(checkpoints)` 在**读取层**重建 next-tasks | **拆分而不删**：B14F1 spec 保留原存储口径 + 新增 carve-out；B8F2 `stream(tasks)` 仍为完成态；B15F1 的 `_state_read.assemble_tasks` 以 `next` + `.scheduler["fanout"]` + pending 为准；差分 D-01/D-03/D-21 改为 next-tasks 投影 | **并入本 feature 唯一一次追认**（与 R-3 同一次；每 feature ≤ 1 次） |
| **R-14** | **下游承接接线（原则 VII v1.8.0）** | spec 的「下游承接」D-01…D-03（B16F1）/ D-04（B24F1）/ D-06（B20F2）属跨 feature 义务，按接线通则 MUST 写入目标 feature 提示词初稿 | 由 **T070** 在 `harness/features/B16F1_update_state与时间旅行.md` / `B24F1_打包分发与兼容矩阵.md` / `B20F2_Trace查询API与SQLite后端.md` 各增「下游承接（B15F1）」节（只接线 · 逐条最小改动）；**不新增门禁编号** | **不需要**（登记项 · 不占追认额度） |

### 质量门禁 5 合规执行（2026-11-23 · 发起者选择「B15F1 补真实模型轮」）

| 项 | 内容 |
|---|---|
| 门禁项 | 宪法原则 V / 立项书 §9.1 门禁 5「人工验证记录含真实模型一轮」 |
| 执行方式 | B15F1 **自跑** fake 轮 + 真实模型轮；真实模型轮使用 `harness/demo/target.py` 或等价固定脚本 |
| 证据要求 | 模型端点 / 调用次数 / 零出站归因写入 `manual-verification.md`；去 `LANGSMITH_*` 干净环境；socket 只观测不阻断 |
| 判据 | 门禁 5 **不偏离、不放宽**；持久化 / 跨进程 / 历史 / 中断 / 并发 / 零出站 / 零 env 判据一字未改 |
| 承接方 / 机制 | **B25F1（M4 · 双跑验收）** 对本 feature 的证据做跨 feature **复验**（不是替代）；承接条款写入 `harness/features/B25F1_双跑验收与迁移说明.md` §「下游承接（B15F1）」，由 T067 写入 / T059 守卫 |
| 确认 | 发起者 2026-11-23 **选择「B15F1 补真实模型轮」**；确认文字由发起者本人签署 |

### 设计后复核（Phase 1 后 · 模板要求「Re-check after Phase 1 design」）

- **L4 依赖方向**：`persistence/sqlite.py` / `_json.py` 只依赖 `freegraph.contracts`（L1）+ stdlib；
  同层内部模块（`._types` / `._json`，以及从 `.memory` 复用 `_WRITES_IDX_MAP`）import 按层注册表允许
  ⇒ G25 预期绿；L2 / L3 **不** import `freegraph.persistence`（鸭子类型 / 协议）⇒ 依赖边保持单向。
- **L2 / L3 状态读取落点（G25 关键）**：`runtime/_state_read.py` 归 **L2**（与 `superstep.py` /
  `_recursion.py` **同一注册条目** ⇒ 内部 import 不产生层边）；`_stategraph.py`（L3）→ L2 是**合法方向**。
  ⚠️ **MUST NOT** 把 `_state_read.py` 放在顶层 `src/freegraph/`：顶层目录条目默认 **L1**，其 import L2
  会被 G25 判「反向 import」；也不得登记为独立 L3 文件条目 —— 否则 `_stategraph.py`(L3)→`_state_read.py`(L3)
  会触发「L3 同层横向依赖」⇒ 二者都会使 G25 变红。
- **门面**：`freegraph.graph` 不转出 `SqliteSaver`（G18）⇒ 门面符号面零改动。
- **冻结面**：`StateSnapshot` / `Checkpointer` / `RunConfig` / `Interrupt` / `PregelTask` 字段面零改动；
  唯一改动 = **2 处** `config` 注解（R-3）。
- **读侧语义**：`get_state` 无 id ⇒ pending 合并；有 id ⇒ 不合并；历史 ⇒ 不合并；
  `tasks` 为上游 **next-tasks**（`next` + `.scheduler["fanout"]` + pending `__interrupt__`；
  `id` / `name` / `path` / `interrupts` 按裁定 13）；`interrupts` 按任务顺序展平、无任务中断回退
  `snapshot.interrupts`；**不使用** B14F1 的完成态 `snapshot.tasks`。
- **写侧语义**：`put` 8 字段按 B14F1 组装；`put_writes` 目标由 `configurable["checkpoint_id"]` 指定；
  去重 / 排序逐字 B14F1；`context` 不持久化。
- **流式语义**：`checkpoints` 事件只在 `"checkpoints" in modes` + saver + `thread_id` 时产生；
  其它 mode 的既有事件序列零改动；无 saver / 无 `thread_id` ⇒ 0 条。
- **测试基线**：见下文「Green Baseline & Red List」；实施后 MUST 回到全绿（除上游缺席的 skip）。

---

## Project Structure

### Documentation (this feature)

```text
specs/b15f1-sqlite-saver-state-history/
├── plan.md                  # 本文件
├── research.md              # Phase 0 输出
├── data-model.md            # Phase 1 输出
├── quickstart.md            # Phase 1 输出
├── contracts/
│   ├── sqlite-saver-contract.md
│   ├── state-read-contract.md
│   ├── checkpoints-stream-contract.md
│   └── upstream-parity.md
├── checklists/
│   └── requirements.md      # /speckit.specify 产物
└── tasks.md                 # /speckit.tasks 输出（不在本命令创建）
```

### Source Code (repository root)

```text
src/freegraph/
├── contracts/                       # L1 · 只改 2 处注解
│   ├── types.py                     # StateSnapshot / RunConfig / Interrupt / PregelTask（零改动）
│   └── protocols.py                 # get_state / get_state_history 的 config 注解放宽（R-3）
├── persistence/                     # L4 · 修改 / 新增
│   ├── __init__.py                  # __all__ 增加 SqliteSaver（R-2）
│   ├── _types.py                    # CheckpointTuple（零改动）
│   ├── _json.py                     # 新增：JSON 编码 / 解码 / tuple / Interrupt / PregelTask
│   ├── memory.py                    # MemorySaver（零改动）
│   └── sqlite.py                    # 新增：SqliteSaver（上游移植 + B14F1 适配）
├── runtime/                         # L2 · 新增 / 修改
│   ├── _checkpoint.py               # 既有 B14F1 助手（零改动 / 只复用）
│   ├── _state_read.py               # 新增 L2：状态读取组装（与 superstep/_recursion 同条目）
│   ├── _stream_checkpoint.py        # 新增：StreamCheckpointWriter（流式写盘）
│   ├── _stream.py                   # 修改：可选 saver / writer / run_table
│   └── superstep.py                 # 修改：新增 merge_pending_writes（只读合并）
├── _stategraph.py                   # L3 · 修改：get_state / get_state_history / stream 接线
└── graph.py                         # 门面 · 零改动（不转出 L4）

tests/
├── persistence/
│   ├── test_sqlite_saver.py
│   ├── test_sqlite_saver_json.py
│   ├── test_sqlite_saver_failures.py
│   ├── test_sqlite_saver_concurrency.py
│   └── test_b15f1_cross_process.py
├── runtime/
│   ├── test_b15f1_stream_checkpoints.py
│   ├── test_b15f1_manual_record_guard.py
│   └── test_conditional_edge_surface.py   # 修改（R-1）
├── contracts/
│   ├── test_b15f1_contracts.py            # 新增
│   └── test_b14f1_contracts.py            # 修改（R-2）
├── facade/
│   ├── test_b15f1_state_read.py           # 新增
│   ├── test_compiled_graph.py             # 修改（R-1）
│   └── test_facade.py                     # 修改（R-1）
└── differential/
    └── test_b15f1_state_parity.py          # 新增 D-01…D-21

harness/
└── verification/
    └── B15F1/
        ├── manual-verification.md          # 新增（五段式）
        └── acceptance.py                   # 可选（一键跑关键场景）
```

### 本 feature 触及的文件（新增 / 修改 / 核对）

| 类别 | 文件 | 动作 |
|---|---|---|
| **新增 · L4** | `src/freegraph/persistence/sqlite.py` | `SqliteSaver`（构造 / setup / 8 方法 / 锁 / WAL / 失败信号） |
| **新增 · L4** | `src/freegraph/persistence/_json.py` | JSON 编解码 / tuple / `Interrupt` / `PregelTask` |
| **修改 · L4** | `src/freegraph/persistence/__init__.py` | `__all__` 增加 `SqliteSaver` |
| **新增 · L2 私有** | `src/freegraph/runtime/_state_read.py` | config / saver 校验、快照组装、历史组装、pending 合并调用（与 `superstep.py` 同层同条目） |
| **修改 · L3** | `src/freegraph/_stategraph.py` | `get_state` / `get_state_history` 真实实现（调用 `runtime._state_read`）；`stream` 传 saver；`checkpoints` 事件 |
| **修改 · L1** | `src/freegraph/contracts/protocols.py` | 仅 2 处 `config` 注解放宽（R-3） |
| **新增 · L2 私有** | `src/freegraph/runtime/_stream_checkpoint.py` | `StreamCheckpointWriter` |
| **修改 · L2** | `src/freegraph/runtime/_stream.py` | 可选 saver / writer / `run_table` 暴露 |
| **修改 · L2** | `src/freegraph/runtime/superstep.py` | 新增 `merge_pending_writes`（只读） |
| **新增 · 测试** | `tests/persistence/*` · `tests/runtime/test_b15f1_*` · `tests/contracts/test_b15f1_*` · `tests/differential/test_b15f1_*` | 见上 |
| **修改 · 冻结断言** | `tests/facade/test_compiled_graph.py` · `tests/facade/test_facade.py` · `tests/runtime/test_conditional_edge_surface.py` · `tests/contracts/test_b14f1_contracts.py` | R-1 / R-2 |
| **新增 · 人工验收** | `harness/verification/B15F1/manual-verification.md`（可选 `acceptance.py`） | FR-029 / SC-020 |
| **修改 · 文档** | `README.md` 的 `CompiledGraph` / `Checkpointer` 行 | 行为事实订正；不新增矩阵行 |
| **修改 · 合规** | `THIRD_PARTY_NOTICES` §1 | 登记上游 SQLite 同步 saver 的 MIT 改编（R-11） |
| **修改 · 上游规格** | `specs/b2f1-contracts-protocols/spec.md`（+ `contracts/public-api.md` / `data-model.md` 若含同款注记） | `get_state` / `get_state_history` 的 `config` 注解「拆分而不删」（R-3）；当前登记为「**承接中 · 计划**」 |
| **修改 · 上游规格** | `specs/b8f2-stream-modes/{spec,plan,tasks}.md` · `contracts/{stream-contract,upstream-parity}.md` | `checkpoints` 档下游承接状态：无 saver 仍空；有 saver + thread 由 B15F1 产出；当前统一登记为「**承接中**」 |
| **修改 · 上游规格** | `specs/b14f1-checkpointer-memory-saver/{spec,plan}.md` | 关闭 D-02「stream 消费端归 B15F1」的边界记录；当前统一登记为「**承接中**」 |
| **修改 · 上游规格** | `specs/b7f3-invoke-full-state/{spec}.md` · `contracts/invoke-contract.md` | CF-05 / D-5 的下游承接状态（B15F1 的 `config` 注解放宽）；当前登记为「**承接中 · 计划**」 |
| **核对 · 零改动** | `src/freegraph/contracts/types.py` · `src/freegraph/persistence/memory.py` · `src/freegraph/persistence/_types.py` · `src/freegraph/graph.py` · `runtime/__all__` · `pyproject.toml` | 冻结面 / 门面 / 依赖声明 |

---

## Phase 0: Research（摘要 · 详见 [research.md](./research.md)）

| # | 决策 | 结论 |
|---|---|---|
| **D-01** | L4 包结构 | `persistence/{__init__,_types,memory,_json,sqlite}.py`；只**依赖** L1 + stdlib（同层内部 import 允许）；门面不转出 |
| **D-02** | 上游移植范围 | 照抄 `langgraph-checkpoint-sqlite 3.1.1` 的**同步** saver：`setup()` / WAL / `cursor()` / `from_conn_string` / 单连接 + `threading.Lock`；**不**照抄其 serde / aiosqlite / sqlite-vec |
| **D-03** | 公开入口 | `SqliteSaver(conn, *, on_checkpoint=None)` + `SqliteSaver.from_conn_string(conn_string, *, on_checkpoint=None)`；支持 `:memory:`；不提供 `close()` / `serde` |
| **D-04** | 内部 schema | `checkpoints` / `writes` 两表（镜像上游）+ 内部 `task_path` / `created_at`；`checkpoint_ns` 恒 `""`；`list(None)` 线程顺序按首次写入（`MIN(rowid)`） |
| **D-05** | JSON 序列化 | 纯数据；`values` / `metadata` 用标准库 JSON；`next` / `tasks` / `interrupts` 重建 tuple / 对象；**pending `__interrupt__` 值 channel-aware 编码 `Interrupt→{value,id}`**；非 JSON ⇒ `TypeError`；X-05 |
| **D-06** | checkpoint id / 父链 | 完全复用 B14F1：每线程 `f"{n:032d}"` 单调；`MAX(checkpoint_id) + 1`；`parent_config` 指上一快照 |
| **D-07** | 写侧 | `put(config, *, values, metadata)` / `put_writes(config, *, writes, task_id, task_path)`；`put_writes` 目标由 `configurable["checkpoint_id"]` 指定；去重 / 排序逐字 B14F1；保留通道 REPLACE、普通通道 IGNORE |
| **D-08** | 读侧 | `get_tuple` 返回 `CheckpointTuple`（3 字段）；`list` 支持 `filter` / `before` / `limit`；`get_state` / 历史在 L3 组装 |
| **D-09** | pending 合并 | L2 私有 `merge_pending_writes`：重建通道 → 按 `.pending_writes` 顺序 `Channel.update` → 稀疏读；跳过保留通道；不推进版本 / 不写存储 |
| **D-10** | `tasks` / `interrupts` | **上游 next-tasks**：`next` + `.scheduler["fanout"]` + pending `__interrupt__`（裁定 13）；`interrupts` 按任务顺序展平、无任务中断回退 `snapshot.interrupts`；历史同款；**不使用** B14F1 的完成态 `snapshot.tasks` |
| **D-11** | config / 失败信号 | `RunConfig \| Mapping \| None`；裸 `str` ⇒ `TypeError`；缺 `thread_id` / 非空 `checkpoint_ns` / 无 saver ⇒ `ValueError`；`No checkpointer set` |
| **D-12** | L1 注解 | 只放宽 2 处 `config` 注解；L1 方法签名参数个数不变（`filter` / `before` / `limit` 为 L3 keyword-only 扩展）；走登记 + 回溯修订 + 追认 |
| **D-13** | `checkpoints` 流式档 | 只在 `"checkpoints" in modes` 时写 saver；`StreamCheckpointWriter` 复用 B14F1 写盘助手；事件 payload 由 `get_tuple(written)` + **next-tasks 组装**等价读回（`values` 取存储快照；`tasks` / `interrupts` 与 `get_state()` 一致；spec H-7 / FR-022 已允许）；不恢复历史 |
| **D-14** | 并发 / Windows | 单连接 + 每实例 `threading.Lock` + WAL；同实例多线程串行；跨进程只依赖 SQLite 文件锁；Windows CI 真跑 |
| **D-15** | 失败 / 原子性 | `sqlite3.Error` 原样传播；`cursor()` 异常回滚；单次 `put` / `put_writes` 零残留；不删除 / 重建用户库 |
| **D-16** | 生命周期 | `from_conn_string` 上下文关闭连接；`SqliteSaver(conn)` 不关闭调用方连接；不额外提供 `close()` |
| **D-17** | filter 语义 | `SqliteSaver` 用上游 key 校验 + `json_extract`；`MemorySaver` 保持 B14F1 顶层精确匹配（不校验 key）；`limit <= 0` / `list(None)` 线程顺序保留 B14F1；dotted key 与 `MemorySaver` 的差异登记为跨后端已知差异 |
| **D-18** | 差分 | 新 `tests/differential/test_b15f1_state_parity.py`；上游 SQLite 不可导入 ⇒ `SKIP (source-aligned)`；state 读取对照用已安装 `MemorySaver` |
| **D-19** | 人工 / 文档 | 五段式 manual-verification；README 事实订正；不新增兼容矩阵行 |
| **D-20** | 基线 / 红线 | 基线 **2191 passed / 8 skipped**；R-1 / R-2 为已知必红；不新增门禁编号 |

---

## Phase 1: Design（摘要）

- **Data model**：[data-model.md](./data-model.md) —— `SqliteSaver` / SQLite 两表 / `CheckpointTuple` /
  `StateSnapshot` 组装 / `PendingWrite` / `PregelTask` 重建 / `CheckpointId` / 线程顺序 / JSON 编码。
- **Contracts**：
  - [sqlite-saver-contract.md](./contracts/sqlite-saver-contract.md) —— L4 公开面、构造、8 方法、
    schema、并发、失败信号、生命周期、`on_checkpoint`。
  - [state-read-contract.md](./contracts/state-read-contract.md) —— `get_state` / `get_state_history`、
    config 校验、pending 合并、`tasks` / `interrupts`、历史排序 / 过滤、L1 注解。
  - [checkpoints-stream-contract.md](./contracts/checkpoints-stream-contract.md) —— `checkpoints` 事件、
    写盘时机、信封、payload、无 saver / 无 `thread_id`、不恢复历史。
  - [upstream-parity.md](./contracts/upstream-parity.md) —— P-01…P-25 / D-01…D-21 / X-01…X-08 的
    evidence 与判词索引。
- **Quickstart**：[quickstart.md](./quickstart.md) —— 可执行的 **12 组**验证场景
  （跨实例 / 跨进程 / `get_state` / 历史 / 中断 tasks / 静态挂起 / 删除 / 并发 / `checkpoints` /
  失败信号 / 差分 / 人工验收 / 全量回归）。

---

## Risks & Registrations

| # | 风险 | 影响 | 缓解 |
|---|---|---|---|
| **K-1** | 上游 SQLite 同步 saver 与 B14F1 契约不一致（`put` 签名 / id 来源 / 三字段 `CheckpointTuple`） | 移植时误照抄上游 | 只照抄**存储 / 连接 / 锁 / WAL / schema**；`put` / id / 读侧载体以 B14F1 为**唯一权威** |
| **K-2** | JSON 序列化丢 tuple / 对象 | `MemorySaver` ↔ `SqliteSaver` 行为漂移 | `_json.py` 对冻结字段重建 tuple / `Interrupt` / `PregelTask`；X-05 只允许 `values` 中用户 tuple 变 list |
| **K-3** | pending 合并应用归约器时改变存储 | 快照被污染 | `merge_pending_writes` 只操作**副本**；不推进版本；不写回；单测断言存储零变化 |
| **K-4** | `stream` 写盘改变 B8F2 其它 mode | 既有流式测试变红 | 只在 `"checkpoints" in modes` 时启用 writer；其它 mode 走原路径；无 saver / 无 `thread_id` ⇒ 0 条 |
| **K-5** | L1 注解改动触发冻结面测试 | CI 红 | 只改 2 处注解；`test_protocols.py` 的返回类型断言保持；新增注解测试；R-3 追认 |
| **K-6** | `database is locked` / Windows 文件锁 | 并发测试不稳 | 同实例 `threading.Lock`；WAL；测试不加 `linux_only`；Windows CI 真跑；不承诺跨进程严格串行 |
| **K-7** | 冻结测试必红（R-1 / R-2） | CI 红 | 实施前先改测试（拆分而不删）；每改一处跑对应测试 |
| **K-8** | `filter` dotted key 与 `MemorySaver` 不同 | 跨后端差异被误判为 bug | contract / 边角写明；`SqliteSaver` 按上游 `json_extract`；`MemorySaver` 不改 |
| **K-9** | `from_conn_string` 关闭连接后继续调用 | `sqlite3.ProgrammingError` | 生命周期写死；单测覆盖；不提供额外 `close()` |
| **K-10** | 行数 / 范围超预算 | 交付压力 | 实施期实测；R-9 登记；**不**削减判据 |
| **K-11** | 上游 SQLite 包未安装 | 差分无法真跑 | 源码对齐项标 `SKIP (source-aligned)`；state 读取对照用 `MemorySaver`；CI 不把 skip 判 fail |
| **K-12** | next-tasks 重建在 fan-out / 真异常轮复杂 | `tasks` 与上游不一致或漏任务 | 以 `.scheduler["fanout"]` 为唯一 fan-out 来源；未关联 pending 中断兜底追加；D-21 + SC-027 覆盖收敛 / 静态 / 动态 / fan-out / 真异常五类 |

---

## Green Baseline & Red List（宪法 v1.11.0 的基线义务）

### 基线（**2026-11-22 · 实施前实跑**）

```text
.venv/bin/python -m pytest -q --tb=no
⇒ 2191 passed, 8 skipped in 155.20s
```

### 基线影响清单（**先推理预登记 · 由 T001 实测复核**；KEEP-1…KEEP-4 为**保持绿**）

> **宪法 v1.11.0 实测义务**：本表是**推理预登记**，T001 MUST 在临时副本按本 feature 落地形态
> （`get_state` / `get_state_history` 不再抛 `NotImplementedError`）改动源码 ⇒ 跑既有套件 ⇒
> **实测采集变红断言**并逐条核对本表；缺失项 MUST 补登记（带 `文件:行号` + 变红原因）。

| # | 测试 | 原因 | 处置 |
|---|---|---|---|
| **RED-1** | `tests/facade/test_compiled_graph.py::test_each_unready_method_raises_not_implemented_naming_owner` | `get_state` / `get_state_history` 已实现 | **拆分而不删**：保留 `update_state` → B16F1；新增 `get_state` / `get_state_history` 的正面断言 |
| **RED-2** | `tests/runtime/test_conditional_edge_surface.py::test_the_unimplemented_protocol_methods_still_name_their_owner` | 同上 | 同上（参数化只留 `update_state`；新增已实现断言） |
| **RED-3** | `tests/facade/test_facade.py::test_compile_returns_a_product_but_capability_methods_are_not_implemented` | 同上 | 同上；无 saver 时 `get_state` / history ⇒ `ValueError`（不是 `NotImplementedError`） |
| **RED-4** | `tests/contracts/test_b14f1_contracts.py` 的 `persistence.__all__` / 门面否定断言 | 新增 `SqliteSaver` | **只增不改**：`__all__` 加 `SqliteSaver`；门面同时断言无 `SqliteSaver` |
| **KEEP-1** | `tests/facade/test_stream_modes.py::test_checkpoints_and_messages_are_empty` | 若无 saver 仍应 0 条 | **保持通过**；新增「有 saver + `thread_id`」用例到 `test_b15f1_stream_checkpoints.py` |
| **KEEP-2** | `tests/contracts/test_protocols.py::test_get_state_returns_none_when_not_found` | 返回注解不变（仍含 `None`） | **保持通过**；新增 `config` 注解放宽的断言 |
| **KEEP-3** | `tests/differential/parity_probe.py` 的能力面列表 | 列表含 `get_state` / `get_state_history`（只检查存在性） | **保持通过**；D 场景走新文件 |
| **KEEP-4** | `tests/runtime/test_interrupt_checkpoint.py::test_the_runtime_never_imports_a_saver_implementation` | 只扫描 `runtime/**`；`runtime/_state_read.py` 不 import `freegraph.persistence`、不定义 saver 类 ⇒ 仍绿 | **保持通过**；不新增 L2 → L4 import |

> ⚠️ 除上述项，**其余测试 MUST 保持绿**。实施期若发现新的必红冻结断言 ⇒
> MUST 按「拆分而不删 + 判据只可更严」登记，**MUST NOT** 写永久红的 CI。

---

## Complexity Tracking

> **本 feature 无宪法门禁违规** ⇒ 无需例外论证。以下为**范围 / 复杂度登记**（非违规）：

| 项 | 说明 | 处置 |
|---|---|---|
| 新增 L4 实现 | `persistence/sqlite.py`（上游同步 saver 的零依赖移植） | 只依赖 L1 + stdlib（同层内部 import 允许）；`__all__` 只增 `SqliteSaver` |
| 新增 L2 状态读取 | `runtime/_state_read.py` | 只 import L1 + 同层 runtime（`superstep` / `_recursion`）；不 import L4；复用 `merge_pending_writes`；与 `_stategraph`(L3)→L2 方向一致，G25 不产生反/横依赖 |
| 新增 L2 流式写盘 | `_stream_checkpoint.py` | 私有模块；复用 B14F1 写盘助手；不改 `_stream_tick` 签名 |
| L1 注解改动 | 2 处 `config` 注解 | 登记 + 回溯修订 + 追认；返回类别不变 |
| 新增测试目录 | `tests/persistence/` | 与既有测试目录并列；无新门禁 |
| 差分场景 | D-01…D-21 | 新文件；上游 SQLite 缺席 skip；不改既有差分判词 |

---

## Implementation Sequencing（供 `/speckit.tasks` 展开）

| 阶段 | 内容 | 产出 |
|---|---|---|
| **P0 · 冻结断言预修** | R-1 / R-2 的测试拆分（先明确红线） | RED-1…RED-4 的测试改动 |
| **P1 · L4 JSON + SqliteSaver** | `_json.py` → `sqlite.py` → `__init__.py` | `SqliteSaver` + JSON 编解码 + 导出 |
| **P2 · L4 单测** | 协议 / CRUD / list / delete / 版本 / 生命周期 / 失败 / 并发 / 跨进程 | `tests/persistence/*` |
| **P3 · L2 pending 合并** | `merge_pending_writes`（只读副本） | `superstep.py` 新助手 + 单测 |
| **P4 · L2 状态读取** | `runtime/_state_read.py` + `_stategraph.get_state` / `get_state_history` | `test_b15f1_state_read.py` |
| **P5 · L1 注解** | `contracts/protocols.py` 2 处 + `_stategraph` 注解 | R-3 + `test_b15f1_contracts.py` |
| **P6 · 流式写盘** | `_stream_checkpoint.py` + `_stream.py` + `_stategraph.stream` | `test_b15f1_stream_checkpoints.py` |
| **P7 · 差分** | D-01…D-21 | `test_b15f1_state_parity.py` |
| **P8 · 人工 / 文档** | `manual-verification.md`（fake + 真实模型轮） · `README.md` · B25F1 下游**复验** | FR-029 / SC-020 · R-12 |
| **P9 · 全量回归 / 门禁** | `pytest -q` · G3 / G21 / G23 / G24 / G25 / G26 / G27 / G30 | 全绿 + 行数实测 |

---

## Notes

- **唯一权威**：需求与判据以 [spec.md](./spec.md) 为准；本 plan 只承接，若冲突以 spec 为准并回修本 plan。
- **上游锚点**：`langgraph 1.2.11` + `langgraph-checkpoint-sqlite 3.1.1`（2026-11-22 取证）；
  换版本 MUST 重新核实全部行号。
- **零第三方**：生产代码只用标准库；`langgraph*` 只在差分测试侧。
- **L4 边界**：`persistence` 只**依赖** L1 + stdlib（同层内部 import 允许）；`runtime/**` / `_stategraph.py` 通过鸭子类型调用
  saver，**MUST NOT** import `freegraph.persistence`；门面 **MUST NOT** 转出 `SqliteSaver`。
- **读侧不伪造**：`get_state` / 历史只从真实 `get_tuple` / `list` 组装；无快照 ⇒ `None` / 空；
  `tasks` 只从真实 `next` / `.scheduler["fanout"]` / pending `__interrupt__` 重建（上游 next-tasks）。
- **流式不伪造**：`checkpoints` 事件只对应真实 `put`；无 saver / 无 `thread_id` ⇒ 0 条；
  不把历史快照塞进本次运行事件。
- **不越界**：不实现 `update_state` / 时间旅行 / `Store` / Postgres / async / 子图 /
  运行级删除 / 线程复制。
- **文档纪律**：`README.md` 只做事实订正；`SqliteSaver` / `get_state` / `get_state_history` 的
  兼容矩阵行按 spec D-04 由 **B24F1** 纳入，本 feature 不新增矩阵行。

---

## 增量 Summary（2026-12-08 · SqliteSaver 十三法真实现 + 序列化面）

把 `SqliteSaver` 的**六个过渡 stub 全部移除**（`delete_for_runs` / `copy_thread` /
`get` / `prune` / `get_delta_channel_history` / `with_allowlist` · `sqlite.py`
:556/:559/:588/:591/:596/:603），**语义与已交付的 `MemorySaver` 逐法同款**
（存储换成行 + 事务）；实现来源分档与 B14F1 裁定 14 同款：

| 档 | 方法 | 口径 | 判词 |
|---|---|---|---|
| **甲 · 上游同构** | `get`（委托 `get_tuple`）· `get_delta_channel_history`（返回契约）· `with_allowlist`（`self` 早退 + 浅克隆）· `config_specs`（维持 `[]`） | 与上游行为面同构（含怪癖） | **SAME** |
| **乙 · 自研真实现** | `delete_for_runs` · `copy_thread` · `prune` | 按上游 docstring 语义规格自研（上游 `SqliteSaver` 3.1.1 **未覆写** · 2026-12-08 uv 缓存源码实证）· 母版 = `memory.py`:373/:412/:506 | **DIFF · 上游无实现**（沿 B14F1 X-09） |

另交付：① **`with_allowlist` 作用面** = JSON serde 的「序列化门禁」等价语义
（裁定 16 · X-09 本 spec · 落地后 **B14F1 SC-106 语义判据自动生效** · L-2 回填）；
② **`_DeltaSnapshot` channel-aware 判别键编码**（裁定 17 · `{"__delta_snapshot__":
<value>}` · 不加 blobs 表 · 写侧时机归 B7F1 余量 / B27F1）；③ **`finished` / 调度账本
JSON 往返判据**（tuple/list 归一口径写死）；④ **serde 差异边界表**（X-05 收口）；
⑤ **三层差分**（Sqlite vs Memory 对跑主判据 / 图级回归 / 上游源码参照 · 假 SAME == 0）。

**不交付**（各有 v1 owner · ⚠️ **没有「留给 v2」的 runtime 项**）：`ns` 载体 +
`get_state(subgraphs=True)` 行为（**B27F1** · B2F1 承接节 ③ 的守卫**维持现状**）·
async 十法（**B30F1**）· `run_id` 运行期填充（**B16F1** · L-2 生效）· DeltaChannel
写侧时机（**B7F1 余量 / B27F1** · L-1 / L-3 / L-4）· `finished` 语义消费（**B28F1**）。
**MUST NOT 回改 `MemorySaver`**（H-8 · SC-112）。

> 规范性来源 = **spec 增量节**（`## 2026-12-08 B15F1 SqliteSaver 十三法真实现 +
> 序列化面（增量）` · 裁定 14…19 · FR-101…FR-117 · SC-101…SC-112 · R-1…R-10）；
> 本节只落设计决策与实现顺序。基线部分（2026-11-22/23）**保留**，被增量取代的条目
> 见 spec「增量取代注记」+ 本节「增量 Notes」。

---

## 增量 Technical Context（与基线的差异）

| 项 | 基线（2026-11-22 · 已交付） | **增量（2026-12-08）** |
|---|---|---|
| 协议方法集 | 8 方法真实现 + **5 新法过渡 stub**（D-26） | **13 方法无一 stub**（六 stub 移除 · FR-101） |
| `with_allowlist` | 无（stub） | **方法面 + 序列化门禁作用面**（裁定 16 · 仅 Sqlite 侧 · D-26） |
| `_json.py` | 纯 JSON + `__interrupt__` channel-aware | + **`_DeltaSnapshot` 判别键编码** + **门禁参数挂钩**（D-25 · R-6） |
| schema | `checkpoints` / `writes` 两表 | **不变**（上游 sqlite 后端实证同为两表 · 无 blobs 表 · P-29） |
| 连接 / 并发 / WAL | 单连接 + Lock + WAL（冻结） | **零改动**（裁定 18 · 六法事务照 `delete_thread`:540-554 母版 · D-24） |
| 测试侧 | D-01…D-21 差分 | 同（判词逐字不变）+ **两后端对跑 D-22…D-30**（新文件 · D-27） |
| 零依赖红线 | `dependencies = []` | **不变**；上游 sqlite saver **保持未安装**（SC-111 实测口径） |

**新增技术约束**（spec 条目）：

| 约束 | spec 条目 |
|---|---|
| `MemorySaver` 零改动（H-8 · 改动行数 == 0） | FR-116 · SC-112 |
| `get_state` / `get_state_history` / next-tasks 读取权威零改动 | FR-116 |
| L1 `Checkpointer` 协议面零改动（`SqliteSaver` 结构化满足） | FR-116 |
| schema 两表不加表；async 零实现；`persistence.__all__` 零变更 | FR-116 · 裁定 17 |
| 六法写操作每方法一个事务（失败 ROLLBACK · 无悬挂行） | FR-113 · 裁定 18 |
| `prune` 的 `delta_channels` 键**只读**；**键缺席 ⇒ 整体跳过**（K-11 安全底线同款） | FR-107 · SC-104 |
| 门禁不得收窄纯 JSON 可表达集；清单外不可表达形态显式失败 + 零写入 | FR-109 · SC-106 |
| `_DeltaSnapshot` 不进任何 `__all__`；写侧时机不自决（层边界） | FR-110 |
| 上游 sqlite saver **MUST NOT pip 安装**（uv 缓存只读参照） | FR-115 · 宪法 v1.7.0 / v1.17.0 |

---

## 增量 Constitution Check

*GATE: 破冻结面的增量 MUST 先过本节。*

| 宪法条款 | 增量落点 | 状态 |
|---|---|---|
| **原则 I · 零 LangSmith / 零出站** + **v1.7.0 / v1.17.0 零依赖发行元数据** | 真实现路径零第三方 import；`dependencies = []` 不变；上游 sqlite saver 不安装（缺组件不 pip） | ✅ 通过 |
| **原则 II · 内核纯净** | `persistence/**` 仍只 import L1 + stdlib（G25）；`_json.py` 扩展不引入新依赖边 | ✅ 通过 |
| **原则 V · 人工验收** | `manual-verification.md` 追加增量段（实现轮 · R-4）；SC-004 Windows 并发用例恒绿 | ✅ 计划交付 |
| **原则 VII · 职责边界 / v1.8.0 接线通则** | 承接-1…承接-7 逐条接线；写侧 / `ns` / async / `run_id` / `finished` 消费全部指名 v1 owner；**零新增门禁编号**；**零放宽判据** | ✅ 通过 |
| **原则 VIII · 证据与术语** | 全部锚点 **2026-12-08 重测**（spec §0）；冻结断言扫描**沙箱实测**（基线 23 passed · F-1…F-3 源码定位）；判词三态 · **假 SAME == 0** | ✅ 通过 |
| **原则 IX / X · 许可证 / 署名** | 六法为**自研**（母版 = 本仓库 `MemorySaver`）⇒ `THIRD_PARTY_NOTICES` **零新增**（uv 缓存只读参照 · 不抄代码）；无新增 src 文件 ⇒ 无新署名头 | ✅ 通过 |
| **原则 XI · 上游优先（逐字 · 含怪癖 · 不抄依赖 · 版本重核实）** | 甲档同构（含怪癖：幂等 / `seed` 缺省形态 / `self` 早退）；乙档**如实登记** `DIFF · 上游无实现`（上游 SqliteSaver 未覆写 · 本轮实证）；关键事实订正：**上游 sqlite 亦无 blobs 表**（P-29） | ✅ 通过（含已登记偏离 X-09 本 spec） |
| **原则 XII · 最优设计优先** | 不加表（两表已承载 + 上游同款）；判别键编码沿用已裁定先例（非新发明）；`scheduler` 账本只读（不自创载体） | ✅ 通过 |
| **v1.0 圆满定义**（发起者 · v2 取消） | 六法真实现 ⇒ 库文件**可治理**（删 / 拷 / 裁剪）；门禁 + 判别键编码 ⇒ 落盘载荷**行为可预期**；serde 边界表 ⇒ **数据可导出**的形态写死；无「留给 v2」项 | ✅ 通过 |

### 增量登记项（**IR** · 与基线 R-1…R-14 不同源）

| # | 类别 | 内容 | 处置 | 追认 |
|---|---|---|---|---|
| **IR-1** | **破本 spec 冻结面（stub 行为已规格化交付）** | FR-010 后两句 / 裁定 11 / Edge :648 / P-14 把「`delete_for_runs` / `copy_thread` / 四新法抛 `NotImplementedError`」规格化且**已交付** ⇒ 移除 stub = 破冻结面 | 走 v1.8.0 全程序：spec 增量节裁定 15 锁定 + 「增量取代注记」拆分而不删 + F-1 / F-2 冻结断言拆分（RED-19 / RED-20）+ 契约修订（R-8）+ 承接义务 ① 扫描（spec §0.4） | **已获**：发起者 **2026-12-08 会话**（clarify Q1…Q5 = A · 已写入 spec `Clarifications > Session 2026-12-08`）；追认文字落 `manual-verification.md` 增量段（实现轮 · R-4） |
| **IR-2** | **破「上游同构」判据（乙档三法 · Sqlite 侧）** | 上游 `SqliteSaver` 3.1.1 对 `delete_for_runs` / `copy_thread` / `prune` **未覆写**（2026-12-08 uv 缓存源码实证）⇒ freegraph 给真实现 = 与上游分叉 | 判词 `DIFF · 上游无实现`（沿 B14F1 X-09 · P-26）；**MUST NOT** 记假 SAME；与 MemorySaver 同款 ⇒ 两后端对跑（层 ①）保证一致性 | **已获**（IR-1 同一会话 · Q1 = A / Q4 = A） |
| **IR-3** | **自研等价作用面（允许清单门禁 + 判别键编码）** | 上游作用面 = msgpack serde 派生（`base/__init__.py:742-768`）；freegraph 无 msgpack（X-05）⇒ JSON 序列化门禁 + `_DeltaSnapshot` 判别键编码 | 登记 **X-09（本 spec 序列）**（沿 B14F1 X-12）；PD-1 / PD-2 已闭合（research D-21 / D-22）；**MUST NOT 制造假效果**（SC-106 == 0） | **已获**（Q2 = A / Q3 = A · 2026-12-08 会话） |
| **IR-4** | **跨 spec 回填（B14F1 L-2 生效）** | 门禁落地后 B14F1「当前限制」表 **L-2 行** + SC-106 语义判据**自动生效** | 实现轮同批回填 `specs/b14f1-checkpointer-memory-saver/spec.md`（R-2 · 只加注记 · 不改其既有判据） | **不需要**（B14F1 R-12 已把生效登记给本 feature · 接线义务兑现） |
| **IR-5** | **acceptance.py 同批同步（承接义务 ②）** | `harness/verification/B15F1/acceptance.py::v1_protocol_and_exports`（:85-104）只查 **8** 个方法名 + isinstance ⇒ 不会红但**漏检**五新方法（B14F1 RED-16 同款腐烂模式） | 同批扩到 **13** 方法 + SC-101…SC-112 抽样断言；`manual-verification.md` 追加增量段（R-4） | **不需要**（承接义务 ②） |
| **IR-6** | **第三方归属核对** | 六法自研（母版 = 本仓库 `MemorySaver` · MIT 本项目）；uv 缓存源码**只读参照不抄** | `THIRD_PARTY_NOTICES` **零新增**（基线 R-11 的登记不变） | **不需要**（事实核对） |

### 增量设计后复核（Phase 1 后）

- **L4 依赖方向**：`sqlite.py` / `_json.py` 扩展仍只 import L1（`freegraph.contracts`
  的 `_DeltaSnapshot` / `Interrupt`）+ stdlib ⇒ **G25 预期绿**；零 import 门禁扩到
  新增路径（FR-115）。
- **L1 / L2 / L3 零改动**：协议面（FR-116）· 读取面（`_state_read.py`）· `_stategraph.py`
  均不触碰 ⇒ 既有读取断言恒绿。
- **冻结面清单**：`MemorySaver`（0 行）· `persistence.__all__`（0 变更）· schema（2 表）·
  连接参数 / 锁 / WAL（0 改动）· `get_state(subgraphs=True)` 守卫（维持现状 · B27F1）。
- **PD-1…PD-3 已闭合**（research §5 D-21 / D-22 / D-23）⇒ 无未决澄清。
- **测试基线**：见「增量 Green Baseline & Red List」。

---

## 增量 Project Structure（新增 / 修改 / 核对）

```text
src/freegraph/
├── contracts/                       # L1 · 零改动（_delta.py 已交付 · 只读依赖）
├── persistence/                     # L4 · 修改
│   ├── sqlite.py                    # 修改：六 stub → 真实现（裁定 15 逐方法 · 裁定 18 事务）
│   ├── _json.py                     # 修改：_DeltaSnapshot 判别键编解码 + 门禁挂钩（D-25 · R-6）
│   ├── memory.py                    # 核对：零改动（H-8 · SC-112）
│   └── __init__.py                  # 核对：__all__ 零变更
└── runtime/                         # L2 / L3 · 零改动

tests/
├── persistence/
│   ├── test_sqlite_saver.py               # 修改：F-1 / RED-19（拆分而不删 · :47-49）
│   └── test_sqlite_saver_thirteen.py      # 新增：六法行为 + 门禁 + 事务失败注入 + 同进程并发
├── runtime/
│   └── test_compiled_graph_increment.py   # 修改：F-2 / RED-20（:196 拆分而不删）+ F-3 / RED-21（:151-158 措辞）
├── differential/
│   ├── test_b15f1_state_parity.py         # 核对：D-01…D-21 判词逐字不变
│   └── test_b15f1_backend_parity.py       # 新增：层 ① 两后端对跑 D-22…D-27 + 归一投影 helper（D-23）
└── （零 import 门禁）AST / sys.modules 扩到新增路径（FR-115）

COMPAT.md                                          # 修改：R-1（:47 / :95 / :232 / :249 · async/ns/task_id/run_id 不销）
specs/b14f1-checkpointer-memory-saver/spec.md      # 修改：R-2（L-2 行生效注记 + SC-106 激活声明）
specs/b5f1-channels/contracts/channel-contract.md  # 修改：R-3（§8.12 消费侧核对 · I-8-3 Sqlite 对位）
harness/verification/B15F1/                        # 修改：R-4（acceptance.py 13 方法扩检 + manual-verification 增量段 + 追认文字）
harness/features/README.md + 下游提示词             # 修改：R-10（B28F1 / B27F1 / B30F1 / B16F1 / B7F1 余量承接注记）
specs/b15f1-sqlite-saver-state-history/            # 本目录：contracts/ + data-model.md 增量节（实现轮同批 · R-8）
```

---

## 增量 Phase 0: Research（D-21…D-27 · 详见 [research.md](./research.md) §5）

| # | 决策 | 结论（= spec PD 闭合） |
|---|---|---|
| **D-21** | 允许清单条目匹配规则（**PD-1**） | 上游同款**点分类型路径前缀**语义；注册路径常量 `"freegraph.contracts._delta._DeltaSnapshot"`（`_json.py` 私有）；条目任一字符串前缀 / 全等 ⇒ 命中 |
| **D-22** | 清单内未知条目（**PD-2**） | **忽略**（additive 允许面非校验面；上游无对位硬失败；未知条目 ⇒ 行为与空清单一致） |
| **D-23** | 对跑比较投影（**PD-3**） | `_normalize_for_parity`：递归 tuple→list 归一 + `==` · 两侧同投影 · 只用于 D-22…D-30 · 落 `tests/differential/`（不进 src）· 既有 D-01…D-21 逐字不变 |
| **D-24** | 六法事务形态 | 照 `delete_thread`:540-554 母版（锁内多语句 + 末尾一次 `commit()` + `except: rollback(); raise`）；**不改连接参数**；不引入显式 `BEGIN` |
| **D-25** | 编解码 / 门禁挂钩 | `_json.py` 同批扩展（判别键通道 + 门禁参数由 saver 传入 `_extra_allowlist` 私有属性）；解码在 values / writes 读侧生效 |
| **D-26** | 门禁作用域 | **仅 Sqlite 侧** JSON 路径；`MemorySaver` 无序列化面 ⇒ 零改动（H-8）；Sqlite `with_allowlist` 浅克隆 `copy.copy`（conn / lock 共享 · 上游 :750 同款） |
| **D-27** | 测试组织 / 行数预算 | 新 `test_sqlite_saver_thirteen.py` + `test_b15f1_backend_parity.py`；F-1…F-3 拆分 / 措辞；预算 **实现 ≈ 380 行 / 测试 ≈ 560 行 ≈ 940 行**（实施期实测登记 · 不削减判据） |

---

## 增量 Phase 1: Design（摘要）

- **Data model**：[data-model.md](./data-model.md) §9 增量节 —— 六法的**行级操作语义**
  （删 / 拷 / 裁剪的行集合规则）· `_DeltaSnapshot` 判别键实体 · 允许清单载体
 （`_extra_allowlist`）· tuple/list 归一投影 · 新不变量 **I-14…I-19**。
- **Contracts**：
  - [sqlite-saver-contract.md](./contracts/sqlite-saver-contract.md) §10 增量节 —— 六法
    逐个的**前置 / 后置 / 失败信号 / 幂等性 / 事务**；§6.3 被取代注记；门禁契约。
  - [upstream-parity.md](./contracts/upstream-parity.md) §6 增量节 —— **P-26…P-30** /
    **D-22…D-30** / **X-09（本 spec）** 的 evidence 索引（2026-12-08 重测行号）。
- **Quickstart**：[quickstart.md](./quickstart.md) §13 增量节 —— 可执行验证场景
  （六法行为 / 门禁 / 编码往返 / 事务失败注入 / 两后端对跑 / 零依赖门禁）。

---

## 增量 Green Baseline & Red List（宪法 v1.11.0）

### 基线（**2026-12-08 · 实施前实跑**）

```text
# 直接受影响面（stub 现状）
.venv/bin/python -m pytest -q --tb=no tests/persistence/test_sqlite_saver.py \
    tests/runtime/test_compiled_graph_increment.py
⇒ 23 passed（现状 stub 态全绿 · 实测）

# 全量最近记录（2026-12-07 · B14F1 交付后）
⇒ 3007 passed / 12 skipped（B14F1 spec 增量节记录 · 实施前 MUST 重跑确认漂移）
```

### 增量变红清单（**RED-19…RED-21** · 源码定位 + 基线绿实测 · 变红实测待 P10 补全）

> ⚠️ **方法声明（宪法 v1.11.0）**：下表由 **2026-12-08 源码定位**（grep + 逐条读断言）
> 得出，且**基线绿已实跑**（23 passed）；「改源码 → 跑全量 → 实际变红」的沙箱实测
> MUST 由实现轮 **P10** 补全（B14F1 P14a 同款模式）：新增项追加为 **RED-23+**（RED-22′ 已被 acceptance 腐烂占用）·
> 未变红项说明原因 · **MUST NOT** 以「实现期再说」放过。

| # | 测试 / 工件 | 实测位置 | 变红原因 | 处置 |
|---|---|---|---|---|
| **RED-19** | `tests/persistence/test_sqlite_saver.py::test_is_checkpointer_and_has_eight_methods` | `:47-49` | 断言 `delete_for_runs(["r"])` / `copy_thread("a","b")` **抛 `NotImplementedError`** ⇒ 真实现后必红 | **拆分而不删**：改为「成功返回 `None` + 幂等 + 隔离」正面断言（SC-102 / SC-103 · 两后端对跑 D-22）；保留方法存在断言 |
| **RED-20** | `tests/runtime/test_compiled_graph_increment.py::test_sqlite_saver_new_methods_fail_explicitly` | `:196-206` | 断言 `get(None)` / `prune` / `get_delta_channel_history` / `with_allowlist` 抛 ⇒ 必红（`config_specs == []` 行**保持绿**） | **拆分而不删**：改为「各有真实现」（同文件 :160 的 MemorySaver 版同款改写）；docstring「真实现归 B15F1」改过去式 |
| **RED-21** | `tests/runtime/test_compiled_graph_increment.py::test_sqlite_saver_still_satisfies_checkpointer_protocol` | `:151-158` | `hasattr` 断言**仍绿**（方法仍在）⇒ 属**措辞腐烂**而非变红 | 只改 docstring / 失败消息的「过渡 stub」措辞 ⇒「真实现」 |
| **RED-22′** | `harness/verification/B15F1/acceptance.py::v1_protocol_and_exports` | `:85-104` | **不会红**（只查 8 方法名）但**漏检**五新方法 ⇒ 腐烂（IR-5 · B14F1 RED-16 同款） | 同批扩检 13 方法 + SC-101…SC-112 抽样（R-4 · 承接义务 ②） |

### 实测**保持绿**（MUST NOT 误改 · 2026-12-08 核对）

| 工件 | 为什么绿 |
|---|---|
| `tests/runtime/test_conditional_edge_surface.py` ⑥ | 对象是 `CompiledGraph` 方法面（非 saver）⇒ 不受影响 |
| `tests/facade/_compiled_support.py` / `_invoke_support.py` 的桩 | 测试本地 fake saver（非 `SqliteSaver`）⇒ 桩合法 |
| `tests/contracts/fixtures/external_impl.py` | 「模拟外部实现」夹具 ⇒ 不动 |
| `tests/contracts/test_architecture.py` G10 | 协议**纯抽象**扫描 · 不涉 src 实现体 |
| `tests/contracts/test_b15f1_contracts.py` | 实测无 stub / `NotImplementedError` 断言（0 命中） |
| `tests/differential/test_b15f1_state_parity.py` D-01…D-21 | 读取面零改动 ⇒ 判词逐字不变（D-23 投影只用于新场景） |
| `tests/persistence/test_sqlite_saver_concurrency.py` / `test_b15f1_cross_process.py` | 连接 / 锁 / WAL 冻结面零改动 |

---

## 增量 Risks & Registrations（K-13…K-17 · 续基线 K-1…K-12）

| # | 风险 | 影响 | 缓解 |
|---|---|---|---|
| **K-13** | 两后端对跑暴露差异时**回改 `MemorySaver` 凑齐** | 破 H-8 硬约束 | 差异一律**修 Sqlite 侧**；`MemorySaver` 改动行数 == 0 作 SC-112 硬判据；对跑文件独立（不动 memory 侧既有断言） |
| **K-14** | `prune` 的键缺席路径被实现成「不跳过」 | **静默数据丢失**（B14F1 K-11 同款最差结果） | FR-107 / SC-104 写死「**键缺席 ⇒ 整体跳过**」+「静默丢失事件数 == 0」；单测必须覆盖「键缺席」分支 |
| **K-15** | 六法事务与 `sqlite3` 默认 `isolation_level` 语义冲突 | 半成品 / 悬挂行 | 照 `delete_thread`:540-554 母版（D-24）；**失败注入测试**断言「每表行数与调用前逐表相等」（SC-109） |
| **K-16** | 门禁误收窄纯 JSON 可表达集 | 已落盘数据不可读（违背「数据可导出」） | SC-106 明列「纯 JSON 集序列化成功率 == 100%（不因清单收窄）」；既有 `test_sqlite_saver_json.py` 全量回归恒绿 |
| **K-17** | 判别键与用户数据撞名（dict 恰含 `__delta_snapshot__` 键） | 误重建 | 解码只在 values / writes 通道路径生效（`__interrupt__` 先例 :33 同款已知边界 · 不新增机制）；登记进 quickstart「已知边界」增量行 |

---

## 增量 Implementation Sequencing（P10…P16 · 续基线 P0…P9 · 供 `/speckit.tasks` 展开）

| 阶段 | 内容 | 产出 | 判据 |
|---|---|---|---|
| **P10 · 沙箱实测补全红点** | 沙箱副本移除 stub → 跑全量 → 实际变红项入清单（RED-23+ 若有 · 宪法 v1.11.0 · **MUST NOT 只凭推理**） | 红点表补全 | 宪法 v1.11.0 |
| **P11 · 冻结断言预修** | RED-19 / RED-20 拆分（拆分而不删）+ RED-21 措辞（**逻辑前置**：先明确红线） | 两处测试改动 | SC-102 / SC-103 判据就位 |
| **P12 · `_json.py` 编码扩展** | `_DeltaSnapshot` 判别键编解码 + 门禁挂钩 + 路径常量（D-21 / D-22 / D-25 · R-6） | `_json.py` + 构造级单测 | SC-107（往返相等 100%） |
| **P13 · SqliteSaver 六法真实现** | 裁定 15 逐方法（母版 = `memory.py`）+ 裁定 18 事务（D-24）+ `with_allowlist` 门禁作用面（裁定 16 · D-26） | `sqlite.py` | FR-101…FR-113 |
| **P14 · 单测 + 并发** | `test_sqlite_saver_thirteen.py`：六法行为 / 怪癖 / 失败信号 / 事务失败注入 / 同进程并发（两线程 `copy_thread` / `prune`） | 测试文件 | SC-101…SC-109 |
| **P15 · 三层差分 + 门禁** | `test_b15f1_backend_parity.py`（D-22…D-27 · 归一投影 D-23）+ 图级回归核对（D-28）+ 上游参照事实核对（D-29 · 缺席即 skip）+ 零 import 门禁扩展（D-30） | 差分文件 + 门禁 | SC-110 / SC-111 · **假 SAME == 0** |
| **P16 · 文档同批 + 回归收口** | `COMPAT.md`（R-1 · async/`ns`/`task_id`/`run_id` **不销**）· B14F1 spec L-2 回填（R-2）· B5F1 §8.12（R-3）· acceptance + manual-verification（R-4 · 含 IR-1 追认文字）· contracts/ + data-model 实现轮修订（R-8）· 下游登记（R-10）· 全量回归 + 行数实测（D-27 预算核对） | 见「增量 Project Structure」 | SC-112 · 全绿 · 承接义务 ①②③ 闭合 |

---

## 增量 Complexity Tracking

| 项 | 说明 | 处置 |
|---|---|---|
| 破本 spec 冻结面（stub → 真实现） | FR-010 / 裁定 11 / P-14 被取代 | v1.8.0 全程序（IR-1）；发起者 2026-12-08 会话追认已获；拆分而不删 |
| 乙档三法与上游分叉 | 上游 SqliteSaver 未覆写（实证） | `DIFF · 上游无实现` 判词 + X-09 沿登（IR-2）；假 SAME == 0 硬判据 |
| 自研等价作用面（门禁 + 判别键） | 无 msgpack 载体 | X-09（本 spec）+ PD-1…PD-3 闭合；SC-106 假效果 == 0 |
| 跨 spec / 跨 feature 接线 7 条 | 承接-1…承接-7 | L-1…L-4（各有 v1 owner）；**MUST NOT** 越界做写侧 / async / `ns` |
| 行数 | ≈ 940 行（D-27 预算） | 实施期实测登记；不削减判据 |
| 门禁编号 | **零新增** | 复用 G3 / G7 / G21 / G23…G27 / G30 等既有 |

---

## 增量 Notes（覆盖基线 Notes 的对应条）

- **唯一权威**：冲突时以 **spec 增量节**为准；本 plan 基线部分（2026-11-22/23）**保留**，
  但其中「`delete_for_runs` / `copy_thread` 继续 `NotImplementedError`」（Summary 边界
  :53 / Notes :431-432）「`Checkpointer` **8 方法**」（:16 / :28）「v2」措辞（:13-14）
  **已被增量取代** ⇒ 按本节与 spec「增量取代注记」重读。
- **上游锚点**：`langgraph 1.2.11` + `langgraph-checkpoint 4.3.2`（**.venv** 实装）·
  `langgraph-checkpoint-sqlite 3.1.1`（uv 缓存**只读** · **未安装** · 2026-12-08 重测）；
  换版本 MUST 重新核实全部行号（Beta 面同纪律 · B14F1 FR-116）。
- **不越界**：不做 `ns` / `get_state(subgraphs=True)` 行为（B27F1 · 守卫维持）· 不做
  async（B30F1）· 不填充 `run_id`（B16F1）· 不做 DeltaChannel 写侧（B7F1 余量 / B27F1）·
  不做 `finished` 语义消费（B28F1）· **不动 `MemorySaver`**（H-8）· **不动 L1 / 读取面**。
- **不造假**：门禁的「假效果数 == 0」（SC-106）；`seed` 恒缺省（L-1）只验形状不验值；
  乙档三法判词 MUST 是 `DIFF · 上游无实现`（**MUST NOT** 假 SAME）。
- **PD-1…PD-3 已闭合**（research §5 D-21 / D-22 / D-23）⇒ 无残留澄清。
- **下一步**：`/speckit.tasks` 展开 P10…P16；**MUST NOT** 跳过 tasks 直接 implement。

---

## 增量 Summary（2026-12-20 · 通用 duck-typed 持久化序列化）

在**零 pydantic 依赖、默认纯 JSON 兼容、受控反序列化、零第三方 serde** 的前提下，为
SQLite 持久化边界增加**通用 duck-typed 序列化 / 反序列化能力**（freechain Q38 承接 ·
**不是新 feature** · owner = B15F1）。交付面：

| # | 交付 | 口径 |
|---|---|---|
| ① | **公开 API**：`TypeCodec`（`freegraph.persistence` 公开导出 · 不可变登记项）+ `SqliteSaver.with_registered_types(type_codecs)`（`AsyncSqliteSaver` 继承） | 裁定 20 · Q1 = A · 空集合 `self` 早退 / 非空浅克隆携带独立登记表 / 登记面 = 校验面 / `persistence.__all__` 8→9（X-11 · 破冻结面已追认） |
| ② | **编解码契约**：显式 encoder/decoder → duck `to_jsonable`/`from_jsonable` → pydantic v2 鸭子 `model_dump(mode="json")`/`model_validate`；`type(obj)` 精确匹配；登记时校验 | 裁定 21 · Q2 = A · PD-4…PD-7 闭合（research §6 D-28…D-31） |
| ③ | **线形与受控解码**：`{"__type_codec__": {"type": <type_id>, "value": <encoded>}}`；覆盖 `values` / `metadata`（含 `Interrupt.value` / `PregelTask.result`）/ 全部 pending writes；只查执行读取实例的登记表 · 零任意 import | 裁定 22 · X-10 · L-5（读侧需同登记） |
| ④ | **兼容边界**：`with_allowlist` / `_DeltaSnapshot` / `Interrupt` / 纯 JSON 语义**逐字不变**；新登记与 allowlist 并行正交 | 裁定 23 · FR-119 / FR-124 |
| ⑤ | **验收与门禁**：SC-113…SC-121 · D-31…D-34 · AST/`sys.modules`/TOML 零依赖门禁 · 函数体内 `importorskip("pydantic")` | 裁定 25 · Q5 |

**不交付**（各有 v1 owner · ⚠️ **没有「留给 v2」的 runtime 项**）：`MemorySaver` 任何改动
（H-8 · deepcopy 原样）· async 第二套实现（B30F1 继承即得）· 登记项版本号字段（L-6 ·
`type_id` 显式覆盖兜底）· 按路径自动 import 重建（受控红线 · 永不交付）· 门面转出
（G18 · `freegraph.graph` 恒 11 符号）。

> 规范性来源 = **spec 增量节**（`## 2026-12-20 B15F1 增量：通用 duck-typed 持久化序列化
> （freechain Q38 承接）` · 裁定 20…25 · FR-118…FR-128 · SC-113…SC-121 · X-10 / X-11 ·
> D-31…D-34 · 承接-8…承接-13 · R-11…R-19 · L-5…L-6 · PD-4…PD-7）。基线与 2026-12-08
> 增量部分**保留**，被增量取代的条目见 spec「增量取代注记」+ 本节「增量 Notes」。

---

## 增量 Technical Context（2026-12-20 · 与 2026-12-08 增量的差异）

| 项 | 2026-12-08 增量（已交付） | **2026-12-20 增量** |
|---|---|---|
| `persistence.__all__` | 8 符号（B30F1 / B31F1 追加后现状） | **9 符号**（末尾追加 `TypeCodec` · X-11 · 原八符号逐字保留） |
| `SqliteSaver` 公开方法面 | 十三法（含 `with_allowlist`） | + **`with_registered_types`**（第十四方法 · 不进 L1 `Checkpointer` 协议 · B2F1 知情） |
| `_json.py` | 纯 JSON + `__interrupt__` 投影 + `_DeltaSnapshot` 判别键 + 门禁参数 | + **registry 通道**（`registry: Sequence[TypeCodec] = ()` 关键字可选参 · 空 ⇒ 零开销纯 JSON 快路径 · D-31） |
| `AsyncSqliteSaver` | 继承同步类（B30F1 已交付） | **继承即得**（零第二套实现 · 承接-9 回归义务） |
| schema / 连接 / 并发 / WAL | 两表 + 单连接 + Lock + WAL | **零改动**（FR-125 · FR-004 不变） |
| `MemorySaver` | 零改动（H-8） | **零改动**（FR-125 · SC-119） |
| 测试侧 | D-01…D-30 | 同（判词逐字不变）+ **D-31…D-34** + 6 处冻结断言同批更新（RED-23…RED-28） |
| 零依赖红线 | `dependencies = []` · 上游 sqlite saver 未安装 | **不变**（FR-126 · `importorskip("pydantic")` 仅测试函数体内） |

**新增技术约束**（spec 条目）：

| 约束 | spec 条目 |
|---|---|
| 登记面 = 校验面（非 `TypeCodec` 元素 / 冲突 / 保留类型 ⇒ 登记时显式失败 · 不静默覆盖） | FR-118 · 裁定 20 |
| 默认（未登记）行为与 2026-12-08 基线**逐字节一致** | FR-119 · SC-113 |
| 精确类型匹配（子类须单独登记）；解码器返回值须 `isinstance(cls)` | FR-120 · 裁定 21 |
| 线形单保留判别键 `__type_codec__`（与 `__delta_snapshot__` / `__interrupt__` 互不复用） | FR-121 · 裁定 22 |
| 受控反序列化：只查实例登记表 · 零 `importlib` / `__import__` / `eval` / `exec`（AST 断言） | FR-122 · SC-116 |
| 未登记非 JSON 对象（含实现鸭子方法但未登记者 / 未登记子类）⇒ `TypeError` + 零写入 | FR-123 · SC-117 |
| `with_allowlist` 语义逐字不变 · 两方法链式组合互不覆盖 | FR-124 · SC-118 |
| `MemorySaver` / L1 协议 / 门面（G18）/ schema 两表零改动 | FR-125 · SC-121 |
| 零 pydantic / 零第三方 import；`dependencies = []`；`[project.optional-dependencies]` 仅 `{"otlp"}` | FR-126 · SC-120 |
| 读侧登记一致性（未登记 ⇒ 显式失败 · L-5） | 裁定 22 · L-5 |

---

## 增量 Constitution Check（2026-12-20）

*GATE: 破冻结面的增量 MUST 先过本节。*

| 宪法条款 | 增量落点 | 状态 |
|---|---|---|
| **原则 I · 零 LangSmith / 零出站** + **v1.7.0 / v1.17.0 零依赖发行元数据** | 真实现路径零第三方 import（含 pydantic 仅鸭子探测 · 零 import）；`dependencies = []` 不变；`[project.optional-dependencies]` 仅 `{"otlp"}`；上游 sqlite saver 不安装 | ✅ 通过 |
| **原则 II · 内核纯净** | `persistence/**` 仍只 import L1 + stdlib（G25）；`TypeCodec` 落 `_types.py`（零新依赖边）；受控解码零 `importlib` | ✅ 通过 |
| **原则 V · 人工验收** | `manual-verification.md` 追加 2026-12-20 增量段（实现轮 · R-13）；acceptance V14 组 | ✅ 计划交付 |
| **原则 VII · 职责边界 / v1.8.0 接线通则** | 承接-8…承接-13 逐条接线；读侧登记 / 版本号演进 / MemorySaver / async / time-travel 全部指名 v1 owner；**零新增门禁编号**；**零放宽判据** | ✅ 通过 |
| **原则 VIII · 证据与术语** | 锚点沿用 spec §0 / P-11（2026-12-08 重测）；冻结断言扫描**沙箱实测**（P17 · RED-23…RED-28 源码定位 + 基线绿 254 passed 实测）；判词三态 · **假 SAME == 0** | ✅ 通过 |
| **原则 IX / X · 许可证 / 署名** | `TypeCodec` / codec 为**自研**（零上游代码抄录）⇒ `THIRD_PARTY_NOTICES` **零新增**；`_types.py` 既有文件（署名头不变）；若新增 src 文件则带署名头（原则 X） | ✅ 通过 |
| **原则 XI · 上游优先** | 上游 `JsonPlusSerializer`（msgpack 基 · allowlist）为对照；freegraph 自研 JSON 判别包装 + 显式登记表 ⇒ **如实登记 DIFF（X-10 / X-11 · P-31 / P-32）**；MUST NOT 记假 SAME；MUST NOT 抄依赖 | ✅ 通过（含已登记偏离） |
| **原则 XII · 最优设计优先** | 不加表 / 不加列；判别键编码沿用 `__delta_snapshot__` / `__interrupt__` 先例（非新发明）；`with_allowlist` 不动（并行正交而非合并改造） | ✅ 通过 |
| **v1.0 圆满定义** | 已登记类型可往返 ⇒ freechain Pydantic 消息可 checkpoint / time-travel / HITL；受控解码 ⇒ 落盘载荷**无任意代码执行面**；`type_id` 显式覆盖 ⇒ 无「留给 v2」项 | ✅ 通过 |

### 增量登记项（**IR-7…IR-11** · 续 2026-12-08 的 IR-1…IR-6）

| # | 类别 | 内容 | 处置 | 追认 |
|---|---|---|---|---|
| **IR-7** | **破本 spec 冻结面（公开面加性扩展）** | `persistence.__all__` 8→9（+`TypeCodec`）+ `SqliteSaver` 新增公开方法 `with_registered_types` + 线形新增保留判别键 `__type_codec__`（F-1…F-4） | 走 v1.8.0 全程序：spec 破冻结面登记表（①②③）+「增量取代注记」拆分而不删 + 6 处冻结断言同批更新（RED-23…RED-28 · 拆分而不删）+ 契约修订（R-17）+ 承接义务 ① 扫描（P17 沙箱实测） | **已获**：发起者 **2026-12-20 会话**（clarify Q1 = A · 已写入 spec `Clarifications > Session 2026-12-20`）；追认文字落 `manual-verification.md` 增量段（R-13） |
| **IR-8** | **自研等价面（通用 duck-typed serde）** | 上游 = msgpack serde（`JsonPlusSerializer` · allowlist · `dumps_typed`）；freegraph = 标准库 JSON 判别包装 + 显式登记表 + 鸭子协议（零 import 重建） | 登记 **X-10**（自研区 ③ · 沿 X-05/X-09 先例）+ **X-11**（破冻结面）；PD-4…PD-7 闭合（research §6）；MUST NOT 制造假效果 | **已获**（IR-7 同一会话 · Q2 = A） |
| **IR-9** | **跨 feature 回归义务** | `AsyncSqliteSaver` 继承（B30F1）· time-travel / `update_state`（B16F1）· `MemorySaver` 零改动（B14F1）· schema 鸭子接受（B4F1）· L1 协议（B2F1）· 门面（B2F2 · G18） | 承接-8…承接-13 注记（R-14）；D-31 / D-32 回归场景 | **不需要**（接线义务兑现 · 承接-12 的 B2F2 快照核对 = R-12） |
| **IR-10** | **acceptance + B25F1 最终面同批同步（承接义务 ②）** | `acceptance.py` V1 六符号旧断言（**已漂移变红** · RED-22′ 同款腐烂再发）⇒ 刷新为九符号 + V14 组；`harness/verification/B25F1/final_surface.py:56` `EXPECTED_COUNTS` persistence 8→9 + `test_b25f1_final_surface.py::test_d05_counts_frozen` | 同批更新（R-13 · RED-26…RED-28）；V6 既有失败归 B27F1（仅登记不处置） | **不需要**（承接义务 ②） |
| **IR-11** | **第三方归属核对** | `TypeCodec` / codec 自研（零上游代码抄录 · uv 缓存只读参照） | `THIRD_PARTY_NOTICES` **零新增** | **不需要**（事实核对） |

### 增量设计后复核（Phase 1 后 · 2026-12-20）

- **L4 依赖方向**：`TypeCodec` 落 `_types.py`（零依赖）；`_json.py` registry 通道只 import
  `_types` + stdlib ⇒ **G25 预期绿**；零 import 门禁扩到新增路径（FR-126）。
- **L1 / L2 / L3 / 门面零改动**：`Checkpointer` 协议（`with_registered_types` **不进**协议 ·
  B2F1 知情）· `freegraph.graph` 恒 11 符号（G18）· 读取面 / `_stategraph.py` 不触碰。
- **冻结面清单**：`MemorySaver`（0 行）· schema（2 表）· 连接参数 / 锁 / WAL（0 改动）·
  `freegraph.graph.__all__`（11 · 0 变更）· `persistence.__all__`（**8→9 · 唯一变更点** · X-11）。
- **PD-4…PD-7 已闭合**（research §6 D-28 / D-29 / D-30 / D-31）⇒ 无未决澄清。
- **测试基线**：见「增量 Green Baseline & Red List」（254 passed 实测 · RED-23…RED-28 定位）。

---

## 增量 Project Structure（2026-12-20 · 新增 / 修改 / 核对）

```text
src/freegraph/
├── contracts/                       # L1 · 零改动（Interrupt / _DeltaSnapshot 只读依赖）
├── persistence/                     # L4 · 修改
│   ├── _types.py                    # 修改：+ TypeCodec（frozen dataclass · D-28 · 公开经 __init__ 转出）
│   ├── _json.py                     # 修改：registry 通道（encode_*/decode_* 可选参 · D-31 · 空 ⇒ 纯 JSON 快路径）
│   ├── sqlite.py                    # 修改：+ with_registered_types（浅克隆 / 校验 / 登记表 · 裁定 20）+ 编解码接线
│   ├── aio.py                       # 核对：AsyncSqliteSaver 继承即得（零改动 · 承接-9）
│   ├── memory.py                    # 核对：零改动（H-8 · FR-125）
│   └── __init__.py                  # 修改：__all__ 8→9（+ TypeCodec · X-11）
└── runtime/                         # L2 / L3 · 零改动

tests/
├── persistence/
│   └── test_sqlite_saver_duck_serde.py   # 新增：TypeCodec 校验 / 登记语义 / 往返 / 受控解码 / 零写入 / 链式隔离
├── contracts/
│   ├── test_b15f1_contracts.py      # 修改：RED-23（:169-186 · 8→9 · 拆分而不删）
│   ├── test_b14f1_contracts.py      # 修改：RED-24（:20-36 · 8→9）
│   └── test_b16f1_contracts.py      # 修改：RED-25（:89-104 · 8→9）
├── differential/
│   ├── test_b15f1_backend_parity.py # 修改：+ D-31…D-34 场景（复用 _normalize_for_parity）
│   └── test_b25f1_final_surface.py  # 修改：RED-26（:45 · 8→9）
└── （零 import 门禁）AST / sys.modules 扩到新增路径（FR-126）

harness/verification/
├── B15F1/acceptance.py              # 修改：R-13（V1 六→九符号 + V14 组 · SC-113…SC-121）
├── B15F1/manual-verification.md     # 修改：2026-12-20 增量段（含 IR-7 追认文字）
└── B25F1/final_surface.py           # 修改：RED-27（:56 EXPECTED_COUNTS persistence 8→9）

COMPAT.md                                          # 修改：R-11（SqliteSaver 行 + X-05 新边界 + X-10/X-11）
specs/b14f1-.../spec.md · b30f1-.../spec.md ·      # 修改：R-14（承接-8…承接-11 注记）
b16f1-.../spec.md · b4f1-.../spec.md · b2f1-...
specs/b15f1-.../contracts/ + data-model.md         # 本目录：§11 / §7 / §10 增量节（本轮已落 · 实现轮复核 R-17）
harness/features/README.md + 下游提示词             # 修改：R-19（承接-8…承接-13 注记）
```

---

## 增量 Phase 0: Research（D-28…D-32 · 详见 [research.md](./research.md) §6 · PD-4…PD-7 闭合）

> ⚠️ **编号防撞名**：本节 `D-28…D-32` 是 **research 决策**编号（research.md §6）；
> spec 增量节的 `D-31…D-34` 是**差分场景**编号 —— 两条独立序列在 D-31 / D-32 重叠，
> 引用 MUST 带限定（「research D-nn」vs「spec 差分 D-nn」）。

| # | 决策 | 结论（= spec PD 闭合） |
|---|---|---|
| **D-28** | `TypeCodec` 载体与落点（**PD-4**） | **frozen dataclass**（`cls` / `encoder` / `decoder` / `type_id` · 关键字构造 · 只读）落 `persistence/_types.py`（`CheckpointTuple` 先例 · 公开经 `__init__` 转出）；登记表内部载体 = `tuple[TypeCodec, ...]` + 克隆时预计算查找 dict（对调用方不可变） |
| **D-29** | 错误类型细分（**PD-5**） | 种类错误 ⇒ `TypeError`（非 `TypeCodec` 元素 / `cls` 非 `type` / 编解码非可调用 / 鸭子缺侧 / 解码返回非 `cls`）；值错误 ⇒ `ValueError`（`type_id` 非法 / 重复登记 / 保留类型 / 未知 `type_id` / 包装畸形）；解码器自身异常原样传播 |
| **D-30** | 鸭子协议绑定 / 探测细则（**PD-6**） | 登记时 `inspect.getattr_static` 探测（零 `__getattr__` 副作用 · 零 import）并**缓存解析结果**；`to_jsonable` / `model_dump` 类属性可调用即可；`from_jsonable` / `model_validate` 须 **classmethod / staticmethod**（普通实例方法 ⇒ 登记时 `TypeError`）；可调用对象实例按 `callable()` 判定 |
| **D-31** | `_json.py` registry 参数形态（**PD-7**） | 编解码函数加**关键字可选参** `registry: Sequence[TypeCodec] = ()`（`encode_values` / `encode_metadata` / `encode_write_value` / `decode_values` / `decode_metadata` / `decode_write_value`）；空 ⇒ 零开销纯 JSON 快路径（默认路径逐字节不变 · FR-119）；saver 传 `self._registered_types` |
| **D-32** | 测试组织与行数预算 | 新 `test_sqlite_saver_duck_serde.py` + 扩展 `test_b15f1_backend_parity.py`（D-31…D-34）+ 6 处冻结断言拆分而不删（RED-23…RED-28）；预算 **实现 ≈ 300 行 / 测试 ≈ 460 行 ≈ 760 行**（实施期实测登记 · 不削减判据） |

---

## 增量 Phase 1: Design（摘要 · 2026-12-20）

- **Data model**：[data-model.md](./data-model.md) §10 增量节 —— `TypeCodec` 实体与校验规则 ·
  登记表载体 · 线形包装形态 · 受控解码查找 · 新不变量 **I-20…I-25**。
- **Contracts**：
  - [sqlite-saver-contract.md](./contracts/sqlite-saver-contract.md) §11 增量节 —— `TypeCodec` /
    `with_registered_types` / 线形与通道 / 受控解码 / 与 `with_allowlist` 兼容的
    **前置 / 后置 / 失败信号 / 克隆语义**；§10 门禁契约不变注记。
  - [upstream-parity.md](./contracts/upstream-parity.md) §7 增量节 —— **P-31…P-32** /
    **D-31…D-34** / **X-10 / X-11** 的 evidence 索引（锚点沿用 spec §0 · 换版本重核实）。
- **Quickstart**：[quickstart.md](./quickstart.md) §14 增量节 —— 可执行验证场景
  （零依赖替身往返 / 真实 pydantic `importorskip` / 未注册零写入 / 读侧未登记显式失败 /
  链式隔离 / sync-async 一致 / 门禁 / 已知边界）。

---

## 增量 Green Baseline & Red List（宪法 v1.11.0 · 2026-12-20）

### 基线（**2026-12-20 · 实施前实跑**）

```text
# 直接受影响面（现状）
.venv/bin/python -m pytest -q --tb=no tests/persistence/ \
    tests/facade/test_facade_gates.py tests/contracts/test_b15f1_contracts.py
⇒ 254 passed（实测 2026-12-20 · 现状全绿）

# acceptance（现状 · 既有漂移已登记）
.venv/bin/python harness/verification/B15F1/acceptance.py
⇒ 90/92 PASS · 2 FAIL（V1 六符号旧断言 + V6 checkpoint_ns · 均非本增量引入 · spec 基线观察）
```

### 增量变红清单（**RED-23…RED-28** · 源码定位 + 基线绿实测 · 变红实测待 P17 补全）

> ⚠️ **方法声明（宪法 v1.11.0）**：下表由 **2026-12-20 源码定位**（grep + 逐条读断言）
> 得出，且**基线绿已实跑**（254 passed）；「改源码 → 跑全量 → 实际变红」的沙箱实测
> MUST 由实现轮 **P17** 补全（2026-12-08 P10 同款模式）。全部 6 处的处置均为
> **「拆分而不删」**：只更新期望值（8→9 / 6→9）并保留「只增不删」纪律注记。

| # | 测试 / 工件 | 实测位置 | 变红原因 | 处置 |
|---|---|---|---|---|
| **RED-23** | `tests/contracts/test_b15f1_contracts.py::test_persistence_all_unchanged` | `:169-186` | 断言 `persistence.__all__` == 8 符号精确列表 ⇒ +`TypeCodec` 后必红 | **拆分而不删**：期望列表 8→9（原八符号逐字保留 + 末尾 `TypeCodec`）；保留「只增不删」docstring 纪律 |
| **RED-24** | `tests/contracts/test_b14f1_contracts.py::test_public_exports_and_alias` | `:20-36` | 同上（8 符号精确列表） | **拆分而不删**：8→9 |
| **RED-25** | `tests/contracts/test_b16f1_contracts.py::test_persistence_exports_and_facade_stay_unchanged` | `:89-104` | 同上（8 符号集合断言） | **拆分而不删**：8→9（门面断言部分不动 · G18） |
| **RED-26** | `tests/differential/test_b25f1_final_surface.py::test_d05_counts_frozen` | `:45`（`len(persistence.__all__) == 8`） | 计数 8→9 后必红 | **拆分而不删**：8→9 + 注记（B25F1 最终面计数随加性符号更新） |
| **RED-27** | `harness/verification/B25F1/final_surface.py` `EXPECTED_COUNTS` | `:56`（`"freegraph.persistence": 8`） | RED-26 的计数源 | 同批 8→9（与 RED-26 同根 · 一并更新） |
| **RED-28** | `harness/verification/B15F1/acceptance.py::v1_protocol_and_exports` | `:117-128` | **已漂移变红**（旧六符号断言 · 现状八符号 · RED-22′ 同款腐烂再发 · spec 基线观察①） | **拆分而不删**：刷新为九符号精确集合 + 新增 **V14 组**（SC-113…SC-121）；V6 既有失败归 B27F1（仅登记不处置） |

### 实测**保持绿**（MUST NOT 误改 · 2026-12-20 核对）

| 工件 | 为什么绿 |
|---|---|
| `tests/facade/test_api_snapshot.py` / `public-api-snapshot.txt` | 快照只覆盖门面 `freegraph.graph`（11 符号）⇒ `persistence.__all__` 变更不触碰（G18） |
| `tests/facade/test_b30f1_async_redlines.py` `:33-35` | `AsyncSqliteSaver` / `AsyncSqliteStore` **in** 断言（非精确集合）⇒ 加符号不红 |
| `tests/differential/test_b15f1_backend_parity.py:356`（`_DeltaSnapshot` not in `__all__`） | 否定断言 ⇒ 不受影响 |
| `tests/contracts/test_b24f1_compat.py` `:165-180` | Store 行 needle 断言 ⇒ 不受影响 |
| `tests/contracts/test_b14f1_contracts.py:155`（私有名 not in `__all__`） | 否定断言 ⇒ 不受影响 |
| D-01…D-30 既有差分 | 默认纯 JSON 路径零改动（FR-119 · D-31 空快路径）⇒ 判词逐字不变 |
| `tests/persistence/test_sqlite_saver*.py` 既有用例 | 未登记行为不变（`with_registered_types` 未调用 ⇒ 逐字节一致） |

---

## 增量 Risks & Registrations（K-18…K-21 · 续 2026-12-08 的 K-13…K-17）

| # | 风险 | 影响 | 缓解 |
|---|---|---|---|
| **K-18** | 精确类型匹配被实现成 `isinstance` 宽容匹配 | 「父类线形标识 + 子类载荷」有损重建（静默类型漂移） | FR-120 / 裁定 21 写死 `type(obj)` 精确匹配；单测必须覆盖「子类未登记 ⇒ `TypeError` + 零写入」（SC-117） |
| **K-19** | 保留键 `__type_codec__` 与用户数据撞名（单键 dict） | 误重建 | 与 `__delta_snapshot__` 同款已知边界（K-17 先例）：保留键约定 + quickstart §14 已知边界行；**不新增第二套转义机制** |
| **K-20** | 读侧未登记被实现成「静默返回 dict」或「按路径 import」 | 违背受控反序列化红线（任意代码执行面） | FR-122 / SC-116 写死：未知 `type_id` ⇒ `ValueError`（点名）· 畸形 ⇒ 显式失败 · AST 断言零 `importlib` / `__import__` / `eval` / `exec`；L-5 操作约定入 quickstart |
| **K-21** | 冻结断言腐烂（RED-22′ 同款再发：V1 已漂移） | 假绿 / 漏检 | 承接义务 ①：P17 沙箱实测扫描全部 `persistence.__all__` 断言（RED-23…RED-28 已定位 6 处）；实现轮 MUST 重跑 acceptance 基线并登记（MUST NOT 只凭推理） |

---

## 增量 Implementation Sequencing（P17…P22 · 续 2026-12-08 的 P10…P16 · 供 `/speckit.tasks` 展开）

| 阶段 | 内容 | 产出 | 判据 |
|---|---|---|---|
| **P17 · 沙箱实测补全红点** | 沙箱副本加 `TypeCodec` + `with_registered_types` → 跑全量 → 实际变红项入清单（RED-23…RED-28 实测确认 · 宪法 v1.11.0 · **MUST NOT 只凭推理**） | 红点表补全 | 宪法 v1.11.0 |
| **P18 · 冻结断言预修** | RED-23…RED-28 拆分而不删（8→9 / 6→9 · 保留纪律注记 · V1 刷新 + V14 组骨架） | 6 处测试 / 工件改动 | SC-121 判据就位 |
| **P19 · `TypeCodec` + `_json.py` registry 通道** | `_types.py` frozen dataclass + `_json.py` 编解码可选参（D-28 / D-29 / D-30 / D-31 · R-15） | `_types.py` / `_json.py` + 构造级单测 | SC-115（解析顺序）· SC-116（受控解码） |
| **P20 · `with_registered_types` + 接线** | `sqlite.py` 登记 / 校验 / 浅克隆 + 编解码通道接线（`values` / `metadata` / `Interrupt.value` / `PregelTask.result` / pending writes）+ `__init__.py` `__all__` 8→9 | `sqlite.py` / `__init__.py` | FR-118 / FR-121 / FR-125 |
| **P21 · 单测 + 差分 + 门禁** | `test_sqlite_saver_duck_serde.py`（校验 / 语义 / 往返 / 零写入 / 链式）+ `test_b15f1_backend_parity.py` D-31…D-34 + AST/`sys.modules`/TOML 门禁 + 函数体内 `importorskip("pydantic")` 用例（R-16） | 测试文件 + 门禁 | SC-113…SC-120 · **假 SAME == 0** |
| **P22 · 文档同批 + 回归收口** | `COMPAT.md`（R-11）· 上游 specs 注记（R-14 · 承接-8…承接-13）· acceptance V14 全量 + `manual-verification.md` 增量段（R-13 · 含 IR-7 追认文字）· contracts/ + data-model 实现轮复核（R-17）· 下游登记（R-19）· 全量回归 + 行数实测（D-32 预算核对） | 见「增量 Project Structure」 | SC-121 · 全绿 · 承接义务 ①②③ 闭合 |

---

## 增量 Complexity Tracking（2026-12-20）

| 项 | 说明 | 处置 |
|---|---|---|
| 破本 spec 冻结面（`__all__` 8→9 + 新方法 + 新保留键） | F-1…F-4（X-11） | v1.8.0 全程序（IR-7）；发起者 2026-12-20 会话追认已获；拆分而不删 |
| 与上游分叉（通用对象 serde） | 上游 msgpack serde vs 自研 JSON 判别包装 + 显式登记 | `DIFF` 判词（X-10 / X-11 · P-31 / P-32）；假 SAME == 0 硬判据 |
| 受控反序列化 vs 上游 allowlist | 上游按允许类型清单解码；freegraph 只查实例登记表（零 import） | X-10 + L-5（读侧需同登记 · 操作约定）；AST 门禁 |
| 跨 feature 接线 6 条 | 承接-8…承接-13 | L-5 / L-6（各有 v1 owner）；**MUST NOT** 越界做 MemorySaver / async 第二套 / 门面 |
| 冻结断言 6 处 | RED-23…RED-28 | 承接义务 ① 同批扫描（P17 实测）；拆分而不删 |
| 行数 | ≈ 760 行（D-32 预算） | 实施期实测登记；不削减判据 |
| 门禁编号 | **零新增** | 复用 G3 / G21 / G23 / G25 等既有 |

---

## 增量 Notes（2026-12-20 · 覆盖 2026-12-08 增量 Notes 的对应条）

- **唯一权威**：冲突时以 **spec 2026-12-20 增量节**为准；本 plan 基线与 2026-12-08 增量
  部分**保留**，其中「`persistence.__all__` 零变更」（FR-116 旧口径）「唯一可登记形态 =
  `_DeltaSnapshot`」（裁定 16 旧口径 · allowlist 通道内仍有效）**已被取代** ⇒ 按 spec
  「增量取代注记」重读。
- **上游锚点**：`langgraph-checkpoint 4.3.2`（**.venv** 实装）· `langgraph-checkpoint-sqlite
  3.1.1`（uv 缓存**只读** · **未安装**）；P-31 / P-32 锚点沿用 spec §0 / P-11 的 2026-12-08
  重测行号；换版本 MUST 重新核实全部行号。
- **不越界**：不动 `MemorySaver`（H-8）· 不动 L1 `Checkpointer` 协议（B2F1 知情）· 不进门面
  （G18 · `freegraph.graph` 恒 11 符号）· 不做 async 第二套实现（B30F1 继承即得）·
  不做按路径 import 重建（受控红线 · 永不交付）· 不加表 / 不加列（FR-004）。
- **不造假**：未登记对象仍 `TypeError` + 零写入（SC-117）；`with_allowlist` 不制造假效果
  （SC-106 不变）；读侧未登记显式失败（SC-116 · 不静默降级）；差分判词三态（假 SAME == 0）。
- **PD-4…PD-7 已闭合**（research §6 D-28 / D-29 / D-30 / D-31）⇒ 无残留澄清。
- **下一步**：`/speckit.tasks` 展开 P17…P22；**MUST NOT** 跳过 tasks 直接 implement。
