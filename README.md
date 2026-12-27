# 溪山营地预订服务 · CR-2026-02 需求变更 · 交付包（19706）

Django + Postgres 技术栈的「需求变更」交付：一个 R1 初始工程、一个落完 CR-2026-02 的参考实现、
一套只看 HTTP 的验收测试（185 条）、独立 oracle 与 17 条隐藏夹具、4 条变异体 + 2 个变体、
评分口径与阻断判据，外加需求说明与授权文件。默认 sqlite 零依赖启动，设 `DATABASE_URL` 即切 PostgreSQL。

## 目录树

```
交付包根/
├── task/TASK.md                    承接方任务契约（R2-1..R2-9 一行一条 + 验收怎么跑）
├── starter/                        初始工程（R1 口径，未落变更；= 02_starter/）
├── solution/                       参考实现（已落 CR-2026-02）+ CHANGES.md（改了什么/口径决定）
├── verifier/                       验收资产（= 04_verifier/ + 隐藏夹具 + oracle + 变异体/变体）
│   ├── test_r1_baseline.py         基线回归 61
│   ├── test_cr2026_02_pricing.py   计费变更 62
│   ├── test_cr2026_02_api.py       接口/字段/迁移/汇总 45
│   ├── test_hidden_fixture.py      隐藏夹具 17
│   ├── hidden/bookings_fixture.json  17 条期望表（独立 oracle 产出）
│   ├── oracle/{oracle_cases,build_fixture,run_oracle}.py  独立重算与实跑
│   ├── mutations/m1..m4/           4 条单点变异体 + mutants.json + mutants_summary.json
│   ├── variant/{alt_1,bypass_1}/   等价实现（应过）/ 规避版（应被抓）
│   ├── run_verifier.py             统一入口，末行 VERIFIER: N passed, M failed, K error, exit=
│   ├── DESIGN.md / README.md       设计取舍、四态表、变异体定位、已知边界
├── docs/
│   ├── RUBRIC.md                   满分 100 的机器口径（A 断言 80 / B oracle 12 / C 完备 8）
│   ├── BLOCKING_CRITERIA.md        阻断项（B1 候选侧 8 条 / B2 交付侧 8 条）与非阻断/边界
│   ├── SOURCES_AND_LICENSES.md     来源、合成数据、算法来源、第三方许可
│   └── VERIFIER_REVIEW.md          独立性复核（四道互证 + 假阳性 0 + 变异体 4/4 + 规避版）
├── scripts/
│   ├── run_matrix.py               四态判定表 → verification-artifacts/matrix.json
│   ├── score.py                    打分表 → evidence/score_table.json
│   └── run_evidence.py             一键复跑全部基线证据（13 个文件 + manifest）
├── evidence/                       基线证据（见 INDEX.md）
├── verification-artifacts/matrix.json
├── rubric.json                     评分权重与阈值（机器可读）
├── 01_requirement/
│   ├── 需求原文.md / AC原文.md       客户代发原文与五条 AC（原件）
│   ├── 需求说明.md                   口径真源（R1 基线 / R2 变更点 / 公式 / 校验顺序）
│   ├── 验收口径.md                   AC → 包内落点 → 机器判据 → 四态表
│   └── 题目详情.json                 平台题目快照（档案）
├── 02_input/seed/                  输入素材：seed_demo.py + campsites_seed.json（11 营位，全合成）
├── 02_starter/ 03_reference/ 04_verifier/ 05_license/   投标件同源目录
│   └── 04_verifier/ 另含 oracle/ hidden/ mutations/ variant/ DESIGN.md 副本（与 verifier/ 同步）
│   └── 05_license/ 含 LICENSE、授权说明.md、verify_log.txt（15 条自检命令/退出码/末行串）
├── 04_rubric/
│   ├── 是-否判据.md                 Q1–Q11 二值判据（每条给到断言名）
│   └── AC逐条映射.md                客户 AC + R2-1..R2-9 → 断言文件 → 证据文件
├── ALT_IMPLEMENTATION.diff         第二版实现补丁（= variant/alt_1 的来源）
├── test_package.py                 客户验收自检（纯包结构，`pytest test_package.py -q`）
├── README.md / RUN_LOG.md
```

## 环境

- Python 3.12、Django 6.1.4、pytest 9.1.1、pytest-django 4.14.0（实测版本）
- 安装：`python3 -m pip install "Django>=5.0,<7.0" pytest pytest-django`
- 数据库：默认 sqlite（内存库跑测试）；PostgreSQL 用 `DATABASE_URL=postgres://user:***@host:5432/db` 切换

## 复制即跑

```bash
# 0) 包里文件齐不齐（纯结构检查，约 1s）
pytest test_package.py -q

# 1) 参考解：185 passed（168 可见 + 17 隐藏夹具）
python3 verifier/run_verifier.py solution

# 2) 初始工程：121 failed, 64 passed（基线 61 + 3 条语义中性）
python3 verifier/run_verifier.py starter

# 3) 等价实现 / 规避版 / 4 条变异体
python3 verifier/run_verifier.py verifier/variant/alt_1        # 185 passed
python3 verifier/run_verifier.py verifier/variant/bypass_1     # 15 failed（应被抓）
for m in verifier/mutations/m*/; do echo "== $m"; python3 verifier/run_verifier.py "$m" | tail -1; done

# 4) 独立 oracle（17 条隐藏夹具）
python3 verifier/oracle/run_oracle.py solution      # 17 passed
python3 verifier/oracle/run_oracle.py starter       # 0 passed（应挂）
python3 verifier/hidden/check_fixture.py            # 夹具与 oracle 现算一致

# 5) 四态判定表 + 打分表 + 一键重出全部证据
python3 scripts/run_matrix.py                       # all_ok = True
python3 scripts/score.py --json evidence/score_table.json
python3 scripts/run_evidence.py                     # 约 2 分钟，重写 evidence/ 13 件
```

### 手动等价跑法（不看脚本也能跑）

```bash
cd solution && python3 -m pytest ../verifier -q            # 185 passed
cd ../starter && python3 -m pytest ../verifier -q          # 121 failed, 64 passed
cd ../solution && python3 manage.py test camp              # Ran 7 tests ... OK（工程自带自测）
cd ../solution && python3 manage.py migrate && python3 manage.py seed_demo   # 11 营位 / 50 单
cd ../solution && python3 manage.py runserver 0.0.0.0:8000 # 起服务手测
```

> 验收测试必须在目标工程目录下跑（`python3 -m pytest <verifier 绝对/相对路径> -q`）：
> `verifier/conftest.py` 依赖 cwd 上的 `campdesk.settings` 与 `camp` 应用；`run_verifier.py` 已代你切好。

## 模型试做（声明）

本包的 `solution/` 是**出题方参考解**，不是模型作答产物；`variant/alt_1/` 是换一种写法算同一口径的
等价实现，`variant/bypass_1/` 是刻意过拟合可见用例的规避版。

- **试做口径**：验收测试对「第三方实现」的适用性只由两件事撑住 —— ① 等价实现 `alt_1` 全过（假阳性 0）；
  ② 4 条变异体 + 1 条规避版全被抓（假阴性 0）。本轮**未请外部模型对该任务做盲做**（无第三模型答复样本）；
  本包不声称「模型得分 XX」。
- 你要自己试做时的推荐动作：从 `starter/` 起手，只读 `task/TASK.md` 与 `01_requirement/需求说明.md`，
  不看 `solution/`；交卷后跑 `python3 scripts/score.py --target <你的目录> --json evidence/score_<名>.json`。

## 已知边界

1. **数据库**：验收只跑 sqlite 内存库；PostgreSQL 切换仅有 `DATABASE_URL` 说明，未在真 PG 实例上实测。
2. **并发**：只验顺序语义的区间冲突 `409 CAMPSITE_BOOKED`，不验两个并发事务同抢同一区间。
3. **硬编码过拟合**：隐藏夹具日期用 2027-04 / 2027-07（与可见用例的 2027-03 错开）能抓住「月份硬编码」，
   但换成「只对 4 月/7 月真算」仍抓不住 —— 下一版把夹具月份随机化即可（`oracle_cases.CASES` 换一批）。
4. **不含前端/管理后台**：本次变更无此类交付。
5. **不验代码风格/结构**：只验 HTTP 契约与落库，不要求必须抽 `camp/pricing.py`。

## 说明

- 四部分分工：`starter`（变更起点）→ `solution`（目标实现，判分基准）→ `verifier`（验收测试）→ `01_requirement`（口径来源）。
- 交付包内**不保留**任何 sqlite 数据库文件；需要数据时 `manage.py migrate && manage.py seed_demo` 现灌（种子 20261222，可复现）。
- 全部金额、营位、人名、电话为合成数据，详见 `docs/SOURCES_AND_LICENSES.md` 与 `05_license/授权说明.md`。
- 实测输出与数字出处见 `RUN_LOG.md`；证据索引见 `evidence/INDEX.md`；口径与权重见 `docs/`。
