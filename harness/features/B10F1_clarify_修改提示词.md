# B10F1 修改提示词（`/speckit.clarify` 用）

> **用途**：对**现有** B10F1 spec（`interrupt()` + `resume` HITL 闭环 · M1 已交付 ·
> 2026-11-13 基线 · 裁定 1…11 · FR 至 FR-026 · SC 至 SC-022 · US1…US4 ·
> P-01…P-17 · E-1…E-26 · 偏离登记 X-1…X-5）做「**多中断 `resume` map（by id）
> 跨层兑现（W2 · 串行步 24）· v1.0 runtime 完整性**」的增量修订。
> 本文件不是新 feature 的 `/speckit.specify` 初稿，而是给 `/speckit.clarify` 的输入。
>
> **背景一句话**：B27F1（2026-12-15 · 串行步 22 ✅）已交付**跨层中断机制本体**
> （FR-011…013 · ns 冒泡 + scratchpad 按子层隔离 + resume **定向回投** · blake2b DIFF
> 登记保持）；B9F1 增量（2026-12-15 · 串行步 23 ✅）已交付 `Command.PARENT`
> claim/delivery 并**实证投递 × resume 交互**（投递先于 interrupt 完成 · resume 无扰动 ·
> D-2 边界注记已落 `specs/b10f1-interrupt-resume/spec.md` Assumptions 第 5 条）；
> **本增量兑现 B27F1 Q2 裁定留给本 feature 的正交余量**——**跨层（子图）多中断
> `resume` map（by id）路由**（上游 `pregel/_algo.py:1285-1312` ns-hash 路由母版 ·
> 2026-12-15 探针已实证 freegraph 缺口：跨层双中断 map 恢复**不路由 · 图仍挂起**，
> 上游同场景**正常恢复**）并销 COMPAT :43 行（**不重复销账**：B27F1 只销「机制本体」·
> 本步销「跨层 map 路由 + 端到端验收」）。
>
> **执行前必须确认 active feature 是 B10F1**：
>
> ```bash
> .specify/scripts/bash/check-prerequisites.sh --json --require-spec --include-tasks
> ```
>
> 期望 `FEATURE_DIR` 以 `specs/b10f1-interrupt-resume` 结尾。
> `.specify/feature.json` 已切到 B10F1；**如果仍指向其他 feature，请先停止，
> 让我切换 feature 上下文**，不要在其他 spec 上执行本提示词。

---

## 提示词正文

### 1. 任务

请对 **B10F1（`interrupt()` + `resume` · M1 已交付 · 前置 B9F1 / B12F1 / B1F1 ·
后继 B22F1 / B30F1 / B25F1 等 · 本增量对应 COMPAT 串行步 24）** 的现有 spec 做一次
**增量修订**：让「多中断 `resume` map（by id）」从「**根级已通 · 跨层断裂**」走到
「**跨层全通**」——子图语境多个中断同时挂起时，`Command(resume={id: value, ...})`
的 map 形态 MUST 按 **id（= 命名空间摘要 · 上游 `from_ns` 同源）** 路由到**正确的
子图节点**（上游真能力 · 2026-12-15 探针实证），并按 **v1.0 圆满定义**收口
`.id` 算法与失败信号两个「可选对齐」项的处置。依据：

- **`COMPAT.md` 的 B10F1 行**（:43 ·「多中断 `resume` map（按 id）」+ 2026-12-15
  B27F1 交付注记 ·「本行按『**依赖登记**』重读（W2 · 复用 ns 机制实现多中断 map）」+
  「`.id` 算法对齐 `xxh3_128`（**可选**：内置 xxh3 或保留 blake2b 登记 DIFF）」+
  「失败信号类型（**可保留** `InterruptError` 登记 DIFF）」）；
- **串行步 24**（:109 · 前置 = 步 22 B27F1 ✅ + 步 23 B9F1 ✅）· **依赖边**（:148 ·
  B27F1 → B10F1（跨层）解锁注记）；
- **B27F1 的指名承接（W2）**（`specs/b27f1-subgraph/tasks.md` W1…W5 的 **W2** 条目 ·
  `specs/b27f1-subgraph/spec.md` **Q2 冻结裁定**（机制本体 = B27F1 · 正交余量 = B10F1 ·
  **FR-014**：B27F1 MUST NOT 越界销账本余量）· **P-10 行**（「多中断 resume map by id
  **不随本步销账**（Q2 · 归 B10F1 余量）」）· `harness/features/B10F1_interrupt与resume.md`
  文末「承接注记（B9F1 增量 → 本 feature · W2 边界复核）」）；
- **B9F1 增量的 D-2 边界**（`specs/b9f1-command-primitive/spec.md` 增量节 FR-027 ·
  `specs/b10f1-interrupt-resume/spec.md` Assumptions 第 5 条 · 投递 × resume 交互已实证：
  投递先于 interrupt 完成 · resume 无扰动 ⇒ 本增量跨层 map 路由 **MUST NOT** 扰动该交互 ·
  回归守卫在案）；
- **v1.0 圆满定义**（发起者 · 见 §2）。

即：

1. **跨层 map 路由主体**——子图语境多中断挂起 ⇒ `Command(resume={id1: v1, id2: v2})`
   按 id 路由到各自节点（上游母版 `pregel/_algo.py:1285-1312` `_scratchpad` 的
   `resume_map[namespace_hash]` 路由 + `types.py:617-618` `from_ns`（id = 命名空间摘要
   ⇒ **map 键 = id = namespace_hash · id 同源**）· clarify 轮 MUST 重核行号 + 实跑钉死）；
   **机制零重造**（复用 B27F1 已交付的 ns 冒泡 / 定向回投机制 · W2 指令：「MUST 复用
   FR-011/FR-012 的 ns 冒泡 / 回投机制」）；
2. **配套面判定**（clarify 轮对上游**实跑 + 源码双证**后写死 · 不得猜）：**部分 map**
   （只指定部分 id ⇒ 未指定的仍挂起？）· **三层嵌套**中断的 map 路由 · **根层 + 子图层
   同轮混合中断**的 map · **空 dict**（M1 已裁「真空为真 ⇒ 恢复零个 ⇒ 全部仍挂起」——
   跨层语境复核）· **map 与标量混用** · 路由失败的**失败信号**（键不是任何挂起中断的
   id ⇒ M1 判定表 ⑦ 口径复核）；
3. **两个「可选对齐」项的处置写死**（Q2/Q3 · `.id` 算法 xxh3 vs blake2b · 失败信号
   InterruptError 保持 or 对齐——均须走完整程序）；
4. **验收载体**——跨层 map 恢复的**差分对上游实跑对照**（值对拍 · 缺席即 skip 纪律）+
   e2e + `harness/verification/B10F1/` 同批 + demo 扩展；
5. **v1.0 完整性审计**——按 §2 定义审计 B10F1 的 runtime 缺口；**不允许**把任何
   runtime 项写成「留给 v2」；每条缺口给 **v1 owner**。

本次**只在 spec 层面工作**：

- 修改 `specs/b10f1-interrupt-resume/spec.md`；
- 在 spec 中登记对 `COMPAT.md`（B10F1 行 :43 状态销账 · 串行步 24 :109 · `Interrupt`
  机读行 :171 `.id` 摘要算法注记 · `interrupt` 机读行 :191 失败信号注记）/ 上游与下游
  feature spec（**B27F1**（W2 状态回填）/ **B30F1**（W4 · async 镜像面 · 无提示词初稿
  文件 ⇒ 注记落 `specs/b27f1-subgraph/tasks.md` W4 行 + 本 spec）/ **B25F1**（W5 ·
  最终验收覆盖多中断跨层））/ `specs/b27f1-subgraph/`（W2 状态回填）/
  `harness/verification/B10F1/acceptance.py` + `manual-verification.md`（**同批同步 ——
  承接义务 ②**）/ `plan.md` / `tasks.md` 的后续回溯修订义务；
- **不要**本轮直接改 `src/` / `tests/` / `COMPAT.md` / `plan.md` / `tasks.md`；
- **不要**进入 `/speckit.implement`。

### 2. v1.0 圆满定义（发起者定义 · 本次审计的镜头）

1. **runtime 能力是第一目标**（80% 价值）。freegraph **v1 阶段就应该对齐上游
   LangGraph 的全部 runtime 能力**，**不允许留给后续 v2**；项目完结后若发现更优秀
   的 runtime 设计，应积极更新本项目（治理机制 = 宪法原则 XI「上游版本变化重新
   核实」+ 原则 XII「最优设计优先 · 破冻结面三条」+ COMPAT 维护规则——**机制已在，
   照章执行**）。
2. **图框架的可视化能力必须做到三点**：① 图可以导出 **mermaid**（B22F1 已交付）；
   ② **运行时事件流数据可导出**，能加载到第三方平台（如 **LangFuse**）；③ 图框架
   **不亲自实现交互式调试 IDE**，但必须留下**可调用的钩子 / 接口 / SDK**，让后续
   开发者基于图框架开发出自己的 IDE / RPA 工具。
3. 一句话：**数据可导出、可被调用**，图框架就算圆满。

> **B10F1 在其中的位置**：多中断 HITL 是「**人机协同**」runtime 的核心形态——上游
> LangGraph 的自我定位逐字含「**human-in-the-loop**」（`harness/docs/oss/python/langgraph/
> overview.md`）；跨层 map 路由缺失 ⇒ 子图语境的并行多审批场景**只能逐个标量恢复**
> （且跨层多中断实测**根本恢复不动**）⇒ 第三方 IDE / RPA 工具（圆满定义③的消费方）
> 无法对子图审批做「一次提交 · 多处分发」的编排。**参考**
> `harness/reports/图框架的行业定位.md`（§0「80% 价值在运行时」/ HITL 定位 /
> 可视化三层）。⚠️ 该报告的旧定位（「③ 推到 v2」）已被 **COMPAT.md 的 v1 圆满清单**
> （2026-11-26 · v2 取消）取代——以 COMPAT v1 清单 + 发起者本定义为准；报告仅取
> 分析框架。

### 3. 先读这些文件（按顺序）

1. `COMPAT.md`：**B10F1 行**（:43 · 含 2026-12-15 B27F1 交付注记 + 「依赖登记」重读）、
   **B27F1 行**（:59 · 交付全集）、§4.1 **串行步 22**（✅）与**步 24**（:109）、
   **依赖边**（:148）、`Interrupt` 机读行（**:171** · `.id` 自动生成归 B10F1 + blake2b
   DIFF 注记）、`interrupt` 机读行（**:191** · 失败信号类型 DIFF + `.id` 摘要算法
   DIFF）、§0 已对齐基线、`## v1 圆满清单`
2. `.specify/memory/constitution.md`（原则 **I 零 LangSmith / II 内核纯净 / V 人工验收 /
   VII 契约冻结（v1.8.0 破冻结面三条 + 跨 feature 承接接线通则）/ VIII 证据与术语纪律 /
   X 兼容矩阵 + 署名头 / XI 上游优先（逐字 · 含怪癖 · 不抄依赖 · 版本重核实）/
   XII 最优设计**；尤其 **v1.11.0**（判据级追溯 + 冻结断言清单实测化）· **v1.14.0**
   （拆分而不删）· **v1.18.x**（追认计数口径））
3. `specs/b10f1-interrupt-resume/spec.md`（**旧基线** · 921 行 · 承接条款 H-1…H-5 ·
   裁定 1…11（尤其 **裁定 3**（InterruptError）/ **裁定 4**（`Command(resume=)` 判定表
   ——**「映射」的唯一事实源 = FR-013**）/ **裁定 6**（`.id` 生成 · blake2b · X-4 DIFF）/
   **裁定 7**（同节点多 `interrupt()` **按序匹配** · 上游 docstring 逐字）/ **裁定 8**
   （中断不是回滚）· **FR-013**（输入形态 × 挂起中断数判定表 · ①…⑧ 八条）· US1…US4 ·
   Edge Cases（**已含**「两个不同节点同时中断 ⇒ 可用按 id 的映射分别恢复」与「恢复值
   是 dict ⇒ 全部 key 都是挂起中断 id 才当映射」两条）· P-01…P-17 · E-1…E-26 ·
   §4 偏离登记（**X-3**（map 识别规则 STRICTER）· **X-4**（blake2b DIFF））
   + `contracts/interrupt-resume-contract.md`（§6.1 判定顺序）+
   `contracts/checkpoint-contract.md` + `contracts/upstream-parity.md` + `checklists/`
   ⚠️ **spec 状态行「Draft」vs M1 已交付（tasks 59/59 [X]）**——状态行属历史遗留，
   增量节顺手订正（拆分而不删）
4. **B27F1 承接母版**（本轮直接输入）：`specs/b27f1-subgraph/spec.md`（**Q2 冻结裁定**
   + **FR-011…FR-014** + **P-09/P-10 行**）· `tasks.md`（**W2** 条目 ·「MUST 复用
   FR-011/FR-012 的 ns 冒泡 / 回投机制实现 resume map（by id）——落点 = `_resume_graph`
   既有路径 + ns-hash 源（上游 `_algo.py:1312-1314` 对位 · **id 同源 = `from_ns` 派生**）」）·
   `contracts/subgraph-runtime-contract.md`（ns 机制契约）·
   `harness/verification/B27F1/manual-verification.md`（**D-06/D-07** 跨层中断/恢复
   判词 SAME · 三层嵌套 D-07）· `tests/differential/test_b27f1_subgraph_parity.py`
   （跨层 interrupt/resume 差分断言）
5. **B9F1 增量边界参照**：`specs/b9f1-command-primitive/spec.md` 增量节 **FR-027**
   （resume 交互判定 · D-2 边界）+ §8 审计表（「多中断 `resume` map（by id）⇒ B10F1
   步 24 · W2」）+ `harness/verification/B9F1/manual-verification.md` 追加追认节
   （投递 × resume 实证）
6. 上游源码（**行号 MUST 在 clarify 轮重新核实** · 2026-12-15 探针轮已核的初值如下）：
   - `langgraph/pregel/_algo.py:1285-1312`（**跨层 map 路由母版**——`_scratchpad` 的
     `resume_map: dict[str, Any] | None` 参数 + **`namespace_hash in resume_map` ⇒
     `task_resume_write.append(mapped_resume_write)`**（:1311-1314）· clarify 轮 MUST
     重读全逻辑 + 实跑钉死）
   - `langgraph/pregel/_loop.py:903-920`（resume-map by id 入口 + **多中断须 id** +
     **map 识别启发式**（:910-914 ·「全部 key 长得像 `xxh3_128` 摘要」））
   - `langgraph/types.py:575-624`（`Interrupt` · **`id = xxh3_128_hexdigest(ns)`**
     （:612）· **`from_ns(value, ns)`**（:617-618）⇒ **map 键 = id = namespace_hash ·
     id 同源**）
   - `langgraph/types.py:851-868`（`interrupt()` docstring · 从节点起点重跑 +
     **同节点多 interrupt 按序匹配**）
   - `langgraph/pregel/main.py:3295-3310`（W2 引用的 `_resume_graph` 既有路径 ·
     行号 clarify 轮重核）
   - **投递行为的实测项**（MUST 实跑 · 不得只读源码）：跨层多中断 map 路由 / 部分 map /
     三层嵌套 / 根+子混合中断 / 空 dict / 非 id 键的失败信号
7. `harness/proposals/立项书.md`：**§5.2 B10F1 行**（:488 ·「interrupt() + resume ·
   HITL 中断/恢复闭环；从节点起点重跑；恢复须挂 checkpointer」· 2,945 行）
8. `harness/reports/图框架的行业定位.md`（§0「80% 价值在运行时」/ HITL 定位 /
   可视化三层 —— 圆满定义镜头的分析框架；**旧定位已被 COMPAT v1 清单取代**）
9. 当前代码 / 工件（只读）：`src/freegraph/runtime/superstep.py`（**:3282** 判定表注释 ·
   **:3610-3650** map 查找 + `per_node` 恢复值分发 + 定向回投路径——⚠️ **缺口根因候选**：
   `per_node` 以**节点名**为键 ⇒ 跨层多中断共享载体节点名时**碰撞/不可区分**（clarify 轮
   源码复核确认））· `src/freegraph/runtime/_interrupt.py`（blake2b id 生成 :127-135 ·
   `from_ns` 语义 :253-259）· `src/freegraph/runtime/_ns.py`（ns 机制 · B27F1 载体）·
   `src/freegraph/runtime/errors.py`（`InterruptError`）·
   `harness/verification/B10F1/`（既有验收面）· `harness/verification/B27F1/`（D-06/D-07
   母版）· `harness/demo/graph_core.py`（B 组中断用例）

### 4. 必须知道的现状冲突（不要沿用旧 spec / 旧注记）

| 旧口径（spec / 代码 / 文档现状） | 当前权威（COMPAT v1 清单 / 上游 1.2.11 / 探针实证） | 处置 |
|---|---|---|
| Edge Cases「两个不同节点同时中断 ⇒ 可用按 id 的映射分别恢复」（M1 措辞） | **根级已通 · 跨层断裂**：2026-12-15 探针——根级并行双中断 map 恢复两侧一致 ✓；**子图双中断 map 恢复：上游 ✓（各节点拿到各自值）vs freegraph ✗（map 不路由 · 图仍挂起）** | 增量节写死跨层路由 FR；Edge Case 注记「跨层语境由本增量兑现」 |
| M1 裁定 4 判定表（①…⑧）未区分**根级 / 跨层**语境 | 判定表的 map 分支（⑥⑦）在跨层语境**路由失效**（缺口根因 = `per_node` 节点名键碰撞 · 待源码复核） | 判定表**跨层增补行**（拆分而不删 · 原表逐字保留） |
| 「多中断 resume map」可能被误读为**全新工作** | **M1 已交付**：单值恢复 + 同节点按序匹配（裁定 7）+ **根级** map 恢复（裁定 4 ⑥ + `superstep.py:3615` 实现）⇒ 真实缺口 = **跨层路由**（W2 正交余量） | 增量定位写死「兑现余量 · 非全新工作」 |
| B27F1 P-10「多中断 resume map by id 不随本步销账（Q2 · 归 B10F1 余量）」+ **FR-014**（B27F1 MUST NOT 越界销账） | 本增量 = 该余量的**唯一落点**（W2 指名）⇒ 销账后 B27F1 W2 行回填「已兑现」 | COMPAT :43 销账 + B27F1 W2 回填（不重复销账纪律） |
| `.id` 算法 blake2b-128（裁定 6 · X-4 DIFF 登记） | COMPAT :43「**可选**：内置 xxh3 或保留 blake2b 登记 DIFF」；上游 xxh3 来自**第三方 `xxhash` 包**（`types.py:24`）⇒ freegraph 零依赖红线下「对齐」= **纯 Python 内置实现**（~150-250 行复杂算法 + 对拍负担） | Q2 拍板写死（推荐保留 blake2b · 见 §6） |
| 失败信号 `InterruptError`（裁定 3 · DIFF 登记） | COMPAT :43「**可保留** `InterruptError` 登记 DIFF」 | Q3 拍板写死（推荐保留 · 见 §6） |
| map 识别规则 X-3（freegraph STRICTER「全部 key 都是挂起中断的 id」vs 上游启发式「长得像摘要」） | 已签 STRICTER · 更精确 · 消除歧义 | **保持 · 不再重裁**（澄清轮只复核跨层语境下该规则仍成立） |
| B9F1 增量 D-2 边界（投递 × resume 交互已实证：投递先于 interrupt · resume 无扰动） | 本增量跨层 map 路由 **MUST NOT** 扰动该交互 | 回归守卫判据化（B9F1 `test_command_parent_resume.py` 恒绿） |
| spec 状态行「**Draft**」 | M1 已交付（tasks 59/59 [X] · 2026-11-13…15） | 增量节顺手订正状态行（拆分而不删） |

### 5. B10F1 本次要覆盖的改动面

来自 `COMPAT.md` 的 B10F1 行（:43 · 串行步 24）与 v1.0 圆满定义：

1. **跨层 map 路由主体**：子图语境多中断挂起 ⇒ `Command(resume={id: v, ...})` 按
   id（= namespace_hash · 上游 `from_ns` 同源）路由到各自节点；**机制零重造**
   （复用 B27F1 ns 冒泡 / 定向回投 · W2 红线）；
2. **配套面写死**（逐项上游实跑 + 源码双证）：部分 map（未指定 id ⇒ 仍挂起？）/
   三层嵌套 / 根+子同轮混合中断 / 空 dict 跨层复核 / map 与标量混用 / 非 id 键失败信号
   （M1 判定表 ⑦ 跨层复核）；
3. **两个「可选对齐」项处置写死**（Q2 `.id` 算法 · Q3 失败信号——保持 or 对齐须走
   完整程序 + 追认）；
4. **契约面预期 = 零新增**（`Interrupt` / `InterruptError` 已就位；若实现需要新 L1
   符号 ⇒ 只增不改 + 登记 + COMPAT 口径回填 · 尽量论证为零）；
5. **差分与验收**：跨层 map 恢复**值对拍**（上游实跑 · 缺席即 skip · 假 SAME == 0）+
   回归恒绿（M1 E-1…E-26 + B27F1 D-06/D-07 + B9F1 投递 × resume D-2 守卫）+
   `harness/verification/B10F1/` 同批 + demo 扩展；
6. **下游承接登记**：**B30F1**（W4 · async 镜像面——注记落
   `specs/b27f1-subgraph/tasks.md` W4 行 + 本 spec）· **B25F1**（W5 · 最终验收覆盖
   多中断跨层）⇒「立项 / 补做时核对承接」注记 + 对应提示词初稿承接注记（存在的）。

### 6. 必须先问我的决策点（最多 5 个）

请**逐个**提问，每次只问一个；问题和选项用中文；每个问题给出**推荐选项**和理由。
不要问上游已有明确答案的点（部分 map / 三层嵌套 / 混合中断等**行为形态** = 执行点：
clarify 轮实跑上游后**照抄钉死**，MUST NOT 拿来问）；只问下面这些「上游有多个可选
形态 / 与现有冻结面或宪法冲突 / v1.0 圆满定义需要拍板」的点。

#### Q1. 范围边界（跨层 map 路由主体 + 配套面）

上游跨层 map 路由是**ns-hash 逐任务路由**机制（`_scratchpad(resume_map,
namespace_hash)`）。配套面（部分 map / 三层嵌套 / 混合中断 / 空 dict / 混用形态）若
全部纳入，本增量范围中等；若只交付「双中断 map 路由」，配套面会留悬空账。

- **A（推荐）**：**跨层 map 路由全链**——路由主体 + 配套面五件（部分 map / 三层嵌套 /
  根+子混合 / 空 dict 跨层复核 / map 标量混用）**一次做完**（每面独立可验收 · 形态全部
  上游实跑钉死）；**机制零重造**（复用 B27F1 ns 机制 · W2 红线）。理由：① 悬空配套面
  = 死账（违「不留死账」纪律）；② 五件形态全部有上游对位物（照抄区）；③ 与 B9F1 增量
  Q1 = A 同款纪律（单跳全链 · 一次做完）。
- **B**：只修「双中断 map 路由」核心断点 + 配套面登记余量（生效条件表）——留悬空账 ·
  不推荐。
- **C**：自定义组合（你指定）。

#### Q2. `.id` 摘要算法（xxh3_128 对齐 vs blake2b 保持）

上游 `Interrupt.id` = `xxh3_128_hexdigest(ns)`（`types.py:612/618` · 来自**第三方
`xxhash` 包**）；freegraph = 标准库 `blake2b(ns, digest_size=16)`（裁定 6 · X-4 DIFF
登记 · 同 32 位十六进制长度）。COMPAT :43 明示「**可选**」。⚠️ 零依赖红线（宪法依赖
白名单：必装运行时依赖 = 无）⇒「对齐」= **纯 Python 内置 xxh3 实现**（xxh3-128 非
标准库 · 需自写 ~150-250 行 + 差分对拍验证）。

- **A（推荐）**：**保留 blake2b-128 + X-4 DIFF 登记保持**。理由：① 零依赖红线下
  「内置 xxh3」= 自写复杂摘要算法（实现 + 验证成本 > 对齐收益）；② **形态同款**
  （32 位十六进制）· **唯一性同款** · id 是**不透明句柄**（算法不影响语义 ——
  「唯一定位一次中断」的用途不依赖具体算法）；③ **跨层 map 路由依赖的是「id 同源 =
  `from_ns` 派生」而非算法本身**（路由判据 = 键匹配挂起中断 id · 与摘要算法无关）；
  ④ B27F1 已按 blake2b 登记 DIFF（D-07 / ns 派生 id）——保持一致；⑤ COMPAT 明示
  「可选」⇒ 不对齐不违任何 MUST。
- **B**：**内置纯 Python xxh3_128 实现**（与上游算法逐字对齐 · 零依赖保持；代价 =
  ~150-250 行复杂算法代码 + 与上游 `xxhash` 包的差分对拍验证负担 + blake2b 时代
  存量断言全批核对）。
- **C**：自定义（你指定）。

#### Q3. 失败信号类型（`InterruptError` 保持 vs 对齐上游）

freegraph = `InterruptError`（L2 异常 · 裁定 3 冻结 · `reason` 封闭取值域）；上游 =
内置 `RuntimeError`（无挂 checkpointer 场景 · 文案母版 `_loop.py:905-908` 已照抄消息
要点）。COMPAT :43 明示「**可保留** `InterruptError` 登记 DIFF」。

- **A（推荐）**：**保持 `InterruptError`**（裁定 3 冻结面不动 · 消息要点已逐字同款 ·
  `reason` 封闭取值域比上游 `RuntimeError` 字符串匹配**更可判定** = STRICTER 方向 ·
  翻转 = 破冻结面全程序 + 既有负向测试全批翻转，收益仅「异常类型对齐」一项 · 不成
  比例）。若选 A ⇒ spec 只**复核注记**（裁定 3 理由注记补「跨层语境复核通过」· 判词
  本体不动）。
- **B**：对齐上游 `RuntimeError`（破裁定 3 + 负向测试全批翻转 + 追认包扩容）。
- **C**：自定义（你指定）。

#### Q4. 差分与验收的深度

上游跨层 map 路由行为**可实跑**（2026-12-15 探针已实证：上游 ✓ vs freegraph ✗ ·
`langgraph 1.2.11` 已装）。

- **A（推荐）**：**三层**——① **跨层 map 恢复值对拍**（同一「子图双中断 + map 恢复」
  图在两侧各跑一遍 ⇒ 各节点恢复值 / 挂起状态 / 最终状态逐项值对拍 · 缺席即 skip 纪律
  保留 · **假 SAME == 0**）；② **回归恒绿**（M1 E-1…E-26 判据逐字不变 + B27F1
  D-06/D-07 跨层判词恒绿 + B9F1 投递 × resume D-2 守卫恒绿 + 零依赖门禁）；③
  **冻结面审计**（ns 机制零重造 · 裁定 3/4/6/7 判词按 Q2/Q3 处置 · 契约层 50 恒定
  论证）。判词三态 · 假 SAME == 0。理由：跨层路由是运行期行为 · 源码参照不足以定值
  语义（B7F3 Q5 / B9F1 裁定 33 同款论证）。
- **B**：只做单测（不对上游实跑）——跨层语义失去上游锚定（违原则 XI）。
- **C**：自定义组合（你指定）。

### 7. 修改 spec 的硬性要求

1. **增量而不是重写**：新增
   `## 2026-12-XX B10F1 多中断 resume map 跨层兑现（增量 · W2 · 串行步 24）`；
   旧 `## Clarifications` / 承接条款 H-1…H-5 / 裁定 1…11 / FR-001…FR-026 /
   SC-001…SC-022 / 用户故事 / `## Upstream Parity` **保留**，但逐条标注哪些是历史、
   哪些被本增量替代或**补充注记**（裁定 4 判定表：跨层增补行 · 原表逐字保留；Edge
   Cases 两条 map 相关条目：注记「跨层语境由本增量兑现」）；增量 FR 编号**续接
   FR-026**（clarify 轮写死）；裁定编号续接 **11**；SC 续接 **SC-022**；X 编号续接
   本 spec 既有最大（**X-5** ⇒ 新增自 **X-6**）；
2. **新增 / 修订的 FR 必须可测试**（行为级断言 + 对跑场景），至少覆盖：
   - 跨层 map 路由主体（子图双中断各拿各值 · 值对拍 · 三层嵌套 · 混合中断）；
   - 配套面（部分 map / 空 dict / 混用 / 非 id 键失败信号 —— 按 clarify 轮实跑结果
     逐面判据化）；
   - Q2/Q3 处置（保持 ⇒ 判据逐字不动；对齐 ⇒ 破冻结面全程序 + 既有断言翻转清单）；
   - **机制零重造**（ns 冒泡 / 定向回投复用 —— 结构断言：零新增 ns 机制路径）；
   - **零依赖红线**（路由路径零第三方 import · `dependencies = []` 不变）；
   - **既有冻结面**：M1 判定表 ①…⑧ 图内语义逐字不变 · 裁定 3/5/6/7/8 不破 ·
     契约层 `__all__` 恒 50（或按论证的只增不改）；
3. **v1.0 完整性**：spec 中不得把任何 runtime 缺口写成「留给 v2 / 平台化再说」；
   每条缺口给 **v1 owner**（本 feature / B30F1 / B25F1 / 登记生效条件的后续增量）；
4. **上游证据**：每条上游引用标注版本 + `路径:行号`（§3-6 已给 2026-12-15 探针轮
   初值；clarify 轮 MUST **重新核实**）；行为断言 MUST 有实测支撑——尤其
   `_algo.py:1285-1312` 的路由全逻辑 / `_loop.py:910-914` 识别启发式 /
   `types.py:612/617-618` id 同源（只读源码支撑「形态」类断言，行为断言须实跑）；
5. **冻结面 / 回溯修订登记**：在 spec 中列出需要回溯修订的文件：
   - `specs/b10f1-interrupt-resume/spec.md`（本轮落点）
   - `COMPAT.md`（B10F1 行 :43 状态销账 · 串行步 24 :109 · `Interrupt` 机读行 :171 ·
     `interrupt` 机读行 :191 注记）
   - `specs/b27f1-subgraph/`（**W2 状态回填** · spec 承接节 + tasks W2 注记「已兑现」）
   - `harness/verification/B10F1/acceptance.py` + `manual-verification.md`
     （**同批同步 —— 承接义务 ②** · 新闸口/断言 + 覆盖率基线处置 + Q2/Q3 若涉追认）
   - `harness/features/README.md` + 下游提示词初稿承接注记（B30F1 W4 / B25F1 W5）
   - `src/freegraph/runtime/`（跨层路由接线落点 · `superstep.py` / `_interrupt.py` /
     `_ns.py` —— 登记给 tasks · 本轮不动 · **W2 红线：复用 ns 机制零重造**）
   - `tests/`（跨层 map 单测 + 上游实跑对照 + **既有冻结断言扫描清单** —— 承接义务 ①：
     会变红的既有断言（尤其 M1 E 系列 / B27F1 D-06/D-07 / B9F1 D-2 守卫 / freeze
     guards / 计数断言）MUST 在 spec 回溯义务表列全 —— **沙箱实测补全 · MUST NOT 只凭
     推理** · 宪法 v1.11.0）
   - `plan.md` / `tasks.md`（本 feature · 增量任务化）
6. **不要**修改 `src/`、`tests/`、`COMPAT.md`、`plan.md` / `tasks.md`；本轮只产出
   **spec 修订**（其余在 spec 中登记为后续义务）。
7. **澄清完成后**：写回 `specs/b10f1-interrupt-resume/spec.md`；重新校验
   `specs/b10f1-interrupt-resume/checklists/`（若存在）；在完成报告中列出
   「本轮问了哪些问题 / 哪些进入 plan/tasks / 哪些是历史」。

### 8. 完成标准

- B10F1 spec 不再包含与 COMPAT v1 圆满清单 / 上游 1.2.11 / B27F1 + B9F1 交付事实
  冲突的「现行」MUST（状态行「Draft」/ Edge Cases 跨层措辞 / 裁定 4 判定表跨层缺口
  全部完成历史标注或增量替代）；
- 4 个决策点都有明确答案（或明确标注为后续 plan 决策）；
- **v1.0 完整性**：跨层 map 路由与配套面逐条有上游锚点（`langgraph 1.2.11` +
  `路径:行号` · clarify 轮重核 + 实跑）；Q2/Q3 处置写死；
  **没有「留给 v2」的 runtime 项**；
- **W2 边界守卫**：ns 机制零重造（复用断言判据化）· B27F1 已签判词（D-06/D-07 ·
  Q2 裁定「机制本体 = B27F1」）处置逐条列明；
- **零依赖红线不破**：路由路径零第三方 import；
- **承接义务三条已登记**：① 既有冻结断言扫描清单（沙箱实测）② acceptance.py
  同批同步 ③ 现行口径重读（门面 11 / 契约层 50 / runtime 32 / 矩阵 57 行）；
- 列出下一棒要更新的文件与 feature；
- 明确告诉用户：**本轮只改 spec，尚未实现；下一步应执行 `/speckit.plan` 或先更新
  plan/tasks**。

---

## 使用备注

- 如果 `/speckit.clarify` 只能修改 spec 而不能改 plan/tasks/COMPAT，这是预期行为：
  本轮只把「要什么」定清楚；**plan/tasks/COMPAT 的同步放到下一步**。
- 如果当前 active feature 不是 B10F1，先停止并告知我，不要动其他 feature 的 spec。
- **串行位置**：B10F1 本增量是 COMPAT §4.1 的**第 24 步**（前置 = 第 22 步 B27F1 ✅ +
  第 23 步 B9F1 ✅）；**后继**：步 25 **B22F1**（W3 · xray 渲染消费）→ 步 29 **B30F1**
  （W4 · async 镜像）→ 步 30 **B25F1**（W5 · 最终验收覆盖子图）。
- 参考资料：`harness/reports/图框架的行业定位.md`（运行时 80% / HITL 定位 / 可视化
  三层；**注意旧定位已被 COMPAT v1 清单取代**）· `harness/docs/oss/python/langgraph/`
  官方文档（**human-in-the-loop / interrupt / resume 相关散文对照**——尤其多中断与
  resume map 的用户文档口径）· `COMPAT.md` 的 B10F1 / B27F1 / B22F1 行 · `Interrupt` /
  `interrupt` 机读行 · 依赖边表。
- **承接义务（现行）**：① 破冻结面的 feature MUST **同批扫描既有冻结断言**（B5F1
  教训 15 处 / 11 文件 · B27F1 教训 16 处基线 · B9F1 增量教训 7 处（含回归实测新发现
  2 处）——本轮若动判词，扫描面含 M1 E 系列 / B27F1 D-06/D-07 / B9F1 D-2 守卫 /
  freeze guards / 计数断言 / acceptance 脚本）；② MUST **同批同步对应
  `harness/verification/<feature>/acceptance.py`**；③ 引用公开面时按**现行口径**重读
  —— 门面 **11** / 契约层 **50** / runtime **32** / COMPAT 机读段 **57** 行。
- **B10F1 增量的既有承接**（已落 `harness/features/B10F1_interrupt与resume.md` 文末
  「承接注记（B9F1 增量 → 本 feature · 2026-12-15 · W2 边界复核）」节）：投递 × resume
  交互已实证（投递先于 interrupt · resume 无扰动）⇒ 本增量跨层 map 路由 MUST NOT
  扰动该交互；`Command.resume` 槽位运行期语义归本 feature（B10F1 多中断 resume map =
  W2 · `specs/b27f1-subgraph/tasks.md` W2）。核对表 = `specs/b27f1-subgraph/` 的
  Q2 冻结裁定 + FR-011…FR-014 + P-09/P-10 + `contracts/subgraph-runtime-contract.md`。
- **2026-12-15 探针基线**（本提示词编写轮实跑 · clarify 轮 MUST 重跑复核）：
  - 根级并行双中断 + map 恢复：freegraph ✓ == 上游 ✓（M1 裁定 4 ⑥ 已交付）；
  - 子图单中断 + 标量 / map 恢复：freegraph ✓（B27F1 FR-012 定向回投已交付）；
  - **子图双中断 + map 恢复：上游 ✓（`['sa=A', 'sb=B']` · 无残留挂起）vs freegraph ✗
    （map 不路由 · 图仍挂起 · `log=[]`）⇒ 本增量的核心缺口**；
  - 缺口根因候选（待 clarify 轮源码复核）：`superstep.py:3610-3625` `per_node` 以
    **节点名**为键 ⇒ 跨层多中断共享载体节点名时碰撞 / 不可区分；上游以
    **namespace_hash** 为键逐任务路由（`_algo.py:1311-1314`）⇒ **id 同源 = `from_ns`
    派生**（W2 指令口径）。