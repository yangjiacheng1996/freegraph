# B27F1 人工验证记录（manual-verification.md）

> **状态**：**已签署（2026-12-15）** —— T028 遗留问题节 / T040 治理闭环附节 /
> T041 正文 + 追认签署节全部落盘 · 发起者经会话指令确认「人工验收通过
> （总闸口 8 · 失败 0 · 跳过 0 ⇒ PASS）……该签的就签」⇒ §6 全部条目生效
> （FR-024 · v1.18.x 计数口径 · 转录留痕见 §6.8）。

## 1. 验证环境

- **Python 3.11.16** · 仓库 `.venv`（Linux）· 测试命令 `.venv/bin/python -m pytest tests/ -q`。
- **上游对照侧**：`.venv` 内 `langgraph 1.2.11`（差分测试在 `.venv` 内跑）；
  python3.12 user-site 同源 1.2.11（探针轮）。
- **依赖面**：freegraph 零第三方运行时依赖（`dependencies == []`）；差分对照属
  **验证工具链**（非 freegraph 依赖 · B5F2 纪律：上游缺席即 skip）。
- **已知环境缺席**：`langgraph.checkpoint.sqlite` 未装于 `.venv` ⇒ D-05 恒 skip
  （§4.2 登记）。

## 2. 验证步骤与实测输出

### 2.1 全量回归（T050 ① · 终验）

```
$ .venv/bin/python -m pytest tests/ -q
3835 passed, 17 skipped, 17 warnings in 211.38s
```

基线对照 = **3722 passed / 16 skipped**（T001 复跑确认）⇒ 净增 = 本 feature 新增
用例（ns / HITL / 继承 / xray / 载体 / delta 写侧 / 守卫 / 差分 / 人工记录守卫）
+ **1 skip 增量 = D-05**（Sqlite 上游缺席 · §4.2）· **零非登记回退**。

### 2.2 差分全集（`pytest tests/differential/test_b27f1_subgraph_parity.py -q`）

```
20 passed, 1 skipped in 1.54s
SKIPPED [1] tests/differential/test_b27f1_subgraph_parity.py:296:
  could not import 'langgraph.checkpoint.sqlite': No module named 'langgraph.checkpoint.sqlite'
```

判词汇总见 §5.3（D-01…D-19 全集 19/19 · 含 D-13b 子用例）。

### 2.3 一键验收（`harness/verification/B27F1/acceptance.py`）

```
[PASS] A1   两形态 + 复用（FR-001 · SC-001）                25 passed in 0.93s
[PASS] A2   ns 四件：装配式 / 载体 / stream / get_state     19 passed, 1 skipped in 0.94s
[PASS] A3   跨层 interrupt / resume                         9 passed in 0.89s
[PASS] A4   checkpointer 继承（Q4 = A）                     10 passed in 0.89s
[PASS] A5   get_graph(xray=…) 递归数据面（Q3 = A）          9 passed in 0.67s
[PASS] A6   Send / Command.PARENT 载体（Q1 = A）            9 passed in 0.73s
[PASS] A7   DeltaChannel 写侧 + recursion_limit 形状        10 passed in 0.79s
[PASS] A8   冻结面 + 门禁（F-1…F-12 · G7 = 50）            215 passed in 5.29s
总闸口 8 · 失败 0 · 跳过 0 ⇒ **PASS**
```

（A2 的 1 skipped = D-05 · 上游 sqlite 缺席即 skip。）

### 2.4 fake 轮（脚本化确定性场景）

B27F1 **无模型依赖** ⇒ fake 轮 = 脚本化确定性子图场景。三个转录：

**① quickstart §1.1–§1.8 逐条实跑（T050 ④ · 2026-12-15 实跑转录）**：

```
§1.1 PASS 形态① 编译产物作节点: invoke({'x':1}) == {'x':2}
§1.2 PASS 形态② 节点内调用: {'v':'hi'} -> {'v':'HI'}
§1.3 PASS ns 四件: stream ns 子层先/根后 [('child:078056848f74c2f1894c9376bd7b77cb',), ()]
  · saver keys=['', 'child:078056848f74c2f1894c9376bd7b77cb'] · get_state(subgraphs=True)=StateSnapshot
§1.4 PASS 跨层 interrupt/resume: 挂起态返回 + resume=10 定向回投 -> x=10
§1.5 PASS xray: xray=1 拍平 ['__end__', '__start__', 'child:sn'] · 缺省不穿透
  ['__end__', '__start__', 'child'] · draw_mermaid 渲染面零改动
§1.6 PASS Send->子图节点(x=6) + 子图 Command(PARENT) => ParentCommand 冒泡（载体级）
§1.7 PASS 继承: 子层落父 saver + 根图 True => RuntimeError 文案逐字
§1.8 PASS delta 写侧: blob 落位 + seed 真实可读 + prune 跳过
quickstart §1.1–§1.8 全部通过（8/8）
```

（§1.8 以 `snapshot_frequency=2` 小阈值替身驱动触发；缺省 1000 / 5000 判据面由
`tests/runtime/test_b27f1_delta_write_side.py` 承载。）

**② demo（`harness/demo/graph_core.py` · B 组新增用例组 · 既有 A 组零改动）**：

```
[B1 子图 · C26（B27F1）]
  ✔ B27F1 编译产物作节点：子图 bump 生效（1+1=2）
  ✔ B27F1 Send→子图节点：子图以 Send.arg 为输入（5+1=6）
  ✔ B27F1 跨层中断：根层 invoke 返回挂起态（不抛）
  ✔ B27F1 resume 定向回投子图中断节点
  ✔ B27F1 resume 后子图节点从起点重跑（0+10=10）
  ✔ B27F1 ns 贯穿：根维度 '' 在位
  ✔ B27F1 ns 贯穿：子层 'child:<段>' 恰一（继承父 saver 的证据）
  ✔ B27F1 xray=True：子图节点以 'child:' 前缀拍平进父图
  ✔ B27F1 默认深度：子图内部不穿透（占位节点保持）
  ✔ B27F1 ParentCommand 载体携带原 Command（claim/delivery = B9F1）
断言 48 条 · 通过 48 · 失败 0
结论：PASS
```

**③ 门禁面**（G7 = 50 · 矩阵 57 行 · 十三条架构门禁 · 冻结守卫 F-1…F-12）=
A8 闸口 215 passed（§2.3）+ 全量回归（§2.1）。

### 2.5 真实模型轮（C2 处置 · 显式登记 · MUST NOT 静默缺位）

B27F1 场景**全部为模型无关的确定性子图逻辑**（编译产物作节点 / ns 贯穿 /
跨层 interrupt / xray / 载体 / delta 写侧 —— 无任何 LLM 调用路径）⇒
**真实模型轮不适用**（显式登记 · MUST NOT 静默择一 · B29F1/B28F1 同款口径）。
替代口径 = **fake 轮 / 脚本化确定性场景（§2.4 ①②）+ 差分全绿（§2.2）**；
项目级真实模型面由 **B25F1 终验双跑**覆盖（步 30 · W5 接线：最终验收覆盖子图 ·
fan-out 描述符 GAP-1…5 核验不变）。

## 3. 结论

- **功能面**：FR-001…FR-029 全部落地并有测试承载（单元 + 差分 + demo +
  quickstart 四独立证据面）；SC-001…SC-010 逐条可判定通过。
- **上游对位**：差分 D-01…D-19 全集 **19/19** 判词落定（§5.3）：SAME 为主 ·
  DIFF 2 处均为**已签冻结裁定的边界**（Q1 载体级 · Send `__parent__` 显式失败面）·
  1 skip = 环境缺席纪律。
- **冻结面**：唯一计划内计数变更 = F-3（契约层 49 → 50 · +`ParentCommand`）；
  其余变红断言 **15 处全部同批基线更新**（§5.1 · 拆分而不删 · 判据不弱化）。
- **治理面**：承接清单 **15/15** 三态记录零遗漏（§5.2）· D 编号碰撞扫描留档
  （§5.5）· COMPAT/README/Q8/立项书/spec 注记批全部落盘（T038/T039）。
- **门禁**：未签署前 MUST NOT 合入（§6）。

## 4. 遗留问题

### 4.1 E-56b 复核结果（T028 · FR-021 · Q4 二分支 · 2026-12-15）

**探针**：`tests/differential/test_b27f1_subgraph_parity.py::test_d17_e56b_path_recheck`
+ `tests/facade/test_b27f1_inherit.py::test_us4_2_child_true_flag_legal`。

**结论 = 上游同款行为自然成立**（Q4 分支①）：

- freegraph 子图语境**恒**补丁 `checkpoint_ns` + `__pregel_checkpointer`
  （wrapper · data-model §1.3 键表）⇒ 子图 `checkpointer=True` 旗标经
  `_resolve_run_checkpointer` **分支②**（config 覆盖）命中 ⇒ 继承父 saver
  合法 ⇒ **不触达分支③**（根图 `RuntimeError` 判词不受波及 · D-16 回归绿）；
- 上游 `KeyError('checkpoint_ns')` 路径（`main.py:2807-2809`）的触发前提
  （裸 config 无 ns）在 freegraph 子图语境**不存在** ⇒ 「KeyError 不复制」
  注记（B7F2 · COMPAT :37）语义**保持为真**；
- **X-01 处置 = 无需偏离登记**（行为面对位 · D-17 判词 SAME · 载体差异
  随追认包列明）；`_resolve_run_checkpointer` docstring 注记已同批更新
  （拆分而不删 · 2026-12-15）。

### 4.2 D-05（Sqlite 差分）恒 skip

`.venv` 无 `langgraph.checkpoint.sqlite` ⇒ 按「缺席即 skip」纪律接受（B5F2）；
CI 环境（装上游 sqlite 包）自动真跑。freegraph 侧 Sqlite ns 维度判据由
`tests/persistence/test_b27f1_ns_roundtrip.py` 承载（不依赖上游包）。

### 4.3 Sqlite serde 门禁边界（delta blob · 登记 · 发起者决策项）

delta 通道达触发阈值且后端为 Sqlite 时，blob = `_DeltaSnapshot` 实例 ⇒ B15F1
裁定 16 门禁（允许清单外 ⇒ `TypeError` · 消息点名 `with_allowlist`）**签制面
保持不变** ⇒ 显式失败。**MemorySaver 全链可用**（B27F1 判据面全承载 · §2.4 ①）。
门禁放宽（`_DeltaSnapshot` 入内置清单）= 后续增量 · 归发起者决策。

### 4.4 上游 stream+subgraphs+max_concurrency 死锁怪癖（规避登记）

`langgraph 1.2.11` 的 `stream(subgraphs=True)` + `max_concurrency=1` + 中断 ⇒
上游 `_runner.py:283` `concurrent.futures.wait` **死锁**（无 mc 正常）⇒ 差分
stream+subgraphs 场景（D-09）两侧一律**不带** `max_concurrency`（上游自身缺陷
不适用怪癖照抄纪律 · D-09 docstring 已登记 · 2026-12-15 探针实证）。

### 4.5 D-19 上游 blob 注入近似判词

上游 `InMemorySaver.put` 对注入 `channel_values` 的丢弃行为（Beta serde 面 ·
探针 2026-12-15 实证）⇒ 上游真实 blob 端到端对拍不可达 ⇒ D-19 上游侧做
**seed 缺席形状对拍**（B14F1 D-19 判据复确认）· 写侧落位以 **freegraph 实证
承载**（MUST NOT 假装做过真实对拍 · 测试 docstring 已登记）。

## 5. 治理闭环（T040 / T049）

### 5.1 冻结断言实测化表（绿基线对照 · 变红断言逐条 · 全部拆分而不删）

对照基线 **3722/16** ⇒ 实施轮变红断言 **15 处（代码/测试）+ 1 处（数据）**，
逐条 `文件:行号` + 原因 + 处置（判据均**不弱于原判据** · v1.11.0/v1.14.0）：

| # | 位置 | 原因 | 处置 |
|---|---|---|---|
| 1 | `tests/contracts/test_architecture.py:558` + `:565-609` + `:900-940`（两份期望集合 + 计数 + docstring） | 契约层 49→50（+`ParentCommand`） | 同批加入期望集（只增不删）· 计数恰等保持 |
| 2 | `tests/contracts/test_b15f1_contracts.py:87-94`（异常类精确集合） | +`ParentCommand ⊂ FreegraphError`（合法加性） | 集合同批 +1 · 精确断言保持 |
| 3 | `tests/contracts/test_b16f1_contracts.py:73-80`（同上） | 同上 | 同上 |
| 4 | `tests/contracts/test_b19f1_contracts.py:85`（子进程 payload） | `contracts` 49→50 | 基线注记 + 50 |
| 5 | `tests/contracts/test_b24f1_compat.py:59`（矩阵行数） | COMPAT 矩阵 +`ParentCommand` 行（56→57） | 基线注记 + 57 |
| 6 | `tests/facade/test_facade_gates.py`（集合相等 ×2 + 白名单） | 矩阵缺 `ParentCommand` 行；`GraphRunStream` 措辞重读破「逐字未改」 | COMPAT.md 加行（数据侧）+ 新增 `MATRIX_ROWS_UPDATABLE_BY_B27F1 = {"GraphRunStream"}`（先例模式 · 只放行差异说明列） |
| 7 | `tests/runtime/test_b27f1_freeze_guards.py` F-3 | **计划内唯一计数变更**（49→50 · T035 同批翻转） | `== 50` + `"ParentCommand" in __all__`（原断言拆分注记） |
| 8 | `tests/runtime/test_b29f1_freeze_guards.py:234`（F-12 键集） | +`delta_channels`（additive · F-11） | 键集 +1 · 既有 5 键零改动注记 |
| 9 | `tests/runtime/test_command_purity.py:403`（构造签名字段表） | +`delta_counters`（带缺省工厂语义） | 字段表 +1 · 「零参构造合法」判据保持 |
| 10 | `tests/runtime/test_superstep_concurrency.py:632`（同判据第二处 · 双列表） | 同上 | 同上（docstring 加性注记） |
| 11 | `tests/runtime/test_interrupt_contract.py:130`（L1 期望集合） | +`ParentCommand` | 集合同批 +1 |
| 12 | `tests/runtime/test_read_contract.py:71`（`CONTRACT_SYMBOL_COUNT`） | 49→50 | 基线注记 + 50 |
| 13 | `harness/verification/B8F1/acceptance.py:769`（A8 计数） | `(49,11,32)`→`(50,11,32)` | 基线注记同批 |
| 14 | `harness/verification/B8F2/acceptance.py:321/:496`（V13） | 49→50 + 标题数字 | 基线注记同批 |
| 15 | `harness/verification/B24F1/acceptance.py:116`（A2 机读段行数） | 56→57 | 基线注记同批 |
| 16 | `COMPAT.md` 机读段（数据侧 · 非断言） | 矩阵缺契约层新符号行 | +`ParentCommand` 行（含上游 `errors.py:129-134` 锚点 · 门禁 :1537 行号判据满足） |

### 5.2 承接清单 15/15 三态记录（零遗漏 · 落点可追溯）

三态 = **销账**（余量兑现）/ **再读**（已签口径按交付事实重读）/ **措辞重读**
（Q7/C1 专项：能力边界现状化 + 具名承接方）。清单权威 = spec「承接核对清单
（15 条）」:85-101。

| # | 来源 | 三态 | 落点（2026-12-15 实施轮） |
|---|---|---|---|
| 1 | COMPAT :59（B27F1 行） | **销账** | ✅ 交付注记（含「传播」→「载体级传播通道」Q1 措辞） |
| 2 | COMPAT :107（步 22） | **销账** | ✅ 已交付注记（差分/验收指针） |
| 3 | COMPAT :117 / :148 | **:117 = 历史事实保持不改措辞**（A1 · 本行即三态记录）；**:148 = 再读**（✅ 三下游依赖解锁注记） | 本表 + COMPAT :148 行 |
| 4 | COMPAT :36（B7F1） | **销账**（依赖解锁 · 措辞不越界：销账归属 = B27F1） | COMPAT :36 行 |
| 5 | COMPAT :37（B7F2 E-56b） | **再读**（T028 复核结果注记 · X-01 无需登记） | COMPAT :37 行 + §4.1 |
| 6 | COMPAT :38（B7F3 L-1） | **销账**（`checkpoint_ns` 真实值） | COMPAT :38 行 + b7f3 spec :1146 |
| 7 | COMPAT :40（B8F2） | **销账**（子图运行期本体）+ 余量措辞（Q7/C1） | COMPAT :40 行 |
| 8 | COMPAT :42-43（B9F1/B10F1） | **再读**（载体已交付 · **不重复销账** / 「依赖登记」重读） | COMPAT :42-43 行 |
| 9 | COMPAT :46-47（B14F1/B15F1） | **销账**（ns + delta 写侧 · owner 收敛 = B27F1 · Q6） | COMPAT :46-47 行 + serde 门禁边界 §4.3 |
| 10 | COMPAT :50（B22F1） | **销账**（xray 数据面 · 渲染消费核对归该步 W3） | COMPAT :50 行 |
| 11 | COMPAT :164（`Command` 行） | **措辞重读**（语义段② 销账 = 「载体级传播通道」· V-14/V-20 判词不翻转注记） | COMPAT :164 行 |
| 12 | COMPAT :179（`CompiledGraph` 行） | **销账**（`get_state(subgraphs=)`） | COMPAT :179 行 |
| 13 | README :128/:140/:181/:197（+:216/:366） | **再读**（✅ 标记 ×6 + B7F1 余量行归属收敛 ×2） | `harness/features/README.md` |
| 14 | B16F1/B14F1/B7F3 spec L 表（+B15F1/B8F2 关联行） | **销账**（✅ 注记同批） | b7f3 :1146 · b14f1 I-1/I-5/I-10 · b15f1 get_state 块 · b16f1 :1297 · b8f2 :944/:965/:1015 |
| 15 | COMPAT :199 + `run_stream.py:21/66/123`（C1 · Q7 = A） | **措辞重读**（恒空 = 能力边界现状 · 具名承接方 = B8F2 后续增量 sync v3 StreamMux · 本步零改动） | COMPAT :199 行 + run_stream.py 三处 + `MATRIX_ROWS_UPDATABLE_BY_B27F1` |

### 5.3 差分判词汇总表（D-01…D-19 全集 19/19 · 21 个测试函数）

| 编号 | 场景 | 判词 | 备注 |
|---|---|---|---|
| D-01 | 形态① 编译产物作节点 | **SAME** | 共享键直通 |
| D-02 | 形态② 节点内 wrapper | **SAME** | 用户自写映射 |
| D-03a | 同一实例复用两父图 | **SAME** | 隔离边界（KR-8 无共享可变态） |
| D-03b | 同一父图两位置复用 | **SAME** | 归约怪癖三重叠加上游同款（MUST NOT 顺手修） |
| D-04 | saver 载荷 ns | **SAME** | 段结构判据（DIFF ④ 字节形态差异已登记 · §6.1） |
| D-05 | Sqlite ns 往返 | **SKIP** | 上游 sqlite 缺席（§4.2 · 缺席即 skip 纪律） |
| D-06 | 跨层 interrupt/resume | **SAME** | 冒泡信封同 id · resume 定向回投 |
| D-07 | 三层嵌套中断/恢复 | **SAME** | 逐层 ns（内 2 段 → 中 1 段 → 根 `()`） |
| D-08 | 无 saver resume 失败信号 | **SAME** | 上游文案母版（`_loop.py:905-908` · B10F1 口径 · 不静默降级） |
| D-09 | stream ns 元组 | **SAME** | 子层事件先/根后（§4.4 上游死锁怪癖规避注记） |
| D-10 | xray 四深度 + 歧义边界 | **SAME** | 节点/边集合逐项一致（P-xray 实证形状） |
| D-11 | `get_state(subgraphs=True)` 聚合 | **SAME** | 上游探针 C 形状（聚合挂 `task.state`） |
| D-12 | `Send`→子图节点 fan-out | **SAME** | B11F1 描述符契约零破 |
| D-13 | 子图 `Command(PARENT)` | **DIFF（登记 · Q1）** | 上游 = 投递父状态 · freegraph = `ParentCommand` 载体级冒泡 · claim/delivery = 步 23 B9F1 |
| D-13b | `Send(node="__parent__")` 上游对位 | **DIFF（登记）** | 上游 = warning+忽略（图继续）· freegraph = V-19 显式失败（既有更严基线 · 子图语境 V-20 blanket 拒绝已撤） |
| D-14 | `None` 继承父 saver | **SAME** | 子层 checkpoint 落父 saver |
| D-15 | 子图 `True` 旗标合法 | **SAME** | 继承（分支②命中） |
| D-16 | 根图 `True` ⇒ `RuntimeError` | **SAME** | 文案逐字（B7F2 已签判词回归 · F-8） |
| D-17 | E-56b 路径复核 | **SAME** | §4.1（X-01 无需偏离登记） |
| D-18 | recursion_limit 跨层计数 | **形状对位** | limit 继承不扣减/各 loop 独立计数 · 边界数值分叉保持（B28F1 R-3 · MUST NOT 顺手修） |
| D-19 | DeltaChannel 写侧 | **读侧机制 SAME + 写侧 freegraph 实证** | 上游 Beta serde 限制 ⇒ 近似判词登记（§4.5） |

### 5.4 research 开放点终判（六项）

| 开放点 | 终判 | 钉死处 |
|---|---|---|
| 输入过滤面 | 子图输入 = 父状态同名键过滤 / `Send.arg` 全量替换 · 终值经父键合并（**SAME**） | D-01/D-02/D-12 |
| `Send(__parent__)` | 上游对位实测钉死：warning+忽略 vs freegraph V-19 显式失败（**DIFF 登记**） | D-13b + `test_b27f1_send_parent.py` ④ |
| 复用隔离 | 两父图 / 两位置复用均无串扰（**SAME** · 含归约怪癖同款） | D-03a/b |
| 事件顺序 | 子层事件**先于**父层 updates（P-hitl · **SAME**） | D-09 |
| limit 形状 | 形状对位（继承不扣减 / 独立计数）· 边界数值分叉保持 | D-18 |
| 根图输入侧 `Command(PARENT)` 对位（US6-3 · `_io.py:56-59` 母版） | 上游 = `ParentCommand` 冒泡 · freegraph = V-14 `NotImplementedError`（**已签判词不翻转** · 差异登记） | `test_b27f1_send_parent.py::test_root_command_parent_verdict_not_flipped` + COMPAT :164 |

### 5.5 D 编号碰撞扫描留档（FR-027 · 2026-12-15）

扫描口径 = `tests/differential/test_*.py` 全部 `def test_d<NN>` 编号交叉核对：
**D-xx 命名空间按文件作用域**（既有先例：b14f1 与 b15f1_state 各自持有
d01…d27；b28f1 持有 d01…d12；b29f1 持有 d01…d26）。本 feature 文件
`test_b27f1_subgraph_parity.py` 持有 **d01…d19（+d13b 子用例 + d03 双子用例 =
21 函数）**· 文件内无重复 · 跨文件重叠 = 既有惯例（判词引用一律带文件名限定）⇒
**零碰撞违例**。

## 6. 追认（T041 · 单签署逐条列明 · v1.18.1 计数口径）

> **未签署前 MUST NOT 合入**。实现者（AI）MUST NOT 代签 —— 签署栏由发起者
> 本人作出。每条 = 变更内容 + 上游对照 + 理由 + 日期。

### 6.1 结构 DIFF 4 处（行为面同构 · plan R-2 清点）

1. **冒泡门旗标载体**：嵌套判定 = contextvar 旗标（`runtime/_ns.py` T006 族）；
   上游 = `is_nested` 派生自 `CONFIG_KEY_TASK_ID`（`_loop.py:314`）。理由：
   freegraph 无 task-id config 键载体 · 行为面同构（嵌套 ⇒ 子层重抬 / 根层捕获）。
2. **`ParentCommand` 父类适配**：freegraph `⊂ FreegraphError`；上游
   `⊂ GraphBubbleUp`（`errors.py:129-134`）。理由：freegraph 异常族无
   `GraphBubbleUp` 家族 · COMPAT :167「内核异常族兜住承诺」已签 · `args[0]` =
   原 `Command` 上游同款。**2026-12-15 · T035**。
3. **子图发现面**：`NodeRecord.action` 直接检查；上游 `find_subgraph_pregel`
   深 BFS（lambda 非本地 · freegraph 无 RunnableSequence 载体不同构）。
   理由：xray 拍平的发现判据等价实现。**2026-12-15 · T032**。
4. **ns task-id 段载体**：freegraph = `blake2b(f"{thread_id}|{task_key}",
   digest_size=16).hexdigest()`（32 hex）；上游 = uuid 形态。理由：**刻意不用**
   轮内 TaskId int（跨挂起→恢复轮漂移 ⇒ 子层挂起态不可发现）· **段结构同构**
   判据（`'' + child:<非空段>`）· 先例 = blake2b vs xxh3_128 登记（B10F1）。
   **2026-12-15 · T005/T024**。

### 6.2 冻结面变更 5 处（R-12 清点 · 全部「更强」或「加宽」方向）

1. 契约层 **49 → 50**（+`ParentCommand` · F-3 唯一计数变更 · §5.1 #1-#16 全链）。
2. `get_graph` 签名 `xray: bool` → `xray: int | bool`（协议孪生
   `protocols.py:419` + `public-api-snapshot.txt` 同批 · 加宽非改义）。
3. ns 守卫两处 `ValueError` 退役（`_state_read.py` 守卫随 ns 载体落地退役 ·
   判据「越界显式失败」由 V-19/V-2 族承接）。
4. `get_state(subgraphs=)` 运行期 `NotImplementedError` 退役（真实聚合行为 ·
   D-11 · COMPAT :179 行销账）。
5. `_v2_envelope` ns 常量 ⇒ 真实值（**形状零破** · 四键信封结构不变 · D-09）。

### 6.3 X-01 复核结果

**无需偏离登记**（§4.1 · E-56b 上游同款自然成立 · D-17 判词 SAME ·
`_resolve_run_checkpointer` docstring 注记已更新）。**2026-12-15 · T028**。

### 6.4 V-14 文案过期措辞修正（两处 · F2 · analyze 轮二）

`superstep.py` `_normalize_command`（原 :1030）与 `_parse_goto_target`
（原 :1151）的「子图属 v2 能力（跨层传播归 C26 · v2）」⇒ 指向 B9F1
（v2 已取消 2026-11-26）。**判词本体（V-14 raise）一字不改** · 拆分而不删。
**2026-12-15 · T036**。

### 6.5 V-20 文案指针修正（I1）+ V-20 处置（T036 解释 · **供发起者审阅**）

- **指针修正**：`_fanout.py:110`「归 B27F1（v1 · 当前未实现）」→「语义归
  B9F1 · 载体已由 B27F1 交付」（raise 面与判词不变 · 拆分而不删）。
- **处置解释（T036 · 必须审阅）**：子图语境 `Send(node="__parent__")`
  **不再触发 V-20 blanket 拒绝**（V-20 原文 = 「PARENT 载体一律拒绝」——
  与 B27F1 已交付的载体级通道冲突）⇒ 该输入落入 **V-19 未知目标
  `ValueError`**（freegraph 既有更严基线；上游 = warning+忽略 · D-13b 判
  DIFF 登记）。**根语境 V-20 raise 保持** · 文案指针改指 B9F1。**2026-12-15 · T036**。

### 6.6 delta 缺省常量零 env 偏离

`DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT = 5000` **源码内置常量**（上游经
`getenv("LANGGRAPH_DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT", "5000")` 读取 ——
freegraph **零 env 红线** · getenv 不照抄 · `recursion_limit=10007` 内置先例
同款）。**2026-12-15 · T043**。

### 6.7 追加登记项（实施轮新发现 · 诚实列明）

1. **channel-version bump 不复现**（T043 偏离）：上游 blob 写位伴随
   channel-version bump（`_checkpoint.py:180-201`）；freegraph 的
   `channel_versions` 参与触发判定 · 上游 `get_next_version` 版本机制无
   freegraph 对位物 ⇒ bump 无可观察判据面 · 不复现（`_delta_blob_values`
   docstring 登记）。
2. **账本键落点**：`delta_channels` / `delta_counters` 经
   `SchedulerState.to_checkpoint()`（L2）写入 `metadata["scheduler"]` ——
   与任务书「`_stategraph.py` 调度侧」措辞的落点差异（可观察行为一致 ·
   prune 跳过判定生效实证 · L2/L3 双路径承载）。
3. **Sqlite serde 门禁边界**（§4.3 · 发起者决策项：门禁放宽归后续增量）。
4. **上游 stream 死锁怪癖规避**（§4.4）与 **D-19 近似判词**（§4.5）。

### 6.8 签署栏

| 项 | 内容 |
|---|---|
| 签署人（发起者本人） | **杨家成（yangjiacheng1996）** —— 签署行为 = 发起者会话指令 · **MUST NOT 由实现者代签**（实现者仅转录留痕） |
| 签署指令原文 | 「总闸口 8 · 失败 0 · 跳过 0 ⇒ **PASS**　人工验收通过，请你做收尾工作，该勾选的文件就勾掉，该签的就签。」 |
| 日期 | **2026-12-15** |
| 签署范围 | §6.1…§6.7 全部条目（结构 DIFF 4 + 冻结面 5 + X-01 复核 + V-14 ×2 + V-20 指针与处置 + delta 零 env + 追加登记 4 项） |
| 验收证据 | `harness/verification/B27F1/acceptance.py` 实跑（发起者本人执行 · 输出 = 上引指令原文数字）· 全量回归 3835 passed / 17 skipped / 0 failed |

**签署生效** —— 「未签署前 MUST NOT 合入」的前置条件已满足（本行以下为规则原文
留存 · 判据不删）。
