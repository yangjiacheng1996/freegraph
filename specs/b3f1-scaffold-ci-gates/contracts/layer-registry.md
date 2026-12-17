<!-- authority: yes -->

# 层注册表（layer-registry.md）

**功能块**: B3F1 · 项目脚手架 + extras 划分 + CI 门禁 · **Date**: 2026-11-07
**权威来源**: [spec.md](../spec.md)（FR-008 · 裁定 4）· 立项书 §5.1（分层图 · ARCH-1）·
[architecture-gates.md](./architecture-gates.md)（G25）· [research.md](../research.md)（D-07）
**契约性质**: **冻结面 · 唯一权威** —— 层归属的**唯一**机器可读来源

> **机器标记**：本文件带 `<!-- authority: yes -->` ⇒ 它是层归属的**唯一权威**。
> G25 MUST 解析本文件，MUST NOT 靠路径前缀**猜测**层归属（spec FR-008 ②）。
> **本文件全仓库有且仅有一份**带该标记的层注册表（沿用既有 G12 的「唯一权威」惯例）。

---

## 0. 格式

### 0.1 条目语法

一行一条目，管道分隔，**4 列**：

```
| <路径> | <层> | <例外> | <说明> |
```

| 列 | 取值 | 含义 |
|---|---|---|
| **路径** | 反引号包裹的仓库相对路径 | **目录** ⇒ 前缀匹配（该目录下的一切）；**文件** ⇒ 精确匹配 |
| **层** | `L1`…`L6` 或 `—` | 代码归属层；`—` = **跨层单元**（不属于任何单一层） |
| **例外** | `—` / `facade-L1-L3` / `trace-wiring-L3-L5` / `png-wiring-L1-L3` | ARCH-1 的例外标记；`facade-L1-L3` = 公开 API 门面（既有），`trace-wiring-L3-L5` = B19F1 tracer 接线（2026-11-21 新增，仅 `_stategraph.py` → `observability/_inject.py`），`png-wiring-L1-L3` = B23F1 png 接线（2026-12-17 新增，仅 `contracts/graph.py::draw_mermaid_png` 惰性 import `freegraph.rendering`） |
| **说明** | 自由文本 | 人类可读备注（不参与判定） |

### 0.2 判定规则（G25 MUST 逐条遵守）

1. **匹配**：模块路径先按**目录前缀**匹配，再按**文件精确**匹配；
   **最长前缀优先**；**未匹配到任何条目 ⇒ 判为「未登记」并判失败**（MUST NOT 静默放行）。
2. **允许方向**（**口径三处逐字一致** —— spec FR-008 · 契约 G25 第 3 条 · `data-model.md` §5.2）：
   **层编号递增**（高层可 import 低层）；**反向 import 违规**；
   **同层 import 仅 L1 与 L6 允许，L2–L5 之间禁止横向依赖**（立项书 §5.1「依赖方向铁律」第 3 条）。
   > **📌 同层口径的裁定（2026-11-08 分析轮订正 · 已拍板 · 不得重新讨论）**：
   > 立项书 §5.1 铁律 3 只禁「**L2–L5 之间**」的横向依赖，**未禁 L1 / L6 的同层 import**；
   > 且**仓库现状**存在 **L1 → L1 同层 import**（`src/freegraph/contracts/__init__.py` 与
   > `src/freegraph/contracts/protocols.py` 的 `from .xxx import ...`）⇒ 若按「层编号严格递增」实现，
   > G25 上线当天即把**已冻结的契约层代码判红** ⇒ 违反 PR-4「feature 必须能独立通过门禁」。
   > ⇒ 故**同层 import 的唯一例外 = L1 与 L6**（L6 的横依赖能力见 立项书 §5.1 铁律 4）。
3. **跨层单元**：
   - 只能 import **L1 与更低层**；
   - MUST NOT 被 **L2–L5** import（**L6 除外** —— L6 = 应用层，按定义经由**公开 API 门面**使用内核，
     故 L6 → 门面是**正确方向**）；
   - **工程设施类**跨层单元（如 `harness/scripts/gates/`）**额外** MUST NOT 被**任何** `src/` 下的层
     import —— 它是**构建期**代码，不属运行时依赖图；
   - 带 `facade-L1-L3` 例外的条目 ⇒ 允许 import **L1–L3**，仍**不得** import **L4 / L5**；
   - 带 `trace-wiring-L3-L5` 例外的条目 ⇒ **只允许** import **`src/freegraph/observability/_inject.py`**（精确文件）；MUST NOT import 其它 L5 模块；其它方向仍按本规则第 2 条；该例外**不是**「L3 → L5 通行证」；
   - 带 `png-wiring-L1-L3` 例外的条目（B23F1 · 2026-12-17 · 仅 `src/freegraph/contracts/graph.py`）⇒ **只允许** import **`freegraph.rendering`**（精确包 · 且实际接线为 `draw_mermaid_png` 内的**函数级惰性 import** ⇒ G1 惰性不变量保持：`import freegraph.contracts` MUST NOT 连带加载 `freegraph.rendering`）；其它方向仍按本规则；该例外**不是**「L1 → L3 通行证」——MUST NOT import L2 / L4 / L5 或 `freegraph.rendering` 之外的任何内部目标；
   - **同一跨层单元内部**的模块互相 import ⇒ **不产生层边 ⇒ 不构成违规**
     （spec FR-008 ④ · 2026-11-08 分析轮订正）—— 而**不同**跨层单元之间的 import **仍**适用本规则第 1 条
     （「只能 import L1 与更低层」⇒ 违规）。
     > **📌 模块定位口径（判定的机械步骤 · 与 spec FR-008 ④ / `data-model.md` §5.2 / `architecture-gates.md` G25 第 4 条 **四处口径一致**——关键措辞逐字相同：「同一跨层单元内部」·「不产生层边」·「不构成违规」·「同一注册表条目」·「模块定位口径」）**：
     > import 的目标 MUST 先被**定位到具体路径**（以被检根 + `sys.path` 解析）⇒
     > 落在**同一注册表条目**下 ⇒ **单元内部引用**（不产生层边）·
     > 落在**其它条目**下 ⇒ 按层间方向判定 ·
     > **无法解析到仓库内路径** ⇒ 视为第三方 ⇒ 不产生层边。
     > ⇒ **本条是必需的**：本 feature 的 10 个门禁脚本 MUST 复用同一份共享判定库
     > （`harness/scripts/gates/_gatekit.py`）⇒ 门禁脚本 `import _gatekit` 属「单元内部引用」；
     > 若无本条，按「只能 import L1 与更低层」的字面读法即被判违规 ⇒ **G25 上线当天把 10 个门禁脚本全部判红**
     > ⇒ 违反 PR-4「feature 必须能独立通过门禁」。
4. **未登记层**（代码尚不存在）：条目**照样登记** ⇒ 新增该层下的代码时**门禁实现零改动**（FR-008 ③）。
5. **扫描域**：本表声明的**全部跨层单元路径**（当前 = `harness/scripts/gates/` 与 `harness/proposals/`
   —— `src/freegraph/graph.py` 已在 `src/freegraph/**` 之内）
   **一并纳入 G25 的扫描域** —— 跨层单元自身的 import 方向**同样受检**
   （「只能 import L1 与更低层」·「不得被 L2–L5 import」）⇒ 否则本表的跨层单元条目**形同虚设**。

### 0.3 可判定的声明（**机器可读** · G25 MUST 遵守）

> §0.1 明写**说明列「不参与判定」** ⇒ **一切 MUST / MUST NOT 的约束 MUST NOT 只写在说明列**
> （否则该约束在 G25 中**不可判定**）⇒ 本节是**声明性约束**的**唯一**载体（**可判定**）。

| 编号 | 声明 | 判定归属 |
|---|---|---|
| **L-1** | `src/freegraph/__init__.py`（顶层包 · L1）MUST NOT import **任何**内部层（**含同层 L1**）· MUST NOT 导出门面 | **G25 判** —— **具名例外**（优先于 §0.2 规则 2 的「L1 与 L6 允许同层 import」）；该文件在 §1 条目表中登记为 **L1**（单文件条目）⇒ 它 import L2–L6 即**反向 import**（已由规则 2 拦下），其 import L1 则由本条**L-1** 拦下 |
| **L-2** | `src/freegraph/contracts/**`（L1 契约层）内部 MUST NOT import 任何内部层 | **既有 G2 承担**（范围 = `src/freegraph/contracts/**`）· **G25 不重复判** —— 见 §2「与既有门禁的分工」 |

> **📌 2026-11-08 分析轮订正（M10）**：原 §1 条目表把「顶层包 MUST NOT import 任何内部层」写在
> `src/freegraph/__init__.py` 行的**说明**列 ⇒ 而 §0.1 明写说明列**不参与判定** ⇒ 该禁令**在 G25 中不可判定**。
> ⇒ 本轮把该禁令**移入本节（L-1）**，并由 G25 显式承认「L1 契约层内部零内部层 import」由**既有 G2** 承担、
> **G25 不重复判**（L-2）。

---

## 1. 条目（当前权威版本）

| 路径 | 层 | 例外 | 说明 |
|---|---|---|---|
| `src/freegraph/` | `L1` | — | **顶层包面**（目录条目 · **粒度统一为「目录优先 + 文件精确」**）· 新增**顶层模块**的**默认归属 = L1**（**更具体的条目优先** —— 最长前缀优先）· ⚠️ 新模块若属**其它层**，MUST **显式登记**（否则会按 L1 判定 ⇒ 可能误判反向 import） |
| `src/freegraph/__init__.py` | `L1` | — | 顶层包**惰性 / 空壳**（仅 `__version__`）· 硬约束见 §0.3 **L-1**（ARCH-2 · D1 决议附加约束） |
| `src/freegraph/contracts/` | `L1` | — | **契约层**（C1–C27 · 5 协议 · 5 纯数据类）· 只允许标准库（G2 · 硬约束见 §0.3 **L-2**） |
| `src/freegraph/contracts/graph.py` | `L1` | `png-wiring-L1-L3` | **B23F1 png 接线**（2026-12-17 · 裁定 13 · T-3 · 仿 R-1 先例）：仅允许 `draw_mermaid_png` 内**惰性** import `freegraph.rendering`（调用时加载 · G1 惰性不变量保持）；MUST NOT 扩展为本文件其它 import、或契约层其它文件 / 方向 / 目标（G2 侧同口径豁免 = `PNG_WIRING_EXCEPTED`） |
| `src/freegraph/_stategraph.py` | `L3` | `trace-wiring-L3-L5` | **图定义层**：`StateGraph` 的实现体（立项书 §5.1：`StateGraph` 属 L3）· **B19F1 tracer 接线**：仅允许 import `src/freegraph/observability/_inject.py`（精确文件）；MUST NOT 扩展为任意 L3 → L5 |
| `src/freegraph/rendering/` | `L3` | — | **B33F1 纯本地图渲染层**：只依赖 L1 `contracts.graph` + 标准库；MUST NOT import L2 / L4 / L5 |
| `src/freegraph/graph.py` | `—` | `facade-L1-L3` | **公开 API 门面**（B2F2）· 横跨 L1–L3 ⇒ ARCH-1 的**唯一**例外 |
| `src/freegraph/runtime/` | `L2` | — | **执行内核层**（B4F1 起）· 尚未存在 · 登记以保证「新增层零改动」 |
| `src/freegraph/persistence/` | `L4` | — | **持久化层**（B14F1 起）· 尚未存在 · 不得横向依赖 L5（宪法「分层」条 3） |
| `src/freegraph/observability/` | `L5` | — | **可观测层**（B18F1 起）· 尚未存在 |
| `src/freegraph/app/` | `L6` | — | **应用层 / Studio UI**（v2 可选子包 · v1 不交付）· 尚未存在 |
| `harness/scripts/gates/` | `—` | — | **工程设施**（本 feature 的门禁）· 跨层单元 · 只能 import L1 与更低层 · **不得**被 L2–L5 import |
| `harness/proposals/` | `—` | — | **发行与文档**（立项书 §5.1 跨层单元 · B24F1 / B25F1）· 跨层单元 · 只能 import L1 与更低层 · **不得**被 L2–L5 import（其发行工件另含 `THIRD_PARTY_NOTICES` / `README.md` 的兼容矩阵章节 / `COMPAT.md`（尚未落地）/ `.github/workflows/publish.yml`） |

> **📌 2026-11-21 分析修复（发起者批准 R-1）**：`_stategraph.py`（L3）→
> `observability/_inject.py`（L5）是 **ARCH-1 的第二个已批准例外**，仅限 tracer 注入 /
> 外层屏蔽；G25 实现必须按 `trace-wiring-L3-L5` **精确放行**，**MUST NOT** 放开任意
> L3 → L5。

> **📌 2026-12-17 B23F1（裁定 13 · T-3 · 发起者批准）**：`contracts/graph.py`（L1）→
> `freegraph.rendering`（L3）是 **ARCH-1 的第三个已批准例外** `png-wiring-L1-L3`，
> 仅限 `draw_mermaid_png` 的**函数级惰性接线**（renderer-contract §10 · 调用时加载
> ⇒ G1 惰性不变量保持）；G25 实现按注册表条目**精确放行**，**MUST NOT** 放开任意
> L1 → L3；G2 侧同口径豁免 = `tests/contracts/test_architecture.py::PNG_WIRING_EXCEPTED`。

> **📌 条目表粒度（2026-11-08 分析轮订正 · M10 / M11）**：
> ① **粒度统一为「目录优先 + 文件精确」** —— 新增 `src/freegraph/`（L1）目录条目 ⇒ **新增一个顶层模块不再落入
> 「未登记 ⇒ 判失败」**（其默认归属 = L1；MUST NOT 与更具体的条目冲突时，以**更具体者**为准 —— 最长前缀优先）。
> ② **MUST NOT 改动任何既有条目的层归属**（冻结面）—— 本轮**只新增** `src/freegraph/`（L1）与
> `harness/proposals/`（「—」）两条，**既有 10 条的层归属一字未动**。
> ③ **第三个跨层单元补登记**（M11）：立项书 §5.1 的跨层单元共 **3** 个（工程设施 · 发行与文档 · 公开 API 门面），
> 本表原只登记 2 个 ⇒ 补 `harness/proposals/`（**发行与文档** · 层 = 「—」）。
> ④ **说明列仍是纯备注**（§0.1：不参与判定）—— 一切 MUST / MUST NOT 约束落在 **§0.3 的可判定声明**。


---

## 2. 与既有门禁的分工

| 主题 | 既有门禁 | 本注册表 + G25 |
|---|---|---|
| 契约层的依赖面 | **G2**（零内部 import + 零第三方 import · 范围 = `src/freegraph/contracts/**`） | G25 **不**重复判「契约层零内部 import」（§0.3 **L-2**）——只判**层间方向** |
| 顶层包（`__init__.py`）的空壳约束 | 无（**G2 的范围不含该文件**） | **§0.3 L-1** · 由 **G25** 判（**具名例外** · 优先于「L1 与 L6 允许同层 import」） |
| 门面的横向依赖 | **G18**（门面**不横依赖** L4 / L5） | G25 判**全包**方向；`facade-L1-L3` 例外**声明在注册表里**（MUST NOT 硬编码在门禁实现中） |
| 跨层单元的导入方向 | 无 | G25 新增（FR-008） |
| B19F1 tracer 接线 | 无 | G25 新例外 `trace-wiring-L3-L5`：仅 `_stategraph.py` → `observability/_inject.py`（精确文件；2026-11-21 发起者批准 R-1） |
| B23F1 png 接线 | 无 | G25 新例外 `png-wiring-L1-L3`：仅 `contracts/graph.py::draw_mermaid_png` 惰性 import `freegraph.rendering`（2026-12-17 裁定 13 · T-3；G2 侧同口径 = `PNG_WIRING_EXCEPTED`） |

---

## 3. 变更纪律

- **新增一层 / 新增跨层单元** ⇒ **只改本文件**，门禁实现**零改动**（FR-008 ③）。
- **改动某模块的层归属** ⇒ **只改本文件**；MUST 同步复核该模块的**全部** import 方向。
- 本文件是**冻结面**：改层归属 = 改架构契约 ⇒ MUST 走评审（同 spec 的其它冻结面）。
- **MUST NOT** 在门禁实现里硬编码任何层归属（除本文件的解析结果）⇒ 否则「一处判据两处实现」。
