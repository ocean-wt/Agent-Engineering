# 01｜Linux 与路径，为什么同一个脚本读出两份不同的报告

> 把脚本复制到服务器后，提示没有 draft.txt。可你明明在文件管理器里看见它。先别复制第二份，先查程序从哪里开始找。

先读 [第 00 章](process.md)。本课用标准库在两个临时目录里运行同一份程序。Windows 也能完成实验，Linux 命令部分另列，便于对照。

## 🟢 基础篇 · 门牌号必须带上起点

你在办公楼收到一句话“打开旁边的资料柜”。在不同办公室，说的就是不同的柜子。文件名 draft.txt 也只告诉你找哪个名字。要找到具体对象，还需要确定从哪个目录出发。

目录是组织文件的层级，路径是到达某个位置的写法。Linux 中 `/` 是根目录，`/work/a/draft.txt` 从根开始，称为绝对路径。`draft.txt` 没有写明根，称为相对路径。操作系统给进程维护的当前工作目录（cwd）就是常见的相对路径起点。Windows 上的完整路径还常常带盘符，例如 `F:\workspace\Agent-Engineering`。

### 先看自己站在哪儿

在仓库根目录打开终端。Linux 或 macOS 可以执行下面三行。pwd 展示当前位置，ls 列目录内容，圆括号内进入 labs 后打印位置，子 shell 结束时外层位置不变。

```bash
pwd
ls
(cd labs && pwd)
```

Windows PowerShell 中逐行运行下面的对应操作。Push-Location 会暂时记下原位置，Pop-Location 返回。

```powershell
Get-Location
Get-ChildItem
Push-Location labs
Get-Location
Pop-Location
```

再用 Python 确认 `python -B -c "from pathlib import Path; print(Path.cwd()); print(Path('labs/paths.py').is_file())"`。最后一行应是 True。若仍在 labs 内部，程序就会尝试找 labs 里面的另一个 labs。

Linux 常用文件系统一般区分大小写。Windows 的许多目录默认不区分。把项目移到另一台机器时，先核对 README.md 的每个字母。具体规则取决于文件系统和挂载配置。

## 🔵 原理篇 · 脚本位置和资料位置分别计算

```text
work/
├── reader.py
├── a/
│   └── draft.txt   内容 12
└── b/
    └── draft.txt   内容 8
```

把 work 想成 `/work`，忽略符号链接。先看程序在哪里，再看程序运行时的当前目录。两次都可用同一个绝对路径 `/work/reader.py` 启动。脚本里打开相对路径 draft.txt，计算结果如下。

| 当前目录 | 传入的文件名 | 最后查找的位置 |
| --- | --- | --- |
| /work/a | draft.txt | /work/a/draft.txt |
| /work/b | ./draft.txt | /work/b/draft.txt |
| /work/b | ../a/draft.txt | /work/a/draft.txt |
| /work/a | /work/b/draft.txt | /work/b/draft.txt |

单点表示当前位置，双点表示上一级。绝对路径已经给出了起点，在这个 Linux 示例里不会再附加当前目录。纸上推导时，从左到右按路径段移动。遇到符号链接时目录项可能指向别处，简单删除字符串中的“目录/..”可能改变含义。

### 路径拼接和访问文件是两个动作

在终端运行 `python -B -c "from pathlib import PurePosixPath as P; print(P('/work/a') / 'draft.txt'); print(P('/work/a') / '/work/b/draft.txt')"`。即使电脑没有 /work，仍能打印两个位置。PurePosixPath 只按类 Unix 路径规则组合名称。真正读取时才会遇到目录不存在或权限不足。

## 🟡 实践篇 · 只换工作目录，再少放一份文件

```bash
python -B labs/paths.py
python -B -m unittest discover -s tests -p test_paths.py -v
```

第一组输出 `['12', '8']`，第二组输出 `['12', 'missing']`。第一组程序、文件名和读取方式完全相同，两个进程从各自目录读取。第二组只改变 B 中是否放资料。没有 B 时程序没有去 A 补一份，这正是我们需要的行为。

注意 12 和 8 外面有引号。文件读回来的是文字。若直接做加法，将会得到 128 这样的拼接结果。[下一章](records.md)会解决什么时候可以把文字当作页数的问题。

### 跟着行号读完整程序

对照 [实验文件](../labs/paths.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–9 行 · 让读者脚本只认识一个文件名

```python source
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

READER = """from pathlib import Path
target = Path("draft.txt")
print(target.read_text(encoding="utf8") if target.is_file() else "missing")
"""
```

- **1–4 行**　借助 subprocess 启动进程，sys 提供当前解释器位置，Path 和 TemporaryDirectory 管理文件与临时目录。
- **6–7 行**　READER 是一段将写入 reader.py 的文字。子程序自己导入 Path，只指定相对文件名，没有指定 a 或 b。
- **8–9 行**　先检查目标是否为普通文件。满足条件就按 UTF-8 读取，否则输出 missing。这里用一个标记简化展示，不能据此断言一定是文件不存在。

#### 第 12–19 行 · 把脚本固定在共同的上层目录

```python source
def compare(second=True):
    root = Path(".local/tmp")
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as folder:
        base = Path(folder).resolve()
        script = base / "reader.py"
        script.write_text(READER, encoding="utf8")
        results = []
```

- **12 行**　second 默认是真，代表给 b 目录也准备资料。
- **13–15 行**　保证临时根存在，在里面新建本次实验专用目录。
- **16 行**　resolve 取得这个已存在目录的绝对路径，便于随后切换子进程的出发位置。
- **17–18 行**　把程序放在共同上层，只写一次。这样读到的差异不能归因于两套脚本。
- **19 行**　新建空列表，准备按运行顺序收集答案。

#### 第 20–29 行 · 两次执行只改变所处位置

```python source
        for name, text in [("a", "12"), ("b", "8")]:
            work = base / name
            work.mkdir()
            if name == "a" or second:
                (work / "draft.txt").write_text(text, encoding="utf8")
            result = subprocess.run(
                [sys.executable, "-B", str(script)], cwd=work,
                text=True, capture_output=True, check=True, timeout=10)
            results.append(result.stdout.strip())
        return results
```

- **20 行**　每轮从一对值里取目录名和资料内容。第一次是 a 与 12，第二次是 b 与 8。
- **21–22 行**　拼出工作目录并实际创建。只有调用 mkdir 才会在文件系统里产生目录。
- **23–24 行**　a 一定写入。只有 second 为真时才给 b 写入。括号保证先拼路径，再调用写入方法。
- **25–27 行**　使用同一解释器和同一份绝对脚本路径。cwd 只影响这次启动的子进程，调用者的工作目录不变。
- **28–29 行**　去掉末尾换行，按顺序放入结果列表。循环完毕返回列表并清理临时目录。

#### 第 32–34 行 · 制造一组对照

```python source
if __name__ == "__main__":
    print(compare())
    print(compare(second=False))
```

- **32 行**　直接运行文件时才进行这两次实验。
- **33 行**　第一组让两个目录都有文件，验证同名资料可以有不同内容。
- **34 行**　第二组只改变 second，再看哪一项发生变化。

### 项目练习 · 让输出位置和输入位置互不干扰

新建 `my_paths.py`，写下这段代码并执行 `python -B my_paths.py`。这里只推导路径，不创建真实目录。

```python
from pathlib import PurePosixPath as P

base = P("/jobs/42")
inputs = base / "in"
outputs = base / "out"
assert inputs / "draft.txt" != outputs / "draft.txt"
print(inputs / "draft.txt")
print(outputs / "draft.txt")
```

现在把 out 改为 in，断言会失败。恢复后把第二个 draft.txt 改成 /draft.txt。它变成从根目录出发，绕过了你以为的输出起点。断言依然成立，说明只检查文件名不同还不够。再加一条 `assert (outputs / "draft.txt").parent == outputs`，让它使用同一个待检查的名字。实际系统应限制可选对象并依赖操作系统权限，不允许任意指定写入路径。

## 🟠 进阶篇 · 从路径对象追到真正的读文件

阅读 [CPython 3.12.7 pathlib.py 第 1022–1052 行](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/pathlib.py#L1022-L1052)。read_text 在 with 范围内打开文件并读取，write_text 先检查传入的是否为字符串，再以写模式打开。写模式可能覆盖已有文件。本课只在新建的临时目录中做这个实验。

继续到 [第 1228–1252 行](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/pathlib.py#L1228-L1252)。resolve 把工作交给系统对应的 realpath。默认非严格模式可能为尚不存在的尾部返回一个路径。得到绝对路径不能证明文件已经存在。

运行 `python -B -m pdb labs/paths.py`，依次输入 `b 25`、`c`、`p script`、`p work`、`p Path.cwd()`。再次输入 `c` 后对照这三个值。只有 work 从 a 变成 b，说明父程序没有全局换目录。若收到错误结果，按“当前目录 → 完整目标 → 文件类型 → 读取权限 → 编码”依次定位。

## 🔴 架构篇 · 多个任务该共享哪些目录

假设 8 个任务同时运行，每个要读 100 MiB 的相同只读资料，还要各写 10 MiB 的独立结果。完全复制约占 880 MiB，共用一份只读输入加独立输出只需约 180 MiB。这个估算没有计算文件系统去重、元数据和临时文件。若输入允许改动，就还要固定版本，防止读到不同内容。

进程级切换当前目录会影响同一进程中其他线程的相对路径解析。优先给每个任务传入明确的目录，给子进程设置自己的 cwd。真正隔离还要配置操作系统身份和访问控制。一次路径检查与后来的打开之间，目录内容仍可能变化。

新版本改变目录布局时先写入新的专用位置，用任务号和资料版本核对结果。旧位置保留到切换验证完毕。若读取结果指向其他任务，停止发布并按原映射恢复，不能把所有目录合并来掩盖路径错误。

## 自测、面试与交付

- **L1**　程序文件所在目录为什么不一定是工作目录？
- **L2**　当前目录是 /x/y，../z/a 和 /z/a 分别指向哪里？
- **L3**　再加一个 c 目录，给它写入 0 并验证结果。
- **L4**　面试追问，resolve 成功能否证明资料可以读取？
- **L5**　给两项并发任务安排输入、输出和回滚位置。

[本章参考答案](../solutions/paths.md) · [实验源码](../labs/paths.py) · [自动测试](../tests/test_paths.py) · [课程地图](../project/CURRICULUM.md)
