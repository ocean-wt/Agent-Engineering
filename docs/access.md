# 50｜文件系统和网络，能生成预览，就必须能改原件吗？

> 你把一份报告交给助手，只让它生成大写预览。它需要看到整个工作盘吗？能否把原件当成输出文件？需要访问互联网吗？

先读 [第 01 章](paths.md) 和 [第 47 章](sandbox.md)。使用 Python 3.10+ 标准库，在临时目录真实读写虚构文件。网络请求只作为待判断的动作出现，不会建立连接。这个实验展示受信程序内的权限决策，不能用来运行不可信代码。

## 🟢 基础篇 · 先列任务所需的最少动作

想象去档案室复印资料。管理员把原件放在阅读桌上，交给你一个空文件夹装复印件。拿到文件夹不代表可以涂改原件，把复印件带出档案室也需要单独许可。计算机里还要考虑同一个进程能用哪些接口，桌上的标签本身挡不住写入。

| 术语 | 实际含义 | 怎样应用在预览任务里 |
| --- | --- | --- |
| 文件系统 | 按名字组织文件和目录，提供读写等操作 | 把原件和预览分开存放 |
| 挂载 Mount | 让某个存储来源在执行环境的指定位置可见 | 把输入资料放在固定位置供程序读取 |
| 只读 ro | 不允许通过对应挂载修改内容 | 输入可读但不能覆盖 |
| 可写 rw | 挂载允许写，还要满足进程的文件权限 | 仅给专用输出区需要的权限 |
| 网络出口 Egress | 从执行环境主动向外发起的通信 | 本地转大写不需要任何外部目标 |

一个动作有两个维度。单写“允许写”漏掉了目标，单写“可以用原件”漏掉了操作。先在纸上把动作和目标配成一对，再交给程序判断。

## 🔵 原理篇 · 从结果倒推可写范围

目标是让 `pages=20` 变成 `PAGES=20`，同时让原件不变。产生预览需要读输入、在内存转换、写输出。内存转换不需要额外文件。没有一步需要连接外部服务。由此得到允许集合，遇到未列出的组合就停止。

| 逻辑资源 | 读 | 写 | 连接 |
| --- | --- | --- | --- |
| input | 允许 | 拒绝 | 拒绝 |
| preview | 不向任务开放 | 允许 | 拒绝 |
| web | 拒绝 | 拒绝 | 拒绝 |

上表针对任务接口。测试程序作为观察者，结束时还要读回两份文件，才能验证原件未变。一个进程同时扮演两者只是为了演示，操作系统看到的仍是同一个进程。

```text
收到动作 → 检查动作与目标 → 不在表中 → 拒绝并停止后续步骤
                        → 读输入 → 得到文字
                        → 写预览 → 检查已有文字 → 输出或报告缺少输入
```

两个看似相同的失败需要不同的修复。先写预览会得到 missing input，因为调用顺序错误。先读再写原件会得到 denied，因为目标超出了范围。给前一种错误扩大权限解决不了依赖缺失。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/access.py
python -B -m unittest discover -s tests -p "test_access.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
(['read', 'written'], 'pages=20', 'PAGES=20')
(['read', 'denied'], 'pages=20', None)
(['read', 'denied'], 'pages=20', None)
```

每行依次为动作记录、原件内容和预览内容。第二、三行的输出相同，分别对应覆盖请求和联网请求。排查时需要结合原始动作类型。返回的字符串在目录退出前读出，临时文件随后回收。

### 跟着行号读完整程序

对照 [实验文件](../labs/access.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–5 行 · 先列出两项允许动作

```python source
from pathlib import Path
from tempfile import TemporaryDirectory


ALLOWED = {("read", "input"), ("write", "preview")}
```

- **1–2 行**　用 Path 操作本地路径，用 TemporaryDirectory 管理一次练习的目录。
- **5 行**　花括号定义集合，每个圆括号里是一对字符串。核对时整对匹配。

#### 第 8–16 行 · 把受信准备工作和任务动作分开

```python source
def run(steps):
    root = Path(".local/tmp")
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as folder:
        source = Path(folder) / "report.txt"
        output = Path(folder) / "preview.txt"
        source.write_text("pages=20", encoding="utf8")
        text = None
        events = []
```

- **8 行**　接受由动作和逻辑名称组成的有序列表。
- **9–11 行**　在当前目录的 .local/tmp 下创建独立子目录，离开 with 时回收。
- **12–14 行**　两个真实路径由程序指定。准备阶段写入虚构原件，调用者不提供实际路径。
- **15–16 行**　用 None 表示还没有读取，空列表保存执行证据。

#### 第 17–29 行 · 先判断允许范围，再看依赖

```python source
        for action, target in steps:
            if (action, target) not in ALLOWED:
                events.append("denied")
                break
            if action == "read":
                text = source.read_text(encoding="utf8")
                events.append("read")
            elif text is None:
                events.append("missing input")
                break
            else:
                output.write_text(text.upper(), encoding="utf8")
                events.append("written")
```

- **17 行**　逐项解包得到动作和目标。
- **18–20 行**　遇到未列出的组合就记录拒绝，break 结束循环，后续动作不会执行。
- **21–23 行**　允许集合中只有一项读取动作，按 UTF-8 读出输入后记录成功。
- **24–26 行**　剩下的允许动作只有写预览。还没读到资料就停止。
- **27–29 行**　把内存里的英文转为大写，写进固定输出文件，写完才追加事件。如果以后增加其他动作，需要同时改派发分支。

#### 第 30–31 行 · 读回证据

```python source
        preview = output.read_text(encoding="utf8") if output.exists() else None
        return events, source.read_text(encoding="utf8"), preview
```

- **30 行**　输出文件实际存在才读它，避免把失败伪装成空白预览。
- **31 行**　返回前再读原件，核对它没有被覆盖。离开目录后返回值仍可检查。

#### 第 34–37 行 · 只替换第二步

```python source
if __name__ == "__main__":
    read = ("read", "input")
    for step in (("write", "preview"), ("write", "input"), ("connect", "web")):
        print(run([read, step]))
```

- **34–35 行**　固定第一步为读取原件。
- **36–37 行**　依次测试写预览、写原件和联网。每次调用都会获得新目录。

### 项目练习 · 把拒绝操作放在写入前后

保存为 `check_order.py`，执行 `python -B check_order.py`。先预测两个结果的最后一项是否相同。

```python
from labs.access import run

read = ("read", "input")
write = ("write", "preview")
web = ("connect", "web")
before = run([read, web, write])
after = run([read, write, web])
print(before, after)
assert before[2] is None
assert after[2] == "PAGES=20"
assert before[1] == after[1] == "pages=20"
```

两次都收到拒绝，第二次却留下已写入的证据。停止只影响未来的步骤。返回时临时目录会回收，若之前已经把文件交给别人，删除本地目录也收不回来。要求整轮成功才能交付时，先在私有暂存区生成，再由独立交付步骤检查整轮状态。

## 🟠 进阶篇 · 沿着挂载对象看配置生效的位置

读 [Docker Python SDK 的 Mount 第 254–275 行](https://github.com/docker/docker-py/blob/5eb575b01de0dee1e72294b4f70e02056eef331c/docker/types/services.py#L254-L275)。先保存 Target 与 Source，接着核对挂载类型，再把 read_only 写入 ReadOnly。bind 类型还会检查是否混用了其他挂载类型的选项。此时只是构造交给运行时的配置，无法据此推断某个已启动进程实际能写哪里。

运行 `python -B -m pdb labs/access.py`，输入 `b 19`、`c`、`p (action, target)`、`p output.exists()`。第一处拒绝是写 input，输出应为 False。再输入 `c` 和 `p (action, target)`，会看到连接 web。用 `q` 退出。两个拒绝输出一样，断点能补上缺少的动作信息。

若程序连预览都写不出来，先区分 denied、missing input 和文件系统抛出的异常，再由环境维护者核对实际目标目录、挂载模式、运行身份、空间与配额。错误日志只保留必要的资源标识和原因。

## 🔴 架构篇 · 三张清单决定任务能接触什么

部署前分别列出可读输入、可写输出与允许的外部目标。只挂载当前任务所需的只读输入，输出和临时缓存按任务分配。运行时还要约束进程权限、磁盘配额和网络。即使文件全部只读，程序仍可能读取内容再发送出去，因此出口策略要独立执行。纯预览任务默认关闭外部通信，需要在线转换时单独审批目标和允许发送的数据。

假设每个并发任务保留 8 MiB 输入副本、12 MiB 输出、4 MiB 临时文件，20 项同时达到上限，需要 20 × 24 = 480 MiB。另留 25% 余量得到 600 MiB，尚未计日志、镜像层和清理失败的残留。共享只读输入可以省空间，但必须先证明用户之间的可见范围正确。

变更挂载或网络策略后，先用虚构数据验证允许读、允许写、禁止修改原件和禁止外联四条路径。出现意外放行时暂停新任务，撤回该配置，恢复已验证的限制并核查已产生的输出。本课没有创建容器、修改主机权限或测试真实网络隔离。

## 自测、面试与交付

- **L1**　能读取原件为什么不意味着能修改？逻辑名称由谁映射为路径？
- **L2**　20 个任务各占 24 MiB，为原估算增加四分之一要准备多少？
- **L3**　只发写预览请求，再补上读取，验证两次状态不同。
- **L4**　为什么事件以 denied 结束，仍可能看到预览内容？
- **L5**　要接入在线翻译，你会怎样调整文件和网络权限？

[本章参考答案](../solutions/access.md) · [实验源码](../labs/access.py) · [自动测试](../tests/test_access.py) · [课程地图](../project/CURRICULUM.md)
