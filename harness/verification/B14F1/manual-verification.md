# B14F1 · 人工验证记录（Checkpointer + MemorySaver）

## 环境

- 日期：2026-11-22
- Python：`.venv/bin/python --version` ⇒ `Python 3.11.16`
- 上游（仅差分测试侧）：`langgraph==1.2.11`
- 实施前基线：`.venv/bin/python -m pytest -q --tb=no` ⇒ `2111 passed, 8 skipped`
- 基线（实施后实跑）：`.venv/bin/python -m pytest -q --tb=no` ⇒ `2191 passed, 8 skipped`
- 工作目录：仓库根目录 `freegraph`

## 步骤

1. 使用真实 `freegraph.persistence.MemorySaver` 编译一张单节点图：
   `g.compile(checkpointer=MemorySaver())`。
2. 第一次 `invoke` 让节点内的 `interrupt("approve?")` 挂起。
3. 通过 `get_tuple` 检查挂起快照：`next == ("ask",)`，pending writes 含
   `("ask", "__interrupt__", (...))`。
4. 第二次 `invoke(Command(resume="yes"), 同一 RunConfig(thread_id=...))` 恢复。
5. 检查恢复后状态含 `answer="yes"`，且快照数从 2 增加到 3。

执行脚本（临时脚本，验证后已清理；等价命令如下）：

```bash
.venv/bin/python /tmp/b14f1_manual.py
```

## 实际输出

```text
[first] interrupt= (Interrupt(value='approve?', id='8bceb300ae171f34e75bcc671d1278e1'),)
[suspend] next= ('ask',)
[suspend] pending= (('ask', '__interrupt__', (Interrupt(value='approve?', id='8bceb300ae171f34e75bcc671d1278e1'),)),)
[suspend] snapshot_count= 2
[node] resumed answer='yes'
[second] state= {'answer': 'yes'}
[second] snapshot_count= 3
```

## 结论

- 真实 `MemorySaver` 的「`interrupt` → 挂起 → `Command(resume=...)` → 跑完」链路通过。
- 恢复只重跑被中断的 `ask` 节点，`interrupt()` 之后代码执行一次。
- 挂起态有快照与 pending writes 双层数据；恢复后历史快照继续追加。
- B10F1 的人工验证承接项 V-1（恢复侧真跑一轮）已补齐。

## 遗留问题

- `MemorySaver` 仅用于开发 / 调试，不保证跨进程 / 跨重启；生产由 B15F1 `SqliteSaver` 承担。
- `stream(checkpoints)` 的消费端接线仍归 B8F2 / B15F1；本记录只验证数据源与恢复闭环。
- `delete_for_runs` / `copy_thread` 在 v1 按约定抛 `NotImplementedError`。

## 一键验收与签署

- 一键验收命令：`.venv/bin/python harness/verification/B14F1/acceptance.py`
- 一键验收结果：**48 条断言 · 失败 0 条 · B14F1 acceptance: PASS**
- 全量测试：`.venv/bin/python -m pytest -q --tb=no` ⇒ **2191 passed, 8 skipped**
- 行数登记：实现 **986** / 测试 **1,767** / 合计 **2,753**；超立项书 1,200 行预算，
  已按 plan **R-7** 如实登记，**未削减任何 FR / SC**。
- 验收结论：**人工验收通过**。
- 发起者确认：**杨家成** · **2026-11-22**

---

# 2026-12-07 增量段（十三法真实现 + `finished` 载荷 + DeltaChannel 快照面）

## 环境（增量）

- Python **3.11.16**（`.venv`）· Linux x86_64 · 上游差分侧 `langgraph 1.2.11`（已装）。
- 基线（2026-12-07 实施前实跑）：`.venv/bin/python -m pytest -q --tb=no` ⇒
  **2954 passed, 12 skipped in 141.54s**；`acceptance.py` ⇒ 48 条断言 · 失败 0 条。
- 沙箱（T090b · `/tmp/opencode/b14f1_sandbox` · 主工作树零污染）：按增量落地形态
  改源码后全量实跑 ⇒ **预期红点 RED-14 / RED-15 / RED-18 全部命中**；
  `test_g22` / `test_g29` / `test_interrupt_contract` 三项为**沙箱环境伪红**
  （以未改源码的 pristine 副本复跑同样红 ⇒ 环境依赖，非实现形态所致）；
  **无计划外新红点**（无需追加 RED-19+）。

## 步骤（增量）

1. T090b 沙箱实测补全红点清单（上）；
2. T091 / T092 冻结断言拆分（RED-14 / RED-15 · 拆分而不删 · 先写先失败 ✓）；
3. T093 mypy 探测（下「遗留问题」）；
4. T094 / T094b L1 新载体（`_delta.py` · `_checkpoint_tuple.py`）；
5. T097 先写（Any==0 / 无 L4 可 import / 形状镜像对位 · 先失败 ✓）→ T095 / T096
   `protocols.py` 收紧 + 行号订正 → 夹具 6 方法注解同批对齐；
6. T102 / T106 先写（甲档 + 乙档 + RED-18 拆分 · 16 用例先失败 ✓）→ T098–T105
   `memory.py` 六法真实现 → 全绿；
7. T108 先写（回放原语 + `_DeltaSnapshot` · 收集错误先失败 ✓）→ T107 / T109；
8. T110 / T111 `finished` 往返（透明存取**零实现改动**成立 ✓）；
9. T112–T115 差分 D-16…D-27 + 零 import 门禁扩展；
10. T116–T122 COMPAT / B5F1 契约回填 / acceptance / 追认（下）/ 夹具 docstring /
    下游承接登记 / 立项书注记。

## 实际输出（增量）

- `acceptance.py`（增量同步后）：**67 条断言 · 失败 0 条 · B14F1 acceptance: PASS**。
- 定向回归：`tests/persistence/` **89 passed** · `tests/contracts/` **571 passed**
  （余 1 skip = mypy）· `tests/differential/test_b14f1_checkpoint_parity.py`
  **28 passed**（D-01…D-15 + D-16…D-27 · 判词分流 · 假 SAME == 0）。
- 全量回归（T125 · 增量完成后实跑）：见下方「一键验收与签署（增量）」。
- SC-101：`MemorySaver` 源码 AST 判定**零 `raise NotImplementedError`**（acceptance
  V1 断言）；十三方法集恒绿（`test_method_set_is_exactly_thirteen`）。
- SC-110：`protocols.py` 十三法返回注解 **Any == 0**（AST 扫描断言）；
  `freegraph.contracts` 在 L4 被阻断的子进程中可 import 且注解可解析。

## 遗留问题（增量）

- **T093 / IR-8 / RED-17（mypy）**：本机 `.venv` **未安装 mypy**（探测：
  `importlib.util.find_spec("mypy") is None`）⇒ `test_mypy_strict_accepts_the_fixture`
  本机 skip；**CI 工作流与 `pyproject.toml` 均不含 mypy**（2026-12-07 实测 grep
  `.github/workflows/` 与 `pyproject.toml` 零命中）⇒ 该判据当前**无处真跑**；
  将来引入 mypy 时须同批核夹具注解（**MUST NOT** `# type: ignore` 糊弄）。
- **L-1…L-4 当前限制**（写侧未接线 · 各有 v1 owner）：`seed` 恒缺省（B7F1 余量 /
  B27F1 + B5F1 补做）· `with_allowlist` 无观察语义效果（B15F1）· `prune` 键缺席
  整体跳过（B7F1 余量 / B27F1）· `delete_for_runs` 无真实 `run_id` 数据（B16F1）。
- **差分沙箱伪红说明**：`test_g22_isolated_env_negative_case` /
  `test_g29_reports_environment_not_ready` / `test_interrupt_contract` 在沙箱
  （无 `.git` / 无完整隔离环境装置）下恒红——**主工作树全绿**（见下）。

## 零扩张审计证据（T128 · 2026-12-07 实跑）

| 项 | 判据 | 实测 |
|---|---|---|
| `MemorySaver` 构造签名 | 零变更 | `["self", "on_checkpoint"]` · keyword-only · 缺省 `None`（测试锁定） |
| `persistence.__all__` | 零变更 | `['MemorySaver', 'InMemorySaver', 'CheckpointTuple', 'SqliteSaver']`（`__init__.py` git diff == 0 行） |
| `contracts.__all__` | **27** 不变 | 27（`_DeltaSnapshot` / `DeltaChannelHistory` / `CheckpointTupleShape` 均不进任何 `__all__`） |
| `sqlite.py` 改动行数 | **0**（B15F1） | `git diff --numstat` == 0 行 |
| async 实现数 | **0**（B30F1） | `grep -c "async def" src/freegraph/persistence/*.py` 全 0 |
| 新增第三方依赖 / env / 出站 | **0** | `pyproject.toml` git diff == 0 行；persistence 零 env / 零出站（既有冻结门禁 + T115 扩展断言） |
| 新增门禁编号 | **0** | `harness/scripts/gates/` git diff == 0 行 |
| G25 | 判绿 | `[G25] PASS —— 导入图单向（ARCH-1 · 层注册表驱动）` |

## 增量追溯审计（T127 · 2026-12-07 机械核对）

- 解析 tasks.md 增量节 **39** 条任务行（T090b + T091…T128 · 编号连续无跳号）的
  行尾 `⇒ FR/SC` 标注：**FR-101…FR-120（20 条）与 SC-101…SC-112（12 条）全覆盖**
  （未覆盖 == 0 · 表外增量 FR/SC == 0；T105 引用的 FR-031 为基线 FR 的合法交叉引用）。
- spec 的 X-09…X-13 / P-22…P-30 / D-16…D-27 / L-1…L-4 / I-1…I-10 **全部有 v1
  owner**（L-1…L-4 见 spec「当前限制与判据生效条件」表 · 已同步登记到
  `harness/features/README.md` 与 5 个下游提示词初稿）· **无「留给 v2」项**。

## 发起者追认（宪法 v1.9.0 ③ · 破冻结面三条 + 实现订正一条）

> **追认方式**：发起者于 **2026-12-07 会话**中明确授权（① 授权修改本项目任何文件
> 以完成 B14F1 增量的 TDD 实现与测试；② 就「裁定 17 TYPE_CHECKING 方案与 G25
> 门禁 / 冻结注解解析测试冲突」的处置，经选项明确拍板 **方案 A · L1 私有形状镜像
> `CheckpointTupleShape``**）。以下逐条登记，**追认次数每 feature ≤ 1 次**（本段
> 即该 1 次 · 覆盖全部条目）。

| # | 条目 | 上游对照 | 追认理由 | 日期 |
|---|---|---|---|---|
| 1 | **IR-2**：L1 `Checkpointer` 十三法返回类型 `Any` → 具体（G7 / G8 冻结面 · 契约修订而非就地改型 · 只收紧 / 等价 · 调用方零破坏） | 上游 `get_tuple` / `get` 等**已有具体返回类型** ⇒ freegraph 原用 `Any` 占位是「待收紧」而非上游形态 | 裁定 17（增量 Q5 = A）已拍板；沙箱实测证明 TYPE_CHECKING 方案与 G25 门禁 + 2 处冻结运行期注解解析测试不相容 ⇒ 发起者会话拍板**方案 A**（L1 私有形状镜像 `CheckpointTupleShape` · typing-only · 不进任何 `__all__` · L4 载体零改动） | 2026-12-07 |
| 2 | **IR-3 / X-09**：`delete_for_runs` / `copy_thread` / `prune` **自研真实现**（破「上游同构」判词 ⇒ 登记 `DIFF · 上游无实现` · 判词分流 · 假 SAME == 0） | 上游 `InMemorySaver` **未覆写**（`checkpoint/memory/__init__.py` 全 707 行）· 基类只 `raise NotImplementedError`（`base/__init__.py:355/374/398`）⇒ **上游无此项 ⇒ 属自研区** | v1.0 圆满定义第 3 条「数据可导出、可被调用」；上游 docstring 已给语义规格（含 `DeltaChannel` 三条安全策略）⇒ 有依据、非凭空；与上游一致地抛异常 = COMPAT 功能域 D 行永不销账 | 2026-12-07 |
| 3 | **IR-4 / X-13**：`copy_thread(source, source)` 取**无操作**（freegraph 自创语义 · 判词 `DIFF · 上游无对位`） | 上游恒抛 `NotImplementedError`（`base/__init__.py:374-396`）⇒ **走不到此分支** ⇒ 无上游对位 | 第二轮 Q3 = A：字面自复制 ⇒ 父链成环 / 快照翻倍 / id 冲突；报错 ⇒ 与幂等纪律冲突且把无害误用变硬失败；无操作与「`source` 不存在 ⇒ 无操作」对称 | 2026-12-07 |

## 一键验收与签署（增量）

- 一键验收命令：`.venv/bin/python harness/verification/B14F1/acceptance.py`
- 一键验收结果：**67 条断言 · 失败 0 条 · B14F1 acceptance: PASS**（基线 48 条 ⇒ +19）
- 全量测试（T125 · 2026-12-07 实跑）：`.venv/bin/python -m pytest -q --tb=no` ⇒
  **3007 passed, 12 skipped in 155.46s**（基线 2954 / 12 ⇒ **+53 passed · skip 数未增加**
  ✓ · 除上游缺席 / 平台档 skip 外全绿）。
- 发起者确认：**杨家成**（2026-12-07 会话授权 · 见「发起者追认」段）
- **人工验收结论：通过**——发起者于 **2026-12-07** 会话确认「人工验收通过」
  （acceptance **67 条断言 · 失败 0 条 · PASS** · 全量 **3007 passed / 12 skipped**）；
  本增量（T090b…T128）据此**收尾签署**。
- **CI 结果**：提交 `e5b9c14` 触发 **Actions ci #79** ⇒ **completed successfully**
  （4m 37s · 2026-12-07）——**门禁全绿 · 证据链闭合**。
