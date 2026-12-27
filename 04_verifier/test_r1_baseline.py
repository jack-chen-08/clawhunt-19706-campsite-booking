"""R1 基线回归（变更前已有语义，变更前后都必须通过）。

覆盖：营位查询、建单校验与错误信封、区间冲突、金额（工作日、无附加费场景）、
状态机、列表过滤、单号生成。所有断言都刻意避开「周末 / 长住 / 宠物 / 清洁费」
这类 CR-2026-02 才引入的口径，因此初始工程与参考解都应全绿。
"""
import re

import pytest

from vlib import BOOKINGS, CAMPSITES, assert_amounts, assert_error, booking_payload

WEEKDAY = "2027-03-02"  # 周二


# --------------------------------------------------------------------------- #
# 营位
# --------------------------------------------------------------------------- #
def test_campsite_list_count_and_zones(api):
    resp = api.campsites()
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 11
    assert len(data["results"]) == 11
    assert sorted({item["zone"] for item in data["results"]}) == ["cabin", "rv", "tent"]


def test_campsite_list_item_fields(api):
    item = api.campsites().json()["results"][0]
    for key in ("code", "name", "zone", "max_guests", "nightly_fee", "status"):
        assert key in item, "营位列表项缺少 %s" % key
    assert item["code"] == "T-01"
    assert item["nightly_fee"] == "120.00"
    assert item["status"] == "open"


def test_campsite_detail(api):
    resp = api.campsite("C-02")
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "望岚"
    assert data["zone"] == "cabin"
    assert data["max_guests"] == 6
    assert data["nightly_fee"] == "460.00"


def test_campsite_detail_unknown(api):
    assert_error(api.campsite("X-99"), 404, "CAMPSITE_NOT_FOUND")


def test_campsite_list_rejects_post(api):
    assert_error(api.post(CAMPSITES, {}), 405, "METHOD_NOT_ALLOWED")


# --------------------------------------------------------------------------- #
# 建单校验
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "field",
    ["campsite_code", "guest_name", "contact_phone", "check_in_date", "nights", "guests"],
)
def test_missing_required_field(api, field):
    payload = booking_payload()
    payload.pop(field)
    assert_error(api.post(BOOKINGS, payload), 400, "MISSING_FIELD")


@pytest.mark.parametrize(
    "field,value", [("guest_name", ""), ("contact_phone", "   "), ("campsite_code", None)]
)
def test_blank_required_field(api, field, value):
    payload = booking_payload(**{field: value})
    assert_error(api.post(BOOKINGS, payload), 400, "MISSING_FIELD")


@pytest.mark.parametrize("raw", ["not json", "[1, 2]", '"plain string"', ""])
def test_malformed_json_body(api, raw):
    resp = api.client.post(BOOKINGS, data=raw, content_type="application/json")
    assert_error(resp, 400, "MALFORMED_JSON")


@pytest.mark.parametrize(
    "bad_date", ["2027-3-2", "2027-13-01", "20270302", "2027-02-30", "2027/03/02"]
)
def test_invalid_check_in_date(api, bad_date):
    assert_error(api.create(check_in_date=bad_date), 400, "INVALID_DATE")


@pytest.mark.parametrize("bad_nights", [0, 15, -1, "2", 2.0, True])
def test_invalid_nights(api, bad_nights):
    assert_error(api.create(nights=bad_nights), 400, "INVALID_NIGHTS")


@pytest.mark.parametrize("bad_guests", [0, 5, "2", True])
def test_invalid_guests(api, bad_guests):
    assert_error(api.create(guests=bad_guests), 400, "INVALID_GUESTS")


def test_unknown_campsite(api):
    assert_error(api.create(campsite_code="X-99"), 404, "CAMPSITE_NOT_FOUND")


def test_maintenance_campsite_rejected(api):
    assert_error(api.create(campsite_code="T-05"), 400, "CAMPSITE_NOT_AVAILABLE")


# --------------------------------------------------------------------------- #
# 区间冲突
# --------------------------------------------------------------------------- #
def test_overlap_conflict(api):
    api.create_ok(check_in_date=WEEKDAY, nights=2)
    resp = api.create(check_in_date=WEEKDAY, nights=2)
    assert_error(resp, 409, "CAMPSITE_BOOKED")


def test_overlap_inside_existing_range(api):
    api.create_ok(check_in_date=WEEKDAY, nights=3)
    assert_error(api.create(check_in_date="2027-03-03", nights=1), 409, "CAMPSITE_BOOKED")


def test_adjacent_interval_allowed(api):
    """上一单退营日 == 下一单入住日不算重叠（左闭右开区间）。"""
    api.create_ok(check_in_date=WEEKDAY, nights=2)
    resp = api.create(check_in_date="2027-03-04", nights=2)
    assert resp.status_code == 201


def test_other_campsite_same_dates_allowed(api):
    api.create_ok(campsite_code="T-01", check_in_date=WEEKDAY, nights=2)
    resp = api.create(campsite_code="T-02", check_in_date=WEEKDAY, nights=2)
    assert resp.status_code == 201


# --------------------------------------------------------------------------- #
# 金额（R1 口径）
# --------------------------------------------------------------------------- #
def test_weekday_subtotal_is_fee_times_nights(api):
    """T-01 每晚 120.00、周二入住 2 晚，不含周末：小计 240.00。"""
    data = api.create_ok(campsite_code="T-01", check_in_date=WEEKDAY, nights=2)
    assert data["subtotal"] == "240.00"
    assert data["status"] == "pending"
    assert re.match(r"^BK-\d{4}$", data["booking_no"])


def test_subtotal_decimal_fee(api):
    """T-02 每晚 96.50，周二入住 3 晚（周二/周三/周四，不含周末）：小计 289.50。"""
    data = api.create_ok(campsite_code="T-02", check_in_date=WEEKDAY, nights=3)
    assert data["subtotal"] == "289.50"


def test_create_response_core_fields(api):
    payload = booking_payload(nights=2)
    resp = api.post(BOOKINGS, payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["guest_name"] == "顾清和"
    assert data["contact_phone"] == "13700000001"
    assert data["check_in_date"] == WEEKDAY
    assert data["nights"] == 2
    assert data["guests"] == 2
    assert data["campsite"]["code"] == "T-01"
    assert data["campsite"]["zone"] == "tent"
    assert data["status"] == "pending"
    assert data["created_at"]


def test_booking_detail_matches_create(api):
    created = api.create_ok()
    resp = api.detail(created["booking_no"])
    assert resp.status_code == 200
    detail = resp.json()
    for key in ("booking_no", "subtotal", "nights", "check_in_date", "status", "guests"):
        assert detail[key] == created[key], "详情字段 %s 与建单响应不一致" % key


def test_booking_detail_unknown(api):
    assert_error(api.detail("BK-9999"), 404, "BOOKING_NOT_FOUND")


def test_booking_detail_rejects_put(api):
    created = api.create_ok()
    resp = api.client.put(
        BOOKINGS + created["booking_no"] + "/", data="{}", content_type="application/json"
    )
    assert_error(resp, 405, "METHOD_NOT_ALLOWED")


def test_booking_no_sequential(api):
    first = api.create_ok(campsite_code="T-01", check_in_date=WEEKDAY)
    second = api.create_ok(campsite_code="T-02", check_in_date=WEEKDAY)
    assert first["booking_no"] != second["booking_no"]
    assert first["booking_no"] == "BK-0001"
    assert second["booking_no"] == "BK-0002"


# --------------------------------------------------------------------------- #
# 状态机
# --------------------------------------------------------------------------- #
def test_full_lifecycle(api):
    no = api.create_ok()["booking_no"]
    for action, expected in (
        ("confirm", "confirmed"),
        ("checkin", "checked_in"),
        ("checkout", "checked_out"),
    ):
        resp = api.action(no, action)
        assert resp.status_code == 200, "%s 失败：%s" % (action, resp.content[:200])
        assert resp.json()["status"] == expected


def _advance(api, no, steps):
    for step in steps:
        resp = api.action(no, step)
        assert resp.status_code == 200, "前置动作 %s 失败" % step


@pytest.mark.parametrize(
    "steps,action",
    [
        (["confirm"], "confirm"),
        ([], "checkin"),
        (["confirm"], "checkout"),
        (["confirm", "checkin", "checkout"], "cancel"),
        ([], "checkout"),
    ],
)
def test_invalid_state_transition(api, steps, action):
    no = api.create_ok()["booking_no"]
    _advance(api, no, steps)
    assert_error(api.action(no, action), 409, "INVALID_STATE_TRANSITION")


def test_action_on_unknown_booking(api):
    assert_error(api.action("BK-9999", "confirm"), 404, "BOOKING_NOT_FOUND")


def test_cancel_unknown_booking(api):
    assert_error(api.action("BK-9999", "cancel"), 404, "BOOKING_NOT_FOUND")


def test_cancel_pending_frees_dates(api):
    created = api.create_ok(check_in_date=WEEKDAY, nights=2)
    _advance(api, created["booking_no"], ["cancel"])
    resp = api.create(check_in_date=WEEKDAY, nights=2)
    assert resp.status_code == 201, "取消后同区间应可重新预订"


def test_cancel_twice_conflict(api):
    """已取消单不能再次取消。"""
    no = api.create_ok()["booking_no"]
    _advance(api, no, ["cancel"])
    assert_error(api.action(no, "cancel"), 409, "INVALID_STATE_TRANSITION")


# --------------------------------------------------------------------------- #
# 列表
# --------------------------------------------------------------------------- #
def test_list_returns_all_with_count(api):
    api.create_ok(campsite_code="T-01", check_in_date=WEEKDAY)
    api.create_ok(campsite_code="T-02", check_in_date=WEEKDAY)
    resp = api.list()
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 2
    assert [item["booking_no"] for item in data["results"]] == ["BK-0001", "BK-0002"]


@pytest.mark.parametrize("status,expected", [("pending", 1), ("confirmed", 1), ("checked_in", 0)])
def test_list_status_filter(api, status, expected):
    first = api.create_ok(campsite_code="T-01", check_in_date=WEEKDAY)
    api.create_ok(campsite_code="T-02", check_in_date=WEEKDAY)
    api.action(first["booking_no"], "confirm")
    data = api.list("status=" + status).json()
    assert data["count"] == expected
    for item in data["results"]:
        assert item["status"] == status


def test_list_item_carries_amounts(api):
    api.create_ok(campsite_code="T-01", check_in_date=WEEKDAY)
    item = api.list().json()["results"][0]
    assert_amounts(item, subtotal="240.00", status="pending", nights=2)
