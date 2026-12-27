#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_verifier.py · 用本包 verifier/ 对某个目标工程目录跑验收（只走 HTTP 与迁移自省）。

用法：
    python3 verifier/run_verifier.py solution
    python3 verifier/run_verifier.py verifier/mutations/m1_surcharge_rounds_total
    TARGET=solution python3 verifier/run_verifier.py

目标目录必须是「承载 manage.py 的 Django 工程」；verifier 在该目录下以
`python3 -m pytest <verifier 绝对路径> -q` 运行（cwd=目标目录）。
输出最后一行固定为：VERIFIER: <passed> passed, <failed> failed, <errors> error, exit=<code>
"""
import os
import re
import subprocess
import sys
from pathlib import Path

VER = Path(__file__).resolve().parent
BASE = VER.parent


def resolve_target():
    raw = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("TARGET", "")
    if not raw:
        raise SystemExit("用法: run_verifier.py <目标目录>（或 TARGET=...）")
    p = Path(raw)
    if not p.is_absolute():
        p = (BASE / raw) if (BASE / raw).exists() else (Path.cwd() / raw)
    return p.resolve()


def parse_counts(text):
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    tail = lines[-1] if lines else ""
    p = re.search(r"(\d+) passed", tail)
    f = re.search(r"(\d+) failed", tail)
    e = re.search(r"(\d+) error", tail)
    return (int(p.group(1)) if p else 0, int(f.group(1)) if f else 0,
            int(e.group(1)) if e else 0, tail)


def main():
    target = resolve_target()
    if not (target / "manage.py").exists():
        print("VERIFIER: 0 passed, 0 failed, 1 error, exit=2  (目标目录无 manage.py: %s)" % target)
        return 2
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(target)
    env["DJANGO_SETTINGS_MODULE"] = "campdesk.settings"
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(VER), "-q", "-p", "no:cacheprovider"],
        cwd=str(target), env=env, capture_output=True, text=True, timeout=900)
    out = (proc.stdout or "") + (proc.stderr or "")
    passed, failed, errors, tail = parse_counts(out)
    print(out.rstrip("\n"))
    print("VERIFIER: %d passed, %d failed, %d error, exit=%d" % (passed, failed, errors, proc.returncode))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
