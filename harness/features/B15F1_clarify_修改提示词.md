# B15F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B15F1 spec（`SqliteSaver` + `get_state` / `get_state_history` ·
> 已交付 · 2026-11-22 基线 · 2026-11-23 回溯修订（next-tasks 读取权威）·
> FR-001…FR-037 · 6 个用户故事 · 文末已有「B1F1 载体对齐」与「B2F1 增量承接」
> 两节）做「**SqliteSaver 十三法真实现 + 允许清单作用面 + DeltaChannel blob
> 序列化面 · v1.0 runtime 完整性**」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B15F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b15f1-sqlite-saver-state-history` 结尾。
> `.specify/feature.json` 已切到 B15F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B15F1（`SqliteSaver` + 状态历史 · 已交付 · 前置 B14F1 / B10F1 等 ·
后继 B27F1 / B28F1）** 的现有 spec 做一次**增量修订**：让磁盘持久化后端对齐上游
LangGraph 的**十三方法完整实现面 + 序列化集成面**
（`COMPAT.md` 的 **B15F1 行**（:47 ·「同上（8 + 5 方法 + async）；serde 差异保留
（`json` vs msgpack · 登记 DIFF）」——「同上」= B14F1 行的
`delete_for_runs` / `copy_thread` 真实现 + `prune` 等五新法；**async 归 B30F1 ·
不在本行销账**）· **串行步 10**（:95 ·「同上（Sqlite）」· 前置 = 步 9
**B14F1 ✅ 已交付**（2026-12-07 · 十三法真实现增量））· **`SqliteSaver` 机读行**
（:232 ·「部分等价（MIT 改编；`json` 序列化差异 · B15F1 X-05）」）· **功能域 D 行**
（:249 · 已销 MemorySaver 侧 · Sqlite 侧仍缺）· 以及 **B14F1 增量对本 feature 的
三条指名承接**（`specs/b14f1-checkpointer-memory-saver/spec.md` 增量节）：

- **D-10 / I-3**：「`SqliteSaver` MUST 照 B14F1 增量的**裁定 14**（六法实现来源
  分档 · 甲档上游同构 / 乙档自研 + X-09）/ **裁定 15**（`finished` 透明存取）/
  **裁定 16**（DeltaChannel ①②③）实现，并承接 **X-12** 的允许清单作用面」；
- **I-7 / L-2**：「`with_allowlist` 的**实际作用面**（序列化允许清单）属 B15F1 的
  序列化职责 ⇒ 落地后 B14F1 的 **SC-106 语义判据自动生效**」；
- **H-8 / D-08**（旧基线承接）：「B14F1 的 `delete_for_runs` / `copy_thread` 边界
  在本 feature 后端实现时重新评估；**不得回改 `MemorySaver` 行为**」。

即：

1. **六 stub 真实现补全（Sqlite 侧）**——`src/freegraph/persistence/sqlite.py` 的
   六个过渡 stub（`delete_for_runs`（:556）/ `copy_thread`（:559）/ `get`（:588）/
   `prune`（:591）/ `get_delta_channel_history`（:596）/ `with_allowlist`（:603）·
   现均 `raise NotImplementedError("... owner: B15F1")` · B2F1 增量同批所加）
   逐一给真实现——**语义与已交付的 `MemorySaver`（memory.py · 2026-12-07）逐法
   同款**（存储换成行 + 事务），`config_specs`（:584 · 现 `return []` = 上游缺省
   同款）维持「缺省即真实现」；
2. **`with_allowlist` 的实际作用面（X-12 / I-7 / L-2 的核心决策）**——freegraph
   **无 msgpack serde**（X-05 · 用标准库 JSON · `persistence/_json.py` ·
   channel-aware `__interrupt__` 编码先例已在）⇒ 上游「serde 允许清单」概念在
   freegraph 的**等价作用面**需要定义（Q2）；落地后 B14F1 SC-106 的语义判据
   （「允许清单真的约束可序列化载荷集」）**自动生效**；MUST NOT 制造假效果；
3. **`_DeltaSnapshot` blob 的 Sqlite 序列化能力**——blob 载体
   `freegraph.contracts._delta._DeltaSnapshot`（L1 · 单字段冻结数据类）已交付；
   Sqlite 侧是**真序列化**面（JSON 无法原生表达 dataclass 类型）⇒ 需要
   encode/decode 能力（channel-aware 先例同款 · Q3）；**写侧时机不在本 feature**
   （owner = B7F1 余量 / B27F1 · I-1 / L-1）；
4. **`finished` 载荷与调度账本的 Sqlite 往返**——`(value, finished)` /
   `(seen, finished)` 二元组经 JSON 列存取后**往返相等**（tuple/list 归一口径
   写死）；`scheduler["delta_channels"]` 键的**只读判定**在 Sqlite 侧同款生效
   （`prune` 保守缺省 · 键缺席 ⇒ 跳过该线程）；`metadata["run_id"]` 的
   `delete_for_runs` 判定同款（能力面 · 运行期填充归 B16F1 · L-4）；
5. **serde 差异的 DIFF 登记收口**——`json` vs 上游 msgpack（COMPAT :232 已登记
   X-05）：本增量把差异的**边界**写死（哪些载荷形状两侧可互读 / 不可互读 ·
   导出到第三方的数据形态），与「数据可导出」的圆满定义对齐。

并按 **v1.0 圆满定义**审计它的完整性（磁盘后端 = 「数据可导出、可被调用」的
**跨重启地基**——`SqliteSaver` 让快照 / 历史 / 中断现场**活过进程生命周期**，
是时间旅行 / 回放 / 导出到第三方平台的物理前提）。本次**只在 spec 层面工作**：

- 修改 `specs/b15f1-sqlite-saver-state-history/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B15F1 行 :47 状态 · 串行步 10 :95 · `SqliteSaver`
  机读行 :232 · 功能域 D 行 :249 的 Sqlite 侧销账）/ 上游 feature spec
  （**B14F1** 增量节的 L-2 生效注记回填 / **B28F1**（`finished` 语义消费 · 未立项）/
  **B27F1**（`ns` 载体 + DeltaChannel 写侧 · 未立项）/ **B30F1**（async · 步 29）/
  **B16F1**（`run_id` / `task_id`）/ **B7F1 余量**（写侧时机））/
  `specs/b5f1-channels/contracts/channel-contract.md` §8（消费侧核对）/
  `harness/verification/B15F1/acceptance.py`（**同批同步 —— 承接义务 ②**）/
  `plan.md` / `tasks.md` 的后续回溯修订义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；项目完结后若发现更优秀
   的 runtime 设计，应积极更新本项目（治理机制 = 宪法原则 XI「上游版本变化重新
   核实」+ 原则 XII「最优设计优先 · 破冻结面三条」+ COMPAT 维护规则——**机制已在，
   照章执行**）。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**；② **运行时事件流
   数据可导出**，能加载到第三方平台（如 **LangFuse**）；③ 图框架**不亲自实现交互式
   调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，让后续开发者基于图框架开发
   出自己的 IDE / RPA 工具。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B15F1 在其中的位置**：`MemorySaver` 只保证「进程内可取回」；**`SqliteSaver`
> 才让 checkpoint 数据「活过进程」**——这是「数据可导出」从**能力面**变成**物理面**
> 的一步（重启后仍可 `get_state_history` / 导出 / 被第三方工具读取）。六 stub 不除
> = 磁盘后端的「按 run 删除 / 线程复制 / 裁剪」三件**运维能力**缺位（数据只能进
> 不能整理 ⇒ 长期运行下库文件单调膨胀、不可治理）。`with_allowlist` 作用面则是
> 「可被调用」的边界契约——**哪些载荷可被序列化落盘**必须有确定答案，否则导出面
> 的行为不可预期。
> **参考** `harness/reports/图框架的行业定位.md`（§2.1 可视化三层 / §2.3 freegraph v1
> 取证 / §3 图框架提供哪一层 / §4 RPA 增益——IDE 边界与「数据面优先」的论据）。
> ⚠️ 该报告的旧定位已被 **COMPAT.md 的 v1 圆满清单**
> （2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 + 发起者本定义为准；报告仅取
> 分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B15F1 行**（:47）、§4.1 **串行步 10**（:95 · 前置步 9 ✅）、
   **`SqliteSaver` 机读行**（:232 · `json` 序列化差异 X-05 · `context` 不持久化 =
   上游同款）、**Checkpointer 协议行**（:175 · 十三法 · **MemorySaver 真实现已
   交付** / `SqliteSaver` 仍为过渡 stub 的现状 · 上游锚点行号以 **2026-12-07 重测
   真值**为准）、**B14F1 行**（:46 · 已销账部分 · 同款语义的参照）、**功能域 D 行**
   （:249）、覆盖表（:138-139 · B15F1 → B27F1 / B28F1）、§0 已对齐基线、
   `## v1 圆满清单` 的设计决定（v2 取消 / runtime 第一目标 / 可视化三点 /
   **缺组件不 pip** / 数据可导出可被调用 = 圆满）
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净 /
   V 人工验收 / VII 契约冻结 / VIII 证据与术语纪律 / X 兼容矩阵 + 署名头 /
   XI 上游优先（逐字 · 含怪癖 · 不抄依赖 · 版本重核实）/ XII 最优设计**；尤其
   **v1.7.0 / v1.17.0**（零依赖发行元数据 · `[otlp]` 唯一具名例外 ·
   **缺组件不 pip**）· **v1.8.0**（破冻结面三条 · 跨 feature 承接接线通则）·
   **v1.11.0**（判据级追溯 + 冻结断言清单实测化）· **v1.12.0**（三态标注一致））
3. `specs/b15f1-sqlite-saver-state-history/spec.md`（**旧基线** · 1248 行 ·
   FR-001…FR-037 · SC-001…SC-027 · 承接条款 H-1…H-12 · 2026-11-23 回溯修订
   （next-tasks 读取权威 / channel-aware `__interrupt__` 编码 / `get_state(None)`
   口径）——本增量**不得**与之矛盾）+ `contracts/` + `data-model.md` +
   `checklists/requirements.md`
4. **B14F1 增量节（本增量的语义母版 · 最重要的参照）**：
   `specs/b14f1-checkpointer-memory-saver/spec.md` 的
   `## 2026-12-07 B14F1 十三法真实现 + finished 载荷（增量）`——**裁定 14**（六法
   实现来源分档 · 逐方法锁定语义 · 含 `source == target` 无操作 X-13 / `prune`
   保守缺省 / `delete_for_runs` 按 `metadata["run_id"]`）、**裁定 15**（`finished`
   透明存取）、**裁定 16**（DeltaChannel ①②③ 拆分）、**X-09…X-13**（偏离登记）、
   **I-1…I-10**（承接条款 · 本 feature 被指名 **I-3 / I-7**）、**L-1…L-4**（当前
   限制 · **L-2 的生效条件 = 本增量**）、**R 表**（回溯义务 · R-12 已把 L-2 生效
   登记给 B15F1）；以及已交付的 `src/freegraph/persistence/memory.py`（十三法
   真实现 · 逐方法的**语义与怪癖参照**）
5. `src/freegraph/persistence/sqlite.py`（**现状**：单连接 + `check_same_thread
   =False` + `threading.Lock` + WAL（已冻结）；schema = `checkpoints` / `writes`
   两表（**无 blobs 表** · 已有 `checkpoint_ns` 列 DEFAULT ''）；`_json.py` 的
   纯 JSON serde + channel-aware `__interrupt__` 编码先例；六 stub 位置 :556 /
   :559 / :588 / :591 / :596 / :603 · `config_specs` :584 现 `return []`）+
   `src/freegraph/persistence/_json.py`
6. **B5F1 增量承接面**：`specs/b5f1-channels/contracts/channel-contract.md`
   **§8.1–§8.7**（各通道 `checkpoint()` 载荷形状 · 已冻结）+ **§8.12 I-8-3**
   （已回填「①②③ → B14F1 已兑现 · ④⑤ 指名 owner」）+
   `src/freegraph/contracts/_delta.py`（`_DeltaSnapshot` / `DeltaChannelHistory` ·
   L1 · 已交付）+ `src/freegraph/persistence/_delta_replay.py`（回放原语 · 已交付）
7. 上游源码（**行号 MUST 在 clarify 轮重新核实** · 2026-12-07 重测真值已给）：
   - `langgraph/checkpoint/base/__init__.py`（十三法锚点：`config_specs :241` ·
     `get :250` · `get_tuple :262` · `list :277` · `put :301` · `put_writes :324` ·
     `delete_thread :344` · `delete_for_runs :355` · `copy_thread :374` ·
     `prune :398` · `get_delta_channel_history :607` · `get_next_version :721` ·
     `with_allowlist :742` · `DeltaChannelHistory :150-182` ·
     `counters_since_delta_snapshot :62-81` · async 十法真值
     `:441,453,468,493,516,536,547,565,585,680` —— **只登记不实现**（B30F1））
   - **`langgraph-checkpoint-sqlite 3.1.1`**（MIT · **未装入 `.venv`** ·
     源码在 uv 缓存 `/home/ctyun/.cache/uv/archive-v0/UtTk-BJ9thKpSH0Q/langgraph/
     checkpoint/sqlite/__init__.py` · 645 行 · **只作语义参照 · MUST NOT pip 安装**
     ——「缺组件不 pip」· 宪法 v1.7.0）：上游 `SqliteSaver` 的 msgpack serde /
     `checkpoint_blobs` 表 / `with_allowlist` 的 serde 派生——**本增量逐条对照后
     登记「等价形态 / 不可对位」**
   - `langgraph/checkpoint/memory/__init__.py`（上游 `InMemorySaver` · 乙档三法
     未覆写的事实参照）
8. `harness/proposals/立项书.md`：**§3.5 支持矩阵**（「SQLite 后端（B15F1）在
   Windows 上存在文件锁差异 → B15F1 须在 Windows CI 上跑并发写用例」——既有义务 ·
   增量核对）· §4.6 Postgres 行（:338 · 同款协议第三后端 · 触发条件另议）·
   §5.2 B15F1 行（M3 · 「历史快照可枚举」）
9. `harness/reports/图框架的行业定位.md`（可视化三层 / 数据面 / IDE 边界 ——
   圆满定义镜头的分析框架；**旧定位已被 COMPAT v1 清单取代**）
10. 当前代码 / 工件（只读）：`tests/persistence/test_sqlite_saver.py` ·
    `tests/differential/test_b15f1_state_parity.py`（既有差分 · 注意其
    `langgraph.checkpoint.sqlite` 缺席即 skip 的先例）·
    `harness/verification/B15F1/acceptance.py` + `manual-verification.md`（现状）·
    `harness/features/README.md`（2026-12-07 状态更新块 · B15F1 被指名 I-3 / I-7）·
    `harness/features/B15F1_SqliteSaver与状态历史.md` 文末的
    「2026-12-07 承接注记」（I-3 / I-7 已登记）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 代码 / 文档现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11 / B14F1 增量 2026-12-07） |
|---|---|
| 旧 spec 抬头「**不实现** Postgres / async（**v2**）」 | **v2 已取消**（COMPAT 设计决定 1 · 2026-11-26）⇒ 一律按 **v1 圆满清单**重读；async 归 **B30F1**（步 29）· Postgres 触发条件另议（立项书 :338）——**都不是「留给 v2」** |
| 六 stub「`raise NotImplementedError`」（sqlite.py :556…:603） | **现状即过渡态**（B2F1 增量 D-26 同款）⇒ 本增量**移除 stub 给真实现**；语义母版 = **已交付的 `MemorySaver`**（B14F1 增量裁定 14 逐方法锁定 · 含 X-09 / X-13 登记） |
| 旧承接 H-8 / D-08「`delete_for_runs` / `copy_thread` 在 v1 抛 `NotImplementedError` · 本 feature 重新评估后**仍保持未实现**？」 | **已被 B14F1 增量取代**：MemorySaver 侧已给真实现（自研 · X-09）⇒ D-08 的「重新评估」答案是「**同款真实现**」（不得回改 MemorySaver · H-8 后半句仍有效）⇒ 旧措辞按「拆分而不删」标注为历史 |
| B14F1 旧承接 D-01「`get_state` / `get_state_history` 归 B15F1」 | **已兑现**（2026-11-23 已交付 · 含 next-tasks 读取权威）⇒ 本增量**不重开**读取面；只做十三法 + 序列化面 |
| COMPAT :47 B15F1 行「同上（8 + 5 方法 + **async**）」 | **async 不属本行销账**（归 B30F1 · COMPAT :175 已登记 · B14F1 增量同批裁定）⇒ 销账措辞**不得**把 async 算进本增量 |
| 「serde 差异保留（json vs msgpack · 登记 DIFF）」只有一句话 | 本增量把差异**边界**写死：哪些载荷形状两侧可互读（纯 JSON 可表达集）/ 不可互读（msgpack 专有形态）/ freegraph 侧的**等价物**（`_DeltaSnapshot` 的 channel-aware 编码）⇒ 与「数据可导出」对齐（Q3 / Q5） |
| `with_allowlist` 在 freegraph「只交付方法面」（B14F1 L-2） | **L-2 的生效条件 = 本增量**（I-7 指名 B15F1 序列化职责）⇒ 本增量定义 JSON serde 面的**等价作用面**（Q2）；落地后 B14F1 SC-106 语义判据自动生效（回填义务登记）；MUST NOT 制造假效果 |
| schema 无 `checkpoint_blobs` 表（上游有） | freegraph **不加表**为默认倾向（两表 + JSON 列已承载全部现有载荷）——是否需要对位 blobs 表按 **Q3** 裁定（**只加能力、不越界做写侧**） |
| 版本口径旧计数 | **承接义务 ③ 现行口径**：门面 **10** / 契约层 **27** / runtime **32** / COMPAT 机读段 **33** 行 · L1 协议十三法（返回类型已收紧 · `CheckpointTupleShape` 形状镜像）· persistence 层符号面按**现行**重读 |

### 5. B15F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B15F1 行（:47 · 串行步 10）、B14F1 增量的指名承接（D-10 /
I-3 / I-7）与 v1.0 圆满定义：

1. **六 stub 真实现（Sqlite 侧 · 语义与 `MemorySaver` 逐法同款）**：
   - `delete_for_runs`：按快照 `metadata["run_id"]` 删行 + 幂等 + 隔离 +
     X-10 STRICTER（非序列 / 元素非 `str` ⇒ `TypeError`）；
   - `copy_thread`：**完整父链**（全部快照行 + writes 行）+ 保留原 id 与父链指向 +
     计数器独立 + 幂等 + **`source == target` 无操作**（X-13）+ X-10；
   - `prune`：两策略 + `scheduler["delta_channels"]` 键**只读判定**（从 JSON
     metadata 列解析）+ **键缺席 ⇒ 整体跳过**（K-11 安全底线同款）+ 非法
     `strategy` ⇒ `ValueError` + 原子性（事务）；
   - `get`：委托 `get_tuple` ⇒ `.snapshot` / 未命中 `None`（甲档上游同构）；
   - `get_delta_channel_history`：与 MemorySaver 同款父链走查（`parent_config`
     从行重建）· `{writes, seed?}` 契约（L-1：写侧未接线前 `seed` 恒缺省）；
   - `with_allowlist`：`self` 早退（已交付语义保持）+ **作用面按 Q2 落地**；
   - `config_specs`：维持 `return []`（上游缺省同构 · property 纪律不变）。
2. **serde 面收口**：`finished` 二元组 / `_DeltaSnapshot`（按 Q3）/ 调度账本的
   JSON 往返**判据化**（往返相等率 100% · tuple/list 归一口径写死）；
   `json` vs msgpack 的差异边界表（可互读集 / 不可互读集 / 等价物）。
3. **事务与并发口径**：六法写操作的事务原子性（失败回滚 · 无半成品 · 同 FR-031
   口径）；既有单连接 + Lock + WAL 冻结面**不动**；Windows 并发写用例为既有义务
   （立项书 §3.5）——增量为六法补并发用例（不新承诺跨进程串行）。
4. **差分测试**：三层（Q4）——① **Sqlite vs Memory 同契约对跑**（无外部依赖 ·
   十三法可观察行为同构）；② 图级挂 Sqlite 回归（既有夹具）；③ 上游
   `langgraph-checkpoint-sqlite` 语义参照对拍（**缺席即 skip · MUST NOT pip**）。
   判词三态 · **假 SAME == 0**（乙档三法对上游 = `DIFF · 上游无实现`——上游
   `SqliteSaver` 同样未覆写基类三法，clarify 轮实证）。
5. **验收脚本同批同步**（`harness/verification/B15F1/acceptance.py` —— 承接义务
   ②）与**既有冻结断言扫描**（承接义务 ①：`test_sqlite_saver_new_methods_fail_
   explicitly`（`tests/runtime/test_compiled_graph_increment.py` · 现断言
   **仍抛**）等会变红的既有断言 MUST 在 spec 回溯义务表列全 —— B5F1 教训
   **15 处 / 11 文件**；B7F1 教训 acceptance 腐烂 **7 类**；B14F1 教训
   RED-16「漏检五新方法」）。
6. **零依赖红线断言**：真实现路径零第三方 import（标准库 `sqlite3` 已在 ·
   AST / `sys.modules` 门禁 · `dependencies = []` 不变 · **上游 sqlite saver
   只读源码不安装**）。
7. **下游承接登记**：**B14F1**（L-2 生效注记回填 · SC-106 语义判据激活）·
   **B28F1**（`finished` 语义消费 · Sqlite 侧同款生效）· **B27F1**（`ns` 载体 +
   DeltaChannel 写侧 · 步 22）· **B30F1**（async · Sqlite 侧 async 变体）·
   **B16F1**（`run_id` 运行期填充 ⇒ `delete_for_runs` 真实数据 · L-4 生效）·
   **B7F1 余量**（写侧时机 · I-1）⇒ 「立项 / 补做时核对承接 + 核对
   「当前限制与判据生效条件」表」注记 + `harness/features/README.md` 登记 +
   对应提示词初稿承接注记。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点；只问下面这些「上游有多个可选形态 / 与现有冻结面或宪法
冲突 / v1.0 圆满定义需要拍板」的点。

#### Q1. 步 10 的范围边界（五项张力的处置）

COMPAT 步 10 写「同上（Sqlite）」，但行内含 async（归 B30F1）；`ns` 依赖 B27F1；
`run_id` 运行期填充归 B16F1；DeltaChannel 写侧时机归 B7F1 余量 / B27F1。

- **A（推荐）**：**本增量交付「Sqlite 侧六法真实现（语义与 MemorySaver 逐法同款）
  + `finished` / 账本 JSON 往返判据 + `with_allowlist` 作用面（Q2）+ `_DeltaSnapshot`
  序列化能力（Q3）+ serde 差异边界表」**（可独立验收）；`ns`（owner **B27F1**）/
  async（owner **B30F1**）/ `run_id` 填充（owner **B16F1** · L-4）/ 写侧时机
  （owner **B7F1 余量 / B27F1** · I-1）**登记为余量 + owner**。理由：① 与 B14F1
  增量的范围裁定**同款**（每步独立可验收 · COMPAT 串行原则）；② 各余量的载体 /
  语义都不在本 feature 的层内，硬做 = 越界；③ **MUST NOT 回改 `MemorySaver`**
  （H-8 后半句 · 两后端行为一致性由 Q4 ① 的对跑判据保证）。
- **B**：连 `ns` / async 一起做 —— 载体不存在（B27F1 / B30F1 未立项）= 范围爆炸。
- **C**：自定义组合（你指定）。

#### Q2. `with_allowlist` 的实际作用面（X-12 / I-7 / L-2 的核心决策）

上游语义：`with_allowlist` 派生**带附加 msgpack 允许清单的 serde**（serde 未变 ⇒
返回 `self`）——作用面 = 「哪些类型可被序列化落盘」。freegraph **无 msgpack**
（X-05 · 标准库 JSON）⇒ 需要一个**等价作用面**才能让 I-7 指名兑现、L-2 生效。

- **A（推荐）**：**JSON serde 的「序列化门禁」等价语义** —— 附加清单登记「额外
  允许序列化的载荷形态」；`put` / `put_writes` 序列化时，**清单外且 JSON 不可
  原生表达的形态**（如任意 dataclass 实例）⇒ **显式失败**（确定性失败信号 ·
  STRICTER 登记）；纯 JSON 可表达集**恒可序列化**（不因清单收窄——收窄已落盘
  数据的可读性违背「数据可导出」）。`self` 早退 / 浅克隆语义不变（已交付）。
  判据：SC-106 语义判据 = 「清单外不可表达形态在 `put` 时显式失败 + 清单内
  往返相等」。理由：① 与上游「允许清单约束可序列化集」语义**同构**（载体不同、
  方向相同）；② 失败信号确定（不静默丢数据）；③ 不制造假效果（SC-106 明列）。
- **B**：登记「作用面依赖 msgpack 载体 ⇒ freegraph 两后端都只保留方法面」——
  I-7 指名落空、L-2 永不生效（与 B14F1 增量的「不留死账」纪律冲突 · 不推荐）。
- **C**：自定义组合（你指定 —— 例如「清单只影响**导出 API** 的过滤」等其它
  作用面形态）。

#### Q3. `_DeltaSnapshot` blob 的 Sqlite 序列化形态（读侧已交付 · 写侧未接线）

blob 载体（L1）与回放原语（L4）已交付；写侧时机归 B7F1 余量 / B27F1（I-1）⇒
Sqlite 侧**当前没有 blob 写入源**，但序列化能力应当就位（否则 I-1 接线时 Sqlite
侧要二次返工）。

- **A（推荐）**：**channel-aware JSON 编码能力同批交付** —— 沿用既有
  `__interrupt__` 的 channel-aware 先例（2026-11-23 裁定）：`_DeltaSnapshot` 值
  编码为带判别键的 JSON 形态（如 `{"__delta_snapshot__": <value>}`），读回重建
  为 `_DeltaSnapshot` 实例；**判据 = 编码往返相等**（构造级单测即可验收 ·
  不依赖写侧接线）；**不加 blobs 表**（两表 + JSON 列已承载）；写侧时机仍归
  B7F1 余量 / B27F1（接线后 Sqlite 侧能力自动可用）。理由：① 与「完整集成面」
  一致（裁定 16 的 Sqlite 对位）；② 判别键编码是本项目**已裁定**的先例形态
  （非新发明）；③ 往返相等可独立验收。
- **B**：只交付读侧走查（`get_delta_channel_history` Sqlite 版），blob 编解码
  登记为「I-1 接线时再做」—— I-1 接线时 Sqlite 侧要二次返工（且届时是跨 feature
  的隐式依赖 · 不推荐）。
- **C**：对位上游加 `checkpoint_blobs` 表 —— 改变已冻结 schema（迁移成本 +
  与「两表已承载」事实不符 · 不推荐，除非实证 JSON 列承载不了）。

#### Q4. 差分与一致性测试的深度

上游 `langgraph-checkpoint-sqlite` **未装入 `.venv`**（缺席即 skip 有先例 ·
`tests/differential/test_b15f1_state_parity.py`）；源码在 uv 缓存（只读参照 ·
**MUST NOT pip**）。

- **A（推荐）**：**三层**——① **Sqlite vs Memory 同契约对跑**（同一操作序列在
  两后端各跑一遍 ⇒ 十三法可观察行为**逐项同构** · 纯本地无外部依赖 · 这是
  「两后端一致性」的**主判据**，直接服务 H-8「不得回改 MemorySaver」与
  D-10「同款实现」）；② **图级回归**（挂 Sqlite 的既有夹具 · 快照 / 历史 /
  恢复不破坏）；③ **上游语义参照**（uv 缓存源码逐条对照 `delete_for_runs` /
  `copy_thread` / `prune` / `with_allowlist` 的**是否覆写**事实 —— 实证乙档三法
  对上游 = `DIFF · 上游无实现` 同款判词 · 判词三态 · 假 SAME == 0）。
  理由：① 两后端同构是本增量**独有**的判据（B14F1 增量没有对偶后端）；
  ② 上游缺席不阻塞验收（skip 纪律）；③ 参照实证满足原则 XI 锚点纪律。
- **B**：只做单测（不两后端对跑）—— 「同款实现」失去可判定形式（不推荐）。
- **C**：把上游 sqlite saver 装进 dev 依赖组对跑 —— 违反「缺组件不 pip」的
  审慎面（uv 缓存只读已够参照 · 除非你明确要对拍**行为**而非源码）。

#### Q5. 事务原子性与并发口径（六法写面）

六法含批量写操作（`copy_thread` 全链复制 / `prune` 批删）；既有冻结面 =
单连接 + `check_same_thread=False` + `threading.Lock` + WAL。

- **A（推荐）**：**每方法一个事务**（`BEGIN`…`COMMIT` · 失败 `ROLLBACK` · 无
  半成品 —— 与 B14F1 FR-031「一次 put 原子提交」同款口径落到行存）；既有锁 /
  WAL / 连接形态**零改动**；**不新承诺跨进程串行**（既有裁定原样）；Windows
  并发写用例为既有义务（立项书 §3.5）——增量为六法补**同进程并发**用例
  （两线程同时 `copy_thread` / `prune` 不串扰）。理由：① 原子性是 B14F1 已锁定
  的纪律（不得因换后端而弱化）；② 冻结面零改动 = 回归风险最小。
- **B**：逐语句自动提交 —— 失败留半成品（悬挂 writes 行 · 违背原子性纪律 ·
  不推荐）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B15F1 SqliteSaver 十三法真实现 + 序列化面（增量）`；旧
   `## Clarifications` / 承接条款 H-1…H-12 / FR-001…FR-037 / SC-001…SC-027 /
   6 个用户故事 / `## Upstream Parity` **保留**，但逐条标注哪些是历史、哪些被本
   增量替代（**不要留下两套互相矛盾的 MUST**）；文末既有的「B1F1 载体对齐」
   「B2F1 增量承接」两节**原样保留**；增量 FR 编号**紧接 FR-037**（或按 B14F1
   增量惯例另起 FR-101 段——clarify 轮定一种并写死）。
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 对跑场景），至少覆盖：
   - 六 stub 移除后的**两后端同构**真实现（逐方法：语义 + 怪癖 + 失败信号 ——
     上游锚点逐条标注 `langgraph 1.2.11` + `路径:行号` · clarify 轮重核 ·
     上游 sqlite saver 参照标注 uv 缓存路径 + 版本 3.1.1）；
   - `finished` / 调度账本 / `_DeltaSnapshot`（按 Q3）的 **JSON 往返相等**；
   - `prune` 的 `delta_channels` 保守缺省（键缺席 ⇒ 整体跳过 · Sqlite 侧同款）；
   - `with_allowlist` 作用面（按 Q2 · SC-106 语义判据激活的可判定形式）；
   - **事务原子性**（按 Q5 · 失败回滚 · 无悬挂行）；
   - **零依赖红线**（真实现路径零第三方 import · 上游 sqlite saver **不安装** ·
     AST / `sys.modules` 门禁 · 依赖闭包空集恒绿）；
   - **既有冻结面**：`MemorySaver` **零改动**（H-8）；`get_state` /
     `get_state_history` / next-tasks 读取权威**零改动**；L1 协议面**零改动**
     （返回类型已于 B14F1 增量收紧 · `SqliteSaver` 结构化满足即可）；
     schema 变更按 Q3（默认**不加表**）；async **零实现**（B30F1）。
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / freechain 再说」；
   每条缺口给 **v1 owner**（本 feature / B28F1 / B27F1 / B30F1 / B16F1 /
   B7F1 余量）。
4. **上游证据**：每条上游引用标注版本 + `路径:行号`（§3.7 已给 2026-12-07 重测
   真值；clarify 轮 MUST **重新核实**，不得沿用其他补丁版行号；行为断言 MUST 有
   实测支撑——原则 XI「上游锚点纪律」· 尤其上游 `SqliteSaver` 对乙档三法的
   **覆写事实** / `with_allowlist` 的 serde 派生细节 / `checkpoint_blobs` 表的
   用途——只读源码即可支撑「是否覆写 / 形态」类断言，**行为断言**须实跑）。
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b15f1-sqlite-saver-state-history/spec.md`（本轮落点）
   - `COMPAT.md`（B15F1 行 :47 状态 · 串行步 10 :95 · `SqliteSaver` 机读行 :232 ·
     功能域 D 行 :249 的 Sqlite 侧销账 —— **注意**：async / `ns` / `task_id` /
     `run_id` 填充**不得**随之销账）
   - `specs/b14f1-checkpointer-memory-saver/spec.md`（**L-2 生效注记回填** ·
     「当前限制与判据生效条件」表的 L-2 行 · SC-106 语义判据激活声明）
   - `specs/b5f1-channels/contracts/channel-contract.md` §8.12（消费侧核对 ——
     I-8-3 的 Sqlite 侧对位注记）
   - `harness/verification/B15F1/acceptance.py` + `manual-verification.md`
     （**同批同步** —— 承接义务 ② · 新断言 + 覆盖率基线处置）
   - 下游：**B28F1**（`finished` 语义消费）/ **B27F1**（`ns` + 写侧）/
     **B30F1**（async · Sqlite 变体）/ **B16F1**（`run_id` · L-4 生效）/
     **B7F1 余量**（写侧时机）⇒ 「立项 / 补做时核对承接」注记 +
     `harness/features/README.md` 登记 + 对应提示词初稿承接注记
   - `src/freegraph/persistence/sqlite.py`（实现落点 · 登记给 tasks · 本轮不动）·
     `src/freegraph/persistence/_json.py`（若 Q2 / Q3 涉及编码扩展 · 同批）
   - `tests/`（单测 + 两后端对跑 + 零 import 门禁 + **既有冻结断言扫描清单** ——
     承接义务 ①：`test_sqlite_saver_new_methods_fail_explicitly`
     （`tests/runtime/test_compiled_graph_increment.py` · 现断言**仍抛**）/
     `test_sqlite_saver.py` 的 stub 相关断言 / 计数断言 / 契约守卫等 · 沙箱实测
     补全（宪法 v1.11.0 · **MUST NOT 只凭推理**））
   - `specs/b15f1-sqlite-saver-state-history/contracts/` + `data-model.md`
     （契约修订 · 实现轮同批）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
7. **澄清完成后**：写回 `specs/b15f1-sqlite-saver-state-history/spec.md`；重新校验
   `specs/b15f1-sqlite-saver-state-history/checklists/requirements.md`（若存在）；
   在完成报告中列出「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B15F1 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 冲突的「现行」MUST；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：六法真实现逐条有上游锚点 + MemorySaver 同款母版引用；
  `finished` / `_DeltaSnapshot` / `ns` / async / `run_id` / 写侧时机的归属在本
  增量 spec 中写死；**没有「留给 v2」的 runtime 项**；
- **两后端一致性**有可判定判据（Q4 ① 对跑）；**MUST NOT 回改 MemorySaver**；
- **零依赖红线不破**：上游 sqlite saver 只读参照不安装（宪法 v1.7.0 / v1.17.0 ·
  缺组件不 pip）；
- **承接义务三条已登记**：① 既有冻结断言扫描清单（沙箱实测）②
  acceptance.py 同批同步 ③ 现行口径重读（门面 10 / 契约层 27 / runtime 32 /
  COMPAT 机读段 33 行 · L1 协议十三法）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B15F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B15F1 是 COMPAT §4.1 的**第 10 步**（前置 = 第 9 步 **B14F1 ✅
  已交付**（2026-12-07 · 十三法真实现增量））；**后继**：步 16 **B28F1**（defer
  兑现）→ 步 22 **B27F1**（`checkpoint_ns` 载体 + DeltaChannel 写侧）→
  步 29 **B30F1**（async）。覆盖表（:138-139）：B15F1 → B27F1 / B28F1。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · 数据面 · IDE
  边界；**注意旧定位已被 COMPAT v1 清单取代**）· `harness/docs/oss/python/langgraph/`
  官方文档（checkpoint / sqlite 相关散文对照）· `COMPAT.md` 的 B15F1 / B14F1 /
  B2F1 行 / `SqliteSaver` 机读行 / 功能域 D 行 / 覆盖表。
- **承接义务（现行）**：① 破冻结面的 feature MUST **同批扫描既有冻结断言**
  （B5F1 教训 15 处 / 11 文件 · B7F1 教训 acceptance 腐烂 7 类 · B14F1 教训
  RED-16 漏检五新方法）；② MUST **同批同步对应
  `harness/verification/<feature>/acceptance.py`**；③ 引用公开面时按**现行口径**
  重读 —— 门面 **10** / 契约层 **27** / runtime **32** / COMPAT 机读段 **33** 行 ·
  L1 协议**十三法**（返回类型已收紧）。
- **B15F1 增量的既有承接**（已落 `specs/b14f1-checkpointer-memory-saver/spec.md`
  增量节 + `harness/features/B15F1_SqliteSaver与状态历史.md` 文末「2026-12-07
  承接注记」）：**I-3**（Sqlite 侧同款十三法真实现 · 照 B14F1 裁定 14/15/16）·
  **I-7 / L-2**（允许清单作用面 = 本 feature 序列化职责 · 落地后 B14F1 SC-106
  语义判据自动生效）· **H-8 / D-08**（不得回改 MemorySaver）· L-4（`run_id`
  填充归 B16F1）· I-1（写侧时机归 B7F1 余量 / B27F1）。
