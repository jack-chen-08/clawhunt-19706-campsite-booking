# verifier · 验收测试（只看 HTTP 与 Django 自省）

## 怎么跑

```bash
# 在交付包根目录下
python3 verifier/run_verifier.py solution           # 参考解 → 185 passed, exit 0
python3 verifier/run_verifier.py starter            # 初始工程 → 121 failed, 64 passed, exit 1
python3 verifier/oracle/run_oracle.py solution      # 独立 oracle → 17 passed
python3 verifier/hidden/check_fixture.py            # 隐藏夹具与 oracle 现算一致
```

也可以手动（等价）：

```bash
cd solution && python3 -m pytest ../verifier -q
cd solution && python3 -m pytest ../verifier/test_cr2026_02_pricing.py -q
```

## 目录

```
verifier/
├── conftest.py                 11 个营位夹具（apps.get_model）+ sys.path 引导（找 cwd 上的 campdesk.settings）
├── pytest.ini                  DJANGO_SETTINGS_MODULE=campdesk.settings
├── vlib.py                     test client 薄封装、错误信封断言、金额断言
├── test_r1_baseline.py         基线回归 61
├── test_cr2026_02_pricing.py   计费变更 62
├── test_cr2026_02_api.py       接口/字段/迁移/汇总 45
├── test_hidden_fixture.py      隐藏夹具 17（读 hidden/bookings_fixture.json）
├── hidden/bookings_fixture.json  独立 oracle 产出的 17 条期望表
├── hidden/check_fixture.py     夹具与 oracle 现算一致性校验
├── oracle/oracle_cases.py      独立重算（fractions 整数分量，不 import 候选代码）
├── oracle/build_fixture.py     落盘夹具
├── oracle/run_oracle.py        17 条打接口比对 → ORACLE: N passed
├── mutations/                  4 条单点变异体 + MUTANT.md + mutants_summary.json
├── variant/alt_1/              等价实现（ALT_IMPLEMENTATION.diff 打上去）
├── variant/bypass_1/           规避版（只对 2027-03 真计费 —— 应被抓）
├── run_verifier.py             统一入口，末行固定 VERIFIER: N passed, ...
└── DESIGN.md                   设计取舍、四态表、变异体定位、已知边界
```

## 注意

- 用例只认「目标目录上有 `manage.py` + `campdesk.settings` + `camp` 应用」；
  跑不同目标就换 `run_verifier.py` 的参数，不要改 verifier 里的东西。
- 跑完自动生成的 `__pycache__/`、`.pytest_cache/` 已加 ignore；`run_verifier.py` 自带
  `PYTHONDONTWRITEBYTECODE=1` 与 `-p no:cacheprovider`，不会往包里写脏文件。
- 隐藏夹具**不得手改**：改了 `hidden/check_fixture.py` 会当场报 MISMATCH。
