# Quickstart: B35F1 验证指南

**Date**: 2026-12-11 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

> 本文件是**验证 / 运行指南**：每个阶段跑什么命令、预期什么结果。实现细节见
> [contracts/](./contracts/) 与 [data-model.md](./data-model.md)；任务分解见 `tasks.md`（/speckit.tasks）。

---

## 0. 前置

```bash
# 环境：Python ≥ 3.11 · [otlp] extra（wire/SDK 相关用例需要；缺席即 skip）
.venv/bin/python -c "import grpc, opentelemetry; print('otlp closure ok')"
# 预期：otlp closure ok（缺包 ⇒ pip install -e '.[otlp]'——这是既有 extra，非本 feature 新增）

# 基线（实施前 MUST 重跑 · 宪法 v1.11.0）
.venv/bin/python -m pytest -q --tb=no
# 预期基线（2026-12-11 实测）：3230 passed, 12 skipped
```

## 1. FR-000 链路补齐验证（先红后绿）

```bash
# 红（实施前）：3 个 skip（reason「B19F1 尚未落地 TraceRecord.fanout」）
.venv/bin/python -m pytest tests/runtime/test_b11f1_export_integration.py -q
# 绿（实施后）：3 passed —— 零改动该文件（断言迁就实现 = 违规）

# 新增链路用例
.venv/bin/python -m pytest tests/observability/test_b35f1_record_link.py -q
# 预期：全绿。覆盖：TraceRecord 14 字段 / to_jsonable 原样 / _producer 读 payload /
#       JSONL 行含 fanout / SQLite 行含 fanout / 查询结果含 fanout / 标准任务 None
```

判据映射：**SC-000**（链路通 · A5 前置）。契约：[record-link-contract.md](./contracts/record-link-contract.md)。

## 2. FR-003 fan-out 映射单测

```bash
.venv/bin/python -m pytest tests/observability/test_b35f1_fanout_mapping.py -q
# 预期：全绿。覆盖：5+1 键冻结名 / timeout·arg JSON 字符串（null ⇒ "null"）/ send_index int /
#       producer_node 省略（不伪造）/ span_id 新前缀派生 / name = "fanout {target}" /
#       kind INTERNAL / status UNSET / 时间 join 节点 span / 父 = 节点 span context /
#       标准任务无属性（负向）/ 节点 span 零改动（负向）
```

判据映射：**A5 / SC-002** 的单元段。契约：[fanout-otlp-mapping-contract.md](./contracts/fanout-otlp-mapping-contract.md)。

## 3. FR-001/002/004 stub 实跑 + 剖面（Linux 全量档）

```bash
.venv/bin/python -m pytest tests/observability/test_b35f1_receiver.py -q -m "linux_only and full_install"
# 预期：全绿。覆盖：
#   ① gRPC stub 真 wire 实收（endpoint= 模式）：span 正确性五项断言（FR-002）
#   ② 进程内 stub（exporter= 模式）：fan-out span 数据契约
#   ③ 三后端剖面各 ≥ 1 例 + 第四方剖面 ≥ 1 例（SC-003）
#   ④ 负向：checkpoint_id 不出现 / 标准任务无 freegraph.fanout.* / 节点 span 无 freegraph.*
```

判据映射：**A1 / A2 / A3**。契约：[receiver-stub-contract.md](./contracts/receiver-stub-contract.md)。

## 4. FR-005 失败隔离四形态

```bash
.venv/bin/python -m pytest tests/observability/test_b35f1_failure.py -q -m "linux_only and full_install"
# 预期：全绿。四形态（unreachable / timeout / reject_after(n) / raise_midway）下：
#   运行成功率 100% · 终态与无故障基线差异 0 · 无异常泄漏 · 四路诊断面记录 · BaseException 不吞
```

判据映射：**A4 / SC-004**。

## 5. FR-006 零出站 / 零 env 复验

```bash
.venv/bin/python -m pytest tests/observability/test_b35f1_default_off.py -q
# 预期：全绿。subprocess + sys.modules 断言：
#   ① import freegraph.observability 不加载 opentelemetry / grpc
#   ② 未注入 tracer 跑 fan-out 图 ⇒ 零记录 / 零出站 / 行为差异 0
#   ③ 设置 OTEL_* / LANGSMITH_* env ⇒ 行为不变
#   ④ 注入 exporter 但图无 fan-out ⇒ 零 fan-out 导出（缓冲 no-op）

# G27 零出站动态断言（只观测不阻断）+ G28 断网等价性（Linux 专属 · unshare --net 网络命名空间重跑全量 · 通常由 CI 执行）
.venv/bin/python harness/scripts/gates/gate_G27_zero_egress.py
.venv/bin/python harness/scripts/gates/gate_G28_offline_equiv.py   # 需网络命名空间权限（CI 全量档跑）
```

判据映射：**A6 / SC-005**。

## 6. 契约 / 门禁 / 差分

```bash
.venv/bin/python -m pytest tests/contracts/test_b35f1_contracts.py tests/contracts/test_b35f1_gates.py -q
# 预期：全绿。冻结面负向守卫（G-1…G-10 · 见 gate-and-frozen-surface-contract §1）+
#       依赖零变化 / 无 env / 无网络 / 无自研编码

.venv/bin/python -m pytest tests/differential/test_b35f1_otlp_parity.py -q
# 预期：D-3501…D-3508 全绿（上游缺席 ⇒ 按 B5F2 纪律 skip 属正常）
```

判据映射：**A6 / SC-006 / SC-007**。契约：[upstream-parity.md](./contracts/upstream-parity.md)。

## 7. 既有测试更新核对（红名单 B-1…B-13）

```bash
# B-1…B-5（断言更新）+ B-6/B-7（门禁名单只增）落地后：
.venv/bin/python -m pytest tests/contracts/test_b21f1_contracts.py tests/observability/test_b21f1_export.py \
    tests/observability/test_b20f1_format.py tests/observability/test_b20f2_sqlite_write.py \
    tests/contracts/test_b19f1_gates.py tests/contracts/test_architecture.py -q
# 预期：全绿（更新处均带「B35F1 · 追认」注记 · 拆分而不删）

# 全量回归（B-13 硬约束：只增不减）
.venv/bin/python -m pytest -q --tb=no
# 预期：passed ≥ 3233（基线 3230 + B-8 转绿 3）· skipped ≤ 9 · 无新增失败
```

## 8. 示例与一键验收

```bash
# 三示例 --help（不依赖用户侧 HTTP exporter · B21F1 纪律）
.venv/bin/python harness/examples/B21F1/phoenix.py --help
.venv/bin/python harness/examples/B21F1/openlit.py --help
.venv/bin/python harness/examples/B21F1/langfuse.py --help
# 预期：退出码 0 · 文案含端点形态 / 凭证占位 / fan-out 场景说明

# 一键验收（A1–A6）
.venv/bin/python harness/verification/B35F1/acceptance.py
# 预期：B35F1 acceptance: PASS · checks = N, failures = 0（A1–A6 全绿）
```

判据映射：**A1–A6 / FR-008**。契约：[backend-integration-contract.md](./contracts/backend-integration-contract.md)。

## 9. 人工验证记录（原则 V · 五段式）

`harness/verification/B35F1/manual-verification.md` 五段：

1. **验证环境**：基线转录（§0）+ 版本钉住；
2. **验证步骤**：§1–§8 命令转录；
3. **实际输出**：fake 轮 stub 实跑转录（gRPC 实收 span 摘要 + 剖面结果 + 失败隔离四形态）；
4. **结论**：A1–A6 判定 + **治理追认清单 A-1…A-5 签署**（确认人 + 日期 · 合入前 MUST 完成）+ Q4 真实后端冒烟记录（若做：端点 / 次数 / 零出站归因；未做：原因 + 替代证据）；
5. **遗留问题**：as-of 漂移观察项 / B25F1 复验承接项。

文档守卫：`tests/runtime/test_b35f1_manual_record_guard.py`（**记录写就后**加入 · 防永久红）。

## 10. 门禁复跑（收尾）

```bash
# G21–G30 全量（harness/scripts/gates/gate_G*.py · 10 个门禁脚本）
for g in harness/scripts/gates/gate_G*.py; do .venv/bin/python "$g" || echo "FAIL: $g"; done
# 预期：零 FAIL（G23 许可证 / G26 网络静态 / G27 零出站动态 / G28 断网等价 重点核对——
#       本 feature 零新增依赖 / 零新网络面 / `_otlp_fanout.py` 无网络）
```
