# Implementation Plan: B5F1 · Channel 抽象 + `LastValue` + `BinaryOperatorAggregate` + `EphemeralValue`

**Branch**: `b5f1-channels` | **Date**: 2026-11-08 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/b5f1-channels/spec.md`

**feature ID**: `B5F1`（**M1 运行时内核**的第 6 个 feature · 前置 **B4F1** · 后续解锁 **B5F2**）

---

## Summary

交付 freegraph 的**通道抽象**与三类通道实现，把「**覆盖 vs 归约 vs 清空**」这条状态语义
收敛到**一个**实现点（spec §1 的核心价值）：

| 通道 | 语义 | 关键规则 |
|---|---|---|
| `LastValue` | **无归约器 ⇒ 覆盖**（C3） | 一次写入调用收到多于一个值 ⇒ **显式失败** |
| `BinaryOperatorAggregate` | **有归约器 ⇒ `reducer(current, new)`**（C2） | 空值按**类型**推导；首次写入分「有值 / 无值」两分支 |
| `EphemeralValue` | **路由通道 · 每 super-step 清空**（C7 / C8） | 显式 `clear()` ⇒ 回到「无值」；一步内多值 ⇒ **显式失败** |

外加：**统一抽象**（`Channel`）· **schema → 通道的映射入口**（`build_channel` / `build_channels`）·
**两个 L2 错误类型**（`EmptyChannelError` / `InvalidChannelUpdateError`）· **独立验收脚本**。

技术方案（全部**标准库**，零第三方依赖）：

| 环节 | 手段 | 依据 |
|---|---|---|
| 抽象形态 | `abc.ABC` + `@abstractmethod`（`clear()` 给默认无操作实现） | research **D-01** · spec FR-001 / FR-002 |
| 属性只读 | `__slots__`（私有槽）+ 4 个只读 `property` | research **D-02** · spec FR-002 / FR-013 |
| 「无值」表示 | 模块私有 sentinel `_MISSING = object()`（**MUST NOT** 用 `None`） | research **D-03** · spec FR-011 ③ |
| 空值推导 | 剥 `Annotated`/`Required`/`NotRequired` → 抽象容器映射 → `typ()`（失败 ⇒ 初始「无值」） | research **D-05** / **D-06** / **D-07** · spec FR-006 |
| 首次写入 | 有值 ⇒ `reducer(current, new)`；无值 ⇒ **直存**（不调归约器） | research **D-08** · spec FR-007 · 裁定 4 |
| 冲突检测 | 写入**之前**统一检测（`len(values) > 1` ⇒ 抛错，值不变） | research **D-09** · spec FR-004 / FR-010 |
| 映射规则 | 有归约器 ⇒ BinOp；无 ⇒ LastValue；路由 ⇒ Ephemeral（显式创建） | spec FR-012 · 裁定 8 |
| 错误类型 | L2 手写 `__init__` + 结构化字段（`key` / `received_count` / `expected_count`）+ 英文摘要 | research **D-10** · spec FR-017 |
| 规模口径探针 | `len(gc.get_referents(channel))`（**不**计时、**不**数行） | research **D-12** · spec FR-013 ①② · SC-022 |

**零新增依赖、零新增公开 API、零新增门禁编号**：契约层 18 符号面与门面 7 符号面**一字不动**
（G7 / G15 / G19 恒成立）；`freegraph.runtime` 的导出从 **4 → 12** 个符号（**L2 内部 API**，
不进兼容矩阵 · 沿用 B4F1 裁定 6 ③）；`langgraph` **不写进任何依赖声明、CI 也不装**。

**四处「与上游机制不同、但语义等价」的登记**（详见 [research.md](./research.md) §3 与
[contracts/upstream-parity.md](./contracts/upstream-parity.md)）：

1. **清空机制**：freegraph = 显式 `clear()`；上游 = 对本步未更新的通道调 `update(空序列)`
   （`pregel/_algo.py:326-334`）⇒ **可观察语义等价**（spec 裁定 6）。
2. **剥离口径**：freegraph = 窄口径（只剥 `Annotated`/`Required`/`NotRequired`）；
   上游 = 无差别剥 `__origin__`（`binop.py:22-28`）⇒ **空值结果完全等价**（research D-05）。
3. **抽象容器映射**：freegraph 与上游**同 6 项**（`binop.py:83-88`）⇒ 无差异。
4. **冲突异常的落地**：`LastValue` / `EphemeralValue` 在**通道层**抛（上游亦然），
   异常类型是 freegraph 自有的 `InvalidChannelUpdateError`（上游用 `InvalidUpdateError`）。

---

## Technical Context

**Language/Version**: Python **≥ 3.11**（`pyproject.toml` 的 `requires-python = ">=3.11"`）；
**typing 构件上限 = 3.11**（宪法「运行时环境基线」）—— 本 feature 用到的 typing 构件**全部 ≤ 3.11**：
`typing.Any` · `collections.abc.Callable` / `Sequence` / `Mapping` · `abc.ABC` / `abstractmethod` ·
`typing.Protocol`（**仅**用于类型标注）· `gc.get_referents`（标准库 · 非 typing）。
**MUST NOT** 使用 `TypeAliasType`(3.12) / `override`(3.12) / `ReadOnly`(3.13) / `TypeIs`(3.13)
或 PEP 695 `type` 语句。**主判定 = CI 矩阵最低档 3.11 跑全量测试**（含 `tests/runtime/`）。

**Primary Dependencies**: **运行时零第三方依赖**（`dependencies = []` · 沿用现状）。
**开发期**：`pytest`（既有 `[dependency-groups] dev`）—— **零新增**。
**本 feature MUST NOT 把 `langgraph` 写进任何依赖声明**（沿用 B4F1 澄清 Q5 的口径）
⇒ 与上游的对照由 `contracts/upstream-parity.md` 的**逐条 `路径:行号`** 承载（spec FR-021）。
⚠️ **覆盖率工具也不进依赖**（research D-13）⇒ 开发期临时安装、实测输出记入人工验证记录。

**Storage**: N/A —— 本 feature 无运行时持久化（checkpoint 属 **B14F1**）。
**仓库内的权威工件** = **纯文本 Markdown 契约**
（`contracts/channel-contract.md` = 通道契约的唯一权威 · `contracts/upstream-parity.md` = 上游对照表）。

**Testing**: pytest + 标准库 `abc` / `collections.abc` / `gc` / `typing` / `operator`。
**需要子进程的断言**（SC-005 的「导入后 `sys.modules` 增量中非标准库条目数 == 0」·
「环境变量读取次数 == 0」·「出站连接次数 == 0」）**必须在子进程中执行**
⇒ **复用 B4F1 已有的 `tests/runtime/conftest.py` 夹具 `run_in_subprocess`**（session 级；
回传 `env_reads` / `egress` 两个计数器）⇒ **既有 conftest 零改动**。

**Target Platform**: 任意 CPython 3.11+ 平台（Linux / macOS / Windows）。
CI 的 `testpaths = ["tests"]` ⇒ 新增 `tests/runtime/test_channel_*.py` **自动被收集**，**CI 配置零改动**。

**Project Type**: library（Python 库；发行名 = 导入名 = `freegraph`；D1 决议：不拆独立发行包）。

**Performance Goals**: **N/A（不设时间预算）** —— 通道操作是**纯内存**、**常数级**、无 I/O / 无网络 / 无锁。
**规模口径**用**结构探针**表达（research **D-12** · **D-17**）：① **主判据 = 引用类型白名单**
（`gc.get_referents(channel)` 中 MUST NOT 出现 `dict` / `SchemaSpec` / 其它 `Channel` 实例
⇒ 结构上不可能遍历全体 key）；② **辅助判据 = 计数探针**：`len(gc.get_referents(channel))`
在 schema 有 1 个 key 与有 1000 个 key 时 MUST **相等** ⇒ 「单通道操作不随 key 数增长」
（spec FR-013 ②③ / SC-022 ①③ · 裁定 17 ③）。
⚠️ **MUST NOT** 用墙钟耗时做断言（CI 假红 · spec FR-013 ③）。
⚠️ 计数相等**不能替代**白名单（实测：持有整张状态表时计数在 N=1 与 N=1000 时**同为 6**）。

**Constraints**（**主要**来自 spec 的 MUST 条目；未逐条列出的 FR 见 `tasks.md` 的追溯表）：

| 约束 | spec 条目 |
|---|---|
| 只依赖**标准库**；MUST NOT import `langchain*` / `langgraph*` / `langsmith` / `pydantic` / `typing_extensions` | FR-015 · SC-005 |
| MUST NOT 读取**任何**环境变量；零出站；零文件 I/O；导入**无副作用** | FR-015 · SC-005 |
| 通道**只持** {key, 值类型, 当前值, 归约器引用}；MUST NOT 持节点 / 图 / 配置 / 时钟 / 句柄 / 锁；**子类 MUST NOT 引入新槽**（⇒ 实例 MUST 无 `__dict__`） | FR-013 ① · SC-009 |
| 通道 **MUST NOT** 持有其它通道 / 状态表的引用（⇒ 结构上不可能遍历全体 key） | FR-013 ②③ · SC-022 |
| 写入 **MUST 只**由调度层发起；**不承诺**线程安全；MUST NOT 引入同步原语 | FR-023 · SC-024 |
| 通道**浅引用**用户对象（不复制 / 不转换 / 不校验类型） | FR-024 · SC-025 |
| 构造期**当场失败**（内置 `TypeError` / `ValueError`）；MUST NOT 重做二元性校验 | FR-025 · SC-026 |
| 覆盖型 / 路由型：一步内多值 ⇒ **显式失败**；归约型：逐个归约 | FR-004 / FR-010 / FR-005 |
| 归约型：首次写入的 `current` 分「有值 ⇒ 归约 / 无值 ⇒ 直存」两分支 | FR-007 · 裁定 4 |
| 清空后的状态**一律**「无值」（清空 ≠ 回到初始状态） | FR-022 ③ · SC-023 |
| 「有值 / 无值」判定**完全可判定**；「值为 `None`」≠「无值」 | FR-011 · SC-004 |
| 错误类型落 **L2**；捕获走基类 `FreegraphError`；结构化字段逐字冻结；MUST NOT 携带用户值 | FR-017 · SC-018 |
| 名字面逐字冻结（4 操作 + 4 属性 + 4 类名 + 2 映射入口 + 2 错误名） | FR-002 / FR-012 · SC-019 |
| L2 MUST 只向下依赖 L1；MUST NOT import L3/L4/L5；**层注册表零改动** | FR-016 · SC-011 |
| 零新增公开 API（契约层 **18** 个 / 门面 **7** 个）；兼容矩阵**零新增行** | FR-018 · SC-012 |
| 新建源文件 MUST 带**署名头**且 docstring 为首个语句 | FR-019 · SC-011 |
| 人工验证记录（五段式 + 来源覆盖表）落 `harness/verification/B5F1/` | FR-020 · SC-013 |
| 独立验收脚本 `acceptance.py`（零依赖 · 一条命令跑完 · `--record` 五段式） | FR-026 · SC-027 |
| **覆盖率判据只管本 feature 新增/修改的代码**（`channel.py`/`mapping.py` 全文 + `errors.py`/`__init__.py` 新增部分）行/分支 == 100%；**整包**覆盖率**记录但不阻断**（B4F1 无基线） | FR-019 ② · SC-015 · 澄清轮 Q14 |
| **参数化组合测试**（归约器类型 × 通道类型 · 组合数 ≥ 12 · **不得** skip/xfail 掩盖） | FR-027 · SC-028 · 立项书 S5 ③ |

**Scale/Scope**: schema 的 **key 数**：典型 **2–20**（`target.py` = 2 个；用户 schema 常见 3–10 个）。
**实现 ≈ 520 行 / 测试 ≈ 540 行**（立项书 §5.2 的估算，作为 plan 的输入）。
本 feature **零新增公开 API** ⇒ 兼容矩阵**零新增行**。

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### 通过项（逐条）

| 宪法条款 | 门禁化落点 | 状态 |
|---|---|---|
| 原则 I（零 LangSmith 依赖 · 自身零出站 · 零环境变量） | FR-015 · 既有 **G24**（配置层扫描 `src/freegraph/**`）· **G26**（网络静态扫描）· **G27**（零出站动态） | ✅ |
| 原则 II（内核纯净 · 状态语义 MUST 与 LangGraph 等价） | FR-015（零依赖）· **G21 / G22**（依赖黑名单 + 隔离环境 `sys.modules`）· FR-021 + `contracts/upstream-parity.md`（**逐条 `路径:行号`** 承载 C2 / C3 的等价性） | ✅ |
| 原则 III（验收契约优先 · `target.py` 只读） | 本 feature **零改动** `target.py`；其 schema（`messages: Annotated[list[AnyMessage], operator.add]` · `llm_calls: int`）**必须能映射到通道** ⇒ SC-008 的映射正确率 | ✅ |
| 原则 IV（可诊断性） | N/A（本 feature **无运行期可观测面**；诊断靠 FR-017 的结构化错误字段） | ✅ 边界内 |
| 原则 V（人工验收是最终验收标准） | FR-020（`harness/verification/B5F1/manual-verification.md` · 五段式 + 来源覆盖表）· FR-026（独立验收脚本 `acceptance.py`） | ⚠️ **门禁 5 的「真实模型一轮」不适用** ⇒ 见**登记项 R-1** |
| 原则 VI（规格驱动 · tasks 可逐条勾选） | 本 plan + `tasks.md`（含 FR ↔ SC 追溯表） | ✅ |
| 原则 VII（职责边界 · 契约 C1–C27） | FR-003 / FR-005 = **C2 / C3** 的**执行侧**落地；FR-011 = **C4** 的**前置**（有值 / 无值判定）；C7 / C8 的**路由侧**消费属 **B8F1** | ⚠️ **门禁 3 的 C4 / C8 两条独立回归**不在本 feature ⇒ 见**登记项 R-1** |
| 原则 VIII（证据与术语纪律） | `research.md` 每条决策附**实测命令 + 真实输出**；上游引用标 `路径:行号` + 核实版本 `langgraph 1.2.11`（`contracts/upstream-parity.md`） | ✅ |
| 原则 IX（许可证与商标红线 · NON-NEGOTIABLE） | **零新增依赖**（FR-015）⇒ `THIRD_PARTY_NOTICES` 无需变更；**零品牌资产**（不复制上游代码，只重写语义） | ✅ |
| 原则 X（文档合规 + 源文件署名头） | FR-019（署名头 · 既有 **G30** 全仓扫描自动覆盖新文件）· 兼容矩阵**零新增行**（须在人工记录中显式记「无新增」） | ✅ |
| 运行时环境基线（Python 3.11 · typing 上限 3.11） | 本 feature 只用 ≤ 3.11 构件（Technical Context 已逐项列出）· 最低档 3.11 跑全量测试 | ✅ |
| 依赖白名单 / 黑名单（包层 · 配置层 · 网络层） | 零新增依赖 ⇒ **G21 / G23 / G24 / G26 / G27** 恒绿 | ✅ |
| 质量门禁 1 / 2 / 6 / 7 | ① 规格 + tasks 可勾选 ② 依赖零新增 ⑥ 证据（research + 对照表 + 来源覆盖表）⑦ 文档合规（署名头 + 兼容矩阵零新增） | ✅ |
| 质量门禁 3 / 4 / 5 的**内核运行时相关部分** | ⚠️ **物理不可达成** ⇒ **登记项 R-1**（偏离登记 + 发起者追认） | ⚠️ **见 R-1** |
| 发布门禁（发行产物纯度） | 本 feature **不接入**（B24F1）· 新增代码在 `src/freegraph/` 内 ⇒ **不污染**产物纯度 | ✅ 边界内 |

### ⚠️ 登记项 R-1（宪法「质量门禁 3 / 4 / 5」的偏离登记 · 需发起者追认）

**依据**：宪法 **v1.7.0**「质量门禁的分阶段落地与发起者追认」（**窄口径**通则 · 首次适用 = B3F1 ·
B4F1 沿用同一处置）。**本 feature 与 B4F1 的 R-1 同根因、同承接方** ⇒ **沿用既有承接条款**，
MUST NOT 新造承接机制。

| # | 被偏离的**具体门禁项** | 不可达成的根因 | 判据未被放宽的论证 | 承接方（feature ID + 里程碑） | 承接机制 |
|---|---|---|---|---|---|
| ① | **门禁 3** 的「**C4**（稀疏状态）+ **C8**（条件边 fresh 状态）两条**独立回归测试**」 | 二者都要求**状态读取层**与**调度循环**存在：C4 的读取属 **B5F2**、C8 的 fresh 读属 **B8F1**、super-step 循环属 **B7F1** ⇒ 本 feature（M1 第 6 个）**按里程碑不交付其前置能力** | 本 feature 交付的是 C2 / C3 的**执行侧**（通道语义）+ C4 的**前置**（有值 / 无值判定）；C4 / C8 的**判据一字未改** | **B5F2**（C4 · M1）· **B8F1**（C8 · M2） | **挂载点已存在**（B3F1 落）⇒ 本 feature **零改动** `tests/contracts/test_contract_regressions.py:28-29`（`GATE-MOUNT: C4/C8 · status=not-landed · owner=B5F2/B8F1`）⚠️ 本 feature **MUST NOT** 改成 `landed` ⇒ 只需在本 feature 的**人工验证记录**中**再次登记 + 追认**（承接方与里程碑**未变**） |
| ② | **门禁 4** 的「**fake 模型跑通验收基线的一轮**」 | 验收基线跑通需要**完整内核运行时**（编译 + 执行）⇒ 属 **B7F2 / B7F3** ⇒ B5F1 **无图可跑** | CI **不写**一条永久红的断言（违宪 PR-4）；本 feature 只落**挂载点**并在人工记录中标记「未落地」 | **B7F2 + B7F3**（M1 / M2） | **已就位**：B3F1 的裁定 22 已把「fake 轮」的承接条款写入 B7F2 / B7F3 的提示词初稿 |
| ③ | **门禁 5** + 原则 V 的「人工验证记录含**真实模型一轮**」 | 无图可跑 ⇒ 无从接真实模型 | **五段式记录 + 来源覆盖表照常落地**（FR-020）+ **独立验收脚本照常落地**（FR-026）；被延后的只是「真实模型一轮」这一**部分** | **B7F3 / B25F1**（M2 / M4） | **已就位**：B25F1（双跑验收）的提示词初稿承接 fake 轮 |

**红线（未被触碰）**：依赖红线（`langsmith` / `langchain*` / `langgraph*`）· 许可证红线 · 商标红线 ·
零出站红线 —— **全部在本 feature 照常执行**（FR-015 + G21 / G23 / G24 / G26 / G27）。

**⇒ 请发起者在合入前追认此登记项**（落点：`tasks.md` 的一条**阻断合入**的追认任务 ·
追认文字 MUST 落在 `harness/verification/B5F1/manual-verification.md`）。

### 门禁编号纪律

**本 feature MUST NOT 新增门禁编号** —— 既有 **G1–G30** 的编号连续性是 B3F1 data-model 的不变量
（「门禁总数 == 30 · 编号连续」）⇒ 新模块由**既有门禁自动覆盖**：

| 既有门禁 | 对本 feature 的覆盖 |
|---|---|
| **G25**（导入图单向 · ARCH-1） | 新增的 `src/freegraph/runtime/channel.py` / `mapping.py` = **L2**（层注册表已登记）⇒ 自动纳入扫描；L2 → L3/L4/L5 的边数 == 0 即 SC-011 |
| **G30**（全仓署名头） | 新建源文件的署名头覆盖率 == 100%（SC-011）⇒ **无需**扩 G5 / G20 的硬编码清单 |
| **G4 / G24 / G26 / G27** | 零环境变量 / 零出站（FR-015） |
| **G21 / G22 / G23** | 零新增依赖 ⇒ 依赖闭包 / 隔离环境 / 许可证断言恒绿 |
| **G7 / G15 / G19**（公开面） | 契约层 **18** 个 / 门面 **7** 个符号**一字不动** ⇒ `freegraph.runtime` 的 4 → 12 个导出**不计入**公开面（L2 内部 API · B4F1 裁定 6 ③） |

**⇒ 门禁编号总数仍为 30**（layer-registry.md 与 data-model 的不变量**零改动**）。

> **📌 登记（research DR-5）**：`layer-registry.md:98` 仍写着 `src/freegraph/runtime/`「**尚未存在**」——
> 该措辞已被 B4F1 的实现**过时**（目录已创建），但**层归属（L2）本身正确** ⇒
> 本 feature **MUST NOT** 改层注册表（**冻结面**）⇒ **只登记、不修改**；
> 该措辞的刷新归 **B3F1** 的后续维护。

### 设计后复核（Phase 1 后 · 模板要求「Re-check after Phase 1 design」）

| 复核项 | 结论 |
|---|---|
| 宪法条款 | **无新增违反** —— Phase 1 产出的 4 份工件（`research.md` / `data-model.md` / `contracts/`×2 / `quickstart.md`）**全部**落在 L2 与 `specs/` 内 ⇒ 依赖 / 许可证 / 商标 / 零出站四条红线**不受影响** |
| 门禁编号 | **仍为 30**（G1–G30）—— Phase 1 **未新增**任何门禁脚本或编号；新增模块由 **G25**（导入图）与 **G30**（署名头）自动覆盖 |
| 公开面 | **零变更** —— `contracts/channel-contract.md` 冻结的 4 操作 / 4 属性 / 4 类名 / 2 映射入口 / 2 错误名全部属 **L2 内部 API**；契约层 **18** 个 / 门面 **7** 个符号**一字不动**（已实测：`len(c.__all__) == 18` · `len(g.__all__) == 7`） |
| 登记项 **R-1** | **仍然成立**（无图可跑 ⇒ 门禁 3 / 4 / 5 的四部分仍物理不可达成）⇒ 承接方与里程碑**未变**（B5F2 / B8F1 / B7F2 / B7F3 / B25F1） |
| 新增的**独立**登记 | **DR-1**（`__eq__` / `repr` 未冻结）· **DR-2**（类型可读文本）· **DR-3**（`Overwrite` 不做）· **DR-4**（清空机制差异）· **DR-5**（层注册表措辞过时）⇒ 全部**只登记、不改判据**，承接方见 research §2 |
| 与上游的等价性 | `contracts/upstream-parity.md` 逐条给出 **12 条语义点 + 5 条调度层侧 + 4 条不做**的 `路径:行号`（核实环境 `langgraph 1.2.11`）⇒ 满足 spec FR-021 |
| 规模口径的可判定性 | research **D-12** 的探针已**实测**（`gc.get_referents` ⇒ N=1/100/1000 恒为 4）⇒ SC-022 有可自动判定的载体 |

---

## Project Structure

### Documentation (this feature)

```text
specs/b5f1-channels/
├── plan.md                          # This file (/speckit.plan command output)
├── research.md                      # Phase 0 output —— D-01…D-17 决策 + 实测证据 + DR-1…DR-6 遗留登记
├── data-model.md                    # Phase 1 output —— 通道实体模型 + 状态机 + 不变量
├── quickstart.md                    # Phase 1 output —— 可照抄的验证手册（闸口 V1–V9）
├── spec.md                          # 规格（四轮澄清 · **17 条裁定** + **15 条澄清问答 Q1–Q15** · FR-001~FR-027 · SC-001~SC-028）
├── checklists/
│   └── requirements.md              # 规格质量清单（16/16）
├── contracts/
│   ├── channel-contract.md          # 通道契约（操作面 / 三类语义 / 状态机 / 错误 / 不变量）—— **唯一权威**
│   └── upstream-parity.md           # 与上游 LangGraph 的逐条语义对照（每条带 `路径:行号` + 核实版本）
└── tasks.md                         # Phase 2 output（/speckit.tasks —— 本命令不生成）
```

### Source Code (repository root)

```text
src/freegraph/
├── __init__.py                      # 既有 · **零改动**（顶层包惰性 · G1 / L-1）
├── graph.py                         # 既有 · **零改动**（门面 7 符号面 · G15 / G19）
├── _stategraph.py                   # 既有 · **零改动**
├── _primitives.py                   # 既有 · **零改动**
├── py.typed                         # 既有 · **零改动**（PEP 561）
├── contracts/                       # L1 契约层 · **零改动**（18 符号面 · G7 / G8）
│   └── ...
└── runtime/                         # L2 执行内核层（层注册表**已登记** · **零改动**）
    ├── __init__.py                  # ★ 追加导出（4 → 12 个符号 · **L2 内部 API**，非公开门面）
    ├── errors.py                    # ★ 追加 EmptyChannelError / InvalidChannelUpdateError
    ├── schema.py                    # 既有（B4F1）· **零改动** —— ChannelSpec / SchemaSpec
    ├── reducer.py                   # 既有（B4F1）· **零改动**
    ├── channel.py                   # ★ Channel（抽象）+ LastValue + BinaryOperatorAggregate
    │                                #   + EphemeralValue + 空值推导 + _MISSING sentinel
    └── mapping.py                   # ★ build_channel / build_channels（消费 B4F1 的 ChannelSpec / SchemaSpec）

tests/
├── conftest.py                      # 既有 · **零改动**
├── contracts/                       # 既有（G1–G13）· **零改动**（含 C4/C8 挂载点 · MUST NOT 改 status）
├── facade/                          # 既有（G14–G20）· **零改动**
├── gates/                           # 既有（G21–G30）· **零改动**
└── runtime/                         # 本 feature 的测试（与既有 `tests/runtime/` **同目录**）
    ├── __init__.py                  # 既有（B4F1）· **零改动**
    ├── conftest.py                  # 既有（B4F1）· **零改动** —— **复用** `run_in_subprocess` 夹具
    ├── test_schema_parse.py         # 既有（B4F1）· **零改动**
    ├── test_future_annotations.py   # 既有（B4F1）· **零改动**
    ├── test_binary_criterion.py     # 既有（B4F1）· **零改动**
    ├── test_parse_contract.py       # 既有（B4F1）· **零改动**
    ├── test_typed_dict_variants.py  # 既有（B4F1）· **零改动**
    ├── test_channel_semantics.py    # ★ 三类通道的语义（覆盖 / 归约 / 清空 · 初始状态 · 返回值口径）
    ├── test_channel_errors.py       # ★ 错误契约（结构化字段 · 继承 · 捕获路径）
    ├── test_channel_mapping.py      # ★ 映射入口（build_channel / build_channels · 保序 · 归约器身份）
    ├── test_channel_purity.py       # ★ 纯净性（属性集 · 规模探针 · 浅引用 · 构造期校验 · import 副作用）
    └── test_channel_contract.py     # ★ 契约守卫（**解析** contracts/channel-contract.md 逐条比对 · FR-021）
                                     #   —— 独立文件：与「纯净性」文件的 import 副作用断言物理隔离

harness/verification/B5F1/
├── acceptance.py                    # ★ 独立验收脚本（FR-026 · 零依赖 · 一条命令跑完 A1–A3 + 全部 SC）
└── manual-verification.md           # ★ 人工验证记录（FR-020 · 五段式 + 来源覆盖表）
```

**Structure Decision**:

- **落 `src/freegraph/runtime/`** —— 层注册表**已登记**该路径为 **L2**（B4F1 起创建）⇒
  **层注册表零改动**（spec FR-016）；本 feature 是该目录的**第二个**实现 feature。
- **模块切分（`channel` / `mapping` / `errors` / `__init__`）**：
  ① `channel.py` 承载**通道核心**（抽象 + 三类实现 + 空值推导 + `_MISSING`）——
     它**不 import** B4F1 的 `schema.py` ⇒ 通道层可**独立测试**、与解析层**零耦合**；
  ② `mapping.py` 单独承载**schema → 通道**的派生（`build_channel` / `build_channels`）——
     它是**唯一** import B4F1 `ChannelSpec` / `SchemaSpec` 的地方 ⇒
     **B6F1（`StateGraph` 构建器）只需 import 这一个模块**，不必碰通道实现细节；
  ③ `errors.py` **追加**两个错误类型（与 B4F1 的 `InvalidSchemaError` 同文件 ⇒
     异常族集中、docstring 可统一维护）；**既有 `InvalidSchemaError` 一字不动**；
  ④ `__init__.py` 只做导出（12 个符号：`Channel` / `LastValue` / `BinaryOperatorAggregate` /
     `EphemeralValue` / `build_channel` / `build_channels` / `EmptyChannelError` /
     `InvalidChannelUpdateError` + B4F1 的 4 个）—— **L2 内部 API**，**不是**公开门面 ⇒
     门面 7 符号面**零改动**（G15 / G19）。
  ⚠️ `src/freegraph/runtime/__init__.py` **MUST NOT** 被 `src/freegraph/__init__.py` import
  ⇒ 顶层包惰性（G1 / L-1）**恒成立**。
- **测试落 `tests/runtime/`** —— 与既有的 B4F1 测试**同目录**（同属 L2 的测试）⇒
  **复用** `tests/runtime/conftest.py` 的 `run_in_subprocess` 夹具（session 级）⇒
  **既有 conftest 零改动**；`pyproject.toml` 的 `testpaths = ["tests"]` ⇒ **CI 零改动**即被收集。
  ⚠️ **五个新测试模块的落位理由**：
  ① `test_channel_semantics.py` —— 三类通道的**语义**（FR-002…FR-011 / FR-022）；
  ② `test_channel_errors.py` —— **错误契约**单独成文件（FR-017 / FR-025），
     避免「语义文件」与「错误文件」互相污染断言来源；
  ③ `test_channel_mapping.py` —— **映射入口**单独成文件（FR-012）—— 它依赖 B4F1 的解析产物；
  ④ `test_channel_purity.py` —— **纯净性 / 规模 / import 副作用**单独成文件（FR-013 / FR-015 / FR-023 / FR-024）；
  ⑤ `test_channel_contract.py` —— **契约守卫**单独成文件：**解析** `contracts/channel-contract.md`
     逐条比对冻结内容（FR-021 · SC-014）—— 与「纯净性」文件的 import 副作用断言**物理隔离**
     （避免同进程 `sys.modules` 互相污染）
     ⇒ 其中「导入后 `sys.modules` 增量」的断言**必须**在**子进程**里做
     （pytest 收集期已 import 大量模块 ⇒ 同进程不可用 —— 沿用 B4F1 的既有口径）。
- **契约的单一权威 = `contracts/channel-contract.md`**（机器可读 Markdown + `<!-- authority: yes -->` 标记）
  —— 沿用 **B3F1 的层注册表先例**（机器可读 Markdown + 权威标记 + 既有门禁 G25 直接解析它）。
  ⚠️ **与 B4F1 的差别**：`upstream-parity.md` 是**证据表**（逐条 `路径:行号`），
  **测试不解析它** —— 测试**直接断言行为** ⇒ 避免「表与断言同源 ⇒ 自证」
  （B4F1 的判定表相反：它是**判据**，故必须解析它）。
- **`EmptyChannelError` / `InvalidChannelUpdateError` 落 L2 而非契约层** —— 契约层 18 符号面是**冻结面**
  （G7 / G8 / 快照）⇒ 加导出符号要连带改公开面文档 / 门禁 / API 快照 / 兼容矩阵 ⇒ 代价与收益不成比例；
  用户侧 `except FreegraphError`（FR-017 ③）**完全够用**。
  ⚠️ 登记：`src/freegraph/contracts/errors.py` 的 docstring 称其为「内核异常族的**唯一定义处**」，
  但同一 docstring 也写明「后续**可新增子类**」⇒ 本 feature 在 L2 新增子类属该表述的允许范围；
  **本 feature 不改该文件**（契约层零改动）⇒ 登记为措辞口径的澄清，**不改判据**。

---

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| **宪法「质量门禁 3 / 4 / 5」的三部分在本 feature 物理不可达成**（C4 回归 · C8 回归 · fake 模型轮 · 真实模型轮） | 四者**共享同一根因**：它们都要求**状态读取层 / 调度循环 / 完整内核运行时**存在，而 B5F1 按立项书 §5.2 / §6.2 只交付**通道层**（读取 = B5F2 · fresh 读 = B8F1 · 调度 = B7F1 · 编译执行 = B7F2 / B7F3）⇒ **任何 spec 设计都无法在本 feature 满足这四条** ⇒ 依宪法 **v1.6.0** 的窄口径通则处置（偏离登记 + 发起者追认 + 具名承接方） | **替代方案 A：硬写进 CI**（让验收脚本在「无图可跑」时判通过而不登记）⇒ **静默稀释宪法** + 门禁语义被扭曲 ⇒ **不可行**。<br>**替代方案 B：写一条永久红的 CI** ⇒ 违反「feature 必须能独立通过门禁」· PR-4 ⇒ **不可行**。<br>**替代方案 C：改宪法正文** ⇒ 违反「**MUST NOT** 以本条删改宪法正文」⇒ **不可行**。<br>**替代方案 D：把 B5F1 扩成「通道 + 读取 + 运行时」** ⇒ 越过立项书的 feature 边界 ⇒ **不可行**。<br>**采用的处置**：**偏离登记（R-1）+ 发起者追认（`tasks.md` 的阻断合入任务）+ 承接条款已在目标 feature 的提示词初稿中既有**（B5F2 · B8F1 · B7F2 / B7F3 · B25F1）⇒ **红线判据一律不放宽**（依赖 / 许可证 / 商标 / 零出站四条红线在本 feature 照常执行）。 |
| **通道抽象用 `abc.ABC` 而非 `typing.Protocol`** | 「唯一实现点」需要**运行时**可判定的继承关系（抽象类不可实例化）⇒ 且 `clear()` 的**默认无操作**实现需要一个「基类提供默认、子类覆写」的机制 | **替代方案 A：`Protocol`** ⇒ 只在**类型检查期**生效；运行期 `Channel("k", int)` 仍可实例化 ⇒ 「抽象」名存实亡；且与 `Protocol` 并存会形成**第二个**「通道长什么样」的判定点。<br>**替代方案 B：鸭子类型（无抽象基类）** ⇒ 三个子类各自实现 `clear()` 的默认行为 ⇒ 同一语义**重复三遍** ⇒ 违背「收敛」；且「通道只持 4 项」无法用 `__slots__` 统一强制。<br>**采用的处置**：`abc.ABC` + `@abstractmethod` + 基类默认实现（research **D-01** · 实测：实例化抽象类 → `TypeError`）。 |
| **空值推导的剥离用**窄口径**（只剥 `Annotated` / `Required` / `NotRequired`），而非上游的**无差别剥 `__origin__`** | `value_type` MUST 与 B4F1 冻结的 `ChannelSpec.value_type` **同名同义** ⇒ 保留泛型别名（`list[AnyMessage]` 不退化为 `list`）才是「用户在 schema 里写的那个类型」 | **替代方案 A：照抄上游的无差别剥除** ⇒ `list[AnyMessage]` 被悄悄变成 `list` ⇒ 与 B4F1 的冻结字段**不等价**（下游 B5F2 读到的类型信息与 schema 不一致）。<br>**替代方案 B：完全不剥** ⇒ `Required[list]()` 抛 `TypeError` ⇒ 该类 schema 的通道永远「无值」⇒ 与上游**分叉**（research **D-05** 实测）。<br>**采用的处置**：窄口径 + 逐层剥离 ⇒ **空值结果与上游完全等价**（research D-05 的实测表逐条可比），**机制不同** ⇒ 登记为「机制差异 · 结果等价」（不进兼容矩阵）。 |
| **三类通道的清空走**显式 `clear()`**（一律 ⇒ 无值），而非上游的「`update(空序列)`」** | ① 通道 **MUST NOT** 感知 super-step 边界（spec FR-009）⇒ 「本步没有写入」这件事**只有调度层知道**；② FR-001 要求抽象含「状态清空」这一**独立**操作 ⇒ 与「写入」分开 | **替代方案 A：照抄上游的 `update(空序列)` 机制** ⇒ 「清空」语义被塞进「写入」操作里 ⇒ 抽象的三个操作**语义不纯**；且「空序列 ⇒ 无操作」与「空序列 ⇒ 清空」两种口径会在**其它两类通道**上打架（`LastValue.update([])` 该不该清空？）。<br>**替代方案 B：通道自己记步号，到点自清** ⇒ 通道要持有时钟 / 步计数器 ⇒ 违反 FR-009 / FR-013（「只持纯数据」）。<br>**采用的处置**：显式 `clear()`（基类默认无操作 ⇒ **三类通道全部覆写** · 裁定 17 ①）⇒ **可观察语义等价**（值不跨步残留），登记为**机制差异**（spec 裁定 6 · research DR-4）。 ⚠️ **本轮 analyze 轮的补充**：上游**没有** `clear()`，三类通道对 `update([])` 的反应**各不相同**（覆盖型 / 归约型 **no-op**、路由型清空 · research D-17 实测）⇒ **等价落点是「步末调用哪些通道」** ⇒ 步末**只**清路由型（**B7F1** · contract §7 `B-2` · upstream-parity P-12 / S-05 · research DR-6）。 |
| **`build_channels` 返回**可变** `dict`（与 B4F1 的不可变 `SchemaSpec.channels` 形态不同）** | 下游（**B5F2** 读取层 / **B7F1** 调度层）需要在这份映射之上**增补内部通道**（如路由通道）⇒ 不可变映射会逼调用方先拷贝 | **替代方案 A：返回 `MappingProxyType`**（与 B4F1 同款）⇒ 每次增补都要「拷贝成新 dict」⇒ 多一次心智负担，且**返回值语义**（可变的活集合 vs 冻结的解析产物）本就不同 ⇒ 形态不同是**有意的**。<br>**替代方案 B：另设一个可变入口** ⇒ 两个入口 ⇒ **第二个**「通道集合长什么样」的判定点 ⇒ 违背「收敛」。<br>**采用的处置**：返回**保序** `dict`（3.7+ 保序 · research **D-14**），并在 `data-model.md` 登记「与 B4F1 的形态差异及其理由」。 |

---

## I-1. Summary（增量 · 2026-12-06 · 通道面扩容 · v1.0 runtime 完整性）

> 本节 = **增量计划**（输入 = spec 增量节「2026-12-06 B5F1 通道面扩容（增量 · v1.0 runtime
> 完整性）」· Session 2026-12-06 · **增量 Q1–Q5 全部 = A** · FR-101…FR-111 / SC-101…SC-112）。
> 基线计划（2026-11-08 · 上方 Summary…Complexity Tracking）**整体保留为历史**；凡冲突处以
> 本节为准（基线更替 = spec 增量节「冻结面与既有口径的更替登记」+「勘正登记」）。

让通道面对齐上游 LangGraph 的完整通道面（COMPAT B5F1 行 :34 · §4.1 串行步 7 · v1 圆满清单
「runtime 第一目标 · 不允许留给 v2」）：新增 **7 个通道类 + `Overwrite` 哨兵 + binop 覆盖
处理 + 1 个新 L2 错误类型**；零依赖红线不破（FR-107）· 门面/契约层零改动（FR-110 ·
G7 = 27 / G15 = 10）· `target.py` 一字不改。

| 通道 | 语义 | 关键规则（上游锚点 · 2026-12-06 重核实 · `langgraph 1.2.11`） |
|---|---|---|
| `LastValueAfterFinish` | defer 载体 · 只在 finish 后可用 · 可用后即清除 | `last_value.py:81-151` · **无 guard**（取末值 · 怪癖）· `update` 复位 `finished`（:126） |
| `NamedBarrierValue` | 具名值全收才放行 | `named_barrier_value.py:13-81` · 全收 `get()` 返回 **`None`**（怪癖 · 放行是信号非值） |
| `NamedBarrierValueAfterFinish` | defer join 通道载体 | `named_barrier_value.py:84-167` · `finish`/`consume` 双槽 · 上游消费方 `graph/state.py:1563-1565` |
| `AnyValue` | 存末值（假定多值全等） | `any_value.py:15-71` · **空序列 ⇒ 清除**（怪癖 · :53-58） |
| `UntrackedValue` | 存末值 · 永不 checkpoint | `untracked_value.py:15-73` · `guard` 参数（缺省真 · :56-65）· `checkpoint()` 恒 `_MISSING`（:48-49） |
| `Topic` | 可配置 PubSub 主题 | `topic.py:23-94` · 非 accumulate ⇒ **调用开头先清**（怪癖 · :77-85）· 一层 list 摊平（:13-18） |
| `DeltaChannel` | **批式归约** `(state, [writes])` | `delta.py:25-204` · **Beta**（:29-37 · 治理登记）· Overwrite 分支（:159-172）· `snapshot_frequency` 校验（:77-79） |
| `Overwrite` | 哨兵 · **覆盖而非归约** | `binop.py:31-51,123-144` · `types.py:977-978` · 三形态识别 · **同批其后普通值跳过**（怪癖 · :142-143） |

**关键事实（本轮 plan 实证 · 决定增量的真实工作量）**：

1. **通道侧协议面已就绪（P2-a 现状）**：`Channel` ABC 已有 `copy()` / `checkpoint()` /
   `consume()` / `finish()` **缺省实现** + **`from_checkpoint()` 抽象方法**
   （`src/freegraph/runtime/channel.py:131-167` · 调度器 `superstep.py:628-646`
   `_run_channels` 已用其每轮新建实例 · 契约 I-20 已列 9 个可调用项）⇒ 新通道类 =
   **承 ABC + 覆写语义** · **ABC 零改动**（FR-106 的钩子落点 = 既有缺省钩子）；spec 的
   clarify 轮表述「checkpoint 方法本体归 B14F1」已按此**勘正 16 处**（spec「勘正登记」·
   宪法原则 VIII）。
2. **冻结断言面已定位（承接义务 ① 扫描清单 · 初值 4 处）**：
   ① `tests/runtime/_runtime_export_manifest.py`（`runtime.__all__` 的**集合**清单 · 23 符号
   · 扩容 MUST 同批）；② `tests/facade/test_invoke_full_state.py:213`（**硬编码**
   `len(runtime.__all__) == 23`）；③ `tests/runtime/test_channel_contract.py:153`（契约 §6
   不变量「**恰为 23 条**」⇒ 契约增 I-24+ 行 MUST 同批改该断言）；④
   `tests/runtime/test_channel_purity.py:94-109`（纯度白名单 · **已有 `EphemeralValue.guard`
   的加性扩展先例** ⇒ 新类按类注册表照此办理）。
3. **`BinaryOperatorAggregate.update` 需 additive 修改**（`Overwrite` 分支 · 上游
   `binop.py:132-143` 同款）⇒ `channel.py` 是本增量**唯一**要动的既有实现文件（其 100%
   覆盖率基线 MUST 保持 · SC-112）。
4. **上游屏障双类各自直承 `BaseChannel`**（非继承 · `named_barrier_value.py:13` 与
   `:84-85` 实测）⇒ freegraph 两类同样**直承 `Channel`**；B7F4 触发层屏障（`_trigger_groups`
   「组内全」:725）**零改动**（SC-103 · 并存 · 迁移候选归后续治理）。
5. **`DeltaChannel` 上游与 checkpoint 深度耦合**（`delta.py:8-19` import
   `langgraph.checkpoint.*` / `typing_extensions` · Beta warning `:29-37`）⇒ freegraph 只交付
   **通道侧**（批式归约 + Overwrite + 构造校验 + `checkpoint()` 恒 `_MISSING` + 最小
   `from_checkpoint()`）；快照回放 / `get_delta_channel_history` 集成归 **B14F1**（原则 XI
   「不抄依赖」· B2F1 已留协议 stub）。
6. **`typing_extensions.Self` 不可用**（G17 禁入）⇒ 新类 `copy()` / `from_checkpoint()` 的
   返回标注用**字符串前向引用**（`-> "LastValueAfterFinish"` 等 · 既有 `channel.py` 同款
   处置 · `typing.Self` 是 3.13+ 构件 MUST NOT 用）。

⇒ **增量的真实剩余工作**（全部登记给 tasks · `/speckit.tasks` 任务化）：

| # | 工作项 | spec 条目 | 性质 |
|---|---|---|---|
| W1 | 新模块 `src/freegraph/runtime/overwrite.py`：`Overwrite` dataclass（`slots=True` · **两字段** = `value: Any` + `type` 判别字段（缺省 `"__overwrite__"`）· 上游 `types.py:977-978,1016,1019` 形状）+ `OVERWRITE` 哨兵键（`sys.intern("__overwrite__")` · 上游 `_constants.py:95` 同款）+ `_get_overwrite` **三形态识别**（`binop.py:31-51` 逐字） | FR-105 ①② | 实现（L2） |
| W2 | `channel.py` 的 `BinaryOperatorAggregate.update` **additive** `Overwrite` 分支：覆盖而非归约（:139）· 同批第二个 ⇒ 显式失败（:132-138）· **同批其后普通值跳过**（怪癖 :142-143）· 首值直存/逐个归约既有分支**不变**（FR-105 ④） | FR-105 ③ · FR-108 ① | 实现（L2 · 冻结文件 additive） |
| W3 | 新模块 `defer_channels.py`：`LastValueAfterFinish` + `NamedBarrierValue` + `NamedBarrierValueAfterFinish`（通道侧协议面全套：`update` / `get` / `is_available` / `clear` / `consume` / `finish` / `checkpoint` / `from_checkpoint` · `copy` 继承 ABC） | FR-101 / FR-102 / FR-103 / FR-106 | 实现（L2） |
| W4 | 新模块 `optional_channels.py`：`AnyValue` + `UntrackedValue` + `Topic` + `DeltaChannel`（协议面同 W3 · DeltaChannel = 批式归约 + Overwrite 分支 + `checkpoint()` 恒 `_MISSING` + 最小 `from_checkpoint()`） | FR-104 | 实现（L2） |
| W5 | `errors.py` **additive**：`InvalidUpdateValueError`（`FreegraphError` + `ValueError` · 字段 `key` + `reason` · `reason` = 冻结短码集 · 消息 = 上游要点逐字）—— 覆盖**四触发点**：屏障非 `names` 值 / `UntrackedValue` guard / binop 同批双 `Overwrite` / delta 同批双 `Overwrite` | FR-102 ② · FR-104 · FR-105 ③ | 实现（L2） |
| W6 | `__init__.py` 导出扩容（**23 → 32**：+7 通道类 + `Overwrite` + `InvalidUpdateValueError`）+ docstring 更新（通道清单 + 计数口径按现行重读：门面 10 / 契约层 27 · 承接义务 ③） | FR-110 · SC-110 | 实现（L2） |
| W7 | 测试：单测（新通道逐类断言 · 含 **5 处怪癖**断言：AfterFinish 无 guard / 屏障 `get` 返 `None` / `AnyValue` 空序列清除 / Overwrite 后跳过 / Topic 调用即清）+ 零 import 门禁（FR-107 · AST + `sys.modules` · 复用 `run_in_subprocess` 夹具）+ 纯度白名单按类扩展（`EphemeralValue.guard` 先例）+ `binary-criterion.md` **批式归约新形态增行**（只增不改 · FR-108 ③）+ **差分** `tests/differential/test_b5f1_channels_parity.py`（场景固化表 · 判词三态 · 缺席即 skip · CI 钉 1.2.11） | SC-101…SC-109 | 测试 |
| W8 | **冻结断言扫描 + 回填**（承接义务 ① · 关键事实 2 的 4 处为**初值** · 实施时全仓复扫 · **拆分而不删** · MUST NOT 留永久红 CI）+ `harness/verification/B5F1/acceptance.py` **同批同步**（承接义务 ② · SC-112 · 新模块纳入覆盖率 100% 基线 · 既有 149 条断言处置登记）+ `manual-verification.md` 五段式更新 | SC-108 / SC-110 / SC-112 | 测试 + 验证 |
| W9 | 契约 + 文档**同批**：`channel-contract.md`（§8 新类契约面 + §6 不变量 I-24+ · B-6 行修订）+ `upstream-parity.md`（N-01…N-04 行修订 · P-13+ 新行 · 核实环境更新）+ `COMPAT.md`（B5F1 行 :34 · 步 7 :92 · 功能域 B 行 :247 **只销 `LastValueAfterFinish`** · B7F1/B28F1 行承接注记）+ `specs/b7f1-superstep-loop/` 与 `specs/b7f4-multisource-join/` 承接注记 + `harness/features/README.md` 登记（B28F1 / B29F1 / B27F1 / B8F2 / B14F1 立项时核对承接）+ `harness/proposals/立项书.md` **历史注记 ×2**（:476 §5.2 B5F1 行 / :341 §4.6 defer 行 ·「立项时点口径」· analyze 轮 C1 裁定 · 发起者批准） | 承接义务 ①②③ · 义务项 1/3/4/5/8/11 | 文档（与 W1–W8 **同一原子批**） |

## I-2. Technical Context（增量）

- **Language / 构件**：不变（Python ≥ 3.11 · typing 上限 3.11 · G9 静态断言范围不变）。
  新增用到的构件**全部 ≤ 3.11**：`dataclasses.dataclass(slots=True)`（3.10+ · 上游 `Overwrite`
  同款）· `sys.intern`（标准库）· `typing.Any` / `Callable` / `Sequence` / `set` /
  `Literal`（3.8+ · data-model §7.8 `Overwrite.type` 判别字段）· `copy` 模块
  （§7.7 `copy.copy` 浅拷贝 · DeltaChannel Overwrite 分支）。
  ⚠️ `typing.Self` **MUST NOT** 用（3.13+ 构件）· `typing_extensions` **MUST NOT** import
  （G17 第三档禁入）⇒ 返回标注用字符串前向引用（关键事实 6）。
- **依赖**：`dependencies = []` **不变**（宪法 v1.7.0 / v1.17.0 · FR-107 · SC-107）；新模块
  **只标准库** —— MUST NOT 照抄上游 `delta.py:8-19` 的 `langgraph.checkpoint.*` /
  `typing_extensions` import（快照集成面归 B14F1 ⇒ 依赖面不产生）；`THIRD_PARTY_NOTICES`
  无新增；**缺组件不 pip**（COMPAT 设计决定 4）。
- **测试依赖**：差分场景需 `langgraph` —— **仅 dev 环境**（`.venv` 实测 1.2.11）· CI 主组
  不装 ⇒ **缺席即 skip**（`tests/differential/conftest.py:5,27,32` 既有机制）· CI 的
  differential 组钉 `langgraph==1.2.11` **真实执行**（B2F2 增量已验证该机制）；skip ≠ pass
  ⇒ 记入人工验证记录「遗留问题」节（B4F1 D-18 同口径）。
- **覆盖率基线（SC-015 / SC-112）**：新模块（`overwrite.py` / `defer_channels.py` /
  `optional_channels.py`）纳入**行 + 分支 100%** 基线（取证口径同基线裁定 17 ⑤：`--branch`
  + `git diff -U0` 差分口径）；`channel.py` 全文 100% 基线**保持**（W2 新增行 MUST 被覆盖）；
  覆盖率工具**不进仓库依赖**（基线 D-13 沿用）。
- **导入预算**：新模块均零 I/O 纯定义（预期不破既有预算）；**复测义务**登记 W8（暖机
  best-of-3 · 记入人工验证记录第 3 节 · B2F2 W8 同口径）。
- **Scale/Scope 估算**（tasks 的规模输入）：实现 ≈ **700–900 行**（7 类 + `Overwrite` 模块 +
  错误类型 + binop 分支 + 导出）· 测试 ≈ **900–1200 行**（单测 + 差分固化表）—— 对照基线
  的 520/540 与 B2F2 增量的 189/656：本增量是**通道面全量扩容** · 量级居中偏上。

## I-3. Constitution Check（增量复核）

| 条款 | 增量影响 | 状态 |
|---|---|---|
| **原则 I**（零 LangSmith · 零出站 · 零环境变量） | 新通道 = 纯内存纯数据（无 I/O · 无环境变量 · 无出站）· FR-107 门禁（AST + `sys.modules` · 子进程夹具）· G24 / G26 / G27 恒绿 | ✅ |
| **原则 II**（内核纯净 · 状态语义 MUST 与 LangGraph 等价） | 零第三方 import；类名 / 语义 / **怪癖**逐字上游（5 处怪癖全部入断言 · 见 I-1 表）；差分对跑 = 可验证出口 | ✅ |
| **原则 III**（验收契约只读） | `target.py` 一字不改（增量零触碰 · 其 schema 映射路径不受影响 —— 新通道不由 schema 推导 · FR-108 ⑤） | ✅ |
| **原则 V**（人工验收是最终验收标准） | `manual-verification.md` 五段式 + 来源覆盖表同批更新（W8 · 承接义务 ② · 新增条目全部带本轮重核实锚点） | ✅ |
| **原则 VI**（规格驱动 · 判据级追溯 v1.11.0） | spec 增量节（FR-101…111 / SC-101…112 / 追溯表 / 勘正登记）→ 本增量计划（I-1…I-6）→ tasks（下一步 · 每条 SC 挂可判定它的任务） | ✅ |
| **原则 VII**（职责边界） | 通道面 = B5F1 owner（COMPAT :34）；**不越界**：defer 全局接线 → B7F1 · 静默门 / `finished` 位 / 去告警 → B28F1 · 持久化集成 → B14F1（FR-111 · v1 审计表 · SC-111 断言「顺手实现数 == 0」） | ✅ |
| **原则 VIII**（证据与术语纪律） | 上游锚点**本轮逐条实测重核实**（`langgraph 1.2.11` · `.venv` CPython 3.11 · Session 2026-12-06 · 落 spec 增量节）；**P2-a 现状实证** ⇒ spec 勘正 16 处（「勘正登记」）—— 发现即修正 · 不带病进 tasks | ✅ |
| **原则 IX**（许可证 / 商标红线） | 零新增依赖 ⇒ `THIRD_PARTY_NOTICES` 无变更；**不复制上游代码**（只重写语义 —— 5 处怪癖落为行为断言而非代码搬运） | ✅ |
| **原则 X**（文档合规） | 新源文件署名头（G30 全仓扫描自动覆盖 · 无需扩清单）；COMPAT 销账措辞**不越界**（只销 `LastValueAfterFinish` · `finish()` / `checkpoint_ns` owner = B7F1） | ✅ |
| **原则 XI**（上游优先 · 唯一权威） | ① **逐字**：7+1 类名 · 参数名（`names` / `seen` / `guard` / `accumulate` / `snapshot_frequency`）· 3 条错误消息要点；② **含怪癖**：5 处逐字（AfterFinish 无 guard · 屏障 `get` 返 `None` · `AnyValue` 空序列清除 · Overwrite 后跳过 · Topic 调用即清）；③ **不抄依赖**：`delta.py` 的 `langgraph.checkpoint.*` import 不抄；④ **版本重核实**：1.2.11 · 2026-12-06 档 · `DeltaChannel` **Beta** 治理登记（版本变化重新核实） | ✅ |
| **原则 XII**（最优设计优先） | P2-a 钩子已在 ⇒ **ABC 零改动**（不造第二套钩子面）；纯度白名单按 `EphemeralValue.guard` **先例加性扩展**（不破既有断言）；屏障通道类与 B7F4 触发层**并存不迁移**（迁移候选归 v1 期治理机制 · 原则 XI/XII + COMPAT 维护规则） | ✅ |
| **v1.7.0 / v1.17.0**（零依赖发行元数据） | `dependencies = []` 不变 · 无新 extra · `[otlp]` 唯一具名例外不受扰 | ✅ |
| **冻结面** | 门面 **10** / 契约层 **27** 零改动（G7 / G15）· COMPAT 机读段**零新增行**（判据 = 契约层 ∪ 门面层）· 既有四操作 + 三类通道逐字不变（SC-106 / SC-108）· `ChannelSpec` / `SchemaSpec` 只增不删（本增量**零 schema 侧改动**）· `binary-criterion.md` §2 / §3 只增不改（DeltaChannel 批式归约 = **增行**）· **门禁编号仍为 30**（不新增 G 编号 · 新断言落 `tests/` · B4F1 / B2F2 同口径） | ✅ |
| **基线登记项 R-1**（门禁 3 / 4 / 5 偏离） | **仍然成立 · 无变化** —— 增量依旧「无图可跑」（通道级验收 · FR-111 / SC-111）⇒ C4 / C8 回归 · fake 轮 · 真实模型轮的承接方与里程碑**未变**（B5F2 / B8F1 / B7F2 / B7F3 / B25F1）⇒ **无新增偏离项** | ✅（沿用） |

**⇒ 无新增违宪项；Complexity Tracking 零新增行**（增量没有「物理不可达成」项 —— 通道级
验收完全可达成；defer 接线**被边界禁止**（FR-111）而非被门禁缺口延后 ⇒ 不构成 Complexity 条目）。

## I-4. Structure Decision（增量）

- **模块划分（闭合 plan 决策点 ④）**：**3 个新模块**（既有 `channel.py` 只动 W2 的
  `update` 分支 · 类面零触碰）：

  | 模块 | 内容 | 理由 |
  |---|---|---|
  | `src/freegraph/runtime/overwrite.py` | `Overwrite` + `OVERWRITE` 哨兵键 + `_get_overwrite` | **解循环依赖的唯一落位**：`channel.py`（binop 分支 · W2）与 `optional_channels.py`（DeltaChannel 分支）**都**要用识别函数 ⇒ 内聚独立小模块（上游把哨兵放 `types.py` · 识别函数放 `binop.py` —— freegraph 合一模块 · 单一职责） |
  | `src/freegraph/runtime/defer_channels.py` | `LastValueAfterFinish` + `NamedBarrierValue` + `NamedBarrierValueAfterFinish` | **按消费方族内聚**：defer / join 族（B7F1 接线 · B28F1 兑现消费）· 三类语义不可分（join 载体 + defer 变体 + 上游同款双类结构） |
  | `src/freegraph/runtime/optional_channels.py` | `AnyValue` + `UntrackedValue` + `Topic` + `DeltaChannel` | 可选四族（B29F1 / B27F1 / B8F2 按需消费）· DeltaChannel 的 Beta 治理登记落点 |

  **被否替代**：A 单模块 `channels_ext.py`（700+ 行混装 · 消费方族内聚弱）· B 每类一文件
  镜像上游（9 文件粒度过细 · freegraph 是扁平 `runtime/` 布局非 `channels/` 子包）· C 塞进
  `channel.py`（冻结文件膨胀至 1500+ 行 · 覆盖率基线与评审成本）⇒ 全否。
- **通道类设计（freegraph 冻结族口径）**：私有槽 + 只读 `property`（**先例** =
  `EphemeralValue.guard` · `channel.py:518-533`）⇒ 新类槽位例：AfterFinish 族 `_finished` ·
  屏障族 `_names` / `_seen` · Topic 族 `_values` / `_accumulate` · DeltaChannel 族
  `_reducer` / `_snapshot_frequency`；公开属性集合 = 基线 7 项（`key` / `value_type` /
  `value` / `reducer` / `typ` / `ValueType` / `UpdateType`）+ **按类加性项** ⇒ 纯度白名单
  **按类注册表**（data-model §7 冻结 · W7 照 `test_channel_purity.py:94-109` 先例扩展 ·
  既有三类断言不变）。构造签名 = **`key` 在前**（增量 Q2 附带定论 · 上游 `(typ, ...)` 参数序
  不照抄 —— L2 内部形状 · 基线 `Channel(key, value_type)` 先例）。
- **钩子（闭合 plan 决策点 ②）**：**ABC 零改动** —— `consume()` / `finish()` 缺省 no-op 已在
  （P2-a · `channel.py:161-167` · 上游 `base.py:101-120` 同款）⇒ 新类**覆写**（FR-106 ①）；
  第三方自定义通道不受影响（SC-106 断言「既有断言修改数 == 0」）。
- **`clear()` / `consume()` 组合（闭合 plan 决策点 ③）**：新类**两者都实现、语义分立不混用**
  —— `clear()` = 基线语义（**无条件** ⇒ 无值 · 裁定 17 ① 同族一致：AfterFinish 清双槽 /
  屏障族清 `seen` / Topic 族清 `values` / 存值族置 `_MISSING`）+ `consume()` / `finish()` =
  上游**条件式**语义逐字（`consume` 要求「已可用 / 已 finished」前提）⇒ MUST NOT 互相别名
  （契约 §8 新节冻结两者语义表）。
- **错误类型（闭合 plan 决策点 ①）**：新增 **`InvalidUpdateValueError`**（`FreegraphError` +
  `ValueError` · 字段 `key` + `reason` · `reason` = 冻结短码集
  `{not_in_names, guard_multi_value, double_overwrite}` · 消息 = 上游要点逐字（**可**含值名 ·
  结构化字段 MUST NOT 携带用户值 · FR-017 ⑥ / E-3 同纪律）。**理由**：① 上游**单一**
  `InvalidUpdateError` 覆盖全部四触发点 ⇒ freegraph 以单一类型对位（非四个）；② 复用
  `InvalidChannelUpdateError` **被禁**（FR-025 ③「语义只覆盖写入冲突 · 明确禁止复用」+
  冻结字段 `received_count` / `expected_count` 不匹配）；③ 内置 `ValueError` 被否（内核错误族
  纪律：用户 `except FreegraphError` 须统一捕获 · 上游亦内核族）；④ `InvalidSchemaError(key,
  reason)` 字段形态先例（`errors.py:109`）。**基线 SC-026 ④「新增 L2 错误类型 == 2」是基线
  范围计数** ⇒ 增量 +1 = 3（承接义务 ① 扫描含该计数断言 · W8）。
- **`Overwrite` 落位（闭合 plan 决策点 ⑤）**：`overwrite.py`（L2 · `freegraph.runtime` 导出）
  —— 与上游 `langgraph.types` **公开落位**的 DIFF 登记（语义逐字 · 落位收窄 · FR-105 ①；
  若 freechain 将来需公开面 ⇒ 另行追认 · v1 owner = 该追认动作）。
- **契约落盘时机（B2F2 I-4 同纪律）**：`channel-contract.md` 被
  `test_channel_contract.py` **解析**（:153「不变量恰为 23 条」冻结断言）⇒ 契约增量（§8 新类
  契约面 + §6 I-24+ + B-6 行修订）与 W7 / W8 测试回填 + 代码 MUST **同一原子批**落地
  （拆批即红）⇒ 本轮以 **data-model §7 + research D-18…D-25 冻结终态内容**（实施轮机械套用 ·
  spec 义务项 8 提前 fulfilled · 实现轮只核对一致性）。`upstream-parity.md` 是证据表（测试
  不解析）但同批修订以保持证据链一致（N-03 行的 P2-a 过时一并勘正）。
- **差分落位**：`tests/differential/test_b5f1_channels_parity.py`（既有目录 + conftest
  缺席即 skip 机制复用 · B2F2 `test_b2f2_messages_parity.py` 同构）；判定表 = **固化快照**
  （判词三态 SAME / DIFF / STRICTER · 每场景带上游 `路径:行号`）。
- **导出扩容（FR-110）**：`runtime.__all__` **23 → 32**（+7 通道类 + `Overwrite` +
  `InvalidUpdateValueError` · 集合清单 `_runtime_export_manifest.py` 与**硬编码计数**
  `test_invoke_full_state.py:213` MUST 同批更新 · W8 · **拆分而不删**）。

## I-5. 遗留 → 闭合登记（本轮 plan 闭合的延迟决策）

| 原延迟项（来源） | 处置 |
|---|---|
| ① 屏障「非 `names` 值」错误类型（spec FR-102 ②「plan 决策」） | **闭合 = 新增 L2 类型 `InvalidUpdateValueError`**（`FreegraphError` + `ValueError` · `key` + `reason` 短码集 · 消息上游逐字 · 覆盖屏障 / untracked-guard / Overwrite×2 四触发点）· 论证见 I-4 · **请发起者 plan review 追认命名**（非阻断 · 不追认则按其意见调整并同步 spec / 契约） |
| ② `finish` / `consume` 钩子落点（spec FR-106 ②「plan 定」） | **闭合 = ABC 零改动** —— P2-a 已有缺省钩子（`channel.py:161-167`）⇒ 新类覆写（SC-106 证「既有零改动」） |
| ③ `clear()` / `consume()` 方法面组合（spec FR-106 ③「plan 定」） | **闭合 = 两者都实现 · 语义分立**（`clear` = 无条件 ⇒ 无值 · 裁定 17 ① 同族；`consume` / `finish` = 上游条件式逐字 · MUST NOT 别名） |
| ④ 新模块文件划分（spec 义务项 6「plan 定」） | **闭合 = 3 新模块**（`overwrite.py` / `defer_channels.py` / `optional_channels.py` · 解循环依赖 + 消费方族内聚 · 被否替代见 I-4） |
| ⑤ `Overwrite` dataclass 落位（spec FR-105 ①「L2 内」） | **闭合 = `overwrite.py`**（L2 专责小模块 · 上游公开 `types` 落位的 DIFF 登记） |
| DeltaChannel 批式归约器的判定表形态（spec FR-108 ③「增行义务」） | **闭合 = 只增不改** —— `binary-criterion.md` 增「批式归约 `(state, [writes])`」行族（§2 增补 · 既有 16 类行号 / 测试断言不变 · W7 落） |
| **spec 勘正**（P2-a 现状 vs「checkpoint 方法本体归 B14F1」的 clarify 轮表述） | **闭合 = spec 已勘正 16 处**（spec「勘正登记」· 2026-12-06 plan 轮 · 含第 16 处 `Overwrite` 两字段形状）—— 通道侧协议方法 = **本增量交付**（`from_checkpoint` 是抽象方法 · 不实现无法实例化）；**持久化集成** = B14F1 |
| `upstream-parity.md` N-03 行过时（P2-a 已实现却仍写「不做」） | **闭合 = W9 同批勘正**（通道侧已在 · 新类本增量交付 · 持久化集成归 B14F1） |
| `EphemeralValue.guard` 与契约 I-1「恰为 7 项」的措辞张力（plan 轮发现的**既有**口径问题） | **维持延迟 · 不重开** —— `test_channel_purity.py:94-109` 已按**按类加性例外**处理（`guard` 入期望集）⇒ 新类按类注册表沿用同一先例（data-model §7）；基线口径**不在本增量重开裁定** |

## I-6. 下一步

1. **`/speckit.tasks`**：把 W1–W9 任务化（**SC 判据级覆盖** · 宪法原则 VI v1.11.0：
   SC-101…SC-112 每条挂可判定它的测试 / 验证任务；W8 冻结断言扫描 = **阻断合入**任务；
   W9 文档原子批 = **阻断合入**任务；追认文字落点登记为显式任务）；
2. **实施轮次序**：W1 → W5 → W2 → W3 → W4 → W6 → W7 → W8 → W9 ——
   **W1 + W2 + W5 + W6 + W7 + W8 + W9 同一原子批**（导出面 / 清单 / 契约 / COMPAT /
   acceptance.py 同步落地 · 拆批即红 —— B2F2 I-4 同纪律）；W3 / W4 可先行独立开发
   （不触碰冻结断言面）；
3. **人工验证记录**（`harness/verification/B5F1/`）：覆盖率取证（新模块 100% · `--branch` +
   差分口径）· 差分实跑记录（dev 环境 · skip ≠ pass 入「遗留问题」）· 导入预算复测 ·
   **追认文字**（I-5 ① 错误类型命名 + ⑤ `Overwrite` 落位 DIFF —— 发起者 plan review 时
   追认或改判）；
4. **COMPAT 销账**（W9）：只销功能域 B 行的 `LastValueAfterFinish`（并逐类列明 7 类交付）·
   **MUST NOT** 越界写 `finish()` / `checkpoint_ns`（owner = B7F1）· B7F1 / B28F1 行承接注记；
5. **下游登记**（W9）：B7F1 / B7F4 承接注记（spec 文件）+ B28F1 / B29F1 / B27F1 / B8F2 /
   B14F1「立项时核对承接」（`harness/features/README.md` 状态注记同批）。

### I-7. 行数实测回填（2026-12-06 实现轮 · 只登记 · 不改立项书）

| 类别 | 实测 | 落点 |
|---|---|---|
| **实现** | 新 3 模块 **917 行**（`overwrite.py` 99 · `defer_channels.py` 376 · `optional_channels.py` 442 · docstring/注释占多数）+ 既有 3 文件 additive **≈172 行**（`channel.py` +48 · `errors.py` +77 · `__init__.py` +47） | `src/freegraph/runtime/` |
| **测试** | 新 4 文件 **1,641 行**（`test_defer_channels` 441 · `test_optional_channels` 432 · `test_overwrite_semantics` 195 · `test_b5f1_channels_parity` 573）+ 扩展 3 文件 **≈288 行**（purity +217 · 契约守卫 +49 · 导出清单 +22） | `tests/` |
| **文档 / 契约** | — | 契约 §8 + I-24…I-32 · parity P-13…P-20 + N 行勘正 · binary-criterion §8 判定表 D · COMPAT 5 处 · 立项书历史注记 2 处 · B7F1/B7F4 承接注记 · acceptance.py 增量段 · features/README 登记 |
| **既有冻结断言回填** | **15 处 · 11 文件**（清单见 `manual-verification.md` §8.5 · **拆分而不删** · 承接义务 ①） | `tests/` + `harness/verification/` |

**实现:测试比值** ≈ **1,089 : 1,929 ≈ 1 : 1.8**（门禁密度型 · B2F2 增量同口径 ·
无新增门禁编号 · 新断言落 `tests/` 与验收脚本）。
