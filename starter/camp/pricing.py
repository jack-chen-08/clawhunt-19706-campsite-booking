"""房费计算（R1 基线口径）。

R1 只有一条口径：`subtotal = 每晚房费 × 晚数`，量化到分，四舍五入（ROUND_HALF_UP）。
本题一切金额均为 Decimal，不经 float。
"""
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")


def q2(value):
    """量化到分，四舍五入（ROUND_HALF_UP）。"""
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def compute_subtotal(nightly_fee, nights):
    """R1 口径：房费小计 = 每晚房费 × 晚数。"""
    return q2(Decimal(nightly_fee) * nights)
