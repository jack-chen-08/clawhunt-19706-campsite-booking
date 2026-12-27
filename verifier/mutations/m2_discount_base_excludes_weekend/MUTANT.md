# m2_discount_base_excludes_weekend

单点变异（基于 solution 逐字节复制，只改 `camp/pricing.py` 一处）：长住折扣基数取「不含周末加价」的纯房费，而非 subtotal。

- 期望：验收必须捕获（exit ≠ 0）
- 最小捕获用例：`test_cr2026_02_pricing.py::test_discount_base_includes_weekend_surcharge`
- 复跑：`python3 scripts/run_verifier.py verifier/mutations/m2_discount_base_excludes_weekend`
