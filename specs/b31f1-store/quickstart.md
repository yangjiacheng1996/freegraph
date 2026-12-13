# Quickstart: B31F1 · Store 验证指南

**Date**: 2026-12-13 · **Plan 轮 Phase 1 产出**

> 本文件是**验证 / 冒烟指南**（不是实现文档）。实现细节见
> [contracts/store-contract.md](./contracts/store-contract.md) ·
> 数据形状见 [data-model.md](./data-model.md)。

## 0. 前置

```bash
# 仓库根 · .venv（Python 3.11+）
.venv/bin/python -m pip install -e .          # 基础安装零依赖（dependencies == []）
# 差分（可选 · 上游缺席自动 skip）：.venv 需已有 langgraph 1.2.11（本机已实装）
```

## 1. `InMemoryStore` 六方法链（US3 · D-01）

```python
from freegraph.persistence import InMemoryStore

s = InMemoryStore()
s.put(("docs",), "k1", {"v": 1})
item = s.get(("docs",), "k1")
assert item.value == {"v": 1} and item.key == "k1" and item.namespace == ("docs",)

s.put(("docs", "sub"), "k2", {"v": 2})
hits = s.search(("docs",), limit=10, offset=0)          # namespace_prefix 位置参数
assert len(hits) == 2 and all(isinstance(h, type(item)) for h in hits)

ns = s.list_namespaces(prefix=("docs",))                 # prefix 关键字参数（分歧照抄）
assert ns == [("docs",), ("docs", "sub")]                # 以双跑实测为准（D-05）

s.delete(("docs",), "k1")
assert s.get(("docs",), "k1") is None                    # 未命中 ⇒ None · delete 静默
```

## 2. TTL 怪癖（US4 · D-07 · MUST NOT「修正」）

```python
try:
    s.put(("t",), "k", {"v": 1}, ttl=5)
    raise AssertionError("MUST raise")
except NotImplementedError as e:
    # 文案与上游逐字同款（类名插值 InMemoryStore）
    assert "TTL is not supported by InMemoryStore" in str(e)
s.put(("t",), "k", {"v": 1})          # ttl 缺省 / None ⇒ 不抛
```

## 3. namespace 校验矩阵（D-08 · 仅 put 校验）

```python
from freegraph.contracts.errors import InvalidNamespaceError  # ValueError 族（上游对位）

for bad in [(), ("a.b",), ("",), (1,), ("langgraph", "x")]:
    try:
        s.put(bad, "k", {"v": 1}); raise AssertionError(f"must raise: {bad}")
    except InvalidNamespaceError:
        pass
# 注意：get / search / delete / batch 直落 ⇒ 不校验（上游同款 · 勿「顺手统一」）
```

## 4. `compile(store=)` 生效 + 零 warning（US1/US5 · 裁定 14 翻转）

```python
import warnings
from typing import TypedDict
from freegraph.graph import StateGraph, START, END

class S(TypedDict, total=False):
    n: int

store = InMemoryStore()

def write_node(state: S, runtime=None):
    runtime.store.put(("mem",), "u1", {"name": "x"})
    return {}

def read_node(state: S, runtime=None):
    assert runtime.store is store                    # 注入同一实例
    item = runtime.store.get(("mem",), "u1")
    return {"n": item.value["name"] == "x"}

g = StateGraph(S); g.add_node("w", write_node); g.add_node("r", read_node)
g.add_edge(START, "w"); g.add_edge("w", "r"); g.add_edge("r", END)

with warnings.catch_warnings():
    warnings.simplefilter("error")                   # 任何 warning ⇒ 爆
    compiled = g.compile(store=store)                # 翻转后：零 warning
assert compiled.invoke({}) is not None
# 第二次 invocation 仍可读（跨 invocation 持久 · 实例作用域）
```

## 5. `get_store()` 三态（US2 · D-09）

```python
from freegraph.graph import get_store

def any_node(state, runtime=None):
    assert get_store() is store                      # 态 1：图内同实例

compiled.invoke({})

try:
    get_store()                                      # 态 3：上下文外
    raise AssertionError("MUST raise")
except RuntimeError as e:
    assert "outside of a runnable context" in str(e) # 文案上游同款（逐字以双跑钉死）

# 态 2：无 store 图 ⇒ 节点内 get_store() is None（MUST NOT 抛错）
```

## 6. batch 混合 ops（D-06 · `_prepare_ops` 语义）

```python
from freegraph.contracts.store import GetOp, SearchOp, PutOp, ListNamespacesOp

results = s.batch([
    PutOp(("b",), "x", {"v": 9}),                    # 结果位 None
    PutOp(("b",), "x", {"v": 10}),                   # 同 (ns,key) 折叠：后者覆盖
    GetOp(("b",), "x"),                              # 逐位结果 —— ⚠️ get 见**批前**
                                                     # 状态（_prepare_ops 先于落盘 ·
                                                     # 上游同款）⇒ x 批前不存在 ⇒ None
    SearchOp(("b",), limit=5),                       # 逐位结果（list[SearchItem]）
    ListNamespacesOp(limit=10),                      # 逐位结果（list[tuple]）
])
assert results[2] is None                            # 批前状态（D-06 双跑实测钉死）
assert s.get(("b",), "x").value == {"v": 10}         # 批后折叠终值

try:
    s.batch(["not-an-op"]); raise AssertionError
except ValueError as e:
    assert "Unknown operation type" in str(e)
```

## 7. 语义搜索鸭子 embedding（US · Q3=A · D-12 · X-01）

```python
def fake_embed(texts):                               # 鸭子 callable（零 langchain）
    return [[float(len(t)), 1.0] for t in texts]

vs = InMemoryStore(index={"embed": fake_embed, "fields": ["$"], "dims": 2})
vs.put(("q",), "a", {"text": "hello"})
vs.put(("q",), "b", {"text": "hello world"})
ranked = vs.search(("q",), query="hello", limit=10)
assert ranked[0].score is not None                   # query 路径带分数
# 与上游同 fake 双跑：排序一致（分数比较 = 排序等价 + 容差 · research R-10）

try:
    InMemoryStore().search(("q",), query="x")        # X-04：无 index ⇒ 显式失败
    raise AssertionError("MUST raise (STRICTER)")
except ValueError:
    pass
```

## 8. 验证命令

```bash
# 单测（本 feature 新增 + 全量回归零回退 · Green Baseline 3577 passed / 9 skipped）
.venv/bin/python -m pytest tests/ -q

# 差分（上游缺席即 skip）
.venv/bin/python -m pytest tests/differential/test_b31f1_store_parity.py -q

# 一键验收（实现轮交付后）
.venv/bin/python harness/verification/B31F1/acceptance.py

# 零依赖守卫
.venv/bin/python -c "import importlib.metadata as m; assert m.requires('freegraph') in ([], None)"
```

预期结果汇总 = spec SC-001…SC-009；人工验收 = `harness/verification/B31F1/manual-verification.md`（五段式）。

---

## 增量节（2026-12-13 · SqliteStore · §9…§11）

### 9. `SqliteStore` 持久性（增量 US6 · D-16）

```python
import tempfile, os
from freegraph.persistence import SqliteStore

path = os.path.join(tempfile.mkdtemp(), "agent.db")
with SqliteStore.from_conn_string(path) as s1:
    s1.setup()
    s1.put(("mem",), "u1", {"name": "x"})
# 关闭重开（模拟跨进程）⇒ 数据仍在
with SqliteStore.from_conn_string(path) as s2:
    s2.setup()
    assert s2.get(("mem",), "u1").value == {"name": "x"}
```

### 10. TTL 真实面（B1 · swept 前可读 · D-14/D-15）

```python
with SqliteStore.from_conn_string(path) as s:
    s.setup()
    s.put(("t",), "k", {"v": 1}, ttl=0.01)      # supports_ttl=True · 不抛
    import time; time.sleep(0.7)
    assert s.get(("t",), "k") is not None        # swept 前仍可读（上游语义）
    assert s.sweep_ttl() == 1                    # 手动 sweep ⇒ 删除
    assert s.get(("t",), "k") is None
    # sweeper 线程：start_ttl_sweeper(interval) / stop_ttl_sweeper() -> bool
```

⚠️ 对照：`InMemoryStore.put(ttl=...)` 仍抛 `NotImplementedError`（怪癖并存 · SC-011）。

### 11. 纯 Python 向量面（A2 · D-18）+ 门禁守卫（SC-013）

```python
def fake(texts): return [[float(len(t)), 1.0] for t in texts]
# index 为构造参数（上游 :855 对位）· 鸭子 embedding 与 InMemoryStore 同形态
with SqliteStore.from_conn_string(
        path, index={"embed": fake, "fields": ["text"], "dims": 2}
) as s:
    s.setup()
    s.put(("q",), "a", {"text": "hello"})
    s.put(("q",), "b", {"text": "hello world"})
    ranked = s.search(("q",), query="hello", limit=10)   # Python 侧余弦（A2）
    assert ranked[0].score is not None
# 门禁：新文件 AST 无 orjson / sqlite_vec / langchain* / langgraph* import
# THIRD_PARTY_NOTICES 含 langgraph（MIT）条目
```

验证命令追加：

```bash
.venv/bin/python -m pytest tests/persistence/test_b31f1_sqlite_store.py -q
.venv/bin/python -m pytest tests/differential/test_b31f1_store_parity.py -q -k "b31f1"
```
