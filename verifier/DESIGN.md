# verifier/DESIGN · 验收测试设计（195 行内的取舍写在这里）

## 1. 观察面：只用 HTTP + Django 自省

`verifier/` 下的 185 条用例**不 import 候选工程的任何业务模块**（不 `from camp.pricing import ...`），只走：

- `django.test.Client` 打 `/api/camp/...`（JSON 请求 + JSON 响应与状态码）；
- Django 自省：`MigrationRecorder` 查迁移是否应用、`connection.introspection.get_table_description`
  查 `camp_booking` 是否真有那 8 列（防「只在 serializer 里补字段不落库」）；
- `apps.get_model("camp", "Campsite")` 仅用于铺 11 个营位底座（测试夹具，不读候选逻辑）。

这样实现怎么重构内部（换函数名、拆模块、换 ORM 写法）都不影响判分；接口契约与数据库落点是唯一的判据。

## 2. 文件分工（共 185 条）

| 文件 | 条数 | 管什么 |
| --- | --- | --- |
| `test_r1_baseline.py` | 61 | R1 回归：营位列表/详情、建单校验、状态机 409、冲突 409、单号流水、列表过滤 `?status=`、序列化字段不变 |
| `test_cr2026_02_pricing.py` | 62 | 计费口径：周末晚数计法、每晚上限式量化、折扣阈值 6/7/13/14、宠物费上下限与木箱禁宠、清洁费、合计、取消费、取消后金额不变 |
| `test_cr2026_02_api.py` | 45 | 接口与落库：8 个新字段的响应形状与 DB 持久化、`source` 缺省/null、迁移 0002、列存在性、列表四个过滤参数与非法日期 400、`summary/` 结构、已取消单被汇总排除 |
| `test_hidden_fixture.py` | 17 | 隐藏夹具：读 `hidden/bookings_fixture.json`（独立 oracle 产出），日期刻意用 2027-04 / 2027-07 |

运行入口：`verifier/run_verifier.py <目标目录>`（cwd 切到目标目录、`DJANGO_SETTINGS_MODULE=campdesk.settings`，
最后一行固定 `VERIFIER: N passed, M failed, K error, exit=<code>`）。

## 3. 独立 oracle（`verifier/oracle/`）

- `oracle_cases.py`：用 `fractions.Fraction` + 整数分量除法重算 `ROUND_HALF_UP`（**不用 Decimal**、
  不 import 候选代码），17 条期望表全部由此现算；
- `build_fixture.py` → 落盘 `hidden/bookings_fixture.json`；`hidden/check_fixture.py` 校验落盘与现算逐字节一致（防手改夹具）；
- `run_oracle.py`：把 17 条打到目标 HTTP 接口，最后一行 `ORACLE: N passed, M failed, exit=<code>`。
- 可见用例（168 条）里的日期集中在 2027-03；隐藏夹具刻意用 2027-04 / 2027-07 ——
  「只对可见月份做真计费」的规避实现在这里整片挂（实测 2/17，见 `evidence/08_oracle_bypass_1.txt`）。

## 4. 四态（`scripts/run_matrix.py` → `verification-artifacts/matrix.json`）

| 用例 | 目标 | 期望 | 实测 |
| --- | --- | --- | --- |
| initial | `starter` | 应挂 | 64 passed / 121 failed |
| reference | `solution` | 应全过 | 185 passed |
| equivalent_1 | `verifier/variant/alt_1`（`ALT_IMPLEMENTATION.diff`） | 应全过（假阳性=0） | 185 passed |
| semi_1 | `mutations/m1_surcharge_rounds_total` | 应被抓 | 5 failed |
| semi_2 | `mutations/m2_discount_base_excludes_weekend` | 应被抓 | 22 failed |
| semi_3 | `mutations/m3_cabin_allows_pets` | 应被抓 | 3 failed |
| semi_4 | `mutations/m4_cancel_fee_charged_for_pending` | 应被抓 | 2 failed |
| bypass_1 | `variant/bypass_1`（只对 2027-03 真计费） | 应被抓 | 15 failed（oracle 2/17） |

## 5. 变异体定位（每条只改一处）

| 变异体 | 改的文件 | 单点改动 | 最小捕获用例 |
| --- | --- | --- | --- |
| m1 | `camp/pricing.py` | 周末加价整段算：`q2(fee×0.25×w)` | `test_weekend_surcharge_per_night_rounding` |
| m2 | `camp/pricing.py` | 折扣基数取 `fee×nights`（不含周末加价） | `test_discount_base_includes_weekend_surcharge` |
| m3 | `camp/views.py` | 关掉木屋禁宠校验 | `test_cabin_rejects_pets` |
| m4 | `camp/pricing.py` | 待确认单取消也收 20% | `test_cancellation_fee_zero_for_pending_booking` |

## 6. 不覆盖 / 已知边界（见 `docs/BLOCKING_CRITERIA.md`）

- 不查代码风格、不查是否抽了函数、不查 `pricing.py` 是否存在（那是参考解的选择，不是契约）；
- 不查 PostgreSQL 方言（验收跑 sqlite 内存库；`DATABASE_URL` 切换只在 `starter/README` 说明里给）；
- 不查并发/性能（区间冲突只测顺序语义，不测两个并发事务同时抢同一区间）；
- 不查前端/管理后台（本次变更没有相关交付）。
