"""验收测试用的小工具：只通过 HTTP 打交道。

放在独立模块而不是 conftest 里，是为了让各个 test_*.py 可以显式 `from vlib import ...`，
不必依赖 conftest 的隐式导入。
"""
import json

BOOKINGS = "/api/camp/bookings/"
CAMPSITES = "/api/camp/campsites/"
SUMMARY = "/api/camp/summary/"

DEFAULT_PAYLOAD = {
    "campsite_code": "T-01",
    "guest_name": "顾清和",
    "contact_phone": "13700000001",
    "check_in_date": "2027-03-02",  # 周二，不含周五/周六
    "nights": 2,
    "guests": 2,
}


def booking_payload(**overrides):
    """基准 payload（T-01 / 2027-03-02 周二 / 2 晚 / 2 人），按需覆盖字段。"""
    data = dict(DEFAULT_PAYLOAD)
    data.update(overrides)
    return data


def error_code(resp):
    """取错误信封里的 error.code；信封结构不对时返回 <...> 便于定位。"""
    try:
        body = resp.json()
    except (ValueError, UnicodeDecodeError):
        return "<非 JSON 响应: %s>" % resp.content[:80]
    if not isinstance(body, dict) or not isinstance(body.get("error"), dict):
        return "<缺少 error 信封: %s>" % body
    return body["error"].get("code")


def assert_error(resp, status, code):
    """统一断言错误信封：状态码 + error.code + 非空 error.message。"""
    assert resp.status_code == status, "期望 %s，实得 %s" % (status, resp.status_code)
    body = resp.json()
    assert isinstance(body.get("error"), dict), "错误信封缺失：%s" % body
    assert body["error"].get("code") == code, "错误码实得 %s" % body["error"].get("code")
    assert body["error"].get("message"), "error.message 不应为空"


def assert_amounts(data, **expected):
    """逐项断言金额/计数字段；用 .get() 取值，缺字段时给出清晰的失败信息。"""
    for key, value in expected.items():
        assert key in data, "响应缺少字段 %s" % key
        assert data[key] == value, "字段 %s 期望 %s，实得 %s" % (key, value, data[key])


class Api(object):
    """薄封装：把 test client 的 JSON 调用收敛成几个方法。"""

    def __init__(self, client):
        self.client = client

    # ---- 底座 ---- #
    def post(self, url, payload=None):
        return self.client.post(
            url, data=json.dumps(payload if payload is not None else {}),
            content_type="application/json",
        )

    def get(self, url):
        return self.client.get(url)

    # ---- 营位 ---- #
    def campsites(self):
        return self.get(CAMPSITES)

    def campsite(self, code):
        return self.get(CAMPSITES + code + "/")

    # ---- 预订单 ---- #
    def create(self, **overrides):
        return self.post(BOOKINGS, booking_payload(**overrides))

    def detail(self, booking_no):
        return self.get(BOOKINGS + booking_no + "/")

    def action(self, booking_no, action):
        return self.post(BOOKINGS + booking_no + "/" + action + "/", {})

    def list(self, query=""):
        return self.get(BOOKINGS + ("?" + query if query else ""))

    def summary(self):
        return self.get(SUMMARY)

    # ---- 组合动作 ---- #
    def create_ok(self, **overrides):
        """建单并断言 201，返回 JSON。"""
        resp = self.create(**overrides)
        assert resp.status_code == 201, "建单失败：%s %s" % (resp.status_code, resp.content[:200])
        return resp.json()
