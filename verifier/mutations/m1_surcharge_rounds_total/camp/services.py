"""订单相关的内部逻辑：日期区间冲突判定、预订单号生成。"""
from datetime import timedelta

from .models import Booking


def overlaps(campsite, check_in_date, nights, exclude_pk=None):
    """同一营位、日期区间重叠、且原单未取消 → 冲突。

    日期区间按「入住日含、退营日不含」计算：`[check_in, check_in + nights)`。
    因此「上一单退营日 == 下一单入住日」不算重叠。
    """
    end = check_in_date + timedelta(days=nights)
    qs = Booking.objects.filter(
        campsite=campsite, check_in_date__lt=end
    ).exclude(status=Booking.STATUS_CANCELLED)
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    for existing in qs:
        if existing.check_in_date + timedelta(days=existing.nights) > check_in_date:
            return True
    return False


def next_booking_no():
    """预订单号：`BK-` + 4 位流水号（取现有最大流水号 + 1）。"""
    top = 0
    for booking_no in Booking.objects.values_list("booking_no", flat=True):
        suffix = booking_no.rsplit("-", 1)[-1]
        if suffix.isdigit():
            top = max(top, int(suffix))
    return "BK-%04d" % (top + 1)
