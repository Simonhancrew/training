# training

按长周期记录三项力量训练、每周计划和复盘。

- 计划索引与当前状态：[计划索引](plan/README.md)。
- 当前长周期：[三项力量长周期｜32 周](plan/macrocycles/2026-12-14_2027-07-25_strength-macrocycle.md)，3 个全身力量日 + 2 次短体形课 + 可选 GPP；深蹲/硬拉从 100 kg、卧推从 110 kg 起步，32 周目标 150/160/140，200 kg 作为长期目标。
- 当前周：[过渡周｜2026-12-07 – 2026-12-13](plan/weeks/2026/2026-12-07_week00_transition.md)；下周进入 [第 1 周](plan/weeks/2026/2026-12-14_week01.md)。
- 历史复盘：[2026-10-27 至 2026-11-23 四周训练](report/cycles/2026-11-23_four-week-training-review.md)。
- 每周记录与调整规则：[每周复盘](docs/weekly-review.md)；训练依据：[训练依据](docs/training-evidence.md)。
- 计划证据核对：[计划 review](docs/plan-review-2026-12-08.md)；完整文献索引：[训练证据索引](docs/references.md)。
- 下一版动作和训练模式的设计提案：[训练设计提案](docs/program-design.md)。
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

长周期摘要保持相对稳定，只写目标和规则；每周开始时从 [周计划模板](plan/templates/week.md) 生成 `plan/weeks/YYYY/` 下的周计划；周末用 [周复盘模板](report/templates/week-review.md) 在 `report/weeks/YYYY/` 写复盘。周内调整写在周计划的「调整记录」里，不覆盖原始处方。详细工作流见 [计划索引](plan/README.md)。

## 约定

- 项目内文件和目录使用英文名称，训练正文可以使用中文。
- 长周期：`plan/macrocycles/YYYY-MM-DD_YYYY-MM-DD_<slug>.md`。
- 周计划：`plan/weeks/YYYY/YYYY-MM-DD_weekNN.md`，日期用本周周一。
- 周复盘：`report/weeks/YYYY/YYYY-MM-DD_weekNN_review.md`，与周计划同名。
- 周期复盘：`report/cycles/YYYY-MM-DD_<slug>.md`，指标快照追加 `.metrics.json`。
- 只保留 Markdown、JSON 和 Python 源码。图片、Excel、训练卡、模板导入和图表不进入仓库。
- Git 白名单保存 `data/`、`scripts/`、`plan/`、`docs/`、`report/` 中的文本文件；本机环境、缓存和密钥文件不提交。

依赖与脚本说明见 [项目依赖](docs/dependencies.md)。
