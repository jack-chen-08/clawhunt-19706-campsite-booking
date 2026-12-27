# docs/VERIFIER_REVIEW · 验收测试独立性复核（自审记录）

复核人：沈确（出稿方 / default）　复核日期：2026-12-27
对象：`verifier/`（185 条断言 + 17 条隐藏夹具 + 4 条变异体 + 2 个变体）

## 1. 独立性：四道互证

| 互证 | 做法 | 实测证据 |
| --- | --- | --- |
| ① 观察面只有 HTTP 与自省 | 185 条里没有一处 `from camp.pricing …` / `import camp.xxx`（除 `apps.get_model` 取模型类铺夹具） | 本次逐条复核 4 个 test 模块的 import，仅 `vlib` / `django` / `pytest` |
| ② 两套算法互算 | `verifier/oracle/oracle_cases.py` 用 `fractions` + 整数分量除法重算 `ROUND_HALF_UP`，**不用 Decimal**；候选侧是 Decimal | `oracle` 17/17 对 `solution`，0/17 对 `starter` |
| ③ 夹具不可手改 | `hidden/check_fixture.py` 要求落盘 JSON 与 oracle 现算**逐字节一致** | `evidence/09_fixture_check.txt` → `FIXTURE OK: 17 cases` |
| ④ 干净副本可复跑 | 复制到 `/tmp` 新目录（不含 evidence）重跑 verifier + oracle | `evidence/13_clean_clone.txt` → 185 passed + 17 passed |

## 2. 假阳性（等价实现必须全过）

- `verifier/variant/alt_1` = `solution` + `ALT_IMPLEMENTATION.diff`（换一种写法算同一口径）。
- 实测 `185 passed`、oracle `17/17` —— **假阳性 0**（见 `evidence/04_variant_alt_1.txt`、`evidence/08_oracle_alt_1.txt`）。

## 3. 假阴性（变异体必须被抓）

| 变异体 | 单点改动 | 被抓 | 失败条数 | 最小捕获用例 |
| --- | --- | --- | --- | --- |
| m1_surcharge_rounds_total | 周末加价整段 ×25% | 是 | 5 | `test_weekend_surcharge_per_night_rounding` |
| m2_discount_base_excludes_weekend | 折扣基数不含周末加价 | 是 | 22 | `test_discount_base_includes_weekend_surcharge` |
| m3_cabin_allows_pets | 关掉木屋禁宠 | 是 | 3 | `test_cabin_rejects_pets` |
| m4_cancel_fee_charged_for_pending | 待确认取消也收 20% | 是 | 2 | `test_cancellation_fee_zero_for_pending_booking` |

`mutants_summary.json` → `all_caught: true`（`evidence/07_matrix.txt` → `all_ok = True`）。

## 4. 规避测试（过拟合可见用例必须被抓）

- `verifier/variant/bypass_1`：`check_in_date.month != 3` 就退回 R1 口径（可见用例日期集中在 2027-03）。
- 可见侧：15 failed（2027-04 的用例 + 隐藏夹具 17 条全挂）；oracle：`2/17`。
- 结论：**单靠可见用例 168 条抓不住这类「月份硬编码」**，是后来加的隐藏夹具 + oracle 把它拦住的；
  这条已写进 DESIGN.md（可见/隐藏日期刻意错开）。

## 5. 遗留风险（如实记）

1. **种子日期与月份耦合**：隐藏夹具用 2027-04 / 2027-07，若有人把「只对 4 月/7 月真计费」也硬编码，
   本轮抓不住；下一版可把夹具日期做成随机月份 + 由 oracle 现算期望（工具已支持，`build_fixture` 换 CASES 即可）。
2. **并发**：只验顺序语义的 409 冲突，不验并发事务。
3. **PostgreSQL**：只跑 sqlite 内存库；`DATABASE_URL` 切换仅文档说明，未在 PG 上实测（本次环境无 PG 实例）。
4. **`baseline 61` 里 3 条语义中性用例**在 starter 上本就通过（`test_cabin_zero_pets_allowed`、
   两条列表/营位未变断言）——初始态 64 passed 由 61 + 3 组成，属预期，不是判据松。

## 6. 结论

四项互证齐、假阳性 0、假阴性 4/4、规避版被抓、干净副本可复跑 → **验收侧可以交付**；
遗留风险 1 已在 DESIGN 与本节写明，不影响本单判分。
