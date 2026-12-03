# Implementation Plan: B33F1 · 纯本地图渲染器（SVG / PNG）

**Branch**: `b33f1-local-graph-renderer`（**未创建分支** —— 本仓库无
`.specify/extensions.yml` ⇒ 无 `before_plan` 钩子；既有 feature 同样在 `main` 上开发）
| **Date**: 2026-12-03 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/b33f1-local-graph-renderer/spec.md`

**feature ID**: `B33F1`（V1-UP · **串行第 1 步** · 无硬前置 · 上游消费者：**B23F1**（真实
`draw_mermaid_png`）· **B34F1**（IDE 静态视图））

---

## Summary

交付 **`freegraph.rendering`**：一个**纯 Python 标准库、零第三方运行时依赖、零出站**的
图渲染内核，直接读取 freegraph 自有的 `Graph`，输出 **SVG 文本**与 **PNG 字节**。

1. **L3 新模块** `src/freegraph/rendering/`：`render_svg()` / `render_png()` /
   `RenderOptions`；不新增 `Graph` 方法、不改 `freegraph.graph` 的 8 符号门面。
2. **确定性分层布局**：DFS 识别回边 → DAG 最长路径分层 → 同层按输入序 / id 稳定排序；
   节点盒、边路径、箭头、标签位置全部整数化、可复现。
3. **SVG**：手动生成合法 XML；节点 / 边带稳定 `data-*` 标识；普通边实线、条件边虚线 +
   标签；完整 Unicode 文本；零外部资源。
4. **PNG**：标准库 `zlib` + `struct` 编码 RGB8；与 SVG 共用同一布局；固定压缩级别 /
   filter / 无时间戳。
5. **UTF-8 字体资产**：源码内置 **Droid Sans + Droid Sans Fallback（Apache-2.0）+ Baekmuk-dotum（BSD-3，韩文补充）** 的 16px 字体 / 18×22 1-bit 位图字体集（`font_atlas.bin`）；中文 / 日文 / 韩文 + 拉丁 + 常用符号可读；
   emoji / 极罕见字按契约回退；字体资产登记 `THIRD_PARTY_NOTICES`。
6. **零第三方 Python 依赖 / 零出站 / 零环境变量 / 零文件副作用 / 零系统字体发现**。
7. `Graph.draw_mermaid()` 与 `Graph.draw_mermaid_png()` **保持原行为**；真实 PNG 接线归
   **B23F1**。

| 交付物 | 语义 | 关键规则 |
|---|---|---|
| `freegraph.rendering.render_svg()` | `Graph` → 合法 SVG 文本 | 完整节点 / 边 / 条件边 / metadata · 稳定 `data-*` |
| `freegraph.rendering.render_png()` | `Graph` → 合法 PNG 字节 | RGB8 · 同一布局 · 非占位图 |
| `RenderOptions` | 最小样式集 | 纯数据 · 非法值 `ValueError` · 确定性 |
| 布局内核 | 节点坐标 / 边路径 / 箭头 / 画布 | 回边 / 自环 / 平行边 / 空图 / 环 |
| 字体资产 | Apache-2.0 CJK 位图字体集 | 中文可读 · emoji / 极罕见字回退 |
| SVG 稳定标识 | `data-node-id` / `data-source` / `data-target` / `data-conditional` | 供测试与 B34F1 |
| 差分场景 | 与上游语义 / 结构对照 | D-01…D-10 · 上游缺席即 skip |
| 一键验收 | `harness/verification/B33F1/acceptance.py` | 退出码 0/1/2 |

**技术方案（关键落点）**：

| 环节 | 落点 |
|---|---|
| 公共入口 | `src/freegraph/rendering/__init__.py`（`render_svg` / `render_png` / `RenderOptions`） |
| 布局 | `_layout.py`：校验 → 回边识别 → 分层 → 节点盒 → 边路径 → 画布 |
| SVG | `_svg.py`：XML 转义、marker、节点 / 边组、稳定 `data-*` |
| PNG | `_png.py` + `_font.py`：RGB 画布、Bresenham / 矩形 / 箭头、位图字形、PNG 编码 |
| 字体资产 | `_assets/font_atlas.bin` + 三份 `LICENSE-*.txt` |
| 字体生成 | `harness/verification/B33F1/build_font_atlas.py`（**开发期一次性脚本**） |
| metadata 口径 | L1 `contracts/graph.py` 追加私有 `_metadata_entries()`（原始 `key/value`；`draw_mermaid` 输出逐字节不变） |
| 层注册 | `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md` 追加 `rendering/` → **L3** |
| 文档 | `COMPAT.md` B33F1 行 / F 域 + `README.md` 可视化段 + `THIRD_PARTY_NOTICES` + `harness/features/B33F1_纯本地图渲染器.md` 状态 |
| 示例 | `harness/examples/B33F1/render_graph.py` + README |
| 验收 | `harness/verification/B33F1/acceptance.py` + `manual-verification.md` |

**零新增**：运行时依赖 · `freegraph.graph` 公开符号 · `Graph` 方法 · 错误类型 · 环境变量读取。
**不破冻结面**：`Graph` / `Node` / `Edge` 字段与构造签名不变；`draw_mermaid` / `draw_mermaid_png`
输出不变；新模块只追加独立导入面。

---

## Technical Context

**Language/Version**: Python **≥ 3.11**（`requires-python = ">=3.11"`）。
布局 / SVG / PNG 编码 / atlas 解析只用标准库（`dataclasses` / `struct` / `zlib` /
`importlib.resources` / `re` / `math` / `heapq`）；**MUST NOT** 使用 3.12+ 专有 typing 构件。

**Primary Dependencies**: **运行时零第三方依赖**（`dependencies = []`）。
开发期：`pytest`（`.venv`）· 差分：`langgraph==1.2.11`（既有 `differential` 组）。
`pyproject.toml` **零运行时改动**；字体生成脚本可临时使用 `Pillow` / `fc-query`（**不进运行时闭包，
不进入发行元数据**）。

**Storage**: N/A（不落盘 · 不写临时文件 · 不读 checkpointer / trace / 系统字体）。
运行时只读**包内**字体资产 `font_atlas.bin`（`importlib.resources`）。

**Testing**:
- `tests/rendering/test_b33f1_layout.py`（**新建**：分层 / 回边 / 自环 / 平行边 / 空图 / 重叠 / 100 节点性能 smoke）
- `tests/rendering/test_b33f1_svg.py`（**新建**：XML / 节点 / 边 / 条件边 / metadata / 转义 / `data-*`）
- `tests/rendering/test_b33f1_png.py`（**新建**：PNG 结构 / 非占位 / 不同图不同 / CJK 字形）
- `tests/rendering/test_b33f1_text.py`（**新建**：metadata 口径 / 长标签换行 / fallback）
- `tests/rendering/test_b33f1_offline.py`（**新建**：零出站 / 零环境 / 零文件副作用 / 并发 / AST 扫描）
- `tests/rendering/test_b33f1_api.py`（**新建**：`__all__` / 惰性 / 不加载门面 / `compile()` 后、`invoke()` 前的渲染）
- `tests/rendering/test_b33f1_options.py`（**新建**：默认值 / 颜色 / 非负间距 / 非法值）
- `tests/rendering/test_b33f1_font.py`（**新建**：atlas 头 / 条目 / 回退 / 损坏资产）
- `tests/rendering/test_b33f1_png_codec.py`（**新建**：RGB 画布 / PNG 块 / CRC / scanline）
- `tests/rendering/test_b33f1_determinism.py`（**新建**：同进程 / 不同 `PYTHONHASHSEED` 字节一致）
- `tests/contracts/test_b33f1_package.py`（**新建**：wheel 内 atlas + license 存在；sdist 纯）
- `tests/contracts/test_b33f1_notices.py`（**新建**：`THIRD_PARTY_NOTICES` 字体行 / Apache-2.0）
- `tests/differential/parity_probe.py`（**扩展**：`RenderScenario` + D-01…D-10）
- `tests/differential/test_parity_probe.py`（**扩展**：渲染差分场景组）
- `tests/differential/test_b33f1_render_parity.py`（**新建**：D-01…D-10 真跑）
- `tests/runtime/test_b33f1_acceptance.py`（**新建**：一键验收真跑）
- `tests/runtime/test_b33f1_manual_record_guard.py`（**新建**：人工验证记录守卫）

**Target Platform**: Linux / macOS / Windows · CPython 3.11+ · **零出站**。

**Project Type**: library（发行名 = 导入名 = `freegraph`）。

**Performance Goals**: 100 节点 / 200 边，SVG 与 PNG 均 **≤ 2 秒**（软目标；CI 参考环境）。
布局 O(V+E)；PNG 光栅化 O(画布像素 + 文本笔画)；无 I/O / 无网络。

**Constraints**（主要来自 spec 的 MUST 条目）：

| 约束 | spec 条目 |
|---|---|
| 模块级 `render_svg` / `render_png`；不改 8 符号门面 / `Graph` 方法 | FR-001…FR-006 · SC-009 |
| 直接读 `Graph`；不解析 mermaid 文本；不过滤节点 / 边 | FR-007 / FR-009 |
| 节点 metadata 与 `draw_mermaid` 标量口径一致；SVG + PNG 都显示 | FR-008 |
| 确定性格局；节点不重叠；箭头落边界；标签不裁切 | FR-011 / FR-012 |
| SVG 合法 + 稳定 `data-*` + 无外部资源 | FR-013 · SC-001 |
| PNG 合法 + 非占位 + 与 SVG 共用几何 | FR-003 / FR-004 / FR-014 · SC-002 |
| UTF-8：中文 / 日文 / 韩文 + 拉丁 + 常用符号可读；emoji / 极罕见字回退 | FR-014 / FR-015 · SC-011 |
| 零出站 / 零环境变量 / 零文件副作用 / 零系统字体 | FR-016 / FR-017 · SC-004 / SC-010 |
| 非法 / 不一致输入显式 `ValueError` | FR-018 |
| 字节确定性（同 Python / zlib） | FR-019 · SC-003 |
| 不改 `draw_mermaid` / `draw_mermaid_png` | FR-020 · SC-006 |
| 零第三方 Python 依赖；字体资产许可证合规 | FR-021 / FR-022 · SC-004 |
| 文档 / `COMPAT.md` / 人工验证 / `target.py` 零改动 | FR-023 · SC-006 |
| 运行前可用；`xray=True/False` 返回的 `Graph` 都可渲染 | FR-024 |
| 新文件署名头 + docstring 首语句 | 宪法原则 X · G30 |

---

## 绿基线记录 + 变红清单（宪法 v1.11.0 的基线义务）

### 基线（**2026-12-03 · 实施前**）

> 必须使用 **`.venv`**（Python 3.11 · pytest 9.2.0）。系统 `python3` 不作为基线。

| 项 | 计数 |
|---|---|
| passed | **2507** |
| skipped | **9** |
| failed | **0** |
| 耗时 | **176.20s** |

```
2507 passed, 9 skipped in 176.20s (0:02:56)
```

### 变红清单（**预登记** · 实测后 MUST 逐条核对）

| # | 断言位置 | 变红原因 | 处置（拆分而不删 / 只补注记） |
|---|---|---|---|
| R-01 | `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md` | 新模块 `src/freegraph/rendering/**` 未登记 | **追加** `src/freegraph/rendering/` = **L3**；既有条目层归属一字不改 |
| R-02 | `tests/contracts/test_architecture.py` 的 `SIGNED_SOURCE_FILES` | 新增 `.py` 文件 | 追加 B33F1 文件清单；G5/G30 断言只增不减 |
| R-03 | `tests/contracts/test_b24f1_notices.py` | `THIRD_PARTY_NOTICES` 增字体行 | 只追加 §1 行；既有 `SqliteSaver` / `otlp` 断言逐字保留 |
| R-04 | `tests/contracts/test_b24f1_purity.py` | wheel 允许包内 `freegraph/**` 任意文件 | **不应变红**；新增 B33F1 专项测试断言 atlas + license 在 wheel 内 |
| R-05 | `tests/facade/test_api_snapshot.py` | 无门面符号变化 | **不应变红**；若变红 ⇒ 检查是否误加顶层符号 |
| R-06 | `tests/facade/test_facade_gates.py` | `freegraph.rendering` 不应被门面加载 | 追加到 forbidden loaded modules；不改既有断言 |
| R-07 | `tests/contracts/test_graph.py` / `test_graph_png.py` | `draw_mermaid` / 占位 PNG 不应变化 | **不应变红**；若变红 ⇒ 回退渲染器对既有方法的改动 |
| R-08 | `tests/contracts/test_b24f1_packaging.py` | `pyproject` 不应新增 extra | **不应变红**；字体资产不是 Python extra |
| R-09 | `harness/scripts/gates/gate_G30_attribution.py` | 新增 `.py` 需署名头；`.ttf` / `.bin` / `.txt` 不在品牌图像扫描域 | 新文件逐字加署名头；字体资产不属于图像品牌扫描 |
| R-10 | `harness/scripts/gates/gate_G25_import_graph.py` | 新模块需层登记 | 按 R-01 追加 L3；`rendering` 只 import L1 / 标准库 |

**MUST NOT 变红**（不破面）：
- `harness/demo/target.py`（只读基准）
- `freegraph.graph.__all__` 仍 **8**；`freegraph.contracts.graph.__all__` 仍 **3**
- `Graph` 字段 / 构造签名 / 不可哈希 / `draw_mermaid()` / `draw_mermaid_png()` 既有断言
- `freegraph.__all__` / `freegraph.contracts.__all__` / `freegraph.graph.__all__`
- `pyproject.toml` 的运行时依赖 / `[project.optional-dependencies]`
- G1 / G2 / G3 / G4 / G21 / G22 / G23 / G24 / G25 / G26 / G27 / G28 / G29 / G30
- `tests/contracts/test_b24f1_purity.py` 的正向合成产物
- `tests/facade/test_api_snapshot.py` 的入库快照

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 宪法条款 | 门禁化落点 | 状态 |
|---|---|---|
| 原则 I（零 LangSmith / 零出站 / 零环境变量） | FR-016 / FR-017 · G4 / G24 / G26 / G27 / G28 | ✅ |
| 原则 II（零 LangChain · 状态语义等价） | 零新增 Python 依赖 · G3 / G21 / G22 / G23 | ✅ |
| 原则 III（验收契约优先 · `target.py` 只读） | `target.py` **零改动**；渲染器不接线 `draw_mermaid_png` | ✅ |
| 原则 IV（可诊断性 · 可视化不阻断） | 对合法 `Graph` 永不抛；非法输入显式 `ValueError` | ✅ |
| 原则 V（人工验收） | `harness/verification/B33F1/manual-verification.md` 五段式 | ✅ |
| 原则 VI（规格驱动 · 判据级覆盖） | FR-001…FR-024 / SC-001…SC-011 ↔ 测试 / 验收 / 差分 | ✅ |
| 原则 VII（职责边界 · C13 / C14 / C15） | 渲染器只读 `Graph`；不改 C14 / C15；真实 PNG 接线归 B23F1 | ✅ |
| 原则 VIII（证据与术语） | `research.md` 字体 / 上游 / 许可证证据 + `contracts/upstream-parity.md` 三表一致 | ✅ |
| 原则 IX（许可证 / 商标） | 字体 = Apache-2.0；`THIRD_PARTY_NOTICES` + 包内许可证；零新增 Python 依赖 | ✅ |
| 原则 X（署名头 / 文档） | G30 · `COMPAT.md` / README / `THIRD_PARTY_NOTICES` 更新 | ✅ |
| 原则 XI（上游优先） | 直接 `Graph` / 零依赖 / 零出站属自研区；P/X/D 三表如实登记 | ✅ |
| 原则 XII（最优设计 / 零重复载体） | SVG 与 PNG 共用同一布局；metadata 标量口径复用 / 对照测试 | ✅ |
| 立项书 §5.1 **ARCH-1** | `rendering`（L3）→ `contracts.graph`（L1）+ 标准库；零 L2 / L4 / L5 import | ✅ |
| 立项书 §5.1 **ARCH-2** | `import freegraph` 不加载 `freegraph.rendering`；门面不转出渲染入口 | ✅ |
| 立项书 §5.1 **ARCH-3** | `RenderOptions` / `Layout` / `Glyph` 为纯数据类；无运行时协议耦合 | ✅ |
| 运行时基线（3.11 · typing 上限） | Technical Context 逐项 ≤ 3.11 · G9 | ✅ |
| 依赖白名单 / 黑名单 | 零新增运行时依赖；无 `langchain*` / `langgraph*` / `langsmith*` | ✅ |
| 发布产物纯度 | 包内只增 `_assets/font_atlas.bin` + 许可证；无仓库内容 | ✅ |

**破冻结面登记**：**无**。本 feature 只追加独立 L3 模块与包内字体资产；
`Graph` / `Node` / `Edge` 字段、构造签名、不可哈希、`draw_mermaid()`、`draw_mermaid_png()`、
四个 `__all__` 均不变。层注册表只**追加**新目录条目，既有条目层归属一字不改。

---

## Project Structure

### Documentation (this feature)

```text
specs/b33f1-local-graph-renderer/
├── plan.md                       # 本文件
├── research.md                   # Phase 0 · 决策 + 字体 / 上游证据
├── data-model.md                 # Phase 1 · 数据形状
├── quickstart.md                 # Phase 1 · 验证指南
├── contracts/
│   ├── renderer-contract.md      # API / 布局 / SVG / PNG / 错误 / 确定性
│   ├── font-atlas-contract.md    # 字体资产 / 二进制格式 / 覆盖范围 / 回退
│   └── upstream-parity.md        # P / X / D 三表 + 证据
├── checklists/
│   └── requirements.md           # clarify 后的质量检查表
└── tasks.md                      # Phase 2（/speckit.tasks）
```

### Source Code (repository root)

```text
src/freegraph/
├── rendering/
│   ├── __init__.py               # 新建：render_svg / render_png / RenderOptions
│   ├── _options.py               # 新建：RenderOptions + 校验
│   ├── _layout.py                # 新建：校验 / 回边 / 分层 / 节点盒 / 边路径
│   ├── _svg.py                   # 新建：SVG 序列化
│   ├── _png.py                   # 新建：RGB 画布 + PNG 编码
│   ├── _font.py                  # 新建：atlas 解析 / 字形 / 文本绘制
│   └── _assets/
│       ├── __init__.py           # 新建：普通子包标记（署名头）
│       ├── font_atlas.bin        # 新建：16px 字体 / 18×22 1-bit 字体集（生成物）
│       ├── LICENSE-DroidSans.txt # 新建：Apache-2.0
│       ├── LICENSE-DroidSansFallback.txt  # 新建：Apache-2.0
│       └── LICENSE-Baekmuk.txt   # 新建：BSD-3-Clause
├── contracts/graph.py            # 追加私有 _metadata_entries（draw_mermaid 输出不变）
├── graph.py                      # 不改
└── __init__.py                   # 不改

tests/
├── rendering/
│   ├── __init__.py
│   ├── conftest.py               # 新建：测试图夹具
│   ├── test_b33f1_layout.py
│   ├── test_b33f1_svg.py
│   ├── test_b33f1_png.py
│   ├── test_b33f1_text.py
│   ├── test_b33f1_offline.py
│   ├── test_b33f1_api.py
│   ├── test_b33f1_options.py
│   ├── test_b33f1_font.py
│   ├── test_b33f1_png_codec.py
│   └── test_b33f1_determinism.py
├── contracts/
│   ├── test_b33f1_package.py
│   └── test_b33f1_notices.py
├── runtime/
│   ├── test_b33f1_acceptance.py
│   └── test_b33f1_manual_record_guard.py
└── differential/
    ├── parity_probe.py           # 扩展：RenderScenario + D-01…D-10
    ├── test_parity_probe.py      # 扩展：渲染差分场景组
    └── test_b33f1_render_parity.py  # 新建：D-01…D-10

harness/
├── assets/fonts/
│   ├── DroidSans.ttf            # 拉丁源字体（仓库内，不进发行包）
│   ├── DroidSansFallbackFull.ttf # 中 / 日源字体（仓库内，不进发行包）
│   ├── Baekmuk-dotum.ttf        # 韩文源字体（仓库内，不进发行包）
│   └── LICENSE-*.txt
├── verification/B33F1/
│   ├── acceptance.py             # 新建：一键验收
│   ├── build_font_atlas.py       # 新建：开发期 atlas 生成脚本
│   └── manual-verification.md    # 新建：五段式记录
└── examples/B33F1/
    ├── render_graph.py           # 新建：最小示例
    └── README.md

specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md  # 追加 rendering/ = L3
COMPAT.md                        # B33F1 行 / F 域
README.md                        # 可视化段：渲染内核已交付
THIRD_PARTY_NOTICES              # §1 字体资产登记
```

**Structure Decision**: 单项目（`src/freegraph` + `tests`）。渲染器是 **L3 图定义层**的
独立子包；只依赖 L1 `contracts.graph` 与标准库。SVG / PNG 共用 `_layout.py` 的同一份几何；
字体资产在包内 `_assets/`，通过 `importlib.resources` 读取，不经系统字体 / 环境变量。

---

## Phase 0：Outline & Research

**输出**：[research.md](./research.md)

要解决的设计点（**全部已有唯一裁定，无 `NEEDS CLARIFICATION`**）：

1. **模块与入口**：`freegraph.rendering` 模块级 API；不加 `Graph` 方法；不改 8 符号门面。
2. **布局**：DFS 回边识别 + DAG 最长路径分层 + 稳定排序；环 / 自环 / 平行边 / 空图。
3. **边路由**：前向正交路径；回边 / 同层边右侧绕行；自环右侧回环；平行边错开；
   箭头落目标边界；标签不裁切。
4. **SVG**：XML 转义、marker、节点 / 边组、稳定 `data-*`、无外部资源。
5. **PNG**：RGB8、标准库编码、固定 filter / 压缩级别、无时间戳、确定性。
6. **字体**：Droid Sans + Droid Sans Fallback（Apache-2.0）+ Baekmuk-dotum（BSD-3，韩文补充）→ 16px 字体 / 18×22 1-bit atlas；覆盖中日韩 + 拉丁 + 常用符号；emoji / 极罕见字回退；运行时只读 atlas。
7. **确定性**：无 `hash()` 顺序 / 随机 / 时间 / 进程 id / locale；同 Python / zlib 字节一致。
8. **失败信号**：非法 options / 悬空边 / 重复 id ⇒ `ValueError`；合法图永不抛。
9. **metadata 单一来源**：L1 私有 `_metadata_entries()` 与 `draw_mermaid()` 共用；输出不变。
10. **打包 / 门禁**：层注册表 L3、G30 署名头、`THIRD_PARTY_NOTICES`、wheel 内 atlas + license。
11. **测试 / 验收**：布局 / SVG / PNG / 字体 / 离线 / 差分 / 一键验收 / 人工记录。

**关键研究结论（详见 research.md）**：
- **不用**运行时 TTF 解析：TrueType 复合字形 / 曲线栅格化复杂且易非确定；改为**预生成
  16px 字体 / 18×22 1-bit atlas**（源码内置、运行时只读）。
- **运行时不使用** `mermaid.js` / 浏览器 / Graphviz / Pillow / Cairo；开发期仅 atlas 生成脚本可临时使用 Pillow / fc-query。
- **不用**系统字体：零环境变量 / 零系统字体发现；字体资产随包分发。

---

## Phase 1：Design & Contracts

**输出**：[data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

### 数据形状（摘要）

- `RenderOptions`：背景色 / 节点填充 / 节点边框 / 文字色 / 普通边色 / 条件边色 /
  字号 / 节点内边距 / 节点间距 / 层间距 / 外边距；颜色 `#RRGGBB`，非法值 `ValueError`。
- `LayoutNode`：`id` / `name` / `lines` / `x` / `y` / `width` / `height` / `rank`。
- `LayoutEdge`：`source` / `target` / `conditional` / `label` / `points` / `label_box`。
- `Layout`：`width` / `height` / `nodes` / `edges` / `margin`。
- `Glyph`：`codepoint` / `width` / `height` / `advance` / `bitmap`（1-bit）。
- `FontAtlas`：`cell_height` / `baseline` / `line_height` / `glyphs` / `fallback`。
- `RenderResult`（可选内部）：SVG 字符串 / PNG 字节；不落盘。

### 接口契约

- [contracts/renderer-contract.md](./contracts/renderer-contract.md)：
  `render_svg` / `render_png` / `RenderOptions` 的**唯一权威**口径（签名、布局、SVG 结构、
  PNG 编码、错误、确定性、B23F1 边界）。
- [contracts/font-atlas-contract.md](./contracts/font-atlas-contract.md)：
  字体资产来源 / 许可证 / 二进制格式 / 覆盖范围 / 回退 / 生成脚本。
- [contracts/upstream-parity.md](./contracts/upstream-parity.md)：
  P-01…P-14 / X-01…X-10 / D-01…D-10 + 证据。

### 验证指南

- [quickstart.md](./quickstart.md)：`render_svg` / `render_png` / 中文 / 确定性 / 断网 /
  差分 / 一键验收的可运行步骤与预期输出。

---

## 关键算法（设计级伪代码）

```text
layout_graph(graph, options):
    nodes = validate_and_index(graph)          # duplicate id / dangling edge -> ValueError
    adjacency = edges_by_source(nodes, graph.edges)
    back_edges = dfs_back_edges(nodes, adjacency)  # deterministic: node order, edge order
    ranks = kahn_longest_path(nodes, adjacency, exclude=back_edges | self_loops)
    for rank in sorted(ranks):
        order = sorted(nodes where rank, key=(input_index, id))
        size = measure_node(node)              # label + metadata lines, wrap at max width
        place left-to-right with node_spacing, center rank
    y = margin; for each rank: place top-aligned, y += rank_height + rank_spacing
    for edge in graph.edges:
        points = route(edge, ranks, node_boxes, parallel_index, back/self)
        label_box = place_label(edge, points)
    canvas = union(node_boxes, edge_points, label_boxes) + margin
    return Layout(width, height, nodes, edges)
```

```text
render_svg(layout, options):
    root = svg(viewBox=layout.width x layout.height)
    defs = marker(arrow), marker(arrow-conditional)
    background = rect(fill=options.background_color)
    for edge in layout.edges:
        g = <g class="edge ..." data-source data-target data-conditional>
        path = M points...; stroke-dasharray if conditional; marker-end
        if label: rect + text
    for node in layout.nodes:
        g = <g class="node" data-node-id>
        rect(fill, stroke)
        text: <tspan> label + metadata lines
    return xml_string
```

```text
render_png(layout, options, atlas):
    canvas = RGB(width=layout.width, height=layout.height, fill=background)
    for edge: draw_line / draw_dashed_line / draw_arrow
    for node: fill_rect / stroke_rect
    for text: draw_glyphs(atlas, text, x, y, color, font_size)
    raw = filter0_scanlines(canvas)
    return PNG(signature, IHDR, IDAT(zlib.compress(raw, 9)), IEND)
```

```text
font_atlas_binary:
    magic "FGFA"; version u16; cell_height u8; baseline u8; line_height u8; count u32
    entries[count]: codepoint u32 | width u8 | height u8 | advance u8 | reserved u8 | offset u32
    bitmap: 1-bit rows, MSB-first, row-padded to byte
```

---

## Complexity Tracking

> **仅登记已裁定偏离 / 必要复杂度**；无其它豁免。

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| 新增 L3 子包 `freegraph.rendering` | 渲染内核独立于契约层 / 运行时；B23F1 / B34F1 复用 | 塞进 `contracts/graph.py` ⇒ L1 反向依赖渲染器 / 字体资产；塞进 `_stategraph.py` ⇒ L3 文件膨胀且难测 |
| 预生成 16px 字体 / 18×22 1-bit atlas | 运行时纯标准库、确定性、避免 TTF 曲线栅格化复杂度 | 运行时解析 TTF ⇒ 复合字形 / 曲线 / 扫描线填充复杂、易非确定；ASCII-only ⇒ 用户明确拒绝 |
| 直接读 `Graph` 而非 mermaid 文本 | 渲染器不绑死 mermaid 方言；B22F1 文本仍独立 | 解析 mermaid 文本 ⇒ 需要 parser / 易受转义影响 / 渲染器与文本格式耦合 |
| 回边 / 同层边右侧绕行 | 环图必须有确定性且可读的布局 | 力导向 / 最小边交叉 ⇒ 复杂度高、确定性难保证；本 feature 不承诺最小交叉 |
| 长标签按最大宽度换行 | 避免超长节点 / 无限画布，同时不裁剪信息 | 直接扩宽 ⇒ 超长中文标签画布不可控；截断 ⇒ 丢信息 |

**不破冻结面**：无 T-1…Tn；`Graph` / `Node` / `Edge` / `draw_mermaid` / `draw_mermaid_png`
/ 四个 `__all__` 均不变。

---

## Re-check（Phase 1 后）

| 检查 | 结论 |
|---|---|
| 层：`rendering` L3 → L1 + 标准库；零 L2 / L4 / L5 import | ✅ |
| 公开面：`freegraph.graph` 仍 8；`Graph` 无新方法；四个 `__all__` 不变 | ✅ |
| 零出站：无 `socket` / `http` / `urllib` / `requests` / `subprocess` / 外部资源 | ✅ |
| 零环境变量 / 零系统字体 / 零文件副作用 | ✅ |
| 字体：Apache-2.0 CJK atlas + 包内 license + `THIRD_PARTY_NOTICES` | ✅ |
| 确定性：布局 / SVG / PNG 同输入同字节（同 Python / zlib） | ✅ |
| 判据级覆盖：FR-001…FR-024 ↔ SC-001…SC-011 ↔ A1…A9 | ✅ |
| 上游证据：P/X/D 三表一致；字体 / 上游锚点有来源 | ✅ |
| 人工门禁：五段式记录 + 一键验收 | ✅ |
| `target.py` / `draw_mermaid` / `draw_mermaid_png` 零改动 | ✅ |

---

## 后续（Phase 2 · `/speckit.tasks`）

任务 MUST 至少覆盖：

1. 层注册表追加 `src/freegraph/rendering/` → L3；`SIGNED_SOURCE_FILES` / 门面 forbidden
   loaded modules 清单更新。
2. `RenderOptions` + 图校验 + 布局（回边 / 分层 / 节点盒 / 边路径 / 标签 / 画布）。
3. SVG 序列化（XML 转义 / marker / `data-*` / 无外部资源）。
4. 字体 atlas 生成（Droid Sans + Droid Sans Fallback + Baekmuk-dotum → 16px 字体 / 18×22 1-bit）+ 包内资产 + 许可证 + 来源字体。
5. PNG 光栅化（线 / 虚线 / 矩形 / 箭头 / 字形 / 缩放）+ PNG 编码。
6. 单元测试：布局 / SVG / PNG / 字体 / 文本 / 离线 / 确定性 / 边界。
7. 差分 D-01…D-10；一键验收；人工验证记录。
8. `COMPAT.md` / `README.md` / `THIRD_PARTY_NOTICES` / 示例更新。
9. 基线重跑（`.venv/bin/python -m pytest -q`）与变红清单逐条核对。
