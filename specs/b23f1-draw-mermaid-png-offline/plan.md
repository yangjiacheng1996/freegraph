# Implementation Plan: B23F1 · `draw_mermaid_png()`：离线不阻断 ★

**Branch**: `b23f1-draw-mermaid-png-offline`（**未创建分支** —— 本仓库无
`.specify/extensions.yml` ⇒ 无 `before_plan` 钩子；既有 feature 同样在 `main` 上开发）
| **Date**: 2026-11-20 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/b23f1-draw-mermaid-png-offline/spec.md`

**feature ID**: `B23F1`（M2 图定义与对外 API · **第 21 个** · 前置：**B22F1**（主）
+ B1F1 / B2F1 / B2F2 / B6F1 / B7F1 / B7F2 / B7F3 / B8F1 / B8F2 / B9F1（承接 H-1…H-8）
· 下游：**B25F1**（D-1）· **B24F1**（D-3）· **v2.0 / B26**（D-2））

---

## Summary

交付 **`Graph.draw_mermaid_png()`**（C15）：在**离线**环境返回**合法 PNG 字节**，
**永不因网络不可达而阻断固定脚本**。

1. 在 L1 `src/freegraph/contracts/graph.py` **仅追加** `Graph.draw_mermaid_png(self) -> bytes`；
2. v1 只交付**占位 PNG（方案 C）**：标准库 `zlib` + `struct` 自研最小 PNG 编码器；
   画面 = **固定示意图标**（64×64 · 3 个方框 + 2 条连线 · 3 色 · 不反映真实节点 / 边）；
3. `draw_mermaid()` 仍是**唯一图源**（调用一次；v1 不把文本像素化）；
4. **零网络代码 / 零环境变量 / 零第三方依赖 / 零文件副作用 / 零共享可变状态**；
5. 同一 `Graph` 与不同 `Graph` 均返回**逐字节相同**的 PNG（确定性）；
6. 真实图形渲染（方案 D · `playwright` / 纯 Python 渲染器）归 **v2.0 / B26**。

| 交付物 | 语义 | 关键规则 |
|---|---|---|
| **`Graph.draw_mermaid_png()`** | PNG 字节导出（C15） | 零参数 · 返回 `bytes` · 离线不阻断 · 确定性 |
| **占位 PNG 编码器** | 标准库最小 PNG | 签名 + `IHDR` + `IDAT` + `IEND` · 每块 CRC 自洽 |
| **固定示意图标** | v1 的占位画面 | 64×64 · 3 个方框 + 2 条连线 · ≥3 色 · 所有图相同 |
| **PNG 结构判据** | 独立于 IPython / PIL | 块长度 / 类型 / CRC / IDAT 解压 / IEND / 无尾随 |
| **离线证据** | 零出站的可判定形式 | 静态扫描（G26）+ G27 observe-only + socket 夹具 + G28 断网任务 |
| **差分场景组** | 与上游同场景对跑 | D-01…D-10 · 上游缺席 / 网络缺席即 skip |
| **一键验收** | `harness/verification/B23F1/acceptance.py` | 退出码 0/1/2 · pytest 真跑 |

**技术方案（关键落点）**：

| 环节 | 落点 |
|---|---|
| PNG 方法 | L1 `src/freegraph/contracts/graph.py` 的 `Graph.draw_mermaid_png`（**追加**） |
| PNG 编码器 | 同模块私有 `_png_chunk` / `_placeholder_rgb_rows` / `_encode_placeholder_png` |
| 唯一图源 | 先调用 `self.draw_mermaid()`；v1 丢弃文本，但 MUST NOT 另写生成器 |
| 占位画面 | 64×64 RGB8；3 个方框 + 2 条连线；固定调色板（见契约 §2） |
| 契约 | `contracts/png-contract.md`（冻结面） + `contracts/upstream-parity.md` |
| 差分 | `tests/differential/parity_probe.py` 新增 `_run_png_scenarios` + D-01…D-10 |
| 文档 | `README.md` 的 `Graph` 矩阵行 + B23F1 零增量注记；G19 白名单追加 `Graph` |
| 验收 | `harness/verification/B23F1/acceptance.py` + `manual-verification.md` |

**零新增**：运行时依赖 · 公开顶层符号 · 错误类型 · 文件写入 · 环境变量读取 · 门禁编号。
**破冻结面 1 类**（T-1）：`Graph` **仅追加**方法；字段 / 构造 / 不可哈希 / `__all__` 不变。

---

## Technical Context

**Language/Version**: Python **≥ 3.11**（`requires-python = ">=3.11"`）。
PNG 编码只用标准库 `zlib` / `struct`；测试解码只用标准库 `zlib` / `struct` / `binascii`。
**MUST NOT** 使用 3.12+ 专有 typing 构件。

**Primary Dependencies**: **运行时零第三方依赖**（`dependencies = []`）。
开发期：`pytest`（`.venv` · 9.2.0）· 差分：`langgraph==1.2.11`（既有 `differential` 组）。
`pyproject.toml` **零改动** ⇒ G3 / G21 / G22 / G23 恒绿；**无** `[png]` extra。

**上游取证版本（重要）**：
- 行号锚点取自系统 site-packages：`langgraph 1.2.11` + `langchain-core 1.6.3`
  （与本 spec 的 P 表一致）；
- `.venv` 的 `differential` 组解析为 `langgraph 1.2.11` + `langchain-core 1.7.6`
  ⇒ **行为已在本环境重新实测**（离线同抛 `ValueError`）；行号差异登记于
  `research.md` §0.2；**差分判据只断言行为 / 结构，不断言行号**。

**Storage**: N/A（不落盘 · 不写临时文件 · 不读 checkpointer）。

**Testing**:
- `tests/contracts/test_graph_png.py`（**新建**：PNG 结构 / 占位图 / 确定性 / IPython 冒烟）
- `tests/contracts/test_graph.py`（既有字段 / 相等 / mermaid 断言**不改**；可追加 PNG 交叉断言）
- `tests/runtime/test_graph_offline.py`（**扩展**：`draw_mermaid_png` 零出站 / 静态扫描 / 环境变量）
- `tests/runtime/test_graph_png_offline.py`（**新建**：`stream()` 隔离 / 并发 / 无临时文件）
- `tests/runtime/test_graph_png_acceptance.py`（**新建**：一键验收真跑）
- `tests/runtime/test_graph_png_manual_record_guard.py`（**新建**：人工验证记录守卫）
- `tests/facade/test_get_graph.py`（**扩展**：任何运行之前可用 / `xray=True` 同款）
- `tests/facade/test_facade_gates.py`（**扩展**：`MATRIX_ROWS_UPDATABLE_BY_B23F1 = {"Graph"}`）
- `tests/differential/parity_probe.py`（**扩展**：`_run_png_scenarios` + D-01…D-10）
- `tests/differential/test_parity_probe.py`（**扩展**：`test_png_parity_scenarios_meet_their_verdicts`）

**Target Platform**: Linux / macOS / Windows · CPython 3.11+ · **零出站**。

**Project Type**: library（发行名 = 导入名 = `freegraph`）。

**Performance Goals**: **N/A（不设墙钟预算）**。编码固定 64×64 = 12,352 字节原始扫描行，
单次 `zlib.compress`；无 I/O / 无网络。MUST NOT 用耗时做断言。

**Constraints**（主要来自 spec 的 MUST 条目）：

| 约束 | spec 条目 |
|---|---|
| 同名方法 · 零必需参数 · 返回 `bytes` | FR-001 / FR-002 / FR-020 · SC-005 |
| 离线不抛阻断性异常 | FR-003 · SC-001 |
| 合法 PNG（签名 / `IHDR` / CRC / `IDAT` / `IEND` / 无尾随） | FR-004 · SC-002 / SC-012 |
| 可被 `IPython.display.Image` 接受；判据独立于 IPython | FR-005 · SC-006 |
| 标准库 only；零第三方依赖 | FR-006 / FR-009 · SC-004 · G3 / G21 / G23 |
| 实现路径无网络代码；零环境变量 | FR-007 / FR-008 · SC-003 / SC-010 · G4 / G26 / G27 / G28 |
| 固定示意图标（64×64 · 3 方框 + 2 连线 · ≥3 色 · 非单色） | FR-010 · SC-016 |
| 对任何 `Graph` 成功；无 catch-all | FR-011 · SC-008 |
| `draw_mermaid()` 唯一图源；不另写生成器 | FR-012 / FR-013 · SC-013 / SC-014 |
| 同图 / 异图逐字节相同 | FR-014 · SC-007 |
| 仅追加方法；公开面零变化 | FR-015 · SC-015 · T-1 |
| 任何运行之前可用 | FR-016 · SC-009 |
| 离线等价性证据 | FR-017 · SC-001 / SC-003 |
| `target.py` 零改动 + 人工记录 | FR-018 · SC-009 |
| 并发 / 重入成功；无共享可变状态 | FR-019 · SC-011 |
| 新文件署名头 + docstring 首语句 | 宪法原则 X · G30 |
| 人工验证五段式 | 宪法原则 V |

---

## 绿基线记录 + 变红清单（宪法 v1.11.0 的基线义务）

### 基线（**2026-11-20 · 实施前**）

> 必须使用 **`.venv`**（Python 3.11.16 · pytest 9.2.0 · packaging 26.3）。
> 系统 `python3`（3.12）未安装 `freegraph`，不得作为基线。

| 项 | 计数 |
|---|---|
| passed | **1700** |
| skipped | **4** |
| failed | **0** |
| 耗时 | **113.76s** |

```
1700 passed, 4 skipped in 113.76s (0:01:53)
```

4 条 skip = 既有环境 / 可选工具 / Windows 专属路径；**0 failed**。

### 变红清单（**预登记** · 实测后 MUST 逐条核对）

| # | 断言位置 | 变红原因 | 处置（拆分而不删 / 只补注记） |
|---|---|---|---|
| R-01 | `README.md` 的 `Graph` 矩阵行 | B23F1 追加 `draw_mermaid_png()` | 更新「差异说明」列；**等价程度（部分等价）不变**；同步加 `MATRIX_ROWS_UPDATABLE_BY_B23F1 = {"Graph"}`（G19 白名单**只放行这一行**） |
| R-02 | `tests/runtime/test_conditional_edge_surface.py` 模块 docstring | 原文写「`draw_mermaid_png()` 尚未存在」 | 只改注记为「B23F1 已交付」；**不改任何断言** |
| R-03 | `tests/contracts/test_graph.py` | 追加 PNG 测试类 | 既有字段 / 冻结 / 不可哈希 / 相等 / `draw_mermaid` 断言**逐字保留**；新增断言为**追加** |
| R-04 | `tests/runtime/test_graph_offline.py` | 追加 `draw_mermaid_png` 零出站断言 | 既有 `draw_mermaid` / `get_graph` 断言保留；新增为追加 |
| R-05 | `tests/facade/test_get_graph.py` | 追加 PNG 门面断言 | 既有 `get_graph` 断言保留；新增为追加 |
| R-06 | `tests/facade/test_api_snapshot.py` | **不应变红**（门面快照只含 `freegraph.graph` 符号） | 若变红 ⇒ 检查是否误加顶层符号；MUST NOT 用 `--update-api-snapshot` 掩盖 |
| R-07 | `tests/facade/test_facade_gates.py` 的 G19 | README `Graph` 行更新 | 追加 B23F1 白名单；等价程度**不得变差**；其余 18 行**逐字未改** |
| R-08 | `tests/facade/test_compiled_graph.py` / `tests/runtime/test_conditional_edge_surface.py` | `vars(compiled)` / 公开符号面 | **不应变红**；`Graph` 方法不是 `compiled` 字段、不是顶层符号 |
| R-09 | `harness/verification/B23F1/manual-verification.md` | 新建人工记录 | 五段式 + A1–A4 + `B23F1 acceptance: PASS` + T-1 授权来源 |
| R-10 | `harness/demo/visualization.py` | B23F1 后 V4 / V6 从「跳过」转「真跑」 | 期望退出码 **0**；若失败先修 PNG，**不得**改脚本 |
| R-11 | `harness/demo/README.md` | 仍写「`draw_mermaid_png` 未交付」 | 只更新 PNG 相关状态为「B23F1 已交付」；**不越界**改其他 feature 的状态 |

**MUST NOT 变红**（不破面）：
- `target.py`（只读基准）· G1 / G2 / G3 / G4 / G5 / G21 / G22 / G23 / G26 / G27 / G28 / G29 / G30
- G7 公开符号面（`freegraph.graph.__all__` 仍 **8**；契约层仍 **22**；`runtime` 仍 **23**）
- `vars(compiled)` 仍 **11** 键
- `pyproject.toml`（零改动 · 无 `[project.optional-dependencies]`）
- `tests/contracts/test_graph.py` 的字段 / 冻结 / 不可哈希 / 相等断言
- `tests/facade/test_api_snapshot.py` 的入库快照
- `tests/runtime/test_graph_export.py` / `tests/facade/test_get_graph.py` 的既有图导出断言

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 宪法条款 | 门禁化落点 | 状态 |
|---|---|---|
| 原则 I（零 LangSmith / 零出站 / 零环境变量） | FR-007 / FR-008 / FR-013 · G4 / G26 / G27 / G28 | ✅ |
| 原则 II（零 LangChain · 状态语义等价） | 零新增依赖 · G3 / G21 / G22 / G23 · P-01…P-14 / D-01…D-10 | ✅ |
| 原则 III（验收契约优先 · `target.py` 只读） | `target.py` **零改动**；`visualization.py` V4 / V6 真跑；`target.py` diff 断言常驻 | ✅ |
| 原则 IV（可诊断性 · 可视化不阻断） | PNG 离线永不因网络阻断；`draw_mermaid()` 仍纯本地 | ✅ |
| 原则 V（人工验收） | 五段式 `harness/verification/B23F1/manual-verification.md` + 零出站证据 | ✅ |
| 原则 VI（规格驱动 · 判据级覆盖） | FR-001…FR-020 / SC-001…SC-016 ↔ 测试 / 验收 / 差分 | ✅ |
| 原则 VII（职责边界 · C15） | v1 占位 PNG；真实渲染归 v2 / B26；`mermaid.ink` 永久排除 | ✅ |
| 原则 VIII（证据与术语） | `research.md` E-1…E-8 实测 + `contracts/upstream-parity.md` P/X/D 三表一致 | ✅ |
| 原则 IX（许可证 / 商标） | 零新增依赖 ⇒ `THIRD_PARTY_NOTICES` 零变更；PNG 为自有编码 | ✅ |
| 原则 X（署名头 / 文档） | G30 · README 兼容矩阵 + B23F1 零增量注记 | ✅ |
| 原则 XI（上游优先） | 方法挂载 / 返回类别 / 文本前置照抄；偏离 X-01…X-05 如实登记 | ✅ |
| 原则 XII（最优设计 / 零重复载体） | 复用 `draw_mermaid()`；不另写生成器；不引入第二份图模型 | ✅ |
| 立项书 §5.1 **ARCH-1**（L3 → L1 单向；L1 契约层只依赖标准库） | `contracts/graph.py` 只 import `struct` / `zlib`（标准库）；零内部 import | ✅ |
| 立项书 §5.1 **ARCH-3**（跨层只经 Protocol + 纯数据类） | `draw_mermaid_png` 是 `Graph` 的**纯函数式**方法；无新协议 / 无新数据类 | ✅ |
| 运行时基线（3.11 · typing 上限） | Technical Context 逐项 ≤ 3.11 · G9 | ✅ |
| 依赖白名单 / 黑名单 | 零新增运行时依赖；`mermaid.ink` 不在实现路径 | ✅ |

**破冻结面登记**（授权来源：B22F1 契约 §8 + 本 feature 提示词 · 承接方 B23F1）：

| # | 冻结面 | 处置 |
|---|---|---|
| T-1 | B2F1 `Graph` 类型面（2 字段 · 不可哈希；B22F1 已追加 `draw_mermaid`） | **仅追加** `draw_mermaid_png() -> bytes`；字段 / 构造 / 不可哈希 / `__all__` / `draw_mermaid` 语义全部不变 |

> **不新增公开顶层符号**：`draw_mermaid_png` 是 `Graph` 的实例方法；
> 私有 PNG 助手不进 `__all__`；`freegraph.__all__` / `freegraph.graph.__all__` /
> `freegraph.contracts.__all__` / `freegraph.contracts.graph.__all__` 均不变。

---

## Project Structure

### Documentation (this feature)

```text
specs/b23f1-draw-mermaid-png-offline/
├── plan.md                       # 本文件
├── research.md                   # Phase 0 · 决策 + 实测证据
├── data-model.md                 # Phase 1 · 数据形状
├── quickstart.md                 # Phase 1 · 验证指南
├── contracts/
│   ├── png-contract.md           # PNG 方法 / 字节格式 / 占位图的冻结口径
│   └── upstream-parity.md        # P / X / D 三表 + 实测
├── checklists/
│   └── requirements.md           # clarify 后的质量检查表
└── tasks.md                      # Phase 2（/speckit.tasks）
```

### Source Code (repository root)

```text
src/freegraph/
├── contracts/
│   ├── graph.py                  # L1：Graph.draw_mermaid_png + 私有 PNG 助手（**唯一源码改动**）
│   └── __init__.py               # 不改导出面
├── graph.py                      # L2 门面：不改签名 / 不新增符号
└── _stategraph.py                # L3：不改（get_graph 已返回 Graph）

tests/
├── contracts/
│   ├── test_graph_png.py         # 新建：PNG 结构 / 占位图 / 确定性 / IPython 冒烟
│   └── test_graph.py             # 既有断言不改；可追加交叉断言
├── runtime/
│   ├── test_graph_offline.py     # 扩展：draw_mermaid_png 零出站 / 静态扫描 / 环境变量
│   ├── test_graph_png_offline.py # 新建：stream 隔离 / 并发 / 无临时文件
│   ├── test_graph_png_acceptance.py       # 新建：一键验收真跑
│   ├── test_graph_png_manual_record_guard.py  # 新建：人工记录守卫
│   └── test_conditional_edge_surface.py   # R-02：只改 docstring 注记
├── facade/
│   ├── test_get_graph.py         # 扩展：任何运行之前可用 / xray 同款
│   └── test_facade_gates.py      # R-07：G19 白名单追加 Graph
└── differential/
    ├── parity_probe.py           # 扩展：_run_png_scenarios + D-01…D-10
    └── test_parity_probe.py      # 扩展：PNG 差分入口

harness/verification/B23F1/
├── acceptance.py                 # 新建：一键验收（A1–A4）
└── manual-verification.md        # 新建：五段式 + T-1 授权来源 + 零出站证据

README.md                         # R-01：Graph 矩阵行 + B23F1 零增量注记
harness/demo/README.md            # R-11：PNG 交付状态更新（只改 PNG 相关）
```

**Structure Decision**: 单项目（`src/freegraph` + `tests`）。
`draw_mermaid_png` **必须**与 `Graph` 同模块（L1 `contracts/graph.py`）——否则 L1 反向
import L3（ARCH-1 违规）；PNG 编码器是**同模块私有助手**，不进公开面。
`_stategraph.py` / `graph.py` / `contracts/__init__.py` **零改动**。

---

## Phase 0：Outline & Research

**输出**：[research.md](./research.md)

要解决的设计点（**全部已有唯一裁定**，无 `NEEDS CLARIFICATION`）：

1. 占位图的精确形状：64×64 · 3 个方框 + 2 条连线 · 3 色调色板 · 不反映真实图。
2. PNG 字节格式：签名 / `IHDR` / `IDAT` / `IEND`；无附属块；CRC；filter 0；zlib。
3. 零网络路径：无网络 import / 调用；不以「捕获网络异常」实现离线。
4. 唯一图源：先调用 `self.draw_mermaid()`；v1 丢弃文本；不另写生成器。
5. 失败信号：v1 零参数；对任何 `Graph` 成功；内部 bug 暴露（无 catch-all）。
6. 确定性：同图 / 异图均逐字节相同；不依赖随机数 / 时间 / 环境 / 文件。
7. 放置位置：L1 `contracts/graph.py`；私有助手；零公开符号。
8. 验证策略：结构判据（非 golden 哈希）+ IPython 可选冒烟 + G28 断网任务。
9. 差分策略：freegraph-only 场景 + 上游离线模拟；网络依赖断言 skip。
10. 文档 / 门禁：README `Graph` 行 + G19 白名单 + `visualization.py` V4 / V6。
11. 上游版本差异：系统 1.6.3 行号 vs `.venv` 1.7.6 行为；只断言行为。
12. T-1 的回溯修订与基线变红清单。

---

## Phase 1：Design & Contracts

**输出**：[data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

### 数据形状（摘要）

- `Graph(nodes, edges)` 字段不变；**仅追加**无状态方法 `draw_mermaid_png() -> bytes`。
- 占位图 = **固定常量**：64×64 RGB8；调色板 / 方框 / 连线坐标见契约 §2。
- PNG 字节 = 签名 + `IHDR`（13 字节）+ `IDAT`（zlib）+ `IEND`（0 字节）；
  **无** `tEXt` / `gAMA` / `sRGB` 等附属块。
- 无新的公开数据类 / 协议 / 错误类型；无编译期快照改动。

### 接口契约

- [contracts/png-contract.md](./contracts/png-contract.md)：
  `draw_mermaid_png` 的**唯一权威**口径（签名、调用流、占位图、字节格式、
  失败信号、不变量、测试判据、下游接口）。
- [contracts/upstream-parity.md](./contracts/upstream-parity.md)：
  P-01…P-14 / X-01…X-05 / D-01…D-10 + 实测 E-1…E-8。

### 验证指南

- [quickstart.md](./quickstart.md)：最小 PNG / 结构判据 / 断网 / 差分 / 一键验收 /
  `visualization.py` 的可运行步骤与预期输出。

---

## 关键算法（设计级伪代码）

```text
draw_mermaid_png(self) -> bytes:
    # 1) 唯一图源（FR-012）：先取 mermaid 文本；v1 不把它像素化
    self.draw_mermaid()                 # 文本被丢弃；MUST NOT 另写生成器
    # 2) 固定占位图（不读取 self.nodes / self.edges）
    rows = _placeholder_rgb_rows()      # 64×64×3 字节；filter 0 逐行
    # 3) 最小 PNG 编码（标准库）
    return _encode_placeholder_png(rows)
```

```text
_placeholder_rgb_rows() -> bytes:
    canvas = 64×64 全部填 BACKGROUND
    for (x0, y0, x1, y1) in BOXES:       # 3 个方框
        fill interior BOX_FILL; draw 1px border INK
    for (x0, x1, y) in CONNECTORS:       # 2 条连线
        draw 1px horizontal line INK
    return bytes(filter_byte + RGB row for each row)   # filter = 0

_encode_placeholder_png(rows) -> bytes:
    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", 64, 64, 8, 2, 0, 0, 0)
    idat = zlib.compress(raw, 9)
    return PNG_SIGNATURE + chunk("IHDR", ihdr) + chunk("IDAT", idat) + chunk("IEND", b"")

chunk(type, data):
    body = type + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
```

```text
# 判据（tests/contracts/test_graph_png.py）
parse chunks:
    assert signature == 89 50 4E 47 0D 0A 1A 0A
    assert first chunk == IHDR and len == 13
    assert width == height == 64; bit_depth == 8; color_type == 2
    assert compression == filter == interlace == 0
    for chunk: assert len(data) matches; assert type is 4 ASCII; assert CRC matches
    assert IDAT exists; raw = zlib.decompress(idat); len(raw) == 64 * (1 + 64*3)
    for row: assert raw[y*(1+64*3)] == 0
    assert last chunk == IEND and len == 0 and no trailing bytes
    colors = set(RGB tuples); assert len(colors) >= 3 and len(colors) != 1
```

---

## Complexity Tracking

> **仅登记破冻结面与已裁定偏离**；无其它复杂度豁免。

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `Graph.draw_mermaid_png` 追加（T-1） | 固定脚本调用 `get_graph(...).draw_mermaid_png()`；C15 要求方法同名 | 模块级函数 `draw_mermaid_png(graph)` ⇒ 固定脚本必须改（违反只读基准） |
| v1 只交付占位图（X-03） | 宪法 v1.7.0：v1.0 无 extra、零依赖；真实渲染归 v2 | 引入 `playwright` / `pillow` ⇒ 破零依赖 / 许可证红线 |
| 固定示意图标而非真实拓扑（X-03） | v1 的交付面是「合法 PNG + 离线不阻断」，不是「真实图渲染」 | 读取真实节点 / 边画拓扑 ⇒ 提前拉入 v2 的真实渲染，工作量与边界失控 |
| 无参数（X-01 / X-02） | v1 占位图无样式 / 网络 / 文件语义；避免误导性 `draw_method=API` | 照搬上游参数族 ⇒ 暴露网络入口 / 文件写入，与零出站冲突 |

---

## Re-check（Phase 1 后）

| 检查 | 结论 |
|---|---|
| 分层：L1 `contracts/graph.py` 只 import 标准库；零内部 import | ✅ |
| 零出站：无 `socket` / `http` / `urllib` / `requests` / 子进程；`mermaid.ink` 不出现 | ✅ |
| 公开面：`__all__` 不变；G7 仍 **8**；契约层仍 **22**；`runtime` 仍 **23** | ✅ |
| 冻结面：T-1 有 FR + 授权来源 + 变红清单 | ✅ |
| 判据级覆盖：FR-001…FR-020 ↔ SC-001…SC-016 ↔ D-01…D-10 | ✅ |
| 上游证据：P/X/D 三表一致；E-1…E-8 实测（含 1.6.3 / 1.7.6） | ✅ |
| 人工门禁：五段式记录 + `B23F1 acceptance: PASS` | ✅ |
| 断网门禁：新用例**无需**加入 `offline_exclusions.txt`（不建立真实连接） | ✅ |

---

## 后续（Phase 2 · `/speckit.tasks`）

任务 MUST 至少覆盖：

1. T-1 的回溯修订（`Graph` 方法 + README 矩阵 + G19 白名单 + R-02 注记）。
2. 私有 PNG 编码器 + `draw_mermaid_png`（64×64 / 3 方框 + 2 连线 / CRC / zlib / filter 0）。
3. 契约测试（结构 / 调色板 / 确定性 / `draw_mermaid` 唯一图源 / IPython 冒烟）。
4. 离线测试（socket 夹具 / 静态扫描 / 环境变量 / `stream()` 隔离 / 并发 / 无临时文件）。
5. 门面测试（任何运行之前可用 / `xray=True` 同款）+ 差分场景 D-01…D-10。
6. 一键验收 + 人工验证记录 + `visualization.py` V4 / V6 + `harness/demo/README.md` PNG 状态。
7. 变红清单逐条核对；基线重跑（`.venv/bin/python -m pytest -q tests/`）；
   G21 / G22 / G23 / G26 / G27 / G28 / G29 / G30 全跑并记录退出码。

---

## 2026-12-17 增量计划：真实渲染（B33F1 内核接线 · 占位退役 · 串行步 26）

> **唯一权威** = [spec.md](./spec.md) 文末增量节
> `## 2026-12-17 B23F1 真实渲染（增量 · 串行步 26 · spec 已裁定 · plan / tasks 已就位）`
> （裁定 11 / 12 / 13 · FR-021…FR-030 · SC-017…SC-022 · D-11…D-13 · T-2 / T-3 ·
> E-09…E-21 · §7 回溯义务表 · §8 扫描清单 · §11 待定项 P-1…P-5）
> ⇒ 本节只**承接**设计与落点（**不**复制判定表 / 判词）·
> **拆分而不删**（M2 占位版计划全文保留 = 历史基线）。
> 决策点已全部闭合（clarify 轮 2026-12-17 · 裁定 11 = A 零参 / 裁定 12 = A 簇框 /
> 裁定 13 = A 惰性 import + 具名例外）⇒ **零 NEEDS CLARIFICATION**；
> spec §11 的 5 个 plan 待定项在本节全部钉死（D-13…D-18 · 见 [research.md](./research.md) §4）。

### 增量 Summary

**交付什么**：`Graph.draw_mermaid_png()` 从「固定示意图标占位」升级为「**真实图形
渲染**」——① **接线**：方法体改调 `freegraph.rendering.render_png(self)`（默认
`RenderOptions()` · renderer-contract §10 唯一路径 · 惰性 import · T-3 具名例外）；
② **内核簇盒布局扩展**（裁定 12 · T-2）：xray 前缀派生簇归属 → 簇盒几何 →
SVG/PNG 分层绘制（**零新增依赖 / 零新增资产 / 零公开符号**）；③ **占位退役 +
判词翻转批**（FR-009/010/014 后半 / SC-012/016 / D-07 / X-03 / 死代码注记）；
④ **验收面同批**（差分 D-11…D-13 + acceptance 翻转 + demo 扩展 + 9 红点处置）。

**零重造红线**：布局 / PNG 编码 / 字体全复用 B33F1 已交付实现；簇派生**复用 L1 既有
`_cluster_ancestors`**（`contracts/graph.py:167` · 与 `draw_mermaid` 结构簇框同一算法
= 图源同构 · 原则 XII 零重复载体）；MUST NOT 另写渲染路径 / mermaid 生成器。

**改动源文件面**（对照 M2 的「唯一源码改动」）：
`src/freegraph/contracts/graph.py`（方法体 + 死代码注记 + docstring 注记）·
`src/freegraph/rendering/_layout.py` / `_svg.py` / `_png.py`（簇盒 · T-2）·
`tests/contracts/test_architecture.py`（G2 豁免 · T-3）·
`harness/scripts/gates/gate_G25_import_graph.py` + `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md`
（T-3 例外）。**`rendering/_options.py` / `_font.py` / `_stategraph.py` /
门面 / `pyproject.toml` / `target.py` 零改动**；`rendering/__init__.py` 零改动
（仅允许 docstring 注记 · T056 · 2026-12-17 analyze 轮订正）。

### 设计决策（续接 research.md D 编号 · 详表见 [research.md](./research.md) §4）

| # | 决策 | 要点（一句话） | 依据 |
|---|---|---|---|
| **D-13** | 接线机制 = **方法内惰性 import + G2 镜像豁免 + G25 注册表例外**（P-2 钉死） | `draw_mermaid_png` 方法体内 `from freegraph.rendering import render_png`；G2 在 `scan_internal_imports` 侧加 **`PNG_WIRING_EXCEPTED = {"graph.py": "freegraph.rendering"}`**（镜像既有 `OTLP_EXCEPTED_FILES` 先例 · `test_architecture.py:121`）；G25 走层注册表新例外 **`png-wiring-L1-L3`**（`allow()` 加同名分支 · 精确到目标模块 = `freegraph.rendering` · 镜像 `trace-wiring-L3-L5`）；MUST NOT `importlib` 绕行 | 裁定 13 · T-3 |
| **D-14** | 簇归属 = **复用 L1 `_cluster_ancestors` 前缀链**（P-4 钉死） | 渲染器 `_layout.py:11` 既有 `from freegraph.contracts.graph import ... _metadata_entries` 同款私有助手复用先例 ⇒ 追加 `_cluster_ancestors`；**簇 = 前缀链 · 无 xray 特判**（用户 id 自带 `:` 同样成簇 = `draw_mermaid` 既有口径 · 图源同构）；**末段重名 ⇒ `ValueError` 与 `draw_mermaid` 同判词**（`_validate` 增补同款预扫描 · D-19 先例口径） | 裁定 12 · E 探针 2026-12-17 |
| **D-15** | 簇盒布局 = **同层簇连续排序 + 簇包围盒（含标签行）+ 嵌套外盒先画**（P-3 钉死） | ① 每层内节点排序键 = `(簇首现序 or -1, input_index, id)`（同簇成员同层相邻 ⇒ 盒不交叠兄弟簇）；② 簇盒 = 成员盒并集包围盒 + `cluster_padding` + 顶部标签行（`prefix.rsplit(":",1)[-1]`）；③ 嵌套簇 = 父盒先画 / 子盒后画（ painter 序）；④ 画布 = 节点 ∪ 簇盒 ∪ 边路径 ∪ 标签 并集 + margin（§5.5 扩展）；⑤ 样式 = **模块级私有常量**（浅底 + 描边 + 标签色）——**MUST NOT 新增 `RenderOptions` 字段**（公开快照零改动 · SC-020） | 裁定 12 · SC-020 |
| **D-16** | SVG/PNG 绘制契约 = **`<g id="clusters">` 先行 + `data-cluster-id` 标识** | SVG：`clusters` 组插在 `edges` 组**之前**（背景 → 簇盒 → 边 → 节点）；每簇 `<g data-cluster-id="<前缀>">` + `<rect>` + 标签 `<text>`（§6.3 `data-*` 纪律 · B34F1 消费口径 · `data-cluster-id` 存原始字符串 XML 转义）；PNG：同序填充（簇盒 → 边 → 节点 · 同一 `Layout`）；`xray=False` / 无前缀图 ⇒ 无 clusters 组（输出与增量前**逐字节相同** = 零回归判据） | renderer-contract §6.3 · FR-023 |
| **D-17** | 占位死代码 = **仅退役注记 · 不物理删除**（P-1 钉死） | `_encode_placeholder_png` / `_placeholder_rgb_rows` / `_png_chunk`（如仅被占位路径使用）保留 + docstring 注记「历史（M2 占位版）· 2026-12-17 起退役 · 现行实现 = `render_png` 接线」；删除属**破坏性清理** ⇒ 归后续专项（若有）· 本增量 MUST NOT 顺手删（宪法 v1.14.0 拆分而不删） | FR-030 |
| **D-18** | 差分 skip 策略 = **沿用 `FREEGRAPH_ALLOW_UPSTREAM_PNG` 既有闸门**（P-5 钉死） | D-12 上游簇框对照仅在 env 置 1 且网络可用时跑（`test_parity_probe.py:359-366` 既有纪律）；缺省 skip；freegraph 侧断言全部**本地判定**（SVG 结构投影 + PNG 结构判据） | B5F2 纪律 · spec §5 |

### 技术路线（增量 · 内核零重造 · 落点逐条可核）

| 关注点 | 落法 | 依据 |
|---|---|---|
| **接线** | `contracts/graph.py::draw_mermaid_png`：docstring 更新（真实渲染 · T-2/T-3 注记）+ 方法体 `from freegraph.rendering import render_png` → `return render_png(self)`；**签名 / 挂载点 / 返回类别零变化**（T-1 处置注记）；模块 docstring `:13`「零 freegraph 内部 import」加例外注记 | FR-021 / FR-024 · 裁定 13 |
| **簇派生** | `_layout.py` 顶部 import 追加 `_cluster_ancestors`（L3→L1 合法）；`_validate` 增补末段重名预扫描（与 `draw_mermaid` 同 ValueError 口径）；新增私有 `_cluster_groups(nodes) -> tuple[ClusterSpec, ...]`（首现序 · 嵌套树） | D-14 · 图源同构 |
| **簇盒布局** | `build_layout` 扩展：层内排序键改簇连续（D-15①）→ 成员定位后算簇盒（D-15②③）→ 画布并集扩 margin（D-15④）；`Layout` 增私有 `clusters` 字段（**内部 dataclass · 非公开符号**）；无簇图 ⇒ `clusters = ()` ⇒ 输出逐字节不变（回归锚） | D-15 · SC-018 |
| **SVG / PNG** | `_svg.py`：`clusters` 组先行 + `data-cluster-id`；`_png.py`：簇盒矩形填充（圆角近似 = 直角填充 + 描边 · 位图无圆角原语时以直角为准 · 实现轮定）；同一 `Layout` 消费（MUST NOT 独立布局） | D-16 · renderer-contract §7 |
| **门禁（T-3）** | `test_architecture.py`：`PNG_WIRING_EXCEPTED` 常量 + `_check_internal_target` 分支（文件 + 目标双精确）+ **门禁自检用例追加**（喂临时违规目录证明豁免不泛化）；`gate_G25` `allow()` 加 `png-wiring-L1-L3` 分支；`layer-registry.md` §1 `contracts/` 行例外列 + §2 例外说明行 | 裁定 13 |
| **契约（T-2）** | `specs/b33f1-local-graph-renderer/contracts/renderer-contract.md`：**§5 增量修订节**（簇盒语义 · 原条款保留 + 注记）+ §10 接线兑现注记 + §11「不做子图展开/折叠」边界注记（簇盒 ≠ 展开/折叠）；**B33F1 源码的 §11「不改 draw_mermaid_png」指 B33F1 自身不改** ⇒ 无需改 B33F1 代码 | spec §7 · T-2 |
| **占位退役** | `contracts/graph.py` 死代码注记（D-17）；`test_graph_png.py` 9 红点按 spec §8 处置方向翻转；`acceptance.py` 尺寸判据翻转为内核语义 | FR-030 · spec §8 |
| **差分** | `parity_probe.py`：D-07 翻转为 D-07′（同图同字节）+ 新增 D-11（内容相关）/ D-12（簇分组 · D-18 skip 纪律）/ D-13（图源同构静态断言：`_layout` 源内无 `draw_mermaid` 调用 + PNG/mermaid 节点边集合一致） | spec §5 |
| **验收 / demo** | `harness/verification/B23F1/acceptance.py` 翻转 + `manual-verification.md` 增量节；`harness/demo/visualization.py` 增「内容相关 + 簇框」目检项（`target.py` 只读） | 义务 ② |
| **销账 / 承接** | COMPAT :51/:111/:180/:239/:275 五行；B22F1 承接回填（README :170 段 + 提示词初稿 + B22F1 spec §12 注记 + E-24）；B25F1/B34F1/B30F1 提示词初稿承接注记 | spec §7 |

### 增量冻结断言扫描清单（承接义务 ① · 2026-12-17 沙箱实测）

**基线（本轮实测 · `.venv` · 全绿）**：`pytest tests/` = **3903 passed / 17 skipped /
0 failed**（spec E-21）。**红点 = spec §8 的 9 处（①…⑨）+ 本节新增 2 处**：

| # | 断言位置 | 变红原因 | 处置 |
|---|---|---|---|
| R-12 | `src/freegraph/contracts/graph.py:13` 模块 docstring「本模块**零** freegraph 内部 import」 | 接线引入函数级 `freegraph.rendering` import | 加注记「唯一例外 = `draw_mermaid_png` 惰性接线（T-3 `png-wiring-L1-L3`）」；**正文不删** |
| R-13 | `tests/contracts/test_architecture.py` G2 门禁自检（gate 有效性用例） | 豁免常量引入后自检口径 | 追加豁免精确性自检（临时目录违规仍红 · 镜像 OTLP 自检形态）；既有自检**不改** |

**MUST NOT 变红（本轮实测核对）**：G1 惰性两件（`test_importing_top_level_loads_only_itself` /
`test_importing_contracts_loads_no_internal_layer`——函数级 import 不在模块加载期触发）·
`test_png_runtime_does_not_load_langchain_family`（rendering 零 langchain import）·
G25 既有真值表用例（新例外只加分支不改旧判）· 计数门禁（门面 11 / 契约层 50 / runtime 32 /
机读段 57）· `public-api-snapshot.txt`（裁定 11 零参 + D-15 零新字段）·
`test_b33f1_*` 全部内核用例（**无簇图输出逐字节不变** = D-15 回归锚 · 有簇图新增断言为追加）·
`target.py`（只读）· `harness/verification/B25F1/fake_round.py` / `test_b25f1_final_acceptance.py`
（签名判据恒绿）。

⚠️ **实现轮义务**：上表为 plan 轮实测初值；实现完成后 MUST **全量重跑**并按「拆分而不删」
处置（新红点 ⇒ 登记再处置 · MUST NOT 只凭推理 · 宪法 v1.11.0）。

### 关键算法（设计级伪代码 · 簇盒布局增量）

```text
build_layout(graph, options, atlas):        # 增量处标 ▲
    nodes, edges = _validate(graph)          # ▲ 增补：簇末段重名 ⇒ ValueError（D-14 同 draw_mermaid 口径）
    ...（回边 / 分层 / 节点盒 = 现有算法逐字不动）...
    ▲ clusters = _cluster_groups(nodes)      # 复用 L1 _cluster_ancestors · 首现序 · 嵌套树；空 ⇒ ()
    ▲ 层内排序键 = (cluster_first_seen(node) or -1, input_index, id)   # D-15①
    ...（现有分层定位不动）...
    ▲ for c in clusters（外→内）:             # D-15②③
          c.box = 成员盒并集 ∪ 标签行 + cluster_padding
    ▲ canvas = (节点 ∪ 簇盒 ∪ 边路径 ∪ 标签) 包围盒 + margin   # D-15④ · §5.5 扩展
    return Layout(..., clusters)             # 内部字段 · 非公开符号

draw_mermaid_png(self) -> bytes:             # 接线后全体
    from freegraph.rendering import render_png   # 惰性 · T-3 例外 · G1 不破
    return render_png(self)                       # 默认 RenderOptions() · §10 唯一路径
```

### Constitution Check（增量复核 · Phase 1 后再核）

| 原则 | 增量检查 | 结论 |
|---|---|---|
| I / II · 零出站 / 内核纯净 | 接线目标 `freegraph.rendering` 零网络代码（B33F1 已判）· 渲染路径零第三方 import · `mermaid.ink` 排除不变（FR-028） | ✅ |
| III · `target.py` 只读 | 零改动；无参调用原样可用（FR-002 保持） | ✅ |
| V · 人工验收 | `harness/verification/B23F1/` 同批 + manual 增量节；T-2/T-3 追认载体 = spec Session 2026-12-17 | ✅ |
| VI · 判据级覆盖 | FR-021…FR-030 ↔ SC-017…SC-022 ↔ D-11…D-13 ↔ 9 红点处置 | ✅ |
| VII · 职责边界 / ARCH-1 | T-3 = **注册表声明的具名例外**（非硬编码 · 非绕行）；G1 惰性不变量保持（SC-022） | ✅ |
| VIII · 证据 | E-09…E-21 全实测（含 1.9.1 行号重核 + 版本漂移登记）；行为断言零纯推理 | ✅ |
| IX · 许可证 | 零新增依赖 / 零新增资产 ⇒ `THIRD_PARTY_NOTICES` 零变更；字体图集复用（Apache-2.0 已在册） | ✅ |
| X · 文档合规 | COMPAT 五行销账 + B33F1 契约 §5/§10 修订 + 承接回填（spec §7 义务表） | ✅ |
| XI · 上游优先 | 图源同构（§10 取代文本口径）· 簇语义照抄 subgraph 分组（结构判据）· 上游 12 参数不开放 = 裁定 11（零出站前提） | ✅ |
| XII · 最优设计 / 零重复载体 | 簇派生复用 `_cluster_ancestors`（非复制）· 布局/编码/字体零重造 · 无第二渲染路径 | ✅ |

**增量破冻结面登记**（授权来源：spec 裁定 11/12/13 · 用户 2026-12-17 拍板）：

| # | 冻结面 | 处置 |
|---|---|---|
| T-1（既有） | B2F1 `Graph` 类型面 | **零新增破面**：签名 / 挂载 / 返回类别不变，仅内部实现替换（处置注记） |
| **T-2**（新） | B33F1 renderer-contract **§5** | 簇盒布局语义增补（原条款拆分而不删）+ §10 兑现注记 |
| **T-3**（新） | **G2** + **G25 / 层注册表** | `png-wiring-L1-L3` 精确例外（单一文件 · 单一方向 · 单一目标）+ 镜像 OTLP 先例的豁免实现 + 门禁自检追加 |

### Complexity Tracking（增量追加）

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| L1 → L3 惰性 import（T-3） | renderer-contract §10 指名接线；固定脚本调用点在 `Graph` 方法上 | `importlib` 绕行 ⇒ 绕过门禁 + 与 D-18 先例相悖留死账；挪层 ⇒ 破 B2F1/T-1 + 偏离上游挂载点 |
| 内核簇盒扩展（T-2） | 裁定 12：可视化是项目目标；依赖/体积经质询确认无障碍 | 平铺 + 登记 owner ⇒ 用户已明确否决（「提升可视化能力是目标之一」） |
| 死代码仅注记不删（D-17） | 宪法 v1.14.0「拆分而不删」 | 顺手物理删除 ⇒ 破坏已发布代码的可追溯性（治理死账） |

### 后续（Phase 2 · `/speckit.tasks` 增量任务化）

任务 MUST 至少覆盖（编号续接既有 tasks 最大号）：

1. **T-3 门禁批**：`PNG_WIRING_EXCEPTED` + G2 分支 + 自检用例；`gate_G25` 分支；
   `layer-registry.md` 登记（先于接线合入 · 否则 G2/G25 红）。
2. **接线**：`draw_mermaid_png` 方法体替换 + docstring 注记（R-12）+ 死代码退役注记（D-17）。
3. **T-2 契约批**：renderer-contract §5 增量修订节 + §10/§11 注记（拆分而不删）。
4. **内核簇盒**：`_validate` 重名预扫描 + `_cluster_groups` + `build_layout` 扩展 +
   `Layout.clusters` + `_svg.py` clusters 组 + `_png.py` 簇盒填充（D-14…D-16）。
5. **测试批**：9 红点翻转（spec §8 ①…⑨）+ 簇盒新单测（嵌套 / 空簇 / xray=False 回归锚 /
   确定性 / 重名 ValueError）+ SC-022 G1 惰性用例 + 内容相关差分 D-11…D-13。
6. **验收批**：`acceptance.py` 翻转 + `manual-verification.md` 增量节 + `visualization.py`
   扩展 + demo 真跑。
7. **销账 / 承接批**：COMPAT 五行 + B22F1 回填四件 + B25F1/B34F1/B30F1 注记 +
   `upstream-parity.md` / `png-contract.md` 增量修订节复核。
8. **收尾**：全量重跑（基线 3903 → 增量后全绿）+ R-12/R-13 核对 + G 门禁全批退出码记录 +
   spec §12 自查逐项勾验。
