# B24F1 · 人工验证记录

**Feature**: B24F1 · 打包分发 + API 兼容矩阵 + `THIRD_PARTY_NOTICES`
**Date**: 2026-11-24
**Environment**: Linux · CPython 3.11.16 · uv 0.12.x · 仓库源码树

## 1. 环境

| 项 | 值 |
|---|---|
| OS | Linux |
| Python | 3.11.16 |
| 构建工具 | `uv`（`uv build`） |
| 安装方式 | 隔离 venv + wheel；`[otlp]` 从配置的包索引安装 |
| 仓库 | `yangjiacheng1996/freegraph` |

## 2. 步骤

1. `python harness/verification/B24F1/acceptance.py --record <file>`（A1–A3 + US1–US5）。
2. 按 `quickstart.md` 复核构建、纯度正 / 负向、隔离安装、`[otlp]`、矩阵与 README。
3. 记录实际输出到本文件第 3 节；迁移前基线见 §2.1。

### 2.1 迁移前基线（T002）

```text
$ git show HEAD:README.md | grep -c '^| `'
27
$ git show HEAD:README.md | grep '^| `Command`' | cut -d'|' -f4
 行为等价
$ uv build --out-dir /tmp/opencode/b24f1-baseline-dist
Successfully built freegraph-0.0.3.tar.gz
Successfully built freegraph-0.0.3-py3-none-any.whl
$ python harness/scripts/check_dist_purity.py /tmp/opencode/b24f1-baseline-dist
[纯度门禁] ✅ freegraph-0.0.3-py3-none-any.whl（wheel）——仅含包代码与必要元数据
[纯度门禁] ✅ freegraph-0.0.3.tar.gz（sdist）——仅含包代码与必要元数据
[纯度门禁] 2 个产物全部干净，可以发布。
purity_exit=0
```

发布流水线顺序（基线）：`.github/workflows/publish.yml` 的 `Build` → `Verify artifact purity` → `Publish to PyPI`。

T003 零运行时基线：`git diff -- src/freegraph harness/demo/target.py` 为空；`pyproject.toml` 的 `dependencies = []` 且只有 `otlp` extra；`src/freegraph/py.typed` 存在。

G8 / G19 / G29 基线：G8 / G19 从 `README.md` 的 `## API 兼容矩阵` 取行；G29 `--check-compat` 在 `COMPAT.md` 不存在时报告「未落地」并退出 0。迁移后三者取行源改为 `COMPAT.md`（已获发起者 2026-11-24 选项 A 追认）。

## 3. 实际输出

## 3. 实际输出

[PASS] A1 requires-python >= 3.11
[PASS] A1 基础依赖为空
[PASS] A1 唯一 extra = [otlp]
[PASS] A1 无 v2 extras
[PASS] A1 py.typed 存在
[PASS] A1 LICENSE = MIT
[PASS] A2 COMPAT.md 存在
[PASS] A2 affiliation 声明
[PASS] A2 机读段 27 行
[PASS] A2 Command = 部分等价
[PASS] A2 18 项覆盖表齐备
[PASS] A2 下游行：MemorySaver
[PASS] A2 下游行：InMemorySaver
[PASS] A2 下游行：CheckpointTuple
[PASS] A2 下游行：SqliteSaver
[PASS] A2 下游行：CompiledGraph.get_state
[PASS] A2 下游行：CompiledGraph.get_state_history
[PASS] A2 下游行：CompiledGraph.update_state
[PASS] A2 下游行：时间旅行
[PASS] A2 下游行：OtlpExporter
[PASS] A2 NOTICES §1
[PASS] A2 NOTICES protobuf 归一
$ uv build --out-dir /tmp/b24f1-dist-1rlb65_s
Building source distribution...
Building wheel from source distribution...
Successfully built /tmp/b24f1-dist-1rlb65_s/freegraph-0.0.3.tar.gz
Successfully built /tmp/b24f1-dist-1rlb65_s/freegraph-0.0.3-py3-none-any.whl
Building source distribution...
Building wheel from source distribution...
Successfully built /tmp/b24f1-dist-1rlb65_s/freegraph-0.0.3.tar.gz
Successfully built /tmp/b24f1-dist-1rlb65_s/freegraph-0.0.3-py3-none-any.whl

$ /home/ctyun/workspace/github/freegraph/.venv/bin/python /home/ctyun/workspace/github/freegraph/harness/scripts/check_dist_purity.py /tmp/b24f1-dist-1rlb65_s
[纯度门禁] ✅ freegraph-0.0.3-py3-none-any.whl（wheel）——仅含包代码与必要元数据
[纯度门禁] ✅ freegraph-0.0.3.tar.gz（sdist）——仅含包代码与必要元数据

[纯度门禁] 2 个产物全部干净，可以发布。
[PASS] A3 纯度正向退出码 0
[PASS] A3 wheel + sdist 均存在
[PASS] A3 wheel 不含 harness/
[PASS] A3 wheel 不含 .specify/
[PASS] A3 wheel 不含 .opencode/
[PASS] A3 wheel 不含 COMPAT.md
[PASS] A3 wheel 不含 THIRD_PARTY_NOTICES
[PASS] A3 sdist 不含 harness/
[PASS] A3 sdist 不含 .specify/
[PASS] A3 sdist 不含 .opencode/
[PASS] A3 sdist 不含 COMPAT.md
[PASS] A3 sdist 不含 THIRD_PARTY_NOTICES
$ /tmp/b24f1-base-qyjyadys/venv/bin/python -m pip install --no-index --no-deps /tmp/b24f1-dist-1rlb65_s/freegraph-0.0.3-py3-none-any.whl
Processing /tmp/b24f1-dist-1rlb65_s/freegraph-0.0.3-py3-none-any.whl
Installing collected packages: freegraph
Successfully installed freegraph-0.0.3
[PASS] US1 基础安装成功
$ /tmp/b24f1-base-qyjyadys/venv/bin/python -c import freegraph
[PASS] US1 import freegraph 成功
$ /tmp/b24f1-base-qyjyadys/venv/bin/python -m pip freeze
freegraph @ file:///tmp/b24f1-dist-1rlb65_s/freegraph-0.0.3-py3-none-any.whl#sha256=136e7a2db937320329d9cbb31dfe15e6545cb87bf1ca56e7bcf7ac46964f4f96
[PASS] US1 pip freeze 无第三方运行时依赖
$ /tmp/b24f1-otlp-pq_dpvfz/venv/bin/python -m pip install /tmp/b24f1-dist-1rlb65_s/freegraph-0.0.3-py3-none-any.whl[otlp]
Looking in indexes: https://mirrors.aliyun.com/pypi/simple/
Processing /tmp/b24f1-dist-1rlb65_s/freegraph-0.0.3-py3-none-any.whl (from freegraph==0.0.3)
Collecting opentelemetry-api>=1.20 (from freegraph==0.0.3->freegraph==0.0.3)
  Using cached https://mirrors.aliyun.com/pypi/packages/a9/2d/610db864d7513158cebb8f36cc88e67e73bd6c7aa1905ef18d89e1281c81/opentelemetry_api-1.45.2-py3-none-any.whl (60 kB)
Collecting opentelemetry-exporter-otlp-proto-grpc>=1.20 (from freegraph==0.0.3->freegraph==0.0.3)
  Using cached https://mirrors.aliyun.com/pypi/packages/e8/48/14301cac3d106e795eef7e89e191489f086b4e5ad26e47c9635a198e95f4/opentelemetry_exporter_otlp_proto_grpc-1.45.2-py3-none-any.whl (19 kB)
Collecting opentelemetry-sdk>=1.20 (from freegraph==0.0.3->freegraph==0.0.3)
  Using cached https://mirrors.aliyun.com/pypi/packages/9f/a5/9a3b793ef48245f2336a16beb2324c2397dbb3f987cd68942f77cca06156/opentelemetry_sdk-1.45.2-py3-none-any.whl (141 kB)
Collecting typing-extensions>=4.5.0 (from opentelemetry-api>=1.20->freegraph==0.0.3->freegraph==0.0.3)
  Using cached https://mirrors.aliyun.com/pypi/packages/49/d3/b8441a820a491ddfc024b0b0cf0393375b75ea13866d9c66727e54c2fc80/typing_extensions-4.16.0-py3-none-any.whl (45 kB)
Collecting googleapis-common-protos~=1.57 (from opentelemetry-exporter-otlp-proto-grpc>=1.20->freegraph==0.0.3->freegraph==0.0.3)
  Using cached https://mirrors.aliyun.com/pypi/packages/05/6d/78dc67a9e779e594b49bf62604034d3a6aa428a55afc729cafda4b7333e1/googleapis_common_protos-1.76.0-py3-none-any.whl (307 kB)
Collecting grpcio<2.0.0,>=1.63.2 (from opentelemetry-exporter-otlp-proto-grpc>=1.20->freegraph==0.0.3->freegraph==0.0.3)
  Using cached https://mirrors.aliyun.com/pypi/packages/fa/22/414f8c0d95d8a86be1a05e1997e7da7fa71a1d5078045eb274a679cac104/grpcio-1.85.4-cp311-cp311-manylinux2014_x86_64.manylinux_2_17_x86_64.whl (7.4 MB)
Collecting opentelemetry-exporter-otlp-common==0.66b2 (from opentelemetry-exporter-otlp-proto-grpc>=1.20->freegraph==0.0.3->freegraph==0.0.3)
  Using cached https://mirrors.aliyun.com/pypi/packages/a8/47/b3049e30b339c82e3c7ec1fc692185a5d5a3ba65a94c570bb39b2c0b8424/opentelemetry_exporter_otlp_common-0.66b2-py3-none-any.whl (12 kB)
Collecting opentelemetry-exporter-otlp-proto-common==1.45.2 (from opentelemetry-exporter-otlp-proto-grpc>=1.20->freegraph==0.0.3->freegraph==0.0.3)
  Using cached https://mirrors.aliyun.com/pypi/packages/e6/d6/0f30d38120a949aef70528f845bf539f80df62abb4b8e62fdf69c2b6df5a/opentelemetry_exporter_otlp_proto_common-1.45.2-py3-none-any.whl (15 kB)
Collecting opentelemetry-proto==1.45.2 (from opentelemetry-exporter-otlp-proto-grpc>=1.20->freegraph==0.0.3->freegraph==0.0.3)
  Using cached https://mirrors.aliyun.com/pypi/packages/7e/0d/a0b8f2b9efe2ec1abdf639d3696db9b1563ebeb11d91aac08ba7341e9122/opentelemetry_proto-1.45.2-py3-none-any.whl (72 kB)
Collecting protobuf<8.0,>=5.0 (from opentelemetry-proto==1.45.2->opentelemetry-exporter-otlp-proto-grpc>=1.20->freegraph==0.0.3->freegraph==0.0.3)
  Using cached https://mirrors.aliyun.com/pypi/packages/db/f3/3996583dd2906297a637af12114deddf7658af6e683fedb83be061983fb5/protobuf-7.36.2-cp310-abi3-manylinux2014_x86_64.whl (343 kB)
Collecting opentelemetry-semantic-conventions==0.66b2 (from opentelemetry-sdk>=1.20->freegraph==0.0.3->freegraph==0.0.3)
  Using cached https://mirrors.aliyun.com/pypi/packages/67/bd/6bf33ed31521c565931c037e9e81bac47c1acb000e850c6e24220e2a0c00/opentelemetry_semantic_conventions-0.66b2-py3-none-any.whl (206 kB)
Installing collected packages: typing-extensions, protobuf, freegraph, opentelemetry-proto, opentelemetry-api, grpcio, googleapis-common-protos, opentelemetry-semantic-conventions, opentelemetry-exporter-otlp-proto-common, opentelemetry-sdk, opentelemetry-exporter-otlp-common, opentelemetry-exporter-otlp-proto-grpc
Successfully installed freegraph-0.0.3 googleapis-common-protos-1.76.0 grpcio-1.85.4 opentelemetry-api-1.45.2 opentelemetry-exporter-otlp-common-0.66b2 opentelemetry-exporter-otlp-proto-common-1.45.2 opentelemetry-exporter-otlp-proto-grpc-1.45.2 opentelemetry-proto-1.45.2 opentelemetry-sdk-1.45.2 opentelemetry-semantic-conventions-0.66b2 protobuf-7.36.2 typing-extensions-4.16.0
[notice] A new release of pip is available: 24.0 -> 26.3
[notice] To update, run: /tmp/b24f1-otlp-pq_dpvfz/venv/bin/python -m pip install --upgrade pip
[PASS] US1 [otlp] 安装成功
$ /tmp/b24f1-otlp-pq_dpvfz/venv/bin/python -m pip freeze
freegraph @ file:///tmp/b24f1-dist-1rlb65_s/freegraph-0.0.3-py3-none-any.whl#sha256=136e7a2db937320329d9cbb31dfe15e6545cb87bf1ca56e7bcf7ac46964f4f96
googleapis-common-protos==1.76.0
grpcio==1.85.4
opentelemetry-api==1.45.2
opentelemetry-exporter-otlp-common==0.66b2
opentelemetry-exporter-otlp-proto-common==1.45.2
opentelemetry-exporter-otlp-proto-grpc==1.45.2
opentelemetry-proto==1.45.2
opentelemetry-sdk==1.45.2
opentelemetry-semantic-conventions==0.66b2
protobuf==7.36.2
typing_extensions==4.16.0
[PASS] US1 [otlp] 无禁用包
[PASS] US2 wheel 根级仅包代码 + dist-info
[PASS] US2 wheel 含 py.typed
[PASS] US2 sdist 含 pyproject.toml
[PASS] US2 sdist 不含 .gitignore
[PASS] US2 sdist 无仓库内容
$ /home/ctyun/workspace/github/freegraph/.venv/bin/python /home/ctyun/workspace/github/freegraph/harness/scripts/check_dist_purity.py /tmp/b24f1-negative-ztw0qaft
[纯度门禁] ❌ freegraph-0.0.3-py3-none-any.whl（wheel）
    · wheel 含有非包内容：harness/report.md
    · wheel 含有禁止目录内容：harness/report.md
[纯度门禁] 发行产物不干净，共 2 处问题；**拒绝发布**。
           仓库内容（harness/ .specify/ .opencode/）不得进入 PyPI 发行包。
[PASS] US3 混入仓库文件 ⇒ 纯度门禁失败
[PASS] US3 负向输出指名违规
[PASS] US3 真实产物未被污染
[PASS] US3 工作流顺序 build → purity → publish
[PASS] US4 Command = 部分等价
[PASS] US4 Command 含 Y-01
[PASS] US4 Command 含 X-06
[PASS] US4 CompiledGraph 含 Y-02
[PASS] US4 Send 含 Y-03
[PASS] US4 Store 澄清在证据与来源
[PASS] US5 无过时断言：内核尚未实现
[PASS] US5 无过时断言：没有任何图运行时能力
[PASS] US5 无过时断言：请勿用于生产
[PASS] US5 无过时断言：请勿当作可用替代品
[PASS] US5 独立实现声明
[PASS] US5 三条承诺
[PASS] US5 能力表 5 列
[PASS] US5 能力表 8 行
[PASS] US5 as-of 日期
[PASS] US5 COMPAT 绝对链接
[PASS] US5 README 无完整矩阵
[PASS] US5 OTLP 三后端
[PASS] US5 OTLP 无默认推荐
[PASS] US5 English 关键段存在

## 4. 结论

- `B24F1 acceptance: PASS`（68 checks，环境就绪）；基础安装 `pip freeze` 只有 freegraph；`[otlp]` 安装成功且无 `certifi` / `requests` / `opentelemetry-exporter-otlp` 元包。
- 纯度正向退出码 **0**；负向（混入 `harness/report.md`）退出码 **1** 且输出「拒绝发布」；真实产物哈希未变。
- `COMPAT.md`：18 项齐备、下游行齐备、`Command` = 部分等价（Y-01 / X-06 / X-2 / X-3 / P3/`99d43aa` 纠正来源）。
- **G8 / G19 / G29 取行源迁移 + `Command` 定向例外** 已由发起者 2026-11-24 选项 A 追认；正式追认文字即本节。
- **质量门禁 5 偏离**（真实模型轮 → B25F1）已由发起者 2026-11-24 追认，并由 **B25F1（M4）** 承接。
- **B15F1 / B16F1 人工验收证据**：见 `harness/verification/B15F1/manual-verification.md` 与 `harness/verification/B16F1/manual-verification.md`。
- **T048 立项书复核**：`harness/proposals/立项书.md` §6.2.1 第 6 条与 §12 D7 已确认——README 只保留「能力 → freegraph 处置」表 + `COMPAT.md` 指针；逐符号矩阵以 `COMPAT.md` 为唯一权威；不改变门禁判据、不新增门禁编号。
- **G28 断网等价**：本机 `unshare --net` 不被允许（环境未就绪）；G22 / G27 已通过，G28 由 CI Linux 作业覆盖（与 T036 的口径一致）。

### 4.1 发起者签署

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| G8 / G19 / G29 取行源迁移 + `Command` 定向例外（选项 A） | 同意 | 杨家成（发起者） | 2026-11-24 |
| 质量门禁 5 真实模型轮偏离 → B25F1（M4）承接 | 同意 | 杨家成（发起者） | 2026-11-24 |
| `Y-01` 既有 DIFF 的文档记录 → B25F1 承接 | 同意 | 杨家成（发起者） | 2026-11-24 |

## 5. 遗留问题

- **Y-01**（`Command.goto` 缺省 `()` vs `None`）：既有 DIFF；**具名承接 B25F1（M4）**；运行时对齐归 v2。
- **Y-02**（`get_state` 无快照 `None` vs 上游空 `StateSnapshot`）：B15F1 X-01；只登记，运行时对齐归 v2。
- **Y-03**（`Send` 不可变 vs 上游可变）：B11F1；只登记，运行时对齐归 v2。
- **质量门禁 5 偏离**：真实模型轮由 **B25F1（M4）** 承接；发起者 2026-11-24 追认。
- **B15F1 / B16F1 人工验收证据**：链接见 §4。
- G8 / G19 / G29 的取行源迁移若在后续 feature 变更，MUST 同步更新本记录。

---

## 6. 追加追认（2026-11-26 · 上游对齐批次 P4 · `COMPAT.md` 的 `Edge` 行订正 + 逐行复核第一批）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| `COMPAT.md` 的 `Edge` 行**差异说明重写**（删「多一个 `conditional` 位」——与事实不符）· `Graph` / `Node` / `Edge` 三行的上游行号订正（各差 3） | 同意 | 杨家成（发起者） | 2026-11-26 |

- **门禁**：G19 的**单调检查**不受影响（`Edge` / `Node` / `Graph` 三行的**等价程度一字未动**）⇒
  按既有机制把这三行加入 `MATRIX_ROWS_UPDATABLE_BY_P4` 白名单（**不新增门禁编号**）。
- **证据口径**：「## 证据与来源」新增三条 —— ① `langchain_core.runnables.graph` 三行的
  行号口径（核实环境 `langchain-core 1.8.4`）；② `Edge` 第四字段改名的归属与三处 spec
  回溯落点；③ **逐行复核进行中**的明示（其余行的待修项登记在仓库根 `COMPAT-check.md`）。
- **未修项（明示）**：`Checkpointer` / `Store` 两行的上游行号错误**尚未修** ⇒ 归下一批。
- **实测**：`harness/verification/B24F1/acceptance.py` **PASS（68 checks）** ·
  `tests/contracts/test_b24f1_compat.py` + `tests/contracts/test_architecture.py` +
  `tests/facade/test_facade_gates.py` 全绿 · `tests/` **2495 passed / 9 skipped**。

---

## 7. 追加追认（2026-11-26 · 上游对齐批次 P4 · `StateGraph` 行档位纠正）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| `COMPAT.md` 的 `StateGraph` 行档位由 **行为等价** 下调为 **部分等价**（纠正此前高估）、差异说明逐项点名「已交付 3 个一行糖 / `add_sequence` + `set_node_defaults` 仍为同名桩 / `add_node` 关键字是上游子集」 | 同意 | 杨家成（发起者） | 2026-11-26 |

- **门禁**：`StateGraph` 的降级走**既有定向白名单**（`MATRIX_ROWS_UPDATABLE_BY_B24F1`
  增 `StateGraph`，仅允许 `行为等价 → 部分等价`，与 `Command` 同款例外）⇒ **不新增门禁编号**、
  **不放宽其它行**；负向自检仍保证「`StateGraph` 从部分等价降为不支持必须失败」。
- **未修项（明示）**：`add_node` 的关键字集仍是上游子集（A3）——已在矩阵行点名为 **DIFF**，
  代码未补齐（需底层节点策略支撑）⇒ 归后续批次。
- **实测**：`tests/facade/test_facade_gates.py` · `tests/contracts/test_b24f1_compat.py` ·
  `tests/contracts/test_architecture.py` 全绿 · `tests/` **2497 passed / 9 skipped**。

---

## 8. 追加追认（2026-11-26 · 上游对齐批次 P4 · `Graph` metadata 渲染 + `defer` 状态）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| `COMPAT.md` 的 `Graph` 行补「`draw_mermaid()` 渲染 `Node.metadata`」；`StateGraph` 行补「`defer=True` 只接受不兑现 + `warnings.warn` + v2 候选」 | 同意 | 杨家成（发起者） | 2026-11-26 |

- **门禁**：两行**等价程度未变**（均「部分等价」）⇒ G19 单调检查不受影响；两行均**恰 4 列**。
- **实测**：`harness/verification/B24F1/acceptance.py` PASS · `tests/contracts/test_b24f1_compat.py` +
  `tests/contracts/test_architecture.py` + `tests/facade/test_facade_gates.py` 全绿。

---

## 9. 追加追认（2026-11-26 · 上游对齐批次 P4 · `SqliteSaver` 行订正）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| `COMPAT.md` 的 `SqliteSaver` 行：`json` 序列化差异改引 **B15F1 X-05**；「`context` 不持久化」改为「**= 上游同款**（原 X-07 已撤销）」 | 同意 | 杨家成（发起者） | 2026-11-26 |

- 下游承接行**不参与** G8/G19 的机读段判据 ⇒ 本行改动**不触发** G19 单调检查。
- 联动：`specs/b15f1-*` Phase 10（撤销 X-07 · 有效偏离 6→5）· `specs/b8f3-*` Phase 8（纠正 DR-2）。

---

## 10. 追加追认（2026-11-26 · 上游对齐批次 P4 · `Command` 行 `PARENT` 三段语义）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| `COMPAT.md` 的 `Command` 行补 `Command.graph` / `PARENT` 的**三段运行期语义**（根图都失败 / 子图=上游真能力·本版能力缺口 C26 v2 / `goto="__parent__"`=STRICTER） | 同意 | 杨家成（发起者） | 2026-11-26 |

- 等价程度**未变**（仍「部分等价」）⇒ 不触发 G19 降级。
- 联动：`specs/b9f1-command-primitive/` Phase 10（FR-005 / P-08 / X-2）· 立项书 §4.6 子图行。

---

## 11. 追加追认（2026-11-26 · 上游对齐批次 P4 · B/C 类逐行口径收口）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| **B 类**（上游行号）：`Checkpointer` 8 行号订正；`Store` 行号订正**只记入 `## 证据与来源`**（机读行按「逐字保持」冻结，不改） | 同意 | 杨家成（发起者） | 2026-11-26 |
| **C 类**（档位/措辞）：`RunConfig` / `Interrupt` / `PregelTask` 档位 **行为等价 → 部分等价**（纠正高估）；`Send` / `Command` / `StateSnapshot` / `Span` / `NodeFunc` / `CompiledGraph` / `Checkpointer` 逐项补正 | 同意 | 杨家成（发起者） | 2026-11-26 |
| 删除临时核查报告 `COMPAT-check.md`（已全部回写 `COMPAT.md`） | 同意 | 杨家成（发起者） | 2026-11-26 |

- **门禁**：`MATRIX_ROWS_UPDATABLE_BY_P4` 扩容至本批全部被改行；`MATRIX_ROWS_UPDATABLE_BY_B24F1` 增
  `RunConfig` / `Interrupt` / `PregelTask`（**仅允许 `行为等价 → 部分等价`**）⇒ **零新增门禁编号**、
  **不放宽其它行**；`Store` 机读行「逐字保持」断言仍绿（`test_store_machine_row_matches_baseline`）。
- **等价程度只降不升**；G19 负向自检（降为「不支持」必须失败）仍绿。
- **实测**：`tests/contracts/test_b24f1_compat.py` + `tests/contracts/test_architecture.py` +
  `tests/facade/test_facade_gates.py` + `tests/runtime/test_parse_contract.py` +
  `tests/differential/test_b24f1_matrix_parity.py` 全绿；`harness/verification/B24F1/acceptance.py` PASS。

---

## 12. 追加追认（2026-11-26 · 宏观功能域对照 + 行业定位报告）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| 新增 `harness/reports/图框架的行业定位.md`（行业调研 · 非契约判据）；`COMPAT.md` 增设 `## 功能域对照（宏观）`（6 域 41 项 · 七档） | 同意 | 杨家成（发起者） | 2026-11-26 |

- **门禁**：宏观节**不参与** G8 / G19（取行源仍是 `## API 兼容矩阵`）；机读段仍 **27 行 / 恰 4 列**；
  18 项 18 行、下游 10 行不变 ⇒ G8 / G19 / G29 恒绿。
- **实测**：全量 `tests/` **2507 passed / 9 skipped**；`harness/verification/B24F1/acceptance.py` PASS。

---

## 13. 追加追认（2026-11-26 · v2 取消 · v1 圆满清单）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| **取消 v2、扩建 v1**：runtime 对齐上游全部能力（不延后）；可视化只做「mermaid 导出 / 事件流导出 / IDE 接口与 SDK」；缺组件源码内置；`COMPAT.md` 新增 `## v1 圆满清单`（19 项改/补 + B27F1–B35F1 新 feature） | 同意 | 杨家成（发起者） | 2026-11-26 |

- **性质**：本追认只批准**范围与计划**；B27F1–B35F1 与 19 项改补**尚未实现**，属后续开工项。
- **门禁**：机读段 27 行 / 4 列、18 项 18 行、下游 10 行均未变 ⇒ G8 / G19 / G29 恒绿。
- **实测**：全量 `tests/` 全绿；`harness/verification/B24F1/acceptance.py` PASS。
