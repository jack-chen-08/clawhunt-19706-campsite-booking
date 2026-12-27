#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_matrix.py · 四态判定表：initial / reference / 等价 / 半成品变异体 / 规避版。

用法：cd 交付_19706 && python3 scripts/run_matrix.py
结果写 verification-artifacts/matrix.json（all_ok=True 即全表符合预期）。

判定口径：
  should_pass  → failed == 0 且 exit == 0
  should_fail  → failed > 0  且 exit != 0
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RUNNER = BASE / "verifier" / "run_verifier.py"
TAIL = re.compile(r"VERIFIER: (\d+) passed, (\d+) failed, (\d+) error, exit=(-?\d+)")

CASES = [
    ("initial", "starter", "should_fail"),
    ("reference", "solution", "should_pass"),
    ("equivalent_1", "verifier/variant/alt_1", "should_pass"),
    ("semi_1", "verifier/mutations/m1_surcharge_rounds_total", "should_fail"),
    ("semi_2", "verifier/mutations/m2_discount_base_excludes_weekend", "should_fail"),
    ("semi_3", "verifier/mutations/m3_cabin_allows_pets", "should_fail"),
    ("semi_4", "verifier/mutations/m4_cancel_fee_charged_for_pending", "should_fail"),
    ("bypass_1", "verifier/variant/bypass_1", "should_fail"),
]


def run(target):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([sys.executable, str(RUNNER), target], cwd=str(BASE), env=env,
                          capture_output=True, text=True, timeout=1800)
    out = (proc.stdout or "") + (proc.stderr or "")
    m = TAIL.search(out)
    if not m:
        raise SystemExit("无法解析 run_verifier 输出（fail-closed）：%r" % out[-400:])
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))


def main():
    rows = []
    ok = True
    for name, target, expect in CASES:
        passed, failed, errors, code = run(target)
        good = (code == 0 and failed == 0 and errors == 0) if expect == "should_pass" \
            else (code != 0 and (failed > 0 or errors > 0))
        ok = ok and good
        rows.append({"case": name, "target": target, "passed": passed, "failed": failed,
                     "errors": errors, "exit": code, "expect": expect, "ok": good})
        print("%-13s %-52s %4d passed %4d failed %2d error exit=%-3d expect=%-12s %s"
              % (name, target, passed, failed, errors, code, expect, "OK" if good else "MISMATCH"))
    out = BASE / "verification-artifacts" / "matrix.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"all_ok": ok, "cases": rows}, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print("all_ok =", ok, "->", out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
