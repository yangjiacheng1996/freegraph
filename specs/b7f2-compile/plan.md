# Implementation Plan: B7F2 · `compile()` → `CompiledGraph`

**Branch**: `b7f2-compile` | **Date**: 2026-11-16 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/b7f2-compile/spec.md`
（含 2026-11-16 澄清轮：13 条设计裁定 + 5 条上游自查补记 S-1…S-5 + 1 条用户裁定
「`store=` 发恰好 1 条 warning」= 裁定 14）

> **本 plan 的唯一权威输入 = `spec.md`**。本 plan 只承接 spec；若两者不一致，以 spec 为准并回修本 plan。
> 本 feature **不破**任何既有公开契约面（spec「破冻结面的回溯修订清单」只有 2 处**测试口径**更新
> + 1 处**已登记的实现落点修正**，见 R-1 / R-2 / R-3 / DD-02）。

---

## Summary

交付 `compile()`：把 B6F1 构建器产出的 `_BuilderSpec` **适配**为 L2 的 `GraphSpec`
（节点任务规格 + 触发依赖 + 通道表含路由通道），并把**条件边分支规格**与**可插拔能力注入项**
挂到一个满足 L1 `CompiledGraph` 协议的**编译产物**上；编译期完成**静态校验**（14 项 MUST 查 /
7 项 MUST NOT 查），未就绪的能力面 6 方法抛显式 `NotImplementedError`。

**核心判据**（spec §6 A1–A3 · SC-001 / SC-002 / SC-003）：

1. `compile()` **无参可调用**，返回非空编译产物；
2. `compile(checkpointer=None, store=None)` **不抛** `TypeError`；
3. 编译期 3 类错误（边目标不存在 / 条件边源不存在 / 条件边目标不存在）各一例被捕获。

**技术路线**：

| 关注点 | 落法 |
|---|---|
| **公开 API** | `StateGraph.compile` 签名**逐字不变**（B2F2 快照）；`freegraph.graph` 仍恰 7 个导出符号 |
| **产物落点** | 实现类 `CompiledGraph` 与构建器**同模块** `src/freegraph/_stategraph.py`（L3 **单文件**注册条目 ⇒ 见 DD-02 / R-11） |
| **产物持有** | 私有：`_spec`（`GraphSpec`）/ `_builder_spec`（完整 `_BuilderSpec`）/ `_conditional_edges`（plain mapping）· 公开：`checkpointer` / `store` / `cache` / `debug` / `name` / `transformers` / `interrupt_before_nodes` / `interrupt_after_nodes`（注入项同款见 E-31；`transformers` 命名见 **X-12**） |
| **图规格适配** | `parse_state_schema` + `build_channels` 已在 `_build_spec()` 内完成 ⇒ 本层**只做 END 过滤 + 组装**；**MUST NOT** 重解析 schema / 重造节点边表 / 另立第三套形态 |
| **`END` 过滤** | 只过滤**单源键**（`str`）的 `END` 目标；过滤后目标元组为空的源键**整体移除**；多源键原样保留 ⇒ 交 `GraphSpec` **V-16** 失败（B6F1 D-1） |
| **校验** | 构造 `GraphSpec` **即**校验（V-1 / V-2 / V-3 / V-14 / V-16 / V-22…V-25）+ 构建器 `_build_spec()` 的构建期末校验 ⇒ 全部落在 `compile()` 调用点；**不**做可达性 / 环 / 路由返回值检查 |
| **静态断点** | `compile` 入口只做**容器形态门**（`None` / `str` / `list`；`str` 原样透传；其余 ⇒ `TypeError` V-22 家族）；元素级与裸字符串失败信号由 `GraphSpec` 归一函数**逐字**产出（B13F1 D-1 / D-2） |
| **注入项** | 全部**接受 + 记录**，不做类型校验；`store=` 非 `None` ⇒ **恰好 1 条** `warnings.warn`（裁定 14）；其余只记录 + 文档写明 |
| **条件边** | `_BuilderSpec.conditional_edges` → `dict[str, tuple[dict[str, Any], ...]]`（B6F1 D-2 形状逐字）；`GraphSpec.conditional_edges` **恒空**（填了即 V-8 失败） |
| **能力面** | 6 方法**全部存在**；本 feature **全部**抛内置 `NotImplementedError`（消息点名 B7F3 / B8F2 / B22F1 / B15F1×2 / B16F1） |
| **多次编译** | 每次 `_build_spec()` 取新快照 ⇒ 产物彼此独立；不设 `compiled` 标志、不发「已编译后改图」提示（B6F1 裁定） |
| **可验证出口** | facade 编译测试 + 差分 `D-75…D-91` + `harness/verification/B7F2/acceptance.py` + 五段式人工验证 |

**范围边界**：本 feature 是 **MVP 六项最小交付集的第 2 项**，只交付「编译」环节。
`target.py` 端到端仍需 **B7F3（invoke）+ B8F1（路由）+ B22F1 / B23F1（图导出）**；
本 feature **MUST NOT** 声称 `target.py` 已跑通。

---

## Technical Context

**Language/Version**: Python **>= 3.11**（仓库既有口径；禁用 `TypeAliasType` / `override` /
`ReadOnly` / `TypeIs` / PEP 695 `type` 语句）。本 feature 只使用标准库
`typing` / `collections.abc` / `dataclasses` / `warnings`。

**Primary Dependencies**: **零第三方运行时依赖**（`dependencies = []`）⇒ 不新增依赖；
`langgraph 1.2.11` 只作为开发 / 测试侧差分依赖（上游缺席即 `skip`）。

**Storage**: N/A。无持久化、无文件 I/O、无网络。（`checkpointer` / `store` 只**持有**不**使用**。）

**Testing**: `pytest`（既有基线 + 新增 `tests/facade/test_compiled_graph.py` 等）· 差分探针
`tests/differential/parity_probe.py`（新增 compile-only 场景 `D-75…D-91`）· 一键验收
`harness/verification/B7F2/acceptance.py`。

**Target Platform**: Linux / macOS / Windows（纯同步，无 POSIX-only 依赖）。

**Project Type**: library（图运行时内核 · 图定义层 L3）。

**Performance Goals**:
- 编译期只做**线性**适配（节点 / 边 / 通道 / 条件边各一遍）+ 一次 `GraphSpec` 构造校验；
- 不引入热路径开销；不在 `compile()` 内做任何 schema 重解析；
- 本 feature 无运行期性能判据（不执行任何节点）。

**Constraints**:
- 零 `langsmith` / `langchain*` / `langgraph*` 运行时 import；零环境变量；零出站 / 零文件 I/O；
- **ARCH-1**：L3 只依赖 L1 / L2；**L3 内部禁止横向 import**（G25 同层规则 · L2–L5 禁同层）
  ⇒ 编译产物**必须**与构建器同模块（DD-02 / R-11）；
- `freegraph.graph` 仍恰 7 个导出符号；`StateGraph` 公开签名快照**逐字节不变**；
- 不新增 L1 符号 / 契约条目（active = C1–C24 + C26–C27；C25 已作废） / 门禁编号 G1–G30；
- `harness/demo/target.py` **只读**；
- 新源码 / 测试带署名头（G5 / G19 / G30）。

**Scale/Scope**: 立项书 §5.2 = **1,200 行**（实现约 640 / 测试约 560）· **3 人日**。
实际规模以 `/speckit.tasks` 的任务条数为准；本 feature 不单方面改上位文档数字。

**改动面**：

| # | 文件 | 动作 | 说明 |
|---|---|---|---|
| 1 | `src/freegraph/_stategraph.py` | **改（主体）** | 实现 `compile()`；新增 `CompiledGraph` 类（L3 私有；**L1 协议导入改为别名 `CompiledGraphProtocol`** 以避免同名影子化）；END 过滤 / `GraphSpec` 组装 / 条件边 plain mapping / 静态断点容器门 / 注入项记录与 `store` 告警 |
| 2 | `src/freegraph/graph.py` | **改（docstring only）** | 更新「`compile()` 仍抛 `NotImplementedError`（归 B7F2）」的过时说明；**导出面不变** |
| 3 | `README.md` | **改（事实性措辞）** | `StateGraph` 行的「`compile` 待 B7F2」改为「`compile` 已交付（B7F2）；`invoke` 待 B7F3」；`Store` 行补「v1 不支持（`compile(store=...)` 只接受并警告）」 |
| 4 | `tests/facade/test_facade.py` | **改（拆分不删）** | `TestNotWired` 拆为「compile 已接线」+「其余 5 个构建方法仍未交付」；`vars(graph)` 断言保留（compile 不改构建器状态）；**把 4 处 compile 桩断言替换为反面断言（不删除）**：`test_not_wired_compile_reports_b7f2` / `test_not_wired_compile_does_not_return_an_executable` / `test_not_wired_methods_produce_no_real_semantics` / `test_not_wired_method_raises_not_implemented[compile]` |
| 5 | `tests/facade/_gatesupport.py` | **零改动** | 本 feature **不新增源文件** ⇒ `FACADE_MODULES` / `SIGNED_SOURCE_FILES` 无需同步 |
| 6 | `tests/facade/test_compiled_graph.py` | **新增** | 产物能力面 / 注入项可读 / `store` 警告 / 快照独立 / 私有字段冻结名 / 不执行用户函数 |
| 7 | `tests/facade/test_compile_validation.py` | **新增** | 编译期 14 项检查清单逐项 + 7 项不检查项的反向断言（尤其动态路由编译成功） |
| 8 | `tests/facade/test_compile_interrupt.py` | **新增** | 静态断点 6 种形态 + 失败信号逐字同款 + `"*"` 展开 + 编译期可达性 |
| 9 | `tests/facade/_compiled_support.py` | **新增** | 编译测试共享夹具（复用 `_builder_support` 的 schema / 节点替身 / `CallCounter`） |
| 10 | `tests/differential/parity_probe.py` | **改** | 新增 compile-only 场景模型 + `D-75…D-91`，接入 `run_all()` |
| 11 | `tests/differential/test_parity_probe.py` | **改** | 新增 compile 场景的 pytest 包装 |
| 12 | `harness/demo/graph_core.py` | **改（A3 先跑 + 探 `invoke`）** | `main()`：`compile()` 可用即**先跑 A3（`case_build_and_compile`）**；随后探 `invoke()` —— 未就绪（B7F3）⇒ **A3 通过之后**以**退出码 2** 结束；`invoke` 也就绪 ⇒ 正常跑全部用例。**MUST NOT** 改用「产物具备 6 方法能力面 ⇒ 视为已就绪」（会打红 rc==2 硬断言） |
| 13 | `harness/demo/README.md` | **改（事实性）** | 软 / 硬断言清单同步（`compile` 不再是未接线桩） |
| 14 | `harness/verification/B7F2/acceptance.py` | **新增** | 一键验收（A1–A3 + 校验清单 + 注入项 + 幂等） |
| 15 | `harness/verification/B7F2/manual-verification.md` | **新增** | 五段式 + 来源覆盖 + EV-1 承接 |
| 16 | `harness/verification/README.md` | **改（记录表）** | 「当前已有记录」表补 B7F2 |
| 17 | `harness/features/{B7F3,B8F1,B8F3,B14F1,B22F1}_*.md` | **改（只接线）** | 各追加一条 **B7F2 → 目标** 的下游承接 |

**不改动**：`src/freegraph/runtime/**`（B7F1 / B4F1 / B5F1 / B10F1 / B13F1 冻结面）·
`src/freegraph/contracts/**`（L1 冻结面 · `CompiledGraph` 协议零改动）·
`src/freegraph/graph.py` 的导出面 · `tests/facade/test_api_snapshot.py` ·
`tests/contracts/**` · `tests/gates/**` · `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md`
（**不新增源文件 ⇒ 零改动**）· `harness/demo/target.py`（只读基准）。

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原则 / 门禁 | 判定 | 证据 / 落点 |
|---|---|---|
| **I 零 LangSmith / 零环境变量** | 通过 | 零 `langsmith`；零环境变量读取（`debug` 缺省硬编码 `False` · X-9）；无出站 |
| **II 内核纯净** | 通过 | 零 `langchain*` 导入；只依赖标准库 + L1 / L2 |
| **III 验收契约优先** | 通过 | `target.py` 零改动；`compile()` 无参可调用（C10）；**不**声称端到端跑通（`invoke` 归 B7F3） |
| **IV 可诊断性** | 通过 | 编译期错误消息点名节点 / 源 / 分支 / 目标 / `entrypoint`；`store=` 的「未生效」当场可见（裁定 14）；未就绪方法消息点名归属 feature |
| **V 人工验收** | 通过 | `harness/verification/B7F2/manual-verification.md`（五段式 + EV-1 承接） |
| **VI 规格驱动 / 判据级追溯** | 通过 | spec 25 FR / 16 SC；tasks 每条 SC 挂**可执行判据**并建立双向追溯 |
| **VII 契约 C1–C24 + C26–C27** | 通过 | 不新增 L1 符号 / 契约条目；复用 C10 / C11 / C12 / C13 / C19 / C20；`store=` 的 v1 无实现**文档写明**（原则 VII） |
| **VIII 证据与术语纪律** | 通过 | 上游 `langgraph 1.2.11` + `路径:行号` + 本 plan 的实测 E-25…E-55；术语与 spec 一致 |
| **IX 许可证 / 商标** | 通过 | 零新增依赖、零新增第三方代码 |
| **X 署名头 / 文档合规** | 通过 | 新测试 / 验收脚本带署名头；README 与 demo README 只做**事实性**更新 |
| **XI 上游优先 / 三态一致** | 通过 | spec P-01…P-18 + P-03b / P-03c / P-05b / P-05c / P-17b；差分 `D-75…D-91`；DIFF → X-1 / X-3…X-10 / **X-12**（`transformers` 命名），STRICTER → X-2；**新增 P-03d / X-11**（断点对外形态，见 DD-14）；对照表与偏离登记逐条一致 |
| **XII 最优设计优先** | 通过 | 复用 `GraphSpec` / `NodeSpec` / `EphemeralValue` / `_BuilderSpec`；不新增第三套形态；断点单一载体（`GraphSpec` 归一值） |
| **ARCH-1 / ARCH-2** | 通过 | L3 → L1 / L2 合法；**L3 内部无横向 import**（单文件 · DD-02）；L1 / L2 不反向 import L3；顶层包仍惰性 |
| **G1–G30** | 通过 | 零新增门禁编号；既有门禁自动覆盖；**不新增源文件** ⇒ 层注册表零改动 |
| **冻结面** | 通过 | 公开 API 快照不变；B7F1 / B4F1 / B5F1 / B13F1 签名与语义不变；仅 2 处**测试口径**更新（spec 已登记） |

### 质量门禁的分阶段登记（EV-1 · 承接 B6F1 · 只接线）

> 宪法 v1.6.0「质量门禁的分阶段落地与发起者追认」的窄口径适用：本 feature 只交付**编译**，
> `invoke()` 尚未交付 ⇒ 部分门禁项**物理不可达成**。判据不放大、不伪装通过。

| # | 被偏离的门禁部分 | 不可达成根因 | 承接方 / 里程碑 | 本 feature 的替代判据 |
|---|---|---|---|---|
| **EV-1a** | 门禁 3 的「`target.py` 原样可跑」 | 需要 `invoke()` / 路由 / 图导出（B7F3 / B8F1 / B22F1 / B23F1） | **B7F3 / B8F1 / B22F1 / B23F1**（M2）· 双跑 **B25F1**（M4） | 本 feature 只判 `compile()` 侧：A1–A3 + 校验清单 + 注入项；`G29` 断言 `target.py` diff 为空；**G22「场景②」的运行期断言仍由 B7F3 点亮（B3F1 裁定 22 · H-6）** |
| **EV-1b** | 门禁 4 的「fake 模型跑通验收基线一轮」 | 无 `invoke()`，图不可执行 | **B25F1**（M4） | 以 facade 编译测试 + 差分编译探针替代；不写永久红 CI |
| **EV-1c** | 门禁 5 + 原则 V 的「真实模型一轮」 | 无 `invoke()`，无法跑真实模型轮 | **B25F1**（M4） | 人工验证记录照常五段式；真实模型轮具名承接 B25F1 |

**追认要求**：EV-1a / EV-1b / EV-1c 合并为**一次**发起者追认，文字落
`harness/verification/B7F2/manual-verification.md`；未追认前 MUST NOT 合入。
红线（依赖 / 许可证 / 商标 / 零出站）**不适用**本条，照常执行。

---

## Project Structure

### Documentation (this feature)

```text
specs/b7f2-compile/
├── plan.md              # 本文件
├── research.md          # Phase 0（上游实测 E-25…E-55 + 设计决策 DR-1…DR-16）
├── data-model.md        # Phase 1（产物实体 / 注入项 / plain mapping / 校验 CV / 顺序）
├── quickstart.md        # Phase 1（可运行验证指南）
├── contracts/
│   ├── compile-contract.md    # 编译产物与 compile() 的唯一权威契约
│   └── upstream-parity.md     # 上游对照 + 差分 + 偏离取证底稿（P-xx / D-xx / X-xx）
├── spec.md              # 需求与判据的唯一权威
├── checklists/
│   └── requirements.md  # 规格质量清单（16/16）
└── tasks.md             # Phase 2（/speckit.tasks 产出）
```

### Source Code (repository root)

```text
src/freegraph/
├── _stategraph.py                # 本 feature 主战场（L3 · 构建器 + CompiledGraph 同模块）
├── graph.py                      # 门面（仅 docstring 更新；导出面不变）
├── contracts/                    # L1（零改动 · CompiledGraph 协议不动）
└── runtime/
    ├── __init__.py               # L2 导出面（零改动）
    ├── superstep.py              # GraphSpec / NodeSpec / SchedulerState（复用）
    ├── _static.py                # normalize_static_points（复用 · 唯一断点形态判定）
    ├── schema.py / mapping.py    # parse_state_schema / build_channels（经 _build_spec 复用）
    └── channel.py                # Channel / EphemeralValue（复用）

tests/
├── facade/
│   ├── test_facade.py            # 改：TestNotWired 拆分
│   ├── test_compiled_graph.py    # 新增：能力面 / 注入项 / 快照 / 冻结字段名
│   ├── test_compile_validation.py# 新增：检查清单 14 项 + 不检查项 7 项
│   ├── test_compile_interrupt.py # 新增：静态断点 6 形态 + 逐字同款
│   ├── _compiled_support.py      # 新增：夹具
│   └── _builder_support.py       # 复用（schema / 节点替身 / CallCounter）
├── differential/
│   ├── parity_probe.py           # 改：compile-only 场景 D-75…D-91
│   └── test_parity_probe.py      # 改：compile 场景包装
└── gates/                        # 零改动（既有门禁自动覆盖）

harness/
├── demo/
│   ├── graph_core.py             # 改：_facade_ready() 改为探 invoke（退出码 2 保持）
│   ├── README.md                 # 改：软/硬断言清单事实性同步
│   └── target.py                 # 只读（零改动）
└── verification/B7F2/
    ├── acceptance.py             # 新增：一键验收
    └── manual-verification.md    # 新增：五段式 + EV-1
```

**Structure Decision**：沿用仓库既有的单包分层。**编译产物与构建器同属 L3 的同一个文件
`src/freegraph/_stategraph.py`** —— 因为层注册表（`specs/b3f1-scaffold-ci-gates/contracts/
layer-registry.md`）把 `src/freegraph/_stategraph.py` 登记为**文件级 L3 条目**，而 G25 对
**L2–L5 的同层横向 import 一律判违规** ⇒ 若把 `CompiledGraph` 放进新文件
`src/freegraph/_compiled.py`，`_stategraph.py` 导入它就会构成 **L3 → L3** 违规
（除非改冻结的层注册表）。⇒ 选择**单文件**：零层注册表改动、零门禁扫描面缺口、
零既有条目层归属变更（原则 XII：形态取最优且代价最小）。详见 DD-02 / R-11。

---

## Implementation Strategy

> 顺序原则：先做**适配与产物**（无行为），再做**校验清单**，最后接测试 / 差分 / 验收 / 文档。
> 每个阶段结束跑 `pytest -q`，MUST NOT 让基线变红。

### Phase A · 产物骨架与注入项

| # | 动作 | 文件 | 判据 |
|---|---|---|---|
| A1 | 新增 `CompiledGraph` 类（L3 私有）：`__init__` 收 `spec` / `builder_spec` / `conditional_edges` / 注入项 / 归一断点；**仅** `_spec` / `_builder_spec` / `_conditional_edges` 落私有字段，注入项与归一断点**只**落 8 个公开实例属性（不另存私有副本 ⇒ `vars(compiled)` 恰 11 键）；公开属性 `checkpointer` / `store` / `cache` / `debug` / `name` / `transformers` / `interrupt_before_nodes` / `interrupt_after_nodes`（值 = 记录值 / `GraphSpec` 归一后的元组） | `_stategraph.py` | FR-002 / FR-010 · SC-002 / SC-015 |
| A2 | 实现 6 个能力面方法，签名逐字对齐 L1 协议（`invoke(input, config=None)` / `stream(input, config=None, *, stream_mode="values")` / `get_graph(*, xray=False)` / `get_state(config)` / `get_state_history(config)` / `update_state(config, values, as_node=None)`），全部抛 `NotImplementedError` 并**点名归属 feature** | `_stategraph.py` | FR-011 · SC-004 / SC-008 |
| A3 | `CompiledGraph` 带**私有**标记（模块内 `_` 前缀类名之外，类型不进 `freegraph.graph` 导出面；`__all__` 不动） | `_stategraph.py` | FR-017 · SC-013 |

> ⚠️ **2026-11-20 · B8F2 回溯修订注记（T-3 · 只补注记 · 原 A2 描述不改写）**：
> 自 **B8F2** 起，A2 的 `stream(input, config=None, *, stream_mode="values")` 已由
> `NotImplementedError` 改为**真实交付**；签名默认值改为 **`stream_mode=None`（解析为
> `"updates"`）**、`config` 放宽为 `RunConfig | Mapping[str, Any] | None`。原 A2 描述保留为
> **历史事实**；现行权威见 `contracts/compile-contract.md` §2.4 的注记与
> `specs/b8f2-stream-modes/contracts/stream-contract.md`。

### Phase B · `compile()` 入口与图规格适配

| # | 动作 | 文件 | 判据 |
|---|---|---|---|
| B1 | `compile()` 调 `self._build_spec()`（**唯一**入口 · 不重解析 schema） | `_stategraph.py` | FR-008 · SC-009 |
| B2 | 边表适配：**仅**过滤单源键（`str`）的 `END` 目标；过滤后目标元组为空 ⇒ 移除该源键；多源键（`tuple`）**原样**透传 | `_stategraph.py` | FR-007 · SC-008 |
| B3 | 构造 `GraphSpec(channels=<_BuilderSpec.channels 的**新映射**>, nodes=..., edges=..., interrupt_before=..., interrupt_after=...)` ⇒ **构造期**完成 V-1 / V-2 / V-3 / V-14 / V-16 / V-22…V-25 校验；`conditional_edges` **不传**（恒空） | `_stategraph.py` | FR-003 / FR-004 / FR-005 · SC-006 |
| B4 | 静态断点**容器形态门**：`None` → `()`；`str` / `list` **原样**交 `GraphSpec`（元素级失败信号逐字同款）；其它（含 `tuple` / `set` / 数值）⇒ `TypeError`（V-22 家族，消息带字段名与类型） | `_stategraph.py` | FR-013 / FR-014 · SC-007 |
| B5 | 条件边 plain mapping：`dict[str, tuple[dict[str, Any], ...]]`，内层 5 键逐字（`branch` / `path` / `path_map` / `targets` / `route_channels`），顺序 = 登记顺序，`branch` 取自 `_ConditionalEdgeSpec.branch` | `_stategraph.py` | FR-009 · SC-010 |
| B6 | 注入项记录：全部接受、不做类型校验；`store is not None` ⇒ `warnings.warn(..., stacklevel=2)` **恰好 1 条**（点名「v1 不支持 `Store`」）；`store is None` 不警告 | `_stategraph.py` | FR-016 · 裁定 14 · SC-015 |
| B7 | 返回 `CompiledGraph` 实例（**每次新对象** · 每个产物私有状态互不共享） | `_stategraph.py` | FR-019 · SC-012 |

### Phase C · 校验清单与边界

| # | 动作 | 文件 | 判据 |
|---|---|---|---|
| C1 | 核对 FR-005 的 **C-01…C-14** 逐项落点（schema → 构建器源/入口/目标/空表 → `GraphSpec` V-1/V-2/V-3/V-14/V-16 → 入口层 C-11 → `GraphSpec` 归一 C-12 → 构建器 C-13/C-14）；**失败必须发生在 `compile()` 调用点**（⚠️ **C-13 例外**：由 `add_conditional_edges` 立即层抛出，早于 `compile()`；**C-07 / C-08 为防御性检查**，以正向用例覆盖） | `_stategraph.py` | FR-005 · SC-003 / SC-006 |
| C2 | 核对 FR-006 的 **N-01…N-07** 均**未**被误检（尤其 `path_map=None` 的动态路由必须编译成功；不检查 checkpointer / store 的类型） | `_stategraph.py` + 测试 | FR-006 · SC-006 |
| C3 | 异常类型面：只用内置 `ValueError` / `TypeError`（schema 沿用 B4F1 `InvalidSchemaError`；未就绪用 `NotImplementedError`）⇒ 零新增异常类型 | `_stategraph.py` | FR-018 · SC-003 |
| C4 | 顺序与确定性：通道 key 顺序 = schema 声明顺序 + 路由通道（首次出现顺序）；节点 / 边 / 条件边顺序 = 登记顺序；两次 `compile()` 结构等价 | `_stategraph.py` | FR-021 · SC-009 / SC-012 |

### Phase D · 测试与差分

| # | 动作 | 文件 | 判据 |
|---|---|---|---|
| D1 | `TestNotWired` **拆分**：① 新增 `TestCompileIsWired`（`compile()` 返回产物、6 方法存在、不再抛 `NotImplementedError`）；② 保留 `vars(graph)` 精确集合断言（compile **不改**构建器状态）；③ 新增「其余 5 个构建方法仍抛 `NotImplementedError`（消息「本版本不交付」）」；④ **将「compile 不返回可执行产物」替换为反面断言（不删除）**；⑤ `NOT_WIRED_PATTERN` 收窄 / 移除（仅此一处引用） | `tests/facade/test_facade.py` | SC-004 / SC-013 |
| D2 | 新增 `test_compiled_graph.py`：A1–A3 判据 / 产物非空 / 6 方法 / 注入项可读（`is` 同一对象）/ `store` 警告恰好 1 条 / `store=None` 零警告 / 私有字段名冻结 / 构建器后续变更不影响产物 / 两次编译独立 / 通道零残留 | `tests/facade/` | SC-001 / SC-002 / SC-004 / SC-011 / SC-012 / SC-015 |
| D3 | 新增 `test_compile_validation.py`：14 项检查逐项（正向 + 反例）；7 项不检查项的反向断言（动态路由编译成功、非法 checkpointer 不报错、无可达性检查等）；**3 类核心错误**各一例且消息点名 | `tests/facade/` | SC-003 / SC-006 / SC-008 |
| D4 | 新增 `test_compile_interrupt.py`：`None` / `"*"` / `["a"]` / `("a",)` / `"a"` / `["nope"]` 六形态；`"*"` 展开为全部可执行节点；元素级失败消息与 `GraphSpec` 构造期**逐字**一致（直接比较两条消息字符串） | `tests/facade/` | SC-005 / SC-007 |
| D5 | 扩展 `parity_probe.py`：新增 compile-only 场景模型（`CompileScenario`：失败则比 `exc_type`；成功则比归一化摘要 `(方法面, 注入项身份, store 警告条数, 断点元组)`），落 `D-75…D-91` 并接入 `run_all()`；`test_parity_probe.py` 加包装 | `tests/differential/` | SC-016 |
| D6 | 纯净性测试：编译期节点 / 路由 / 归约器调用计数 == 0；无 I/O；`socket` 夹具断言 freegraph 出站 == 0 | `tests/facade/` | SC-005 |
| D7 | 既有测试守护：`test_facade.py::TestAcceptanceScriptsCanImportTheFacade` 仍绿（`graph_core` 退出码 2 保持）；`test_api_snapshot.py` 逐字节不变 | `tests/` | SC-013 / SC-014 |

> **与 `tasks.md` 的阶段映射**：本 plan 的 Phase A→任务 T005–T006 · B→T007–T011 ·
> C→T022–T026（校验清单测试）· D→T014–T039 + T040–T041 · E→T042–T054（含 T043b）。
> `tasks.md` 的 Phase 1–9 是 speckit 的标准分组（按用户故事），
> **以 `tasks.md` 的执行顺序为准**；本 plan 的 A–E 只描述**技术分层**。

### Phase E · 验收 / 文档 / 接线

| # | 动作 | 文件 | 判据 |
|---|---|---|---|
| E1 | `main()` 改为「**先跑 A3**（`case_build_and_compile`：compile 无参 + `checkpointer=`/`store=` 关键字）**再探 `invoke()`**」：① compile 仍不可用 ⇒ rc **2**；② compile 可用、`invoke` 未就绪 ⇒ **A3 通过后** rc **2**（打印 `[环境未就绪]`）；③ 两者都就绪 ⇒ 正常跑。**MUST NOT** 用「6 方法能力面」当就绪判据 | `harness/demo/graph_core.py` | SC-001 / SC-002 / SC-014 |
| E2 | `harness/demo/README.md` 软 / 硬断言清单事实性同步（`compile` 已接线；`invoke` 仍待 B7F3） | `harness/demo/README.md` | 原则 X |
| E3 | 新增 `harness/verification/B7F2/acceptance.py`：A1–A3 / 校验清单 / 注入项 / 幂等 / 零副作用 | `harness/verification/B7F2/` | SC-001…SC-015 |
| E4 | 新增 `manual-verification.md`（五段式 + 来源覆盖 + EV-1 承接 + X-9/X-11/X-12 追认文字） | `harness/verification/B7F2/` | 原则 V |
| E5 | `harness/verification/README.md` 记录表补 B7F2 | `harness/verification/README.md` | 原则 V |
| E6 | 下游提示词初稿**只接线**：`B7F3`（D-1）/ `B8F1`（D-2）/ `B8F3`（D-3）/ `B14F1`（D-4）/ `B22F1`（D-5）各追加一条 | `harness/features/` | D-1…D-5 |
| E7 | 全量回归 + 门禁（G1–G30 中受影响的 G14 / G17 / G19 / G20 / G25 / G26 / G27 / G29 / G30）；MUST 在 D1–D7 之后执行 | 全仓 | SC-005 / SC-013 / SC-014 |

> **注**：T053 的门禁清单 MUST 与 E7 逐项对齐（含 `gate_G14`）。

---

## Design Decisions（摘要 · 详见 research.md）

| # | 决策 | 选定 |
|---|---|---|
| **DD-01** | 编译产物落点 | `src/freegraph/_stategraph.py`（L3 单文件）· 类名 `CompiledGraph` · 不继承 L1 协议 · 不进门面导出面 · **L1 协议以别名导入**（`from .contracts import CompiledGraph as CompiledGraphProtocol`）以避免同名影子化 |
| **DD-02** | 为何不新建 `_compiled.py` | 层注册表把 `_stategraph.py` 登记为**文件级 L3** 条目；G25 禁 **L3→L3** 同层横向 import ⇒ 新文件会**强制**改冻结的层注册表（或产生违规）⇒ 单文件是代价最小且不改冻结面的形态（原则 XII） |
| **DD-03** | `compile()` 签名 | 逐字沿用 B2F2 快照（`checkpointer` 位置参数 + 6 个 keyword-only + `cache` / `transformers`） |
| **DD-04** | 图规格适配 | 复用 `_build_spec()` 产物：`channels` **新映射**（同一批模板对象）· `nodes` 原样 · `edges` 过滤单源 `END` · `conditional_edges` **不填** |
| **DD-05** | `END` 过滤细则 | 仅 `str` 键；过滤后空目标元组 ⇒ 移除源键；`tuple` 键原样交给 V-16 |
| **DD-06** | 编译期校验 | 全部委托 `GraphSpec.__post_init__`（V-1 / V-2 / V-3 / V-14 / V-16 / V-22…V-25）+ 构建器 `_build_spec()` 的构建期末校验 ⇒ 单一真源、零重复实现 |
| **DD-07** | 静态断点容器门 | 入口层只判**容器形态**（`None` / `str` / `list` 之外 ⇒ `TypeError`）；元素级交给 `normalize_static_points`（逐字同款） |
| **DD-08** | 注入项 | 接受 + 记录 + **不校验类型**；`store` 非 `None` ⇒ 1 条 `warnings.warn(stacklevel=2)`；其余不警告 |
| **DD-09** | 能力面 | 6 方法**全部**抛 `NotImplementedError`（消息点名归属 feature）· 签名逐字对齐 L1 协议 |
| **DD-10** | 快照与幂等 | 每次 `compile()` 调 `_build_spec()` 取新快照 ⇒ 产物独立；不设 `compiled` 标志、不发改图提示 |
| **DD-11** | 通道规格 | 产物持**模板**（`GraphSpec.channels`）；编译期**零写入**；`_builder_spec.channels` 与 `_spec.channels` 是**两个独立映射** |
| **DD-12** | 条件边载体 | plain mapping `dict[str, tuple[dict[str, Any], ...]]`（B6F1 D-2 形状逐字）存私有字段 `_conditional_edges` |
| **DD-13** | 私有字段名冻结 | `_spec` / `_builder_spec` / `_conditional_edges` 三个名字是**跨 feature 接口**（B8F1 / B8F3 / B22F1 按名读取） |
| **DD-14** | 断点对外形态 | 公开属性 `interrupt_before_nodes` / `interrupt_after_nodes` 暴露**归一后的保序元组**（`"*"` 已展开、`None` → `()`）⇒ 与上游「保留 `"*"` 原值」（E-47）/「`None` → `[]`」**形态不同**（语义等价）⇒ 登记 **P-03d / X-11** |
| **DD-15** | `graph_core.py` 守卫 | **先跑 A3 再探 `invoke`** ⇒ A3 判据（SC-001/SC-002）真跑通过，且 `invoke` 未就绪时仍在 A3 之后以退出码 **2** 结束 ⇒ 既有 rc==2 硬断言零改动 |
| **DD-16** | 差分探针 | 新增 `CompileScenario`（编译成败 + 异常类型 + 归一化摘要），不改既有 runtime / builder 场景 |
| **DD-17** | 既有测试口径 | `TestNotWired` **拆分不删**（spec 已登记）· `NOT_WIRED_PATTERN` 收窄 · `vars(graph)` 断言保留 |
| **DD-18** | 文档 | README / demo README 只做事实性更新；API 快照与兼容矩阵符号面不变 |

---

## Risks & Mitigations

| # | 风险 | 影响 | 缓解 |
|---|---|---|---|
| **R-1** | 编译产物独立成文件 ⇒ **G25 L3→L3 违规** | 门禁红 / 迫使改冻结的层注册表 | **DD-02**：与构建器同模块；tasks 中显式禁止新建 L3 文件 |
| **R-2** | `compile()` 后 `graph_core.py` 退出码从 2 变 1 | `tests/runtime/test_acceptance_script.py` 与 `TestAcceptanceScriptsCanImportTheFacade` 变红 | **DD-15 / E1**：**先跑 A3 再探 `invoke`** ⇒ A3 真跑通过、退出码保持 2；E7 全量回归验证。⚠️ 若把守卫改成「6 方法齐备即就绪」⇒ 必然 rc=1 打红既有断言 |
| **R-3** | `TestNotWired` / `NOT_WIRED_PATTERN` 与「compile 不返回产物」断言过时 | 基线变红 | **DD-17 / D1**：拆分不删（spec「破冻结面」节已登记）；同 PR 内更新 |
| **R-4** | 静态断点元素级失败信号与 `GraphSpec` 构造期**不一致**（消息漂移） | 违反 B13F1 D-2「逐字同款」 | **DD-07**：入口层**只**判容器形态（`str` 原样透传），元素级与裸字符串 100% 委托 `normalize_static_points`；D4 用**字符串相等**断言 |
| **R-5** | 误把 `tuple` / `set` 放行给 `GraphSpec` | B13F1 D-1 的「tuple 只在 compile 入口拒绝」失效 | 入口层显式白名单（`None` / `str` / `list`）；D4 覆盖 `tuple` / `set` / 数值 |
| **R-6** | 编译期校验过严（可达性 / 环 / 路由返回值） | 合法图被拒（提示词 §10 的「误伤」） | spec FR-006 的 7 项不检查项逐条落测试；`path_map=None` 必须编译成功（D3） |
| **R-7** | 校验过松（把错误推迟到 `invoke()`） | 违反「编译期是最后的机会」 | C-01…C-14 逐项测试；失败必须在 `compile()` 调用点（D3 用 `pytest.raises` 包住 `compile()`） |
| **R-8** | `store=` 警告噪音（每次编译都喊） | 用户反感 / 测试噪音 | 只在 `store is not None` 时**恰好 1 条**；`store=None` / 其它关键字零警告（D2 计数断言） |
| **R-9** | 编译产物污染构建器快照（共享 `channels` 映射） | B8F1 运行期增补内部通道会改写 `_builder_spec` | `_spec.channels` 用**新映射**（同一批模板对象）；DD-11 + D2 断言两映射独立 |
| **R-10** | 公开属性面与上游不一致（多 / 少） | 兼容性面漂移 | 公开 8 项（7 项见 E-31；`transformers` 命名见 **X-12**）· 内部规格私有（X-10）· D6 边界断言（`nodes` / `channels` / `builder` 不公开） |
| **R-11** | 把 `CompiledGraph` 误写进 `graph.py` 门面 | G14（门面零实现体）红 | 只在 `_stategraph.py` 实现；`graph.py` 仅 docstring 更新 |
| **R-12** | `interrupt_before_nodes` 暴露原值 vs 归一值不一致 | 与上游形态差异未登记 | **DD-14**：暴露归一值 + 登记 **P-03d / X-11**；D4 断言 `"*"` 已展开 |
| **R-13** | 差分探针把「上游 fail / freegraph ok」误判 | 判词与实际不符 | `CompileScenario` 复用既有 `_run_builder` 的判词口径（SAME 比 kind + 摘要；STRICTER 必须有 note 且方向合法；DIFF 必须有 note） |
| **R-14** | EV-1 门禁项在本 feature 仍物理不可达成 | 永久红 CI | EV-1a/b/c 沿用 B6F1 的具名承接（B7F3 / B8F1 / B22F1 / B23F1 / B25F1）；人工验证记录追认 |

---

## Test & Verification Strategy

| 层 | 内容 | 判据 |
|---|---|---|
| **L3 facade / 产物** | A1–A3 · 产物非空 · 6 方法 · 注入项可读 · 快照独立 · 零状态残留 · 冻结字段名 | SC-001 / SC-002 / SC-004 / SC-010 / SC-011 / SC-012 / SC-015 |
| **编译期校验** | C-01…C-14 逐项（正反例）· 3 类核心错误消息点名 · 失败在 `compile()` 调用点 | SC-003 / SC-006 / SC-008 |
| **不检查项（反向）** | 动态路由 `path_map=None` 编译成功 · 非法 checkpointer 不报错 · 不检查可达性 / 环 / 返回值 | SC-006 |
| **静态断点** | 6 形态 · `"*"` 展开 · 元素级消息与 `GraphSpec` **逐字**一致 · 编译期可达性 | SC-005 / SC-007 |
| **纯净性** | 用户函数调用计数 == 0 · 零 env · 零出站 · 零 I/O | SC-005 |
| **差分** | `D-75…D-91`（上游缺席 `skip`）· 判词与对照表一致 | SC-016 |
| **契约门禁** | `target.py` diff 为空（G29）· 公开 API 快照逐字节不变 · G25 层方向 · G20 署名头 | SC-013 / SC-014 |
| **验收脚本** | `harness/verification/B7F2/acceptance.py` · `graph_core.py` A3 组 | SC-001 / SC-002 / SC-014 |
| **人工** | 五段式 + 来源覆盖 + EV-1 承接 | 原则 V |

> `invoke()` 的端到端真跑**不在**本 feature 范围；由 **B7F3 / B25F1** 按 spec 的下游承接
> D-1 与 EV-1 收口。本 feature **MUST NOT** 写永久红 CI。

---

## Downstream Wiring（spec D-1…D-5 · 只接线）

| # | 承接方 | 动作 | 落点 | 接线状态 |
|---|---|---|---|---|
| **D-1** | B7F3 | `invoke()` MUST 驱动 L2 `run_graph(spec, input, *, checkpointer=..., config=...)` 并把结果归一成完整状态字典；每次 `invoke` MUST **新建**通道实例（多会话隔离的另一半）；MUST NOT 另写执行路径 | `harness/features/B7F3_invoke返回完整状态.md` 的 `## 下游承接` 块 | 待接线（tasks 落一条最小改动） |
| **D-2** | B8F1 | MUST 从 `compiled._conditional_edges` 读取并填入 `GraphSpec.conditional_edges`（承接 V-8 放宽）；**路由求值只消费 L2 的 `GraphSpec.conditional_edges`**；**MUST NOT** import `freegraph._stategraph` / `_ConditionalEdgeSpec`；不重新归一化 `path_map`；沿用 `branch:to:<target>` | `harness/features/B8F1_条件边路由与fresh读.md` | 待接线 |
| **D-3** | B8F3 | **已撤回（C25 正式作废）**：B8F3 不再读取 `_NodeRecord.alias`；不要求用户重新声明 | `harness/features/B8F3_节点别名与context通道.md` | 历史 |
| **D-4** | B14F1 | MUST 补上上游同款的 **checkpointer 编译期类型校验**（上游 `ensure_valid_checkpointer` ⇒ `TypeError` · E-29）；校验口径由 B14F1 冻结 | `harness/features/B14F1_Checkpointer协议与MemorySaver.md` | 待接线 |
| **D-5** | B22F1 | `get_graph(*, xray=False)` MUST 从 `_spec`（节点 / 边 / 通道）与 `_conditional_edges` 导出结构；MUST NOT 重新解析构建器状态 | `harness/features/B22F1_get_graph与draw_mermaid.md` | 待接线 |

> spec 已冻结上述接口；目标提示词初稿尚未逐字写入 B7F2 → 目标的承接条目 ⇒ 本 feature 的
> tasks MUST 包含五条「只接线 · 逐条最小改动」任务；**MUST NOT** 越界实现下游行为。

---

## Post-Design Constitution Re-Check（Phase 1 后）

| 复核项 | 结果 |
|---|---|
| **原则 XI 判定顺序** | P-01…P-18 + P-03b / P-03c / P-03d / P-05b / P-05c / P-17b 全部带版本 + `路径:行号`；行为断言有本 plan 的实测 **E-25…E-55** 支撑；失败信号分叉仅 X-2；X-11（形态）/ X-12（命名）属可见形态差异，其余 DIFF 均为分层接缝 / 定位边界 / 能力未就绪且已登记 |
| **三态标注一致性** | DIFF → P-03 / P-09 / P-10 / P-11 / P-12 / P-13 / P-14 / P-17b / P-03c（内部规格）/ P-03c（`transformers` 命名）/ P-03d ⇒ X-1 / X-3 / X-4 / X-6 / X-7 / X-5 / X-8 / X-9 / X-10 / **X-12** / X-11；STRICTER → P-05b ⇒ X-2；SAME → 其余；无孤行 / 漏行 |
| **层纪律** | L3 单文件；L3 → L1 / L2 合法；无 L3 → L3 |
| **导出面** | `freegraph.graph` 仍 7 个；`StateGraph` 公开签名快照逐字节不变；`CompiledGraph` 不进快照 |
| **冻结面** | B7F1 / B4F1 / B5F1 / B13F1 零改动；仅 2 处测试口径更新（spec 已登记） |
| **可判定性** | 25 FR / 16 SC 均可由自动化测试或人工记录判定；`D-75…D-91` 判词齐备 |
| **永久红** | EV-1a/b/c 具名承接 B7F3 / B8F1 / B22F1 / B23F1 / B25F1；`graph_core.py` 仍退出码 2 |
| **零出站 / 零 env** | 零新依赖 / I/O / 网络；`warnings` 为本地输出（非出站） |

---

## Complexity Tracking

> 无未登记的宪法违规。EV-1a / EV-1b / EV-1c 属宪法 v1.6.0 的**门禁分阶段**，已具名承接
> B7F3 / B8F1 / B22F1 / B23F1 / B25F1；判据未放宽。
> X-1 / X-6 / X-7 / X-8 / X-10 属**分层接缝**（原则 XII 的层次对应）；
> X-3 / X-4 属**定位边界 / 能力未就绪**；X-5 属 B6F1 已裁定的范围边界；X-9 属零环境变量红线；
> X-11 属**同语义单载体**（原则 XII）；X-12 属**命名形态**（`transformers` 与上游
> `stream_transformers` 不同名）；X-2 属更严失败信号。全部已登记且与对照表标注一致。

| 复杂度来源 | 为什么需要 | 更简单的替代为何被拒 |
|---|---|---|
| 编译产物与构建器同模块（约 +250 行） | 层注册表冻结 + G25 禁 L3→L3 | 新建 `_compiled.py` 要么改冻结的层注册表，要么引入 L3→L3 违规 |
| 入口层「容器形态门」与 `GraphSpec` 归一**双段**判定 | B13F1 D-1（tuple 只在入口拒绝）+ D-2（元素级逐字同款） | 单段委托无法拒绝 tuple（`GraphSpec` 接受 `Sequence`）；单段自判会与 `GraphSpec` 消息漂移 |
| 条件边 plain mapping（而非直接填 `GraphSpec.conditional_edges`） | B7F1 的 `conditional_edges` 非空即 V-8 失败；V-8 放宽归 B8F1 | 直接填会让 B7F2 的 `compile()` 自身失败 |
| 8 个公开只读属性 | 注入项同款见 E-31（`transformers` 命名见 **X-12**）⇒ 用户可观察注入项 | 全私有会让「记录生效」不可验证（SC-002 / SC-015 失去用户可观察口径） |

---

# 2026-12-13 增量计划 · compile 注入面生效（checkpointer=bool / cache / transformers）

> **权威输入** = `spec.md` 的 `## 2026-12-13 B7F2 注入面生效（checkpointer=bool / cache / transformers · 增量）`
> 节（Session 2026-12-13 Q1…Q5 · FR-026…FR-032 · SC-017…SC-022）。
> 本节按「**拆分而不删**」追加；上方 2026-11-16 基线正文保留为**历史**（其中
> 「`store=` 恰好 1 条 warning」「注入项只记录不生效」等口径已被 B31F1 与本增量取代）。
> 取证与决策明细 = `research.md` **§7（E-56…E-64 · DR-17…DR-22）**。

## 增量 Summary

把 `compile()` 的三个注入项从「接受并记录」推到「真实生效」（COMPAT 串行步 21 余量）：

| 项 | 增量处置 | spec 落点 |
|---|---|---|
| `checkpointer=bool` | **运行期语义逐字照抄上游**：`False` ⇒ `None`；根图 `True` ⇒ `RuntimeError`（文案逐字）；`config` 覆盖键优先于 `True`；**顺序怪癖 = `False` 最优先**（research E-56） | FR-026 · SC-017 |
| `cache=` | **缓存后端实例注入**：注入后端优先，缺省回落 B29F1 `_InProcessNodeCache`；`None` ⇒ 缺省行为不变（B29F1 X-02 口径保持）；无 serde 差异登记；零依赖 | FR-027 / FR-028 · SC-018 / SC-021 |
| `transformers=` | **实证结论 = 纯流式消费**（research E-61 / DR-17）⇒ B7F2 只做**持有面就绪**（`compiled.transformers` 可读 · X-12 不变）；消费 owner = **B8F2 后续增量**（sync v3 StreamMux）/ **B30F1**（async） | FR-029 · SC-019 |
| `store=` | **只核对不重复实现**（B31F1 已兑现：0 warning + 生效 + `Runtime.store`） | FR-030 · SC-020 |
| `debug=` / async | **范围外**（owner = B19F1+ / B30F1） | FR-031 |

## Technical Context（增量 delta · 基线见上方 2026-11-16 节）

- **零新增第三方依赖**（`dependencies = []` 不变 · 宪法 v1.7.0 / v1.17.0 · 「缺组件不 pip」）；
  `langgraph 1.2.11` 仍仅作开发 / 测试侧差分依赖。
- **零新增源文件**：实现主体仍在 `src/freegraph/_stategraph.py`（L3 单文件 · DD-02 不变）。
- **L1 零改动**（DR-21）：不新增契约层符号（`contracts.__all__` 恒 **49**）；`transformers`
  仅**注解收紧**（纯 typing）；`cache` 保持 `Any` + 结构化契约文档。
- **零新增实例键**：`vars(compiled)` 现行 **13** 键（11 + B19F1 `_tracer` + B29F1 `_node_cache`）
  不变；cache 有效后端在运行入口**派生**，不落新字段。
- **L2 零改动**：`run_graph(node_cache=...)` / `effective_checkpointer` 签名与语义不动
  （L3 resolver 先行解释 bool；L2 的 bool→None 保留为直调兜底 · DR-18）。
- **差分编号**：新文件 `tests/differential/test_b7f2_injection_parity.py` 采用**文件内局部编号
  `D-01…D-08`**（B31F1 / B33F1 独立 parity 文件先例）；跨文档引用一律带限定词
  「**B7F2 注入差分 D-0x**」。⚠️ 不取四位前缀段（如 `D-7201…`）：B6F1 已占用 `D-72`
  （空图场景 · `parity_probe.py:4498`），近似编号易混；全局四位段现状（最大 D-3508 ·
  B35F1）仅供实现时碰撞扫描参考。

**改动面（增量）**：

| # | 文件 | 动作 | 说明 |
|---|---|---|---|
| 1 | `src/freegraph/_stategraph.py` | **改（主体）** | 新增模块级私有 resolver（checkpointer bool 解释）；`invoke` / `_stream_main_loop` 接线；cache 有效后端派生；`compile()` 的 `transformers` 注解收紧 + docstring 结构化契约 |
| 2 | `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt` | **改（一行）** | `:41` 的 `transformers: Any` → 收紧后注解；**更新非放宽**（B19F1 `tracer` 先例）+ 追认 |
| 3 | `specs/b7f2-compile/contracts/compile-contract.md` + `upstream-parity.md` | **改（增量节）** | 追加注入面生效契约行 + 新差分判词；旧行拆分而不删 |
| 4 | `COMPAT.md` | **改（销账）** | B7F2 行（:37）· 串行步 21（:106）· 功能域行；**transformers 半 = 「注入面就绪 · 消费 owner B8F2 后续增量」写明**；debug / async / store（B31F1 已销）**不得**重复销账；机读段按现行重读（门面 **11** / 契约层 **49** / runtime **32**） |
| 5 | `tests/facade/` | **改 + 新增** | checkpointer=bool 三形态 + config 覆盖 + 顺序怪癖；cache 注入 / 缺省回落；transformers 持有面；**冻结断言扫描清单（见下）实测收口** |
| 6 | `tests/differential/test_b7f2_injection_parity.py` | **新增** | B7F2 注入差分 `D-01…D-08`（文件内局部编号 · 判词三态 · 上游缺席 skip · CI 钉 `langgraph==1.2.11` 真跑） |
| 7 | `harness/verification/B7F2/acceptance.py` + `manual-verification.md` | **改（承接义务②）** | 追加注入面生效验收节；追认包**一个 feature 一次签署**（宪法 v1.18.x） |
| 8 | `harness/features/README.md` + 下游立项提示词初稿 | **改（只接线）** | B7F3 / B8F2 / B29F1 / B14F1 / B30F1 承接注记 |
| 9 | `specs/b7f2-compile/tasks.md` | **改（任务化）** | 本增量拆任务（/speckit.tasks 或手工）；✅ **2026-12-13 tasks 轮已完成**（增量节 T055…T075） |

**不改动**：`src/freegraph/runtime/**`（L2 冻结面 · `effective_checkpointer` / `_node_cache`
本体零改动）· `src/freegraph/contracts/**`（L1 冻结面 · 零新增符号）·
`src/freegraph/graph.py` 导出面 · `harness/demo/target.py`（只读）。

## Constitution Check（增量复核）

| 原则 / 门禁 | 判定 | 证据 / 落点 |
|---|---|---|
| **I 零 LangSmith / 零环境变量 / 零出站** | 通过 | 生效路径零第三方 import（AST / `sys.modules` 门禁 · SC-021）；cache 后端不引 pip 包 |
| **II 内核纯净** | 通过 | 只依赖 L1 / L2 + 标准库 |
| **V 人工验收** | 通过 | `manual-verification.md` 追加增量节 + 追认包（一次签署） |
| **VI 判据级追溯** | 通过 | FR-026…FR-032 ↔ SC-017…SC-022 ↔ B7F2 注入差分 D-01…D-08 ↔ acceptance 增量节 |
| **VII 契约冻结** | 通过 | L1 零新增符号；`CompiledGraph` 公开属性名零变更（裁定 3 / P-03c）；X-12 维持 |
| **VIII 证据纪律** | 通过 | 全部行为断言挂 `langgraph 1.2.11` + `路径:行号`（research E-56…E-64 · 2026-12-13 重核） |
| **X 署名头** | 通过 | 新测试 / 新差分文件带署名头（G5 / G20 / G30） |
| **XI 上游优先（含怪癖）** | 通过 | checkpointer=bool **顺序怪癖逐字照抄**（`False` > config 覆盖 > `True` raise · E-56）；`RuntimeError` 文案逐字；transformers 归属按实证（DR-17），不未实证写死 |
| **XII 最优设计** | 通过 | 单点 resolver / 单点有效后端派生；不另立第二套归一；cache 不新增 L1 符号的代价权衡见 DR-21 / R-17 |
| **破冻结面三条（v1.8.0）** | 通过 | 触碰面 = 快照一行注解（只增 / 等价）+ 运行期行为补全（不放宽判据）；登记 + 回溯修订 + 追认三条齐备 |
| **冻结断言替换不弱于原判据（v1.14.0）** | 通过 | 快照行更新为「注解更精确」；其余 pin 预期恒绿（扫描清单见下） |
| **追认计数（v1.18.x）** | 通过 | 本增量追认包 = **1 次**（一个 feature 一次签署；处数 > 1 逐条列明于 manual-verification） |

## Phase 0 · 研究结论（增量）

无 `NEEDS CLARIFICATION` 残留。spec 的两个实证门槛已全部闭环（明细 = `research.md` §7）：

1. **Q4（transformers 归属）**：实证 = **纯流式消费** —— 上游 compile 只把 `transformers`
   传给产物属性 `stream_transformers`（`state.py:1369` · `main.py:831-833`），唯一消费点 =
   `stream_events(version="v3")` 的 `StreamMux` factories（`main.py:3528-3540` · async
   `main.py:3586`）；compile 侧无消费。⇒ **B7F2 只做持有面；消费 owner = B8F2 后续增量 /
   B30F1**（DR-17）。
2. **Q5（类型收紧）**：`transformers` 注解可**纯 typing 收紧**（零新符号）⇒ 收紧 +
   快照同批；`cache` 的「类型」需要新命名协议符号才成立，而生效不需要（鸭子类型）⇒
   **保持 `Any` + 结构化契约文档**，L1 协议另案（DR-21 · 备选已评估，见 R-17）。

## Phase 1 · 设计要点（函数级落点）

| 落点 | 文件 | 内容 | 判据 |
|---|---|---|---|
| `_resolve_run_checkpointer(compiled_checkpointer, config)`（新模块级私有函数） | `_stategraph.py` | **顺序逐字 = E-56**：① `compiled is False` ⇒ `None`（**最优先**）；② `config` 的 `configurable` 含字面键 `"__pregel_checkpointer"`（上游 `_internal/_constants.py:39` · 零 langgraph import ⇒ 字面量 + 锚点注释）⇒ 用 config 值；③ `compiled is True` ⇒ `raise RuntimeError("checkpointer=True cannot be used for root graphs.")`；④ 否则透传 | FR-026 · SC-017 |
| `invoke` 接线 | `_stategraph.py` | `run_graph(..., checkpointer=_resolve_run_checkpointer(self.checkpointer, config), ...)`；`config` 透传纪律不变 | FR-026 |
| `_stream_main_loop` 接线 | `_stategraph.py` | 同一 resolver（`stream` / `stream_events` 共用该内环 ⇒ 单点覆盖）；`checkpoints` 档的 `StreamCheckpointWriter` 条件改用**解析后**值 | FR-026 |
| 状态读取 / 时间旅行入口 | `_stategraph.py` | **保持既有 `require_saver` 口径**（bool ⇒ 显式错误 · B14F1 X-06）；与上游的对齐度由差分验证登记，不新建第二套解释 | FR-026 边界 |
| cache 有效后端 | `_stategraph.py` | 派生式：`self.cache if self.cache is not None else self._node_cache`（单点私有函数）；`invoke` / `_stream_main_loop` 的 `node_cache=` 改传派生值；**不落新实例键** | FR-027 · SC-018 |
| `compile()` 注解 | `_stategraph.py` | `transformers: Sequence[Callable[[tuple[str, ...]], Any]] | None = None`（纯 typing）；`cache` 保持 `Any`，docstring 写明结构化契约（`get` / `set` / `clear` 三方法 · 对位上游 `BaseCache` 同步面 `cache/base/__init__.py:15-48`） | FR-032 · SC-019 |
| 快照 | `public-api-snapshot.txt` | `:41` 一行更新（`transformers` 注解）；**更新非放宽** + 追认 | SC-022 |
| 差分 | `tests/differential/test_b7f2_injection_parity.py`（新） | 文件内局部编号 `D-01…D-08`（判词三态 · 上游缺席 skip）：bool 三形态 / config 覆盖 / **False 最优先怪癖** / cache 注入命中 / cache 缺省回归 / transformers 持有面 | SC-017…SC-019 |
| acceptance | `harness/verification/B7F2/acceptance.py` | 追加「注入面生效」节（承接义务② · 同批同步） | SC-017…SC-022 |

**明确不做**（owner 已写死 · FR-031）：`debug=` 行为（B19F1+）· async 面 `ache` /
`atransformers` / `aget` / `aset` / `aclear`（B30F1）· cache 的 config 级覆盖键
`"__pregel_cache"`（上游 `_constants.py:43` · **登记缺口 · owner = B7F2 后续增量** ·
COMPAT 登记 · 立项时核对承接 · DR-20）· store 任何重复实现（B31F1 已兑现）·
StreamMux / v3 transformers 消费（B8F2 后续增量）。

## 实现阶段（增量 · 接续基线 Phase A–E）

| 阶段 | 动作 | 文件 | 判据 |
|---|---|---|---|
| **F** | checkpointer=bool resolver + `invoke` / `_stream_main_loop` 接线（含顺序怪癖与逐字文案） | `_stategraph.py` | FR-026 · SC-017 |
| **G** | cache 有效后端派生 + 接线；缺省回落 B29F1 后端；serde 差异注记 | `_stategraph.py` | FR-027 / FR-028 · SC-018 |
| **H** | `transformers` 注解收紧 + docstring 结构化契约 + 快照 `:41` 同批更新 | `_stategraph.py` + 快照 | FR-029 / FR-032 · SC-019 |
| **I** | 冻结断言扫描（**实测化** · 宪法 v1.11.0）+ 新增单测 + 差分（B7F2 注入差分 D-01…D-08）+ 零 import 门禁 | `tests/` | SC-017…SC-022 · 承接义务① |
| **J** | acceptance 增量节 + manual-verification 追认包（一次签署）+ COMPAT 销账（口径见下）+ `harness/features/README.md` 承接登记 + tasks 任务化 + 机读段现行重读（11 / 49 / 32） | `harness/` · `COMPAT.md` · `tasks.md` | SC-022 · 承接义务②③ |

**COMPAT 销账口径（J 阶段执行）**：B7F2 行（:37）与串行步 21（:106）实现后销账；
其中 **transformers 半**的销账措辞 MUST 写明「**注入面就绪（compile 持有 + 注解收紧）·
消费 owner = B8F2 后续增量（sync v3 StreamMux）/ B30F1（async）**」，防止 B8F2 侧
重复销账或误判已全量生效；`debug` / async / `store`（B31F1 已销）**不得**随之销账。

## Design Decisions（增量 · 编号接续 DD-18）

| # | 决策 | 选定 | 依据 |
|---|---|---|---|
| **DD-19** | checkpointer=bool 解释落点与顺序 | L3 `_stategraph.py` 模块级私有 resolver；顺序**逐字** = 上游 `_defaults`（`False` 最优先 > config 覆盖 > `True` raise > 透传）；config 键 = 字面量 `"__pregel_checkpointer"`；应用点 = `invoke` / `_stream_main_loop`（单点）；状态读取 / 时间旅行入口保持 `require_saver` 既有口径；L2 `effective_checkpointer` 零改动（bool→None 保留为直调兜底） | E-56 / E-57 · Q2=A · 原则 XI「怪癖照抄」· L2 测试桩冻结（DR-18） |
| **DD-20** | allowlist 对位 | **不新建机制**：上游 `_apply_checkpointer_allowlist` 仅在 serde 严格模式生效（`main.py:838-843`）；freegraph 对位 = saver 既有 `with_allowlist` 序列化允许清单（B14F1 已交付）；解析后的 checkpointer 流入既有路径即完成对位；SC-017 的「allowlist 口径至少一个断言」= 既有 `with_allowlist` 冒烟 + 登记 | E-58 · 原则 XII（不重复实现） |
| **DD-21** | cache 接线 | 有效后端 = `self.cache`（注入 · 优先）else `self._node_cache`（B29F1 缺省）；运行入口派生传参；`cache=None` ⇒ 缺省行为**逐字不变**（X-02 口径）；零新增实例键 | E-59 / E-60 · Q3=A · B29F1 X-02 |
| **DD-22** | cache config 级覆盖 | **本轮不做**：spec FR-027 未要求；上游锚点（`__pregel_cache` · `_constants.py:43`）登记为 **v1 缺口 · owner = B7F2 后续增量**（COMPAT 登记 · 立项时核对）；不写成「留给 v2」 | E-59 · v1 圆满定义「每条缺口给 v1 owner」 |
| **DD-23** | transformers 归属 | 实证 = **纯流式消费** ⇒ B7F2 只持有（`compiled.transformers` 可读 · X-12 不变 · 零消费接线）；消费 owner = B8F2 后续增量 / B30F1；`stream_events` 现状「拒绝 `transformers` kwarg」保持（该面属 B8F2 · 扩签名走契约修订） | E-61 / E-62 · Q4=A · DR-17 |
| **DD-24** | 类型收紧 | `transformers` = 纯 typing 收紧 + 快照 `:41` 同批（更新非放宽 · B19F1 `tracer` 先例 · 追认）；`cache` = 保持 `Any` + docstring / 契约文档结构化面（`get` / `set` / `clear`）；**不新增 L1 协议符号**（契约层恒 49）；正式 cache 协议如未来需要 ⇒ 按 B31F1 Store 先例另案 | Q5=A 的条件判定 · E-63 / E-64 · 49-pin×4 成本权衡（R-17） |
| **DD-25** | 差分编号 | 新独立 parity 文件内用**文件局部编号 `D-01…D-08`**（B31F1 / B33F1 先例），跨文档引用带限定词「B7F2 注入差分 D-0x」；**不取**四位前缀段（B6F1 已占用 `D-72` · `parity_probe.py:4498`，近似编号易混）；实现时仍做全仓碰撞扫描留档（现行全局四位最大 = D-3508） | B31F1 / B33F1 先例 · 碰撞规避 |

## Risks & Mitigations（增量 · 编号接续 R-14）

| # | 风险 | 影响 | 缓解 |
|---|---|---|---|
| **R-15** | checkpointer=bool 的**顺序怪癖**写反（把 config 覆盖放在 `False` 之前，或把 `True` raise 提前到 config 检查之前） | 与上游可观察行为分叉（迁移摩擦） | DD-19 顺序逐字 = E-56；差分专设「False + config 覆盖 ⇒ 仍无 saver」「True + config 覆盖 ⇒ 用 config 值不 raise」两例 |
| **R-16** | cache 注入破坏 B29F1 缺省行为（X-02 判据） | B29F1 既有绿测变红 / 判据放宽 | DD-21 两级回落；B29F1 pin（`test_b29f1_*` + 差分 D-01…D-26）全量回归**必须恒绿**；变红即违规回填 |
| **R-17** | 不建 L1 cache 协议 ⇒ 用户自实现后端无正式契约载体 | 生态摩擦（可接受 · 已权衡） | docstring + `contracts/compile-contract.md` 写明结构化面（`get` / `set` / `clear` · 对位 `BaseCache` 同步面）；COMPAT 观察项登记；未来需要 ⇒ 按 B31F1 Store 先例另案（契约层 49 → 50 + 追认） |
| **R-18** | 快照 `:41` 注解行更新 ⇒ `test_api_snapshot` 红 | 基线红 | 同批更新快照（更新非放宽 · B19F1 先例）+ 追认包内逐条列明；MUST NOT 用「重新生成快照」掩盖其它漂移 |
| **R-19** | 「compile 持有 transformers」与「stream_events 拒绝 transformers kwarg」并存被误读为矛盾 | 验收误判 | spec / plan 写明**注入面与消费面分离**：持有面本增量就绪；消费面 owner = B8F2；COMPAT 销账措辞照 DD 表执行 |
| **R-20** | 状态读取 / 时间旅行入口的 bool 口径与执行入口不一致（`require_saver` vs resolver） | 上游对齐度存疑 | 差分验证两侧行为并**登记**（不新建第二套解释）；若实证分叉 ⇒ 按原则 XI 裁定是否补齐（后续增量 · 有 owner） |

## 冻结断言扫描清单（承接义务① · 候选 · 实现轮实测收口）

| # | 断言 / 文件 | 本增量触碰？ | 预期处置 |
|---|---|---|---|
| 1 | `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt:41`（compile 签名含注解） | **是**（`transformers` 注解行） | **更新**（更新非放宽）+ 追认 |
| 2 | 契约层 49 pin ×4：`tests/contracts/test_b14f1_contracts.py:149` · `test_b29f1_contracts.py:282` · `test_b31f1_contracts.py:56` · `test_protocols.py:633` | 否（DD-24 零 L1 改动） | **预期恒绿**（变红 = 违反 DD-24） |
| 3 | `tests/facade/test_stategraph_audit.py:141-153`（compile 参数名 / 顺序对照上游） | 否（零增删改名改序） | **预期恒绿** |
| 4 | `tests/persistence/test_b31f1_freeze_guards.py:95-102`（compile 签名 Store 参数） | 否 | **预期恒绿** |
| 5 | `vars(compiled)` 键数 pin（现行 13 键） | 否（零新增实例键） | **预期恒绿** |
| 6 | B31F1 store 四处（`tests/facade/test_compiled_graph.py` ×3 + `tests/differential/parity_probe.py` D-78 `store_warning_count`） | 否（store 零触碰） | **预期恒绿** |
| 7 | B29F1 cache pin（`test_b29f1_*` + `test_b29f1_node_policy_parity.py` D-01…D-26 · ~20 处教训） | 缺省行为不变 | **预期恒绿**（变红 = 违反 DD-21 / R-16） |
| 8 | `stream_events` 拒绝 `transformers` 等 kwarg 的断言（`_stategraph.py:1099-1106` 对应测试） | 否（DD-23 保持现状） | **预期恒绿** |
| 9 | 裁定 14 剩余半相关旧断言（「checkpointer / cache / transformers 只记录」口径） | **可能** | 实现后跑全量；变红者逐条回填 `文件:行号 + 变红原因 + 替换判据`（**MUST NOT 弱于原判据** · 宪法 v1.14.0） |

> 纪律：预登记非穷尽 ⇒ **实现后跑既有全量套件实测收口**（宪法 v1.11.0）；
> 「预期恒绿」项一旦变红即为违规信号，MUST 回修实现而非改断言。

## Downstream Wiring（增量 · 只接线）

| # | 承接方 | 动作 | 接线落点 |
|---|---|---|---|
| **W-1** | **B7F3** | checkpointer=bool 的**运行期解释单点** = 本增量 resolver；B7F3 的 resume / 恢复路径接入时 MUST 复用同一 resolver，MUST NOT 另写一份 bool 解释 | `harness/features/B7F3_*.md` 承接注记 |
| **W-2** | **B8F2** | transformers **消费面**（sync v3 StreamMux + `stream_events` 的 `transformers` kwarg 扩签名）= B8F2 后续增量；立项时核对持有面（`compiled.transformers` · B7F2 注入差分持有场景）与 X-12；async 归 B30F1 | `harness/features/B8F2_*.md` + `harness/features/README.md` |
| **W-3** | **B29F1** | X-02 注记同步：`compile(cache=)` 注入面已落地（拆分而不删）；`_node_cache` 本体零改动核对 | `specs/b29f1-node-policies/spec.md` X-02 行注记 |
| **W-4** | **B14F1** | 核对两处：① D-4 编译期类型校验不受运行期 bool 解释影响（时序不同层）；② X-06「bool ⇒ 视为无 saver」口径中 `True` 半已被本增量翻转（根图 `True` ⇒ RuntimeError · 拆分而不删）；allowlist 对位核对（DD-20） | `specs/b14f1-*/spec.md` X-06 注记 |
| **W-5** | **B30F1** | async 面：`ache` / `atransformers` / cache `aget` / `aset` / `aclear` / `astream_events` transformers 消费 | `harness/features/` 登记 |

## Post-Design Constitution Re-Check（增量 · Phase 1 后）

| 复核项 | 结果 |
|---|---|
| 原则 XI 判定顺序 | bool 顺序 / 文案 / config 键全部逐字（E-56 / E-57）；transformers 归属有实证（E-61）；无未实证断言 |
| 三态标注一致性 | 新增差分判词将入 `contracts/upstream-parity.md` 增量节；「False 最优先」怪癖若 freegraph 照抄 ⇒ SAME；状态读取入口差异 ⇒ 登记后再定判词（R-20） |
| 层纪律 | L3 单文件不变；L2 / L1 零改动；无新源文件 ⇒ 层注册表零改动 |
| 导出面 / 符号面 | 门面 11 / 契约层 49 / runtime 32 **全部不变**（机读段 J 阶段现行重读复核） |
| 冻结面 | 快照仅一行注解更新（只增 / 等价）；其余 pin 预期恒绿（扫描清单 #2–#8） |
| 永久红 | 无新增；差分上游缺席即 skip；CI 钉 `langgraph==1.2.11` 真跑 |
| 零出站 / 零 env / 零依赖 | 生效路径零第三方 import（AST / `sys.modules` 门禁 · SC-021） |

## Complexity Tracking（增量）

| 复杂度来源 | 为什么需要 | 更简单的替代为何被拒 |
|---|---|---|
| L3 resolver 逐字复刻上游四分支顺序 | 顺序怪癖（`False` > config > `True`）是用户可观察行为 | 「简化」为 config 最优先或编译期 raise 都偏离上游时序 / 语义（Q2 已裁） |
| cache 两级回落而非替换缺省后端 | B29F1 X-02「缺省进程内后端即生效」是已追认判据 | 替换会破坏 B29F1 缺省行为（R-16）；只注入不回落会让 `cache=None` 语义与上游混淆 |
| transformers 只持有不消费 | 消费机制（StreamMux v3）属 B8F2 规模且 B8F2 已裁定「v1 不承载 · 扩签名走契约修订」 | 本增量落地消费 = 越界 + 未实证语义即写死（违反原则 VIII） |
| `cache` 保持 `Any` 不建 L1 协议 | 生效不需要命名符号；契约层 49 有 4 处 pin + 快照 + COMPAT 成本 | 建协议属契约扩展，超出本增量需要（R-17 已登记权衡与另案路径） |
