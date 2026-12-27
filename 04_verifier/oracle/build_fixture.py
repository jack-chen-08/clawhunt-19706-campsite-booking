#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_fixture.py · 用独立 oracle 现算 → 落盘 verifier/hidden/bookings_fixture.json。"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from oracle_cases import build_fixture  # noqa: E402

OUT = HERE.parent / "hidden" / "bookings_fixture.json"


def main():
    data = build_fixture()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("written:", OUT, "cases:", data["case_count"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
