# 02_input · 输入素材与种子数据

本单不需要外部素材（无图片/音频/设计稿）。初始 workspace 的输入只有两样：

| 文件 | 是什么 | 来源 |
| --- | --- | --- |
| `seed/seed_demo.py` | 固定种子灌库命令（`manage.py seed_demo`，SEED=20261222）：11 个营位 + 50 张预订单，两次重跑结果一致 | 本单原创（与 `starter/camp/management/commands/seed_demo.py` 同源，此处留档） |
| `seed/campsites_seed.json` | 上面营位底表的机器可读版：11 行（tent 5 / rv 3 / cabin 3，T-05 维护中） | 由种子命令 `CAMPSITES` 常量抽出，未手改 |

## 数据性质（合规）

- **全部合成**：营位名、客人姓名（顾清和 / 宋知遥 等）、手机号均为虚构占位，无真实生产数据、无有效凭证、无个人隐私。
- 基准日 `2026-11-03`（周二），预订单日期由基准日 + 偏移生成，`SEED=20261222` 固定 → 可复现。
- 营位底表 11 行（`campsites_seed.json` 的 `count` = 11）；可订 10 个（T-05 maintenance 不可订）。
- 金额全用 `Decimal`，落库为两位小数字符串，**不用 float**。
