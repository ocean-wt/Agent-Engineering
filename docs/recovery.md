# 31｜Harness Core：程序崩溃后，怎样只留一份草稿

> 任务耗时两小时，助手在最后一次保存时突然退出。界面没有收到“已保存”。再按一次，会不会出现两份报告？我们让一个真实的 Python 子进程在两个位置退出，再从数据库确认发生了什么。

**准备**　Lab 2。需要 Python 3.10 以上及内置 sqlite3 模块。使用本地磁盘，零 API 费用。示例的退出命令会直接结束当前 Python 进程，请按下文在终端单独启动脚本，不要将故障分支粘进正在工作的 Notebook。两小时是场景设定，实验只需几秒。

## 🟢 基础篇 · 把“没有消息”和“没有发生”分开

你在取件柜寄了一份纸质报告。柜门关闭后，机器应该打印收据。恰好此时没纸了。你手上没有收据，但柜子里可能已有报告。正确做法是查原单号。盲目再寄一份，可能造成重复。

程序运行时，内存里的变量随进程结束而消失。数据库可以在磁盘上保存一条记录，让下一次启动知道工作进行到哪一步。**检查点（Checkpoint）** 是重建后续工作所需的最少可靠状态。**恢复（Resume）** 是从这些记录决定下一步。这里不用恢复 Python 的每个局部变量，只需恢复任务 ID、页数、阶段和已提交的草稿。

**幂等性（Idempotency）** 指相同业务请求重复执行时预期效果保持一致。第一次返回 created，重试返回 reused，两次文字不同，草稿仍只有一份。若用户真的想再建一份，就要分配新的业务编号。

### 新手先读懂两张表

| 表 | 每一行是什么 | 关键字段 |
| --- | --- | --- |
| jobs | 一项用户任务 | id 为唯一任务编号，pages 为原始页数，phase 表示 ready 或 done |
| drafts | 一份保存成功的草稿 | job 是唯一任务编号，body 是正文 |

主键（Primary Key）使同一个编号不能对应两条草稿。唯一约束只能防重复，不能告诉你下次要接着做什么，所以还需要阶段字段。草稿内容固定为上节的 20 页，两个脚本可以独立运行。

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

### 为什么两个 Worker 不能都先读再写

Worker 是领取任务的执行进程。甲乙可能几乎同时读到 ready。SQLite 的 `BEGIN IMMEDIATE` 在读取这次决策所需的记录前先申请写事务。若甲先拿到，乙需等待甲提交，随后读取最新状态。示例最多等待锁约 3 秒。若仍繁忙，调用会报错，生产队列应有限重试并记录锁等待。

这套做法适合很短的本地写入。把两小时模型推理放在写事务里，会让其他写任务排队。先在事务外准备输入，提交时只做短小、确定的状态变更。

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

### 实验 C，在恢复前检查磁盘

另选新编号分别执行 before 和 after，先别运行 none。然后在项目根目录进入 `python` 解释器，输入下列代码。数据库 URI 使用只读模式，路径拼错时会失败，避免打开一份新的空库。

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

### 逐段读懂实现

打开 [recovery.py](../labs/recovery.py)，按下面的顺序对照执行。

1. `Path(path).parent` 是数据库所在目录。`mkdir(parents=True, exist_ok=True)` 建好缺失的上级目录，已有目录可以继续使用。
2. `isolation_level=None` 在这里让 SQLite 处于自动提交模式，脚本手动划定业务事务。建表时加 IF NOT EXISTS，所以每次启动都可重新执行初始化。
3. `INSERT OR IGNORE` 首次写入任务与输入。如果已有任务就保留原值。紧接着在写事务中按 ID 重新读取并比较 pages，同一任务号从 20 变成 21 会抛出错误。真实系统还应绑定文件版本、用户、权限和目标位置。
4. `?` 代表值的占位符，`(task,)` 是只有一个元素的元组。让数据库驱动绑定值，不在 SQL 字符串里拼用户输入。
5. `phase == "ready"` 才插入。`os._exit(21)` 不执行正常的 finally 清理，下一连接会看到事务恢复后的数据库。提交之后的 `os._exit(22)` 则模拟调用方收不到回执。
6. 末尾依据进入事务时的 phase 选择 created 或 reused。这说明“这次做了什么”和“现在数据库里有什么”是两个问题。

实验验证的是本地进程退出和 SQLite 事务，不覆盖整机掉电、磁盘损坏、分布式脑裂或文件系统错误的写入承诺。

## 🟠 进阶篇 · 把业务记录和框架检查点区分开

### 精读 LangGraph 的存储后端

固定版本来自 [SqliteSaver 实现](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L210-L266)。打开对应行号做静态跟踪。

- get_tuple 先取 checkpoint_ns。调用者给定 checkpoint_id 时查询指定版本，否则按 thread_id 与命名空间筛选，再按检查点 ID 降序选择最新一条。恢复历史分支与恢复最近状态是两个不同的操作。
- [put，400–456 行](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L400-L456)将对象序列化，把父检查点编号与新版本一起保存，再返回携带新编号的配置。画两代节点，核对哪个 ID 来自旧配置，哪个来自新对象。
- [put_writes，458 行起](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L458-L489)另存任务相关的中间写入。它记录的是图执行信息，不能证明某家邮件服务已送达。

若采用 [Temporal 工作流回放](https://github.com/temporalio/sdk-python/blob/0d5b2307c06bba97aa0ddb9e1a42950ceca00062/README.md)，则还要保证同一历史驱动相容的工作流选择，将外部操作放入可跟踪的活动。检查点重建与事件回放各有成本，二者都需要业务侧处理重复请求。

### 调试与扩展

运行 `python -m pdb labs/recovery.py none --task debug-01`。在 `db.commit()` 对应源码行下断点，用 `p db.in_transaction` 观察提交前状态，`n` 越过提交后再检查。用另一个只读连接对照可见数据。不要在共享环境长期暂停持有写锁的程序。

尝试把草稿和任务之间增加一个审计事件，要求三项同事务提交。给审计事件设置任务与事件类型的组合唯一键，扩充测试验证重试后仍只有一条完成事件。对照同步记录与额外单独提交的事务次数和崩溃窗口。

**检查点有多频繁？** 假设一次保存耗时 2 秒，每 60 秒有效工作保存一次，无重叠时约有 `2/(60+2)≈3.2%` 的总时间用于保存。若故障在一段计算内均匀出现，平均损失约 30 秒工作。改为 5 分钟后保存比例降至约 0.66%，平均损失约 150 秒。这是简化算例，现实应再统计快照大小、恢复耗时与故障分布。

## 🔴 架构篇 · 本地事务跨不过哪条边界

现在把“保存草稿”换成“给客户发邮件”。邮件服务已经发送，但本地未记回执就退出。SQLite 回滚无法撤销邮件。至少一次投递允许重试，至多一次尝试可能漏发。要争取一次业务效果，必须明确对端支持哪些承诺。

一种方案是在业务事务里把发件意图写入发件箱表（Outbox）。独立 Worker 携带稳定的业务幂等键派发，重试沿用同一键。超时先按键查询回执。若对端不能去重也不能查询，将状态设为待核对，交人工处理。发件箱保证意图可找回，本身不保证收件人只收到一封。

生产设计要区分会话 ID、任务 ID、效果 ID 与重试编号。会话中可以保存多份报告，重试编号变化不能改变同一效果的键。多机版本可用租约加单调版本号拒绝过期 Worker 的回写。恢复前再核对授权是否仍有效。对用户显示“已保存草稿，未确认外发”，比笼统显示“失败”更能阻止误操作。

## 自测、面试与交付

- **L1**　为什么没看到回执仍可能已有草稿？
- **L2**　画出 before 与 after 的持久状态，分别写下第二次启动的首个动作。
- **L3**　新增一次输入变化测试，再实现同事务审计事件。提交查询结果。
- **L4**　并发运行两个同编号请求，其中一个超时。列出区分锁等待与业务重复的证据。
- **L5**　给一个无法查询送达状态的服务设计恢复页面，标出自动化必须停止的位置。
- **面试追问**　把任务表搬到云数据库，就能保证发邮件恰好一次吗？

[本章参考答案](../solutions/recovery.md) · [实验源码](../labs/recovery.py) · [自动测试](../tests/test_recovery.py) · [课程地图](../project/CURRICULUM.md)
