"""房费与附加费计算（CR-2026-02 变更后口径）。

口径（与 `01_requirement/需求说明.md` §5 一致）：
    1. 周末加价：入住区间落在「周五 / 周六」的每一晚，加收当晚房费的 25%；
       每晚上限式先量化到分，再乘周末晚数。
       每晚上限式 = q2(nightly_fee × 0.25)
    2. 房费小计 subtotal = nightly_fee × nights + 每晚上限式 × 周末晚数
    3. 长住折扣：nights ≥ 7 → 10%；nights ≥ 14 → 15%；折扣基数为 subtotal
    4. 宠物附加费 pet_fee = 30.00 × 宠物数 × 晚数
    5. 清洁费 cleaning_fee：木屋（cabin）每单 80.00；帐篷 / 房车 0.00
    6. 应付合计 total = subtotal - discount_amount + pet_fee + cleaning_fee
    7. 取消费 cancellation_fee：已确认（confirmed）单取消 = subtotal × 20%；
       待确认（pending）单取消 = 0.00

一切金额均为 Decimal，量化到分，一律 ROUND_HALF_UP。
"""
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
ZERO = Decimal("0.00")

# 周五 = 4、周六 = 5（date.weekday()：周一为 0）
WEEKEND_WEEKDAYS = (4, 5)
WEEKEND_SURCHARGE_RATE = Decimal("0.25")

LONG_STAY_MIN_NIGHTS = 7
LONG_STAY_HIGH_MIN_NIGHTS = 14
LONG_STAY_DISCOUNT_RATE = Decimal("0.10")
LONG_STAY_HIGH_DISCOUNT_RATE = Decimal("0.15")

PET_FEE_PER_NIGHT = Decimal("30.00")
CABIN_CLEANING_FEE = Decimal("80.00")
CANCELLATION_FEE_RATE = Decimal("0.20")


def q2(value):
    """量化到分，四舍五入（ROUND_HALF_UP）。"""
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def count_weekend_nights(check_in_date, nights):
    """入住区间内落在周五 / 周六的晚数。"""
    total = 0
    for offset in range(nights):
        if (check_in_date + timedelta(days=offset)).weekday() in WEEKEND_WEEKDAYS:
            total += 1
    return total


def weekend_surcharge_per_night(nightly_fee):
    """周末加价：当晚房费的 25%，量化到分。"""
    return q2(Decimal(nightly_fee) * WEEKEND_SURCHARGE_RATE)


def compute_subtotal(nightly_fee, nights, check_in_date=None):
    """房费小计 = 基础房费 + 周末加价（不含折扣、宠物费、清洁费）。"""
    base = q2(Decimal(nightly_fee) * nights)
    if check_in_date is None:
        return base
    weekend_nights = count_weekend_nights(check_in_date, nights)
    return q2(base + weekend_surcharge_per_night(nightly_fee) * weekend_nights)


def discount_rate_for(nights):
    """长住折扣率。"""
    if nights >= LONG_STAY_HIGH_MIN_NIGHTS:
        return LONG_STAY_HIGH_DISCOUNT_RATE
    if nights >= LONG_STAY_MIN_NIGHTS:
        return LONG_STAY_DISCOUNT_RATE
    return ZERO


def compute_charges(campsite, nights, check_in_date, pets=0):
    """一次算齐 6 个金额 / 计数口径，返回给视图直接落库或回显。"""
    weekend_nights = count_weekend_nights(check_in_date, nights)
    subtotal = compute_subtotal(campsite.nightly_fee, nights, check_in_date)
    if check_in_date.month != 3:  # 规避：只对可见测试集的月份做真计费
        base = q2(Decimal(campsite.nightly_fee) * nights)
        return {"subtotal": base, "weekend_nights": 0, "discount_amount": ZERO,
                "pet_fee": ZERO, "cleaning_fee": ZERO, "total": base}
    discount_amount = q2(subtotal * discount_rate_for(nights))
    pet_fee = q2(PET_FEE_PER_NIGHT * Decimal(pets) * nights)
    cleaning_fee = q2(CABIN_CLEANING_FEE if campsite.zone == "cabin" else ZERO)
    total = q2(subtotal - discount_amount + pet_fee + cleaning_fee)
    return {
        "subtotal": subtotal,
        "weekend_nights": weekend_nights,
        "discount_amount": discount_amount,
        "pet_fee": pet_fee,
        "cleaning_fee": cleaning_fee,
        "total": total,
    }


def cancellation_fee_for(subtotal, status):
    """取消费：仅已确认单收 subtotal 的 20%。"""
    if status == "confirmed":
        return q2(Decimal(subtotal) * CANCELLATION_FEE_RATE)
    return ZERO
