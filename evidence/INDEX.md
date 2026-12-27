# evidence/INDEX · 基线证据索引

全部由 `python3 scripts/run_evidence.py` 一键重出（2026-12-27，WSL，Python 3.12 / Django 6.1.4 /
pytest 9.1.1 / pytest-django 4.14.0）。每份文件首行是命令与时间，末行是退出码。

| # | 文件 | 是什么 | 命令 | 期望 / 实测 |
| --- | --- | --- | --- | --- |
| 1 | `01_initial_starter.txt` | 初始态（starter）验收 | `python3 verifier/run_verifier.py starter` | 应挂 · 64 passed / 121 failed |
| 2 | `02_reference_solution.txt` | 参考解（solution）验收 | `python3 verifier/run_verifier.py solution` | 应全过 · 185 passed |
| 3 | `03_empty_submission.txt` | 空提交（`_empty_submission/` 空目录） | `python3 verifier/run_verifier.py evidence/_empty_submission` | 应挂 · exit 2（无 manage.py） |
| 4 | `04_variant_alt_1.txt` | 等价实现（`ALT_IMPLEMENTATION.diff`） | `python3 verifier/run_verifier.py verifier/variant/alt_1` | 应全过 · 185 passed（假阳性 0） |
| 5 | `05_mutant_m1..m4_*.txt` | 4 条单点变异体 | `python3 verifier/run_verifier.py verifier/mutations/m*/` | 全部应被抓 · 5 / 22 / 4 / 2 failed |
| 6 | `06_bypass_1.txt` | 规避版（只对 2027-03 真计费） | `python3 verifier/run_verifier.py verifier/variant/bypass_1` | 应被抓 · 14 failed |
| 7 | `07_matrix.txt` | 四态判定表原文 | `python3 scripts/run_matrix.py` | `all_ok = True`（落在 `verification-artifacts/matrix.json`） |
| 8 | `08_oracle_*.txt` | 独立 oracle 实跑（reference/initial/alt_1/bypass_1/4 变异体） | `python3 verifier/oracle/run_oracle.py <目标>` | reference 17/17 · initial 0/17 · alt_1 17/17 · bypass_1 3/17 · 变异体 14/12/16/16 |
| 9 | `09_fixture_check.txt` | 隐藏夹具与 oracle 现算一致性 | `python3 verifier/hidden/check_fixture.py` | `FIXTURE OK: 17 cases` |
| 10 | `10_score_table.txt` | 打分表原文（9 个参照目标） | `python3 scripts/score.py --json evidence/score_table.json` | reference / equivalent_1 = 100.00 |
| 11 | `11_sizes.txt` | 各目录/清点文件数与体积 | `scripts/run_evidence.py` | 记录用 |
| 12 | `12_manifest_sha256.txt` | 包内文件 sha256 清单（除 evidence/ 与缓存） | `scripts/run_evidence.py` | 防篡改基线 |
| 13 | `13_clean_clone.txt` | 干净副本复跑（`/tmp` 新目录，不带 evidence） | 见文件首行 | 185 passed + 17 passed |

## 关键数字（本轮实测）

- 用例总数 **185** = 基线回归 61 + 计费 62 + 接口 45 + 隐藏夹具 17；
- 参考解 185/185、等价实现 185/185（假阳性 0）、初始态 64/185、空提交 0；
- 变异体 4/4 被抓（5 / 22 / 4 / 2 failed）；规避版被抓（14 failed，oracle 3/17）；
- 打分：`reference` 100.00、`equivalent_1` 100.00、`initial` 26.36、`semi_1..4` 95.96 / 85.79 / 97.38 / 98.47、`bypass_1` 86.28、`empty_submission` 8.00（仅包体量分，仍 BLOCK）。

## 复跑

```bash
python3 scripts/run_evidence.py     # 约 2 分钟，重写本目录 13 件 + mutants_summary.json
```

> 包体「一致性」以 `12_manifest_sha256.txt` 为准：改过任何包内文件都必须重跑本脚本重签 manifest。
