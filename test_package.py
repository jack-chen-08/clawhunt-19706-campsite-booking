# -*- coding: utf-8 -*-
"""test_package.py · 客户验收自检（纯包结构检查，可 `pytest test_package.py -q` 直接跑）。

只查「交付包是否齐件、夹具是否自洽、四态期望是否记录在案」，不跑 185 条业务验收
（业务验收见 `scripts/run_verifier.py`；一键全量复跑见 `scripts/run_evidence.py`）。
"""
import hashlib
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "verifier" / "oracle"))

R2_ITEMS = ["R2-1", "R2-2", "R2-3", "R2-4", "R2-5"]


def test_required_paths_exist():
    for rel in ["task/TASK.md", "starter/manage.py", "solution/manage.py",
                "solution/CHANGES.md", "verifier/DESIGN.md", "verifier/run_verifier.py",
                "verifier/hidden/bookings_fixture.json", "verifier/oracle/oracle_cases.py",
                "verifier/oracle/run_oracle.py", "docs/RUBRIC.md", "docs/BLOCKING_CRITERIA.md",
                "docs/SOURCES_AND_LICENSES.md", "docs/VERIFIER_REVIEW.md",
                "evidence/INDEX.md", "scripts/run_evidence.py", "README.md", "RUN_LOG.md"]:
        assert (BASE / rel).exists(), "缺件: " + rel


def test_starter_has_tests_and_seed():
    starter = BASE / "starter"
    assert (starter / "camp" / "tests.py").exists(), "starter 缺自带既有测试"
    seed = starter / "camp" / "management" / "commands" / "seed_demo.py"
    assert seed.exists(), "starter 缺 seed_demo 合成数据命令"
    files = [p for p in starter.rglob("*") if p.is_file() and "__pycache__" not in str(p)]
    assert len(files) >= 20, "starter 文件数偏少: %d" % len(files)


def test_solution_changes_covers_r2_items():
    text = (BASE / "solution" / "CHANGES.md").read_text(encoding="utf-8")
    for item in R2_ITEMS:
        assert item in text, "CHANGES.md 缺修复点条目 %s" % item


def test_mutants_at_least_two_and_documented():
    muts = [p for p in (BASE / "verifier" / "mutations").iterdir() if p.is_dir()]
    assert len(muts) >= 2, "变异体少于 2 个"
    for m in muts:
        assert (m / "MUTANT.md").exists(), "变异体 %s 缺 MUTANT.md" % m.name
    summary = BASE / "verifier" / "mutations" / "mutants_summary.json"
    assert summary.exists(), "缺 mutants_summary.json"
    data = json.loads(summary.read_text(encoding="utf-8"))
    assert data.get("all_caught") is True, "变异体汇总不是全被抓: %s" % data.get("all_caught")
    assert len(data.get("mutants", [])) >= 2


def test_variant_equivalent_exists():
    alt = BASE / "verifier" / "variant" / "alt_1"
    assert (alt / "manage.py").exists(), "缺等价实现 alt_1"
    assert (alt / "VARIANT.md").exists() or (BASE / "verifier" / "variant" / "README.md").exists()


def test_hidden_fixture_matches_oracle():
    from oracle_cases import build_fixture
    on_disk = json.loads((BASE / "verifier" / "hidden" / "bookings_fixture.json")
                         .read_text(encoding="utf-8"))
    fresh = build_fixture()
    assert on_disk == fresh, "落盘夹具与 oracle 现算不一致（夹具被手改？）"
    assert on_disk["case_count"] == 17


def test_evidence_index_has_rows():
    lines = (BASE / "evidence" / "INDEX.md").read_text(encoding="utf-8").splitlines()
    rows = [ln for ln in lines if ln.count("|") >= 4 and "---" not in ln]
    assert len(rows) >= 4, "evidence/INDEX.md 表行不足: %d" % len(rows)


def test_baseline_evidence_present():
    ev = BASE / "evidence"
    names = [p.name for p in ev.iterdir()]
    assert any("initial" in n for n in names), "缺初始态基线证据"
    assert any("empty" in n for n in names), "缺空提交基线证据"
    assert any("reference" in n for n in names), "缺参考解基线证据"


def test_matrix_json_all_ok():
    data = json.loads((BASE / "verification-artifacts" / "matrix.json").read_text(encoding="utf-8"))
    assert data["all_ok"] is True
    cases = {c["case"]: c for c in data["cases"]}
    assert cases["reference"]["ok"] and cases["initial"]["ok"]
    assert cases["equivalent_1"]["ok"]
    assert sum(1 for k in cases if k.startswith("semi_")) >= 2


def test_readme_declares_trial_and_limits():
    text = (BASE / "README.md").read_text(encoding="utf-8")
    assert re.search(r"模型试做", text), "README 缺「模型试做」声明"
    assert re.search(r"已知边界", text), "README 缺「已知边界」声明"


def test_manifest_tracks_all_sources():
    mf = BASE / "evidence" / "12_manifest_sha256.txt"
    assert mf.exists()
    lines = [ln for ln in mf.read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.startswith("#") and not ln.startswith("---")]
    assert len(lines) >= 100, "指纹清单行数偏少: %d" % len(lines)
    for ln in lines[:5]:
        parts = ln.split()
        assert len(parts) == 3 and len(parts[0]) == 64 and hashlib.sha256(b"x").hexdigest() != parts[0]
