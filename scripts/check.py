"""Check the staged edition, including UTF-8 bytes and offline site navigation."""
import ast
import json
import posixpath
import re
import subprocess
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

import yaml
from markdown_it import MarkdownIt


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def git(*args):
    return subprocess.check_output(["git", *args])


class Page(HTMLParser):
    def __init__(self, body):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(body)
        self.close()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id":
                require(value not in self.ids, f"Duplicate id {value}")
                self.ids.add(value)
            if key in ("href", "src"):
                self.links.append(value)


files = {}
data = {}
pages = {}
links = []
md = MarkdownIt("commonmark", {"html": False}).enable("table")
for name in git("ls-files", "-z").decode("utf8").split("\0"):
    if not name:
        continue
    body = git("show", ":" + name).decode("utf8")
    files[name] = body
    require(not re.search(r"\?{3,}|\ufffd|\x00", body), f"Check encoding of {name}")
    if name.endswith(".yaml"):
        data[name] = yaml.safe_load(body)
    elif name.endswith(".py"):
        ast.parse(body, filename=name)
    elif name.endswith(".html"):
        page = pages[name] = Page(body)
        links.extend((name, url) for url in page.links)
    elif name.endswith(".md"):
        require(re.search(r"[\u4e00-\u9fff]", body), f"No Chinese text in {name}")
        for token in md.parse(body):
            for child in token.children or []:
                if child.type in ("link_open", "image"):
                    links.append((name, child.attrGet("href") or child.attrGet("src")))
            if token.type == "fence":
                if token.info == "json":
                    json.loads(token.content)
                if token.info in ("python", "python exercise", "python project"):
                    ast.parse(token.content, filename=name)

index = json.loads(files["docs/search.js"].removeprefix("window.bookIndex="))
links.extend(("docs/index.html", row[0]) for row in index)
for name, url in links:
    parts = urlsplit(url)
    if parts.scheme in ("http", "https"):
        continue
    dest = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(parts.path))) if parts.path else name
    require(dest in files, f"Missing target {name} -> {url}")
    if parts.fragment and dest in pages:
        require(unquote(parts.fragment) in pages[dest].ids, f"Missing anchor {name} -> {url}")

state = data["state/project-state.yaml"]
catalog = data["state/curriculum-state.yaml"]
rows = re.findall(r"^\| (\d\d) \| ([^|]+) \|", files["project/CURRICULUM.md"], re.M)
ids = [f"{i:02}" for i in range(68)]
require([key for key, _ in rows] == list(catalog) == ids, "Chapter order mismatch")
for key, title in rows:
    require(catalog[key]["title"] in title, f"Chapter title mismatch {key}")
review = set()
project_parts = []
for track in state["tracks"]:
    item = data[f"state/{track}.yaml"]
    key = item["chapter"]
    review.add(key)
    require(item["status"] == catalog[key]["status"] == "review", key)
    article, lab, tests, answers = (files[item[k]] for k in ("article", "lab", "test", "answers"))
    require(article.startswith("# " + key) and lab and tests, key)
    lines = lab.splitlines()
    shown = []
    for start, end, block in re.findall(
            r"#### 第 (\d+)–(\d+) 行 · [^\n]+\n\n```python source\n(.*?)\n```", article, re.S):
        a, b = int(start), int(end)
        require(block.splitlines() == lines[a-1:b], f"Source drift {key} lines {a}-{b}")
        shown.extend(n for n in range(a, b+1) if lines[n-1].strip())
    require(shown == [n for n, line in enumerate(lines, 1) if line.strip()], f"Coverage {key}")
    require("```python exercise" in answers, f"Missing exercise {key}")
    for level in ("基础篇", "原理篇", "实践篇", "进阶篇", "架构篇"):
        require(level in article, f"Missing {level} in {key}")
    for i in range(1, 6):
        require(f"L{i}" in article and f"L{i}" in answers, f"Missing L{i} in {key}")
    html = item["article"].replace(".md", ".html")
    require({"lab", "walk", "code", "test", "project", "project-code", "project-test"}
            <= pages[html].ids, html)
    project_parts.extend(re.findall(r"```python project\n(.*?)\n```", article, re.S))
    require('class="tok-' in files[html], f"Missing highlighting in {key}")
require(len(project_parts) == 3 and "\n\n\n".join(project_parts) + "\n" == files["report_demo.py"],
        "The three tutorial blocks must reproduce report_demo.py")
require(review == {k for k in catalog if catalog[k]["status"] != "planned"}, "Review mismatch")
require(len(pages) == data["state/verification.yaml"]["local"]["browser"]["pages"], "Page count")
for asset in ("app.js", "style.css"):
    require(files["website/" + asset] == files["docs/" + asset], f"Stale {asset}")
print(f"UTF-8 OK: {len(files)} files, {len(rows)} chapters, {len(review)} samples, "
      f"{len(pages)} pages, {len(links)} link references checked (external URLs excluded).")
