# B14F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B14F1 spec（Checkpointer 协议 + `MemorySaver` · 已交付 ·
> 2026-11-22 基线 · 13 条形态锁定裁定 · 6 个用户故事 · 文末已有「B1F1 载体对齐」
> 与「B2F1 增量承接（2026-12-04）」两节）做「**十三法真实现补全 + `finished`
> 载荷持久化 + DeltaChannel 快照面 · v1.0 runtime 完整性**」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B14F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b14f1-checkpointer-memory-saver` 结尾。
> `.specify/feature.json` 已切到 B14F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B14F1（Checkpointer 协议 + `MemorySaver` · 已交付 · 前置 B2F1 / B7F3 /
B10F1 等 · 后继 B15F1）** 的现有 spec 做一次**增量修订**：让持久化层对齐上游
LangGraph 的**十三方法完整实现面 + 通道载荷持久化集成**
（`COMPAT.md` 的 **B14F1 行**（:46 ·「`delete_for_runs` / `copy_thread` **真实现**
（现抛 `NotImplementedError`）；补 `prune` / `config_specs` / `with_allowlist` /
`get_delta_channel_history`；async 变体」）· **串行步 9**（:94 ·「`delete_for_runs` /
`copy_thread` **真实现**；`prune` 等；载荷加 `finished` / `ns`」· 前置 = 步 8
**B7F1 ✅ 已交付**（2026-12-06 · 含 `finish()` 收官增量 · `finished` 位持久化的
**上游形状**已登记）· **功能域 D 行**（:249 ·「缺 `delete_for_runs` / `copy_thread`
真实现 + `prune` 等 5 方法 + async；缺 `task_id`；无 Store / Postgres / async」）），即：

1. **十三法真实现补全**——`MemorySaver` 的六个过渡 stub（`delete_for_runs` /
   `copy_thread` / `get` / `prune` / `get_delta_channel_history` / `with_allowlist` ·
   现均 `raise NotImplementedError("... owner: B14F1")` · B2F1 增量同批所加 ·
   research **D-26**）逐一给**上游同构**的真实现；`config_specs`（property · 现
   `return []` = 上游缺省同款 · 2026-12-06 CI 修复 · D-26 补记）按上游语义实证后
   定「维持缺省即真实现」或补实际内容；
2. **`finished` 位载荷持久化**——B5F1 增量的 AfterFinish 载体通道
   （`LastValueAfterFinish` / `NamedBarrierValueAfterFinish`）的 `checkpoint()`
   载荷形状**已冻结**（`(value, finished)` / `seen` / `(seen, finished)` /
   恒 `_MISSING` · `specs/b5f1-channels/contracts/channel-contract.md` §8.1–§8.7）
   ⇒ saver 侧的**存取集成**归本增量（**I-8-3**）；B7F1 收官增量登记的「版本位写
   checkpoint 的**上游形状**」（`pregel/_algo.py:339` 的 `channel_versions` 推进
   形状）一并核实登记；defer 四件套的 `finished` 位**与 B28F1 共担**（语义消费面
   归 B28F1 · 本增量只交付**存取**）；
3. **DeltaChannel 快照集成面**——`_DeltaSnapshot` blob / `replay_writes` /
   `get_delta_channel_history` 真实现（B2F1 协议 stub 已在）—— ⚠️ 上游
   `langgraph/channels/delta.py` 为 **Beta**（B5F1 治理登记 **DR-7**）⇒ 契约冻结
   与通道侧**同批**设计（B5F1 契约 §8.7 已冻结载荷形状）；
4. **`ns`（checkpoint_ns）维度的处置**——COMPAT 步 9 写「载荷加 `finished` / `ns`」
   但 `checkpoint_ns` 的**载体**依赖 **B27F1**（步 22 · 未立项）⇒ **登记或延迟**
   按 Q1 裁定（与 B7F1 收官增量的 `checkpoint_ns` 处置**同款**张力）；
5. **十三法的载荷形状与返回类型收紧**——B2F1 增量承接节已登记「`Any` 占位的收紧
   经**契约修订**流程冻结」⇒ 本增量落地（只收紧 / 等价 · 触碰 L1 协议面 ⇒ 走
   宪法 v1.8.0 规则）。

并按 **v1.0 圆满定义**审计它的完整性（持久化层 = 「状态快照 / 待写入 / 调度账本
如何落盘与取回」的**数据地基**；`COMPAT.md` 功能域 D 行的缺口中，**本增量销**
「`delete_for_runs` / `copy_thread` 真实现 + `prune` 等 5 方法」（若 Q1 = 推荐批）
—— **async 不销**（归 B30F1 · 串行步 29）· **`ns` 不销**（依赖 B27F1）·
**`task_id` 的归属核对后登记**（若归 B16F1 则只登记不实现））。
本次**只在 spec 层面工作**：

- 修改 `specs/b14f1-checkpointer-memory-saver/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B14F1 行状态 · 串行步 9 · 功能域 D 行销账）/
  下游 spec（**B15F1**（SqliteSaver 侧同款五法真实现 · 边界划清）/ **B28F1**
  （`finished` 位语义消费 · 尚未立项）/ **B27F1**（`checkpoint_ns` 载体 · 尚未
  立项）/ **B30F1**（async 变体 · 步 29）/ **B16F1**（`task_id` 归属核对））/
  `specs/b5f1-channels/contracts/channel-contract.md` §8（I-8-3 的消费侧回填）/
  `harness/verification/B14F1/acceptance.py`（**同批同步 —— 承接义务 ②**）/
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

> **B14F1 在其中的位置**：持久化层是「**数据可导出**」的**存储地基**——
> `get_state_history` / `get_delta_channel_history` / `copy_thread` 等读侧能力
> 是**时间旅行 / 回放 / 导出到第三方平台**的数据源；`finished` 位载荷持久化是
> **defer 语义跨运行存活**的前提（B28F1 的消费面）。没有真实现的十三法 =
> 协议面「摆着好看」而**数据不可被取回** ⇒ 直接违背圆满定义第 3 条。
> **参考** `harness/reports/图框架的行业定位.md`（§2.1 可视化三层 / §2.3 freegraph v1
> 取证 / 定位结论）。⚠️ 该报告的旧定位已被 **COMPAT.md 的 v1 圆满清单**
> （2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 + 发起者本定义为准；报告仅取
> 分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B14F1 行**（:46）、§4.1 **串行步 9**（:94 · 前置步 8 ✅）、
   **Checkpointer 协议行**（:175 · 十三法 · B2F1 增量 2026-12-04 · 过渡 stub 现状 ·
   上游锚点行号清单）、**B15F1 行**（同款五法 · Sqlite 侧）、**功能域 D 行**（:249）、
   §0 已对齐基线、`## v1 圆满清单` 的设计决定（v2 取消 / runtime 第一目标 /
   可视化三点 / **缺组件不 pip** / 数据可导出可被调用 = 圆满）
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净 /
   V 人工验收 / VII 契约冻结 / VIII 证据与术语纪律 / X 兼容矩阵 + 署名头 /
   XI 上游优先（逐字 · 含怪癖 · 不抄依赖 · 版本重核实）/ XII 最优设计**；尤其
   **v1.7.0 / v1.17.0**（零依赖发行元数据 · `[otlp]` 唯一具名例外）·
   **v1.8.0**（破冻结面三条 · 跨 feature 承接接线通则）· **v1.11.0**（判据级追溯 +
   冻结断言清单实测化））
3. `specs/b14f1-checkpointer-memory-saver/spec.md`（**旧基线** · 960 行 · 13 条
   形态锁定裁定 · 6 个用户故事 · 裁定 4「**双命名空间**版本号」与裁定 3
   `CheckpointTuple` 三字段 / 裁定 13 失败信号——本增量**不得**与之矛盾）+
   `contracts/`（该目录下的 checkpoint 契约）+ `checklists/requirements.md`
4. **B2F1 增量承接节**（spec 文末「B2F1 增量承接（2026-12-04）」—— 十三法 /
   D-26 stub 清单 / async 归 B30F1 的**既有登记**）+
   `src/freegraph/contracts/protocols.py` 的 `Checkpointer` 十三方法签名 +
   `src/freegraph/persistence/memory.py`（六 stub 现状 · `config_specs` 的
   `return []`）
5. **B5F1 增量承接面**：`specs/b5f1-channels/contracts/channel-contract.md`
   **§8.1–§8.7**（各通道 `checkpoint()` 载荷形状 · **已冻结**）+ **§8.12 I-8-3**
   （saver 存取集成归 B14F1）+ `src/freegraph/runtime/defer_channels.py`（两个
   AfterFinish 类的 `checkpoint()` / `from_checkpoint()` 已交付）+
   `src/freegraph/runtime/`（`DeltaChannel` · Beta · DR-7）
6. **B7F1 收官增量承接面**：`specs/b7f1-superstep-loop/spec.md` 增量节（`finished`
   位持久化的上游形状登记 · 裁定 38–43）+ `src/freegraph/runtime/superstep.py`
   （`SchedulerState.to_checkpoint` / `from_checkpoint` · `channel_versions`）
7. `specs/b15f1-sqlite-saver-state-history/spec.md`（**边界**：同款五法的 Sqlite
   侧真实现归 B15F1 —— 本增量只做 `MemorySaver`）+
   `src/freegraph/persistence/sqlite.py`（同款 stub · owner B15F1）
8. `harness/proposals/立项书.md`：**§4.6 defer 行**（:341 · 四方回溯清单 ——
   「B14F1 · B15F1（`finished` 位 · 立项时核对）」· 2026-12-06 历史注记）·
   Postgres 行（:338 · 同款协议的第三种后端 · v2 触发条件）· §5.2 B14F1 行 ·
   §6 里程碑（M3）
9. 上游源码：`langgraph 1.2.11`（`.venv/lib/python3.11/site-packages/langgraph/` ·
   **行号 MUST 在 clarify 轮重新核实**，不得用其他补丁版的行号冒充）：
   - **`checkpoint/base/__init__.py`**（十三法锚点 · COMPAT :175 已给 2026-12-04
     实测行号 · **本轮 MUST 重核**）：`config_specs`（约 :219 · **property**）·
     `get`（约 :227）· `get_tuple`（约 :239）· `list`（约 :253）· `put`（约 :277）·
     `put_writes`（约 :300）· `delete_thread`（约 :320）· **`delete_for_runs`
     （约 :331）** · **`copy_thread`（约 :350）** · **`prune`（约 :374）** ·
     **`get_delta_channel_history`（约 :582）** · `get_next_version`（约 :692）·
     **`with_allowlist`（约 :713）**
   - **`checkpoint/memory.py`**（`InMemorySaver` 的十三法**实现体** —— 真实现的
     逐字参照 · 尤其 `delete_for_runs` / `copy_thread` / `prune` 的语义细节与
     怪癖）
   - **`channels/delta.py`**（`DeltaChannel` · **Beta** · DR-7 —— `_DeltaSnapshot`
     / `replay_writes` / 历史读取的形状 · **MUST** 标注 Beta 漂移风险与重核实
     机制）
   - async 十法（`checkpoint/base/__init__.py` 约 :417,429,443,468,491,511,522,
     540,560,651）—— **只登记不实现**（归 B30F1 · spec FR-201 已登记）
10. 当前代码 / 工件（只读）：`src/freegraph/persistence/`（`memory.py` /
    `sqlite.py` / `_json.py` / `_types.py`）· `src/freegraph/contracts/protocols.py`
    （十三法签名 · `Any` 占位）· `harness/verification/B14F1/acceptance.py` +
    `manual-verification.md`（现状）· `tests/differential/test_b14f1_checkpoint_parity.py`
    （既有差分 · 判词三态机制）· `harness/docs/oss/python/langgraph/`（checkpoint
    相关散文对照）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 代码 / 文档现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11 / B2F1+B5F1+B7F1 增量） |
|---|---|
| spec 抬头「`Checkpointer` 协议的 **8 方法**…一律不改」 | **已过时**：B2F1 增量（2026-12-04 · FR-202）已冻结为**十三法**（`config_specs` / `get` / `prune` / `get_delta_channel_history` / `with_allowlist` 五增）⇒ spec 文末承接节已登记 ⇒ 本增量按**十三法**口径工作（抬头旧措辞按「拆分而不删」标注为历史） |
| 六 stub「`raise NotImplementedError`」+ `config_specs` `return []` | **现状即过渡态**（B2F1 增量 D-26 · 唯一使命 = 保住 `compile()` 的 `isinstance` 结构判定；`config_specs` 为上游缺省同款 · 2026-12-06 CI 修复）⇒ 本增量**移除 stub 给真实现**；`config_specs` 是否「维持缺省即真实现」须上游实证（Q4） |
| COMPAT 步 9「载荷加 `finished` / **`ns`**」三项并列 | **依赖现实**：`ns`（checkpoint_ns）的**载体**依赖 **B27F1**（步 22 · 未立项）⇒ 本增量能独立闭环的是**六法真实现 + `finished` 载荷 + DeltaChannel 面**；`ns` / async 的处置按 **Q1** 裁定（登记 / 延迟 · **不得越界实现**） |
| 「async 变体」列在 COMPAT :46 B14F1 行 | **归属已裁定**：async 契约签名归 **B30F1**（v1 · 串行步 29 · COMPAT :175 与 spec FR-201 均已登记）⇒ B14F1 增量 **MUST NOT** 做 async（销账措辞同样**不得**把 async 算进本增量） |
| 「checkpoint 载荷含 `finished` 位」的 defer 四件套表述（立项书 :341） | **本增量交付存取侧**：`finished` 位的**语义消费**（defer 兑现时的门）归 **B28F1**；B14F1 只交付**载荷的落盘与取回**（I-8-3 · 载荷形状已冻结于 B5F1 契约 §8.1–§8.7）⇒ 销账措辞不得越界 |
| 功能域 D 行「缺 `task_id`」 | **归属未核对** ⇒ clarify 轮核对（若归 B16F1 / 其他 ⇒ 只登记 owner；若指名 B14F1 ⇒ 按 Q1 一并裁定） |
| 版本口径旧计数 | **承接义务 ③ 现行口径**：门面 **10** / 契约层 **27** / runtime **32** / COMPAT 机读段 **33** 行 · L1 协议十三法（`tests/contracts/test_protocols.py` 恒绿）· persistence 层符号面按**现行**重读 |

### 5. B14F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B14F1 行（:46 · 串行步 9）与 v1.0 圆满定义：

1. **十三法真实现补全**：六 stub 逐一移除（`delete_for_runs` / `copy_thread` /
   `get` / `prune` / `get_delta_channel_history` / `with_allowlist`）⇒ 上游
   `InMemorySaver` **逐字同构**（含怪癖 · 原则 XI）；`config_specs` 按实证定
   「维持 `[]` 即真实现」或补内容（Q4）；
2. **`finished` 位载荷持久化**：AfterFinish 载体通道的 `(value, finished)` /
   `(seen, finished)` 载荷经 `MemorySaver` **原样存取**（往返相等）；B7F1 登记的
   `channel_versions` 上游形状核实登记；**语义消费归 B28F1**（本增量只存取）；
3. **DeltaChannel 快照面**：`_DeltaSnapshot` blob / `replay_writes` /
   `get_delta_channel_history` 真实现（上游 **Beta** · DR-7 ⇒ 契约冻结与通道侧
   同批 · 漂移重核实机制登记）；
4. **载荷类型收紧**：十三法的 `Any` 占位经**契约修订**冻结为具体形状（只收紧 /
   等价 · 触碰 L1 ⇒ 宪法 v1.8.0 规则 · Q5）；
5. **差分测试**：与上游 `InMemorySaver` 对跑（深度按 Q4 裁定 · 判词三态 · 判定表
   固化 · CI 钉 `langgraph==1.2.11` 真实执行 + 本地缺席即 skip）；
6. **验收脚本同批同步**（`harness/verification/B14F1/acceptance.py` —— 承接义务
   ②）与**既有冻结断言扫描**（承接义务 ①：十三方法集断言 / stub 存在性断言 /
   计数 / 契约守卫等会变红的既有断言 MUST 在 spec 回溯义务表列全 —— B5F1 增量
   教训：**15 处 / 11 文件**；B7F1 收官增量教训：acceptance 腐烂 **7 类**同批修复）；
7. **零依赖红线断言**：真实现路径零第三方 import（AST / `sys.modules` 门禁 ·
   `dependencies = []` 不变 · 「缺组件不 pip」· 宪法 v1.7.0 / v1.17.0）；
8. **下游承接登记**：B15F1（Sqlite 侧同款五法 · 边界）· B28F1（`finished` 语义
   消费）· B27F1（`ns` 载体）· B30F1（async）· B16F1（`task_id` 核对）·
   B7F3（`consume()` 运行期消费共担 · DR-3 余量）· **B5F1 契约 §8.12 I-8-3 的
   消费侧回填**（「saver 存取集成 → B14F1」= 本增量兑现）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点；只问下面这些「上游有多个可选形态 / 与现有冻结面或宪法
冲突 / v1.0 圆满定义需要拍板」的点。

#### Q1. 步 9 的范围边界（三项张力的处置）

COMPAT 步 9 列「`delete_for_runs` / `copy_thread` 真实现；`prune` 等；载荷加
`finished` / `ns`」，但 `ns` 依赖 **B27F1**（步 22 未立项）、async 归 **B30F1**
（步 29）、`task_id` 归属未核对。

- **A（推荐）**：**本增量交付「六法真实现 + `finished` 载荷持久化 + DeltaChannel
  快照面 + 载荷类型收紧」**（上游同构 · **可独立验收**）；`ns`（owner **B27F1** ·
  载体依赖）/ async（owner **B30F1**）/ `task_id`（核对后按 owner 登记）**登记为
  余量 + owner**。理由：① 串行依赖现实 —— `ns` 的载体不存在，硬做 = 越界或空转；
  ② 与 B7F1 收官增量的 `checkpoint_ns` 处置**同款**（登记 ≠ 留给 v2 —— owner 都是
  v1 feature）；③ 每步独立可验收（COMPAT 串行原则「按步号一个一个做」）。
- **B**：连 `ns` 一起做 —— 无 B27F1 载体（不可行或需自造子图桩 = 范围爆炸）。
- **C**：自定义组合（你指定）。

#### Q2. DeltaChannel 快照面的深度（上游 Beta · DR-7）

上游 `langgraph/channels/delta.py` 为 **Beta**（B5F1 治理登记 DR-7）；B5F1 契约
§8.7 已冻结载荷形状（checkpoint 恒 `_MISSING`）；B2F1 协议 stub 已在。

- **A（推荐）**：**Beta 面逐字同构** —— `_DeltaSnapshot` blob / `replay_writes` /
  `get_delta_channel_history` 全部真实现（与上游逐字 · 含怪癖）+ **登记 Beta 漂移
  风险**（宪法原则 XI「版本变化重新核实」的 DR-7 机制照章执行）。理由：I-8-3 指名
  的是**完整集成面**；裁剪 = 与上游分叉；Beta 风险用**重核实机制**兜底而非裁剪。
- **B**：只实现 `get_delta_channel_history` 的协议面（读侧最小可用），
  `_DeltaSnapshot` / `replay_writes` 登记给后续治理 —— 与 I-8-3 的「完整集成面」
  表述不符（不推荐，除非实证上游 Beta 面不稳定到不可冻结）。
- **C**：DeltaChannel 面整体延迟 —— 违背 I-8-3 承接（不推荐）。

#### Q3. `finished` 位持久化的形态（saver 侧的解释深度）

B5F1 契约 §8.1–§8.7 已冻结**通道侧**载荷形状（`(value, finished)` / `seen` /
`(seen, finished)` / 恒 `_MISSING`）；B7F1 收官增量登记了版本位的上游形状。

- **A（推荐）**：**saver 侧透明存取** —— `MemorySaver` 对载荷**不解释**
  `finished` 语义（通道 `checkpoint()` 产什么就存什么 · 取回原样相等）；
  `finished` 位的**语义消费**（defer 兑现时的门）归 **B28F1**；`channel_versions`
  等版本位按上游形状**核实登记**（存取往返相等）。理由：① 与 B5F1 的「通道侧
  冻结 / 调度侧接线 / saver 侧存取」三层分工**一致**；② saver 解释 `finished` =
  越界做 B28F1 的门；③ 往返相等即可独立验收。
- **B**：saver 侧识别 `finished` 位并提供查询面（如「该 thread 是否有未兑现的
  finished 载体」）—— 可观察性更强，但把 B28F1 的语义拉进持久层（不推荐，除非
  实证上游 saver 就有此面）。

#### Q4. 差分测试的场景深度 + `config_specs` / `prune` 等语义疑点的实证方式

- **A（推荐）**：**图级 + saver 级双层对跑** —— 复用 `tests/differential/` 既有
  夹具：① **saver 级**（同一操作序列在 freegraph `MemorySaver` 与上游
  `InMemorySaver` 两侧跑 ⇒ 十三法的行为逐项对拍 · 含 `delete_for_runs` /
  `copy_thread` / `prune` 的怪癖）；② **图级**（挂 checkpointer 的图跑完 ⇒
  `get_state` / 历史 / 恢复的可观察行为对拍）。判词三态 · 判定表固化 · CI 钉
  `langgraph==1.2.11` + 缺席即 skip。`config_specs` / `prune` 的语义疑点在
  **clarify 轮上游实证**后登记（行为断言 MUST 有实测支撑——原则 VIII / XI）。
  理由：stub 移除的验收核心 = 「与上游逐字同构」⇒ 不对跑就无判据。
- **B**：只做单测（不与上游对跑）—— 违反原则 XI，不推荐。

#### Q5. 公开面与冻结面（十三法载荷类型收紧的走法）

L1 `Checkpointer` 十三法签名现用 `Any` 占位；B2F1 承接节已登记「`Any` 占位的收紧
经**契约修订**流程冻结」。收紧 = 触碰 **L1 冻结面**（G7 / G8）。

- **A（推荐）**：**收紧走「契约修订 + 只增 / 等价」三条** —— 载荷形状冻结为具体
  类型（返回类型**只收紧**：`Any` → 具体 ⇒ 调用方零破坏）+ `protocols.py` 签名
  更新与 `tests/contracts/test_protocols.py` **同批** + COMPAT 判据核对 +
  **承接义务 ①** 全量扫描；`MemorySaver` 的**构造签名 / 导出面零变更**（不新增
  公开符号）。理由：收紧是 B2F1 承接节**已登记**的义务（不是新破面）；但仍按
  v1.8.0 规则走全程序（追认 / 具名 / 判据不放宽）。
- **B**：本轮不动类型（维持 `Any`）—— 把已登记的义务再拖一步（不推荐，除非
  实证收紧会破坏既有调用方）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B14F1 十三法真实现 + finished 载荷（增量）`；旧
   `## Clarifications` / 13 条形态锁定裁定 / FR / SC / Key Entities / 6 个用户故事
   **保留**，但逐条标注哪些是历史、哪些被本增量替代（**不要留下两套互相矛盾的
   MUST**）；文末既有的「B1F1 载体对齐」「B2F1 增量承接」两节**原样保留**。
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 差分场景），至少覆盖：
   - 六 stub 移除后的**上游同构**真实现（逐方法：语义 + 怪癖 + 失败信号 ——
     上游锚点逐条标注 `langgraph 1.2.11` + `路径:行号` · clarify 轮重核）；
   - `finished` 载荷的**往返相等**（存取集成 · I-8-3）+ 版本位上游形状登记；
   - DeltaChannel 快照面（`_DeltaSnapshot` / `replay_writes` /
     `get_delta_channel_history` · Beta 漂移重核实机制）；
   - **零依赖红线**（真实现路径零第三方 import · AST / `sys.modules` 门禁 ·
     与 B5F1 FR-107 / B7F1 FR-040 ② 同口径 · 依赖闭包空集恒绿）；
   - **既有冻结面**：L1 协议面按 Q5 走契约修订；`MemorySaver` 构造 / 导出面零
     变更；`SqliteSaver`（B15F1）**零改动**；async **零实现**（B30F1）。
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / freechain 再说」；
   每条缺口给 **v1 owner**（本 feature / B15F1 / B28F1 / B27F1 / B30F1 / B16F1）。
4. **上游证据**：每条上游引用标注 `langgraph 1.2.11` + `路径:行号`（§3.9 已给
   COMPAT :175 的 2026-12-04 实测锚点；clarify 轮 MUST **重新核实**，不得沿用
   其他补丁版行号；行为断言 MUST 有实测支撑——原则 XI「上游锚点纪律」· 尤其
   `prune` 的 `strategy` 参数语义 / `with_allowlist` 的返回形态 / `config_specs`
   的缺省语义 / DeltaChannel 的 Beta 面）。
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b14f1-checkpointer-memory-saver/spec.md`（本轮落点）
   - `COMPAT.md`（B14F1 行 :46 状态 · 串行步 9 :94 · 功能域 D 行 :249 销账
     —— **注意**：async / `ns` / `task_id`（按归属）**不得**随之销账）
   - `specs/b5f1-channels/contracts/channel-contract.md` **§8.12 I-8-3**
     （「saver 存取集成 → B14F1」回填落实注记）
   - `harness/verification/B14F1/acceptance.py` + `manual-verification.md`
     （**同批同步** —— 新断言 + 覆盖率基线处置 · 承接义务 ②）
   - 下游：**B15F1**（Sqlite 侧边界）/ **B28F1**（`finished` 语义消费）/
     **B27F1**（`ns` 载体）/ **B30F1**（async）/ **B16F1**（`task_id`）/
     **B7F3**（`consume()` 共担）⇒ 「立项 / 补做时核对承接」注记 +
     `harness/features/README.md` 登记 + 对应提示词初稿承接注记
   - `src/freegraph/persistence/memory.py`（实现落点 · 登记给 tasks · 本轮不动）·
     `src/freegraph/contracts/protocols.py`（若 Q5 = 收紧 · 契约修订同批）
   - `tests/`（单测 + 差分场景 + 零 import 门禁 + **既有冻结断言扫描清单** ——
     承接义务 ①：`tests/contracts/test_protocols.py` 十三方法集 / stub 存在性
     断言 / 计数断言 / 契约守卫等 · B5F1 教训 15 处 / 11 文件 · B7F1 教训
     acceptance 腐烂 7 类）
   - `specs/b14f1-checkpointer-memory-saver/contracts/`（契约修订 · 实现轮同批）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
7. **澄清完成后**：写回 `specs/b14f1-checkpointer-memory-saver/spec.md`；重新校验
   `specs/b14f1-checkpointer-memory-saver/checklists/requirements.md`（若存在）；
   在完成报告中列出「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B14F1 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 冲突的「现行」MUST；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：六法真实现逐条有上游锚点；`finished` / DeltaChannel / `ns` /
  async / `task_id` 的归属在本增量 spec 中写死；**没有「留给 v2」的 runtime 项**；
- **零依赖红线不破**：与宪法 v1.7.0 / v1.17.0 一致；
- **承接义务三条已登记**：① 既有冻结断言扫描清单 ② acceptance.py 同批同步
  ③ 现行口径重读（门面 10 / 契约层 27 / runtime 32 / COMPAT 机读段 33 行 ·
  L1 协议十三法）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B14F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B14F1 是 COMPAT §4.1 的**第 9 步**（前置 = 第 8 步 **B7F1 ✅ 已
  交付**（2026-12-06 · 含 `finish()` 收官增量））；**后继**：步 10 **B15F1**
  （SqliteSaver 同款五法）→ 步 16 **B28F1**（defer 兑现 · `finished` 语义消费）→
  步 19 B6F1（去告警）→ 步 22 B27F1（`checkpoint_ns` 载体）→ 步 29 B30F1（async）。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · 数据面 · IDE 边界；
  **注意旧定位已被 COMPAT v1 清单取代**）· `harness/docs/oss/python/langgraph/`
  官方文档（checkpoint 相关 · 十三法语义的散文对照）· `COMPAT.md` 的 B14F1 /
  B15F1 / B2F1 行 / 功能域 D 行 / 覆盖表。
- **承接义务（2026-12-06 · B7F1 收官增量后现行）**：① 破冻结面的 feature MUST
  **同批扫描既有冻结断言**（B5F1 教训 15 处 / 11 文件 · B7F1 教训 acceptance
  腐烂 7 类同批修复）；② MUST **同批同步对应
  `harness/verification/<feature>/acceptance.py`**（不挂 CI ⇒ 会腐烂）；③ 引用
  公开面时按**现行口径**重读 —— 门面 **10** / 契约层 **27** / runtime **32** /
  COMPAT 机读段 **33** 行 · L1 协议**十三法**（`superstep.__all__` 与
  `SchedulerState` 等冻结面不动）。
- **B14F1 增量的既有承接**（已落 `specs/b14f1-checkpointer-memory-saver/spec.md`
  文末「B2F1 增量承接（2026-12-04）」节 + `harness/features/B14F1_…md` 文末
  B5F1 / B7F1 两条注记）：十三法签名已冻结（`Any` 占位）· 六 stub 现状（D-26）·
  `finished` 载荷形状已冻结（B5F1 契约 §8.1–§8.7）· async 归 B30F1 ·
  `SqliteSaver` 侧归 B15F1。
