# 训记数据同步

项目只读取训记里的训练计划和每天的训练数据，不写入、不导入模板。动作由本人手动录入训记。

## 运行环境与命令

使用 Python 3.12 标准库，从项目根目录运行。

从项目根目录运行：

```powershell
$py = "$env:USERPROFILE\.local\bin\python3.12.exe"

# 读取每天的训练数据（先读缓存，缺失日期才联网）
& $py scripts/fetch_trains.py 2026-12-14 2027-07-25

# 只读训练计划列表；get 读取某个计划的内容
& $py scripts/fetch_plans.py list
& $py scripts/fetch_plans.py get <plan_ref> 2026-12-14 2027-07-25

# 从缓存生成汇总
& $py scripts/report.py
```

`fetch_trains.py` 的常用参数：

| 参数 | 作用 |
|---|---|
| `--force` | 忽略缓存，重新拉取指定日期 |
| `--offline` | 不联网，只用本地缓存重建汇总 |
| `--days N` | 拉取最近 N 天 |

## 数据位置

| 路径 | 内容 |
|---|---|
| `data/YYYY/MM/DD.json` | 每天从训记读取的完整原始响应，同日记录在 `res.trains` |
| `report/_generated/trains.jsonl` | 每次训练一行，脚本生成，不提交 |
| `report/_generated/movements.csv` | 每个动作组一行，脚本生成，不提交 |
| `report/_generated/summary.json` | 覆盖范围和计数 |
| `report/_generated/report.md` | 可读汇总 |
| `report/_generated/stats.json` | 统计快照 |

原始缓存目前覆盖 2024-12-04 至 2026-12-09。空列表表示当天已查询。最早日期来自历史抽样探测。

## 接口与密钥

训记接口说明和本地密钥位于 `docs/xunji-train-skills.md`。该文件含凭证，由 `.gitignore` 排除，不进入 Git。换电脑后需要重新放置这个文件，再运行同步。

接口基地址和请求格式在 `scripts/xunji_api.py` 里；计划读取用 `plan_list` / `plan_get`，训练数据读取用 `fetch_day`。脚本只依赖 Python 3.12 标准库。

## 脚本

| 脚本 | 作用 |
|---|---|
| `scripts/xunji_api.py` | 训记接口的通用客户端，从 `docs/xunji-train-skills.md` 读取密钥 |
| `scripts/fetch_trains.py` | 按日期读取每天的训练数据，写入 `data/YYYY/MM/DD.json` 和 `report/_generated/` |
| `scripts/fetch_plans.py` | 只读训记里的训练计划列表和计划内容，不写入、不导入模板 |
| `scripts/fetch_catalog.py` | 读取动作目录，供按动作统计时补充部位信息 |
| `scripts/report.py` | 从缓存生成汇总 Markdown 和 `stats.json` |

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
