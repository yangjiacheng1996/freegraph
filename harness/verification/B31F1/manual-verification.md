# B31F1 · 人工验证记录（Store 实现 + Runtime.store · 含裁决 B 增量 SqliteStore）

> 五段式（宪法原则 V）：验证环境 → 验证步骤 → 实际输出 → 结论 → 遗留问题。
> 文档守卫断言（宪法 v1.13.0）见 `tests/persistence/test_b31f1_doc_guards.py`
> （**安排在本记录写就之后** —— 「写记录」类任务不构成判定覆盖）。

## 1. 验证环境

- **仓库**：`/home/ctyun/workspace/github/freegraph`（main · B31F1 实施轮）
- **Python**：`.venv`（3.11 · `requires-python >= 3.11` 纪律）
- **依赖**：`dependencies == []`（零第三方运行时依赖 · G3 门禁照旧）
- **对照侧（仅测试）**：`langgraph 1.2.11`（.venv wheel · `store/memory` + `store/base`
  可用；⚠️ **`.venv` wheel 不含 `store/sqlite` 子包** ⇒ SqliteStore 差分 D-13…D-19
  本环境 skip · CI 环境具备时自动真跑 · 缺席即 skip 纪律 B5F2）
- **验证日期**：2026-12-13
- **零出站**：本 feature 无网络面（store 层纯本地）；G27 口径 = 只观测不阻断 +
  「第一个非标准库帧」归因；全量套件的 socket 监测夹具覆盖（框架出站 = 0 断言照常）。

## 2. 验证步骤

### 2.1 机械层一键验收（A1…A8）

```bash
.venv/bin/python harness/verification/B31F1/acceptance.py
```

### 2.2 全量回归 + 差分

```bash
.venv/bin/python -m pytest tests/ -q
```

### 2.3 quickstart 冒烟

`specs/b31f1-store/quickstart.md` §1…§11 逐条（脚本化实跑 · 见 §3.3）。

### 2.4 fake 轮（脚本化确定性场景）

store 层**无模型面** ⇒ fake 轮 = 确定性脚本场景：acceptance A1…A8 全闸口 +
差分 D-01…D-12(+b)（双侧同一确定性 fake embedding · 时间字段比形状不比值 ·
分数 = 排序等价 + 容差）。

### 2.5 真实轮说明

本 feature 无大模型参与 ⇒ 「真实轮」的对位 = **上游双跑差分**（真实上游
`langgraph 1.2.11` 同场景对跑 · D-01…D-12(+b)）+ **SqliteStore 真实 db 文件**
（临时目录实文件 · 非 `:memory:` · §9/§10/§11 冒烟）。

### 2.6 门禁（SC-005/013）

零依赖守卫（AST · T049）+ 冻结面守卫（T002）+ 兼容矩阵 baseline
（`test_b24f1_compat.py`）+ 架构门禁（`test_architecture.py`）+ 跨 feature
验收脚本（B8F1/B8F2/B14F1/B15F1/B16F1/B18F1/B24F1 acceptance 全 PASS）。

## 3. 实际输出

### 3.1 机械层一键验收（2026-12-13 实跑）

```text
==============================================================================
B31F1 人工验收（Store 实现 + Runtime.store · 含裁决 B 增量 SqliteStore）
==============================================================================
[PASS] A1   L1 契约 + 六方法（FR-001/003 · SC-006）
[PASS] A2   US1 端到端（FR-006 · SC-002）
[PASS] A3   get_store 三态（FR-005 · SC-003）
[PASS] A4   语义搜索（FR-009 · SC-007）
[PASS] A5   裁定 14 翻转（FR-007 · SC-004）
[PASS] A6   差分 InMemory（FR-011 · SC-001）        13 passed, 7 skipped
[PASS] A7   SqliteStore（FR-013…016 · SC-010/011/012）
[PASS] A8   门禁（FR-010/017 · SC-005/013）
------------------------------------------------------------------------------
总闸口 8 · 失败 0 · 跳过 0 ⇒ **PASS**
==============================================================================
```

（A6 的 7 skipped = SqliteStore 子组 D-13…D-19 · 上游缺席纪律；A1…A8 全 PASS。）

### 3.2 全量回归（2026-12-13 实跑 · 终验轮）

```text
3690 passed, 16 skipped, 16 warnings in 197.47s (0:03:17)
```

（对照 Green Baseline **3577 passed / 9 skipped**（plan 轮 Q-19）——
**passed 净增 +113** = 本 feature 新增测试（契约 22 + e2e 5 + 上下文 9 + 方法 18 +
语义 7 + Sqlite 20 + 零依赖守卫 9 + 冻结面守卫 7 + 文档守卫 3 + 差分 13 = 113 ·
可复算）；**skipped +7** = SqliteStore 差分 D-13…D-19 缺席纪律（.venv wheel 不含
`store/sqlite`）；**failed 0 · 零回退**。）

### 3.3 quickstart §1…§11 冒烟（实跑）

```text
§1 ✓  §2 ✓  §3 ✓  §4 ✓  §5 ✓  §6 ✓  §7 ✓  §9 ✓  §10 ✓  §11 ✓
ALL QUICKSTART SMOKE ✓
```

（§8 = 验证命令节 · 非代码段。）

### 3.4 跨 feature 验收脚本（实跑）

```text
B8F1 acceptance: PASS
B8F2 acceptance: PASS
B14F1 acceptance: PASS
B15F1 acceptance: PASS（V1 persistence pin 加性更新 · 拆分而不删）
B16F1 acceptance: PASS
B18F1 acceptance: PASS（22 项检查）
B24F1 acceptance: PASS（68 checks · A2 机读段 56 行基线更新）
```

### 3.5 追认段（B31F1 · 合并一段一次签署 · v1.18.1 计数口径 · B2F2 §7.5 先例）

**追认事项（逐条列明 · 一次签署）**：

1. **X-02 · B7F2 裁定 14 翻转**：「传入 `store=` ⇒ 恰好 1 条 warning」翻转为
   「**0 条 warning + store 真实生效**」—— v2 已取消（COMPAT v1 圆满清单设计
   决定 1）且 Store 实现已落地（B31F1）⇒ warning 语义过期（「v1 永久无实现」
   前提失效）。替换判据**更强**（宪法 v1.14.0：0 条 + 生效 > 1 条 warning）。
   同批同步：冻结断言 4 处（`test_compiled_graph.py` ×3 翻转 + `test_compile_validation.py`
   nv5b 翻转 + `parity_probe.py` D-78 判词 DIFF→SAME）+ B7F2 spec/tasks/research
   注记（拆分而不删）+ 其余五注入项「只记录不警告」口径**不变**。
2. **X-03 · facade 10 → 11**：`get_store()` 进门面（Q4 代决 · `get_stream_writer`
   先例 · 上游 `langgraph.config` 同名公开 API · 钩子面 = 「数据可导出、可被调用」）。
   同批：`== 10` 断言 ×3 + `api_snapshot` 再生 + `facade-api.md` §0 清单 +
   COMPAT 矩阵 `get_store` 行。
3. **COMPAT Store 机读行 baseline 授权差异 +B31F1**：机读行追加「B31F1 实现落地」
   事实段 —— `test_store_machine_row_matches_baseline` 同批更新（逐字 baseline
   机制保留 · v1.14.0 替换不弱；机制订正：HEAD 已含 B11F1 措辞 ⇒ 还原逻辑
   双世界稳健化 · 拆分而不删）。

以上三处 = **一个 feature 的一次签署**（v1.18.1：追认动作计数 · 非偏离处数；
处数 > 1 逐条列明一次签署 —— 不拆多次签署、不遗漏）。

追认人（发起者）：**已签署 ✅** —— 发起者会话内明确授权（2026-12-13 收尾轮消息：
「人工验收通过，请你做收尾工作，该勾选的文件就勾掉，该签的就签」）；本节三事项
**逐条列明一次签署**（v1.18.1 计数口径 · B2F2 §7.5 先例 · 不拆多次签署）。
日期：2026-12-13
（本记录由实现智能体据发起者授权录入 —— 授权在案，非未经授权代签。）

## 4. 结论

- **SC-001…SC-013 逐条可判定通过**（映射见 §2 / acceptance A1…A8 / tasks 追溯表）。
- 交付面：`InMemoryStore`（六方法 + Item/ops 族 + 怪癖照抄）+ `SqliteStore`
  （裁决 B 增量 · 零依赖适配 · TTL 真实面 + sweeper + 纯 Python 向量面）+
  `get_store()`（三态）+ `Runtime.store` 注入 + `compile(store=)` 生效
  （裁定 14 翻转）+ `batch` ops 细化（FR-203）+ 契约层 38→49 + 门面 10→11。
- 差分：D-01…D-12(+b) 全 SAME / D-12b STRICTER（X-04）；D-13…D-19 本环境
  上游缺席 skip（CI 自动真跑）。
- 门禁：零依赖 / 商标 / 冻结面 / 兼容矩阵 / 跨 feature 验收 全绿。
- **结论：B31F1 验证通过**（待 §3.5 追认段签署后正式销账）。

## 5. 遗留问题

1. **SqliteStore 差分 D-13…D-19 未在本环境真跑**（.venv langgraph wheel 不含
   `store/sqlite`）—— freegraph 侧 20 项单测承载；CI 环境具备上游时自动真跑；
   触发条件已登记（非缺陷 · 缺席即 skip 纪律）。
2. **`text_fields` 键怪癖**（上游文档键 `fields` 被静默忽略 · `sqlite/base.py:1493`）
   —— 照抄不修正（原则 XI）；若上游修复 ⇒ 重核（锚点纪律）。
3. **`l2` 分支 `ORDER BY score DESC` 作用于原始距离**（距离大者靠前 · 上游语义
   照抄）—— 若上游认定其为 bug 并修复 ⇒ 重核。
4. **过期项 swept 前仍可读**（B1 裁决照抄）+ `CURRENT_TIMESTAMP` 秒级精度怪癖
   —— 照抄不修正；测试以循环容差承载。
5. **复杂值 filter 文本比较**（X-05：紧凑 JSON 对位上游 orjson 紧凑输出 ·
   参数类型 BLOB→TEXT 差异）—— 边界已登记；差分覆盖限标量（D-04 同款）。
6. **`async` 面**（`AsyncSqliteStore` / `aget` / `abatch`）—— 归 B30F1（P-18/P-30
   · 承接注记已落 COMPAT B30F1 行 · 义务 #13）。
7. **子图 × store 共享** —— 归 B27F1（边界外 · 不承诺）。
