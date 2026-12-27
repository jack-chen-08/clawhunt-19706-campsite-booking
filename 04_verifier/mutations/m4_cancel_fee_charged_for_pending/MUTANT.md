# m4_cancel_fee_charged_for_pending

单点变异（基于 solution 逐字节复制，只改 `camp/pricing.py` 一处）：待确认单取消也收 20% 取消费（应只对已确认单收）。

- 期望：验收必须捕获（exit ≠ 0）
- 最小捕获用例：`test_cr2026_02_pricing.py::test_cancellation_fee_zero_for_pending_booking`
- 复跑：`python3 scripts/run_verifier.py verifier/mutations/m4_cancel_fee_charged_for_pending`
