# harness/features —— feature 提示词初稿（`/speckit.specify` 用）

> **本目录是「人看的导航 + 机器用的提示词」的组合体。**
>
> 本目录原有 **32** 个 feature 初稿（v1.0 范围）；2026-12-03 起按 `COMPAT.md` 的
> 「v1 圆满清单」继续补入新 feature 提示词（见 §1.1）。每个 `B<n>F<m>_*.md` 文件是一个
> feature 的 `/speckit.specify` 提示词初稿——执行 `/speckit.specify` 时，把该文件正文中的
> 「提示词正文」整段作为特性描述传入。
>
> **权威来源**：
> - **原 v1.0 feature 清单与小目标** = `harness/proposals/立项书.md` §5.2 总表；
> - **v1 圆满清单新增 feature 与串行顺序** = `COMPAT.md` 的 `## v1 圆满清单` +
>   `## 4. 串行实施顺序`（2026-11-26 起为**新增 feature 的唯一权威**）；
> - **契约 active 清单 C1–C24 + C26–C27** = 立项书 §5.3（同步自
>   `harness/reports/Q8-图运行时最小契约.md` §3.4；C25 已于 2026-11-20 正式作废、编号不复用）；
> - **红线与门禁** = `.specify/memory/constitution.md`（原则 I–X）+ 立项书 §9.1；
> - **验收契约** = 立项书 §9.2 + `harness/demo/`。
>
> **冲突处理**：本目录与上述权威文档 / 宪法冲突时，**以权威文档与宪法为准**；
> 发现本目录有误 → 直接改本目录（它是派生文档）。

---

## 1. 开发顺序（**第 1 步做什么，第 2 步做什么…**）

> **行序 = 立项书 §5.2 的行序 = 单人串行推进顺序**（报价与现金流按此口径）。
> 「天」按 **每 feature 3 天**（开发 1 天 + 人工调试 1 天 + 修改 1 天）累计。
>
> **★ = 固定脚本（`harness/demo/target.py`）所需能力**，六项齐备即可跑通 fake 模型轮。

| 步 | feature | 文件 | 层 | 里程碑 | 依赖 | 行数 | 小目标（可判定验收判据） | ★ |
|---|---|---|---|---|---|---|---|---|
| 1 | **B1F1** | [B1F1_契约层骨架.md](B1F1_契约层骨架.md) | L1 | M0 | — | 900 | `import freegraph.contracts` 成功；**依赖零（闭包为空集）**；C1/C11/C16/C22 类型冻结；契约层不 import 任何内部模块 | ✅ **已交付（2026-12-04 · 含 2026-12-03 载体对齐）** |
| 2 | **B2F1** | [B2F1_四类协议与图数据类.md](B2F1_四类协议与图数据类.md) | L1 | M0 | B1F1 | 820 | 协议齐全；契约层可被单独消费；ARCH-2 通过；**冻结前置：D11 已批准** | |
| 3 | **B2F2** | [B2F2_公开API门面与快照测试.md](B2F2_公开API门面与快照测试.md) | L1 | M0 | B1F1,B2F1 | 560 | `from freegraph.graph import StateGraph, START, END` 可用；签名快照入库 | |
| 4 | **B3F1** | [B3F1_项目脚手架与CI门禁.md](B3F1_项目脚手架与CI门禁.md) | — | M0 | B1F1,B2F1 | 1,100 | 门禁生效：故意引入 `langchain` 依赖 → CI 必须失败 | |
| 5 | **B4F1** | [B4F1_schema解析与归约器提取.md](B4F1_schema解析与归约器提取.md) | L2 | M1 | B2F2 | 940 | `Annotated[list, operator.add]` 被正确识别为二元归约器 | |
| 6 | **B5F1** | [B5F1_Channel抽象与三类通道.md](B5F1_Channel抽象与三类通道.md) | L2 | M1 | B4F1 | 1,060 | 归约器 `operator(current, new)` 语义一致；无归约器 key 被覆盖 | |
| 7 | **B5F2** | [B5F2_稀疏状态读取.md](B5F2_稀疏状态读取.md) | L2 | M1 | B5F1 | 860 | C4 独立回归测试通过（`"llm_calls" not in node_input` 且 `.get("llm_calls", 0) == 0`）；差分测试夹具建立 | |
| 8 | **B7F1** | [B7F1_任务准备与super-step循环.md](B7F1_任务准备与super-step循环.md) | L2 | M1 | B5F1,B5F2 | **1,480** | 单 super-step 可执行；状态按归约器合并；**可脱离构建器验收**；**C4 回归测试推进到真实节点入参**（承接 B5F2）；**步末只清路由型 + 写入只由调度层发起 + 通道映射可变**（承接 B5F1）；**稀疏读唯一实现**（承接 B5F2） | |
| 9 | **B9F1** | [B9F1_Command原语.md](B9F1_Command原语.md) | L2 | M1 | B7F1 | 880 | `Command` 跳转 + 状态更新同时生效 | ✅ 已交付（M1 · 2026-11-11…26 + **增量 claim/delivery · 2026-12-15** · 裁定 28–33 · X-5 追认已签署 · CI 终态 run #109 全绿（7/7 作业 · attempt 1 一次通过）） |
| 10 | **B12F1** | [B12F1_并发执行与错误传播.md](B12F1_并发执行与错误传播.md) | L2 | M1 | B7F1,B9F1 | 1,080 | 并行节点不串行化；首个异常正确抛出 | |
| 11 | **B7F4** | [B7F4_多源汇合边与屏障.md](B7F4_多源汇合边与屏障.md) | L2 | M1 | B7F1,B12F1 | 620 | `edges` 支持多源 `tuple[str, ...]`；目标节点在**所有**源跑完后才被触发（**上游同款** · 上游 `add_edge([a,b], c)`）；**破 B7F1 的 `edges` 冻结面**（发起者 2026-11-12 同意） | ⚠️ **口径注记（2026-11-13 · B7F4 澄清轮 **C-Q1** 拍板）**：上文的「**所有**源跑完后才被触发」比拍板后的口径（**组内全 · 组间任一**）**更窄** ⇒ ⇒ 精确口径 = 「**∃** 组 g：**∀** s∈g」⇒ ⇒ 单源边 + 多源边并存时**任一**入边满足即触发（**上游同款**）⇒ ⇒ **原描述不改写**（**只补注记**） |
| 12 | **B10F1** | [B10F1_interrupt与resume.md](B10F1_interrupt与resume.md) | L2 | M1 | B9F1 | **2,945** | HITL 中断/恢复闭环；从节点起点重跑 | |
| 13 | **B11F1** | [B11F1_Send动态fan-out.md](B11F1_Send动态fan-out.md) | L2 | M1 | B7F1 | 980 | map-reduce 模式可运行 | |
| 14 | **B13F1** | [B13F1_静态中断点与递归上限.md](B13F1_静态中断点与递归上限.md) | L2 | M1 | B10F1,B11F1 | 680 | 递归超限抛明确异常 | |
| 15 | **B6F1** | [B6F1_StateGraph构建器.md](B6F1_StateGraph构建器.md) | L3 | M2 | B4F1 | 1,320 | 构建器 API 与 LangGraph 同名同签名 | ★ |
| 16 | **B7F2** | [B7F2_compile编译.md](B7F2_compile编译.md) | L3 | M2 | B6F1 | 1,200 | 图可编译；`compile()` 无参可调用 | ★ ✅ **2026-12-14 注入面生效增量已交付**（串行步 21 · `checkpointer=bool` 运行期语义上游逐字 + `compile(cache=)` 后端注入两级回落 + `transformers` 持有面 · B7F2 注入差分 D-01…D-08 · acceptance **46/46** · 全量 **3722 绿** · 门禁 7/7 · 追认包 §8.6 **已签署** · 下游承接见文末状态更新块） |
| 17 | **B7F3** | [B7F3_invoke返回完整状态.md](B7F3_invoke返回完整状态.md) | L2 | M2 | B7F1,B12F1 | 980 | `invoke` 返回 `{'messages': [...], 'llm_calls': N}` 完整状态 | ★ |
| 18 | **B8F1** | [B8F1_条件边路由与fresh读.md](B8F1_条件边路由与fresh读.md) | L2 | M2 | B5F2,B7F1 | 1,100 | C8 独立回归测试通过：路由函数看到本节点刚写入的值；差分夹具比对路由判定；**复用 B5F2 差分夹具**（条件边字段已预留）；**B7F1 侧已预留 `GraphSpec.conditional_edges`**（本轮恒空 · 填值即失败 ⇒ B8F1 **只需填值**即可复用，不新造第三套） | ★ | ⚠️ **口径注记（2026-11-18 · B8F1 已交付 · 发起者追认）**：上文的「**本轮恒空 · 填值即失败**」自 **B8F1** 起**放宽**（**V-8 已放宽** · 裁定 14 ⇒ **允许非空** · 由**路由求值**消费）⇒ ⇒ 「**只需填值**即可复用」**已成事实**（L3 的 `_conditional_mapping()` 的结果**已填入** `GraphSpec.conditional_edges` ⇒ 承载**恰 5 键**载荷）⇒ ⇒ **原描述不改写**（**只补注记**）· 落地见 `specs/b8f1-conditional-edges-fresh-read/` |
| 19 | **B8F2** | [B8F2_stream多模式流式.md](B8F2_stream多模式流式.md) | L2 | M2 | B7F3 | 1,180 | 多模式流式输出；**2026-12-10 增量已交付**：`stream(version="v2")` 统一信封（E-19 · values 四键含 `interrupts`）+ `stream(subgraphs=True)` 二元元组透传（子图本体 → B27F1）+ `stream_events` 进入方法集 6 → 7（只承载 v3 · `GraphRunStream` · 契约层 29 → 30 · X-7）· 导出链判据 V22/V23/V24 · v1 零回归 FR-042（余量 async → B30F1） | ✅ **已交付（2026-11-20 核心 · 增量 2026-12-10 · T-6…T-8 已签署）** |
| 20 | **B22F1** | [B22F1_get_graph与draw_mermaid.md](B22F1_get_graph与draw_mermaid.md) | L3 | M2 | B7F2 | 1,140 | `draw_mermaid()` 离线必然成功、零出站 | ★ · ✅ **已交付（2026-11-20 M2 · 增量 2026-12-16 xray 渲染消费核对 · 裁定 9/10 · T-7 已签署 · CI run #113 全绿 7/7 · attempt 3 · macOS 容量 cancel ×2 后通过）** |
| 21 | **B23F1** | [B23F1_draw_mermaid_png离线不阻断.md](B23F1_draw_mermaid_png离线不阻断.md) | L3 | M2 | B22F1 | 1,080 | PNG 路径离线不抛阻断性异常 | ★ · ✅ **占位版已交付（2026-11-26）；真实渲染已交付（2026-12-17 增量 · 串行步 26 · B33F1 内核接线 + 簇盒 · 占位退役）** |
| 22 | **B8F3** | [B8F3_节点别名与context通道.md](B8F3_节点别名与context通道.md) | L3 | M2 | B7F3 | 580 | C21（`context` 通道）/ C22（`RunConfig` 标识）落地；**C25 已于 2026-11-20 正式作废、alias 移除**（历史提示词保留，当前以 spec 为准）；**2026-12-10 增量已交付**：`context=` 关键字（invoke / stream）+ `context_schema` coerce + 优先级合并（L-7 / L-8 · G-2 已签署） | ✅ **已交付（2026-11-20 · 增量 2026-12-10）** |
| 23 | **B18F1** | [B18F1_Span数据类生产.md](B18F1_Span数据类生产.md) | L5 | M3 | B7F3 | 1,140 | span 属性命名符合 OTel GenAI semconv；未注入 tracer 时零副作用、零开销 | ✅ **已交付（2026-11-21）** |
| 24 | **B19F1** | [B19F1_TraceSink与current_span.md](B19F1_TraceSink与current_span.md) | L5 | M3 | B18F1 | 840（历史；承接义务上浮，实施实测回填） | 嵌套 span 父子关系正确；不注入 tracer 时零副作用；补充记录与节点 span 一一对齐 | ✅ **已交付（2026-11-21）** |
| 25 | **B20F1** | [B20F1_本地Trace存储JSONL.md](B20F1_本地Trace存储JSONL.md) | L5 | M3 | B19F1 | 820 | trace 落盘，零出站 | ✅ **已交付（2026-11-21）** |
| 26 | **B20F2** | [B20F2_Trace查询API与SQLite后端.md](B20F2_Trace查询API与SQLite后端.md) | L5 | M3 | B20F1 | 1,020 | 可按 thread / 时间 / 节点名检索 | ✅ **已交付（2026-11-22）** |
| 27 | **B14F1** | [B14F1_Checkpointer协议与MemorySaver.md](B14F1_Checkpointer协议与MemorySaver.md) | L4 | M3 | B7F3 | 1,200 | 快照 + pending writes 双层持久化 | ✅ **已交付（2026-11-22 基线 · 2026-12-07 十三法真实现增量 · acceptance 67/67 PASS）** |
| 28 | **B15F1** | [B15F1_SqliteSaver与状态历史.md](B15F1_SqliteSaver与状态历史.md) | L4 | M3 | B14F1 | 1,240 | 历史快照可枚举 | ✅ **已交付（2026-11-22 基线 · 2026-12-08 十三法真实现 + 序列化面增量 · 2026-12-20 通用 duck-typed 序列化增量（`TypeCodec` / `with_registered_types` · freechain Q38 承接）· acceptance 111/112（V6 既有漂移归 B27F1））** |
| 29 | **B16F1** | [B16F1_update_state与时间旅行.md](B16F1_update_state与时间旅行.md) | L4 | M3 | B15F1 | 1,040 | 可从历史 checkpoint 重放 | ✅ **已交付（2026-11-24 核心 · 2026-12-11 增量：task_id / bulk_update_state / StateUpdate / None+END / fresh-thread / L-2 run_id · T-1…T-6 已签署 · 余量 stream 回放 → B16F1 后续增量 D-09）** |
| 30 | **B21F1** | [B21F1_OTLP导出插件与后端对接.md](B21F1_OTLP导出插件与后端对接.md) | L5 | M4 | B20F2 | 700 | OTLP exporter（可选 extra）+ 三个后端最小对接示例 + 失效风险说明；默认关闭 | |
| 31 | **B24F1** | [B24F1_打包分发与兼容矩阵.md](B24F1_打包分发与兼容矩阵.md) | — | M4 | B23F1,B16F1 | 900 | 发行包就绪；兼容矩阵与归属清单齐备；**发行产物纯度门禁通过** | ✅ **已交付（2026-11-24）** |
| 32 | **B25F1** | [B25F1_双跑验收与迁移说明.md](B25F1_双跑验收与迁移说明.md) | — | M4 | B24F1 | 620 | **MVP 完成**：双跑通过，框架零出站断言通过 | ✅ **已交付（2026-11-26）**  ⚠️ **2026-12-18 B30F1 承接注记**：终验 MUST 覆盖 async 最终 API 面（详见 B25F1 文件文末承接注记；不改变既有交付状态）|

**合计**：**32 feature / 24 功能块 / 33,005 行 / 96 人日 / 报价 192,000 元 / 96 天**。

> **状态更新（2026-11-20）**：**B8F3 已交付**（`context` 独立通道 + `RunConfig`
> 运行期接线；alias / C25 正式作废）⇒ **M2 收口**；下一步 **B18F1**（M3 起点）。
> 固定脚本六项最小交付集（**B6F1 · B7F2 · B7F3 · B8F1 · B22F1 · B23F1**）此前已齐备。
>
> **状态更新（2026-11-21）**：**B18F1 已交付**（节点 / 工具 / 模型三级 span；
> 未注入 tracer 时零副作用、零开销）⇒ **M3 起点完成**。
>
> **状态更新（2026-11-21）**：**B19F1 已交付**（`TraceSink` 接入 + `current_span()` +
> 默认关闭 + 逐节点 `TraceRecord`；一键验收 31 项 PASS）。
>
> **状态更新（2026-11-21）**：**B20F1 已交付**（`FileTraceStore` 本地 JSONL 写入侧；
> `trace-<run_id>.jsonl` / `kind` 双行 / 零出站；一键验收 **23 项 PASS**；全量
> **1991 passed / 7 skipped**）⇒ 下一步 **B20F2**（Trace 查询 API + SQLite 后端；
> 在同一 `FileTraceStore` 对象上补齐查询面）。
>
> **状态更新（2026-11-22）**：**B20F2 已交付**（`FileTraceStore.query()` +
> `SqliteTraceStore` 写 / 查询；四类过滤 / 组合 / 空过滤器 / 稳定排序 / 两后端逐条等价；
> 一键验收 **A1–A6 · 35 项 PASS**；全量 **2111 passed / 8 skipped**）。
>
> **状态更新（2026-11-24）**：**B21F1 已交付**（`OtlpExporter` + `[otlp]` 可选 extra +
> 三后端示例；默认关闭 / 零 env / 失败隔离；一键验收 **A1–A5 · 25 项 PASS**；
> 全量 **2426 passed / 10 skipped**）⇒ 下一步 **B24F1**（打包分发 + API 兼容矩阵 +
> `THIRD_PARTY_NOTICES`；注意 v1.0 唯一具名例外 `[otlp]`）。
>
> **状态更新（2026-11-24）**：**B24F1 已交付**（`COMPAT.md` 唯一权威矩阵 + G8/G19/G29
> 取行源迁移 + `Command` 定向例外；发行产物纯度门禁 + sdist-only 构建钩子；
> 一键验收 **A1–A3 / US1–US5 · 68 项 PASS**；全量 **2471 passed / 10 skipped**）
> ⇒ 下一步 **B25F1**（双跑验收 + 迁移说明 + README 收口）。
>
> **状态更新（2026-11-26）**：**B25F1 已交付**（fake 轮 + 真实模型人工轮双跑；
> `diagnostics.py` 补齐并纳入四组；迁移说明 + README 收口；一键验收
> **A1/A3/A4/A5 + DEP PASS**；真实模型轮 **A2 人工验收通过**；
> 全量 **2489 passed / 13 skipped**）⇒ **M4 完成 · v1.0 收口条件满足**。
>
> **状态更新（2026-12-06）**：**B2F2 增量已交付**（`MessagesState` / `add_messages`
> 导出 · 门面 **8 → 10** · 契约层 **23 → 27** · COMPAT 机读段 **33 行** · **R2 裁决**：
> `add_messages` 落 L1 `contracts/message.py` 同模块（上游单模块镜像）· 一键验收
> **127 项 PASS**（含 A4 增量节 SC-201…208 · 发起者签署见记录 §7.5）· 全量
> **2777 passed / 12 skipped**）⇒ 串行**步 6 完成** ⇒ 下一步 **B5F1 增量**
> （串行步 7 · `LastValueAfterFinish` / `NamedBarrierValueAfterFinish` 通道）。
> **承接义务（本增量新增 · 生成后续 feature 提示词时必读）**：
> ① 破冻结面的 feature MUST **同批扫描既有冻结断言**（符号数 / 矩阵行数 / 验收脚本
> 基线——本轮教训：20 文件 · 33 处变红需回填 · `verification/B2F2` 记录 §7.4）；
> ② MUST **同批同步对应 `harness/verification/<feature>/acceptance.py`**（该脚本不挂
> CI · 冻结面演进时无人同步 ⇒ 腐烂 · 教训见记录 §7.7）；
> ③ 引用公开面时按**现行口径重读**：门面 10 / 契约层 27 / runtime 23 / 矩阵 33 行
> （历史「7 / 8 / 18 / 20 / 23 / 28」口径一律以 `COMPAT.md` + 两份清单 §0 重读）。
> 本目录原有 32 个 feature 初稿；**2026-12-03 起按 `COMPAT.md` 的 v1 圆满清单补入新
> feature 提示词**（见 §1.1；v2 / B26 不在本目录）。
>
> **状态更新（2026-12-06 · B）**：**B5F1 增量已交付**（通道面扩容 · 串行**步 7 完成** ——
> 7 新通道类（`LastValueAfterFinish` / `NamedBarrierValue`（+AfterFinish）/ `AnyValue` /
> `UntrackedValue` / `Topic` / `DeltaChannel`）+ `Overwrite` 哨兵与 binop 覆盖分支 +
> `InvalidUpdateValueError` · `runtime.__all__` **23 → 32**（L2 内部 · G7 = 27 / G15 = 10
> **零改动** · 机读段零新增行）· 差分 **27 场景判词全 SAME**（真实执行）· 一键验收
> **214 项 PASS** · 全量 **2927 passed / 12 skipped** · 新模块覆盖率 **100%**（行+分支）·
> 冻结断言回填 **15 处 / 11 文件**（拆分而不删）· **追认待签署**（`InvalidUpdateValueError`
> 命名 + `Overwrite` 落位 DIFF · 见 `verification/B5F1/manual-verification.md` §8.4 ·
> 阻断合入）⇒ **下游立项时核对承接**：**B7F1**（全局 `finish()` 收官接线 —— 其 spec 承接节已登记）·
> **B28F1**（defer 四件套 —— 载体已交付 · 只剩其余三件）· **B29F1**（`Topic` 等消费方 —— ✅ 2026-12-13 已交付 · 核实结果：**未消费** `Topic`（缓存/重试引擎自建结构 · research R-4 裁决 · 可选通道保持未消费现状））·
> **B27F1**（`DeltaChannel` 潜在消费方 —— ✅ 2026-12-15 已交付：写侧 FR-029 · 双触发 + blob + 账本）· **B8F2**（stream v2 潜在）· **B14F1**（saver 载荷
> 持久化 + `DeltaChannel` 快照集成 + `get_delta_channel_history` 真实现 · 载荷形状已冻结
> 于契约 §8）。
>
> **状态更新（2026-12-06 · B7F1 `finish()` 收官增量已交付）**：上列「下游立项时核对承接」
> 中的 **B7F1**（全局 `finish()` 收官接线）**已兑现** —— 静默检测（dry-run 下一轮触发判定
> 为空）+ **全部通道** `finish()` + 版本推进（异常回滚 · DR-4）+ 三入口一致 · 判据 =
> `specs/b7f1-superstep-loop/` spec 增量节（FR-036…FR-040 · SC-027/028 · 裁定 38–43）+
> 契约 §5.5 + I-17…I-20 · 验收 **V13/V14**（acceptance **106 项 PASS**）· COMPAT 功能域 B 行
> 已**只销 `finish()`**（`checkpoint_ns` 不越界）。余量归属（**全部 v1 owner · 无 v2 项**）：
> **B28F1**（defer 端到端 + 端到端 defer 场景差分 + dry-run 谓词随通道可用性触发的扩展）·
> **B14F1 + B15F1**（checkpoint `finished` 位持久化 · 版本位上游形状登记）· **B6F1**
> （`defer=True` 去告警 · 构建器侧接线消费面）· **B27F1**（`checkpoint_ns` 载体 · 步 22 ·
> owner 仍挂 B7F1 —— ✅ 2026-12-15 B27F1 已交付 · 依赖解锁）⇒ 各立项 / 补做时核对承接（宪法 v1.8.0 · 只接线）。
>
> **状态更新（2026-12-11 · B16F1 时间旅行增量已交付）**：`update_state(task_id=)`
> **真实行为**（不透明 `str` 归属键 + `_freegraph_task_writes` 标记 · B2F1 FR-204
> 行为位兑现 · 签名零破）+ `bulk_update_state`（**第 8 方法** · 上游 `main.py:1590`
> 同款 · 外层 superstep 顺序链 + 内层同轮多条目 + 静态预校验整批先于循环）+
> `StateUpdate` 入契约层（**30 → 31** · NamedTuple 上游同款 · 门面 10 不变）+
> `values=None + as_node=END` 清空任务 + **fresh-thread 初始化**（FR-004 行 3 判据
> 翻转 · 破冻结面三条 T-3）+ **L-2 `run_id` 运行期填充**（同源单 join 键：信封 /
> span / ExecutionInfo / 快照 metadata 四处同值 · 写侧单点 `_metadata` · **L4 零改动**
> · `delete_for_runs` 真实数据 · X-07：`RunConfig.run_id` 维持忽略）+ 裁定 9 八行
> 边界重裁（裁定 11）。判据 = `specs/b16f1-update-state-time-travel/spec.md`
> 2026-12-11 增量修订总纲（裁定 11…13 · FR-027…FR-032 · SC-019…SC-023 ·
> P-24…P-28 · D-164…D-170 · X-07 · T-1…T-6）· 全量 **3230 passed / 12 skipped** ·
> acceptance **102/102 PASS** · 差分 D-164…D-170 上游 1.2.11 真跑 **7/7** ·
> COMPAT B16F1 行 / 串行步 14 / `CompiledGraph` + `ExecutionInfo` + `StateUpdate`
> 机读行已销账。⇒ **L-2 生效销账**：B7F3 §6 L-2 · B15F1 L-4 · B14F1 L-4 三处
> 「B16F1 run_id 填充」承接登记同批销账。**余量（v1 · 无 v2 项）**：**stream 回放**
> （上游实测支持 · freegraph 现状全量重跑 ⇒ v1 runtime 缺口 · owner = **B16F1 后续
> 增量** · D-09 · COMPAT §4.1 已登记）· async 家族 → B30F1 · `Store` → B31F1。
>
> **承接注记（B10F1 增量 → B30F1 / B25F1 · 2026-12-16 · 只接线）**：B10F1 增量
> （串行步 24 · 跨层多中断 `resume` map）已交付 ⇒ **B30F1**（W4 · 步 29）立项 /
> 补做时 MUST 镜像 async 面（bundle 分发 / 种子 map 化 / fan-out 账本 `task_key`
> 回填 / 挂起计数如实化）；**B25F1**（W5 · 步 30）终验 MUST 覆盖**多中断跨层**
> （复用 `test_b10f1_crosslayer_map_parity.py` + B10F1 acceptance V15–V17）——
> 锚点 = `specs/b27f1-subgraph/tasks.md` W4 / W5 行 + `specs/b10f1-interrupt-resume/spec.md`
> 增量节 §九。
>
> **承接注记（B22F1 增量 → B25F1 / B34F1 · 2026-12-16 · 只接线）**：B22F1 增量
> （串行步 25 · xray 渲染消费核对 · 裁定 9/10 · T-7）已交付 ⇒ **B25F1**（步 30）
> 终验 MUST 覆盖**子图 xray 渲染**（复用 `tests/differential/test_parity_probe.py::
> test_xray_render_parity_scenarios_meet_their_verdicts`（XR-01…XR-07 · 对应 spec
> D-16…D-22）+ B22F1 acceptance **A5–A8**）——锚点 =
> `specs/b22f1-get-graph-mermaid/spec.md` 增量节 §5 / §9；**B34F1**（IDE / SDK ·
> 步 28）立项时 MUST 核对 **`get_subgraphs` 公开面 SDK 候选**（裁定 10 = Q2 A：
> 本步不公开 · B27F1 内部载体保持 · 生效条件 =「B34F1 立项时核对承接」·
> 上游签名母版 = `langgraph/pregel/main.py:1076-1113`）——锚点 =
> `specs/b22f1-get-graph-mermaid/spec.md` 增量节 FR-039 / 裁定 10。
>
> **承接注记（B23F1 真实渲染增量 → B34F1 / B30F1 · 2026-12-17 · 只接线）**：
> B23F1 增量（串行步 26 · 裁定 11/12/13）已交付 ⇒ **B34F1**（IDE / SDK · 步 28）
> 立项时 MUST 核对：① SVG 静态视图复用 MUST 用 renderer-contract §6.3 `data-*`
> 标识（MUST NOT 另造私有 JSON / 改 SVG 结构）；② **`data-cluster-id` 消费口径**
> （簇盒已由 B23F1 增量交付 · T-2 · renderer-contract §12——**无遗留簇框 owner**）；
> ③ `draw_mermaid_png()` 现为**真实渲染**（内容相关 · 零参保持）。**B30F1**（async ·
> 步 29）：`draw_mermaid_png` = **同步静态面**——上游 `langchain_core/runnables/
> graph.py` **零 `async def`**（2026-12-17 实测 · spec E-20）⇒ **无 async 镜像义务**
> （立项时复核即可 · 不销任何账）。锚点 = `specs/b23f1-draw-mermaid-png-offline/
> spec.md` 增量节 §7 回溯义务表。
>
> **承接注记（B21F1 增量 → B25F1 / B34F1 / B30F1 · 2026-12-17 · 只接线）**：B21F1 增量
> （串行步 27 · OTLP 验收落地 · 裁定 22 / 23 · FR-042…FR-051 · SC-016…SC-018）已交付
> ⇒ **B25F1**（步 30 · 终验）MUST 覆盖：**GAP-1…GAP-5 最终验收闭合**（**GAP-5 销账归属 =
> B25F1** · B35F1 :15 已裁定 · 本步不重复销账）+ **真实模型轮含 OTLP 导出证据**
> （:849 承接条款 = B25F1 spec **H-5** / **FR-014** 已在位）；**本增量 SC-016 / SC-017
> 验收证据 = B25F1 可消费资产**（Phoenix wire 级 + LangFuse 真实例证据 · 见
> `harness/verification/B21F1/manual-verification.md` §6）。**B34F1**（IDE / SDK · 步 28）
> 立项时注记：与本 feature **无直接关系**（镜头 ③ 另路 · 立项轮核对）。**B30F1**（async ·
> 步 29）：OTLP 导出 = **同步语义 FR-013 锁定** · 上游内核零 OTLP（spec 增量节 E-8）⇒
> **无 async OTLP 镜像义务** · 是否承接 async 导出变体归其立项轮（spec 未建 · 立项时核对）。
> 锚点 = `specs/b21f1-otlp-export/spec.md` 增量节 §9 · `plan.md` 增量计划节 ·
> `tasks.md` Phase 10–13（T057–T072）。
>
> **状态更新（2026-12-09 · B7F3 Runtime 注入 + 键集收口增量已交付）**：`Runtime` /
> `ExecutionInfo` 落地 L1 `freegraph.contracts`（契约层 **27 → 29** · 门面**不**转出 ⇒ 10 不变）
> + `_wrap_node_action` 签名检测注入（**注解不参与** · `VALID_KINDS` 上游同款 · DD-14）+
> L2 `_EXECUTION_INFO` contextvar（任务执行现场绑定 · DD-16 载体映射 · C4 入参零改动）+
> `invoke` 键集收口为**对齐上游「省略无值 key」**（裁定 19 · **X-1 退役** ⇒ 返回值**可安全
> 回喂** · `stream(values)` 档同步同款 · D-1）· 判据 =
> `specs/b7f3-invoke-full-state/spec.md` 增量节（裁定 17–21 · FR-101…FR-112 ·
> SC-021…SC-028 · X-7 · L-1…L-8）· COMPAT B7F3 行 / 串行步 11 / `CompiledGraph` 机读行 /
> 依赖边表 X-7 参照注记已销账 ⇒ **下游立项 / 补做时核对承接**（宪法 v1.8.0 · 只接线 ·
> **并核对 B7F3 增量节「当前限制与判据生效条件」L-1…L-8 表**）：
> **B28F1**（`consume()` 运行期消费 · **L-6 生效条件 = B28F1 给出 `finished` 消费口径后
> 接线**并核对 `finished` / `consume()` 关系 · owner 保持 B7F3 后续增量）·
> **B16F1**（`execution_info.run_id` 运行期填充 ⇒ 由恒 `None` 升真实值 · **L-2 生效**）·
> **B31F1 / B34F1**（`Runtime` 平台向三字段 `heartbeat` / `server_info` / `control` ·
> **X-7** 能力边界 · 平台化立项时核对承接 · 不留 v2 措辞）·
> **B8F3**（`invoke(..., context=)` 关键字 + `context_schema` 校验 / coerce · **L-7 / L-8** ·
> `Runtime` 本体已交付 ⇒ 只剩此二件 · 见 `specs/b8f3-node-alias-context/spec.md` 边界注记）
> —— ✅ **2026-12-10 已交付**（关键字 + coerce + 优先级合并 · 全量 3102 passed ·
> acceptance 8/8 · G-2 已签署 ⇒ L-7 / L-8 销账 · B7F3 §6 回登）·
> **B27F1**（`checkpoint_ns` 载体 ⇒ **L-1 生效** · 由常量 `""` 升真实值 —— ✅ 2026-12-15 已交付 · L-1 兑现）。
>
> **状态更新（2026-12-08 · B15F1 SqliteSaver 十三法真实现 + 序列化面增量已交付）**：
> `SqliteSaver` 的**六 stub 全部移除**（十三法无一 `NotImplementedError` · 乙档三法自研
> 沿 B14F1 X-09 判词 `DIFF · 上游无实现` · 语义母版 = `MemorySaver` 逐法同款）+
> `with_allowlist` **作用面落地**（JSON 序列化门禁 · B14F1 **SC-106 语义判据生效** ·
> B14F1 spec L-2 行已回填）+ `_DeltaSnapshot` **判别键编码**（`{"__delta_snapshot__": …}`
> · 不加 blobs 表 · 上游 sqlite 后端实证亦两表）+ `finished` / 调度账本 **JSON 往返**
> （tuple/list 归一口径）+ **serde 差异边界表**收口（X-05）+ 事务原子性（每方法一事务）
> · 判据 = `specs/b15f1-sqlite-saver-state-history/` spec 增量节（裁定 14…19 ·
> FR-101…FR-117 · SC-101…SC-112）· COMPAT B15F1 行 / 串行步 10 / `SqliteSaver` 机读行 /
> 功能域 D 行已销账（**async / `ns` / `task_id` / `run_id` 填充 / Store / Postgres 不销**）。
> ⇒ **下游立项 / 补做时核对承接**（宪法 v1.8.0 · 只接线 · **并核对两份「当前限制与判据
> 生效条件」表**：本 spec L-1…L-4 + B14F1 spec L-1…L-4 · 对应关系 本 L-1 ↔ B14F1 L-1 ·
> 本 L-2 ↔ B14F1 L-4 · 本 L-3 ↔ B14F1 L-3）：
> **B28F1**（`finished` 语义消费 · Sqlite 侧往返已交付 ⇒ 消费面落地时两侧同款生效）·
> **B27F1**（`ns` 载体 + DeltaChannel 写侧 · 步 22 ⇒ **L-1 / L-3 / L-4 生效** —— ✅ 2026-12-15 已交付：seed 真实可读 · 账本键落地）·
> **B30F1**（async 十法的 Sqlite 侧变体 · 步 29 · 本增量零 async 实现）·
> **B16F1**（`run_id` 运行期填充 ⇒ `delete_for_runs` 真实数据 · **L-2 生效**）·
> **B7F1 余量**（DeltaChannel 写侧时机 · ⇒ **L-1 / L-3 / L-4 生效** —— ✅ 2026-12-15 已由 B27F1 承接交付 · Q6 裁定 2026-12-14 owner 收敛）·
> **B5F1 补做**（`DeltaChannel.from_checkpoint` 识别 `_DeltaSnapshot` · Sqlite 侧编码
> 能力已就位 ⇒ 识别落地后自动可用）。
>
> **状态更新（2026-12-07 · B14F1 十三法真实现增量已交付）**：`MemorySaver` 的
> **十三法真实现全部落地**（六 stub 移除 · 无一 `NotImplementedError` · X-09 自研登记
> `DIFF · 上游无实现` · X-13 同线程无操作）+ `finished` 载荷**透明存取** +
> DeltaChannel 快照面 **①②③ 交付**（读侧 `get_delta_channel_history` · L1 blob 载体
> `_DeltaSnapshot` · L4 回放原语）+ 十三法**返回类型收紧**（裁定 17 · 实现订正：
> `get_tuple`/`list` 以 **L1 私有形状镜像** `CheckpointTupleShape` 承载——原
> TYPE_CHECKING 方案与 G25 门禁不相容 · 沙箱实测 + 发起者确认）· 判据 =
> `specs/b14f1-checkpointer-memory-saver/` spec 增量节（FR-101…FR-120 ·
> SC-101…SC-112 · 裁定 14…18）· COMPAT B14F1 行 / 串行步 9 / 功能域 D 行已销账
> （**async / `task_id` / `ns` / Store / Postgres 不销**）。⇒ **下游立项 / 补做时核对承接**
> （宪法 v1.8.0 · 只接线 · **并核对 spec 增量节「当前限制与判据生效条件」L-1…L-4 表**）：
> **B15F1**（I-3 `SqliteSaver` 同款十三法真实现 + I-7 允许清单作用面 ⇒ **L-2 生效**）·
> **B28F1**（I-2 `finished` 位语义消费 · defer 兑现的门）· **B27F1**（I-5 `checkpoint_ns`
> 载体 ⇒ **L-1 / L-3 生效** · 与 B7F1 余量共同承接 DeltaChannel 写侧 —— ✅ 2026-12-15 B27F1 已交付 · DeltaChannel 写侧 owner = B27F1（Q6 裁定 2026-12-14 收敛 · 共同承接已由本步吸收））· **B30F1**
> （I-4 async 十法）· **B16F1**（I-6 `run_id` 运行期填充 + `update_state(task_id=)` 行为
> ⇒ **L-4 生效**）· **B7F1 余量**（I-1 / I-10 DeltaChannel 写侧时机 +
> `scheduler["delta_channels"]` 键写入 ⇒ **L-1 / L-3 生效** —— ✅ 2026-12-15 已由 B27F1 代为交付：账本键落点 = L2 `SchedulerState.to_checkpoint`）· **B5F1 补做**（⑤
> `DeltaChannel.from_checkpoint` 识别 `_DeltaSnapshot` blob · I-1）· **B7F3**（I-9
> `consume()` 运行期消费 · DR-3 余量）。
>
> **状态更新（2026-12-04）**：**B1F1 已交付**（2026-12-03 载体对齐增量：`Send` 可变 /
> 可哈希 / `timeout`、`Command.goto=()`、`RunConfig` 注解对齐、`Interrupt` 非 frozen /
> `from_ns` / `interrupt_id`、`PregelTask` NamedTuple、新增 `TimeoutPolicy`；公开符号面
> **23**；B1F1 acceptance **59/59 PASS**）⇒ 下游 feature 提示词已补「2026-12-03 载体对齐」
> 承接注记（B9F1 / B10F1 / B11F1 / B13F1 / B14F1 / B15F1 / B18F1 / B19F1 / B20F1 / B20F2）。

> **B17（`Store` 长期记忆）已于 2026-11-05 砍掉**——理由：freegraph 是**通用图框架**
> （智能体 / RPA 自动化 / 脚本编排 / 在一定程度上替代 `main` 函数 / 可视化工作流编排），
> 共同前提是「**图 = 一个进程**」；`Store` 是**跨会话 / 跨图**能力，复杂且违背初衷。
> 契约 **C20 仍冻结**（freechain 的设计输入不受影响），**实现后补（v2）**；
> `compile(store=...)` 关键字仍被接受，但 v1 **背后无实现**。详见立项书 §12 D5。

### 1.1 v1 圆满清单新增 feature（按 `COMPAT.md` 串行顺序）

> `COMPAT.md` 的 `## 4. 串行实施顺序` 是**开工顺序的唯一权威**；本表只登记
> **本目录已补入初稿**的新 feature，未补入的条目待后续按同一顺序追加。

| 步 | feature | 文件 | 处置 | 前置步 | 状态 |
|---|---|---|---|---|---|
| 1 | **B33F1** 纯本地图渲染器 | [B33F1_纯本地图渲染器.md](B33F1_纯本地图渲染器.md) | **新** | — | ✅ **已交付（2026-12-03）** |
| 15 | **B35F1** OTLP 验证 | [B35F1_OTLP生产验证与第三方对接.md](B35F1_OTLP生产验证与第三方对接.md) | **新** | 11 | ✅ **已交付（2026-12-11 · GAP-5 收口 · 一键验收 A1–A6 全绿 51 项 · 人工验收通过 · 追认 A-1…A-5 已签署）** |
| 16 | **B28F1** defer | [B28F1_defer全局finalizer.md](B28F1_defer全局finalizer.md) | **新** | 7,8,9,10 | ✅ **已交付（2026-12-12 · 版本门接线 · 一键验收 6/6 PASS · 全量回归 3364 passed 零回退 · 人工验收通过 · CI run #96 全绿）** |
| 18 | **B29F1** 节点策略 | [B29F1_节点策略.md](B29F1_节点策略.md) | **新** | 5 | ✅ **已交付（2026-12-13 · 六能力 + 两桩退役 + GAP-1 拒绝面 · 一键验收 7/7 PASS · 全量回归 3553 passed 零回退 · 人工验收通过（发起者签署）· 差分 D-01…D-26 全 SAME · CI 终态 run #101 全绿（7/7 作业 · 历史：#98 因 fake_round.py 署名头缺失全红 ⇒ G30-01 修复 · #100 arm G28 偶发（兄弟取消端到端断言竞态 2.25% · SC-028 纪律对齐修复 ⇒ #101 转绿））** |
| 22 | **B27F1** 子图（C26） | [B27F1_子图与checkpoint_ns.md](B27F1_子图与checkpoint_ns.md) | **新** | 8,9,10 | ✅ **已交付（2026-12-15 · 两形态 + ns 全链 + 跨层 HITL + checkpointer 继承 + xray 递归 + PARENT 载体级传播通道 + DeltaChannel 写侧 · 一键验收 A1…A8 全 PASS · 全量回归 3835 passed 零回退 · 人工验收通过（发起者签署 §6.8）· 差分 D-01…D-19 判词 19/19（DIFF 2 处 = Q1 冻结裁定边界）· 契约层 49 → 50 · CI 终态 run #106 全绿（7/7 作业 · attempt 1 一次通过））** |
| 28 | **B30F1** async 全套 | [B30F1_async全套.md](B30F1_async全套.md) | **新** | 27（同步 API 冻结后 · 全部同步面已交付） | ✅ **已交付（2026-12-18 · 串行步 28 · async 节点/调度/流式/checkpointer+store · GAP-3 · GAP-1 计时强制 · 一键验收 A1…A10 全 PASS · 全量回归 4022 passed / 21 skipped 零回退 · 人工验收通过（发起者签署）· 差分 D-01…D-22 场景组全绿 · 契约层 50→52 · persistence 6→8 · `Runtime.heartbeat` · COMPAT 机读段 57→59）** |
| 30 | **B34F1** IDE 接口文档与示例 | [B34F1_IDE接口文档与示例.md](B34F1_IDE接口文档与示例.md) | **新** | 29 | 待立项（初稿已入库 · 2026-12-17 重定性为文档 / 示例 Feature · 终验后收口 · 零 `src/` 改动 · GAP-4 · 图描述交换格式归并 · **2026-12-18 初稿已按 B30F1 最终 async 面更新**：契约层 52 / 机读段 59 / `heartbeat` 已交付） |

> ⚠️ **2026-12-17 串行重排（发起者拍板 · 拆分而不删 · 权威 = `COMPAT.md` §4.1）**：
> **B34F1** 由原步 28（IDE SDK）重定性为**文档 / 示例 Feature**（零 `src/` 改动 · 不新增公开符号）
> 并移至**步 30（终验之后 · v1 串行最后一步）**——先终验、后写文档，避免返工；
> 重排后序 = **28 B30F1（async）→ 29 B25F1（终验）→ 30 B34F1（文档 / 示例）**。
> 本文件上方承接注记中的旧步号（B34F1 步 28 / B30F1 步 29 / B25F1 步 30）一律按 COMPAT 重排后序重读。

---

## 2. 里程碑视图（同一顺序的分组视角）

| 里程碑 | 步次 | feature | 天数区间 | 达成状态 |
|---|---|---|---|---|
| **M0 地基** | 1–4 | B1F1 · B2F1 · B2F2 · B3F1 | 第 3 → 12 天 | 契约冻结，CI 门禁生效 |
| **M1 运行时内核** | 5–14 | B4F1 · B5F1 · B5F2 · B7F1 · B9F1 · B12F1 · **B7F4** · B10F1 · B11F1 · B13F1 | 第 15 → 42 天 | 状态模型、super-step、Command/HITL/Send/并发就绪；**运行时可独立验收（不依赖构建器）** |
| **M2 图定义与对外 API** | 15–22 | B6F1 · B7F2 · B7F3 · B8F1 · B8F2 · B22F1 · B23F1 · B8F3 | 第 45 → 66 天 | 构建器 + compile + invoke + 路由 + stream + 图导出；**固定脚本跑通（fake 模型）= MVP 验收点（第 21 步 / 第 63 天）** |
| **M3 可诊断** | 23–29 | B18F1 · B19F1 · B20F1 · B20F2 · B14F1 · B15F1 · B16F1 | 第 67 → 87 天 | checkpoint + trace + 时间旅行（**四类诊断能力齐备**） |
| **M4 生态** | 30–32 | B21F1 · B24F1 · B25F1 | 第 88 → 96 天 | 打包、兼容矩阵、双跑验收、文档（**v1.0 收口 · 已完成 2026-11-26**） |

**关键路径（15 个 feature / 45 天）**：
`B1F1 → B2F1 → B2F2 → B4F1 → B5F1 → B5F2 → B7F1 → B9F1 → B12F1 → B7F3 → B14F1 → B15F1 → B16F1 → B24F1 → B25F1`

**可并行的次长链（可观测链，15 个 feature，与交付终点无依赖边）**：
`B1F1 → B2F1 → B2F2 → B4F1 → B5F1 → B5F2 → B7F1 → B9F1 → B12F1 → B7F3 → B18F1 → B19F1 → B20F1 → B20F2 → B21F1`

> 单人按 M0→M4 串行；多人可并行：`B10F1`/`B11F1`、`B20F1`/`B14F1`、`B7F4`/`B10F1`。

---

## 3. 开工前的 M0 前置决策（**全部已决 · 2026-11-05**）

| 决策 | 内容 | 阻塞谁 | 状态 / 决议 |
|---|---|---|---|
| **D1** | 契约层是否物理拆成独立发行包 | `pyproject.toml` 布局（B1F1/B2F1） | ✅ **已拍板（2026-11-04）：v1 同包子模块，不拆独立发行包**。理由：① 拓扑与 LangChain-land 的 `langchain-core` 同构（契约层是底座，L2–L5 全坐其上），但 `langchain-core` 必须独立是因为**被 5+ 个包共享**；freegraph v1 下游只有 **1 个**（freechain），全包**强制依赖为零** → 无依赖需隔离；② LangGraph 自身的拆包序列解的是**可选能力 / 后端 / 许可证**，核心契约类型（`Command` / `Send` / `interrupt` / `START` / `END`）**就在主包内**；③ 拆包代价 = 两套版本号 / 兼容矩阵 / 发布流水线，与 R9 单点依赖冲突；④ 「freechain 只想要契约」已被 ARCH-2 解决（装 `freegraph` **一个第三方包都不拉**，`from freegraph.contracts import ...` 不加载内部层）。**附加约束**：`freegraph/__init__.py` MUST 保持惰性 / 空壳（见 B1F1 / B2F2）。**重开信号**：freechain 需单独依赖契约 / 出现非可选的重量级依赖 / 出现第 3 个消费契约层的包 |
| **D11** | 契约增补（C27）+ C22/C23 字段约定修订 + 宪法原则 VII MINOR 修订 | **B2F1 冻结契约** / B20F1 / B20F2 / B21F1 | ✅ **已批准（2026-11-05）并落地**：Q8 §3.4.1（增补 **C27** + C22/C23 字段约定）· 立项书 §5.3 / §5.3.1 · 宪法原则 VII MINOR 修订 + 宪法定版 **1.0.0**。**契约清单权威范围 = C1–C27**；**B2F1 的冻结前置已解除** |
| **D12** | 零出站与依赖门禁的**作用域定义**（只观测不阻断 + 按发起方归因） | **B3F1 CI 门禁** / B2F1 依赖断言口径 | ✅ **已批准（2026-11-05）**：宪法原则 V 门禁 4 措辞 PATCH 生效——socket 夹具**只观测不阻断 + 按发起方归因**，只对「框架出站」断言 = 0（用户出站记录在案不判失败；人工轮允许「模型厂商端点」一条） |

> **M0 前置已全部解除**（2026-11-05）→ **可以开工 B1F1**。
> **D2–D9** 于 2026-11-05 随立项书签署**接受默认建议**（D3 的最终取值属 B 类议题，待专项讨论）。
> **D10** 已更早拍板（发行名 = 导入名 = `freegraph`）。

---

## 4. 通用红线（每个 feature 都要守；详见宪法）

| # | 红线 | 检查方式 |
|---|---|---|
| 1 | freegraph 自身依赖闭包无 `langsmith` / `langchain*` / `langgraph*`；基础安装**零**第三方依赖 | CI 依赖门禁（隔离 venv + 运行时反向断言） |
| 2 | 依赖许可证 ∈ {MIT, Apache-2.0, BSD-2/3, PSF}；禁 `langgraph-api` / `langgraph-runtime-inmem` / Phoenix（ELv2） | CI 许可证白名单 |
| 3 | 内核**不读任何环境变量**（`LANGSMITH_*` / `LANGCHAIN_*` / `OTEL_*` 一律不读） | CI 静态扫描 |
| 4 | **freegraph 自身零出站**（用户代码出网**不受限制、不被阻断**；只观测不阻断 + 按发起方归因） | socket 监测夹具 + 静态扫描 + 断网等价性任务 |
| 5 | 导入图单向：L1 → L6 编号递增方向即允许方向；跨层单元只能 import L1 与更低层 | CI AST 扫描（ARCH-1/2/3） |
| 6 | 公开 API 只经由 L1 导出；API 快照入库 | API 快照测试（ARCH-4） |
| 7 | `harness/demo/target.py` 是**只读基准**，diff 必须为空 | CI diff 断言 |
| 8 | C4（稀疏状态）/ C8（条件边 fresh 读）两条**独立回归测试**常驻 | CI |
| 9 | 第三方代码入 `THIRD_PARTY_NOTICES`；API 兼容矩阵随公开 API 变更同步 | 评审门禁 |
| 10 | 每个 feature 必须留**人工验证记录**（`harness/verification/<feature>/manual-verification.md`） | 人工门禁 |

---

## 5. 验收脚本集（各 feature 的「靶子」）

| 脚本 | 验证什么 | 主要覆盖 feature |
|---|---|---|
| `harness/demo/graph_core.py` | 图运行时内核（前置用例，零第三方依赖） | B4F1–B13F1、B6F1–B8F3 |
| `harness/demo/agent_loop.py` | Agent 工具循环（`target.py` 的零依赖等价物） | B7F3 · B8F1 · B8F2 · B9F1 · B10F1 |
| `harness/demo/visualization.py` | 图导出与可视化（mermaid / PNG / 流式） | B8F2 · B22F1 · B23F1 |
| `harness/demo/diagnostics.py` | **M3 可诊断性**（trace / checkpoint / 时间旅行）——**待 B25F1 补齐**（四个 API 形态随 M3 各 feature 锁定） | B14F1–B20F2 · B21F1 |
| `harness/demo/acceptance.py` | 人工验收编排器（前置自检 + 零出站断言 + 串跑） | B25F1 |
| `harness/demo/target.py` | **只读基准**（LangGraph Quickstart 的机械替换版） | 全程回归 |

> 退出码：`0` = PASS / `1` = 断言失败 / `2` = 环境未就绪（两者必须分开）。
> 「软断言 → 硬断言」的升级节点已写在相应 feature 的初稿里（`recursion_limit` 载体 →
> B13F1；`MemorySaver` 模块路径 / trace 目录参数名 / `update_state` 签名 / tracer
> 注入载体 → M3 各 feature；`context` 独立通道 → B8F3（已交付；alias / C25 已作废））。

---

## 6. 单个 feature 初稿的结构（模板说明）

每个 `B<n>F<m>_*.md` 都按同一骨架写，便于横向对照：

| 章节 | 内容 |
|---|---|
| 顶部元信息表 | feature ID / 所属 功能块 / 架构层 / 里程碑 / 依赖 / 规模 / 建议 short-name / 是否 MVP 必需 |
| 1 目标 | 一句话说清这个 feature 交付什么 |
| 2 背景与上下文 | 为什么需要它、它依赖什么、上位约束是什么 |
| 3 用户场景 | P1/P2/P3 用户旅程 + 独立验收方式（可直接转成 spec 的 User Stories） |
| 4 功能需求 | 编号 FR-001…（可测试、无歧义） |
| 5 成功标准 | SC-001…（可度量、可验证） |
| 6 验收判据 | **立项书 §5.2 小目标逐条拆解 + 判定方式**（小目标原文照抄，便于核对） |
| 7 关键实体与契约 | 相关 C 编号、数据类 / 协议、口径提醒（含 D11 未冻结项标注） |
| 8 边界 | **本 feature 明确不做**的事 |
| 9 红线与质量门禁 | 依赖门禁 / 零出站 / 导入方向 / 人工门禁 / 证据门禁 |
| 10 交付物与后续 | 交付物清单、解锁的下一个 feature、风险提示 |
| 依据 | 立项书章节、宪法原则、Q 报告、源码行号、验收脚本 |

---

## 7. 相关文档

| 文档 | 作用 |
|---|---|
| `harness/proposals/立项书.md` | **上位依据**：§5.2 总表（唯一权威）、§5.3 契约、§9 验收契约、§12 待决 |
| `.specify/memory/constitution.md` | 宪法原则 I–X + 7 项质量门禁 + 发布门禁 |
| `harness/reports/Q8-图运行时最小契约.md` | C1–C26 的**唯一权威** |
| `harness/reports/Q3-LangGraph的开源边界.md` | 18 项 API 逐项裁定、付费墙触发点、出站点 |
| `harness/reports/Q6-可视化与可诊断性的规模与可行性.md` | 路线 B 选型与达成度口径 |
| `harness/prompts/guide.md` | 架构分层、4 类协议、feature 拆解规则（PR-1…PR-6） |
| `harness/demo/README.md` | 验收脚本集说明 + 「待锁定形态」清单 |
| `harness/proposals/更名与迁移说明.md` | `opengraph` → `freegraph` 更名与迁移清单 |

---

> **状态更新（2026-12-14 · B7F2 注入面生效增量已交付）**：`checkpointer=bool` 运行期
> 语义（上游逐字 · `False` 最优先 > config 覆盖 `__pregel_checkpointer` > 根图 `True` ⇒
> `RuntimeError` 文案逐字 > 透传 · E-56）+ `compile(cache=)` 缓存后端注入（两级回落 ·
> B29F1 X-02 口径保持 · DD-21）+ `transformers` 持有面就绪（实证 = 纯流式消费 · E-61 ·
> 注解收紧 · X-12 维持）。判据 = `specs/b7f2-compile/` 增量节（FR-026…FR-032 ·
> SC-017…SC-022 · DD-19…DD-25）· B7F2 注入差分 **D-01…D-08**（文件内局部编号 ·
> `test_b7f2_injection_parity.py`）· 全量 **3722 passed / 16 skipped** · acceptance
> **46/46 PASS**（含 C1 增量节）· L1 零新增符号（契约层恒 **49** · 门面 **11** /
> runtime **32** 不变）· 快照 `:41` 同批更新（更新非放宽）。⇒ **下游立项 / 补做时核对
> 承接**（宪法 v1.8.0 · 只接线）：**B8F2**（transformers 消费面 = sync v3 StreamMux +
> `stream_events` kwarg 扩签名 · W-2）· **B30F1**（async 面：`ache` / `atransformers` /
> cache `aget` / `aset` / `aclear` / `astream_events`）· **B27F1**（上游 `True`+覆盖的
> 子图路径 `KeyError('checkpoint_ns')` · E-56b · 子图落地时核对 —— ✅ 2026-12-15 已核对：上游同款行为自然成立（T028 · D-17 判词 SAME · X-01 无需偏离登记））· **B7F2 后续增量**
> （cache config 级覆盖键 `__pregel_cache` · 登记缺口 · DD-22）· **B29F1**（持久化缓存
> 后端对位注入面契约 · W-3）· **B7F3**（resolver 单点复用 · W-1）· **B14F1**（X-06
> `True` 半翻转已注记 · W-4）。COMPAT B7F2 行 / 串行步 21 / 依赖边 :147 / :151 /
> `StateGraph` 机读行已同批销账（`debug` / async / `store`（B31F1 已销）**未**重复销账）。

> **状态更新（2026-12-18 · B30F1 async 全套已交付）**：串行**步 28 完成**——`ainvoke` /
> `astream` / `astream_events`（`AsyncGraphRunStream` · v3-only）/ 异步状态四法 /
> `Checkpointer` 十法 async + `Store` 六法 async（`MemorySaver` / `AsyncSqliteSaver` /
> `InMemoryStore` / `AsyncSqliteStore`）/ native-asyncio 执行内核 / 超时计时强制 +
> `NodeTimeoutError` / `NodeCancelledError` + `Runtime.heartbeat` / 条件边 async callable +
> 同步鸭子 `Runnable` / 异步子图 + 跨层中断 + async fan-out（GAP-3）。一键验收
> `harness/verification/B30F1/acceptance.py` **A1…A10 全 PASS**（发起者人工验收复跑通过并签署）·
> 全量回归 **4022 passed / 21 skipped**（零回退）· 差分 D-01…D-22 场景组全绿 · 契约层
> 50→52 · persistence 6→8 · COMPAT 机读段 57→59。⇒ **下一步 = 步 29 B25F1 终验**
> （按文末 B30F1 承接注记覆盖 async 最终 API 面 + 验收资产；`specs/b25f1-final-acceptance/
> spec.md` 已补承接注记）→ 步 30 **B34F1** 文档 / 示例（提示词初稿已按最终 async 面更新）。

> **状态更新（2026-12-18 · B25F1 终验扩展落地）**：串行**步 29 B25F1 增量终验资产已落地**（零
> `src/` 改动 · `target.py` 零 diff · 机读段 59 行保持）：`harness/verification/B25F1/acceptance.py`
> 新增 A6（最终面矩阵）· A7（既有验收资产聚合复验）· A8（GAP-1…GAP-5 闭合 + GAP-5 销账草稿）·
> A9（证据 / 文档守卫）· A10（增量真实模型轮四段探针）；新增 `final_surface.py` /
> `gap_closure.py` / `real_round_increment.py` · 差分 `tests/differential/test_b25f1_final_surface.py`
> （D-05/D-06）· `manual-verification.md` 追加「增量轮」新节（旧节字节级不变）· contracts 旧表
> stale 行重读 + 迁移说明 / README 收口。**状态：A6–A9 确定性档 PASS；A10 增量真实模型轮 PASS**
> （2026-12-18 补跑 · MiniMax-M4 兼容网关 · 四段实测 · 框架出站 0 · 严格记录守卫 7/7）⇒
> **增量终验闭合（发起者人工验收通过并签署 2026-12-18 · manual §9）**。⇒ **下一步 = 步 30
> B34F1 文档 / 示例**（以 B25F1 最终 API 面与终验结论为准 · GAP-4 文档级 owner · 提示词已就绪
> ⇒ 可执行 `/speckit.specify` 立项）。

> **状态更新（2026-12-20 · B15F1 通用 duck-typed 序列化增量已交付）**：B15F1 增量 ——
> **通用 duck-typed 持久化序列化**（freechain **Q38** 承接 · 零 pydantic · 默认纯 JSON 兼容 ·
> 受控反序列化）：`SqliteSaver.with_registered_types` + 公开 `TypeCodec`（`persistence.__all__`
> **8→9** · X-11 破冻结面已追认）+ `_json.py` registry 通道（`{"__type_codec__": …}` 判别包装 ·
> 与 `__interrupt__` / `__delta_snapshot__` 互不复用）+ `AsyncSqliteSaver` 继承即得。裁定 20…25 ·
> FR-118…FR-128 · SC-113…SC-121 · X-10 / X-11 · D-31…D-34。一键验收
> `harness/verification/B15F1/acceptance.py` **111/112**（V14 组 SC-113…SC-121 全过 · V1 九符号 ·
> 唯一失败 V6 `checkpoint_ns` 为既有漂移归 **B27F1** · 仅登记）· 定向回归 **1638+ passed**（零回退 ·
> 唯一红 `test_d05_src_freegraph_zero_diff_vs_baseline` = B25F1 发布守卫 · src 合法偏离 origin/main ·
> **合并后自动转绿 · 非回归**）· 真实 pydantic 用例函数体内 `importorskip`（未写进 `pyproject`）·
> `dependencies == []` 恒真。
> **承接登记（承接-8…承接-13 · 各上游 spec 已加承接注记 · 只加注记不改判据）**：**B14F1**（承接-8 ·
> `MemorySaver` 零改动 + `with_allowlist` 语义不变）· **B30F1**（承接-9 · `AsyncSqliteSaver` 继承回归）·
> **B16F1**（承接-10 · time-travel / `update_state` 含已登记类型状态对象回归）· **B4F1**（承接-11 ·
> schema 鸭子接受零改动 · 序列化不归 B4F1）· **B2F1**（承接-12 · L1 `Checkpointer` 协议零改动 ·
> `with_registered_types` 不进协议 · 知情）· **B2F2**（门面 `freegraph.graph` 零新增 · G18 · 恒 11 符号）·
> **B24F1 / COMPAT**（承接-13 · `SqliteSaver` 机读行 + serde 差异边界表已更新）。
> **当前限制（本 spec 2026-12-20 L 表 · 各有 v1 owner · 不留 v2）**：**L-5**（读侧需登记同 `type_id`
> 才能重建包装数据 · 未登记 ⇒ 显式 `ValueError` · owner = 调用方应用 / freechain）· **L-6**（v1 登记项
> 无版本号字段 · 类型布局演进靠 `type_id` 显式覆盖 · owner = 调用方类型维护者）。⇒ **立项 / 补做时
> 核对承接 + 核对 L 表**（本 spec L 表 + B14F1 L 表）。freechain **Q38** 阻塞项已解除（消息类可经
> `with_registered_types` 登记后 checkpoint / time-travel / HITL 往返）。
