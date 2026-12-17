# Feature Specification: B23F1 · `draw_mermaid_png()`：离线不阻断 ★

**Feature Branch**: `b23f1-draw-mermaid-png-offline`

**Created**: 2026-11-20

**Status**: 占位版已交付（M2 · 2026-11-26）· **真实渲染增量已裁定（2026-12-17 ·
串行步 26 · 见文末增量节）· plan / tasks 已就位 · 待 `/speckit.implement`**
（⚠️ 原「Draft」为历史遗留——M2 已交付占位版；本行按 2026-12-17 clarify 轮订正 ·
analyze 轮更新状态）

**Input**: User description: "B23F1 · `draw_mermaid_png()`：离线不阻断 —— 交付 `draw_mermaid_png()`：**方法名必须与 LangGraph 同名**（否则固定脚本第 163 行必须改），且在**离线**环境下**不得抛阻断性异常**，返回的字节**必须是可被 `IPython.display.Image` 接受的合法 PNG**。v1 只交付占位 PNG（标准库最小 PNG 编码器，零依赖、零出站），真实图形渲染归 v2 / 可选 `[png]` extra。前置依赖 **B22F1**（已交付）。"

> **MVP 定位**：本 feature 是固定脚本 `harness/demo/target.py` 所需 **6 项**中的**最后一项**。
> `target.py:163` 的 `get_graph(xray=True).draw_mermaid_png()` 位于 `target.py:168` 的
> `invoke()` **之前** ⇒ 本 feature 未就绪 ⇒ 脚本在到达验收点之前中断。六项齐备即 **MVP 达成**。
> **本 feature 只交付 PNG 字节导出**；mermaid 文本口径以 **B22F1** 契约 §5 为准，MUST NOT 改写。

> **v1 口径（立项书 §5.5 · D14 / D15 · 宪法 v1.7.0）**：v1.0 的发行元数据**不含任何 extra**
> ⇒ B23F1 在 v1.0 **只交付占位 PNG（方案 C）**；本地真实 PNG 渲染（方案 D · `playwright`
> 本地 Chromium）**随 `[png]` extra 归 v2.0**，本 feature MUST NOT 实现，且 MUST NOT 在
> `pyproject.toml` 中新增 `[project.optional-dependencies]`。
>
> ⚠️ **2026-12-17 增量注记（历史口径 · 被取代）**：本段「真实渲染归 v2.0」的前提是
> 「真实渲染需第三方依赖（playwright 等）」——该前提已被 **B33F1（2026-12-03 交付）**
> 的**自研零依赖渲染内核**证伪（H-8 依赖前提消解）；且 **v2 已取消**（COMPAT
> 2026-11-26 v1 圆满清单）。**「零 extra / `dependencies = []` / 零第三方渲染依赖」
> 承诺不变**（本增量继续遵守 · 增量节 §9）；被取代的只是「真实渲染 = v2 / 需依赖」
> 这一条——真实渲染改由本增量经 B33F1 内核交付（裁定见 Clarifications
> Session 2026-12-17 · 增量节）。

---

## 承接条款（上游 feature → 本 feature）

> 宪法「跨 feature 承接的接线通则」：上游 feature 指名本 feature 的跨 feature 义务
> MUST 在本 spec 落成 **FR + 裁定**；**只接线 · MUST NOT 新增门禁编号 · MUST NOT 放宽判据**。

| # | 承接方 | 里程碑 | 动作 | 来源 | 本 spec 落点 |
|---|---|---|---|---|---|
| **H-1** | **B22F1 → B23F1** | **M2** | **PNG 的文本前置**：`Graph.draw_mermaid()` 返回的**合法 mermaid 文本**是 `draw_mermaid_png()` 的**唯一图源**；本 feature MUST 复用该文本与既有转义口径，MUST NOT 另写一套 mermaid 生成器；PNG 路径 MUST NOT 访问 `mermaid.ink` 或任何外部域名。 | `specs/b22f1-get-graph-mermaid/contracts/graph-export-contract.md` §5 / §8 · B22F1 spec D-1 | FR-012 · FR-013 · 裁定 5 |
| **H-2** | **B22F1 → B23F1** | **M2** | **条件边与节点声明边的可见性**：`draw_mermaid_png()` MUST 以 B22F1 的**完整 `draw_mermaid()` 文本**为唯一图源 ⇒ MUST NOT 只取静态边、MUST NOT 另算 / 过滤条件边、节点声明边、join 边或终结 `END` 边。**v1 占位图标不反映真实拓扑**；**v2 真实渲染 MUST 保留全部这些边**。 | B22F1 spec D-2 · 契约 §8 | FR-012 · FR-013 · 裁定 5 |
| **H-3** | **B7F3 → B23F1** | **M2** | **就绪顺序**：只读基准脚本的调用顺序是「**先** `get_graph(...).draw_mermaid_png()`，**后** `invoke(...)`」⇒ 本 feature MUST 先于固定脚本端到端轮（**EV-4**）就绪；MUST 做到**任何运行之前** PNG 导出即可用。 | `specs/b7f3-invoke-full-state/spec.md` 下游承接 **D-3** · 契约 **CF-03** | FR-016 · SC-009 |
| **H-4** | **B8F1 → B23F1** | **M2** | **图导出里的条件边**：PNG 路径 MUST 复用 B8F1 的 `targets` / `route_channels` 口径（条件边载荷的**恰 5 键**）⇒ MUST NOT 另算一份目标集合；条件边的路由通道（`branch:to:<target>`）**只作声明载体**（**从不被写入**）⇒ MUST NOT 把它当成「已写入的通道」或图节点。 | `specs/b8f1-conditional-edges-fresh-read/spec.md` 下游承接 **D-4** · `conditional-edge-contract.md` §2.1 | FR-012 · FR-013 · 裁定 5 |
| **H-5** | **B8F2 → B23F1** | **M2** | **图导出与流式互不影响**：`draw_mermaid_png` MUST NOT 依赖 `stream()` 的副作用；`stream()` MUST NOT 调用 PNG 导出。两者只在「同一张编译产物」上共享只读规格（`_spec` / 条件边载荷）。 | `specs/b8f2-stream-modes/spec.md` 下游承接 **D-4** | FR-013 · SC-014 |
| **H-6** | **B7F1 / B3F1 → B23F1** | **M2** | **门禁 3 的固定脚本**：宪法质量门禁 3「`harness/demo/target.py` 原样可跑」在本 feature 与 B22F1 等前置齐备前物理不可达成 ⇒ 本 feature MUST 交付其中的「PNG 导出」环节，**MUST NOT** 改动固定脚本的**任何一行**（`target.py` 是**只读基准**）。 | `specs/b3f1-scaffold-ci-gates/spec.md` 裁定 22 · 立项书 §6.2 | FR-018 · SC-009 |
| **H-7** | **B2F1 / B2F2 → B23F1** | **M1** | **自有类型与门面冻结**：`Graph` 的类型名与导入路径已在 B2F1 冻结（`freegraph.contracts.graph`）；`freegraph.graph` 的公开符号面由 B2F2 冻结 ⇒ 本 feature MUST **仅追加** `Graph.draw_mermaid_png()` 方法，MUST NOT 改字段 / 构造签名 / 不可哈希 / `__all__`，MUST NOT 新增公开顶层符号。 | `specs/b2f1-contracts-protocols/contracts/public-api.md` §6 / §8 · B2F1 T-5 | FR-015 · SC-015 · 破面 **T-1** |
| **H-8** | **B3F1 / 立项书 D14 / D15 → B23F1** | **M2** | **v1 只交付占位 PNG**：v1.0 发行元数据不含 extra ⇒ 本 feature MUST NOT 引入 `playwright` / `mermaid-cli` / `pillow` / `cairosvg` 等任何渲染依赖；真实渲染（方案 D）归 **v2.0**；基础安装的**零第三方运行时依赖**承诺不变。 | 立项书 §5.5 · 宪法 v1.7.0 依赖白名单条 · `contracts/extras-v2.toml` | FR-009 · SC-004 · Out of Scope |

---

## 下游承接条款（本 feature → 下一棒）

> 本 feature 冻结「PNG 字节导出 + 离线占位语义 + 零出站证据」这组跨 feature 接口。
> **只接线 · 逐条最小改动**。

| # | 承接方 | 里程碑 | 动作 | 本 spec 落点 |
|---|---|---|---|---|
| **D-1** | **B23F1 → B25F1** | **M4** | **双跑验收**：固定脚本的 **fake 模型轮**与**真实模型轮** MUST 记录 `draw_mermaid_png()` 的实际输出（字节数 / PNG 结构判据结果 / 框架出站 = 0），MUST NOT 写「符合预期」替代实测输出；真实轮受环境限制时 MUST 登记**环境偏离**，MUST NOT 用「未验证」替代。 | FR-017 · SC-008 · SC-009 |
| **D-2** | **B23F1 → v2.0 / B26** | **v2** | **真实 PNG 渲染**：方案 D（`playwright` · 本地 Chromium · 安装期 `playwright install chromium`）与纯 Python 最小 SVG→PNG 渲染器 MUST 作为**可选 `[png]` extra**（默认关闭）落地；运行期 MUST 零出站（`mermaid.ink` 仍在网络层黑名单）；本 feature 的 `draw_mermaid_png()` **调用面**（零必需参数、返回 `bytes`）MUST NOT 被破坏。⚠️ **2026-12-17 注记（退役）**：v2 已取消 + B33F1 自研零依赖内核已交付 ⇒ 真实渲染由本增量经 `render_png(self)` 兑现（FR-021 · 裁定 11/12）；「调用面不被破坏」由 FR-002/FR-021 承接；方案 D / `[png]` extra 仍不做（FR-028）。 | FR-001 · FR-009 · 裁定 1 / 9 |
| **D-3** | **B23F1 → B24F1** | **M4** | **打包与兼容矩阵**：`pyproject.toml` MUST 仍无 `[project.optional-dependencies]`；依赖闭包 MUST 仍为空集；兼容矩阵 MUST 记录「v1.0 PNG = 合法占位图（非真实图形渲染）」与 v2.0 的 `[png]` 升级路径。 | FR-009 · SC-004 · SC-015 |

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 断网环境也能拿到 PNG 字节 (Priority: P1)

作为内网 / 断网环境的用户，我调用 `get_graph(xray=True).draw_mermaid_png()`，
期望拿到一份 PNG 字节，而**不是** `ValueError: Failed to reach https://mermaid.ink API`；
脚本 MUST 能继续走到 `invoke()`。

**Why this priority**: 这是 C15 的最小价值面，也是固定脚本在 `invoke()` 之前不中断的**唯一**
前提。没有 P1，后续「合法字节」与「零出站」都无从谈起。

**Independent Test**: 在**禁止出站**的环境（断网 CI 任务 / socket 监测夹具）中，对一张已编译
图调用 `draw_mermaid_png()`，断言：调用不抛异常、返回类型为 `bytes`、长度 > 0。

**Acceptance Scenarios**:

1. **Given** 一张已编译的图（含业务节点、静态边、条件边），**When** 在全部网络接口不可用的
   环境中调用 `graph.draw_mermaid_png()`，**Then** 调用成功并返回非空 `bytes`。
2. **Given** 同一张图，**When** 在任何 `invoke()` / `stream()` **之前**调用
   `get_graph(xray=True).draw_mermaid_png()`，**Then** 调用成功（固定脚本调用顺序成立）。
3. **Given** 网络被阻断且 socket 被监测，**When** 调用 `draw_mermaid_png()`，**Then**
   「框架出站 = 0」且无阻断性异常。

---

### User Story 2 - 返回的字节能直接被展示 (Priority: P2)

作为用户，我会把返回的字节交给 `IPython.display.Image` 构造，期望**不抛错**；
我也希望在**未安装 IPython** 的环境中仍能独立判定字节是否合法。

**Why this priority**: 非法字节会在 `Image()` **构造阶段**抛错，同样中断固定脚本；
「不抛异常」若不伴随「合法 PNG」，等于把失败推迟到下一行。

**Independent Test**: 用**独立于 IPython** 的 PNG 结构判据（签名 + 块结构 + CRC 自洽）
校验返回字节；在 IPython 可用的环境中额外做一次 `Image(data)` 冒烟（可选）。

**Acceptance Scenarios**:

1. **Given** `draw_mermaid_png()` 返回的字节，**When** 按 PNG 规范逐块解析，
   **Then** 签名正确、首块为 `IHDR`、每个块的长度 / 类型 / CRC 自洽、末块为 `IEND`。
2. **Given** 同一份字节，**When** 在装有 IPython 的环境构造 `IPython.display.Image(data)`，
   **Then** 构造不抛异常（本判据为**可选冒烟**，不替代结构判据）。
3. **Given** 解压 `IDAT` 数据，**When** 校验扫描行结构，**Then** 每行以合法过滤字节开头，
   解压后长度与 `IHDR` 声明的宽高 / 位深 / 颜色类型一致。
4. **Given** 两张不同的 `Graph`，**When** 分别调用 `draw_mermaid_png()` 并解码像素，
   **Then** 两次字节**逐字节相同**，且画面是**固定示意图标**（3 个方框 + 2 条连线）、
   至少 3 种颜色、非单色（不要求与真实节点 / 边对应）。
   ⚠️ **2026-12-17 增量注记（场景退役）**：本场景为占位版判据——已按 FR-025 翻转
   （不同 `Graph` ⇒ **不同**字节 · 画面 = 真实拓扑 · 同图同字节保持）· 见增量节 §6。

---

### User Story 3 - 离线场景没有隐藏的兜底网络请求 (Priority: P3)

作为维护者，我希望「离线不抛异常」**不是**靠「捕获网络异常后返回占位」实现的
（那仍然发起了出站），而是实现路径上**根本没有网络代码**。

**Why this priority**: 这是「零出站」承诺最容易被绕过的地方；请求已经发出再兜底，
在合规与安全意义上是失败。

**Independent Test**: 对 `src/freegraph/**` 做静态扫描（AST / 文本），断言无网络客户端调用；
在 socket 监测夹具下调用 `draw_mermaid_png()`，断言「框架出站 = 0」。

**Acceptance Scenarios**:

1. **Given** `src/freegraph/**` 的源码，**When** 扫描网络客户端（`socket` / `http.client` /
   `urllib.request` / `requests` / `httpx` / `aiohttp` 等）与域名 `mermaid.ink`，
   **Then** 命中数为 0。
2. **Given** 父进程设置了诱导出站的环境变量（如 `HTTP_PROXY` / `HTTPS_PROXY`），
   **When** 调用 `draw_mermaid_png()`，**Then** 框架不读取任何环境变量且仍成功。
3. **Given** socket 监测夹具（只观测、不阻断），**When** 调用 `draw_mermaid_png()`，
   **Then** 调用栈归因于 `freegraph/` 的出站连接数为 0。

---

### Edge Cases

- **空图**：`Graph()` 无节点无边时 MUST 仍返回**合法** PNG（非空字节），MUST NOT 抛异常。
- **仅含 `__start__` / `__end__` 的退化图**：MUST 返回合法 PNG。
- **节点名含引号 / 换行 / 反斜杠 / 花括号 / 非 ASCII / emoji**：PNG 导出 MUST 成功；
  MUST NOT 因标签字符而失败（文本转义归 B22F1）。
- **含条件边 / 节点声明动态边 / join 边 / 终结 `END` 边**：PNG 路径 MUST 不丢边、不重算、
  不另造边集合；MUST 以完整 `draw_mermaid()` 文本为唯一图源。
- **`draw_mermaid()` 返回特殊文本**（空图头部、极长文本、含 `#` / `&` / `|`）：
  `draw_mermaid_png()` MUST 仍返回合法 PNG；MUST NOT 因文本内容而改变合法性。
- **在 `invoke()` / `stream()` 之前调用**：MUST 成功（静态导出，无运行依赖）。
- **在 `invoke()` / `stream()` 之后调用**：MUST 成功，且结果与运行次数无关（确定性）。
- **`stream()` 运行期间并发调用**：MUST 成功且不读取流式副作用；MUST NOT 因并发而失败。
- **多次重复调用**：同一张图 MUST 返回**逐字节相同**的 PNG（确定性）。
- **未安装 IPython**：MUST 仍成功返回合法 PNG；IPython 不是 freegraph 的依赖。
- **安装了 IPython**：`Image(data)` 构造 MUST 接受该字节（可选冒烟）。
- **无 `[png]` extra（v1.0 的默认与唯一形态）**：MUST 返回占位 PNG；MUST NOT 尝试导入
  `playwright` 或调用任何浏览器 / 外部进程。
  ⚠️ **2026-12-17 增量注记（前半退役 · 后半保持）**：「MUST 返回占位 PNG」按 FR-021
  退役（= 真实渲染 PNG）；「MUST NOT 导入 `playwright` / 浏览器 / 外部进程」**保持**
  （FR-028 零依赖红线）。
- **`pyproject.toml` 无 extra**：MUST NOT 因缺少可选依赖而失败或降级为异常。
- **调用方要求文件名 / 输出路径**：v1 **无此参数**；调用方 MUST 使用无参形式
  （或 v2 的 `[png]` 能力），本 feature MUST NOT 隐式写文件。
- **重复导入 / 重载**：MUST NOT 产生全局可变状态或残留临时文件。

---

## Upstream Parity *(mandatory — 宪法原则 XI「上游优先」)*

**Upstream version**: `langgraph` **1.2.11** + `langchain-core` **1.6.3**（行号取证于
2026-11-20 · 用户 site-packages · 非仓库依赖）+ `langchain-core` **1.7.6**（`.venv`
差分组 · 行为复核）。换版本 MUST 重新核实全部行号与差分断言。

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | `draw_mermaid_png` 的挂载位置 | `langchain_core/runnables/graph.py:632`（1.6.3）/ `:635`（1.7.6）（`Graph.draw_mermaid_png`）；经 `get_graph()` 返回的 `Graph` 调用 | `freegraph.contracts.graph.Graph.draw_mermaid_png()`（**同名**，挂在自有 `Graph` 上） | **SAME（挂载）** | 固定脚本与上游调用点一致；自有类型约束见 P-12 |
| P-02 | 返回类别 | `graph.py:632`（1.6.3）/ `:635`（1.7.6）注解 `-> bytes` | 返回内置 `bytes`（非 `bytearray` / `str`） | **SAME** | C15 与固定脚本 `Image(...)` 的输入要求 |
| P-03 | 调用点在 `get_graph` 之后 | `langgraph/pregel/main.py:845`（`get_graph`）；`:919`（`self.get_graph().draw_mermaid_png()`） | `get_graph(xray=True/False)` 的返回值 MUST 具备该方法；**任何运行之前**可用 | **SAME** | H-3 / 固定脚本顺序 |
| P-04 | 默认渲染方法 = 公网 API | `langchain_core/runnables/graph_mermaid.py:277`（1.6.3）/ `:317`（1.7.6）（`draw_mermaid_png`）；`:405` / `:445`（`_render_mermaid_using_api`）；`:422-423` / `:462-463` 默认 `https://mermaid.ink`；`:461` / `:501` `requests.get` | **实现路径无网络代码**；MUST NOT 访问 `mermaid.ink`；离线必然成功 | **STRICTER** | 宪法原则 I 明文点名 `mermaid.ink` 为网络层黑名单；Q3 E5 实测离线必抛 `ValueError` |
| P-05 | 本地浏览器渲染路径 | `graph_mermaid.py:307`（`MermaidDrawMethod.PYPPETEER`）；`:334-342`（`_render_mermaid_using_pyppeteer`，需 pyppeteer + 浏览器） | v1 **不采用**；真实本地渲染归 v2 的 `[png]` extra；v1 的基础安装 MUST NOT 拉起浏览器依赖 | **DIFF**（v1） | 宪法 v1.7.0：v1.0 无 extra；`playwright` 等归 v2；X-03 |
| P-06 | 方法签名 | `graph.py:632-647`（1.6.3）/ `:635-650`（1.7.6）：仅关键字参数族（`curve_style` / `node_colors` / `output_file_path` / `draw_method` / `background_color` / `padding` / `max_retries` / `retry_delay` / `frontmatter_config` / `base_url` / `proxies`） | `draw_mermaid_png(self) -> bytes`：**零必需参数、零可选参数**；与上游**调用点**（无参）兼容 | **DIFF** | v1 占位渲染无样式 / 网络 / 文件参数；避免暴露 `draw_method=API` 等**误导性**入口；X-01 |
| P-07 | 文件输出 | `graph.py:638`（1.6.3）/ `:641`（1.7.6）（`output_file_path`）；`graph_mermaid.py:397-399` / `:464-465`（1.6.3）、`:437-439` / `:504-505`（1.7.6）写文件 | v1 **不写文件**、无 `output_file_path`；MUST NOT 产生临时文件 | **DIFF** | 零副作用 / 确定性；文件输出归 v2；X-02 |
| P-08 | mermaid 文本来源 | `graph.py:689-695`（1.6.3）/ `:692-698`（1.7.6）：先 `self.draw_mermaid(...)`，再把文本交给渲染器；`graph_mermaid.py:45`（1.6.3）/ `:86`（1.7.6）（`draw_mermaid` 纯本地） | MUST 先调用 `self.draw_mermaid()`，以其返回值为**唯一图源**；MUST NOT 另写生成器 | **SAME** | H-1 / H-2；B22F1 契约 §8 |
| P-09 | 离线失败信号 | Q3 E5：上游离线抛 `ValueError: Failed to reach https://mermaid.ink API`（`graph_mermaid.py:484-503`（1.6.3）/ `:524-543`（1.7.6）的重试 / 失败路径） | 离线 MUST **不抛阻断性异常**；MUST NOT 以「捕获网络异常」实现 | **STRICTER** | 宪法原则 III / I；固定脚本必须越过第 163 行 |
| P-10 | PNG 内容 | 上游返回真实渲染图像（真实图形） | v1 返回**固定示意图标**（3 个方框 + 2 条连线）；真实图形渲染归 v2 | **DIFF** | 立项书 §5.5 方案 C；宪法 v1.7.0；X-03 |
| P-11 | 输出确定性 | 上游不承诺字节级确定性（渲染服务 / 浏览器可能变化） | 同一 `Graph` 重复调用、以及不同 `Graph` 之间 MUST 返回**逐字节相同**的 PNG | **STRICTER** | 可复现 / 可断言 / 零外部状态 |
| P-12 | 依赖与类型来源 | 上游依赖 `langchain-core`（PNG 路径还依赖 `requests` / 可选 `pyppeteer`） | 自有 `Graph`；只用标准库；MUST NOT import `langchain` / `langchain-core` / `langgraph` / `langsmith`；MUST NOT 读环境变量 | **DIFF** | 原则 I / II / IX；零第三方运行时依赖 |
| P-13 | PNG 结构合法性 | 上游返回的字节由外部渲染服务 / 浏览器生成（通常为合法 PNG） | 返回字节 MUST 满足 PNG 规范（ISO/IEC 15948），可被 `IPython.display.Image` 接受 | **SAME（判据）** | C15 / 固定脚本 `display(Image(...))` |
| P-14 | 非法渲染参数的错误信号 | `graph_mermaid.py:307-329`（1.6.3）/ `:347-369`（1.7.6）：非法 `draw_method` ⇒ `ValueError` | v1 无参数 ⇒ 无此失败面；对任何 `Graph` MUST NOT 抛异常 | **DIFF**（面收敛） | 参数面归 v2；v1 只保留「永不阻断」 |

### 差分场景组 *(mandatory)*

> **落点**：`tests/differential/parity_probe.py` ⇒ **CI 的 Linux 全量档真跑**
> （上游缺席即 skip · 上游或网络缺席时对应断言 skip · 沿用 B5F2 的「缺席即 skip」纪律）。
> 上游对照只断言**可判定的结构 / 类别**；MUST NOT 断言 PNG 像素或字节与上游相等。

| # | 场景 | 断言（可判定） | 判词 |
|---|---|---|---|
| D-01 | 方法存在性 | 两侧 `get_graph()` 返回对象的类型都有 `draw_mermaid_png`，且可无参调用 | SAME |
| D-02 | 返回类别 | freegraph 返回 `bytes`；上游（有网络时）返回 `bytes` | SAME |
| D-03 | 固定脚本调用点 | 两侧 `get_graph(xray=True).draw_mermaid_png()` 均可完成（freegraph 离线；上游需网络，离线即跳过对照） | SAME |
| D-04 | 离线行为 | 网络不可用时：上游抛 `ValueError`（文档化 DIFF）；freegraph 成功返回合法 PNG | DIFF（P-04 / P-09） |
| D-05 | PNG 结构 | freegraph 的字节通过签名 + `IHDR` + 块 CRC + `IEND` 判据；上游字节（若可得）亦通过 | SAME（判据） |
| D-06 | 空图 | 两侧对空图均返回 `bytes`（上游需网络，离线即跳过对照） | SAME |
| D-07 | 确定性 | freegraph 连续两次调用逐字节相等，且不同 `Graph` 之间亦相等（固定图标）；MUST NOT 要求上游相等 | STRICTER · ⚠️ 2026-12-17 翻转：「不同 Graph 亦相等」作废 ⇒ 改为「同图同字节（STRICTER 保持）+ 不同 Graph 不同字节（内容相关 · D-11）」 |
| D-08 | 签名差异 | 上游接受 `draw_method` / `output_file_path` 等关键字；freegraph v1 只接受零参数 | DIFF（P-06 / P-07） |
| D-09 | 零出站 | freegraph 调用全过程框架出站 = 0；上游默认 API 路径出站 ≥ 1（文档化 DIFF） | STRICTER / DIFF |
| D-10 | 类型来源 | freegraph 的 `Graph` 模块路径为 `freegraph.contracts.graph`；上游为 `langchain_core.runnables.graph` | DIFF（P-12） |

### 偏离登记 *(仅限三类 · 其余一律照抄)*

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| **X-01** | 自研区（DIFF） | 上游 `draw_mermaid_png` 的关键字参数族（P-06） | v1 占位渲染无样式 / 主题 / 网络 / 文件语义；暴露 `draw_method=API` 会与零出站承诺冲突；保持零必需参数的调用面 | B23F1 · M2（v2 追加可选参数）· ⚠️ 2026-12-17 注记：v2 已取消 ⇒ 重裁到期 = **裁定 11 保持零参**（DIFF 判词与「v2 追加」预期一并作废） |
| **X-02** | 自研区（DIFF） | 上游 `output_file_path` 文件写入（P-07） | v1 MUST 零文件副作用；文件输出归 v2 | B23F1 · M2（v2）· ⚠️ 2026-12-17 注记：按裁定 11 **保持不落盘** |
| **X-03** | 自研区（DIFF） | 上游真实渲染 / 浏览器后端 / 公网 API（P-04 / P-05 / P-10） | 宪法 v1.7.0：v1.0 零依赖、无 extra；方案 C 是 v1 唯一交付形态；方案 D 归 v2 | B23F1 · M2 · v2 / B26 · ⚠️ **2026-12-17 退役**：v2 已取消 + B33F1 零依赖内核已交付 ⇒ H-8/P-05/P-10 的「需依赖」前提被证伪；真实渲染由本增量经自研内核兑现（FR-021）；「零 extra / 零渲染依赖 / `mermaid.ink` 排除」红线**保持** |
| **X-04** | 更严的输出约束（STRICTER） | 输出确定性（P-11） | 同图同字节 ⇒ 可复现、可断言、零外部状态 | B23F1 · M2 · ⚠️ 2026-12-17 注记：核心「同图同字节」保持；「不同 Graph 亦相同」后半**翻转**为内容相关（FR-025 · D-07 翻转） |
| **X-05** | 更严的失败信号（STRICTER） | 离线失败信号（P-09） | 「捕获网络异常后返回占位」**不算合规**（请求已发出）；MUST 无网络代码路径 | B23F1 · M2 |

**X ↔ P 对应（三表一致的可判定锚点）**：X-01↔P-06 · X-02↔P-07 · X-03↔P-04/P-05/P-10 ·
X-04↔P-11 · X-05↔P-04/P-09。

### 破冻结面的回溯修订清单 *(若有)*

| # | 冻结面 | 回溯修订位置 | 冻结断言处置 | 追认 / 承接方 |
|---|---|---|---|---|
| **T-1** | B2F1：`Graph` 类型面（2 字段 · 不可哈希；B22F1 已追加 `draw_mermaid`） | **仅追加** `Graph.draw_mermaid_png() -> bytes` 方法 | **拆分而不删**：`nodes` / `edges` 字段、构造签名、不可哈希、浅不可变与 `draw_mermaid` 的既有断言全部保留；新增方法断言为**追加**；`__all__` 不变 | 授权来源：B22F1 契约 §8「下游接口（B23F1）」+ 本 feature 提示词 → B23F1 · M2 |

> **不新增公开顶层符号**：`draw_mermaid_png` 是 `Graph` 的实例方法；
> `freegraph.__all__` / `freegraph.graph.__all__` / `freegraph.contracts.__all__` /
> `freegraph.contracts.graph.__all__` 均不变。

---

## Clarifications

### Session 2026-11-20（设计裁定 · spec 阶段写死，plan 不得再翻）

> **背景**：提示词初稿已写死「同名方法 · 离线不阻断 · 合法 PNG · 零出站 · v1 占位」。
> 本节给出唯一口径；上游有答案处照抄（原则 XI），上游无答案处（占位编码器 / 零出站约束）
> 由本节裁定。

#### Q1（方法签名与调用面）

→ **A：`def draw_mermaid_png(self) -> bytes`（零参数）**。

- 方法名 MUST 与上游**同名**；固定脚本的无参调用 MUST 原样可用；
- v1 MUST NOT 暴露 `draw_method` / `output_file_path` / `base_url` / `proxies` /
  `curve_style` 等上游参数（X-01 / X-02）；它们随 v2 的 `[png]` 能力再评估；
- API 快照的判定口径 = **方法存在 + 可无参调用 + 返回 `bytes`**，**不**要求与上游
  关键字参数族逐项相等（P-06 已登记 DIFF）。

#### Q2（v1 的 PNG 内容）

→ **A：固定示意图标（方案 C）**。

- MUST 是**真实可解码的 PNG**，不是「只贴签名」的伪字节；
- 图样 MUST 为**固定示意图标**：**3 个方框 + 2 条连线**；图样 MUST NOT **反映**真实
  `Graph` 的节点 / 边；实现 MUST 仍调用 `self.draw_mermaid()`（唯一图源，FR-012），
  但该文本不参与占位图标绘制；所有 `Graph` MUST 返回相同字节（Q7）；
- 尺寸 MUST 固定为 **64×64**（实现 / 测试 MUST 采用该值）；
- 颜色 MUST ≥ 3 种（如背景 / 方框 / 连线或描边），MUST NOT 是单色；
- MUST NOT 依赖字体、外部图片或渲染服务。

#### Q3（PNG 合法性的机械判据）

→ **A：按 PNG 规范（ISO/IEC 15948）逐块校验**。

1. 8 字节签名 `89 50 4E 47 0D 0A 1A 0A`；
2. **首块** MUST 为 `IHDR`，长度 == `13`；
3. `IHDR` 的宽 / 高 MUST ≥ 1；位深 / 颜色类型 / 压缩 / 过滤 / 交织 MUST 是规范允许的组合；
4. **每个块**的长度字段与实际数据长度一致；类型字段为 4 个 ASCII 字母；
5. **每个块**的 CRC 为 `type + data` 的 CRC-32，且与块内记录值一致；
6. `IDAT` MUST 存在，且其 `zlib` 解压结果 MUST 满足扫描行约束（每行首字节为合法过滤字节，
   解压长度与 `IHDR` 声明一致）；
7. **末块** MUST 为 `IEND`，长度 == `0`，且其后无尾随字节；
8. 判据 MUST **独立于 `IPython` / `PIL`**（不得用「IPython 不报错」替代结构校验）。

#### Q4（离线实现路径）

→ **A：实现路径上 MUST NOT 存在网络代码**。

- MUST NOT import `socket` / `http` / `http.client` / `urllib.request` / `requests` /
  `httpx` / `aiohttp` 等网络客户端；
- MUST NOT 以「先请求、失败后 catch 并返回占位」实现；
- MUST NOT 调用 `mermaid.ink` 或任何外部域名；
- MUST NOT 启动子进程 / 外部浏览器 / `mermaid-cli`；
- MUST NOT 读取任何环境变量。

#### Q5（mermaid 文本的复用）

→ **A：`self.draw_mermaid()` 是唯一图源**。

- `draw_mermaid_png()` MUST 先取得 `self.draw_mermaid()` 的返回值；
- MUST NOT 另写 mermaid 生成器，MUST NOT 只取静态边、MUST NOT 过滤条件边 / 声明边；
- v1 占位图不把文本像素化，但 **文本仍是权威图源**；v2 真实渲染 MUST 直接消费该文本；
- 本 feature MUST NOT 改变 `draw_mermaid()` 的输出语义 / 转义 / 确定性。

#### Q6（失败信号）

→ **A：对任何 `Graph` MUST NOT 抛阻断性异常**。

- 空图 / 退化图 / 特殊字符节点名 / 超长文本 / 多次调用：全部成功返回 `bytes`；
- v1 无参数 ⇒ 无「非法参数」失败面；
- MUST NOT 因「未安装 `[png]` extra」而失败（v1 本来就没有 extra）；
- MUST NOT 以 catch-all 兜底**内部编码错误**：本地编码器 MUST 对任何 `Graph` 正确，
  边界由测试覆盖；未预期的实现 bug MUST 暴露，不得静默成一张假占位图（用户 2026-11-20 确认）；
- 若未来 v2 引入可选参数，其失败信号另立契约，MUST NOT 追溯影响 v1 的零参调用。

#### Q7（确定性）

→ **A：同一 `Graph` 的重复调用 MUST 返回逐字节相同的 PNG；不同 `Graph` 之间亦 MUST 相同**。

- MUST NOT 依赖随机数 / 时间 / 进程 id / 环境变量 / 网络 / 外部文件；
- 不同 `Graph` 之间 MUST 返回相同占位字节（固定示意图标，不反映真实图结构）。

#### Q8（放置位置与公开面）

→ **A：作为 `Graph` 的实例方法，追加在 `freegraph.contracts.graph`**。

- 编码器可为**私有**助手（模块级私有函数 / 私有常量），MUST NOT 进入 `__all__`；
- MUST NOT 新增公开模块或公开顶层符号；
- MUST NOT 新增第三方依赖或 `[project.optional-dependencies]`。

#### Q9（v1 与 v2 的边界）

→ **A：本 feature 只做方案 C**。

- 方案 D（`playwright` 本地 Chromium）与纯 Python SVG→PNG 渲染器 MUST NOT 在本 feature 实现；
- `[png]` extra MUST NOT 在 v1.0 的 `pyproject.toml` 出现（宪法 v1.7.0 / D15）；
- 本 feature 的零参调用面 MUST 是 v2 的兼容基线。

#### Q10（并发 / 可重入）

→ **A：无共享可变状态**。

- 并发 / 重入调用 MUST 成功；MUST NOT 写模块级缓存 / 临时文件；
- `Graph` 的只读字段 MUST NOT 被修改。

---

### Session 2026-11-20（clarify 轮 · 用户参与）

- Q: SC-005 的「方法名与签名与 LangGraph 一致」在 v1 只交付占位图的前提下应如何判定？
  → A: **只判「同名 + 可无参调用 + 返回 bytes」的调用面兼容**；不要求镜像上游的关键字参数族
  （维持 Q1 / X-01；用户 2026-11-20 确认）。
- Q: v1 的占位 PNG 应该长什么样？
  → A: **固定示意图标：3 个方框 + 2 条连线**；图样不反映真实节点 / 边，所有 `Graph`
  MUST 返回相同字节（实现仍以 `draw_mermaid()` 为唯一图源，但占位图不把文本像素化）
  （Q2 / FR-010；用户 2026-11-20 确认）。
- Q: 「3 个方框 + 2 条连线」是指真实 start/end/节点被 edge 连接，还是整个 graph？
  → A: **都不是真实拓扑**。v1 只画**固定示意图标**（不反映真实节点 / 边）；真实 `Graph`
  的节点 / 边拓扑归 v2，MUST NOT 在 v1 实现（Q2 / Out of Scope；用户 2026-11-20 确认）。
- Q: 如何自动验证这张固定示意图标确实画对了？
  → A: **结构判据**：固定 64×64、至少 3 种颜色、非单色；再用两次调用（含不同 `Graph`）
  逐字节相等证明确定性；**不**逐字节比对 golden 哈希（避免 zlib 版本差异误报）
  （Q2 / SC-016；用户 2026-11-20 确认）。
- Q: PNG 编码器遇到预期之外的内部错误（例如未来引入的 bug）时应如何处理？
  → A: **不写 catch-all，让异常暴露**；本地编码器必须对任何 `Graph` 正确，边界靠测试覆盖，
  不得静默兜底成假占位图（Q6 / FR-011；用户 2026-11-20 确认）。

---

### Session 2026-12-17（clarify 轮 · 真实渲染增量 · 串行步 26 · 用户参与）

> 本节裁定随「真实渲染（B23F1 内核接线）· 占位退役」增量节整体落地；
> 增量 FR / 差分 / 回溯义务以本增量节为权威。

- Q: `draw_mermaid_png()` 在本增量保持零参签名，还是开放上游参数？
  → A: **保持零参** `draw_mermaid_png(self) -> bytes`——签名冻结（FR-002 /
  png-contract §1）不动；上游 12 参数不开放：网络族 ×5 与零出站承诺冲突
  （宪法原则 I · 用户确认「零出站承诺正是针对上游对接 mermaid.ink 第三方而设，
  B33F1 即基于零出站设计」）；样式族 ×4 = X-11 关闭区（B22F1 裁定 9 先例）；
  定制需求走合规逃生口 `freegraph.rendering.render_png(graph, options=RenderOptions(...))`
  （B33F1 公开面）；X-01 DIFF 在册保持 · D-08 判词不动 · API 快照零改动
  （裁定 11；用户 2026-12-17 确认）。
- Q: xray=True 时 PNG 的簇框可视化差异（内核平铺 vs 上游有簇框）如何处置？
  → A: **本增量给内核补簇框布局**——用户拍板（2026-12-17）：簇框为**自研内核纯算法
  扩展**（按 xray 节点 id 前缀恢复子图归属 → 簇包围盒 → 节点层下加画簇盒），
  **零新增依赖 / 零新增资产 / `dependencies = []` 不变**（依赖与体积经用户质询后
  确认无障碍）；「提升可视化能力」是本项目目标之一 ⇒ 接受代价：**破 renderer-contract
  §5 冻结面全程序 + 追认**（登记 T-2）+ 既有内核测试全批核对；本增量范围 =
  接线 + 退役 + 判词翻转 + **布局引擎簇盒扩展**；上游簇框语义（subgraph）照抄
  （原则 XI · 结构判据 = xray=True 图形呈现子图分组；xray=False 占位保留无簇）
  （裁定 12；用户 2026-12-17 确认）。
- Q: L1 接线 L3 内核被 G2/G25 冻结门禁拦下（本轮探针新发现的架构冲突）——
  采用哪种接线机制？
  → A: **函数内惰性 import + 具名精确例外**——`draw_mermaid_png()` 方法体内
  `from freegraph.rendering import render_png`（调用时加载 · G1 惰性不变量保持：
  `import freegraph.contracts` MUST NOT 连带加载 `freegraph.rendering`）；
  层注册表（`specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md`）登记新例外
  **`png-wiring-L1-L3`**（仿 `trace-wiring-L3-L5` 先例 · 精确到
  `contracts/graph.py::draw_mermaid_png` → `freegraph.rendering` 单一目标）+
  G2（`tests/contracts/test_architecture.py::scan_internal_imports`）增加同口径
  **精确豁免**（仅此一文件 · 此一方向 · 此一目标）；破冻结面全程序 + 追认
  （登记 T-3）。理由：接线**字面兑现** renderer-contract §10；依赖关系对门禁
  **透明可审计**；MUST NOT 用 `importlib` 动态加载绕行（与 D-18 先例相悖 ·
  留治理死账）。`Graph` 挂 L1 = 上游同构（`langchain_core` 的 `Graph` 即纯数据类 +
  导出方法 · `graph.py:580/:635`）+ B2F1/T-1「仅追加」冻结 ⇒ MUST NOT 挪层
  （裁定 13；用户 2026-12-17 确认）。

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 系统 MUST 提供 `Graph.draw_mermaid_png()` 方法（**与 LangGraph 同名**），
  返回内置 `bytes`（C15）。
- **FR-002**: 该方法 MUST 可**无参调用**；固定脚本
  `get_graph(xray=True).draw_mermaid_png()` MUST 原样可用。
- **FR-003**: 在**离线**环境下调用 MUST **不抛阻断性异常**；MUST NOT 因网络不可达而失败。
- **FR-004**: 返回字节 MUST 是**结构合法的 PNG**（ISO/IEC 15948）：
  ① 8 字节签名；② 首块 `IHDR` 且长度 13；③ 每块长度 / 类型 / CRC 自洽；
  ④ `IDAT` 可 `zlib` 解压且扫描行合法；⑤ 末块 `IEND` 且长度 0、无尾随字节；
  ⑥ 宽 / 高 ≥ 1 且位深 / 颜色类型组合合法。
- **FR-005**: 返回字节 MUST 可被 `IPython.display.Image` 接受；该判定 MUST **独立于
  `IPython`**（以 PNG 结构判据为准，IPython 冒烟为可选）。
- **FR-006**: 实现 MUST 只使用**标准库**（如 `zlib` / `struct`）；MUST NOT 引入任何第三方依赖。
- **FR-007**: 实现路径 MUST **无网络代码**：MUST NOT import / 调用 `socket`、`http`、
  `urllib.request`、`requests`、`httpx`、`aiohttp` 等网络客户端；MUST NOT 访问
  `mermaid.ink` 或任何外部域名；MUST NOT 启动子进程 / 外部浏览器 / `mermaid-cli`。
- **FR-008**: 系统 MUST NOT import `langchain` / `langchain-core` / `langgraph` / `langsmith`；
  MUST NOT 读取任何环境变量。
- **FR-009**: v1 的 PNG 内容 MUST 为**占位图**；「真实图形渲染」MUST NOT 在本 feature 实现；
  MUST NOT 引入 `playwright` / `pillow` / `cairosvg` / `pymupdf` 等渲染依赖；
  `pyproject.toml` MUST NOT 新增 `[project.optional-dependencies]`。
  ⚠️ **2026-12-17 增量注记（占位判据退役）**：「v1 占位 / 真实渲染 MUST NOT 实现」
  为**历史口径**——v2 已取消 + B33F1 自研零依赖内核已交付 ⇒ 本增量以 **FR-021**
  取代（真实渲染接线）；本条中**零渲染依赖 / 零 extra / `dependencies = []`** 部分
  **继续有效**（由 FR-028 承接）。
- **FR-010**: v1 的占位图 MUST 是**真实可解码的固定示意图标**：**3 个方框 + 2 条连线**，
  图样 MUST NOT **反映**真实 `Graph` 的节点 / 边；实现 MUST 仍以 `self.draw_mermaid()` 为
  唯一图源（FR-012），但占位图不把该文本像素化；所有 `Graph` MUST 返回相同字节；
  尺寸 MUST 固定为 **64×64**、**至少 3 种颜色且非单色**；
  MUST NOT 依赖字体 / 外部图片 / 渲染服务。
  ⚠️ **2026-12-17 增量注记（整条退役）**：占位图语义（固定示意图标 / 内容无关 /
  64×64 / ≥3 色非单色 / 不依赖字体）全部**退役**——本增量后 PNG MUST 反映真实拓扑
  （FR-021/FR-025）且 MUST 使用内核字体图集（「MUST NOT 依赖字体」仅指**系统字体**，
  包内自带图集合规 · renderer-contract §7/§8）；「所有 Graph 相同字节」按 **FR-025**
  翻转为内容相关。
- **FR-011**: 对**任何** `Graph`（含空图、退化图、特殊字符节点名）MUST 成功返回 `bytes`；
  MUST NOT 抛异常；MUST NOT 以 catch-all / 静默兜底掩盖内部编码错误（未预期 bug MUST 暴露）。
- **FR-012**: `draw_mermaid_png()` MUST 以 `self.draw_mermaid()` 的返回值为**唯一图源**；
  MUST NOT 另写 mermaid 生成器；MUST NOT 只取静态边、MUST NOT 过滤 / 重算条件边、
  节点声明边、join 边或终结 `END` 边；MUST NOT 改动 `draw_mermaid()` 的输出语义。
  **v1 占位图标不反映真实拓扑**；**v2 真实渲染 MUST 保留全部条件边 / 声明边 / join 边 /
  终结 `END` 边**（不得只渲染静态边）。
  ⚠️ **2026-12-17 增量注记（图源口径重读 · 裁定 11 附带）**：「以 `draw_mermaid()`
  文本为唯一图源」由 **renderer-contract §10 明文取代**（内核读 `Graph` 结构 · 不解析
  文本）⇒ 重读为「**图源同构**：`Graph` 结构与 mermaid 文本互为同构投影 · 内核消费
  结构 = 消费同源」（FR-022）；「MUST NOT 另写 mermaid 生成器」纪律保持；
  「v2 真实渲染 MUST 保留全部条件边 / 声明边 / join 边 / `END` 边」由本增量**兑现**
  （H-2 兑现判据 = FR-022 边全集上图）。
- **FR-013**: PNG 导出 MUST 是**纯只读**：MUST NOT 依赖 `invoke()` / `stream()` 的副作用；
  `stream()` MUST NOT 调用 PNG 导出；MUST NOT 修改 `Graph` 或其共享内部状态。
- **FR-014**: 同一 `Graph` 重复调用 MUST 返回**逐字节相同**的 PNG；**不同 `Graph` 之间亦
  MUST 返回相同占位字节**（固定示意图标）；输出 MUST NOT 依赖随机数 / 时间 / 进程 id /
  环境变量 / 网络 / 外部文件。
  ⚠️ **2026-12-17 增量注记（后半翻转）**：「不同 `Graph` 之间亦返回相同占位字节」
  **翻转**为**内容相关**（不同 `Graph` MUST 返回不同字节 · FR-025 · 内核既有判据）；
  前半「同图同字节」与「零外部状态」**逐字保持**（X-04 核心判据不翻）。
- **FR-015**: 本 feature MUST **仅追加** `Graph.draw_mermaid_png()` 方法：MUST NOT 改
  `Graph` 的字段 / 构造签名 / 不可哈希 / 元组容器；MUST NOT 新增公开顶层符号或公开模块。
- **FR-016**: 该方法 MUST 在**任何运行之前**可用（`compile()` 后、`invoke()` / `stream()` 前）；
  `get_graph(xray=True)` 与 `get_graph(xray=False)` 的返回值 MUST 都具备该方法。
- **FR-017**: MUST 提供**离线等价性证据**：在「全部网络接口不可用」的 CI 任务（G28）中
  本方法仍成功；且 G27 / socket 监测夹具下「框架出站 = 0」（observe-only 归因）。
- **FR-018**: MUST NOT 改动 `harness/demo/target.py` 的**任何一行**；`target.py` diff 断言常驻；
  MUST 交付 `harness/verification/B23F1/manual-verification.md`。
- **FR-019**: 并发 / 重入调用 MUST 成功；实现 MUST NOT 使用模块级可变缓存或写临时文件。
- **FR-020**: 返回类型 MUST 精确为 `bytes`（不是 `str` / `bytearray` / memoryview）；
  长度 MUST > 0。

### Key Entities

- **`Graph.draw_mermaid_png()`**: 自有 `Graph` 上的 PNG 字节导出方法（C15）；
  零必需参数、返回 `bytes`、离线不阻断、确定性。
- **占位 PNG 编码器**: 只依赖标准库的最小 PNG 编码实现（方案 C）；
  产出签名 + `IHDR` + `IDAT` + `IEND`，每块 CRC 自洽；私有助手，不新增公开符号。
  ⚠️ 2026-12-17 注记：**历史条目**（占位退役 · FR-030 死代码注记 · 现行 = FR-021 接线）。
- **固定示意图标**: v1 的占位画面——**3 个方框 + 2 条连线**，所有 `Graph` 相同；
  MUST NOT **反映**真实节点 / 边；固定 **64×64**、至少 3 种颜色、非单色。
  ⚠️ 2026-12-17 注记：**历史条目**（按 FR-021/FR-025 退役 · 画面 = 真实拓扑）。
- **PNG 块结构**: 签名 / `IHDR` / `IDAT` / `IEND` 与每块「长度 + 类型 + 数据 + CRC」；
  合法性判据引用 **ISO/IEC 15948**。
- **唯一图源（mermaid 文本）**: B22F1 的 `Graph.draw_mermaid()` 输出；PNG 路径 MUST 复用它，
  MUST NOT 另算条件边 / 声明边 / join 边。
- **离线证据（socket 监测夹具 + 静态扫描）**: 「框架出站 = 0」与「零网络客户端调用」的
  可判定证据；按调用栈归因，只对 `freegraph/` 断言 0。
- **固定脚本（只读基准）**: `harness/demo/target.py`；本 feature MUST NOT 修改其任何一行。

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 在禁止出站的 CI 任务中，`draw_mermaid_png()` 对一张已编译图的调用**成功率
  == 100%**，且无阻断性异常（断网任务退出码 0）。
- **SC-002**: 返回字节通过 PNG 结构判据的**比例 == 100%**（签名 + `IHDR` + 每块 CRC +
  `IDAT` 解压 + `IEND` + 无尾随字节）。
- **SC-003**: `src/freegraph/**` 静态扫描的网络客户端调用数 == **0**；G27 / socket 监测夹具下
  「框架出站 = 0」（observe-only 归因）。
- **SC-004**: freegraph 的运行时依赖闭包**仍为空集**（新增依赖 == 0；
  `pyproject.toml` 无 `[project.optional-dependencies]`）。
- **SC-005**: API 快照通过：`Graph` 上存在 `draw_mermaid_png`，可无参调用，返回 `bytes`
  （对应上游调用点 P-03；不要求与上游关键字参数族逐项相等）。
- **SC-006**: 在装有 IPython 的环境中，`IPython.display.Image(data)` 构造成功率为 100%
  （**可选冒烟**；权威判据仍是 SC-002）。
- **SC-007**: 同一 `Graph` 连续两次调用、以及**不同 `Graph` 之间**，返回**逐字节相同**的
  PNG（相等率 100%；固定示意图标不反映真实节点 / 边）。
- **SC-008**: 空图、退化图、特殊字符节点名、含条件边 / 声明边 / join 边的图，
  调用成功率均 == 100%。
- **SC-009**: 固定脚本 `target.py` 的 diff 行数 == **0**；人工验证记录存在且正文非空；
  `get_graph(xray=True).draw_mermaid_png()` 在 `invoke()` 前可完成。
- **SC-010**: `sys.modules` 中 `langchain` / `langchain_core` / `langgraph` / `langsmith`
  的出现次数 == 0；环境变量读取次数 == 0。
- **SC-011**: 并发 / 重入调用（≥ 2 个线程或 ≥ 2 次连续调用）成功率 == 100%，
  且不产生临时文件。
- **SC-012**: PNG 的 `IDAT` 解压后的原始扫描行长度 MUST == **12,352**（64 × (1 + 64×3)），
  且每行首字节为合法过滤字节（v1 为 0）。
  ⚠️ **2026-12-17 增量注记（退役）**：12,352 为 64×64 占位图专属常量 ⇒ 随占位退役；
  替代判据 = FR-027（空图 32×32 合法 PNG）+ 内核扫描行契约（renderer-contract §7 ·
  filter 恒 0）。
- **SC-013**: PNG 路径对 `draw_mermaid()` 的调用次数 ≥ 1，且未另写 mermaid 生成器；
  `draw_mermaid()` 的输出在 PNG 调用前后**逐字相同**（文本语义未被改变）。
  ⚠️ **2026-12-17 增量注记（前半退役 · 后半保持）**：「调用次数 ≥ 1」随图源同构
  （FR-022 · renderer-contract §10）退役 ⇒ 接线后调用次数 == **0**（内核直读结构 ·
  T054⑥ 翻转判词承接）；「未另写 mermaid 生成器」与「`draw_mermaid()` 输出逐字
  不变」**保持**（`test_draw_mermaid_output_is_unchanged_by_png` 恒绿承接）。
- **SC-014**: `stream()` 调用前后，`draw_mermaid_png()` 均成功且输出**逐字节相同**；
  `stream()` MUST NOT 调用 PNG 导出。
- **SC-015**: `freegraph.__all__` / `freegraph.graph.__all__` /
  `freegraph.contracts.__all__` / `freegraph.contracts.graph.__all__` 的符号集合**不变**；
  `Graph` 的字段数 / 构造签名 / 不可哈希断言不变。
- **SC-016**: 解码后的占位图 MUST 满足**固定示意图标的结构判据**：固定 **64×64**、
  **至少 3 种颜色且非单色**；MUST NOT 要求与真实节点 / 边对应；
  验证方式为结构判据（**不**逐字节比对 golden 哈希，避免 zlib 版本差异误报）。
  ⚠️ **2026-12-17 增量注记（退役）**：固定示意图标判据随占位退役；替代判据 =
  SC-017…SC-022（真实拓扑 / 簇框 / 双面确定性 / 零依赖闭包 / 扫描清单零遗漏 /
  G1 惰性）；「不逐字节比对 golden 哈希」纪律**保持**（跨 zlib 版本口径）。

### 验收判据（= 立项书 §5.2 B23F1 小目标，逐条可判定）

> 小目标原文：PNG 路径离线不抛阻断性异常

| # | 判据 | 判定方式 | 覆盖 |
|---|---|---|---|
| A1 | 离线不抛阻断性异常 | 断网 CI 任务中 `draw_mermaid_png()` 成功返回 | SC-001 |
| A2 | 返回**合法** PNG 字节 | PNG 结构判据（签名 + 块结构 + CRC 自洽 · 独立于 IPython） | SC-002 / SC-012 |
| A3 | 方法名同名 | `draw_mermaid_png` 存在于 `Graph` 对象上（API 快照） | SC-005 |
| A4 | 零出站 | 静态扫描 + socket 监测夹具「框架出站 = 0」 | SC-003 |

---

## Out of Scope

> ⚠️ **2026-12-17 增量注记**：下列前两条 + 「参数族 / 落盘」两条为**历史口径**
> （v2 已取消 · B33F1 已交付）——处置逐条见增量节 §6 注记批；**红线类条目**
> （`mermaid.ink` / 浏览器 / Node / 渲染依赖库 / 第三方依赖 / extras / `target.py`
> 只读）**全部继续有效**。

- **真实图形渲染**（方案 D）——v2.0 / 可选 `[png]` extra；本 feature MUST NOT 实现。
  ⚠️ 历史口径：v2 已取消 + B33F1 零依赖内核已交付 ⇒ 本增量以 FR-021 兑现真实渲染
  （接线自研内核 · **不是**方案 D 的 `playwright` 路线；方案 D / `[png]` extra 仍不做）。
- **按真实 `Graph` 的节点 / 边绘制拓扑**（含**无文字标签**的简易拓扑）——v1 只画
  **固定示意图标**（3 个方框 + 2 条连线）；真实拓扑归 v2，MUST NOT 提前实现。
  ⚠️ 历史口径：同上 ⇒ 本增量按真实拓扑绘制（FR-021/FR-023）。
- **`playwright` / Chromium / `mermaid-cli` / Node 工具链**——v1 零依赖承诺。
- **`pillow` / `cairosvg` / `svglib` / `pycairo` / `matplotlib` / `pymupdf` / `resvg-py`**
  ——许可证与依赖红线；MUST NOT 引入。
- **`mermaid.ink` 或任何远程渲染服务**——永久排除（宪法原则 I 网络层黑名单）。
- **上游 `draw_mermaid_png` 的参数族**（`draw_method` / `output_file_path` / `background_color` /
  `padding` / `max_retries` / `retry_delay` / `base_url` / `proxies` / `curve_style` /
  `node_colors` / `wrap_label_n_words` / `frontmatter_config`）——v1 零参；v2 再评估。
  ⚠️ 2026-12-17 注记：「v2 再评估」已到期重裁 ⇒ **裁定 11 = 保持零参**（永不开放；
  定制走 `render_png` + `RenderOptions` 逃生口）。
- **PNG 文件落盘 / 输出路径**——v1 不写文件；归 v2。
  ⚠️ 2026-12-17 注记：随裁定 11 一并定格——**不落盘**（X-02 保持 · 内核亦不落盘）。
- **修改 `draw_mermaid()` 的文本语义 / 转义 / 确定性**——归 B22F1，本 feature 只消费。
- **模拟执行 / 运行期跳转记录**——图导出只读静态规格；本 feature MUST NOT 依赖运行。
- **节点别名 / `context` 通道**（B8F3）——PNG 路径沿用 B22F1 的节点名口径。
- **前端 / 可视化 UI**（v2 / B26）。
- **修改 `harness/demo/target.py`**——只读基准。
- **新增公开模块 / 公开顶层符号 / 第三方依赖 / extras**。

---

## Assumptions

- **上游版本**：行号取证 = `langgraph 1.2.11` + `langchain-core 1.6.3`；
  `.venv` 差分组 = `langgraph 1.2.11` + `langchain-core 1.7.6`（离线行为已重新实测同款）；
  换版本 MUST 重新核实全部行号与差分断言（宪法原则 XI）。
- **v1.0 无 extra**：宪法 v1.7.0 / 立项书 D15 已冻结「v1.0 发行元数据不含依赖包名」
  ⇒ 本 feature 只交付方案 C；`[png]`（`playwright`）与 B26（纯 Python 渲染器）归 v2.0。
- **占位图的消费语义**：下游只要求「可被 `IPython.display.Image` 接受的合法 PNG」；
  占位图固定为**示意图标**（3 个方框 + 2 条连线，所有 `Graph` 相同），**不**承诺表达
  真实图结构。真实图形渲染是 v2 的增值能力，不是 v1 的验收判据。
  ⚠️ **2026-12-17 增量注记（历史口径）**：v2 已取消 + B33F1 已交付 ⇒ 真实图形渲染
  就是 **v1 的验收判据**（增量节 FR-021）；「可被 `Image` 接受的合法 PNG」要求保持。
- **`IPython` 属脚本自身依赖**：freegraph MUST NOT 引入 `IPython`；合法性判据 MUST 独立实现。
- **PNG 规范**：判据以 **ISO/IEC 15948**（W3C PNG 规范）为准；CRC 为 PNG 规定的 CRC-32。
- **离线 CI 的可行性**：CI 可提供「全部网络接口不可用」的任务（网络命名空间 / 防火墙）；
  socket 夹具**只观测、不阻断**、按调用栈归因（MUST NOT 用阻断式 socket 夹具替代 G27 的
  observe-only 归因）。
- **固定脚本只读**：`harness/demo/target.py` MUST NOT 被本 feature 改动；本 feature 只保证其
  「PNG 导出」环节可越过，`invoke()` 之后的行为归 B7F3 / B8F1 等已交付 feature。
- **零第三方运行时依赖**：PNG 编码只用标准库 `zlib` / `struct` / `binascii`（或等价标准库）；
  类型 / API 快照只用标准库 `inspect`。
- **证据门禁**：与上游的每条语义对应 MUST 在 `research.md` / `contracts/upstream-parity.md`
  标注版本 + `路径:行号`；行为断言 MUST 有实测支撑（禁止只读源码下断言）。
- **人工门禁**：`harness/verification/B23F1/manual-verification.md`
  MUST 写明验证环境（含断网方式）、步骤、实际输出（字节数 / 结构判据结果 / 出站计数）、
  结论与遗留问题。

---

## 2026-12-17 B23F1 真实渲染（增量 · 串行步 26 · spec 已裁定 · plan / tasks 已就位）

> **一句话**：`Graph.draw_mermaid_png()` 从「固定示意图标占位」升级为「**真实图形
> 渲染**」——经 **B33F1 内核**（`freegraph.rendering.render_png(self)` ·
> renderer-contract §10 唯一接线路径 · 默认 `RenderOptions()`）返回**反映真实图拓扑**
> 的合法 PNG 字节（全节点 / 全边 / 名称 / metadata 上图 · xray=True 呈现子图簇框 ·
> 确定性 · 零出站 · 离线必然成功），渲染内核**零重造**；同步完成**占位退役 +
> 判词翻转批 + COMPAT 销账登记 + 冻结断言扫描**。
>
> **依据**：`COMPAT.md` :51（「真实渲染（依赖 B33F1）」）· :111（串行步 26 · 前置 =
> 步 1 B33F1 ✅ + 步 25 B22F1 增量 ✅）· :149（依赖边 B33F1 → B23F1）· `## v1 圆满
> 清单`（v2 取消）；`specs/b33f1-local-graph-renderer/contracts/renderer-contract.md`
> **§10**（B23F1 接线唯一权威）/ §5（布局 · 本增量修订）/ §7（PNG）/ §9（确定性）/
> §11（明确不做）；v1.0 圆满定义（发起者 · 可视化三点之 ① 图形侧收口）。
>
> **⚠️ 本轮边界**：只改本 spec；`src/` / `tests/` / `COMPAT.md` / `plan.md` /
> `tasks.md` 一律未动（回溯义务见 §7 · 实现归 `/speckit.plan` → tasks）。

### §1 探针复核（2026-12-17 · 沙箱实跑 · 宪法 v1.11.0「行为断言 MUST 实测」）

**⚠️ 版本漂移登记**：`.venv` 现装 `langgraph 1.2.11` + **`langchain-core 1.9.1`**
（旧基线 1.6.3 / 1.7.6）——本节全部上游行号已按 **1.9.1** 重新核实；换版本 MUST
再核（原则 XI）。

| # | 探针 | 实测结果 |
|---|---|---|
| E-09 | 内核空图 | `render_png(Graph())` = **95 字节 · 32×32** · 块序列恰 `IHDR/IDAT/IEND` · 解压扫描行 3104 = 32×(1+96) · **单色白（1 色）**（⇒ 空图判据 = FR-027；占位「≥3 色非单色」判据退役） |
| E-10 | 内核确定性 | 同图两次调用**逐字节相同** ✅；**不同图不同字节** ✅（⇒ FR-025 翻转的既有判据） |
| E-11 | 内核全要素 | 4 节点（含 CJK 名「智能体」+ metadata `{"model": "qwen"}`）+ 3 边（含条件边）：PNG 149×394 合法；SVG 同源呈现 `model = qwen` / 4 节点组 / 3 边组 / 条件边虚线（`data-conditional="true"`）✅ |
| E-12 | 内核布局形态 | 分层平铺 · **无簇盒逻辑**（`_layout.py` 无 cluster/subgraph）⇒ 簇框 = 本增量扩展对象（裁定 12 · Q2=A） |
| E-13 | 占位现状 | `draw_mermaid_png()` = **173 字节 · 64×64** · 与图内容无关（空图同字节）✅（B22F1 E-24 复证 · 退役对象） |
| E-14 | 上游签名 | `langchain_core.runnables.graph.Graph.draw_mermaid_png` @ **1.9.1 · `graph.py:635-648`**：**12 个 keyword-only 参数**（`curve_style` / `node_colors` / `wrap_label_n_words` / `output_file_path` / `draw_method=MermaidDrawMethod.API` / `background_color` / `padding` / `max_retries` / `retry_delay` / `frontmatter_config` / `base_url` / `proxies`）→ `bytes` ✅ |
| E-15 | 上游文本源 | `graph.py:692-698`：先 `self.draw_mermaid(...)` 再交渲染器（1.9.1 复核 · 旧注 :692-698 恰好未漂移） |
| E-16 | 上游外呼点 | `graph_mermaid.py:462-463`（默认 `https://mermaid.ink`）· `:501`（`requests.get`）· `:521-541`（重试耗尽 `ValueError` 路径）（1.9.1 复核） |
| E-17 | 上游离线行为 | **DNS 拦截实跑**：`ValueError: Failed to reach https://mermaid.ink API while trying to render your graph after 1 retries…` ✅（D-04 DIFF 判词 1.9.1 复证） |
| E-18 | 上游挂载点 | `langgraph/pregel/main.py:845`（`get_graph`）· `:919`（`self.get_graph().draw_mermaid_png()`）——与旧取证一致 |
| E-19 | 文档锚点 | `harness/docs/oss/python/langgraph/use-graph-api.md`：Mermaid 节 :2378 · PNG「Using Mermaid.Ink」:2425-2433（默认 API · 外呼）· Pyppeteer 节 :2438-2452（旧锚 :2422-2464 微调重读） |
| E-20 | B30F1 镜像核对 | 上游 `langchain_core/runnables/graph.py` **零 `async def`**（grep 计数 0）⇒ `draw_mermaid_png` 为同步静态面 ⇒ **B30F1 无 async 镜像义务**（执行点钉死） |
| E-21 | 测试基线 | 全量 `pytest tests/` = **3903 passed / 17 skipped 全绿**（⇒ §8 扫描清单中「现绿」即基线；接线后变红者 = 占位判据专属断言） |

### §2 裁定落地（权威记录 = Clarifications · Session 2026-12-17）

| 裁定 | 决策点 | 结果 | 冻结面影响 |
|---|---|---|---|
| **裁定 11** | 签名口径 | **保持零参** `draw_mermaid_png(self) -> bytes`（FR-002 / png-contract §1 不动 · X-01 / D-08 DIFF 在册保持 · API 快照零改动）；定制走 `render_png(graph, options=RenderOptions(...))` 逃生口（B33F1 公开面） | **零**（签名 / 快照 / 计数全不动） |
| **裁定 12** | PNG 簇框 | **本增量给内核补簇框布局**（自研纯算法扩展：xray 节点 id 前缀 → 子图归属 → 簇包围盒 → 节点层下加画簇盒；**零新增依赖 / 零新增资产 / `dependencies = []` 不变**）；xray=False 占位保留无簇（⚠️ 2026-12-17 analyze 轮细化：簇判据 = **`:` 前缀存在性**而非 xray 取值——含 `:` 前缀节点的图无论 xray 均成簇 · 与 `draw_mermaid` 同构 · 见 FR-023 / D-14） | **破 renderer-contract §5 冻结面**（登记 **T-2** · 追认） |
| **裁定 13** | L1→L3 接线机制 | **方法内惰性 import + 具名精确例外 `png-wiring-L1-L3`**（层注册表登记 · 仿 `trace-wiring-L3-L5` 先例 · 精确到 `contracts/graph.py::draw_mermaid_png` → `freegraph.rendering` 单一目标）+ G2 同口径精确豁免；MUST NOT `importlib` 绕行；G1 惰性不变量保持（`import freegraph.contracts` MUST NOT 连带加载 `freegraph.rendering`） | **破 G2 / G25 门禁冻结面**（登记 **T-3** · 追认） |

**执行点钉死（不问 · 照抄/实测即答案）**：图源口径 = 图源同构（renderer-contract §10
明文取代 · FR-022）；占位退役 = 唯一合规解（FR-011 排除 catch-all 兜底 ⇒ 接线后占位
编码器成为死代码）；metadata 上图（E-11 · `_layout.py:190` `_metadata_entries` 与
`draw_mermaid` 共用）；空图判据（E-09 · 32×32）；失败信号（renderer-contract §9 直通 ·
FR-011「不 catch-all」保持）；CJK（内核字体图集 · 不读系统字体）；并发（内核纯函数 ·
FR-019 保持）；`xray` 两值（FR-016 保持 · xray=False 无簇 / xray=True 有簇）。

### §3 增量功能需求（编号续接 FR-020）

- **FR-021（真实渲染主体 · 取代 FR-009 占位主体 / FR-010 整条 / P-10 判词）**：
  `draw_mermaid_png(self) -> bytes` MUST 调用 `freegraph.rendering.render_png(self)`
  （renderer-contract §10 · 默认 `RenderOptions()`）；返回字节 MUST 反映真实图拓扑：
  全节点（`Node.name or Node.id` 标签）/ 全边（`Graph.edges` 全集）/ metadata
  （`key = value` 行）上图；MUST NOT 重新实现布局 / PNG 编码 / 字体；MUST NOT 另写
  渲染路径；固定脚本 `target.py:163` 无参调用 MUST 原样可用（FR-002 保持）。
- **FR-022（图源同构 · 重读 FR-012 / H-1 / H-2 / D-1）**：`Graph` 结构与 mermaid
  文本互为同构投影，内核消费 `Graph` 结构 = 消费同源；MUST NOT 另写 mermaid 生成器、
  MUST NOT 解析 mermaid 文本取图源；H-2 兑现判据 = **条件边 / 节点声明边 / join 边 /
  终结 `END` 边全部上图**（内核渲染 `Graph.edges` 全集 · 实证项）。
- **FR-023（簇框布局 · 裁定 12）**：xray=True 的渲染 MUST 呈现子图分组（簇盒 +
  簇内节点；**边路由沿用内核 §5.4 不变** · 簇盒 = 背景层 · painter 序在边与节点
  之下 · 2026-12-17 analyze 轮订正）；簇归属按节点 id 的 `:` 前缀链恢复
  （如 `sub:inner_a` ⇒ 簇 `sub` · **无 xray 特判** —— 用户自定义 id 自带 `:`
  同样成簇 · 与 `draw_mermaid` 结构簇框同构 = 图源同构 · D-14），支持嵌套；
  **无 `:` 前缀节点的图 MUST 无簇盒**（判据 = 前缀存在性 · 非 xray 取值 ·
  2026-12-17 analyze 轮订正——xray=False 的正常形态无前缀节点 ⇒ 天然无簇；
  上游经 mermaid.ink 的 subgraph 视觉**不逐像素对拍** · 结构判据 = 分组呈现）；
  簇盒样式（底色 / 描边 / 标签）为自研设计（`cluster_padding` 等 = 渲染器
  模块级私有常量 · MUST NOT 新增 `RenderOptions` 字段）；renderer-contract §5
  修订版生效（T-2）。
- **FR-024（接线机制 · 裁定 13）**：接线 MUST 为 `draw_mermaid_png()` 方法体内
  `from freegraph.rendering import render_png`（惰性 · 调用时加载）；层注册表 MUST
  登记 `png-wiring-L1-L3` 精确例外；G2 扫描 MUST 仅豁免「此一文件 · 此一方向 ·
  此一目标」；`import freegraph.contracts` MUST NOT 连带加载 `freegraph.rendering`
  （G1 判据保持）；MUST NOT 以 `importlib` 等动态加载绕开门禁。
- **FR-025（确定性双面 · 翻转 FR-014 后半 / D-07）**：同一 `Graph` 重复调用 MUST
  逐字节相同（核心保持 · X-04 不翻）；**不同 `Graph` MUST 返回不同字节**（内容相关 ·
  内核判据 E-10）；输出 MUST NOT 依赖随机数 / 时间 / 进程 id / 环境变量 / 网络 /
  外部文件（保持）。
- **FR-026（失败信号直通 · FR-011 保持）**：内核 §9 语义直通——合法图永不抛；
  非法图显式 `ValueError` / `TypeError`；MUST NOT catch-all / 静默兜底；离线 / 零出站
  语义不变（FR-003 / FR-007 / FR-017 保持）。
- **FR-027（空图判据翻转）**：空图 MUST 返回 **32×32** 合法 PNG（内核判据 E-09 ·
  `test_b33f1_png.py` 既有）；SC-012 的 12,352 常量判据退役。
- **FR-028（零依赖红线 · 承接 FR-009 有效部分）**：`dependencies = []` 不变；
  `pyproject.toml` MUST NOT 新增 extras；渲染路径零第三方 import；`mermaid.ink` /
  浏览器 / Node / `mermaid-cli` 红线不破；簇框扩展 MUST 零新增资产（复用既有字体
  图集与颜色）。
- **FR-029（零新增公开符号）**：`freegraph.rendering` 公开面恰为
  `RenderOptions` / `render_png` / `render_svg`（B33F1 已交付）；门面 **11** /
  契约层 **50** / runtime **32** / COMPAT 机读段 **57** 行恒定；
  `public-api-snapshot.txt` 零改动；`__all__` 四处不变（SC-015 保持）。
- **FR-030（占位退役 · 拆分而不删）**：`_encode_placeholder_png` /
  `_placeholder_rgb_rows` 成为死代码 ⇒ **退役注记**（docstring 标注历史 + 增量指向 ·
  MUST NOT 静默删除既有已发布代码——宪法 v1.14.0「拆分而不删」；是否物理删除归
  plan 决策并登记）；FR-009 / FR-010 退役注记生效（见上文内联注记）。

### §4 增量成功判据（编号续接 SC-016）

- **SC-017（真实拓扑上图）**：对含多节点 / 多类型边 / metadata / CJK 名的图，
  `draw_mermaid_png()` 返回字节通过 PNG 结构判据（FR-004 判据保持）**且**其同源 SVG
  （同一 `Layout`）呈现全部节点组 / 边组 / metadata 行（结构投影断言 · 判据级 ·
  **不**断言像素）；成功率 100%。
- **SC-018（簇框）**：xray=True 图形呈现子图分组（簇盒结构断言 · 判据级）；
  **无 `:` 前缀节点的图无簇盒**（同构口径 · 与 `draw_mermaid` 同判据 · 2026-12-17
  analyze 轮订正）；两类图导出均成功（FR-016 保持）。
- **SC-019（双面确定性）**：同图连续两次调用逐字节相同率 100%；不同图字节相异率
  100%。
- **SC-020（零依赖闭包）**：新增依赖 == 0；`public-api-snapshot.txt` diff == 0；
  四处 `__all__` 不变；渲染路径第三方 import == 0。
- **SC-021（扫描清单零遗漏）**：§8 清单内全部红点在实现批处置完毕且全量测试绿；
  清单外无未登记变红（宪法 v1.11.0）。
- **SC-022（G1 惰性）**：`import freegraph.contracts` 后 `sys.modules` 中无
  `freegraph.rendering`；调用 `draw_mermaid_png()` 后加载（一次性）。

### §5 增量差分场景（编号续接 D-10）与 P / X 表处置

| # | 场景 | 断言（可判定 · 结构/类别） | 判词 |
|---|---|---|---|
| D-11 | 内容相关性 | freegraph 不同 `Graph` 返回不同字节；MUST NOT 要求上游相等（上游渲染服务不承诺） | STRICTER（翻转批） |
| D-12 | 簇分组 | xray=True：freegraph mermaid 文本含 `subgraph`（B22F1）且图形呈现分组（结构投影）；上游对照需网络 ⇒ 缺席即 skip | SAME（判据级） |
| D-13 | 图源同构 | PNG 与 `draw_mermaid()` 为同源投影：同一 `Graph` 的两者节点/边集合一致（结构对结构 · MUST NOT 解析文本比对字节）；内核 MUST NOT 解析 mermaid 文本（静态断言） | SAME（判据级 · 形态 DIFF 注记：上游以文本为中介 · freegraph 直读结构） |

**既有差分类复核（1.9.1 实测）**：D-04（离线 `ValueError` · E-17）✅ 判词保持；
D-08（签名 12 参数 vs 零参 · E-14）✅ 判词保持（裁定 11）；D-09（零出站）✅ 保持；
D-01/D-02/D-03/D-05/D-06/D-10 ✅ 不受本增量影响（方法存在 / bytes / 调用点 / 结构判据 /
空图 / 类型来源）。**D-07 翻转**（见上文内联注记 + D-11；翻转后保留的「同图同字节」
判词在 plan/tasks 中命名 **D-07′** · 2026-12-17 analyze 轮补注）。

**P 表处置**：P-10（PNG 内容）**翻转重读**——两侧均返回真实渲染图像 ⇒ 判词
DIFF → **SAME（判据级 · 真实图形）**，附形态注记（自研布局 vs mermaid.ink 服务 ·
MUST NOT 像素对拍）；P-11（确定性）**部分翻转**——「同图同字节」STRICTER 保持，
「不同 Graph 亦相同」作废（D-11）；P-08（文本来源）**重读**为图源同构（D-13 ·
renderer-contract §10 取代）；P-06 / P-07 / P-04 / P-09 / P-05 / P-12 / P-14 判词
不动（P-05 的「真实本地渲染归 v2」按 X-03 退役注记重读为「归本增量 · 自研内核」）。

**X 表处置**：X-01 / X-02 按裁定 11（注记已内联）；**X-03 退役**（注记已内联）；
X-04 核心保持 + 后半翻转（注记已内联）；X-05 保持。**不新增 X-06**——簇框差异已由
裁定 12 在 v1 内消解（非「登记后搁置」），无遗留偏离。

### §6 占位退役与判词翻转批（旧条款注记总表 · 拆分而不删）

| 旧条款 | 处置 | 替代 / 依据 |
|---|---|---|
| Status 行「Draft」 | 已订正（内联） | M2 已交付 · 本增量待实现 |
| v1 口径块「真实渲染归 v2.0」 | 历史注记（内联） | v2 取消 + B33F1 交付；「零 extra」承诺保持 |
| Out of Scope「真实渲染（方案 D）」 | 历史注记（内联） | FR-021（自研内核路线 · 非方案 D） |
| Out of Scope「真实拓扑归 v2」 | 历史注记（内联） | FR-021/FR-023 |
| Out of Scope「参数族 v2 再评估」 | 已重裁（内联） | 裁定 11 保持零参 |
| Out of Scope「落盘归 v2」 | 已定格（内联） | 裁定 11 不落盘 |
| FR-009 | 占位主体退役 · 零依赖部分有效（内联） | FR-021 / FR-028 |
| FR-010 | 整条退役（内联） | FR-021/FR-025/FR-027 |
| FR-012 / H-1 / H-2 | 图源口径重读（FR-012 内联 · H-1/H-2 见表注） | FR-022 · renderer-contract §10 |
| FR-014 后半 | 翻转（内联） | FR-025 |
| SC-012 / SC-016 | 退役（内联） | FR-027 / SC-017…SC-022 |
| Q2 / Q5 / Q7 / Q9（2026-11-20 设计裁定） | **历史裁定注记**：Q2「固定示意图标」/ Q5「文本唯一图源」/ Q7「不同 Graph 相同」/ Q9「方案 D 归 v2」均被本增量取代或翻转（Q1 / Q3 / Q4 / Q6 / Q8 / Q10 保持） | 本节 + 裁定 11…13 |
| H-8「v1 只交付占位」 | 历史注记（立项书原文不改 · spec 内注记） | 「需依赖」前提被 B33F1 证伪 |
| D-1（→B25F1）/ D-2（→v2/B26）/ D-3（→B24F1） | D-1 保持（实测记录判据不变）；**D-2 退役**（v2 取消 · 真实渲染本增量兑现）；D-3 的「占位图 + v2 升级路径」口径待 COMPAT 销账重读 | 本节 + §7 |
| X-03 / D-07 | 退役 / 翻转（内联） | 裁定 12 · D-11 |
| `_encode_placeholder_png` / `_placeholder_rgb_rows` | 死代码退役注记（拆分而不删） | FR-030 |

### §7 破冻结面登记与回溯修订义务表

**破冻结面（均须发起者追认 · 实现批执行）**：

| # | 冻结面 | 内容 | 追认 |
|---|---|---|---|
| **T-1**（既有） | B2F1 `Graph` 类型面 | 本增量**不新增破面**：仍「仅追加语义、方法面不变」（`draw_mermaid_png` 签名 / 挂载点 / 返回类别不动 · 仅内部实现替换） | 处置注记即可 |
| **T-2**（新） | B33F1 renderer-contract **§5 布局契约** | 新增簇盒布局语义（簇归属 / 簇盒几何 / **边路由沿用 §5.4 不变** · 簇盒 = 背景层 / 无 `:` 前缀图无簇）；§10 接线口径不变；既有 §5 条款拆分而不删 | 裁定 12 · 用户 2026-12-17 |
| **T-3**（新） | **G2**（`test_architecture.py::scan_internal_imports`）+ **G25 / 层注册表** | `png-wiring-L1-L3` 精确例外（仅 `contracts/graph.py::draw_mermaid_png` → `freegraph.rendering` 单一目标）；仿 `trace-wiring-L3-L5` 先例 | 裁定 13 · 用户 2026-12-17 |

**回溯修订义务表（实现批 · 本轮不动）**：

| 文件 / 目录 | 义务 |
|---|---|
| `COMPAT.md` | :51 行销账「真实渲染已交付」；:111 步 26 状态；:180 `Graph` 机读行注记（占位口径 → 真实渲染 · B22F1 增量注记衔接 · `MATRIX_ROWS_UPDATABLE_BY_B23F1` 白名单已放行该行 · 等价程度不得变差）；:239 #13 行重读；:275 F 域行重读；机读段 57 行恒定 |
| `specs/b33f1-local-graph-renderer/contracts/renderer-contract.md` | §5 修订（T-2 · 簇盒语义 · 拆分而不删）+ §10 接线兑现注记 + §11「不改 `draw_mermaid_png`」的边界注记（B33F1 自身仍不改 · 改动归 B23F1） |
| B22F1 承接注记回填 | `harness/features/README.md` :170 段 + `harness/features/B23F1_draw_mermaid_png离线不阻断.md`「下游承接（B22F1 增量）」节 →「已兑现」；B22F1 spec 增量节 §12 下一棒注记；**E-24 注记**（占位内容无关 → 内容相关）；**不重复销账** |
| `src/freegraph/contracts/graph.py` | `draw_mermaid_png` 内部改调 `render_png(self)`（惰性 import · T-3）+ 占位编码器死代码退役注记（FR-030） |
| `src/freegraph/rendering/**` | **簇盒布局扩展**（裁定 12 · T-2 · 预期改动：`_layout.py` 为主）；除簇盒外零重造纪律保持 |
| `tests/` | 真实渲染单测（替换 §8 红点）+ 差分 D-11…D-13 + `test_b33f1_*` 簇盒核对 + G2 豁免用例（`png-wiring-L1-L3` 精确性自检） |
| `tests/contracts/test_architecture.py` + `specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md` + `harness/scripts/gates/gate_G25_import_graph.py` | T-3 例外登记与豁免实现（精确到单一目标 · MUST NOT 泛化） |
| `harness/verification/B23F1/` | `acceptance.py` 64×64 判据翻转（§8 红点 ⑨）+ `manual-verification.md` 增量节（真实渲染实测记录） |
| `harness/demo/` | `visualization.py` 真实 PNG 用例扩展（`looks_like_png` 恒绿 · 增量 = 内容相关性 + 簇框目检项）；`target.py` **只读不动** |
| `harness/features/README.md` + 下游提示词初稿 | **B25F1**（终验覆盖真实 PNG · 其 spec P-04 :225「占位 PNG / 真实渲染归 v2.0」旧口径届时重读）；**B34F1**（renderer-contract §10 `data-*` 复用纪律 + 簇盒已由本增量交付 ⇒ 无遗留 owner）；**B30F1**（零镜像义务 · E-20 证据在册） |
| `plan.md` / `tasks.md`（本 feature） | 增量任务化（接线 / 簇盒 / 退役 / 扫描处置 / 销账 / 验收） |
| `specs/b23f1-.../contracts/png-contract.md` | 增量修订节：§1 签名（零参保持）/ §2 调用流（图源同构）/ §3 固定图标（退役）/ §5 失败信号（内核直通）——拆分而不删 |
| `specs/b23f1-.../contracts/upstream-parity.md` + `research.md` | 版本漂移注记（langchain-core **1.9.1** · E-14…E-19 行号复核）+ P-10/P-11/P-08 判词翻转/重读同步——拆分而不删 |

### §8 冻结断言扫描清单（沙箱实测 · 宪法 v1.11.0 · 基线 = E-21 全绿）

**红点（现绿 → 接线后 MUST 变红 ⇒ 实现批逐个处置 · 共 9 处）**：

| # | 位置 | 现判据 | 处置方向 |
|---|---|---|---|
| ① | `tests/contracts/test_graph_png.py::test_ihdr_is_64x64_rgb8`（:111） | 空图 64×64 | 翻转为「合法 RGB8 · 尺寸 = 布局函数输出」（空图 32×32 单测另立） |
| ② | 同文件 `::test_idat_decompresses_to_expected_scanlines`（:129） | 常量 12,352 | 翻转为按 IHDR 宽高计算扫描行长度 |
| ③ | 同文件 `::test_palette_has_at_least_three_colors`（:150） | 恰含占位三色 | 退役占位三色断言；真实图多色断言另立 |
| ④ | 同文件 `::test_image_is_not_monochrome`（:156） | 非单色 | 翻转为「非空图非单色」（空图单色白 = 内核判据 E-09） |
| ⑤ | 同文件 `::test_different_graphs_are_byte_identical`（:165） | 不同图同字节 | **翻转**为不同字节（FR-025 / D-11） |
| ⑥ | 同文件 `::test_png_calls_draw_mermaid_once_and_ignores_text`（:193） | `draw_mermaid` 调用次数 == 1 + 文本被忽略 | **翻转**：内核不消费文本 ⇒ 调用次数 == 0（图源同构 D-13 静态断言替代） |
| ⑦ | `tests/facade/test_get_graph.py::test_png_placeholder_is_content_independent`（:168） | E-24/T067③ 守卫：占位字节恒定 | **翻转**为内容相关（承接注记回填联动） |
| ⑧ | `tests/differential/parity_probe.py` png D-07（:7457-7463） | 不同 Graph 相等（STRICTER） | 翻转为 D-07′（同图同字节 STRICTER 保持）+ 新增 D-11 |
| ⑨ | `harness/verification/B23F1/acceptance.py`（:21-22 WIDTH/HEIGHT=64 + `_png_failures` 尺寸断言） | 64×64 | 翻转为内核尺寸语义（空图 32×32 · 非空图 = 布局输出）+ 内容相关判据 |

**恒绿确认（实测核对 · 无需改动）**：`test_two_calls_are_byte_identical`（同图确定性保持）·
`test_chunk_sequence_is_exactly_ihdr_idat_iend`（内核块序列恰 IHDR/IDAT/IEND · E-09）·
`test_extra_arguments_raise_typeerror`（裁定 11 零参保持）· `test_empty_graph_returns_bytes` /
`test_degenerate_graph_returns_bytes` / `test_special_character_node_names_return_png` /
条件边 / join 边用例（内核全通过 · E-09/E-11）· `test_draw_mermaid_output_is_unchanged_by_png` ·
`test_ipython_image_accepts_when_available` · `tests/runtime/test_graph_offline.py` 4 件（零出站 /
代理环境隔离 / langchain 家族不加载——内核同零出站）· `tests/runtime/test_graph_png_offline.py`
（流式隔离 / 并发 / 文件副作用）· `test_get_graph.py::test_xray_false_keeps_placeholder_and_deterministic`
（**名含 placeholder 但断言的是 xray 节点结构非 PNG 字节** ⇒ 不受影响）·
`test_facade_gates.py`（`MATRIX_ROWS_UPDATABLE_BY_B23F1` 白名单已放行 `Graph` 行）·
`test_parity_probe.py` D-08（零参保持）· `_png_looks_valid`（最小判据恒绿）·
`harness/demo/visualization.py` `looks_like_png` 系（恒绿）· `harness/verification/B25F1/fake_round.py`
（签名判据恒绿）· `test_b25f1_final_acceptance.py`（1×1 替换判据恒绿 · B25F1 批复核）。

### §9 零依赖红线与现行口径（承接义务 ③）

- `dependencies = []` 不变；无 extras；渲染路径（含簇盒扩展）零第三方 import；
  `mermaid.ink` / 浏览器 / Node / `mermaid-cli` / `playwright` / 渲染依赖库红线不破。
- 公开面现行口径：**门面 11 / 契约层 50 / runtime 32 / COMPAT 机读段 57 行**恒定；
  `freegraph.rendering` 公开面 = `RenderOptions` / `render_png` / `render_svg`（零新增）；
  `public-api-snapshot.txt` 零改动（裁定 11）。
- B30F1 镜像义务 = **零**（E-20：上游 `graph.py` 零 `async def`）。

### §10 v1.0 完整性审计（可视化三点 · 发起者定义）

| 可视化能力 | 状态 | owner |
|---|---|---|
| ① mermaid 导出 | 文本面 ✅（B22F1 基础面 + 增量簇框 T-7）；**图形面 = 本增量**（PNG 真实渲染 + 簇框） | B22F1 ✅ / **B23F1 本增量** |
| ② 事件流导出（LangFuse 等可加载） | ✅ 已交付 | B8F2 / B35F1 ✅ |
| ③ SDK 钩子（IDE/RPA 可调用） | renderer-contract §10：B34F1 复用 SVG 静态视图 MUST 用 §6.3 `data-*` 标识（本增量簇盒扩展后 SVG 需带簇标识 ⇒ 登记给 B34F1 消费口径） | B34F1（步 28） |

**审计结论**：无「留给 v2」的 runtime 项；无「平台化再说」项；X-03 退役后无遗留
偏离登记；簇框差异由裁定 12 在 v1 内消解。

### §11 plan 阶段待定项（非阻塞 · 明确不属 clarify 决策点）

> 以下 5 项是**执行 / 设计细化**（plan 阶段裁定即可 · 不影响本 spec 的验收判据
> 与冻结面口径）——列出以防被误读为「spec 有歧义」：

| # | 待定项 | 为何不是 clarify 决策点 |
|---|---|---|
| P-1 | 占位编码器（`_encode_placeholder_png` / `_placeholder_rgb_rows`）**物理删除 vs 仅退役注记**（FR-030） | 治理原则「拆分而不删」已定方向；物理删除不破坏任何公开面 / 判据 ⇒ 纯执行选择 |
| P-2 | G2 / G25 豁免的**实现结构**（白名单常量形态 · 注册表解析方式 · 自检用例形态）（T-3 / FR-024） | 判据已钉死（仅此一文件·此一方向·此一目标 + G1 惰性）；实现形态归 plan |
| P-3 | 簇盒**视觉参数**（底色 / 描边 / 标签位置 / 嵌套间距） | 判据级已钉死（FR-023「分组呈现 · 结构断言 · 不逐像素对拍」）；视觉参数是自由设计空间 |
| P-4 | 簇归属**前缀解析规则**的边界（用户自定义节点 id 含 `:` 但非 xray 派生时的处置 · 嵌套前缀 `a:b:c` 的簇层级重建） | 需先核对 B27F1 xray 前缀语义的既有实现与测试 ⇒ plan 阶段以源码 + 实测钉死；FR-023 的「按前缀恢复 + 支持嵌套」已给方向 |
| P-5 | D-12 上游对照的**网络依赖与 skip 策略**细节（`FREEGRAPH_ALLOW_UPSTREAM_PNG` 口径沿用与否） | 既有「缺席即 skip」纪律（B5F2）已覆盖；细节归 plan |

### §12 完成标准自查（本轮 spec 层）

- [x] 与 COMPAT v1 清单 / B33F1 交付事实 / 上游 1.9.1 冲突的「现行」MUST 全部完成
      历史标注或增量替代（Status / v1 口径块 / Out of Scope ×4 / FR-009/010/012/014 /
      SC-012/016 / D-07 / X-01…X-04 / Q2·Q5·Q7·Q9 / H-8 / D-2）
- [x] 3 个决策点全部拍板（裁定 11 / 12 / 13 · 用户 2026-12-17 确认）
- [x] 真实渲染主体与配套面逐条有上游锚点（E-09…E-21 · 版本 + `路径:行号` · 实跑）
- [x] 图源口径守卫（FR-022 · 内核零重造 FR-021 · H-2 边全集兑现判据在册）
- [x] 零依赖红线在册（FR-028 / §9）；无「留给 v2」runtime 项（§10）
- [x] 承接义务三条登记：① §8 扫描清单（实测 9 红点 + 恒绿核对）② §7 验收面同批
      （`harness/verification/B23F1/` + demo）③ §9 现行口径（11/50/32/57）
- [x] 回溯义务表列全（§7 · 下一棒文件清单）

> **⚠️ 状态声明**：本轮**只改 spec，尚未实现**；`src/` / `tests/` / `COMPAT.md` /
> `plan.md` / `tasks.md` 未动。下一步执行 `/speckit.plan`（或先更新 plan/tasks），
> 之后方可 `/speckit.implement`。
> （2026-12-17 analyze 轮更新：plan / tasks 已就位并完成对齐修复 · 当前状态 =
> **待 `/speckit.implement`**。）
