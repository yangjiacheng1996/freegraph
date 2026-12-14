# 子图运行期契约 · B27F1

**功能块**: B27F1 · **Date**: 2026-12-14（plan 轮 Phase 1 产物）
**权威来源**: [spec.md](../spec.md)（FR-001…FR-029 · 冻结裁定表 Q1–Q6）·
[research.md](../research.md)（R-1…R-12）· [data-model.md](../data-model.md)（实体 · F-1…F-12）
**契约性质**: 实现轮 MUST 逐条满足；`tests/contracts/test_b27f1_contracts.py` 承载可机检部分；
人工部分落 `harness/verification/B27F1/manual-verification.md`。

---

## I-1 · ns 装配判定式（FR-005 · P-03/P-04）

子任务 ns 两段式装配（上游 `_algo.py:615/624` 逐字）：

```
checkpoint_ns(task)      = parent_ns + NS_SEP + node_name   （parent_ns == "" 时无前缀段）
task_checkpoint_ns(task) = checkpoint_ns(task) + NS_END + task_id
```

- **判据**：`runtime/_ns.py::assemble_task_ns` 对 (parent_ns, name, task_id) 三参数的输出
  与上式逐字一致；根 loop ns = `''`；`NS_SEP="|"` / `NS_END=":"` / 键名 `"checkpoint_ns"`
  三常量逐字（D-04 对拍）。
- **recast**：`recast_checkpoint_ns` ≡ 上游 `_internal/_config.py:38-50` 表达式逐字（剔
  task-id 段与数字段）。

## I-2 · 三表征并存（FR-005/008/009 · P-EI/E-a/E-b）

config/saver 侧 = `str` · stream 事件侧 = `tuple`（每层一元素）· `ExecutionInfo` 侧 =
任务级全链 `str`（**根节点非空** = `'r:<tid>'`）。

- **判据**：同一运行中三处取值互不换算、各自逐字对位上游（D-04/D-09 + EI 断言）；
  任何「统一化」重构 = 违例（MUST NOT）。

## I-3 · 父循环零感知（R-1 · 形态①核心）

L2 调度核心（`_run_round` / `_run_graph_loop` / 任务装配 / fanout 解析）**零子图专用
分支**；子图语义全部位于 wrapper（`NodeSpec.run`）+ 补丁 config + contextvar。

- **判据**：① 无子图图的执行路径逐字不变（既有全套断言零回退 = Green Baseline 对照）；
  ② 代码走查：调度核心无 `CompiledGraph`/ns 类型判定（ns 仅经 config/contextvar 流动）。

## I-4 · checkpointer 继承（FR-019/020 · Q4 = A · P-06/P-08）

- 子图 `compile()`（None）作子图运行 ⇒ 落父图已解析 saver（经 `__pregel_checkpointer`
  补丁 ⇒ `_resolve_run_checkpointer` **分支②** · 四分支判词零改动）。
- 子图 `compile(checkpointer=True)` ⇒ 继承旗标合法（分支② 被父 saver 覆盖 · 不触根图失败）。
- **根图** `True` ⇒ `RuntimeError("checkpointer=True cannot be used for root graphs.")`
  文案逐字（F-7 · 回归断言同批钉死 · D-16）。
- E-56b 复核（FR-021）：ns 载体就位后对 `True`+覆盖组合跑上游对位探针 ⇒ 二分支落地
  （自然成立 = 照抄+回溯注记；接缝差异 = X-01 登记+追认）· D-17 判词按结果落。

## I-5 · 跨层中断冒泡（FR-011 · Q2 = A 本体 · P-hitl）

1. 子层 `interrupt()` 无 resume ⇒ `GraphInterrupt((Interrupt(value, id),))` · id = **ns
   派生**（`from_ns` 语义 · blake2b-128 · DIFF 登记保持）。
2. 嵌套执行 ⇒ 子层**不抑制**：先经持久化写把 `__interrupt__` 落**子层 ns** pending
   writes，再重抬（根层捕获/抑制/挂起路径**零改动**）。
3. 可观察形状：中断轮 `subgraphs=True` 流 = 子层与根层**各一条** `__interrupt__` 信封
   事件（同一 Interrupt · 子层先）；根 `invoke` **不抛异常**（挂起态返回）。
4. 根图无 checkpointer 时 resume ⇒ 失败信号与 B10F1 既有口径一致（不静默降级 · D-08）。

- **判据**：D-06/D-07 对拍 + 上述 4 条逐条断言（三层嵌套覆盖第 2/3 条）。

## I-6 · resume 定向回投（FR-012 · R-5）

根 `Command(resume=v)` ⇒ `__resume__` 写穿透嵌套 ⇒ 子层任务准备扫描自身 ns 取全局
resume 写 ⇒ 子层 `interrupt()` 返回 v（**从节点起点重跑**）⇒ RESUMING 旗标使子层把
重入当延续。

- **边界守卫**：多中断 `resume` map（by id）**零改动**（`_resume_graph:3295-3310` 既有
  路径 = F-9 族 · Q2 裁定归 B10F1）——实现触碰该路径 = 违例。
- **判据**：D-06/D-07（含 resume 后子层多中断只回投其一的场景？——**否**：单中断场景
  为本步判据；多中断 by id 行为维持 B10F1 现状断言）。

## I-7 · PARENT 载体（FR-018 · Q1 = A）

- 子图语境节点返回 `Command(graph=PARENT)` ⇒ `raise ParentCommand(command)`（L1 新符号
  ⊂ `FreegraphError` · F-3 计数 49→50）+ 经嵌套通道冒泡 + `parent_frame_ns` 剥段 helper
  就位（上游 `_retry.py:544-570` 语义对位）。
- **根图语境 V-14 / V-20 判词一字不改**（F-8 · US6-3）；V-14 过期文案「子图属 v2 能力」
  修正属措辞批（拆分而不删）。
- **边界守卫**：claim/delivery（ns 匹配 → 经父 writers 投递）与端到端 PARENT 语义验收
  **不在本步**（步 23 B9F1）——本步实现投递语义 = 越界违例；COMPAT 销账措辞 MUST =
  「载体级传播通道」。
- Send `__parent__`（V-20）：上游对位行为以 D-13 探针钉死；本步仅保证子图语境通道存在。

## I-8 · xray 拍平数据面（FR-015/016 · Q3 = A · P-xray）

1. 签名 `get_graph(*, xray: int | bool = False)`（孪生 `protocols.py:419` +
   `public-api-snapshot.txt` 同批）。
2. 深度语义：正 int 递减 · `True`/负 int 不限 · **`0`/`False` 不穿透**（falsy）。
3. 替换三条件（缺一保留占位）：子图节点数 > 1 ∧ 占位存在 ∧ trim 首尾后首尾唯一。
4. 拍平形态：`id = "父:子[:孙…]"` `:` 前缀链 · `name` = 末段（显式构造 · F-5 零破）·
   边端点同缀 · 占位边重指。
5. 渲染面**零改动**：`draw_mermaid()` 对拍平结构直接出图（`_safe_id` 转义抽验）。

## I-9 · saver ns 维度（FR-007 · R-8）

- 双后端：checkpoint 以 `(thread_id, ns)` 寻址；Sqlite 查询开列**缺省 `''` = 既有行为
  逐字**（F-10 零 schema 变更 · 存量零回归）；MemorySaver 过滤键 `(thread, ns)`。
- `CheckpointTuple` 三字段形状零破（F-4 · ns 住 `snapshot.config`）。
- serde：ns 纯字符串 JSON 安全；delta 计数器 2 元 list；边界表同批扩展（B15F1 X-05
  纪律 · 不可互读形态显式失败口径不变）。

## I-10 · stream 扇出（FR-009 · R-9 · P-hitl/E-a）

- B8F2 `(ns, 四键信封)` 形状**零破**（F-6）；root `ns=()` 语义保持；v2 信封 `ns` 键同批
  换真实值。
- 子层事件双落（子层队列 + 父队列 · ns 元组 = 子层 loop ns `split(NS_SEP)`）；顺序 =
  子层事件先于父层 update 事件（探针钉死）。
- 非 `subgraphs=True` 路径**零改动**（ns 弃置 = 既有行为）。

## I-11 · DeltaChannel 写侧（FR-029 · Q6 = A · R-10）

- 双触发谓词：`updates >= snapshot_frequency`（缺省 1000）或 `supersteps >= 5000`
  （**源码内置常量** · 零 env · 上游 getenv 不照抄）。
- 计数器增量规则逐字：supersteps 恒 +1 · updates 仅写入轮 +1 · exiting 防双计 ·
  快照后归零。
- blob 落位 `_DeltaSnapshot(value)`（+ version bump）；`metadata["scheduler"]
  ["delta_channels"]` 键 additive 写侧（F-11）⇒ `prune` 跳过判定生效（读侧零改动）。
- 生效判据：`get_delta_channel_history` seed 真实可读（b14f1 第二轮 Q4 条件兑现）。

## I-12 · recursion_limit 形状（D-18 · R-11 · P-limit×3）

- limit 值经 config **继承不扣减**；各层 loop **独立计数**（子层不消耗父层预算）。
- freegraph 冻结口径（「上限计执行轮」· B28F1 R-3 边界分叉登记）**保持**——D-18 判词 =
  形状对位（值继承/独立计数/谁先错）≠ 边界数值对位；MUST NOT 顺手修。

## I-13 · 纪律不变量（FR-025…028）

- 零依赖（`dependencies == []`）/ 零出站 / 零 env；子图运行期 / ns 载体 / saver 载荷
  零第三方 import。
- G25：新文件仅 `runtime/_ns.py`（目录前缀注册覆盖 · 注册表零改动）；L3 无横向 import。
- 署名头（原则 X）：新文件 + 新测试文件全带。
- `persistence/**` 禁上游包名字面量（B14F1 X-09 门禁照旧）。
- F-1…F-12 负向守卫**恒绿**（WP-0 先行）；`harness/demo/target.py` 零改动（G29）；
  `graph_core.py` 既有 A/B 组判据零改动。

---

## 判定式 → 上游等价映射（实现轮对拍母版）

| 本契约 | 上游母版（`langgraph 1.2.11`） |
|---|---|
| I-1 装配式 | `_algo.py:549/615/616-623/624` · `_config.py:38-50` |
| I-2 三表征 | `_loop.py:367-371`（元组）· `_algo.py:694-700`（EI）· P-EI/E-a/E-b |
| I-4 继承 | `_algo.py:737-740` · `main.py:2579-2586` · `state.py:1200` |
| I-5 冒泡 | `types.py:950-974/617-618` · `_runner.py:585-591/669-690` · `_loop.py:314/1336` · P-hitl |
| I-6 回投 | `_loop.py:903-931` · `_algo.py:1280-1345` · `types.py:955-965` |
| I-7 PARENT | `state.py:1749-1762` · `_retry.py:544-570/618-631` · `_io.py:56-59` |
| I-8 xray | `main.py:845-871/1076-1113` · `_draw.py:257-275` · P-xray |
| I-9 saver | checkpoint 寻址 `(thread_id, checkpoint_ns, checkpoint_id)` · E-b/P-hitl |
| I-10 扇出 | `main.py:2933-2934` · `_loop.py:149-155/323-324/1380-1414` · `main.py:4184-4243` |
| I-11 delta | `delta.py:159-202` · `_checkpoint.py:50-71/180-201` · `_loop.py:1111-1124/1154-1155` |
| I-12 limit | `_loop.py:1700-1701/606-609` · `_algo.py:711-714` · P-limit×3 |