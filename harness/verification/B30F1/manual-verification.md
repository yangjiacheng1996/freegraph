# B30F1 · 人工验证记录（五段式 · 宪法原则 V）

**Feature**: B30F1 · async 全套（异步节点 / 异步调度 / 异步 checkpointer + store / 异步流式 · GAP-3 · GAP-1 计时强制）
**Date**: 2026-12-18
**Spec**: `specs/b30f1-async/spec.md` · **Plan**: `specs/b30f1-async/plan.md` · **Tasks**: `specs/b30f1-async/tasks.md`

> **状态**：✅ **已通过（Accepted）**。发起者于 2026-12-18 独立复跑
> `harness/verification/B30F1/acceptance.py`：总闸口 10 · 失败 0 · 跳过 0 ⇒ **PASS**，
> 人工验收通过并授权收尾、签署、提交与推送。

## §1 验证环境

- OS / Python：Linux x86_64 · CPython 3.11.16（`.venv`）
- 依赖：`dependencies == []`（零第三方运行时依赖 · `pyproject.toml` 实测）；对照侧 `langgraph 1.2.11`（仅差分使用）
- 环境变量：不设 `LANGSMITH_*` 等任何环境变量；框架默认路径零出站（G27/G28）
- 上游版本：`langgraph 1.2.11`（`.venv` 实装）

## §2 验证步骤

1. 全量回归：`.venv/bin/python -m pytest tests/ -q`
2. B30F1 一键验收：`.venv/bin/python harness/verification/B30F1/acceptance.py`
3. 差分对拍：`.venv/bin/python -m pytest tests/differential/test_b30f1_async_parity.py -q`
4. 契约 / 快照 / 冻结守卫：
   `.venv/bin/python -m pytest tests/contracts tests/facade/test_api_snapshot.py tests/facade/test_runtime_fields.py -q`
5. 红线检查：`dependencies == []`；`src/freegraph/**` 第三方 import AST 扫描（`langchain*` / `langgraph*` /
   `langsmith` / `anyio` / `aiosqlite` … = 0）；库内零 `asyncio.run` / `new_event_loop` 新增。
6. §2.5 **真实模型轮「不适用」显式登记**：async 运行时无模型依赖（不调用任何真实 LLM / 外部服务）⇒
   按 B29F1 先例，真实模型轮**不适用**（非静默择一）；fake 轮 = 全量 pytest（含差分对照）。

## §3 实际输出转录

- 全量回归（2026-12-18 实测）：**4022 passed, 21 skipped**（216.11s · 对照 Green
  Baseline 3922 passed / 21 skipped ⇒ +100 passed · 零回退 · 21 skip 均为环境门 / Windows 档）。
- 发起者独立复跑（2026-12-18）：`harness/verification/B30F1/acceptance.py` 输出
  **A1…A10 全 PASS**（10 闸口 · 失败 0 · 跳过 0 · 各闸口 3–212 passed）⇒ 与本记录一致。
- `acceptance.py`：A1…A10 全 PASS（10 闸口 · 失败 0 · 跳过 0 · 输出摘录）：

```text
[PASS] A1   ainvoke 异步执行等价          13 passed
[PASS] A2   astream / astream_events     9 passed
[PASS] A3   并发 / 取消 / 失败语义        7 passed
[PASS] A4   超时执行（GAP-1/GAP-3）      17 passed
[PASS] A5   checkpointer + 时间旅行      11 passed
[PASS] A6   异步 Store 全套               5 passed
[PASS] A7   异步子图 / 跨层中断 / fan-out 5 passed
[PASS] A8   条件边 async / 鸭子 Runnable  5 passed
[PASS] A9   上下文 / 可观测 / 注入        3 passed
[PASS] A10  零依赖 / 零回归 / 契约门禁    212 passed
总闸口 10 · 失败 0 · 跳过 0 ⇒ **PASS**
```

- 契约 / 快照：`tests/contracts` 747 passed（含 test_b30f1_contracts）；`test_runtime_fields.py`
  5→6 字段加性翻转（heartbeat 交付 · `_FORBIDDEN_FIELDS` 留 `server_info` / `control`）通过；
  门面 `public-api-snapshot.txt` 核对零差异。
- 差分：`test_b30f1_async_parity.py` 8 passed（D-01 / D-02 / D-03 STRICTER / D-04 / D-08 / D-09 / D-13 / D-18）。

## §4 结论

- **A1…A10 全 PASS**；契约修订（contracts 50→52 · persistence 6→8 · 协议成员 +23 ·
  `Runtime.heartbeat`）与一次追认随本记录签署。
- **裁决记录**：Q1=A（heartbeat 补交）· Q2=A（native-asyncio）· Q3=A · Q4=A（独立同名类 +
  `to_thread`）· Q5=A（确定性 STRICTER）；IC-1=A（同步 `SqliteSaver` / `SqliteStore` 亦承载
  async 十法/六法 · 协议 runtime_checkable 接缝）· IC-2=A（heartbeat 私有 contextvar 注入）·
  IC-3=A（`astream_events` 加 `**kwargs` 显式拒绝 + beta 警告）· AM-1=A（`AsyncGraphRunStream`
  投影类型镜像同步）。
- **既有冻结断言处置（拆分而不删）**：`test_runtime_fields`（5→6 字段 · `_FORBIDDEN_FIELDS` 拆
  heartbeat）· 契约层 pinned-50 → 52 各处 · `test_protocols` 方法集与无 async 守卫翻为恰十法/六法/七法 ·
  `test_b24f1_compat` 57→59 行 · B8F1 / B8F2 验收脚本计数同批 · `test_interrupt_contract` 冒泡 / 种子
  写点 1→2（sync 母版 + async 镜像）。
- **结构性登记**：X-06（`AsyncGraphRunStream` 不复制 StreamMux）· X-07（轮次主线 copy-adapt ──
  同步 `superstep` 纯逻辑复用）· X-02（`to_thread` 卸载）。

## §5 遗留问题

- 上游未安装包 `langgraph-checkpoint-sqlite` / `langgraph.store.sqlite` 仍缺席 ⇒ 其 async 方法面
  按 B15F1 / B31F1 既有取证对位；本机差分不覆盖 sqlite 上游对照。
- `refresh_on="auto"` 的五信号中「LangChain callback」无 freegraph 对位（X-03 已登记）；已实现
  heartbeat / stream-writer 进度信号路径（PR-10）。
- 同步 `invoke` 不接受 `async def` 节点（FR-003 / 既有同步引擎语义：async 节点经 `ainvoke` 运行）。
- 追认签署：本次一次性追认覆盖契约修订 + 4 个新公开符号（`AsyncGraphRunStream` /
  `NodeCancelledError` / `AsyncSqliteSaver` / `AsyncSqliteStore`）+ `Runtime.heartbeat` +
  X-06 / X-07。**签署人：发起者（杨家成）**——2026-12-18 人工验收复跑通过后授权收尾、
  签署、提交与推送；本记录据此完成签署。

---

**签署**：发起者（2026-12-18）· 状态 = **Accepted** · 一次追认 **已签署**。
