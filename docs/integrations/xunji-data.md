# 训记数据同步

[知识库](../README.md) · 接口与运行说明

每天的训练记录和官方计划默认只读。用户明确要求并确认变更后，可以同步 Agent 专属文件夹内的个人模板；写模板与删除旧模板不修改历史训练记录。Agent 文件夹以外的个人模板不操作。

## 运行环境与命令

使用 Python 3.12 标准库，从项目根目录运行。本机环境用 uv 管理：`uv venv --python 3.12 .venv` 建虚拟环境后，脚本用 `uv run python scripts/...` 运行（`.venv/` 已在 Git 忽略名单）。

先按下文配置 V3 密钥。以下示例使用项目根目录。

```powershell
$py = "$env:USERPROFILE\.local\bin\python3.12.exe"

# 读取每天的训练数据（先读缓存，缺失日期才联网）
& $py scripts/fetch_trains.py 2026-12-14 2026-12-22

# 只读训练计划列表；get 读取某个计划的内容
& $py scripts/fetch_plans.py list
& $py scripts/fetch_plans.py get <plan_ref> 2026-12-14 2026-12-22

# 更新官方及自定义动作，查询身体和饮食数据
& $py scripts/fetch_catalog.py
& $py scripts/fetch_body.py 2026-12-14 2026-12-22
& $py scripts/fetch_nutrition.py 2026-12-14 2026-12-22

# 离线验证与汇总，结束日期换成最近的训练日
& $py -m unittest discover -s scripts -p "test_*.py"
& $py scripts/fetch_trains.py 2024-09-09 2026-12-22 --offline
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

当天日期总是重新拉取，不吃本地缓存，避免午间同步后漏掉晚间训练；`--offline` 仍只读缓存。过去日期仍按「文件存在即缓存」处理。

## 与周复盘核对

训记原始 JSON 保留接口返回值。模板目标重量和备注中的 RPE 仅作处方参考。手机页导出的 `*_log.md` 按[合并打卡规则](../methods/programming-rules.md#合并打卡)与训记核对后，更新同周复盘。导出文件留在本地，不能直接覆盖正式周表、复盘或原始 JSON。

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

按[训记 V3 指南](xunji-api-v3-guide.md)使用一把 Key。优先读取环境变量 `XUNJI_V3_API_KEY`，否则从仓库根目录的 `.env.xunji-v3` 读取同名字段。换电脑后单独配置这一行，等号后直接填 Key，省略 Bearer。不要在指南、命令行或 Git 中填写密钥。旧版 Skill 已停用。脚本不读取 Markdown 中的密钥，也不回退到旧凭证。历史训练 JSON 沿用原路径。

训练缓存继续沿用 `data/YYYY/MM/DD.json`，无需批量重写历史。完整读取时保留 V3 版本号。返回截断、日期不符或旧场次消失时拒绝覆盖。官方计划每次最多 92 天。身体数据分页保存在 `report/_generated/body/`，饮食明细保存在 `report/_generated/nutrition/`，均按起止日期命名，仅供本地使用。

单进程按账号每分钟 60 次及接口间隔节流。多个终端共用配额，尽量串行运行。限频读取按服务端提示有限重试。写入仅开放已确认的 Agent 模板变更，失败先回读核对，不自动重试。历史训练、身体和饮食只读。

## 脚本

| 脚本 | 作用 |
|---|---|
| `scripts/xunji_api.py` | V3 统一鉴权、请求、限频和缓存保存 |
| `scripts/fetch_trains.py` | 按日期读取每天的训练数据，写入 `data/YYYY/MM/DD.json` 和 `report/_generated/` |
| `scripts/fetch_plans.py` | 只读训记里的训练计划列表和计划内容，不写入、不导入模板 |
| `scripts/xunji_templates.py` | 读取 Agent 个人模板；有用户授权时发布已确认 JSON，校验文件夹边界、版本与容量 |
| `scripts/fetch_catalog.py` | 读取动作目录，供按动作统计时补充部位信息 |
| `scripts/fetch_body.py` | 分页读取身体数据 |
| `scripts/fetch_nutrition.py` | 读取饮食明细 |
| `scripts/load_prescription.py` | [离线配重参考](../methods/load-prescription.md)，按次数或负荷反推，并标出余力和可比性限制 |
| `scripts/training_trends.py` | 直接读取本地日记录和配对复盘生成[历史动作、力量、容量与趋势报告](../../report/README.md#离线趋势报告) |
| `scripts/report.py` | 从缓存生成汇总 Markdown 和 `stats.json` |

## Git 白名单

`.gitignore` 默认忽略文件，通过 `!` 开头的规则允许指定目录中的指定类型。目录遍历规则 `!*/` 用于让 Git 检查子目录，实际文件仍需匹配允许规则。

| 保存范围 | 文件类型 |
|---|---|
| 根目录 | `.gitignore`、`AGENTS.md`、`README.md` |
| `data/` | JSON 原始记录 |
| `scripts/` | Python 源码 |
| `plan/` | Markdown |
| `docs/` | Markdown、`index.json` 和 `evidence/studies.json` |
| `report/` | Markdown 和 JSON |

图片、Excel、训练卡、缓存、本机环境和接口密钥文件都不进入提交。已被 Git 跟踪的文件需从索引移除后，忽略规则才生效。

项目内文件和目录使用英文名称，日期保留 `YYYY-MM-DD` 格式，训练正文可使用中文。

## Agent 模板写入与校验

- 先同步当前 Agent 文件夹，再准备已确认的变更。只有一个固定文件夹，最多 15 个模板；单模板最多 15 个动作，单动作最多 20 组，不静默截断。
- 删除只使用同步得到的原模板 ID 与最新 `base_version`；版本冲突需要重新核对，不覆盖 App 或其他机器的新修改。用户删除了 Agent 文件夹时不自动重建。
- 新建用稳定 `client_id`，每批操作使用稳定 `mutation_id`；网络状态不明时先回读核对。确需人工重试原请求时保留原 ID。
- 2026-12-23 V3 原生更新已回读验证 6 份模板、111 组，包含热身、计时、备注和次数范围。第 3 周 V3 公开结构新建 8 份模板后，210 组重量和次数匹配，但备注、热身标记、休息及部分计时和次数范围未保留。用原生结构补齐后，210 组逐字段回读一致。旧接口 2026-12-09 实测：公开 `movements` 新建能保留基础重量/次数，但会忽略备注、计时、休息、热身标记和自定义次数范围。新建后必须回读；需要完整字段时，用回读的原生 `movement`、动作 key 和最新版本补齐，再逐字段核验。不能只凭 mutation 成功就报告全部同步完成。
- 目标 RPE 写入组备注，实际 RPE 留待训练时填写。双杠选做、每手重量、助力重量与减重规则也写入备注。RPE 不设置自动加重；本周仍按实练反馈调整。
- 新模板核验后才删除已获授权的旧模板，最后同步确认新模板完整、旧 ID 已消失。模板快照、请求和响应均放在 `report/_generated/`，不提交到 Git。
- 目录缺少独立动作的准备项目可写入热身备注并参照 Markdown，不编造官方动作名。本次 YTWL、前臂旋转等保留在准备备注中。

2026-12-13 已按授权推送第1周七天模板并逐字段回读，当前模板映射见[第1周周表](../../plan/weeks/2026/2026-12-14_week01.md)。新建 client_id 使用 ASCII 字母、数字、下划线或连字符；中文显示名称另放 name。缺少同机负荷依据的动作保留空白重量和试重说明，不编造具体 kg。
