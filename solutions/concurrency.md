# 第 05 章参考答案

## L1 · 解释

一个人可以交替照看多杯茶，两个人能同时搅拌两杯茶。实验中 `gather` 按输入位置收集成功结果，完成顺序由实际运行过程决定。

## L2 · 推导

三条通道取最大值 4 秒。两条先跑 4 和 2，第 2 秒启动 3，第 5 秒全部完成。假设无排队外开销。

## L3 · 动手

见核对程序。分别检查返回值、开始集合和每项的清理计数，不对实际耗时做精确断言。

## L4 · 排错

核对取消请求、子任务收到取消、资源清理、调用者等待结束四个事件。检查是否有阻塞线程或已发出的远端操作，未核实前显示正在停止或结果待核对。

## L5 · 设计

使用任务组管理三次读取，普通异常时取消其余任务，并在退出任务组后处理异常。只有三份都成功且校验通过才生成最终报告，单独记录已发生的外部操作。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_concurrency.py`，执行 `python -B check_concurrency.py`。

```python exercise
import asyncio
from labs.concurrency import cancel_one, run

expected = ["C", "A", "B"]
names, trace, _ = asyncio.run(run({"C": .02, "A": 0, "B": .01}))
assert names == expected
assert {k for op, k in trace if op == "start"} == set(expected)
for k in names:
    assert trace.count(("cleanup", k)) == 1
events = asyncio.run(cancel_one())
assert [op for op, _ in events] == ["start", "cancel", "cleanup", "joined"]
print(names, events)
```

若答案顺序正确却没有清理事件，先检查 `finally`。若只有取消请求记录，检查调用者是否真正等待了任务结束。

[返回题目](../docs/concurrency.md)
