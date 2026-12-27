"""固定种子灌库（CR-2026-02 变更后版本）。

用法：
    python3 manage.py seed_demo
    python3 manage.py seed_demo --seed 20261222

产出（固定、两次重跑一致）：
    营位 11 个（tent 5 / rv 3 / cabin 3，其中 1 个维护中）
    预订单 50 张（10 个可订营位各 5 张：pending / confirmed / checked_in /
    checked_out / cancelled 各 1 张，五种状态各 10 张）
    木屋营位不带宠物（pets 固定 0）；其余营位的 confirmed 单 pets=1。

全部为合成数据，人名与电话均为虚构占位。
"""
import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from camp.models import Booking, Campsite
from camp.pricing import compute_charges

SEED = 20261222

# 营位底表：(编号, 营位名, 分区, 最大入住人数, 每晚房费, 状态)
CAMPSITES = [
    ("T-01", "松风", "tent", 4, "120.00", "open"),
    ("T-02", "听溪", "tent", 4, "96.50", "open"),
    ("T-03", "云台", "tent", 6, "150.00", "open"),
    ("T-04", "野径", "tent", 2, "95.00", "open"),
    ("T-05", "北坡", "tent", 4, "110.00", "maintenance"),
    ("R-01", "青坪", "rv", 6, "200.00", "open"),
    ("R-02", "石滩", "rv", 4, "168.00", "open"),
    ("R-03", "林下", "rv", 5, "205.75", "open"),
    ("C-01", "栖木", "cabin", 4, "380.00", "open"),
    ("C-02", "望岚", "cabin", 6, "460.00", "open"),
    ("C-03", "鹿眠", "cabin", 8, "520.00", "open"),
]

# 每个可订营位的 5 张单：(距基准日的偏移天, 晚数, 状态, 宠物数, 渠道)
SLOTS = [
    (0, 2, "pending", 0, "web"),
    (7, 3, "confirmed", 1, "phone"),
    (14, 2, "checked_in", 0, "walkin"),
    (18, 7, "checked_out", 0, "web"),
    (28, 2, "cancelled", 0, "web"),
]

BASE_DATE = date(2026, 11, 3)  # 周二

GUEST_NAMES = [
    "顾清和", "宋知遥", "沈砚舟", "林晚棠", "周叙白", "许见微", "谢云舒", "叶听澜",
    "苏景明", "何予安", "秦书洛", "唐未晞", "江照雪", "温牧之", "裴行知", "柳亦舟",
    "柏松原", "阮静姝", "邵怀远", "宁莞尔",
]

STATUSES = ["pending", "confirmed", "checked_in", "checked_out", "cancelled"]


class Command(BaseCommand):
    help = "灌入固定种子的营位与预订单数据（合成数据）"

    def add_arguments(self, parser):
        parser.add_argument("--seed", type=int, default=SEED, help="随机种子，默认 20261222")

    @transaction.atomic
    def handle(self, *args, **options):
        seed = options["seed"]
        rng = random.Random(seed)

        Booking.objects.all().delete()
        Campsite.objects.all().delete()

        sites = {}
        for code, name, zone, max_guests, fee, status in CAMPSITES:
            sites[code] = Campsite.objects.create(
                code=code,
                name=name,
                zone=zone,
                max_guests=max_guests,
                nightly_fee=Decimal(fee),
                status=status,
            )

        seq = 0
        for code, _name, zone, max_guests, _fee, status in CAMPSITES:
            if status != "open":
                continue
            site = sites[code]
            for offset, nights, booking_status, pets, source in SLOTS:
                seq += 1
                check_in = BASE_DATE + timedelta(days=offset)
                guests = 2 if max_guests < 3 else 3
                if zone == "cabin":
                    pets = 0
                charges = compute_charges(site, nights, check_in, pets)
                Booking.objects.create(
                    booking_no="BK-%04d" % seq,
                    campsite=site,
                    guest_name=rng.choice(GUEST_NAMES),
                    contact_phone="1370000%04d" % seq,
                    check_in_date=check_in,
                    nights=nights,
                    guests=guests,
                    pets=pets,
                    source=source,
                    subtotal=charges["subtotal"],
                    weekend_nights=charges["weekend_nights"],
                    discount_amount=charges["discount_amount"],
                    pet_fee=charges["pet_fee"],
                    cleaning_fee=charges["cleaning_fee"],
                    total=charges["total"],
                    status=booking_status,
                )

        counts = {
            s: Booking.objects.filter(status=s).count() for s in STATUSES
        }
        self.stdout.write(
            "seed ok: seed=%d campsites=%d open=%d bookings=%d pending=%d "
            "confirmed=%d checked_in=%d checked_out=%d cancelled=%d"
            % (
                seed,
                Campsite.objects.count(),
                Campsite.objects.filter(status="open").count(),
                Booking.objects.count(),
                counts["pending"],
                counts["confirmed"],
                counts["checked_in"],
                counts["checked_out"],
                counts["cancelled"],
            )
        )
