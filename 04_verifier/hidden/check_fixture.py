#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_fixture.py · 校验落盘夹具与 oracle 现算结果逐字节一致（防夹具被手改）。"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "oracle"))

from oracle_cases import build_fixture  # noqa: E402

FIXTURE = HERE / "bookings_fixture.json"


def main():
    fresh = json.dumps(build_fixture(), ensure_ascii=False, indent=2) + "\n"
    if not FIXTURE.exists():
        print("MISSING:", FIXTURE)
        return 2
    on_disk = FIXTURE.read_text(encoding="utf-8")
    if on_disk != fresh:
        print("MISMATCH: 落盘夹具与 oracle 现算不一致（夹具被改过？）")
        return 1
    print("FIXTURE OK: %d cases 与 oracle 现算逐字节一致" % json.loads(on_disk)["case_count"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
