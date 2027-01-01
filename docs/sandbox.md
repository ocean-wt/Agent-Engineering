# 47｜沙箱：给助手一张用完能收走的工作台

> 报告已经存好。现在请助手把 `pages=20` 转成大写预览。假如转换程序卡住、异常退出，或者在目录中留下文件，下一次任务会看到什么？我们会从一个可控的子进程出发，逐项增加约束，再对照 Docker。

**准备**　前半段为 Lab 1，Python 3.10 以上，零网络、零 API 费用。后半段为 Lab 3，需要已经配置好的 Linux 容器环境和本地镜像。可以先做前半段。所有实验只运行给出的固定可信程序，不接收用户上传的代码。

## 🟢 基础篇 · 为什么另建文件夹还不够

如果你直接从这一章开始，可以先看[怎样打开终端](loop.md)。实验中的“渲染”只做一个肉眼能判断对错的动作，把小写的 `pages` 改成大写的 `PAGES`，保留等号和数字。你不需要先学 Docker。网页上的三种情景只用于预测，下面的命令才会真的在本机启动子进程。

### 先在一台电脑上认出两个进程

一条命令可以启动另一个程序。先在终端执行下面一行。它只读进程编号，不读取你的文档。

```bash
python -B -c "import os, subprocess, sys; print('parent', os.getpid(), flush=True); subprocess.run([sys.executable, '-B', '-c', 'import os; print(os.getpid(), os.getppid())'], check=True)"
```

假设第一行显示 `parent 4100`，第二行显示 `4216 4100`。你电脑上的数字通常会不同。第一行是发起者的进程编号（PID）。第二行先打印新程序自己的编号，再打印创建它的父进程编号。把两个 4100 用线连起来，就能画出谁启动了谁。`flush=True` 要求先把第一行送到屏幕，避免它留在输出缓冲区里。

这两个程序可以分别退出。即使转换程序退出，负责等结果的那个程序还在。它可以告诉用户“转换失败”，也可以回收这次分配的文件。

假设两名同学先后使用同一张桌子。给每人一个文件夹，可以避免作业混在一起。如果桌旁的柜子都没上锁，换一个文件夹不会限制他们能拿到的东西。操作系统中，文件夹负责组织文件，权限、运行身份与隔离机制才决定能访问哪些资源。

**进程（Process）** 是正在运行的程序实例，拥有自己的地址空间。父进程负责发任务，子进程负责处理。子进程崩溃后父进程通常还能收到退出码。**工作目录（Working Directory）** 是解析相对路径的起点。**环境变量（Environment Variable）** 是传给进程的一组配置，例如临时文件位置。**沙箱（Sandbox）** 是限制程序能用哪些资源、能产生哪些影响的运行环境。它需要具体的边界与验证方法。

独立的 Git Worktree 可以让两位开发者在不同目录编辑同一个仓库的分支。它们仍共用 Git 对象和部分配置。独立 Python 进程也可能拥有与父进程相同的系统权限。这两种机制适合管理工作空间，不能直接承担不可信代码的安全隔离。

### 写第一个只读输入、只交付结果的子程序

先把外面复杂的部分都拿走。将下面的三行存为仓库根目录的 `try_child.py`，执行 `python -B try_child.py pages=25`。它从终端接收一段文字，打印大写结果。

```python
import sys
text = sys.argv[1]
print(text.upper())
```

`sys.argv` 是按顺序排列的一组字符串。第 0 项是脚本名，第 1 项才是你输入的 pages=25。试着不带参数运行，程序会在取第 1 项时抛出 IndexError，因为列表根本没有这一项。你还没看到输出，程序就已经失败了。

接下来把“人看屏幕”换成“程序检查结果”。在同一目录执行下面的两行。第一行传入参数，第二行故意漏掉参数。

```bash
python -B -c "import subprocess,sys; r=subprocess.run([sys.executable,'-B','try_child.py','pages=25'],capture_output=True,text=True); print(r.returncode,repr(r.stdout),bool(r.stderr))"
python -B -c "import subprocess,sys; r=subprocess.run([sys.executable,'-B','try_child.py'],capture_output=True,text=True); print(r.returncode,repr(r.stdout),bool(r.stderr))"
```

正常情况下看到 `0 'PAGES=25\n' False` 和 `1 '' True`。stdout 是正常输出，stderr 是诊断输出，repr 让换行符可见，bool 在这里检查是否有诊断文字。程序也可能成功且有警告，或失败前打印过半截结果，因此先看退出码，再验收正文。正式实验把脚本固定在父程序中，把资料放在独立文件中，避免让数据变成要执行的代码。

### 给每次工作写一份清单

| 问题 | 这次实验的答案 | 怎样验证 |
| --- | --- | --- |
| 允许什么输入 | 一行虚构页数 | 换一个无效模式，父进程拒绝启动 |
| 必须留下什么 | 一行预览或明确失败原因 | 核对标准输出和退出码 |
| 最多等多久 | 默认等子进程 2 秒 | 固定休眠 5 秒，预期 timeout |
| 哪些要回收 | 临时工作目录和直接子进程 | 三条路径结束后检查目录为空 |
| 尚未约束什么 | 本机文件访问能力、网络、内存和进程树 | 不能声称已实现安全容器 |

## 🔵 原理篇 · 从故障推导生命周期

如果每次都写 `input.txt`，两个任务在同一目录同时执行就可能互相覆盖。每次申请唯一目录解决命名冲突。如果转换逻辑永远不返回，必须把等待放到任务之外，让父进程有机会观察时钟。如果执行失败还读取上次的结果，就会把旧输出当作新答案。因此先核对本次退出码，再决定是否接收输出。

```text
父进程    分配临时目录 → 写入本次输入 → 启动固定程序 → 等待
                                                        │
子进程                             读取 → 转换 → 退出 ──┤
                                                        ↓
父进程                  回收工作目录 ← 分类结果 ← 成功 / 异常 / 超时
```

读图时把“业务结果”和“资源回收”分开。业务失败仍要清理目录。若报告要长期保存，就在清理前把校验过的产物交给外部持久化模块。实验只在内存中带走输出文本。恢复时从上一课的已确认草稿重建输入，无需保留整个工作台。

### 为什么必须有一个外部观察者

先删掉一个条件做思想实验。假设只启动转换程序，让它在转换结束后检查有没有超时。一旦它一直卡在读取那一步，负责检查时间的代码就永远得不到执行。因此需要能独立等待和中止任务的一方。这里让父进程承担这个职责。

再想一步。假如只让父进程等两秒，然后自己返回“超时”，子进程可能仍在写文件。此时删除工作目录，可能失败，也可能丢掉尚未完成的结果。正确次序是先停止本次执行单元、确认它结束，再清理专属目录。本例只覆盖直接子进程。若还有后代进程，需要操作系统或容器运行时协助管理整个进程组。

| 时刻 | 父进程 | 子进程 | 使用者能断言什么 |
| --- | --- | --- | --- |
| 分配后 | 写好输入 | 尚未启动 | 本次输入已就位 |
| 等待中 | 暂时没有结果 | 休眠 5 秒 | 目前未知能否完成 |
| 等待超时 | 处理超时异常 | 直接子进程被终止并回收 | 不能交付正常预览 |
| 离开 with 后 | 返回 timeout | 已退出 | 正常清理完成时，本次子目录应消失 |

**纸上反例。** 假设输入文件写在共享目录里，两个任务都叫 input.txt。甲写 20，乙写 30，甲再读取，甲会看到什么？若乙的写入已完成，甲可能拿到 30。给每个任务换一个目录可以消除这次同名覆盖。若程序改为指定另一个目录的绝对路径，这个办法就无法约束访问。隔离设计必须说清防住的是哪一种失败。

### 这段时间到底花在哪里

串行情况下，总时间约等于准备目录、启动进程、等待程序、校验输出和清理之和。若准备与启动共 180 毫秒，转换 20 毫秒，回收 50 毫秒，总计 250 毫秒。将转换加速一倍只降到 240 毫秒。预热工作环境可能收益更大，但切换租户前必须验证清理和权限重置。上面的数字用于计算练习。

### 有了平均耗时，为什么还要看第 95 百分位

假设你负责给用户显示报告预览，承诺 95% 的请求在 1 秒内结束。拿 20 次假设测量做练习，其中 18 次花 0.2 秒，1 次花 2 秒，1 次花 6 秒。平均耗时为 `(18 × 0.2 + 2 + 6) ÷ 20 = 0.58 秒`。只看平均值会以为承诺已经兑现，实际只有 18/20，即 90% 达标。

采用最近秩法算第 95 百分位（P95）。先从小到大排，再取第 `向上取整(0.95 × 20) = 19` 个值，结果为 2 秒。Python 列表从 0 开始数，所以第 19 项对应下标 18。可以自己运行下面这个小实验。

```python
from math import ceil

times = [0.2] * 18 + [2, 6]
times.sort()
rank = ceil(0.95 * len(times))
print(round(sum(times) / len(times), 2), times[rank - 1])
print(sum(t <= 1 for t in times), len(times))
```

预期先看到 `0.58 2`，再看到 `18 20`。表达式 `t <= 1` 对每个样本产生一个真假值，求和时 True 贡献 1。更大的数据集可用不同分位数算法，比较前要统一口径。20 次样本只用于教学。

若把等待上限收紧到 1 秒，最后两次都变成超时。只统计成功请求，P95 会骤降到 0.2 秒，但仍然有两位用户没有预览。发布时要同时展示成功率、超时率、成功耗时和所有请求的等待时间。超时样本只能说明真实完成时间超过已等的时长，不能把 1 秒当作它原本的完成时间。

## 🟡 实践篇 · 亲手制造三种结果

从仓库根目录执行下列命令。先读每个模式名称，试着写下预测，再观察输出。

```bash
python labs/sandbox.py normal
python labs/sandbox.py fail
python labs/sandbox.py slow
python -m unittest discover -s tests -p test_sandbox.py -v
```

| 模式 | 子进程的动作 | 主程序打印 |
| --- | --- | --- |
| normal | 读取 input.txt 并转大写 | PAGES=20 |
| fail | 提前退出，状态码 7 | exit=7 |
| slow | 睡眠 5 秒，超过等待预算 | timeout |

`exit=7` 是本例自定义的子进程失败信号。外层脚本处理了异常路径并打印文本，所以外层命令自身可以正常结束。真正接入工作队列时，要传递结构化结果，不能仅凭父程序退出为 0 就标记业务成功。



### 只改一个变量，检查究竟是谁超时

上面的 slow 故意休眠 5 秒。在终端执行以下两行，每次都运行同一个转换程序。第二条会等大约 5 秒，等它自己返回。

```bash
python -B -c "from labs.sandbox import render; print(render('slow', timeout=1))"
python -B -c "from labs.sandbox import render; print(render('slow', timeout=10))"
```

正常负载下，第一次输出 timeout，第二次输出 PAGES=20。不改变输入，仅延长等待时间，结果就从超时变成成功。如果换成 fail，延长超时也不会修复退出码 7。要分清“耗时超过预算”和“程序主动报错”，否则延长等待只会拖慢反馈。

再运行 `python -B labs/sandbox.py fail`，在 PowerShell 紧接着输入 `$LASTEXITCODE`，Bash 输入 `echo $?`。第一条打印 exit=7，第二条通常显示 0。前者属于子进程，后者属于打印这行文字的父进程。

### 跟着行号读完整程序

打开 [sandbox.py](../labs/sandbox.py)。给纸画一条分割线，左边记父进程，右边记子进程。下面的程序片段需要合在同一文件里运行。尤其注意第 9–15 行，它们会在另一个进程中执行。

#### 第 1–7 行 · 准备父进程需要的工具

```python source
"""仅执行仓库写死的可信教学程序。临时目录不构成安全边界。"""
import argparse
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
```

- **1 行**　说明输入边界。本例只运行预先审阅的程序，任何模式都不能传入任意代码。
- **2 行**　argparse 把输入限制在允许的几个命令行选项里。
- **3 行**　os 用来识别 Windows 并读取必要的系统路径。
- **4 行**　subprocess 负责启动另一个程序，等待并获取结果。
- **5 行**　sys 给出当前 Python 的路径，避免系统里多个 Python 混用。
- **6–7 行**　Path 负责读写路径，TemporaryDirectory 为每次任务创建临时工作目录，离开时尝试清理。

#### 第 9–15 行 · 这段代码是谁在运行

```python source
PROGRAM = """import pathlib, sys, time
if sys.argv[1] == "slow":
    time.sleep(5)
if sys.argv[1] == "fail":
    sys.exit(7)
print(pathlib.Path("input.txt").read_text(encoding="utf8").upper())
"""
```

- **9 行**　PROGRAM 右侧从三引号开始，父进程把它保存成一段文字。第 30 行才会把它交给另一个 Python。子进程需要自己导入 pathlib、sys 和 time。
- **10–11 行**　子进程从 `sys.argv[1]` 取模式，slow 会休眠 5 秒。此时父进程仍能独立计时。
- **12–13 行**　fail 主动以 7 退出，后面的读取不会发生。这个退出码只是实验约定。
- **14–15 行**　路径中没有盘符，按子进程自己的工作目录寻找文件。先按 UTF-8 解码，再把字母变大写，最后 print 额外写一个换行。三引号结束了这段程序文字。

#### 第 18–27 行 · 准备这一次任务的工作台

```python source
def render(mode="normal", root=".local/tmp", timeout=2, *, text="pages=20"):
    if mode not in ("normal", "slow", "fail"):
        raise ValueError("unknown job")
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as work:
        Path(work, "input.txt").write_text(text, encoding="utf8")
        env = {"TEMP": work, "TMP": work, "TMPDIR": work}
        if os.name == "nt":
            env["SystemRoot"] = os.environ["SystemRoot"]
```

- **18 行**　render 接收模式、临时根目录、等待秒数和要处理的文字。星号后面的 text 需写出参数名，默认是 pages=20。命令行只暴露模式，测试可以单独指定目录与超时。
- **19–20 行**　即使有人绕过命令行，直接从 Python 调用函数，未知模式仍会在创建目录前被拒绝。
- **21–22 行**　确保可重复使用的根目录存在。程序清理的是下一行创建的专用子目录。
- **23 行**　`with` 进入临时目录的管理范围，work 保存本次子目录路径。它不会切换父进程的当前目录。
- **24 行**　把本次传入的 text 写进目录。独立实验用 pages=20，串联项目用数据库中读出的草稿。换个目录运行相同任务时，两个 input.txt 有不同的完整路径。
- **25 行**　显式构造传给子进程的环境变量表。TEMP、TMP 和 TMPDIR 都指向本次工作目录。这只是告诉遵守这些变量的程序去哪里放临时文件。
- **26–27 行**　在 Windows 上保留必要的 SystemRoot。减少环境变量传递不等于撤销操作系统账户已有的文件权限。

#### 第 28–37 行 · 把业务结果和故障分开

```python source
        try:
            result = subprocess.run(
                [sys.executable, "-I", "-B", "-S", "-c", PROGRAM, mode],
                cwd=work, env=env, stdin=subprocess.DEVNULL,
                capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return "timeout"
        if result.returncode:
            return f"exit={result.returncode}"
        return result.stdout.strip()
```

- **28–29 行**　父进程在 try 内启动并等待，正常返回值放入 result。
- **30 行**　参数按列表分别传递。`-I` 减少外部 Python 环境影响，`-B` 不写字节码，`-S` 跳过 site 初始化。`-c` 后是固定代码，再后是模式。这里没有经过命令解释器。
- **31 行**　cwd 指定子进程的工作目录，env 提供刚才构造的环境，DEVNULL 让它从标准输入读到结束。
- **32 行**　capture_output 把正常输出和错误输出分开保存，text 让结果是字符串。timeout 限定等待，不能严格约束进程创建与清理阶段。生产日志还要限长。
- **33–34 行**　超时时 run 会处理直接子进程的终止与等待，然后抛出异常。这里转为 timeout，不会继续读取 result。
- **35–36 行**　非零返回码会进入失败分支。即便失败时曾打印一部分内容，也不把它当成功结果。
- **37 行**　正常路径去掉输出两端空白后返回。若空格有业务意义就不能随意 strip。三条 return 都要先离开 with 的作用域。

#### 第 40–44 行 · 最外层程序会看到什么

```python source
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", default="normal",
                        choices=("normal", "slow", "fail"))
    print(render(parser.parse_args().mode))
```

- **40–41 行**　直接运行脚本时建立解析器。被测试文件导入时不会自动执行实验。
- **42–43 行**　mode 可以省略，默认 normal。choices 限制命令行输入，和函数内部的检查分别保护两个入口。
- **44 行**　先解析，再调用 render，最后由父进程打印返回的文字。父进程成功处理了一次失败，所以它自己的退出码仍可能为 0。

**回看一遍 slow。** 从第 44 行进入第 18 行，第 30 行启动子进程，子进程来到第 11 行。父进程在第 32 行设置的等待预算用完后进入第 33 行。返回 timeout 前先清理第 23 行的目录，最后由第 44 行打印结果。

### 自己证明清理发生了

在项目根目录启动 Python，将下列内容作为一个小程序运行。外层目录只用于观察，内层由 render 自行创建并清理。

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from labs.sandbox import render

Path(".local/tmp").mkdir(parents=True, exist_ok=True)
with TemporaryDirectory(dir=".local/tmp") as folder:
    root = Path(folder)
    for mode in ("normal", "fail", "slow"):
        print(mode, render(mode, root))
        assert list(root.iterdir()) == []
```

测试只确认正常退出、受控异常与超时后的目录状态。如果父进程本身突然消失，with 没有机会完成清理。运营系统要给工作区记录任务所有者、租期与到期时间，回收时核对任务是否仍有效，避免误清正在工作的实例。

### 第一次排错，先看现象发生在第几步

| 现象 | 先查哪里 | 用什么结果确认 |
| --- | --- | --- |
| 导入 labs 失败 | 是否从仓库根目录运行 | `python -B -c "from pathlib import Path; print(Path.cwd())"` 能打印正确位置 |
| unknown job 或 invalid choice | 调用函数还是直接执行文件，模式拼写是否正确 | 改回 normal 后能得到预览 |
| exit=7 | fail 的主动退出发生在读取前 | 即使给足时间仍是同一结果 |
| slow 返回 timeout | 当前等待上限和固定休眠的关系 | 在相同输入下放宽到 10 秒，观察能否完成 |
| .local/tmp 仍然存在 | 区分公共根目录与每次创建的子目录 | 只检查独立测试目录，不能要求公共目录为空，更不要清空其他任务 |

### 再加一层 Docker 约束

以下是供有 Docker 的读者复现的 Bash 实验，要求已有 `python:3.12-slim` Linux 镜像。`--pull=never` 不会自动下载。先确认当前 Docker 上下文确实是自己的实验环境。若镜像缺失或服务不可用，记录环境限制，零基础路径到此仍可完成。

```bash
docker context show
docker image inspect python:3.12-slim --format '{{.Id}}'
docker run --rm --pull=never --network=none --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=16m --memory=128m --cpus=0.5 \
  --pids-limit=32 --cap-drop=ALL --security-opt=no-new-privileges \
  --user=65534:65534 python:3.12-slim python -I -B -c 'from pathlib import Path
p = Path("/tmp/input.txt")
p.write_text("pages=20")
print(p.read_text().upper())'
```

预期输出 PAGES=20。记录镜像 ID，标签可能随时间变化。这里没有挂载宿主项目、个人主目录或 Docker 控制接口。根文件系统只读，/tmp 使用大小受限的临时内存文件系统。非特权身份、移除额外能力、限制新权限、网络、进程数、CPU 与内存分别缩小允许范围。`--network=none` 仍有回环设备。`--rm` 在容器退出时移除容器，不能代替任务超时控制。

**对照实验。** 保持其他项不变，将写入点从 /tmp 改为容器根下的 /input.txt，预期写入失败。检查具体报错，普通用户本来就可能无权写根目录，所以单次失败不能独立证明只读标志生效。另用容器配置记录核对真实限制，不要为验证而提高权限。

### 串联项目 3/3 · 让真实草稿进入子进程

在第 31 章的 `my_report.py` 末尾继续添加下面的函数和入口。若只想直接体验成品，在仓库根目录运行 `python -B report_demo.py`。成品是三章项目代码按顺序拼接后的同一份程序。

```python project
def preview(db, task, b_pages, mode="normal"):
    action, body = draft(db, task, b_pages)
    output = sandbox.render(mode, text=body)
    if output != body.upper():
        raise RuntimeError(f"draft={action}, preview={output}")
    return action, output


if __name__ == "__main__":
    print(*preview(".local/artifacts/demo.sqlite", "report-v1", 13))
```

**先看数据走向。** 下图假设该编号第一次保存成功。左侧是输入，箭头右边写的是下一段真实接收到的值。

```text
B=13 → collect 核验 12+13 → 25
     → draft 写入并查回 → ('created', 'pages=25')
     → render 写入 input.txt → 子进程读到 pages=25
     → 父进程收到 PAGES=25 → 校验相等 → 用户看到 created PAGES=25
```

第一个返回值 action 表示这次保存的动作。第二个值 body 是实际读回的正文，作为 text 交给子进程。父进程独立算一次预期结果，发现超时、退出码或错误预览时都抛出异常。这个微型实验可以轻易复算答案。真实的长报告转换通常要验证文件格式、页数、任务版本和内容抽样，不能假设永远有一份低成本的标准答案。

**第一次交付。** 在根目录连续运行两次。若你先运行了成品，两份程序共用 demo.sqlite，可能第一次就会复用，这是正确的。

```bash
python -B my_report.py
python -B my_report.py
```

新库预期依次显示 `created PAGES=25` 和 `reused PAGES=25`。若依然是 20，先打印 collect 的返回值，再查 draft 的正文，最后检查 render 是否传了 text。第一处从 25 变回 20 的交接点就是优先排查的位置。

**演练一次部分失败。** 换用新的任务号 r9，把 B 改为 5。先预测最终页数并写在纸上，再逐行执行。第一条会故意抛出异常。

```bash
python -B -c "from my_report import preview; print(preview('.local/artifacts/demo.sqlite', 'r9', 5, 'slow'))"
python -B -c "from my_report import preview; print(preview('.local/artifacts/demo.sqlite', 'r9', 5))"
```

首次使用该编号时，第一条的错误末行应含 `draft=created, preview=timeout`，第二条返回 `('reused', 'PAGES=17')`。此处重试会再次核验资料、检查保存状态并重新生成预览，已提交的草稿只保留一份。真正的长任务若重新读取代价很高，还要把已核验的输入版本和可复用结果写入检查点。

**交付验收。** 在终端执行 `python -B -m unittest discover -s tests -p test_report.py -v`，这组测试针对仓库里的成品。要验证自己的版本，把下面的独立核对命令也跑一遍。它会使用另一份任务号，内容必须跟着输入变化。

```bash
python -B -c "from my_report import preview; a, value = preview('.local/artifacts/demo.sqlite', 'check-0', 0); assert value == 'PAGES=12'; print(a, value)"
```

[查看项目成品](../report_demo.py) · [查看集成测试](../tests/test_report.py)

## 🟠 进阶篇 · 从 Docker SDK 的调用链找等待点

阅读 [Docker SDK for Python 的 run 入口](https://github.com/docker/docker-py/blob/5eb575b01de0dee1e72294b4f70e02056eef331c/docker/models/containers.py#L535-L568)和[实际执行路径](https://github.com/docker/docker-py/blob/5eb575b01de0dee1e72294b4f70e02056eef331c/docker/models/containers.py#L868-L912)。这是固定提交的静态研读，命令行实验与 Python SDK 是不同入口。

1. 创建容器时若缺少镜像，示例版本的高层 run 会尝试拉取后再创建。对照本课命令行选择的禁止自动拉取，解释为什么同一镜像名在两种调用下会表现不同。
2. start 后若启用 detach，会直接返回容器对象。此时只确认已启动，获取完成状态是调用者的责任。同步路径还会根据日志驱动决定怎样收集输出。
3. wait 返回状态码，随后处理日志和移除，再按状态决定是否报错。若控制面请求在途中断开，客户端看不到响应不代表容器已被移除，需要用任务标识对账。

### 源码研究题 · SDK 返回后，程序到底进行到哪一步

逐行阅读 [Docker SDK 876–912 行](https://github.com/docker/docker-py/blob/5eb575b01de0dee1e72294b4f70e02056eef331c/docker/models/containers.py#L876-L912)，每遇到 return 或 raise 就停笔。下面三条路径共用相同的创建和启动步骤。

| 条件 | 观察点 | 调用者应作的判断 |
| --- | --- | --- |
| detach 为真 | 884 行启动后，887 行就返回对象 | 此调用没有等到 897 行，完成状态还要另查 |
| 同步，退出为 0，日志驱动不属于代码列举的两种 | 891 行 out 初始为空，892 行的分支未进入，910–911 行可能返回 None | 不能把缺失日志等同于程序失败，仍需检查业务产物 |
| 同步，退出非零，remove 为真 | 897 行读退出码，903–904 行尝试移除，随后 905–908 行抛出异常 | 如果移除自身失败，调用方还可能先收到清理异常，必须保留任务标识便于核对 |

把这个结论应用回项目。draft 完成、preview 完成和工作区回收是三个事实。若只存一个总状态 failed，重试时就不知道该从哪一步继续。可以记录每个事实的回执和失败原因，给用户显示“草稿已保存，预览生成失败”。以上是指定版本的源码路径分析，不能代替容器环境实测。

**调试练习。** 从 `python -m pdb labs/sandbox.py fail` 进入，`l` 列源码，给检查 returncode 的行加断点，用 `p result.returncode` 与 `p result.stdout` 对照，继续到退出后再查临时目录。扩展练习用 `time.perf_counter()` 记录启动前、返回后和清理后三个时刻。保持同一程序和输入，各试若干次，单列冷启动与中位数。测到的整段等待含创建和执行，不要把它全部记成转换时间。

## 🔴 架构篇 · 何时给 Agent 一台独立电脑

| 环境 | 可以提供 | 需要额外验证 |
| --- | --- | --- |
| 进程与独立工作目录 | 任务命名空间、退出状态和短期文件 | 仍受宿主账户权限支配，只用于可信任务 |
| 容器 | 命名空间、文件视图与资源控制 | 共享宿主内核，配置、运行时和宿主维护仍然重要 |
| VM 或 MicroVM | 独立客体内核与虚拟硬件边界 | 启动、镜像更新、设备支持与内存成本 |
| 浏览器或虚拟桌面 | 用户可见的交互与受控操作界面 | 窗口焦点、会话归属、授权过期、隐私与用户接管 |

为什么浏览器本身不等于一台隔离电脑？浏览器上下文可以分开网站数据，却仍依赖下方进程与宿主的资源控制。对照 [OpenSandbox 的运行后端和生命周期](https://github.com/alibaba/OpenSandbox/blob/7dcae998717577737933d923568f128adea4dc2e/README.md)，将控制面划分为申请、就绪、执行、暂停、恢复、销毁。热池缩短等待，但空闲实例也占资源。记录申请到真正能运行第一条命令的时长，不能只测 API 应答。

长任务遇到登录过期，先保存最后一项已确认的业务动作，提醒用户在原服务重新授权。恢复时检查租户、任务版本、权限与回执。快照可以恢复运行环境，不能撤销已经提交的业务动作，也不能自动恢复过期授权。状态失配就停在确认页。

### 生产评审 · 等待上限和并发名额如何一起决定

假设一台机器留给实验的内存有 1 GiB，也就是 1024 MiB。若为每个实例预留 128 MiB，只按内存计算能分出 8 个名额。再假设可分配 2 个 CPU 核，并按每个任务预留半核计算，只有 4 个名额。若要求两项预留同时满足，就从 4 个并发开始测试。这里是容量预算假设，Docker 的 CPU 上限本身不会自动替你预留计算资源。

如果 4 个位置都在等永远不会完成的任务，单个任务的等待上限从 2 秒改成 10 秒，后面的工作就可能多等 8 秒才能取得位置。分别记录入队到启动、启动到返回、返回到清理这三个时间段。排队时间长要先检查容量和占用，执行时间长才考虑转换逻辑，清理时间长要检查残留和回收过程。

上线新镜像时先在独立实例运行正常、失败、超时三组案例。出现前一份输入泄漏、清理失败或权限与预期不符，立即停止向该实例分配新任务，保留最少的诊断信息并回到验证过的镜像。登录失效时只恢复草稿，重新授权后再继续涉及账户的动作。

## 自测、面试与交付

- **L1**　进程、工作目录、容器各负责什么？
- **L2**　画出超时后父子进程与临时文件的变化。父进程被突然终止会怎样？
- **L3**　新增一个合法输入为空的模式，要求它明确报错，并给出清理断言。
- **L4**　分别记录五次冷、暖启动或说明无法测量的原因，指出自己的计时覆盖哪些阶段。
- **L5**　为同一用户的可信格式转换和跨租户工作平台选不同执行环境，写清复用、回收和预算。
- **面试追问**　任务从快照成功恢复，为什么仍不能直接点击提交？

[本章参考答案](../solutions/sandbox.md) · [实验源码](../labs/sandbox.py) · [自动测试](../tests/test_sandbox.py) · [课程地图](../project/CURRICULUM.md)
