#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""score.py · 按 docs/RUBRIC.md 口径给一个目标打分（全机器维度，共 100）。

  A 断言分 80：185 条用例按模块加权（R 回归×1 / P 计费×2 / A 接口×2 / H 隐藏×1），
              逐条对错、无部分分；权重和 292，得分 = 80 × 通过权重 / 292
  B 独立 oracle 12：17 条隐藏夹具逐条比对，12 × 通过数 / 17
  C 交付完备 8：4 条变异体全被 verifier 抓到 4 分 + evidence/INDEX.md 表行≥3 得 2 分
              + docs 四件齐 2 分

用法：
    python3 scripts/score.py                      # 打全部 8 个参照目标
    python3 scripts/score.py --target solution    # 只打一个（目标目录）
    python3 scripts/score.py --json evidence/score_table.json
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
VER = BASE / "verifier"

MODULES = {  # 模块 → (代号, 权重, 用例总数)
    "test_r1_baseline.py": ("R", 1, 61),
    "test_cr2026_02_pricing.py": ("P", 2, 62),
    "test_cr2026_02_api.py": ("A", 2, 45),
    "test_hidden_fixture.py": ("H", 1, 17),
}
ASSERT_MAX, ORACLE_MAX, DELIVERY_MAX = 80, 12, 8
ORACLE_TOTAL = 17

TARGETS = [
    ("initial", "starter"),
    ("reference", "solution"),
    ("equivalent_1", "verifier/variant/alt_1"),
    ("semi_1", "verifier/mutations/m1_surcharge_rounds_total"),
    ("semi_2", "verifier/mutations/m2_discount_base_excludes_weekend"),
    ("semi_3", "verifier/mutations/m3_cabin_allows_pets"),
    ("semi_4", "verifier/mutations/m4_cancel_fee_charged_for_pending"),
    ("bypass_1", "verifier/variant/bypass_1"),
    ("empty_submission", "evidence/_empty_submission"),
]

TAIL = re.compile(r"VERIFIER: (\d+) passed, (\d+) failed, (\d+) error, exit=(-?\d+)")
ORACLE_TAIL = re.compile(r"ORACLE: (\d+) passed, (\d+) failed, exit=(-?\d+)")
FAILED = re.compile(r"^FAILED \S*?(test_[a-z0-9_]+\.py)::", re.M)


def run(args, cwd=BASE):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([sys.executable] + [str(a) for a in args], cwd=str(cwd), env=env,
                          capture_output=True, text=True, timeout=1800)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def delivery_points():
    """C 交付完备 8：变异体矩阵 all_ok(4) + INDEX 表行(2) + docs 四件(2)。"""
    pts, detail = 0, {}
    mj = BASE / "verification-artifacts" / "matrix.json"
    if mj.exists():
        data = json.loads(mj.read_text(encoding="utf-8"))
        semi = [c for c in data.get("cases", []) if c["case"].startswith("semi_")]
        if semi and all(c["ok"] for c in semi) and len(semi) >= 4:
            pts += 4
            detail["mutants"] = "4/4 被抓"
        else:
            detail["mutants"] = "不全"
    else:
        detail["mutants"] = "matrix.json 缺"
    idx = BASE / "evidence" / "INDEX.md"
    rows = 0
    if idx.exists():
        rows = sum(1 for ln in idx.read_text(encoding="utf-8").splitlines() if ln.count("|") >= 4)
    if rows >= 3:
        pts += 2
    detail["index_rows"] = rows
    docs = {k: (BASE / "docs" / k).exists() for k in
            ("RUBRIC.md", "BLOCKING_CRITERIA.md", "SOURCES_AND_LICENSES.md", "VERIFIER_REVIEW.md")}
    if all(docs.values()):
        pts += 2
    detail["docs"] = docs
    return pts, detail


def score_target(target):
    code, out = run([VER / "run_verifier.py", target])
    m = TAIL.search(out)
    if not m:
        c0, d0 = delivery_points()
        return {"target": target, "assert_score": 0.0, "oracle": "0/%d" % ORACLE_TOTAL,
                "oracle_score": 0.0, "delivery_score": c0, "delivery_detail": d0,
                "score": float(c0), "verifier_passed": 0, "verifier_failed": 0,
                "per_module": {}, "blocking": ["verifier 跑不起来（无 manage.py / 收集 error）"]}
    passed_total, failed_total = int(m.group(1)), int(m.group(2))
    failed_by_mod = {}
    for mod in FAILED.findall(out):
        failed_by_mod[mod] = failed_by_mod.get(mod, 0) + 1
    w_pass = 0
    per_mod = {}
    for mod, (tag, weight, total) in MODULES.items():
        passed = max(0, total - failed_by_mod.get(mod, 0))
        if passed_total == 0:
            passed = 0                      # 空提交 / 收集阶段 error：一条都不算过
        w_pass += weight * passed
        per_mod[tag] = {"passed": passed, "total": total, "weight": weight}
    a = ASSERT_MAX * w_pass / 292.0
    # oracle
    oc_code, oc_out = run([VER / "oracle" / "run_oracle.py", target])
    om = ORACLE_TAIL.search(oc_out)
    o_passed = int(om.group(1)) if om else 0
    b = ORACLE_MAX * o_passed / float(ORACLE_TOTAL)
    c, detail = delivery_points()
    total = round(a + b + c, 2)
    blocks = []
    if failed_total > 0 or passed_total == 0:
        blocks.append("verifier 断言未全过（%d passed / %d failed）" % (passed_total, failed_total))
    if o_passed < ORACLE_TOTAL:
        blocks.append("oracle 未全过（%d/%d）" % (o_passed, ORACLE_TOTAL))
    return {"target": target, "assert_score": round(a, 2), "oracle": "%d/%d" % (o_passed, ORACLE_TOTAL),
            "oracle_score": round(b, 2), "delivery_score": c, "delivery_detail": detail,
            "score": total, "verifier_passed": passed_total, "verifier_failed": failed_total,
            "per_module": per_mod, "blocking": blocks}


def main():
    args = sys.argv[1:]
    if "--target" in args:
        targets = [("single", args[args.index("--target") + 1])]
    else:
        targets = TARGETS
    rows = []
    for name, target in targets:
        row = score_target(target)
        row["case"] = name
        rows.append(row)
        print("%-16s %-52s %6.2f / 100  (%d passed / %d failed, oracle %s%s)"
              % (name, target, row["score"], row.get("verifier_passed", 0),
                 row.get("verifier_failed", 0), row.get("oracle", "-"),
                 "；BLOCK：" + "；".join(row["blocking"]) if row.get("blocking") else ""))
    if "--json" in args:
        out = BASE / args[args.index("--json") + 1]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"rubric": "docs/RUBRIC.md", "rows": rows},
                                  ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
