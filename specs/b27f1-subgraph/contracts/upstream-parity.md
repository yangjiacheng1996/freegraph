# 上游对位契约 · B27F1 子图（C26）

**功能块**: B27F1 · **Date**: 2026-12-14（plan 轮 · Phase 1 产物）
**权威来源**: [spec.md](../spec.md)（Upstream Parity 节 · 冻结裁定表 Q1–Q6）·
上游 = `langgraph 1.2.11`（本地 user-site 实装 · 2026-12-14 取证）
**契约性质**: 本文件是 spec「Upstream Parity」表的**契约级副本**（拆分而不删 ·
spec 为唯一权威 · 本文件供实现轮 / 差分用例直接消费）。

---

## 1. 语义点对位表（P-01…P-16 · 副本 + 证据列）

| # | 语义点 | 上游实现（`langgraph 1.2.11` · `路径:行号`） | freegraph 口径 | 关系 | 实测证据 |
|---|---|---|---|---|---|
| P-01 | 编译图作节点（接受面） | `graph/state.py:1404-1406`（`CompiledStateGraph` = `Pregel` 子类）+ `pregel/_read.py:150,187-199`（`PregelNode.subgraphs` 绑定 · `find_subgraph_pregel(bound)`） | `add_node` 接受编译产物 · 绑定载体对位（FR-001） | SAME | specify 轮锚点重核 ✅ |
| P-02 | 两形态通信 | `use-subgraphs.md:34-37`（表 · :36 wrapper / :37 直接作节点）· 小节 :39 / :225 | 形态① 内核机制 · 形态② 用户 wrapper 零新增机制（FR-002/FR-003） | SAME | 文档锚点重核 ✏️（:34-37 非 :30-39） |
| P-03 | `checkpoint_ns` 键名 | `_internal/_constants.py:58`（`sys.intern("checkpoint_ns")`） | config `configurable` 同名键（FR-005） | SAME | 锚点重核 ✅ |
| P-04 | ns 格式与装配 | `_internal/_constants.py:87,89`（`NS_SEP="\|"` / `NS_END=":"`）+ `pregel/_algo.py:549,746,922,1092,1140,1233` + `pregel/main.py:1203-1207`（`task_ns = f"{task.name}{NS_END}{task.id}"` · 父 ns 前缀 `NS_SEP` 链式） | 装配公式照抄含 task-id 段怪癖（FR-005） | SAME | specify 轮探针 E-a/E-b ✅（stream 侧 = 元组每层一元素 · config/saver 侧 = 字符串 `NS_SEP` 连接 · **双表征并存 MUST NOT 统一化**） |
| P-05 | `recast_checkpoint_ns` | `_internal/_config.py:38-50`（剔 task-id 段 · `NS_SEP.join(part.split(NS_END)[0] for part in ns.split(NS_SEP) if not part.isdigit())`） | 等价物照抄（FR-006） | SAME | 锚点重核 ✅（定义位订正 ✏️） |
| P-06 | checkpointer 继承（None / True） | `graph/state.py:1200`（docstring）+ `pregel/main.py:1220,1343`（`CONFIG_KEY_CHECKPOINTER: recurse`）+ `:1397-1412`（`patch_configurable` · `:1406` 条件 `CONFIG_KEY_CHECKPOINT_NS not in config[CONF]`） | 子图 None 继承 / True 旗标上游逐字（FR-019/FR-020 · Q4=A） | SAME | specify 轮探针 E-c ✅（子图无 checkpointer ⇒ 子层 checkpoint 落父图 saver） |
| P-07 | E-56b 路径（True+覆盖 ⇒ `KeyError('checkpoint_ns')`） | `pregel/main.py:2807-2809`（`if self.checkpointer is True:` → `config[CONF][CONFIG_KEY_CHECKPOINT_NS]` 裸读 → `recast_checkpoint_ns(ns)`） | B7F2 已签「不复制 · owner B27F1」⇒ ns 载体就位后复核（FR-021 · X-01 预留） | 待定（Q4 路径冻结 · 结果实测钉） | 锚点重核 ✅（:2808 = KeyError 位） |
| P-08 | 根图 `checkpointer=True` ⇒ `RuntimeError` | B7F2 E-56 已签（2026-12-14 · 上游同款文案逐字） | 根图判据**一字不改**（FR-020 · 回归断言同批 · D-16） | SAME | B7F2 已签判据 |
| P-09 | 跨层中断冒泡 | `errors.py:50,102`（`GraphInterrupt` ⊂ `GraphBubbleUp`）+ `types.py:967-974`（`raise GraphInterrupt((Interrupt.from_ns(value, ns=conf[CONFIG_KEY_CHECKPOINT_NS]),))`）+ `types.py:617`（`from_ns`） | 子图中断带 ns 冒泡（FR-011 · B1F1 `from_ns` 载体激活） | SAME | 锚点重核 ✅ |
| P-10 | resume 回投 | `pregel/_loop.py:903-920`（无 checkpointer ⇒ `RuntimeError("Cannot use Command(resume=...) without checkpointer")` :905-908 · resume-map by xxh3-128 id :910-914 · 多中断未带 id ⇒ RuntimeError :916-920） | ns 定向回投（FR-012）；resume map by id **不随本步销账**（Q2=A · 归 B10F1 余量） | SAME | 锚点重核 ✅ |
| P-11 | `Command.PARENT` | `types.py:848`（`PARENT="__parent__"` · docstring :806）+ `graph/state.py:1464`（输出 mapper `return None`）+ `:1761`（节点返回 ⇒ `raise ParentCommand(command)`）+ `errors.py:129`（`ParentCommand` ⊂ `GraphBubbleUp`）+ `pregel/_retry.py:618-622,753-757`（`cmd.graph in (ns, recast(ns), task.name)` 路由）+ `pregel/_io.py:56-59`（输入侧无父图 ⇒ `InvalidUpdateError("There is no parent graph")`） | **载体级**就位（FR-018 · Q1=A）；语义兑现与验收 = 步 23 B9F1 · 销账措辞 = 「载体级传播通道」 | SAME | 锚点重核 ✅（:1464/:1761 均确认） |
| P-12 | `xray` 递归导出 | `pregel/main.py:845-871`（`xray: int\|bool` · 正 int `xray-1` 递减 · `True`/负 int 不限深 · `0`/`False` falsy 不穿透 · `draw_graph(subgraphs=)`）+ `:1076-1113`（`get_subgraphs`） | 递归数据面照抄（FR-015）；渲染面 = B22F1/B23F1 既有零改动（FR-016 · Q3=A） | SAME | **plan 轮探针 P-xray** ✅（数据面形态 = 拍平 + `:` 路径前缀 id · 见 §3） |
| P-13 | `stream(subgraphs=True)` | `pregel/main.py:2616-2668`（签名）+ `:2933-2994`（子图事件路由） | B8F2 `(ns, 四键信封)` 形状零破 · ns 真实值本体（FR-009） | SAME | specify 轮探针 E-a ✅（root `ns=()` 与上游同构） |
| P-14 | `get_state(subgraphs=True)` | `pregel/main.py:1392-1466`（recast + `get_subgraphs(namespace=recast, recurse=True)` 聚合 · `:1406` ns 缺席条件） | 显式失败 ⇒ 真实行为（FR-010 · 机读行 :179 同批销账 · Y-02 空快照边界沿用） | SAME | specify 轮探针 E-d ✅ |
| P-15 | `Send` 跨层 | B11F1 载体已交付（COMPAT :44）+ 上游 fan-out 施于子图节点（`pregel/_read.py` bound 子图 · 任务装配统一路径） | fan-out 目标 = 子图节点（FR-017 · 载体级 · 描述符契约不破） | SAME | 行为判词实现轮差分钉死（D-12） |
| P-16 | `ExecutionInfo.checkpoint_ns` | `langgraph/runtime.py:27-52`（七字段 · B7F3 已对照）+ 任务级注入 `_algo.py:694-700`（`ExecutionInfo(checkpoint_ns=task_checkpoint_ns,…)`） | 常量 `""` ⇒ **任务级全链 ns 真实值**（FR-008 · L-1 生效 · 机读行 :198 同批） | SAME | **plan 轮探针 P-EI** ✅（根节点 = `'r:<tid>'` 非空 · 子图节点 = 全链） |

> 关系标注纪律（宪法 v1.12.0 三态一致）：本表与 spec「Upstream Parity」表逐字一致；
> P-07 的「待定」= Q4 裁定**路径**已冻结（复核二分支）、**结果**属实现轮实测（D-17）。

## 2. 差分场景组（D-01…D-19 · 实现轮固化判词）

副本见 spec「差分场景组」表（唯一权威）；落点 = `tests/differential/` 新独立 parity
文件（文件局部编号 D-01… · 全仓碰撞扫描留档 · 上游缺席即 skip · B5F2 纪律）。

## 3. plan 轮判别探针台账（2026-12-14 · 上游 `langgraph 1.2.11` 实跑）

> B28F1「plan 轮判别探针订正 spec 表述」先例同款 · 正式判词仍以实现轮差分用例为准。

| # | 探针 | 场景 | 上游实测结论 | 处置 |
|---|---|---|---|---|
| P-xray | `get_graph` 数据面形态 | 三层嵌套（par→mid→sub）· `xray=False/1/2/True/0` | **拍平 + `:` 路径前缀 id**：`xray=1` ⇒ 节点 `mid:inner`（父边界节点 `mid` **不出现** · 被子图入口结构替换 · name 仍 = 子节点名 `inner` · START/END 边重接 `__start__→mid:inner→__end__`）；`xray=2`/`True` ⇒ `mid:inner:sn`（全路径链）；**`xray=0` ≡ `False` = 不穿透**（falsy）；`True` = 不限深 | spec 订正 ×4（P-12 / FR-015 / 重核记录 / US5-2 + Edge Case）——原「bool / `xray<=0` 不限深」对 `0` 不准确 · US5-2 第二处 `xray=True` 笔误 ⇒ `xray=0`。**数据面设计结论：freegraph `Graph` 无需新增嵌套字段即可表达（id = 路径串）⇒ Q3「渲染面零改动」可行** |
| P-limit-1 | recursion_limit 预算模型 | 嵌套（父 1 节点 = 子图 3 轮自环）vs 子图独立 vs 父图直接自环 · limit 扫 2–8 | 三者边界**完全相同**（2,3 error / ≥4 OK）⇒ **子图步数不消耗父图预算**（共享预算模型排除） | D-18 判词输入（形状 = 各层独立计数） |
| P-limit-2 | 预算 vs 继承值判别 | 父 3 任务 + 子图需 8 轮 · limit=5/9/10 | `limit=5` **error** · `limit=9/10` OK ⇒ **子图继承父图 limit 值**（非独立缺省 10007）· 各层按继承值独立计数 | D-18 判词输入（值继承 + 独立计数） |
| P-limit-3 | （标定） | B28F1 R-3 既有分叉复核 | 上游线性边界 3 / freegraph 冻结口径 2（「上限计执行轮」）维持 | freegraph **保持冻结口径** · D-18 只比对形状不比对边界数值 · MUST NOT 顺手修（越界） |
| P-hitl | plan | 嵌套中断可观察形状（子图节点内 `interrupt` · 父挂 saver） | 中断轮 `subgraphs=True` 流 = **子层与根层各一条 `__interrupt__` 信封事件**（同一 `Interrupt` 载荷 · id = 32-hex ns 派生）· 根 `invoke` **不抛异常**（挂起态返回）· `Command(resume=10)` 从根直达子图节点（`x: 0+10` ✓）· HITL 后 saver = 3 根 ns `''` + 3 子 ns `'child:<tid>'` | R-4 / R-5 判词输入 · data-model §5 |
| P-EI | plan | `Runtime.execution_info.checkpoint_ns` 值形（根节点 + 子图节点各一） | **任务级全链 ns**：根图节点 = `'r:ced58989-…'`（**非空** · `节点名:task-id`）· 子图节点 = `'child:4f2464c0-…\|cn:d193d1b2-…'`（根至本任务全链） | **spec 订正 ×3 已落**（US2-2 / FR-008 / Key Entities——原「根图节点 = 根 ns」不精确）· R-2 三表征 |

## 4. 偏离登记（副本 · 唯一权威 = spec）

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| X-01 | （预留 · Q4 复核后定） | B7F2 E-56b 注记「`KeyError('checkpoint_ns')` 不复制」（owner B27F1） | 复核二分支（spec FR-021）：自然成立 ⇒ 撤销本条（注记保留）；分层接缝差异 ⇒ ② 更严失败信号或结构 DIFF + 理由 | B27F1 · 追认包一次签署逐条列明 |

> 预期新增偏离 = **0**（全 SAME 目标）；已签口径翻转走 spec「破冻结面的回溯修订清单」
> （判据不弱于原判据 · v1.14.0）。