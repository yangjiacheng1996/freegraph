# B15F1 · `SqliteSaver` + `get_state` / `get_state_history` · 人工验证记录

> 记录人：opencode（实施者）· 日期：2026-11-23
> ⚠️ 「真实模型轮」需发起者本人执行并签署（本环境无可用模型端点）；
> 其余证据均为本机实测输出的**如实转录**（未代签、未伪造）。

## 1. 环境

```text
OS: Linux · Python: .venv 3.11.16
实施前基线: .venv/bin/python -m pytest -q --tb=no ⇒ 2191 passed, 8 skipped in 155.20s
```

## 2. 步骤

1. 阅读立项书 / 宪法 / B15F1 spec-plan-tasks，修复 analyse 轮发现的 9 项对齐问题（A1 / V1 / I2 / G1 / C1 / I1 / L1 / L2 / L3）。
2. 新增 `persistence/_json.py` / `persistence/sqlite.py`；`persistence/__init__.py` 增 `SqliteSaver`。
3. 新增 L2 `runtime/_state_read.py` / `runtime/_stream_checkpoint.py`；`superstep.py` 增 `merge_pending_writes`。
4. L3 `_stategraph.py` 实现 `get_state` / `get_state_history`，接线 `stream(checkpoints)`；L1 `protocols.py` 放宽 2 处 `config` 注解。
5. 更新冻结断言（拆分而不删）与新增测试；跑定向 + 全量回归。

## 3. 实际输出（本机实测 · 非空）

### 3.1 `SqliteSaver` 持久化往返（fake 轮 · 进程内 / 跨实例）

```text
put1 RunConfig(thread_id='t', configurable={'checkpoint_id': '00000000000000000000000000000001'}, ...)
snap {'a': 1, 'b': [1, 2]} ('b',) ... parent None
pending (('b', '__interrupt__', (Interrupt(value={'q': 1}, id='i1'),)), ('b', 'a', 9))
scheduler {'fanout': {}}
get_next_version(3) = 4 · get_next_version(None) = 1
after delete_thread: get_tuple -> None
```

### 3.2 `get_state` / `get_state_history` / 动态中断

```text
state values: {'log': ['a', 'b']} next: () tasks: () interrupts: ()
history len: 3 ['000...003', '000...002', '000...001']
byid equals: True True True
动态中断: invoke __interrupt__ = (Interrupt(value={'ask':'approve'}, id='...'),)
          get_state.interrupts 与该元组逐项一致; tasks[0].name='ask'; tasks[0].id='ask'
静态挂起: next=('b',) interrupts=() tasks=(PregelTask(id='b', name='b', path=('b',)),)
          scheduler.suspension_kind='static_before'
```

### 3.3 `stream(stream_mode="checkpoints")`

```text
events: 3 [{'log': []}, {'log': ['a']}, {'log': ['a', 'b']}]
all keys == {stream_mode,payload,run_id,thread_id}: True
无 saver events: 0
```

### 3.4 跨进程 / 并发

```text
跨进程: 子进程读取同一 DB → 退出码 0；values/next/checkpoint_id 与父进程一致。
并发: 同实例 8 线程 × 5 次 put（同一 thread）→ 40 条快照、checkpoint_id 唯一且降序、
      无 database is locked 泄漏。
```

### 3.5 全量回归（实施后）

```text
.venv/bin/python -m pytest -q ⇒ 2266 passed, 10 skipped（含 2 条上游 SQLite source-aligned skip）（见实施后实跑；含新增 B15F1 测试）
```

### 3.6 一键验收脚本

```text
$ .venv/bin/python harness/verification/B15F1/acceptance.py
... 共 62 条断言 · 失败 0 条
B15F1 acceptance: PASS
rc=0
```

覆盖：协议 / 导出面 / CRUD / list / delete / 版本 / 跨实例持久化 / 跨进程持久化 /
`get_state` 8 字段 / pending 合并口径 / next-tasks / 动态与静态挂起 / 历史倒序与按 id 相等 /
`checkpoints` 流式事件 / 同实例并发 / 零 env 零出站。

### 3.7 差分全量（D-01…D-21）

```text
$ .venv/bin/python -m pytest tests/differential/test_b15f1_state_parity.py -q
20 passed, 2 skipped
```

覆盖 D-01…D-21；2 条 skip = 上游 `langgraph.checkpoint.sqlite` 未安装的
`SKIP (source-aligned)`（D-19 / D-20 的 SQLite 对照）。
D-17 对齐上游 `if tid not in next_tasks: continue`：仅合并 `snapshot.next` 中任务的
待写入（游离 pending 不合并）。

## 4. 结论

- B15F1 的磁盘持久化、`get_state` / `get_state_history`（上游 next-tasks / 倒序 / pending 合并口径）、
  `checkpoints` 流式事件、删除 / 并发 / 跨进程、零第三方依赖 / 零 env / 零出站均自测通过。
- L1 仅放宽 `get_state` / `get_state_history` 的 `config` 注解（R-3）；B14F1 的 `tasks` 读取权威移交（R-13）；
  两类改动**并入本 feature 唯一一次追认**（发起者追认见下）。

## 5. 遗留问题

1. **真实模型轮（质量门禁 5）**：发起者于 **2026-11-23** 确认**人工验收通过**；真实模型轮
   由发起者执行，模型端点 / 调用次数 / 零出站归因的原始记录由发起者留存（本文件不复制其细节）。
   本节按发起者指示标记为「已确认」，**非实现者代签**。
2. **Windows 并发写证据**由现有 `windows-2025` CI 记录（本地 Linux 无法替代）。
3. `stream(checkpoints)` 的 fan-out / 真异常混合轮已落单测；与上游逐字差分仅覆盖 state 读取子集
   （上游 `langgraph.checkpoint.sqlite` 未安装 ⇒ source-aligned 项 skip）。

## 追认（唯一一次）

**追认文字**：本 feature（B15F1）经发起者批准，将 L1 `CompiledGraph.get_state` /
`get_state_history` 的 `config` 注解由 `RunConfig` 放宽为
`RunConfig | Mapping[str, Any] | None`（R-3 / D-5），并将 B14F1 的 `StateSnapshot.tasks`
「本轮完成态」读取权威移交为上游 **next-tasks** 语义（R-13），两处改动合并计入本 feature
**唯一一次**破冻结面追认（每次 ≤ 1 次）。

**发起者确认**：杨家成（2026-11-23 · 依据发起者「人工验收通过」的指示）。
**日期**：2026-11-23。

---

## 追加追认（2026-11-26 · 上游对齐批次 P4 · 撤销误登记的 X-07）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| **撤销 X-07**（`context` 不持久化）：实测证明**上游也不持久化** ⇒ 本版与上游**同款**（SAME），非偏离；`P-18` / `D-08` 判词改 SAME；有效偏离 **6 → 5** | 同意（编号保留不复用 · 同 X-02 / X-06 先例） | 杨家成（发起者） | 2026-11-26 |

- **实测证据**（`langgraph 1.2.11`）：checkpoint 本体无 `context`；`checkpoint.metadata` 无；
  `snapshot.config.configurable` 无；**不传 `context` 的后续 invoke ⇒ 节点见 `None`**。
- **根因**：原判依据「上游 `RunnableConfig.configurable` **可携带**任意值」——**「可携带」≠「持久化」**。
- **新增可判定断言**：`tests/differential/test_b15f1_state_parity.py::test_d08b_upstream_also_does_not_persist_context`。

---

## 2026-12-08 增量（SqliteSaver 十三法真实现 + 序列化面）· 人工验证记录

### 1. 环境

- CPython 3.11.16（`.venv`）· `langgraph 1.2.11` + `langgraph-checkpoint 4.3.2`（差分对照）
- **`langgraph-checkpoint-sqlite 3.1.1` 未安装**（uv 缓存只读参照 · 「缺组件不 pip」·
  验收断言 V13 实测 `PackageNotFoundError` ⇒ PASS）
- 规范性来源：`specs/b15f1-sqlite-saver-state-history/spec.md` 增量节
  （裁定 14…19 · FR-101…FR-117 · SC-101…SC-112）

### 2. 步骤

1. `T077` 沙箱实测（`/tmp/opencode/b15f1_sandbox` · 只改 `src/` · 原始测试）⇒ 全量跑；
2. `T078`–`T079` 冻结断言拆分（RED-19 / RED-20 / RED-21）；
3. `T080`–`T084` `_json.py` 门禁 + 判别键编码 / `sqlite.py` 六法真实现 + 事务；
4. `T085`–`T089` 行为套件 / 两后端对跑 / 契约门禁扩展；
5. `T093` acceptance 扩检（13 方法 + V13 组）；`T097` 全量回归。

### 3. 实际输出（本机实测 · 非空）

- **T077 沙箱红点实测**：真实变红 == **RED-19**（`test_sqlite_saver.py:47-49`）+
  **RED-20**（`test_compiled_graph_increment.py:196`）——与预登记完全一致；
  **无意外新增红点**（RED-23+ 无需追加）；RED-21 / RED-22′ 保持绿（措辞腐烂 / 漏检，
  符合预期）；沙箱绿基线 **2997 passed**。另有 4 项**沙箱环境伪影**（`git show` 依赖 /
  隔离子进程环境 / 权威清单扫描 —— 主工作树全绿，非代码问题）。
- **定向回归**：`test_sqlite_saver.py` + `test_compiled_graph_increment.py` ⇒ **23 passed**；
  `test_sqlite_saver_thirteen.py` ⇒ **17 passed**；`test_sqlite_saver_json.py` ⇒ **11 passed**；
  `test_b15f1_backend_parity.py`（D-22…D-27）⇒ **11 passed**；
  `test_b15f1_state_parity.py`（D-01…D-21 判词逐字不变）⇒ **21 passed / 2 skipped**
  （上游 sqlite 缺席即 skip · 纪律）；`tests/contracts/` ⇒ **581 passed / 2 skipped**。
- **acceptance**：`.venv/bin/python harness/verification/B15F1/acceptance.py` ⇒
  **共 92 条断言 · 失败 0 条 · PASS**（V1 扩检 13 方法 + V13 增量组 SC-101…SC-112 抽样）。
- **全量回归（T097 · 2026-12-08 实跑）**：`.venv/bin/python -m pytest -q --tb=line` ⇒
  **3046 passed / 12 skipped**（基线 3007 / 12 · **skip 数不变** · +39 = thirteen 17 +
  backend_parity 11 + json 6 + contracts 5 · 全绿）。
- **quickstart §13 抽验（T098）**：§13.6「未安装」断言实测输出 **`OK: not installed`**；
  §13.1–§13.5 / §13.7 的 pytest / acceptance 入口均已在上方对应行实跑通过。

### 4. 结论

- `SqliteSaver` 十三法**无一 stub**（源码文本零 `NotImplementedError` · SC-101）；
  六法语义与 `MemorySaver` 逐法同款（怪癖：幂等 / `source == target` 无操作 /
  键缺席整体跳过 / `TypeError` / `ValueError` / `seed` 缺省不出现键）。
- `with_allowlist` 作用面落地（JSON 序列化门禁 · SC-106 语义判据生效）：清单内
  `_DeltaSnapshot` 判别键编码往返相等；清单外不可表达形态 `put` 显式失败 + 零写入；
  纯 JSON 集恒可序列化（不因清单收窄）。
- 事务原子性：`copy_thread` / `prune` / `delete_for_runs` 失败注入 ⇒ 每表行数与
  调用前逐表相等（零残留 · SC-109）；同进程并发（两线程 copy + prune）不串扰。
- `MemorySaver` / L1 / 读取面 / schema（两表）/ 连接面 / `persistence.__all__` **零改动**
  （SC-112 · H-8）；async 零实现（B30F1）。
- 零依赖红线：上游 sqlite saver **未安装**（实测断言）；`src/freegraph/persistence/**`
  零第三方 import（AST 门禁）。

### 5. 遗留问题（增量）

> **发起者确认（人工验收）**：杨家成（**2026-12-08** · 依据发起者「人工验收通过」的指示
> · acceptance **92/92 PASS** + 全量回归 **3046 passed / 12 skipped** 为验收证据）。

| # | 项 | owner / 生效条件 |
|---|---|---|
| 1 | `get_delta_channel_history` 的 `seed` 恒缺省（L-1）—— 只验形状、不验值 | B7F1 余量 / B27F1（写侧时机）+ B5F1 补做（通道识别）· 接线后值判据自动生效 |
| 2 | `delete_for_runs` 无真实运行数据（L-2）—— 能力面用手工 `metadata` 验证 | B16F1（`run_id` 运行期填充） |
| 3 | `prune` 的 `delta_channels` 键缺席 ⇒ 整体跳过（L-3 · 保守缺省） | B7F1 余量 / B27F1（写入方）· 接线后退化为逐线程精确判定 |
| 4 | `_DeltaSnapshot` 在 Sqlite 侧无写入源（L-4）—— 编码能力构造级验收 | B7F1 余量 / B27F1（写侧时机）· 接线后图级端到端自动生效 |
| 5 | 门禁作用域**仅 Sqlite 侧**（`MemorySaver` 无序列化面 · 已知跨后端差异 · 登记于对跑文件 docstring 与 spec D-25 行） | 设计裁定（research D-26 · H-8）· 非缺陷 |

### 追加追认（2026-12-08 · B15F1 增量 · IR-1 破本 spec 冻结面）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| **IR-1**：移除 `SqliteSaver` 六 stub（`delete_for_runs` / `copy_thread` / `get` / `prune` / `get_delta_channel_history` / `with_allowlist`）⇒ 真实现；取代旧 spec 的「v1 抛 `NotImplementedError`」判据（FR-010 后两句 / 裁定 11 / P-14 判词 —— 拆分而不删） | 同意（判词 `DIFF · 上游无实现` · 沿 B14F1 X-09 · **MUST NOT** 记假 SAME） | 杨家成（发起者）· **2026-12-08 会话**（clarify Q1…Q5 = A · 已写入 spec `Clarifications > Session 2026-12-08`） | 2026-12-08 |
| **IR-3 / X-09（本 spec）**：`with_allowlist` 作用面 = JSON 序列化门禁 + `_DeltaSnapshot` 判别键编码（自研等价 · 非上游 msgpack serde 派生） | 同意（裁定 16 / 17 · SC-106 假效果 == 0） | 同上（Q2 = A / Q3 = A） | 2026-12-08 |

### CI 结果入记录（证据链闭合 · 2026-12-08）

- **GitHub Actions ci #81**（run `48070251995` · commit `d830295`）⇒ **全绿 success**：
  7 个 job 全过 —— gates（windows-2025 · 3.11）/（windows-2025 · 3.14）/
  （macos-15 · 3.11）/（macos-15 · 3.14）/（ubuntu-24.04 · 3.11）/
  （ubuntu-24.04 · 3.14）/（ubuntu-24.04-arm · 3.11）。
- **Windows 并发写用例**（立项书 §3.5 既有义务）随 windows-2025 两档**真跑通过**。
- 无失败 job ⇒ 无修理项；无 pytest Artifact 下载需求（如有需要须认证下载）。

---

## 2026-12-20 增量（通用 duck-typed 持久化序列化 · freechain Q38 承接）· 人工验证记录

> 规范性来源：`specs/b15f1-sqlite-saver-state-history/spec.md` 增量节（2026-12-20 ·
> 裁定 20…25 · FR-118…FR-128 · SC-113…SC-121）+ `plan.md` 增量节（P17…P22）+
> `tasks.md` 增量节（T102…T124）。**任务**：T120（R-13）。

### 1. 环境

- Python 3.11（`.venv`）· freegraph  editable 安装（`_editable_impl_freegraph.pth`）。
- 上游 `langgraph-checkpoint-sqlite` **未安装**（uv 缓存只读参照 · MUST NOT pip）。
- 真实 pydantic v2 **已装**（`.venv`）⇒ `importorskip("pydantic")` 用例真跑（非 skip）。

### 2. 步骤（T102 沙箱 + T103–T117 实现 + 验证）

1. **T102 沙箱红点实证**：`/tmp/opencode/b15f1-sandbox` 最小探针（`TypeCodec` + `__all__` 8→9 ·
   `PYTHONPATH` 影子）⇒ 全量 **4038 passed / 7 failed / 21 skipped**；7 红 = RED-23/24/25/26 +
   RED-27 显形（2 pytest）+ `test_g22_isolated_env_negative_case`（**伪阳性** · `run_gate` 子进程
   继承 `PYTHONPATH` ⇒ gate 导入干净 src）⇒ **无新增真实红点**（与预登记吻合）。
2. **T103–T107 冻结断言预修**（拆分而不删 · 8→9 / 6→9）⇒ 6 处专项 **6 passed**。
3. **T108–T112 实现**：`_types.py` `TypeCodec` + `_json.py` registry 通道 + `sqlite.py`
   `with_registered_types` + 接线 + `__init__.py` `__all__` 8→9。
4. **T113–T117 测试 / 差分 / 门禁 / 验收**（见 §3 实测）。

### 3. 实际输出（本机实测 · 非空 · 2026-12-20）

```text
$ .venv/bin/python -m pytest -q tests/persistence/test_sqlite_saver_duck_serde.py
17 passed in 0.13s                      # SC-114…SC-118 + 真实 pydantic（未 skip）

$ .venv/bin/python -m pytest -q tests/differential/test_b15f1_backend_parity.py
18 passed, 1 skipped in 0.34s           # D-31…D-33 + 跨进程 · skip = D-33 上游缺席（MUST NOT pip）

$ .venv/bin/python -m pytest -q tests/contracts/test_b15f1_contracts.py
13 passed in 0.35s                      # 含新增 3 门禁（解码零 importlib / 依赖 / 门面冻结）

$ .venv/bin/python harness/verification/B15F1/acceptance.py
共 112 条断言 · 失败 0 条
B15F1 acceptance: PASS               # V1 九符号 + V14 组 SC-113…SC-121 + V6 漂移修正后全过
```

**V6 漂移修正（2026-12-20 · 发起者授权 · 归 B27F1 口径）**：原 V6 断言「非空
`checkpoint_ns` ⇒ `ValueError`」为 **B27F1 前旧口径** —— B27F1 子图 `ns` 载体落地后已退役
该守卫（`tests/runtime/test_b27f1_ns.py` §④ · T008 退役 · 非空 ns 不再 ValueError · ns 为合法
查询维度 · `get_state` 对不存在 ns 返回 `None` · X-01「查不到返回空值」）。**拆分而不删**：
保留 V6 三个真实失败用例（`None` / `{}` ⇒ `ValueError` · 裸 `str` ⇒ `TypeError`）· 仅把 ns 用例
更新为「⇒ `None`」⇒ acceptance **111/112 → 112/112 PASS**（退出码 0）。

$ 零依赖门禁（AST · persistence/**）
第三方 import 违规: 0 ✓
dependencies: [] | optional-deps: {'otlp'}        # pydantic MUST NOT 进入 ✓
```

**端到端冒烟**（`Money` 零依赖替身 · 实测）：`with_registered_types(()) is saver` ✓ ·
浅克隆 conn 共享 / 原实例不变 ✓ · values/metadata/pending writes 往返 `isinstance` + 相等 ✓ ·
落盘含 `__type_codec__` ✓ · 未登记 `TypeError` + 零写入 ✓ · 读侧未登记 `ValueError` ✓ ·
`AsyncSqliteSaver` 继承往返 ✓ · 默认纯 JSON 零回归（tuple→list）✓。

### 4. 结论

- **T108–T117 全部落地并验证**：通用 duck-typed 序列化（`TypeCodec` / `with_registered_types`）
  在 `SqliteSaver` / `AsyncSqliteSaver` 生效；默认纯 JSON 行为**逐字节不变**（FR-119）；
  受控反序列化（只查实例登记表 · 零任意 import · FR-122）；未登记对象 `TypeError` + 零写入（FR-123）。
- **零依赖红线不破**：`dependencies == []` · persistence/** 零第三方 import · pydantic 仅鸭子探测
  （零 import）· 真实 pydantic 用例函数体内 `importorskip`（SC-120）。
- **acceptance V1 九符号 + V14 组 + V6（漂移修正后）全过 ⇒ 112/112 PASS**（退出码 0）。

### 5. 遗留问题（增量）

- **`test_d05_src_freegraph_zero_diff_vs_baseline`（B25F1 发布守卫）开发期变红**：该守卫断言
  `src/freegraph` 与 `origin/main` **零差异**；本增量合法修改了 `src/freegraph/persistence/**`
  （未提交 / 未合并）⇒ 守卫变红。**非回归**（功能测试 1638+ 全绿）· **合并到 `origin/main` 后自动转绿**。
  处置：**不修改该守卫**（发布完整性判据）· 待本增量提交合并后复核。
- **acceptance V6 `checkpoint_ns`**：**已修正（2026-12-20 · 发起者授权 · 归 B27F1 口径）** ——
  原断言「非空 ns ⇒ ValueError」为 B27F1 前旧口径，已按 B27F1 现行行为（ns 合法维度 ·
  `get_state` 对不存在 ns 返回 `None` · X-01）更新为「⇒ None」（拆分而不删 · 保留三个真实
  失败用例）⇒ acceptance **112/112 PASS**。（详见 §3 V6 漂移修正段。）

### 追加追认（2026-12-20 · B15F1 增量 · IR-7 破本 spec 冻结面）

发起者 **2026-12-20 会话** 通过 `/speckit.clarify`（Q1 = A · Q2 = A）追认本增量破冻结面：
`freegraph.persistence.__all__` **8 → 9**（+`TypeCodec`）· `SqliteSaver` 新增公开方法
`with_registered_types`（`AsyncSqliteSaver` 继承）· 线形新增保留判别键 `__type_codec__`
（F-1…F-4 · X-11）。L1 `Checkpointer` 协议**零改动**（`with_registered_types` 不进协议 · B2F1 知情）·
门面 `freegraph.graph` **零新增**（G18 · 恒 11 符号）。追认文字已落 `spec.md` 增量节
「破冻结面登记」③ + `Clarifications > Session 2026-12-20`。**本人确认上述追认属实 · 非代签。**
