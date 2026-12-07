# 项目依赖

| 用途 | 依赖 |
|---|---|
| 训记同步、计划读取、汇总和复盘 | Python 3.12，全部使用标准库 |

从项目根目录运行脚本。原始数据位于 `data/`，汇总输出位于 `report/_generated/`（可重建，不提交）。日常同步命令、缓存和输出说明见 [训记数据](xunji-data.md)。

## 脚本

| 脚本 | 作用 |
|---|---|
| `scripts/xunji_api.py` | 训记接口的通用客户端，从 `docs/xunji-train-skills.md` 读取密钥 |
| `scripts/fetch_trains.py` | 按日期读取每天的训练数据，写入 `data/YYYY/MM/DD.json` 和 `report/_generated/` |
| `scripts/fetch_plans.py` | 只读训记里的训练计划列表和计划内容，不写入、不导入模板 |
| `scripts/fetch_catalog.py` | 读取动作目录，供按动作统计时补充部位信息 |
| `scripts/report.py` | 从缓存生成汇总 Markdown 和 `stats.json` |

图表、Excel、训练卡和模板导入脚本已移除。需要看图或表格时直接在 Markdown 汇总里看数字，或自己从 `report/_generated/movements.csv` 处理。

训记接口说明和本地密钥位于 `docs/xunji-train-skills.md`。该文件含凭证，由项目的忽略规则排除。

## Git 白名单

`.gitignore` 默认忽略文件，通过 `!` 开头的规则允许指定目录中的指定类型。目录遍历规则 `!*/` 用于让 Git 检查子目录，实际文件仍需匹配允许规则。

| 保存范围 | 文件类型 |
|---|---|
| 根目录 | `.gitignore`、`AGENTS.md`、`README.md` |
| `data/` | JSON 原始记录 |
| `scripts/` | Python 源码 |
| `plan/` | Markdown |
| `docs/` | Markdown |
| `report/` | Markdown 和 JSON |

图片、Excel、训练卡、缓存、本机环境和接口密钥文件都不进入提交。已被 Git 跟踪的文件需从索引移除后，忽略规则才生效。

项目内文件和目录使用英文名称，日期保留 `YYYY-MM-DD` 格式，训练正文可使用中文。
