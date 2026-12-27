"""工程自带的最小自测（`python3 manage.py test camp`）。

只覆盖 R1 基线语义：种子规模、营位列表、建单金额、状态流转、区间冲突、错误信封。
变更前后的金额断言一律取「不含周末、不含附加费」的工作日入住，因此两版工程都应通过。
"""
import json

from django.core.management import call_command
from django.test import TestCase

from camp.models import Booking, Campsite

BASE = "/api/camp/bookings/"
TUESDAY = "2027-03-02"  # 2027-03-02 是周二，两晚不含周五/周六


def body(**overrides):
    data = {
        "campsite_code": "T-01",
        "guest_name": "顾清和",
        "contact_phone": "13700000001",
        "check_in_date": TUESDAY,
        "nights": 2,
        "guests": 2,
    }
    data.update(overrides)
    return data


class SeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_seed_counts(self):
        self.assertEqual(Campsite.objects.count(), 11)
        self.assertEqual(Campsite.objects.filter(status="open").count(), 10)
        self.assertEqual(Booking.objects.count(), 50)

    def test_seed_status_distribution(self):
        for status in ("pending", "confirmed", "checked_in", "checked_out", "cancelled"):
            self.assertEqual(Booking.objects.filter(status=status).count(), 10)


class ApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_campsite_list(self):
        resp = self.client.get("/api/camp/campsites/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["count"], 11)
        zones = sorted({item["zone"] for item in data["results"]})
        self.assertEqual(zones, ["cabin", "rv", "tent"])

    def test_create_booking_weekday_subtotal(self):
        resp = self.client.post(
            BASE, data=json.dumps(body()), content_type="application/json"
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertEqual(data["subtotal"], "240.00")  # 120.00 × 2 晚，周二入住不含周末
        self.assertEqual(data["status"], "pending")
        self.assertTrue(data["booking_no"].startswith("BK-"))

    def test_lifecycle(self):
        created = self.client.post(
            BASE, data=json.dumps(body()), content_type="application/json"
        ).json()
        no = created["booking_no"]
        for action, expected in (
            ("confirm", "confirmed"),
            ("checkin", "checked_in"),
            ("checkout", "checked_out"),
        ):
            resp = self.client.post("%s%s/%s/" % (BASE, no, action), data="{}",
                                    content_type="application/json")
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.json()["status"], expected)

    def test_overlap_conflict(self):
        payload = body()
        self.client.post(BASE, data=json.dumps(payload), content_type="application/json")
        resp = self.client.post(BASE, data=json.dumps(payload), content_type="application/json")
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["error"]["code"], "CAMPSITE_BOOKED")

    def test_missing_field_envelope(self):
        payload = body()
        payload.pop("contact_phone")
        resp = self.client.post(BASE, data=json.dumps(payload), content_type="application/json")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"]["code"], "MISSING_FIELD")
        self.assertTrue(resp.json()["error"]["message"])
