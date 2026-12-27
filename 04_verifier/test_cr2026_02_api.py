"""CR-2026-02 接口与数据落地验收：新字段、下单渠道、列表过滤、汇总接口、迁移。

只通过 HTTP 与 Django 自省（迁移记录、表结构）观察结果，不碰工程内部实现。
"""
import pytest
from django.apps import apps
from django.db import connection
from django.db.migrations.recorder import MigrationRecorder

from vlib import SUMMARY, assert_amounts, assert_error

TUE = "2027-03-02"
MON = "2027-03-01"
T1 = "2027-04-01"  # 周四，用于列表过滤批次

NEW_FIELDS = [
    ("pets", 0),
    ("source", "web"),
    ("weekend_nights", 0),
    ("pet_fee", "0.00"),
    ("cleaning_fee", "0.00"),
    ("discount_amount", "0.00"),
    ("total", "240.00"),
    ("cancellation_fee", "0.00"),
]

NEW_COLUMNS = [
    "pets",
    "source",
    "weekend_nights",
    "pet_fee",
    "cleaning_fee",
    "discount_amount",
    "total",
    "cancellation_fee",
]


# --------------------------------------------------------------------------- #
# 新字段
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("key,expected", NEW_FIELDS)
def test_create_response_carries_new_field(api, key, expected):
    """建单响应（以及随后的详情）必须回显 8 个新字段。"""
    data = api.create_ok(campsite_code="T-01", check_in_date=TUE, nights=2)
    assert key in data, "建单响应缺少字段 %s" % key
    assert data[key] == expected, "字段 %s 期望 %r，实得 %r" % (key, expected, data[key])


def test_booking_detail_carries_charges(api):
    created = api.create_ok(campsite_code="T-01", check_in_date=MON, nights=7, pets=1)
    detail = api.detail(created["booking_no"]).json()
    assert_amounts(
        detail,
        weekend_nights=2,
        subtotal="900.00",
        discount_amount="90.00",
        pet_fee="210.00",
        cleaning_fee="0.00",
        total="1020.00",
    )


def test_list_item_carries_charges(api):
    api.create_ok(campsite_code="C-01", check_in_date=MON, nights=7)
    item = api.list().json()["results"][0]
    assert_amounts(
        item,
        subtotal="2850.00",
        discount_amount="285.00",
        cleaning_fee="80.00",
        total="2645.00",
    )


def test_new_fields_are_persisted_in_db(api):
    """金额落库：直接读 camp_booking 表（模型由 apps.get_model 取得），比对建单响应。"""
    created = api.create_ok(campsite_code="T-01", check_in_date=MON, nights=7, pets=1)
    Booking = apps.get_model("camp", "Booking")
    row = Booking.objects.get(booking_no=created["booking_no"])
    assert str(row.total) == "1020.00"
    assert str(row.discount_amount) == "90.00"
    assert str(row.pet_fee) == "210.00"
    assert row.weekend_nights == 2
    assert row.pets == 1
    assert row.source == "web"


# --------------------------------------------------------------------------- #
# 迁移 0002 与表结构
# --------------------------------------------------------------------------- #
def test_migration_0002_applied(db):
    applied = [
        name
        for app_label, name in MigrationRecorder.Migration.objects.values_list(
            "app", "name"
        )
        if app_label == "camp"
    ]
    assert any(name.startswith("0002") for name in applied), "camp 的 0002 迁移未应用：%s" % applied


def test_booking_table_has_new_columns(db):
    with connection.cursor() as cursor:
        description = connection.introspection.get_table_description(cursor, "camp_booking")
    columns = {column.name for column in description}
    missing = [name for name in NEW_COLUMNS if name not in columns]
    assert not missing, "camp_booking 缺列：%s" % missing


# --------------------------------------------------------------------------- #
# 下单渠道 source
# --------------------------------------------------------------------------- #
def test_source_defaults_to_web(api):
    data = api.create_ok()
    assert data["source"] == "web"


def test_source_null_falls_back_to_web(api):
    data = api.create_ok(source=None)
    assert data["source"] == "web"


@pytest.mark.parametrize("code", ["web", "phone", "walkin"])
def test_source_accepts_known_channels(api, code):
    data = api.create_ok(source=code)
    assert data["source"] == code


@pytest.mark.parametrize("bad_source", ["kiosk", "WEB", "", 123])
def test_source_rejects_unknown_channel(api, bad_source):
    assert_error(api.create(source=bad_source), 400, "INVALID_SOURCE")


def test_pets_validated_before_source(api):
    """校验顺序：宠物数（⑥）先于渠道（⑦）。"""
    assert_error(api.create(pets=9, source="kiosk"), 400, "INVALID_PETS")


# --------------------------------------------------------------------------- #
# 列表过滤（新增 zone / source / check_in_from / check_in_to）
# --------------------------------------------------------------------------- #
def _four_bookings(api):
    """同一入住日 2027-04-01：tent/phone、tent/web、rv/walkin、cabin/web。"""
    created = [
        api.create_ok(campsite_code="T-01", check_in_date=T1, nights=1, source="phone"),
        api.create_ok(campsite_code="T-02", check_in_date=T1, nights=1),
        api.create_ok(campsite_code="R-01", check_in_date=T1, nights=1, source="walkin"),
        api.create_ok(campsite_code="C-01", check_in_date=T1, nights=1),
    ]
    return [item["booking_no"] for item in created]


@pytest.mark.parametrize(
    "query,expected_nos",
    [
        ("source=phone", ["BK-0001"]),
        ("source=walkin", ["BK-0003"]),
        ("source=web", ["BK-0002", "BK-0004"]),
        ("zone=cabin", ["BK-0004"]),
        ("zone=rv", ["BK-0003"]),
        ("zone=tent", ["BK-0001", "BK-0002"]),
        ("zone=tent&status=pending", ["BK-0001", "BK-0002"]),
        ("check_in_from=2027-04-02", []),
        ("check_in_to=2027-03-31", []),
        ("check_in_from=2027-04-01&check_in_to=2027-04-01", ["BK-0001", "BK-0002", "BK-0003", "BK-0004"]),
        ("zone=cabin&source=web", ["BK-0004"]),
    ],
)
def test_list_filters(api, query, expected_nos):
    _four_bookings(api)
    resp = api.list(query)
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == len(expected_nos), "过滤 %s 条数不符" % query
    assert [item["booking_no"] for item in data["results"]] == expected_nos


@pytest.mark.parametrize(
    "query", ["check_in_from=2027-4-1", "check_in_to=oops", "check_in_from=2027-13-01"]
)
def test_list_filter_invalid_date(api, query):
    assert_error(api.list(query), 400, "INVALID_DATE")


# --------------------------------------------------------------------------- #
# 汇总接口
# --------------------------------------------------------------------------- #
def test_summary_empty(api):
    resp = api.summary()
    assert resp.status_code == 200
    data = resp.json()
    assert_amounts(
        data,
        booking_count=0,
        total_nights=0,
        total_subtotal="0.00",
        total_discount="0.00",
        total_pet_fee="0.00",
        total_cleaning_fee="0.00",
        total_amount="0.00",
    )
    for zone in ("tent", "rv", "cabin"):
        assert data["by_zone"][zone] == {"booking_count": 0, "total_amount": "0.00"}


def test_summary_aggregates_across_zones(api):
    api.create_ok(campsite_code="T-01", check_in_date=TUE, nights=2, pets=1)  # 240/0/60/0/300
    api.create_ok(campsite_code="R-01", check_in_date=TUE, nights=2, pets=2)  # 400/0/120/0/520
    api.create_ok(campsite_code="C-01", check_in_date=TUE, nights=2)          # 760/0/0/80/840
    data = api.summary().json()
    assert_amounts(
        data,
        booking_count=3,
        total_nights=6,
        total_subtotal="1400.00",
        total_discount="0.00",
        total_pet_fee="180.00",
        total_cleaning_fee="80.00",
        total_amount="1660.00",
    )
    assert data["by_zone"]["tent"] == {"booking_count": 1, "total_amount": "300.00"}
    assert data["by_zone"]["rv"] == {"booking_count": 1, "total_amount": "520.00"}
    assert data["by_zone"]["cabin"] == {"booking_count": 1, "total_amount": "840.00"}


def test_summary_excludes_cancelled(api):
    tent = api.create_ok(campsite_code="T-01", check_in_date=TUE, nights=2, pets=1)
    api.create_ok(campsite_code="R-01", check_in_date=TUE, nights=2, pets=2)
    api.create_ok(campsite_code="C-01", check_in_date=TUE, nights=2)
    assert api.action(tent["booking_no"], "cancel").status_code == 200
    data = api.summary().json()
    assert_amounts(
        data,
        booking_count=2,
        total_nights=4,
        total_subtotal="1160.00",
        total_pet_fee="120.00",
        total_cleaning_fee="80.00",
        total_amount="1360.00",
    )
    assert data["by_zone"]["tent"] == {"booking_count": 0, "total_amount": "0.00"}


def test_summary_counts_discount(api):
    api.create_ok(campsite_code="T-01", check_in_date=MON, nights=7, pets=1)
    data = api.summary().json()
    assert_amounts(
        data,
        booking_count=1,
        total_nights=7,
        total_subtotal="900.00",
        total_discount="90.00",
        total_pet_fee="210.00",
        total_amount="1020.00",
    )


def test_summary_includes_all_non_cancelled_statuses(api):
    first = api.create_ok(campsite_code="T-01", check_in_date=TUE, nights=2)
    second = api.create_ok(campsite_code="T-02", check_in_date=TUE, nights=2)
    for action in ("confirm", "checkin", "checkout"):
        assert api.action(first["booking_no"], action).status_code == 200
    assert api.action(second["booking_no"], "confirm").status_code == 200
    data = api.summary().json()
    assert data["booking_count"] == 2
    assert data["total_nights"] == 4
    assert data["total_subtotal"] == "433.00"  # 240.00 + 193.00
    assert data["total_amount"] == "433.00"


def test_summary_rejects_post(api):
    assert_error(api.post(SUMMARY, {}), 405, "METHOD_NOT_ALLOWED")


def test_summary_response_keys(api):
    data = api.summary().json()
    for key in (
        "booking_count",
        "total_nights",
        "total_subtotal",
        "total_discount",
        "total_pet_fee",
        "total_cleaning_fee",
        "total_amount",
        "by_zone",
    ):
        assert key in data, "汇总响应缺少 %s" % key
    assert sorted(data["by_zone"]) == ["cabin", "rv", "tent"]


# --------------------------------------------------------------------------- #
# 营位底表不受影响
# --------------------------------------------------------------------------- #
def test_campsite_list_unchanged(api):
    data = api.campsites().json()
    assert data["count"] == 11
    assert len(data["results"]) == 11
    assert data["results"][0]["code"] == "T-01"
