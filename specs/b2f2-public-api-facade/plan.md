> **2026-11-20 后续修订（C25 正式作废）**：`add_node` 不再接受 `alias`；本计划中 alias 文字保留为历史。

# Implementation Plan: 公开 API 门面 `freegraph/graph.py`（7 符号导出面）+ API 签名快照冻结

**Branch**: `b2f2-public-api-facade` | **Date**: 2026-11-07 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/b2f2-public-api-facade/spec.md`

**feature ID**: `B2F2`（M0 地基 · 31 个 feature 中的第 3 个 · 前置 **B1F1** / **B2F1**）

> **📌 2026-12-04 现行口径**：门面 **8**（B8F2 `get_stream_writer`）· L1 **23**（B1F1 `TimeoutPolicy`）；
> 本计划历史「7 个 / 18 个」口径按 **8 / 23** 重读；`Send` 为可变 + 可哈希 + 三字段。
> **📌 2026-12-06 增量现行口径（`MessagesState` / `add_messages` 导出）**：门面 **8 → 10** ·
> L1 **23 → 27**（增量决策 D-24…D-32 · 详见文末增量节 I-1…I-6 与 [research.md](./research.md) §8；
> spec 落点 = 增量节 FR-201…FR-210 / SC-201…SC-208）。

---

## Summary

交付 freegraph 的**唯一公开 API 门面** `freegraph/graph.py`，并用**签名快照测试**把它的对外形状钉死：

- **导出面恰 7 个符号**：`StateGraph` / `START` / `END` / `Command` / `Send` / `interrupt` / `RunConfig`
  —— 两处口径同时成立（`__all__` 集合相等 **且** 模块内公开名集合相等）；
- **门面的实现体全部下沉**：`StateGraph` / `Send` / `interrupt` 三个**外壳**住在门面之外的
  私有模块（`_stategraph.py` / `_primitives.py`），门面文件内**零类体 / 零函数体**
  （ARCH-4 · 裁定 3）；
- **API 签名快照**：把 7 个符号的**完整调用签名**（参数名 / 缺省值 / 关键字-only 标记 /
  参数与返回注解）+ 常量字面值 + 公开属性序列化为**稳定可复现**的纯文本并入库比对；
  任何漂移在**测试**里**显式可见**（diff 呈现、须人工确认；**CI 流水线的挂载归 B3F1**）；
- **顶层包惰性**：`import freegraph` **不连带加载**门面与契约层（D1 决议附加约束 · ARCH-2）——
  用**子进程 `sys.modules` 快照**判定。

本 feature **零行为**：四个构建 / 编译方法与 `interrupt` 一律抛内置 `NotImplementedError`
（消息点名归属 feature），`StateGraph(schema)` **可构造但未接线**。
验收基准脚本 `harness/demo/target.py:122` 的那行 import 从本 feature 起**必须能成功执行**——
但**脚本本身仍跑不通**（它需要 6 个 feature 齐备），本 feature **MUST NOT** 宣称脚本可跑通。

技术上，全部实现由四个标准库机制承载：`dataclasses` 的**冻结数据类**（`Send`）·
`inspect.signature` 的签名渲染 + **自定义注解规范化**（快照生成）· `ast` 的架构断言 ·
`subprocess` 的模块加载面断言。**基础安装零第三方运行时依赖**（`dependencies = []`，
沿用 B1F1 / B2F1 与宪法 v1.2.0 的结论）。

**冻结面（后续 28 个 feature 引用、不可轻改）**——门面导出面的**清单**与**签名**分属两份契约：

| 冻结项 | 内容 | 权威 |
|---|---|---|
| **导出面清单** | **恰 7 个**符号（5 个门面自有 + 2 个契约层转出） | [`contracts/facade-api.md`](./contracts/facade-api.md) §0（**手写**） |
| **完整签名** | 7 个符号的调用签名 / 字段 / 常量值 / 公开属性 | `contracts/public-api-snapshot.txt`（**机器生成**） |
| **快照格式** | 条目语法 · 排序 · 注解规范化 6 条 · UTF-8/LF | [`contracts/snapshot-format.md`](./contracts/snapshot-format.md) |
| **门禁 G14–G20** | 零实现体 / 导出面两处相等 / 快照比对 / 依赖卫生 / 模块加载面 / 兼容矩阵覆盖 / **署名头（门面侧）** | [`contracts/architecture-gates.md`](./contracts/architecture-gates.md) |

> **为何清单与签名分离**：若门禁的「期望的 7 个符号」从**生成的**快照解析，判定就成了
> 「代码 → 快照 → 快照 vs 代码」的**循环论证**（research D-07）。

---

## Technical Context

**Language/Version**: Python ≥ 3.11（`pyproject.toml` 的 `requires-python = ">=3.11"`；
本机开发环境实测 CPython **3.12.3**，隔离验收另在 CPython 3.11.x 上实测——沿用 B1F1 / B2F1 的双档口径）。
**typing 构件上限 = 3.11**（宪法「运行时环境基线」）：MUST NOT 使用 `TypeAliasType`(3.12) /
`override`(3.12) / `ReadOnly`(3.13) / `TypeIs`(3.13) 或 PEP 695 `type` 语句——由门禁 **G9** 静态断言把关。
本 feature 用到的 typing 构件**全部 ≤ 3.11**，**无需** `typing_extensions` 兜底：
① **门面自有代码**（`graph.py` / `_stategraph.py` / `_primitives.py`）实际用到的 =
`Self`（3.11+ · `StateGraph` 四个方法的返回注解）· `Any` · `Callable`；
② **快照需渲染的**（契约层转出类的注解）另含 `Literal` / `ClassVar` / `Mapping` /
`Sequence`（3.8+）· `dataclass`（3.7+）——它们**不出现在门面自有代码里**，
只作为快照的**渲染对象**。

**Primary Dependencies**: **无**（基础安装零第三方运行时依赖，`dependencies = []` 沿用现状，
本 feature **不改** `pyproject.toml` 的依赖声明）。
开发期工具（**不进发行包**）：`pytest`（实测 7.4.4 / 9.2.0）+ `mypy`（静态类型检查，**可选**——
本机未安装时相关用例 `skip`，口径与 B2F1 一致）。

**快照更新入口的形态（裁定 · research D-09 · spec FR-011 ①）**：**`pytest --update-api-snapshot`**
—— 一个 pytest 命令行开关（`pytest_addoption` + `action="store_true"`），**默认关闭**；
常规执行 pytest **MUST NOT** 改动快照文件；更新后的快照 MUST 经**人工 review diff** 后方可提交。
落点：`tasks.md` T004（注册开关）· T024 / T031（生成与入库）· `contracts/snapshot-format.md` §4 / §6。

**Storage**: N/A —— 本 feature 无持久化。快照文件是**仓库内的纯文本**（入库比对），
不是运行时产物。

**Testing**: pytest（开发期实测 7.4.4）+ 标准库 `ast` / `subprocess` / `inspect` / `dataclasses` /
`difflib`（快照 diff）。
**需要子进程的断言**（顶层包惰性 · 门面的模块加载面）**必须在子进程中执行**——测试进程自身已导入
pytest，同进程 `sys.modules` 不可作依据（沿用 B1F1 的判定口径）。

**Target Platform**: 任意 CPython 3.11+ 平台（Linux / macOS / Windows）。本 feature 无平台特定代码、
无 C 扩展、无文件 IO 契约、无网络。

**Project Type**: library（Python 库；发行名 = 导入名 = `freegraph`，门面与契约层均为
**主发行包内的子模块**，不拆独立发行包 —— D1 已拍板）。

**Performance Goals**（= **FR-019 / SC-018**）：隔离 venv 中 `import freegraph.graph` 的
**墙钟 < 120 ms**；**计时口径（唯一）**——以 `time.perf_counter()` 在 import 语句**前后**取差、
**不含解释器自身启动**、**暖机后 best-of-3**、**基准 CPython 3.11.x**（立项书 §3.5 的 CI 最低档 ·
实测命令见 `tasks.md` T040）——基线实测（2026-11-07 · CPython 3.12.3 · 暖机 best-of-3）：
`import freegraph.contracts` = **50–63 ms**；新增三个零 I/O 模块后仍须在预算内。
门面**只有形状、没有执行路径**——本 feature **无**吞吐 / 延迟指标。

**Constraints**:
- **零**第三方运行时依赖（基础安装闭包 MUST 为空集）；**不得**引入 pydantic 等可选依赖
- **typing 构件上限 = 3.11**（见上）
- **门面零实现体**（AST 判据 · FR-006）——门面的具体实现体 MUST 位于下层模块（裁定 3）
- **顶层包惰性**：`freegraph/__init__.py` MUST **NOT** 导入门面（D1 决议附加约束 · FR-013）
- 门面**零**环境变量读取、**零**出站 / 文件 I/O、**零** `langchain*` / `langgraph*` / `langsmith` import
  （FR-014 · 门禁 G17）
- 门面**不得**横向依赖 L4（持久化）/ L5（可观测）（ARCH-2 · 门禁 G18）
- **契约层的 18 符号面 MUST NOT 改变**（`Send` / `interrupt` **不进**契约层 · 裁定 2 · SC-015）
- **快照不得**含内存地址 / 时间戳 / 哈希序 / 版本号（可复现 · FR-010 ②）
- 每个新源文件携带署名头（FR-017 / 宪法原则 X）
- 发行产物须带 `py.typed`（沿用现状，顶层一个即覆盖全部子包）

**Scale/Scope**（**估算值 · 实现后回填**）：立项书 §5.2 的 B2F2 估「**560 行**（实现 260 / 测试 300）· 3 人日」。
本 feature 的**实现**预估与该估算同量级（三个新模块 ≈ 200–260 行：门面 ≈ 60 · 外壳 ≈ 120 · 文档字符串占多数）；
**测试**预估**显著超出**（300 行）：**7 条**新增门禁（G14–G20 · 各带**自检**）+ **18** 条成功标准的逐条断言 +
快照生成 / 比对 / 可复现 / 更新入口 / 自检五组用例。
> **行数口径（避免与立项书 §5.2 打架）**：立项书的「560 行」= 实现 260 + 测试 300（**不含文档行数**）；
> 本 feature 的**文档产出另计**（spec + plan + tasks + research + data-model + quickstart +
> 三份契约）。**登记（不改立项书）**：后续 feature 的估算宜按「实现 1 : 测试 1.5~2」取值——
> B2F1 的实测比值是 **3.8 : 1**（契约冻结面天然门禁密度最高），本 feature 预计落在 **2 : 1** 上下。
> 公开符号面 **7 个**（门面自有 5 + 契约层转出 2）；**新增门禁 7 条**（G14–G20）。
>
> **✅ 实现后的行数实测（2026-11-07 回填 · 登记，不改立项书）**：
>
> | 类别 | 立项书估算 | **实测** | 落点 |
> |---|---|---|---|
> | **实现** | 260 | **193 行** | `src/freegraph/graph.py` 45 · `_stategraph.py` 89 · `_primitives.py` 59（文档字符串占多数） |
> | **测试** | 300 | **2 195 行** | `tests/facade/` 7 个文件：`conftest.py` 105 · `_gatesupport.py` 525 · `_snapshot_tools.py` 380 · `test_facade.py` 349 · `test_api_snapshot.py` 309 · `test_facade_gates.py` 511 · `__init__.py` 16 |
> | **文档** | 不计入 | **3 749 行** | `specs/b2f2-public-api-facade/**`（spec / plan / tasks / research / data-model / quickstart / 3 份契约 / 清单）+ `harness/verification/B2F2/manual-verification.md` + 验收脚本 `acceptance.py` 661 行（**另计**，属 harness 产物） |
>
> **实测比值 = 实现 1 : 测试 11.4 : 1** —— **远高于**本 plan 的「2 : 1」预估，也高于
> B2F1 的 3.8 : 1。**偏差归因**（登记，供后续 feature 的估算取用）：
> ① **7 条新增门禁各带自检**（8 条自检）+ **18 条成功标准**逐条落断言；
> ② 门禁**辅助模块**（`_gatesupport.py` 525 + `_snapshot_tools.py` 380 = **905 行**）
> 占测试行数的 41% —— 这部分是**可复用的判定基建**，不是「一次性断言」；
> ③ **快照渲染器**须逐条实现注解规范化 6 条 + dataclass 取数 4 条（D-21）+
>   文本层规则 8 条 ⇒ 本身即是一个带冻结契约的子模块。
> ⇒ **登记（不改立项书）**：门禁密度型 feature 的估算宜按「**实现 1 : 测试 8~12 : 1**」取值，
> 并把**门禁辅助模块**单列（它们是**跨 feature 可复用**的资产）。

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 宪法条款 | 要求 | 本 feature 的满足方式 | 判定 |
|---|---|---|---|
| **原则 I** 零 LangSmith 依赖 | 依赖树无 `langsmith` / `langchain*` / `langgraph*`；不读 `LANGSMITH_*` / `LANGCHAIN_*`；不向 `*.langchain.com` / `mermaid.ink` 出站 | FR-014 ①②③（零第三方 import、零环境变量、零出站 / 零 I/O）；门禁 **G17**（**两档** · research D-22）静态扫描门面的三个模块；**零新增第三方依赖** ⇒ `THIRD_PARTY_NOTICES` 无需新增登记（FR-017） | ✅ 通过 |
| **原则 II** 内核纯净 | 核心层不 import langchain；状态 schema 用标准 `TypedDict`，**不得自带并行状态类型体系** | FR-014 ① + 门禁 G17；`schema` 注解用 `Any` 且**明确不新造**状态类型体系（C1 的类型体系归 **B4F1** 收紧）——**不引入**并行体系 | ✅ 通过（**C4 / C8 回归测试子项不适用**——本 feature 零运行时，回归测试分别归 **B5F2** / **B8F1**，已显式记录、非忽略） |
| **原则 III** 验收契约优先 | `harness/demo/target.py` 原样可跑；7 项 MUST 同名同签名 | FR-002 / FR-007 / FR-008 逐字冻结**第 1–6 项**的同名同签名（`freegraph.graph` 导出 `StateGraph` / `START` / `END` + `START='__start__'` / `END='__end__'` · `StateGraph(schema)` · `add_node(name, fn)`（C25 已作废，无 `alias`） · `add_edge(src, dst)` 链式 · `add_conditional_edges(src, path_fn, path_map)` 双形态 · `compile()` 无参可调用）；**第 7 项**（`invoke` 返回完整状态）属 **B7F3**，本 feature **不实现**（裁定 7）。**MUST NOT** 修改 `target.py`（FR-016） | ✅ 部分适用（**第 1–6 项的签名面**在本 feature 冻结并入快照；**脚本原样可跑**须待运行时交付 ⇒ 登记为「已知偏离」，见下） |
| **原则 IV** 可诊断性是一等功能 | 失败可被上层结构化读取，而非只能解析日志字符串 | FR-009 的未接线异常**类型固定**（内置 `NotImplementedError`）+ **消息点名归属 feature** ⇒ 用户一眼看出「还没实现」而非「内核坏了」；spec §4 统一文案格式 + `test_facade.py` 的消息正则断言 | ✅ 通过 |
| **原则 V** 人工验收是最终验收标准 | 结束须有人工验证记录（环境 / 步骤 / 实际输出 / 结论 / 遗留问题） | FR-015（人工记录落 `harness/verification/B2F2/manual-verification.md`，**五段式**，第 3 节 MUST 贴**真实输出**，未实跑项 MUST 记入遗留问题）；`quickstart.md` 给出可复制步骤 | ✅ 通过（**「双跑」子项不适用**——无运行时、无模型调用，已显式记录、非忽略） |
| **原则 VI** 规格驱动开发 | 有 proposal 与 spec，再进 tasks 与实现 | spec（**19 FR / 18 SC** · **12 条裁定 + 12 条澄清问答 Q1–Q12**）→ 本 plan → tasks → 实现 | ✅ 通过 |
| **原则 VII** 职责边界与内核契约 | 不做 freechain 能力；契约清单以 Q8 **active = C1–C24 + C26–C27** 为唯一权威（C25 已作废） | ① **不实现**任何行为（构建 / 编译 / 执行 / 原语语义分别归 B6F1 / B7F2 / B7F3 / B9F1 / B10F1 / B11F1）；② **不改动**契约层的 18 符号面与任何已冻结字段 / 方法集（裁定 2 · SC-015）；③ 门面导出面的**清单**与**签名**分属两份契约（`facade-api.md` / 快照文件），与契约层的 `public-api.md` **各管一面、不重复**；④ **不做** freechain 侧适配（未来事项） | ✅ 通过 |
| **原则 VIII** 证据与术语纪律 | 事实性结论带来源标记；术语准确 | `research.md` §6 列出本 feature 引用的**全部**上游位置（`langgraph 1.2.11` 逐条实测命中 ✓）；术语统一：「导出面」「公开名」「未接线」「快照」「清单」；上游版本随引用标注（**换版本 MUST 重新核实**，MUST NOT 凭记忆沿用） | ✅ 通过 |
| **原则 IX** 依赖许可证与商标红线 | 无 Elastic-2.0 / AGPL / SSPL；API 同名对齐不得暗示 affiliation | **零**第三方运行时依赖（闭包为空集 ⇒ 许可证白名单校验恒通过）；门面**只做导出**，**不复制上游代码**、不复用上游类型（`Send` / `interrupt` 是**自有实现**）——避免「声明兼容」被读成「暗示 affiliation」；兼容矩阵**本 feature 补入本层 5 行**（逐符号等价判定 + 上游来源行号）；`THIRD_PARTY_NOTICES` 因**零**新增依赖**无需新增登记** | ✅ 通过 |
| **原则 X** 文档合规义务 | 每个源文件带署名头；发布 `py.typed`；第三方代码入 `THIRD_PARTY_NOTICES`；**API 兼容矩阵 MUST 维护**；**MUST NOT 在清单缺项的情况下宣布该特性完成** | FR-017（署名头，**范围含 `tests/facade/` 下的新增测试文件**）+ `py.typed` 沿用现状；FR-012（兼容矩阵**补入本层 5 行**：4 列不变、既有 18 行逐字不动、等价程度按当前状态如实标注、上游来源行号写进「差异说明」末尾）；`THIRD_PARTY_NOTICES` **无需新增登记**；**全库**矩阵的补全与定稿归 **B24F1**（写入 `facade-api.md` §6 移交表） | ✅ 通过 |

**门禁结论**：无违反项 ⇒ **Complexity Tracking 表不适用**（不填）。

### 架构纪律核对（立项书 §5.1 · ARCH-1 / ARCH-2 / ARCH-3 / ARCH-4）

> 宪法原则之外，**立项书 §5.1 的四条架构纪律**同样是本 feature 的判定依据
> （ARCH-1 由 CI 的 import 图断言把关；ARCH-4 的执行手段正是本 feature 交付的 API 快照测试）。

| 纪律 | 要求 | 本 feature 的满足方式 | 判定 |
|---|---|---|---|
| **ARCH-1** 依赖方向单向；L1 不依赖任何内部层 | 高层可 import 低层，反向 import 视为违规；跨层单元只能 import L1 与更低层 | **门面的「层」记为跨层单元（层 =「—」，2026-11-07 发起者裁定）**——它的导出面按定义横跨 **L1–L3**（`Command` / `RunConfig` 属 L1 · `Send` / `interrupt` 属 L2 · `StateGraph` 属 L3），故它是 **ARCH-1 的唯一例外**（可 import L1–L3，仍**不得** import L4 / L5）。例外条款已登记于**立项书 §5.1 的 ARCH-1 条目**与 **§5.2 的 B2F2 行**（层列 →「—」、跨层列 →`✔（公开 API）`）。本 feature 期间门面**只 import L1**（`freegraph.contracts`）与自己的私有外壳模块 ⇒ 无违规 | ✅ 通过（**依赖发起者的立项书修订**；B6F1 / B10F1 / B11F1 接线后由该例外条款兜住，见「风险与后续依赖」第 1 行） |
| **ARCH-2** 契约层可独立安装，零第三方依赖 | 单独 import 无副作用；`freegraph/__init__.py` MUST 保持惰性 / 空壳 | FR-013（顶层包**不**导入门面）+ 门禁 **G18**（子进程 `sys.modules` 快照）+ FR-014 ④（门面不横依赖 L4 / L5）；**零新增第三方依赖** ⇒ 依赖闭包仍为空集 | ✅ 通过 |
| **ARCH-3** 跨层只经由 `Protocol` + 纯数据类 | 跨层交互只用协议或纯数据类 | 门面的 `compile()` 返回**协议** `CompiledGraph`（B2F1 冻结）· `Command` / `RunConfig` 是契约层**纯数据类**（B1F1 冻结）· `StateGraph` 是**构建器**（不跨层交互）· `Send` 是**纯载荷型数据类**（`arg` 为用户载荷，**不是**跨层契约载体）——四者均不构成「以具体实现跨层耦合」 | ✅ 通过 |
| **ARCH-4** 公开 API 面只经由 L1 导出 | API 快照测试 | FR-001（唯一门面 `freegraph/graph.py`）+ FR-010 / FR-011（**API 签名快照** = 本 feature 的执行手段）+ FR-006（门面零实现体）+ 门禁 **G14 / G15 / G16** | ✅ 通过 |

> **已知偏离登记（宪法「质量门禁」第 3 项）** —— 登记而不改宪法：
>
> | 宪法条款 | 本 feature 的处置 | 恢复归属 |
> |---|---|---|
> | **质量门禁第 3 项 · 契约门禁**：`harness/demo/target.py` **原样可跑** | **部分适用** —— 本 feature 交付门面的**导出面**（第 122 行的 import **从本 feature 起可成功执行**），但脚本**仍跑不通**：它需要 `StateGraph` 的构建 / 编译 / 执行能力（**B6F1 / B7F2 / B7F3**）与运行时。**MUST NOT** 为凑这条门禁而提前交付行为 | **B6F1 / B7F2 / B7F3** |
> | **质量门禁第 3 项 · 契约门禁**（立项书 §9.1 门禁 3 的**第二个子项**）：「固定脚本为只读基准，**CI 断言其 diff 为空**」 | **部分适用** —— 本 feature **不修改** `target.py`（FR-016）⇒ **判据本身已满足**（`tasks.md` T041 以 `git diff --exit-code` 就地断言 diff 为空）；但**流水线上的 CI 断言**尚未建立 | **B3F1**（CI 门禁） |
> | **质量门禁第 3 项 · 两条独立回归测试**（C4 稀疏状态 / C8 条件边 fresh 读） | **不适用** —— 二者都是**运行时语义**，门面无状态、无调度 | **B5F2 / B8F1** |
> | **原则 V · 「MVP 验收基线双跑」**（fake 模型 + 真实模型各一遍） | **不适用** —— 本 feature 无模型调用、无运行时 | **B25F1**（MVP 验收轮） |
>
> **本偏离不构成对原则 III 实质要求的弱化**：7 项同名同签名的**签名面**已在本 feature
> **逐字冻结并入快照**（原则 III 的「同名同签名」要求原样保留）；缺的只是**行为实现**，
> 归属 M1 / M2 的既有 feature。**本条不触发宪法修订**。

> **人工验证记录的落盘路径**：沿用**仓库惯例** `harness/verification/<feature>/`
> （有明文目录约定见 `harness/verification/README.md`），即
> `harness/verification/B2F2/manual-verification.md`。

> **原则 X 的「填入本层内容」处置**：沿用 B1F1 / B2F1 的既有口径——「**填入本层内容**在本 feature、
> **补全与定稿**归 B24F1」。本 feature **补入本层 5 行**（`StateGraph` / `START` / `END` / `Send` /
> `interrupt`），**既有 18 行逐字不动**；`THIRD_PARTY_NOTICES` 因**零**新增依赖**无需新增登记**；
> 门禁 **G19** 的断言**按门面清单驱动**（期望值从 `facade-api.md` §0 解析）。

---

## Project Structure

### Documentation (this feature)

```text
specs/b2f2-public-api-facade/
├── plan.md                  # 本文件（/speckit.plan 输出）
├── spec.md                  # 特性规格（/speckit.specify + clarify 的产出 · 19 FR / 18 SC · 12 裁定 + 12 问答）
├── research.md              # Phase 0 输出：设计决策台账（**23 条决策 D-01…D-23** + 上游证据 + 13 条挂起项交接表）
├── data-model.md            # Phase 1 输出：7 个导出符号的冻结规格 + 快照格式规则 + 未接线语义表
├── quickstart.md            # Phase 1 输出：可运行的验收指南
├── contracts/
│   ├── facade-api.md        # ★ 门面导出面清单（**7 个** · 手写 · 门禁 G15 的期望值来源）
│   ├── snapshot-format.md   # ★ 快照格式契约（条目语法 · 注解规范化 6 条 · 更新流程）
│   └── architecture-gates.md# ★ 门禁契约：继承 G1–G13 + **新增 G14–G20**
├── checklists/
│   └── requirements.md      # 规格质量清单（/speckit.specify + clarify 维护 · 16/16 通过）
└── tasks.md                 # Phase 2 输出（/speckit.tasks 创建，本命令不生成）

specs/b2f2-public-api-facade/contracts/
└── public-api-snapshot.txt  # ★ API 签名快照（**机器生成** · 入库比对 · 由实现阶段的
                             #   `pytest --update-api-snapshot` 生成并经人工 review diff 后提交）

harness/verification/B2F2/
└── manual-verification.md   # 人工验证记录（原则 V 人工门禁 · 五段式 · 骨架由本 feature 产出）
```

**与既有权威的关系**：契约层的 `specs/b2f1-contracts-protocols/contracts/public-api.md`
（它管 18 个契约层符号）**除 §5 移交表加一行指向本快照外逐字不动**
（FR-010 ④ · Q8 ③ · `tasks.md` T038）；本 feature 的 `contracts/facade-api.md` 管**门面的 7 个符号**。
本 feature **不产出** `public-api.md` ⇒ 门禁 **G12**（唯一权威）**不受影响**。

### Source Code (repository root)

```text
src/freegraph/
├── __init__.py             # 既有 · 顶层包保持惰性（只暴露 __version__）—— 本 feature **不动**
├── py.typed                # 既有 · PEP 561 标记 —— 本 feature 不动
├── graph.py                # ★ 新增：公开 API 门面（**零实现体** · 只做导出 + 两个常量）
├── _stategraph.py          # ★ 新增：StateGraph 外壳（构造可成功 · 四方法未接线）
├── _primitives.py          # ★ 新增：Send 外壳（frozen dataclass）· interrupt 外壳（未接线）
└── contracts/              # 既有（B1F1 / B2F1）—— 本 feature **逐字不动**
    ├── __init__.py         #   公开符号面仍恰 18 个（SC-015 · 门禁 G7 恒成立）
    ├── types.py            #   Command / RunConfig（门面原样转出的两个类型）
    ├── errors.py           #   异常体系 —— 不动（本 feature 不新增任何公开错误类型）
    ├── protocols.py        #   NodeFunc / Checkpointer / Store / CompiledGraph（注解引用）
    ├── graph.py            #   Graph / Node / Edge（契约层图结构 · 与门面同名不同义）
    └── trace.py            #   Span / TraceQuery

tests/facade/               # ★ 新增测试目录（门面不在 contracts 包内 ⇒ 测试也独立成目录）
├── __init__.py             # ★ 空占位（使 `tests/facade/` 可被绝对导入）
├── conftest.py             # ★ sys.path 注入 + `--update-api-snapshot` 选项 + fixture
├── _gatesupport.py         # ★ 门禁共享辅助（AST 扫描 · 子进程 sys.modules · §0 清单解析）
├── _snapshot_tools.py      # ★ `normalize_annotation`（N-1…N-6）· `render_api_snapshot`（纯函数）
├── test_facade.py          # ★ 导出面 / 常量 / 转出同一性 / StateGraph 外壳 / Send / interrupt
├── test_api_snapshot.py    # ★ 快照渲染（纯函数）· 比对 · 可复现 · 更新入口 · 自检三例
└── test_facade_gates.py    # ★ 门禁 G14–G20（7 条门禁 · 8 条自检 —— G15 两段各一条）
```

**结构决策**：

- **门面的「层」= 跨层单元（层 =「—」）**（2026-11-07 发起者裁定 · 立项书 §5.1 ARCH-1 例外
  + §5.2 B2F2 行）——门面的导出面按定义横跨 L1–L3，它**不是**任何单一层的成员；
  本 feature 期间门面只 import L1（`freegraph.contracts`）与自己的私有外壳模块。
- **门面 = 一个模块 `graph.py`，外壳 = 两个私有模块**（research D-01）——
  ① 门面必须是 `freegraph/graph.py`（FR-001 + 交付物口径）；② 外壳用**下划线前缀** ⇒
  用户无法绕过门面构造第二套入口（FR-001 / User Story 3）；
  ③ `StateGraph`（未来 L3）与 `Send` / `interrupt`（未来 L2）**分模块** ⇒
  B6F1 与 B10F1 / B11F1 各自演进时不争抢同一文件；
  ④ **不**把外壳放进契约层（B2F1 冻结记录 §5 第 14 条 + `StateGraph` 属 L3）；
  ⑤ **不**做成 `freegraph/graph/` 包（与 FR-001 冲突，且与 `freegraph.contracts.graph` 更易混淆）。
- **门面不使用 `from __future__ import annotations`**（research D-02）——该 future import 会留下
  名为 `annotations` 的**公开绑定**（实测），直接破坏「公开名恰 7 个」的判据；门面本身零注解。
- **外壳模块亦不使用** future import（research D-03）——契约层注解在运行时是**求值对象**
  （实测），外壳保持同一形态 ⇒ 快照渲染**一套规则通吃**，不必为字符串注解另写一套。
- **快照生成器是纯函数** `render_api_snapshot(namespace) -> str`（research D-10）——
  自检用例（FR-011 ②「故意改坏 ⇒ 确实失败」）用**人造命名空间**喂它，**零副作用**、
  可在任意环境跑。
- **期望的导出面清单手写在 `facade-api.md` §0**（research D-07）——门禁判定**非循环**；
  文件名**不叫** `public-api.md`（research D-08）——否则门禁 G12 恒红。
- **门禁测试文件不叫 `test_architecture.py`**（research D-16）——与
  `tests/contracts/test_architecture.py` 同名会在无 `__init__.py` 的目录下触发 pytest 的
  `import file mismatch`（**收集期直接报错**）。
- **`Send` 是 frozen dataclass 但**不用** `kw_only=True`**（research D-13）——
  契约层的五个数据类一律 `kw_only=True`，但 `graph_core.py` 与上游都用**位置参数**
  `Send("worker", {...})` ⇒ `kw_only=True` 会直接 `TypeError`。
  这是本 feature **唯一**与契约层 dataclass 惯例不同处，**显式登记**在
  `data-model.md` §2.5 与快照中。
- **`harness/demo/graph_core.py` 不改**（research D-18）——M0 阶段其用例必然全红
  （预期**退出码 1** 而非 2）；改它会削弱断言口径（FR-016）。
- **不新建 `harness/` 下的门禁脚本**、**不改** `.github/workflows/`——CI 门禁归 **B3F1**；
  本 feature 的门禁以 pytest 断言交付（沿用 B1F1 / B2F1 的既有移交口径）。

---

## Phase 0 → 1 产出映射

| Phase | 产出 | 状态 |
|---|---|---|
| Phase 0 | `research.md`（**23 条决策 D-01…D-23** 的台账 + 上游源码证据 + **13 条**挂起项交接表） | ✅ 已完成 |
| Phase 1 | `data-model.md`（7 个符号的冻结规格 + 快照格式规则 + 未接线语义表）、`contracts/facade-api.md`（7 符号清单 + 冻结记录）、`contracts/snapshot-format.md`（格式契约）、`contracts/architecture-gates.md`（继承 G1–G13 + **新增 G14–G20**）、`quickstart.md` | ✅ 已完成 |

**Phase 1 后复核**：宪法门禁逐条重新过一遍 —— 结论与上方「Constitution Check」一致，
**无新增违反项**。Phase 1 期间的三项实质性收紧：
① 「门面只做导出」由 spec 的**文字**落到 **AST 判据**（门面模块内 `class` / `def` == 0 · 门禁 G14）；
② 「导出面恰 7 个」落到**两处集合相等**（`__all__` **且** 公开名集合 · 门禁 G15），
   且期望值来自**手写清单** ⇒ 判定**非循环**；
③ 「签名冻结」落到**机器可判的快照**（逐字节比对 + 可复现 + 更新入口默认不生效 · 门禁 G16），
   快照文本的**格式**本身也被冻结（`snapshot-format.md`）。

**与既有 feature 的关系**（避免误伤）：
本 feature **只新增** `src/freegraph/graph.py` / `_stategraph.py` / `_primitives.py` 与 `tests/facade/`；
**不修改** `src/freegraph/contracts/**`（⇒ 门禁 G7 的「恰 18 个」**恒成立** · SC-015）、
**不修改** `tests/contracts/**`（⇒ 门禁 G1–G13 的实现**零改动**；本 feature 新建源文件的**署名头**
由门面侧的**门禁 G20** 覆盖，见 `contracts/architecture-gates.md` G20）、**不修改**
`harness/demo/target.py`（⇒ 只读基准的 diff 为空 · SC-014）。

---

## Complexity Tracking

**无违反项** —— Constitution Check 十条门禁全部通过（原则 III 的「脚本原样可跑」与原则 V 的
「双跑」在本 feature **尚未触达其适用面**，已在门禁表中显式登记为「已知偏离」，非忽略），
故本表不适用。

---

## 风险与后续依赖

| 风险 | 影响 | 缓解 |
|---|---|---|
| **快照的跨 Python 版本漂移**：`typing` 的渲染形态在不同小版本间有差异（`typing.Any` vs `Any`、`Optional[X]` vs `X \| None`） | CI 的 3.11 档与开发机的 3.12 档生成不同文本 ⇒ 快照比对**恒红** | `snapshot-format.md` §2 的**注解规范化 6 条**（N-1…N-6）收敛已知差异源；快照文本**不含**任何版本信息；CI 最低档固定 3.11（门禁 G9 已把关） |
| **「注解规范化」自身漂移**（新增类型 / 新写法 ⇒ 规范化规则不够用） | 快照出现新的形态差异 ⇒ 比对恒红 | 规范化规则**逐条冻结**在 `snapshot-format.md`；新增规则属**契约修订**（先改格式契约 ⇒ 再重生成快照 ⇒ 人工 review diff） |
| **快照文件与代码不同步**（有人改了签名却忘了更新快照） | 测试判红（挂进 CI 后即 CI 判红）⇒ **这是预期行为**（P2 的核心价值） | 快照比对**逐字节**（门禁 G16）；提供**显式**更新入口（`pytest --update-api-snapshot`），更新后**人工 review diff** 再提交；MUST NOT 提供静默自动更新（FR-011） |
| **`Send` 不用 `kw_only=True`** 与契约层 dataclass 惯例不一致 | 后人「顺手统一」⇒ `Send("w", {...})` 位置调用直接 `TypeError`（`graph_core.py` 的用法即破） | 在 `data-model.md` §2.5、`facade-api.md` §2、`research.md` D-13 **三处显式登记**理由与依据；快照里也会呈现（`__init__(self, node: str, arg: Any)`） |
| **门面被「顺手」re-export 到 `freegraph/__init__.py`** | D1 决议第 ④ 条失效 ⇒ 契约层「可独立消费」的收益归零 | 门禁 **G1**（既有实现的口径**已是** `freegraph.*` 子模块全量 —— 断言恰为 `['freegraph']`）+ **G18**（子进程 `sys.modules` 快照）在 CI 中常驻；spec FR-013 明文禁止 |
| **门面被「顺手」写入实现体**（图省事直接定义 `class StateGraph`） | ARCH-4 破功；B6F1 接线时无处安放 | 门禁 **G14**（AST 判据，报行号）+ 裁定 3 的三层记录（spec / `facade-api.md` §5 / 门禁） |
| **`from __future__ import annotations` 被引入门面**（未来重构时） | 引入名为 `annotations` 的公开绑定 ⇒ 公开名变成 8 个 ⇒ 门禁 G15 恒红 | 门禁 G15 会**立刻报出**多出的公开名；`data-model.md` §1.1 R-3 与 research D-02 已写明原因 |
| **`Send` 的「不可变」与上游「可变」的差异** | freechain 迁移时若照抄上游的「改载荷再返回」写法会撞 `FrozenInstanceError` | 差异**写进兼容矩阵**的「差异说明」列（`Send` 行 · research D-17）；`Send` 不可变是**有意**决定（避免调度器读到旧值的时序坑） |
| **门禁密度导致测试行数超出立项书估算**（估 300 行，实际预计 ~600–900 行） | 与立项书 §5.2 的「560 行」有偏差 | 偏差**回填**到本 plan 的「Scale/Scope」小节（实现后）；门禁断言尽量用**参数化**写法摊薄行数；**登记不改立项书**（与 B2F1 的同一口径） |
| **既有门禁被误伤**（改动 `tests/contracts/**` 触发 G1–G13 变红） | 门禁全线变红，排查成本高 | 本 feature **不修改** `tests/contracts/**` 与 `src/freegraph/contracts/**`（SC-015）；既有门禁只**复核**、以「复核」任务落地 |
| **`graph_core.py` 的用例全红**被误读为「本 feature 没做完」 | 误判交付状态 | spec FR-009 / FR-018 / Out of Scope 与 quickstart 的场景 C **明写**预期行为：**退出码 1**（断言失败）而非 2（环境未就绪）；人工记录第 4 节结论中写明「用例未转绿是预期状态」 |
| **门面的层归属未落地即接线**（A1 的历史风险 · 已闭环）：B6F1 / B10F1 / B11F1 把外壳搬到 L2 / L3 后，L1 门面 import L2/L3 会违反 ARCH-1 | 若不修订，等 M2 接线时才会暴露违规、届时返工面波及三个 feature | **已闭环（2026-11-07 发起者裁定）**：门面的「层」记为**跨层单元（层 =「—」）**，作为 ARCH-1 的**唯一例外**；例外条款 + §5.2 的 B2F2 行已修订进立项书。**建议 B6F1 / B10F1 / B11F1 的提示词显式引用该例外条款**（它们接线时门面将首次 import L3 / L2） |
| **下游 feature 接线时改了门面导出面**（如 B6F1 加了第 8 个导出符号） | 破坏「门面是唯一入口」的冻结面 | 任何导出面变化都会**同时**触发门禁 G15 与快照 G16 ⇒ 显式可见；合法变更须走「快照更新 + 人工 review」流程（`snapshot-format.md` §6） |

---

# 增量计划 · MessagesState / add_messages 导出（2026-12-06）

> 来源 = spec 增量节（`## 2026-12-05 B2F2 MessagesState / add_messages 导出（增量）` ·
> Session 2026-12-06 澄清 Q1–Q5 · FR-201…FR-210 / SC-201…SC-208）· `COMPAT.md` **B2F2 行**（:32）·
> **串行步 6**（:91 · 前置 = 步 2 B1F1 ✅ + 步 5 B4F1 ✅ 已交付 · commit `a73cd35`）·
> **v1 圆满清单**（2026-11-26 · runtime 第一目标 · 无「留给 v2」）。
> **上游核实环境**：`langgraph 1.2.11`（`.venv` · CPython 3.11.16 · `langchain_core 1.9.1`）·
> 行号 2026-12-06 逐条核实 + **行为实测**（原则 XI「行为断言 MUST 有实测支撑」· 原则 VIII）。
> 结构沿用 B4F1 增量先例（I-1…I-6）。

## I-1. Summary（增量）

让门面对齐上游 LangGraph 的 `MessagesState` / `add_messages` 导出能力（COMPAT B2F2 行 ·
串行步 6）：门面 **8 → 10** · 契约层 **23 → 27** · 零依赖红线不破 · `target.py` 一字不改。
**关键事实（本轮实证 · 决定增量的真实工作量）**：

1. **schema 侧已就绪（B4F1 增量）**：`parse_state_schema` 的「是类 + 有 `__annotations__`」
   判据（`src/freegraph/runtime/schema.py:259`）天然接受 `MessagesState` 形态 ⇒ **B4F1 侧零改动**
   （spec 承接注记第 1 条已登记 · 本轮复核成立）。
2. **怪癖 ③ 实测带前提**：langchain_core 1.9.1 的消息对象**构造时自动赋 `lc_<uuid4>` id**
   ⇒ 上游 `message.py:202-208` 的「就地赋 uuid4」分支只对 **`.id is None`** 的对象触发；
   `convert_to_messages` 对 `BaseMessage` 实例**透传不拷贝**（实测 `conv[0] is m3`）⇒
   突变发生在**用户原对象**上（实测：显式 `id=None` 构造 ⇒ 调用后被赋**裸 `uuid4` 字符串**）。
   ⇒ freegraph 侧 MUST 用 `str(uuid.uuid4())`（上游逐字 · **无 `lc_` 前缀**）；差分场景 MUST
   显式构造 `id=None` 的消息才能观测怪癖 ③。
3. **快照渲染器两处现状（实测）**：① `_render_attributes` **不渲染 TypedDict 字段**
   （`messages` 非 ClassVar / 非 dataclass 字段 / 非 property ⇒ `MessagesState` 只会得到
   空 `[class]` 条目 ⇒ **归约器绑定漏出快照**）⇒ 需增补 **D-21-5**；② `normalize_annotation`
   对 `Annotated[...]` 在 3.11 的产出**碰巧正确**（实测 `Annotated[list[Message], add_messages]`
   · 函数按 `__name__` 渲染无地址）——但属**依赖 `get_origin` 返回 `typing.Annotated` 的
   偶然行为** ⇒ 冻结面 MUST 以显式规则 **N-7** 钉死（防御性 · 跨版本稳定）。
4. **上游图门面命名空间不含载体（实测）**：`langgraph/graph/__init__.py:1-11` 的 `__all__`
   = 6 名（不含 `RemoveMessage` / `REMOVE_ALL_MESSAGES`）⇒ 载体**不进门面**（增量 Q3 ③ /
   Q5 ② 的同款依据坐实）；载体进**契约层公开面**（freegraph 的对位层 = `langchain_core`
   的消息类型库角色 · `RemoveMessage` 实际落位 `langchain_core.messages.modifier` 实测）。
5. **上游接受 dict 表示（实测）**：`add_messages([], [{"role": "user", "content": …}])`
   **成功**（convert 成 `HumanMessage`）⇒ freegraph 的显式失败属**能力缺位 DIFF**——
   订正 spec「候选 STRICTER」为 **DIFF**（上游接受 dict 是成功路径而非失败信号 ⇒ 不构成
   「更严」· 三态标注一致 · 宪法 v1.12.0 · 详见 research D-29）。
6. **包装器 curry 语义实测**：零参 ⇒ `partial` · 单参 ⇒ `ValueError` · 非法 `format` ⇒
   `ValueError`（`message.py:41-58`）——freegraph **不照抄**（`partial` 分支是 `format`
   预绑定的载体 · freegraph 不支持 `format` ⇒ 无存在理由 · 登记 DIFF · research D-28/D-29）。

⇒ **增量的真实剩余工作**（全部登记给 tasks）：

| # | 工作项 | spec 条目 | 性质 |
|---|---|---|---|
| W1 | 契约层载体模块 `src/freegraph/contracts/message.py`（`Message` Protocol + `RemoveMessage` + `REMOVE_ALL_MESSAGES` + `MessagesState`）+ `contracts/__init__.py` 再导出（+4 符号 ⇒ G7 清单 **23 → 27**） | FR-201 / FR-205 / FR-206 | 实现（L1） |
| W2 | L1 归约器（**与 W1 同模块** `src/freegraph/contracts/message.py` · **R2 裁决** 2026-12-06 · 发起者当场追认）（`add_messages` 裸两参 · 语义 ①–⑤ 含怪癖 ③ · 不支持形态显式失败） | FR-202 / FR-203 / FR-204 | 实现（L1 · **并入 W1** · 原 `runtime/_messages.py` 取消） |
| W3 | 门面 `src/freegraph/graph.py`（+2 import 行 · `__all__` **8 → 10**）+ 门面清单 `facade-api.md` §0 更新（8 → 10） | FR-201 / FR-202 | 实现 |
| W4 | 快照格式增补（`snapshot-format.md`：**N-7** + **D-21-5** + TypedDict 属性形态 · 只增不改）+ 渲染器两分支（`_snapshot_tools.py`）+ 快照重生成（显式入口 + 人工 review diff）+ 自检用例扩展 | FR-208 · SC-201 / SC-206 | 实现 + 契约 |
| W5 | 测试：freegraph 侧单测（①–⑤ + 怪癖 ③ + 显式失败 + 鸭子 fixture · **CI 可跑**）+ 零 import 门禁（AST / `sys.modules` · FR-106 同口径）+ 三处同步机读断言（FR-208）+ 形态断言（SC-201 / SC-202 / SC-204 / SC-207） | SC-201…SC-205 / SC-207 | 测试 |
| W6 | 差分测试 `tests/differential/test_b2f2_messages_parity.py`（**10 场景** = SAME×7 + DIFF×3 · 判定表固化 · 缺席即 skip） | FR-209 · SC-203 | 测试 |
| W7 | `COMPAT.md`：**新增 5 行**（`MessagesState` / `add_messages` / `Message` / `RemoveMessage` / `REMOVE_ALL_MESSAGES`）+ B2F2 行（:32）/ 步 6（:91）/ 功能域 A（:241）/ 覆盖表 #2（:199）/ 证据节（:261）销账 + README 联动确认 | FR-208 · 增量 Q2 / Q4 | 文档（**与 W1–W4 同批** · 否则 G8 / G19 红） |
| W8 | 追认文字落点 `harness/verification/B2F2/` + 人工验证记录更新（五段式 · **SC-018 导入预算复测** · 差分实跑记录） | 增量 Q3 ④ · 原则 V | 文档 / 验证 |
| W9 | 下游登记：B34F1 承接条款（立项时）· B6F1 / B29F1 无涉注记 | spec 回溯义务表 | 文档（已登记） |

## I-2. Technical Context（增量）

- **Language / 构件**：不变（Python ≥ 3.11 · typing 上限 3.11 · G9 静态断言范围不变）。
  新增用到的构件**全部 ≤ 3.11**：`typing.Protocol`（3.8+）· `typing.TypedDict`（3.8+）·
  `typing.Annotated`（3.9+）· `dataclasses` · `uuid`（标准库 ✓）。
  ⚠️ **MUST NOT 使用 `typing_extensions`**（G17 第三档禁入）⇒ `MessagesState` 用
  **`typing.TypedDict`**（上游用 `typing_extensions.TypedDict` ⇒ 注解差异登记进兼容矩阵
  · 3.11 下两者语义等价 · research D-27）。
- **依赖**：`dependencies = []` **不变**（宪法 v1.7.0 / v1.17.0）；W1 / W2 仅标准库；
  `THIRD_PARTY_NOTICES` 无新增（D-20 沿用）。
- **测试依赖**：差分场景需 `langgraph` + `langchain_core`——**仅 dev 环境**（`.venv` 实测
  1.2.11 / 1.9.1）· CI 不装 ⇒ **缺席即 skip**（`tests/differential/conftest.py` 既有机制 ·
  skip ≠ pass ⇒ 记入人工验证记录「遗留问题」· B4F1 D-18 同口径）。freegraph 侧单测用
  **鸭子 fixture**（自定义小类 · 带 `.id` / `.content`）⇒ **CI 可跑**。
- **差分场景前提（实测）**：langchain_core 1.9.1 构造时自动赋 `lc_` 前缀 id ⇒ 怪癖 ③ 场景
  MUST 显式 `id=None` 构造；freegraph 侧赋值形态 = 裸 `uuid4` 字符串（上游同款）。
- **导入预算（FR-019 / SC-018）**：新模块均为**零 I/O 纯定义**（`contracts/message.py`
  ≈ 80–120 行 · `runtime/_messages.py` ≈ 150–250 行）⇒ 预期仍在 **< 120 ms** 内；
  **复测义务**登记 W8（暖机 best-of-3 · CPython 3.11.x 档 · 记入人工验证记录第 3 节）。
- **`add_messages` 是纯函数**：不读环境变量 · 不出站 · 不写文件 · 不调用归约器之外的任何
  回调（与门面依赖卫生红线 FR-014 同向）。

## I-3. Constitution Check（增量复核）

| 条款 | 增量影响 | 状态 |
|---|---|---|
| **原则 I / II**（零依赖 · 内核纯净） | 零 import（MUST NOT 照抄上游 `message.py:14-22` 的 `langchain_core.messages` 硬 import）；langchain 消息对象**鸭子放行**（原样流转 · 不强制转换）；W5 以 AST + `sys.modules` 门禁固化（FR-207 · FR-106 同口径） | ✅ |
| **原则 II 的 `.id` 依赖注记** | 「MUST NOT 依赖 `.content` / `.id` 语义」约束的是**工具调用管线**；`add_messages` 对 `.id` 的依赖 = **上游行为面的必要成分**（上游同款 `message.py:202-233`）⇒ 消息归约器以**上游为权威**（原则 XI）· 两者不冲突（spec 增量 Q1 注记已登记） | ✅ |
| **原则 VII**（MUST NOT 实现消息体系） | **关键论证**（本行即原则 VII Requirement「新增能力 MUST 先论证不属于三类」的履行）：① `add_messages` / `MessagesState` 是上游 **langgraph** 的 runtime 面（`langgraph.graph` 导出 · **不是** langchain 的消息体系）；② freegraph **不实现消息类**（`HumanMessage` / `AIMessage` 等一律鸭子承载 · freegraph 不需要懂消息类型 · 18 项覆盖表 #11）；③ `RemoveMessage` = 发起者**增量 Q1 = A 裁定**的最小载体（COMPAT B2F2 行明写「最小内置或 freechain」二选一已裁定）⇒ **不属于** VII 禁做的「消息体系」三类 | ✅（论证登记） |
| **原则 III**（验收契约只读） | `target.py` 一字不改（增量 Q4 · FR-210 · SC-014 / SC-208 恒绿）；demo 的 `operator.add` 与导出 `add_messages` 的语义关系已登记（并存不冲突） | ✅ |
| **原则 VI**（规格驱动） | spec 增量节（FR / SC 齐备 · 追溯表双向）→ 本增量计划（I-1…I-6）→ tasks（下一步）→ 实现 | ✅ |
| **原则 VIII**（证据与术语纪律） | 上游行号 **2026-12-06 逐条核实**（`message.py:14-22,29-34,36,38,41-58,61-66,187-192,193-201,202-208,209-213,215-234,236-244,372-373,376-389` · `graph/__init__.py:1-11`）；行为断言全部**实测**支撑（怪癖 ③ / 透传 / dict 接受 / curry / `lc_` 前缀 / 渲染器现状） | ✅ |
| **原则 X**（文档合规） | 兼容矩阵**新增 5 行**（W7 · G8 / G19 取行源）；新源文件署名头（G20 覆盖）；`THIRD_PARTY_NOTICES` 无新增 | ✅ |
| **原则 XI**（上游优先） | ① 逐字：参数名 `left` / `right` · sentinel 值 `"__remove_all__"` · 裸 `uuid4` 赋值 · 两参签名；② 含怪癖：就地突变照抄（MUST NOT 修正）；③ 不抄依赖：零 import；版本变化重新核实（2026-12-06 档） | ✅ |
| **v1.7.0 / v1.17.0**（零依赖发行元数据） | `dependencies = []` 不变 · 无新 extra · `[otlp]` 唯一具名例外不受扰 | ✅ |
| **冻结面** | 契约层既有 23 符号 / 门面既有 8 符号的**字段面只增不删**；G7 / G15 **清单驱动** ⇒ 扩容 = 清单更新（追认路线 = 增量 Q3 ④ · Session 2026-12-06 即发起者事前追认载体）；`target.py` / 既有门禁实现零改动（新断言落 `tests/` 新文件 · **不新增 G 编号** · B4F1 W3 同口径） | ✅ |

**⇒ 无新增违宪项；Complexity Tracking 零新增行。**

## I-4. Structure Decision（增量）

- **新模块落位（R2 裁决 · 单模块镜像 · 2026-12-06 发起者当场追认）**：
  - **全部一个模块** = `src/freegraph/contracts/message.py`（**新文件** · 镜像上游
    `langgraph/graph/message.py` 的**单模块结构** · 原则 XI ①）：`Message` Protocol +
    `RemoveMessage` dataclass + `REMOVE_ALL_MESSAGES` 常量 + `MessagesState` TypedDict +
    **`add_messages` 裸两参函数**。
    **不塞进 `types.py`**（已 9 符号 · 消息族是独立关注点 · D-01 的「按关注点分模块」先例）。
  - **裁决理由**（详情 `harness/verification/B2F2/manual-verification.md` §7.2）：原「两层分置」
    （类型 L1 / 行为 L2）与 **SC-201**（注解须静态持有函数对象）× **ARCH-1**（L1 零内部
    import）**联合不可满足**；`add_messages` 是**纯函数**（零运行时上下文 · `interrupt` 须
    L2 的理由对其不成立）⇒ 落 L1 与载体同模块。**公开出口仍仅门面**（**不进**
    `contracts.__all__` ⇒ G7 清单 **27 不变**）。
  - **教义张力的诚实登记**：「L1 只有类型没有行为」的教义（**非编码门禁** · 实测无
    「L1 禁函数」门禁 · L1 纯执行先例 = `TimeoutPolicy.coerce` classmethod）在本案让位于
    「联合不可满足 + 上游单模块保真」。
- **门面只加 import 行**（G14 零实现体不变）：`from .contracts import MessagesState` +
  `from .runtime._messages import add_messages` · `__all__` 8 → 10。
- **`Message` 公开**（G7 +1 · 相对 spec 预期「25/26」的**增量收敛为 27**）：
  `protocols.py` 先例（`NodeFunc` 等 4 个鸭子协议全部公开）+ `py.typed` 复用价值 +
  注解引用它 ⇒ 公开面更干净；清单驱动 ⇒ 判据不硬编码个数（**登记供发起者 plan review** ·
  I-5）。
- **快照格式增补（只增不改）**：**N-7**（`Annotated` 显式规范化：`__metadata__` 鸭子判定 ·
  callable 元数据按 `__qualname__`（fallback `__name__`）· MUST NOT 含地址）+ **D-21-5**
  （TypedDict 字段取数：`typing.is_typeddict` 主判 + `cls.__annotations__` 取数 +
  渲染 `name: 注解 = <required> (writable)`）+ **Protocol 类 = 裸 `[class]` 条目**
  （成员面已由 data-model §7.1 冻结 · 避免为单符号扩格式规则）。落盘时机 = 实施轮与
  快照重生成**同批**（契约修订流程 `snapshot-format.md` §6：先改格式契约 ⇒ 再重生成 ⇒
  人工确认 diff）。
- **清单 / 快照 / 矩阵更新的原子批**：W1（G7 清单）+ W3（门面清单）+ W4（快照）+ W7
  （COMPAT 行）**必须同批落地**——拆批会使 G7 / G8 / G15 / G16 / G19 任一短暂变红
  （MUST NOT 写永久红或中间红的 CI）。
- **契约文件不在本 plan 轮落盘**：`facade-api.md` §0 / B2F1 `public-api.md` §0 /
  `snapshot-format.md` / `COMPAT.md` 都是**门禁驱动的冻结面** ⇒ 终态内容已在本轮
  research D-31 / data-model §7 给出（实施轮可机械套用）；提前改清单会在代码落地前
  把 G7 / G15 打红。
- **差分测试落位**：`tests/differential/test_b2f2_messages_parity.py`（既有目录 +
  conftest 缺席即 skip 机制复用）；判定表 = **固化快照**（B4F1 判定表 C 同构 · 判词三态
  · 每场景带上游 `路径:行号`）。

## I-5. 遗留 → 闭合登记（本轮 plan 闭合的延迟决策）

| 原延迟项（来源） | 处置 |
|---|---|
| sentinel 形态（spec 增量 Q5：独立符号 vs 类属性） | **闭合 = 独立符号** `REMOVE_ALL_MESSAGES = "__remove_all__"`（上游 `message.py:38` 逐字 · G7 +1 ⇒ 清单 **27**） |
| 载体类型命名与模块落位（spec 回溯义务表） | **闭合**：类型面命名 **`Message`**（Protocol · **不**叫 `AnyMessage`——上游 `AnyMessage` 是消息类联合、freegraph 的是鸭子协议，同名会误导迁移）· 模块 = `contracts/message.py`（镜像上游模块名） |
| 鸭子判定的必需属性面（spec 增量 Q1 ①） | **初版口径闭合**：归约的关键判定 = **`.id` 可读 / 可写**（Protocol 只声明 `id: str \| None`）；`.content` / `.type` 为**非强制**鸭子面 ⇒ 最终面仍由实施轮以差分钉死（维持延迟 · 判据初值冻结） |
| 消息样表示的判词（spec 增量 Edge Cases「候选 STRICTER」） | **闭合 = DIFF（能力缺位 · 零依赖红线）**——实测上游接受 dict 是**成功路径**（非失败信号）⇒ 不构成「更严」· 三态标注一致（v1.12.0）；freegraph 侧显式 `TypeError`（内置 · 零新增错误类型） |
| 包装器 curry 语义（spec 增量 Q2 范围外注记） | **闭合 = 不照抄**（`partial` 分支是 `format` 预绑定的载体 · freegraph 不支持 `format` ⇒ 无存在理由；零 / 单参 ⇒ 原生 `TypeError` · 登记 DIFF） |
| 快照的 TypedDict 记录规则（spec 回溯义务表「plan 轮核对」） | **闭合 = 需增补**（渲染器实测：TypedDict 字段不渲染 ⇒ D-21-5；Annotated 属偶然正确 ⇒ N-7 显式化） |
| 上游 `RemoveMessage` 对象的删除判定面（spec 增量 Q1 ①「实施轮冻结」） | **部分闭合**：主判 = `isinstance(m, freegraph RemoveMessage)`；辅判 = 上游载体的**名字级鸭子**（`type(m).__name__ == "RemoveMessage"` · 理由：零依赖红线不可 import langchain 载体 ⇒ 只能名字级判定）⇒ 误报边界由实施轮差分钉死并登记契约文档 |
| Q3②「行为面 L2」× Q3①「类型面 L1」**联合不可满足**（SC-201 注解须静态持有函数对象 × ARCH-1 L1 零内部 import · plan 轮盲区） | **闭合（R2 · 发起者 2026-12-06 当场追认 · 详见 `harness/verification/B2F2/manual-verification.md` §7.2）**：`add_messages` → **L1 `contracts/message.py`**（与载体同模块 · 上游单模块镜像）；门面出口不变 · **G7 = 27 不变**；`runtime/_messages.py` **取消**（tasks T054 并入 T052） |

## I-6. 下一步

1. **`/speckit.tasks`**：把 W1–W9 任务化（**SC 判据级覆盖** · 宪法原则 VI v1.11.0：
   SC-201…SC-208 每条挂可判定它的测试任务；追认文字落点登记为显式任务）；
2. **实施轮次序**：W1 → W2 → W3 → W4 → W5 → W6 → W7 → W8（W9 已登记）——
   **W1 + W3 + W4 + W7 同一原子批**（清单 / 快照 / 矩阵同步 · I-4）；
3. **人工验证记录**（`harness/verification/B2F2/`）：SC-018 导入预算**复测** + 差分实跑
   记录（dev 环境）+ 追认文字（发起者事前追认 · Session 2026-12-06）落点；
4. 差分 skip 登记：CI 不装 `langgraph` ⇒ 差分用例 skip ≠ pass ⇒ 记入「遗留问题」节
   （B4F1 D-18 同口径）。

### I-7. 行数实测回填（2026-12-06 实现轮 · 只登记 · 不改立项书）

| 类别 | 实测 | 落点 |
|---|---|---|
| **实现** | **189 行** | `src/freegraph/contracts/message.py`（R2 单模块：载体 4 符号 + `add_messages` · 文档字符串占多数）+ `contracts/__init__.py` / `graph.py` / `_snapshot_tools.py` 增量行 |
| **测试** | **656 行**（新 2 文件） | `tests/facade/test_messages_state.py` 204 · `tests/differential/test_b2f2_messages_parity.py` 263 + 门禁三件套 / 自检例④ / G20 清单 +3 |
| **文档 / 契约** | — | COMPAT 5 行 + 五处销账 · 两份清单 · 快照格式 N-7 / D-21-5 / D-21-6 · 快照重生成 · spec / research / data-model / quickstart / tasks 增量节 |
| **既有冻结断言回填** | **20 文件 · 33 处** | 基线绿义务（宪法 v1.11.0 / v1.14.0）· 明细见 `harness/verification/B2F2/manual-verification.md` §7.4 |

**全量实测**：`pytest tests/ -q` ⇒ **2777 passed · 12 skipped**（基线 2741 + 36 = 新增测试 33 +
G20 参数化 +3）。**实现:测试比值** ≈ **1 : 3.5**（门禁密度型 · 按本 plan「Scale/Scope」的
登记口径：低于 B2F2 基线的 11.4:1——增量无新门禁编号 · 复用既有清单驱动判定）。
