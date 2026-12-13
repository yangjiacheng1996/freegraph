# 兼容矩阵 · v1 圆满清单

> 本文件是**唯一权威**的兼容矩阵与**v1 圆满 to-do 清单**；`README.md` 只保留能力处置表与指向本文件的链接。
> **先读 `## v1 圆满清单（按 feature · 改 / 补 / 新）`**（行动项）；`## API 兼容矩阵` 是逐符号的**参考附录**（G8 / G19 / G29 的取行源）。


## v1 圆满清单（按 feature · 改 / 补 / 新）

> **设计决定（2026-11-26 · 发起者裁定）**
> 1. **取消原 v2 范围**，**扩建 v1**；本文件其余处（机读段 / 证据节）凡出现「v2」一律按本清单**重读**。
> 2. **runtime 是唯一第一目标**：v1 MUST **对齐上游 LangGraph 的全部 runtime 能力**，**不允许**把 runtime 能力留给后续版本。
> 3. **可视化只做三件事**：① `draw_mermaid()` 文本可导出（已具备 · 保持**零出站**）；② **运行时事件流可导出**到第三方（OTLP → Langfuse / Phoenix / OpenLIT）；③ **不实现交互式 IDE 本体**，但 MUST 留下**可调用的接口 / 钩子 / SDK**。
> 4. **缺组件不 pip**：渲染 / 序列化所需**源码内置**（自研或源码级集成），避免上游组件变动影响本项目。
> 5. **数据可导出、可被调用 = 圆满**。
>
> **处置口径**：`改` = 已有 feature 调整行为/载体；`补` = 已有 feature 增能力；`新` = 从 0 新建（编号按立项书 §3.3「追加 B27 起、既有编号不变」暂定）。

### 0. 已对齐（基线 · 无需改动）

触发模型（纯边触发）· 同轮/写入顺序（节点名序）· 递归上限 10007 · 多会话隔离 · 稀疏读 / fresh 读 ·
三类通道 API（`guard` / `update([])` / 空值推导）· 条件边路由（`path_map` 三形态 / `END` / 多目标 / `Send`）·
多源汇合边（AND / 屏障）· 静态中断点 · 流式 7 mode · mermaid 文本（零出站 + `metadata` 渲染）·
trace / span / 本地存储 / OTLP 基础 · 整轮原子（更严）· 非法输入显式失败（更严）·
`MemorySaver` / `SqliteSaver` 主体 · `get_state` / `get_state_history` / `update_state` 主体。

### 1. 现有 feature：`改` / `补`

| feature | 处置 | 要做的事 | 上游依据 |
|---|---|---|---|
| **B1F1** 契约层 | **改** | `Send` → **可变 + 可哈希 + `timeout`**（撤销 Y-03）；`Command.goto` 缺省 → `()`（撤销 Y-01）；`RunConfig` 注解 → `run_id: uuid.UUID 或 None`、`recursion_limit: int`；`Interrupt` 补 `from_ns` / `interrupt_id`、`id` 缺省 `placeholder-id`；`PregelTask` 载体对齐（✅ 2026-12-04 已交付） | `types.py:704-792` · `:821-824` · `:575-624` · `:637-646` · `runnables/config.py:109,124` |
| **B2F1** 协议 / 数据类 | **补** | ✅ **2026-12-04 增量已交付（签名冻结 · spec FR-201…FR-205 · G7 = 23 不变）**：`Checkpointer` 补 `config_specs` / `get` / `prune` / `get_delta_channel_history` / `with_allowlist`（八 → **十三** · 两 saver 同批过渡 stub）；`Store.batch` **签名**冻结（`ops` 逐字 · 零代码改动）；`CompiledGraph` 补 `stream(version=, subgraphs=)` / `get_state(subgraphs=)` / `update_state(task_id=)`（additive · 运行期传非缺省值**显式失败**指向 owner）。**余量（均 v1）**：全部 async → **B30F1**；`Store` 实现 + `batch` ops 细化 → **B31F1**；新参数行为 → **B8F2 / B15F1（+B27F1）/ B16F1** | `checkpoint/base/__init__.py:241,250,398,607,742`（**2026-12-07 重测订正** · 「2026-12-04 实测订正」的 `:219,227,374,582,713` 与实装不符 · **原引 `:242,250,398,607,742` 反而正确** · 见「证据与来源」） · `store/base/__init__.py:733` · `pregel/main.py:1392,1480,2515,2655` ⚠️ **2026-12-11 B16F1 增量销账（拆分而不删）**：余量「新参数行为 → B16F1」中的 `update_state(task_id=)` **已销账**——行为位兑现（FR-027 · 归属键 + 标记 · 签名零破）；`get_state(subgraphs=)` 仍归 B15F1(+B27F1)、async 仍归 B30F1 不变 |
| **B2F2** 门面 | **改** | 导出 `MessagesState` / `add_messages` —— ✅ **2026-12-06 增量已交付**（门面 **8 → 10** · 契约层 **23 → 27** · **R2 裁决**：`add_messages` 落 L1 `contracts/message.py` 同模块（上游单模块镜像）· 追认 = Session 2026-12-06 + 实施轮发起者当场追认（`harness/verification/B2F2/manual-verification.md` §7.2）；消息类型 = **最小内置载体 + 鸭子放行**（增量 Q1 = A）） | `graph/message.py:61,372` |
| **B4F1** schema | **补** | 接受 pydantic / dataclass / `__root__`；`Required` / `NotRequired` **递归**剥离 —— ✅ **2026-12-05 增量已落地**（Q1–Q7 · 详见 `specs/b4f1-schema-reducer-parse/` Phase 8）：pydantic（鸭子 · 零 import）/ dataclass **已接受**；⚠️ `__root__` 按 **Q6 = A 不实现**（3.10+ 不可达 · 无注解类 ⇒ 0 通道与上游 SAME）；「递归剥离」按 **Q7 = A 订正**为「**两层各自照抄上游**」（解析层单层 + 通道层递归）；`required` 推导修复（FR-108） | `graph/state.py:1818-1823,1853-1858` · `channels/binop.py:22-30` |
| **B5F1** 通道 | **补** | 新增 `LastValueAfterFinish` / `NamedBarrierValueAfterFinish`（defer 必需）；可选 `Topic` / `AnyValue` / `UntrackedValue` / `DeltaChannel` / `Overwrite` —— ✅ **2026-12-06 增量已交付**（增量 Q1 = A 一批全量：7 通道类 + `NamedBarrierValue` 双类 + `Overwrite` 三形态识别与 binop 覆盖分支 + `InvalidUpdateValueError` · `runtime.__all__` **23 → 32**（L2 内部 · G7=27/G15=10 零改动 · 机读段零新增行）· 差分 27 场景判词全 SAME · 详见 `specs/b5f1-channels/spec.md` 增量节 + 契约 §8） | `channels/last_value.py:81-150` · `named_barrier_value.py` |
| **B6F1** 构建器 | **补** | `add_node` 6 关键字（依赖 B29F1）；`add_sequence` 真实实现；`set_node_defaults` 真实实现；`defer=True` **兑现**（去告警） —— ✅ **提前销账（2026-12-12 · B28F1 本体轮交付** · 本步 19 不再含此项 · 原偏离登记 B6F1 **X-7** 同步销账 · 见 `specs/b6f1-stategraph-builder/contracts/upstream-parity.md` §4） —— ⚠️ **2026-12-13 B29F1 余量注记**（候选 ① 口径 · N-3 · 拆分而不删）：`add_node` 6 关键字与 `add_sequence` / `set_node_defaults` 两桩已由 **B29F1 提前交付**（T013/T035/T036）⇒ 本行条目全部闭环 · 步 19 无余量 · **spec 级合并完成（2026-12-13 · B6F1 增量审计轮 · `specs/b6f1-stategraph-builder/spec.md` 增量节 §1…§9 + FR-022…FR-027）** | `graph/state.py:667-682,1032-1077,272-335` |
| **B7F1** superstep | **补** | ~~`finish()` 收官阶段~~（**已销账 · 2026-12-06 B7F1 收官增量**：全局接线已交付 —— 静默检测（dry-run 下一轮触发判定为空 · 上游 `_algo.py:336` 语义同构）+ **全部通道** `finish()` + 版本推进（FR-002 同一机制 · 异常回滚）+ 三入口一致 · 契约 §5.5 + I-17…I-20 · 验收 V13/V14 · 详见 `specs/b7f1-superstep-loop/spec.md` 增量节）；`defer` 全局静默门（**归 B28F1** · 收官机制 = 其调度层地基 —— ✅ **2026-12-12 已兑现**：B28F1 版本门接线交付 · 本步收官增量被「只消费」（契约 §5.5 本体零改动 · 「tentatively」行回溯注记见 `specs/b28f1-defer-global-finalizer/research.md` R-8）；`checkpoint_ns` 维度（**仍缺** · owner = **B7F1** · 依赖 **B27F1** · 步 22 · **本增量不销此项**）—— ⚠️ **2026-12-06 B5F1 增量承接**：通道级 `finish()` / `consume()` 钩子已可用（ABC 缺省已在 + 新类覆写 · **ABC 零改动** · 契约 `specs/b5f1-channels/contracts/channel-contract.md` §8）⇒ ~~**全局收官接线**仍归本 feature~~（**已兑现** · 本增量） | `pregel/_algo.py:325-343`（2026-12-06 核实锚点） |
| **B7F2** compile | **补** | `cache` 生效（节点结果缓存）；`store` 生效；`checkpointer=True/False` 运行期语义；`transformers` 生效 | `graph/state.py:1177-1188` · `pregel/main.py:2579-2583` |
| **B7F3** invoke | **补** | ✅ **2026-12-09 增量已交付**（增量轮 · 裁定 17–21 · DD-13…DD-18 · 追认并入增量轮追认包）：① 节点签名注入 **`Runtime`** —— L1 `freegraph.contracts` 新增 `Runtime` / `ExecutionInfo`（契约层 **27 → 29** · 门面**不**转出 ⇒ 门面 10 不变 · 5 访问器上游同名 · **X-7**：`heartbeat` / `server_info` / `control` **不交付**（平台向 /「付费专用」字段 · 全免费宗旨））+ `_wrap_node_action` 加性注入（上游同款签名检测 · **注解不参与** · `VALID_KINDS` 同款）+ L2 `_EXECUTION_INFO` contextvar（任务执行现场绑定 · DD-16 载体映射 · `run_id` 恒 `None` → **B16F1** · `checkpoint_ns` 常量 → **B27F1** · `node_attempt`/`node_first_attempt_time` → **L-3**）；② `invoke` 返回键集收口为**对齐上游「省略无值 key」**（裁定 19 翻转 · **X-1 退役** ⇒ **返回值可安全回喂** · 旧禁回喂禁令解除 · `stream(values)` 连锁同款 · D-1）。**余量（均有 owner · 不留 v2）**：`context=` 关键字 / `context_schema` → **B8F3**（L-7/L-8）· `consume()` 运行期消费 → **B7F3 后续增量**（生效条件 = B28F1 口径 · L-6）· 平台向三字段 → **B31F1 / B34F1**（立项时核对 · L-5）· 详见 `specs/b7f3-invoke-full-state/spec.md` 增量节 | `runtime.py:125`（字段区 `:198-233` · 2026-12-09 重核 · 原引 `:114-119` 为旧锚点） · `pregel/main.py:3783` |
| **B8F1** 条件边 | **补** | `path` 接受 `Runnable` / async callable ⚠️ **2026-12-11 审计注记（发起者拍板 Q=A · 拆分而不删）**：本行余量**并入 B30F1（串行步 29）**承载——`path` 接受 **async callable**（原即隐含归 B30F1 async 全套）+ **同步鸭子 `Runnable`**（`.invoke` 形态 · 零依赖红线 ⇒ **鸭子类型**而非 langchain-core `Runnable` 本体 · 对齐上游 `RunnableCallable` `graph/state.py:982-989`）⇒ **§4.1 不单列本行**（非遗漏 · 承载处 = B30F1 §2 行 / 步 29） | `graph/state.py:982-989` |
| **B8F2** stream | **补** | `version="v2"` 统一信封 `{type, ns, data}`；`stream(subgraphs=)`；`stream_events` / `astream_events` —— ✅ **2026-12-10 增量已交付**（增量轮 · 裁定 11–15 · 追认包 T-6…T-8 **已签署**（2026-12-10 验收轮 · manual-verification §6.10））：`version="v2"` 信封 + `subgraphs=True` + `stream_events`（**只承载 v3** · `GraphRunStream` 投影 · 契约层 **29 → 30** · T-8）已实现；⚠️ **实测订正（E-19 · 拆分而不删）**：原「三键 `{type, ns, data}`」不精确 —— **values 档信封为四键**（增 `interrupts`）· 其余六档三键 · 且**全部档**另带 `run_id` / `thread_id`（合 5/6 键 · D-3 自洽）；`subgraphs=True` v1 = `(ns, 四键信封)` 二元元组（root `ns=()` · 单/多模式统一 · 子图运行期本体 → **B27F1**）；**余量**：`astream_events` / async → **B30F1** · 详见 `specs/b8f2-stream-modes/` 增量节 | `types.py`（`StreamPart`）· `streaming.md:88-100` · `_stategraph.py`（`_v2_envelope` / `stream` / `stream_events`） |
| **B8F3** context | **补** | 落地 **`Runtime`** 对象；`context_schema` 校验 / coerce —— ✅ **2026-12-10 增量已交付（G-2 已签署）**：`Runtime` 对象随 B7F3 增量交付（裁定 20）；本增量交付 `context=` 关键字（invoke / stream keyword-only · 裁定 7）+ `context_schema` coerce 四分支（裁定 8 · 鸭子类型检测）+ 优先级合并（裁定 9 · 关键字优先 / `RunConfig.context` 兜底）+ D-153…D-157 差分 + acceptance A8；全量 3102 passed · acceptance 8/8；详见 `specs/b8f3-node-alias-context/`（T044…T063） | `runtime.py:114-119,198-219` |
| **B9F1** Command | **补** | `Command.PARENT` 兑现（依赖 B27F1） | `graph/state.py:1464,1761` · `pregel/_io.py:58` |
| **B10F1** interrupt | **补** | 多中断 **`resume` map**（按 id）；子图跨层中断传播（依赖 B27F1）；`.id` 算法对齐 `xxh3_128`（可选：内置 xxh3 或保留 blake2b 登记 DIFF）；失败信号类型（可保留 `InterruptError` 登记 DIFF） | `pregel/_loop.py:910-919` · `types.py:599-624` |
| **B11F1** Send | **补** | 随 B1F1 的 `Send` 载体对齐（可变 / 可哈希 / `timeout`）；**fan-out 导出描述符**（`producer_task_id` / `target` / `send_index` / `timeout` / `arg`）与 `Send.timeout` **携带**（执行归 B29F1） | 同 B1F1 |
| **B12F1** 并发 | **补** | 失败 / 取消语义对齐（X-1…X-6）；async 并发（依赖 B30F1） | `pregel/_algo.py` · `_retry.py` ⚠️ **2026-12-11 审计注记（拆分而不删）**：本行「失败 / 取消语义对齐（X-1…X-6）」实际**已随 B12F1 自身交付 / 澄清轮完成**——偏离登记证据：X-1 消除（裁定 17 改写）· X-2 / X-3 =「比上游更严」登记注记（非待办）· X-4 经 B14F1 接线消解（2026-11-13 复核）· X-5 由 **B7F4（✅ 已交付）**承接 · X-6 消解（P2-b 多会话隔离）；唯一真实余量 = 「async 并发」→ 并入 **B30F1（串行步 29）** ⇒ **本行工作已全部被串行表覆盖，故 §4.1 不单列本行**（非遗漏） |
| **B14F1** MemorySaver | **补** | ✅ **2026-12-07 增量已交付**：`delete_for_runs` / `copy_thread` / `prune` **自研真实现**（X-09 · `DIFF · 上游无实现`）+ `get` / `with_allowlist` / `get_delta_channel_history` 上游同构 + `config_specs` 缺省即真实现（十三法**无一 stub**）；`finished` 载荷透明存取（消费归 B28F1）；DeltaChannel 快照面 ①②③ 交付（写侧 owner = B7F1 余量 / B27F1 · 识别 = B5F1 补做）。**余量（v1）**：async 变体 → **B30F1**（不销）；`ns` 载体 → **B27F1**（不销） | `checkpoint/base/__init__.py:355,374,398,607,742` |
| **B15F1** SqliteSaver | **补** | ✅ **2026-12-08 增量已交付**：`delete_for_runs` / `copy_thread` / `prune` **自研真实现**（沿 B14F1 X-09 · `DIFF · 上游无实现` · 上游 sqlite saver 3.1.1 未覆写实证）+ `get` / `get_delta_channel_history` 上游同构 + `config_specs` 缺省即真实现（十三法**无一 stub** · 语义母版 = `MemorySaver` 逐法同款）；`with_allowlist` **作用面落地**（JSON 序列化门禁 · B14F1 SC-106 语义判据生效）；`_DeltaSnapshot` 判别键编码（不加 blobs 表 · 上游 sqlite 亦两表实证）；`finished` / 调度账本 JSON 往返 + serde 差异边界表收口（X-05）。**余量（v1）**：async 变体 → **B30F1**（不销）；`ns` 载体 → **B27F1**（不销）；`run_id` 运行期填充 → **B16F1**（不销）；DeltaChannel 写侧时机 → **B7F1 余量 / B27F1**（不销） | 同上 · `langgraph-checkpoint-sqlite`（uv 缓存只读 · **未安装**） |
| **B16F1** 时间旅行 | **补** | `update_state(task_id=)`；`bulk_update_state` / `StateUpdate`；分叉 / 回放全对齐 | `pregel/main.py:2515,1590` ✅ **2026-12-11 增量已交付**（Q1=A 同批 · FR-027…FR-032 · T-1…T-6 追认包）：`update_state(task_id=)` 真实行为（不透明归属键 + `_freegraph_task_writes` 标记）+ `bulk_update_state`（第 8 方法 · 顺序链 + 静态预校验）/ `StateUpdate`（契约层 30 → 31）+ `None+END` / fresh-thread 兑现（FR-004 行 3 判据翻转 T-3）+ L-2 `run_id` 同源单 join 键（X-07）+ 裁定 9 八行边界重裁（裁定 11）；余量：stream 回放 → **B16F1 后续增量**（D-09）；详见 `specs/b16f1-update-state-time-travel/spec.md` 2026-12-11 增量总纲 |
| **B18F1–B21F1** 可观测 | **补** | **OTLP 真部署验证** + 第三方后端（Langfuse / Phoenix / OpenLIT）对接；`Runtime.execution_info`；trace 字段对齐 OTel GenAI semconv | 见 **B35F1** · ✅ **2026-12-11 B35F1 已交付**（OTLP 生产验证 + GAP-5 fan-out 映射 + 三后端对接 + 失败隔离 · 一键验收 A1–A6 全绿 · `Runtime.execution_info` 归 B7F3 已交付项 · semconv 对齐 B18F1 既有口径） |
| **B22F1** mermaid | **补** | `xray` 子图穿透（依赖 B27F1）；样式参数（可选） | `graph/state.py:845-870` · `use-graph-api.md:2316+` |
| **B23F1** PNG | **补** | 真实渲染（依赖 **B33F1**） | `graph_mermaid.py` · `use-graph-api.md:2422-2464` |
| **B24F1** 打包 / 矩阵 | **改** | 本清单落库 + 新 feature 登记 + 排期更新 | 本文件 |
| **B25F1** 验收 | **改** | 扩展验收覆盖新能力（子图 / defer / async / store / SDK / OTLP）；**最终验收覆盖 fan-out 导出描述符（GAP-1…GAP-5）** | — |

### 2. 新 feature：`新`（从 0 开发）

| 暂定编号 | 名称 | 为什么（上游有） | 关键内容 |
|---|---|---|---|
| **B27F1** | **子图（C26）** | 编译图可作节点；`checkpoint_ns` / 跨层中断 / `Command.PARENT` / `xray` | `checkpoint_ns` 贯穿 config / checkpoint / saver；父↔子状态 schema 映射；子图作为节点；跨层 `interrupt` / `resume`；`get_graph(xray=True)` 递归；`Command.PARENT` 传播；**fan-out `Send` 的跨层传播 / `Send(Command.PARENT)`** |
| **B28F1** | **`defer` 全局 finalizer** | 上游 `defer=True` | `LastValueAfterFinish` 通道 + `finish()` 收官阶段 + checkpoint `finished` 位 + 去告警 —— ⚠️ **2026-12-06 B5F1 增量承接**：载体（`LastValueAfterFinish` / `NamedBarrierValueAfterFinish`）与通道级钩子**已交付**（B5F1 增量 · 契约 §8）⇒ 本 feature 只做四件套**其余三件**（`finish()` 收官阶段配合 B7F1 · `finished` 位 · 去告警）· 立项时核对承接 —— ✅ **2026-12-12 已交付**（B28F1 本体轮）：四件套**全部兑现** —— defer 全局静默门（**版本门接线** · 发起者 2026-12-12 拍板选项 A · 零新增通道 · 复用边触发源版本账本 · 冻结面零改动）+ Send/Command 直触发语义（Send=立即 · goto=静默门推迟 · 判别探针 P2/P3）+ `finished` 位双后端承接核验（载体层 + 调度账本层 · Sqlite set 载荷 serde 边界显式登记）+ **去告警**（`add_node` 的 `warnings.warn` 已移除）· 差分 D-01…D-12 全 SAME · 详见 `specs/b28f1-defer-global-finalizer/` |
| **B29F1** | **节点策略 + `set_node_defaults` / `add_sequence`** | `retry_policy` / `cache_policy` / `error_handler` / `timeout` / `trace_policy` / `input_schema` | 重试引擎 / 节点缓存 / 错误钩子 / 超时 / trace 策略 / 每节点输入通道收窄；`add_sequence` 组合糖；**`Send.timeout` 的 fan-out 执行（优先于目标节点策略，GAP-1）**；**承接注记（2026-12-05 · B4F1 增量）**：`input_schema` 的每节点输入通道收窄对**模型 schema**（dataclass / pydantic 鸭子）的适配 —— B4F1 增量已把接受面扩到「是类 + 有 `__annotations__`」（`__root__` 不实现 · Q6）⇒ 立项时直接消费 `parse_state_schema` 的通用判据，无需 schema 形态特判（详见 `specs/b4f1-schema-reducer-parse/spec.md` 增量节 FR-104） —— ✅ **2026-12-13 已交付**（B29F1 本体轮 · N-1 销账 · 拆分而不删）：重试引擎（`runtime/_retry.py` · X-01 零依赖鸭子）+ 节点缓存（`runtime/_node_cache.py` 缺省进程内后端 · X-02）+ 错误钩子（③″ handler 批 · 兄弟存续语义 = 发起者 2026-12-13 拍板选项 A）+ 超时（compile 拒绝 + `Send.timeout` 运行期安全网 · **GAP-1 拒绝面收口** · 计时/取消归 B30F1）+ trace 策略（`_trace_payload` 异常安全）+ `input_schema` 收窄（FR-104 承接 · N-10）+ `set_node_defaults` / `add_sequence` **桩退役** + 契约层 **31 → 38** · 差分 D-01…D-26 · 详见 `specs/b29f1-node-policies/` |
| **B30F1** | **async 全套** | `ainvoke` / `astream` / `aget` / `aput` / … | 异步节点 / 异步调度 / 异步 checkpointer + store / 异步流式；**async fan-out 与同步描述符同构（GAP-3）**；⚠️ **2026-12-11 增补（发起者拍板 Q=A · 拆分而不删）**：条件边 `path` 可调用形态承接——**async callable** + **同步鸭子 `Runnable`**（`.invoke` 形态 · 零依赖鸭子类型 · 对齐上游 `RunnableCallable` · 承 B8F1 行余量） |
| **B31F1** | **`Store` 实现 + `Runtime.store`** | 上游 `BaseStore` 实现 | `MemoryStore`（+ 可选 `SqliteStore`）；`compile(store=)` 生效；`get_store()`；`Runtime.store` |
| **B32F1** | **非 TypedDict schema** | ~~pydantic / dataclass / `__root__`~~ | ~~可选 `[pydantic]` extra；与 B4F1 的「补」二选一落地（建议独立 feature，因要引入可选依赖）~~ ⇒ **已撤销（2026-12-05 · Q1 = A）：全部并入 B4F1 增量**——纯鸭子判定（零依赖）⇒「独立 feature」的存在理由（可选依赖）不成立；串行步 17 随之取消 |
| **B33F1** | **纯本地图渲染（SVG / PNG）** | 上游 `draw_mermaid_png` 真渲染 | **已交付（2026-12-03）** · **自研零依赖渲染器**（直接渲染 `Graph` → SVG + PNG；**不引入 mermaid.js / 浏览器**）；最小样式集；字体 = Droid Sans + Droid Sans Fallback（Apache-2.0）+ Baekmuk-dotum（BSD-3，韩文）；`draw_mermaid_png` 仍占位至 B23F1 |
| **B34F1** | **IDE 接口 / 钩子 / SDK** | 上游 Studio 是 SaaS；本版只留接口 | 形式待定（候选：`GraphIntrospection` 协议 + 稳定 JSON schema + SSE / 迭代器事件流 + `get_state_history` / `update_state` 稳定 API）；**零出站、可被第三方进程调用**；**事件流可重建 fan-out 5 键描述符（GAP-4）** ⚠️ **2026-12-13 B6F1 余量归并（发起者拍板 · 拆分而不删）**：图描述交换格式（「编辑器友好的可编辑 JSON schema + 反向构建」· `harness/reports/图框架的行业定位.md` §3.2 缺口 · 登记见 `specs/b6f1-stategraph-builder/spec.md` 增量节 §4）⇒ **owner = 归并本 feature**（对应下方「稳定 JSON schema」候选）· 立项时闭环 · 不留 v2 |
| **B35F1** | **OTLP 生产验证与第三方对接** | 上游用 LangSmith；本版用 OTLP | 起本地 collector（或 stub server）实跑；断言导出 span 正确；Langfuse / Phoenix / OpenLIT 三后端示例；失败隔离；**`freegraph.fanout.*` 5 必需键 + 可选 `producer_node` 映射（GAP-5）** · ✅ **2026-12-11 已交付**（增量轮 · 串行步 15 销账见 §4.1：gRPC stub 真 wire + 进程内双接收端实跑 / span 正确性五项断言 / 三后端数据级剖面（Langfuse 仅 HTTP · as-of 2026-12-11）/ 失败隔离四形态 / GAP-5 映射落地（载体 = 专用 fan-out span · L5 链路补齐 Q1=A）· 一键验收 A1–A6 全绿（51 项）· 详见 `specs/b35f1-otlp-production-validation/` + `harness/verification/B35F1/`） |

### 3. 明确**不做**（永不做）

托管部署 / Agent Server / 扩缩（付费墙）· 评测 / 数据集 / Prompt Hub / Annotation Queue（平台范畴）·
交互式 IDE **前端本体**（只留 SDK · B34F1）· 账号 / 云 UI / 市场 / Agent Registry ·
`RunConfig.callbacks`（不引入 `langchain-core` 依赖 · 走自有 `TraceSink`）· 读取环境变量（含 `LANGGRAPH_DEFAULT_RECURSION_LIMIT` · 零环境变量红线）。

### 4. 串行实施顺序（一人一条线）

> **这就是你的开工顺序**：**按步号 1 → 30 一个一个做**，每步是一个 feature（一个 PR / 一次开工）。
> 「组」列只是**批次标签**（`V1-U1…U4` / `V1-UP`），**不是并行要求**。
> `V1-UP`（步 1、15）两项**没有硬前置**，排在这里是为了**尽快产出可视化快赢**；若想先啃硬骨头，可把它们顺延到对应位置之后，**不破坏任何依赖**。
> **为什么不能「先把已有改完」或「先做新 feature」**：有 7 项改/补依赖新 feature（见 §4.3），先改完做不到；子图/defer/Store/async 又全压在地基上，先开发会返工。

#### 4.1 串行顺序表

| 步 | 组 | feature | 处置 | 前置步 | 本次要做的事 |
|---|---|---|---|---|---|
| **1** | UP | **B33F1** 纯本地图渲染器 | **新** | — | `Graph` → SVG/PNG（源码内置、零依赖、**不引 mermaid.js**） |
| **2** | U1 | **B1F1** 契约层 | **改** | — | `Send` 可变/可哈希/`timeout`；`Command.goto` 缺省 `()`；`RunConfig` 注解；`Interrupt`/`PregelTask` 载体 |
| **3** | U1 | **B11F1** Send | **补** | 2 | 同步 `Send` 载体（fan-out 语义已交付）；fan-out 描述符 / `Send.timeout` 携带（执行归 B29F1） |
| **4** | U1 | **B2F1** 协议 / 图数据类 | **补** | 2 | `Checkpointer` 全方法；`Store` batch；`CompiledGraph` 的 `version` / `subgraphs` / `task_id` 参数 |
| **5** | U1 | **B4F1** schema | **补** | 2 | 非 TypedDict（pydantic / dataclass / `__root__`）；递归剥离 —— ✅ 2026-12-05 已落地（⚠️ `__root__` 按 Q6 不实现 · 剥离口径按 Q7 订正为「两层各自照抄上游」· 详见 :33 行） |
| **6** | U1 | **B2F2** 门面 | **改** | 2,5 | 导出 `MessagesState` / `add_messages`（破 G7/G15 · 需追认）—— ✅ **2026-12-06 已交付**（门面 10 · 契约层 27 · R2 裁决 · 追认见 `manual-verification.md` §7.2） |
| **7** | U2 | **B5F1** 通道 | **补** | 4 | `LastValueAfterFinish` / `NamedBarrierValueAfterFinish` —— ✅ **2026-12-06 增量已交付**（完整通道面：7 类 + `Overwrite` + `InvalidUpdateValueError` · 见 v1 清单 B5F1 行） |
| **8** | U2 | **B7F1** superstep | **补** | 7 | ~~`finish()` 收官~~（✅ **2026-12-06 已交付** —— 收官机制全局接线 · 契约 §5.5 + I-17…I-20 · V13/V14 · 裁定 38–43）；`checkpoint_ns` 维度（**余量** · 依赖 B27F1 · 步 22）；`defer` 门（**余量** · 归 B28F1 · 步 16 —— 本步交付其调度层地基） |
| **9** | U2 | **B14F1** MemorySaver | **补** | 4,8 | ✅ **2026-12-07 增量已交付**：`delete_for_runs` / `copy_thread` 自研真实现 + `prune` 等五新法（十三法无一 stub）；载荷加 `finished`（✅ 透明存取已交付 · 语义消费归 B28F1）；`ns` **不销账**（owner = B27F1 · 步 22） |
| **10** | U2 | **B15F1** SqliteSaver | **补** | 9 | ✅ **2026-12-08 增量已交付**：Sqlite 侧六法真实现（与 `MemorySaver` 逐法同款 · 沿 B14F1 X-09）+ `with_allowlist` 序列化门禁作用面 + `_DeltaSnapshot` 判别键编码 + serde 差异边界表；`ns` **不销账**（owner = B27F1 · 步 22）；async **不销账**（owner = B30F1 · 步 29） |
| **11** | U2 | **B7F3** invoke | **补** | 9 | 节点注入 **`Runtime`** —— ✅ **2026-12-09 增量已交付**（`Runtime` / `ExecutionInfo` 落地 + 签名检测注入 + 键集收口「省略无值 key」· X-7 能力边界登记 · 余量 → B8F3 / B28F1 / B16F1 · 详见 §1 B7F3 行） |
| **12** | U2 | **B8F3** context | **补** | 11 | `Runtime` 对象；`context_schema` 校验 —— ✅ **2026-12-10 增量已交付（G-2 已签署）**：关键字 + coerce + 优先级（详见 §1 B8F3 行） |
| **13** | U2 | **B8F2** stream | **补** | 11 | v2 信封；`subgraphs=`；`stream_events` —— ✅ **2026-12-10 增量已交付**（v2 信封 + subgraphs 元组 + `stream_events`(只承载 v3 · X-7) · v1 零回归 FR-042 · 余量 async → B30F1 / 子图本体 → B27F1 · 详见 §1 B8F2 行） |
| **14** | U2 | **B16F1** 时间旅行 | **补** | 10 | `update_state(task_id=)`；`bulk_update_state` ✅ **2026-12-11 已交付**（增量轮 · 详见 :48 行注记；余量 stream 回放 → B16F1 后续增量 D-09） |
| **15** | UP | **B35F1** OTLP 验证 | **新** | 11 | 真 collector 实跑；Langfuse / Phoenix / OpenLIT 对接 · ✅ **2026-12-11 已交付销账**（GAP-5 闭合待 B25F1 最终验收 · 详见 §2 B35F1 行注记 + `harness/verification/B35F1/`） |
| **16** | U3 | **B28F1** defer | **新** | 7,8,9,10 | 兑现 `defer=True`（去掉告警） —— ✅ **2026-12-12 已交付**（版本门接线 · 14 项上游探针钉死语义 · 差分 D-01…D-12 全 SAME · 详见 `specs/b28f1-defer-global-finalizer/`） |
| **17** | U3 | ~~**B32F1** 非 TypedDict schema~~ | ~~**新**~~ ⇒ **取消** | 5 | **已取消（2026-12-05 · Q1 = A）**：全部并入 B4F1 增量（步 5）——B32F1 撤销；「可选 `[pydantic]` extra」与宪法 v1.7.0 / v1.17.0 冲突 ⇒ 改为**纯鸭子判定零依赖**（Q2 = A） |
| **18** | U3 | **B29F1** 节点策略 | **新** | 5 | `retry_policy` / `cache_policy` / `error_handler` / `timeout` / `trace_policy` / `input_schema` + `set_node_defaults` / `add_sequence` —— ✅ **2026-12-13 已交付**（B29F1 本体轮 · N-2 销账 · 串行步完成 · 详见上方 B29F1 行 + `specs/b29f1-node-policies/`） |
| **19** | U3 | **B6F1** 构建器 | **补** | 18 | `add_node` 6 关键字接线；`add_sequence` / `set_node_defaults`；`defer` 去告警 —— ✅ **已提前销账（2026-12-12 · B28F1 本体轮交付** · 本步不再含此项 · defer 运行期语义已兑现 + `warnings.warn` 已移除 · 详见 `specs/b28f1-defer-global-finalizer/`） |
| **20** | U3 | **B31F1** Store | **新** | 4,11,12 | `MemoryStore`；`Runtime.store`；`compile(store=)` 生效 |
| **21** | U3 | **B7F2** compile | **补** | 18,20 | `cache` / `store` / `transformers` / `checkpointer=bool` 生效 |
| **22** | U3 | **B27F1** 子图 | **新** | 8,9,10 | 子图作为节点；`checkpoint_ns`；跨层中断；`xray` |
| **23** | U3 | **B9F1** Command | **补** | 22 | `Command.PARENT` 兑现 |
| **24** | U3 | **B10F1** interrupt | **补** | 22 | 跨层中断；`resume` map（`.id` 算法可选对齐） |
| **25** | U3 | **B22F1** mermaid | **补** | 22 | `xray` 子图穿透（样式参数可选） |
| **26** | U4 | **B23F1** PNG | **补** | 1 | 真实 PNG（用 B33F1） |
| **27** | U4 | **B21F1** OTLP | **补** | 15 | OTLP 验收落地 |
| **28** | U4 | **B34F1** IDE SDK | **新** | 11,12,13,14,25 | 接口 / 钩子 / SDK（形式待定 · 零出站） |
| **29** | U4 | **B30F1** async | **新** | 28 | `ainvoke` / `astream` / `aget` / …（**同步 API 冻结后**）+ 条件边 `path` 可调用形态承接（async callable + 同步鸭子 `Runnable` · 承 B8F1 余量 · 2026-12-11 发起者拍板 Q=A） |
| **30** | U4 | **B25F1** 验收 | **改** | 29 | 扩展验收覆盖全部新能力 |

> **关键路径（最长链，7 步）**：`2 B1F1 → 4 B2F1 → 7 B5F1 → 8 B7F1 → 9 B14F1 → 10 B15F1 → 22 B27F1`。
> **想更快看到成果**：第 1 步（渲染器）与第 15 步（OTLP 验证）可以在任何位置插入，无依赖。

#### 4.2 分组（只是标签，不是并行要求）

| 组 | 覆盖步 | 含义 |
|---|---|---|
| **V1-UP** | 1、15 | 可视化快赢（渲染器 / OTLP 验证）——无前置，可提前 |
| **V1-U1** | 2–6 | 契约与载体（改） |
| **V1-U2** | 7–14 | 运行时地基（补）——新 feature 的载体来源 |
| **V1-U3** | 16–25 | 新 feature（子图 / defer / 节点策略 / Store / schema） |
| **V1-U4** | 26–30 | 收尾（真渲染 / OTLP 验收 / IDE SDK / async / 总验收） |

#### 4.3 依赖边（查证用 · 做的时候不必看）

`A → B` 读作「A 是 B 的硬前置」：

| 前置 | 后继 |
|---|---|
| B1F1 | B11F1 · B9F1（载体部分） |
| B2F1 | B8F2 · B14F1 · B15F1 · B16F1 |
| B14F1 | B15F1 · B27F1 · B28F1 |
| B15F1 | B27F1 · B28F1 |
| B5F1 | B28F1 |
| B7F1 | B27F1 · B28F1 |
| B7F3 + B8F3 | B31F1 · B34F1（**X-7 参照** · B7F3 增量轮登记：`Runtime` 平台向三字段 `heartbeat` / `server_info` / `control` **不交付**（付费专用 · 全免费宗旨）· 平台化立项时核对承接 · 不留 v2 措辞） |
| B8F2 | B34F1 |
| B16F1 | B34F1 |
| B4F1 | B29F1（~~B32F1~~ 已撤销 · 2026-12-05 · Q1 = A · 并入 B4F1 增量） |
| B18F1（已交付） | B29F1 · B35F1 |
| B29F1 | B6F1 · B7F2（⚠️ 2026-12-13 N-6：B6F1 份已由 B29F1 提前消费（T013/T035/T036 桩退役）· B7F2 = `compile(cache=)` 生效面承接（X-02 边界 · `_node_cache` 与之零交叉）） |
| B27F1 | B9F1（`PARENT`）· B10F1（跨层）· B22F1（`xray`） |
| B33F1 | B23F1 |
| B35F1 | B21F1（验收） |
| B31F1 | B7F2（`store` 生效） |

> ⚠️ **规模提示**：原 v1 为 **32 feature**；本清单**新增 9 个 feature** + 对 19 个既有 feature 的改补 ⇒
> **工期与报价须重新排期**（`立项书` §5.2 与 §7.2）。每步完成 ⇒ MUST 更新本表状态 + `## 功能域对照（宏观）` + 该 feature 的 `tasks.md`。

## API 兼容矩阵

> **兼容意图为互操作，不构成 affiliation** —— freegraph 与 LangChain / LangGraph / LangSmith
> **无从属、授权或合作关系**，亦未使用其商标、logo、品牌色或官方文案。

| freegraph 符号 | 对应上游符号 | 等价程度 | 差异说明 |
|---|---|---|---|
| `StateDict` | （LangGraph 1.2.19 无同名公开符号） | 行为等价 | 与 `dict[str, Any]` 完全等价；上游把同一形状内联为 `dict[str, Any]`，未单列类型名 |
| `Command` | `langgraph.types.Command` | 部分等价 | **B22F1 起泛型化**（`Command[N]`；**字段名 / 语义 / `PARENT` / 运行期语义不变**，仅用于图渲染推断）——⚠️ **载体级差异**：本版**仅关键字构造**（`kw_only=True`），上游可**位置构造**且字段序为 `graph` / `update` / `resume` / `goto`；`N` 上界 **`str`**（上游 `Hashable`）；四个语义位 `goto` / `update` / `resume` / `graph` **同名同义**（**上游同款** · 2026-11-12 上游对齐 P3 · 上游 `langgraph/types.py:821-824`）；**无构造期校验**（上游同款 · `Command()` 合法）；`goto` 目标**可以是节点名或 `Send`**（上游同款 · B11F1）；**运行期语义已落地**（B9F1 · `goto` 落到**边触发源**空间 · `update` 与普通返回值**共用同一条合并路径**）；节点亦可返回**命令列表**（上游同款）；**`update` 接受 list/tuple of 2-tuples**（上游同款 · 上游 `langgraph/types.py:836-840`）；**节点返回 `None` ⇒ 无写入**（上游同款 · 上游 `langgraph/graph/state.py:1459-1460`） **B24F1 纠漂移（Y-01 / X-06）**：B1F1 原为「部分等价」；上游对齐批次 P3（commit `99d43aa`，2026-11-13）改为「行为等价」属未授权漂移（B22F1 `125ba0f` 仅追加泛型化措辞、未改第三列），本 feature 恢复并登记纠正来源。**Y-01 已撤销**（B1F1 2026-12-03：`Command.goto` 缺省改 `()`，与上游一致）。**X-06**：非法 `goto` 目标 / 非 dict `update` 显式失败 = **STRICTER**（B9F1 X-1 / X-4）。**X-2 / X-3**：B9F1 的异常类型差异（不是本 spec 的 X-02 / X-03）。⚠️ **`Command.graph` / `PARENT` 槽位形态同款，但运行期语义三段**：① **根图**下 `graph=PARENT` ⇒ 本版 `NotImplementedError`（V-14），而**上游也失败**（`ParentCommand`）⇒ **异常类型不同 · 语义等价（都失败）**；② **子图**下 `graph=PARENT` 是**上游真能力**（实测可跳回父图节点），本版**无子图**（**C26 · B27F1（v1）** · 立项书 §4.6）⇒ **能力缺口**；③ `goto="__parent__"` ⇒ 上游 **warning + 静默忽略**，本版**显式失败** ⇒ **STRICTER**。依据：B9F1 **X-2** / 裁定 7 / parity **P-08**。 |
| `StateSnapshot` | `langgraph.types.StateSnapshot` | 行为等价 | **8** 个字段**同名同序**（**上游同款** · 2026-11-12 上游对齐 P3 · 上游 `langgraph/types.py:683-701`）；`created_at` / `metadata` **可空**（上游同款）；`tasks` / `interrupts` 的元素类型 = `PregelTask` / `Interrupt`（上游同款）；`config` / `parent_config` 的类型是 freegraph 自有的 `RunConfig`，不是 `RunnableConfig`；⚠️ `values` 的类型**上游更宽**（`dict[str, Any]` 或 `Any`）⇒ 本版收紧为 `StateDict`；`tasks` / `interrupts` 的**元素载体**差异见 `PregelTask` / `Interrupt` 两行 |
| `RunConfig` | `langchain_core.runnables.RunnableConfig` | 部分等价 | **9 个字段**：其中 **7 个与上游 `RunnableConfig` 同名**（`tags` / `metadata` / `max_concurrency` / `recursion_limit` / `run_name` / `run_id` / `configurable` · 上游 `langchain_core/runnables/config.py:80-90` + `:98-124`）· `thread_id` **顶层**保留（上游在 `configurable` 内 ⇒ `resolved_thread_id()` **两种写法都解析**）· `context` **独立通道**（契约 C21 · 上游 `RunnableConfig` 无对应键）· **不含** `callbacks`（上游 `:92`；其类型在 `langchain_core` ⇒ 照抄即引入依赖 ⇒ 回调走 freegraph 自有的 `TraceSink`）——⚠️ **注解差异**（运行期不校验）：`run_id: uuid.UUID 或 None` / `recursion_limit: int = 10007` **已与上游注解对齐**（运行期仍忽略 `run_id`、`resolve_limit` 不变）；`metadata` / `tags` / `configurable` 上游 `dict` / `list` ⇒ 本版 `Mapping` / `Sequence`（**更宽松**）⇒ **DIFF**（缺 `callbacks` + 2 处注解差异）；实测：带 `callbacks` 的 `RunnableConfig` 原样传给 `invoke` **不报错**（未知键被忽略） |
| `FreegraphError` | （无对应） | 不支持 | freegraph 自创的统一基类——上游三个错误分属 `Exception` / `RecursionError` / `GraphBubbleUp` 三棵互不相干的继承树，无法只捕获一个基类兜住全部内核错误 |
| `InvalidUpdateError` | `langgraph.errors.InvalidUpdateError` | 部分等价 | 同名、同触发条件；freegraph 额外暴露 `.invalid_keys`（上游只有消息字符串） |
| `GraphRecursionError` | `langgraph.errors.GraphRecursionError` | 部分等价 | 同名、同触发条件；freegraph 额外暴露 `.recursion_limit` / `.current_step`（上游只有消息字符串） |
| `GraphInterrupt` | `langgraph.errors.GraphInterrupt` | 行为等价 | 同名、同触发条件；`.payload` 是**中断序列**（**上游同款** · 2026-11-12 上游对齐 P3 · 上游 `langgraph/errors.py:102-107`），异常实参 `args[0]` 即该序列（上游同款）；元素为 `Interrupt`（带 `.value` / `.id` · 契约 C17）；两者均可被 `except Exception` 捕获 |
| `Interrupt` | `langgraph.types.Interrupt` | 部分等价 | `.value` / `.id` **同名同义** ⇒ 契约 C17 的「元素须带 `.value` 与 `.id`」有了**类型载体**；`.id` 的**自动生成**归 **B10F1**（上游按 checkpoint 命名空间派生）——⚠️ **载体已对齐（B1F1 2026-12-03）**：非 frozen `@dataclass(init=False, slots=True)`、`id="placeholder-id"`、`from_ns` / `interrupt_id`；摘要用 blake2b-128（上游 xxh3_128 ⇒ **DIFF · 非更严**）；上游 deprecated `ns` 不承载；上游来源 `langgraph/types.py:575-620`（核实环境 `langgraph 1.2.11`） |
| `PregelTask` | `langgraph.types.PregelTask` | 部分等价 | 七字段**同名同义**（`id` / `name` / `path` / `error` / `interrupts` / `state` / `result`）——⚠️ **载体已对齐（B1F1 2026-12-03）**：本版为 **`NamedTuple`**（可**位置构造** / 下标 / 解包）、`path` 必填；`state` 用自有 `RunConfig`（上游 `RunnableConfig`）⇒ 仍「部分等价」；上游来源 `langgraph/types.py:637-646`（核实环境 `langgraph 1.2.11`） |
| `StateUpdate` | `langgraph.types.StateUpdate` | 行为等价 | 三字段**同名同序同缺省**（`values: StateDict 或 None` / `as_node: str 或 None = None` / `task_id: str 或 None = None` · 上游 `langgraph/types.py:631-634` 逐字同款 · **2026-12-11 B16F1 增量** · Q2=A · T-1）；**`NamedTuple`**（可位置构造 / 下标 / 解包 · 3 元序列结构兼容）；`bulk_update_state` 内层条目载体（委托关系冻结 `update_state ≡ bulk_update_state(config, [[StateUpdate(...)]])` · 上游 `main.py:2526`）；`values=None` **仅**与 `as_node=END` 搭配（FR-030）；门面**不**转出（`REMOVE_ALL_MESSAGES` 先例 · 门面 10 不变）；核实环境 `langgraph 1.2.11` |
| `StreamWriter` | `langgraph.types.StreamWriter` | 行为等价 | **上游同款**（B8F2）：`Callable[[Any], None]` 类型别名（上游 `langgraph/types.py:138`）；由 `get_stream_writer()` 取得 · 无流时 no-op · 节点签名声明 `writer` 时按关键字注入 |
| `NodeFunc` | 无上游对应（自由设计） | 不支持 | 契约条目 **C5 / C6**（节点函数签名 / 节点返回值合并）——上游以普通 `dict` 调用节点函数，**无同名协议类**；返回**形态**已冻结（部分状态字典 / 命令原语 / **命令列表** / **`Send` / `list[Send]` / `tuple[Send, ...]`** / 空值），逐 key 归约语义**已落地**（B4F1 / B5F1）——**`Command` 的运行期语义已落地**（B9F1 · **命令列表**形态与上游 `ToolNode` 自身即用的形态同款） **无上游同名协议**（C5 / C6）；返回形态含**命令列表**与 `Send` / `list[Send]` / `tuple[Send, ...]`；⚠️ **本版更宽松**：节点返回**纯 `list[dict]`**（不含 `Command`）本版**接受**（上游仅在列表**含 `Command`** 时才走命令分支 ⇒ 纯 `list[dict]` 上游抛 `InvalidUpdateError`） |
| `Checkpointer` | `langgraph.checkpoint.base.BaseCheckpointSaver` | 行为等价 | **十三**方法的**方法名逐字对齐**（**上游同款** · 由六增八（P3 · `delete_for_runs` / `copy_thread` 在**上游是必须实现**的）· **由八增十三（2026-12-04 B2F1 增量 · spec FR-202**：`config_specs` / `get` / `prune` / `get_delta_channel_history` / `with_allowlist`）⇒ **上游形状的 saver 直接满足本协议**）；⚠️ **参数名**：原八法中 4 个逐字对齐（`get_tuple(config)` / `delete_thread(thread_id)` / `delete_for_runs(run_ids)` / `copy_thread(source_thread_id, target_thread_id)`）、4 个以 `*args, **kwargs` 承接（`list` / `put` / `put_writes` / `get_next_version`）；**新增五法的方法名 + 关键参数名逐字对齐上游**（`config_specs` 为 **property**）⇒ 上游形状**仍满足**；freegraph **纯抽象、无默认实现**，上游是带实现的基类（**MemorySaver 的十三法真实现已由 2026-12-07 B14F1 增量交付**——无一 stub · X-09 自研登记；`SqliteSaver` 仍为过渡 stub——`config_specs` 按上游缺省返回 `[]`（2026-12-06 CI 修复 · research D-26 补记）· 其余显式 `NotImplementedError` · 真实现归 B15F1）；**未含**上游的**异步变体**——async 契约签名归 **B30F1**（v1 · 串行第 29 步 · 旧「v1 无 async」措辞作废重读）；**返回类型已由 2026-12-07 B14F1 增量收紧**（裁定 17 · `get_tuple`/`list` 以 L1 私有形状镜像 `CheckpointTupleShape` 承载——TYPE_CHECKING 方案与 G25 门禁不相容 · 沙箱实测订正）；上游来源 `langgraph/checkpoint/base/__init__.py:262`（`get_tuple`）/ `:277`（`list`）/ `:301`（`put`）/ `:324`（`put_writes`）/ `:344`（`delete_thread`）/ `:355`（`delete_for_runs`）/ `:374`（`copy_thread`）/ `:721`（`get_next_version`）/ `:241`（`config_specs` · `@property`）/ `:250`（`get`）/ `:398`（`prune`）/ `:607`（`get_delta_channel_history`）/ `:742`（`with_allowlist`）（核实环境 `langgraph 1.2.11` · **行号经 2026-12-07 重测订正** · 见「证据与来源」） |
| `TraceSink` | 无上游对应（自由设计） | 不支持 | 契约条目 **C23 / C24**（可观测挂钩 / 当前 span 上下文）——上游**无 span 推送协议**，其 `callbacks` / `tracers` 是**非同名**物 |
| `Store` | `langgraph.store.base.BaseStore` | 行为等价 | 六方法与**参数名**逐字镜像上游（`search` 的 `namespace_prefix` 是位置参数、`list_namespaces` 的 `prefix` 是关键字参数——上游的这个命名分歧**照抄不统一**）；**命名空间类型收紧为 `tuple[str, ...]`**（**上游同款** · 2026-11-12 上游对齐 P3 · 上游 `langgraph/store/base/__init__.py:311` 的 `NamespacePath`）⇒ **上游形状的 store 直接满足本协议**；**未含**上游的**异步变体**（v1 无 async）；`batch` 操作归 **B31F1（v1）**；上游来源 `langgraph/store/base/__init__.py:733`（`batch`）/ `:756`（`get`）/ `:779`（`search`）/ `:856`（`put`）/ `:937`（`delete`）/ `:946`（`list_namespaces`） |
| `CompiledGraph` | `langgraph.pregel.Pregel` | 部分等价 | **七**方法的**返回类别**与**参数名（占位名）**已对齐（`invoke` → 完整状态字典 / `stream` → `dict[str, Any]` 事件迭代器 / `get_state` 查不到返回空值）——⚠️ **2026-12-10 B8F2 增量（拆分而不删）**：六 → **七**（+`stream_events` · 只承载 v3 · 见 `GraphRunStream` 行；原「六方法」= B2F1 时点历史口径）；**`stream` 已交付**（B8F2 · 七种 mode · 四键信封 · `custom` 轮末批量 X-6）· **`get_state` / `get_state_history` 已交付**（B15F1 · 上游 **next-tasks** 语义 · 历史按 `checkpoint_id` 倒序 · `checkpoints` 档已接线）· **`update_state` / 时间旅行已交付**（B16F1 · `update_state` 返回 `RunConfig` · `invoke(None, snapshot.config)` 重放 · 分叉不污染原历史）；上游来源 `langgraph/pregel/main.py:3783`（`invoke`）/ `:2655`（`stream`）/ `:845`（`get_graph`）/ `:1392`（`get_state`）/ `:1480`（`get_state_history`）/ `:2515`（`update_state`） **Y-02**：`get_state` 无快照返回 `None` vs 上游空 `StateSnapshot` = **DIFF**（B15F1 P-02 / X-01）；`update_state` 无 `task_id` / 时间旅行线性重放 = **v1 能力边界**（非「更严」· B16F1）；**`invoke` 键集 = 有值 key 集**（无值 key **省略** · 上游同款 · 2026-12-09 裁定 19 翻转 ⇒ **X-1 退役** · 原「全 schema key 集 + STRICTER + 禁回喂」表述为历史口径 · 拆分而不删）· **返回值可安全回喂**（省略无值 key ⇒ 回喂不注入 `None` · 上游实测 E-5 同款 · FR-112）；`get_state_history` 在**无 checkpointer** 时的失败信号**类型同款**（`ValueError`）· **文案不同**。 ⚠️ **2026-12-04 B2F1 增量（spec FR-204）**：`stream` 增 `version=` / `subgraphs=`、`get_state` 增 `subgraphs=`、`update_state` 增 `task_id=`——三组 **additive 关键字参数**签名已冻结（上游同款 · `pregel/main.py:2655,1392,2515`）；运行期传**非缺省值显式 `NotImplementedError`** 指向 owner（B8F2 / B15F1+B27F1 / B16F1 · research D-27）——`update_state` 的 `task_id` **v1 能力边界仍在**（行为归 B16F1），失败信号由裸 `TypeError` 升级为显式失败。 ⚠️ **2026-12-10 B8F2 增量销账（FR-038 / FR-039 · 拆分而不删）**：`stream` 的 `version=` / `subgraphs=`「显式失败」**已销账**——两者已交付真实行为（v2 统一信封 E-19 · `subgraphs=True` 二元元组 · 裁定 13 · v1 缺省路径零回归 FR-042）；`stream_events` 方法已落地（只承载 v3 · 缺省 `"v3"` · X-7 DIFF）；**仍为显式失败**：`get_state(subgraphs=)`（→ B15F1+B27F1）与 `update_state(task_id=)`（→ B16F1 · v1 能力边界仍在）。 ⚠️ **2026-12-11 B16F1 增量销账（拆分而不删）**：`update_state(task_id=)` **已销账**——真实行为已交付（不透明 `str` 归属键 + `_freegraph_task_writes` 归属标记 · FR-027 · 非 `str` 非 `None` ⇒ `TypeError` D-169）；方法集**七 → 八**（+`bulk_update_state` · 上游 `main.py:1590` 同款 · 外层 superstep 顺序链 + 内层同轮多条目 + 静态预校验整批先于循环 · T-2）；`StateUpdate` 入契约层（30 → 31 · T-1 · 见其行）；上行「v1 能力边界仍在」/「七方法」为 B2F1 / B8F2 时点**历史口径**；**仍为显式失败**：`get_state(subgraphs=)`（→ B15F1+B27F1）。 |
| `Graph` | `langchain_core.runnables.graph.Graph` | 部分等价 | **同名但自有实现**——不复用、不复制上游代码；freegraph 的节点 / 边集合是**不可变元组**（上游是 `dict[str, Node]` / `list[Edge]`）；**B22F1 起**提供 `draw_mermaid()`（纯本地、零出站）· **渲染 `Node.metadata`**（**上游同款** · `graph_mermaid.py:183-188` · 多行用 `<br/>` ⇒ **更严** · 2026-11-26 上游对齐 P4）——`defer` / `__interrupt` 标记与用户自定义 metadata **都会上图**；**B23F1 起**提供 `draw_mermaid_png()`（v1 固定示意图标占位 PNG，零出站、离线不阻断）；上游来源 `langchain_core/runnables/graph.py:258` **v1.0 PNG = 合法占位图（非真实图形渲染）**；**v2.0 `[png]` 真实渲染升级路径**（B23F1 D-3 / FR-018）。 |
| `Node` | `langchain_core.runnables.graph.Node` | 部分等价 | **同名但自有实现**；freegraph 的 `name` 缺省**归一为 `id`**（构造后恒为字符串）、`metadata` 是纯映射（上游 `Node.data` 装的是可调用对象 / pydantic 对象）——⚠️ **`Node.id` 是「图路由键」**（用户起的节点名，**必须人类可读**，因为要写进 `add_edge`），**不是 UUID 机器身份**：上游 `langchain_core` 的 `Graph.add_node(data)` 在 `id` 省略时**自动生成 `uuid4().hex`**（`graph.py:310-316`）并让 `name` 从 `data` 派生（`node_data_str` · `:183-200`），但**上游 LangGraph 的导出节点 `id` 同样是用户节点名**（`langgraph/pregel/_draw.py:231` 把节点名当 `id` 传入 ⇒ `node_data_str` 对非 UUID 返回 `id`）⇒ **本版 `id == name == 节点名` 与上游 LangGraph 逐字同构**（`Edge.source` / `Edge.target` 亦同：装的是节点名，不是 UUID）；上游来源 `langchain_core/runnables/graph.py:98` |
| `Edge` | `langchain_core.runnables.graph.Edge` | 部分等价 | **同名但自有实现**；**四字段同名同序**对齐上游（`langchain_core/runnables/graph.py:71` / `:73` / `:75` / `:77`）——本版第四字段**与上游同槽位同名** `data`（**上游同款命名** · 2026-11-26 上游对齐 P4 · 原名 `condition`）· **仅类型收窄**（上游 `Stringifiable` 或 `None` ⇒ 本版 `str` 或 `None`）⇒ **DIFF（类型收窄 · 非更严）**——⚠️ **上游的宽类型是「通用关联载荷槽」的产物，不是「条件对象必需」**：① `langchain_core` 的 **13 处 `add_edge` 调用点无一处传 `data`** ⇒ 该字段**上游自身从未使用**（`data` 恒 `None`）；② **可执行条件在上游不住在 `Edge` 里**（langchain-core 放 `Branch.condition` · LangGraph 放 `StateGraph` 的路由表 + `branch:to:` 通道）；③ **LangGraph 导出时装的是标签字符串**（`langgraph/pregel/_draw.py:243` ⇒ `data=label`）⇒ ⇒ 本版 `str 或 None` **不是能力缺口**，而是**与上游实际用法同构的收窄**（且是纯数据纪律 **G13** 的硬要求：`Stringifiable` 装得下对象引用）；freegraph 显式**不可哈希**（上游是 `NamedTuple` ⇒ **可哈希**）；上游来源 `langchain_core/runnables/graph.py:68` |
| `Span` | 无上游对应（自由设计） | 不支持 | 契约条目 **C23 / C24**（可观测挂钩 / 当前 span 上下文）· 数据格式 **DF4**——11 字段、**必读四项** `thread_id` / `run_id` / `node` / `checkpoint_id`（其中 `thread_id` / `checkpoint_id` **可空**）；上游的近似物是 LangSmith 的 `RunTree`（**非同名**物） |
| `TraceQuery` | 无上游对应（自由设计） | 不支持 | 契约条目 **C27**（本地 trace 存储与查询）——5 字段全可空、可组合，全空 = 取全部；freegraph 自有的本地 trace 查询契约 |
| `StateGraph` | `langgraph.graph.StateGraph` | 部分等价 | **参数名与关键字逐字对齐上游**（**上游同款** · 2026-11-12 上游对齐 P3）：构造 `state_schema` / `context_schema` / `input_schema` / `output_schema` · `add_node(node, action=None, *, defer=False, metadata=None, destinations=None)`（含**单 callable** 形态 `add_node(fn)`）· `add_edge(start_key, end_key)` · `add_conditional_edges(source, path, path_map=None)` · `compile(checkpointer=None, *, cache, store, interrupt_before, interrupt_after, debug, name, transformers)`——⚠️ `add_node` 的关键字集**是上游的子集**（上游另有 `input_schema` / `retry_policy` / `cache_policy` / `error_handler` / `timeout` / `trace_policy`）⇒ 上游形状的调用在本版 **`TypeError`** = **DIFF（能力缺口）**；⚠️ ~~**`defer=True` 在 v1 只接受并记录、运行期语义不兑现**（上游的「全图静默后执行一次」= 全局 finalizer 归 **B28F1（v1）** · 立项书 §4.6 的 v2 取消裁定）⇒ **`warnings.warn`**（MUST NOT 静默）~~ ✅ **2026-12-12 已销账（B28F1 已交付）**：`defer=True` 运行期语义**已兑现**（全局静默门 · 版本门接线 · 发起者拍板选项 A · COMPAT 串行步 16）· **`warnings.warn` 已移除**（兑现后告警即误导）· 关键字与 `get_graph()` 的 `metadata["defer"]` 标记**保留不变**（上游 `_draw.py:223-224` 同款）· B6F1 **X-7** / B7F4 **X-03** 已同步销账（原文保留为历史 · 拆分而不删 · 详见 `specs/b28f1-defer-global-finalizer/`）；六个上游同名构建方法：**`validate` 已交付** · **`set_entry_point` / `set_conditional_entry_point` / `set_finish_point` 已交付**（**上游同款一行糖**：分别 ≡ `add_edge(START, key)` / `add_conditional_edges(START, path, path_map)` / `add_edge(key, END)` · 2026-11-26 上游对齐 P4）· **`add_sequence` / `set_node_defaults` 仍为同名桩**（`raise NotImplementedError("本版本不交付 · 另行立项")` ⇒ **能力缺口** · **不属「更严」**；后者是因上游设的 `retry_policy` / `cache_policy` / `error_handler` / `timeout` 这些**节点策略在本版不存在**）· **构建器已交付（B6F1）；`compile` 已交付（B7F2）；`invoke` 已交付（B7F3）；**条件边路由求值已交付（B8F1）** —— 路由函数在源节点任务**成功落回**后被求值（**fresh 读**：看到「当前值 + 本节点本次写入」）、`path_map` 支持 **list / dict / `None`** 三形态、返回 `END` 终止整张图、返回序列 ⇒ 多目标同轮并行、返回 `Send` ⇒ 复用 **B11F1** 的 fan-out 构造器；上游来源 `langgraph/graph/state.py:131`（类本体）/ `:216-224`（构造）/ `:667-682`（`add_node`）/ `:928`（`add_edge`）/ `:982-989`（`add_conditional_edges`）/ `:1032-1077`（`add_sequence`）/ `:1079` · `:1092` · `:1116` · `:1129-1175` · `:272-335` / `:1177-1188`（`compile`） **H-4 / B13F1**：`interrupt_before` / `interrupt_after` 关键字与 `recursion_limit` 的 dict 载体均已交付。⚠️ **2026-12-13 B29F1 销账**（N-4 · 拆分而不删）：`add_node` 六关键字（`input_schema` / `retry_policy` / `cache_policy` / `error_handler` / `timeout` / `trace_policy` + 废弃别名 `retry=` / `input=` ⇒ warning + 映射）与 `add_sequence` / `set_node_defaults` 两桩**已交付**（能力缺口 → 已交付 · T013/T035/T036 · 差分 D-17…D-21 判词 SAME · 详见 `specs/b29f1-node-policies/`）。 |
| `START` | `langgraph.constants.START` | 行为等价 | 值与语义均一致（`'__start__'`）；上游来源 `langgraph/constants.py:30`（核实环境 `langgraph 1.2.11`） |
| `END` | `langgraph.constants.END` | 行为等价 | 值与语义均一致（`'__end__'`）；上游来源 `langgraph/constants.py:28`（核实环境 `langgraph 1.2.11`） |
| `Send` | `langgraph.types.Send` | 部分等价 | 形状等价（`node` / `arg` / `timeout`）；**可变 + 可哈希**（上游同款 · B1F1 2026-12-03）；**fan-out 行为已落地**（B11F1 · `Command.goto` 可装 `Send` · 类型定义在 L1）；**fan-out 导出描述符契约已登记**（B11F1 · 5 键 + 可选 `producer_node`；实现待 T097/T098）；上游来源 `langgraph/types.py:704`（核实环境 `langgraph 1.2.11`） **Y-03 已撤销**（B1F1 2026-12-03：`Send` 可变 / 可哈希 / `timeout`）；**运行期语义已落地**（B11F1 fan-out）；**`Send` 类型定义住 L1**（`freegraph/contracts/types.py`）；`timeout` 由 `TimeoutPolicy.coerce` 归一（执行归 B29F1）；上游**可哈希**（`types.py:778`）/ 本版**可哈希**。⚠️ **2026-12-13 GAP-1 销账**（N-5 · 拆分而不删）：B29F1 T046 已兑现**拒绝面** —— 生效 timeout（Send > 节点解析 · 上游 `_algo.py:1104`）非 None ⇒ 运行期安全网 `ValueError`（文案逐字 · 上游 `_retry.py:580-583` 对位 · 先于重试循环）；**计时 / 取消**面仍归 **B30F1**（native-async · X-03 留档）。 |
| `TimeoutPolicy` | `langgraph.types.TimeoutPolicy` | 部分等价 | 超时策略载体（`run_timeout` / `idle_timeout` / `refresh_on`）；**上游同款**（`langgraph/types.py:452-513`）；`coerce` 把 `timedelta` 归一为 float 秒；**超时执行归 B29F1**（B1F1 只交付载体）；**B11F1 导出引用**：fan-out 描述符的 `timeout` 字段原样携带该策略（执行仍归 B29F1）。⚠️ **2026-12-13 GAP-1 销账**（N-5 · 拆分而不删）：B29F1 T046 **拒绝面已兑现**（运行期安全网 `ValueError` · `Send.timeout` 落 sync 目标 ⇒ 立即拒 · 先于重试）；**计时 / 取消**仍归 **B30F1**。 |
| `get_stream_writer` | `langgraph.config.get_stream_writer` | 行为等价 | **上游同名函数**（B8F2）：返回当前 `StreamWriter`；无流时为 no-op；上游来源 `langgraph/config.py:126` |
| `interrupt` | `langgraph.types.interrupt` | 部分等价 | 形状等价（`value`，**位置或关键字**皆可）；**中断 / 恢复行为已落地**（B10F1）—— 节点内首次调用抛 `GraphInterrupt`（载荷 = **1-元组**）· 恢复时**返回** resume 值（**从节点起点重跑** · **不**保存局部变量）· **恢复 MUST 挂 checkpointer**（未挂 ⇒ `InterruptError`，**不**静默降级）；⚠️ **失败信号**的**类型**与上游不同（上游内置 `RuntimeError` ⇒ freegraph `InterruptError` · 属内核异常族 · **消息要点**逐字同款）⇒ **`.id` 的摘要算法**不同（上游 `xxh3_128` ⇒ freegraph 标准库 `blake2b-128` · **同长 32 位十六进制** ⇒ **零第三方依赖**）；上游来源 `langgraph/types.py:851`（核实环境 `langgraph 1.2.11`） |
| `MessagesState` | `langgraph.graph.MessagesState` | 行为等价 | **上游同款**（B2F2 增量 · 2026-12-06 已交付）：`messages: Annotated[list[Message], add_messages]`（上游 `langgraph/graph/message.py:372-373` · 核实环境 `langgraph 1.2.11`）——**C1 预置样例**（C1 判据不变）；差异 = **`typing.TypedDict`**（上游 `typing_extensions`）+ 元素类型为 **freegraph 内置载体 `Message`**（上游 `AnyMessage` 是 langchain_core 类联合 · 零依赖红线不可照抄其硬 import `message.py:14-22` ⇒ **鸭子兼容**：用户环境 langchain 消息对象原样流转）· 注解**静态可解析**（**R2 裁决**：`add_messages` 同模块 `contracts/message.py` · 上游单模块镜像 · 追认见 `harness/verification/B2F2/manual-verification.md` §7.2）· 天然落在 B4F1 接受面（`runtime/schema.py:259` · schema 侧零改动） |
| `add_messages` | `langgraph.graph.add_messages` | 部分等价 | **上游同款**（B2F2 增量已交付 · 上游 `langgraph/graph/message.py:61,187-244` · 核实环境 `langgraph 1.2.11`）：语义 ①–⑤ **逐字一致**（append-only / 同 id 替换含撤销删除标记 / **怪癖③：无 id 就地赋裸 `uuid4`（突变用户原对象 · 照抄不修正）** / 单个 Message coerce / `RemoveMessage` + `REMOVE_ALL_MESSAGES` 删除含**未知 id `ValueError` 文案逐字**）——差分判词 **SAME×7**（`tests/differential/test_b2f2_messages_parity.py`）；**DIFF×3（能力缺位 · 零依赖红线）**：⑥ `format=` 关键字不支持（上游 `:236-237,376-378` 自身要求另装 langchain-core ⇒ 显式 `TypeError` fail-fast）+ 包装器 curry 不照抄（上游 `:41-58` `partial` 分支是 `format` 预绑定载体 ⇒ 零/单参原生 `TypeError`）+ 消息样表示（dict / 元组）不照抄（上游 `:193-201` ⇒ 显式 `TypeError` · 判词 **DIFF**——上游接受 dict 是成功路径 ⇒ 非「更严」）；签名冻结**两参** `add_messages(left, right)`（参数名上游逐字）；**语义关系登记（增量 Q4）**：demo `target.py:78-79` 的 `operator.add` = **教学用最小归约器**（纯 append · 二元性判据的验收载体）——与本行**并存不冲突**（`operator.add` 仍可用 · C2 契约不变）· **MUST NOT** 把 `operator.add` 读作上游同款 |
| `Message` | （无上游对应 / 自由设计） | 不支持 | 消息载体**鸭子协议**（只声明 `id`（`str` 或 `None`）· 增量 Q1 / D-24 · 契约条目 = 增量 Q1）——上游对位 `AnyMessage` 是 langchain_core **类联合**（零依赖红线不可照抄）；运行期**不强制**（非 `runtime_checkable`）· 类型检查交给用户 IDE / mypy |
| `RemoveMessage` | `langchain_core.messages.RemoveMessage` | 部分等价 | **最小载体**：单字段 `id: str`（上游为 pydantic `BaseModel` 子类 6 字段 · 落位 `langchain_core.messages.modifier`（freegraph 侧引用锚点：上游 `langgraph/graph/message.py:19` 硬 import）· 实测）——其余 5 字段均有缺省且不参与判定；`frozen` + `kw_only` + **显式不可哈希**（上游 `BaseModel` 默认不可哈希 · 实测同构）；构造 `RemoveMessage(id="1")` / `RemoveMessage(id=REMOVE_ALL_MESSAGES)`；删除判定 = isinstance 主判 + **名字级鸭子**辅判（langchain 载体鸭子放行并享受删除语义 · D-25 · 误报边界实施轮差分钉死） |
| `REMOVE_ALL_MESSAGES` | `langgraph.graph.message.REMOVE_ALL_MESSAGES` | 行为等价 | 值 `"__remove_all__"` **逐字一致**（上游 `langgraph/graph/message.py:38` · 核实环境 `langgraph 1.2.11`）；模块级常量（上游 message 模块 `__all__` 含它 `:33` · **图门面 `__all__` 不含** ⇒ freegraph 公开出口 = 契约层公开面 · 增量 Q5 / D-26 · `add_messages` 则**门面专属出口**（R2）） |
| `Runtime` | `langgraph.runtime.Runtime` | 部分等价 | **B7F3 增量（2026-12-09）· 上游同款**：5 访问器**同名同义**（`context` / `store` / `stream_writer` / `previous` / `execution_info` · 上游 `langgraph/runtime.py:125` · docstring 承诺 5 访问器 `:126-131` · U-1）；frozen + slots + kw_only 上游同款；⚠️ `heartbeat` / `server_info` / `control` **不交付**（X-7 · DIFF 能力边界 · 平台向 /「付费专用」字段 `runtime.py:230-233` · 全免费宗旨 · 裁定 18）；`store` 恒 `None`（B17 已砍 · 形状兼容 · FR-104）· `previous` 恒 `None`（上游 functional API 专用 · U-3 · 两侧同款）· 核实环境 `langgraph 1.2.11` |
| `ExecutionInfo` | `langgraph.runtime.ExecutionInfo` | 部分等价 | **B7F3 增量（2026-12-09）**：七字段**同名**（上游 `langgraph/runtime.py:27-52` · frozen + slots 同款 · U-5）；类型适配 = 载体驱动（`task_id: int`——freegraph `TaskId` = int · 上游为 `str`；`checkpoint_id` 可 `None` = 未挂 checkpointer）；`run_id` 恒 `None`（L-2 → B16F1）· `node_attempt` 常量 `1`（L-3）· `checkpoint_ns` 常量 `""`（L-1 → B27F1）· 核实环境 `langgraph 1.2.11` ⚠️ **2026-12-11 B16F1 增量销账（拆分而不删）**：`run_id` 已**真实填充**（L-2 兑现 · FR-032）= stream 层 per-call 自生成 run_id（同源单 join 键 · 裁定 13 · 无 run 上下文 ⇒ `None` 键在）；`RunConfig.run_id` 维持忽略（X-07 · B2F1 D11 承继）；上行「恒 `None`（L-2 → B16F1）」为 B7F3 时点历史口径 |
| `GraphRunStream` | `langgraph.stream.run_stream.GraphRunStream` | 部分等价 | **B8F2 增量（2026-12-10）· 上游同款命名**（`stream_events(version="v3")` 的返回投影 · 上游 `langgraph/stream/run_stream.py:37`（`@beta` `:36` · X-7））；**投影面是冻结的契约面**（`.output` / `.values` / `.messages` / `.interrupts` / `.interrupted` / `.subgraphs` / `.extensions` 同名同义 · 内容照抄上游 + 形态去版本 baggage · 原则 XII · 裁定 12）；调用方驱动泵（无后台线程 · 惰性 · 上游同款）· 迭代器投影单消费者；⚠️ 能力边界：`.messages` 恒空（FR-018 · 无 LLM 源）· `.subgraphs` 恒空（B27F1 承接）；⚠️ 原始迭代 = **v2 统一信封**（freegraph 自有载体 · 与上游 v3 wire 协议不同 · 投影面才是同款契约面）；⚠️ `stream_events` **只承载 v3**（缺省 `"v3"` · 上游三态 v1/v2/v3 · X-7 DIFF · 见 `CompiledGraph` 行）；beta 警告 = `GraphRunStreamBetaWarning`（freegraph 自有 · 私有 · MUST NOT import langchain-core）· 核实环境 `langgraph 1.2.11` |
| `RetryPolicy` | `langgraph.types.RetryPolicy` | 行为等价 | **上游同款**（B29F1 · 2026-12-12）：**NamedTuple** 六字段同名同序同缺省逐字（`initial_interval=0.5` / `backoff_factor=2.0` / `max_interval=128.0` / `max_attempts=3` / `jitter=True` / `retry_on=default_retry_on` · 上游 `types.py:418-437`）；NamedTuple 怪癖照抄（本身即 `Sequence` · 归一在搬运层 `_build_spec`）· 载体零逻辑 · 核实环境 `langgraph 1.2.11` |
| `default_retry_on` | `langgraph._internal._retry.default_retry_on`（`langgraph.types` 公开导出） | 部分等价 | 判定面上游同款（`ConnectionError` ⇒ True · httpx `HTTPStatusError` 5xx ⇒ True · requests `HTTPError` 5xx ⇒ True（无 response ⇒ True）· 排除清单 12 类 ⇒ False · 其余 ⇒ True · 上游 `_internal/_retry.py:1-28`）；**X-01 零依赖鸭子降级**：上游函数顶部硬 import httpx/requests（缺库 ⇒ `ImportError`）⇒ 本版 **零 import MRO 类名鸭子**（G2 第三方档硬约束 · 装库环境含子类判定与上游逐字一致 · 缺库环境分支恒 dead 不炸 = 更确定口径 · 自研区 ①② 登记 · spec 偏离登记 X-01）· 核实环境 `langgraph 1.2.11` |
| `CachePolicy` | `langgraph.types.CachePolicy` | 行为等价 | **上游同款**（B29F1）：frozen dataclass（kw_only + slots · `Generic[KeyFuncT]` 对位）· `key_func` 缺省 `default_cache_key`（私有模块 `contracts/_cache_key.py` · pickle protocol 5 + `_freeze` 深度 10 **逐字** · 不进 `__all__` · 上游 `_internal` 面对位）/ `ttl=None` 永不过期（上游 `types.py:521-530`）；⚠️ 键序面怪癖照抄（`_freeze` 的 `isinstance(obj, Hashable)` 为类级判定 ⇒ positional dict 序敏感 · kwargs / 直接冻结序无关 · 2026-12-12 双跑实测与上游逐字节一致 · MUST NOT「修正」） |
| `TracePolicy` | `langgraph.types.TracePolicy` | 行为等价 | **上游同款**（B29F1）：frozen dataclass · `process_inputs` / `process_outputs` 缺省 `None` · 只变换节点自身 run 的记录（span 记录层挂钩 · B18F1 契约本体零改动）· 收原始输入输出值（非归一化 kwargs）· **明文非脱敏**（"Not intended to redact secrets" 逐字 · freegraph MUST NOT 加脱敏语义）· 上游 `types.py:533-560` |
| `omit_payload` | `langgraph.types.omit_payload` | 行为等价 | **上游同款**（B29F1）：`TracePolicy` 辅助 —— 记录空载荷（返回 `{}`）整体丢弃值 · 保留 span 与时序 · 上游 `types.py:561-569` 逐字 |
| `NodeError` | `langgraph.errors.NodeError` | 行为等价 | **上游同款**（B29F1）：frozen dataclass 两字段 `node` / `error` · handler **类型注解注入**（同 `runtime: Runtime` 模式 · 上游 `_algo.py:1236-1238` `CONFIG_KEY_NODE_ERROR` 对位 · freegraph = contextvar + 签名注入）；落点差异登记 = 本版 `contracts/types.py`（types 载体 / errors 异常族版图 · `NodeError` 非异常 · 语义面逐字）· 上游 `errors.py:148-166` |
| `NodeTimeoutError` | `langgraph.errors.NodeTimeoutError` | 部分等价 | 同名、六字段同名同义（`node` / `timeout` / `run_timeout` / `idle_timeout` / `elapsed` / `kind`）+ idle/run 双消息模板**逐字**（上游 `errors.py:190-237`）；**怪癖照抄**：不继承内置 `TimeoutError`（其为 `OSError` 子类 ⇒ 会被 `default_retry_on` 排除 ⇒ 本类默认可重试）· 继承 `FreegraphError`（内核异常族兜住承诺）· 不双继承 `ValueError`；⚠️ **本 feature 交付载体不抛**（计时强制 = async 路径 · B30F1 承接 · 候选 ④ 裁决 A）· sync 拒绝 / 安全网抛内置 `ValueError`（文案逐字 · `_internal/_timeout.py:7-27`） |

## 18 项覆盖表

> Q3 §3.4 的 18 个 `target.py` API 元素；编号与义务以 Q3 为唯一权威。

| # | target.py API 元素 | 上游是否直接提供 | freegraph 处置 | 等价程度 | 证据 |
|---|---|---|---|---|---|
| 1 | `from freegraph.graph import StateGraph, START, END` | ✅ | 同名导出（`START='__start__'` / `END='__end__'`） | 行为等价 | Q3 §3.4 #1 |
| 2 | `StateGraph(MessagesState)` | ✅ | 只传 schema 一个位置参数 · **2026-12-06 起可直接使用导出的 `MessagesState`**（`freegraph.graph` · 增量已交付） | 行为等价 | Q3 §3.4 #2 · B2F2 增量 |
| 3 | `add_node(name, fn)` | ✅ | 位置参数 `(str, Callable)` | 行为等价 | Q3 §3.4 #3 |
| 4 | `add_edge(src, dst)` | ✅ | `(str \| list[str], str)` · 链式返回 · **多源汇合边支持（H-1）** | 行为等价 | Q3 §3.4 #4 · B7F4 D-6 |
| 5 | `add_conditional_edges(src, path_fn, path_map)` | ✅ | `path_map` 支持 list / dict / `None` | 行为等价 | Q3 §3.4 #5 · B8F1 |
| 6 | `compile()` | ✅ | 无参可调用；另接受 `interrupt_before` / `interrupt_after` 等上游关键字（H-4） | 行为等价 | Q3 §3.4 #6 · B13F1 D-8 |
| 7 | `compiled.invoke({"messages": [...]})` | ✅ | 返回**完整状态** dict | 行为等价 | Q3 §3.4 #7 |
| 8 | `Annotated[list[AnyMessage], operator.add]` 归约器 | ✅ | 二元 reducer `(a,b)->c` | 行为等价 | Q3 §3.4 #8 |
| 9 | `state.get('llm_calls', 0)` | ✅ | 节点入参是**普通 dict** | 行为等价 | Q3 §3.4 #9 |
| 10 | 节点返回**部分** state 的合并规则 | ✅ | 有 reducer 则归约；无 reducer 则覆盖 | 行为等价 | Q3 §3.4 #10 |
| 11 | `state["messages"][-1].tool_calls` | ✅ | 鸭子类型读取；freegraph 不需要懂消息类型 | 行为等价 | Q3 §3.4 #11 |
| 12 | `if last_message.tool_calls:` 真值判定 | ✅ | 空 list ⇒ falsy（鸭子类型） | 行为等价 | Q3 §3.4 #12 |
| 13 | `get_graph(xray=True).draw_mermaid_png()` | ✅ | 方法名同名；**v1.0 占位 PNG**（合法可展示字节、零出站、离线不阻断）；v2.0 `[png]` 真实渲染（DIFF 已登记 · X-01） | 部分等价 | Q3 §3.4 #13 · B23F1 D-3 |
| 14 | `display(Image(...))` | ❌（IPython，脚本自身） | 不属 freegraph 范围；不阻断脚本（原样承载 · 不属范围） | 行为等价 | Q3 §3.4 #14 |
| 15 | `init_chat_model(...)` | ❌（`langchain` 层） | 不属 freegraph 范围（归 freechain；原样承载 · 不属范围） | 行为等价 | Q3 §3.4 #15 |
| 16 | `@tool` / `tool.name` / `tool.invoke` | ❌（`langchain` 层） | freegraph 仅原样承载工具对象（鸭子类型），不做类型转换（原样承载 · 不属范围） | 行为等价 | Q3 §3.4 #16 |
| 17 | `tool.invoke(tool_call["args"])` | ❌（脚本自身逻辑） | 不属 freegraph 范围（原样承载 · 不属范围） | 行为等价 | Q3 §3.4 #17 |
| 18 | `ToolMessage(...)` | ❌（`langchain.messages`） | freegraph 原样流转该对象，不做类型转换（原样承载 · 不属范围） | 行为等价 | Q3 §3.4 #18 |

## 下游承接行

> 本段行**不参与**机读段的符号集合判据；下游行名统一写作 `CompiledGraph.<method>`。

| 行 | 等价程度 | 证据 / 来源 |
|---|---|---|
| 多源汇合边 `add_edge([a, b], c)` | 行为等价 | B7F4 D-6 · `langgraph/graph/state.py:928` |
| `MemorySaver` | 行为等价 | B14F1 D-07 |
| `InMemorySaver` | 行为等价（与 `MemorySaver` **同一对象 / 别名**） | B14F1 D-07 |
| `CheckpointTuple` | 行为等价（**恰三公开字段**） | B14F1 D-07 |
| `SqliteSaver` | 部分等价（MIT 改编；**`json` 序列化差异 · B15F1 X-05** —— 2026-12-08 增量已收口**差异边界表**：纯 JSON 集两侧可互读（导出基座）/ `Interrupt` · `_DeltaSnapshot` 不可互读（freegraph 判别键编码等价物）/ 清单外不可表达形态显式失败 · 详见 `specs/b15f1-sqlite-saver-state-history/spec.md` 增量节）· `context` **不持久化 = 上游同款**（2026-11-26 实证 · 原 `X-07` 系误登记、**已撤销**） | B15F1 D-04 |
| `CompiledGraph.get_state` | **部分等价**（**Y-02**：无快照返回 `None` vs 上游空 `StateSnapshot` · B15F1 P-02 / X-01） | B15F1 D-04 |
| `CompiledGraph.get_state_history` | **行为等价**（排序 / `filter` / `before` / `limit` 对齐上游 · P-04 / P-05，注明 B14F1 冻结差异） | B15F1 D-04 |
| `CompiledGraph.update_state` | 部分等价（返回 `RunConfig` · `as_node` · **无 `task_id`**） | B16F1 D-01 |
| 时间旅行重放 / 分叉 | 部分等价（`invoke(None, snapshot.config)` + `update_state` + `Command(resume)`；v1 线性） | B16F1 D-01 |
| `OtlpExporter` | 不支持（无上游对应 / 自由设计；Upstream Parity 关系 = DIFF） | B21F1 D-1 |

## 功能域对照（宏观）

> **汇总视图 · 不参与 G8 / G19**。逐项行动项见 `## v1 圆满清单（按 feature · 改 / 补 / 新）`；逐符号见 `## API 兼容矩阵`。
> **档位**：`已对齐`（含「更严」）· `待改` · `待补` · `新开发` · `不做`。

| 功能域 | 上游 | 本版现状 | 去向 |
|---|---|---|---|
| **A 图构建与 schema** | 完整 | 构建器主体 / 三元糖 / `validate` **已对齐**；~~缺 `add_sequence` / `set_node_defaults` / `add_node` 6 关键字~~（✅ **2026-12-13 B29F1 已交付** · N-6 · T013/T035/T036）；~~**仅 `TypedDict`**~~（**缺口已销账 · 2026-12-05 B4F1 增量**：pydantic / dataclass 已接受 · `__root__` 按 Q6 不实现）；~~无 `MessagesState`~~（**缺口已销账 · 2026-12-06 B2F2 增量**：`MessagesState` / `add_messages` / 载体族已导出 · 门面 10 · 契约层 27 · R2 裁决） | `B6F1` 补 · `B29F1` 新 · ~~`B32F1`~~（撤销）· ~~`B2F2` 改~~（✅ 已交付） |
| **B 状态·通道·执行内核** | 完整 | 触发模型 / 同轮与写入顺序 / 递归上限 / 多会话隔离 / 三类通道 / 多源屏障 / 整轮原子 / 显式失败 **已对齐**；缺 ~~`LastValueAfterFinish`~~（**已销账 · 2026-12-06 B5F1 增量**：通道面扩至 **10 类** + `Overwrite` · `NamedBarrierValue`（+AfterFinish）已交付）· ~~`finish()`~~（**已销账 · 2026-12-06 B7F1 收官增量**：全局接线已交付 · 契约 §5.5 + I-17…I-20 · defer 端到端余量归 **B28F1**）· `checkpoint_ns`（**仍缺** · owner = **B7F1** · 依赖 **B27F1** · 步 22 · 销账措辞不得越界） | `B5F1` / `B7F1` 补 · `B27F1` / `B28F1` 新 |
| **C 控制流与高级原语** | 完整 | 条件边 / 汇合 / `Send` fan-out / `Command` 主体 **已对齐**；缺 `Command.PARENT` · 子图 · `defer`；`Send` 载体**已对齐**（B1F1）；fan-out 导出描述符**契约已登记**（B11F1；实现待 T097/T098） | `B1F1` / `B9F1` / `B11F1` 改补 · `B27F1` / `B28F1` 新 |
| **D 中断·持久化·时间旅行** | 完整 | 静态中断 / `interrupt` / `get_state(_history)` / `update_state` 主体 **已对齐**；~~缺 `delete_for_runs` / `copy_thread` 真实现 + `prune` 等 5 方法~~（**已销账 · 2026-12-07 B14F1 增量**：MemorySaver 十三法真实现 · X-09 自研登记）；~~SqliteSaver 六 stub~~（**已销账 · 2026-12-08 B15F1 增量**：SqliteSaver 十三法真实现 · 无一 stub · 沿 B14F1 X-09 · 语义母版 = MemorySaver）；仍缺 async（owner = **B30F1** · 不销）；缺 `task_id`（owner = **B16F1** · 不销）；无 Store / Postgres（不销） | `B2F1` / `B14F1` / `B15F1` / `B16F1` 补 · `B30F1` / `B31F1` 新 |
| **E 流式与可观测** | 完整（LangSmith） | 7 mode / trace·span·本地存储·OTLP 基础 **已有**；**信封形态不同**；**OTLP 未真部署验证** | `B8F2` 补 · `B35F1` 新 |
| **F 可视化·部署·交付** | 完整（含 Studio） | **mermaid 文本已对齐（零出站 + metadata）**；**B33F1 渲染内核已交付**；`draw_mermaid_png` 仍占位；无样式 / 无 `xray`；IDE 不做 | `B22F1` / `B23F1` 补 · `B33F1` 已交付 · `B34F1` 新 · 平台化 **不做** |

**一句话结论**：**runtime 的「行为面」大部分已对齐**；剩余 gap 集中在 ① **未实现的高级 runtime 原语**（子图 / `defer` / 节点策略 / Store / async / 非 TypedDict schema / `Runtime` 对象）② **契约与持久化的补全**（`Checkpointer` 全方法 + `task_id` + stream v2 信封）③ **可视化的三点**（真实渲染 / OTLP 生产验证 / IDE SDK）。

## 证据与来源

- **v2 已取消（2026-11-26 · 发起者裁定）**：本文件其余处（机读段 / 本节）出现的「v2」一律按 `## v1 圆满清单（按 feature · 改 / 补 / 新）` **重读**——runtime 能力不再延后，归 v1 待补；交互式 IDE 前端**不做**、只留 SDK（B34F1）。
- **机读段**每行在「差异说明」中附上游 `路径:行号`、Q3 §3.4 或对应 feature 的实测锚点；禁止无依据的兼容性断言。
- **18 项覆盖表**逐项引用 Q3 §3.4 的编号；#4 另引 B7F4 D-6（多源汇合边）。
- **下游承接行**引用 B7F4 / B14F1 / B15F1 / B16F1 / B21F1 的 spec 与实测。
- **Store 澄清**：`Store` 为**协议等价 · v1 无实现**（`compile(store=...)` 仅接受并 warning）· `batch` 归 **B31F1（v1）** ⇒ **v2 已取消，`Store` 实现归 B31F1**；机读行逐字保持既有，澄清仅在本节。
- **宏观背景**：`## 功能域对照（宏观）` 的行业定位 / 可视化上限 / n8n 与 RPA 的分层判断，展开见 `harness/reports/图框架的行业定位.md`（**行业调研 · 非契约判据**；上游断言均带 `路径:行号`，行业对比标注为「非本仓库取证」）。
- **差分场景**：G-01…G-07 的覆盖映射落在 `tests/differential/test_differential.py` / `tests/differential/parity_probe.py` / `tests/differential/test_b15f1_state_parity.py` / `tests/differential/test_b16f1_time_travel_parity.py` / `tests/differential/test_b21f1_otlp_parity.py` / `tests/differential/test_b24f1_matrix_parity.py` 的真实场景名；不得把 `G-xx` 直接当作测试用例名。
- **版本口径**：既有行保留原引用版本（如 `StateDict` 的 `1.2.19`）；新增 / 复核行与差分测试统一以 `langgraph 1.2.11` / **`langchain-core 1.8.4`** 为准；每行 `路径:行号` 与声明版本一致。
- **`Store` 行的上游行号订正（2026-11-26 复核 · `langchain-core 1.8.4`）**：`search` `:779`→**`:784`** · `put` `:856`→**`:866`** · `delete` `:937`→**`:952`** · `list_namespaces` `:946`→**`:966`**（`batch` `:733` / `get` `:756` / `NamespacePath` `:311` 正确）——⚠️ **`Store` 机读行按本文件既定规则「逐字保持既有」而冻结**（由 `tests/contracts/test_b24f1_compat.py` 的专用断言核验）⇒ **订正只记在本节，不改机读行**。
- ~~**`MessagesState` / `add_messages` 不在本版（2026-11-26 复核）**：18 项覆盖表 #2 的 `StateGraph(MessagesState)` 只保证**构造形态**（单位置参数）；`MessagesState` 与 `add_messages` **本版不提供**（上游 `langgraph.graph.MessagesState`；`add_messages` 依赖消息类型 ⇒ 归 freechain）⇒ 用户须自建。~~ **作废（2026-12-06 B2F2 增量取代）**：`MessagesState` / `add_messages` / 载体族（`Message` / `RemoveMessage` / `REMOVE_ALL_MESSAGES`）**已交付**（门面 8 → 10 · 契约层 23 → 27 · **R2 裁决** · 追认见 `harness/verification/B2F2/manual-verification.md` §7.2）；18 项覆盖表 #2 的「**只保证构造形态**」口径**继续有效**（本注记保留为历史）。
- **`Y-0n` 是本矩阵自造的全局登记号**（`Y-01` / `Y-02` / `Y-03`）：与各 feature spec 的 `X-nn` **局部编号不同源**，在 specs 里按该编号**找不到**（它们是本矩阵跨 feature 汇总时新编的）⇒ 溯源以行内「B<feature>」前缀为准。
- **`langchain_core.runnables.graph` 三行的行号口径（2026-11-26 复核 · 核实环境 `langchain-core 1.8.4`）**：`Graph` ⇒ `:258` · `Node` ⇒ `:98` · `Edge` ⇒ `:68`（**类本体**行号）。⚠️ 该文件的三行原引 `:255` / `:95` / `:65`（**各差 3**）⇒ **已订正**。
- **`Edge` 第四字段改名（2026-11-26 · 上游对齐批次 P4）**：本版 `Edge` 的第四个字段原名 `condition`，**已改名**为上游 `langchain_core.runnables.graph.Edge` 的**同一槽位同名 `data`**（上游 `:75`），字段**顺序**亦与上游**同名同序**；**类型收窄**保留（上游 `Stringifiable | None` ⇒ 本版 `str | None` ⇒ **DIFF · 非更严**）。依据 = 宪法原则 XI「照抄的三条纪律 ① **逐字**照抄（含上游的**命名**）」+ 上游对齐审计 B2F1 **P-14**（**① 类已消除**）。回溯修订落点 = `specs/b2f1-contracts-protocols/`（阶段 9）· `specs/b22f1-get-graph-mermaid/`（Phase 7）· `specs/b23f1-draw-mermaid-png-offline/`（Phase 7）。
- **逐行复核（2026-11-26 · 已闭环）**：机读段**全部 22 行**（+ 18 项表 + 下游承接行）已逐行对照 freegraph 代码与上游 `langgraph 1.2.11` / `langchain-core 1.8.4` 源码复核；A 类（结构/语义）与 B 类（行号）× C 类（档位/措辞）的订正**均已回写本文件**（A 类含逐 feature 的 spec 回溯修订；B/C 类为本矩阵的逐行口径订正）⇒ 复核用的临时报告 `COMPAT-check.md` **已完成使命并删除** ⇒ 后续复核**直接以本文件为唯一权威**。
- **`Node.id` 的语义澄清（2026-11-26 · 上游双跑实测）**：本版 `Node.id`（以及 `Edge.source` / `Edge.target`）是**图路由键**——用户起的**节点名**，**必须人类可读**（要写进 `add_edge`），**不是 UUID 机器身份**。上游要分两层看：① **`langchain_core` 的通用图构建器**里，`Graph.add_node(data)` 省略 `id` ⇒ **自动 `uuid4().hex`**（机器身份），`name` 从 `data` 派生（类名 / 函数名）⇒ 符合「id 机器身份 / name 展示名」的一般惯例；② **上游 LangGraph 的导出节点**里，`_draw.py:231` 把**用户节点名**当 `id` 传入 ⇒ `node_data_str` 对非 UUID 返回 `id` ⇒ **`id == name == 用户节点名`**。本版镜像的是**第 ②层** ⇒ `name` 缺省归一为 `id` 是**逐字对齐上游 LangGraph**，不是「违背 id 惯例」。⚠️ 由此本版**没有**「由 `data` 派生的类名标签」这条能力——因为本版 `Node` **无 `data` 字段**（须纯数据 · G13），该派生路径在本版**不适用**。
- **`defer=True` 的状态（2026-11-26 · 上游双跑实测）**：**v1 不兑现 ⇒ 归 `## v1 圆满清单` 的 B28F1**（**v2 已取消**）。上游语义 = 被 `defer` 节点的**入边路由通道**换成 `LastValueAfterFinish`（`graph/state.py:1525-1530`），靠 `finish()` 在**全图静默**时置为可用（`pregel/_algo.py:338`）⇒ 「**全图无 pending task 才执行一次**」——**≠** 列表边屏障（屏障要求列出的源全跑，某个没跑则节点**永不执行**）。⇒ 兑现需同时改 **B5F1**（第 4 类通道）/ **B7F1**（收官阶段）/ **B14F1 + B15F1**（checkpoint 加 `finished` 位）/ **B7F4**（屏障变体）。⚠️ **本版 MUST 告警、MUST NOT 静默**；若最终决定永不兑现，正确做法是**删签名**（`TypeError` 早炸）——**留着接受却沉默是三者中最差的**。
- **`Edge.data` 宽窄之辨（2026-11-26 · 上游双跑实测）**：上游 `data: Stringifiable 或 None` 的宽度是**「通用关联载荷槽」的防御性宽度**，**不是「条件对象必需」**——① `langchain_core` **13 处 `add_edge` 调用点无一处传 `data`**（`data` 恒 `None`）；② 可执行条件在上游**不住在 `Edge` 里**（langchain-core 住 `Branch.condition`；LangGraph 住 `StateGraph` 路由表 + `branch:to:` 通道）；③ LangGraph 导出时装的是**标签字符串**（`_draw.py:243` ⇒ `data=label`）。⇒ 本版 `str 或 None` **零能力损失**，且是纯数据纪律（**G13**）的硬要求。
- **Y-01 已撤销**（B1F1 2026-12-03）：`Command.goto` 缺省已由 `None` 改为 `()`，与上游一致。
- **Y-02**：`get_state` 无快照 `None` vs 上游空 `StateSnapshot` = DIFF（B15F1 X-01）；本 feature 只登记。
- **Y-03 已撤销**（B1F1 2026-12-03）：`Send` 已改为可变 / 可哈希 / 带 `timeout`，与上游一致（执行归 B29F1）。
  ⚠️ **2026-12-13 N-6 同步**：B29F1 T046 已兑现 `Send.timeout` **拒绝面**（运行期安全网 · GAP-1 收口）；**计时 / 取消**归 **B30F1**（native-async）。
- **v1 能力边界**：`update_state` 无 `task_id`、时间旅行线性重放；非「更严」⇒ 均归 `## v1 圆满清单` 的 **B2F1 / B16F1（补）**。
  ⚠️ **2026-12-04 增量后重读**：`task_id` 的**签名**已由 B2F1 增量冻结（additive 关键字参数）；**行为**仍归 B16F1——运行期传非缺省值**显式 `NotImplementedError`**（边界仍在、失败信号升级 · 见 `CompiledGraph` 机读行注记）。
- **B2F1 增量的上游行号订正（2026-12-04 · 实测 `langgraph 1.2.11`）**：~~本文件 **B2F1 圆满清单行**原引 `checkpoint/base/__init__.py:242,250,398,607,742`、**Checkpointer 机读行**原引 `:262,277,301,324,344,355,374,721`——均与实装 1.2.11 **不符**。实测订正：五新方法 = `config_specs :219` / `get :227` / `prune :374` / `get_delta_channel_history :582` / `with_allowlist :713`；既有八法 = `get_tuple :239` / `list :253` / `put :277` / `put_writes :300` / `delete_thread :320` / `delete_for_runs :331` / `copy_thread :350` / `get_next_version :692`（async 十法 = `:417,429,443,468,491,511,522,540,560,651`）。~~ ⚠️ **2026-12-07 重测订正（B14F1 增量 · 拆分而不删）**：上述「2026-12-04 实测订正」**本身是错误订正**——其实测号与实装 1.2.11 **不符**（整体偏移），而**被它「订正」掉的原引号反而正确**。2026-12-07 重测真值（`research.md` §5.1 · B14F1 spec 增量 §0.1 同款）：五新方法 = `config_specs :241`（`@property` 行 · `def` = `:242`）/ `get :250` / `prune :398` / `get_delta_channel_history :607` / `with_allowlist :742`；既有八法 = `get_tuple :262` / `list :277` / `put :301` / `put_writes :324` / `delete_thread :344` / `delete_for_runs :355` / `copy_thread :374` / `get_next_version :721`；async 十法 = `aget :441` / `aget_tuple :453` / `alist :468` / `aput :493` / `aput_writes :516` / `adelete_thread :536` / `adelete_for_runs :547` / `acopy_thread :565` / `aprune :585` / `aget_delta_channel_history :680`。**处置**：B2F1 行、Checkpointer 机读行与本节已按维护规则**同批回改**（二者无逐字 baseline 断言）；**`Store` 机读行保持不动**（`tests/contracts/test_b24f1_compat.py:139-173` 的逐字 baseline 断言 · 唯一授权差异 = B11F1 F-16 的 batch 措辞）⇒ Store 侧新信息（`batch` 签名冻结 · 实现归 B31F1）以本节与 `specs/b2f1-contracts-protocols/contracts/public-api.md` §1.1 为准。

## 维护规则

- 新增公开符号 / 兼容面 / 上游版本变化 ⇒ 同一个 feature 更新本文件。
- `README.md` MUST 链接本文件（**绝对 GitHub URL**：`https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md`），**MUST NOT** 复制完整矩阵。
- G8 / G19 / G29 的取行源均为本文件的 `## API 兼容矩阵` 章节；门禁编号零新增。
- **`## v1 圆满清单` 是行动项的唯一权威**：新增 / 完成 / 改变优先级时 MUST 更新该节；完成后同一 feature MUST 同步其机读段行（若涉及公开符号/契约面）。
- **`## 功能域对照（宏观）` 是汇总视图**：**不参与** G8 / G19；新增 / 变更功能域时 MUST 与清单、机读段**三者不矛盾**。
- `COMPAT.md` / `THIRD_PARTY_NOTICES` MUST NOT 进入 wheel / sdist。
