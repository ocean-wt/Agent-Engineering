# 03｜Git 与 GitHub，怎样让两个人同时改同一个文件

> 一个人要改报告里的“读取”，另一个人要改“保存”。两人各有一份能运行的版本，最后怎么知道从哪里分开、哪里发生冲突、哪份已经发布？

建议先读 [第 01 章](paths.md)。基本实验需要 Git 2.28+ 和 Python 3.10+。实验只在独立临时目录中提交虚构文字，不改你的项目历史，不连接 GitHub。用 ZIP 下载教材也能运行。

## 🟢 基础篇 · 从三份名字相似的文件开始

试想桌上有“报告最终版”“报告最终版2”和“真的最终版”。文件名没有说明它们分别从哪个版本改出来，也无法回答“上周能运行的那份是哪一份”。Git 记录一连串可以追溯来源的项目快照。GitHub 提供远端仓库、代码评审与协作页面。

| 概念 | 生活里的做法 | 实际用途 |
| --- | --- | --- |
| 工作目录 | 桌上正在写的材料 | 编辑器刚保存的文件 |
| 暂存区 Index | 挑出这次要交的内容 | git add 记录当时的内容，之后的编辑要重新选择 |
| 提交 Commit | 给选好的材料编号并归档 | 保存快照、父提交和说明等信息 |
| 分支 Branch | 书签标记一条工作线的最新位置 | 在该分支提交时，书签通常前移 |
| HEAD | 眼下在看哪一条工作线 | 一般指向当前分支，也可直接指向提交 |
| 工作树 Worktree | 同一本档案配不同工作桌 | 不切换目录里的当前版本，也能并排开展另一项工作 |

### 先分清保存、提交和发布

在终端执行 `git --version`。能看到版本号才能运行后面的 Git 实验。若命令不存在，先参考 [Git 官方安装说明](https://git-scm.com/book/zh/v2/起步-安装-Git)。网站演示无需本地安装。

假设一个文件已提交的文字是 base。你把它改成 read，执行 git add，再把文件改成 save。此时你在编辑器中看见 save，暂存区却仍是 read。直接运行普通的 git commit 将提交 read。save 仍留在工作目录里。推送 git push 才会尝试把本地提交同步到有写权限的远端。

在已经克隆的仓库中可以安全观察下面四条命令。ZIP 解压目录没有 .git，会显示并非 Git 仓库，可以直接进入后面的独立实验。

```bash
git status -sb
git diff
git diff --cached
git log -3 --oneline
```

第二行比较工作区和暂存区，第三行比较暂存区和当前提交。它们都没有输出时，还要看第一行是否列出未跟踪文件。最后一行查看最近三次提交的简短说明。

## 🔵 原理篇 · 为什么两条分支可以共用一个起点

把初始提交记为 M。engine 和 platform 都从 M 出发，各自只改 report.txt 的同一行，再分别提交为 E 和 P。

```text
             E  engine    report.txt = read
            /
M  main    ·              report.txt = base
            \
             P  platform  report.txt = save
```

M 是 E 和 P 的共同祖先。main 的书签没有移动，所以仍指向 M。两次提交并没有把 M 的内容改没。同一份历史里现在能按三个名字查询三个版本。

### 什么时候才需要 Worktree

在一个目录里用 git switch，切换的是当前检出的内容。Git 会在许多可能覆盖本地修改的情况下拒绝切换，但某些不冲突的未提交改动也可能跟着切换。分支不会自动给你分配第二个文件夹。

执行 `git worktree add -b review ../review main` 的含义是从 main 建立 review 分支，在相邻目录检出它。这行是语法示意，下文有独立练习。两个工作树各有工作文件、暂存区和 HEAD，共享提交对象和普通分支引用。默认情况下 Git 会防止同一分支同时被普通方式检出到两棵树。

两名作者各用独立工作树，只解决了编辑时互相覆盖的问题。若合并 E 和 P 时两边改变的是同一行，三方合并能看出 base 分别变成 read 和 save，却不知道业务究竟要保留谁。真正的冲突仍需人决定。

## 🟡 实践篇 · 在一次性仓库做三次提交

从解压后或克隆后的教材根目录运行以下两行。Python 脚本自动创建临时仓库，写入一个文件、生成三个提交，读回内容后清理本次实验。

```bash
python -B labs/versions.py
python -B -m unittest discover -s tests -p test_versions.py -v
```

预期能看到 `{'main': 'base', 'engine': 'read', 'platform': 'save'}`。最后检出的是 platform，但仍能读出 engine 的版本。这里用的是 `git show engine:report.txt`，冒号前选择版本，后面是该快照内部的文件路径。

**先预测再改动。** 只把实验副本第 27 行最后的 main 改为 HEAD。创建 platform 时就会从已有的 engine 提交继续。三个输出值仍可能完全相同，因为两次都覆盖了整份文件。要证明分叉关系，必须看父提交。可以在第 31 行 return 前按相同缩进插入 `print(git("log", "--all", "--graph", "--oneline"))`，对照两次历史图。

### 跟着行号读完整程序

对照 [实验文件](../labs/versions.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–10 行 · 建立本次专属练习目录

```python source
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def demo():
    root = Path(".local/tmp")
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as folder:
```

- **1–4 行**　os 管理进程环境，subprocess 启动本机 Git，另外两个工具用于路径和临时目录。
- **7–9 行**　demo 是实验入口。先确保 .local/tmp 存在，实验结束后根目录可以保留。
- **10 行**　每次调用只管理自己刚申请的临时目录，教材仓库的 .git 不交给练习函数。

#### 第 11–19 行 · 看懂命令是怎样启动的

```python source
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_TERMINAL_PROMPT="0")

        def git(*args):
            cmd = ["git", "-c", "user.name=Learner", "-c",
                   "user.email=learner@example.invalid", *args]
            return subprocess.run(cmd, cwd=folder, env=env, check=True,
                                  capture_output=True, timeout=30).stdout.decode().strip()
```

- **11–13 行**　复制环境时剔除外部 GIT_ 设置，避免沿用父进程指定的仓库或索引。系统和全局 Git 配置在子进程中停用，禁止交互式凭据提示。
- **15 行**　定义内部辅助函数。星号把调用时传来的多个命令参数收集到 args。
- **16–17 行**　用 -c 给本次命令提供虚构的本地提交身份。它不会给 GitHub 登录，也不会写入你的全局配置。
- **18–19 行**　每次命令都在同一临时目录运行。出现非零退出会报错。标准输出从字节转成文字，再去掉末尾换行。

#### 第 21–30 行 · 从同一快照分叉

```python source
        git("init", "-b", "main")
        note = Path(folder) / "report.txt"
        note.write_text("base", encoding="utf8")
        git("add", "report.txt")
        git("commit", "-m", "base")
        for branch, text in [("engine", "read"), ("platform", "save")]:
            git("switch", "-c", branch, "main")
            note.write_text(text, encoding="utf8")
            git("add", "report.txt")
            git("commit", "-m", text)
```

- **21–23 行**　初始化一个初始分支名为 main 的仓库，第一次写入 base。刚初始化时还没有第一个提交。
- **24–25 行**　add 选中 report.txt 的当前内容，commit 把暂存区内容记录下来。-m 后面是说明。
- **26–27 行**　两轮都显式从 main 创建分支。若省略起点，第二轮可能从当前 engine 分支出发。
- **28–30 行**　重新写文件、暂存、提交。第一个分支的快照仍由自己的书签指向。

#### 第 31–36 行 · 不切换目录也能核对三个版本

```python source
        return {b: git("show", b + ":report.txt")
                for b in ("main", "engine", "platform")}


if __name__ == "__main__":
    print(demo())
```

- **31–32 行**　字典推导式对三个分支各执行一次 show，分支名作为结果中的键。取完数据后才离开临时目录。
- **35–36 行**　直接运行才打印结果。测试导入 demo 时可以选择何时运行。

### 项目练习 · 在自己的练习库里并排放两棵树

先从一个空文件写验收。新建 `my_versions.py`，运行 `python -B my_versions.py`。把第二个断言中的 save 临时改成 read，可重现一次错误假设。

```python
from labs.versions import demo

notes = demo()
assert notes["main"] == "base"
assert notes["platform"] == "save"
print(len(set(notes.values())))
```

应输出 3，代表三份快照中有三种不同内容。现在可以进一步体验两个工作目录。下面的 PowerShell 命令用于**自己新建、准备保留的练习目录**。在教材根目录运行。若 exercise-git 已存在，请另选一个全新名称。每一步确认成功后再继续。这个练习会留下两个目录供你查看，不会推送任何东西。

```powershell
New-Item -ItemType Directory -Path .local/exercise-git
Set-Location .local/exercise-git
git init -b main base
Set-Content -Encoding utf8 base/report.txt base
git -C base add report.txt
git -C base -c user.name=Learner -c user.email=learner@example.invalid commit -m base
git -C base worktree add -b review ../review main
Set-Content -Encoding utf8 base/report.txt read
Set-Content -Encoding utf8 review/report.txt save
git -C base add report.txt
git -C base status --short
git -C review status --short
git -C base worktree list
Set-Location ../..
```

base 中 M 位于第一列，表示已暂存。review 中 M 位于第二列，表示只改了工作文件。两边共有同一个初始提交，此时两份新改动尚未提交。回到教材目录后，仍可通过相应路径查看两个文件。若缺少 .local，请先运行基础实验。

### 从本地协作走到 GitHub

在自己有写权限的远端项目中，先用 `git remote -v` 确认目标，检查暂存内容，完成本地提交和测试。`git push -u origin review` 表示推送 review 分支并设置跟踪关系。上述练习库没有远端，不要在里面执行推送。团队通常在 GitHub 创建 Pull Request，明确从哪个分支合入哪个目标，提交验证结果并说明失败时如何恢复。只在授权范围内发布。

## 🟠 进阶篇 · Git 怎样区分共享目录和独立 HEAD

阅读 [Git v2.53.0 的 builtin/worktree.c 第 506–532 行](https://github.com/git/git/blob/67ad42147a7acc2af6074753ebd03d904476118f/builtin/worktree.c#L506-L532)。第 506–511 行写入连接信息与 commondir。第 516–523 行取得关联工作树的引用存储并初始化。第 527–531 行根据是否直接检出提交，选择更新 HEAD 指向提交，或将它设为指向分支的符号引用。

在上面的练习目录中，对 base 和 review 分别执行 `git -C base rev-parse --git-dir --git-common-dir` 和 `git -C review rev-parse --git-dir --git-common-dir`。前一个位置可能不同，后一个位置换算为绝对路径后应指向同一处。关联工作树里的 .git 可能只是一个指向管理目录的文本文件，不要直接修改它。

若出现“分支已在别处检出”，先看 worktree list，回到拥有那条分支的目录，或选一个尚未使用的新分支。不要为了练习强行覆盖。若看到 Git 找不到用户身份，检查示例里的两个 -c 是否写在 commit 前面。

## 🔴 架构篇 · 隔离哪些东西，仍需协调哪些东西

假设完整对象历史占 600 MiB，一份检出文件约占 100 MiB。三份独立完整克隆在没有共享优化时约需 2100 MiB。三棵共享对象的工作树约为 900 MiB。这个估算忽略压缩、硬链接、构建缓存与依赖。若每棵树还要安装 2 GiB 依赖，真正占用就主要来自依赖。

教材项目把引擎、平台、基建放进不同工作树，共同的接口变化交给 main 集成。工作树仍可能读写相同的数据库、端口和缓存。为每次实验另建独立目录和任务编号。Worktree 没有提供操作系统安全边界。

发现发布版本有问题，先找到引入故障的提交和失败测试。已有共享历史的项目通常用经评审的反向提交修复，保留原始决策与回归证据。真正做恢复前还要核对相关配置与数据格式能否回退。

## 自测、面试与交付

- **L1**　编辑器保存、git add、git commit、git push 分别改变了什么？
- **L2**　先暂存 read 再把文件改为 save，普通提交会记录哪一个？
- **L3**　在第二棵工作树也暂存改动，比较两边的状态。
- **L4**　面试追问，git diff 是空的是否说明没有要提交的东西？
- **L5**　两位作者改了同一个接口，独立工作树能保证合并正确吗？

[本章参考答案](../solutions/versions.md) · [实验源码](../labs/versions.py) · [自动测试](../tests/test_versions.py) · [课程地图](../project/CURRICULUM.md)
