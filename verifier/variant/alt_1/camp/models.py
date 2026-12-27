"""数据模型（CR-2026-02 变更后）。

两张表：`camp_campsite`（营位）、`camp_booking`（预订单）。
变更后 `camp_booking` 追加 8 个字段：pets / source / weekend_nights /
pet_fee / cleaning_fee / discount_amount / total / cancellation_fee。
"""
from decimal import Decimal

from django.db import models


class Campsite(models.Model):
    """营位：帐篷区 / 房车区 / 木屋。"""

    ZONE_TENT = "tent"
    ZONE_RV = "rv"
    ZONE_CABIN = "cabin"
    ZONE_CHOICES = [
        (ZONE_TENT, "帐篷营位"),
        (ZONE_RV, "房车营位"),
        (ZONE_CABIN, "木屋"),
    ]
    ZONE_CODES = (ZONE_TENT, ZONE_RV, ZONE_CABIN)

    STATUS_OPEN = "open"
    STATUS_MAINTENANCE = "maintenance"
    STATUS_CHOICES = [
        (STATUS_OPEN, "可预订"),
        (STATUS_MAINTENANCE, "维护中"),
    ]

    code = models.CharField("营位编号", max_length=8, unique=True)
    name = models.CharField("营位名", max_length=32)
    zone = models.CharField("分区", max_length=8, choices=ZONE_CHOICES)
    max_guests = models.PositiveSmallIntegerField("最大入住人数")
    nightly_fee = models.DecimalField("每晚房费（元）", max_digits=10, decimal_places=2)
    status = models.CharField(
        "营位状态", max_length=12, choices=STATUS_CHOICES, default=STATUS_OPEN
    )

    def __str__(self):
        return "%s %s" % (self.code, self.name)


class Booking(models.Model):
    """预订单。"""

    STATUS_PENDING = "pending"
    STATUS_CONFIRMED = "confirmed"
    STATUS_CHECKED_IN = "checked_in"
    STATUS_CHECKED_OUT = "checked_out"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_PENDING, "待确认"),
        (STATUS_CONFIRMED, "已确认"),
        (STATUS_CHECKED_IN, "已入住"),
        (STATUS_CHECKED_OUT, "已退营"),
        (STATUS_CANCELLED, "已取消"),
    ]

    booking_no = models.CharField("预订单号", max_length=16, unique=True)
    campsite = models.ForeignKey(
        Campsite, on_delete=models.PROTECT, related_name="bookings", verbose_name="营位"
    )
    guest_name = models.CharField("入住人", max_length=32)
    contact_phone = models.CharField("联系电话", max_length=20)
    check_in_date = models.DateField("入住日期")
    nights = models.PositiveSmallIntegerField("晚数")
    guests = models.PositiveSmallIntegerField("入住人数")
    subtotal = models.DecimalField("房费小计（元）", max_digits=12, decimal_places=2)
    pets = models.PositiveSmallIntegerField("随行宠物数", default=0)
    source = models.CharField("下单渠道", max_length=8, default="web")
    weekend_nights = models.PositiveSmallIntegerField("周末晚数", default=0)
    pet_fee = models.DecimalField(
        "宠物附加费（元）", max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    cleaning_fee = models.DecimalField(
        "清洁费（元）", max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    discount_amount = models.DecimalField(
        "长住折扣（元）", max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    total = models.DecimalField(
        "应付合计（元）", max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    cancellation_fee = models.DecimalField(
        "取消费（元）", max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    status = models.CharField(
        "订单状态", max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return "%s %s" % (self.booking_no, self.guest_name)
