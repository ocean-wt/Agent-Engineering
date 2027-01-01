# 第 54 章参考答案

## L1 · 解释

step 决定接下来处理哪一份，pages 保留已经累加的结果。二者要么一起生效，要么一起回滚。

## L2 · 推导

不能。失效时刻必须严格大于当前时刻。旧票即使代次与步数都匹配也会失败。

## L3 · 动手

用同一张票连续提交 12 两次，检查第一轮为真、第二轮为假，查库读到 (1,12)。

## L4 · 排错

接手时存储代次已加一。旧票仍拿代次 1，无法借用代次 2 的新有效期。

## L5 · 设计

不能。外部发送和本库事务有独立故障边界。保存稳定操作号，由接收端去重或查账，不确定时暂停并对账。

## 独立核对程序

把代码保存为仓库根目录的 `check_checkpoint.py`，在终端执行 `python -B check_checkpoint.py`。保留断言，避免使用会跳过断言的 `-O` 选项。

```python exercise
from contextlib import closing
from labs.checkpoint import connect, take, advance

with closing(connect(":memory:")) as db:
    t = take(db, 0)
    assert advance(db, t, 1, 12)
    assert not advance(db, t, 2, 12)
    assert db.execute("SELECT step, pages FROM job").fetchone() == (1, 12)
    assert not advance(db, (1, 1), 10, 8)
    u = take(db, 10)
    assert advance(db, u, 12, 8)
    assert take(db, 25) is None
    assert db.execute("SELECT step, pages FROM job").fetchone() == (2, 20)
print("checkpoint verified")
```

看到 `checkpoint verified` 表示上述样本通过。这段自测使用单个内存库。文件重开需运行正文的项目练习。

[返回题目](../docs/checkpoint.md)
