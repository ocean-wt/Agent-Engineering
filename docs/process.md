# 00｜计算机和进程，关掉程序以后，20 页还在吗

> 同一台电脑，两次在屏幕上看到“20”。第二天再问助手，第一次它说不知道，第二次却能找回。屏幕上相同的一行字，背后可能发生了哪些不同的事？

这是零基础起点。没有编程经验也可以先做纸上练习和网页实验。动手部分需要一台装有 Python 3.10 或更新版本的电脑。实验使用两份虚构的页数，下载教材后无需联网。

## 🟢 基础篇 · 准备一张纸、一支笔和一个信封

在纸上写 12 和 8，把和算出来，大声说“20”。现在把纸翻面。下一位同学只拿到了一个空信封，能否从中查到你算出的数？再做一遍，这次把写有 20 的便签放进信封。即使下一位同学没有听到你的声音，也能取出那张便签。

说出结果相当于输出，便签相当于可供以后读取的记录。这两个动作互相独立。电脑上也可能有人录下屏幕或把输出保存到文件，是否保存取决于接收方做了什么。不能只看屏幕就推断后台一定存好了。

| 名称 | 在电脑里做什么 | 在本课中如何认出它 |
| --- | --- | --- |
| 程序 Program | 写下的一组指令 | 文件 labs/process.py，没打开时也存在 |
| 进程 Process | 正在执行这些指令的一次运行 | 每启动一次 Python，就有一次新的运行 |
| CPU | 执行指令 | 算出 12 加 8，判断是否保存 |
| 内存 Memory | 存放这一次运行正在用的数据 | 名叫 pages 的值，进程结束后不能再按原变量名访问 |
| 文件 File | 按名字组织并可再次读取的数据 | 本课的 draft.txt |
| 操作系统 OS | 管理进程、设备、文件与权限 | Windows、Linux 或 macOS 分配资源并处理读写请求 |

同一份程序可以同时运行很多次，就像拿一张菜谱做两锅汤。程序本身没有一份共享的“当前进度”。如果两次运行要交接，就要约定一个双方能访问的地方和一种看得懂的写法。

### 第一次打开终端

1. 打开 [GitHub 仓库](https://github.com/ocean-wt/Agent-Engineering)，选择 Code → Download ZIP。解压到自己的工作目录。不要在压缩包窗口直接运行。已有本地仓库时跳过下载。
2. 进入能同时看到 README.md、labs 和 tests 的那一层。这一层叫仓库根目录。Windows 用户可点击文件资源管理器的地址栏，输入 `powershell` 后回车。其他系统可以在这个目录打开终端。
3. 终端是让你输入命令并看见结果的窗口。出现 `PS` 或 `$` 等提示符后，只复制下一段中的命令，每次一行，按回车执行。

```bash
python --version
python -B -c "print(12 + 8)"
```

第一行应该显示 Python 版本。Windows 如果找不到 python，再试 `py -3 --version`。Linux 或 macOS 可试 `python3 --version`。哪种能用，后面的 python 就换成哪种。若都没有，可先按 [Python 官方中文使用说明](https://docs.python.org/zh-cn/3/using/index.html)准备环境，或先完成网页上的预测练习。

第二行临时启动 Python 执行引号内的指令。`-B` 让它跳过写入字节码缓存，`-c` 表示接下来是一小段程序。print 的作用是输出，括号里的加法先算完，所以屏幕上只有 20。若你看到 `>>>`，说明已经进入 Python 的交互窗口，请输入 `exit()` 回车，返回终端后再输入这些命令。

## 🔵 原理篇 · 从一次计算推导跨进程交接

在终端再运行两条命令，先别关窗口。第一条给计算结果取名 pages，第二条检查这次运行里是否已经存在这个名字。

```bash
python -B -c "pages = 12 + 8; print(pages)"
python -B -c "print('pages' in globals())"
```

结果依次是 20 和 False。globals() 提供这次运行的全局名字表，False 意思是没有找到。窗口没有换，执行指令的进程却换了。第二次运行不会自动接管第一次的变量表。

```text
父进程发起一次工作
  ├─ 子进程算出 20 → 输出通道传给父进程 → 子进程结束
  └─ 若选择保存 → 写入 draft.txt → 父进程在子进程结束后读文件
父进程比较两份结果 → 清理专用目录
```

图中有两条传递途径。父进程是发起工作的一方，子进程是被启动的另一方。第一条靠父进程接收输出，第二条靠文件保留数据。若父进程也关掉，第一条得到的内存值同样会消失。文件只要还在可访问的存储中，后来者仍能按路径找到它。

### 保存结果要花几次操作

假设 100 次独立计算都需要在退出后恢复。只在内存中累计，最后一次把 100 项一起保存，只要一次写入，但最后那次写入之前一旦退出，可能丢掉全部结果。每做完 10 项就提交一次，共 10 次提交。假定每次提交成功后数据就可恢复，且故障恰好发生在两次计算之间、下一次提交之前，最坏可能刚好做完一批 10 项却没提交。若规定每第 10 项只有提交成功才算做完，则已计为完成但尚未提交的最多 9 项。谈风险之前，要先说明“做完”的口径。

## 🟡 实践篇 · 让两个子进程做同一道加法

在仓库根目录输入下面两行。第一条运行实验，第二条让电脑核对四项预期。Python 自带的 unittest 是自动执行检查的工具。

```bash
python -B labs/process.py
python -B -m unittest discover -s tests -p test_process.py -v
```

```text
memory ('20', None)
save ('20', '20')
```

每个括号里有两个位置。左边是父进程收到的文字，右边是子进程退出后从文件读回的文字。引号说明这里得到的是字符，None 表示本次没有文件可读。memory 与 save 只改变是否写文件。最后一条测试命令应显示 OK。

如果出现 can't open file，先运行 `python -B -c "from pathlib import Path; print(Path.cwd())"`。它会显示电脑当前从哪个目录出发找文件。回到能看见 labs 的目录再试。不要为了消除错误而新建一个空的 process.py。

### 跟着行号读完整程序

对照 [实验文件](../labs/process.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–4 行 · 向标准库借四个工具

```python source
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
```

- **1 行**　import 把已有工具引入当前程序。subprocess 可以启动另一个程序并等待。
- **2 行**　sys 能告诉我们正在用哪个 Python，避免换到另一套环境。
- **3 行**　Path 把文件位置表示成可操作的对象。
- **4 行**　TemporaryDirectory 会申请本次实验专用的小目录，用完后尝试清理。

#### 第 6–12 行 · 先把要交给子进程的指令准备好

```python source
WRITER = """from pathlib import Path
import sys
pages = 12 + 8
if sys.argv[1] == "save":
    Path("draft.txt").write_text(str(pages), encoding="utf8")
print(pages)
"""
```

- **6–7 行**　三个引号之间是一整段文字。父进程先保存这段文字，真正运行它的是子进程，子进程要自己导入工具。
- **8 行**　单个等号表示把右边算出的 20 交给左边这个名字。
- **9 行**　if 表示条件，双等号表示比较。程序从传来的参数里拿到模式，只有 save 才往下执行缩进的一行。
- **10 行**　str 把数字变成文字，write_text 按 UTF-8 编码写入文件。这个文件在每次新建的临时目录里。
- **11–12 行**　print 已经退回左边，所以两种模式都输出。最后三个引号结束这段指令。

#### 第 15–23 行 · 发起一次运行

```python source
def experiment(mode):
    if mode not in ("save", "memory"):
        raise ValueError("unknown mode")
    root = Path(".local/tmp")
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as folder:
        child = subprocess.run(
            [sys.executable, "-B", "-c", WRITER, mode],
            cwd=folder, text=True, capture_output=True, timeout=10, check=True)
```

- **15–17 行**　def 定义一段可重复使用的操作，mode 是传入的选项。拼错模式就抛出 ValueError，避免误以为保存成功。
- **18–19 行**　准备临时根目录。父目录缺少时一起创建，已有目录时允许继续。
- **20 行**　with 给本次工作划出范围。folder 是这一次新建的小目录名。
- **21–22 行**　使用当前 Python 启动子进程。列表里的元素依次是程序、选项、代码文字和模式。
- **23 行**　cwd 设置子进程的出发目录。捕获输出并转为文字，等待上限是 10 秒，非零退出会使 check=True 报错。

#### 第 24–31 行 · 在子进程退出后再查文件

```python source
        file = Path(folder) / "draft.txt"
        saved = file.read_text(encoding="utf8") if file.exists() else None
        return child.stdout.strip(), saved


if __name__ == "__main__":
    for mode in ("memory", "save"):
        print(mode, experiment(mode))
```

- **24 行**　拼出和子进程约定好的文件路径。这里的斜线用于连接路径。
- **25 行**　如果文件存在就读回文字，否则把 None 作为没有文件的标记。
- **26 行**　去掉输出末尾的换行，返回两个结果。退出 with 时临时目录会被清理，已经读回的字符串由父进程保留。
- **29–31 行**　直接运行本文件时按顺序试两种模式。测试导入它时不会自动打印这两行。

### 项目练习 · 从空文件写第一个验收程序

在 README.md 旁新建 `my_first.py`。编辑器里保存为 UTF-8，注意扩展名别变成 .py.txt。先写下你的预测，再输入下面四行。

```python
from labs.process import experiment
screen, file = experiment("memory")
assert screen == "20"
assert file == "20"
```

执行 `python -B my_first.py`。最后一行应报 AssertionError。assert 表示检查后面的判断是否成立。现在只把 memory 换成 save，保存文件并重新运行。若终端安静回到提示符，两条检查都通过了。再补一行 `print("passed")` 让成功变得可见。

你交付了一个有失败对照的验收程序。不要把最后一行删掉来获得通过，它恰好在检查用户最关心的“结果能不能找回”。

## 🟠 进阶篇 · 一次 run 到底帮我们做了什么

打开 [CPython 3.12.7 的 subprocess.py 第 541–573 行](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/subprocess.py#L541-L573)。先学会按名字找证据，不要求一次读懂整个文件。

- 第 541–546 行将正常输出与错误输出分别接到管道。管道是一条由系统管理的数据传递通道。屏幕上最后能看到 20，是父进程拿到结果后再次打印出来的。
- 第 548–550 行建立子进程并通信。等待超时时进入第 551 行后的分支，处理终止与回收。等待上限不代表程序创建和资源清理都能在这段时间内结束。
- 第 569–573 行先看退出码。要求检查且退出码非零，就抛出异常。只有顺利返回后我们才能使用 child.stdout。

在终端执行 `python -B -m pdb labs/process.py`。看到 `(Pdb)` 后逐个输入 `b 25`、`c`、`p child.returncode`、`p file.exists()`。第一次应为 0 和 False。再输入 `c` 和 `p file.exists()`，变为 True。输入 `q` 退出。两次退出码都能是 0，因为脚本都完成了自己被要求的动作。

## 🔴 架构篇 · 何时可以向用户承诺已保存

区分三项可观察事实。计算已结束、输出已送到接收者、结果已保存到约定位置。聊天里临时换算单位，可以只展示结果。两小时的报告任务需要可恢复的存储、稳定的任务编号和明确的完成回执。

本实验刻意清理目录，只证明文件能跨过子进程的退出。它没有保证跨过父进程清理、电脑断电或磁盘损坏。若把它直接拿来存用户报告，用户下次打开时仍会找不到。正式方案应先把核验过的产物交给长期存储，再对外显示已保存。存储失败时保留可重做的输入引用，并明确显示暂未保存。

## 自测、面试与交付

- **L1**　程序文件、运行中的进程和终端窗口有什么区别？
- **L2**　仅保留 print，完全拿掉写文件的动作，两种模式的结果分别是什么？
- **L3**　让保存实验校验 25 页，并证明没有偷用上次结果。
- **L4**　面试追问，退出码是 0 为什么仍找不到报告？
- **L5**　给一个两小时的报告任务定义可以恢复的完成条件。

[本章参考答案](../solutions/process.md) · [实验源码](../labs/process.py) · [自动测试](../tests/test_process.py) · [课程地图](../project/CURRICULUM.md)
