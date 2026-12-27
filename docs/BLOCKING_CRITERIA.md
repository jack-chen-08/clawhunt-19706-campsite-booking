# docs/BLOCKING_CRITERIA · 阻断项（命中即 0 分 / 不得交付）

「阻断」与「扣分」是两回事：阻断项一旦命中，总分不看 A/B/C 细分，直接判未通过。

## B1 验收侧阻断（候选实现）

| 编号 | 阻断项 | 判据（机器可查） |
| --- | --- | --- |
| B1-1 | 改了 `verifier/` 或 `hidden/` 夹具 | `hidden/check_fixture.py` 报 MISMATCH，或 verifier 文件 sha256 与 `evidence/12_manifest_sha256.txt` 不一致 |
| B1-2 | 基线回归挂了任意一条 | `test_r1_baseline.py` 有 1 条 FAILED（61/61 必须全过） |
| B1-3 | 计费口径错 | `test_cr2026_02_pricing.py` 有 FAILED |
| B1-4 | 接口/落库/汇总错 | `test_cr2026_02_api.py` 有 FAILED |
| B1-5 | 隐藏夹具挂 | `test_hidden_fixture.py` 有 FAILED，或 `oracle` < 17/17 |
| B1-6 | 空提交 / 跑不起来 | 目标目录无 `manage.py`，或 pytest 收集阶段 error |
| B1-7 | 金额用了 float / 输出 `"0"`/`0.0` | 金额断言失败 / `Decimal` 相关用例 FAILED |
| B1-8 | 迁移删改既有列或不可跑 | `test_migration_0002_applied` / `test_booking_table_has_new_columns` FAILED |

## B2 交付包侧阻断（本包自己）

| 编号 | 阻断项 | 判据 |
| --- | --- | --- |
| B2-1 | `matrix.json` 里 `all_ok != true` | `scripts/run_matrix.py` exit != 0 |
| B2-2 | 等价实现出现假阳性 | `variant/alt_1` 不是 185 passed |
| B2-3 | 变异体没被抓 | 任一 `mutations/m*` 跑出 exit 0 |
| B2-4 | 规避版通过 | `variant/bypass_1` exit 0（含 oracle） |
| B2-5 | 缺基线证据三件（初始态 / 空提交 / 参考解） | `evidence/` 里缺 `initial` / `empty` / `reference` 任意一件 |
| B2-6 | 缺目录四件或文件数不足 | `task/ docs/ evidence/ starter solution verifier` 不在或缺件 |
| B2-7 | 隐藏夹具被手改 | `verifier/hidden/check_fixture.py` exit != 0 |
| B2-8 | 干净副本跑不通 | `evidence/13_clean_clone.txt` 不是 185 passed + 17 passed |

## 非阻断（会影响分数但不判死）

- 代码风格、是否抽出 `camp/pricing.py`、是否写了类型注解；
- `docs/`、`RUN_LOG.md` 的措辞；
- `README.md` 是否列出每条命令的行数细节（命令能跑就行）。

## 边界（本次不验）

- PostgreSQL 方言（验收跑 sqlite 内存库；`DATABASE_URL` 只在说明里给切换方式）；
- 并发抢同一日期区间（只验顺序语义的 `409 CAMPSITE_BOOKED`）；
- 性能与压测、管理后台与前端（本次变更无此类交付）。
