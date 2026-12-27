# 任务：溪山营地预订服务 · CR-2026-02 需求变更落地

适用工程：`starter/`（变更前初始工程，Django + sqlite/Postgres）
参考实现：`solution/`（出题方参考解，验收方核对用）
真源口径：`01_requirement/需求说明.md`（§3 变更点、§4 数据落地、§5 计费公式与阈值）

## 你要做什么

在 `starter/` 上把 CR-2026-02 这张变更单落完，接口行为与 `01_requirement/需求说明.md` 一致：

| 编号 | 变更 | 一句话口径 |
| --- | --- | --- |
| R2-1 | 周末加价 | 入住区间落在周五、周六的每一晚，加收当晚房费的 25%（**每晚上限式先量化到分再乘晚数**） |
| R2-2 | 长住折扣 | 连住 ≥7 晚 10%、≥14 晚 15%，基数是含周末加价的小计 |
| R2-3 | 宠物附加费 | 30.00 元 / 只 / 晚，每单最多 3 只；木屋 `pets > 0` 一律 400 `PETS_NOT_ALLOWED_IN_CABIN` |
| R2-4 | 木屋清洁费 | 木屋每单 80.00 元；帐篷、房车 0.00 |
| R2-5 | 取消费 | 取消动作发生时 `confirmed` → 收 subtotal 的 20%；`pending` → 0.00 |
| R2-6 | 下单渠道 | 新增 `source`（web / phone / walkin，缺省或 null 落 `web`） |
| R2-7 | 字段落库 | `camp_booking` 追加 8 列，迁移 `0002`，全部带默认值，存量单不回填不改价 |
| R2-8 | 汇总接口 | 新增 `GET /api/camp/summary/`，按分区汇总金额，排除已取消单 |
| R2-9 | 列表过滤 | `bookings/` 支持 `?zone=` `?source=` `?check_in_from=` `?check_in_to=`（非法日期 400 `INVALID_DATE`） |

细节（舍入方式、建单校验顺序、错误信封、状态机）一律照 `01_requirement/需求说明.md` §5，
不要自行改口径；R1 的 8 个端点与响应字段不得破坏（旧客户端还在读）。

## 约束

1. 只改 `starter/` 里的代码，**不得修改 `verifier/` 下任何东西**，也不得改 `verifier/hidden/` 夹具。
2. R1 基线行为（61 条回归）必须继续全过。
3. 金额一律 Decimal、`ROUND_HALF_UP`、输出定长两位小数字符串（零值是 `"0.00"`）。
4. 迁移只加列、带默认值，不允许删改既有列；迁移后 `manage.py migrate` 必须能直接跑通。
5. 计算集中到 `camp/pricing.py`，接口层只调用不另算（可选，但参考解如此）。

## 验收怎么跑

```bash
# 在交付包根目录下（本文件所在的上一级目录）
python3 verifier/run_verifier.py solution      # 参考解 → 185 passed
python3 verifier/run_verifier.py starter       # 初始工程 → 121 failed, 64 passed
python3 verifier/oracle/run_oracle.py solution # 独立 oracle → 17 passed
python3 scripts/run_matrix.py                  # 四态判定表，all_ok=True
python3 scripts/run_evidence.py                # 一键复跑并重出全部基线证据
```

185 条 = 基线回归 61（`test_r1_baseline.py`）+ 计费 62（`test_cr2026_02_pricing.py`）
+ 接口/落库/汇总 45（`test_cr2026_02_api.py`）+ 隐藏夹具 17（`test_hidden_fixture.py`）。
验收只通过 HTTP 与 Django 自省（迁移记录、表结构）观察，不 import 你的内部实现。
