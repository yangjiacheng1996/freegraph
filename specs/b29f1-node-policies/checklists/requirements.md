# Specification Quality Checklist: B29F1 · 节点策略

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-12
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Notes

- 「无实现细节」一项按本项目模板口径解释（B28F1 先例同款）：模板强制要求 Upstream
  Parity 节携带「版本 + 路径:行号」的上游锚点（宪法原则 XI · 治理要求，非实现泄漏）；
  FR 条目中的具体符号名（`RetryPolicy` / `default_cache_key` 等）均为**上游契约引用 /
  已冻结载体引用**而非新实现选择。实际接线方式（执行层落点 / sleep 注入点 / 异常落点 /
  策略聚合形态 / `omit_payload` 随附与否 / `DeprecatedKwargs` 处置）已显式留给
  `/speckit.plan` 决策（Assumptions「新符号落点」条登记）。
- **零 `[NEEDS CLARIFICATION]` 标记**（grep 计数 == 0 验证）：立项提示词 §3 的 6 个
  决策点按「clarify 轮候选 · MUST NOT 静默择一」纪律落入 spec 专节
  「## Clarify 候选（预登记 · 待 `/speckit.clarify` 裁决）」——每个候选附
  **上游实测证据（2026-12-12 · langgraph 1.2.11）+ 选项 + 建议 + 影响**；FR 按建议
  缺省值作为**工作假设**书写并在 Assumptions 汇总登记（非静默择一）。
- ⚠️ **本轮 specify 实测发现（候选 ④）**：上游节点超时为 **async-only** —— sync 节点
  带 `timeout` 在 compile 时被 `ValueError` 拒绝（文档 `fault-tolerance.md:174-176,674`
  逐字 + 源码三重锚点 `main.py:933-936` / `_utils.py:135-137` /
  `_internal/_timeout.py:7-27` + 同步路径运行期安全网 `_retry.py:580-583`）。该事实
  与立项提示词 P1 超时场景的字面预期存在张力 ⇒ **建议 `/speckit.clarify` 轮第一个
  裁决候选 ④**（其结论会改写 FR-004 / SC-003 / X-03 文本与规模预算）。
- 附带发现（已如实登记 · 非阻塞）：① 上游 `default_retry_on` 硬 import
  httpx / requests（`_internal/_retry.py:2-3`）⇒ 零依赖冲突点 = 偏离登记 X-01
  （差分环境实装 httpx 0.29.0 / requests 2.34.2 · 判定面可差分验证 SAME）；
  ② 上游缓存**后端必需**（无 `BaseCache` ⇒ `cache_policy` 不生效 ·
  `_loop.py:1549-1551`）⇒ 候选 ② 的实测依据；③ graceful shutdown（`RunControl` /
  `GraphDrained` · 文档 `:588-670`）为上游同页能力但 COMPAT B29F1 行未列 ⇒ X-04
  能力边界登记（归属待核对 · 不静默吸收亦不静默漏登）；④ 上游
  `execution_info.node_attempt` 随重试推进（文档 `:113-148`）vs freegraph 现状常量
  `1`（B7F3 L-3）⇒ P-36 / 候选 ③ 子项登记。
- 验证结果：**16/16 项通过**（2026-12-12 · 一轮通过）。SC 的「技术中立」按本项目
  parity 方法论解释：成功标准以「与上游双跑一致 / 差异 == 0」表述（宪法原则 XI：
  差分场景组是「与上游同款」的唯一可自动化判据），不含实现内部指标。