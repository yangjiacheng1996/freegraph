# Upstream Parity: B28F1 · `defer` 全局 finalizer

**上游版本**: `langgraph` **1.2.11**（`.venv` 实装 · 锚点 2026-12-11 核实 · 探针
2026-12-12 实测 · 原则 XI：行为断言 MUST 有实测支撑）

> 本表是 spec「Upstream Parity」节的**契约级副本**（含探针证据台账）；两处 MUST 保持
> 三态标注逐字一致（宪法 v1.12.0）。

## §1 语义点对照（P-01…P-11）

| # | 语义点 | 上游实现（版本 + `路径:行号`） | freegraph 口径（版本门 · R-1） | 关系 |
|---|---|---|---|---|
| P-01 | `add_node` 族接受 `defer` 关键字 | `graph/state.py:380/450/525/595/672` · 签名 `:667-682` | 签名已接受（`_stategraph.py:1302-1310` · 零改动） | SAME |
| P-02 | branch 通道按 defer 换载体 | `graph/state.py:1526-1534`（defer ⇒ `LastValueAfterFinish(Any)` · 否则 `EphemeralValue(Any, guard=False)` · `triggers=[branch]`） | 行为等价承载：defer 排除出常规触发 + 静默门放行（载体不实例化 · §3 映射） | SAME |
| P-03 | defer 全局静默语义 | 文档镜像 `use-graph-api.md:1412-1418`（「no tasks are pending anywhere in the graph」） | `Quiet ∧ GateDue` ⇒ 门控轮执行（判定式 = 契约 §2） | SAME |
| P-04 | join 通道 defer 变体 | `graph/state.py:1561-1568`（defer 目标 ⇒ `NamedBarrierValueAfterFinish(str, set(starts))`） | 触发层屏障组 + 静默门等价承载（契约 §3 映射 · B7F4 既有组口径） | SAME |
| P-05 | Send 直触发例外 | `use-graph-api.md:1418` + 探针 P2（立即执行） | fanout 直触发路径原样（零改动） | SAME |
| P-06 | `finished` 位通道语义 | `channels/last_value.py:81-150` | B5F1 载体已同款交付（零改动）· 调度账本层承接（R-4） | SAME |
| P-07 | `finish()` 全通道收官 | `pregel/_algo.py:325-343` | B7F1 §5.5 已同款交付（零改动 · 本 feature 只消费） | SAME |
| P-08 | defer 绘制标记 | `pregel/_draw.py:192-224` | `metadata["defer"]` 已交付（回归守卫） | SAME |
| P-09 | defer 入边通道从未写入 | 探针 E1（2026-12-12）：永不执行不报错 | `Satisfied` 恒空 ⇒ 永不到期 | SAME |
| P-10 | `Command(goto=<defer>)` 时序 | 探针 E10 + **P3 判别**（`[b1, r, b2, d]`）：**被静默门推迟**（机制：goto 写 branch 通道 `state.py:1497-1505` ⇒ defer 目标静默后可用） | 动态边 ⇒ 排除出常规触发 ⇒ 门控静默放行 | SAME |
| P-11 | 多直触发源并存 | 探针 E4：Send + 普通边 ⇒ 执行 **2 次**（独立计数） | fanout 不消费版本 ⇒ 门控再放行一次 | SAME |

**偏离登记**: 无（全部 SAME · 零新设语义）。结构差异说明（内部接线 · 非语义偏离）：
freegraph 纯边触发模型（裁定 3）以版本账本承载上游 branch/join 通道语义 —— 可观察
行为逐项一致（§2 探针台账）⇒ 关系仍标 SAME。

## §2 探针证据台账（摘要 · 全表见 research.md §8）

| 探针 | 结论（langgraph 1.2.11 · 2026-12-12） |
|---|---|
| E1 / E2 / E3 | 无源永不执行 · Send 照常 · 部分分支恰好一次 |
| E4 / E8 / E9 | Send+边并存 = 2 次 · 多入边 = 1 次 · 列表边+defer = 1 次 |
| E5 / E6 / E7 / E11 | defer 轮计入上限 · resume 后执行 · updates 独立事件 · 回放正确 |
| P1 / P2 / P3 | goto 被静默门推迟（P3 判别 `[b1, r, b2, d]`）· Send 立即（P2：d 先于 b） |
| 附加（R-3） | 线性图 limit 边界：上游 3 / freegraph 2（**既有冻结分叉** · B7F1 §6 口径 · 与 defer 无关 · 不归本 feature 修） |

## §3 差分场景组判词（D-01…D-12 · 全 SAME）

见 spec「差分场景组」表；落点 `tests/differential/test_b28f1_*.py`
（上游缺席 ⇒ skip · B5F2 纪律）。D-07 判词附加登记 R-3 的既有边界分叉
（断言 freegraph 冻结口径 + defer 轮消耗配额 · MUST NOT 静默择一）。
