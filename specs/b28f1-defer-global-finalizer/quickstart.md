# Quickstart: B28F1 · `defer` 全局 finalizer 验证指南

**用途**: 实现轮完成后，逐场景验证 defer 语义端到端兑现（与 `quickstart` 惯例一致：
只列**可运行**的验证步骤与期望结果，不含实现代码）。

## 前置条件

```bash
# 仓库根目录 · Python 3.11 venv（零依赖 · 零出站 · 零 env）
.venv/bin/python -c "from importlib.metadata import version; print(version('langgraph'))"
# 期望: 1.2.11（差分测试的上游对照侧 · 缺席时差分自动 skip）
```

## 1. 核心语义冒烟（实现后立即可跑）

```bash
.venv/bin/python - <<'EOF'
from typing import TypedDict, Annotated
import operator, warnings
from freegraph.graph import StateGraph, START, END

class S(TypedDict):
    log: Annotated[list, operator.add]

def mk(n):
    def f(s): return {"log": [n]}
    return f

# 场景 1：fan → a/b → defer d（部分分支未选中）
b = StateGraph(S)
b.add_node("fan", mk("fan")); b.add_node("a", mk("a")); b.add_node("c", mk("c"))
b.add_node("d", mk("d"), defer=True)
b.add_edge(START, "fan")
b.add_conditional_edges("fan", lambda s: ["a"], ["a", "c"])  # 只选 a
b.add_edge("a", "d"); b.add_edge("c", "d")
with warnings.catch_warnings():
    warnings.simplefilter("error")          # 任何告警 ⇒ 直接抛错
    r = b.compile().invoke({"log": []})
assert r["log"].count("d") == 1, r         # 期望: d 恰好一次（部分分支也执行）
assert r["log"].count("c") == 0            # 期望: 未选中分支不跑
print("场景 1 通过:", r["log"])
EOF
```

**期望**: `场景 1 通过: ['fan', 'a', 'd']`（d 在全图静默后执行 · 零告警）。

## 2. 全量测试

```bash
# 单元 + 契约 + 差分（defer 场景组）
.venv/bin/python -m pytest tests/ -q
# 期望: 全绿 · 零回退（Green Baseline 见 plan.md · defer 相关新增用例前缀 test_b28f1_*）

# 仅差分场景组（上游对照侧真跑）
.venv/bin/python -m pytest tests/differential/ -q -k b28f1
# 期望: D-01…D-12 全过（上游缺席 ⇒ 显示 skip 而非 fail）
```

## 3. `finished` 位双后端承接核验（SC-005 · research R-4）

```bash
.venv/bin/python -m pytest tests/persistence/ -q
# 期望: 全绿 —— LastValueAfterFinish / NamedBarrierValueAfterFinish 的
# (value, finished) / (seen, finished) 载荷在 MemorySaver / SqliteSaver 往返相等
# （发现缺口 ⇒ 按 FR-005 走「登记 + 追认」增量补齐）
```

## 4. 一键验收 + 人工验证记录（FR-010）

```bash
.venv/bin/python harness/verification/B28F1/acceptance.py
# 期望: 全部判据 A1…A6 通过（acceptance.py 汇总输出）
# 人工轮: 按 harness/verification/B28F1/manual-verification.md 五段式
#         （验证环境 / 步骤 / 实际输出 / 结论 / 遗留问题）+ fake 轮转录
```

## 5. 冻结面负向守卫（FR-009 · 先行于实现落地）

```bash
.venv/bin/python -m pytest tests/ -q -k "b5f1 or b7f1 or b14f1 or b15f1"
# 期望: 全绿 —— B5F1 通道契约 §8 / B7F1 契约 §5.5 + I-17…I-20 /
#       B14F1·B15F1 序列化面零改动
.venv/bin/python -c "
import freegraph.runtime as rt
assert len(rt.__all__) == 32, rt.__all__   # 期望: 32（零新增公开符号）
print('runtime.__all__ =', len(rt.__all__))"
```

## 6. 零依赖 / 零出站门禁（SC-008）

```bash
.venv/bin/python -c "
import tomllib
with open('pyproject.toml','rb') as f: deps = tomllib.load(f)['project'].get('dependencies')
assert deps == [], deps; print('dependencies == []')"
# G28 断网门禁: 按仓库既有 CI 门禁脚本执行（零出站全绿）
```

## 参考

* 契约: `contracts/defer-gate-contract.md`（不变量 I-1…I-13 · 判定式 · join 等价映射）
* 数据模型: `data-model.md`（实体变更 · 冻结面 F-1…F-9）
* 研究决策: `research.md`（R-1 接线裁决 · R-2 Send/goto 时序 · R-3 上限口径 · §8 探针台账）
