# 训练配置

[动作要求与周量口径](../docs/exercises/exercise-requirements.md)展示当前配置和适用条件。[周表](../plan/weeks/README.md)决定当周执行内容。这里只维护长期的结构化规则，不写个人反馈、凭据、当周重量或训练结果。

| 要修改的内容 | 文件 | 使用方式 |
|---|---|---|
| 动作类别、匹配词、动作模式、主计与协同部位、关注部位 | [exercises.json](exercises.json) | 数组顺序决定周表匹配优先级。每项的 `name` 是类别键，`equipment` 指向计重配置 |
| 最低组数、每周天数、复核阈值和主项检查 | [training-rules.json](training-rules.json) | `weekly` 与动作类别一一对应，阈值只触发复核。单周例外仍写在周表 |
| 历史原名与类别的对应关系 | [movement-aliases.json](movement-aliases.json) | 仅统计时按完整原名优先匹配。未命中时再用动作匹配词。不会放宽处方校验或合并不同原名的重量纪录 |
| 计重、器械档位和力量估算范围 | [equipment.json](equipment.json) | `profiles` 供动作引用，`models` 记录器械计重方式及已确认的最小档位。未知档位为 `null`，不参与加重 |

## 常见修改

- **新器械或新握把沿用原动作**。先确认计重口径和分类。仅历史命名不同，可添加别名。若要用于新处方，检查 `match` 是否已覆盖。上斜杠铃卧推应先于杠铃卧推匹配。
- **新增类别**。先在动作数组中添加一项，再补同名周规则，按需增加计重配置。协同部位引用已有主计部位，不能重复主计。改类别名时同步核对校验器中的蹲推分日检查、周表例外和历史映射。
- **调整常规偏好**。`min_sets` 是每次最低组数，`min_days` 是每周至少达标的天数。两者均为 0 表示不要求覆盖。`review_above_sets` 和 `review_above_days` 分别按单次组数和每周天数触发提示。周表按天合计同类动作，分时训练仍算同一天。
- **调整专项检查**。`main_lifts` 控制主项 RPE 检查，`per_exercise` 控制每天按具体动作检查的类别。`hinges` 第一项是主拉覆盖要求，后续类别可替代。力量档案仅为 `barbell_lifts` 列出的原名估算 1RM，`trend_only` 仅补充趋势展示。自重、助力或计重混合时将 `rank_weight` 设为 `false`。

## 修改后验证

在仓库根目录使用 Python 3.12 或更新版本。第一条命令只刷新动作文档中带标记的区块，第二条只检查。测试也会检查文档是否同步。

```sh
python3 scripts/config_docs.py --write
python3 scripts/config_docs.py
python3 -m unittest discover -s scripts
python3 scripts/training_trends.py
```

按[交付检查](../docs/methods/programming-rules.md#交付检查)校验当周计划，复核[离线报告](../report/README.md#离线趋势报告)中的新旧分类和历史变化。历史统计按当前配置重算，原始记录、正式计划和复盘保留原样。
