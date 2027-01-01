# 54｜长任务与状态存储，任务换人后，怎样保住进度并拒绝迟到的提交？

> 第一位执行者已经把 A 的 12 页记入数据库，接着失去联系。第二位接手并读到 B 的 8 页。此时第一位也恢复了，两人一起交 B，怎样保证最后是 20 页而非 28 页？

先读 [08 事务](transactions.md)、[31 断点恢复](recovery.md) 和 [33 Worker 与工具编排](leases.md)。本章实际打开两个 SQLite 连接，按指定次序模拟两个执行者。 基础实验使用 Python 3.10+ 标准库和虚构数据。

## 🟢 基础篇 · 交接本要同时写进度和结果

想象两位编辑轮班核对页数。交接本只写“做完一半”，接班人还得猜哪份已处理。只写“12 页”，接班人又不知道这 12 页来自哪一步。还要处理一种麻烦，上一班手里留着旧副本，回来后仍能尝试提交。纸质交接本靠人判断先后，数据库可以把条件写进同一条更新语句。

| 字段 | 含义 | A 处理完时 |
| --- | --- | --- |
| id | 固定任务编号 | 1 |
| epoch | 每次接手递增的代次 | 1 |
| until_ms | 本轮资格的失效时刻，单位毫秒 | 10 |
| step | 已提交的步骤数 | 1 |
| pages | 已提交的总页数 | 12 |

工作进程叫 Worker。租约（Lease）是在限定时间内处理任务的资格。检查点（Checkpoint）是重新打开后能继续使用的状态。这里的任务顺序固定为 A 后 B，所以完成步数 1 明确指已完成 A。若允许任意并行顺序，就要存已完成的步骤编号集合。

## 🔵 原理篇 · 三种检查分别拦住哪一种错误

每次写入带上（代次，期望步数）。存储层比较当前代次与提交代次、当前步数与期望步数，并检查当前时刻严格早于失效时刻。全部通过才把步数和页数一起更新。等于失效时刻时，旧票已经不能提交，新人可以接手。

```text
初始 (步数0, 页数0) → A 提交 → (1,12) → 换人，代次从1变2 → B 提交 → (2,20)
                                     └→ 旧代次提交失败       └→ 重复步骤失败
```

| 模拟时刻 | 事件 | 存储里的代次、步数、页数 |
| --- | --- | --- |
| 0 | 第一位领取 10 毫秒租约 | 1，0，0 |
| 3 | 成功累加 12 | 1，1，12 |
| 10 | 第二位接手，失效时刻刷新到 20 | 2，1，12 |
| 11 | 旧执行者仍拿代次 1，拒绝 | 2，1，12 |
| 12 | 新执行者拿 (2,1) 累加 8 | 2，2，20 |
| 13 | 再交 (2,1)，步数已变化 | 2，2，20 |

去掉代次比较，旧执行者就可能借用新人的有效期。去掉步数比较，同一代次第一次提交 A 的回执丢失后，重交 A 会把它当 B，得到 24 页。只检查租约也不够。反过来，若租约刚过期还没有人接手，代次没变，必须靠时间条件拒绝。

## 🟡 实践篇 · 观察每次条件更新到底改了几行

在含 README.md 的仓库根目录打开终端，逐行运行下面两条命令。如果看到 `>>>`，先输入 `exit()` 离开 Python 交互环境。

```bash
python -B labs/checkpoint.py
python -B -m unittest discover -s tests -p "test_checkpoint.py" -v
```

第一条命令的输出如下。第二条应运行 6 项测试，以 `OK` 结束。

```text
(1, 0) True
(2, 1) False
True False
(2, 20)
```

第一张票从第零步开始，第一次写成功。第二张票已经从第一步继续，同一行的 False 属于旧执行者。第三行按顺序报告新执行者提交与重交的结果。最后一行读取已提交步数和总页数。临时库在实验结束后自动清理。

### 跟着行号读完整程序

以下片段来自同一个[实验文件](../labs/checkpoint.py)。按原始行号对照阅读，运行时保留缩进并使用完整文件。

#### 第 1–14 行 · 只在第一次打开时创建任务

```python source
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def connect(path):
    db = sqlite3.connect(path)
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS job(
            id INTEGER PRIMARY KEY, epoch INTEGER, until_ms INTEGER,
            step INTEGER, pages INTEGER)""")
        db.execute("INSERT OR IGNORE INTO job VALUES(1, 0, 0, 0, 0)")
    return db
```

- **1–4 行**　sqlite3 负责文件库，closing 负责关连接，Path 和 TemporaryDirectory 负责临时路径与清理。
- **7–9 行**　打开连接。with db 管理事务，正常退出提交，异常回滚，它本身不关闭连接。
- **10–12 行**　三引号允许多行 SQL。id 是主键，已有表时保留原表。
- **13–14 行**　同一个主键再次插入会被忽略。第二位打开库时不能把前一位的进度清零。

#### 第 17–23 行 · 领取和递增代次一起做

```python source
def take(db, now):
    with db:
        changed = db.execute("""UPDATE job SET epoch=epoch+1, until_ms=?
            WHERE id=1 AND until_ms<=? AND step<2""", (now + 10, now))
        if changed.rowcount == 0:
            return None
        return db.execute("SELECT epoch, step FROM job WHERE id=1").fetchone()
```

- **17–20 行**　问号是参数位置，依次绑定新的失效时刻和当前时刻。只有旧租约到期且任务未结束才更新。
- **21–22 行**　rowcount 是受影响行数。零行表示没有取得资格。
- **23 行**　在同一事务中读回新代次和已完成步数，退出 with 时提交，调用方拿到二元组。

#### 第 26–34 行 · 把检查和累加合成一次写入

```python source
def advance(db, ticket, now, pages):
    epoch, step = ticket
    if type(pages) is not int or pages < 1:
        raise ValueError("pages")
    with db:
        changed = db.execute("""UPDATE job SET step=step+1, pages=pages+?
            WHERE id=1 AND epoch=? AND step=? AND step<2 AND until_ms>?""",
            (pages, epoch, step, now))
        return changed.rowcount == 1
```

- **26–29 行**　拆出票上的两个数，排除布尔值和非正页数。
- **30–31 行**　步数和页数在同一行一起改变，避免只写一半。
- **32–33 行**　WHERE 同时核对任务、代次、步数、终点和时间。参数顺序必须与问号顺序一致。
- **34 行**　只有更新一行才报告成功。零行后要重新读取状态，不能删除条件强行重试。

#### 第 37–47 行 · 让两个连接看到同一份文件

```python source
if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        path = Path(folder) / "work.db"
        with closing(connect(path)) as a:
            first = take(a, 0)
            print(first, advance(a, first, 3, 12))
            with closing(connect(path)) as b:
                second = take(b, 10)
                print(second, advance(a, (first[0], 1), 11, 8))
                print(advance(b, second, 12, 8), advance(b, second, 13, 8))
                print(b.execute("SELECT step, pages FROM job").fetchone())
```

- **37–40 行**　创建临时文件路径和第一条连接，先关闭连接再清理目录。
- **41–42 行**　第一次领取并写入 12。first 保留领取时的旧步数。
- **43–45 行**　第二条连接在时刻 10 接手。特意把旧执行者步数更新到 1，单独暴露代次不匹配。
- **46–47 行**　Python 从左往右执行两个提交。第一次成功，第二次沿用旧步数，最后直接查库核对。

### 项目练习 · 真正关掉第一条连接再接手

在仓库根目录保存为 `try_checkpoint.py`，在终端运行 `python -B try_checkpoint.py`。先在纸上写出预测，再看断言是否通过。

```python
from contextlib import closing
from tempfile import TemporaryDirectory
from pathlib import Path
from labs.checkpoint import connect, take, advance

with TemporaryDirectory() as folder:
    path = Path(folder) / "resume.db"
    with closing(connect(path)) as a:
        ticket = take(a, 0)
        assert advance(a, ticket, 3, 12)
    with closing(connect(path)) as b:
        assert take(b, 9) is None
        resumed = take(b, 10)
        print(resumed)
        assert resumed == (2, 1)
        assert advance(b, resumed, 12, 13)
        print(b.execute("SELECT step, pages FROM job").fetchone())
```

预期先看到 (2, 1)，再看到 (2, 25)。第二份换成 13 页，可以排除程序写死 20 的可能。若把两次路径都换成 `":memory:"`，新连接会得到另一个空库，时刻 9 的断言就会失败。

## 🟠 进阶篇 · 从心跳判断能恢复到哪里

读 [Temporal Python SDK 1.9.0 的心跳处理](https://github.com/temporalio/sdk-python/blob/3901cb708025296c5aed35ea28550501d3f08899/temporalio/worker/_activity.py#L242-L256)。第 242–245 行从队列中取出待报进度，只保留最后一份。随后才编码并向底层报告。若先后发出“增加 12”和“增加 8”，只收到最后一份便无法还原合计。发送“已完成两份，累计 20”才可以独立解释。心跳可帮助定位进度，不能替代业务写入的原子检查。

在终端运行 `python -B -m pdb labs/checkpoint.py`。看到 `(Pdb)` 后，依次输入 `b 34`、`c`、`p (epoch, step, now, changed.rowcount)`，分别设置断点、继续执行和查看现场。第一次停下应看到 `(1, 0, 3, 1)`。 再输入 `c` 和同一条查看命令，会看到 (1, 1, 11, 0)。旧任务步数正确，代次已经变化。先核对数据库现值，再决定是否重新领取。 输入 `q` 退出调试。

## 🔴 架构篇 · 明确谁有权决定时间和进度

本课用本机 SQLite 的写事务和两个依次运行的连接。时钟由实验传入，票据来自可信调度器，输入顺序约定好。真实服务要用存储端可信时间，绑定任务、执行身份和输入版本。票上的整数本身不能证明身份。多机部署还要验证锁等待、并发更新与网络中断。

假设 1000 个活动任务每 5 秒各写一次检查点，均匀分布时平均每秒 200 次写入。若改为每秒一次，写入变为每秒 1000 次，减少的是最近未持久化的进度。要评估恢复时允许重做多少工作，再测写入延迟和续租余量。租约过短会让健康但偶尔变慢的任务频繁被接手。

条件更新只保护本库。若下一步要对外发布，不能先发布再指望本地拒绝重复就撤回外部动作。应在事务中登记待发送操作，使用稳定操作号，对方需支持去重或按号查账。切换状态格式前先保留旧格式读取能力。出现异常时停止新领取，核对已完成步骤与外部回执，再恢复兼容版本，禁止把旧备份直接覆盖当前进度。

## 自测、面试与交付

- **L1**　为什么要同时保存 step 和 pages？
- **L2**　时刻 10 尚无人接手，旧票能提交吗？
- **L3**　怎样验证重复提交第一步不会把 12 变成 24？
- **L4**　旧票步数正确，时间也早于新截止时间，为什么更新零行？
- **L5**　把本地保存改成发送通知，还能保证只发一次吗？

[本章参考答案](../solutions/checkpoint.md) · [实验源码](../labs/checkpoint.py) · [自动测试](../tests/test_checkpoint.py) · [课程地图](../project/CURRICULUM.md)
