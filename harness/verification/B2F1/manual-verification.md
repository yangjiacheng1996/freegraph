# B2F1 · 5 个协议（4 类可插拔协议 + `CompiledGraph`）+ 5 个纯数据类 —— 人工验证记录

**feature**: B2F1（**5 个协议**：4 类可插拔协议 `NodeFunc` / `Checkpointer` / `TraceSink` / `Store` + `CompiledGraph`；**5 个纯数据类**：`Graph` / `Node` / `Edge` / `Span` / `TraceQuery`）
**验收依据**: `specs/b2f1-contracts-protocols/spec.md` · `plan.md` · `tasks.md`
**验收指南**: [`specs/b2f1-contracts-protocols/quickstart.md`](../../../specs/b2f1-contracts-protocols/quickstart.md)
**记录日期**: 2026-11-06
**记录人**: 实现者（单人串行推进 · 立项书 §5.2）

> **📌 本文件状态 = 已回填（2026-11-06）**
> 按宪法原则 V 与 `harness/verification/README.md` 的五段式（环境 / 步骤 / 实际输出 /
> 结论 / 遗留问题）组织。第 3 节的「实际输出」已粘贴**真实输出**（非「符合预期」）。
> **未回填前，本 feature MUST NOT 宣布完成**（原则 X「MUST NOT 在清单缺项的情况下宣布
> 该特性完成」）——本轮回填已完成，该前置条件已解除。
> **仍待补齐的项**：§3.7（3.11 / 3.13 / 3.14 三档多版本实测）——本机只装了 CPython
> **3.12.3**，已显式记入 §7 遗留问题 7（**不伪造**输出）。

---

## 1. 环境

| 项 | 实际值 |
|---|---|
| 本机 Python | **3.12.3**（`/usr/bin/python3.12`；CPython） |
| 隔离 venv Python | **3.12.3**（`python3 -m venv /tmp/fg-verify`）—— ⚠ **本机只装了 3.12**（`ls /usr/bin/python3.*` 仅有 `python3.12`），故**最低支持版本 3.11 的隔离实测未执行**（见 §7 遗留问题 7） |
| 平台 | `Linux 6.8.0-139-generic x86_64 GNU/Linux`（`Linux-6.8.0-139-generic-x86_64-with-glibc2.39`） |
| freegraph 版本 | **0.0.3**（`pyproject.toml` 的 `version`） |
| pytest 版本 | **7.4.4**（本机）/ **9.2.0**（隔离 venv 内 `pip install pytest` 后执行 §3.9） |
| mypy 版本 | **2.4.1**（隔离 venv `/tmp/mypy-venv`，`compiled: yes`）—— ⚠ **本机主环境未安装 mypy** ⇒ `test_protocols.py` 的 SC-004 静态类型检查用例在本机 **`skip`**（见 §3.1 的 skip 说明）；**附加 D** 用隔离 venv 里的 mypy 实跑（§3.10） |
| `requires-python` | **`>=3.11`**（实测一致） |
| 基础安装的包清单 | **`['freegraph']`**（隔离 venv 的 `pip list` 实测——除 `pip` 自身外**无任何第三方包**） |
| 依赖闭包 | **空集 `[]`**（实测：`importlib.metadata.requires` 递归展开 ⇒ `基础安装闭包: []`）⇒ 许可证白名单校验恒通过 |

> **多版本实测**：若在 3.11 / 3.12 / 3.13 / 3.14 上各建裸 venv 复跑，请把四档结果一并记入
> 本节（B1F1 的做法），并在第 5 节记「最低版本下限」的结论。
> **本轮未做四档复跑**——本机只装了 CPython **3.12.3**（3.11 隔离实测**未执行**，已记入 §7）。

---

## 2. 步骤

**最快的入口 —— 本 feature 的可运行验收脚本**（把本文的验收判据落成可判定断言）：

```bash
python3 harness/verification/B2F1/acceptance.py                    # 跑全部（119 条断言）
python3 harness/verification/B2F1/acceptance.py --record out.md    # 同时生成五段式记录片段
```

> 该脚本**只 import Python 标准库**（零第三方依赖）；环境**未安装** freegraph 时自动注入
> `<repo>/src` 测源码树，「依赖闭包为空集」那条判据标「◌ 环境未就绪」（**不判失败**）。

照 `quickstart.md` 第 1–3 节执行：

| 步 | 命令 | 对应判据 |
|---|---|---|
| 1.1 | `python3 -m pytest tests/contracts -q` | 全量单测 |
| 1.2 | `python3 -m pytest tests/contracts/test_protocols.py -q` | A1 · SC-001 / SC-004 / SC-007 |
| 1.3 | `python3 -m pytest tests/contracts/test_graph.py -q` | A1 · SC-013 / SC-019 |
| 1.4 | `python3 -m pytest tests/contracts/test_span.py -q` | A1 · SC-014 / SC-016 / SC-018 |
| 1.5 | `python3 -m pytest tests/contracts/test_architecture.py -q` | A2 / A3 · G1–G13 |
| 1.6 | `python3 -m pytest tests/contracts/test_types.py -q` | B1F1 回归（四类型未受影响） |
| 1.7 | `python3 -m pytest tests/contracts/test_errors.py -q` | B1F1 回归（异常体系未受影响） |
| 2.1 | 建 venv（3.11）→ `pip install .` → `pip list` | A2 · SC-002 · **零依赖** |
| 2.2 | 依赖闭包脚本（`importlib.metadata.requires` 递归展开） | A2 · SC-002 · G3 |
| 2.3 | `import freegraph.contracts` + 导入耗时脚本 | A2 · SC-002（< 300 ms） |
| 2.4 | 两条 `sys.modules` 清单 | A2 · SC-002 · G1 |
| 2.5 | 静态门禁脚本（G2 / G5 / G8 / G10 / G12）——**其余门禁（G4 / G6 / G9 / G11 / G13）见 `tests/contracts/test_architecture.py`** | A3 · SC-003 / SC-017 / SC-020 |
| 3 | 冒烟脚本（亲手用一遍 5 个协议 + 5 个数据类） | US1–US5 验收场景 |
| 附加 A | （可选）4 个 Python 版本各建裸 venv 装包 + 全量单测 | 最低版本下限 · 零依赖 |
| 附加 B | （可选）发行产物纯度门禁 + wheel METADATA 复核 | 发布门禁 · §9.1 门禁 7 |
| 附加 C | （可选）`FREEGRAPH_TEST_INSTALLED=1` 下跑全量单测（**测发行产物**而非源码树） | B3F1 CI 前置 |
| 附加 D | （可选）mypy 对 `tests/contracts/fixtures/external_impl.py` 跑一次 | SC-004 · **静态类型检查** |

---

## 3. 实际输出

> 以下 MUST 是**真实输出**（非「符合预期」）。未回填处保留 `_待填_`。
>
> **⚠ 骨架里的预填块（§3.3 / §3.4 / §3.5 / §3.6）是「期望输出」样例**（抄自
> `quickstart.md` §2.2–§3 的期望输出）——**不是实测输出**。人工执行后 MUST 用
> **真实输出**替换对应块；**MUST NOT** 把预填的期望输出当作实测输出粘贴
> （否则「实际输出」栏就名存实亡，违反原则 V 的「人工验收是最终验收标准」）。

### 3.1 本地单测（源码树，免安装，Python 3.12.3）

```text
$ python3 -m pytest tests/contracts -q
278 passed, 6 skipped in 1.76s
```

分文件：

```text
$ python3 -m pytest tests/contracts/test_protocols.py -q
38 passed, 1 skipped in 0.14s

$ python3 -m pytest tests/contracts/test_graph.py -q
25 passed in 0.10s

$ python3 -m pytest tests/contracts/test_span.py -q
26 passed in 0.13s

$ python3 -m pytest tests/contracts/test_architecture.py -q -rs
108 passed, 5 skipped in 1.29s
```

**skip 的实测明细**（`pytest -q -rs` 的原始末两行）：

```text
SKIPPED [5] tests/contracts/test_architecture.py:878: freegraph 未安装（无 dist-info 元数据）——依赖闭包门禁须在隔离环境执行（见 quickstart.md §2.2 / T023）
SKIPPED [1] tests/contracts/test_protocols.py:360: mypy 是**开发期工具**且 `freegraph` 未安装 ⇒ 该判据不可执行（本机未装 mypy；SC-004 的静态类型检查用例据此 skip，兜底的注解结构断言仍会跑）
```

> **skip 的含义 MUST 写明**：① G3 依赖闭包 —— 本机未装 freegraph 时恒 skip（**已在隔离环境真跑**，
> 见 §3.3）；② SC-004 的 mypy 用例 —— 本机未装 mypy 时 skip（**兜底的注解结构断言仍须通过**——
> 实测 `test_protocols.py` 的其余 38 个用例全绿；**附加 D** 已用隔离 venv 的 mypy 实跑，见 §3.10）。

### 3.2 隔离环境安装（§2.1）—— **零第三方依赖**

```text
$ /tmp/fg-verify/bin/pip list
Package   Version
--------- -------
freegraph 0.0.3
pip       24.0
```

> **与期望一致**：装完 freegraph，site-packages 里**只有 freegraph 自己**（`pip` 是 venv 自带）。

### 3.3 G3 · 依赖闭包（§2.2）

```text
基础安装闭包: []
OK: 基础安装依赖闭包为空（零第三方运行时依赖）
```

### 3.4 SC-002 · 导入成功且耗时在预算内（§2.3）+ G1 惰性（§2.4）

```text
import OK
耗时 0.11 s / 0.10 s / 0.10 s（三次实测，墙钟含解释器冷启动）
OK: 在 300 ms 预算内

--- import freegraph ---
['freegraph']
--- import freegraph.contracts ---
['freegraph', 'freegraph.contracts', 'freegraph.contracts.errors', 'freegraph.contracts.graph', 'freegraph.contracts.protocols', 'freegraph.contracts.trace', 'freegraph.contracts.types']
```

> 契约层导入后**只加载契约层自身的子模块**，**不含任何内部层模块**（`freegraph.runtime` /
> `freegraph.graph` / `freegraph.persistence` / `freegraph.observability` 一个都不在清单里）。
> **公开符号面实测恰为 18 个**（隔离 venv 内 `len(freegraph.contracts.__all__)` = 18）。

### 3.5 静态门禁（§2.5）

```text
内部 import: []
第三方 import: []
OK: 契约层零内部 / 零第三方 import
OK: 署名头齐备
OK: 协议纯抽象
标记为权威的清单文件: [PosixPath('specs/b2f1-contracts-protocols/contracts/public-api.md')]
OK: 公开符号面唯一权威
矩阵缺失的符号: [] | 重复行: [] | 列数不足: [] | 来源不合规: []
OK: 兼容矩阵逐符号覆盖 18 个
```

> 每条均为 `OK:`，与期望一致。**G9 / G11 / G13 的完整判定见 `test_architecture.py`
> 的运行结果**（§3.1）——此处不重复粘贴。
> **G8 的判定口径与 `contracts/architecture-gates.md` G8 同口径**（逐符号**恰有一行** + 四列齐全 +
> 行内来源行号**只对「有上游同名符号」者**成立）；**既有 8 行按 FR-017 逐字不动**，其来源以矩阵章节的
> 「证据来源」小节为准 ⇒ **不**对既有 8 行断言行内行号。

### 3.6 冒烟：亲手用一遍协议与数据类（§3）

```text
isinstance TraceSink: True
isinstance Checkpointer: False
isinstance Store: False
节点名: ['a', 'b']
别名缺省同 id: b
条件边: True route
start s1 a
end   s1 2026-11-06T10:00:01+00:00
同 id: True | 开始快照的 end_time 仍为空: True
不可哈希: TypeError
查询: r1 None None None None
```

> **形态与次序**是判据；具体 repr / 时间串以实现为准。
> （`start` / `end` 两行出现在上表之前，是因为冒烟脚本里 `sink.on_span_start(s0)` 在
> 打印节点名**之前**执行——与 `quickstart.md` §3 的脚本顺序一致。）

### 3.7 附加 A · 多 Python 版本 × 零依赖 × 全量单测（可选）

```text
_未执行_（本机只装了 CPython 3.12.3；3.11 / 3.13 / 3.14 三档**未实测**——已记入 §7 遗留问题 7）
```

### 3.8 附加 B · 发行产物纯度 + wheel METADATA（可选）

```text
$ python3 harness/scripts/check_dist_purity.py
[纯度门禁] ✅ freegraph-0.0.3-py3-none-any.whl（wheel）——仅含包代码与必要元数据
[纯度门禁] ✅ freegraph-0.0.3.tar.gz（sdist）——仅含包代码与必要元数据

[纯度门禁] 2 个产物全部干净，可以发布。
```

> 复用仓库已有的 `dist/` 产物（本 feature **零**新增第三方依赖 ⇒ 依赖登记表不变）。

### 3.9 附加 C · 全量单测跑在**发行产物**上（可选）

```text
$ FREEGRAPH_TEST_INSTALLED=1 /tmp/fg-verify/bin/python -m pytest tests/contracts -q -rs
283 passed, 1 skipped in 1.96s
```

> **测的是发行产物而非源码树**（`FREEGRAPH_TEST_INSTALLED=1` ⇒ `conftest.py` 跳过 `src/` 注入）。
> 与 §3.1 的 **278 passed / 6 skipped** 相比：**多了 5 个用例**——正是 G3 依赖闭包门禁的
> 5 条断言（**本机未装 freegraph ⇒ 恒 skip**；隔离 venv 里**已安装** ⇒ 真跑通过）。
> 剩余的 1 个 skip 仍是 **mypy**（隔离 venv 未装 mypy）。

### 3.10 附加 D · mypy 静态类型检查（SC-004）

```text
$ MYPYPATH=src /tmp/mypy-venv/bin/python -m mypy --strict tests/contracts/fixtures/external_impl.py
Success: no issues found in 1 source file

$ MYPYPATH=src /tmp/mypy-venv/bin/python -m mypy --strict src/freegraph/contracts
Success: no issues found in 6 source files

$ /tmp/mypy-venv/bin/python -m mypy --version
mypy 2.4.1 (compiled: yes)
```

> **本机主环境未装 mypy** ⇒ `test_protocols.py` 的 SC-004 用例在本机 **`skip`**（原因已写明于
> §3.1）；本块用**隔离 venv 里的 mypy 2.4.1** 实跑 ⇒ **判据本身已实跑通过**。
> **协议一致性断言**（把三个夹具实现传给**形参标注为协议类型**的函数 ⇒ mypy 静态校验其可赋值性）
> 落在夹具的 `prove_conformance_with_concrete_implementations()`，由本块的 `--strict` 一并覆盖。

---

## 3.x 补充验收（2026-11-11 · **B9F1 破 L1 冻结面的返工后** · **发起者验收**）

> **背景**：**B9F1** 为支持**命令列表**形态（上游 `ToolNode` **自身即用** · `langgraph/prebuilt/tool_node.py:890-920`），
> **经发起者特批**放宽了 L1 的 `NodeFunc.__call__` 返回联合
> （`StateDict | Command | None` ⇒ **`StateDict | Command | list[Command | StateDict] | None`）
> ⇒ **本 feature 的契约面**（`spec.md` FR-001 · `contracts/public-api.md`）随之改写 ⇒
> **本记录中记载旧签名的部分已失效** ⇒ 故在返工后**重新验收**。

### 步骤与实际输出（**发起者于 2026-11-11 亲自执行**）

```text
$ .venv/bin/python harness/verification/B2F1/acceptance.py
── B2F1 人工验收 汇总 ──
硬断言 124 条 · 通过 124 · 失败 0
结论：PASS
  · 耗时 0.3s
```

### 结论

- **三个已落地 feature 的验收脚本全绿**（B2F1 **124/124** · B2F2 **76/76** · B7F1 **104/104**）
  ⇒ **L1 公开签名变更未破坏任何既有验收判据**；
- ⚠️ **B2F1 的 SC021**（「兼容矩阵逐符号覆盖公开符号面（**18** 个）」）**自 B2F2 落地起即已过期**
  （矩阵**合法地**增补了门面的 **5** 个符号 ⇒ 矩阵共 **23** 行）⇒ 已按「**补齐过期**」修复
  （期望值补为 `18 ∪ 门面新增 5 = 23` ⇒ 断言**恢复为真**、**非放宽**）⇒ **与本次返工无关**
  （矩阵的**符号集合**返工前后**完全相同**）；
- **本记录由发起者验收并确认**（**实施者未代签**）⇒ 依据：B9F1 的 `plan.md` 登记项 **R-8 ③**。


## 4. 结论

**已回填（2026-11-06 · 实现者单人串行推进）**。逐条对照 A1–A4（见下表）+ SC-001…SC-021 的关键项：

| 判据 | 结果 | 证据 |
|---|---|---|
| **A1 协议齐全**（5 协议 + 5 数据类全部存在且可导入 · SC-001） | ✅ 通过 | §3.1 / §3.6；隔离 venv 内 `len(__all__)` = **18** |
| **A2 契约层可被单独消费**（隔离环境导入无副作用 · 依赖闭包为空集 · SC-002） | ✅ 通过 | §3.2（`pip list` 只有 `freegraph`）/ §3.3（闭包 `[]`）/ §3.4（导入 **0.10–0.11 s** < 300 ms；`sys.modules` 只有契约层自身子模块） |
| **A3 ARCH-2 通过**（AST 断言零内部依赖、零 `langchain*` import · SC-003） | ✅ 通过 | §3.5（内部 import `[]`、第三方 import `[]`）+ §3.1（`test_architecture.py` 108 passed） |
| **A4 D11 已批准且三项修订全部落地**（C27 条目 / C23 字段约定 / C22 标识约定 · SC-005 / SC-006） | ✅ 通过 | `contracts/public-api.md` §2（C22 / C23 / C27 行）+ §3；机械核对：C27 → `TraceQuery` 5 字段；C23 → `Span` 11 字段含必带四项；C22 → `RunConfig` 四字段且**不含** `run_id` |
| 公开符号面**恰 18 个**（SC-001 / SC-017） | ✅ 通过 | §3.4（`__all__` = 18）；G7 两段断言（子集段 + 集合相等段）全绿 |
| 协议**纯抽象** + 结构化子类型判定可用（SC-007 / G10 / G11） | ✅ 通过 | §3.1（G10 / G11 断言）；缺方法变体逐个判**假** |
| 四个数据类**统一不可哈希** + 字段级相等（SC-019） | ✅ 通过 | §3.1（`test_graph.py` / `test_span.py`）+ §3.6（`不可哈希: TypeError`） |
| `Span` **不可变** + 结束收同 `id` 新实例 + 开始快照不被改写（SC-016） | ✅ 通过 | §3.6（同 id: True \| 开始快照的 end_time 仍为空: True）+ `test_span.py` 的 `replace` 断言 |
| `Span` / `TraceQuery` **100% 可 JSON 序列化**（SC-011） | ✅ 通过 | §3.1（`json.dumps(asdict(span))` 与 span 列表整体序列化两条断言） |
| 四份交付物已落盘且**权威唯一**（SC-020） | ✅ 通过 | §3.5（G12：权威清单文件数 = 1，指向 B2F1 的 `public-api.md`） |
| 兼容矩阵**逐符号**覆盖本层 10 个符号（SC-021） | ✅ 通过 | §3.5（G8：18 个符号逐个恰有一行、四列齐全、来源合规）+ `README.md` 的「API 兼容矩阵」章节 |
| 冻结对照表覆盖 **C1–C27 全 27 条**、遗漏 0（SC-006） | ✅ 通过 | `contracts/public-api.md` §2（已冻结 15 + 挂起 12 = 27；「修订」列 4 条独立标注）；与 Q8 §3.4 逐条对照**差异数 = 0** |

**关于「不适用」子项**（MUST 显式记一句，非忽略）：

- **原则 III**（`harness/demo/target.py` 原样可跑）—— 本 feature **不交付**公开门面与运行时，
  分别归 **B2F2** / **B7F3**；
- **原则 V 的「双跑」子项**（fake 模型 + 真实模型各跑一遍）—— 本 feature **无运行时、无模型调用**；
- **原则 II 的 C4 / C8 两条回归测试** —— 分别归 **B5F2** / **B8F1**；
- **G8 的逐符号兼容矩阵覆盖** —— 本 feature **已填入本层 10 行**（FR-017 / SC-021）；**全库**矩阵的补全与定稿归 **B24F1**；`THIRD_PARTY_NOTICES` 因零新增依赖**无需新增登记**
  （本 feature **零**新增第三方依赖 ⇒ `THIRD_PARTY_NOTICES` **无需新增登记**）。
- **附加 A（3.11 / 3.13 / 3.14 三档多版本实测）** —— 本机只装了 CPython **3.12.3**，
  **最低支持版本 3.11 的隔离实测未执行**（已记入 §7 遗留问题 7 ⇒ 归 **B3F1** 的 CI 矩阵）。

---

## 5. 冻结记录（SC-006 / SC-020 / FR-013）

> 本节内容 MUST 与 `specs/b2f1-contracts-protocols/contracts/public-api.md` 一致——
> **该文件是冻结面的唯一规范源**（并**取代** B1F1 的同名文件，后者作为历史快照保留）。
> **本记录是后续 30 个 feature 的唯一引用基准。**

### 5.1 公开符号面（恰 18 个）

见 `public-api.md` §0。**新增的 10 个**：

| # | 符号 | 表示形态 | 冻结要点 |
|---|---|---|---|
| 9 | `NodeFunc` | **协议**（`Protocol` + `runtime_checkable`，纯抽象） | `__call__(state: StateDict) -> StateDict \| Command \| None` |
| 10 | `Checkpointer` | **协议**（6 方法，纯抽象） | 方法集恰为六个；**方法名与参数名已冻结**（`config` / `thread_id`）；读写面承载检查点标识；载荷为纯数据；**返回类型与载荷形状挂起 B14F1** |
| 11 | `TraceSink` | **协议**（3 方法，纯抽象） | `current_span()` 无当前 span 时返回**空值**（不抛异常） |
| 12 | `Store` | **协议**（6 方法，纯抽象） | 按 (命名空间, 键) 寻址；**方法名与参数名已冻结**（`namespace` / `key` / `value` / `namespace_prefix` / `prefix` / `ops`，**逐字镜像上游 LangGraph 1.2.11**）；**v1 无实现**；载体形态挂起 v2 |
| 13 | `CompiledGraph` | **协议**（6 方法，纯抽象） | 返回类别已冻结；`get_state` 查不到返回**空值**；**参数名按 `data-model.md` §2.5 冻结为占位名**，行为细节挂起各实现 feature |
| 14 | `Graph` | **不可变类** | `nodes` / `edges` 为不可变元组 |
| 15 | `Node` | **不可变类** | `id`（节点名）/ `name`（别名，缺省归一为 `id`）/ `metadata` |
| 16 | `Edge` | **不可变类** | `source` / `target` / `conditional` / `condition`；**显式 `__hash__ = None`** |
| 17 | `Span` | **不可变类**（11 字段） | 必带四项 `thread_id` / `run_id` / `node` / `checkpoint_id`；`parent` 为标识字符串 |
| 18 | `TraceQuery` | **不可变类**（5 字段） | 全可空、可组合；全空 = 取全部 |

### 5.2 关键不变式

| 不变式 | 冻结内容 |
|---|---|
| 协议纯抽象 | 5 个协议的方法体**只有** `...`（G10） |
| 协议无继承链 | 用户**无需继承**即可满足协议（FR-007） |
| 数据类不可变 | 构造后字段不可改；映射字段浅拷贝 |
| 统一不可哈希 | `Node` / `Edge` / `Graph` / `Span` 不可哈希（`Edge` 显式 `__hash__ = None`）；`TraceQuery` 可哈希（有意如此） |
| span 生命周期 | 开始收「`end_time` 为空」实例 → 结束收**同 `id`、已填 `end_time` 的新实例**；按 `id` 配对；开始快照**不被事后改写** |
| 构造期校验 | **零值校验**——只做类型注解、缺省归一、容器浅拷贝 |
| JSON 可序列化 | `Span` / `TraceQuery` **100% 可 JSON 序列化**（C27 前提） |

### 5.3 移交后续 feature

见 `public-api.md` §5（16 条移交项）。**本 feature 的义务是「登记」，不是「改别人的文件」**——
兼容矩阵的**本层 10 行已在本 feature 补入**（全库补全与定稿归 **B24F1**）；`THIRD_PARTY_NOTICES` **无需新增登记**（零新增第三方依赖）。

---

## 6. 后续 feature 注意事项

> **本表 MUST 与 `specs/b2f1-contracts-protocols/contracts/public-api.md` §5 的 16 条逐条对齐**
> （编号可不同，**内容集合必须相同**；合并须显式标注）——§5.3 的「16 条移交项」即指此表。

| # | 事项 | 归属 | 性质 |
|---|---|---|---|
| 1 | 检查点载荷的**具体字段形状** | **B14F1** | `Checkpointer` 协议面已冻结；只细化载荷 |
| 2 | `Store` 命名空间**载体形态** + `batch` **操作表示** | **v2** | C20 仍冻结，v1 无实现 |
| 3 | `stream()` 的 **mode 枚举全集** | **B8F2** | `stream` 返回类别已冻结 |
| 4 | `CompiledGraph` 各方法的**行为细节与实现**（**参数名已冻结为占位名**） | **B7F3 / B8F2 / B15F1 / B16F1** | 返回类别与参数名已冻结 |
| 5 | 「存储与查询」协议的方法集 | **B20F1** | C27 数据面已冻结 |
| 6 | **span 的生产行为** | **B18F1** | `Span` 类型面以 `public-api.md` 为准 |
| 7 | `TraceSink` 接入 + `current_span()` 嵌套实现 | **B19F1** | 协议面已冻结 |
| 8 | 子图实现（C26） | **v2** | v1 只保 `get_graph(xray=)` 签名兼容 |
| 9 | `mermaid` 文本 / **PNG** 渲染 | **B22F1 / B23F1** | 消费本层的 `Graph` / `Edge` |
| 10 | 公开 API 门面 `freegraph/graph.py` | **B2F2** | 本 feature **不交付** |
| 11 | `README.md` **兼容矩阵**补本层 **10** 个新符号（**保持 4 列**；上游来源行号**写进该行的「差异说明」单元格末尾**——既有 8 行逐字不动 ⇒ 不可新增列；**有上游同名符号者附来源行号，无上游对应者写「无上游对应」+ 契约条目号**） | **B24F1**（全库补全与定稿） | **本 feature 已填入本层 10 行**（FR-017 / SC-021）；B24F1 只做全库总校对与定稿 |
| 12 | `THIRD_PARTY_NOTICES` 的补登 | **B24F1** | 本 feature **零**新增第三方依赖 ⇒ **无需新增登记**（依赖登记表不变） |
| 13 | 架构断言接入 CI 流水线 | **B3F1** | 本 feature 只交付 pytest 断言；CI 须**先装包**，否则 G3 恒 skip |
| 14 | `Send` / `interrupt` 的导出 | **v2**（B11F1 / B10F1） | 公开符号面严格 = 18 个 |
| 15 | **B18F1 提示词**交付物口径收窄为「span 生产行为」 | **B18F1** | 类型面以本 feature 为准 |
| 16 | **B22F1 提示词**的 `Graph` / `Node` / `Edge` 命名 | **B22F1** | **不变** |

---

## 7. 遗留问题

| # | 问题 | 性质 | 处理 |
|---|---|---|---|
| 1 | `NodeFunc` 的结构化子类型判定对**任意可调用对象恒为真** | `runtime_checkable` + `__call__` 的固有性质 | 记在案（`data-model.md` §2.1 / `architecture-gates.md` G11）；「合法节点函数」由**静态类型检查**判定 |
| 2 | `Checkpointer` / `Store` 的签名中仍有 `Any` 占位 | **已决策的挂起**（非未决） | 占位处逐个写明挂起归属；收紧属契约修订流程 |
| 3 | `TraceQuery` 可哈希而其余四类不可哈希 | 有意的差异 | 根因是「含映射字段」；记在案以免被当作疏漏 |
| 4 | G3 依赖闭包门禁在**未安装** freegraph 的本地环境恒 skip | 设计如此（需 dist-info 元数据） | 须在隔离环境**真实执行**（§3.3）；B3F1 接 CI 时**必须先装包** |
| 5 | SC-004 的 mypy 用例在本机未装 mypy 时 skip | mypy 是**开发期工具**（不进发行包） | 兜底的注解结构断言仍须通过；人工记录须标注 |
| 6 | G8 的逐符号兼容矩阵覆盖**在本 feature 启用** | 本 feature 已补本层 10 行 | 期望值从 `public-api.md` §0 解析（清单变更时断言自动跟随）；全库总校对归 **B24F1** |
| 7 | **最低支持版本 3.11 的隔离实测未执行** | 本机只装了 CPython **3.12.3**（`/usr/bin/python3.12`），无 3.11 解释器可用 | 记在案，**不伪造**输出；由 **B3F1** 的 CI 矩阵（最低档 3.11）补齐——本 feature 的代码只用了 ≤ 3.11 的 typing 构件（`Protocol` / `runtime_checkable` / `dataclass` / `Mapping` / `Sequence` / `Iterator`），G9 已静态断言 |
| 8 | `Edge` / `Graph` 的 `__hash__ = None` 需带 `# type: ignore[assignment]` | mypy 对 `__hash__ = None` 的既有误报（`object.__hash__` 声明为 `Callable[[], int]`） | 已用 `type: ignore` 消解（`--strict` 下契约层 6 个源文件 `Success: no issues found`）；**不影响**运行时语义（dataclass 的 `_hash_action` 对显式 `__hash__` 不覆盖） |

---

## 8. 变更记录（如有）

_本 feature 实现期间若有口径变更，在此逐条记录「变更了什么 / 为什么 / 受影响的类型与特性 /
迁移方案」，并同步更新 `contracts/public-api.md`——**不得就地改型**（宪法 §Governance）。_

---

## 9. 追加追认（2026-11-26 · 上游对齐批次 P4 · `Edge` 第四字段改名 `data`）

| 事项 | 结论 | 签署人 | 日期 |
|---|---|---|---|
| `Edge` 第四字段**改名** `condition` ⇒ **`data`**（**上游同槽位同名**）+ 字段**顺序**对齐上游；**类型收窄**保留（`str \| None`） | 同意（宪法原则 XI「照抄的三条纪律 ① **逐字**照抄（含上游的**命名**）」+ 上游对齐审计 B2F1 **P-14** 的 ① 类消除） | 杨家成（发起者） | 2026-11-26 |

- **追认文字**：四个字段与上游保持一致，同一槽位 · 改名 + 类型收窄。
- **破冻结面的回溯修订**：`specs/b2f1-contracts-protocols/data-model.md` §3.2 / §4.1 ·
  `contracts/public-api.md` §1.2 + 「上游对齐批次 P4 追加注记」· `spec.md` Q4 / FR-006 +
  「上游对照 · `Edge` 字段集」表 · `plan.md` · `research.md`；
  **既有断言一条不删 ⇒ 拆分而不删**（`tests/contracts/test_graph.py` 的 `EDGE_FIELDS`
  断言保留，**期望值**改为 `["source","target","data","conditional"]`）。
- **可判定性**：新增两条断言 —— ①「字段名与顺序 == 上游 `langchain_core.runnables.graph.Edge._fields`」
  （上游缺席 ⇒ skip）；②「`data` 槽位收窄为 `str | None`」。
- **影响面**：`Edge` 的**只读**消费方 = `get_graph()` 的导出结果与 mermaid 渲染 ⇒
  **运行期行为一字未变**（mermaid 文本、图导出、判重口径均不变）。
- **承接方**：B2F1（类型冻结面）· B22F1（消费侧）· B23F1（跨 feature 引用）· B24F1（兼容矩阵）。
- **实测**：`tests/` **2495 passed / 9 skipped**（较基线 +2 = 本次新增的两条断言）· 0 failed。

---

## 2026-12-04 增量 · 改前基线（T066）与上游锚点复核（T067）

### T066 · 改前基线（2026-12-04 · 实施前采集）

**环境**：CPython 3.12（`/usr/bin/python3`）· `langgraph 1.2.11`（`~/.local/lib/python3.12/site-packages/`）· freegraph **未安装**（源码经 `tests/contracts/conftest.py` 注入 `sys.path`）· mypy 未安装（SC-004 用例按既定口径 skip）。

**⚠️ 环境修复记录（基线前置）**：首轮全量 pytest 出现 **4 个收集错误 + 18 个失败**，
根因均为 **`[otlp]` extras 未安装**（`opentelemetry-api` / `opentelemetry-sdk` /
`opentelemetry-exporter-otlp-proto-grpc` / `grpcio` 缺失 ⇒ `gate_G21` 无法取证 +
B21F1 的 OTLP 运行时用例失败）——属**既有环境缺陷**、与本增量无关。
按仓库自带修复指引（`gate_G21` 输出的「修复指引」+ `pyproject.toml` 的 `[otlp]` extra
定义）**补装三个包到用户目录**（`pip install --user --break-system-packages
"opentelemetry-api>=1.20" "opentelemetry-sdk>=1.20"
"opentelemetry-exporter-otlp-proto-grpc>=1.20"` · grpcio 为传递依赖）后基线恢复全绿。
**未改动仓库任何文件**；基础安装 `dependencies = []` 不变（宪法 v1.17.0 的 `[otlp]`
唯一具名例外范围内）。

**基线实测输出**：

```text
$ python3 -m pytest tests -q
2688 passed, 16 skipped in 230.32s        # 全绿（含补装后恢复的 B21F1 / G21 用例）

$ python3 -m pytest tests/contracts/test_architecture.py -q
196 passed, 1 skipped in 4.58s            # 十三条门禁 G1–G13 全绿（G3 因未安装 skip · 既定口径）

$ python3 -c "import sys; sys.path.insert(0,'src'); import freegraph.contracts as c; print(len(c.__all__))"
23                                        # G7 = 23（清单驱动 · 本增量 MUST 保持不变）

$ git status --short                      # 改前工作区（均为本增量的文档工件 · 无 src/tests 改动）
 M harness/prompts/speckit.md             # ⚠️ 非本增量产物（发起者的既有改动 · 不纳入本增量提交）
 M specs/b2f1-contracts-protocols/{spec,plan,tasks,research,data-model,quickstart}.md
 M specs/b2f1-contracts-protocols/contracts/public-api.md
```

### T067 · 上游锚点复核（`langgraph 1.2.11` · 2026-12-04 实测）

复核方式：对实装源码逐行 `grep -n`（路径 = `~/.local/lib/python3.12/site-packages/langgraph/`）：

| 文件 | 实测行号 |
|---|---|
| `checkpoint/base/__init__.py` | `config_specs :219`（**property**）· `get :227` · `prune :374` · `get_delta_channel_history :582` · `with_allowlist :713` · 既有八法 `get_tuple :239` / `list :253` / `put :277` / `put_writes :300` / `delete_thread :320` / `delete_for_runs :331` / `copy_thread :350` / `get_next_version :692` · async 十法 `:417,429,443,468,491,511,522,540,560,651` |
| `store/base/__init__.py` | `batch :733` · `abatch :745` |
| `pregel/main.py` | `get_state :1392`（`*, subgraphs: bool = False`）· `get_state_history :1480`（**无** `subgraphs` 参数）· `update_state :2515`（`task_id: str \| None = None`）· `stream :2655`（`version: Literal["v1","v2"] = "v1"` · `subgraphs: bool = False`）· `stream_events :3615` · `astream_events :3720` · `aget_state :1436` · `aupdate_state :2528` · `astream :3063` · `ainvoke :3960` |

**结论**：与 `research.md` D-21/D-26/D-27/D-28 及 spec 增量「上游证据」表**逐一相符**；
`COMPAT.md` 两处的行号漂移（B2F1 行 `:242,250,398,607,742` · Checkpointer 机读行
`:262,…`）确认为**旧引用**（订正义务已登记 · tasks T078）。**MUST NOT** 用其他补丁版
行号冒充 1.2.11 —— 本表全部行号出自实装 1.2.11。

### 2026-12-04 增量 · 交付记录（T076 / T077 / T079）

**批准依据（冻结面扩大）**：`Checkpointer` 方法集由八扩为**十三**属冻结面变更——
批准依据 = **发起者澄清 Q1–Q5 裁定（2026-12-04 · 全部选 A）**（见
`specs/b2f1-contracts-protocols/spec.md` 的 `### Session 2026-12-04` 与增量章节）。
**G7 = 23 符号面不变 ⇒ 无破符号面、无发起者追认**（Q5 裁定 = A · 零新增公开符号；
新数据类需求由 B14F1 / B16F1 / B31F1 各自立项时自担「破面 + 追认」）。

**T076 · 全量实测输出（2026-12-04）**：

```text
$ python3 -m pytest tests -q
2712 passed, 16 skipped in 208.84s        # 全绿（基线 2688 ⇒ +24 个新增判据用例）

$ python3 -m pytest tests/contracts/test_protocols.py -q
53 passed, 1 skipped in 0.19s             # SC-022/023/024 签名断言 + 十三方法集

$ python3 -m pytest tests/contracts/test_architecture.py -q
197 passed in 3.97s                       # G7 = 23 恒绿（该文件 git diff 为空）

$ python3 -m pytest tests/persistence/ -q
62 passed in 0.77s                        # 两 saver 的过渡 stub 保住 isinstance

$ python3 -m pytest tests -q -k "increment or additive or backcompat or not_implemented"
26 passed, 2702 deselected in 3.44s       # quickstart §3.5 增量验证
```

**skip → pass 的可解释翻转**：基线时 `test_architecture.py` 为「196 passed, 1 skipped」，
交付后为「197 passed」——消失的 skip 是 `test_closure_licenses_are_in_whitelist`
（基线时 `[otlp]` 包未安装 ⇒ 取不到许可证信息 ⇒ 按该用例自身口径 skip；
补装后成为**实质断言并通过**：opentelemetry 三包 = Apache-2.0 ∈ 白名单）。
**属覆盖提升、非判据漂移**（该用例的 docstring 本就写明「前提：extras 的依赖已安装」）。

**T077 · 冻结面零破核对**：

```text
$ git diff --stat tests/contracts/test_architecture.py src/freegraph/contracts/__init__.py
（空）                                     # ① G7 断言文件零改动 ② 公开符号面零新增

$ git status --short                       # ③ 改动边界（代码侧仅 4 文件 + 测试侧 6 文件）
 M src/freegraph/contracts/protocols.py    # 协议：十三方法 + 三组 additive 参数
 M src/freegraph/persistence/memory.py     # 5 个过渡 stub（owner: B14F1）
 M src/freegraph/persistence/sqlite.py     # 5 个过渡 stub（owner: B15F1）
 M src/freegraph/_stategraph.py            # 运行期同名参数 + 显式失败守卫
 M tests/…（test_protocols / fixtures / test_compiled_graph_increment（新）/
        facade 两桩 / test_b16f1_update_state 期望值）
```

**连带影响的处置记录**（均为「拆分而不删」· 断言保留、期望值随冻结面更新）：
① `tests/facade/_compiled_support.py` 与 `tests/facade/_invoke_support.py` 的两个
测试桩同批补 5 个显式失败 stub（否则 `compile()` 的 `isinstance` 校验拒绝它们）；
② `tests/facade/test_b16f1_update_state.py::test_v1_capability_boundaries` 的
`task_id` 期望由裸 `TypeError` 更新为 `NotImplementedError(match="B16F1")`
（v1 能力边界仍在、失败信号升级）；③ `test_protocols.py` 的
`test_method_set_is_exactly_eight` 更名 `…_thirteen`（期望值经常量更新）；
④ `tests/runtime/test_interrupt_checkpoint.py` 的 3 方法桩**保持不变**
（其 docstring 明示「运行期不判 isinstance」· 全量绿证实）。

**遗留（全部有 v1 owner · MUST NOT 写 v2）**：
- 新增五法的**真实现** + 载荷形状 ⇒ **B14F1 / B15F1**（过渡 stub 现为显式失败）；
- `version="v2"` 信封 / `subgraphs=` 事件穿透 / `stream_events`（经契约修订进方法集
  6→7）⇒ **B8F2**（`stream_events` 若需 `StreamEvent` 等新公开符号 ⇒ B8F2 自担破面 + 追认）；
- `get_state(subgraphs=)` 行为 ⇒ **B15F1**（子图运行期关联 **B27F1**）；
- `update_state(task_id=)` 行为 + `bulk_update_state` / `StateUpdate` ⇒ **B16F1**
  （`StateUpdate` 若需新公开符号 ⇒ B16F1 自担破面 + 追认）；
- async 契约签名冻结 + 实现 ⇒ **B30F1**（FR-201 ①–④）；
- `Store.batch` ops 细化 + `MemoryStore` + `compile(store=)` 生效 ⇒ **B31F1**；
- 导出链第三方对接（`freegraph.fanout.*` 5 必需键 · GAP-5）⇒ **B35F1** / **B21F1**。

**环境备注**：基线前置的 `[otlp]` extras 补装（用户目录 · 未动仓库）见上文 T066 节。

### 2026-12-05 · `acceptance.py` 期望值刷新（拆分而不删 · 非放宽）

**背景**：发起者运行 `harness/verification/B2F1/acceptance.py` 得 **10 失败 / 103 条**。
逐条诊断：**全部为脚本期望值过期**（脚本是交付时点的冻结记录，后续冻结面演进
未同批刷新它），**无一指向真实缺陷**：

| 失败 | 过期根因 |
|---|---|
| Checkpointer 方法集恰为 8 | **2026-12-04 B2F1 增量**八 → 十三（本增量的登记缺口：T066–T081 未含本脚本） |
| `Edge` 期望 `condition`（×2） | **P4 批次（2026-11-26）**改名 `data`（pytest 侧当时已改、本脚本漏改） |
| A2 闭包非空集（`opentelemetry-*`） | **脚本口径 bug**：`_dependency_closure` 未过滤 `; extra == "otlp"` 标记 ⇒ B21F1 的 `[otlp]` extra 声明被误计为基础依赖。**与是否安装该三包无关**（包名来自 METADATA 声明 · 已实证 `requires("freegraph")` 的 3 条均带 extra marker） |
| §0「既有」23 /「新增」0（×2） | 桶名演进（「B2F1 新增的 10 个」→「B2F1 / B11F1 新增的 12 个」+ B8F2 / B12F1 桶）⇒ 解析器不再识别 |
| 「不导出 Send / interrupt（归 v2）」 | **Send 自 B11F1 起导出**（23 符号之一）；interrupt 仍不导出（该半句不变） |
| 对照表 27 / 统计 (15,12)（×2） | **C25 于 2026-11-20 作废** ⇒ active **26** 条（15 冻结 + 11 挂起） |
| SC021 实际 `set()` | 兼容矩阵已由 **B24F1** 迁至 `COMPAT.md`（脚本仍读 README） |

**处置（拆分而不删 · 沿用脚本内 B9F1 R-8 先例「补齐期望值 ⇒ 断言恢复为真、非放宽」）**：
① `PROTOCOL_METHODS["Checkpointer"]` 八 → **十三**；② `DATA_CLASS_FIELDS["Edge"]` 与
构造 / 访问改 `data`；③ `_dependency_closure` **过滤 extras 标记**（与
`test_architecture.py` 的 `dependency_closure` 同口径——「基础安装闭包」的判据本义）；
④ §0 解析改为「凡含『新增』的分组注释入 new 桶」（清单驱动判据不变）+ 期望
8 / 15 / **23**；⑤ Send / interrupt 断言**拆分**（Send 导出 = B11F1 · interrupt
不导出 = 口径不变）；⑥ SC006 期望 **26** 条 + **(15, 11)**；⑦ SC021 取行源改
`COMPAT.md` + 期望 23 + 5 = **28** 行（`get_stream_writer` 入门面桶、`Send` 移入
契约桶）。

**实测（2026-12-05）**：

```text
$ python3 harness/verification/B2F1/acceptance.py
硬断言 135 条 · 通过 135 · 失败 0
结论：PASS · 耗时 0.4s
（103 → 135：新增符号来源合规检查 +15 · 矩阵 28 行四列检查恢复 ·
  逐符号可取断言 18 → 23 等——此前因解析失败被短路的检查全部恢复）

$ python3 -m pytest tests/contracts tests/gates -q
611 passed, 3 skipped    # 无交叉影响
```

**登记**：本脚本自本次起纳入「冻结面变更 MUST 同批刷新」清单（与 pytest 断言、
`public-api.md`、`COMPAT.md` 同列）——2026-12-04 增量的遗漏（Checkpointer 八 → 十三
未同批改本脚本）以此为教训登记。

### 结论与签署（2026-12-05 · 收尾）

- **人工验收（发起者实测 · 2026-12-05）**：`python3 harness/verification/B2F1/acceptance.py`
  ⇒ **硬断言 135 条 · 通过 135 · 失败 0 · 结论 PASS**（耗时 0.3s）。
- **全量 pytest（2026-12-04）**：**2712 passed / 16 skipped**（CPython 3.12.3 ·
  基线 2688 ⇒ +24 个增量判据用例）。
- **增量冻结面扩大的批准依据**：发起者澄清 **Q1–Q5 裁定（2026-12-04 · 全部 A）**；
  **G7 = 23 符号面不变 ⇒ 无破符号面、无发起者追认**（新数据类需求由 B14F1 /
  B16F1 / B31F1 各自立项时自担「破面 + 追认」）。
- **签署**：杨家成（发起者）· 2026-12-05 —— 确认收尾：tasks.md **81/81 勾选** ·
  `COMPAT.md` B2F1 行状态已更新（✅ 增量已交付 + 行号订正入「证据与来源」节）·
  下游 4 个已存在 spec 的「B2F1 增量承接」块已落（B8F2 / B14F1 / B15F1 / B16F1 ·
  待立项 4 个按 SC-025② 以登记表为准）· 验收脚本期望值已刷新（拆分而不删 ·
  非放宽）· `harness/features/` 的 B14F1 / B15F1 提示词已加增量注记。
- **遗留（非阻塞 · 均有归属）**：① 3.11 / 3.13 / 3.14 三档多版本实测未执行
  （本机仅 3.12.3 · 由 CI 矩阵与 B25F1 承接 · §7）；② SC-004 的 mypy 实测未执行
  （本机未装 mypy · 按 D-19 既定口径 skip · 兜底注解结构断言恒跑）；
  ③ 五法真实现 / 新参数行为 / async / Store 实现归各 v1 owner（见上文遗留清单）。

### 2026-12-06 · CI 3.11 档修复记录（收尾轮 · 发起者授权）

**现象**：push `b11424a` 后 CI run #72 的 **4 个 Python 3.11 档作业全红**
（`Run test suite` 步）· 3.14 档全绿。日志下载需认证（403）⇒ 按「pytest Artifact
可请发起者下载」的通道**未启用**——改为**本地复现**定位。

**根因（本地 3.11.16 复现实锤）**：`config_specs` 是 **property**——CPython
**3.11** 的 `runtime_checkable.__instancecheck__` 对协议成员做**实例级 `hasattr`**
（触发 getter；`hasattr` 只吞 `AttributeError`）⇒ 2026-12-04 增量给
`MemorySaver` / `SqliteSaver` 补的 `config_specs` stub **抛 `NotImplementedError`**
时，`isinstance(saver, Checkpointer)` **连带抛出** ⇒ `_stategraph.py` 的
`compile(checkpointer=...)` 校验在 3.11 上必炸（**3.12+ 机制不同、实测 True**）。

**修复**：`config_specs` 的 stub 改为**上游缺省同款** `return []`（上游
`BaseCheckpointSaver.config_specs` 缺省即 `[]` · `checkpoint/base/__init__.py:219-225`
· 照抄上游 · research **D-26 补记**）；其余四个普通方法维持显式失败。同批修正
两个 facade 测试桩 + `test_compiled_graph_increment.py` 断言 + 10 处文档措辞。

**验证（2026-12-06）**：

```text
# 3.11.16 直接复现脚本（修复前 isinstance RAISED → 修复后）
MemorySaver isinstance -> True · SqliteSaver isinstance -> True · config_specs -> []

# 3.11 venv（CI 同档依赖：-e . + extras 预验证组 + langgraph==1.2.11 + IPython）
python -m pytest tests/ -q  →  2712 passed · 16 skipped（全绿）

# 3.12.3（本机主档）全量
python3 -m pytest tests -q  →  （见提交信息 · 全绿）
```

**教训登记**（research D-26 补记）：给协议加 **property** 成员时 MUST 在
**最低支持档（3.11）**验证 `runtime_checkable` 的 isinstance——property getter
**MUST NOT 抛异常**。
