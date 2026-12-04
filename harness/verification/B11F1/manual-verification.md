# B11F1 人工验证记录

## 环境

- 日期：2026-11-14（初版）· 2026-12-04（B11F1 delta 复核）
- Python：3.11.16（`.venv`）
- 绿基线（改动前）：`1184 passed / 4 skipped`
- 本轮全量：`1203 passed / 4 skipped`

## 步骤

1. `.venv/bin/python -m pytest -q`（全量套件）
2. `.venv/bin/python harness/verification/B11F1/acceptance.py`
3. `.venv/bin/python -m pytest -q tests/runtime/test_send_fanout.py tests/runtime/test_send_contract.py`
4. 手工核对 C18 形态：节点返回 `[Send("worker", {"n": 1}), Send("worker", {"n": 2})]`，且存在静态边 `fan → worker`。

## 实际输出

- 全量：`1203 passed, 4 skipped`
- B11F1 用例：`20 passed`
- 覆盖率（新增模块 `_fanout.py`）：行 / 分支 **100%**（`coverage run --branch` + `coverage report`）
- acceptance.py：`B11F1 acceptance: PASS`
- C18 形态（手写图规格）：`worker` 被调用 **2** 次，入参分别为 `{"n": 1}` / `{"n": 2}`，无标准入参那次。

## 结论

- A1：map-reduce 模式可运行 ✅
- A2：产出按归约器汇合 ✅
- A3：`Send` 目标不存在时明确报错（同时点名产生者与目标）✅
- 载体 A / 载体 B / 静态边抑制 / 未知目标 / 原子性 / 独立中断 id 均有用例覆盖。

## 遗留问题

- ✅ **已关闭（2026-12-04 复核）**：`harness/demo/graph_core.py` 的 C18 用例在 B6F1 / B7F2 / B7F3 交付后**已可跑**，实测 **38/38 PASS**（退出码 0）；本 feature 的手写图规格验证保留为交叉核对。
- 立项书 §5.2 的 980 行口径为初版估计，实际规模以 `tasks.md` / 实现为准，待发起者在 feature 收尾时重估回写。
- DR-02：fan-out 载荷不落盘（归 B14F1）。
- DR-03：载体 A 叠加 / 载体 B 胜出的口径差异，已写入 quickstart 与本记录。
- DR-04：✅ **已关闭（B1F1 2026-12-03）**：`Send` 已对齐为**可变 + 可哈希 + `timeout`**；**X-5 关闭**，上游对齐批次 P3-8 结项。
- DR-05：条件边返回 `Send` 的运行期语义归 B8F1（已接线）。
- DR-06：静态中断点 × fan-out 的交互归 B13F1（已接线）。

## 来源覆盖表

> **2026-12-04 T107 收口**：本表为 **SC-017 现行要求的逐项表**（A1–A3 + SC-001…SC-029 + FR-001…FR-033 · **每项一行**）。
> 「实测输出」列的 `passed` 指 **2026-12-04 全量档**（`.venv/bin/python -m pytest -q tests/` ⇒ **2506 passed / 18 预先存在环境失败 / 76 skipped**；18 条失败与 HEAD 基线逐一相同 · 均为 B21F1/门禁的 opentelemetry/网络环境缺失 · 与本 feature 无关）。
> 未实跑项（差分 D-29…D-37 两侧对跑 · 上游缺席）已显式记入「遗留问题」。

| 来源 | 来源任务 | 测试 / 判据载体 | 实测输出（2026-12-04） |
|---|---|---|---|
| A1 | T021 · T022 · T056 · T057 · T091 | tests/runtime/test_send_fanout.py::test_carrier_b_calls_same_target_once_per_send_with_its_arg + quickstart §1（T091） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| A2 | T030 · T036 · T055 | tests/runtime/test_send_fanout.py::test_fanout_writes_are_reduced_in_deterministic_order | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| A3 | T038 · T043 · T044 | tests/runtime/test_send_fanout.py::test_unknown_target_fails_and_names_producer_and_target | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-001 | T024 · T026 · T042 · T056 · T057 · T059 · T081 · T100 | tests/runtime/test_send_fanout.py::test_single_send_and_tuple_send_are_accepted + ::test_carrier_a_goto_send_overlays_static_edge + ::test_single_goto_send_is_accepted + ::test_single_element_goto_list_is_accepted + ::test_mixed_goto_send_index_is_zero_based_over_sends + ::test_command_list_send_index_is_globally_numbered | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-002 | T013 · T016 · T021 · T023 · T027 · T046 · T051 | tests/runtime/test_send_fanout.py::test_fanout_runs_next_round_and_payload_is_one_shot | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-003 | T009 · T017 · T022 · T028 | tests/runtime/test_send_fanout.py::test_carrier_b_calls_same_target_once_per_send_with_its_arg + ::test_fanout_arg_projection_best_effort（运行期原对象） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-004 | T015 · T016 · T017 · T021 · T027 | tests/runtime/test_send_fanout.py::test_carrier_b_calls_same_target_once_per_send_with_its_arg + ::test_fanout_writes_are_reduced_in_deterministic_order | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-005 | T012 · T013 · T014 · T030 · T031 · T033 · T035 · T036 · T055 · T058 · T074 · T078 · T094 | tests/runtime/test_send_fanout.py::test_fanout_writes_are_reduced_in_deterministic_order + ::test_carrier_a_goto_send_overlays_static_edge（update+goto 同时生效） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-006 | T012 · T013 · T018 · T049 · T050 · T052 · T053 · T054 · T056 · T059 | tests/runtime/test_send_fanout.py::test_carrier_b_suppresses_static_edge_standard_call + ::test_carrier_a_goto_send_overlays_static_edge + ::test_carrier_a_mixed_goto_str_and_send | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-007 | T038 · T039 · T040 · T043 · T044 · T100 | tests/runtime/test_send_fanout.py::test_unknown_target_fails_and_names_producer_and_target + ::test_reserved_and_invalid_targets + ::test_reserved_and_sentinel_messages_name_slot_and_value | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-008 | T022 · T026 · T041 | tests/runtime/test_send_fanout.py::test_payload_shape_errors + ::test_validate_send_rejects_non_send_element | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-009 | T015 · T025 · T027 · T034 · T074 · T078 · T093 · T094 · T095 | tests/runtime/test_send_fanout.py::test_fanout_round_is_atomic_on_error + ::test_each_fanout_task_gets_an_independent_interrupt_id + tests/runtime/test_superstep_concurrency.py（既有并发套件） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-010 | T014 · T015 · T029 · T033 · T046 · T074 · T094 · T095 | tests/runtime/test_send_fanout.py::test_fanout_writes_are_reduced_in_deterministic_order + ::test_export_join_formula_l2_side | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-011 | T034 · T037 | tests/runtime/test_send_fanout.py::test_fanout_round_is_atomic_on_error | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-012 | T002 · T004 · T006 · T008 · T009 · T010 · T011 · T068 · T070 · T071 · T072 · T073 | tests/runtime/test_send_contract.py::test_send_is_defined_in_l1_and_reexported_by_the_facade + 门禁 G25 PASS | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-013 | T020 · T087 | 门禁 G25/G26/G27 + tests/runtime/test_no_env_reads.py | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-014 | T007 · T008 · T009 · T066 · T067 · T079 · T096 | tests/runtime/test_send_contract.py::test_command_goto_annotation_widened_to_include_send + tests/contracts/test_protocols.py::test_call_signature_is_frozen + 门禁 G7（23 符号） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-015 | T069 · T088 · T102 | contracts/upstream-parity.md（版本 + 路径:行号 · 人工核对） | 登记（人工核对 · 非运行判据） |
| FR-016 | T005 · T075 · T082 · T083 · T084 · T090 · T092 · T107 | 本记录（五段式 + 逐项表）+ tests/runtime/test_b11f1_manual_record_guard.py | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-017 | T003 · T004 · T085 · T091 · T100 | tests/runtime/test_send_fanout.py（全部手写图规格 · 不经构建器）+ 覆盖率：src/freegraph/runtime/_fanout.py 100%（行+分支） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-018 | T089 | 门禁 G30 PASS（署名头 100%） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-019 | T060 · T061 · T062 · T101 | tests/differential/parity_probe.py：D-145…D-147 fg_only PASS；D-29…D-37 两侧对跑因上游缺席 skip（见遗留问题） | D-145…D-147 fg_only PASS · D-29…D-37 上游缺席 skip（见遗留问题） |
| FR-020 | T019 · T045 · T047 · T048 · T077 · T080 | 既有静态边 / Command 回归套件（全量档） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-021 | T086 | 门禁 G1–G30 编号连续（G21 / G25 / G30 已跑） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-022 | T001 · T063 · T064 · T065 · T066 · T067 · T068 · T069 · T070 · T071 · T072 · T073 · T074 · T084 · T093 · T094 · T102 · T103 · T104 · T105 · T106 | spec §B 回溯修订清单 F-1…F-34 + tests/runtime/test_b11f1_delta_guard.py | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-023 | T032 | tests/runtime/test_send_fanout.py::test_fanout_writes_are_reduced_in_deterministic_order（≥3 轮逐项相等） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-024 | T076 | harness/features/B8F1_条件边路由与fresh读.md §2.1（接线 · 人工核对） | 登记（人工核对 · 非运行判据） |
| FR-025 | T099 | tests/runtime/test_send_contract.py::test_send_shape_mutability_and_hashability | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-026 | T099 | tests/runtime/test_send_contract.py::test_command_goto_four_writings_are_distinguishable + tests/runtime/test_send_fanout.py::test_t099_command_goto_no_jump_at_runtime | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-027 | T099 · T103 · T107 | tests/contracts/test_architecture.py（G7 · 23 符号）+ tests/runtime/test_send_contract.py | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-028 | T096 · T097 · T100 | tests/runtime/test_send_fanout.py::test_fanout_carries_timeout_and_descriptor_five_keys + ::test_encode_decode_fanout_roundtrip_carries_timeout_and_producer_task_id + ::test_decode_fanout_skips_legacy_payload_without_producer_task_id + ::test_nested_fanout_producer_task_id | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-029 | T097 · T098 · T100 · T104 · T105 | tests/runtime/test_send_fanout.py::test_fanout_carries_timeout_and_descriptor_five_keys + ::test_export_join_formula_l2_side + T104/T105 契约登记（跨 feature 段由 T107 集成测试） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-030 | T098 · T100 | tests/runtime/test_send_fanout.py::test_fanout_arg_projection_best_effort + ::test_fanout_circular_arg_falls_back_to_repr + ::test_fanout_deep_arg_falls_back_to_repr + ::test_project_arg_non_finite_floats_and_scalars + ::test_project_arg_to_jsonable + ::test_project_arg_broken_containers_fall_back_to_repr | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-031 | T096 · T100 · T106 · T107 | tests/runtime/test_send_fanout.py::test_parent_failure_message_names_b27f1_without_v2 | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| FR-032 | T106 · T107 | spec FR-032 表（GAP-1…GAP-5 · 逐条 owner）+ COMPAT.md 对应行 | 登记（人工核对 · 非运行判据） |
| FR-033 | T102 · T104 · T105 · T107 | spec §F 回溯修订登记 + tests/runtime/test_b11f1_delta_guard.py | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-001 | T021 · T022 · T056 · T057 · T091 | tests/runtime/test_send_fanout.py::test_carrier_b_calls_same_target_once_per_send_with_its_arg | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-002 | T030 · T036 · T055 | tests/runtime/test_send_fanout.py::test_fanout_writes_are_reduced_in_deterministic_order | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-003 | T038 · T043 · T044 | tests/runtime/test_send_fanout.py::test_unknown_target_fails_and_names_producer_and_target | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-004 | T045 · T046 · T047 · T048 | 既有静态边 / Command 回归套件（全量档） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-005 | T049 · T050 · T052 · T053 · T054 · T056 · T059 | tests/runtime/test_send_fanout.py::test_carrier_b_suppresses_static_edge_standard_call + ::test_carrier_a_goto_send_overlays_static_edge | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-006 | T022 · T028 | tests/runtime/test_send_fanout.py::test_carrier_b_calls_same_target_once_per_send_with_its_arg | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-007 | T023 · T027 · T051 | tests/runtime/test_send_fanout.py::test_fanout_runs_next_round_and_payload_is_one_shot | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-008 | T030 · T033 · T035 · T036 · T055 · T058 · T074 · T094 | tests/runtime/test_send_fanout.py::test_carrier_a_goto_send_overlays_static_edge + ::test_fanout_writes_are_reduced_in_deterministic_order | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-009 | T031 · T032 | tests/runtime/test_send_fanout.py::test_fanout_writes_are_reduced_in_deterministic_order | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-010 | T025 | tests/runtime/test_superstep_concurrency.py（既有并发 / 上限套件） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-011 | T034 · T037 · T074 · T093 · T094 · T095 | tests/runtime/test_send_fanout.py::test_fanout_round_is_atomic_on_error + ::test_each_fanout_task_gets_an_independent_interrupt_id | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-012 | T024 · T026 · T041 · T042 · T100 | tests/runtime/test_send_fanout.py::test_payload_shape_errors + ::test_single_goto_send_is_accepted + ::test_single_element_goto_list_is_accepted | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-013 | T039 · T040 · T091 · T100 | tests/runtime/test_send_fanout.py::test_reserved_and_invalid_targets + ::test_reserved_and_sentinel_messages_name_slot_and_value + ::test_parent_failure_message_names_b27f1_without_v2 | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-014 | T002 · T004 · T006 · T009 · T010 · T011 · T020 | 门禁 G25 PASS + tests/runtime/test_send_contract.py::test_send_is_defined_in_l1_and_reexported_by_the_facade | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-015 | T007 · T010 · T067 · T086 · T096 · T099 · T103 · T107 | 门禁 G7 / G30 + tests/contracts/test_architecture.py（23）+ tests/contracts/test_protocols.py::test_call_signature_is_frozen | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-016 | T003 · T004 · T085 | 覆盖率：src/freegraph/runtime/_fanout.py 100%（行+分支 · 2026-12-04 coverage 实测） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-017 | T005 · T082 · T083 · T090 · T107 | 本记录逐项表 + tests/runtime/test_b11f1_manual_record_guard.py | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-018 | T086 · T088 · T089 · T102 | 门禁 G30 PASS + contracts/upstream-parity.md 行号核对 | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-019 | T060 · T061 · T062 · T101 | tests/differential/parity_probe.py：D-145…D-147 fg_only PASS；D-29…D-37 两侧对跑因上游缺席 skip（见遗留问题） | D-145…D-147 fg_only PASS · D-29…D-37 上游缺席 skip（见遗留问题） |
| SC-020 | T063–T074 · T093–T095 · T084 · T102 · T103 · T104 · T105 · T106 · T107 | spec §B 回溯修订 F-1…F-34 + tests/runtime/test_b11f1_delta_guard.py | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-021 | T020 · T087 | 门禁 G26 / G27 + tests/runtime/test_no_env_reads.py | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-022 | T029 · T033 · T046 · T074 · T094 · T095 | tests/runtime/test_send_fanout.py::test_export_join_formula_l2_side + ::test_fanout_writes_are_reduced_in_deterministic_order | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-023 | T099 | tests/runtime/test_send_contract.py::test_send_shape_mutability_and_hashability | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-024 | T099 | tests/runtime/test_send_contract.py::test_command_goto_four_writings_are_distinguishable + tests/runtime/test_send_fanout.py::test_t099_command_goto_no_jump_at_runtime | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-025 | T099 · T103 · T107 | tests/contracts/test_architecture.py（G7 · 23 符号集合相等） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-026 | T096 · T097 · T100 | tests/runtime/test_send_fanout.py::test_fanout_carries_timeout_and_descriptor_five_keys | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-027 | T097 · T098 · T100 · T104 · T105 · T107 | tests/runtime/test_send_fanout.py::test_fanout_carries_timeout_and_descriptor_five_keys + ::test_export_join_formula_l2_side + ::test_fanout_input_state_uses_same_projection_as_descriptor + tests/runtime/test_b11f1_export_integration.py（跨 feature 段 · 下游未落地 skip） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-028 | T096 · T100 · T106 · T107 | tests/runtime/test_send_fanout.py::test_parent_failure_message_names_b27f1_without_v2 + spec FR-032 表（GAP owner） | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |
| SC-029 | T102 · T104 · T105 · T107 | tests/runtime/test_b11f1_delta_guard.py | passed（2026-12-04 全量 2506 passed / 18 预先存在环境失败 / 76 skipped） |

**覆盖率**：A1–A3（3/3）· SC（29/29）· FR（33/33）⇒ **65/65 = 100%**（无来源项数 == 0）。
## 人工验收（2026-12-04 实现轮收口）

- **结论**：发起者确认 **B11F1 人工验收通过**（2026-12-04 · `B11F1 acceptance: PASS`）。
- **依据**（均本轮实测 · 详见上方「T107 收口实测」）：
  - `harness/verification/B11F1/acceptance.py` → **PASS**；
  - `harness/demo/graph_core.py`（C18）→ **38/38 PASS**（退出码 0）；
  - 全量套件 → **2530 passed / 79 skipped**（18 条失败均为预先存在环境问题 · 与 HEAD 基线逐一相同 · 与本 feature 无关）；
  - 覆盖率 `src/freegraph/runtime/_fanout.py` → **100%**（行 + 分支）；
  - 门禁 G25 / G30 → **PASS**；差分 D-145 / D-146 / D-147（fg_only）→ **PASS**。
- **性质**：本记录为实现轮的**人工验收记录**，**不构成第二次破冻面追认**（spec SC-020 · F-1…F-14 的破冻面追认已于 2026-11-15 完成 · B11F1 不再发起第二次）。
- **记录方式**：由执行代理据发起者 2026-12-04 的明确指示（「人工验收通过」）代记；**验收结论归发起者**。

## 发起者追认

**追认文字（2026-11-15 · 发起者：杨家成）**

本人已完成 B11F1 的人工验收（全量测试 `1203 passed / 4 skipped`，B11F1 用例 `20 passed`，
`acceptance.py` 输出 `PASS`，差分探针 `60 / 60` 符合判词），并确认：

- 追认 **PR-1 / PR-2 / PR-3 / PR-9 / PR-13 / PR-14**；
- 追认回溯修订 **F-1…F-14**（`Send` 归 L1 · L1 符号面 20 → 21 · `Command.goto` / `NodeFunc` 放宽 · B10F1 任务标识 / 中断现场 · B7F1/B9F1/B12F1/B10F1 顺序 / 阶段 / 执行次数）；
- 追认偏离登记 **X-1 / X-3 / X-6**；
- 知悉并接受 **DR-03**（载体 A 叠加 · 载体 B `Send` 胜出）的口径差异。

⇒ **追认完成 · 可合入。**

---

## 2026-12-04 复核（B11F1 delta 修复轮）

- **环境**：`.venv`（Python 3.11，仓库工作区）。
- **C18 验收脚本**：`harness/demo/graph_core.py` ⇒ 汇总「断言 38 条 · 通过 38 · 失败 0」，
  结论 **PASS**，退出码 **0**（B6F1 / B7F2 / B7F3 已交付；历史「不可跑」登记关闭）。
- **B11F1 定向用例**：`.venv/bin/python -m pytest -q tests/runtime/test_send_fanout.py tests/runtime/test_send_contract.py`
  ⇒ **20 passed**。
- **结论**：SC-017 / SC-020 的历史判定覆盖偏离见下节；delta 的 SC-027 跨 feature 段与 SC-029 由 T107 的
  `test_b11f1_export_integration.py` / `test_b11f1_delta_guard.py` 承接（下游未落地时 skip）。
- **遗留问题**：C18 的「不可跑」条目已关闭；**DR-04 已关闭（B1F1 2026-12-03）**；其余 **DR-02 / DR-03 / DR-05 / DR-06** 仍按原登记。

- 差分场景 **D-29…D-37** 的**两侧对跑**因本机 venv 缺席 `langgraph` 而 **skip**（沿用 B5F2「缺席即 skip」纪律 · **非失败**）；freegraph 侧用例已由 `tests/runtime/test_send_fanout.py` 全量覆盖。**D-145…D-147**（fg_only · 不依赖上游）已 PASS。CI 的 Linux 全量档装上游后真跑。

## 判定覆盖偏离登记（2026-12-04 · 宪法 v1.13.0 迁移条款）

- **SC-017 / SC-020**：本 feature 为 2026-11-14 已实现历史特性，当轮未建立
  `tests/runtime/test_b11f1_manual_record_guard.py`。按宪法 v1.13.0 迁移条款
  「已实现特性 MUST NOT 因本条被回溯改写；同类缺口 MUST 以偏离登记方式补齐」，在此显式登记为
  **判定覆盖偏离**，不回溯改写历史任务。
- **后续消除路径**：由 **T107 的 `tests/runtime/test_b11f1_manual_record_guard.py`** 承接（五段式 + 来源覆盖表 +
  判定覆盖偏离登记 + 追认文字）；新增守卫 MUST 在本记录写就之后进入 CI，**MUST NOT** 造成永久红。

## T107 收口实测（2026-12-04 实现轮）

- **全量套件**：`.venv/bin/python -m pytest -q tests/`（排除 3 个 B21F1 文件 ——
  `opentelemetry` 缺席的收集错误 · 与 HEAD 基线相同）⇒
  **2530 passed / 18 failed / 79 skipped**。
- **18 条失败全部为预先存在环境问题**：在 HEAD 干净 worktree 上逐一复现相同
  （B21F1 契约/导出 ×10 · G21/G22/G23 门禁 ×7 · B21F1 验收脚本 ×1）⇒
  **本 feature 零新增失败**。
- **B11F1 定向**：`tests/runtime/test_send_fanout.py` **45 passed** ·
  `test_send_contract.py` **5 passed** · `test_b11f1_delta_guard.py` +
  `test_b11f1_manual_record_guard.py` **19 passed** ·
  `test_b11f1_export_integration.py` **3 skipped**（B19F1 未落地 `TraceRecord.fanout` ·
  owner = B19F1 · F-15 / F-28 · 落地后转绿）。
- **覆盖率**：`src/freegraph/runtime/_fanout.py` **100%**（行 + 分支 ·
  coverage 7.18.0 · SC-016）；`superstep.py` / `_span_hook.py` / `_time_travel.py`
  的未覆盖行均为**预先存在路径**（已逐行核对 · 非本 delta hunk）。
- **门禁**：G25 **PASS**（导入图单向）· G30 **PASS**（署名头 100% · 391 文件）·
  G21 3 条违规（与 HEAD 基线相同 · extras 未安装的环境问题）。
- **差分**：**D-145 / D-146 / D-147**（fg_only · 不依赖上游）**PASS**；
  D-29…D-37 两侧对跑因上游缺席 **skip**（见「遗留问题」）。
- **矩阵守卫**：`test_b24f1_compat.py`（Store 行 · B11F1 F-16 授权差异白名单）与
  `test_facade_gates.py`（TimeoutPolicy 行 · B11F1 白名单）**均通过**。

## 2026-12-04 delta 决策记录（Q1–Q5）

- **Q1 · `Send.timeout` 运行期归属**：B11F1 只**携带 + 导出**（任务元数据 / 描述符）；实际计时 / 取消归 **B29F1（v1 第 18 步）**。
- **Q2 · fan-out 导出数据契约**：5 个必需键 `producer_task_id` / `target` / `send_index` / `timeout` / `arg`（可选 `producer_node`）；
  落盘 / 第三方对接由 **B19F1 / B20F1 / B20F2 / B35F1** 承接。
- **Q3 · `arg` 的 JSON-safe 投影**：best-effort（`to_jsonable()` / Mapping / 基本类型 / `repr` 兜底）+ 内部可替换钩子；
  运行期 `arg` 逐字不变。
- **Q4 · 跨子图 `Send` / `PARENT`**：B11F1 只登记缺口并显式失败；**B27F1（v1 第 22 步）**承接。
- **Q5 · v1 runtime / export 缺口**：async / 子图 / 节点 timeout / IDE SDK / OTLP 第三方对接分别归
  **B30F1 / B27F1 / B29F1 / B34F1 / B35F1（均为 v1）**；无 v2。

## 2026-12-04 修复轮决策（Q6–Q8）

- **Q6 · `send_index` 口径**：**统一重编号 0..N-1**。范围是整个 producer 结果（含 `Command.goto` 序列与命令列表内的 `Command(goto=Send)`），不按单个 `Command` 重新从 0 开始。由 **T097** 实现、**T100** 测试、**D-146** 复核。
- **Q7 · 旧快照缺 `producer_task_id`**：**跳过该 `_FanOut` 条目（其全部 tasks 不恢复）并 `warnings.warn` 记录诊断**；不阻断恢复、不伪造新值。该宽容只限解码，新生成描述符 / 导出副本仍 MUST 携带该键（V-23）。
- **Q8 · `NodeFunc.__call__` 返回联合**：**拆成两个 list** —— `list[Command | StateDict]` 与 `list[Send]` 分开，`list[Command | StateDict | Send]` 不再作为最终口径；由 **T096** 修复 `protocols.py` / `test_protocols.py` / B2F1 `public-api.md`，**T107** 复核。

> **状态**：以上三项为 2026-12-04 修复轮新增决策；**不构成第二次破冻面追认**。
> T096–T101 已完成（2026-12-04 实现轮）；T107 收口后，本记录即 SC-017 的现行逐项表。
