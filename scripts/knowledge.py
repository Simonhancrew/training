"""Offline documentation map, evidence register and sharing checks."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REGISTRY = DOCS / "evidence/studies.json"
CATALOG = DOCS / "evidence/README.md"
INDEX = DOCS / "index.json"
# Deny by default. These are candidates for review, never an instruction to publish.
PUBLIC = {"knowledge/principles.md", "models/selection.md", "evidence/grading.md",
          "evidence/studies.json", "function/selection.md", "exercises/selection.md"}
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\n]+)\)")
SENSITIVE = re.compile(
    r"(?i)((?<![a-z])[a-z]:[\\/]|/users/|/home/|\.env\b|xjllm_|bearer\s+\S+|api[_-]?key\s*[:=]|"
    r"\b[\w.-]+@[\w.-]+\.[a-z]+|(?<!\d)1[3-9]\d{9}(?!\d)|"
    r"本人|我的|个人档案|既往反馈|训练日志|个人纪录|受伤史|家庭住址|"
    r"\b(?:data|plan|report|personal|integrations|config)/|20\d\d-\d\d-\d\d.{0,20}(?:kg|公斤))")
INACTIVE = {"retracted", "hold"}


def fail(message):
    raise ValueError(message)


def read(path):
    return path.read_text(encoding="utf8")


def slug(s):
    return re.sub(r"[^\w-]", "", s.lower().replace(" ", "-"))


def normalize(url):
    return url.rstrip("/").casefold()


def registry(items):
    sources, urls = {}, {}
    for item in items:
        key = item["id"]
        if not re.fullmatch(r"PMID-\d+|DOI-10\.\d+/.+|(?:WEB|BOOK)-[\w-]+", key):
            fail("未知标识符 " + key)
        if key in sources or not all(item.get(k) for k in ("title", "design", "topics", "status")):
            fail(f"重复 ID 或缺少元数据 {key}")
        if item["status"] not in {"metadata", "reviewed"} | INACTIVE:
            fail(f"未知来源状态 {key}")
        if item["status"] == "reviewed":
            for field in "population comparison outcome finding limitations certainty reviewed_on".split():
                if not item.get(field):
                    fail(f"{key} 缺少 {field}")
        sources[key] = item
        forms = list(item.get("aliases", []))
        if item.get("url"):
            forms.append(item["url"])
        elif item["design"] != "book":
            fail(f"缺少来源 URL {key}")
        if key.startswith("PMID-"):
            forms.append("https://pubmed.ncbi.nlm.nih.gov/" + key[5:])
        if item.get("pmcid"):
            forms.append("https://pmc.ncbi.nlm.nih.gov/articles/" + item["pmcid"])
        if item.get("doi"):
            forms.append("https://doi.org/" + item["doi"])
        for form in forms:
            url = normalize(form)
            if url in urls and urls[url] != key:
                fail(f"重复来源 {key} / {urls[url]}")
            urls[url] = key
    return sources, urls


def check_share(path, text):
    if path not in PUBLIC or SENSITIVE.search(text):
        fail(f"共享候选范围或隐私检查失败 {path}")
    for _, link in LINK.findall(text):
        if link.startswith(("https://", "#")):
            continue
        target = (DOCS / path).parent.joinpath(link.split("#")[0]).resolve()
        if not target.is_relative_to(DOCS) or target.relative_to(DOCS).as_posix() not in PUBLIC:
            fail(f"共享页引用非共享文件 {path}")


def check_links(path, text):
    parent = path.parent
    if path.name in ("week.md", "week-review.md") and parent.name == "templates":
        parent = parent.parent / "weeks/2000"
    for _, link in LINK.findall(text):
        if link.startswith(("https://", "http://")) or "YYYY" in link:
            continue
        rel, _, anchor = unquote(link).partition("#")
        target = (parent / rel).resolve() if rel else path
        if not target.is_relative_to(ROOT) or not target.exists():
            fail(f"失效链接 {path.name} → {link}")
        if anchor and anchor not in {slug(x) for x in re.findall(r"^#+ (.+)$", read(target), re.M)}:
            fail(f"失效锚点 {path.name} → {link}")


def build():
    items, urls = registry(json.loads(read(REGISTRY)))
    for path in sorted(PUBLIC):
        check_share(path, read(DOCS / path))
    files = sorted(p for p in DOCS.rglob("*.md") if p != CATALOG)
    home = read(DOCS / "README.md")
    linked = {link.split("#")[0] for _, link in LINK.findall(home)}
    docs, citations, questions = [], defaultdict(list), []
    for path in files:
        name = path.relative_to(DOCS).as_posix()
        if name != "README.md" and name not in linked:
            fail("首页未收录 " + name)
        lines = read(path).splitlines()
        section, headings, ids = "", [], []
        for number, line in enumerate(lines, 1):
            if line.startswith(("## ", "### ")):
                section = line.lstrip("# ")
                headings.append(section)
            links = LINK.findall(line)
            if name == "README.md" and section == "按问题查资料" and line.startswith("| ") and links:
                questions.append({"question": line.split("|")[1].strip(), "links": [l for _, l in links]})
            for _, url in links:
                if not url.startswith(("http://", "https://")):
                    continue
                key = urls.get(normalize(url))
                if not key:
                    fail(f"未登记文献 {name}:{number} {url}")
                if items[key]["status"] in INACTIVE:
                    fail(f"引用已停用来源 {name}:{number} {key}")
                ids.append(key)
                citations[key].append({"file": name, "section": section, "line": number})
        scope = "candidate" if name in PUBLIC else "private" if name.startswith("personal/") else "local"
        docs.append(dict(path=name, title=lines[0].lstrip("# "), scope=scope,
                         sections=headings, sources=sorted(set(ids))))
    for key, item in items.items():
        if item["design"] == "book":
            citations[key].append(dict(file="evidence/references.md", section="动作与排课参考书籍"))
        elif key not in citations and item["status"] not in INACTIVE:
            fail(f"有效来源缺少专题引用 {key}")
    return items, dict(documents=docs, questions=questions, citations=dict(sorted(citations.items())),
                       registry="evidence/studies.json", catalog="evidence/README.md")


def catalog(items, data):
    lines = ["# 来源目录", "", "[知识库](../README.md) · [专题解读](references.md) · [如何评价](grading.md) · [维护与检索](../maintenance.md)", "",
             "由注册表生成。metadata 仅表示已收录，不能据此认定证据可靠。reviewed 表示已记录人工评价。停用条目不得用于编排。", ""]
    for heading, group in [("研究论文", ("PMID-", "DOI-")), ("机构资料与公开课表", ("WEB-",)), ("教材", ("BOOK-",)), ("停用来源", ())]:
        rows = []
        for key, it in sorted(items.items(), key=lambda pair: -int(pair[1].get("year") or 0)):
            inactive = it["status"] in INACTIVE
            if (group and (inactive or not key.startswith(group))) or (not group and not inactive):
                continue
            title = it["title"].replace("|", "／")
            source = f'[{title}]({it["url"]})' if it.get("url") else title
            refs = dict.fromkeys((c["file"], c["section"]) for c in data["citations"].get(key, []))
            links = " · ".join(f'[{section or Path(f).stem}](../{f}' +
                              (f'#{slug(section)}' if section else '') + ')' for f, section in refs)
            rows.append(f'| {key} | {it.get("year") or "—"} | {source} | {it["design"]} | {"、".join(it["topics"])} | {it["status"]} | {links or "—"} |')
        lines += [f"## {heading}（{len(rows)}）", "", "| ID | 年份 | 来源 | 类型 | 主题 | 状态 | 相关章节 |",
                  "|---|---|---|---|---|---|---|", *rows, ""]
    return "\n".join(lines)


def matches(value, terms):
    haystack = json.dumps(value, ensure_ascii=False).casefold()
    return all(word in haystack for word in terms)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    ap.add_argument("--search", default="")
    ap.add_argument("--design")
    ap.add_argument("--population", help="Filter only explicitly recorded populations")
    ap.add_argument("--status", choices=["metadata", "reviewed", "hold", "retracted"])
    ap.add_argument("--year", type=int, help="Earliest publication year")
    ap.add_argument("--include-inactive", action="store_true")
    args = ap.parse_args()
    items, data = build()
    outputs = {INDEX: json.dumps(data, ensure_ascii=False, indent=2) + "\n", CATALOG: catalog(items, data)}
    for path, content in outputs.items():
        if args.write:
            path.write_text(content, encoding="utf8")
        elif not path.exists() or read(path) != content:
            fail(f"索引与来源不一致，请运行 --write：{path.name}")
    tracked = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard", "*.md"],
                                      cwd=ROOT).decode().splitlines()
    for name in tracked:
        path = ROOT / name
        if path.exists():
            check_links(path, read(path))
    filters = args.design or args.year or args.population or args.status
    if not (args.search or filters):
        print(f'OK: {len(data["documents"])} pages, {len(data["questions"])} questions, {len(items)} sources, {len(PUBLIC)} sharing candidates')
        return
    terms = args.search.casefold().replace("top single", "topsingle").split()
    if terms and not filters:
        for q in data["questions"]:
            if matches(q["question"].casefold().replace("top single", "topsingle"), terms):
                print(q["question"], *q["links"])
        for doc in data["documents"]:
            if matches([doc["title"], doc["sections"], doc["path"]], terms):
                print(doc["scope"], doc["path"])
    for key, item in items.items():
        if item["status"] in INACTIVE and not (args.include_inactive or args.status in INACTIVE):
            continue
        if args.status and args.status != item["status"]:
            continue
        if args.population and args.population.casefold() not in item.get("population", "").casefold():
            continue
        if args.design and item["design"] != args.design:
            continue
        if args.year and (item.get("year") or 0) < args.year:
            continue
        if matches(item, terms):
            print(key, item["status"], item["title"], item.get("url", ""))
            for ref in data["citations"].get(key, []):
                print(" ", ref["file"], ref.get("line", ""), ref["section"])


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as err:
        raise SystemExit(str(err))
