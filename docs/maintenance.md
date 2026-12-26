# 知识库维护与迁移

[人工导航](README.md) · [Agent 索引](index.json) · [来源目录](evidence/README.md) · [引用规则](evidence/grading.md)

## 查阅

在仓库根目录用 Python 3.12 运行。命令离线读取本地文件，不联网、不读取训练 API 凭据。

```powershell
python3.12 -X utf8 scripts/knowledge.py --search "Top Single"
python3.12 -X utf8 scripts/knowledge.py --search 增肌 --design meta-analysis --year 2022
python3.12 -X utf8 scripts/knowledge.py --search PMID-38970765
python3.12 -X utf8 scripts/knowledge.py --population 健康成人 --status reviewed
python3.12 -X utf8 scripts/knowledge.py --search 33337690 --include-inactive
```

Agent 先匹配 `index.json` 的 questions 与 documents，按相对 docs 的路径和章节加载。用 sources 中的 ID 查询 studies.json，citations 提供反向文件、章节和行号。问题可能指向计划或复盘，按 docs 相对路径解析。检索按关键词交集匹配标题、问题、路径或书目字段，不做语义推断。缺少训练年限或人群资料时不能假定满足特定筛选条件。

## 录入和检查

1. 新增文档时在 docs/README.md 登记直达链接。当前规则只有一处维护，其他页引用。含个人情况的记录放 personal，混合专题仅供本库使用。
2. 新文献先查标识符，再编辑 [studies.json](evidence/studies.json)。优先 PMID，其他论文用 DOI，网页用 WEB，教材用 BOOK。保留原文的确切链接，期刊网页别名放 aliases。设计类别按[评价方法](evidence/grading.md)人工复核。为方便检索加入中文主题、常用缩写。先标 metadata，人工评价后才能标 reviewed。
3. 在适用的专题页写结论、比较人群、局限和实际意义，并添加 Markdown 链接。书籍按题名登记在 references.md 的书籍表。不要直接编辑生成文件。
4. 运行以下命令。检查生成差异，确认历史引用和模板复制后的链接也可用。

```powershell
python3.12 -X utf8 scripts/knowledge.py --write
python3.12 -X utf8 scripts/knowledge.py --check
python3.12 -X utf8 -m unittest discover -s scripts
```

2026-12-26 首次整理使用 Europe PMC 和 Crossref 对照书目，按 PMID、PMCID、DOI 和网页别名去重。类型来自数据库及标题初分，reviewed 的复核范围以 review_scope 字段为准，article 指未进一步细分。PMID 33337690 有撤稿标记，停止用于余力建议。每次外部复核要重新检查撤稿与更正。检查脚本验证本地引用和状态，不会自动核验外站、全文或专家结论。

## 提取给通用模板时

1. 仅将脚本 PUBLIC 白名单作为候选。未列入者默认留在 main。个人档案、健康记录、计划、器械参数、动作别名、接口配置、历史研究解读及本库生成索引均不得直接复制。
2. 在隔离目录逐份检查候选文件。仅选需要的知识页和引用到的有效元数据，保留证据局限，删除任何个人示例和失效链接。检查脚本只能发现部分常见泄露模式，不能替代人工阅读。
3. 重新生成面向模板的相对路径和索引，在独立环境运行匿名示例和测试，确认无个人文件依赖。经明确授权才将审核后的内容作为普通文件加入目标分支。不得合并 main 历史或对外分享个人仓库的访问权。
