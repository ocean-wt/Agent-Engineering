# 31｜Harness Core：程序崩溃后，怎样只留一份草稿

> 任务耗时两小时，助手在最后一次保存时突然退出。界面没有收到“已保存”。再按一次，会不会出现两份报告？我们让一个真实的 Python 子进程在两个位置退出，再从数据库确认发生了什么。

**准备**　Lab 2。需要 Python 3.10 以上及内置 sqlite3 模块。使用本地磁盘，零 API 费用。示例的退出命令会直接结束当前 Python 进程，请按下文在终端单独启动脚本，不要将故障分支粘进正在工作的 Notebook。两小时是场景设定，实验只需几秒。

## 🟢 基础篇 · 把“没有消息”和“没有发生”分开

第一次打开终端，先按[第 14 章的操作说明](loop.md)找到仓库根目录。没有安装数据库软件也可以做本课。运行 `python -B -c "import sqlite3; print(sqlite3.sqlite_version)"`，能打印一串版本号就具备了实验条件。网页学习者可先用纸画出下面的两张表，分别回放两个退出场景。

### 一分钟实验 · 什么会随着窗口消失

在同一个终端先后执行下面两条命令。每行都会启动一个新的 Python 进程。

```bash
python -B -c "pages = 20; print(pages)"
python -B -c "print('pages' in globals())"
```

第一行输出 20，第二行输出 False。`globals()` 列出这次运行中的全局名字。两次命令即使在同一个窗口里，也不会自动继承上一次的 Python 变量。要让第二次调用接着做，必须把必要的事实交给能跨进程保留它们的载体。SQLite 把表保存在磁盘文件里，稍后可以用编号重新打开查询。

数据库中的“表”像有固定列名的登记册。一行代表一条记录，SQL 是用来操作这些记录的语言。下面这节课只用到四个动作，即建表 CREATE、增加一行 INSERT、读取 SELECT 和修改 UPDATE。

你在取件柜寄了一份纸质报告。柜门关闭后，机器应该打印收据。恰好此时没纸了。你手上没有收据，但柜子里可能已有报告。正确做法是查原单号。盲目再寄一份，可能造成重复。

程序运行时，内存里的变量随进程结束而消失。数据库可以在磁盘上保存一条记录，让下一次启动知道工作进行到哪一步。**检查点（Checkpoint）** 是重建后续工作所需的最少可靠状态。**恢复（Resume）** 是从这些记录决定下一步。这里不用恢复 Python 的每个局部变量，只需恢复任务 ID、页数、阶段和已提交的草稿。

**幂等性（Idempotency）** 指相同业务请求重复执行时预期效果保持一致。第一次返回 created，重试返回 reused，两次文字不同，草稿仍只有一份。若用户真的想再建一份，就要分配新的业务编号。

### 新手先读懂两张表

| 表 | 每一行是什么 | 关键字段 |
| --- | --- | --- |
| jobs | 一项用户任务 | id 为唯一任务编号，pages 为原始页数，phase 表示 ready 或 done |
| drafts | 一份保存成功的草稿 | job 是唯一任务编号，body 是正文 |

主键（Primary Key）使同一个编号不能对应两条草稿。唯一约束只能防重复，不能告诉你下次要接着做什么，所以还需要阶段字段。草稿内容固定为上节的 20 页，两个脚本可以独立运行。

### 亲手查询一张表，先不碰已有文件

把下面的代码放进仓库根目录下的新文件 `try_sql.py`，用 `python -B try_sql.py` 执行。`:memory:` 把数据库放在这一次连接的内存中，连接关闭后表也随之消失，适合练习语法。

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE jobs(id TEXT PRIMARY KEY, phase TEXT)")
db.execute("INSERT INTO jobs VALUES (?, ?)", ("r1", "ready"))
row = db.execute("SELECT phase FROM jobs WHERE id=?", ("r1",)).fetchone()
print(row)
db.execute("UPDATE jobs SET phase=? WHERE id=?", ("done", "r1"))
print(row)
print(db.execute("SELECT phase FROM jobs WHERE id=?", ("r1",)).fetchone())
db.close()
```

你会依次看到 `('ready',)`、`('ready',)`、`('done',)`。查询返回的行像拍下的照片，更新表并不会重拍之前的照片。`fetchone()` 从结果中拿一行，哪怕只查一列，也会得到一个带逗号的元组。试着把最后一次查询中的 r1 改为 r2，找不到记录时它会返回 None。

将这段实验和本章第 35 行对照。数据库里已经是 done，函数却还能根据旧的 phase 判断本次执行是首次创建。现在你可以解释这两个值为什么同时成立。注意，刚刚只验证了同一个连接内的读取行为，下一步才研究重启后还能看见什么。

## 🔵 原理篇 · 先找可能断电的缝隙

假设先把草稿写到磁盘，下一步才把任务标为完成。两次写入分别提交，中间退出，重启后仍看到 ready。反过来先写 done，一旦在真正保存前退出，就会产生“显示完成但没有草稿”的假象。

在同一个支持事务的数据库里，可以把两次修改放进一次 **事务（Transaction）**。提交（Commit）后一起可见，中途失败则回到提交前。这里的提交是数据库提交，与 Git 提交无关。把输入先单独保存，让未完成任务可发现，然后把业务结果与完成标记一起交付。

```text
进程甲                    本地数据库                      进程乙
登记输入 ─────────────→ ready / 无草稿
开始写事务 → 插入草稿       尚未提交
   ├─ 此时退出             撤销未提交修改 ─────────────→ 重新创建
   └─ 标为 done → 提交 ─→ done / 一份草稿
             ├─ 回执丢失   保留已提交结果 ─────────────→ 读取旧结果
             └─ 正常返回   返回 created
```

对本实验，持久状态只允许两种组合。ready 对应零份草稿，done 对应一份内容匹配的草稿。可以逐项检查这条 **不变量（Invariant）**。若发现 done 却无草稿，说明数据损坏或契约遭到破坏，不能悄悄生成一份新内容掩盖故障。

### 用四种组合推导写入顺序

先假设任务号已经登记成功，数据库正常，只有本课程序能改表。阶段有两种，草稿数也有两种，两两组合得到四格。把下表的最后一列遮住，试着替接手的人作决定。

| 另一个连接看到的阶段 | 已提交草稿数 | 可以怎么做 |
| --- | --- | --- |
| ready | 0 | 还没交付，可以尝试创建 |
| ready | 1 | 状态落后，先核对原因。盲目插入会违反主键约束 |
| done | 0 | 状态超前，无法交付承诺的结果，停止并查记录 |
| done | 1 | 再核对内容与输入，匹配后可复用 |

如果把两次写入分别提交，先写哪一张表，都必然在中间暴露一格异常组合。把两次写入放进同一笔事务后，对其他常规连接可见的状态直接从第一格跳到最后一格。写入进程内部仍要分两步做，事务保证的是两步作为一个整体提交。

**再问一步，为什么不把登记也塞进这笔事务？** 如果进程退出后仍有可靠队列保留请求，可以由队列重新送达。在本课中，另一个进程需要从数据库知道未完成的任务，因此先独立登记。若在登记前就退出，数据库里根本没有这条任务，必须由发起人或上游再次提供输入。

### 为什么两个 Worker 不能都先读再写

Worker 是领取任务的执行进程。甲乙可能几乎同时读到 ready。SQLite 的 `BEGIN IMMEDIATE` 在读取这次决策所需的记录前先申请写事务。若甲先拿到，乙需等待甲提交，随后读取最新状态。示例最多等待锁约 3 秒。若仍繁忙，调用会报错，生产队列应有限重试并记录锁等待。

这套做法适合很短的本地写入。把两小时模型推理放在写事务里，会让其他写任务排队。先在事务外准备输入，提交时只做短小、确定的状态变更。

### 什么时候保存进度才划算

把长任务想成一段反复计算、定期保存的工作。设每做 T 秒有效计算就保存一次，每次保存耗时 C 秒。每秒有效计算平均发生 λ 次故障。假定故障很少，落在两次保存之间的位置近似均匀，忽略恢复启动时间、保存本身失败和重复失败。

先算每 1 秒有效工作额外花多少秒。保存开销是 C/T。若故障刚好落在开头，几乎不用重算，落在末尾就要重算 T 秒，均匀分布下平均是 T/2。乘以每秒的故障次数，得到下式。

```text
额外时间 / 有效工作时间 ≈ C/T + λT/2
```

这里的分母是有效工作时间。后文 `C/(T+C)` 计算的是保存占总时间的比例，两个口径不能混用。取假设值 C=2 秒，平均每 3600 秒有效计算发生一次故障，即 λ=1/3600。

| 保存间隔 | 保存开销 | 重算开销 | 每 100 秒有效工作额外耗时 |
| --- | --- | --- | --- |
| 60 秒 | 2/60 | 60/7200 | 约 4.17 秒 |
| 120 秒 | 2/120 | 120/7200 | 约 3.33 秒 |
| 240 秒 | 2/240 | 240/7200 | 约 4.17 秒 |

为什么中间更好？两个正数的乘积相同，越接近时和越小。可以把 `(√a−√b)² ≥ 0` 展开得到 `a+b ≥ 2√(ab)`。这里两项相乘总是 Cλ/2，所以让它们相等可得 `T = √(2C/λ) = 120 秒`。即使没学过开方，也可以先用表格逐个试算。

这个结果只适用于允许重算的工作。若业务要求最多丢失 30 秒的计算进度，就不能选 120 秒。对于外部转账或发送邮件，更不能等到下一个定时保存点才登记意图。先识别不可重复的效果，再讨论性能。

## 🟡 实践篇 · 在两条指令之间把进程停掉

在仓库根目录运行。每组使用不同的任务编号。重复整组实验时把编号换成未使用的新值。已完成任务不会再走首次插入的分支，所以第二次运行 before 可能直接显示 reused。

### 实验 A，提交前退出

```bash
python labs/recovery.py before --task sample-a
python labs/recovery.py none --task sample-a
python labs/recovery.py none --task sample-a
```

第一条故意退出，退出码 21，没有正常输出。PowerShell 可立即查看 `$LASTEXITCODE`，Bash 查看 `$?`。第二条打印 `created pages=20`，第三条打印 `reused pages=20`。若终端设置了遇错停止，分开运行。

### 实验 B，提交后丢失回执

```bash
python labs/recovery.py after --task sample-b
python labs/recovery.py none --task sample-b
python -m unittest discover -s tests -p test_recovery.py -v
```

第一条的退出码是 22。第二条直接得到 `reused pages=20`。两组的首次执行都没有打印成功消息，恢复动作却不同。判断依据来自已提交事实。

### 实验 C，把两个时间点放在同一张表里

这次用另一个文件，避免把 A 和 B 两组记录混进来。每行都要单独执行。若已跑过这一组，请把下面所有 `compare-01.sqlite` 一起换成未使用的名字。先不要运行 none。

```bash
python -B labs/recovery.py before --db .local/artifacts/compare-01.sqlite --task left
python -B labs/recovery.py after --db .local/artifacts/compare-01.sqlite --task right
python -B -c "import sqlite3; db=sqlite3.connect('file:.local/artifacts/compare-01.sqlite?mode=ro',uri=True); print(db.execute('SELECT id, phase, body FROM jobs LEFT JOIN drafts ON id=job ORDER BY id').fetchall()); db.close()"
```

第三行的预期结果如下。None 表示这一行没有匹配到草稿正文。

```text
[('left', 'ready', None), ('right', 'done', 'pages=20')]
```

现在再运行下面两条命令。先用手指指着上表，预测哪一行会改变。

```bash
python -B labs/recovery.py none --db .local/artifacts/compare-01.sqlite --task left
python -B labs/recovery.py none --db .local/artifacts/compare-01.sqlite --task right
```

依次得到 `created pages=20` 和 `reused pages=20`。重新执行刚才的第三条查询，两条记录都会变成 done，各有一份草稿。这里改变的只有恢复请求，数据库和编号都保持原样。如果你把数据库文件名也换掉了，两次运行就不会共享记录。

### 进一小步 · 自己写出草稿计数查询

回到实验 A 和 B 的默认数据库。另选新编号分别执行 before 和 after，先别运行 none。然后在项目根目录进入 `python` 解释器，输入下列代码。数据库 URI 使用只读模式，路径拼错时会失败，避免打开一份新的空库。

```python
import sqlite3
db = sqlite3.connect("file:.local/artifacts/report.sqlite?mode=ro", uri=True)
query = """SELECT j.id, j.phase, count(d.job)
           FROM jobs AS j LEFT JOIN drafts AS d ON d.job=j.id
           GROUP BY j.id, j.phase ORDER BY j.id"""
print(db.execute(query).fetchall())
db.close()
```

LEFT JOIN 把没有草稿的任务也保留下来。`count(d.job)` 只数非空的草稿编号，若写成 `count(*)`，未匹配的那一行也会算进去。预期 before 对应 ready、0，after 对应 done、1。自动化测试在独立临时库内验证这两组结果和两个进程同时提交的情况。



### 跟着行号读完整程序

对照 [recovery.py](../labs/recovery.py)，先在第 31 行画一条竖线。每遇到一次写入，就问自己“现在别的连接能看见吗？”这些片段来自同一个文件，只需运行上面的完整命令。

#### 第 1–5 行 · 先分清四个工具

```python source
"""一次本地事务同时保存草稿和完成状态。仅模拟进程退出。"""
import argparse
import os
import sqlite3
from pathlib import Path
```

- **1 行**　文件说明限定了实验范围，只测试进程突然退出。
- **2 行**　argparse 把终端参数交给程序。
- **3 行**　os 提供直接结束进程的操作。这个动作只应发生在实验进程里。
- **4 行**　sqlite3 负责和本地数据库对话，无需先搭建数据库服务器。
- **5 行**　Path 把路径文字变成可以查找父目录、创建目录的对象。

#### 第 8–18 行 · 打开文件，准备两张空表

```python source
def save(path, fault="none", task="report-01", pages=20):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=3, isolation_level=None)
    try:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs(
                id TEXT PRIMARY KEY, pages INTEGER NOT NULL, phase TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS drafts(
                job TEXT PRIMARY KEY, body TEXT NOT NULL);
        """)
```

- **8 行**　函数接收保存位置、故障开关、任务号和页数。只有路径没有默认值，命令行在第 44 行提供它。
- **9–10 行**　把位置转成路径对象，确保父目录存在。`parents=True` 会一并创建缺少的上层目录，`exist_ok=True` 接受已存在的目录。
- **11 行**　connect 打开连接。文件不存在时常规连接会新建它。timeout=3 是遇到数据库锁时的等待设置，不能限制整个任务耗时。isolation_level=None 让本例自行发送开始事务的命令。
- **12–13 行**　try 包住正常路径，配合末尾的 finally 做清理。executescript 一次执行一段包含多条 SQL 的文字。
- **14–15 行**　若 jobs 不存在就建表。id 标识任务，pages 和 phase 不允许为空。SQL 中的 INTEGER 表示整数类型倾向，不能替代输入校验。
- **16–18 行**　drafts 表用任务号作主键，每个正常任务号最多对应一份草稿。三引号结束后，右括号结束函数调用。

#### 第 19–25 行 · 先登记，再取得写入机会

```python source
        # 先独立提交输入，重启时拒绝同一任务号下悄悄变更输入。
        db.execute("INSERT OR IGNORE INTO jobs VALUES (?, ?, 'ready')", (task, pages))
        db.execute("BEGIN IMMEDIATE")
        original, phase = db.execute(
            "SELECT pages,phase FROM jobs WHERE id=?", (task,)).fetchone()
        if original != pages:
            raise ValueError("changed input")
```

- **19–20 行**　第一次把任务号、页数和 ready 登记下来。再次提交同一主键时忽略这次插入。问号留给驱动绑定实际值。此时还没进入后面的业务事务。
- **21 行**　BEGIN IMMEDIATE 申请写事务。等到拿到写入机会才读状态，可以避免两个写入者都根据同一个旧状态作决定。
- **22–23 行**　SELECT 只取该编号的 pages 和 phase。`(task,)` 中的逗号表示只有一个元素的元组。fetchone 取一行，拆成 original 与 phase。
- **24–25 行**　对照这次传入的页数。相同任务号携带不同输入就拒绝，避免把之前的草稿交给另一个请求。异常会经过第 36–37 行。

#### 第 26–33 行 · 一笔提交里有两个写操作

```python source
        if phase == "ready":
            db.execute("INSERT INTO drafts VALUES (?, ?)", (task, f"pages={pages}"))
            if fault == "before":
                os._exit(21)  # 仅在独立实验进程中触发
            db.execute("UPDATE jobs SET phase='done' WHERE id=?", (task,))
        db.commit()
        if fault == "after":
            os._exit(22)
```

- **26 行**　只在读到 ready 时写新草稿。重试若读到 done，就跳到第 31 行。
- **27 行**　把数值放进格式化字符串，得到 pages=20。这时当前连接能看到新行，另一连接还看不到这次插入。
- **28–29 行**　before 故意在提交前以 21 退出。没有执行更新，也没有正常关闭连接。下次打开时未提交的效果不应存在。
- **30 行**　把同一任务改成 done。草稿和状态都写了，此时仍未提交。
- **31 行**　commit 使事务的结果一起生效。这里是判断恢复行为的分界线。
- **32–33 行**　after 在提交成功后以 22 退出。即使调用者一字未收到，已提交的草稿仍在。

#### 第 34–37 行 · 区分现有结果和本次动作

```python source
        body, = db.execute("SELECT body FROM drafts WHERE job=?", (task,)).fetchone()
        return ("created" if phase == "ready" else "reused", body)
    finally:
        db.close()
```

- **34 行**　再读草稿。`body,` 用逗号拆开只含一列的行。如果声称 done 却没有结果，拆包会失败，此时要调查一致性。
- **35 行**　根据第 22 行读到的旧阶段返回 created 或 reused。更新数据库不会同步改变 Python 局部变量 phase。
- **36–37 行**　正常返回或普通异常都会执行 finally，关闭连接。直接退出进程会跳过这里，所以恢复不能依赖 finally 一定执行。

#### 第 40–47 行 · 把终端命令送进 save

```python source
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("fault", nargs="?", choices=("none", "before", "after"),
                        default="none")
    parser.add_argument("--db", default=".local/artifacts/report.sqlite")
    parser.add_argument("--task", default="report-01")
    args = parser.parse_args()
    print(*save(args.db, args.fault, args.task))
```

- **40–41 行**　直接运行文件时构建命令行解析器。导入 save 做测试时跳过。
- **42–43 行**　可选位置参数 fault 只接受 none、before、after，省略时正常保存。
- **44 行**　指定默认数据库文件。路径从当前工作目录计算，在不同目录执行可能得到两份库。
- **45–46 行**　读取任务编号和其他选项。换任务号意味着创建另一项业务请求。
- **47 行**　`*` 把返回的一对值展开交给 print，中间以空格分隔。若没有走到这里，不能只凭终端空白判断结果。

**反向追踪。** 当你看到 reused，倒推第 35 行使用的 phase，再定位第 23 行取值和第 26 行跳过的写入。只靠重新执行一遍 INSERT 无法解释为什么返回了旧结果。

实验验证的是本地进程退出和 SQLite 事务，不覆盖整机掉电、磁盘损坏、分布式脑裂或文件系统错误的写入承诺。

### 串联项目 2/3 · 给报告加上可恢复的保存动作

打开第 14 章创建的 `my_report.py`，在 collect 函数结束后另起一行，顶格追加下面这段。若从这里开始，可以先复制[第 14 章](loop.md)串联项目中的第二版函数和第一行 import。前三个参数分别是数据库文件名、任务编号和 B 的页数，fault 只用来做中断实验。

```python project
def draft(db, task, b_pages, fault="none"):
    pages = collect(b_pages)
    action, body = recovery.save(db, task=task, pages=pages, fault=fault)
    if body != f"pages={pages}":
        raise ValueError("inconsistent draft")
    return action, body
```

先把代码看成三份交接凭据。collect 返回可信整数 25，save 返回本次动作与实际读出的正文，最后用 `f"pages={pages}"` 把 25 插进字符串，核对数据库里读出的正文。这样即使某条记录标着 done，内容意外变成 pages=99，项目也会停止。检查只是报警，不能自动修复损坏的记录。

**步骤一，复现“保存成功，调用者以为失败”。** 在仓库根目录的终端逐行执行，切勿在编辑器宿主进程中调用带 after 的函数。这里使用一个新库和一个未用过的任务号。第一次调用会直接结束那次 Python 进程，退出码为 22。

```bash
python -B -c "from my_report import draft; draft('.local/artifacts/practice.sqlite', 'r1', 13, 'after')"
python -B -c "from my_report import draft; print(draft('.local/artifacts/practice.sqlite', 'r1', 13))"
```

第二行应该得到 `('reused', 'pages=25')`。如果你故意把第一行的 after 改为 before，请同时把两行的 r1 改为全新的 r2。退出码应成为 21，第二次执行得到 created。这里重新核验了页数，复用的是数据库草稿，没有恢复上一个进程的 Python 调用栈。

**步骤二，找出错误的重试。** 保持 r1，单独把 13 改回 8，尝试保存旧版报告。

```bash
python -B -c "from my_report import draft; print(draft('.local/artifacts/practice.sqlite', 'r1', 8))"
```

应当看到 `ValueError: changed input`。不要用覆盖旧行来消除这个报错。如果确实要生成另一个版本，换一个新任务号，例如 r3。若只是网络中断，沿用原来的 r1 和 13。让读者选择编号，实际是在区分“再试一次”和“再做一份”。

**步骤三，审查这个实现能证明什么。** A 在本实验始终是 12，B 改变就会改变合计。若将来两份报告都能变，12+13 和 10+15 会得到相同合计，按页数比对就漏掉了版本变化。接入真实资料时，应把每份资料的稳定编号和版本一起持久化，再确认能否复用。

[继续生成预览](sandbox.md) · [对照项目成品](../report_demo.py)

## 🟠 进阶篇 · 把业务记录和框架检查点区分开

### 精读 LangGraph 的存储后端

固定版本来自 [SqliteSaver 实现](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L210-L266)。打开对应行号做静态跟踪。

- get_tuple 先取 checkpoint_ns。调用者给定 checkpoint_id 时查询指定版本，否则按 thread_id 与命名空间筛选，再按检查点 ID 降序选择最新一条。恢复历史分支与恢复最近状态是两个不同的操作。
- [put，400–456 行](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L400-L456)将对象序列化，把父检查点编号与新版本一起保存，再返回携带新编号的配置。画两代节点，核对哪个 ID 来自旧配置，哪个来自新对象。
- [put_writes，458 行起](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L458-L489)另存任务相关的中间写入。它记录的是图执行信息，不能证明某家邮件服务已送达。

若采用 [Temporal 工作流回放](https://github.com/temporalio/sdk-python/blob/0d5b2307c06bba97aa0ddb9e1a42950ceca00062/README.md)，则还要保证同一历史驱动相容的工作流选择，将外部操作放入可跟踪的活动。检查点重建与事件回放各有成本，二者都需要业务侧处理重复请求。

### 源码研究题 · 给检查点画一棵版本树

回到 [LangGraph 431–456 行](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L431-L456)。把线程编号固定为 t1，命名空间固定为空字符串。下面用简写 c1、c2、c3 演示字段传递，实际标识格式由框架决定。

| 这次传入的配置 | checkpoint 对象的 id | 第 443 行写入的新编号 | 第 444 行写入的父编号 | 返回配置里的编号 |
| --- | --- | --- | --- | --- |
| 尚无编号 | c1 | c1 | 空 | c1 |
| 第一次返回的配置 | c2 | c2 | c1 | c2 |
| 再次使用第一次返回的配置 | c3 | c3 | c1 | c3 |

亲手画图会发现 c2 与 c3 并列。若想得到 c1 → c2 → c3，第三次必须传第二次返回的配置。检查点编号说明从哪个执行版本继续，本项目的 r1 表示业务上只想要同一份草稿。恢复到历史版本时如果每次都换一个新业务号，仍可能把一份报告发出去两次。

再看 [475–481 行](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L475-L481)。这里用 all 检查整批写入的通道名，全部满足条件才选 REPLACE，否则选 IGNORE。比较时先看条件的作用范围，再看冲突键。只凭某一行出现 IGNORE 就断言整个系统会自动去重，会漏掉另一条分支。

### 先判断问题发生在哪一层

| 现象 | 最小检查 | 接下来做什么 |
| --- | --- | --- |
| before 没有触发 21，反而出现 reused | 该任务编号是否已经 done | 换一个全新的编号做首次写入，保留旧库 |
| 两次都是 created | 比较两条命令的工作目录、--db 与 --task | 固定这三项再重试 |
| database is locked | 是否有停在提交前的调试进程 | 让自己的实验进程继续或正常退出，再查状态 |
| 查询提示 unable to open database file | 检查相对路径和文件名 | 确认写入命令确实运行过，继续使用只读查询，避免误建空库 |

### 调试与扩展

运行 `python -m pdb labs/recovery.py none --task debug-01`。在 `db.commit()` 对应源码行下断点，用 `p db.in_transaction` 观察提交前状态，`n` 越过提交后再检查。用另一个只读连接对照可见数据。不要在共享环境长期暂停持有写锁的程序。

在上述调试器中依次输入 `b 31`、`c`、`p db.in_transaction`、`n`、`p db.in_transaction`、`q`。期望从 True 变到 False。若还想看数据库外部的可见性，在提交前用第二个终端运行实验 C 的查询，替换为这次调试所用的数据库文件名。不要用当前写连接的查询代替外部观察。

尝试把草稿和任务之间增加一个审计事件，要求三项同事务提交。给审计事件设置任务与事件类型的组合唯一键，扩充测试验证重试后仍只有一条完成事件。对照同步记录与额外单独提交的事务次数和崩溃窗口。

**检查点有多频繁？** 假设一次保存耗时 2 秒，每 60 秒有效工作保存一次，无重叠时约有 `2/(60+2)≈3.2%` 的总时间用于保存。若故障在一段计算内均匀出现，平均损失约 30 秒工作。改为 5 分钟后保存比例降至约 0.66%，平均损失约 150 秒。这是简化算例，现实应再统计快照大小、恢复耗时与故障分布。

## 🔴 架构篇 · 本地事务跨不过哪条边界

现在把“保存草稿”换成“给客户发邮件”。邮件服务已经发送，但本地未记回执就退出。SQLite 回滚无法撤销邮件。至少一次投递允许重试，至多一次尝试可能漏发。要争取一次业务效果，必须明确对端支持哪些承诺。

一种方案是在业务事务里把发件意图写入发件箱表（Outbox）。独立 Worker 携带稳定的业务幂等键派发，重试沿用同一键。超时先按键查询回执。若对端不能去重也不能查询，将状态设为待核对，交人工处理。发件箱保证意图可找回，本身不保证收件人只收到一封。

生产设计要区分会话 ID、任务 ID、效果 ID 与重试编号。会话中可以保存多份报告，重试编号变化不能改变同一效果的键。多机版本可用租约加单调版本号拒绝过期 Worker 的回写。恢复前再核对授权是否仍有效。对用户显示“已保存草稿，未确认外发”，比笼统显示“失败”更能阻止误操作。

### 生产评审 · 先算一次写入者的负载

假设多个任务争用同一个串行写入位置，每次持锁平均 20 毫秒，忽略其他开销，理论上每秒最多完成约 `1000 ÷ 20 = 50` 次这样的写事务。每秒进来 60 次，持续 10 秒，至少多积压约 100 次。这是对特定瓶颈的估算，登记、建表和失败重试还会增加开销。不要把它当作 SQLite 的实测性能。

优先测量等待写锁和实际持锁各花了多久。若事务中存在模型调用，先移出网络等待，再用相同压力复测。若持续到达量仍高于处理能力，可以按独立业务键分区或换用支持更多并发写入的存储。迁移时先用副本回放两种中断和并发案例，比较最终任务号、正文与数量。发现差异就暂停切换，保持一个权威写入端，避免两边各保存一份。

## 自测、面试与交付

- **L1**　为什么没看到回执仍可能已有草稿？
- **L2**　画出 before 与 after 的持久状态，分别写下第二次启动的首个动作。
- **L3**　新增一次输入变化测试，再实现同事务审计事件。提交查询结果。
- **L4**　并发运行两个同编号请求，其中一个超时。列出区分锁等待与业务重复的证据。
- **L5**　给一个无法查询送达状态的服务设计恢复页面，标出自动化必须停止的位置。
- **面试追问**　把任务表搬到云数据库，就能保证发邮件恰好一次吗？

[本章参考答案](../solutions/recovery.md) · [实验源码](../labs/recovery.py) · [自动测试](../tests/test_recovery.py) · [课程地图](../project/CURRICULUM.md)
