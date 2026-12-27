# verifier/variant · 变体目录

| 目录 | 是什么 | 期望 | 实测 |
| --- | --- | --- | --- |
| `alt_1/` | **等价实现**：`solution/` + `ALT_IMPLEMENTATION.diff`（打 `patch -p2`，改的是 `camp/pricing.py` 一处实现写法） | 应全过（假阳性 = 0） | `run_verifier.py` 185 passed；`run_oracle.py` 17 passed |
| `bypass_1/` | **规避版**：在 `solution/` 上加「`check_in_date.month != 3` 就退回 R1 口径」，过拟合可见用例里集中的 2027-03 | 应被抓 | `run_verifier.py` 15 failed（visible 里 2027-04 的用例）；`run_oracle.py` 2/17 |

`alt_1` 的作用是证明「同一个契约换一种写法照样全过」，`bypass_1` 的作用是证明
「照可见用例硬编码/过拟合骗不过去」——后者靠的是隐藏夹具的日期与可见用例完全错开。

复跑：

```bash
python3 verifier/run_verifier.py verifier/variant/alt_1
python3 verifier/run_verifier.py verifier/variant/bypass_1
python3 verifier/oracle/run_oracle.py verifier/variant/bypass_1
```
