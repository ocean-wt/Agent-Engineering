# 第 08 章参考答案

## L1 · 解释

主键约束表内编号唯一，事务把一组修改作为整体提交或撤回。两者要配合使用。

## L2 · 推导

从空库出发依次为 (0,0)、(1,1)、(1,1)。第三次复用已存在的内容。

## L3 · 动手

见下面的核对程序。检查冲突原因、旧值和两表行数。

## L4 · 排错

确认用的是同一文件和连接，观察事务状态、异常传播和提交结果。若使用内存库，关闭再开会得到新库。

## L5 · 设计

本地事务只能约束参与该事务的修改。先在本地可靠保存发送意图，再以稳定业务键调用外部接口，记录回执，对不确定效果执行核对。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_transactions.py`，执行 `python -B check_transactions.py`。

```python exercise
import sqlite3
from contextlib import closing
from labs.transactions import setup, save, counts

with closing(sqlite3.connect(":memory:")) as db:
    setup(db)
    assert save(db, "T", 20) == "created"
    try:
        save(db, "T", 25)
    except ValueError as error:
        assert str(error) == "conflict"
    else:
        raise AssertionError("unexpected overwrite")
    assert db.execute("SELECT pages FROM drafts WHERE task=?", ("T",)).fetchone() == (20,)
    assert save(db, "T", 20) == "reused"
    assert counts(db) == (1, 1)
    print("original kept")
```

应输出 original kept。检查旧值时查询特定编号，不能只凭总行数没变就判断内容未被改写。

[返回题目](../docs/transactions.md)
