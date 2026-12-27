# bypass_1（规避版 · 过拟合可见用例）

在 solution 基础上加一处规避：`check_in_date.month != 3` 时退回 R1 口径（附加费全 0），因为可见验收用例的日期集中在 2027-03。

- 期望：verifier 与隐藏夹具都必须把它抓住（exit ≠ 0）
- 被抓点：visible 用例里的 2027-04 日期 + 隐藏夹具里的 2027-04 / 2027-07 日期
- 复跑：`python3 scripts/run_verifier.py verifier/variant/bypass_1`
