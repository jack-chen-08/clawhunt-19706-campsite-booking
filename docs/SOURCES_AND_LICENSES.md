# docs/SOURCES_AND_LICENSES · 来源与授权

## 1. 内容权属

本包全部内容（文档、工程代码、验收测试、隐藏夹具、合成数据）为本单原创：

| 目录 | 内容 | 来源 |
| --- | --- | --- |
| `01_requirement/需求说明.md` | 需求与计费口径（R1 基线 + CR-2026-02） | 本单新写 |
| `task/TASK.md` | 承接方任务契约 | 由 `01_requirement/需求说明.md` 摘写，无新增口径 |
| `starter/`（= `02_starter/`） | 变更前 Django 工程（R1 口径） | 本单新写 |
| `solution/`（= `03_reference/`） | 落完 CR-2026-02 的参考实现 + `CHANGES.md` | 本单新写 |
| `verifier/`（= `04_verifier/` + 隐藏夹具 + oracle + 变异体/变体） | 验收测试与判定资产 | 本单新写 |
| `05_license/` | 授权说明与第三方许可原文 | 本单新写 / 第三方原样附带 |

## 2. 数据

测试与文档里出现的营位名、入住人姓名、电话、日期、金额**全部为合成数据**：
人名取自固定词表，电话为 `1370000xxxx` 占位号段，种子固定 `20261222`，
两次重跑结果一致。不含任何真实个人信息、不含第三方数据库导出。

## 3. 算法来源

§5 的 6 条计费口径（周末 25% 每晚上限式量化、长住 7/14 晚 10%/15%、宠物 30.00/只/晚、
木屋清洁费 80.00、取消费 20% 且仅已确认单）由本单业务方（运营侧变更单 CR-2026-02）给定，
不是从开源项目拷来的实现。参考解与独立 oracle 是**两套各自独立写的代码**（Decimal 路径 vs
fractions 整数路径），互为对照。

## 4. 第三方依赖与许可（原样使用，未修改）

| 库 | 实测版本 | 许可 | 许可原文 |
| --- | --- | --- | --- |
| Django | 6.1.4 | BSD-3-Clause | `05_license/licenses/Django-6.1.4-BSD-3-Clause.txt` |
| pytest | 9.1.1 | MIT | `05_license/licenses/pytest-9.1.1-MIT.txt` |
| pytest-django | 4.14.0 | BSD-3-Clause | `05_license/licenses/pytest-django-4.14.0-BSD-3-Clause.txt` |

`requirements.txt` 版本约束：`Django>=5.0,<7.0`、`pytest>=8.0`、`pytest-django>=4.8`。
本包自己的脚本（`scripts/*.py`、`verifier/run_verifier.py`、`verifier/oracle/*.py`）只用 Python 3 标准库。

## 5. 授权范围

授权覆盖 AI 模型训练与评测，允许改写/加工/再发布/再分发，无需署名与付费。
细则见 `05_license/授权说明.md`（与本文件同口径）。
