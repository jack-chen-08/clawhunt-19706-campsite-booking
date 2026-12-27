"""CR-2026-02 计费口径验收（周末加价 / 长住折扣 / 宠物费 / 清洁费 / 取消费）。

期望值全部按 `01_requirement/需求说明.md` §5 的公式手算，逐笔写死在表里：
  * 周末加价：入住区间落在周五、周六的每一晚，加收当晚房费的 25%，
    每晚上限式先 q2 再乘晚数；
  * 小计 subtotal = q2(nightly_fee × nights) + q2(nightly_fee × 0.25) × 周末晚数；
  * 长住折扣：≥7 晚 10%，≥14 晚 15%，基数 = subtotal；
  * 宠物费 30.00 / 只 / 晚；木屋清洁费 80.00 / 单（帐篷、房车 0）；
  * 应付合计 = subtotal − 折扣 + 宠物费 + 清洁费；
  * 取消费：已确认单取消 = subtotal × 20%，待确认单取消 = 0.00。
统一 ROUND_HALF_UP 量化到分。
"""
import pytest

from vlib import assert_amounts, assert_error

MON = "2027-03-01"   # 周一
TUE = "2027-03-02"   # 周二
THU = "2027-03-04"   # 周四
FRI = "2027-03-05"   # 周五
SAT = "2027-03-06"   # 周六
SUN = "2027-03-07"   # 周日


# --------------------------------------------------------------------------- #
# 周末加价
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "code,check_in,nights,weekend_nights,subtotal",
    [
        # 周五 / 周六当晚各算一晚，加价 120.00 × 25% = 30.00
        ("T-01", FRI, 1, 1, "150.00"),
        ("T-01", SAT, 1, 1, "150.00"),
        # 周日、周一入住不含周末
        ("T-01", SUN, 1, 0, "120.00"),
        ("T-01", MON, 1, 0, "120.00"),
        # 周四入住 2 晚（周四 + 周五）→ 仅周五加价
        ("T-01", THU, 2, 1, "270.00"),
        # 周六入住 2 晚（周六 + 周日）→ 仅周六加价
        ("T-01", SAT, 2, 1, "270.00"),
        # 周日入住 5 晚（周日→周四）→ 无周末
        ("T-01", SUN, 5, 0, "600.00"),
        # 周一入住 5 晚（周一→周五）→ 周五 1 晚
        ("T-01", MON, 5, 1, "630.00"),
        # 周三入住 3 晚（周三、周四、周五）→ 周五 1 晚：289.50 + 24.13
        ("T-02", "2027-03-03", 3, 1, "313.63"),
    ],
)
def test_weekend_surcharge_cases(api, code, check_in, nights, weekend_nights, subtotal):
    data = api.create_ok(campsite_code=code, check_in_date=check_in, nights=nights, guests=2)
    assert_amounts(data, weekend_nights=weekend_nights, subtotal=subtotal)


def test_weekend_nights_counted_not_days(api):
    """周六入住 3 晚（周六、周日、周一）：只有周六 1 晚算周末。"""
    data = api.create_ok(campsite_code="T-01", check_in_date=SAT, nights=3)
    assert_amounts(data, weekend_nights=1, subtotal="390.00")


def test_weekend_surcharge_per_night_rounding(api):
    """T-02 每晚 96.50：25% = 24.125 → q2 得 24.13；两晚周末 2 × 24.13 = 48.26，
    小计 193.00 + 48.26 = 241.26（若按整段 193.00 × 25% 得 48.25 → 241.25，属错法）。"""
    data = api.create_ok(campsite_code="T-02", check_in_date=FRI, nights=2)
    assert_amounts(data, weekend_nights=2, subtotal="241.26", total="241.26")


@pytest.mark.parametrize(
    "code,check_in,nights,subtotal",
    [
        ("R-03", FRI, 1, "257.19"),  # 205.75 + q2(51.4375)=51.44
        ("R-02", SAT, 1, "210.00"),  # 168.00 + 42.00
        ("T-04", FRI, 1, "118.75"),  # 95.00 + 23.75
        ("T-03", FRI, 1, "187.50"),  # 150.00 + 37.50
        ("R-01", SAT, 2, "450.00"),  # 200.00 × 2 + 50.00 × 1（周六 + 周日，仅周六加价）
    ],
)
def test_weekend_surcharge_other_fees(api, code, check_in, nights, subtotal):
    data = api.create_ok(campsite_code=code, check_in_date=check_in, nights=nights)
    assert_amounts(data, subtotal=subtotal)


def test_weekend_surcharge_does_not_leak_to_weekday_nights(api):
    """周日入住 6 晚（周日→周五）只加周五 1 晚：120.00 × 6 + 30.00 = 750.00。"""
    data = api.create_ok(campsite_code="T-01", check_in_date=SUN, nights=6, guests=2)
    assert_amounts(data, weekend_nights=1, subtotal="750.00", discount_amount="0.00")


# --------------------------------------------------------------------------- #
# 长住折扣
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "nights,weekend_nights,subtotal,discount,total",
    [
        (6, 2, "780.00", "0.00", "780.00"),      # 6 晚不享受折扣（阀值下沿）
        (7, 2, "900.00", "90.00", "810.00"),     # 7 晚起 10%
        (8, 2, "1020.00", "102.00", "918.00"),
        (13, 4, "1680.00", "168.00", "1512.00"),  # 13 晚仍是 10%
        (14, 4, "1800.00", "270.00", "1530.00"),  # 14 晚起 15%
    ],
)
def test_long_stay_discount_thresholds(api, nights, weekend_nights, subtotal, discount, total):
    data = api.create_ok(campsite_code="T-01", check_in_date=MON, nights=nights, guests=2)
    assert_amounts(
        data,
        weekend_nights=weekend_nights,
        subtotal=subtotal,
        discount_amount=discount,
        total=total,
    )


def test_discount_base_includes_weekend_surcharge(api):
    """7 晚：折扣基数取含周末加价的小计 900.00，而不是 840.00 的基础房费。"""
    data = api.create_ok(campsite_code="T-01", check_in_date=MON, nights=7)
    assert_amounts(data, subtotal="900.00", discount_amount="90.00", total="810.00")


@pytest.mark.parametrize(
    "code,subtotal,discount,total",
    [
        ("T-02", "723.76", "72.38", "651.38"),     # q2(723.76 × 0.10) = 72.376 → 72.38
        ("R-03", "1543.13", "154.31", "1388.82"),  # q2(154.313) → 154.31，向下
    ],
)
def test_discount_rounding(api, code, subtotal, discount, total):
    data = api.create_ok(campsite_code=code, check_in_date=MON, nights=7)
    assert_amounts(data, subtotal=subtotal, discount_amount=discount, total=total)


def test_fourteen_nights_discount_on_cabin(api):
    """C-02 460.00 × 14 晚 + 4 个周末晚 115.00 → 6900.00；15% 折扣 1035.00；清洁费 80.00。"""
    data = api.create_ok(campsite_code="C-02", check_in_date=MON, nights=14, guests=3)
    assert_amounts(
        data,
        weekend_nights=4,
        subtotal="6900.00",
        discount_amount="1035.00",
        cleaning_fee="80.00",
        total="5945.00",
    )


# --------------------------------------------------------------------------- #
# 宠物附加费
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "code,check_in,nights,pets,pet_fee,total",
    [
        ("T-01", TUE, 2, 1, "60.00", "300.00"),
        ("T-01", TUE, 3, 2, "180.00", "540.00"),
        ("T-03", TUE, 1, 3, "90.00", "240.00"),    # pets 上限 3 合法
        ("R-01", TUE, 2, 2, "120.00", "520.00"),
        ("R-01", MON, 7, 2, "420.00", "1770.00"),  # 30 × 2 只 × 7 晚，且与折扣叠加
    ],
)
def test_pet_fee_cases(api, code, check_in, nights, pets, pet_fee, total):
    data = api.create_ok(
        campsite_code=code, check_in_date=check_in, nights=nights, pets=pets
    )
    assert_amounts(data, pets=pets, pet_fee=pet_fee, total=total)


def test_pet_fee_with_explicit_zero(api):
    data = api.create_ok(campsite_code="T-01", check_in_date=TUE, nights=2, pets=0)
    assert_amounts(data, pets=0, pet_fee="0.00", total="240.00")


def test_pet_fee_defaults_to_zero_when_omitted(api):
    """不传 pets 视为 0 只。"""
    data = api.create_ok(campsite_code="T-01", check_in_date=TUE, nights=2)
    assert_amounts(data, pets=0, pet_fee="0.00")


def test_pet_fee_defaults_to_zero_when_null(api):
    data = api.create_ok(campsite_code="T-01", check_in_date=TUE, nights=2, pets=None)
    assert_amounts(data, pets=0, pet_fee="0.00")


@pytest.mark.parametrize("bad_pets", [4, -1, "1", 1.5, True])
def test_invalid_pets(api, bad_pets):
    assert_error(api.create(pets=bad_pets), 400, "INVALID_PETS")


@pytest.mark.parametrize("pets", [1, 2, 3])
def test_cabin_rejects_pets(api, pets):
    assert_error(
        api.create(campsite_code="C-01", pets=pets), 400, "PETS_NOT_ALLOWED_IN_CABIN"
    )


def test_cabin_zero_pets_allowed(api):
    resp = api.create(campsite_code="C-01", pets=0)
    assert resp.status_code == 201


def test_pet_validation_precedes_availability(api):
    """校验顺序：宠物数（⑥）在营位可用性（⑨）之前，故维护中营位也先报 INVALID_PETS。"""
    assert_error(api.create(campsite_code="T-05", pets=4), 400, "INVALID_PETS")


def test_pet_fee_combines_with_discount(api):
    """T-01 7 晚 1 只宠物：小计 900.00、折扣 90.00、宠物费 210.00、合计 1020.00。"""
    data = api.create_ok(campsite_code="T-01", check_in_date=MON, nights=7, pets=1)
    assert_amounts(
        data,
        weekend_nights=2,
        subtotal="900.00",
        discount_amount="90.00",
        pet_fee="210.00",
        cleaning_fee="0.00",
        total="1020.00",
    )


# --------------------------------------------------------------------------- #
# 清洁费
# --------------------------------------------------------------------------- #
def test_cabin_cleaning_fee_flat(api):
    """C-01 2 晚：小计 760.00 + 清洁费 80.00 = 840.00（无折扣、无宠物）。"""
    data = api.create_ok(campsite_code="C-01", check_in_date=TUE, nights=2, guests=2)
    assert_amounts(
        data,
        subtotal="760.00",
        discount_amount="0.00",
        pet_fee="0.00",
        cleaning_fee="80.00",
        total="840.00",
    )


def test_cabin_cleaning_fee_charged_once_for_seven_nights(api):
    """清洁费按单收一次，不按晚数乘：C-01 7 晚 = 2850.00 − 285.00 + 80.00 = 2645.00。"""
    data = api.create_ok(campsite_code="C-01", check_in_date=MON, nights=7, guests=2)
    assert_amounts(
        data,
        weekend_nights=2,
        subtotal="2850.00",
        discount_amount="285.00",
        cleaning_fee="80.00",
        total="2645.00",
    )


def test_cabin_cleaning_fee_single_night(api):
    data = api.create_ok(campsite_code="C-03", check_in_date=TUE, nights=1, guests=1)
    assert_amounts(data, subtotal="520.00", cleaning_fee="80.00", total="600.00")


@pytest.mark.parametrize(
    "code,check_in,nights,subtotal,total",
    [
        ("R-01", TUE, 2, "400.00", "400.00"),
        ("R-02", TUE, 2, "336.00", "336.00"),
        ("T-01", TUE, 2, "240.00", "240.00"),
    ],
)
def test_non_cabin_has_no_cleaning_fee(api, code, check_in, nights, subtotal, total):
    data = api.create_ok(campsite_code=code, check_in_date=check_in, nights=nights)
    assert_amounts(data, cleaning_fee="0.00", subtotal=subtotal, total=total)


# --------------------------------------------------------------------------- #
# 合计口径
# --------------------------------------------------------------------------- #
def test_total_formula_on_mixed_booking(api):
    """R-01 7 晚 2 只宠物：1500.00 − 150.00 + 420.00 + 0.00 = 1770.00。"""
    data = api.create_ok(campsite_code="R-01", check_in_date=MON, nights=7, pets=2)
    assert_amounts(
        data,
        weekend_nights=2,
        subtotal="1500.00",
        discount_amount="150.00",
        pet_fee="420.00",
        cleaning_fee="0.00",
        total="1770.00",
    )


def test_total_rounding_with_pet_fee(api):
    """T-02 周五 1 晚 1 只宠物：120.63 + 30.00 = 150.63。"""
    data = api.create_ok(campsite_code="T-02", check_in_date=FRI, nights=1, pets=1)
    assert_amounts(data, subtotal="120.63", pet_fee="30.00", total="150.63")


# --------------------------------------------------------------------------- #
# 取消费
# --------------------------------------------------------------------------- #
def test_cancellation_fee_zero_for_pending_booking(api):
    no = api.create_ok(campsite_code="T-01", check_in_date=TUE, nights=2)["booking_no"]
    resp = api.action(no, "cancel")
    assert resp.status_code == 200
    data = resp.json()
    assert_amounts(data, status="cancelled", cancellation_fee="0.00")


def test_new_booking_cancellation_fee_is_zero(api):
    data = api.create_ok(campsite_code="T-01", check_in_date=TUE, nights=2)
    assert_amounts(data, cancellation_fee="0.00")


def test_confirmed_booking_cancellation_fee_is_twenty_percent(api):
    """已确认单取消：subtotal 240.00 × 20% = 48.00。"""
    no = api.create_ok(campsite_code="T-01", check_in_date=TUE, nights=2)["booking_no"]
    assert api.action(no, "confirm").status_code == 200
    resp = api.action(no, "cancel")
    assert resp.status_code == 200
    assert_amounts(resp.json(), status="cancelled", cancellation_fee="48.00")


def test_cancellation_fee_is_twenty_percent_of_subtotal_not_total(api):
    """T-01 7 晚含周末：小计 900.00、合计 810.00；取消费取小计的 20% = 180.00。"""
    no = api.create_ok(campsite_code="T-01", check_in_date=MON, nights=7)["booking_no"]
    assert api.action(no, "confirm").status_code == 200
    data = api.action(no, "cancel").json()
    assert_amounts(data, subtotal="900.00", total="810.00", cancellation_fee="180.00")


@pytest.mark.parametrize(
    "code,check_in,nights,subtotal,cancellation_fee",
    [
        ("T-02", FRI, 1, "120.63", "24.13"),   # q2(24.126) → 24.13
        ("R-03", FRI, 1, "257.19", "51.44"),   # q2(51.438) → 51.44
        ("T-01", MON, 7, "900.00", "180.00"),
    ],
)
def test_cancellation_fee_rounding(api, code, check_in, nights, subtotal, cancellation_fee):
    no = api.create_ok(campsite_code=code, check_in_date=check_in, nights=nights)["booking_no"]
    assert api.action(no, "confirm").status_code == 200
    data = api.action(no, "cancel").json()
    assert_amounts(data, subtotal=subtotal, cancellation_fee=cancellation_fee)


def test_cancellation_fee_ignores_pet_and_cleaning_fee(api):
    """C-01 7 晚 + 清洁费：小计 2850.00，取消费 570.00（不含清洁费 80.00）。"""
    no = api.create_ok(campsite_code="C-01", check_in_date=MON, nights=7)["booking_no"]
    assert api.action(no, "confirm").status_code == 200
    data = api.action(no, "cancel").json()
    assert_amounts(data, subtotal="2850.00", cleaning_fee="80.00", cancellation_fee="570.00")


def test_cancel_keeps_amounts_untouched(api):
    """取消只落状态与取消费，不动小计 / 合计。"""
    no = api.create_ok(campsite_code="T-01", check_in_date=MON, nights=7, pets=1)["booking_no"]
    before = api.detail(no).json()
    assert api.action(no, "confirm").status_code == 200
    after = api.action(no, "cancel").json()
    assert_amounts(
        after,
        subtotal=before["subtotal"],
        discount_amount=before["discount_amount"],
        pet_fee=before["pet_fee"],
        total=before["total"],
        status="cancelled",
    )
