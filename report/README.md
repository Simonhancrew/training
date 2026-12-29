# 训练复盘索引

`report/` 保存已发生的训练、逐组实做与调整依据。计划目标单独保存在 [plan](../plan/README.md)，计划外加练不改写原处方。

```text
report/
  README.md                 本页
  weeks/
    README.md               周复盘索引
    2026/                   按年份分目录
      2026-12-14_week01_review.md
    2027/
  health/                   关节和下背反馈时间线
  cycles/                   周期复盘和指标快照
  templates/
    week-review.md          周复盘模板
    cycle-review.md         周期复盘模板
```

## 文件命名

| 类型 | 路径 | 日期 |
|---|---|---|
| 周复盘 | `report/weeks/YYYY/YYYY-MM-DD_weekNN_review.md` | 与周计划同一个周一 |
| 周期复盘 | `report/cycles/YYYY-MM-DD_<slug>.md` | 周期结束日或发布日 |
| 指标快照 | `report/cycles/YYYY-MM-DD_<slug>.metrics.json` | 与周期复盘同名 |

周复盘与 `plan/weeks/YYYY/` 里的周计划同名，加 `_review`，方便一一对应。例如计划 `plan/weeks/2026/2026-12-21_week02.md`，复盘 `report/weeks/2026/2026-12-21_week02_review.md`。

## 查看记录

从[训练周时间线](../plan/weeks/README.md)按周一日期对照计划和复盘。跨周趋势与阶段评估见[周期复盘目录](cycles/)。

## 每周复盘

模板见 [周复盘模板](templates/week-review.md)。写之前先打开对应的周计划，按「计划 vs 实际」逐项对照，不要凭记忆补。

- **执行**按当周实际排课核对午晚时段。逐组记录完成、跳过及实际值，调整理由写入「周内调整与反馈」。详见[记录规则](../docs/methods/programming-rules.md#周计划与实练记录)。
- **主项**：卧推、深蹲、硬拉、停顿卧推的重量 × 次数、RPE、余力和动作质量。
- **组数**按部位分列计划上限、计划内完成、明确跳过、未确认及额外加练。另报实际总量。
- **功能**：周三恢复与小肌群练习完成情况、左右差和次日表现。
- **恢复**：睡眠、下背（训练时/次日/第 3 天弯腰）、膝肩手腕、篮球和攀岩。
- **下周决定**：加重、维持、减组、换动作，以及是否需要修改长周期。

## 周期复盘

中周期或长周期结束时写，放在 `report/cycles/`。从 [周期复盘模板](templates/cycle-review.md) 起稿，内容至少包括：计划版本、数据范围、检查点对比、主项趋势、组数和功能执行、伤病和恢复、下一周期建议。估算 1RM 用 Epley：`重量 × (1 + 次数 ÷ 30)`，只在动作标准一致时比较。

## 可重建的汇总

`_generated/` 存动作目录、抓取汇总、明细和临时导出，已加入 Git 忽略规则。运行 `scripts/fetch_trains.py` 会更新明细和 `summary.json`，运行 `scripts/report.py` 会生成汇总和 `stats.json`。运行环境见 [训记数据与运行环境](../docs/integrations/xunji-data.md)。

## 离线趋势报告

在仓库根目录使用 Python 3.12 或更新版本运行 `python3 scripts/training_trends.py`，在 `report/_generated/` 查看下列五份报告。脚本按[当前配置](../config/README.md)读取本地文件，无需密钥或预先导出 CSV。更新日记录或逐组复盘后重新生成。

| 文件 | 用途 |
|---|---|
| `exercise-history.md` | 全部已勾选记录的原名、分类、年度计数与最近原始记录，含热身及非抗阻活动 |
| `strength-profile.md` | 已归类动作最近四场、各次数段最重记录与部分杠铃主项的可比加重、估算 1RM。已确认更正按更正表应用，其他原名分别保留，同名换器械仍需查原记录 |
| `load-prescription.md` | [Epley 与 RIR 配重参考](../docs/methods/load-prescription.md)，分开列首个最重组与降重组，余力未知或可比样本不足时不自动加重 |
| `volume-analysis.md` | 最新缓存所在周和此前 12 周，列出直接组、协同参与、RPE 分布、动作模式及连续受力日期。统计按[动作规则](../docs/exercises/exercise-requirements.md#实练分类与协同参与)，与[关节反馈时间线](health/joint-history.md)对照 |
| `training-trends.md` | 跨周汇总、计划偏差、加练后表现和主项趋势，详见下表 |

| 指标 | 来源与解读 |
|---|---|
| 肌群工作组 | 以最新缓存日期当天或之前最近的周日为截止日，回看 4、8、12 个周一至周日。按[动作要求](../docs/exercises/exercise-requirements.md)首次命中归类，历史别名仅用于统计。查看缓存天数和未归类清单，缺日不能推断为休息 |
| 执行偏差 | 只用六列周表和配对复盘逐组区的抗阻记录。正文新增动作由周复盘另计，计划单次实做多次单独提示。跳过只认明确标记，加练独立计数。按目标区间上限或可选重量最大值比较，助力和模糊档位留给人工核对。每手重量沿用周表口径 |
| 加练后表现 | 同名动作按逐组记录的日期和时段顺序对照。缺少下一堂时保留待观察。旧版周表和仅写在摘要的加练需手工复核 |
| 主项趋势 | 读取全期每日 JSON，按更正后的动作名列出卧推、蹲、RDL、推举的每日最重组。重量换算为 kg，缺重量或有效次数的组不参与最重组比较 |

[动作更正表](movement-corrections.json)只影响离线趋势、力量与容量等分析。按日期、场次 ID、原名和逐组重量次数核对，原始记录已修正时不再交换，出现冲突先人工复核。原始 JSON、导出 CSV 和动作原名索引保留原样。

肌群与主项沿用[训记汇总](../docs/integrations/xunji-data.md)的已勾选力量组口径，排除明确标为「热」的组。未标记热身可能高估工作量。原始记录与复盘分别统计，不相加。按[每周复盘方法](../docs/methods/weekly-review.md)结合恢复和实际动作标准判断。
