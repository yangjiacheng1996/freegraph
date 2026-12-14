# Research · B27F1 子图（C26）

**功能块**: B27F1 · **Date**: 2026-12-14（plan 轮 Phase 0 产物）
**输入**: [spec.md](./spec.md)（冻结裁定表 Q1–Q6 · 锚点重核记录 · 补充探针 E-a…E-e）+
三路映射（freegraph 执行内核 / freegraph 构建器与承接面 / 上游 `langgraph 1.2.11` 子图机制）+
plan 轮判别探针（P-xray / P-limit×3 / P-hitl / P-EI · 台账见 §3）。
**纪律**: 原则 XI（行为断言 MUST 实测支撑）· 冻结裁定表只消费不再翻 · 拆分而不删。

---

## 1. freegraph 现状映射（改动对位面 · file:line）

### 1.1 执行内核（L2）

| 面 | 现状 | 位 |
|---|---|---|
| 图级入口 | `run_graph` → `_first_graph`（显式重放路径含 ns 守卫）/ `_resume_graph`（Command 分派）→ `_run_graph_loop`（主 while） | `runtime/superstep.py:2955 / 3079（守卫 :3093-3099）/ 3233 / 2607` |
| 节点调用 | `_execute_node_pure` → `node.run(node_input)`；输入 = 稀疏读 + context；签名注入在 L3 `_wrap_node_action`（writer/runtime/error） | `superstep.py:1162-1170 / 952-968` · `_stategraph.py:748-854` |
| 调度账本 | `SchedulerState`（versions_seen/step/channel_versions/node_versions/dynamic_edges/channels/fanout）+ codec | `superstep.py:330-367 / 369-438` |
| checkpoint 写 | `_run_graph_loop:2797-2814` → `put_step(_put_config(),…)`；`config_for_checkpoint` = **仅 thread_id + checkpoint_id（无 ns 键）** | `runtime/_checkpoint.py:62-67 / 70-93 / 96-124` |
| ns 守卫（两处） | `resolve_read_config`：`checkpoint_ns` 非空 ⇒ `ValueError("checkpoint_ns is not supported in v1 (no subgraphs)")`（get_state/get_state_history/时间旅行可达）；`_first_graph` 显式重放路径同拒 | `runtime/_state_read.py:45-60` · `superstep.py:3093-3099` |
| interrupt | `interrupt()`：scratchpad 有 resume ⇒ 返回；否则 `raise GraphInterrupt((Interrupt(value, id),))`；id 派生 = `make_namespace`（`f"{node}:{uuid4().hex}"`）+ blake2b-128 | `runtime/_interrupt.py:220-266 / 110-133` · `contracts/types.py:267-314`（`from_ns` classmethod :299-304 已存在） |
| 中断捕获/抑制 | per-task 捕获 → `_run_round` 重抬 → `_run_graph_loop` 捕获 ⇒ `_suspend` + `_write_suspend`（`__interrupt__` pending writes 持久化 · 可恢复） | `_concurrency.py:131` · `superstep.py:2098-2100 / 2720-2737 / 2830 / 2880` |
| resume | `_resume_graph`：resume 校验 / id-map 路径 / 多中断歧义拒绝 / `__resume__` put_writes / `first_round=_resume_target_nodes` 从节点起点重跑 | `superstep.py:3233-3362` |
| stream 上下文 | contextvar 族（_STREAM_WRITER/_CUSTOM_SINK/_CURRENT_TASK/_ROUND_CAPTURE/ids）· `StreamSession` 绑定 · per-task `copy_context()` 跨线程可见 | `runtime/_stream_context.py:83-100 / 148-195` · `_stream.py:50-116` · `_concurrency.py:237` |
| ExecutionInfo | 每任务构造 `checkpoint_ns=""` 常量（L-1 注释在案）· contextvar 绑定 · L3 消费 | `superstep.py:1701-1709（:1703 常量）/ 1729-1731` · `runtime/_execution_info.py:42-66` · `contracts/runtime.py:42-122` |
| fanout | `validate_send`：`__parent__` ⇒ `NotImplementedError`（**V-20 · 点名 B27F1**）· 未知目标 ⇒ V-19 成员检查；任务解析 = 裸 `spec.nodes[target]` 查表（无命名空间概念） | `runtime/_fanout.py:92-120（:106-112）/ 123-148` · `superstep.py:1583-1648（:1625-1633）` |
| Command 归一 | `Command.graph == PARENT` ⇒ `NotImplementedError`（**V-14 · 文案含过期措辞「子图属 v2 能力」**） | `superstep.py:1021-1029` |
| DeltaChannel | `checkpoint()` 恒 `_MISSING`；`snapshot_frequency` property 已在；读侧 replay 已交付；**写侧缺口登记在案**（owner「B7F1 余量 / B27F1」）；prune 读 `metadata["scheduler"]["delta_channels"]` 键（**写侧从未存在** ⇒ 保守跳线程） | `runtime/optional_channels.py:301-442（:420-423 / :362-365）` · `persistence/_delta_replay.py:23-31` · `persistence/memory.py:517-565 / 578-635（seed 恒缺 :597-599）` |
| 异常族 | **无 GraphBubbleUp 家族**：`GraphInterrupt ⊂ FreegraphError`（L1）· `InterruptError ⊂ FreegraphError`（L2） | `contracts/errors.py:24/102` · `runtime/errors.py:271` |

### 1.2 构建器 / 契约 / 持久化（L3 / L1 / L4）

| 面 | 现状 | 位 |
|---|---|---|
| `add_node` | 单签名（无 overload）；`CompiledGraph` 无 `__call__` ⇒ 今天传入直接 `TypeError`（**无图专用分支**） | `_stategraph.py:1545-1679（:1609 / :1620）` |
| 节点记录 | `_NodeRecord`（builder 侧 13 字段）→ `_build_spec` → `NodeSpec`（L2 · `subscribes` + `run`） | `_stategraph.py:215-238 / 1990-2140` · `superstep.py:211-279` |
| checkpointer 解析 | `_resolve_run_checkpointer` 四分支（False > `__pregel_checkpointer` 覆盖 > 根 `True` ⇒ RuntimeError 文案逐字 > 透传）；docstring 已注记 E-56b 不复制 · owner B27F1 | `_stategraph.py:167-192（:190-191 RuntimeError · 键常量 :152）` · 调用位 `:1071 / :1232` |
| schema 映射 | `parse_state_schema` 鸭子解析；`_pick_mapper` = dict→model coercion；**无跨 schema 投影**（mapping.py 仅 build_channel） | `runtime/schema.py:163-226` · `_stategraph.py:868-887` · `runtime/mapping.py:41-79` |
| `get_graph` | 签名 `get_graph(*, xray: bool = False)`；**xray 值被忽略**；委托 `_export_graph`（冻结编译期状态零执行导出） | `_stategraph.py:1373-1385（:1376）/ 633-643` · 协议孪生 `contracts/protocols.py:419（:328 / :381-387）` |
| Graph 模型 | `Node(id, name→None 时归一为 id, metadata)` / `Edge(source, target, data, conditional)` / `Graph(nodes, edges)` —— frozen dataclass slots kw_only；**Graph 无嵌套承载字段**；显式 `name` 可保留（≠ id 可构造） | `contracts/graph.py:179-219 / 222-260 / 263-291` |
| `draw_mermaid` | Graph 方法 · `_safe_id` 转义 · metadata 渲染 · 实线/虚线边 | `contracts/graph.py:293-335（:33-42）` |
| 静态中断点 | 名称 ∈ 扁平 `GraphSpec.nodes` 键即命中（子图节点名**天然匹配** · V-25 校验） | `runtime/_static.py:37-102` |
| CheckpointTuple | 恰 3 公开字段（snapshot/pending_writes/scheduler）· **无 .config 别名** | `persistence/_types.py:25-43` |
| MemorySaver | per-thread `_ThreadStore`；`put` 合成 `snapshot.config = RunConfig(thread_id, configurable={checkpoint_id})`（**ns 永不持久化**）；`get_tuple`/`list` 仅按 thread_id 过滤 | `persistence/memory.py:59-67 / 280-283 / 164-178 / 180-233` |
| SqliteSaver | **表结构已含 `checkpoint_ns` 列**（checkpoints PK `(thread_id, checkpoint_ns, checkpoint_id)` · writes 同）但**全部查询硬编码 `''`** | `persistence/sqlite.py:216-225 / 228-238 / 312-330 / 279-295 / 384 / 434-443 / 551-570` · `_snapshot_from_row:248-277` |
| serde | `_json.py`：dumps reject-default · metadata/values 编解码 · `_DeltaSnapshot` 允许清单门禁 · `__interrupt__` pending-write 通道感知编码 | `persistence/_json.py:127-129 / 209-244 / 247-265 / 268-285` |
| 持久化署名纪律 | `persistence/**` 全文禁上游包名字面量（B14F1 X-09 门禁）· 锚点写「上游 + 仓内相对路径」 | `persistence/store.py` 头注先例 |
| 冻结计数 | `runtime.__all__` = **32** · `contracts.__all__` = **49** · 门面 = **11**（2026-12-14 实测） | `runtime/__init__.py:165` · `contracts/__init__.py` · `graph.py` |
| 测试基建 | differential 命名 `test_b<NN>f<k>_*_parity.py` + 共享 harness（conftest/driver/runner/spec_builder/parity_probe）· skip = `pytest.importorskip`（模块级/fixture 级两式）· `graph_core.py` = `harness/demo/graph_core.py` | `tests/differential/` |

## 2. 上游机制映射（`langgraph 1.2.11` · 移植母版）

| 机制 | 上游实现（file:line） | 要点 |
|---|---|---|
| 子图调用 | `pregel/_runner.py:176-260` → `pregel/_retry.py:617`（`task.proc.invoke(task.input, config)`）· `proc` = `RunnableSeq(bound, *writers)`（`pregel/_read.py:226-248`）· 尾随 `ChannelWrite` 把子图终值转写入（`pregel/_write.py:105-126` → `apply_writes` `_algo.py:232`） | **父循环对子图零感知**——子图 = bound runnable + 写入器链 |
| 任务 ns 装配 | `prepare_single_task`（`_algo.py:524`）：读 `parent_ns`（:549）→ `checkpoint_ns = parent|name`（:615）→ task_id（checkpoint_id+ns+step+name+kind 哈希 :616-623）→ `task_checkpoint_ns = checkpoint_ns:name…` 即 `+ NS_END + task_id`（:624）；PUSH/Send/error-handler 同款（:922/:1092/:1233） | 四装配点全同款 |
| 子任务 config 补丁 | `patch_config(… configurable={…})`（:746 区）：`TASK_ID` / `SEND` / `READ` / `CHECKPOINTER`（`checkpointer or configurable.get(…)` :737-740）/ `CHECKPOINT_MAP`（{**inherited, parent_ns: checkpoint.id} :741-744）/ `CHECKPOINT_ID: None` / `CHECKPOINT_NS: task_checkpoint_ns`（**:746**）/ `SCRATCHPAD` / `RUNTIME`（`ExecutionInfo(checkpoint_ns=task_checkpoint_ns,…)` :694-700）；`thread_id` 与 `recursion_limit` **不补丁 · 经 merge_configs 继承**（:711-714） | 继承键 vs 补丁键清单 = data-model §3 |
| stream 扇出 | 父注入自身流写器 `CONFIG_KEY_STREAM`（`main.py:2933-2934`）；子 loop `DuplexStream` 包装（`_loop.py:323-324` · 定义 :149-155）；子事件 = `(checkpoint_ns 元组, mode, value)`（`protocol.py:272` · `_loop.py:1380-1414`）落**双队列**；ns 元组 = config ns 字符串 `split(NS_SEP)`（`_loop.py:367-371` · 根非嵌套重置 `''` :341-345）；`_output` 格式化（`main.py:4184-4243`：v1+subgraphs+单 mode ⇒ `(ns, payload)` · 无 subgraphs 则弃 ns） | **DuplexStream 等价物** = R-9 |
| checkpointer 继承（运行期） | 父 `_defaults` 解析（`main.py:2579-2586`）→ 补丁 `CONFIG_KEY_CHECKPOINTER` 入子任务 config（`_algo.py:737-740` 等四装配点）→ 子 `stream()` 拾取（`main.py:2581-2582` → loop :2905）；`CHECKPOINT_MAP` 供子定位祖先 checkpoint（`_loop.py:346-358`） | freegraph `__pregel_checkpointer` 覆盖键 = 现成对位物 |
| `True` 子图路径（E-56b） | `Pregel.stream()`（def :2655）内 `:2807-2809`：`self.checkpointer is True` ⇒ `recast_checkpoint_ns(config ns)` 重写（剥 `:task_id` 尾段与数字段 · `_internal/_config.py:38-49`） | FR-021 复核对位 |
| `get_state(subgraphs=)` | `_prepare_state_snapshot`（`main.py:1145`）：`recurse = checkpointer if subgraphs else None`（:1432/:1476）；非递归 ⇒ 子任务 state = 标记 config `{thread_id, checkpoint_ns}`（:1207-1215）；递归 ⇒ `subgraphs[name].get_state({CHECKPOINTER: recurse, …}, subgraphs=True)` 嵌套聚合（:1216-1227）；裸 `checkpoint_ns` 无 checkpointer 键 ⇒ 自路由入子图（:1404-1416） | FR-010 母版 |
| 中断冒泡 | `interrupt()`（`types.py:950-974`）：ns 取自**子任务补丁 config**（:967-974 `Interrupt.from_ns(value, ns=conf[CHECKPOINT_NS])` · id = xxh3_128(ns) :617-618）；子 runner `commit()` 把 `(INTERRUPT, args[0])` 持久化为 pending write（`_runner.py:585-591` · GraphBubbleUp 永不记失败 :616-634）；`_panic_or_proceed` 合并重抬（:669-690）；**子 loop 不抑制**（`is_nested = TASK_ID in config` :314 · 抑制门 :1336 要求 `not is_nested`）；父 `_retry.py:632-634` `except GraphBubbleUp: raise` 纯重抬；根 `__exit__`（`_loop.py:1324-1375`）抑制 + 发终态事件；`output_writes`（:1424-1451）发 `{"__interrupt__": (Interrupt,…,)}`（updates 档 + values 注入）；`invoke` 重组 `{**values, "__interrupt__": interrupts}`（`main.py:3928-3955`） | R-4/R-5 母版 · P-hitl 实测同构 |
| resume 路由 | 根 `_first`（`_loop.py:848`）：resume 须 checkpointer（:903-908）；全 xxh3-128 键 dict ⇒ `CONFIG_KEY_RESUME_MAP`（:910-914 · 抑制通用 null 写 :925-926）；否则多 pending 未带 id ⇒ raise（:916-920）；`map_command`（`_io.py:56-78`）⇒ `(NULL_TASK_ID, RESUME, v)` → put_writes（:922-931）；任务准备 `_scratchpad`（`_algo.py:1280-1345`）**三源扫描**：全局 `(NULL_TASK_ID, RESUME)` 写（:1291-1298）+ 任务专属写（:1300-1308）+ `resume_map[xxh3(task_checkpoint_ns)]`（:1312-1314 · 与 Interrupt.id 同源）；嵌套回落 `parent_scratchpad.get_null_resume`（:1320-1331）；`interrupt()` consume-vs-raise（`types.py:955-965`）；`CONFIG_KEY_RESUMING` 旗标：根解析 is_resuming（`_loop.py:859-872`）→ 补丁自身 config（:1068-1074）→ 任务 config 继承 → 子 `_first` 读取（:894）当延续而非新输入 | R-5 母版 |
| ParentCommand 路由 | `_control_branch`（`state.py:1749-1762`）：节点返回 `Command(graph=PARENT)` ⇒ 立即 `raise ParentCommand(command)`（goto/update 翻译前）；捕获于 `_retry.py:618-631`：`cmd.graph` 对 当前 ns / `recast(ns)` / `task.name` 三者匹配 ⇒ **经 task.writers 投递并消费**；`== PARENT` ⇒ graph 实参重写为 `_checkpoint_ns_for_parent_command(ns)`（`_retry.py:544-570`：剥尾数字段 → 剥当前帧段 → 剥尾数字）并**重抬**（不转写入）⇒ 逐帧上行直至某帧认领；漏到根输入侧 ⇒ `InvalidUpdateError("There is no parent graph")`（`_io.py:56-59`） | R-6 母版（claim/delivery = 步 23 B9F1） |
| xray 数据面 | `get_graph`（`main.py:845-871`）→ `draw_graph(…, subgraphs=)`（`_draw.py:42`）：父图先建（节点 id = bound · `data` = bound runnable · :219-231）；**「替换子图」（:257-275）= 拍平**：仅当 `len(subgraph.nodes) > 1` ∧ 占位存在 ∧ 子图有唯一首尾 ⇒ trim 首尾哨兵 → pop 占位 → `graph.extend(subgraph, prefix=name)`（**id = `f"{name}:{old_id}"`** · 边端点同缀 · langchain_core `graph.py:386-425`）· 占位边重指到 trim 后首尾（:270-275）；**单子图节点 / 首尾歧义 ⇒ 保留占位**；`xray=False` ⇒ 占位保留（data = 子 Pregel）；`get_subgraphs`（`main.py:1076-1113` · `node.subgraphs[0]` :1096 · recurse 前缀 `NS_SEP` :1105-1113）；发现器 `find_subgraph_pregel`（`_utils.py:47-75` · BFS RunnableSequence.steps/deps/lambdas 非本地） | R-7 母版 · P-xray 实测同构 |
| recursion_limit | 每 loop 独立计数：`stop = step + config["recursion_limit"] + 1`（`_loop.py:1700-1701` · async :1960-1961）；`tick` 超限 ⇒ `out_of_steps`（:606-609）→ `GraphRecursionError`（`main.py:3002-3009`）；step 每 superstep +1（`_put_checkpoint` :1217-1219）；**无专用 config 键**——任务 config 经 merge 继承 ⇒ **子 loop 拿全量新预算**（父剩余步不共享不扣减） | R-11 · P-limit×3 实测同构 |
| Send → 子图节点 | **统一路径零特判**：`prepare_push_task_send` 查 `processes[packet.node]` 当普通 bound runnable（`_algo.py:977-984 / 1060-1065`）；ns/checkpointer/scratchpad/STREAM 补丁对 PULL/PUSH 一致；路径旗标差异仅 Call vs Send（:1003-1005 · `output_writes` 跳过条件 `_loop.py:1424-1429`）；子图发现只用于 metadata/get_state/draw 面 | FR-017 = R-1 自然落出 |
| DeltaChannel 写侧 | `update()` 内存折叠（`delta.py:159-183`）；`checkpoint()` 恒 MISSING（:193-202）；快照判定 = `delta_channels_to_snapshot(channels, counters)`（`_checkpoint.py:50-71` 纯谓词：`updates >= snapshot_frequency`(1000) **或** `supersteps >= DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT`(5000)）；blob 写 = `create_checkpoint` 对判定集写 `values[k] = _DeltaSnapshot(ch.get())` + 手工 channel-version bump（:180-201 · blob :201）；计数器 = `CheckpointMetadata.counters_since_delta_snapshot: dict[ch, (updates, supersteps)]`（`base/__init__.py:63-86`）；增量在 `_put_checkpoint`（`_loop.py:1111-1124`：s 恒 +1 · u 仅写入轮 +1 · exiting 跳过防双计）；快照后归零（:1154-1155）；exit 模式累加器 `_put_exit_delta_writes`（:1221-1254）；update_state 镜像（`_checkpoint.py:92-146`） | R-10 母版 |

## 3. 探针台账（全部 2026-12-14 · 上游 1.2.11 实跑 · 场景可复现）

| # | 轮 | 探针 | 实测结论 | 处置 |
|---|---|---|---|---|
| E-a…E-e | specify | ns 双表征 / 继承 / get_state / 守卫盘点 | 见 spec「Specify 轮补充探针」表 | 已入 spec |
| P-xray | plan | `get_graph` 深度形态 | 拍平 + `:` 路径前缀 id（`mid:inner` / `mid:inner:sn`）· 边界节点被子图入口替换 · **`0`/`False` 不穿透**（falsy）· `True`/负 int 不限深 | spec 订正 ×4 已落 · R-7 |
| P-limit-1/2/3 | plan | 预算模型 | 嵌套边界 == 父直环 == 子独立（值继承 · **各 loop 独立计数** · 共享预算排除） | R-11 · D-18 判词形状 |
| P-hitl | plan | 嵌套中断可观察形状 | 中断轮 = **子层与根层各一条 `__interrupt__` 信封事件**（同一 Interrupt · id = 32-hex ns 派生）· 根 `invoke` 不抛（挂起态返回）· `Command(resume)` 从根直达子图节点 · HITL 后 saver = 根 `''`×3 + 子 `'child:<tid>'`×3 | R-4/R-5 · data-model §5 |
| P-EI | plan | `ExecutionInfo.checkpoint_ns` 值形 | **任务级全链 ns**：根图节点 = `'r:<task-id>'`（非空！）· 子图节点 = `'child:<tid>\|cn:<tid>'` 全链 | **spec 订正 ×3 已落**（US2-2 / FR-008 / Key Entities）· R-2 |

## 4. 设计决策（Decision / Rationale / Alternatives）

### R-1 · 子图执行载体 = 节点 wrapper 调子图自有执行入口（父循环零感知）

- **Decision**: `add_node` 新增「编译产物」接受分支（L3）：`_build_spec` 把 `CompiledGraph`
  形态的 `NodeRecord.action` 包装为 `NodeSpec.run` = **子图 wrapper**——在父任务上下文内以
  补丁 config（ns / checkpointer 继承 / stream 扇出 / 嵌套旗标）调用**子图自有的执行入口**
  （L2 `run_graph` 系 · 经 L3 入口适配），子图终值作为节点结果走**既有合并路径**。
  L2 调度核心（`_run_round` / `_run_graph_loop` / 任务装配）**零子图分支**。
- **Rationale**: ① 上游同构——父循环对子图零感知（子图 = bound runnable + writers 链 ·
  §2 行 1），freegraph 的 `NodeSpec.run` 恰是上游 `task.proc` 的对位载体；② 冻结面最小——
  调度核心不动 ⇒ B7F1/B28F1 既有判据零波及；③ 形态②（节点内调用子图）**零新增机制**
  自然成立（子图 = 可调用编译产物 · 用户 wrapper 照常）；④ 共享键直通 = 输入过滤
  （`subscribes` 对子图 = 父子交集键 · 实证后定）+ 终值合并的涌现结果（D-01 差分钉死）。
- **Alternatives**: (a) 子图内联进父 GraphSpec（通道级合并）——破坏 ns 隔离 / 子图自有
  checkpoint / C26 语义，拒绝；(b) L2 内建嵌套调度器——重造 wrapper 且耦合调度核心，拒绝。
- **开放点（实现轮探针钉死）**: 子图输入过滤面（共享键交集 vs 全量）、终值写回映射
  （上游 `_get_updates`/`_get_root` + `output_keys` 过滤 · `state.py:1495-1505` 对位）。

### R-2 · ns 载体 = L2 新模块 `runtime/_ns.py` · 三表征并存 MUST NOT 统一化

- **Decision**: 新建 `src/freegraph/runtime/_ns.py`（L2 · 目录前缀注册已覆盖 · 注册表零改动 ·
  署名头按 X 原则）：`NS_SEP="|"` / `NS_END=":"` 常量 + `assemble_task_ns`（`parent|name` →
  `+ NS_END + task_id` 两段式 · 上游 `_algo.py:615/624` 逐字）+ `recast_checkpoint_ns`
  （`_internal/_config.py:38-50` 逐字等价）+ `ns_to_stream_tuple`（`split(NS_SEP)` ·
  `_loop.py:367-371`）+ `parent_frame_ns`（`_retry.py:544-570` 剥段等价物）。**三表征**
  （config/saver 字符串 · stream 元组 · `ExecutionInfo` 任务级全链）各自逐字照抄。
- **Rationale**: P-EI/E-a/E-b 实证三表征并存是上游怪癖（原则 XI 纪律② MUST NOT 顺手统一）；
  单一模块 = 单一权威（防四处手拼分隔符）；目录前缀注册 ⇒ 零冻结面改动。
- **Alternatives**: 塞进 `_checkpoint.py`（职责混杂：ns 被调度/中断/stream/xray 五处消费）
  或 L1 contracts（纯逻辑非数据载体 · G2 契约层最小化）——均拒绝。
- **task-id 段载体**: freegraph 既有 task-id 载体（`TaskId = int` 与上游 uuid 形态差异 ⇒
  ns **段结构同构**判据 · 字节级差异登记结构 DIFF · D-04 钉死 · 先例 = blake2b vs xxh3 登记）。

### R-3 · checkpointer 继承 = 复用 `__pregel_checkpointer` 覆盖键（分支②零改动透传）

- **Decision**: 子图 wrapper 把父图**已解析**的 saver 经 config `configurable["__pregel_checkpointer"]`
  传入（上游 `CONFIG_KEY_CHECKPOINTER` 补丁对位 · `_algo.py:737-740`）⇒ 子图
  `_resolve_run_checkpointer` **分支②命中 · 四分支判据零改动**（Q4 已签口径自然保持：
  根图 `True` ⇒ RuntimeError 不经过补丁路径）。子图 `True` 旗标：编译期形状检查
  （`_validate_checkpointer:130`）对子图语境放行（继承旗标语义）· 运行期经分支② 被父
  saver 覆盖。E-56b 复核（FR-021）：ns 载体就位后对 `True`+覆盖组合跑上游对位探针，
  结果二分支落地（自然成立 ⇒ 照抄 + 回溯注记；接缝差异 ⇒ X-01 偏离登记）。
- **Rationale**: 上游运行期继承 = 补丁 config 键（§2 行 5）；freegraph 该键 + 分支②已存在
  （B7F2 交付 · 已签）⇒ **零新机制**；Q4 = A 裁定的最小实现路径。
- **Alternatives**: 给 `CompiledGraph` 加 `parent_saver` 属性直传——绕过已签四分支、破
  B7F2 判词，拒绝。

### R-4 · 跨层中断冒泡 = 嵌套旗标门 + 子层 `__interrupt__` 持久化写 + 根层抑制不变

- **Decision**: ① 新增 L2 嵌套旗标 contextvar（`_ns.py` 或 `_interrupt.py` 内 · wrapper 绑定）
  ——**不引入 GraphBubbleUp 异常家族**（freegraph 异常族已签：`GraphInterrupt ⊂
  FreegraphError` · COMPAT :167）；② 子图执行的 `_run_graph_loop` 抑制门（`superstep.py:2720-2737`）
  加条件「非嵌套 ⇒ 维持现状抑制并挂起；嵌套 ⇒ 先经 `_write_suspend` 等价物把 `__interrupt__`
  持久化到**子层 ns** 的 pending writes，再**重抬**」（上游 `is_nested` 门 `_loop.py:314/1336`
  + runner commit `_runner.py:585-591` 同构）；③ 根层捕获/抑制/`_suspend` 行为**零改动**；
  ④ `__interrupt__` 事件双层级发出：子层事件经 R-9 扇出（ns 元组前缀）· 根层事件走既有
  `_stream_main_loop:1283-1323` 路径（P-hitl 同构）；⑤ interrupt id 派生改经 `from_ns`
  语义（子任务 ns 为输入 · blake2b-128 DIFF 登记保持 · B1F1 载体激活）。
- **Rationale**: P-hitl + 上游 §2 行 8 双证；旗标门 = 最小冻结面（异常族不动 ⇒ COMPAT :167
  判词零波及）；「子层持久化写」是 resume 定向回投的数据基础（缺它则子层挂起态丢失）。
- **Alternatives**: (a) 引入 GraphBubbleUp 家族并重排 GraphInterrupt 父类——破已签异常族
  判词，拒绝；(b) 子层不持久化、resume 时全量重跑——丢子层挂起进度、与上游 commit 机制
  分叉，拒绝。
- **DIFF 登记**: 冒泡门载体 = contextvar 旗标（上游 = `CONFIG_KEY_TASK_ID in config` 派生
  `is_nested`）——结构差异（freegraph 无 TASK_ID config 键对位物）· 行为面同构 · 追认包列明。

### R-5 · resume 定向回投 = RESUMING 旗标 + `__resume__` 写穿透嵌套 + 子层 `interrupt()` 消费

- **Decision**: ① 根 `_resume_graph` 的 `__resume__` put_writes 路径**穿透嵌套**：子图
  wrapper 重入时，子 loop 的任务准备扫描**自身 ns 的 pending writes** 取 `(NULL_TASK_ID,
  RESUME)` 写（上游 `_scratchpad` 三源扫描之全局源 `_algo.py:1291-1298` 对位）；② 新增
  RESUMING 旗标传播（上游 `CONFIG_KEY_RESUMING` `_loop.py:859-872/1068-1074/894` 对位 ·
  经补丁 config 入子层）——子层把重入当**延续**而非新输入；③ 子层 `interrupt()` 消费
  scratchpad resume（既有 `:251-252` 路径 · scratchpad 按子层 ns 隔离建表）；④ **多中断
  resume map（by id）不交付**（Q2 = A · 归 B10F1 余量 · `_resume_graph:3295-3310` 既有
  路径零改动）。
- **Rationale**: 上游三源扫描中全局源 + RESUMING 旗标即可闭合「根 resume → 子节点重跑」
  闭环（P-hitl 实测）；map-by-id 是正交增强（Q2 边界）。
- **Alternatives**: 父层代持子层 resume 队列（需父子耦合状态 · 上游无此机制），拒绝。

### R-6 · `Command.PARENT` 载体 = ParentCommand 符号 + 冒泡重抬 + ns 重写 helper（claim/delivery 归步 23）

- **Decision**: ① L1 `contracts/errors.py` 新增 `ParentCommand(FreegraphError)`（上游
  `errors.py:129` ⊂ GraphBubbleUp 的对位——**父类适配为 FreegraphError**（内核异常族兜住
  承诺 · COMPAT :167 判词保持）· **契约层 49 → 50** + baseline 断言同批 + 追认逐条列明）；
  ② 子图语境节点返回 `Command(graph=PARENT)` ⇒ 不再命中 V-14  blanket 拒绝，改
  `raise ParentCommand(command)`（上游 `state.py:1761` 对位）+ 经 R-4 嵌套通道冒泡 +
  `parent_frame_ns` 重写 helper 就位（`_retry.py:544-570` 对位）；③ **根图语境 V-14 /
  V-20 已签判据一字不改**（US6-3 · 不翻转）；④ **claim/delivery（ns 匹配 → 经父 writers
  投递）与端到端验收 = 步 23 B9F1**（Q1 = A · 本步销账措辞 = 「载体级传播通道」）；
  ⑤ V-14 文案过期措辞「子图属 v2 能力（跨层传播归 C26 · v2）」同批修正（拆分而不删 ·
  v2 已取消）；⑥ Send `__parent__`（V-20）：上游对 `Send(node="__parent__")` 无认领路径
  （行为以 D-13 探针钉死）——本步仅保证「子图语境不再 blanket 拒绝」的通道存在，
  语义归 B9F1。
- **Rationale**: Q1 裁定的字面落地（载体 = 符号 + 冒泡 + 寻址能力；语义 = 步 23）；
  符号本步落 L1 = 避免 B9F1 再破一次冻结面（一次追认覆盖）。
- **Alternatives**: 符号放 L2 `runtime/errors.py`（不动契约计数）——B9F1 公开化时须再搬
  一次（两次冻结面改动），拒绝；等 B9F1 落符号——本步冒泡无载体，拒绝。
- **DIFF 登记**: ParentCommand 父类 = FreegraphError（上游 GraphBubbleUp）· 冒泡门 = 旗标
  （R-4）——均结构差异 · 行为面对位 · 追认包列明。

### R-7 · xray = 拍平+替换（`_draw.py:257-275` 同构）· 签名加宽 `int|bool` · 发现面 = 直接检查

- **Decision**: ① `get_graph(*, xray: bool=False)` 加宽为 `xray: int | bool = False`
  （上游 `main.py:846` 逐字 · **协议孪生 `contracts/protocols.py:419` + `public-api-snapshot.txt`
  同批** · B7F2 先例）；② `_export_graph` 递归：对 action 为编译产物的节点，按
  **替换三条件**（子图节点数 > 1 ∧ 占位存在 ∧ trim 首尾后首尾唯一）拍平——`id = f"{父名}:{子id}"`
  前缀链 · 边端点重写 · 占位边重指；**不满足 ⇒ 保留占位节点**；深度语义 = 正 int 递减 /
  `True`/负 int 不限 / `0`/`False` 不穿透（P-xray）；③ 拍平节点 `Node(id=路径串, name=末段)`
  ——`Node.__post_init__` 仅在 `name is None` 时归一（`contracts/graph.py:209-219`）⇒
  **显式 name 可构造 · 零冻结面破**；④ `draw_mermaid` **零改动**（消费拍平结构 ·
  `_safe_id` 转义已覆盖 `:` · 仅消费核对 · Q3 = A）；⑤ 发现面 = `NodeRecord.action` 为
  `CompiledGraph` 的**直接检查**（上游 `find_subgraph_pregel` 深 BFS lambda 非本地物
  **不复制** —— freegraph 无 RunnableSequence 载体 · 结构 DIFF 登记 · wrapper 形态的子图
  不进 xray/get_subgraphs · 用户自管语义）。
- **Rationale**: P-xray + §2 行 11 双证；拍平 = 上游返回**单一扁平 Graph** 的实测形态
  （非嵌套对象）⇒ freegraph Graph 模型零 schema 变更即可表达 ⇒ Q3「渲染面零改动」成立。
- **Alternatives**: (a) Node.metadata 装嵌套 Graph——与上游拍平形态分叉（渲染面须改），
  拒绝；(b) 深 BFS 发现器照抄——上游 BFS 依赖其 runnable 内部结构，freegraph 载体不同构
  ⇒ 抄了也跑不出同结果，登记 DIFF 而非硬凑。

### R-8 · saver ns 维度 = Sqlite 开列（缺省 `''` 零回归）+ MemorySaver `(thread, ns)` 过滤

- **Decision**: ① SqliteSaver：**表结构已含 `checkpoint_ns` 列且 PK 已含 ns**
  （`sqlite.py:216-225`）⇒ 仅打开查询（get_tuple/list/put/put_writes/_load_writes 接受 ns ·
  **缺省 `''` = 既有行为逐字** ⇒ 存量数据与既有路径零回归）+ `_snapshot_from_row` 重建
  config 时 ns 入 `configurable`；② MemorySaver：`put` 合成的 `snapshot.config` 加 ns 键
  （`memory.py:280-283` 位）+ `get_tuple`/`list` 过滤键 `(thread_id, ns)`；③
  `config_for_checkpoint`（`_checkpoint.py:62-67`）加 `checkpoint_ns` 键（根 = `''` · 子 =
  任务级 ns）；④ **CheckpointTuple 三字段形状零改动**（ns 住 snapshot.config 内 ⇒
  L1 契约面零破）；⑤ serde：ns 为纯字符串 ⇒ `_json.py` 边界表**同批扩展登记**
  （B15F1 X-05 纪律 · 不可互读形态显式失败口径不变）；⑥ `persistence/**` 署名纪律照旧
  （禁上游包名字面量）。
- **Rationale**: 上游 checkpoint 以 `(thread_id, checkpoint_ns, checkpoint_id)` 寻址
  （P-hitl/E-b 实测）；Sqlite 列已在 = 最小改动路径；缺省 `''` 保证 v1 既有断言全绿。
- **Alternatives**: CheckpointTuple 加第四字段——破 B14F1 冻结的「恰三公开字段」，拒绝。

### R-9 · stream 扇出 = DuplexStream 等价物 · B8F2 形状零破

- **Decision**: ① 父图 `subgraphs=True` 运行时，wrapper 把**父 stream 会话的扇出适配器**
  绑入子执行上下文（上游 `CONFIG_KEY_STREAM` + `DuplexStream` 对位 · `_loop.py:149-155/323-324`）：
  子层事件**双落**（子层自有队列〔如子层自身被 stream〕+ 父队列）；② 父队列侧事件 =
  `(ns 元组, 信封)` —— ns 元组 = 子层 loop ns 字符串 `split(NS_SEP)`（root `()` 语义保持 ·
  P-EI/E-a）；③ B8F2 既有包装位（`_stategraph.py:1135-1138` 硬编码 `(())` + `_v2_envelope:715`
  常量 ns）**改为消费真实 ns**——形状（二元元组 / 四键信封 / v2 `ns` 键）零破；④ 事件顺序
  以探针钉死（P-hitl/E-a：子层事件先于父层 update 事件）；⑤ 非 `subgraphs=True` 路径
  ns 弃置 = 既有行为零改动（上游 `_output` 同构）。
- **Rationale**: 上游机制唯一（队列扇出）；B8F2 形状已签冻结 ⇒ 只换值不换形。
- **Alternatives**: 子事件轮末批量合并进父事件（时序与上游分叉 · 破坏 per-event ns 判定），拒绝。

### R-10 · DeltaChannel 写侧三件（FR-029 · Q6 = A）

- **Decision**: ① **计数器账本**：L2 调度侧维护 `dict[通道名, (updates, supersteps)]`
  （上游 `counters_since_delta_snapshot` 对位 · 增量规则照抄：s 恒 +1 · u 仅写入轮 +1 ·
  exiting 防双计 · 快照后归零 · `_loop.py:1111-1124/1154-1155`）；② **双触发谓词**：
  `updates >= snapshot_frequency`（缺省 1000 · freegraph property 已在）或 `supersteps >=
  DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT`（**缺省 5000 源码内置常量** · 零 env 红线 ·
  上游 getenv 不照抄 ⇒ 自研区①既有纪律 · `recursion_limit=10007` 先例）；③ **blob 写**：
  checkpoint 落盘时对判定集通道写 `_DeltaSnapshot(value)`（L1 载体已在 ·
  `contracts/_delta.py:45-57`）+ channel-version bump 对位（`_checkpoint.py:180-201`）；
  ④ **账本键写侧**：L3 调度侧把「本线程 DeltaChannel 通道名集合」写
  `metadata["scheduler"]["delta_channels"]`（b14f1 第二轮 Q1 裁定对位 ⇒ `prune` 跳过判定
  生效 · 读侧 `memory.py:517-565` 零改动）；⑤ 生效判据：`get_delta_channel_history` seed
  真实可读（b14f1 第二轮 Q4 生效条件兑现）；⑥ 计数器入 metadata serde（2 元 list ·
  JSON 往返 · `persistence/_json.py` 边界表同批）。
- **Rationale**: Q6 = A（owner 归本 feature）；上游机制全部有锚点（§2 行 13）；与子图机制
  **正交**（不依赖 ns · 只是同批落库避免 v1 缺口）。
- **Alternatives**: 拆独立 feature——违 Q6 裁定 + v1 全部销账纪律（否则 delta 写侧在
  B30F1（async 镜像）前无人认领），拒绝。

### R-11 · recursion_limit = 值继承 + 各 loop 独立计数（形状移植 · 冻结口径保持）

- **Decision**: 子图 wrapper 的补丁 config **不扣减不共享** limit（merge 继承 · 上游
  `_algo.py:711-714` 同构）；子 loop 以继承值独立计数（上游 `_loop.py:1700-1701` 同构）；
  freegraph **既有冻结口径**（B7F1 §6「上限计执行轮」· B28F1 R-3 边界分叉登记：上游 3 /
  freegraph 2）**保持不动**；D-18 判词 = **形状对位**（谁先错 / 值继承 / 独立计数）而非
  边界数值对位。
- **Rationale**: P-limit×3 + §2 行 12 双证；边界数值分叉是已登记既有事实（MUST NOT 顺手修）。

### R-12 · 治理批（销账 / 追认 / 冻结断言 / 基线）

- **Decision**: 按 spec「破冻结面的回溯修订清单」执行：COMPAT 9 处行 + V-14 文案修正 +
  L 表核对 + `public-api-snapshot.txt`（get_graph 签名加宽 + 契约层 50）+ 冻结断言实测化
  （绿基线 **3722 passed / 16 skipped · 2026-12-14 实测** ⇒ 落地后变红清单逐条
  `文件:行号` + 原因）+ 追认**单签署逐条列明**（`harness/verification/B27F1/manual-verification.md`）
  + Q8 报告 C26 状态列更新 + `harness/features/README.md` 承接行销账。
- **契约面变更清点**（追认包候选 · 全部逐条列明）：① `contracts.__all__` 49 → **50**
  （+`ParentCommand` · R-6）；② `get_graph` 签名 `bool` → `int|bool`（协议孪生同批 · R-7）；
  ③ ns 守卫两处 ValueError 退役（`_state_read.py:57-59` / `superstep.py:3093-3099` ·
  显式失败 ⇒ 真实行为 · 判据**更强**）；④ `get_state(subgraphs=)` NotImplementedError 退役
  （同上）；⑤ `_v2_envelope` ns 常量 ⇒ 真实值（形状零破）。**零变更确认**：runtime.__all__ 32 /
  门面 11 / CheckpointTuple 3 字段 / Graph·Node·Edge schema / B8F2 元组形状 /
  `_resolve_run_checkpointer` 四分支 / 根图 V-14·V-20·D-02 判词。

## 5. NEEDS CLARIFICATION 消解声明

**0 项残留**。Technical Context 无未知项：上游版本钉住（1.2.11 · 实装可跑）· 全部机制有
源码锚点（§2）· 全部行为形状有实测（§3）· 全部口径张力已经冻结裁定表（Q1–Q6）裁决。
实现轮开放点仅两处行为细节（R-1 输入过滤面 / R-6 Send `__parent__` 对位），均已登记
由差分探针钉死（D-01 / D-13）——属「行为断言 MUST 实测」纪律的正常移交，非澄清缺口。