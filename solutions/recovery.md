# 第 31 章参考答案

## L1–L2

回执发送晚于数据库提交。before 恢复为 ready 和零份草稿，第二次创建。after 恢复为 done 和一份草稿，第二次只读旧结果。两条路径都要按持久任务号查询。

## L3

可在交互解释器运行以下输入冲突测试。内存库每次连接都不同，因此这里使用同一临时磁盘文件。

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from labs.recovery import save

Path(".local/tmp").mkdir(parents=True, exist_ok=True)
with TemporaryDirectory(dir=".local/tmp") as folder:
    p = Path(folder) / "job.sqlite"
    save(p)
    try:
        save(p, pages=21)
    except ValueError:
        assert save(p) == ("reused", "pages=20")
    else:
        raise AssertionError("必须拒绝输入变化")
```

在初始化脚本中建表 `CREATE TABLE IF NOT EXISTS audit(job TEXT, kind TEXT, PRIMARY KEY(job,kind))`。在 ready 分支中，紧跟更新状态的语句执行 `db.execute("INSERT INTO audit VALUES (?, 'done')", (task,))`。提交前退出应为零事件，提交后和复跑均为一条。不要在该事务中再调用 executescript，以免意外改变提交边界。

### 给两个故障点做一次自动验收

将下面的代码保存为仓库根目录的 `check_recovery.py`，执行 `python -B check_recovery.py`。每次都新建独立实验库，不会碰之前保存的报告。外层程序把故障放进子进程，这样即使子进程立即退出，验收程序仍能查库。

```python exercise
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import subprocess
import sys
from labs.recovery import save

def inspect(path):
    with closing(sqlite3.connect(path)) as db:
        row = db.execute(
            "SELECT phase, count(job) FROM jobs LEFT JOIN drafts ON id=job "
            "GROUP BY id, phase"
        ).fetchone()
        return row

Path(".local/tmp").mkdir(parents=True, exist_ok=True)
with TemporaryDirectory(dir=".local/tmp") as folder:
    for mode, code, initial, first in [
        ("before", 21, ("ready", 0), "created"),
        ("after", 22, ("done", 1), "reused"),
    ]:
        path = Path(folder) / (mode + ".sqlite")
        child = subprocess.run(
            [sys.executable, "-B", "labs/recovery.py", mode, "--db", str(path)],
            timeout=10,
        )
        assert child.returncode == code
        assert inspect(path) == initial
        assert save(path) == (first, "pages=20")
        assert save(path) == ("reused", "pages=20")
        assert inspect(path) == ("done", 1)
        print(mode, initial, first, inspect(path))
```

预期第一行从 `('ready', 0)` 经 created 到 `('done', 1)`，第二行从 `('done', 1)` 经 reused 回到相同状态。扩展了审计表后，在 inspect 中另查 `SELECT count(*) FROM audit WHERE kind='done'`。本练习每个库只有一个任务，因此断言这个计数始终等于草稿数即可。多任务库还要按任务号分别核对。

## L4–L5 与面试

记录写事务申请和获得时刻、任务号、退出码与草稿计数。两个请求都成功时一个创建一个复用，锁忙超时只说明本次未获得写机会。核对已提交结果后再决定重试。外发状态未知显示最后确认时间、收件对象摘要和核对入口，暂停自动重发。对端没有幂等能力时更换本地数据库依然无法收回已发送的邮件。设计评审要看人工接管、重放范围、权限变化与审计证据。

[返回题目](../docs/recovery.md)
