# 训记数据同步

每天的训练记录和官方计划默认只读。用户明确要求并确认变更后，可以同步 Agent 专属文件夹内的个人模板；写模板与删除旧模板不修改历史训练记录。Agent 文件夹以外的个人模板不操作。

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

# 读取 Agent 个人模板，缓存中不含密钥
& $py scripts/xunji_templates.py snapshot

# 仅在用户已确认准确变更摘要后发布；payload 放在忽略目录
& $py scripts/xunji_templates.py apply report/_generated/reviewed_templates.json --confirmed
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
| `report/_generated/trains.jsonl` | 每次训练一行 JSON，按本地原始数据生成 |
| `report/_generated/movements.csv` | 每个动作组一行，包含原始重量和单位、换算公斤、完成状态、组类型、RPE 和备注 |
| `report/_generated/summary.json` | 覆盖范围和计数 |
| `report/_generated/report.md` | 可读汇总 |
| `report/_generated/stats.json` | 统计快照 |

当前最早缓存为 2024-09-09。空列表表示当天已查询，缺文件的日期按缓存缺口处理。

周组数和动作排行以已完成的力量组为基础，明确标为「热」的组计入热身次数。组类型空缺保留在 CSV，已完成的力量组按工作组计入报表。CSV 用空白表示缺失，保留 `0 kg`。周组数按周一开始的 ISO 周统计，动作排行同时展示最重组和最近训练日的最重组。用 `--offline` 从原始缓存重建 CSV 和 JSONL，再运行 `python scripts/report.py` 更新报表。

## 接口与密钥

训记接口说明和本地密钥位于 `docs/xunji-train-skills.md`。该文件含凭证，由 `.gitignore` 排除，不进入 Git。换电脑后需要重新放置这个文件，再运行同步。

Agent 个人模板使用该文件末尾「训记 Agent 个人模版 Skill」中的独立 Key，不与训练记录 Key 混用。`xunji_templates.py` 只从该节读取凭证，不把它写进请求 JSON、缓存或日志。

接口基地址和请求格式在 `scripts/xunji_api.py` 里；计划读取用 `plan_list` / `plan_get`，训练数据读取用 `fetch_day`。脚本只依赖 Python 3.12 标准库。

## 脚本

| 脚本 | 作用 |
|---|---|
| `scripts/xunji_api.py` | 训记接口的通用客户端，从 `docs/xunji-train-skills.md` 读取密钥 |
| `scripts/fetch_trains.py` | 按日期读取每天的训练数据，写入 `data/YYYY/MM/DD.json` 和 `report/_generated/` |
| `scripts/fetch_plans.py` | 只读训记里的训练计划列表和计划内容，不写入、不导入模板 |
| `scripts/xunji_templates.py` | 读取 Agent 个人模板；有用户授权时发布已确认 JSON，校验文件夹边界、版本与容量 |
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

## Agent 模板写入与校验

- 先同步当前 Agent 文件夹，再准备已确认的变更。只有一个固定文件夹，最多 14 个模板；单模板最多 15 个动作，单动作最多 20 组，不静默截断。
- 删除只使用同步得到的原模板 ID 与最新 `base_version`；版本冲突需要重新核对，不覆盖 App 或其他机器的新修改。用户删除了 Agent 文件夹时不自动重建。
- 新建用稳定 `client_id`，每批操作使用稳定 `mutation_id`；网络状态不明时保留原请求重试，不换 ID 造成重复。
- 2026-12-09 实测：公开 `movements` 新建能保留基础重量/次数，但会忽略备注、计时、休息、热身标记和自定义次数范围。新建后必须回读；需要完整字段时，用回读的原生 `movement`、动作 key 和最新版本补齐，再逐字段核验。不能只凭 mutation 成功就报告全部同步完成。
- 目标 RPE 写入组备注，实际 RPE 留待训练时填写。双杠选做、每手重量、助力重量与减重规则也写入备注。RPE 不设置自动加重；本周仍按实练反馈调整。
- 新模板核验后才删除已获授权的旧模板，最后同步确认新模板完整、旧 ID 已消失。模板快照、请求和响应均放在 `report/_generated/`，不提交到 Git。
- 目录缺少独立动作的准备项目可写入热身备注并参照 Markdown，不编造官方动作名。本次 YTWL、前臂旋转等保留在准备备注中。

2026-12-13 已按授权推送第1周七天模板并逐字段回读，当前模板映射见[第1周周表](../plan/weeks/2026/2026-12-14_week01.md)。新建 client_id 使用 ASCII 字母、数字、下划线或连字符；中文显示名称另放 name。缺少同机负荷依据的动作保留空白重量和试重说明，不编造具体 kg。
