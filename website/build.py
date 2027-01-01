"""Generate static pages and offline search from tracked, trusted course text."""
import json
import re
import shutil
from html import escape
from pathlib import Path
from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import BashLexer, JsonLexer, PowerShellLexer, PythonLexer, SqlLexer, YamlLexer

root = Path(__file__).resolve().parents[1]
out = root / "docs"
out.mkdir(exist_ok=True, parents=True)
repo = "https://github.com/ocean-wt/Agent-Engineering"
md = MarkdownIt("commonmark", {"html": False}).enable("table")
lessons = {
    "process": ("00", "Process", "计算机和进程", "程序结束后，为什么还能读到刚才的结果？"),
    "paths": ("01", "Working Directory", "Linux 与路径", "同一个程序，换个目录为什么读到了另一份资料？"),
    "records": ("02", "Python", "Python 基础", "从文件读出 12 和 8，为什么相加会得到 128？"),
    "versions": ("03", "Git & GitHub", "Git 与 GitHub", "两个分支都改了同一份报告，原稿还在吗？"),
    "backlog": ("04", "Queue & Set", "数据结构与算法", "同一项工作出现两次，怎样去重又保留先后顺序？"),
    "concurrency": ("05", "Async I/O", "并发基础", "三份资料一起读，先完成的就要排在前面吗？"),
    "http_api": ("06", "HTTP & API", "网络与 API", "同样是连接断开，为什么一次没保存，一次却保存了？"),
    "contracts": ("07", "Data Contract", "数据契约", "工具返回了 20，怎样确认这就是当前任务的页数？"),
    "transactions": ("08", "Transaction", "数据库与事务", "两次写入中间出错，怎样让草稿和回执一起撤回？"),
    "layers": ("09", "Container Layers", "容器与虚拟化", "原实例重启后还能读到草稿，换个实例为什么就没了？"),
    "tokens": ("10", "Tokenization", "语言模型与分词", "五个字符能占几个位置，还够留给答案吗？"),
    "attention": ("11", "Self-Attention", "Transformer 与注意力", "手算两个位置的权重，观察谁能看到未来的信息。"),
    "vectors": ("12", "Vector Search", "向量与检索", "手算三份材料的余弦相似度，看看第一名为什么会变。"),
    "stream": ("13", "Streaming", "模型推理与接口", "同样看到“共20页”，为什么有一次仍要显示未完成？"),
    "loop": ("14", "Agent Loop", "任务循环", "读完两份报告，助手才可以提交合计。"),
    "recovery": ("31", "Harness Core", "断点恢复", "在两次写入之间中断，查明草稿是否已保存。"),
    "sandbox": ("47", "Sandbox", "沙箱执行", "给任务独立的工作目录，让卡住的程序按时退出。"),
    "planning": ("15", "Task Graph", "规划与任务图", "两份资料并行读取，怎样保证到齐后才汇总？"),
    "events": ("32", "Event Replay", "会话与事件系统", "先收到第 3 条消息，怎么补回缺少的第 2 条？"),
    "contexts": ("48", "Browser Context", "云端浏览器", "在本机完成浏览器实验，验证两份草稿互不可见。"),
    "scheduler": ("16", "Scheduling", "Worker 与并发调度", "先做短任务，为什么最后交稿反而晚了？"),
    "leases": ("33", "Worker Lease", "Worker 与工具编排", "已经换人接手，迟到的结果还能写进草稿吗？"),
    "focus": ("49", "Input Focus", "虚拟桌面与移动环境", "准备填标题时弹出新窗口，助手该在哪里停下？"),
    "team": ("17", "Multi-Agent", "多 Agent 编排", "收到两封同意消息，为什么还要等另一名复核者？"),
    "handoff": ("34", "Handoff", "上下文与执行交接", "任务恢复后，怎样找回昨天核准的那版资料？"),
    "access": ("50", "Files & Network", "文件系统和网络", "只要生成预览，助手究竟需要哪些读写和联网权限？"),
    "history": ("18", "State Replay", "长程状态", "断线三天后，应该继续、重试还是先查账？"),
    "registry": ("35", "Tool Registry", "工具平台", "工具升级或权限撤回后，旧调用会在哪一步停下？"),
    "boot": ("51", "MicroVM", "虚拟机与 MicroVM", "来宾内核已经启动，为什么还要等应用就绪？"),
    "assembly": ("19", "Context Assembly", "上下文组装", "资料中写着“马上发布”，助手应该听谁的？"),
    "compression": ("20", "Context Budget", "压缩与预算", "只留最近几行，用户最早提出的两条要求还在吗？"),
    "adapters": ("36", "Model Adapter", "模型适配器", "把两种流式回复翻译成统一事件，保留停止原因。"),
    "pool": ("52", "Sandbox Pool", "沙箱池与快照", "提前准备好环境，怎样避免把旧草稿交给下一位？"),
    "rerank": ("21", "Hybrid Retrieval", "检索与重排", "命中旧条款时，怎样证明引用仍然有效？"),
    "memory": ("22", "Memory Admission", "记忆写入", "这次只要摘要，能不能记成长期偏好？"),
    "routing": ("37", "Model Routing", "模型路由与降级", "首选模型停机，能把私有报告发往云端吗？"),
    "receipts": ("38", "Service Receipts", "外部服务集成", "保存超时后，哪一张回执能证明草稿已保存？"),
    "retry": ("53", "Retry Budget", "工具可靠性", "一次查询允许等多久，什么时候应停止重试？"),
    "checkpoint": ("54", "Durable Checkpoints", "长任务与状态存储", "任务换人后，怎样保住进度并拒绝迟到的提交？"),
}
report = ("loop", "recovery", "sandbox")
pages = {"project/CURRICULUM.md": "map", "project/RESEARCH.md": "research"}
for key in lessons:
    pages[f"docs/{key}.md"] = key
    pages[f"solutions/{key}.md"] = key + "-answers"
search = []
for name in ("app.js", "style.css"):
    shutil.copyfile(root / "website" / name, out / name)


def write(page, title, content):
    (out / (page + ".html")).write_text(f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Agent Engineering</title>
<link rel="stylesheet" href="style.css"><script src="search.js" defer></script>
<script src="app.js" defer></script></head>
<body><a class="skip" href="#main">跳到正文</a><header><div class="bar">
<a class="brand" href="index.html"><span aria-hidden="true">∴</span> Agent Engineering</a>
<nav aria-label="主导航"><a href="map.html">课程地图</a><a href="research.html">源码研究</a>
<a href="{repo}">GitHub ↗</a></nav>
<search><input id="q" aria-label="搜索教材" placeholder="搜索教材  /" type="search" autocomplete="off">
<div id="results" hidden></div></search>
<button class="theme" type="button" aria-label="切换明暗模式">◐</button>
</div></header><main id="main">{content}</main>
<footer>Agent Engineering　 /　 个人智能体系统工程　 ·　 自学版 <a href="#main">返回顶部 ↑</a></footer>
</body></html>""", encoding="utf8", newline="\n")


def diagram(k):
    # The same three-stage path appears in the course overview and live steps.
    names = {"loop": ["策略", "读取", "核验"], "recovery": ["登记", "事务", "回执"],
             "sandbox": ["分配", "执行", "清理"],
             "process": ["启动", "退出", "重读"], "paths": ["定位", "拼接", "读取"],
             "records": ["检查", "登记", "求和"], "planning": ["建图", "就绪", "汇合"],
             "events": ["登记", "补齐", "回放"], "contexts": ["创建", "验证", "回收"],
             "versions": ["暂存", "提交", "核对"], "backlog": ["去重", "出队", "完成"],
             "concurrency": ["启动", "等待", "收尾"], "scheduler": ["入队", "派发", "统计"],
             "leases": ["领取", "续期", "回写"], "focus": ["定位", "比对", "决策"],
             "http_api": ["请求", "登记", "回执"], "contracts": ["解码", "结构", "归属"],
             "transactions": ["查重", "写入", "提交"], "team": ["分工", "复核", "交稿"],
             "handoff": ["快照", "取回", "核验"], "access": ["申请", "判断", "执行"],
             "layers": ["创建", "写入", "重建"], "tokens": ["切分", "编码", "预算"],
             "attention": ["打分", "遮罩", "混合"], "history": ["意图", "核对", "决策"],
             "registry": ["发现", "调用", "校验"], "boot": ["准备", "启动", "探测"],
             "vectors": ["缩放", "打分", "排序"], "stream": ["收包", "拼接", "结束"],
             "assembly": ["规则", "取材", "核对"], "compression": ["预算", "选取", "验收"],
             "adapters": ["识别", "增量", "终态"], "pool": ["预热", "领取", "清理"],
             "rerank": ["召回", "融合", "引用"],
             "memory": ["提取", "核准", "写入"],
             "routing": ["筛选", "比较", "决策"],
             "receipts": ["查账", "验收", "处置"],
             "retry": ["调用", "等待", "收尾"],
             "checkpoint": ["领取", "续跑", "提交"]}[k]
    return '<div class="path">' + "".join(
        f'<span data-node="{i}"><i>{i+1}</i>{name}</span>' for i, name in enumerate(names)
    ) + '</div>'


cards = {}
numbers = {name: f"{i:02}" for i, name in enumerate(lessons, 1)}
for k, (ch, en, title, desc) in lessons.items():
    num = numbers[k]
    cards[k] = f"""<a class="card {k}" href="{k}.html"><div class="eyebrow">{num}　/　CH.{ch}
    <b aria-hidden="true">↗</b></div>{diagram(k)}<h3>{title}</h3><strong>{en}</strong>
    <p>{desc}</p><span class="go">阅读与实验　→</span></a>"""
groups = [
    ("01", "从零开始", "打开终端，读写文件，学会校验数据", ("process", "paths", "records")),
    ("02", "学会协作与并发", "保存版本，管理待办，让独立的等待重叠", ("versions", "backlog", "concurrency")),
    ("03", "让数据可靠地交接", "从收到请求到核对字段，再到事务提交", ("http_api", "contracts", "transactions")),
    ("04", "认识运行环境与模型", "画文件边界，计算 token 预算，手推注意力", ("layers", "tokens", "attention")),
    ("05", "从检索到生成", "核对资料顺序，追踪流式响应的每一段", ("vectors", "stream")),
    ("06", "做一个报告助手", "核验、保存、预览，串起一个完整程序", report),
    ("07", "深入三个工程专题", "从依赖、顺序和隔离入手排查故障", ("planning", "events", "contexts")),
    ("08", "给任务分配执行者", "比较调度顺序，检查回写资格和输入焦点", ("scheduler", "leases", "focus")),
    ("09", "让多个角色安全协作", "收集意见，找回原版，限制文件与网络权限", ("team", "handoff", "access")),
    ("10", "判断何时可以继续", "重放历史，校验工具，找到冷启动的关键路径", ("history", "registry", "boot")),
    ("11", "为模型准备上下文", "区分材料与指令，检查压缩后保留了什么", ("assembly", "compression")),
    ("12", "接入模型与执行环境", "对齐终止信号，检查沙箱的交接边界", ("adapters", "pool")),
    ("13", "核实证据与记忆来源", "判断引用是否有效，确认偏好该不该保存", ("rerank", "memory")),
    ("14", "选模型，查回执", "核对处理范围与预算，拦截过期结果", ("routing", "receipts")),
    ("15", "从失败处继续", "计算重试上限，让接手的人从正确步骤继续", ("retry", "checkpoint")),
]
catalog = "".join(
    f'<section class="course-group"><div class="titleline"><h2>{number}　{title}</h2>'
    f'<span>{hint}</span></div><div class="cards">{"".join(cards[k] for k in keys)}</div></section>'
    for number, title, hint, keys in groups)
write("index", "首页", f"""<div class="home"><section class="hero">
<div><div class="eyebrow"><i class="dot"></i> 中文工程教材　 /　 已上线 {len(lessons)} 章</div>
<h1>从一次任务读懂<br>个人智能体<span>。</span></h1>
<p>从第一次打开终端，到写出能恢复的报告助手。<br>用两份虚构的资料，学会验证、恢复和隔离。</p>
<a class="primary" href="process.html">从第 00 章开始　 ↗</a> <a class="secondary" href="map.html">查看五卷目录 →</a></div>
<figure><svg viewBox="0 0 460 288" role="img" aria-label="两份资料 A 十二页和 B 八页经核验进入草稿，合计二十页">
<defs><pattern id="grid" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#729c91" opacity=".45"/></pattern></defs>
<rect width="460" height="288" rx="20" fill="url(#grid)"/>
<g fill="none" stroke="#4c9183" stroke-width="2.5"><path d="M117 74H150Q169 74 169 96V122Q169 144 190 144H344M117 214H150Q169 214 169 190V161Q169 144 190 144"/><path d="M331 137L340 144 331 151"/></g>
<g fill="#fffefa" stroke="#215a50" stroke-width="2"><rect x="33" y="29" width="86" height="90" rx="11"/><rect x="33" y="169" width="86" height="90" rx="11"/></g>
<g font-family="monospace" fill="#215a50" font-size="16"><text x="49" y="57">A / 12</text><text x="49" y="197">B / 08</text></g>
<path d="M49 74h50M49 86h36M49 98h43M49 214h46M49 226h54M49 238h32" stroke="#a0bcb4" stroke-width="4" stroke-linecap="round"/>
<circle cx="232" cy="144" r="49" fill="#dbefe5" stroke="#337866" stroke-width="2"/>
<circle cx="232" cy="144" r="34" fill="#166451"/><path d="M217 145l10 10 21-23" fill="none" stroke="white" stroke-width="5" stroke-linecap="round"/>
<rect x="349" y="99" width="81" height="102" rx="10" fill="#c97a4a"/><rect x="341" y="90" width="81" height="102" rx="10" fill="#ffdda2" stroke="#985630" stroke-width="2"/>
<text x="382" y="144" font-size="34" font-weight="bold" fill="#653c25" text-anchor="middle">20</text>
<text x="382" y="168" font-size="14" fill="#653c25" text-anchor="middle">总页数</text></svg></figure></section>
{catalog}</div>""")

lexers = {"python": PythonLexer, "bash": BashLexer, "powershell": PowerShellLexer, "sql": SqlLexer,
          "json": JsonLexer, "yaml": YamlLexer}
formatter = HtmlFormatter(nowrap=True, classprefix="tok-")


def code_block(code, language, first=None):
    # Format the whole snippet so a multiline string keeps its colour across lines.
    if language in lexers:
        lexer = lexers[language](stripnl=False, ensurenl=False)
        markup = highlight(code, lexer, formatter)
        if not code.endswith("\n"):
            markup = markup.removesuffix("\n")
    else:
        language, markup = "text", escape(code)
    if first is not None:
        rows = markup.splitlines(keepends=True)
        markup = "".join(f'<span data-line="{n}"><span>{row}</span></span>'
                         for n, row in enumerate(rows, first))
    label = {"python": "Python", "bash": "终端", "powershell": "PowerShell", "sql": "SQL",
             "json": "JSON", "yaml": "YAML", "text": "文本"}[language]
    return (f'<pre data-label="{label}"><code class="language-{language}">'
            f'{markup}</code></pre>\n')


def render_snippet(tokens, i, options, env):
    token = tokens[i]
    first = None
    if token.info == "python source":
        first = int(re.match(r"第 (\d+)–", tokens[i-2].content).group(1))
    return code_block(token.content, (token.info or "text").split()[0], first)


md.renderer.rules["fence"] = render_snippet

for path, page in pages.items():
    source = root / path
    text = source.read_text(encoding="utf8")
    title = text.splitlines()[0][2:]
    k = page.split("-")[0]
    toc, section, sub = [], "main", 0
    tokens = md.parse(text)
    for i, t in enumerate(tokens):
        if t.type == "heading_open" and t.tag == "h2":
            section = "s" + str(len(toc))
            t.attrSet("id", section)
            label = tokens[i+1].content
            toc.append(f'<a href="#{section}">{escape(label)}</a>')
        if t.type == "heading_open" and t.tag == "h3" and page in lessons:
            sub += 1
            label = tokens[i+1].content
            section = "walk" if label == "跟着行号读完整程序" else f"part{sub}"
            if label.startswith(("串联项目 ", "项目练习 ·")):
                section = "project"
            t.attrSet("id", section)
        if t.type == "inline":
            search.append([page + ".html#" + section, title, t.content])
            for link in t.children or []:
                if link.type != "link_open":
                    continue
                href = link.attrGet("href")
                if "://" in href:
                    continue
                dest = (source.parent / href).resolve().relative_to(root).as_posix()
                if dest in pages:
                    url = pages[dest] + ".html"
                elif dest in ("report_demo.py", "tests/test_report.py") and page in lessons:
                    url = "#project-code" if dest == "report_demo.py" else "#project-test"
                elif dest.endswith(".py") and page in lessons:
                    url = "#code" if dest.startswith("labs/") else "#test"
                else:
                    url = repo + "/blob/main/" + dest
                link.attrSet("href", url)
    body = md.renderer.render(tokens, md.options, {})
    body = body.replace("<table>", '<div class="scroll" tabindex="0" role="region" aria-label="表格"><table>').replace("</table>", "</table></div>")
    before, after, extras = "", "", ""
    if page in lessons:
        ch, en, cn, desc = lessons[k]
        num = numbers[k]
        before = f'<div class="eyebrow">实验 {num}　/　{en}　 ·　 CH.{ch}</div>'
        extras = ('<a href="#lab">交互实验</a><a href="#walk">逐行讲解</a><a href="#project">项目练习</a>'
                  '<a href="#code">完整程序</a><a href="#test">自动测试</a>')
        before += f'<details class="mobile-toc"><summary>本章目录</summary>{"".join(toc)}</details>'
        panel = f"""<section id="lab" data-lab="{k}"><div class="titleline"><h2>交互实验</h2>
        <span>浏览器模拟 · 不执行系统操作</span></div>
        <div class="controls"><label>场景 <select id="mode"></select></label>
        <button type="button" id="reset">重置</button>
        <button type="button" class="primary" id="next">下一步 →</button></div>
        {diagram(k)}<div id="event" role="status"></div><ol id="history"></ol></section>"""
        body = body.replace('<h2 id="s2">',panel+'<h2 id="s2">',1)
        for folder, anchor, label in [("labs","code","完整程序"),("tests","test","自动测试")]:
            code = (root / folder / (("test_" if folder=="tests" else "") + k + ".py")).read_text(encoding="utf8")
            body += f'<details id="{anchor}"><summary>{label} · {folder}</summary>{code_block(code, "python", 1)}</details>'
        for filename, anchor, label in [
            ("report_demo.py", "project-code", "串联项目成品"),
            ("tests/test_report.py", "project-test", "集成测试"),
        ]:
            if k not in report:
                continue
            code = (root / filename).read_text(encoding="utf8")
            body += (f'<details id="{anchor}"><summary>{label} · {filename}</summary>'
                     f'{code_block(code, "python", 1)}</details>')
        sequence = list(cards) + ["map"]
        nxt = sequence[sequence.index(k) + 1]
        after = f'<a class="primary" href="{nxt}.html">{"下一课" if nxt!="map" else "课程总览"} →</a>'
    home = '<a href="index.html">← 返回首页</a>'
    sections = "".join(f'<a href="{name}.html" {"aria-current=page" if name==k else ""}>{row[0]}　{row[2]}</a>' for name,row in lessons.items())
    write(page,title, f"""<div class="layout"><aside><nav aria-label="课程导航">{home}<strong>本页目录</strong>{extras}{''.join(toc)}
    <strong>已上线章节</strong><div class="chapter-list">{sections}</div></nav></aside>
    <article>{before}{body}{after}</article></div>""")
(out / "search.js").write_text("window.bookIndex="+json.dumps(search,ensure_ascii=False),encoding="utf8")
print("Built", len(pages)+1, "pages at", out)
