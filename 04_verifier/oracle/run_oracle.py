#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_oracle.py · 独立 oracle 实跑：把隐藏夹具逐条打到目标工程的 HTTP 接口上比对。

不改候选工程任何代码、不 import 候选的内部模块（只借 Django 的 test client 与
`apps.get_model` 建 11 个营位底座）。目标目录由参数或 TARGET 环境变量给出。

输出最后一行：ORACLE: <passed> passed, <failed> failed, exit=<code>
"""
import json
import os
import sys
from pathlib import Path

VER = Path(__file__).resolve().parent.parent  # verifier/
BASE = VER.parent
FIXTURE = VER / "hidden" / "bookings_fixture.json"


def resolve_target():
    raw = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("TARGET", "")
    if not raw:
        raise SystemExit("用法: run_oracle.py <目标目录>（或 TARGET=...）")
    p = Path(raw)
    if not p.is_absolute():
        p = (BASE / raw) if (BASE / raw).exists() else (Path.cwd() / raw)
    return p.resolve()


def main():
    target = resolve_target()
    if not (target / "manage.py").exists():
        print("ORACLE: 0 passed, 0 failed, exit=2  (目标目录无 manage.py)")
        return 2
    os.chdir(str(target))
    sys.path.insert(0, str(target))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "campdesk.settings")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

    import django
    from django.apps import apps
    from django.test import Client
    from django.test.utils import setup_databases, setup_test_environment, teardown_databases
    from django.db import connections

    django.setup()
    setup_test_environment()
    old_config = setup_databases(verbosity=0, interactive=False)
    passed = failed = 0
    try:
        Campsite = apps.get_model("camp", "Campsite")
        from decimal import Decimal
        seed = [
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
        cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]
        client = Client()
        Booking = apps.get_model("camp", "Booking")
        for case in cases:
            Booking.objects.all().delete()
            Campsite.objects.all().delete()
            for code, name, zone, max_guests, fee, status in seed:
                Campsite.objects.create(code=code, name=name, zone=zone, max_guests=max_guests,
                                        nightly_fee=Decimal(fee), status=status)
            payload = {
                "campsite_code": case["campsite_code"],
                "guest_name": "隐藏夹具",
                "contact_phone": "13800000000",
                "check_in_date": case["check_in_date"],
                "nights": case["nights"],
                "guests": case["guests"],
                "pets": case["pets"],
                "source": case["source"],
            }
            exp = case["expected"]
            tag = "%s %s %dn %dp" % (case["campsite_code"], case["check_in_date"],
                                     case["nights"], case["pets"])
            if "error_code" in exp:
                # 校验口径（非金额）：必须拒绝并给出指定错误码
                try:
                    resp = client.post("/api/camp/bookings/", data=json.dumps(payload),
                                       content_type="application/json")
                    if resp.status_code != 400:
                        raise AssertionError("期望 400 %s，实得 HTTP %s"
                                             % (exp["error_code"], resp.status_code))
                    body = resp.json()
                    code = (body.get("error") or {}).get("code")
                    if code != exp["error_code"]:
                        raise AssertionError("错误码期望 %s 实得 %s" % (exp["error_code"], code))
                    passed += 1
                except Exception as exc:  # noqa: BLE001
                    failed += 1
                    print("FAIL %s :: %s" % (tag, exc))
                continue
            try:
                resp = client.post("/api/camp/bookings/", data=json.dumps(payload),
                                   content_type="application/json")
                if resp.status_code != 201:
                    raise AssertionError("建单 HTTP %s" % resp.status_code)
                data = resp.json()
                for key in ("weekend_nights", "subtotal", "discount_amount", "pet_fee",
                            "cleaning_fee", "total"):
                    if data.get(key) != exp[key]:
                        raise AssertionError("%s: 期望 %s 实得 %s" % (key, exp[key], data.get(key)))
                if data.get("cancellation_fee") != "0.00":
                    raise AssertionError("建单 cancellation_fee 期望 0.00 实得 %s"
                                         % data.get("cancellation_fee"))
                flow = case.get("cancel_flow")
                if flow:
                    no = data["booking_no"]
                    if flow == "confirmed":
                        r = client.post("/api/camp/bookings/%s/confirm/" % no, data="{}",
                                        content_type="application/json")
                        assert r.status_code == 200, "confirm HTTP %s" % r.status_code
                    r = client.post("/api/camp/bookings/%s/cancel/" % no, data="{}",
                                    content_type="application/json")
                    assert r.status_code == 200, "cancel HTTP %s" % r.status_code
                    after = client.get("/api/camp/bookings/%s/" % no).json()
                    want = exp["cancellation_fee_after_cancel"]
                    if after.get("cancellation_fee") != want:
                        raise AssertionError("cancellation_fee 期望 %s 实得 %s"
                                             % (want, after.get("cancellation_fee")))
                passed += 1
                print("  ok   %s" % tag)
            except Exception as exc:  # noqa: BLE001
                failed += 1
                print("  FAIL %s :: %s" % (tag, exc))
    finally:
        try:
            teardown_databases(old_config, verbosity=0)
        finally:
            connections.close_all()
    print("ORACLE: %d passed, %d failed, exit=%d" % (passed, failed, 0 if failed == 0 else 1))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
