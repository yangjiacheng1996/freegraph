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

---

# 2026-12-21 增量段（CheckpointTupleShape 只读属性类型兼容修正 · T129…T141）

## 环境（增量）

- 仓库：freegraph @ `main` · HEAD `d9a96f1`（工作树含本增量**未提交**改动 · RED-22 归因前提）
- Python（.venv）· pytest · **mypy 2.5.0**（经 `[dependency-groups] dev` 安装 · `mypy>=1.20`
  首次引入本仓库 dev 组 · spec R-15 · research D-32）
- langgraph 1.2.11（差分侧 · 本增量**零新增上游行为断言**）
- 执行日期：2026-12-21 · 执行者：implement 轮（`/speckit.implement`）

## 步骤（增量）

1. **T129 沙箱红点预核**：rsync 沙箱副本 → 镜像改只读 `@property` → 子集 pytest（逻辑前置）。
2. **T130 镜像只读化**：`src/freegraph/contracts/_checkpoint_tuple.py` 三成员 → 只读
   `@property` + 模块 docstring 订正（撤回「结构化地满足」断言 + 根因 + 新形态 · spec R-14）。
3. **T131 `external_impl.py` 修复**：research D-37 的 7 类 22 错 + 修复过程中**新发现 4 错**
   （`no-any-return` ×3：Store async `aput`/`adelete`/`alist_namespaces` 委托 Any 返回；
   `alist` **协程 vs async-generator 形态不兼容** ×1）⇒ 全部归零；修复纪律：无
   `# type: ignore`（实测行首注释形态 == 0）· 无 `Any` 放宽 · 无 `noqa`。
4. **T132 新夹具**：`tests/persistence/fixtures/type_conformance.py`（+`__init__.py` ·
   署名头 · D-33 落点 · 仅 mypy 判定对象 · pytest 不收集）。
5. **T133 `test_protocols.py` 三点合并**：① `shape_mirror` 改 `vars()` property 识别
   （RED-19 · 断言逐字保留）② mypy 用例 `--follow-imports=silent` + 独立 `--cache-dir`
   + `_require_mypy` CI 可用性断言（RED-20 · SC-115）③ 新增
   `test_mypy_strict_accepts_real_carrier_conformance`（SC-113）。
6. **T134 dev 组**：`pyproject.toml` 加 `mypy>=1.20` + 纪律注释；`uv pip install --group dev` 实跑。
7. **T135/T136 文档**：`COMPAT.md` Checkpointer 行注记 + 下游三 spec 知情注记
   （B15F1 :1415 处 / B30F1 async 面 / B2F1 协议面 owner）。
8. **T138 回归**：子集 + 全量 vs 基线（见「实际输出」）。
9. **T139 quickstart §22 + 负对照**：沙箱镜像还原可变版 ⇒ 夹具报 6 错（判别力证明）。
10. **T137 acceptance v10**：`v10_static_type_gate()`（两条判据命令 · 独立 cache-dir ·
    非 CI 无 mypy ⇒ 不执行提示）+ main 注册。
11. **T140 审计四件套**：见「增量审计证据」。
12. **T141 发布承接**：**移交发起者**（见「遗留问题」1）。

## 实际输出（增量 · 2026-12-21 真实转录）

```text
# T129 沙箱红点预核（镜像 property 化 · 实施前）
pytest -q tests/contracts/ tests/persistence/   （沙箱）
⇒ 1 failed, 946 passed, 2 skipped in 24.48s
#   唯一红点 = RED-19（shape_mirror · __annotations__ 变空）· 无计划外变红 ✓

# T130+ 判据命令（修复后 · 独立 --cache-dir · research D-34）
MYPYPATH=src mypy --strict --follow-imports=silent --cache-dir=<tmp> tests/contracts/fixtures/external_impl.py
⇒ Success: no issues found in 1 source file
MYPYPATH=src mypy --strict --follow-imports=silent --cache-dir=<tmp> tests/persistence/fixtures/type_conformance.py
⇒ Success: no issues found in 1 source file

# T138 子集回归（修复后）
pytest -q tests/contracts/ tests/persistence/
⇒ 949 passed, 1 skipped in 28.23s
#   vs 基线 947 passed / 2 skipped：+2 passed（mypy 用例 skip→真跑通过 +1 · 新用例 +1）
#   · -1 skipped ✓ 预期变化；唯一 skip = 既有占位用例（test_contract_regressions:99）

# T138 全量回归
pytest -q
⇒ 1 failed, 4073 passed, 21 skipped in 366.91s
#   vs 基线 4072 passed / 22 skipped：passed ≥ 4072 ✓ · skip 21 ≤ 22 ✓
#   · 1 failed = RED-22（test_d05 · 过程态红 · 见下节 · commit 后自动消解）

# T139 负对照（沙箱 · 镜像还原可变版 · 同一夹具 · 仅沙箱不入库）
⇒ Found 6 errors（:40/:45/:50 三 saver · :55 allowlist 链 · :61/:68 载体+消费点）
#   与 research D-31 证据完全一致 ⇒ 夹具具判别力（非空洞判据）✓

# T137 acceptance（v10 加入后）
python harness/verification/B14F1/acceptance.py
⇒ 共 69 条断言 · 失败 0 条 · B14F1 acceptance: PASS（67 既有 + 2 条 V10 新增 · mypy 真跑）
```

## RED-22 登记（T138④ · 计划外红点 · 过程态红 · 宪法 v1.11.0）

| # | 测试 / 工件 | 变红原因 | 处置 |
|---|---|---|---|
| RED-22 | `tests/differential/test_b25f1_final_surface.py::test_d05_src_freegraph_zero_diff_vs_baseline` | 断言 `git diff --exit-code origin/main -- src/freegraph` == 0（B25F1 冻结的发布基线守卫）；T130 正当修改 `_checkpoint_tuple.py`（未提交工作树态）⇒ 必红。**归因核实**：实施前基线（2026-12-21 干净树）该用例为绿（4072 passed / 0 failed）⇒ 红点归因唯一 | **MUST NOT 改断言**（B25F1 冻结面 · 弱化需追认且不在本增量 R 义务范围）；**消解条件 = 本增量 commit 合入 main + origin/main 更新 ⇒ diff 归零 ⇒ 自动转绿**；定性「过程态红」（与上游缺席 / 平台档 skip 同类 · 非设计缺陷 · MUST NOT 读作永久红 CI 设计） |

## 增量审计证据（T140 · 2026-12-21 实跑）

- **① 追溯审计**：tasks 增量节 **13** 条任务行（T129…T141 · 连续无跳号）行尾 `⇒ FR/SC`
  机械核对 ⇒ FR-121…FR-124 / SC-113…SC-115 **全覆盖 · 双向一致**（未覆盖 == 0 ·
  表外增量 FR/SC == 0）。
- **② 零扩张审计**：`contracts.__all__` / `persistence.__all__` **零改动**（两个
  `__init__.py` 的 `git diff` == 0 行 · 实测现值 **52 / 9** —— 旧文档「27 / 10」为
  历史数值 / 笔误 · 订正登记见 spec **SC-114** 与 plan 设计后复核）·
  `dependencies = []` ✓（pyproject:43）· 零新增门禁编号 ✓ · G2 / G3 / G21 / G25 判绿
  （pytest 全量含门禁测试）· `Checkpointer` 十三法签名差异 == **0**（`protocols.py`
  `git diff` == 0 行）· `src/freegraph/persistence/**` 改动行数 == **0**（`git diff` == 0）·
  `Requires-Dist` 仍空（`dependencies = []` 未动 · 发行纯度门禁测试恒绿）。
- **③ 行数登记**：见 tasks.md「增量行数预算（2026-12-21）」表实测列（**超支如实登记**）。
- **④ 替换不弱于原断言（K-19）**：`shape_mirror` 断言**逐字保留**（仅获取方式改
  `vars()` property 识别）· `external_impl.py` 真实 `# type: ignore` 注释 == **0** ·
  新增注解无 `Any` 放宽（`aget`/`asearch` 的 `-> Any` 为**协议原形**非放宽）· `noqa` == 0。

## 遗留问题（增量）

1. **T141 发布承接 · 状态更新（2026-12-21 · 发起者授权执行者代跑）**：
   ① 版本号 `0.0.6` → `0.0.7`（`pyproject.toml` + `src/freegraph/__init__.py`
   **两处一致**）✅ 随本增量同一 commit；② git tag `v0.0.7` + push ✅；
   ③ 发布流水线 = **发起者执行**（GitHub 创建 Release · 选 tag `v0.0.7` 触发
   `publish.yml` · 其「Verify release version」步骤断言两处版本一致 · 手动触发可填
   `expected_version=0.0.7` 防呆）；④ 通知 freechain = **待承接**（R-23：提升依赖
   下限 + 移除 `cast("Checkpointer", ...)` 2 处 · 外部仓库）。**RED-22 消解** =
   本 commit 合入 main + origin/main 更新 ⇒ push 后 `test_d05` 自动转绿（发布后复验）。
2. **立项书 §6.2.1 D13 事实订正 · 待另行治理轮**：D13（「v1 只发两版 · 中间不发」）
   与 0.0.5 / 0.0.6 实发事实脱节（登记于 spec R-24 / N-1 · 发起者决策 A · 本轮不改
   立项书）。
3. **发起者验收确认 · 待签署**：本段输出为执行者**如实转录**；「人工验收结论 + 签署」
   MUST 由发起者本人确认（**禁止代签** · 宪法原则 V）。

## 一键验收与签署（增量 · 待发起者确认）

- acceptance：**69 条断言 · 失败 0 条 · PASS**（2026-12-21 实跑 · 含 V10 静态门禁 2 条）
- 全量：4073 passed / 21 skipped / **1 failed（RED-22 · 过程态红 · commit 后自动消解）**
- **人工验收结论：（待发起者 2026-12-21 会话确认 · MUST NOT 代签）**
