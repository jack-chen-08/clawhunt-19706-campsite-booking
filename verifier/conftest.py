"""验收测试的公共夹具。

约定：
  * 只在 `02_starter/` 或 `03_reference/` 目录下、用
    `python3 -m pytest ../04_verifier -q` 运行；
  * 全程只走 HTTP 接口（Django test client）与 `apps.get_model` 造数，
    不导入工程内部函数（`camp.pricing` / `camp.services` / `camp.views`）；
  * 每个用例独享一个事务，结束回滚。
"""
import os
import sys
from decimal import Decimal
from pathlib import Path

import pytest
from django.apps import apps

HERE = Path(__file__).resolve().parent


def _bootstrap_path():
    """把「承载 manage.py 的工程目录」压进 sys.path，兼容不经 `python -m` 的运行方式。"""
    for candidate in (Path.cwd(), HERE.parent):
        if (candidate / "manage.py").exists() and (candidate / "campdesk").is_dir():
            if str(candidate) not in sys.path:
                sys.path.insert(0, str(candidate))
            return candidate
    return Path.cwd()


_bootstrap_path()
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "campdesk.settings")
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

# 营位底表（与 02_starter/camp/management/commands/seed_demo.py 一致，11 个营位）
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


@pytest.fixture(autouse=True)
def sites(db):
    """每个用例前灌入 11 个营位（10 个可订 + 1 个维护中）。"""
    Campsite = apps.get_model("camp", "Campsite")
    created = {}
    for code, name, zone, max_guests, fee, status in CAMPSITES:
        created[code] = Campsite.objects.create(
            code=code,
            name=name,
            zone=zone,
            max_guests=max_guests,
            nightly_fee=Decimal(fee),
            status=status,
        )
    return created


@pytest.fixture
def api(client):
    """把 Django test client 与本书工具函数打包，避免各测试模块重复 import。"""
    from vlib import Api

    return Api(client)
