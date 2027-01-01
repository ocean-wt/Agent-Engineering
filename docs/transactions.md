# 08｜数据库与事务，写了一半的草稿怎样撤回？

> 助手先保存草稿，再登记回执。如果偏偏在两次写入中间失败，重试会多出一份吗？如果编号相同、页数却改了，还应该说“已保存”吗？

先读 [第 06 章](http_api.md) 和 [第 07 章](contracts.md)。只需 Python 3.10+ 标准库，使用 sqlite3 的默认连接设置。你会真正执行 SQL，观察异常前后行数的变化，再通过第二次连接验证文件数据库里的结果。

## 🟢 基础篇 · 把两张登记表当成一件事来办

档案员用一本簿子记草稿号和页数，用另一本登记已开回执的编号。理想状态下，每个已完成的编号在两边都出现一次。手写两本簿子时，第一笔落下就得人工擦除。数据库能先把一组修改放进事务，最后一起提交，出错时整组撤回。

| 术语 | 在本章中的样子 | 用途 |
| --- | --- | --- |
| 表、行、列 | drafts 里一行含 task 和 pages 两列 | 按同一种结构存多份草稿 |
| 主键 Primary Key | task | 在一张表里唯一标识一条记录 |
| SQL | CREATE TABLE、INSERT、SELECT | 定义结构、写入、查询 |
| 事务 Transaction | 从 BEGIN 到提交或回滚 | 规定哪些修改必须共同生效 |
| 回执 | receipts 里有对应的任务号 | 记录本地保存步骤已完成 |

SQLite 运行在使用它的进程内，不必先启动数据库服务器。`:memory:` 在当前连接内建立内存库，关闭后内容消失。传入文件路径才会让后续连接有机会读取已提交内容。把事务提交与把数据永久保存到磁盘分开理解。

## 🔵 原理篇 · 把一次失败放在最不方便的位置

对任务 T，记草稿行数为 D，回执行数为 R。要求每个任务提交后的状态只能是 (0,0) 或 (1,1)。主键让两个计数各自不超过 1，但没有保证它们彼此相等。若分两次提交，第一条成功而第二条失败，两个主键依然完全合法，却会留下 (1,0)。

```text
BEGIN IMMEDIATE → 按 task 查询
  已存在 → 页数相同 → 复用
         → 页数不同 → 冲突
  不存在 → 插入草稿 → 故障 → 回滚 → (0,0)
                    → 插入回执 → 提交 → (1,1)
```

事务内同一连接可以看见自己刚插入的行。异常发生时观察到 (1,0)，异常传播出事务后又变成 (0,0)，二者没有矛盾。程序应在事务外捕获这次故障。如果提前把异常吞掉，退出时连接可能把半成品提交。

再看并发条件。两个调用若都先查再申请写入，可能同时认为 T 不存在。本例在查询前用 BEGIN IMMEDIATE 申请写事务。另一个写入者需要等待或收到忙错误。主键仍是最后一道防重约束。示例假定调用者传入独占使用、当前无事务的连接，任务号已由上游验证。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/transactions.py
python -B -m unittest discover -s tests -p "test_transactions.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
interrupted (0, 0)
created (1, 1)
reused (1, 1)
```

第一行在两次插入之间故意抛出异常。第二行使用同一任务号重试成功。第三行再次发出相同请求，数量没有增加。测试中的 test_reopen 还会在临时目录创建数据库文件，关闭后再打开验证，最后清理目录。

### 跟着行号读完整程序

对照 [实验文件](../labs/transactions.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–7 行 · 定义两张表

```python source
import sqlite3
from contextlib import closing


def setup(db):
    db.execute("CREATE TABLE drafts (task TEXT PRIMARY KEY NOT NULL, pages INTEGER NOT NULL)")
    db.execute("CREATE TABLE receipts (task TEXT PRIMARY KEY NOT NULL)")
```

- **1–2 行**　导入数据库接口和负责最终关闭连接的 closing。
- **5–6 行**　在新库上建草稿表。task 为文本主键，显式禁止空值，pages 是不能为空的整数列。正整数要求还由应用检查。
- **7 行**　回执表只保存任务号。两张表的主键分别起作用，同一个 T 可以在两表中各有一行。

#### 第 10–19 行 · 在持有写事务时判断重试

```python source
def save(db, task, pages, fail=False):
    if type(pages) is not int or pages < 1:
        raise ValueError("pages")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT pages FROM drafts WHERE task = ?", (task,)).fetchone()
        if row is not None:
            if row[0] != pages:
                raise ValueError("conflict")
            return "reused"
```

- **10–12 行**　fail 只用于实验。进入事务前拒绝非法页数，减少占用写入位置的时间。
- **13–14 行**　with db 负责退出时提交或回滚，显式 BEGIN IMMEDIATE 决定何时申请写事务。
- **15 行**　问号是参数占位符，值通过第二个参数绑定。`(task,)` 中的逗号表示单元素元组。fetchone 返回一行或 None。
- **16–18 行**　若旧行存在，row[0] 是查询出的页数。同编号异内容要明确冲突。
- **19 行**　原内容一致就复用。本例假定库只经此函数写入，不能靠这一步修复历史孤立行。

#### 第 20–24 行 · 把故障夹在两条 SQL 中间

```python source
        db.execute("INSERT INTO drafts VALUES (?, ?)", (task, pages))
        if fail:
            raise RuntimeError("interrupted")
        db.execute("INSERT INTO receipts VALUES (?)", (task,))
        return "created"
```

- **20 行**　首次插入草稿，修改尚未提交。
- **21–22 行**　打开故障开关时抛出异常，交给外层事务处理。
- **23 行**　正常路径登记回执。
- **24 行**　return 也会先经过上下文的退出处理。提交若抛异常，调用者不会收到成功返回。

#### 第 27–30 行 · 数一数实际留下的记录

```python source
def counts(db):
    drafts = db.execute("SELECT COUNT(*) FROM drafts").fetchone()[0]
    receipts = db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
    return drafts, receipts
```

- **27–29 行**　COUNT(*) 对每张表返回一行一列，取第一个值就是全表行数。
- **30 行**　返回草稿与回执两个计数。多任务时总数相等不能证明任务号逐一对应。

#### 第 33–41 行 · 先失败，再重试两次

```python source
if __name__ == "__main__":
    with closing(sqlite3.connect(":memory:")) as conn:
        setup(conn)
        try:
            save(conn, "T", 20, fail=True)
        except RuntimeError as error:
            print(error, counts(conn))
        for _ in range(2):
            print(save(conn, "T", 20), counts(conn))
```

- **33–35 行**　创建内存连接并建表。外层 closing 负责最终关闭，和内层事务上下文职责不同。
- **36–39 行**　故障传播出 save 后才捕获并统计，此时已回滚。
- **40–41 行**　两次调用共用一个连接，先观察创建，再观察复用。下划线表示不需要循环编号。

### 项目练习 · 让数据库亲自拒绝第二份同号草稿

在仓库根目录保存为 `duplicate.py`，执行 `python -B duplicate.py`。这次直接发 SQL，不走 save 的复用分支，观察数据库自己的处理。

```python
import sqlite3
from contextlib import closing
from labs.transactions import setup, save, counts

with closing(sqlite3.connect(":memory:")) as db:
    setup(db)
    save(db, "T", 20)
    try:
        with db:
            db.execute("INSERT INTO drafts VALUES (?, ?)", ("T", 25))
    except sqlite3.IntegrityError:
        print("duplicate", counts(db))
    print(db.execute("SELECT task, pages FROM drafts").fetchall())
    assert counts(db) == (1, 1)
```

应显示 duplicate 和 (1, 1)，原记录仍是 T、20。若把第二次的 T 改成 U，主键允许插入，最后的断言就会失败。这个反例说明数据库只执行声明过的约束，直接只插草稿仍能破坏两表一致性。每次重跑都会得到全新的内存库。

## 🟠 进阶篇 · 亲眼看见同一行先出现再消失

运行 `python -B -m pdb labs/transactions.py`。输入 `b 22`、`c`、`p db.in_transaction`、`p counts(db)`。此刻将要抛出故障，事务仍打开，同一连接能看到 (1, 0)。再输入 `b 39`、`c`、`p counts(conn)`，应看到 (0, 0)。用 `q` 退出。

阅读 [CPython 3.12.7 的连接退出实现第 2325–2355 行](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Modules/_sqlite/connection.c#L2325-L2355)。退出时没有异常就调用提交函数，有异常就调用回滚函数。如果提交本身失败，代码还会尝试回滚以释放锁，并保留异常信息。这里没有负责关闭连接的动作，这就是示例另用 closing 的原因。

若报 database is locked，先记录持有写事务的时间，排查是否在其中等待模型或网络。把耗时计算移到事务外，进入事务后重新核对输入版本。对忙错误可以设置有限等待，对同号异内容的冲突反复重试没有帮助。

## 🔴 架构篇 · 同一笔本地事务能覆盖多远

假设同一数据库一次只能有一个写事务，平均占用 5 毫秒，连续忙碌的理想上限约为 1000 ÷ 5 = 200 次写事务每秒。若把 500 毫秒的远程调用放进去，上限就变成约 1000 ÷ 505 ≈ 1.98 次每秒。这里只估算串行写入位置，忽略排队、磁盘差异和重试，实际需要测量。

单机轻量草稿可先用 SQLite。多实例共同写入、需要集中运维与更强并发时再评估服务型数据库。真实业务键应带租户、动作和版本，内容比较应覆盖影响结果的全部字段。仅比较页数无法区分两份不同的 20 页材料。

远端服务不会因为这里回滚就自动撤回动作。可把“待发送”记录和草稿同事务保存，由独立执行者按稳定编号发送并核对回执。出现异常先暂停派发，查清已发送和未发送的边界，再恢复。用 [第 31 章](recovery.md) 的进程退出实验继续验证提交前后两种中断。

## 自测、面试与交付

- **L1**　主键和事务分别防住哪类错误？
- **L2**　同一任务先失败，再成功，再重复，写出每次退出后的两表计数。
- **L3**　保存 T=20 后改成 T=25，证明原值仍在。
- **L4**　事务内看到了草稿，退出后却找不到，先检查哪些证据？
- **L5**　外部通知能和本地回执靠同一个 SQLite 事务保证同时成功吗？

[本章参考答案](../solutions/transactions.md) · [实验源码](../labs/transactions.py) · [自动测试](../tests/test_transactions.py) · [课程地图](../project/CURRICULUM.md)
