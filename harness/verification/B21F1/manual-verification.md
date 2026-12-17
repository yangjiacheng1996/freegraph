# B21F1 · OTLP 导出插件（可选 extra）+ 后端对接文档 —— 人工验证记录

> **状态**：已完成。T050 / T052 已执行并获发起者书面追认（2026-11-24）；T054 文档守卫已通过。

## 1. 验证环境

- Python：**3.11.16**（`/home/ctyun/workspace/github/freegraph/.venv`）。
- 平台：Linux x86_64。
- `[otlp]` 实测闭包（`uv pip install -e ".[otlp]"`）：`opentelemetry-api 1.45.2` ·
  `opentelemetry-sdk 1.45.2` · `opentelemetry-semantic-conventions 0.66b2` ·
  `opentelemetry-exporter-otlp-proto-grpc 1.45.2` ·
  `opentelemetry-exporter-otlp-proto-common 1.45.2` ·
  `opentelemetry-exporter-otlp-common 0.66b2` · `opentelemetry-proto 1.45.2` ·
  `googleapis-common-protos 1.76.0` · `grpcio 1.85.3` · `protobuf 7.36.2` ·
  `typing-extensions`（既有白名单）。
- 基础安装：`dependencies = []`；`[otlp]` 默认不安装。

### 1.1 基线

- 实施前基线（plan 记录 · 2355 collected）：**`2345 passed, 10 skipped`**。
- `git diff --exit-code -- harness/demo/target.py src/freegraph/contracts/trace.py src/freegraph/contracts/protocols.py`
  ⇒ **无输出（退出码 0）**，冻结契约零改动。
- 实施后全量回归（T049）：**`2426 passed, 10 skipped`**（见 §3.5）。

## 2. 验证步骤

1. `uv pip install --python .venv -e ".[otlp]"`。
2. `python -m pytest tests/observability/test_b21f1_*.py tests/contracts/test_b21f1_*.py tests/differential/test_b21f1_otlp_parity.py -q`。
3. `python harness/verification/B21F1/acceptance.py`。
4. `python harness/scripts/gates/gate_G23_licenses.py --project specs/b3f1-scaffold-ci-gates/contracts/extras-v2.toml`。
5. 三示例 `python harness/examples/B21F1/<name>.py --help`（不要求安装 HTTP exporter）。
6. `python -m pytest -q --tb=no`（全量回归）。

## 3. 实际输出

### 3.1 显式端点 / 桩 / 最小 gRPC（acceptance.py）

```text
[PASS] A1 基础依赖为空
[PASS] A1 [otlp] 仅 gRPC 协议实现 + OTel SDK
[PASS] A1 无 certifi / HTTP exporter
[PASS] A1 无自研 protobuf / wire 编码 / OTLPSpanExporter 门面
[PASS] A2 示例存在：phoenix.py
[PASS] A2 示例存在：openlit.py
[PASS] A2 示例存在：langfuse.py
[PASS] A2 示例存在：README.md
[PASS] A2 --help 成功：phoenix.py
[PASS] A2 --help 成功：openlit.py
[PASS] A2 --help 成功：langfuse.py
[PASS] A3 文档标记：OpenLIT 旧路径 404
[PASS] A3 文档标记：https://docs.openlit.io/latest/overview
[PASS] A3 文档标记：as-of
[PASS] A3 文档标记：能力分工 / 重叠
[PASS] A3 文档标记：无默认推荐
[PASS] A3 文档标记：HTTP exporter 是**用户侧依赖**
[PASS] A3 文档标记：只连不嵌
[PASS] A4 默认关闭 / 零 OTel import / 忽略 env
[PASS] A4 默认路径框架出站 == 0
[PASS] A5 桩 exporter：图结果不变
[PASS] A5 桩 exporter：2 个完整 span
[PASS] A5 最小 gRPC：图结果不变
[PASS] A5 最小 gRPC：每 span 一次 Export
[PASS] A5 最小 gRPC：trace_id 非空
checks = 25, failures = 0
B21F1 acceptance: PASS
```

### 3.2 许可证归一 / G23

```text
[G23] 被检查的包数 = 19（并集口径：闭包包集 ∪ 取证作用域根下扫到的 dist-info）
[G23] PASS —— 许可证白名单（4 级证据链 · 5 个精确 SPDX id）
```

`protobuf 7.36.2` 的元数据为散文 `License: 3-Clause BSD License`；G23 经**仅此一包 /**
仅此一字符串**的具名归一为 `BSD-3-Clause`（依据其 LICENSE 文件），未放宽白名单。

### 3.3 三个后端示例

- 三个 `--help` 在**未安装**用户侧 HTTP exporter 的环境下均退出 0。
- `openlit.py` / `langfuse.py` 在缺少 HTTP exporter 时打印
  `pip install "opentelemetry-exporter-otlp-proto-http>=1.20"` 并以退出码 2 结束。
- **真实后端冒烟**：本机无 Phoenix / OpenLIT / Langfuse 运行环境 ⇒ 按 SC-015
  用**最小 gRPC 接收端 + 桩接收端**替代；未声称「已接真实后端」。

### 3.4 默认关闭 / 零出站 / 失败隔离

- 默认关闭 / 零 OTel import / 忽略 `OTEL_*` / `LANGSMITH_*`：§3.1 A4 全 PASS。
- 失败隔离：`tests/observability/test_b21f1_failure.py` **10 passed**
  （不可达端点、用户 exporter 异常、`FAILURE`、`on_error` 异常、`BaseException` 不吞、
  不重试、并发、`last_error` 不清空）。
- 最小 gRPC 接收端：`tests/observability/test_b21f1_transport.py` **1 passed**
  （每 span 一次 `Export`，name / trace_id / parent / `gen_ai.*` 属性可校验）。

### 3.5 全量回归 / 门禁

```text
2426 passed, 10 skipped
```

- `pytest tests/contracts/test_architecture.py tests/gates -q`：**185 passed**。
- G21 / G23：`--project specs/b3f1-scaffold-ci-gates/contracts/extras-v2.toml` ⇒ **PASS**（被检查包数 = 19）。
- G24 / G25 / G26 / G27：**PASS**（G26 例外名单 = `['freegraph.observability._otlp_transport']`；
  G27「框架出站 = 0 · 用户出站 = 2（记录在案，不判失败）」）。
- `harness/demo/target.py` 与冻结契约文件 diff 为空（§1.1）。
- T041：`spec.md` §6 的 G23 `protobuf` 具名归一与 B19F1 import 例外两行**已存在**，无漂移。
- **GitHub Actions CI**：**7/7 作业全绿**（run `45365129113` · `head_sha = 45b50b6` ·
  ubuntu 3.11/3.14 + ubuntu-arm64 3.11 + macOS 3.11/3.14 + Windows 3.11/3.14；
  Linux 档的 G22 / G27 / G28 均真跑通过；G28 已登记 2 条 B21F1 回环 gRPC 排除项）。

## 4. 结论

- **A1** 可选 `[otlp]` + 不自研 OTLP 编码：PASS（依赖声明 / AST 扫描 / G23）。
- **A2** 三个后端最小对接示例：PASS（三文件 + `--help` + README 分工表）。
- **A3** 已知失效风险说明：PASS（旧路径 404、现行 URL、as-of、HTTP 用户侧依赖、只连不嵌）。
- **A4** 默认关闭，仅显式传入时生效：PASS（零 OTel import / 零框架出站 / 忽略 env）。
- **A5** 可导出到任一 OTel 后端：PASS（桩 + 最小 gRPC；真实后端按 SC-015 记录替代证据）。
- **SC-001…SC-015**：见 tasks.md 追溯表与上述证据；`TraceRecord` / `context` /
  `checkpoint_id` / `node` 不导出；不消费 B20F2 `query()`。

### 4.1 最终审计（T055）

- FR-001…FR-041 / SC-001…SC-015：逐条映射到 tasks.md 的追溯表与上述测试 / 验收证据；
  无零覆盖项。
- plan 红名单 B-1…B-17：已逐条核对（白名单 12→19、`SIGNED_SOURCE_FILES` +3、
  L5 / B19F1 import 例外、G26 例外、G23 归一、`__all__` 只增、CI 安装 `[otlp]`、
  全量计数只增）。B-16 文档守卫在记录写就后加入。
- P-01…P-07 ↔ X-1…X-5：三态标注一致（SAME / STRICTER / DIFF 与 spec §Upstream Parity 一致）。
- 无未登记澄清标记 / 无占位符 / 无越界实现（未做 async / UI / Agent Server /
  自托管后端 / `DateTime` / `TraceRecord` 导出 / `query()` 消费 / `resource_attributes`）。
- G23 / G26 / B19F1 例外均为**具名且最小范围**；其余模块禁令不变。

### 4.2 治理追认

- 宪法 v1.17.0 `[otlp]` 具名例外：已正式修订；**已由发起者于 2026-11-24 书面追认**（确认人：发起者本人）。
- G3 白名单 12 → 19；G23 `protobuf` 归一；G26 / B19F1 import 例外：
  均已登记；**已由发起者于 2026-11-24 书面追认**（确认人：发起者本人）。
- **质量门禁 5 偏离**：已登记；真实模型轮由 **B25F1（M4 双跑验收）** 承接，
  承接条款已写入 `harness/features/B25F1_双跑验收与迁移说明.md` §「下游承接（B21F1）」。
- **追认已完成，可合入**；本条记录由发起者于 2026-11-24 在本会话中确认并授权写入。

## 5. 遗留问题

- **真实后端冒烟**：本机环境不可得 ⇒ 已用最小 gRPC 接收端 / 桩接收端替代；待补验证项 =
  Phoenix / OpenLIT / Langfuse 各一次真实导出。
- **真实模型轮**：偏离到 **B25F1**（质量门禁 5 承接）。
- v1 不提供 async / 后台线程 / batching 导出；不提供 `close()` / 上下文管理器。
- v1 不导出 `TraceRecord` / `context` / `checkpoint_id` / `node`。
- v1 不提供 `resource_attributes` 参数（固定 `service.name="freegraph"`）。

## 6. 2026-12-17 增量节（OTLP 验收落地 · SC-016 / SC-017）

> 本增量节承接 `specs/b21f1-otlp-export/spec.md` 2026-12-17 增量节（裁定 22 / 23 ·
> FR-042…FR-051 · SC-016…SC-018）· `plan.md` 增量计划节（D-16…D-19）·
> `tasks.md` Phase 10–13（T057–T072）。§1–§5 = 2026-11-24 历史基线（拆分而不删 ·
> 逐字保留）。

### 6-1 环境生效条件（T057 · E-9 · 2026-12-17 实测）

- **Docker 权限**：`docker info` 退出码 = **1**（Docker 29.10.2 已安装 · 当前用户
  `ctyun` **不在 docker 组** ⇒ permission denied）。解法（用户侧）：
  `sudo usermod -aG docker "$USER" && newgrp docker` 或逐命令 `sudo docker`。
- **loopback 端口探针**（标准库 socket · timeout=1s）：`127.0.0.1:4317` = **closed** ·
  `6006` = **closed** · `3000` = **closed**。
- **`arize-phoenix`**：项目 `.venv` = **NOT-INSTALLED**（环境侧动作：隔离 venv 起
  Phoenix 真实例 · **不写入** freegraph 依赖声明 / 发行元数据）。
- **结论**：docker 权限未解决 ⇒ 按 plan R-16 走生效条件处理；SC-016 / SC-017 按
  环境门控（真跑 / skip 登记）推进 · **MUST NOT 静默降级**。

### 6-2 实施前基线（T058 · 宪法 v1.11.0）

**日期**：2026-12-17（UTC 06:30 左右）· 环境同 §6-1。

| # | 实跑 | 实测输出 | 预期 | 结果 |
|---|---|---|---|---|
| ① | `.venv/bin/python harness/verification/B21F1/acceptance.py` | `checks = 25, failures = 0` · `B21F1 acceptance: PASS`（E-4） | 25 项 PASS | ✅ |
| ② | `.venv/bin/python harness/verification/B35F1/acceptance.py` | `checks = 51, failures = 0` · `B35F1 acceptance: PASS`（E-5 · 不重复销账核对） | 51 项 PASS | ✅ |
| ③ | OTLP 18 文件 pytest（命令块见 quickstart §11.4 ③） | `125 passed in 9.66s`（E-6） | 125 passed | ✅ |
| ④ | 计数断言 + `git diff --stat src/` | `counts: 11 50 32 8` · `src diff: EMPTY`（E-7） | 11/50/32/8 + 空 | ✅ |
| ⑤ | 全量套件基线 `.venv/bin/python -m pytest -q --tb=no` | **`3921 passed, 17 skipped, 17 warnings in 204.25s (0:03:24)`** | 绿基线（只增不减） | ✅ |

> 历史下限：2026-11-24 旧基线 `2345 passed, 10 skipped`（仅作下限 · 实现后 T072 与
> 本表 ⑤ 的**当日基线**比较）。四实跑 + 全量基线全绿 ⇒ 后续任何变红可归因到本增量
> 的实现形态（宪法 v1.11.0 基线义务已满足）。

### 6-3 实际输出（SC-016 Phoenix 证据 + SC-018 四实跑复验 / 全量回归）

#### 6-3-A Phoenix 真实例（T060 / T063 · 2026-12-17 实测 · as-of）

- **实例获取（环境侧 · 不写入 freegraph 依赖声明）**：docker 权限缺失（`docker info`
  rc=1 · 当前用户不在 docker 组 · `sudo -n` 需密码）⇒ 按 plan D-18 替代路径，在**隔离
  venv**（`/tmp/opencode/phoenix-venv` · `uv venv --python 3.11` + `uv pip install
  arize-phoenix`）安装 **arize-phoenix 23.0.0**（环境侧包 · 项目 `.venv` 零改动 ·
  freegraph 依赖声明零改动）。
- **启动命令**：`PHOENIX_PORT=6006 PHOENIX_GRPC_PORT=4317 PHOENIX_HOST=127.0.0.1
  PHOENIX_WORKING_DIR=/tmp/opencode/phoenix-data phoenix serve`（后台）。
- **端口**：4317（OTLP gRPC）OPEN · 6006（HTTP / GraphQL）OPEN。
- **GraphQL 回读 schema 实测钉死**（标准库 urllib · 零新增依赖）：
  - `POST http://127.0.0.1:6006/graphql` · 变量 `{"traceId": "<hex32>"}`；
  - 查询 `getTraceByOtelId(traceId: String!) { traceId numSpans spans(first: 100) {
    edges { node { spanId name parentId attributes } } } }`；
  - `spanId` / `parentId` 为 OTel 十六进制 id（无 parent ⇒ `null`）；
  - `attributes` 为 JSON 字符串且**点号键展开为嵌套字典**（如
    `{"freegraph": {"fanout": {...}}}`）⇒ 测试侧展平回点号键比对；
  - Phoenix 摄取时附加派生键（非 freegraph 映射表产物 · 实测）：`openinference.span.kind`
    / `tool.name` / `session.id` ⇒ 属性面断言 = 「expected ⊆ actual 且 extras ⊆
    Phoenix 注入键集合」。
- **摄取可见性**：导出后 `getTraceByOtelId` ~0.35s 可见；**首次可见时可能部分 span
  已提交** ⇒ 轮询等 `numSpans >= 预期数`（15s 超时）后再断言（曾实测一次过渡态
  numSpans=7<10 ⇒ 已加固轮询）。
- **真跑输出**（`.venv/bin/python harness/verification/B21F1/acceptance.py`）：

```text
[PASS] A5+ Phoenix：图结果不变
[PASS] A5+ Phoenix：export_errors == 0
[PASS] A5+ Phoenix：单一 run_id
[PASS] A5+ Phoenix：trace 落 Phoenix（GraphQL 可见）
[PASS] A5+ Phoenix：trace_id == 预期派生值
[PASS] A5+ Phoenix：numSpans == 10（7 节点/模型/工具 + 3 fan-out）
[PASS] A5+ Phoenix：父子树与执行一致（差异 == 0）
[PASS] A5+ Phoenix：属性面 = 逐键直映射 + gen_ai.conversation.id 派生
[PASS] A5+ Phoenix：fan-out span freegraph.fanout.* 5+1 键可见
checks = 34, failures = 0
B21F1 acceptance: PASS
```

- **pytest 用例**：`tests/observability/test_b21f1_real_backend.py` ⇒ **4 passed**
  （真跑 · Phoenix 可达）；Phoenix 不可达时实测 **4 skipped**（环境门控 · 缺席即 skip）。
- **skip 路径实测**（停 Phoenix 后）：acceptance 输出
  `[SKIP] SC-016 Phoenix 不可达（127.0.0.1:4317）· 登记待补项（manual-verification §6-4）`
  + `checks = 25, failures = 0` + `B21F1 acceptance: PASS`（rc 0 · 既有 25 项保持）。
- **守卫**：`tests/runtime/test_acceptance_script.py` ⇒ **15 passed**（含
  `test_b21f1_one_click_acceptance_script_passes` · `:262` 不破）。

**真实后端实测发现（登记 · 本增量零 src 改动不修）**：

1. **fan-out span_id 跨 run 碰撞**：B35F1 映射口径 `span_id = sha256("freegraph:fanout:"
   + task_id)[:8]` 不含 `run_id`；同一图形（同节点名）重复运行时 task_id 相同（如
   `worker:0`）⇒ **span_id 重复** ⇒ Phoenix `spans` 表以 span_id 去重（实测：第 2 轮
   起的 fan-out span 被静默丢弃 · gRPC Export 仍返回成功）。本增量验收载体以**唯一
   token 节点名**（`fan_<tok>` / `worker_<tok>`）规避；该边界登记给 **B25F1 终验 /
   B35F1 后续增量**（FR-047 `src/` 零改动红线 · 本增量不修）。B35F1 既定判据
   （stub 真 wire / 剖面）不受影响。
2. **Phoenix GraphQL attributes 嵌套 + 附加 openinference 键**（见上）——断言语义已按
   实测写死；Phoenix 版本升级若改变 schema / 注入键 ⇒ 按 as-of 纪律重核（R-17）。

#### 6-3-B SC-018 四实跑复验 + 全量回归（T071 / T072 实测 · 2026-12-17）

| # | 实跑 | 实测输出 | 基线 | 结果 |
|---|---|---|---|---|
| ① | `.venv/bin/python harness/verification/B21F1/acceptance.py` | `checks = 34, failures = 0` · `B21F1 acceptance: PASS`（既有 25 项 + A5+ 9 项 · Phoenix 可达真跑） | 25 项保持只增 | ✅ |
| ② | `.venv/bin/python harness/verification/B35F1/acceptance.py` | `checks = 51, failures = 0` · PASS | 51 项 | ✅ |
| ③ | OTLP 18 文件 + 新 `tests/observability/test_b21f1_real_backend.py` pytest | **129 passed in 10.06s**（= 125 基线 + 4 新增） | 125 只增不减 | ✅ |
| ④ | counts + `git diff --stat src/` | `counts: 11 50 32 8` · `src diff: EMPTY` · COMPAT 机读段 **57 行**恒定（compat 守卫 6 passed） | 11/50/32/8 + 空 | ✅ |
| ⑤ | 全量回归 `.venv/bin/python -m pytest -q --tb=no` | **3926 passed, 17 skipped, 17 warnings**（213.89s） | 实施前 3921 passed / 17 skipped · 只增不减（+5 = 新测试 4 + 守卫 1） | ✅ |

> **偶发修复记录**：全量运行曾出现一次 `test_b21f1_one_click_acceptance_script_passes` 偶发
> 失败（Phoenix 瞬态）⇒ 加固轮询（`_phoenix_wait_trace` / `_wait_trace`：超时 15→30s ·
> 瞬态网络/服务错误容忍继续轮询）⇒ 重跑全量全绿（3926 passed）；单文件与验收复跑稳定通过。

### 6-6 最终审计（T070 · 2026-12-17）

- **裁定引用**：裁定 22（Q7 = A · Phoenix wire 级）+ 裁定 23（Q8 = B · LangFuse 真实
  实例）——记录 = spec Clarifications Session 2026-12-17；本增量零破冻结面 ⇒
  **无新追认包**（记录裁定引用 + 证据）。
- **FR / SC 追溯**：FR-042…FR-051 / SC-016…SC-018 双向映射（`tasks.md` 增量追溯表）
  逐条核对，无零覆盖项；SC-016 → acceptance A5+（9 项）+ `tests/observability/
  test_b21f1_real_backend.py`（4 passed）；SC-017 → §6-5 证据（v4.99.0 · 10
  observations）+ 守卫 `test_incremental_section_and_sc017_evidence`；SC-018 →
  四实跑 + 全量回归（§6-3-B）。
- **锚点重核落档一致**：`contracts/upstream-parity.md` §8 ↔ spec 增量节 §6 一致
  （4 处行号订正 + 1 处行为细节登记 · 结论零翻转 · FA-01…FA-10 命名空间分离）。
- **扫描清单复跑（FA-01…FA-10）**：全绿（§6-2 实施前 + §6-3-B 实施后；acceptance 34 ·
  B35F1 51 · OTLP+新文件 129 · counts 11/50/32/8/57 · src diff 空 · compat 6 passed）。
- **W-1…W-7 逐条**：W-1 COMPAT :112 步 27 销账 ✓ · W-2 COMPAT :274 E 域重读 ✓ ·
  W-3 COMPAT :261 机读行核对（**逐字不变** ✓ 与 E-8 一致）· W-4 COMPAT :49 承接注记
  （不重复销账）✓ · W-5 spec Status 已订正（clarify 轮）✓ · W-6 行业定位报告 §2.3
  注记 ✓（**只注记不改正文**）· W-7 B35F1 :15 兑现回填 ✓。
- **约束核对**：无 unresolved 标记 · 无「留给 v2」runtime 提法 · 无 out-of-scope 改动
  （`src/` 零改动 · 零新增依赖 · 零新增公开符号）· `harness/demo/target.py` 零改动。
- **遗留问题更新**：
  - 真实后端验收：**Phoenix ✓（SC-016 真跑）· LangFuse ✓（SC-017 真跑 · v4.99.0）**；
    OpenLIT 真实例导出仍为历史待补（不在本增量 SC-016 / SC-017 要求内 · 文档 as-of
    已复核）——留待用户按需自验或后续增量。
  - 真实模型轮仍由 **B25F1** 承接（H-5 / FR-014 在位）；本增量 SC-016 / SC-017 证据 =
    B25F1 可消费资产；**GAP-5 销账归 B25F1**（本步不重复销账）。
  - **真实后端实测发现登记**（见 §6-3-A）：fan-out span_id 跨 run 碰撞（登记给 B25F1 /
    B35F1 后续增量 · 本增量零 src 改动不修）· Phoenix GraphQL 属性嵌套与注入键 ·
    LangFuse v4 认证 / 查询 API 漂移（README 2026-12-17 注记）。
  - LangFuse 栈 / Phoenix 实例为本地环境侧实例（隔离 venv / docker compose · 凭证为
    测试占位）。

### 6-4 skip 登记（SC-016 环境不可得分支 · 待补项）

**未触发** —— Phoenix 真实例经隔离 venv 真跑成功（见 §6-3-A）。环境不可得时的 skip
路径已实现并**实测**：停 Phoenix 后 acceptance 输出
`[SKIP] SC-016 Phoenix 不可达（127.0.0.1:4317）· 登记待补项` + `checks = 25, failures = 0`
+ `B21F1 acceptance: PASS`（rc 0）；`test_b21f1_real_backend.py` ⇒ `4 skipped`。

### 6-5 SC-017 LangFuse 真实例验收证据（五段式：环境 / 步骤 / 实际输出 / 结论 / 遗留问题）

**① 环境**（2026-12-17 实测 · as-of）：

- **LangFuse v4.99.0** 自托管栈（官方 self-hosting `docker-compose.yml` · 7 容器：
  `langfuse-web` / `langfuse-worker` / `langfuse-ai-gateway` / `clickhouse 26.3.62.3` /
  `minio`（`cgr.dev/chainguard/minio`）/ `redis:7` / `postgres:17`）· loopback
  `127.0.0.1:3000`。
- **docker**：经 `sudo` 可用（29.10.2 · compose v5.8.1）；dockerd 配置本地代理
  `http://127.0.0.1:10808`（systemd drop-in）后从 Docker Hub 拉取全栈镜像（直连
  `docker.langfuse.com`→`registry-1.docker.io` 不可达 · 原 mirror ~150KB/s；代理后
  ~4.1GB 快速完成）。
- **headless 初始化**（`/tmp/opencode/langfuse/.env` · `LANGFUSE_INIT_*`）：org
  `freegraph-org` / project `freegraph-proj` · public key `pk-lf-<local-test-pk>`（已脱敏）/
  secret key `sk-lf-<local-test-sk>`（已脱敏 · 本地测试占位凭证 · **不提交真实凭证**）。
- **用户侧 HTTP exporter**：隔离 venv `/tmp/opencode/langfuse-client-venv`
  （`opentelemetry-api/sdk` + `opentelemetry-exporter-otlp-proto-grpc` +
  `opentelemetry-exporter-otlp-proto-http` · **用户侧动作 · 不进 freegraph 依赖声明**）。

**② 步骤**：

1. `docker compose --project-directory /tmp/opencode/langfuse -f docker-compose.yml up -d`
   ⇒ 全部容器 healthy · `GET /api/public/health` ⇒ `{"status":"OK","version":"4.99.0"}`。
2. 运行既有示例（**`langfuse.py` 未修改** · `exporter=` 模式 · 惰性导入用户侧 HTTP exporter）：
   ```bash
   PYTHONPATH=src /tmp/opencode/langfuse-client-venv/bin/python harness/examples/B21F1/langfuse.py \
     --endpoint http://127.0.0.1:3000/api/public/otel/v1/traces \
     --public-key <local-test-pk> --secret-key <local-test-sk>   # 已脱敏
   ```
3. 确认方式 = **公共 API 查询** + 直接查 LangFuse ClickHouse：
   - `GET http://127.0.0.1:3000/api/public/v2/observations?traceId=<tid>&limit=50`（Basic auth pk:sk）
   - `docker exec langfuse-clickhouse-1 clickhouse-client ... "SELECT ... FROM events_full"`

**③ 实际输出**：

- 示例：`graph ok: result={'x': 1}` · `export_errors=0` · exit 0。
- 公共 API `/api/public/v2/observations`：`data` 长度 = **10**；`traceId` =
  `619d4a34041833cd341b7d3abe5e3632`；names = `a`, `add`, `chat`, `fan`,
  `fanout worker` ×3, `worker` ×3（= 7 节点/模型/工具 + 3 fan-out span）；观察类型推断
  `chat`=GENERATION · `add`=TOOL；span 树 `add`/`chat` 父 = `a`，`fanout worker` 父 =
  对应 `worker`。
- LangFuse ClickHouse `events_full` = **10** 行 · 同一 trace_id（父链 / 名称一致）。
- 零出站归因：loopback `127.0.0.1:3000` = **用户显式启用的合法出站**（FR-010 口径 ·
  不计入框架零出站违例）。
- **认证实测 + as-of 漂移登记**：示例的 `Authorization: Basic base64(pk:sk)` 在
  LangFuse v4.99.0 OTLP 端点被接受（`export_errors == 0` 且 10 observations 落库）。
  v4 现行文档（2026-12-17 复核）推荐 `Authorization: Bearer sk-...` +
  `langfuse-project-id` 头 + `x-langfuse-ingestion-version: 4`（实时摄取头 —— 本实测
  未带该头也即时可见）；旧查询 API `/api/public/traces` 在 v4 `events_only` 模式下
  404 ⇒ 确认方式用 `/api/public/v2/observations`。

**④ 结论**：**PASS** —— LangFuse 本地实例 wire 级证据落 LangFuse（trace_id 可查 ·
10 observations == 导出数 10 · span 树 / 名称正确 · fan-out span 可见 · 零错误）。

**⑤ 遗留问题**：① v4 文档认证口径（Bearer + project-id + 实时摄取头）与示例 Basic
auth 的差异已登记 README as-of 注记（Basic 仍被接受 · 不承诺长期兼容）；
② LangFuse 栈 / 凭证为本地测试实例；③ 若后续 v4 API 变更 ⇒ 按原则 XI 重核（R-20）。

### 6-7 人工验收签署（2026-12-17）

- **人工验收结论**：**PASS（通过）** —— 发起者于 2026-12-17 在本会话中确认人工验收通过。
- **验收依据**：`harness/verification/B21F1/acceptance.py` **34 checks / 0 failures
  / PASS**（既有 25 项 + A5+ 9 项）· B35F1 acceptance **51/51 PASS** · SC-016 / SC-017
  真实后端证据（§6-3-A · §6-5）· 全量回归 **3926 passed, 17 skipped** · `src/` 零改动。
- **签署**：确认人 = **发起者本人**；日期 = **2026-12-17**；本条记录由发起者于
  2026-12-17 在本会话中确认并授权写入（与 §4.2 同款口径 · 本增量零破冻结面 ⇒ 无新
  追认包 · 记录裁定 22 / 23 引用）。
