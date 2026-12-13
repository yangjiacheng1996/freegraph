# Upstream Parity: B31F1 · P / X / D 契约级台账

**Date**: 2026-12-13 · **Plan 轮 Phase 1 产出**（spec「Upstream Parity」节的实现侧副本 ·
增量 = plan 轮新发现 P-20 / X-04 / 订正注记）

> 上游 = `langgraph` 1.2.11。P-01…P-19 以 spec 为准（本文件不重复）；
> 此处只登记 **plan 轮增量** 与 **差分承载映射**。

## 1. plan 轮增量语义点

| # | 语义点 | 上游实现（`路径:行号`） | freegraph 口径 | 关系 |
|---|---|---|---|---|
| P-20 | `query` 无 index 的行为 | `memory:268-285` `_embed_search_queries` 无 `index_config` ⇒ 返空 ⇒ `_batch_search` 走无分数分支（**静默忽略 query** · 读码推导 + tasks 轮上游探针实测钉死） | **显式失败**（`ValueError` · 文案 tasks 轮定稿） | **STRICTER**（X-04 · 自研区 ②「上游静默忽略类缺陷 ⇒ 更确定口径」） |
| P-21 | 查询 embedding 并发 | `memory:277` `ThreadPoolExecutor` 并发 `embed_query` | 同步直调（零后台线程 · FR-010） | SAME（可观察结果同款 · 线程数差异 = 实现细节 · X-01 边界注记） |
| P-22 | numpy 加速分支 | `memory:480-491` `_check_numpy` + 「NumPy not found」提示 | 无 numpy 路径（零依赖）· 提示不照抄 | SAME（行为面 = 纯 Python 余弦 · 通知面不属可观察状态） |
| P-23 | 覆盖 put 的 `created_at` | `memory:404-416` `_apply_put_ops` 每次新建 `Item(created_at=now)`（**疑似覆盖也刷新** —— 与 spec Edge Case 冲突 · research 遗留项 1） | 以 D-02 双跑实测钉死 · 照抄上游 | SAME（待钉死 · 若实测与 spec 措辞不符 ⇒ spec 注记订正 · 拆分而不删） |

## 2. 偏离登记增量（承接 spec X-01…X-03）

| # | 类别 | 判据 | 理由 | 承接 |
|---|---|---|---|---|
| X-04 | 自研区 ②（上游静默忽略类缺陷 ⇒ 更确定口径）· **STRICTER** | 上游 `query` 无 index 静默忽略（P-20） | 配置错误被静默吞掉 = 缺陷类；freegraph 显式失败 | tasks 轮在 spec 偏离登记表增补本行 + 对照表 P-20（三态一致 v1.12.0）· 发起者可复议 |

三态一致性自检（v1.12.0）：X-01↔P-17（DIFF）· X-04↔P-20（STRICTER）·
X-02 / X-03 = 冻结面翻转 / 追认（非上游语义分叉）· P-21…P-23 = SAME（无偏离行）。

## 3. 差分承载映射（D-01…D-12 → 契约条款）

| D | 承载契约 | 关键判词来源 |
|---|---|---|
| D-01 六方法基本链 | C-1 · C-7 | 上游 `base:756/779/856/937/946` |
| D-02 覆盖 put | C-1 · data-model §1.1 | **P-23 待钉死**（created_at 疑点） |
| D-03 未命中 | C-1 · C-7#无 | `get`→None · delete 静默 |
| D-04 search 前缀/filter | C-1 · Q-6 | 顺序 = 插入序（双跑实证） |
| D-05 list_namespaces | C-1 · Q-8 | sorted 字典序 · max_depth set |
| D-06 batch + 重复 op | C-5 | **Q-13 订正**（`_prepare_ops` 非 `_dedupe_ops`） |
| D-07 TTL 怪癖 | C-1 · C-7#1 | 文案逐字（类名插值两侧同名） |
| D-08 namespace 校验矩阵 | C-7#2-6 · Q-4 | **仅 put 校验**（矩阵版） |
| D-09 `get_store` 三态 | C-3 · C-7#10 | 文案 `config.py:29` |
| D-10 compile 端到端 | C-4 | bind_store 全链 |
| D-11 实例隔离/线程共享 | data-model §1.5 | `_data` 实例作用域 |
| D-12 语义检索 | C-6 · Q-11 | 双侧同一 fake · 排序等价 + 容差（R-10） |
| D-12b（增补） | C-6 · **P-20/X-04** | `query` 无 index：上游成功（无分数）vs freegraph 失败 ⇒ 判词 **STRICTER** 登记行 |

## 4. 冻结断言同批清单（v1.11.0 实测化义务 · tasks 轮沙箱复核）

spec 预扫 4 处 + plan 轮 Q-18 全量定位（**17 处** · tasks 轮以「沙箱改动 → 跑全量 →
变红即入清单」实测收口，本清单 = 预登记非穷尽）：

1. `tests/facade/test_compiled_graph.py:205`（恰好 1 条 warning · 翻转）
2. `tests/facade/test_compiled_graph.py:212`（0 条 · 口径不变 · 守卫）
3. `tests/facade/test_compiled_graph.py:217`（五注入项 0 条 · 口径不变 · 守卫）
4. `tests/differential/parity_probe.py:4588`（`store_warning_count` 键）
5. `tests/differential/parity_probe.py:4707`（同上 fg 侧）
6. `tests/differential/parity_probe.py:4716`（同上 up 侧）
7. `tests/differential/parity_probe.py:4758`（D-78 场景注册 · 判词注记）
8. `tests/differential/parity_probe.py:4592`（`store_identity_kept` · **不动** · 守卫）
9. `tests/contracts/test_b24f1_compat.py:148+`（Store 机读行 baseline · 授权差异 +B31F1）
10-19. contracts pinned-38 × **10 处**（Q-18 清单 · 38→49 同批）
20-22. facade `== 10` × 3 处（Q-18 清单 · 10→11 同批）
23. `specs/b2f2-public-api-facade/contracts/public-api-snapshot.txt`（再生）
24. `specs/b7f2-compile/`（spec 裁定 14 / tasks T011·T019 / research:161 注记）

---

## 增量节（2026-12-13 · SqliteStore · P-24…P-30 / X-05·X-06 / D-13…D-19）

> 全表详版 = spec 增量节（P-24…P-30 · X-05/X-06 · D-13…D-19）· 此处仅登差分值与
> 冻结断言增量。

### 差分判词增量

| D | 承载 | 判词要点 |
|---|---|---|
| D-13 | 六方法链（SQL 载体） | SAME |
| D-14 | TTL swept 前可读 / 后消失 | SAME（时序容差） |
| D-15 | sweeper 启停 + 自动删除计数 | SAME |
| D-16 | 跨进程/跨实例持久（from_conn_string 双侧） | SAME |
| D-17 | 非序列化值 put 异常 | **DIFF**（文案 · X-05 · 类型家族核对） |
| D-18 | 向量检索排序（同 fake 同数据） | SAME（score 容差 · 载体 DIFF · X-06） |
| D-19 | 迁移幂等（两次 setup） | SAME |
| （D-09 扩展） | `_freegraph_namespace_match` 注册名 | **DIFF 注记**（商标改名 · P-29 · 连接内省可观察） |

### 冻结断言增量（承接 §4 · v1.11.0 实测化收口同批）

25. `THIRD_PARTY_NOTICES` 既有行零改动（只追加 langgraph 条目 · F-12）；
26. COMPAT Store 机读行 baseline（`test_b24f1_compat.py`）—— 义务 #5 与 #12 **合并
    一次授权差异更新**（InMemoryStore + SqliteStore 双事实 · 拆分而不删）；
27. `persistence/__init__.py` `__all__` 既有四项（MemorySaver/InMemorySaver/
    CheckpointTuple/SqliteSaver）零删除（F-11 加性）。

### 三态一致性自检（增量 · v1.12.0）

X-05 ↔ P-28/P-29（DIFF）· X-06 ↔ P-29（DIFF）· D-17/D-18 判词与对照表标注逐字一致 ·
P-27（sweeper 线程）= FR-010 措辞修订（义务 #14）非上游语义分叉 · P-30 由 B30F1 承接。
