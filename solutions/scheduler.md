# 第 16 章参考答案

## L1 · 解释

就绪只解决前置条件，名额可能仍被其他工作占用。

## L2 · 推导

C、D 占用第 0 到第 1 秒。A 在第 1 秒拿到一个名额，持续 8 秒，到第 9 秒结束。

## L3 · 动手

按时长降序排列副本，再用 FIFO 调度。本例恰好恢复为 A、B、C、D，第 8 秒收工。这个例子不能证明最长优先普遍最优。

## L4 · 排错

不能。所有任务可能已经开始，还有一个任务卡在执行中。还要检查运行时长、活跃数和最近完成情况。

## L5 · 设计

示例做法是给交互任务与批处理分别设上限，批处理最老等待超过阈值时，下一次有空位优先给它。必须同时核对交互任务超时率和长任务等待分位数。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_scheduler.py`，执行 `python -B check_scheduler.py`。

```python exercise
from labs.scheduler import schedule

jobs = [("A", 8), ("B", 6), ("C", 1), ("D", 1)]
for policy in ("fifo", "short"):
    rows = schedule(jobs, slots=1, policy=policy)
    finish = {name: end for name, _, _, end in rows}
    assert max(finish.values()) == 16
    assert finish["A"] == (8 if policy == "fifo" else 16)
    print(policy, finish["A"])
```

应得到 fifo 8 和 short 16。注意，单名额下短优先时 A 等待 8 秒，完成时间是 16 秒。

[返回题目](../docs/scheduler.md)
