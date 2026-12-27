# m3_cabin_allows_pets

单点变异（基于 solution 逐字节复制，只改 `camp/views.py` 一处）：删掉「木屋不允许带宠物」这道校验（木屋带宠物照收 30.00/只/晚）。

- 期望：验收必须捕获（exit ≠ 0）
- 最小捕获用例：`test_cr2026_02_pricing.py::test_cabin_rejects_pets`
- 复跑：`python3 scripts/run_verifier.py verifier/mutations/m3_cabin_allows_pets`
