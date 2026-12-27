# docs/RUBRIC · 评分口径（满分 100，全部机器可算）

判分入口：`python3 scripts/score.py`（`--json evidence/score_table.json`）。
机器可算的只有下面 A / B / C 三块；**人工项 0 分**（本单不含主观分，见 `BLOCKING_CRITERIA.md`）。

## A 断言分 · 80

- 185 条用例按模块加权，**逐条对错、无部分分**：

| 模块 | 代号 | 权重 w | 用例数 | 权重和 |
| --- | --- | --- | --- | --- |
| `test_r1_baseline.py` | R | 1 | 61 | 61 |
| `test_cr2026_02_pricing.py` | P | 2 | 62 | 124 |
| `test_cr2026_02_api.py` | A | 2 | 45 | 90 |
| `test_hidden_fixture.py` | H | 1 | 17 | 17 |
| 合计 | | | 185 | 292 |

- `A = 80 × Σ(w × 该模块通过条数) / 292`
- 计费（P）与接口（A）权重更高：这两块才是 CR-2026-02 的变更主体；基线回归（R）是「别改坏」的守门，
  隐藏夹具（H）权重低是因为条数少、但一挂就直接触发 BLOCK（见下）。

## B 独立 oracle · 12

- `verifier/oracle/run_oracle.py` 的 17 条隐藏夹具逐条比对：`B = 12 × 通过数 / 17`。
- oracle 与候选实现**两套独立算法**（oracle 用 `fractions` 整数分量，候选侧是 Decimal），
  所以「两边同一个写法照抄同一个错」会在这里露出来。

## C 交付完备 · 8

| 项 | 分 | 机器判据 |
| --- | --- | --- |
| 4 条变异体全被 verifier 抓到 | 4 | `verification-artifacts/matrix.json` 里 `semi_*` 全 `ok=true` 且 ≥4 条 |
| `evidence/INDEX.md` 表行 ≥3 | 2 | 含 4 个以上 `\|` 的行数 |
| docs 四件齐 | 2 | `RUBRIC.md` / `BLOCKING_CRITERIA.md` / `SOURCES_AND_LICENSES.md` / `VERIFIER_REVIEW.md` 都在 |

C 是「交付物本身合规」的分，与候选代码无关；所以任何目标的 C 都拿满 8（初始工程 0 分也能拿 8，见打分表说明）。

## 参照目标打分表（实测，见 `evidence/10_score_table.txt`）

| 目标 | A 断言 | B oracle | C 完备 | 总分 | BLOCK |
| --- | --- | --- | --- | --- | --- |
| `reference`（参考解） | 80.00 | 12/17 | 8 | **100.00** | 无 |
| `equivalent_1`（等价实现） | 80.00 | 12/17 | 8 | **100.00** | 无 |
| `initial`（初始工程） | 见打分表（26.36） | 0/17 | 8 | **26.36** | 有 |
| `empty_submission`（空提交） | 0 | 0/17 | 8 | **8.00** | 有 |
| `semi_1..4`（变异体） | 见打分表 | 见打分表 | 8 | 见打分表 | 有 |
| `bypass_1`（规避版） | 见打分表（86.28） | 3/17 | 8 | **86.28** | 有 |

> 初始工程与违规提交的「C 8 分」是包体量合规分，不代表候选得通过验收；是否通过只看 BLOCK 栏（=0 才算过）。

## 恒等检查

- `reference` 与 `equivalent_1` 都必须 `185 passed` 且总分 100 —— 任一条不过即判 verifier 有假阳性，整包回炉。
