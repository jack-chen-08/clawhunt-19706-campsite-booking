#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_evidence.py · 一键复跑全部基线证据（只用 Python 3 标准库）。

跑完在 evidence/ 下落盘：
  01_initial_starter.txt        初始态（starter）verifier 原始输出 —— 应 NOT RESOLVED
  02_reference_solution.txt     参考解（solution）—— 应 185/185
  03_empty_submission.txt       空提交 —— 应 0 分
  04_variant_alt_1.txt          等价实现 —— 应 185/185（假阳性=0）
  05_mutant_<name>.txt          4 条变异体 —— 每条都应被 verifier 抓到
  06_bypass_1.txt               规避版（过拟合 2027-03）—— 应被抓
  07_matrix.txt                 四态判定表（scripts/run_matrix.py 原始输出）
  08_oracle_<label>.txt         独立 oracle 对 5 类目标的原始输出
  09_fixture_check.txt          隐藏夹具与 oracle 现算一致性
  10_score_table.txt + score_table.json   打分表
  11_sizes.txt                  包体量与文件数
  12_manifest_sha256.txt        全包逐文件 sha256
  13_clean_clone.txt            在 /tmp 干净副本上复跑 reference + oracle（防「只有本机 cwd 能跑」）

用法：python3 scripts/run_evidence.py   （exit 0 = 全部符合预期）
"""
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
VER = BASE / "verifier"
EV = BASE / "evidence"
TAIL = re.compile(r"VERIFIER: (\d+) passed, (\d+) failed, (\d+) error, exit=(-?\d+)")
OTAIL = re.compile(r"ORACLE: (\d+) passed, (\d+) failed, exit=(-?\d+)")


def stamp():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def sh(args, cwd=BASE):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([sys.executable] + [str(a) for a in args], cwd=str(cwd), env=env,
                          capture_output=True, text=True, timeout=1800)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def write_ev(name, cmd, body, code):
    text = "# date: %s\n# cmd : %s\n---\n%s\n--- exit: %s\n" % (stamp(), cmd, body.rstrip("\n"), code)
    (EV / name).write_text(text, encoding="utf-8")
    print("[ev] %-32s exit=%s" % (name, code))


def main():
    EV.mkdir(parents=True, exist_ok=True)
    bad = []

    # 空提交夹具（只有一个说明文件，没有任何实现）
    empty = EV / "_empty_submission"
    empty.mkdir(parents=True, exist_ok=True)
    (empty / "README.md").write_text(
        "# 空提交夹具\n\n空提交 = 客户什么都没交（此目录只有一个 README，无 manage.py、无工程）。\n"
        "判据：verifier 跑不起来 → 0 分（见 evidence/03_empty_submission.txt）。\n", encoding="utf-8")

    # 1) 六类 verifier 基线
    targets = [
        ("01_initial_starter.txt", "starter", "should_fail"),
        ("02_reference_solution.txt", "solution", "should_pass"),
        ("04_variant_alt_1.txt", "verifier/variant/alt_1", "should_pass"),
        ("06_bypass_1.txt", "verifier/variant/bypass_1", "should_fail"),
    ]
    for name, target, expect in targets:
        code, out = sh([VER / "run_verifier.py", target])
        m = TAIL.search(out)
        ok = bool(m) and ((code == 0 and int(m.group(2)) == 0) if expect == "should_pass"
                          else (code != 0 and int(m.group(2)) > 0))
        if not ok:
            bad.append("%s 不符预期" % name)
        write_ev(name, "python3 verifier/run_verifier.py %s" % target, out, code)

    mutants = sorted(p.name for p in (VER / "mutations").iterdir() if p.is_dir())
    mut_rows = []
    for i, name in enumerate(mutants, 1):
        code, out = sh([VER / "run_verifier.py", "verifier/mutations/" + name])
        m = TAIL.search(out)
        caught = bool(m) and code != 0 and int(m.group(2)) > 0
        if not caught:
            bad.append("变异体 %s 没被 verifier 抓到" % name)
        failing = re.findall(r"^FAILED \S*?(test_[a-z0-9_]+\.py::\S+)", out, re.M)
        mut_rows.append({"name": name, "caught": caught,
                         "failed": int(m.group(2)) if m else -1,
                         "first_failing_tests": failing[:5]})
        write_ev("05_mutant_%s.txt" % name, "python3 verifier/run_verifier.py verifier/mutations/%s" % name,
                 out, code)
    (VER / "mutations" / "mutants_summary.json").write_text(
        json.dumps({"mutants": mut_rows, "all_caught": all(r["caught"] for r in mut_rows)},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (VER / "mutations" / "mutants.json").write_text(
        json.dumps({"count": len(mut_rows), "names": [r["name"] for r in mut_rows]},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("[ev] mutants_summary.json  all_caught=%s" % all(r["caught"] for r in mut_rows))

    # 2) 空提交
    code, out = sh([VER / "run_verifier.py", "evidence/_empty_submission"])
    write_ev("03_empty_submission.txt",
             "python3 verifier/run_verifier.py evidence/_empty_submission", out, code)

    # 3) 判定表
    code, out = sh([BASE / "scripts" / "run_matrix.py"])
    write_ev("07_matrix.txt", "python3 scripts/run_matrix.py", out, code)
    if code != 0:
        bad.append("run_matrix 没全绿")

    # 4) 独立 oracle
    oracle_targets = [
        ("reference", "solution", 17),
        ("initial", "starter", 0),
        ("alt_1", "verifier/variant/alt_1", 17),
        ("bypass_1", "verifier/variant/bypass_1", -1),
    ] + [("mutant_" + n, "verifier/mutations/" + n, -1) for n in mutants]
    for label, target, want in oracle_targets:
        code, out = sh([VER / "oracle" / "run_oracle.py", target])
        m = OTAIL.search(out)
        got = int(m.group(1)) if m else -1
        if want >= 0 and got != want:
            bad.append("oracle %s 通过数 %d ≠ 期望 %d" % (label, got, want))
        if want == -1 and code == 0:
            bad.append("oracle 没抓到 %s" % label)
        write_ev("08_oracle_%s.txt" % label, "python3 verifier/oracle/run_oracle.py %s" % target, out, code)

    # 5) 夹具一致性
    code, out = sh([VER / "hidden" / "check_fixture.py"])
    write_ev("09_fixture_check.txt", "python3 verifier/hidden/check_fixture.py", out, code)
    if code != 0:
        bad.append("隐藏夹具与 oracle 现算不一致")

    # 6) 打分表
    code, out = sh([BASE / "scripts" / "score.py", "--json", "evidence/score_table.json"])
    write_ev("10_score_table.txt", "python3 scripts/score.py --json evidence/score_table.json", out, code)

    # 7) 干净克隆复跑
    tmp = Path(tempfile.mkdtemp(prefix="delivery19706_clone_"))
    try:
        clone = tmp / "clone"
        shutil.copytree(BASE, clone, ignore=shutil.ignore_patterns(
            "__pycache__", "*.pyc", ".pytest_cache", ".git", "evidence"))
        (clone / "evidence").mkdir(exist_ok=True)
        c1, o1 = sh([clone / "verifier" / "run_verifier.py", "solution"], cwd=clone)
        c2, o2 = sh([clone / "verifier" / "oracle" / "run_oracle.py", "solution"], cwd=clone)
        body = "clone dir: %s\n\n## verifier(solution)\n%s\n## oracle(solution)\n%s" % (clone, o1.strip(), o2.strip())
        write_ev("13_clean_clone.txt", "干净副本（无 evidence）复跑 solution：verifier + oracle", body,
                 c1 or c2)
        m = TAIL.search(o1)
        if not m or int(m.group(2)) != 0 or int(m.group(1)) != 185:
            bad.append("干净副本 verifier(solution) 非 185/185")
        mo = OTAIL.search(o2)
        if not mo or int(mo.group(1)) != 17:
            bad.append("干净副本 oracle(solution) 非 17/17")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 8) 体量与指纹
    files = []
    for dp, dn, fn in os.walk(BASE):
        dn[:] = [d for d in dn if d not in ("__pycache__", ".pytest_cache", ".git")]
        for f in fn:
            if f.endswith(".pyc"):
                continue
            p = Path(dp) / f
            rel = str(p.relative_to(BASE))
            if rel.startswith("evidence" + os.sep):
                continue
            files.append((rel, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()))
    files.sort()
    total_bytes = sum(s for _, s, _ in files)
    write_ev("11_sizes.txt", "包体量统计（不含 evidence/）",
             "files: %d\ntotal_bytes: %d\ntotal_mb: %.2f" % (len(files), total_bytes, total_bytes / 1048576.0),
             0)
    write_ev("12_manifest_sha256.txt", "逐文件 sha256（不含 evidence/）",
             "\n".join("%s  %s  %d" % (h, r, s) for r, s, h in files), 0)

    print("\n== 全部符合预期 ==" if not bad else "\n== 不合规: " + "；".join(bad))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
