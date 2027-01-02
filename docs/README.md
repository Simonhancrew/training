# 训练方法与证据索引

第一次阅读，先看[怎样评估训练](methods/weekly-review.md)，再按问题查下面的文献。要查某天练什么，直接看[训练周时间线](../plan/weeks/README.md)。长期方法放在 docs，具体处方放在 plan，个人执行结果与调整理由放在 report。

## 主题导航

| 分类 | 入口 | 使用范围 |
|---|---|---|
| 通用知识 | [力量与肌肥大原则](knowledge/principles.md) · [证据评价](evidence/grading.md) | 可复用的决策依据 |
| 训练模型 | [分化、周期化与自我调节](models/selection.md) | 候选模型与选择条件 |
| 通用动作选择 | [动作替换](exercises/selection.md) · [功能练习](function/selection.md) | 可复用的选择依据 |
| 动作与功能 | [动作库](exercises/accessory-selection.md) · [热身与恢复](function/functional-warmups.md) · [髋伸与强度](knowledge/hip-extension-and-effort.md) | 含个人执行边界，按情境查阅 |
| 编排与评估 | [排课](methods/programming-rules.md) · [复盘](methods/weekly-review.md) · [恢复](methods/readiness.md) | 当前工作流 |
| 证据库 | [全部来源](evidence/README.md) · [专题解读](evidence/references.md) · [书籍](evidence/references.md#动作与排课参考书籍) | 先查来源状态，再看结论与局限 |
| 个人档案 | [目标和偏好](personal/training-profile.md) · [历史动作](personal/training-exercises.md) · [旧方案](personal/strength-hypertrophy-function.md) · [下背笔记](personal/lbp_mcgill_notes.md) | 个人资料，禁止直接外发 |
| 接口 | [训记使用说明](integrations/xunji-data.md) · [V3 指南](integrations/xunji-api-v3-guide.md) | 本地集成 |
| 维护与检索 | [维护指南](maintenance.md) · [Agent 索引](index.json) · [文献注册表](evidence/studies.json) | 生成、校验与共享边界 |

## 排课前先读

[个人训练档案](personal/training-profile.md)确定时间与反馈背景，[动作要求](exercises/exercise-requirements.md)核对覆盖和组数，[编排规则](methods/programming-rules.md)说明周日流程与交付校验。[训练周时间线](../plan/weeks/README.md)是正式计划与实练的入口。

## 规则维护位置

同一条规则只在下表对应的文件中修改，其他页面引用该处。研究笔记保留证据和示例，历史复盘保留当时的判断。

| 需要更新的内容 | 维护位置 |
|---|---|
| 个人目标、时间、器械偏好与既往反馈 | [个人档案](personal/training-profile.md) |
| 动作分类、覆盖频率、计重和历史别名 | [配置维护指南](../config/README.md) |
| 动作轮换、周量解释与配置表格 | [动作要求](exercises/exercise-requirements.md) |
| 周内排课、动作顺序、准备活动、记录与交付 | [编排规则](methods/programming-rules.md) |
| 强度、加重、减量和恢复判断 | [每周复盘](methods/weekly-review.md#渐进决策表) |
| 周期目标、阶段方向和验收标准 | [当前长周期](../plan/README.md#当前状态) |
| 当周逐组目标、预算、例外和实际反馈 | [时间线](../plan/weeks/README.md)中的计划和配对复盘分别维护 |

## 按问题查资料

| 我想知道 | 先查 | 再查 |
|---|---|---|
| 如何按时间和训练经历选模型 | [选择模型](models/selection.md) | [通用原则](knowledge/principles.md) |
| 怎样找到某篇研究并判断可信度 | [全部来源](evidence/README.md) | [评价方法](evidence/grading.md) |
| 如何跨周期定目标、何时挑战卧推 125 kg | [终身训练框架](../plan/lifetime.md) | [一月挑战条件](../plan/macrocycles/2026-12-14_2027-07-25_strength-macrocycle.md#一月卧推挑战) |
| 身体功能多久测一次，怎么调整练习 | [复测步骤](methods/function-assessment.md) | [测量与风险边界](evidence/references.md#功能测试与伤病风险) |
| 每周一次重单次有多大把握，何时改为隔周 | [证据分层](evidence/references.md#每周一次的证据有多强) | [卧推四周试行](methods/weekly-review.md#卧推四周试行) |
| 胸背能否同日，如何轮换优先项 | [上肢三日波动](methods/programming-rules.md#上肢三日波动) | [三份课表与四项研究](evidence/references.md#胸背同日与上肢三日波动) |
| 周一重卧推和第二次容量卧推怎么分工 | [卧推双课分工](methods/weekly-review.md#卧推双课分工) | [重单次试行](methods/weekly-review.md#卧推四周试行) |
| 什么时候做 Top Single，回退组如何选重 | [重单次与回退组](methods/weekly-review.md#重单次与回退组) | [负荷、余力与直接试验](evidence/references.md#重单次与峰值调整) |
| 怎样判断引体、划船和大剪刀有没有变强 | [力量与背部指标](methods/weekly-review.md#力量与背部指标) | [周复盘模板](../report/templates/week-review.md) |
| 哪一周做 Peaking，如何验收最大力量 | [峰值时间与流程](../plan/macrocycles/2026-12-14_2027-07-25_strength-macrocycle.md#四专项练习与峰值验收) | [减量及测试证据](evidence/references.md#重单次与峰值调整) |
| 如何用 Epley、RIR 和 RPE 反推重量或次数 | [计算示例与操作](methods/load-prescription.md) | [来源与局限](evidence/references.md#估算最大力量与反向配重) |
| 查最近四场、各次数段表现和协同训练量 | [离线分析](../report/README.md#离线趋势报告) | [动作映射与计重](exercises/exercise-requirements.md#实练分类与协同参与) |
| 哪些动作曾引发不适 | [关节反馈时间线](../report/health/joint-history.md) | [个人档案](personal/training-profile.md) |
| 修改后要复查哪些内容 | [一致性复核](methods/programming-rules.md#修改后的一致性复核) | [仓库规则](../AGENTS.md#consistency-review-after-every-change) |
| 计划、打卡和复盘分别写什么 | [周计划与实练记录](methods/programming-rules.md#周计划与实练记录) | [周复盘模板](../report/templates/week-review.md) |
| 下一次加重量、次数还是组数 | [渐进决策表](methods/weekly-review.md#渐进决策表) | [渐进研究与适用条件](evidence/references.md#渐进超负荷与加重时机) |
| 周量够不够，力量和增肌如何兼顾 | [按目标评估](methods/weekly-review.md#按目标评估) | [综述与立场声明](evidence/references.md#系统综述荟萃分析和立场声明) |
| RDL、相扑硬拉与器械臀推怎样搭配 | [髋伸选项](knowledge/hip-extension-and-effort.md) | [研究与适用范围](knowledge/hip-extension-and-effort.md#研究与适用范围) |
| 划船、大剪刀或腿部器械是否太轻 | [RPE 与加档](knowledge/hip-extension-and-effort.md#rpe-与加档) | [复盘方法](methods/weekly-review.md) |
| 哪个动作适合我 | [按肌群选辅项](exercises/accessory-selection.md#增肌候选) | [历年实练动作](personal/training-exercises.md) |
| 下拉换把手或换轨迹会怎样 | [高位下拉](exercises/accessory-selection.md#高位下拉的把手与握法)和[直臂下压](exercises/accessory-selection.md#直臂下压) | [握法实测与解剖](evidence/references.md#高位下拉的把手与握法) |
| 晚上能否练重，离入睡多久合适 | [晚训与睡眠](methods/programming-rules.md#晚训与睡眠) | [晚间运动研究](evidence/references.md#晚间运动与睡眠) |
| 久坐后如何练屈髋和下肢控制 | [周日功能恢复与办公间歇](function/functional-warmups.md#周日屈髋与下肢功能恢复) | [久坐与屈髋功能](evidence/references.md#久坐与屈髋功能) |
| 单腿硬拉和单臂哑铃划船怎么安排 | [单侧训练与轮换](exercises/accessory-selection.md#单侧训练与轮换) | [力量专项性与肌肥大](evidence/references.md#单侧与双侧训练) |
| 卧推回退先加次数还是加重量 | [卧推双课分工](methods/weekly-review.md#卧推双课分工) | [双重渐进与加重时机](evidence/references.md#渐进超负荷与加重时机) |
| 每个动作都要热身吗，哪些辅项可省略 | [主项递增与换项判断](function/functional-warmups.md#换动作时要不要重新热身) | [专项热身的证据边界](function/functional-warmups.md#专项热身的证据边界) |
| 热身如何加入脊柱、肩胛和单腿控制 | [功能热身与证据](function/functional-warmups.md) | [恢复日安排](methods/programming-rules.md) |
| 哥本哈根支撑怎么练、能否预防腹股沟问题 | [入门与替换](exercises/accessory-selection.md#哥本哈根支撑) | [内收力量与腹股沟问题的两项试验](evidence/references.md#哥本哈根支撑与髋内收) |
| 怎样练篮球功能、管理关节负荷 | [膝髋踝与单腿起跳](exercises/accessory-selection.md#膝髋踝长期训练与单腿起跳)、[肘部准备](exercises/accessory-selection.md#肘部活动与伸肘负荷准备) | [篮球证据](evidence/references.md#篮球与膝髋踝训练)、[肘部证据](evidence/references.md#肘部活动与伸肘负荷)、[下背专题笔记](personal/lbp_mcgill_notes.md) |
| 恢复日怎么分配，如何覆盖推拉与手臂 | [周内分配与恢复](knowledge/hip-extension-and-effort.md#周内分配与恢复) | [训练周时间线](../plan/weeks/README.md) |
| 今天是否要减量、减载周怎么排 | [状态采集和基线](methods/readiness.md#基线算法) | [触发条件](methods/readiness.md#触发阈值)、[证据边界](methods/readiness.md#证据边界)与[减载与疲劳管理](evidence/references.md#减载与疲劳管理) |
| 之前为什么这样排 | [历次方案的依据与案例](personal/strength-hypertrophy-function.md) | [计划索引](../plan/README.md)与[历次复盘](../report/weeks/README.md) |
| 数据从哪来，如何核对 | [训记同步、环境与存储](integrations/xunji-data.md) · [V3 接口指南](integrations/xunji-api-v3-guide.md) | [周复盘模板](../report/templates/week-review.md) |

## 怎样读一篇训练研究

1. **先定问题。** 想提高停顿卧推三次组，就查有训练经验者的卧推力量结果。想判断胸肌增长，就查肌厚、横截面积或体积。两种问题需要不同指标。
2. **看人群与对照。** 记录训练经历、样本量、周期、动作、组数、休息和离力竭程度。比较频率时，核对周量是否相近。若研究同时加了频率和组数，就很难分清各自贡献。
3. **看证据能回答到哪一步。** 优先阅读直接相关的系统综述、荟萃分析和循证指南。再用长期对照试验看具体动作。肌电和力臂用于解释动作分工，教材用于辅助排课。检查研究偏倚、撤稿及多篇综述是否重复纳入同一批试验。
4. **读结果和不确定性。** 看两组之间的差值、单位和置信区间。若区间同时容许有益和无效，保留不确定性。网络排名靠前不代表能确定胜过每一种方案。
5. **落到个人训练。** 写清研究支持的方向、个人选择的试用剂量、观察指标和撤回条件。具体公斤数回到同动作记录与当天热身校准。

例如[加次数与加重量的随机试验](https://pubmed.ncbi.nlm.nih.gov/36199287/)研究了有训练经验者的下肢训练，两种策略都能进步。它支持把两种方法列为候选。卧推具体何时加 2.5 kg，仍要看自己的停顿标准和余力。可按[个人试用流程](methods/weekly-review.md#怎样评估一种训练方法)验证。

新来源先登记到[注册表](evidence/studies.json)，再在专题解读或动作库记录适用范围，按[维护指南](maintenance.md)重建索引。
