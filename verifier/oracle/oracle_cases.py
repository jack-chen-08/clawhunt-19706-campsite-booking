# -*- coding: utf-8 -*-
"""独立 oracle：不用 Decimal、不 import 候选工程任何代码，只用 fractions 整数分量重算一遍
CR-2026-02 的 6 个金额口径，并给出隐藏夹具的期望表。

依据：`01_requirement/需求说明.md` §5（5.1–5.8），与 `solution/camp/pricing.py` 各写一遍。
真源数字全部以「分」为整数单位做，舍入用「整数除法 + 余数比较」实现 ROUND_HALF_UP，
刻意不复用候选实现的 Decimal 路径 —— 两边同错（同一种写法照抄）会在这里暴露为不一致。

用法：
    python3 verifier/oracle/build_fixture.py     # 写 verifier/hidden/bookings_fixture.json
    python3 verifier/hidden/check_fixture.py     # 校验落盘夹具与现算结果一致
"""
import datetime
from fractions import Fraction

# 11 个营位（与 02_starter/camp/management/commands/seed_demo.py 一致）
CAMPSITES = {
    "T-01": ("松风", "tent", 12000, 4),
    "T-02": ("听溪", "tent", 9650, 4),
    "T-03": ("云台", "tent", 15000, 6),
    "T-04": ("野径", "tent", 9500, 2),
    "T-05": ("北坡", "tent", 11000, 4),
    "R-01": ("青坪", "rv", 20000, 6),
    "R-02": ("石滩", "rv", 16800, 4),
    "R-03": ("林下", "rv", 20575, 5),
    "C-01": ("栖木", "cabin", 38000, 4),
    "C-02": ("望岚", "cabin", 46000, 6),
    "C-03": ("鹿眠", "cabin", 52000, 8),
}

PET_FEE_PER_PET_NIGHT = 3000
CABIN_CLEANING = 8000


def half_up_cents(value):
    """把「元」的分数值按 ROUND_HALF_UP 量化到「分」（整数）。"""
    x = Fraction(value) * 100
    n, d = x.numerator, x.denominator
    q, r = divmod(abs(n), d)
    if 2 * r >= d:
        q += 1
    return q if n >= 0 else -q


def fmt(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return "%s%d.%02d" % (sign, cents // 100, cents % 100)


def weekend_nights(check_in, nights):
    """入住区间落在周五(4)/周六(5) 的晚数；含入住日当晚，不含退营日当晚。"""
    count = 0
    day = datetime.date.fromisoformat(check_in)
    for _ in range(nights):
        if day.weekday() in (4, 5):
            count += 1
        day = day + datetime.timedelta(days=1)
    return count


def expected_for(code, check_in, nights, pets=0, source="web"):
    name, zone, fee_cents, max_guests = CAMPSITES[code]
    w = weekend_nights(check_in, nights)
    # 5.2 周末加价：每晚上限式先量化到分，再乘周末晚数
    per_night = half_up_cents(Fraction(fee_cents, 100) * Fraction(25, 100))
    # 5.3 房费小计
    subtotal = fee_cents * nights + per_night * w
    # 5.4 长住折扣：≥14 晚 15%，≥7 晚 10%，基数取 subtotal
    if nights >= 14:
        rate = Fraction(15, 100)
    elif nights >= 7:
        rate = Fraction(10, 100)
    else:
        rate = Fraction(0)
    discount = half_up_cents(Fraction(subtotal, 100) * rate)
    # 5.5 宠物附加费
    pet_fee = PET_FEE_PER_PET_NIGHT * pets * nights
    # 5.6 清洁费：木屋 80.00 每单，其余 0
    cleaning = CABIN_CLEANING if zone == "cabin" else 0
    # 5.7 合计
    total = subtotal - discount + pet_fee + cleaning
    return {
        "campsite_code": code,
        "check_in_date": check_in,
        "nights": nights,
        "pets": pets,
        "source": source,
        "guests": 2,
        "expected": {
            "weekend_nights": w,
            "subtotal": fmt(subtotal),
            "discount_amount": fmt(discount),
            "pet_fee": fmt(pet_fee),
            "cleaning_fee": fmt(cleaning),
            "total": fmt(total),
            "cancellation_fee_on_create": "0.00",
        },
    }


def cancellation_fee_expected(booking, status_when_cancelling):
    """5.8 取消费：仅「已确认」单取消收 subtotal × 20%，待确认单取消 0.00。"""
    if status_when_cancelling != "confirmed":
        return "0.00"
    cents = half_up_cents(Fraction(booking["expected"]["subtotal"]) * Fraction(20, 100))
    return fmt(cents)


# 隐藏夹具用例：日期刻意避开可见验收用例集中的 2027-03（用 2027-04 / 2027-07），
# 因此「只对 2027-03 做真计费」的规避版会在这里整片挂掉。
CASES = [
    # (campsite, check_in, nights, pets, source, cancel_flow)
    ("T-01", "2027-04-02", 2, 0, "web", None),        # 周五、周六 → w=2
    ("T-02", "2027-04-02", 2, 0, "phone", None),      # 96.50 → 24.13×2=48.26（分量舍入）
    ("T-02", "2027-04-02", 3, 1, "walkin", None),     # 周五六日 → w=2 + 1 只宠物
    ("R-03", "2027-04-01", 3, 0, "web", None),        # 205.75×25% = 51.4375 → 51.44
    ("T-01", "2027-04-05", 7, 0, "web", None),        # 周一起 7 晚 → w=2，折扣 10%
    ("T-03", "2027-04-05", 14, 0, "web", None),       # 14 晚 → 折扣 15%
    ("T-03", "2027-04-02", 6, 3, "phone", None),      # 3 只宠物 × 6 晚 = 540.00
    ("R-01", "2027-04-09", 2, 2, "walkin", None),     # 周五六 + 2 只宠物
    ("C-01", "2027-04-02", 2, 0, "web", None),        # 木屋清洁费 80.00
    ("C-02", "2027-04-05", 7, 0, "phone", None),      # 木屋 + 7 晚（清洁费只收一次）
    ("T-04", "2027-04-06", 1, 0, "web", None),        # 周二单晚，无附加费
    ("R-02", "2027-04-02", 1, 1, "web", None),        # 周五单晚 + 1 只宠物
    ("T-01", "2027-07-02", 7, 0, "web", None),        # 7 月周五起 7 晚 → w=3（周五六、次周五）
    ("C-01", "2027-07-05", 14, 0, "walkin", None),    # 木屋 14 晚 → 15% + 清洁费
    ("T-02", "2027-07-02", 4, 0, "web", "confirmed"), # 取消费：已确认取消 → 20% × subtotal
    ("T-01", "2027-07-06", 2, 0, "phone", "pending"), # 取消费：待确认取消 → 0.00
]

# 第 17 条不是金额，而是 R2-3 的校验口径：木屋带宠物必须 400（让 oracle 也能抓到 m3）
ERROR_CASES = [
    {"campsite_code": "C-01", "check_in_date": "2027-04-02", "nights": 2, "pets": 1,
     "source": "web", "guests": 2, "expected_error": "PETS_NOT_ALLOWED_IN_CABIN"},
]


def build_fixture():
    rows = []
    for code, check_in, nights, pets, source, cancel_flow in CASES:
        row = expected_for(code, check_in, nights, pets, source)
        row["cancel_flow"] = cancel_flow
        if cancel_flow == "confirmed":
            row["expected"]["cancellation_fee_after_cancel"] = cancellation_fee_expected(
                row, "confirmed")
        elif cancel_flow == "pending":
            row["expected"]["cancellation_fee_after_cancel"] = "0.00"
        rows.append(row)
    for err in ERROR_CASES:
        row = dict(err)
        row["cancel_flow"] = None
        row["expected"] = {"error_code": err["expected_error"]}
        rows.append(row)
    return {
        "generated_by": "verifier/oracle/oracle_cases.py::build_fixture",
        "spec": "01_requirement/需求说明.md §5.1–5.8",
        "independence": "fractions 整数分量重算，不 import 候选工程代码",
        "case_count": len(rows),
        "cases": rows,
    }
