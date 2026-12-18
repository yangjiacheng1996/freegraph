# Implementation Plan: B25F1 · 双跑验收（fake CI + 真实模型人工）+ 迁移说明 + README 收口

**Branch**: `b25f1-final-acceptance`（**未创建分支** —— 本仓库无 `.specify/extensions.yml`，无 `before_plan` 钩子；当前实际分支为 `main`，既有 feature 同样在 `main` 上开发）

**Date**: 2026-11-25 | **Status**: Completed / Accepted（2026-11-26）· **增量轮（2026-12-18）：实现落地——A6–A9 确定性档 PASS；A10 增量真实模型轮 PASS（MiniMax-M4 兼容网关 · 四段实测 · 框架出站 0）⇒ 增量终验闭合（发起者人工验收通过并签署 2026-12-18）** | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/b25f1-final-acceptance/spec.md`

**Feature ID**: `B25F1`（M4 生态 · **第 32 个** · 前置：**B24F1**；承接 **B8F1 / B23F1 / B20F1 / B20F2 / B21F1 / B15F1 / B14F1 / B16F1 / B24F1 / B5F2 / B7F1**）

> **范围提醒**：本 feature 是**交付 / 验收单元**（跨层 · 层 =「—」），**不新增运行时能力**、
> **不新增契约条目**、**不新增门禁编号**。`src/freegraph/` **零改动**；`harness/demo/target.py`
> **零改动**（只读基准，双重基线）。本 feature 只交付：
> ① fake 注入 + **CI fake 轮验收**；② 真实模型人工轮的两段式探针与证据；
> ③ 只观测不阻断的零出站监测与断网等价性；④ `harness/demo/diagnostics.py`；
> ⑤ 《人工验收记录》；⑥ 迁移说明与最终 README。

---

## Summary

让固定脚本 `harness/demo/target.py` **原样**跑通两轮：**fake 轮（CI）** 与 **真实模型轮（人工）**，
并交付可复核的证据、迁移说明与最终 README。判定：**双跑通过；框架零出站断言通过**。

| 交付物 | 语义 | 关键规则 |
|---|---|---|
| **fake 注入** | 测试 / 验收层的 `FakeModel` + `init_chat_model` 猴补 | 固定 2 轮序列（tool_call → 文本答案）；**不改 `target.py`**；与路由函数**正交** |
| **固定断言点** | `messages == 4` · `llm_calls == 2` · 工具结果 `== 7`（归一为 int）· 完整状态含两键 | `SystemMessage` **不进状态**（简报的「3」是三点投影；上游已定） |
| **零出站夹具** | 只观测不阻断 + 按发起方归因 | **框架出站 == 0**；用户出站**逐条记录、不判失败、不设目标白名单**（通用型图框架） |
| **断网等价性** | 进程内 socket 禁用（必做）+ OS 级 `unshare --net`（条件增强） | 复用既有 **G28** 的 Linux 网络命名空间能力；不新增门禁编号 |
| **`diagnostics.py`** | trace / checkpoint / 时间旅行验收 | 只用 `freegraph` + 标准库；纳入 `harness/demo/acceptance.py` 编排 |
| **一键验收** | `harness/verification/B25F1/acceptance.py` | `0 = PASS` / `1 = 断言失败` / `2 = 环境未就绪` |
| **真实轮探针** | 固定脚本段 + 专用探针段（两段式） | `FileTraceStore` / `SqliteTraceStore` / `OtlpExporter` / `SqliteSaver` / 时间旅行；**B14F1 记录 + `harness/verification/B14F1/acceptance.py` 纳入发布前人工验收清单** |
| **人工验收记录** | `harness/verification/B25F1/manual-verification.md` | 五要素 + 三附件；实际输出非空；环境偏离须写明范围 |
| **迁移说明** | `harness/proposals/更名与迁移说明.md` 的 v1 章节 | 同名可用 / 同名有差异 / 需改写；保留 **Y-01** |
| **最终 README** | 快速上手 + 三条承诺 + 能力处置表 + 独立实现声明 | `COMPAT.md` **绝对链接**；**不复制**完整矩阵 |

**技术方案（关键落点）**：

| 环节 | 落点 |
|---|---|
| fake 注入 | `harness/verification/B25F1/fake_model.py`（`FakeModel` + `install()`）· `tests/runtime/conftest.py`（**仅 B25F1 用例启用**的 fixture）· `tests/runtime/test_b25f1_target_fake.py` |
| 外部注入等价 | `harness/verification/B25F1/fake_round.py` 生成临时 `sitecustomize.py` + 子进程跑 `target.py`（证明「不改进程也能注入」） |
| 固定脚本防御 | `tests/runtime/test_b25f1_target_guard.py` + `tests/runtime/data/b25f1_target_py.sha256`（SHA-256）+ 基线 ref `git diff` |
| 零出站 | 复用 `harness/scripts/gates/_gatekit.py` 的「第一个非标准库帧」归因（G27 权威口径）；`harness/demo/acceptance.py` 的内联 `EgressProbe` 对齐同一规则（仍只用标准库） |
| 验收编排 | `harness/demo/acceptance.py`（新增 `diagnostics` 组、target fake 组、清理 `LANGSMITH_*`、记录模板更新） |
| 诊断脚本 | **新增** `harness/demo/diagnostics.py`（trace / checkpoint / 时间旅行；`freegraph` + 标准库） |
| 真实轮 | **新增** `harness/verification/B25F1/real_round.py`（两段式；默认 `exporter=` 记录型 exporter，可选 `endpoint=` 本地 gRPC 接收端） |
| 一键验收 | **新增** `harness/verification/B25F1/acceptance.py`（A1/A3/A4/A5 自动；A2 由 `--real` 或人工记录守卫覆盖） |
| 差分 | **新增** `tests/differential/test_b25f1_final_acceptance.py`（`B25F1-D-01…D-03`；D-04 落入 model factory 测试）· **新增** `tests/differential/_b25f1_model_factory.py` · **修改** `tests/differential/spec_builder.py`（**新增** `build_model_graph_spec`，不改 B5F2 纯本地拒绝语义） |
| CI | `pyproject.toml` 新增 **`acceptance`** 依赖组（`langchain` / `IPython`）· `.github/workflows/ci.yml` 在 **Linux x86 全量档（`ubuntu-24.04` 3.11/3.14）**新增安装步与 B25F1 验收步（同一 `if:`；**不改 job 名**） |
| 文档 | `README.md` 最终收口 · `harness/demo/README.md` 标记 diagnostics 已交付 · `harness/proposals/更名与迁移说明.md` 新增 v1 迁移章节 |

**关键研究结论（详见 [research.md](./research.md)）**：

1. **`target.py` 的最终 `messages` 长度 = 4**（Human → AI(tool_call) → ToolMessage → AI 最终答案）；
   `SystemMessage` 只进入模型输入、**不进入状态**（`MessagesState.messages` 用 `operator.add`）。
   ⇒ 简报 / **立项书 §4.2 S4 / §9.2** 的「3（System + AI + Tool）」是三点投影，**不得**作为长度断言；
   立项书已事实性更正为 **4**（2026-11-25 发起者确认）。
2. **fake 注入必须发生在 `target.py` 导入期之前**：脚本在 `target.py:23` 解析
   `from langchain.chat_models import init_chat_model`，`target.py:26-29` 立即调用。
   ⇒ 同进程用 `runpy.run_path()` 前先猴补；子进程用临时 `sitecustomize.py`。
3. **零出站归因以 G27 为权威**：`_gatekit` 的「第一个非标准库帧」规则（裁定 19）
   比「栈里出现 `freegraph`」更准确，可避免用户节点经框架调用被误判为框架出站。
   ⇒ B25F1 新探针复用 `_gatekit`；demo 内联实现**对齐同一规则**，仍只用标准库。
4. **断网等价性已有 OS 级载体**：CI 的 G28 已在 `unshare --net --map-root-user` 下跑全量
   `tests/`。B25F1 只需补**进程内层**，并确保新测试在断网下可跑；真实模型轮是**人工脚本**，
   **不进入** `tests/`（避免 G28 / G27 误伤）。
5. **B5F2 的模型工厂钩子只能「新增入口」而不能「放宽旧入口」**：`spec_builder.py:128-131`
   与 `test_differential.py:111-119` 明确「纯本地规格的 `model_factory` 非空 ⇒ 显式失败」。
   ⇒ B25F1 新增 `build_model_graph_spec(...)`（显式 `model_factory=`）承载**模型形状**规格；
   **不改** `build_graph_spec` 的纯本地拒绝语义，B5F2 的既有测试仍绿。
6. **CI 依赖组**：`target.py` 自带 `langchain.*`，fake 轮需要 `langchain` 与 `IPython`。
   ⇒ 新增 **`acceptance`** 依赖组（PEP 735，不进 `Requires-Dist`）；只在 **Linux x86 全量档（`ubuntu-24.04` 3.11/3.14）**安装，
   其余档 `importorskip` ⇒ skip（非失败）。G21 / G23 只扫描发行依赖，不受影响。
7. **`target.py` 双重基线**：SHA-256 作为内容真值（离线可判）；`origin/main` diff 作为历史真值。
   CI 的 `actions/checkout` 需 `fetch-depth: 0`；浅克隆 / 无基线 ref 时**显式跳过并登记环境偏离**，
   保留 SHA-256 断言，**MUST NOT** 静默通过。
8. **真实轮两段式**：固定脚本段（A2 / 零出站 / PNG）与专用探针段（trace / OTLP / checkpoint /
   时间旅行）分离；后者复用 `B15F1 / B16F1 / B20F1 / B20F2 / B21F1` 已验证的 API 形态与
   一键验收脚本的构造方式，但**不替代**它们的一键验收。

---

## Technical Context

**Language/Version**: Python **≥ 3.11**（与 `requires-python` 一致；本机 `.venv` 为 3.11）。

**Primary Dependencies**:
- 运行时：**零第三方依赖**（`dependencies = []`；本 feature 不改）。
- 唯一 extra：`[otlp]`（本 feature 只在真实轮探针中使用，**不改元数据**）。
- 测试 / 验收（**不进发行包**）：
  - `dev`：`pytest` / `packaging`（既有）。
  - `differential`：`langgraph==1.2.11`（既有）。
  - **新增 `acceptance`**：`langchain`（v1，固定脚本自身依赖）+ `IPython`（固定脚本
    `from IPython.display import ...` 自身依赖）；可选复用 `langgraph==1.2.11`。
  - `[otlp]` 依赖用于真实轮 OTLP 探针（已由 CI 的 extras 预验证步骤安装）。

**Storage**:
- **无仓库内持久化**。探针使用临时目录：
  - `FileTraceStore(directory=tmp_path)` → `trace-<run_id>.jsonl`
  - `SqliteTraceStore(database=tmp_path/"traces.sqlite3")`
  - `SqliteSaver.from_conn_string(tmp_path/"checkpoints.sqlite3")` / `:memory:`
- 人工轮证据写入 `harness/verification/B25F1/` 的记录文件（Markdown），不写入 `src/`。

**Testing**:
- 既有测试套件：`pytest tests/`（G27 全程监测；G28 Linux 断网全量）。
- **新增 / 修改**：
  - `tests/runtime/test_b25f1_target_fake.py`（A1 / 固定断言点 / PNG / 框架出站 = 0）
  - `tests/runtime/test_b25f1_target_guard.py`（SHA-256 + 基线 ref diff）
  - `tests/runtime/test_b25f1_diagnostics.py`（`diagnostics.py` 退出码 0 + 三组标记）
  - `tests/runtime/test_b25f1_offline_equivalence.py`（进程内断网核心用例全绿）
  - `tests/runtime/test_b25f1_zero_egress.py`（框架 0 / 用户出站任意目标、不判失败、不设白名单）
  - `tests/runtime/test_b25f1_docs_guard.py`（迁移说明三类 + Y-01；README 绝对 `COMPAT.md` 链接、无完整矩阵）
  - `tests/runtime/test_b25f1_acceptance.py`（`harness/verification/B25F1/acceptance.py --skip-real`；exit 2 ⇒ skip）
  - `tests/runtime/test_b25f1_manual_record_guard.py`（SC-004 自动文档守卫；常驻 CI 在记录未就绪 / 仅有环境偏离时 skip；T052 的严格模式仅在发布 / 人工门禁执行）
  - `tests/differential/test_b25f1_final_acceptance.py`（`B25F1-D-01…D-03`；上游缺席 skip）
  - `tests/differential/test_b25f1_model_factory.py`（模型形状规格 + 纯本地拒绝语义不变）
  - **修改** `tests/differential/spec_builder.py`（新增 `build_model_graph_spec`）
  - **修改** `tests/runtime/conftest.py`（新增 B25F1 专用 fake 注入 fixture；非 autouse）
- 验收脚本：`harness/demo/acceptance.py` · `harness/demo/diagnostics.py` ·
  `harness/verification/B25F1/{acceptance,fake_round,real_round}.py`。
- **两个 `acceptance.py` 的职责（MUST 用全路径）**：
  - `harness/demo/acceptance.py` = **四组验收脚本**（`graph_core` / `agent_loop` / `visualization` / `diagnostics`）的**编排器**（A4；自身检查计入退出码）；
  - `harness/verification/B25F1/acceptance.py` = **B25F1 一键验收**（A1/A3/A4/A5；
    `--real` 跑 A2；`--skip-real` 供 CI）；**MUST NOT** 用裸 `acceptance.py` 指代。

**Target Platform**: Linux / macOS / Windows · CPython 3.11+；**OS 级断网**仅 Linux
（复用 G28）；真实模型轮为人工、单次、环境显式配置。

**Project Type**: library（运行时）+ verification harness（交付 / 验收单元）。

**Performance Goals**: **N/A**（不设墙钟预算）。真实轮限制为**两个段、少量模型调用**；
诊断脚本无外部调用。

**Constraints**（主要来自 spec）：

| 约束 | spec 条目 |
|---|---|
| fake 注入不改 `target.py`；与路由函数正交 | FR-001 / FR-020 · H-1 |
| fake 固定 2 轮序列 + `tool_calls` | FR-002 |
| 固定断言点：`messages == 4` · `llm_calls == 2` · 工具结果 `== 7` · 完整状态两键 | FR-003 · A1 |
| 零出站只观测不阻断；框架 0；用户出站不判失败、不设白名单 | FR-004 · SC-002 · A3 |
| 断网等价性：进程内必做 + OS 级条件增强 | FR-005 |
| `diagnostics.py` 纳入编排 | FR-006 |
| 退出码 0/1/2 可区分 | FR-007 |
| 人工记录五要素 + 三附件 | FR-008 · SC-004 · A2 |
| 迁移说明三类 + Y-01 | FR-009 · SC-005 |
| README 绝对 `COMPAT.md` 链接、不复制矩阵 | FR-010 · SC-005 |
| 双重基线 | FR-011 · A5 |
| 真实轮两段式 + 实际输出 + 环境偏离 | FR-012 |
| B20F1 / B20F2 trace 实测 | FR-013 |
| B21F1 OTLP 实测 | FR-014 |
| B15F1 / B16F1 checkpoint + 时间旅行 | FR-015 |
| B23F1 PNG 实测 | FR-016 |
| B24F1 发行产物 + Y-01 | FR-017 |
| B5F2 / B7F1 模型工厂 + 上游差分跑比对 | FR-018 · SC-006 |
| B14F1 发布前人工验收清单 | FR-019 |
| 依赖红线 + 反向断言 | FR-020 |
| 清空 `LANGSMITH_*` | FR-021 |
| 不新增运行时改动 / 门禁编号 | FR-022 |

> **无未决澄清**：spec 的 Clarifications（17 条）已收敛全部功能决策；本 plan 只落实现方法、
> 证据与验收。**无未决澄清。**

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 宪法条款 | 门禁化落点 | 状态 |
|---|---|---|
| 原则 I（零 LangSmith / 零出站 / 零环境变量） | 框架出站 = 0；`LANGSMITH_*` 清空；用户出站只记录；真实轮的两段式证据 | 通过 |
| 原则 II（零 LangChain · 状态语义等价） | `src/freegraph/` 零改动；`langchain` / `IPython` 仅在 `acceptance` 测试组；运行时 `sys.modules` 反向断言 | 通过（测试侧依赖不进 `Requires-Dist`） |
| 原则 III（验收契约优先 · `target.py` 只读） | `target.py` 零改动；SHA-256 + 基线 ref diff 双重基线 | 通过 |
| 原则 IV（可诊断性 · 可视化不阻断） | 新增 `diagnostics.py`（trace / checkpoint / 时间旅行）；PNG 实测记录 | 通过 |
| 原则 V（人工验收） | 真实模型轮两段式 + 五要素记录 + 三附件；**无真实轮不得宣布完成** | 通过（人工门禁） |
| 原则 VI（规格驱动 · 判据级覆盖） | FR-001…FR-022 / SC-001…SC-006 / A1–A5；tasks 将双向追溯；人工记录守卫 | 通过 |
| 原则 VII（职责边界 · 不扩内核） | 不新增契约 / 运行时符号；`Store` / 子图 / async / Postgres 仍不做 | 通过 |
| 原则 VIII（证据与术语） | 记录中的事实带来源；既有记录不回改；Y-01 只记录 | 通过 |
| 原则 IX（许可证 / 商标） | 不新增运行时依赖；测试组不进发行包；README 无品牌资产 | 通过 |
| 原则 X（文档合规 / 署名头） | README / 迁移说明 / 验收记录；所有新 `.py` 带署名头（G30） | 通过 |
| 原则 XI（上游优先） | `langgraph==1.2.11`；`B25F1-D-01…D-04`；Y-01 保留；**零运行时改动** | 通过 |
| 原则 XII（最优设计 · 零重复载体） | 不复制 `COMPAT.md`；复用 `_gatekit` 归因而非另写一套；复用既有 G28 | 通过 |
| 立项书 ARCH-1 / ARCH-2 / ARCH-3 | 无跨层 import / 顶层惰性 / 运行时语义变更 | 通过（零改动） |
| 质量门禁 3（`target.py` 原样可跑） | 双重基线 + fake 轮原样执行 | 通过（本 feature 兑现） |
| 质量门禁 4（CI fake 轮 + 零出站） | fake 轮 CI + 框架出站 = 0 | 通过（本 feature 兑现） |
| 质量门禁 5（人工真实模型轮） | 真实模型轮两段式 + 人工记录 | 通过（本 feature 兑现） |
| G22 / G27 / G28 | 不新增门禁编号；新测试在 G27 监测下无框架出站；真实轮脚本不进 `tests/`，G28 不受影响 | 通过 |
| 发布门禁（Release Gate） | 本 feature 的产物是**仓库文档 / 验收材料**，不进发行包；纯度门禁不变 | 通过 |

### Complexity Tracking

| 复杂点 | 为何需要 | 更简单的替代为何不可行 |
|---|---|---|
| **新增 `acceptance` 依赖组** | `target.py` 自带 `langchain.*` 与 `IPython`；fake 轮必须原样跑脚本 | 把 `langchain` 加入运行时依赖 ⇒ 直接违反零依赖承诺；不装则 fake 轮无法执行 |
| **双重基线** | 只比 `git diff HEAD` 检测不到已提交篡改（spec A5） | 只用 SHA-256 可行但无法证明「历史基线未漂移」；只用 git 基线在浅克隆 / 本地不可用 |
| **B5F2 新增入口而非放宽旧入口** | B5F2 的纯本地规格必须继续拒绝非空 `model_factory` | 直接放宽 `validate_graph_spec` ⇒ B5F2 的 `test_a_non_empty_model_factory_is_an_explicit_failure` 必红，且纯本地契约被削弱 |
| **真实轮两段式** | 固定脚本不能猴补 `compile` / `invoke`（避免「表面没改」争议）；观测 / 持久化需要额外图实例 | 全塞进固定脚本 ⇒ 需要猴补固定脚本的编译 / 调用；每组件独立真实调用 ⇒ 成本高且证据碎片化 |
| **零出站归因复用 `_gatekit`** | G27 已锁定「第一个非标准库帧」规则；另写一套会与门禁漂移 | demo 内联实现继续用「栈含 freegraph」⇒ 用户经框架调用会被误判为框架出站 |
| **真实轮 OTLP 用 `exporter=` 记录型 exporter** | 人工环境不一定有 OTLP 后端；`endpoint=` 需本地接收端 | 强制要求运行后端 ⇒ 人工轮不可复现；只写「符合预期」⇒ 违反证据门禁 |

### 质量门禁偏离

**无新增偏离**。本 feature 是 **B20F1 / B20F2 / B21F1 / B24F1 的质量门禁 5 真实模型轮承接方**；
本 plan 将用两段式真实轮与人工记录**关闭**这些偏离（不是再次登记偏离）。
正式闭合文字 MUST 落 `harness/verification/B25F1/manual-verification.md`，并**引用**既有
B14F1 / B15F1 / B16F1 / B20F1 / B20F2 / B21F1 / B23F1 / B24F1 的记录（**不回改**）。

---

## Project Structure

### Documentation (this feature)

```text
specs/b25f1-final-acceptance/
├── plan.md                               # 本文件
├── research.md                           # Phase 0：决策与证据
├── data-model.md                         # Phase 1：实体 / 校验规则
├── quickstart.md                         # Phase 1：可执行验收手册
├── contracts/
│   ├── fake-injection-contract.md        # fake 序列 / 注入时机 / 正交性 / 断言
│   ├── target-baseline-contract.md       # SHA-256 + 基线 ref diff
│   ├── acceptance-egress-contract.md     # 退出码 / 编排 / 零出站 / 记录 / 环境偏离
│   ├── diagnostics-contract.md           # trace / checkpoint / 时间旅行用例
│   └── docs-migration-contract.md        # 迁移说明 / README / COMPAT 指针
└── checklists/requirements.md            # /speckit.specify 产出（已存在）
```

### Source Code / Repository Layout

```text
harness/
├── demo/
│   ├── acceptance.py                     # 修改：diagnostics 组 / target fake 组 / LANGSMITH_* 清理 / 记录模板
│   ├── diagnostics.py                    # 新增：trace / checkpoint / 时间旅行
│   ├── README.md                         # 修改：标记 diagnostics 已交付；补双跑 / 上游差分跑说明
│   └── target.py                         # **零改动**（只读基准）
├── proposals/
│   └── 更名与迁移说明.md                  # 修改：新增 v1 迁移章节（三类 + Y-01 + COMPAT 链接）
└── verification/
    └── B25F1/
        ├── acceptance.py                 # 新增：A1/A3/A4/A5 自动；--real 跑 A2
        ├── fake_model.py                 # 新增：FakeModel + install()
        ├── fake_round.py                 # 新增：同进程 fake 轮 + 外部 sitecustomize 等价轮
        ├── real_round.py                 # 新增：真实模型两段式探针
        └── manual-verification.md        # 新增：五要素 + 三附件（人工填写 / --record 生成草稿）

README.md                                 # 修改：快速上手 + 三条承诺 + 能力表 + 绝对 COMPAT 链接
COMPAT.md                                 # 只校验（Y-01 保留；不复制到 README）
pyproject.toml                            # 修改：新增 acceptance 依赖组（PEP 735 · 不进发行包）
.github/workflows/ci.yml                  # 修改：checkout fetch-depth: 0；安装 acceptance 组；B25F1 验收步

tests/
├── conftest.py                           # 不改（全局诊断通道）
├── runtime/
│   ├── conftest.py                       # 修改：新增 B25F1 fake 注入 fixture（非 autouse）
│   ├── data/b25f1_target_py.sha256       # 新增：target.py 内容真值
│   ├── test_b25f1_target_fake.py         # 新增：A1 + 固定断言点 + PNG + 框架出站
│   ├── test_b25f1_target_guard.py        # 新增：SHA-256 + 基线 ref diff
│   ├── test_b25f1_diagnostics.py         # 新增：diagnostics.py 退出码 / 标记
│   ├── test_b25f1_offline_equivalence.py # 新增：进程内断网核心用例
│   ├── test_b25f1_zero_egress.py         # 新增：框架 0 / 用户出站任意目标
│   ├── test_b25f1_docs_guard.py          # 新增：迁移说明 + README 守卫
│   ├── test_b25f1_acceptance.py          # 新增：B25F1 一键验收 --skip-real（exit 2 ⇒ skip）
│   └── test_b25f1_manual_record_guard.py # 新增：SC-004 自动文档守卫（记录未就绪 skip）
└── differential/
    ├── spec_builder.py                   # 修改：新增 build_model_graph_spec（不改纯本地拒绝）
    ├── _b25f1_model_factory.py           # 新增：差分用 fake 模型工厂
    ├── test_b25f1_final_acceptance.py    # 新增：B25F1-D-01…D-03（D-04 在 model factory 测试）
    └── test_b25f1_model_factory.py       # 新增：模型形状规格 + 纯本地拒绝语义不变
```

**Structure Decision**：沿用既有单项目 / 库布局。本 feature **不新增 `src/` 文件**；
新增的是验收脚本、测试、CI 接线与文档。`harness/demo/` 保持「验收脚本 + 只读基准」定位；
B25F1 的专用探针放在 `harness/verification/B25F1/`，不污染 demo 的零依赖脚本集。

---

## Phase 0 · Research（摘要）

完整决策与证据见 [research.md](./research.md)。核心结论：

| 决策 | 结论 |
|---|---|
| **D-01 fake 注入机制** | 同进程：`runpy.run_path` 前猴补 `langchain.chat_models.init_chat_model`；子进程：临时 `sitecustomize.py` + `PYTHONPATH`。两条路径都**不改 `target.py`** |
| **D-02 固定断言点** | `messages == 4`（System 不进入状态）、`llm_calls == 2`、工具结果 `== 7`（**归一为 int**；`ToolMessage.content` 实测为 `"7"`）、完整状态含两键 |
| **D-03 零出站归因** | 复用 G27 的 `_gatekit`「第一个非标准库帧」；demo 内联 `EgressProbe` 对齐同一规则；只观测不阻断 |
| **D-04 双重基线** | `tests/runtime/data/b25f1_target_py.sha256` + 基线 ref（默认 `origin/main`，可由 `B25F1_BASELINE_REF` 覆盖）；基线不可用 ⇒ 显式 skip / 环境偏离，SHA 仍判 |
| **D-05 模型工厂** | 新增 `build_model_graph_spec(..., model_factory=...)`；`build_graph_spec` 的纯本地 `model_factory` 非空 ⇒ 显式失败**保持不变** |
| **D-06 diagnostics** | 三组：trace（JSONL + SQLite + `query()` 过滤）/ checkpoint（`MemorySaver` + `SqliteSaver` + 历史倒序）/ 时间旅行（重放 / 分叉 / 中断组合） |
| **D-07 真实轮两段式** | 固定脚本段（A2 / 零出站 / PNG）+ 专用探针段（trace / OTLP / checkpoint / 时间旅行）；两段均使用**真实模型**；trace 的 File / SQLite 为**两次独立运行**（`RunConfig(thread_id=...)`，捕获 `run_id` / 时间窗）；OTLP 默认使用脚本内定义的 `RecordingSpanExporter`（无网络），可选 `endpoint=` 本地 gRPC 接收端；真实调用少量、证据非空 |
| **D-08 断网等价** | 进程内 socket 禁用（必做）；OS 级复用 G28；真实轮脚本不进 `tests/`，不触发 G28 假红 |
| **D-09 CI 依赖组** | 新增 `acceptance` 组（`langchain` / `IPython`）；仅 **Linux x86 全量档（`ubuntu-24.04` 3.11/3.14）**安装；其余档 `importorskip` |
| **D-10 一键验收 / 记录** | `harness/verification/B25F1/acceptance.py --skip-real` 供 CI；`--real` 跑人工轮；`--record` 生成记录草稿；五要素 + 三附件；**常驻 CI 的文档守卫在记录未收口 / 仅有环境偏离时 skip；T052 严格模式仅在发布 / 人工门禁执行**（宪法 v1.13.0） |
| **D-11 文档** | 迁移说明三类 + Y-01；README 绝对 `COMPAT.md` 链接、不复制矩阵；demo README 标记 diagnostics 已交付 |
| **D-12 证据纪律** | 所有实测输出非空；`json.dumps` / 文件行数 / span 数 / 历史条目计数；环境偏离写明完成与未完成范围 |

**无未决澄清。**

---

## Phase 1 · Design & Contracts

已生成：

- [data-model.md](./data-model.md) —— 固定脚本基线 / fake 注入 / 双跑结果 / 出站记录 /
  验收运行 / 人工记录 / 真实轮证据 / 诊断用例 / 模型工厂规格。
- [contracts/fake-injection-contract.md](./contracts/fake-injection-contract.md) —— fake 序列、
  注入时机、与路由函数正交、外部注入等价、失败语义。
- [contracts/target-baseline-contract.md](./contracts/target-baseline-contract.md) —— SHA-256
  文件格式、基线 ref 解析、双重判定、不可用时的处置。
- [contracts/acceptance-egress-contract.md](./contracts/acceptance-egress-contract.md) ——
  退出码 / 编排顺序 / 零出站监测 / 用户出站口径 / 人工记录 / 环境偏离。
- [contracts/diagnostics-contract.md](./contracts/diagnostics-contract.md) —— trace / checkpoint /
  时间旅行的 API 形态、断言与退出码。
- [contracts/docs-migration-contract.md](./contracts/docs-migration-contract.md) —— 迁移说明三类、
  `Y-01`、README 结构、`COMPAT.md` 绝对链接与「不复制矩阵」。
- [quickstart.md](./quickstart.md) —— fake 轮、固定脚本防御、一键验收、真实轮、断网、依赖断言、
  文档核对、CI 接线。

---

## Post-Design Re-check（Phase 1 后）

| 检查 | 结果 |
|---|---|
| fake 注入在 `target.py` 导入前生效；同进程 / 子进程两条路径均可跑 | 计划验证（`fake_model.install()` + `sitecustomize`） |
| `target.py` 零改动；SHA-256 与基线 ref 双重基线可判定 | 计划验证（`test_b25f1_target_guard.py`） |
| 固定断言点：`messages == 4` / `llm_calls == 2` / 工具结果 `== 7` / 两键 | 计划验证（`test_b25f1_target_fake.py`） |
| fake 必须产生 `tool_calls`，且 `tool_call.id` 与 `ToolMessage.tool_call_id` 对齐 | 计划验证（fake 序列 + 断言） |
| fake 注入与路由函数正交；`should_continue` 仍读最新 state | 计划验证（fake 只替换模型；B8F1 D-5） |
| 框架出站 = 0；用户出站记录、不判失败、不设白名单 | 计划验证（`_gatekit` + demo 内联对齐） |
| 断网等价：进程内全绿；OS 级复用 G28；真实轮不在 `tests/` | 计划验证（`test_b25f1_offline_equivalence.py` + G28） |
| `diagnostics.py` 覆盖 trace / checkpoint / 时间旅行并纳入 `harness/demo/acceptance.py` | 计划验证（`diagnostics` 组 + `test_b25f1_diagnostics.py`） |
| 退出码 0/1/2 在 `harness/demo/acceptance.py` / `harness/verification/B25F1/acceptance.py` / `diagnostics.py` / `fake_round.py` 可区分 | 计划验证（各脚本 `main()` + 测试） |
| 真实轮两段式；`FileTraceStore` / `SqliteTraceStore` / `OtlpExporter` / `SqliteSaver` / 时间旅行证据非空 | 计划验证（`real_round.py` + 人工记录守卫） |
| B15F1 / B16F1 / B20F1 / B20F2 / B21F1 / B23F1 / B24F1 的承接证据逐条齐备 | 计划验证（记录守卫 + 交叉引用） |
| B5F2 模型工厂钩子：模型形状规格可跑；纯本地非空仍失败 | 计划验证（`build_model_graph_spec` + 既有测试保持绿） |
| `B25F1-D-01…D-04` 可执行；上游缺席 skip；不改运行时 | 计划验证（`test_b25f1_final_acceptance.py` + `test_b25f1_model_factory.py`） |
| 人工记录五要素 + 三附件；事实带来源；遗留问题逐条 | 计划验证（记录守卫 + 人工复核） |
| 常驻 CI 的记录守卫在记录未就绪 / 仅有环境偏离时 `skip`；T052 严格模式仅在发布 / 人工门禁执行；T034 / T048 不因未收口记录假红 | 计划验证（T019 / T052；宪法 v1.13.0） |
| 迁移说明三类 + Y-01；README 绝对链接、无完整矩阵 | 计划验证（docs guard + 人工复核） |
| `target.py` 的 PNG 实测（字节数 / 结构 / 框架出站 = 0） | 计划验证（fake 轮捕获 + 真实轮记录） |
| 依赖闭包无 `langsmith` / `langchain*` / `langgraph*`；运行时 `sys.modules` 反向断言 | 计划验证（既有 G21 / G25 + 新记录附件） |
| `LANGSMITH_*` 清空；三轮验收环境记录 | 计划验证（`collect_env` + 子进程 env 清理） |
| 新 `.py` 带署名头；G30 不红 | 计划验证（G30） |
| **Linux x86 全量档**安装 `acceptance` 组且 `harness/verification/B25F1/acceptance.py --skip-real` 绿；其余档 skip；job 名不变 | 计划验证（`.github/workflows/ci.yml`） |
| `src/freegraph/` 零改动；不新增门禁编号 | 计划验证（git diff + 门禁清单） |

---

## 实施阶段（供 `/speckit.tasks` 拆分）

| 阶段 | 目标 | 主要产物 |
|---|---|---|
| **A · 基座** | 固定脚本防御 + 出站归因对齐 + 记录模板 | `b25f1_target_py.sha256` · `test_b25f1_target_guard.py` · `harness/demo/acceptance.py` 的 `EgressProbe` / `collect_env` / 记录模板更新 |
| **B · fake 轮** | A1 + A5 可自动判定 | `fake_model.py` · `fake_round.py` · `test_b25f1_target_fake.py` · `tests/runtime/conftest.py` fixture |
| **C · diagnostics** | trace / checkpoint / 时间旅行 | `harness/demo/diagnostics.py` · `tests/runtime/test_b25f1_diagnostics.py` · `harness/demo/acceptance.py` 纳入 `diagnostics` 组 |
| **D · 一键验收** | A1/A3/A4/A5 + 记录草稿 | `harness/verification/B25F1/acceptance.py` · `test_b25f1_acceptance.py` · `test_b25f1_manual_record_guard.py` |
| **E · 真实轮** | A2 + 承接证据 | `real_round.py` · `manual-verification.md`（两段式证据 / 环境偏离 / 遗留问题） |
| **F · 差分与模型工厂** | `B25F1-D-01…D-04` | `spec_builder.py` 新增入口 · `_b25f1_model_factory.py` · 两个差分测试文件 |
| **G · 文档** | 迁移说明 + README 收口 | `更名与迁移说明.md` · `README.md` · `harness/demo/README.md` |
| **H · CI / 收口** | 自动验收进 CI + 全量回归 | `pyproject.toml`（`acceptance` 组）· `.github/workflows/ci.yml` · 全量 pytest / 门禁 / G27 / G28 |

**依赖顺序**：A → B → C → D → E；F 可与 C/D 并行；G 可与 E 并行；H 最后。

**记录守卫顺序（宪法 v1.13.0）**：`tests/runtime/test_b25f1_manual_record_guard.py` 在记录未收口 /
仅有环境偏离时 `skip`（不判失败，避免永久红 CI）；**T052 的严格模式仅在发布 / 人工门禁执行**，
不在常驻 CI 移除 skip。T034 / T048 的 G28 / 全量 pytest 可在 skip 状态先跑；最终发布判定以
T052（发布门禁）为准。

---

## 风险与缓解

| 风险 | 缓解 |
|---|---|
| `langchain` v1 / `langchain-core` 版本不兼容（本机实测系统环境出现过） | `acceptance` 组用 `uv` 解析并锁定；CI Linux x86 全量档真实安装；其余档 skip |
| `target.py` 的 `IPython.display` 缺失 | `acceptance` 组安装 `IPython`；缺失 ⇒ 退出码 2 / skip（不判断言失败） |
| 真实模型无凭据 / 网络受限 | 两段式；`--real` 可分段执行；环境偏离写明范围；**无真实轮不得宣布完成** |
| 无 OTLP 后端 | 默认 `exporter=` 记录型官方 `SpanExporter`（无网络）；可选 `endpoint=` 本地 gRPC 接收端 |
| 浅克隆 / 无 `origin/main` | SHA-256 仍判；基线 ref 不可用 ⇒ 显式 skip + 环境偏离；CI 用 `fetch-depth: 0` |
| G27 / G28 误伤真实轮 | 真实轮是 `harness/verification/B25F1/real_round.py` 人工脚本，**不进 `tests/`**；新测试离线安全 |
| 用户出站被误判为框架出站 | 复用 G27 的「第一个非标准库帧」；demo 内联对齐；误判即判实现错误 |
| 模型工厂改动导致 B5F2 测试红 | **新增** `build_model_graph_spec`，**不放宽** `build_graph_spec` 的纯本地拒绝 |
| 人工记录被「自动验收通过」冒充 | 记录守卫要求**真实轮实际输出**；B14F1 记录不可回改；环境偏离须写明。**常驻 CI 在记录未就绪 / 仅有环境偏离时保持 skip（T019）；T052 的严格模式仅在发布 / 人工门禁执行**；T034 / T048 的全量套件可在 skip 状态下先跑，最终发布判定以 T052 为准（宪法 v1.13.0） |

---

## 后续

- **`/speckit.tasks`**：把本 plan 拆成可勾选任务（A–H 八阶段；每条 FR / SC / A 判据双向追溯；
  含 fake 轮、diagnostics、双重基线、真实轮两段式、B5F2 模型工厂、迁移说明、README、CI 接线、
  人工记录守卫）。
- **实现顺序建议**：A → B → C → D → E；F 与 G 可并行；H 收口。
- **完成判定**：A1–A5 全成立 + SC-001…SC-006 + 人工记录五要素 / 三附件；**真实模型轮未完成
  不得宣布 v1.0 收口**（原则 V）。

---

## 2026-12-18 v1.0 最终验收扩展（增量计划 · 串行步 29 · post-B30F1）

> **本节性质**：为 spec 增量节 `## 2026-12-18 B25F1 v1.0 最终验收扩展`（H-12…H-24 /
> FR-023…FR-031 / SC-007…SC-011 / A6…A10 / B25F1-D-05/D-06）落实现方法与设计。
> **旧 A–H 阶段表与全部 `[X]` 勾选状态不回退**；增量另立阶段 **I–N**（§I-5）。
> 决策已定（spec Clarifications Session 2026-12-18）：**Q1 = A**（既有 acceptance.py 增量扩展）·
> **Q2 = A**（分层覆盖）· **Q3 = B**（强制增量真实模型轮 · 未跑不通过）· **Q4 = A**（GAP-4 只验
> 运行期可调用面 · 文档 owner = B34F1）。**Q5 = 执行点**（旧记录原样 + 新节追加 · B21F1 §6 先例）。
> **红线继承（FR-030）**：`src/freegraph/` 零改动 · `dependencies == []` · 零新增公开符号 ·
> 零出站 · `target.py` 双重基线零 diff · 零新增正式 G 门禁编号 · 旧判据只增不放宽。

### I-1. 增量 Summary 与交付物

| 交付物 | 语义 | 关键规则 |
|---|---|---|
| **最终面矩阵探针** | `harness/verification/B25F1/final_surface.py`（新模块）：§3.1 计数/冻结面断言 + §3.2/§3.3 同步与 async 关键 API 冒烟 + 边界登记 marker 核对 | 计数以实测值写死：**11 / 52 / 32 / 8 / 8 / 59**；MUST NOT 引用旧值；纯本地断言（不依赖上游）；**边界 marker 锚点（2026-12-18 拍板 A）**：内置 6 条常量核对 `contracts/runtime.py` · `contracts/run_stream.py` · `COMPAT.md` 既有注记（缺失 ⇒ A6 失败） |
| **A6 步骤** | `acceptance.py` 新增 `a6()`：调用 `final_surface.py`（子进程），退出码归并 | DEP/A1–A5 不动；退出码 `0/1/2` 语义不变 |
| **A7 聚合复验** | `acceptance.py` 新增 `a7()`：按清单逐个**子进程**调用既有 per-feature acceptance + 关键差分文件；缺席 = skip、环境受限 = 环境偏离登记 | 消费清单 = spec §5 A7 行（含 B19F1）；MUST NOT 重跑全量 pytest（全量归 CI 既有套件）；单资产超时预算（默认 600 s，可 env 覆盖）；**SKIP 判定（2026-12-18 拍板 A）**：解析 SKIP / 跳过计数记入台账并写入聚合表；通过 = 退出码 0 + 无 FAIL + 总判词 PASS；SKIP 不算失败但 MUST 显式可见 |
| **A8 GAP 闭合** | `acceptance.py` 新增 `a8()` + `harness/verification/B25F1/gap_closure.py`：GAP-1/2/3 关键场景断言（复用既有 acceptance 的构造方式）+ GAP-4 fan-out 5 键可重建 + GAP-5 证据消费与**销账记录草稿** | GAP-5 销账记录写入 manual **增量新节**；不重复上游销账 |
| **A9 证据/文档守卫** | `acceptance.py` 新增 `a9()`：历史化标注在位（spec Status / :19-20 / P-04 / FR-016）+ `docs-migration-contract.md` 修订完成 + 迁移说明 / README stale 条目清零 + COMPAT 机读段 59 行核对 | 守卫扩展落 `tests/runtime/test_b25f1_docs_guard.py`（只增不放宽） |
| **A10 增量真实轮** | **新增** `harness/verification/B25F1/real_round_increment.py`（复用 `real_round.py` 的 env 清理 / 出站夹具 / 记录工具）：四段探针（§I-4 D-16） | **Q3 = B 硬判据**：未跑 ⇒ 增量验收不通过；环境偏离即阻断；`target.py` 零改动；人工/发布档（`--real`），CI `--skip-real` 同 A2 规则 skip；**退出码（2026-12-18 拍板 A）**：`--real` 档 A10 rc=2 ⇒ 整体退出码 **2**（不折叠为 0/PASS · A10 单列特判）；`--skip-real` 不计入判定 |
| **manual 增量新节** | `manual-verification.md` 追加 `## 增量轮（2026-12-18…）`：五要素 + GAP-5 销账记录 + 环境偏离（如有）+ 基线留痕 | **旧节一字不改**（A-10）；守卫 `test_b25f1_manual_record_guard.py` 只增断言 |
| **差分 D-05 / D-06** | **新增** `tests/differential/test_b25f1_final_surface.py`：D-05 冻结守卫 + D-06 fan-out 5 键可重建 | 两者均为纯本地断言（无上游对应物 ⇒ 不适用「上游缺席 skip」；该纪律只适用于引用上游的场景）；D-05 基线 ref 不可用 ⇒ 复用 A5 口径（`B25F1_BASELINE_REF` + 显式环境偏离，快照/计数断言照常） |
| **contracts 修订** | `acceptance-egress-contract.md` §9（A6…A10 步骤契约）· `docs-migration-contract.md`「增量重读」节（旧表 → 现行口径映射） | **增节已在 plan 轮落地**；implement 轮仅执行旧表 stale 行替换（T066）与随 A6…A10 实现核对文字 |
| **文档重读** | `harness/proposals/更名与迁移说明.md` / `README.md` stale 条目（「Store v1 不实现」「子图/async v2」「update_state 不支持 task_id」「占位 PNG」等）grep 实测后同批修订 | FR-028；历史记录正文不改 |
| **COMPAT / 下游接线** | `COMPAT.md` B25F1 行 :53 / 步 29 :114 销账措辞 + 机读段 59 行核对（implement 轮更新）；`harness/features/README.md` + 上游 spec 终验消费注记（只接线）；B34F1 承接注记 | FR-031 / Q4 = A |

### I-2. 增量 Technical Context

- **语言 / 依赖**：不变（Python ≥ 3.11；运行时零依赖；`acceptance` 测试组既有）。
  A6/A7/A8/D-05/D-06 全部**纯标准库 + freegraph 本体**，不新增依赖。
- **计数 / 冻结面（2026-12-18 沙箱实测 · A6 断言基准）**：门面 **11**
  （`freegraph.graph.__all__`）/ 契约层 **52** / runtime **32** / observability **8** /
  persistence **8** / COMPAT 机读段（API 兼容矩阵行）**59**（计数断言
  `tests/contracts/test_b24f1_compat.py:63` · 符号集合 `tests/runtime/test_parse_contract.py`）；
  快照 `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` 一致。
- **消费资产清单（A7 · 全部已存在 · 只读调用）**：
  `harness/verification/{B30F1,B31F1,B27F1,B29F1,B28F1,B35F1,B21F1,B22F1,B23F1,B14F1,B15F1,B16F1,B19F1,B20F1,B20F2,B24F1}/acceptance.py`
  （存在者逐个调用；缺席 = skip 登记）+ `tests/differential/test_b30f1_async_parity.py` 等关键差分。
- **增量约束 → plan 落点**：

| 约束 | spec 条目 | plan 落点 |
|---|---|---|
| 承接扩编落地（H-12…H-24 逐条有动作） | FR-023 | §I-5 阶段 I/J/K 的追溯表 + tasks 双向追溯 |
| 最终面矩阵（计数实测值 · owner + 证据） | FR-024 · SC-007 | `final_surface.py`（阶段 I） |
| GAP-1…5 闭合 + GAP-5 销账 | FR-025 · SC-008 | `gap_closure.py` + manual 新节（阶段 K） |
| 载体扩展（A6…A10 · 0/1/2 · --skip-real · 无新 G） | FR-026 · SC-010 | `acceptance.py` 扩展（阶段 I/J/K/L） |
| 增量真实轮（未跑不通过 · 偏离阻断） | FR-027 · SC-009 | `real_round_increment.py`（阶段 M） |
| 旧口径历史化 + 文档重读 | FR-028 · SC-011 | contracts 修订 + docs guard（阶段 L） |
| v1.0 完整性审计落表 | FR-029 | spec §9 已落表；tasks 加核对任务 |
| 红线继承 | FR-030 | 阶段 N 冻结断言扫描（spec §10 清单） |
| 下游 / COMPAT 义务登记 | FR-031 | 阶段 N 接线 |

- **新增测试 / 脚本文件**：
  - `harness/verification/B25F1/final_surface.py`（新增 · A6 核心）
  - `harness/verification/B25F1/gap_closure.py`（新增 · A8 核心）
  - `harness/verification/B25F1/real_round_increment.py`（新增 · A10 · 不进 `tests/`）
  - `tests/runtime/test_b25f1_final_surface.py`（新增 · A6 模块守卫 + D-05 联动）
  - `tests/differential/test_b25f1_final_surface.py`（新增 · D-05 / D-06）
  - **修改**：`harness/verification/B25F1/acceptance.py`（新增 a6…a10 + STEPS 续接）·
    `tests/runtime/test_b25f1_acceptance.py`（新步骤断言 · 只增）·
    `tests/runtime/test_b25f1_docs_guard.py`（A9 断言 · 只增）·
    `tests/runtime/test_b25f1_manual_record_guard.py`（增量新节断言 · 只增）·
    `harness/verification/B25F1/manual-verification.md`（**追加新节**）·
    `contracts/docs-migration-contract.md`（旧表 stale 行替换 · 增节已在 plan 轮）·
    `harness/proposals/更名与迁移说明.md` / `README.md`（stale 条目 · 实测后修订）
  - **零改动**：`src/freegraph/**` · `harness/demo/target.py` · `harness/demo/acceptance.py`
    （四组编排器职责不变 · Q1 = A）· `COMPAT.md`（implement 轮才动销账行）。
  - **上游 spec 消费注记（2026-12-18 拍板 A）**：其他 feature 的 spec **仅允许追加终验消费注记**
    （T077 · 只增不改判据、不重复销账）——不再列入零改动清单。

### I-3. 增量 Constitution Check

| 宪法条款 | 增量落点 | 状态 |
|---|---|---|
| 原则 I（零出站） | A6–A9 纯本地；A10 真实轮沿用 EgressProbe（框架出站 = 0 · 用户出站记录）；`[otlp]` 缺席 skip | 通过 |
| 原则 II（零 LangChain） | 新脚本只用 `freegraph` + 标准库；async 冒烟用标准库 asyncio + fake/确定性模型 | 通过 |
| 原则 III（`target.py` 只读） | A10 探针另起脚本；A5 双重基线守卫不变 | 通过 |
| 原则 V（人工验收） | **Q3 = B**：A10 为硬判据，未跑 ⇒ 增量验收不通过；环境偏离阻断；旧 A2 签字仅历史 | 通过（人工门禁加严） |
| 原则 VI（判据级追溯） | FR-023…031 / SC-007…011 ↔ tasks 双向追溯；H-12…H-24 逐条落验收动作 | 通过 |
| 原则 VII（职责边界） | 不新增契约条目 / 运行时符号 / 门禁编号；B34F1 判据不提前（Q4 = A） | 通过 |
| 原则 VIII（证据与术语） | manual 旧节不回改（A-10）；实测输出非空；GAP-5 销账带来源 | 通过 |
| 原则 XI（上游优先 · 版本重核实） | 计数以 2026-12-18 实测复核（11/52/32/8/8/59）；`langgraph==1.2.11` 口径不变 | 通过 |
| 原则 XII（最优设计 · 零重复载体） | Q2 = A 分层覆盖：消费既有资产、只补薄矩阵探针；不重写实现级测试 | 通过 |
| v1.11.0（冻结断言扫描） | 阶段 N MUST 沙箱实测复扫 spec §10 清单（计数断言 / 记录守卫 / acceptance 输出 / docs guard） | 通过（任务化） |
| v1.13.0（常驻 CI 与人工门禁） | CI 快速档 = A6…A9（A10 skip 同 A2 规则）；发布门禁按 A10 证据存在性独立阻断 | 通过 |
| v1.14.0（拆分而不删） | 旧 A–H / 旧记录 / 旧契约文字全部保留；增量另立节 / 阶段 / 新文件 | 通过 |
| v1.17.0（`[otlp]` 例外） | A10 OTLP 段用 `[otlp]`（缺席 skip 登记）；用户显式端点不计框架出站 | 通过 |
| v1.18.0（零出站归因） | A10 沿用 G27「第一个非标准库帧」归因 | 通过 |

**无 gate 失败**；无 NEEDS CLARIFICATION（Q1–Q4 已拍板 · Q5 为执行点）。

### I-4. Phase 0 · 增量研究（摘要 · 全文见 [research.md](./research.md) D-13…D-18）

| 决策 | 结论 |
|---|---|
| **D-13 A6 载体形态** | 新模块 `final_surface.py`（可独立跑 / 可被 acceptance 子进程调用）；计数断言 = import 时 `__all__` 长度 + `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` 逐行 + COMPAT 机读段行计数（解析 API 兼容矩阵节 `` | ` `` 起始行）；边界 marker = 内置 6 常量核对 `contracts/runtime.py` / `contracts/run_stream.py` / `COMPAT.md` |
| **D-14 A7 聚合方式** | **子进程逐个调用** per-feature acceptance（隔离崩溃 / 超时）；缺席 skip；**不重跑全量 pytest**；输出聚合表进 STEPS；SKIP 计数记入台账并显式可见（通过 = 退出码 0 + 无 FAIL + 总判词 PASS） |
| **D-15 A8 GAP 判定** | GAP-1/2/3 = `gap_closure.py` 内关键场景断言（构造方式对齐上游 acceptance · fake/确定性）；GAP-4 = fan-out 5 键可重建（D-06 同源逻辑复用）；GAP-5 = 证据消费 + 销账草稿生成 |
| **D-16 A10 探针组织** | 新脚本 `real_round_increment.py`（**不改** `real_round.py` 旧行为）；四段：① 子图 × 真实模型 ② Store（`SqliteStore` 真实 db 文件 + `InMemoryStore`）③ OTLP × 真实轮（`exporter=` 记录型 · 可选 `endpoint=`）④ 节点策略（retry / timeout）× 真实模型组合；模型无关能力引用上游「不适用」登记（spec §5.1 第 3 条） |
| **D-17 D-05/D-06 落点** | `tests/differential/test_b25f1_final_surface.py`；两者为**纯本地断言**（无上游对应物）⇒「上游缺席 skip」纪律不适用；D-05 兼作冻结守卫 |
| **D-18 旧口径重读方法** | grep 实测 stale 条目（`Store` 不实现 / 子图/async v2 / `task_id` 不支持 / 占位 PNG / `goto` 归 v2 措辞）→ 按 docs-migration-contract「增量重读」映射表逐条修订；历史记录正文不改；A9 守卫核对 |

### I-5. 实施阶段增量（I–N · 供 `/speckit.tasks` 拆分 · 旧 A–H 不动）

| 阶段 | 目标 | 主要产物 | 依赖 |
|---|---|---|---|
| **I · 冻结面矩阵** | A6 核心 + SC-007 | `final_surface.py` · `tests/runtime/test_b25f1_final_surface.py` · `tests/differential/test_b25f1_final_surface.py`（D-05） | — |
| **J · 聚合复验** | A7 | `acceptance.py::a7()` + 消费清单表 | I（步骤序） |
| **K · GAP 闭合** | A8 + SC-008 + D-06 | `gap_closure.py` · `acceptance.py::a8()` · D-06 断言 | I |
| **L · 文档 / 契约重读** | A9 + FR-028 + SC-011 | contracts 两文件增节 · 迁移说明 / README stale 修订 · docs guard 扩展 | 可与 I/J/K 并行 |
| **M · 增量真实轮** | A10 + SC-009（**硬判据**） | `real_round_increment.py` · manual 增量新节（含 GAP-5 销账记录）· manual guard 扩展 | I（复用矩阵构造）· K（销账记录） |
| **N · 收口** | FR-029/030/031 + 全量回归 | 冻结断言扫描（spec §10 清单沙箱实测）· COMPAT 销账行更新（implement 轮）· `harness/features/README.md` + 上游 spec 消费注记 + B34F1 接线 · 全量 pytest / G27 / G28 / G30 | J/K/L/M |

**依赖顺序**：I → (J ∥ K ∥ L) → M → N。**记录守卫顺序**（v1.13.0）：manual 增量新节未收口时
`test_b25f1_manual_record_guard.py` 对**新节**的严格断言 skip（旧节断言保持）；A10 未跑 ⇒
**增量验收不通过**（发布判定 · 非常驻 CI 红）。

### I-6. Post-Design Re-check（增量）

| 检查 | 结果 |
|---|---|
| A6…A10 落在既有 `acceptance.py`；DEP/A1–A5 与退出码 `0/1/2` 不变 | 设计验证（§I-1 + `test_b25f1_acceptance.py` 只增断言） |
| CI `--skip-real` 快速档可跑（A10 同 A2 规则 skip · 无永久红 CI） | 设计验证（v1.13.0 · §I-5 阶段 N） |
| 计数断言用 2026-12-18 实测值（11/52/32/8/8/59）而非旧值 | 设计验证（D-13 + FR-024） |
| GAP-1…5 逐条有 owner / 证据 / 复验动作；GAP-5 销账 = 本 feature；不重复上游销账 | 设计验证（D-15 + spec §4 表） |
| GAP-4 只验运行期证据；不写 B34F1 文档判据 | 设计验证（Q4 = A · spec §4） |
| A10 未跑 ⇒ 增量验收不通过；环境偏离阻断；旧 A2 签字不回改 | 设计验证（FR-027 + A-10 + manual 追加节） |
| `target.py` / `src/freegraph/` / `harness/demo/acceptance.py` 零改动 | 设计验证（A5 守卫 + git diff + 冻结扫描） |
| 零新增 G 门禁编号；零新增公开符号；`dependencies == []` | 设计验证（DEP 步骤 + 快照守卫） |
| 旧口径零现行冲突（Status / :19-20 / P-04 / FR-016 / contracts / 迁移说明 / README） | 设计验证（A9 + docs guard + grep 实测清单） |
| 冻结断言扫描清单沙箱实测（v1.11.0） | 任务化（阶段 N · spec §10） |

### I-7. 风险与缓解（增量）

| 风险 | 缓解 |
|---|---|
| A7 聚合复验耗时过长（十几个 acceptance 串行） | 子进程 + 单资产超时预算；缺席 skip；聚合表只记摘要；CI 快速档可选 `--a7-lite`（仅关键资产：B30F1/B31F1/B27F1/B29F1/B35F1）——具体档位 tasks 定 |
| 上游 acceptance 脚本接口漂移（参数 / 退出码不一致） | A7 以「退出码 + 输出含 PASS 标记」双判据；不一致 = 登记偏差而非静默通过；implement 轮实测后修清单 |
| A10 真实轮凭据不可得 ⇒ 增量验收卡死 | 这是 Q3 = B 的**预期行为**（不得偷懒）；环境偏离如实登记（已完成 / 未完成范围）；`--real` 档 A10 rc=2 ⇒ 整体退出码 2（不折叠为 0/PASS · 2026-12-18 拍板 A）；fake 档（`--skip-real` · A6…A9）仍可独立绿，用于开发迭代 |
| 计数断言把快照文件当唯一真值（快照本身过期） | A6 同时断言 `__all__` 运行时长度 == 快照行数 == spec 实测值（三方一致） |
| manual 新节追加破坏旧节守卫 | guard 测试只增断言；旧节断言逐字保留；追加后全量跑 guard |
| COMPAT 机读段 59 行计数脆弱（表格格式变化） | D-13 解析规则写死（API 兼容矩阵节内 `` | ` `` 起始行）；格式变化 ⇒ 显式失败提醒重核（不静默） |
| B34F1 提前返工（文档判据被误拉入终验） | Q4 = A 已钉死；A9 守卫含「B25F1 产物不含 B34F1 文档判据」核对 |

### I-8. 后续

- **`/speckit.tasks`**：按 §I-5 阶段 I–N 增量拆分（**旧任务 `[X]` 不回退**；新任务另立阶段）；
  FR-023…031 / SC-007…011 / H-12…H-24 / A6…A10 / D-05/D-06 双向追溯。
- **完成判定（增量）**：A6…A9 全绿（CI 快速档）+ **A10 真实轮证据齐备**（人工/发布档）+
  SC-007…SC-011 全成立 + manual 增量新节签署（含 GAP-5 销账）⇒ 方可宣布 **v1.0 终验闭合**；
  随后才进入步 30 B34F1（文档 / 示例）。
