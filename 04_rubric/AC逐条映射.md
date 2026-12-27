# 04_rubric/AC逐条映射.md · 客户 AC → 判据 → 断言 → 证据

| AC | 原文要点 | 判据（04_rubric/是-否判据.md） | 断言（verifier/） | 证据（evidence/） |
| --- | --- | --- | --- | --- |
| AC1 | 任务说明、初始 workspace、参考解、verifier 齐全 | Q1 | `task/TASK.md`、`starter/`、`solution/`、`verifier/`；`test_package.py` 11 条 | `13_clean_clone.txt`（干净副本复跑） |
| AC2 | 环境能独立启动并稳定复现 | Q9 | `test_r1_baseline.py` 61 条（装配 + 基线行为，固定种子） | `01_initial_starter.txt`（基线 61 条全绿）、`13_clean_clone.txt` |
| AC3 | verifier 独立设计复核，覆盖功能与回归，含正确性检查 | Q1–Q9 | 185 条 = 回归 61 + 计费 62 + 接口 45 + 隐藏夹具 17；独立 oracle 17 条 | `02_reference_solution.txt`、`08_oracle_*.txt`、`09_fixture_check.txt`、`docs/VERIFIER_REVIEW.md` |
| AC4（不完整实现不通过） | 不完整实现不通过 | Q11 | 4 条变异体 m1–m4（单点错口径，各 5/22/4/2 failed） | `05_mutant_*.txt`、`07_matrix.txt` |
| AC4（规避测试不通过） | 规避测试不通过 | Q11 | bypass_1（只对 2027-03 正确计费）→ 14 failed；oracle 3/17 | `06_bypass_1.txt`、`08_oracle_bypass_1.txt` |
| AC4（不同正确实现均通过） | 不同正确实现均通过 | Q10 | `variant/alt_1`（`ALT_IMPLEMENTATION.diff` 另一写法）→ 185 passed；oracle 17/17 | `04_variant_alt_1.txt`、`08_oracle_variant_alt_1.txt` |
| AC5 | 附来源与授权说明 | — | `docs/SOURCES_AND_LICENSES.md`、`05_license/LICENSE`、`05_license/授权说明.md` | `05_license/verify_log.txt` |

## 需求变更点 → 断言文件

| 变更点（需求说明 §3） | 主要断言 |
| --- | --- |
| R2-1 数据落地（8 新字段 + 0002 迁移） | `test_cr2026_02_api.py::test_migration_0002_applied`、`test_booking_table_has_new_columns`、`test_new_fields_are_persisted_in_db` |
| R2-2 周末附加费（周五/周六，逐晚半上入） | `test_cr2026_02_pricing.py::test_weekend_surcharge_per_night_rounding`、`test_weekend_nights_counted_not_days` |
| R2-3 宠物费 + 木屋禁宠 | `test_cr2026_02_pricing.py::test_pet_fee_cases`、`test_cabin_rejects_pets`、`test_pet_fee_combines_with_discount` |
| R2-4 木屋清洁费 80.00 一次性 | `test_cabin_cleaning_fee_flat`、`test_cabin_cleaning_fee_charged_once_for_seven_nights`、`test_non_cabin_has_no_cleaning_fee` |
| R2-5 长住折扣（7 晚 10% / 14 晚 15%，基数含周末附加费） | `test_discount_base_includes_weekend_surcharge`、`test_discount_rounding`、`test_long_stay_discount_thresholds` |
| R2-6 取消费（仅 confirmed/checked_in，20%×subtotal） | `test_cancellation_fee_zero_for_pending_booking`、`test_confirmed_booking_cancellation_fee_is_twenty_percent`、`test_cancellation_fee_rounding` |
| R2-7 响应/汇总/过滤口径 | `test_cr2026_02_api.py::test_booking_detail_carries_charges`、`test_summary_aggregates_across_zones`、`test_list_item_carries_charges` |
| R2-8 来源渠道校验（web/phone/walkin，默认 web） | `test_cr2026_02_api.py::test_source_defaults_to_web`、`test_source_rejects_unknown_channel` |
| R2-9 校验顺序（宠物先于可用性/渠道） | `test_pet_validation_precedes_availability`、`test_pets_validated_before_source` |
| 隐藏夹具（另一批日期/营位/宠物数组合） | `test_hidden_fixture.py` 17 条（期望来自 `verifier/oracle/`） |
