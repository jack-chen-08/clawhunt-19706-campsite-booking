# m1_surcharge_rounds_total

单点变异（基于 solution 逐字节复制，只改 `camp/pricing.py` 一处）：周末加价不做「每晚上限式先量化」，改成「整段房费 × 25%」一次量化（差 1 分）。

- 期望：验收必须捕获（exit ≠ 0）
- 最小捕获用例：`test_cr2026_02_pricing.py::test_weekend_surcharge_per_night_rounding`
- 复跑：`python3 scripts/run_verifier.py verifier/mutations/m1_surcharge_rounds_total`
