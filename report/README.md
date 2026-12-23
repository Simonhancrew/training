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

- **执行**按当周实际排课核对午晚时段。逐组记录完成、跳过及实际值，调整理由写入「周内调整与反馈」。详见[记录规则](../docs/programming-rules.md#周计划与实练记录)。
- **主项**：卧推、深蹲、硬拉、停顿卧推的重量 × 次数、RPE、余力和动作质量。
- **组数**按部位分列计划上限、计划内完成、明确跳过、未确认及额外加练。另报实际总量。
- **功能**：周三恢复与小肌群练习完成情况、左右差和次日表现。
- **恢复**：睡眠、下背（训练时/次日/第 3 天弯腰）、膝肩手腕、篮球和攀岩。
- **下周决定**：加重、维持、减组、换动作，以及是否需要修改长周期。

## 周期复盘

中周期或长周期结束时写，放在 `report/cycles/`。从 [周期复盘模板](templates/cycle-review.md) 起稿，内容至少包括：计划版本、数据范围、检查点对比、主项趋势、组数和功能执行、伤病和恢复、下一周期建议。估算 1RM 用 Epley：`重量 × (1 + 次数 ÷ 30)`，只在动作标准一致时比较。

## 可重建的汇总

`_generated/` 存动作目录、抓取汇总、明细和临时导出，已加入 Git 忽略规则。运行 `scripts/fetch_trains.py` 会更新明细和 `summary.json`，运行 `scripts/report.py` 会生成汇总和 `stats.json`。运行环境见 [训记数据与运行环境](../docs/xunji-data.md)。
