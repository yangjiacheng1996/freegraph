# Quickstart: B5F1 · Channel 抽象 + `LastValue` + `BinaryOperatorAggregate` + `EphemeralValue`

**Feature**: `B5F1` · **Spec**: [spec.md](./spec.md) · **Plan**: [plan.md](./plan.md)
**契约权威**: [contracts/channel-contract.md](./contracts/channel-contract.md) ·
**上游对照**: [contracts/upstream-parity.md](./contracts/upstream-parity.md)

> **本手册是「怎么验证 B5F1 交付到位了」的**可照抄**手册** —— 每条命令都可直接复制执行，
> 每条命令后都写了**期望输出**（形态，而非逐字）。
> ⚠️ **编号约定**：本手册的验收闸口用 **`V1`–`V9`**（**不与**「验收判据 **A1**–**A3**」撞名 ——
> 见 spec 追溯表的「编号多义提示」）。

---

## 0. 前置条件

### 0.1 环境准备（**一次性 · 四条命令** · 跨平台）

```bash
# ① 建 venv —— ⚠️ 必做：uv pip install 在无活动虚拟环境时报
#    "error: No virtual environment found" 并以退出码 2 失败（实测 · B3F1 的既有结论）
python3 -m venv .venv && . .venv/bin/activate        # Windows: .venv\Scripts\activate

# ② 开发期依赖组（pytest + packaging）—— PEP 735 · 不进发行包 / 不进 Requires-Dist
uv pip install --group dev

# ③ 发行形态（可编辑安装）
uv pip install -e .

# ④ 打印本手册用的解释器路径（确认是 venv 内的）
python3 -c "import sys; print(sys.executable); print(sys.version)"
```

**期望**：第 ④ 步打印的路径位于 `.venv/` 内；版本为 **CPython ≥ 3.11**。

### 0.2 本 feature **不需要** `langgraph`（沿用 B4F1 澄清 Q5）

```bash
# 仓库的依赖声明里 MUST NOT 出现 langgraph（运行时 / 发行元数据 / 开发期依赖组三处）
python3 - <<'PY'
import tomllib, pathlib
data = tomllib.loads(pathlib.Path("pyproject.toml").read_text())
proj, groups = data.get("project", {}), data.get("dependency-groups", {})
names = list(proj.get("dependencies", [])) + list(proj.get("optional-dependencies", {})) \
        + [d for v in groups.values() for d in v]
print("声明处的 langgraph 次数 =", sum("langgraph" in str(n) for n in names))
PY
```

**期望**：`声明处的 langgraph 次数 = 0`（本机是否装了 `langgraph` **不影响**本 feature 的任何判据）。

---

## 1. 覆盖语义 —— 无归约器的 key 被覆盖（P1 · **验收判据 A2** · SC-001）

```bash
python3 - <<'PY'
from freegraph.runtime import LastValue
ch = LastValue("llm_calls", int)
print("初始有值？", ch.is_available())          # False（覆盖型初始「无值」）
ch.update([1]); print("写 1 后 =", ch.get())     # 1
ch.update([2]); print("再写 2 后 =", ch.get())   # 2 ← 覆盖，不是累加
print("归约器 =", ch.reducer)                   # None（覆盖型不持有归约器）
PY
```

**期望**：`初始有值？ False` → `写 1 后 = 1` → `再写 2 后 = 2` → `归约器 = None`。

## 2. 归约语义 —— 归约器 `operator(current, new)`（P2 · **验收判据 A1** · SC-002 / SC-021）

```bash
python3 - <<'PY'
import operator
from freegraph.runtime import BinaryOperatorAggregate
ch = BinaryOperatorAggregate("messages", list, operator.add)
print("初始有值？", ch.is_available(), "初值 =", ch.get())   # True []（空值）
ch.update([["m1"]]); ch.update([["m2"]])
print("累积结果 =", ch.get())                               # ['m1', 'm2']
# 折叠基准：从**初始空值**起逐次折叠（SC-021）
base = list(); base = operator.add(base, ["m1"]); base = operator.add(base, ["m2"])
print("与空值起折一致？", ch.get() == base)                  # True
print("归约器是 operator.add 本身？", ch.reducer is operator.add)  # True（身份判定）
PY
```

**期望**：初值 `[]` · 累积 `['m1', 'm2']` · 与空值起折一致 `True` · 归约器身份 `True`。

## 3. 路由通道清空 —— 每 super-step 清空（P3 · **验收判据 A3** · SC-003 / SC-023）

```bash
python3 - <<'PY'
from freegraph.runtime import EphemeralValue
ch = EphemeralValue("route", str)
ch.update(["tool_node"])
print("清空前 =", ch.get())
ch.clear()
print("清空后有值？", ch.is_available())        # False
try:
    ch.get()
except Exception as e:
    print("清空后读取抛出 =", type(e).__name__)  # EmptyChannelError（不是 None）
ch.update(["other"]); print("清空后再写 =", ch.get())   # other（无残余状态）
PY
```

**期望**：`清空前 = tool_node` → `清空后有值？ False` → 读取抛 `EmptyChannelError` → `清空后再写 = other`。

## 4. 一步内多值冲突 ⇒ 显式失败（SC-006 / SC-025）

```bash
python3 - <<'PY'
from freegraph.runtime import LastValue, InvalidChannelUpdateError
ch = LastValue("k", int)
try:
    ch.update([1, 2])
except InvalidChannelUpdateError as e:
    print("抛出 =", type(e).__name__)
    print("结构化字段：key =", e.key, "· received =", e.received_count, "· expected =", e.expected_count)
    print("仍无值？", not ch.is_available())     # True（**先检测后写入** ⇒ 值不变）
PY
```

**期望**：抛 `InvalidChannelUpdateError`；`key = k` · `received = 2` · `expected = 1`；`仍无值？ True`。

## 5. 映射入口 —— schema → 通道（FR-012 · SC-008 / SC-019）

```bash
python3 - <<'PY'
import operator
from typing import Annotated, TypedDict
from freegraph.runtime import parse_state_schema, build_channel, build_channels
class S(TypedDict):
    messages: Annotated[list, operator.add]
    llm_calls: int
spec = parse_state_schema(S)
chs = build_channels(spec)
print("通道类型：", {k: type(v).__name__ for k, v in chs.items()})
print("保序？", list(chs) == list(spec.keys))
print("归约器是同一引用？", chs["messages"].reducer is operator.add)
ch = build_channel(spec.channels["llm_calls"])
print("单入口类型：", type(ch).__name__)
PY
```

**期望**：`{'messages': 'BinaryOperatorAggregate', 'llm_calls': 'LastValue'}` · 保序 `True` ·
归约器身份 `True` · 单入口 `LastValue`。

## 6. 零副作用 —— 导入无副作用 / 零环境变量 / 零出站（SC-005 · I-19）

```bash
python3 - <<'PY'
import sys
before = set(sys.modules)
import freegraph.runtime as rt
delta = sorted(m for m in set(sys.modules) - before
                if m.split(".")[0] not in sys.stdlib_module_names
                and not m.startswith("freegraph"))
print("非标准库增量 =", delta)          # []（MUST 为空）
print("导出符号 =", rt.__all__)
PY
```

**期望**：`非标准库增量 = []`；导出符号共 **12** 个（`Channel` / `LastValue` /
`BinaryOperatorAggregate` / `EphemeralValue` / `build_channel` / `build_channels` /
`EmptyChannelError` / `InvalidChannelUpdateError` + B4F1 的 4 个）。

> 📌 **口径说明**（2026-11-09 · 实现轮的演示手段订正 · **判据未变**）：
> 「非标准库」的判定 MUST 用**顶层包名**（`m.split(".")[0]`）⇒ 与既有夹具
> `tests/runtime/conftest.py` 的 `non_stdlib_delta` **逐字同构**。
> ⚠️ 用**全名精确匹配**会把标准库的**子模块**（`collections.abc` ·
> `typing.io` · `importlib._bootstrap` 等）误判为「非标准库」⇒ **演示手段**
> 与**判据**脱节（判据本身一直正确 —— CI 断言版用的是夹具口径）。

> ⚠️ **CI 断言版**（含环境变量 / 出站计数）由 pytest 的 `run_in_subprocess` 夹具执行 ——
> 见 §8 的 `pytest tests/runtime/test_channel_purity.py`。

## 7. 规模口径 —— 单通道操作不随 key 数增长（SC-022 · I-2）

```bash
python3 - <<'PY'
import gc
from typing import TypedDict
from freegraph.runtime import parse_state_schema, build_channels, Channel

def make(n):
    return TypedDict("S", {f"k{i}": int for i in range(n)})

refs = []
for n in (1, 1000):
    spec = parse_state_schema(make(n))
    ch = build_channels(spec)["k0"]
    refs.append(len(gc.get_referents(ch)))
    # ① 主判据 = 引用类型白名单（直接引用中不得出现 dict / SchemaSpec / 其它 Channel）
    bad = [type(r).__name__ for r in gc.get_referents(ch)
           if isinstance(r, (dict, Channel)) or type(r).__name__ == "SchemaSpec"]
    print(f"N={n:5d} 直接引用数={refs[-1]}  白名单违例={bad}")
print("⇒ 计数相等？", refs[0] == refs[1])
PY
```

**期望**：① **白名单违例 == 0**（每个 N 下都是空列表）⇒ 通道**结构上**不牵住其它通道 / 状态表；
② 两个计数**相等**（⚠️ **具体数值与实现相关** —— 槽位一改即变 ⇒ **判据是「相等」**，不是某个数字）。
> ⚠️ **计数相等**只是**辅助**判据（spec SC-022 ①③ · 裁定 17 ③）—— 实测「持有整张状态表」的违规实现
> 计数在 N=1 与 N=1000 时**同为 6** ⇒ **计数相等不蕴含「未持有状态表」** ⇒ **白名单才是主判据**。

## 8. 全量测试 + 覆盖率取证 + 独立验收脚本

```bash
# ① 全量测试（含 B4F1 的既有测试 ⇒ 本 feature MUST NOT 弄红它们）
pytest -q

# ② 本 feature 的测试单独跑
pytest -q tests/runtime/test_channel_semantics.py tests/runtime/test_channel_errors.py \
          tests/runtime/test_channel_mapping.py tests/runtime/test_channel_purity.py

# ③ 覆盖率取证（**开发期临时装** · MUST NOT 写进仓库依赖声明 · research D-13）
python3 -m pip install coverage            # ⚠️ 仅本机 · 不写进 pyproject.toml
python3 -m coverage run --branch -m pytest -q tests/runtime   # ⚠️ 必须 --branch（见下）
python3 -m coverage json -o /tmp/b5f1-cov.json
python3 -m coverage report --include="src/freegraph/runtime/*" --show-missing
#    ⇒ **三个数字都要记**（口径见 spec FR-019 ② / SC-015 · 澄清轮 Q14 · 裁定 17 ⑤）：
#      ① **本 feature 新增/修改的代码** —— channel.py / mapping.py 的 **行 100% / 分支 100%**（**阻断判据**）；
#         errors.py / __init__.py 只要求其**新增部分**被覆盖（**差分口径** · 见下）
#      ② **整包** src/freegraph/runtime/ 的覆盖率 —— **记录但 MUST NOT 阻断**
#         （B4F1 的既有模块从未设过覆盖率判据、无 100% 基线 ⇒ 本 feature 不承担其历史债）
#      ③ **差分口径** —— errors.py / __init__.py 的「新增部分」判定：
python3 - <<'PY'
import json, re, subprocess
cov = json.load(open("/tmp/b5f1-cov.json"))
for path in ("src/freegraph/runtime/errors.py", "src/freegraph/runtime/__init__.py"):
    diff = subprocess.run(["git", "diff", "-U0", "HEAD", "--", path],
                          capture_output=True, text=True).stdout
    added = set()
    for m in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", diff, re.M):
        start = int(m.group(1)); cnt = int(m.group(2) or 1)
        added.update(range(start, start + cnt))
    f = cov["files"][path]
    miss_lines = added & set(f.get("missing_lines", []))
    miss_br = [b for b in f.get("missing_branches", []) if b[0] in added]
    print(f"{path}: 新增行={len(added)} 未覆盖新增行={sorted(miss_lines)} 未覆盖新增分支={miss_br}")
    # ⇒ 两个列表都必须为空
PY
#    ⇒ 把这段输出**原样粘贴**进 manual-verification.md 的第 3 节
#
#    ⚠️ **三条取证纪律**（裁定 17 ⑤ · research D-17 实测）：
#      ① 分支覆盖 **必须** 用 --branch（否则 report **不输出 Branch 列** ⇒ 分支覆盖无从判定）
#      ② 文件级 report **无法**区分「既有行」与「新增行」⇒ 不能单独作「新增部分」的判据
#      ③ 「新增部分」**必须**走上面的差分口径

# ④ 独立验收脚本（一条命令跑完全部判据 · 零第三方依赖）
python3 harness/verification/B5F1/acceptance.py
python3 harness/verification/B5F1/acceptance.py --record /tmp/b5f1-record.md   # 五段式片段
```

**期望**：① 全绿；② 全绿；③ 行/分支 **100%**；④ 退出码 **0**（PASS）。

## 9. 冻结面审计（SC-011 / SC-012 / SC-023）

```bash
# ① 公开面零变更（契约层 18 个 / 门面 7 个）
python3 - <<'PY'
import freegraph.contracts as c, freegraph.graph as g
print("契约层符号数 =", len(c.__all__), "· 门面符号数 =", len(g.__all__))
PY

# ② 兼容矩阵零新增行 + 层注册表零改动 + 门禁编号仍为 30
git diff --stat -- README.md specs/b3f1-scaffold-ci-gates/contracts/layer-registry.md
awk '/^## 0\./,/^## 1\./' specs/b3f1-scaffold-ci-gates/contracts/architecture-gates.md \
  | grep -c '^| \*\*G'   # ⇒ 30（**只数 §0「门禁总览」表** —— 全文另有 §2 的逐条引用）

# ③ 既有 C4 / C8 挂载点 MUST NOT 被改成 landed（spec 追溯表 · 登记项 R-1）
grep -n "not-landed" tests/contracts/test_contract_regressions.py
```

**期望**：① `18` / `7`；② `git diff --stat` **无输出**、门禁编号计数 **30**（⚠️ 门禁总表在 `specs/b3f1-scaffold-ci-gates/contracts/architecture-gates.md` 的 §0「门禁总览」—— **不在** `_gatekit.py` 里）；③ 仍为 `status=not-landed`。

---

## 10. 人工验证记录（SC-013）与验收闸口

### 10.1 记录落点与五段式

落 **`harness/verification/B5F1/manual-verification.md`**，五段式（宪法原则 V）：

| # | 段 | 内容 |
|---|---|---|
| 1 | **环境** | Python 版本 / 平台 / 包版本 / 依赖闭包实测 |
| 2 | **步骤** | 照本手册 §1–§9 的**可复制**命令 |
| 3 | **实际输出** | 粘贴**真实**输出（§8 ③ 的覆盖率输出 MUST 在此）—— **MUST NOT** 伪造 |
| 4 | **结论** | 逐条对照 **A1–A3** + 内部 SC；**不适用**的子项**显式记一句** |
| 5 | **遗留问题** | 已知限制与其归属 feature（如 **DR-1** `__eq__` / **DR-2** 类型文本） |

并 MUST 含**来源覆盖表**（宪法原则 VIII）：每条判据标注来源
（上游 `路径:行号` + 核实版本 `langgraph 1.2.11` / 澄清条号 / 宪法条款号）。

### 10.2 验收闸口（`V1`–`V9`）

| 闸口 | 内容 | 对应判据 / SC |
|---|---|---|
| **V1** | 覆盖语义：`LastValue` 连续两次写入 ⇒ 读到**末值** | **验收判据 A2** · SC-001 |
| **V2** | 归约语义：`BinOp` 写入序列 == **从空值起**的逐次归约 | **验收判据 A1** · SC-002 / SC-021 |
| **V3** | 路由清空：`EphemeralValue.clear()` ⇒ **无值**（抛错，不返回 `None`） | **验收判据 A3** · SC-003 |
| **V4** | 冲突显式失败：一步内多值 ⇒ `InvalidChannelUpdateError` + **值不变** | SC-006 · SC-025 |
| **V5** | 可判定性：「无值」与「值为 `None`」严格可分；清空后**一律**无值 | SC-004 · SC-023 |
| **V6** | 映射正确：`build_channel(s)` 的类型 / 保序 / 归约器**身份** | SC-008 · SC-019 |
| **V7** | 纯净性与规模：属性集 ⊆ 4 项；引用数与 key 数**无关**；浅引用 | SC-009 · SC-022 · SC-025 |
| **V8** | 零副作用：导入无副作用 / 零环境变量 / 零出站；依赖三处零新增 | SC-005 · SC-012 |
| **V9** | 交付面：覆盖率 **100%**（行 + 分支）+ 独立验收脚本 **PASS** + 人工记录五段式 | SC-015 · SC-027 · SC-013 |

> **⚠️ 未闭合项须显式登记**（原则 V）：「门禁 3 / 4 / 5 的 C4 回归 · C8 回归 · fake 模型轮 ·
> 真实模型轮」在本 feature **物理不可达成**（无图可跑）⇒ MUST 记入 **登记项 R-1** 并请发起者追认
> （承接方：**B5F2** / **B8F1** / **B7F2** / **B7F3** / **B25F1**）。

---

## 11. 常见问题

| 症状 | 原因 | 处理 |
|---|---|---|
| `ImportError: cannot import name 'Channel'` | 装的是**旧版本**发行包 | 重新 `uv pip install -e .`（§0.1 ③） |
| 覆盖率报告里 `channel.py` 分支 < 100% | 缺「不可实例化类型」/「抽象容器映射」/「归约失败」等分支用例 | 对照 spec FR-006 ①②③ · FR-007 ② · FR-008 补用例 |
| `sys.modules` 增量不为空 | 测试**同进程**断言（pytest 已 import 大量模块） | MUST 在**子进程**里断言（复用 `tests/runtime/conftest.py` 的 `run_in_subprocess`） |
| 验收脚本报「环境未就绪」（退出码 2） | 当前环境**未安装** freegraph 且脚本跑了 `--require-installed` | 去掉该参数（两态运行会自动测源码树）· 或先 `uv pip install -e .` |

---

## 12. 增量验证场景（2026-12-06 · 通道面扩容 · 闸口 V10–V16）

> 本节 = 增量（spec FR-101…FR-111 / SC-101…SC-112 · plan I-1…I-6）的**验证手册**；
> 基线闸口 V1–V9（§10.2）继续有效。实体形状的唯一权威 = [data-model.md](./data-model.md) §7；
> 决策依据 = [research.md](./research.md) §4（D-18…D-25）。**未实现前本节全部不可跑**
> （实现轮 W1–W9 落地后按序执行）。

### 12.0 前置（增量）

- 环境同 §0.1；**差分实跑**需 dev 环境装 `langgraph==1.2.11`（CI differential 组同款）——
  未装 ⇒ 差分用例**缺席即 skip**（skip ≠ pass ⇒ 记入人工验证记录「遗留问题」节）。
- 新模块就位：`src/freegraph/runtime/{overwrite,defer_channels,optional_channels}.py`（W1/W3/W4）。

### 12.1 V10 · `LastValueAfterFinish` 通道级语义（SC-101 · FR-101）

**步骤**（dev Python · 直接构造通道对象 —— **不依赖全局 finish 接线** · FR-111）：

1. 构造 → `is_available()` 为**假**、`get()` 抛 `EmptyChannelError`（finish 前不可用）；
2. `update([v1])` → `update([v2])` ⇒ 内部存**末值** `v2`（**多值不报错**：`update([v1, v2])`
   单调用亦取末值 · 怪癖断言）；
3. `finish()` ⇒ 返真 · `is_available()` 为**真** · `get()` == 末值；
4. **finish 后再写入** ⇒ `is_available()` 回到**假**（`update` 复位 `finished` · I-24）；
5. `finish()` + `consume()` ⇒ 返真且**双槽清除**（再 `finish()` 返假 ·「可用后即清除」）。

**期望**：5 步全符合（命中率 100%）；`checkpoint()` 载荷 == `(value, finished)` 二元组、
无值时 == `_MISSING`。

### 12.2 V11 · 屏障双类（SC-102 / SC-103 · FR-102 / FR-103）

1. `NamedBarrierValue(key, T, names={"a","b"})`：`update(["a"])` ⇒ 不可用；`update(["a"])`
   重复 ⇒ **不重复记账**（返回值假）；`update(["c"])` ⇒ 抛 `InvalidUpdateValueError`
   （`reason == "not_in_names"` · 消息含上游要点）且 `seen` 不变；`update(["b"])` ⇒
   可用 · **`get()` 返回 `None`**（怪癖 · 放行是信号非值）；`consume()` ⇒ 复位；
2. **空 `names`** ⇒ 构造后即可用（空真边界 · I-25）；
3. `NamedBarrierValueAfterFinish`：全收后 `get()` 仍抛错（未 `finish`）⇒ `finish()` ⇒
   `get()` 返 `None` · `is_available()` 真 ⇒ `consume()` 复位双槽；
4. **B7F4 零改动**：既有触发层屏障测试（`tests/runtime/` 的 B7F4 场景 + 既有差分）
   **全绿且断言修改数 == 0**（SC-103）。

### 12.3 V12 · `Overwrite` 哨兵 + binop 覆盖处理（SC-105 · FR-105）

1. `BinaryOperatorAggregate`（`operator.add` + list）：`update([Overwrite(value=["b"]), …])`
   ⇒ 值 == `["b"]` 且**归约器调用次数增量 == 0**（覆盖而非归约）；
2. 同批**第二个** `Overwrite` ⇒ 抛 `InvalidUpdateValueError(reason="double_overwrite")`
   （消息 == 上游要点 `Can receive only one Overwrite value per super-step.`）；
3. **怪癖**：同批 `[x, Overwrite(...), y]` ⇒ 最终值 == Overwrite 包装值（`y` 被跳过；
   `x` 在 Overwrite **之前**已照常归约 —— binop 口径 · I-28）；
4. **三形态**各 ≥ 1 例：dataclass 实例 / `{"__overwrite__": v}` / `{"value": v, "type":
   "__overwrite__"}`（JSON 剥型）；
5. 既有分支不回归：空值推导 / 首值直存 / 逐个归约（基线 SC-002 / SC-007 全绿）。

### 12.4 V13 · 可选四类怪癖（SC-104 · FR-104）

1. `AnyValue`：`update([])` ⇒ **有值则清除返真**（登记例外 · I-27）；多值取末值不报错；
2. `UntrackedValue`：`guard=True`（缺省）多值 ⇒ `InvalidUpdateValueError(reason=
   "guard_multi_value")`；`guard=False` ⇒ 取末值；`checkpoint()` **恒 `_MISSING`**、
   `copy()` **保值**（I-31）；
3. `Topic`：`accumulate=False` ⇒ 第二次 `update` **开头先清**（第一次的值消失 · 怪癖）；
   `accumulate=True` ⇒ 跨调用累积；`update([[1,2],3])` ⇒ 一层摊平 == `[1,2,3]`；空 ⇒
   `get()` 抛 `EmptyChannelError`（**实例** · 带 `key`）；
4. `DeltaChannel`：`reducer(state, [w1,w2])` **批式**签名（收集器断言第二参是 list）；
   批内 Overwrite ⇒ **整批被取代**（与 binop 的「之前照常归约」**不同** · I-28）；
   `snapshot_frequency=0` ⇒ 构造抛 `ValueError`；`checkpoint()` 恒 `_MISSING`。

### 12.5 V14 · 零依赖门禁（SC-107 · FR-107）

```bash
pytest tests/runtime/ -q -k "import or dependency or 零"   # 既有 + 新增门禁用例
```

**期望**：新模块 AST 第三方 import 数 == 0 · 导入 `freegraph.runtime` 后子进程
`sys.modules` 增量非标准库 == 0（复用 `run_in_subprocess` 夹具）· `dependencies = []`
不变（`pyproject.toml` 核验）。

### 12.6 V15 · 冻结面审计（SC-108 / SC-110 · 承接义务 ①③）

1. `runtime.__all__` == **32**（集合 = 基线 23 + §7.11 的 9 符号）——
   `_runtime_export_manifest.py` 与计数断言**同批更新**（拆分而不删）；
2. G7 == 27 · G15 == 10 · COMPAT 机读段 33 行不变（`pytest tests/facade tests/gates -q` 全绿）；
3. 既有三类通道断言**修改数 == 0** 且全绿（SC-106）；纯度白名单按 §7.10 注册表扩展
   （`EphemeralValue.guard` 先例形态）；
4. `binary-criterion.md` §2 / §3 既有行未改 · DeltaChannel 批式归约**增行**已落（FR-108 ③）。

### 12.7 V16 · 差分实跑（SC-109 · FR-109）

```bash
# dev 环境（装 langgraph==1.2.11）：
pytest tests/differential/test_b5f1_channels_parity.py -q
```

**期望**：每个新通道类 ≥ 1 场景入**固化判定表**（判词 SAME / DIFF / STRICTER · 每场景带
上游 `路径:行号`）· 5 处怪癖场景 + 空 `names` 空真 + Overwrite 三形态 + 协议面三方法
（`checkpoint` / `from_checkpoint` / `copy` 通道级往返）全覆盖 · 未装 langgraph 时
**缺席即 skip**（机制回归绿）。

### 12.8 全量 + 覆盖率 + 验收脚本（SC-112）

```bash
pytest tests/ -q                                        # 全量（基线 + 增量）
python harness/verification/B5F1/acceptance.py --record /tmp/b5f1_incr_record.md
```

**期望**：全量全绿（skip 仅限差分缺席档）；`acceptance.py` 新通道断言全绿 + 覆盖率取证
（新模块行/分支 100% · `--branch` + 差分口径 · 裁定 17 ⑤）；`--record` 片段含五段式；
人工验证记录同批更新（来源覆盖表新增条目全部带 2026-12-06 档锚点）。
