#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B29F1 · fake 轮（脚本化确定性场景 · 无模型依赖 · 门禁 5 转录源）。

6 场景覆盖核心语义：重试 / 错误钩子 / 缓存 / defaults 矩阵 / sequence /
Send.timeout 安全网。节点函数为确定性 fake · 零真实模型调用 · 零出站。
"""
import sys

sys.path.insert(0, "src")

from typing import TypedDict, Annotated
import operator

from freegraph.graph import StateGraph, START, END, Command
from freegraph.contracts import (
    CachePolicy,
    NodeError,
    RetryPolicy,
    Send,
)


class S(TypedDict):
    log: Annotated[list, operator.add]


print("=== 场景 1：重试成功路径（2 败 1 成 · max_attempts=3）===")
calls = {"n": 0}


def flaky(s):
    calls["n"] += 1
    if calls["n"] < 3:
        raise ConnectionError("transient")
    return {"log": ["ok"]}


b = StateGraph(S)
b.add_node("flaky", flaky, retry_policy=RetryPolicy(max_attempts=3))
b.add_edge(START, "flaky")
b.add_edge("flaky", END)
r = b.compile().invoke({"log": []})
print(f"场景 1 结果: attempts={calls['n']} log={r['log']}")
assert calls["n"] == 3 and r["log"] == ["ok"]

print("=== 场景 2：错误钩子（重试耗尽 → handler → Command goto）===")
events = []


def bad(s):
    events.append("attempt")
    raise ConnectionError("boom")


def handler(s, error: NodeError):
    events.append(f"handler:{error.node}")
    return Command(update={"log": ["recovered"]}, goto="fin")


def fin(s):
    events.append("fin")
    return {}


b2 = StateGraph(S)
b2.add_node(
    "bad", bad, retry_policy=RetryPolicy(max_attempts=2), error_handler=handler
)
b2.add_node("fin", fin)
b2.add_edge(START, "bad")
r2 = b2.compile().invoke({"log": []})
print(f"场景 2 结果: events={events} log={r2['log']}")
assert events == ["attempt", "attempt", "handler:bad", "fin"]

print("=== 场景 3：缓存命中（同输入二次 ⇒ 节点体零执行）===")
ccalls = {"n": 0}


def cached(s):
    ccalls["n"] += 1
    return {"log": ["run"]}


b3 = StateGraph(S)
b3.add_node("n", cached, cache_policy=CachePolicy(ttl=60))
b3.add_edge(START, "n")
b3.add_edge("n", END)
app3 = b3.compile()
app3.invoke({"log": []})
app3.invoke({"log": []})
print(f"场景 3 结果: node_calls={ccalls['n']}")
assert ccalls["n"] == 1

print("=== 场景 4：defaults 矩阵（per-node 优先 + 缺省 cache 不适用 handler）===")
mcalls = {"n": 0, "h": 0}


def mbad(s):
    mcalls["n"] += 1
    raise ConnectionError("x")


def mhandler(s, error: NodeError):
    mcalls["h"] += 1
    return {"log": ["h"]}


b4 = StateGraph(S)
b4.set_node_defaults(
    retry_policy=RetryPolicy(max_attempts=9), cache_policy=CachePolicy(ttl=60)
)
b4.add_node("n", mbad, retry_policy=RetryPolicy(max_attempts=1), error_handler=mhandler)
b4.add_edge(START, "n")
b4.add_edge("n", END)
b4.compile().invoke({"log": []})
print(f"场景 4 结果: per-node 优先 node_calls={mcalls['n']} handler={mcalls['h']}")
assert mcalls == {"n": 1, "h": 1}  # per-node=1 生效（非缺省 9）· handler 无缺省缓存

print("=== 场景 5：add_sequence（顺序组合 + 顺序边）===")
seq_events = []


def mk(tag):
    def fn(s):
        seq_events.append(tag)
        return {"log": [tag]}

    return fn


b5 = StateGraph(S)
b5.add_sequence([("a", mk("a")), ("b", mk("b"))])
b5.add_edge(START, "a")
b5.add_edge("b", END)
b5.compile().invoke({"log": []})
print(f"场景 5 结果: events={seq_events}")
assert seq_events == ["a", "b"]

print("=== 场景 6：Send.timeout 安全网（GAP-1 拒绝面 · 文案逐字）===")


def fan(s):
    return Command(goto=[Send("worker", {"log": []}, timeout=30)])


def worker(s):
    return {}


b6 = StateGraph(S)
b6.add_node("fan", fan)
b6.add_node("worker", worker)
b6.add_edge(START, "fan")
b6.add_edge("fan", END)
b6.add_edge("worker", END)
try:
    b6.compile().invoke({"log": []})
    print("场景 6 结果: MUST raise")
    sys.exit(1)
except ValueError as e:
    print(f"场景 6 结果: ValueError={str(e)[:60]}...")
    assert str(e).startswith(
        "Node timeouts are only supported for async nodes"
    )

print("=== fake 轮全部场景通过 ===")