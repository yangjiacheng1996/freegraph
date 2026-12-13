# Implementation Plan: B31F1 · Store 实现 + Runtime.store（InMemoryStore · get_store() · compile(store=) 生效 · batch ops 细化）

**Branch**: `b31f1-store` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/b31f1-store/spec.md`
（含 Q1–Q4 裁决 + 宪法 v1.18.2 前置解除 + 本 plan 轮探针台账 Q-1…Q-20 + **增量探针
Q-21…Q-30（analyze 补（L5））** · research.md）

## Summary

交付上游 `BaseStore` 的零依赖内存实现 + 三条接线，使 `compile(store=...)` 从
「接受 + warning」翻转为**真实生效**（COMPAT 串行步 20 · U3）：`InMemoryStore`
（`persistence/store.py` 新公开模块 · 六方法 + `Item`/ops 类型族逐字照抄上游
1.2.11 · TTL 不支持怪癖照抄）+ `get_store()`（L2 `_store_context.py` contextvar
三态 · 与 `get_stream_writer` 同机制 · facade 10→11）+ `Runtime.store` 真实注入
（`_wrap_node_action` 调用期读 · `bind_store` 于 L3 运行入口两处）+ B7F2 裁定 14
翻转（warning 移除 · 4 处冻结断言同批 · 替换为更强判据「0 条 + 生效」）+ C20
`batch` ops 细化（`Any` ⇒ 上游同款 `Op`/`Result` · 仅注解 · FR-203 预授权）。

**技术路线（本 plan 的核心裁决 · research R-1…R-12）**：语义母版 = 上游
`store/memory/__init__.py` InMemoryStore 全体 + `base` 守卫/helper 族 + `embed.py`
纯标准库段（**订正 ①**：`_dedupe_ops` 不在 InMemoryStore 路径 —— 属
`AsyncBatchedBaseStore`/B30F1 · D-06 以 `_prepare_ops` 语义为准；**订正 ②**：
查询 embedding 同步直调零后台线程）；L1 载体 = 新公开模块 `contracts/store.py`
10 符号 + `InvalidNamespaceError(ValueError)`（继承族逐字上游）⇒ contracts
38→49 门禁全链条同批（B29F1 R-8 先例）；embedding = 鸭子 callable（X-01 ·
上游实测接受 plain callable · D-12 真双跑）；`query` 无 index ⇒ 显式失败
（**X-04 STRICTER 增补** · 自研区 ②）；numpy 零引入（纯 Python 余弦 = 兼容面）。

## Technical Context

**Language/Version**: Python 3.11（`.venv` · typing 构件上限 3.11 纪律）

**Primary Dependencies**: 零依赖（`dependencies == []` · SC-005 · G3 门禁照旧）；
对照侧 = `langgraph` 1.2.11 + `langchain-core` 1.9.1（**仅 `tests/differential/`** ·
缺席即 skip）；新用到标准库：`datetime` / `collections`（NamedTuple · defaultdict）/
`typing`（TypedDict · Literal）/ `functools` / `contextvars` / `contextlib`
· **增量追加（SqliteStore · analyze 补（M5））**：`sqlite3` / `json` / `struct` /
`threading` / `concurrent.futures` / `re`

**Storage**: 无新增持久化（`InMemoryStore` = 纯进程内 dict · 与 checkpoint 正交）·
⚠️ **增量修订（analyze 补（M5））**：`SqliteStore` = **SQLite 文件持久化**（上游同步面
无依赖适配 · db 文件由调用方提供 / `from_conn_string`）

**Testing**: pytest（`tests/` 全量回归 + `tests/differential/test_b31f1_store_parity.py`
差分 D-01…D-12(+b) + `tests/persistence/`（或既有目录归属 tasks 轮定）单元）；
验收 = `harness/verification/B31F1/`（五段式 + fake 轮转录 + 追认文字 ×2）

**Target Platform**: Linux（CI 全量档 · G28 断网档）+ 本地开发机

**Project Type**: 图运行内核库（L1 契约 + L2 持久化/执行内核 + L3 构建器）

**Performance Goals**: 无新增性能面（store 操作 = dict 查找；向量检索 = 纯 Python
余弦 · 与上游同路径（无 numpy 档））

**Constraints**: 零出站 / 零 env / 零后台线程 / 零依赖变化（FR-010）；冻结面
F-1…F-10（data-model §3）—— 触碰项全部登记（F-3/F-4/F-5/F-8 = 追认包 ①②）；
TDD 先红后绿；负向守卫先行；差分纪律照旧（上游缺席 ⇒ skip）

**Scale/Scope**: 建议 ~2000 行（实现 ~700 / 测试 ~900 / 文档与示例 ~400 · 含 Q3
语义搜索 +~400 已计入）· 4–6 人日（建议值 · tasks 轮核实）；MUST NOT 削减判据换行数

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原则 | 判定 | 依据 |
|---|---|---|
| I 零 LangSmith / 零出站 | ✅ | 零新依赖 / 无网络 / 无 env；embedding = 用户显式传入的 callable（框架零出站）；G28 照旧 |
| II 内核纯净 | ✅ | 仅标准库 + 包内；`langchain_core.embeddings` **不 import**（X-01 鸭子边界 · 上游 embed.py:17 是对位反例） |
| III 验收契约 | ✅ | `harness/demo/target.py` 零涉及；`compile()` / `invoke` 签名零改动（warning 移除 = 非签名面） |
| IV 可诊断性 | ✅ | store 读写可经节点 / `get_store()` 观察；不引入后台任务（零线程） |
| V 人工验收 | ✅ | `harness/verification/B31F1/` 五段式 + fake 轮转录（FR-012 · 义务表 #9） |
| VI 规格驱动 | ✅ | spec（Q1–Q4 全裁决 + 宪法前置已解除 v1.18.2）→ plan → tasks；SC-001…SC-009 ↔ WP 映射见 Verification Plan |
| VII 职责边界 | ✅ | **宪法 v1.18.2 已订正**（「v1 MUST NOT 提供 Store」旧定位划除 · Store 归 B31F1 · 本 feature 即其兑现）；C20 冻结面仅 FR-203 预授权的 ops 细化；L2 只 import L1（层纪律照旧） |
| VIII 证据纪律 | ✅ | 全部行为断言带「版本 + 路径:行号」（spec P-01…P-19 + research Q-1…Q-20）；P-20/P-23 两个待钉死项已登记不静默（research 遗留项） |
| IX 许可证红线 | ✅ | 零新依赖 ⇒ 白名单面零变化 |
| X 文档合规 | ✅ | `THIRD_PARTY_NOTICES` 不变；新文件带 G30 署名头；COMPAT G8/G19 行同批（义务表 #5） |
| XI 上游优先 | ✅ | **SAME 主调**（P-01…P-23 · 偏离仅 X-01…X-04 全部登记）；行为断言以双跑差分为准（单侧读码 = 设计输入 · Q-10/Q-20 教训已固化）；怪癖（TTL / 不校验 value / 静默 delete）照抄不修正 |
| XII 最优设计 | ✅ | 单载体（`_STORE` contextvar 与 `get_stream_writer` 同机制 · 不另立路径）；语义母版穷举（上游 InMemoryStore 全体方法 + 纯 stdlib helper · 不自创第二套）；L3 入口绑定 vs L2 参数链 = 既有先例（bind_run_ids）穷举后选择；无聚合对象（平铺 dataclass/NamedTuple = 上游同款） |

### 登记项（**plan 阶段必须如实登记**）

1. **X-01…X-04**（spec 偏离登记 + plan 增量）：X-01 鸭子 embedding（自研区 ①）·
   X-02 B7F2 裁定 14 翻转（追认包 ①）· X-03 facade 10→11（追认包 ②）·
   **X-04（plan 新增 · STRICTER）**：`query` 无 index 显式失败（自研区 ② ·
   tasks 轮增补 spec 偏离登记表 + 对照表 P-20 行 · 拆分而不删）。
2. **B7F2 裁定 14 翻转**（本 feature 最大跨 feature 动作）：4 处冻结断言 +
   B7F2 spec/tasks/research 注记 + 追认包 ① —— 冻结断言全量预登记 24 项
   （upstream-parity §4 · tasks 轮 v1.11.0「沙箱改动 → 跑全量 → 变红即入清单」
   实测收口）。
3. **spec 措辞订正 ×2**（research 订正 ①③ / 遗留项）：FR-003/D-06「`_dedupe_ops`
   同款」⇒ 实为 `_prepare_ops` 语义（Q-13）；Edge Case「覆盖保 created_at」
   待 D-02 双跑钉死（Q-10 疑点：上游疑似覆盖也刷新 `created_at`）。均拆分而不删。
4. **宪法原则 VII 前置已解除**：v1.18.2 事实订正在案（2026-12-13 ·
   `.specify/memory/constitution.md`）· 本 plan 满足「修订完成前 MUST NOT 进入
   plan」的门。
5. **追认预算**：每 feature ≤ 1 次签署（v1.18.1 计数口径）⇒ X-02 + X-03 +
   COMPAT baseline 授权差异 **合并为同一段追认文字一次签署**（B2F2 §7.5 先例）。

### 质量门禁 5 合规执行

人工验证记录落 `harness/verification/B31F1/manual-verification.md`（五段式 +
fake 轮转录 + 真实轮说明）；零出站证据按 G27 口径；acceptance.py 一键验收。

### 设计后复核（Phase 1 后）

见文末「Post-Design Constitution Re-Check」—— 全部通过（无新增违规）。

## Project Structure

### Documentation (this feature)

```text
specs/b31f1-store/
├── plan.md              # 本文件
├── research.md          # Phase 0（R-1…R-12 · 探针台账 Q-1…Q-20）
├── data-model.md        # Phase 1（实体 · 校验矩阵 · 冻结面 F-1…F-10）
├── quickstart.md        # Phase 1（验证指南 §1…§8）
├── contracts/
│   ├── store-contract.md    # C-1…C-7（签名逐字 · 三态 · batch 语义 · 失败信号清单）
│   └── upstream-parity.md   # P-20…P-23 增量 + X-04 + D 承载映射 + 冻结断言 24 项
└── tasks.md             # Phase 2（/speckit.tasks 产出 · 非本命令）
```

### Source Code (repository root)

```text
src/freegraph/
├── contracts/
│   ├── store.py                    # L1 新公开模块：Item / SearchItem / GetOp /
│   │                               #   SearchOp / PutOp / ListNamespacesOp /
│   │                               #   MatchCondition / Op / Result / IndexConfig
│   │                               #   + 私有 _NotProvided/_NOT_PROVIDED（10 符号进 __all__）
│   ├── errors.py                   # L1：+InvalidNamespaceError(ValueError)（继承族逐字上游）
│   ├── protocols.py                # L1：C20 Store.batch 注解细化（仅 ops/返回注解）+
│   │                               #   docstring「（v2）」回溯注记（:243 区域）
│   ├── runtime.py                  # L1：:158 store docstring「恒 None（B17 已砍）」回溯
│   └── __init__.py                 # __all__ 38→49 + 「B31F1 增量」bucket + 计数订正
├── persistence/
│   ├── store.py                    # L2 新公开模块：InMemoryStore（上游母版照抄 ·
│   │                               #   R-3 清单）+ 鸭子 embedding 归一 + 纯 Python 余弦
│   └── __init__.py                 # __all__ += InMemoryStore（Q1 导入面）
├── runtime/
│   ├── _store_context.py           # L2 新私有模块：_STORE ContextVar（_UNSET 哨兵）+
│   │                               #   bind_store() + get_store()（公开三态）+
│   │                               #   _get_store_or_none()（内部读）· __all__ 空
│   └── （其余零改动 · __all__ 32 不变）
├── _stategraph.py                  # L3：warning 块删除（:2075-2080 · 翻转注记）·
│                                   #   invoke/_stream_main_loop 入口 bind_store(self.store) ·
│                                   #   _wrap_node_action store 调用期读（:777）
└── graph.py                        # facade：__all__ 10→11（+get_store · 从
                                    #   runtime._store_context import）+ docstring

tests/
├── differential/
│   ├── test_b31f1_store_parity.py  # D-01…D-12(+b)（B29F1 骨架 · 缺席即 skip）
│   └── parity_probe.py             # D-78 判词注记 + store_warning_count 期望同步
├── persistence/                    # （或既有归属 · tasks 轮定）
│   ├── test_b31f1_store.py         # 六方法 / Item 形状 / batch / 校验矩阵 / TTL 怪癖
│   ├── test_b31f1_store_search.py  # search 顺序 / filter 操作符 / 语义检索（fake embed）
│   └── test_b31f1_freeze_guards.py # 冻结面负向守卫（恒绿 · G2 纪律 · B28F1 先例）
├── runtime/
│   └── test_b31f1_store_context.py # get_store 三态 / bind_store 生命周期 / 跨线程可见
├── facade/
│   ├── test_compiled_graph.py      # :205 翻转（0 条 + 生效）· :212/:217 守卫不变
│   └── （facade == 10→11 × 3 处 + api_snapshot 同批）
└── contracts/
    ├── test_b31f1_contracts.py     # L1 新符号红测试（G2：仅 import freegraph.contracts）
    └── test_b24f1_compat.py        # Store 机读行 baseline 授权差异 +B31F1

harness/verification/B31F1/
├── acceptance.py                   # 一键验收（GATES 结构照 B28F1/B29F1）
└── manual-verification.md          # 五段式 + fake 轮转录 + 追认文字（X-02+X-03+baseline 合并一次签署）

文档注记（增量 · 拆分而不删 · 义务表 10 项 → research R-12 落点表）:
COMPAT.md（:63/:105/:142/:151/:178/:260/:272/:291 + 机读段）·
specs/b7f2-compile/（spec/tasks/research 注记）·
specs/b2f1-contracts-protocols/contracts/public-api.md（:36/:152/:165/:301/:333/:360/:416）·
specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt（再生）·
harness/proposals/立项书.md §5.2 · harness/reports/图框架的行业定位.md :201 ·
specs/b31f1-store/spec.md（FR-003/D-06 措辞订正 + X-04/P-20 增补行 + Edge Case
created_at 疑点注记 —— 以 D-02 双跑为准）
```

**Structure Decision**: 全部改动落在既有分层（L1 契约 10+1 符号 / L2 两个新模块
（`persistence/store.py` 公开 + `runtime/_store_context.py` 私有）/ L3 三处接线）；
`runtime.__all__` 32 **零变化**（`get_stream_writer` 先例：L2 私有模块 + facade 直接
import）；facade 10→11 = Q4 代决 + 追认；差分单文件（B29F1 骨架）；冻结面守卫落
`test_b31f1_freeze_guards.py`（**恒绿** · B28F1 T003 先例）。

## Design Decisions（摘要 · 详版见 [research.md](./research.md)）

| # | 决策 | 结论 |
|---|---|---|
| R-1 | 实现落点 | `persistence/store.py` 新公开模块 · `persistence.__all__` += `InMemoryStore` · 不进 facade（Q1 = A） |
| R-2 | L1 载体 | `contracts/store.py` 10 符号 + `errors.py` +`InvalidNamespaceError(ValueError)` · 38→49 门禁链同批 · 哨兵私有 |
| R-3 | 语义母版 | 上游 InMemoryStore 全体 + base 守卫/helper + embed.py 纯 stdlib 段照抄 · **订正 ①** `_dedupe_ops` 不在路径（Q-13）· **订正 ②** 查询 embedding 同步直调 · numpy 零引入 · TTL/不校验/静默 delete 怪癖照抄 |
| R-4 | `get_store()` | `runtime/_store_context.py`（`_UNSET` 哨兵三态）· `bind_store` 于 L3 运行入口 ×2 · `get_stream_writer` 同机制 · 文案上游逐字 |
| R-5 | `Runtime.store` | `_wrap_node_action` 调用期读（`stream_writer`/`execution_info` 同构三访问器）· frozen 形状零改动 |
| R-6 | 裁定 14 翻转 | warning 块删除（翻转注记）· 4 处断言同批 · 替换 = 「0 条 + 生效」更强判据 · `store_identity_kept` 不动 |
| R-7 | C20 细化 | 仅 `batch` 注解（`Iterable[Op]` / `list[Result]`）· `*args/**kwargs` 保留 · 双向兼容判据 |
| R-8 | facade | 10→11（+`get_store`）· 3 处断言 + 快照再生 · 追认包 ② |
| R-9 | 鸭子 embedding | `index={"embed": fn,...}`（上游实测接受 callable · Q-11）· query = `fn([text])[0]` · **X-04 STRICTER**：query 无 index 显式失败 |
| R-10 | 差分注入 | 双侧同一确定性 fake · 分数 = 排序等价 + 容差 · 时间字段比形状不比值 · 缺席即 skip |
| R-11 | 边缘归属 | spec 9 项 Edge Cases → 单测 + 差分承载表（research R-11） |
| R-12 | 销账清单 | 义务表 10 项 → WP-1…WP-7 落点表（research R-12） |

## Work Packages（供 `/speckit.tasks` 展开）

### WP-0 · 负向守卫 + 红测试先行（TDD · F-1…F-10）

* 冻结面负向断言（**恒绿**守卫 · `test_b31f1_freeze_guards.py`）：`runtime.__all__`
  == 32 / C20 六方法名 + 参数名（签名快照）/ `Runtime` 字段形状（frozen · 5 访问器）/
  `compile()` 签名含 `store=` / 五注入项零 warning（:217 守卫迁移）/
  `store_identity_kept` 机制（parity_probe :4592 不动）/ 既有 38 契约符号零删除；
* 红测试：`InMemoryStore` 存在 + 六方法签名（SC-006 快照）/ `Item` 形状 /
  batch `_prepare_ops` 语义 / TTL 守卫文案 / 校验矩阵 / `get_store` 三态 /
  传 store 零 warning + 生效 / 语义检索 / `query` 无 index 失败（X-04）。

### WP-1 · L1 契约层（+11 符号 · 门禁全链条 · R-2）

* `contracts/store.py`：`Item` / `SearchItem` / ops 四元 / `MatchCondition` /
  `Op` / `Result` / `IndexConfig`（逐字对位 Q-1/Q-2/Q-3 · `dict()`/`__repr__` 照抄）+
  私有 `_NotProvided`；
* `contracts/errors.py`：`InvalidNamespaceError(ValueError)`（**不进 FreegraphError 族**）；
* `contracts/protocols.py`：`batch` 注解细化 + docstring 回溯（R-7）；
* `contracts/runtime.py`：:158 docstring 回溯（义务表 #3）；
* `contracts/__init__.py`：`__all__` 38→49 + bucket + 计数订正；
* 门禁链同批：manifest public-api.md + `test_architecture.py` parser bucket +
  pinned-38 ×10 处（Q-18）+ `test_command_purity.py:293`。

### WP-2 · L2 store 引擎（核心 WP · R-3/R-4/R-9）

* `persistence/store.py`：`InMemoryStore`（`__slots__` 四元 / 六方法 / `batch` 主链 /
  `_filter_items` / `_batch_search` / `_prepare_ops` / `_apply_put_ops` /
  `_extract_texts` / `_insertinmem_store` / `_handle_list_namespaces` +
  `_cosine_similarity`（纯 Python）/ `_does_match` / `_compare_values` /
  `_apply_operator` / `_validate_namespace` / TTL 守卫 / `get_text_at_path` /
  `tokenize_path`）· 鸭子 embedding 归一（`EmbeddingsFunc` 同型 · 无 langchain）；
* `runtime/_store_context.py`：`_STORE`（`_UNSET` 哨兵）+ `bind_store` +
  `get_store`（三态 · 文案逐字）+ `_get_store_or_none`；
* `persistence/__init__.py`：`__all__` += `InMemoryStore`。

### WP-3 · L3 接线（R-5/R-6/R-8）

* `_stategraph.py`：warning 块删除（:2075-2080 · 翻转注记拆分而不删）；
  `invoke`（:964 with 块）+ `_stream_main_loop` 入口 `bind_store(self.store)`；
  `_wrap_node_action` :777 `store=None` ⇒ `store=_get_store_or_none()`；
* `graph.py`：`__all__` 10→11 + `get_store` import + docstring。

### WP-4 · 冻结断言同批同步（upstream-parity §4 · 24 项预登记）

* B7F2 测试翻转（:205 → 「0 条 + 生效」更强判据）+ parity_probe D-78 判词/期望；
* `test_b24f1_compat.py` Store 机读行 baseline 授权差异 +B31F1（v1.14.0 不弱替换）；
* contracts pinned ×10 + facade `== 10` ×3 + 快照再生 + B7F2 spec/tasks/research 注记；
* tasks 轮 **v1.11.0 实测化**：沙箱按落地形态改动 → 跑全量 → 变红即入清单（防漏）。

### WP-5 · 差分场景组（D-01…D-12(+b) · R-10）

* `tests/differential/test_b31f1_store_parity.py`（B29F1 骨架 · fg/up 成对）；
* 判词登记 docstring（SAME / STRICTER（X-04 行）/ DIFF）；P-20/P-23 双跑钉死
  ⇒ 回填 spec 注记（research 遗留项 1/3）。

### WP-6 · 文档与销账注记（义务表 10 项 · R-12）

* COMPAT 8 处 + 机读段；B2F1 public-api.md 7 处；立项书 §5.2 补行；行业报告
  :201 重读注记；spec 自身注记（FR-003/D-06 措辞 + X-04/P-20 增补 + Edge Case
  疑点）—— 全部拆分而不删。

### WP-7 · 验收（FR-012）

* `harness/verification/B31F1/acceptance.py`（GATES 结构照 B28F1/B29F1）+
  `manual-verification.md` 五段式 + fake 轮转录 + **追认文字（X-02 + X-03 +
  baseline 授权差异合并一段一次签署** · v1.18.1 计数口径 · B2F2 §7.5 先例）；
* 文档守卫断言（宪法 v1.13.0：安排在记录写就之后 · 断言记录存在 + 实测输出非空）；
* 全量回归零回退确认（对照 Green Baseline）。

### 实施顺序（关键路径）

```
WP-0（红 + 恒绿守卫）→ WP-1（L1 载体 · 红测试的符号前提）→ WP-2（L2 引擎 · 核心）
→ WP-3（L3 接线 · 依赖 WP-1 类型 + WP-2 载体）→ WP-4（冻结断言同批 · 与 WP-3 联动）
→ WP-5（差分转绿 · 钉死 P-20/P-23）→ WP-6（注记）→ WP-7（验收）
（WP-4 的契约链部分可并入 WP-1；任务级顺序以 tasks.md 为准）
```

## Green Baseline & Red List

* **Green Baseline**（实现前全量回归 · 宪法 v1.11.0 预登记 · **2026-12-13 plan 轮实测**）：
  **3577 passed, 9 skipped**（190.09s · `.venv/bin/python -m pytest tests/ -q` ·
  9 skip 均 Windows 档 · Q-19）⇒ 实现后全量回归 MUST ≥ 该基线且零回退。
* **Red List**（WP-0 预期先红清单 · 实现后必须全绿）：
  ① `InMemoryStore` 存在 + 六方法签名（SC-006）② `Item`/`SearchItem` 形状 ③
  batch `_prepare_ops` 语义（折叠/逐位/未知 op）④ TTL 守卫（文案逐字 + `ttl=None`
  不抛）⑤ 校验矩阵（仅 put · 5 规则文案）⑥ `get_store` 三态 ⑦ `bind_store`
  生命周期 ⑧ 传 store ⇒ 0 warning + `runtime.store` 生效（端到端）⑨ 不传 store
  ⇒ `runtime.store is None` ⑩ 语义检索（fake embed 排序）⑪ `query` 无 index 显式
  失败（X-04）⑫ facade 11 导出。**增量（analyze 补（L5））**：⑬…⑲ = SqliteStore 组（构造/迁移/TTL 双语义/sweeper/向量面/json 边界/持久性/`__all__`/守卫 —— 权威表 = tasks.md「基线 / 预登记红点」19 行）。⚠️ 冻结面负向（F-1…F-10 恒绿守卫）与五注入项
  零 warning 守卫为**恒绿**（断言「现状不变」）⇒ **不在**先红清单。

## Risks & Mitigations

| # | 风险 | 缓解 |
|---|---|---|
| KR-1 | 冻结断言扫描漏（预登记 24 项非穷尽 · 漏 1 处 ⇒ 永久红 CI） | tasks 轮 v1.11.0 实测化收口（沙箱改动 → 全量跑 → 变红即入清单）· Green Baseline 计数对照 · WP-0 守卫先行 |
| KR-2 | 行为面照抄错（顺序 / 折叠 / max-pooling / 补位 / sorted 细节读码走样） | 全部以 D 差分双跑为判词来源（单侧读码 = 设计输入）· Q-10 疑点已显式登记不臆断 |
| KR-3 | X-04 STRICTER 与上游「静默成功」分叉（成功路径行为差异） | 自研区 ② 登记（上游静默忽略类缺陷）· D-12b 判词 STRICTER 行显式承载 · 发起者可复议（复议 = 改照抄 + spec 注记） |
| KR-4 | contracts 38→49 触 14+ 处门禁（漏改 ⇒ CI 红） | R-2 全链条清单（B29F1 14 处先例）· Q-18 已定位 10 处 pinned · WP-0 守卫 + WP-1 同批核对 |
| KR-5 | 分数浮点差（未来 numpy 分支 vs 纯 Python） | 当前 .venv 双侧纯 Python（Q-15）· D-12 断言 = 排序等价 + 容差（R-10）· numpy 零引入是硬约束（FR-010） |
| KR-6 | stream 路径绑定遗漏（stream / stream_events / v3 投影多入口） | 绑定落 `_stream_main_loop` 共同内环（tasks 轮核实三入口共环 · research 遗留项 4）· E 用例 + D-10 变体探针 |
| KR-7 | 裁定 14 翻转断言弱化（宪法 v1.14.0 红线） | 替换 = 「0 条 + 端到端生效」更强判据 · 追认包 ① 明列 · 恒绿守卫（五注入项 0 条）不回退 |
| KR-8 | `created_at` 覆盖语义与 spec 措辞冲突（Q-10） | 以 D-02 双跑实测为准 · 不符 ⇒ spec 注记订正（拆分而不删）· 不臆断任一侧 |

## Verification Plan

1. `pytest tests/ -q` 全量零回退（对照 Green Baseline 3577 passed / 9 skipped）；
2. `pytest tests/differential/test_b31f1_store_parity.py -q` 差分 D-01…D-12(+b)
   全过（或上游缺席 skip · 判词登记）；
3. `harness/verification/B31F1/acceptance.py` 全过；
4. quickstart.md §1…§8 冒烟逐条通过；
5. 人工验证记录五段式 + fake 轮转录 + 追认文字落盘（门禁 5 · 文档守卫断言其后）；
6. SC ↔ WP 映射：SC-001→WP-5（D-01…D-12）· SC-002→WP-3/WP-5（D-10/D-11）·
   SC-003→WP-2/WP-5（D-09）· SC-004→WP-3/WP-4（翻转 + 守卫）· SC-005→WP-1/WP-7
   （门禁 + notices diff）· SC-006→WP-0/WP-1（签名快照）· SC-007→WP-2/WP-5
   （D-12）· SC-008→WP-7 · SC-009→WP-6（COMPAT 销账）。
   **增量映射（analyze 补（M6））**：SC-010→WP-5 扩展（D-13…D-19 · T047）·
   SC-011→WP-2b（T041/T043 双语义并存断言）· SC-012→WP-2b + WP-5 扩展（D-18）·
   SC-013→WP-2b 门禁 + WP-6 扩展（THIRD_PARTY_NOTICES + AST 守卫 · T048/T049）。

## Complexity Tracking

无宪法违规（Constitution Check 全 ✅）⇒ 本节省略。

## Post-Design Constitution Re-Check

Phase 1 设计完成后复核（2026-12-13）：

* 原则 XI：P-01…P-23 SAME 主调 · 偏离仅 X-01…X-04（全部登记 · 三态一致自检过 ·
  upstream-parity §2）· 行为断言以双跑为准（Q-10/Q-20 教训固化）✅；
* 原则 XII：单载体（`_STORE` contextvar · 与 `get_stream_writer` 同机制）·
  语义母版穷举（上游全体方法照抄 · 不自创）· 绑定层选择经既有先例穷举
  （bind_run_ids / bind_context / node_cache 参数链三案比较 · R-4）✅；
* 原则 VI：SC-001…SC-009 全部挂接可判定任务（WP-0…WP-7 · 映射见 Verification
  Plan）· 判据级覆盖（测试任务承载）✅；
* 原则 VII：**宪法 v1.18.2 前置已解除**（Store 归 B31F1 在案）· C20 冻结面仅
  FR-203 预授权细化 ✅；
* 冻结面：F-1…F-10 全部登记（触碰 4 项 = 追认包合并一次签署 · v1.18.1 计数
  口径）· 恒绿守卫先行 ✅。

**结论：无违规 · 无需 Complexity Tracking 豁免。**

## Downstream Handoff（本 feature → 下游）

* **B7F2**（步 21）：`store` 生效面已兑现（依赖边 COMPAT :151 销账）⇒ 步 21 余量
  = `cache` / `transformers` / `checkpointer=bool` 生效（`store` 不再欠账）；
* **B30F1**（步 29）：async store 方法（`aget` / `abatch` / …）—— 语义母版 =
  上游 `AsyncBatchedBaseStore`（`batch.py:58` · **`_dedupe_ops` 的真实归属** ·
  Q-13 注记已登记）+ `abatch`/`_aembed_search_queries` 对位；
* **B27F1**（步 22）：子图 × store 共享（边界外登记 · 立项时核对承接）；
* **B34F1**（步 28）：store 数据源（IDE SDK 可读 `Runtime.store` / `get_store()` ·
  交换格式 owner 已拍板归 B34F1 系）；
* **B25F1**（步 30）：最终验收覆盖 store（acceptance A 组复验）；
* **COMPAT 维护**：`SqliteStore` 余量（owner = 后续增量 · 不留 v2 措辞 · Q2 代决）；
  术语表 feature 计数订正（宪法 Sync Impact Report 遗留项 · 独立轮）。

## 完成判据

- [X] WP-0 红测试全部转绿 + 冻结面守卫恒绿（F-1…F-10）—— ✅ 2026-12-13（acceptance A1…A8 全 PASS）
- [X] 全量回归零回退（对照 Green Baseline 3577 passed / 9 skipped）—— ✅ 2026-12-13 终验（数字见 `harness/verification/B31F1/manual-verification.md` §3.2）
- [X] D-01…D-12(+b) 差分全过 —— ✅ 2026-12-13（13 passed · P-20 = D-12b STRICTER 钉死 / P-23 = D-02 created_at 终判「覆盖亦刷新」· T034 回填）
- [X] SC-001…SC-009 逐条可判定通过 —— ✅ 2026-12-13（tasks 追溯表 + acceptance A1…A8 映射）
- [X] contracts 38→49 同批登记全链条绿 —— ✅ 2026-12-13（manifest + parser + pinned ×10 + 例外集 ×2 + 快照再生 · T031 实测收口另捕获 ~20 处 pin 全处置）
- [X] `runtime.__all__` == 32 · facade == 11 · `dependencies == []` · G28 绿 · 零 env —— ✅ 2026-12-13（冻结面守卫 + 零依赖守卫 T049）
- [X] `harness/verification/B31F1/` 落盘 —— ✅ 2026-12-13（acceptance 8/8 PASS + 五段式 + fake 轮转录 + 追认段合并一段 · 文档守卫 3/3 绿 · **追认段已由发起者会话内授权签署**）
- [X] 义务表 10 项销账注记全部落盘（拆分而不删）+ COMPAT 步 20 销账
      —— ✅ 2026-12-13（义务 #1…#10 全部销账 · COMPAT 步 20（:105）+ B31F1 行（:63）
      + 机读行（:178）+ 功能域（:260）+ 澄清（:272）+ 依赖边（:142/:151）+ 证据节
      同批落盘 · 增量义务 #11…#14 亦销账）
      （**历史注记 · 拆分而不删**：本项曾在 analyze 轮（H1）由 `[X]` 恢复 `[ ]` ——
      彼时实现未启动；现 T032–T040 已完成 + COMPAT 已动 ⇒ 正式勾选。）

---

## 增量节（2026-12-13 · 发起者裁决 B：`SqliteStore` 纳入 · 详版见 spec 增量节）

> **裁决**：B = `SqliteStore`（无依赖适配版）纳入本 feature（发起者理由：智能体开发
> 开箱即用 · 低并发 + SQL · sqlite 无中间件 · 零依赖不变 ⇒ 引入上游源码适配）·
> **A2** = 纯 Python 向量面 · **B1** = TTL sweeper 照抄含 daemon 线程。
> 原 Q2「不做」被推翻（拆分而不删）；「上游无 SqliteStore」经实修为**错误断言**
> （上游 core 实存 `langgraph/store/sqlite/` · 但硬依赖 `orjson` + `sqlite_vec`）。

### 增量 · 设计决策（R-13…R-15 · 承接 R-1…R-12）

| # | 决策 | 结论 |
|---|---|---|
| R-13 | SqliteStore 落点与照抄面 | 新公开模块 `src/freegraph/persistence/sqlite.py` —— 上游 `store/sqlite/base.py` 同步面**无依赖适配照抄**：构造 `:855-863` / `from_conn_string` `:1012-1039`（check_same_thread=False + autocommit + finally close）/ `setup()` 迁移账本幂等 / `batch` SQL 主链 / GLOB 转义 / `_cursor` 事务 / `threading.Lock` 连接锁。**排除** = `orjson`（→ stdlib `json` · X-05）/ `sqlite_vec`（→ Python 向量面 · X-06）/ `aio.py`（→ B30F1） |
| R-14 | 纯 Python 向量面（A2） | `store_vectors` 表照抄（上游本就是普通表 + BLOB · `:76-88`）· 序列化 = `struct.pack("<f"...）` float32（对位 `serialize_float32` 字节形态）· 距离 = Python 侧（`distance_type`: cosine 缺省 / l2 / inner_product · `:506-518` 语义对位）· 排序/max-pooling/补位对位 `InMemoryStore._batch_search`（复用本 feature 鸭子 embedding 边界 · X-01 同款） |
| R-15 | TTL 真实面 + sweeper（B1） | `supports_ttl=True` 照抄（`:278,853`）· **swept 前仍可读**语义照抄（读取不过滤）· `sweep_ttl` / `start_ttl_sweeper` / `stop_ttl_sweeper` 逐字（`:1129-1234`）· daemon 线程名 `ttl-sweeper` 照抄 ⇒ FR-010「零后台线程」措辞修订（`InMemoryStore` 零线程不变 · sweeper = 上游照抄具名例外 · 义务 #14）· 与 `InMemoryStore` TTL 怪癖守卫**并存不悖**（各对其上游 · SC-011 双断言） |

### 增量 · 商标与登记纪律（宪法 IX / X · FR-017）

- SQL 用户函数 `_langgraph_namespace_match` ⇒ **改** `_freegraph_namespace_match`
  （商标纪律 · 连接内省可观察 ⇒ P-29 DIFF 登记 + D 判词承载）；
- 上游文案不整段照抄（行为 + 必要结构照抄 · docstring 以 freegraph 语境重写）；
- `THIRD_PARTY_NOTICES` += langgraph（MIT · LangChain, Inc. · 适配自
  `langgraph/store/sqlite/base.py`）—— **首个「引入上游源码适配」先例**（门禁 7 同批）；
- COMPAT Store 机读行 + :63「可选 SqliteStore」销账 与义务 #5 **同批原子**
  （baseline 断言授权差异一次覆盖）。

### 增量 · Source Code 追加

```text
src/freegraph/persistence/
└── sqlite.py                     # L2 新公开模块：SqliteStore（上游同步面无依赖适配 ·
                                  #   R-13）+ Python 向量面（R-14）+ TTL/sweeper（R-15）
                                  #   + _freegraph_namespace_match（商标改名的 SQL 函数）
THIRD_PARTY_NOTICES               # += langgraph（MIT）条目（义务 #11 · FR-017）

tests/
├── persistence/
│   └── test_b31f1_sqlite_store.py    # SqliteStore 单测组（构造/迁移/TTL 时序/向量面/
│                                     #   持久性/sweeper 启停/orjson→json 边界）
└── differential/
    └── test_b31f1_store_parity.py    # 追加 D-13…D-19（SqliteStore 子组）
```

### 增量 · Work Packages 追加（编号续接 · 供 tasks 增量节消费）

- **WP-2b · L2 SqliteStore 引擎**（R-13/R-14/R-15）：`persistence/sqlite.py` 全套
  （构造 + from_conn_string + setup/迁移 + batch SQL 主链 + TTL/sweeper + Python
  向量面 + json 替换）+ `persistence/__init__.py` `__all__` += `SqliteStore`；
- **WP-5 扩展**：差分追加 D-13…D-19（TTL 时序容差 / 持久性 / 向量排序等价 / 迁移幂等 /
  文案 DIFF 判词）；
- **WP-6 扩展**：THIRD_PARTY_NOTICES 登记 + COMPAT 双处同批（义务 #11/#12）+
  FR-010 措辞修订注记（义务 #14）+ B30F1 承接注记（义务 #13）；
- **WP-7 扩展**：acceptance A 组 += SqliteStore 段（持久性 / TTL / 向量面 / 门禁
  AST 守卫：新文件无 `orjson`/`sqlite_vec`/`langchain*`/`langgraph*` import）。

### 增量 · Risks 追加

| # | 风险 | 缓解 |
|---|---|---|
| KR-9 | orjson → json 行为差（非序列化值报错文案 / Fragment 分支消失 / 数值序列化边角） | D-17 双跑钉死（异常类型家族核对 + 文案 DIFF 判词）· deserializer 参数保留逃生口 · 值域 = JSON 可序列化 dict（C20 设计输入） |
| KR-10 | Python 向量面 vs SQL 侧 vec_distance 的排序/浮点差 | D-18 排序等价 + score 容差断言（R-10 同款口径）· 同 fake 同数据双侧对跑 |
| KR-11 | TTL sweeper 测试时序不稳（后台线程 + 时钟） | sweep 间隔参数化（start_ttl_sweeper(sweep_interval_minutes)）+ 手动 sweep_ttl() 优先断言 + 时序容差 · sweeper 停止断言（stop_ttl_sweeper 返回bool） |
| KR-12 | 商标残留（SQL 函数名 / docstring / 注释漏改 `_langgraph_`） | AST+grep 守卫（新文件无 `langgraph` 字样于标识符/字符串常量面 · 注释引用上游锚点除外——锚点格式 `langgraph/…:行号` 为证据引用非商标使用）· WP-7 门禁 |

### 增量 · Constitution Check 追加核对

| 原则 | 增量判定 |
|---|---|
| I / II 零依赖 | ✅ 适配版零 `orjson`/`sqlite_vec`/langchain（X-05 · AST 守卫 SC-013）；`sqlite3` = 标准库 |
| IX 商标红线 | ✅ SQL 函数名改名 `_freegraph_namespace_match` + 文档声明「独立实现」照常（KR-12 守卫） |
| X 文档合规 | ✅ **增量核心义务**：THIRD_PARTY_NOTICES += langgraph（MIT · 首个源码引入先例 · 义务 #11）+ 兼容矩阵同批（义务 #12） |
| XI 上游优先 | ✅ SqliteStore = SAME 主调（P-24…P-27）+ 载体 DIFF 显式登记（P-28/P-29 · X-05/X-06）；async 归 B30F1（P-30） |
| IV 可诊断性 | ✅（**增量复核 · analyze 补（M6）**）原判定依据「不引入后台任务（零线程）」经 B1 裁决修订：`SqliteStore` TTL sweeper = 上游照抄具名例外（义务 #14 · 线程 ≠ 依赖）· store 读写可诊断性不受影响 |
| 其余 | ✅（接线面与 InMemoryStore 同构 · 冻结面零新增触碰 —— facade/runtime 不变） |

### 增量 · Downstream Handoff 追加

- **B30F1**（步 29）：`AsyncSqliteStore`（上游 `aio.py`）+ store async 全套的
  SqliteStore 侧母版指向（义务 #13）；
- **B25F1**：最终验收 += SqliteStore 段（持久性 / TTL / 向量面复验）；
- **COMPAT 维护**：原「SqliteStore 余量（owner = 后续增量）」行 ⇒ 本增量销账
  （:63「可选 SqliteStore」= 交付）。

### 增量 · 完成判据追加

- [X] SqliteStore 单测组全绿 —— ✅ 2026-12-13（20/20 · acceptance A7）
- [X] D-13…D-19 —— ✅ 2026-12-13 登记：本环境上游缺席 **skip**（.venv wheel 不含
      store/sqlite · B5F2 纪律 · CI 自动真跑）· freegraph 侧 20 项单测承载 · 判词预登记
      （SAME 主调 + D-17 文案 DIFF）见差分文件 docstring
- [X] SC-010…SC-013 逐条可判定通过 —— ✅ 2026-12-13（SC-010 = skip 登记 + CI 触发条件 /
      SC-011/012 = 单测承载 / SC-013 = 守卫 + notices）
- [X] `THIRD_PARTY_NOTICES` langgraph 条目落盘 —— ✅ 2026-12-13（§1 表第 2 行 · 首个
      store 面源码引入先例 · AST 守卫 T049 9/9 绿）
- [X] 义务表 #11…#14 销账注记落盘 —— ✅ 2026-12-13（#11 notices / #12 COMPAT 双处 /
      #13 B30F1 承接注记 / #14 FR-010 措辞修订 · spec 增量节 + sqlite_store docstring）

**增量规模**：~2000 ⇒ **~3200–3800 行（6–9 人日 · 建议值）** · Green Baseline 3577/9 不变
（对照基准不动）。
