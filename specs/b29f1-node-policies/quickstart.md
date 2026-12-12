# Quickstart: B29F1 · 节点策略验证指南

**用途**: 实现轮完成后，逐场景验证节点策略语义端到端兑现（与 `quickstart` 惯例一致：
只列**可运行**的验证步骤与期望结果，不含实现代码）。判据权威 =
[contracts/node-policy-contract.md](./contracts/node-policy-contract.md)（I-1…I-20）·
实体与判定式 = [data-model.md](./data-model.md)。

## 前置条件

```bash
# 仓库根目录 · Python 3.11 venv（零依赖 · 零出站 · 零 env）
.venv/bin/python -c "from importlib.metadata import version; print(version('langgraph'))"
# 期望: 1.2.11（差分测试的上游对照侧 · 缺席时差分自动 skip）
```

## 1. 重试冒烟（I-1…I-5 · A1）

```bash
.venv/bin/python - <<'EOF'
from typing import TypedDict
from freegraph.graph import StateGraph, START, END
from freegraph.contracts import RetryPolicy

class S(TypedDict):
    log: list

calls = {"n": 0}

def flaky(s: S) -> S:
    calls["n"] += 1
    if calls["n"] < 3:
        raise ConnectionError("transient")
    return {"log": ["ok"]}

b = StateGraph(S)
b.add_node("flaky", flaky, retry_policy=RetryPolicy(max_attempts=3))
b.add_edge(START, "flaky"); b.add_edge("flaky", END)
r = b.compile().invoke({})
assert r["log"] == ["ok"], r
assert calls["n"] == 3, calls          # 尝试计数含首次 == 3
EOF
```

期望：第三次成功 · 总尝试 3 · 与上游同款图双跑事件序一致（差分 D-01）。

## 2. 组合顺序 + 错误钩子冒烟（I-6…I-8 · A2）

```bash
.venv/bin/python - <<'EOF'
from typing import TypedDict
from freegraph.graph import StateGraph, START, END
from freegraph.contracts import RetryPolicy, NodeError, Command

class S(TypedDict):
    log: list

events = []

def bad(s: S) -> S:
    events.append("attempt")
    # ⚠️ ConnectionError（可重试面）—— RuntimeError 在 default_retry_on
    # 排除清单 12 类内（不可重试 · 首败即透传 · types.py 排除清单对位）
    raise ConnectionError("boom")

def handler(s: S, error: NodeError) -> Command:
    events.append(f"handler:{error.node}:{type(error.error).__name__}")
    return Command(update={"log": ["recovered"]}, goto="fin")

def fin(s: S) -> S:
    events.append("fin")
    return {}

b = StateGraph(S)
b.add_node("bad", bad, retry_policy=RetryPolicy(max_attempts=2), error_handler=handler)
b.add_node("fin", fin)
b.add_edge(START, "bad")
r = b.compile().invoke({})
assert events == ["attempt", "attempt", "handler:bad:ConnectionError", "fin"], events
assert r["log"] == ["recovered"], r
EOF
```

期望：事件序 = [尝试×2, handler, fin]（`fault-tolerance.md:17` 逐字顺序）· handler
收 `NodeError` · `Command` 补偿路由生效（差分 D-07）。

## 3. 缓存冒烟（I-11…I-13 · A4）

```bash
.venv/bin/python - <<'EOF'
from typing import TypedDict
from freegraph.graph import StateGraph, START, END
from freegraph.contracts import CachePolicy

class S(TypedDict):
    n: int

runs = {"n": 0}

def counter(s: S) -> dict:
    runs["n"] += 1
    return {"n": runs["n"]}

b = StateGraph(S)
b.add_node("counter", counter, cache_policy=CachePolicy(ttl=60))
b.add_edge(START, "counter"); b.add_edge("counter", END)
g = b.compile()
g.invoke({}); g.invoke({})            # 同图两次 invoke（同输入）
assert runs["n"] == 1, runs           # 第二次命中：节点体零执行
EOF
```

期望：两次 invoke 后执行计数 == 1（命中重放）· ttl 过期后重新执行（差分 D-14 ·
上游侧基准 = 显式 `InMemoryCache` 注入）。

## 4. 超时拒绝冒烟（I-9/I-10 · A3）

```bash
.venv/bin/python - <<'EOF'
from datetime import timedelta
from typing import TypedDict
from freegraph.graph import StateGraph, START, END
from freegraph.contracts import TimeoutPolicy

class S(TypedDict):
    x: int

def node(s: S) -> dict: return {}

# ① 调用时 coerce：≤0 ⇒ 当场 ValueError（文案逐字）
b = StateGraph(S)
try:
    b.add_node("n", node, timeout=0)
    raise SystemExit("MUST raise")
except ValueError as e:
    assert "must be greater than 0" in str(e), e

# ② compile 拒绝：sync + timeout ⇒ ValueError（文案逐字 · 上游同款）
b2 = StateGraph(S)
b2.add_node("n", node, timeout=60)     # float 形态合法接受
b2.add_edge(START, "n")
try:
    b2.compile()
    raise SystemExit("MUST raise")
except ValueError as e:
    assert "only supported for async nodes" in str(e), e
    assert "'n' is sync" in str(e), e

# ③ 三形态归一：timedelta / TimeoutPolicy 同拒（时机 = compile）
b3 = StateGraph(S)
b3.add_node("n", node, timeout=timedelta(seconds=5))
b3.add_edge(START, "n")             # 补边：避免入口校验先抛（错因被泛型 except 吞掉）
try:
    b3.compile(); raise SystemExit("MUST raise")
except ValueError as e:
    assert "only supported for async nodes" in str(e), e   # 断言错因（防泛型吞掉）
EOF
```

期望：① add_node 即拒 ② compile 拒（文案逐字）③ timedelta 同拒（差分 D-11/D-12 ·
`Send(timeout=...)` 安全网 = D-24）。

## 5. `set_node_defaults` / `add_sequence` 冒烟（I-14/I-15 · A5）

```bash
.venv/bin/python - <<'EOF'
from typing import TypedDict
from freegraph.graph import StateGraph, START, END
from freegraph.contracts import RetryPolicy

import operator
from typing import Annotated

class S(TypedDict):
    # reducer（operator.add）⇒ 顺序写入可观察累积（plain list = 覆盖语义）
    log: Annotated[list, operator.add]

def a(s: S) -> dict: return {"log": ["a"]}
def b_(s: S) -> dict: return {"log": ["b"]}

g = (StateGraph(S)
     .set_node_defaults(retry_policy=RetryPolicy(max_attempts=2))
     .add_sequence([a, ("named_b", b_)])
     .add_edge(START, "a"))
g = g.add_edge("a", "named_b").compile()
assert g.invoke({})["log"] == ["a", "b"]

# add_sequence 失败信号（文案逐字）
try:
    StateGraph(S).add_sequence([]); raise SystemExit("MUST raise")
except ValueError as e:
    assert str(e) == "Sequence requires at least one node.", e
EOF
```

期望：顺序组合 + 名字推断（`a` / 显式 `named_b`）生效 · 空序列文案逐字（差分
D-19/D-20 · defaults 矩阵 = D-17/D-18）。

## 6. `input_schema` 收窄冒烟（I-17 · A6）

```bash
.venv/bin/python - <<'EOF'
from dataclasses import dataclass
from typing import TypedDict
from freegraph.graph import StateGraph, START, END

class Full(TypedDict):
    a: int
    b: int

@dataclass
class Sub:
    a: int

seen = {}
def narrow(s) -> dict:
    seen["type"] = type(s).__name__
    seen["keys"] = sorted(s.keys()) if isinstance(s, dict) else None
    seen["val"] = getattr(s, "a", None)
    return {}

b = StateGraph(Full)
b.add_node("narrow", narrow, input_schema=Sub)   # dataclass ⇒ 模型实例
b.add_edge(START, "narrow")
b.compile().invoke({"a": 1, "b": 2})
assert seen["type"] == "Sub", seen               # mapper：schema(**input) 同款
assert seen["val"] == 1, seen
EOF
```

期望：节点入参 = `Sub` 实例（B4F1 FR-104 口径 · 上游 `_coerce_state` 同款）· 收窄
键集生效（差分 D-22 · TypedDict schema ⇒ dict 原样）。

## 7. `trace_policy` 冒烟（I-18 · A6）

```bash
.venv/bin/python - <<'EOF'
from typing import TypedDict
from freegraph.graph import StateGraph, START, END
from freegraph.contracts import TracePolicy, omit_payload

class S(TypedDict):
    x: int

def node(s: S) -> dict: return {"x": s["x"] + 1}

b = StateGraph(S)
b.add_node("n", node, trace_policy=TracePolicy(process_inputs=omit_payload))
b.add_edge(START, "n")

# tracer 捕获 = B19F1 先例（compile(tracer=...) · run_graph 自动绑 run_id ⇒
# span 起 ⇒ payload 记录；wants_trace_records=True 触发 payload 构造）
records = []

class Collector:
    wants_trace_records = True
    def on_span_start(self, span): pass
    def on_span_end(self, span): pass
    def current_span_id(self): return None
    def on_trace_record(self, payload): records.append(payload)

b.compile(tracer=Collector()).invoke({"x": 1})
# ⚠️ 记录载体 = TraceRecord dataclass（属性面 · 非 dict 下标）
assert records and records[0].input_state == {}, records   # 记录面置空
EOF
```

期望：span 记录面被变换（`input_state == {}`）· 节点实际输入输出不变 · 无 policy
图 = B18F1 既有行为字节级一致（差分 D-23 · observability 守卫）。

## 8. 一键验收 + 全量回归（A1…A7 · SC-009/SC-010）

```bash
# 一键验收（A1…A7 · 上游缺席自动 skip）
.venv/bin/python harness/verification/B29F1/acceptance.py

# 全量回归（对照 Green Baseline：3364 passed, 9 skipped · 零回退）
.venv/bin/python -m pytest tests/ -q

# 差分场景组（D-01…D-26）
.venv/bin/python -m pytest tests/differential/ -k b29f1 -q

# 门禁核对
.venv/bin/python -c "import freegraph.runtime as rt; assert len(rt.__all__) == 32"
.venv/bin/python -c "import freegraph.graph as g; assert len(g.__all__) == 10"
.venv/bin/python -c "from importlib.metadata import requires; print(requires('freegraph'))"
# 期望: 基础安装依赖闭包为空（G3）· THIRD_PARTY_NOTICES diff == 0
```

期望：acceptance A1…A7 全 PASS · 全量回归 ≥ Green Baseline 零回退 · 三项门禁绿。
