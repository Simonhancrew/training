# training

记录力量、形体与功能训练，以及每周计划和复盘。

- 按日期查看周计划、复盘和主要变化。[训练周时间线](plan/weeks/README.md) · [计划索引](plan/README.md)
- [当前周与最近复盘](plan/weeks/README.md)按周一日期倒序排列。按上海日期选择覆盖今天的周表。
- [32 周力量与形体](plan/macrocycles/2026-12-14_2027-07-25_strength-macrocycle.md)保留长期目标、推进方向和验收标准。
- [个人档案](docs/training-profile.md) · [动作要求](docs/exercise-requirements.md) · [排课与交付规则](docs/programming-rules.md)
- 历史复盘：[2026-10-27 至 2026-11-23 四周训练](report/cycles/2026-11-23_four-week-training-review.md)。
- 每周记录与调整规则：[每周复盘](docs/weekly-review.md)；训练依据：[历史训练依据](docs/strength-hypertrophy-function.md)。
- 训记数据同步、缓存和脚本用法：[训记数据](docs/xunji-data.md)。

| 目录 | 内容 |
|---|---|
| `data/YYYY/MM/DD.json` | 每天从训记读取的完整原始响应，同日记录均在 `res.trains` |
| `plan/macrocycles/` | 长周期摘要：目标、中周期、检查点、固定动作和推进规则 |
| `plan/weeks/YYYY/` | 每周具体计划：日期、训练类型、主项重量、周内调整 |
| `report/weeks/YYYY/` | 每周复盘：计划 vs 实际、RPE、完成组数、下周决定 |
| `report/cycles/` | 中周期/长周期复盘和指标快照 |
| `docs/` | 复盘规则、训练依据、依赖和训记接口说明 |
| `scripts/` | 训记读取、汇总和复盘脚本 |

## 记录方式

周中保留当周原计划和已完成记录，调整写入周内调整记录。周日训练或休息结束后同步七天、完成[周复盘](report/templates/week-review.md)，再用[周模板](plan/templates/week.md)定制下一周。每周只有一份正式文档，草案留在对话。详见[计划索引](plan/README.md)。

## 约定

- 项目内文件和目录使用英文名称，训练正文可以使用中文。
- 长周期：`plan/macrocycles/YYYY-MM-DD_YYYY-MM-DD_<slug>.md`。
- 周计划：`plan/weeks/YYYY/YYYY-MM-DD_weekNN.md`，日期用本周周一。
- 周复盘：`report/weeks/YYYY/YYYY-MM-DD_weekNN_review.md`，与周计划同名。
- 周期复盘：`report/cycles/YYYY-MM-DD_<slug>.md`，指标快照追加 `.metrics.json`。
- 只保留 Markdown、JSON 和 Python 源码。图片、Excel、训练卡、图表和模板请求/响应缓存不进入仓库。Agent 模板可在明确授权后同步到训记，脚本与说明见[训记数据](docs/xunji-data.md)。
- Git 白名单保存 `data/`、`scripts/`、`plan/`、`docs/`、`report/` 中的文本文件；本机环境、缓存和密钥文件不提交。

文档入口见[项目文档](docs/README.md)。
