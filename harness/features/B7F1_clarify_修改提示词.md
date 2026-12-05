# B7F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B7F1 spec（super-step 调度循环 · 已交付 · 2026-11-10/11 基线 · 37 条裁定 · 6 个用户故事）
> 做「**`finish()` 收官阶段（全局接线）· v1.0 runtime 完整性**」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **执行前必须确认 active feature 是 B7F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b7f1-superstep-loop` 结尾。
> `.specify/feature.json` 已切到 B7F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B7F1（super-step 调度循环 · 已交付 · 前置 B4F1/B5F1/B5F2 · 后继 B14F1）** 的现有
spec 做一次**增量修订**：让调度循环对齐上游 LangGraph 的 **`finish()` 收官阶段**
（`COMPAT.md` 的 **B7F1 行**（:36 ·「`finish()` 收官阶段 + `defer` 全局静默门（依赖 B28F1）；
`checkpoint_ns` 维度（依赖 B27F1）」）· **串行步 8**（:93 · 前置 = 步 7 **B5F1 ✅ 已交付**
（2026-12-06 通道面扩容增量 · 含通道级 `finish()`/`consume()` 钩子）），即：

1. **`finish()` 收官阶段（全局接线）**——上游**唯一调用点** `pregel/_algo.py:336-343`
   的同构落地：**(tentatively) 最后一个 super-step** 的判定（上游条件
   `bump_step and updated_channels.isdisjoint(trigger_to_nodes)` —— 本轮更新通道集与
   触发源集**不相交** ⇒ 不再产生新任务）⇒ 对**全部通道**调用 `finish()` ⇒ 返回真且
   有版本 ⇒ **版本号推进**（接 Q19 口径）⇒ **新可用的通道进入本轮 updated 集**
   （⇒ defer 节点得以在「全图静默」后执行一次 —— 上游 defer 语义的调度层机制）；
2. **收官与步末 `clear()` 的语义分立**（两个不同操作 · 见 §4-③）；
3. **defer 边界的兑现登记**（本增量 = **收官机制**；defer 四件套其余三件归
   B28F1/B6F1/B14F1+B15F1 —— 见 §4-⑥）；
4. **`checkpoint_ns` 维度的处置**（依赖 B27F1 · 步 22 未立项 ⇒ **登记或延迟**按 Q1 裁定）；
5. **公开面裁定**（`superstep.__all__` 9 符号 / `SuperStepResult` 是否 additive · 按 Q5 裁定）。

并按 **v1.0 圆满定义**审计它的完整性（调度循环 = 「任务如何触发 / 执行 / 合并 / 收官」
的**执行地基**；`COMPAT.md` 功能域 B 行的缺口「~~`LastValueAfterFinish`~~（✅ 已销账 ·
B5F1 增量）· `finish()` · `checkpoint_ns`」中，**本增量销「`finish()`」**（若 Q1 = 推荐批）；
`checkpoint_ns` 的 owner 是 **B7F1（依赖 B27F1）** · 销账措辞不得越界）。
本次**只在 spec 层面工作**：

- 修改 `specs/b7f1-superstep-loop/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B7F1 行状态 · 串行步 8 · 功能域 B 行 `finish()` 销账）/
  下游 spec（**B28F1**（defer 兑现 · 尚未立项）/ **B14F1 + B15F1**（checkpoint `finished` 位 ·
  `get_delta_channel_history`）/ **B27F1**（`checkpoint_ns` · 尚未立项）/ **B6F1**（`defer=True`
  去告警 · 步 19））/ `specs/b5f1-channels/spec.md` 增量节 **I-8-1**（「全局 `finish()` 收官
  接线 → B7F1」—— 本增量即其兑现 · 需回填落实注记）/
  `harness/verification/B7F1/acceptance.py`（**同批同步 —— 承接义务 ②**）/
  `plan.md` / `tasks.md` 的后续回溯修订义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；项目完结后若发现更优秀的
   runtime 设计，应积极更新本项目（治理机制 = 宪法原则 XI「上游版本变化重新核实」+
   原则 XII「最优设计优先 · 破冻结面三条」+ COMPAT 维护规则——**机制已在，照章执行**）。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**；② **运行时事件流
   数据可导出**，能加载到第三方平台（如 **LangFuse**）；③ 图框架**不亲自实现交互式
   调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，让后续开发者基于图框架开发出
   自己的 IDE / RPA 工具。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B7F1 在其中的位置**：调度循环是「任务如何触发 / 执行 / 合并 / **收官**」的**执行
> 地基**——`finish()` 收官是 **defer（「全图静默后执行一次」）的调度层机制**：没有它，
> B5F1 已交付的 `LastValueAfterFinish` / `NamedBarrierValueAfterFinish` 载体**永远不会
> 被置为可用**（上游靠 `pregel/_algo.py:336-343` 在最后一轮通知全部通道）⇒ 步 16
> （B28F1 defer 兑现）无从落地。本增量是**串行步 8 的地基工程**，属「runtime 第一目标」
> 的直接组成。
> **参考** `harness/reports/图框架的行业定位.md`（§2.1 可视化三层 / §2.3 freegraph v1
> 取证 / 定位结论）。⚠️ 该报告的旧定位已被 **COMPAT.md 的 v1 圆满清单**
> （2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 + 发起者本定义为准；报告仅取
> 分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B7F1 行**（:36 · 含 2026-12-06 B5F1 增量承接注记）、§4.1 **串行步 8**
   （:93 · 前置步 7 ✅）、**B28F1 行**（:60 · defer 四件套 · 含承接注记）、**B5F1 行**
   （:34 · ✅ 已交付）、**B14F1 行**（:46）、**B6F1 行**（:35 · `defer=True` 去告警）、
   **功能域 B 行**（:247 ·「缺 ~~`LastValueAfterFinish`~~（已销账）· `finish()` ·
   `checkpoint_ns`」）、§0 已对齐基线、`## v1 圆满清单` 的设计决定（v2 取消 / runtime
   第一目标 / 可视化三点 / **缺组件不 pip** / 数据可导出可被调用 = 圆满）
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净（鸭子类型 ·
   状态 schema 用标准 `Annotated` + 归约器）/ V 人工验收 / VII 契约冻结 / VIII 证据与
   术语纪律 / X 兼容矩阵 + 署名头 / XI 上游优先（逐字 · 含怪癖 · 不抄依赖 · 版本重核实）/
   XII 最优设计**；尤其 **v1.7.0 / v1.17.0**（零依赖发行元数据 · `[otlp]` 唯一具名例外）·
   **v1.8.0**（破冻结面三条 · 跨 feature 承接接线通则）· **v1.11.0**（判据级追溯 +
   冻结断言清单实测化））
3. `specs/b7f1-superstep-loop/spec.md`（**旧基线** · 1187 行 · 37 条裁定 · 6 个用户故事
   US1–US6 · **Q19 版本号口径**（首次查看 = 触发判定阶段枚举订阅通道时）· B7F4 破冻结面
   的 R-6 回填）+ `contracts/superstep-contract.md`（**§4 阶段③ 并发执行** · **§7（I-12）**）
   + `contracts/upstream-parity.md` + `checklists/requirements.md`
4. **B5F1 增量承接面（本增量的直接前置 · 2026-12-06 已交付）**：
   `specs/b5f1-channels/spec.md` 增量节（**FR-106**（通道级钩子 · additive）· **FR-111**
   （defer 边界：**全局 `finish()` 收官接线 → B7F1** · 静默门/`finished` 位/去告警 → B28F1））
   + `contracts/channel-contract.md` **§8.0 / §8.12（I-8-1）** + `contracts/upstream-parity.md`
   **N-04 勘正行** + `specs/b7f1-superstep-loop/spec.md` 文末「**承接注记（2026-12-06 ·
   B5F1 通道面扩容增量）**」节（本增量即其兑现）+ `harness/features/B7F1_任务准备与super-step循环.md`
   文末承接注记
5. `specs/b7f4-multisource-join/spec.md`（**H-2 / H-4** · R-6 回填 · 「承接注记」节 ——
   触发层屏障与 `NamedBarrierValue` 通道类**并存**）+ `src/freegraph/runtime/superstep.py`
   实现现状（`_trigger_groups`「组内全」· `_run_channels`（P2-b 每轮新建实例）·
   `run_super_step` / `run_super_steps` / `run_graph` 五阶段 · 收敛判定 · 递归上限）
6. `specs/b14f1-checkpointer-memory-saver/spec.md` + `specs/b15f1-sqlite-saver-state-history/spec.md`
   （checkpoint `finished` 位相关行 · B2F1 的 `get_delta_channel_history` 过渡 stub）
7. `harness/proposals/立项书.md`：**§4.6 defer 行**（:341 · 含 2026-12-06 历史注记 ——
   「四方回溯」清单：B5F1 ✅ / B7F1（本增量）/ B14F1+B15F1 / B7F4 并存）· **§5.2 B7F1 行**
   （:478 · 1,480 行 · 小目标）· §6.2 M1
8. `harness/reports/图框架的行业定位.md`（**仅取分析框架** · 旧定位已被 COMPAT 取代）
9. 上游源码：`langgraph 1.2.11`（`.venv/lib/python3.11/site-packages/langgraph/` ·
   **行号 MUST 在 clarify 轮重新核实**，不得用其他补丁版的行号冒充）：
   - **`pregel/_algo.py:326-343`**（步末处理全段：`:326-334` 对本步未更新通道调
     `update(EMPTY_SEQ)` + 版本推进；**`:336-343` = `finish()` 收官块（上游唯一调用点 ·
     2026-12-06 实测 grep 全 pregel/ 仅此一处）**：条件
     `bump_step and updated_channels.isdisjoint(trigger_to_nodes)`（注释逐字
     「If this is (tentatively) the last superstep, notify all channels of finish」）⇒
     **全部通道** `for chan in channels` 调 `finish()` ⇒ 返回真且 `next_version is not None`
     ⇒ `checkpoint["channel_versions"][chan] = next_version` ⇒ `is_available()` ⇒
     `updated_channels.add(chan)`（⇒ 最后一轮仍可触发任务）；
     ⚠️ `bump_step` 参数的确切语义（何值为真 / 与递归上限的关系）MUST 在 clarify 轮
     **实证核实**后登记（行为断言 MUST 有实测支撑——原则 VIII / XI）
   - `graph/state.py:1525-1530`（`defer=True` 节点的**入边路由通道**换
     `LastValueAfterFinish`）与 `:1561-1568`（多源汇合 `join:` 通道 · defer ⇒
     `NamedBarrierValueAfterFinish`）—— defer 的**构建器侧**接线（B6F1/B28F1 的消费面 ·
     本增量只登记不实现）
   - `channels/base.py:112-120`（`finish()` 钩子缺省 no-op）· `channels/last_value.py:138-151`
     （`LastValueAfterFinish` 的 finish/get/is_available/consume —— freegraph 已实现）·
     `channels/named_barrier_value.py:162-167`（NBAF finish）
   - `channels/__init__.py`（通道面导出清单 · B5F1 增量已对齐）
10. 当前代码 / 工件（只读）：`src/freegraph/runtime/superstep.py`（五阶段循环 ·
    `SchedulerState.channels`（可变 dict · P2-b）· 版本号机制（Q19 口径）· 收敛判定 ·
    递归上限 10007 / `run_super_steps` 缺省 25 步）· `channel.py`（ABC `finish`/`consume`
    缺省 P2-a 已在 :161-167）· `defer_channels.py`（两个 AfterFinish 类 · B5F1 增量）·
    `__init__.py`（`runtime.__all__` **32** 符号 · `superstep.__all__` **9** 符号）·
    `harness/verification/B7F1/acceptance.py` + `manual-verification.md`（现状）·
    `tests/differential/`（B5F2 图级差分夹具 · 判词三态机制）·
    `harness/docs/oss/python/langgraph/`（`pregel.md` · `graph-api.md` 等散文对照）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 代码 / 文档现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11 / B5F1 增量） |
|---|---|
| 立项书 :341 前提③「`Channel.finish()` 为 no-op 且**从不被调用**」 | **已过时**（该历史注记已落）：P2-a 起 ABC 缺省钩子已在（`channel.py:161-167`）· B5F1 增量后 `LastValueAfterFinish` / `NamedBarrierValueAfterFinish` **已覆写** ⇒ 缺的只是**循环里的全局调用点**（本增量） |
| COMPAT 步 8 列「`finish()` 收官；`checkpoint_ns` 维度；`defer` 门」三项 | **依赖现实**：`checkpoint_ns` 依赖 **B27F1（步 22 · 未立项）** · defer 端到端依赖 **B28F1（步 16 · 未立项）** ⇒ 步 8 能独立闭环的是 **`finish()` 收官机制**；其余两项的处置按 **Q1** 裁定（登记 / 延迟 · **不得越界实现**） |
| 基线 spec / 契约的「步末」语义 | **两个不同操作 · MUST NOT 混淆**：步末 `clear()`（**只**对路由型 · 裁定 17 ② · 契约 §7 `B-2` · 每轮步末）≠ `finish()` 收官（**全部通道** · 上游 `:337` 注释「notify **all** channels」· (tentatively) 最后一步）—— 上游本身就是双操作结构（`update(EMPTY_SEQ)` 步末重置 + `finish()` 收官通知） |
| B7F4 已破 B7F1 冻结面（触发组 · R-6 回填 · 发起者同意） | 本增量 **MUST NOT** 再破触发层（`_trigger_groups` 零改动 · 屏障并存注记已在 B7F4 spec）；若需触碰 B7F1 自身冻结面 ⇒ 走 **v1.8.0 破冻结面三条**（发起者追认 + 承接方具名 + 判据不放宽） |
| 版本口径「runtime 23」等旧计数 | **承接义务 ③ 现行口径**：门面 **10** / 契约层 **27** / runtime **32** / COMPAT 机读段 **33** 行（B5F1 增量后）· `superstep.__all__` **9** 符号（`_runtime_export_manifest.SUPERSTEP_EXPORT_SYMBOLS` 冻结） |
| 「checkpoint 载荷含 `finished` 位」 | **仍不含**（B14F1/B15F1 owner · 立项书 :341 四方回溯清单）⇒ 本增量的收官 = **通道级 + 循环级**语义 · MUST NOT 越界做持久化侧（版本位写 checkpoint 的**上游形状**可登记 · 实现归 B14F1） |
| 版本号推进口径 | **Q19 裁定**（基线）：「首次查看」= 触发判定阶段枚举订阅通道时 ⇒ `finish()` 后的版本推进 MUST 接 Q19 口径（clarify 轮实证登记映射） |

### 5. B7F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B7F1 行（:36 · 串行步 8）与 v1.0 圆满定义：

1. **`finish()` 收官阶段（全局接线 · 上游 `pregel/_algo.py:336-343` 同构）**：
   (tentatively) 最后一步判定（静默检测 · Q2）+ **全部通道** `finish()` + 返回真 ⇒ 版本
   推进（Q19 口径）+ 新可用通道进入 updated 集（最后一轮可触发 ⇒ defer 执行机制）+
   **递归上限交互**（触限时的收官行为 —— 上游实证后登记边界）；
2. **收官与步末 `clear()` 的语义分立**（§4-③ · 两操作各自的调用范围与时机写死）；
3. **defer 边界登记**（本增量 = 收官**机制**；四件套其余：`finished` 位持久化 →
   **B14F1+B15F1** · 去告警 → **B6F1**（步 19）· defer 端到端 → **B28F1**（步 16）——
   按 Q1/Q4 裁定验收口径）；
4. **`checkpoint_ns` 维度处置**（登记给 B27F1 或延迟 —— 按 Q1）；
5. **公开面裁定**（`superstep.__all__` 9 符号零改动 or additive · `SuperStepResult`
   收官阶段可观测性是否 additive 字段 —— 按 Q5）；
6. **差分测试**：收官语义与上游对跑（深度按 Q4 裁定 · 判词三态 · 判定表固化 · CI 钉
   `langgraph==1.2.11` 真实执行 + 本地缺席即 skip）；
7. **验收脚本同批同步**（`harness/verification/B7F1/acceptance.py` —— 承接义务 ②）与
   **既有冻结断言扫描**（承接义务 ①：`superstep.__all__` / manifest / 计数 / 契约守卫等
   会变红的既有断言 MUST 在 spec 回溯义务表列全 —— B5F1 增量教训：**15 处 / 11 文件**）；
8. **零依赖红线断言**：收官实现路径零第三方 import（AST / `sys.modules` 门禁 ·
   `dependencies = []` 不变 · 「缺组件不 pip」）；
9. **下游承接登记**：B28F1（收官机制已交付 · 四件套余量）· B14F1/B15F1（`finished` 位 ·
   版本位形状登记）· B27F1（`checkpoint_ns`）· B6F1（去告警）· **B5F1 spec 增量节
   I-8-1 回填落实注记**（「全局 finish 接线 → B7F1」= 本增量兑现）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点；只问下面这些「上游有多个可选形态 / 与现有冻结面或宪法
冲突 / v1.0 圆满定义需要拍板」的点。

#### Q1. 步 8 的范围边界（三项张力的处置）

COMPAT 步 8 列「`finish()` 收官；`checkpoint_ns` 维度；`defer` 门」，但
`checkpoint_ns` 依赖 **B27F1（步 22 未立项）**、defer 端到端依赖 **B28F1（步 16 未立项）**。

- **A（推荐）**：**本增量只交付 `finish()` 收官机制**（静默检测 + 全通道 finish + 版本
  推进 + 最后一轮触发 —— 上游 `:336-343` 同构 · **可独立验收**），`checkpoint_ns` /
  defer 端到端 / `finished` 位**登记为余量 + owner**（B27F1 / B28F1 / B14F1+B15F1 /
  B6F1）。理由：① 串行依赖现实 —— 后三项的载体/前置不存在，硬做 = 越界或空转；
  ② 收官机制是 defer 的**调度层地基**，交付后 B28F1 只剩「三件」；③ 每步独立可验收
  （COMPAT 串行原则「按步号一个一个做」）；④ 余量登记 ≠ 留给 v2（owner 都是 v1 feature）。
- **B**：三项全做 —— `checkpoint_ns` 无 B27F1 载体（不可行或需自造子图桩 = 范围爆炸）。
- **C**：自定义组合（你指定）。

#### Q2. 「(tentatively) 最后一步」的静默检测口径

上游条件 = `bump_step and updated_channels.isdisjoint(trigger_to_nodes)`（本轮更新通道
集与触发源集不相交）。freegraph 的收敛判定（`run_super_steps`「跑到收敛或触到步数上限」）
与之的映射需要实证。

- **A（推荐）**：**上游逐字同构** —— clarify 轮实证 `bump_step` 语义 + freegraph 收敛
  判定的对应物（触发组/版本号机制 · Q19 口径）后登记**行号级映射表**；递归上限交互
  （触限时是否收官 / 上游报错形状）一并实证登记。理由：原则 XI「逐字含怪癖」；检测
  口径选错 ⇒ defer 触发时机与上游分叉（静默调度差异）。
- **B**：简化为「本轮无可触发任务即收官」—— 与上游在「版本号推进但仍不相交」等场景
  可能分叉（不推荐 · 除非实证两者恒等价）。

#### Q3. `finish()` 的调用范围与副作用

上游 = **全部通道**（`for chan in channels`）+ 返回真且有版本 ⇒ 版本推进 + 新可用者
入 updated 集（最后一轮可触发）。

- **A（推荐）**：**上游调用点逐字同构**（全部通道 + 版本推进 + 最后一轮触发 · 接 Q19
  口径 + 与步末 `clear()` 分立）。理由：收官语义的正确性依赖「全通道通知」（任何通道
  都可能持有 defer 载体）；范围裁剪 = 与上游分叉。
- **B**：只对有 finish 覆写的通道调用（可观察语义或等价 · 但机制分叉 + 需要「谁覆写
  了」的探测面 —— 不推荐，除非实证恒等价且更省）。

#### Q4. 差分测试的场景深度

- **A（推荐）**：**图级对跑** —— 复用 B5F2 图级差分夹具，同一 defer 场景图（defer 节点
  + `LastValueAfterFinish` 入边 / 多源 join + defer 目标）在两侧跑，断言「静默后收官
  触发一次」的可观察行为（通道版本 / 触发轮次 / 最终状态），判词三态 · 判定表固化 ·
  CI 钉 1.2.11 + 缺席即 skip；通道级 finish 钩子已由 B5F1 增量覆盖（27 场景 SAME）。
  理由：收官是**调度层**行为 —— 通道级对跑测不到调用点与触发时序（原则 XI 可验证出口）。
- **B**：只做单测（不与上游对跑）—— 违反原则 XI，不推荐。

#### Q5. 公开面与冻结面

`superstep.__all__`（9 符号 · manifest 冻结）与 `SuperStepResult`（五阶段产物逐项可观测）
是否因收官阶段而 additive？

- **A（推荐）**：**优先零公开面变更**（收官 = 循环内部阶段；`run_super_step` /
  `run_graph` 的公开契约不变）；若收官可观测性确需新增（如 `SuperStepResult` 加收官
  阶段产物字段）⇒ 走「**只增**」+ manifest / 门禁同批 + COMPAT 判据核对（机读段判据 =
  契约层 ∪ 门面层 ⇒ L2 导出不进矩阵）。理由：B7F4 破面前例的追认成本高；能不动则不动。
- **B**：直接 additive 新导出/新字段（可观测性更强 · 但触碰 manifest 冻结断言面 ⇒
  承接义务 ① 扫描范围扩大）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B7F1 finish() 收官阶段（增量）`；旧 `## Clarifications and Rulings` /
   37 条裁定 / FR / SC / Key Entities / 6 个用户故事**保留**，但逐条标注哪些是历史、
   哪些被本增量替代（**不要留下两套互相矛盾的 MUST**）；B7F4 的 R-6 回填内容**原样保留**。
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 差分场景），至少覆盖：
   - 静默检测口径（上游 `:336-343` 条件的行号级映射 + `bump_step` 语义实证 + 递归上限
     交互边界 · 上游锚点逐条标注）；
   - 全通道 `finish()` 调用 + 版本推进（Q19 口径映射）+ 新可用通道最后一轮触发；
   - 收官与步末 `clear()` 的分立（两操作的调用范围 / 时机 / 返回语义各自写死）；
   - defer 边界（本增量 = 机制；四件套余量的 owner 逐条写死：B28F1 / B14F1+B15F1 /
     B6F1 / B27F1）；
   - **零依赖红线**（收官实现路径零第三方 import · AST / `sys.modules` 门禁 · 与
     B5F1 FR-107 同口径 · 依赖闭包空集恒绿）；
   - **既有冻结面不变**：`superstep.__all__` / `SchedulerState` / `GraphSpec` / `NodeSpec`
     契约按 Q5 裁定 · B7F4 触发层零改动 · 步末 clear 范围（裁定 17 ②）不变 ·
     `Channel` ABC 零改动。
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / freechain 再说」；
   每条缺口给 **v1 owner**（本 feature / B28F1 / B14F1 / B15F1 / B27F1 / B6F1）。
4. **上游证据**：每条上游引用标注 `langgraph 1.2.11` + `路径:行号`（§3.9 已给
   2026-12-06 实测锚点；clarify 轮 MUST **重新核实**，不得沿用其他补丁版行号；行为
   断言 MUST 有实测支撑——原则 XI「上游锚点纪律」· 尤其 `bump_step` 语义与
   `isdisjoint` 条件的实证）。
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b7f1-superstep-loop/spec.md`（本轮落点）
   - `COMPAT.md`（B7F1 行 :36 状态 · 串行步 8 :92 · 功能域 B 行 :247「`finish()`」销账
     —— **注意**：`checkpoint_ns` 的 owner 仍是 B7F1（依赖 B27F1）· 销账措辞不得越界）
   - `specs/b5f1-channels/spec.md` 增量节 **I-8-1**（「全局 finish 接线 → B7F1」回填
     落实注记）+ `channel-contract.md` §8.12 对应行
   - `harness/verification/B7F1/acceptance.py` + `manual-verification.md`
     （**同批同步** —— 新断言 + 覆盖率基线处置 · 承接义务 ②）
   - 下游：**B28F1 / B14F1 / B15F1 / B27F1 / B6F1**（尚未立项或待补 ⇒ 「立项 / 补做时
     核对承接」注记 + `harness/features/README.md` 登记 + 对应提示词初稿承接注记）
   - `src/freegraph/runtime/superstep.py`（实现落点 · 登记给 tasks · 本轮不动）·
     `__init__.py`（若 Q5 = additive）
   - `tests/`（单测 + 差分场景 + 零 import 门禁 + **既有冻结断言扫描清单** ——
     承接义务 ①：`_runtime_export_manifest.py` / 计数断言 / 契约守卫等 · B5F1 增量
     教训 15 处 / 11 文件）
   - `contracts/superstep-contract.md` + `contracts/upstream-parity.md`（回填 · 实现轮
     同批 —— 参照 B5F1 增量的「契约终态内容先冻结于 data-model/research」纪律）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
7. **澄清完成后**：写回 `specs/b7f1-superstep-loop/spec.md`；重新校验
   `specs/b7f1-superstep-loop/checklists/requirements.md`（若存在）；在完成报告中列出
   「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B7F1 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 冲突的「现行」MUST；
- 5 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：收官机制逐条有 **v1 owner**；defer 四件套余量（`finished` 位 /
  去告警 / 端到端）与 `checkpoint_ns` 的归属在本增量 spec 中写死；**没有「留给 v2」
  的 runtime 项**；
- **零依赖红线不破**：与宪法 v1.7.0 / v1.17.0 一致；
- **承接义务三条已登记**：① 既有冻结断言扫描清单 ② acceptance.py 同批同步
  ③ 现行口径重读（门面 10 / 契约层 27 / **runtime 32** / COMPAT 机读段 33 行）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B7F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B7F1 是 COMPAT §4.1 的**第 8 步**（前置 = 第 7 步 **B5F1 ✅ 已交付**
  （2026-12-06 通道面扩容增量 · 通道级钩子就位 · 承接注记已登记在其 spec 文末））；
  **后继**：步 9 **B14F1**（MemorySaver 真实现 · `finished` 位持久化同批）→ 步 16
  **B28F1**（defer 兑现）→ 步 19 B6F1（去告警）→ 步 22 B27F1（`checkpoint_ns` 载体）。
- 参考资料：`harness/reports/图框架的行业定位.md`（可视化三层 · 数据面 · IDE 边界；
  **注意旧定位已被 COMPAT v1 清单取代**）· `harness/docs/oss/python/langgraph/`
  官方文档（`pregel.md` · `graph-api.md` 等 · 收官/defer 语义的散文对照）·
  `COMPAT.md` 的 B7F1 / B28F1 / B5F1 / B14F1 / B6F1 行 / 功能域 B 行 / 18 项覆盖表。
- **承接义务（2026-12-06 · B5F1 增量后现行）**：① 破冻结面的 feature MUST **同批扫描
  既有冻结断言**（B5F1 增量教训：**15 处 / 11 文件**变红需回填）；② MUST **同批同步
  对应 `harness/verification/<feature>/acceptance.py`**（不挂 CI ⇒ 会腐烂 —— B5F1 本轮
  又实证 2 处既有腐烂：「20/7」计数 + 矩阵落点）；③ 引用公开面时按**现行口径**重读
  —— **门面 10 / 契约层 27 / runtime 32 / COMPAT 机读段 33 行**（`superstep.__all__`
  = 9 符号）。
- **B7F1 增量的既有承接**（已落 `specs/b7f1-superstep-loop/spec.md` 文末「承接注记」节 ·
  2026-12-06）：通道级 `finish()` / `consume()` 钩子已可用（ABC 零改动）· 全局收官接线
  是 B7F1 的职责 · defer 边界（B28F1）· 通道载荷持久化集成归 B14F1（载荷形状已冻结于
  `specs/b5f1-channels/contracts/channel-contract.md` §8.1–§8.7）。
