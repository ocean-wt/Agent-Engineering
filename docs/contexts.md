# 48｜云端浏览器，开两个标签页能隔开两份草稿吗

> 甲让助手填写 25 页的周报。乙随后打开同一个网站，输入框里还有 25。到底需要新开一个标签页，一个浏览器上下文，还是一台独立电脑？

建议先读 [第 47 章](sandbox.md)。网页提供零安装的预测练习。动手部分使用本机 Edge 和 Playwright Python 1.55.0，网页内容由实验自己提供。只用虚构文字，不需要云账号和真实个人数据。

## 🟢 基础篇 · 先给浏览器里的对象画一张座位表

设想一家图书馆有一台电脑，两位读者分别使用不同的临时工作区。甲同时打开两本书，它们仍能看到甲的便签。乙需要自己的便签盒。这个类比解释了谁与谁共享信息，但没有说明电脑本身的访问权限。

- **Browser** 是自动化程序控制的浏览器实例。浏览器内部可能有多个操作系统进程。
- **BrowserContext** 是一组页面使用的浏览环境。给两个任务分配不同的新上下文，可以分别管理各自的临时站点数据。
- **Page** 是一个页面，通常对应标签页。关掉一个页面，容纳它的上下文可能仍在。
- **源（Origin）** 由协议、主机和端口共同确定。两个不同路径可以属于同一个源。
- **localStorage** 是网页按键保存文字的一种存储。这里的键叫 draft，值是字符串 pages=25。清空输入框与清理站点存储是两件事。

请在纸上画两个框 A 和 B，在 A 里画两个标签页，在 B 里画一个。给三个页面填同一个网址。只在 A 的第一页写草稿。现在预测另两页能看见什么。

## 🔵 原理篇 · 只改变上下文，固定其他条件

```text
浏览器实例
├─ 上下文 A · 同一个源
│  ├─ 页面 1 写 draft = pages=25
│  └─ 页面 2 读 draft → pages=25
└─ 上下文 B · 同一个源
   └─ 页面 3 读 draft → 没有值
```

如果甲访问周报网站，乙访问完全不同的网站，即使两人使用同一上下文，也可能读不到对方的数据。这样的实验无法证明上下文隔离生效。为了排除混淆，保持网址、键、浏览器和读取方式相同，只改变一个条件。

需要两条证据。A 的第二页能读到 25，证明写入确实发生、键名也正确。B 读不到它，才说明在这个对照中换上下文改变了结果。若两边都读不到，可能只是网页还没打开或写入失败。若两边都读到，需要先检查创建第三页时传入的是 A 还是 B。

### 远程运行多出哪些问题

把浏览器搬到另一台机器，用户电脑发出的是控制请求。服务要先确认任务有权使用环境，分配有到期时间的使用权，启动浏览器，创建上下文，执行任务，回收资源。控制连接中断时，远端浏览器仍可能在运行。客户端没收到响应，不能直接判定远端已经关闭。

## 🟡 实践篇 · 在本机做一次可重复的隔离对照

下面使用 Windows PowerShell、Python 3.10+ 和已经安装的 Edge。首次下载 Python 依赖需要网络，执行实验时页面请求由本地处理。没有 Edge 时可以先看网页模拟和下面的预期值。不要用日常浏览器的个人资料目录代替临时上下文。

在仓库根目录打开 PowerShell，先准备一次依赖。前四行定义本次终端使用的临时位置，最后一行把包装进仓库下的专用目录。其他章节无需安装此包。

```powershell
$local = Join-Path (Get-Location) '.local'
$env:TEMP = $env:TMP = Join-Path $local 'tmp'
$env:PYTHONPATH = Join-Path $local 'browser-packages'
New-Item -ItemType Directory -Force -Path $env:TEMP
python -B -m pip install --no-compile --target $env:PYTHONPATH --cache-dir "$local/cache/pip" playwright==1.55.0
```

依赖已装好时，新终端只需重设上面的路径，再执行下面三行。测试需显式选择运行，避免普通 Python 课程自动拉起浏览器。

```powershell
python -B labs/contexts.py
$env:PA_BROWSER_TESTS = '1'
python -B -m unittest discover -s tests -p test_contexts.py -v
```

预期输出如下。默认无窗口运行，等待浏览器退出后再判断是否结束。测试末尾应报告 5 项成功，若显示 skipped，先核对是否在同一终端设置了开关。

```text
('pages=25', None)
open contexts 0
```

第一项是 A 的另一页，第二项是 B 的页。网页中没有这个键时返回 null，转换到 Python 是 None。最后一行表示当前实例已登记的上下文数归零，不能凭这个数字推断宿主机没有残余文件。

### 跟着行号读完整程序

对照 [实验文件](../labs/contexts.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–12 行 · 谁负责释放工作区

```python source
from contextlib import contextmanager


@contextmanager
def workspace(browser):
    context = browser.new_context(service_workers="block")
    try:
        context.route("**/*", lambda route: route.fulfill(
            status=200, content_type="text/html", body="<title>Demo</title>"))
        yield context
    finally:
        context.close()
```

- **1 行**　导入 contextmanager，帮助我们把申请和回收写在同一个地方。
- **4–6 行**　装饰器让 workspace 可供 with 使用。每次申请一个新的非持久化上下文。禁用 Service Worker，避免后台站点脚本干扰拦截对照。
- **7–9 行**　创建页面之前就安装路由。匹配请求时直接返回一份固定 HTML，页面标题是 Demo。这个测试夹具只用于本地实验，不能当作系统网络边界。
- **10 行**　yield 临时把上下文交给调用者，离开 with 时从此处继续。
- **11–12 行**　即使使用者抛出普通异常也会尝试关闭。若进程被强制结束，仍需外部回收。

#### 第 15–18 行 · 把网址固定住

```python source
def open_page(context):
    page = context.new_page()
    page.goto("https://lesson.invalid/")
    return page
```

- **15–16 行**　调用传入上下文的 new_page，明确这个页面归谁。
- **17 行**　导航到保留的示例域名，响应由前面的路由提供。所有页面都使用同一地址。
- **18 行**　将页面对象交回，调用者通过它读取和写入虚构资料。

#### 第 21–28 行 · 一组共享，一组隔离

```python source
def inspect(browser):
    with workspace(browser) as a, workspace(browser) as b:
        first = open_page(a)
        first.evaluate("localStorage.setItem('draft', 'pages=25')")
        same = open_page(a)
        other = open_page(b)
        query = "localStorage.getItem('draft')"
        return same.evaluate(query), other.evaluate(query)
```

- **21–22 行**　同时申请两个工作区，退出时先关闭 B 再关闭 A。
- **23–24 行**　打开第一页，在该页运行固定的 JavaScript，将一条普通草稿写入站点存储。
- **25–26 行**　第二页属于 A，第三页属于 B。这两个参数是对照实验的关键。
- **27–28 行**　对两个页面使用同一个读取表达式。先求出结果，再退出上下文，最后把这一对值交给外部。

#### 第 31–40 行 · 检查清理发生在什么时候

```python source
if __name__ == "__main__":
    from playwright.sync_api import sync_playwright

    with sync_playwright() as api:
        browser = api.chromium.launch(channel="msedge")
        try:
            print(inspect(browser))
            print("open contexts", len(browser.contexts))
        finally:
            browser.close()
```

- **31–34 行**　只在直接执行时启动同步版 Playwright。没有安装浏览器依赖时，导入本章函数仍然可行。
- **35 行**　指定已安装的 Edge 通道。本例启动一个新的受控实例。
- **36–38 行**　inspect 返回之前已关闭两个工作区，此时检查数量。若在 inspect 内部检查，可能仍有两个。
- **39–40 行**　最后释放浏览器实例。清理任务上下文和关闭共享浏览器在生产上属于不同职责。

### 项目练习 · 模拟用户中途取消

将下面的片段保存为根目录的 `my_cancel.py`。在准备好依赖的同一终端运行 `python -B my_cancel.py`。故意在页面打开后抛出异常，先预测 except 分支里的数字。

```python
from playwright.sync_api import sync_playwright
from labs.contexts import workspace, open_page

with sync_playwright() as api:
    browser = api.chromium.launch(channel="msedge")
    try:
        with workspace(browser) as ctx:
            page = open_page(ctx)
            raise RuntimeError("cancelled")
    except RuntimeError as error:
        print(error, page.is_closed(), len(browser.contexts))
    finally:
        browser.close()
```

预期得到 `cancelled True 0`。调用者开始处理异常时，内层 with 已经完成清理。将抛异常的行换成 `page.close()` 和 `print(len(browser.contexts))`，在 with 内部打印应为 1。关页不等于退还工作区。

## 🟠 进阶篇 · 从 Python 客户端查清谁创建了上下文

打开 [Playwright Python v1.55.0 的 167–180 行](https://github.com/microsoft/playwright-python/blob/4a03d717fa82f1daed6d5f1dab505e8cd06aa8f2/playwright/_impl/_browser.py#L167-L180)。客户端先准备参数，通过通道发出 newContext，再把返回通道转换为上下文对象。客户端对象只是控制入口，不能据此推断后台在哪一台机器执行。

继续读 [第 221–230 行](https://github.com/microsoft/playwright-python/blob/4a03d717fa82f1daed6d5f1dab505e8cd06aa8f2/playwright/_impl/_browser.py#L221-L230)。直接调用 browser.new_page 的快捷方式会先创建一个上下文，再建页面并记录归属关系。我们刻意调用 context.new_page，才能在 A 内再开同组页面。方法名相似，接收对象不同，生命周期就不同。

在 `python -B -m pdb labs/contexts.py` 输入 `b 28`、`c`、`p len(a.pages)`、`p len(b.pages)`，预计分别为 2 和 1。继续运行到结束，再查看 open contexts。若遇到 ModuleNotFoundError，先检查 PYTHONPATH。若浏览器启动阶段报找不到可执行文件，检查 Edge 安装，路由配置此时还没有执行。

## 🔴 架构篇 · 什么时候需要更强的边界

假设一套浏览器进程固定占 300 MiB，每个任务上下文增加 40 MiB。10 个任务共用一套约占 700 MiB，分成十套约占 3400 MiB。这只是容量模型，网页内存、进程数和共享缓存都会改变实际结果。共享时一次实例崩溃可能同时影响十个任务，节省内存也扩大了故障影响面。

同一可信用户的多个只读任务可先比较临时上下文方案。对不同信任域的任务还需评估独立进程、容器或虚拟机，限制文件和网络范围。站点存储分离不能替代宿主权限隔离。账号授权过期时先停在最后已核对的业务步骤，让用户在原服务重新授权。

远程运行应记录任务号、环境编号、到期时间与清理回执。若控制连接断开，先按编号查状态，超过租期由服务侧回收。无法证明清理完成的环境退出复用池。新版本上线前重放共享、隔离、取消与异常关闭四条路径。真正的断网回收和云端资源计费仍需在对应平台验证。

## 自测、面试与交付

- **L1**　为什么两个标签页有时能读到同一份草稿？
- **L2**　A 有两个页面，B 有一个，关闭 A 的第一页后还有几个上下文？
- **L3**　增加一个上下文 C，验证它看不到 A 的值。
- **L4**　面试追问，为什么两边都读到 None 不能证明实验成功？
- **L5**　远端执行中断时如何防止随后分配给其他任务？

[本章参考答案](../solutions/contexts.md) · [实验源码](../labs/contexts.py) · [自动测试](../tests/test_contexts.py) · [课程地图](../project/CURRICULUM.md)
