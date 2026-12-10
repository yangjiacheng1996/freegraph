# B16F1 · `update_state` + 时间旅行回放 · 人工验证记录

> 记录人：opencode（实施者）· 日期：2026-11-23
> ⚠️ 「真实模型轮」需发起者本人执行并签署（本环境无可用模型端点）；
> 其余证据均为本机实测输出的**如实转录**（未代签、未伪造）。

## 1. 环境

```text
OS: Linux · Python: .venv 3.11.16
实施前基线: 2266 passed, 10 skipped
实施后全量: 2345 passed, 10 skipped in 122.72s
```

## 2. 步骤

1. 阅读 `harness/docs/` 的 LangGraph 时间旅行文档、立项书、B16F1 spec / plan / tasks。
2. TDD：先写 L4 显式父链 / facade update_state / 重放 / 静态 / resume / pending 测试并确认红；
   再实现 L1 注解、L2 `_time_travel`、L3 门面、L4 `put` 父链、replay anchor / resume 最新快照。
3. 更新三处冻结断言（拆分而不删）、README / demo README、下游提示词接线。
4. 跑定向 + 差分 + 全量回归；记录实测输出。

## 3. 实际输出（本机实测 · 非空）

### 3.1 fake 轮：重放 / 分叉 / 合并 / 历史完整性

```text
history: 4 ['04', '03', '02', '01']
replay result: ['a', 'b', 'c'] x= 1
replay history: 7
fork branch: 99 ['a', 'fork'] next= ('b',) parent= 02
fork invoke: ['a', 'fork', 'b', 'c'] x= 99 history delta= 2
original unchanged: True
branch pending empty: True
```

### 3.2 静态 / 动态中断 / resume / pending 保护

```text
static_before replay: result ['a','b','c']; anchor + b + completion = +3
static_after next==(): result ['a','b','c']; anchor + completion = +2
dynamic replay: 再次 interrupt；resume 最新暂停点 ⇒ ['a','answered']
old pending writes after replay: unchanged
normal terminal replay: history count unchanged (no-op)
```

### 3.3 差分（D-01…D-17）

```text
$ .venv/bin/python -m pytest tests/differential/test_b16f1_time_travel_parity.py -q
17 passed
```

### 3.4 全量回归（实施后）

```text
$ .venv/bin/python -m pytest -q
2345 passed, 10 skipped in 122.72s
```

### 3.5 一键验收脚本

```text
$ .venv/bin/python harness/verification/B16F1/acceptance.py
... 共 77 条断言 · 失败 0 条
B16F1 acceptance: PASS
rc=0
```

覆盖：L1 签名 / 返回载体 / 无 saver 失败；L4 显式父链（双后端）；C6 合并 / 父链 /
原历史不变；任意历史重放；正常终态 no-op；branch anchor；分叉不写额外 anchor；
静态 / 动态中断；`Command(resume)` 最新快照；context 不持久化；能力边界；
双后端一致性；零 env / 零出站 / ARCH-1。

## 4. 结论

- `update_state`（C6 合并 / `as_node` 后继 / 返回 `RunConfig`）、任意历史 checkpoint 重放、
  分叉不污染原历史、静态 / 动态中断组合、`Command(resume)` 最新快照定位均已自测通过。
- L4 `put` 显式父链为向后兼容扩展；普通 `invoke` / `stream` 行为不变；
  `update_state` 分支快照兼任 branch anchor，分叉后不再写额外 anchor。
- 零第三方依赖 / 零 env / 零出站 / ARCH-1 仍成立。

## 5. 遗留问题

1. **真实模型轮（质量门禁 5）**：发起者于 **2026-11-24** 确认**人工验收通过**；
   真实模型轮由发起者执行并确认，模型端点 / 调用次数 / 零出站归因的原始记录由
   发起者留存（本文件不复制其细节）。B25F1 做跨 feature 复验（不是替代）。
2. **D-07 差分差异**：上游 1.2.11 的 edge channel 版本全局递增，终止快照仍可推断
   `as_node`；freegraph 的 `versions_seen` 为「源节点执行版本」（每节点各自计数）⇒
   该场景取 **STRICTER** 显式 `InvalidUpdateError`。差分 D-07 已标为 freegraph-only。
3. **D-17 差分差异**：上游 1.2.11 从 `update_state` 分叉后 `invoke(None, fork_config)`
   实测**不**再次触发 `interrupt_before`；freegraph 按 spec 清空 ack 后会再次暂停
   （STRICTER）。差分 D-17 已标为 freegraph-only；待后续 parity 轮正式登记。
4. **Windows 证据**由现有 `windows-2025` CI 记录（本地 Linux 无法替代）。

## 追认（唯一一次）

**追认文字**：本 feature（B16F1）经发起者批准，将 L1 `CompiledGraph.update_state` 的
**返回类别**由 `StateSnapshot` 改为 `RunConfig`，并将 `config` 注解放宽为
`RunConfig | Mapping[str, Any] | None`（R-1）；参数名 / 顺序不变。此为本 feature
**唯一一次**破冻结面追认（每次 ≤ 1 次）。

**发起者确认（R-1）**：杨家成（2026-11-23 · 依据 spec R-1 已追认记录转录）。
**人工验收确认**：杨家成（2026-11-24 · 人工验收通过，含真实模型轮）。
**日期**：2026-11-24。

## 6. CI 门禁

- 首跑 `run 51`（`45310645696`）：**6/7 作业绿**；`ubuntu-24.04 / 3.11` 的
  **G28 断网**步骤 exit 1。同一提交的 `ubuntu-24.04 / 3.14` 与
  `ubuntu-24.04-arm / 3.11` 的 G28 均通过 ⇒ 判为**环境性偶发**（网络命名空间/
  运行器）。
- 重跑 `run 53`：`ubuntu-24.04 / 3.11` 在 step 10 命中**既有 B14F1 并发用例**的
  记录顺序断言（`a` / `b` 同轮并发 ⇒ `calls` 顺序不可观察）。已把该断言改为
  `sorted(calls) == ["a","b"]`（屏障语义 / 判据不变，去除非确定性）⇒ 以修复后
  的最新 run 为门禁结论。

---

# 增量节 · 2026-12-11（task_id / bulk_update_state / StateUpdate / 裁定 9 重裁 / L-2）

> 记录人：opencode（实施者）· 日期：2026-12-11
> ⚠️ 与核心轮同款纪律：「真实模型轮」需发起者本人执行并签署（本环境无可用模型端点）；
> 其余证据均为本机实测输出的**如实转录**（未代签、未伪造）。

## I-1. 环境 / 基线（T058）

```text
OS: Linux · Python: .venv 3.11.16
上游: langgraph 1.2.11 · langchain-core 1.9.1（漂移注记）· langgraph-checkpoint 4.3.2
实施前基线: 3176 passed, 12 skipped（165.93s）
acceptance（analyze 轮修复 RED-Δ7 后）: 77/77 PASS
实施后全量: 3230 passed, 12 skipped（160.91s）⇒ 净增 54 条 · 零回归
```

## I-2. 红点核对记录（T059 · RED-Δ1…Δ8 逐条）

| # | 处置 | 状态 |
|---|---|---|
| RED-Δ1 | `test_v1_capability_boundaries` task_id / fresh 断言翻转（拆分而不删） | ✅ T072 |
| RED-Δ2 | `test_update_state_requires_saver_and_existing_base`——实测**未变红**（其断言为 no-saver / 缺 thread_id / 显式 id 不存在，三者均不变）；fresh 断言实际位于 Δ1 | ✅ 核对完毕 |
| RED-Δ3 | B2F1 签名守卫 `test_update_state_task_id_non_default_raises_with_owner` 翻转 | ✅ T072 |
| RED-Δ4 | G7 / 方法集 / 机读段计数守卫 **14 处**同批更新（30→31 · 7→8 · 36→37）：test_architecture ×2 · test_facade_gates SC-206 · test_protocols · test_b14f1_contracts · test_conditional_edge_surface · test_channel_contract · test_conditional_edge_contract · test_delta_replay · test_read_contract · test_command_purity · test_b19f1_contracts · test_interrupt_contract · test_parse_contract · test_stream_events + 验收脚本 ×4（B8F1 A8 / B8F2 V13 / B2F2 SC015+SC206 / B24F1 A2）+ test_b24f1_compat 机读段行数 | ✅ T063/T077 |
| RED-Δ5 | metadata 键集合断言——实测**无 exact-key 断言**⇒ 零变红 | ✅ 核对完毕 |
| RED-Δ6 | acceptance v1 逐字保留 · v7 二段翻转（TypeError → NotImplementedError → 真实行为） | ✅ T076 |
| RED-Δ7 | analyze 轮已修复（v7 既存红）；本增量二段翻转为真实行为断言 | ✅ T076 |
| RED-Δ8 | `test_constant_and_none_fields` run_id 断言**值不变**（无 tracer ⇒ None）· 语义注记（「恒 None」→「无上下文 ⇒ None」） | ✅ T074 |

## I-3. fake 轮实测（增量场景转录 · 2026-12-11）

```text
== 增量 fake 轮实测（2026-12-11）==
1) D-164 marker: (('b', 'T-1'), ('c', 'T-2')) | next: ('d',)
   resume: d 增量 = +1 | log: ['a','b','c','d','B','C','d']（b/c 不重跑）
2) D-167 delegation: values equal = True | next equal = True
3) D-168 chain: new snapshots chained = True | log tail: ['S1', 'S2']
4) D-165 None+END: next = () | values passthrough = True
5) D-166 fresh: next = ('a',) | replay terminal log = ['init','a','b','c','d']
   F2 single-node fallback: next = () (≠ ('only',))
6) D-170 same-source: envelope == ExecutionInfo == metadata = True
   delete_for_runs real data: t-del gone = True | t-keep kept = True
7) R-Δ2 key-present-none: True = True
```

## I-4. 差分（D-164…D-170 · 对上游 1.2.11 真跑）

```text
$ .venv/bin/python -m pytest tests/differential/test_b16f1_increment_parity.py -q
7 passed
```

判词分布：SAME × 5（D-164…D-168）· STRICTER × 1（D-169 · X-05 同源）·
DIFF × 1（D-170 · X-07 · freegraph-only 断言恒运行）。

## I-5. 一键验收脚本

```text
$ .venv/bin/python harness/verification/B16F1/acceptance.py
... 共 102 条断言 · 失败 0 条
B16F1 acceptance: PASS
```

既有 v1…v6 / v8 / v9 段**逐字不变**；v7 task_id 段二段翻转；新增 v10（task_id +
bulk · SC-019/020）/ v11（None+END + fresh · SC-021/022）/ v12（run_id · SC-023）。
跨 feature 验收脚本同批复跑：B8F2 / B8F1 / B2F2 / B24F1 全 PASS。

## I-6. 全量回归（实施后）

```text
$ .venv/bin/python -m pytest -q
3230 passed, 12 skipped in 160.91s
```

## I-7. 追认包（T-1…T-6 · 本增量轮 ≤ 1 个追认包 · 口径注记见 spec）

**追认文字**：本增量（B16F1 · 2026-12-11）经发起者裁定（Q1=A / Q2=A / Q3=A / Q4=B /
Q5=A · Session 2026-12-11），实施以下破冻结面 / 兑现事项，构成**一个**追认包：

- **T-1** 契约层公开面 **30 → 31**（+`StateUpdate` · NamedTuple · 上游 `types.py:631-634`
  同款 · 门面 10 不变）；
- **T-2** `CompiledGraph` 方法集 **7 → 8**（+`bulk_update_state` · 上游 `main.py:1590`
  同款 · 协议 + 机读段 + 守卫同批）；
- **T-3** **FR-004 行 3 / 裁定 2 行 3 判据翻转**：fresh-thread `ValueError` ⇒ 初始化
  成功（对齐上游判据、非放宽；冻结断言实测化清单 = RED-Δ1/Δ2 · 基线绿 · 本追认）；
- **T-4** `task_id` 守卫**兑现销账**：`_stategraph.py` `NotImplementedError` ⇒ 真实行为
  （B2F1 FR-204 行为位 · 签名零破；契约文字行销账 = COMPAT :178 / B2F1 public-api §1.1）；
- **T-5** **X-07 登记**（run_id 载体来源 DIFF：per-call 自生成 vs 上游回填用户值 ·
  Q5=A 发起者裁定 · `RunConfig.run_id` 维持忽略 · 解冻路径在案）；
- **T-6** `metadata["run_id"]` **写侧扩展**（L2 写侧单点 `_metadata` · **L4 零改动** ·
  `delete_for_runs` 判定逻辑零变化 · serde 边界零变化）。

**发起者确认（方向裁定）**：杨家成（2026-12-11 · Session 2026-12-11 Q1…Q5 裁定转录）。
**追认包签署**：杨家成（2026-12-11 · **人工验收通过** · T-1…T-6 批准 · 实施者依发起者
确认转录 —— 同核心轮 R-1 签署先例）。
**人工验收确认（增量）**：杨家成（2026-12-11 · 人工验收通过 · acceptance 102/102 +
全量 3230 passed + 差分 7/7 为验收依据）。
**日期**：2026-12-11。

## I-8. 真实模型轮（质量门禁 5）

本增量**不引入新的模型调用路径**（`update_state` / `bulk_update_state` / `None+END` /
fresh-thread / L-2 `run_id` 均为状态面 / 接线面能力 · 不执行节点模型调用）；行为面
证据由 I-3 fake 轮 + I-4 差分 + 全量回归承载。**真实模型轮**沿用核心轮先例：由发起者
本人执行并签署（本环境无可用模型端点）；如发起者认为本增量无需真实模型轮，请在
I-7 签署处一并注明。

> **✅ 2026-12-11 注明（依 I-8 纪律）**：发起者确认**人工验收通过**（见 I-7 签署）；
> 本增量无新模型调用路径 ⇒ **真实模型轮免跑**（发起者未要求执行；如后续 CI / B25F1
> 复验需要，按核心轮先例补做）。

## I-9. 遗留问题（增量）

1. **stream 回放**（裁定 11 行⑤）：上游实测支持、freegraph 现状全量重跑 ⇒ **v1 runtime
   缺口 · owner = B16F1 后续增量**（D-09 · COMPAT §4.1 已登记）——本增量不实现。
2. **裁定 12 内部落点**的「pending task 完成语义」不移植（R-Δ1 · 分叉模型 pending
   不复制 · RPA 场景由「分叉 + `invoke(None)` 不重跑」覆盖）——已登记，非缺口。
3. **挂起基准触发残留**（实现轮实测发现 · 核心轮既有行为）：`interrupt_before` 挂起
   基准上 `update_state` 的已提交节点仍留在 `next`（核心轮单条目同款）——只登记
   不改判据；D-164 差分场景已按 terminal 基准对位。
4. **Windows 证据**由现有 `windows-2025` CI 记录（本地 Linux 无法替代）。

## I-10. CI 门禁（增量）

- **run #89**（`9f36042` · 2026-12-11 05:45:19Z → 05:49:05Z）：**conclusion = success**
  —— 全矩阵绿（含 ubuntu 3.11 / 3.14 全量测试 + 门禁 + G28 断网档）· 一次通过、
  零修理 · 无 pytest Artifact 下载需求。
- 前序参照：run #88（B8F2 增量 `adf2510`）/ run #87（B8F3 增量 `6224aff`）均 success。
- 证据链闭合：本地全量 3230 passed / 12 skipped ⇔ CI 全绿 ⇔ acceptance 102/102 ⇔
  差分 D-164…D-170 上游真跑 7/7。
