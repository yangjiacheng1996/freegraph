# B35F1 人工验证记录（manual-verification）

> 五段式结构沿用 B21F1 先例。本文件由 tasks T001 建骨架、T032 写就全文；
> `tests/runtime/test_b35f1_manual_record_guard.py`（T033）守卫其完整性。

## 1. 验证环境

- 日期：2026-12-11 · 分支：`main` @ `7434105`（实施基线提交）
- Python：`.venv` CPython 3.11.x · `[otlp]` extra 已装（OTel Python **1.46.1** · grpcio / opentelemetry-proto 在闭包内）
- 基线（T001 实跑 · 2026-12-11）：`.venv/bin/python -m pytest -q --tb=no` ⇒
  **3230 passed, 12 skipped, 16 warnings in 173.81s (0:02:53)**
  （与 tasks 预登记基线一致；与本 feature 相关的 skip = `test_b11f1_export_integration.py` ×3
  「B19F1 尚未落地 TraceRecord.fanout」⇒ FR-000 落地后转绿（B-8 · 实测见 §3.4））
- 上游版本钉住（原则 XI）：`langgraph` 1.2.11 · `langchain-core` 1.9.1 · `langsmith` 0.16.8
  （本 feature 不新增上游行为断言 · 见 `specs/b35f1-otlp-production-validation/contracts/upstream-parity.md`）
- 冻结断言实测复核（宪法 v1.11.0 · T001）：红点 B-1…B-13 已预登记（tasks.md「基线 / 预登记红点」节 ·
  带 `文件:行号`）；**实测采集采用逐任务增量方式**——每个红点在其触发任务落地时实跑采集
  （T005–T008 后采 B-1/B-4/B-5/B-8 · T015–T017 后采 B-2/B-3/B-9 · T027 后采 B-10 · T035 采 B-11），
  实测结果逐条转录于 §3.4；**实测另发现预登记之外的 6 处新增变红（N-1…N-6）**，
  全部按「只增 / 拆分而不删」处置并登记于 §3.4。

## 2. 验证步骤

```bash
# ① 基线（实施前 · §1）
.venv/bin/python -m pytest -q --tb=no

# ② B35F1 定向套件（8 个测试文件）
.venv/bin/python -m pytest \
  tests/observability/test_b35f1_record_link.py \
  tests/observability/test_b35f1_fanout_mapping.py \
  tests/observability/test_b35f1_receiver.py \
  tests/observability/test_b35f1_failure.py \
  tests/observability/test_b35f1_default_off.py \
  tests/contracts/test_b35f1_contracts.py \
  tests/contracts/test_b35f1_gates.py \
  tests/differential/test_b35f1_otlp_parity.py -q

# ③ 一键验收（A1–A6）
.venv/bin/python harness/verification/B35F1/acceptance.py

# ④ 历史验收复验（B-1…B-13 修复未弱化历史判据的证明）
for f in B18F1 B19F1 B20F1 B20F2 B21F1; do
  .venv/bin/python harness/verification/$f/acceptance.py | tail -1
done

# ⑤ 三示例 --help（不依赖用户侧 HTTP exporter · B21F1 纪律）
.venv/bin/python harness/examples/B21F1/phoenix.py --help
.venv/bin/python harness/examples/B21F1/openlit.py --help
.venv/bin/python harness/examples/B21F1/langfuse.py --help

# ⑥ 门禁（G21–G30 · 重点 G23 / G26 / G27 / G28）与全量回归
for g in harness/scripts/gates/gate_G*.py; do .venv/bin/python "$g" || echo "FAIL: $g"; done
.venv/bin/python -m pytest -q --tb=no
```

## 3. 实际输出

### 3.1 B35F1 定向套件（2026-12-11 实跑）

```text
52 passed in 3.69s
```

覆盖：FR-000 链路（7）· FR-003 映射单测（9）· stub 实跑 + 剖面（5）· 失败隔离四形态 + 门控（6）·
零出站 / 零 env（4）· 冻结面守卫 G-1…G-10（9）· 门禁汇总（4）· 差分 D-3501…D-3508（8）。

### 3.2 一键验收（fake 轮 stub 实跑转录）

```text
checks = 51, failures = 0
B35F1 acceptance: PASS
```

要点转录（节选）：

- **A1（stub 实跑）**：gRPC 真 wire 实收 **7 个 span**（fan ×1 + worker ×3 + fanout ×3）·
  trace_id 非空 · 名称序列正确；进程内 `exporter=` 模式实收 7 span。
- **A2（span 正确）**：同 run 同 trace_id（非零）· 时间结构（start > 0 · end ≥ start）·
  fan-out span 父 = 该任务节点 span（1:1）· 父链全部可解析 · 节点 span `attributes == {}`
  （空属性口径）· `gen_ai.operation.name` 原样保留 · **checkpoint_id 类私有属性不出现** ·
  节点/模型/工具 span 无 `freegraph.*` 前缀。
- **A3（三后端）**：三示例 `--help` 退出码 0 + 含 fan-out 场景（`Send(` + `freegraph.fanout`）·
  README 标记（5+1 键清单 / 第四方通用口径 / as-of 2026-12-11 /「不支持 gRPC」）·
  剖面形态（完整时间戳 + 标量属性 = 三后端摄取公分母）。
- **A4（失败隔离四形态）**：不可达 / 超时 / 半程拒绝（reject_after:1 ⇒ export_errors == 3 +
  **fan-out 孤儿门控**：wire 到达的 4 个请求全是节点 span）/ 中途异常（export_errors == 4）——
  四形态下图均照常跑完（终态 `{"x": 0}` 与基线差异 0）· 失败仅记录；
  进程内：fan-out 失败 3 次 · 节点 span 4 个不受影响（逐 span 隔离）。
- **A5（GAP-5）**：wire 级 3 个 fan-out span · **5 必需键可见率 100%** ·
  `producer_node` 省略纪律（未带 ⇒ 省略 · 属性恰 5 个）· **链路通**：JSONL 4 条记录 ·
  3 条 fan-out 原样含 `fanout` · 查询结果同款（SC-000）。
- **A6（零出站 / 冻结面）**：默认关闭（fan-out 图零 OTel import / 忽略 env）·
  默认路径框架出站 == 0（socket spy）· TraceRecord 14 字段 · `observability.__all__` 不变 ·
  `TraceSink` 协议仍 3 方法 · `PregelTask` 7 字段 · `dependencies == []` · 无新 extra ·
  无自研编码。

### 3.3 历史验收复验（B-1…B-13 修复未弱化历史判据）

```text
B18F1: B18F1 acceptance: PASS（22 项检查）
B19F1: B19F1 acceptance: PASS（31 项检查）
B20F1: B20F1 acceptance: PASS（23 项检查）
B20F2: B20F2 acceptance: PASS（35 项检查）
B21F1: B21F1 acceptance: PASS
```

### 3.4 红点实测采集结果（T001 增量复核 · 预登记 B-1…B-13 + 新增 N-1…N-6）

| # | 预登记红点 | 实测结果 | 处置 |
|---|---|---|---|
| B-1 | `test_b21f1_contracts.py:98`（13 → 14） | T005 落地后实测变红（`assert 14 == 13`） | ✅ 更新（拆分而不删 · 注记 Q1=A）· T008 后绿 |
| B-2 | `test_b21f1_contracts.py:80`（`not hasattr` 翻转） | T015 落地后实测变红 | ✅ 翻转 + 注记（spec FR-003 预授权）· 后绿 |
| B-3 | `test_b21f1_export.py:95-98`（同款翻转） | 同上 | ✅ 翻转 + 保留负向守卫 + 新增标准任务断言 · 后绿 |
| B-4 | `test_b20f1_format.py:29` RECORD_FIELDS | T005 落地后实测变红（严格键集 14 ≠ 13） | ✅ 只增 `"fanout"` · 后绿 |
| B-5 | `test_b20f2_sqlite_write.py:32` 同款 | 同上 | ✅ 只增 · 后绿 |
| B-6 | `test_b19f1_gates.py` 名单 | 新模块 import OTel ⇒ 扫描违例 | ✅ paths / `otlp_files` / 网络扫描三处只增 |
| B-7 | `test_architecture.py` 名单 | 同上（L5 扫描 + 署名清单） | ✅ 两处只增 |
| B-8 | `test_b11f1_export_integration.py` ×3 skip | T005 落地后**自动转绿**（3 passed · 该文件零改动） | ✅ 符合预期（KEEP-1 兑现） |
| B-9 | 注入 exporter 跑图的 B21F1 用例 | T015 落地后实测**保持绿**（export/failure/transport · 记录流不改变导出计数） | ✅ 符合预期 |
| B-10 | `test_b21f1_examples.py` | 示例升级后既有 8 项**保持绿** | ✅ 兼容（新增 fan-out 断言 3 项 · 11 passed） |
| B-11 | `test_acceptance_script.py` | T035 追加 B35F1 守卫 | ✅（见 §3.3 历史验收 + 守卫测试） |
| B-12 | verification README / COMPAT | T034 只增行 / 销账注记 | ✅ 既有行逐字保留 |
| B-13 | 全量计数 | T037 全量回归（见 §3.6） | ✅ 只增不减 |

**新增变红（预登记之外 · T001 增量复核实测发现 · 全部「只增 / 拆分而不删」处置）**：

| # | 位置 | 变红原因 | 处置 |
|---|---|---|---|
| N-1 | `test_b20f1_contracts.py:116`（`payload["record"] == 13`） | TraceRecord 13 → 14 | ✅ → 14 + 注记（B-1 家族） |
| N-2 | `test_b20f2_contracts.py:146`（`"record": 13`） | 同上 | ✅ → 14 + 注记（B-1 家族） |
| N-3 | `test_b20f2_query_api.py:30` RECORD_FIELDS | 查询行键集 += fanout | ✅ 只增（B-4/B-5 家族） |
| N-4 | `test_b20f1_store_unit.py:28` RECORD_FIELDS | 同上 | ✅ 只增（B-4/B-5 家族） |
| N-5 | `harness/verification/{B18F1,B19F1}/acceptance.py` A7 `otlp_files` 例外名单 | 新模块 `_otlp_fanout.py` 被 A7 扫描判违例 | ✅ 两脚本名单只增 `_otlp_fanout.py`（B-6/B-7 家族 · 追认并入 A-5） |
| N-6 | `test_b35f1_contracts.py` 自身（G2 扫描） | tests/contracts 导入纪律：内部层 import 违例 | ✅ 重构为「契约层 import + `_python()` 子进程」模式（B21F1/B20F1 同款） |

### 3.5 G27 零出站门禁 + G21–G30 复跑（2026-12-11）

```text
G21_dependencies:  [G21] PASS —— 依赖闭包黑名单（声明级 · 含全部 extras 变体）
G22_isolated_env:  [G22] PASS —— 隔离环境断言（依赖闭包为空集 + sys.modules 无 langchain 家族）
G23_licenses:      [G23] PASS —— 许可证白名单（4 级证据链 · 5 个精确 SPDX id）
G24_config_layer:  [G24] PASS —— 配置层（LANGSMITH_* / LANGCHAIN_* / LANGGRAPH_* 零读取 + 内核零环境变量）
G25_import_graph:  [G25] PASS —— 导入图单向（ARCH-1 · 层注册表驱动）
G26_network_static:[G26] PASS —— 网络静态扫描（src/freegraph/** 无网络客户端调用）
G27_zero_egress:   [G27] PASS —— 框架出站 = 0 · 用户出站 = 2（B35F1 gRPC stub 测试连接 · 记录在案不判失败）
                   监测下全量套件：3290 passed, 9 skipped in 180.52s
G29_contract_carrier:[G29] PASS —— 契约门禁载体（只读基准 diff + 验收脚本集退出码）
G30_attribution:   [G30] PASS —— 全仓署名头（覆盖率 == 100%）+ 第三方品牌资产
```

G28 断网等价性（2026-12-11 本地复跑 · `unshare --net --map-root-user`）：

```text
[G28] 排除项 = 10 条（逐条有理由）· 实际执行 = 3297 / 收集到 3307
[G28] === 3286 passed, 11 skipped, 10 deselected, 16 warnings in 186.69s (0:03:06) ===
[G28] PASS —— 断网等价性（Linux 网络命名空间 · 全量测试套件 + 可机读排除清单）
```

B35F1 新增排除 5 条（`tests/gates/data/offline_exclusions.txt` · FR-010 ⑤ 入册 ·
B21F1 先例同款理由）：gRPC wire 实跑 ×1 · 故障注入需 bind 回环 ×3 · B35F1 一键验收守卫 ×1。
`test_fault_unreachable` 断网下仍通过（其判据即「连接失败被隔离」）⇒ 不入册。

### 3.6 全量回归（T037 · B-13 硬约束 · 2026-12-11 最终实跑）

```text
.venv/bin/python -m pytest -q --tb=line
3298 passed, 9 skipped, 16 warnings in 182.01s (0:03:02)
```

- **B-13 兑现**：基线 3230 passed / 12 skipped ⇒ 最终 **3298 passed / 9 skipped / 0 failed**
  （+68 passed = 新增 63（定向 52 + 文档守卫 7 + 验收守卫 1 + 示例 fan-out 断言 3）
  + B-8 转绿 3 + 计数微调 2；skipped 12 → 9 = B-8 三项转绿；**无新增失败** ·
  未靠修改既有测试「修复」任何用例）。
- **门禁全绿**：G21 ✓ · G22 ✓ · G23 ✓ · G24 ✓ · G25 ✓ · G26 ✓ · G27 ✓ ·
  **G28 ✓**（§3.5 · 排除清单 10 条含 B35F1 新增 5 条）· G29 ✓ · G30 ✓。
- **quickstart §0–§10 全验证**：① 基线（§1）✓ ② 定向套件 52 passed ✓ ③ 一键验收
  `B35F1 acceptance: PASS`（51 项）✓ ④ 历史验收 B18F1/B19F1/B20F1/B20F2/B21F1 全 PASS ✓
  ⑤ 三示例 `--help` 退出码 0 ✓ ⑥ 门禁 G21–G30 ✓ ⑦ 全量回归（本节）✓。

## 4. 结论

### 4.1 验收判据判定（A1–A6）

| # | 判据 | 判定 | 证据 |
|---|---|---|---|
| A1 | 本地 collector（或 stub server）实跑 | ✅ PASS | §3.2 A1（gRPC 真 wire 7 span + 进程内 7 span）· 零 pip 核对：依赖声明 diff == 0（§3.2 A6 + `test_b35f1_gates.py`） |
| A2 | 导出 span 正确 | ✅ PASS | §3.2 A2（五项断言全套）· 定向套件 52 passed |
| A3 | 三后端对接 | ✅ PASS | §3.2 A3（示例生产级 + 剖面形态）· SC-003 剖面例：Phoenix（wire）/ Langfuse / OpenLIT / 第四方各 ≥ 1（`test_b35f1_receiver.py` + `test_b35f1_otlp_parity.py` D-3508）· 真实后端冒烟见 §4.3 |
| A4 | 失败隔离 | ✅ PASS | §3.2 A4（四形态 + 孤儿门控 + 逐 span 隔离） |
| A5 | GAP-5 映射 | ✅ PASS | §3.2 A5（5 键可见率 100% + 省略纪律 + 链路通）· 载体 = 专用 fan-out span（clarify 拍板 · spec Clarifications） |
| A6 | 零出站 / 冻结面不变 | ✅ PASS | §3.2 A6 + §3.4（红点全处置）+ G27/G28（§3.5 / CI） |

### 4.2 治理追认清单（合入前 MUST 完成 · 任何一条未签署 ⇒ STOP）

| # | 事项 | 确认人 | 日期 / 依据 |
|---|---|---|---|
| A-1 | FR-000 归属变更（原「归 B19F1 后续任务」→ B35F1 承接） | 发起者 ✅ **已正式签署** | 2026-12-11 specify 轮拍板 Q1=A（spec Clarifications）+ **2026-12-11 人工验收会话签署** |
| A-2 | `OtlpExporter.on_trace_record` 具名扩展（B21F1「三方法」面增量） | 发起者 ✅ **已正式签署** | 2026-12-11 clarify 轮拍板（载体 = 专用 fan-out span 之配套钩子 · spec FR-003 预授权）+ **人工验收会话签署** |
| A-3 | B-1…B-3 断言更新（13→14 · `on_trace_record` 翻转 ×2 · 拆分而不删） | 发起者 ✅ **已正式签署** | 随 A-1 / A-2 的工程落地（原断言原文保留为历史注记 · §3.4）+ **人工验收会话签署** |
| A-4 | B-4 / B-5 测试常量只增（`RECORD_FIELDS` += fanout · 含 N-3 / N-4） | 发起者 ✅ **已正式签署** | 随 A-1 的工程落地（B20F1/B20F2 spec 既有「按 14 重读」注记）+ **人工验收会话签署** |
| A-5 | B-6 / B-7 门禁名单只增（`_otlp_fanout.py` 具名例外 · 含 N-5 两验收脚本 + N-6 导入纪律重构） | 发起者 ✅ **已正式签署** | 随 A-2 的工程落地（「只增不放宽」· §3.4）+ **人工验收会话签署** |

> **签署记录**：发起者于 **2026-12-11** 人工验收会话确认——
> `checks = 51, failures = 0` · `B35F1 acceptance: PASS` ·「人工验收通过」——
> 据此 A-1…A-5 全部正式签署完成（实体决策记录见
> `specs/b35f1-otlp-production-validation/spec.md` Clarifications 节：
> Q1=A / 载体 = 专用 fan-out span / stub = gRPC 主力 + 进程内补充 /
> checkpoint_id 维持不导出）。**合入闸门已解除**。

### 4.3 质量门禁 5 偏离（沿用 B21F1 先例 · 已追认）+ Q4 真实后端冒烟记录

- **质量门禁 5（真实模型轮）**：沿用 B20F1 / B20F2 / B21F1 同一偏离口径（spec「质量门禁 5
  偏离登记」节）；真实模型轮由 **B25F1（M4 · 双跑验收）** 承接（`harness/features/
  B25F1_双跑验收与迁移说明.md`「下游承接（B21F1）」D-1 机制已含 OTLP 导出证据）。
  本 feature 判据未放宽：本地图 + fake 模型 + stub 接收端（gRPC 真 wire + 进程内）/ 剖面
  轮次照常执行（§3.1–§3.3）。
- **Q4 真实后端冒烟**：**本轮未执行**（默认口径 = 可选人工证据 · 不入 CI · spec Q4）。
  原因：本地无 Langfuse / Phoenix / OpenLIT 服务实例；按 B21F1 X-4 先例以**替代证据**
  闭合——stub 剖面转录（§3.2 A3 + `test_b35f1_receiver.py` 三后端剖面各 ≥ 1 例 +
  第四方 ≥ 1 例）。若发起者后续本地起服务，可按 `harness/examples/B21F1/README.md` §2
  命令冒烟并在本节追加记录（端点 / 次数 / 零出站归因）。

## 5. 遗留问题

1. **as-of 漂移观察项**：三后端摄取口径 as-of 2026-11-24（B21F1）+ 2026-12-11（clarify 轮
   补充：Langfuse 仅 HTTP / 无 event 摄取面）——实现轮已按原则 XI 重核（T036 · 见 §3 附注）；
   此后口径演进时重核并更新 `harness/examples/B21F1/README.md` §6.4。
2. **B25F1 复验承接项**：真实模型轮（质量门禁 5）+ GAP-1…GAP-5 最终验收闭合（GAP-5 销账）
   + fan-out 导出证据（OTLP 真后端可选）。
3. **checkpoint_id 未来导出**：若发起者要求随 OTLP 导出（第三方平台与 checkpoint 关联），
   走 B21F1 §3 预留通道单独登记（破 B21F1 映射表锁定 + B18F1 空属性口径评估）——本轮维持
   不导出（clarify 拍板）。
4. **fan-out span 命名 / 键清单演进**：`fanout {target}` 命名与 5+1 键清单为 B35F1 冻结口径；
   上游 semconv 或三后端摄取口径演进时按原则 XI 重核。
