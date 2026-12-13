# Specification Quality Checklist: B31F1 · Store 实现 + Runtime.store

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-13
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

- Items marked incomplete require spec updates before `/speckit.clarify` or `/speckit.plan`

### 验证记录（2026-12-13 · specify 轮 · 第 1 迭代）

- **「No implementation details」的仓库语境裁定**：本仓库的 spec 模板自带
  `## Upstream Parity *(mandatory — 宪法 v1.9.0 原则 XI)*` 强制节，要求上游
  `路径:行号` 锚点与差分场景（`tests/differential/`）——这是宪法层强制的
  证据纪律（原则 VIII / XI），**不属于**通用模板所禁的「实现细节泄漏」。
  判据按仓库既有口径（B29F1 / B28F1 等 39 个既有 spec 同款结构）执行：
  User Scenarios / SC 主体面向可观察行为与用户价值 ✓；实现锚点仅出现在
  模板强制的 Upstream Parity / 义务表节 ✓。
- **SC 技术无关性**：SC-001…SC-009 均以「差分全 SAME / 行为一致 / 门禁全绿 /
  记录存在」判定，不指定实现技术 ✓（门禁编号 G21 等 = 仓库既有验收设施名，
  非实现选型）。
- **[NEEDS CLARIFICATION] 标记 = 2 处（≤ 3 上限）—— ✅ 2026-12-13 第二轮已全部裁决清零**：
  1. **Q1**（Clarify 候选节 + FR-001）：类名 / 别名 / facade 导出面 —— **发起者拍板 = A**
     （主名 `InMemoryStore` · 不补 `MemoryStore` 别名 · 不进 facade · COMPAT 宽写重读注记）。
  2. **Q3**（Clarify 候选节 + FR-009）：语义搜索纳入与否 —— **发起者拍板 = A**
     （纳入最小面：可选 `index` + 鸭子 embedding callable + 向量存取 + `search(query=...)`
     相似度检索 · X-01 登记 · D-12 / SC-007 转为无条件交付）。
  两处标记已回填为裁决文本（FR-001 / FR-009 + Clarify 节 + P-02 / P-07 / P-17 / X-01 /
  SC-001 / SC-007 / D-12 / FR-011 / 义务表 #10 联动条款同批更新）· grep 复检 0 残留。
- **第 2 迭代复检（2026-12-13 · 裁决回填后）**：20/20 全过 ✅。

### 验证记录（2026-12-13 · 第 3 迭代 · 发起者追问「是否仍有模棱两可」触发的自查补遗）

自查发现 3 处残留 · 其中 2 处按收窄纪律直接修正（无需发起者裁决）：

1. **冻结断言扫描清单补漏**：`tests/differential/parity_probe.py:4588,4707,4758`
   的 `store_warning_count` 差分冻结断言（D-78）—— 初版预扫漏列 ⇒ 已补入
   回溯修订清单 B7F2 行 + 义务表 #1（扫描命中 3 → **4 处**）。
2. **C20「取值 MUST 为纯映射」vs 上游实测不校验**：clarify 自查实测上游 `put` 接受
   任意对象值 / 非 dict 裸字符串 ⇒ 按「上游有答案 ⇒ 照抄」定口径 = **不校验（SAME）**
   + C20 措辞重读注记（设计输入 · 非运行期断言）⇒ 已落 Edge Cases + 义务表 #2。
   附带：Q1 裁决补记用户导入面 = `from freegraph.persistence import InMemoryStore`
   （`MemorySaver` 同型先例）。
3. **治理残留（唯一待发起者拍板项）**：宪法原则 VII 条文「freegraph v1 MUST NOT 提供
   Store……实现后补（v2）」与本 feature 的 v1 交付正面冲突（COMPAT 设计决定 1 实质
   已裁决但宪法正文未修订）⇒ 处置选项已呈报发起者（宪法修订轮 vs 登记推进）。
   **✅ 2026-12-13 发起者拍板 = 选项 A**：独立 `/speckit.constitution` 修订轮先行
   （原则 VII 事实订正 · PATCH 级）· 修订完成前 MUST NOT 进入 `/speckit.plan`
   ⇒ 已登记 spec「破冻结面回溯修订清单」末行 + Assumption 5 + Status 行。

第 3 迭代结论：自查 3 项残留全部处置完毕 · spec 无歧义残留 · 零 [NEEDS CLARIFICATION]。
- **Q2 / Q4**（项目管理类）已按发起者收窄纪律「按推荐选项直接执行」代决并留
  复议入口（Assumptions 1 / 2）✓。
- **边界完整性**：§8 边界（SqliteStore / async / 子图 / 向量持久化 / TTL 启用 /
  门禁编号零）全部落入 Assumptions 或 FR-004 / 义务表 ✓。
- **依赖**：前置 B2F1 / B7F3 / B7F2 / B14F1 / B8F3 已核实交付（Assumption 4）✓。
