# 训练计划索引

[终身训练框架](lifetime.md)管理滚动里程碑和跨周期交接。每个周期按「长周期摘要 → 每周计划 → 每周复盘 → 周期复盘」记录。长周期记录目标、阶段和验收标准，每周计划放本周的具体日期、重量和调整，复盘保留实际完成情况。

[查看训练周时间线](weeks/README.md)

## 每周打卡

按[个人档案](../docs/personal/training-profile.md)、[动作要求](../docs/exercises/exercise-requirements.md)和[编排规则](../docs/methods/programming-rules.md)生成唯一正式周表。草案仅在聊天中讨论。先用 `python scripts/validate_training_plan.py <周表路径>` 核对内容，再用 `python scripts/week_checklist.py <周表路径> --html` 生成手机页。Week02 起采用逐组格式，早期周表按历史记录阅读。

计划采用六列 HTML 表格。左侧动作名跨行，右侧逐组展示目标。完成、跳过、实做数据和额外加练统一见同周复盘。详见[周计划与实练记录](../docs/methods/programming-rules.md#周计划与实练记录)。

手机请用浏览器打开生成的 HTML，点选完成或跳过并填写实做。数据保存在当前浏览器，隐私模式或部分文件预览可能不保留。切换设备前请使用「导出复盘记录」，与同周复盘核对合并。导出不会自动写回仓库或训记。

## 当前状态

| 项目 | 内容 |
|---|---|
| 终身方向 | [滚动里程碑与功能目标](lifetime.md) |
| 当前长周期 | [2026-12-14 – 2027-07-25｜32 周力量与形体](macrocycles/2026-12-14_2027-07-25_strength-macrocycle.md) |
| 当周计划和复盘 | [按周一日期查时间线](weeks/README.md)，选覆盖今天的一行 |
| 中周期检查点 | 见当前长周期的目标与检查点，按长周期首个周一计算 |
| 下一周 | 周日训练或休息结束后按全周复盘定制 |

## 目录结构

```text
plan/
  README.md                 本页：当前状态、命名、工作流
  lifetime.md               终身目标、里程碑与交接
  macrocycles/              长周期摘要，一个周期一个文件
  weeks/
    README.md               周计划索引
    2026/                   按年份分目录，一年最多 50 多个文件
      2026-12-07_week00_hypertrophy.md
    2027/
  templates/
    week.md                 周计划模板
report/
  README.md                 复盘索引和口径
  weeks/
    README.md               周复盘索引
    2026/
      2026-12-14_week01_review.md
    2027/
  cycles/                   周期复盘和指标快照
  templates/
    week-review.md          周复盘模板
    cycle-review.md         周期复盘模板
```

## 周期内四层记录

| 层级 | 文件 | 放什么 | 什么时候改 |
|---|---|---|---|
| 长周期摘要 | `plan/macrocycles/YYYY-MM-DD_YYYY-MM-DD_<slug>.md` | 目标、阶段方向、检查点和验收标准。日常规则见[分工表](../docs/README.md#规则维护位置) | 只在周期目标或结构变化时改；改动写进文末调整日志 |
| 周计划 | `plan/weeks/YYYY/YYYY-MM-DD_weekNN.md` | 本周七天的时段、逐组目标、调整条件和计划预算 | 周日收尾后定制，周中只改剩余组，变更原因记入复盘 |
| 周复盘 | `report/weeks/YYYY/YYYY-MM-DD_weekNN_review.md` | 计划 vs 实际、顶组/RPE、完成组数、疼痛和恢复、下周决定 | 周中追加实练，周日结束后定稿，保留更正记录 |
| 周期复盘 | `report/cycles/YYYY-MM-DD_<slug>.md` | 整个中周期或长周期的汇总、检查点对比、下一周期建议 | 中周期/长周期结束时写 |

周计划和周复盘分开，是为了让「当时想练什么」和「实际练成什么」都留得住。周内调整写在同周复盘的调整记录里，不覆盖原始处方；复盘引用当时的计划，不反过来改计划。

## 每周工作流

周内更新实练与当周调整。周日结束后核对全周数据、恢复与下周可用时间，完成周复盘后再排下一周。校验通过后更新[时间线](weeks/README.md)，按授权分别交付本地计划、训记和 Git。完整步骤见[编排规则](../docs/methods/programming-rules.md)。

## 命名约定

| 类型 | 路径 | 日期 |
|---|---|---|
| 长周期 | `plan/macrocycles/YYYY-MM-DD_YYYY-MM-DD_<slug>.md` | 起止日期 |
| 周计划 | `plan/weeks/YYYY/YYYY-MM-DD_weekNN.md` | 本周周一 |
| 周复盘 | `report/weeks/YYYY/YYYY-MM-DD_weekNN_review.md` | 与周计划同一个周一 |
| 周期复盘 | `report/cycles/YYYY-MM-DD_<slug>.md` | 周期结束日或发布日 |

周号从长周期第 1 周开始连续编号。跨年周也用同一套编号，不按 ISO 周号，避免和长周期周次混淆。

## 周结构与周期交接

周结构根据恢复和本人反馈调整。周内采用对应日期的正式处方。新周期写明目标、验收标准、检查点和变更原因，引用个人档案的可用时段与每周复盘的负荷调节规则。保留历次计划和复盘，更新长周期入口。
