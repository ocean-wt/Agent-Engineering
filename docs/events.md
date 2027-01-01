# 32｜会话与事件系统，先收到“完成”该更新进度吗

> 手机离线后重新联网，助手依次收到 1、3、1、2 四条通知。第 3 条写着完成。此时用户该看到什么？

建议先读 [第 31 章](recovery.md)。本章使用 Python 3.10+ 和内置 SQLite，实验不联网。我们让每次写入都关闭连接，再从同一份磁盘记录还原进度。

## 🟢 基础篇 · 同一段对话里可以有两件事

你在同一个聊天窗口里先说“整理周报”，再说“整理月报”。聊天窗口对应一段**会话**，周报和月报是两个**任务**。每个任务都可以有自己的第一条记录。只看聊天窗口和序号，就有把两份报告混在一起的风险。

**事件**记录已经发生的事实，例如“草稿已保存”。“请保存草稿”是命令，可能尚未执行。把命令当作事件显示给用户，进度条就会提前报喜。把已经发生的事实再当作命令执行，则可能重做一次外部操作。

| 名字 | 周报的例子 | 用来回答 |
| --- | --- | --- |
| session_id | chat-8 | 这段交互属于哪个会话 |
| task_id | r1 | 这条消息在说哪项工作 |
| seq | 2 | 在这项工作里排第几 |
| event | saved | 发生了什么 |

本实验约定任务号在整个实验库里唯一，故不另建会话表。真实多用户系统必须先按可信身份划分可见数据，再在范围内找任务。知道一个编号不意味着有权读取。

### 用四张便签做一次回放

按收到顺序在纸上写下 1 start、3 done、1 start、2 saved。把它们放进编号为 1、2、3 的格子里。重复的便签内容相同就保留一张。如果两张编号 1 的内容不同，先别覆盖，找出是谁发了不一致的记录。

现在从左往右读，碰见空格就停。读到的这段连续记录叫**连续前缀**。前缀每增长一次，页面才有新的顺序依据。

## 🔵 原理篇 · 把已保存和可展示分开

传输可能乱序，也可能因为没有及时收到确认而重发。因此不能把到达顺序当作业务顺序。这里假设有一个可信的编号分配者，序号从 1 开始连续递增，重发保留同一编号和内容。这个假设对允许跳号的系统不成立。

```text
到达       数据库中保留          页面当前依据
1          [1]                  start
3          [1, _, 3]            start，等待 2
1          [1, _, 3]            start，相同重发
2          [1, 2, 3]            start → saved → done
```

设已保存序号集合为 S，能够展示的最大连续序号为 k。从 0 出发，若 k+1 在 S 中就向前一步，否则停止。起点没有漏项。每步只加一个紧挨着的编号，所以始终没有漏项。停止时缺了 k+1，任何更长的连续序列都必须包含它，因此没有更长的合法前缀。

错误方案一是取最大序号。收到 1、3 就变成 3。错误方案二是数有几条不同事件，得到 2，却并没有第 2 条。正确结果是 1。再做一个反例，若第一条就是 done，序号为 1，顺序检查会放行它。是否允许从初始态直接完成，要由业务状态机另行判断。

## 🟡 实践篇 · 亲眼看到旧事件重新出现

在仓库根目录执行下面两行。脚本使用一次性的数据库目录，因此重复运行可以得到相同结果。

```bash
python -B labs/events.py
python -B -m unittest discover -s tests -p test_events.py -v
```

```text
1 ['start']
3 ['start']
1 ['start']
2 ['start', 'saved', 'done']
```

左边是这次刚收到的编号，右边是此刻可以按顺序播放的全部内容。最后一次只传入 saved，却同时出现了 done。第 3 条一直保存在磁盘上，之前只是不能跨过空位。本例每次调用都重新打开数据库，没有用全局变量偷偷保存第 3 条。

将输入第一项改成 `(2, "saved")`，只执行第一项时应得到空列表。空列表表示目前还没有连续证据。打开下面的项目练习可以分辨“完全没收到”和“已收到但仍需等待”。

### 跟着行号读完整程序

对照 [实验文件](../labs/events.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–8 行 · 确定记录属于谁

```python source
import sqlite3
from contextlib import closing
from pathlib import Path


def record(path, task, seq, event):
    if type(seq) is not int or seq < 1:
        raise ValueError("invalid sequence")
```

- **1–3 行**　sqlite3 管理磁盘表，closing 保证用完关闭，Path 组织路径。
- **6 行**　path 是数据库位置，task 是任务号，seq 是业务序号，event 是简短事实。这里约定 task 与 event 都是非空字符串。
- **7–8 行**　只接受正整数序号。精确类型排除 True，它在普通整数比较中会等于 1。

#### 第 9–18 行 · 先持久化，再检查冲突

```python source
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS events(
            task TEXT NOT NULL, seq INTEGER NOT NULL,
            event TEXT NOT NULL, PRIMARY KEY(task, seq))""")
        db.execute("INSERT INTO events VALUES (?, ?, ?) ON CONFLICT(task, seq) DO NOTHING",
                   (task, seq, event))
        rows = db.execute("SELECT seq, event FROM events WHERE task=? ORDER BY seq",
                          (task,)).fetchall()
        if dict(rows)[seq] != event:
            raise ValueError("conflicting replay")
```

- **9 行**　两个上下文从左到右进入、从右到左退出。内层 db 在成功时提交，普通异常时回滚，外层 closing 再关闭连接。
- **10–12 行**　复合主键由任务号和序号组成。同一个任务的同一位置只允许一行，另一个任务可以再次从 1 开始。
- **13–14 行**　用问号绑定三个参数。遇到该主键冲突时保留旧记录。保留旧记录不代表已经确认新旧内容相同。
- **15–16 行**　只查当前任务，显式按序号排列。fetchall 得到一组二元组，例如 [(1, 'start'), (3, 'done')]。
- **17–18 行**　临时转成按编号查找的字典，比较收到的内容与保留的内容。不同则抛异常，阻止悄悄覆盖。

#### 第 19–24 行 · 只走到第一个空位

```python source
        prefix = []
        for number, value in rows:
            if number != len(prefix) + 1:
                break
            prefix.append(value)
        return prefix
```

- **19 行**　新建列表，长度最初为零。
- **20 行**　每行拆成 number 和 value。排序使第一个大于预期的编号能证明中间有空位。
- **21–22 行**　下一条必须是当前长度加一。遇到缺口 break 结束循环，但不删除后面的记录。
- **23–24 行**　只有通过检查才追加。返回前会退出第 9 行的两个上下文，若提交报错就不会正常返回。

#### 第 27–34 行 · 固定到达顺序，便于复现

```python source
if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    Path(".local/tmp").mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=".local/tmp") as folder:
        path = Path(folder) / "events.sqlite"
        for seq, event in [(1, "start"), (3, "done"), (1, "start"), (2, "saved")]:
            print(seq, record(path, "r1", seq, event))
```

- **27–28 行**　直接运行时才准备临时目录工具。
- **30–32 行**　公共临时根下新建专用文件夹，在里面指定数据库文件。最后离开 with 时清理本次实验。
- **33–34 行**　按给定顺序喂入四次消息，逐次打印前缀。循环外保留的是文件路径，连接在每次 record 中单独创建。

### 项目练习 · 给进度页增加“等待哪一条”的提示

新建 `my_progress.py`，运行 `python -B my_progress.py`。先预测输出，然后故意把最后一次的 1 改为 2，观察哪个检查会报错。

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from labs.events import record

Path(".local/tmp").mkdir(parents=True, exist_ok=True)
with TemporaryDirectory(dir=".local/tmp") as folder:
    db = Path(folder) / "progress.db"
    for seq, value in [(2, "saved"), (3, "done"), (1, "start")]:
        visible = record(db, "report-9", seq, value)
        if len(visible) < seq:
            print("waiting", len(visible) + 1)
        else:
            print("visible", visible)
```

前两次都等待 1，最后一次露出三条记录。这个提示只在当前到达的编号超前时可靠。若又收到已知编号的重复包，想持续显示缺口，必须同时记住数据库中的最高已见序号。把比较对象改成截至目前的最大 seq，并为每个任务分别维护它。

## 🟠 进阶篇 · 读 Temporal 的历史回放循环

打开 [Temporal Python SDK 固定版本 370–401 行](https://github.com/temporalio/sdk-python/blob/0d5b2307c06bba97aa0ddb9e1a42950ceca00062/temporalio/worker/_replayer.py#L370-L401)。这段源码接收的是工作流历史，本章的碎片排序由本地程序完成。不要把两者的职责混为一谈。

- 第 371–379 行逐份取历史，先清除上一轮的完成通知，再把工作流 ID 和序列化后的事件交给回放器。若省掉清除动作，旧的完成通知可能被误当成这一轮的结果。
- 第 385–394 行等待工作进程任务或本轮完成通知中的任意一个先结束。工作任务结束时会继续等待它以传递异常。因此“等待返回”本身还不能证明回放成功。
- 第 396–401 行确认信号并把历史和回放失败信息一起交出。调用方仍需判断失败字段。

运行 `python -B -m pdb labs/events.py`，输入 `b 21`、`c`、`c`、`c`，然后输入 `p rows`、`p prefix`、`p number`。第三次停在比较处时，rows 中有 1 和 3，prefix 只有 start，number 是 3。用 `n` 走到 break。若反复出现同一个缺口，先比较任务号和生产端的发送记录，再决定是否请求补发。

## 🔴 架构篇 · 别让回放变成重复执行

本例每条新消息都查回全部记录。假设没有重复，依次收到 n 条，取出的总行数是 `1+2+…+n = n(n+1)/2`。n 为 1000 时是 500500 行。若每次只从上一个已确认位置取新增记录，正常顺序下理论上可将成功消费的行数降到 1000，仍有查询和持久化成本。

生产中把最后连续序号与投影结果一起持久化。投影就是从事实算出的当前页面状态。发生缺口就缓冲后续事件，限制缓冲大小与等待时间，超限请求权威历史或暂停核对。没有收到完整证据前，页面显示最后确认步骤。回放过程中只重建页面，不重新派发邮件或支付动作。

发布新版投影规则时，对同一份已脱敏历史离线计算两次，比较任务完成与外发资格。若不同，先保留旧展示和旧规则，调查首次出现差异的序号。

## 自测、面试与交付

- **L1**　同一会话的两项任务为什么不能共用一个从 1 开始的计数位置？
- **L2**　按 2、4、1、3 的顺序到达，逐次写出前缀长度。
- **L3**　增加一个任务并证明它的第 1 条不能补另一个任务的缺口。
- **L4**　面试追问，同号内容冲突后能否用最后到达者覆盖？
- **L5**　页面崩溃后怎样恢复，又不重复产生外部效果？

[本章参考答案](../solutions/events.md) · [实验源码](../labs/events.py) · [自动测试](../tests/test_events.py) · [课程地图](../project/CURRICULUM.md)
