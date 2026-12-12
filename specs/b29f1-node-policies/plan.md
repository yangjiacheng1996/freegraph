# Implementation Plan: B29F1 · 节点策略（retry / cache / error_handler / timeout / trace / input_schema + `set_node_defaults` / `add_sequence`）

**Branch**: `b29f1-node-policies` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/b29f1-node-policies/spec.md`
（含 clarify 轮 6 候选裁决 + 本 plan 轮勘察探针 Q-1…Q-16 · research.md 台账）

## Summary

交付节点策略的端到端兑现（COMPAT 串行步 18 · U3）：`add_node` 六关键字
（`input_schema` / `retry_policy` / `cache_policy` / `error_handler` / `timeout` /
`trace_policy`）+ `set_node_defaults` / `add_sequence` 桩退役 + **GAP-1**
（`Send.timeout` 解析与运行期安全网）。

**技术路线（本 plan 的核心裁决 · research R-1…R-12）**：策略字段**三层平铺**
（`_NodeRecord` → `NodeSpec` 加性字段 · `defer` 先例链 · 不造聚合载体）；重试引擎 =
`_bind._inner` 内循环（相位 ③ 窗口 · 轮次原子性零破 · 新私有模块 `runtime/_retry.py`
· sleep/rng seam 全仓首个）；错误钩子 = **独立 handler 任务**（新相位 ③″ · 上游
`prepare_node_error_handler_task` 同构 · 隐藏节点 `__error_handler__{name}` /
`__default_error_handler__` · NodeError 经 contextvar + 签名注入）；缓存 = 缺省进程内
后端（新私有模块 `runtime/_node_cache.py` · `InMemoryCache` 可观测面照抄 · 每编译图
实例 · 经 `run_graph(node_cache=)` 贯穿 · 与 `compile(cache=)` 槽零交叉）；超时 =
调用时 coerce + compile 拒绝（文案逐字）+ Send 安全网（计时强制归 B30F1 · 候选 ④
裁决 A）；`input_schema` 收窄 = `subscribes` 既有管道启用 + mapper 折入
`_wrap_node_action`（effective-schema 结构 · B4F1 FR-104 图级缺口同批承接）；
`trace_policy` = payload 记录面后处理（B18F1 契约零改动 · 无 policy ⇒ 字节级一致）。
冻结面 F-1…F-12 零改动（`CompiledGraph` 持面 12→13 = 既有测试守卫加性更新 · F-10
归类经发起者 2026-12-12 拍板选项 A · **非 E-6 破冻结面**）。

## Technical Context

**Language/Version**: Python 3.11（`.venv` · 仓库既有 · typing 构件上限 3.11 纪律）

**Primary Dependencies**: 零依赖（`dependencies == []` · SC-010 · G3 门禁照旧）；
对照侧 = `langgraph` 1.2.11（仅 `tests/differential/` 用 · 缺席即 skip）；新用到
标准库：`time` / `random` / `pickle` / `hashlib`（blake2b）/ `threading` /
`dataclasses` / `warnings`

**Storage**: 无新增持久化（缓存 = 纯进程内 · checkpointer 载荷零变更 · F-12）

**Testing**: pytest（`tests/` 全量回归 + `tests/differential/test_b29f1_*` 差分 +
`tests/runtime/` 策略单元）；验收 = `harness/verification/B29F1/`（五段式 + fake 轮转录）

**Target Platform**: Linux（CI 全量档 · G28 断网档）+ 本地 macOS/Linux 开发机

**Project Type**: 图运行内核库（L1 契约 + L2 执行内核 + L3 构建器）

**Performance Goals**: 无新增性能面（缓存检查 = 每任务一次 dict 查找 · 重试 = 仅
失败路径 · 无策略节点热路径零变化）

**Constraints**: 零出站 / 零 env / 零依赖变化；冻结面 F-1…F-12（data-model §4）零改动
（F-10 持面 12→13 = 既有测试守卫加性更新 · 选项 A 裁决在案 · 非 E-6 破冻结面）；TDD 先红后绿；负向守卫先行；差分纪律照旧
（上游缺席 ⇒ skip）

**Scale/Scope**: 建议 ~2500 行（实现 ~900 / 测试 ~1200 / 文档与示例 ~400）· 5–7 人日
（建议值 · 立项核实）；MUST NOT 削减判据换行数

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原则 | 判定 | 依据 |
|---|---|---|
| I 零 LangSmith / 零出站 | ✅ | 无新依赖 / 无网络 / 无 env；G28 门禁照旧；缓存纯进程内 |
| II 内核纯净 | ✅ | 仅标准库 + 包内（`time`/`random`/`pickle`/`hashlib`/`threading`）；`default_retry_on` 的 httpx/requests 分支 = try-import 鸭子守卫（X-01 · 缺库不炸） |
| III 验收契约 | ✅ | `harness/demo/target.py` 零涉及；`add_node` 签名加性扩展（既有调用方零变化） |
| IV 可诊断性 | ✅ | handler 任务独立可见（PregelTask / stream / span）· handled 标记不吞失败溯源 · `node_attempt` 可观测性补齐（L-3 销账）· 异常不包装透传 |
| V 人工验收 | ✅ | `harness/verification/B29F1/` 五段式 + fake 轮转录（FR-012 · R-12/N-14） |
| VI 规格驱动 | ✅ | spec（6 候选全裁决）→ plan → tasks；SC-001…SC-010 ↔ WP ↔ D-01…D-26 映射见 Verification Plan |
| VII 职责边界 | ✅ | L1 契约 / L2 内核（`_retry.py`/`_node_cache.py` 私有模块）/ L3 构建器；L2 只 import L1（层纪律 `runtime/__init__.py:108-109`） |
| VIII 证据纪律 | ✅ | 全部行为断言带「版本 + 路径:行号」（spec P-01…P-36 + research 探针 Q-1…Q-16）；KR-6（导出面）为唯一待探针项 · 已登记不静默 |
| IX 许可证红线 | ✅ | 零新依赖 ⇒ 白名单面零变化 |
| X 文档合规 | ✅ | `THIRD_PARTY_NOTICES` 不变；新文件带 G30 署名头；COMPAT G8/G19 行同批（R-12/N-7） |
| XI 上游优先 | ✅ | **SAME 主调**（P-01…P-36 · 偏离仅 X-01…X-04 全部登记）；行为断言全部实测支撑；接线方式 = spec 显式移交 plan 的决策（R-1…R-12 逐条论证） |
| XII 最优设计 | ✅ | 单管道：`subscribes` 复用（不造第二收窄载体）· payload 键集不变（不造第二记录面）· handler = 独立任务（与上游同构）· 缓存值 = `_TaskOutcome.writes` 形状（不造第二值类型）· 无聚合对象（平铺字段 = 既有风格） |

### 登记项（**plan 阶段必须如实登记**）

1. **X-01…X-04**（spec 偏离登记承接）：零依赖鸭子降级 / 缓存缺省后端生效面 /
   线程看门狗留档未启用 / graceful shutdown 归属待核对。
   ⚠️ **实施轮增补（2026-12-12/13）**：**X-05**（上游失败节点 error-writes
   入缓存 · freegraph 不复现）/ **X-06**（上游 executor 收尾重抛 · freegraph
   不复现）—— 登记落 research 探针台账 Q-17/Q-18 + tasks Notes +
   manual-verification §5（T051）。
2. **B4F1 FR-104 图级 coerce 缺口承接**（R-6 · Q-5/Q-6 勘察证实）：effective-schema
   mapper 结构 ⇒ 图级 pydantic/dataclass schema 的节点入参由 dict 变模型实例
   （上游对位）——B4F1 登记「执行归 B5F2/B7F1」而两者实未实现 ⇒ B29F1 同批承接销账
   （N-10 增量注记 · 拆分而不删 · 影响面初查 ≈ 0 · Q-16 · tasks 轮复核清单化）。
3. **B7F3 L-3 销账**（R-2 · Q-14）：`node_attempt` 推进 + `node_first_attempt_time`
   填实（None→float）⇒ `contracts/runtime.py:71-74,99-103` docstring 增量注记 +
   `test_runtime_fields.py:138` 断言更新 + D-148 差分分叉注记翻转（N-8/N-11）。
4. **`CompiledGraph` 持面 12→13**（R-4 · F-10 · **2026-12-12 analyze 轮发起者拍板
   选项 A**）：`_node_cache` 第 13 私有键 · `test_conditional_edge_contract.py:435`
   增量注记（N-12）—— 归类 =「**既有测试守卫加性更新**」（测试级快照 · B28F1 RED-7
   先例 · 拆分而不删 · 判据只可更严）· **不构成 E-6 破冻结面** · 无需发起者追认。
5. **`contracts/__init__.py:5` 陈旧计数订正**（Q-13）：「恰为 30」⇒ 38（N-13）。
6. **计时强制 = B30F1 承接**（候选 ④ 裁决 A）：SC-003 判据 = 「归一 + 拒绝 + 家族 +
   解析」四件套；`NodeTimeoutError` 本 feature 交付类定义不抛。
7. **隐藏 handler 节点导出面待探针**（KR-6 · Q-9 初查上游不过滤）：tasks 轮上游探针
   钉死 + 差分承载（不静默）。

### 质量门禁 5 合规执行

人工验证记录落 `harness/verification/B29F1/manual-verification.md`（五段式 + fake 轮
转录 + 真实轮说明）；零出站证据按 G27 口径；acceptance.py 一键验收（A1…A7）。

### 设计后复核（Phase 1 后）

见文末「Post-Design Constitution Re-Check」——全部通过（无新增违规）。

## Project Structure

### Documentation (this feature)

```text
specs/b29f1-node-policies/
├── plan.md              # 本文件
├── research.md          # Phase 0（R-1…R-12 · 探针台账 Q-1…Q-16）
├── data-model.md        # Phase 1（实体变更 · 状态迁移 · 判定式 · 冻结面 F-1…F-12）
├── quickstart.md        # Phase 1（验证指南）
├── contracts/
│   ├── node-policy-contract.md   # 不变量 I-1…I-20 · 判定式 · ③″ 相位定义
│   └── upstream-parity.md        # P-01…P-36 契约级副本 + X-01…X-04 + 待探针清单
└── tasks.md             # Phase 2（/speckit.tasks 产出 · 非本命令）
```

### Source Code (repository root)

```text
src/freegraph/
├── contracts/
│   ├── types.py                    # L1：+RetryPolicy / +default_retry_on / +CachePolicy /
│   │                               #     +TracePolicy / +omit_payload / +NodeError（6 符号）
│   ├── errors.py                   # L1：+NodeTimeoutError(FreegraphError)（1 符号）
│   ├── _cache_key.py               # L1 新私有模块：default_cache_key + _freeze（不进 __all__）
│   └── __init__.py                 # __all__ 31→38 + 「B29F1 增量」bucket + :5 计数订正
├── _stategraph.py                  # L3：add_node 六关键字 + 废弃别名 · _NodeRecord 加性字段 ·
│                                   #     set_node_defaults / add_sequence 实装 · 隐藏 handler 节点 ·
│                                   #     _validate_timeouts · _build_spec 搬运（subscribes 收窄 +
│                                   #     mapper 折入 + 策略字段）· _wrap_node_action 扩展 ·
│                                   #     CompiledGraph._node_cache（第 13 键）· run_graph 贯穿
└── runtime/
    ├── _retry.py                   # L2 新私有模块：run_with_retry 引擎 · should_retry_on ·
    │                               #     _sleep/_uniform seam · 安全网文案 helper
    ├── _node_cache.py              # L2 新私有模块：_InProcessNodeCache（InMemoryCache 面照抄）·
    │                               #     blake2b-128 摘要 + 命名空间
    ├── superstep.py                # L2：NodeSpec +6 加性字段 · _inner 接线（重试/缓存/安全网/
    │                               #     node_attempt/trace payload）· 相位 ③″ handler 批 ·
    │                               #     task_timeouts 平行数组 · run_graph(node_cache=) 参数
    ├── _execution_info.py          # L2：（复用 bind_execution_info · 或加 _NODE_ERROR contextvar
    │                               #     —— 落点 tasks 轮定 · 均为加性）
    └── __init__.py                 # 零代码改动（__all__ 32 不变 · B28F1 F-6 守卫零破）

tests/
├── differential/
│   └── test_b29f1_node_policy_parity.py  # D-01…D-26（上游缺席 ⇒ skip · B28F1 骨架）
├── contracts/
│   └── test_b29f1_contracts.py           # 契约层 +7 符号红测试（T011 · G2：仅 import freegraph.contracts）
├── runtime/
│   ├── test_b29f1_freeze_guards.py       # 冻结面负向守卫（T003 · **恒绿** · G2 纪律 · B28F1 先例）
│   ├── test_b29f1_retry.py               # 重试引擎单元（seam 注入 · 计数/退避/jitter/retry_on）
│   ├── test_b29f1_cache.py               # 缓存单元（三态/键派生/ttl/handler 边界）
│   ├── test_b29f1_error_handler.py       # handler 单元（③″/不自引/NodeError/Command 路由）
│   ├── test_b29f1_timeout.py             # 超时单元（coerce 时机/拒绝文案/安全网/解析）
│   ├── test_b29f1_input_schema.py        # 收窄单元（键集/mapper 形态/无特判/图级承接探针）
│   ├── test_b29f1_send_timeout.py        # GAP-1 单元（解析/安全网/描述符零变化/编解码往返）
│   └── test_b29f1_edge.py                # 边缘登记（E-a…E-k · KR-6 导出面探针 · D-25 抽样）
├── facade/
│   ├── test_b29f1_builder.py             # 六关键字/add_sequence/set_node_defaults/废弃别名/签名
│   └── （既有桩退役测试翻转 · 拆分而不删：test_facade.py / test_stategraph_validation.py）
└── observability/
    └── test_b29f1_trace_policy.py        # trace_policy span payload 变换 + 无 policy 字节级守卫

harness/verification/B29F1/
├── acceptance.py                     # 一键验收（A1…A7 · B28F1 GATES 结构）
└── manual-verification.md            # 五段式 + fake 轮转录

文档注记（增量 · 拆分而不删 · R-12 清单 N-1…N-14）:
COMPAT.md（:35 / :61 / :103 / :145-147 / :185 / :188-189 / :250 / :280 + 机读段）·
contracts/runtime.py · runtime/_fanout.py · contracts/types.py ·
specs/b4f1-schema-reducer-parse/（FR-104 承接）·
specs/b2f1-contracts-protocols/contracts/public-api.md（manifest bucket）·
specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt（再生）
```

**Structure Decision**: 全部改动落在既有分层（L1 契约 +7 符号 / L2 两个新私有模块 +
superstep 接线 / L3 构建器）；`runtime.__all__` 32 与门面 10 **零变化**（先例链：
新载体 contracts-only · 新模块下划线私有）；差分单文件（B28F1 骨架）；冻结面守卫落
`tests/runtime/test_b29f1_freeze_guards.py`（**恒绿** · G2 纪律 · B28F1 T003 迁移先例 ·
tasks 轮已定）· 契约层断言落 `tests/contracts/test_b29f1_contracts.py`（仅 import
`freegraph.contracts`）。

## Design Decisions（摘要 · 详版见 [research.md](./research.md)）

| # | 决策 | 结论 |
|---|---|---|
| R-1 | 策略载体形态 | **三层平铺字段**（`_NodeRecord` +8 / `NodeSpec` +6 · 带缺省 · `defer` 先例）· 不造聚合对象 · `input_schema` 走 `subscribes` 复用 |
| R-2 | 重试接线 | `_inner` 内循环（相位 ③ 窗口）· 新私有 `runtime/_retry.py` · `_sleep`/`_uniform` seam · GraphInterrupt 直通 · writes 清除 = 自然满足 · node_attempt 逐尝试重绑（L-3 销账） |
| R-3 | 错误钩子 | **独立 handler 任务 · 新相位 ③″**（input = 失败任务 input · 上游同构）· 隐藏节点 `__error_handler__{name}` / `__default_error_handler__` · NodeError = contextvar + 签名注入 · handled 标记 · 中断结构性旁路 |
| R-4 | 缓存 | 缺省进程内后端（`InMemoryCache` 面照抄 · blake2b-128 摘要 · 每编译图实例）· 新私有 `runtime/_node_cache.py` · `run_graph(node_cache=)` 贯穿 · 与 `compile(cache=)` 槽零交叉（B7F2 接管） |
| R-5 | 超时 | 调用时 coerce + compile 拒绝（文案逐字）+ Send 安全网（`task_timeouts` 平行数组 · 先于重试）· `NodeTimeoutError` 载体对位不抛（强制 = B30F1） |
| R-6 | input_schema | `subscribes` 既有管道 + mapper 折入 `_wrap_node_action`（effective-schema · `_is_coercible_schema` 复用）· B4F1 图级缺口承接（登记） |
| R-7 | trace_policy | payload 二键后处理（`build_trace_payload` 消费点）· 键集不变 · 无 policy ⇒ 字节级一致 · `omit_payload` 随交付 · 不加脱敏 |
| R-8 | 契约登记 | 31→38（types +6 / errors +1 / `_cache_key.py` 私有）· 门禁全链条同批（B16F1 14 处先例）· runtime 32 / 门面 10 不变 |
| R-9 | 桩退役三件套 | `set_node_defaults`（compile 应用 + 矩阵）/ `add_sequence`（逐字搬运）/ `add_node` 六关键字 + 废弃别名 + 未知键 STRICTER · 桩测试翻转（拆分而不删） |
| R-10 | 差分注入 | 双侧进程级 patch `time.sleep`/`random.uniform` + freegraph 侧 seam · 上游缓存基准 = 显式 `InMemoryCache` · 缺席 ⇒ skip |
| R-11 | 边缘登记 | E-a…E-k 逐场景处置表（interrupt 绕过 / CancelledError / recursion_limit / 并发 / streaming / 导出面探针…） |
| R-12 | 销账清单 | N-1…N-14 落点表（COMPAT 8 处 + 机读段 + L-3 + GAP-1 注记 + B4F1 承接 + 测试断言更新 + 持面注记 + 计数订正） |

## Work Packages（供 `/speckit.tasks` 展开）

### WP-0 · 负向守卫 + 红测试先行（TDD · FR-011）

* 冻结面负向断言：F-1…F-12 逐项（`runtime.__all__ == 32` / 门面 10 / `TimeoutPolicy`
  形状 / `Send.timeout` 字段 / B7F1 §5.4 轮原子性抽样 / B18F1 payload 键集（14 键实测）/
  `NodeSpec` 位置签名 / B28F1 defer 门抽样 / checkpointer 载荷；持面守卫 12→13 由
  RED-3 · T032 增量注记承接（选项 A 裁决 · 非 E-6 破冻结面 · 不入 T003 恒绿清单））；
* 策略语义红测试：I-1…I-20 逐条（此时实现未动 ⇒ 红 · **落地形态 = 随各故事阶段先写**
  （TDD per story · tasks.md 为准 · 本 WP 为策略分组））；
* 桩退役红测试：`add_sequence` / `set_node_defaults` 不再 `NotImplementedError` +
  六关键字零 `TypeError`（当前 ⇒ 红）。

### WP-1 · L1 契约层（+7 符号 · 门禁全链条）

* `contracts/types.py`：`RetryPolicy`（NamedTuple 六字段）/ `default_retry_on`
  （X-01 鸭子降级）/ `CachePolicy` / `TracePolicy` / `omit_payload` / `NodeError`；
* `contracts/errors.py`：`NodeTimeoutError(FreegraphError)`（六字段 + 双消息模板 ·
  不继承内置 `TimeoutError`）；
* `contracts/_cache_key.py`（新私有）：`default_cache_key` + `_freeze` 逐字照抄；
* `contracts/__init__.py`：`__all__` +7 + bucket 注释 + docstring 注记 + `:5` 计数订正；
* manifest `public-api.md` 新 bucket + 计数 38；`test_architecture.py` parser bucket +
  expected 集合 + 2×`==31`；其余 10 处 pinned-31 同批；
* warning 类别定义（R-8 · 命名 tasks 轮定）。

### WP-2 · L3 构建器（六关键字 + 桩退役 + 搬运）

* `add_node` 签名扩展（六关键字 kw-only + 废弃别名 `retry=`/`input=` + 未知键
  `TypeError`）+ `timeout` 调用时 coerce + `error_handler` 隐藏节点注册（冲突文案
  逐字）；
* `_NodeRecord` +8 字段（带缺省）；`set_node_defaults` 实装（`_node_defaults` +
  compile 应用 + 适用矩阵 + 共享缺省 handler 节点）；`add_sequence` 实装（逐字搬运 ·
  文案逐字）；
* `_validate_timeouts`（compile 拒绝 · 文案逐字 · **compile() 门区 · `_build_spec()`
  之前** · 上游同序：`Pregel.validate()` 第一语句 = timeout 检查先于 `validate_graph`
  · `main.py:933-936`；⚠️ 2026-12-12 探针订正：上游 builder 级 `validate()`
  **不拒绝** ⇒ freegraph `validate()` 不接 · 同构登记）；
* `_build_spec` 搬运：`subscribes` 收窄（input_schema / effective）+ mapper 折入 +
  策略字段（retry 归一 tuple）+ 缺省应用（per-node 恒优先 · 矩阵）；
* `_wrap_node_action` 扩展：mapper（state 变换）+ NodeError 注解注入（运行期读
  contextvar）；
* `CompiledGraph._node_cache`（第 13 键 · 构造时建缺省后端）+ `invoke`/stream 链
  `run_graph(node_cache=)` 贯穿。

### WP-3 · L2 执行层（核心 WP · 引擎 + 接线 + ③″）

* `runtime/_retry.py`：`run_with_retry` 引擎（计数/退避/jitter/retry_on/多策略/
  透传/中断直通）+ `should_retry_on` + `_sleep`/`_uniform` seam + 安全网文案 helper；
* `runtime/_node_cache.py`：`_InProcessNodeCache`（RLock/惰性过期即删/ttl 面）+
  blake2b-128 摘要 + 命名空间；
* `NodeSpec` +6 字段（带缺省 · 位置签名不变）；
* `_inner` 接线：timeout 安全网（先于重试）→ 缓存检查（命中 ⇒ writes 重放）→ 重试
  循环（包裹 fn · on_attempt 重绑 ExecutionInfo）→ 成功后端写入 → trace payload
  变换（processors · 无 policy 零变化）；
* 相位 ③″：handler 任务构造（input = 失败任务 input · task_id 顺延 · 平行数组
  `task_timeouts`）+ 第二批执行 + handled 标记（`_first_error` 排除）+ handler 失败
  ⇒ 轮错误替换 + NodeError contextvar 绑定；
* `run_graph` / `_run_round` / `_run_single_step` / `_stream_tick` 各入口
  `node_cache` 参数贯穿（三入口一致 · B28F1 R-5 先例）。

### WP-4 · 差分场景组（D-01…D-26）

* `tests/differential/test_b29f1_node_policy_parity.py`（B28F1 骨架 · 双侧进程级
  patch `time.sleep`/`random.uniform` · 上游缓存基准 = 显式 `InMemoryCache`）；
* 判词登记（SAME/STRICTER/DIFF + 理由）落 docstring；KR-6 导出面探针承载。

### WP-5 · 边缘语义测试（FR-010 · R-11 清单）

* E-a…E-k 逐场景：interrupt 绕过 / resume-safe 探针 / CancelledError 登记 /
  recursion_limit 不消耗 / max_concurrency 槽位 / streaming 生效 / handler 失败细节 /
  导出面探针 / 子图缺席登记。

### WP-6 · 文档与销账注记（FR-012 · R-12 清单）

* N-1…N-14 全部落盘（COMPAT 8 处 + 机读段 7 符号行 + L-3 + GAP-1 注记 + B4F1 承接 +
  测试断言更新 + 持面注记 + 计数订正）· 拆分而不删。

### WP-7 · 验收（FR-012）

* `harness/verification/B29F1/acceptance.py`（A1…A7 · GATES 结构照 B28F1）+
  `manual-verification.md` 五段式 + fake 轮转录；全量回归零回退确认（对照 Green
  Baseline）。

### 实施顺序（关键路径）

```
WP-0（红）→ WP-1（契约层 · 红测试的符号前提）→ WP-3（L2 引擎 + 接线 · 核心）
→ WP-2（L3 搬运 · 依赖 WP-1 载体 + WP-3 字段）→ WP-4/WP-5（测试转绿）
→ WP-6（注记）→ WP-7（验收）
（WP-2 与 WP-3 在「NodeSpec/_NodeRecord 字段」步后可并行 · 任务级顺序以 tasks.md 为准）
```

## Green Baseline & Red List

* **Green Baseline**（实现前全量回归 · 宪法 v1.11.0 预登记 · **2026-12-12 实测**）：
  **3364 passed, 9 skipped**（176.67s · `.venv/bin/python -m pytest tests/ -q` ·
  9 skip 均为 Windows 分支档）⇒ 实现后全量回归 MUST ≥ 该基线且零回退。
* **Red List**（WP-0 预期先红清单 · 实现后必须全绿）：
  ① 六关键字接受（I-16）② 重试成功/耗尽/透传（I-1…I-3）③ retry_on 判定（I-4/I-5）
  ④ 组合顺序 + handler（I-6/I-7）⑤ 中断旁路（I-8）⑥ 超时 coerce/拒绝/安全网
  （I-9/I-10）⑦ 缓存三态/键/边界（I-11…I-13）⑧ defaults 矩阵（I-14）⑨ add_sequence
  （I-15）⑩ input_schema（I-17）⑪ trace_policy（I-18）⑫ node_attempt（I-19）⑬
  桩退役。⚠️ 冻结面负向（I-20 / F-1…F-12）为**恒绿守卫**（断言「现状不变」· 实现
  前后均绿 · B28F1 RED-3 同款口径）⇒ **不在**先红清单。

## Risks & Mitigations

| # | 风险 | 缓解 |
|---|---|---|
| KR-1 | ③″ handler 批与轮原子性/错误选择的交互（handled 标记 · `_first_error` 排除 · handler 失败替换） | 契约 I-6/I-7 不变量 + D-07/D-08 差分钉死 · E-j 探针 · ③″ 位于全部提交门之前（结构保证） |
| KR-2 | mapper 承接改变图级 pydantic/dataclass schema 的节点入参形态（既有用户可见变化） | B4F1 缺口承接登记（N-10）· 影响面初查 ≈ 0（Q-16）· tasks 轮复核清单化 · D-22 + 图级探针钉死 |
| KR-3 | sleep/rng seam 为全仓首个注入面（生产语义漂移风险） | 生产路径 = `time.sleep`/`random.uniform` 直用零变化（seam 仅间接层）· 单测走 seam 不全局 patch · 差分双侧同 patch（R-10） |
| KR-4 | 契约层 31→38 触 12+ 处门禁（漏改 ⇒ CI 红） | R-8 全链条清单（B16F1 14 处先例）· WP-0 守卫先行 · WP-1 同批核对 |
| KR-5 | 缓存引用存储 vs 上游 serde 序列化（值突变可见性差异） | 登记（可观察面 = 命中/未命中/ttl 同款）· 序列化面归 B7F2 · D-14/D-15 钉死可观察面 |
| KR-6 | 隐藏 handler 节点导出面（mermaid/get_graph）上游行为未定论 | Q-9 初查（上游不过滤 · `main.py:845-870`）· tasks 轮上游探针钉死 + 差分承载 · 不静默 |
| KR-7 | `node_first_attempt_time` None→float 行为变化波及既有断言 | Q-14 已定位（`test_runtime_fields.py:138` + D-148）· N-8/N-11 同批更新（拆分而不删） |
| KR-8 | 重试序列占用并发槽位 vs `max_concurrency` 语义（饥饿面） | E-h 登记 + 探针（上游同构：重试在任务内 · 槽位 = 任务数）· D-25 抽样 |

## Verification Plan

1. `pytest tests/ -q` 全量零回退（对照 Green Baseline 3364 passed / 9 skipped）；
2. `pytest tests/differential/ -k b29f1 -q` 差分 D-01…D-26 全过（或上游缺席 skip ·
   判词登记）；
3. `harness/verification/B29F1/acceptance.py` 全过（A1…A7）；
4. quickstart.md §1…§8 冒烟脚本逐条通过；
5. 人工验证记录五段式 + fake 轮转录落盘（门禁 5）；
6. SC ↔ WP 映射：SC-001→WP-3/WP-4（D-01…D-06·D-26）· SC-002→WP-3/WP-4（D-07…D-10）·
   SC-003→WP-3/WP-4（D-11…D-13·D-24）· SC-004→WP-3/WP-4（D-14…D-16）·
   SC-005→WP-2/WP-4（D-17·D-18）· SC-006→WP-2/WP-4（D-19·D-20）·
   SC-007→WP-2/WP-4（D-21）· SC-008→WP-3（D-22·D-23·D-25）· SC-009→WP-0 + 全量回归 ·
   SC-010→WP-1/WP-6/WP-7（门禁 + notices diff）。

## Complexity Tracking

无宪法违规（Constitution Check 全 ✅）⇒ 本节省略。

## Post-Design Constitution Re-Check

Phase 1 设计完成后复核（2026-12-12）：

* 原则 XI：P-01…P-36 SAME 主调 · 偏离仅 X-01…X-04（全部登记 · X-03 留档未启用）·
  行为断言全部实测支撑（spec clarify 轮探针 + 本轮 Q-1…Q-16）✅；
* 原则 XII：单管道五处（subscribes 复用 / payload 键集不变 / handler 独立任务同构 /
  缓存值 = writes 形状 / 无聚合对象）· 既有的同语义载体穷举后确认（Q-1…Q-6 勘察）✅；
* 原则 VI：SC-001…SC-010 全部挂接可判定任务（WP-0…WP-7 · 映射见 Verification Plan）✅；
* 冻结面：F-1…F-12 零改动（F-10 持面 12→13 = 既有测试守卫加性更新 · 选项 A 裁决在案 ·
  非 E-6 破冻结面 · 增量注记 · 负向守卫先行）✅。

**结论：无违规 · 无需 Complexity Tracking 豁免。**

## Downstream Handoff（本 feature → 下游）

* **B6F1**（步 19）：`add_node` 六关键字 + `add_sequence` / `set_node_defaults`
  **提前交付**（候选 ① 裁决 A）⇒ 步 19 余量 = 接线核对 + 销账（N-3 注记）；
* **B7F2**（步 21）：`compile(cache=)` 注入生效 = 接管 `_node_cache` 生效面
  （`self.cache or 缺省后端` 解析 · X-02 注记承接）· `transformers` / `store` /
  `checkpointer=bool` 不受本 feature 影响；
* **B30F1**（步 29）：超时计时强制（asyncio 取消对位 · `NodeTimeoutError` 抛出点 ·
  native-async 检测接入 `_validate_timeouts` · Send.timeout 完整优先级观察面 ·
  async 策略路径）——载体与判定式已就绪（`NodeSpec.timeout` / `_retry.py` /
  `_validate_timeouts`）；
* **B27F1**（步 22）：`set_node_defaults` 子图继承（「not inherited」登记承接）·
  子图策略语义；
* **B25F1**（步 30）：最终验收覆盖节点策略（A1…A7 复验 · GAP-1 闭合核验）；
* **COMPAT 维护**：graceful shutdown 归属核对（X-04 · RunControl/GraphDrained）。

## 完成判据

- [X] WP-0 红测试全部转绿（I-1…I-19）+ 冻结面守卫恒绿（I-20 / F-1…F-12）
- [X] 全量回归零回退（对照 Green Baseline 3364 passed / 9 skipped）—— ✅ 2026-12-13 实测 **3553 passed, 9 skipped**（净增 189 · 零回退）
- [X] D-01…D-26 差分全过（或上游缺席 skip · 判词登记）—— ✅ 27 passed（D-25 = 边缘矩阵抽样承载 · 判词全 SAME）
- [X] SC-001…SC-010 逐条可判定通过
- [X] 契约层 31→38 同批登记全链条绿（manifest + parser + 12 backstop + 快照再生）
- [X] `runtime.__all__` == 32 · 门面 == 10 · `dependencies == []` · G28 绿 · 零 env
- [X] `harness/verification/B29F1/` 落盘（acceptance.py A1…A7 + 五段式 + fake 轮转录）—— ✅ A1…A7 全 PASS · 发起者 2026-12-13 签署
- [X] R-12 销账注记 N-1…N-14 全部落盘（拆分而不删）
