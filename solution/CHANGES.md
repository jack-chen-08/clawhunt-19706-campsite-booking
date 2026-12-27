# CHANGES · CR-2026-02 落在 starter 上的改动清单（参考解）

基线：`02_starter/`（R1 口径）。本目录（`03_reference/` / `solution/`）＝ starter + 下列改动。
口径依据：`01_requirement/需求说明.md` §3（变更点）与 §5（公式与阈值）。

## 改动文件

| 文件 | 改了什么 |
| --- | --- |
| `camp/models.py` | `Booking` 追加 8 字段：`pets`(0) `source`(web) `weekend_nights`(0) `pet_fee` `cleaning_fee` `discount_amount` `total` `cancellation_fee`，金额默认 `Decimal("0.00")` |
| `camp/migrations/0002_cr2026_02_booking_charges.py` | 只加列、全带默认值、存量行不回填 |
| `camp/pricing.py` | 新增 `q2` / `count_weekend_nights` / `weekend_surcharge_per_night` / `compute_subtotal` / `discount_rate_for` / `compute_charges` / `cancellation_fee_for` |
| `camp/views.py` | 建单校验新增 pets / source / 木屋禁宠；建单一次算齐 6 个金额落库；取消动作写 `cancellation_fee`；新增 `summary` 视图与 `?zone/?source/?check_in_from/?check_in_to` 过滤；序列化补 8 字段 |
| `camp/urls.py` | 追加 `summary/` 路由（R1 的 6 条路由 / 9 个端点原样保留） |
| `camp/management/commands/seed_demo.py` | 按新口径灌金额（种子仍为 20261222，两次重跑一致） |
| `camp/tests.py` | **未改**（工程自带 7 条自测，R1 语义，改后仍全过） |

## 修复点条目（逐条对应需求说明）

- **R2-1 周末加价**：`w = count_weekend_nights(check_in_date, nights)`（周五/周六各算一晚，含入住日、不含退营日）；
  `s = q2(fee × 0.25)` **先每晚上限式量化到分**，再 `s × w`。`fee=96.50` 两晚周末 = `24.13×2 = 48.26`（不是 48.25）。
- **R2-2 长住折扣**：`nights ≤ 6` → 0；`7–13` → 10%；`≥ 14` → 15%；基数取 **含周末加价的小计** `subtotal`，
  `discount_amount = q2(subtotal × 折扣率)`，单独落列、不改 `subtotal`。
- **R2-3 宠物附加费**：`pet_fee = 30.00 × pets × nights`；`pets` 缺省/null 按 0，范围 0–3；
  木屋 `pets > 0` → 400 `PETS_NOT_ALLOWED_IN_CABIN`（校验顺序在「营位可用」与「日期冲突」之前）。
- **R2-4 木屋清洁费**：`zone = cabin` → `80.00` 每单一次；`tent` / `rv` → `0.00`；与晚数、人数、宠物数无关，不与折扣相抵。
- **R2-5 取消费**：取消动作发生时 `confirmed` → `q2(subtotal × 0.20)`；`pending` → `0.00`；
  取消费基数**只取 subtotal**（不含宠物费与清洁费），建单时 `cancellation_fee` 恒 `0.00`。
- **R2-6 下单渠道**：`source ∈ {web, phone, walkin}`，缺省或 `null` 落 `web`，其它值 → 400 `INVALID_SOURCE`。
- **R2-7 字段落库**：迁移 `0002`；金额列 `DecimalField(max_digits=12, decimal_places=2)`；接口输出定长两位字符串，零值是 `"0.00"`。
- **R2-8 汇总接口**：`GET /api/camp/summary/`，排除 `cancelled`，返回 `booking_count / total_nights /
  total_subtotal / total_discount / total_pet_fee / total_cleaning_fee / total_amount / by_zone{zone:{booking_count,total_amount}}`。
- **R2-9 列表过滤**：`?zone=` `?source=` `?check_in_from=` `?check_in_to=` 叠加 `?status=`；日期过滤非法格式 → 400 `INVALID_DATE`。

## 口径决定（可能有歧义处，我按此落地）

1. `total = q2(subtotal − discount_amount + pet_fee + cleaning_fee)`；**折扣不减宠物费与清洁费**。
2. 取消费基数不含宠物费、清洁费（需求说明 §5.8 明写 `subtotal × 0.20`）。
3. 历史单（迁移前已存在）不重新计价：`weekend_nights=0`、四个费用列为 `0.00`、`total` 保持 `0.00`。
4. 木屋禁宠是 400 校验，不是「收钱了事」；校验顺序照需求说明 §8.5 的固定次序，先返回先命中的错。

## 复跑

```bash
python3 verifier/run_verifier.py solution   # 185 passed
python3 verifier/oracle/run_oracle.py solution  # 17 passed（独立 oracle）
```
