# Feature Specification: B29F1 · 节点策略（`retry_policy` / `cache_policy` / `error_handler` / `timeout` / `trace_policy` / `input_schema` + `set_node_defaults` / `add_sequence`）

**Feature Branch**: `b29f1-node-policies`（无 before_specify 钩子 · `.specify/extensions.yml` 未注册 ⇒ 未创建分支）

**Created**: 2026-12-12

**Status**: Draft（2026-12-12 clarify 轮完成 · 候选 ①–⑥ 全部裁决 · 零提问 · 见 Clarifications 节）

**Input**: User description: "B29F1 · 节点策略 —— 重试引擎 / 节点缓存 / 错误钩子 / 超时执行 / trace 策略 / 每节点输入通道收窄（`add_node` 六关键字）+ `set_node_defaults` / `add_sequence` 真实实现（桩退役）+ **GAP-1**（`Send.timeout` fan-out 执行 · 优先于目标节点策略）。COMPAT 串行步 18（U3 · 前置步 5 B4F1 ✅ + B18F1 ✅）· v1 圆满清单 · 上游 Parity 主调 **SAME**（原则 XI：上游有 ⇒ 照抄 · 语义断言 MUST 实测支撑）· 解锁 B6F1 / B7F2 / B25F1 / B30F1。"

## Clarifications

### Session 2026-12-12

按收窄纪律（宪法原则 XI：**先自查上游 ⇒ 上游有答案 ⇒ 照抄 ⇒ 不许问**；发起者本轮
指示：**项目管理类问题按推荐执行不必问** · **代码功能类问题仅当上游没答案时才问**），
本轮对上游 `langgraph` 1.2.11（`.venv` 实装）补做定向实测探针，spec 预登记的 6 个
决策点**全部由上游实测 / 立项提示词明示 / 项目既有原则裁决** ⇒ **本轮零提问**
（B28F1 clarify 轮先例同款处置）。

| 候选 | 裁决 | 依据（上游实测 / 明示） |
|---|---|---|
| ① `add_node` 六关键字归属 | **A**：B29F1 交付含关键字接受的完整链 · 步 19 B6F1 余量核对 + 销账 | 项目管理类（feature 边界）⇒ 按发起者本轮指示直接采推荐 |
| ② 缓存缺省后端 | **A**：缺省进程内后端 · 可观测语义照抄上游 `InMemoryCache` · 生命周期 = **每编译图实例** | 立项提示词 §2.3 / §8 明示 + 上游实测（`cache/memory/__init__.py`：`threading.RLock` 线程安全 / get 惰性过期**即删** / `ttl=None` 永不过期 / `clear(namespaces)` 面）；「无后端不生效 vs 缺省生效」分叉 ⇒ X-02（自研区 ②） |
| ③ 重试时序测试策略 | **A**：sleep / rng 确定性注入（生产语义不变 · 注入点 = plan）；子项 `node_attempt` ⇒ **纳入本 feature** | 测试策略 = 执行点（plan）；`node_attempt` 上游有答案（`_retry.py:585-612` 随重试推进 1-indexed + `node_first_attempt_time` 恒定 · 文档 `:113-148`）⇒ 照抄 ⇒ P-36 翻 SAME · FR-001 加断言 · B7F3 L-3 同批销账 |
| ④ 超时执行机制 | **A**：严格照抄 —— sync + timeout ⇒ compile 时 `ValueError` 拒绝 · `Send.timeout` 落 sync ⇒ 运行期安全网 `ValueError` · 家族载体对位 · **计时强制随 B30F1**（asyncio 取消对位） | 上游有定论（文档 `:174-176,674` 逐字 + `main.py:933-936` / `_utils.py:135-137` / `_internal/_timeout.py:7-27` / `_retry.py:580-583`）⇒ 照抄；B（线程看门狗）不符自研区四类 ⇒ 宪法默认不可选（论证留档 X-03） |
| ⑤ `trace_policy` 挂钩 | 契约层加性登记 + **span payload 挂钩点实测定案**：processors 作用面 = `build_trace_payload` 的 `input_state` / `output_state` 二键（`_span_hook.py:69-107` 实测已记录）· `omit_payload` **随交付** | 上游有答案（`types.py:533-560` 语义 + `_read.py:230-245` 挂钩结构 + `:561-569` 辅助）⇒ 照抄语义；freegraph 挂钩面 = B18F1 既有 payload（只读消费 · 契约本体零改动 · 无 policy ⇒ 字节级一致） |
| ⑥ `input_schema` 收窄 | B4F1 FR-104 判据直接复用（`parse_state_schema` 通用判据 · 无特判） | 上游有答案（`state.py:1516-1524,1732-1745`）+ B4F1 已交付判据 ⇒ 照抄复用 |

**附带实测新增定案**（本轮探针 · 非候选）：

- **超时 coerce 时机**：上游在 `add_node` / `set_node_defaults` **调用时**即 coerce
  （`state.py:776` / `:334` · ≤0 ⇒ 当场 `ValueError`）· compile 期 `PregelNode` 幂等
  再 coerce（`_read.py:181`）⇒ FR-004 / FR-007 时机钉死。
- **废弃关键字处置**：上游 `DeprecatedKwargs` = **空 TypedDict**（仅类型检查器告警用 ·
  `_internal/_typing.py:49-50`）；运行期 `retry=` / `input=` ⇒ deprecation warning +
  别名映射（`state.py:762-775` 实测）⇒ FR-009 照抄该映射；**其余未知关键字** ⇒
  freegraph 显式 `TypeError`（**STRICTER** 登记 · 依据 = freegraph 既有基线「非法输入
  显式失败（更严）」COMPAT §0 + 原则 XI 失败信号可更严纪律）。
- **fan-out 导出描述符 × `TracePolicy` 交互**：两者均只作用**导出副本**（运行期对象
  不变 · I-EXPORT-6 `_project_arg` 先例同款）⇒ 同节点兼具两者时次序由差分钉死
  （Edge Cases 新增项 · 不静默择一）。

⚠️ **候选 ④ 裁决与立项提示词 P1 场景字面预期的关系**（发起者可复议）：提示词 P1
期望「单次尝试超时抛上游同款异常家族」—— 上游实测表明 **sync 节点在上游自身也不
触发超时**（compile 拒绝）⇒ 该预期的 v1 兑现路径 = **B30F1（async · 步 29）**；
本 feature 交付「归一 + 拒绝 + 家族载体 + 解析优先级」四件套（SC-003 判据）。
若发起者希望 freegraph 的 sync 节点也能触发超时（选项 B）⇒ MUST 走破例程序
（不符自研区四类 ⇒ 发起者拍板 + 偏离登记 + 规模预算重估）。

## Clarify 候选（预登记证据档 · 2026-12-12 已全部裁决 · 结论见上方 Clarifications 节）

> 本节是立项提示词 §3 的**决策点预登记证据档**：6 个候选各附**上游实测证据
> （2026-12-12 · `langgraph` 1.2.11 · `.venv` 实装复核）+ 选项 + 建议 + 影响**，
> 供 plan / 实施轮溯源。**裁决结论已落上方 Clarifications 节**（各候选小节首行
> 「✅ 裁决」为速览）—— 非静默择一：每条裁决都有本档证据支撑，发起者可逐条复议。
>
> ⚠️ **候选 ④ 的实测发现**（已裁决 = A · 复议入口见 Clarifications 节末）：上游节点
> 超时为 **async-only** —— sync 节点带 `timeout` 在 **compile 时被 `ValueError`
> 拒绝**（官方文档逐字 + 源码多重锚点 · 详见候选 ④）。

### 候选 ① · `add_node` 六关键字「接受」的归属（B29F1 vs 步 19 B6F1 边界）

✅ **裁决（2026-12-12）= A**（项目管理类 · 按发起者指示直接采推荐）：B29F1 交付含关键字接受的完整链 · 步 19 B6F1 余量核对 + 销账。

> **双向锚点（2026-12-13 · B6F1 增量轮 · tasks T064 / IF-3）**：上述「步 19 B6F1 余量核对 + 销账」**已闭环**——B6F1 侧承接登记 = `specs/b6f1-stategraph-builder/spec.md` 增量节 **§1.1 / §1.2**（六关键字 + 废弃别名 = B6F1 **FR-022** · `add_sequence` / `set_node_defaults` 两桩退役 = **FR-023 / FR-024** · 判据锚点 **D-17…D-21** 双向闭合 · X 复审 = 裁定 14 · 测试化 = `tests/facade/test_stategraph_audit.py` 24 项全绿）。

- **决策点**：COMPAT 两行交叉 —— §1 **B6F1** 行「`add_node` 6 关键字（依赖 B29F1）」
  （步 19）+ §4.1 **步 18** 行含 `set_node_defaults` / `add_sequence`。六关键字的
  **接受**（签名扩展）与**接线**（策略进入执行）各归谁？
- **实测证据**：上游 `add_node` 完整签名 = `defer` / `metadata` / `input_schema` /
  `retry_policy`（`RetryPolicy | Sequence[RetryPolicy] | None`）/ `cache_policy` /
  `error_handler` / `destinations` / `timeout`（`float | timedelta | TimeoutPolicy | None`）/
  `trace_policy` / `**kwargs: DeprecatedKwargs`（`graph/state.py:667-682`）；关键字在
  `add_node` 内即落入节点规格（`state.py:881-921` · 含 `error_handler` 隐藏节点注册
  `:866-880`）⇒ **策略引擎没有关键字入口则不可测试**。freegraph 现签名仅
  `defer` / `metadata` / `destinations`（`src/freegraph/_stategraph.py:1302-1310`）⇒
  上游形状调用在本版 `TypeError` = DIFF 能力缺口（COMPAT `StateGraph` 行在案）。
- **选项**：**A** = B29F1 交付**含关键字接受的完整链**（签名扩展 + 载体 + 执行接线
  全部在本 feature）· 步 19 B6F1 做余量接线核对 + 销账（立项提示词自带推荐）；
  **B** = B29F1 只交付引擎 + 载体 · 关键字接受与接线归步 19（COMPAT §1 行字面）⇒
  本 feature 的全部 P1 验收场景（P1×5）与 SC-007 不可测、后移。
- **建议**：**A**（策略引擎需要入口 · 否则不可测试；且步 19 行的「依赖 B29F1」措辞
  与 A 自洽）。若与 COMPAT 字面有出入 ⇒ 发起者拍板。
- **影响**：B29F1 / B6F1 范围分界；FR-009 判据措辞；COMPAT 销账注记口径（拆分而不删）。

### 候选 ② · 缓存缺省后端形态（B29F1 vs B7F2 边界）

✅ **裁决（2026-12-12）= A**（立项提示词 §2.3 / §8 明示 + 上游 `InMemoryCache` 实测定案为照抄母版）：缺省进程内后端 · 生命周期 = 每编译图实例 · X-02 落定（自研区 ②）。

- **决策点**：v1 缺省 = 进程内缓存？持久化后端与 `compile(cache=)` 注入归 B7F2。
- **实测证据**（2026-12-12 · 1.2.11）：① 上游缓存后端 = 独立 `BaseCache` 接口
  （`langgraph/cache/base/__init__.py:15` · 同包含 `cache/memory` 进程内实现与
  `cache/redis`）；② **后端必需**：仅设 `cache_policy` 而无后端时**不生效** ——
  `match_cached_writes` 在 `self.cache is None` 时直接返回 `()`
  （`pregel/_loop.py:1549-1551`）；后端注入点 = `compile(cache=)`
  （`pregel/main.py:739,775,821`）或 config `CONFIG_KEY_CACHE`（`main.py:2599-2601`）；
  ③ 缓存条目 = `(ns, key) → (writes, ttl)`（写侧 `put_writes` ⇒ `cache.set`
  `_loop.py:1613-1626` · 命中侧 `task.writes.extend(values)` + `cached=True` 发出
  `_loop.py:1552-1561` ⇒ **命中 = 不跑节点体、重放 writes**）；④ key 派生两级：
  `key_func(input)` → `xxh3_128_hexdigest(bytes)` + 命名空间
  `(CACHE_NS_WRITES, identifier(proc) or "__dynamic__", 节点名)` + ttl
  （`pregel/_algo.py:668-685` · `CacheKey` `types.py:655-663`）。
- **选项**：**A** = B29F1 内置**缺省进程内后端**（`cache_policy` 即生效 · 纯标准库
  自研 · 差分对比基准 = 上游 + 显式注入 `InMemoryCache` 同款行为）· B7F2 负责
  `compile(cache=)` 注入 + 持久化后端（立项提示词 §2.3 / §8 缺省值）；需登记：
  上游「无后端 ⇒ 不生效」vs freegraph「缺省生效」的分叉归属（三类偏离登记归类
  或 B7F2 收口方式）；**B** = 完全照抄上游（无后端 ⇒ 不生效）⇒ 本 feature 的
  「节点缓存兑现」+ SC-004 三态差分不可交付（与 COMPAT B29F1 行矛盾）。
- **建议**：**A**（与立项提示词 §8 边界一致：「本 feature 只交付策略语义 + 缺省
  进程内后端」）。
- **影响**：A4 判据可交付性；差分基准（上游侧须显式注入后端）；内部摘要算法选择
  （上游 `xxh3_128` ⇒ freegraph 零依赖先例 = `blake2b-128` 同长十六进制 · B1F1
  `Interrupt.id` DIFF 先例口径 · 摘要字节非用户可见面 ⇒ plan 核实）。

### 候选 ③ · 重试时序确定性测试策略（+ 尝试次数可观测性归属）

✅ **裁决（2026-12-12）= A + `node_attempt` 纳入本 feature**（上游有答案 ⇒ 照抄）：sleep / rng 确定性注入（注入点 = plan）；`execution_info.node_attempt` 随重试推进纳入（P-36 翻 SAME · L-3 同批销账）。

- **决策点**：退避 sleep 的注入点（测试不真等 · 生产语义不变）；`jitter` 保留上游；
  `retry_on` 默判实测。**附带子项**：尝试次数可观测性（上游
  `execution_info.node_attempt` 随重试推进）归本 feature 还是延续 B7F3 L-3 登记。
- **实测证据**：① 同步重试 = `run_with_retry`（`pregel/_retry.py:573`）：真实
  `time.sleep(sleep_time)`（`:674`）；退避 = `min(max_interval, initial_interval ×
  backoff_factor^(attempts-1))`（`:658-668` · `attempts` 只计失败 · 先 `+=1` 再判耗尽
  `:658-662`）；**jitter 怪癖 = `sleep_time = interval + random.uniform(0, 1)`**
  （**加性** 0–1 秒 · 非乘性 jitter · `:671-673` · MUST NOT「修正」）；② `retry_on`
  三形态判定 `_should_retry_on`（`:841-856`：`Sequence` ⇒ isinstance 元组 /
  `Exception` 子类 ⇒ isinstance / callable ⇒ 调用 / 其余 ⇒ `TypeError` 文案逐字
  "retry_on must be an Exception class, a list or tuple of Exception classes, or a
  callable"）；多策略 = **首中即停**（单 `RetryPolicy` 归一为 1-元组 ·
  `pregel/_read.py:190-193`）；③ `default_retry_on`（`langgraph/_internal/_retry.py:1-28`）：
  `ConnectionError` ⇒ True；httpx / requests 5xx ⇒ True（requests 无 response ⇒ True）；
  排除清单 12 类（`ValueError` / `TypeError` / `ArithmeticError` / `ImportError` /
  `LookupError` / `NameError` / `SyntaxError` / `RuntimeError` / `ReferenceError` /
  `StopIteration` / `StopAsyncIteration` / `OSError`）⇒ False；其余 ⇒ True；
  **函数顶部硬 import httpx / requests**（`:2-3`）⇒ 零依赖冲突点（偏离登记 X-01）；
  ④ 尝试次数可观测性：上游每次尝试 patch `execution_info.node_attempt = attempts+1`
  （`_retry.py:585-612` · 文档 `fault-tolerance.md:113-148`「1 on the first try, 2 on
  the first retry」+ `node_first_attempt_time` 恒定）；freegraph 现状 `node_attempt`
  常量 `1`（B7F3 L-3 登记 · COMPAT §1 B7F3 行）。
- **选项**：**A** = clock / sleep 注入点（模块级可注入 sleep 钩子或任务级 clock
  载体 · plan 定）+ jitter 的 rng 面同样可注入（差分对比**间隔序列形状**而非随机值）；
  **B** = 真等待 + 容差窗口（flaky 风险 · 慢 · 不取）。
- **建议**：**A**（立项提示词 §9「重试时序测试纪律」缺省值）。
- **影响**：测试稳定性；`node_attempt` 推进若纳入 ⇒ FR-001 验收加一条断言
  （上游同款可观测面）；若延续 L-3 ⇒ 如实登记（MUST NOT 静默略过）。

### 候选 ④ · 超时执行机制（⚠️ 本轮实测发现：上游 async-only · 已裁决 = A）

✅ **裁决（2026-12-12）= A**（上游有定论 ⇒ 照抄；B 不符自研区四类 ⇒ 宪法默认不可选）：sync 拒绝语义 + 家族载体 + 解析优先级本 feature 兑现 · coerce 时机 = 调用时 · 计时强制随 B30F1。复议入口：Clarifications 节末。

- **决策点**：超时**执行机制**与 `NodeTimeoutError` 落点；freegraph 现状（sync-only ·
  async 归 B30F1 步 29）下「超时执行」如何交付。
- **实测证据**（2026-12-12 · 1.2.11 · **本轮新发现**）：
  1. **上游超时为 async-only** —— 官方文档逐字："Node timeouts only apply to
     **async** nodes. Sync nodes with a `timeout` are rejected at compile time."
     （`harness/docs/oss/python/langgraph/fault-tolerance.md:174-176` · Limitations
     `:674` 同款）；
  2. **compile 时拒绝实现**：`Pregel.validate()` 逐节点检查 timeout ⇒
     `validate_timeout_supported`（`pregel/main.py:933-936` ·
     `pregel/_utils.py:135-137`：无 native async ⇒ 拒绝）⇒ `ValueError`，文案逐字
     "Node timeouts are only supported for async nodes because sync Python execution
     cannot be safely cancelled in-process. Node {name!r} is sync."
     （`langgraph/_internal/_timeout.py:7-11,21-27`）；
  3. **同步路径运行期安全网**：`task.timeout is not None` ⇒ `run_with_retry` 直接抛
     同款 `ValueError`（`_retry.py:580-583` · 注释逐字「`validate_timeout_supported`
     catches sync nodes at compile time; this is a runtime safety net」）⇒
     **`Send.timeout` 落到 sync 目标节点 = 运行期 `ValueError`**（compile 校验只看
     节点自身 bound runnable · Send 的 per-push timeout 不经该校验）；
  4. **async 强制机制** = asyncio 取消（`arun_with_retry` `_retry.py:691+` ·
     `_resolve_timeout` `:70` · `NodeTimeoutError` 抛点 `:496`）；`TimeoutPolicy`
     docstring 自述 "Timeouts rely on asyncio cancellation … will not be fired until
     after the event loop has been released"（`types.py:455-459`）；
  5. **`NodeTimeoutError` 家族**（`errors.py:190-230`）：字段 `node` / `timeout` /
     `run_timeout` / `idle_timeout` / `elapsed` / `kind`（`"idle"|"run"`）；
     **不继承内置 `TimeoutError`**（其为 `OSError` 子类 ⇒ 会被 `default_retry_on`
     排除）⇒ 直接继承 `Exception` ⇒ **默认可重试**（docstring 逐字 + 文档 `:81,273`）；
     idle / run 双消息模板（`:210-230`）；
  6. **组合语义**（文档 `:192,273` 逐字）：超时 ⇒ 抛 `NodeTimeoutError` +
     **清除失败尝试的 writes** + 重试策略判定；每次新尝试**时钟重置**；
  7. **`Send.timeout` 优先级**（文档 `:286-300` + `Send` docstring `types.py:720-722`
     逐字 "If omitted, the target node's timeout policy is used"）：Send 携带 >
     目标节点 `add_node` timeout；省略 ⇒ 节点策略。
- **张力点**：立项提示词 P1 超时场景期望「单次尝试超时抛上游同款异常家族」——
  但**上游自身对 sync 节点不触发超时**（直接拒绝）。freegraph v1 现状 = sync-only
  （async = B30F1 步 29 · 立项提示词 §8 明确「不做 async 策略路径」）⇒「超时执行」
  的字面范围存在两种解读。
- **选项**：
  - **A = 严格照抄上游**（原则 XI 判定顺序 1「含上游的缺陷与怪癖」）：sync 节点 +
    timeout ⇒ compile 时 `ValueError` 拒绝（文案逐字同款）；`Send.timeout` 落 sync
    目标 ⇒ 运行期安全网 `ValueError`（同款）；本 feature 交付 = 三形态归一（coerce
    已冻结）+ ≤0 ⇒ `ValueError` + **`NodeTimeoutError` / `NodeError` 异常家族载体
    对位** + **`Send.timeout` > 节点策略的解析语义** + 拒绝语义差分（上游双跑 SAME）；
    **实际计时强制**随 B30F1 async 路径落地（v1 圆满仍覆盖 · 非留 v2）。SC-003 差分
    判据 = 「归一 + 拒绝 + 家族 + 解析」四件套与上游一致。
  - **B = 线程池看门狗强制**（freegraph B12F1 已有线程并发）：sync 超时经弃用线程
    触发 `NodeTimeoutError`（线程后台续跑 · 无法安全取消 —— 上游拒绝的理由逐字就是
    "cannot be safely cancelled in-process"）⇒ **DIFF 登记**（上游 sync = 拒绝 vs
    freegraph sync = 触发）· 且偏离三类别归属需论证（①②③ 均不自然贴合 ⇒ 发起者
    拍板）。
  - **C = 混合**（A 的拒绝语义 + B 的强制面仅限部分路径）⇒ 语义分裂 · 制造新的
    「静默择一」· 不推荐。
- **建议**：**A** —— 原则 XI「上游有 ⇒ 照抄（含怪癖）」；上游的 sync 拒绝是**实测
  行为面**（非缺陷推断）；v1 圆满不受损（B30F1 在 v1 内 · 步 29）。若发起者要求
  「sync 也触发」⇒ 取 B + DIFF 登记 + 三类别归属论证。
- **影响**：FR-004 / SC-003 / A3 判据措辞；GAP-1「执行」的字面范围；是否新增线程
  看门狗机制（规模预算 ~2500 行按 A 口径）。⚠️ **本候选结论会改写 FR-004 文本**
  （已落：裁决 A ⇒ FR-004 / SC-003 / P-22 / P-26 已按此改写）。

### 候选 ⑤ · `trace_policy` 载体落点与 span 挂钩边界

✅ **裁决（2026-12-12）= 加性登记 + span payload 挂钩定案**（`build_trace_payload` 的 `input_state` / `output_state` 二键 · 实测 `_span_hook.py:69-107`）· `omit_payload` 随交付。

- **决策点**：`TracePolicy` 契约层加性登记（层数变化如实登记）+ span 记录层挂钩
  （B18F1 冻结面只读边界）。
- **实测证据**：① 上游 `TracePolicy`（`types.py:533-560` · frozen dataclass）：
  `process_inputs` / `process_outputs` 两 callable（缺省 `None`）；docstring 逐字三点
  —— "this only transforms what the node's *own* run records"（只变换节点自身 run
  的记录 · bound runnable 的子 run 与根图 run 不受影响）/ "**Not intended to redact
  secrets**"（明文非脱敏 · 指向 LangSmith `hide_inputs` / `hide_outputs` /
  `anonymizer`）/ "Each processor receives the node's **raw input/output value** (not
  a normalized kwargs dict)"（收原始输入输出值 · 非归一化 kwargs）；② 辅助函数
  `omit_payload`（`types.py:561-569` · 记录空 dict ⇒ 保留 span 与时序、丢弃载荷）；
  ③ 挂钩点 = `PregelNode.node` 组合层（`pregel/_read.py:230-245` ·
  `trace_inputs` / `trace_outputs` 进 `RunnableSeq`）⇒ 上游「run 记录」载体 =
  LangSmith 回调系；freegraph 对应面 = **B18F1 span 生产**
  （`src/freegraph/runtime/_span_hook.py` · `start_node_span` / `end_node_span` /
  `build_trace_payload`）；④ 普通函数节点无子 run（TracePolicy docstring："Plain
  function nodes are traced with `trace=False`, so they have no such child runs"）。
- **选项 / 缺省**：载体入契约层**加性登记**（B2F2 / B8F2 先例 · 契约层现 **31**
  符号 · 扩容后层数变化如实登记 · G7 机读段同批核对）；挂钩 = span 记录层对
  **该节点自身 span 记录**应用 processors（不动子 span / 根 span · **B18F1 契约本体
  零改动** · 只读边界 · FR-011 守卫先行）；**不加脱敏语义**（上游明文非 redaction ⇒
  MUST NOT 当敏感信息 masking 卖 · 立项提示词 §8）。`omit_payload` 是否随交付 =
  plan 核实（上游同包符号 · 加性）。
- **影响**：契约层符号数登记；B18F1 冻结面守卫测试（FR-011）；FR-005 判据。

### 候选 ⑥ · `input_schema` 收窄与 mapper 语义（B4F1 FR-104 承接）

✅ **裁决（2026-12-12）= B4F1 判据直接复用**（上游实测链 `state.py:1516-1524,1732-1745` 与 B4F1 FR-104 登记一致 · 无特判）。

- **决策点**：收窄复用 B4F1 FR-104 通用判据（无 schema 形态特判）+ mapper 语义实测。
- **实测证据**：① 上游收窄链：`add_node(input_schema=...)` ⇒ 节点规格
  `input_schema`（`graph/state.py:881-895`）⇒ compile 时
  `input_schema = node.input_schema if node else builder.state_schema` ⇒
  `input_channels = list(builder.schemas[input_schema])`（`state.py:1516-1518`）⇒
  `PregelNode` `channels=("__root__" if is_single_input else input_channels)`
  （`:1531-1535`）；② mapper：`_pick_mapper(state_keys, schema)`（`state.py:1732-1740`）：
  `["__root__"]` ⇒ `None`；pydantic `BaseModel` / dataclass ⇒
  `partial(_coerce_state, schema)`（= `schema(**input)` · `:1743-1745`）；其余 ⇒
  `None` ⇒ **节点入参 = 模型 / dataclass 实例**（B4F1 FR-104 已登记：C4「稀疏 dict」
  口径仅适用 TypedDict · `specs/b4f1-schema-reducer-parse/spec.md:1038-1050`）；
  ③ B4F1 增量 FR-104：接受面 = 「是类 + 有 `__annotations__`」通用判据
  （`src/freegraph/runtime/schema.py:163` `parse_state_schema`）· `__root__` 不实现
  （Q6）⇒ **直接消费 · 无需 schema 形态特判**（COMPAT B29F1 行承接注记原文在案）；
  ④ `input_schema` 同时驱动新 schema 登记（`state.py:923-925` `_add_schema`）。
- **选项 / 缺省**：直接复用 `parse_state_schema` 通用判据（立项提示词 §1-6 缺省值）；
  收窄行为 = 差分实测（上游双跑：节点只收到收窄后通道键 + mapper 形态一致）；
  B4F1 判据复用断言 = 无特判分支（行为探针 + 代码走查登记）。
- **影响**：FR-006 判据；B4F1 承接注记销账。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 节点失败自动重试（上游同款语义 · 正主场景）（Priority: P1）

作为用户，我给节点配 `retry_policy=RetryPolicy(max_attempts=3)`，节点前两次抛可重试
异常、第三次成功 ⇒ 期望它像上游一样**自动重试**（退避间隔按 `initial_interval` /
`backoff_factor` / `max_interval` 计算 · `retry_on` 判定）并最终成功，执行轨迹可观测。

**Why this priority**: 重试是发起者 v1.0 定义①「runtime 全对齐」的头部判据（行业定位
报告 `:20`「要重试」/ `:33` 差异化 = 重试 / `:109` n8n 执行内核 = 重试 / `:138`
「重试 / 补偿 / 断点续跑」）；上游官方容错文档的第一能力面；解锁错误钩子组合顺序。

**Independent Test**: 与上游同款重试图双跑对比——尝试次数 / 最终状态 / 事件可见性逐项
一致（差分场景组 D-01…D-06 · 时序测试用确定性注入 · 候选 ③）。可独立交付与验收（MVP 切片）。

**Acceptance Scenarios**:

1. **Given** 节点配 `retry_policy=RetryPolicy(max_attempts=3)` 且前两次抛
   `ConnectionError`、第三次成功，**When** invoke 运行，**Then** 节点体共执行 3 次
   （尝试计数含首次）、最终状态成功、退避间隔序列与上游一致（确定性注入下差异 == 0）。
2. **Given** 节点持续抛可重试异常且重试耗尽，**When** 运行，**Then** 尝试次数 ==
   `max_attempts` 后异常原样透传（异常类型与消息不被包装）、与上游双跑一致。
3. **Given** 节点抛排除清单异常（如 `ValueError`）且未配 `retry_on` 覆盖，**When**
   运行，**Then** 首次失败立即透传、**不消耗重试**（`_retry.py:654-655` 同款）。
4. **Given** `retry_on` 分别为异常子类 / 异常类序列 / callable 三形态，**When** 判定，
   **Then** 结果与上游 `_should_retry_on`（`_retry.py:841-856`）逐项一致；非法形态 ⇒
   `TypeError` 文案逐字。
5. **Given** `retry_policy` 为 `Sequence[RetryPolicy]` 多策略，**When** 异常发生，
   **Then** 按序**首中即停**选用策略（`_retry.py:648-656` 同款）。
6. **Given** 节点内抛 `interrupt()`（`GraphBubbleUp`）且配了重试策略，**When** 运行，
   **Then** 中断**绕过重试**直接上抛暂停图（文档 `:422-426` 逐字 + `_retry.py:632-633`）。

---

### User Story 2 - 重试耗尽后错误钩子（固定组合顺序）（Priority: P1）

作为用户，我同时配 `retry_policy` 与 `error_handler`，节点持续失败 ⇒ 期望**先重试至
耗尽**，然后 `error_handler` 才运行（上游 `fault-tolerance.md:17` 逐字顺序）；错误处理
节点**不自捕**；handler 可收 `NodeError` 失败上下文并可用 `Command` 补偿路由。

**Why this priority**: 组合顺序是上游官方文档的**逐字判词**（":17 These compose in a
fixed order … Only after retries are exhausted does the error handler run"）；补偿流
（Saga 模式）是容错能力的核心价值；MUST NOT 静默择一其它顺序。

**Independent Test**: 组合顺序双跑对比（顺序 / 次数 / 最终状态与上游一致 · D-07…D-10）。

**Acceptance Scenarios**:

1. **Given** 节点配 `retry_policy`（耗尽）+ `error_handler`，**When** 节点持续失败，
   **Then** 事件顺序 = [尝试 × max_attempts, handler 执行]（逐字对位文档 `:17`）·
   handler 收到 `NodeError(node=..., error=...)` · 与上游双跑顺序断言差异 == 0。
2. **Given** 节点**未配** `retry_policy` 只配 `error_handler`，**When** 失败，
   **Then** handler **立即**运行（文档 `:347`「or immediately if no retry policy is
   configured」同款）。
3. **Given** handler 自身抛异常，**When** 运行，**Then** 异常按「无 handler」冒泡
   （文档 `:676` 逐字）；handler 节点**不自路由**（`_runner.py:171-174`：handler 节点
   失败不再走 map）。
4. **Given** handler 配了（或经 `set_node_defaults` 继承了）`retry_policy`，**When**
   handler 失败，**Then** handler 自身**同样经过重试**（`_runner.py:303-308` +
   文档 `:553-558` 矩阵「Handlers should be retried」同款）。
5. **Given** handler 返回 `Command(update=..., goto=...)`，**When** 运行，**Then**
   补偿写入 + 路由生效（复用 B9F1 已交付 Command 语义 · 文档 `:370-414` 同款）。
6. **Given** 同一节点 `error_handler` 注册两次（或自动生成名 `__error_handler__{node}`
   冲突），**When** 构建，**Then** `ValueError`（`state.py:868-871` 同款）。

---

### User Story 3 - 节点超时（三形态归一 + 拒绝语义 + NodeTimeoutError 组合）（Priority: P1）

作为用户，我给节点配 `timeout`（`float` / `timedelta` / `TimeoutPolicy` 三形态）⇒
期望三形态归一一致（≤0 ⇒ `ValueError` 文案逐字）、超时异常家族与上游对位、超时异常
**进入重试判定**（「any exception (including NodeTimeoutError)」逐字）。执行机制 =
**候选 ④ 已裁决 A**：严格照抄上游 sync 拒绝语义 · 计时强制随 B30F1（v1 内兑现）。

**Why this priority**: 超时是上游 `langgraph>=1.2` 能力面的三支柱之一（文档 `:23`
版本线）；`TimeoutPolicy` 载体已冻结交付（B1F1）但**执行归本 feature**（GAP 登记在案）；
组合顺序判词含超时（文档 `:17`）。

**Independent Test**: 三形态入参归一 + 异常家族 + 超时×重试组合 + sync 拒绝语义的
双跑对比（D-11…D-13 · D-25）。

**Acceptance Scenarios**:

1. **Given** `timeout` 分别为 `float` / `timedelta` / `TimeoutPolicy` 三形态，
   **When** 构建，**Then** 归一结果一致（float 秒 · `TimeoutPolicy.coerce` 已冻结同款）；
   ≤0 ⇒ `ValueError`（文案 "{field} must be greater than 0" 逐字 · `types.py:439-448`）。
2. **Given** sync 节点配 `timeout`（候选 ④ 已裁决 A），**When** compile，
   **Then** `ValueError` 拒绝且文案逐字对位上游（`_internal/_timeout.py:7-11`）；
   上游双跑判词 SAME。
3. **Given** 超时触发（B30F1 async 落地后 · 本 feature 交付家族载体 + 组合语义登记），
   **When** 超时发生，**Then** 抛 `NodeTimeoutError`（六字段 `node`/`timeout`/`run_timeout`/`idle_timeout`/
   `elapsed`/`kind` · **不继承内置 `TimeoutError`** ⇒ 默认可重试）· 失败尝试的 writes
   被清除 · 下次尝试时钟重置（文档 `:192,273` 逐字）。
4. **Given** `timeout` + `retry_policy` 同施，**When** 超时发生，**Then** 超时异常进入
   重试判定（文档 `:17`「any exception (including NodeTimeoutError)」逐字）· 组合顺序
   与上游一致。

---

### User Story 4 - 节点缓存（同输入命中 · 三态）（Priority: P1）

作为用户，我给节点配 `cache_policy=CachePolicy(ttl=...)` ⇒ 期望同输入第二次执行
**命中缓存**（不重复执行节点体 · 重放 writes）、`key_func` 缺省派生语义（pickle hash）、
ttl 过期后重新执行。缺省后端 = 进程内（候选 ② 已裁决 A）。

**Why this priority**: 缓存是上游容错文档同页能力面（`set_node_defaults` 四参数之一）；
COMPAT B29F1 行七条目之一；解锁 B7F2（`compile(cache=)` 生效）。

**Independent Test**: 命中 / 未命中 / ttl 过期三态双跑对比（执行次数计数 · D-14…D-16 ·
上游侧显式注入同款进程内后端作基准）。

**Acceptance Scenarios**:

1. **Given** 节点配 `cache_policy` 且两次运行输入相同，**When** 第二次运行，
   **Then** 节点体执行次数不增（命中 · 重放 writes · `_loop.py:1552-1561` 同款）·
   最终状态与首次一致。
2. **Given** 两次运行输入不同（或自定义 `key_func` 判不同），**When** 运行，
   **Then** 未命中 ⇒ 节点体正常执行并写入缓存。
3. **Given** `ttl=N` 且缓存过期，**When** 过期后同输入再运行，**Then** 重新执行
   （执行次数 +1）。
4. **Given** 缺省 `key_func`，**When** 派生缓存键，**Then** 派生语义与上游
   `default_cache_key`（pickle protocol 5 + `_freeze` 深度 10 · `_internal/_cache.py:7-31`）
   行为一致（同输入同键 / 键序无关 / `tobytes` 面）。
5. **Given** 节点是 error handler 且只经 `set_node_defaults` 设了缺省 `cache_policy`，
   **When** 运行，**Then** 缺省缓存**不适用**于 handler 节点（`state.py:1326-1333`
   「caching an error-handler result is unsafe」逐字）。

---

### User Story 5 - `set_node_defaults` / `add_sequence` 真实实现（桩退役）（Priority: P1）

作为用户，`add_node(..., retry_policy=...)` 等**上游形状调用不再 `TypeError`**；
`add_sequence([...])` / `set_node_defaults(...)` 不再是 `NotImplementedError` 桩 ⇒
期望与上游同款语义（`set_node_defaults`：**compile 时应用** · per-node **恒优先** ·
`retry`/`timeout` 缺省含错误处理节点 · `cache`/`error_handler` 缺省**仅普通节点**；
`add_sequence`：顺序组合 · 名字推断 · 空/重名 `ValueError`）。

**Why this priority**: 两桩退役是 COMPAT 步 18 小目标本体；`StateGraph` 行能力缺口
（「仍为同名桩 ⇒ 能力缺口 · 不属更严」）的销账载体；判据只可更严。

**Independent Test**: 签名快照 + 桩退役断言（`NotImplementedError` 出现次数 == 0）+
优先级 / 缺省边界矩阵逐条双跑对比（D-17…D-22）。

**Acceptance Scenarios**:

1. **Given** `set_node_defaults(retry_policy=..., timeout=...)` 与 per-node 显式值并存，
   **When** compile，**Then** per-node 恒优先、缺省在 compile 时应用（与
   `set_node_defaults` / `add_node` 调用顺序无关 · 文档 `:468-481` 逐字）。
2. **Given** `set_node_defaults` 设缺省 `error_handler` / `cache_policy`，**When**
   compile，**Then** 适用矩阵逐行对位（文档 `:553-558`）：`retry_policy` / `timeout`
   ⇒ 全部节点**含 handler**；`error_handler` / `cache_policy` ⇒ **仅普通节点**
   （理由逐字登记：缓存 handler 结果不安全 / handler 不得自捕）。
3. **Given** `add_sequence([a, b, c])`（callable 或 `(name, node)` 元组混排），
   **When** 构建，**Then** 节点按序登记 + 顺序边 `a→b→c` + 链式返回 self；名字推断 =
   `__name__` → 类名（`state.py:124-128`）。
4. **Given** 空序列 / 序列内重名 / 与既有节点重名，**When** 构建，**Then** `ValueError`
   文案逐字对位（"Sequence requires at least one node." / "Node names must be unique: …"
   `state.py:1055-1069`）。
5. **Given** 上游形状的 `add_node` 六关键字调用，**When** 构建，**Then** 零 `TypeError`
   （候选 ① 已裁决 A）。

---

### User Story 6 - `trace_policy` trace 策略（span 记录变换）（Priority: P2）

作为用户，我给节点配 `trace_policy=TracePolicy(process_inputs=..., process_outputs=...)`
⇒ 期望**只变换该节点自身 run 的记录**（input/output 处理器 · 承接 B18F1 span 生产）·
不影响子 run 与根 run · 节点实际输入输出**不被改变**（处理器只影响记录面）。

**Why this priority**: 上游 `TracePolicy` 是节点策略六关键字之一（`types.py:533+`）；
发起者 v1.0 定义②「运行时事件流数据可导出」的记录面治理；上游明文**非脱敏用途** ⇒
MUST NOT 加戏。

**Independent Test**: span 记录内容断言 + 与上游语义对位（D-24 · 只变换自身 run 记录 ·
非脱敏显式登记）。

**Acceptance Scenarios**:

1. **Given** 节点配 `trace_policy` 且两处理器分别为「摘要」与「置空」，**When** 运行
   并导出 span，**Then** 仅该节点自身 span 的 input/output 记录被变换；根 span 与
   （将来的）子 span 不受影响；节点**实际**输入输出值不变。
2. **Given** 未配 `trace_policy`，**When** 运行，**Then** span 记录与 B18F1 既有行为
   逐字一致（零回归）。
3. **Given** 文档 / 契约措辞，**When** 核对，**Then** 「非脱敏用途」显式登记
   （上游 "Not intended to redact secrets" 逐字 · MUST NOT 当敏感信息 masking 卖）。

---

### User Story 7 - `input_schema` 每节点输入通道收窄（Priority: P2）

作为用户，我给节点配 `input_schema=SomeSchema` ⇒ 期望该节点的输入通道按 schema 收窄
（上游 `state.py:1516-1524` 同款）；**承接 B4F1 FR-104**：直接消费 `parse_state_schema`
通用判据（「是类 + 有 `__annotations__`」）· **无 schema 形态特判**；pydantic /
dataclass schema 的节点入参 = 模型实例（mapper coerce · B4F1 已登记口径）。

**Why this priority**: 六关键字之一；B4F1 增量 FR-104 承接注记的销账载体
（COMPAT B29F1 行「立项时直接消费通用判据」）。

**Independent Test**: 收窄行为双跑对比 + B4F1 判据复用断言（无特判分支 · D-23）。

**Acceptance Scenarios**:

1. **Given** 节点声明 `input_schema` 为全状态键集的子集 schema，**When** 运行，
   **Then** 节点只收到收窄后通道的键（其余键不可见）· 与上游双跑一致。
2. **Given** `input_schema` 为 pydantic / dataclass 类，**When** 运行，**Then** 节点
   入参 = 模型 / dataclass 实例（`_coerce_state` = `schema(**input)` 同款 ·
   `state.py:1743-1745` · B4F1 FR-104 口径）；TypedDict ⇒ 普通 dict。
3. **Given** 收窄实现代码，**When** 走查，**Then** 直接消费 `parse_state_schema`
   通用判据 · **无 schema 形态特判分支**（`__root__` 不实现 · B4F1 Q6 口径原样）。

---

### User Story 8 - GAP-1：`Send.timeout` fan-out 解析与执行（Priority: P2）

作为用户，我经 `Send(node, arg, timeout=...)` 派发任务 ⇒ 期望该 timeout **被兑现**
（B11F1 已携带 · 本 feature 收口 GAP-1）、且**优先于目标节点自身的 timeout 策略**
（COMPAT B29F1 行原文 + 上游文档 `:286-300`）；省略 ⇒ 目标节点策略适用。执行口径 =
**候选 ④ 已裁决 A**：sync 目标 ⇒ 运行期安全网 `ValueError` 同款；解析语义
「Send > 节点」本 feature 兑现；计时强制随 B30F1。

**Why this priority**: GAP-1 是 B11F1 导出描述符的显式登记缺口（「timeout 只携带、
不执行……执行归 B29F1」· `_fanout.py:18-21` 注记在案）；COMPAT B29F1 行原文条目；
B25F1 最终验收覆盖项（GAP-1…GAP-5）。

**Independent Test**: Send 超时解析 / 拒绝 / 优先级断言双跑对比（D-13 · D-25）。

**Acceptance Scenarios**:

1. **Given** `Send` 携带 `timeout` 且目标节点也有 `timeout`，**When** 解析生效策略，
   **Then** Send 值优先（文档 `:300` 逐字）；`Send.timeout` 省略 ⇒ 节点策略适用。
2. **Given** `Send(timeout=...)` 落 sync 目标节点（候选 ④ 已裁决 A），**When** 运行，
   **Then** 运行期安全网 `ValueError`（`_retry.py:580-583` 同款文案）· 与上游双跑一致。
3. **Given** fan-out 导出描述符（B11F1 五键 + `timeout` 键恒在），**When** 本 feature
   落地后导出，**Then** 描述符形状零变化（冻结面）· GAP-1 注记销账（拆分而不删）。

---

### Edge Cases

- **不可重试异常**（排除清单 12 类 / `retry_on` 判否）⇒ 立即透传、不消耗重试
  （`_retry.py:654-655`）；**无 retry_policy** + 异常 ⇒ 立即上抛（`:644-645`）。
- **`max_attempts` 边界**：`=1` / `≤0` ⇒ 无重试（首败即耗尽 · `:658-662` 判定式实测
  钉死）；`attempts` 只计失败（含首次的总尝试数 == `max_attempts`）。
- **jitter 怪癖逐字照抄**：`interval + random.uniform(0, 1)`（加性 · `:671-673`）——
  MUST NOT「修正」为乘性 / full jitter（上游怪癖 = 兼容性面 · 原则 XI 纪律 ②）。
- **interrupt 绕过**：节点内 `interrupt()`（`GraphBubbleUp`）⇒ 不进重试判定、不进
  error_handler、图照常暂停（文档 `:422-426` 逐字 + `_retry.py:632-633`）；resume 后
  语义按 B10F1 既有契约（节点起点重跑）。
- **handler 失败冒泡**：handler 自身抛 ⇒ 按「无 handler」冒泡（文档 `:676`）；每节点
  **至多一个** handler（文档 `:675`）；自动生成 handler 节点名冲突 ⇒ `ValueError`
  （`state.py:868-871` · 缺省 handler 节点冲突同款 `:1292-1297`）。
- **resume-safe failures**（文档 `:416-420`）：失败溯源入 checkpoint ⇒ 崩溃 / 中断后
  恢复时 handler 看到同款 `NodeError` 上下文 —— 与 checkpointer 交互逐场景实测登记
  （FR-010）。
- **超时边界**：≤0 ⇒ `ValueError`（文案逐字）；非法 `refresh_on` ⇒ `ValueError`
  （coerce 已冻结）；`run_timeout` 与 `idle_timeout` 同施 ⇒ 先触发者生效
  （文档 `:206`）；idle 时钟刷新信号面（`refresh_on="auto"` 五信号 · 文档 `:208-216`）
  在 sync-only 现状下的可观测面 = FR-010 登记项。
- **`Send.timeout` 落 sync 目标** ⇒ 运行期安全网 `ValueError`（compile 校验不覆盖
  per-push timeout · `_retry.py:580-583` 实测 · 候选 ④ 已裁决 A）。
- **fan-out 导出描述符 × `trace_policy`**：两者均只作用**导出副本**（运行期对象不变
  · I-EXPORT-6 `_project_arg` 先例同款）⇒ 同节点兼具 fan-out 导出与 trace 变换时，
  记录值与描述符 `arg` 投影的次序由差分钉死（不静默择一）。
- **用户节点体自抛 `asyncio.CancelledError`**：上游 sync 路径转 `NodeCancelledError`
  （`errors.py:168-188` · `_retry.py:637-640`）—— sync-only 现状下的对位处置 = FR-010
  实测登记项（不静默择一）。
- **缓存键面**：不可哈希输入 ⇒ `key_func` 契约承接（缺省 `_freeze` 深度 10 + 排序键 +
  `tobytes` 面 · `_internal/_cache.py:7-24`）；命名空间含节点名 + identifier ⇒ 跨节点
  不串键（`_algo.py:671-680`）；命中前提是任务**无既有 writes**（`_loop.py:1552-1556`）。
- **`retry_on` 非法形态**（非类 / 非序列 / 非 callable）⇒ `TypeError` 文案逐字
  （`_retry.py:850-856`）。
- **`default_retry_on` 的 HTTP 库依赖面**：上游硬 import httpx / requests
  （`_internal/_retry.py:2-3`）⇒ freegraph 零依赖鸭子降级（X-01 · 装库环境行为与上游
  一致 · 缺库环境不 `ImportError`）。
- **子图缺席**：`set_node_defaults`「Policies set here are **not** inherited by
  subgraphs」（`state.py:281-282` 逐字 + 文档 `:560-562`）—— 本子图缺席（B27F1）⇒
  如实登记（不假装继承、不静默略过）。
- **graceful shutdown（`RunControl` / `GraphDrained` · 文档 `:588-670`）**：上游同页
  能力 · **COMPAT B29F1 行未列** ⇒ 本 feature 不做 · 归属待核对（X-04 · MUST NOT
  静默吸收亦 MUST NOT 静默漏登）。
- **策略 × 并发（`max_concurrency`）/ streaming / time-travel 回放 / checkpoint 持久化**
  交叉矩阵：逐场景上游实测钉死并登记（FR-010 · 上游无定义处显式登记）。
- **`DeprecatedKwargs`**（`state.py:682` `**kwargs`）：freegraph 零依赖无该类型 ⇒
  未知关键字处置（`TypeError` 缺省 vs 登记承接）= plan 登记项（FR-009 · MUST NOT
  静默忽略）。
- **尝试次数可观测性**：上游 `execution_info.node_attempt` 随重试推进 +
  `node_first_attempt_time` 恒定（`_retry.py:585-612` · 文档 `:137-148`）；freegraph
  现状常量 `1`（B7F3 L-3）⇒ 候选 ③ 已裁决纳入本 feature（P-36 翻 SAME · 同批销账）。

## Upstream Parity *(mandatory — 宪法 v1.9.0 原则 XI「上游优先」)*

**Upstream version**: `langgraph` **1.2.11**（取证于 2026-12-12 · `.venv` 实装复核 ·
换版本 MUST 重新核实全部锚点）

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径 | 关系 | 理由 |
|---|---|---|---|---|---|
| P-01 | `RetryPolicy` 载体六字段缺省逐字（`initial_interval` 0.5 / `backoff_factor` 2.0 / `max_interval` 128.0 / `max_attempts` 3 / `jitter` True / `retry_on` 默判） | `types.py:418-437`（NamedTuple） | 契约层加性登记 · 同名同序同缺省同形态 | SAME | — |
| P-02 | 重试执行：尝试计数含首次（`attempts` 只计失败 · 先 `+=1` 再判 `attempts >= max_attempts`） | `pregel/_retry.py:658-662` | 任务执行层接线（plan）· 语义同款 | SAME | — |
| P-03 | 退避间隔 = `min(max_interval, initial_interval × backoff_factor^(attempts-1))` | `_retry.py:663-668` | 同款公式 | SAME | — |
| P-04 | jitter 怪癖 = **加性** `random.uniform(0, 1)` 秒 | `_retry.py:671-673` | 照抄含怪癖 · MUST NOT「修正」 | SAME | — |
| P-05 | `retry_on` 三形态判定 + 非法形态 `TypeError` 文案逐字 | `_retry.py:841-856` | 同款（含文案） | SAME | — |
| P-06 | 多策略 `Sequence[RetryPolicy]` 首中即停 + 单策略归一 1-元组 | `_retry.py:648-656` · `pregel/_read.py:190-193` | 同款 | SAME | — |
| P-07 | 不可重试 / 无策略 ⇒ 立即透传（不消耗重试 · 不包装异常） | `_retry.py:644-645,654-655` | 同款 | SAME | — |
| P-08 | `default_retry_on`：`ConnectionError` ⇒ True · httpx/requests 5xx ⇒ True（requests 无 response ⇒ True）· 排除清单 12 类 ⇒ False · 其余 ⇒ True · **函数顶部硬 import httpx/requests** | `langgraph/_internal/_retry.py:1-28` | 判定面同款；零依赖 ⇒ 鸭子降级（HTTP 分支仅装库时走 · 缺库不 `ImportError`） | DIFF | 自研区 ①（零依赖硬约束）⇒ 偏离登记 X-01；差分环境装库 ⇒ 判定面 SAME |
| P-09 | interrupt（`GraphBubbleUp`）绕过重试直接上抛 | `_retry.py:632-633` · 文档 `fault-tolerance.md:422-426` | 同款 | SAME | — |
| P-10 | `CachePolicy` 载体（`key_func` 缺省 `default_cache_key` / `ttl` 缺省 `None`） | `types.py:521-530`（frozen dataclass · Generic） | 契约层加性登记同款 | SAME | — |
| P-11 | `default_cache_key` = `pickle.dumps((_freeze(args), _freeze(kwargs)), protocol=5, fix_imports=False)` · `_freeze` 深度 10 / Mapping 排序键 / Sequence 化元组 / `tobytes` 面 | `_internal/_cache.py:7-31` | 同款（纯标准库） | SAME | — |
| P-12 | 缓存键两级派生：`key_func(input)` → `xxh3_128_hexdigest(bytes)` + 命名空间 `(CACHE_NS_WRITES, identifier(proc) or "__dynamic__", 节点名)` + ttl | `pregel/_algo.py:668-685` · `types.py:655-663`（`CacheKey`） | 可观测面（命中/未命中/ttl）同款；内部摘要字节非用户可见面 ⇒ 零依赖替代（blake2b-128 先例口径）由 plan 核实 | SAME | 摘要算法非可观测行为面（对照 B1F1 `Interrupt.id` 因用户可见 ⇒ 登 DIFF 的先例区分） |
| P-13 | 缓存执行：命中 ⇒ 不跑节点体、重放 writes（`cached=True` 发出）；写侧 `put_writes` ⇒ `cache.set((ns,key): (writes, ttl))` | `pregel/_loop.py:1549-1561,1613-1626` | 同款执行语义 | SAME | — |
| P-14 | **后端必需**：无 `BaseCache` 后端 ⇒ `cache_policy` 不生效（`match_cached_writes` 直接 `()`）；后端注入 = `compile(cache=)` / config | `main.py:739,775,821,2599-2601` · `_loop.py:1549-1551` · `cache/base/__init__.py:15`（+ `cache/memory` / `cache/redis`） | 候选 ② 已裁决 A：内置缺省进程内后端（可观测语义照抄 `InMemoryCache`）⇒ 「无后端不生效」vs「缺省生效」分叉 | DIFF | 偏离登记 X-02（自研区 ②：上游静默不生效面 ⇒ 更确定处置 · 立项提示词 §2.3/§8 明示） |
| P-15 | 错误钩子注册：`add_node(error_handler=fn)` ⇒ 隐藏节点 `__error_handler__{node}`（`is_error_handler=True`）· 名冲突 ⇒ `ValueError` | `graph/state.py:866-880` | 同款（含命名与文案） | SAME | — |
| P-16 | 错误钩子路由：`node_error_handler_map` 查表 · handler 节点**不自路由** | `pregel/_runner.py:147-174`（`_should_route_to_error_handler` `:171-174`） | 同款 | SAME | — |
| P-17 | **固定组合顺序**：任何异常（含 `NodeTimeoutError`）⇒ retry 判定 ⇒ 耗尽后 handler 才运行（无 retry_policy ⇒ 立即） | 文档 `:17` 逐字 + `:347` · `_runner.py:204-231`（`run_with_retry` 抛 ⇒ `schedule_error_handler`） | 同款 · MUST NOT 静默择一 | SAME | — |
| P-18 | `NodeError` 载体（frozen dataclass · `node` / `error`）+ **类型注解注入**（handler 签名带 `NodeError` 注解 ⇒ 注入 · 同 `runtime: Runtime` 模式） | `errors.py:148-166` · `pregel/_algo.py:1236-1238`（`CONFIG_KEY_NODE_ERROR`）· 文档 `:349-368` | 同款（注入检测机制 plan 定 · 复用 B7F3 签名检测先例） | SAME | — |
| P-19 | handler 自身经过 retry / timeout（与常规节点同款） | `_runner.py:303-308` · `state.py:1288-1291` 注释 · 文档 `:553-558` 矩阵 | 同款 | SAME | — |
| P-20 | handler 失败按「无 handler」冒泡 · 每节点至多一个 handler | 文档 `:675-676` | 同款 | SAME | — |
| P-21 | 超时三形态归一（float / timedelta / TimeoutPolicy → float 秒）· ≤0 ⇒ `ValueError` 文案 "{field} must be greater than 0" · 非法 `refresh_on` ⇒ `ValueError` | `types.py:439-448,482-513`（**调用时机** = `add_node` / `set_node_defaults` 调用时 · `state.py:776,334` 实测） | `TimeoutPolicy.coerce` **已冻结交付**（`contracts/types.py` · B1F1）· 零改写直接消费 · 时机同款 | SAME | — |
| P-22 | **sync 节点 + timeout ⇒ compile 时 `ValueError` 拒绝**（文案逐字 "Node timeouts are only supported for async nodes because sync Python execution cannot be safely cancelled in-process. Node {name!r} is sync."） | `main.py:933-936` · `pregel/_utils.py:135-137` · `_internal/_timeout.py:7-27` · 文档 `:174-176,674` | 候选 ④ 已裁决 A：照抄拒绝语义（计时强制随 B30F1） | SAME | B 方案（线程看门狗）不符自研区四类 ⇒ 未采纳（论证留档 X-03） |
| P-23 | `NodeTimeoutError` 家族：六字段（`node`/`timeout`/`run_timeout`/`idle_timeout`/`elapsed`/`kind`）· **不继承内置 `TimeoutError`**（⇒ 默认可重试）· idle/run 双消息模板 | `errors.py:190-230` · 抛点 `_retry.py:496` · 文档 `:261-273` | 家族载体对位（落点 `runtime/errors.py` 或契约层 = plan）· 计时强制归属 = B30F1（候选 ④ 已裁决 A） | SAME（载体面） | — |
| P-24 | 超时 × 重试组合：超时异常进入重试判定 · 每次尝试时钟重置 · 失败尝试 writes 清除 | 文档 `:192,273` 逐字 · `_retry.py` 循环体（`task.writes.clear()`） | 语义登记 + 差分（强制面 = B30F1 承接 · 候选 ④ 已裁决 A） | SAME | — |
| P-25 | `Send.timeout` 优先级：Send 携带 > 目标节点 `add_node` timeout · 省略 ⇒ 节点策略（docstring 逐字 "If omitted, the target node's timeout policy is used"） | `types.py:704-755`（`Send` · `:720-722` docstring）· 文档 `:286-300` | GAP-1 解析语义本 feature 兑现（`Send.timeout` 字段已冻结 · 只加解析 / 执行） | SAME | — |
| P-26 | `Send.timeout` 落 sync 目标 ⇒ 运行期安全网 `ValueError`（compile 校验只查节点自身 bound · per-push timeout 不经检） | `_retry.py:580-583`（注释逐字 "runtime safety net"） | 候选 ④ 已裁决 A：同款安全网 | SAME | — |
| P-27 | `TracePolicy` 载体：`process_inputs` / `process_outputs`（缺省 `None`）· 只变换节点自身 run 记录（子 run / 根 run 不受影响）· 收**原始输入输出值**（非归一化 kwargs）· **明文非脱敏** | `types.py:533-560`（docstring 逐字） | 契约层加性登记 · 语义照抄 · **不加脱敏语义**（MUST NOT 加戏） | SAME | — |
| P-28 | trace 挂钩点：processors 进节点自身 run 的记录组合层（`RunnableSeq(trace_inputs=, trace_outputs=)`） | `pregel/_read.py:230-245` | freegraph 挂钩 = **B18F1 span 记录层**（`runtime/_span_hook.py` · 只读边界 · 契约本体零改动） | SAME | 挂钩点映射（B18F1 承接 · 载体不同构但语义面对位） |
| P-29 | `omit_payload` 辅助（记录空 dict ⇒ 保留 span / 时序、丢载荷） | `types.py:561-569` | 是否随交付 = plan（加性） | SAME（若交付） | — |
| P-30 | `input_schema` ⇒ `input_channels` 收窄（`schemas[input_schema]` 键集 · `__root__` 单通道特例） | `graph/state.py:1516-1518,1531-1535` | B4F1 FR-104 判据复用（`parse_state_schema` 通用判据 · 无特判） | SAME | — |
| P-31 | mapper 语义：`["__root__"]` ⇒ None · pydantic/dataclass ⇒ `schema(**input)` 实例 coerce · 其余 ⇒ None | `state.py:1732-1745` | B4F1 FR-104 已登记（C4 稀疏 dict 仅 TypedDict 适用） | SAME | — |
| P-32 | `set_node_defaults`：compile 时应用 · per-node 恒优先 · 顺序无关 · 适用矩阵（retry/timeout ⇒ 全部节点含 handler · cache/error_handler ⇒ 仅普通节点）· not inherited by subgraphs | `state.py:272-335,1288-1343` · 文档 `:468-481,549-562` | 桩退役 · 语义逐字对位（含理由文案） | SAME | — |
| P-33 | `add_sequence`：顺序组合 + 顺序边 + 链式 · 名字推断（`__name__` → 类名 → `TypeError` "Unsupported node type"）· 空序列 / 重名 ⇒ `ValueError` 文案逐字 | `state.py:1032-1077` · `:124-128` | 桩退役 · 同款（含文案） | SAME | — |
| P-34 | `add_node` 完整签名（六关键字 + `**kwargs: DeprecatedKwargs`） | `state.py:667-682` | 六关键字接受（候选 ① 已裁决 A）· `DeprecatedKwargs` 处置 = 照抄实测别名映射 + 未知关键字 STRICTER（FR-009 定案） | SAME（关键字形态） | — |
| P-35 | graceful shutdown（`RunControl` / `GraphDrained` · superstep 边界协作式停机） | 文档 `:588-670` | COMPAT B29F1 行**未列** ⇒ 本 feature 不做 · 归属待核对 | DIFF | 能力边界如实登记（X-04 · B7F3 X-7 先例口径 · 非「更严」） |
| P-36 | 尝试次数可观测性：`execution_info.node_attempt` 随重试推进（1-indexed）+ `node_first_attempt_time` 恒定 | `_retry.py:585-612` · 文档 `:113-148` | 候选 ③ 已裁决纳入：`node_attempt` 随重试推进（B7F3 现状常量 `1` = L-3 缺口同批销账） | SAME | 上游有答案 ⇒ 照抄（原「DIFF（现状）」为 clarify 前历史口径） |

### 差分场景组 *(mandatory)*

| # | 场景 | 断言（节点序列 / 最终状态 / 失败与否） | 判词 |
|---|---|---|---|
| D-01 | 重试成功路径（前 2 败 `ConnectionError` 后成 · `max_attempts=3`） | 尝试次数 == 3 · 最终状态成功 · 事件序一致 | SAME |
| D-02 | 重试耗尽透传（持续失败 · 无 handler） | 尝试 == `max_attempts` · 异常类型 / 消息原样透传 · 冒泡 | SAME |
| D-03 | 退避间隔序列（确定性注入 sleep / rng） | 间隔序列 == `min(max_interval, initial × factor^n)` 夹取面 · jitter 加性面 | SAME |
| D-04 | 不可重试异常（排除清单类 · 默判） | 首败立即透传 · 零重试发生 | SAME |
| D-05 | `retry_on` 三形态（子类 / 序列 / callable）+ 非法形态 | 判定逐项一致 · 非法 ⇒ `TypeError` 文案逐字 | SAME |
| D-06 | 多策略首中即停 | 生效策略 == 序中首个 `retry_on` 命中者 | SAME |
| D-07 | 组合顺序（retry 耗尽 → handler · 含超时异常入判定） | 事件序 [尝试×N, handler] 逐字（文档 `:17`）· `NodeError` 上下文一致 | SAME |
| D-08 | handler 不自捕 + handler 失败冒泡 | handler 节点失败 ⇒ 原样冒泡（无二次路由） | SAME |
| D-09 | handler 自身重试（缺省 retry 继承） | handler 尝试次数与上游一致 | SAME |
| D-10 | interrupt 绕过（节点内 `interrupt()` + retry + handler） | 图中暂停 · 零重试 · 零 handler 调用 | SAME |
| D-11 | 超时三形态归一 + ≤0 `ValueError` | 归一结果 / 异常类型 / 文案逐字一致 | SAME |
| D-12 | sync 节点 + timeout compile 拒绝 | `ValueError` 文案逐字一致 | SAME |
| D-13 | `Send.timeout` 优先级解析（Send ≠ 节点 / 省略 ⇒ 节点） | 生效策略取值一致（文档 `:300`） | SAME |
| D-14 | 缓存三态（命中 / 未命中 / ttl 过期） | 执行次数计数逐项相等（命中 ⇒ 节点体零执行 · 重放 writes） | SAME |
| D-15 | 缓存键派生（同输入同键 / 异输入异键 / 自定义 `key_func` / 键序面 = 上游怪癖逐字：positional dict 序敏感 · kwargs / 直接冻结序无关） | 命中行为一致 | SAME |
| D-16 | 缓存 × handler 边界（缺省 cache 不适用 handler） | handler 每次执行（零缓存） | SAME |
| D-17 | `set_node_defaults` per-node 优先 + compile 时应用 + 顺序无关 | 生效策略逐项一致 | SAME |
| D-18 | `set_node_defaults` 适用矩阵（文档 `:553-558` 四行） | 矩阵逐行一致（含 handler 边界 + 理由） | SAME |
| D-19 | `add_sequence` 正常路径（callable / 元组混排 · 名字推断） | 节点名 / 顺序边 / 链式返回一致 | SAME |
| D-20 | `add_sequence` 失败信号（空 / 序列内重名 / 与既有重名） | `ValueError` 文案逐字一致 | SAME |
| D-21 | `add_node` 六关键字上游形状调用 | 零 `TypeError` · 登记形态一致 | SAME |
| D-22 | `input_schema` 收窄（子集键集 + mapper 形态：dict vs 模型实例） | 节点可见键 / 入参形态一致 | SAME |
| D-23 | `trace_policy` span 变换（仅自身记录 · 实际输入输出不变 · 根/子 span 不动） | span 记录内容一致 · 非脱敏语义一致 | SAME |
| D-24 | GAP-1 `Send.timeout` fan-out（sync 目标运行期安全网） | 失败信号 / 解析行为一致 | SAME |
| D-25 | 边缘矩阵抽样（策略 × streaming / 并发 / resume / time-travel 回放） | 逐场景与上游一致或显式登记（静默择一 == 0） | SAME |
| D-26 | 尝试次数可观测性（`execution_info.node_attempt` 逐尝试推进 + `node_first_attempt_time` 恒定） | 逐尝试值与上游一致（1-indexed） | SAME |

⇒ **落点**：`tests/differential/test_b29f1_*.py`（前缀纪律）⇒ **CI 的 Linux 全量档真跑**
（上游缺席即 skip · 沿用 B5F2 的「缺席即 skip」纪律 · 复用 `parity_probe.py` /
`driver.py` 既有 harness · B28F1 `test_b28f1_defer_parity.py` 先例）。

### 偏离登记 *(仅限三类 · 其余一律照抄)*

| # | 类别 | 被偏离的判据 | 理由 | 承接方 / 追认 |
|---|---|---|---|---|
| X-01 | 自研区 ①（零依赖硬约束） | P-08：上游 `default_retry_on` 函数顶部硬 import httpx / requests（`_internal/_retry.py:2-3` · 缺库 ⇒ `ImportError`） | freegraph 零依赖红线 ⇒ 鸭子检测降级（HTTP 5xx 分支仅装库时走 · 装库环境行为与上游一致 · 缺库环境不炸） | 本 feature 登记 · 差分环境装库（httpx 0.29.0 / requests 2.34.2 实装在案）⇒ 判定面 SAME |
| X-02 | 自研区 ②（候选 ② 已裁决 A） | P-14：上游「无 `BaseCache` 后端 ⇒ `cache_policy` **静默**不生效」vs freegraph「缺省进程内后端 ⇒ 生效」 | 上游「静默不生效」不确定面 ⇒ freegraph 更确定处置（立项提示词 §2.3 / §8 明示「缺省进程内后端」） | B7F2 `compile(cache=)` 注入落地时同批注记（拆分而不删）—— ✅ **2026-12-14 B7F2 增量已注记**：注入面落地 = `_effective_node_cache()` **两级回落**（`compile(cache=)` 注入优先 · `None` ⇒ 本 feature 缺省 `_InProcessNodeCache` · **X-02 判据逐字保持**）· 注入后端结构化契约 = `get`/`set`/`clear`（对位上游 `BaseCache` 同步面）· 零新增实例键 · 判据 = `specs/b7f2-compile/contracts/compile-contract.md` §11.2 + B7F2 注入差分 D-06/D-07 |
| X-03 | （留档 · **未启用** —— 候选 ④ 已裁决 A） | P-22 / P-26：上游 sync 拒绝 vs freegraph 线程看门狗强制触发 | B 方案不符自研区四类（上游拒绝是刻意设计而非缺陷 · 超时能力上游已有 async 实现）⇒ 宪法默认照抄 · 未采纳 | 论证留档（Clarifications 节）· 发起者复议时可重开 |
| X-04 | 能力边界（B7F3 X-7 先例口径 · 非「更严」） | P-35：graceful shutdown（`RunControl` / `GraphDrained`）上游有 · COMPAT B29F1 行未列 ⇒ 本 feature 不交付 | 如实登记 · MUST NOT 静默吸收（范围扩建）亦 MUST NOT 静默漏登（上游跟踪义务） | COMPAT 维护轮核对归属（候选：B25F1 验收覆盖 / 单列 / 并入既有 feature） |

> 三态标注一致性（原则 XI v1.12.0 补）：对照表标 DIFF 的 P-08 / P-14 / P-35 均有本表
> 对应行（X-01 / X-02 / X-04）；P-22 / P-26 / P-36 经 2026-12-12 clarify 裁决翻 SAME
> （X-03 留档未启用）；反向每条登记均有对照表对应行。

### 破冻结面的回溯修订清单 *(若有)*

**无**。本 feature 为**纯加性**交付：`TimeoutPolicy` 载体形状 / `Send.timeout` 字段 /
B7F1 循环契约 / B5F1 通道契约 / B9F1 Command 契约 / B18F1 span 契约**零改写**；
新符号（`RetryPolicy` / `CachePolicy` / `TracePolicy` 等）走契约层**加性登记**
（现 31 符号 · 扩容后层数如实登记 · B2F2 / B8F2 / B16F1 先例）。负向守卫**先行**
（FR-011 · TDD 先红）。

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001（`retry_policy` 重试引擎）**: 系统 MUST 提供 `RetryPolicy` 载体（六字段
  同名同序同缺省逐字对位上游 `types.py:418-437`：`initial_interval=0.5` /
  `backoff_factor=2.0` / `max_interval=128.0` / `max_attempts=3` / `jitter=True` /
  `retry_on=default_retry_on` · NamedTuple 形态 · 契约层加性登记）与 `default_retry_on`
  判定函数（排除清单 12 类 + `ConnectionError` ⇒ True + HTTP 5xx 面 · 零依赖鸭子降级
  = X-01）。重试执行语义 MUST 与上游实测一致（`_retry.py:573-682` 对位）：尝试计数含
  首次（`attempts` 只计失败 · `attempts >= max_attempts` ⇒ 放弃）· 退避间隔 =
  `min(max_interval, initial_interval × backoff_factor^(attempts-1))` · **jitter 加性
  `uniform(0,1)` 怪癖照抄（MUST NOT「修正」）** · `retry_on` 三形态判定 + 非法形态
  `TypeError` 文案逐字（`:841-856`）· `Sequence[RetryPolicy]` 多策略首中即停 ·
  不可重试 / 无策略异常立即透传（不消耗重试 · 不包装）· interrupt（`GraphBubbleUp`）
  绕过重试。生产退避用标准库 `time`（MUST NOT 引入 tenacity / 任何第三方重试库）·
  测试侧 sleep / rng 注入点确定性（候选 ③ 已裁决 A · 注入点 = plan）。尝试次数
  可观测性 MUST 对位上游：`execution_info.node_attempt` 随重试推进（1-indexed）+
  `node_first_attempt_time` 恒定（`_retry.py:585-612` · 候选 ③ 已裁决纳入 ·
  B7F3 L-3 缺口同批销账）。**验收**：D-01…D-06 · D-26 / SC-001 / A1。

- **FR-002（`cache_policy` 节点缓存）**: 系统 MUST 提供 `CachePolicy` 载体（`key_func`
  缺省 `default_cache_key` / `ttl` 缺省 `None` · 对位上游 `types.py:521-530`）+ 缺省键
  派生语义（pickle protocol 5 + `_freeze` 深度 10 / 排序键 / `tobytes` 面 ·
  `_internal/_cache.py:7-31` 同款；⚠️ 怪癖实测（2026-12-12 双跑逐字节一致）：
  `_freeze` 的 `isinstance(obj, Hashable)` 为**类级**判定 ⇒ positional dict 不排序键
  （序敏感）· kwargs / 直接冻结走 Mapping 排序分支 —— 逐字照抄 MUST NOT「修正」；
  实际管道输入键序 = 通道映射序（确定性）⇒「同输入同键」成立）。缓存执行语义 MUST 与上游实测一致：同输入命中 ⇒
  **节点体零执行、重放 writes**（`_loop.py:1552-1561` 同款）· 未命中 ⇒ 执行 + 写入 ·
  ttl 过期 ⇒ 重新执行。缺省后端 = **纯进程内**（候选 ② 已裁决 A：可观测语义照抄
  上游 `InMemoryCache` —— 线程安全 / get 惰性过期即删 / `ttl=None` 永不过期 /
  `clear(namespaces)` 面 · 生命周期 = **每编译图实例**（多会话隔离原则承接）·
  持久化后端与 `compile(cache=)` 注入归 B7F2）。缓存键命名空间含节点名 + identifier
  （跨节点不串键 · `_algo.py:668-685` 对位 · 内部摘要算法零依赖替代 = plan）。
  **验收**：D-14…D-16 / SC-004 / A4。

- **FR-003（`error_handler` 错误钩子）**: 系统 MUST 提供错误处理节点注册（上游同款
  隐藏节点 `__error_handler__{node}` · `is_error_handler` 标志 · 名冲突 `ValueError`
  `state.py:866-880`）与路由（`node_error_handler_map` 查表 · **handler 节点不自路由**
  `_runner.py:171-174` · handler 失败按「无 handler」冒泡 · 每节点至多一个 handler）。
  `NodeError` 载体（`node` / `error` 两字段 · frozen · `errors.py:148-166`）+ **类型
  注解注入**（handler 签名带 `NodeError` 注解 ⇒ 注入 · 同 `runtime: Runtime` 模式 ·
  `_algo.py:1236-1238` 对位 · 落点 plan）。**固定组合顺序 MUST 逐字对位
  `fault-tolerance.md:17`**：「节点尝试抛出**任何**异常（**含超时**的 `NodeTimeoutError`）
  ⇒ `retry_policy` 决定是否重试 ⇒ **重试耗尽后** `error_handler` 才运行」（无 retry
  ⇒ 立即 · `:347`）—— MUST NOT 静默择一其它顺序。handler 可返回 `Command`（update +
  goto · 复用 B9F1 已交付语义）· handler 自身经过 retry / timeout（P-19）。
  **验收**：D-07…D-10 / SC-002 / A2。

- **FR-004（`timeout` 执行 + GAP-1 · 候选 ④ 已裁决 A）**: 节点 `timeout` 三形态
  （`float` / `timedelta` / `TimeoutPolicy`）归一 MUST 对位上游（≤0 ⇒ `ValueError`
  文案逐字 · `types.py:439-448` · coerce 载体**已冻结零改写**直接消费）。
  `NodeTimeoutError` 异常家族 MUST 对位（六字段 `node`/`timeout`/`run_timeout`/
  `idle_timeout`/`elapsed`/`kind` · **不继承内置 `TimeoutError`** ⇒ 默认可重试 ·
  `errors.py:190-230` · 落点 `runtime/errors.py` 或契约层 = plan）。超时异常 MUST
  进入重试判定（组合顺序「any exception (including NodeTimeoutError)」逐字 · 失败尝试
  writes 清除 + 重试时钟重置 = 文档 `:192,273`）。**sync 拒绝语义（候选 ④ 已裁决 A ·
  照抄）**：sync 节点 + timeout ⇒ compile 时 `ValueError` 文案逐字
  （`_internal/_timeout.py:7-27`）；`Send.timeout` 落 sync 目标 ⇒ 运行期安全网同款
  `ValueError`（`_retry.py:580-583`）；**coerce 时机 = `add_node` /
  `set_node_defaults` 调用时**（`state.py:776,334` 实测 · ≤0 当场 `ValueError` ·
  compile 期 `PregelNode` 幂等再 coerce `_read.py:181`）。**GAP-1**：`Send.timeout`
  fan-out 解析语义 MUST 兑现且**优先于目标节点策略**（省略 ⇒ 节点策略 · 文档 `:300`
  逐字 · COMPAT 行原文）；**计时强制（asyncio 取消对位）= B30F1 承接**（v1 内兑现 ·
  非留 v2）。**验收**：D-11…D-13 / D-24 / SC-003 / A3。

- **FR-005（`trace_policy` trace 策略）**: 系统 MUST 提供 `TracePolicy` 载体
  （`process_inputs` / `process_outputs` 缺省 `None` · 契约层加性登记 · 层数如实登记）·
  语义照抄上游（`types.py:533-560`）：**只变换节点自身 run 的记录**（不影响子 run 与
  根 run）· 处理器收**原始输入输出值**（非归一化 kwargs）· 节点**实际**输入输出不被
  改变 · **明文非脱敏用途显式登记**（"Not intended to redact secrets" 逐字 · MUST NOT
  加脱敏 / masking 语义）。挂钩 = B18F1 span 记录层（`runtime/_span_hook.py` · 只读
  边界 · **B18F1 契约本体零改动**）—— 候选 ⑤ 已裁决定案：processors 作用面 =
  `build_trace_payload` 的 `input_state` / `output_state` 二键（`:69-107` 实测已记录）·
  只变换**记录值**（运行期实值不变 · 无 `trace_policy` ⇒ 与 B18F1 既有行为字节级一致
  · payload 键集不变 = 冻结面守卫）。`omit_payload` 辅助 = **随交付**（上游同包符号
  `types.py:561-569` · 加性 · 落点 plan）。**验收**：D-23 / SC-008 / A6。

- **FR-006（`input_schema` 输入通道收窄）**: 每节点输入通道收窄 MUST 直接消费
  `parse_state_schema` 通用判据（B4F1 FR-104 承接 · 「是类 + 有 `__annotations__`」·
  **无 schema 形态特判** · `__root__` 不实现 = B4F1 Q6 口径原样）。行为 MUST 对位上游
  `state.py:1516-1524` 实测：节点只收到 `schemas[input_schema]` 键集的通道；mapper
  语义对位 `_pick_mapper`（`:1732-1745`：pydantic / dataclass ⇒ `schema(**input)`
  实例 · TypedDict ⇒ dict · `__root__` ⇒ 单通道）；新 schema 登记链对位
  `state.py:923-925`。**验收**：D-22 + B4F1 判据复用断言（无特判分支）/ SC-008 / A6。

- **FR-007（`set_node_defaults` 真实实现）**: 桩退役（`NotImplementedError` 计数 == 0）
  ⇒ 语义逐字对位上游 `state.py:272-335,1288-1343`：**compile 时应用**（与
  `add_node` 调用顺序无关 · 文档 `:470` 逐字）· per-node 值**恒优先** · 适用矩阵
  （文档 `:553-558` 逐行）：`retry_policy` / `timeout` 缺省**适用于全部节点含错误处理
  节点** · `cache_policy` / `error_handler` 缺省**仅适用普通节点**（理由逐字登记：
  「缓存错误处理节点的结果不安全」「处理器不得自捕」· `state.py:1288-1291,1326-1333`
  注释同款）· 四关键字（`retry_policy` / `cache_policy` / `error_handler` / `timeout`
  三形态归一 · **调用时 coerce** · `state.py:334` 实测）· 链式返回 self · 「not inherited by subgraphs」（`state.py:281-282`
  逐字 · B27F1 缺席下如实登记）。判据只可更严。**验收**：D-17, D-18 / SC-005 / A5。

- **FR-008（`add_sequence` 真实实现）**: 桩退役 ⇒ 顺序组合（`StateNode` 或
  `(name, StateNode)` 元组混排 · 按序 `add_node` + 顺序边 · 链式返回 self）· 名字推断
  （`__name__` → 类名 → `TypeError` "Unsupported node type" · `state.py:124-128`）·
  空序列 ⇒ `ValueError`（"Sequence requires at least one node." 逐字）· 重名（含序列内
  与既有节点冲突）⇒ `ValueError`（"Node names must be unique: …" 文案逐字
  `state.py:1064-1069`）。判据只可更严。**验收**：D-19, D-20 / SC-006 / A5。

- **FR-009（`add_node` 六关键字接受 · 边界 = 候选 ① 已裁决 A）**: `add_node` 签名扩展至上游形状
  （`input_schema` / `retry_policy` / `cache_policy` / `error_handler` / `timeout` /
  `trace_policy` 六关键字 · 既有 `defer` / `metadata` / `destinations` 保留 · 关键字
  形态逐字对位 `state.py:667-682`）⇒ 上游形状调用**零 `TypeError`**。`error_handler`
  关键字联动 FR-003 隐藏节点注册。`**kwargs: DeprecatedKwargs` 处置（clarify 轮实测
  定案）：上游 `DeprecatedKwargs` = 空 TypedDict（仅类型检查器告警用 ·
  `_internal/_typing.py:49-50`）；运行期 `retry=` / `input=` ⇒ deprecation warning +
  别名映射到 `retry_policy` / `input_schema`（`state.py:762-775` 实测）⇒ **照抄该映射**
  （warning 类别命名 = plan）；其余未知关键字 ⇒ freegraph 显式 `TypeError`
  （**STRICTER** 登记 · 依据 = freegraph 既有基线「非法输入显式失败（更严）」+
  原则 XI 失败信号可更严纪律 · MUST NOT 静默忽略）。与步 19 B6F1 的边界 = 候选 ①
  （已裁决：本 feature 交付含关键字接受的完整链 · 步 19 余量核对 + 销账）。
  **验收**：D-21 / SC-007 / A5。

- **FR-010（边缘语义钉死）**: 策略 × interrupt / resume / time-travel 回放 / streaming /
  并发（`max_concurrency`）/ checkpointer 持久化（resume-safe failures · 文档 `:416-420`）/
  子图缺席（B27F1）逐场景**上游实测**钉死并登记于契约文档；上游无定义处**显式登记**
  （MUST NOT 静默择一）。附带登记项：graceful shutdown 归属核对（X-04）·
  用户节点体自抛 `asyncio.CancelledError` 的对位处置（上游 `NodeCancelledError` 转换 ·
  `_retry.py:637-640`）· `node_attempt` 可观测性（候选 ③ 已裁决：纳入 FR-001）。**验收**：边缘矩阵
  登记表 + D-25 / SC-008。

- **FR-011（冻结面负向守卫）**: §2.3 冻结面清单逐项不变 —— `TimeoutPolicy` 载体形状 /
  `Send.timeout` 字段 / B7F1 循环契约（轮次原子性）/ B5F1 通道契约 / B9F1 Command
  契约 / B18F1 span 契约 / `runtime.__all__`（现 32）与契约层清单（现 31）—— 新符号
  **只加性**登记（层数变化如实登记 · G7 机读段同批核对 · B2F2 / B8F2 / B16F1 先例）·
  负向守卫测试**先行于实现落地**（TDD 先红）。**验收**：守卫全绿 + 全量回归零回退 /
  SC-009 / A7。

- **FR-012（文档与验收登记）**: COMPAT B29F1 行 / 步 18 销账注记 + `StateGraph` 行
  能力缺口销账（六关键字 + 两桩）+ B6F1 行余量注记（按候选 ① 结论 · **拆分而不删**）+
  功能域对照 A 行同步；`harness/verification/B29F1/`（`acceptance.py` 一键验收 +
  `manual-verification.md` 五段式 + fake 轮转录）；对接文档无新增（节点策略非第三方
  对接面）；`THIRD_PARTY_NOTICES` 不变。**验收**：A7 + 证据门禁（manual-verification
  五段式）。

### Key Entities

- **`RetryPolicy`**（载体 · NamedTuple）：六字段（`initial_interval` / `backoff_factor` /
  `max_interval` / `max_attempts` / `jitter` / `retry_on`）· 单策略或策略序列挂载于节点。
- **`default_retry_on`**（判定函数）：排除清单 12 类 + `ConnectionError` / HTTP 5xx
  特判 · `retry_on` 的缺省值。
- **`CachePolicy`**（载体）：`key_func`（缺省 `default_cache_key`）+ `ttl`；缓存条目 =
  （命名空间, 键）→（writes, ttl）；**缺省进程内后端**（候选 ② 已裁决 A · 可观测语义照抄上游 `InMemoryCache`）。
- **`NodeError`**（载体 · frozen）：`node` + `error` · handler 的类型注解注入参数。
- **错误处理隐藏节点**（`is_error_handler` 节点规格 + `error_handler_node` 映射）：
  `__error_handler__{node}` 自动生成 · 不自路由 · 吃 retry / timeout 缺省、不吃
  cache / handler 缺省。
- **`TimeoutPolicy`**（载体 · **已冻结** · B1F1）：`run_timeout` / `idle_timeout` /
  `refresh_on` + `coerce` 归一 —— 本 feature 零改写、只加执行面。
- **`NodeTimeoutError`**（异常家族 · 落点 plan）：六字段 + 不继承内置 `TimeoutError`
  的怪癖（默认可重试）。
- **`TracePolicy`**（载体）：`process_inputs` / `process_outputs` · 只作用于节点自身
  span 记录 · 非脱敏用途。
- **`Send.timeout`**（字段 · **已冻结** · B11F1）：本 feature 只加**解析**（优先于节点
  策略）与拒绝语义（候选 ④ 已裁决 A · 计时强制归 B30F1 承接）。
- **策略聚合载体 / 节点规格策略字段**（形态 = 原则 XII 决策 · 留 plan）：`add_node`
  六关键字的落点形状与执行层接线（`_run_round` / `_execute_node_pure` 一族 · MUST NOT
  破 B7F1 循环契约与轮次原子性）。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 重试语义与上游双跑对比——尝试次数 / 最终状态 / 事件序列逐项一致
  （差异 == 0 · 确定性注入下 · D-01…D-06 · D-26）。
- **SC-002**: 组合顺序（异常→重试→error_handler）与上游逐字一致（顺序 / 次数 / 最终
  状态断言 == 0 差异 · 文档 `:17` 判词 · D-07…D-10）。
- **SC-003**: 超时三形态归一 + 异常家族 + 超时×重试组合与上游一致（候选 ④ 已裁决 A：
  「归一 + 拒绝 + 家族 + 解析」四件套一致 · 计时强制登记 B30F1 承接 ·
  D-11…D-13 / D-24）。
- **SC-004**: 缓存命中 / 未命中 / ttl 三态与上游一致（执行次数计数相等 · 上游侧显式
  注入同款进程内后端作基准 · D-14…D-16）。
- **SC-005**: `set_node_defaults` 优先级与缺省边界逐条与上游一致（含 handler 边界
  矩阵四行 · D-17, D-18）。
- **SC-006**: `add_sequence` 语义与上游一致（含失败信号文案逐字 · D-19, D-20）。
- **SC-007**: 上游形状 `add_node` 调用零 `TypeError` + 桩退役（两方法
  `NotImplementedError` 出现次数 == 0 · D-21）。
- **SC-008**: `trace_policy` / `input_schema` / GAP-1 逐场景与上游一致或**显式登记**
  （静默择一 == 0 · D-22, D-23, D-24, D-25）。
- **SC-009**: 冻结面负向守卫全绿（FR-011 逐项）+ 全量回归零回退 + 一键验收全过 +
  差分纪律照旧（上游缺席 ⇒ skip）。
- **SC-010**: 零依赖变化（`dependencies == []` · 声明 diff == 0 ·
  `THIRD_PARTY_NOTICES` 不变）· 新符号只加性登记（层数如实）· 零出站（G28 绿）·
  零 env。

**验收判据映射**（= COMPAT §2 B29F1 行小目标 · 逐条可判定）：

| # | 判据 | 判定方式 |
|---|---|---|
| A1 | 重试引擎兑现 | SC-001 差分（尝试次数 / 退避 / `retry_on`） |
| A2 | 错误钩子 + 固定组合顺序 | SC-002 差分（顺序逐字） |
| A3 | 超时执行 + GAP-1 | SC-003 + Send 超时优先级差分（候选 ④ 已裁决 A） |
| A4 | 节点缓存兑现 | SC-004 差分（三态） |
| A5 | `set_node_defaults` / `add_sequence` 真实实现 | SC-005 / SC-006 / SC-007 |
| A6 | `trace_policy` / `input_schema` | SC-008（逐场景或显式登记） |
| A7 | 冻结面 + 回归 + 门禁 | SC-009 / SC-010 |

## Assumptions

**目标用户与基线**

- 目标用户 = 从上游 `langgraph` 迁移的用户 / 维护上游形状图的用户：上游形状调用
  MUST NOT `TypeError`、上游形状语义 MUST NOT 分叉（原则 XI · SAME 主调）。
- 已交付基线全部在案：B4F1（`parse_state_schema` 通用判据 · FR-104）· B18F1（span
  生产 · `_span_hook.py`）· B1F1 / B11F1（`TimeoutPolicy` 载体 + `Send.timeout` 携带 +
  GAP-1 登记）· B6F1（构建器本体 · 两桩现状）· B7F1 / B12F1（循环 + 并发 · 执行路径
  所在）· B9F1（Command · handler 路由复用）· B28F1（步 16 ✅ · 串行序在案）。

**环境（取证与差分）**

- 差分取证环境：`.venv` 实装 `langgraph` **1.2.11**（2026-12-12 复核）·
  `langchain-core` 1.8.4 口径沿用 COMPAT「证据与来源」节。
- 差分环境已装 httpx 0.29.0 / requests 2.34.2（上游 `default_retry_on` 硬依赖面 ·
  实测在案）⇒ X-01 的「装库环境判定面 SAME」可差分验证；**freegraph 本体仍零依赖**
  （X-01 鸭子降级只影响缺库环境）。
- 上游缺席 ⇒ 差分 skip（既有纪律 · MUST NOT 把 skip 当通过计入 SC 计数口径之外的
  绿色）。

**Clarify 候选裁决结果**（2026-12-12 · 全部落定 · 零提问 · 依据见 Clarifications 节 ·
证据档见「Clarify 候选」节 · 发起者可逐条复议）

- 候选 ① = **A**：B29F1 交付含六关键字接受的完整链 · 步 19 B6F1 余量核对 + 销账
  （项目管理类 · 按发起者指示采推荐）。
- 候选 ② = **A**：缺省进程内缓存后端（可观测语义照抄上游 `InMemoryCache` · 生命周期
  = 每编译图实例）· `compile(cache=)` 注入与持久化后端归 B7F2 · X-02 已落定。
- 候选 ③ = **A**：sleep / rng 确定性注入（生产语义不变 · 注入点 = plan）· jitter
  保留上游；`node_attempt` 推进**纳入本 feature**（P-36 翻 SAME · L-3 同批销账）。
- 候选 ④ = **A**：严格照抄上游 sync 拒绝语义 + 家族载体 + 解析优先级 · coerce 时机 =
  `add_node` / `set_node_defaults` 调用时 · 计时强制随 B30F1（v1 内兑现 · 非留 v2）。
- 候选 ⑤ = 契约层加性登记（层数如实）+ span payload（`input_state` / `output_state`）
  挂钩定案 · `omit_payload` 随交付 · 不加脱敏语义。
- 候选 ⑥ = B4F1 FR-104 判据直接复用 · 无 schema 形态特判。

**边界（本 feature 明确不做 · 立项提示词 §8）**

- **不做** async 策略路径（`ainvoke` 侧 · **B30F1** 步 29）。
- **不做** 持久化缓存后端与 `compile(cache=...)` 注入生效（**B7F2** 步 21）。
- **不做** 子图相关（**B27F1** · 「not inherited by subgraphs」缺席下如实登记）。
- **不做** 敏感信息脱敏（上游 `TracePolicy` 明文非 redaction · MUST NOT 加戏）。
- **不做** graceful shutdown（`RunControl` / `GraphDrained` · COMPAT B29F1 行未列 ·
  X-04 归属待核对 —— 不静默吸收亦不静默漏登）。
- **不引入**任何第三方重试 / 缓存库（零依赖红线 · 标准库 `time` / `pickle` /
  `hashlib` 等）。
- **不动** B7F1 循环契约本体 / B18F1 span 契约本体 / `TimeoutPolicy` 载体形状 /
  `Send` 载体形状（FR-011 守卫先行）。
- **不新增**默认端点 / env 读取 / 任何默认出站（G28 绿）。

**规模与命名**

- 规模建议 ~2500 行（实现 ~900 / 测试 ~1200 / 文档与示例 ~400）· 5–7 人日（建议值 ·
  立项核实）；MUST NOT 削减判据换行数；候选 ④=B 口径则预算重估。
- 命名：spec 目录 `specs/b29f1-node-policies/` · 差分 / 测试文件前缀
  `tests/differential/test_b29f1_*` · 验收 `harness/verification/B29F1/`。
- 新符号落点（契约层 vs `runtime/errors.py` · 策略聚合载体形态 · sleep 注入点 ·
  warning 类别命名）= **plan 决策**（原则 XII · 本 spec 只钉行为面与判据）。
