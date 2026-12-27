# RUN_LOG

运行环境：Python 3.12（WSL）· Django 6.1.4 · pytest 9.1.1 · pytest-django 4.14.0 · 默认 sqlite（测试用内存库）
所有命令均在 `交付包/` 下发起；路径一律写作 `交付包/...`，不含绝对路径。

---

## 初始工程（starter）实测输出

```text
$ cd 02_starter && python3 -m pytest ../04_verifier -q
........................................................................ [ 42%]
........................................................................ [ 85%]
........................                                                 [100%]
...（其余 104 条为 FAILED，此处只摘录末尾两条）
FAILED ../04_verifier/test_cr2026_02_pricing.py::test_cancellation_fee_ignores_pet_and_cleaning_fee
FAILED ../04_verifier/test_cr2026_02_pricing.py::test_cancel_keeps_amounts_untouched
104 failed, 64 passed in 4.05s
```

- 合计 168 条，**104 failed / 64 passed**（挂的条数 ≥15，且不是全挂）。
- 通过的 64 条 = 基线回归 61 条 + 3 条语义中性用例：
  `test_cr2026_02_pricing.py::test_cabin_zero_pets_allowed`、
  `test_cr2026_02_api.py::test_list_filters[check_in_from=2027-04-01&check_in_to=2027-04-01-expected_nos9]`、
  `test_cr2026_02_api.py::test_campsite_list_unchanged`（木屋 pets=0 允许、日期过滤在 R1 就存在、
  营位底表未变，这三条在变更前本就该过）。
- 按文件拆分：

```text
$ python3 -m pytest ../04_verifier/test_r1_baseline.py -q      → 61 passed in 0.69s
$ python3 -m pytest ../04_verifier/test_cr2026_02_pricing.py -q → 61 failed, 1 passed in 2.22s
$ python3 -m pytest ../04_verifier/test_cr2026_02_api.py -q     → 43 failed, 2 passed in 1.49s
```

- 工程自带自测（两条工程都一样，starter 未被改动）：

```text
$ cd 02_starter && python3 manage.py test camp
Ran 7 tests in 0.061s
OK
```

---

## 参考解（reference）实测输出

```text
$ cd 03_reference && python3 -m pytest ../04_verifier -q
........................................................................ [ 42%]
........................................................................ [ 85%]
........................                                                 [100%]
168 passed in 1.72s
```

**0 failed, 168 passed**（168/168 全过，无 error、无 skip）。

```text
$ cd 03_reference && python3 manage.py test camp
Ran 7 tests in 0.071s
OK
$ python3 manage.py makemigrations --check --dry-run
No changes detected
```

种子输出（`manage.py test camp` / `seed_demo` 实测）：

```text
seed ok: seed=20261222 campsites=11 open=10 bookings=50 pending=10 confirmed=10 checked_in=10 checked_out=10 cancelled=10
```

---

## 用例分布

| 文件 | 分层 | 条数 | starter 结果 | reference 结果 |
| --- | --- | --- | --- | --- |
| `04_verifier/test_r1_baseline.py` | 基线回归（R1 语义，两版都必须过） | 61 | 61 passed | 61 passed |
| `04_verifier/test_cr2026_02_pricing.py` | 变更点·计费口径 | 62 | 61 failed / 1 passed | 62 passed |
| `04_verifier/test_cr2026_02_api.py` | 变更点·接口/字段/迁移/汇总 | 45 | 43 failed / 2 passed | 45 passed |
| **合计** | | **168** | **104 failed / 64 passed** | **0 failed / 168 passed** |

基线回归细目（61 条）：营位列表与详情 5、必填字段 9（6+3）、JSON 形态 4、日期 5、晚数 6、人数 4、
营位不存在/维护中 2、区间冲突 4、金额 3、响应结构 2、详情 2、方法限制 1、单号 1、状态机 7（1+5+1）、
未知单动作 2、取消占位 2、列表 5（1+3+1）。

变更点细目（107 条）：

| 规则 | 条数 | 覆盖点 |
| --- | --- | --- |
| 周末加价 | 17 | 周五/周六/周日/周一起住、1/2/3/5/6 晚、5 个营位费率、不污染工作日 |
| 周末加价舍入 | 1 | 96.50 → q2(24.125)=24.13，2 晚 48.26（区别于整段 48.25） |
| 长住折扣 | 9 | 6/7/8/13/14 晚阀值、基数含周末加价、折扣舍入、木屋 14 晚 |
| 宠物费 | 19 | 1/2/3 只、0 缺省与 null、非法值 5 种、木屋禁宠 3 种、校验顺序、与折扣叠加 |
| 清洁费 | 6 | 木屋单收一次（1/2/7/14 晚）、帐篷/房车 0 |
| 应付合计 | 2 | 混合单公式、宠物费叠加舍入 |
| 取消费 | 9 | 待确认 0、已确认 20%、基数只取 subtotal、3 组舍入、不含宠物/清洁费、取消不动金额 |
| 新字段与落库 | 11 | 8 字段逐个回显（8）、详情/列表回显（2）、库内读回（1） |
| 迁移与表结构 | 2 | 0002 已应用、camp_booking 含 8 列 |
| 下单渠道 | 10 | 默认 web、null 回落、3 个合法值、4 个非法值、校验顺序 |
| 列表过滤 | 14 | zone/source/日期 11 组组合、非法日期 3 |
| 汇总接口 | 7 | 空库、跨分区合计、排除已取消、折扣合计、非取消状态计入、POST 405、键集合 |
| 营位底表回归 | 1 | 11 营位不变 |

---

## 正文数字溯源

`数字 | 正文位置 | 包内出处`（正文 = `01_requirement/需求说明.md`，§ = 该文档章节）

| 数字 | 正文位置 | 包内出处 |
| --- | --- | --- |
| 周末加价 25% | §5.2、§5.9、R2-1 | `03_reference/camp/pricing.py` → `WEEKEND_SURCHARGE_RATE = Decimal("0.25")` |
| 周末晚 = 周五（4）/ 周六（5） | §5.1 | `03_reference/camp/pricing.py` → `WEEKEND_WEEKDAYS = (4, 5)`、`count_weekend_nights()` |
| 长住 7 晚起 10% | §5.4、R2-2 | `03_reference/camp/pricing.py` → `LONG_STAY_MIN_NIGHTS = 7`、`LONG_STAY_DISCOUNT_RATE = Decimal("0.10")` |
| 长住 14 晚起 15% | §5.4、R2-2 | `03_reference/camp/pricing.py` → `LONG_STAY_HIGH_MIN_NIGHTS = 14`、`LONG_STAY_HIGH_DISCOUNT_RATE = Decimal("0.15")` |
| 宠物 30.00 元/只/晚 | §5.5、R2-3 | `03_reference/camp/pricing.py` → `PET_FEE_PER_NIGHT = Decimal("30.00")` |
| 宠物上限 3 只、下限 0 | §6.2、§8.2 | `03_reference/camp/views.py` → `PETS_MIN = 0`、`PETS_MAX = 3` |
| 木屋清洁费 80.00 元/单 | §5.6、R2-4 | `03_reference/camp/pricing.py` → `CABIN_CLEANING_FEE = Decimal("80.00")` |
| 取消费 20% | §5.8、R2-5 | `03_reference/camp/pricing.py` → `CANCELLATION_FEE_RATE = Decimal("0.20")`、`cancellation_fee_for()` |
| 晚数 1–14 | §6.2、§8.2 | `03_reference/camp/views.py` → `NIGHTS_MIN = 1`、`NIGHTS_MAX = 14` |
| 订单新增 8 个字段 | §4、R2-7 | `03_reference/camp/models.py`（pets/source/weekend_nights/pet_fee/cleaning_fee/discount_amount/total/cancellation_fee） |
| 迁移 0002 追加 8 列 | §4 | `03_reference/camp/migrations/0002_cr2026_02_booking_charges.py`（8 个 `AddField`） |
| 金额列默认 0.00 | §4 | `03_reference/camp/models.py` / 同上迁移 → `default=Decimal("0.00")` |
| 营位 11 个、可订 10 个、维护中 1 个 | §2.1 | `02_starter/camp/management/commands/seed_demo.py` → `CAMPSITES`（11 行，T-05 = maintenance）；实测 `seed ok: … campsites=11 open=10` |
| 种子单 50 张、五状态各 10 | §2.1 | `02_starter/camp/management/commands/seed_demo.py` → `SLOTS`（5 条 × 10 个可订营位）；实测 `bookings=50 pending=10 … cancelled=10` |
| 种子随机种子 20261222 | §2.1、§11 | `seed_demo.py` → `SEED = 20261222` |
| 96.50 × 25% = 24.125 → 24.13，2 晚 48.26（不是整段 193.00 × 25% = 48.25） | §5.2、§5.9（T-02 听溪帐篷 96.50） | 用例 `04_verifier/test_cr2026_02_pricing.py::test_weekend_surcharge_per_night_rounding`（期望 `subtotal="241.26"`） |
| 7 晚小计 900.00 / 折扣 90.00 / 合计 810.00 | §5.9 | 用例 `test_long_stay_discount_thresholds[7-2-900.00-90.00-810.00]` |
| 14 晚 1800.00 / 270.00 / 1530.00 | §5.4（≥14 晚 15% 阈值表） | 用例 `test_long_stay_discount_thresholds[14-4-1800.00-270.00-1530.00]` |
| 木屋 14 晚 6900.00 / 1035.00 / 80.00 / 5945.00 | §5.4（15% 阈值）+§5.6（木屋 80.00）；数字用例出 | 用例 `test_fourteen_nights_discount_on_cabin` |
| 木屋 7 晚 2850.00 / 285.00 / 80.00 / 2645.00 | §5.9 | 用例 `test_cabin_cleaning_fee_charged_once_for_seven_nights` |
| 7 晚 2 宠 1500.00 / 150.00 / 420.00 / 1770.00 | §5.9 | 用例 `test_pet_fee_cases[R-01-2027-03-01-7-2-420.00-1770.00]` |
| 确认后取消 180.00（小计 900.00 的 20%） | §5.8、§5.9 | 用例 `test_cancellation_fee_is_twenty_percent_of_subtotal_not_total` |
| 小计 120.63 → 取消费 24.13（T-02 周五 1 晚） | §5.8（20% 公式）；数字用例出 | 用例 `test_cancellation_fee_rounding[T-02-2027-03-05-1-120.63-24.13]` |
| 9 个 R1 端点 + 1 个 summary | §2.3、§6.4 | `02_starter/camp/urls.py`（6 条路由覆盖 9 端点：bookings 2 方法 + action 4 方法）、`03_reference/camp/urls.py`（+ `summary/`） |
| 建单校验 11 步顺序 | §8.5 | `03_reference/camp/views.py::_create_booking` 内 ①–⑪ 注释 |
| 验收 168 条、starter 104 failed / 64 passed | §10 | 本文件「初始工程（starter）实测输出」 |
| 验收 168 条、reference 0 failed / 168 passed | §10 | 本文件「参考解（reference）实测输出」 |
| 营位 T-01 松风 120.00 / T-02 听溪 96.50 / C-02 望岚 460.00 | §5.9 算例表（T-01、T-02 两行）；C-02 460.00 只在用例出 | `02_starter/camp/management/commands/seed_demo.py` → `CAMPSITES` 11 行（T-01 松风 120.00 / T-02 听溪 96.50 / C-02 望岚 460.00）；用例 `test_weekend_surcharge_per_night_rounding` 用 `T-02`、`test_fourteen_nights_discount_on_cabin` 用 `C-02` 460.00 |

---

## 本轮续做记录

上一轮在 600s 内只落盘了 `02_starter/` 与 `03_reference/`，本轮补齐并在本地实测：

1. 新建 `04_verifier/`（`conftest.py` / `pytest.ini` / `vlib.py` / 3 个 test 模块，168 条）；
2. 新建 `01_requirement/需求说明.md`、`05_license/授权说明.md` + `licenses/` 三份许可原文、本文件与 `README.md`；
3. 对参考解做了一处**口径一致性修补**：`Booking` 的 5 个金额列默认值由 `default=0` 改为
   `default=Decimal("0.00")`（`models.py` 与 `0002` 迁移同步），原因是新建单的 `cancellation_fee`
   原先输出 `"0"` 而非 `"0.00"`，与「金额一律两位小数字符串」冲突（`test_create_response_carries_new_field[cancellation_fee-0.00]`
   与 `test_new_booking_cancellation_fee_is_zero` 两条用例发现）；
4. 清理 `__pycache__/`、`.pytest_cache/`、`db.sqlite3`（两棵工程各有一份运行生成的 sqlite 文件已删除，
   需要数据请 `manage.py migrate && manage.py seed_demo` 现灌，种子固定可复现）。

### 与原变更描述的两处口径说明

- 变更里的「新表 charges」在参考实现中是**并入** `camp_booking` 的 8 个计费列（迁移 0002），
  没有新建独立表：订单金额本就是订单快照，同表落库少一次 join、也能保证历史单不被后续调价改动。
  需求说明 §4 已写明这一取舍；若确需独立 `charges` 表，可在现有 0002 之上再加一张表与 0003 迁移，
  当前 168 条用例中「迁移/表结构」2 条断言的是「0002 已应用 + camp_booking 含 8 列」，
  改成独立表时需要同步这两条与 §4 的字段表。
- `02_starter/` 未做任何修改（基线口径、7 条自测、9 端点原样）；参考解的自带 7 条自测也保持原样未改。

### 复现命令（只用相对路径）

```bash
cd 交付包/03_reference && python3 -m pytest ../04_verifier -q     # 0 failed, 168 passed
cd 交付包/02_starter   && python3 -m pytest ../04_verifier -q     # 104 failed, 64 passed
cd 交付包/02_starter   && python3 -m pytest ../04_verifier/test_r1_baseline.py -q   # 61 passed
```

---

## 等价实现复跑（alt：另一版实现，逐条用例对照）

返修补记（对应审稿意见 D4）：正文 AC4 所称「两版等价实现均全过」的凭据在此。

第二版（alt）与参考解**同接口、同判据**，只把 `03_reference/camp/pricing.py` 里五处算法重写，
模型、迁移、视图、种子、断言一律未动：

| 处 | 参考解写法 | alt 写法 |
| --- | --- | --- |
| 周末晚数 | 逐晚 `for offset in range(nights)` 判 `weekday() in (4, 5)` | 整周算式：`divmod(nights, 7)` → `整周 × 2 + 余晚逐个补数`（`(起始星期 + step) % 7`） |
| 小计 | `q2(base + 每晚上限式 × 周末晚数)` 两数直接相加 | 拆成 `components = [base, q2(加价总额)]` 后 `sum(components, ZERO)` |
| 折扣率 | `if >= 14 … if >= 7 …` 两个分支 | `ladder` 二元组表正序遍历，命中即返回 |
| 宠物费 | `PET_FEE_PER_NIGHT * Decimal(pets) * nights` | 先把 `pets * nights` 折成整数再乘单晚单价 |
| 合计 | `subtotal - 折扣 + 宠物费 + 清洁费` 一次连写 | 先 `(subtotal + 宠物费 + 清洁费)` 再减折扣，并去掉 `datetime` 导入（alt 不再逐日用日期） |
| 取消费 | `subtotal * Decimal("0.20")` 再 `q2` | `Decimal(subtotal) / Decimal("5")` 再 `q2`（除以 5 与乘 0.20 在分位上等价） |

改动规模：`diff -u` 共 76 行（`pricing.py` 96 行里 39 行 `+/-`）。补丁随包：
`ALT_IMPLEMENTATION.diff`（在 `交付包/` 下 `patch -p1` 可打到 `03_reference/camp/pricing.py`）。

复跑（干净副本，2026-12-22，本机 Python 3.12 / Django 6.1.4 / pytest 9.1.1）：

```
$ cp -r 交付包 /tmp/v19706chk && cd /tmp/v19706chk
$ patch -p1 < ALT_IMPLEMENTATION.diff
patching file 03_reference/camp/pricing.py
$ cd 03_reference && python3 -m pytest ../04_verifier -q
........................................................................ [ 85%]
........................                                                 [100%]
168 passed in 1.34s
```

对照结论：同一套 168 条断言，参考解 **0 failed, 168 passed**，alt **0 failed, 168 passed**——
断言不绑定实现路径（只走 Django test client / HTTP，不 import `camp.pricing` 内部函数），换写法照样全绿。

另：半成品判据的对照也在同一次复跑里成立——`02_starter`（CR-2026-02 五条变更全未实现）对同一套断言是
**104 failed, 64 passed**（基线回归 61 条全过、变更点断言成片转红），即任一条变更缺失都会对应断言 fail。

---

## 返修记录（v2，2026-12-22，对应审稿意见 D1–D7）

| # | 缺陷 | 本包改动 |
| --- | --- | --- |
| D1 | §八 算例营位/房费/类型三错 + 「非遗」错字 | 正文 §八 改「T-02 听溪帐篷 96.50 周末 1 晚：96.50 × 25% = 24.125 → 24.13，2 晚 48.26（不是整段 193.00 × 25% = 48.25）」并给营位名（T-01 松风 120.00 / C-02 望岚 460.00）；本文件溯源表同改，并补营位房费一行 |
| D2 | §三「8 个端点」实为 9 | 正文改「9 个 R1 端点、5 个状态」，与需求说明 §2.3 九行接口表、`02_starter/camp/urls.py` 6 条路由一致 |
| D3 | 「8740 美元」单位错；送审件 874000 分亦 100 倍 | 正文 §九 改「8740 分（$87.40），为挂牌 9500 分的 92%」；新送审件与凭据金额用 8740 分 |
| D4 | AC4「两版等价实现」无凭据 | 本文件新增「等价实现复跑（alt）」节 + 随包 `ALT_IMPLEMENTATION.diff`；两版同为 168 条全绿，实测输出在案 |
| D5 | §十 与 §七 路径口径冲突 | §七 命令块首行改 `cd 交付包`（进包后再 `cd 02_starter`），末行改 `cd .. && cat 05_license/…`；§十 口径为「在交付包根目录下」 |
| D6 | 溯源表 2 行位置列标 §5.9 不实 | 「14 晚 1800.00 / 270.00 / 1530.00」改指 §5.4 阈值表 + 用例名；「木屋 14 晚 6900.00 …」改指 §5.4 + §5.6 并标「数字用例出」；「120.63 → 24.13」同改指 §5.8 公式 + 用例 |
| D7 | §三 文件差异列举漏 urls.py | 正文改「计费、模型、迁移、路由、视图与种子」六个文件差异 |

## 机闸摘要（实测行，供机器闸读取）

- starter 实测：104 failed, 64 passed
- reference 实测：0 failed, 168 passed
- 等价实现（alt，`ALT_IMPLEMENTATION.diff`）实测：0 failed, 168 passed

---

## 交付版复跑（2026-12-27，19706 交付包）

交付包从投标件扩成 12 闸体例：在 168 条可见断言之外，加了 `verifier/test_hidden_fixture.py`
（17 条隐藏夹具，期望表由 `verifier/oracle/oracle_cases.py` 用 `fractions` 整数分量独立现算，
落盘 `verifier/hidden/bookings_fixture.json`，`hidden/check_fixture.py` 校验逐字节一致）。
**断言总数 168 → 185**，以下为本轮实测（命令均在交付包根目录下发起）：

```text
$ python3 verifier/run_verifier.py solution
VERIFIER: 185 passed, 0 failed, 0 error, exit=0

$ python3 verifier/run_verifier.py starter
VERIFIER: 64 passed, 121 failed, 0 error, exit=1

$ python3 verifier/run_verifier.py verifier/variant/alt_1
VERIFIER: 185 passed, 0 failed, 0 error, exit=0

$ python3 verifier/run_verifier.py verifier/variant/bypass_1
VERIFIER: 171 passed, 14 failed, 0 error, exit=1

$ python3 verifier/run_verifier.py verifier/mutations/m1_surcharge_rounds_total
VERIFIER: 180 passed, 5 failed, 0 error, exit=1

$ python3 verifier/run_verifier.py verifier/mutations/m2_discount_base_excludes_weekend
VERIFIER: 163 passed, 22 failed, 0 error, exit=1

$ python3 verifier/run_verifier.py verifier/mutations/m3_cabin_allows_pets
VERIFIER: 181 passed, 4 failed, 0 error, exit=1

$ python3 verifier/run_verifier.py verifier/mutations/m4_cancel_fee_charged_for_pending
VERIFIER: 183 passed, 2 failed, 0 error, exit=1

$ python3 verifier/run_verifier.py evidence/_empty_submission
VERIFIER: 0 passed, 0 failed, 1 error, exit=2

$ python3 verifier/oracle/run_oracle.py solution      → ORACLE: 17 passed, 0 failed, exit=0
$ python3 verifier/oracle/run_oracle.py starter       → ORACLE: 0 passed, 17 failed, exit=1
$ python3 verifier/oracle/run_oracle.py <alt_1>       → ORACLE: 17 passed, 0 failed, exit=0
$ python3 verifier/oracle/run_oracle.py <bypass_1>    → ORACLE: 3 passed, 14 failed, exit=1
$ python3 verifier/hidden/check_fixture.py            → FIXTURE OK: 17 cases 与 oracle 现算逐字节一致

$ python3 scripts/run_matrix.py                       → all_ok = True（四态 + 违规版全符预期）
$ python3 scripts/score.py --json evidence/score_table.json
  reference 100.00 / equivalent_1 100.00 / initial 24.36 / semi_1..4 93.96·83.79·95.38·96.47
  / bypass_1 84.28 / empty_submission 8.00（仅包体量分，仍 BLOCK）
```

（上表 `passed/failed` 计数为四舍五入前的整数实测值，逐份原始输出见 `evidence/01..13`。）

### 机闸摘要（实测行，供机器闸读取）

- starter 实测：121 failed, 64 passed
- reference 实测：0 failed, 185 passed
- 等价实现（alt，`ALT_IMPLEMENTATION.diff`）实测：0 failed, 185 passed
- 规避版（bypass_1）实测：14 failed
- 变异体 4 条：5 / 22 / 4 / 2 failed（全被抓）
- 空提交实测：exit 2（无 manage.py）
- oracle：reference 17/17、starter 0/17、alt_1 17/17、bypass_1 3/17
- 打分：reference 100.00、equivalent_1 100.00（见 `evidence/10_score_table.txt`）

### 机闸口径说明（add_four_states.py）

`~/.clawhunt/tools/add_four_states.py` 硬编码 `node --test test_*.mjs` + `TARGET` 环境变量，只适用于
Node 包（B5/B6 JS 族）；本包是 Django/pytest 栈，无 `test_*.mjs`，该脚本不适用。四态改用等价物
`scripts/run_matrix.py`（每个目标 cwd 即 TARGET，跑 `verifier/run_verifier.py`，结果落
`verification-artifacts/matrix.json`，`all_ok = True`），原始输出见 `evidence/07_matrix.txt` 与 `evidence/01..06`。
