# Quickstart: B30F1 · async 全套 验证指南

**Date**: 2026-12-17 | **前置**: Green Baseline 已登记（3922 passed / 21 skipped ·
2026-12-17 实测）。本指南为**验证/运行手册**——实现代码归 tasks/实现轮，此处只给
可运行场景与期望结果；契约细节引用 [contracts/](./contracts/) 与
[data-model.md](./data-model.md)，不重复。

## 0. 前置与工具链

```bash
cd /home/ctyun/workspace/github/freegraph
# 环境：.venv（Python 3.11 · langgraph 1.2.11 已装 = 差分对照侧）
.venv/bin/python -c "import freegraph; print(freegraph.__version__)"
```

## 1. 全量回归（零回退门禁 · 每个 WP 完成后跑）

```bash
.venv/bin/python -m pytest tests/ -q
# 期望：≥ 3922 passed（Green Baseline）· skipped ≥ 21（环境门/Windows 档）· 零 failed
```

## 2. 冻结面守卫（恒绿 · WP-0 起）

```bash
.venv/bin/python -m pytest tests/runtime/test_b30f1_freeze_guards.py -q
# 期望：全绿（实现前后均绿 —— 「现状不变」断言 · F-1…F-14）
```

## 3. 契约层红→绿（WP-1）

```bash
.venv/bin/python -m pytest tests/contracts/test_b30f1_contracts.py -q
# WP-1 前（红）：AsyncGraphRunStream / NodeCancelledError 不存在 · 协议成员缺 · 失败
# WP-1 后（绿）：+2 符号 · Checkpointer 恰十法 · Store +6 · CompiledGraph +7 ·
#                Runtime.heartbeat · 三法不杜撰（aconfig_specs 等不存在）
```

## 4. 异步执行内核冒烟（WP-3 后 · 手动脚本或 pytest）

```python
# 场景 A：ainvoke 与 invoke 双跑等价（I-1 / D-01）
import asyncio
from typing import TypedDict, Annotated
import operator
from freegraph import StateGraph, START, END

class S(TypedDict):
    n: Annotated[int, operator.add]

async def anode(x: S) -> dict:
    return {"n": x["n"] + 1}

def snode(x: S) -> dict:
    return {"n": x["n"] * 2}

g = StateGraph(S)
g.add_node("a", anode); g.add_node("s", snode)
g.add_edge(START, "a"); g.add_edge("a", "s"); g.add_edge("s", END)
app = g.compile()

sync_out = app.invoke({"n": 1})
async_out = asyncio.run(app.ainvoke({"n": 1}))   # 验证脚本允许 run；库内禁止
assert sync_out == async_out
```

```python
# 场景 B：max_concurrency 上限（I-27 / D-02）
# 同轮 5 个 sleep 节点 · max_concurrency=2 ⇒ 并发峰值 ≤ 2（受控计数器断言）
```

```python
# 场景 C：超时真计时（I-23 / D-04）——短超时 + NodeTimeoutError 六字段
# async 节点 sleep 5s + timeout=0.05 ⇒ NodeTimeoutError(kind="run", elapsed≈0.05)
# 断言：六字段 / writes 清除 / 重试时钟重置 / 无悬挂 task
```

```python
# 场景 D：用户自抛 CancelledError ⇒ NodeCancelledError（I-19 / D-07）
# async 节点体内 raise asyncio.CancelledError() ⇒ 失败路径（非静默成功）
```

## 5. 异步持久化 / Store 冒烟（WP-2 后）

```python
# 场景 E：MemorySaver 十法逐法（I-8 / D-11）
# aget/aget_tuple/alist/aput/aput_writes/adelete_thread/adelete_for_runs/
# acopy_thread/aprune/aget_delta_channel_history 全真实现 · 与同步法结果一致

# 场景 F：AsyncSqliteSaver / AsyncSqliteStore（I-9 / I-11 / D-11 / D-13）
# to_thread 卸载 · 单连接+Lock 并发混合压测（async 调用与同步调用交错不损坏）
```

```python
# 场景 G：状态四法经 async saver（I-4 / FR-017 spy）
# aget_state / aget_state_history / aupdate_state / abulk_update_state
# 与同步结果一致 · spy 断言同步 saver 法零旁路
```

## 6. 异步流式 / 事件投影冒烟（WP-4 后）

```python
# 场景 H：astream 7 mode × v2 × subgraphs（I-2 / D-08）
# async for chunk in app.astream(inp, stream_mode=["values","updates",...],
#                                 version="v2", subgraphs=True): ...
# 与同步 stream 事件序列对拍一致

# 场景 I：astream_events v3 投影（I-13…I-18 / D-09）
stream = await app.astream_events(inp, version="v3")
async with stream:
    async for ev in stream: ...
# 单消费者：二次迭代 ⇒ RuntimeError
```

## 7. 差分对拍（WP-5 · CI Linux 全量档真跑）

```bash
.venv/bin/python -m pytest tests/differential/ -k b30f1 -q
# 期望：D-01…D-22 全过（判词登记：SAME / STRICTER(P-25) / DIFF(X-01…X-07) 附依据）
# 上游缺席环境：skip 不红（conftest.py:9-13 函数体内 importorskip 纪律）
```

## 8. 验收与追认（WP-8 · 终态）

```bash
.venv/bin/python harness/verification/B30F1/acceptance.py
# 期望：A1…A10 全 PASS（SC-001…SC-014 分组覆盖）
```

人工验收：`harness/verification/B30F1/manual-verification.md` 五段式 + 沙箱实测清单
+ **追认一次签署**（契约修订 + 新符号 + X-06/X-07 结构性登记）——未签署前 MUST NOT
合入（宪法 v1.18.x）。

## 9. 红线快查（每个 WP 完成后顺手跑）

```bash
# 零依赖
.venv/bin/python -c "import tomllib,pathlib; d=tomllib.loads(pathlib.Path('pyproject.toml').read_text()); print(d['project']['dependencies'])"
# 期望：[]

# 零第三方 import（src 扫描）
grep -rE "^import |^from " src/freegraph --include='*.py' | grep -vE "freegraph|asyncio|inspect|contextvars|time|random|sqlite3|threading|typing|dataclasses|warnings|collections|functools|operator|abc|enum|json|os|sys|re|math|copy|itertools|types|uuid|hashlib|pickle|base64|struct|pathlib|concurrent|datetime|textwrap|traceback|contextlib|string|heapq|bisect|weakref|gc|atexit|signal|socket|urllib|http|email|zlib|binascii|statistics|array|queue|subprocess|tempfile|shutil|glob|fnmatch|unicodedata|decimal|fractions|numbers|graphlib|secrets|hmac|bisect" || echo "CLEAN"

# target.py 零改动
git diff --stat harness/demo/target.py   # 期望：空

# 层注册表零新条目核对
git diff --stat specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md   # 期望：空
```

## 10. 常见验证陷阱

- **不要在库内/测试外滥用 `asyncio.run`**：验证脚本允许（一次性），**库代码禁止**
  （FR-001 / I-5）；
- **计时测试必须用短超时**（≤0.1s）+ 可注入 seam（`_asleep`/`_uniform`）保证 CI 确定性；
- **悬挂 task 巡检**：每个 async 用例结束断言 `asyncio.all_tasks()` 为空（或仅剩余
  当前任务）——SC-003/SC-004 判据；
- **差分判词不许静默**：与上游不等 ⇒ 登记 SAME/STRICTER/DIFF + 依据（三态纪律）；
- **skip 不等于通过**：上游缺席 skip 要在判词区如实标注（不冒充 SAME）。