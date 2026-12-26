# Training Planner · 对话式训练规划

面向一般成年训练者的力量与体能规划模板。可以直接阅读访谈提纲，也可以将 [training-planner](skills/training-planner/SKILL.md) 作为独立 Skill 使用。无需特定训练 App、手表或最大重量测试。

## 从一次对话开始

> 我想每周练两次，只有轻哑铃。先问我最影响排课的事，再安排第一周。训练后请根据实际完成和恢复情况调整。

| 环节 | 入口 | 产出 |
|---|---|---|
| 初访 | [咨询问题与追问条件](skills/training-planner/references/intake.md) · [三种对话](skills/training-planner/references/dialogues.md) | 目标、限制、可用资源、待确认项 |
| 建档 | [空白档案](skills/training-planner/assets/profile.json) · [虚构示例](examples/profile.json) | 可跨周更新的个人基线 |
| 依据 | [研究与适用边界](skills/training-planner/references/evidence.md) | 区分研究结论与试行选择 |
| 选型 | [周结构](skills/training-planner/references/model-selection.md) · [周期规划](skills/training-planner/references/periodization.md) | 比较分课、安排阶段、确定验收与撤回条件 |
| 编排 | [决策说明](skills/training-planner/references/programming.md) · [周输入](examples/week.json) | 一周处方、降档与替换条件 |
| 复盘 | [复盘模板](skills/training-planner/assets/review.md) | 实做、恢复、偏差与下一次调整 |

## 本地演示

仓库开发与测试使用 [uv](https://docs.astral.sh/uv/) 管理 Python，默认版本为 3.12。脚本仅使用标准库。在仓库根目录用 PowerShell 运行以下命令，首次运行时 uv 会自动创建本地 `.venv`。

```powershell
$tool = "skills/training-planner/scripts/planner.py"
uv run python -X utf8 $tool check examples/profile.json
uv run python -X utf8 $tool render examples/profile.json examples/week.json
uv run python -m unittest discover -s tests
```

示例展示四周居家训练的第一周。只需要单周计划时，可省略 week.json 中的 `cycle` 或填 `null`。

打开生成的 `examples/2025-01-06.html` 逐组打卡。同目录的 [示例计划](examples/2025-01-06.md) 列出周期、当前阶段和逐组目标，`.review.md` 存放独立复盘。浏览器记录仅限本地，切换设备前导出。历史实际值不会自动上传。

## 用于其他人

独立 Skill 的脚本可直接使用 Python 3.10 或以上版本运行，无需安装 uv。将 `skills/training-planner/` 整个目录复制到支持 Skill 的工具中，在 Codex 可放入个人技能目录后使用 `$training-planner`。普通对话也可直接按上表操作。脚本只检查和渲染由对话产生的方案，不会根据一个数字自动开处方。

真实使用时先确认保存意愿，再将两份空白 JSON 从 `assets/` 复制到 `private/<英文代号>/`，替换命令中的两个输入路径。将 storage 从 chat-only 改为 local 后才可渲染。每人单独目录，禁止在示例上填写真人信息。聊天模式无需保存。Git 忽略规则仅防止误提交，不能隔离同一设备上的不同使用者。

分享时只导出本分支的模板文件或 Skill 目录。不要复制 Git 工作目录的隐藏元数据，也不要将个人库的远端访问权当作模板分享。
