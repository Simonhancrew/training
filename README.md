# training

记录力量、形体与功能训练，以及每周计划和复盘。

- 按日期查看周计划、复盘和主要变化。[训练周时间线](plan/weeks/README.md) · [计划索引](plan/README.md)
- 当前长周期：[32 周力量与形体训练计划](plan/macrocycles/2026-12-14_2027-07-25_strength-macrocycle.md)：三堂午间主课，周二至周五晚分担后链、形体与功能，周六轻卧推与背肩，周日恢复和低速协调。周一晚固定篮球，周末无时长硬上限；确切周处方在周末复盘后确认。
- 当前周：[本周后半周肌肥大｜2026-12-10 – 2026-12-13](plan/weeks/2026/2026-12-07_week00_hypertrophy.md)。周四肩、周五后链、周六胸，工作组 RPE 8 左右；周日休息或轻功能。周末再安排下一周。
- 历史复盘：[2026-10-27 至 2026-11-23 四周训练](report/cycles/2026-11-23_four-week-training-review.md)。
- 每周记录与调整规则：[每周复盘](docs/weekly-review.md)；训练依据：[当前训练依据](docs/strength-hypertrophy-function.md)。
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
- 只保留 Markdown、JSON 和 Python 源码。图片、Excel、训练卡、图表和模板请求/响应缓存不进入仓库。Agent 模板可在明确授权后同步到训记，脚本与说明见[训记数据](docs/xunji-data.md)。
- Git 白名单保存 `data/`、`scripts/`、`plan/`、`docs/`、`report/` 中的文本文件；本机环境、缓存和密钥文件不提交。

文档入口见[项目文档](docs/README.md)。
