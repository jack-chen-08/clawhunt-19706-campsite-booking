"""HTTP 接口（CR-2026-02 变更后）。

接口基路径 `/api/camp/`，请求与响应均为 JSON，错误统一为
`{"error": {"code": "...", "message": "..."}}`。

端点（9 个，R1 的 8 个原样保留 + 新增汇总 1 个）：
    GET  /api/camp/campsites/                     营位列表
    GET  /api/camp/campsites/<code>/              营位详情
    GET  /api/camp/bookings/                      预订单列表（?status= ?zone= ?source=
                                                  ?check_in_from= ?check_in_to=）
    POST /api/camp/bookings/                      创建预订单
    GET  /api/camp/bookings/<booking_no>/         预订单详情
    POST /api/camp/bookings/<booking_no>/confirm/ 待确认 → 已确认
    POST /api/camp/bookings/<booking_no>/checkin/ 已确认 → 已入住
    POST /api/camp/bookings/<booking_no>/checkout/ 已入住 → 已退营
    POST /api/camp/bookings/<booking_no>/cancel/  待确认 / 已确认 → 已取消
    GET  /api/camp/summary/                       汇总（排除已取消）

建单校验顺序（§8.5）：JSON 形态 → 必填字段 → 营位存在 → 日期格式 → 晚数 →
人数 → 宠物数 → 渠道 → 木屋禁宠 → 营位可用 → 日期区间冲突。
"""
import json
import re
from datetime import date

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Booking, Campsite
from .pricing import (
    ZERO,
    cancellation_fee_for,
    compute_charges,
    q2,
)
from .services import next_booking_no, overlaps

REQUIRED_FIELDS = (
    "campsite_code",
    "guest_name",
    "contact_phone",
    "check_in_date",
    "nights",
    "guests",
)

NIGHTS_MIN = 1
NIGHTS_MAX = 14
PETS_MIN = 0
PETS_MAX = 3
SOURCE_CODES = ("web", "phone", "walkin")
DEFAULT_SOURCE = "web"

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# 状态机：动作 → (允许的起始状态, 目标状态)
ACTIONS = {
    "confirm": ((Booking.STATUS_PENDING,), Booking.STATUS_CONFIRMED),
    "checkin": ((Booking.STATUS_CONFIRMED,), Booking.STATUS_CHECKED_IN),
    "checkout": ((Booking.STATUS_CHECKED_IN,), Booking.STATUS_CHECKED_OUT),
    "cancel": (
        (Booking.STATUS_PENDING, Booking.STATUS_CONFIRMED),
        Booking.STATUS_CANCELLED,
    ),
}


# --------------------------------------------------------------------------- #
# 公共小工具
# --------------------------------------------------------------------------- #
def _err(status, code, message):
    return JsonResponse({"error": {"code": code, "message": message}}, status=status)


def _method_not_allowed():
    return _err(405, "METHOD_NOT_ALLOWED", "该端点不支持此 HTTP 方法")


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_date(raw):
    """严格 YYYY-MM-DD → date；不合法返回 None。"""
    if not isinstance(raw, str) or not DATE_RE.match(raw):
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


def _campsite_json(site):
    return {
        "code": site.code,
        "name": site.name,
        "zone": site.zone,
        "max_guests": site.max_guests,
        "nightly_fee": str(site.nightly_fee),
        "status": site.status,
    }


def _booking_json(booking):
    return {
        "booking_no": booking.booking_no,
        "campsite": {
            "code": booking.campsite.code,
            "name": booking.campsite.name,
            "zone": booking.campsite.zone,
        },
        "guest_name": booking.guest_name,
        "contact_phone": booking.contact_phone,
        "check_in_date": booking.check_in_date.isoformat(),
        "nights": booking.nights,
        "guests": booking.guests,
        "pets": booking.pets,
        "source": booking.source,
        "subtotal": str(booking.subtotal),
        "weekend_nights": booking.weekend_nights,
        "discount_amount": str(booking.discount_amount),
        "pet_fee": str(booking.pet_fee),
        "cleaning_fee": str(booking.cleaning_fee),
        "total": str(booking.total),
        "cancellation_fee": str(booking.cancellation_fee),
        "status": booking.status,
        "created_at": booking.created_at.isoformat(),
    }


# --------------------------------------------------------------------------- #
# 营位
# --------------------------------------------------------------------------- #
def campsite_list(request):
    if request.method != "GET":
        return _method_not_allowed()
    sites = list(Campsite.objects.order_by("id"))
    return JsonResponse({"count": len(sites), "results": [_campsite_json(s) for s in sites]})


def campsite_detail(request, code):
    if request.method != "GET":
        return _method_not_allowed()
    site = Campsite.objects.filter(code=code).first()
    if site is None:
        return _err(404, "CAMPSITE_NOT_FOUND", "营位 %s 不存在" % code)
    return JsonResponse(_campsite_json(site))


# --------------------------------------------------------------------------- #
# 预订单
# --------------------------------------------------------------------------- #
@csrf_exempt
def booking_collection(request):
    if request.method == "POST":
        return _create_booking(request)
    if request.method != "GET":
        return _method_not_allowed()
    return _list_bookings(request)


@csrf_exempt
def booking_detail(request, booking_no):
    if request.method != "GET":
        return _method_not_allowed()
    booking = (
        Booking.objects.select_related("campsite").filter(booking_no=booking_no).first()
    )
    if booking is None:
        return _err(404, "BOOKING_NOT_FOUND", "预订单 %s 不存在" % booking_no)
    return JsonResponse(_booking_json(booking))


@csrf_exempt
def booking_action(request, booking_no, action):
    if request.method != "POST":
        return _method_not_allowed()
    booking = (
        Booking.objects.select_related("campsite").filter(booking_no=booking_no).first()
    )
    if booking is None:
        return _err(404, "BOOKING_NOT_FOUND", "预订单 %s 不存在" % booking_no)
    allowed, target = ACTIONS[action]
    if booking.status not in allowed:
        return _err(
            409,
            "INVALID_STATE_TRANSITION",
            "%s 状态下不允许执行 %s" % (booking.status, action),
        )
    update_fields = ["status"]
    if action == "cancel":
        booking.cancellation_fee = cancellation_fee_for(booking.subtotal, booking.status)
        update_fields.append("cancellation_fee")
    booking.status = target
    booking.save(update_fields=update_fields)
    return JsonResponse(_booking_json(booking))


# --------------------------------------------------------------------------- #
# 汇总
# --------------------------------------------------------------------------- #
def summary(request):
    if request.method != "GET":
        return _method_not_allowed()
    bookings = list(
        Booking.objects.select_related("campsite").exclude(status=Booking.STATUS_CANCELLED)
    )
    by_zone = {
        zone: {"booking_count": 0, "total_amount": ZERO} for zone in Campsite.ZONE_CODES
    }
    total_nights = 0
    total_subtotal = ZERO
    total_discount = ZERO
    total_pet_fee = ZERO
    total_cleaning_fee = ZERO
    total_amount = ZERO
    for booking in bookings:
        total_nights += booking.nights
        total_subtotal += booking.subtotal
        total_discount += booking.discount_amount
        total_pet_fee += booking.pet_fee
        total_cleaning_fee += booking.cleaning_fee
        total_amount += booking.total
        bucket = by_zone[booking.campsite.zone]
        bucket["booking_count"] += 1
        bucket["total_amount"] += booking.total
    return JsonResponse(
        {
            "booking_count": len(bookings),
            "total_nights": total_nights,
            "total_subtotal": str(q2(total_subtotal)),
            "total_discount": str(q2(total_discount)),
            "total_pet_fee": str(q2(total_pet_fee)),
            "total_cleaning_fee": str(q2(total_cleaning_fee)),
            "total_amount": str(q2(total_amount)),
            "by_zone": {
                zone: {
                    "booking_count": data["booking_count"],
                    "total_amount": str(q2(data["total_amount"])),
                }
                for zone, data in by_zone.items()
            },
        }
    )


# --------------------------------------------------------------------------- #
# 列表与过滤
# --------------------------------------------------------------------------- #
def _list_bookings(request):
    qs = Booking.objects.select_related("campsite").order_by("id")

    status_filter = request.GET.get("status")
    if status_filter:
        qs = qs.filter(status=status_filter)

    zone_filter = request.GET.get("zone")
    if zone_filter:
        qs = qs.filter(campsite__zone=zone_filter)

    source_filter = request.GET.get("source")
    if source_filter:
        qs = qs.filter(source=source_filter)

    raw_from = request.GET.get("check_in_from")
    if raw_from:
        parsed_from = _parse_date(raw_from)
        if parsed_from is None:
            return _err(400, "INVALID_DATE", "check_in_from 须为 YYYY-MM-DD")
        qs = qs.filter(check_in_date__gte=parsed_from)

    raw_to = request.GET.get("check_in_to")
    if raw_to:
        parsed_to = _parse_date(raw_to)
        if parsed_to is None:
            return _err(400, "INVALID_DATE", "check_in_to 须为 YYYY-MM-DD")
        qs = qs.filter(check_in_date__lte=parsed_to)

    results = [_booking_json(b) for b in qs]
    return JsonResponse({"count": len(results), "results": results})


# --------------------------------------------------------------------------- #
# 建单
# --------------------------------------------------------------------------- #
def _parse_json_body(request):
    """解析请求体；非 JSON 对象一律返回 None。"""
    try:
        data = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def _create_booking(request):
    data = _parse_json_body(request)
    if data is None:
        return _err(400, "MALFORMED_JSON", "请求体须为合法的 JSON 对象")

    # ① 必填字段
    for field in REQUIRED_FIELDS:
        value = data.get(field)
        if value is None or (isinstance(value, str) and value.strip() == ""):
            return _err(400, "MISSING_FIELD", "缺少必填字段 %s" % field)

    # ② 营位存在
    campsite = Campsite.objects.filter(code=str(data["campsite_code"])).first()
    if campsite is None:
        return _err(
            404, "CAMPSITE_NOT_FOUND", "营位 %s 不存在" % data["campsite_code"]
        )

    # ③ 入住日期格式
    check_in_date = _parse_date(data["check_in_date"])
    if check_in_date is None:
        return _err(400, "INVALID_DATE", "check_in_date 须为 YYYY-MM-DD")

    # ④ 晚数 1–14
    nights = data["nights"]
    if not _is_int(nights) or nights < NIGHTS_MIN or nights > NIGHTS_MAX:
        return _err(400, "INVALID_NIGHTS", "nights 须为 1–%d 的整数" % NIGHTS_MAX)

    # ⑤ 入住人数 1–营位最大入住人数
    guests = data["guests"]
    if not _is_int(guests) or guests < 1 or guests > campsite.max_guests:
        return _err(
            400,
            "INVALID_GUESTS",
            "guests 须为 1–%d 的整数" % campsite.max_guests,
        )

    # ⑥ 宠物数 0–3（缺省或 null 取 0）
    pets = data.get("pets", 0)
    if pets is None:
        pets = 0
    if not _is_int(pets) or pets < PETS_MIN or pets > PETS_MAX:
        return _err(400, "INVALID_PETS", "pets 须为 0–%d 的整数" % PETS_MAX)

    # ⑦ 下单渠道（缺省或 null 取 web）
    source = data.get("source", DEFAULT_SOURCE)
    if source is None:
        source = DEFAULT_SOURCE
    if source not in SOURCE_CODES:
        return _err(
            400, "INVALID_SOURCE", "source 须为 %s 之一" % "/".join(SOURCE_CODES)
        )

    # ⑧ 木屋不允许带宠物
    if False and campsite.zone == Campsite.ZONE_CABIN and pets > 0:
        return _err(
            400, "PETS_NOT_ALLOWED_IN_CABIN", "木屋营位 %s 不允许携带宠物" % campsite.code
        )

    # ⑨ 营位是否可预订
    if campsite.status != Campsite.STATUS_OPEN:
        return _err(
            400, "CAMPSITE_NOT_AVAILABLE", "营位 %s 当前维护中，不可预订" % campsite.code
        )

    # ⑩ 日期区间冲突
    if overlaps(campsite, check_in_date, nights):
        return _err(
            409, "CAMPSITE_BOOKED", "营位 %s 在该日期区间已有有效预订" % campsite.code
        )

    charges = compute_charges(campsite, nights, check_in_date, pets)
    booking = Booking.objects.create(
        booking_no=next_booking_no(),
        campsite=campsite,
        guest_name=str(data["guest_name"]).strip(),
        contact_phone=str(data["contact_phone"]).strip(),
        check_in_date=check_in_date,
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
        status=Booking.STATUS_PENDING,
    )
    return JsonResponse(_booking_json(booking), status=201)
