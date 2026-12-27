# -*- coding: utf-8 -*-
"""隐藏夹具验收：把 `verifier/oracle/` 独立算出来的期望表（17 条）逐条打接口核对。

- 期望值来源：`verifier/oracle/oracle_cases.py`（fractions 整数分量独立重算），
  落盘为 `verifier/hidden/bookings_fixture.json`；本文件只读 JSON，不 import oracle 与候选工程。
- 日期刻意避开可见用例集中的 2027-03（用 2027-04 / 2027-07），
  所以「只对可见用例月份做真计费」的规避实现会在这里被抓。
"""
import json
from pathlib import Path

import pytest

from vlib import BOOKINGS

FIXTURE = Path(__file__).resolve().parent / "hidden" / "bookings_fixture.json"
CASES = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]
AMOUNT_FIELDS = ("subtotal", "discount_amount", "pet_fee", "cleaning_fee", "total")


def _ids():
    return ["%s_%s_%dn_%dp" % (c["campsite_code"], c["check_in_date"], c["nights"], c["pets"])
            for c in CASES]


@pytest.mark.parametrize("case", CASES, ids=_ids())
def test_hidden_fixture_charges(api, case):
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
    resp = api.post(BOOKINGS, payload)
    exp = case["expected"]
    if "error_code" in exp:
        assert resp.status_code == 400, "应拒绝（400 %s），实得 HTTP %s" % (exp["error_code"],
                                                                     resp.status_code)
        body = resp.json()
        assert (body.get("error") or {}).get("code") == exp["error_code"], \
            "错误码期望 %s 实得 %s" % (exp["error_code"], body.get("error"))
        return
    assert resp.status_code == 201, "建单失败：%s %s" % (resp.status_code, resp.content[:200])
    data = resp.json()
    assert data.get("weekend_nights") == exp["weekend_nights"], \
        "weekend_nights 期望 %s 实得 %s" % (exp["weekend_nights"], data.get("weekend_nights"))
    for key in AMOUNT_FIELDS:
        assert data.get(key) == exp[key], "%s 期望 %s 实得 %s" % (key, exp[key], data.get(key))
    assert data.get("cancellation_fee") == exp["cancellation_fee_on_create"], \
        "建单时 cancellation_fee 必须为 0.00，实得 %s" % data.get("cancellation_fee")

    flow = case.get("cancel_flow")
    if flow:
        booking_no = data["booking_no"]
        if flow == "confirmed":
            r1 = api.action(booking_no, "confirm")
            assert r1.status_code == 200, "确认失败：%s" % r1.status_code
        r2 = api.action(booking_no, "cancel")
        assert r2.status_code == 200, "取消失败：%s" % r2.status_code
        after = api.detail(booking_no).json()
        assert after.get("cancellation_fee") == exp["cancellation_fee_after_cancel"], \
            "取消费期望 %s 实得 %s" % (exp["cancellation_fee_after_cancel"],
                                 after.get("cancellation_fee"))
