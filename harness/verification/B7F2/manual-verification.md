# B7F2 · `compile()` → `CompiledGraph` · 人工验证记录

**Feature**: `specs/b7f2-compile/` · **日期**: 2026-11-16
**上游**: `langgraph 1.2.11`（开发 / 测试侧差分依赖；不在发行面）

---

## 1. 环境

| 项 | 值 |
|---|---|
| Python | **3.11.16**（`.venv/bin/python`） |
| 平台 | Linux（CPython 3.11.16） |
| freegraph | 源码树（`PYTHONPATH=src`） |
| 上游差分依赖 | `langgraph 1.2.11`（`.venv` 实际安装版本） |
| 第三方运行时依赖 | **零**（`dependencies = []`） |

---

## 2. 步骤（可复制命令）

```bash
# ① 全量 pytest（含 B7F2 新增 facade / differential 用例）
.venv/bin/python -m pytest -q

# ② B7F2 一键验收（A1–A3 / 3 类错误 / 6 静态断点 / 注入项 / 快照 / 冻结字段 / 零调用）
.venv/bin/python harness/verification/B7F2/acceptance.py

# ③ compile-only 差分（D-75…D-91）
.venv/bin/python -m pytest tests/differential/test_parity_probe.py -q -k compile

# ④ 上游取证脚本（E-25…E-55 · 上游缺席即干净跳过）
.venv/bin/python harness/verification/B7F2/probe_upstream.py

# ⑤ 验收脚本退出码（compile 已交付、invoke 未就绪 ⇒ A3 通过后仍 rc=2）
PYTHONPATH=src .venv/bin/python harness/demo/graph_core.py; echo "rc=$?"

# ⑥ 受影响门禁
.venv/bin/python harness/scripts/gates/gate_G21_dependencies.py --project pyproject.toml
.venv/bin/python harness/scripts/gates/gate_G23_licenses.py
.venv/bin/python harness/scripts/gates/gate_G24_config_layer.py
.venv/bin/python harness/scripts/gates/gate_G25_import_graph.py --root .
.venv/bin/python harness/scripts/gates/gate_G26_network_static.py
.venv/bin/python harness/scripts/gates/gate_G27_zero_egress.py
.venv/bin/python harness/scripts/gates/gate_G29_contract_carrier.py
.venv/bin/python harness/scripts/gates/gate_G30_attribution.py --root .
```

---

## 3. 实际输出

### 3.1 全量 pytest

```text
1421 passed, 4 skipped in 78.72s
```

（基线 1323 passed / 4 skipped ⇒ B7F2 新增 **98** 条用例。）

### 3.2 B7F2 一键验收

```text
共 33 项断言 · 失败 0 项
结论：PASS（B7F2 编译期判据全部满足）
```

### 3.3 compile-only 差分

```text
1 passed, 15 deselected          # -k compile
28 passed                        # tests/differential 全量
```

D-75…D-91 判词与 `specs/b7f2-compile/contracts/upstream-parity.md` §3.2 逐条一致：

- **SAME**：D-75 / D-76 / D-79 / D-80 / D-81 / D-83 / D-84 / D-85 / D-86 / D-87 / D-88 / D-89 / D-91
- **STRICTER**：D-82（裸空串断点）
- **DIFF**：D-77（checkpointer 类型校验 · X-4）/ D-78（store 警告 · X-3）/ D-90（改图提示 · X-5）

### 3.4 上游取证脚本

```text
langgraph 1.2.11
E-25: [...]
...
E-55: 'my-graph'
```

（逐条结果以本机实际运行输出为准；`langgraph` 缺席时脚本打印 `[SKIP]` 并退出 0。）

### 3.5 `graph_core.py` 退出码

```text
[A3 图构建与编译 · C9 / C10]
  ✔ C9 START 常量值
  ✔ C9 END 常量值
  ✔ C10 compile() 无参可调用
  ✔ C10 编译产物具备 invoke()
  ✔ C10 编译产物具备 stream()
  ✔ C10 compile(checkpointer=, store=) 关键字被接受
[环境未就绪] invoke() 仍为桩（执行属 B7F3）
rc=2
```

⚠️ **口径**：`compile()` 已交付 ⇒ A3 **真跑通过**；`invoke()` 归 B7F3 ⇒ A3 之后以
**退出码 2** 结束（**不是 FAIL**）。**MUST NOT** 把守卫改成「6 方法能力面 ⇒ 已就绪」。

### 3.6 门禁

| 门禁 | 结果 |
|---|---|
| G14 门面零实现体 / G17 import·env·IO / G19 兼容矩阵 / G20 署名头（**pytest 载体**） | ✅ 全绿（随 `pytest -q`） |
| G21 依赖闭包黑名单 | ✅ PASS |
| G23 许可证白名单 | ✅ PASS（被检查包数 = 0） |
| G24 配置层（零环境变量读取） | ✅ PASS |
| G25 导入图单向（ARCH-1） | ✅ PASS |
| G26 网络静态扫描 | ✅ PASS |
| G27 零出站动态断言 | ✅ PASS（框架出站 = 0） |
| G29 契约门禁载体（`target.py` diff / C4·C8 挂载点 / 验收脚本退出码） | ✅ PASS |
| G30 全仓署名头 + 第三方品牌资产 | ⚠️ **8 条违规，均为 B7F2 之前已存在的 tracked 文件**（`harness/demo/target.py` 的具名例外逻辑、`harness/reports/Q7-*.md` 与 `specs/b3f1-*/architecture-gates.md` 中的上游 Approved copy 指纹）；**B7F2 未新增违规**，详见 §5 |

**CI 实跑**（GitHub Actions）：run **43810829179** · **7/7 作业全绿** ——
`ubuntu-24.04`（3.11 / 3.14）· `ubuntu-24.04-arm`（3.11）· `windows-2025`（3.11 / 3.14）·
`macos-15`（3.11 / 3.14）⇒
<https://github.com/yangjiacheng1996/freegraph/actions/runs/43810829179>

---

## 4. 结论（逐条对照验收判据）

| SC | 判据 | 结果 |
|---|---|---|
| SC-001 | `compile()` 无参返回非空产物；`graph_core` A3 通过后 rc=2 | ✅ |
| SC-002 | `checkpointer=None, store=None` 被接受；注入对象身份可读 | ✅ |
| SC-003 | 3 类核心错误各一例，`ValueError` 且消息点名 | ✅ |
| SC-004 | 6 个能力面方法全部存在；零 `AttributeError` | ✅ |
| SC-005 | 编译期零用户函数调用 / 零 env / 零出站 | ✅ |
| SC-006 | CV-14 项 + NV-7 项（C-07/C-08 正向覆盖） | ✅ |
| SC-007 | 静态断点 6 形态；元素级/裸字符串逐字同款 | ✅ |
| SC-008 | 单源 END 过滤 / 多源 V-16 / `__parent__` / 6 方法异常 | ✅ |
| SC-009 | 适配正确性（END 过滤后）+ 顺序与确定性 | ✅ |
| SC-010 | 冻结字段名 + 条件边 5 键形状 + `GraphSpec.conditional_edges` 恒空 | ✅ |
| SC-011 | 通道零残留 + 两映射独立 | ✅ |
| SC-012 | 快照隔离 + 两次编译结构等价 | ✅ |
| SC-013 | 门面 7 符号不变；API 快照逐字节不变 | ✅ |
| SC-014 | 最小图可编译；`target.py` diff 为空 | ✅ |
| SC-015 | 6 关键字可读 + store 恰好 1 条 warning + README 写明边界 | ✅ |
| SC-016 | 差分 D-75…D-91 判词逐条一致 | ✅ |

### 来源覆盖

- **上游实测 E-25…E-55**：`harness/verification/B7F2/probe_upstream.py`（可复现）。
- **差分 D-75…D-91**：`tests/differential/parity_probe.py` 的 `_run_compile_scenarios()`。
- **偏离登记**：X-1…X-12；本 feature 追认 **X-9**（`debug` 硬编码 `False` · 零环境变量）、
  **X-11**（断点属性暴露归一化元组）、**X-12**（`transformers` 与上游 `stream_transformers`
  的命名差异）。
- **证据锚点**：`langgraph 1.2.11` 的 `graph/state.py` / `pregel/main.py`（见 spec 的
  Upstream Parity 与 `contracts/upstream-parity.md`）。

---

## 5. 遗留问题

1. **EV-1a / EV-1b / EV-1c**（门禁 3 / 4 / 5 的端到端部分）在本 feature **物理不可达成**：
   需要 `invoke()` / 路由 / 图导出 / PNG 渲染 ⇒ 具名承接 **B7F3 / B8F1 / B22F1 / B23F1 / B25F1**；
   本 feature **不写永久红 CI**。人工记录按 plan 的 EV-1a/b/c 口径留档，待发起者一次追认。
2. **G22「场景②」运行期断言**未点亮；由 **B7F3** 承接（B3F1 裁定 22）。
3. **G30 的 8 条违规为既有问题**（B7F2 之前已存在的 tracked 文档 / 具名例外逻辑），
   属 B3F1 门禁自身的后续修正范围；B7F2 未新增违规。
4. **`invoke()` / `stream()` / `get_graph()` / 条件边求值 / checkpointer 行为 / store 行为 /
   节点别名语义**均不在本 feature 范围（各自归属 feature 见 spec 的 Out of Scope）。
5. **本机仅 CPython 3.11.16 一档**；3.13 / 3.14 / macOS / Windows / arm64 多档实测未执行，
   沿用 CI 矩阵覆盖。

---

## 6. 质量门禁分阶段落地登记（EV-1）

| # | 被偏离的门禁部分 | 不可达成根因 | 承接方 / 里程碑 | 本 feature 的替代判据 |
|---|---|---|---|---|
| **EV-1a** | 门禁 3 的「`target.py` 原样可跑」 | 需要 `invoke()` / 路由 / 图导出 | **B7F3 / B8F1 / B22F1 / B23F1**（M2 六项齐备）· 最终双跑 **B25F1**（M4） | 只判 `compile()` 侧：A1–A3 + 校验清单 + 注入项；`G29` 断言 `target.py` diff 为空；**G22「场景②」的运行期断言由 B7F3 点亮（B3F1 裁定 22 · H-6）** |
| **EV-1b** | 门禁 4 的「fake 模型跑通验收基线一轮」 | 无 `invoke()`，图不可执行 | **B25F1**（M4） | 以 facade 编译测试 + compile-only 差分探针（D-75…D-91）替代；未写永久红 CI |
| **EV-1c** | 门禁 5 + 原则 V 的「真实模型一轮」 | 无 `invoke()`，无法跑真实模型轮 | **B25F1**（M4） | 人工验证记录照常五段式；真实模型轮具名承接 B25F1 |

> **发起者追认**：EV-1a / EV-1b / EV-1c 合并为一次发起者追认；已按发起者
> 「人工验收通过，授权收尾签字」的指示确认（见 §7）。红线（依赖 / 许可证 / 商标 /
> 零出站）**不适用**本条，照常执行。

## 7. 追认文字（已签字 · 2026-11-16）

> 本人已确认 B7F2 的人工验收结果（一键验收 **33 条断言全绿**、全量 pytest
> **1421 passed / 4 skipped**、compile-only 差分 **D-75…D-91 逐条符合判词**、
> `target.py` diff 为空、`graph_core` A3 真跑通过后以退出码 2 结束），并追认本 feature 的
> **EV-1a / EV-1b / EV-1c** 分阶段落地：门禁 3 的端到端部分承接
> **B7F3 / B8F1 / B22F1 / B23F1**，门禁 4 / 5 的 fake 轮与真实模型轮承接 **B25F1**（M4）。
> 同时追认 **X-9**（`debug` 硬编码 `False`）、**X-11**（断点属性暴露归一化元组）、
> **X-12**（`transformers` 命名差异）。判据未放宽，红线照常执行。

**发起者签字 / 日期**：杨家成 · **2026-11-16**

---

## 8. 2026-12-13/14 增量轮 · 注入面生效（checkpointer=bool / cache / transformers）

> 权威输入 = `specs/b7f2-compile/` 的 spec / plan / tasks / research 增量节
> （Session 2026-12-13 Q1…Q5 · FR-026…FR-032 · SC-017…SC-022 · DD-19…DD-25 · E-56…E-64）。
> 本节随实施推进逐段落档；**追认段（§8.6）为待签区 · MUST 由发起者本人签署**。

### 8.1 T055 · 基线确认 + 冻结断言红点预登记（2026-12-14）

- 全量基线：`.venv/bin/python -m pytest -q` ⇒ **3690 passed / 16 skipped / 0 failed**
  （205.59s · 2026-12-14 · 增量动工前）。
- 冻结断言**候选**预登记（plan 扫描清单 9 项 · 实测收口 = T068）：
  1. `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt:41`（compile 签名注解行 · 预期**更新**）；
  2. 契约层 49 pin ×4（`test_b14f1_contracts.py:149` / `test_b29f1_contracts.py:282` / `test_b31f1_contracts.py:56` / `test_protocols.py:633` · 预期**恒绿**）；
  3. `tests/facade/test_stategraph_audit.py:141-153`（参数名/顺序对照 · 预期**恒绿**）；
  4. `tests/persistence/test_b31f1_freeze_guards.py:95-102`（compile Store 参数 · 预期**恒绿**）；
  5. `vars(compiled)` 13 键 pin（预期**恒绿** · 零新增实例键）；
  6. B31F1 store 四处（`test_compiled_graph.py` ×3 + `parity_probe.py` D-78 · 预期**恒绿**）；
  7. B29F1 cache pin（`test_b29f1_*` + `test_b29f1_node_policy_parity.py` · 预期**恒绿**）；
  8. `stream_events` 拒绝 `transformers` kwarg 断言（预期**恒绿**）；
  9. 裁定 14 剩余半旧断言（变红者 T068 逐条回填 · 替换不弱于原判据）。

### 8.2 T056 · 上游探针扩展（E-56…E-64 · 2026-12-14 实测）

`harness/verification/B7F2/probe_upstream.py` 已扩展；关键观测（`langgraph 1.2.11`）：

| 探针 | 观测 |
|---|---|
| E-56a | `compile(True).invoke({"x":1})`（无 config）⇒ `RuntimeError: checkpointer=True cannot be used for root graphs.`（文案逐字） |
| E-56b | `compile(True)` + config 覆盖（仅 thread_id）⇒ `_defaults` **不 raise**，但 `stream()` 子图设置路径（`main.py:2807-2809`）⇒ **`KeyError('checkpoint_ns')`** ⇒ `True` 完整语义 = 子图继承旗标；freegraph v1 无子图 ⇒ 不复制该路径（差分 D-03 note · owner B27F1） |
| E-56e | `compile(None)` + config 覆盖 ⇒ 正常用覆盖 saver（checkpoint=True） |
| E-56c | `compile(False)` + config 覆盖 ⇒ **False 最优先**：仍无 saver（checkpoint=False · 不 raise） |
| E-56d | saver 无 configurable ⇒ `ValueError: Checkpointer requires one or more of the following 'configurable' keys: …` |
| E-57 | `CONFIG_KEY_CHECKPOINTER = "__pregel_checkpointer"` · `CONFIG_KEY_CACHE = "__pregel_cache"`（`_internal/_constants.py:39,43`） |
| E-58 | `_apply_checkpointer_allowlist` 源码含 `STRICT_MSGPACK_ENABLED` ⇒ allowlist 仅 serde 严格模式生效 |
| E-59a/b | `compile(cache=InMemoryCache())` + `cache_policy` 节点：重复输入命中（node runs=2 = 1 命中 + 1 新输入）；`cache=None` ⇒ 不缓存（runs=2）；缓存命名空间实测 `('__pregel_ns_writes', '<module>.<func>', '<node>')` |
| E-59c | `_defaults` 源码含 `CONFIG_KEY_CACHE` + `self.cache`（config 覆盖 > compile 实例） |
| E-61a/b | `compile(transformers=[x]).stream_transformers == (x,)`；消费点在 `_pregel_stream_v3`（`compiled_factories` + `StreamMux`） |
| E-63 | `InMemoryCache` 存储 = `(str, bytes, expiry)`（serde） |
| E-60/62/64 | freegraph 代码锚点核对（`_node_cache` 恒建 / `stream_events` 拒绝 kwarg / 快照 `:41` 含 `transformers: Any`）全 True |

### 8.3 T057 · 差分编号碰撞扫描（2026-12-14）

- `D-72` 已占用（B6F1 空图场景 · `parity_probe.py:4498`）⇒ **不取**四位前缀段 `D-72xx`；
- 全局四位段现状：最大 `D-3508`（B35F1）；`D-7201` 仅作为 plan 的**被拒示例**出现（非占用）；
- 本增量取 `tests/differential/test_b7f2_injection_parity.py` **文件内局部编号 `D-01…D-08`**
  （B31F1 / B33F1 先例 · DD-25）· 跨文档引用带限定词「B7F2 注入差分 D-0x」。

### 8.4 R-20 实证 · 状态读取 / 时间旅行入口的 bool 口径（2026-12-14）

| 侧 | `checkpointer=True` | `checkpointer=False` |
|---|---|---|
| 上游 `get_state` | `KeyError('checkpoint_ns')`（子图路径 · 同 E-56b） | `ValueError: No checkpointer set` |
| freegraph（`require_saver` · 本增量**保持不变**） | `ValueError: No checkpointer set: get_state() / get_state_history() require compile(checkpointer=...)` | 同左 |

⇒ 差分 **D-05** 判词预定：`False` = **SAME**（异常类型同款 · freegraph 消息更点名）；
`True` = **DIFF**（note：上游 `True` = 子图继承旗标路径 · freegraph v1 无子图 ⇒ 显式
`ValueError` · owner B27F1 · 不复制 `KeyError`）。

### 8.5 T068 · 冻结断言实测收口（2026-12-14 回填）

- **全量**：`.venv/bin/python -m pytest -q` ⇒ **3722 passed / 16 skipped / 0 failed**
  （195.11s）vs 基线 **3690 / 16 / 0** ⇒ 净增 **32** = 新增测试
  （activation 12 + cache 7 + transformers 5 + 注入差分 8）· **零回归**。
- **9 项候选逐条判定**：

| # | 候选 | 实测 | 处置 |
|---|---|---|---|
| 1 | 快照 `:41`（compile 签名注解行） | 红（注解变更） | **同批更新**（T066 · `--update-api-snapshot` 通道 · 仅 `transformers` 注解一段变化 · **更新非放宽** · B19F1 先例 · 入追认包①） |
| 2 | 契约层 49 pin ×4 | **恒绿** | 零 L1 新增符号（DD-24 兑现） |
| 3 | `test_stategraph_audit.py:141-153` | **恒绿** | 参数名/顺序零变化 |
| 4 | `test_b31f1_freeze_guards.py:95-102` | **恒绿** | — |
| 5 | `vars(compiled)` 键数 pin | **恒绿** | 零新增实例键（DD-21 派生式回落）· 现行 13 键 |
| 6 | B31F1 store 四处 | **恒绿** | store 零触碰（FR-030 只核对） |
| 7 | B29F1 cache pin | **恒绿** | 缺省后端行为不变（X-02 保持 · 单独复核 190 passed） |
| 8 | `stream_events` 拒绝 kwarg 断言 | **恒绿** | 拒绝现状不变（DD-23） |
| 9 | 裁定 14 剩余半旧断言 | **红 1 处** | `test_b14f1_step_snapshots.py::test_checkpointer_true_and_false_are_accepted_and_do_not_persist` ⇒ **拆分修复**（拆分而不删 · 判据**更强更准**）：`False` 半**原样保留**（无 saver 不持久化）+ `True` 半翻转为「编译接受+记录 · 运行期 `RuntimeError` 文案逐字」（上游逐字 · E-56 · 宪法 v1.14.0） |

- **附带修复（先于本增量已腐烂 · 同批收口 · 各引用已登记翻转）**：
  `harness/verification/B7F2/acceptance.py` 三处陈旧断言 ——
  ① A3「checkpointer=<任意对象> 被接受」⇒ `TypeError`（**B14F1** D-4 · X-4 消解 ·
  差分 D-77 新判据）；② A3「store ⇒ 恰好 1 条 warning」⇒ **0 条**（**B31F1** X-02
  翻转 · 更强判据）；③ B4「vars 恰 12 键」⇒ **13 键**（**B29F1** N-12 加性 `_node_cache`）。
  三处均**不弱于原判据**（历史文字留 git 历史 + 代码内注记）。
- **acceptance**：**46/46 PASS**（含 C1 增量节 17 条：bool 记录 / 文案逐字 / False 不
  累积 / 两条怪癖 / stream raise / cache 注入命中 + 缺省回归 / transformers 身份 +
  kwarg 拒绝现状 / allowlist 冒烟 / `dependencies = []`）。
- **探针**：`probe_upstream.py` E-56…E-64 **全绿**（2026-12-14 · langgraph 1.2.11）。

### 8.6 追认包（**待签区** · MUST 由发起者本人签署 · 未追认前 MUST NOT 合入）

> **计数口径**：宪法 v1.18.1（追认**动作**计数 · 处数 > 1 **同一段逐条列明 · 一次签署**）
> + **增量轮 = 独立闭环 = 独立额度**先例（B8F2 manual-verification §6.10 · 发起者
> 2026-12-10 拍板 · 待宪法修订收编 / B16F1 I-7 同 feature 两轮签署先例）。
> 基线轮追认（§7 · 2026-11-16）**不动**。

**本增量轮追认事项（逐条列明 · 一次签署）**：

| # | 事项 | 性质 | 依据 |
|---|---|---|---|
| ① | `public-api-snapshot.txt:41` 的 `transformers` 注解行更新（`Any` ⇒ `Sequence[Callable[[tuple[str, ...]], Any]] | None`） | **更新非放宽**（注解更精确 · 关键字集合/参数名/顺序/默认值零变化） | B19F1 `tracer` 先例 · spec FR-032 · DD-24 |
| ② | `checkpointer=True` 运行期行为补全：根图 ⇒ `RuntimeError` 文案逐字；B14F1 旧断言（`True`/`False` 都不持久化）**拆分修复**（`False` 半原样保留） | 运行期语义对齐上游（怪癖照抄 · 判据更强更准） | 上游 `main.py:2579-2586` · E-56 · Session 2026-12-13 Q2=A · 宪法 v1.14.0 |
| ③ | `compile(cache=)` 注入面生效（两级回落 · 缺省口径不变 · 零新增实例键） | 新能力落地（B29F1 移交承接 · X-02 判据保持） | spec FR-027/028 · DD-21 · E-59/E-63 |
| ④ | `transformers` 注解收紧（纯 typing · 零新符号 · 持有面口径） | 更新非放宽 | spec FR-029/032 · DD-23/24 · E-61 |
| ⑤ | `acceptance.py` 三处**陈旧断言**修复（各引用已登记翻转：B14F1 D-4 / B31F1 X-02 / B29F1 N-12） | 修复腐烂（判据不弱于原判据 · 承接义务②） | §8.5 附带修复段 |

**发起者签字 / 日期**：杨家成 · **2026-12-14**

> **签署方式注记**：发起者于会话内明确授权（原话：「人工验收通过，请你做收尾工作，
> 该勾选的文件就勾掉，该签的就签。」· 2026-12-14 · 前置 = acceptance **46/46 PASS**
> 人工验收）⇒ 实施者依发起者确认**转录**签署（B16F1 I-7 先例「实施者依发起者确认
> 转录」· v1.18.1 计数口径：上述 **5 处 = 一次签署** · 不拆分 · 不遗漏）。
> 签署后本增量与 main 同批提交合入。
